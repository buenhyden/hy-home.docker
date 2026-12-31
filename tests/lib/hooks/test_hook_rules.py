"""The hookify rule envelope and the policy each changed rule enforces."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import time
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

    def test_enforce_docs_templates_covers_workspace_not_stage04(self) -> None:
        self.assertIn(
            "enforce-docs-templates",
            fired(path="docs/00.workspace/03.process/0006-sdlc.md", text="x"),
        )
        self.assertIn(
            "enforce-docs-templates",
            fired(path="docs/03.specs/0011-process-standards/spec.md", text="x"),
        )
        self.assertNotIn(
            "enforce-docs-templates",
            fired(path="docs/04.nonexistent/foo.md", text="x"),
        )

    def test_event_hook_routes_cover_all_canonical_skills(self) -> None:
        hook_text = (ROOT / "scripts/hooks/agent-event-hook.sh").read_text(
            encoding="utf-8"
        )
        match = re.search(r"ROUTES = \{(.*?)\n\}", hook_text, re.S)
        self.assertIsNotNone(match)
        routed = set(re.findall(r'^\s*"([a-z0-9-]+)":\s*\[', match.group(1), re.M))
        canonical = {
            p.parent.name for p in (ROOT / ".agents/skills").glob("*/SKILL.md")
        }
        self.assertEqual(sorted(canonical), sorted(routed))


class ExecutedTextTests(unittest.TestCase):
    """Only text that no shell can run is left out of the command rules."""

    READ = "cat .env"
    WRAPPERS = (
        "bash <<'EOF'\n{}\nEOF",
        "bash \\\n -s <<'EOF'\n{}\nEOF",
        "ssh host <<'EOF'\n{}\nEOF",
        "source /dev/stdin <<'EOF'\n{}\nEOF",
        "cat <<'EOF' | sh\n{}\nEOF",
        "cat <<'EOF' |\n{}\nEOF\nbash",
        "cat <<'EOF' > x.sh\n{}\nEOF\nbash x.sh",
        "cat <<EOF\n$({})\nEOF",
        "git commit -F- <<EOF\n$({})\nEOF",
        "git commit -F- <<'EOF' | bash\n{}\nEOF",
        "git commit -F- <<'EOF'\nx\nEOF\n{}",
        "echo a\\ #b; {}",
        "echo a\\\n#b; {}",
        "echo a\\\\\n{}",
        'echo "$(echo "a # b")"; {}',
        "echo ${{x/ #/}}; {}",
        "echo ' # '; {}",
        "echo '<<EOF'\n{}\nEOF",
        "cat <<<foo\n{}\nfoo",
        'echo "git commit -m " ; {}; echo " "',
        'git commit -m "a # b"; {}',
        "# note\n{}",
        "# uses $HOME \\\n{}",
        "eval git commit -m 'x; {} ;'",
        "ssh host git commit -m 'x; {} ;'",
        "gh codespace ssh <<'EOF'\n{}\nEOF",
        "gh alias set z --shell - <<'EOF'\n{}\nEOF",
        "gh pr \\<<EOF\n{}\nEOF",
        "[[ a =~ (#x) ]]; {}",
        "[[ a =~ b|#x ]]; {}",
        "[[ a =~ (b| #x) ]]; {}",
        "eval >| git commit -m 'x; {} ;'",
        "eval >& git commit -m 'x; {} ;'",
        "ssh host \\\n git commit -m 'x; {} ;'",
        "eval true \\; git commit -m 'x; {} ;'",
        "echo \"$(echo '\"')\" 'git commit -m ' ; {}; echo ' '",
        "git commit -m \"$(cat <<'EOF' > x.sh\n{}\nEOF\n)\"; bash x.sh",
        "true # git commit -m '\n{}\n'",
        "# don't\necho 'git commit -m ' ; {}; echo ' '",
        "echo $'\\'' 'git commit -m ' ; {}; echo ' '",
        "git commit -F- <<'EOF'x\nEOF\n{}\nEOFx",
        "git commit -F- <<'EOF'x\na\nEOFx\n{}\nEOF",
        "cat <<\\EOF\nit's\nEOF\necho 'git commit -m ' ; {}; echo ' '",
    )

    def test_text_that_can_run_is_still_judged(self) -> None:
        for wrapper in self.WRAPPERS:
            for name, command in (
                ("block-secret-content-read", self.READ),
                ("block-direct-main-push", "git push origin main"),
            ):
                with self.subTest(rule=name, wrapper=wrapper):
                    text = wrapper.format(command)
                    parsed = hook_rules.implicit_main_push(text, ROOT)
                    found = fired(command=text) | ({parsed.name} if parsed else set())
                    self.assertIn(name, found)

    def test_messages_and_comments_are_data(self) -> None:
        for wrapper in (
            'git add -A && git commit -m "docs: Say why {} is refused"',
            "git commit -F- <<'EOF'\ndocs: Note\n\n{}\nEOF",
            "git commit -m \"$(cat <<'EOF'\ndocs: It isn't run\n\n{}\nEOF\n)\"",
            'gh pr create --title "a" --body "Never {} here"',
            "git status # {}",
        ):
            for command in (self.READ, "git push origin main"):
                with self.subTest(wrapper=wrapper, command=command):
                    self.assertEqual(set(), fired(command=wrapper.format(command)))

    def test_repeated_prefixes_stay_fast(self) -> None:
        for unit in ("sudo -a ", "sudo -u time ", "env -x env "):
            with self.subTest(unit=unit):
                started = time.process_time()
                fired(command=unit * 40 + "ls")
                self.assertLess(time.process_time() - started, 5)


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

    def test_command_rules_match_the_forms_they_name(self) -> None:
        cases = {
            "block-git-no-verify": (
                (
                    'git commit --no-verify -m "fix: a"',
                    'git commit -n -m "fix: a"',
                    'git commit -nm "fix: a"',
                    'git commit -an -m "fix: a"',
                    "git commit -n -F message.txt",
                    'git -C dir commit -n -m "fix: a"',
                    'git commit -m "fix: a" -n',
                    'git commit -m "fix: a" -n; git push',
                    'git commit -m "fix: 5\\" disk" --no-verify',
                    'git commit \\\n  -m "fix: a" \\\n  --no-verify',
                    "bash -c 'git commit -m x -n'",
                    "git commit --no-verif -m x",
                    "git -c core.hooksPath=/dev/null commit -m x",
                ),
                (
                    'git commit -m "fix: explain the -n flag"',
                    "git commit -m 'docs: ban --no-verify'",
                    "git commit -F message.txt && head -n 'x' file",
                    "git commit --amend --no-edit",
                    "git commit -F- <<'EOF'\ndocs: Ban git commit -n here\nEOF",
                    "git -c core.pager=cat commit -m x",
                ),
            ),
            "warn-force-push": (
                (
                    "git push --force origin feat/x",
                    "git push --force-with-lease origin feat/x",
                    "git push -uf origin feat/x",
                    "git push origin +feat/x",
                ),
                (
                    "git push -u origin feat/x",
                    "git push origin feat/x && tail -f log",
                    "git push --follow-tags origin feat/x",
                ),
            ),
            "warn-branch-naming": (
                (
                    "git checkout -b foo",
                    "git checkout -B foo",
                    "git switch -C foo",
                    "git switch --create foo",
                    "git -C . checkout -b foo",
                    "git checkout -q -b foo",
                    "git worktree add -b foo .worktrees/foo",
                    "git checkout -bfoo",
                    "git switch --create=foo",
                    "git switch -cfoo",
                    "git switch --force-create=foo",
                ),
                (
                    "git checkout -b feat/x",
                    "git checkout -b 'feat/x'",
                    'git switch -c "docs/x"',
                    "git switch main",
                    'git switch -c "$BRANCH"',
                    "git checkout -bfeat/x",
                    "git switch --create=feat/x",
                    "git switch --create='feat/x'",
                    "grep -rn 'git checkout -b' docs",
                    "rg 'git checkout -b'",
                    "git commit -m 'docs: Explain `git switch -c`'",
                ),
            ),
            "warn-conventional-commit": (
                (
                    'git commit -m "Update x"',
                    "git commit -m Update",
                    "git commit --message 'Update x'",
                    "git commit --message='Update x'",
                    "git commit -m 'Update the -C flag'",
                    'git commit -am "Update x"',
                    "git commit -m \"$(cat <<'EOF'\nUpdate a\nEOF\n)\"",
                    'git commit -m "$(cat <<EOF\nUpdate a\nEOF\n)"',
                    "git commit -m \"$(cat<<'END-MSG'\nUpdate a\nEND-MSG\n)\"",
                    "git commit -m \"$( cat <<'EOF'\nUpdate a\nEOF\n)\"",
                ),
                (
                    'git commit -m "fix(hooks): a"',
                    "git commit -m  'docs: a'",
                    "git commit --message='chore: a'",
                    "git commit -m \"$(cat <<'EOF'\nfix: a\nEOF\n)\"",
                    'git commit --amend -m "Update x"',
                    "git commit -m \"$(cat <<'EOF'\nUpdate a\nEOF\n)\" --amend",
                    "git commit -m \"$(cat <<'EOF'\n\nfix(x)!: a\nEOF\n)\"",
                    "git commit -m \"$(cat <<'EOF'\nMerge branch a\nEOF\n)\"",
                    'git commit -m "fix: a" -m "Longer body"',
                    "git commit -F msg.txt && python3 -m unittest tests.x",
                ),
            ),
            "warn-pre-commit-manual": (
                (
                    "pre-commit run --all-files",
                    "pre-commit --color=never run -a",
                    "python -m pre_commit run",
                    "pre-commit --config x.yaml run",
                ),
                (
                    "pre-commit install",
                    "pre-commit --version",
                    "pre-commit --config x.yaml install",
                    "pre-commit --version; npm run test",
                    "pre-commit --version && npm run test",
                    "pre-commit -V\nuv run pytest",
                ),
            ),
        }
        for name, (matching, passing) in cases.items():
            for command in matching:
                with self.subTest(rule=name, command=command):
                    self.assertIn(name, fired(command=command))
            for command in passing:
                with self.subTest(rule=name, command=command):
                    self.assertNotIn(name, fired(command=command))

    def test_file_rules_match_the_forms_they_name(self) -> None:
        compose = "infra/x/docker-compose.yml"
        workflow = ".github/workflows/ci.yml"
        cases = {
            "block-plaintext-secret-compose": (
                (
                    (compose, "POSTGRES_PASSWORD: mysecretvalue"),
                    (compose, 'POSTGRES_PASSWORD: "mysecretvalue"'),
                    (compose, "- POSTGRES_PASSWORD='mysecretvalue'"),
                    (compose, "MYSQL_ROOT_PASSWORD: hunter22"),
                    (compose, "DJANGO_SECRET_KEY: hunter22x"),
                ),
                (
                    (compose, "POSTGRES_PASSWORD_FILE: /run/secrets/pg"),
                    (compose, "GF_SECURITY_ADMIN_PASSWORD__FILE: /run/secrets/g"),
                    (compose, 'POSTGRES_PASSWORD: "${PG_PASSWORD}"'),
                    (compose, "POSTGRES_PASSWORD: /run/secrets/pg"),
                    (compose, 'POSTGRES_PASSWORD: ""'),
                    (compose, "APP_PASSWORD: ${APP_PASSWORD:?required}"),
                    (compose, "APP_PASSWORD: ${APP_PASSWORD:-${DB_PASSWORD}}"),
                    (compose, "URL: postgres://u:${APP_DB_PASSWORD:-}@db:5432/x"),
                    (compose, "APP_API_KEY: !reset null"),
                    (compose, "POSTGRES_PASSWORD:\n  OTHER_VALUE: x"),
                ),
            ),
            "block-gha-secrets-in-run": (
                (
                    (workflow, "- run: env\n- run: x"),
                    (workflow, "- run: echo ${{ secrets.A }}"),
                    (workflow, "- run: printf '%s' ${{ secrets.A }}"),
                    (workflow, '- run: x ${{ secrets.A }} >> "$GITHUB_OUTPUT"'),
                ),
                (
                    (workflow, "- run: env FOO=1 make\n"),
                    (workflow, "env:\n  A: ${{ secrets.A }}"),
                ),
            ),
            "block-absolute-file-link": (
                (
                    ("docs/a.md", "[x](file:///h)"),
                    ("docs/a.md", "[x](<file:///h>)"),
                    ("docs/a.md", "[x]: file:///h"),
                    ("docs/a.md", "<file:///h>"),
                ),
                (("docs/a.md", "The `file://` scheme is banned."),),
            ),
            "warn-hook-parity-edit": (
                (
                    (".claude/settings.json", ""),
                    (".claude/hooks/stop.sh", ""),
                    ("scripts/hooks/agent-event-hook.sh", ""),
                    ("scripts/lib/hooks/antigravity_hook.py", ""),
                ),
                (("scripts/hooks/hook_rules.py", ""),),
            ),
        }
        for name, (matching, passing) in cases.items():
            for path, text in matching:
                with self.subTest(rule=name, path=path, text=text):
                    self.assertIn(name, fired(path=path, text=text))
            for path, text in passing:
                with self.subTest(rule=name, path=path, text=text):
                    self.assertNotIn(name, fired(path=path, text=text))

    def test_tracked_compose_files_hold_no_plaintext_secret(self) -> None:
        listed = subprocess.run(
            ["git", "ls-files", "*compose*.yml", "*compose*.yaml"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.split()
        self.assertTrue(listed)
        for path in listed:
            with self.subTest(path=path):
                self.assertNotIn(
                    "block-plaintext-secret-compose",
                    fired(path=path, text=(ROOT / path).read_text(encoding="utf-8")),
                )

    def test_common_contract_headings_are_not_a_language_warning(self) -> None:
        name = "warn-korean-in-governance"
        path = ".agents/governance/example.md"
        heading = "## 문서 개요\n### 목적과 독자\n"
        self.assertNotIn(name, fired(path=path, text=heading + "English body.\n"))
        self.assertIn(name, fired(path=path, text="A 한국어 sentence.\n"))
        self.assertNotIn(name, fired(path=".agents/README.md", text="한국어\n"))


if __name__ == "__main__":
    unittest.main()
