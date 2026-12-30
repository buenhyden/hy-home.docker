"""One resolver for the workspace agent stores (shared memory contract 2.0.0).

Every consumer asks this module for a store path; none joins its own file
name. Two layouts exist and only the identity file chooses between them:

- legacy: no identity, or one that names the legacy contract version. The
  memory root `.workspace-memory` holds memory and capacity, the session root
  `.workspace-capture` holds capture, analysis, forecast and dispatch. This
  is the layout before the migration, so installing this module changes no
  path at runtime.
- canonical: an identity at the canonical root with the adopted contract
  version. One root holds `memory.sqlite3`, `sessions.sqlite3`,
  `analysis.sqlite3` and the runtime, logs and locks folders the runtime
  profile names.

There is no fallback. The legacy session root after the switch, a symbolic
link in place of the identity, and a canonical-only store without the
identity (a partial switch) are refused. `admit` applies the identity's
state and generation fence (`store_state`) and, in the canonical layout,
compares each store's `store_meta` with the identity before a caller opens it.
A directory without any identity, such as a test's temporary folder, keeps
the legacy names and is not fenced.
"""

from __future__ import annotations

import datetime as dt
import functools
import json
import os
import sqlite3
from pathlib import Path
from typing import cast

from scripts.lib.ops import store_identity, store_state

ROOT = Path(__file__).resolve().parents[3]
CONTRACT = ROOT / ".agents/config/shared-memory-contract.json"
PROFILE = ROOT / ".agents/config/workspace-runtime-profile.json"


class LayoutError(OSError):
    """A store path or admission this caller may not use; nothing was changed."""

    def __init__(self, code: str, detail: str):
        self.code = code
        super().__init__(f"{code}: {detail}; nothing was changed")


@functools.cache
def config() -> dict:
    """The adopted contract and this workspace's runtime profile, merged."""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    core = {store["purpose"]: store["file"] for store in contract["stores"]}
    return {
        "contract_version": contract["contract_version"],
        "canonical_root": contract["canonical_root"],
        "identity": contract["identity"]["file"],
        "core": {
            "memory": ("workspace-memory", core["workspace-memory"]),
            "sessions": ("session-capture", core["session-capture"]),
            "analysis": ("session-analysis", core["session-analysis"]),
        },
        "runtime": profile["layout"],
        "runtime_stores": profile["runtime_stores"],
        "legacy": profile["legacy_layout"],
        "token_env": profile["verification"]["token_env"],
    }


def relative(key: str) -> str:
    """A key's path below the canonical root."""
    settings = config()
    if key in settings["core"]:
        return settings["core"][key][1]
    if key == "identity":
        return settings["identity"]
    return settings["runtime"][key]


def legacy_path(workspace: Path, key: str) -> Path:
    """Where a key lived before the switch; for the migration tool only."""
    legacy = config()["legacy"]
    root, name = legacy["paths"][key]
    return Path(workspace) / legacy[root] / name


def memory_root(workspace: Path) -> Path:
    return Path(workspace) / config()["canonical_root"]


def identity_path(workspace: Path) -> Path:
    return memory_root(workspace) / config()["identity"]


def _identity_file(root: Path) -> Path | None:
    settings = config()
    own = root / settings["identity"]
    if os.path.lexists(own):
        return own
    if root.name == settings["legacy"]["session_root"]:
        sibling = root.parent / settings["canonical_root"] / settings["identity"]
        if os.path.lexists(sibling):
            return sibling
    return None


def find_identity(root: Path) -> dict | None:
    """The identity that governs a store root, or None before any migration."""
    found = _identity_file(Path(root))
    if found is None:
        return None
    if found.is_symlink() or not found.is_file():
        raise LayoutError("PATH_ALIAS", f"{found} is not a regular file")
    try:
        return store_state.load(found)
    except store_state.StoreStateError as error:
        raise LayoutError(error.code, str(error)) from None


def canonical(identity: dict | None) -> bool:
    return identity is not None and (
        identity["contract_version"] == config()["contract_version"]
    )


