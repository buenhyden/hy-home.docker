"""Offline OpenBao server certificate issuance (RUN-0105 Server Certificate Rotation).

Every case uses a throwaway root generated in a temporary directory; the real
root key and live material are never read.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "infra/03-security/openbao/scripts/issue-server-cert.sh"
OWNER = f"{os.getuid()}:{os.getgid()}"


def openssl(*argv):
    return subprocess.run(
        ["openssl", *argv], capture_output=True, check=True, text=True
    ).stdout


class IssueServerCertTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "root").mkdir()
        self.live = self.root / "live"
        self.live.mkdir()
        self.stage = self.root / "stage"
        self.ca = self.root / "root/ca.pem"
        self.key = self.root / "root/key.pem"
        openssl(
            "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(self.key), "-out", str(self.ca), "-days", "1000",
            "-subj", "/CN=throwaway-root",
            "-addext", "basicConstraints=critical,CA:TRUE",
            "-addext", "keyUsage=critical,keyCertSign",
        )  # fmt: skip
        (self.live / "ca.pem").write_bytes(self.ca.read_bytes())
        openssl(
            "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(self.live / "server-key.pem"),
            "-out", str(self.live / "server.pem"), "-days", "5", "-subj", "/CN=old",
        )  # fmt: skip
        self.before = {p.name: p.read_bytes() for p in self.live.iterdir()}

    def run_script(self, *argv):
        return subprocess.run(
            ["sh", str(SCRIPT), *argv], capture_output=True, text=True, check=False
        )

    def issue(self, stage=None, key=None):
        return self.run_script(
            "issue", "--owner", OWNER, str(self.ca), str(key or self.key),
            str(self.live), str(stage or self.stage),
        )  # fmt: skip

    def assert_live_unchanged(self):
        self.assertEqual(
            {p.name: p.read_bytes() for p in self.live.iterdir()}, self.before
        )

    def test_issue_stages_the_contract_certificate_and_leaves_live_untouched(self):
        result = self.issue()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("TLS_ISSUE PASS mode=staged", result.stdout)
        self.assert_live_unchanged()
        cert = str(self.stage / "server.pem")
        san = openssl("x509", "-in", cert, "-noout", "-ext", "subjectAltName")
        self.assertEqual(
            san.splitlines()[1].replace(" ", ""), "DNS:openbao,IPAddress:127.0.0.1"
        )
        eku = openssl("x509", "-in", cert, "-noout", "-ext", "extendedKeyUsage")
        self.assertEqual(eku.splitlines()[1].strip(), "TLS Web Server Authentication")
        # One year: valid past 360 days, expired by 366 days.
        openssl("x509", "-in", cert, "-noout", "-checkend", str(360 * 86400))
        with self.assertRaises(subprocess.CalledProcessError):
            openssl("x509", "-in", cert, "-noout", "-checkend", str(366 * 86400))
        openssl("verify", "-CAfile", str(self.ca), cert)

    def test_output_has_no_key_material_and_no_serial_file(self):
        result = self.issue()
        self.assertNotIn("BEGIN", result.stdout + result.stderr)
        self.assertEqual(list(self.root.rglob("*.srl")), [])
        self.assertEqual(list(REPO.glob("*.srl")), [])

    def test_rollback_copies_equal_previous_files_and_modes_allow_group_read(self):
        self.assertEqual(self.issue().returncode, 0)
        for name in ("server.pem", "server-key.pem"):
            self.assertEqual(
                (self.stage / "rollback" / name).read_bytes(), self.before[name]
            )
        key_mode = (self.stage / "server-key.pem").stat().st_mode & 0o777
        self.assertEqual(key_mode, 0o640)
        self.assertEqual((self.stage / "server.pem").stat().st_mode & 0o777, 0o644)
        self.assertEqual((self.stage / "server-key.pem").stat().st_gid, os.getgid())

    def test_serials_are_random(self):
        self.assertEqual(self.issue().returncode, 0)
        other = self.root / "stage2"
        self.assertEqual(self.issue(stage=other).returncode, 0)
        serials = {
            openssl("x509", "-in", str(d / "server.pem"), "-noout", "-serial")
            for d in (self.stage, other)
        }
        self.assertEqual(len(serials), 2)

    def test_failures_leave_live_material_untouched(self):
        wrong = self.root / "root/wrong.pem"
        openssl("genpkey", "-algorithm", "EC", "-pkeyopt",
                "ec_paramgen_curve:P-256", "-out", str(wrong))  # fmt: skip
        result = self.issue(key=wrong)
        self.assertIn("FAIL check=root-key-match", result.stdout)
        self.assertFalse(self.stage.exists())
        encrypted = self.root / "root/encrypted.pem"
        openssl("pkey", "-in", str(self.key), "-aes256", "-passout",
                "pass:synthetic", "-out", str(encrypted))  # fmt: skip
        self.assertIn("FAIL check=root-key-encrypted", self.issue(key=encrypted).stdout)
        self.stage.mkdir()
        self.assertIn("FAIL check=staging-exists", self.issue().stdout)
        self.assert_live_unchanged()

    def test_install_staged_replaces_the_pair_only_when_rollback_matches(self):
        self.assertEqual(self.issue().returncode, 0)
        (self.live / "server.pem").write_bytes(b"changed since staging")
        self.assertIn("FAIL check=live-changed", self.install().stdout)
        (self.live / "server.pem").write_bytes(self.before["server.pem"])
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("TLS_ISSUE PASS mode=installed", result.stdout)
        for name in ("server.pem", "server-key.pem"):
            self.assertEqual(
                (self.live / name).read_bytes(), (self.stage / name).read_bytes()
            )
        leftovers = [p.name for p in self.live.iterdir() if p.name.startswith(".")]
        self.assertEqual(leftovers, [])

    def install(self):
        return self.run_script(
            "install-staged", "--owner", OWNER, str(self.live), str(self.stage)
        )

    def test_issue_refuses_a_root_that_is_not_the_live_ca_and_cleans_up(self):
        (self.live / "ca.pem").write_bytes(b"other root")
        self.before = {p.name: p.read_bytes() for p in self.live.iterdir()}
        self.assertIn("FAIL check=root-not-live-ca", self.issue().stdout)
        self.assertFalse(self.stage.exists())
        self.assert_live_unchanged()

    def test_a_failure_after_staging_starts_removes_the_staging_directory(self):
        (self.live / "server-key.pem").chmod(0)
        self.addCleanup((self.live / "server-key.pem").chmod, 0o600)
        if os.access(self.live / "server-key.pem", os.R_OK):
            self.skipTest("current identity bypasses file read permissions")
        self.assertIn("FAIL check=rollback", self.issue().stdout)
        self.assertFalse(self.stage.exists())

    def test_writable_staging_parent_and_material_directory_are_refused(self):
        parent = self.root / "shared"
        parent.mkdir(mode=0o777)
        parent.chmod(0o777)
        self.assertIn(
            "FAIL check=staging-parent", self.issue(stage=parent / "s").stdout
        )
        self.assertEqual(self.issue().returncode, 0)
        self.live.chmod(0o775)
        self.addCleanup(self.live.chmod, 0o755)
        self.assertIn("FAIL check=material-directory", self.install().stdout)
        self.assert_live_unchanged()

    def test_install_refuses_a_changed_ca_or_tampered_staged_set(self):
        self.assertEqual(self.issue().returncode, 0)
        (self.stage / "ca.pem").chmod(0o644)
        original = (self.stage / "ca.pem").read_bytes()
        (self.stage / "ca.pem").write_bytes(original + b"\n")
        self.assertIn("FAIL check=ca-changed", self.install().stdout)
        (self.stage / "ca.pem").write_bytes(original)
        other = self.root / "other-key.pem"
        openssl("genpkey", "-algorithm", "EC", "-pkeyopt",
                "ec_paramgen_curve:P-256", "-out", str(other))  # fmt: skip
        (self.stage / "server-key.pem").write_bytes(other.read_bytes())
        self.assertIn("FAIL check=key-match", self.install().stdout)
        self.assert_live_unchanged()

    def test_install_does_not_write_through_a_planted_name(self):
        self.assertEqual(self.issue().returncode, 0)
        target = self.root / "outside"
        target.write_bytes(b"untouched")
        for name in (".server.pem.new", ".server-key.pem.new"):
            (self.live / name).symlink_to(target)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(target.read_bytes(), b"untouched")
        key = self.live / "server-key.pem"
        self.assertFalse(key.is_symlink())
        self.assertEqual(key.stat().st_mode & 0o777, 0o640)


if __name__ == "__main__":
    unittest.main()
