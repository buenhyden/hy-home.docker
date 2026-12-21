from __future__ import annotations

import contextlib
import dataclasses
import importlib.util
import json
import os
import pathlib
import select
import shutil
import signal
import subprocess
import tempfile
import threading
import traceback
import unittest
from unittest import mock

from scripts.lib.gate import ci_gate_adapters as adapters
from scripts.lib.gate import ci_gate_contract as contract
from scripts.lib.gate import ci_gate_evidence as evidence
from scripts.validation import ci_gate_runner as runner

ROOT = pathlib.Path(__file__).resolve().parents[2]


REAL_SUBPROCESS_RUN = subprocess.run
REAL_SHUTIL_RMTREE = shutil.rmtree


def _invocation(
    gate_id: str,
    entrypoint: str,
    *,
    cwd: str = ".",
    allowed_env_keys: tuple[str, ...] = (),
    security_db: str = "",
) -> runner.GateInvocation:
    return runner.GateInvocation(
        gate_id=gate_id,
        entrypoint=pathlib.PurePosixPath(entrypoint),
        argv=(),
        cwd=pathlib.PurePosixPath(cwd),
        allowed_env_keys=allowed_env_keys,
        timeout_seconds=60,
        security_db=security_db,
    )


class LocalExecutionBoundaryTests(unittest.TestCase):
    LOCAL_UNIT_GATE_IDS: frozenset[str] = frozenset()
    HOSTED_CONTRACT_GATE_IDS = frozenset(
        {
            "leaf.ci-gate-adapter-regressions",
            "leaf.ci-gate-contract-regressions",
            "leaf.ci-gate-runner-regressions",
            "leaf.compose-baseline-regressions",
            "leaf.conftest-policy-tests",
            *contract.DOCUMENT_REGRESSION_GATE_IDS,
            "leaf.local-document-corpus-lifecycle-tests",
            "leaf.local-document-metadata-tests",
            "leaf.local-hook-rule-tests",
            "leaf.release-regressions",
            "leaf.repo-contracts-control-plane-regressions",
            "leaf.repository-integrity-regressions",
            "leaf.supply-chain-fixture-policy",
            "leaf.workflow-contract-regressions",
        }
    )
    OPSFLOW_SMTP_HOSTED_GATE_IDS = frozenset(
        {
            "leaf.opsflow-smtp-node-coverage",
            "leaf.opsflow-smtp-npm-production-audit",
            "leaf.opsflow-smtp-package",
        }
    )

    def test_opsflow_smtp_node_gates_are_hosted_only(self) -> None:
        self.assertLessEqual(
            self.OPSFLOW_SMTP_HOSTED_GATE_IDS,
            runner._LOCAL_EXCLUDED_GATE_IDS,
        )

    def test_a_local_plan_reaches_no_withheld_leaf(self) -> None:
        registry = contract.parse_gate_registry(
            contract.load_contract_document(ROOT),
            ".github/workflow-contract.yml",
        )
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        suites = contract.select_public_suites(public, "full", ())
        plan = runner.build_public_validation_plan(
            registry,
            contract.public_root_gate_ids(public, suites),
            public,
            suites,
            runner.ExecutionContext.LOCAL,
            profile="full",
            root=ROOT,
        )
        planned = {invocation.gate_id for invocation in plan}
        self.assertEqual(set(), planned & runner._LOCAL_EXCLUDED_GATE_IDS)

    def test_unit_regressions_have_explicit_execution_owners(
        self,
    ) -> None:
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document,
            ".github/workflow-contract.yml",
        )
        public = contract.parse_public_gate_contract(document)
        suites = contract.select_public_suites(public, "full", ())
        roots = contract.public_root_gate_ids(public, suites)

        def selected(context: runner.ExecutionContext):
            return runner.build_public_validation_plan(
                registry,
                roots,
                public,
                suites,
                context,
                profile="full",
                root=ROOT,
            )

        local = selected(runner.ExecutionContext.LOCAL)
        hosted = selected(runner.ExecutionContext.PULL_REQUEST)
        local_ids = {item.gate_id for item in local}
        hosted_ids = {item.gate_id for item in hosted}
        self.assertLessEqual(self.LOCAL_UNIT_GATE_IDS, local_ids)
        self.assertFalse(self.LOCAL_UNIT_GATE_IDS & hosted_ids)
        self.assertLessEqual(self.HOSTED_CONTRACT_GATE_IDS, local_ids)
        self.assertLessEqual(self.HOSTED_CONTRACT_GATE_IDS, hosted_ids)
        self.assertIn("leaf.conftest-policy", hosted_ids)

        entrypoint = pathlib.PurePosixPath(
            "scripts/validation/check-conftest-policy.sh"
        )
        local_modes = [item.argv for item in local if item.entrypoint == entrypoint]
        hosted_modes = [item.argv for item in hosted if item.entrypoint == entrypoint]
        self.assertCountEqual(
            (("--mode", "corpus"), ("--mode", "verify")),
            local_modes,
        )
        self.assertCountEqual(
            (("--mode", "corpus"), ("--mode", "verify")),
            hosted_modes,
        )
        self.assertTrue(runner.selected_prerequisites(local, ()).docker)
        self.assertTrue(runner.selected_prerequisites(hosted, ()).docker)

    def test_local_only_leaves_are_withheld_from_every_hosted_context(self) -> None:
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document,
            ".github/workflow-contract.yml",
        )
        public = contract.parse_public_gate_contract(document)
        suites = contract.select_public_suites(public, "full", ())
        roots = contract.public_root_gate_ids(public, suites)
        local_ids = {
            invocation.gate_id
            for invocation in runner.build_public_validation_plan(
                registry,
                roots,
                public,
                suites,
                runner.ExecutionContext.LOCAL,
                profile="full",
                root=ROOT,
            )
        }
        self.assertLessEqual(set(public.local_only_gate_ids), local_ids)
        local_only_plan = runner.build_local_only_validation_plan(
            runner.build_public_validation_plan(
                registry,
                roots,
                public,
                suites,
                runner.ExecutionContext.LOCAL,
                profile="full",
                root=ROOT,
            ),
            public,
            runner.ExecutionContext.LOCAL,
        )
        local_only_plan_ids = tuple(
            invocation.gate_id for invocation in local_only_plan
        )
        self.assertEqual(set(public.local_only_gate_ids), set(local_only_plan_ids))
        self.assertEqual(len(local_only_plan_ids), len(set(local_only_plan_ids)))

        for context in (
            runner.ExecutionContext.PULL_REQUEST,
            runner.ExecutionContext.PUSH,
            runner.ExecutionContext.PUSH_INITIAL,
            runner.ExecutionContext.WORKFLOW_DISPATCH,
        ):
            with self.subTest(context=context):
                hosted_ids = {
                    invocation.gate_id
                    for invocation in runner.build_public_validation_plan(
                        registry,
                        roots,
                        public,
                        suites,
                        context,
                        profile="full",
                        root=ROOT,
                    )
                }
                self.assertFalse(set(public.local_only_gate_ids) & hosted_ids)

    def test_promoted_units_run_only_locally_and_on_pull_requests(self) -> None:
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document, ".github/workflow-contract.yml"
        )
        public = contract.parse_public_gate_contract(document)
        roots = contract.public_root_gate_ids(public, public.suite_names)

        for context in runner.ExecutionContext:
            with self.subTest(context=context):
                plan = runner.build_public_validation_plan(
                    registry,
                    roots,
                    public,
                    public.suite_names,
                    context,
                    profile="full",
                    root=ROOT,
                )
                gate_ids = {item.gate_id for item in plan}
                if context in {
                    runner.ExecutionContext.LOCAL,
                    runner.ExecutionContext.PULL_REQUEST,
                }:
                    self.assertLessEqual(self.HOSTED_CONTRACT_GATE_IDS, gate_ids)
                else:
                    self.assertFalse(self.HOSTED_CONTRACT_GATE_IDS & gate_ids)

        binding = public.hosted_unit_bindings[0]
        invocation = dataclasses.replace(
            _invocation(binding[0], binding[1].as_posix()),
            argv=binding[2],
        )
        for context in runner.ExecutionContext:
            with self.subTest(admission_context=context):
                self.assertEqual(
                    context
                    in {
                        runner.ExecutionContext.LOCAL,
                        runner.ExecutionContext.PULL_REQUEST,
                    },
                    runner._is_admitted_internal_invocation(
                        invocation, context, public.hosted_unit_bindings
                    ),
                )


def evidence_seed_relative() -> str:
    return "_workspace/repo-support/task-2026-07-23-security-supply-chain-runtime-closure/grype-db-seed"


class DescriptorExecutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(dir="/tmp")
        self.root = pathlib.Path(self.temporary.name).resolve()
        REAL_SUBPROCESS_RUN(
            ["git", "init", "-q"],
            cwd=self.root,
            check=True,
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def add_entrypoint(
        self,
        relative: str,
        text: str = "#!/usr/bin/env python3\nraise SystemExit(0)\n",
        *,
        mode: int = 0o755,
        tracked: bool = True,
    ) -> pathlib.Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        path.chmod(mode)
        if tracked:
            REAL_SUBPROCESS_RUN(
                ["git", "add", "--", relative],
                cwd=self.root,
                check=True,
            )
            if mode & 0o111:
                REAL_SUBPROCESS_RUN(
                    [
                        "git",
                        "update-index",
                        "--chmod=+x",
                        "--",
                        relative,
                    ],
                    cwd=self.root,
                    check=True,
                )
        return path

    def child_interceptor(self, captures: list[dict[str, object]]):
        def intercept(
            root_fd: int,
            item: runner._VerifiedInvocation,
            environment: dict[str, str],
        ) -> int:
            captures.append(
                {
                    "root_fd": root_fd,
                    "item": item,
                    "env": environment,
                    "shell": False,
                }
            )
            return 0

        return intercept

    def evidence_request(
        self,
        output: pathlib.Path,
        gate_ids: tuple[str, ...],
    ) -> runner.ExecutionEvidenceRequest:
        return runner.ExecutionEvidenceRequest(
            directory=output,
            identity={
                "event_name": "pull_request",
                "profile": "changed",
                "execution_context": "pull_request",
                "input_sha": "1" * 40,
                "base_sha": "2" * 40,
                "head_sha": "3" * 40,
                "run_id": "12345",
                "run_attempt": "1",
                "job": "candidate-quality",
            },
            selection_reasons={gate_id: "suite:fixture" for gate_id in gate_ids},
            retention_days=14,
        )

    def test_execution_evidence_records_success_and_verified_source(self) -> None:
        self.add_entrypoint("scripts/validation/one.py")
        plan = (_invocation("leaf.one", "scripts/validation/one.py"),)
        request = self.evidence_request(
            pathlib.Path(self.temporary.name) / "ci-gate-evidence",
            ("leaf.one",),
        )
        runner.seed_execution_evidence(
            self.root,
            plan,
            {"PATH": os.defpath},
            request,
        )
        self.assertEqual(
            0,
            runner.execute_execution_plan(
                self.root,
                plan,
                {"PATH": os.defpath},
                evidence=request,
            ),
        )
        plan_document = json.loads((request.directory / "plan.json").read_bytes())
        result = json.loads((request.directory / "result.json").read_bytes())
        source = plan_document["rows"][0]["source"]
        self.assertEqual("leaf.one", plan_document["rows"][0]["gate_id"])
        self.assertEqual(64, len(source["sha256"]))
        self.assertEqual(40, len(source["git_object"]))
        self.assertEqual("PASS", result["rows"][0]["status"])
        self.assertTrue(result["complete"])

    def publish_seed(self, database: bytes) -> str:
        """Publish a Grype DB seed generation under the fixture root."""
        spec = importlib.util.spec_from_file_location(
            "grype_db_seed", ROOT / "scripts/lib/supply_chain/grype_db_seed.py"
        )
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        relative = helper.SEED_RELATIVE
        output_identity, stage_identity, stage = helper.prepare_seed_stage(
            self.root, relative
        )
        (stage / "cache/6").mkdir(parents=True, mode=0o700)
        (stage / "cache/6/vulnerability.db").write_bytes(database)
        status = stage / "db-status.txt"
        status.write_text(
            "Schema: v6.1.9\nBuilt: 2026-07-23T00:00:00Z\nStatus: valid\n"
            f"From: https://x/db.tar.zst?checksum=sha256%3A{'7' * 64}\n",
            encoding="utf-8",
        )
        status.chmod(0o600)
        tool = {
            **helper.EXACT_GRYPE_TOOL,
        }
        return helper.finalize_seed_generation(
            self.root,
            relative,
            output_identity,
            stage_identity,
            stage,
            status,
            tool,
            "2026-07-23T00:00:00Z",
        )["generation_path"]

    def db_plan(self) -> tuple[runner.GateInvocation, ...]:
        self.add_entrypoint("scripts/validation/db.py")
        self.add_entrypoint("scripts/validation/plain.py")
        return (
            _invocation("leaf.db", "scripts/validation/db.py", security_db="grype"),
            _invocation("leaf.plain", "scripts/validation/plain.py"),
        )

    def seed_db_evidence(self, plan) -> runner.ExecutionEvidenceRequest:
        request = self.evidence_request(
            pathlib.Path(self.temporary.name) / "ci-gate-evidence",
            tuple(item.gate_id for item in plan),
        )
        runner.seed_execution_evidence(self.root, plan, {"PATH": os.defpath}, request)
        return request

    def test_security_db_identity_gates_evidence_reuse(self) -> None:
        """QA-C07: a changed or newly seeded DB refuses the planned PASS."""
        plan = self.db_plan()
        generation = self.publish_seed(b"database one\n")
        request = self.seed_db_evidence(plan)
        rows = {
            row["gate_id"]: row
            for row in json.loads((request.directory / "plan.json").read_bytes())[
                "rows"
            ]
        }
        self.assertEqual(
            "sha256:" + generation.split("/", 1)[1], rows["leaf.db"]["security_db"]
        )
        self.assertEqual("NOT_APPLICABLE", rows["leaf.plain"]["security_db"])
        # Positive control: the identical DB executes and records PASS.
        self.assertEqual(
            0,
            runner.execute_execution_plan(
                self.root, plan, {"PATH": os.defpath}, evidence=request
            ),
        )
        shutil.rmtree(request.directory)
        request = self.seed_db_evidence(plan)
        self.publish_seed(b"database two\n")
        with self.assertRaises(contract.GateContractError):
            runner.execute_execution_plan(
                self.root, plan, {"PATH": os.defpath}, evidence=request
            )
        self.assertFalse((request.directory / "result.json").exists())

    def test_absent_seed_then_published_seed_refuses_the_plan(self) -> None:
        plan = self.db_plan()
        request = self.seed_db_evidence(plan)
        recorded = json.loads((request.directory / "plan.json").read_bytes())
        self.assertEqual("ABSENT", recorded["rows"][0]["security_db"])
        self.publish_seed(b"database one\n")
        with self.assertRaises(contract.GateContractError):
            runner.execute_execution_plan(
                self.root, plan, {"PATH": os.defpath}, evidence=request
            )

    def test_seed_identity_is_never_read_through_a_symlinked_root(self) -> None:
        plan = self.db_plan()
        self.publish_seed(b"database one\n")
        link = pathlib.Path(self.temporary.name).parent / (self.root.name + "-link")
        link.symlink_to(self.root)
        self.addCleanup(link.unlink)
        request = self.evidence_request(
            pathlib.Path(self.temporary.name) / "ci-gate-evidence",
            tuple(item.gate_id for item in plan),
        )
        with self.assertRaises(contract.GateContractError):
            runner.seed_execution_evidence(link, plan, {"PATH": os.defpath}, request)
        self.assertFalse(request.directory.exists())

    def test_invalid_seed_pointer_refuses_seed_and_execution(self) -> None:
        plan = self.db_plan()
        self.publish_seed(b"database one\n")
        pointer = self.root / evidence_seed_relative() / "current.json"
        pointer.write_bytes(b"\xff\xfe")
        request = self.evidence_request(
            pathlib.Path(self.temporary.name) / "ci-gate-evidence",
            tuple(item.gate_id for item in plan),
        )
        with self.assertRaises(contract.GateContractError):
            runner.seed_execution_evidence(
                self.root, plan, {"PATH": os.defpath}, request
            )
        self.assertFalse(request.directory.exists())

    def test_a_leaf_without_security_db_ignores_the_seed(self) -> None:
        self.add_entrypoint("scripts/validation/plain.py")
        plan = (_invocation("leaf.plain", "scripts/validation/plain.py"),)
        request = self.seed_db_evidence(plan)
        self.publish_seed(b"database one\n")
        self.assertEqual(
            0,
            runner.execute_execution_plan(
                self.root, plan, {"PATH": os.defpath}, evidence=request
            ),
        )

    def test_local_cli_seeds_evidence_and_executes_the_same_request(self) -> None:
        self.add_entrypoint("scripts/validation/one.py")
        plan = (_invocation("leaf.one", "scripts/validation/one.py"),)
        request = self.evidence_request(self.root / "local-evidence", ("leaf.one",))
        request = dataclasses.replace(
            request,
            identity={
                **request.identity,
                "event_name": "local",
                "execution_context": "local",
                "job": "local",
            },
        )
        document = contract.load_contract_document(ROOT)
        environment = {"HYHOME_CI_GATE_ROOT": str(self.root), "PATH": os.defpath}
        with (
            mock.patch.dict(os.environ, environment, clear=True),
            mock.patch.object(runner, "load_contract_document", return_value=document),
            mock.patch.object(runner, "validate_gate_registry", return_value=()),
            mock.patch.object(runner, "validate_rule_owners", return_value=()),
            mock.patch.object(runner, "collect_changed_paths", return_value=()),
            mock.patch.object(
                runner, "build_public_validation_plan", return_value=plan
            ),
            mock.patch.object(
                runner, "_selection_reasons", return_value=request.selection_reasons
            ),
            mock.patch.object(runner, "local_toolchain_mismatch", return_value=None),
            mock.patch.object(
                runner, "_execution_evidence_request", return_value=request
            ) as capture,
        ):
            self.assertEqual(0, runner.main(["--profile", "changed"]))
        capture.assert_called_once()
        plan_document = json.loads((request.directory / "plan.json").read_bytes())
        result = json.loads((request.directory / "result.json").read_bytes())
        self.assertEqual(request.identity, plan_document["identity"])
        self.assertEqual("PASS", result["rows"][0]["status"])
        self.assertTrue(result["complete"])

    def test_execution_evidence_preserves_failure_and_blocks_remaining(self) -> None:
        self.add_entrypoint(
            "scripts/validation/fail.py",
            "#!/usr/bin/env python3\nraise SystemExit(17)\n",
        )
        self.add_entrypoint("scripts/validation/later.py")
        plan = (
            _invocation("leaf.fail", "scripts/validation/fail.py"),
            _invocation("leaf.later", "scripts/validation/later.py"),
        )
        request = self.evidence_request(
            pathlib.Path(self.temporary.name) / "ci-gate-evidence",
            ("leaf.fail", "leaf.later"),
        )
        runner.seed_execution_evidence(self.root, plan, {"PATH": os.defpath}, request)
        self.assertEqual(
            17,
            runner.execute_execution_plan(
                self.root,
                plan,
                {"PATH": os.defpath},
                evidence=request,
            ),
        )
        result = json.loads((request.directory / "result.json").read_bytes())
        self.assertEqual(["FAIL", "NOT_RUN"], [row["status"] for row in result["rows"]])
        self.assertEqual(17, result["rows"][0]["exit_code"])
        self.assertEqual("blocked_by_prior", result["rows"][1]["reason"])

    def test_execution_evidence_distinguishes_controller_timeout(self) -> None:
        self.add_entrypoint("scripts/validation/timeout.py")
        plan = (_invocation("leaf.timeout", "scripts/validation/timeout.py"),)
        request = self.evidence_request(
            pathlib.Path(self.temporary.name) / "ci-gate-evidence",
            ("leaf.timeout",),
        )
        runner.seed_execution_evidence(self.root, plan, {"PATH": os.defpath}, request)
        with mock.patch.object(
            runner,
            "_run_verified_child",
            return_value=runner._ChildOutcome(124, timed_out=True),
        ):
            self.assertEqual(
                124,
                runner.execute_execution_plan(
                    self.root,
                    plan,
                    {"PATH": os.defpath},
                    evidence=request,
                ),
            )
        result = json.loads((request.directory / "result.json").read_bytes())
        self.assertEqual("ERROR", result["rows"][0]["status"])
        self.assertEqual("TIMEOUT", result["rows"][0]["reason"])

    def test_execution_evidence_finalizes_cancellation_without_running_later(
        self,
    ) -> None:
        self.add_entrypoint("scripts/validation/cancel.py")
        self.add_entrypoint("scripts/validation/later.py")
        plan = (
            _invocation("leaf.cancel", "scripts/validation/cancel.py"),
            _invocation("leaf.later", "scripts/validation/later.py"),
        )
        request = self.evidence_request(
            pathlib.Path(self.temporary.name) / "ci-gate-evidence",
            ("leaf.cancel", "leaf.later"),
        )
        runner.seed_execution_evidence(self.root, plan, {"PATH": os.defpath}, request)
        with (
            mock.patch.object(
                runner,
                "_run_verified_child",
                side_effect=KeyboardInterrupt,
            ),
            self.assertRaises(KeyboardInterrupt),
        ):
            runner.execute_execution_plan(
                self.root,
                plan,
                {"PATH": os.defpath},
                evidence=request,
            )
        result = json.loads((request.directory / "result.json").read_bytes())
        self.assertEqual(
            ["ERROR", "NOT_RUN"], [row["status"] for row in result["rows"]]
        )
        self.assertEqual("CANCELLED", result["rows"][0]["reason"])
        self.assertEqual("blocked_by_prior", result["rows"][1]["reason"])

    def test_execution_failure_remains_primary_when_receipt_update_fails(self) -> None:
        self.add_entrypoint("scripts/validation/fail.py")
        plan = (_invocation("leaf.fail", "scripts/validation/fail.py"),)
        request = self.evidence_request(
            pathlib.Path(self.temporary.name) / "ci-gate-evidence",
            ("leaf.fail",),
        )
        runner.seed_execution_evidence(self.root, plan, {"PATH": os.defpath}, request)
        with (
            mock.patch.object(
                runner,
                "_run_verified_child",
                return_value=runner._ChildOutcome(17),
            ),
            mock.patch.object(
                runner.EvidenceStore,
                "mark_terminal",
                side_effect=runner.EvidenceError("write failed"),
            ),
        ):
            self.assertEqual(
                17,
                runner.execute_execution_plan(
                    self.root,
                    plan,
                    {"PATH": os.defpath},
                    evidence=request,
                ),
            )
        result = json.loads((request.directory / "result.json").read_bytes())
        self.assertEqual("STARTED", result["rows"][0]["status"])
        self.assertFalse(result["complete"])

    def test_termination_signal_is_recorded_before_returning_signal_exit(self) -> None:
        self.add_entrypoint("scripts/validation/cancel.py")
        plan = (_invocation("leaf.cancel", "scripts/validation/cancel.py"),)
        request = self.evidence_request(
            pathlib.Path(self.temporary.name) / "ci-gate-evidence",
            ("leaf.cancel",),
        )
        runner.seed_execution_evidence(self.root, plan, {"PATH": os.defpath}, request)
        with mock.patch.object(
            runner,
            "_run_verified_child",
            side_effect=runner._ExecutionCancelled(signal.SIGTERM),
        ):
            self.assertEqual(
                128 + signal.SIGTERM,
                runner.execute_execution_plan(
                    self.root,
                    plan,
                    {"PATH": os.defpath},
                    evidence=request,
                ),
            )
        result = json.loads((request.directory / "result.json").read_bytes())
        self.assertEqual("ERROR", result["rows"][0]["status"])
        self.assertEqual("CANCELLED", result["rows"][0]["reason"])

    def test_minimal_environment_clears_git_and_shares_one_home(self) -> None:
        self.add_entrypoint("scripts/validation/one.py")
        self.add_entrypoint("scripts/validation/two.py")
        captures: list[dict[str, object]] = []
        with mock.patch.object(
            runner,
            "_run_verified_child",
            side_effect=self.child_interceptor(captures),
        ):
            result = runner.execute_execution_plan(
                self.root,
                (
                    _invocation(
                        "leaf.one",
                        "scripts/validation/one.py",
                        allowed_env_keys=("PR_BASE_SHA",),
                    ),
                    _invocation("leaf.two", "scripts/validation/two.py"),
                ),
                {
                    "PATH": "/usr/bin",
                    "PR_BASE_SHA": "0123456789abcdef0123456789abcdef01234567",
                    "GIT_DIR": "/tmp/hostile",
                    "GIT_CONFIG": "hostile",
                    "PYTHONPATH": "/tmp/hostile",
                    "NODE_OPTIONS": "--require hostile",
                },
            )
        self.assertEqual(0, result)
        self.assertEqual(2, len(captures))
        environments = [capture["env"] for capture in captures]
        self.assertEqual(
            environments[0]["HOME"],  # type: ignore[index]
            environments[1]["HOME"],  # type: ignore[index]
        )
        for environment in environments:
            self.assertEqual("C.UTF-8", environment["LANG"])  # type: ignore[index]
            self.assertRegex(
                environment["HYHOME_CI_GATE_ROOT"],  # type: ignore[index]
                r"\A/proc/self/fd/[0-9]+\Z",
            )
            self.assertNotIn("GIT_DIR", environment)
            self.assertNotIn("GIT_CONFIG", environment)
            self.assertNotIn("NODE_OPTIONS", environment)
            self.assertNotEqual(
                "/tmp/hostile",
                environment["PYTHONPATH"],  # type: ignore[index]
            )
        self.assertFalse(pathlib.Path(environments[0]["HOME"]).exists())  # type: ignore[index]
        self.assertTrue(all(capture["shell"] is False for capture in captures))
        self.assertTrue(
            all(
                capture["item"].entrypoint_fd >= 0  # type: ignore[union-attr]
                for capture in captures
            )
        )
        self._assert_runner_rejects_immutable_and_dangerous_allowed_env_keys()

    def test_timeout_returns_124_and_home_is_cleaned(self) -> None:
        self.add_entrypoint("scripts/validation/timeout.py")
        homes: list[pathlib.Path] = []

        def intercept(
            _root_fd: int,
            _item: runner._VerifiedInvocation,
            environment: dict[str, str],
        ) -> int:
            homes.append(pathlib.Path(environment["HOME"]))
            return 124

        with mock.patch.object(
            runner,
            "_run_verified_child",
            side_effect=intercept,
        ):
            self.assertEqual(
                124,
                runner.execute_execution_plan(
                    self.root,
                    (_invocation("leaf.timeout", "scripts/validation/timeout.py"),),
                    {"PATH": "/usr/bin"},
                ),
            )
        self.assertEqual(1, len(homes))
        self.assertFalse(homes[0].exists())
        self._assert_runner_finalizes_every_adapter_result()
        self._assert_timeout_terminates_child_and_grandchild_process_group()

    def test_unittest_timeout_preserves_only_completed_selector_output(self) -> None:
        adapter_source = pathlib.Path(adapters.__file__).read_text(encoding="utf-8")
        evidence_source = pathlib.Path(evidence.__file__).read_text(encoding="utf-8")
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_adapters.py",
            adapter_source,
        )
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_evidence.py",
            evidence_source,
            mode=0o644,
        )
        self.add_entrypoint("tests/__init__.py", "", mode=0o644)
        self.add_entrypoint("tests/lib/__init__.py", "", mode=0o644)
        self.add_entrypoint(
            "tests/lib/test_ci_progress_complete.py",
            "import unittest\n"
            "class Complete(unittest.TestCase):\n"
            "    def test_complete(self):\n"
            "        print('completed-selector-payload', flush=True)\n",
            mode=0o644,
        )
        ready_path = self.root / "active.ready"
        active_source = (
            "import os,pathlib,subprocess,sys,time,unittest\n"
            "class Active(unittest.TestCase):\n"
            "    def test_active(self):\n"
            "        child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'])\n"
            f"        with open({str(ready_path)!r},'w',encoding='ascii') as stream:\n"
            "            stream.write(f'{os.getpid()} {child.pid}\\n')\n"
            "            stream.flush()\n"
            "        print('unvalidated-active-payload', flush=True)\n"
            "        time.sleep(60)\n"
        )
        self.add_entrypoint(
            "tests/lib/test_ci_progress_active.py",
            active_source,
            mode=0o644,
        )
        output_path = self.root / "adapter-output.txt"
        harness = (
            "#!/usr/bin/env python3\n"
            "import os,sys\n"
            "from scripts.lib.gate import ci_gate_adapters as adapters\n"
            "descriptor=os.open(sys.argv[1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)\n"
            "os.dup2(descriptor,1); os.dup2(descriptor,2); os.close(descriptor)\n"
            "raise SystemExit(adapters.main([\n"
            "    'run-unittest',\n"
            "    'tests.lib.test_ci_progress_complete',\n"
            "    'tests.lib.test_ci_progress_active',\n"
            "    '-v',\n"
            "]))\n"
        )
        self.add_entrypoint("scripts/validation/progress-harness.py", harness)
        os.mkfifo(ready_path)
        ready_fd = os.open(ready_path, os.O_RDONLY | os.O_NONBLOCK)
        result: list[int | BaseException] = []
        invocation = dataclasses.replace(
            _invocation(
                "leaf.unittest-progress",
                "scripts/validation/progress-harness.py",
            ),
            argv=(str(output_path),),
            timeout_seconds=2,
        )

        def execute() -> None:
            try:
                result.append(
                    runner.execute_execution_plan(
                        self.root,
                        (invocation,),
                        {"PATH": os.environ.get("PATH", os.defpath)},
                    )
                )
            except BaseException as error:
                result.append(error)

        worker = threading.Thread(target=execute)
        pidfds: list[int] = []
        try:
            worker.start()
            ready_poll = select.poll()
            ready_poll.register(ready_fd, select.POLLIN)
            self.assertTrue(ready_poll.poll(5000))
            pids = tuple(
                int(value) for value in os.read(ready_fd, 128).decode("ascii").split()
            )
            self.assertEqual(2, len(pids))
            pidfds = [os.pidfd_open(pid) for pid in pids]
            worker.join(timeout=10)
            self.assertFalse(worker.is_alive())
            self.assertEqual([124], result)
            output = output_path.read_text(encoding="utf-8")
            self.assertIn("completed-selector-payload", output)
            self.assertIn(
                "ci-gate-adapter: starting unittest selector "
                "tests.lib.test_ci_progress_active",
                output,
            )
            self.assertNotIn("unvalidated-active-payload", output)
            for pidfd in pidfds:
                exit_poll = select.poll()
                exit_poll.register(pidfd, select.POLLIN)
                self.assertTrue(exit_poll.poll(1000))
        finally:
            for pidfd in pidfds:
                try:
                    signal.pidfd_send_signal(pidfd, signal.SIGKILL)
                except OSError:
                    pass
                os.close(pidfd)
            os.close(ready_fd)

    def test_executor_exception_always_cleans_home(self) -> None:
        created = self.root / "executor-home"

        def create_home(*_args: object, **_kwargs: object) -> str:
            created.mkdir()
            return str(created)

        with (
            mock.patch.object(runner.tempfile, "mkdtemp", side_effect=create_home),
            self.assertRaisesRegex(RuntimeError, "executor failed"),
        ):
            runner.execute_execution_plan(
                self.root,
                (_invocation("leaf.one", "unused.py"),),
                {"PATH": "/usr/bin"},
                executor=lambda _invocation: (_ for _ in ()).throw(
                    RuntimeError("executor failed")
                ),
            )
        self.assertFalse(created.exists())
        self._assert_home_cleanup_failure_is_value_free_and_not_silent()

    def test_parallel_readonly_document_plan_overlaps_and_returns_first_failure(
        self,
    ) -> None:
        barrier_dir = self.root / "parallel-barrier"
        barrier_dir.mkdir()
        first_script = (
            "#!/usr/bin/env python3\n"
            "import pathlib, sys, time\n"
            "d = pathlib.Path(sys.argv[1])\n"
            "(d / 'first.ready').write_text('1', encoding='utf-8')\n"
            "deadline = time.monotonic() + 3.0\n"
            "while not (d / 'second.ready').exists():\n"
            "    if time.monotonic() >= deadline:\n"
            "        raise SystemExit(99)\n"
            "    time.sleep(0.01)\n"
            "raise SystemExit(7)\n"
        )
        second_script = (
            "#!/usr/bin/env python3\n"
            "import pathlib, sys, time\n"
            "d = pathlib.Path(sys.argv[1])\n"
            "(d / 'second.ready').write_text('1', encoding='utf-8')\n"
            "deadline = time.monotonic() + 3.0\n"
            "while not (d / 'first.ready').exists():\n"
            "    if time.monotonic() >= deadline:\n"
            "        raise SystemExit(98)\n"
            "    time.sleep(0.01)\n"
            "raise SystemExit(0)\n"
        )
        self.add_entrypoint("scripts/validation/doc-first.py", first_script)
        self.add_entrypoint("scripts/validation/doc-second.py", second_script)
        plan = (
            dataclasses.replace(
                _invocation(
                    "leaf.local-document-metadata-tests",
                    "scripts/validation/doc-first.py",
                ),
                argv=(str(barrier_dir),),
            ),
            dataclasses.replace(
                _invocation(
                    "leaf.local-document-corpus-lifecycle-tests",
                    "scripts/validation/doc-second.py",
                ),
                argv=(str(barrier_dir),),
            ),
        )
        exit_code = runner.execute_execution_plan(
            self.root,
            plan,
            {"PATH": os.environ.get("PATH", os.defpath)},
        )
        self.assertEqual(7, exit_code)
        self.assertTrue((barrier_dir / "first.ready").is_file())
        self.assertTrue((barrier_dir / "second.ready").is_file())

    def test_mixed_sequential_and_parallel_batches_preserve_barrier_order(
        self,
    ) -> None:
        trace_dir = self.root / "mixed-batch"
        trace_dir.mkdir()
        before_script = (
            "#!/usr/bin/env python3\n"
            "import pathlib, sys\n"
            "d = pathlib.Path(sys.argv[1])\n"
            "(d / 'before.done').write_text('1', encoding='utf-8')\n"
        )
        par_a = (
            "#!/usr/bin/env python3\n"
            "import pathlib, sys, time\n"
            "d = pathlib.Path(sys.argv[1])\n"
            "if not (d / 'before.done').exists(): raise SystemExit(11)\n"
            "(d / 'a.ready').write_text('1', encoding='utf-8')\n"
            "end = time.monotonic() + 3.0\n"
            "while not (d / 'b.ready').exists():\n"
            "    if time.monotonic() >= end: raise SystemExit(12)\n"
            "    time.sleep(0.01)\n"
            "(d / 'a.done').write_text('1', encoding='utf-8')\n"
        )
        par_b = (
            "#!/usr/bin/env python3\n"
            "import pathlib, sys, time\n"
            "d = pathlib.Path(sys.argv[1])\n"
            "if not (d / 'before.done').exists(): raise SystemExit(21)\n"
            "(d / 'b.ready').write_text('1', encoding='utf-8')\n"
            "end = time.monotonic() + 3.0\n"
            "while not (d / 'a.ready').exists():\n"
            "    if time.monotonic() >= end: raise SystemExit(22)\n"
            "    time.sleep(0.01)\n"
            "(d / 'b.done').write_text('1', encoding='utf-8')\n"
        )
        after_script = (
            "#!/usr/bin/env python3\n"
            "import pathlib, sys\n"
            "d = pathlib.Path(sys.argv[1])\n"
            "if not ((d / 'a.done').exists() and (d / 'b.done').exists()):\n"
            "    raise SystemExit(31)\n"
            "(d / 'after.done').write_text('1', encoding='utf-8')\n"
        )
        self.add_entrypoint("scripts/validation/seq-before.py", before_script)
        self.add_entrypoint("scripts/validation/par-a.py", par_a)
        self.add_entrypoint("scripts/validation/par-b.py", par_b)
        self.add_entrypoint("scripts/validation/seq-after.py", after_script)
        plan = (
            dataclasses.replace(
                _invocation(
                    "leaf.repo-metadata-base", "scripts/validation/seq-before.py"
                ),
                argv=(str(trace_dir),),
            ),
            dataclasses.replace(
                _invocation(
                    "leaf.ai-web-gate-regressions", "scripts/validation/par-a.py"
                ),
                argv=(str(trace_dir),),
            ),
            dataclasses.replace(
                _invocation(
                    "leaf.openbao-contract-regressions", "scripts/validation/par-b.py"
                ),
                argv=(str(trace_dir),),
            ),
            dataclasses.replace(
                _invocation(
                    "setup.frontend-node-dependencies",
                    "scripts/validation/seq-after.py",
                ),
                argv=(str(trace_dir),),
            ),
        )
        exit_code = runner.execute_execution_plan(
            self.root,
            plan,
            {"PATH": os.environ.get("PATH", os.defpath)},
        )
        self.assertEqual(0, exit_code)
        self.assertTrue((trace_dir / "after.done").is_file())

    def test_parallel_readonly_batch_records_worker_start_not_queue_wait(
        self,
    ) -> None:
        slow_script = "#!/usr/bin/env python3\nimport time\ntime.sleep(0.35)\n"
        fast_script = "#!/usr/bin/env python3\nraise SystemExit(0)\n"
        self.add_entrypoint("scripts/validation/slow-a.py", slow_script)
        self.add_entrypoint("scripts/validation/slow-b.py", slow_script)
        self.add_entrypoint("scripts/validation/fast-c.py", fast_script)
        plan = (
            _invocation("leaf.ai-web-gate-regressions", "scripts/validation/slow-a.py"),
            _invocation(
                "leaf.openbao-contract-regressions", "scripts/validation/slow-b.py"
            ),
            _invocation(
                "leaf.n8n-workflow-regressions", "scripts/validation/fast-c.py"
            ),
        )
        started: dict[str, str] = {}
        durations: dict[str, int] = {}

        class _SpyStore:
            def mark_started(self, gate_id: str, *, started_at_utc: str) -> None:
                started[gate_id] = started_at_utc

            def mark_terminal(
                self,
                gate_id: str,
                *,
                status: str,
                exit_code: int,
                ended_at_utc: str,
                duration_ms: int,
                reason: str | None = None,
            ) -> None:
                durations[gate_id] = duration_ms

            def finalize(self, *, blocked_reason: str | None = None) -> None:
                return None

        path_value = os.environ.get("PATH", os.defpath)
        root_fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        home = self.root / "telemetry-home"
        home.mkdir()
        try:
            verified = tuple(
                runner._verify_invocation(root_fd, item, path_value) for item in plan
            )
            exit_code = runner._execute_parallel_readonly_batch(
                root_fd,
                home,
                verified,
                {"PATH": path_value, "CI": "true"},
                python_bootstrap=home / "py",
                store=_SpyStore(),  # type: ignore[arg-type]
            )
        finally:
            os.close(root_fd)
        self.assertEqual(0, exit_code)
        self.assertGreaterEqual(durations["leaf.ai-web-gate-regressions"], 300)
        self.assertGreaterEqual(durations["leaf.openbao-contract-regressions"], 300)
        # Third leaf waits in the 2-worker pool, so its execution duration must
        # exclude the ~350ms queue wait time.
        self.assertLess(durations["leaf.n8n-workflow-regressions"], 250)
        self.assertGreater(
            started["leaf.n8n-workflow-regressions"],
            started["leaf.ai-web-gate-regressions"],
        )

    def test_symlink_untracked_mode_shebang_regular_and_cwd_fail_closed(
        self,
    ) -> None:
        valid = self.add_entrypoint("scripts/validation/valid.py")
        untracked = self.add_entrypoint(
            "scripts/validation/untracked.py",
            tracked=False,
        )
        wrong_mode = self.add_entrypoint(
            "scripts/validation/wrong-mode.py",
            mode=0o644,
        )
        unsupported = self.add_entrypoint(
            "scripts/validation/unsupported.py",
            "#!/bin/sh\nexit 0\n",
        )
        directory = self.root / "scripts/validation/not-regular.py"
        directory.mkdir()
        REAL_SUBPROCESS_RUN(
            [
                "git",
                "add",
                "--intent-to-add",
                "--",
                str(directory.relative_to(self.root)),
            ],
            cwd=self.root,
            check=False,
        )
        leaf_link = self.root / "scripts/validation/leaf-link.py"
        leaf_link.symlink_to(valid.name)
        parent_link = self.root / "linked"
        parent_link.symlink_to(self.root / "scripts", target_is_directory=True)
        cases = (
            (
                _invocation("leaf.symlink", "scripts/validation/leaf-link.py"),
                "ci-gate-entrypoint-symlink",
            ),
            (
                _invocation("leaf.parent", "linked/validation/valid.py"),
                "ci-gate-entrypoint-symlink",
            ),
            (
                _invocation("leaf.untracked", str(untracked.relative_to(self.root))),
                "ci-gate-entrypoint-untracked",
            ),
            (
                _invocation("leaf.mode", str(wrong_mode.relative_to(self.root))),
                "ci-gate-entrypoint-mode",
            ),
            (
                _invocation("leaf.shebang", str(unsupported.relative_to(self.root))),
                "ci-gate-entrypoint-shebang",
            ),
            (
                _invocation("leaf.regular", str(directory.relative_to(self.root))),
                "ci-gate-entrypoint-not-regular",
            ),
            (
                _invocation(
                    "leaf.cwd",
                    "scripts/validation/valid.py",
                    cwd="../outside",
                ),
                "ci-gate-cwd-invalid",
            ),
        )
        for invocation, expected_code in cases:
            with self.subTest(expected_code=expected_code):
                with self.assertRaises(contract.GateContractError) as caught:
                    runner.execute_execution_plan(
                        self.root,
                        (invocation,),
                        {"PATH": "/usr/bin"},
                    )
                self.assertEqual(expected_code, caught.exception.code)

    def test_path_replacement_after_open_executes_verified_descriptor(self) -> None:
        path = self.add_entrypoint(
            "scripts/validation/bound.py",
            "#!/usr/bin/env python3\n# original inode\nraise SystemExit(0)\n",
        )
        replacement = self.root / "replacement.py"
        replacement.write_text(
            "#!/usr/bin/env python3\n# replacement inode\nraise SystemExit(9)\n",
            encoding="utf-8",
        )
        replacement.chmod(0o755)
        observed: list[bytes] = []

        def intercept(
            _root_fd: int,
            item: runner._VerifiedInvocation,
            _environment: dict[str, str],
        ) -> int:
            os.replace(replacement, path)
            observed.append(os.pread(item.entrypoint_fd, 4096, 0))
            return 0

        with mock.patch.object(
            runner,
            "_run_verified_child",
            side_effect=intercept,
        ):
            self.assertEqual(
                0,
                runner.execute_execution_plan(
                    self.root,
                    (_invocation("leaf.bound", "scripts/validation/bound.py"),),
                    {"PATH": "/usr/bin"},
                ),
            )
        self.assertIn(b"original inode", observed[0])
        self.assertNotIn(b"replacement inode", observed[0])
        self._assert_descriptor_root_survives_path_replacement()

    def test_descriptor_mode_preserves_root_and_python_sibling_imports(
        self,
    ) -> None:
        self.add_entrypoint(
            "scripts/validation/sibling.py",
            "VALUE = 42\n",
            mode=0o644,
        )
        python_entrypoint = self.add_entrypoint(
            "scripts/validation/python-entry.py",
            (
                "#!/usr/bin/env python3\n"
                "import os\n"
                "import sibling\n"
                "from pathlib import Path\n"
                "root = Path(os.environ['HYHOME_CI_GATE_ROOT'])\n"
                "raise SystemExit(0 if sibling.VALUE == 42 and root.is_dir() else 7)\n"
            ),
        )
        bash_entrypoint = self.add_entrypoint(
            "scripts/validation/bash-entry.sh",
            (
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                'test -d "$HYHOME_CI_GATE_ROOT"\n'
            ),
        )
        self.assertTrue(python_entrypoint.exists())
        self.assertTrue(bash_entrypoint.exists())
        self.assertEqual(
            0,
            runner.execute_execution_plan(
                self.root,
                (
                    _invocation(
                        "leaf.python",
                        "scripts/validation/python-entry.py",
                    ),
                    _invocation(
                        "leaf.bash",
                        "scripts/validation/bash-entry.sh",
                    ),
                ),
                {
                    "PATH": os.environ.get("PATH", os.defpath),
                    "PYTHONPATH": "/tmp/hostile",
                },
            ),
        )
        self._assert_registered_adapter_integrations()
        self._assert_python_startup_ignores_untracked_sitecustomize()

    def _assert_descriptor_root_survives_path_replacement(self) -> None:
        adapter_source = pathlib.Path(adapters.__file__).read_text(encoding="utf-8")
        evidence_source = pathlib.Path(evidence.__file__).read_text(encoding="utf-8")
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_adapters.py",
            adapter_source,
        )
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_evidence.py",
            evidence_source,
            mode=0o644,
        )
        original_root = self.root.with_name(f"{self.root.name}-original")
        real_verify = runner._verify_invocation
        replaced = False

        def replace_after_verify(*args: object, **kwargs: object):
            nonlocal replaced
            verified = real_verify(*args, **kwargs)
            if not replaced:
                self.root.rename(original_root)
                self.root.mkdir()
                replaced = True
            return verified

        with mock.patch.object(
            runner,
            "_verify_invocation",
            side_effect=replace_after_verify,
        ):
            try:
                self.assertEqual(
                    0,
                    runner.execute_execution_plan(
                        self.root,
                        (
                            dataclasses.replace(
                                _invocation(
                                    "leaf.shell-syntax",
                                    "scripts/lib/gate/ci_gate_adapters.py",
                                ),
                                argv=("check-shell-syntax",),
                            ),
                        ),
                        {"PATH": os.environ.get("PATH", os.defpath)},
                    ),
                )
                self.assertTrue(
                    (original_root / "scripts/lib/gate/ci_gate_adapters.py").is_file()
                )
                self.assertFalse(
                    (self.root / "scripts/lib/gate/ci_gate_adapters.py").exists()
                )
            finally:
                if replaced:
                    shutil.rmtree(self.root)
                    original_root.rename(self.root)

    def _assert_python_startup_ignores_untracked_sitecustomize(self) -> None:
        injected = self.root / "sitecustomize-ran"
        (self.root / "sitecustomize.py").write_text(
            (
                "from pathlib import Path\n"
                f"Path({str(injected)!r}).write_text('injected')\n"
            ),
            encoding="utf-8",
        )
        adapter_source = pathlib.Path(adapters.__file__).read_text(encoding="utf-8")
        evidence_source = pathlib.Path(evidence.__file__).read_text(encoding="utf-8")
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_adapters.py",
            adapter_source,
        )
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_evidence.py",
            evidence_source,
            mode=0o644,
        )
        fake_bin = self.root / "fake-bin-isolation"
        fake_bin.mkdir()
        fake_zizmor = fake_bin / "zizmor"
        fake_zizmor.write_text(
            self._fd_inventory_uvx_source(),
            encoding="utf-8",
        )
        fake_zizmor.chmod(0o755)
        invocation = dataclasses.replace(
            _invocation(
                "leaf.zizmor",
                "scripts/lib/gate/ci_gate_adapters.py",
            ),
            argv=("run-zizmor-sarif",),
        )
        self.assertEqual(
            0,
            runner.execute_execution_plan(
                self.root,
                (invocation,),
                {"PATH": (f"{fake_bin}:{os.environ.get('PATH', os.defpath)}")},
            ),
        )
        self.assertFalse(injected.exists())
        self.assertEqual(
            b'{"runs":[]}\n',
            (self.root / "results.sarif").read_bytes(),
        )
        (self.root / "results.sarif").unlink()

    def _assert_registered_adapter_integrations(self) -> None:
        adapter_source = pathlib.Path(adapters.__file__).read_text(encoding="utf-8")
        evidence_source = pathlib.Path(evidence.__file__).read_text(encoding="utf-8")
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_adapters.py",
            adapter_source,
        )
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_evidence.py",
            evidence_source,
            mode=0o644,
        )
        fake_bin = self.root / "fake-bin"
        fake_bin.mkdir()
        fake_zizmor = fake_bin / "zizmor"
        fake_zizmor.write_text(
            self._fd_inventory_uvx_source(),
            encoding="utf-8",
        )
        fake_zizmor.chmod(0o755)
        plan = (
            dataclasses.replace(
                _invocation(
                    "leaf.shell-syntax",
                    "scripts/lib/gate/ci_gate_adapters.py",
                ),
                argv=("check-shell-syntax",),
            ),
            dataclasses.replace(
                _invocation(
                    "leaf.zizmor",
                    "scripts/lib/gate/ci_gate_adapters.py",
                ),
                argv=("run-zizmor-sarif",),
            ),
        )
        self.assertEqual(
            0,
            runner.execute_execution_plan(
                self.root,
                plan,
                {"PATH": (f"{fake_bin}:{os.environ.get('PATH', os.defpath)}")},
            ),
        )
        self.assertEqual(
            b'{"runs":[]}\n',
            (self.root / "results.sarif").read_bytes(),
        )
        (self.root / "results.sarif").unlink()

    def _fd_inventory_uvx_source(self) -> str:
        return (
            "#!/usr/bin/env python3\n"
            "import os, pathlib\n"
            "root=pathlib.Path(os.environ['HYHOME_CI_GATE_ROOT'])\n"
            "visible=[]\n"
            "for name in os.listdir('/proc/self/fd'):\n"
            "    number=int(name)\n"
            "    if number <= 2: continue\n"
            "    try: target=os.readlink('/proc/self/fd/'+name)\n"
            "    except OSError: continue\n"
            "    visible.append(target)\n"
            "valid=(len(visible)==1 and "
            "pathlib.Path(visible[0]).samefile(root) and "
            "os.getpgrp()==os.getpgid(os.getppid()))\n"
            "if not valid: raise SystemExit(9)\n"
            "print('{\"runs\":[]}')\n"
        )

    def _assert_timeout_terminates_child_and_grandchild_process_group(
        self,
    ) -> None:
        child_source = (
            "import os,pathlib,signal,subprocess,sys,time\n"
            "mode,ready,ack,release,trigger=sys.argv[1:]\n"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            'grand_source="import pathlib,signal,sys,time; "\n'
            'grand_source+="signal.signal(signal.SIGTERM, signal.SIG_IGN); "\n'
            'grand_source+="release=pathlib.Path(sys.argv[1]); "\n'
            'grand_source+="\\nwhile not release.exists(): time.sleep(0.01)"\n'
            "grand=subprocess.Popen([sys.executable,'-c',grand_source,release])\n"
            "with open(ready,'w',encoding='ascii') as stream:\n"
            "    stream.write(f'{os.getpid()} {grand.pid}\\n')\n"
            "    stream.flush()\n"
            "while not pathlib.Path(ack).exists(): time.sleep(0.01)\n"
            "if mode == 'safe-normal':\n"
            "    pathlib.Path(release).touch()\n"
            "    grand.wait()\n"
            "elif mode == 'overflow':\n"
            f"    os.write(1, b'x' * ({1024 * 1024 + 1}))\n"
            "    time.sleep(60)\n"
            "elif mode == 'read-error':\n"
            "    pathlib.Path(trigger).touch()\n"
            "    os.write(1, b'x')\n"
            "    time.sleep(60)\n"
            "else:\n"
            "    time.sleep(60)\n"
        )
        harness = (
            "#!/usr/bin/env python3\n"
            "import pathlib,subprocess,sys,time\n"
            "from scripts.lib.gate import ci_gate_adapters as adapters\n"
            "mode,ready,ack,release,trigger=sys.argv[1:]\n"
            f"source={child_source!r}\n"
            "command=(sys.executable,'-c',source,mode,ready,ack,release,trigger)\n"
            "if mode in {'timeout','nonzero'}:\n"
            "    child=subprocess.Popen(command)\n"
            "    while not pathlib.Path(ack).exists(): time.sleep(0.01)\n"
            "    if mode == 'timeout': time.sleep(60)\n"
            "    raise SystemExit(17)\n"
            "if mode == 'read-error':\n"
            "    real_read=adapters.os.read\n"
            "    def controlled_read(descriptor, size):\n"
            "        if pathlib.Path(trigger).exists():\n"
            "            raise OSError('private read payload')\n"
            "        return real_read(descriptor, size)\n"
            "    adapters.os.read=controlled_read\n"
            "try:\n"
            "    result=adapters._run_child(\n"
            "        command,\n"
            "        root=pathlib.Path(adapters.os.environ['HYHOME_CI_GATE_ROOT']),\n"
            "        environ=adapters.os.environ,\n"
            "        capture_output=mode in {'overflow','read-error'},\n"
            "    )\n"
            "except adapters.AdapterError:\n"
            "    raise SystemExit(2)\n"
            "raise SystemExit(result.returncode)\n"
        )
        adapter_source = pathlib.Path(adapters.__file__).read_text(encoding="utf-8")
        evidence_source = pathlib.Path(evidence.__file__).read_text(encoding="utf-8")
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_adapters.py",
            adapter_source,
        )
        self.add_entrypoint(
            "scripts/lib/gate/ci_gate_evidence.py",
            evidence_source,
            mode=0o644,
        )
        self.add_entrypoint("scripts/validation/tree-harness.py", harness)
        for mode, expected in (
            ("timeout", 124),
            ("overflow", 2),
            ("read-error", 2),
            ("nonzero", 17),
            ("safe-normal", 0),
        ):
            with self.subTest(lifecycle=mode):
                ready_path = self.root / f"{mode}.ready"
                ack_path = self.root / f"{mode}.ack"
                release_path = self.root / f"{mode}.release"
                trigger_path = self.root / f"{mode}.trigger"
                os.mkfifo(ready_path)
                ready_fd = os.open(
                    ready_path,
                    os.O_RDONLY | os.O_NONBLOCK,
                )
                result_read_fd, result_write_fd = os.pipe2(os.O_CLOEXEC)
                result: list[int | BaseException] = []
                pidfds: list[int] = []
                invocation = dataclasses.replace(
                    _invocation(
                        f"leaf.lifecycle-{mode}",
                        "scripts/validation/tree-harness.py",
                    ),
                    argv=(
                        mode,
                        str(ready_path),
                        str(ack_path),
                        str(release_path),
                        str(trigger_path),
                    ),
                    timeout_seconds=1 if mode == "timeout" else 10,
                )

                def execute() -> None:
                    try:
                        result.append(
                            runner.execute_execution_plan(
                                self.root,
                                (invocation,),
                                {
                                    "PATH": os.environ.get(
                                        "PATH",
                                        os.defpath,
                                    )
                                },
                            )
                        )
                    except BaseException as error:
                        result.append(error)
                    finally:
                        os.write(result_write_fd, b"done")
                        os.close(result_write_fd)

                worker = threading.Thread(target=execute)
                try:
                    worker.start()
                    ready_poll = select.poll()
                    ready_poll.register(ready_fd, select.POLLIN)
                    self.assertTrue(ready_poll.poll(5000))
                    pids = tuple(
                        int(value)
                        for value in os.read(ready_fd, 128).decode("ascii").split()
                    )
                    self.assertEqual(2, len(pids))
                    pidfds = [os.pidfd_open(pid) for pid in pids]
                    ack_path.touch()
                    result_poll = select.poll()
                    result_poll.register(result_read_fd, select.POLLIN)
                    self.assertTrue(result_poll.poll(15000))
                    os.read(result_read_fd, 16)
                    worker.join()
                    self.assertEqual([expected], result)
                    for pidfd in pidfds:
                        exit_poll = select.poll()
                        exit_poll.register(pidfd, select.POLLIN)
                        self.assertTrue(exit_poll.poll(1000))
                finally:
                    for pidfd in pidfds:
                        try:
                            signal.pidfd_send_signal(
                                pidfd,
                                signal.SIGKILL,
                            )
                        except OSError:
                            pass
                        os.close(pidfd)
                    os.close(ready_fd)
                    os.close(result_read_fd)

    def _assert_runner_finalizes_every_adapter_result(self) -> None:
        item = runner._VerifiedInvocation(
            _invocation("leaf.lifecycle", "scripts/validation/lifecycle.py"),
            entrypoint_fd=42,
            cwd_fd=43,
            interpreter="python",
        )
        self._assert_runner_pre_bind_taxonomy(item)
        self._assert_runner_phase_owned_transitions(item)
        self._assert_runner_recovery_owned_transitions(item)
        for outcome, expected in ((0, 0), (17, 17), ("timeout", 124)):
            with self.subTest(outcome=outcome):
                process = mock.Mock(pid=43210)
                trace: list[object] = []

                def wait(timeout: float) -> int:
                    trace.append(("wait", timeout))
                    if outcome == "timeout" and not any(
                        entry
                        in {
                            ("signal", signal.SIGTERM),
                            ("signal", signal.SIGKILL),
                        }
                        for entry in trace
                    ):
                        raise subprocess.TimeoutExpired(("adapter",), 60)
                    return 9 if outcome == "timeout" else int(outcome)

                process.wait.side_effect = wait
                process.poll.side_effect = AssertionError(
                    "poll before identity-safe finalization"
                )
                process.communicate.side_effect = AssertionError(
                    "communicate before identity-safe finalization"
                )
                readiness = [False, False, True] if outcome == "timeout" else [True]

                def pidfd_ready(
                    descriptor: int,
                    timeout: float,
                ) -> bool:
                    trace.append(("ready", descriptor, timeout))
                    return readiness.pop(0)

                def signal_group(pgid: int, signum: int) -> None:
                    self.assertNotIn(
                        "wait",
                        [entry[0] for entry in trace if isinstance(entry, tuple)],
                    )
                    trace.append(("signal", signum))

                def members(
                    pgid: int,
                    leader_pid: int,
                    **_kwargs: object,
                ) -> tuple[int, ...]:
                    self.assertEqual(43210, pgid)
                    self.assertEqual(43210, leader_pid)
                    self.assertNotIn(
                        "wait",
                        [entry[0] for entry in trace if isinstance(entry, tuple)],
                    )
                    trace.append(("members", pgid))
                    return ()

                with (
                    mock.patch.object(
                        runner.subprocess,
                        "Popen",
                        return_value=process,
                    ) as popen,
                    mock.patch.object(
                        runner.os,
                        "pidfd_open",
                        side_effect=lambda pid: trace.append(("pidfd-open", pid)) or 91,
                    ) as pidfd_open,
                    mock.patch.object(
                        runner,
                        "_pidfd_ready",
                        side_effect=pidfd_ready,
                        create=True,
                    ),
                    mock.patch.object(
                        runner,
                        "_same_pgid_members",
                        side_effect=members,
                        create=True,
                    ),
                    mock.patch.object(
                        runner.os,
                        "killpg",
                        side_effect=signal_group,
                    ) as killpg,
                    mock.patch.object(
                        runner,
                        "_wait_for_process_group_absence",
                        return_value=True,
                        create=True,
                    ),
                    mock.patch.object(
                        runner.os,
                        "close",
                        side_effect=lambda descriptor: trace.append(
                            ("close", descriptor)
                        ),
                    ) as close,
                ):
                    self.assertEqual(
                        expected,
                        runner._run_verified_child(
                            41,
                            item,
                            {"PATH": "/usr/bin"},
                        ),
                    )
                self.assertTrue(popen.call_args.kwargs["start_new_session"])
                self.assertEqual(
                    (41, 42, 43),
                    popen.call_args.kwargs["pass_fds"],
                )
                pidfd_open.assert_called_once_with(43210)
                process.poll.assert_not_called()
                process.communicate.assert_not_called()
                process.wait.assert_called_once_with(
                    timeout=runner._TERMINATION_GRACE_SECONDS
                )
                self.assertEqual(
                    [signal.SIGTERM]
                    if outcome != "timeout"
                    else [signal.SIGTERM, signal.SIGKILL],
                    [call.args[1] for call in killpg.call_args_list],
                )
                close.assert_called_once_with(91)
                wait_index = next(
                    index
                    for index, entry in enumerate(trace)
                    if isinstance(entry, tuple) and entry[0] == "wait"
                )
                for index, entry in enumerate(trace):
                    if isinstance(entry, tuple) and entry[0] in {"signal", "members"}:
                        self.assertLess(index, wait_index)
        self._assert_runner_recovery_and_proc_contracts(item)

    def _assert_runner_pre_bind_taxonomy(
        self,
        item: runner._VerifiedInvocation,
    ) -> None:
        for ordinary_error in (
            OSError("private pre-bind os payload"),
            RuntimeError("private pre-bind runtime payload"),
        ):
            with (
                self.subTest(pre_bind_error=type(ordinary_error).__name__),
                mock.patch.object(
                    runner.subprocess,
                    "Popen",
                    side_effect=ordinary_error,
                ),
            ):
                try:
                    runner._run_verified_child(
                        41,
                        item,
                        {"PATH": "/usr/bin"},
                    )
                except BaseException as caught:
                    self.assertIsInstance(
                        caught,
                        contract.GateContractError,
                    )
                    self.assertEqual(
                        "ci-gate-child-exec",
                        getattr(caught, "code", None),
                    )
                    rendered = "".join(traceback.format_exception(caught))
                    self.assertNotIn("private", rendered)
                else:
                    self.fail("ordinary pre-bind failure did not fail closed")

        for control_flow in (
            KeyboardInterrupt("private pre-bind interrupt"),
            SystemExit("private pre-bind exit"),
            GeneratorExit("private pre-bind generator"),
        ):
            with (
                self.subTest(pre_bind_control_flow=type(control_flow).__name__),
                mock.patch.object(
                    runner.subprocess,
                    "Popen",
                    side_effect=control_flow,
                ),
            ):
                try:
                    runner._run_verified_child(
                        41,
                        item,
                        {"PATH": "/usr/bin"},
                    )
                except BaseException as caught:
                    self.assertIs(control_flow, caught)
                else:
                    self.fail("pre-bind control flow was not re-raised")

    def _assert_runner_phase_owned_transitions(
        self,
        item: runner._VerifiedInvocation,
    ) -> None:
        lifecycle_type = getattr(runner, "_ProcessLifecycle", None)
        phases = (
            "bound-process-before-pidfd",
            "pidfd-acquired-before-readiness",
            "finalized-group-before-reap",
            "reap-started-before-wait",
            "wait-interruption",
            "close-started-interruption",
        )
        for phase in phases:
            with self.subTest(phase_owned_transition=phase):
                if lifecycle_type is None:
                    self.fail("the runner lacks a phase-owned lifecycle state")
                self._exercise_runner_phase_owned_transition(
                    item,
                    lifecycle_type,
                    phase,
                )

    def _exercise_runner_phase_owned_transition(
        self,
        item: runner._VerifiedInvocation,
        lifecycle_type: type[object],
        phase: str,
    ) -> None:
        process = mock.Mock(pid=43210)
        process.poll.side_effect = AssertionError("forbidden poll")
        process.communicate.side_effect = AssertionError("forbidden communicate")
        trace: list[tuple[str, object]] = []
        interruption_by_phase: dict[str, BaseException] = {
            "bound-process-before-pidfd": KeyboardInterrupt(
                "private bound-process interruption"
            ),
            "pidfd-acquired-before-readiness": SystemExit(
                "private pidfd-acquired interruption"
            ),
            "finalized-group-before-reap": GeneratorExit(
                "private finalized-group interruption"
            ),
            "reap-started-before-wait": KeyboardInterrupt(
                "private reap-started interruption"
            ),
            "wait-interruption": GeneratorExit("private wait interruption"),
            "close-started-interruption": SystemExit(
                "private close-started interruption"
            ),
        }
        interruption = interruption_by_phase[phase]
        transition_for_phase = {
            "bound-process-before-pidfd": "process-bound",
            "pidfd-acquired-before-readiness": "pidfd-acquired",
            "finalized-group-before-reap": "group-finalized",
            "reap-started-before-wait": "reap-started",
            "close-started-interruption": "pidfd-close-started",
        }.get(phase)
        transition_methods = {
            "start_process": "process-bound",
            "acquire_pidfd": "pidfd-acquired",
            "mark_group_finalized": "group-finalized",
            "mark_reap_started": "reap-started",
            "mark_pidfd_close_attempted": "pidfd-close-started",
        }
        originals = {name: getattr(lifecycle_type, name) for name in transition_methods}

        def transition_wrapper(
            method_name: str,
            event_name: str,
        ):
            original = originals[method_name]

            def wrapped(
                state: object,
                *args: object,
                **kwargs: object,
            ) -> object:
                result = original(state, *args, **kwargs)
                if event_name == "process-bound":
                    self.assertIs(state.process, process)
                elif event_name == "pidfd-acquired":
                    self.assertTrue(state.pidfd_acquired)
                    self.assertEqual(91, state.pidfd)
                elif event_name == "group-finalized":
                    self.assertTrue(state.group_finalized)
                elif event_name == "reap-started":
                    self.assertTrue(state.reap_started)
                else:
                    self.assertTrue(state.pidfd_close_attempted)
                trace.append((event_name, True))
                if transition_for_phase == event_name:
                    raise interruption
                return result

            return wrapped

        def pidfd_open(pid: int) -> int:
            trace.append(("pidfd-open", pid))
            return 91

        def ready(descriptor: int, _timeout: float) -> bool:
            trace.append(("ready", descriptor))
            return True

        def signal_group(pgid: int, signum: int) -> None:
            self.assertEqual(43210, pgid)
            trace.append(("signal", signum))

        def members(
            pgid: int,
            leader_pid: int,
            **_kwargs: object,
        ) -> tuple[int, ...]:
            self.assertEqual((43210, 43210), (pgid, leader_pid))
            trace.append(("members", pgid))
            return ()

        def wait(*, timeout: float) -> int:
            trace.append(("wait", timeout))
            if phase == "wait-interruption":
                raise interruption
            return 0

        def close(descriptor: int) -> None:
            trace.append(("close", descriptor))

        process.wait.side_effect = wait
        caught: BaseException | None = None
        with contextlib.ExitStack() as stack:
            stack.enter_context(
                mock.patch.object(
                    runner.subprocess,
                    "Popen",
                    return_value=process,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner.os,
                    "pidfd_open",
                    side_effect=pidfd_open,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner,
                    "_pidfd_ready",
                    side_effect=ready,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner,
                    "_same_pgid_members",
                    side_effect=members,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner.os,
                    "killpg",
                    side_effect=signal_group,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner.os,
                    "close",
                    side_effect=close,
                )
            )
            for method_name, event_name in transition_methods.items():
                stack.enter_context(
                    mock.patch.object(
                        lifecycle_type,
                        method_name,
                        new=transition_wrapper(method_name, event_name),
                    )
                )
            try:
                runner._run_verified_child(
                    41,
                    item,
                    {"PATH": "/usr/bin"},
                )
            except BaseException as error:
                caught = error
            else:
                self.fail("phase-owned transition did not interrupt")

        self.assertIsNotNone(caught)
        if phase in {
            "bound-process-before-pidfd",
            "pidfd-acquired-before-readiness",
            "finalized-group-before-reap",
        }:
            self.assertIs(interruption, caught)
        else:
            self.assertIsInstance(caught, contract.GateContractError)
            self.assertEqual(
                "ci-gate-runner-cleanup",
                getattr(caught, "code", None),
            )
            self.assertNotIn("private", str(caught))

        labels = [event[0] for event in trace]
        self.assertLessEqual(labels.count("wait"), 1)
        self.assertLessEqual(labels.count("pidfd-close-started"), 1)
        self.assertLessEqual(labels.count("close"), 1)
        if "reap-started" in labels:
            reap_index = labels.index("reap-started")
            self.assertFalse(
                {"signal", "ready", "members"} & set(labels[reap_index + 1 :]),
                "post-reap numeric or observation action is forbidden",
            )
            if "wait" in labels:
                self.assertLess(reap_index, labels.index("wait"))

        if phase == "bound-process-before-pidfd":
            self.assertEqual("process-bound", labels[0])
            self.assertNotIn("pidfd-acquired", labels)
        elif phase == "pidfd-acquired-before-readiness":
            self.assertLess(
                labels.index("pidfd-acquired"),
                labels.index("ready"),
            )
        elif phase == "finalized-group-before-reap":
            self.assertLess(
                labels.index("group-finalized"),
                labels.index("reap-started"),
            )
        elif phase == "reap-started-before-wait":
            self.assertNotIn("wait", labels)
        elif phase == "wait-interruption":
            self.assertEqual(1, labels.count("wait"))
        else:
            self.assertLess(
                labels.index("wait"),
                labels.index("pidfd-close-started"),
            )
            self.assertNotIn("close", labels)
        process.poll.assert_not_called()
        process.communicate.assert_not_called()

    def _assert_runner_recovery_owned_transitions(
        self,
        item: runner._VerifiedInvocation,
    ) -> None:
        lifecycle_type = getattr(runner, "_ProcessLifecycle", None)
        if lifecycle_type is None:
            self.fail("the runner lacks recovery-owned lifecycle state")
        required_methods = {
            "mark_recovery_kill_completed": "recovery-kill-completed",
            "mark_recovery_readiness_completed": ("recovery-readiness-completed"),
            "mark_reap_completed": "reap-completed",
        }
        missing = [
            name for name in required_methods if not hasattr(lifecycle_type, name)
        ]
        if missing:
            self.fail(
                "the runner lacks recovery-owned transitions: "
                + ", ".join(sorted(missing))
            )

        for phase in (
            "no-pidfd-kill-completed",
            "pidfd-kill-completed",
            "recovery-readiness-completed",
            "reap-completed-before-close",
        ):
            with self.subTest(recovery_owned_transition=phase):
                self._exercise_runner_recovery_owned_transition(
                    item,
                    lifecycle_type,
                    required_methods,
                    phase,
                )

    def _exercise_runner_recovery_owned_transition(
        self,
        item: runner._VerifiedInvocation,
        lifecycle_type: type[object],
        transition_methods: dict[str, str],
        phase: str,
    ) -> None:
        process = mock.Mock(pid=43210)
        process.poll.side_effect = AssertionError("forbidden poll")
        process.communicate.side_effect = AssertionError("forbidden communicate")
        trace: list[tuple[str, object]] = []
        interruption = KeyboardInterrupt(f"private {phase} interruption")
        transition_for_phase = {
            "no-pidfd-kill-completed": "recovery-kill-completed",
            "pidfd-kill-completed": "recovery-kill-completed",
            "recovery-readiness-completed": ("recovery-readiness-completed"),
            "reap-completed-before-close": "reap-completed",
        }[phase]
        originals = {name: getattr(lifecycle_type, name) for name in transition_methods}

        def transition_wrapper(
            method_name: str,
            event_name: str,
        ):
            original = originals[method_name]

            def wrapped(
                state: object,
                *args: object,
                **kwargs: object,
            ) -> object:
                result = original(state, *args, **kwargs)
                if event_name == "recovery-kill-completed":
                    self.assertTrue(state.recovery_kill_completed)
                elif event_name == "recovery-readiness-completed":
                    self.assertTrue(state.recovery_readiness_completed)
                    self.assertTrue(state.recovery_leader_ready)
                else:
                    self.assertTrue(state.reap_completed)
                trace.append((event_name, True))
                if transition_for_phase == event_name:
                    raise interruption
                return result

            return wrapped

        ready_effects: list[bool | BaseException]
        if phase in {
            "pidfd-kill-completed",
            "recovery-readiness-completed",
        }:
            ready_effects = [
                contract.GateContractError(
                    "ci-gate-runner-pidfd-readiness",
                    "pidfd",
                    "the adapter leader readiness could not be observed",
                ),
                True,
            ]
        else:
            ready_effects = [True]

        def ready(descriptor: int, _timeout: float) -> bool:
            trace.append(("ready", descriptor))
            effect = ready_effects.pop(0)
            if isinstance(effect, BaseException):
                raise effect
            return effect

        def signal_group(pgid: int, signum: int) -> None:
            self.assertEqual(43210, pgid)
            trace.append(("signal", signum))

        def wait(*, timeout: float) -> int:
            trace.append(("wait", timeout))
            return 0

        def close(descriptor: int) -> None:
            trace.append(("close", descriptor))

        process.wait.side_effect = wait
        pidfd_effect: object = (
            OSError("private pidfd acquisition payload")
            if phase == "no-pidfd-kill-completed"
            else 91
        )
        with contextlib.ExitStack() as stack:
            stack.enter_context(
                mock.patch.object(
                    runner.subprocess,
                    "Popen",
                    return_value=process,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner.os,
                    "pidfd_open",
                    side_effect=(
                        pidfd_effect
                        if isinstance(pidfd_effect, BaseException)
                        else None
                    ),
                    return_value=(
                        None
                        if isinstance(pidfd_effect, BaseException)
                        else pidfd_effect
                    ),
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner,
                    "_pidfd_ready",
                    side_effect=ready,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner,
                    "_same_pgid_members",
                    return_value=(),
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner.os,
                    "killpg",
                    side_effect=signal_group,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    runner.os,
                    "close",
                    side_effect=close,
                )
            )
            for method_name, event_name in transition_methods.items():
                stack.enter_context(
                    mock.patch.object(
                        lifecycle_type,
                        method_name,
                        new=transition_wrapper(method_name, event_name),
                    )
                )
            try:
                runner._run_verified_child(
                    41,
                    item,
                    {"PATH": "/usr/bin"},
                )
            except BaseException as caught:
                self.assertIsInstance(caught, contract.GateContractError)
                self.assertEqual(
                    "ci-gate-runner-cleanup",
                    getattr(caught, "code", None),
                )
                self.assertNotIn("private", str(caught))
            else:
                self.fail("recovery transition did not fail closed")

        labels = [entry[0] for entry in trace]
        self.assertEqual(1, labels.count("wait"))
        self.assertLessEqual(labels.count("close"), 1)
        if phase == "no-pidfd-kill-completed":
            self.assertLess(
                labels.index("signal"),
                labels.index("recovery-kill-completed"),
            )
            self.assertLess(
                labels.index("recovery-kill-completed"),
                labels.index("wait"),
            )
            self.assertNotIn("close", labels)
        elif phase == "pidfd-kill-completed":
            kill_index = labels.index("recovery-kill-completed")
            self.assertLess(labels.index("signal"), kill_index)
            self.assertLess(kill_index, labels.index("ready", 1))
            self.assertLess(labels.index("ready", 1), labels.index("wait"))
            self.assertEqual("close", labels[-1])
        elif phase == "recovery-readiness-completed":
            ready_index = labels.index("recovery-readiness-completed")
            self.assertLess(labels.index("ready", 1), ready_index)
            self.assertLess(ready_index, labels.index("wait"))
            self.assertEqual("close", labels[-1])
        else:
            reap_index = labels.index("reap-completed")
            self.assertLess(labels.index("wait"), reap_index)
            self.assertLess(reap_index, labels.index("close"))
            self.assertEqual("close", labels[-1])
        process.poll.assert_not_called()
        process.communicate.assert_not_called()

    def _assert_runner_recovery_and_proc_contracts(
        self,
        item: runner._VerifiedInvocation,
    ) -> None:
        for kill_error, wait_error, expected_code in (
            (
                ProcessLookupError(),
                None,
                "ci-gate-runner-pidfd-acquisition",
            ),
            (
                PermissionError("private signal payload"),
                None,
                "ci-gate-runner-cleanup",
            ),
            (
                PermissionError("private signal payload"),
                subprocess.TimeoutExpired(("adapter",), 0.25),
                "ci-gate-runner-cleanup",
            ),
        ):
            with self.subTest(
                acquisition_kill=type(kill_error).__name__,
                acquisition_wait=type(wait_error).__name__,
            ):
                process = mock.Mock(pid=43210)
                process.wait.return_value = 0
                if wait_error is not None:
                    process.wait.side_effect = wait_error
                with (
                    mock.patch.object(
                        runner.subprocess,
                        "Popen",
                        return_value=process,
                    ),
                    mock.patch.object(
                        runner.os,
                        "pidfd_open",
                        side_effect=OSError("private pidfd payload"),
                    ),
                    mock.patch.object(
                        runner.os,
                        "killpg",
                        side_effect=kill_error,
                    ) as killpg,
                    mock.patch.object(
                        runner,
                        "_finalize_process_group",
                        return_value=None,
                    ),
                    mock.patch.object(runner.os, "close") as close,
                    self.assertRaises(contract.GateContractError) as caught,
                ):
                    runner._run_verified_child(
                        41,
                        item,
                        {"PATH": "/usr/bin"},
                    )
                self.assertEqual(expected_code, caught.exception.code)
                self.assertNotIn("private", str(caught.exception))
                killpg.assert_called_once_with(43210, signal.SIGKILL)
                process.wait.assert_called_once_with(
                    timeout=runner._TERMINATION_GRACE_SECONDS
                )
                close.assert_not_called()

        for pidfd_error, expected_code in (
            (
                RuntimeError("private pidfd runtime payload"),
                "ci-gate-runner-cleanup",
            ),
            (
                KeyboardInterrupt("private pidfd interrupt"),
                None,
            ),
            (
                SystemExit("private pidfd exit"),
                None,
            ),
            (
                GeneratorExit("private pidfd generator"),
                None,
            ),
        ):
            with self.subTest(pidfd_error=type(pidfd_error).__name__):
                process = mock.Mock(pid=43210)
                trace: list[tuple[str, object]] = []

                def acquisition_wait(*, timeout: float) -> int:
                    trace.append(("wait", timeout))
                    return 0

                process.wait.side_effect = acquisition_wait

                def acquisition_signal(_pgid: int, signum: int) -> None:
                    self.assertFalse(any(event[0] == "wait" for event in trace))
                    trace.append(("signal", signum))

                with (
                    mock.patch.object(
                        runner.subprocess,
                        "Popen",
                        return_value=process,
                    ),
                    mock.patch.object(
                        runner.os,
                        "pidfd_open",
                        side_effect=pidfd_error,
                    ),
                    mock.patch.object(
                        runner.os,
                        "killpg",
                        side_effect=acquisition_signal,
                    ) as killpg,
                    mock.patch.object(runner.os, "close") as close,
                ):
                    if expected_code is not None:
                        with self.assertRaises(contract.GateContractError) as caught:
                            runner._run_verified_child(
                                41,
                                item,
                                {"PATH": "/usr/bin"},
                            )
                        self.assertEqual(expected_code, caught.exception.code)
                        self.assertNotIn("private", str(caught.exception))
                    else:
                        try:
                            runner._run_verified_child(
                                41,
                                item,
                                {"PATH": "/usr/bin"},
                            )
                        except BaseException as caught:
                            self.assertIs(pidfd_error, caught)
                        else:
                            self.fail(
                                "pidfd control-flow interruption was not re-raised"
                            )
                killpg.assert_called_once_with(43210, signal.SIGKILL)
                process.wait.assert_called_once_with(
                    timeout=runner._TERMINATION_GRACE_SECONDS
                )
                close.assert_not_called()

        process = mock.Mock(pid=43210)
        process.wait.side_effect = KeyboardInterrupt(
            "private acquisition wait interrupt"
        )
        with (
            mock.patch.object(
                runner.subprocess,
                "Popen",
                return_value=process,
            ),
            mock.patch.object(
                runner.os,
                "pidfd_open",
                side_effect=OSError("private pidfd payload"),
            ),
            mock.patch.object(runner.os, "killpg") as killpg,
            mock.patch.object(runner.os, "close") as close,
        ):
            observed_acquisition_error: BaseException | None = None
            try:
                runner._run_verified_child(
                    41,
                    item,
                    {"PATH": "/usr/bin"},
                )
            except BaseException as error:
                observed_acquisition_error = error
            else:
                self.fail("interrupted acquisition wait did not fail closed")
        self.assertIsInstance(
            observed_acquisition_error,
            contract.GateContractError,
        )
        self.assertEqual(
            "ci-gate-runner-cleanup",
            getattr(observed_acquisition_error, "code", None),
        )
        self.assertNotIn("private", str(observed_acquisition_error))
        killpg.assert_called_once_with(43210, signal.SIGKILL)
        process.wait.assert_called_once_with(timeout=runner._TERMINATION_GRACE_SECONDS)
        close.assert_not_called()

        def exercise_later_case(
            *,
            name: str,
            readiness: list[bool | BaseException],
            term_error: BaseException | None = None,
            kill_error: BaseException | None = None,
            member_effects: list[tuple[int, ...] | BaseException] | None = None,
            wait_error: BaseException | None = None,
            close_error: BaseException | None = None,
            expected_result: int | None = None,
            expected_code: str | None = None,
            expected_interruption: BaseException | None = None,
            expect_wait: bool = True,
        ) -> None:
            process = mock.Mock(pid=43210)
            process.poll.side_effect = AssertionError("forbidden poll")
            process.communicate.side_effect = AssertionError("forbidden communicate")
            member_queue = list(member_effects or [()])
            trace: list[tuple[str, object]] = []

            def wait(*, timeout: float) -> int:
                self.assertFalse(
                    any(entry[0] == "wait" for entry in trace),
                    "the bounded wait may begin only once",
                )
                trace.append(("wait", timeout))
                if wait_error is not None:
                    raise wait_error
                return 0

            process.wait.side_effect = wait

            def ready(_descriptor: int, _timeout: float) -> bool:
                self.assertFalse(
                    any(entry[0] == "wait" for entry in trace),
                    "pidfd readiness is forbidden after reap begins",
                )
                trace.append(("ready", _descriptor))
                effect = readiness.pop(0)
                if isinstance(effect, BaseException):
                    raise effect
                return effect

            def signal_group(_pgid: int, signum: int) -> None:
                self.assertFalse(
                    any(entry[0] == "wait" for entry in trace),
                    "numeric process-group signaling is forbidden after reap begins",
                )
                trace.append(("signal", signum))
                if signum == signal.SIGTERM and term_error is not None:
                    raise term_error
                if signum == signal.SIGKILL and kill_error is not None:
                    raise kill_error

            def members(
                _pgid: int,
                _leader_pid: int,
                **_kwargs: object,
            ) -> tuple[int, ...]:
                self.assertFalse(
                    any(entry[0] == "wait" for entry in trace),
                    "proc scanning is forbidden after reap begins",
                )
                effect = member_queue.pop(0)
                if isinstance(effect, BaseException):
                    raise effect
                return effect

            def close(_descriptor: int) -> None:
                trace.append(("close", 91))
                if close_error is not None:
                    raise close_error

            with (
                self.subTest(later_case=name),
                mock.patch.object(
                    runner.subprocess,
                    "Popen",
                    return_value=process,
                ),
                mock.patch.object(runner.os, "pidfd_open", return_value=91),
                mock.patch.object(
                    runner,
                    "_pidfd_ready",
                    side_effect=ready,
                    create=True,
                ),
                mock.patch.object(
                    runner,
                    "_same_pgid_members",
                    side_effect=members,
                    create=True,
                ),
                mock.patch.object(
                    runner.os,
                    "killpg",
                    side_effect=signal_group,
                ),
                mock.patch.object(
                    runner,
                    "_wait_for_process_group_absence",
                    return_value=True,
                    create=True,
                ),
                mock.patch.object(runner.os, "close", side_effect=close),
            ):
                if expected_interruption is not None:
                    try:
                        runner._run_verified_child(
                            41,
                            item,
                            {"PATH": "/usr/bin"},
                        )
                    except BaseException as caught:
                        self.assertIs(expected_interruption, caught)
                    else:
                        self.fail("control-flow interruption was not re-raised")
                elif expected_code is None:
                    self.assertEqual(
                        expected_result,
                        runner._run_verified_child(
                            41,
                            item,
                            {"PATH": "/usr/bin"},
                        ),
                    )
                else:
                    observed_failure: BaseException | None = None
                    try:
                        runner._run_verified_child(
                            41,
                            item,
                            {"PATH": "/usr/bin"},
                        )
                    except BaseException as error:
                        observed_failure = error
                    else:
                        self.fail("runner failure did not fail closed")
                    self.assertIsInstance(
                        observed_failure,
                        contract.GateContractError,
                    )
                    self.assertEqual(
                        expected_code,
                        getattr(observed_failure, "code", None),
                    )
                    self.assertNotIn("private", str(observed_failure))
            if expect_wait:
                process.wait.assert_called_once_with(
                    timeout=runner._TERMINATION_GRACE_SECONDS
                )
            else:
                process.wait.assert_not_called()
            process.poll.assert_not_called()
            process.communicate.assert_not_called()
            self.assertEqual(("close", 91), trace[-1])

        exercise_later_case(
            name="term-esrch",
            readiness=[True],
            term_error=ProcessLookupError(),
            expected_result=0,
        )
        exercise_later_case(
            name="kill-esrch",
            readiness=[False, False, True],
            kill_error=ProcessLookupError(),
            expected_result=124,
        )
        exercise_later_case(
            name="later-readiness-skips-wait",
            readiness=[
                True,
                contract.GateContractError(
                    "ci-gate-runner-pidfd-readiness",
                    "pidfd",
                    "the adapter leader readiness could not be observed",
                ),
            ],
            term_error=PermissionError("private TERM payload"),
            expected_code="ci-gate-runner-cleanup",
            expect_wait=False,
        )
        exercise_later_case(
            name="kill-failure-still-readies-reaps-and-closes",
            readiness=[False, False, True],
            kill_error=PermissionError("private KILL payload"),
            expected_code="ci-gate-runner-cleanup",
        )
        exercise_later_case(
            name="ready-wait-timeout-still-closes",
            readiness=[True],
            wait_error=subprocess.TimeoutExpired(("adapter",), 0.25),
            expected_code="ci-gate-runner-cleanup",
        )
        exercise_later_case(
            name="pidfd-close-overrides-product",
            readiness=[True],
            close_error=OSError("private close payload"),
            expected_code="ci-gate-runner-cleanup",
        )
        exercise_later_case(
            name="scan-error-recovers-before-reap",
            readiness=[True, True],
            member_effects=[
                contract.GateContractError(
                    "ci-gate-runner-proc-scan",
                    "proc",
                    "the process-group membership scan failed",
                )
            ],
            expected_code="ci-gate-runner-proc-scan",
        )
        exercise_later_case(
            name="ordinary-readiness-error-normalizes-after-cleanup",
            readiness=[
                RuntimeError("private readiness runtime payload"),
                True,
            ],
            expected_code="ci-gate-runner-cleanup",
        )
        term_interrupt = KeyboardInterrupt("private TERM interrupt")
        exercise_later_case(
            name="term-control-flow-recovers-and-reraises",
            readiness=[True, True],
            term_error=term_interrupt,
            expected_interruption=term_interrupt,
        )
        scan_interrupt = GeneratorExit("private scan interrupt")
        exercise_later_case(
            name="scan-control-flow-recovers-and-reraises",
            readiness=[True, True],
            member_effects=[scan_interrupt],
            expected_interruption=scan_interrupt,
        )
        exercise_later_case(
            name="recovery-readiness-interruption-is-cleanup",
            readiness=[
                True,
                SystemExit("private recovery readiness exit"),
            ],
            term_error=PermissionError("private TERM payload"),
            expected_code="ci-gate-runner-cleanup",
            expect_wait=False,
        )
        exercise_later_case(
            name="recovery-wait-interruption-still-closes",
            readiness=[True, True],
            term_error=PermissionError("private TERM payload"),
            wait_error=KeyboardInterrupt("private recovery wait interrupt"),
            expected_code="ci-gate-runner-cleanup",
        )
        exercise_later_case(
            name="reap-interruption-does-not-reenter-numeric-cleanup",
            readiness=[True],
            wait_error=GeneratorExit("private reap interrupt"),
            expected_code="ci-gate-runner-cleanup",
        )
        exercise_later_case(
            name="post-reap-close-interruption-is-cleanup",
            readiness=[True],
            close_error=SystemExit("private pidfd close exit"),
            expected_code="ci-gate-runner-cleanup",
        )

        scanner = getattr(runner, "_same_pgid_members", None)
        self.assertTrue(
            callable(scanner),
            "strict bounded proc scanner must be implemented",
        )
        with tempfile.TemporaryDirectory(dir=self.root) as proc_temporary:
            proc_root = pathlib.Path(proc_temporary)

            def write_stat(pid: int, pgrp: int, payload: bytes | None = None) -> None:
                directory = proc_root / str(pid)
                directory.mkdir()
                (directory / "stat").write_bytes(
                    payload
                    if payload is not None
                    else (f"{pid} (worker ({pid})) S 1 {pgrp} 1 0 0 0\n").encode(
                        "ascii"
                    )
                )

            write_stat(43210, 43210)
            write_stat(123, 43210)
            write_stat(124, 99999)
            (proc_root / "125").mkdir()
            (proc_root / "net").write_text("metadata", encoding="ascii")
            self.assertEqual(
                (123,),
                scanner(43210, 43210, proc_root=proc_root),
            )

        for malformed_name, payload in (
            ("malformed", b"private malformed payload"),
            ("oversized", b"x" * (4096 + 1)),
        ):
            with (
                self.subTest(proc_case=malformed_name),
                tempfile.TemporaryDirectory(dir=self.root) as proc_temporary,
            ):
                proc_root = pathlib.Path(proc_temporary)
                numeric = proc_root / "126"
                numeric.mkdir()
                (numeric / "stat").write_bytes(payload)
                with self.assertRaises(contract.GateContractError) as caught:
                    scanner(43210, 43210, proc_root=proc_root)
                self.assertEqual(
                    "ci-gate-runner-proc-scan",
                    caught.exception.code,
                )
                self.assertNotIn("private", str(caught.exception))

        with tempfile.TemporaryDirectory(dir=self.root) as proc_temporary:
            proc_root = pathlib.Path(proc_temporary)
            target = proc_root / "target"
            target.mkdir()
            (target / "stat").write_bytes(b"127 (worker) S 1 43210 1 0\n")
            (proc_root / "127").symlink_to(target, target_is_directory=True)
            with self.assertRaises(contract.GateContractError) as caught:
                scanner(43210, 43210, proc_root=proc_root)
            self.assertEqual(
                "ci-gate-runner-proc-scan",
                caught.exception.code,
            )

        with tempfile.TemporaryDirectory(dir=self.root) as proc_temporary:
            proc_root = pathlib.Path(proc_temporary)
            real_open = os.open
            numeric = proc_root / "128"
            numeric.mkdir()
            (numeric / "stat").write_bytes(b"128 (worker) S 1 43210 1 0\n")

            def deny_stat(
                path: str | pathlib.Path,
                flags: int,
                mode: int = 0o777,
                *,
                dir_fd: int | None = None,
            ) -> int:
                if path == "stat":
                    raise PermissionError("private permission payload")
                return real_open(path, flags, mode, dir_fd=dir_fd)

            with (
                mock.patch.object(runner.os, "open", side_effect=deny_stat),
                self.assertRaises(contract.GateContractError) as caught,
            ):
                scanner(43210, 43210, proc_root=proc_root)
            self.assertEqual(
                "ci-gate-runner-proc-scan",
                caught.exception.code,
            )
            self.assertNotIn("private", str(caught.exception))

        with tempfile.TemporaryDirectory(dir=self.root) as proc_temporary:
            proc_root = pathlib.Path(proc_temporary)
            numeric = proc_root / "129"
            numeric.mkdir()
            (numeric / "stat").write_bytes(b"129 (worker) S 1 43210 1 0\n")
            real_read = os.read

            def fail_stat_read(descriptor: int, size: int) -> bytes:
                target = os.readlink(f"/proc/self/fd/{descriptor}")
                if target.endswith("/129/stat"):
                    raise OSError("private read payload")
                return real_read(descriptor, size)

            with (
                mock.patch.object(runner.os, "read", side_effect=fail_stat_read),
                self.assertRaises(contract.GateContractError) as caught,
            ):
                scanner(43210, 43210, proc_root=proc_root)
            self.assertEqual(
                "ci-gate-runner-proc-scan",
                caught.exception.code,
            )
            self.assertNotIn("private", str(caught.exception))

        for close_interruption in (
            KeyboardInterrupt("private stat close interrupt"),
            SystemExit("private stat close exit"),
            GeneratorExit("private stat close generator"),
        ):
            with self.subTest(proc_descriptor_close=type(close_interruption).__name__):
                close_attempts: list[int] = []

                def open_proc_entry(
                    path: str | pathlib.Path,
                    _flags: int,
                    _mode: int = 0o777,
                    *,
                    dir_fd: int | None = None,
                ) -> int:
                    self.assertIn(path, {"130", "stat"})
                    self.assertIn(dir_fd, {77, 201})
                    return 201 if path == "130" else 202

                def close_proc_entry(descriptor: int) -> None:
                    close_attempts.append(descriptor)
                    if descriptor == 202:
                        raise close_interruption

                with (
                    mock.patch.object(
                        runner.os,
                        "open",
                        side_effect=open_proc_entry,
                    ),
                    mock.patch.object(
                        runner,
                        "_read_proc_stat",
                        return_value=b"130 (worker) S 1 43210 1 0\n",
                    ),
                    mock.patch.object(
                        runner.os,
                        "close",
                        side_effect=close_proc_entry,
                    ),
                ):
                    observed_close_error: BaseException | None = None
                    try:
                        runner._read_proc_entry_pgid(77, "130", 130)
                    except BaseException as error:
                        observed_close_error = error
                    else:
                        self.fail("proc descriptor cleanup did not fail closed")
                self.assertIsInstance(
                    observed_close_error,
                    contract.GateContractError,
                )
                self.assertEqual(
                    "ci-gate-runner-cleanup",
                    getattr(observed_close_error, "code", None),
                )
                self.assertNotIn("private", str(observed_close_error))
                self.assertEqual([202, 201], close_attempts)

        with tempfile.TemporaryDirectory(dir=self.root) as proc_temporary:
            proc_root = pathlib.Path(proc_temporary)
            real_open = os.open
            real_close = os.close
            proc_descriptors: list[int] = []
            close_attempts: list[int] = []
            scan_interrupt = KeyboardInterrupt("private scandir interrupt")

            def open_proc_root(*args: object, **kwargs: object) -> int:
                descriptor = real_open(*args, **kwargs)  # type: ignore[arg-type]
                proc_descriptors.append(descriptor)
                return descriptor

            def close_proc_root(descriptor: int) -> None:
                close_attempts.append(descriptor)
                real_close(descriptor)

            try:
                with (
                    mock.patch.object(
                        runner.os,
                        "open",
                        side_effect=open_proc_root,
                    ),
                    mock.patch.object(
                        runner.os,
                        "scandir",
                        side_effect=scan_interrupt,
                    ),
                    mock.patch.object(
                        runner.os,
                        "close",
                        side_effect=close_proc_root,
                    ),
                ):
                    try:
                        scanner(43210, 43210, proc_root=proc_root)
                    except BaseException as caught:
                        self.assertIs(scan_interrupt, caught)
                    else:
                        self.fail("scandir interruption was not re-raised")
            finally:
                for descriptor in proc_descriptors:
                    try:
                        real_close(descriptor)
                    except OSError:
                        pass
            self.assertEqual(proc_descriptors, close_attempts)

        with tempfile.TemporaryDirectory(dir=self.root) as proc_temporary:
            proc_root = pathlib.Path(proc_temporary)
            real_close = os.close
            close_attempts: list[int] = []

            def interrupt_proc_root_close(descriptor: int) -> None:
                close_attempts.append(descriptor)
                real_close(descriptor)
                raise GeneratorExit("private proc root close interrupt")

            with (
                mock.patch.object(
                    runner.os,
                    "close",
                    side_effect=interrupt_proc_root_close,
                ),
            ):
                observed_close_error: BaseException | None = None
                try:
                    scanner(43210, 43210, proc_root=proc_root)
                except BaseException as error:
                    observed_close_error = error
                else:
                    self.fail("proc-root cleanup did not fail closed")
            self.assertIsInstance(
                observed_close_error,
                contract.GateContractError,
            )
            self.assertEqual(
                "ci-gate-runner-cleanup",
                getattr(observed_close_error, "code", None),
            )
            self.assertNotIn("private", str(observed_close_error))
            self.assertEqual(1, len(close_attempts))

        with tempfile.TemporaryDirectory(dir=self.root) as proc_temporary:
            proc_root = pathlib.Path(proc_temporary)

            class FakeEntry:
                def __init__(self, name: str) -> None:
                    self.name = name

            class FakeScandir:
                def __enter__(self):
                    return (
                        FakeEntry(str(pid))
                        for pid in range(
                            getattr(runner, "_MAX_PROC_PID_ENTRIES", 65536) + 1
                        )
                    )

                def __exit__(self, *_args: object) -> None:
                    return None

            with (
                mock.patch.object(
                    runner.os,
                    "scandir",
                    return_value=FakeScandir(),
                ),
                self.assertRaises(contract.GateContractError) as caught,
            ):
                scanner(43210, 43210, proc_root=proc_root)
            self.assertEqual(
                "ci-gate-runner-proc-scan",
                caught.exception.code,
            )

        with tempfile.TemporaryDirectory(dir=self.root) as proc_temporary:
            target = pathlib.Path(proc_temporary)
            proc_link = self.root / "proc-link"
            proc_link.symlink_to(target, target_is_directory=True)
            try:
                with self.assertRaises(contract.GateContractError) as caught:
                    scanner(43210, 43210, proc_root=proc_link)
                self.assertEqual(
                    "ci-gate-runner-proc-scan",
                    caught.exception.code,
                )
            finally:
                proc_link.unlink()

    def _assert_runner_rejects_immutable_and_dangerous_allowed_env_keys(
        self,
    ) -> None:
        dangerous = (
            "HOME",
            "PATH",
            "LANG",
            "LC_ALL",
            "TMPDIR",
            "PYTHONPATH",
            "PYTHONSTARTUP",
            "HYHOME_CI_GATE_ROOT",
            "BASH_ENV",
            "ENV",
            "NODE_OPTIONS",
            "CDPATH",
            "IFS",
            "SHELLOPTS",
            "GLOBIGNORE",
            "GIT_DIR",
            "GITHUB_TOKEN",
        )
        for key in dangerous:
            with self.subTest(key=key):
                with self.assertRaises(contract.GateContractError) as caught:
                    runner._child_environment(
                        self.root,
                        self.root / "home",
                        _invocation(
                            "leaf.env",
                            "scripts/validation/env.py",
                            allowed_env_keys=(key,),
                        ),
                        "python",
                        {"PATH": "/usr/bin", key: "hostile"},
                    )
                self.assertEqual("ci-gate-environment", caught.exception.code)

    def _assert_home_cleanup_failure_is_value_free_and_not_silent(self) -> None:
        home = self.root / "cleanup-home"

        def create_home(*_args: object, **_kwargs: object) -> str:
            home.mkdir()
            return str(home)

        transient_attempts = 0

        def transient_rmtree(path: pathlib.Path) -> None:
            nonlocal transient_attempts
            transient_attempts += 1
            if transient_attempts < 2:
                raise PermissionError("private transient cleanup path")
            REAL_SHUTIL_RMTREE(path)

        try:
            with (
                mock.patch.object(
                    runner.tempfile,
                    "mkdtemp",
                    side_effect=create_home,
                ),
                mock.patch.object(
                    runner.shutil,
                    "rmtree",
                    side_effect=transient_rmtree,
                ),
                mock.patch.object(runner.time, "sleep") as sleep,
            ):
                self.assertEqual(
                    0,
                    runner.execute_execution_plan(
                        self.root,
                        (),
                        {"PATH": "/usr/bin"},
                        executor=lambda _invocation: 0,
                    ),
                )
            self.assertEqual(2, transient_attempts)
            sleep.assert_called_once_with(0.05)

            with (
                mock.patch.object(
                    runner.tempfile,
                    "mkdtemp",
                    side_effect=create_home,
                ),
                mock.patch.object(
                    runner.shutil,
                    "rmtree",
                    side_effect=PermissionError("private cleanup path"),
                ) as rmtree,
                mock.patch.object(runner.time, "sleep") as sleep,
                self.assertRaises(contract.GateContractError) as caught,
            ):
                runner.execute_execution_plan(
                    self.root,
                    (),
                    {"PATH": "/usr/bin"},
                    executor=lambda _invocation: 0,
                )
            self.assertEqual(
                "ci-gate-home-cleanup",
                caught.exception.code,
            )
            self.assertNotIn("private cleanup path", str(caught.exception))
            self.assertEqual(3, rmtree.call_count)
            self.assertEqual(
                [mock.call(0.05), mock.call(0.05)],
                sleep.call_args_list,
            )
        finally:
            if home.exists():
                shutil.rmtree(home)


if __name__ == "__main__":
    unittest.main()
