"""The Wiki revocation record is backed up after the database it corrects."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RESTIC = ROOT / "infra/09-platform-ops/restic"
TARGET = "/src/host/wiki-revocations"


def guard():
    """The lines of the coordinator that look after the folder."""
    script = (RESTIC / "bin/hyhome-backup.sh").read_text(encoding="utf-8")
    return re.search(
        r"^# Wiki revocation record.*?^fi$", script, re.MULTILINE | re.DOTALL
    ).group(0)


class WikiRevocationBackupTests(unittest.TestCase):
    def test_the_folder_is_a_read_only_source_of_the_host_set(self):
        compose = yaml.safe_load((RESTIC / "docker-compose.yml").read_text())
        mounts = compose["services"]["restic"]["volumes"]
        found = [m for m in mounts if isinstance(m, dict) and m["target"] == TARGET]
        self.assertEqual(1, len(found))
        self.assertIs(found[0]["read_only"], True)
        self.assertIs(found[0]["bind"]["create_host_path"], False)

    def test_the_host_set_runs_after_the_state_set(self):
        # The state set holds the WAL of dev-pg, so an earlier copy of the
        # record could be older than the database that is restored from it.
        script = (RESTIC / "backup.sh").read_text(encoding="utf-8")
        state = script.index('RESTIC_REPOSITORY="$(repo_for state)" restic backup')
        host = script.index('RESTIC_REPOSITORY="$(repo_for host)" restic backup')
        self.assertLess(state, host)
        self.assertRegex(script[host:], r"(?m)host-exclude\.txt\" /src/host$")

    def run_guard(self, folder):
        code = f'set -euo pipefail\nstatus=0\nmount_source() {{ echo "{folder}"; }}\n'
        return subprocess.run(
            ["bash", "-c", code + guard() + '\necho "status=$status"'],
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )

    def test_a_lost_folder_fails_the_run_but_not_the_other_backups(self):
        with tempfile.TemporaryDirectory() as base:
            folder = Path(base) / "wiki-revocations"
            lost = self.run_guard(folder)
            self.assertEqual("status=1", lost.stdout.strip(), lost.stderr)
            self.assertIn("Wiki revocation record is missing", lost.stderr)
            self.assertTrue(folder.is_dir())

            # The next run still reports it: an empty folder is not a record.
            self.assertEqual("status=1", self.run_guard(folder).stdout.strip())

            (folder / "revocations.jsonl").touch()
            kept = self.run_guard(folder)
            self.assertEqual("status=0", kept.stdout.strip())
            self.assertEqual("", kept.stderr)


if __name__ == "__main__":
    unittest.main()
