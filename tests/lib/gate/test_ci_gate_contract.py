from __future__ import annotations

import dataclasses
import errno
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from scripts.lib.gate import ci_gate_contract as contract

ROOT = pathlib.Path(__file__).resolve().parents[3]


class RetiredNpmAuditAcceptanceTests(unittest.TestCase):
    def test_withdrawn_advisory_acceptance_stays_retired(self) -> None:
        # GHSA-vfj7-8cjw-p6xm was withdrawn; the leaf is a strict audit again.
        document = contract.load_contract_document(ROOT)
        self.assertNotIn("npm_audit_acceptance", document)
        leaf = next(
            node
            for node in document["gate_nodes"]
            if node["gate_id"] == "leaf.dependency-vulnerability-audit"
        )
        self.assertEqual(
            [
                "run-npm",
                "audit",
                "--audit-level=high",
                "--prefix",
                "labs/storybook/nextjs",
            ],
            leaf["argv"],
        )
        amended = dict(document, npm_audit_acceptance={"id": "GHSA-vfj7-8cjw-p6xm"})
        with self.assertRaises(contract.GateContractError):
            contract.parse_gate_registry(amended, "contract")


class HostedJobAssignmentTests(unittest.TestCase):
    DOCUMENT_LEAVES = (
        *contract.DOCUMENT_REGRESSION_GATE_IDS,
        "leaf.local-document-metadata-tests",
        "leaf.local-document-corpus-lifecycle-tests",
        "leaf.docs-reference-direction",
        "leaf.repo-metadata-base",
        "leaf.repo-document-metadata",
        "leaf.local-document-corpus-lifecycle",
        "leaf.operations-catalog",
    )

    def test_document_leaves_are_the_only_non_default_assignment(self) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        self.assertEqual("candidate-core", public.default_job)
        self.assertEqual(
            (("candidate-documents", self.DOCUMENT_LEAVES),),
            public.job_leaf_gate_ids,
        )
        self.assertEqual(("candidate-core", "candidate-documents"), public.job_names)
        for gate_id in self.DOCUMENT_LEAVES:
            self.assertEqual("candidate-documents", public.job_for(gate_id))
        self.assertEqual("candidate-core", public.job_for("leaf.release-regressions"))

    def test_every_hosted_leaf_is_routed_to_hosted_ci(self) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        for gate_id in (
            *self.DOCUMENT_LEAVES,
            "leaf.ci-gate-adapter-regressions",
            "leaf.ci-gate-runner-regressions",
            "leaf.release-regressions",
            "leaf.repo-contracts-control-plane-regressions",
            "leaf.supply-chain-fixture-policy",
            "leaf.workflow-contract-regressions",
        ):
            with self.subTest(gate_id=gate_id):
                self.assertNotIn(gate_id, public.local_only_gate_ids)
        self.assertEqual(
            (
                "leaf.ci-precommit-regressions",
                "leaf.docs-traceability",
                "leaf.local-diff-hygiene",
                "leaf.local-hook-rule-tests",
                "leaf.local-candidate-preflight",
                "leaf.conftest-policy-tests",
            ),
            public.local_only_gate_ids,
        )
        docs = next(
            row for row in public.validators if row.gate_id == "leaf.docs-traceability"
        )
        self.assertEqual(("local",), docs.contexts)

    def test_reference_direction_runs_in_hosted_ci(self) -> None:
        # C07 carry-over: the C06 direction check is hosted; the other link
        # modes stay local-only as decided on 2026-10-07.
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        gate = "leaf.docs-reference-direction"
        self.assertNotIn(gate, public.local_only_gate_ids)
        self.assertEqual("candidate-documents", public.job_for(gate))
        route = next(row for row in public.validators if row.gate_id == gate)
        self.assertEqual("document-graph", route.suite)
        self.assertNotIn("local", route.contexts)
        self.assertIn("pull_request", route.contexts)
        self.assertEqual(
            ("--mode", "direction", "--changed", "--pending-exit-code", "3"),
            tuple(route.argv),
        )

    def test_job_assignment_fails_closed_on_invalid_drift(self) -> None:
        baseline = contract.load_contract_document(ROOT)
        cases: dict[str, dict[str, object]] = {}

        def drift(label: str) -> dict[str, object]:
            document = json.loads(json.dumps(baseline))
            cases[label] = document
            return document["public_gate"]["hosted_jobs"]

        drift("in-two-jobs")["leaf_gate_ids"]["candidate-extra"] = [
            self.DOCUMENT_LEAVES[0]
        ]
        drift("unknown-leaf")["leaf_gate_ids"]["candidate-documents"].append(
            "leaf.unknown-hosted"
        )
        drift("local-only-leaf")["leaf_gate_ids"]["candidate-documents"].append(
            "leaf.local-hook-rule-tests"
        )
        drift("default-job-listed")["leaf_gate_ids"]["candidate-core"] = [
            "leaf.release-regressions"
        ]
        drift("duplicate-in-job")["leaf_gate_ids"]["candidate-documents"].append(
            self.DOCUMENT_LEAVES[0]
        )
        drift("empty-job")["leaf_gate_ids"]["candidate-extra"] = []
        drift("unknown-field")["extra"] = []
        # Names owned by the aggregate and main-security jobs are never shards.
        for reserved in ("candidate-quality", "main-security"):
            drift(f"default-{reserved}")["default"] = reserved
            drift(f"assigned-{reserved}")["leaf_gate_ids"][reserved] = [
                "leaf.release-regressions"
            ]
        missing = json.loads(json.dumps(baseline))
        del missing["public_gate"]["hosted_jobs"]
        cases["missing"] = missing
        for label, document in cases.items():
            with self.subTest(label=label):
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.parse_public_gate_contract(document)
                self.assertIn(
                    caught.exception.code,
                    {"ci-gate-hosted-jobs", "ci-gate-public-contract"},
                )


