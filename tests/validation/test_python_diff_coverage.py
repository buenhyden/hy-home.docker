"""Tests for scripts/validation/check-python-diff-coverage.py."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/validation/check-python-diff-coverage.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_python_diff_coverage", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load_module()


class PythonDiffCoverageTests(unittest.TestCase):
    def test_parse_diff_added_lines_extracts_exact_line_ranges(self) -> None:
        diff = (
            "diff --git a/scripts/lib/demo/calc.py b/scripts/lib/demo/calc.py\n"
            "--- a/scripts/lib/demo/calc.py\n"
            "+++ b/scripts/lib/demo/calc.py\n"
            "@@ -1,0 +3,2 @@\n"
            "+x = 1\n"
            "+y = 2\n"
            "@@ -10 +12 @@\n"
            "+return x + y\n"
            "diff --git a/scripts/lib/demo/removed.py b/scripts/lib/demo/removed.py\n"
            "--- a/scripts/lib/demo/removed.py\n"
            "+++ /dev/null\n"
            "@@ -1,3 +0,0 @@\n"
        )
        parsed = MOD.parse_diff_added_lines(diff)
        self.assertEqual({"scripts/lib/demo/calc.py": {3, 4, 12}}, parsed)

    def test_executable_lines_skips_docstrings_and_main_guard(self) -> None:
        source = (
            '"""Module doc."""\n'
            "def add(a, b):\n"
            '    """Fn doc."""\n'
            "    return a + b\n"
            'if __name__ == "__main__":\n'
            "    add(1, 2)\n"
        )
        lines = MOD.executable_lines(source)
        self.assertIn(2, lines)
        self.assertIn(4, lines)
        self.assertNotIn(1, lines)
        self.assertNotIn(3, lines)
        self.assertNotIn(5, lines)

    def test_evaluate_diff_coverage_computes_exact_percentage_and_misses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "scripts/lib/demo/calc.py"
            target.parent.mkdir(parents=True)
            target.write_text(
                "def f(x):\n    if x > 0:\n        return 1\n    return -1\n",
                encoding="utf-8",
            )
            added = {"scripts/lib/demo/calc.py": {2, 3, 4}}
            executed = {"scripts/lib/demo/calc.py": {2, 3}}
            report = MOD.evaluate_diff_coverage(root, added, executed)
            self.assertEqual(3, report["total_changed_executable_lines"])
            self.assertEqual(2, report["total_covered_lines"])
            self.assertEqual(66.67, report["diff_coverage_percent"])
            self.assertEqual([4], report["files"][0]["missed_lines"])

    def test_infer_test_modules_maps_domain_mirror(self) -> None:
        modules = MOD.infer_test_modules(
            ROOT, ["scripts/lib/supply_chain/release_age_gate.py"]
        )
        self.assertIn("tests.lib.supply_chain.test_release_age_gate", modules)


if __name__ == "__main__":
    unittest.main()
