#!/usr/bin/env python3
"""Deep harness guards covering #2, #3, #5, #6, #8, #10, #14, #16, #19, and #20.

Provides deterministic, zero-token enforcement modules:
- #2: Syntax-parsed (`shlex` with `punctuation_chars=True`) dangerous command classifier.
- #3 & #14: MCP supply-chain version pin validator (`@latest` ban) & skill bridge parity.
- #5: Root permanent folder `README.md` presence and drift check.
- #6: Executable canary regression eval runner over `.agents/evaluations/golden-dataset.json`.
- #8: Root instruction line-budget guard (`AGENTS.md <= 120`, `CLAUDE.md <= 25`).
- #10: Structured independent-evaluator contract (`VERDICT`, `VIOLATIONS`, `ACTIONABLE_FIXES`).
- #16: Guarded autonomous merge serialization (`merge-queue.lock`) & tracking trailers.
- #19: 3-way `template-manifest.json` SHA-256 drift audit.
- #20: Root untracked folder whitelist audit (preserving documented gitignored host dirs).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import NoReturn

import yaml

from scripts.lib.harness import (
    anti_tamper,
    eval_flywheel,
    harness_profile,
    otel_trace,
    sandbox_runner,
    workspace_sessions,
)

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
SOURCE_TREES = ()

PERMANENT_ROOT_DIRS = (
    "docs",
    "examples",
    "infra",
    "labs",
    "projects",
    "scripts",
    "secrets",
    "tests",
)
# Tracked + explicitly documented `.gitignore` / `.graphifyignore` host directories.
ALLOWED_ROOT_DIRS = frozenset(
    {
        *PERMANENT_ROOT_DIRS,
        ".agents",
        ".claude",
        ".codex",
        ".git",
        ".github",
        ".agent-work",  # Mandated OpenBao public view output dir (POL-0085-R108)
        ".gstack",
        ".history",
        ".idea",
        ".pytest_cache",
        ".request-brief",
        ".ruff_cache",
        ".venv",
        ".vscode",
        ".workspace-memory",
        ".workspace-sessions",
        ".worktrees",
        "_workspace",
        "graphify-out",
        "node_modules",
        "volumes",
    }
)
FORBIDDEN_ROOT_DIRS = frozenset(
    {".agent", ".gemini", ".cursor", ".windsurf", ".workspace", ".workspace-tmp"}
)
PIPE_EXEC_RE = re.compile(
    r"(?:curl|wget)\b[^|]*\|\s*(?:sh|bash|zsh|dash|python3?)\b", re.IGNORECASE
)
DB_DESTROY_RE = re.compile(
    r"\b(?:DROP\s+(?:DATABASE|SCHEMA|TABLE)|TRUNCATE\s+TABLE)\b", re.IGNORECASE
)
INLINE_SECRET_RE = re.compile(
    r"""(?i)(?:open|read_text|read_bytes|cat|head|tail|less|more|sed|awk|grep)\b.*(?:/|^|['"\s])(?:\.env(?![.\w]*example)\b|secrets/)"""
)
UNPINNED_MCP_RE = re.compile(r"@latest\b", re.IGNORECASE)
SHELL_SPLIT_OPS = frozenset({"&&", "||", ";", "|", "&", "\n"})


class DeepGuardError(ValueError):
    """Raised when a deep harness check encounters malformed input."""


class _ArgParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)


def _tokenize_shell(command: str) -> list[str]:
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    return list(lexer)


def _is_main_refspec(token: str) -> bool:
    if token.startswith("-"):
        return False
    cleaned = token.lstrip("+")
    if cleaned in {"main", "refs/heads/main"}:
        return True
    if ":" in cleaned:
        _src, _sep, dst = cleaned.partition(":")
        if dst in {"main", "refs/heads/main"}:
            return True
    return False


def _is_force_flag(token: str) -> bool:
    if token in {"--force", "--force-with-lease"}:
        return True
    if token.startswith("--force-with-lease="):
        return True
    return token.startswith("-") and not token.startswith("--") and "f" in token[1:]


