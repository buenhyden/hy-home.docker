"""The Wiki library is backed up on this host only and never blocks other sets."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RESTIC = ROOT / "infra/09-platform-ops/restic"


def orchestrator() -> str:
    return (RESTIC / "bin/hyhome-backup.sh").read_text(encoding="utf-8")


def part(start: str, end: str) -> str:
    found = re.search(rf"^{start}.*?{end}", orchestrator(), re.M | re.S)
    assert found, start
    return found[0]


def bash(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-c", "set -euo pipefail\nstatus=0\n" + code],
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )


class WikiLibraryBackupTests(unittest.TestCase):
    def test_only_the_local_job_mounts_it(self):
        compose = yaml.safe_load((RESTIC / "docker-compose.yml").read_text())
        services = compose["services"]
        mounts = {
            m["target"]: m for m in services["restic"]["volumes"] if isinstance(m, dict)
        }
        self.assertIs(mounts["/src/library"]["read_only"], True)
        for target in ("/src/library", "/repo/library"):
            self.assertIs(mounts[target]["bind"]["create_host_path"], False)
        self.assertNotIn("library", str(services["restic-offsite"]))
        offsite = (RESTIC / "offsite.sh").read_text(encoding="utf-8")
        self.assertNotIn("library", offsite)

    def run_entrypoint(self, action: str, configured: str):
        """Run backup.sh with a restic that records its calls."""
        with tempfile.TemporaryDirectory() as base:
            stub = Path(base) / "restic"
            stub.write_text(
                f"""#!/bin/sh
echo "$RESTIC_REPOSITORY $*" >>"{base}/log"
[ "$1" != cat ] || case " {configured} " in
    *" $RESTIC_REPOSITORY "*) ;; *) exit 1 ;; esac
"""
            )
            stub.chmod(0o755)
            done = subprocess.run(
                ["sh", str(RESTIC / "backup.sh"), action],
                env={**os.environ, "PATH": f"{base}:{os.environ['PATH']}"},
                capture_output=True,
                text=True,
                check=False,
                timeout=20,
            )
            return done, (Path(base) / "log").read_text().splitlines()

    def test_its_step_touches_no_other_repository(self):
        done, calls = self.run_entrypoint("library", "/repo/library")
        self.assertEqual(0, done.returncode, done.stderr)
        self.assertEqual({"/repo/library"}, {call.split()[0] for call in calls})
        self.assertIn("--tag hyhome-library /src/library", " ".join(calls))
        self.assertTrue(calls[-1].endswith(" check"))
        done, calls = self.run_entrypoint("library", "/repo/state /repo/host")
        self.assertEqual(65, done.returncode)
        self.assertNotIn(" backup ", " ".join(calls))

    def test_the_other_sets_do_not_need_it(self):
        done, calls = self.run_entrypoint("check", "/repo/state /repo/host")
        self.assertEqual(0, done.returncode, done.stderr)
        self.assertNotIn("/repo/library", " ".join(calls))

    def test_a_missing_folder_is_reported_until_the_owner_has_looked(self):
        guard = part("# Wiki library: files", r"\|\| status=1$")
        with tempfile.TemporaryDirectory() as base:
            source, repo = Path(base) / "source", Path(base) / "repo"
            code = (
                f'mount_source() {{ case "$1" in /src/*) echo "{source}";; '
                f'*) echo "{repo}";; esac; }}\n'
                'device_of() { echo "${same:-$1}"; }\n'
                + guard
                + '\necho "$status $library_ready"'
            )
            lost = bash(code)
            self.assertEqual("1 false", lost.stdout.strip(), lost.stderr)
            self.assertTrue(source.is_dir() and repo.is_dir())
            self.assertEqual("1 false", bash(code).stdout.strip())
            (source / ".hyhome-folder-was-missing").unlink()
            self.assertEqual("0 true", bash(code).stdout.strip())
            self.assertEqual("1 false", bash("same=1\n" + code).stdout.strip())

    def test_it_runs_last_and_only_when_it_fits(self):
        script = orchestrator()
        step = part("# Wiki library, last", r"^fi$")
        self.assertLess(script.index("restic-offsite copy"), script.index(step))
        self.assertLess(script.index("\ncleanup\n"), script.index(step))
        self.assertEqual(1, script.count("restic library"))
        entry = (RESTIC / "backup.sh").read_text(encoding="utf-8")
        self.assertIn("timeout 3600 restic backup", entry)
        gib = 1024 * 1024
        for source, repo, free, wrong, expected in (
            (1, 1, 80, "", "ran status=0"),
            (60, 0, 80, "", " status=1"),
            (1, 20, 80, "", " status=1"),
            (6, 0, 30, "", " status=1"),
            (6, 6, 26, "", "ran status=0"),
            (1, 1, 80, "job", "ran status=1"),
            (1, 1, 80, "size", " status=1"),
        ):
            with self.subTest(source=source, repo=repo, free=free, wrong=wrong):
                done = bash(
                    "library_ready=true library_repo=/r library_source=/s\n"
                    f'size_kib() {{ [ "{wrong}" != size ] || return 1; '
                    f'[ "$1" = /s ] && echo {source * gib} || echo {repo * gib}; }}\n'
                    f"df() {{ printf 'head\\nd 0 0 {free * gib}\\n'; }}\n"
                    'log="$(mktemp)"\njob() { printf ran >"$log"; '
                    f'[ "{wrong}" != job ]; }}\ncompose=(job)\n'
                    + step
                    + '\necho "$(cat "$log") status=$status"\nrm -f "$log"'
                )
                self.assertEqual(expected, done.stdout.splitlines()[-1], done.stderr)

    def test_the_state_budget_leaves_it_out(self):
        measure = part("state_size_kib\\(\\)", r"^\}$")
        inner = re.search(r"-ec \\\n\s+'(.*)'", measure, re.S)
        assert inner
        with tempfile.TemporaryDirectory() as base:
            for name, size in (("restic", 300), ("restic-library", 900)):
                (Path(base) / name).mkdir()
                (Path(base) / name / "pack").write_bytes(b"x" * size * 1024)
            command = inner[1].replace("/m", base)
            first = subprocess.check_output(["sh", "-ec", command], text=True)
            self.assertTrue(300 <= int(first) < 400, first)
            shutil.rmtree(Path(base) / "restic-library")
            second = subprocess.check_output(["sh", "-ec", command], text=True)
            self.assertTrue(300 <= int(second) < 400, second)


if __name__ == "__main__":
    unittest.main()
