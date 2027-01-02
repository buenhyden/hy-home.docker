from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from scripts.lib.hooks.tool_payload import PayloadError, decode_payload, edit_targets


class NativeEditPayloadTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_claude_absolute_and_relative_paths_share_identity(self) -> None:
        for path in ("file name.txt", str(self.root / "file name.txt")):
            with self.subTest(path=path):
                self.assertEqual(
                    (("file name.txt", "updated"),),
                    edit_targets(
                        self.root,
                        {
                            "tool_name": "Edit",
                            "tool_input": {"file_path": path, "new_string": "updated"},
                        },
                    ),
                )

    def test_claude_notebook_edit_is_a_recognized_edit(self) -> None:
        # C02: Claude's native NotebookEdit writes a file through notebook_path.
        self.assertEqual(
            (("analysis.ipynb", "print(1)"),),
            edit_targets(
                self.root,
                {
                    "tool_name": "NotebookEdit",
                    "tool_input": {
                        "notebook_path": str(self.root / "analysis.ipynb"),
                        "cell_id": "a1",
                        "new_source": "print(1)",
                    },
                },
            ),
        )
        with self.assertRaises(PayloadError):
            edit_targets(self.root, {"tool_name": "NotebookEdit", "tool_input": {}})
        decoy = {
            "file_path": "allowed.md",
            "notebook_path": "other.ipynb",
            "new_source": "x",
        }
        with self.assertRaises(PayloadError):
            edit_targets(self.root, {"tool_name": "NotebookEdit", "tool_input": decoy})

    def test_decoded_multifile_patch_keeps_each_replacement_and_move(self) -> None:
        patch = (
            "*** Begin Patch\n*** Add File: first.txt\n+first\n"
            "*** Update File: old.txt\n*** Move to: new name.txt\n@@\n-old\n+new\n"
            "*** Delete File: deleted.txt\n*** End Patch"
        )
        data = decode_payload(
            json.dumps(
                {
                    "tool_name": "apply_patch",
                    "tool_input": {"command": patch},
                }
            )
        )
        self.assertEqual(
            (
                ("first.txt", "first"),
                ("old.txt", "new"),
                ("new name.txt", "new"),
                ("deleted.txt", ""),
            ),
            edit_targets(self.root, data),
        )

    def test_codex_exec_patch_maps_to_the_same_targets(self) -> None:
        """Codex 0.167 code mode wraps apply_patch in one `exec` call (E34)."""
        absolute = str(self.root / "infra/README.md")
        code = (
            "const r = await tools.apply_patch("
            + json.dumps(
                f"*** Begin Patch\n*** Update File: {absolute}\n@@\n+x\n*** End Patch"
            )
            + ");\ntext(r);\n"
        )
        template = "await tools.apply_patch(`*** Begin Patch\n*** Add File: a.txt\n+a\n*** End Patch`)"
        cases = {
            "raw string input": (code, (("infra/README.md", "x"),)),
            "object input": ({"input": code}, (("infra/README.md", "x"),)),
            "template literal": ({"input": template}, (("a.txt", "a"),)),
            "no patch": ({"input": "await tools.exec_command({cmd: 'ls'})"}, ()),
            "ordinary words": (
                {
                    "input": "await tools.exec_command({cmd: 'git commit -m "
                    '"Call this. Apply with care; self.check"\'})'
                },
                (),
            ),
        }
        for label, (tool_input, expected) in cases.items():
            with self.subTest(label):
                self.assertEqual(
                    expected,
                    edit_targets(
                        self.root, {"tool_name": "exec", "tool_input": tool_input}
                    ),
                )
        patch = '"*** Begin Patch\\n*** Add File: a.txt\\n+a\\n*** End Patch"'
        for label, tool_input in {
            "single-quoted": "tools.apply_patch('*** Begin Patch\\n*** Add File: a\\n+a\\n*** End Patch')",
            "interpolated": "tools.apply_patch(`*** Begin Patch\n*** Add File: ${p}\n+a\n*** End Patch`)",
            "split marker": 'tools.apply_patch("*** Begin " + "Patch\\n*** Add File: a\\n+a\\n*** End Patch")',
            "variable": f"const p = {patch}; await tools.apply_patch(p)",
            "alias": f"const f = tools.apply_patch; await f({patch})",
            "optional call": f"await tools?.apply_patch({patch})",
            "dynamic access": f'await tools["apply" + "_patch"]({patch})',
            "tools as value": f"await Object.values(tools)[0]({patch})",
            "reflection": f'await Reflect.get(tools, "apply" + "_patch")({patch})',
            "destructuring": f"const {{apply_patch: f}} = tools; await f({patch})",
            "eval": "eval('tools.apply' + '_patch(p)')",
            "template CR header": "tools.apply_patch(`*** Begin Patch\n*** Add File: a\n+x\r*** Add File: b\n+y\n*** End Patch`)",
            "escaped tools": f"await \\u0074ools.apply\\u005fpatch({patch})",
            "constructor": "({}).constructor.constructor('return to' + 'ols')()",
            "arrow constructor": "(() => 0).constructor('return t' + 'ools')()",
            "unknown input shape": {"a": "x", "b": "y"},
            "template U+2028": "tools.apply_patch(`*** Begin Patch\n*** Add File: a\n+x\u2028y\n*** End Patch`)",
            "identifier escape": f"await tools.apply\\u005fpatch({patch})",
            "mention in text": "await tools.exec_command({cmd: 'rg apply_patch'})",
            "outside root": code.replace(absolute, "/etc/passwd"),
        }.items():
            with self.subTest(label), self.assertRaises(PayloadError):
                edit_targets(self.root, {"tool_name": "exec", "tool_input": tool_input})

    def test_codex_exec_inspection_stays_bounded(self) -> None:
        import time

        unterminated = 'tools.apply_patch("' + '\\"' * 20
        for count in (64, 65):
            code = unterminated * count + "x" * (900 * 1024)
            started = time.process_time()
            with self.subTest(count=count), self.assertRaises(PayloadError):
                edit_targets(self.root, {"tool_name": "exec", "tool_input": code})
            self.assertLess(time.process_time() - started, 2.0)

    def test_session_scratchpad_is_not_a_repository_target(self) -> None:
        scratch = "/tmp/claude-1000/-home-user-repo/0123abcd/scratchpad/run/final.md"
        self.assertEqual(
            (),
            edit_targets(
                self.root, {"tool_name": "Write", "tool_input": {"file_path": scratch}}
            ),
        )
        for path in (
            "/tmp/claude-1000/-home-user-repo/0123abcd/scratchpad/../escape.md",
            "/tmp/claude-1000/-home-user-repo/0123abcd/notes.md",
            "/tmp/claude-1000/scratchpad/final.md",
        ):
            with self.subTest(path=path), self.assertRaises(PayloadError):
                edit_targets(
                    self.root, {"tool_name": "Write", "tool_input": {"file_path": path}}
                )

    def test_antigravity_artifact_dir_is_not_a_repository_target(self) -> None:
        app_dir = tempfile.TemporaryDirectory()
        self.addCleanup(app_dir.cleanup)
        base = Path(app_dir.name).resolve().as_posix()
        conv_id = "3d642c0d-3b13-4bf4-a715-7b37544965d4"
        artifact = f"{base}/brain/{conv_id}/report.md"
        nested = f"{base}/brain/{conv_id}/scratch/notes.md"
        env = {
            "ANTIGRAVITY_APP_DATA_DIR": base,
            "ANTIGRAVITY_CONVERSATION_ID": conv_id,
        }
        with unittest.mock.patch.dict(os.environ, env, clear=False):
            for allowed in (artifact, nested):
                with self.subTest(allowed=allowed):
                    self.assertEqual(
                        (),
                        edit_targets(
                            self.root,
                            {
                                "tool_name": "Write",
                                "tool_input": {"file_path": allowed},
                            },
                        ),
                    )
            for refused in (
                f"{base}/brain/{conv_id}",
                f"{base}/brain/{conv_id}/../other/report.md",
                f"{base}/brain/other-conversation-id/report.md",
                f"{base}/settings.json",
            ):
                with self.subTest(refused=refused), self.assertRaises(PayloadError):
                    edit_targets(
                        self.root,
                        {"tool_name": "Write", "tool_input": {"file_path": refused}},
                    )
            # A symlink inside the brain dir cannot escape outside it.
            brain = Path(base) / "brain" / conv_id
            brain.mkdir(parents=True)
            link = brain / "escape"
            link.symlink_to("/tmp")
            with self.assertRaises(PayloadError):
                edit_targets(
                    self.root,
                    {
                        "tool_name": "Write",
                        "tool_input": {"file_path": f"{link.as_posix()}/pwn.md"},
                    },
                )
        # Without the env vars, the same path is refused.
        with unittest.mock.patch.dict(
            os.environ,
            {"ANTIGRAVITY_APP_DATA_DIR": "", "ANTIGRAVITY_CONVERSATION_ID": ""},
            clear=False,
        ):
            with self.assertRaises(PayloadError):
                edit_targets(
                    self.root,
                    {"tool_name": "Write", "tool_input": {"file_path": artifact}},
                )

    def test_a_repository_inside_a_scratchpad_is_still_guarded(self) -> None:
        """Only scratch files outside the project root are exempt."""
        from scripts.lib.hooks import tool_payload

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name).resolve()
        repo = base / "scratchpad/clone"
        repo.mkdir(parents=True)
        scratch = re.compile(re.escape(base.as_posix()) + r"/scratchpad/[^/].*")
        inside = (repo / "docs/page.md").as_posix()
        outside = (base / "scratchpad/notes.md").as_posix()
        with unittest.mock.patch.object(tool_payload, "_SESSION_SCRATCHPAD", scratch):
            for tool, data in (
                ("Write", {"file_path": inside, "content": "x"}),
                (
                    "apply_patch",
                    {
                        "command": f"*** Begin Patch\n*** Add File: {inside}\n+x\n*** End Patch"
                    },
                ),
            ):
                with self.subTest(tool=tool):
                    targets = edit_targets(
                        repo, {"tool_name": tool, "tool_input": data}
                    )
                    self.assertEqual(["docs/page.md"], [path for path, _ in targets])
            self.assertEqual(
                (),
                edit_targets(
                    repo, {"tool_name": "Write", "tool_input": {"file_path": outside}}
                ),
            )

    def test_native_memory_files_are_not_exempt(self) -> None:
        """Native memory is off; its directory is outside the project like any other."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        home = Path(directory.name).resolve().as_posix()
        slug = re.sub(r"[^A-Za-z0-9]", "-", self.root.as_posix())
        memory = f"{home}/.claude/projects/{slug}/memory"
        Path(memory).mkdir(parents=True)
        with unittest.mock.patch.dict(os.environ, {"HOME": home}):
            for path in (f"{memory}/MEMORY.md", f"{memory}/note.md"):
                with self.subTest(path=path), self.assertRaises(PayloadError):
                    edit_targets(
                        self.root,
                        {"tool_name": "Write", "tool_input": {"file_path": path}},
                    )

    def test_shared_memory_store_is_written_only_by_its_cli(self) -> None:
        store = self.root / ".workspace-memory"
        store.mkdir()
        (store / "memory.sqlite3").write_bytes(b"")
        for path in (
            ".workspace-memory/memory.sqlite3",
            str(store / "memory.sqlite3"),
            ".workspace-memory/notes.md",
        ):
            with self.subTest(path=path):
                with self.assertRaisesRegex(PayloadError, "memory CLI"):
                    edit_targets(
                        self.root,
                        {"tool_name": "Edit", "tool_input": {"file_path": path}},
                    )

    def test_unsafe_paths_fail_before_consumers_can_write(self) -> None:
        outside = self.root.parent / "outside.txt"
        (self.root / "link").symlink_to(self.root.parent, target_is_directory=True)
        (self.root / "file.txt").write_text("unchanged")
        os.link(self.root / "file.txt", self.root / "hardlink.txt")
        (self.root / "directory").mkdir()
        for path in (
            str(outside),
            "../escape",
            "./file.txt",
            "a/../b",
            "a//b",
            "bad\\path",
            "bad\npath",
            "link/outside",
            "hardlink.txt",
            "directory",
            str(self.root / "link/outside"),
        ):
            with self.subTest(path=path), self.assertRaises(PayloadError):
                edit_targets(
                    self.root,
                    {
                        "tool_name": "Write",
                        "tool_input": {"file_path": path},
                    },
                )
        self.assertEqual("unchanged", (self.root / "file.txt").read_text())

    def test_matched_edit_tools_fail_closed_without_targets(self) -> None:
        for name in ("Write", "Edit", "MultiEdit", "apply_patch", "ApplyPatch"):
            with self.subTest(name=name), self.assertRaises(PayloadError):
                edit_targets(self.root, {"tool_name": name, "tool_input": {}})
        self.assertEqual((), edit_targets(self.root, {"tool_name": "Bash"}))

    def test_invalid_json_and_payload_bounds_fail_closed(self) -> None:
        for raw in ("{", "[]", "x" * (1024 * 1024 + 1)):
            with self.subTest(size=len(raw)), self.assertRaises(PayloadError):
                decode_payload(raw)
        for command in (
            "",
            "*** Begin Patch\n*** End Patch",
            "*** Begin Patch\n*** Add File: a\n+x\n*** Unknown: b\n*** End Patch",
        ):
            with self.subTest(command=command), self.assertRaises(PayloadError):
                edit_targets(
                    self.root,
                    {
                        "tool_name": "apply_patch",
                        "tool_input": {"command": command},
                    },
                )

    def test_nested_edits_keep_path_text_pairing(self) -> None:
        self.assertEqual(
            (("a", "one"), ("b", "two")),
            edit_targets(
                self.root,
                {
                    "tool_name": "MultiEdit",
                    "tool_input": {
                        "edits": [
                            {"file_path": "a", "new_string": "one"},
                            {"path": "b", "new_text": "two"},
                        ],
                    },
                },
            ),
        )

    def test_invalid_record_cannot_hide_behind_a_valid_edit(self) -> None:
        for invalid in (
            None,
            42,
            {},
            {"file_path": 42},
            {"file_path": "bad", "new_string": 42},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(PayloadError):
                edit_targets(
                    self.root,
                    {
                        "tool_name": "MultiEdit",
                        "tool_input": {
                            "edits": [
                                {"file_path": "safe", "new_string": "ok"},
                                invalid,
                            ],
                        },
                    },
                )
        for value in ("", None, 42):
            with self.subTest(inherited=value), self.assertRaises(PayloadError):
                edit_targets(
                    self.root,
                    {
                        "tool_name": "MultiEdit",
                        "tool_input": {
                            "file_path": "parent",
                            "edits": [{"file_path": value, "new_string": "no"}],
                        },
                    },
                )
        self.assertEqual(
            (("parent", ""), ("parent", "yes")),
            edit_targets(
                self.root,
                {
                    "tool_name": "MultiEdit",
                    "tool_input": {
                        "file_path": "parent",
                        "edits": [{"new_string": "yes"}],
                    },
                },
            ),
        )

    def test_patch_uses_lf_records_and_preserves_unicode_filename(self) -> None:
        path = "compose\u2028*** Update File: ordinary.yml"
        self.assertEqual(
            ((path, "value"),),
            edit_targets(
                self.root,
                {
                    "tool_name": "apply_patch",
                    "tool_input": {
                        "command": f"*** Begin Patch\n*** Add File: {path}\n+value\n*** End Patch\n"
                    },
                },
            ),
        )

    def test_native_patch_envelope_allows_outer_whitespace(self) -> None:
        for before, after in (
            ("\n", "\n\n"),
            ("  ", " \n \n"),
            ("\t", "\t"),
            ("\v", "\f"),
            ("\u00a0", "\u00a0"),
        ):
            with self.subTest(before=before, after=after):
                self.assertEqual(
                    (("a", "new"),),
                    edit_targets(
                        self.root,
                        {
                            "tool_name": "apply_patch",
                            "tool_input": {
                                "command": before
                                + "*** Begin Patch\n*** Add File: a\n+new\n*** End Patch"
                                + after,
                            },
                        },
                    ),
                )

    def test_native_patch_envelope_rejects_non_native_controls(self) -> None:
        for control in ("\x1c", "\x1d", "\x1e", "\x1f"):
            with self.subTest(control=control), self.assertRaises(PayloadError):
                edit_targets(
                    self.root,
                    {
                        "tool_name": "apply_patch",
                        "tool_input": {
                            "command": control
                            + "*** Begin Patch\n*** Add File: a\n+new\n*** End Patch"
                            + control
                        },
                    },
                )

    def test_target_limit_is_checked_before_expansion(self) -> None:
        for count in (256, 257):
            payload = {
                "tool_name": "Write",
                "tool_input": {"files": [f"file-{i}" for i in range(count)]},
            }
            if count == 256:
                self.assertEqual(count, len(edit_targets(self.root, payload)))
            else:
                with self.assertRaises(PayloadError):
                    edit_targets(self.root, payload)
            patch = (
                "*** Begin Patch\n"
                + "".join(
                    f"*** Add File: file-{index}\n+value\n" for index in range(count)
                )
                + "*** End Patch"
            )
            payload = {"tool_name": "apply_patch", "tool_input": {"command": patch}}
            if count == 256:
                self.assertEqual(count, len(edit_targets(self.root, payload)))
            else:
                with self.assertRaises(PayloadError):
                    edit_targets(self.root, payload)
        with self.assertRaises(PayloadError):
            edit_targets(
                self.root,
                {
                    "tool_name": "apply_patch",
                    "tool_input": {
                        "command": "*** Begin Patch\n*** Update File: old\n"
                        + "*** Move to: new\n" * 400
                        + "+a\n+b\n*** End Patch",
                    },
                },
            )

    def test_patch_operation_grammar_rejects_empty_or_misplaced_records(self) -> None:
        for body in (
            "*** Update File: a\n*** Add File: b\n+x",
            "*** Delete File: a\n-old",
            "*** Update File: a\n@@\n-old\n+new\n*** Move to: b",
            "*** Update File: a\n*** Move to: b",
            "*** Update File: a\n@@",
            "*** Update File: a\n*** End of File",
            "*** Add File: a\n-old",
            "*** Update File: a\n@@foo\n-old\n+new",
            "*** Update File: a\n@@@\n-old\n+new",
            "*** Update File: a\n@@\n@@\n-old\n+new",
            "*** Update File: a\n-old\n+new\n@@",
            "*** Update File: a\n-old\n+new\n@@\n*** End of File",
            "*** Update File: a\n-old\n+new\n*** End of File\n*** End of File",
        ):
            with self.subTest(body=body), self.assertRaises(PayloadError):
                edit_targets(
                    self.root,
                    {
                        "tool_name": "apply_patch",
                        "tool_input": {
                            "command": f"*** Begin Patch\n{body}\n*** End Patch",
                        },
                    },
                )
        for body in (
            "-old\n+new",
            " old",
            "+new",
            "*** Move to: b\n-old\n+new",
            "@@\n-old\n+new\n\n end",
        ):
            with self.subTest(valid=body):
                self.assertTrue(
                    edit_targets(
                        self.root,
                        {
                            "tool_name": "apply_patch",
                            "tool_input": {
                                "command": f"*** Begin Patch\n*** Update File: a\n{body}\n*** End Patch",
                            },
                        },
                    )
                )

    def test_forbidden_agent_surfaces_and_instruction_files_fail_closed(self) -> None:
        forbidden_paths = (
            ".agent/rules/foo.md",
            ".gemini/settings.json",
            ".cursor/rules/foo.mdc",
            ".windsurf/rules/foo.md",
            ".workspace/stale.md",
            "docs/02.architecture/01.descriptions/foo.md",
            "GEMINI.md",
            "AGENTS.override.md",
            "CLAUDE.local.md",
            "CODEX.md",
            "sub/GEMINI.md",
            ".worktrees/wt-1/GEMINI.md",
            ".worktrees/wt-1/.gemini/settings.json",
            ".worktrees/wt-1/docs/02.architecture/README.md",
        )
        for path in forbidden_paths:
            with self.subTest(forbidden=path), self.assertRaises(PayloadError):
                edit_targets(
                    self.root,
                    {"tool_name": "Write", "tool_input": {"file_path": path}},
                )
        allowed_paths = (
            ".agents/config/workspace-profile.yaml",
            ".claude/settings.json",
            ".codex/config.toml",
            "AGENTS.md",
            "CLAUDE.md",
            "docs/00.workspace/02.architecture/01.descriptions/0001-overview.md",
            ".worktrees/wt-1/AGENTS.md",
        )
        for path in allowed_paths:
            with self.subTest(allowed=path):
                self.assertEqual(
                    ((path, ""),),
                    edit_targets(
                        self.root,
                        {"tool_name": "Write", "tool_input": {"file_path": path}},
                    ),
                )