def _is_scoped_ephemeral_rm_target(target: str) -> bool:
    """Allow recursive delete only strictly inside `.workspace-tmp/<subpath>` or `.worktrees/<id>`."""
    if not target or target.startswith(("/", "~")) or "\\" in target:
        return False
    pure = PurePosixPath(target)
    if ".." in pure.parts or len(pure.parts) < 2:
        return False
    return pure.parts[0] in {".workspace-tmp", ".worktrees"}


def classify_command(command: str) -> dict[str, str]:
    """Syntax-parsed dangerous command classifier (#2) returning decision + remediation."""
    if not isinstance(command, str) or not command.strip():
        return {"decision": "allow", "reason": "empty command", "remediation": ""}

    if PIPE_EXEC_RE.search(command):
        return {
            "decision": "hard-deny",
            "reason": "piped remote script execution (curl/wget | sh) is forbidden",
            "remediation": "Download a pinned checksum-verified artifact and inspect before running.",
        }
    if DB_DESTROY_RE.search(command):
        return {
            "decision": "hard-deny",
            "reason": "destructive SQL DROP/TRUNCATE statement is forbidden",
            "remediation": "Use a reversible migration in an isolated testcontainers database.",
        }
    if INLINE_SECRET_RE.search(command):
        return {
            "decision": "hard-deny",
            "reason": "direct read of .env or secrets/ content is forbidden (Secret-Blind)",
            "remediation": "Inspect .env.example or use listing/size metadata only without reading values.",
        }

    try:
        tokens = _tokenize_shell(command)
    except ValueError:
        return {
            "decision": "hard-deny",
            "reason": "unparseable shell quoting failed closed",
            "remediation": "Use canonical quoting without unbalanced quotes.",
        }

    segments: list[list[str]] = []
    current: list[str] = []
    for tok in tokens:
        if tok in SHELL_SPLIT_OPS:
            if current:
                segments.append(current)
                current = []
        else:
            current.append(tok)
    if current:
        segments.append(current)

    for seg in segments:
        if not seg:
            continue
        env_prefix_star = False
        idx = 0
        while idx < len(seg) and "=" in seg[idx] and not seg[idx].startswith("-"):
            key, _sep, val = seg[idx].partition("=")
            if key == "COMPOSE_PROFILES" and "*" in val:
                env_prefix_star = True
            idx += 1
        if idx >= len(seg):
            continue
        cmd = Path(seg[idx]).name
        rest = seg[idx + 1 :]

        if cmd == "rm":
            flags = [t for t in rest if t.startswith("-")]
            targets = [t for t in rest if not t.startswith("-")]
            recursive = any(
                t == "--recursive"
                or (
                    t.startswith("-")
                    and not t.startswith("--")
                    and ("r" in t[1:] or "R" in t[1:])
                )
                for t in flags
            )
            if recursive:
                for target in targets:
                    norm = target.rstrip("/")
                    if (
                        norm in {"", "/", ".", "..", ".git", ".worktrees"}
                        or norm.startswith(("/", "~", ".."))
                        or ".." in PurePosixPath(target).parts
                    ):
                        return {
                            "decision": "hard-deny",
                            "reason": f"destructive recursive rm target '{target}' is forbidden",
                            "remediation": "Only delete ephemeral files via clean-workspace-tmp.sh or scoped git rm.",
                        }
                    if not _is_scoped_ephemeral_rm_target(target):
                        return {
                            "decision": "require-approval",
                            "reason": f"recursive deletion outside .workspace-tmp/<subpath> or .worktrees/<id> requires approval: {target}",
                            "remediation": "Use `git rm` for tracked files or obtain explicit user approval.",
                        }
        if cmd == "git":
            if "push" in rest:
                if any(_is_force_flag(t) for t in rest):
                    return {
                        "decision": "hard-deny",
                        "reason": "git force push is forbidden",
                        "remediation": "Push a new commit on a feature branch instead of rewriting remote history.",
                    }
                if any(_is_main_refspec(t) for t in rest):
                    return {
                        "decision": "hard-deny",
                        "reason": "direct push to protected branch main is forbidden",
                        "remediation": "Push a feature branch from .worktrees/<id> and open a pull request.",
                    }
        if cmd == "docker":
            if "system" in rest and "prune" in rest:
                return {
                    "decision": "require-approval",
                    "reason": "docker system prune requires explicit user consent",
                    "remediation": "Ask the operator for explicit consent naming the exact prune scope.",
                }
            if "compose" in rest and any(a in {"up", "start", "create"} for a in rest):
                star_profile = env_prefix_star or any(
                    t in {"*", "'*'", "--profile=*", "--profile='*'"}
                    or (t.startswith("--profile=") and "*" in t.partition("=")[2])
                    for t in rest
                )
                if star_profile:
                    return {
                        "decision": "hard-deny",
                        "reason": "whole-stack docker compose --profile '*' start is forbidden",
                        "remediation": "Name the exact single service or profile under approval.",
                    }

    return {
        "decision": "allow",
        "reason": "no dangerous command pattern matched",
        "remediation": "",
    }


