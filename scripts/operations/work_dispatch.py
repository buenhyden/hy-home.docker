#!/usr/bin/env python3
"""Run shell work units in worktrees, and fence native subagent units.

A plan lists units with their command, or a native unit run by a subagent of
the parent's own provider session, plus dependencies, owned paths and shared
resources. The dispatcher never starts a model itself: for a native unit the
parent calls `claim` (the bound request brief must allow dispatch to every
owned path, and the leases are taken), hands the returned envelope to its
native child, then calls `settle` with the child id and outcome the provider
reported, or `release` to cancel. A native unit names its parent's provider
(claude, codex or antigravity). `claim` binds the workspace identity and
generation of the main checkout; `settle` and `integrate` admit that pair again
before they change state, so a fenced, maintenance or newer generation refuses
them, and a verification token is never delegated. `settle` refuses a change
outside every unit's owned paths, a moved HEAD and a lost lease. `integrate`
runs the integration checks once every native unit has settled, and only once
successfully. A shell unit starts only when every
dependency succeeded and it holds a
lease on each owned path and shared resource; each lease carries a fencing
generation, so a result whose lease expired or was taken over is refused. A
worktree separates files, not processes: it is not a sandbox. A result that
changes a path outside the unit's ownership is refused. A failure blocks only
its downstream units. Cancelling kills each running worker's process group
and starts nothing more. When every unit succeeded, the integrator applies
the patches on the base commit and runs the integration checks again; a
worker's own success is never the integrated result.
"""

from __future__ import annotations

import argparse
import graphlib
import hashlib
import json
import math
import os
import posixpath
import re
import shutil
import signal
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.lib.hooks import session_capture as capture  # noqa: E402
from scripts.lib.ops import memory_layout, store_identity  # noqa: E402
from scripts.lib.ops.dispatch_process import (  # noqa: E402
    ProcessError as PlanError,
)
from scripts.lib.ops.dispatch_process import (  # noqa: E402
    _bootstrap,
    _budget,
    _disk_problem,
    _finish_environment,
    _git_view,
    _group_absent,
    _kill,
    _scope_absent,
    _spawn,
    _write_record,
)
from scripts.lib.ops.environment_admission import (  # noqa: E402
    AdmissionError,
    process_identity,
    process_status,
)
from scripts.operations.lab import LabError  # noqa: E402

STORE_NAME = "dispatch.sqlite3"
CANCEL_NAME = "cancel"
DEFAULT_WORKERS = 2
DEFAULT_INTEGRATION_TIMEOUT = 600
# A unit id becomes a path component, so it must be a plain token.
UNIT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
TICK = 0.05


def _under(path: str, owner: str) -> bool:
    owner = owner.rstrip("/")
    return path == owner or path.startswith(owner + "/")


def _conflicts(a: str, b: str) -> bool:
    if a.startswith("path:") and b.startswith("path:"):
        return _under(a[5:].rstrip("/"), b[5:]) or _under(b[5:].rstrip("/"), a[5:])
    return a == b


class Leases:
    """Resource leases with a generation per resource that fences old holders."""

    def __init__(self, directory: Path, admission=None) -> None:
        """`admission` (root, generation) is the run's; by default the one
        current now, kept for this object's life so a run admitted in one
        generation is refused in the next instead of joining it."""
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = directory / STORE_NAME
        if admission is None:
            admission = memory_layout.runtime_admission(self.path)
        self.admission = admission

    def _connect(self) -> sqlite3.Connection:
        # The read-only purpose and ownership gate runs before any DDL or write.
        admission = self.admission
        connection = store_identity.open_store(
            self.path,
            "dispatch-lease",
            timeout=5.0,
            generation=None if admission is None else admission[1],
            admission=admission,
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS leases (resource TEXT PRIMARY KEY,"
            " generation INTEGER NOT NULL, holder TEXT, expires REAL NOT NULL)"
        )
        return connection

    def acquire(self, resources, holder: str, ttl: float) -> dict | None:
        """All resources at once with new generations, or None if any is held."""
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            now = time.time()
            held = connection.execute(
                "SELECT resource FROM leases WHERE expires > ? AND holder != ?",
                (now, holder),
            ).fetchall()
            if any(_conflicts(r, h) for r in resources for (h,) in held):
                connection.execute("ROLLBACK")
                return None
            tokens = {}
            for resource in resources:
                row = connection.execute(
                    "SELECT generation FROM leases WHERE resource=?", (resource,)
                ).fetchone()
                tokens[resource] = (row[0] if row else 0) + 1
                connection.execute(
                    "INSERT OR REPLACE INTO leases VALUES (?,?,?,?)",
                    (resource, tokens[resource], holder, now + ttl),
                )
            connection.execute("COMMIT")
            return tokens
        finally:
            connection.close()

    def valid(self, tokens: dict, holder: str) -> bool:
        """True only while every lease is unexpired at the same generation."""
        connection = self._connect()
        try:
            now = time.time()
            for resource, generation in tokens.items():
                row = connection.execute(
                    "SELECT generation, holder, expires FROM leases WHERE resource=?",
                    (resource,),
                ).fetchone()
                if row is None or row[0] != generation or row[1] != holder:
                    return False
                if row[2] <= now:
                    return False
            return True
        finally:
            connection.close()

    def release_run(self, run_id: str) -> None:
        """Free every lease a run still holds, for a dispatcher that died."""
        connection = self._connect()
        try:
            connection.execute(
                "UPDATE leases SET expires=0, holder=NULL WHERE holder LIKE ?",
                (run_id + ":%",),
            )
        finally:
            connection.close()

    def release(self, tokens: dict, holder: str) -> None:
        connection = self._connect()
        try:
            for resource, generation in tokens.items():
                connection.execute(
                    "UPDATE leases SET expires=0, holder=NULL"
                    " WHERE resource=? AND generation=? AND holder=?",
                    (resource, generation, holder),
                )
        finally:
            connection.close()


def _git(repo: Path, *args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, input=data
    ).stdout


def _wt(gitdir: str, tree: Path, *args: str, data: bytes | None = None) -> bytes:
    """Git in a worktree through its recorded Git directory.

    A worker can delete or rewrite the worktree's `.git` file; without the
    explicit directory Git would walk up into the main repository.
    """
    return _git(tree, f"--git-dir={gitdir}", f"--work-tree={tree}", *args, data=data)


def _names(raw: bytes) -> list[str]:
    return [os.fsdecode(name) for name in raw.split(b"\0") if name]


def _remove_worktree(repo: Path, tree: Path) -> bool:
    subprocess.run(
        ["git", "-C", str(repo), "worktree", "remove", "--force", str(tree)],
        capture_output=True,
        check=False,
    )
    # Delete only a run's own worktree folder, never a path a plan could name.
    if tree.parent.name == "wt" and tree.parent.parent.parent.name == "runs":
        shutil.rmtree(tree, ignore_errors=True)
    return not tree.exists()


def _exited(process: subprocess.Popen) -> bool:
    """True once the leader exited, without reaping it.

    The leader stays a zombie until `wait`, so its process group id cannot be
    reused while the group is killed.
    """
    try:
        return (
            os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            is not None
        )
    except ChildProcessError:
        return True


def _killpg(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _argv(value) -> bool:
    """A command Popen can start: a non-empty list of strings without NUL."""
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(part, str) and "\0" not in part for part in value)
    )


