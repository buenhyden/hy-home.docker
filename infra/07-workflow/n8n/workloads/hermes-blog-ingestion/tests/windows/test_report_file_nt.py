import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

if os.name != "nt":
    raise unittest.SkipTest("Windows backend")

from ._bundle import SCRATCH  # builds the deployed package

# isort: split

from research_report import report_file

BODY = ("# Report\n" + "line of text\n" * 100).encode()


def refused(case, path, roots, **kw):
    with case.assertRaises(report_file.Refused) as c:
        report_file.read_report(path, roots, **kw)
    return str(c.exception)


class ReportFile(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.base = Path(tempfile.mkdtemp(prefix="rf-", dir=str(SCRATCH)))
        self.addCleanup(lambda: shutil.rmtree(self.base, ignore_errors=True))
        self.temp = self.base / "temp"
        self.temp.mkdir()
        self.dir = self.temp / "tmp.AbCd123456"
        self.dir.mkdir()
        self.file = self.dir / "report.md"
        self.file.write_bytes(BODY)
        self.roots = {os.path.normpath(str(self.temp))}

    def test_reads_exact_bytes(self):
        self.assertEqual(report_file.read_report(str(self.file), self.roots), BODY)

    def test_accepts_forward_slashes_and_git_bash_drive_paths(self):
        self.assertEqual(
            report_file.read_report(str(self.file).replace("\\", "/"), self.roots), BODY
        )
        drive, rest = os.path.splitdrive(str(self.file))
        msys = "/" + drive[0].lower() + rest.replace("\\", "/")
        self.assertEqual(report_file.read_report(msys, self.roots), BODY)

    def test_path_shape_is_enforced(self):
        good = str(self.file)
        cases = [
            None,
            7,
            "",
            "report.md",
            "\x00" + good,
            good + "\x00",
            "\\\\host\\share\\tmp.AbCd123456\\report.md",
            str(self.dir / ".." / "tmp.AbCd123456" / "report.md"),
            str(self.dir) + "\\\\report.md",
            str(self.temp / "other" / "report.md"),  # not a tmp.XXXX directory
            str(self.temp / "tmp.abc" / "report.md"),  # fewer than six characters
            str(self.temp / "tmp.Ab-cd12345" / "report.md"),  # not letters and digits
            str(self.temp / "TMP.AbCd123456" / "report.md"),  # prefix is lower case
            str(self.temp / "tmp.AbCd123456x.md" / "report.md"),  # dot after the prefix
            str(self.dir / "report.txt"),  # not .md
            str(self.dir / "con.md"),  # device name
            str(self.dir / "nul.md"),
            str(self.dir / "r.md:stream"),  # alternate data stream
            str(
                self.base / "tmp.AbCd123456" / "report.md"
            ),  # not under a configured root
        ]
        for case in cases:
            self.assertEqual(
                refused(self, case, self.roots), "report_path_not_allowed", repr(case)
            )

    def test_run_directory_name_must_be_tmp_dot_six_or_more_ascii_alphanumerics(self):
        # Behaviour, not shape: each directory really exists, is private and holds a
        # report, so only its NAME can be the reason for the refusal.  Loosening
        # report_file._DIR_NAME (e.g. to r"tmp\..*", {1,}, {5,}, \w, re.I or match
        # instead of fullmatch) makes one of these read succeed and fails this test.
        accepted = [
            "tmp.AbCd12",  # exactly six
            "tmp.123456",
            "tmp.abcdefghijklmnopqrstuvwxyz0123456789ABCDEFGHIJ",
        ]
        for name in accepted:
            with self.subTest(accepted=name):
                directory = self.temp / name
                directory.mkdir()
                (directory / "report.md").write_bytes(BODY)
                self.assertEqual(
                    report_file.read_report(str(directory / "report.md"), self.roots),
                    BODY,
                )
        rejected = [
            "tmp.",
            "tmp.a",
            "tmp.AbCd1",  # five
            "tmp.AbCd12-345",
            "tmp.AbCd12.345",
            "tmp.AbCd12_345",
            "tmp.AbCd 12345",
            "tmp.AbCd12345\u00e9",  # non-ASCII letter
            "tmp.\u0661\u0662\u0663\u0664\u0665\u0666",  # Arabic-Indic digits
            "tmp..AbCd123456",
            "TMP.XyZw987654",  # the prefix is lower case, as mktemp makes it
            "xtmp.AbCd123456",
            "tmp_AbCd123456",
            "tmpAbCd123456",
            "AbCd123456",
        ]
        for name in rejected:
            with self.subTest(rejected=name):
                directory = self.temp / name
                directory.mkdir()
                (directory / "report.md").write_bytes(BODY)
                self.assertEqual(
                    refused(self, str(directory / "report.md"), self.roots),
                    "report_path_not_allowed",
                    name,
                )
        # Win32 drops a trailing dot or space when it normalises a name, so these cannot be
        # created as directories; the spelling alone must still be refused.
        for name in ("tmp.AbCd123456.", "tmp.AbCd123456 "):
            with self.subTest(rejected=name):
                self.assertEqual(
                    refused(self, str(self.temp / name / "report.md"), self.roots),
                    "report_path_not_allowed",
                    repr(name),
                )

    def test_missing_file_is_unreadable_not_allowed(self):
        self.file.unlink()
        self.assertEqual(refused(self, str(self.file), self.roots), "report_unreadable")

    def test_refuses_symlink_file(self):
        outside = self.base / "secret.md"
        outside.write_bytes(b"s" * 900)
        self.file.unlink()
        try:
            os.symlink(outside, self.file)
        except OSError:
            self.skipTest("no symlink privilege")
        self.assertEqual(
            refused(self, str(self.file), self.roots), "report_path_not_allowed"
        )

    def test_refuses_hardlinked_file(self):
        os.link(self.file, self.base / "second-name.md")
        self.assertEqual(
            refused(self, str(self.file), self.roots), "report_path_not_allowed"
        )

    def test_refuses_directory_named_like_a_report(self):
        (self.dir / "sub.md").mkdir()
        self.assertEqual(
            refused(self, str(self.dir / "sub.md"), self.roots),
            "report_path_not_allowed",
        )

    def test_refuses_junction_in_place_of_the_run_directory(self):
        real = self.base / "real"
        real.mkdir()
        (real / "report.md").write_bytes(BODY)
        link = self.temp / "tmp.Link1234567"
        r = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(real)],
            capture_output=True,
            check=False,
        )
        if r.returncode:
            self.skipTest("no junction")
        try:
            self.assertEqual(
                refused(self, str(link / "report.md"), self.roots),
                "report_path_not_allowed",
            )
        finally:
            os.rmdir(link)

    def test_configured_temp_root_may_itself_be_a_link(self):
        link = self.base / "templink"
        r = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(self.temp)],
            capture_output=True,
            check=False,
        )
        if r.returncode:
            self.skipTest("no junction")
        try:
            path = str(link / "tmp.AbCd123456" / "report.md")
            self.assertEqual(
                report_file.read_report(path, {os.path.normpath(str(link))}), BODY
            )
        finally:
            os.rmdir(link)

    def test_refuses_run_directory_open_to_other_accounts(self):
        subprocess.run(
            ["icacls", str(self.dir), "/grant", "*S-1-1-0:(OI)(CI)R"],
            capture_output=True,
            check=True,
        )
        self.assertEqual(
            refused(self, str(self.file), self.roots), "report_path_not_allowed"
        )

    def test_size_limit(self):
        self.assertEqual(
            refused(self, str(self.file), self.roots, max_bytes=len(BODY) - 1),
            "report_too_large",
        )
        self.assertEqual(
            report_file.read_report(str(self.file), self.roots, max_bytes=len(BODY)),
            BODY,
        )

    def test_root_comparison_ignores_case(self):
        upper = {os.path.normpath(str(self.temp)).upper()}
        self.assertEqual(report_file.read_report(str(self.file), upper), BODY)


if __name__ == "__main__":
    unittest.main()
