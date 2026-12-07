import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

if os.name != "nt":
    raise unittest.SkipTest("Windows backend")

from ._bundle import ROOT, SCRATCH  # builds the deployed package

# isort: split

from research_report import acl_policy, source_collection, source_fetch, winfs
from research_report import private_records as pr

PEER = str(Path(__file__).with_name("_peer.py"))


def junction(link, target):
    r = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        capture_output=True,
        check=False,
    )
    if r.returncode:
        raise unittest.SkipTest("cannot create junction")


def symlink(link, target, directory=False):
    try:
        os.symlink(target, link, target_is_directory=directory)
    except OSError:
        raise unittest.SkipTest("cannot create symlink") from None


def peer(*args, timeout=30):
    return subprocess.run(
        [sys.executable, "-B", PEER, *map(str, args)],
        capture_output=True,
        check=False,
        text=True,
        timeout=timeout,
        cwd=str(ROOT),
    )


class Base(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.base = Path(tempfile.mkdtemp(prefix="pr-", dir=str(SCRATCH)))
        self.store_path = self.base / "store"
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for p in sorted(self.base.rglob("*"), key=lambda x: len(str(x)), reverse=True):
            try:
                if p.is_junction():
                    os.rmdir(p)
            except OSError:
                pass
        shutil.rmtree(self.base, ignore_errors=True)

    def open(self, path=None, **kw):
        s = pr.PrivateRecords(path or self.store_path, **kw)
        self.addCleanup(s.close)
        return s

    def raw_names(self):
        return sorted(os.listdir(self.store_path))


class Directory(Base):
    def test_creates_missing_directories_private_and_protected(self):
        deep = self.base / "a" / "b" / "store"
        self.open(deep)
        for d in (self.base / "a", self.base / "a" / "b", deep):
            self.assertEqual(
                acl_policy.private_acl_problems(
                    winfs.sddl_of_path(d),
                    winfs.current_user_sid(),
                    elevated=winfs.is_elevated(),
                    require_protected=True,
                ),
                [],
                str(d),
            )

    def test_reopens_existing(self):
        pr.PrivateRecords(self.store_path).close()
        self.open()

    def test_refuses_leaf_junction(self):
        real = self.base / "real"
        pr.PrivateRecords(real).close()
        junction(self.store_path, real)
        with self.assertRaises(pr.RecordError) as c:
            pr.PrivateRecords(self.store_path)
        self.assertEqual(str(c.exception), "unsafe_directory")

    def test_refuses_leaf_symlink(self):
        real = self.base / "real"
        pr.PrivateRecords(real).close()
        symlink(self.store_path, real, directory=True)
        with self.assertRaises(pr.RecordError) as c:
            pr.PrivateRecords(self.store_path)
        self.assertEqual(str(c.exception), "unsafe_directory")

    def test_refuses_junction_ancestor_unless_trusted(self):
        real = self.base / "real"
        pr.PrivateRecords(real / "store").close()
        link = self.base / "link"
        junction(link, real)
        with self.assertRaises(pr.RecordError) as c:
            pr.PrivateRecords(link / "store")
        self.assertEqual(str(c.exception), "unsafe_directory")
        s = pr.PrivateRecords(
            link / "store", trusted_prefix=link
        )  # operator-configured link
        s.close()

    def test_refuses_unprotected_directory(self):
        os.mkdir(self.store_path)  # inherits its parent's ACL: not protected
        with self.assertRaises(pr.RecordError) as c:
            pr.PrivateRecords(self.store_path)
        self.assertEqual(str(c.exception), "unsafe_directory")

    def test_refuses_directory_open_to_everyone(self):
        pr.PrivateRecords(self.store_path).close()
        subprocess.run(
            ["icacls", str(self.store_path), "/grant", "*S-1-1-0:(OI)(CI)R"],
            capture_output=True,
            check=True,
        )
        with self.assertRaises(pr.RecordError) as c:
            pr.PrivateRecords(self.store_path)
        self.assertEqual(str(c.exception), "unsafe_directory")

    def test_refuses_unc_and_relative_roots(self):
        for bad in ("\\\\host\\share\\x", "C:", "C:\\"):
            with self.assertRaises(pr.RecordError, msg=bad):
                pr.PrivateRecords(bad)

    def test_open_directory_cannot_be_swapped_for_a_junction(self):
        """The Windows analogue of holding a directory fd: the pinned path cannot be renamed."""
        s = self.open()
        moved = self.base / "moved"
        with self.assertRaises(OSError):
            os.rename(self.store_path, moved)
        with self.assertRaises(OSError):
            os.rename(self.base, self.base.parent / (self.base.name + "-x"))
        s.read("anything")  # still usable


class Records(Base):
    def test_create_once_replay_and_conflict(self):
        s = self.open()
        with s.lock("k"):
            self.assertTrue(s.create("report.md", b"one"))
            self.assertFalse(s.create("report.md", b"one"))
            with self.assertRaises(pr.RecordError) as c:
                s.create("report.md", b"two")
            self.assertEqual(str(c.exception), "record_conflict")
            self.assertEqual(s.read("report.md"), b"one")
        self.assertFalse([n for n in self.raw_names() if n.startswith(".tmp-")])

    def test_read_missing_is_none_and_bytes_roundtrip(self):
        s = self.open()
        with s.lock("k"):
            self.assertIsNone(s.read("nope.json"))
            blob = bytes(range(256)) * 100
            s.write("blob.bin", blob)
            self.assertEqual(s.read("blob.bin"), blob)

    def test_write_replaces_and_refuses_unsafe_existing(self):
        s = self.open()
        with s.lock("k"):
            s.write("state.json", b"1")
            s.write("state.json", b"22")
            self.assertEqual(s.read("state.json"), b"22")
            os.link(self.store_path / "state.json", self.store_path / "alias")
            with self.assertRaises(pr.RecordError) as c:
                s.write("state.json", b"333")
            self.assertEqual(str(c.exception), "unsafe_record")
            with self.assertRaises(pr.RecordError):
                s.read("state.json")  # two links: refused, like the POSIX nlink check

    def test_read_refuses_symlink_and_open_acl_records(self):
        s = self.open()
        outside = self.base / "outside.txt"
        outside.write_bytes(b"secret")
        with s.lock("k"):
            symlink(self.store_path / "link.json", outside)
            with self.assertRaises(pr.RecordError) as c:
                s.read("link.json")
            self.assertEqual(str(c.exception), "unsafe_record")
            with self.assertRaises(pr.RecordError):
                s.write("link.json", b"x")  # never replaces an unsafe existing path
            self.assertEqual(outside.read_bytes(), b"secret")
            s.write("open.json", b"x")
            subprocess.run(
                ["icacls", str(self.store_path / "open.json"), "/grant", "*S-1-1-0:R"],
                capture_output=True,
                check=True,
            )
            with self.assertRaises(pr.RecordError) as c:
                s.read("open.json")
            self.assertEqual(str(c.exception), "unsafe_record")

    def test_read_refuses_junction_named_like_a_record(self):
        s = self.open()
        target = self.base / "t"
        target.mkdir()
        junction(self.store_path / "dir.json", target)
        with s.lock("k"):
            with self.assertRaises(pr.RecordError):
                s.read("dir.json")

    def test_record_size_limit(self):
        s = self.open()
        with s.lock("k"):
            with self.assertRaises(pr.RecordError) as c:
                s.create("big", b"x" * (pr.MAX_RECORD + 1))
            self.assertEqual(str(c.exception), "invalid_record")
            s.write("ok", b"x" * 10)
            with self.assertRaises(pr.RecordError) as c:
                s.read("ok", limit=5)
            self.assertEqual(str(c.exception), "record_too_large")

    def test_invalid_names(self):
        s = self.open()
        with s.lock("k"):
            for bad in ("", ".", "..", "a/b", "a\\b", None, "x" * 300):
                with self.assertRaises(pr.RecordError, msg=repr(bad)):
                    s.read(bad)

    def test_outbox_name_with_colon_is_not_an_alternate_stream(self):
        s = self.open()
        logical = "6eabd835f969:6eabd835f969-0123abcd.json"
        with s.lock("k"):
            s.write(logical, b'{"a":1}')
            self.assertEqual(s.read(logical), b'{"a":1}')
            self.assertIn(logical, s.listdir())
        raw = self.raw_names()
        self.assertNotIn(
            "6eabd835f969", raw
        )  # NTFS would have made a file named like the job
        self.assertIn("6eabd835f969%3A6eabd835f969-0123abcd.json", raw)

    def test_names_differing_only_in_case_stay_distinct(self):
        s = self.open()
        with s.lock("k"):
            s.write("Rec.json", b"upper")
            s.write("rec.json", b"lower")
            self.assertEqual(
                (s.read("Rec.json"), s.read("rec.json")), (b"upper", b"lower")
            )

    def test_device_name_records_are_ordinary_files(self):
        s = self.open()
        with s.lock("k"):
            s.write("con.md", b"x")
            self.assertEqual(s.read("con.md"), b"x")
            s.write("NUL", b"y")
            self.assertEqual(s.read("NUL"), b"y")

    def test_listdir_and_unlink_and_remove_temporaries(self):
        s = self.open()
        with s.lock("k"):
            s.write("a.json", b"1")
            (self.store_path / ".tmp-deadbeef").write_bytes(b"half")
            self.assertIn("a.json", s.listdir())
            s.remove_temporaries()
            self.assertNotIn(".tmp-deadbeef", s.listdir())
            s.unlink("a.json")
            s.unlink("a.json")  # already gone: not an error
            self.assertIsNone(s.read("a.json"))

    def test_operations_notice_the_directory_losing_privacy(self):
        s = self.open()
        with s.lock("k"):
            s.write("a", b"1")
            subprocess.run(
                ["icacls", str(self.store_path), "/grant", "*S-1-5-11:(OI)(CI)R"],
                capture_output=True,
                check=True,
            )
            with self.assertRaises(pr.RecordError) as c:
                s.read("a")
            self.assertIn(str(c.exception), ("directory_changed", "unsafe_directory"))


class Locking(Base):
    def test_collection_deadline_preserves_attempt_until_lock_is_available(self):
        store = self.open()
        job, run = "synthetic-job", "synthetic-run"
        name = source_collection._index_name(job, run)
        url = "https://example.org/source"
        body = b"<p>Synthetic source</p>"
        result = source_fetch.FetchResult(
            url,
            200,
            hashlib.sha256(body).hexdigest(),
            "2026-12-07T00:00:01.000Z",
            "text/html",
            body,
        )
        fetcher = mock.Mock(return_value=result)
        args = (self.store_path, job, run, "2026-12-07T00:00:00Z", "item-1", url)
        with store.lock(name):
            started = time.monotonic()
            with self.assertRaisesRegex(pr.RecordError, "lock_busy"):
                source_collection.collect(
                    *args, fetcher=fetcher, deadline=time.monotonic() + 0.3
                )
            self.assertLess(time.monotonic() - started, 3)
            fetcher.assert_not_called()
            self.assertIsNone(store.read(name))
        receipt = source_collection.collect(
            *args, fetcher=fetcher, deadline=time.monotonic() + 5
        )
        self.assertTrue(receipt["ok"])
        with store.lock(name):
            index = json.loads(store.read(name))
        self.assertEqual(index["items"]["item-1"]["attempts"], 1)

    def test_lock_is_exclusive_across_processes(self):
        s = self.open()
        with s.lock("job:1"):
            self.assertEqual(
                peer("lock", self.store_path, "job:1", 0.4).stdout.strip(), "BUSY"
            )
            self.assertEqual(
                peer("lock", self.store_path, "job:2", 0.4).stdout.strip(), "ACQUIRED"
            )
        self.assertEqual(
            peer("lock", self.store_path, "job:1", 2).stdout.strip(), "ACQUIRED"
        )

    def test_lock_times_out_in_the_same_process_too(self):
        a = self.open()
        b = pr.PrivateRecords(self.store_path)
        self.addCleanup(b.close)
        with a.lock("k"):
            t0 = time.monotonic()
            with self.assertRaises(pr.RecordError) as c:
                with b.lock("k", timeout=0.3):
                    pass
            self.assertEqual(str(c.exception), "lock_busy")
            self.assertLess(time.monotonic() - t0, 3)

    def test_lock_dies_with_its_holder(self):
        p = subprocess.Popen(
            [sys.executable, "-B", PEER, "hold", str(self.store_path), "k"],
            stdout=subprocess.PIPE,
            text=True,
            cwd=str(ROOT),
        )
        try:
            self.assertEqual(p.stdout.readline().strip(), "READY")
            self.assertEqual(
                peer("lock", self.store_path, "k", 0.3).stdout.strip(), "BUSY"
            )
            p.kill()  # TerminateProcess: no cleanup code runs
            p.wait(10)
            self.assertEqual(
                peer("lock", self.store_path, "k", 3).stdout.strip(), "ACQUIRED"
            )
        finally:
            p.kill()
            p.stdout.close()

    def test_held_lock_file_cannot_be_deleted_or_swapped(self):
        s = self.open()
        with s.lock("k"):
            locks = [n for n in self.raw_names() if n.startswith(".lock-")]
            self.assertEqual(len(locks), 1)
            with self.assertRaises(OSError):
                os.unlink(self.store_path / locks[0])
            with self.assertRaises(OSError):
                os.replace(self.base / "x", self.store_path / locks[0])

    def test_lock_file_refuses_unsafe_replacement_before_acquire(self):
        s = self.open()
        with s.lock("k"):
            pass
        name = next(n for n in self.raw_names() if n.startswith(".lock-"))
        os.unlink(self.store_path / name)
        symlink(self.store_path / name, self.base / "elsewhere")
        with self.assertRaises(pr.RecordError):
            with s.lock("k"):
                self.fail("must not lock through a link")

    def test_create_once_race_has_exactly_one_winner(self):
        pr.PrivateRecords(self.store_path).close()
        procs = [
            subprocess.Popen(
                [
                    sys.executable,
                    "-B",
                    PEER,
                    "create",
                    str(self.store_path),
                    "report.md",
                    f"body-{i}",
                ],
                stdout=subprocess.PIPE,
                text=True,
                cwd=str(ROOT),
            )
            for i in range(8)
        ]
        outs = [p.communicate(timeout=60)[0].strip() for p in procs]
        self.assertEqual(outs.count("CREATED"), 1, outs)
        self.assertEqual(outs.count("ERR:record_conflict"), 7, outs)
        s = self.open()
        with s.lock("k"):
            self.assertTrue(s.read("report.md").startswith(b"body-"))
        self.assertFalse([n for n in self.raw_names() if n.startswith(".tmp-")])


if __name__ == "__main__":
    unittest.main()