def _validate(plan: dict) -> dict[str, dict]:
    units = plan.get("units") or []
    ids = [u.get("id") for u in units]
    if not units or not all(ids) or len(set(ids)) != len(ids):
        raise PlanError("units need unique ids")
    for uid in ids:
        if not isinstance(uid, str) or not UNIT_ID.fullmatch(uid) or ".." in uid:
            raise PlanError(f"unit id {uid!r} is not a plain token")
    graph = {}
    for u in units:
        if "provider" in u:
            # C03: the external CLI worker is retired; a provider runs a
            # child natively in the parent's session instead.
            raise PlanError(f"{u['id']}: provider units are retired; use native")
        if "native" in u:
            native = u["native"]
            if "command" in u:
                raise PlanError(f"{u['id']} names both a command and native")
            if not isinstance(native, dict) or not (
                isinstance(native.get("role"), str) and native["role"]
            ):
                raise PlanError(f"{u['id']}: native needs a role")
            # The child runs under the parent's own provider session, which the
            # dispatcher cannot observe, so the plan names it.
            if native.get("provider") not in NATIVE_PROVIDERS:
                raise PlanError(
                    f"{u['id']}: native provider must be one of "
                    + ", ".join(sorted(NATIVE_PROVIDERS))
                )
            # The timeout is the lease TTL, so it must be a real, bounded time.
            limit = u.get("timeout", NATIVE_TIMEOUT)
            if (
                type(limit) not in (int, float)
                or not math.isfinite(limit)
                or not 1 <= limit <= MAX_NATIVE_TIMEOUT
            ):
                raise PlanError(
                    f"{u['id']}: timeout must be 1 to {MAX_NATIVE_TIMEOUT} seconds"
                )
            if not all(
                isinstance(plan.get(key), str) and plan[key]
                for key in ("session", "request_revision")
            ):
                raise PlanError(
                    "a native unit needs the plan's session and request_revision"
                )
        elif not _argv(u.get("command")):
            raise PlanError(f"{u['id']} needs a command list of strings")
        for dep in u.get("depends_on", []):
            if dep not in ids:
                raise PlanError(f"{u['id']} depends on unknown {dep}")
        for path in u.get("owned_paths", []):
            norm = posixpath.normpath(path)
            if posixpath.isabs(path) or norm == ".." or norm.startswith("../"):
                raise PlanError(f"{u['id']} owns a path outside the repository")
            if norm == ".":
                raise PlanError(f"{u['id']} must name paths, not the whole repository")
        graph[u["id"]] = set(u.get("depends_on", []))
    if len({"native" in u for u in units}) > 1:
        raise PlanError("a plan holds only shell units or only native units")
    if len({u["native"]["provider"] for u in units if "native" in u}) > 1:
        raise PlanError("a native plan runs under one parent provider session")
    for unit in units:
        if "native" not in unit:  # a native child starts no local process
            _budget(unit.get("resource_budget"), unit.get("timeout", 600))
    _budget(
        plan.get("integration_resource_budget"),
        plan.get("integration_timeout", DEFAULT_INTEGRATION_TIMEOUT),
    )
    if not all(_argv(check) for check in plan.get("integration_checks", [])):
        raise PlanError("integration checks must be command lists of strings")
    try:
        tuple(graphlib.TopologicalSorter(graph).static_order())
    except graphlib.CycleError as error:
        raise PlanError(f"dependency cycle: {error.args[1]}") from error
    return {u["id"]: u for u in units}


def _ancestors(units: dict, uid: str) -> set[str]:
    seen, stack = set(), list(units[uid].get("depends_on", []))
    while stack:
        dep = stack.pop()
        if dep not in seen:
            seen.add(dep)
            stack.extend(units[dep].get("depends_on", []))
    return seen


def _brief_problem(repo: Path, plan: dict, owned: list[str]) -> str | None:
    """None when the bound brief allows dispatch to every owned path."""
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.lib.hooks.request_brief",
            "check",
            plan["session"],
            "dispatch",
            plan["request_revision"],
            str(plan.get("brief_revision", "")),
            *owned,
        ],
        cwd=repo,
        env=dict(os.environ, PYTHONPATH=str(ROOT)),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if result.returncode == 0:
        return None
    return (result.stderr.strip().splitlines() or ["brief check failed"])[0][:200]


def _execution_admission(repo, *, recovery=False):
    from scripts.operations.lab import execution_admission

    return execution_admission(repo, recovery=recovery)


def cancel(state: Path) -> None:
    """Ask every run that started before now on this state directory to stop."""
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    (state / CANCEL_NAME).touch()


