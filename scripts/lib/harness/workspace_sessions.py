#!/usr/bin/env python3
"""Unified 3-folder runtime session lifecycle, RBAC, locks, crash recovery, and memory evidence GC.

Implements the repository's `.workspace-sessions/` runtime contract (#1, #13, #20):
- Canonical top-level root binding via `git rev-parse --git-common-dir` so any
  `.worktrees/<id>` shares a single `.workspace-memory/` and `.workspace-sessions/`.
- Atomic session checkpoint state (`.workspace-sessions/{session-id}/state.json`).
- Structured request brief writer (`.workspace-sessions/{session-id}/briefs/RB-{seq}.md`).
- 4-role RBAC (`explorer`, `evaluator`, `implementer`, `curator`) for memory/session access.
- Structured 80% context compaction snapshot preserving decisions, open issues, and pointers.
- Serialized PID + TTL atomic resource lock (`.workspace-sessions/locks/`) and symlink/mount-safe
  crash recovery (`recover`).
- Memory `evidence_paths` SHA-256 verification (lstat symlink-safe, secret-blind) and stale GC.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import NoReturn

from scripts.lib.harness import sandbox_runner, workspace_scratch

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
SOURCE_TREES = ()

# Must start with an alphanumeric character so '.' and '..' are strictly impossible.
SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
LOCK_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")
ROLES = frozenset({"explorer", "evaluator", "implementer", "curator"})
RBAC_MATRIX: dict[str, dict[str, frozenset[str]]] = {
    "explorer": {
        "memory": frozenset({"read"}),
        "sessions": frozenset({"read", "checkpoint"}),
        "workspace": frozenset({"read"}),
    },
    "evaluator": {
        "memory": frozenset({"read"}),
        "sessions": frozenset({"read", "checkpoint", "verdict"}),
        "workspace": frozenset({"read"}),
    },
    "implementer": {
        "memory": frozenset({"read", "propose"}),
        "sessions": frozenset({"read", "checkpoint", "brief", "lock"}),
        "workspace": frozenset({"read", "write"}),
    },
    "curator": {
        "memory": frozenset({"read", "propose", "promote", "gc"}),
        "sessions": frozenset({"read", "checkpoint", "recover", "lock"}),
        "workspace": frozenset({"read", "write"}),
    },
}


class SessionRuntimeError(ValueError):
    """Raised when session runtime invariants or RBAC checks fail."""


class _ArgParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)


def _atomic_write_text(target: Path, text: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
    try:
        os.chmod(tmp_name, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


def _atomic_write_json(target: Path, payload: dict[str, object]) -> None:
    _atomic_write_text(target, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def resolve_canonical_root(path: Path) -> Path:
    """Resolve the single top-level repository root via `git rev-parse --git-common-dir` (#13)."""
    resolved = path.resolve()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    proc = subprocess.run(
        [
            "git",
            "-C",
            str(resolved),
            "rev-parse",
            "--path-format=absolute",
            "--git-common-dir",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
        timeout=5,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        common_dir = Path(proc.stdout.strip()).resolve()
        if common_dir.name == ".git":
            return common_dir.parent
    return resolved


def sessions_root(path: Path) -> Path:
    return resolve_canonical_root(path) / ".workspace-sessions"


def memory_root(path: Path) -> Path:
    return resolve_canonical_root(path) / ".workspace-memory"


def check_rbac(role: str, domain: str, action: str) -> bool:
    """Check whether `role` is permitted to perform `action` on `domain`."""
    if role not in RBAC_MATRIX:
        raise SessionRuntimeError(f"unknown session role: {role!r}")
    return action in RBAC_MATRIX[role].get(domain, frozenset())


def _validate_session_id(session_id: str) -> str:
    if (
        not isinstance(session_id, str)
        or not SESSION_ID_RE.fullmatch(session_id)
        or ".." in session_id
    ):
        raise SessionRuntimeError(f"invalid session_id: {session_id!r}")
    return session_id


def _validate_lock_name(name: str) -> str:
    if not isinstance(name, str) or not LOCK_NAME_RE.fullmatch(name) or ".." in name:
        raise SessionRuntimeError(f"invalid lock name: {name!r}")
    return name


def _contained_session_path(root: Path, *parts: str) -> Path:
    sroot = sessions_root(root).resolve()
    target = sroot.joinpath(*parts)
    if not target.resolve(strict=False).is_relative_to(sroot):
        raise SessionRuntimeError(f"session path escapes sessions root: {parts!r}")
    return target


def save_session_state(
    root: Path,
    session_id: str,
    *,
    role: str,
    phase: str,
    active_worktree: str | None = None,
    decisions: list[str] | None = None,
    open_issues: list[str] | None = None,
    extra: dict[str, object] | None = None,
) -> Path:
    """Atomically persist resumable session checkpoint state."""
    sid = _validate_session_id(session_id)
    if not check_rbac(role, "sessions", "checkpoint"):
        raise SessionRuntimeError(f"role {role!r} cannot write session checkpoint")
    state_file = _contained_session_path(root, sid, "state.json")
    payload: dict[str, object] = {
        "schema_version": "2027.01.23",
        "session_id": sid,
        "role": role,
        "phase": phase,
        "pid": os.getpid(),
        "active_worktree": active_worktree,
        "decisions": list(decisions or []),
        "open_issues": list(open_issues or []),
        "updated_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    if extra:
        payload["extra"] = extra
    _atomic_write_json(state_file, payload)
    return state_file


def load_session_state(root: Path, session_id: str) -> dict[str, object] | None:
    sid = _validate_session_id(session_id)
    state_file = _contained_session_path(root, sid, "state.json")
    if not state_file.is_file():
        return None
    data = json.loads(state_file.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SessionRuntimeError("corrupt session state JSON")
    return data


def write_request_brief(
    root: Path,
    session_id: str,
    seq: int,
    *,
    role: str,
    goal: str,
    non_goals: list[str],
    context: str,
    scope: list[str],
    deliverables: list[str],
    done_criteria: list[str],
    risk_tier: str,
    budget_summary: str,
) -> Path:
    """Write a canonical `.workspace-sessions/{session-id}/briefs/RB-{seq}.md` record."""
    sid = _validate_session_id(session_id)
    if not check_rbac(role, "sessions", "brief"):
        raise SessionRuntimeError(f"role {role!r} cannot write request brief")
    if seq < 1:
        raise SessionRuntimeError("brief sequence must be >= 1")
    if risk_tier not in {"Tier 0", "Tier 1", "Tier 2", "Tier 3"}:
        raise SessionRuntimeError(f"invalid risk_tier: {risk_tier!r}")
    brief_path = _contained_session_path(root, sid, "briefs", f"RB-{seq:03d}.md")
    lines = [
        f"# Request Brief RB-{seq:03d}",
        "",
        f"- **Session**: `{sid}`",
        f"- **Risk Tier**: `{risk_tier}`",
        f"- **Budget Ceiling**: {budget_summary}",
        f"- **Updated**: `{datetime.now(UTC).isoformat(timespec='seconds')}`",
        "",
        "## Goal & Non-Goals",
        f"- **Goal**: {goal}",
        *[f"- **Non-Goal**: {item}" for item in non_goals],
        "",
        "## Context",
        context,
        "",
        "## Scope & Constraints",
        *[f"- `{item}`" for item in scope],
        "",
        "## Deliverables",
        *[f"- {item}" for item in deliverables],
        "",
        "## Done Criteria",
        *[f"- [ ] {item}" for item in done_criteria],
        "",
    ]
    _atomic_write_text(brief_path, "\n".join(lines))
    return brief_path


def build_compaction_snapshot(
    *,
    session_id: str,
    context_ratio: float,
    decisions: list[str],
    unresolved_bugs: list[str],
    modified_files: list[str],
    next_step: str,
) -> dict[str, object]:
    """Produce a structured compaction payload at >= 80% context usage."""
    sid = _validate_session_id(session_id)
    return {
        "session_id": sid,
        "triggered": context_ratio >= 0.80,
        "context_ratio": round(context_ratio, 3),
        "preserved_decisions": list(decisions),
        "unresolved_bugs": list(unresolved_bugs),
        "modified_files": list(modified_files),
        "next_step": next_step,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


@contextlib.contextmanager
def _locks_mutex(locks_dir: Path):
    """Serialize lock inspection/replacement across processes using fcntl.flock."""
    locks_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    guard = locks_dir / ".locks.guard"
    fd = os.open(guard, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def acquire_lock(
    root: Path,
    name: str,
    *,
    session_id: str,
    role: str = "implementer",
    ttl_sec: int = 300,
    pid: int | None = None,
) -> Path:
    """Acquire a serialized atomic PID+TTL lock under `.workspace-sessions/locks/`."""
    sid = _validate_session_id(session_id)
    safe_name = _validate_lock_name(name)
    if not check_rbac(role, "sessions", "lock"):
        raise SessionRuntimeError(f"role {role!r} cannot acquire resource lock")
    locks_dir = _contained_session_path(root, "locks")
    lock_file = _contained_session_path(root, "locks", f"{safe_name}.lock.json")
    now = time.time()

    with _locks_mutex(locks_dir):
        if os.path.lexists(lock_file):
            if lock_file.is_symlink():
                raise SessionRuntimeError(f"refusing symlinked lock file: {safe_name}")
            existing: object = {}
            try:
                existing = json.loads(lock_file.read_text(encoding="utf-8"))
            except OSError, ValueError:
                existing = {}
            exp = 0.0
            holder_pid = 0
            if isinstance(existing, dict):
                try:
                    exp = float(existing.get("expires_at", 0))
                    holder_pid = int(existing.get("pid", 0))
                except ValueError, TypeError:
                    exp = 0.0
                    holder_pid = 0
            if exp > now and _pid_alive(holder_pid):
                raise SessionRuntimeError(
                    f"lock '{safe_name}' is held by active pid {holder_pid}"
                )
            with contextlib.suppress(OSError):
                lock_file.unlink()
        record = {
            "name": safe_name,
            "session_id": sid,
            "pid": os.getpid() if pid is None else pid,
            "acquired_at": now,
            "expires_at": now + max(1, ttl_sec),
        }
        try:
            fd = os.open(
                lock_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
            )
        except FileExistsError as exc:
            raise SessionRuntimeError(
                f"lock '{safe_name}' contention during acquisition"
            ) from exc
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(record, handle, sort_keys=True)
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            with contextlib.suppress(OSError):
                lock_file.unlink()
            raise
    return lock_file


def release_lock(root: Path, name: str, *, session_id: str) -> bool:
    safe_name = _validate_lock_name(name)
    locks_dir = _contained_session_path(root, "locks")
    lock_file = _contained_session_path(root, "locks", f"{safe_name}.lock.json")
    if not os.path.lexists(lock_file):
        return False
    with _locks_mutex(locks_dir):
        if not os.path.lexists(lock_file):
            return False
        if lock_file.is_symlink():
            raise SessionRuntimeError(f"refusing symlinked lock file: {safe_name}")
        try:
            existing = json.loads(lock_file.read_text(encoding="utf-8"))
        except OSError, ValueError:
            lock_file.unlink(missing_ok=True)
            return True
        if isinstance(existing, dict) and existing.get("session_id") != session_id:
            raise SessionRuntimeError(f"lock '{safe_name}' belongs to another session")
        lock_file.unlink(missing_ok=True)
        return True


def recover_runtime_zones(root: Path) -> dict[str, object]:
    """Reap dead PID / expired locks, corrupt JSON state, and orphan `.workspace-tmp` (#20)."""
    canonical = resolve_canonical_root(root)
    sroot = canonical / ".workspace-sessions"
    troot = canonical / ".workspace-tmp"
    reaped_locks: list[str] = []
    corrupt_states: list[str] = []
    reaped_tmp: list[str] = []
    now = time.time()

    locks_dir = sroot / "locks"
    if locks_dir.is_dir() and not locks_dir.is_symlink():
        with _locks_mutex(locks_dir):
            for entry in sorted(locks_dir.glob("*.lock.json")):
                if entry.is_symlink():
                    continue
                stale = False
                try:
                    data = json.loads(entry.read_text(encoding="utf-8"))
                    holder_pid = int(data.get("pid", 0))
                    expires_at = float(data.get("expires_at", 0))
                    if expires_at <= now or not _pid_alive(holder_pid):
                        stale = True
                except OSError, ValueError, TypeError:
                    stale = True
                if stale:
                    entry.unlink(missing_ok=True)
                    reaped_locks.append(entry.name)

    active_sessions: set[str] = set()
    if sroot.is_dir() and not sroot.is_symlink():
        for state_file in sorted(sroot.glob("*/state.json")):
            if state_file.is_symlink():
                continue
            try:
                data = json.loads(state_file.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    raise ValueError("not an object")
                holder_pid = int(data.get("pid", 0))
                if _pid_alive(holder_pid):
                    active_sessions.add(state_file.parent.name)
            except OSError, ValueError, TypeError:
                quarantine = state_file.with_suffix(".corrupt.json")
                state_file.replace(quarantine)
                corrupt_states.append(state_file.parent.name)

    if os.path.lexists(troot) and not troot.is_symlink() and troot.is_dir():
        for child in sorted(troot.iterdir()):
            if child.name in active_sessions:
                continue
            info = child.lstat()
            if workspace_scratch._is_link_or_mount(child, info):
                continue
            if stat.S_ISDIR(info.st_mode):
                try:
                    workspace_scratch._verify_safe_tree(child)
                except workspace_scratch.CleanupError:
                    continue
                shutil.rmtree(child)
                reaped_tmp.append(child.name)
            elif stat.S_ISREG(info.st_mode):
                child.unlink(missing_ok=True)
                reaped_tmp.append(child.name)
        if not any(troot.iterdir()):
            troot.rmdir()

    return {
        "canonical_root": str(canonical),
        "reaped_locks": reaped_locks,
        "corrupt_states_quarantined": corrupt_states,
        "reaped_tmp_entries": reaped_tmp,
    }


def _safe_evidence_file(canonical: Path, rel: str) -> Path | None:
    """Resolve an evidence path without following symlinks and while blocking secrets."""
    if not rel or "\x00" in rel or "\\" in rel:
        return None
    pure = PurePosixPath(rel)
    if pure.is_absolute() or ".." in pure.parts or not pure.parts:
        return None
    norm = pure.as_posix()
    if sandbox_runner.is_protected_secret_path(norm):
        return None
    cur = canonical
    for part in pure.parts:
        cur = cur / part
        try:
            info = cur.lstat()
        except OSError:
            return None
        if stat.S_ISLNK(info.st_mode):
            return None
    if not cur.is_file():
        return None
    return cur


def _file_sha256(path: Path) -> str | None:
    try:
        info = path.lstat()
    except OSError:
        return None
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_evidence_pins(
    root: Path, records: list[dict[str, object]]
) -> dict[str, object]:
    """Verify `#1` memory `evidence_paths` SHA-256 digests without reading secrets or symlinks."""
    canonical = resolve_canonical_root(root)
    valid: list[str] = []
    stale: list[dict[str, object]] = []
    for record in records:
        rec_id = str(record.get("id", "unknown"))
        pins = record.get("evidence_paths")
        if not isinstance(pins, dict) or not pins:
            stale.append({"id": rec_id, "reason": "missing evidence_paths"})
            continue
        drifted: list[str] = []
        for rel, expected_hash in pins.items():
            rel_str = str(rel)
            target = _safe_evidence_file(canonical, rel_str)
            if target is None:
                drifted.append(f"{rel_str}:unsafe-or-missing")
                continue
            actual = _file_sha256(target)
            if actual != str(expected_hash):
                drifted.append(f"{rel_str}:changed-or-missing")
        if drifted:
            stale.append({"id": rec_id, "reason": "evidence-drifted", "paths": drifted})
        else:
            valid.append(rec_id)
    return {
        "valid_ids": valid,
        "stale_records": stale,
        "stale_count": len(stale),
    }


def main(argv: list[str] | None = None) -> int:
    desc = (__doc__ or "Workspace sessions runtime manager").splitlines()[0]
    parser = _ArgParser(description=desc)
    sub = parser.add_subparsers(dest="command", required=True)
    p_rec = sub.add_parser("recover")
    p_rec.add_argument("--root", type=Path, default=Path.cwd())
    p_root = sub.add_parser("canonical-root")
    p_root.add_argument("--path", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        if args.command == "recover":
            print(json.dumps(recover_runtime_zones(args.root), ensure_ascii=False))
            return 0
        print(
            json.dumps(
                {"canonical_root": str(resolve_canonical_root(args.path))},
                ensure_ascii=False,
            )
        )
        return 0
    except (SessionRuntimeError, OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
