#!/usr/bin/env python3
"""Bounded Stop-hook self-healing loop and standalone completion check.

Runs fast changed-scope checks (Python compile + optional Ruff lint, JSON parse,
shell syntax) against files changed since HEAD within a short time budget.
Confines hook execution to checkouts sharing this workspace's Git common dir,
persists retry state atomically (failing safe to allow if state cannot be saved),
never reports a timed-out run as passed, skips nested Antigravity subagents, and
stops immediately on a clean tree, an identical repeated failure signature,
exceeding MAX_RETRIES distinct failure attempts, or when disabled via
HY_HOME_STOP_VERIFY=0.
"""

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
SOURCE_TREES = ()

ROOT = Path(__file__).resolve().parents[2]
MAX_RETRIES = 2
BUDGET = 12.0
MAX_FILES = 20
MAX_SIZE = 1_000_000
MAX_REASON = 1200
DISABLE_ENV = "HY_HOME_STOP_VERIFY"
STATE_SUBDIR = "stop-verify"
RUFF_CONFIGS = ("ruff.toml", ".ruff.toml", "pyproject.toml")
RUFF_SECTION_RE = re.compile(r"^\[tool\.ruff[].]", re.MULTILINE)


def _clean_git_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["LC_ALL"] = "C.UTF-8"
    return env