def run(repo: Path, state: Path, plan: dict, store_admission=None) -> dict:
    """`store_admission` (root, generation) is the one main took for this run;
    the lease store keeps it rather than the generation current when opened."""
    units = _validate(plan)
    if any("native" in u for u in units.values()):
        raise PlanError("native units are claimed and settled, not run")
    leases = Leases(state, store_admission)
    admission = _execution_admission(repo)
    started_wall = time.time()
    run_id = time.strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:6]
    root = state / "runs" / run_id
    (root / "wt").mkdir(parents=True)
    (root / "dispatcher.pid").write_text(str(os.getpid()))
    _write_record(root / "dispatcher.json", process_identity())
    base = _git(repo, "rev-parse", plan.get("base", "HEAD")).decode().strip()
    lease_seconds = float(plan.get("lease_seconds", 0))
    workers = max(
        1, min(int(plan.get("max_workers", DEFAULT_WORKERS)), os.cpu_count() or 1)
    )
    start = time.monotonic()
    result = {uid: {"id": uid, "status": "pending"} for uid in units}
    done_order: list[str] = []
    patches: dict[str, bytes] = {}
    running: dict[str, dict] = {}
    cancelled = False

    def cancel_requested() -> bool:
        try:
            return (state / CANCEL_NAME).stat().st_mtime >= started_wall
        except FileNotFoundError:
            return False

    def clock() -> float:
        return round(time.monotonic() - start, 3)

    def finish(uid: str, status: str, reason: str = "") -> None:
        result[uid].update(status=status, reason=reason, finished=clock())
        job = running.pop(uid)
        if not _finish_environment(job, admission):
            result[uid].update(status="failed", reason="environment cleanup unverified")
            return
        leases.release(job["tokens"], job["holder"])
        shutil.rmtree(job["git_view"], ignore_errors=True)
        _remove_worktree(repo, job["worktree"])
        (root / f"{uid}.pgid").unlink(missing_ok=True)

    def collect(uid: str, job: dict) -> None:
        # Background children must not outlive the worker into the checks.
        _killpg(job["process"].pid)
        code = job["process"].wait()
        if code != 0:
            return finish(uid, "failed", f"exit {code}")
        gitdir, tree = job["gitdir"], job["worktree"]
        try:
            _wt(gitdir, tree, "add", "-A")
            changed = _wt(
                gitdir,
                tree,
                "diff",
                "--cached",
                "--no-renames",
                "--name-only",
                "-z",
                job["start"],
            )
        except subprocess.CalledProcessError:
            return finish(uid, "rejected", "worktree damaged")
        paths = _names(changed)
        outside = [p for p in paths if not any(_under(p, o) for o in job["owned"])]
        if outside:
            return finish(uid, "rejected", "outside ownership: " + ", ".join(outside))
        if not leases.valid(job["tokens"], job["holder"]):
            return finish(uid, "rejected", "stale lease")
        patch = _wt(
            gitdir, tree, "diff", "--cached", "--no-renames", "--binary", job["start"]
        )
        # Workers can reach the run folder, so the accepted patch is kept in
        # memory and the file is a record that is never read back.
        patches[uid] = patch
        (root / f"{uid}.patch").write_bytes(patch)
        result[uid]["changed"] = paths
        done_order.append(uid)
        finish(uid, "succeeded")

    def launch(u: dict) -> None:
        holder = f"{run_id}:{u['id']}"
        owned = [posixpath.normpath(p) for p in u.get("owned_paths", [])]
        resources = ["path:" + p for p in owned] + list(u.get("shared_resources", []))
        timeout = float(u.get("timeout", 600))
        tokens = leases.acquire(resources, holder, lease_seconds or timeout + 60)
        if tokens is None:
            return
        command = u.get("command")
        tree = root / "wt" / u["id"]
        reservation = None
        spawn_attempted = False
        view = root / "git" / u["id"]
        try:
            budget = _budget(u.get("resource_budget"), timeout)
            reservation = admission.admit(services=(), budget=budget, kind="worker")
            _git(repo, "worktree", "add", "--detach", "-q", str(tree), base)
            gitdir = _git(tree, "rev-parse", "--absolute-git-dir").decode().strip()
            ancestors = _ancestors(units, u["id"])
            for prior in done_order:
                if prior in ancestors and patches[prior]:
                    _wt(gitdir, tree, "apply", "--index", "-", data=patches[prior])
            start_tree = _wt(gitdir, tree, "write-tree").decode().strip()
            _git_view(gitdir, tree, base, view, budget["disk_bytes"])
            env = dict(
                os.environ,
                HY_TASK=str(plan.get("task", "")),
                HY_BRIEF_REVISION=str(plan.get("brief_revision", "")),
                HY_WORK_UNIT=u["id"],
                HY_FENCE=json.dumps(tokens),
            )
            with open(root / f"{u['id']}.log", "wb") as log:
                spawn_attempted = True
                execution = _spawn(
                    command,
                    root=root,
                    name=u["id"],
                    cwd=tree,
                    env=env,
                    stdout=log,
                    admission=admission,
                    budget=budget,
                    kind="worker",
                    reservation=reservation,
                    git_view=view,
                    disk_paths=(tree, view, root / f"{u['id']}.log"),
                )
        except (
            subprocess.SubprocessError,
            OSError,
            AdmissionError,
            ValueError,
            LabError,
        ) as error:
            safe_cleanup = not spawn_attempted
            if not safe_cleanup and reservation is not None:
                safe_cleanup = not any(
                    row["token"] == reservation["token"] for row in admission.records()
                )
            if safe_cleanup:
                shutil.rmtree(view, ignore_errors=True)
                _remove_worktree(repo, tree)
                if reservation is not None and not spawn_attempted:
                    admission.release(reservation["token"], verify=lambda _: True)
                leases.release(tokens, holder)
            reason = (
                f"setup failed: {error.cmd[3:6]}"
                if isinstance(error, subprocess.CalledProcessError)
                else f"could not start: {error}"
            )
            result[u["id"]].update(status="failed", reason=reason)
            return
        running[u["id"]] = dict(
            **execution,
            git_view=view,
            tokens=tokens,
            holder=holder,
            worktree=tree,
            gitdir=gitdir,
            start=start_tree,
            owned=owned,
            deadline=time.monotonic() + timeout,
        )
        result[u["id"]].update(status="running", started=clock(), fence=tokens)

    try:
        while True:
            if not cancelled and cancel_requested():
                cancelled = True
                for uid, job in list(running.items()):
                    _kill(job["process"])
                    finish(uid, "cancelled", "cancel requested")
            for uid, job in list(running.items()):
                problem = _disk_problem(job["disk_paths"], job["disk_budget"])
                if problem:
                    _kill(job["process"])
                    finish(uid, "failed", problem)
                elif _exited(job["process"]):
                    collect(uid, job)
                elif time.monotonic() > job["deadline"]:
                    _kill(job["process"])
                    finish(uid, "failed", "timeout")
            for uid, u in units.items():
                entry = result[uid]
                if entry["status"] != "pending":
                    continue
                deps = [result[d]["status"] for d in u.get("depends_on", [])]
                if cancelled or any(
                    s not in ("pending", "running", "succeeded") for s in deps
                ):
                    entry.update(
                        status="blocked",
                        reason="cancel requested" if cancelled else "upstream failed",
                    )
                elif all(s == "succeeded" for s in deps) and len(running) < workers:
                    launch(u)
            if not running and all(r["status"] != "pending" for r in result.values()):
                break
            time.sleep(TICK)
    finally:
        for uid, job in list(running.items()):
            _kill(job["process"])
            finish(uid, "cancelled", "dispatcher stopped")
        _git(repo, "worktree", "prune")

    integration = {"status": "not run"}
    if not cancelled and all(r["status"] == "succeeded" for r in result.values()):
        owned = [
            posixpath.normpath(p)
            for u in units.values()
            for p in u.get("owned_paths", [])
        ]
        integration = _integrate(
            repo,
            root,
            base,
            done_order,
            plan.get("integration_checks", []),
            patches,
            owned,
            float(plan.get("integration_timeout", DEFAULT_INTEGRATION_TIMEOUT)),
            cancel_requested,
            admission,
            plan.get("integration_resource_budget"),
        )
        cancelled = integration["status"] == "cancelled"
    status = (
        "cancelled"
        if cancelled
        else "succeeded"
        if integration["status"] == "passed"
        else "failed"
    )
    report = {
        "run_id": run_id,
        "task": plan.get("task"),
        "brief_revision": plan.get("brief_revision"),
        "base": base,
        "max_workers": workers,
        "status": status,
        "elapsed_seconds": clock(),
        "unit_seconds": round(
            sum(r.get("finished", 0) - r.get("started", 0) for r in result.values()),
            3,
        ),
        "units": list(result.values()),
        "integration": integration,
    }
    (root / "report.json").write_text(json.dumps(report, indent=2))
    return report


