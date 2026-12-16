from __future__ import annotations

import json
import pathlib
import shutil
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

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

    def test_package_directories_images_urls_and_frontmatter_paths_are_classified(
        self,
    ) -> None:
        self.assertEqual(
            "REF-008",
            rd.decide("docs/03.specs/0205-z/spec.md", "docs/03.specs/0204-x", None),
        )
        self.assertEqual(
            "REF-008",
            rd.decide("docs/03.specs/0204-x/spec.md", "docs/03.specs/README.md", "x"),
        )
        self.assertIsNone(
            rd.decide(rd.STAGE_INDEX, "docs/03.specs/0204-x/spec.md", None)
        )
        self.assertEqual(
            "REF-008",
            rd.decide("docs/03.specs/AGENTS.md", "docs/03.specs/0204-x/spec.md", None),
        )
        self.assertEqual(
            "REF-005",
            rd.decide(
                "docs/05.operations/X-README.md", "docs/03.specs/README.md", None
            ),
        )
        text = (
            '![d](../02.architecture/x.png)\n<img src="../03.specs/0204-x/a.png">\n'
            "![r][shot]\n![shot]\n\n[shot]: ../03.specs/0204-x/b.png\n"
            "https://github.com/buenhyden/hy-home.docker/blob/main/docs/03.specs/0204-x/spec.md#a\n"
        )
        durable = node(
            "docs/05.operations/a.md", text, evidence="docs/03.specs/0204-x/spec.md"
        )
        found, _ = rd.references([durable], [])
        targets = {(t, a) for _, t, a, _ in found}
        self.assertEqual(
            {
                ("docs/02.architecture/x.png", None),
                ("docs/03.specs/0204-x/a.png", None),
                ("docs/03.specs/0204-x/b.png", None),
                ("docs/03.specs/0204-x/spec.md", "a"),
                ("docs/03.specs/0204-x/spec.md", None),
            },
            targets,
        )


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
        # A temporary root has no Git history: the base holds the same list.
        patcher = mock.patch.object(
            rd,
            "base_rows",
            side_effect=lambda root: json.loads(
                (root / rd.ADOPTION_PATH).read_text(encoding="utf-8")
            )["pending_disposition"],
        )
        patcher.start()
        self.addCleanup(patcher.stop)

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
        self.assertIn("source changed after listing", errors[0][2])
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
        policy = node(
            "docs/05.operations/02.policies/p.md", parent_ids=["PROD-AD-0001"]
        )
        description = node(
            "docs/02.architecture/01.descriptions/0001-a.md", artifact_id="PROD-AD-0001"
        )
        errors, _ = rd.evaluate(self.root, [policy, description], [], baseline=[])
        self.assertEqual(
            ["reference-direction-ref-001"], [code for _, code, _ in errors]
        )

    def test_the_list_only_shrinks_and_rows_end_at_p17(self) -> None:
        listed = self.row(self.cross, self.target)
        other = self.row(node("docs/03.specs/0206-w/spec.md"), self.target)
        self.adopt(rows=[listed, other])
        rd.load_adoption(self.root, [listed, other])  # unchanged against the base
        with self.assertRaises(rd.ReferenceContractError):
            rd.load_adoption(self.root, [listed])  # a row added after adoption
        rehashed = {**listed, "source_content_hash": rd.content_hash("new text")}
        self.adopt(rows=[rehashed])
        with self.assertRaises(rd.ReferenceContractError):
            rd.load_adoption(self.root, [listed])  # a row re-hashed after adoption
        for bad in ({**listed, "remove_at": "P18"}, {**listed, "owner": ""}):
            self.adopt(rows=[bad])
            with self.assertRaises(rd.ReferenceContractError):
                rd.load_adoption(self.root, [])
        # An adopted list that is empty at the base takes no new row (N1).
        self.adopt(rows=[listed])
        with self.assertRaises(rd.ReferenceContractError):
            rd.load_adoption(self.root, [])
        self.adopt(rows=[listed, dict(listed)])
        with self.assertRaises(rd.ReferenceContractError):
            rd.load_adoption(self.root, [])

    def test_an_ambiguous_artifact_id_fails(self) -> None:
        self.adopt()
        twins = [
            node("docs/05.operations/a.md", artifact_id="POL-0001"),
            node("docs/05.operations/b.md", artifact_id="POL-0001"),
        ]
        errors, _ = rd.evaluate(self.root, twins, [], baseline=[])
        self.assertEqual(["reference-ambiguous-id"], [code for _, code, _ in errors])

    def test_check_direction_reports_pending_with_its_own_severity(self) -> None:
        from scripts.lib.document_governance.links import check_direction

        self.adopt(rows=[self.row(self.cross, self.target)])
        graph = SimpleNamespace(
            repo_root=self.root,
            nodes=(self.cross,),
            links=(link(str(self.cross.path), self.target),),
            commonmark_links=(),
            selected_paths=None,
        )
        with mock.patch.object(
            rd, "base_rows", return_value=[self.row(self.cross, self.target)]
        ):
            findings = check_direction(graph)
        self.assertEqual(
            [("PENDING_DISPOSITION", "pending")],
            [(f.code, f.severity) for f in findings],
        )

    def test_an_invalid_binding_is_refused(self) -> None:
        (self.root / rd.ADOPTION_PATH).write_text(
            '{"contract_version": "1.0.0", "phase": "later"}'
        )
        with self.assertRaises(rd.ReferenceContractError):
            rd.load_adoption(self.root)


