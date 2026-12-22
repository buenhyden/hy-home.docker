"""Antigravity hook adapter: recorded-shape payloads, never native observation."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar

from scripts.lib.hooks import antigravity_hook as adapter

ROOT = Path(__file__).resolve().parents[3]
EVENT_HOOK = ROOT / "scripts/hooks/agent-event-hook.sh"
ALLOWED_KEYS = {"decision", "reason"}


def native(event: str, **fields: object) -> dict[str, object]:
    """The documented common fields plus event fields (AGY004 example shape)."""
    return {
        "conversationId": "c0ffee00-0000-4000-8000-000000000001",
        "workspacePaths": [str(ROOT)],
        "transcriptPath": "/tmp/transcript.jsonl",
        "artifactDirectoryPath": "/tmp/artifacts",
        "modelName": "gemini-fixture-model",
        "hookEventName": event,
        "cwd": str(ROOT),
        **fields,
    }


def commit(repo: Path) -> None:
    """One empty commit, so `HEAD` names a branch the push guard can read."""
    subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-q",
            "--allow-empty",
            "--no-verify",
            "-m",
            "x",
        ],
        check=True,
        timeout=30,
    )


def tool(name: str, **args: object) -> dict[str, object]:
    return native(
        "PreToolUse", toolCall={"id": "toolu_01", "name": name, "args": args}, stepIdx=3
    )


class EnvelopeTests(unittest.TestCase):
    def test_run_command_maps_to_the_shared_shell_envelope(self) -> None:
        envelope = adapter.to_envelope(
            "PreToolUse",
            json.dumps(
                tool(
                    "run_command",
                    CommandLine="ls",
                    toolSummary="List files",
                    IsDaemon=False,
                    NotificationTimeoutSeconds=30,
                )
            ),
        )
        self.assertEqual("Bash", envelope["tool_name"])
        self.assertEqual({"command": "ls"}, envelope["tool_input"])
        self.assertEqual("toolu_01", envelope["tool_use_id"])
        self.assertEqual(native("x")["conversationId"], envelope["session_id"])

    def test_edit_file_replacement_and_edits_chunks_are_mapped(self) -> None:
        single = adapter.to_envelope(
            "PreToolUse",
            json.dumps(tool("edit_file", Path="a.md", Target="old", Replacement="new")),
        )
        self.assertEqual(
            ("Edit", {"file_path": "a.md", "content": "new"}),
            (single["tool_name"], single["tool_input"]),
        )
        multi = adapter.to_envelope(
            "PreToolUse",
            json.dumps(
                tool(
                    "edit_file",
                    Path="a.md",
                    Edits=[
                        {"Target": "a", "Replacement": "one"},
                        {"Target": "b", "Replacement": "two"},
                    ],
                )
            ),
        )
        self.assertEqual(
            (
                "Edit",
                {
                    "file_path": "a.md",
                    "edits": [{"new_string": "one"}, {"new_string": "two"}],
                },
            ),
            (multi["tool_name"], multi["tool_input"]),
        )

    def test_file_tools_keep_the_written_path(self) -> None:
        envelope = adapter.to_envelope(
            "PreToolUse",
            json.dumps(tool("write_file", TargetFile="a.md", CodeContent="x")),
        )
        self.assertEqual(
            ("Write", {"file_path": "a.md", "content": "x"}),
            (envelope["tool_name"], envelope["tool_input"]),
        )
        unknown = adapter.to_envelope(
            "PreToolUse", json.dumps(tool("edit_file", Target="a.md"))
        )
        # No recognised path: the shared parser refuses an edit without target.
        self.assertEqual(("Edit", {}), (unknown["tool_name"], unknown["tool_input"]))

    def test_the_native_path_key_names_the_written_file(self) -> None:
        # agy 1.5.30 names a write target `Path` (2026-12-15).
        envelope = adapter.to_envelope(
            "PreToolUse",
            json.dumps(tool("write_file", Path="a.md", Content="x")),
        )
        self.assertEqual(
            ("Write", {"file_path": "a.md", "content": "x"}),
            (envelope["tool_name"], envelope["tool_input"]),
        )
        with self.assertRaises(adapter.NativePayloadError):
            adapter.to_envelope(
                "PreToolUse",
                json.dumps(tool("write_file", Path="a.md", TargetFile="b.md")),
            )

    def test_multi_replace_keeps_every_chunk(self) -> None:
        envelope = adapter.to_envelope(
            "PreToolUse",
            json.dumps(
                tool(
                    "multi_replace_file_content",
                    TargetFile="a.md",
                    ReplacementChunks=[
                        {"TargetContent": "x", "ReplacementContent": "one"},
                        {"TargetContent": "y", "ReplacementContent": "two"},
                    ],
                )
            ),
        )
        self.assertEqual(
            (
                "Edit",
                {
                    "file_path": "a.md",
                    "edits": [{"new_string": "one"}, {"new_string": "two"}],
                },
            ),
            (envelope["tool_name"], envelope["tool_input"]),
        )

    def test_run_command_cwd_is_what_the_guards_see(self) -> None:
        envelope = adapter.to_envelope(
            "PreToolUse",
            json.dumps(tool("run_command", CommandLine="ls", Cwd="infra")),
        )
        self.assertEqual(os.path.realpath(ROOT / "infra"), envelope["cwd"])
        absolute = adapter.to_envelope(
            "PreToolUse", json.dumps(tool("run_command", CommandLine="ls", Cwd="/x"))
        )
        self.assertEqual("/x", absolute["cwd"])
        adapter.to_envelope(
            "PreToolUse",
            json.dumps(tool("run_command", CommandLine="ls", BypassSandbox=False)),
        )

    def test_unknown_tools_and_arguments_are_refused(self) -> None:
        for payload in (
            tool("call_mcp_tool", path="a.md"),
            tool("mcp_files_write", content="x"),
            tool("generate_image", prompt="x"),
            tool("run_command", CommandLine="ls", Cwd=7),
            tool("run_command", CommandLine="ls", Cwd=""),
            tool("run_command", CommandLine="ls", Cwd="docs/../infra"),
            tool("run_command", CommandLine="ls", Cwd=".."),
            tool("run_command", CommandLine="ls", Env={"GIT_DIR": "/x"}),
            tool("run_command", CommandLine="ls", toolSummary=123),
            tool("run_command", CommandLine="ls", BypassSandbox=True),
            tool("run_command", CommandLine="ls", BypassSandbox=0),
            tool("run_command", CommandLine="ls", IsDaemon="yes"),
            tool("run_command", CommandLine="ls", NotificationTimeoutSeconds=True),
            tool("edit_file", Path="a.md", Edits=[]),
            tool("edit_file", Path="a.md", Edits=[{"Target": "x"}]),
            tool("multi_replace_file_content", TargetFile="a.md"),
            tool(
                "multi_replace_file_content",
                TargetFile="a.md",
                ReplacementChunks=[{"TargetContent": "x"}],
            ),
        ):
            with (
                self.subTest(payload=payload["toolCall"]),
                self.assertRaises(adapter.NativePayloadError),
            ):
                adapter.to_envelope("PreToolUse", json.dumps(payload))
        for allowed_tool in (
            "ask_question",
            "manage_task",
            "update_focus",
            "update_steps",
        ):
            self.assertEqual(
                allowed_tool,
                adapter.to_envelope("PreToolUse", json.dumps(tool(allowed_tool)))[
                    "tool_name"
                ],
            )

    def test_decoy_paths_and_bad_shapes_are_refused(self) -> None:
        for payload in (
            tool("write_file", TargetFile="a.md", path="b.md"),
            tool("run_command"),
            native("PreToolUse"),
            {**tool("read_file"), "cwd": "relative"},
            {**tool("read_file"), "conversationId": ""},
        ):
            with (
                self.subTest(payload=payload),
                self.assertRaises(adapter.NativePayloadError),
            ):
                adapter.to_envelope("PreToolUse", json.dumps(payload))

    def test_gemini_cli_form_is_refused(self) -> None:
        gemini = {
            "session_id": "s",
            "hook_event_name": "BeforeTool",
            "tool_name": "write_file",
            "tool_input": {"file_path": "a.md"},
            "cwd": str(ROOT),
        }
        for event in ("PreToolUse", "BeforeTool"):
            with (
                self.subTest(event=event),
                self.assertRaises(adapter.NativePayloadError),
            ):
                adapter.to_envelope(event, json.dumps(gemini))


class DecisionTests(unittest.TestCase):
    envelope: ClassVar[dict] = {
        "hook_event_name": "PreToolUse",
        "tool_name": "read_file",
    }
    deny = json.dumps(
        {
            "hookSpecificOutput": {
                "permissionDecision": "deny",
                "permissionDecisionReason": "guard said no",
            }
        }
    )

    def decide(self, status: int, output: str, envelope=envelope) -> dict:
        result = adapter.pre_tool_decision(status, output, envelope)
        self.assertLessEqual(set(result), ALLOWED_KEYS)
        self.assertNotIn(result["decision"], {"auto_approve"})
        return result

    def test_allow_only_when_every_guard_allows(self) -> None:
        self.assertEqual({"decision": "allow"}, self.decide(0, ""))
        self.assertEqual(
            {"decision": "allow"},
            self.decide(
                0, json.dumps({"hookSpecificOutput": {"additionalContext": "x"}})
            ),
        )

    def test_a_denial_is_never_replaced_by_a_later_allow(self) -> None:
        result = self.decide(0, self.deny)
        self.assertEqual("deny", result["decision"])
        self.assertIn("guard said no", result["reason"])

    def test_crash_malformed_output_or_bad_payload_denies(self) -> None:
        for status, output, envelope in (
            (2, "", self.envelope),
            (0, "not json", self.envelope),
            (0, "[]", self.envelope),
            (0, json.dumps({"hookSpecificOutput": "x"}), self.envelope),
            (
                0,
                json.dumps({"hookSpecificOutput": {"permissionDecision": "ask"}}),
                self.envelope,
            ),
            (0, "", None),
        ):
            with self.subTest(status=status, output=output):
                self.assertEqual(
                    "deny", self.decide(status, output, envelope)["decision"]
                )

    def test_session_start_maps_context_to_one_injected_step(self) -> None:
        output = json.dumps({"hookSpecificOutput": {"additionalContext": "ctx"}})
        self.assertEqual(
            {"injectSteps": [{"systemMessage": {"systemMessage": "ctx"}}]},
            adapter.session_start_output(0, output),
        )
        self.assertEqual({}, adapter.session_start_output(1, output))
        self.assertEqual({}, adapter.session_start_output(0, "bad"))


class DispatcherTests(unittest.TestCase):
    """The real dispatcher with `HY_HOME_HOOK_PROVIDER=antigravity`."""

    def setUp(self) -> None:
        state = tempfile.TemporaryDirectory()
        self.addCleanup(state.cleanup)
        self.env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HY_HOME_HOOK_PROVIDER": "antigravity",
            "XDG_STATE_HOME": state.name,
            "HY_HOME_CAPTURE_DIR": str(Path(state.name) / "capture"),
        }

    def run_hook(self, event: str, payload: object) -> dict:
        result = subprocess.run(
            ["bash", str(EVENT_HOOK), event],
            input=payload if isinstance(payload, str) else json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=ROOT,
            env=self.env,
            timeout=60,
            check=True,
        )
        return json.loads(result.stdout)

    def test_read_is_allowed(self) -> None:
        self.assertEqual(
            {"decision": "allow"},
            self.run_hook("PreToolUse", tool("read_file", AbsolutePath="README.md")),
        )

    def test_edit_without_an_observed_request_is_denied(self) -> None:
        # This session sent no PreInvocation, so no request was observed and
        # the brief guard refuses every covered edit.
        result = self.run_hook(
            "PreToolUse", tool("write_file", TargetFile="tests/agy-probe.txt")
        )
        self.assertEqual("deny", result["decision"])
        self.assertLessEqual(set(result), ALLOWED_KEYS)

    def test_multi_replace_without_a_brief_and_unknown_tools_are_denied(
        self,
    ) -> None:
        for payload in (
            tool(
                "multi_replace_file_content",
                TargetFile="tests/agy-probe.txt",
                ReplacementChunks=[{"TargetContent": "", "ReplacementContent": "x"}],
            ),
            tool("call_mcp_tool", ServerName="files", ToolName="write"),
        ):
            with self.subTest(payload=payload["toolCall"]["name"]):
                result = self.run_hook("PreToolUse", payload)
                self.assertEqual("deny", result["decision"])

    def test_push_is_judged_in_the_command_cwd(self) -> None:
        # The session cwd sits on a feature branch; only `Cwd` names `main`.
        with tempfile.TemporaryDirectory() as directory:
            repos = {}
            for branch in ("main", "feature"):
                repo = Path(directory) / branch
                subprocess.run(
                    ["git", "init", "-q", "-b", branch, str(repo)],
                    check=True,
                    timeout=30,
                )
                commit(repo)
                repos[branch] = str(repo)
            push = "git " + "push origin HEAD"
            results = {
                target: self.run_hook(
                    "PreToolUse",
                    {
                        **tool("run_command", CommandLine=push, Cwd=repos[target]),
                        "cwd": repos[session],
                    },
                )
                for session, target in (("feature", "main"), ("main", "feature"))
            }
        self.assertEqual("deny", results["main"]["decision"])
        self.assertIn("`main`", results["main"]["reason"])
        self.assertEqual({"decision": "allow"}, results["feature"])

    def test_symlink_parent_cwd_cannot_hide_a_main_checkout(self) -> None:
        # `link/..` is `main/` to the OS but the session cwd to a lexical
        # normalisation; the adapter refuses the parent step.
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            for branch in ("main", "feature"):
                subprocess.run(
                    ["git", "init", "-q", "-b", branch, str(base / branch)],
                    check=True,
                    timeout=30,
                )
                commit(base / branch)
            (base / "main/sub").mkdir()
            (base / "feature/link").symlink_to(base / "main/sub")
            push = "git " + "push origin HEAD"
            result = self.run_hook(
                "PreToolUse",
                {
                    **tool("run_command", CommandLine=push, Cwd="link/.."),
                    "cwd": str(base / "feature"),
                },
            )
            resolved = adapter.to_envelope(
                "PreToolUse",
                json.dumps(
                    {
                        **tool("run_command", CommandLine="ls", Cwd="link"),
                        "cwd": str(base / "feature"),
                    }
                ),
            )
        self.assertEqual("deny", result["decision"])
        self.assertEqual(os.path.realpath(base / "main/sub"), resolved["cwd"])

    def test_invalid_or_gemini_cli_input_is_denied(self) -> None:
        for payload in (
            "not json",
            {"hook_event_name": "BeforeTool", "tool_name": "x"},
        ):
            with self.subTest(payload=payload):
                self.assertEqual(
                    "deny", self.run_hook("PreToolUse", payload)["decision"]
                )

    def test_session_start_injects_the_intake_context(self) -> None:
        result = self.run_hook("SessionStart", native("SessionStart"))
        (step,) = result["injectSteps"]
        self.assertIn(
            "hy-home.docker project context", step["systemMessage"]["systemMessage"]
        )

    def test_unregistered_events_answer_empty(self) -> None:
        self.assertEqual({}, self.run_hook("PostInvocation", native("PostInvocation")))

    def test_pre_invocation_observes_new_turn_once_and_ignores_followups(self) -> None:
        first = native(
            "PreInvocation",
            invocationNum=0,
            initialNumSteps=1,
            lastUserInput="Optimize CI gates",
        )
        observed = self.run_hook("PreInvocation", first)
        (step,) = observed["injectSteps"]
        self.assertIn(
            "Request brief binding is available",
            step["systemMessage"]["systemMessage"],
        )
        # Follow-up model call in the same turn and repeated continuation
        # wakeup with identical input must be no-ops.
        followup = native(
            "PreInvocation",
            invocationNum=1,
            initialNumSteps=3,
            lastUserInput="Optimize CI gates",
        )
        self.assertEqual({}, self.run_hook("PreInvocation", followup))
        self.assertEqual({}, self.run_hook("PreInvocation", first))
        # After observation (before brief binding), an edit gets NEEDS_BRIEF
        # instead of UNOBSERVED_REQUEST.
        denied = self.run_hook(
            "PreToolUse", tool("write_file", Path="tests/agy-probe.txt", Content="x")
        )
        self.assertEqual("deny", denied["decision"])
        self.assertIn("Show the request brief", denied["reason"])
        # The turn is captured as metadata; its text is never stored.
        (turn,) = [
            row for row in self.captured() if row["event_kind"] == "UserPromptSubmit"
        ]
        self.assertIsNone(turn["prompt"])
        self.assertNotIn("Optimize CI gates", repr(self.captured()))

    def captured(self) -> list[dict]:
        from scripts.lib.ops import memory_layout

        path = memory_layout.path(Path(self.env["HY_HOME_CAPTURE_DIR"]), "sessions")
        if not path.exists():
            return []
        source = sqlite3.connect(path)
        source.row_factory = sqlite3.Row
        try:
            return [dict(row) for row in source.execute("SELECT * FROM events")]
        finally:
            source.close()

    def test_observation_events_are_captured_and_answer_empty(self) -> None:
        call = {"id": "toolu_7", "name": "run_command", "args": {"CommandLine": "ls"}}
        failed = native("PostToolUse", toolCall=call, stepIdx=4, error="exit 1: nope")
        self.assertEqual({}, self.run_hook("PostToolUse", failed))
        ok = native("PostToolUse", toolCall={**call, "id": "toolu_8"}, stepIdx=5)
        self.assertEqual({}, self.run_hook("PostToolUse", ok))
        stop = native(
            "Stop",
            executionNum=2,
            terminationReason="done",
            fullyIdle=False,
            continuationActive=False,
        )
        # Stop never asks to continue and never carries a decision.
        self.assertEqual({}, self.run_hook("Stop", stop))
        rows = {row["native_kind"]: row for row in self.captured()}
        self.assertEqual({"PostToolUse", "Stop"}, set(rows))
        failure = rows["PostToolUse"]
        self.assertEqual("PostToolUseFailure", failure["event_kind"])
        self.assertEqual("native:toolu_7", failure["occurrence_id"])
        self.assertEqual("Bash", failure["tool_name"])
        self.assertIn("nope", failure["tool_result"])
        self.assertIsNone(rows["Stop"]["response"])

    def test_observation_errors_never_deny(self) -> None:
        for event in ("PostToolUse", "Stop"):
            for payload in ("not json", {"hookEventName": event}):
                with self.subTest(event=event, payload=payload):
                    self.assertEqual({}, self.run_hook(event, payload))


if __name__ == "__main__":
    unittest.main()
