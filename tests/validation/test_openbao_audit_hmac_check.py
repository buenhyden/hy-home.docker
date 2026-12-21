"""Tampered-HMAC check on a copied audit record (RUN-0105 Native TLS Probes).

Synthetic records only: the HMAC is computed here with a throwaway salt, the
way the file audit device renders `hmac-sha256:<hex>`; no audit log is read.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "infra/03-security/openbao/scripts/audit-hmac-check.sh"


def audit_hash(value: str) -> str:
    digest = hmac.new(b"synthetic-salt", value.encode(), hashlib.sha256).hexdigest()
    return "hmac-sha256:" + digest


class AuditHmacCheckTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.expected = audit_hash("synthetic-accessor")
        self.record = self.root / "record.json"
        self.write({"type": "response", "auth": {"accessor": self.expected}})

    def write(self, record, path=None):
        (path or self.record).write_text(json.dumps(record) + "\n")

    def check(self, stdin, record=None, field=".auth.accessor"):
        return subprocess.run(
            ["sh", str(SCRIPT), str(record or self.record), field],
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_an_untouched_copy_matches(self):
        result = self.check(self.expected + "\n")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "AUDIT_HMAC MATCH\n")

    def test_a_tampered_copy_is_detected_without_printing_values(self):
        last = self.expected[-1]
        tampered = self.expected[:-1] + ("0" if last != "0" else "1")
        self.write({"type": "response", "auth": {"accessor": tampered}})
        result = self.check(self.expected + "\n")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "AUDIT_HMAC MISMATCH\n")
        self.assertNotIn(self.expected.split(":")[1], result.stdout + result.stderr)

    def test_a_wrong_input_does_not_match(self):
        result = self.check(audit_hash("other-accessor"))
        self.assertEqual(result.stdout, "AUDIT_HMAC MISMATCH\n")

    def test_refusals(self):
        cases = (
            ("expected", "plain-value", None, ".auth.accessor"),
            ("field", self.expected, None, "auth.accessor"),
            ("field", self.expected, None, ".auth|input"),
            ("field-not-hmac", self.expected, None, ".type"),
        )
        for check, stdin, record, field in cases:
            with self.subTest(check=check, field=field):
                result = self.check(stdin, record, field)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, f"AUDIT_HMAC FAIL check={check}\n")
        two = self.root / "two.json"
        two.write_text(self.record.read_text() * 2)
        self.assertIn("check=one-record", self.check(self.expected, two).stdout)
        link = self.root / "link.json"
        link.symlink_to(self.record)
        self.assertIn("check=record-file", self.check(self.expected, link).stdout)


if __name__ == "__main__":
    unittest.main()
