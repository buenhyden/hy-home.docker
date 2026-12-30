from __future__ import annotations

import contextlib
import copy
import dataclasses
import importlib.util
import itertools
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from scripts.lib.document_governance.common_document import ADAPTER_PATH, CORE_PATH
from scripts.lib.gate import ci_gate_adapters
from scripts.lib.gate import ci_gate_contract as gate_contract

ROOT = pathlib.Path(__file__).resolve().parents[3]
MODULE_PATH = ROOT / "scripts/lib/gate/github_workflow_contract.py"

SHARD_JOBS = ("candidate-core", "candidate-documents")
AGGREGATE_NEEDS = (*SHARD_JOBS, "candidate-routing")
REQUIRED_CI_JOBS = frozenset(
    {
        *AGGREGATE_NEEDS,
        "candidate-quality",
        "main-security",
    }
)


def load_contract_module():
    spec = importlib.util.spec_from_file_location(
        "github_workflow_contract_under_test",
        MODULE_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"unable to load workflow contract: {MODULE_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class GithubWorkflowContractTests(unittest.TestCase):
    def test_datastore_boundary_checks_are_required_and_routed(self) -> None:
        document = gate_contract.load_contract_document(ROOT)
        gate = next(
            node
            for node in document["gate_nodes"]
            if node["gate_id"] == "leaf.compose-baseline-regressions"
        )
        arguments = gate["argv"]
        module = "tests.validation.test_datastore_rehearsal_boundary"
        boundary = arguments.index("--optional-runtime-skips")
        self.assertEqual(1, arguments[:boundary].count(module))
        self.assertNotIn(module, arguments[boundary + 1 :])
        public = gate_contract.parse_public_gate_contract(document)
        selected = gate_contract.select_public_suites(
            public,
            "changed",
            ("tests/validation/test_datastore_rehearsal_boundary.py",),
        )
        self.assertIn("operations", selected)
        self.assertIn("repository-integrity", selected)

    def test_optional_runtime_skips_keep_all_required_module_selectors(self) -> None:
        document = gate_contract.load_contract_document(ROOT)
        split_ids = (
            "leaf.compose-baseline-regressions",
            "leaf.ai-web-gate-regressions",
            "leaf.openbao-contract-regressions",
            "leaf.n8n-workflow-regressions",
        )
        nodes = {node["gate_id"]: node for node in document["gate_nodes"]}
        gate = nodes["leaf.compose-baseline-regressions"]
        required_modules: list[str] = []
        optional: list[str] = []
        for split_id in split_ids:
            split_gate = nodes[split_id]
            split_args = split_gate["argv"]
            split_boundary = split_args.index("--optional-runtime-skips")
            split_required = split_args[1:split_boundary]
            split_optional = split_args[split_boundary + 1 : -1]
            self.assertTrue(
                all(
                    scope.rsplit(".", 1)[0] in split_required
                    for scope in split_optional
                ),
                split_id,
            )
            self.assertEqual([], split_gate["allowed_env_keys"])
            required_modules.extend(split_required)
            optional.extend(split_optional)
        self.assertEqual(len(required_modules), len(set(required_modules)))
        self.assertEqual(
            {
                "tests.validation.test_compose_baseline_gates",
                "tests.validation.test_p09_compose_controls",
                "tests.validation.test_dev_data_boundary",
                "tests.validation.test_dev_pg_provision",
                "tests.validation.test_dev_valkey_acl",
                "tests.validation.test_openwebui_oidc_entrypoint",
                "tests.validation.test_gatus_oidc",
                "tests.validation.test_mng_pg_init_sql",
                "tests.validation.test_config_mount_hashes",
                "tests.validation.test_prometheus_isolated_restore",
                "tests.validation.test_seaweedfs_isolated_restore",
                "tests.validation.test_mng_pg_immediate_restore_rehearsal",
                "tests.validation.test_supabase_smtp_rehearsal",
                "tests.validation.test_openbao_agent_contract",
                "tests.validation.test_openbao_tls_material",
                "tests.validation.test_openbao_tls_issuance",
                "tests.validation.test_openbao_audit_hmac_check",
                "tests.validation.test_openbao_rehearsal",
                "tests.validation.test_perf_db_contract",
                "tests.validation.test_windows_db_readers",
                "tests.validation.test_app_db_account",
                "tests.validation.test_k6_results",
                "tests.validation.test_quality_mock_lab",
                "tests.validation.test_quality_observability",
                "tests.validation.test_quality_object_store",
                "tests.validation.test_quality_raw_points",
                "tests.validation.test_storybook_image",
                "tests.validation.test_crawl4ai_egress",
                "tests.validation.test_crawl4ai_adapter",
                "tests.validation.test_crawl4ai_gate",
                "tests.validation.test_searxng_gate",
                "tests.validation.test_firecrawl_stack",
                "tests.validation.test_firecrawl_gate",
                "tests.validation.test_firecrawl_metrics_proxy",
                "tests.validation.test_mng_valkey_acl",
                "tests.validation.test_redisinsight_rehearsal",
                "tests.validation.test_datastore_observation_rehearsal",
                "tests.validation.test_datastore_rehearsal_boundary",
                "tests.lib.ops.test_openbao_issuance",
                "tests.lib.ops.test_openbao_issuance_trust",
                "tests.lib.ops.test_openbao_issuance_custody",
                "tests.validation.test_openbao_candidate",
                "tests.validation.test_openbao_protected_maintenance",
                "tests.validation.test_openbao_protected_maintenance_review",
                "tests.validation.test_openbao_protected_token_operations",
                "tests.validation.test_openbao_protected_token_operations_review",
                "tests.validation.test_openbao_protected_raft_snapshot",
                "tests.validation.test_openbao_protected_raft_snapshot_review",
                "tests.validation.test_openbao_protected_semantic_restore",
                "tests.validation.test_openbao_protected_semantic_execution",
                "tests.validation.test_openbao_protected_renderer_roles",
                "tests.validation.test_openbao_protected_restore_inputs",
                "tests.validation.test_openbao_window_overrides",
                "tests.validation.test_openbao_owner_scripts",
                "tests.validation.test_restic_offsite_artifact",
                "tests.validation.test_restic_offsite_cap",
                "tests.validation.test_mng_pg_backup_without_archive",
                "tests.validation.test_wiki_revocation_backup",
                "tests.validation.test_hyhome_build",
                "tests.validation.test_host_metrics",
                "tests.validation.test_alloy_positions",
                "tests.validation.test_openbao_audit_rotation",
                "tests.validation.test_openbao_owned_image_contract",
                "tests.validation.test_prepare_openbao_materials",
                "tests.lib.ops.test_opsflow_manifest",
                "tests.lib.ops.test_opsflow_adapters",
                "tests.lib.ops.test_opsflow_provision_contract",
                "tests.validation.test_opsflow_airflow_contract",
                "tests.validation.test_compose_overlay_register",
                "tests.validation.test_airflow_connection_uri",
                "tests.validation.test_opsflow_database_rehearsal.OpsflowDatabaseRehearsalBoundaryTests",
                "tests.validation.test_opsflow_native_boundaries",
                "tests.validation.test_opsflow_native_criterion22",
                "tests.validation.test_opsflow_native_evidence",
                "tests.validation.test_opsflow_native_health_probe",
                "tests.validation.test_opsflow_native_rehearsal",
                "tests.validation.test_opsflow_airflow_native_evidence",
                "tests.validation.test_opsflow_airflow_native_quiescence",
                "tests.validation.test_opsflow_airflow_native_rehearsal",
                "tests.validation.test_opsflow_airflow_native_data",
                "tests.validation.test_opsflow_airflow_native_scenario",
                "tests.validation.test_p05_notification_recovery",
                "tests.validation.test_p05_opsflow_native",
                "tests.validation.test_p05_opsflow_scenario",
                "tests.validation.test_p02_native_contracts",
                "tests.validation.test_p02_oauth_native",
                "tests.validation.test_p03_runner_boundaries",
                "tests.validation.test_p03_runner_consumers",
                "tests.validation.test_n8n_research_mail",
                "tests.validation.test_n8n_gmail_cursor",
                "tests.validation.test_n8n_general_mail",
                "tests.validation.test_n8n_workflow_backup",
                "tests.validation.test_n8n_infra_status_mail",
                "tests.validation.test_n8n_drive_briefing",
                "tests.validation.test_n8n_vault_export_relay",
                "tests.validation.test_n8n_study_note_relay",
                "tests.validation.test_blog_gateway_routes",
                "tests.validation.test_blog_receiver_signal",
                "tests.validation.test_n8n_search_tools",
                "tests.validation.test_n8n_agent_gateway",
                "tests.validation.test_p03_runner_isolation",
            },
            set(required_modules),
        )
        # D-N8N added the search-tools budget SQL and isolated import; D-AGENT
        # its ledger SQL and isolated import; the infra status mail its submit
        # SQL (46); A08 moved the workflow candidate rehearsal to the pin leaf;
        # n8n workflow backup its scan with the installed gitleaks (46 -> 47);
        # retiring Hermes research delivery flows removed 4 delivery SQL classes (43).
        # The study note relay has a ledger of its own (44), and the backup of mng-pg
        # restores without the WAL archive (45).
        self.assertEqual(45, len(optional))
        self.assertEqual(len(optional), len(set(optional)))
        self.assertTrue(
            all(scope.rsplit(".", 1)[0] in required_modules for scope in optional)
        )
        # A08: the image pin, ledger and tech-stack consumers left the bundle
        # for their own leaf, which a digest-only update runs alone.
        pin = next(
            node
            for node in document["gate_nodes"]
            if node["gate_id"] == "leaf.image-pin-regressions"
        )
        self.assertEqual(
            [
                "run-unittest",
                "tests.validation.test_infra_tier_layout",
                "tests.validation.test_service_wiring_contracts",
                "tests.validation.test_service_runtime_compatibility",
                "tests.validation.test_sec01_version_contract",
                "tests.validation.test_sec01_next_stable_candidates",
                "tests.validation.test_sec01_next_tool_candidates",
                "tests.lib.supply_chain.test_update_gates",
                "tests.validation.test_tech_stack_version_contract",
                "tests.validation.test_workflow_version_bundle",
                "--optional-runtime-skips",
                "tests.validation.test_workflow_version_bundle.WorkflowCandidateRehearsalTests",
                "-v",
            ],
            pin["argv"],
        )
        self.assertIn(
            "tests.validation.test_openbao_rehearsal.OpenBaoRehearsalTests",
            optional,
        )
        self.assertNotIn(
            "tests.validation.test_openbao_rehearsal.OpenBaoCleanupTests",
            optional,
        )
        for selector in (
            "tests.validation.test_opsflow_native_rehearsal.OpsflowN8nNativeRehearsal",
            "tests.validation.test_opsflow_airflow_native_rehearsal.AirflowNativeRehearsal",
            "tests.validation.test_opsflow_airflow_native_rehearsal.AirflowStoragePermissionRehearsal",
            "tests.validation.test_opsflow_native_criterion22.Criterion22NodeRuntimeTests",
            "tests.validation.test_p05_opsflow_native.P05NativeRehearsal",
        ):
            self.assertIn(selector, optional)
        self.assertEqual([], gate["allowed_env_keys"])

    def test_p04_p05_required_selectors_are_unique_and_explicitly_routed(
        self,
    ) -> None:
        document = gate_contract.load_contract_document(ROOT)
        nodes = {node["gate_id"]: node for node in document["gate_nodes"]}
        arguments = nodes["leaf.compose-baseline-regressions"]["argv"]
        boundary = arguments.index("--optional-runtime-skips")
        required = arguments[1:boundary]
        optional = arguments[boundary + 1 : -1]
        selectors = (
            "tests.validation.test_airflow_connection_uri",
            "tests.validation.test_opsflow_airflow_native_data",
            "tests.validation.test_opsflow_airflow_native_scenario",
            "tests.validation.test_p05_notification_recovery",
            "tests.validation.test_p05_opsflow_native",
            "tests.validation.test_p05_opsflow_scenario",
        )
        public = gate_contract.parse_public_gate_contract(document)
        registry = gate_contract.parse_gate_registry(
            document, ".github/workflow-contract.yml"
        )
        for selector in selectors:
            path = selector.replace(".", "/") + ".py"
            with self.subTest(selector=selector):
                self.assertEqual(1, required.count(selector))
                self.assertNotIn(selector, optional)
                suites = gate_contract.select_public_suites(public, "changed", (path,))
                self.assertIn("operations", suites)
                self.assertIn("repository-integrity", suites)
                roots = gate_contract.public_root_gate_ids(
                    public, suites, changed_paths=(path,)
                )
                expanded = gate_contract.expand_public_gate_ids(registry, roots)
                self.assertEqual(1, expanded.count("leaf.compose-baseline-regressions"))
                self.assertEqual(
                    1, expanded.count("leaf.repository-integrity-regressions")
                )

    def test_sso_interruption_rehearsal_is_an_exact_local_optional_scope(self) -> None:
        document = gate_contract.load_contract_document(ROOT)
        gate = next(
            node
            for node in document["gate_nodes"]
            if node["gate_id"] == "leaf.compose-baseline-regressions"
        )
        arguments = gate["argv"]
        boundary = arguments.index("--optional-runtime-skips")
        scope = (
            "tests.validation.test_compose_baseline_gates."
            "SsoInterruptionCleanupNativeTests"
        )
        self.assertNotIn(scope, arguments[:boundary])
        self.assertEqual(1, arguments[boundary + 1 :].count(scope))
        self.assertEqual([], gate["allowed_env_keys"])

    def test_openbao_opt_in_skips_preserve_required_static_checks(self) -> None:
        document = gate_contract.load_contract_document(ROOT)
        nodes = {node["gate_id"]: node for node in document["gate_nodes"]}
        scopes_list: list[str] = []
        for gate_id in (
            "leaf.compose-baseline-regressions",
            "leaf.openbao-contract-regressions",
        ):
            arguments = nodes[gate_id]["argv"]
            boundary = arguments.index("--optional-runtime-skips")
            scopes_list.extend(arguments[boundary + 1 : -1])
        scopes = tuple(scopes_list)
        optional = {
            "tests.validation.test_mng_valkey_acl.MngValkeyAclNativeTests",
            "tests.validation.test_openbao_agent_contract.AgentMetricsNativeTests",
            "tests.validation.test_openbao_tls_material.TLSMaterialNativeDelayTests",
            "tests.validation.test_openbao_protected_renderer_roles.NativeRehearsalTests",
            "tests.validation.test_openbao_protected_restore_inputs.NativeRehearsalTests",
        }
        self.assertTrue(optional.issubset(scopes))
        required = "tests.validation.test_openbao_agent_contract.AgentMetricsTests"
        self.assertNotIn(required, scopes)
        self.assertNotIn(
            "tests.validation.test_openbao_tls_material.TLSMaterialTests", scopes
        )
        receipts = b"".join(
            f"test_case ({scope}.test_case) ... ".encode()
            + (b"skipped 'opt-in'\n" if scope in optional else b"ok\n")
            for scope in scopes
        )
        summary = b"OK (skipped=5)\n"
        ci_gate_adapters._validate_unittest_skips(receipts + summary, scopes)
        with self.assertRaises(ci_gate_adapters.AdapterError):
            ci_gate_adapters._validate_unittest_skips(
                receipts
                + f"test_static ({required}.test_static) ... skipped 'missing'\n".encode()
                + b"OK (skipped=6)\n",
                scopes,
            )

    def test_opsflow_workload_paths_select_required_suites_and_explicit_roots(
        self,
    ) -> None:
        document = gate_contract.load_contract_document(ROOT)
        public = gate_contract.parse_public_gate_contract(document)
        registry = gate_contract.parse_gate_registry(
            document, ".github/workflow-contract.yml"
        )
        workload = "infra/07-workflow/airflow/workloads/"
        test_paths = (
            "tests/lib/ops/test_opsflow_manifest.py",
            "tests/lib/ops/test_opsflow_adapters.py",
            "tests/lib/ops/test_opsflow_provision_contract.py",
            "tests/validation/test_opsflow_airflow_contract.py",
            "tests/validation/_opsflow_airflow_native_guards.py",
            "tests/validation/_opsflow_airflow_native_evidence.py",
            "tests/validation/_opsflow_airflow_native_fixture.py",
            "tests/validation/test_opsflow_airflow_native_evidence.py",
            "tests/validation/test_opsflow_airflow_native_quiescence.py",
            "tests/validation/test_opsflow_airflow_native_rehearsal.py",
            "tests/validation/_opsflow_evidence_redaction.py",
            "tests/validation/_opsflow_native_inputs.py",
            "tests/validation/_opsflow_native_evidence.py",
            "tests/validation/_opsflow_native_ownership.py",
            "tests/validation/_opsflow_native_fixture.py",
            "tests/validation/_opsflow_native_criterion22.py",
            "tests/validation/test_opsflow_native_boundaries.py",
            "tests/validation/test_opsflow_native_criterion22.py",
            "tests/validation/test_opsflow_native_evidence.py",
            "tests/validation/test_opsflow_native_health_probe.py",
            "tests/validation/test_opsflow_native_rehearsal.py",
        )
        paths = (
            workload + "README.md",
            workload + "manifest-pipeline/README.md",
            workload + "manifest-pipeline/dags/source_manifest_ingest.py",
            workload + "manifest-pipeline/sql/001_opsflow.sql",
            workload + "manifest-pipeline/fixtures/manifest.json",
            workload + "manifest-pipeline/workflow_lib/adapters.py",
            *test_paths,
        )
        for path in paths:
            with self.subTest(path=path):
                prefix = workload if path.startswith(workload) else path
                # Explicit ownership prevents fallback-to-all from hiding a lost route.
                self.assertTrue(
                    any(
                        prefix in rule.prefixes
                        and {"operations", "repository-integrity"}.issubset(rule.suites)
                        for rule in public.changed_rules
                    )
                )
                self.assertTrue(
                    any(
                        prefix in rule.prefixes
                        and "leaf.repository-integrity-regressions"
                        in rule.root_gate_ids
                        for rule in public.changed_root_rules
                    )
                )
                suites = gate_contract.select_public_suites(public, "changed", (path,))
                self.assertIn("operations", suites)
                self.assertIn("repository-integrity", suites)
                roots = gate_contract.public_root_gate_ids(
                    public, suites, changed_paths=(path,)
                )
                self.assertIn("leaf.repository-integrity-regressions", roots)
                self.assertIn(
                    "leaf.compose-baseline-regressions",
                    gate_contract.expand_public_gate_ids(registry, roots),
                )

    def test_smtp_storage_regression_is_required_without_optional_expansion(
        self,
    ) -> None:
        document = gate_contract.load_contract_document(ROOT)
        nodes = {node["gate_id"]: node for node in document["gate_nodes"]}
        module = "tests.validation.test_supabase_smtp_fixture_storage"
        repository_arguments = nodes["leaf.repository-integrity-regressions"]["argv"]
        self.assertEqual(1, repository_arguments.count(module))

        optional: list[str] = []
        for split_id in (
            "leaf.compose-baseline-regressions",
            "leaf.ai-web-gate-regressions",
            "leaf.openbao-contract-regressions",
            "leaf.n8n-workflow-regressions",
        ):
            split_args = nodes[split_id]["argv"]
            boundary = split_args.index("--optional-runtime-skips")
            optional.extend(split_args[boundary + 1 : -1])
        self.assertNotIn(module, optional)
        self.assertEqual(45, len(optional))  # counted above
        # C07 (D-05): the wiki consumer tests left the Compose bundle for their
        # own leaf, required there with their native classes optional; C10 added
        # the isolated API-stub and runner classes (eight in all).
        wiki_arguments = nodes["leaf.wiki-contract-regressions"]["argv"]
        wiki_boundary = wiki_arguments.index("--optional-runtime-skips")
        self.assertEqual(
            [
                "tests.validation.test_wiki_consumer_contract",
                "tests.validation.test_wiki_access",
                "tests.validation.test_wiki_dispatch",
                "tests.validation.test_wiki_operations",
                "tests.validation.test_wiki_routes",
                "tests.validation.test_wiki_shared_resources",
                "tests.validation.test_wiki_tokens",
            ],
            wiki_arguments[1:wiki_boundary],
        )
        self.assertEqual(8, len(wiki_arguments[wiki_boundary + 1 : -1]))

    def setUp(self) -> None:
        self.module = load_contract_module()

    def test_quality_workflow_has_one_remote_candidate_route(self) -> None:
        workflow = next(
            workflow
            for workflow in self.module.load_workflows(ROOT)
            if workflow.path == ".github/workflows/ci-quality.yml"
        )
        document = self.load_contract_document(ROOT)

        self.assertEqual(
            {
                "branches": ["main"],
                "types": ["opened", "synchronize", "reopened"],
            },
            workflow.data["on"]["pull_request"],
        )
        self.assertNotIn("workflow_dispatch", workflow.data["on"])
        self.assertEqual(REQUIRED_CI_JOBS, set(workflow.data["jobs"]))
        for job_id in SHARD_JOBS:
            with self.subTest(job_id=job_id):
                candidate = workflow.data["jobs"][job_id]
                self.assertEqual({"contents": "read"}, candidate["permissions"])
                self.assertEqual(
                    self.module._DOCUMENTS_CONDITION
                    if job_id == "candidate-documents"
                    else "github.event_name == 'pull_request'",
                    candidate["if"],
                )
                self.assertEqual(
                    {
                        "CI_GATE_REQUIRE_PREPARED_PLAN": "true",
                        "CI_GATE_PREPARED_PLAN": "${{ needs.candidate-routing.outputs.plan }}",
                        "CI_GATE_PREPARED_PLAN_SHA256": "${{ needs.candidate-routing.outputs.plan-sha256 }}",
                    },
                    candidate["env"],
                )
                steps = candidate["steps"]
                capture = next(
                    step
                    for step in steps
                    if step.get("name") == "Capture trusted pull request context"
                )
                install_index = next(
                    index
                    for index, step in enumerate(steps)
                    if step.get("name") == "Install validation controller dependencies"
                )
                self.assertLess(steps.index(capture), install_index)
                self.assertEqual("trusted-context", capture["id"])
                self.assertEqual(
                    "/usr/bin/bash --noprofile --norc -eo pipefail {0}",
                    capture["shell"],
                )
                for required in (
                    'test "$GITHUB_EVENT_NAME" = pull_request',
                    "export GIT_NO_REPLACE_OBJECTS=1",
                    '"$git_path" cat-file commit "$GITHUB_SHA"',
                    'test "${#parents[@]}" -eq 2',
                    "printf 'git-path=%s\\n' \"$git_path\"",
                    "printf 'python-path=%s\\n' \"$python_path\"",
                ):
                    self.assertIn(required, capture["run"])
                trusted_environment = {
                    "TRUSTED_EVENT_NAME": "${{ steps.trusted-context.outputs.event-name }}",
                    "TRUSTED_MERGE_SHA": "${{ steps.trusted-context.outputs.merge-sha }}",
                    "TRUSTED_BASE_SHA": "${{ steps.trusted-context.outputs.base-sha }}",
                    "TRUSTED_HEAD_SHA": "${{ steps.trusted-context.outputs.head-sha }}",
                    "TRUSTED_GIT_PATH": "${{ steps.trusted-context.outputs.git-path }}",
                    "TRUSTED_PYTHON_PATH": "${{ steps.trusted-context.outputs.python-path }}",
                    "TRUSTED_GIT_VERSION": "${{ steps.trusted-context.outputs.git-version }}",
                    "TRUSTED_GIT_SHA256": "${{ steps.trusted-context.outputs.git-sha256 }}",
                    "TRUSTED_PYTHON_VERSION": "${{ steps.trusted-context.outputs.python-version }}",
                    "TRUSTED_PYTHON_SHA256": "${{ steps.trusted-context.outputs.python-sha256 }}",
                    "TRUSTED_UV_PATH": "${{ steps.uv-context.outputs.uv-path }}",
                    "TRUSTED_UV_VERSION": "${{ steps.uv-context.outputs.uv-version }}",
                    "TRUSTED_UV_SHA256": "${{ steps.uv-context.outputs.uv-sha256 }}",
                    "TRUSTED_IMAGE_OS": "${{ steps.trusted-context.outputs.image-os }}",
                    "TRUSTED_IMAGE_VERSION": "${{ steps.trusted-context.outputs.image-version }}",
                    "TRUSTED_RUNNER_ARCH": "${{ steps.trusted-context.outputs.runner-arch }}",
                    "CI_GATE_EVIDENCE_DIR": "${{ runner.temp }}/ci-gate-evidence",
                }
                prerequisite_step = next(
                    item
                    for item in steps
                    if item.get("name") == "Select candidate prerequisites"
                )
                self.assertEqual(trusted_environment, prerequisite_step["env"])
                run_step = next(
                    item
                    for item in steps
                    if item.get("name") == "Run changed candidate validation"
                )
                expected_run_env = (
                    {
                        **trusted_environment,
                        "TRUSTED_NODE_PATH": "${{ steps.node-context.outputs.node-path }}",
                        "TRUSTED_NODE_VERSION": "${{ steps.node-context.outputs.node-version }}",
                        "TRUSTED_NODE_SHA256": "${{ steps.node-context.outputs.node-sha256 }}",
                    }
                    if job_id != "candidate-documents"
                    else trusted_environment
                )
                self.assertEqual(expected_run_env, run_step["env"])
                shell_checked = (
                    "Capture trusted pull request context",
                    "Capture trusted uv context",
                    "Install validation controller dependencies",
                    "Select candidate prerequisites",
                    *(
                        (
                            "Capture selected Node context",
                            "Verify selected Docker prerequisite",
                        )
                        if job_id != "candidate-documents"
                        else ()
                    ),
                    "Run changed candidate validation",
                )
                for name in shell_checked:
                    step = next(item for item in steps if item.get("name") == name)
                    self.assertEqual(
                        "/usr/bin/bash --noprofile --norc -eo pipefail {0}",
                        step["shell"],
                    )
                if job_id == "candidate-documents":
                    step_names = {item.get("name") for item in steps}
                    self.assertTrue(
                        step_names.isdisjoint(
                            {
                                "Set up Node.js",
                                "Capture selected Node context",
                                "Verify selected Docker prerequisite",
                                "Verify selected Compose CLI prerequisite",
                            }
                        )
                    )
                install = next(
                    item
                    for item in steps
                    if item.get("name") == "Install validation controller dependencies"
                )
                self.assertEqual(
                    {
                        "TRUSTED_PYTHON_PATH": "${{ steps.trusted-context.outputs.python-path }}",
                        "TRUSTED_UV_PATH": "${{ steps.uv-context.outputs.uv-path }}",
                    },
                    install["env"],
                )
                self.assertEqual(
                    1,
                    sum(
                        step.get("run")
                        == '"$TRUSTED_PYTHON_PATH" scripts/validation/run-ci-gate.py --profile changed '
                        f"--job {job_id}"
                        for step in candidate["steps"]
                        if isinstance(step, dict)
                    ),
                )
        quality_contract = document["workflows"][".github/workflows/ci-quality.yml"]
        self.assertEqual(
            workflow.data["on"]["pull_request"],
            quality_contract["triggers"]["pull_request"],
        )
        self.assertNotIn("workflow_dispatch", quality_contract["triggers"])
        self.assertEqual(REQUIRED_CI_JOBS, set(quality_contract["jobs"]))

    def test_candidate_merge_parents_ignore_commit_message(self) -> None:
        jobs = next(
            item
            for item in self.module.load_workflows(ROOT)
            if item.path == ".github/workflows/ci-quality.yml"
        ).data["jobs"]
        with tempfile.TemporaryDirectory() as directory:
            git = "/usr/bin/git"
            environment = {
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_AUTHOR_NAME": "Fixture",
                "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
                "GIT_COMMITTER_NAME": "Fixture",
                "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
                "git_path": git,
                "TRUSTED_GIT_PATH": git,
            }

            def run(*command: str, payload: str | None = None) -> str:
                return subprocess.run(
                    command,
                    cwd=directory,
                    env=environment,
                    input=payload,
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout.strip()

            run(git, "init", "--quiet", "--object-format=sha1")
            tree = run(git, "mktree", payload="")
            base = run(git, "commit-tree", tree, "-m", "Base")
            head = run(git, "commit-tree", tree, "-p", base, "-m", "Head")
            merge = run(
                git,
                "commit-tree",
                tree,
                "-p",
                base,
                "-p",
                head,
                payload=f"Merge candidate\n\nExample parent line:\nparent {base}\n",
            )
            for job_id in AGGREGATE_NEEDS:
                with self.subTest(job_id=job_id):
                    extraction = next(
                        line
                        for step in jobs[job_id]["steps"]
                        for line in step.get("run", "").splitlines()
                        if line.startswith("mapfile -t parents ")
                    )
                    result = run(
                        "/usr/bin/bash",
                        "-euc",
                        "GITHUB_SHA=$1\n"
                        + extraction
                        + '\nprintf "%s\\n" "${parents[@]}"',
                        "bash",
                        merge,
                    )
                    self.assertEqual([base, head], result.splitlines())

    def test_quality_workflow_concurrency_separates_event_types(self) -> None:
        expected_group = "${{ github.workflow }}-${{ github.event_name }}-${{ github.event.pull_request.number || github.ref }}"
        workflow = next(
            workflow
            for workflow in self.module.load_workflows(ROOT)
            if workflow.path == ".github/workflows/ci-quality.yml"
        )
        document = self.load_contract_document(ROOT)
        contract = document["workflows"][".github/workflows/ci-quality.yml"]

        expected_cancel = "${{ github.event_name == 'pull_request' }}"
        self.assertEqual(expected_group, workflow.data["concurrency"]["group"])
        self.assertEqual(
            expected_cancel, workflow.data["concurrency"]["cancel-in-progress"]
        )
        self.assertEqual(expected_group, contract["concurrency"]["group"])
        self.assertEqual(expected_cancel, contract["concurrency"]["cancel-in-progress"])

    def test_pr_labeler_workflow_has_pr_concurrency(self) -> None:
        expected_group = "${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}"
        workflow = next(
            workflow
            for workflow in self.module.load_workflows(ROOT)
            if workflow.path == ".github/workflows/pr-labeler.yml"
        )
        document = self.load_contract_document(ROOT)
        contract = document["workflows"][".github/workflows/pr-labeler.yml"]

        self.assertEqual(expected_group, workflow.data["concurrency"]["group"])
        self.assertIs(True, workflow.data["concurrency"]["cancel-in-progress"])
        self.assertEqual(expected_group, contract["concurrency"]["group"])
        self.assertIs(True, contract["concurrency"]["cancel-in-progress"])

    def test_public_plans_run_precommit_before_expensive_gates_without_loss(
        self,
    ) -> None:
        document = self.load_contract_document(ROOT)
        public = gate_contract.parse_public_gate_contract(document)
        registry = self.module.load_workflow_contract(ROOT).gate_registry
        changed_style = next(
            node for node in registry.nodes if node.gate_id == "leaf.changed-style"
        )
        self.assertEqual(
            ("--mode", "pr-merge"),
            changed_style.argv,
        )
        changed_paths = (".github/workflows/ci-quality.yml",)
        suites = gate_contract.select_public_suites(public, "changed", changed_paths)
        changed = gate_contract.expand_public_gate_ids(
            registry,
            gate_contract.public_root_gate_ids(
                public, suites, changed_paths=changed_paths
            ),
        )
        self.assertIn("leaf.changed-style", changed)
        self.assertIn("leaf.commit-message-contract", changed)
        self.assertIn("leaf.zizmor", changed)
        self.assertNotIn("leaf.dependency-vulnerability-audit", changed)
        self.assertNotIn("leaf.frontend-build", changed)

        full = gate_contract.expand_public_gate_ids(registry, registry.public_roots)
        positions = {gate_id: index for index, gate_id in enumerate(full)}
        for gate_id in (
            "leaf.dependency-vulnerability-audit",
            "leaf.frontend-build",
            "leaf.storybook-coverage",
            "leaf.zizmor",
        ):
            self.assertLess(positions["leaf.changed-style"], positions[gate_id])

    def test_controller_lock_routes_to_the_existing_workflow_harness(self) -> None:
        document = self.load_contract_document(ROOT)
        public = gate_contract.parse_public_gate_contract(document)
        changed_paths = ("scripts/requirements-controller.lock",)
        explicit_prefixes = {
            prefix
            for rule in (*public.changed_rules, *public.changed_root_rules)
            for prefix in rule.prefixes
        }
        self.assertIn(changed_paths[0], explicit_prefixes)
        suites = gate_contract.select_public_suites(public, "changed", changed_paths)
        roots = gate_contract.public_root_gate_ids(
            public,
            suites,
            changed_paths=changed_paths,
        )
        self.assertIn("local.workflow-harness", roots)

    def test_storybook_shell_accepts_typed_full_route_when_held(self) -> None:
        # `leaf.storybook-contract` runs the script by path; this test covers
        # only the descriptor-held route that the gate never takes.
        script = ROOT / "scripts/validation/check-storybook-contract.sh"
        env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
        env["PYTHONSAFEPATH"] = "1"
        with script.open("rb") as held:
            result = subprocess.run(
                ["bash", f"/proc/self/fd/{held.fileno()}"],
                cwd=ROOT,
                env=env,
                pass_fds=(held.fileno(),),
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(0, result.returncode, result.stderr)

    def test_storybook_shell_rejects_lost_routes_and_changed_quality_contracts(
        self,
    ) -> None:
        for case in (
            "public-route",
            "full-child",
            "npm-argv",
            "threshold",
        ):
            with self.subTest(case=case), self.workflow_fixture() as root:
                subprocess.run(["git", "init", "-q", str(root)], check=True)
                (root / "tests/validation").mkdir(parents=True)
                shutil.copy2(
                    ROOT / "tests/validation/test_run_ci_precommit.sh",
                    root / "tests/validation/test_run_ci_precommit.sh",
                )
                subprocess.run(
                    ["git", "-C", str(root), "add", "scripts", ".github", "tests"],
                    check=True,
                )
                project = root / "labs/storybook/nextjs"
                project.mkdir(parents=True)
                for name in (
                    "package.json",
                    "vitest.config.ts",
                    ".storybook/main.ts",
                    "packages/ui/package.json",
                ):
                    target = project / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / "labs/storybook/nextjs" / name, target)
                command = [
                    "bash",
                    str(root / "scripts/validation/check-storybook-contract.sh"),
                ]
                baseline = subprocess.run(
                    command, cwd=root, capture_output=True, text=True, check=False
                )
                self.assertEqual(0, baseline.returncode, baseline.stderr)
                if case == "threshold":
                    path = project / "vitest.config.ts"
                    text = path.read_text(encoding="utf-8")
                    self.assertIn("statements: 90", text)
                    path.write_text(
                        text.replace("statements: 90", "statements: 80", 1),
                        encoding="utf-8",
                    )
                else:
                    data = self.load_contract_document(root)
                    if case == "public-route":
                        data["public_gate"]["suite_roots"][
                            "repository-integrity"
                        ].remove("ci.storybook-coverage")
                    else:
                        node = next(
                            node
                            for node in data["gate_nodes"]
                            if node["gate_id"]
                            == (
                                "ci.storybook-coverage"
                                if case == "full-child"
                                else "leaf.storybook-coverage"
                            )
                        )
                        if case == "full-child":
                            node["children"].remove("leaf.storybook-coverage")
                        else:
                            node["argv"][2] = "test"
                    self.write_contract_document(root, data)
                result = subprocess.run(
                    command, cwd=root, capture_output=True, text=True, check=False
                )
                self.assertEqual(1, result.returncode, result.stderr)
                self.assertIn("FAIL:", result.stderr)

    def test_public_gate_surfaces_do_not_copy_atomic_commands(self) -> None:
        workflow = self.module.load_workflows(ROOT)
        ci = next(
            item for item in workflow if item.path == ".github/workflows/ci-quality.yml"
        )
        run_values = tuple(
            step["run"]
            for job in ci.data["jobs"].values()
            for step in job.get("steps", ())
            if isinstance(step, dict) and "run" in step
        )
        capture_run = next(
            step["run"]
            for step in ci.data["jobs"]["candidate-core"]["steps"]
            if step.get("name") == "Capture trusted pull request context"
        )
        main_capture_run = next(
            step["run"]
            for step in ci.data["jobs"]["main-security"]["steps"]
            if step.get("name") == "Capture trusted main context"
        )
        uv_capture_runs = {
            step["run"]
            for job in ci.data["jobs"].values()
            for step in job.get("steps", ())
            if isinstance(step, dict)
            and step.get("name") == "Capture trusted uv context"
        }
        node_capture_run = next(
            step["run"]
            for step in ci.data["jobs"]["candidate-core"]["steps"]
            if step.get("name") == "Capture selected Node context"
        )
        self.assertEqual(
            {
                capture_run,
                main_capture_run,
                *uv_capture_runs,
                node_capture_run,
                '"$TRUSTED_PYTHON_PATH" scripts/lib/gate/ci_gate_adapters.py run-zizmor-sarif',
                '"$TRUSTED_UV_PATH" pip install --python "$TRUSTED_PYTHON_PATH" --require-hashes -r scripts/requirements-controller.lock',
                *(
                    command
                    for job_id in SHARD_JOBS
                    for command in (
                        '"$TRUSTED_PYTHON_PATH" scripts/validation/run-ci-gate.py '
                        f'--profile changed --job {job_id} --requirements >> "$GITHUB_OUTPUT"',
                        '"$TRUSTED_PYTHON_PATH" scripts/validation/run-ci-gate.py '
                        f"--profile changed --job {job_id}",
                    )
                ),
                "docker version",
                "/usr/bin/docker compose version",
                self.module._ROUTE_STEP["run"],
                self.module._aggregate_result_step(AGGREGATE_NEEDS)["run"],
            },
            set(run_values),
        )

        pre_commit = self.module._read_bounded_yaml(
            ROOT, pathlib.PurePosixPath(".pre-commit-config.yaml")
        )[1]
        # Git supplies push refs to the native hook, outside pre-commit's dispatcher.
        local_entries = tuple(
            (hook["entry"], tuple(hook.get("stages", ())))
            for repository in pre_commit["repos"]
            if repository["repo"] == "local"
            for hook in repository["hooks"]
        )
        self.assertEqual(
            (
                ("python3 scripts/validation/check-text-style.py --check eof --", ()),
                (
                    "python3 scripts/validation/check-text-style.py --check trailing --",
                    (),
                ),
            ),
            local_entries,
        )

        active_surfaces = "\n".join(
            (ROOT / path).read_text(encoding="utf-8")
            for path in (
                "scripts/hooks/agent-event-hook.sh",
                "scripts/hooks/post-tool-validate.sh",
                ".claude/settings.json",
            )
        )
        for retired in (
            "check-repo-contracts.sh",
            "recommend-qa-gates.sh",
            "check-document-links.py",
            "check-operations-catalog.py",
            "validate-docker-compose.sh",
        ):
            with self.subTest(retired=retired):
                self.assertNotIn(retired, active_surfaces)

    def test_required_dataclass_interfaces_are_exact(self) -> None:
        expected = {
            "WorkflowFinding": ("code", "path", "message"),
            "TriggerContract": ("events", "branches", "paths", "schedules"),
            "ActionDependency": (
                "action",
                "sha",
                "runtime",
                "manifest_url",
                "retrieved_at",
                "consumers",
                "security_disposition",
            ),
        }
        for name, fields in expected.items():
            with self.subTest(name=name):
                cls = getattr(self.module, name)
                self.assertEqual(
                    fields, tuple(field.name for field in dataclasses.fields(cls))
                )

    def test_repository_workflows_match_the_exact_contract(self) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        workflows = self.module.load_workflows(ROOT)
        # Derived, not pinned: the loaded set is exactly the tracked workflow
        # files, so adding or removing one needs no edit here.
        on_disk = {
            path.relative_to(ROOT).as_posix()
            for path in (ROOT / ".github/workflows").glob("*.yml")
        }
        self.assertEqual(on_disk, {document.path for document in workflows})
        self.assertEqual((), self.module.validate_workflows(ROOT, contract))

    def test_ci_installs_each_frontend_dependency_tree_once(self) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        nodes = {node.gate_id: node for node in contract.gate_registry.nodes}
        selected = gate_contract.expand_public_gate_ids(
            contract.gate_registry,
            contract.gate_registry.public_roots,
        )
        installers = [
            nodes[key]
            for key in selected
            if nodes[key].argv == ("run-npm", "ci", "--prefix", "labs/storybook/nextjs")
        ]
        self.assertEqual(1, len(installers))

    def test_greeting_write_scope_matches_comment_target(self) -> None:
        workflow = next(
            document
            for document in self.module.load_workflows(ROOT)
            if document.path == ".github/workflows/greetings.yml"
        )
        self.assertEqual(
            {"contents": "read", "issues": "write", "pull-requests": "read"},
            workflow.data["jobs"]["issue-greeting"]["permissions"],
        )
        self.assertEqual(
            {"contents": "read", "issues": "read", "pull-requests": "write"},
            workflow.data["jobs"]["pull-request-greeting"]["permissions"],
        )

    def test_contract_uses_one_environment_free_compose_leaf(self) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        nodes = {node.gate_id: node for node in contract.gate_registry.nodes}
        compose = [
            node
            for node in nodes.values()
            if str(node.entrypoint) == "scripts/validation/validate-docker-compose.sh"
        ]
        self.assertEqual(
            ["leaf.compose-validation"],
            [node.gate_id for node in compose],
        )
        self.assertEqual((), compose[0].allowed_env_keys)
        self.assertIn(
            "leaf.compose-validation",
            nodes["local.compose-validation"].children,
        )
        self.assertIn(
            "local.compose-validation",
            contract.gate_registry.public_roots,
        )

    def test_required_quality_jobs_do_not_inherit_compose_selection(self) -> None:
        workflow = next(
            item
            for item in self.module.load_workflows(ROOT)
            if item.path == ".github/workflows/ci-quality.yml"
        )
        self.assertEqual(REQUIRED_CI_JOBS, set(workflow.data["jobs"]))
        self.assertNotIn("env", workflow.data)
        self.assertNotIn("env", workflow.data["jobs"]["candidate-quality"])
        self.assertNotIn("HYHOME_COMPOSE_PROFILES", str(workflow.data))

    def test_required_workflow_rejects_inherited_compose_selection(self) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        documents = self.module.load_workflows(ROOT)
        document = next(
            item
            for item in documents
            if item.path == ".github/workflows/ci-quality.yml"
        )
        data = copy.deepcopy(document.data)
        data["env"] = {"HYHOME_COMPOSE_PROFILES": "core data obs workflow"}
        changed = dataclasses.replace(document, data=data)

        with mock.patch.object(
            self.module,
            "load_workflows",
            return_value=tuple(
                changed if item.path == document.path else item for item in documents
            ),
        ):
            codes = {
                finding.code
                for finding in self.module.validate_workflows(ROOT, contract)
            }
        self.assertIn("workflow-gate-environment-invalid", codes)

    def test_candidate_capture_steps_must_drop_group_and_other_write(self) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        documents = self.module.load_workflows(ROOT)
        document = next(
            item
            for item in documents
            if item.path == ".github/workflows/ci-quality.yml"
        )
        for step_name, token in (
            ("Capture trusted pull request context", '"$python_path"'),
            ("Capture trusted uv context", '"$uv_path"'),
            ("Capture selected Node context", '"$node_path"'),
        ):
            data = copy.deepcopy(document.data)
            step = next(
                item
                for item in data["jobs"]["candidate-core"]["steps"]
                if item.get("name") == step_name
            )
            line = f"/usr/bin/chmod go-w -- {token}\n"
            self.assertIn(line, step["run"])
            step["run"] = step["run"].replace(line, "")
            changed = dataclasses.replace(document, data=data)
            with (
                self.subTest(step=step_name),
                mock.patch.object(
                    self.module,
                    "load_workflows",
                    return_value=tuple(
                        changed if item.path == document.path else item
                        for item in documents
                    ),
                ),
            ):
                messages = [
                    finding.message
                    for finding in self.module.validate_workflows(ROOT, contract)
                ]
                self.assertTrue(
                    any(step_name in message for message in messages), messages
                )

    def test_canonical_schema_v2_registry_is_complete_and_expandable(
        self,
    ) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        ci = next(
            workflow
            for workflow in contract.workflows
            if workflow.path == ".github/workflows/ci-quality.yml"
        )
        self.assertEqual(REQUIRED_CI_JOBS, frozenset(ci.jobs))
        declared = self.load_contract_document(ROOT)["gate_nodes"]
        self.assertEqual(len(declared), len(contract.gate_registry.nodes))
        public = self.module.parse_public_gate_contract(
            self.load_contract_document(ROOT)
        )
        self.assertEqual(("changed", "full"), public.profile_names)
        self.assertEqual(
            self.module.public_root_gate_ids(public, public.suite_names),
            contract.gate_registry.public_roots,
        )
        self.assertEqual(
            (),
            self.module.validate_gate_registry(ROOT, contract.gate_registry),
        )
        expanded = gate_contract.expand_public_gate_ids(
            contract.gate_registry,
            contract.gate_registry.public_roots,
        )
        self.assertTrue(expanded)
        self.assertEqual(len(expanded), len(set(expanded)))

    def test_schema_v1_and_duplicate_command_authority_fail_closed(
        self,
    ) -> None:
        self.assertFalse(hasattr(self.module, "ExpensiveCommandOwner"))
        self.assertFalse(hasattr(self.module, "_EXPENSIVE_COMMAND_BASELINE"))
        document = json.loads(
            (ROOT / ".github/workflow-contract.yml").read_text(encoding="utf-8")
        )
        self.assertNotIn("expensive_commands", document)
        for workflow in document["workflows"].values():
            for job in workflow["jobs"].values():
                self.assertNotIn("owner_commands", job)

        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            shutil.copytree(ROOT / ".github", root / ".github")
            path = root / ".github/workflow-contract.yml"
            document["schema_version"] = 1
            path.write_text(
                json.dumps(document, indent=2) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(self.module.WorkflowContractError) as raised:
                self.module.load_workflow_contract(root)
        self.assertEqual("ci-gate-schema-version", raised.exception.code)

    def test_registered_gate_entrypoints_are_tracked_mode_100755(self) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        entrypoints = sorted(
            {
                node.entrypoint.as_posix()
                for node in contract.gate_registry.nodes
                if node.entrypoint is not None
            }
        )
        result = subprocess.run(
            [
                "git",
                "--literal-pathspecs",
                "ls-files",
                "--stage",
                "-z",
                "--",
                *entrypoints,
            ],
            cwd=ROOT,
            capture_output=True,
            check=True,
        )
        modes = {
            record.split(b"\t", 1)[1].decode("utf-8"): record.split(b" ", 1)[0].decode(
                "ascii"
            )
            for record in result.stdout.rstrip(b"\0").split(b"\0")
        }
        self.assertEqual(set(entrypoints), set(modes))
        self.assertEqual({"100755"}, set(modes.values()))

    def test_action_evidence_date_is_a_real_nonfuture_iso_date(self) -> None:
        self.assertTrue(self.module._valid_retrieval_date("2026-09-02"))
        self.assertTrue(self.module._valid_retrieval_date("2026-09-19"))
        for value in ("", "2026-99-01", "2026-02-30", "9999-01-01", "2026-9-2"):
            with self.subTest(value=value):
                self.assertFalse(self.module._valid_retrieval_date(value))

    def test_evidence_owner_names_an_existing_governance_heading(self) -> None:
        owner = self.module.load_workflow_contract(ROOT).execution_evidence.owner
        path, _, anchor = owner.partition("#")
        text = (ROOT / path).read_text(encoding="utf-8")
        slugs = {
            re.sub(r"[^\w\- ]", "", line.lstrip("#").strip().lower()).replace(" ", "-")
            for line in text.splitlines()
            if line.startswith("#")
        }
        self.assertIn(anchor, slugs)

    def test_a_changed_evidence_owner_is_rejected(self) -> None:
        raw = copy.deepcopy(self.module.load_contract_document(ROOT))
        raw["execution_evidence"]["owner"] = "SPEC-0211-TSK-0003"
        with mock.patch.object(self.module, "load_contract_document", return_value=raw):
            with self.assertRaises(self.module.WorkflowContractError) as caught:
                self.module.load_workflow_contract(ROOT)
        self.assertEqual("contract-execution-evidence-invalid", caught.exception.code)

    def test_action_registry_and_ci_precommit_wiring_are_exact(self) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        self.assertEqual(10, len(contract.actions))
        self.assertEqual(1, contract.execution_evidence.schema_version)
        self.assertEqual(
            "docs/00.workspace/04.quality/0004-validation-routing.md#local-qaci-orchestration",
            contract.execution_evidence.owner,
        )
        self.assertEqual("ci-gate-evidence", contract.execution_evidence.directory_name)
        self.assertEqual("plan.json", contract.execution_evidence.plan_file)
        self.assertEqual("result.json", contract.execution_evidence.result_file)
        self.assertEqual(
            "evidence-manifest.json", contract.execution_evidence.manifest_file
        )
        self.assertEqual(262144, contract.execution_evidence.max_file_bytes)
        self.assertEqual(14, contract.execution_evidence.retention_days)
        self.assertEqual(
            {"node24"},
            {action.runtime for action in contract.actions},
        )
        for action in contract.actions:
            with self.subTest(action=action.action):
                self.assertTrue(self.module._valid_retrieval_date(action.retrieved_at))
                self.assertIn(f"/{action.sha}/", action.manifest_url)
                self.assertEqual("approved-node24", action.security_disposition)

        workflows = {
            workflow.path: workflow for workflow in self.module.load_workflows(ROOT)
        }
        ci_jobs = workflows[".github/workflows/ci-quality.yml"].data["jobs"]
        self.assertIsInstance(ci_jobs, dict)
        security_steps = ci_jobs["main-security"]["steps"]
        self.assertNotIn(
            "pre-commit/action",
            "\n".join(
                str(step.get("uses", ""))
                for workflow in workflows.values()
                for job in workflow.data.get("jobs", {}).values()
                for step in job.get("steps", [])
                if isinstance(step, dict)
            ),
        )
        self.assertEqual(
            "actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97",
            security_steps[1]["uses"],
        )
        self.assertEqual({"python-version": "3.14.11"}, security_steps[1]["with"])
        setup_uv = next(
            f"{action.action}@{action.sha}"
            for action in contract.actions
            if action.action == "astral-sh/setup-uv"
        )
        security_uv = next(
            step for step in security_steps if step.get("name") == "Install uv"
        )
        security_capture = next(
            step
            for step in security_steps
            if step.get("name") == "Capture trusted main context"
        )
        self.assertEqual(setup_uv, security_uv["uses"])
        expected_uv_inputs = {
            "version": "0.14.0",
            "checksum": "5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9",
            "enable-cache": True,
            "cache-dependency-glob": "scripts/requirements-controller.lock",
        }
        self.assertEqual(expected_uv_inputs, security_uv["with"])
        self.assertEqual("main-context", security_capture["id"])
        self.assertEqual(
            "/usr/bin/bash --noprofile --norc -eo pipefail {0}",
            security_capture["shell"],
        )
        candidate_steps = ci_jobs["candidate-core"]["steps"]
        candidate_python = next(
            step for step in candidate_steps if step.get("name") == "Set up Python"
        )
        candidate_uv = next(
            step for step in candidate_steps if step.get("name") == "Install uv"
        )
        candidate_node = next(
            step for step in candidate_steps if step.get("name") == "Set up Node.js"
        )
        self.assertEqual({"python-version": "3.14.11"}, candidate_python["with"])
        self.assertEqual(expected_uv_inputs, candidate_uv["with"])
        self.assertEqual(
            {
                "node-version": "26.15.1",
                "cache": "npm",
                "cache-dependency-path": "labs/storybook/nextjs/package-lock.json",
            },
            candidate_node["with"],
        )
        security_runs = {
            step.get("name"): step["run"] for step in security_steps if "run" in step
        }
        self.assertEqual(
            '"$TRUSTED_UV_PATH" pip install --python "$TRUSTED_PYTHON_PATH" --require-hashes -r scripts/requirements-controller.lock',
            security_runs["Install security controller dependencies"],
        )
        self.assertEqual(
            '"$TRUSTED_PYTHON_PATH" scripts/lib/gate/ci_gate_adapters.py run-zizmor-sarif',
            security_runs["Audit merged workflow revision"],
        )
        security_audit = next(
            step
            for step in security_steps
            if step.get("name") == "Audit merged workflow revision"
        )
        self.assertEqual(
            {
                "TRUSTED_PYTHON_PATH": "${{ steps.main-context.outputs.python-path }}",
                "TRUSTED_GIT_PATH": "${{ steps.main-context.outputs.git-path }}",
                "TRUSTED_GIT_VERSION": "${{ steps.main-context.outputs.git-version }}",
                "TRUSTED_GIT_SHA256": "${{ steps.main-context.outputs.git-sha256 }}",
                "TRUSTED_PYTHON_VERSION": "${{ steps.main-context.outputs.python-version }}",
                "TRUSTED_PYTHON_SHA256": "${{ steps.main-context.outputs.python-sha256 }}",
                "TRUSTED_UV_PATH": "${{ steps.main-uv-context.outputs.uv-path }}",
                "TRUSTED_UV_VERSION": "${{ steps.main-uv-context.outputs.uv-version }}",
                "TRUSTED_UV_SHA256": "${{ steps.main-uv-context.outputs.uv-sha256 }}",
                "TRUSTED_IMAGE_OS": "${{ steps.main-context.outputs.image-os }}",
                "TRUSTED_IMAGE_VERSION": "${{ steps.main-context.outputs.image-version }}",
                "TRUSTED_RUNNER_ARCH": "${{ steps.main-context.outputs.runner-arch }}",
                "CI_GATE_EVIDENCE_DIR": "${{ runner.temp }}/ci-gate-evidence",
            },
            security_audit["env"],
        )
        self.assertTrue(
            any(
                "github/codeql-action/upload-sarif@" in step.get("uses", "")
                for step in security_steps
            )
        )
        self.assertEqual(
            "pre-commit==4.6.2\ncommitizen==4.15.1\n",
            (ROOT / "scripts/requirements-pre-commit.txt").read_text(encoding="utf-8"),
        )
        self.assertIn(
            "zizmor==1.33.1\n",
            (ROOT / "scripts/requirements.txt").read_text(encoding="utf-8"),
        )

        upload_action = next(
            f"{action.action}@{action.sha}"
            for action in contract.actions
            if action.action == "actions/upload-artifact"
        )
        self.assertEqual(
            "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9",
            upload_action,
        )
        for job_id, artifact_name in (
            ("candidate-core", "candidate-core-gate-evidence"),
            ("candidate-documents", "candidate-documents-gate-evidence"),
            ("main-security", "main-security-gate-evidence"),
        ):
            upload = next(
                step
                for step in ci_jobs[job_id]["steps"]
                if step.get("name") == "Upload gate evidence"
            )
            self.assertEqual(
                "always()"
                if job_id == "main-security"
                else "always() && steps.prerequisites.outputs.selected != 'false'",
                upload["if"],
            )
            self.assertEqual(upload_action, upload["uses"])
            self.assertEqual(
                {
                    "name": artifact_name,
                    "path": (
                        "${{ runner.temp }}/ci-gate-evidence/plan.json\n"
                        "${{ runner.temp }}/ci-gate-evidence/result.json\n"
                        "${{ runner.temp }}/ci-gate-evidence/evidence-manifest.json\n"
                    ),
                    "if-no-files-found": "error",
                    "retention-days": 14,
                    "overwrite": False,
                    "include-hidden-files": False,
                },
                upload["with"],
            )

    def test_forbidden_trigger_and_action_mutations_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            shutil.copytree(ROOT / ".github", root / ".github")
            workflow = root / ".github/workflows/ci-quality.yml"
            text = workflow.read_text(encoding="utf-8")
            text = text.replace(
                "on:\n  push:\n",
                "on:\n  pull_request_target:\n  push:\n",
                1,
            ).replace(
                "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
                "actions/checkout@main",
                1,
            )
            workflow.write_text(text, encoding="utf-8")
            findings = self.module.validate_workflows(
                root,
                self.module.load_workflow_contract(root),
            )
        codes = {finding.code for finding in findings}
        self.assertIn("workflow-trigger-forbidden", codes)
        self.assertIn("action-ref-mutable", codes)

    def test_merge_group_trigger_is_rejected_even_when_the_contract_lists_it(
        self,
    ) -> None:
        # The merge queue is unused: no contract entry approves it, so a
        # workflow that adds the trigger fails whether or not the contract
        # was edited to match.
        for label, edit_contract in (("workflow-only", False), ("both", True)):
            with self.subTest(label=label), tempfile.TemporaryDirectory() as directory:
                root = pathlib.Path(directory)
                shutil.copytree(ROOT / ".github", root / ".github")
                workflow = root / ".github/workflows/ci-quality.yml"
                text = workflow.read_text(encoding="utf-8")
                workflow.write_text(
                    text.replace(
                        "on:\n  push:\n",
                        "on:\n  merge_group:\n    types: [checks_requested]\n  push:\n",
                        1,
                    ),
                    encoding="utf-8",
                )
                if edit_contract:
                    contract_file = root / ".github/workflow-contract.yml"
                    document = json.loads(contract_file.read_text(encoding="utf-8"))
                    triggers = document["workflows"][
                        ".github/workflows/ci-quality.yml"
                    ]["triggers"]
                    triggers["merge_group"] = {"types": ["checks_requested"]}
                    contract_file.write_text(
                        json.dumps(document, indent=2) + "\n", encoding="utf-8"
                    )
                findings = self.module.validate_workflows(
                    root, self.module.load_workflow_contract(root)
                )
                self.assertIn(
                    "workflow-trigger-forbidden", {finding.code for finding in findings}
                )

    def assert_workflow_edit_rejected(
        self, name: str, old: str, new: str, code: str
    ) -> None:
        with self.workflow_fixture() as root:
            workflow = root / ".github/workflows" / name
            text = workflow.read_text(encoding="utf-8")
            self.assertIn(old, text)
            workflow.write_text(text.replace(old, new, 1), encoding="utf-8")
            findings = self.module.validate_workflows(
                root, self.module.load_workflow_contract(root)
            )
        self.assertIn(code, {finding.code for finding in findings})

    def test_protected_action_without_its_authority_is_rejected(self) -> None:
        # A job that needs `contents: write` or `security-events: write` loses
        # it, or the release loses its reviewed input or main-only condition.
        release = "publish-release.yml"
        for label, name, old, new, code in (
            (
                "release-contents-write",
                release,
                "    permissions:\n      contents: write\n",
                "    permissions:\n      contents: read\n",
                "workflow-job-permission-mismatch",
            ),
            (
                "release-reviewed-input",
                release,
                "    inputs:\n      version:\n",
                "    inputs:\n      other:\n",
                "workflow-trigger-mismatch",
            ),
            (
                "release-main-only",
                release,
                "    if: github.ref == 'refs/heads/main'\n",
                "",
                "workflow-job-condition-mismatch",
            ),
            (
                "main-security-sarif",
                "ci-quality.yml",
                "      contents: read\n      security-events: write\n",
                "      contents: read\n",
                "workflow-job-permission-mismatch",
            ),
        ):
            with self.subTest(label=label):
                self.assert_workflow_edit_rejected(name, old, new, code)

    def test_merge_queue_stays_unapproved_and_recorded_unused(self) -> None:
        # merge_group is rejected above even with a contract entry. The only
        # local merge-queue record is the ruleset read-back: it must keep saying
        # the queue is unused, so a later change cannot silently approve one.
        record = (ROOT / ".github/rulesets/main-protection.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("no\n  merge queue", record)
        document = json.loads(
            (ROOT / ".github/workflow-contract.yml").read_text(encoding="utf-8")
        )
        for path, spec in document["workflows"].items():
            self.assertNotIn("merge_group", spec["triggers"], path)

    def test_manual_dispatch_is_never_candidate_acceptance(self) -> None:
        document = json.loads(
            (ROOT / ".github/workflow-contract.yml").read_text(encoding="utf-8")
        )
        for path, spec in document["workflows"].items():
            if spec["classification"] == "required-quality":
                self.assertNotIn("workflow_dispatch", spec["triggers"], path)
        self.assert_workflow_edit_rejected(
            "ci-quality.yml",
            "on:\n  push:\n",
            "on:\n  workflow_dispatch:\n  push:\n",
            "workflow-trigger-mismatch",
        )
        # The aggregate only counts a pull_request event; a dispatch run of the
        # required workflow would otherwise satisfy it.
        self.assert_workflow_edit_rejected(
            "ci-quality.yml",
            "always() && github.event_name == 'pull_request'",
            "always()",
            "workflow-job-condition-mismatch",
        )

    def test_evidence_upload_rejects_broader_or_missing_paths(self) -> None:
        for replacement in (
            "${{ runner.temp }}/ci-gate-evidence/*.json",
            "${{ runner.temp }}/ci-gate-evidence/plan.json",
        ):
            with self.subTest(replacement=replacement), self.workflow_fixture() as root:
                workflow = root / ".github/workflows/ci-quality.yml"
                text = workflow.read_text(encoding="utf-8")
                expected = (
                    "${{ runner.temp }}/ci-gate-evidence/plan.json\n"
                    "            ${{ runner.temp }}/ci-gate-evidence/result.json\n"
                    "            ${{ runner.temp }}/ci-gate-evidence/evidence-manifest.json"
                )
                self.assertIn(expected, text)
                workflow.write_text(
                    text.replace(expected, replacement, 1),
                    encoding="utf-8",
                )
                findings = self.module.validate_workflows(
                    root,
                    self.module.load_workflow_contract(root),
                )
                self.assertIn(
                    "workflow-gate-projection-mismatch",
                    {finding.code for finding in findings},
                )

    @staticmethod
    def _required_quality_jobs(module, root: pathlib.Path):
        workflows = {
            workflow.path: workflow for workflow in module.load_workflows(root)
        }
        jobs = workflows[".github/workflows/ci-quality.yml"].data["jobs"]
        if not isinstance(jobs, dict):
            raise AssertionError("required-quality jobs must be a mapping")
        return jobs

    def test_empty_document_shard_is_routed_before_runner_setup(self) -> None:
        jobs = self._required_quality_jobs(self.module, ROOT)
        routing = jobs["candidate-routing"]
        self.assertEqual(
            ["Checkout repository", "Set up Python", "Select document shard"],
            [step["name"] for step in routing["steps"]],
        )
        self.assertEqual(["candidate-routing"], jobs["candidate-core"]["needs"])
        self.assertEqual(["candidate-routing"], jobs["candidate-documents"]["needs"])
        self.assertIn(
            "needs.candidate-routing.outputs.selected == 'true'",
            jobs["candidate-documents"]["if"],
        )

    def test_only_registered_run_conditions_are_admitted(self) -> None:
        jobs = self._required_quality_jobs(self.module, ROOT)
        self.assertEqual(
            {
                "candidate-core": "github.event_name == 'pull_request'",
                "candidate-routing": "github.event_name == 'pull_request'",
                "candidate-documents": self.module._DOCUMENTS_CONDITION,
                "candidate-quality": "always() && github.event_name == 'pull_request'",
                "main-security": "github.event_name == 'push' && github.ref == 'refs/heads/main'",
            },
            {job_id: job["if"] for job_id, job in jobs.items()},
        )
        conditioned_steps = [
            (job_id, step.get("name"), step["if"])
            for job_id, job in jobs.items()
            for step in job.get("steps", [])
            if isinstance(step, dict) and "run" in step and "if" in step
        ]
        self.assertEqual(
            [
                (job_id, name, condition)
                for job_id in SHARD_JOBS
                for name, condition in (
                    *(
                        (
                            (
                                "Capture selected Node context",
                                "steps.prerequisites.outputs.node == 'true'",
                            ),
                            (
                                "Verify selected Docker prerequisite",
                                "steps.prerequisites.outputs.docker == 'true'",
                            ),
                            (
                                "Verify selected Compose CLI prerequisite",
                                "steps.prerequisites.outputs.compose == 'true'",
                            ),
                        )
                        if job_id != "candidate-documents"
                        else ()
                    ),
                    (
                        "Run changed candidate validation",
                        "steps.prerequisites.outputs.selected == 'true'",
                    ),
                )
            ],
            conditioned_steps,
        )

    def test_required_quality_jobs_have_exact_registered_checkout(self) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        jobs = self._required_quality_jobs(self.module, ROOT)
        checkout = next(
            action for action in contract.actions if action.action == "actions/checkout"
        )
        for job_id, job in jobs.items():
            with self.subTest(job_id=job_id):
                if job_id == "candidate-quality":
                    # The aggregate only reads needs results; it checks out nothing.
                    self.assertFalse(
                        any("uses" in step for step in job["steps"]),
                    )
                    continue
                expected_checkout = {
                    "name": "Checkout repository",
                    "uses": f"actions/checkout@{checkout.sha}",
                    "with": {
                        "persist-credentials": False,
                        "fetch-depth": 1 if job_id == "main-security" else 0,
                    },
                }
                self.assertEqual(expected_checkout, job["steps"][0])

    def test_main_security_is_independent_from_candidate_validation(self) -> None:
        jobs = self._required_quality_jobs(self.module, ROOT)
        security = jobs["main-security"]
        candidate = jobs["candidate-core"]
        self.assertNotIn("needs", security)
        self.assertEqual(["candidate-routing"], candidate["needs"])
        self.assertEqual(
            {"contents": "read", "security-events": "write"}, security["permissions"]
        )
        self.assertEqual({"contents": "read"}, candidate["permissions"])
        self.assertEqual(
            [
                next(
                    step["run"]
                    for step in security["steps"]
                    if step.get("name") == "Capture trusted main context"
                ),
                next(
                    step["run"]
                    for step in security["steps"]
                    if step.get("name") == "Capture trusted uv context"
                ),
                '"$TRUSTED_UV_PATH" pip install --python "$TRUSTED_PYTHON_PATH" --require-hashes -r '
                "scripts/requirements-controller.lock",
                '"$TRUSTED_PYTHON_PATH" scripts/lib/gate/ci_gate_adapters.py run-zizmor-sarif',
            ],
            [step["run"] for step in security["steps"] if "run" in step],
        )
        self.assertEqual(
            1,
            sum(
                step.get("run")
                == '"$TRUSTED_PYTHON_PATH" scripts/validation/run-ci-gate.py --profile changed '
                "--job candidate-core"
                for step in candidate["steps"]
            ),
        )
        self.assertTrue(
            any("upload-sarif@" in step.get("uses", "") for step in security["steps"])
        )

        document = next(
            item
            for item in self.module.load_workflows(ROOT)
            if item.path == ".github/workflows/ci-quality.yml"
        )
        contract = self.module.load_workflow_contract(ROOT)
        cases = (
            (
                "candidate-dependency",
                "candidate-core",
                lambda job: job.update({"needs": "main-security"}),
                "workflow-gate-dependency-invalid",
            ),
            (
                "security-sarif-upload",
                "main-security",
                lambda job: job["steps"].pop(),
                "workflow-gate-projection-mismatch",
            ),
            (
                "security-setup-uv",
                "main-security",
                lambda job: job["steps"].pop(2),
                "workflow-gate-projection-mismatch",
            ),
            (
                "security-condition",
                "main-security",
                lambda job: job.update({"if": "false"}),
                "workflow-gate-execution-context-invalid",
            ),
            (
                "security-continue-on-error",
                "main-security",
                lambda job: job.update({"continue-on-error": True}),
                "workflow-gate-execution-context-invalid",
            ),
            (
                "candidate-continue-on-error",
                "candidate-core",
                lambda job: job.update({"continue-on-error": True}),
                "workflow-gate-execution-context-invalid",
            ),
            (
                "candidate-validation",
                "candidate-core",
                lambda job: job["steps"].pop(),
                "workflow-gate-projection-mismatch",
            ),
            (
                "candidate-rebinds-outcome",
                "candidate-core",
                lambda job: job["outputs"].update(
                    {"execution": "${{ steps.prerequisites.outcome }}"}
                ),
                "workflow-gate-projection-mismatch",
            ),
            (
                "candidate-unconditional-run",
                "candidate-documents",
                lambda job: next(
                    step
                    for step in job["steps"]
                    if step.get("name") == "Run changed candidate validation"
                ).pop("if"),
                "workflow-gate-projection-mismatch",
            ),
            (
                "candidate-mutable-shell-path",
                "candidate-core",
                lambda job: next(
                    step
                    for step in job["steps"]
                    if step.get("name") == "Run changed candidate validation"
                ).pop("shell"),
                "workflow-gate-execution-context-invalid",
            ),
            (
                "security-checkout-order",
                "main-security",
                lambda job: job["steps"].insert(1, job["steps"].pop(0)),
                "workflow-gate-projection-mismatch",
            ),
            (
                "security-checkout-fetches-history",
                "main-security",
                lambda job: job["steps"][0]["with"].update({"fetch-depth": 0}),
                "workflow-gate-projection-mismatch",
            ),
            (
                "candidate-checkout-omits-history",
                "candidate-core",
                lambda job: job["steps"][0]["with"].update({"fetch-depth": 1}),
                "workflow-gate-projection-mismatch",
            ),
            (
                "security-command-injection",
                "main-security",
                lambda job: next(
                    step
                    for step in job["steps"]
                    if step.get("name") == "Capture trusted main context"
                ).update({"run": "bash -c true"}),
                "workflow-gate-projection-mismatch",
            ),
        )
        for label, job_id, mutation, expected in cases:
            with self.subTest(label=label):
                data = copy.deepcopy(document.data)
                mutation(data["jobs"][job_id])
                findings = self.module._workflow_projection_findings(
                    document.path, data, data["jobs"], contract
                )
                self.assertIn(expected, {finding.code for finding in findings})

    def test_aggregate_needs_every_candidate_job_and_runs_only_on_pull_requests(
        self,
    ) -> None:
        # RS-26: the one required check name stays `candidate-quality`.
        jobs = self._required_quality_jobs(self.module, ROOT)
        aggregate = jobs["candidate-quality"]
        self.assertEqual(list(AGGREGATE_NEEDS), aggregate["needs"])
        self.assertEqual(
            "always() && github.event_name == 'pull_request'", aggregate["if"]
        )
        self.assertEqual({}, aggregate["permissions"])
        self.assertLessEqual(aggregate["timeout-minutes"], 10)
        self.assertFalse(any("uses" in step for step in aggregate["steps"]))
        contract = self.module.load_workflow_contract(ROOT)
        quality = next(
            workflow
            for workflow in contract.workflows
            if workflow.path == ".github/workflows/ci-quality.yml"
        )
        public = gate_contract.parse_public_gate_contract(
            self.load_contract_document(ROOT)
        )
        self.assertEqual(SHARD_JOBS, public.job_names)
        self.assertEqual(AGGREGATE_NEEDS, quality.jobs["candidate-quality"].needs)
        self.assertEqual(
            "always() && github.event_name == 'pull_request'",
            quality.jobs["candidate-quality"].condition,
        )

    def test_aggregate_result_variables_are_valid_shell_names(self) -> None:
        name = self.module.aggregate_result_variable
        self.assertEqual("FOO_BAR_RESULT", name("candidate-foo-bar"))
        self.assertEqual("CORE_RESULT", name("candidate-core"))
        step = self._required_quality_jobs(self.module, ROOT)["candidate-quality"][
            "steps"
        ][0]
        for variable in step["env"]:
            self.assertRegex(variable, r"^[A-Z_][A-Z0-9_]*$")

    def test_hosted_job_timeout_covers_its_leaf_budgets_in_sequence(self) -> None:
        # A shard runs its leaves in sequence; a job limit below their summed
        # budgets would cancel a leaf that is still inside its own budget.
        contract = json.loads(
            (ROOT / ".github/workflow-contract.yml").read_text(encoding="utf-8")
        )
        budgets: dict[str, int] = {}

        def collect(node: object) -> None:
            if isinstance(node, dict):
                if "gate_id" in node and "timeout_minutes" in node:
                    budgets[node["gate_id"]] = node["timeout_minutes"]
                for value in node.values():
                    collect(value)
            elif isinstance(node, list):
                for value in node:
                    collect(value)

        collect(contract)
        hosted = contract["public_gate"]["hosted_jobs"]["leaf_gate_ids"]
        jobs = next(
            workflow["jobs"]
            for workflow in contract["workflows"].values()
            if all(job in workflow.get("jobs", {}) for job in hosted)
        )
        for job, leaves in hosted.items():
            with self.subTest(job=job):
                self.assertLessEqual(
                    sum(budgets[leaf] for leaf in leaves),
                    jobs[job]["timeout_minutes"],
                )

    def test_aggregate_requires_expected_selection_and_actual_outcome(self) -> None:
        aggregate = self._required_quality_jobs(self.module, ROOT)["candidate-quality"]
        (step,) = aggregate["steps"]
        results = (
            "success",
            "skipped",
            "cancelled",
            "failure",
            "timed_out",
            "neutral",
            "",
        )
        valid = {
            "ROUTING_RESULT": "success",
            "ROUTING_SELECTED": "true",
            "CORE_RESULT": "success",
            "CORE_SELECTED": "true",
            "CORE_EXECUTION": "success",
            "DOCUMENTS_RESULT": "success",
            "DOCUMENTS_SELECTED": "true",
            "DOCUMENTS_EXECUTION": "success",
        }
        scenarios = [
            (
                dict(valid, CORE_RESULT=core, DOCUMENTS_RESULT=documents),
                core == documents == "success",
            )
            for core, documents in itertools.product(results, repeat=2)
        ]
        unselected = dict(
            valid,
            ROUTING_SELECTED="false",
            DOCUMENTS_RESULT="skipped",
            DOCUMENTS_SELECTED="",
            DOCUMENTS_EXECUTION="",
        )
        scenarios.append((unselected, True))
        for baseline in (valid, unselected):
            for result in results[1:]:
                scenarios.append((dict(baseline, ROUTING_RESULT=result), False))
            for selection in (("false" if baseline is valid else "true"), "", "True"):
                scenarios.append((dict(baseline, ROUTING_SELECTED=selection), False))
        for side, baseline in (
            ("CORE", valid),
            ("DOCUMENTS", valid),
            ("DOCUMENTS", unselected),
        ):
            for selected, execution in (
                ("true", "success"),
                ("false", "skipped"),
                ("true", "skipped"),
                ("false", "success"),
                ("true", "failure"),
                ("true", "cancelled"),
                ("true", ""),
                ("", "success"),
                ("", ""),
            ):
                scenarios.append(
                    (
                        {
                            **baseline,
                            f"{side}_SELECTED": selected,
                            f"{side}_EXECUTION": execution,
                        },
                        (selected, execution)
                        in (
                            {("true", "success"), ("false", "skipped")}
                            if side == "CORE"
                            else {("true", "success")}
                            if baseline is valid
                            else {("", "")}
                        ),
                    )
                )
        for environment, expected in scenarios:
            with self.subTest(**environment):
                completed = subprocess.run(
                    [
                        "/usr/bin/bash",
                        "--noprofile",
                        "--norc",
                        "-eo",
                        "pipefail",
                        "-c",
                        step["run"],
                    ],
                    env=environment,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(
                    expected,
                    completed.returncode == 0,
                )

    def test_aggregate_projection_fails_closed_on_weakening(self) -> None:
        document = next(
            item
            for item in self.module.load_workflows(ROOT)
            if item.path == ".github/workflows/ci-quality.yml"
        )
        contract = self.module.load_workflow_contract(ROOT)
        cases = (
            (
                "drops-a-result-check",
                lambda job: job["steps"][0].update(
                    {"run": 'test "$CORE_RESULT" = success\n'}
                ),
                "workflow-aggregate-projection-mismatch",
            ),
            (
                "accepts-skipped",
                lambda job: job["steps"][0].update(
                    {"run": job["steps"][0]["run"].replace("= success", "!= failure")}
                ),
                "workflow-aggregate-projection-mismatch",
            ),
            (
                "extra-step",
                lambda job: job["steps"].insert(
                    0, {"name": "Extra", "run": "true", "shell": "bash"}
                ),
                "workflow-aggregate-projection-mismatch",
            ),
            (
                "misses-a-needed-job",
                lambda job: job.update({"needs": ["candidate-core"]}),
                "workflow-gate-dependency-invalid",
            ),
            (
                "not-always",
                lambda job: job.update({"if": "github.event_name == 'pull_request'"}),
                "workflow-gate-execution-context-invalid",
            ),
            (
                "continue-on-error",
                lambda job: job.update({"continue-on-error": True}),
                "workflow-gate-execution-context-invalid",
            ),
        )
        for label, mutation, expected in cases:
            with self.subTest(label=label):
                data = copy.deepcopy(document.data)
                mutation(data["jobs"]["candidate-quality"])
                findings = self.module._workflow_projection_findings(
                    document.path, data, data["jobs"], contract
                )
                self.assertIn(expected, {finding.code for finding in findings})

    def test_candidate_jobs_must_match_the_typed_hosted_job_layout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            shutil.copytree(ROOT / ".github", root / ".github")
            contract_file = root / ".github/workflow-contract.yml"
            text = contract_file.read_text(encoding="utf-8")
            self.assertIn('"default": "candidate-core"', text)
            contract_file.write_text(
                text.replace(
                    '"default": "candidate-core"', '"default": "candidate-other"', 1
                ),
                encoding="utf-8",
            )
            with self.assertRaises(self.module.WorkflowContractError) as caught:
                self.module.load_workflow_contract(root)
        self.assertEqual("contract-required-quality-invalid", caught.exception.code)

    def test_contract_requires_the_routing_and_aggregate_dependencies(self) -> None:
        for job, field, value in (
            (
                "candidate-quality",
                "condition",
                "github.event_name == 'pull_request'",
            ),
            ("candidate-quality", "needs", list(SHARD_JOBS)),
            ("candidate-documents", "needs", []),
            ("candidate-documents", "condition", "github.event_name == 'pull_request'"),
            ("candidate-core", "needs", []),
            ("candidate-routing", "permissions", {"contents": "write"}),
        ):
            with (
                self.subTest(job=job, field=field),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = pathlib.Path(directory)
                shutil.copytree(ROOT / ".github", root / ".github")
                contract_file = root / ".github/workflow-contract.yml"
                document = self.load_contract_document(root)
                document["workflows"][".github/workflows/ci-quality.yml"]["jobs"][job][
                    field
                ] = value
                contract_file.write_text(json.dumps(document), encoding="utf-8")
                with self.assertRaises(self.module.WorkflowContractError) as caught:
                    self.module.load_workflow_contract(root)
                self.assertEqual(
                    "contract-required-quality-invalid", caught.exception.code
                )

    def test_candidate_commands_ignore_a_hostile_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            hostile = pathlib.Path(directory)
            for name in ("bash", "python3"):
                executable = hostile / name
                executable.write_text("#!/bin/sh\nexit 99\n", encoding="utf-8")
                executable.chmod(0o755)
            environment = {
                "PATH": str(hostile),
                "TRUSTED_PYTHON_PATH": sys.executable,
            }
            result = subprocess.run(
                [
                    "/usr/bin/bash",
                    "--noprofile",
                    "--norc",
                    "-eo",
                    "pipefail",
                    "-c",
                    '"$TRUSTED_PYTHON_PATH" -c "print(\'trusted-python\')"',
                ],
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("trusted-python\n", result.stdout)

    def test_legacy_profile_root_substitution_fails_closed(self) -> None:
        with self.workflow_fixture() as root:
            document = self.load_contract_document(root)
            document["profile_roots"] = []
            self.write_contract_document(root, document)
            with self.assertRaises(self.module.WorkflowContractError) as caught:
                self.module.load_workflow_contract(root)
        self.assertEqual("ci-gate-document-fields", caught.exception.code)

    def test_local_full_public_profile_owns_storybook_setup_and_coverage(
        self,
    ) -> None:
        contract = self.module.load_workflow_contract(ROOT)
        document = self.load_contract_document(ROOT)
        public = self.module.parse_public_gate_contract(document)
        self.assertEqual(("changed", "full"), public.profile_names)
        self.assertEqual(
            public.suite_names,
            self.module.select_public_suites(public, "full", ()),
        )
        self.assertIn(
            "ci.storybook-coverage",
            document["public_gate"]["suite_roots"]["repository-integrity"],
        )
        expanded = gate_contract.expand_public_gate_ids(
            contract.gate_registry,
            ("ci.storybook-coverage",),
        )
        self.assertEqual(
            (
                "setup.frontend-node-dependencies",
                "setup.storybook-playwright",
                "leaf.storybook-coverage",
            ),
            expanded,
        )

    @contextlib.contextmanager
    def workflow_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            shutil.copytree(ROOT / ".github", root / ".github")
            shutil.copytree(ROOT / "scripts", root / "scripts")
            shutil.copytree(ROOT / ".agents/governance", root / ".agents/governance")
            shutil.copytree(ROOT / "docs/00.workspace", root / "docs/00.workspace")
            (root / CORE_PATH).parent.mkdir(parents=True)
            shutil.copy2(ROOT / CORE_PATH, root / CORE_PATH)
            shutil.copy2(ROOT / ADAPTER_PATH, root / ADAPTER_PATH)
            # Registry validation checks all admitted cwd values, including
            # the P05 Node leaves; this fixture does not execute npm there.
            (
                root
                / "infra/07-workflow/n8n/workloads/manifest-outbox-notifier"
                / "nodes/OpsflowSmtp"
            ).mkdir(parents=True)
            yield root

    def load_contract_document(self, root: pathlib.Path) -> dict[str, object]:
        return json.loads(
            (root / ".github/workflow-contract.yml").read_text(encoding="utf-8")
        )

    def write_contract_document(
        self,
        root: pathlib.Path,
        document: dict[str, object],
    ) -> None:
        (root / ".github/workflow-contract.yml").write_text(
            json.dumps(document, indent=2) + "\n",
            encoding="utf-8",
        )

    def test_security_and_ownership_mutation_matrix_fails_closed(self) -> None:
        sentinel = "private-workflow-sentinel"
        cases = (
            (
                "pull-request-target",
                ".github/workflows/ci-quality.yml",
                "on:\n",
                "on:\n  pull_request_target:\n",
                "workflow-trigger-forbidden",
            ),
            (
                "workflow-call",
                ".github/workflows/ci-quality.yml",
                "on:\n",
                "on:\n  workflow_call:\n",
                "workflow-trigger-forbidden",
            ),
            (
                "workflow-run",
                ".github/workflows/ci-quality.yml",
                "on:\n",
                "on:\n  workflow_run:\n",
                "workflow-trigger-forbidden",
            ),
            (
                "event-widening",
                ".github/workflows/ci-quality.yml",
                "on:\n",
                "on:\n  issues:\n    types: [opened]\n",
                "workflow-trigger-mismatch",
            ),
            (
                "branch-widening",
                ".github/workflows/ci-quality.yml",
                "    branches: [main]\n",
                "    branches: [main, dev]\n",
                "workflow-trigger-mismatch",
            ),
            (
                "path-widening",
                ".github/workflows/ci-quality.yml",
                "    branches: [main]\n",
                "    branches: [main]\n    paths: ['.github/**']\n",
                "workflow-trigger-mismatch",
            ),
            (
                "schedule-widening",
                ".github/workflows/stale.yml",
                "    - cron: '30 1 * * *'\n",
                "    - cron: '30 1 * * *'\n    - cron: '0 0 * * *'\n",
                "workflow-trigger-mismatch",
            ),
            (
                "write-all",
                ".github/workflows/ci-quality.yml",
                "permissions:\n  contents: read\n",
                "permissions: write-all\n",
                "workflow-permission-write-all",
            ),
            (
                "job-permission-widening",
                ".github/workflows/ci-quality.yml",
                "  main-security:\n    if: github.event_name == 'push' && github.ref == 'refs/heads/main'\n    permissions:\n      contents: read\n      security-events: write\n",
                "  main-security:\n    if: github.event_name == 'push' && github.ref == 'refs/heads/main'\n    permissions:\n      contents: read\n      security-events: write\n      issues: read\n",
                "workflow-job-permission-mismatch",
            ),
            (
                "missing-timeout",
                ".github/workflows/ci-quality.yml",
                "  main-security:\n    if: github.event_name == 'push' && github.ref == 'refs/heads/main'\n    permissions:\n      contents: read\n      security-events: write\n    runs-on: ubuntu-latest\n    timeout-minutes: 15\n",
                "  main-security:\n    if: github.event_name == 'push' && github.ref == 'refs/heads/main'\n    permissions:\n      contents: read\n      security-events: write\n    runs-on: ubuntu-latest\n",
                "workflow-job-timeout-mismatch",
            ),
            (
                "concurrency-widening",
                ".github/workflows/ci-quality.yml",
                "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}\n",
                "  cancel-in-progress: false\n",
                "workflow-concurrency-mismatch",
            ),
            (
                "duplicate-job-identity",
                ".github/workflows/stale.yml",
                "jobs:\n  stale:\n",
                (
                    "jobs:\n"
                    "  main-security:\n"
                    "    permissions:\n"
                    "      contents: read\n"
                    "    runs-on: ubuntu-latest\n"
                    "    timeout-minutes: 5\n"
                    "    steps: []\n"
                    "  stale:\n"
                ),
                "workflow-job-identity-duplicate",
            ),
            (
                "mutable-action",
                ".github/workflows/ci-quality.yml",
                "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
                "actions/checkout@main",
                "action-ref-mutable",
            ),
            (
                "unregistered-action",
                ".github/workflows/ci-quality.yml",
                "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
                "example/action@3d3c42e5aac5ba805825da76410c181273ba90b1",
                "action-unregistered",
            ),
            (
                "node20-runtime",
                ".github/workflow-contract.yml",
                "    runtime: node24\n",
                "    runtime: node20\n",
                "action-runtime-unsupported",
            ),
            (
                "unsafe-run-interpolation",
                ".github/workflows/ci-quality.yml",
                "        run: '\"$TRUSTED_PYTHON_PATH\" scripts/lib/gate/ci_gate_adapters.py run-zizmor-sarif'\n",
                f'        run: echo "${{{{ github.event.pull_request.title }}}}-{sentinel}"\n',
                "workflow-run-interpolation-unsafe",
            ),
        )
        for label, relative, old, new, expected_code in cases:
            with self.subTest(label=label), self.workflow_fixture() as root:
                target = root / relative
                if label == "node20-runtime":
                    document = self.load_contract_document(root)
                    action = next(iter(document["actions"].values()))
                    action["runtime"] = "node20"
                    self.write_contract_document(root, document)
                else:
                    text = target.read_text(encoding="utf-8")
                    self.assertIn(old, text)
                    target.write_text(
                        text.replace(old, new, 1),
                        encoding="utf-8",
                    )
                contract = self.module.load_workflow_contract(root)
                findings = self.module.validate_workflows(root, contract)
                codes = {finding.code for finding in findings}
                self.assertIn(expected_code, codes)
                self.assertNotIn(
                    sentinel,
                    "\n".join(finding.message for finding in findings),
                )

    def test_required_permission_contract_co_mutations_fail_baseline(
        self,
    ) -> None:
        required_job_workflow = (
            "  main-security:\n"
            "    if: github.event_name == 'push' && github.ref == 'refs/heads/main'\n"
            "    permissions:\n"
            "      contents: read\n"
            "      security-events: write\n"
        )
        cases = [
            (
                "top-contents-write",
                "permissions:\n  contents: read\n\nconcurrency:\n",
                "permissions:\n  contents: write\n\nconcurrency:\n",
                ("    permissions:\n      contents: read\n    concurrency:\n"),
                ("    permissions:\n      contents: write\n    concurrency:\n"),
            ),
            (
                "job-contents-write",
                required_job_workflow,
                required_job_workflow.replace("contents: read", "contents: write"),
                "",
                "",
            ),
        ]
        for scope in ("packages", "id-token", "issues", "pull-requests"):
            cases.append(
                (
                    f"job-{scope}-write",
                    required_job_workflow,
                    required_job_workflow.replace(
                        "      contents: read\n",
                        f"      contents: read\n      {scope}: write\n",
                    ),
                    "",
                    "",
                )
            )
        for (
            label,
            workflow_old,
            workflow_new,
            _contract_old,
            _contract_new,
        ) in cases:
            with self.subTest(label=label), self.workflow_fixture() as root:
                workflow = root / ".github/workflows/ci-quality.yml"
                workflow_text = workflow.read_text(encoding="utf-8")
                self.assertIn(workflow_old, workflow_text)
                workflow.write_text(
                    workflow_text.replace(workflow_old, workflow_new, 1),
                    encoding="utf-8",
                )
                document = self.load_contract_document(root)
                ci = document["workflows"][".github/workflows/ci-quality.yml"]
                if label == "top-contents-write":
                    ci["permissions"]["contents"] = "write"
                else:
                    permissions = ci["jobs"]["main-security"]["permissions"]
                    if label == "job-contents-write":
                        permissions["contents"] = "write"
                    else:
                        permissions[
                            label.removeprefix("job-").removesuffix("-write")
                        ] = "write"
                self.write_contract_document(root, document)
                contract = self.module.load_workflow_contract(root)
                findings = self.module.validate_workflows(root, contract)
                self.assertIn(
                    "workflow-required-permission-invalid",
                    {finding.code for finding in findings},
                )

    def test_alternate_boolean_trigger_keys_cannot_masquerade_as_on(
        self,
    ) -> None:
        for spelling in ("true", "yes", "ON"):
            with self.subTest(spelling=spelling), self.workflow_fixture() as root:
                workflow = root / ".github/workflows/ci-quality.yml"
                text = workflow.read_text(encoding="utf-8")
                self.assertIn("on:\n", text)
                workflow.write_text(
                    text.replace("on:\n", f"{spelling}:\n", 1),
                    encoding="utf-8",
                )
                with self.assertRaises(self.module.WorkflowContractError) as raised:
                    self.module.load_workflows(root)
                self.assertEqual(
                    "workflow-trigger-key-invalid",
                    raised.exception.code,
                )

    def test_action_registry_and_local_action_policy_fail_closed(self) -> None:
        cases = ("local-action",)
        for label in cases:
            with self.subTest(label=label), self.workflow_fixture() as root:
                workflow = root / ".github/workflows/ci-quality.yml"
                text = workflow.read_text(encoding="utf-8")
                step = "      - name: Additional Action probe\n        uses: "
                if label == "eighth-registered-action":
                    action = "example/action"
                    sha = "0000000000000000000000000000000000000000"
                    step += f"{action}@{sha}\n"
                    contract_data = self.load_contract_document(root)
                    contract_data["actions"][action] = {
                        "sha": sha,
                        "runtime": "node24",
                        "manifest_url": (
                            "https://raw.githubusercontent.com/"
                            f"{action}/{sha}/action.yml"
                        ),
                        "retrieved_at": "2026-09-02",
                        "consumers": [".github/workflows/ci-quality.yml"],
                        "security_disposition": "approved-node24",
                    }
                    contract_data["actions"] = dict(
                        sorted(contract_data["actions"].items())
                    )
                    self.write_contract_document(root, contract_data)
                    expected = "workflow-gate-projection-mismatch"
                else:
                    step += "./.github/actions/private-probe\n"
                    expected = "action-local-reference-forbidden"
                anchor = "      - name: Audit merged workflow revision\n"
                self.assertIn(anchor, text)
                workflow.write_text(
                    text.replace(anchor, step + anchor, 1),
                    encoding="utf-8",
                )
                findings = self.module.validate_workflows(
                    root,
                    self.module.load_workflow_contract(root),
                )
                self.assertIn(
                    expected,
                    {finding.code for finding in findings},
                )

    def test_non_gating_permissions_have_exact_workflow_and_job_owners(
        self,
    ) -> None:
        expected = {
            ".github/workflows/publish-release.yml": (
                {"contents": "read"},
                {"release": {"contents": "write"}},
            ),
            ".github/workflows/greetings.yml": (
                {},
                {
                    "issue-greeting": {
                        "contents": "read",
                        "issues": "write",
                        "pull-requests": "read",
                    },
                    "pull-request-greeting": {
                        "contents": "read",
                        "issues": "read",
                        "pull-requests": "write",
                    },
                },
            ),
            ".github/workflows/pr-labeler.yml": (
                {},
                {
                    "triage": {
                        "contents": "read",
                        "pull-requests": "write",
                    }
                },
            ),
            ".github/workflows/stale.yml": (
                {},
                {
                    "stale": {
                        "contents": "read",
                        "issues": "write",
                        "pull-requests": "write",
                    }
                },
            ),
        }
        contract = {
            workflow.path: workflow
            for workflow in self.module.load_workflow_contract(ROOT).workflows
        }
        documents = {
            workflow.path: workflow for workflow in self.module.load_workflows(ROOT)
        }
        actual_write_owners: set[tuple[str, str, str]] = set()
        for path, (top_level, jobs) in expected.items():
            with self.subTest(path=path):
                self.assertEqual(top_level, contract[path].permissions)
                self.assertEqual(top_level, documents[path].data["permissions"])
                self.assertEqual(set(jobs), set(contract[path].jobs))
                raw_jobs = documents[path].data["jobs"]
                self.assertEqual(set(jobs), set(raw_jobs))
                for job_id, permissions in jobs.items():
                    self.assertEqual(
                        permissions,
                        contract[path].jobs[job_id].permissions,
                    )
                    if permissions is None:
                        self.assertNotIn("permissions", raw_jobs[job_id])
                        continue
                    self.assertIn("permissions", raw_jobs[job_id])
                    self.assertEqual(
                        permissions,
                        raw_jobs[job_id]["permissions"],
                    )
                    actual_write_owners.update(
                        (path, job_id, scope)
                        for scope, access in permissions.items()
                        if access == "write"
                    )
        self.assertEqual(
            {
                (
                    ".github/workflows/publish-release.yml",
                    "release",
                    "contents",
                ),
                (
                    ".github/workflows/greetings.yml",
                    "issue-greeting",
                    "issues",
                ),
                (
                    ".github/workflows/greetings.yml",
                    "pull-request-greeting",
                    "pull-requests",
                ),
                (
                    ".github/workflows/pr-labeler.yml",
                    "triage",
                    "pull-requests",
                ),
                (".github/workflows/stale.yml", "stale", "issues"),
                (
                    ".github/workflows/stale.yml",
                    "stale",
                    "pull-requests",
                ),
            },
            actual_write_owners,
        )

    def test_yaml_parser_fails_closed_on_duplicate_unsafe_and_bounded_inputs(
        self,
    ) -> None:
        cases = ("duplicate-key", "symlink", "parent-symlink", "oversize")
        for label in cases:
            with self.subTest(label=label), self.workflow_fixture() as root:
                workflow = root / ".github/workflows/stale.yml"
                if label == "duplicate-key":
                    text = workflow.read_text(encoding="utf-8")
                    workflow.write_text(
                        text.replace(
                            "name: 'Mark Stale Issues & PRs'\n",
                            "name: 'Mark Stale Issues & PRs'\nname: duplicate\n",
                            1,
                        ),
                        encoding="utf-8",
                    )
                    expected = "yaml-duplicate-key"
                elif label == "symlink":
                    outside = root / "outside.yml"
                    outside.write_text("private-sentinel: true\n", encoding="utf-8")
                    workflow.unlink()
                    workflow.symlink_to(outside)
                    expected = "yaml-file-unsafe"
                elif label == "parent-symlink":
                    outside = root / "outside-workflows"
                    shutil.copytree(workflow.parent, outside)
                    shutil.rmtree(workflow.parent)
                    workflow.parent.symlink_to(outside, target_is_directory=True)
                    expected = "yaml-file-unsafe"
                else:
                    workflow.write_bytes(b"x" * (self.module.MAX_YAML_BYTES + 1))
                    expected = "yaml-file-oversize"
                with self.assertRaises(self.module.WorkflowContractError) as raised:
                    self.module.load_workflows(root)
                self.assertEqual(expected, raised.exception.code)
                self.assertNotIn("private-sentinel", raised.exception.message)

    def test_mixed_yaml_on_spellings_are_rejected_as_ambiguous(self) -> None:
        matching_trigger = "on:\n  push:\n    branches: [main]\n"
        malicious_trigger = (
            "  pull_request_target:\n    types: [private-trigger-sentinel]\n"
        )
        cases = (
            (
                "quoted-matching-first",
                matching_trigger.replace("on:\n", "'on':\n", 1)
                + "on:\n"
                + malicious_trigger,
            ),
            (
                "unquoted-matching-first",
                matching_trigger + "'on':\n" + malicious_trigger,
            ),
        )
        for label, replacement in cases:
            with self.subTest(label=label), self.workflow_fixture() as root:
                workflow = root / ".github/workflows/ci-quality.yml"
                text = workflow.read_text(encoding="utf-8")
                self.assertIn(matching_trigger, text)
                workflow.write_text(
                    text.replace(matching_trigger, replacement, 1),
                    encoding="utf-8",
                )
                with self.assertRaises(self.module.WorkflowContractError) as raised:
                    self.module.load_workflows(root)
                self.assertEqual(
                    "workflow-trigger-key-ambiguous",
                    raised.exception.code,
                )
                self.assertNotIn(
                    "private-trigger-sentinel",
                    raised.exception.message,
                )

    def test_trigger_key_parser_preserves_normal_and_rejects_quoted_duplicate(
        self,
    ) -> None:
        workflows = self.module.load_workflows(ROOT)
        ci = next(
            workflow
            for workflow in workflows
            if workflow.path == ".github/workflows/ci-quality.yml"
        )
        self.assertIn("on", ci.data)
        self.assertFalse(any(type(key) is bool and key is True for key in ci.data))
        unrelated_value = object()
        normalized: dict[object, object] = {
            False: unrelated_value,
            "unrelated-boolean-value": True,
        }
        self.module._normalize_workflow_trigger_key(
            normalized,
            path=".github/workflows/example.yml",
        )
        self.assertIs(unrelated_value, normalized[False])
        self.assertIs(True, normalized["unrelated-boolean-value"])
        with self.assertRaises(self.module.WorkflowContractError) as invalid:
            self.module._normalize_workflow_trigger_key(
                {True: {"workflow_dispatch": None}},
                path=".github/workflows/example.yml",
            )
        self.assertEqual("workflow-trigger-key-invalid", invalid.exception.code)

        with self.workflow_fixture() as root:
            workflow = root / ".github/workflows/ci-quality.yml"
            text = workflow.read_text(encoding="utf-8")
            workflow.write_text(
                text.replace(
                    "on:\n",
                    "'on':\n  workflow_dispatch:\n'on':\n",
                    1,
                ),
                encoding="utf-8",
            )
            with self.assertRaises(self.module.WorkflowContractError) as raised:
                self.module.load_workflows(root)
        self.assertEqual("yaml-duplicate-key", raised.exception.code)

    def test_bounded_reader_completes_short_regular_file_reads(self) -> None:
        real_read = self.module.os.read

        def short_read(descriptor: int, size: int) -> bytes:
            return real_read(descriptor, min(size, 64))

        with mock.patch.object(self.module.os, "read", side_effect=short_read):
            contract = self.module.load_workflow_contract(ROOT)
        self.assertEqual(2, contract.schema_version)
        self.assertEqual(
            len(list((ROOT / ".github/workflows").glob("*.yml"))),
            len(contract.workflows),
        )

    def test_contract_rejects_noncanonical_workflow_paths(self) -> None:
        with self.workflow_fixture() as root:
            document = self.load_contract_document(root)
            workflow = document["workflows"].pop(".github/workflows/ci-quality.yml")
            document["workflows"][".github/workflows/../ci-quality.yml"] = workflow
            self.write_contract_document(root, document)
            with self.assertRaises(self.module.WorkflowContractError) as raised:
                self.module.load_workflow_contract(root)
        self.assertEqual("contract-workflow-path-invalid", raised.exception.code)

    def test_every_python_job_runs_the_one_exact_hosted_interpreter(self) -> None:
        # D-CI: each job that runs Python sets up the ci-quality pin first and
        # runs the resolved executable, never the runner's system Python.
        target = "3.14.11"
        python_jobs = set()
        for document in self.module.load_workflows(ROOT):
            for job_id, job in document.data["jobs"].items():
                steps = job.get("steps", ())
                runs = [
                    index
                    for index, step in enumerate(steps)
                    if "python" in step.get("run", "")
                ]
                if not runs:
                    continue
                python_jobs.add(job_id)
                setups = [
                    index
                    for index, step in enumerate(steps)
                    if step.get("uses", "").startswith("actions/setup-python@")
                ]
                with self.subTest(job_id=job_id):
                    self.assertEqual(1, len(setups))
                    self.assertLess(setups[0], runs[0])
                    self.assertEqual(
                        {"python-version": target}, steps[setups[0]]["with"]
                    )
                    for index in runs:
                        self.assertNotRegex(
                            steps[index]["run"], r"(^|\s)(/usr/bin/)?python3\s"
                        )
        self.assertEqual(
            {
                "candidate-core",
                "candidate-documents",
                "candidate-routing",
                "main-security",
                "release",
            },
            python_jobs,
        )

    def test_the_version_files_name_the_hosted_versions(self) -> None:
        # uv and nvm read these files; the workflows name the versions literally.
        workflow = (ROOT / ".github/workflows/ci-quality.yml").read_text(
            encoding="utf-8"
        )
        for name, key in ((".python-version", "python"), (".nvmrc", "node")):
            pin = (ROOT / name).read_text(encoding="utf-8").strip()
            hosted = set(re.findall(rf"^ +{key}-version: '([^']+)'$", workflow, re.M))
            self.assertEqual({pin}, hosted, name)

    def test_python_pin_drift_and_missing_setup_are_rejected(self) -> None:
        pin = "          python-version: '3.14.11'\n"
        release = "publish-release.yml"
        for label, name, old, new, code in (
            ("other-patch", "ci-quality.yml", pin, pin.replace("11", "9"), None),
            ("range", release, pin, pin.replace("3.14.11", "3.x"), None),
            (
                "version-file",
                release,
                pin,
                pin + "          python-version-file: .python-version\n",
                None,
            ),
            (
                "release-without-setup",
                release,
                "      - name: Set up Python\n"
                "        uses: actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97\n"
                "        with:\n" + pin,
                "",
                "workflow-python-setup-missing",
            ),
        ):
            with self.subTest(label=label):
                self.assert_workflow_edit_rejected(
                    name, old, new, code or "workflow-python-pin-mismatch"
                )

    def test_routing_runs_the_set_up_interpreter_in_isolated_mode(self) -> None:
        route = self.module._ROUTE_STEP["run"]
        self.assertIn(
            'python_path="$(/usr/bin/readlink -f -- "$(type -P python3)")"', route
        )
        self.assertIn('/usr/bin/chmod go-w -- "$python_path"', route)
        self.assertIn('"$python_path" -ES scripts/validation/run-ci-gate.py', route)
        self.assertNotIn("/usr/bin/python3", route)
        routing_setup = (
            "  candidate-routing:\n    if: github.event_name == 'pull_request'\n"
        )
        with self.workflow_fixture() as root:
            workflow = root / ".github/workflows/ci-quality.yml"
            text = workflow.read_text(encoding="utf-8")
            start = text.index(routing_setup)
            section = text[start:]
            setup = section.index("      - name: Set up Python\n")
            end = section.index("      - name: Select document shard\n")
            workflow.write_text(
                text[: start + setup] + text[start + end :], encoding="utf-8"
            )
            findings = self.module.validate_workflows(
                root, self.module.load_workflow_contract(root)
            )
        codes = {finding.code for finding in findings}
        self.assertIn("workflow-gate-projection-mismatch", codes)
        self.assertIn("workflow-python-setup-missing", codes)


if __name__ == "__main__":
    unittest.main()
