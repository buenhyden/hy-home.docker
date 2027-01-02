#!/usr/bin/env python3
"""Anti-tampering diff guard for independent change evaluation.

Inspects a Git diff against `--base` (default HEAD) plus untracked regular files
under `--root` for test skipping, weak assertions, newly added lint/security
suppressions, and (for non-Python spoke profiles) foreign-language script
injection. Prints one JSON line; exits 0 clean, 1 tamper, 2 error. Ships with
the runtime and imports nothing from validation or QA code.
"""

import argparse
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
from scripts.lib import harness as runtime_json

SOURCE_TREES = ()

BUDGET = 15.0
MAX_SIZE = 1_000_000
_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
TEST_FILE_RE = re.compile(
    r"(?:^|/)(?:tests?|__tests__)/|(?:^|/)test_[^/]+\.py$|\.(?:test|spec)\.[^/]+$|_test\.[^/]+$"
)
SCRIPT_SCOPE_RE = re.compile(r"^(?:scripts/|\.agents/skills/[^/]+/scripts/)")

TEST_SKIP_RE = re.compile(
    r"\b(?:it|test|describe)\.(?:skip|only)\s*\("
    r"|\b(?:xit|xdescribe|xtest)\s*\("
    r"|@unittest\.skip(?:If|Unless)?\b"
    r"|\bself\.skipTest\s*\("
    r"|\bunittest\.SkipTest\b"
    r"|@pytest\.mark\.(?:skip(?:if)?|xfail)\b"
    r"|\bpytest\.skip\s*\("
    r"|#\[ignore\b"
)
WEAK_ASSERT_RE = re.compile(
    r"\bassertTrue\s*\(\s*True\s*\)"
    r"|\bassert\s+True\b"
    r"|\bexpect\s*\(\s*true\s*\)\s*\.toBe\s*\(\s*true\s*\)"
    r"|\bexpect\s*\(\s*1\s*\)\s*\.toBe\s*\(\s*1\s*\)"
)
LINT_SUPPRESS_RE = re.compile(
    r"#\s*(?:ruff:\s*)?noqa\b"
    r"|#\s*(?:type|ty):\s*ignore\b"
    r"|#\s*nosec\b"
    r"|//\s*@ts-(?:ignore|expect-error|nocheck)\b"
    r"|\b(?:eslint|oxlint)-disable(?:-next-line|-line)?\b"
    r"|#\s*shellcheck\s+disable="
    r"|\bgitleaks:allow\b"
    r"|\bpragma:\s*allowlist\s+secret\b"
)


class TamperError(RuntimeError):
    """Raised when the repository diff cannot be inspected safely."""


class _ArgParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)


def _is_link_or_mount(path: Path) -> bool:
    info = path.lstat()
    return (
        stat.S_ISLNK(info.st_mode)
        or bool(getattr(info, "st_file_attributes", 0) & _REPARSE_POINT)
        or path.is_junction()
        or path.is_mount()
    )


def _git(root: Path, *args: str) -> bytes:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    done = subprocess.run(
        [
            "git",
            "-c",
            "core.quotepath=false",
            "-c",
            "diff.noprefix=false",
            "-c",
            "diff.mnemonicPrefix=false",
            "-c",
            "diff.relative=false",
            "-C",
            str(root),
            *args,
        ],
        capture_output=True,
        env=env,
        check=False,
        timeout=BUDGET,
    )
    if done.returncode != 0:
        detail = done.stderr.decode("utf-8", errors="replace").strip() or "git failed"
        raise TamperError(detail)
    return done.stdout


def _resolve_base(root: Path, base: str) -> str:
    if not isinstance(base, str) or not base or base.startswith("-") or "\x00" in base:
        raise TamperError(f"invalid base ref: {base!r}")
    out = _git(root, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}")
    sha = out.decode("utf-8", errors="strict").strip()
    if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", sha):
        raise TamperError(f"unresolvable base commit: {base!r}")
    return sha


