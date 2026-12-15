"""Single generation/state control for workspace agent stores (D16 §2A).

An identity carries `workspace_id`, `generation`, `contract_version`, `state`,
`started_at` and a `control` block that holds only fingerprints of the
transition owner's token and of the verification token, never the tokens.
Stores consume `authorize()` at admission and again just before commit;
`transition()` is the owner's control path. This module binds to no real
store and publishes no identity: the caller names the identity file.

Refusal codes: `STATE_DISALLOWED` (the state does not allow the operation),
`WRITE_FENCED` (another workspace, or a non-owner in `fenced`),
`STALE_GENERATION` (a missing, malformed, older or newer generation) and
`VERIFY_TOKEN_INVALID`. A request from an older generation, such as a late Stop, SessionEnd, outbox or retry, is refused and
never relabelled into the current generation.
"""

from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

STATES = ("uninitialized", "maintenance", "fenced", "verify_only", "active")
TRANSITIONS = frozenset(
    {
        ("uninitialized", "maintenance"),
        ("maintenance", "fenced"),
        ("fenced", "verify_only"),
        ("verify_only", "active"),
        ("active", "maintenance"),
        ("verify_only", "fenced"),
        ("fenced", "maintenance"),
    }
)
NORMAL = frozenset({"read", "write"})
_FIELDS = {
    "workspace_id",
    "generation",
    "contract_version",
    "state",
    "started_at",
    "control",
}


class StoreStateError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


@dataclass(frozen=True)
class Request:
    workspace_id: str
    generation: object
    operation: str
    actor: str | None = None
    admission_id: str | None = None
    verify_token: str | None = None


@dataclass(frozen=True)
class VerifyGrant:
    token: str
    run_id: str
    operations: tuple[str, ...]
    expires_at: str


def fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _time(value: str) -> dt.datetime:
    try:
        moment = dt.datetime.fromisoformat(value)
    except (TypeError, ValueError):
        moment = None
    if moment is None or moment.tzinfo is None:
        raise StoreStateError("STATE_DISALLOWED", f"not a zoned time: {value!r}")
    return moment


def _generation(value: object) -> bool:
    return type(value) is int and value >= 0


def validate(identity: object) -> dict:
    if not isinstance(identity, dict) or set(identity) != _FIELDS:
        raise StoreStateError("STATE_DISALLOWED", "identity fields differ")
    control = identity["control"]
    if (
        identity["state"] not in STATES
        or not _generation(identity["generation"])
        or not isinstance(identity["workspace_id"], str)
        or not identity["workspace_id"]
        or not re.fullmatch(r"\d+\.\d+\.\d+", str(identity["contract_version"]))
        or not isinstance(control, dict)
        or set(control) != {"owner", "drain", "verify"}
    ):
        raise StoreStateError("STATE_DISALLOWED", "identity is malformed")
    _time(identity["started_at"])
    return identity


def new_identity(
    workspace_id: str, contract_version: str, owner_token: str, now: str
) -> dict:
    """An `uninitialized` identity at generation 0 for the named owner."""
    return validate(
        {
            "workspace_id": workspace_id,
            "generation": 0,
            "contract_version": contract_version,
            "state": "uninitialized",
            "started_at": now,
            "control": {
                "owner": fingerprint(owner_token),
                "drain": None,
                "verify": None,
            },
        }
    )


def _is_owner(identity: dict, token: str | None) -> bool:
    return token is not None and fingerprint(token) == identity["control"]["owner"]


