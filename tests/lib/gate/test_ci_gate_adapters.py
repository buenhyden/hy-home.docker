from __future__ import annotations

import ast
import fcntl
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import unittest
from collections.abc import Mapping
from unittest import mock

from scripts.lib.gate import ci_gate_adapters as adapters
from tests.lib.gate.subprocess_support import root_owned_system_git_fixture

ROOT = pathlib.Path(__file__).resolve().parents[3]
REAL_SUBPROCESS_RUN = subprocess.run
EXPECTED_SUBCOMMANDS = (
    "verify-metadata-base",
    "check-diff-hygiene",
    "check-shell-syntax",
    "run-unittest",
    "run-npm",
    "run-opsflow-smtp-npm",
    "check-commit-range",
    "install-playwright",
    "run-zizmor-sarif",
)


class ChildRecorder:
    def __init__(
        self,
        results: list[subprocess.CompletedProcess[bytes]] | None = None,
    ) -> None:
        self.calls: list[tuple[tuple[str, ...], dict[str, object]]] = []
        self.results = list(results or [])

    def __call__(
        self,
        argv: tuple[str, ...],
        **kwargs: object,
    ) -> subprocess.CompletedProcess[bytes]:
        self.calls.append((argv, kwargs))
        if self.results:
            return self.results.pop(0)
        stderr = b"Ran 1 test in 0.001s\n\nOK\n" if "unittest" in argv else b""
        return subprocess.CompletedProcess(argv, 0, b"", stderr)


class CiGateAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temporary.name).resolve()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def run_with_recorder(
        self,
        argv: tuple[str, ...],
        *,
        environ: dict[str, str] | None = None,
        results: list[subprocess.CompletedProcess[bytes]] | None = None,
    ) -> tuple[int, ChildRecorder]:
        recorder = ChildRecorder(results)
        with (
            mock.patch.object(
                adapters,
                "_run_child",
                side_effect=recorder,
                create=True,
            ),
            mock.patch.object(sys, "stdout", io.StringIO()),
            mock.patch.object(sys, "stderr", io.StringIO()),
        ):
            result = adapters.run_adapter(
                self.root,
                argv,
                environ or {"PATH": "/usr/bin"},
            )
        return result, recorder

    def git(self, *arguments: str) -> str:
        result = REAL_SUBPROCESS_RUN(
            ("git", *arguments),
            cwd=self.root,
            env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"},
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()

    def create_opsflow_package(self) -> pathlib.Path:
        package = (
            self.root
            / "infra/07-workflow/n8n/workloads/manifest-outbox-notifier"
            / "nodes/OpsflowSmtp"
        )
        package.mkdir(parents=True, exist_ok=True)
        for relative in adapters._OPSFLOW_SMTP_FROZEN_PACKAGE_INPUTS:
            target = package.joinpath(*relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes("/".join(relative).encode("utf-8"))
        for relative in adapters._OPSFLOW_SMTP_FROZEN_ROOT_INPUTS:
            target = self.root.joinpath(*relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes("/".join(relative).encode("utf-8"))
        return package

    def synthetic_merge_with_whitespace(self) -> tuple[str, str]:
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Diagnostic")
        self.git("config", "user.email", "diagnostic@example.invalid")
        self.git("commit", "--allow-empty", "-qm", "chore: Establish common base")
        self.git("switch", "-q", "-c", "feature")
        (self.root / "candidate.txt").write_text("trailing whitespace \n")
        self.git("add", "candidate.txt")
        self.git("commit", "-qm", "fix(ci): Preserve candidate range")
        head = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "main")
        self.git("commit", "--allow-empty", "-qm", "chore: Advance target")
        base = self.git("rev-parse", "HEAD")
        self.git("merge", "--no-ff", "feature", "-qm", f"Merge {head} into {base}")
        return base, head

    def test_closed_subcommand_catalog_is_exact(self) -> None:
        self.assertEqual(EXPECTED_SUBCOMMANDS, adapters.SUBCOMMANDS)
        self.assertFalse(
            pathlib.Path("scripts/validation/recommend-qa-gates.sh").exists()
        )

    def test_verify_metadata_base_uses_two_literal_git_vectors(self) -> None:
        result, recorder = self.run_with_recorder(
            ("verify-metadata-base",),
            environ={
                "PATH": "/usr/bin",
                "TEMPLATE_GATE_BASE": "0123456789abcdef0123456789abcdef01234567",
            },
        )
        self.assertEqual(0, result)
        self.assertEqual(
            [
                (
                    "git",
                    "cat-file",
                    "-e",
                    "0123456789abcdef0123456789abcdef01234567^{commit}",
                ),
                (
                    "git",
                    "merge-base",
                    "HEAD",
                    "0123456789abcdef0123456789abcdef01234567",
                ),
            ],
            [call[0] for call in recorder.calls],
        )

    def test_check_diff_hygiene_uses_literal_git_diff(self) -> None:
        result, recorder = self.run_with_recorder(("check-diff-hygiene",))
        self.assertEqual(0, result)
        self.assertEqual(
            [("git", "diff", "--check")],
            [call[0] for call in recorder.calls],
        )
        self._assert_descriptor_root_is_passed_to_adapter_children()

    def test_pr_diff_hygiene_checks_the_authenticated_candidate_range(self) -> None:
        base = "1" * 40
        head = "2" * 40
        merge = "3" * 40
        common = "4" * 40
        result, recorder = self.run_with_recorder(
            ("check-diff-hygiene",),
            environ={"PATH": "/usr/bin", "PR_BASE_SHA": base, "PR_HEAD_SHA": head},
            results=[
                subprocess.CompletedProcess(
                    (), 0, f"{merge} {base} {head}\n".encode(), b""
                ),
                subprocess.CompletedProcess((), 0, f"{common}\n".encode(), b""),
                subprocess.CompletedProcess((), 0, b"1\n", b""),
                subprocess.CompletedProcess((), 0, b"", b""),
            ],
        )
        self.assertEqual(0, result)
        self.assertEqual(
            [
                ("git", "rev-list", "--parents", "--max-count=1", "HEAD"),
                ("git", "merge-base", base, head),
                ("git", "rev-list", "--count", f"{base}..{head}"),
                ("git", "diff", "--check", f"{common}..{head}"),
            ],
            [call[0] for call in recorder.calls],
        )

    def test_pr_range_rejects_wrong_merge_parents_and_empty_history(self) -> None:
        base = "1" * 40
        head = "2" * 40
        merge = "3" * 40
        common = "4" * 40
        cases = (
            (
                "swapped-parents",
                [
                    subprocess.CompletedProcess(
                        (), 0, f"{merge} {head} {base}\n".encode(), b""
                    )
                ],
            ),
            (
                "third-parent",
                [
                    subprocess.CompletedProcess(
                        (), 0, f"{merge} {base} {head} {'5' * 40}\n".encode(), b""
                    )
                ],
            ),
            (
                "empty-range",
                [
                    subprocess.CompletedProcess(
                        (), 0, f"{merge} {base} {head}\n".encode(), b""
                    ),
                    subprocess.CompletedProcess((), 0, f"{common}\n".encode(), b""),
                    subprocess.CompletedProcess((), 0, b"0\n", b""),
                ],
            ),
        )
        for label, results in cases:
            with (
                self.subTest(label=label),
                mock.patch.object(
                    adapters,
                    "_run_child",
                    side_effect=ChildRecorder(results),
                ),
                self.assertRaises(adapters.AdapterError) as caught,
            ):
                adapters.run_adapter(
                    self.root,
                    ("check-diff-hygiene",),
                    {
                        "PATH": "/usr/bin",
                        "PR_BASE_SHA": base,
                        "PR_HEAD_SHA": head,
                    },
                )
            self.assertEqual(
                "ci-gate-adapter-pull-request-range", caught.exception.code
            )

    def test_check_shell_syntax_checks_each_nul_tracked_path_once(
        self,
    ) -> None:
        result, recorder = self.run_with_recorder(
            ("check-shell-syntax",),
            results=[
                subprocess.CompletedProcess(
                    ("git",),
                    0,
                    b"scripts/b.sh\0.claude/hooks/c.sh\0",
                    b"",
                ),
                subprocess.CompletedProcess(("bash",), 0, b"", b""),
                subprocess.CompletedProcess(("bash",), 0, b"", b""),
            ],
        )
        self.assertEqual(0, result)
        self.assertEqual(
            [
                (
                    "git",
                    "ls-files",
                    "-z",
                    "--",
                    "scripts/**/*.sh",
                    ".claude/hooks/*.sh",
                ),
                ("bash", "-n", "scripts/b.sh"),
                ("bash", "-n", ".claude/hooks/c.sh"),
            ],
            [call[0] for call in recorder.calls],
        )

    def test_check_shell_syntax_preserves_empty_and_inventory_failure(self) -> None:
        for label, inventory, expected in (
            ("empty", subprocess.CompletedProcess(("git",), 0, b"", b""), 0),
            ("git-failure", subprocess.CompletedProcess(("git",), 9, b"", b""), 9),
        ):
            with self.subTest(label=label):
                result, recorder = self.run_with_recorder(
                    ("check-shell-syntax",), results=[inventory]
                )
                self.assertEqual(expected, result)
                self.assertEqual(1, len(recorder.calls))

    def test_check_shell_syntax_fails_on_a_later_real_bash_input(self) -> None:
        scripts = self.root / "scripts"
        scripts.mkdir()
        (scripts / "valid.sh").write_text("touch syntax-ran\n", encoding="utf-8")
        (scripts / "invalid.sh").write_text("if true; then\n", encoding="utf-8")

        def tracked_then_real_bash(
            argv: tuple[str, ...], **_kwargs: object
        ) -> subprocess.CompletedProcess[bytes]:
            if argv[0] == "git":
                return subprocess.CompletedProcess(
                    argv,
                    0,
                    b"scripts/valid.sh\0scripts/invalid.sh\0",
                    b"",
                )
            return REAL_SUBPROCESS_RUN(
                argv,
                cwd=self.root,
                env={"PATH": "/usr/bin", "LANG": "C"},
                capture_output=True,
            )

        with mock.patch.object(
            adapters, "_run_child", side_effect=tracked_then_real_bash
        ):
            result = adapters.run_adapter(
                self.root,
                ("check-shell-syntax",),
                {"PATH": "/usr/bin", "LANG": "C"},
            )
        self.assertNotEqual(0, result)
        self.assertFalse((self.root / "syntax-ran").exists())

    def test_check_shell_syntax_stops_after_the_first_failure(self) -> None:
        result, recorder = self.run_with_recorder(
            ("check-shell-syntax",),
            results=[
                subprocess.CompletedProcess(
                    ("git",),
                    0,
                    b"scripts/a.sh\0scripts/b.sh\0scripts/c.sh\0",
                    b"",
                ),
                subprocess.CompletedProcess(("bash",), 0, b"", b""),
                subprocess.CompletedProcess(("bash",), 7, b"", b"invalid"),
            ],
        )
        self.assertEqual(7, result)
        self.assertEqual(
            [
                (
                    "git",
                    "ls-files",
                    "-z",
                    "--",
                    "scripts/**/*.sh",
                    ".claude/hooks/*.sh",
                ),
                ("bash", "-n", "scripts/a.sh"),
                ("bash", "-n", "scripts/b.sh"),
            ],
            [call[0] for call in recorder.calls],
        )

    def test_run_unittest_is_admitted_only_in_the_local_context(self) -> None:
        argv = ("run-unittest", "tests.validation.test_one", "-v")
        self.assertTrue(adapters.admits_adapter_invocation(argv, "local"))
        for context in ("pull_request", "push", "push_initial", "workflow_dispatch"):
            with self.subTest(context=context):
                self.assertFalse(adapters.admits_adapter_invocation(argv, context))

    def test_run_unittest_rejects_zero_tests_and_missing_execution_summary(self):
        for output in (b"Ran 0 tests in 0.000s\n\nOK\n", b"", b"OK\n"):
            with self.subTest(output=output):
                with self.assertRaises(adapters.AdapterError) as caught:
                    self.run_with_recorder(
                        ("run-unittest", "tests.validation.test_one", "-v"),
                        results=[subprocess.CompletedProcess((), 0, b"", output)],
                    )
                self.assertEqual("ci-gate-adapter-test-count", caught.exception.code)
        code, _ = self.run_with_recorder(
            ("run-unittest", "tests.validation.test_one", "-v"),
            results=[subprocess.CompletedProcess((), 2, b"", b"load failure")],
        )
        self.assertEqual(2, code)

    def test_required_unittest_gate_rejects_skipped_tests(self):
        with self.assertRaises(adapters.AdapterError) as caught:
            self.run_with_recorder(
                ("run-unittest", "tests.validation.test_one", "-v"),
                results=[
                    subprocess.CompletedProcess(
                        (), 0, b"", b"Ran 2 tests in 0.001s\n\nOK (skipped=1)\n"
                    )
                ],
            )
        self.assertEqual("ci-gate-adapter-tests-skipped", caught.exception.code)

    def test_run_unittest_reads_real_child_summary_and_emits_it_once(self) -> None:
        package = self.root / "tests/lib"
        package.mkdir(parents=True)
        (self.root / "tests/__init__.py").write_text("")
        (package / "__init__.py").write_text("")
        (package / "test_gate_fixture.py").write_text(
            "import unittest\nclass Fixture(unittest.TestCase):\n"
            "    def test_pass(self): self.assertTrue(True)\n"
        )
        output, errors = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(sys, "stdout", output),
            mock.patch.object(sys, "stderr", errors),
        ):
            result = adapters.run_adapter(
                self.root,
                ("run-unittest", "tests.lib.test_gate_fixture", "-v"),
                {"PATH": "/usr/bin"},
            )
        self.assertEqual(0, result)
        self.assertEqual(1, errors.getvalue().count("Ran 1 test in"))
        self.assertIn("\nOK\n", errors.getvalue())

    def test_run_unittest_streams_progress_before_child_exit(self) -> None:
        package = self.root / "tests/lib"
        package.mkdir(parents=True)
        (self.root / "tests/__init__.py").write_text("")
        (package / "__init__.py").write_text("")
        (package / "test_gate_fixture.py").write_text(
            "import time\nimport unittest\n"
            "class Fixture(unittest.TestCase):\n"
            "    def test_progress(self):\n"
            "        print('gate-progress-marker', flush=True)\n"
            "        time.sleep(0.5)\n"
        )
        output, errors = io.StringIO(), io.StringIO()
        result: list[int] = []

        def invoke() -> None:
            result.append(
                adapters.run_adapter(
                    self.root,
                    ("run-unittest", "tests.lib.test_gate_fixture", "-v"),
                    {"PATH": "/usr/bin"},
                )
            )

        with (
            mock.patch.object(sys, "stdout", output),
            mock.patch.object(sys, "stderr", errors),
        ):
            worker = threading.Thread(target=invoke)
            worker.start()
            deadline = time.monotonic() + 1.0
            selector_marker = (
                "ci-gate-adapter: starting unittest selector "
                "tests.lib.test_gate_fixture"
            )
            while selector_marker not in output.getvalue():
                if time.monotonic() >= deadline:
                    break
                time.sleep(0.01)
            self.assertIn(selector_marker, output.getvalue())
            self.assertNotIn("gate-progress-marker", output.getvalue())
            self.assertTrue(worker.is_alive())
            worker.join(timeout=2.0)

        self.assertFalse(worker.is_alive())
        self.assertEqual([0], result)
        self.assertIn("gate-progress-marker", output.getvalue())
        self.assertEqual(1, errors.getvalue().count("Ran 1 test in"))

    def test_run_unittest_parallel_preserves_order_and_first_failure(self) -> None:
        summary_ok = b"Ran 1 test in 0.001s\n\nOK\n"
        summary_fail = b"Ran 1 test in 0.001s\n\nFAILED (failures=1)\n"
        started: list[str] = []
        started_lock = threading.Lock()
        both_started = threading.Event()

        def fake_child(
            argv: tuple[str, ...],
            *,
            root: pathlib.Path,
            environ: Mapping[str, str],
            capture_output: bool = False,
            stdout: int | None = None,
        ) -> subprocess.CompletedProcess[bytes]:
            del root, environ, capture_output, stdout
            module = argv[3]
            with started_lock:
                started.append(module)
                if len(started) >= 2:
                    both_started.set()
            if module == "tests.lib.test_first":
                both_started.wait(timeout=1.0)
                return subprocess.CompletedProcess(
                    argv, 2, b"first-stdout\n", summary_fail
                )
            return subprocess.CompletedProcess(argv, 0, b"second-stdout\n", summary_ok)

        output, errors = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(adapters, "_run_child", side_effect=fake_child),
            mock.patch.object(sys, "stdout", output),
            mock.patch.object(sys, "stderr", errors),
        ):
            code = adapters.run_adapter(
                self.root,
                (
                    "run-unittest",
                    "tests.lib.test_first",
                    "tests.lib.test_second",
                    "-v",
                ),
                {"PATH": "/usr/bin"},
            )
        self.assertEqual(2, code)
        self.assertTrue(both_started.is_set())
        rendered = output.getvalue()
        self.assertLess(rendered.index("first-stdout"), rendered.index("second-stdout"))

    def test_run_unittest_bounds_aggregate_output_and_preserves_failure(self) -> None:
        module_one = "tests.validation.test_one"
        module_two = "tests.validation.test_two"
        summary = b"Ran 1 test in 0.001s\n\nOK\n"
        marker = f"ci-gate-adapter: starting unittest selector {module_one}\n"
        recorder = ChildRecorder()
        with (
            mock.patch.object(adapters, "_run_child", side_effect=recorder),
            mock.patch.object(adapters, "_MAX_CAPTURE_BYTES", len(marker) - 1),
            self.assertRaises(adapters.AdapterError) as marker_error,
        ):
            adapters.run_adapter(
                self.root,
                ("run-unittest", module_one, "-v"),
                {"PATH": "/usr/bin"},
            )
        self.assertEqual("ci-gate-adapter-output", marker_error.exception.code)
        self.assertEqual([], recorder.calls)

        too_much = b"x" * (adapters._MAX_CAPTURE_BYTES // 2 + 1)
        with self.assertRaises(adapters.AdapterError) as caught:
            self.run_with_recorder(
                ("run-unittest", module_one, module_two, "-v"),
                results=[
                    subprocess.CompletedProcess((), 0, too_much, summary),
                    subprocess.CompletedProcess((), 0, too_much, summary),
                ],
            )
        self.assertEqual("ci-gate-adapter-output", caught.exception.code)

        code, recorder = self.run_with_recorder(
            ("run-unittest", module_one, module_two, "-v"),
            results=[
                subprocess.CompletedProcess((), 7, b"", b"failed\n"),
                subprocess.CompletedProcess((), 0, b"", summary),
            ],
        )
        self.assertEqual(7, code)
        self.assertEqual(2, len(recorder.calls))

    def test_optional_runtime_skip_grammar_is_closed(self) -> None:
        module = "tests.lib.test_fixture"
        scope = module + ".Runtime"
        valid = ("run-unittest", module, "--optional-runtime-skips", scope, "-v")
        adapters.validate_adapter_argv(valid)
        for tail in (
            ("--optional-runtime-skips",),
            ("--optional-runtime-skips", module),
            ("--optional-runtime-skips", scope + ".test_one"),
            ("--optional-runtime-skips", "tests.lib.test_other.Runtime"),
            ("--optional-runtime-skips", scope, scope),
            ("--optional-runtime-skips", scope, "--optional-runtime-skips", scope),
        ):
            with self.subTest(tail=tail), self.assertRaises(adapters.AdapterError):
                adapters.validate_adapter_argv(("run-unittest", module, *tail, "-v"))

    def test_optional_runtime_skip_real_child_and_required_skip_failure(self) -> None:
        package = self.root / "tests/lib"
        package.mkdir(parents=True)
        (self.root / "tests/__init__.py").write_text("")
        (package / "__init__.py").write_text("")
        fixture = package / "test_fixture.py"
        source = (
            "import unittest\nclass Required(unittest.TestCase):\n"
            "    def test_pass(self): self.assertTrue(True)\n"
            "@unittest.skip('explicit opt-in required')\n"
            "class Runtime(unittest.TestCase):\n"
            "    def test_optional(self): pass\n"
        )
        argv = (
            "run-unittest",
            "tests.lib.test_fixture",
            "--optional-runtime-skips",
            "tests.lib.test_fixture.Runtime",
            "-v",
        )
        fixture.write_text(source)
        output, errors = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(sys, "stdout", output),
            mock.patch.object(sys, "stderr", errors),
        ):
            self.assertEqual(
                0, adapters.run_adapter(self.root, argv, {"PATH": "/usr/bin"})
            )
        self.assertEqual(1, errors.getvalue().count("Ran 2 tests in"))
        fixture.write_text(
            source.replace(
                "    def test_pass",
                "    @unittest.skip('required missing')\n    def test_pass",
            )
        )
        with (
            mock.patch.object(sys, "stdout", io.StringIO()),
            mock.patch.object(sys, "stderr", io.StringIO()),
        ):
            with self.assertRaises(adapters.AdapterError) as caught:
                adapters.run_adapter(self.root, argv, {"PATH": "/usr/bin"})
        self.assertEqual("ci-gate-adapter-tests-skipped", caught.exception.code)

    def test_optional_runtime_skip_receipts_must_match_exact_scopes(self) -> None:
        module = "tests.lib.test_fixture"
        scope = module + ".Runtime"
        argv = ("run-unittest", module, "--optional-runtime-skips", scope, "-v")
        receipt = (
            b"test_one (tests.lib.test_fixture.Runtime.test_one) ... skipped 'opt-in'\n"
        )
        summary = b"Ran 2 tests in 0.001s\n\nOK (skipped=1)\n"
        code, recorder = self.run_with_recorder(
            argv, results=[subprocess.CompletedProcess((), 0, b"", receipt + summary)]
        )
        self.assertEqual(0, code)
        self.assertEqual(
            ("python3", "-m", "unittest", module, "-v"), recorder.calls[0][0]
        )
        passed = b"test_one (tests.lib.test_fixture.Runtime.test_one) ... ok\nRan 1 test in 0.001s\n\nOK\n"
        code, _ = self.run_with_recorder(
            argv, results=[subprocess.CompletedProcess((), 0, b"", passed)]
        )
        self.assertEqual(0, code)  # Allowing a skip never requires one.
        for output in (
            summary,
            receipt + receipt + summary,
            receipt + summary.replace(b"skipped=1", b"skipped=2"),
            receipt.replace(b".Runtime.", b".RuntimeExtra.") + summary,
            b"Ran 1 test in 0.001s\n\nOK\n",
        ):
            with self.subTest(output=output), self.assertRaises(adapters.AdapterError):
                self.run_with_recorder(
                    argv, results=[subprocess.CompletedProcess((), 0, b"", output)]
                )
        code, _ = self.run_with_recorder(
            argv, results=[subprocess.CompletedProcess((), 3, b"", summary)]
        )
        self.assertEqual(3, code)

    def test_optional_runtime_multiline_skip_receipts_are_closed(self) -> None:
        module = "tests.lib.test_fixture"
        scope = module + ".Runtime"
        argv = ("run-unittest", module, "--optional-runtime-skips", scope, "-v")
        header = b"test_one (tests.lib.test_fixture.Runtime.test_one)\n"
        status = b"Native restore description. ... skipped 'opt-in'\n"
        summary = b"Ran 1 test in 0.001s\n\nOK (skipped=1)\n"
        code, _ = self.run_with_recorder(
            argv,
            results=[
                subprocess.CompletedProcess((), 0, b"", header + status + summary)
            ],
        )
        self.assertEqual(0, code)
        for output in (
            header.replace(b".Runtime.", b".RuntimeExtra.") + status + summary,
            header + status + status + summary,
            header + status.replace(b" ... ", b" .. ") + summary,
            header + summary,
        ):
            with self.subTest(output=output), self.assertRaises(adapters.AdapterError):
                self.run_with_recorder(
                    argv,
                    results=[subprocess.CompletedProcess((), 0, b"", output)],
                )

    def test_run_unittest_requires_modules_then_literal_verbose_flag(
        self,
    ) -> None:
        result, recorder = self.run_with_recorder(
            (
                "run-unittest",
                "tests.validation.test_one",
                "tests.validation.test_two.case",
                "-v",
            )
        )
        self.assertEqual(0, result)
        self.assertEqual(
            [
                (
                    "python3",
                    "-m",
                    "unittest",
                    "tests.validation.test_one",
                    "-v",
                ),
                (
                    "python3",
                    "-m",
                    "unittest",
                    "tests.validation.test_two.case",
                    "-v",
                ),
            ],
            [call[0] for call in recorder.calls],
        )
        self._assert_run_child_bounds_stdout_and_stderr_before_returning()
        self._assert_run_child_normalizes_spawn_error_without_payload()

    def test_run_unittest_accepts_exact_test_surfaces(self) -> None:
        modules = (
            "tests.validation.test_one",
            "tests.lib.hooks.test_tool_payload",
            "tests.lib.document_governance.test_metadata_validator",
            "tests.lib.gate.test_ci_gate_adapters",
            "tests.lib.gate.test_ci_gate_contract",
            "tests.lib.gate.test_github_workflow_contract",
            "tests.lib.ops.test_compose_core_readiness",
            "tests.lib.supply_chain.test_grype_db_seed",
        )
        for module in modules:
            with self.subTest(module=module):
                result, recorder = self.run_with_recorder(
                    ("run-unittest", module, "-v")
                )
                self.assertEqual(0, result)
                self.assertEqual(
                    ("python3", "-m", "unittest", module, "-v"),
                    recorder.calls[0][0],
                )

    def test_run_unittest_rejects_outside_empty_or_invalid_module_segments(
        self,
    ) -> None:
        for module in (
            "tests.other.test_escape",
            "tests.lib",
            "tests.lib..test_escape",
            "tests.lib.gate.test-ci_gate_adapters",
            "tests.lib.123bad",
            "tests.lib.gate.9module",
            "tests.validation.0case",
        ):
            with self.subTest(module=module):
                with self.assertRaises(adapters.AdapterError) as caught:
                    adapters.run_adapter(
                        self.root,
                        ("run-unittest", module, "-v"),
                        {"PATH": "/usr/bin"},
                    )
                self.assertEqual("ci-gate-adapter-arguments", caught.exception.code)

    def test_run_npm_accepts_only_three_closed_grammar_shapes(self) -> None:
        commands = (
            (
                "audit",
                "--audit-level=high",
                "--prefix",
                "labs/storybook/nextjs",
            ),
            ("ci", "--prefix", "labs/storybook/nextjs"),
            (
                "run",
                "build-storybook",
                "--prefix",
                "labs/storybook/nextjs",
            ),
        )
        for command in commands:
            with self.subTest(command=command):
                result, recorder = self.run_with_recorder(("run-npm", *command))
                self.assertEqual(0, result)
                self.assertEqual(("npm", *command), recorder.calls[0][0])

    def test_opsflow_smtp_npm_runs_only_fixed_operations_in_fixed_directory(
        self,
    ) -> None:
        package = self.create_opsflow_package()
        operations = {
            "install": ("npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"),
            "coverage": ("npm", "run", "test:coverage"),
            "audit-production": ("npm", "audit", "--omit=dev"),
            "pack": ("npm", "pack", "--dry-run", "--ignore-scripts", "--json"),
        }
        observed_fds: list[int] = []
        observed_argv: list[tuple[str, ...]] = []

        def record(
            argv: tuple[str, ...],
            **kwargs: object,
        ) -> subprocess.CompletedProcess[bytes]:
            child_root = pathlib.Path(kwargs["root"])  # type: ignore[arg-type]
            match = adapters._PROC_FD_ROOT.fullmatch(child_root.as_posix())
            self.assertIsNotNone(match)
            observed_fds.append(int(match.group(1)))  # type: ignore[union-attr]
            observed_argv.append(argv)
            self.assertTrue(child_root.samefile(package))
            self.assertEqual((observed_fds[-1],), adapters._root_pass_fds(child_root))
            self.assertNotIn("HYHOME_CI_GATE_ROOT", kwargs["environ"])  # type: ignore[operator]
            self.assertNotIn("inherited_fds", kwargs)
            return subprocess.CompletedProcess(argv, 0, b"", b"")

        with mock.patch.object(adapters, "_run_child", side_effect=record):
            for operation, expected in operations.items():
                with self.subTest(operation=operation):
                    self.assertEqual(
                        0,
                        adapters.run_adapter(
                            self.root,
                            ("run-opsflow-smtp-npm", operation),
                            {"PATH": "/usr/bin"},
                        ),
                    )
                    self.assertEqual(expected, observed_argv[-1])
        self.assertEqual(len(operations), len(observed_fds))
        for descriptor in observed_fds:
            with self.assertRaises(OSError):
                os.fstat(descriptor)

    def test_opsflow_smtp_npm_rejects_unbounded_arguments_and_local_context(
        self,
    ) -> None:
        for argv in (
            ("run-opsflow-smtp-npm",),
            ("run-opsflow-smtp-npm", "publish"),
            ("run-opsflow-smtp-npm", "audit", "--json"),
            ("run-opsflow-smtp-npm", "../OpsflowSmtp"),
        ):
            with self.subTest(argv=argv), self.assertRaises(adapters.AdapterError):
                adapters.validate_adapter_argv(argv)
        for operation in (
            "install",
            "coverage",
            "audit-production",
            "pack",
        ):
            argv = ("run-opsflow-smtp-npm", operation)
            adapters.validate_adapter_argv(argv)
            self.assertFalse(adapters.admits_adapter_invocation(argv, "local"))
            self.assertTrue(adapters.admits_adapter_invocation(argv, "pull_request"))

    def test_opsflow_smtp_npm_fails_closed_on_symlink_and_propagates_nonzero(
        self,
    ) -> None:
        parent = (
            self.root / "infra/07-workflow/n8n/workloads/manifest-outbox-notifier/nodes"
        )
        parent.mkdir(parents=True)
        outside = self.root / "outside"
        outside.mkdir()
        (parent / "OpsflowSmtp").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(adapters.AdapterError) as caught:
            adapters.run_adapter(
                self.root,
                ("run-opsflow-smtp-npm", "install"),
                {"PATH": "/usr/bin"},
            )
        self.assertEqual("ci-gate-adapter-opsflow-cwd", caught.exception.code)
        (parent / "OpsflowSmtp").unlink()
        self.create_opsflow_package()
        with mock.patch.object(
            adapters,
            "_run_child",
            return_value=subprocess.CompletedProcess(("npm",), 17, b"", b""),
        ):
            self.assertEqual(
                17,
                adapters.run_adapter(
                    self.root,
                    ("run-opsflow-smtp-npm", "coverage"),
                    {"PATH": "/usr/bin"},
                ),
            )

    def test_opsflow_smtp_coverage_rejects_frozen_input_mutation(self) -> None:
        for relative in (
            ("package-lock.json",),
            ("scripts", "lib", "gate", "ci_gate_adapters.py"),
        ):
            with self.subTest(relative=relative):
                package = self.create_opsflow_package()
                target = (
                    package.joinpath(*relative)
                    if len(relative) == 1
                    else self.root.joinpath(*relative)
                )

                def mutate(
                    argv: tuple[str, ...],
                    **_: object,
                ) -> subprocess.CompletedProcess[bytes]:
                    target.write_text("changed", encoding="utf-8")
                    return subprocess.CompletedProcess(argv, 0, b"", b"")

                with (
                    mock.patch.object(adapters, "_run_child", side_effect=mutate),
                    self.assertRaises(adapters.AdapterError) as caught,
                ):
                    adapters.run_adapter(
                        self.root,
                        ("run-opsflow-smtp-npm", "coverage"),
                        {"PATH": "/usr/bin"},
                    )
                self.assertEqual(
                    "ci-gate-adapter-opsflow-mutation", caught.exception.code
                )

    def test_check_commit_range_delegates_to_commitizen_with_bounded_base(
        self,
    ) -> None:
        (self.root / ".cz.toml").write_bytes((ROOT / ".cz.toml").read_bytes())
        base = "1" * 40
        head = "2" * 40
        merge = "3" * 40
        common = "4" * 40
        result, recorder = self.run_with_recorder(
            ("check-commit-range",),
            environ={"PATH": "/usr/bin", "PR_BASE_SHA": base, "PR_HEAD_SHA": head},
            results=[
                subprocess.CompletedProcess(
                    (), 0, f"{merge} {base} {head}\n".encode(), b""
                ),
                subprocess.CompletedProcess((), 0, f"{common}\n".encode(), b""),
                subprocess.CompletedProcess((), 0, b"1\n", b""),
                subprocess.CompletedProcess((), 0, b"feat: Add x\0", b""),
                subprocess.CompletedProcess((), 0, b"", b""),
            ],
        )
        self.assertEqual(0, result)
        self.assertEqual(
            [
                ("git", "rev-list", "--parents", "--max-count=1", "HEAD"),
                ("git", "merge-base", base, head),
                ("git", "rev-list", "--count", f"{base}..{head}"),
                ("git", "log", "--no-merges", "--format=%B%x00", f"{base}..{head}"),
                (
                    "cz",
                    "check",
                    "--rev-range",
                    f"{base}..{head}",
                    "--message-length-limit",
                    "75",
                ),
            ],
            [call[0] for call in recorder.calls],
        )
        for key in ("PR_BASE_SHA", "PR_HEAD_SHA"):
            for invalid in ("", "0" * 40, "main", "a" * 39):
                environment = {
                    "PATH": "/usr/bin",
                    "PR_BASE_SHA": base,
                    "PR_HEAD_SHA": head,
                    key: invalid,
                }
                with (
                    self.subTest(key=key, revision=invalid),
                    self.assertRaises(adapters.AdapterError) as caught,
                ):
                    adapters.run_adapter(
                        self.root, ("check-commit-range",), environment
                    )
                self.assertEqual(
                    "ci-gate-adapter-pull-request-range", caught.exception.code
                )
        with self.assertRaises(adapters.AdapterError) as identical:
            adapters.run_adapter(
                self.root,
                ("check-commit-range",),
                {"PATH": "/usr/bin", "PR_BASE_SHA": base, "PR_HEAD_SHA": base},
            )
        self.assertEqual("ci-gate-adapter-pull-request-range", identical.exception.code)

    def test_synthetic_merge_checks_head_commits_and_committed_whitespace(
        self,
    ) -> None:
        (self.root / ".cz.toml").write_bytes((ROOT / ".cz.toml").read_bytes())
        base, head = self.synthetic_merge_with_whitespace()
        environment = {
            "PATH": os.defpath,
            "PR_BASE_SHA": base,
            "PR_HEAD_SHA": head,
        }
        self.assertNotEqual(
            0,
            adapters.run_adapter(self.root, ("check-diff-hygiene",), environment),
        )
        actual_child = adapters._run_child
        commitizen_calls: list[tuple[str, ...]] = []

        def execute(argv: tuple[str, ...], **kwargs: object):
            if argv[:2] == ("cz", "check"):
                commitizen_calls.append(argv)
                return subprocess.CompletedProcess(argv, 0, b"", b"")
            return actual_child(argv, **kwargs)  # type: ignore[arg-type]

        with mock.patch.object(adapters, "_run_child", side_effect=execute):
            self.assertEqual(
                0,
                adapters.run_adapter(self.root, ("check-commit-range",), environment),
            )
        self.assertEqual(1, len(commitizen_calls))
        self.assertEqual(f"{base}..{head}", commitizen_calls[0][3])

    def synthetic_merge_with_feature_merge(
        self, *, single_parent_message: str | None
    ) -> tuple[str, str]:
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Diagnostic")
        self.git("config", "user.email", "diagnostic@example.invalid")
        self.git("commit", "--allow-empty", "-qm", "chore: Establish common base")
        self.git("switch", "-q", "-c", "feature")
        self.git("commit", "--allow-empty", "-qm", "fix(ci): Add feature work")
        self.git("switch", "-q", "main")
        self.git("commit", "--allow-empty", "-qm", "chore: Advance target")
        base = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "feature")
        if single_parent_message is None:
            self.git(
                "merge", "--no-ff", "main", "-qm", "Merge branch 'main' into feature"
            )
        else:
            message_file = self.root.parent / f"{self.root.name}.msg"
            message_file.write_bytes(single_parent_message.encode("utf-8"))
            self.git(
                "commit",
                "--allow-empty",
                "-q",
                "--cleanup=verbatim",
                "-F",
                str(message_file),
            )
        head = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "main")
        self.git("merge", "--no-ff", "feature", "-qm", "Synthetic candidate")
        return base, head

    def run_commit_range(self, *, single_parent_message: str | None) -> int:
        (self.root / ".cz.toml").write_bytes((ROOT / ".cz.toml").read_bytes())
        base, head = self.synthetic_merge_with_feature_merge(
            single_parent_message=single_parent_message
        )
        actual_child = adapters._run_child

        def execute(argv: tuple[str, ...], **kwargs: object):
            if argv[:2] == ("cz", "check"):  # commitizen exempts both by prefix
                return subprocess.CompletedProcess(argv, 0, b"", b"")
            return actual_child(argv, **kwargs)  # type: ignore[arg-type]

        with (
            mock.patch.object(adapters, "_run_child", side_effect=execute),
            mock.patch.object(sys, "stderr", io.StringIO()),
        ):
            return adapters.run_adapter(
                self.root,
                ("check-commit-range",),
                {"PATH": os.defpath, "PR_BASE_SHA": base, "PR_HEAD_SHA": head},
            )

    def test_commit_range_accepts_a_real_two_parent_update_merge(self) -> None:
        self.assertEqual(0, self.run_commit_range(single_parent_message=None))

    def test_commit_range_rejects_a_single_parent_merge_prefixed_commit(self) -> None:
        for message in (
            "Merge branch whatever\n",
            " Merge branch whatever\n",
            "\tMerge branch whatever\n",
            "\n\nMerge branch whatever\n",
            "\r\nMerge branch whatever\r\n",
            "  \r\n  Merge branch whatever\r\n",
            "Merge pull request #1 from o/b\n",
            "Merge\nbranch whatever\n",
            "Merge\r\nbranch whatever\r\n",
            "Merge pull\n request #1 from o/b\n",
            "\n  Merge\tbranch whatever\n",
        ):
            with self.subTest(message=message):
                self.root = pathlib.Path(
                    tempfile.mkdtemp(dir=self.temporary.name)
                ).resolve()
                self.assertNotEqual(
                    0, self.run_commit_range(single_parent_message=message)
                )

    def test_commit_contract_allows_only_git_automatic_merge_messages(self) -> None:
        commitizen = tomllib.loads((ROOT / ".cz.toml").read_text(encoding="utf-8"))[
            "tool"
        ]["commitizen"]
        prefixes = commitizen["allowed_prefixes"]
        pattern = re.compile(commitizen["customize"]["schema_pattern"])

        def accepted(message: str) -> bool:
            # commitizen cz check: any str.startswith(allowed_prefixes) match
            # skips the schema; everything else must match schema_pattern.
            return message.startswith(tuple(prefixes)) or bool(pattern.match(message))

        for message in (
            "Merge branch 'main' into feat/x",
            "Merge pull request #1 from o/b",
            "Merge remote-tracking branch 'origin/main' into feat/x",
            "feat(auth): Add login guard",
        ):
            with self.subTest(accepted=message):
                self.assertTrue(accepted(message))
        for message in (
            "update stuff",
            "merge: lowercase type",
            "Merged branch main",
            'Revert "feat: Add x"',
            "fixup! feat: Add x",
        ):
            with self.subTest(rejected=message):
                self.assertFalse(accepted(message))

    def test_commit_contract_translations_cover_every_canonical_type(self) -> None:
        commitizen = tomllib.loads((ROOT / ".cz.toml").read_text(encoding="utf-8"))[
            "tool"
        ]["commitizen"]
        customize = commitizen["customize"]
        expected_types = {
            "build",
            "chore",
            "ci",
            "deps",
            "docs",
            "feat",
            "fix",
            "perf",
            "refactor",
            "release",
            "revert",
            "style",
            "test",
        }
        self.assertEqual(expected_types, set(customize["change_type_map"]))
        choices = next(
            question["choices"]
            for question in customize["questions"]
            if question["name"] == "change_type"
        )
        self.assertEqual(expected_types, {choice["value"] for choice in choices})
        bump_pattern = re.compile(customize["bump_pattern"])

        def increment_for(message: str) -> str | None:
            increments = (None, "PATCH", "MINOR", "MAJOR")
            increment = None
            for line in message.splitlines():
                matched = bump_pattern.search(line)
                if matched is None:
                    continue
                candidate = next(
                    (
                        value
                        for key, value in customize["bump_map"].items()
                        if re.match(key, matched.group(1))
                    ),
                    None,
                )
                if increments.index(candidate) > increments.index(increment):
                    increment = candidate
            return increment

        bump_cases = (
            ("feat: Add endpoint", "MINOR"),
            ("fix(api): Correct endpoint", "PATCH"),
            ("fix(api!): Correct endpoint", "PATCH"),
            ("feat(api!v2): Add endpoint", "MINOR"),
            ("perf: Improve endpoint", "PATCH"),
            ("refactor: Simplify endpoint", "PATCH"),
            ("feat!: Remove endpoint", "MAJOR"),
            ("fix(api)!: Remove endpoint", "MAJOR"),
            ("chore!: Remove compatibility", "MAJOR"),
            (
                "\n\n".join(
                    (
                        "feat: Replace endpoint",
                        "BREAKING CHANGE: Clients must use the replacement",
                    )
                ),
                "MAJOR",
            ),
            (
                "\n\n".join(
                    (
                        "feat: Replace endpoint",
                        "BREAKING-CHANGE: Clients must use the replacement",
                    )
                ),
                "MAJOR",
            ),
            ("docs: Update endpoint guide", None),
        )
        for message, expected in bump_cases:
            with self.subTest(message=message):
                self.assertEqual(expected, increment_for(message))
        for change_type in expected_types:
            for header in (
                f"{change_type}!: Remove compatibility",
                f"{change_type}(api)!: Remove compatibility",
                f"{change_type}(api!)!: Remove compatibility",
            ):
                with self.subTest(breaking_header=header):
                    self.assertEqual("MAJOR", increment_for(header))

        def hook_pattern(name: str) -> re.Pattern[str]:
            source = (ROOT / ".agents/governance/hooks" / name).read_text(
                encoding="utf-8"
            )
            encoded = re.search(r"^pattern: (\".*\")$", source, re.MULTILINE)
            self.assertIsNotNone(encoded)
            return re.compile(ast.literal_eval(encoded.group(1)))

        commit_warning = hook_pattern("hookify.warn-conventional-commit.md")
        branch_warning = hook_pattern("hookify.warn-branch-naming.md")
        for change_type in expected_types:
            with self.subTest(hook="commit", change_type=change_type):
                self.assertIsNone(
                    commit_warning.search(f'git commit -m "{change_type}: Subject"')
                )
            with self.subTest(hook="branch", change_type=change_type):
                self.assertIsNone(
                    branch_warning.search(f"git switch -c {change_type}/topic")
                )
        self.assertIsNotNone(commit_warning.search('git commit -m "unknown: Subject"'))
        # Only the first message flag is the subject; later -m flags are body
        # paragraphs, and combined short flags such as -am also carry it.
        for command in (
            'git commit -m "docs: Subject" -m "Body paragraph."',
            'git commit -q -am "fix(ci): Subject" -m "Body paragraph."',
            "git commit -am 'feat(api): Subject'",
        ):
            with self.subTest(hook="commit", command=command):
                self.assertIsNone(commit_warning.search(command))
        for command in (
            'git commit -m "unknown: Subject" -m "docs: Body paragraph."',
            'git commit -q -am "unknown: Subject"',
        ):
            with self.subTest(hook="commit", command=command):
                self.assertIsNotNone(commit_warning.search(command))
        self.assertIsNotNone(branch_warning.search("git switch -c unknown/topic"))

    def test_check_commit_range_fails_closed_for_invalid_commit_contract(self) -> None:
        config = self.root / ".cz.toml"
        target = self.root / "target.toml"
        cases = ("missing", "malformed", "symlink")
        for case in cases:
            with self.subTest(case=case):
                config.unlink(missing_ok=True)
                target.unlink(missing_ok=True)
                if case == "malformed":
                    config.write_text("not valid toml =", encoding="utf-8")
                elif case == "symlink":
                    target.write_bytes((ROOT / ".cz.toml").read_bytes())
                    config.symlink_to(target.name)
                with self.assertRaises(adapters.AdapterError) as caught:
                    adapters.run_adapter(
                        self.root,
                        ("check-commit-range",),
                        {
                            "PATH": "/usr/bin",
                            "PR_BASE_SHA": "0123456789abcdef0123456789abcdef01234567",
                        },
                    )
                self.assertEqual("ci-gate-adapter-git-flow", caught.exception.code)

    def test_authored_commit_examples_match_the_canonical_schema(self) -> None:
        config = tomllib.loads((ROOT / ".cz.toml").read_text(encoding="utf-8"))
        commitizen = config["tool"]["commitizen"]
        pattern = re.compile(commitizen["customize"]["schema_pattern"])
        limit = commitizen["message_length_limit"]
        messages = (
            "feat(api v2)!: Remove legacy endpoint",
            "fix: Correct typed gate\n\nExplain why the gate needed correction",
            "\n\n".join(
                (
                    "feat: Replace legacy endpoint",
                    "BREAKING CHANGE: Clients must use the typed endpoint",
                )
            ),
            "\n\n".join(
                (
                    "feat: Replace legacy endpoint",
                    "BREAKING-CHANGE: Clients must use the typed endpoint",
                )
            ),
            "\n\n".join(
                (
                    "fix: Correct typed gate",
                    "Explain why the gate needed correction",
                    "Refs: #135",
                )
            ),
        )
        for message in messages:
            with self.subTest(message=message):
                self.assertLessEqual(len(message.partition("\n")[0]), limit)
                self.assertIsNotNone(pattern.fullmatch(message))

        type_pattern = "|".join(commitizen["customize"]["change_type_map"])
        example_pattern = re.compile(
            rf"(?P<message>(?:{type_pattern})(?:\([^()\r\n]+\))?!?: [^\"`\r\n]+)"
        )
        paths = (
            ROOT / ".gitmessage",
            ROOT / "docs/00.workspace/03.process/0004-git-workflow.md",
            ROOT / ".agents/prompts/commit-message.md",
            ROOT / ".agents/governance/hooks/hookify.warn-conventional-commit.md",
        )
        for path in paths:
            examples = tuple(
                match.group("message").strip()
                for match in example_pattern.finditer(path.read_text(encoding="utf-8"))
            )
            self.assertTrue(examples, path)
            for message in examples:
                with self.subTest(path=path, message=message):
                    self.assertLessEqual(len(message.splitlines()[0]), limit)
                    self.assertIsNotNone(pattern.fullmatch(message))

    def test_install_playwright_uses_the_fixed_child_vector(self) -> None:
        result, recorder = self.run_with_recorder(("install-playwright",))
        self.assertEqual(0, result)
        self.assertEqual(
            (
                "npx",
                "--prefix",
                "labs/storybook/nextjs",
                "playwright",
                "install",
                "chromium",
            ),
            recorder.calls[0][0],
        )

    def test_run_zizmor_sarif_uses_nofollow_descriptor_and_rejects_symlink(
        self,
    ) -> None:
        recorder = ChildRecorder()

        def write_sarif(
            argv: tuple[str, ...],
            **kwargs: object,
        ) -> subprocess.CompletedProcess[bytes]:
            recorder.calls.append((argv, kwargs))
            descriptor = kwargs["stdout"]
            os.write(descriptor, b'{"runs":[]}\n')  # type: ignore[arg-type]
            return subprocess.CompletedProcess(argv, 0, b"", b"")

        with mock.patch.object(
            adapters,
            "_run_child",
            side_effect=write_sarif,
            create=True,
        ):
            self.assertEqual(
                0,
                adapters.run_adapter(
                    self.root,
                    ("run-zizmor-sarif",),
                    {"PATH": "/usr/bin"},
                ),
            )
        self.assertEqual(b'{"runs":[]}\n', (self.root / "results.sarif").read_bytes())
        self.assertEqual(
            (
                "zizmor",
                "--format",
                "sarif",
                ".",
            ),
            recorder.calls[0][0],
        )
        (self.root / "results.sarif").unlink()
        (self.root / "target").write_text("private", encoding="utf-8")
        (self.root / "results.sarif").symlink_to("target")
        with self.assertRaises(adapters.AdapterError) as caught:
            adapters.run_adapter(
                self.root,
                ("run-zizmor-sarif",),
                {"PATH": "/usr/bin"},
            )
        self.assertEqual(
            "ci-gate-adapter-sarif-output",
            caught.exception.code,
        )
        (self.root / "results.sarif").unlink()
        self._assert_sarif_partial_is_removed_after_exception_and_retry_succeeds()
        cleanup_events: list[tuple[str, int | str]] = []

        def fail_sarif_close(descriptor: int) -> None:
            cleanup_events.append(("close", descriptor))
            raise OSError(f"private descriptor {descriptor}")

        def fail_sarif_unlink(
            path: str,
            *,
            dir_fd: int,
        ) -> None:
            self.assertEqual(800, dir_fd)
            cleanup_events.append(("unlink", path))
            raise OSError("private SARIF path")

        with (
            mock.patch.object(
                adapters,
                "_owned_root_descriptor",
                return_value=800,
            ),
            mock.patch.object(adapters.os, "open", return_value=801),
            mock.patch.object(
                adapters,
                "_run_child",
                side_effect=adapters.AdapterError(
                    "ci-gate-adapter-child-exec",
                    "the child process is unavailable",
                ),
            ),
            mock.patch.object(adapters.os, "close", side_effect=fail_sarif_close),
            mock.patch.object(adapters.os, "unlink", side_effect=fail_sarif_unlink),
            self.assertRaises(adapters.AdapterError) as cleanup_error,
        ):
            adapters._run_zizmor_sarif(
                pathlib.Path("/proc/self/fd/800"),
                {"PATH": "/usr/bin"},
            )
        self.assertEqual(
            "ci-gate-adapter-sarif-cleanup",
            cleanup_error.exception.code,
        )
        self.assertNotIn("private", str(cleanup_error.exception))
        self.assertEqual(
            [("close", 801), ("unlink", "results.sarif")],
            cleanup_events,
        )
        cleanup_events = []

        def close_successful_sarif(descriptor: int) -> None:
            cleanup_events.append(("close", descriptor))
            raise OSError("private successful SARIF close")

        def unlink_successful_sarif(
            path: str,
            *,
            dir_fd: int,
        ) -> None:
            self.assertEqual(810, dir_fd)
            cleanup_events.append(("unlink", path))

        with (
            mock.patch.object(
                adapters,
                "_owned_root_descriptor",
                return_value=810,
            ),
            mock.patch.object(adapters.os, "open", return_value=811),
            mock.patch.object(
                adapters,
                "_run_child",
                return_value=subprocess.CompletedProcess(
                    ("uvx",),
                    0,
                    b"",
                    b"",
                ),
            ),
            mock.patch.object(
                adapters.os,
                "close",
                side_effect=close_successful_sarif,
            ),
            mock.patch.object(
                adapters.os,
                "unlink",
                side_effect=unlink_successful_sarif,
            ),
            self.assertRaises(adapters.AdapterError) as cleanup_error,
        ):
            adapters._run_zizmor_sarif(
                pathlib.Path("/proc/self/fd/810"),
                {"PATH": "/usr/bin"},
            )
        self.assertEqual(
            "ci-gate-adapter-sarif-cleanup",
            cleanup_error.exception.code,
        )
        self.assertEqual(
            [("close", 811), ("unlink", "results.sarif")],
            cleanup_events,
        )
        with (
            mock.patch.object(
                adapters,
                "_adopt_root",
                return_value=(pathlib.Path("/proc/self/fd/812"), 812),
            ),
            mock.patch.object(
                adapters,
                "_dispatch_adapter",
                side_effect=adapters.AdapterError(
                    "ci-gate-adapter-sarif-cleanup",
                    "the SARIF output could not be cleaned up",
                ),
            ),
            mock.patch.object(
                adapters.os,
                "close",
                side_effect=OSError("private root close payload"),
            ),
            self.assertRaises(adapters.AdapterError) as priority_error,
        ):
            adapters.run_adapter(
                self.root,
                ("run-zizmor-sarif",),
                {"PATH": "/usr/bin"},
            )
        self.assertEqual(
            "ci-gate-adapter-sarif-cleanup",
            priority_error.exception.code,
        )

    def test_source_provenance_rejects_untrusted_git_before_reading_index(self) -> None:
        regular = stat.S_IFREG | 0o755
        cases = (
            ("unmapped-owner", "/usr/bin/git", regular, 65534, True),
            ("user-owned", "/tmp/user-git", regular, 1000, True),
            ("group-writable", "/usr/bin/git", regular | stat.S_IWGRP, 0, True),
            ("other-writable", "/usr/bin/git", regular | stat.S_IWOTH, 0, True),
            ("directory", "/usr/bin/git", stat.S_IFDIR | 0o755, 0, True),
            ("not-executable", "/usr/bin/git", regular, 0, False),
            ("relative", "git", regular, 0, True),
        )
        for label, path, mode, owner, executable in cases:
            metadata = os.stat_result((mode, 0, 0, 1, owner, 0, 0, 0, 0, 0))
            with (
                self.subTest(case=label),
                mock.patch.object(pathlib.Path, "stat", return_value=metadata),
                mock.patch.object(os, "access", return_value=executable),
                mock.patch.object(adapters.subprocess, "run") as child,
                self.assertRaisesRegex(adapters.EvidenceError, "trusted Git"),
            ):
                adapters._tracked_source_object(
                    self.root,
                    "scripts/lib/gate/ci_gate_adapters.py",
                    {"TRUSTED_GIT_PATH": path},
                )
            child.assert_not_called()

    def test_run_zizmor_sarif_writes_main_security_evidence_with_artifact_hash(
        self,
    ) -> None:
        source = self.root / "scripts/lib/gate/ci_gate_adapters.py"
        source.parent.mkdir(parents=True)
        source.write_bytes((ROOT / "scripts/lib/gate/ci_gate_adapters.py").read_bytes())
        self.git("init", "-q")
        self.git("add", "scripts/lib/gate/ci_gate_adapters.py")
        evidence = self.root / "runner-temp/ci-gate-evidence"
        evidence.parent.mkdir()

        def write_sarif(
            argv: tuple[str, ...],
            **kwargs: object,
        ) -> subprocess.CompletedProcess[bytes]:
            os.write(kwargs["stdout"], b'{"runs":[]}\n')  # type: ignore[arg-type]
            return subprocess.CompletedProcess(argv, 0, b"", b"")

        environment = {
            "PATH": "/usr/bin",
            "CI_GATE_EVIDENCE_DIR": str(evidence),
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "push",
            "GITHUB_SHA": "1" * 40,
            "GITHUB_RUN_ID": "12345",
            "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_JOB": "main-security",
            "TRUSTED_GIT_PATH": shutil.which("git") or "/usr/bin/git",
        }
        toolchain = {
            "status": "CAPTURED",
            "executables": [
                {"name": "git", "version": "git 2.43", "sha256": "a" * 64},
                {"name": "python", "version": "Python 3.14.8", "sha256": "b" * 64},
                {"name": "uv", "version": "uv 0.12.18", "sha256": "c" * 64},
            ],
            "dependency_inputs": [
                {"path": "scripts/requirements-controller.lock", "sha256": "d" * 64}
            ],
            "installed_packages": [{"name": "zizmor", "version": "1.28.0"}],
            "runner_image": {
                "image_os": "ubuntu24",
                "image_version": "20261015.1",
                "architecture": "X64",
                "image_digest": "NOT_AVAILABLE",
            },
            "node": {"status": "NOT_SELECTED", "version": None, "sha256": None},
        }
        with (
            root_owned_system_git_fixture(),
            mock.patch.object(adapters, "_run_child", side_effect=write_sarif),
            mock.patch.object(
                adapters,
                "capture_controller_toolchain",
                return_value=toolchain,
            ),
        ):
            self.assertEqual(
                0,
                adapters.run_adapter(
                    self.root,
                    ("run-zizmor-sarif",),
                    environment,
                ),
            )
        plan = json.loads((evidence / "plan.json").read_bytes())
        result = json.loads((evidence / "result.json").read_bytes())
        artifact = result["rows"][0]["artifact"]
        self.assertEqual("leaf.zizmor", plan["rows"][0]["gate_id"])
        self.assertEqual("CAPTURED", plan["toolchain"]["status"])
        self.assertEqual(
            "NOT_SELECTED", result["runtime_observation"]["node"]["status"]
        )
        self.assertEqual("CAPTURED", artifact["status"])
        self.assertEqual(
            hashlib.sha256(b'{"runs":[]}\n').hexdigest(), artifact["sha256"]
        )

    def test_controller_error_after_start_finalizes_error_evidence(
        self,
    ) -> None:
        source = self.root / "scripts/lib/gate/ci_gate_adapters.py"
        source.parent.mkdir(parents=True)
        source.write_bytes((ROOT / "scripts/lib/gate/ci_gate_adapters.py").read_bytes())
        self.git("init", "-q")
        self.git("add", "scripts/lib/gate/ci_gate_adapters.py")
        evidence = self.root / "runner-temp/ci-gate-evidence"
        evidence.parent.mkdir()

        def write_sarif(
            argv: tuple[str, ...],
            **kwargs: object,
        ) -> subprocess.CompletedProcess[bytes]:
            os.write(kwargs["stdout"], b'{"runs":[]}\n')  # type: ignore[arg-type]
            return subprocess.CompletedProcess(argv, 0, b"", b"")

        environment = {
            "PATH": "/usr/bin",
            "CI_GATE_EVIDENCE_DIR": str(evidence),
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "push",
            "GITHUB_SHA": "1" * 40,
            "GITHUB_RUN_ID": "12345",
            "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_JOB": "main-security",
            "TRUSTED_GIT_PATH": shutil.which("git") or "/usr/bin/git",
        }
        toolchain = {
            "status": "CAPTURED",
            "executables": [
                {"name": "git", "version": "git 2.43", "sha256": "a" * 64},
                {"name": "python", "version": "Python 3.14.8", "sha256": "b" * 64},
                {"name": "uv", "version": "uv 0.12.18", "sha256": "c" * 64},
            ],
            "dependency_inputs": [
                {"path": "scripts/requirements-controller.lock", "sha256": "d" * 64}
            ],
            "installed_packages": [{"name": "zizmor", "version": "1.28.0"}],
            "runner_image": {
                "image_os": "ubuntu24",
                "image_version": "20261015.1",
                "architecture": "X64",
                "image_digest": "NOT_AVAILABLE",
            },
            "node": {"status": "NOT_SELECTED", "version": None, "sha256": None},
        }
        (self.root / "results.sarif").write_bytes(b"stale")
        with (
            self.assertRaises(adapters.AdapterError),
            root_owned_system_git_fixture(),
            mock.patch.object(adapters, "_run_child", side_effect=write_sarif),
            mock.patch.object(
                adapters,
                "capture_controller_toolchain",
                return_value=toolchain,
            ),
        ):
            adapters.run_adapter(
                self.root,
                ("run-zizmor-sarif",),
                environment,
            )
        result = json.loads((evidence / "result.json").read_bytes())
        self.assertTrue(result["complete"])
        self.assertEqual("ERROR", result["rows"][0]["status"])
        self.assertEqual("CONTROLLER_ERROR", result["rows"][0]["reason"])
        self.assertTrue((evidence / "evidence-manifest.json").exists())

    def test_zizmor_failure_remains_primary_when_evidence_finalize_fails(self) -> None:
        store = mock.Mock()
        store.finalize.side_effect = adapters.EvidenceError("finalize failed")
        with (
            mock.patch.object(
                adapters,
                "_create_main_security_evidence",
                return_value=store,
            ),
            mock.patch.object(
                adapters,
                "_run_child",
                return_value=subprocess.CompletedProcess(("zizmor",), 17, b"", b""),
            ),
        ):
            self.assertEqual(
                17,
                adapters.run_adapter(
                    self.root,
                    ("run-zizmor-sarif",),
                    {"PATH": "/usr/bin"},
                ),
            )
        self.assertFalse((self.root / "results.sarif").exists())
        store.close.assert_called_once_with()

    def test_rejects_unknown_metacharacter_paths_npm_verbs_and_secret_env(
        self,
    ) -> None:
        cases = (
            (("unknown",), {"PATH": "/usr/bin"}, "ci-gate-adapter-command"),
            (
                ("bash;curl",),
                {"PATH": "/usr/bin"},
                "ci-gate-adapter-command",
            ),
            (
                (
                    "run-npm",
                    "publish",
                    "--prefix",
                    "labs/storybook/nextjs",
                ),
                {"PATH": "/usr/bin"},
                "ci-gate-adapter-arguments",
            ),
            (
                ("check-diff-hygiene",),
                {"PATH": "/usr/bin", "GITHUB_TOKEN": "not-inspected"},
                "ci-gate-adapter-environment",
            ),
        )
        for argv, environ, expected_code in cases:
            with self.subTest(argv=argv):
                with self.assertRaises(adapters.AdapterError) as caught:
                    adapters.run_adapter(self.root, argv, environ)
                self.assertEqual(expected_code, caught.exception.code)

    def _assert_run_child_bounds_stdout_and_stderr_before_returning(self) -> None:
        for stream in ("stdout", "stderr"):
            with self.subTest(stream=stream):
                descriptor = "1" if stream == "stdout" else "2"
                marker = self.root / f"{stream}-overflow-child-survived"
                source = (
                    "import os,pathlib,time\n"
                    f"os.write({descriptor}, b'x' * "
                    f"({adapters._MAX_CAPTURE_BYTES + 1}))\n"
                    "time.sleep(2)\n"
                    f"pathlib.Path({str(marker)!r}).write_text('survived')\n"
                )
                with self.assertRaises(adapters.AdapterError) as caught:
                    adapters._run_child(
                        (sys.executable, "-c", source),
                        root=self.root,
                        environ={"PATH": "/usr/bin"},
                        capture_output=True,
                    )
                self.assertEqual(
                    "ci-gate-adapter-output",
                    caught.exception.code,
                )
                self.assertFalse(marker.exists())

    def _assert_descriptor_root_is_passed_to_adapter_children(self) -> None:
        root_fd = os.open(
            self.root,
            os.O_RDONLY | os.O_CLOEXEC | os.O_DIRECTORY,
        )
        adopted: list[int] = []

        def inspect_child(
            argv: tuple[str, ...],
            **kwargs: object,
        ) -> subprocess.CompletedProcess[bytes]:
            child_root = pathlib.Path(kwargs["root"])  # type: ignore[arg-type]
            match = adapters._PROC_FD_ROOT.fullmatch(child_root.as_posix())
            self.assertIsNotNone(match)
            adopted_fd = int(match.group(1))  # type: ignore[union-attr]
            adopted.append(adopted_fd)
            self.assertNotEqual(root_fd, adopted_fd)
            self.assertTrue(os.path.isdir(child_root))
            self.assertFalse(os.get_inheritable(adopted_fd))
            self.assertTrue(fcntl.fcntl(adopted_fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
            self.assertEqual((adopted_fd,), adapters._root_pass_fds(child_root))
            self.assertEqual(
                child_root.as_posix(),
                kwargs["environ"]["HYHOME_CI_GATE_ROOT"],  # type: ignore[index]
            )
            with self.assertRaises(OSError):
                os.fstat(root_fd)
            return subprocess.CompletedProcess(argv, 0, b"", b"")

        try:
            descriptor_root = pathlib.Path(f"/proc/self/fd/{root_fd}")
            with mock.patch.object(
                adapters,
                "_run_child",
                side_effect=inspect_child,
            ):
                result = adapters.run_adapter(
                    descriptor_root,
                    ("check-diff-hygiene",),
                    {
                        "PATH": "/usr/bin",
                        "HYHOME_CI_GATE_ROOT": descriptor_root.as_posix(),
                    },
                )
        finally:
            try:
                os.close(root_fd)
            except OSError:
                pass
        self.assertEqual(0, result)
        self.assertEqual(1, len(adopted))
        with self.assertRaises(OSError):
            os.fstat(adopted[0])

        error_root_fd = os.open(
            self.root,
            os.O_RDONLY | os.O_CLOEXEC | os.O_DIRECTORY,
        )
        failed_adopted: list[int] = []

        def fail_child(
            _argv: tuple[str, ...],
            **kwargs: object,
        ) -> subprocess.CompletedProcess[bytes]:
            match = adapters._PROC_FD_ROOT.fullmatch(
                pathlib.Path(kwargs["root"]).as_posix()  # type: ignore[arg-type]
            )
            self.assertIsNotNone(match)
            failed_adopted.append(int(match.group(1)))  # type: ignore[union-attr]
            raise adapters.AdapterError(
                "ci-gate-adapter-child-exec",
                "the child process is unavailable",
            )

        with (
            mock.patch.object(adapters, "_run_child", side_effect=fail_child),
            self.assertRaises(adapters.AdapterError),
        ):
            adapters.run_adapter(
                pathlib.Path(f"/proc/self/fd/{error_root_fd}"),
                ("check-diff-hygiene",),
                {
                    "PATH": "/usr/bin",
                    "HYHOME_CI_GATE_ROOT": f"/proc/self/fd/{error_root_fd}",
                },
            )
        with self.assertRaises(OSError):
            os.fstat(error_root_fd)
        with self.assertRaises(OSError):
            os.fstat(failed_adopted[0])

        real_fcntl = fcntl.fcntl
        real_close = os.close
        for inherited_error, owned_error in (
            (OSError("private inherited descriptor"), None),
            (KeyboardInterrupt("private inherited interrupt"), None),
            (
                SystemExit("private inherited exit"),
                OSError("private owned descriptor"),
            ),
            (
                GeneratorExit("private inherited generator"),
                KeyboardInterrupt("private owned interrupt"),
            ),
        ):
            with self.subTest(
                inherited_error=type(inherited_error).__name__,
                owned_error=(
                    None if owned_error is None else type(owned_error).__name__
                ),
            ):
                inherited_fd = os.open(
                    self.root,
                    os.O_RDONLY | os.O_CLOEXEC | os.O_DIRECTORY,
                )
                adopted_after_failure: list[int] = []
                close_order: list[int] = []

                def capture_duplicate(
                    descriptor: int,
                    command: int,
                    argument: int = 0,
                ) -> int:
                    duplicated = real_fcntl(descriptor, command, argument)
                    adopted_after_failure.append(duplicated)
                    return duplicated

                def fail_inherited_close(descriptor: int) -> None:
                    close_order.append(descriptor)
                    real_close(descriptor)
                    if descriptor == inherited_fd:
                        raise inherited_error
                    if owned_error is not None:
                        raise owned_error

                observed_root_cleanup: BaseException | None = None
                try:
                    with (
                        mock.patch.object(
                            adapters.fcntl,
                            "fcntl",
                            side_effect=capture_duplicate,
                        ),
                        mock.patch.object(
                            adapters.os,
                            "close",
                            side_effect=fail_inherited_close,
                        ),
                    ):
                        try:
                            adapters.run_adapter(
                                pathlib.Path(f"/proc/self/fd/{inherited_fd}"),
                                ("check-diff-hygiene",),
                                {"PATH": "/usr/bin"},
                            )
                        except BaseException as error:
                            observed_root_cleanup = error
                        else:
                            self.fail("adopted-root cleanup did not fail closed")
                finally:
                    for descriptor in (
                        inherited_fd,
                        *adopted_after_failure,
                    ):
                        try:
                            real_close(descriptor)
                        except OSError:
                            pass
                self.assertEqual(
                    "ci-gate-adapter-root-cleanup",
                    getattr(observed_root_cleanup, "code", None),
                )
                self.assertIsInstance(
                    observed_root_cleanup,
                    adapters.AdapterError,
                )
                self.assertNotIn("private", str(observed_root_cleanup))
                self.assertEqual(
                    [inherited_fd, adopted_after_failure[0]],
                    close_order,
                )
                self.assertEqual(
                    1,
                    close_order.count(adopted_after_failure[0]),
                )

        observed_cleanup_error: BaseException | None = None
        with (
            mock.patch.object(
                adapters,
                "_adopt_root",
                return_value=(pathlib.Path("/proc/self/fd/902"), 902),
            ),
            mock.patch.object(
                adapters,
                "_dispatch_adapter",
                side_effect=adapters.AdapterError(
                    "ci-gate-adapter-child-exec",
                    "the child process is unavailable",
                ),
            ),
            mock.patch.object(
                adapters.os,
                "close",
                side_effect=OSError("private owned descriptor"),
            ) as close,
            self.assertRaises(adapters.AdapterError) as root_cleanup,
        ):
            adapters.run_adapter(
                self.root,
                ("check-diff-hygiene",),
                {"PATH": "/usr/bin"},
            )
        self.assertEqual(
            "ci-gate-adapter-root-cleanup",
            root_cleanup.exception.code,
        )
        self.assertNotIn("private", str(root_cleanup.exception))
        close.assert_called_once_with(902)

        class ExplodingEnvironment(Mapping[str, str]):
            def __getitem__(self, key: str) -> str:
                raise KeyError(key)

            def __iter__(self):
                raise RuntimeError("private environment payload")

            def __len__(self) -> int:
                return 1

        with (
            mock.patch.object(
                adapters,
                "_adopt_root",
                return_value=(pathlib.Path("/proc/self/fd/903"), 903),
            ),
            mock.patch.object(adapters.os, "close") as close,
            self.assertRaises(adapters.AdapterError) as operation_error,
        ):
            adapters.run_adapter(
                self.root,
                ("check-diff-hygiene",),
                ExplodingEnvironment(),
            )
        self.assertEqual(
            "ci-gate-adapter-operation",
            operation_error.exception.code,
        )
        self.assertNotIn("private", str(operation_error.exception))
        close.assert_called_once_with(903)

        typed_error = adapters.AdapterError(
            "ci-gate-adapter-command",
            "the adapter subcommand is not admitted",
        )
        for dispatch_error, expected_code in (
            (typed_error, "ci-gate-adapter-command"),
            (
                RuntimeError("private dispatch payload"),
                "ci-gate-adapter-operation",
            ),
            (OSError("private dispatch payload"), "ci-gate-adapter-operation"),
        ):
            with (
                self.subTest(dispatch_error=type(dispatch_error).__name__),
                mock.patch.object(
                    adapters,
                    "_adopt_root",
                    return_value=(pathlib.Path("/proc/self/fd/904"), 904),
                ),
                mock.patch.object(
                    adapters,
                    "_dispatch_adapter",
                    side_effect=dispatch_error,
                ),
                mock.patch.object(adapters.os, "close") as close,
                self.assertRaises(adapters.AdapterError) as caught,
            ):
                adapters.run_adapter(
                    self.root,
                    ("check-diff-hygiene",),
                    {"PATH": "/usr/bin"},
                )
            self.assertEqual(expected_code, caught.exception.code)
            self.assertNotIn("private", str(caught.exception))
            if dispatch_error is typed_error:
                self.assertIs(typed_error, caught.exception)
            close.assert_called_once_with(904)

        for interruption in (
            KeyboardInterrupt("private dispatch interrupt"),
            SystemExit("private dispatch exit"),
            GeneratorExit("private dispatch generator"),
        ):
            with (
                self.subTest(interruption=type(interruption).__name__),
                mock.patch.object(
                    adapters,
                    "_adopt_root",
                    return_value=(pathlib.Path("/proc/self/fd/905"), 905),
                ),
                mock.patch.object(
                    adapters,
                    "_dispatch_adapter",
                    side_effect=interruption,
                ),
                mock.patch.object(adapters.os, "close") as close,
            ):
                try:
                    adapters.run_adapter(
                        self.root,
                        ("check-diff-hygiene",),
                        {"PATH": "/usr/bin"},
                    )
                except BaseException as caught:
                    self.assertIs(interruption, caught)
                else:
                    self.fail("control-flow interruption was not re-raised")
            close.assert_called_once_with(905)

        with (
            mock.patch.object(
                adapters,
                "_adopt_root",
                return_value=(pathlib.Path("/proc/self/fd/906"), 906),
            ),
            mock.patch.object(
                adapters,
                "_dispatch_adapter",
                side_effect=KeyboardInterrupt("private product interrupt"),
            ),
            mock.patch.object(
                adapters.os,
                "close",
                side_effect=SystemExit("private cleanup interrupt"),
            ) as close,
        ):
            try:
                adapters.run_adapter(
                    self.root,
                    ("check-diff-hygiene",),
                    {"PATH": "/usr/bin"},
                )
            except BaseException as error:
                observed_cleanup_error = error
            else:
                self.fail("interrupted root cleanup did not fail closed")
        self.assertEqual(
            "ci-gate-adapter-root-cleanup",
            getattr(observed_cleanup_error, "code", None),
        )
        self.assertIsInstance(observed_cleanup_error, adapters.AdapterError)
        self.assertNotIn("private", str(observed_cleanup_error))
        close.assert_called_once_with(906)

        inventory_root, inventory_fd = adapters._adopt_root(self.root)
        inventory_source = (
            "import os\n"
            "visible=[]\n"
            "for name in os.listdir('/proc/self/fd'):\n"
            "    number=int(name)\n"
            "    if number <= 2: continue\n"
            "    try: target=os.readlink('/proc/self/fd/'+name)\n"
            "    except OSError: continue\n"
            "    visible.append((number,target))\n"
            "print(os.getsid(0), os.getpgrp(), repr(visible))\n"
        )
        try:
            inventory = adapters._run_child(
                (sys.executable, "-c", inventory_source),
                root=inventory_root,
                environ={
                    "PATH": "/usr/bin",
                    "HYHOME_CI_GATE_ROOT": inventory_root.as_posix(),
                },
                capture_output=True,
            )
        finally:
            os.close(inventory_fd)
        session, group, visible = inventory.stdout.decode("ascii").split(
            " ",
            2,
        )
        self.assertEqual(os.getsid(0), int(session))
        self.assertEqual(os.getpgrp(), int(group))
        self.assertEqual(
            [(inventory_fd, str(self.root))],
            ast.literal_eval(visible),
        )

    def _assert_run_child_normalizes_spawn_error_without_payload(self) -> None:
        with (
            mock.patch.object(
                adapters.subprocess,
                "Popen",
                side_effect=OSError("private executable path"),
            ),
            self.assertRaises(adapters.AdapterError) as caught,
        ):
            adapters._run_child(
                ("missing-program",),
                root=self.root,
                environ={"PATH": "/usr/bin"},
                capture_output=True,
            )
        self.assertEqual("ci-gate-adapter-child-exec", caught.exception.code)
        self.assertNotIn("private executable path", str(caught.exception))

    def _assert_sarif_partial_is_removed_after_exception_and_retry_succeeds(
        self,
    ) -> None:
        attempts = 0

        def fail_then_write(
            argv: tuple[str, ...],
            **kwargs: object,
        ) -> subprocess.CompletedProcess[bytes]:
            nonlocal attempts
            attempts += 1
            descriptor = kwargs["stdout"]
            os.write(descriptor, b'{"partial":true}')  # type: ignore[arg-type]
            if attempts == 1:
                raise adapters.AdapterError(
                    "ci-gate-adapter-child-exec",
                    "the child process is unavailable",
                )
            return subprocess.CompletedProcess(argv, 0, b"", b"")

        with mock.patch.object(
            adapters,
            "_run_child",
            side_effect=fail_then_write,
        ):
            with self.assertRaises(adapters.AdapterError):
                adapters.run_adapter(
                    self.root,
                    ("run-zizmor-sarif",),
                    {"PATH": "/usr/bin"},
                )
            self.assertFalse((self.root / "results.sarif").exists())
            self.assertEqual(
                0,
                adapters.run_adapter(
                    self.root,
                    ("run-zizmor-sarif",),
                    {"PATH": "/usr/bin"},
                ),
            )
        self.assertEqual(
            b'{"partial":true}',
            (self.root / "results.sarif").read_bytes(),
        )


class RetiredNpmAuditAcceptanceTests(unittest.TestCase):
    def test_retired_acceptance_command_is_not_admitted(self):
        self.assertNotIn("run-approved-npm-audit", adapters.SUBCOMMANDS)
        with self.assertRaises(adapters.AdapterError):
            adapters.validate_adapter_argv(("run-approved-npm-audit",))


if __name__ == "__main__":
    unittest.main()
