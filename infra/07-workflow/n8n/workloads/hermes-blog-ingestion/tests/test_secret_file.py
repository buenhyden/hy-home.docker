"""Operator token files are read only when private to the executing account."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

WORKLOAD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKLOAD))

from publisher import secret_file  # noqa: E402


@unittest.skipIf(os.name == "nt", "POSIX permission bits")
class SecretFileTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "token"

    def write(self, text="synthetic-token\n", mode=0o600):
        self.path.write_text(text, encoding="utf-8")
        self.path.chmod(mode)

    def test_private_file_is_read_and_stripped(self):
        self.write()
        self.assertEqual("synthetic-token", secret_file.read(self.path))

    def test_group_or_other_access_reads_as_missing(self):
        for mode in (0o640, 0o604, 0o620, 0o602, 0o660):
            with self.subTest(mode=oct(mode)):
                self.write(mode=mode)
                self.assertEqual("", secret_file.read(self.path))

    def test_missing_link_directory_and_oversized_read_as_missing(self):
        self.assertEqual("", secret_file.read(self.path))
        target = self.root / "target"
        target.write_text("synthetic-token", encoding="utf-8")
        target.chmod(0o600)
        self.path.symlink_to(target)
        self.assertEqual("", secret_file.read(self.path))
        self.path.unlink()
        self.path.mkdir(mode=0o700)
        self.assertEqual("", secret_file.read(self.path))
        self.path.rmdir()
        self.write("x" * (secret_file.MAX_BYTES + 1))
        self.assertEqual("", secret_file.read(self.path))

    def test_undecodable_or_multiline_reads_as_missing(self):
        self.path.write_bytes(b"\xff\xfe")
        self.path.chmod(0o600)
        self.assertEqual("", secret_file.read(self.path))
        self.write("one\ntwo\n")
        self.assertEqual("", secret_file.read(self.path))


if __name__ == "__main__":
    unittest.main()
