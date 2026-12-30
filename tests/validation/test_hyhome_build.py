"""hyhome-build starts a build only inside its bounds and while the host is calm."""

import configparser
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HOST = Path(__file__).resolve().parents[2] / "infra/09-platform-ops/host-tuning"


class HyhomeBuildTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.log = self.base / "log"
        self.log.touch()
        self.stub(
            "systemctl",
            'case "$*" in *show*) echo "$MAX";; *) echo "$*" >>"$LOG";; esac',
        )
        self.stub("pgrep", 'exit "$NO_DAEMON"')
        self.stub(
            "systemd-run",
            'echo "run $*" >>"$LOG"\n[ ! -e /proc/self/fd/9 ] || echo "lock leaked" >>"$LOG"\n'
            'while [ "$1" != 3 ]; do shift; done; shift; "$@"',
        )

    def stub(self, name, body):
        path = self.base / "bin" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o755)

    def build(
        self, *command, maximum="6442450944", no_daemon="1", free=12, wait="3.10"
    ):
        (self.base / "pressure").mkdir(exist_ok=True)
        (self.base / "meminfo").write_text(f"MemAvailable: {free * 1048576} kB\n")
        (self.base / "pressure/io").write_text(
            f"some avg10=99.00 avg60={wait} avg300=0.00 total=1\n"
            "full avg10=99.00 avg60=99.00 avg300=0.00 total=1\n"
        )
        return subprocess.run(
            [str(HOST / "hyhome-build"), *command],
            env={
                "PATH": f"{self.base}/bin:{os.environ['PATH']}",
                "HYHOME_BUILD_PROC": str(self.base),
                "XDG_RUNTIME_DIR": str(self.base),
                "LOG": str(self.log),
                "MAX": maximum,
                "NO_DAEMON": no_daemon,
            },
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )

    def test_the_slice_bounds_memory_swap_and_processors(self):
        unit = configparser.ConfigParser()
        unit.optionxform = str
        unit.read(HOST / "hyhome-build.slice")
        bounds = unit["Slice"]
        self.assertEqual("6G", bounds["MemoryMax"])
        self.assertEqual("0", bounds["MemorySwapMax"])
        self.assertIn("CPUQuota", bounds)

    def test_a_calm_host_runs_the_command_in_the_slice_and_cleans_up(self):
        done = self.build("sh", "-c", "echo built; exit 7")
        self.assertEqual((7, "built\n"), (done.returncode, done.stdout), done.stderr)
        run, stop = self.log.read_text().splitlines()
        self.assertIn("--slice=hyhome-build.slice", run)
        # Without it systemd-run changes a command that holds a $.
        self.assertIn("--expand-environment=no", run)
        self.assertRegex(stop, r"^--user stop hyhome-build-\d+\.scope$")

    def test_nothing_starts_without_a_bound_or_on_a_busy_host(self):
        for reason, case in {
            "no memory bound": {"maximum": "infinity"},
            "daemon runs already": {"no_daemon": "0"},
            "8 GiB of memory": {"free": 8},
            "waits for the disk 10%": {"wait": "10.00"},
        }.items():
            with self.subTest(reason):
                done = self.build("true", **case)
                self.assertEqual(75, done.returncode)
                self.assertIn(reason, done.stderr)
        self.assertEqual("", self.log.read_text())

    def test_a_second_build_is_refused(self):
        lock = subprocess.Popen(
            ["flock", str(self.base / "hyhome-build.lock"), "sh", "-c", "echo; read x"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        lock.stdout.readline()
        done = self.build("true")
        lock.communicate(b"\n", timeout=10)
        self.assertEqual(75, done.returncode)
        self.assertIn("another build runs", done.stderr)


if __name__ == "__main__":
    unittest.main()
