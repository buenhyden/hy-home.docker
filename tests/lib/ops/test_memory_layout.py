"""The one store-path resolver: legacy and canonical layouts, no fallback."""

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.lib.hooks import session_capture as capture
from scripts.lib.ops import memory_layout as layout
from scripts.lib.ops import store_state
from scripts.lib.ops.memory_capacity import CapacityError, MemoryCapacity
from scripts.operations import session_analysis as analysis
from scripts.operations import task_forecast

NOW = "2026-12-14T00:00:00+00:00"


def identity(state: str, contract: str = "2.0.0", generation: int = 1) -> dict:
    return {
        **store_state.new_identity("ws-1", contract, "owner", NOW),
        "state": state,
        "generation": generation,
    }


def stamp(path: Path, purpose: str, generation: int = 1, workspace="ws-1") -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.close(os.open(path, os.O_WRONLY | os.O_CREAT, 0o600))
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE store_meta (key TEXT PRIMARY KEY, value TEXT)")
    connection.executemany(
        "INSERT INTO store_meta VALUES (?, ?)",
        (
            ("purpose", purpose),
            ("workspace_id", workspace),
            ("generation", str(generation)),
            ("contract_version", "2.0.0"),
            ("storage_revision", "1"),
        ),
    )
    connection.commit()
    connection.close()


class LayoutTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.root = layout.memory_root(self.workspace)
        self.root.mkdir(mode=0o700)
        self.legacy = self.workspace / ".workspace-capture"
        environment = mock.patch.dict(os.environ, {"HY_HOME_VERIFY_TOKEN": ""})
        environment.start()
        self.addCleanup(environment.stop)

    def publish(self, value: dict) -> None:
        store_state.save(layout.identity_path(self.workspace), value)

    def test_without_an_identity_every_path_is_the_legacy_one(self) -> None:
        self.assertEqual(self.legacy, layout.session_root(self.workspace))
        self.assertEqual(
            self.legacy / "capture.sqlite3", layout.path(self.legacy, "sessions")
        )
        self.assertEqual(
            self.root / "capacity.sqlite3", layout.path(self.root, "capacity")
        )
        self.assertIsNone(layout.admit(self.legacy, "sessions"))

    def test_a_canonical_identity_switches_every_consumer_at_once(self) -> None:
        self.publish(identity("active"))
        self.assertEqual(self.root, layout.session_root(self.workspace))
        expected = {
            "memory": "memory.sqlite3",
            "sessions": "sessions.sqlite3",
            "analysis": "analysis.sqlite3",
            "capacity": "runtime/capacity.sqlite3",
            "forecast": "runtime/forecast.sqlite3",
            "dispatch": "runtime/dispatch",
            "degraded_log": "logs/degraded.log",
        }
        for key, name in expected.items():
            self.assertEqual(self.root / name, layout.path(self.root, key))

    def test_the_legacy_root_after_the_switch_is_refused_not_used(self) -> None:
        self.publish(identity("active"))
        with self.assertRaises(layout.LayoutError) as refused:
            layout.path(self.legacy, "sessions")
        self.assertEqual("WRITE_FENCED", refused.exception.code)

    def test_a_partial_switch_without_the_identity_is_refused(self) -> None:
        stamp(self.root / "sessions.sqlite3", "session-capture")
        with self.assertRaises(layout.LayoutError) as refused:
            layout.session_root(self.workspace)
        self.assertEqual("MIGRATION_REQUIRED", refused.exception.code)

    def test_an_identity_alias_is_refused(self) -> None:
        target = self.workspace / "elsewhere.json"
        store_state.save(target, identity("active"))
        layout.identity_path(self.workspace).symlink_to(target)
        with self.assertRaises(layout.LayoutError) as refused:
            layout.path(self.root, "memory")
        self.assertEqual("PATH_ALIAS", refused.exception.code)

    def test_a_legacy_fence_stops_legacy_writers_before_the_switch(self) -> None:
        self.publish(identity("fenced", contract="1.0.0", generation=0))
        self.assertEqual(self.legacy, layout.session_root(self.workspace))
        with self.assertRaises(layout.LayoutError) as refused:
            layout.admit(self.legacy, "sessions", "write", generation=0)
        self.assertEqual("WRITE_FENCED", refused.exception.code)

    def test_admission_checks_state_generation_and_store_binding(self) -> None:
        self.publish(identity("active"))
        stamp(self.root / "sessions.sqlite3", "session-capture")
        admitted = layout.admit(self.root, "sessions", generation=1)
        self.assertEqual(1, admitted["generation"])
        with self.assertRaises(layout.LayoutError) as stale:
            layout.admit(self.root, "sessions", generation=0)  # a late Stop
        self.assertEqual("STALE_GENERATION", stale.exception.code)
        stamp(self.root / "analysis.sqlite3", "session-capture")
        with self.assertRaises(layout.LayoutError) as purpose:
            layout.admit(self.root, "analysis", generation=1)
        self.assertEqual("PURPOSE_MISMATCH", purpose.exception.code)
        stamp(self.root / "memory.sqlite3", "workspace-memory", generation=0)
        with self.assertRaises(layout.LayoutError) as old:
            layout.admit(self.root, "memory", generation=1)
        self.assertEqual("STALE_GENERATION", old.exception.code)
        (self.root / "memory.sqlite3").unlink()
        with self.assertRaises(layout.LayoutError) as absent:
            layout.admit(self.root, "memory", generation=1)
        self.assertEqual("MIGRATION_REQUIRED", absent.exception.code)
        self.assertIsNotNone(layout.admit(self.root, "forecast", generation=1))
        stamp(self.root / "runtime/forecast.sqlite3", "task-forecast", generation=0)
        with self.assertRaises(layout.LayoutError) as runtime:
            layout.admit(self.root, "forecast", generation=1)
        self.assertEqual("STALE_GENERATION", runtime.exception.code)

    def test_a_write_without_its_admitted_generation_is_refused(self) -> None:
        # Review finding 4: no default to the current generation.
        self.publish(identity("active"))
        stamp(self.root / "sessions.sqlite3", "session-capture")
        with self.assertRaises(layout.LayoutError) as missing:
            layout.admit(self.root, "sessions", "write")
        self.assertEqual("STALE_GENERATION", missing.exception.code)
        self.assertIsNotNone(layout.admit(self.root, "sessions", "read"))
        self.assertEqual(1, layout.admission(self.root))

    def test_an_unmarked_runtime_store_is_refused_in_the_canonical_layout(self):
        # Review finding 3: a runtime store without a generation is not current.
        self.publish(identity("active"))
        forecast = self.root / "runtime/forecast.sqlite3"
        stamp(forecast, "task-forecast")
        connection = sqlite3.connect(forecast)
        connection.execute("DELETE FROM store_meta WHERE key='generation'")
        connection.commit()
        connection.close()
        with self.assertRaises(layout.LayoutError) as refused:
            layout.admit(self.root, "forecast", generation=1)
        self.assertEqual("STALE_GENERATION", refused.exception.code)

    def test_a_new_runtime_store_is_stamped_with_its_admission(self) -> None:
        self.publish(identity("active"))
        for key, purpose in (
            ("memory", "workspace-memory"),
            ("sessions", "session-capture"),
        ):
            stamp(self.root / layout.relative(key), purpose)
        (self.root / "runtime").mkdir(mode=0o700)
        task_forecast.connect(self.root).close()
        self.assertEqual(
            "1", layout.store_meta(self.root / "runtime/forecast.sqlite3")["generation"]
        )
        self.assertIsNotNone(layout.admit(self.root, "forecast", generation=1))

    def test_a_legacy_root_beside_a_partial_switch_is_refused(self) -> None:
        # Review finding 5: no identity, yet the canonical store already exists.
        stamp(self.root / "sessions.sqlite3", "session-capture")
        for call in (
            lambda: layout.admit(self.legacy, "sessions", generation=None),
            lambda: layout.path(self.legacy, "sessions"),
            lambda: layout.admission(self.legacy),
        ):
            with self.assertRaises(layout.LayoutError) as refused:
                call()
            self.assertEqual("MIGRATION_REQUIRED", refused.exception.code)

    def test_a_fence_published_mid_transaction_rolls_the_write_back(self) -> None:
        # Review finding 2: the commit rechecks the admission.
        self.legacy.mkdir(mode=0o700)
        connection = capture.connect(self.legacy)  # admitted before any identity
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("UPDATE ingest SET seq = seq + 1")
        self.publish(identity("fenced", contract="1.0.0", generation=0))
        with self.assertRaises(layout.LayoutError):
            connection.execute("COMMIT")
        self.assertFalse(connection.in_transaction)
        with self.assertRaises(layout.LayoutError):  # autocommit writes too
            connection.execute("UPDATE ingest SET seq = seq + 1")
        connection.close()
        source = sqlite3.connect(self.legacy / "capture.sqlite3")
        self.assertEqual(0, source.execute("SELECT seq FROM ingest").fetchone()[0])
        source.close()

    def test_an_event_admitted_in_an_older_generation_is_refused(self) -> None:
        self.publish(identity("active"))
        stamp(self.root / "sessions.sqlite3", "session-capture")
        with self.assertRaises(layout.LayoutError) as late:
            capture.enqueue(
                "Stop",
                {"session_id": "s1"},
                "claude",
                self.root,
                str(self.workspace),
                generation=0,
            )
        self.assertEqual("STALE_GENERATION", late.exception.code)

    def test_a_fenced_capacity_reconcile_creates_nothing(self) -> None:
        # Review finding 1.
        self.publish(identity("fenced"))
        before = sorted(p.name for p in self.root.iterdir())
        with self.assertRaises(CapacityError) as refused:
            MemoryCapacity(self.root / "memory.sqlite3").reconcile()
        self.assertIn("WRITE_FENCED", str(refused.exception))
        with self.assertRaises(CapacityError):
            MemoryCapacity(self.root / "memory.sqlite3").status()
        self.assertEqual(before, sorted(p.name for p in self.root.iterdir()))

    def test_an_outbox_retry_from_an_earlier_admission_is_refused(self) -> None:
        # Review finding 2: the promotion intent keeps its generation.
        directory = self.workspace / "analysis-root"
        directory.mkdir(mode=0o700)
        connection = analysis.connect(directory)
        connection.execute(
            "INSERT INTO candidates (candidate_id, rule, hypothesis, proposed_change,"
            " expected_benefit, risk, test_plan, frequency, conditions,"
            " source_event_ids, created_at) VALUES ('c1','r','h','p','b','r','t',1,"
            f"'[]','[]','{NOW}')"
        )
        connection.close()
        analysis.decide(directory, "c1", "accepted", "owner")  # no identity: None
        store_state.save(
            directory / "identity.json",
            identity("active", contract="1.0.0", generation=0),
        )
        written = []
        result = analysis.promote(directory, writer=written.append)
        self.assertEqual((["c1"], []), (result["refused"], written))

    def test_verify_only_admits_only_the_verification_token(self) -> None:
        fenced = identity("fenced")
        self.publish(
            store_state.transition(
                fenced,
                "verify_only",
                "owner",
                NOW,
                generation=1,
                verify=store_state.VerifyGrant(
                    "token", "run-1", ("write",), "2999-01-01T00:00:00+00:00"
                ),
            )
        )
        stamp(self.root / "sessions.sqlite3", "session-capture")
        with self.assertRaises(layout.LayoutError) as normal:
            layout.admit(self.root, "sessions", generation=1)
        self.assertEqual("STATE_DISALLOWED", normal.exception.code)
        with mock.patch.dict(os.environ, {"HY_HOME_VERIFY_TOKEN": "token"}):
            self.assertIsNotNone(layout.admit(self.root, "sessions", generation=1))
        with mock.patch.dict(os.environ, {"HY_HOME_VERIFY_TOKEN": "guess"}):
            with self.assertRaises(layout.LayoutError) as wrong:
                layout.admit(self.root, "sessions", generation=1)
        self.assertEqual("VERIFY_TOKEN_INVALID", wrong.exception.code)

    def test_a_fence_mid_transaction_rolls_back_runtime_writes(self) -> None:
        # A13 review M1: the runtime stores recheck their admission at commit.
        from scripts.operations import work_dispatch

        self.publish(identity("active"))
        for key, purpose in (
            ("memory", "workspace-memory"),
            ("sessions", "session-capture"),
        ):
            stamp(self.root / layout.relative(key), purpose)
        (self.root / "runtime").mkdir(mode=0o700)
        probe = "INSERT INTO store_meta VALUES ('probe', 'x')"

        def capacity():
            capacity = MemoryCapacity(self.root / "memory.sqlite3", 1)
            with capacity._connection(create=True) as connection:
                connection.execute(probe)
                self.publish(identity("fenced"))
            return capacity.path

        def opened(connection, path):
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(probe)
            self.publish(identity("fenced"))
            try:
                connection.execute("COMMIT")
            finally:
                connection.close()
            return path

        writers = {
            "capacity": capacity,
            "forecast": lambda: opened(
                task_forecast.connect(self.root, 1),
                self.root / "runtime/forecast.sqlite3",
            ),
            "dispatch": lambda: opened(
                work_dispatch.Leases(layout.path(self.root, "dispatch"))._connect(),
                layout.store_file(self.root, "dispatch"),
            ),
        }
        for name, write in writers.items():
            with self.subTest(store=name):
                self.publish(identity("active"))
                with self.assertRaises((OSError, CapacityError)):
                    write()
                path = layout.store_file(self.root, name)
                source = sqlite3.connect(path)
                found = source.execute(
                    "SELECT count(*) FROM store_meta WHERE key='probe'"
                ).fetchone()[0]
                source.close()
                self.assertEqual(0, found)

    def test_an_unsure_statement_is_guarded_like_a_write(self) -> None:
        # A13 review L3: a CTE or a comment-led statement is not a plain read.
        self.legacy.mkdir(mode=0o700)
        connection = capture.connect(self.legacy)
        self.publish(identity("fenced", contract="1.0.0", generation=0))
        for sql in (
            "WITH s AS (SELECT 1) UPDATE ingest SET seq = seq + 1",
            "-- note\nUPDATE ingest SET seq = seq + 1",
            "/* note */ UPDATE ingest SET seq = seq + 1",
        ):
            with self.subTest(sql=sql), self.assertRaises(layout.LayoutError):
                connection.execute(sql)
        connection.execute("BEGIN")
        with self.assertRaises(layout.LayoutError):
            connection.execute("-- end\nCOMMIT")
        # Review L-6: a script and the release of the outer savepoint commit too.
        with self.assertRaises(layout.LayoutError):
            connection.executescript("UPDATE ingest SET seq = seq + 1;")
        connection.execute("SAVEPOINT s")
        connection.execute("UPDATE ingest SET seq = seq + 1")
        with self.assertRaises(layout.LayoutError):
            connection.execute("RELEASE s")
        self.assertFalse(connection.in_transaction)
        connection.close()
        source = sqlite3.connect(self.legacy / "capture.sqlite3")
        self.assertEqual(0, source.execute("SELECT seq FROM ingest").fetchone()[0])
        source.close()

    def test_a_commit_into_a_store_of_another_generation_is_refused(self) -> None:
        # Review L-6: the commit compares the store's own generation as well.
        self.publish(identity("active"))
        store = self.root / "sessions.sqlite3"
        stamp(store, "session-capture", generation=2)
        connection = layout.connect(store, self.root, 1, isolation_level=None)
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("INSERT INTO store_meta VALUES ('probe', 'x')")
        with self.assertRaises(layout.LayoutError) as stale:
            connection.execute("COMMIT")
        self.assertEqual("STALE_GENERATION", stale.exception.code)
        self.assertFalse(connection.in_transaction)
        connection.close()

    def test_a_fenced_capture_writer_creates_nothing(self) -> None:
        self.publish(identity("fenced"))
        with self.assertRaises(OSError):
            capture.connect(self.root)
        self.assertEqual(["identity.json"], sorted(p.name for p in self.root.iterdir()))


if __name__ == "__main__":
    unittest.main()