def is_canonical(root: Path) -> bool:
    """Whether `root` uses the canonical names; refuses the stale and partial cases."""
    root = Path(root)
    settings = config()
    identity = find_identity(root)
    if canonical(identity):
        if root.name == settings["legacy"]["session_root"]:
            raise LayoutError(
                "WRITE_FENCED", f"{root} is the legacy session root after the switch"
            )
        return True
    places = [root]
    if root.name == settings["legacy"]["session_root"]:
        places.append(root.parent / settings["canonical_root"])
    for place in places:
        if os.path.lexists(place / relative("sessions")):
            raise LayoutError(
                "MIGRATION_REQUIRED",
                f"{place} holds {relative('sessions')} without a canonical identity",
            )
    return False


def path(root: Path, key: str) -> Path:
    """The path of `key` (memory, sessions, analysis, capacity, forecast,
    dispatch, analysis_status, degraded_log, reconcile_lock) below `root`."""
    root = Path(root)
    if is_canonical(root):
        return root / relative(key)
    return root / config()["legacy"]["paths"][key][1]


def session_root(workspace: Path) -> Path:
    """The folder session consumers receive as their store directory."""
    canonical_root = memory_root(workspace)
    if is_canonical(canonical_root):
        return canonical_root
    return Path(workspace) / config()["legacy"]["session_root"]


def store_meta(store: Path) -> dict:
    """A store's `store_meta`, read-only and after the file identity gate."""
    try:
        store_identity._file(store)
    except store_identity.StoreRefused as refused:
        raise LayoutError(refused.code.removeprefix("STORE_"), str(refused)) from None
    if not store.exists():
        raise LayoutError("MIGRATION_REQUIRED", f"{store.name} is not installed")
    source = sqlite3.connect(store.absolute().as_uri() + "?mode=ro", uri=True)
    try:
        return dict(source.execute("SELECT key, value FROM store_meta").fetchall())
    except sqlite3.Error:
        raise LayoutError(
            "UNSUPPORTED_SCHEMA", f"{store.name} has no store_meta"
        ) from None
    finally:
        source.close()


def purpose_of(key: str) -> str | None:
    settings = config()
    if key in settings["core"]:
        return settings["core"][key][0]
    store = settings["runtime_stores"].get(key)
    return store["purpose"] if store else None


def check_store(store: Path, key: str, identity: dict) -> None:
    """Compare one installed store's binding with the identity.

    A core store must exist with purpose, workspace, generation and contract.
    A runtime store keeps the `store_identity` gate (purpose and folder) and is
    created on first use, stamped with the generation of its admission; an
    existing one without that mark or with another generation is refused.
    """
    core = key in config()["core"]
    if not core and not os.path.lexists(store):
        return
    meta = store_meta(store)
    if meta.get("purpose") != purpose_of(key):
        raise LayoutError("PURPOSE_MISMATCH", f"{store.name} is not {purpose_of(key)}")
    if meta.get("generation") != str(identity["generation"]):
        raise LayoutError("STALE_GENERATION", f"{store.name} has another generation")
    if core:
        if meta.get("workspace_id") != identity["workspace_id"]:
            raise LayoutError("WORKSPACE_MISMATCH", f"{store.name} is of another one")
        if meta.get("contract_version") != identity["contract_version"]:
            raise LayoutError("UNSUPPORTED_SCHEMA", f"{store.name} contract differs")


def store_file(root: Path, key: str) -> Path:
    """The SQLite file of a store key (dispatch keeps its file in a folder)."""
    found = path(root, key)
    if key == "dispatch":
        return found / Path(config()["runtime_stores"]["dispatch"]["file"]).name
    return found


def now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


# The default of a writer's `generation`: the call itself is the admission.
NOW = object()


def admission(root: Path) -> int | None:
    """Admit new work now: the current generation, or None before any identity.

    Work queued for later (a hook event, a spawned reconcile, an outbox
    intent) keeps this value and passes it to `admit`, so it is refused once
    the generation has moved on instead of joining the new one.
    """
    root = Path(root)
    is_canonical(root)  # the stale and partial layouts admit nothing
    identity = find_identity(root)
    return None if identity is None else identity["generation"]


def resolve(root: Path, generation: object) -> int | None:
    """A caller's admitted generation, taken now for `NOW`."""
    if generation is NOW:
        return admission(root)
    return cast("int | None", generation)