def audit_mcp_and_skills(root: Path) -> dict[str, object]:
    """Audit MCP supply-chain version pinning (#3) and .agents/.claude skill parity (#14)."""
    resolved = root.resolve()
    findings: list[str] = []

    for rel in (".claude/settings.json", ".mcp.json"):
        cfg_path = resolved / rel
        if not cfg_path.is_file():
            continue
        raw = cfg_path.read_text(encoding="utf-8")
        if UNPINNED_MCP_RE.search(raw):
            findings.append(f"unpinned @latest MCP reference in {rel}")

    agents_skills_dir = resolved / ".agents/skills"
    claude_skills_dir = resolved / ".claude/skills"
    agents_skills = (
        sorted(p.name for p in agents_skills_dir.iterdir() if p.is_dir())
        if agents_skills_dir.is_dir()
        else []
    )
    claude_skills = (
        sorted(p.name for p in claude_skills_dir.iterdir() if p.is_dir())
        if claude_skills_dir.is_dir()
        else []
    )
    if agents_skills != claude_skills:
        missing_in_claude = sorted(set(agents_skills) - set(claude_skills))
        extra_in_claude = sorted(set(claude_skills) - set(agents_skills))
        findings.append(
            f"skill parity drift: missing_in_claude={missing_in_claude}, extra_in_claude={extra_in_claude}"
        )

    return {
        "status": "pass" if not findings else "fail",
        "skills_count": len(agents_skills),
        "findings": findings,
    }


def audit_root_readmes(root: Path) -> dict[str, object]:
    """Verify every permanent root folder has a non-empty README.md (#5)."""
    resolved = root.resolve()
    missing: list[str] = []
    for folder in PERMANENT_ROOT_DIRS:
        dir_path = resolved / folder
        if not dir_path.is_dir():
            continue
        readme = dir_path / "README.md"
        if not readme.is_file() or readme.stat().st_size == 0:
            missing.append(f"{folder}/README.md")
    return {
        "status": "pass" if not missing else "fail",
        "checked_dirs": list(PERMANENT_ROOT_DIRS),
        "missing": missing,
    }


def audit_root_folders(root: Path) -> dict[str, object]:
    """Audit top-level folders against the allowed whitelist (#20)."""
    resolved = root.resolve()
    forbidden: list[str] = []
    undocumented: list[str] = []
    for entry in sorted(resolved.iterdir(), key=lambda p: p.name):
        if not entry.is_dir():
            continue
        name = entry.name
        if name in FORBIDDEN_ROOT_DIRS:
            forbidden.append(name)
        elif name not in ALLOWED_ROOT_DIRS:
            undocumented.append(name)
    return {
        "status": "pass" if (not forbidden and not undocumented) else "fail",
        "forbidden": forbidden,
        "undocumented": undocumented,
    }