NATIVE_TIMEOUT = 1800
MAX_NATIVE_TIMEOUT = 86400
# The Provider Registry's provider ids; a test keeps the two equal.
NATIVE_PROVIDERS = frozenset({"claude", "codex", "antigravity"})
# What the provider reported for the child, and the unit status it settles to.
OUTCOMES = {"completed": None, "failed": "failed", "cancelled": "cancelled"}


def _git_context(repo: Path) -> dict:
    """The Git and common directories of a work tree.

    Taken at claim, before any child runs, and kept in the claim record
    outside the work tree: later steps run Git through these recorded
    directories, never through a `.git` pointer a child could rewrite; the
    pointer itself is a digested control file.
    """

    def ask(*args: str) -> str:
        return str(Path(_git(repo, "rev-parse", *args).decode().strip()).resolve())

    return {
        "git_dir": ask("--absolute-git-dir"),
        "common_dir": ask("--path-format=absolute", "--git-common-dir"),
    }


def _context(record: dict) -> dict:
    """The claim's recorded Git context; never re-read from the work tree."""
    if not isinstance(record.get("git"), dict):
        raise PlanError(f"{record['id']}: the claim has no recorded Git directory")
    return record["git"]


def _memory_root(repo: Path, context: dict | None = None) -> Path:
    """The main checkout's memory root, also from a linked worktree."""
    common = Path((context or _git_context(repo))["common_dir"])
    return memory_layout.memory_root(common.parent)


def _admit_native(repo: Path, record: dict | None = None, context=None) -> tuple:
    """(workspace_id, generation) admitted now, or a claim's own pair rechecked.

    No per-branch store and no second epoch: every worktree admits against the
    one identity of the main checkout. A verification token is cutover control
    and is never delegated to a child, so native work refuses it outright.
    """
    if os.environ.get(memory_layout.config()["token_env"]):
        raise memory_layout.LayoutError(
            "VERIFY_TOKEN_NOT_DELEGABLE", "native delegation never carries it"
        )
    if record is not None:
        context = _context(record)
    root = _memory_root(repo, context)
    if record is None:
        generation = memory_layout.admission(root)
    else:
        generation = record.get("generation")
    # "native" names no store, so only the identity's state and fence apply.
    identity = memory_layout.admit(root, "native", "write", generation=generation)
    workspace = identity["workspace_id"] if identity else None
    if record is not None and workspace != record.get("workspace_id"):
        raise memory_layout.LayoutError(
            "WORKSPACE_MISMATCH", "the workspace identity changed since the claim"
        )
    return workspace, generation


def native_state_default() -> Path:
    """Native claim records and leases live where no child can edit them."""
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local/state")
    return Path(base) / "hy-home" / "dispatch"


def _native_root(repo: Path, state: Path, plan: dict) -> Path:
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    if state.resolve().is_relative_to(repo.resolve()):
        # A child can write the work tree, so its records must not be there.
        raise PlanError("native state must be outside the work tree")
    # The plan must not change between claim and integrate; its digest names
    # the run, so an edited plan starts a new one.
    key = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()[:16]
    root = state / "native" / key
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return root


def _native_unit(units: dict, uid: str) -> dict:
    if uid not in units or "native" not in units[uid]:
        raise PlanError(f"{uid} is not a native unit of this plan")
    return units[uid]


def _record(root: Path, uid: str) -> dict:
    try:
        text = (root / f"{uid}.json").read_text()
    except FileNotFoundError:
        return {"id": uid, "status": "pending"}
    # An empty record is a claim still being admitted.
    return json.loads(text) if text else {"id": uid, "status": "claiming"}


def _save(root: Path, uid: str, record: dict) -> None:
    path = root / f"{uid}.json"
    path.write_text(json.dumps(record, indent=2))
    os.chmod(path, 0o600)


def _digest(target: Path) -> str:
    try:
        info = target.lstat()
    except FileNotFoundError:
        return "absent"
    if stat.S_ISLNK(info.st_mode):
        return "link:" + os.readlink(target)
    if stat.S_ISDIR(info.st_mode):
        # ponytail: changes inside an ignored or nested-repo dir are unseen
        # unless it is owned or one the checks load from (LOADED)
        return "dir"
    return f"{info.st_mode:o}:" + hashlib.sha256(target.read_bytes()).hexdigest()


def _inode(target: Path) -> str:
    """A file's identity without reading it. A same-user writer can put back
    size and mtime but not ctime, so any write, chmod or utime shows."""
    info = target.lstat()
    if stat.S_ISLNK(info.st_mode):
        return "link:" + os.readlink(target)
    return (f"{info.st_mode:o}:{info.st_size}:{info.st_ino}:"
            f"{info.st_mtime_ns}:{info.st_ctime_ns}")  # fmt: skip


def _tree_digest(folder: Path, sign=_digest) -> str:
    """Every name, link and file below an ignored folder, bytecode included:
    a check run with -E or -I ignores the private cache and loads it."""
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        digest.update(f"{path.relative_to(folder)}\0{sign(path)}\0".encode())
    return "tree:" + digest.hexdigest()


# Ignored folders the checks load code from wherever they sit: interpreters,
# installed packages and bytecode.
LOADED = frozenset({".venv", "venv", "node_modules", "__pycache__"})


def _deep(units: dict) -> list[str]:
    """The plan's owned paths: an ignored folder there is digested whole."""
    return [posixpath.normpath(p) for u in units.values()
            for p in u.get("owned_paths", [])]  # fmt: skip


class GitControlChanged(Exception):
    """A Git control file differs from the claim; Git was not run on it."""


# Config that makes Git run a command or read a file the child can write.
UNSAFE_CONFIG = r"^(filter\..*\.(process|clean|smudge)|include\.path|includeif\..*)$"


def _controls(repo: Path, context: dict) -> dict[str, str]:
    """Digests of the files that steer Git, read without running Git."""
    gitdir, common = Path(context["git_dir"]), Path(context["common_dir"])
    files = {
        ".git": repo / ".git",
        ".git/commondir": gitdir / "commondir",
        ".git/gitdir": gitdir / "gitdir",
        ".git/HEAD": gitdir / "HEAD",
        ".git/config.worktree": gitdir / "config.worktree",
        ".git/info/sparse-checkout": gitdir / "info" / "sparse-checkout",
        ".git/config": common / "config",
        ".git/info/exclude": common / "info" / "exclude",
        ".git/info/attributes": common / "info" / "attributes",
    }
    for hook in sorted((common / "hooks").glob("*")):
        files[".git/hooks/" + hook.name] = hook
    return {name: _digest(path) for name, path in files.items()}


