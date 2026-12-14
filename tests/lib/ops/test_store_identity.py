"""Purpose and ownership gates of the forecast, lease and capacity stores.

Every fixture is a synthetic SQLite file in a private temporary directory.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path

from scripts.lib.ops import memory_capacity as capacity
from scripts.lib.ops import memory_layout
from scripts.lib.ops import store_identity as identity
from scripts.operations import task_forecast as forecast
from scripts.operations.work_dispatch import Leases

SIDECARS = ("-journal", "-wal", "-shm")


def snapshot(path: Path) -> dict:
    """Bytes and mode of a database and each of its sidecars, or None."""
    state = {}
    for suffix in ("", *SIDECARS):
        target = path.with_name(path.name + suffix)
        try:
            info = target.lstat()
        except FileNotFoundError:
            state[suffix] = None
            continue
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        state[suffix] = (info.st_mode, info.st_nlink, digest)
    return state


def foreign(path: Path) -> None:
    """A product-like database that holds only another purpose's table."""
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE foreign_wiki_records (id INTEGER, body TEXT)")
    connection.execute("INSERT INTO foreign_wiki_records VALUES (1, 'wiki page')")
    connection.commit()
    connection.close()
    os.chmod(path, 0o600)


FOREIGN_ROW = "INSERT INTO foreign_wiki_records VALUES (1, randomblob(2000))"
LEASE_ROW = "INSERT INTO leases VALUES (hex(randomblob(1000)), 1, NULL, 0)"


def hot_journal(path: Path, row: str = FOREIGN_ROW) -> None:
    """Leave `path` with a hot rollback journal, as a crashed writer would."""
    connection = sqlite3.connect(path, isolation_level=None)
    connection.execute("PRAGMA cache_size=1")
    if row == FOREIGN_ROW:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS foreign_wiki_records (id INTEGER, body)"
        )
    for _ in range(20):
        connection.execute(row)
    connection.execute("BEGIN IMMEDIATE")
    for _ in range(100):
        connection.execute(row)
    database = path.read_bytes()
    journal = path.with_name(path.name + "-journal").read_bytes()
    connection.execute("ROLLBACK")
    connection.close()
    path.write_bytes(database)
    path.with_name(path.name + "-journal").write_bytes(journal)
    os.chmod(path, 0o600)
    os.chmod(path.with_name(path.name + "-journal"), 0o600)


class Fixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.capture = self.base / "capture"
        self.capture.mkdir(mode=0o700)
        self.dispatch = self.base / "dispatch"
        self.dispatch.mkdir(mode=0o700)
        self.memory = self.base / "memory"
        self.memory.mkdir(mode=0o700)
        self.memory_path = self.memory / "memory.sqlite3"

    # Each opener: the path of its store and a call that opens it for writing.
    def openers(self):
        return {
            "forecast": (
                memory_layout.path(self.capture, "forecast"),
                lambda: forecast.connect(self.capture).close(),
            ),
            "lease": (
                self.dispatch / "dispatch.sqlite3",
                lambda: Leases(self.dispatch).acquire(["path:a"], "h", 60),
            ),
            "capacity": (
                self.memory / "capacity.sqlite3",
                lambda: capacity.MemoryCapacity(self.memory_path).reconcile(),
            ),
        }

    def refused(self, opener, *codes):
        errors = (OSError, capacity.CapacityError)
        with self.assertRaises(errors) as caught:
            opener()
        self.assertTrue(any(code in str(caught.exception) for code in codes))


class ForeignStoreTests(Fixture):
    def test_foreign_database_is_refused_unchanged_by_every_opener(self):
        for name, (path, opener) in self.openers().items():
            with self.subTest(store=name):
                foreign(path)
                before = snapshot(path)
                self.refused(opener, "STORE_PURPOSE_MISMATCH")
                self.assertEqual(before, snapshot(path))

    def test_symlink_to_a_product_database_is_refused(self):
        product = self.base / "product.sqlite3"
        foreign(product)
        before = snapshot(product)
        for name, (path, opener) in self.openers().items():
            with self.subTest(store=name):
                path.symlink_to(product)
                self.refused(opener, "STORE_PATH_ALIAS", "MEMORY_CAPACITY_UNSAFE_PATH")
                self.assertEqual(before, snapshot(product))
                path.unlink()

    def test_hardlink_to_a_product_database_is_refused(self):
        product = self.base / "product.sqlite3"
        foreign(product)
        for name, (path, opener) in self.openers().items():
            with self.subTest(store=name):
                os.link(product, path)
                before = snapshot(product)
                self.refused(opener, "STORE_PATH_ALIAS", "MEMORY_CAPACITY_UNSAFE_PATH")
                self.assertEqual(before, snapshot(product))
                path.unlink()

    def test_wrong_permission_is_refused(self):
        forecast.connect(self.capture).close()
        path = memory_layout.path(self.capture, "forecast")
        os.chmod(path, 0o644)
        before = snapshot(path)
        self.refused(lambda: forecast.connect(self.capture), "STORE_UNSAFE_FILE")
        self.assertEqual(before, snapshot(path))

    def test_own_schema_of_another_workspace_is_refused(self):
        other = self.base / "other"
        other.mkdir(mode=0o700)
        forecast.connect(other).close()
        Leases(other).acquire(["path:a"], "h", 60)
        capacity.MemoryCapacity(other / "memory.sqlite3").reconcile()
        for name, (path, opener) in self.openers().items():
            with self.subTest(store=name):
                shutil.copy2(other / path.name, path)
                before = snapshot(path)
                self.refused(opener, "STORE_WORKSPACE_MISMATCH")
                self.assertEqual(before, snapshot(path))

    def test_unsupported_schema_version_is_refused(self):
        forecast.connect(self.capture).close()
        path = memory_layout.path(self.capture, "forecast")
        connection = sqlite3.connect(path)
        connection.execute(
            "UPDATE store_meta SET value='99' WHERE key='schema_version'"
        )
        connection.commit()
        connection.close()
        before = snapshot(path)
        self.refused(lambda: forecast.connect(self.capture), "STORE_UNSUPPORTED_SCHEMA")
        self.assertEqual(before, snapshot(path))

    def test_unknown_hot_journal_is_refused_without_change(self):
        for name, (path, opener) in self.openers().items():
            with self.subTest(store=name):
                hot_journal(path)
                before = snapshot(path)
                self.assertIsNotNone(before["-journal"])
                self.refused(opener, "STORE_RECOVERY_REQUIRED")
                self.assertEqual(before, snapshot(path))

    def test_separate_purpose_stores_share_one_directory(self):
        shared = self.base / "shared"
        shared.mkdir(mode=0o700)
        forecast.connect(shared).close()
        self.assertIsNotNone(Leases(shared).acquire(["path:a"], "h", 60))
        capacity.MemoryCapacity(shared / "memory.sqlite3").reconcile()
        # Reopening each one passes every other store's file beside it.
        forecast.connect(shared).close()
        self.assertTrue(Leases(shared).valid({"path:a": 1}, "h"))
        self.assertEqual(
            "complete",
            capacity.MemoryCapacity(shared / "memory.sqlite3").status()[
                "inventory_state"
            ],
        )


