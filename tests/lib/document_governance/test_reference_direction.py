from __future__ import annotations

import json
import pathlib
import shutil
import tempfile
import unittest
from types import SimpleNamespace

from scripts.lib.document_governance import reference_direction as rd

ROOT = pathlib.Path(__file__).resolve().parents[3]


def node(path: str, text: str = "body", **metadata: object) -> SimpleNamespace:
    return SimpleNamespace(
        path=pathlib.PurePosixPath(path), text=text, metadata=metadata
    )


def link(source: str, target: str, fragment: str | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        source=pathlib.PurePosixPath(source),
        target=pathlib.PurePosixPath(target),
        fragment=fragment,
        line=3,
        outside_repository=False,
    )


class DecideTests(unittest.TestCase):
    def test_durable_documents_never_reach_temporary_artifacts(self) -> None:
        for target in (
            "docs/02.architecture/01.descriptions/0001-gateway-architecture.md",
            "docs/03.specs/0204-x/spec.md",
            "docs/03.specs/0204-x/01.tasks/tsk-0001-y.md",
        ):
            self.assertEqual(
                "REF-001", rd.decide("docs/05.operations/a.md", target, None)
            )
        self.assertEqual("REF-003", rd.decide("README.md", "_workspace/x/y.md", None))

    def test_only_a_router_reaches_an_exact_stage_root_without_anchor(self) -> None:
        self.assertIsNone(rd.decide("docs/README.md", "docs/03.specs/README.md", None))
        self.assertEqual(
            "REF-005",
            rd.decide("docs/05.operations/r.md", "docs/03.specs/README.md", None),
        )
        self.assertEqual(
            "REF-001",
            rd.decide("docs/README.md", "docs/03.specs/README.md", "packages"),
        )

    def test_packages_and_bundles_keep_their_own_relations(self) -> None:
        own = "docs/03.specs/0204-x/spec.md"
        self.assertIsNone(rd.decide("docs/03.specs/0204-x/plan.md", own, None))
        self.assertIsNone(rd.decide(own, "docs/05.operations/a.md", None))
        self.assertEqual(
            "REF-008", rd.decide("docs/03.specs/0205-z/spec.md", own, None)
        )
        self.assertEqual(
            "REF-010",
            rd.decide(own, "docs/02.architecture/02.decisions/0001-a.md", None),
        )
        self.assertEqual(
            "REF-008",
            rd.decide("docs/02.architecture/02.decisions/0001-a.md", own, None),
        )
        self.assertIsNone(rd.decide("docs/03.specs/README.md", own, None))
        self.assertIsNone(rd.decide("tests/fixtures/a.md", own, None))


class EvaluateTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = pathlib.Path(directory.name)
        contracts = self.root / "docs/99.templates/01.contracts"
        contracts.mkdir(parents=True)
        shutil.copy(ROOT / rd.CONTRACT_PATH, contracts / "reference-contract.json")
        self.cross = node("docs/03.specs/0205-z/spec.md", "links 0204")
        self.target = "docs/03.specs/0204-x/spec.md"

    def adopt(self, phase: str = "precutover", rows: list | None = None) -> None:
        (self.root / rd.ADOPTION_PATH).write_text(
            json.dumps(
                {
                    "contract_version": "1.0.0",
                    "phase": phase,
                    "pending_disposition": rows or [],
                }
            ),
            encoding="utf-8",
        )

    def row(self, source: SimpleNamespace, target: str) -> dict:
        return {
            "source_path": str(source.path),
            "source_content_hash": rd.content_hash(source.text),
            "normalized_target": target,
            "anchor": "",
            "owner": "@owner",
            "disposition_authority": "test",
            "remove_at": "P17",
        }

    def test_unlisted_temporary_reference_fails(self) -> None:
        self.adopt()
        errors, pending = rd.evaluate(
            self.root, [self.cross], [link(str(self.cross.path), self.target)]
        )
        self.assertEqual(
            ["reference-direction-ref-008"], [code for _, code, _ in errors]
        )
        self.assertEqual([], pending)

    def test_listed_unchanged_reference_is_pending_not_pass(self) -> None:
        self.adopt(rows=[self.row(self.cross, self.target)])
        errors, pending = rd.evaluate(
            self.root, [self.cross], [link(str(self.cross.path), self.target)]
        )
        self.assertEqual([], errors)
        self.assertEqual(["PENDING_DISPOSITION"], [code for _, code, _ in pending])

    def test_changed_source_or_current_phase_turns_pending_into_failure(self) -> None:
        listed = self.row(self.cross, self.target)
        changed = node(str(self.cross.path), "edited text")
        self.adopt(rows=[listed])
        errors, _ = rd.evaluate(
            self.root, [changed], [link(str(changed.path), self.target)]
        )
        self.assertIn("listed but source changed", errors[0][2])
        self.adopt(phase="current", rows=[listed])
        errors, pending = rd.evaluate(
            self.root, [self.cross], [link(str(self.cross.path), self.target)]
        )
        self.assertEqual(1, len(errors))
        self.assertEqual([], pending)

    def test_a_durable_source_is_never_pending_and_stale_rows_fail(self) -> None:
        durable = node("docs/05.operations/a.md")
        self.adopt(
            rows=[
                self.row(durable, self.target),
                self.row(self.cross, "docs/03.specs/0204-x/plan.md"),
            ]
        )
        errors, pending = rd.evaluate(
            self.root, [durable], [link("docs/05.operations/a.md", self.target)]
        )
        codes = sorted(code for _, code, _ in errors)
        self.assertEqual(
            [
                "reference-direction-ref-001",
                "reference-pending-durable",
                "reference-pending-stale",
            ],
            codes,
        )
        self.assertEqual([], pending)

    def test_a_durable_parent_relation_into_architecture_fails(self) -> None:
        self.adopt()
        policy = node("docs/05.operations/02.policies/p.md", parent_ids=["AD-0001"])
        description = node(
            "docs/02.architecture/01.descriptions/0001-a.md", artifact_id="AD-0001"
        )
        errors, _ = rd.evaluate(self.root, [policy, description], [])
        self.assertEqual(
            ["reference-direction-ref-001"], [code for _, code, _ in errors]
        )

    def test_an_invalid_binding_is_refused(self) -> None:
        (self.root / rd.ADOPTION_PATH).write_text(
            '{"contract_version": "1.0.0", "phase": "later"}'
        )
        with self.assertRaises(rd.ReferenceContractError):
            rd.load_adoption(self.root)


class RepositoryTests(unittest.TestCase):
    def test_the_adopted_contract_is_the_shared_one_unchanged(self) -> None:
        adopted = json.loads((ROOT / rd.CONTRACT_PATH).read_text(encoding="utf-8"))
        self.assertEqual("1.0.0", adopted["version"])
        self.assertEqual("WORKSPACE-REFERENCE-POLICY", adopted["contract_id"])
        rows = rd.load_adoption(ROOT)["pending_disposition"]
        self.assertFalse(
            [r for r in rows if rd.source_class(r["source_path"]) == "durable"]
        )


if __name__ == "__main__":
    unittest.main()