class BaseRefTests(unittest.TestCase):
    def test_the_hosted_gate_base_is_the_comparison_base(self) -> None:
        calls = []

        def git(root, *args):
            calls.append(args)

        env = {"TEMPLATE_GATE_BASE": "abc123"}
        with (
            mock.patch.dict(rd.os.environ, env),
            mock.patch.object(rd, "_git", side_effect=git),
        ):
            rd.os.environ.pop(rd.BASE_REF_ENV, None)
            self.assertIsNone(rd.base_rows(ROOT))
        self.assertEqual(("merge-base", "HEAD", "abc123"), calls[0])


class RepositoryTests(unittest.TestCase):
    def test_the_ci_route_exits_3_only_when_listed_references_remain(self) -> None:
        import subprocess
        import sys

        command = [
            sys.executable,
            "scripts/validation/check-document-links.py",
            "--mode",
            "direction",
        ]
        plain = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True, check=False
        )
        gated = subprocess.run(
            [*command, "--pending-exit-code", "3"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        pending = bool(rd.load_adoption(ROOT, check_base=False)["pending_disposition"])
        self.assertEqual(0, plain.returncode)
        self.assertEqual(3 if pending else 0, gated.returncode)
        self.assertNotIn("PASS: document link mode", gated.stdout if pending else "")

    def test_the_adopted_contract_is_the_shared_one_unchanged(self) -> None:
        adopted = json.loads((ROOT / rd.CONTRACT_PATH).read_text(encoding="utf-8"))
        self.assertEqual("1.0.0", adopted["version"])
        self.assertEqual("WORKSPACE-REFERENCE-POLICY", adopted["contract_id"])
        rows = rd.load_adoption(ROOT, check_base=False)["pending_disposition"]
        self.assertFalse(
            [r for r in rows if rd.source_class(r["source_path"]) == "durable"]
        )


class DurableReferenceDirectionTests(unittest.TestCase):
    """A02B check d: durable owners cite neither Stage 02 nor Stage 98 records."""

    ARCHIVED = "docs/98.archive/00.workspace/03.process/retired-flow.md"
    ARCHITECTURE = "docs/02.architecture/01.descriptions/0001-gateway-architecture.md"
    SOURCES = (
        "docs/00.workspace/03.process/0003-documentation-protocol.md",
        "docs/05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md",
        ".agents/governance/bootstrap.md",
    )

    def test_durable_sources_cannot_cite_architecture_or_archive(self) -> None:
        for source in self.SOURCES:
            for target in (self.ARCHITECTURE, self.ARCHIVED):
                with self.subTest(source=source, target=target):
                    self.assertEqual("REF-001", rd.decide(source, target, None))

    def test_archive_navigation_and_non_durable_sources_stay_allowed(self) -> None:
        self.assertIsNone(
            rd.decide("docs/00.workspace/README.md", "docs/98.archive/README.md", None)
        )
        self.assertIsNone(
            rd.decide("docs/90.references/01.research/README.md", self.ARCHIVED, None)
        )
        self.assertIsNone(rd.decide("docs/98.archive/README.md", self.ARCHIVED, None))

    def test_the_direction_gate_reports_an_archive_citation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            contracts = root / "docs/99.templates/01.contracts"
            contracts.mkdir(parents=True)
            shutil.copy(ROOT / rd.CONTRACT_PATH, contracts / "reference-contract.json")
            (root / rd.ADOPTION_PATH).write_text(
                json.dumps(
                    {
                        "contract_version": "1.0.0",
                        "phase": "precutover",
                        "pending_disposition": [],
                    }
                ),
                encoding="utf-8",
            )
            source = node(self.SOURCES[0], "cites the archive")
            errors, pending = rd.evaluate(
                root, [source], [link(self.SOURCES[0], self.ARCHIVED)], baseline=[]
            )
        self.assertEqual(
            ["reference-direction-ref-001"], [code for _, code, _ in errors]
        )
        self.assertEqual([], pending)


if __name__ == "__main__":
    unittest.main()
