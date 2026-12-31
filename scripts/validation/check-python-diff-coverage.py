#!/usr/bin/env python3
"""Compute changed-line (diff) statement coverage for Python files under scripts/.

Zero-dependency stdlib implementation using ``trace`` + ``ast`` + ``git diff``:
follows the Google Testing Blog diff-coverage principle (measure newly added or
modified executable lines rather than gating on legacy repository totals).
Advisory by default (``--min-coverage 0``); pass ``--min-coverage <pct>`` to
enforce a floor in focused checks.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
import trace
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def executable_lines(source: str) -> set[int]:
    """Return 1-based line numbers of executable statements in Python source."""
    tree = ast.parse(source)
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            if (
                isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
            ):
                # Module/class/function docstring is not executable code.
                continue
            if (
                isinstance(node, ast.If)
                and isinstance(node.test, ast.Compare)
                and isinstance(node.test.left, ast.Name)
                and node.test.left.id == "__name__"
            ):
                continue
            lineno = getattr(node, "lineno", None)
            if isinstance(lineno, int):
                lines.add(lineno)
    return lines


def parse_diff_added_lines(diff_text: str) -> dict[str, set[int]]:
    """Parse ``git diff -U0`` output into ``{relative_path: {added_line_numbers}}``."""
    changed: dict[str, set[int]] = {}
    current_file: str | None = None
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[len("+++ b/") :]
            continue
        if line.startswith("+++ /dev/null"):
            current_file = None
            continue
        if current_file is None:
            continue
        match = _HUNK_HEADER.match(line)
        if not match:
            continue
        start = int(match.group(1))
        count = int(match.group(2)) if match.group(2) is not None else 1
        if count <= 0:
            continue
        changed.setdefault(current_file, set()).update(range(start, start + count))
    return changed


def infer_test_modules(root: Path, changed_files: list[str]) -> list[str]:
    """Map changed ``scripts/lib/<domain>/*.py`` files to their ``tests/lib/<domain>/test_*.py`` mirrors."""
    modules: set[str] = set()
    for rel in changed_files:
        parts = Path(rel).parts
        if len(parts) >= 4 and parts[:2] == ("scripts", "lib"):
            domain = parts[2]
            mirror = root / "tests" / "lib" / domain
            if mirror.is_dir():
                for test_file in sorted(mirror.rglob("test_*.py")):
                    rel_mod = test_file.relative_to(root).with_suffix("")
                    modules.add(".".join(rel_mod.parts))
        elif len(parts) >= 3 and parts[:2] == ("scripts", "validation"):
            stem = Path(rel).stem.replace("-", "_")
            for candidate in (
                root / "tests" / "validation" / f"test_{stem}.py",
                root
                / "tests"
                / "validation"
                / f"test_{stem.removeprefix('check_')}.py",
            ):
                if candidate.is_file():
                    rel_mod = candidate.relative_to(root).with_suffix("")
                    modules.add(".".join(rel_mod.parts))
    return sorted(modules)


def collect_executed_lines(
    root: Path, test_modules: list[str]
) -> tuple[dict[str, set[int]], bool]:
    """Run unittest modules under ``trace.Trace`` and return executed lines per relative file."""
    if not test_modules:
        return {}, True
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite()
    for module_name in test_modules:
        suite.addTests(loader.loadTestsFromName(module_name))
    tracer = trace.Trace(count=True, trace=False)
    runner = unittest.TextTestRunner(verbosity=0, stream=sys.stderr)
    result = tracer.runfunc(runner.run, suite)
    executed: dict[str, set[int]] = {}
    resolved_root = root.resolve()
    for (filename, lineno), count in tracer.results().counts.items():
        if count <= 0:
            continue
        try:
            rel = Path(filename).resolve().relative_to(resolved_root).as_posix()
        except ValueError:
            continue
        executed.setdefault(rel, set()).add(lineno)
    return executed, result.wasSuccessful()


def evaluate_diff_coverage(
    root: Path,
    added_by_file: dict[str, set[int]],
    executed_by_file: dict[str, set[int]],
    *,
    prefixes: tuple[str, ...] = ("scripts/",),
) -> dict[str, object]:
    """Intersect changed lines with executable lines and executed lines."""
    files_report: list[dict[str, object]] = []
    total_executable = 0
    total_covered = 0
    for rel in sorted(added_by_file):
        if not rel.endswith(".py") or not rel.startswith(prefixes):
            continue
        file_path = root / rel
        if not file_path.is_file():
            continue
        exec_lines = executable_lines(file_path.read_text(encoding="utf-8"))
        changed_exec = sorted(added_by_file[rel] & exec_lines)
        if not changed_exec:
            continue
        hit = sorted(set(changed_exec) & executed_by_file.get(rel, set()))
        missed = sorted(set(changed_exec) - set(hit))
        total_executable += len(changed_exec)
        total_covered += len(hit)
        pct = round((len(hit) / len(changed_exec)) * 100.0, 2)
        files_report.append(
            {
                "path": rel,
                "changed_executable_lines": len(changed_exec),
                "covered_lines": len(hit),
                "missed_lines": missed,
                "coverage_percent": pct,
            }
        )
    overall = (
        100.0
        if total_executable == 0
        else round((total_covered / total_executable) * 100.0, 2)
    )
    return {
        "total_changed_executable_lines": total_executable,
        "total_covered_lines": total_covered,
        "diff_coverage_percent": overall,
        "files": files_report,
    }


def _git_diff(root: Path, base_ref: str) -> str:
    proc = subprocess.run(
        ["git", "diff", "-U0", f"{base_ref}...HEAD", "--", "scripts/"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-ref", default="origin/main")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--tests", nargs="*", default=None)
    parser.add_argument("--min-coverage", type=float, default=0.0)
    args = parser.parse_args(argv)

    root = args.root.resolve()
    added = parse_diff_added_lines(_git_diff(root, args.base_ref))
    py_files = sorted(
        p for p in added if p.endswith(".py") and p.startswith("scripts/")
    )
    modules = (
        args.tests if args.tests is not None else infer_test_modules(root, py_files)
    )
    executed, ok = collect_executed_lines(root, modules)
    report = evaluate_diff_coverage(root, added, executed)
    report["base_ref"] = args.base_ref
    report["test_modules"] = modules
    report["tests_passed"] = ok
    report["min_coverage"] = args.min_coverage
    print(json.dumps(report, indent=2, sort_keys=True))
    if not ok:
        return 1
    if report["diff_coverage_percent"] < args.min_coverage:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