def _is_control(name: str) -> bool:
    return name == ".git" or name.startswith(".git/")


def _dirty(repo: Path, context: dict, expected: dict | None = None, deep=()):
    """HEAD and the state of every changed, untracked or ignored file, plus the
    Git control files.

    With `expected` (a claim snapshot) the control files are compared first and
    a mismatch raises GitControlChanged before any Git command runs. Git then
    runs through the recorded directories with fsmonitor and hooks off, after
    refusing filter drivers and includes, and compares the work tree with a
    private index read from HEAD, so assume-unchanged and skip-worktree flags in
    the child-writable index hide nothing; each path's real index entry and
    flag are part of its digest. The control files are compared again after.
    No user excludes file applies, and an ignored folder at or inside a
    `deep` (owned) path is digested file by file, and every ignored LOADED
    folder (virtualenv, node_modules, bytecode) by each file's stat, so no
    ignore rule hides what a check can load.
    ponytail: a native child runs as the same user, so this protects the
    integrity of the verdict, not a privilege boundary.
    """
    controls = _controls(repo, context)
    if expected is not None:
        before = {k: v for k, v in expected.items() if _is_control(k)}
        moved = _changes(before, controls)
        if moved:
            pointer = "Git directory pointer changed; " if ".git" in moved else ""
            raise GitControlChanged(
                pointer + "Git control changed: " + ", ".join(moved)
            )
    # Only the repository's own digested config counts: no system or global
    # config, attributes file, line-ending conversion or replace objects.
    verdict = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
                   GIT_NO_REPLACE_OBJECTS="1")  # fmt: skip
    base = ["git", f"--git-dir={context['git_dir']}", f"--work-tree={repo}",
            "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null",
            "-c", "core.attributesFile=/dev/null", "-c", "core.autocrlf=false",
            "-c", "core.excludesFile=/dev/null"]  # fmt: skip

    def run(*args: str, env=verdict, check=True) -> subprocess.CompletedProcess:
        return subprocess.run([*base, *args], env=env, cwd=repo, check=check,
                              capture_output=True)  # fmt: skip

    unsafe = run("config", "--get-regexp", UNSAFE_CONFIG, check=False)
    if unsafe.returncode == 0:
        names = sorted(
            {line.split()[0] for line in unsafe.stdout.decode().splitlines()}
        )
        raise PlanError("Git filter or include config is refused: " + ", ".join(names))
    commit = run("rev-parse", "HEAD").stdout.decode().strip()
    tree = run("rev-parse", "HEAD^{tree}").stdout.decode().strip()
    staged = {}
    for entry in filter(None, run("ls-files", "-s", "-v", "-z").stdout.split(b"\0")):
        meta, path = entry.split(b"\t", 1)
        staged[os.fsdecode(path)] = os.fsdecode(meta)
    committed = {}
    for entry in filter(None, run("ls-tree", "-r", "-z", tree).stdout.split(b"\0")):
        meta, path = entry.split(b"\t", 1)
        mode, _, blob = os.fsdecode(meta).split()
        committed[os.fsdecode(path)] = f"H {mode} {blob} 0"
    with tempfile.TemporaryDirectory() as private:
        index = dict(verdict, GIT_INDEX_FILE=str(Path(private) / "index"))
        run("read-tree", tree, env=index)
        raw = run("status", "--porcelain=v1", "-z", "--untracked-files=all",
                  "--ignored=matching", "--no-renames", env=index).stdout  # fmt: skip
    digests = {}
    for entry in filter(None, raw.split(b"\0")):
        path = os.fsdecode(entry[3:]).rstrip("/")
        digest = _digest(repo / path)
        if digest == "dir" and LOADED & set(Path(path).parts):
            # ponytail: stat only, no content read: one lstat per file, about
            # 0.3 s for this .venv and 4 s for a 29k-file node_modules per
            # gate. An ignored folder that merely contains a .venv, and
            # dependencies outside the work tree, stay unseen.
            digest = _tree_digest(repo / path, _inode)
        elif digest == "dir" and any(_under(path, o) or _under(o, path) for o in deep):
            digest = _tree_digest(repo / path)
        digests[path] = os.fsdecode(entry[:2]) + ":" + digest
    # Tracked paths by their raw bytes too, whatever Git reports for them.
    for path in committed:
        digests.setdefault(path, "clean:" + _digest(repo / path))
    head = f"{commit} {tree}"
    for path in set(staged) | set(committed):
        if staged.get(path) != committed.get(path):
            digests[path] = (digests.get(path, "clean:" + _digest(repo / path))
                             + "|index:" + str(staged.get(path)))  # fmt: skip
    if _controls(repo, context) != controls:
        raise GitControlChanged("Git control changed while Git ran")
    digests.update(controls)
    return head, digests


def _changes(before: dict, after: dict) -> list[str]:
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


def _output_digest(now: dict, paths) -> str:
    """The digest of a settled unit's paths as they are now."""
    body = json.dumps({p: now.get(p) for p in paths}, sort_keys=True)
    return hashlib.sha256(body.encode()).hexdigest()


def _drifted(records, now: dict) -> list[str]:
    """Succeeded units whose settled paths no longer match their digest."""
    return [r["id"] for r in records if r["status"] == "succeeded"
            and _output_digest(now, r.get("changed", [])) != r.get("output_digest")]  # fmt: skip


def _gate(repo: Path, records: list, claimed: list, deep=()) -> tuple:
    """The integration gate, run before and after the checks: (problem, seen).

    Every change since the first claim must belong to a settled unit, so
    nothing written after or between settles slips through.
    """
    first = min(claimed, key=lambda r: r["claimed"])
    try:
        head, now = _dirty(repo, _context(first), first["snapshot"], deep)
    except GitControlChanged as error:
        return str(error), None
    settled = {p for r in records for p in r.get("changed", [])}
    stray = [p for p in _changes(first["snapshot"], now) if p not in settled]
    drifted = _drifted(records, now)
    if head != first["head"]:
        return "HEAD moved during the run", now
    if stray:
        return "unsettled change: " + ", ".join(stray), now
    if drifted:
        return "output digest changed: " + ", ".join(drifted), now
    return None, now


