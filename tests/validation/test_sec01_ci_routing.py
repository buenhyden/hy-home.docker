"""SEC01 source regressions must run in hosted candidate QA."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from scripts.lib.gate import ci_gate_contract as gate_contract

ROOT = Path(__file__).resolve().parents[2]
COMPOSE_LEAF = "leaf.compose-baseline-regressions"
OPENBAO_LEAF = "leaf.openbao-contract-regressions"
# Each module runs in exactly one of the two leaves.
OFFLINE = {
    "tests.lib.ops.test_openbao_issuance": OPENBAO_LEAF,
    "tests.lib.ops.test_openbao_issuance_trust": OPENBAO_LEAF,
    "tests.validation.test_openbao_candidate": OPENBAO_LEAF,
    "tests.validation.test_restic_offsite_artifact": COMPOSE_LEAF,
}
# A08: the version and ledger regressions run in the image pin leaf, which the
# same Compose route reaches and a digest-only update runs alone.
PIN = (
    "tests.validation.test_sec01_version_contract",
    "tests.validation.test_sec01_next_stable_candidates",
    "tests.validation.test_sec01_next_tool_candidates",
    "tests.lib.supply_chain.test_update_gates",
    "tests.validation.test_workflow_version_bundle",
)
PIN_NATIVE = (
    "tests.validation.test_workflow_version_bundle.WorkflowCandidateRehearsalTests",
)
PIN_OFFLINE_CLASSES = (
    "tests.validation.test_workflow_version_bundle.WorkflowVersionBundleTests",
)
OFFLINE_CLASSES = ("tests.validation.test_openbao_candidate.ExpiryRegression",)
NATIVE = {
    "tests.validation.test_openbao_candidate.CandidateNative": OPENBAO_LEAF,
    "tests.validation.test_restic_offsite_artifact.ArtifactRehearsalTests": (
        COMPOSE_LEAF
    ),
}


class Sec01RoutingTests(unittest.TestCase):
    def setUp(self):
        self.contract = json.loads((ROOT / ".github/workflow-contract.yml").read_text())
        self.nodes = {n["gate_id"]: n for n in self.contract["gate_nodes"]}

    def split(self, leaf):
        argv = self.nodes[leaf]["argv"]
        boundary = argv.index("--optional-runtime-skips")
        return argv[:boundary], argv[boundary + 1 : -1]

    def test_offline_security_version_and_issuance_regressions_are_required(self):
        argv = [
            arg
            for leaf in (COMPOSE_LEAF, OPENBAO_LEAF)
            for arg in self.nodes[leaf]["argv"]
        ]
        optional = self.split(COMPOSE_LEAF)[1] + self.split(OPENBAO_LEAF)[1]
        for module, leaf in OFFLINE.items():
            with self.subTest(module=module):
                self.assertEqual(1, argv.count(module))
                self.assertIn(module, self.split(leaf)[0])
                self.assertNotIn(module, optional)
        for selector in OFFLINE_CLASSES:
            with self.subTest(selector=selector):
                self.assertNotIn(selector, optional)
        pin = self.nodes["leaf.image-pin-regressions"]["argv"]
        pin_boundary = pin.index("--optional-runtime-skips")
        for module in PIN:
            with self.subTest(module=module):
                self.assertEqual(1, pin.count(module))
                self.assertNotIn(module, argv)
                self.assertIn(module, pin[:pin_boundary])
        for selector in PIN_OFFLINE_CLASSES:
            with self.subTest(selector=selector):
                self.assertNotIn(selector, pin)
        for selector in PIN_NATIVE:
            with self.subTest(selector=selector):
                self.assertEqual(1, pin.count(selector))
                self.assertIn(selector, pin[pin_boundary + 1 : -1])

    def test_native_classes_follow_their_required_modules(self):
        for selector, leaf in NATIVE.items():
            required, optional = self.split(leaf)
            with self.subTest(selector=selector):
                self.assertEqual(1, optional.count(selector))
                self.assertNotIn(selector, required)

    def test_required_modules_have_unique_canonical_skip_receipts(self):
        modules = (
            "tests.validation.test_openbao_candidate",
            "tests.validation.test_openbao_rehearsal",
            "tests.validation.test_workflow_version_bundle",
        )
        scopes = (
            "tests.validation.test_openbao_candidate.CandidateNative",
            "tests.validation.test_openbao_rehearsal.OpenBaoRehearsalTests",
            "tests.validation.test_workflow_version_bundle.WorkflowCandidateRehearsalTests",
        )
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/lib/gate/ci_gate_adapters.py"),
                "run-unittest",
                *modules,
                "--optional-runtime-skips",
                *scopes,
                "-v",
            ],
            cwd=ROOT,
            env={"PATH": os.environ["PATH"]},
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        self.assertEqual(0, result.returncode, result.stderr)

    def test_ledger_drift_gate_runs_once_in_the_hosted_compose_leaf(self):
        module = "tests.lib.supply_chain.test_update_gates"
        compose = self.nodes["leaf.image-pin-regressions"]["argv"]
        local_only = self.nodes["leaf.supply-chain-fixture-policy"]["argv"]
        self.assertEqual(1, compose.count(module))
        self.assertNotIn(module, local_only)

    def test_compose_only_change_selects_the_suite_running_the_ledger_gate(self):
        public = gate_contract.parse_public_gate_contract(
            gate_contract.load_contract_document(ROOT)
        )
        reached: dict[str, set[str]] = {}
        for route in public.suites:
            pending = list(route.root_gate_ids)
            seen: set[str] = set()
            while pending:
                gate_id = pending.pop()
                if gate_id not in seen:
                    seen.add(gate_id)
                    pending.extend(self.nodes[gate_id].get("children", ()))
            reached[route.name] = seen
        for path in (
            "docker-compose.yml",
            "infra/05-messaging/kafka/docker-compose.yml",
            "infra/08-ai/crawl4ai/docker-compose.yml",
        ):
            with self.subTest(path=path):
                suites = gate_contract.select_public_suites(public, "changed", (path,))
                for leaf in (
                    "leaf.compose-baseline-regressions",
                    "leaf.image-pin-regressions",
                ):
                    self.assertTrue(any(leaf in reached[name] for name in suites))

    def test_routing_regression_is_itself_required(self):
        argv = self.nodes["leaf.repository-integrity-regressions"]["argv"]
        self.assertIn("tests.validation.test_sec01_ci_routing", argv)
