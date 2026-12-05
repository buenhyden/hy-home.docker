"""Release-age gate: 168 h soak and the Q12 single-use security exception."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from scripts.lib.supply_chain.release_age_gate import decide

DIGEST = "sha256:" + "a" * 64
OTHER = "sha256:" + "b" * 64
CANDIDATE = {
    "service": "qdrant",
    "target": "v1.20.3-unprivileged",
    "digest": DIGEST,
    "published_at": "2026-12-01T12:51:01Z",
}
EARLY = datetime(2026, 12, 3, tzinfo=UTC)
LATE = datetime(2026, 12, 8, 12, 51, 1, tzinfo=UTC)


def exception(**changes):
    row = {
        "exception_id": "SEC-EX-1",
        "service": "qdrant",
        "target": "v1.20.3-unprivileged",
        "digest": DIGEST,
        "advisory": "https://github.com/qdrant/qdrant/security/advisories/GHSA-test",
        "approved_by": "@buenhyden",
        "approved_at": "2026-12-02T00:00:00Z",
        "not_before": "2026-12-02T00:00:00Z",
        "expires_at": "2026-12-05T00:00:00Z",
        "consumed": False,
    }
    row.update(changes)
    return row


class ReleaseAgeGateTests(unittest.TestCase):
    def test_soak_not_elapsed_waits(self):
        result = decide(CANDIDATE, EARLY)
        self.assertEqual(result["result"], "WAIT")
        self.assertEqual(result["eligible_after"], "2026-12-08T12:51:01+00:00")

    def test_soak_elapsed_passes_at_exactly_168_hours(self):
        result = decide(CANDIDATE, LATE)
        self.assertEqual((result["result"], result["via"]), ("PASS", "soak"))

    def test_missing_timestamp_never_claims_age(self):
        result = decide({**CANDIDATE, "published_at": None}, LATE)
        self.assertEqual(
            (result["result"], result["reason"]), ("REFUSED", "no_release_timestamp")
        )

    def test_valid_exception_passes_early_and_keeps_other_gates(self):
        result = decide(CANDIDATE, EARLY, exception())
        self.assertEqual((result["result"], result["via"]), ("PASS", "exception"))
        self.assertIn("apply approval", result["still_required"])

    def test_exception_refusals(self):
        cases = [
            ("target_mismatch", exception(digest=OTHER)),
            ("target_mismatch", exception(service="loki")),
            ("target_mismatch", exception(target="v1.20.4-unprivileged")),
            ("unapproved", exception(approved_by="")),
            ("consumed", exception(consumed=True)),
            ("expired", exception(expires_at="2026-12-02T12:00:00Z")),
            ("invalid_window", exception(not_before="2026-12-05T00:00:00Z")),
            ("invalid_exception", exception(advisory="http://example.invalid/x")),
        ]
        for reason, row in cases:
            with self.subTest(reason=reason, row=row):
                result = decide(CANDIDATE, EARLY, row)
                self.assertEqual(
                    (result["result"], result["reason"]), ("REFUSED", reason)
                )

    def test_exception_before_not_before_waits(self):
        row = exception(not_before="2026-12-04T00:00:00Z")
        self.assertEqual(decide(CANDIDATE, EARLY, row)["result"], "WAIT")

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "candidate.json"
            path.write_text(json.dumps(CANDIDATE), encoding="utf-8")
            base = [
                sys.executable,
                "-m",
                "scripts.lib.supply_chain.release_age_gate",
                "--candidate",
                str(path),
            ]
            wait = subprocess.run(
                [*base, "--now", "2026-12-03T00:00:00Z"],
                capture_output=True,
                text=True,
                check=False,
            )
            ok = subprocess.run(
                [*base, "--now", "2026-12-09T00:00:00Z"],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(
            (wait.returncode, json.loads(wait.stdout)["result"]), (1, "WAIT")
        )
        self.assertEqual((ok.returncode, json.loads(ok.stdout)["result"]), (0, "PASS"))


if __name__ == "__main__":
    unittest.main()
