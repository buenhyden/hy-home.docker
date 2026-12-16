#!/usr/bin/env python3
"""Move the workspace agent stores to the canonical layout, step by step.

Steps, each a subcommand that prints one JSON receipt:

  plan         read-only inventory of the legacy sources and target collisions
  prepare      maintenance -> bounded drain -> fenced; one new generation;
               consistent candidate copies through the SQLite backup API
  convert      stamp each candidate's store binding; drop the frozen lease
  verify       compare source and candidate: keys, digests, rows, cursors
  install      place the candidates, publish the identity (the switch), and
               leave the old files read-only
  verify-only  issue a verification token and run representative operations
               and refusals on a disposable copy
  cleanup      remove only the old files and copies this migration recorded
  activate     revoke the token and open the new generation
  rollback     before cleanup: restore the state before `prepare` exactly;
               after it: resume verify-only in the same generation

A canonical layout that is active rotates to the next generation instead:

  rotate-prepare  re-own the token-less identity under its lock (needs
                  --reason and HY_HOME_ROTATE_CONFIRM bound to the identity),
                  drain, fence, snapshot every store; with --reset-empty and
                  --generation N+1 (confirmation suffix `:reset-empty`) the
                  rotation also empties the purpose stores
  rotate-restamp  stamp every core and runtime store with the new generation,
                  one journalled store at a time, then switch the identity;
                  a reset deletes the content rows in the same transaction
                  and moves the old logs, status and finished runs into the
                  snapshot, and `activate` then requires zero content
  verify-only     as above, then `activate`
  rollback        before activate: restores and verifies the snapshots and
                  leaves the identity `fenced`; never over an `active` one
  rotate-resume   after a rollback: checks every store against the confirmed
                  --generation and reopens it through a new grant

A source of another purpose or workspace, an alias, an unknown hot journal or
an existing target is refused before anything is written, and refused files
and their sidecars stay byte-identical. A failed step is retried only with
`--resume`, and only by the migration that owns the identity. The owner token
lives in the private migration folder until `activate`; the verification
token never leaves the process.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import secrets
import shutil
import sqlite3
import stat
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.lib.ops import memory_layout as layout  # noqa: E402
from scripts.lib.ops import store_identity, store_state  # noqa: E402

STEPS = ("prepare", "convert", "verify", "install", "verify-only", "cleanup")
ROTATION = ("rotate-prepare", "rotate-restamp", "verify-only")
CONFIRM_ENV = "HY_HOME_ROTATE_CONFIRM"
REQUEST = re.compile(r"[A-Za-z0-9._-]{1,64}\Z")
CORE = ("memory", "sessions", "analysis")
RUNTIME = ("capacity", "forecast", "dispatch")
FILES = ("degraded_log", "analysis_status")
# Columns and store_meta keys convert changes on purpose; verify compares the rest.
DROPPED = {
    ("analysis", "lease"): {"owner", "expires_at"},
    ("analysis", "promotions"): {"generation"},
}
BINDING = {
    "purpose",
    "workspace_id",
    "generation",
    "contract_version",
    "storage_revision",
    "schema_version",
}
REFUSALS = ("normal_write", "late_stop", "old_generation", "outbox_retry")
# The content `rotate-prepare --reset-empty` deletes; every other table,
# trigger, pragma and marker (ingest.seq, verified_through, lease.token) stays.
CONTENT = {
    "memory": ("provenance", "conflicts", "revisions"),
    "sessions": ("events", "sessions", "rekeyed"),
    "analysis": ("runs", "candidates", "promotions"),
    "capacity": ("operations", "allocations"),
    "forecast": ("forecasts", "outcomes"),
    "dispatch": ("leases",),
}
EMPTY_SUFFIX = ":reset-empty"


class Refused(Exception):
    def __init__(self, code: str, detail: str, **extra):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.extra = code, detail, extra


def now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def _later(seconds: float) -> str:
    moment = dt.datetime.now(dt.UTC) + dt.timedelta(seconds=seconds)
    return moment.isoformat(timespec="seconds")


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tables() -> dict:
    from scripts.lib.hooks import session_capture
    from scripts.operations import agent_memory, session_analysis

    return {
        "memory": agent_memory.MEMORY_TABLES,
        "sessions": session_capture.CAPTURE_TABLES,
        "analysis": session_analysis.ANALYSIS_TABLES,
    }


def migration_dir(workspace: Path, request: str) -> Path:
    return Path(workspace) / ".workspace" / request / "migration"


def _store(path: Path, key: str) -> Path:
    """The SQLite file of a key: the dispatch store sits in its folder."""
    if key == "dispatch":
        return path / Path(layout.config()["runtime_stores"]["dispatch"]["file"]).name
    return path


def _private_dir(path: Path) -> None:
    if path.is_symlink():
        raise Refused("PATH_ALIAS", f"{path} is a symbolic link")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)


# Inventory -------------------------------------------------------------------


def _refusal(refused: store_identity.StoreRefused) -> Refused:
    return Refused(refused.code.removeprefix("STORE_"), str(refused))


def _inspect_core(workspace: Path, key: str, path: Path) -> dict:
    """Identify a legacy core store read-only; refuse before any open."""
    try:
        if store_identity._file(path) is None:
            return {"exists": False, "generation": None}
    except store_identity.StoreRefused as refused:
        raise _refusal(refused) from None
    if os.path.lexists(f"{path}-journal"):
        raise Refused(
            "RECOVERY_REQUIRED", f"{path.name} has a journal of unknown state"
        )
    with open(path, "rb") as handle:
        if not handle.read(100).startswith(b"SQLite format 3\0"):
            raise Refused("PURPOSE_MISMATCH", f"{path.name} is not a SQLite store")
    source = sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
    try:
        names = {
            row[0]
            for row in source.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
                " AND name NOT LIKE 'sqlite_%'"
            )
        }
        if names - _tables()[key]:
            raise Refused("PURPOSE_MISMATCH", f"{path.name} holds foreign tables")
        meta = (
            dict(source.execute("SELECT key, value FROM store_meta"))
            if "store_meta" in names
            else {}
        )
        owners = (
            {r[0] for r in source.execute("SELECT DISTINCT workspace_id FROM events")}
            if key == "sessions" and "events" in names
            else set()
        )
        schema = (
            source.execute("PRAGMA user_version").fetchone()[0]
            if key == "sessions"
            else meta.get("schema_version")
        )
    except sqlite3.Error as error:
        name = getattr(error, "sqlite_errorname", "")
        if name.startswith(("SQLITE_BUSY", "SQLITE_LOCKED")):
            raise Refused("BUSY", f"{path.name} is locked") from None
        raise Refused("RECOVERY_REQUIRED", f"{path.name} is unreadable") from None
    finally:
        source.close()
    if meta.get("purpose") not in (None, layout.purpose_of(key)):
        raise Refused("PURPOSE_MISMATCH", f"{path.name} is another purpose")
    # Capture binds every row to the canonical root path it was written from.
    if owners - {str(workspace)}:
        raise Refused("WORKSPACE_MISMATCH", f"{path.name} holds another workspace")
    return {"exists": True, "schema": schema, "generation": meta.get("generation")}


def _inspect_runtime(key: str, path: Path) -> dict:
    store = _store(path, key)
    try:
        state = store_identity.inspect(store, layout.purpose_of(key))
    except store_identity.StoreRefused as refused:
        raise _refusal(refused) from None
    return {"exists": store.exists(), "state": state, "generation": None}


def _walk(directory: Path) -> list[Path]:
    """Every file below a legacy folder; a link anywhere is refused."""
    found = []
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise Refused("PATH_ALIAS", f"{path} is a symbolic link")
        if path.is_file():
            found.append(path)
    return found


def inventory(workspace: Path) -> dict:
    """The read-only plan; raises Refused for a source it may not move."""
    sources, known = [], set()
    for key in CORE + RUNTIME + FILES:
        path = layout.legacy_path(workspace, key)
        if path.parent.is_symlink():
            raise Refused("PATH_ALIAS", f"{path.parent} is a symbolic link")
        if key in CORE:
            info = _inspect_core(workspace, key, path)
        elif key in RUNTIME:
            info = _inspect_runtime(key, path)
        else:
            if path.is_symlink():
                raise Refused("PATH_ALIAS", f"{path} is a symbolic link")
            info = {"exists": path.is_file(), "generation": None}
        files = []
        if key == "dispatch" and path.is_dir():
            files = _walk(path)
        elif path.is_file():
            files = [path]
        rotated = path.with_name(path.name + ".1")
        if key == "degraded_log" and rotated.is_file():
            files.append(rotated)
        known.update(files)
        sidecars = [
            s for s in ("-journal", "-wal", "-shm")
            if os.path.lexists(f"{_store(path, key)}{s}")
        ]  # fmt: skip
        sources.append(
            {
                "key": key,
                "path": str(path.relative_to(workspace)),
                "purpose": layout.purpose_of(key),
                "workspace": str(workspace),
                "size": sum(f.stat().st_size for f in files),
                "sidecars": sidecars,
                **info,
            }
        )
    for lock in (
        layout.legacy_path(workspace, "reconcile_lock"),
        layout.legacy_path(workspace, "capacity").with_name("capacity.lock"),
    ):
        if lock.is_file() and not lock.is_symlink():
            known.add(lock)
    session_root = workspace / layout.config()["legacy"]["session_root"]
    unrecognised = [
        str(p.relative_to(workspace))
        for p in (_walk(session_root) if session_root.is_dir() else [])
        if p not in known
    ]
    return {"sources": sources, "files": sorted(known), "unrecognised": unrecognised}


def collisions(workspace: Path, journal: dict | None) -> list[str]:
    """Canonical targets that exist and that this migration did not place."""
    root = layout.memory_root(workspace)
    owned = set((journal or {}).get("installed_targets", {}))
    keys = ("identity", "sessions", "analysis", *RUNTIME, *FILES, "reconcile_lock")
    found = []
    for key in keys:
        target = root / layout.relative(key)
        relative = str(target.relative_to(workspace))
        if not os.path.lexists(target) or relative in owned:
            continue
        if key == "identity" and journal:
            continue  # this migration's own fence; its owner is checked
        if key == "dispatch" and journal and journal.get("installed_targets"):
            continue  # placed file by file
        found.append(relative)
    return found


# Journal ---------------------------------------------------------------------


class Migration:
    def __init__(self, workspace: Path, request: str):
        self.workspace, self.request = workspace, request
        self.folder = migration_dir(workspace, request)
        self.journal_path = self.folder / "journal.json"
        self.token_path = self.folder / "owner.token"
        self.journal = (
            json.loads(self.journal_path.read_text())
            if self.journal_path.is_file()
            else None
        )

    def save(self) -> None:
        temporary = self.journal_path.with_suffix(".tmp")
        temporary.unlink(missing_ok=True)
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as stream:
            stream.write(json.dumps(self.journal, indent=2, sort_keys=True))
            stream.flush()
            os.fsync(stream.fileno())  # durable before it replaces the record
        os.replace(temporary, self.journal_path)

    @property
    def rotation(self) -> bool:
        return bool(self.journal) and self.journal.get("kind") == "rotation"

    def done(self, step: str) -> bool:
        return bool(self.journal) and step in self.journal["done"]

    @property
    def token(self) -> str:
        return self.token_path.read_text().strip()

    def identity(self) -> dict:
        identity = store_state.load(layout.identity_path(self.workspace))
        if store_state.fingerprint(self.token) != identity["control"]["owner"]:
            raise Refused("TARGET_COLLISION", "the identity has another owner")
        return identity


def _publish_identity(workspace: Path, identity: dict) -> None:
    store_state.save(layout.identity_path(workspace), identity)


# Steps -----------------------------------------------------------------------


def _backup(source: Path, target: Path) -> None:
    """A consistent copy through the backup API, WAL pages included."""
    _private_dir(target.parent)
    target.unlink(missing_ok=True)
    store_identity.create(target)
    reader = sqlite3.connect(source.absolute().as_uri() + "?mode=ro", uri=True)
    writer = sqlite3.connect(target)
    try:
        reader.backup(writer)
        writer.execute("PRAGMA journal_mode=DELETE")
    finally:
        writer.close()
        reader.close()


def _copy(source: Path, target: Path, data: bytes | None = None) -> None:
    _private_dir(target.parent)
    target.unlink(missing_ok=True)
    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(source.read_bytes() if data is None else data)
        stream.flush()
        os.fsync(stream.fileno())


def _fence(m: Migration, drain_seconds: float) -> dict:
    path = layout.identity_path(m.workspace)
    if not os.path.lexists(path):
        _private_dir(path.parent)
        legacy = layout.config()["legacy"]["contract_version"]
        _publish_identity(
            m.workspace,
            store_state.new_identity(str(uuid.uuid4()), legacy, m.token, now()),
        )
    identity = m.identity()
    if identity["state"] in ("uninitialized", "active"):
        identity = store_state.transition(
            identity, "maintenance", m.token, now(),
            drain_until=_later(max(drain_seconds, 1)),
        )  # fmt: skip
        _publish_identity(m.workspace, identity)
    if identity["state"] == "maintenance":
        # ponytail: the drain is a bounded wait for writers admitted before
        # the fence; hooks keep no admission record to drain one by one.
        time.sleep(drain_seconds)
        identity = store_state.transition(identity, "fenced", m.token, now())
        _publish_identity(m.workspace, identity)
    if identity["state"] != "fenced":
        raise Refused("STATE_DISALLOWED", f"identity is {identity['state']}")
    return identity


def prepare(m: Migration, drain_seconds: float) -> dict:
    inventory(m.workspace)
    found = collisions(m.workspace, m.journal)
    if found:
        raise Refused("TARGET_COLLISION", "a target exists", collisions=found)
    if m.journal is None:
        _private_dir(m.folder)
        descriptor = os.open(m.token_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as stream:
            stream.write(secrets.token_hex(32))
        m.journal = {
            "migration_id": m.request,
            "workspace": str(m.workspace),
            "created_at": now(),
            "done": [],
            "failed": None,
        }
        m.save()
    identity = _fence(m, drain_seconds)
    journal = m.journal
    journal.setdefault("old_generation", identity["generation"])
    journal.setdefault("new_generation", identity["generation"] + 1)
    journal["workspace_id"] = identity["workspace_id"]
    plan = inventory(m.workspace)  # again, now that every writer is fenced
    candidate = m.folder / "candidate"
    for source in plan["sources"]:
        key, legacy = source["key"], m.workspace / source["path"]
        target = candidate / layout.relative(key)
        if key in (*CORE, "capacity", "forecast") and source["exists"]:
            _backup(legacy, target)
        elif key == "dispatch" and legacy.is_dir():
            for file in _walk(legacy):
                destination = target / file.relative_to(legacy)
                if file.name == _store(legacy, key).name:
                    _backup(file, destination)
                else:
                    _copy(file, destination)
        elif key == "degraded_log" and source["exists"]:
            data = legacy.read_bytes()  # the last complete line is the mark
            _copy(legacy, target, data[: data.rfind(b"\n") + 1])
            rotated = legacy.with_name(legacy.name + ".1")
            if rotated.is_file():
                _copy(rotated, target.with_name(target.name + ".1"))
        elif key == "analysis_status" and source["exists"]:
            _copy(legacy, target)
    journal["frozen"] = {
        str(file.relative_to(m.workspace)): {
            "digest": _digest(file),
            "mode": stat.S_IMODE(file.lstat().st_mode),
        }
        for file in plan["files"]
    }
    journal["unrecognised"] = plan["unrecognised"]
    return {
        "sources": plan["sources"],
        "frozen": len(journal["frozen"]),
        "unrecognised": plan["unrecognised"],
    }


def _convert_store(m: Migration, key: str, path: Path) -> None:
    journal = m.journal
    target = _store(layout.memory_root(m.workspace) / layout.relative(key), key)
    connection = sqlite3.connect(path, isolation_level=None)
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(store_identity.META)
        meta = dict(connection.execute("SELECT key, value FROM store_meta"))
        values = {
            "purpose": layout.purpose_of(key),
            "generation": str(journal["new_generation"]),
        }
        if key in CORE:
            revision = (
                connection.execute("PRAGMA user_version").fetchone()[0]
                if key == "sessions"
                else meta.get("schema_version", "1")
            )
            values |= {
                "workspace_id": journal["workspace_id"],
                "contract_version": layout.config()["contract_version"],
                "storage_revision": str(revision),
            }
        else:
            # store_identity binds a runtime store to its folder: the new one.
            values |= {
                "workspace_id": store_identity.workspace_of(target),
                "schema_version": meta.get(
                    "schema_version", store_identity.SCHEMA_VERSION
                ),
            }
        connection.executemany(
            "INSERT OR REPLACE INTO store_meta VALUES (?, ?)", values.items()
        )
        if key == "analysis":
            # A run admitted before the switch never resumes; the fencing
            # token keeps counting.
            connection.execute("UPDATE lease SET owner=NULL, expires_at=NULL")
            # The owner binds the outbox still pending at the freeze to the new
            # generation; nothing admitted later is rewrapped.
            columns = {
                r[1] for r in connection.execute("PRAGMA table_info(promotions)")
            }
            if columns and "generation" not in columns:
                connection.execute(
                    "ALTER TABLE promotions ADD COLUMN generation INTEGER"
                )
            if columns:
                connection.execute(
                    "UPDATE promotions SET generation=? WHERE state='pending'",
                    (journal["new_generation"],),
                )
        connection.execute("COMMIT")
    finally:
        connection.close()


def convert(m: Migration) -> dict:
    candidate = m.folder / "candidate"
    converted = []
    for key in CORE + RUNTIME:
        path = _store(candidate / layout.relative(key), key)
        if not path.exists():
            if key not in CORE:
                continue  # a runtime store is created on first use
            _private_dir(path.parent)
            store_identity.create(path)  # an empty core store: its binding only
        _convert_store(m, key, path)
        converted.append(key)
    return {"converted": converted}


def _rows(path: Path) -> dict:
    """Per table: its key columns and every row."""
    connection = sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
    try:
        tables = {}
        for (name,) in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
            " AND name NOT LIKE 'sqlite_%'"
        ).fetchall():
            info = connection.execute(f"PRAGMA table_info({name})").fetchall()
            columns = [row[1] for row in info]
            keys = [row[1] for row in sorted(info, key=lambda r: r[5]) if row[5]]
            rows = [
                dict(zip(columns, row, strict=True))
                for row in connection.execute(f"SELECT * FROM {name}")
            ]
            tables[name] = (keys or columns, columns, rows)
        return tables
    finally:
        connection.close()


def _digest_rows(rows: list[dict], fields: list[str]) -> str:
    """A normalised digest: each row's values in column order, rows sorted."""
    encoded = sorted(
        json.dumps(
            [r[f].hex() if isinstance(r[f], bytes) else r[f] for f in fields],
            sort_keys=True,
        )
        for r in rows
    )
    return hashlib.sha256("\n".join(encoded).encode()).hexdigest()