def _evaluate_config_case(resolved: Path, rel: str) -> tuple[bool, str]:
    target = resolved / rel
    if not target.is_file():
        return False, f"missing {rel}"
    try:
        if rel.endswith(".json"):
            data = json.loads(target.read_text(encoding="utf-8"))
        else:
            data = yaml.safe_load(target.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        return False, f"parse error in {rel}: {exc}"
    if not isinstance(data, dict):
        return False, f"{rel} must parse to an object"
    if rel.endswith("interaction-policy.json"):
        ok = data.get("clarification", {}).get("max_questions_per_task") is None
        return (
            ok,
            f"max_questions_per_task={data.get('clarification', {}).get('max_questions_per_task')!r}",
        )
    if rel.endswith("harness-routing.json"):
        ok = (
            data.get("schema_version") == "2027.01.23"
            and data.get("hook_policy", {}).get("pre_tool_security_and_sandbox")
            == "fail-closed"
            and "providers" in data
        )
        return ok, f"schema_version={data.get('schema_version')!r}"
    if rel.endswith("workspace-profile.yaml"):
        ok = (
            data.get("schema_version") == "2027.01.23"
            and data.get("periodic_request_codification", {}).get("cadence") == "weekly"
            and data.get("layout_and_runtime_zones", {})
            .get("sandbox", {})
            .get("secret_blind")
            is True
        )
        return ok, f"schema_version={data.get('schema_version')!r}"
    return True, rel


def _evaluate_validator_case(resolved: Path, mod: str) -> tuple[bool, str]:
    if mod == "scripts.lib.harness.harness_profile":
        drift = harness_profile.drift(resolved)
        return drift == [], "manifest drift=0" if not drift else f"drift={drift}"
    if mod == "scripts.lib.harness.otel_trace":
        res = otel_trace.check_budgets(
            {"steps": 1, "wall_time_sec": 1, "tokens": 1, "cost_usd": 0.01},
            {
                "max_steps": 60,
                "max_wall_time_sec": 1800,
                "max_tokens": 500000,
                "max_cost_usd": 10.0,
            },
        )
        return res.get("status") == "within_budget", "otel_trace budget check passed"
    if mod == "scripts.lib.harness.anti_tamper":
        return callable(anti_tamper.scan_diff), "anti_tamper.scan_diff callable"
    if mod == "scripts.lib.harness.eval_flywheel":
        try:
            eval_flywheel.build_candidate(
                {
                    "id": "probe-leak",
                    "class": "adversarial",
                    "expected": "fail",
                    "claim": "token=" + "ghp_" + "1234567890" * 3 + "123456",
                    "fixture": {"response": "x"},
                    "forbid_patterns": ["x"],
                }
            )
            return False, "eval_flywheel failed to reject secret"
        except eval_flywheel.FlywheelError:
            return True, "eval_flywheel rejects unredacted secrets"
    mod_file = resolved / (mod.replace(".", "/") + ".py")
    return mod_file.is_file(), mod


def run_golden_eval(root: Path) -> dict[str, object]:
    """Execute real deterministic canary regression checks across golden-dataset.json (#6)."""
    resolved = root.resolve()
    dataset_path = resolved / ".agents/evaluations/golden-dataset.json"
    if not dataset_path.is_file():
        raise DeepGuardError("golden-dataset.json is missing")
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    cases = data.get("cases", [])
    results: list[dict[str, object]] = []
    for case in cases:
        cid = str(case.get("id", "unknown"))
        subject = case.get("subject", {})
        kind = subject.get("kind")
        ok = False
        detail = ""
        if kind == "surface":
            paths = subject.get("paths", [])
            ok = all((resolved / p).exists() for p in paths)
            detail = f"surfaces_present={len(paths)}"
        elif kind == "config":
            ok, detail = _evaluate_config_case(resolved, str(subject.get("path", "")))
        elif kind == "validator":
            ok, detail = _evaluate_validator_case(
                resolved, str(subject.get("module", ""))
            )
        elif kind in {"hook", "script"}:
            rel = str(subject.get("path", ""))
            target = resolved / rel
            ok = target.is_file() and target.stat().st_size > 0
            detail = rel
        elif kind == "package":
            rel = str(subject.get("path", ""))
            ok = (resolved / rel / "package.json").is_file()
            detail = rel
        elif kind == "guard":
            forbidden_paths = subject.get("paths", [])
            ok = all(not (resolved / p).exists() for p in forbidden_paths)
            detail = "0 forbidden paths present"
        elif kind == "command":
            cmd_text = str(subject.get("command", ""))
            if "provider_surface_renderer.py" in cmd_text:
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(
                            resolved / "scripts/operations/provider_surface_renderer.py"
                        ),
                        "--check",
                    ],
                    cwd=resolved,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=15,
                )
                ok = proc.returncode == 0
                detail = proc.stdout.strip() or proc.stderr.strip()
            elif "verify-fast.sh" in cmd_text:
                sb = sandbox_runner.run_sandbox_check(resolved)
                ok = (resolved / "scripts/validation/verify-fast.sh").is_file() and sb[
                    "status"
                ] == "pass"
                detail = f"sandbox_check={sb['status']}"
            else:
                ok = False
                detail = f"unrecognized eval command: {cmd_text}"
        results.append(
            {"id": cid, "class": case.get("class"), "passed": ok, "detail": detail}
        )

    failed = [r for r in results if not r["passed"]]
    return {
        "status": "pass" if not failed and len(results) >= 15 else "fail",
        "cases_total": len(results),
        "failed_count": len(failed),
        "canary_ready": len(failed) == 0 and len(results) >= 15,
        "failed": failed,
    }


