#!/usr/bin/env python3
"""Purpose and ownership gate for the forecast, lease and capacity stores.

`inspect` reads an existing store without changing a byte of it or of its
sidecars, before any chmod, pragma, DDL, migration or write: the path must be
canonical and the file a private regular file with one link, owned by this
user; it must hold only its purpose's tables; and a stamped `store_meta`
must name the same purpose, workspace and a supported schema version. The
workspace identity is the canonical directory the store lives in, so a store
copied, moved or mounted from elsewhere is refused. A store with a hot
rollback journal is never opened read-write to roll it back: `recover` is the
explicit, separate procedure for an own store. These marks describe a file;
they do not authenticate the program that opens it.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sqlite3
import stat
import sys
import tempfile
from pathlib import Path

SCHEMA_VERSION = "1"
SUPPORTED_VERSIONS = frozenset({SCHEMA_VERSION})
META = (
    "CREATE TABLE IF NOT EXISTS store_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
)
# Each purpose and the tables its store may hold, besides `store_meta`.
PURPOSE = {
    "forecast": "task-forecast",
    "lease": "dispatch-lease",
    "capacity": "memory-capacity",
}
TABLES = {
    "task-forecast": frozenset({"forecasts", "outcomes"}),
    "dispatch-lease": frozenset({"leases"}),
    "memory-capacity": frozenset({"metadata", "allocations", "operations"}),
}
SIDECARS = ("-journal", "-wal", "-shm")
RECOVERY = "see docs/00.workspace/06.maintenance/0003-shared-memory.md#providers-handoff-and-store-purpose"


class StoreRefused(OSError):
    """An existing store this caller may not open; nothing was changed."""

    def __init__(self, code: str, path: Path, detail: str):
        self.code = code
        super().__init__(f"{code}: {path.name} {detail}; nothing was changed")


def workspace_of(path: Path) -> str:
    return os.path.realpath(Path(path).absolute().parent)


def _sidecar(path: Path, suffix: str) -> Path:
    return path.with_name(path.name + suffix)


def _file(path: Path) -> os.stat_result | None:
    """The checked file status, or None for a store not created yet."""
    path = Path(path).absolute()
    if ".." in path.parts or os.path.realpath(path) != str(path):
        raise StoreRefused("STORE_PATH_ALIAS", path, "is not at its canonical path")
    try:
        info = path.lstat()
    except FileNotFoundError:
        if any(_sidecar(path, s).exists() for s in SIDECARS):
            raise StoreRefused(
                "STORE_RECOVERY_REQUIRED",
                path,
                f"is missing beside a sidecar; {RECOVERY}",
            ) from None
        return None
    if not stat.S_ISREG(info.st_mode):
        raise StoreRefused("STORE_UNSAFE_FILE", path, "is not a regular file")
    if info.st_nlink != 1:
        raise StoreRefused("STORE_PATH_ALIAS", path, "has another hard link")
    if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) & 0o077:
        raise StoreRefused("STORE_UNSAFE_FILE", path, "is not private to this user")
    return info


def _read(path: Path, purpose: str, workspace_id: str) -> str:
    """Identify a store read-only: 'new', 'legacy' (own, unstamped) or 'own'."""
    with open(path, "rb") as handle:
        header = handle.read(100)
    if not header:
        return "new"  # an empty file a crashed create left behind
    if len(header) < 100 or not header.startswith(b"SQLite format 3\0"):
        raise StoreRefused("STORE_PURPOSE_MISMATCH", path, "is not a SQLite store")
    if header[18] == 2 or any(_sidecar(path, s).exists() for s in SIDECARS[1:]):
        # No owned store uses WAL; a read-only open could create its sidecars.
        raise StoreRefused("STORE_PURPOSE_MISMATCH", path, "is a WAL-mode database")
    source = sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
    try:
        tables = {
            row[0]
            for row in source.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
                " AND name NOT LIKE 'sqlite_%'"
            )
        }
        meta = (
            dict(source.execute("SELECT key, value FROM store_meta").fetchall())
            if "store_meta" in tables
            else None
        )
    except sqlite3.Error as error:
        name = getattr(error, "sqlite_errorname", "")
        if name == "SQLITE_READONLY_ROLLBACK":
            raise StoreRefused(
                "STORE_RECOVERY_REQUIRED",
                path,
                f"has a hot journal of unconfirmed ownership; {RECOVERY}",
            ) from None
        if name.startswith(("SQLITE_BUSY", "SQLITE_LOCKED")):
            raise StoreRefused("STORE_BUSY", path, "is locked by a writer") from None
        raise StoreRefused("STORE_PURPOSE_MISMATCH", path, "is unreadable") from None
    finally:
        source.close()
    if tables - TABLES[purpose] - {"store_meta"}:
        raise StoreRefused(
            "STORE_PURPOSE_MISMATCH",
            path,
            f"holds tables of another purpose than {purpose}",
        )
    if meta is None:
        # ponytail: an unstamped file with only own table names is adopted; a
        # foreign file reusing exactly those names is indistinguishable.
        return "legacy" if tables else "new"
    if meta.get("purpose") != purpose:
        raise StoreRefused("STORE_PURPOSE_MISMATCH", path, f"is not a {purpose} store")
    if meta.get("workspace_id") != workspace_id:
        raise StoreRefused(
            "STORE_WORKSPACE_MISMATCH", path, "belongs to another workspace"
        )
    if meta.get("schema_version") not in SUPPORTED_VERSIONS:
        raise StoreRefused(
            "STORE_UNSUPPORTED_SCHEMA", path, "has an unsupported schema"
        )
    return "own"


def inspect(path: Path, purpose: str, workspace_id: str | None = None) -> str:
    """Read-only gate before a store is opened for writing; see the module text.

    Returns 'new' (create it), 'legacy' (an own store to stamp after opening)
    or 'own'. A live writer's journal is not hot, so it reads as usual.
    """
    path = Path(path).absolute()
    if _file(path) is None:
        return "new"
    return _read(path, purpose, workspace_id or workspace_of(path))


def create(path: Path) -> None:
    """Create a missing store file privately; an existing file is kept."""
    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        os.close(os.open(path, flags, 0o600))
    except FileExistsError:
        pass


def stamp(
    connection: sqlite3.Connection,
    path: Path,
    purpose: str,
    generation: int | None = None,
) -> None:
    """Record purpose, workspace and schema in a new or confirmed own store,
    and the workspace generation of its admission when the layout has one."""
    connection.execute(META)
    values = [
        ("purpose", purpose),
        ("workspace_id", workspace_of(path)),
        ("schema_version", SCHEMA_VERSION),
    ]
    if generation is not None:
        values.append(("generation", str(generation)))
    connection.executemany("INSERT OR IGNORE INTO store_meta VALUES (?, ?)", values)


def open_store(
    path: Path,
    purpose: str,
    timeout: float,
    generation: int | None = None,
    admission: tuple[Path, int | None] | None = None,
) -> sqlite3.Connection:
    """Gate, create when missing, open read-write and stamp an own store.

    With `admission` (root, generation) the connection rechecks the workspace
    identity before every commit, as the core stores do.
    """
    path = Path(path).absolute()
    state = inspect(path, purpose)
    if state == "new":
        create(path)
    # ponytail: a file swapped between the gate and this open is not caught;
    # a descriptor-bound open needs a SQLite VFS the stdlib does not expose.
    if admission is None:
        connection = sqlite3.connect(path, timeout=timeout, isolation_level=None)
    else:
        from scripts.lib.ops import memory_layout  # it imports this module

        connection = memory_layout.connect(
            path, *admission, timeout=timeout, isolation_level=None
        )
    if state != "own":
        stamp(connection, path, purpose, generation)
    return connection


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def recover(path: Path, purpose: str) -> dict:
    """Roll back an own store's hot journal on a copy, then apply it.

    Run only with every writer of the store stopped. The original and its
    journal are copied to a private temporary directory; SQLite rolls the copy
    back, and the copy must pass `inspect` for the same purpose and the
    original's workspace. The original is replaced only if it and its journal
    are unchanged since the copy; otherwise nothing is changed.
    """
    path = Path(path).absolute()
    if _file(path) is None:
        raise StoreRefused("STORE_RECOVERY_REQUIRED", path, "does not exist")
    try:
        inspect(path, purpose)
        return {"state": "clean", "store": path.name}
    except StoreRefused as refused:
        if refused.code != "STORE_RECOVERY_REQUIRED":
            raise
    journal = _sidecar(path, "-journal")
    before = (_digest(path), _digest(journal))
    with tempfile.TemporaryDirectory() as scratch:
        copy = Path(scratch) / path.name
        shutil.copyfile(path, copy)
        shutil.copyfile(journal, _sidecar(copy, "-journal"))
        os.chmod(copy, 0o600)
        connection = sqlite3.connect(copy, isolation_level=None)
        try:
            result = connection.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            connection.close()
        if result != "ok" or _sidecar(copy, "-journal").exists():
            raise StoreRefused(
                "STORE_RECOVERY_REQUIRED", path, "did not roll back cleanly"
            )
        _read(copy, purpose, workspace_of(path))
        if before != (_digest(path), _digest(journal)):
            raise StoreRefused("STORE_BUSY", path, "changed during recovery")
        staged = path.with_name(path.name + ".recover")
        shutil.copyfile(copy, staged)
        os.chmod(staged, 0o600)
    os.replace(staged, path)
    # Replaying the journal on the rolled-back file would rewrite the same
    # pages, so a crash before this unlink leaves a consistent store.
    journal.unlink()
    return {"state": "recovered", "store": path.name}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "recover"):
        command = commands.add_parser(name)
        command.add_argument("--store", required=True, choices=sorted(PURPOSE))
        command.add_argument("--path", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            print(inspect(args.path, PURPOSE[args.store]))
        else:
            print(recover(args.path, PURPOSE[args.store])["state"])
    except (OSError, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