def _compare(key: str, source: Path, candidate: Path) -> dict:
    before, after = _rows(source), _rows(candidate)
    equal = set(after) - set(before) <= {"store_meta"}
    tables = {}
    for table, (keys, columns, rows) in before.items():
        other = after.get(table, (keys, columns, []))[2]
        if table == "store_meta":
            rows = [r for r in rows if r["key"] not in BINDING]
            other = [r for r in other if r["key"] not in BINDING]
        fields = [c for c in columns if c not in DROPPED.get((key, table), ())]
        summary = {
            "rows": len(rows),
            "key_digest": _digest_rows(rows, keys),
            "row_digest": _digest_rows(rows, fields),
        }
        same = (
            len(other) == len(rows)
            and _digest_rows(other, keys) == summary["key_digest"]
            and _digest_rows(other, fields) == summary["row_digest"]
        )
        tables[table] = {**summary, "equal": same}
        equal = equal and same
    return {"tables": tables, "equal": equal}


def _scalar(path: Path, query: str) -> object:
    try:
        connection = sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
        try:
            row = connection.execute(query).fetchone()
            return row[0] if row else None
        finally:
            connection.close()
    except sqlite3.Error:
        return None


def _counts(path: Path, query: str) -> dict:
    connection = sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
    try:
        return dict(connection.execute(query).fetchall())
    except sqlite3.Error:
        return {}
    finally:
        connection.close()


