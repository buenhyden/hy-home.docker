"""Layout migration on synthetic workspaces built by the real store writers.

Every case builds a legacy workspace in a temporary folder with the consumer
code itself (memory, capture, analysis, forecast, dispatch, logs), so the
fixtures carry the real schemas and never the operator's data.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from scripts.lib.hooks import session_capture as capture
from scripts.lib.ops import memory_layout as layout
from scripts.lib.ops import store_state
from scripts.lib.ops.memory_capacity import MemoryCapacity
from scripts.operations import agent_memory as memory
from scripts.operations import memory_layout_migrate as migrate
from scripts.operations import session_analysis as analysis
from scripts.operations import task_forecast, work_dispatch

REQUEST = "a04a-test"
FLOW = ("prepare", "convert", "verify", "install", "verify-only", "cleanup")


def tree(root: Path) -> dict[str, str]:
    """Every file below `root` with its bytes digest."""
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file() and not path.is_symlink()
    }


def rows(path: Path, query: str) -> list[tuple]:
    source = sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
    try:
        return source.execute(query).fetchall()
    finally:
        source.close()


class Workspace(unittest.TestCase):
    """A legacy workspace built by the real writers; no test of its own."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(os.path.realpath(temporary.name))
        self.memory_root = self.workspace / ".workspace-memory"
        self.capture_root = self.workspace / ".workspace-capture"
        environment = mock.patch.dict(
            os.environ, {"HY_HOME_CAPTURE_DIR": "", "HY_HOME_VERIFY_TOKEN": ""}
        )
        environment.start()
        self.addCleanup(environment.stop)
        self.build()

    def build(self) -> None:
        store = self.memory_root / "memory.sqlite3"
        MemoryCapacity(store).reconcile()
        connection = memory.connect(store)
        memory.put(
            connection,
            memory_id="kept",
            expected_revision=0,
            workspace_id=str(self.workspace),
            tier="long-term",
            owner="claude",
            body="a reviewed note",
            source_refs=["SPEC-0236"],
        )
        connection.close()
        for event, payload in (
            ("SessionStart", {"session_id": "s1", "source": "startup"}),
            ("UserPromptSubmit", {"session_id": "s1", "prompt": "first prompt"}),
            ("SessionStart", {"session_id": "s1", "source": "resume"}),
            ("UserPromptSubmit", {"session_id": "s1", "prompt": "after resume"}),
            ("Stop", {"session_id": "s1", "last_assistant_message": "done"}),
        ):
            capture.enqueue(
                event, payload, "claude", self.capture_root, str(self.workspace)
            )
        connection = analysis.connect(self.capture_root)
        connection.execute(
            "INSERT INTO candidates (candidate_id, analysis_key, rule, hypothesis,"
            " proposed_change, expected_benefit, risk, test_plan, frequency,"
            " conditions, source_event_ids, created_at, source_expires_at)"
            " VALUES ('c1','k1','repeated-prompt','h','p','b','r','t',3,'[]','[]',"
            " '2026-12-01T00:00:00+00:00','2027-01-01T00:00:00+00:00')"
        )
        connection.execute(
            "INSERT INTO runs (analysis_key, state, started_at, cursor_end)"
            " VALUES ('k1', 'complete', '2026-12-01T00:00:00+00:00', 2)"
        )
        connection.execute(
            "INSERT INTO lease VALUES (1, 7, 'pid-1', '2026-12-01T00:15:00+00:00')"
        )
        # An accepted candidate whose promotion is still pending at the freeze.
        connection.execute(
            "INSERT INTO candidates (candidate_id, analysis_key, rule, hypothesis,"
            " proposed_change, expected_benefit, risk, test_plan, frequency,"
            " conditions, source_event_ids, decision, decided_by, decided_at,"
            " created_at) VALUES ('c2','k1','repeated-prompt','h2','p','b','r','t',"
            " 3,'[]','[]','accepted','owner','2026-12-02T00:00:00+00:00',"
            " '2026-12-01T00:00:00+00:00')"
        )
        row = connection.execute(
            "SELECT * FROM candidates WHERE candidate_id='c2'"
        ).fetchone()
        request = {
            "memory_id": "c2-memory",
            "owner": "session-analysis",
            "body": "a promoted lesson",
            "source_refs": ["SPEC-0236"],
            "request_key": "promote-c2",
        }
        connection.execute(
            "INSERT INTO promotions (candidate_id, review_digest, request,"
            " created_at) VALUES ('c2', ?, ?, '2026-12-02T00:00:00+00:00')",
            (analysis.review_digest(row), json.dumps(request)),
        )
        connection.close()
        task_forecast.connect(self.capture_root).close()
        work_dispatch.Leases(self.capture_root / "dispatch")._connect().close()
        report = self.capture_root / "dispatch" / "runs" / "r1" / "report.json"
        report.parent.mkdir(parents=True)
        report.write_text('{"status": "succeeded"}')
        capture._degraded(self.capture_root, "claude Stop OSError")
        analysis.write_status(self.capture_root, {"state": "complete"})

    def run_step(self, command: str, **options) -> dict:
        options.setdefault("drain_seconds", 0)
        return migrate.execute(command, self.workspace, REQUEST, **options)

    def flow(self, *commands: str) -> dict:
        receipt = {}
        for command in commands:
            receipt = self.run_step(command)
            self.assertTrue(receipt["ok"], receipt)
        return receipt