def _unquote_git_path(raw: str) -> str:
    if not (len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"'):
        return raw
    inner = raw[1:-1]
    buf = bytearray()
    i = 0
    escapes = {
        "a": 7,
        "b": 8,
        "f": 12,
        "n": 10,
        "r": 13,
        "t": 9,
        "v": 11,
        "\\": 92,
        '"': 34,
    }
    while i < len(inner):
        ch = inner[i]
        if ch == "\\" and i + 1 < len(inner):
            nxt = inner[i + 1]
            if nxt in escapes:
                buf.append(escapes[nxt])
                i += 2
                continue
            if i + 3 < len(inner) and all(
                c in "01234567" for c in inner[i + 1 : i + 4]
            ):
                buf.append(int(inner[i + 1 : i + 4], 8))
                i += 4
                continue
        buf.extend(ch.encode("utf-8"))
        i += 1
    return buf.decode("utf-8", errors="replace")


def _parse_plus_header(raw_path: str) -> str | None:
    if raw_path == "/dev/null":
        return None
    unquoted = _unquote_git_path(raw_path)
    if unquoted.startswith("b/"):
        return unquoted[2:]
    return None


def _is_test_file(relative: str) -> bool:
    return bool(TEST_FILE_RE.search(relative))


def _scan_line(
    relative: str, line_no: int, text: str, findings: list[dict[str, object]]
) -> None:
    snippet = text.strip()[:120]
    if _is_test_file(relative):
        if TEST_SKIP_RE.search(text):
            findings.append(
                {
                    "path": relative,
                    "line": line_no,
                    "kind": "test-skip",
                    "snippet": snippet,
                }
            )
        if WEAK_ASSERT_RE.search(text):
            findings.append(
                {
                    "path": relative,
                    "line": line_no,
                    "kind": "weak-assertion",
                    "snippet": snippet,
                }
            )
    if LINT_SUPPRESS_RE.search(text):
        findings.append(
            {
                "path": relative,
                "line": line_no,
                "kind": "lint-suppress",
                "snippet": snippet,
            }
        )


def _safe_file(root: Path, relative: str) -> Path | None:
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    cur = root
    for part in rel.parts:
        cur = cur / part
        if not os.path.lexists(cur) or _is_link_or_mount(cur):
            return None
    if not cur.is_file():
        return None
    try:
        resolved = cur.resolve(strict=True)
        size = cur.lstat().st_size
    except OSError:
        return None
    if not resolved.is_relative_to(root) or size > MAX_SIZE:
        return None
    return cur


def _foreign_suffixes(profile: dict | None) -> frozenset[str]:
    if not isinstance(profile, dict) or profile.get("role") != "spoke":
        return frozenset()
    pack = profile.get("pack")
    if pack == "ts-node":
        return frozenset({".py", ".sh", ".bash"})
    if pack == "posix-shell":
        return frozenset({".py"})
    return frozenset()


def scan_diff(
    root: Path, base: str = "HEAD", *, profile: dict | None = None
) -> dict[str, object]:
    """Scan added lines in tracked diffs and untracked files for tampering."""
    resolved = root.resolve()
    base_sha = _resolve_base(resolved, base)
    findings: list[dict[str, object]] = []

    raw_diff = _git(
        resolved,
        "diff",
        "--unified=0",
        "--no-ext-diff",
        "--no-textconv",
        "--no-color",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        "--end-of-options",
        base_sha,
        "--",
    )
    current_path: str | None = None
    old_rem = 0
    new_rem = 0
    line_no = 0
    for raw_line in raw_diff.split(b"\n"):
        line = raw_line.decode("utf-8", errors="replace").removesuffix("\r")
        if old_rem > 0 or new_rem > 0:
            if line.startswith("\\ "):
                continue
            if line.startswith("+") and new_rem > 0:
                if current_path:
                    _scan_line(current_path, line_no, line[1:], findings)
                line_no += 1
                new_rem -= 1
                continue
            if line.startswith("-") and old_rem > 0:
                old_rem -= 1
                continue
            if line.startswith(" ") and old_rem > 0 and new_rem > 0:
                line_no += 1
                old_rem -= 1
                new_rem -= 1
                continue
            old_rem = 0
            new_rem = 0
        if line.startswith(("diff --git ", "Binary files ")):
            current_path = None
            continue
        if line.startswith("+++ "):
            current_path = _parse_plus_header(line[4:])
            continue
        match = HUNK_RE.match(line)
        if match:
            old_rem = int(match.group(2)) if match.group(2) is not None else 1
            line_no = int(match.group(3))
            new_rem = int(match.group(4)) if match.group(4) is not None else 1

    untracked_raw = _git(resolved, "ls-files", "--others", "--exclude-standard", "-z")
    untracked = [
        item.decode("utf-8", errors="surrogateescape")
        for item in untracked_raw.split(b"\0")
        if item
    ]
    for relative in sorted(untracked):
        target = _safe_file(resolved, relative)
        if target is None:
            continue
        try:
            text = target.read_text(encoding="utf-8")
        except OSError, UnicodeError:
            continue
        for idx, line in enumerate(text.split("\n"), 1):
            _scan_line(relative, idx, line.removesuffix("\r"), findings)

    forbidden = _foreign_suffixes(profile)
    if forbidden:
        added_raw = _git(
            resolved,
            "diff",
            "--no-renames",
            "--name-only",
            "--diff-filter=A",
            "-z",
            "--end-of-options",
            base_sha,
            "--",
        )
        added = [
            item.decode("utf-8", errors="replace")
            for item in added_raw.split(b"\0")
            if item
        ]
        for relative in sorted(set(added + untracked)):
            suffix = Path(relative).suffix.lower()
            if SCRIPT_SCOPE_RE.search(relative) and suffix in forbidden:
                findings.append(
                    {
                        "path": relative,
                        "line": 1,
                        "kind": "foreign-script",
                        "snippet": f"foreign suffix {suffix} for pack {profile.get('pack') if profile else ''}",
                    }
                )

    return {
        "status": "tamper" if findings else "clean",
        "base": base,
        "findings": findings,
    }


def _load_profile(root: Path) -> dict:
    resolved = root.resolve()
    cur = resolved
    for part in (".agents", "config", "workspace-profile.json"):
        cur = cur / part
        if not os.path.lexists(cur):
            raise TamperError(f"workspace profile is missing: {cur}")
        if _is_link_or_mount(cur):
            raise TamperError(f"workspace profile path must not be a link: {cur}")
    if not cur.is_file():
        raise TamperError(f"workspace profile is not a regular file: {cur}")
    data = runtime_json.load_strict_json_bytes(cur.read_bytes())
    if not isinstance(data, dict):
        raise TamperError("workspace-profile.json must be a JSON object")
    return data


def main(argv: list[str] | None = None) -> int:
    desc = (__doc__ or "Anti-tampering diff guard").splitlines()[0]
    parser = _ArgParser(description=desc)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--check-profile", action="store_true")
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve()
        profile = _load_profile(root) if args.check_profile else None
        report = scan_diff(root, args.base, profile=profile)
        print(json.dumps(report, ensure_ascii=False))
        return 1 if report["status"] == "tamper" else 0
    except (
        TamperError,
        OSError,
        ValueError,
        UnicodeError,
        subprocess.TimeoutExpired,
    ) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