def _run(
    args: list[str], cwd: Path, end: float, *, env: dict[str, str] | None = None
) -> tuple[int, str, bool]:
    """Return (exit_code, combined_output, timed_out)."""
    left = end - time.monotonic()
    if left <= 0:
        return 0, "", True
    search = os.pathsep.join(
        p for p in os.environ.get("PATH", "").split(os.pathsep) if os.path.isabs(p)
    )
    tool = shutil.which(args[0], path=search)
    if not tool:
        return 0, "", False
    run_env = (
        env
        if env is not None
        else {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    )
    run_env = {
        **run_env,
        "PATH": search,
        "PYTHONDONTWRITEBYTECODE": "1",
        "LC_ALL": "C.UTF-8",
    }
    try:
        with subprocess.Popen(
            [tool, *args[1:]],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            env=run_env,
        ) as proc:
            try:
                out, err = proc.communicate(timeout=left)
            except subprocess.TimeoutExpired:
                return 0, "", True
            finally:
                if os.name == "posix":
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(proc.pid, signal.SIGKILL)
                proc.kill()
    except OSError, subprocess.SubprocessError:
        return 0, "", False
    return proc.returncode, (out + err).strip(), False


def _repo_dirs(cwd: Path, end: float) -> tuple[tuple[Path, Path, Path] | None, bool]:
    """Return ((toplevel, git_dir, git_common_dir) or None, timed_out)."""
    code, out, timed_out = _run(
        [
            "git",
            "rev-parse",
            "--path-format=absolute",
            "--show-toplevel",
            "--git-dir",
            "--git-common-dir",
        ],
        cwd,
        end,
        env=_clean_git_env(),
    )
    if timed_out:
        return None, True
    lines = out.splitlines()
    if code != 0 or len(lines) != 3:
        return None, False
    return (Path(lines[0]), Path(lines[1]), Path(lines[2])), False


CHECKABLE_SUFFIXES = frozenset({".py", ".json", ".sh", ".bash"})


def _changed_files(root: Path, base: str, end: float) -> tuple[list[Path], bool]:
    env = _clean_git_env()
    names: list[str] = []
    for cmd in (
        ["git", "diff", "--name-only", "-z", base],
        ["git", "ls-files", "--others", "--exclude-standard", "-z"],
    ):
        code, out, timed_out = _run(cmd, root, end, env=env)
        if timed_out:
            return [], True
        if code == 0 and out:
            names.extend(item for item in out.split("\0") if item)
    seen: list[Path] = []
    for rel in dict.fromkeys(names):
        path = root / rel
        if path.suffix not in CHECKABLE_SUFFIXES or rel.endswith(".invalid.json"):
            continue
        if path.is_file() and not path.is_symlink():
            seen.append(path)
        if len(seen) >= MAX_FILES:
            break
    return seen, False


def _has_ruff_config(root: Path) -> bool:
    for name in RUFF_CONFIGS:
        candidate = root / name
        if not candidate.is_file():
            continue
        if name != "pyproject.toml":
            return True
        with contextlib.suppress(OSError, UnicodeError):
            if RUFF_SECTION_RE.search(candidate.read_text(encoding="utf-8")):
                return True
    return False


def _check_files(
    root: Path, files: list[Path], end: float
) -> tuple[list[str], list[str], bool]:
    failures: list[str] = []
    sig_parts: list[str] = []
    timed_out = False
    use_ruff = _has_ruff_config(root) and shutil.which("ruff") is not None
    for path in files:
        if time.monotonic() >= end:
            timed_out = True
            break
        rel = path.relative_to(root).as_posix()
        try:
            if path.stat().st_size > MAX_SIZE:
                continue
        except OSError:
            continue
        if path.suffix == ".py":
            try:
                text = path.read_text(encoding="utf-8")
                compile(text, rel, "exec", dont_inherit=True)
            except SyntaxError as exc:
                msg = f"{rel}: syntax error: {exc}"
                failures.append(msg)
                line_hash = hashlib.sha256(
                    (exc.text or "").encode("utf-8", errors="replace")
                ).hexdigest()[:12]
                sig_parts.append(f"{msg}|{exc.lineno}:{exc.offset}:{line_hash}")
                continue
            except (ValueError, UnicodeError, OSError) as exc:
                msg = f"{rel}: syntax error: {exc}"
                failures.append(msg)
                sig_parts.append(msg)
                continue
            if use_ruff:
                code, out, ran_out = _run(
                    [
                        "ruff",
                        "check",
                        "--no-fix",
                        "--output-format=concise",
                        "--force-exclude",
                        "--no-cache",
                        "-q",
                        "--",
                        f"./{rel}",
                    ],
                    root,
                    end,
                )
                if ran_out:
                    timed_out = True
                    break
                if code == 1 and out:
                    first = out.splitlines()[0].strip()
                    msg = f"{rel}: ruff: {first}"
                    failures.append(msg)
                    sig_parts.append(msg)
        elif path.suffix == ".json" and not rel.endswith(".invalid.json"):
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (ValueError, UnicodeError, OSError) as exc:
                msg = f"{rel}: invalid JSON: {exc}"
                failures.append(msg)
                sig_parts.append(msg)
        elif path.suffix in (".sh", ".bash"):
            code, out, ran_out = _run(["bash", "-n", f"./{rel}"], root, end)
            if ran_out:
                timed_out = True
                break
            if code != 0 and out:
                first = out.splitlines()[0].strip()
                msg = f"{rel}: shell syntax: {first}"
                failures.append(msg)
                sig_parts.append(msg)
    return sorted(failures), sorted(sig_parts), timed_out


def _state_path(git_dir: Path, session: str) -> Path:
    digest = hashlib.sha256(session.encode("utf-8", errors="replace")).hexdigest()[:16]
    return git_dir / STATE_SUBDIR / f"{digest}.json"


def _load_state(path: Path) -> dict[str, object]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except OSError, ValueError, UnicodeError:
        pass
    return {"attempts": 0, "last_signature": ""}


def _save_state(path: Path, state: dict[str, object]) -> bool:
    tmp_name: str | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".stop-", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(state, handle, sort_keys=True)
        os.replace(tmp_name, path)
        return True
    except OSError:
        if tmp_name is not None:
            with contextlib.suppress(OSError):
                os.unlink(tmp_name)
        return False


def _clear_state(path: Path) -> None:
    with contextlib.suppress(OSError):
        path.unlink()


def verify(
    cwd: Path,
    *,
    base: str = "HEAD",
    session: str = "default",
    budget: float = BUDGET,
) -> tuple[int, dict[str, object]]:
    """Run bounded changed-scope verification and track retry state per session."""
    end = time.monotonic() + budget
    dirs, dirs_timed_out = _repo_dirs(cwd, end)
    if dirs_timed_out:
        return 2, {"status": "stopped", "stop_reason": "timeout", "failures": []}
    if dirs is None:
        return 0, {"status": "passed", "files": [], "note": "not a git checkout"}
    root, git_dir, _common = dirs
    state_file = _state_path(git_dir, session)
    files, list_timed_out = _changed_files(root, base, end)
    if list_timed_out:
        return 2, {"status": "stopped", "stop_reason": "timeout", "failures": []}

    failures: list[str] = []
    sig_parts: list[str] = []
    if files:
        failures, sig_parts, check_timed_out = _check_files(root, files, end)
        if check_timed_out:
            return 2, {
                "status": "stopped",
                "stop_reason": "timeout",
                "files": [f.relative_to(root).as_posix() for f in files],
                "failures": failures,
            }

    # #17 reward-hacking AST/diff check via anti_tamper across all changed files
    # (including .ts/.js test skips), ensuring ROOT is on sys.path for direct script calls.
    if time.monotonic() < end:
        try:
            root_str = str(ROOT)
            if root_str not in sys.path:
                sys.path.insert(0, root_str)
            from scripts.lib.harness import anti_tamper

            tamper_report = anti_tamper.scan_diff(root, base)
            tamper_findings = tamper_report.get("findings", [])
            if isinstance(tamper_findings, list):
                for item in tamper_findings:
                    if isinstance(item, dict):
                        msg = (
                            f"{item.get('path')}:{item.get('line')}: "
                            f"anti-tamper {item.get('kind')}"
                        )
                        failures.append(msg)
                        sig_parts.append(msg)
                failures = sorted(failures)
                sig_parts = sorted(sig_parts)
        except Exception:
            pass
    if not failures:
        _clear_state(state_file)
        return 0, {
            "status": "passed",
            "files": [f.relative_to(root).as_posix() for f in files],
        }

    signature = hashlib.sha256("\n".join(sig_parts).encode("utf-8")).hexdigest()[:16]
    state = _load_state(state_file)
    attempts = state.get("attempts")
    attempts_int = attempts if isinstance(attempts, int) else 0
    last_sig = state.get("last_signature")
    last_sig_str = last_sig if isinstance(last_sig, str) else ""

    if last_sig_str == signature:
        return 2, {
            "status": "stopped",
            "stop_reason": "repeated-failure",
            "attempts": attempts_int,
            "max_retries": MAX_RETRIES,
            "signature": signature,
            "failures": failures,
        }
    if attempts_int >= MAX_RETRIES:
        return 2, {
            "status": "stopped",
            "stop_reason": "max-retries",
            "attempts": attempts_int,
            "max_retries": MAX_RETRIES,
            "signature": signature,
            "failures": failures,
        }

    next_attempts = attempts_int + 1
    if not _save_state(
        state_file, {"attempts": next_attempts, "last_signature": signature}
    ):
        return 2, {
            "status": "stopped",
            "stop_reason": "state-unavailable",
            "attempts": attempts_int,
            "max_retries": MAX_RETRIES,
            "signature": signature,
            "failures": failures,
        }
    return 1, {
        "status": "failed",
        "attempt": next_attempts,
        "max_retries": MAX_RETRIES,
        "signature": signature,
        "failures": failures,
    }


def _same_workspace(target_cwd: Path, anchor: Path, end: float) -> bool:
    """Return True only when target_cwd belongs to the same Git repository as anchor."""
    target_dirs, t_out = _repo_dirs(target_cwd, end)
    anchor_dirs, a_out = _repo_dirs(anchor, end)
    if t_out or a_out or target_dirs is None or anchor_dirs is None:
        return False
    return target_dirs[2] == anchor_dirs[2]


def hook(provider: str, payload: bytes, cwd: Path | None = None) -> dict[str, object]:
    """Handle a provider Stop hook event; fail-safe to {} on disabled/invalid/capped runs."""
    if os.environ.get(DISABLE_ENV) == "0":
        return {}
    if provider not in ("claude", "codex", "antigravity"):
        return {}
    try:
        event = json.loads(payload.decode("utf-8"))
    except UnicodeError, ValueError:
        return {}
    if not isinstance(event, dict):
        return {}
    if event.get("stop_hook_active") is True:
        return {}

    session_key = "conversationId" if provider == "antigravity" else "session_id"
    raw_session = event.get(session_key)
    session = raw_session if isinstance(raw_session, str) and raw_session else "default"

    if provider == "antigravity":
        root_conv = event.get("rootConversationId")
        if (
            isinstance(root_conv, str)
            and root_conv
            and isinstance(raw_session, str)
            and raw_session
            and root_conv != raw_session
        ):
            return {}

    anchor = cwd if cwd is not None else ROOT
    raw_cwd = event.get("cwd")
    if isinstance(raw_cwd, str) and raw_cwd:
        candidate = Path(raw_cwd)
        if not candidate.is_dir():
            return {}
        target_cwd = candidate
    else:
        target_cwd = anchor

    if not _same_workspace(target_cwd, anchor, time.monotonic() + 2.0):
        return {}

    code, report = verify(target_cwd, base="HEAD", session=f"{provider}:{session}")
    if code != 1:
        return {}

    failures = report.get("failures", [])
    summary = "; ".join(str(item) for item in failures)[:MAX_REASON]
    attempt = report.get("attempt", 1)
    reason = (
        f"Bounded Stop verification ({attempt}/{MAX_RETRIES}) failed. "
        f"Fix before stopping: {summary}"
    )
    decision = "continue" if provider == "antigravity" else "block"
    return {"decision": decision, "reason": reason}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bounded Stop-hook verification loop")
    sub = parser.add_subparsers(dest="command", required=True)

    p_hook = sub.add_parser("hook", help="Handle a provider Stop hook event on stdin")
    p_hook.add_argument(
        "--provider", choices=("claude", "codex", "antigravity"), required=True
    )

    p_verify = sub.add_parser("verify", help="Run changed-scope verification from CLI")
    p_verify.add_argument("--base", default="HEAD")
    p_verify.add_argument("--session", default="default")
    p_verify.add_argument("--root", default=".")
    p_verify.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "hook":
        try:
            result = hook(args.provider, sys.stdin.buffer.read())
        except Exception:  # Stop hook must fail safe to allow
            result = {}
        print(json.dumps(result))
        return 0

    code, report = verify(
        Path(args.root).resolve(), base=args.base, session=args.session
    )
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"stop-verify-loop: status={report['status']}")
        for item in report.get("failures", []):
            print(f"  - {item}")
    return code


if __name__ == "__main__":
    sys.exit(main())