def _authorize(root: Path, operation: str, generation: int | None) -> dict | None:
    root = Path(root)
    is_canonical(root)  # the stale and partial layouts admit nothing
    identity = find_identity(root)
    if identity is None:
        return None
    if operation != "read" and generation is None:
        raise LayoutError(
            "STALE_GENERATION", "a write needs the generation of its admission"
        )
    request = store_state.Request(
        workspace_id=identity["workspace_id"],
        generation=identity["generation"] if generation is None else generation,
        operation=operation,
        verify_token=os.environ.get(config()["token_env"]) or None,
    )
    try:
        store_state.authorize(identity, request, now())
    except store_state.StoreStateError as error:
        raise LayoutError(error.code, str(error).split(": ", 1)[-1]) from None
    return identity


def admit(
    root: Path, key: str, operation: str = "write", *, generation: int | None = None
) -> dict | None:
    """Refuse an operation the identity's state, generation or store binding
    does not allow. Returns the identity, or None where none exists yet.

    A write needs `generation`, the value `admission` returned when its work
    was admitted; it is never filled in with the current one. A read without
    it reads the current generation. A verification token comes only from the
    environment variable the runtime profile names.
    """
    root = Path(root)
    identity = _authorize(root, operation, generation)
    if identity is not None and is_canonical(root) and purpose_of(key) is not None:
        check_store(store_file(root, key), key, identity)
    return identity


def store_generation(root: Path, generation: int | None) -> int | None:
    """The generation a runtime store created under `root` is stamped with."""
    return generation if is_canonical(root) else None


def runtime_admission(store: Path) -> tuple[Path, int] | None:
    """(root, generation) of the canonical identity above a runtime store.

    ponytail: for a caller that holds no admission of its own (the dispatch
    lease store); it is the current generation when the store is opened.
    """
    for parent in list(Path(store).parents)[:3]:
        if _identity_file(parent) is not None:
            identity = find_identity(parent)
            return (parent, identity["generation"]) if canonical(identity) else None
    return None


_WRITES = frozenset(
    {"INSERT", "UPDATE", "DELETE", "REPLACE", "CREATE", "ALTER", "DROP"}
)


class Admitted(sqlite3.Connection):
    """A store connection bound to one admission and rechecked at every commit.

    `admission` is (root, generation). Before a COMMIT, and before a write
    outside a transaction, the identity is read again: if its state or
    generation no longer admits the work, the transaction is rolled back and
    the LayoutError raised, so a fence published mid-transaction holds.
    """

    admission: tuple[Path, int | None] | None = None

    def _guard(self, sql: str) -> None:
        if self.admission is None:
            return
        words = sql.lstrip().split(None, 1)
        verb = words[0].upper() if words else ""
        # Unsure: a comment can hide a COMMIT and a CTE can end in a write;
        # releasing the outer savepoint commits too.
        unsure = verb.startswith(("--", "/*"))
        write = verb in _WRITES or verb == "WITH"
        commit = verb in ("COMMIT", "END", "RELEASE")
        if commit or unsure or (write and not self.in_transaction):
            try:
                _authorize(self.admission[0], "write", self.admission[1])
                self._same_generation()
            except LayoutError:
                if self.in_transaction:
                    super().execute("ROLLBACK")
                raise

    def _same_generation(self) -> None:
        """The store itself still carries the admitted generation."""
        generation = self.admission[1]
        if generation is None:
            return
        try:
            row = (
                super()
                .execute("SELECT value FROM store_meta WHERE key='generation'")
                .fetchone()
            )
        except sqlite3.Error:
            return  # a store without store_meta carries no generation
        if row is not None and row[0] != str(generation):
            raise LayoutError(
                "STALE_GENERATION", f"the store is at generation {row[0]}"
            )

    def execute(self, sql, parameters=(), /):
        self._guard(sql)
        return super().execute(sql, parameters)

    def executescript(self, script, /):
        self._guard("--")  # a script may write and commit: always rechecked
        return super().executescript(script)

    def executemany(self, sql, parameters, /):
        self._guard(sql)
        return super().executemany(sql, parameters)

    def commit(self):
        if self.in_transaction:
            self._guard("COMMIT")
        return super().commit()


def connect(path: Path, root: Path, generation: int | None, **options):
    """Open a store bound to `generation`, admitted under `root`."""
    connection = sqlite3.connect(path, factory=Admitted, **options)
    connection.admission = (Path(root), generation)
    return connection