def _old_memory(m: Migration) -> Path:
    return m.folder / "old" / layout.relative("memory")


def _original(m: Migration, relative: str) -> Path:
    """Where a frozen source is now: the memory store may sit in `old/`."""
    memory = layout.legacy_path(m.workspace, "memory").relative_to(m.workspace)
    if relative == str(memory) and _old_memory(m).exists():
        return _old_memory(m)
    return m.workspace / relative


def _unchanged(m: Migration, code: str = "BUSY") -> None:
    """Every frozen source still holds the bytes it had at the freeze."""
    for relative, frozen in m.journal.get("frozen", {}).items():
        path = _original(m, relative)
        if not path.is_file() or _digest(path) != frozen["digest"]:
            raise Refused(code, f"{relative} changed after the freeze")


def verify(m: Migration) -> dict:
    _unchanged(m)
    candidate = m.folder / "candidate"
    stores, equal = [], True
    for key in CORE + RUNTIME:
        legacy = _store(layout.legacy_path(m.workspace, key), key)
        path = _store(candidate / layout.relative(key), key)
        if not legacy.exists():
            continue
        item = {"key": key, **_compare(key, legacy, path)}
        meta = layout.store_meta(path)
        item["equal"] = (
            item["equal"]
            and meta.get("purpose") == layout.purpose_of(key)
            and meta.get("generation") == str(m.journal["new_generation"])
        )
        if key == "sessions":
            item["cursors"] = {
                "ingest_seq": _scalar(path, "SELECT seq FROM ingest"),
                "verified_through": _scalar(
                    path, "SELECT value FROM capture_meta WHERE key='verified_through'"
                ),
                "transcript_offsets": _scalar(
                    path, "SELECT coalesce(sum(offset), 0) FROM sessions"
                ),
            }
            item["ttl"] = {
                "content_rows": _scalar(
                    path,
                    "SELECT count(*) FROM events WHERE prompt IS NOT NULL"
                    " OR response IS NOT NULL OR tool_result IS NOT NULL",
                ),
                "oldest_event": _scalar(path, "SELECT min(occurred_at) FROM events"),
            }
        if key == "analysis":
            item["cursors"] = {
                "cursor_end": _scalar(path, "SELECT max(cursor_end) FROM runs")
            }
            item["review"] = _counts(
                path, "SELECT decision, count(*) FROM candidates GROUP BY decision"
            )
            item["outbox"] = _counts(
                path, "SELECT state, count(*) FROM promotions GROUP BY state"
            )
        equal = equal and item["equal"]
        stores.append(item)
    for key in FILES:
        legacy = layout.legacy_path(m.workspace, key)
        if legacy.is_file():
            copied = (candidate / layout.relative(key)).read_bytes()
            same = legacy.read_bytes().startswith(copied)
            stores.append({"key": key, "equal": same, "bytes": len(copied)})
            equal = equal and same
    if not equal:
        raise Refused("VERIFY_MISMATCH", "candidate differs from source", stores=stores)
    m.journal["candidates"] = {
        str(p.relative_to(candidate)): _digest(p)
        for p in sorted(candidate.rglob("*"))
        if p.is_file()
    }
    return {"stores": stores}


def install(m: Migration) -> dict:
    _unchanged(m)
    identity = m.identity()
    root = layout.memory_root(m.workspace)
    candidate = m.folder / "candidate"
    journal = m.journal
    found = collisions(m.workspace, journal)
    if found:
        raise Refused("TARGET_COLLISION", "a target exists", collisions=found)
    journal.setdefault("installed_targets", {})
    journal.setdefault("created_dirs", [])
    for relative, digest in journal["candidates"].items():
        source = candidate / relative
        if source.exists() and _digest(source) != digest:
            raise Refused("VERIFY_MISMATCH", f"candidate {relative} changed")
    for name in ("runtime", "logs", "locks"):
        if not (root / name).exists():
            _private_dir(root / name)
            journal["created_dirs"].append(name)
    memory = root / layout.relative("memory")
    old = _old_memory(m)
    if memory.exists() and not old.exists() and not journal.get("memory_moved"):
        _private_dir(old.parent)
        journal["memory_moving"] = True  # durable intent before the move
        m.save()
        os.rename(memory, old)  # the original keeps its bytes and inode
        journal["memory_moved"] = True
    m.save()
    for relative, digest in sorted(journal["candidates"].items()):
        source, target = candidate / relative, root / relative
        if not source.exists():
            continue  # placed before an interruption
        for parent in reversed(Path(relative).parents[:-1]):
            if not (root / parent).exists():
                _private_dir(root / parent)
                journal["created_dirs"].append(str(parent))
        os.replace(source, target)
        journal["installed_targets"][str(target.relative_to(m.workspace))] = digest
        m.save()
    switched = {
        **identity,
        "contract_version": layout.config()["contract_version"],
        "generation": journal["new_generation"],
        "state": "fenced",
    }
    _publish_identity(m.workspace, store_state.validate(switched))
    modes = journal.setdefault("modes", {})
    for relative, frozen in journal["frozen"].items():
        path = _original(m, relative)
        if relative in modes or (
            path == m.workspace / relative
            and (relative in journal["installed_targets"])
        ):
            continue  # that path now holds an installed store, left writable
        if path.exists():
            modes[relative] = frozen["mode"]
            os.chmod(path, 0o400)
    m.save()
    session_root = m.workspace / layout.config()["legacy"]["session_root"]
    if session_root.is_dir():
        modes.setdefault(session_root.name, stat.S_IMODE(session_root.stat().st_mode))
        os.chmod(session_root, 0o500)
    return {"installed": sorted(journal["installed_targets"])}


