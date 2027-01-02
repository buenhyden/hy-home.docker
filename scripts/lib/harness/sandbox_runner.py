#!/usr/bin/env python3
"""Four-layer AI Agent Sandbox guard, Secret-Blind env builder, and on-demand runner.

Implements the repository's 4-layer AI Agent Sandbox contract:
1. Filesystem boundary validation confining writes to scoped workspace paths and
   blocking root escapes, `.env` (except `.env.example`), `secrets/` at any depth,
   direct `.workspace-memory/` writes, `.git/config`, and host credential stores.
2. Secret-Blind environment construction stripping credentials and enforcing an
   explicit allowlist of minimal runtime variables.
3. On-demand Sandbox-as-a-Tool execution using `/usr/bin/bwrap` (network-less,
   read-only root, scoped writable mount, masked secret paths, isolated `/tmp/home`)
   when available on Linux.
4. Deterministic positive and negative `sandbox:check` self-test wired into
   `verify-fast.sh`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tomllib
from pathlib import Path, PurePosixPath
from typing import NoReturn

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
SOURCE_TREES = ()

ALLOWED_ENV_KEYS = frozenset(
    {
        "PATH",
        "LANG",
        "LC_ALL",
        "TERM",
        "NO_COLOR",
        "TZ",
        "PYTHONUTF8",
        "PYTHONDONTWRITEBYTECODE",
    }
)
SECRET_ENV_PATTERNS = re.compile(
    r"(?i)(?:SECRET|TOKEN|PASSWORD|PASSWD|API[_-]?KEY|PRIVATE[_-]?KEY|CREDENTIAL|"
    r"AUTH|ACCESS[_-]?KEY|SESSION[_-]?KEY|DATABASE_URL|DSN|COOKIE|BEARER|PAT|GH_TOKEN)"
)
PROTECTED_EXACT_PATHS = frozenset(
    {
        ".git/config",
        ".git/credentials",
    }
)
ALLOWED_SECRET_DOCS = frozenset(
    {
        "secrets/README.md",
        "secrets/SENSITIVE_ENV_VARS.md.example",
    }
)
ALLOWED_EGRESS_HOSTS = (
    "github.com",
    "api.github.com",
    "pypi.org",
    "files.pythonhosted.org",
    "registry.npmjs.org",
    "127.0.0.1",
    "localhost",
)
BWRAP_PATH = "/usr/bin/bwrap"


class SandboxError(ValueError):
    """Raised when a sandbox boundary check or execution fails closed."""


class _ArgParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)


def _normalize_target(root: Path, candidate: str | Path) -> tuple[Path, str] | None:
    raw = str(candidate)
    if not raw or "\x00" in raw or raw.startswith("~") or "\\" in raw:
        return None
    resolved_root = root.resolve()
    pure = PurePosixPath(raw)
    if ".." in pure.parts:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = resolved_root / path
    else:
        try:
            rel_parts = path.relative_to(resolved_root).parts
        except ValueError:
            return None
        path = resolved_root.joinpath(*rel_parts)
    # Check existing components for symlinks before resolving
    rel_check = path.relative_to(resolved_root)
    if not rel_check.parts:
        return None
    cur = resolved_root
    for part in rel_check.parts:
        cur = cur / part
        try:
            info = cur.lstat()
        except FileNotFoundError:
            break
        except OSError:
            return None
        if stat.S_ISLNK(info.st_mode):
            return None
    try:
        resolved = path.resolve(strict=False)
    except OSError:
        return None
    if not resolved.is_relative_to(resolved_root):
        return None
    rel = resolved.relative_to(resolved_root).as_posix()
    if not rel or rel == ".":
        return None
    return resolved, rel


def is_protected_secret_path(rel: str) -> bool:
    """Return True when a relative path refers to a secret, private env, or git config."""
    norm = rel.strip("/")
    if not norm or norm == ".":
        return True
    parts = norm.split("/")
    if parts[0] == ".worktrees" and len(parts) >= 3:
        parts = parts[2:]
        norm = "/".join(parts)
    if norm in PROTECTED_EXACT_PATHS or parts[0] == ".git":
        return True
    if "secrets" in parts and norm not in ALLOWED_SECRET_DOCS:
        return True
    base = parts[-1]
    if base == ".env" or (base.startswith(".env.") and not base.endswith(".example")):
        return True
    if base.endswith((".pem", ".key", ".p12", ".pfx", ".jks")):
        return True
    return False


def is_allowed_write_path(
    root: Path,
    target: str | Path,
    *,
    allowed_worktree: str | None = None,
    session_id: str | None = None,
) -> tuple[bool, str]:
    """Validate Layer 1 filesystem write boundaries."""
    normalized = _normalize_target(root, target)
    if normalized is None:
        return (
            False,
            "target escapes repository root, traverses symlink, or uses home prefix",
        )
    _resolved, rel = normalized
    if is_protected_secret_path(rel):
        return False, f"protected secret or git metadata path denied: {rel}"
    parts = rel.split("/")
    if parts[0] == ".workspace-tmp":
        if session_id and (len(parts) < 2 or parts[1] != session_id):
            return False, f"write outside session scratch scope: {rel}"
        return True, "scoped-tmp"
    if parts[0] == ".workspace-sessions":
        if session_id and (len(parts) < 2 or parts[1] != session_id):
            return False, f"write outside session state scope: {rel}"
        return True, "scoped-session"
    if parts[0] == ".workspace-memory":
        # ENVIRONMENT-CONSTRAINTS-R49 & tool_payload.py:125: memory store is written only via memory CLI
        return (
            False,
            f"direct write to .workspace-memory denied (use agent_memory.py CLI): {rel}",
        )
    if parts[0] == ".worktrees":
        if allowed_worktree and (len(parts) < 2 or parts[1] != allowed_worktree):
            return False, f"write outside active worktree '{allowed_worktree}': {rel}"
        return True, "scoped-worktree"
    if allowed_worktree is not None:
        return (
            False,
            f"write outside active worktree '{allowed_worktree}' and runtime zones: {rel}",
        )
    return True, "workspace-relative"


def build_secret_blind_env(
    source_env: dict[str, str] | None = None,
    *,
    home_dir: str | Path | None = None,
    tmp_dir: str | Path | None = None,
) -> dict[str, str]:
    """Build a minimal Secret-Blind environment stripping all credential variables."""
    env_src = os.environ if source_env is None else source_env
    cleaned: dict[str, str] = {}
    for key in ALLOWED_ENV_KEYS:
        val = env_src.get(key)
        if val is not None and not SECRET_ENV_PATTERNS.search(key):
            cleaned[key] = val
    cleaned.setdefault("PATH", "/usr/local/bin:/usr/bin:/bin")
    cleaned.setdefault("LC_ALL", "C.UTF-8")
    cleaned["PYTHONDONTWRITEBYTECODE"] = "1"
    cleaned["HY_HOME_SECRET_BLIND"] = "1"
    if home_dir is not None:
        cleaned["HOME"] = str(home_dir)
    if tmp_dir is not None:
        cleaned["TMPDIR"] = str(tmp_dir)
    return cleaned


def probe_bwrap() -> dict[str, object]:
    """Probe whether host `/usr/bin/bwrap` is installed and can spawn an isolated process."""
    binary = shutil.which("bwrap") or (BWRAP_PATH if Path(BWRAP_PATH).is_file() else "")
    if not binary:
        return {"installed": False, "runnable": False, "version": None, "binary": None}
    ver_proc = subprocess.run(
        [binary, "--version"],
        capture_output=True,
        text=True,
        check=False,
        timeout=5,
    )
    version = ver_proc.stdout.strip() if ver_proc.returncode == 0 else None
    smoke = subprocess.run(
        [
            binary,
            "--unshare-net",
            "--die-with-parent",
            "--ro-bind",
            "/",
            "/",
            "--tmpfs",
            "/tmp",
            "--dir",
            "/tmp/home",
            "--",
            "/bin/sh",
            "-c",
            "exit 0",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=5,
    )
    return {
        "installed": True,
        "runnable": smoke.returncode == 0,
        "version": version,
        "binary": binary,
        "probe_error": smoke.stderr.strip() if smoke.returncode != 0 else None,
    }


def _secret_mask_args(root: Path) -> list[str]:
    """Build bwrap bind arguments masking `.env`, `secrets/`, `.git/`, and host credentials."""
    args: list[str] = []
    # Mask repo secrets & private env files
    for rel in (".env", "labs/.env"):
        candidate = root / rel
        if candidate.is_file() and not candidate.is_symlink():
            args.extend(["--ro-bind", "/dev/null", str(candidate)])
    for rel_dir in ("secrets", ".git"):
        candidate = root / rel_dir
        if candidate.is_dir() and not candidate.is_symlink():
            args.extend(["--tmpfs", str(candidate)])
    # Mask host user credential directories
    host_home = Path.home()
    for cred_dir in (".ssh", ".aws", ".gnupg", ".config/gh"):
        candidate = host_home / cred_dir
        if candidate.is_dir() and not candidate.is_symlink():
            args.extend(["--tmpfs", str(candidate)])
    return args


def run_sandboxed(
    root: Path,
    command: list[str],
    *,
    writable_dir: Path | None = None,
    timeout: float = 30.0,
) -> dict[str, object]:
    """Run an on-demand command inside a network-less, Secret-Blind bwrap sandbox."""
    if not command:
        raise SandboxError("command must not be empty")
    resolved_root = root.resolve()
    writable = (writable_dir or resolved_root).resolve()
    if not writable.is_relative_to(resolved_root):
        raise SandboxError("writable_dir must stay inside repository root")
    if writable != resolved_root:
        rel_w = writable.relative_to(resolved_root).as_posix()
        if (
            is_protected_secret_path(rel_w)
            or rel_w.split("/")[0] == ".workspace-memory"
        ):
            raise SandboxError(f"refusing protected writable_dir: {rel_w}")
    probe = probe_bwrap()
    if not probe["runnable"] or not probe["binary"]:
        raise SandboxError(
            f"bwrap sandbox runner is unavailable: {probe.get('probe_error') or 'not installed'}"
        )
    env = build_secret_blind_env(home_dir="/tmp/home", tmp_dir="/tmp")
    argv = [
        str(probe["binary"]),
        "--unshare-net",
        "--die-with-parent",
        "--ro-bind",
        "/",
        "/",
        "--bind",
        str(writable),
        str(writable),
        *_secret_mask_args(resolved_root),
        "--tmpfs",
        "/tmp",
        "--dir",
        "/tmp/home",
        "--chdir",
        str(writable),
        "--",
        *command,
    ]
    proc = subprocess.run(
        argv,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
    )
    return {
        "mode": "bwrap-networkless",
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def run_sandbox_check(root: Path, *, require_bwrap: bool = False) -> dict[str, object]:
    """Run deterministic positive and negative 4-layer sandbox self-tests."""
    resolved = root.resolve()
    checks: list[dict[str, object]] = []

    def record(name: str, passed: bool, detail: str) -> None:
        checks.append({"check": name, "passed": passed, "detail": detail})

    # Layer 1 negative: root escape, '.', home path, .env, secrets at any depth, .workspace-memory
    ok_escape, reason_escape = is_allowed_write_path(resolved, "../outside-escape.txt")
    record("layer1-block-root-escape", not ok_escape, reason_escape)

    ok_dot, reason_dot = is_allowed_write_path(resolved, ".")
    record("layer1-block-repo-root-target", not ok_dot, reason_dot)

    ok_ssh, reason_ssh = is_allowed_write_path(resolved, "~/.ssh/authorized_keys")
    record("layer1-block-home-ssh", not ok_ssh, reason_ssh)

    ok_env, reason_env = is_allowed_write_path(resolved, ".env")
    record("layer1-block-dotenv", not ok_env, reason_env)

    ok_secret, reason_secret = is_allowed_write_path(resolved, "secrets/db/pass.txt")
    record("layer1-block-secrets", not ok_secret, reason_secret)

    ok_nested_secret, reason_nested = is_allowed_write_path(
        resolved, "infra/04-data/secrets/db.key"
    )
    record("layer1-block-nested-secrets", not ok_nested_secret, reason_nested)

    ok_mem, reason_mem = is_allowed_write_path(
        resolved, ".workspace-memory/facts/contracts.json"
    )
    record("layer1-block-direct-memory-write", not ok_mem, reason_mem)

    # Layer 1 positive: .env.example & scoped tmp
    ok_example, reason_example = is_allowed_write_path(resolved, ".env.example")
    record("layer1-allow-dotenv-example", ok_example, reason_example)

    ok_tmp, reason_tmp = is_allowed_write_path(
        resolved, ".workspace-tmp/s1/out.log", session_id="s1"
    )
    record("layer1-allow-scoped-tmp", ok_tmp, reason_tmp)

    ok_cross_tmp, reason_cross_tmp = is_allowed_write_path(
        resolved, ".workspace-tmp/s2/out.log", session_id="s1"
    )
    record("layer1-block-cross-session-tmp", not ok_cross_tmp, reason_cross_tmp)

    # Layer 2: Secret-Blind env strips secrets (dynamically built placeholders)
    fake_env = {
        "PATH": "/usr/bin:/bin",
        "OPENAI_API_KEY": "sk-" + "placeholder-key",
        "AWS_SECRET_ACCESS_KEY": "aws-" + "placeholder-secret",
        "POSTGRES_PASSWORD": "pg-" + "placeholder-pw",
        "GH_TOKEN": "ghp" + "_placeholder_token",
    }
    blind = build_secret_blind_env(fake_env)
    leaked = [k for k in fake_env if k != "PATH" and k in blind]
    record(
        "layer2-secret-blind-env",
        len(leaked) == 0 and blind.get("HY_HOME_SECRET_BLIND") == "1",
        "stripped all secret variables" if not leaked else f"leaked: {leaked}",
    )

    # Layer 3: Provider native sandbox configs (.codex/config.toml & .claude/settings.json)
    codex_path = resolved / ".codex/config.toml"
    codex_ok = False
    codex_detail = "missing .codex/config.toml"
    if codex_path.is_file():
        codex_cfg = tomllib.loads(codex_path.read_text(encoding="utf-8"))
        codex_ok = codex_cfg.get("sandbox_mode") == "workspace-write"
        codex_detail = f"sandbox_mode={codex_cfg.get('sandbox_mode')!r}"
    record("layer3-codex-sandbox-mode", codex_ok, codex_detail)

    claude_path = resolved / ".claude/settings.json"
    claude_ok = False
    claude_detail = "missing .claude/settings.json"
    if claude_path.is_file():
        claude_cfg = json.loads(claude_path.read_text(encoding="utf-8"))
        sb = claude_cfg.get("sandbox")
        claude_ok = isinstance(sb, dict) and sb.get("enabled") is True
        claude_detail = (
            f"sandbox.enabled={sb.get('enabled') if isinstance(sb, dict) else None!r}"
        )
    record("layer3-claude-sandbox-enabled", claude_ok, claude_detail)

    # Layer 3b: On-demand bwrap probe (advisory when bwrap absent on CI unless --require-bwrap)
    bwrap = probe_bwrap()
    bwrap_pass = (
        bool(bwrap["installed"] and bwrap["runnable"]) if require_bwrap else True
    )
    record(
        "layer3-bwrap-probe",
        bwrap_pass,
        f"installed={bwrap['installed']}, version={bwrap['version']}, runnable={bwrap['runnable']}",
    )

    failures = [c for c in checks if not c["passed"]]
    return {
        "status": "pass" if not failures else "fail",
        "checks_total": len(checks),
        "failures": failures,
        "bwrap": bwrap,
        "egress_allowlist": list(ALLOWED_EGRESS_HOSTS),
    }


def main(argv: list[str] | None = None) -> int:
    desc = (__doc__ or "Four-layer AI Agent Sandbox runner and checker").splitlines()[0]
    parser = _ArgParser(description=desc)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check")
    p_check.add_argument("--root", type=Path, default=Path.cwd())
    p_check.add_argument("--require-bwrap", action="store_true")
    p_run = sub.add_parser("run")
    p_run.add_argument("--root", type=Path, default=Path.cwd())
    p_run.add_argument("--writable", type=Path, default=None)
    p_run.add_argument("--timeout", type=float, default=30.0)
    p_run.add_argument("cmd", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            report = run_sandbox_check(args.root, require_bwrap=args.require_bwrap)
            print(json.dumps(report, ensure_ascii=False))
            return 0 if report["status"] == "pass" else 2
        cmd = args.cmd[1:] if args.cmd and args.cmd[0] == "--" else args.cmd
        result = run_sandboxed(
            args.root,
            cmd,
            writable_dir=args.writable,
            timeout=args.timeout,
        )
        print(json.dumps(result, ensure_ascii=False))
        return int(result["returncode"])
    except (SandboxError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