def claim(repo: Path, state: Path, plan: dict, uid: str) -> dict:
    """Admit one native unit and return the envelope for its child."""
    units = _validate(plan)
    unit = _native_unit(units, uid)
    root = _native_root(repo, state, plan)
    context = _git_context(repo)
    # A fenced identity claims nothing.
    workspace, generation = _admit_native(repo, context=context)
    path = root / f"{uid}.json"
    try:
        os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    except FileExistsError:
        raise PlanError(f"{uid} was already claimed") from None
    try:
        for dep in unit.get("depends_on", []):
            if _record(root, dep)["status"] != "succeeded":
                raise PlanError(f"{uid} depends on {dep}, which has not settled")
        owned = [posixpath.normpath(p) for p in unit.get("owned_paths", [])]
        problem = _brief_problem(repo, plan, owned)
        if problem:
            raise PlanError(problem)
        holder = f"native:{root.name}:{uid}"
        resources = ["path:" + p for p in owned] + list(
            unit.get("shared_resources", [])
        )
        timeout = float(unit.get("timeout", NATIVE_TIMEOUT))
        tokens = Leases(state).acquire(resources, holder, timeout)
        if tokens is None:
            raise PlanError(f"{uid}: an owned path or resource is held by another unit")
        head, snapshot = _dirty(repo, context, deep=_deep(units))
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    provider = unit["native"]["provider"]
    _save(root, uid, {"id": uid, "status": "running", "holder": holder,
                      "fence": tokens, "head": head, "snapshot": snapshot,
                      "git": context, "provider": provider, "workspace_id": workspace,
                      "generation": generation, "claimed": time.time()})  # fmt: skip
    return {
        "unit": uid,
        "role": unit["native"]["role"],
        "provider": provider,
        "workspace_id": workspace,
        "generation": generation,
        "owned_paths": owned,
        "fence": tokens,
        "session": plan["session"],
        "request_revision": plan["request_revision"],
        "brief_revision": str(plan.get("brief_revision", "")),
        "deadline_seconds": timeout,
    }


def settle(
    repo: Path, state: Path, plan: dict, uid: str, child: str, outcome="completed"
) -> dict:
    """Check a finished native child's changes and free its leases.

    `outcome` is what the provider reported for the child; a failed or
    cancelled child settles to that status and is never integrated.
    """
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome must be one of {', '.join(OUTCOMES)}")
    units = _validate(plan)
    unit = _native_unit(units, uid)
    root = _native_root(repo, state, plan)
    record = _record(root, uid)
    if record["status"] != "running":
        raise PlanError(f"{uid} is not running")
    # Right before the state changes: the claim's identity and generation.
    _admit_native(repo, record)
    context = _context(record)
    leases = Leases(state)
    valid = leases.valid(record["fence"], record["holder"])
    try:
        head, now = _dirty(repo, context, record["snapshot"], _deep(units))
        control = None
    except GitControlChanged as error:
        # Git was not trusted to run: nothing is credited to the unit.
        head, now, control = None, dict(record["snapshot"]), str(error)
    changed = _changes(record["snapshot"], now)
    own = [posixpath.normpath(p) for p in unit.get("owned_paths", [])]
    # A running sibling accounts for its owned paths and a settled one for the
    # exact paths it settled, only while they still match its digest; a
    # pending or released unit accounts for nothing.
    others, settled, siblings = [], set(), []
    for other in units.values():
        if other["id"] == uid:
            continue
        sibling = _record(root, other["id"])
        if sibling["status"] == "running":
            others += [posixpath.normpath(p) for p in other.get("owned_paths", [])]
        elif sibling["status"] == "succeeded":
            siblings.append(sibling)
            if not _drifted([sibling], now):
                settled.update(sibling.get("changed", []))
    mine = [p for p in changed if any(_under(p, o) for o in own)]
    outside = [p for p in changed if p not in mine and p not in settled
               and not any(_under(p, o) for o in others)]  # fmt: skip
    links = [p for p in mine if ":link:" in now.get(p, "")]
    # Every check runs whatever the child reported; a violation is never
    # hidden behind a reported failure or cancellation.
    violations = [control] if control else []
    if control is None and head != record["head"]:
        violations.append("HEAD moved while the child ran")
    if outside:
        violations.append("outside ownership: " + ", ".join(outside))
    if links:
        violations.append("owned result holds a link: " + ", ".join(links))
    output_digest = _output_digest(now, mine)
    if not violations and valid and not OUTCOMES[outcome]:
        # Nothing may change between the checks and the reported success.
        try:
            _, again = _dirty(repo, context, record["snapshot"], _deep(units))
        except GitControlChanged as error:
            violations.append(str(error))
        else:
            if (_output_digest(again, mine) != output_digest
                    or _drifted(siblings, again)):  # fmt: skip
                violations.append("a result changed during settle")
    passed = {
        "workspace generation": True,
        "Git control": control is None,
        "lease": valid,
        "HEAD": control is None and head == record["head"],
        "ownership": not outside,
        "links": not links,
    }
    if violations:
        status, reason = "rejected", "; ".join(violations)
    elif OUTCOMES[outcome]:
        status, reason = OUTCOMES[outcome], f"child {outcome}"
    elif not valid:
        status, reason = "rejected", "stale lease"
    else:
        status, reason = "succeeded", ""
    leases.release(record["fence"], record["holder"])
    record.update(status=status, reason=reason, native_child=child,
                  changed=mine, settled=time.time(), violations=violations,
                  output_digest=output_digest,
                  verification=[k for k, ok in passed.items() if ok])  # fmt: skip
    _save(root, uid, record)
    return {
        **{k: record.get(k) for k in ("id", "status", "reason", "native_child",
                                      "provider", "changed", "output_digest",
                                      "verification", "violations",
                                      "workspace_id", "generation")},
        "started": record["claimed"],
        "finished": record["settled"],
    }  # fmt: skip


def release(repo: Path, state: Path, plan: dict, uid: str) -> dict:
    """Cancel a native unit; the parent stops its child separately."""
    _native_unit(_validate(plan), uid)
    root = _native_root(repo, state, plan)
    record = _record(root, uid)
    if record["status"] == "running":
        Leases(state).release(record["fence"], record["holder"])
    elif record["status"] != "pending":
        raise PlanError(f"{uid} is not running")  # a settled result stays
    record.update(status="cancelled", reason="released", settled=time.time())
    _save(root, uid, record)
    return {"id": uid, "status": "cancelled"}


