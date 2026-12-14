"""Session analysis runs on temporary capture stores only."""

from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.lib.hooks import session_capture as capture
from scripts.lib.ops import memory_layout
from scripts.operations import session_analysis as analysis


class AnalysisTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name) / ".workspace-capture"

    def prompt(self, text: str, session: str, when: str | None = None) -> None:
        capture.enqueue(
            "UserPromptSubmit",
            {"session_id": session, "prompt": text, "turn_id": f"{session}-{when}"},
            "claude",
            self.directory,
            "workspace",
        )
        if when:
            connection = capture.connect(self.directory)
            connection.execute(
                "UPDATE events SET captured_at=? WHERE event_id=(SELECT event_id"
                " FROM events ORDER BY rowid DESC LIMIT 1)",
                (when,),
            )
            connection.close()

    def repeated(self, sessions=("s1", "s2", "s3"), when=None) -> None:
        for session in sessions:
            self.prompt("please rerun the gate checks", session, when)

    def run_once(self) -> dict:
        return analysis.run(self.directory, "manual")

    def repeats(self, everything=False) -> list[dict]:
        found = analysis.candidates(self.directory, everything)
        return [c for c in found if c["rule"] == "repeated-prompt"]

    def status(self) -> dict:
        return json.loads(
            (memory_layout.path(self.directory, "analysis_status")).read_text()
        )

    def test_a_run_links_candidates_to_events_and_repeats_as_a_no_op(self):
        self.repeated()
        result = self.run_once()
        self.assertEqual("complete", result["state"], result)
        (found,) = self.repeats()
        self.assertEqual(3, found["frequency"])
        self.assertEqual(3, len(found["source_event_ids"]))
        self.assertEqual("pending", found["decision"])
        again = self.run_once()
        self.assertEqual("no new captured events", again["reason"])
        self.assertEqual(3, self.repeats()[0]["frequency"])

    def test_a_held_lease_skips_a_duplicate_run(self):
        connection = analysis.connect(self.directory)
        analysis.acquire(connection, "other:1")
        connection.close()
        self.repeated()
        self.assertEqual("skipped", self.run_once()["state"])
        self.assertEqual([], analysis.candidates(self.directory, True))

    def test_a_replaced_lease_fences_the_commit(self):
        self.repeated()
        original = analysis.aggregate

        def steal(*args):
            other = analysis.connect(self.directory)
            other.execute("UPDATE lease SET token = token + 1")
            other.close()
            return original(*args)

        with mock.patch.object(analysis, "aggregate", steal):
            with self.assertRaises(analysis.Fenced):
                self.run_once()
        self.assertEqual([], analysis.candidates(self.directory, True))
        self.assertEqual("fenced", self.status()["state"])

    def test_cancellation_and_failure_release_the_lease_and_report(self):
        self.repeated()
        for error, state in (
            (KeyboardInterrupt, "cancelled"),
            (RuntimeError, "failed"),
        ):
            with self.subTest(state=state):
                with mock.patch.object(analysis, "aggregate", side_effect=error):
                    with self.assertRaises(error):
                        self.run_once()
                self.assertEqual(state, self.status()["state"])
        self.assertEqual("complete", self.run_once()["state"])

    def test_a_missed_window_is_caught_up_once(self):
        for day, session in zip((15, 16, 17), ("s1", "s2", "s3"), strict=True):
            when = dt.datetime(2026, 11, day, tzinfo=dt.UTC)
            self.repeated((session,), when.isoformat(timespec="seconds"))
        result = self.run_once()
        self.assertEqual(3, result["events"])
        self.repeated(("s4",))
        later = self.run_once()
        self.assertEqual(1, later["events"])
        self.assertEqual(result["cursor_end"], later["cursor_start"])

    def test_a_late_event_in_the_same_second_is_analysed_once(self):
        when = "2026-11-20T00:00:00+00:00"
        self.repeated(("s1", "s2"), when)
        self.run_once()
        self.repeated(("s3",), when)  # captured after the run, same second
        self.assertEqual(1, self.run_once()["events"])
        self.assertEqual(3, self.repeats()[0]["frequency"])

    def test_provenance_accumulates_and_a_redelivery_counts_once(self):
        self.repeated()
        self.run_once()
        first = set(self.repeats()[0]["source_event_ids"])
        self.repeated(("s4", "s5", "s6"))
        self.run_once()
        (found,) = self.repeats()
        self.assertLess(first, set(found["source_event_ids"]))
        self.assertEqual(6, found["frequency"])
        store = analysis.connect(self.directory)
        store.execute("DELETE FROM runs")  # the cursor was lost: redeliver all
        store.close()
        self.run_once()
        self.assertEqual(6, self.repeats()[0]["frequency"])

    def test_a_bounded_run_reports_its_backlog_and_the_next_continues(self):
        self.repeated()
        with mock.patch.object(analysis, "MAX_EVENTS", 2):
            first = self.run_once()
            second = self.run_once()
        self.assertEqual((2, 1), (first["events"], first["backlog"]))
        self.assertEqual((1, 0), (second["events"], second["backlog"]))
        self.assertEqual(3, self.repeats()[0]["frequency"])

    def test_captured_text_and_candidates_expire(self):
        def days(count):
            return analysis.stamp(analysis.now() - dt.timedelta(days=count))

        def age(column, count):
            store = analysis.connect(self.directory)
            store.execute(f"UPDATE candidates SET {column}=?", (days(count),))
            store.close()

        self.repeated()
        self.run_once()
        age("pattern_expires_at", 1)
        self.run_once()
        (found,) = self.repeats()
        self.assertIsNone(found["pattern"])
        analysis.decide(self.directory, found["candidate_id"], "rejected", "owner")
        age("decided_at", analysis.CLOSED_CANDIDATE_DAYS + 1)
        self.run_once()
        self.assertEqual([], self.repeats(everything=True))
        self.repeated(("s7", "s8", "s9"))
        self.run_once()
        age("created_at", analysis.CANDIDATE_DAYS + 1)
        self.run_once()
        self.assertEqual([], self.repeats(everything=True))

    def test_a_failure_line_is_counted_once_across_runs_and_rotation(self):
        log = self.directory / "degraded.log"
        self.directory.mkdir()
        log.write_text(f"{analysis.stamp(analysis.now())} claude Stop OSError\n")
        self.prompt("first prompt", "a")
        self.run_once()
        self.prompt("second prompt", "b")
        self.run_once()
        log.write_text(f"{analysis.stamp(analysis.now())} codex Stop OSError\n")
        self.prompt("third prompt", "c")
        self.run_once()  # a rotated log restarts from its first line
        counts = {
            c["pattern"]: c["frequency"]
            for c in analysis.candidates(self.directory, True)
            if c["rule"] == "capture-failure"
        }
        self.assertEqual({"claude Stop OSError": 1, "codex Stop OSError": 1}, counts)

    def test_a_decided_candidate_keeps_its_decision(self):
        self.repeated()
        self.run_once()
        (found,) = self.repeats()
        analysis.decide(self.directory, found["candidate_id"], "rejected", "owner")
        self.repeated(("s4", "s5", "s6"))
        self.run_once()
        (kept,) = self.repeats(everything=True)
        self.assertEqual(("rejected", 3), (kept["decision"], kept["frequency"]))
        with self.assertRaises(LookupError):
            analysis.decide(self.directory, found["candidate_id"], "accepted", "owner")

    def test_an_accepted_candidate_links_to_its_task_then_its_effect(self):
        self.repeated()
        self.run_once()
        (found,) = self.repeats()
        cid = found["candidate_id"]
        task, check = "SPEC-0212-TSK-0111", "Observe GREEN"
        with self.assertRaises(LookupError):  # not reviewed yet
            analysis.link(self.directory, cid, task, check)
        analysis.decide(self.directory, cid, "accepted", "owner")
        with self.assertRaises(ValueError):
            analysis.link(self.directory, cid, "free text owner", check)
        with self.assertRaises(LookupError):  # no Task yet
            analysis.effect(self.directory, cid, "improved", 3)
        analysis.link(self.directory, cid, task, check)
        (row,) = self.repeats(everything=True)
        self.assertIsNone(row["effect"])  # unobserved stays null, not zero
        for result, sample in (("improved", 0), ("better", 2), ("improved", True)):
            with self.assertRaises(ValueError):
                analysis.effect(self.directory, cid, result, sample)
        analysis.effect(self.directory, cid, "unchanged", 4)
        (row,) = self.repeats(everything=True)
        self.assertEqual(
            (task, check, "unchanged", 4),
            (row["task_ref"], row["check_ref"], row["effect"], row["effect_sample"]),
        )
        self.assertTrue(row["effect_at"])

    def test_a_task_link_or_pending_outbox_never_extends_the_30_day_limit(self):
        # C04 (D-03): a decided candidate leaves 30 days after its decision and
        # any candidate 90 days after its creation, linked or not, with a
        # pending promotion or not.
        self.repeated()
        self.run_once()
        (found,) = self.repeats()
        cid = found["candidate_id"]
        analysis.decide(self.directory, cid, "accepted", "owner")
        analysis.link(self.directory, cid, "SPEC-0212-TSK-0111", "Observe GREEN")
        store = analysis.connect(self.directory)

        def aged(created, decided):
            now = analysis.now()
            store.execute(
                "UPDATE candidates SET created_at=?, decided_at=?",
                (analysis.stamp(now - dt.timedelta(days=created)),
                 analysis.stamp(now - dt.timedelta(days=decided))),
            )  # fmt: skip

        aged(45, 38)  # linked, promotion still pending, decided 38 days ago
        self.run_once()
        self.assertEqual([], self.repeats(everything=True))
        self.assertEqual(
            0, store.execute("SELECT count(*) FROM promotions").fetchone()[0]
        )
        store.close()

    def test_a_120_day_pending_promotion_is_never_retried(self):
        memory, connection, writer = self.memory_store()
        intent = self.accepted()
        store = analysis.connect(self.directory)
        now = analysis.now()
        store.execute(
            "UPDATE candidates SET created_at=?, decided_at=?",
            (analysis.stamp(now - dt.timedelta(days=200)),
             analysis.stamp(now - dt.timedelta(days=120))),
        )  # fmt: skip
        store.close()
        # The retry applies the same expiry first, so nothing is written.
        result = analysis.promote(self.directory, writer)
        self.assertEqual([], result["promoted"] + result["pending"])
        self.assertEqual([], memory.history(connection, intent["memory_id"], 10))
        with self.assertRaises(LookupError):
            analysis.effect(self.directory, intent["candidate_id"], "improved", 3)

    def test_the_daily_run_expires_old_dispatch_runs(self):
        old = self.directory / "dispatch" / "runs" / "20260801T000000-abcdef"
        old.mkdir(parents=True)
        (old / "report.json").write_text("{}")
        then = analysis.now().timestamp() - 100 * 86400
        os.utime(old / "report.json", (then, then))
        self.prompt("first prompt", "a")
        self.run_once()
        self.assertFalse(old.exists())

    def test_capture_gaps_and_failures_become_candidates(self):
        self.prompt("one prompt only", "gap")
        capture.reconcile(self.directory)  # no transcript path: unavailable
        stamp = analysis.stamp(analysis.now() + dt.timedelta(seconds=-1))
        (self.directory / "degraded.log").write_text(f"{stamp} claude Stop OSError\n")
        self.run_once()
        rules = {c["rule"]: c for c in analysis.candidates(self.directory, False)}
        self.assertIn("claude: no transcript path", rules["capture-gap"]["pattern"])
        self.assertEqual(1, rules["capture-failure"]["frequency"])

    def test_an_unreconciled_session_is_named_as_such(self):
        self.prompt("waiting for reconcile", "fresh")
        self.run_once()
        gaps = [
            c
            for c in analysis.candidates(self.directory, False)
            if c["rule"] == "capture-gap"
        ]
        self.assertEqual(["claude: not yet reconciled"], [c["pattern"] for c in gaps])

    def memory_store(self):
        from scripts.lib.ops.memory_capacity import MemoryCapacity
        from scripts.operations import agent_memory as memory

        path = self.directory.parent / ".workspace-memory" / "memory.sqlite3"
        MemoryCapacity(path).reconcile()
        connection = memory.connect(path)
        self.addCleanup(connection.close)

        def writer(request):
            return memory.put(
                connection,
                expected_revision=0,
                workspace_id="test",
                tier="long-term",
                kind="experience",
                review_state="candidate",
                **request,
            )

        return memory, connection, writer

    def accepted(self) -> dict:
        self.repeated()
        self.run_once()
        (found,) = self.repeats()
        analysis.decide(self.directory, found["candidate_id"], "accepted", "owner")
        (intent,) = self.outbox()
        return intent

    def outbox(self) -> list[dict]:
        connection = analysis.connect(self.directory)
        try:
            return [
                {**dict(r), **json.loads(r["request"])}
                for r in connection.execute("SELECT * FROM promotions")
            ]
        finally:
            connection.close()

    def interrupted(self, writer) -> None:
        with mock.patch.object(analysis, "_receipt", side_effect=OSError):
            with self.assertRaises(OSError):
                analysis.promote(self.directory, writer)
        self.assertEqual("pending", self.outbox()[0]["state"])

    def test_an_accepted_candidate_promotes_once_without_session_text(self):
        memory, connection, writer = self.memory_store()
        intent = self.accepted()
        self.assertEqual("pending", intent["state"])
        result = analysis.promote(self.directory, writer)
        self.assertEqual([intent["candidate_id"]], result["promoted"])
        record = memory.get(connection, intent["memory_id"])
        self.assertEqual("candidate", record["provenance"]["review_state"])
        self.assertNotIn("please rerun", record["body"])
        (events,) = [r for r in record["source_refs"] if r["kind"] == "session-events"]
        self.assertEqual(3, len(events["event_ids"]))
        self.assertIn("content_expires_at", events)
        self.assertEqual([], memory.current_records(connection, None, False))
        self.assertEqual([], analysis.promote(self.directory, writer)["promoted"])
        self.assertEqual(1, len(memory.history(connection, intent["memory_id"], 10)))

    def test_a_retry_after_an_interrupted_receipt_writes_once(self):
        memory, connection, writer = self.memory_store()
        intent = self.accepted()
        self.interrupted(writer)
        self.assertEqual(1, len(analysis.promote(self.directory, writer)["promoted"]))
        self.assertEqual(1, len(memory.history(connection, intent["memory_id"], 10)))

    def test_a_retry_does_not_revive_a_record_erased_before_its_receipt(self):
        memory, connection, writer = self.memory_store()
        intent = self.accepted()
        self.interrupted(writer)
        memory.erase(connection, [intent["memory_id"]])
        analysis.promote(self.directory, writer)
        self.assertIsNone(memory.get(connection, intent["memory_id"]))
        self.assertEqual("promoted", self.outbox()[0]["state"])

    def test_a_refused_memory_write_stays_pending_with_its_reason(self):
        self.accepted()
        refused = mock.Mock(
            returncode=4, stdout="", stderr="MEMORY_CAPACITY_EXCEEDED: store limit\n"
        )
        with mock.patch.object(analysis.subprocess, "run", return_value=refused) as cli:
            result = analysis.promote(self.directory)
        arguments = cli.call_args.args[0]
        self.assertEqual(
            ["put", "session-analysis-"], [arguments[2], arguments[3][:17]]
        )
        self.assertIn("candidate", arguments)
        self.assertNotIn("please rerun", cli.call_args.kwargs["input"])
        (intent,) = self.outbox()
        self.assertEqual(1, len(result["pending"]))
        self.assertEqual(("pending", 1), (intent["state"], intent["attempts"]))
        self.assertIn("MEMORY_CAPACITY_EXCEEDED", intent["last_error"])

    def test_a_changed_review_or_a_rejection_is_not_promoted(self):
        _, _, writer = self.memory_store()
        intent = self.accepted()
        store = analysis.connect(self.directory)
        store.execute("UPDATE candidates SET proposed_change='edited'")
        store.close()
        result = analysis.promote(self.directory, writer)
        self.assertEqual(
            ([], [intent["candidate_id"]]), (result["promoted"], result["stale"])
        )
        self.assertEqual("stale", self.outbox()[0]["state"])
        self.prompt("one gap prompt", "gap")
        capture.reconcile(self.directory)
        self.run_once()
        gap = next(
            c
            for c in analysis.candidates(self.directory, False)
            if c["rule"] == "capture-gap"
        )
        analysis.decide(self.directory, gap["candidate_id"], "rejected", "owner")
        self.assertEqual(1, len(self.outbox()))

    def stop(self, session: str, text: str) -> None:
        capture.enqueue(
            "Stop",
            {"session_id": session, "turn_id": f"{session}-stop",
             "last_assistant_message": text},
            "claude", self.directory, "workspace",
        )  # fmt: skip

    def test_corrections_after_a_response_name_the_corrected_response(self):
        for session in ("c1", "c2", "c3"):
            self.stop(session, "here is the answer")
            self.prompt("아니, that is the wrong file", session)
        self.run_once()
        (found,) = [
            c for c in analysis.candidates(self.directory, False)
            if c["rule"] == "correction"
        ]  # fmt: skip
        self.assertEqual(3, found["frequency"])
        self.assertEqual(6, len(found["source_event_ids"]))  # prompts and replies
        self.assertNotIn("wrong file", found["pattern"])

    def test_expired_provenance_is_named_and_counted_apart(self):
        self.repeated()
        self.run_once()
        connection = capture.connect(self.directory)
        connection.execute(
            "DELETE FROM events WHERE rowid=(SELECT min(rowid) FROM events)"
        )
        connection.close()
        (found,) = self.repeats()
        self.assertEqual(
            (3, 1), (len(found["source_event_ids"]), found["source_expired"])
        )

    def test_a_run_before_the_sequence_cursor_resumes_after_its_window(self):
        self.repeated(when="2026-11-20T00:00:00+00:00")
        store = analysis.connect(self.directory)
        store.execute(
            "INSERT INTO runs (analysis_key, state, window_start, window_end)"
            " VALUES ('old', 'complete', NULL, '2026-11-20T00:00:00+00:00')"
        )
        store.close()
        self.repeated(("s4",))
        result = self.run_once()
        self.assertEqual((3, 4, 1), (result["cursor_start"], result["cursor_end"],
                                     result["events"]))  # fmt: skip

    def test_repeated_tool_failures_become_a_candidate(self):
        for number in range(3):
            capture.enqueue(
                "PostToolUseFailure",
                {"session_id": f"f{number}", "tool_use_id": f"u{number}",
                 "tool_name": "Bash", "error": f"Exit code {number + 1}\nmissing module"},
                "claude", self.directory, "workspace",
            )  # fmt: skip
        self.run_once()
        (found,) = [
            c for c in analysis.candidates(self.directory, False)
            if c["rule"] == "tool-failure"
        ]  # fmt: skip
        self.assertEqual(3, found["frequency"])
        self.assertEqual("Bash: exit code #", found["pattern"])

    def test_an_earlier_acceptance_is_promoted_on_request(self):
        _, _, writer = self.memory_store()
        intent = self.accepted()
        store = analysis.connect(self.directory)
        store.execute("DELETE FROM promotions")  # accepted before the outbox
        store.close()
        self.assertEqual([], analysis.promote(self.directory, writer)["promoted"])
        result = analysis.promote(self.directory, writer, include_earlier=True)
        self.assertEqual([intent["candidate_id"]], result["promoted"])

    def test_a_rekeyed_event_id_is_rewritten_in_candidates_and_outbox(self):
        intent = self.accepted()
        old = intent["source_refs"][1]["event_ids"][0]
        connection = capture.connect(self.directory)
        connection.execute(
            "UPDATE events SET event_id='text-derived' WHERE event_id=?", (old,)
        )
        connection.execute("UPDATE capture_meta SET value=0")
        connection.close()
        store = analysis.connect(self.directory)
        store.execute(
            "UPDATE candidates SET source_event_ids=replace(source_event_ids, ?, 'text-derived')",
            (old,),
        )
        request = json.loads(
            store.execute("SELECT request FROM promotions").fetchone()[0]
        )
        request["source_refs"][1]["event_ids"][0] = "text-derived"
        store.execute(
            "UPDATE promotions SET request=?, review_digest=?",
            (
                json.dumps(request, sort_keys=True),
                analysis.review_digest(
                    store.execute("SELECT * FROM candidates").fetchone()
                ),
            ),
        )
        store.close()
        self.run_once()
        new = capture.rekeys(self.directory) or None
        self.assertIsNone(new)  # the map is cleared after it is applied
        (row,) = self.outbox()
        self.assertNotIn("text-derived", json.dumps(row))
        (found,) = self.repeats(everything=True)
        self.assertNotIn("text-derived", found["source_event_ids"])
        self.assertEqual(0, found["source_expired"])
        _, _, writer = self.memory_store()
        self.assertEqual(1, len(analysis.promote(self.directory, writer)["promoted"]))

    def install(self, units, primary=True):
        with (
            mock.patch.object(analysis.subprocess, "run") as systemctl,
            mock.patch.object(analysis, "primary_checkout", return_value=primary),
        ):
            result = analysis.install_timer(units, self.directory)
        return result, systemctl

    def test_install_writes_a_persistent_daily_timer(self):
        units = self.directory.parent / "units"
        result, systemctl = self.install(units)
        unit = analysis.unit_name()
        timer = (units / f"{unit}.timer").read_text()
        service = (units / f"{unit}.service").read_text()
        self.assertIn("OnCalendar=*-*-* 03:00:00 Asia/Seoul", timer)
        self.assertIn("Persistent=true", timer)
        self.assertIn("run --trigger scheduled", service)
        self.assertNotIn("Restart=", service)
        self.assertEqual(f"{unit}.timer", result["timer"])
        self.assertEqual(2, systemctl.call_count)

    def test_the_timer_is_named_and_bound_to_this_checkout_and_store(self):
        units = self.directory.parent / "units"
        legacy = units / f"{analysis.LEGACY_UNIT}.service"
        units.mkdir()
        legacy.write_text(f"[Service]\nWorkingDirectory={analysis.ROOT}\n")
        (units / f"{analysis.LEGACY_UNIT}.timer").write_text("[Timer]\n")
        _, systemctl = self.install(units)
        unit = analysis.unit_name()
        self.assertIn(analysis.workspace_key(), unit)
        service = (units / f"{unit}.service").read_text()
        self.assertIn(f"WorkingDirectory={analysis.ROOT}", service)
        self.assertIn(f"Environment=HY_HOME_CAPTURE_DIR={self.directory}", service)
        self.assertFalse(legacy.exists())  # this checkout's old fixed name moved
        commands = [call.args[0][2:] for call in systemctl.call_args_list]
        self.assertIn(["disable", "--now", f"{analysis.LEGACY_UNIT}.timer"], commands)

    def test_install_keeps_another_checkouts_unit_and_refuses_a_linked_worktree(self):
        units = self.directory.parent / "units"
        units.mkdir()
        legacy = units / f"{analysis.LEGACY_UNIT}.service"
        legacy.write_text("[Service]\nWorkingDirectory=/elsewhere\n")
        self.install(units)
        self.assertTrue(legacy.exists())
        with self.assertRaises(analysis.SchedulerError):
            self.install(self.directory.parent / "other", primary=False)

    # D04 retention: min(created+90, decided+30, earliest source), every path.
    def set(self, **columns) -> None:
        store = analysis.connect(self.directory)
        try:
            for column, value in columns.items():
                store.execute(f"UPDATE candidates SET {column}=?", (value,))
        finally:
            store.close()

    def at(self, days: float) -> str:
        return analysis.stamp(analysis.now() + dt.timedelta(days=days))

    def test_a_pending_candidate_at_its_source_expiry_is_never_listed_or_decided(
        self,
    ):
        self.repeated()
        self.run_once()
        (found,) = self.repeats()
        self.set(source_expires_at=self.at(0))  # now >= expiry is expired
        self.assertEqual([], self.repeats(everything=True))
        with self.assertRaises(LookupError):
            analysis.decide(self.directory, found["candidate_id"], "accepted", "o")

    def test_an_expired_accepted_candidate_is_never_linked_promoted_or_retried(
        self,
    ):
        memory, connection, writer = self.memory_store()

        def refuse(request):
            raise analysis.PromotionError("exit 2: unavailable")

        intent = self.accepted()
        self.assertEqual(
            [intent["candidate_id"]],
            analysis.promote(self.directory, refuse)["pending"],
        )  # the outbox now holds a retry
        self.set(source_expires_at=self.at(-1))
        cid = intent["candidate_id"]
        with self.assertRaises(LookupError):
            analysis.link(self.directory, cid, "SPEC-0212-TSK-0111", "GREEN")
        with self.assertRaises(LookupError):
            analysis.effect(self.directory, cid, "improved", 3)
        result = analysis.promote(self.directory, writer)
        self.assertEqual([], result["promoted"] + result["pending"])
        self.assertEqual([], self.outbox())
        self.assertEqual([], memory.history(connection, intent["memory_id"], 10))

    def test_the_exact_90_day_boundary_expires_a_pending_candidate(self):
        self.repeated()
        self.run_once()
        self.set(created_at=self.at(-analysis.CANDIDATE_DAYS))
        self.assertEqual([], self.repeats(everything=True))

    def test_accumulating_a_pending_candidate_never_extends_its_expiry(self):
        self.repeated()
        self.run_once()
        soon = self.at(2)
        self.set(pattern_expires_at=soon, source_expires_at=soon)
        self.repeated(("s4", "s5", "s6"))
        self.run_once()
        (found,) = self.repeats()
        self.assertEqual(6, found["frequency"])
        self.assertEqual(
            (soon, soon), (found["pattern_expires_at"], found["source_expires_at"])
        )

    def test_a_new_candidate_inherits_its_earliest_source_expiry(self):
        self.repeated()
        old = analysis.stamp(analysis.now() - dt.timedelta(days=20))
        connection = capture.connect(self.directory)
        connection.execute(
            "UPDATE events SET occurred_at=? WHERE session_id='s1'", (old,)
        )
        connection.close()
        self.run_once()
        (found,) = self.repeats()
        expected = dt.datetime.fromisoformat(old) + dt.timedelta(
            days=capture.METADATA_DAYS
        )
        self.assertEqual(analysis.stamp(expected), found["source_expires_at"])

    def test_content_past_30_days_is_not_read_even_before_a_prune(self):
        self.repeated()
        connection = capture.connect(self.directory)
        connection.execute(
            "UPDATE events SET occurred_at=?",
            (analysis.stamp(analysis.now() - dt.timedelta(days=31)),),
        )
        connection.close()
        batch = analysis.read_capture(self.directory, 0, 100)
        self.assertEqual(3, len(batch["events"]))
        self.assertEqual([], batch["history"])

    # A10: a listing creates nothing; a missing skill is a review candidate.
    def test_listing_candidates_without_a_store_creates_nothing(self):
        self.assertEqual([], analysis.candidates(self.directory, True))
        self.assertFalse(self.directory.exists())

    def test_a_repeatedly_invoked_missing_skill_becomes_a_candidate(self):
        for session in ("s1", "s2", "s3"):
            self.prompt("/deploy-everything now please", session)
            self.prompt("/test-authoring for this change", session)
        self.run_once()
        found = [
            c for c in analysis.candidates(self.directory, False)
            if c["rule"] == "missing-skill"
        ]  # fmt: skip
        self.assertEqual(["skill: deploy-everything"], [c["pattern"] for c in found])
        self.assertEqual(3, found[0]["frequency"])
        self.assertEqual("pending", found[0]["decision"])
        # The name comes from prompt text: it leaves with the content.
        self.assertIsNotNone(found[0]["pattern_expires_at"])
        later = analysis.now() + dt.timedelta(days=capture.CONTENT_DAYS + 1)
        store = analysis.connect(self.directory)
        with mock.patch.object(analysis, "now", return_value=later):
            analysis.expire(store)
        pattern = store.execute(
            "SELECT pattern FROM candidates WHERE rule='missing-skill'"
        ).fetchone()
        store.close()
        self.assertIsNone(pattern[0] if pattern else None)


def _foreign_store(path: Path) -> str:
    """A database another product owns (a Wiki table); returns its digest."""
    import hashlib
    import sqlite3

    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE wiki_docs (id INTEGER PRIMARY KEY, body TEXT)")
    connection.execute("INSERT INTO wiki_docs VALUES (1, 'kept')")
    connection.commit()
    connection.close()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _digest(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


class StorePurposeTests(unittest.TestCase):
    # C04 (D04A): an existing database of another purpose is refused before
    # any pragma, DDL or migration, and its bytes stay unchanged.
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)

    def test_analysis_refuses_a_foreign_database_unchanged(self):
        directory = self.base / ".workspace-capture"
        capture.connect(directory).close()
        path = memory_layout.path(directory, "analysis")
        before = _foreign_store(path)
        with self.assertRaisesRegex(OSError, "STORE_PURPOSE_MISMATCH"):
            analysis.connect(directory)
        self.assertEqual(before, _digest(path))


if __name__ == "__main__":
    unittest.main()
