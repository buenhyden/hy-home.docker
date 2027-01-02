"""Task-wide question budget on the request store, with real Git and state."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
import uuid
from pathlib import Path
from unittest import mock

from scripts.lib.hooks import question_ledger, request_brief

ROOT = Path(__file__).resolve().parents[3]
POLICY = ROOT / ".agents" / "config" / "interaction-policy.json"


class LedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "repo"
        self.root.mkdir()
        patch = mock.patch.dict(
            os.environ, {"XDG_STATE_HOME": str(self.base / "state")}
        )
        patch.start()
        self.addCleanup(patch.stop)
        (self.root / ".agents" / "config").mkdir(parents=True)
        shutil.copy(POLICY, self.root / ".agents" / "config" / POLICY.name)
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-qm", "test: Establish ledger fixture")
        self.prompt("session-a")

    def git(self, *arguments: str) -> None:
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=F",
                "-c",
                "user.email=f@example.invalid",
                *list(arguments),
            ],
            cwd=self.root,
            check=True,
            capture_output=True,
        )

    def prompt(
        self, session: str, text: str = "Prepare the change", root: Path | None = None
    ) -> None:
        root = root or self.root
        event = {
            "hook_event_name": "UserPromptSubmit",
            "session_id": session,
            "cwd": str(root),
            "prompt": text,
        }
        self.assertTrue(request_brief.observe_request(root, event))

    def ask(
        self,
        *questions: str,
        session: str = "session-a",
        call: str | None = None,
        root: Path | None = None,
        agent: str | None = None,
    ) -> str | None:
        root = root or self.root
        data = {
            "hook_event_name": "PreToolUse",
            "session_id": session,
            "cwd": str(root),
            "tool_name": "AskUserQuestion",
            "tool_use_id": call or f"toolu_{uuid.uuid4().hex}",
            "tool_input": {
                "questions": [{"question": text, "options": []} for text in questions]
            },
            **({"agent_id": agent} if agent else {}),
        }
        return question_ledger.gateway(root, data)

    def post(self, event: str, call: str, **extra: object) -> None:
        question_ledger.observe(
            self.root,
            {
                "hook_event_name": event,
                "session_id": "session-a",
                "cwd": str(self.root),
                "tool_name": "AskUserQuestion",
                "tool_use_id": call,
                **extra,
            },
        )

    def answer(self, call: str, *questions: str) -> None:
        self.post(
            "PostToolUse",
            call,
            tool_response={"answers": {text: "yes" for text in questions}},
        )

    def status(self, session: str = "session-a", root: Path | None = None) -> dict:
        return question_ledger.status(root or self.root, session)

    def _set_limit(self, limit: int | None) -> None:
        policy = self.root / ".agents" / "config" / POLICY.name
        data = json.loads(policy.read_text(encoding="utf-8"))
        data["clarification"]["max_questions_per_task"] = limit
        policy.write_text(json.dumps(data), encoding="utf-8")

    def test_unlimited_request_clarification_allows_more_than_five(self) -> None:
        for number in range(8):
            self.assertIsNone(self.ask(f"Unlimited question {number}?"))
        self.assertIsNone(self.status()["limit"])
        self.assertEqual(8, self.status()["charged"])

    def test_four_to_five_is_allowed_and_the_sixth_is_denied(self) -> None:
        self._set_limit(5)
        for number in range(4):
            self.assertIsNone(self.ask(f"Question {number}?"))
        self.assertEqual(4, self.status()["charged"])
        self.assertIsNone(self.ask("Question five?"))
        reason = self.ask("Question six?")
        self.assertIn("budget", reason)
        self.assertIn("unresolved_questions", reason)
        self.assertEqual(5, self.status()["charged"])

    def test_one_call_with_three_items_charges_three(self) -> None:
        self._set_limit(5)
        self.assertIsNone(self.ask("One?", "Two?", "Three?"))
        self.assertEqual(3, self.status()["charged"])
        self.assertIsNotNone(self.ask("Four?", "Five?", "Six?"))
        self.assertEqual(3, self.status()["charged"], "a refused call reserves none")

    def test_concurrent_parent_and_child_reservations_never_exceed_five(
        self,
    ) -> None:
        self._set_limit(5)
        results: list[str | None] = []
        start = threading.Barrier(12)

        def worker(number: int) -> None:
            start.wait()
            results.append(
                self.ask(
                    f"Concurrent question {number}?",
                    agent=None if number % 2 else f"child-{number}",
                )
            )

        threads = [threading.Thread(target=worker, args=(n,)) for n in range(12)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(5, results.count(None), results)
        self.assertEqual(5, self.status()["charged"])

    def test_already_answered_and_duplicate_questions_are_not_charged(self) -> None:
        self.assertIsNone(self.ask("Which branch?", call="toolu_one"))
        self.answer("toolu_one", "Which branch?")
        self.assertIn("already answered", self.ask("  which BRANCH "))
        self.assertIsNone(self.ask("Open item?"))
        self.assertIsNone(self.ask("open item"), "a pending duplicate is resent")
        self.assertEqual(2, self.status()["charged"])
        self.assertEqual(
            {"answered": 1, "reserved": 1, "duplicate": 1}, self.status()["states"]
        )

    def test_retry_with_the_same_id_is_not_charged_twice(self) -> None:
        for _ in range(3):
            self.assertIsNone(self.ask("Retry?", "Again?", call="toolu_retry"))
        self.assertEqual(2, self.status()["charged"])

    def test_crash_after_reserve_and_lost_response_stay_charged(self) -> None:
        self.assertIsNone(self.ask("Lost?", call="toolu_lost"))
        self.assertIsNone(self.ask("Shown?", call="toolu_shown"))
        self.assertIsNone(self.ask("Failed?", call="toolu_failed"))
        self.post("PostToolUse", "toolu_shown", tool_response={})
        self.post("PostToolUseFailure", "toolu_failed")
        # A later request in the same task sees the same ledger: no refund.
        self.prompt("session-a", "Continue after the crash")
        self.assertEqual({"reserved": 1, "unknown": 2}, self.status()["states"])
        self.assertEqual(3, self.status()["charged"])

    def test_only_a_confirmed_non_emission_is_released(self) -> None:
        data = {"session_id": "session-a", "cwd": str(self.root)}
        self.assertIsNone(self.ask("Never shown?", call="toolu_never"))
        self.assertIsNone(self.ask("Shown?", call="toolu_shown"))
        self.answer("toolu_shown", "Shown?")
        question_ledger.release(self.root, {**data, "tool_use_id": "toolu_never"})
        question_ledger.release(self.root, {**data, "tool_use_id": "toolu_shown"})
        self.assertEqual({"answered": 1, "released": 1}, self.status()["states"])
        self.assertEqual(1, self.status()["charged"])

    def test_resume_provider_switch_and_worktree_share_one_ledger(self) -> None:
        self._set_limit(5)
        self.git("add", ".agents/config/interaction-policy.json")
        self.git("commit", "-qm", "test: Pin explicit cap for worktree ledger test")
        for number in range(2):
            self.assertIsNone(self.ask(f"Before {number}?"))
        request_brief.invalidate_request(
            self.root,
            {"source": "resume", "session_id": "session-a", "cwd": str(self.root)},
        )
        self.assertIsNone(self.ask("After resume?"))
        self.prompt("codex-b", "Continue the same task")
        task = self.status()["task_id"]
        question_ledger.bind_task(self.root, "codex-b", task, 1)
        self.assertIsNone(self.ask("From the other provider?", session="codex-b"))
        worktree = self.base / "linked"
        self.git("worktree", "add", "-q", str(worktree))
        self.prompt("session-w", root=worktree)
        self.assertIsNone(
            self.ask("From the worktree?", session="session-w", root=worktree)
        )
        self.assertIsNotNone(self.ask("Sixth?", session="session-w", root=worktree))
        self.assertEqual(5, self.status()["charged"])

    def test_a_new_task_needs_a_new_request(self) -> None:
        self.assertIsNone(self.ask("First?"))
        with self.assertRaises(question_ledger.QuestionError):
            question_ledger.bind_task(self.root, "session-a", "fresh-budget", 1)
        self.prompt("session-a", "A different request")
        question_ledger.bind_task(self.root, "session-a", "fresh-budget", 1)
        self.assertEqual(0, self.status()["charged"])

    def test_an_unreadable_ledger_or_policy_denies(self) -> None:
        self.assertIsNone(self.ask("First?"))
        state = Path(os.environ["XDG_STATE_HOME"]) / "hy-home" / "request-brief"
        (ledger,) = state.glob("*.questions.json")
        ledger.write_text("{not json", encoding="utf-8")
        self.assertIn("ledger", self.ask("Second?"))
        ledger.unlink()
        policy = self.root / ".agents" / "config" / POLICY.name
        policy.write_text('{"schema_version": "2.0.0"}', encoding="utf-8")
        self.assertIn("policy", self.ask("Third?"))

    def test_a_held_lock_times_out_closed(self) -> None:
        self.assertIsNone(self.ask("First?"))
        with mock.patch.object(question_ledger, "LOCK_SECONDS", 0.05):
            state = Path(os.environ["XDG_STATE_HOME"]) / "hy-home" / "request-brief"
            (lock,) = state.glob("*.questions.lock")
            import fcntl

            with open(lock, "rb") as handle:
                fcntl.flock(handle, fcntl.LOCK_EX)
                self.assertIn("ledger", self.ask("Second?"))

    def test_policy_rejects_missing_negative_and_wrong_types(self) -> None:
        policy = self.root / ".agents" / "config" / POLICY.name
        valid = json.loads(POLICY.read_text(encoding="utf-8"))
        for value in (-1, True, "5"):
            with self.subTest(value=value):
                clarification = {
                    **valid["clarification"],
                    "max_questions_per_task": value,
                }
                policy.write_text(
                    json.dumps({**valid, "clarification": clarification}),
                    encoding="utf-8",
                )
                with self.assertRaises(question_ledger.QuestionError):
                    question_ledger.load_policy(self.root)

    def test_an_unobserved_session_or_malformed_call_cannot_ask(self) -> None:
        self.assertIsNotNone(self.ask("Who are you?", session="never-seen"))
        self.assertIsNotNone(self.ask())


class DispatcherGatewayTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state_home = temporary.name
        self.session = f"test-{uuid.uuid4().hex}"

    def run_hook(self, adapter: str, payload: dict[str, object]) -> dict:
        result = subprocess.run(
            ["bash", str(ROOT / ".claude" / "hooks" / adapter)],
            input=json.dumps({"cwd": str(ROOT), "session_id": self.session, **payload}),
            capture_output=True,
            text=True,
            cwd=ROOT,
            env={
                "PATH": "/usr/bin:/bin",
                "CLAUDE_PROJECT_DIR": str(ROOT),
                "XDG_STATE_HOME": self.state_home,
                "HY_HOME_CAPTURE_DIR": str(Path(self.state_home) / "capture"),
            },
            timeout=60,
            check=True,
        )
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def question(self, number: int) -> bool:
        output = self.run_hook(
            "docker-compose-pre.sh",
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "AskUserQuestion",
                "tool_use_id": f"toolu_{number}",
                "tool_input": {"questions": [{"question": f"Item {number}?"}]},
            },
        )
        decision = output.get("hookSpecificOutput", {}).get("permissionDecision")
        return decision == "deny"

    def test_native_deny_after_the_budget_and_on_an_unreadable_ledger(self) -> None:
        self.run_hook(
            "user-prompt-submit.sh",
            {"hook_event_name": "UserPromptSubmit", "prompt": "Gateway fixture"},
        )
        for number in range(6):
            self.assertFalse(self.question(number), number)
        self.run_hook(
            "post-tool-validate.sh",
            {
                "hook_event_name": "PostToolUse",
                "tool_name": "AskUserQuestion",
                "tool_use_id": "toolu_0",
                "tool_response": {"answers": {"Item 0?": "yes"}},
            },
        )
        # Re-asking an already answered question with a new call id is refused.
        repeat = self.run_hook(
            "docker-compose-pre.sh",
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "AskUserQuestion",
                "tool_use_id": "toolu_repeat_0",
                "tool_input": {"questions": [{"question": "Item 0?"}]},
            },
        )
        self.assertEqual(
            "deny", repeat.get("hookSpecificOutput", {}).get("permissionDecision")
        )
        status = subprocess.run(
            [
                "/usr/bin/python3",
                "-m",
                "scripts.lib.hooks.question_ledger",
                "status",
                self.session,
            ],
            capture_output=True,
            text=True,
            cwd=ROOT,
            env={"PATH": "/usr/bin:/bin", "XDG_STATE_HOME": self.state_home},
            timeout=10,
            check=True,
        )
        states = json.loads(status.stdout)["states"]
        self.assertEqual({"answered": 1, "reserved": 5}, states)
        state = Path(self.state_home) / "hy-home" / "request-brief"
        for ledger in state.glob("*.questions.json"):
            ledger.write_text("[]", encoding="utf-8")
        self.assertTrue(self.question(0), "no plain-text bypass")


if __name__ == "__main__":
    unittest.main()