def integrate_native(repo: Path, state: Path, plan: dict) -> dict:
    """Run the integration checks once every native unit has succeeded."""
    units = _validate(plan)
    root = _native_root(repo, state, plan)
    records = [_record(root, uid) for uid in units]
    claimed = [r for r in records if "claimed" in r]
    runs = state / "runs" / ("native-" + root.name)
    try:
        before = json.loads((runs / "report.json").read_text())["status"]
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        before = None
    if before == "succeeded":
        raise PlanError("this plan was already integrated")
    for record in claimed:  # right before integration: each claim's generation
        _admit_native(repo, record)
    start = min((r["claimed"] for r in claimed), default=time.time())
    integration = {"status": "not run"}
    try:
        cancelled = (state / CANCEL_NAME).stat().st_mtime >= start
    except FileNotFoundError:
        cancelled = False
    if cancelled:
        integration = {"status": "cancelled", "reason": "cancel requested"}
    elif all(r["status"] == "succeeded" for r in records):
        problem, seen = _gate(repo, records, claimed, _deep(units))
        if problem:
            integration = {"status": "failed", "reason": problem}
        else:
            integration = {"status": "passed", "checks": []}
        timeout = float(plan.get("integration_timeout", DEFAULT_INTEGRATION_TIMEOUT))
        # Python reads and writes bytecode only in a private empty cache; a
        # check run with -E or -I ignores this, which the gate's digest of
        # every __pycache__ folder covers.
        cache = tempfile.TemporaryDirectory()
        environment = dict(
            os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=cache.name
        )
        for check in plan.get("integration_checks", []):
            if integration["status"] != "passed":
                break
            # The parent's own checks, run with its permissions; a timed-out
            # check loses its whole process group.
            try:
                process = subprocess.Popen(
                    check, cwd=repo, env=environment, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, start_new_session=True,
                )  # fmt: skip
            except OSError:
                code = None
            else:
                try:
                    code = process.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    _killpg(process.pid)
                    process.wait()
                    code = None
            integration.setdefault("checks", []).append(
                {"command": check, "exit": code}
            )
            if code != 0:
                integration["status"] = "failed"
        cache.cleanup()
        if integration["status"] == "passed":
            # The same gate again: the checks may change no path or control.
            problem, after = _gate(repo, records, claimed, _deep(units))
            if not problem and after != seen:
                problem = "changed during the checks: " + ", ".join(
                    _changes(seen, after)
                )
            if problem:
                integration.update(status="failed", reason=problem)
    status = {"passed": "succeeded", "cancelled": "cancelled"}
    report = {
        "run_id": "native-" + root.name,
        "task": plan.get("task"),
        # The parent's provider session: each unit's child runs under it.
        "session": plan.get("session"),
        "brief_revision": plan.get("brief_revision"),
        "status": status.get(integration["status"], "failed"),
        "units": [
            {
                "id": r["id"],
                "status": r["status"],
                "reason": r.get("reason", ""),
                "native_child": r.get("native_child"),
                "provider": r.get("provider"),
                "changed": r.get("changed", []),
                "output_digest": r.get("output_digest"),
                "started": round(r["claimed"] - start, 3) if "claimed" in r else None,
                "finished": round(r["settled"] - start, 3) if "settled" in r else None,
            }
            for r in records
        ],
        "integration": integration,
    }
    runs.mkdir(parents=True, exist_ok=True)
    (runs / "report.json").write_text(json.dumps(report, indent=2))
    return report


def _integrate(
    repo,
    root,
    base,
    order,
    checks,
    patches,
    owned,
    timeout,
    cancel_requested,
    admission,
    resource_budget,
) -> dict:
    """Apply every unit patch on the base and rerun the integration checks."""
    tree = root / "wt" / "integration"
    _git(repo, "worktree", "add", "--detach", "-q", str(tree), base)
    try:
        for uid in order:
            if not patches[uid]:
                continue
            try:
                _git(tree, "apply", "--index", "-", data=patches[uid])
            except subprocess.CalledProcessError:
                return {"status": "failed", "reason": f"{uid} patch does not apply"}
        names = _git(
            tree, "diff", "--cached", "--no-renames", "--name-only", "-z", base
        )
        outside = [p for p in _names(names) if not any(_under(p, o) for o in owned)]
        if outside:
            return {
                "status": "failed",
                "reason": "outside ownership: " + ", ".join(outside),
            }
        combined = _git(tree, "diff", "--cached", "--no-renames", "--binary", base)
        # The run folder is reachable by workers: replace any planted file and
        # give the operator a digest to compare before applying the patch.
        patch = root / "integrated.patch"
        patch.unlink(missing_ok=True)
        with open(patch, "xb") as handle:
            handle.write(combined)
        found = {"patch": str(patch), "sha256": hashlib.sha256(combined).hexdigest()}
        gitdir = _git(tree, "rev-parse", "--absolute-git-dir").decode().strip()
        for number, check in enumerate(checks):
            reservation = None
            spawn_attempted = False
            view = root / "git" / ("integration-" + str(number))
            try:
                budget = _budget(resource_budget, timeout)
                reservation = admission.admit(services=(), budget=budget, kind="worker")
                _git_view(gitdir, tree, base, view, budget["disk_bytes"])
                spawn_attempted = True
                execution = _spawn(
                    check,
                    root=root,
                    name="integration",
                    cwd=tree,
                    env=os.environ.copy(),
                    stdout=subprocess.DEVNULL,
                    admission=admission,
                    budget=budget,
                    kind="worker",
                    reservation=reservation,
                    git_view=view,
                    disk_paths=(tree, view, patch),
                )
                process = execution["process"]
            except (
                OSError,
                AdmissionError,
                ValueError,
                LabError,
                subprocess.SubprocessError,
            ) as error:
                if not spawn_attempted:
                    shutil.rmtree(view, ignore_errors=True)
                    if reservation is not None:
                        admission.release(reservation["token"], verify=lambda _: True)
                return {
                    "status": "failed",
                    "reason": f"check {check} could not start: {error}",
                    **found,
                }
            deadline = time.monotonic() + timeout
            while not _exited(process):
                problem = _disk_problem(
                    execution["disk_paths"], execution["disk_budget"]
                )
                if problem or cancel_requested() or time.monotonic() > deadline:
                    _kill(process)
                    if _finish_environment(execution, admission):
                        shutil.rmtree(view, ignore_errors=True)
                    if cancel_requested():
                        return {"status": "cancelled", **found}
                    return {
                        "status": "failed",
                        "reason": problem or f"check {check} timeout",
                        **found,
                    }
                time.sleep(TICK)
            problem = _disk_problem(execution["disk_paths"], execution["disk_budget"])
            _killpg(process.pid)
            code = process.wait()
            if not _finish_environment(execution, admission):
                return {
                    "status": "failed",
                    "reason": "environment cleanup unverified",
                    **found,
                }
            shutil.rmtree(view, ignore_errors=True)
            if code != 0 or problem:
                return {
                    "status": "failed",
                    "reason": problem or f"check {check} exit {process.returncode}",
                    **found,
                }
        return {"status": "passed", "checks": len(checks), **found}
    finally:
        _remove_worktree(repo, tree)


