from __future__ import annotations

import dataclasses
import importlib
import importlib.util
import json
import pathlib
import re
import shutil
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[3]


def _requirements_module():
    module_name = "scripts.lib.document_governance.requirements"
    if importlib.util.find_spec(module_name) is None:
        raise AssertionError(f"missing production module: {module_name}")
    return importlib.import_module(module_name)


def _registry_module():
    return importlib.import_module("scripts.lib.document_governance.registry")


def _package_text(
    *,
    number: str = "0001",
    functional: str | None = None,
    non_functional: str | None = None,
) -> str:
    functional = functional or (
        f"- **REQ-{number}-FR-0001**: The package provides behavior one.\n"
        f"- **REQ-{number}-FR-0002**: The package provides behavior two.\n"
        f"- **REQ-{number}-FR-0003**: The package provides behavior three.\n"
        f"- **REQ-{number}-FR-0004**: The package provides behavior four."
    )
    quality = non_functional or "The fixture declares no quality requirement."
    return f"""---
title: Fixture Requirement Package
type: sdlc/requirement
layer: requirements
status: active
owner: "@buenhyden"
artifact_id: REQ-{number}
created: 2026-08-22
updated: 2026-08-22
---

# Fixture Requirement Package

## Overview

### Problem and Outcome

One bounded problem and goal.

### Stakeholders

The repository owner states and accepts the requirement.

## Scope

### In Scope

The fixture covers one bounded requirement package.

### Constraints and Exclusions

No constraint or exclusion applies to this fixture.

## Requirements

### Functional Requirements

{functional}

### Quality Requirements

{quality}

## Traceability

### Sources

- The fixture has no upstream source.

### Verification Links

- The declared requirements are independently verifiable.

Each condition is judged from the evidence of the Spec that cites it.

- Architecture and Spec links are added when their packages exist.
"""