class OwnStoreTests(Fixture):
    def test_new_store_is_created_private_and_stamped(self):
        for name, (path, opener) in self.openers().items():
            with self.subTest(store=name):
                opener()
                self.assertEqual(0o600, path.stat().st_mode & 0o777)
                self.assertEqual("own", identity.inspect(path, identity.PURPOSE[name]))
                opener()  # the second open passes its own check

    def test_read_only_query_leaves_the_store_unchanged(self):
        manager = capacity.MemoryCapacity(self.memory_path)
        manager.reconcile()
        before = snapshot(manager.path)
        self.assertEqual("complete", manager.status()["inventory_state"])
        self.assertIsNone(manager.operation("missing", "0" * 64))
        self.assertEqual(before, snapshot(manager.path))

    def test_unstamped_own_store_migrates_after_ownership_is_confirmed(self):
        path = memory_layout.path(self.capture, "forecast")
        connection = sqlite3.connect(path)
        connection.execute(
            "CREATE TABLE forecasts (task_ref TEXT NOT NULL, revision INTEGER"
            " NOT NULL, task_type TEXT NOT NULL, unit TEXT NOT NULL, time_basis"
            " TEXT NOT NULL, p30 REAL NOT NULL, p50 REAL NOT NULL, p80 REAL NOT"
            " NULL, assumptions TEXT, reference_class TEXT, sample_size INTEGER,"
            " forecasted_at TEXT NOT NULL, PRIMARY KEY (task_ref, revision))"
        )
        connection.close()
        os.chmod(path, 0o600)
        self.assertEqual("legacy", identity.inspect(path, "task-forecast"))
        forecast.connect(self.capture).close()
        self.assertEqual("own", identity.inspect(path, "task-forecast"))
        connection = sqlite3.connect(path)
        columns = {row[1] for row in connection.execute("PRAGMA table_info(forecasts)")}
        connection.close()
        self.assertIn("comparable_prior", columns)

    def test_live_writer_journal_is_not_a_recovery(self):
        Leases(self.dispatch).acquire(["path:a"], "h", 60)
        path = self.dispatch / "dispatch.sqlite3"
        writer = sqlite3.connect(path, isolation_level=None)
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("UPDATE leases SET expires=expires+1")
        try:
            self.assertEqual("own", identity.inspect(path, "dispatch-lease"))
        finally:
            writer.execute("ROLLBACK")
            writer.close()

    def test_explicit_recovery_of_own_hot_journal(self):
        leases = Leases(self.dispatch)
        leases.acquire(["path:a"], "h", 60)
        path = self.dispatch / "dispatch.sqlite3"
        hot_journal(path, LEASE_ROW)
        with self.assertRaises(identity.StoreRefused):
            leases.acquire(["path:b"], "h", 60)
        result = identity.recover(path, "dispatch-lease")
        self.assertEqual("recovered", result["state"])
        self.assertFalse(path.with_name(path.name + "-journal").exists())
        self.assertEqual(0o600, path.stat().st_mode & 0o777)
        self.assertIsNotNone(leases.acquire(["path:b"], "h", 60))

    def test_recovery_refuses_a_foreign_hot_journal_unchanged(self):
        path = self.dispatch / "dispatch.sqlite3"
        hot_journal(path)
        before = snapshot(path)
        with self.assertRaises(identity.StoreRefused) as caught:
            identity.recover(path, "dispatch-lease")
        self.assertIn("STORE_PURPOSE_MISMATCH", str(caught.exception))
        self.assertEqual(before, snapshot(path))

    def test_lease_fencing_still_works(self):
        leases = Leases(self.dispatch)
        tokens = leases.acquire(["path:a"], "h", 0.05)
        self.assertTrue(leases.valid(tokens, "h"))
        time.sleep(0.06)
        self.assertFalse(leases.valid(tokens, "h"))


if __name__ == "__main__":
    unittest.main()