class MigrationTests(Workspace):
    def legacy_tree(self) -> dict[str, str]:
        return {
            **{f"m/{k}": v for k, v in tree(self.memory_root).items()},
            **{f"c/{k}": v for k, v in tree(self.capture_root).items()},
        }

    # Normal path -------------------------------------------------------

    def test_plan_reads_only_and_lists_every_source(self) -> None:
        before = self.legacy_tree()
        receipt = self.run_step("plan")
        self.assertTrue(receipt["ok"], receipt)
        self.assertEqual(before, self.legacy_tree())
        self.assertFalse((self.workspace / ".workspace").exists())
        found = {item["key"]: item for item in receipt["sources"]}
        for key in ("memory", "sessions", "analysis", "capacity", "forecast"):
            self.assertTrue(found[key]["exists"], key)
            self.assertIsNone(found[key]["generation"])
        self.assertEqual("session-capture", found["sessions"]["purpose"])
        self.assertEqual([], receipt["collisions"])

    def test_the_full_migration_keeps_every_record_and_cursor(self) -> None:
        events = rows(
            self.capture_root / "capture.sqlite3",
            "SELECT * FROM events ORDER BY event_id",
        )
        seq = rows(self.capture_root / "capture.sqlite3", "SELECT seq FROM ingest")
        candidates = rows(
            self.capture_root / "analysis.sqlite3", "SELECT * FROM candidates"
        )
        receipt = self.flow(*FLOW, "activate")
        self.assertEqual("active", receipt["state"])
        identity = store_state.load(layout.identity_path(self.workspace))
        self.assertEqual(("active", 1, "2.0.0"), (
            identity["state"], identity["generation"], identity["contract_version"]
        ))  # fmt: skip
        sessions = self.memory_root / "sessions.sqlite3"
        self.assertEqual(
            events, rows(sessions, "SELECT * FROM events ORDER BY event_id")
        )
        self.assertEqual(seq, rows(sessions, "SELECT seq FROM ingest"))
        self.assertEqual(
            candidates,
            rows(self.memory_root / "analysis.sqlite3", "SELECT * FROM candidates"),
        )
        # Two different resumes stay two events (the A04 identity repair).
        self.assertEqual(
            2,
            rows(
                sessions,
                "SELECT count(*) FROM events WHERE event_kind='SessionStart'",
            )[0][0],
        )
        self.assertEqual(
            {"purpose": "session-capture", "generation": "1"},
            {
                k: v
                for k, v in layout.store_meta(sessions).items()
                if k in ("purpose", "generation")
            },
        )
        # The lease holder admitted before the switch does not resume.
        self.assertEqual(
            [(7, None, None)],
            rows(self.memory_root / "analysis.sqlite3", "SELECT token, owner,"
                 " expires_at FROM lease"),
        )  # fmt: skip
        self.assertFalse(self.capture_root.exists())
        self.assertFalse((self.memory_root / "capacity.sqlite3").exists())
        # Every consumer now resolves and writes the canonical stores.
        self.assertEqual(self.memory_root, layout.session_root(self.workspace))
        stored = capture.enqueue(
            "UserPromptSubmit",
            {"session_id": "s2", "prompt": "new"},
            "claude",
            self.memory_root,
            str(self.workspace),
        )
        self.assertIsNotNone(stored)
        connection = memory.connect(self.memory_root / "memory.sqlite3")
        self.assertEqual("a reviewed note", memory.get(connection, "kept")["body"])
        connection.close()
        task_forecast.connect(self.memory_root).close()

    def test_verify_compares_keys_digests_counts_cursors_and_ttl(self) -> None:
        receipt = self.flow("prepare", "convert", "verify")
        stores = {item["key"]: item for item in receipt["stores"]}
        self.assertTrue(all(item["equal"] for item in stores.values()), stores)
        events = stores["sessions"]["tables"]["events"]
        self.assertEqual(5, events["rows"])
        self.assertTrue(events["key_digest"] and events["row_digest"])
        self.assertEqual(5, stores["sessions"]["cursors"]["ingest_seq"])
        self.assertEqual({"accepted": 1, "pending": 1}, stores["analysis"]["review"])

    def test_a_wal_source_is_copied_with_its_uncheckpointed_pages(self) -> None:
        store = self.capture_root / "analysis.sqlite3"
        writer = sqlite3.connect(store)
        self.addCleanup(writer.close)
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("PRAGMA wal_autocheckpoint=0")
        writer.execute(
            "INSERT INTO candidates (candidate_id, created_at) VALUES ('wal', 'x')"
        )
        writer.commit()
        self.assertTrue(Path(f"{store}-wal").stat().st_size)
        self.flow("prepare")
        candidate = migrate.migration_dir(self.workspace, REQUEST) / "candidate"
        self.assertIn(
            ("wal",),
            rows(candidate / "analysis.sqlite3", "SELECT candidate_id FROM candidates"),
        )

    # Refusals ----------------------------------------------------------

    def assert_refused(self, code: str, command: str = "plan") -> dict:
        before = self.legacy_tree()
        receipt = self.run_step(command)
        self.assertFalse(receipt["ok"], receipt)
        self.assertEqual(code, receipt["error"], receipt)
        self.assertEqual(before, self.legacy_tree())
        self.assertFalse(layout.identity_path(self.workspace).exists())
        return receipt

    def test_a_foreign_purpose_store_is_refused_unchanged(self) -> None:
        store = self.capture_root / "analysis.sqlite3"
        store.unlink()
        foreign = sqlite3.connect(store)
        foreign.execute("CREATE TABLE wiki_pages (id TEXT)")
        foreign.commit()
        foreign.close()
        os.chmod(store, 0o600)
        self.assert_refused("PURPOSE_MISMATCH")
        self.assert_refused("PURPOSE_MISMATCH", "prepare")

    def test_another_workspace_s_events_are_refused(self) -> None:
        connection = sqlite3.connect(self.capture_root / "capture.sqlite3")
        connection.execute("UPDATE events SET workspace_id='/elsewhere' WHERE rowid=1")
        connection.commit()
        connection.close()
        self.assert_refused("WORKSPACE_MISMATCH", "prepare")

    def test_an_unknown_hot_journal_is_refused_with_its_sidecar(self) -> None:
        journal = self.memory_root / "memory.sqlite3-journal"
        journal.write_bytes(b"\xd9\xd5\x05\xf9\x20\xa1\x63\xd7" + b"\0" * 504)
        self.assert_refused("RECOVERY_REQUIRED", "prepare")

    def test_an_alias_store_is_refused(self) -> None:
        store = self.capture_root / "forecast.sqlite3"
        moved = self.workspace / "forecast-elsewhere.sqlite3"
        store.rename(moved)
        store.symlink_to(moved)
        self.assert_refused("PATH_ALIAS", "prepare")

    def test_an_existing_target_is_a_collision_and_stops_this_migration(self) -> None:
        target = self.memory_root / "analysis.sqlite3"
        target.write_bytes(b"someone else's file")
        os.chmod(target, 0o600)
        receipt = self.assert_refused("TARGET_COLLISION", "prepare")
        self.assertEqual([".workspace-memory/analysis.sqlite3"], receipt["collisions"])
        self.assertEqual(b"someone else's file", target.read_bytes())

    def test_another_owner_s_identity_is_a_collision(self) -> None:
        other = store_state.new_identity("other", "2.0.0", "someone", migrate.now())
        store_state.save(layout.identity_path(self.workspace), other)
        receipt = self.run_step("prepare")
        self.assertEqual("TARGET_COLLISION", receipt["error"])
        self.assertEqual(other, store_state.load(layout.identity_path(self.workspace)))

    # Failure, resume and switch ------------------------------------------

    def test_a_failed_step_resumes_only_when_asked(self) -> None:
        self.flow("prepare")
        real = migrate._convert_store
        calls = []

        def failing(*arguments):
            calls.append(1)
            if len(calls) == 2:
                raise OSError("disk full")
            return real(*arguments)

        with mock.patch.object(migrate, "_convert_store", failing):
            failed = self.run_step("convert")
        self.assertEqual("STEP_FAILED", failed["error"])
        self.assertEqual("RESUME_REQUIRED", self.run_step("convert")["error"])
        self.assertEqual("RESUME_REQUIRED", self.run_step("verify")["error"])
        self.assertTrue(self.run_step("convert", resume=True)["ok"])
        self.flow("verify", "install")

    def test_a_partial_switch_refuses_every_consumer(self) -> None:
        self.flow("prepare", "convert", "verify")
        with mock.patch.object(
            migrate, "_publish_identity", side_effect=OSError("crash")
        ):
            self.assertFalse(self.run_step("install")["ok"])
        self.assertTrue((self.memory_root / "sessions.sqlite3").exists())
        with self.assertRaises(layout.LayoutError) as refused:
            layout.session_root(self.workspace)
        self.assertEqual("MIGRATION_REQUIRED", refused.exception.code)
        with self.assertRaises(OSError):
            capture.connect(self.capture_root)
        self.assertTrue(self.run_step("install", resume=True)["ok"])
        self.assertEqual(self.memory_root, layout.session_root(self.workspace))

    def test_writers_and_late_old_generation_events_are_refused(self) -> None:
        self.flow("prepare")
        with self.assertRaises(OSError):  # legacy writers are fenced already
            capture.enqueue("Stop", {"session_id": "s1"}, "claude",
                            self.capture_root, str(self.workspace))  # fmt: skip
        self.flow("convert", "verify", "install")
        for root in (self.capture_root, self.memory_root):
            with self.assertRaises(OSError):  # the old path, then fenced
                capture.enqueue("Stop", {"session_id": "s1"}, "claude",
                                root, str(self.workspace))  # fmt: skip
        with self.assertRaises(layout.LayoutError) as stale:
            with mock.patch.dict(os.environ, {"HY_HOME_VERIFY_TOKEN": "x"}):
                layout.admit(self.memory_root, "sessions", generation=0)
        self.assertEqual("STALE_GENERATION", stale.exception.code)
        receipt = self.flow("verify-only")
        checks = receipt["checks"]
        for name in ("read", "write", "hook", "incremental_capture", "review_promote"):
            self.assertEqual("observed", checks[name], name)
        for name in ("normal_write", "late_stop", "old_generation", "outbox_retry"):
            self.assertEqual("refused", checks[name], name)
        with self.assertRaises(memory.MemoryStoreError):
            memory.connect(self.memory_root / "memory.sqlite3")  # no token

    def test_verify_only_promotes_a_candidate_that_fits_the_memory_limits(self):
        # Real data can rank first a candidate whose source event list alone
        # exceeds the per-record metadata limit; the check must still observe
        # the promote path with a candidate that fits.
        connection = analysis.connect(self.capture_root)
        events = json.dumps([f"event-{n:06d}-" + "x" * 40 for n in range(2000)])
        connection.execute(
            "INSERT INTO candidates (candidate_id, analysis_key, rule, hypothesis,"
            " proposed_change, expected_benefit, risk, test_plan, frequency,"
            " conditions, source_event_ids, created_at, source_expires_at)"
            " VALUES ('big','k1','aaa-first','h','p','b','r','t',99,'[]',?,"
            " '2026-12-01T00:00:00+00:00','2027-01-01T00:00:00+00:00')",
            (events,),
        )
        connection.commit()
        connection.close()
        self.flow("prepare", "convert", "verify", "install")
        checks = self.flow("verify-only")["checks"]
        self.assertEqual("observed", checks["review_promote"])

    # Rollback ------------------------------------------------------------

    def test_rollback_before_cleanup_restores_the_legacy_layout_exactly(self) -> None:
        before = self.legacy_tree()
        self.flow("prepare", "convert", "verify", "install", "verify-only")
        receipt = self.run_step("rollback")
        self.assertTrue(receipt["ok"], receipt)
        self.assertEqual(before, self.legacy_tree())
        self.assertFalse(layout.identity_path(self.workspace).exists())
        self.assertFalse((self.memory_root / "runtime").exists())
        self.assertEqual(self.capture_root, layout.session_root(self.workspace))
        self.assertIsNotNone(
            capture.enqueue("UserPromptSubmit", {"session_id": "s3", "prompt": "x"},
                            "claude", self.capture_root, str(self.workspace))
        )  # fmt: skip

    def test_rollback_after_cleanup_resumes_verify_only_not_old_copies(self) -> None:
        self.flow(*FLOW)
        receipt = self.run_step("rollback")
        self.assertTrue(receipt["ok"], receipt)
        identity = store_state.load(layout.identity_path(self.workspace))
        self.assertEqual(
            ("verify_only", 1), (identity["state"], identity["generation"])
        )
        self.assertFalse(self.capture_root.exists())
        self.assertTrue(self.run_step("activate")["ok"])
        self.assertEqual("MIGRATION_COMPLETE", self.run_step("rollback")["error"])

    def test_cleanup_removes_only_what_the_migration_recorded(self) -> None:
        stray = self.capture_root / "notes.txt"
        stray.write_text("not a store")
        keep = self.workspace / ".workspace-sessions"
        keep.mkdir()
        receipt = self.flow(*FLOW)
        self.assertIn(".workspace-capture/notes.txt", receipt["kept"])
        self.assertEqual("not a store", stray.read_text())
        self.assertTrue(keep.exists())

    # Crashes between steps ------------------------------------------------

    def test_convert_binds_only_the_outbox_pending_at_the_freeze(self) -> None:
        self.flow("prepare", "convert")
        candidate = migrate.migration_dir(self.workspace, REQUEST) / "candidate"
        self.assertEqual(
            [("c2", "pending", 1)],
            rows(candidate / "analysis.sqlite3",
                 "SELECT candidate_id, state, generation FROM promotions"),
        )  # fmt: skip
        self.assertTrue(self.run_step("verify")["ok"])

    def test_a_crash_before_the_memory_move_loses_nothing(self) -> None:
        before = self.legacy_tree()
        self.flow("prepare", "convert", "verify")
        with mock.patch.object(migrate.os, "rename", side_effect=OSError("crash")):
            self.assertEqual("STEP_FAILED", self.run_step("install")["error"])
        self.assertTrue(self.run_step("rollback")["ok"])
        self.assertEqual(before, self.legacy_tree())

    def test_a_crash_after_the_move_before_its_record_loses_nothing(self) -> None:
        before = self.legacy_tree()
        self.flow("prepare", "convert", "verify")
        real = os.rename

        def moved_then_crashed(source, target):
            real(source, target)
            raise OSError("crash after rename")

        with mock.patch.object(migrate.os, "rename", moved_then_crashed):
            self.assertFalse(self.run_step("install")["ok"])
        journal = json.loads(
            (
                migrate.migration_dir(self.workspace, REQUEST) / "journal.json"
            ).read_text()
        )
        self.assertTrue(journal["memory_moving"])
        self.assertNotIn("memory_moved", journal)
        self.assertFalse((self.memory_root / "memory.sqlite3").exists())
        self.assertTrue(self.run_step("rollback")["ok"])
        self.assertEqual(before, self.legacy_tree())

    def test_install_leaves_the_installed_memory_writable(self) -> None:
        self.flow("prepare", "convert", "verify", "install")
        old = migrate.migration_dir(self.workspace, REQUEST) / "old/memory.sqlite3"
        mode = lambda path: stat.S_IMODE(path.stat().st_mode)  # noqa: E731
        self.assertEqual(0o600, mode(self.memory_root / "memory.sqlite3"))
        self.assertEqual(0o400, mode(old))
        self.flow("verify-only", "cleanup")
        os.chmod(self.memory_root / "sessions.sqlite3", 0o400)
        self.assertEqual("STATE_DISALLOWED", self.run_step("activate")["error"])

    def test_rollback_removes_nothing_when_an_original_is_missing(self) -> None:
        self.flow("prepare", "convert", "verify", "install")
        forecast = self.capture_root / "forecast.sqlite3"
        os.chmod(self.capture_root, 0o700)
        forecast.unlink()
        receipt = self.run_step("rollback")
        self.assertEqual("RECOVERY_REQUIRED", receipt["error"])
        self.assertTrue((self.memory_root / "sessions.sqlite3").exists())
        self.assertTrue(layout.identity_path(self.workspace).exists())

    def test_a_crash_after_the_cleanup_marker_resumes_and_never_restores(self):
        self.flow("prepare", "convert", "verify", "install", "verify-only")
        events = rows(self.memory_root / "sessions.sqlite3", "SELECT * FROM events")
        real, calls = migrate._remove_owned, []

        def crash_after_one(*arguments):
            if calls:
                raise OSError("crash mid-cleanup")
            calls.append(1)
            return real(*arguments)

        with mock.patch.object(migrate, "_remove_owned", crash_after_one):
            self.assertEqual("STEP_FAILED", self.run_step("cleanup")["error"])
        receipt = self.run_step("rollback")
        self.assertTrue(receipt["ok"], receipt)
        self.assertIn("resumed", receipt)
        self.assertEqual("verify_only", receipt["state"])
        self.assertEqual(
            events, rows(self.memory_root / "sessions.sqlite3", "SELECT * FROM events")
        )
        self.assertTrue(self.run_step("cleanup", resume=True)["ok"])
        self.assertTrue(self.run_step("activate")["ok"])

    def test_the_journal_is_flushed_to_disk_before_it_replaces_the_record(self):
        # A13 review L2: a crash right after a step cannot lose its record.
        synced, real = [], os.fsync

        def fsync(descriptor):
            synced.append(os.path.basename(os.readlink(f"/proc/self/fd/{descriptor}")))
            return real(descriptor)

        with mock.patch.object(migrate.os, "fsync", fsync):
            self.flow("prepare")
        self.assertIn("journal.tmp", synced)
        journal = migrate.migration_dir(self.workspace, REQUEST) / "journal.json"
        self.assertEqual(0o600, stat.S_IMODE(journal.stat().st_mode))

    def test_cli_prints_one_json_receipt(self) -> None:
        with mock.patch("sys.stdout") as stdout:
            code = migrate.main(
                ["plan", "--workspace", str(self.workspace), "--request", REQUEST]
            )
        self.assertEqual(0, code)
        printed = "".join(call.args[0] for call in stdout.write.call_args_list)
        self.assertTrue(json.loads(printed)["ok"])