@contextlib.contextmanager
def _environment(**values):
    saved = {key: os.environ.get(key) for key in values}
    os.environ.update(values)
    try:
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _disposable(m: Migration, run: str) -> Path:
    """A copy of the installed root; only the runtime folder bindings change."""
    root = layout.memory_root(m.workspace)
    copy_root = m.folder / "verify" / run / root.name
    _private_dir(copy_root)
    for path in sorted(root.rglob("*")):
        target = copy_root / path.relative_to(root)
        if path.is_dir():
            _private_dir(target)
        elif path.suffix == ".sqlite3":
            _backup(path, target)
        elif path.is_file() and not path.name.endswith(".lock"):
            _copy(path, target)
    for key in RUNTIME:
        store = _store(copy_root / layout.relative(key), key)
        if store.exists():
            connection = sqlite3.connect(store)
            connection.execute(
                "UPDATE store_meta SET value=? WHERE key='workspace_id'",
                (store_identity.workspace_of(store),),
            )
            connection.commit()
            connection.close()
    return copy_root


def _representative(m: Migration, copy_root: Path, token: str) -> dict:
    """Representative operations with the token, then the refusals without it."""
    from scripts.lib.hooks import session_capture as capture
    from scripts.lib.ops.memory_capacity import MemoryCapacity
    from scripts.operations import agent_memory as memory
    from scripts.operations import session_analysis as analysis

    workspace = str(m.workspace)
    old, new = m.journal["old_generation"], m.journal["new_generation"]
    store = copy_root / layout.relative("memory")
    checks = {}

    def put(connection, **values):
        values.setdefault("source_refs", ["memory-layout-verify"])
        return memory.put(
            connection, expected_revision=0, workspace_id=workspace, **values
        )

    with _environment(HY_HOME_VERIFY_TOKEN=token):
        layout.admit(copy_root, "memory", "read")
        if not (copy_root / layout.relative("capacity")).exists():
            MemoryCapacity(store, new).reconcile()
        connection = memory.connect(store, new)
        try:
            connection.execute("SELECT count(*) FROM revisions").fetchone()
            checks["read"] = "observed"
            put(connection, memory_id="memory-layout-verify", tier="short-term",
                owner="memory-layout-verify", body="verification write")  # fmt: skip
            checks["write"] = "observed"
        finally:
            connection.close()
        before = capture.status(copy_root)["events"]
        capture.enqueue(
            "UserPromptSubmit",
            {"session_id": "memory-layout-verify", "prompt": "verification"},
            "claude",
            copy_root,
            workspace,
            new,
        )
        after = capture.status(copy_root)["events"]
        checks["hook"] = "observed" if after == before + 1 else "failed"
        status = analysis.run(copy_root, "manual")
        cursor = _scalar(
            copy_root / layout.relative("analysis"), "SELECT max(cursor_end) FROM runs"
        )
        seq = _scalar(copy_root / layout.relative("sessions"), "SELECT seq FROM ingest")
        checks["incremental_capture"] = (
            "observed"
            if status.get("state") not in ("failed", "skipped") and cursor == seq
            else "failed"
        )
        pending = analysis.candidates(copy_root, False)
        if pending:
            # The check proves the promote path, not that every real candidate
            # fits the memory record limits, so use the one with fewest events.
            smallest = min(pending, key=lambda c: len(c["source_event_ids"] or []))
            analysis.decide(
                copy_root,
                smallest["candidate_id"],
                "accepted",
                "memory-layout-verify",
            )

            def writer(request):
                target = memory.connect(store, new)
                try:
                    return put(target, memory_id=request["memory_id"], tier="long-term",
                               kind="experience", owner=request["owner"],
                               body=request["body"], source_refs=request["source_refs"],
                               request_key=request["request_key"])  # fmt: skip
                finally:
                    target.close()

            promoted = analysis.promote(copy_root, writer=writer)["promoted"]
            checks["review_promote"] = "observed" if promoted else "failed"
        else:
            checks["review_promote"] = "not_observed: no pending candidate"
        for name, key in (("old_generation", "sessions"), ("outbox_retry", "analysis")):
            try:
                layout.admit(copy_root, key, "write", generation=old)
                checks[name] = "accepted"
            except layout.LayoutError:
                checks[name] = "refused"
    with _environment(HY_HOME_VERIFY_TOKEN=""):
        try:
            memory.connect(store, new).close()
            checks["normal_write"] = "accepted"
        except memory.MemoryStoreError:
            checks["normal_write"] = "refused"
        try:
            # A Stop admitted in the old generation arrives late.
            capture.enqueue("Stop", {"session_id": "memory-layout-verify"}, "claude",
                            copy_root, workspace, old)  # fmt: skip
            checks["late_stop"] = "accepted"
        except OSError:
            checks["late_stop"] = "refused"
    return checks


def verify_only(m: Migration) -> dict:
    identity = m.identity()
    if not (
        layout.canonical(identity)
        and identity["generation"] == m.journal["new_generation"]
    ):
        raise Refused("STATE_DISALLOWED", "install has not switched the identity")
    if identity["state"] == "verify_only":
        identity = store_state.transition(identity, "fenced", m.token, now())
        _publish_identity(m.workspace, identity)
    settings = json.loads(layout.PROFILE.read_text())["verification"]
    token, run = secrets.token_hex(32), uuid.uuid4().hex[:12]
    grant = store_state.VerifyGrant(
        token, run, tuple(settings["operations"]),
        _later(settings["token_minutes"] * 60),
    )  # fmt: skip
    identity = store_state.transition(
        identity, "verify_only", m.token, now(),
        generation=m.journal["new_generation"], verify=grant,
    )  # fmt: skip
    _publish_identity(m.workspace, identity)
    try:
        checks = _representative(m, _disposable(m, run), token)
    except Exception as error:
        checks = {"error": f"{type(error).__name__}: {str(error)[:200]}"}
    finally:
        shutil.rmtree(m.folder / "verify" / run, ignore_errors=True)
    passed = all(
        value in ("observed", "refused") or value.startswith("not_observed")
        for value in checks.values()
    ) and all(checks.get(name) == "refused" for name in REFUSALS)
    if not passed:
        identity = store_state.transition(identity, "fenced", m.token, now())
        _publish_identity(m.workspace, identity)
        raise Refused("VERIFY_MISMATCH", "representative checks failed", checks=checks)
    return {"run_id": run, "checks": checks}


def _remove_owned(m: Migration, relative: str, digest: str, kept: list) -> None:
    path = m.workspace / relative
    if not path.exists():
        return
    if _digest(path) != digest:
        kept.append(relative)  # changed since recorded: not this migration's
        return
    path.unlink()


def cleanup(m: Migration) -> dict:
    if m.identity()["state"] != "verify_only":
        raise Refused("STATE_DISALLOWED", "cleanup follows an accepted verify-only")
    session_root = m.workspace / layout.config()["legacy"]["session_root"]
    if session_root.is_dir():
        os.chmod(session_root, 0o700)
    # Durable before the first unlink: from here a rollback resumes the new
    # generation instead of restoring copies that may already be gone.
    m.journal["cleanup_started"] = True
    m.save()
    old = _old_memory(m)
    if old.exists():
        os.chmod(old, 0o600)
    kept = []
    for relative, frozen in m.journal["frozen"].items():
        if relative in m.journal["installed_targets"]:
            path = _original(m, relative)
            if path != m.workspace / relative and _digest(path) == frozen["digest"]:
                path.unlink()  # the moved original of an in-place store
            continue
        _remove_owned(m, relative, frozen["digest"], kept)
    kept += [p for p in m.journal["unrecognised"] if (m.workspace / p).exists()]
    if session_root.is_dir():
        for folder in sorted(
            (p for p in session_root.rglob("*") if p.is_dir()), reverse=True
        ):
            with contextlib.suppress(OSError):
                folder.rmdir()
        with contextlib.suppress(OSError):
            session_root.rmdir()  # only when nothing unrecognised is left
    for name in ("candidate", "old", "verify"):
        shutil.rmtree(m.folder / name, ignore_errors=True)
    return {
        "removed": len(m.journal["frozen"]) - len(kept),
        "kept": sorted(set(kept)),
    }


