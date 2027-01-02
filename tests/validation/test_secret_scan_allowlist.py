from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/validation/check-secret-scan-allowlist.py"


class SecretScanAllowlistTests(unittest.TestCase):
    def _run(self, root: pathlib.Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_repository_allowlist_passes(self) -> None:
        proc = self._run(ROOT)
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertIn("PASS: allowlist contract is valid", proc.stdout)

    def test_missing_or_invalid_allowlist_fails_closed_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            missing = self._run(repo)
            self.assertEqual(2, missing.returncode)
            self.assertIn("missing", missing.stderr)

            allowlist = repo / ".agents/config/secret-scan-allowlist.json"
            allowlist.parent.mkdir(parents=True)

            # Unsupported schema version
            allowlist.write_text(
                json.dumps({"schema_version": "2.0.0", "entries": []}),
                encoding="utf-8",
            )
            bad_schema = self._run(repo)
            self.assertEqual(2, bad_schema.returncode)
            self.assertIn("unsupported schema_version", bad_schema.stderr)

            # Wildcard path rejected
            allowlist.write_text(
                json.dumps(
                    {
                        "schema_version": "1.0.0",
                        "entries": [
                            {
                                "path": "infra/**",
                                "detector": "gitleaks",
                                "owner": "@buenhyden",
                                "reason": "test",
                                "expires": "2099-01-01",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            wildcard = self._run(repo)
            self.assertEqual(2, wildcard.returncode)
            self.assertIn("concrete safe relative POSIX path", wildcard.stderr)

            # Expired entry rejected
            allowlist.write_text(
                json.dumps(
                    {
                        "schema_version": "1.0.0",
                        "entries": [
                            {
                                "path": "infra/example.yml",
                                "detector": "gitleaks",
                                "owner": "@buenhyden",
                                "reason": "test",
                                "expires": "2020-01-01",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            expired = self._run(repo)
            self.assertEqual(2, expired.returncode)
            self.assertIn("expired", expired.stderr)

            # Valid future entry passes
            allowlist.write_text(
                json.dumps(
                    {
                        "schema_version": "1.0.0",
                        "entries": [
                            {
                                "path": "infra/example.yml",
                                "detector": "gitleaks",
                                "owner": "@buenhyden",
                                "reason": "bounded fixture",
                                "expires": "2099-01-01",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            ok = self._run(repo)
            self.assertEqual(0, ok.returncode, ok.stderr)


if __name__ == "__main__":
    unittest.main()