def authorize(identity: dict, request: Request, now: str) -> None:
    """Return when `request` may run now; raise StoreStateError otherwise."""
    validate(identity)
    if request.workspace_id != identity["workspace_id"]:
        raise StoreStateError(
            "WRITE_FENCED", f"request is for workspace {request.workspace_id!r}"
        )
    if (
        not _generation(request.generation)
        or request.generation != identity["generation"]
    ):
        raise StoreStateError(
            "STALE_GENERATION",
            f"request is for generation {request.generation!r}, not the current one",
        )
    state, control = identity["state"], identity["control"]
    if request.verify_token is not None:
        grant = control["verify"]
        if (
            state != "verify_only"
            or grant is None
            or fingerprint(request.verify_token) != grant["token"]
            or request.operation not in grant["operations"]
            or _time(now) >= _time(grant["expires_at"])
        ):
            raise StoreStateError("VERIFY_TOKEN_INVALID", "verification refused")
        return
    if state == "active" and request.operation in NORMAL:
        return
    if state == "maintenance":
        if request.operation == "read":
            return
        drain = control["drain"]
        if (
            request.operation == "drain"
            and drain is not None
            and _is_owner(identity, request.actor)
            and request.admission_id in drain["admissions"]
            and _time(now) < _time(drain["until"])
        ):
            return
    if state == "fenced":
        if _is_owner(identity, request.actor) and request.operation in {
            "read",
            "control",
        }:
            return
        raise StoreStateError("WRITE_FENCED", "store is fenced")
    raise StoreStateError(
        "STATE_DISALLOWED", f"{request.operation!r} is not allowed in {state}"
    )


def transition(
    identity: dict,
    target: str,
    owner_token: str,
    now: str,
    *,
    inflight: tuple[str, ...] = (),
    drain_until: str | None = None,
    generation: int | None = None,
    verify: VerifyGrant | None = None,
) -> dict:
    """Return the identity after one owner transition; the input is unchanged.

    Entering `maintenance` freezes the already admitted `inflight` IDs and a
    drain deadline. `fenced` waits for them until the deadline and then drops
    the remainder. `verify_only` publishes a generation no lower than the
    current one with one limited verification grant; leaving it revokes the
    grant.
    """
    validate(identity)
    if not _is_owner(identity, owner_token):
        raise StoreStateError("WRITE_FENCED", "only the transition owner may")
    source = identity["state"]
    if (source, target) not in TRANSITIONS:
        raise StoreStateError("STATE_DISALLOWED", f"{source} -> {target}")
    control = {**identity["control"], "drain": None, "verify": None}
    result = {**identity, "state": target, "control": control}
    if target == "maintenance":
        if drain_until is None or _time(drain_until) <= _time(now):
            raise StoreStateError("STATE_DISALLOWED", "drain needs a future deadline")
        control["drain"] = {"admissions": sorted(set(inflight)), "until": drain_until}
    elif target == "fenced" and source == "maintenance":
        drain = identity["control"]["drain"]
        if drain and drain["admissions"] and _time(now) < _time(drain["until"]):
            raise StoreStateError("STATE_DISALLOWED", "drain is not complete")
    elif target == "verify_only":
        if (
            not _generation(generation)
            or generation < identity["generation"]
            or verify is None
            or not verify.operations
            or _time(verify.expires_at) <= _time(now)
        ):
            raise StoreStateError("STATE_DISALLOWED", "verification needs a grant")
        result["generation"] = generation
        control["verify"] = {
            "token": fingerprint(verify.token),
            "run_id": verify.run_id,
            "operations": sorted(set(verify.operations)),
            "expires_at": verify.expires_at,
        }
    return validate(result)


def complete_drain(identity: dict, owner_token: str, admission_id: str) -> dict:
    """Remove one drained admission; only the owner, only in maintenance."""
    validate(identity)
    drain = identity["control"]["drain"]
    if not _is_owner(identity, owner_token):
        raise StoreStateError("WRITE_FENCED", "only the transition owner may")
    if identity["state"] != "maintenance" or drain is None:
        raise StoreStateError("STATE_DISALLOWED", "no drain is open")
    remaining = [a for a in drain["admissions"] if a != admission_id]
    control = {**identity["control"], "drain": {**drain, "admissions": remaining}}
    return {**identity, "control": control}


def load(path: Path) -> dict:
    try:
        return validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        raise StoreStateError(
            "STATE_DISALLOWED", f"identity unreadable: {error}"
        ) from error


def save(path: Path, identity: dict) -> None:
    validate(identity)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(identity, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def update(path: Path, change: Callable[[dict], dict]) -> dict:
    """Apply `change` to the stored identity under an exclusive lock."""
    lock = os.open(path.with_name(f".{path.name}.lock"), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        identity = change(load(path))
        save(path, identity)
        return identity
    finally:
        os.close(lock)