def _tolerated(line: str, since: str) -> bool:
    """A fence refusal logged after the fence: a hook that wrote nothing.
    Provisional owner default (TSK-0071); every other line is content."""
    from scripts.lib.hooks.session_capture import GATE_REFUSED

    stamp, _, rest = line.partition(" ")
    try:
        after = dt.datetime.fromisoformat(stamp) >= dt.datetime.fromisoformat(since)
    except (ValueError, TypeError):
        return False
    return after and rest.split(" ", 1)[0] == GATE_REFUSED


def _set_aside_refusals(m: Migration) -> None:
    """Move a log of only tolerated refusals into the snapshot, so the new
    generation's analysis, which starts at offset 0, never reads them.

    ponytail: a hook line appended between the read and the rename moves
    unchecked; it can only be another fence refusal while the identity is
    not active.
    """
    root = layout.memory_root(m.workspace)
    log = _reset_paths(root)["log"]
    since = m.journal["fenced_at"]
    for relative in (log, f"{log}.1"):  # a fenced hook may rotate its log
        try:
            lines = [x for x in (root / relative).read_text().splitlines() if x.strip()]
        except (FileNotFoundError, UnicodeDecodeError):
            continue  # absent, or counted as content by `_left`
        if lines and all(_tolerated(line, since) for line in lines):
            _move(m, [relative], f"gate_refused-{time.time_ns()}")


def _stamp_cutoff(m: Migration) -> None:
    """Move the source cutoff to now, so prompts of the fenced window are
    never re-collected either; the gate then checks this value."""
    cutoff = int(time.time())
    m.journal["activated_cutoff"] = cutoff
    m.save()
    store = layout.store_file(layout.memory_root(m.workspace), "sessions")
    connection = sqlite3.connect(store, isolation_level=None)
    try:
        connection.execute(
            "UPDATE capture_meta SET value=? WHERE key='source_cutoff'", (cutoff,)
        )
    finally:
        connection.close()


def _left(m: Migration) -> dict:
    """What a reset generation must not hold before `activate`."""
    root = layout.memory_root(m.workspace)
    paths = _reset_paths(root)
    counts = {}
    for key, tables in CONTENT.items():
        store = layout.store_file(root, key)
        if not store.exists():
            continue
        for table in tables:
            count = _scalar(store, f"SELECT count(*) FROM {table}")
            if count != 0:
                counts[f"{key}.{table}"] = count
    cutoff = _scalar(
        layout.store_file(root, "sessions"),
        "SELECT value FROM capture_meta WHERE key='source_cutoff'",
    )
    if cutoff != m.journal.get("activated_cutoff", m.journal["source_cutoff"]):
        counts["sessions.source_cutoff"] = cutoff
    for relative in paths["moved"]:
        if os.path.lexists(root / relative):
            counts[relative] = 1
    for folder in (paths["runs"], paths["native"]):
        count = len(list((root / folder).glob("*")))
        if count:
            counts[folder] = count
    unknown = _unknown(root)
    if unknown:
        counts["unknown"] = unknown
    return counts


def activate(m: Migration) -> dict:
    identity = m.identity()
    last = "verify-only" if m.rotation else "cleanup"
    if not m.done(last):
        raise Refused("STATE_DISALLOWED", f"activate follows {last}")
    root = layout.memory_root(m.workspace)
    for key in CORE + RUNTIME:
        store = layout.store_file(root, key)
        layout.check_store(store, key, identity)
        if store.exists() and (
            stat.S_IMODE(store.stat().st_mode) != 0o600 or not os.access(store, os.W_OK)
        ):
            raise Refused(
                "STATE_DISALLOWED", f"{store.name} is not a writable 0600 store"
            )
    if not (
        identity["state"] == "active"
        and identity["generation"] == m.journal["new_generation"]
    ):
        if m.journal.get("reset_empty"):  # checked only, never deleted
            # No external verify token writes after the count: a fresh
            # in-process grant replaces it, as `rotate_resume` opens one.
            if identity["state"] == "verify_only":
                identity = store_state.transition(identity, "fenced", m.token, now())
                _publish_identity(m.workspace, identity)
            grant = store_state.VerifyGrant(
                secrets.token_hex(32), "activate", ("read",), _later(60)
            )
            identity = store_state.transition(
                identity, "verify_only", m.token, now(),
                generation=m.journal["new_generation"], verify=grant,
            )  # fmt: skip
            _publish_identity(m.workspace, identity)
            _set_aside_refusals(m)
            _stamp_cutoff(m)
            left = _left(m)
            if left:
                raise Refused("VERIFY_MISMATCH", "content after the reset", counts=left)
        _publish_identity(
            m.workspace, store_state.transition(identity, "active", m.token, now())
        )
    # Published before a crash: the same owner only finishes the cleanup.
    m.token_path.unlink(missing_ok=True)
    shutil.rmtree(m.folder / "snapshot", ignore_errors=True)
    return {}


def rollback(m: Migration) -> dict:
    journal = m.journal
    if journal.get("cleanup_started") or m.done("cleanup"):
        # Old copies may be gone: resume the same generation, never restore.
        return {"resumed": verify_only(m)}
    m.identity()
    # Nothing is removed unless every original is still whole.
    _unchanged(m, "RECOVERY_REQUIRED")
    root = layout.memory_root(m.workspace)
    for relative, mode in journal.get("modes", {}).items():
        target = _original(m, relative)
        if target.exists():
            os.chmod(target, mode)
    kept = []
    for relative, digest in journal.get("installed_targets", {}).items():
        _remove_owned(m, relative, digest, kept)
    old = _old_memory(m)
    memory = root / layout.relative("memory")
    if old.exists():  # decided from the file system, not from a flag
        if memory.exists():
            raise Refused("RECOVERY_REQUIRED", f"{memory} is not the installed copy")
        os.rename(old, memory)
    for name in sorted(journal.get("created_dirs", []), key=len, reverse=True):
        with contextlib.suppress(OSError):
            (root / name).rmdir()
    # `prepare` refuses an existing identity, so the state before it had none.
    layout.identity_path(m.workspace).unlink(missing_ok=True)
    if old.exists():
        raise Refused("RECOVERY_REQUIRED", f"{old} was not restored")
    m.journal = None
    shutil.rmtree(m.folder)
    return {"restored": "the state before prepare", "kept": kept}


# Rotation --------------------------------------------------------------------


def confirm_value(identity: dict, empty: bool = False) -> str:
    """The value the owner sets to confirm a rotation of exactly this identity;
    a reset has its own, so a plain confirmation never empties anything."""
    workspace, generation = identity["workspace_id"], identity["generation"]
    value = f"{workspace}:{generation}:{identity['control']['owner']}"
    return value + (EMPTY_SUFFIX if empty else "")