ROTATE = "rotate-test"


class RotationTests(Workspace):
    """A13 review H1: a canonical generation rotation by a re-owned identity."""

    def setUp(self) -> None:
        super().setUp()
        self.flow(*FLOW, "activate")  # canonical, generation 1, no owner token
        self.stores = {
            key: layout.store_file(self.memory_root, key)
            for key in (*migrate.CORE, *migrate.RUNTIME)
        }
        # Every runtime store exists, so each one is re-stamped.
        MemoryCapacity(self.memory_root / "memory.sqlite3", 1).reconcile()
        self.assertTrue(all(path.exists() for path in self.stores.values()))

    def identity(self) -> dict:
        return store_state.load(layout.identity_path(self.workspace))

    def confirm(self) -> str:
        identity = self.identity()
        return migrate.confirm_value(identity)

    def rotate(self, command: str, confirm: str | None = None, **options) -> dict:
        options.setdefault("drain_seconds", 0)
        options.setdefault("reason", "A13 rotation rehearsal")
        value = {} if confirm is None else {migrate.CONFIRM_ENV: confirm}
        with mock.patch.dict(os.environ, value):
            return migrate.execute(command, self.workspace, ROTATE, **options)

    def files(self) -> dict[str, str]:
        """The memory root without its empty lock helpers."""
        return {
            k: v for k, v in tree(self.memory_root).items() if not k.endswith(".lock")
        }

    def generations(self) -> dict:
        return {
            key: layout.store_meta(path).get("generation")
            for key, path in self.stores.items()
        }

    def test_rotation_moves_every_store_to_the_next_generation(self) -> None:
        events = rows(self.stores["sessions"], "SELECT * FROM events")
        receipt = self.rotate("rotate-prepare", self.confirm())
        self.assertTrue(receipt["ok"], receipt)
        self.assertEqual(("fenced", 1, 2), (
            receipt["state"], receipt["generation"], receipt["new_generation"]
        ))  # fmt: skip
        for command in ("rotate-restamp", "verify-only", "activate"):
            receipt = self.rotate(command)
            self.assertTrue(receipt["ok"], receipt)
        identity = self.identity()
        self.assertEqual(("active", 2, "2.0.0"), (
            identity["state"], identity["generation"], identity["contract_version"]
        ))  # fmt: skip
        self.assertEqual({key: "2" for key in self.stores}, self.generations())
        self.assertEqual(events, rows(self.stores["sessions"], "SELECT * FROM events"))
        # The outbox pending at the fence moves with the owner; nothing else.
        self.assertEqual(
            [("c2", "pending", 2)],
            rows(self.stores["analysis"],
                 "SELECT candidate_id, state, generation FROM promotions"),
        )  # fmt: skip
        folder = migrate.migration_dir(self.workspace, ROTATE)
        self.assertFalse((folder / "owner.token").exists())
        self.assertFalse((folder / "snapshot").exists())
        journal = json.loads((folder / "journal.json").read_text())
        self.assertEqual("A13 rotation rehearsal", journal["reason"])
        # The new generation writes; the old one and a late Stop are refused.
        self.assertIsNotNone(
            capture.enqueue("UserPromptSubmit", {"session_id": "s9", "prompt": "x"},
                            "claude", self.memory_root, str(self.workspace), 2)
        )  # fmt: skip
        for key in ("sessions", "memory", "capacity", "forecast"):
            with self.subTest(key=key), self.assertRaises(layout.LayoutError) as old:
                layout.admit(self.memory_root, key, "write", generation=1)
            self.assertEqual("STALE_GENERATION", old.exception.code)
        with self.assertRaises(layout.LayoutError) as late:
            capture.enqueue("Stop", {"session_id": "s1"}, "claude",
                            self.memory_root, str(self.workspace), 1)  # fmt: skip
        self.assertEqual("STALE_GENERATION", late.exception.code)
        self.assertEqual("MIGRATION_COMPLETE", self.rotate("rollback")["error"])

    def test_rotation_needs_the_bound_confirmation_and_a_reason(self) -> None:
        before = (self.identity(), self.files())
        missing = self.rotate("rotate-prepare")
        self.assertEqual("CONFIRM_REQUIRED", missing["error"])
        self.assertEqual(self.confirm(), missing["confirm"])
        stale = self.confirm().replace(":1:", ":0:")
        self.assertEqual(
            "CONFIRM_REQUIRED", self.rotate("rotate-prepare", stale)["error"]
        )
        self.assertEqual(
            "REASON_REQUIRED",
            self.rotate("rotate-prepare", self.confirm(), reason="")["error"],
        )
        self.assertEqual(before, (self.identity(), self.files()))
        self.assertFalse(migrate.migration_dir(self.workspace, ROTATE).exists())

    def test_rotation_refuses_a_layout_that_is_not_canonical_and_active(self) -> None:
        path = layout.identity_path(self.workspace)
        active = self.identity()
        for name, identity in (
            ("legacy", {**active, "contract_version": "1.0.0"}),
            ("fenced", {**active, "state": "fenced"}),
        ):
            with self.subTest(case=name):
                store_state.save(path, identity)
                receipt = self.rotate("rotate-prepare", migrate.confirm_value(identity))
                self.assertEqual("STATE_DISALLOWED", receipt["error"], receipt)
                self.assertEqual(identity, self.identity())
        store_state.save(path, active)

    def test_a_crash_between_restamps_resumes_to_one_generation(self) -> None:
        self.assertTrue(self.rotate("rotate-prepare", self.confirm())["ok"])
        real, calls = migrate._restamp_store, []

        def crash_on_second(*arguments):
            calls.append(1)
            if len(calls) == 2:
                raise OSError("crash between re-stamps")
            return real(*arguments)

        with mock.patch.object(migrate, "_restamp_store", crash_on_second):
            self.assertEqual("STEP_FAILED", self.rotate("rotate-restamp")["error"])
        generations = self.generations()
        self.assertEqual({"1", "2"}, set(generations.values()), generations)
        self.assertEqual("fenced", self.identity()["state"])
        self.assertEqual("RESUME_REQUIRED", self.rotate("rotate-restamp")["error"])
        self.assertTrue(self.rotate("rotate-restamp", resume=True)["ok"])
        self.assertEqual({key: "2" for key in self.stores}, self.generations())
        for command in ("verify-only", "activate"):
            self.assertTrue(self.rotate(command)["ok"])
        self.assertEqual(("active", 2), (
            self.identity()["state"], self.identity()["generation"]
        ))  # fmt: skip

    def test_a_failure_before_activate_rolls_back_fenced_then_resumes(self) -> None:
        # D16: the restored copy is checked in `fenced`; the old admission is not
        # reactivated, the owner resumes at a chosen generation (review item 0).
        identity, before = self.identity(), self.files()
        self.assertTrue(self.rotate("rotate-prepare", self.confirm())["ok"])
        self.assertTrue(self.rotate("rotate-restamp")["ok"])
        with mock.patch.object(
            migrate, "_representative", return_value={"read": "failed"}
        ):
            self.assertEqual("VERIFY_MISMATCH", self.rotate("verify-only")["error"])
        self.assertEqual(
            "STATE_DISALLOWED", self.rotate("activate", resume=True)["error"]
        )
        receipt = self.rotate("rollback")
        self.assertTrue(receipt["ok"], receipt)
        restored = self.identity()
        self.assertEqual(("fenced", 1), (restored["state"], restored["generation"]))
        keep = ("workspace_id", "contract_version", "started_at")
        self.assertEqual({k: identity[k] for k in keep}, {k: restored[k] for k in keep})
        self.assertNotEqual(identity["control"]["owner"], restored["control"]["owner"])
        del before["identity.json"]
        after = self.files()
        del after["identity.json"]
        self.assertEqual(before, after)
        with self.assertRaises(layout.LayoutError):  # no writer resumes on its own
            capture.enqueue("UserPromptSubmit", {"session_id": "s9", "prompt": "x"},
                            "claude", self.memory_root, str(self.workspace), 1)  # fmt: skip
        # The audit stays: reason, the owner before the claim, both generations.
        folder = migrate.migration_dir(self.workspace, ROTATE)
        journal = json.loads((folder / "journal.json").read_text())
        self.assertEqual("A13 rotation rehearsal", journal["reason"])
        self.assertEqual(identity["control"]["owner"],
                         journal["original"]["control"]["owner"])  # fmt: skip
        self.assertIn("rolled_back_at", journal)
        # The owner resumes at the generation the stores carry, once confirmed.
        self.assertEqual(
            "CONFIRM_REQUIRED", self.rotate("rotate-resume", generation=1)["error"]
        )
        wrong = migrate.confirm_value({**restored, "generation": 2})
        self.assertEqual(
            "STALE_GENERATION",
            self.rotate("rotate-resume", wrong, generation=2)["error"],
        )
        confirm = migrate.confirm_value(restored)
        receipt = self.rotate("rotate-resume", confirm, generation=1)
        self.assertTrue(receipt["ok"], receipt)
        self.assertEqual(("active", 1), (
            self.identity()["state"], self.identity()["generation"]
        ))  # fmt: skip
        self.assertFalse((folder / "owner.token").exists())
        self.assertFalse((folder / "snapshot").exists())
        self.assertIsNotNone(
            capture.enqueue("UserPromptSubmit", {"session_id": "s9", "prompt": "x"},
                            "claude", self.memory_root, str(self.workspace), 1)
        )  # fmt: skip
        self.assertEqual("MIGRATION_COMPLETE", self.rotate("rollback")["error"])

    def test_rollback_after_publishing_active_is_refused_and_activate_resumes(self):
        # Review M-1: a crash between the active identity and the token removal.
        self.assertTrue(self.rotate("rotate-prepare", self.confirm())["ok"])
        for command in ("rotate-restamp", "verify-only"):
            self.assertTrue(self.rotate(command)["ok"])
        real = migrate._publish_identity

        def published_then_crashed(*arguments):
            real(*arguments)
            raise OSError("crash after publishing")

        with mock.patch.object(migrate, "_publish_identity", published_then_crashed):
            self.assertEqual("STEP_FAILED", self.rotate("activate")["error"])
        self.assertEqual(("active", 2), (
            self.identity()["state"], self.identity()["generation"]
        ))  # fmt: skip
        receipt = self.rotate("rollback")
        self.assertEqual("STATE_DISALLOWED", receipt["error"], receipt)
        self.assertEqual({key: "2" for key in self.stores}, self.generations())
        self.assertTrue(self.rotate("activate", resume=True)["ok"])
        folder = migrate.migration_dir(self.workspace, ROTATE)
        self.assertFalse((folder / "owner.token").exists())
        self.assertEqual("MIGRATION_COMPLETE", self.rotate("rollback")["error"])

    def test_a_second_rotation_moves_to_the_generation_after(self) -> None:
        for request, generation in ((ROTATE, 2), ("rotate-again", 3)):
            confirm = self.confirm()
            with mock.patch.dict(os.environ, {migrate.CONFIRM_ENV: confirm}):
                for command in ("rotate-prepare", "rotate-restamp", "verify-only",
                                "activate"):  # fmt: skip
                    receipt = migrate.execute(
                        command, self.workspace, request, drain_seconds=0,
                        reason="second rotation",
                    )  # fmt: skip
                    self.assertTrue(receipt["ok"], receipt)
            self.assertEqual(("active", generation), (
                self.identity()["state"], self.identity()["generation"]
            ))  # fmt: skip
        self.assertEqual({key: "3" for key in self.stores}, self.generations())
        with self.assertRaises(layout.LayoutError) as old:
            layout.admit(self.memory_root, "sessions", "write", generation=2)
        self.assertEqual("STALE_GENERATION", old.exception.code)

    def test_a_dispatch_run_admitted_before_the_rotation_is_refused_after(self):
        # Review M-2: the lease store keeps its run's admission.
        directory = layout.path(self.memory_root, "dispatch")
        leases = work_dispatch.Leases(directory)  # a run admitted at generation 1
        self.assertIsNotNone(leases.acquire(["path:a"], "run:a", 0.001))
        time.sleep(0.01)
        for command in ("rotate-prepare", "rotate-restamp", "verify-only", "activate"):
            confirm = self.confirm() if command == "rotate-prepare" else None
            self.assertTrue(self.rotate(command, confirm)["ok"])
        with self.assertRaises(layout.LayoutError) as stale:
            leases.acquire(["path:b"], "run:a", 60)
        self.assertEqual("STALE_GENERATION", stale.exception.code)
        self.assertIsNotNone(
            work_dispatch.Leases(directory).acquire(["path:b"], "new", 1)
        )

    def test_rotation_waits_for_unexpired_leases_and_pending_capacity(self) -> None:
        directory = layout.path(self.memory_root, "dispatch")
        before = self.identity()
        self.assertIsNotNone(
            work_dispatch.Leases(directory).acquire(["path:a"], "run:a", 600)
        )
        receipt = self.rotate("rotate-prepare", self.confirm())
        self.assertEqual("BUSY", receipt["error"], receipt)
        self.assertIn("lease", receipt["detail"])
        self.assertEqual(before, self.identity())
        work_dispatch.Leases(directory).release_run("run")
        connection = sqlite3.connect(self.stores["capacity"])
        connection.execute(
            "INSERT INTO operations (request_key, fingerprint, reserved_bytes, state)"
            " VALUES ('pending-op', 'f', 1, 'pending')"
        )
        connection.commit()
        connection.close()
        receipt = self.rotate("rotate-prepare", self.confirm())
        self.assertEqual("BUSY", receipt["error"], receipt)
        self.assertIn("capacity", receipt["detail"])
        self.assertEqual(before, self.identity())

    def test_the_folder_lock_is_held_before_the_claim(self) -> None:
        # Review L-4.
        real, seen = store_state.update, []
        lock = migrate.migration_dir(self.workspace, ROTATE) / "lock"

        def update(*arguments):
            seen.append(lock.exists())
            return real(*arguments)

        with mock.patch.object(migrate.store_state, "update", update):
            self.assertTrue(self.rotate("rotate-prepare", self.confirm())["ok"])
        self.assertEqual([True], seen)

    def test_a_store_that_changes_during_its_snapshot_is_refused(self) -> None:
        # Review L-1: the snapshot is consistent and flushed.
        real, synced = migrate._copy, []
        memory_store = self.stores["memory"]

        def copy_then_write(source, target, data=None):
            real(source, target, data)
            if source == memory_store:
                with open(source, "ab") as stream:
                    stream.write(bytes(4096))  # a writer that ignores the lock

        with mock.patch.object(migrate, "_copy", copy_then_write):
            receipt = self.rotate("rotate-prepare", self.confirm())
        self.assertEqual("BUSY", receipt["error"], receipt)
        os.truncate(memory_store, memory_store.stat().st_size - 4096)
        real_fsync = os.fsync

        def fsync(descriptor):
            synced.append(os.readlink(f"/proc/self/fd/{descriptor}"))
            return real_fsync(descriptor)

        with mock.patch.object(migrate.os, "fsync", fsync):
            self.assertTrue(self.rotate("rotate-prepare", resume=True)["ok"])
        self.assertTrue(any("/snapshot/" in path for path in synced), synced)

    def test_a_crash_inside_a_restamp_transaction_resumes_or_rolls_back(self):
        # Review L-2: a hot journal left by a killed re-stamp.
        script = (
            "import os, sqlite3, sys\n"
            "c = sqlite3.connect(sys.argv[1], isolation_level=None)\n"
            "c.execute('PRAGMA cache_size=1')\n"
            "c.execute('BEGIN IMMEDIATE')\n"
            "c.execute(\"UPDATE store_meta SET value='9' WHERE key='generation'\")\n"
            "c.execute('CREATE TABLE spill AS SELECT zeroblob(65536) AS b')\n"
            "os._exit(0)\n"
        )

        def crash_inside(m, key, path):
            subprocess.run([sys.executable, "-c", script, str(path)], check=True)
            raise OSError("killed inside the transaction")

        for finish in ("resume", "rollback"):
            with self.subTest(finish=finish):
                request = f"crash-{finish}"

                def run(command, request=request, **options):
                    return migrate.execute(
                        command, self.workspace, request, drain_seconds=0,
                        reason="crash", **options,
                    )  # fmt: skip

                with mock.patch.dict(os.environ, {migrate.CONFIRM_ENV: self.confirm()}):
                    self.assertTrue(run("rotate-prepare")["ok"])
                with mock.patch.object(migrate, "_restamp_store", crash_inside):
                    self.assertEqual("STEP_FAILED", run("rotate-restamp")["error"])
                hot = [p for p in self.stores.values()
                       if os.path.lexists(f"{p}-journal")]  # fmt: skip
                self.assertTrue(hot)
                if finish == "resume":
                    receipt = run("rotate-restamp", resume=True)
                    self.assertTrue(receipt["ok"], receipt)
                    self.assertEqual({k: "2" for k in self.stores}, self.generations())
                    for command in ("verify-only", "activate"):
                        self.assertTrue(run(command)["ok"])
                else:
                    receipt = run("rollback")
                    self.assertTrue(receipt["ok"], receipt)
                    self.assertFalse(
                        [p for p in self.stores.values()
                         if os.path.lexists(f"{p}-journal")]
                    )  # fmt: skip
                    self.assertEqual({k: "2" for k in self.stores}, self.generations())

    def test_restamp_tolerates_an_analysis_store_without_promotions(self) -> None:
        # Review L-3.
        connection = sqlite3.connect(self.stores["analysis"])
        connection.execute("DROP TABLE promotions")
        connection.commit()
        connection.close()
        self.assertTrue(self.rotate("rotate-prepare", self.confirm())["ok"])
        receipt = self.rotate("rotate-restamp")
        self.assertTrue(receipt["ok"], receipt)

    def test_migration_steps_refuse_a_rotation_and_the_reverse(self) -> None:
        self.assertTrue(self.rotate("rotate-prepare", self.confirm())["ok"])
        self.assertEqual("STATE_DISALLOWED", self.rotate("convert")["error"])
        self.assertEqual("STATE_DISALLOWED", self.rotate("cleanup")["error"])

    # X5: `--reset-empty` starts the next generation with empty purpose stores.

    def ready_for_reset(self) -> None:
        """Settle the outbox; add forecast rows, a rotated log and a cancel mark."""
        connection = sqlite3.connect(self.stores["analysis"])
        connection.execute("UPDATE promotions SET state='promoted'")
        connection.commit()
        connection.close()
        connection = sqlite3.connect(self.stores["forecast"])
        connection.execute(
            "INSERT INTO forecasts (task_ref, revision, task_type, unit, time_basis,"
            " p30, p50, p80, forecasted_at) VALUES ('t1', 1, 'code', 'minutes',"
            " 'active', 1, 2, 3, '2026-12-01T00:00:00+00:00')"
        )
        connection.execute(
            "INSERT INTO outcomes (task_ref, status, started_at, finished_at,"
            " observed_at) VALUES ('t1', 'done', '2026-12-01T00:00:00+00:00',"
            " '2026-12-01T01:00:00+00:00', '2026-12-01T01:00:00+00:00')"
        )
        connection.commit()
        connection.close()
        log = layout.path(self.memory_root, "degraded_log")
        log.with_name(log.name + ".1").write_text("2026-11-01T00:00:00 old\n")
        (layout.path(self.memory_root, "dispatch") / "cancel").touch()

    def reset_confirm(self) -> str:
        return migrate.confirm_value(self.identity(), empty=True)

    def reset(self, confirm: str | None = None, generation=2, **options) -> dict:
        return self.rotate(
            "rotate-prepare",
            confirm or self.reset_confirm(),
            reset_empty=True,
            generation=generation,
            **options,
        )

    def counts(self) -> dict:
        return {
            f"{key}.{table}": rows(self.stores[key], f"SELECT count(*) FROM {table}")[
                0
            ][0]
            for key, tables in RESET_CONTENT.items()
            for table in tables
        }

    def kept(self) -> dict:
        """What a reset keeps byte-equal: bindings but the generation, schema."""
        return {
            key: (
                rows(path, "SELECT * FROM store_meta WHERE key<>'generation'"
                     " ORDER BY key"),
                sorted(rows(path, "SELECT type, name, tbl_name, sql FROM sqlite_master"),
                       key=repr),
                rows(path, "PRAGMA user_version"),
            )
            for key, path in self.stores.items()
        }  # fmt: skip

    def test_reset_empty_leaves_zero_content_and_keeps_identity_cutoff_and_schema(
        self,
    ) -> None:
        self.ready_for_reset()
        before, kept = self.identity(), self.kept()
        self.assertTrue(all(self.counts()[k] for k in ("memory.revisions",
                        "sessions.events", "analysis.runs", "forecast.forecasts")))  # fmt: skip
        sessions, analysis_store = self.stores["sessions"], self.stores["analysis"]
        markers = (
            rows(sessions, "SELECT seq FROM ingest"),
            rows(
                sessions, "SELECT value FROM capture_meta WHERE key='verified_through'"
            ),
            rows(analysis_store, "SELECT token FROM lease"),
        )
        argv = ["rotate-prepare", "--workspace", str(self.workspace), "--request",
                ROTATE, "--reason", "P17 empty generation", "--reset-empty",
                "--generation", "2", "--drain-seconds", "0"]  # fmt: skip
        output = io.StringIO()
        with (
            mock.patch.dict(os.environ, {migrate.CONFIRM_ENV: self.reset_confirm()}),
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(0, migrate.main(argv), output.getvalue())
        folder = migrate.migration_dir(self.workspace, ROTATE)
        journal = json.loads((folder / "journal.json").read_text())
        self.assertIs(True, journal["reset_empty"])
        for command in ("rotate-restamp", "verify-only", "activate"):
            receipt = self.rotate(command)
            self.assertTrue(receipt["ok"], receipt)
        self.assertEqual({k: 0 for k in self.counts()}, self.counts())
        self.assertEqual(kept, self.kept())
        self.assertEqual({key: "2" for key in self.stores}, self.generations())
        self.assertEqual(markers, (
            rows(sessions, "SELECT seq FROM ingest"),
            rows(sessions, "SELECT value FROM capture_meta WHERE key='verified_through'"),
            rows(analysis_store, "SELECT token FROM lease"),
        ))  # fmt: skip
        self.assertEqual(
            [(json.loads((folder / "journal.json").read_text())["activated_cutoff"],)],
            rows(sessions, "SELECT value FROM capture_meta WHERE key='source_cutoff'"),
        )
        for gone in ("logs/degraded.log", "logs/degraded.log.1",
                     "runtime/analysis-status.json", "runtime/dispatch/cancel",
                     "runtime/dispatch/runs/r1"):  # fmt: skip
            self.assertFalse((self.memory_root / gone).exists(), gone)
        identity = self.identity()
        self.assertEqual(
            ("active", 2, before["workspace_id"], before["contract_version"]),
            (identity["state"], identity["generation"], identity["workspace_id"],
             identity["contract_version"]),
        )  # fmt: skip
        self.assertFalse((folder / "snapshot").exists())

    def test_reset_empty_needs_its_own_confirmation_and_the_planned_generation(
        self,
    ) -> None:
        self.ready_for_reset()
        before = (self.identity(), self.files())
        plain = self.reset(self.confirm())
        self.assertEqual("CONFIRM_REQUIRED", plain["error"], plain)
        self.assertEqual(self.reset_confirm(), plain["confirm"])
        for generation in (3, 1, None):
            with self.subTest(generation=generation):
                receipt = self.reset(generation=generation)
                self.assertEqual("STALE_GENERATION", receipt["error"], receipt)
        # A reset confirmation never starts a plain rotation either.
        receipt = self.rotate("rotate-prepare", self.reset_confirm())
        self.assertEqual("CONFIRM_REQUIRED", receipt["error"], receipt)
        self.assertEqual(before, (self.identity(), self.files()))
        self.assertFalse(migrate.migration_dir(self.workspace, ROTATE).exists())
        # A claimed plain rotation cannot gain the flag later, nor any other step.
        self.assertTrue(self.rotate("rotate-prepare", self.confirm())["ok"])
        resumed = self.reset(resume=True)
        self.assertEqual("STATE_DISALLOWED", resumed["error"], resumed)
        restamp = self.rotate("rotate-restamp", reset_empty=True)
        self.assertEqual("STATE_DISALLOWED", restamp["error"], restamp)
        self.assertEqual(before[1]["memory.sqlite3"], self.files()["memory.sqlite3"])

    def test_reset_empty_refuses_a_pending_promotion_a_live_run_and_an_unknown_file(
        self,
    ) -> None:
        from scripts.lib.ops.environment_admission import process_identity

        self.ready_for_reset()
        dispatch = layout.path(self.memory_root, "dispatch")

        def promotion(state):
            connection = sqlite3.connect(self.stores["analysis"])
            connection.execute("UPDATE promotions SET state=?", (state,))
            connection.commit()
            connection.close()

        def write(path, text=""):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

        live = json.dumps(process_identity())
        cases = (
            ("promotion", "BUSY", lambda: promotion("pending"),
             lambda: promotion("promoted")),
            ("process", "BUSY", lambda: write(dispatch / "runs/r2/w.process.json"),
             lambda: shutil.rmtree(dispatch / "runs/r2")),
            ("dispatcher", "BUSY", lambda: write(dispatch / "runs/r3/dispatcher.json",
                                                 live),
             lambda: shutil.rmtree(dispatch / "runs/r3")),
            ("worktree", "BUSY", lambda: (dispatch / "runs/r4/wt/u1").mkdir(
                parents=True), lambda: shutil.rmtree(dispatch / "runs/r4")),
            ("native", "BUSY", lambda: (dispatch / "native/k1").mkdir(parents=True),
             lambda: shutil.rmtree(dispatch / "native")),
            ("unknown", "TARGET_COLLISION",
             lambda: write(self.memory_root / "stray.txt"),
             lambda: (self.memory_root / "stray.txt").unlink()),
        )  # fmt: skip
        for name, code, make, undo in cases:
            with self.subTest(case=name):
                make()
                before = (self.identity(), self.files())
                receipt = self.reset()
                after = (self.identity(), self.files())
                undo()
                self.assertEqual(code, receipt["error"], receipt)
                self.assertEqual(before, after)
                self.assertFalse(migrate.migration_dir(self.workspace, ROTATE).exists())

    def test_reset_empty_restamp_refuses_unless_fenced(self) -> None:
        self.ready_for_reset()
        self.assertTrue(self.reset()["ok"])
        folder = migrate.migration_dir(self.workspace, ROTATE)
        token = (folder / "owner.token").read_text().strip()
        grant = store_state.VerifyGrant(
            "a" * 64, "by-hand", ("read",), "2099-01-01T00:00:00+00:00"
        )
        store_state.save(
            layout.identity_path(self.workspace),
            store_state.transition(self.identity(), "verify_only", token,
                                   migrate.now(), generation=1, verify=grant),
        )  # fmt: skip
        before = self.files()
        receipt = self.rotate("rotate-restamp")
        self.assertEqual("STATE_DISALLOWED", receipt["error"], receipt)
        self.assertEqual(before, self.files())
        self.assertEqual({key: "1" for key in self.stores}, self.generations())

    def test_a_crash_inside_an_emptying_transaction_rolls_back_or_resumes(self):
        # The emptying and the stamp share one transaction per store: a process
        # killed just before COMMIT leaves a hot journal and nothing applied.
        script = (
            "import os, sqlite3, sys\n"
            "sys.path.insert(0, os.getcwd())\n"
            "from pathlib import Path\n"
            "from scripts.operations import memory_layout_migrate as migrate\n"
            "real = sqlite3.connect\n"
            "class Dying:\n"
            "    def __init__(self, c):\n"
            "        self.c = c\n"
            "        c.execute('PRAGMA cache_size=1')\n"
            "    def execute(self, sql, *a):\n"
            "        if sql == 'COMMIT':\n"
            "            os._exit(0)\n"
            "        return self.c.execute(sql, *a)\n"
            "    def __getattr__(self, name):\n"
            "        return getattr(self.c, name)\n"
            "sqlite3.connect = lambda *a, **k: Dying(real(*a, **k))\n"
            "m = migrate.Migration(Path(sys.argv[1]), sys.argv[2])\n"
            "migrate._restamp_store(m, sys.argv[3], Path(sys.argv[4]))\n"
        )
        real = migrate._restamp_store
        for finish in ("resume", "rollback"):
            with self.subTest(finish=finish):
                self.ready_for_reset()
                request = f"crash-{finish}"
                generation = self.identity()["generation"]
                before = self.files()

                def run(command, request=request, **options):
                    return migrate.execute(
                        command, self.workspace, request, drain_seconds=0,
                        reason="crash", **options,
                    )  # fmt: skip

                def crash_inside(m, key, path, request=request):
                    if key != "forecast":
                        return real(m, key, path)
                    subprocess.run(
                        [sys.executable, "-c", script, str(self.workspace),
                         request, key, str(path)],
                        check=True, cwd=migrate.ROOT,
                    )  # fmt: skip
                    raise OSError("killed inside the emptying transaction")

                confirm = migrate.confirm_value(self.identity(), empty=True)
                with mock.patch.dict(os.environ, {migrate.CONFIRM_ENV: confirm}):
                    receipt = run(
                        "rotate-prepare", reset_empty=True, generation=generation + 1
                    )
                    self.assertTrue(receipt["ok"], receipt)
                with mock.patch.object(migrate, "_restamp_store", crash_inside):
                    self.assertEqual("STEP_FAILED", run("rotate-restamp")["error"])
                forecast = self.stores["forecast"]
                self.assertTrue(os.path.lexists(f"{forecast}-journal"))
                if finish == "resume":
                    receipt = run("rotate-restamp", resume=True)
                    self.assertTrue(receipt["ok"], receipt)
                    self.assertEqual({k: 0 for k in self.counts()}, self.counts())
                    for command in ("verify-only", "activate"):
                        receipt = run(command)
                        self.assertTrue(receipt["ok"], receipt)
                else:
                    receipt = run("rollback")
                    self.assertTrue(receipt["ok"], receipt)
                    after = self.files()
                    del before["identity.json"], after["identity.json"]
                    self.assertEqual(before, after)
                    self.assertEqual(1, self.counts()["forecast.forecasts"])

    def test_rollback_after_reset_empty_restores_every_byte_and_moved_file(self):
        self.ready_for_reset()
        identity, before = self.identity(), self.files()
        self.assertTrue(self.reset()["ok"])
        for command in ("rotate-restamp", "verify-only"):
            receipt = self.rotate(command)
            self.assertTrue(receipt["ok"], receipt)
        self.assertFalse((self.memory_root / "runtime/dispatch/runs/r1").exists())
        receipt = self.rotate("rollback")
        self.assertTrue(receipt["ok"], receipt)
        restored = self.identity()
        self.assertEqual(("fenced", 1), (restored["state"], restored["generation"]))
        self.assertEqual(identity["workspace_id"], restored["workspace_id"])
        after = self.files()
        del before["identity.json"], after["identity.json"]
        self.assertEqual(before, after)

    def test_activate_refuses_content_written_after_the_reset(self) -> None:
        self.ready_for_reset()
        self.assertTrue(self.reset()["ok"])
        self.assertTrue(self.rotate("rotate-restamp")["ok"])
        token = "ab" * 32
        with mock.patch.object(migrate.secrets, "token_hex", return_value=token):
            receipt = self.rotate("verify-only")
        self.assertTrue(receipt["ok"], receipt)
        # A check run against the real store under the verification token.
        with mock.patch.dict(os.environ, {"HY_HOME_VERIFY_TOKEN": token}):
            capture.enqueue("UserPromptSubmit", {"session_id": "v1", "prompt": "x"},
                            "claude", self.memory_root, str(self.workspace), 2)  # fmt: skip
        receipt = self.rotate("activate")
        self.assertEqual("VERIFY_MISMATCH", receipt["error"], receipt)
        self.assertEqual(1, receipt["counts"]["sessions.events"], receipt)
        self.assertEqual(1, self.counts()["sessions.events"])
        self.assertNotEqual("active", self.identity()["state"])

    def test_activate_tolerates_only_gate_refusals_logged_after_the_fence(self):
        # Provisional owner default: a hook the fence refused logs a
        # `gate_refused` line; only those, stamped after the fence, may stay.
        self.ready_for_reset()
        self.assertTrue(self.reset()["ok"])
        for command in ("rotate-restamp", "verify-only"):
            self.assertTrue(self.rotate(command)["ok"])
        log = layout.path(self.memory_root, "degraded_log")
        refused = f"{migrate.now()} {capture.GATE_REFUSED} claude Stop STATE_FENCED\n"
        for name, line in (
            ("failure", f"{migrate.now()} claude Stop OSError\n"),
            ("old_refusal",
             f"2026-01-01T00:00:00+00:00 {capture.GATE_REFUSED} claude Stop X\n"),
            ("untimed", f"{capture.GATE_REFUSED} claude Stop X\n"),
        ):  # fmt: skip
            with self.subTest(case=name):
                log.write_text(refused + line)
                receipt = self.rotate("activate", resume=True)
                self.assertEqual("VERIFY_MISMATCH", receipt["error"], receipt)
                self.assertEqual(refused + line, log.read_text())
        log.write_text(refused)
        receipt = self.rotate("activate", resume=True)
        self.assertTrue(receipt["ok"], receipt)
        # Moved out with the snapshot: the new analysis never reads them.
        self.assertFalse(log.exists())
        self.assertEqual(([], 0, None), analysis.failures(self.memory_root, 0, None))

    def test_a_forecast_store_can_be_emptied_and_stays_append_only(self) -> None:
        self.ready_for_reset()
        self.assertTrue(self.reset()["ok"])
        for command in ("rotate-restamp", "verify-only", "activate"):
            self.assertTrue(self.rotate(command)["ok"])
        connection = sqlite3.connect(self.stores["forecast"])
        try:
            connection.execute(
                "INSERT INTO forecasts (task_ref, revision, task_type, unit,"
                " time_basis, p30, p50, p80, forecasted_at) VALUES ('t2', 1,"
                " 'code', 'minutes', 'active', 1, 2, 3, '2026-12-17T00:00:00+00:00')"
            )
            for statement in ("UPDATE forecasts SET p50=9", "DELETE FROM forecasts"):
                with (
                    self.subTest(statement=statement),
                    self.assertRaisesRegex(sqlite3.DatabaseError, "append-only"),
                ):
                    connection.execute(statement)
        finally:
            connection.close()

    # Review H1/M3: fenced hooks keep logging, and every move survives a crash.

    def fenced_hook(self) -> None:
        """What a hook the fence refused does: one gate-refused log line."""
        capture._degraded(
            self.memory_root, f"{capture.GATE_REFUSED} claude Stop STATE_FENCED"
        )

    def failing_rename(self, call: int):
        """`os.rename` that fails on its `call`-th use, like a killed process."""
        real, calls = os.rename, []

        def rename(*arguments):
            calls.append(1)
            if len(calls) == call:
                raise OSError("killed between two moves")
            return real(*arguments)

        return mock.patch.object(migrate.os, "rename", rename)

    def test_a_stale_rotated_log_a_fenced_hook_drops_still_rolls_back(self):
        # Scenario B: the hook unlinks a stale `.1` the reset was to move.
        self.ready_for_reset()
        log = layout.path(self.memory_root, "degraded_log")
        log.with_name(log.name + ".1").write_text(
            "2026-01-01T00:00:00+00:00 an old failure\n"
        )
        before = self.files()
        self.assertTrue(self.reset()["ok"])
        self.fenced_hook()
        for command in ("rotate-restamp", "verify-only", "rollback"):
            receipt = self.rotate(command)
            self.assertTrue(receipt["ok"], receipt)
        after = self.files()
        del before["identity.json"], after["identity.json"]
        self.assertEqual(before, after)

    def test_a_fenced_hook_rotating_a_full_log_does_not_block_activate(self):
        # Scenario A: the hook rotates a log near 64 KiB into a new `.1`.
        self.ready_for_reset()
        log = layout.path(self.memory_root, "degraded_log")
        log.with_name(log.name + ".1").unlink()
        with open(log, "a") as stream:
            stream.write("x" * (capture.DEGRADED_LOG_BYTES - log.stat().st_size - 8))
            stream.write("\n")
        self.assertTrue(self.reset()["ok"])
        self.fenced_hook()
        for command in ("rotate-restamp", "verify-only", "activate"):
            receipt = self.rotate(command)
            self.assertTrue(receipt["ok"], receipt)
        self.assertFalse(log.exists())
        self.assertFalse(log.with_name(log.name + ".1").exists())

    def test_a_crash_between_moves_resumes_and_rolls_back_every_byte(self):
        self.ready_for_reset()
        before = self.files()
        with self.failing_rename(2):
            receipt = self.reset()
        self.assertEqual("STEP_FAILED", receipt["error"], receipt)
        self.assertTrue(self.reset(resume=True)["ok"])
        for command in ("rotate-restamp", "verify-only"):
            self.assertTrue(self.rotate(command)["ok"])
        with self.failing_rename(2):
            self.assertEqual("STEP_FAILED", self.rotate("rollback")["error"])
        receipt = self.rotate("rollback")
        self.assertTrue(receipt["ok"], receipt)
        after = self.files()
        del before["identity.json"], after["identity.json"]
        self.assertEqual(before, after)

    def test_a_crash_before_the_publish_resumes_over_a_new_hook_log(self):
        self.ready_for_reset()
        self.assertTrue(self.reset()["ok"])
        with mock.patch.object(
            migrate, "_publish_identity", side_effect=OSError("killed")
        ):
            self.assertEqual("STEP_FAILED", self.rotate("rotate-restamp")["error"])
        self.fenced_hook()  # recreates the log the reset moved
        receipt = self.rotate("rotate-restamp", resume=True)
        self.assertTrue(receipt["ok"], receipt)
        for command in ("verify-only", "activate"):
            receipt = self.rotate(command)
            self.assertTrue(receipt["ok"], receipt)
        self.assertFalse(layout.path(self.memory_root, "degraded_log").exists())

    # Review M1/M2: activate closes the verify window before it counts.

    def verified(self) -> str:
        """Reset, restamp and verify-only; returns the external verify token."""
        self.ready_for_reset()
        self.assertTrue(self.reset()["ok"])
        self.assertTrue(self.rotate("rotate-restamp")["ok"])
        token = "ab" * 32
        with mock.patch.object(migrate.secrets, "token_hex", return_value=token):
            receipt = self.rotate("verify-only")
        self.assertTrue(receipt["ok"], receipt)
        return token

    def test_activate_revokes_the_verify_grant_before_it_counts(self) -> None:
        token, real, late = self.verified(), migrate._left, []

        def count_then_write(m):
            counts = real(m)
            try:
                with mock.patch.dict(os.environ, {"HY_HOME_VERIFY_TOKEN": token}):
                    capture.enqueue("UserPromptSubmit",
                                    {"session_id": "late", "prompt": "x"}, "claude",
                                    self.memory_root, str(self.workspace), 2)  # fmt: skip
                late.append("landed")
            except layout.LayoutError as error:
                late.append(error.code)
            return counts

        with mock.patch.object(migrate, "_left", count_then_write):
            receipt = self.rotate("activate")
        self.assertTrue(receipt["ok"], receipt)
        self.assertEqual(1, len(late))
        self.assertNotEqual("landed", late[0])
        self.assertEqual(0, self.counts()["sessions.events"])

    def test_activate_stamps_the_source_cutoff_it_checks(self) -> None:
        self.verified()
        later = int(time.time()) + 3600
        with mock.patch.object(migrate.time, "time", return_value=later):
            receipt = self.rotate("activate")
        self.assertTrue(receipt["ok"], receipt)
        self.assertEqual(
            [(later,)],
            rows(self.stores["sessions"],
                 "SELECT value FROM capture_meta WHERE key='source_cutoff'"),
        )  # fmt: skip

    # Review L1/L5.

    def foreign_event(self) -> None:
        connection = sqlite3.connect(self.stores["sessions"])
        connection.execute(
            "UPDATE events SET workspace_id='/elsewhere'"
            " WHERE rowid=(SELECT min(rowid) FROM events)"
        )
        connection.commit()
        connection.close()

    def test_reset_empty_refuses_foreign_events_before_and_after_the_fence(self):
        self.ready_for_reset()
        self.foreign_event()
        before = (self.identity(), self.files())
        receipt = self.reset()
        self.assertEqual("WORKSPACE_MISMATCH", receipt["error"], receipt)
        self.assertEqual(before, (self.identity(), self.files()))
        self.assertFalse(migrate.migration_dir(self.workspace, ROTATE).exists())
        connection = sqlite3.connect(self.stores["sessions"])
        connection.execute(f"UPDATE events SET workspace_id='{self.workspace}'")
        connection.commit()
        connection.close()
        real = migrate._fence

        def fence_then_write(*arguments):
            identity = real(*arguments)
            self.foreign_event()  # a writer admitted before the fence
            return identity

        with mock.patch.object(migrate, "_fence", fence_then_write):
            receipt = self.reset()
        self.assertEqual("WORKSPACE_MISMATCH", receipt["error"], receipt)
        self.assertEqual("fenced", self.identity()["state"])

    def test_activate_counts_an_unknown_entry(self) -> None:
        self.verified()
        stray = self.memory_root / "stray.txt"
        stray.write_text("left by hand")
        receipt = self.rotate("activate")
        self.assertEqual("VERIFY_MISMATCH", receipt["error"], receipt)
        self.assertEqual(["stray.txt"], receipt["counts"]["unknown"])
        self.assertTrue(stray.exists())


RESET_CONTENT = {
    "memory": ("revisions", "provenance", "conflicts"),
    "sessions": ("events", "sessions", "rekeyed"),
    "analysis": ("runs", "candidates", "promotions"),
    "capacity": ("operations", "allocations"),
    "forecast": ("forecasts", "outcomes"),
    "dispatch": ("leases",),
}


if __name__ == "__main__":
    unittest.main()
