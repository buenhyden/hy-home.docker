"""Capture event identity: occurrence, not event kind or body (synthetic only)."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.lib.hooks import antigravity_hook as adapter
from scripts.lib.hooks import session_capture as capture
from scripts.lib.ops import memory_layout, store_state

ROOT = Path(__file__).resolve().parents[3]

# The version 4 tables, as the code before occurrence identity created them.
V4_EVENTS = (
    "CREATE TABLE events (event_id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL,"
    " provider TEXT NOT NULL, provider_version TEXT, session_id TEXT NOT NULL,"
    " sequence INTEGER NOT NULL, event_kind TEXT NOT NULL, origin TEXT NOT NULL,"
    " source_ref TEXT, occurred_at TEXT NOT NULL, captured_at TEXT NOT NULL,"
    " transcript_path TEXT, transcript_offset INTEGER, prompt TEXT,"
    " prompt_digest TEXT, redactions INTEGER NOT NULL DEFAULT 0, ingest_seq"
    " INTEGER, response TEXT, content_state TEXT, tool_name TEXT, tool_result"
    " TEXT, event_marker TEXT)"
)
V4_SESSIONS = (
    "CREATE TABLE sessions (provider TEXT NOT NULL, session_id TEXT NOT NULL,"
    " transcript_path TEXT, inode INTEGER, offset INTEGER NOT NULL DEFAULT 0,"
    " head_digest TEXT, completeness TEXT NOT NULL, reason TEXT, unsupported"
    " INTEGER NOT NULL DEFAULT 0, recovered INTEGER NOT NULL DEFAULT 0,"
    " last_reconciled TEXT, PRIMARY KEY (provider, session_id))"
)


class OccurrenceIdentityTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.directory = self.base / ".workspace-capture"
        self.transcript = self.base / "s1.jsonl"

    def start(self, size: int | None, **fields) -> str | None:
        payload = {"session_id": "s1", "source": "resume", **fields}
        if size is not None:
            self.transcript.write_bytes(b"x" * size)
            payload["transcript_path"] = str(self.transcript)
        return capture.enqueue(
            "SessionStart", payload, "claude", self.directory, "workspace"
        )

    def rows(self) -> list[dict]:
        connection = capture.connect(self.directory)
        try:
            return [dict(r) for r in connection.execute("SELECT * FROM events")]
        finally:
            connection.close()

    def test_two_resumes_at_different_offsets_are_two_rows(self) -> None:
        first, second = self.start(4), self.start(8)
        self.assertNotEqual(first, second)
        self.assertEqual(2, len(self.rows()))

    def test_a_retransmitted_occurrence_is_one_row(self) -> None:
        self.assertEqual(self.start(4), self.start(4))
        (row,) = self.rows()
        self.assertEqual("SessionStart", row["event_kind"])
        self.assertTrue(row["occurrence_id"].startswith("transcript:"))
        self.assertNotIn("resume", row["occurrence_id"])

    def test_identical_bodies_of_different_occurrences_are_two_rows(self) -> None:
        body = {"prompt": "same text"}
        ids = {
            capture.enqueue(
                "UserPromptSubmit",
                {"session_id": "s1", "turn_id": turn, **body},
                "codex",
                self.directory,
                "workspace",
            )
            for turn in ("t1", "t2")
        }
        self.assertEqual(2, len(ids))
        self.assertEqual(2, len(self.rows()))

    def test_the_id_binds_workspace_provider_session_and_kind(self) -> None:
        key = capture.occurrence_key
        base = ("w", "claude", "s1", "SessionStart", "native:x")
        self.assertEqual(key(*base), key(*base))
        for index, other in enumerate(("w2", "codex", "s2", "Stop", "native:y")):
            changed = list(base)
            changed[index] = other
            self.assertNotEqual(key(*base), key(*changed))
        # The pre-v5 namespace never collides with the current one.
        self.assertNotEqual(
            key(*base), capture.event_key("claude", "s1", "SessionStart", "native:x")
        )

    def test_without_any_occurrence_a_bounded_receipt_absorbs_a_retry(self) -> None:
        first = self.start(None)
        self.assertEqual(first, self.start(None))  # an identical retransmission
        (row,) = self.rows()
        self.assertTrue(row["occurrence_id"].startswith("receipt:"))
        later = capture.dt.datetime.now(capture.dt.UTC) + capture.dt.timedelta(
            seconds=capture.RECEIPT_SECONDS + 1
        )
        with mock.patch.object(capture, "_utcnow", return_value=later):
            self.assertNotEqual(first, self.start(None))  # a new occurrence
        self.assertEqual(2, len(self.rows()))

    def test_the_receipt_digest_leaves_after_its_window(self) -> None:
        self.start(None)
        later = capture.dt.datetime.now(capture.dt.UTC) + capture.dt.timedelta(
            seconds=capture.RECEIPT_SECONDS + 1
        )
        connection = capture.connect(self.directory)
        with mock.patch.object(capture, "_utcnow", return_value=later):
            capture._prune(connection)
        connection.close()
        (row,) = self.rows()
        self.assertIsNone(row["ingress_receipt"])
        self.assertIsNone(row["content_state"])  # a metadata row stays as it was

    def test_stored_v4_rows_keep_their_ids_and_new_ones_do_not_collide(self) -> None:
        self.directory.mkdir()
        path = memory_layout.path(self.directory, "sessions")
        old = sqlite3.connect(path)
        old.execute(V4_EVENTS)
        for statement in capture.SCHEMA[1:]:
            if "provider_surface" not in statement:
                old.execute(statement)
        old.execute(V4_SESSIONS)
        old_id = capture.event_key("claude", "s1", "SessionStart", "resume")
        old.execute(
            "INSERT INTO events (event_id, workspace_id, provider, session_id,"
            " sequence, event_kind, origin, occurred_at, captured_at, ingest_seq,"
            " event_marker) VALUES (?, 'workspace', 'gemini', 's1', 1,"
            " 'SessionStart', 'hook', ?, ?, 1, 'resume')",
            (old_id, capture.now(), capture.now()),
        )
        old.execute("UPDATE ingest SET seq=1")
        old.execute("UPDATE capture_meta SET value=1")
        old.execute("PRAGMA user_version = 4")
        old.commit()
        old.close()
        self.start(4)
        rows = {r["event_id"]: r for r in self.rows()}
        self.assertEqual(2, len(rows))
        legacy = rows[old_id]
        # An ambiguous `gemini` row is kept as written, never re-tagged.
        self.assertEqual("gemini", legacy["provider"])
        self.assertIsNone(legacy["occurrence_id"])
        self.assertEqual(capture.SCHEMA_VERSION, self.version(path))

    def test_a_current_prompt_id_is_never_rekeyed(self) -> None:
        capture.enqueue(
            "UserPromptSubmit",
            {"session_id": "s1", "turn_id": "t1", "prompt": "text"},
            "codex",
            self.directory,
            "workspace",
        )
        connection = capture.connect(self.directory)
        connection.execute("UPDATE capture_meta SET value=0")  # force a recheck
        connection.close()
        self.rows()
        self.assertEqual({}, capture.rekeys(self.directory))

    def version(self, path: Path) -> int:
        connection = sqlite3.connect(path)
        try:
            return connection.execute("PRAGMA user_version").fetchone()[0]
        finally:
            connection.close()


def antigravity(event: str, paths: list[str], **fields) -> dict:
    """A recorded-shape native payload (AGY004 field names), never a real one."""
    return {
        "conversationId": "c0ffee00-0000-4000-8000-000000000002",
        "workspacePaths": paths,
        "transcriptPath": "/nonexistent/agy-transcript.jsonl",
        "modelName": "fixture-model",
        "lastUserInput": "please do the fixture thing",
        "hookEventName": event,
        "cwd": str(ROOT),
        **fields,
    }


def tool_call(paths: list[str], call_id: str = "toolu_9") -> dict:
    call = {"id": call_id, "name": "read_file", "args": {"AbsolutePath": "README.md"}}
    return antigravity("PreToolUse", paths, toolCall=call)


class AntigravityEnvelopeTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.directory = self.base / ".workspace-capture"

    def envelope(self, payload: dict) -> dict:
        return adapter.to_envelope(payload["hookEventName"], json.dumps(payload))

    def test_fields_are_mapped_and_the_workspace_is_matched_not_first(self) -> None:
        other = str(self.base)
        envelope = self.envelope(tool_call([other, str(ROOT)]))
        self.assertEqual(str(ROOT.resolve()), envelope["workspace_root"])
        self.assertEqual("c0ffee00-0000-4000-8000-000000000002", envelope["session_id"])
        self.assertEqual("toolu_9", envelope["tool_use_id"])
        self.assertEqual("fixture-model", envelope["model"])
        self.assertEqual("PreToolUse", envelope["native_event"])
        self.assertEqual("please do the fixture thing", envelope["last_user_input"])
        self.assertIsNone(envelope["provider_surface"])
        self.assertIsNone(self.envelope(tool_call([other]))["workspace_root"])

    def store(self, payload: dict) -> str | None:
        return capture.enqueue(
            payload["hookEventName"],
            self.envelope(payload),
            "antigravity",
            self.directory,
            "workspace",
        )

    def test_a_tool_call_is_captured_as_metadata_with_unobserved_fields(self) -> None:
        first = self.store(tool_call([str(ROOT)]))
        self.assertEqual(first, self.store(tool_call([str(ROOT)])))  # retransmitted
        self.assertNotEqual(first, self.store(tool_call([str(ROOT)], "toolu_10")))
        connection = capture.connect(self.directory)
        try:
            row = dict(
                connection.execute(
                    "SELECT * FROM events WHERE event_id=?", (first,)
                ).fetchone()
            )
        finally:
            connection.close()
        self.assertEqual(
            ("antigravity", "PreToolUse", "PreToolUse", "Read", "native:toolu_9"),
            (
                row["provider"],
                row["event_kind"],
                row["native_kind"],
                row["tool_name"],
                row["occurrence_id"],
            ),
        )
        self.assertEqual("fixture-model", row["model_name"])
        self.assertIsNone(row["provider_version"])  # a model is not a version
        self.assertIsNone(row["provider_surface"])
        self.assertIsNone(row["prompt"])
        self.assertNotIn("fixture thing", json.dumps(row))  # lastUserInput unkept
        self.assertNotIn("README", json.dumps(row))  # no tool arguments
        observed = json.loads(row["field_observations"])
        self.assertEqual(set(capture.OBSERVED_FIELDS), set(observed))
        for name in ("agent_id", "exit_code", "outcome", "provider_surface"):
            self.assertEqual("unobserved", observed[name]["status"])
        self.assertEqual("observed", observed["model_name"]["status"])

    def test_another_workspace_and_unregistered_events_are_not_captured(self):
        self.assertIsNone(self.store(tool_call([str(self.base)])))
        self.assertIsNone(
            capture.enqueue(
                "PreToolUse",
                {"session_id": "s1", "tool_use_id": "t"},
                "claude",
                self.directory,
                "workspace",
            )
        )
        self.assertFalse((memory_layout.path(self.directory, "sessions")).exists())

    def test_the_dispatcher_delivers_session_start_to_capture(self) -> None:
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HY_HOME_HOOK_PROVIDER": "antigravity",
            "XDG_STATE_HOME": str(self.base / "state"),
            "HY_HOME_CAPTURE_DIR": str(self.directory),
        }
        subprocess.run(
            ["bash", str(ROOT / "scripts/hooks/agent-event-hook.sh"), "SessionStart"],
            input=json.dumps(antigravity("SessionStart", [str(ROOT)])),
            capture_output=True,
            text=True,
            cwd=ROOT,
            env=env,
            timeout=60,
            check=True,
        )
        status = capture.status(self.directory)
        self.assertEqual(1, status["events"])
        self.assertEqual("antigravity", status["sessions"][0]["provider"])

    def test_a_workspace_path_of_another_checkout_is_not_this_workspace(self):
        # The payload cwd's Git root is listed, but this hook runs for ROOT.
        other = self.base / "other"
        subprocess.run(["git", "init", "-q", str(other)], check=True, timeout=30)
        payload = {**tool_call([str(other)]), "cwd": str(other)}
        envelope = adapter.to_envelope("PreToolUse", json.dumps(payload), ROOT)
        self.assertIsNone(envelope["workspace_root"])
        mine = adapter.to_envelope(
            "PreToolUse", json.dumps(tool_call([str(ROOT)])), ROOT
        )
        self.assertEqual(str(ROOT.resolve()), mine["workspace_root"])


class HookEntryTests(unittest.TestCase):
    """The real hook path: `agent-event-hook.sh` -> `session_capture hook`."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.directory = self.base / ".workspace-capture"
        self.transcript = self.base / "s1.jsonl"

    def dispatch(self, provider: str, event: str, payload: dict, cwd=ROOT) -> str:
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HY_HOME_HOOK_PROVIDER": provider,
            "XDG_STATE_HOME": str(self.base / "state"),
            "HY_HOME_CAPTURE_DIR": str(self.directory),
            "AGENT_ALLOW_UNCOMMITTED_STOP": "1",
        }
        return subprocess.run(
            ["bash", str(ROOT / "scripts/hooks/agent-event-hook.sh"), event],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=cwd,
            env=env,
            timeout=60,
            check=True,
        ).stdout

    def resume(self, size: int) -> None:
        self.transcript.write_bytes(b"x" * size)
        self.dispatch(
            "claude",
            "SessionStart",
            {
                "session_id": "s1",
                "source": "resume",
                "transcript_path": str(self.transcript),
            },
        )

    def events(self) -> list[dict]:
        path = memory_layout.path(self.directory, "sessions")
        if not path.exists():
            return []
        source = sqlite3.connect(path)
        source.row_factory = sqlite3.Row
        try:
            return [dict(row) for row in source.execute("SELECT * FROM events")]
        finally:
            source.close()

    def test_resumes_at_offsets_4_and_8_are_two_rows_and_a_resend_is_none(self):
        self.resume(4)
        self.resume(8)
        self.assertEqual(2, len(self.events()))
        self.resume(8)  # the same occurrence again
        rows = self.events()
        self.assertEqual(2, len(rows))
        self.assertEqual({"SessionStart"}, {row["event_kind"] for row in rows})

    def test_identical_bodies_of_two_occurrences_are_two_rows(self) -> None:
        for turn in ("t1", "t2", "t2"):
            self.dispatch(
                "codex",
                "UserPromptSubmit",
                {"session_id": "s1", "turn_id": turn, "prompt": "same text"},
            )
        self.assertEqual(2, len(self.events()))

    def fence(self, state: str) -> None:
        root = self.directory
        root.mkdir(mode=0o700, exist_ok=True)
        identity = {
            **store_state.new_identity(
                "ws-1", "2.0.0", "owner", "2026-12-14T00:00:00+00:00"
            ),
            "state": state,
            "generation": 1,
        }
        store_state.save(root / "identity.json", identity)

    def test_a_late_stop_after_the_fence_writes_nothing(self) -> None:
        self.directory = memory_layout.memory_root(self.base)
        self.fence("active")
        stamp_sessions(self.directory)
        stop = {"session_id": "s1", "last_assistant_message": "done"}
        self.dispatch("claude", "Stop", stop)
        self.assertEqual(1, len(self.events()))
        self.fence("fenced")
        self.dispatch("claude", "Stop", {**stop, "turn_id": "late"})
        self.dispatch("claude", "SessionStart", {"session_id": "s1", "turn_id": "x"})
        self.assertEqual(1, len(self.events()))
        report = capture.status(self.directory)
        # A gate refusal is not a capture failure.
        self.assertEqual(0, report["capture_failures"])
        self.assertEqual(2, report["gate_refusals"])
        self.assertIn("WRITE_FENCED", report["last_gate_refusal"])

    def test_status_never_creates_a_missing_store(self) -> None:
        missing = self.base / "missing"
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HY_HOME_CAPTURE_DIR": str(missing),
        }
        subprocess.run(
            ["python3", "-m", "scripts.lib.hooks.session_capture", "status"],
            capture_output=True,
            text=True,
            cwd=ROOT,
            env=env,
            timeout=60,
            check=True,
        )
        self.assertFalse(missing.exists())

    def test_the_hook_resolves_its_checkout_without_the_process_cwd(self) -> None:
        # A hook process started outside any checkout still runs this
        # checkout's handlers, not the accidental working directory.
        outside = self.base / "outside"
        outside.mkdir()
        call = {
            "id": "toolu_1",
            "name": "read_file",
            "args": {"AbsolutePath": "README.md"},
        }
        payload = {
            **antigravity("PreToolUse", [str(ROOT)], toolCall=call),
            "transcriptPath": str(self.transcript),
        }
        result = json.loads(
            self.dispatch("antigravity", "PreToolUse", payload, outside)
        )
        self.assertEqual({"decision": "allow"}, result)


def stamp_sessions(root: Path) -> None:
    """A canonical sessions store bound to the fixture identity."""
    path = root / "sessions.sqlite3"
    os.close(os.open(path, os.O_WRONLY | os.O_CREAT, 0o600))
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE store_meta (key TEXT PRIMARY KEY, value TEXT)")
    connection.executemany(
        "INSERT INTO store_meta VALUES (?, ?)",
        (
            ("purpose", "session-capture"),
            ("workspace_id", "ws-1"),
            ("generation", "1"),
            ("contract_version", "2.0.0"),
            ("storage_revision", "1"),
        ),
    )
    connection.commit()
    connection.close()


if __name__ == "__main__":
    unittest.main()