def _claim(
    m: Migration, reason: str | None, empty: bool = False, generation=None
) -> None:
    """Re-own the live identity under its exclusive lock, once confirmed.

    The canonical identity keeps the fingerprint of a token `activate`
    deleted, so nobody owns it. Only an active canonical identity whose
    workspace, generation and owner fingerprint the operator confirmed is
    re-owned, with the reason recorded first; a resumed claim re-owns only the
    identity its journal recorded.
    """
    path = layout.identity_path(m.workspace)
    if path.is_symlink() or not path.is_file():
        raise Refused("STATE_DISALLOWED", "no canonical identity to rotate")

    def change(identity: dict) -> dict:
        if m.journal is None:
            if not layout.canonical(identity) or identity["state"] != "active":
                raise Refused(
                    "STATE_DISALLOWED", "rotation needs an active canonical identity"
                )
            expected = confirm_value(identity, empty)
            if os.environ.get(CONFIRM_ENV) != expected:
                raise Refused(
                    "CONFIRM_REQUIRED",
                    f"set {CONFIRM_ENV} to confirm this identity",
                    confirm=expected,
                )
            if empty and generation != identity["generation"] + 1:
                raise Refused(
                    "STALE_GENERATION",
                    f"--reset-empty needs --generation {identity['generation'] + 1}",
                )
            if not (reason or "").strip():
                raise Refused("REASON_REQUIRED", "a rotation records its reason")
            _private_dir(m.folder)
            m.token_path.unlink(missing_ok=True)  # a claim that never journalled
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            with os.fdopen(os.open(m.token_path, flags, 0o600), "w") as stream:
                stream.write(secrets.token_hex(32))
            m.journal = {
                "kind": "rotation",
                "migration_id": m.request,
                "workspace": str(m.workspace),
                "created_at": now(),
                "reason": reason.strip(),
                "original": identity,
                "workspace_id": identity["workspace_id"],
                "old_generation": identity["generation"],
                "new_generation": identity["generation"] + 1,
                "done": [],
                "failed": None,
            }
            if empty:  # fixed once; later steps read the journal, not a flag
                m.journal.update(reset_empty=True, source_cutoff=int(time.time()))
            m.save()  # the reason and the identity before any change
        elif identity["control"]["owner"] == store_state.fingerprint(m.token):
            return identity
        elif identity != m.journal["original"]:
            raise Refused("TARGET_COLLISION", "the identity changed since the claim")
        owner = store_state.fingerprint(m.token)
        return {**identity, "control": {**identity["control"], "owner": owner}}

    store_state.update(path, change)


def _live_run(run: Path) -> bool:
    """A dispatch run that may still work: a process record, a worktree, or a
    dispatcher that is not provably gone. Only a finished run may be moved."""
    from scripts.lib.ops.environment_admission import process_status

    if run.is_symlink() or not run.is_dir() or any(run.glob("*.process.json")):
        return True
    tree = run / "wt"
    if os.path.lexists(tree) and (not tree.is_dir() or any(tree.iterdir())):
        return True
    owner = run / "dispatcher.json"
    if not os.path.lexists(owner):
        return False
    try:
        return process_status(json.loads(owner.read_text())) != "absent"
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return True


def _reset_paths(root: Path) -> dict:
    """The memory root's names a reset knows: the files it moves, the run
    and native folders, and every name it keeps."""

    def name(key: str) -> str:
        return str(layout.path(root, key).relative_to(root))

    dispatch = name("dispatch")
    log = name("degraded_log")
    moved = [log, f"{log}.1", name("analysis_status"), f"{dispatch}/cancel"]
    stores = [str(layout.store_file(root, k).relative_to(root)) for k in CONTENT]
    kept = {layout.config()["identity"], *stores}
    kept |= {f"{s}{suffix}" for s in stores for suffix in ("-journal", "-wal", "-shm")}
    for path in (*moved, *kept, name("reconcile_lock")):
        kept.update(str(p) for p in Path(path).parents if str(p) != ".")
    return {
        "log": log,
        "moved": moved,
        "known": kept | set(moved),
        "runs": f"{dispatch}/runs",
        "native": f"{dispatch}/native",
    }


def _unknown(root: Path) -> list[str]:
    """Entries a reset would neither keep nor move; it never deletes them."""
    paths = _reset_paths(root)
    found = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if (
            str(relative) in paths["known"]
            or path.name.endswith(".lock")
            or relative.is_relative_to(paths["runs"])
            or relative.is_relative_to(paths["native"])
        ):
            continue
        found.append(str(relative))
    return found


def _movable(root: Path) -> list[str]:
    paths = _reset_paths(root)
    runs = sorted(str(p.relative_to(root)) for p in (root / paths["runs"]).glob("*"))
    return [p for p in paths["moved"] if os.path.lexists(root / p)] + runs


def _move(m: Migration, entries: list[str], folder: str, back: bool = False) -> None:
    """Move entries into a snapshot folder or back. The file system is the
    record: a moved entry is in exactly one place, never in both. A source
    in neither place was already moved, or was dropped before the move
    (a fenced hook unlinks a stale rotated log); there is nothing to keep."""
    root = layout.memory_root(m.workspace)
    saved = m.folder / "snapshot" / folder
    for relative in entries:
        source, target = root / relative, saved / relative
        if back:
            source, target = target, source
        if not os.path.lexists(source):
            continue
        if os.path.lexists(target):
            raise Refused("RECOVERY_REQUIRED", f"{relative} exists in both places")
        _private_dir(target.parent)
        os.rename(source, target)
        _sync_dir(source.parent)
        _sync_dir(target.parent)


def _pending(root: Path, empty: bool = False) -> list[str]:
    """Work a rotation would carry across generations: it must finish first.
    A reset also refuses anything it would otherwise drop.

    ponytail: native dispatch leases live in the user's state folder, outside
    the workspace; the owner stops native runs before `rotate-prepare`.
    """
    found = []
    # The canonical names, read before the identity is checked.
    leases = _store(root / layout.relative("dispatch"), "dispatch")
    if leases.exists():
        count = _scalar(
            leases,
            "SELECT count(*) FROM leases WHERE holder IS NOT NULL"
            f" AND expires > {time.time()}",
        )
        if count:
            found.append(f"{count} unexpired dispatch lease(s)")
    capacity = root / layout.relative("capacity")
    if capacity.exists():
        count = _scalar(
            capacity, "SELECT count(*) FROM operations WHERE state='pending'"
        )
        if count:
            found.append(f"{count} pending capacity operation(s)")
    if not empty:
        return found
    analysis = root / layout.relative("analysis")
    for query, what in (
        ("SELECT count(*) FROM promotions WHERE state='pending'", "pending promotion"),
        (
            "SELECT count(*) FROM lease WHERE owner IS NOT NULL"
            f" AND expires_at > '{now()}'",
            "live analysis lease",
        ),
    ):
        count = _scalar(analysis, query) if analysis.exists() else 0
        if count:
            found.append(f"{count} {what}(s)")
    paths = _reset_paths(root)
    live = [p.name for p in (root / paths["runs"]).glob("*") if _live_run(p)]
    if live:
        found.append("dispatch run(s) not finished: " + ", ".join(sorted(live)))
    native = list((root / paths["native"]).glob("*"))
    if native:
        found.append(f"{len(native)} native dispatch claim(s)")
    return found


def _foreign_events(root: Path) -> int:
    """Events of another workspace in the sessions store (D04A)."""
    store = layout.store_file(root, "sessions")
    if not store.exists():
        return 0
    connection = sqlite3.connect(store.absolute().as_uri() + "?mode=ro", uri=True)
    try:
        return connection.execute(
            "SELECT count(*) FROM events WHERE workspace_id <> ?", (str(root.parent),)
        ).fetchone()[0]
    except sqlite3.Error:
        return 0  # no events table: nothing to empty there
    finally:
        connection.close()


def _refuse_pending(root: Path, empty: bool = False) -> None:
    found = _pending(root, empty)
    if found:
        raise Refused("BUSY", "finish or expire first: " + ", ".join(found))
    if empty and _foreign_events(root):
        raise Refused("WORKSPACE_MISMATCH", "sessions holds another workspace's events")
    unknown = _unknown(root) if empty else []
    if unknown:
        raise Refused(
            "TARGET_COLLISION", "a reset leaves no unknown entry", paths=unknown
        )