def cleanup(repo: Path, state: Path) -> list[str]:
    """Recover recorded owned environments; retain unknown/reused identities."""
    removed = []
    admission = _execution_admission(repo, recovery=True)
    for root in sorted((state / "runs").glob("*")):
        try:
            owner = json.loads((root / "dispatcher.json").read_text())
            if process_status(owner) != "absent":
                continue
        except (OSError, ValueError):
            continue
        records = {r["token"]: r for r in admission.records()}
        recovered = True
        for path in root.glob("*.process.json"):
            try:
                saved = json.loads(path.read_text())
                record = records.get(saved["token"])
                identity = saved["identity"]
                if record is None:
                    if (
                        process_status(identity) == "absent"
                        and _group_absent(identity)
                        and _scope_absent(saved["scope"], saved["token"])
                    ):
                        path.unlink()
                        continue
                    recovered = False
                    continue
                metadata = record.get("metadata", {})
                if (
                    record is None
                    or record["workspace_id"] != admission.workspace_id
                    or record["daemon_id"] != admission.daemon_id
                    or record["kind"] != "worker"
                    or metadata.get("process_file") != str(path)
                    or metadata.get("scope") != saved["scope"]
                ):
                    recovered = False
                    continue
                if (
                    record.get("identity") is not None
                    and record["identity"] != identity
                ):
                    recovered = False
                    continue
                absent = _scope_absent(saved["scope"], saved["token"], stop=True)
                deadline = time.monotonic() + 2
                while (
                    process_status(identity) == "alive" and time.monotonic() < deadline
                ):
                    time.sleep(TICK)
                if not admission.release(
                    saved["token"],
                    verify=lambda _, absent=absent, identity=identity: (
                        absent
                        and process_status(identity) == "absent"
                        and _group_absent(identity)
                    ),
                ):
                    recovered = False
                    continue
                path.unlink()
            except (OSError, ValueError, KeyError, AdmissionError):
                recovered = False
        if not recovered or list(root.glob("*.process.json")):
            continue
        shutil.rmtree(root / "git", ignore_errors=True)
        for pgid in root.glob("*.pgid"):
            pgid.unlink()
        for tree in sorted((root / "wt").glob("*")):
            if _remove_worktree(repo, tree):
                removed.append(str(tree))
        Leases(state).release_run(root.name)
    _git(repo, "worktree", "prune")
    return removed


RUN_NAME = re.compile(r"\d{8}T\d{6}-[0-9a-f]{6}|native-[0-9a-f]{16}")
TEXT_DAYS, RUN_DAYS = 30, 90  # worker text, then the whole finished run


def expire_runs(state: Path) -> list[str]:
    """Drop worker logs and patches 30 days after a run ends, the run after 90.

    Only finished runs (a report exists) are touched; a run with a process
    record left for recovery keeps its folder for `cleanup`.
    """
    removed = []
    current = time.time()
    for root in sorted((state / "runs").glob("*")):
        report = root / "report.json"
        if (
            not RUN_NAME.fullmatch(root.name)
            or root.is_symlink()
            or not report.is_file()
        ):
            continue
        age = (current - report.stat().st_mtime) / 86400
        if age > RUN_DAYS and not list(root.glob("*.process.json")):
            shutil.rmtree(root, ignore_errors=True)
            if root.name.startswith("native-"):
                # A native run's claim records go with its report.
                shutil.rmtree(state / "native" / root.name[7:], ignore_errors=True)
            removed.append(root.name)
        elif age > TEXT_DAYS:
            for path in [*root.glob("*.log"), *root.glob("*.patch")]:
                path.unlink(missing_ok=True)
    # Claim records of a native run that never integrated expire by age.
    for records in sorted((state / "native").glob("*")):
        age = (current - records.stat().st_mtime) / 86400
        if records.is_dir() and not records.is_symlink() and age > RUN_DAYS:
            shutil.rmtree(records, ignore_errors=True)
            removed.append("native-records-" + records.name)
    return removed


def main(argv: list[str] | None = None) -> int:
    values = sys.argv[1:] if argv is None else argv
    if len(values) == 4 and values[0] == "--bootstrap":
        return _bootstrap(values[1], int(values[2]), int(values[3]))
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--repo", type=Path, default=ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run").add_argument("plan", type=Path)
    commands.add_parser("cancel")
    commands.add_parser("cleanup")
    for name in ("claim", "settle", "release"):
        sub = commands.add_parser(name)
        sub.add_argument("plan", type=Path)
        sub.add_argument("unit")
        if name == "settle":
            sub.add_argument("--child", required=True)
            sub.add_argument("--outcome", choices=OUTCOMES, default="completed")
    commands.add_parser("integrate").add_argument("plan", type=Path)
    args = parser.parse_args(argv)
    native = args.command in ("claim", "settle", "release", "integrate")
    admitted = None
    if args.state_dir or native:
        state = args.state_dir or native_state_default()
    else:
        try:
            root = capture.capture_dir()
            generation = memory_layout.admission(root)  # this run's admission
            memory_layout.admit(root, "dispatch", "write", generation=generation)
            state = memory_layout.path(root, "dispatch")
            admitted = None if generation is None else (root, generation)
        except OSError as error:
            print(f"RUN_REFUSED: {error}", file=sys.stderr)
            return 2
    if args.command in ("claim", "settle", "release", "integrate"):
        try:
            plan = json.loads(args.plan.read_text())
            if args.command == "claim":
                out = claim(args.repo, state, plan, args.unit)
            elif args.command == "settle":
                out = settle(
                    args.repo, state, plan, args.unit, args.child, args.outcome
                )
            elif args.command == "release":
                out = release(args.repo, state, plan, args.unit)
            else:
                out = integrate_native(args.repo, state, plan)
        except (PlanError, OSError, ValueError, subprocess.SubprocessError) as error:
            print(f"NATIVE_REFUSED: {error}", file=sys.stderr)
            return 2
        print(json.dumps(out, indent=2))
        return 0 if out.get("status") in ("running", None, "succeeded",
                                          "cancelled") else 1  # fmt: skip
    if args.command == "cancel":
        cancel(state)
        return 0
    if args.command == "cleanup":
        try:
            print(json.dumps(cleanup(args.repo, state), indent=2))
        except (AdmissionError, LabError, OSError, subprocess.SubprocessError) as error:
            print(f"CLEANUP_REFUSED: {error}", file=sys.stderr)
            return 2
        return 0
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: cancel(state))
    try:
        plan = json.loads(args.plan.read_text())
        report = run(args.repo, state, plan, store_admission=admitted)
    except (PlanError, AdmissionError) as error:
        print(f"PLAN_REFUSED: {error}", file=sys.stderr)
        return 2
    except (LabError, OSError, subprocess.SubprocessError) as error:
        print(f"RUN_REFUSED: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "succeeded" else 1


if __name__ == "__main__":
    raise SystemExit(main())
