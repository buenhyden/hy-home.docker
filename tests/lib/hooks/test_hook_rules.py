"""The hookify rule envelope and the policy each changed rule enforces."""

from __future__ import annotations

import re
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.hooks import hook_rules

ROOT = Path(__file__).resolve().parents[3]
RULES = ROOT / hook_rules.RULES_DIRECTORY


def fired(*, command: str = "", path: str = "", text: str = "") -> set[str]:
    warnings, blocks = hook_rules.evaluate(
        hook_rules.load_rules(ROOT),
        command=command,
        edits=((path, text),) if path else (),
    )
    return {rule.name for rule in (*warnings, *blocks)}


class RuleEnvelopeTests(unittest.TestCase):
    def test_runtime_message_is_a_short_pointer_not_the_rule_document(self) -> None:
        # C02A: a match carries the rule id, its title and its owner path; the
        # document body stays in the file for the agent to read when needed.
        for rule in hook_rules.load_rules(ROOT):
            with self.subTest(rule=rule.name):
                self.assertLessEqual(len(rule.message.encode()), 512)
                self.assertIn(f"`{rule.name}`", rule.message)
                self.assertIn(
                    f"{hook_rules.RULES_DIRECTORY}/hookify.{rule.name}.md",
                    rule.message,
                )
                self.assertNotIn("#### Rules", rule.message)

    def test_enabled_rules_are_active_documents(self) -> None:
        # An enforced rule is not a draft; a disabled one is not active.
        for path in sorted(RULES.glob("hookify.*.md")):
            text = path.read_text(encoding="utf-8")
            enabled = re.search(r"^enabled: (\w+)$", text, re.M).group(1)
            status = re.search(r'^status: "?(\w[\w-]*)"?$', text, re.M).group(1)
            with self.subTest(rule=path.name):
                self.assertEqual(enabled == "true", status == "active")

    def test_stop_rule_enablement_is_read_from_its_file(self) -> None:
        self.assertTrue(hook_rules.stop_rule_enabled(ROOT))
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory)
            shutil.copytree(RULES, copy / hook_rules.RULES_DIRECTORY)
            stop = (
                copy
                / hook_rules.RULES_DIRECTORY
                / "hookify.require-logical-commits-before-stop.md"
            )
            stop.write_text(
                stop.read_text(encoding="utf-8").replace(
                    "enabled: true", "enabled: false"
                ),
                encoding="utf-8",
            )
            self.assertFalse(hook_rules.stop_rule_enabled(copy))


class RulePolicyTests(unittest.TestCase):
    def test_sdlc_owner_edit_names_the_current_process_path(self) -> None:
        name = "warn-governance-memory-edit"
        self.assertIn(name, fired(path="docs/00.workspace/03.process/0006-sdlc.md"))
        self.assertNotIn(name, fired(path="docs/00.workspace/02.process/sdlc.md"))

    def test_remote_actions_need_a_full_commit_sha(self) -> None:
        name = "block-unpinned-gha-action"
        workflow = ".github/workflows/ci.yml"
        sha = "11bd71901bbe5b1630ceea73d27597364c9af683"
        for line in (
            "uses: actions/checkout@main",
            "uses: actions/checkout@v4.2.2",
            "uses: 'actions/checkout@v4'",
            "- uses: owner/repo/path@1234567",
            '"uses": actions/checkout@main',
            "uses : actions/checkout@v4",
        ):
            with self.subTest(line=line):
                self.assertIn(name, fired(path=workflow, text=line))
        for line in (
            f"uses: actions/checkout@{sha}  # v4.2.2",
            f'- uses: "actions/checkout@{sha}"',
            "uses: ./.github/actions/setup",
            "uses: docker://alpine@sha256:" + "a" * 64,
        ):
            with self.subTest(line=line):
                self.assertNotIn(name, fired(path=workflow, text=line))

    def test_common_contract_headings_are_not_a_language_warning(self) -> None:
        name = "warn-korean-in-governance"
        path = ".agents/governance/example.md"
        heading = "## 문서 개요\n### 목적과 독자\n"
        self.assertNotIn(name, fired(path=path, text=heading + "English body.\n"))
        self.assertIn(name, fired(path=path, text="A 한국어 sentence.\n"))
        self.assertNotIn(name, fired(path=".agents/README.md", text="한국어\n"))


if __name__ == "__main__":
    unittest.main()
