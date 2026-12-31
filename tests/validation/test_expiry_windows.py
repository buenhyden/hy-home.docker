"""Tests for scripts/validation/check-expiry-windows.py."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/validation/check-expiry-windows.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_expiry_windows", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load_module()


class ExpiryWindowsTests(unittest.TestCase):
    def test_unexpired_exception_passes_and_warns_within_window(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            vuln = tmp_path / "exceptions.json"
            vuln.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "exceptions": [
                            {"id": "EXC-1", "expires_on": "2027-01-15"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            policy = tmp_path / "policy.json"
            policy.write_text(
                (
                    ROOT / "infra/09-platform-ops/renovate/release-age-policy.json"
                ).read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            renovate = tmp_path / "renovate.json5"
            renovate.write_text(
                (ROOT / "renovate.json5").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            report, code = MOD.check_expiry_windows(
                now=datetime(2027, 1, 1, tzinfo=UTC),
                warn_days=30,
                vuln_exceptions_path=vuln,
                policy_path=policy,
                renovate_path=renovate,
            )
            self.assertEqual(0, code)
            self.assertEqual("PASS", report["status"])
            self.assertEqual(1, len(report["warnings"]))

    def test_expired_exception_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            vuln = tmp_path / "exceptions.json"
            vuln.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "exceptions": [
                            {"id": "EXC-OLD", "expires_on": "2026-12-01"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            report, code = MOD.check_expiry_windows(
                now=datetime(2026, 12, 31, tzinfo=UTC),
                vuln_exceptions_path=vuln,
            )
            self.assertEqual(1, code)
            self.assertEqual("FAIL", report["status"])
            self.assertTrue(any("EXC-OLD" in err for err in report["errors"]))


if __name__ == "__main__":
    unittest.main()