class RequirementPackageTests(unittest.TestCase):
    def _write_package(
        self,
        directory: pathlib.Path,
        *,
        name: str = "0001-example.md",
        text: str | None = None,
    ) -> pathlib.Path:
        path = directory / name
        path.write_text(text or _package_text(), encoding="utf-8")
        return path

    def test_interface_refs_belong_to_existing_functional_or_quality_requirements(
        self,
    ) -> None:
        requirements = _requirements_module()
        references = (
            "docs/03.specs/0001-delivery/02.contracts/openapi.yaml#/paths/~1submit",
            "urn:interface:delivery.submit",
            "https://example.invalid/interfaces#submit",
        )
        text = _package_text().replace(
            'owner: "@buenhyden"',
            'owner: "@buenhyden"\ninterface_refs: '
            + json.dumps({"REQ-0001-FR-0001": list(references)}),
        )
        with tempfile.TemporaryDirectory() as directory:
            package = requirements.parse_requirement_package(
                self._write_package(pathlib.Path(directory), text=text)
            )
        self.assertEqual(references, package.items[0].interface_refs)
        self.assertEqual((), package.items[1].interface_refs)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            package.items[0].interface_refs = ()

    def test_interface_refs_reject_unknown_owners_and_unsafe_or_duplicate_values(
        self,
    ) -> None:
        requirements = _requirements_module()
        invalid = (
            None,
            [],
            {"REQ-0001-IF-0001": ["urn:interface:submit"]},
            {"REQ-0002-FR-0001": ["urn:interface:submit"]},
            {"REQ-0001-FR-9999": ["urn:interface:submit"]},
            {"REQ-0001-FR-0001": "urn:interface:submit"},
            {"REQ-0001-FR-0001": []},
            {"REQ-0001-FR-0001": [1]},
            {"REQ-0001-FR-0001": ["urn:interface:submit"] * 2},
            {"REQ-0001-FR-0001": ["../private.yaml"]},
            {"REQ-0001-FR-0001": ["%2e%2e/private.yaml"]},
            {"REQ-0001-FR-0001": ["file:///private.yaml"]},
            {"REQ-0001-FR-0001": ["javascript:run()"]},
            {"REQ-0001-FR-0001": ["https://user:pass@example.invalid/api"]},
            {"REQ-0001-FR-0001": ["https://example.invalid/api\nnext"]},
            {"REQ-0001-FR-0001": ["{{INTERFACE_REFERENCE}}"]},
        )
        with tempfile.TemporaryDirectory() as directory:
            for references in invalid:
                with self.subTest(references=references):
                    text = _package_text().replace(
                        'owner: "@buenhyden"',
                        'owner: "@buenhyden"\ninterface_refs: '
                        + json.dumps(references),
                    )
                    with self.assertRaisesRegex(
                        requirements.RequirementPackageError, "interface_refs"
                    ):
                        requirements.parse_requirement_package(
                            self._write_package(pathlib.Path(directory), text=text)
                        )

    def test_common_envelope_preserves_requirement_content_and_source_lines(
        self,
    ) -> None:
        from scripts.lib.document_governance.common_document import wrap_document

        requirements = _requirements_module()
        for text in (
            _package_text(),
            wrap_document(_package_text(), kind="requirement"),
        ):
            with self.subTest(enveloped="## 문서 개요" in text):
                with tempfile.TemporaryDirectory() as directory:
                    package = requirements.parse_requirement_package(
                        self._write_package(pathlib.Path(directory), text=text)
                    )
                self.assertEqual(4, len(package.items))
                for item in package.items:
                    self.assertIn(
                        item.identity, text.splitlines()[item.line_number - 1]
                    )

    def test_malformed_common_envelope_is_not_a_legacy_requirement(self) -> None:
        from scripts.lib.document_governance.common_document import wrap_document

        requirements = _requirements_module()
        text = wrap_document(_package_text(), kind="requirement").replace(
            "### 본문과 규칙", "### Broken payload", 1
        )
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(requirements.RequirementPackageError):
                requirements.parse_requirement_package(
                    self._write_package(pathlib.Path(directory), text=text)
                )

    def test_requirement_package_identity_is_owned_by_path(self) -> None:
        requirements = _requirements_module()
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(pathlib.Path(directory))
            package = requirements.parse_requirement_package(path)

        self.assertEqual("REQ-0001", package.artifact_id)
        self.assertEqual(("FR", "FR", "FR", "FR"), tuple(i.kind for i in package.items))
        self.assertTrue(
            all(item.identity.startswith("REQ-0001-") for item in package.items)
        )
        self.assertTrue(dataclasses.is_dataclass(package))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            package.artifact_id = "REQ-9999"

    def test_h3_requirement_sections_stop_before_the_following_h2(self) -> None:
        requirements = _requirements_module()
        registry = _registry_module()
        text = """## Requirements

### Functional Requirements

- **REQ-0001-FR-0001**: The package provides one behavior.

## Acceptance Criteria

- **REQ-0001-FR-9999**: This citation is not a requirement declaration.
"""

        self.assertEqual(
            ("REQ-0001-FR-0001",),
            tuple(item.identity for item in requirements._parse_items(text, "0001")),
        )
        trusted = registry._trusted_requirement_sections(text)
        self.assertEqual(1, len(trusted))
        self.assertNotIn("REQ-0001-FR-9999", trusted[0].group("body"))

        historical = """## Functional Requirements

### Detail

- **REQ-0001-FR-0002**: A nested historical declaration remains in scope.

## Acceptance Criteria

- **REQ-0001-FR-9999**: This citation remains outside the section.
"""
        self.assertEqual(
            ("REQ-0001-FR-0002",),
            tuple(
                item.identity for item in requirements._parse_items(historical, "0001")
            ),
        )
        trusted_historical = registry._trusted_requirement_sections(historical)
        self.assertEqual(1, len(trusted_historical))
        self.assertIn("REQ-0001-FR-0002", trusted_historical[0].group("body"))
        self.assertNotIn("REQ-0001-FR-9999", trusted_historical[0].group("body"))

        self.assertEqual(
            (),
            registry._trusted_requirement_sections(
                "## Quality Requirements\n\n- **REQ-0001-NFR-0001**: An H2 group.\n"
            ),
        )

        wrong_parent = """## Acceptance Criteria

### Functional Requirements

- **REQ-0001-FR-0003**: A declaration-shaped citation under the wrong parent.
"""
        self.assertEqual((), requirements._parse_items(wrong_parent, "0001"))
        self.assertEqual((), registry._trusted_requirement_sections(wrong_parent))

    def test_current_requirement_template_groups_are_all_parsed(self) -> None:
        requirements = _requirements_module()
        template = (
            ROOT
            / "docs/99.templates/02.templates/01.requirements/requirement-package.template.md"
        ).read_text(encoding="utf-8")
        filled = template.replace("REQ-####-FR-####", "REQ-0001-FR-0001").replace(
            "REQ-####-NFR-####", "REQ-0001-NFR-0002"
        )

        self.assertEqual(
            (
                "REQ-0001-FR-0001",
                "REQ-0001-NFR-0002",
            ),
            tuple(item.identity for item in requirements._parse_items(filled, "0001")),
        )

    def test_path_package_mismatch_fails_closed(self) -> None:
        requirements = _requirements_module()
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(
                pathlib.Path(directory),
                name="0002-example.md",
                text=_package_text(number="0001"),
            )
            with self.assertRaisesRegex(
                requirements.RequirementPackageError, "path.*REQ-0002"
            ):
                requirements.parse_requirement_package(path)

    def test_legacy_bare_and_malformed_declarations_fail_closed(self) -> None:
        requirements = _requirements_module()
        mutations = {
            "legacy-package": _package_text().replace(
                "REQ-0001-FR-0001", "PRD-0001-R0001", 1
            ),
            "bare-child": _package_text().replace("REQ-0001-FR-0001", "FR-0001", 1),
            "retired-interface": _package_text().replace(
                "REQ-0001-FR-0001", "interface-0001", 1
            ),
            "wrong-kind": _package_text().replace(
                "REQ-0001-FR-0001", "REQ-0001-NFR-0001", 1
            ),
            "malformed-list": _package_text().replace(
                "- **REQ-0001-FR-0001**:", "- REQ-0001-FR-0001:", 1
            ),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for label, text in mutations.items():
                with self.subTest(label=label):
                    path = self._write_package(root, text=text)
                    with self.assertRaises(requirements.RequirementPackageError):
                        requirements.parse_requirement_package(path)

    def test_parser_rejects_retired_interface_identifier_anywhere(self) -> None:
        requirements = _requirements_module()
        text = _package_text().replace(
            "- Architecture and Spec links are added when their packages exist.",
            "- Retired reference: interface-0001.",
            1,
        )
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(pathlib.Path(directory), text=text)
            with self.assertRaisesRegex(
                requirements.RequirementPackageError, "retired identity"
            ):
                requirements.parse_requirement_package(path)

    def test_duplicate_or_reused_child_identity_fails_closed(self) -> None:
        requirements = _requirements_module()
        duplicated = _package_text(
            functional=(
                "- **REQ-0001-FR-0001**: The package provides one behavior.\n"
                "- **REQ-0001-FR-0001**: The package repeats that behavior."
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(pathlib.Path(directory), text=duplicated)
            with self.assertRaisesRegex(
                requirements.RequirementPackageError, "duplicate|reused"
            ):
                requirements.parse_requirement_package(path)

    def test_requirements_table_ids_equal_the_declarations(self) -> None:
        requirements = _requirements_module()
        header = (
            "| Requirement ID | Statement | Rationale | Acceptance | Priority |\n"
            "| --- | --- | --- | --- | --- |\n"
        )
        declared = [f"REQ-0001-FR-000{number}" for number in range(1, 5)]
        cases = {
            "matching": (declared, None),
            "missing": (declared[:3], "REQ-0001-FR-0004"),
            "extra": ([*declared, "REQ-0001-FR-0005"], "REQ-0001-FR-0005"),
            "mistyped": ([*declared[:3], "REQ-0001-FR-0040"], "REQ-0001-FR-0040"),
            "repeated": ([*declared, declared[0]], "REQ-0001-FR-0001"),
        }
        with tempfile.TemporaryDirectory() as directory:
            for label, (rows, wrong) in cases.items():
                with self.subTest(case=label):
                    table = header + "".join(
                        f"| {identity} | S. | R. | A. | must |\n" for identity in rows
                    )
                    text = _package_text().replace(
                        "## Requirements\n\n", f"## Requirements\n\n{table}\n", 1
                    )
                    path = self._write_package(pathlib.Path(directory), text=text)
                    if wrong is None:
                        requirements.parse_requirement_package(path)
                        continue
                    with self.assertRaisesRegex(
                        requirements.RequirementPackageError,
                        f"requirements table.*{wrong}",
                    ):
                        requirements.parse_requirement_package(path)

    def test_a_column_aligned_requirements_table_is_still_checked(self) -> None:
        requirements = _requirements_module()
        table = (
            "|  Requirement ID  | Statement | Rationale | Acceptance | Priority |\n"
            "| ---------------- | --------- | --------- | ---------- | -------- |\n"
            + "".join(
                f"| REQ-0001-FR-000{number}   | S. | R. | A. | must |\n"
                for number in range(1, 4)
            )
        )
        text = _package_text().replace(
            "## Requirements\n\n", f"## Requirements\n\n{table}\n", 1
        )
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(pathlib.Path(directory), text=text)
            with self.assertRaisesRegex(
                requirements.RequirementPackageError,
                "requirements table.*REQ-0001-FR-0004",
            ):
                requirements.parse_requirement_package(path)

    def test_quality_requirements_are_parsed_as_nfr(self) -> None:
        requirements = _requirements_module()
        text = _package_text(
            non_functional=(
                "- **REQ-0001-NFR-0001 — Latency**: A response arrives within one "
                "second; measure: seconds on the local host."
            )
        )
        self.assertIn("### Quality Requirements\n", text)
        items = requirements._parse_items(text, "0001")
        self.assertEqual(
            ("FR", "FR", "FR", "FR", "NFR"), tuple(item.kind for item in items)
        )
        self.assertEqual("REQ-0001-NFR-0001", items[-1].identity)

    def test_retired_requirement_sections_fail_closed(self) -> None:
        requirements = _requirements_module()
        retired = {
            "interface": (
                "### Interface Requirements\n\n"
                "- **REQ-0001-IF-0002**: An interface item in a retired section.\n\n"
            ),
            "non-functional": (
                "### Non-functional Requirements\n\n"
                "- **REQ-0001-NFR-0001**: A quality item in a retired section.\n\n"
            ),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for label, section in retired.items():
                with self.subTest(section=label):
                    text = _package_text().replace(
                        "## Traceability\n",
                        section + "## Traceability\n",
                        1,
                    )
                    self.assertIn(section, text)
                    path = self._write_package(root, text=text)
                    with self.assertRaisesRegex(
                        requirements.RequirementPackageError, "not current"
                    ):
                        requirements.parse_requirement_package(path)

    def test_child_declarations_follow_registry_allocation_state(self) -> None:
        requirements = _requirements_module()
        mutations = {
            "above-high-water": _package_text().replace(
                "REQ-0001-FR-0004", "REQ-0001-FR-9999", 1
            ),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for label, text in mutations.items():
                with self.subTest(label=label):
                    path = self._write_package(root, text=text)
                    with self.assertRaisesRegex(
                        requirements.RequirementPackageError,
                        "allocation|high-water|reserved|issued",
                    ):
                        requirements.parse_requirement_package(path)

    def test_an_issued_interface_identity_fails_without_a_section(self) -> None:
        requirements = _requirements_module()
        registry = requirements.load_registry()
        requirement = registry.identity_spaces["requirement"]
        child_spaces = dict(requirement.child_spaces)
        interface = child_spaces["REQ-0001.IF"]
        child_spaces["REQ-0001.IF"] = dataclasses.replace(
            interface, current_issued=(1,), reserved_history=()
        )
        identity_spaces = dict(registry.identity_spaces)
        identity_spaces["requirement"] = dataclasses.replace(
            requirement, child_spaces=child_spaces
        )
        candidate = dataclasses.replace(registry, identity_spaces=identity_spaces)
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(pathlib.Path(directory))
            requirements.parse_requirement_package(path, registry=registry)
            with self.assertRaisesRegex(
                requirements.RequirementPackageError,
                "IF declarations do not match current_issued",
            ):
                requirements.parse_requirement_package(path, registry=candidate)

    def test_public_parser_requires_exact_current_issued_declarations(self) -> None:
        requirements = _requirements_module()
        source = ROOT / "docs/01.requirements/0001-gateway.md"
        original = source.read_text(encoding="utf-8")
        incomplete = original.replace(
            (
                "- **REQ-0001-FR-0004**: The gateway must offer a reusable single "
                "sign-on\n  access-control step, backed by the Auth tier, that a "
                "route can require.\n"
            ),
            "",
            1,
        )
        self.assertNotEqual(original, incomplete, "fixture declaration drifted")
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(pathlib.Path(directory), text=incomplete)
            with self.assertRaisesRegex(
                requirements.RequirementPackageError,
                "current_issued|declarations|allocation",
            ):
                requirements.parse_requirement_package(path)

    def test_document_and_registry_cannot_reintroduce_reserved_history(self) -> None:
        requirements = _requirements_module()
        source = ROOT / "docs/01.requirements/0003-security.md"
        reintroduced = source.read_text(encoding="utf-8").replace(
            "\n### Quality Requirements\n",
            (
                "\n| REQ-0003-FR-0005 | Reintroduced History | A retired "
                "number must remain unavailable. |\n\n"
                "### Quality Requirements\n"
            ),
            1,
        )
        registry = requirements.load_registry()
        requirement = registry.identity_spaces["requirement"]
        child_spaces = dict(requirement.child_spaces)
        allocation = child_spaces["REQ-0003.FR"]
        child_spaces["REQ-0003.FR"] = dataclasses.replace(
            allocation, current_issued=(*allocation.current_issued, 5)
        )
        identity_spaces = dict(registry.identity_spaces)
        identity_spaces["requirement"] = dataclasses.replace(
            requirement, child_spaces=child_spaces
        )
        paired_registry = dataclasses.replace(registry, identity_spaces=identity_spaces)
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            package_path = self._write_package(
                root, name="0003-security.md", text=reintroduced
            )
            with self.assertRaisesRegex(
                ValueError,
                "history|reserved|issued|allocation",
            ):
                requirements.parse_requirement_package(
                    package_path, registry=paired_registry
                )

    def test_honestly_new_id_requires_coherent_atomic_registry_advance(self) -> None:
        requirements = _requirements_module()
        baseline = _registry_module().load_trusted_requirement_allocation_baseline(":")
        raw_registry = json.loads(
            (ROOT / "docs/99.templates/registry.json").read_text(encoding="utf-8")
        )
        allocation = raw_registry["identity_spaces"]["requirement"]["child_spaces"][
            "REQ-0001.FR"
        ]
        allocation.update(
            {
                "high_water": 5,
                "next_number": 6,
                "current_issued": [1, 2, 3, 4, 5],
            }
        )
        advanced = _package_text(
            functional=(
                "- **REQ-0001-FR-0001**: The package provides behavior one.\n"
                "- **REQ-0001-FR-0002**: The package provides behavior two.\n"
                "- **REQ-0001-FR-0003**: The package provides behavior three.\n"
                "- **REQ-0001-FR-0004**: The package provides behavior four.\n"
                "- **REQ-0001-FR-0005**: The package provides newly allocated behavior."
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps(raw_registry), encoding="utf-8")
            registry = requirements.load_registry(
                registry_path,
                trusted_requirement_baseline=baseline,
                allow_requirement_allocation_transition=True,
            )
            package_path = self._write_package(root, text=advanced)

            package = requirements.parse_requirement_package(
                package_path,
                registry=registry,
                trusted_requirement_baseline=baseline,
                allow_requirement_allocation_transition=True,
            )

        self.assertEqual("REQ-0001-FR-0005", package.items[-1].identity)

    def test_coherent_reclassification_fails_public_parse_and_stage_load(self) -> None:
        requirements = _requirements_module()
        registry_module = _registry_module()
        baseline = registry_module.load_trusted_requirement_allocation_baseline(":")
        raw_registry = json.loads(
            (ROOT / "docs/99.templates/registry.json").read_text(encoding="utf-8")
        )
        allocation = raw_registry["identity_spaces"]["requirement"]["child_spaces"][
            "REQ-0003.FR"
        ]
        allocation["reserved_history"].remove(5)
        allocation["current_issued"].append(5)
        source = ROOT / "docs/01.requirements/0003-security.md"
        reintroduced = source.read_text(encoding="utf-8").replace(
            "\n### Quality Requirements\n",
            (
                "\n| REQ-0003-FR-0005 | Reintroduced History | A retired "
                "number must remain unavailable. |\n\n"
                "### Quality Requirements\n"
            ),
            1,
        )
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps(raw_registry), encoding="utf-8")
            candidate_registry = requirements.load_registry(registry_path)
            package_path = self._write_package(
                root, name="0003-security.md", text=reintroduced
            )
            with self.subTest(surface="public-parse"):
                with self.assertRaisesRegex(
                    ValueError, "history|reserved|baseline|transition"
                ):
                    requirements.parse_requirement_package(
                        package_path,
                        registry=candidate_registry,
                        trusted_requirement_baseline=baseline,
                        allow_requirement_allocation_transition=True,
                    )

            stage = root / "stage"
            stage.mkdir()
            for source_path in (ROOT / "docs/01.requirements").glob("*.md"):
                if source_path.name == "README.md":
                    continue
                shutil.copyfile(source_path, stage / source_path.name)
            (stage / "0003-security.md").write_text(reintroduced, encoding="utf-8")
            with self.subTest(surface="stage-load"):
                with self.assertRaisesRegex(
                    ValueError, "history|reserved|baseline|transition"
                ):
                    requirements.load_requirement_packages(
                        stage,
                        registry=candidate_registry,
                        trusted_requirement_baseline=baseline,
                        allow_requirement_allocation_transition=True,
                    )

    def test_candidate_allocation_transition_requires_trusted_baseline(self) -> None:
        requirements = _requirements_module()
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(pathlib.Path(directory))

            with self.assertRaisesRegex(ValueError, "trusted.*baseline"):
                requirements.parse_requirement_package(
                    path,
                    registry=requirements.load_registry(),
                    allow_requirement_allocation_transition=True,
                )

    def test_root_high_water_regression_fails_public_parse_and_stage_load(self) -> None:
        requirements = _requirements_module()
        registry_module = _registry_module()
        baseline = registry_module.load_trusted_requirement_allocation_baseline(":")
        registry = requirements.load_registry()
        requirement = registry.identity_spaces["requirement"]
        current = requirement.high_water
        regressed = dataclasses.replace(
            requirement, high_water=current - 1, next_number=current
        )
        identity_spaces = dict(registry.identity_spaces)
        identity_spaces["requirement"] = regressed
        candidate_registry = dataclasses.replace(
            registry, identity_spaces=identity_spaces
        )

        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            package_path = self._write_package(root)
            with self.subTest(surface="public-parse"):
                with self.assertRaisesRegex(ValueError, "package.*high-water|regress"):
                    requirements.parse_requirement_package(
                        package_path,
                        registry=candidate_registry,
                        trusted_requirement_baseline=baseline,
                        allow_requirement_allocation_transition=True,
                    )

            stage = root / "stage"
            stage.mkdir()
            for source_path in (ROOT / "docs/01.requirements").glob("*.md"):
                if source_path.name != "README.md":
                    shutil.copyfile(source_path, stage / source_path.name)
            with self.subTest(surface="stage-load"):
                with self.assertRaisesRegex(ValueError, "package.*high-water|regress"):
                    requirements.load_requirement_packages(
                        stage,
                        registry=candidate_registry,
                        trusted_requirement_baseline=baseline,
                        allow_requirement_allocation_transition=True,
                    )

            child_spaces = dict(requirement.child_spaces)
            for kind in ("FR", "NFR", "IF"):
                source_space = child_spaces[f"REQ-0001.{kind}"]
                child_spaces[f"REQ-{current + 1:04d}.{kind}"] = dataclasses.replace(
                    source_space, prefix=f"REQ-{current + 1:04d}-{kind}-"
                )
            advanced_requirement = dataclasses.replace(
                requirement,
                high_water=current + 1,
                next_number=current + 2,
                child_spaces=child_spaces,
            )
            identity_spaces["requirement"] = advanced_requirement
            advanced_registry = dataclasses.replace(
                registry, identity_spaces=dict(identity_spaces)
            )
            with self.subTest(surface="stage-missing-new-package"):
                with self.assertRaisesRegex(ValueError, "package.*coverage|missing"):
                    requirements.load_requirement_packages(
                        stage,
                        registry=advanced_registry,
                        trusted_requirement_baseline=baseline,
                        allow_requirement_allocation_transition=True,
                    )
            self._write_package(
                stage,
                name=f"{current + 1:04d}-new.md",
                text=_package_text(number=f"{current + 1:04d}"),
            )
            packages = requirements.load_requirement_packages(
                stage,
                registry=advanced_registry,
                trusted_requirement_baseline=baseline,
                allow_requirement_allocation_transition=True,
            )
            self.assertEqual(f"REQ-{current + 1:04d}", packages[-1].artifact_id)

    def test_parser_rejects_unbounded_non_utf8_and_symlink_inputs(self) -> None:
        requirements = _requirements_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            oversized = root / "0001-oversized.md"
            oversized.write_bytes(b"x" * (requirements.MAX_REQUIREMENT_BYTES + 1))
            invalid_utf8 = root / "0001-invalid.md"
            invalid_utf8.write_bytes(b"\xff")
            target = self._write_package(root, name="0001-target.md")
            linked = root / "0001-linked.md"
            linked.symlink_to(target)
            for label, path in (
                ("oversized", oversized),
                ("invalid-utf8", invalid_utf8),
                ("symlink", linked),
            ):
                with self.subTest(label=label):
                    with self.assertRaises(requirements.RequirementPackageError):
                        requirements.parse_requirement_package(path)

    def test_stage_rejects_executable_interface_payloads(self) -> None:
        requirements = _requirements_module()
        payloads = {
            "openapi.yaml": "openapi: 3.1.0\n",
            "schema.graphql": "type Query { health: String! }\n",
            "service.proto": 'syntax = "proto3";\n',
        }
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/01.requirements"
            stage.mkdir(parents=True)
            self._write_package(stage)
            for name, body in payloads.items():
                with self.subTest(name=name):
                    payload = stage / name
                    payload.write_text(body, encoding="utf-8")
                    with self.assertRaisesRegex(
                        requirements.RequirementPackageError,
                        "Stage 03|executable interface",
                    ):
                        requirements.load_requirement_packages(stage)
                    payload.unlink()

    def test_parser_rejects_embedded_executable_interface_families(self) -> None:
        requirements = _requirements_module()
        payloads = {
            "openapi-2-json": '```json\n{"swagger": "2.0", "paths": {}}\n```',
            "openapi-3-json": '```json\n{"openapi": "3.1.0", "paths": {}}\n```',
            "openapi-2-yaml-indented": '    swagger: "2.0"\n    paths: {}',
            "openapi-3-yaml-indented": "    openapi: 3.0.3\n    paths: {}",
            "openapi-3-yaml-comment": (
                "    openapi: 3.1.0 # trailing YAML comment\n    paths: {}"
            ),
            "openapi-3-yaml-flow": "{openapi: 3.1.0, paths: {}}",
            "openapi-3-json-escaped-key": (
                '```json\n{"\\u006fpenapi": "3.1.0", "paths": {}}\n```'
            ),
            "openapi-json-multiline-flow": (
                '```json\n{ "\\u006fpenapi"\n:\n"3.1.0", "paths": {} }\n```'
            ),
            "openapi-yaml-quoted-key-tag-anchor": (
                "```yaml\n{ 'openapi': !!str &oas\n  '3.1.0', paths: {} }\n```"
            ),
            "openapi-yaml-anchor-alias": (
                "```yaml\nversion: &oas 3.1.0\n{ openapi: *oas, paths: {} }\n```"
            ),
            "openapi-yaml-folded-block-scalar": (
                "```yaml\nopenapi: >-\n  3.1.0\npaths: {}\n```"
            ),
            "openapi-yaml-literal-block-scalar": (
                "```yaml\nopenapi: |-\n  3.1.0\npaths: {}\n```"
            ),
            "graphql-non-query": "```graphql\ntype Mutation { rotate: Boolean! }\n```",
            "graphql-schema-directive": (
                "```graphql\nschema @auth { mutation: Mutation }\n```"
            ),
            "graphql-extended-mutation-directive": (
                "```graphql\nextend type Mutation @auth { rotate: Boolean! }\n```"
            ),
            "graphql-subscription-directive": (
                "```graphql\ntype Subscription @auth { events: String! }\n```"
            ),
            "graphql-next-line-brace": (
                "```graphql\nextend type Mutation @auth\n{\n  rotate: Boolean!\n}\n```"
            ),
            "graphql-blank-multiline-directive": (
                "```graphql\nextend\n\n type\n Mutation\n"
                "@auth(\n role: ADMIN\n)\n\n{\n rotate: Boolean!\n}\n```"
            ),
            "graphql-schema-multiline-directive": (
                '```graphql\nschema\n@link(\n url: "urn:fixture"\n)\n\n'
                "{\n query: Query\n}\n```"
            ),
            "graphql-comments-and-nested-directive-input": (
                "```graphql\nextend # extension comment\n"
                "type # kind comment\nMutation\n"
                "@auth(rule: { any: [{ nested: true }] }, "
                'note: "parenthesis ( stays literal )")\n'
                "# brace comment\n{\n rotate: Boolean!\n}\n```"
            ),
            "proto2-indented": '    syntax = "proto2";\n    message Health {}',
            "proto3-indented": '    syntax = "proto3";\n    message Health {}',
            "proto2-implicit": (
                "```proto\nmessage Legacy {\n"
                "  required string name = 1;\n"
                "  optional int32 count = 2;\n}\n```"
            ),
            "proto2-implicit-one-line-service": (
                "```proto\nmessage Legacy { required string name = 1; } "
                "service LegacyApi { rpc Get (Legacy) returns (Legacy); }\n```"
            ),
            "proto-imported-type-service": (
                "```proto\nservice Health {\n rpc Check (\n"
                "  google.protobuf.Empty\n ) returns (\n"
                "  acme.v1.Health\n );\n}\n```"
            ),
            "proto-service-option-aggregate-before-rpc": (
                "```proto\nservice Health {\n"
                " option (google.api.default_host) = {\n"
                '  value: { nested: "fixture } literal" }\n };\n'
                " rpc Check (google.protobuf.Empty) "
                "returns (acme.v1.Health);\n}\n```"
            ),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for label, payload in payloads.items():
                with self.subTest(label=label):
                    path = self._write_package(
                        root, text=f"{_package_text()}\n{payload}\n"
                    )
                    with self.assertRaisesRegex(
                        requirements.RequirementPackageError,
                        "Stage 03|executable interface",
                    ):
                        requirements.parse_requirement_package(path)

    def test_executable_detector_does_not_reject_requirement_prose(self) -> None:
        requirements = _requirements_module()
        prose_examples = (
            "The service message should remain optional and versioned.",
            "A GraphQL type Mutation may be discussed without source braces.",
            "OpenAPI 3.1 compatibility is a product constraint, not a schema.",
            "A GraphQL type Mutation with an auth directive may place a brace later.",
            "An imported protobuf type may be used by an RPC in a future service.",
            "OpenAPI anchors and YAML tags are implementation details, not requirements.",
            "The invalid pair openapi: 2.0 is not an executable OpenAPI declaration.",
            "GraphQL comments and nested inputs are discussed without a declaration.",
            "A Proto service option may use an aggregate before an RPC is designed.",
        )
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for index, prose in enumerate(prose_examples):
                with self.subTest(prose=prose):
                    path = self._write_package(
                        root,
                        name=f"0001-prose-{index}.md",
                        text=f"{_package_text()}\n{prose}\n",
                    )
                    package = requirements.parse_requirement_package(path)
                    self.assertEqual("REQ-0001", package.artifact_id)

    def test_reader_rejects_valid_prefix_short_read(self) -> None:
        requirements = _requirements_module()
        registry = requirements.load_registry()
        valid_prefix = _package_text().encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(
                pathlib.Path(directory),
                text=_package_text() + "\ntrailing content that must be read\n",
            )
            with mock.patch.object(
                requirements.os, "read", side_effect=(valid_prefix, b"")
            ):
                with self.assertRaisesRegex(
                    requirements.RequirementPackageError,
                    "short read|changed while reading",
                ):
                    requirements.parse_requirement_package(path, registry=registry)

    def test_reader_rejects_concurrent_growth(self) -> None:
        requirements = _requirements_module()
        registry = requirements.load_registry()
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_package(pathlib.Path(directory))
            opened = path.stat()
            grown_values = list(opened)
            grown_values[6] += 1
            grown = type(opened)(grown_values)
            with mock.patch.object(
                requirements.os, "fstat", side_effect=(opened, grown)
            ):
                with self.assertRaisesRegex(
                    requirements.RequirementPackageError, "changed while reading"
                ):
                    requirements.parse_requirement_package(path, registry=registry)

    def test_live_and_reserved_packages_together_cover_the_canonical_run(
        self,
    ) -> None:
        """A retired Requirement leaves a gap the Registry reserves."""

        from scripts.lib.document_governance.registry import load_registry

        requirements = _requirements_module()
        stage = ROOT / "docs/01.requirements"
        packages = requirements.load_requirement_packages(stage)
        space = load_registry().identity_spaces["requirement"]
        retired = {f"REQ-{number:04d}" for number in space.reserved_history}
        live = {package.artifact_id for package in packages}

        self.assertEqual(
            {f"REQ-{number:04d}" for number in range(1, space.high_water + 1)},
            live | retired,
        )
        self.assertEqual(set(), live & retired)
        self.assertFalse(tuple(stage.glob("prd-*.md")))

    def test_an_unreserved_gap_fails_while_a_reserved_one_passes(self) -> None:
        from scripts.lib.document_governance.registry import load_registry

        requirements = _requirements_module()
        registry = load_registry()
        space = registry.identity_spaces["requirement"]
        with tempfile.TemporaryDirectory() as raw_root:
            copied_stage = pathlib.Path(raw_root) / "docs/01.requirements"
            shutil.copytree(ROOT / "docs/01.requirements", copied_stage)
            removed = sorted(copied_stage.glob("0001-*.md"))[0]
            removed.unlink()
            with self.assertRaises(requirements.RequirementPackageError):
                requirements.load_requirement_packages(copied_stage, registry=registry)
            reserved = dataclasses.replace(
                space, reserved_history=tuple(sorted({1, *space.reserved_history}))
            )
            spaces = dict(registry.identity_spaces)
            spaces["requirement"] = reserved
            requirements.load_requirement_packages(
                copied_stage,
                registry=dataclasses.replace(registry, identity_spaces=spaces),
            )

    def test_gaps_are_explained_only_by_the_checked_roots_registry(self) -> None:
        from scripts.lib.document_governance.registry import DEFAULT_REGISTRY

        requirements = _requirements_module()
        with tempfile.TemporaryDirectory() as raw_root:
            root = pathlib.Path(raw_root)
            stage = root / "docs/01.requirements"
            shutil.copytree(ROOT / "docs/01.requirements", stage)
            # Stage 01 is gapless; retiring a package that no other
            # package cites opens the gap this case needs.
            next(stage.glob("0013-*.md")).unlink()
            # No Registry of its own: the retired gap is unexplained.
            with self.assertRaises(requirements.RequirementPackageError):
                requirements.load_requirement_packages(stage)
            raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
            registry = root / "docs/99.templates/registry.json"
            registry.parent.mkdir(parents=True)
            registry.write_text(json.dumps(raw), encoding="utf-8")
            # A Registry that does not reserve the number leaves it unexplained.
            with self.assertRaises(requirements.RequirementPackageError):
                requirements.load_requirement_packages(stage)
            space = raw["identity_spaces"]["requirement"]
            space["reserved_history"] = sorted({*space["reserved_history"], 13})
            registry.write_text(json.dumps(raw), encoding="utf-8")
            requirements.load_requirement_packages(stage)

    def test_current_specs_reference_declared_requirement_child_ids(self) -> None:
        requirements = _requirements_module()
        packages = requirements.load_requirement_packages(ROOT / "docs/01.requirements")
        declared = {item.identity for package in packages for item in package.items}
        spec_packages = importlib.import_module(
            "scripts.lib.document_governance.spec_packages"
        ).load_spec_packages(ROOT / "docs/03.specs")
        consumers = tuple(
            ROOT / package.spec.path
            for package in spec_packages
            if package.spec.status == "active"
        )
        referenced = {
            identity
            for path in consumers
            for identity in re.findall(
                r"REQ-[0-9]{4}-(?:FR|NFR|IF)-[0-9]{4}",
                path.read_text(encoding="utf-8"),
            )
        }

        self.assertEqual([], sorted(referenced - declared))
        for path in consumers:
            self.assertFalse(
                requirements._contains_retired_requirement_reference(  # type: ignore[attr-defined]
                    path.read_text(encoding="utf-8")
                ),
                path,
            )

        retired_injections = (
            "prd-0001",
            "srs-0001",
            "ifr-0001",
            "interface-0001",
            "docs/01.requirements/prd-0001-example.md",
            "FR-0001",
            "NFR-0001",
            "IF-0001",
        )
        for injected in retired_injections:
            with self.subTest(injected=injected):
                self.assertTrue(
                    requirements._contains_retired_requirement_reference(  # type: ignore[attr-defined]
                        f"Current consumer accidentally references {injected}."
                    )
                )


if __name__ == "__main__":
    unittest.main()