class PublicSuiteRegistryTests(unittest.TestCase):
    def test_image_pin_route_only_omits_optional_leaf_bundles(self) -> None:
        # A08: the field-level route may drop optional bundles only; it can
        # never remove a required root, its own pin leaf or an aggregate.
        baseline = contract.load_contract_document(ROOT)
        route = contract.parse_public_gate_contract(baseline).image_pin_route
        self.assertIn("leaf.compose-baseline-regressions", route.omitted_gate_ids)
        self.assertNotIn("leaf.image-pin-regressions", route.omitted_gate_ids)
        mutations = {
            "required-root": ("omitted_gate_ids", ["leaf.compose-validation"]),
            "own-pin-leaf": ("omitted_gate_ids", ["leaf.image-pin-regressions"]),
            "aggregate": ("omitted_gate_ids", ["local.workflow-harness"]),
            "empty": ("omitted_gate_ids", []),
            "outside-operations": ("manifest_paths", ["docs/x.json"]),
            "nested-name": ("compose_file_name", "a/docker-compose.yml"),
        }
        for label, (key, value) in mutations.items():
            document = json.loads(json.dumps(baseline))
            document["public_gate"]["image_pin_route"][key] = value
            with (
                self.subTest(label=label),
                self.assertRaises(contract.GateContractError) as caught,
            ):
                contract.parse_public_gate_contract(document)
            self.assertEqual("ci-gate-image-pin-route", caught.exception.code)
        missing = json.loads(json.dumps(baseline))
        del missing["public_gate"]["image_pin_route"]
        with self.assertRaises(contract.GateContractError):
            contract.parse_public_gate_contract(missing)

    def test_local_only_gate_ids_are_typed_current_leaves(self) -> None:
        document = contract.load_contract_document(ROOT)
        expected = (
            "leaf.ci-precommit-regressions",
            "leaf.docs-traceability",
            "leaf.local-diff-hygiene",
            "leaf.local-hook-rule-tests",
            "leaf.local-candidate-preflight",
            "leaf.conftest-policy-tests",
        )
        self.assertEqual(
            expected,
            tuple(document["public_gate"].get("local_only_gate_ids", ())),
        )
        self.assertEqual(
            expected,
            contract.parse_public_gate_contract(document).local_only_gate_ids,
        )

    def test_local_only_gate_ownership_fails_closed_on_invalid_drift(self) -> None:
        baseline = contract.load_contract_document(ROOT)
        cases: list[tuple[str, dict[str, object]]] = []

        duplicate = json.loads(json.dumps(baseline))
        duplicate["public_gate"]["local_only_gate_ids"].append(
            duplicate["public_gate"]["local_only_gate_ids"][0]
        )
        cases.append(("duplicate", duplicate))

        unknown = json.loads(json.dumps(baseline))
        unknown["public_gate"]["local_only_gate_ids"][0] = "leaf.unknown-local"
        cases.append(("unknown", unknown))

        nonleaf = json.loads(json.dumps(baseline))
        nonleaf["public_gate"]["local_only_gate_ids"][0] = "ci.docs-traceability"
        cases.append(("aggregate", nonleaf))

        unordered = json.loads(json.dumps(baseline))
        unordered["public_gate"]["local_only_gate_ids"].reverse()
        cases.append(("order", unordered))

        missing_local_unit = json.loads(json.dumps(baseline))
        missing_local_unit["public_gate"]["local_only_gate_ids"].remove(
            "leaf.local-hook-rule-tests"
        )
        cases.append(("unapproved-hosted-unit", missing_local_unit))

        hosted_unit_moved_local = json.loads(json.dumps(baseline))
        hosted_unit_moved_local["public_gate"]["local_only_gate_ids"].insert(
            0, "leaf.ci-gate-contract-regressions"
        )
        cases.append(("approved-hosted-unit-moved-local", hosted_unit_moved_local))

        remote_context = json.loads(json.dumps(baseline))
        preflight = next(
            row
            for row in remote_context["public_gate"]["validators"]
            if row["gate_id"] == "leaf.local-candidate-preflight"
        )
        preflight["contexts"].append("pull_request")
        cases.append(("validator-context", remote_context))

        remote_link_context = json.loads(json.dumps(baseline))
        links = next(
            row
            for row in remote_link_context["public_gate"]["validators"]
            if row["gate_id"] == "leaf.docs-traceability"
        )
        links["contexts"].append("pull_request")
        cases.append(("local-links-with-hosted-context", remote_link_context))

        for label, document in cases:
            with self.subTest(label=label):
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.parse_public_gate_contract(document)
                self.assertEqual("ci-gate-local-only-gates", caught.exception.code)

    def test_workflow_contract_owns_the_immutable_public_suite_registry(self) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        self.assertEqual(
            (
                "agent-governance",
                "document-contract",
                "document-graph",
                "document-lifecycle",
                "operations",
                "repository-integrity",
            ),
            public.suite_names,
        )

    def test_a_product_version_file_selects_the_metadata_check(self) -> None:
        from scripts.lib.document_governance.metadata.version import (
            PRODUCT_VERSION_FILES,
        )

        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        for path in PRODUCT_VERSION_FILES:
            with self.subTest(path=path):
                self.assertIn(
                    "document-contract",
                    contract.select_public_suites(public, "changed", (path,)),
                )

    def test_a_wiki_contract_change_selects_its_consumers_only(self) -> None:
        # C07 (D-05): the wiki consumer contract is read by the wiki checkers
        # and their tests, not by Compose, supply-chain or document checks.
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        path = "infra/09-platform-ops/project-registration/wiki-consumer/wiki-consumer.json"
        selected = contract.select_public_suites(public, "changed", (path,))
        self.assertEqual(("repository-integrity",), selected)
        roots = set(
            contract.public_root_gate_ids(public, selected, changed_paths=(path,))
        )
        self.assertIn("leaf.wiki-contract-regressions", roots)
        self.assertFalse(
            roots
            & {
                "leaf.compose-baseline-regressions",
                "leaf.repository-integrity-regressions",
                "leaf.local-tech-stack-version-drift",
            }
        )
        # Any other infrastructure change still reaches the wiki consumers
        # through the operations aggregate.
        other = "infra/04-data/dev-db/pg/provision/project.py"
        self.assertIn(
            "operations", contract.select_public_suites(public, "changed", (other,))
        )
        aggregate = next(
            node
            for node in contract.load_contract_document(ROOT)["gate_nodes"]
            if node["gate_id"] == "local.template-security-baseline"
        )
        self.assertIn("leaf.wiki-contract-regressions", aggregate["children"])

    def test_public_profiles_and_changed_path_impacts_are_closed(self) -> None:
        document = contract.load_contract_document(ROOT)
        public = contract.parse_public_gate_contract(document)
        self.assertEqual(("changed", "full"), public.profile_names)
        self.assertEqual(contract.PUBLIC_SUITE_NAMES, public.suite_names)
        self.assertEqual(
            contract.PUBLIC_SUITE_NAMES,
            contract.select_public_suites(public, "full", ()),
        )
        selected = contract.select_public_suites(
            public,
            "changed",
            ("docs/05.operations/01.guides/README.md",),
        )
        self.assertIn("document-contract", selected)
        self.assertIn("document-graph", selected)
        self.assertIn("document-lifecycle", selected)
        self.assertNotIn("operations", selected)
        self.assertIn(
            "leaf.operations-catalog",
            contract.public_root_gate_ids(
                public,
                selected,
                changed_paths=("docs/05.operations/01.guides/README.md",),
            ),
        )
        with self.assertRaises(contract.GateContractError) as raised:
            contract.select_public_suites(public, "unknown", ())
        self.assertEqual("ci-gate-profile-unknown", raised.exception.code)

    def test_changed_root_rules_are_typed_and_only_prune_optional_roots(self) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        optional = set(contract._OPTIONAL_CHANGED_ROOT_GATE_IDS)
        frontend = {"ci.frontend-quality", "ci.storybook-coverage"}
        document = {
            "leaf.local-document-corpus-lifecycle-tests",
            "leaf.local-document-metadata-tests",
            *contract.DOCUMENT_REGRESSION_GATE_IDS,
        }
        catalog = {"leaf.operations-catalog"}
        release = {"leaf.release-regressions"}
        harness = {"local.workflow-harness"}
        workflow = {"ci.zizmor"} | harness
        dependency = {"ci.dependency-vulnerability-audit"}
        opsflow_smtp = {"ci.opsflow-smtp-node-package"}
        self.assertEqual(
            optional,
            {
                gate_id
                for rule in public.changed_root_rules
                for gate_id in rule.root_gate_ids
            },
        )
        all_roots = set(contract.public_root_gate_ids(public, public.suite_names))
        self.assertLessEqual(optional, all_roots)

        known_paths = {
            "docs/03.specs/0173-governance-qa-surface-convergence/plan.md": set(),
            "docs/00.workspace/03.process/0006-sdlc.md": set(),
            "infra/monitoring/config.yml": {
                "leaf.local-tech-stack-version-drift",
                "leaf.repository-integrity-regressions",
            },
            "secrets/SENSITIVE_ENV_VARS.md.example": {
                "leaf.local-tech-stack-version-drift",
                "leaf.repository-integrity-regressions",
            },
        }
        for path, expected_optional in known_paths.items():
            with self.subTest(path=path):
                selected = contract.select_public_suites(public, "changed", (path,))
                roots = set(
                    contract.public_root_gate_ids(
                        public, selected, changed_paths=(path,)
                    )
                )
                self.assertFalse(frontend & roots)
                self.assertEqual(expected_optional, optional & roots)
                repository_route = next(
                    route
                    for route in public.suites
                    if route.name == "repository-integrity"
                )
                self.assertLessEqual(
                    set(repository_route.root_gate_ids) - optional, roots
                )

        cases = {
            # Under labs/ the LAB regressions also run.
            "labs/storybook/nextjs/package-lock.json": frontend
            | dependency
            | {"leaf.storybook-contract", "leaf.execution-environment-regressions"},
            "labs/storybook/nextjs/src/app/page.tsx": frontend
            | {"leaf.storybook-contract", "leaf.execution-environment-regressions"},
            "scripts/lib/document_governance/spec_packages.py": document,
            "docs/05.operations/01.guides/0001-example.md": catalog,
            "scripts/lib/document_governance/operations_catalog.py": document | catalog,
            "scripts/validation/ci_gate_runner.py": {"local.workflow-harness"},
            "tests/validation/test_ci_gate_plan.py": {"local.workflow-harness"},
            "scripts/operations/release.py": release,
            "tests/validation/test_release.py": release,
            "CHANGELOG.md": release,
            ".cz.toml": release | harness,
            "scripts/requirements-pre-commit.txt": harness,
            "scripts/requirements.txt": harness,
            ".github/workflow-contract.yml": workflow,
            ".pre-commit-config.yaml": harness | {"leaf.local-shell-syntax"},
            "scripts/manifest.yaml": {
                "leaf.local-script-manifest",
                "leaf.repository-integrity-regressions",
            },
            # A08: the tech-stack contract test moved to the image pin leaf.
            "tests/validation/test_tech_stack_version_contract.py": {
                "leaf.image-pin-regressions",
                "leaf.local-tech-stack-version-drift",
            },
            "scripts/validation/check-storybook-contract.sh": {
                "leaf.local-shell-syntax",
                "leaf.storybook-contract",
            },
            "scripts/operations/sync-tech-stack-versions.sh": {
                "leaf.image-pin-regressions",
                "leaf.local-shell-syntax",
                "leaf.local-tech-stack-version-drift",
                "leaf.repository-integrity-regressions",
            },
            "scripts/validation/check-script-manifest.py": {
                "leaf.local-script-manifest",
                "leaf.repository-integrity-regressions",
            },
            "tests/validation/_script_manifest_support.py": {
                "leaf.local-script-manifest",
                "leaf.repository-integrity-regressions",
            },
            (
                "infra/07-workflow/n8n/workloads/manifest-outbox-notifier/"
                "nodes/OpsflowSmtp/transport.ts"
            ): opsflow_smtp
            | {
                "leaf.local-tech-stack-version-drift",
                "leaf.repository-integrity-regressions",
            },
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                selected = contract.select_public_suites(public, "changed", (path,))
                roots = set(
                    contract.public_root_gate_ids(
                        public, selected, changed_paths=(path,)
                    )
                )
                self.assertEqual(expected, optional & roots)

        with self.assertRaisesRegex(contract.GateContractError, "unmapped"):
            contract.public_root_gate_ids(
                public,
                public.suite_names,
                changed_paths=("docs/03.specs/example.md", "unknown-root.txt"),
            )

    def test_unknown_path_blocks_changed_but_not_explicit_full_profile(self) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        with self.assertRaisesRegex(contract.GateContractError, "unmapped"):
            contract.select_public_suites(public, "changed", ("unknown-root.txt",))
        self.assertEqual(
            public.suite_names,
            contract.select_public_suites(public, "full", ("unknown-root.txt",)),
        )

    def test_changed_root_rules_reject_mandatory_or_unknown_roots(self) -> None:
        baseline = contract.load_contract_document(ROOT)
        for label, gate_id in (
            ("mandatory", "leaf.changed-style"),
            ("unknown", "ci.unknown"),
        ):
            with self.subTest(label=label):
                candidate = json.loads(json.dumps(baseline))
                candidate["public_gate"]["changed_root_rules"][0]["root_gate_ids"] = [
                    gate_id
                ]
                with self.assertRaises(contract.GateContractError) as raised:
                    contract.parse_public_gate_contract(candidate)
                self.assertEqual("ci-gate-changed-root-rules", raised.exception.code)

        duplicate = json.loads(json.dumps(baseline))
        duplicate["public_gate"]["changed_root_rules"].append(
            {
                "prefixes": [
                    duplicate["public_gate"]["changed_root_rules"][0]["prefixes"][0]
                ],
                "root_gate_ids": ["ci.frontend-quality"],
            }
        )
        with self.assertRaises(contract.GateContractError) as raised:
            contract.parse_public_gate_contract(duplicate)
        self.assertEqual("ci-gate-changed-root-rules", raised.exception.code)

    def test_public_validator_records_fail_closed_on_ownership_and_argv_drift(
        self,
    ) -> None:
        baseline = contract.load_contract_document(ROOT)
        cases: list[tuple[str, dict[str, object], str]] = []

        missing = json.loads(json.dumps(baseline))
        del missing["public_gate"]["validators"]
        cases.append(("missing-validators", missing, "ci-gate-public-contract"))

        duplicate = json.loads(json.dumps(baseline))
        duplicate["public_gate"]["validators"][1]["entrypoint"] = duplicate[
            "public_gate"
        ]["validators"][0]["entrypoint"]
        duplicate["public_gate"]["validators"][1]["argv"] = duplicate["public_gate"][
            "validators"
        ][0]["argv"]
        cases.append(("duplicate-invocation", duplicate, "ci-gate-public-validators"))

        contexts = json.loads(json.dumps(baseline))
        contexts["public_gate"]["validators"][0]["contexts"].reverse()
        cases.append(("context-order", contexts, "ci-gate-public-validators"))

        weakened = json.loads(json.dumps(baseline))
        links = next(
            row
            for row in weakened["public_gate"]["validators"]
            if row["entrypoint"] == "scripts/validation/check-document-links.py"
        )
        links["argv"] = ["--mode", "traceability"]
        cases.append(("weakened-capability", weakened, "ci-gate-validator-arguments"))

        for label, document, expected_code in cases:
            with self.subTest(label=label):
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.parse_public_gate_contract(document)
                self.assertEqual(expected_code, caught.exception.code)

    def test_public_validators_bind_registered_leaves_and_closed_conftest_modes(
        self,
    ) -> None:
        baseline = contract.load_contract_document(ROOT)
        cases: list[tuple[str, dict[str, object]]] = []

        wrong_path = json.loads(json.dumps(baseline))
        template = next(
            row
            for row in wrong_path["public_gate"]["validators"]
            if row["gate_id"] == "leaf.template-security-baseline"
        )
        template["entrypoint"] = "scripts/validation/check-secret-contract.py"
        cases.append(("row-path-does-not-match-leaf", wrong_path))

        both_all = json.loads(json.dumps(baseline))
        for owner in (
            both_all["gate_nodes"],
            both_all["public_gate"]["validators"],
        ):
            corpus = next(
                row for row in owner if row["gate_id"] == "leaf.conftest-policy"
            )
            corpus["argv"] = ["--mode", "all"]
        cases.append(("corpus-owner-cannot-register-all", both_all))

        swapped = json.loads(json.dumps(baseline))
        for owner in (
            swapped["gate_nodes"],
            swapped["public_gate"]["validators"],
        ):
            corpus = next(
                row for row in owner if row["gate_id"] == "leaf.conftest-policy"
            )
            verify = next(
                row for row in owner if row["gate_id"] == "leaf.conftest-policy-tests"
            )
            corpus["argv"], verify["argv"] = verify["argv"], corpus["argv"]
        cases.append(("conftest-modes-cannot-swap-owners", swapped))

        for label, document in cases:
            with self.subTest(label=label):
                with self.assertRaises(contract.GateContractError) as raised:
                    contract.parse_public_gate_contract(document)
                self.assertEqual("ci-gate-public-validators", raised.exception.code)

    def test_registered_unit_leaves_have_explicit_hosted_or_local_ownership(
        self,
    ) -> None:
        document = contract.load_contract_document(ROOT)
        public = contract.parse_public_gate_contract(document)
        registered_units = {
            node["gate_id"]
            for node in document["gate_nodes"]
            if node["kind"] == "leaf"
            and node.get("entrypoint") == "scripts/lib/gate/ci_gate_adapters.py"
            and node.get("argv", ())[:1] == ["run-unittest"]
        }
        registered_units.add("leaf.conftest-policy-tests")
        hosted_units = {
            "leaf.ci-gate-adapter-regressions",
            "leaf.ci-gate-contract-regressions",
            "leaf.ci-gate-runner-regressions",
            "leaf.compose-baseline-regressions",
            "leaf.ai-web-gate-regressions",
            "leaf.openbao-contract-regressions",
            "leaf.n8n-workflow-regressions",
            *contract.DOCUMENT_REGRESSION_GATE_IDS,
            "leaf.image-pin-regressions",
            "leaf.local-document-corpus-lifecycle-tests",
            "leaf.local-document-metadata-tests",
            "leaf.release-regressions",
            "leaf.repo-contracts-control-plane-regressions",
            "leaf.repository-integrity-regressions",
            "leaf.execution-environment-regressions",
            "leaf.supply-chain-fixture-policy",
            "leaf.wiki-contract-regressions",
            "leaf.workflow-contract-regressions",
        }
        self.assertEqual(hosted_units, set(contract.HOSTED_UNIT_GATE_IDS))
        self.assertLessEqual(hosted_units, registered_units)
        self.assertLessEqual(
            registered_units - hosted_units,
            set(public.local_only_gate_ids),
        )
        self.assertFalse(hosted_units & set(public.local_only_gate_ids))

    def test_manifest_reader_rejects_ambiguous_unbounded_and_nonregular_inputs(
        self,
    ) -> None:
        valid = b"schema_version: 1\nfiles: []\n"
        cases = (
            b"schema_version: 0\n" + valid,
            b"files: [{path: one, path: two}]\n",
            b"files: &a []\nother: *a\n",
            b"files: []\nother: " + b"[" * 65 + b"]" * 65,
            valid + b"#" * contract.MAX_MANIFEST_BYTES,
            valid + b"\xff",
        )
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            path = root / "manifest.yaml"
            for raw in cases:
                with self.subTest(raw=raw[:40]):
                    path.write_bytes(raw)
                    with self.assertRaises(contract.ManifestContractError):
                        contract.load_manifest_document(path)

            path.unlink()
            target = root / "source.yaml"
            target.write_bytes(valid)
            path.symlink_to(target)
            with self.subTest(boundary="file-symlink"):
                with self.assertRaises(contract.ManifestContractError):
                    contract.load_manifest_document(path)
            path.unlink()
            path.mkdir()
            with self.subTest(boundary="directory"):
                with self.assertRaises(contract.ManifestContractError):
                    contract.load_manifest_document(path)

    def test_manifest_reader_rejects_ancestor_symlink_and_fifo_swap(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "source"
            source.mkdir()
            path = source / "manifest.yaml"
            path.write_text("files: []\n", encoding="utf-8")
            alias = root / "alias"
            alias.symlink_to(source, target_is_directory=True)
            with self.subTest(boundary="ancestor-symlink"):
                with self.assertRaises(contract.ManifestContractError):
                    contract.load_manifest_document(alias / "manifest.yaml")

            real_open = os.open
            swapped = False

            def swap_before_open(name, flags, *args, **kwargs):
                nonlocal swapped
                if str(name) == path.name and not swapped:
                    swapped = True
                    path.unlink()
                    os.mkfifo(path)
                    self.assertTrue(flags & os.O_NONBLOCK)
                return real_open(name, flags, *args, **kwargs)

            with mock.patch.object(contract.os, "open", side_effect=swap_before_open):
                with self.assertRaises(contract.ManifestContractError):
                    contract.load_manifest_document(path)


LOCAL_AGGREGATE_CHILDREN = contract._LOCAL_AGGREGATE_CHILDREN


def leaf(gate_id: str, suite_key: str) -> contract.GateNode:
    return contract.GateNode(
        gate_id=gate_id,
        kind=contract.GateKind.LEAF,
        suite_key=suite_key,
        entrypoint=pathlib.PurePosixPath("scripts/validation/check-document-links.py"),
        argv=(),
        cwd=pathlib.PurePosixPath("."),
        allowed_env_keys=(),
        timeout_minutes=10,
        opaque=True,
        children=(),
        rule_owner="docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary",
    )


def aggregate(gate_id: str, children: tuple[str, ...]) -> contract.GateNode:
    return contract.GateNode(
        gate_id=gate_id,
        kind=contract.GateKind.AGGREGATE,
        suite_key=None,
        entrypoint=None,
        argv=(),
        cwd=None,
        allowed_env_keys=(),
        timeout_minutes=None,
        opaque=False,
        children=children,
    )


def complete_registry() -> contract.GateRegistry:
    return contract.parse_gate_registry(
        contract.load_contract_document(ROOT),
        ".github/workflow-contract.yml",
    )


def registry(
    *,
    nodes: tuple[contract.GateNode, ...] | None = None,
    public_roots: tuple[str, ...] | None = None,
) -> contract.GateRegistry:
    default = complete_registry()
    return contract.GateRegistry(
        nodes=nodes if nodes is not None else default.nodes,
        public_roots=(
            public_roots if public_roots is not None else default.public_roots
        ),
    )


class CiGateContractTests(unittest.TestCase):
    def assert_codes(
        self,
        findings: tuple[contract.GateFinding, ...],
        *codes: str,
    ) -> None:
        self.assertEqual(set(codes), {finding.code for finding in findings})

    def test_opsflow_smtp_gate_order_and_setup_dependencies_are_closed(self) -> None:
        children = (
            "setup.opsflow-smtp-node-dependencies",
            "leaf.opsflow-smtp-npm-production-audit",
            "leaf.opsflow-smtp-node-coverage",
            "leaf.opsflow-smtp-package",
        )
        self.assertEqual(
            children,
            contract._REQUIRED_ACTIVE_AGGREGATE_CHILDREN[
                "ci.opsflow-smtp-node-package"
            ],
        )
        self.assertIn(
            "ci.opsflow-smtp-node-package",
            contract._OPTIONAL_CHANGED_ROOT_GATE_IDS,
        )
        for consumer in children[1:]:
            self.assertIn(
                "setup.opsflow-smtp-node-dependencies",
                contract._SETUP_PREREQUISITES[consumer],
            )
        self.assertEqual(
            (
                "setup.opsflow-smtp-node-dependencies",
                "leaf.opsflow-smtp-node-coverage",
            ),
            contract._SETUP_PREREQUISITES["leaf.opsflow-smtp-package"],
        )

        current = complete_registry()
        reordered = tuple(
            dataclasses.replace(
                node,
                children=(
                    children[0],
                    children[3],
                    children[1],
                    children[2],
                ),
            )
            if node.gate_id == "ci.opsflow-smtp-node-package"
            else node
            for node in current.nodes
        )
        findings = contract.validate_gate_registry(
            ROOT,
            registry(nodes=reordered),
        )
        self.assertIn(
            "ci-gate-active-aggregate-order",
            {finding.code for finding in findings},
        )

    def test_operations_catalog_is_an_exact_path_bound_document_leaf(
        self,
    ) -> None:
        registry = contract.parse_gate_registry(
            contract.load_contract_document(ROOT),
            ".github/workflow-contract.yml",
        )
        nodes = {node.gate_id: node for node in registry.nodes}
        leaf = nodes["leaf.operations-catalog"]
        self.assertEqual(
            pathlib.PurePosixPath("scripts/validation/check-operations-catalog.py"),
            leaf.entrypoint,
        )
        self.assertEqual((), leaf.argv)
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        lifecycle_roots = next(
            route.root_gate_ids
            for route in public.suites
            if route.name == "document-lifecycle"
        )
        operations_roots = next(
            route.root_gate_ids for route in public.suites if route.name == "operations"
        )
        self.assertIn(leaf.gate_id, lifecycle_roots)
        self.assertNotIn(leaf.gate_id, operations_roots)

    def test_schema_v2_contract_is_strict_json_and_duplicate_safe(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            contract_path = root / ".github/workflow-contract.yml"
            contract_path.parent.mkdir()
            cases = (
                (
                    '{"schema_version":2,"schema_version":2,"gate_nodes":[]}',
                    "ci-gate-json-duplicate-key",
                ),
                (
                    "schema_version: 2\ngate_nodes: []\n",
                    "ci-gate-json-invalid",
                ),
                (
                    '{"schema_version":1,"gate_nodes":[]}',
                    "ci-gate-schema-version",
                ),
            )
            for source, expected_code in cases:
                with self.subTest(expected_code=expected_code):
                    contract_path.write_text(source, encoding="utf-8")
                    with self.assertRaises(contract.GateContractError) as caught:
                        contract.load_contract_document(root)
                    self.assertEqual(expected_code, caught.exception.code)

            unknown = {
                "schema_version": 2,
                "gate_nodes": [],
                "unknown": [],
            }
            with self.assertRaises(contract.GateContractError) as caught:
                contract.parse_gate_registry(
                    unknown,
                    ".github/workflow-contract.yml",
                )
            self.assertEqual("ci-gate-document-fields", caught.exception.code)

            float_schema = {
                "schema_version": 2.0,
                "gate_nodes": [],
            }
            with self.subTest(boundary="float-schema"):
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.parse_gate_registry(
                        float_schema,
                        ".github/workflow-contract.yml",
                    )
                self.assertEqual(
                    "ci-gate-schema-version",
                    caught.exception.code,
                )

            contract_path.write_text(
                '{"schema_version":2,"gate_nodes":'
                + "[" * 1500
                + "0"
                + "]" * 1500
                + "}",
                encoding="utf-8",
            )
            with self.subTest(boundary="deep-json"):
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.load_contract_document(root)
                self.assertEqual(
                    "ci-gate-json-invalid",
                    caught.exception.code,
                )

            over_limit = {
                "schema_version": 2,
                "gate_nodes": [
                    {
                        "gate_id": f"leaf.over-{index}",
                        "kind": "leaf",
                        "suite_key": f"over-{index}",
                        "guarantee": "none",
                        "rule_owner": (
                            "docs/00.workspace/04.quality/0002-quality-standards.md"
                            "#4-execution-boundary"
                        ),
                        "entrypoint": "scripts/check.py",
                        "argv": [],
                        "cwd": ".",
                        "allowed_env_keys": [],
                        "timeout_minutes": 10,
                        "opaque": True,
                    }
                    for index in range(2049)
                ],
            }
            with self.subTest(boundary="node-limit"):
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.parse_gate_registry(
                        over_limit,
                        ".github/workflow-contract.yml",
                    )
                self.assertEqual(
                    "ci-gate-node-limit",
                    caught.exception.code,
                )

    def test_gate_kind_fields_are_exact(self) -> None:
        valid_leaf = {
            "gate_id": "leaf.invalid",
            "kind": "leaf",
            "suite_key": "invalid",
            "guarantee": "none",
            "rule_owner": "docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary",
            "entrypoint": "scripts/check.py",
            "argv": [],
            "cwd": ".",
            "allowed_env_keys": [],
            "timeout_minutes": 10,
            "opaque": True,
        }
        invalid_nodes = (
            (
                {
                    "gate_id": "aggregate.invalid",
                    "kind": "aggregate",
                    "children": [],
                    "entrypoint": "scripts/check.py",
                },
                "ci-gate-kind-fields",
            ),
            (
                {**valid_leaf, "children": []},
                "ci-gate-kind-fields",
            ),
            (
                {
                    "gate_id": "setup.invalid",
                    "kind": "setup",
                    "suite_key": "invalid",
                    "entrypoint": "scripts/check.py",
                    "argv": [],
                    "cwd": ".",
                    "allowed_env_keys": [],
                    "timeout_minutes": 10,
                    "opaque": False,
                },
                "ci-gate-kind-fields",
            ),
            ({**valid_leaf, "argv": "not-an-array"}, "ci-gate-argv"),
            ({**valid_leaf, "cwd": "../outside"}, "ci-gate-cwd"),
            (
                {**valid_leaf, "allowed_env_keys": ["API_TOKEN"]},
                "ci-gate-env",
            ),
            ({**valid_leaf, "timeout_minutes": 1.5}, "ci-gate-timeout"),
            (
                {
                    **valid_leaf,
                    "profiles": ["ci"],
                },
                "ci-gate-kind-fields",
            ),
            ({**valid_leaf, "opaque": False}, "ci-gate-kind-fields"),
        )
        for invalid_node, expected_code in invalid_nodes:
            with self.subTest(kind=invalid_node["kind"]):
                document: dict[str, object] = {
                    "schema_version": 2,
                    "gate_nodes": [invalid_node],
                }
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.parse_gate_registry(
                        document,
                        ".github/workflow-contract.yml",
                    )
                self.assertEqual(
                    expected_code,
                    caught.exception.code,
                )
        self._assert_rejects_immutable_or_dangerous_execution_environment_keys()
        self._assert_canonical_registry_uses_exact_safe_environment_key_catalog()

    def test_gate_graph_rejects_cycles_missing_children_and_orphans(self) -> None:
        for mutation, expected_code in (
            ("cycle", "ci-gate-cycle"),
            ("missing-child", "ci-gate-child-missing"),
            ("orphan", "ci-gate-orphan"),
        ):
            with self.subTest(mutation=mutation):
                if mutation == "cycle":
                    candidate = registry()
                    nodes = tuple(
                        aggregate(
                            node.gate_id,
                            (*node.children, "local.workflow-harness"),
                        )
                        if node.gate_id == "local.workflow-harness"
                        else node
                        for node in candidate.nodes
                    )
                elif mutation == "missing-child":
                    candidate = registry()
                    nodes = tuple(
                        aggregate(node.gate_id, ("leaf.missing",))
                        if node.gate_id == "local.workflow-harness"
                        else node
                        for node in candidate.nodes
                    )
                else:
                    candidate = registry()
                    nodes = (*candidate.nodes, leaf("leaf.orphan", "orphan"))
                findings = contract.validate_gate_registry(
                    ROOT,
                    registry(nodes=nodes),
                )
                self.assertEqual(
                    {finding.code for finding in findings},
                    {expected_code},
                )

        depth = 1500
        deep_nodes = (
            *tuple(
                aggregate(
                    f"aggregate.deep-{index}",
                    (
                        f"aggregate.deep-{index + 1}"
                        if index + 1 < depth
                        else "leaf.deep",
                    ),
                )
                for index in range(depth)
            ),
            leaf("leaf.deep", "deep"),
        )
        deep_registry = contract.GateRegistry(
            deep_nodes,
            ("aggregate.deep-0",),
        )
        with self.subTest(boundary="deep-iterative-expansion"):
            self.assertEqual(
                ("leaf.deep",),
                contract.expand_public_gate_ids(
                    deep_registry,
                    ("aggregate.deep-0",),
                ),
            )

        candidate = complete_registry()
        over_limit_nodes = tuple(
            dataclasses.replace(
                node,
                children=("leaf.docs-traceability",) * 8193,
            )
            if node.gate_id == "ci.docs-traceability"
            else node
            for node in candidate.nodes
        )
        with self.subTest(boundary="edge-limit"):
            self.assert_codes(
                contract.validate_gate_registry(
                    ROOT,
                    dataclasses.replace(candidate, nodes=over_limit_nodes),
                ),
                "ci-gate-edge-limit",
            )

    def test_suite_keys_and_required_owners_are_unique(self) -> None:
        candidate = registry()
        duplicate_suite_nodes = tuple(
            leaf(node.gate_id, "docs-traceability")
            if node.gate_id == "leaf.operations-catalog"
            else node
            for node in candidate.nodes
        )
        findings = contract.validate_gate_registry(
            ROOT,
            registry(nodes=duplicate_suite_nodes),
        )
        self.assert_codes(findings, "ci-gate-suite-duplicate")

    def test_public_routes_require_setup_before_frontend_consumers(self) -> None:
        candidate = complete_registry()
        cases = (
            (
                "frontend-reversed",
                "ci.frontend-quality",
                lambda children: tuple(reversed(children)),
                "ci-gate-setup-prerequisite",
            ),
            (
                "frontend-missing",
                "ci.frontend-quality",
                lambda children: tuple(
                    child
                    for child in children
                    if child != "setup.frontend-node-dependencies"
                ),
                "ci-gate-active-aggregate-child",
            ),
            (
                "storybook-playwright-before-npm-ci",
                "ci.storybook-coverage",
                lambda children: (
                    "setup.storybook-playwright",
                    "setup.frontend-node-dependencies",
                    "leaf.storybook-coverage",
                ),
                "ci-gate-setup-prerequisite",
            ),
            (
                "storybook-late-playwright",
                "ci.storybook-coverage",
                lambda children: (
                    "setup.frontend-node-dependencies",
                    "leaf.storybook-coverage",
                    "setup.storybook-playwright",
                ),
                "ci-gate-setup-prerequisite",
            ),
        )
        for label, root_gate_id, mutate, expected_code in cases:
            with self.subTest(case=label):
                nodes = tuple(
                    dataclasses.replace(node, children=mutate(node.children))
                    if node.gate_id == root_gate_id
                    else node
                    for node in candidate.nodes
                )
                mutated = dataclasses.replace(candidate, nodes=nodes)
                self.assert_codes(
                    contract.validate_gate_registry(ROOT, mutated),
                    expected_code,
                )
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.expand_public_gate_ids(mutated, (root_gate_id,))
                self.assertEqual(
                    expected_code,
                    caught.exception.code,
                )

    def test_active_aggregates_retain_every_mandatory_child(self) -> None:
        candidate = complete_registry()
        for (
            aggregate,
            required_children,
        ) in contract._REQUIRED_ACTIVE_AGGREGATE_CHILDREN.items():
            for missing_child in required_children:
                with self.subTest(
                    aggregate=aggregate,
                    missing_child=missing_child,
                ):
                    nodes = tuple(
                        dataclasses.replace(
                            node,
                            children=tuple(
                                child
                                for child in node.children
                                if child != missing_child
                            ),
                        )
                        if node.gate_id == aggregate
                        else node
                        for node in candidate.nodes
                    )
                    mutated = dataclasses.replace(candidate, nodes=nodes)
                    self.assert_codes(
                        contract.validate_gate_registry(ROOT, mutated),
                        "ci-gate-active-aggregate-child",
                    )
                    with self.assertRaises(contract.GateContractError) as caught:
                        contract.expand_public_gate_ids(mutated, (aggregate,))
                    self.assertEqual(
                        "ci-gate-active-aggregate-child",
                        caught.exception.code,
                    )
        for missing_root in contract._REQUIRED_ACTIVE_AGGREGATE_CHILDREN:
            with self.subTest(missing_root=missing_root):
                mutated = dataclasses.replace(
                    candidate,
                    nodes=tuple(
                        node for node in candidate.nodes if node.gate_id != missing_root
                    ),
                    public_roots=tuple(
                        root for root in candidate.public_roots if root != missing_root
                    ),
                )
                self.assert_codes(
                    contract.validate_gate_registry(ROOT, mutated),
                    "ci-gate-active-aggregate-root",
                )

    def test_public_roots_are_the_only_graph_reachability_authority(self) -> None:
        candidate = complete_registry()
        reachable = contract._expanded_all_ids(
            {node.gate_id: node for node in candidate.nodes},
            candidate.public_roots,
        )
        self.assertEqual(
            {node.gate_id for node in candidate.nodes},
            set(reachable),
        )
        self.assertEqual((), contract.validate_gate_registry(ROOT, candidate))
        self.assertEqual((), contract.expand_public_gate_ids(candidate, ()))
        for roots in (
            (candidate.public_roots[0], candidate.public_roots[0]),
            ("leaf.docs-traceability",),
        ):
            with self.subTest(boundary="public-root-admission", roots=roots):
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.expand_public_gate_ids(candidate, roots)
                self.assertEqual("ci-gate-public-roots", caught.exception.code)

        with self.subTest(boundary="hostile-git-environment"):
            with mock.patch.dict(
                os.environ,
                {
                    "GIT_DIR": "/hostile/repository",
                    "GIT_INDEX_FILE": "/hostile/index",
                    "GIT_CONFIG_GLOBAL": "/hostile/config",
                },
            ):
                self.assertEqual(
                    (),
                    contract.validate_gate_registry(ROOT, candidate),
                )

        observed: list[tuple[list[str], dict[str, object]]] = []

        def fake_git(
            arguments: list[str],
            **kwargs: object,
        ) -> subprocess.CompletedProcess[bytes]:
            observed.append((arguments, kwargs))
            return subprocess.CompletedProcess(arguments, 0)

        with self.subTest(boundary="git-command-contract"):
            with mock.patch.object(
                contract.subprocess,
                "run",
                side_effect=fake_git,
            ):
                self.assertEqual(
                    (),
                    contract.validate_gate_registry(ROOT, candidate),
                )
            self.assertTrue(observed)
            for arguments, kwargs in observed:
                self.assertEqual(
                    [
                        "git",
                        "--literal-pathspecs",
                        "ls-files",
                        "--error-unmatch",
                        "--",
                    ],
                    arguments[:-1],
                )
                self.assertEqual(ROOT, kwargs["cwd"])
                self.assertEqual(5, kwargs["timeout"])
                environment = kwargs["env"]
                self.assertIsInstance(environment, dict)
                self.assertFalse(
                    {"GIT_DIR", "GIT_INDEX_FILE"} & set(environment),
                )
                self.assertEqual("/dev/null", environment["GIT_CONFIG_GLOBAL"])
                self.assertEqual("1", environment["GIT_CONFIG_NOSYSTEM"])

        with self.subTest(boundary="git-timeout"):
            with mock.patch.object(
                contract.subprocess,
                "run",
                side_effect=subprocess.TimeoutExpired(["git"], 5),
            ):
                findings = contract.validate_gate_registry(ROOT, candidate)
            self.assert_codes(findings, "ci-gate-entrypoint-invalid")

    def test_local_aggregate_children_preserve_registered_order(self) -> None:
        candidate = complete_registry()
        wrong_local_children = tuple(
            dataclasses.replace(
                node,
                children=tuple(reversed(node.children)),
            )
            if node.gate_id == "local.workflow-harness"
            else node
            for node in candidate.nodes
        )
        with self.subTest(boundary="local-aggregate-children"):
            self.assert_codes(
                contract.validate_gate_registry(
                    ROOT,
                    dataclasses.replace(
                        candidate,
                        nodes=wrong_local_children,
                    ),
                ),
                "ci-gate-local-aggregate-children",
            )

    def test_local_aggregates_reject_a_removed_child(self) -> None:
        candidate = complete_registry()
        for aggregate, children in contract._LOCAL_AGGREGATE_CHILDREN.items():
            for missing_child in children:
                with self.subTest(aggregate=aggregate, missing_child=missing_child):
                    nodes = tuple(
                        dataclasses.replace(
                            node,
                            children=tuple(
                                child
                                for child in node.children
                                if child != missing_child
                            ),
                        )
                        if node.gate_id == aggregate
                        else node
                        for node in candidate.nodes
                    )
                    codes = {
                        finding.code
                        for finding in contract.validate_gate_registry(
                            ROOT, dataclasses.replace(candidate, nodes=nodes)
                        )
                    }
                    # The dropped leaf is either orphaned or breaks the pinned
                    # children; both reject the unique guarantee's removal.
                    self.assertTrue(
                        codes & {"ci-gate-orphan", "ci-gate-local-aggregate-children"},
                        codes,
                    )

    def test_contract_reader_rejects_symlink_noncanonical_and_oversized_inputs(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = pathlib.Path(temporary)
            real_root = base / "repo"
            contract_path = real_root / ".github/workflow-contract.yml"
            contract_path.parent.mkdir(parents=True)
            valid = {
                "schema_version": 2,
                "gate_nodes": [],
            }
            contract_path.write_text(json.dumps(valid), encoding="utf-8")
            symlink_root = base / "repo-link"
            symlink_root.symlink_to(real_root, target_is_directory=True)
            with self.assertRaises(contract.GateContractError) as caught:
                contract.load_contract_document(symlink_root)
            self.assertEqual("ci-gate-path-noncanonical", caught.exception.code)

            github_directory = real_root / ".github"
            real_github_directory = real_root / ".github-real"
            github_directory.rename(real_github_directory)
            github_directory.symlink_to(
                real_github_directory.name,
                target_is_directory=True,
            )
            with self.subTest(boundary="symlink-parent"):
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.load_contract_document(real_root)
                self.assertEqual(
                    "ci-gate-parent-invalid",
                    caught.exception.code,
                )
            github_directory.unlink()
            real_github_directory.rename(github_directory)

            github_directory.rename(real_github_directory)
            github_directory.write_text("not a directory", encoding="utf-8")
            with self.subTest(boundary="nondirectory-parent"):
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.load_contract_document(real_root)
                self.assertEqual(
                    "ci-gate-parent-invalid",
                    caught.exception.code,
                )
            github_directory.unlink()
            real_github_directory.rename(github_directory)

            for error_number, expected_code in (
                (errno.ELOOP, "ci-gate-input-symlink"),
                (errno.ENOTDIR, "ci-gate-parent-invalid"),
                (errno.EACCES, "ci-gate-input-unreadable"),
            ):
                with self.subTest(open_errno=error_number):
                    with mock.patch.object(
                        contract.os,
                        "open",
                        side_effect=OSError(error_number, "sensitive"),
                    ):
                        with self.assertRaises(contract.GateContractError) as caught:
                            contract.load_contract_document(real_root)
                    self.assertEqual(expected_code, caught.exception.code)
                    self.assertNotIn("sensitive", str(caught.exception))

            with self.subTest(boundary="read-error"):
                with mock.patch.object(
                    contract.os,
                    "read",
                    side_effect=OSError(errno.EIO, "sensitive"),
                ):
                    with self.assertRaises(contract.GateContractError) as caught:
                        contract.load_contract_document(real_root)
                self.assertEqual(
                    "ci-gate-input-unreadable",
                    caught.exception.code,
                )
                self.assertNotIn("sensitive", str(caught.exception))

            contract_path.unlink()
            target = real_root / "contract.json"
            target.write_text(json.dumps(valid), encoding="utf-8")
            contract_path.symlink_to(target)
            with self.assertRaises(contract.GateContractError) as caught:
                contract.load_contract_document(real_root)
            self.assertEqual("ci-gate-input-symlink", caught.exception.code)

            contract_path.unlink()
            contract_path.write_bytes(b" " * (1024 * 1024 + 1))
            with self.assertRaises(contract.GateContractError) as caught:
                contract.load_contract_document(real_root)
            self.assertEqual("ci-gate-input-oversized", caught.exception.code)

            contract_path.write_bytes(b"\xff")
            with self.assertRaises(contract.GateContractError) as caught:
                contract.load_contract_document(real_root)
            self.assertEqual("ci-gate-input-non-utf8", caught.exception.code)

    def _assert_rejects_immutable_or_dangerous_execution_environment_keys(
        self,
    ) -> None:
        valid_leaf = {
            "gate_id": "leaf.safe",
            "kind": "leaf",
            "suite_key": "safe",
            "guarantee": "none",
            "rule_owner": "docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary",
            "entrypoint": "scripts/check.py",
            "argv": [],
            "cwd": ".",
            "allowed_env_keys": [],
            "timeout_minutes": 10,
            "opaque": True,
        }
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
            "GIT_CONFIG_COUNT",
        )
        for key in dangerous:
            with self.subTest(key=key):
                document: dict[str, object] = {
                    "schema_version": 2,
                    "gate_nodes": [
                        {
                            **valid_leaf,
                            "allowed_env_keys": [key],
                        }
                    ],
                }
                with self.assertRaises(contract.GateContractError) as caught:
                    contract.parse_gate_registry(
                        document,
                        ".github/workflow-contract.yml",
                    )
                self.assertEqual("ci-gate-env", caught.exception.code)

    def _assert_canonical_registry_uses_exact_safe_environment_key_catalog(
        self,
    ) -> None:
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document,
            ".github/workflow-contract.yml",
        )
        self.assertEqual(
            {
                "CI",
                "GITHUB_ACTIONS",
                "PR_BASE_SHA",
                "PR_HEAD_SHA",
                "TEMPLATE_GATE_BASE",
            },
            {key for node in registry.nodes for key in node.allowed_env_keys},
        )
        # The allowlist admits no key that no node declares.
        self.assertEqual(
            contract._ADMITTED_ENV_KEYS,
            frozenset(key for node in registry.nodes for key in node.allowed_env_keys),
        )


class DocumentGovernanceSelectionTests(unittest.TestCase):
    """Check document consumers, bounded fallbacks and explicit nonselection."""

    def test_unmapped_helper_and_mixed_global_change_keep_subsystem_regressions(
        self,
    ) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        groups = {
            "leaf.document-governance-structure-regressions",
            "leaf.document-governance-links-regressions",
            "leaf.document-governance-lifecycle-regressions",
            "leaf.document-governance-contract-regressions",
            "leaf.document-governance-operations-regressions",
        }
        for paths in (
            ("scripts/lib/document_governance/future_helper.py",),
            (
                "scripts/lib/document_governance/links.py",
                "docs/99.templates/registry.json",
            ),
        ):
            with self.subTest(paths=paths):
                suites = contract.select_public_suites(public, "changed", paths)
                roots = set(
                    contract.public_root_gate_ids(public, suites, changed_paths=paths)
                )
                self.assertLessEqual(groups, roots)

    def test_root_rule_exclusions_are_safe_and_owned(self) -> None:
        baseline = contract.load_contract_document(ROOT)
        for exclusions in (
            ["../outside"],
            ["/outside"],
            ["scripts/lib/document_governance/links.py"] * 2,
            ["unrelated/path.py"],
            ["scripts/lib/document_governance/unowned_helper.py"],
        ):
            with self.subTest(exclusions=exclusions):
                candidate = json.loads(json.dumps(baseline))
                rule = next(
                    item
                    for item in candidate["public_gate"]["changed_root_rules"]
                    if "scripts/lib/document_governance/" in item["prefixes"]
                )
                rule["exclude_prefixes"] = exclusions
                with self.assertRaises(contract.GateContractError):
                    contract.parse_public_gate_contract(candidate)

    def test_empty_diff_selects_no_suites_or_roots(self) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        suites = contract.select_public_suites(public, "changed", ())
        self.assertEqual((), suites)
        self.assertEqual(
            (), contract.public_root_gate_ids(public, suites, changed_paths=())
        )

    def test_link_change_selects_consumers_without_lifecycle_library_batch(
        self,
    ) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        paths = ("scripts/lib/document_governance/links.py",)
        suites = contract.select_public_suites(public, "changed", paths)
        roots = set(contract.public_root_gate_ids(public, suites, changed_paths=paths))
        self.assertIn("leaf.document-governance-links-regressions", roots)
        self.assertIn("leaf.local-document-metadata-tests", roots)
        self.assertNotIn("leaf.document-governance-lifecycle-regressions", roots)
        self.assertFalse({"leaf.p03-hermes", "leaf.p11-hermes"} & roots)

    def test_document_content_omits_hermes_but_hermes_changes_keep_their_gates(
        self,
    ) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        for path, expected in (
            ("docs/00.workspace/03.process/0006-sdlc.md", set()),
            ("scripts/validation/check-p03-hermes.py", {"leaf.p03-hermes"}),
            ("scripts/validation/check-p11-hermes.py", {"leaf.p11-hermes"}),
            (
                "infra/07-workflow/n8n/workloads/hermes-blog-ingestion/hermes-plugin/tools.py",
                {"leaf.p03-hermes", "leaf.p11-hermes"},
            ),
        ):
            with self.subTest(path=path):
                suites = contract.select_public_suites(public, "changed", (path,))
                roots = set(
                    contract.public_root_gate_ids(public, suites, changed_paths=(path,))
                )
                self.assertEqual(
                    expected, roots & {"leaf.p03-hermes", "leaf.p11-hermes"}
                )

    def test_registry_and_policy_only_diffs_select_document_governance(self) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        document_suites = {"document-contract", "document-graph", "document-lifecycle"}
        for path in (
            "docs/99.templates/registry.json",
            "docs/00.workspace/04.quality/0002-quality-standards.md",
        ):
            with self.subTest(path=path):
                selected = contract.select_public_suites(public, "changed", (path,))
                self.assertLessEqual(document_suites, set(selected))
                roots = contract.public_root_gate_ids(
                    public, selected, changed_paths=(path,)
                )
                self.assertIn("leaf.repo-document-metadata", roots)
                self.assertIn("ci.docs-traceability", roots)

    def test_a_workspace_policy_change_selects_the_agent_governance_contract(
        self,
    ) -> None:
        """The shared policies moved out of .agents/, so their route must follow."""
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        path = "docs/00.workspace/04.quality/0001-approval-boundaries.md"
        selected = contract.select_public_suites(public, "changed", (path,))
        self.assertIn("agent-governance", selected)
        roots = contract.public_root_gate_ids(public, selected, changed_paths=(path,))
        self.assertIn("leaf.local-agent-governance-contract", roots)


class GateCrosswalkTests(unittest.TestCase):
    @staticmethod
    def copy_core_contract(root: pathlib.Path) -> None:
        from scripts.lib.document_governance.common_document import (
            ADAPTER_PATH,
            CORE_PATH,
        )

        (root / CORE_PATH).parent.mkdir(parents=True)
        for path in (CORE_PATH, ADAPTER_PATH):
            (root / path).write_bytes((ROOT / path).read_bytes())

    """QA-C05: one producer per guarantee; a leaf with no aggregate parent is
    consumed by its suite root, so `consumers` may be empty but `suites` is not."""

    @classmethod
    def setUpClass(cls) -> None:
        document = contract.load_contract_document(ROOT)
        cls.registry = contract.parse_gate_registry(document, "contract")
        cls.public = contract.parse_public_gate_contract(document)
        cls.rows = contract.build_gate_crosswalk(cls.registry, cls.public, {})

    def test_every_leaf_is_reported_exactly_once(self) -> None:
        leaves = [
            node.gate_id
            for node in self.registry.nodes
            if node.kind is contract.GateKind.LEAF
        ]
        self.assertEqual(sorted(leaves), sorted(row.gate_id for row in self.rows))

    def test_rows_link_leaf_to_suite_entrypoint_and_consumer(self) -> None:
        by_id = {row.gate_id: row for row in self.rows}
        row = by_id["leaf.workflow-contract-regressions"]
        self.assertFalse(row.local_only)
        self.assertIn("repository-integrity", row.suites)
        self.assertIn("local.workflow-harness", row.consumers)
        self.assertIn("tests.lib.gate.test_github_workflow_contract", row.test_modules)
        self.assertEqual(
            "docs/00.workspace/03.process/0005-github-governance.md"
            "#4-github-actions-security-contract",
            row.owner,
        )
        self.assertEqual(
            set(self.public.local_only_gate_ids),
            {row.gate_id for row in self.rows if row.local_only},
        )

    def test_every_leaf_has_a_resolving_rule_owner(self) -> None:
        """R147-07 / H-W05-1: no leaf is UNOWNED and every anchor resolves."""
        self.assertEqual([], [r.gate_id for r in self.rows if r.owner == "UNOWNED"])
        self.assertEqual((), contract.validate_rule_owners(ROOT, self.registry))

    def test_common_envelope_preserves_exact_deep_rule_owner_anchor(self) -> None:
        from scripts.lib.document_governance.common_document import wrap_document

        document = ".agents/governance/fixture-policy.md"
        leaf = next(
            node for node in self.registry.nodes if node.gate_id == "leaf.zizmor"
        )
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.copy_core_contract(root)
            path = root / document
            path.parent.mkdir(parents=True)
            for level in (5, 6):
                source = (
                    "# Gate Policy\n\n"
                    + "#" * level
                    + " 4. Execution Boundary\n\nExact owner.\n"
                )
                for text in (source, wrap_document(source, kind="policy")):
                    with self.subTest(level=level, enveloped=text != source):
                        path.write_text(text, encoding="utf-8")
                        for anchor, expected in (
                            ("4-execution-boundary", ()),
                            ("4-execution-boundary-typo", ("ci-gate-rule-owner",)),
                        ):
                            node = dataclasses.replace(
                                leaf, rule_owner=f"{document}#{anchor}"
                            )
                            registry = dataclasses.replace(self.registry, nodes=(node,))
                            findings = contract.validate_rule_owners(root, registry)
                            self.assertEqual(
                                expected, tuple(item.code for item in findings)
                            )

    def test_malformed_common_envelope_cannot_supply_a_rule_owner(self) -> None:
        from scripts.lib.document_governance.common_document import wrap_document

        document = ".agents/governance/fixture-policy.md"
        text = wrap_document("# Gate Policy\n\n## Rules\n\nAn owner.\n", kind="policy")
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.copy_core_contract(root)
            path = root / document
            path.parent.mkdir(parents=True)
            path.write_text(text + "\n## Forged Ownership\n", encoding="utf-8")
            leaf = next(
                node for node in self.registry.nodes if node.gate_id == "leaf.zizmor"
            )
            registry = dataclasses.replace(
                self.registry,
                nodes=(
                    dataclasses.replace(
                        leaf, rule_owner=f"{document}#forged-ownership"
                    ),
                ),
            )
            findings = contract.validate_rule_owners(root, registry)
            self.assertEqual(
                ("ci-gate-rule-owner",), tuple(item.code for item in findings)
            )

    def test_only_actual_document_headings_can_supply_a_rule_owner(self) -> None:
        document = ".agents/governance/fixture-policy.md"
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.copy_core_contract(root)
            path = root / document
            path.parent.mkdir(parents=True)
            path.write_text(
                "---\nexample: |\n# Frontmatter Forgery\n---\n"
                "# Actual Policy\n\n## Actual Owner\n\n"
                "```markdown\n## Backtick Forgery\n```\n\n"
                "~~~\n## Tilde Forgery\n~~~\n\n"
                "<!--\n## Comment Forgery\n-->\n",
                encoding="utf-8",
            )
            self.assertEqual(
                frozenset({"actual-policy", "actual-owner"}),
                contract._heading_anchors(root, document),
            )

    def test_common_owner_validation_uses_the_callers_formal_contract(self) -> None:
        from scripts.lib.document_governance.common_document import (
            CORE_PATH,
            wrap_document,
        )

        document = ".agents/governance/fixture-policy.md"
        text = wrap_document(
            "# Gate Policy\n\n## Actual Owner\n\nOwner.\n", kind="policy"
        )
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.copy_core_contract(root)
            core_path = root / CORE_PATH
            core = json.loads(core_path.read_text(encoding="utf-8"))
            first = next(iter(core["headings"]))
            replacement = "Fixture Common Overview"
            core["headings"] = {
                replacement if title == first else title: children
                for title, children in core["headings"].items()
            }
            core_path.write_text(json.dumps(core), encoding="utf-8")
            path = root / document
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8")
            self.assertEqual(frozenset(), contract._heading_anchors(root, document))
            path.write_text(
                text.replace(f"## {first}\n", f"## {replacement}\n", 1),
                encoding="utf-8",
            )
            self.assertIn("actual-owner", contract._heading_anchors(root, document))

    def test_examples_do_not_hide_real_owners_or_create_common_headings(self) -> None:
        from scripts.lib.document_governance.common_document import wrap_document

        examples = (
            "<!--\n```markdown\n## Comment Example\n-->\n",
            "<!--\n~~~\n## Comment Example\n-->\n",
            "<div>\n## HTML Example\n</div>\n",
            '<div title="<!--">\n## HTML Example\n</div>\n',
            "<div title='<!--'>\n## HTML Example\n</div>\n",
            "<pre>\n## HTML Example\n</pre>\n",
            "<script>\n## HTML Example\n</script>\n",
            "<custom-tag title='literal'>\n## HTML Example\n</custom-tag>\n",
            "<?instruction\n## HTML Example\n?>\n",
            "<!DECLARATION\n## HTML Example\n>\n",
            "<![CDATA[\n## HTML Example\n]]>\n",
            "```markdown\n<!-- unclosed example comment\n```\n",
            "~~~\n<!-- unclosed example comment\n~~~\n",
            "```markdown <!--\n## Comment Example\n```\n",
            "~~~ <!--\n## Comment Example\n~~~\n",
            'A paragraph\n<span title="<!--">literal</span>\n',
            'A paragraph with <span title="<!--">literal</span>.\n',
            'A paragraph with <span\ntitle="<!--">literal</span>.\n',
            "A paragraph with <span\ntitle='<!--'>literal</span>.\n",
            'A paragraph with <span title=\n"<!--">literal</span>.\n',
            'A paragraph with <span title="first line\n<!--">literal</span>.\n',
            'A paragraph with <span title="<!--">literal</span>. <!--\n## Comment Example\n-->\n',
            'A paragraph with <span\ntitle="<!--">literal</span>. <!--\n## Comment Example\n-->\n',
        )
        document = ".agents/governance/fixture-policy.md"
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.copy_core_contract(root)
            path = root / document
            path.parent.mkdir(parents=True)
            for example in examples:
                with self.subTest(example=example):
                    text = wrap_document(
                        "# Gate Policy\n\n## Actual Owner\n\nOwner.\n", kind="policy"
                    )
                    # Insert a literal example without passing it through a
                    # payload decoder: it must never become a structural H2.
                    text = text.replace(
                        "#### Actual Owner\n", example + "\n#### Actual Owner\n"
                    )
                    path.write_text(text, encoding="utf-8")
                    anchors = contract._heading_anchors(root, document)
                    self.assertIn("actual-owner", anchors)
                    self.assertNotIn("comment-example", anchors)
                    self.assertNotIn("html-example", anchors)

    def test_malformed_attribute_runs_do_not_stall_or_hide_the_owner(self) -> None:
        program = """import pathlib, re, sys
sys.path.insert(0, sys.argv[1])
from scripts.lib.gate import ci_gate_contract as contract
from scripts.lib.document_governance.common_document import load_contract
bad = '<A\\t:=' + '!\\u00a0\\u00a0:=' * 24 + '!'
assert re.fullmatch(contract._OWNER_HTML_TAG, bad) is None
assert re.fullmatch(contract._OWNER_HTML_TAG, bad + '>') is not None
source = '# Policy\\n\\n' + bad + '\\n\\n## Actual Owner\\n\\nActual rule.\\n'
headings = contract._rule_owner_headings(source, load_contract(root=pathlib.Path(sys.argv[1])))
assert (2, 'Actual Owner') in headings
assert not {'yaml', 'markdown_it', 'jsonschema'} & sys.modules.keys()
"""
        result = subprocess.run(
            [sys.executable, "-ES", "-c", program, str(ROOT)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_html_attributes_keep_boolean_quoted_multiline_and_unicode_values(
        self,
    ) -> None:
        import re

        from markdown_it.common.html_re import HTML_OPEN_CLOSE_TAG_RE

        for text in (
            "<span>",
            "</span>",
            "<input disabled checked/>",
            "<span a=value b='quoted > value' c=\"line\n<!--\">",
            "<span a=foo\u00a0b=x>",
            "<span a=\u00a0>",
            "<span a=foo\u00a0\u00a0:=!>",
        ):
            with self.subTest(text=text):
                self.assertIsNotNone(HTML_OPEN_CLOSE_TAG_RE.fullmatch(text))
                self.assertIsNotNone(re.fullmatch(contract._OWNER_HTML_TAG, text))

    def test_promotion_readiness_is_reported_by_the_lifecycle_leaf(self) -> None:
        """H-W04-2: SDLC-PROMOTION reuses the lifecycle check's --readiness
        report; it only prints, so the leaf's exit semantics stay unchanged."""
        by_id = {row.gate_id: row for row in self.rows}
        self.assertEqual(
            ("--readiness",), by_id["leaf.local-document-corpus-lifecycle"].argv
        )
        validator = next(
            item
            for item in self.public.validators
            if item.gate_id == "leaf.local-document-corpus-lifecycle"
        )
        self.assertEqual(("--readiness",), validator.argv)

    def test_missing_or_malformed_rule_owner_is_rejected_at_parse(self) -> None:
        baseline = contract.load_contract_document(ROOT)
        for label, mutate in (
            ("missing", lambda node: node.pop("rule_owner")),
            ("empty", lambda node: node.update(rule_owner="")),
            ("not-a-string", lambda node: node.update(rule_owner=["x"])),
            ("no-anchor", lambda node: node.update(rule_owner="a/b.md")),
            (
                "outside-governance",
                lambda node: node.update(rule_owner="docs/x.md#a"),
            ),
            (
                "traversal",
                lambda node: node.update(rule_owner=".agents/governance/../x.md#a"),
            ),
        ):
            with self.subTest(label=label):
                candidate = json.loads(json.dumps(baseline))
                node = next(g for g in candidate["gate_nodes"] if g["kind"] == "leaf")
                mutate(node)
                with self.assertRaises(contract.GateContractError):
                    contract.parse_gate_registry(candidate, "contract")

    def test_unknown_rule_owner_document_or_anchor_is_rejected(self) -> None:
        for owner in (
            "docs/00.workspace/04.quality/0002-quality-standards.md#no-such-heading",
            ".agents/governance/no-such-policy.md#4-execution-boundary",
        ):
            with self.subTest(owner=owner):
                nodes = tuple(
                    dataclasses.replace(node, rule_owner=owner)
                    if node.gate_id == "leaf.zizmor"
                    else node
                    for node in self.registry.nodes
                )
                findings = contract.validate_rule_owners(
                    ROOT, dataclasses.replace(self.registry, nodes=nodes)
                )
                self.assertEqual(
                    [("ci-gate-rule-owner", "gate_nodes/leaf.zizmor")],
                    [(item.code, item.path) for item in findings],
                )

    def test_owner_comes_from_a_non_self_referential_authority(self) -> None:
        authorities = {
            "scripts/validation/check-document-links.py": "docs/99.templates/registry.json",
            "scripts/validation/check-github-workflow-contract.py": (
                ".github/workflow-contract.yml"
            ),
        }
        rows = {
            row.gate_id: row
            for row in contract.build_gate_crosswalk(
                self.registry, self.public, authorities
            )
        }
        bare = {
            node.gate_id: dataclasses.replace(node, rule_owner="")
            for node in self.registry.nodes
        }
        rows = {
            row.gate_id: row
            for row in contract.build_gate_crosswalk(
                dataclasses.replace(self.registry, nodes=tuple(bare.values())),
                self.public,
                authorities,
            )
        }
        self.assertEqual(
            "docs/99.templates/registry.json", rows["leaf.docs-traceability"].owner
        )
        self.assertEqual("UNOWNED", rows["leaf.workflow-contract"].owner)

    def test_security_and_deploy_leaves_are_never_reported_as_duplicates(self) -> None:
        by_id = {node.gate_id: node for node in self.registry.nodes}
        zizmor = by_id["leaf.zizmor"]
        docs = by_id["leaf.docs-traceability"]
        clones = (
            dataclasses.replace(
                zizmor, gate_id="leaf.aaa-zizmor-clone", guarantee="none"
            ),
            dataclasses.replace(docs, gate_id="leaf.docs-clone"),
        )
        registry = dataclasses.replace(
            self.registry, nodes=clones[:1] + self.registry.nodes + clones[1:]
        )
        rows = {
            row.gate_id: row
            for row in contract.build_gate_crosswalk(registry, self.public, {})
        }
        # The security leaf is the keeper even when an identical clone precedes it.
        self.assertEqual((), rows["leaf.zizmor"].duplicate_of)
        self.assertEqual("security", rows["leaf.zizmor"].unique_guarantee)
        self.assertEqual(("leaf.zizmor",), rows["leaf.aaa-zizmor-clone"].duplicate_of)
        self.assertEqual(
            ("leaf.docs-traceability",), rows["leaf.docs-clone"].duplicate_of
        )
        self.assertEqual((), rows["leaf.docs-traceability"].duplicate_of)
        for row in self.rows:
            if row.unique_guarantee:
                self.assertEqual((), row.duplicate_of, row.gate_id)

    def test_twin_requires_same_cwd_and_environment(self) -> None:
        docs = next(
            n for n in self.registry.nodes if n.gate_id == "leaf.docs-traceability"
        )
        variants = (
            dataclasses.replace(
                docs, gate_id="leaf.docs-cwd", cwd=pathlib.PurePosixPath("docs")
            ),
            dataclasses.replace(
                docs, gate_id="leaf.docs-env", allowed_env_keys=("CI",)
            ),
        )
        registry = dataclasses.replace(
            self.registry, nodes=self.registry.nodes + variants
        )
        for row in contract.build_gate_crosswalk(registry, self.public, {}):
            self.assertEqual((), row.duplicate_of, row.gate_id)

    def test_every_leaf_is_classified_and_changed_style_is_security(self) -> None:
        document = contract.load_contract_document(ROOT)
        leaves = [g for g in document["gate_nodes"] if g["kind"] == "leaf"]
        self.assertEqual(
            {"security", "deploy", "none"}, {g["guarantee"] for g in leaves}
        )
        by_id = {row.gate_id: row for row in self.rows}
        # The only gitleaks and hadolint producer (.pre-commit-config.yaml).
        self.assertEqual("security", by_id["leaf.changed-style"].unique_guarantee)
        self.assertEqual("deploy", by_id["leaf.compose-validation"].unique_guarantee)
        self.assertEqual("", by_id["leaf.docs-traceability"].unique_guarantee)
        for row in self.rows:
            self.assertTrue(row.suites or row.consumers, row.gate_id)

    def test_unclassified_or_unknown_guarantee_fails_closed(self) -> None:
        baseline = contract.load_contract_document(ROOT)
        for label, mutate, code in (
            ("missing", lambda node: node.pop("guarantee"), "ci-gate-kind-fields"),
            (
                "unknown",
                lambda node: node.update(guarantee="other"),
                "ci-gate-guarantee",
            ),
            (
                "not-a-string",
                lambda node: node.update(guarantee=["security"]),
                "ci-gate-guarantee",
            ),
        ):
            with self.subTest(label=label):
                candidate = json.loads(json.dumps(baseline))
                node = next(g for g in candidate["gate_nodes"] if g["kind"] == "leaf")
                mutate(node)
                with self.assertRaises(contract.GateContractError) as raised:
                    contract.parse_gate_registry(candidate, "contract")
                self.assertEqual(code, raised.exception.code)

    def test_grype_consuming_security_leaves_declare_the_security_db(self) -> None:
        """QA-C07: a leaf that uses Grype is keyed to the vulnerability DB."""
        declared = {
            node.gate_id for node in self.registry.nodes if node.security_db == "grype"
        }
        self.assertEqual(
            {
                "leaf.supply-chain-deterministic-policy",
                "leaf.supply-chain-fixture-policy",
            },
            declared,
        )
        self.assertEqual((), contract.validate_gate_registry(ROOT, self.registry))
        for node in self.registry.nodes:
            if node.gate_id not in declared:
                self.assertEqual("", node.security_db, node.gate_id)

    def test_undeclared_grype_consumer_fails_contract_validation(self) -> None:
        for gate_id in (
            "leaf.supply-chain-deterministic-policy",  # grype in the entrypoint
            "leaf.supply-chain-fixture-policy",  # grype in a test-module argument
        ):
            with self.subTest(gate_id=gate_id):
                nodes = tuple(
                    dataclasses.replace(node, security_db="")
                    if node.gate_id == gate_id
                    else node
                    for node in self.registry.nodes
                )
                findings = contract.validate_gate_registry(
                    ROOT, dataclasses.replace(self.registry, nodes=nodes)
                )
                self.assertEqual(
                    [("ci-gate-security-db", f"gate_nodes/{gate_id}")],
                    [(item.code, item.path) for item in findings],
                )

    def test_grype_detector_is_narrow_and_never_follows_links(self) -> None:
        marker = "# uses anchore/grype\n"
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            (root / "plain.py").write_text("# grype is only a word here\n")
            (root / "real.py").write_text(marker)
            (root / "link.py").symlink_to(root / "real.py")
            os.mkfifo(root / "pipe.py")
            (root / "huge.py").write_text(marker + "x" * 2_000_000)

            def node(name: str, *argv: str) -> contract.GateNode:
                return dataclasses.replace(
                    leaf("leaf.probe", "probe"),
                    entrypoint=pathlib.PurePosixPath(name),
                    argv=argv,
                )

            detect = contract._mentions_grype
            self.assertFalse(detect(root, node("plain.py"), True))
            self.assertTrue(detect(root, node("real.py"), True))
            self.assertFalse(detect(root, node("real.py"), False))
            self.assertFalse(detect(root, node("link.py"), True))
            self.assertFalse(detect(root, node("pipe.py"), True))
            self.assertFalse(detect(root, node("huge.py"), True))
            self.assertTrue(
                detect(root, node("plain.py", "tests.x.test_grype_db_seed"), True)
            )
            self.assertFalse(detect(root, node("plain.py", "grype"), True))

    def test_security_db_field_is_typed_and_leaf_only(self) -> None:
        baseline = contract.load_contract_document(ROOT)
        for label, kind, value in (
            ("unknown", "leaf", "trivy"),
            ("not-a-string", "leaf", ["grype"]),
            ("aggregate", "aggregate", "grype"),
        ):
            with self.subTest(label=label):
                candidate = json.loads(json.dumps(baseline))
                node = next(g for g in candidate["gate_nodes"] if g["kind"] == kind)
                node["security_db"] = value
                with self.assertRaises(contract.GateContractError) as raised:
                    contract.parse_gate_registry(candidate, "contract")
                self.assertIn(
                    raised.exception.code,
                    {"ci-gate-security-db", "ci-gate-kind-fields"},
                )

    def test_current_registry_has_no_duplicate_producers(self) -> None:
        self.assertEqual([], [r.gate_id for r in self.rows if r.duplicate_of])


if __name__ == "__main__":
    unittest.main()