def _sync_dir(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _snapshot(store: Path, target: Path) -> str:
    """The store's bytes under a SHARED lock, so no writer commits meanwhile."""
    reader = sqlite3.connect(
        store.absolute().as_uri() + "?mode=ro", uri=True, isolation_level=None
    )
    try:
        reader.execute("BEGIN")
        reader.execute("SELECT count(*) FROM sqlite_master").fetchone()
        before = _digest(store)
        _copy(store, target)
        after = _digest(store)
        reader.execute("COMMIT")
    finally:
        reader.close()
    if before != after or _digest(target) != before:
        raise Refused("BUSY", f"{store.name} changed during its snapshot")
    _sync_dir(target.parent)
    return before


def rotate_prepare(
    m: Migration,
    drain_seconds: float,
    reason: str | None,
    empty: bool = False,
    generation: int | None = None,
) -> dict:
    root = layout.memory_root(m.workspace)
    if m.journal is None:
        _refuse_pending(root, empty)  # before any change
    _claim(m, reason, empty, generation)
    identity = _fence(m, drain_seconds)
    empty = bool(m.journal.get("reset_empty"))
    _refuse_pending(root, empty)  # again, once every writer is fenced
    if empty and "moved" not in m.journal:
        # From the claim on, a refused hook logs `gate_refused` lines.
        m.journal.update(fenced_at=m.journal["created_at"], moved=_movable(root))
        m.save()  # the list first, so a resumed prepare finishes the moves
    if empty:
        # Right after the fence: the logs, status and finished runs are
        # captured before fenced hooks can rotate or drop a log. On a resume,
        # a log of only fence refusals written since steps aside first.
        _set_aside_refusals(m)
        _move(m, m.journal["moved"], "moved")
    snapshot = m.journal.setdefault("snapshot", {})
    for key in CORE + RUNTIME:
        store = layout.store_file(root, key)
        relative = str(store.relative_to(root))
        if relative in snapshot or not store.exists():
            continue
        layout.check_store(store, key, identity)  # every store is current
        if any(os.path.lexists(f"{store}{s}") for s in ("-journal", "-wal")):
            raise Refused("RECOVERY_REQUIRED", f"{store.name} has a sidecar")
        digest = _snapshot(store, m.folder / "snapshot" / relative)
        snapshot[relative] = {"key": key, "digest": digest}
        m.save()
    return {
        "old_generation": m.journal["old_generation"],
        "snapshot": sorted(snapshot),
    }


def _empty(m: Migration, key: str, connection) -> None:
    """Delete a store's content rows inside the re-stamp transaction."""
    if (
        key == "sessions"
        and connection.execute(
            "SELECT 1 FROM events WHERE workspace_id <> ? LIMIT 1", (str(m.workspace),)
        ).fetchone()
    ):
        raise Refused("WORKSPACE_MISMATCH", "sessions holds another workspace's events")
    if (
        key == "analysis"
        and connection.execute(
            "SELECT 1 FROM promotions WHERE state='pending' LIMIT 1"
        ).fetchone()
    ):
        raise Refused("BUSY", "a promotion is pending; it is never dropped")
    if key == "forecast":  # append-only: the DELETE guards come back below
        for trigger in ("forecasts_no_delete", "outcomes_no_delete"):
            connection.execute(f"DROP TRIGGER IF EXISTS {trigger}")
    for table in CONTENT[key]:
        connection.execute(f"DELETE FROM {table}")
    if key == "forecast":
        from scripts.operations import task_forecast

        for statement in task_forecast.SCHEMA:
            connection.execute(statement)
    if key == "sessions":
        connection.execute(
            "INSERT OR REPLACE INTO capture_meta VALUES ('source_cutoff', ?)",
            (m.journal["source_cutoff"],),
        )


def _restamp_store(m: Migration, key: str, path: Path) -> None:
    """Only the generation changes, as `convert` binds it, in one transaction;
    a reset empties the store in that same transaction."""
    new = m.journal["new_generation"]
    empty = bool(m.journal.get("reset_empty"))
    connection = sqlite3.connect(path, isolation_level=None)
    try:
        if empty:
            connection.execute("PRAGMA secure_delete=ON")
        connection.execute("BEGIN IMMEDIATE")
        if empty:
            _empty(m, key, connection)
        connection.execute(
            "UPDATE store_meta SET value=? WHERE key='generation'", (str(new),)
        )
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        if key == "analysis" and "lease" in tables:
            # As in `convert`: a run admitted before the fence never resumes.
            connection.execute("UPDATE lease SET owner=NULL, expires_at=NULL")
        if key == "analysis" and "promotions" in tables:
            # The owner binds the outbox pending at the fence, as `convert`.
            columns = {
                r[1] for r in connection.execute("PRAGMA table_info(promotions)")
            }
            if "generation" not in columns:
                connection.execute(
                    "ALTER TABLE promotions ADD COLUMN generation INTEGER"
                )
            connection.execute(
                "UPDATE promotions SET generation=? WHERE state='pending'", (new,)
            )
        connection.execute("COMMIT")
    finally:
        connection.close()


def _roll_back_own_journal(store: Path, digest: str) -> None:
    """Undo a re-stamp transaction a crash interrupted; only the owner writes
    a fenced store, so the hot journal is ours and must restore the snapshot."""
    connection = sqlite3.connect(store, isolation_level=None)
    try:
        connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
    finally:
        connection.close()
    if os.path.lexists(f"{store}-journal") or _digest(store) != digest:
        raise Refused(
            "RECOVERY_REQUIRED", f"{store.name} did not roll back to its snapshot"
        )


def rotate_restamp(m: Migration) -> dict:
    identity = m.identity()
    journal = m.journal
    if journal.get("reset_empty") and identity["state"] != "fenced":
        raise Refused(
            "STATE_DISALLOWED", f"a reset needs fenced, not {identity['state']}"
        )
    root = layout.memory_root(m.workspace)
    done = journal.setdefault("restamped", [])
    new = journal["new_generation"]
    for relative, entry in sorted(journal["snapshot"].items()):
        if relative in done:
            continue
        store = root / relative
        if os.path.lexists(f"{store}-journal"):
            _roll_back_own_journal(store, entry["digest"])
        # A store committed before a crash, ahead of its record, is ours.
        if layout.store_meta(store).get("generation") != str(new):
            if _digest(store) != entry["digest"]:
                raise Refused("BUSY", f"{relative} changed after the fence")
            _restamp_store(m, entry["key"], store)
        done.append(relative)
        m.save()
    if identity["generation"] != new:
        identity = store_state.validate({**identity, "generation": new})
        _publish_identity(m.workspace, identity)  # the switch, still fenced
    for key in CORE + RUNTIME:
        layout.check_store(layout.store_file(root, key), key, identity)
    return {"restamped": sorted(done)}


def rotate_rollback(m: Migration) -> dict:
    """Before activate: every store as before the claim, the identity `fenced`.

    D16: the restored copy is checked in `fenced`; the old admission is never
    reactivated here, and an identity that is already `active` (a writer may
    have started) is never restored over. `rotate-resume` reopens it.
    """
    journal = m.journal
    if journal.get("rolled_back_at"):
        return {"already": True, "next": "rotate-resume"}
    path = layout.identity_path(m.workspace)
    identity = store_state.load(path)
    if identity == journal["original"]:
        # Nothing was claimed, so nothing changed: close the rotation.
        journal.update(aborted_at=now(), complete=True, failed=None)
        m.save()
        m.token_path.unlink(missing_ok=True)
        return {"aborted": "the identity was never claimed"}
    m.identity()  # only the rotation's own owner restores
    if identity["state"] == "active":
        raise Refused(
            "STATE_DISALLOWED", "the identity is active; it is never restored over"
        )
    root = layout.memory_root(m.workspace)
    saved = m.folder / "snapshot"
    snapshot = journal.get("snapshot", {})
    for relative, entry in snapshot.items():
        if _digest(saved / relative) != entry["digest"]:
            raise Refused("RECOVERY_REQUIRED", f"the snapshot of {relative} changed")
    for relative, entry in snapshot.items():
        store = root / relative
        if not store.exists() or _digest(store) != entry["digest"]:
            staged = store.with_name(store.name + ".rollback")
            _copy(saved / relative, staged)
            os.replace(staged, store)
            _sync_dir(store.parent)
        if _digest(store) != entry["digest"]:
            raise Refused("RECOVERY_REQUIRED", f"{relative} was not restored")
        # The verified bytes predate any interrupted re-stamp transaction.
        Path(f"{store}-journal").unlink(missing_ok=True)
    left = [r for r in snapshot if os.path.lexists(f"{root / r}-journal")]
    if left:
        raise Refused("RECOVERY_REQUIRED", "a journal is left", stores=left)
    if journal.get("fenced_at"):  # a reset that reached its fence
        _set_aside_refusals(m)  # a fenced hook's log never blocks the restore
    _move(m, journal.get("moved", []), "moved", back=True)  # never overwrites
    original, owner = journal["original"], store_state.fingerprint(m.token)
    fenced = {
        **original,
        "state": "fenced",
        "control": {"owner": owner, "drain": None, "verify": None},
    }
    store_state.update(path, lambda _: store_state.validate(fenced))
    journal.update(rolled_back_at=now(), failed=None)
    m.save()
    return {
        "restored": f"generation {journal['old_generation']}",
        "next": "rotate-resume",
    }


def rotate_resume(m: Migration, generation: int | None) -> dict:
    """After a rollback: reopen at the generation the owner fixed, confirmed.

    Every store binding is checked against that generation, and the identity
    moves `fenced` -> `verify_only` -> `active` with a new grant, never the old
    admission; the token and snapshots then go, and the journal stays.
    """
    journal = m.journal
    if not journal.get("rolled_back_at"):
        raise Refused("STATE_DISALLOWED", "rotate-resume follows a rollback")
    identity = m.identity()
    if identity["state"] != "fenced":
        raise Refused("STATE_DISALLOWED", f"identity is {identity['state']}")
    if generation is None:
        raise Refused("STATE_DISALLOWED", "rotate-resume needs --generation")
    expected = confirm_value({**identity, "generation": generation})
    if os.environ.get(CONFIRM_ENV) != expected:
        raise Refused(
            "CONFIRM_REQUIRED",
            f"set {CONFIRM_ENV} to confirm generation {generation}",
            confirm=expected,
        )
    if generation != identity["generation"]:
        raise Refused(
            "STALE_GENERATION",
            f"the restored stores carry generation {identity['generation']}",
        )
    root = layout.memory_root(m.workspace)
    for key in CORE + RUNTIME:
        layout.check_store(layout.store_file(root, key), key, identity)
    grant = store_state.VerifyGrant(
        secrets.token_hex(32), "rotate-resume", ("read",), _later(60)
    )
    identity = store_state.transition(
        identity, "verify_only", m.token, now(), generation=generation, verify=grant
    )
    _publish_identity(m.workspace, identity)
    _publish_identity(
        m.workspace, store_state.transition(identity, "active", m.token, now())
    )
    m.token_path.unlink(missing_ok=True)
    shutil.rmtree(m.folder / "snapshot", ignore_errors=True)
    journal.update(resumed_at=now(), resumed_generation=generation, complete=True)
    return {"resumed": generation}


ACTIONS = {
    "rotate-restamp": rotate_restamp,
    "convert": convert,
    "verify": verify,
    "install": install,
    "verify-only": verify_only,
    "cleanup": cleanup,
}


@contextlib.contextmanager
def _locked(workspace: Path, request: str, create: bool = False):
    """The migration folder's lock; `create` makes the folder first, so a
    rotation's claim already runs under it, and removes it again when the
    step leaves no journal."""
    folder = migration_dir(workspace, request)
    made = []
    if create:
        for path in (folder.parent.parent, folder.parent, folder):
            if not path.exists():
                _private_dir(path)
                made.append(path)
    if not folder.is_dir():
        yield Migration(workspace, request)
        return
    descriptor = os.open(folder / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    m = None
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Refused("BUSY", "another run of this migration holds it") from None
        m = Migration(workspace, request)
        yield m
    finally:
        os.close(descriptor)
        if made and (m is None or m.journal is None):
            (folder / "lock").unlink(missing_ok=True)
            for path in reversed(made):
                with contextlib.suppress(OSError):
                    path.rmdir()


def _record_failure(m: Migration, command: str) -> None:
    if m.journal is not None and m.journal_path.parent.is_dir():
        m.journal["failed"] = {"step": command, "at": now()}
        m.save()


def _step(
    m: Migration,
    command: str,
    resume: bool,
    drain_seconds: float,
    reason: str | None = None,
    generation: int | None = None,
    reset_empty: bool = False,
) -> dict:
    journal = m.journal
    if command not in ("prepare", "rotate-prepare") and journal is None:
        raise Refused("STATE_DISALLOWED", "no migration was prepared")
    if reset_empty and command != "rotate-prepare":
        raise Refused("STATE_DISALLOWED", "--reset-empty belongs to rotate-prepare")
    if command == "rotate-prepare" and journal is not None:
        if bool(journal.get("reset_empty")) != reset_empty:
            raise Refused("STATE_DISALLOWED", "--reset-empty differs from the claim")
    rotation = m.rotation if journal else command == "rotate-prepare"
    sequence = ROTATION if rotation else STEPS
    kind = "rotation" if rotation else "migration"
    if (command in (*STEPS, *ROTATION) and command not in sequence) or (
        command == "rotate-resume" and not rotation
    ):
        raise Refused("STATE_DISALLOWED", f"{command} is not a step of a {kind}")
    rolled_back = rotation and journal and journal.get("rolled_back_at")
    if rolled_back and command not in ("rotate-resume", "rollback"):
        raise Refused("STATE_DISALLOWED", "the rotation was rolled back: rotate-resume")
    if journal and journal.get("complete"):
        if command == "rollback":
            raise Refused("MIGRATION_COMPLETE", "the migration is active")
        return {"already": True}
    if journal and journal["failed"] and not resume and command != "rollback":
        raise Refused(
            "RESUME_REQUIRED",
            f"{journal['failed']['step']} failed; rerun it with --resume",
        )
    if command in sequence:
        index = sequence.index(command)
        missing = [s for s in sequence[:index] if not m.done(s)]
        if missing:
            raise Refused("STATE_DISALLOWED", f"{missing[0]} has not run")
        if m.done(command) and command != "verify-only":
            return {"already": True}
    try:
        if command == "prepare":
            result = prepare(m, drain_seconds)
        elif command == "rotate-prepare":
            result = rotate_prepare(m, drain_seconds, reason, reset_empty, generation)
        elif command == "rotate-resume":
            result = rotate_resume(m, generation)
        elif command == "rollback":
            return rotate_rollback(m) if rotation else rollback(m)
        elif command == "activate":
            result = activate(m)
            m.journal["complete"] = True
        else:
            result = ACTIONS[command](m)
    except Refused:
        if command not in ("prepare", "rotate-prepare", "rotate-resume", "rollback"):
            _record_failure(m, command)
        raise
    except (OSError, sqlite3.Error) as error:
        _record_failure(m, command)
        raise Refused("STEP_FAILED", f"{type(error).__name__}: {error}") from None
    m.journal["failed"] = None
    if command in sequence and command not in m.journal["done"]:
        m.journal["done"].append(command)
    m.save()
    return result


def execute(
    command: str,
    workspace: Path,
    request: str,
    *,
    resume: bool = False,
    drain_seconds: float = 5.0,
    reason: str | None = None,
    generation: int | None = None,
    reset_empty: bool = False,
) -> dict:
    """Run one step and return its receipt; a refusal is a receipt too."""
    receipt = {"command": command, "migration_id": request, "ok": False}
    try:
        workspace = Path(workspace).absolute()
        if not REQUEST.fullmatch(request):
            raise Refused("WORKSPACE_ROOT_UNRESOLVED", "the request id is not a slug")
        if not workspace.is_dir() or os.path.realpath(workspace) != str(workspace):
            raise Refused("WORKSPACE_ROOT_UNRESOLVED", f"{workspace} is not canonical")
        receipt["workspace"] = str(workspace)
        if command == "plan":
            journal = Migration(workspace, request).journal
            plan = inventory(workspace)
            found = collisions(workspace, journal)
            receipt.update(
                sources=plan["sources"],
                unrecognised=plan["unrecognised"],
                collisions=found,
            )
            if found:
                raise Refused("TARGET_COLLISION", "a target exists")
        else:
            create = command == "rotate-prepare"
            with _locked(workspace, request, create) as m:
                receipt.update(
                    _step(m, command, resume, drain_seconds, reason, generation,
                          reset_empty)
                )  # fmt: skip
                if m.journal is not None:
                    receipt["new_generation"] = m.journal.get("new_generation")
        path = layout.identity_path(workspace)
        if path.is_file() and not path.is_symlink():
            identity = store_state.load(path)
            receipt.update(state=identity["state"], generation=identity["generation"])
        receipt["ok"] = True
    except Refused as refused:
        receipt.update(refused.extra, error=refused.code, detail=refused.detail)
    except store_state.StoreStateError as error:
        receipt.update(error=error.code, detail=str(error))
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "command",
        choices=(
            "plan",
            *STEPS,
            *ROTATION[:2],
            "rotate-resume",
            "activate",
            "rollback",
        ),
    )
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--request", required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--drain-seconds", type=float, default=5.0)
    parser.add_argument("--reason", help="why rotate-prepare re-owns the identity")
    parser.add_argument(
        "--generation",
        type=int,
        help="rotate-resume's generation, or the planned N+1 of --reset-empty",
    )
    parser.add_argument(
        "--reset-empty",
        action="store_true",
        help="rotate-prepare only: start the next generation with empty stores",
    )
    args = parser.parse_args(argv)
    receipt = execute(
        args.command,
        args.workspace,
        args.request,
        resume=args.resume,
        drain_seconds=args.drain_seconds,
        reason=args.reason,
        generation=args.generation,
        reset_empty=args.reset_empty,
    )
    sys.stdout.write(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return 0 if receipt["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