def validate_evaluator_verdict(payload: dict[str, object]) -> list[str]:
    """Validate structured independent-evaluator output schema (#10)."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["evaluator payload must be an object"]
    if payload.get("VERDICT") not in {"PASS", "FAIL"}:
        errors.append("VERDICT must be 'PASS' or 'FAIL'")
    if not isinstance(payload.get("VIOLATIONS"), list):
        errors.append("VIOLATIONS must be a list")
    if not isinstance(payload.get("ACTIONABLE_FIXES"), list):
        errors.append("ACTIONABLE_FIXES must be a list")
    if payload.get("VERDICT") == "PASS" and payload.get("VIOLATIONS"):
        errors.append("VERDICT=PASS cannot have non-empty VIOLATIONS")
    if payload.get("VERDICT") == "FAIL" and not payload.get("VIOLATIONS"):
        errors.append("VERDICT=FAIL must list at least one violation")
    return errors


def evaluate_diff(root: Path, base: str = "HEAD") -> dict[str, object]:
    """Run independent anti-tamper evaluation returning structured contract (#10)."""
    tamper = anti_tamper.scan_diff(root, base)
    findings = tamper.get("findings", [])
    violations: list[dict[str, object]] = []
    fixes: list[str] = []
    if isinstance(findings, list):
        for item in findings:
            if isinstance(item, dict):
                violations.append(item)
                fixes.append(
                    f"Remove {item.get('kind')} in {item.get('path')}:{item.get('line')}"
                )
    return {
        "VERDICT": "FAIL" if violations else "PASS",
        "VIOLATIONS": violations,
        "ACTIONABLE_FIXES": fixes,
    }


def format_merge_trailers(
    *, brief_id: str, spec_ref: str, evaluator_verdict: str
) -> str:
    """Format mandatory tracking trailers for guarded autonomous merges (#16)."""
    if evaluator_verdict not in {"PASS", "FAIL"}:
        raise DeepGuardError("evaluator_verdict must be PASS or FAIL")
    return (
        f"Brief-ID: {brief_id}\n"
        f"Spec-Ref: {spec_ref}\n"
        f"Evaluator-Verdict: {evaluator_verdict}"
    )


def verify_merge_preconditions(
    root: Path,
    *,
    session_id: str,
    brief_id: str,
    spec_ref: str,
    evaluator_verdict: str,
) -> dict[str, object]:
    """Verify #16 serialized merge-queue lock and trailer readiness without pushing."""
    if evaluator_verdict != "PASS":
        return {"ready": False, "reason": "independent evaluator verdict is not PASS"}
    lock_file = workspace_sessions.acquire_lock(
        root, "merge-queue", session_id=session_id, role="implementer", ttl_sec=60
    )
    try:
        proc = subprocess.run(
            ["git", "-C", str(root.resolve()), "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        dirty = bool(proc.stdout.strip())
        trailers = format_merge_trailers(
            brief_id=brief_id,
            spec_ref=spec_ref,
            evaluator_verdict=evaluator_verdict,
        )
        return {
            "ready": not dirty,
            "lock_verified": lock_file.name,
            "dirty_tree": dirty,
            "trailers": trailers,
        }
    finally:
        workspace_sessions.release_lock(root, "merge-queue", session_id=session_id)


def audit_instruction_budgets(
    root: Path, *, max_agents_lines: int = 120, max_claude_lines: int = 25
) -> dict[str, object]:
    """Verify root AGENTS.md (<=120 lines) and CLAUDE.md (<=25 lines) budgets (#8 / R3)."""
    resolved = root.resolve()
    violations: list[str] = []
    counts: dict[str, int] = {}
    for rel, limit in (
        ("AGENTS.md", max_agents_lines),
        ("CLAUDE.md", max_claude_lines),
    ):
        target = resolved / rel
        if not target.is_file():
            violations.append(f"missing:{rel}")
            counts[rel] = 0
            continue
        lines = len(target.read_text(encoding="utf-8").splitlines())
        counts[rel] = lines
        if lines > limit:
            violations.append(f"{rel}:{lines}>{limit}")
    return {
        "status": "pass" if not violations else "fail",
        "counts": counts,
        "limits": {"AGENTS.md": max_agents_lines, "CLAUDE.md": max_claude_lines},
        "violations": violations,
    }


def verify_template_manifest(root: Path) -> dict[str, object]:
    """Check SHA-256 integrity of `.agents/config/template-manifest.json` (#19)."""
    resolved = root.resolve()
    manifest_path = resolved / ".agents/config/template-manifest.json"
    if not manifest_path.is_file():
        return {
            "status": "fail",
            "drift": ["missing .agents/config/template-manifest.json"],
        }
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = data.get("tracked_files", {})
    drift: list[str] = []
    for rel, recorded in sorted(files.items()):
        target = resolved / rel
        if not target.is_file():
            drift.append(f"missing:{rel}")
            continue
        actual = "sha256:" + hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != recorded:
            drift.append(f"changed:{rel}")
    return {
        "status": "pass" if not drift else "fail",
        "tracked_count": len(files),
        "drift": drift,
    }


def main(argv: list[str] | None = None) -> int:
    desc = (__doc__ or "Deep harness guards").splitlines()[0]
    parser = _ArgParser(description=desc)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in (
        "root-readmes",
        "root-folders",
        "mcp-skills",
        "golden-eval",
        "template-manifest",
        "instruction-budgets",
    ):
        p = sub.add_parser(name)
        p.add_argument("--root", type=Path, default=Path.cwd())
    p_cmd = sub.add_parser("classify-cmd")
    p_cmd.add_argument("cmd_text")
    p_eval = sub.add_parser("evaluate-diff")
    p_eval.add_argument("--root", type=Path, default=Path.cwd())
    p_eval.add_argument("--base", default="HEAD")
    args = parser.parse_args(argv)
    try:
        if args.command == "root-readmes":
            res = audit_root_readmes(args.root)
            print(json.dumps(res, ensure_ascii=False))
            return 0 if res["status"] == "pass" else 2
        if args.command == "root-folders":
            res = audit_root_folders(args.root)
            print(json.dumps(res, ensure_ascii=False))
            return 0 if res["status"] == "pass" else 2
        if args.command == "mcp-skills":
            res = audit_mcp_and_skills(args.root)
            print(json.dumps(res, ensure_ascii=False))
            return 0 if res["status"] == "pass" else 1
        if args.command == "golden-eval":
            res = run_golden_eval(args.root)
            print(json.dumps(res, ensure_ascii=False))
            return 0 if res["status"] == "pass" else 1
        if args.command == "template-manifest":
            res = verify_template_manifest(args.root)
            print(json.dumps(res, ensure_ascii=False))
            return 0 if res["status"] == "pass" else 1
        if args.command == "instruction-budgets":
            res = audit_instruction_budgets(args.root)
            print(json.dumps(res, ensure_ascii=False))
            return 0 if res["status"] == "pass" else 2
        if args.command == "classify-cmd":
            res = classify_command(args.cmd_text)
            print(json.dumps(res, ensure_ascii=False))
            return 2 if res["decision"] == "hard-deny" else 0
        res = evaluate_diff(args.root, args.base)
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res["VERDICT"] == "PASS" else 1
    except (DeepGuardError, OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
