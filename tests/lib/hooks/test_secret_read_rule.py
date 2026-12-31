"""The secret content read guard among the hookify rules."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.hooks import hook_rules

ROOT = Path(__file__).resolve().parents[3]
RULE = "block-secret-content-read"


def blocked(command: str) -> bool:
    _, blocks = hook_rules.evaluate(hook_rules.load_rules(ROOT), command=command)
    return RULE in {rule.name for rule in blocks}


class SecretContentReadTests(unittest.TestCase):
    def test_reading_secret_or_env_content_is_blocked(self) -> None:
        for command in (
            "cat secrets/db/mng-pg/password.txt",
            "head -n1 ./secrets/auth/token",
            "cd infra && cat ../secrets/a/b.txt",
            "sudo cat /srv/app/secrets/token",
            "base64 secrets/k.pem",
            "x=$(cat secrets/t)",
            "while read l; do echo $l; done < secrets/x.txt",
            "grep -n KEY .env",
            "sed -n 1p /home/u/repo/.env",
            "less .env.local",
            "source .env && echo done",
            "tail infra/app/.env",
            "echo ok\ncat secrets/db/x.txt",
            "grep -rn . secrets",
            "rg -uu TOKEN secrets/",
            "grep -E 'KEY|TOKEN' .env",
            "awk 'BEGIN{FS=\"=\"};{print $2}' .env",
            "sed -n '1p;2p' secrets/x",
            "LC_ALL=C cat .env",
            "env cat .env",
            "timeout 5 cat .env",
            "if true; then cat .env; fi",
            "{ cat .env; }",
            "vim -es '+%p' '+q!' .env",
            "paste .env",
            "cat prod.env",
            "if grep -q KEY .env; then echo y; fi",
            "until cat .env; do sleep 1; done",
            ". ./.env",
            "set -a; . .env; set +a",
            "/bin/cat .env",
            "\\cat .env",
            "sudo -E cat .env",
            "sudo -u root cat .env",
            "env -i cat .env",
            "nice -n 5 cat .env",
            "timeout -k 5 10 cat .env",
            "cat .env*",
            "bash <<'EOF'\ncat .env\nEOF",
        ):
            with self.subTest(command=command):
                self.assertTrue(blocked(command))

    def test_metadata_and_unrelated_reads_pass(self) -> None:
        for command in (
            "ls secrets/",
            "ls -la secrets/db",
            "find secrets -type f -name '*.txt'",
            "git ls-files secrets",
            "stat secrets/db/x.txt",
            "test -s secrets/db/x.txt",
            "wc -c secrets/db/x.txt",
            "cat .env.example",
            "cat infra/app/.env.example",
            "grep -rn '.env' docs",
            "grep -rn 'secrets/' docs/README.md",
            "cat docs/secrets-policy.md",
            "docker compose --env-file .env config --services",
            "echo secrets/x",
            "head x.env.example",
            "diff .env.example infra/a/.env.example",
            "sed -i 's/.env/.env.local/' docs/x.md",
            "grep -rn 'secrets' docs",
            "python3 scripts/operations/lab.py --env-file labs/.env check x",
            "cat README.md # not .env",
            "git commit -F- <<'EOF'\ndocs: Note\n\ncat reads the .env file\nEOF",
            "find . -name '*.md'",
            "sudo -u root ls secrets",
        ):
            with self.subTest(command=command):
                self.assertFalse(blocked(command))


class McpToolTests(unittest.TestCase):
    """The dispatcher also covers MCP file and shell tools (synthetic paths)."""

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.temporary = Path(directory.name).resolve()

    def reason(
        self,
        tool_input: object,
        tool: str = "mcp__files__read_file",
        provider: str = "",
        cwd: Path = ROOT,
    ) -> str:
        """The denial reason of one PreToolUse call, or "" when it is allowed."""
        env = {
            "PATH": "/usr/bin:/bin",
            "CLAUDE_PROJECT_DIR": str(ROOT),
            "XDG_STATE_HOME": str(self.temporary / "state"),
        }
        if provider:
            env |= {"HY_HOME_HOOK_PROVIDER": provider, "CODEX_PROJECT_DIR": str(ROOT)}
        payload = {
            "session_id": "mcp-fixture",
            "cwd": str(cwd),
            "tool_name": tool,
            "tool_input": tool_input,
        }
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/hooks/agent-event-hook.sh"), "PreToolUse"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
            check=True,
        )
        output = json.loads(result.stdout or "{}").get("hookSpecificOutput", {})
        if output.get("permissionDecision") != "deny":
            return ""
        return output["permissionDecisionReason"]

    def test_secret_and_env_paths_are_refused(self) -> None:
        link = self.temporary / "notes.txt"
        link.symlink_to(ROOT / ".env")
        for tool_input in (
            {"path": "secrets/x"},
            {"path": ".env"},
            {"path": "secrets"},
            {"file_path": "prod.env"},
            {"paths": ["README.md", "secrets/x"]},
            {"requests": [{"options": {"filePath": ".env"}}]},
            {"arguments": {"items": [["infra/app/.env"]]}},
            {"path": str(ROOT / "secrets/x")},
            {"target": str(ROOT / ".env")},
            {"path": "docs/../secrets/x"},
            {"path": "infra/../.env"},
            {"path": str(link)},
            {"uri": f"file://{ROOT}/%2Eenv"},
            {"files": {"secrets/x": "body"}},
            {"path": "secrets/x", "content": "y"},
            {"target": "secrets/x"},
            {"target": "./secrets/x"},
            {"target": "infra/secrets/x"},
            {"target": "~/x/secrets/y"},
            {"target": "no-such-dir/prod.env"},
        ):
            with self.subTest(tool_input=tool_input):
                self.assertIn(RULE, self.reason(tool_input))
        for provider in ("", "codex"):
            with self.subTest(provider=provider):
                self.assertIn(RULE, self.reason({"path": ".env"}, provider=provider))

    def test_shell_command_meets_the_bash_rules(self) -> None:
        tool = "mcp__shell__start_process"
        self.assertIn(RULE, self.reason({"command": "cat .env"}, tool))
        self.assertIn(
            "block-direct-main-push",
            self.reason({"command": "git push origin main"}, tool),
        )
        self.assertEqual("", self.reason({"command": "git status"}, tool))

    def test_every_field_that_carries_shell_text_is_judged(self) -> None:
        tool = "mcp__shell__run"
        for tool_input in (
            {"cmd": "cat .env"},
            {"commands": "cat .env"},
            {"commands": ["ls", "cat .env"]},
            {"command": ["cat", ".env"]},
            {"command": ["bash", "-lc", "cd infra && cat .env"]},
            {"cmd": ["sudo", "sh", "-c", "cat secrets/x"]},
            {"pid": 7, "input": "cat .env"},
            {"session_id": "s1", "input": "cat .env"},
            {"sessionId": "s1", "input": "cat .env"},
        ):
            with self.subTest(tool_input=tool_input):
                self.assertIn(RULE, self.reason(tool_input, tool))
        self.assertIn(
            "block-direct-main-push",
            self.reason({"command": ["bash", "-lc", "git push origin main"]}, tool),
        )
        for tool_input in (
            {"input": "cat .env"},
            {"input": "Run `cat .env` to check."},
            {"command": ["git", "commit", "-m", "Say why cat .env is refused"]},
        ):
            with self.subTest(tool_input=tool_input):
                self.assertEqual("", self.reason(tool_input, tool))

    def test_file_globs_that_select_a_protected_name_are_refused(self) -> None:
        for tool_input in (
            {"glob": "*.env"},
            {"filePattern": ".env*"},
            {"file_pattern": "secrets/**"},
            {"options": {"include": ["*.ts", "**/.env"]}},
        ):
            with self.subTest(tool_input=tool_input):
                self.assertIn(RULE, self.reason(tool_input))

    def test_push_is_judged_in_the_directory_the_tool_input_names(self) -> None:
        for name, branch in (("on-main", "main"), ("on-feature", "feat")):
            repository = self.temporary / name
            git = ["git", "-C", str(repository), "-c", "user.name=t"]
            subprocess.run(
                ["git", "init", "-q", "-b", branch, str(repository)], check=True
            )
            subprocess.run(
                [*git, "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-mx"],
                check=True,
            )
        tool, rule = "mcp__shell__run", "Direct push to `main` blocked"
        for key in ("cwd", "workdir"):
            for value in ("on-main", str(self.temporary / "on-main")):
                with self.subTest(key=key, value=value):
                    tool_input = {"command": "git push", key: value}
                    self.assertIn(
                        rule, self.reason(tool_input, tool, cwd=self.temporary)
                    )
        self.assertEqual(
            "",
            self.reason(
                {"command": "git push", "cwd": str(self.temporary / "on-feature")},
                tool,
                cwd=self.temporary / "on-main",
            ),
        )
        self.assertIn("cwd", self.reason({"command": "ls", "workdir": "../x"}, tool))
        self.assertEqual("", self.reason({"path": "README.md", "cwd": "../x"}))

    def test_look_alikes_and_text_pass(self) -> None:
        for tool_input in (
            {"path": "README.md"},
            {"path": str(ROOT / "README.md")},
            {"path": "secrets-old/x"},
            {"path": "my.env.example"},
            {"path": ".env.example"},
            {"path": str(self.temporary / "secrets-old/x")},
            {"path": str(self.temporary / ".env.example")},
            {"query": "secrets"},
            {"query": "where are the secrets stored"},
            {"query": "how to load .env"},
            {"query": "process.env"},
            {"repository": "mozilla/secrets"},
            {"branch": "feat/secrets"},
            {"label": "area/secrets"},
            {"source": "developer.hashicorp.com/vault/docs/secrets/kv"},
            {"includePaths": ["/docs/secrets/.*"]},
            {"exclude_paths": ["secrets/**"], "select_paths": ["/secrets/.*"]},
            {"glob": "*.ts"},
            {"glob": "!**/.env"},
            {"pattern": "*.env"},
            {"url": "https://developer.hashicorp.com/vault/docs/secrets/kv"},
            {"title": "x", "body": "Never commit .env\nor secrets/ files."},
            {"files": [{"path": "docs/a.md", "content": "Add it to .env"}]},
            {"file_text": "Read the .env file", "path": "docs/a.md"},
            {"limit": 3, "flags": [True, None]},
            None,
        ):
            with self.subTest(tool_input=tool_input):
                self.assertEqual("", self.reason(tool_input))

    def test_input_beyond_the_bounds_is_refused(self) -> None:
        deep: object = "x"
        for _ in range(64):
            deep = [deep]
        self.assertIn("MCP tool input", self.reason({"a": deep}))
        self.assertIn("MCP tool input", self.reason({"a": ["x"] * 20_000}))
        self.assertIn("byte limit", self.reason({"a": "x" * 1_100_000}))

    def test_provider_matchers_name_their_tools_exactly(self) -> None:
        for config, tools in (
            (
                ".claude/settings.json",
                (
                    "Bash",
                    "Monitor",
                    "Read",
                    "Glob",
                    "Grep",
                    "Edit",
                    "Write",
                    "NotebookEdit",
                    "AskUserQuestion",
                ),
            ),
            (".codex/hooks.json", ("Bash", "apply_patch", "exec")),
        ):
            (group,) = json.loads((ROOT / config).read_text())["hooks"]["PreToolUse"]
            for tool in (*tools, "mcp__plugin_a_b__read_file"):
                with self.subTest(config=config, tool=tool):
                    self.assertIsNotNone(re.search(group["matcher"], tool))
            # A matcher with `.*` is an unanchored regular expression.
            for tool in ("TodoWrite", "SomeNewTool", "exec_command", "BashOutput"):
                with self.subTest(config=config, tool=tool):
                    self.assertIsNone(re.search(group["matcher"], tool))


if __name__ == "__main__":
    unittest.main()
