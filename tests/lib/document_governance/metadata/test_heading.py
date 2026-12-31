"""Heading and body-contract tests."""

from __future__ import annotations

import dataclasses
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from typing import ClassVar
from unittest.mock import patch

from jsonschema import Draft202012Validator

from scripts.lib.document_governance.common_document import (
    compact_payload,
    template_payload,
    wrap_document,
)
from scripts.lib.document_governance.frontmatter import parse_frontmatter_text
from scripts.lib.document_governance.metadata import heading as heading_module
from scripts.lib.document_governance.registry import classify_path
from tests.lib.document_governance._recorded import recorded_registry
from tests.lib.document_governance.metadata._support import (
    POLICY_TARGET_BODY,
    REQUIREMENT_TARGET_BODY,
    ROOT,
    body_with_headings,
    common_fixture_metadata,
    copy_registry_contract_fixture,
    current_profiles,
    git,
    metadata,
    run_checker,
)
from tests.lib.gate.subprocess_support import gate_root_pass_fds

# A Spec Package from lifecycle generation 8 follows the core Spec, Plan and
# Task forms; every tracked package keeps its recorded generation 7 form.
GENERATION_8_PATHS = {
    "spec": "docs/03.specs/0271-fixture/spec.md",
    "plan": "docs/03.specs/0271-fixture/plan.md",
    "design": "docs/03.specs/0271-fixture/design.md",
    "task": "docs/03.specs/0271-fixture/01.tasks/tsk-0001-fixture.md",
}


class CurrentBodyContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.profiles = current_profiles()

    def test_current_role_templates_use_r10_ordered_sections(self) -> None:
        expected = {
            "requirements-package": "Overview|Scope|Requirements|Traceability",
            "product-architecture-description": "설계 대상과 제품 경계|컴포넌트 및 데이터 흐름|배포·운영 토폴로지|지속 운영 문서 승격 계획",
            "product-architecture-decision": "개발 맥락과 제약|검토한 기술 대안|선택과 근거|운영 영향 및 이관 대상",
            "spec": "Overview|Scope|Behavior Contract|Acceptance Criteria",
            "plan": "Overview|Dependencies|Work Breakdown|Verification Plan|Promotion Map",
            "design": "Context and Boundaries|Structure|Runtime Behavior|Quality Scenarios|Decisions and Adoption",
            "task": "Scope|Execution Log|Verification Evidence|Acceptance Decision|Handoff",
            "guide": "Purpose|Prerequisites|Procedure|Troubleshooting",
            "policy": "Purpose and Scope|Rules|Enforcement|Ownership",
            "runbook": "Trigger and Scope|Preflight|Procedure|Verification|Escalation",
            "repository-readme": "Purpose|Getting Started|Repository Map|Support",
            "runtime-governance-readme": "Purpose|Getting Started|Repository Map|Support",
            "readme": "Responsibility|Current Contents|Usage",
            "documentation-readme": "Responsibility|Current Contents|Usage",
            "reference-category-readme": "Responsibility|Current Contents|Usage",
            "research": "Responsibility|Current Contents|Usage",
            "audit": "Responsibility|Current Contents|Usage",
            "data": "Responsibility|Current Contents|Usage",
            "incident-year-readme": "Responsibility|Current Contents|Usage",
            "governance-knowledge-index": "Responsibility|Current Contents|Usage",
            "governance-prompt-index": "Responsibility|Current Contents|Usage",
            "governance-provider-index": "Responsibility|Current Contents|Usage",
            "package-readme": "Service|Usage|Checks",
            "incident": "Impact|Response|Resolution",
            "postmortem": "Facts|Causes|Actions",
            "governance-policy": "Purpose and Scope|Rules|Enforcement|Ownership",
            "governance-hook-policy": "Purpose|Scope|Rules",
            "governance-skill": "Trigger|Procedure|Outputs|Verification",
            "folder-agent-guide": "Scope|Workflow|Boundaries|Verification",
        }
        registry = metadata.load_registry(ROOT / "docs/99.templates/registry.json")
        for profile_id, names in expected.items():
            with self.subTest(profile=profile_id):
                profile = registry.profiles[profile_id]
                headings = names.split("|")
                self.assertEqual(tuple(headings), profile["required_sections"])
                self.assertTrue(profile.get("ordered_sections"))
                self.assertTrue(profile.get("nonempty_sections"))
                if profile.get("template_id") is None:
                    continue
                source = template_payload(registry, profile["template_id"])
                shown = heading_module.extract_markdown_headings(source)[1]
                extra = [f"## {name}" for name in profile["optional_sections"]]
                self.assertEqual(
                    [f"## {name}" for name in headings],
                    [name for name in shown if name not in extra],
                )
                self.assertLessEqual(set(extra), set(shown))
                optional = profile.get("optional_subsections") or {}
                for parent, children in (
                    profile.get("required_subsections") or {}
                ).items():
                    block = source.split(f"\n## {parent}\n", 1)[1].split("\n## ", 1)[0]
                    found = [
                        line[4:]
                        for line in block.splitlines()
                        if line.startswith("### ")
                    ]
                    # Required H3s keep their order; an optional H3 may sit anywhere.
                    self.assertEqual(
                        list(children), [name for name in found if name in children]
                    )
                    self.assertEqual(
                        sorted([*children, *optional.get(parent, ())]), sorted(found)
                    )

    def test_current_role_accepts_nested_content_and_rejects_empty_sections(
        self,
    ) -> None:
        registry = metadata.load_registry(ROOT / "docs/99.templates/registry.json")
        profile = registry.profiles["spec"]
        subsections = profile.get("required_subsections") or {}
        valid = body_with_headings(
            *(
                heading
                for name in profile["required_sections"]
                for heading in (
                    f"## {name}",
                    *(f"### {child}" for child in subsections.get(name, ())),
                )
            )
        ).replace(
            "### Failure Behavior\n\nFixture content.",
            "### Failure Behavior\n\n#### Observable rejection\n\n"
            "Reject invalid input.",
        )
        record = self.requirement_record()
        self.assertEqual(
            [], heading_module._registered_section_findings(record, valid, profile)
        )
        for broken in (
            valid.replace("Reject invalid input.", ""),
            valid.replace("### In Scope\n\nFixture content.", "### In Scope"),
        ):
            with self.subTest(body=broken):
                self.assertIn(
                    "body-section-empty",
                    [
                        finding.code
                        for finding in heading_module._registered_section_findings(
                            record, broken, profile
                        )
                    ],
                )

    def requirement_record(self) -> object:
        return metadata.Record(
            pathlib.Path("docs/01.requirements/0001-body-fixture.md"),
            {
                **common_fixture_metadata(
                    self.profiles["_registry"], "requirements-package"
                ),
                "profile_id": "requirements-package",
                "artifact_id": "REQ-0001",
                "artifact_type": "requirements-package",
                "parent_ids": [],
                "created": "2026-08-01",
                "updated": "2026-08-01",
            },
            "requirements-package",
            frontmatter_present=True,
        )

    def introduced(
        self,
        current_body: str,
        base_body: str | None,
    ) -> list[object]:
        record = self.requirement_record()
        return metadata._introduced_body_findings(
            record,
            wrap_document(current_body, kind="requirement"),
            record if base_body is not None else None,
            wrap_document(base_body, kind="requirement")
            if base_body is not None
            else None,
            self.profiles,
        )

    def test_identical_body_deficit_multiset_is_preserved(self) -> None:
        body = REQUIREMENT_TARGET_BODY + "\n{{EXISTING_TOKEN}}\n"
        self.assertEqual([], self.introduced(body + "\nEditorial text.\n", body))

    def test_additional_body_token_is_blocked_without_value_leakage(self) -> None:
        base = REQUIREMENT_TARGET_BODY + "\n{{EXISTING_TOKEN}}\n"
        findings = self.introduced(base + "\n{{ADDITIONAL_TOKEN}}\n", base)
        self.assertEqual(
            ["template-body-token-in-target"], [item.code for item in findings]
        )
        rendered = "\n".join(item.message for item in findings)
        self.assertNotIn("EXISTING_TOKEN", rendered)
        self.assertNotIn("ADDITIONAL_TOKEN", rendered)

    def test_replaced_body_token_is_a_new_private_deficit(self) -> None:
        findings = self.introduced(
            REQUIREMENT_TARGET_BODY + "\n{{REPLACEMENT_TOKEN}}\n",
            REQUIREMENT_TARGET_BODY + "\n{{ORIGINAL_TOKEN}}\n",
        )
        self.assertEqual(
            ["template-body-token-in-target"], [item.code for item in findings]
        )
        rendered = "\n".join(item.message for item in findings)
        self.assertNotIn("ORIGINAL_TOKEN", rendered)
        self.assertNotIn("REPLACEMENT_TOKEN", rendered)

    def test_new_instruction_is_blocked_without_literal_echo(self) -> None:
        findings = self.introduced(
            REQUIREMENT_TARGET_BODY + "\n> Rules:\n",
            REQUIREMENT_TARGET_BODY,
        )
        self.assertEqual(
            ["template-instruction-in-target"], [item.code for item in findings]
        )
        self.assertNotIn("> Rules:", "\n".join(item.message for item in findings))

    def test_new_file_body_deficit_is_blocked(self) -> None:
        # A body still in the retired requirement form, which a new file
        # may not introduce.
        old_form = body_with_headings(
            "## Problem and Goals",
            "## Functional Requirements",
            "## Acceptance Criteria",
            "## Traceability",
        )
        findings = self.introduced(old_form + "\n{{NEW_FILE_TOKEN}}\n", None)
        self.assertEqual(
            [
                "body-heading-forbidden",
                "body-heading-missing",
                "body-subheading-missing",
                "table-missing",
                "template-body-token-in-target",
            ],
            [item.code for item in findings],
        )

    def test_current_operations_policy_preserves_its_own_body_baseline(self) -> None:
        record = metadata.Record(
            pathlib.Path(
                "docs/05.operations/02.policies/"
                "0001-common-optimizations-template-exceptions.md"
            ),
            {
                **common_fixture_metadata(self.profiles["_registry"], "policy"),
                "title": "Common Optimizations Template Exceptions",
                "type": "operation/policy",
                "layer": "operations",
                "status": "active",
                "owner": "@buenhyden",
                "artifact_id": "POL-0001",
                "parent_ids": [],
                "created": "2026-08-01",
                "updated": "2026-08-01",
            },
            "policy",
            frontmatter_present=True,
        )
        body = POLICY_TARGET_BODY + "\n> Rules:\n"
        self.assertEqual(
            [],
            metadata._introduced_body_findings(
                record,
                wrap_document(body + "\nEditorial text.\n", kind="policy"),
                record,
                wrap_document(body, kind="policy"),
                self.profiles,
            ),
        )

    def test_policy_optional_and_additional_fields_follow_the_registry(self) -> None:
        today = datetime.datetime.now(datetime.UTC).date()
        base = {
            **common_fixture_metadata(self.profiles["_registry"], "policy"),
            "title": "Common Optimizations Template Exceptions",
            "version": "1.0.0",
            "type": "operation/policy",
            "status": "active",
            "owner": "@buenhyden",
            "updated": today.isoformat(),
            "layer": "operations",
            "artifact_id": "POL-0001",
            "created": "2026-08-01",
        }
        review = (today + datetime.timedelta(days=30)).isoformat()

        def findings(extra: dict[str, object]) -> list[object]:
            record = metadata.Record(
                pathlib.Path(
                    "docs/05.operations/02.policies/"
                    "0001-common-optimizations-template-exceptions.md"
                ),
                {**base, **extra, "next_review_at": review},
                "policy",
                frontmatter_present=True,
            )
            return metadata.validate_record(
                record,
                self.profiles,
                metadata.build_manifest([record]),
            )

        self.assertEqual([], findings({"reviewed_at": "2026-08-02"}))
        self.assertIn(
            "type-inappropriate-key",
            {item.code for item in findings({"undeclared_key": "value"})},
        )

    def test_commonmark_code_hides_template_residue(self) -> None:
        cases = (
            "```markdown\n> Rules:\n{{FENCED_TOKEN}}\n```\n",
            "~~~markdown\n> Rules:\n{{FENCED_TOKEN}}\n~~~\n",
            "```markdown\n> Rules:\n{{FENCED_TOKEN}}\n",
            "Document `> Rules:` and `{{INLINE_TOKEN}}`.\n",
        )
        for example in cases:
            with self.subTest(example=example.splitlines()[0]):
                # An unclosed fence still hides its examples from the role
                # residue scanner, but it also hides the common footer and
                # therefore cannot be a conforming current outer document.
                unclosed = example == "```markdown\n> Rules:\n{{FENCED_TOKEN}}\n"
                self.assertNotIn(
                    "{{FENCED_TOKEN}}",
                    heading_module._authored_residue_scan_text(example),
                )
                self.assertEqual(
                    ["common-document-contract"] if unclosed else [],
                    [
                        finding.code
                        for finding in self.introduced(
                            REQUIREMENT_TARGET_BODY + "\n" + example,
                            REQUIREMENT_TARGET_BODY,
                        )
                    ],
                )

    def test_residue_outside_commonmark_code_is_blocked(self) -> None:
        body = (
            REQUIREMENT_TARGET_BODY
            + "\n```markdown\n{{FENCED_TOKEN}}\n```\n"
            + "Document `{{INLINE_TOKEN}}`.\n"
            + "{{OUTSIDE_TOKEN}}\n"
        )
        self.assertEqual(
            ["template-body-token-in-target"],
            [item.code for item in self.introduced(body, REQUIREMENT_TARGET_BODY)],
        )


class RegisteredSectionContractTests(unittest.TestCase):
    """Every profile that declares sections has them enforced.

    A profile that also registered a template used to be exempt from the
    Registry section check and was covered only by its template role, which
    runs on changed paths alone. Twenty-eight of the twenty-nine profiles
    declaring a section contract carry a `template_id`, so the contract was
    declared and never applied to the documents it governs.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.profiles = current_profiles()
        cls.registry = cls.profiles["_registry"]
        cls.representatives = cls._representative_paths()

    @classmethod
    def _representative_paths(cls) -> dict[str, pathlib.Path]:
        """Map each enforced profile to one tracked document that carries it."""

        tracked = subprocess.run(
            [
                "git",
                "ls-files",
                "docs",
                ".agents",
                "infra",
                "README.md",
                ".claude/README.md",
            ],
            capture_output=True,
            text=True,
            check=True,
            cwd=ROOT,
        ).stdout.split()
        found: dict[str, pathlib.Path] = {}
        for candidate in tracked:
            if not candidate.endswith(".md"):
                continue
            profile_id = classify_path(candidate, cls.registry)
            if profile_id is None or profile_id in found:
                continue
            profile = cls.registry.profiles.get(profile_id, {})
            if profile.get("required_sections") and not profile.get(
                "free_form_sections"
            ):
                found[profile_id] = pathlib.Path(candidate)
        # Stage 02 and the research, audit and data pack profiles may own no
        # current document; a path their Registry pattern classifies stands in
        # so their form is still checked.
        for profile_id, path in (
            (
                "product-architecture-description",
                "docs/02.architecture/01.descriptions/0901-fixture.md",
            ),
            (
                "product-architecture-decision",
                "docs/02.architecture/02.decisions/0901-fixture.md",
            ),
            ("research", "docs/90.references/01.research/0001-fixture/README.md"),
            (
                "research-member",
                "docs/90.references/01.research/0001-fixture/m0001-fixture.md",
            ),
            ("audit", "docs/90.references/02.audits/0001-fixture/README.md"),
            ("data", "docs/90.references/03.data/0001-fixture/README.md"),
        ):
            if profile_id not in found:
                assert classify_path(path, cls.registry) == profile_id, path
                found[profile_id] = pathlib.Path(path)
        # Tracked Spec Packages keep their recorded generation 7 form; the core
        # form the spec, plan and task profiles declare governs generation 8.
        for profile_id, path in GENERATION_8_PATHS.items():
            found[profile_id] = pathlib.Path(path)
        return found

    def _findings(
        self, profile_id: str, body: str, *, enveloped: bool = True
    ) -> list[str]:
        binding = self.registry.common["document_core"]["profile_bindings"][profile_id]
        record = metadata.Record(
            self.representatives[profile_id],
            common_fixture_metadata(
                self.registry, profile_id, path=self.representatives[profile_id]
            ),
            profile_id,
            frontmatter_present=True,
        )
        return [
            item.code
            for item in heading_module.validate_body_contract(
                record,
                wrap_document(body, kind=binding["kind"]) if enveloped else body,
                self.profiles,
                False,
            )
        ]

    def _with_core_tables(self, profile_id: str, body: str) -> str:
        """Add the header of each table a core-bound role always requires."""

        from scripts.lib.document_governance.template_definition import (
            template_definition,
        )

        for role_id, role in self.registry.template_roles.items():
            if profile_id not in role["profiles"] or not role.get("core_role"):
                continue
            spec = template_definition(self.registry, role_id)
            places = {}
            for h2 in spec["payload"]["headings"]:
                places[h2["section_id"]] = f"## {h2['title']}\n\n"
                for h3 in h2["children"]:
                    places[h3["section_id"]] = f"### {h3['title']}\n\n"
            for table in spec["tables"]:
                labels = [column["key"] for column in table["columns"]]
                header = "| " + " | ".join(labels) + " |"
                rule = "| " + " | ".join("---" for _ in labels) + " |"
                anchor = places[table["section"]] + "Fixture content."
                if anchor in body:
                    body = body.replace(anchor, f"{anchor}\n\n{header}\n{rule}", 1)
                else:
                    # A table the core places directly under an H2 whose
                    # fixture holds only H3 sections opens that H2.
                    heading = "\n" + places[table["section"]]
                    body = body.replace(heading, f"{heading}{header}\n{rule}\n\n", 1)
        return body

    def _conforming_body(self, profile_id: str) -> tuple[str, tuple[str, ...]]:
        required = tuple(
            self.registry.profiles[profile_id].get("required_sections", ())
        )
        if profile_id == "governance-vocabulary":
            return compact_payload(
                (ROOT / self.representatives[profile_id]).read_text(encoding="utf-8")
            ), required
        subsections = (
            self.registry.profiles[profile_id].get("required_subsections") or {}
        )
        body = (
            "# Fixture\n\n"
            + "\n\n".join(
                f"## {name}\n\n"
                + (
                    "\n\n".join(
                        f"### {child}\n\nFixture content."
                        for child in subsections[name]
                    )
                    if name in subsections
                    else "Fixture content."
                )
                for name in required
            )
            + "\n"
        )
        body = self._with_core_tables(profile_id, body)
        if self.registry.profiles[profile_id].get("language") == "ko":
            # A conforming body also reads in its declared language.
            body = body.replace("Fixture content.", "이 절은 예시 본문입니다.")
        return body, required

    def test_every_declaring_profile_accepts_its_own_contract(self) -> None:
        self.assertTrue(self.representatives, "no enforced profile has a document")
        for profile_id in sorted(self.representatives):
            with self.subTest(profile=profile_id):
                body, _ = self._conforming_body(profile_id)
                self.assertEqual([], self._findings(profile_id, body))

    def test_canonical_glossary_rejects_a_renamed_or_shadowed_common_term(self) -> None:
        profile = "governance-vocabulary"
        body, _ = self._conforming_body(profile)
        changes = (
            ("| TERM-KEEP | Keep |", "| TERM-KEEP | Retain |", "vocabulary-term-name"),
            (
                "## Local Extensions\n",
                "## Local Extensions\n\nTERM-ACCEPTANCE is narrowed here.\n",
                "vocabulary-local-shadow",
            ),
        )
        for previous, replacement, finding in changes:
            with self.subTest(finding=finding):
                modified = body.replace(previous, replacement, 1)
                self.assertNotEqual(body, modified)
                self.assertIn(finding, self._findings(profile, modified))

    def test_a_missing_required_section_is_reported(self) -> None:
        for profile_id in sorted(self.representatives):
            with self.subTest(profile=profile_id):
                _, required = self._conforming_body(profile_id)
                body = body_with_headings(*(f"## {name}" for name in required[:-1]))
                self.assertIn("body-heading-missing", self._findings(profile_id, body))

    def test_an_unregistered_section_is_reported(self) -> None:
        for profile_id in sorted(self.representatives):
            with self.subTest(profile=profile_id):
                body, _ = self._conforming_body(profile_id)
                body += "\n## Totally Unregistered Heading\n\nFixture content.\n"
                self.assertIn(
                    "body-heading-forbidden", self._findings(profile_id, body)
                )

    def test_a_moved_role_rejects_its_old_form(self) -> None:
        old_forms = {
            "requirements-package": (
                ("## Related Documents", "body-heading-forbidden"),
                ("## Acceptance Criteria", "body-heading-forbidden"),
                ("### Acceptance Conditions", "body-subheading-forbidden"),
                ("### Verification Method", "body-subheading-forbidden"),
                ("### Source and Constraints", "body-subheading-forbidden"),
                ("### Downstream Links", "body-subheading-forbidden"),
                ("### Non-functional Requirements", "body-subheading-forbidden"),
                ("### Interface Requirements", "body-subheading-forbidden"),
            ),
            "spec": (
                ("## Contracts", "body-heading-forbidden"),
                ("## Failure Conditions", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("## References", "body-heading-forbidden"),
                ("### Intent", "body-subheading-forbidden"),
                ("### Owning Requirements", "body-subheading-forbidden"),
            ),
            "plan": (
                ("## Scope", "body-heading-forbidden"),
                ("## Implementation Strategy", "body-heading-forbidden"),
                ("## Risks", "body-heading-forbidden"),
                ("## Risks and Recovery", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Goal and Boundary", "body-subheading-forbidden"),
                ("### Risks and Rollback", "body-subheading-forbidden"),
            ),
            "task": (
                ("## Overview", "body-heading-forbidden"),
                ("## Work Log", "body-heading-forbidden"),
                ("## Evidence", "body-heading-forbidden"),
                ("## Criterion Acceptance", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Execution Items", "body-subheading-forbidden"),
            ),
            # The retired architecture-description layout is rejected by
            # its successor profile; the H3 rules belonged to the retired one.
            "product-architecture-description": (
                ("## Scope", "body-heading-forbidden"),
                ("## Overview", "body-heading-forbidden"),
                ("## Context and Constraints", "body-heading-forbidden"),
                ("## Current Structure", "body-heading-forbidden"),
                ("## Interfaces", "body-heading-forbidden"),
                ("## Decisions", "body-heading-forbidden"),
                ("## Traceability", "body-heading-forbidden"),
                ("## Quality and Risks", "body-heading-forbidden"),
            ),
            "guide": (
                ("## Overview", "body-heading-forbidden"),
                ("## Usage", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("## Verification", "body-heading-forbidden"),
                ("### Common Checks", "body-subheading-forbidden"),
                ("### Boundaries", "body-subheading-forbidden"),
                ("### Permissions", "body-subheading-forbidden"),
                ("### Actions", "body-subheading-forbidden"),
                ("### Expected Result", "body-subheading-forbidden"),
            ),
            "runbook": (
                ("## Overview", "body-heading-forbidden"),
                ("## Steps", "body-heading-forbidden"),
                ("## Failure and Recovery", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Rollback or Recovery", "body-subheading-forbidden"),
            ),
            "policy": (
                ("## Overview", "body-heading-forbidden"),
                ("## Verification", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Traceability", "body-subheading-forbidden"),
            ),
            "governance-policy": (
                ("## Purpose", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Exceptions", "body-heading-forbidden"),
                ("### Authority", "body-subheading-forbidden"),
                ("### Exclusions", "body-subheading-forbidden"),
                ("### Responsibilities", "body-subheading-forbidden"),
            ),
            "governance-skill": (
                ("## Purpose", "body-heading-forbidden"),
                ("## Inputs", "body-heading-forbidden"),
                ("## Failure Handling", "body-heading-forbidden"),
                ("## References", "body-heading-forbidden"),
                ("### Preconditions", "body-subheading-forbidden"),
                ("## Purpose and Trigger", "body-heading-forbidden"),
                ("## Inputs and Outputs", "body-heading-forbidden"),
                ("### Inputs", "body-subheading-forbidden"),
                ("### Completion and Handoff", "body-subheading-forbidden"),
            ),
            "folder-agent-guide": (
                ("## Required Policies", "body-heading-forbidden"),
                ("## Safety", "body-heading-forbidden"),
                ("### Allowed Surface", "body-subheading-forbidden"),
                ("### Non-goals", "body-subheading-forbidden"),
                ("### Canonical Sources", "body-subheading-forbidden"),
                ("### Local Obligations", "body-subheading-forbidden"),
                ("### Inspect and Change", "body-subheading-forbidden"),
                ("### Required Checks", "body-subheading-forbidden"),
                ("### Evidence and Limits", "body-subheading-forbidden"),
                ("### Protected Actions", "body-subheading-forbidden"),
                ("### Stop and Escalate", "body-subheading-forbidden"),
                ("### Handoff", "body-subheading-forbidden"),
            ),
            "repository-readme": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Usage", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("## References", "body-heading-forbidden"),
                ("### Project Role", "body-subheading-forbidden"),
                ("### Boundaries", "body-subheading-forbidden"),
                ("### Directories", "body-subheading-forbidden"),
                ("### Canonical Entry Points", "body-subheading-forbidden"),
                ("### First Verified Path", "body-subheading-forbidden"),
                ("### Support and Ownership", "body-subheading-forbidden"),
            ),
            "runtime-governance-readme": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Usage", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("## References", "body-heading-forbidden"),
                ("### Project Role", "body-subheading-forbidden"),
                ("### Boundaries", "body-subheading-forbidden"),
                ("### Directories", "body-subheading-forbidden"),
                ("### Canonical Entry Points", "body-subheading-forbidden"),
                ("### First Verified Path", "body-subheading-forbidden"),
                ("### Support and Ownership", "body-subheading-forbidden"),
            ),
            "readme": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Stage Responsibility", "body-heading-forbidden"),
                ("## Contents", "body-heading-forbidden"),
                ("## Workflow", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Audience", "body-subheading-forbidden"),
                ("### Purpose and Readers", "body-subheading-forbidden"),
                ("### Inputs and Outputs", "body-subheading-forbidden"),
                ("### Current Items", "body-subheading-forbidden"),
                ("### Classification", "body-subheading-forbidden"),
                ("### Create and Review", "body-subheading-forbidden"),
                ("### Transition and Exit", "body-subheading-forbidden"),
                ("### Upstream and Downstream", "body-subheading-forbidden"),
                ("### Policy and Templates", "body-subheading-forbidden"),
            ),
            "documentation-readme": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Stage Responsibility", "body-heading-forbidden"),
                ("## Contents", "body-heading-forbidden"),
                ("## Workflow", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Audience", "body-subheading-forbidden"),
                ("### Purpose and Readers", "body-subheading-forbidden"),
                ("### Inputs and Outputs", "body-subheading-forbidden"),
                ("### Current Items", "body-subheading-forbidden"),
                ("### Classification", "body-subheading-forbidden"),
                ("### Create and Review", "body-subheading-forbidden"),
                ("### Transition and Exit", "body-subheading-forbidden"),
                ("### Upstream and Downstream", "body-subheading-forbidden"),
                ("### Policy and Templates", "body-subheading-forbidden"),
            ),
            "reference-category-readme": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Stage Responsibility", "body-heading-forbidden"),
                ("## Contents", "body-heading-forbidden"),
                ("## Workflow", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Audience", "body-subheading-forbidden"),
                ("### Purpose and Readers", "body-subheading-forbidden"),
                ("### Inputs and Outputs", "body-subheading-forbidden"),
                ("### Current Items", "body-subheading-forbidden"),
                ("### Classification", "body-subheading-forbidden"),
                ("### Create and Review", "body-subheading-forbidden"),
                ("### Transition and Exit", "body-subheading-forbidden"),
                ("### Upstream and Downstream", "body-subheading-forbidden"),
                ("### Policy and Templates", "body-subheading-forbidden"),
            ),
            "incident-year-readme": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Stage Responsibility", "body-heading-forbidden"),
                ("## Contents", "body-heading-forbidden"),
                ("## Workflow", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Audience", "body-subheading-forbidden"),
                ("### Purpose and Readers", "body-subheading-forbidden"),
                ("### Inputs and Outputs", "body-subheading-forbidden"),
                ("### Current Items", "body-subheading-forbidden"),
                ("### Classification", "body-subheading-forbidden"),
                ("### Create and Review", "body-subheading-forbidden"),
                ("### Transition and Exit", "body-subheading-forbidden"),
                ("### Upstream and Downstream", "body-subheading-forbidden"),
                ("### Policy and Templates", "body-subheading-forbidden"),
            ),
            "governance-knowledge-index": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Stage Responsibility", "body-heading-forbidden"),
                ("## Contents", "body-heading-forbidden"),
                ("## Workflow", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Audience", "body-subheading-forbidden"),
                ("### Purpose and Readers", "body-subheading-forbidden"),
                ("### Inputs and Outputs", "body-subheading-forbidden"),
                ("### Current Items", "body-subheading-forbidden"),
                ("### Classification", "body-subheading-forbidden"),
                ("### Create and Review", "body-subheading-forbidden"),
                ("### Transition and Exit", "body-subheading-forbidden"),
                ("### Upstream and Downstream", "body-subheading-forbidden"),
                ("### Policy and Templates", "body-subheading-forbidden"),
            ),
            "governance-prompt-index": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Stage Responsibility", "body-heading-forbidden"),
                ("## Contents", "body-heading-forbidden"),
                ("## Workflow", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Audience", "body-subheading-forbidden"),
                ("### Purpose and Readers", "body-subheading-forbidden"),
                ("### Inputs and Outputs", "body-subheading-forbidden"),
                ("### Current Items", "body-subheading-forbidden"),
                ("### Classification", "body-subheading-forbidden"),
                ("### Create and Review", "body-subheading-forbidden"),
                ("### Transition and Exit", "body-subheading-forbidden"),
                ("### Upstream and Downstream", "body-subheading-forbidden"),
                ("### Policy and Templates", "body-subheading-forbidden"),
            ),
            "governance-provider-index": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Stage Responsibility", "body-heading-forbidden"),
                ("## Contents", "body-heading-forbidden"),
                ("## Workflow", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Audience", "body-subheading-forbidden"),
                ("### Purpose and Readers", "body-subheading-forbidden"),
                ("### Inputs and Outputs", "body-subheading-forbidden"),
                ("### Current Items", "body-subheading-forbidden"),
                ("### Classification", "body-subheading-forbidden"),
                ("### Create and Review", "body-subheading-forbidden"),
                ("### Transition and Exit", "body-subheading-forbidden"),
                ("### Upstream and Downstream", "body-subheading-forbidden"),
                ("### Policy and Templates", "body-subheading-forbidden"),
            ),
            "research": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("## Sources", "body-heading-forbidden"),
                ("## Findings", "body-heading-forbidden"),
                ("## Limitations", "body-heading-forbidden"),
                ("## Traceability", "body-heading-forbidden"),
            ),
            "audit": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("## Sources", "body-heading-forbidden"),
                ("## Findings", "body-heading-forbidden"),
                ("## Limitations", "body-heading-forbidden"),
                ("## Traceability", "body-heading-forbidden"),
            ),
            "data": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("## Sources", "body-heading-forbidden"),
                ("## Findings", "body-heading-forbidden"),
                ("## Limitations", "body-heading-forbidden"),
                ("## Traceability", "body-heading-forbidden"),
            ),
            "package-readme": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope", "body-heading-forbidden"),
                ("## Structure", "body-heading-forbidden"),
                ("## Purpose", "body-heading-forbidden"),
                ("## Interfaces", "body-heading-forbidden"),
                ("## Development", "body-heading-forbidden"),
                ("## Operations", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Configuration", "body-subheading-forbidden"),
                ("### Validation", "body-subheading-forbidden"),
                ("### Service Role", "body-subheading-forbidden"),
                ("### Supported Environment", "body-subheading-forbidden"),
                ("### Inputs and Outputs", "body-subheading-forbidden"),
                ("### Security Boundary", "body-subheading-forbidden"),
                ("### Local Workflow", "body-subheading-forbidden"),
                ("### Runbook Links", "body-subheading-forbidden"),
                ("### Observability and Recovery", "body-subheading-forbidden"),
            ),
            "research-member": (
                ("## Overview", "body-heading-forbidden"),
                ("## Scope and Method", "body-heading-forbidden"),
                ("## Findings", "body-heading-forbidden"),
                ("## Limitations", "body-heading-forbidden"),
                ("## Related Documents", "body-heading-forbidden"),
                ("### Dated Observations", "body-subheading-forbidden"),
                ("### Reproducible Method", "body-subheading-forbidden"),
                ("### Unobserved Facts", "body-subheading-forbidden"),
            ),
            # The retired adr layout is rejected by its successor profile;
            # the H3 rules belonged to the retired one.
            "product-architecture-decision": (
                ("## Decision Drivers", "body-heading-forbidden"),
                ("## Alternatives", "body-heading-forbidden"),
                ("## Traceability", "body-heading-forbidden"),
            ),
        }
        for profile_id, cases in old_forms.items():
            body, required = self._conforming_body(profile_id)
            for heading, code in cases:
                with self.subTest(profile=profile_id, heading=heading):
                    if heading.startswith("## "):
                        old = body + f"\n{heading}\n\nFixture content.\n"
                    else:
                        old = body.replace(
                            f"\n## {required[1]}\n",
                            f"\n{heading}\n\nFixture content.\n\n## {required[1]}\n",
                            1,
                        )
                    self.assertIn(code, self._findings(profile_id, old))

    def test_a_recorded_package_keeps_its_recorded_form(self) -> None:
        """A package numbered before generation 8 keeps its recorded form,
        and a generation 8 package may not use it."""

        from scripts.lib.document_governance.registry import recorded_package_profile

        # The current Registry places 0212 in generation 8; the recorded form
        # is read through a Registry whose recorded packages end before 0271.
        self.assertIsNone(
            recorded_package_profile(
                self.registry.common,
                "spec",
                self.registry.profiles["spec"],
                "docs/03.specs/0212-fixture/spec.md",
            )
        )
        registry = recorded_registry(self.registry)
        profiles = metadata.build_registry_profiles(registry)

        recorded_paths = {
            "spec": "docs/03.specs/0212-fixture/spec.md",
            "plan": "docs/03.specs/0212-fixture/plan.md",
            "task": "docs/03.specs/0212-fixture/01.tasks/tsk-0001-fixture.md",
        }
        for profile_id, path in recorded_paths.items():
            recorded = recorded_package_profile(
                registry.common,
                profile_id,
                registry.profiles[profile_id],
                path,
            )
            self.assertIsNotNone(recorded)
            required = tuple(recorded["required_sections"])
            subsections = recorded["required_subsections"]
            body = (
                "# Fixture\n\n"
                + "\n\n".join(
                    f"## {name}\n\n"
                    + "\n\n".join(
                        f"### {child}\n\nFixture content."
                        for child in subsections[name]
                    )
                    for name in required
                )
                + "\n"
            )
            core, _ = self._conforming_body(profile_id)
            with self.subTest(profile=profile_id):
                self.assertEqual(
                    [], self._findings_at(profile_id, path, body, profiles)
                )
                if profile_id != "task":
                    self.assertNotEqual(
                        [], self._findings_at(profile_id, path, core, profiles)
                    )
                    self.assertNotEqual(
                        [],
                        self._findings_at(
                            profile_id, GENERATION_8_PATHS[profile_id], body, profiles
                        ),
                    )
        self.assertIsNone(
            recorded_package_profile(
                registry.common,
                "spec",
                registry.profiles["spec"],
                GENERATION_8_PATHS["spec"],
            )
        )

    def _findings_at(
        self, profile_id: str, path: str, body: str, profiles=None
    ) -> list[str]:
        profiles = profiles or self.profiles
        registry = profiles["_registry"]
        record = metadata.Record(
            pathlib.Path(path),
            common_fixture_metadata(registry, profile_id, path=path),
            profile_id,
            frontmatter_present=True,
        )
        return [
            item.code
            for item in heading_module.validate_body_contract(
                record,
                wrap_document(
                    body,
                    kind=registry.common["document_core"]["profile_bindings"][
                        profile_id
                    ]["kind"],
                )
                if profile_id != "task" or path.startswith("docs/03.specs/0271-")
                else body,
                profiles,
                True,
            )
        ]

    def test_a_repeated_section_is_reported(self) -> None:
        for profile_id in sorted(self.representatives):
            with self.subTest(profile=profile_id):
                body, required = self._conforming_body(profile_id)
                body += f"\n## {required[0]}\n\nFixture content.\n"
                self.assertIn(
                    "body-heading-duplicate", self._findings(profile_id, body)
                )

    def test_a_second_h1_is_reported(self) -> None:
        for profile_id in sorted(self.representatives):
            with self.subTest(profile=profile_id):
                body, _ = self._conforming_body(profile_id)
                self.assertIn(
                    "body-h1-count",
                    self._findings(profile_id, body + "\n# Second\n", enveloped=False),
                )

    def test_every_sectioned_profile_declares_order_and_content(self) -> None:
        for profile_id, profile in sorted(self.registry.profiles.items()):
            # A generated body is checked by its declared producer instead.
            if not profile.get("required_sections") or profile_id == "generated":
                continue
            with self.subTest(profile=profile_id):
                self.assertTrue(profile.get("ordered_sections"))
                self.assertTrue(profile.get("nonempty_sections"))

    def test_swapped_or_empty_sections_are_reported(self) -> None:
        for profile_id in sorted(self.representatives):
            body, required = self._conforming_body(profile_id)
            if len(required) < 2:
                continue
            with self.subTest(profile=profile_id):
                first, second = (f"## {name}\n\n" for name in required[:2])
                start = body.index(first)
                middle = body.index(second)
                end = body.find("\n## ", middle) + 1 or len(body)
                swapped = (
                    body[:start] + body[middle:end] + body[start:middle] + body[end:]
                )
                self.assertIn("body-heading-order", self._findings(profile_id, swapped))
                if self.registry.profiles[profile_id].get("nonempty_sections"):
                    hollow = body[: start + len(first)] + body[middle:]
                    self.assertIn(
                        "body-section-empty", self._findings(profile_id, hollow)
                    )

    def test_readme_documents_module_uses_registered_columns(self) -> None:
        body, _ = self._conforming_body("readme")
        for header in (
            "| Path | Purpose |",
            "| Path | Purpose | Owner |",
        ):
            with self.subTest(header=header):
                candidate = body.replace(
                    "### Paths\n\n",
                    "### Paths\n\n"
                    + header
                    + "\n| --- | --- |"
                    + (" --- |" if "Owner" in header else "")
                    + "\n\n",
                    1,
                )
                self.assertNotIn(
                    "readme-documents-header-invalid",
                    self._findings("readme", candidate),
                )

    def test_readme_documents_table_under_directories_uses_registered_columns(
        self,
    ) -> None:
        body, _ = self._conforming_body("repository-readme")
        bad = body.replace(
            "### Current Paths\n\n",
            "### Current Paths\n\n| Path | Status |\n| --- | --- |\n",
            1,
        )
        self.assertIn(
            "readme-documents-header-invalid",
            self._findings("repository-readme", bad),
        )
        for header in ("| Path | Purpose |", "| Tier | Category |"):
            good = bad.replace("| Path | Status |", header)
            self.assertNotIn(
                "readme-documents-header-invalid",
                self._findings("repository-readme", good),
            )

    def test_readme_directories_path_column_is_checked_in_any_form(self) -> None:
        body, _ = self._conforming_body("repository-readme")
        table = "\n| --- | --- |\n| a | b |\n"
        for header, invalid in (
            ("| Purpose | Path |", True),
            ("| path | Purpose |", True),
            ("| Directory | Purpose |", False),
        ):
            with self.subTest(header=header):
                candidate = body.replace(
                    "### Current Paths\n\n",
                    "### Current Paths\n\n" + header + table,
                    1,
                )
                self.assertEqual(
                    invalid,
                    "readme-documents-header-invalid"
                    in self._findings("repository-readme", candidate),
                )

    def test_readme_directories_checks_every_table_including_h4(self) -> None:
        body, _ = self._conforming_body("repository-readme")
        table = "| Path | Purpose |\n| --- | --- |\n| a | b |\n\n"
        bad = "#### Later\n\n| Purpose | Path |\n| --- | --- |\n| a | b |\n\n"
        candidate = body.replace(
            "### Current Paths\n\n", "### Current Paths\n\n" + table + bad, 1
        )
        self.assertIn(
            "readme-documents-header-invalid",
            self._findings("repository-readme", candidate),
        )

    def test_commented_heading_cannot_move_a_readme_path_table(self) -> None:
        body, _ = self._conforming_body("repository-readme")
        candidate = body.replace(
            "### Current Paths\n\n",
            "### Current Paths\n\n<!-- Example\n### Other\n-->\n\n"
            "| Purpose | Path |\n| --- | --- |\n| a | b |\n\n",
            1,
        )
        self.assertIn(
            "readme-documents-header-invalid",
            self._findings("repository-readme", candidate),
        )

    def test_readme_current_items_checks_only_path_column_tables(self) -> None:
        body, _ = self._conforming_body("readme")
        for header, reported in (
            ("| Path | Status |", True),
            ("| Purpose | Path |", True),
            ("| path | Purpose |", True),
            ("| 문서 | 식별자 | 한 줄 역할 |", False),
            (
                "| 문서 | 식별자 | 한 줄 역할 |\n| --- | --- | --- |\n| a | b | c |\n\n"
                "#### More\n\n| Path | Status |",
                True,
            ),
        ):
            with self.subTest(header=header):
                candidate = body.replace(
                    "### Paths\n\n이 절은 예시 본문입니다.",
                    f"### Paths\n\n{header}\n| --- | --- |",
                    1,
                )
                self.assertEqual(
                    reported,
                    "readme-documents-header-invalid"
                    in self._findings("readme", candidate),
                )

    def test_readme_documents_module_checks_every_table(self) -> None:
        body, _ = self._conforming_body("readme")
        good = "| Path | Purpose |\n| --- | --- |\n| a | b |\n\n"
        for second, reported in (
            ("| Path | Purpose |", False),
            ("| Purpose | Path |", True),
        ):
            with self.subTest(second=second):
                candidate = body.replace(
                    "### Paths\n\n", "### Paths\n\n" + good + second + "\n\n", 1
                )
                self.assertEqual(
                    reported,
                    "readme-documents-header-invalid"
                    in self._findings("readme", candidate),
                )

    def test_readme_documents_module_rejects_other_header_shapes(self) -> None:
        body, _ = self._conforming_body("readme")
        for header in (
            "| Path | Purpose | Status |",
            "| Purpose | Path |",
        ):
            with self.subTest(header=header):
                candidate = body.replace(
                    "### Paths\n\n", "### Paths\n\n" + header + "\n\n", 1
                )
                self.assertIn(
                    "readme-documents-header-invalid",
                    self._findings("readme", candidate),
                )


class TemplateAndAuthoredResidueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.profiles = current_profiles()
        cls.spec_path = pathlib.Path("docs/03.specs/0001-residue-fixture/spec.md")
        required_sections = cls.profiles["_registry"].profiles["spec"][
            "required_sections"
        ]
        cls.spec_text = body_with_headings(
            *(f"## {section}" for section in required_sections)
        )
        cls.spec_record = metadata.Record(
            cls.spec_path,
            {
                **common_fixture_metadata(cls.profiles["_registry"], "spec"),
                "title": "Residue Fixture",
                "version": "1.0.0",
                "type": "sdlc/spec",
                "owner": "@fixture",
                "updated": "2026-08-01",
                "layer": "specs",
                "artifact_id": "SPEC-0001",
                "parent_ids": [],
                "created": "2026-08-01",
            },
            "spec",
            frontmatter_present=True,
        )
        cls.template_path = pathlib.Path(
            "docs/99.templates/02.templates/03.specs/spec.template.md"
        )
        cls.template_values = parse_frontmatter_text(
            (ROOT / cls.template_path).read_text(encoding="utf-8")
        )

    def template_codes(self, values: dict[str, object]) -> set[str]:
        record = metadata.Record(
            self.template_path, values, "template-source", frontmatter_present=True
        )
        return {
            item.code
            for item in heading_module._validate_template_source(record, self.profiles)
        }

    def test_template_rejects_unknown_placeholder_without_key_mapping(self) -> None:
        self.assertNotIn(
            "resolved_at", self.profiles["common"]["template_placeholders"]
        )
        self.assertIn(
            "invalid-template-placeholder",
            self.template_codes(
                {**self.template_values, "resolved_at": "{{UNREGISTERED_VALUE}}"}
            ),
        )

    def test_incident_template_uses_registered_timestamp_placeholder(self) -> None:
        path = pathlib.Path(
            "docs/99.templates/02.templates/05.operations/incident.template.md"
        )
        values = parse_frontmatter_text((ROOT / path).read_text(encoding="utf-8"))
        self.assertEqual(
            self.profiles["common"]["template_placeholders"]["occurred_at"],
            values["occurred_at"],
        )
        record = metadata.Record(
            path, values, "template-source", frontmatter_present=True
        )
        self.assertEqual(
            [], heading_module._validate_template_source(record, self.profiles)
        )

    def test_shared_router_template_retains_registered_layer_placeholder(self) -> None:
        path = pathlib.Path(
            "docs/99.templates/02.templates/93.common/readme-stage.template.md"
        )
        values = parse_frontmatter_text((ROOT / path).read_text(encoding="utf-8"))
        self.assertEqual(
            self.profiles["common"]["template_placeholders"]["layer"], values["layer"]
        )
        record = metadata.Record(
            path, values, "template-source", frontmatter_present=True
        )
        self.assertEqual(
            [], heading_module._validate_template_source(record, self.profiles)
        )

    def test_template_rejects_wrong_or_placeholder_layer(self) -> None:
        for layer in ("wrong-layer", "{{LAYER}}"):
            with self.subTest(layer=layer):
                self.assertIn(
                    "frontmatter-value-invalid",
                    self.template_codes({**self.template_values, "layer": layer}),
                )

    def test_template_literals_follow_profile_data_without_parallel_taxonomy(
        self,
    ) -> None:
        profiles = current_profiles()
        profiles["profiles"]["spec"]["frontmatter_values"] = {"layer": "fixture-layer"}
        values = {**self.template_values, "layer": "fixture-layer"}
        record = metadata.Record(
            self.template_path, values, "template-source", frontmatter_present=True
        )
        self.assertEqual([], heading_module._validate_template_source(record, profiles))

    def test_template_rejects_key_order_concrete_identity_and_bad_version(self) -> None:
        cases = (
            (dict(reversed(tuple(self.template_values.items()))), "frontmatter-order"),
            (
                {**self.template_values, "artifact_id": "SPEC-0001"},
                "invalid-template-placeholder",
            ),
            (
                {**self.template_values, "version": "not-semver"},
                "frontmatter-schema-invalid",
            ),
            ({**self.template_values, "version": "1.0.0"}, "invalid-template-version"),
        )
        for values, code in cases:
            with self.subTest(code=code):
                self.assertIn(code, self.template_codes(values))
        self.assertEqual(set(), self.template_codes(dict(self.template_values)))

    def test_author_prompt_and_token_are_rejected_in_full_and_changed_modes(
        self,
    ) -> None:
        cases = (
            (
                "<!-- Author prompt: Fill this section. -->",
                "template-instruction-in-target",
            ),
            ("{{UNFILLED_BODY}}", "template-body-token-in-target"),
        )
        for changed in (False, True):
            for residue, code in cases:
                with self.subTest(changed=changed, code=code):
                    findings = heading_module.validate_body_contract(
                        self.spec_record,
                        wrap_document(
                            self.spec_text + "\n" + residue + "\n", kind="spec"
                        ),
                        self.profiles,
                        changed,
                    )
                    self.assertIn(code, {item.code for item in findings})
                    self.assertNotIn(
                        residue, "\n".join(item.message for item in findings)
                    )

    def test_residue_examples_are_not_unfilled_authored_content(self) -> None:
        examples = (
            "`<!-- Author prompt: Example. -->` and `{{BODY_TOKEN}}`.",
            "```markdown\n<!-- Author prompt: Example. -->\n{{BODY_TOKEN}}\n```",
            "> <!-- Author prompt: Example. -->\n> {{BODY_TOKEN}}",
        )
        for changed in (False, True):
            for example in examples:
                with self.subTest(changed=changed, example=example):
                    findings = heading_module.validate_body_contract(
                        self.spec_record,
                        wrap_document(
                            self.spec_text + "\n" + example + "\n", kind="spec"
                        ),
                        self.profiles,
                        changed,
                    )
                    self.assertFalse(
                        {
                            "template-instruction-in-target",
                            "template-body-token-in-target",
                        }
                        & {item.code for item in findings}
                    )

    def test_prose_placeholders_cannot_enter_approved_spec(self) -> None:
        markers = (
            "TODO",
            "- **TODO:** Confirm the implementation.",
            "Deployment target: **TBD**.",
            "**TO**DO: Confirm scope.",
            "TO<!-- reviewer note -->DO: Name the exact target.",
            "Target owner: T**B**D.",
        )
        for status in ("draft", "in-review", "approved"):
            record = dataclasses.replace(
                self.spec_record,
                metadata={**self.spec_record.metadata, "status": status},
            )
            for marker in markers:
                with self.subTest(status=status, marker=marker):
                    findings = heading_module.validate_body_contract(
                        record,
                        wrap_document(self.spec_text + f"\n\n{marker}\n", kind="spec"),
                        self.profiles,
                        False,
                    )
                    codes = {item.code for item in findings}
                    self.assertEqual(
                        status == "approved", "effective-body-placeholder" in codes
                    )

    def test_effective_prose_keeps_examples_and_future_work(self) -> None:
        text = self.spec_text + (
            "\n\n<!-- TODO: Hidden example. -->\n\n"
            "```markdown\nTODO: Fenced example.\n```\n\n"
            "> - TODO: Quoted example.\n\n"
            "    TODO: Indented example.\n\n"
            "`TODO:` is the rule's example marker.\n\n"
            "TO<br>DO: These are separate visible lines.\n\n"
            "The dependent pull request is TBD.\n\n"
            "The chosen deployment target is the read-only test host.\n"
        )
        findings = heading_module.validate_body_contract(
            self.spec_record, wrap_document(text, kind="spec"), self.profiles, False
        )
        self.assertNotIn("effective-body-placeholder", {item.code for item in findings})

    def test_active_policy_rejects_unresolved_prose(self) -> None:
        path = pathlib.Path(
            "docs/00.workspace/03.process/0003-documentation-protocol.md"
        )
        text = (ROOT / path).read_text(encoding="utf-8")
        record = metadata.Record(
            path,
            parse_frontmatter_text(text),
            classify_path(path.as_posix(), self.profiles["_registry"]),
            frontmatter_present=True,
        )
        findings = heading_module.validate_body_contract(
            record,
            wrap_document(
                compact_payload(text) + "\n\nSource owner: TBD.\n", kind="policy"
            ),
            self.profiles,
            False,
        )
        self.assertIn("effective-body-placeholder", {item.code for item in findings})

    def test_current_non_sdlc_authored_document_rejects_residue(self) -> None:
        path = pathlib.Path(
            "docs/00.workspace/03.process/0003-documentation-protocol.md"
        )
        text = (ROOT / path).read_text(encoding="utf-8")
        record = metadata.Record(
            path,
            parse_frontmatter_text(text),
            classify_path(path.as_posix(), self.profiles["_registry"]),
            frontmatter_present=True,
        )
        findings = heading_module.validate_body_contract(
            record,
            wrap_document(
                compact_payload(text)
                + "\n<!-- Author prompt: Fill this. -->\n{{UNFILLED}}\n",
                kind="policy",
            ),
            self.profiles,
            False,
        )
        self.assertTrue(
            {"template-instruction-in-target", "template-body-token-in-target"}
            <= {item.code for item in findings}
        )

    def test_native_frozen_generated_and_template_bodies_keep_their_exemptions(
        self,
    ) -> None:
        registry = self.profiles["_registry"]
        generated = "docs/90.references/03.data/0066-foundation-summary/README.md"
        # No tracked generator owns a Stage 90 body any more, so the generated
        # case supplies its own owner map instead of relying on the Registry.
        profiles = {
            **self.profiles,
            "common": {
                **self.profiles["common"],
                "generated_outputs": {generated: "scripts/validation/generate-x.py"},
            },
        }
        paths = (
            "docs/99.templates/02.templates/92.runtime/claude-agent.template.md",
            "docs/03.specs/0001-example/02.contracts/openapi.yaml",
            generated,
        )
        for relative in paths:
            with self.subTest(path=relative):
                profile_id = classify_path(relative, registry)
                self.assertIsNotNone(profile_id)
                values = {}
                owner = heading_module.registered_generated_owner(
                    pathlib.Path(relative), profiles
                )
                if owner is not None:
                    values["generated_by"] = owner
                record = metadata.Record(pathlib.Path(relative), values, profile_id)
                findings = heading_module.validate_body_contract(
                    record,
                    "# Example\n\n<!-- Author prompt: Example. -->\n{{BODY_TOKEN}}\n",
                    profiles,
                    False,
                )
                self.assertFalse(
                    {"template-instruction-in-target", "template-body-token-in-target"}
                    & {item.code for item in findings}
                )
        template = metadata.Record(
            self.template_path,
            dict(self.template_values),
            "template-source",
            frontmatter_present=True,
        )
        findings = heading_module.validate_body_contract(
            template,
            (ROOT / self.template_path).read_text(encoding="utf-8"),
            self.profiles,
            False,
        )
        self.assertFalse(
            {"template-instruction-in-target", "template-body-token-in-target"}
            & {item.code for item in findings}
        )

    def test_changed_author_prompt_deficits_are_private_and_counted(self) -> None:
        original = self.spec_text + "\n<!-- Author prompt: Original prompt. -->\n"
        replacement = self.spec_text + "\n<!-- Author prompt: Replacement prompt. -->\n"
        self.assertEqual(
            [],
            heading_module._introduced_body_findings(
                self.spec_record,
                wrap_document(original + "\nEditorial change.\n", kind="spec"),
                self.spec_record,
                wrap_document(original, kind="spec"),
                self.profiles,
            ),
        )
        findings = heading_module._introduced_body_findings(
            self.spec_record,
            wrap_document(replacement, kind="spec"),
            self.spec_record,
            wrap_document(original, kind="spec"),
            self.profiles,
        )
        self.assertEqual(
            ["template-instruction-in-target"], [item.code for item in findings]
        )
        self.assertNotIn(
            "Replacement prompt", "\n".join(item.message for item in findings)
        )


class RegistrySchemaBoundaryTests(unittest.TestCase):
    def test_current_registry_is_accepted_by_schema(self) -> None:
        self.assertEqual([], self.schema_errors(lambda raw: None))

    def schema_errors(self, mutate) -> list[object]:
        raw = json.loads(
            (ROOT / "docs/99.templates/registry.json").read_text(encoding="utf-8")
        )
        schema = json.loads(
            (
                ROOT / "docs/99.templates/01.contracts/document-profile.schema.json"
            ).read_text(encoding="utf-8")
        )
        mutate(raw)
        return list(Draft202012Validator(schema).iter_errors(raw))

    def test_unknown_common_property_is_rejected_by_schema(self) -> None:
        errors = self.schema_errors(
            lambda raw: raw["common"].update(unknown_common_policy=True)
        )
        self.assertTrue(
            any(
                list(error.path) == ["common"]
                and error.validator == "additionalProperties"
                for error in errors
            )
        )

    def test_common_value_types_are_enforced_by_schema(self) -> None:
        for key, value in (
            ("template_placeholders", []),
            ("frontmatter_order", "title"),
            ("generated_outputs", []),
        ):
            with self.subTest(key=key):
                errors = self.schema_errors(
                    lambda raw: raw["common"].update({key: value})
                )
                self.assertTrue(
                    any(list(error.path)[:2] == ["common", key] for error in errors)
                )

    def test_unknown_exception_kind_is_rejected_by_schema(self) -> None:
        errors = self.schema_errors(
            lambda raw: raw["profiles"][0]["exceptions"].append(
                {"kind": "unregistered-exemption"}
            )
        )
        self.assertTrue(any("exceptions" in error.path for error in errors))


_RUNBOOK_PROFILE = {
    "required_sections": [
        "Overview",
        "Trigger and Preconditions",
        "Procedure",
        "Verification",
        "Rollback and Escalation",
        "Related Documents",
    ],
    "optional_sections": [],
    "ordered_sections": True,
    "nonempty_sections": True,
}


class SectionStructureTests(unittest.TestCase):
    """Stage 05 sections keep the template order and hold content."""

    def codes(self, body: str, profile: dict = _RUNBOOK_PROFILE) -> list[str]:
        record = metadata.Record(
            pathlib.Path("docs/05.operations/03.runbooks/0001-example.md"),
            {"artifact_type": "runbook"},
            "runbook",
            frontmatter_present=True,
        )
        return [
            finding.code
            for finding in heading_module._registered_section_findings(
                record, body, profile, True
            )
        ]

    def body(self, *sections: str) -> str:
        return "# Example\n\n" + "\n\n".join(sections) + "\n"

    def test_template_order_with_content_passes(self) -> None:
        self.assertEqual(
            [],
            self.codes(
                self.body(
                    "## Overview\n\n내용.",
                    "## Trigger and Preconditions\n\n내용.",
                    "## Procedure\n\n```bash\ndocker compose ps\n```",
                    "## Verification\n\n내용.",
                    "## Rollback and Escalation\n\n### Rollback or Recovery\n\n내용.",
                    "## Related Documents\n\n- [x](x.md)",
                )
            ),
        )

    def test_out_of_order_sections_are_reported(self) -> None:
        sections = [
            f"## {name}\n\n내용." for name in _RUNBOOK_PROFILE["required_sections"]
        ]
        sections[1], sections[2] = sections[2], sections[1]
        self.assertIn("body-heading-order", self.codes(self.body(*sections)))

    def test_a_heading_repeated_by_its_only_child_is_reported(self) -> None:
        sections = [
            f"## {name}\n\n내용." for name in _RUNBOOK_PROFILE["required_sections"]
        ]
        sections[0] = "## Overview\n\n### Overview\n\n내용."
        self.assertEqual(["body-heading-repeated"], self.codes(self.body(*sections)))

    def test_empty_sections_are_reported_but_comments_are_not_content(self) -> None:
        sections = [
            f"## {name}\n\n내용." for name in _RUNBOOK_PROFILE["required_sections"]
        ]
        sections[3] = "## Verification\n\n<!-- note -->"
        self.assertEqual(["body-section-empty"], self.codes(self.body(*sections)))

    def test_a_fenced_heading_is_content_not_a_section(self) -> None:
        sections = [
            f"## {name}\n\n내용." for name in _RUNBOOK_PROFILE["required_sections"]
        ]
        sections[2] = "## Procedure\n\n```markdown\n## Not a heading\n```"
        self.assertEqual([], self.codes(self.body(*sections)))

    def sections_with(self, index: int, text: str) -> str:
        sections = [
            f"## {name}\n\n내용." for name in _RUNBOOK_PROFILE["required_sections"]
        ]
        sections[index] = text
        return self.body(*sections)

    def test_order_is_not_reported_when_a_required_heading_is_missing(self) -> None:
        sections = [
            f"## {name}\n\n내용." for name in _RUNBOOK_PROFILE["required_sections"][1:]
        ]
        codes = self.codes(self.body(*reversed(sections)))
        self.assertIn("body-heading-missing", codes)
        self.assertNotIn("body-heading-order", codes)

    def test_multi_line_comments_hide_text_until_they_close(self) -> None:
        empty = self.sections_with(3, "## Verification\n\n<!--\nnot content\n-->")
        self.assertEqual(["body-section-empty"], self.codes(empty))
        trailing = self.sections_with(3, "## Verification\n\n<!--\nnote\n--> 확인한다.")
        self.assertEqual([], self.codes(trailing))
        inline = self.sections_with(3, "## Verification\n\n<!-- note --> 확인한다.")
        self.assertEqual([], self.codes(inline))

    def test_tilde_and_longer_closing_fences(self) -> None:
        tilde = self.sections_with(2, "## Procedure\n\n~~~\n## Not a heading\n~~~")
        self.assertEqual([], self.codes(tilde))
        longer = self.sections_with(
            2,
            "## Procedure\n\n```\nfirst\n````\n\n```text\n## a\n## b\n```",
        )
        self.assertEqual([], self.codes(longer))

    def test_a_backtick_info_string_with_a_backtick_is_not_a_fence(self) -> None:
        body = self.sections_with(2, "## Procedure\n\n```inline ` code```")
        self.assertEqual([], self.codes(body))

    def test_profiles_without_the_flags_are_unchanged(self) -> None:
        profile = {
            key: value
            for key, value in _RUNBOOK_PROFILE.items()
            if key not in ("ordered_sections", "nonempty_sections")
        }
        body = self.body("## Procedure", "## Overview\n\n### Overview")
        self.assertNotIn("body-heading-order", self.codes(body, profile))
        self.assertNotIn("body-section-empty", self.codes(body, profile))
        self.assertNotIn("body-heading-repeated", self.codes(body, profile))

    def test_operations_profiles_enable_both_flags(self) -> None:
        registry = json.loads(
            (ROOT / "docs/99.templates/registry.json").read_text(encoding="utf-8")
        )
        flagged = {
            profile["id"]
            for profile in registry["profiles"]
            if profile.get("ordered_sections") and profile.get("nonempty_sections")
        }
        self.assertTrue({"guide", "policy", "runbook"} <= flagged)


class RuntimeRequiredImageInputTests(unittest.TestCase):
    SOURCE = pathlib.Path("infra/07-workflow/example/compose.workflow.override.yml")

    def entry(self, services: dict[str, object]) -> dict[str, object]:
        with patch.object(
            heading_module, "_compose_mapping", return_value={"services": services}
        ):
            return heading_module._runtime_compose_entry(self.SOURCE, ROOT)[0]

    def test_entire_required_input_is_a_reference_not_an_image_pin(self) -> None:
        with patch.dict(os.environ, {"IMAGE": "vendor/example:9.9.9"}):
            entry = self.entry({"worker": {"image": "${IMAGE:?}"}})
        self.assertEqual([], entry["images"])
        self.assertEqual(["IMAGE"], entry["required_image_inputs"])
        self.assertEqual([self.SOURCE.as_posix()], entry["compose_files"])
        self.assertTrue(entry["direct_source"])

    def test_literal_and_default_pins_keep_existing_behavior(self) -> None:
        for image in ("vendor/example:4.2.3", "${IMAGE:-vendor/example:4.2.3}"):
            with self.subTest(image=image):
                entry = self.entry({"worker": {"image": image}})
                self.assertEqual(["vendor/example:4.2.3"], entry["images"])
                self.assertNotIn("required_image_inputs", entry)

    def test_partial_optional_and_invalid_required_inputs_fail_closed(self) -> None:
        for image in (
            "vendor/example:${TAG:?}",
            "${IMAGE}",
            "${IMAGE:-}",
            "${9IMAGE:?}",
            "${IMAGE:?message}",
            None,
            "",
        ):
            with self.subTest(image=image), self.assertRaises(ValueError):
                self.entry({"worker": {"image": image}})

    def test_mixed_required_inputs_keep_concrete_and_inline_build_pins(self) -> None:
        entry = self.entry(
            {
                "worker": {"image": "${IMAGE:?}"},
                "scheduler": {"image": "${IMAGE:?}"},
                "concrete": {"image": "vendor/example:4.2.3"},
                "build": {"build": {"dockerfile_inline": "FROM vendor/base:2.3.4\n"}},
            }
        )
        self.assertEqual(["IMAGE"], entry["required_image_inputs"])
        self.assertEqual(["vendor/base:2.3.4", "vendor/example:4.2.3"], entry["images"])
        with self.assertRaises(ValueError):
            self.entry(
                {
                    "worker": {
                        "image": "${IMAGE:?}",
                        "build": {"dockerfile_inline": None},
                    }
                }
            )

    def test_required_input_still_requires_a_real_authored_source_link(self) -> None:
        entry = self.entry({"worker": {"image": "${IMAGE:?}"}})
        readme = self.SOURCE.parent / "README.md"
        for body in (
            "No source link",
            "[Source](https://example.invalid/compose.workflow.override.yml)",
            "<!-- [Source](compose.workflow.override.yml) -->",
        ):
            with self.subTest(body=body):
                self.assertFalse(
                    heading_module._runtime_authority_link(readme, body, (entry,))
                )
        self.assertTrue(
            heading_module._runtime_authority_link(
                readme, "[Source](compose.workflow.override.yml)", (entry,)
            )
        )

    def test_tracked_required_source_preserves_document_authority_checks(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            source = root / self.SOURCE
            source.parent.mkdir(parents=True)
            source.write_text("services:\n  worker:\n    image: ${IMAGE:?}\n")
            self.assertEqual(0, git(root, "add", ".").returncode)
            record = metadata.Record(
                self.SOURCE.parent / "README.md", {}, "common/readme"
            )
            for body, expected in (
                ("Runtime input is required.\n", {"runtime-version-source-missing"}),
                ("[Source](compose.workflow.override.yml)\n", set()),
            ):
                with self.subTest(body=body):
                    self.assertEqual(
                        expected,
                        {
                            finding.code
                            for finding in heading_module._runtime_version_findings(
                                record, body, root
                            )
                        },
                    )


class RuntimeVersionBodyTests(unittest.TestCase):
    ENTRIES = (
        {
            "component": "ExampleDB",
            "images": ["vendor/exampledb:4.2.3"],
            "compose_files": ["infra/04-data/exampledb/docker-compose.yml"],
            "direct_source": True,
        },
    )
    POINTER = "[Runtime declaration](docker-compose.yml)\n"

    def findings(self, body, path="infra/04-data/exampledb/README.md"):
        record = metadata.Record(pathlib.Path(path), {}, "common/readme")
        with patch.object(
            heading_module,
            "_runtime_version_entries",
            return_value=self.ENTRIES,
            create=True,
        ):
            return [
                finding
                for finding in metadata.validate_body_contract(
                    record, body, {"profiles": {}}, False
                )
                if finding.code.startswith("runtime-version-")
            ]

    def test_runtime_docs_require_an_actual_authority_link(self) -> None:
        self.assertEqual([], self.findings(self.POINTER + "ExampleDB service.\n"))
        for body in (
            "ExampleDB service.\n",
            "Runtime authority: `infra/tech-stack.versions.json`\n",
            "[Runtime](https://unrelated.example/docker-compose.yml)\n",
            "[Runtime](../unrelated/docker-compose.yml)\n",
            "<!-- [Runtime](docker-compose.yml) -->\n",
            "```markdown\n[Runtime](docker-compose.yml)\n```\n",
        ):
            with self.subTest(body=body):
                self.assertIn(
                    "runtime-version-source-missing",
                    {f.code for f in self.findings(body)},
                )

    def test_common_contract_identity_is_not_a_runtime_pin(self) -> None:
        from scripts.lib.document_governance.common_document import wrap_document

        record = metadata.Record(
            pathlib.Path("infra/04-data/exampledb/README.md"), {}, "common/readme"
        )
        with patch.object(
            heading_module, "_runtime_version_entries", return_value=self.ENTRIES
        ):
            for body, expected in (
                (self.POINTER + "ExampleDB service.\n", False),
                (self.POINTER + "vendor/exampledb:4.2.3\n", True),
            ):
                wrapped = wrap_document("# ExampleDB\n\n" + body, kind="readme")
                codes = {
                    finding.code
                    for finding in heading_module._runtime_version_findings(
                        record, wrapped
                    )
                }
                self.assertEqual(expected, "runtime-version-literal" in codes)

    def test_current_and_stale_patch_literals_are_both_rejected(self) -> None:
        for literal in (
            "vendor/exampledb:4.2.3",
            "vendor/exampledb:3.9.8",
            "ExampleDB 4.2.3",
            "ExampleDB 3.9.8",
            "Version: 3.9.8",
            "Document version: 1.0.0; ExampleDB 3.9.8",
        ):
            with self.subTest(literal=literal):
                self.assertIn(
                    "runtime-version-literal",
                    {f.code for f in self.findings(self.POINTER + literal)},
                )

    def test_reasoned_exceptions_are_scoped_to_their_own_line(self) -> None:
        for category in (
            "migration",
            "compatibility",
            "advisory",
            "workaround",
            "history",
        ):
            with self.subTest(category=category):
                exception = (
                    "ExampleDB 3.9.8 "
                    f"<!-- runtime-version-exception: {category} — explains the affected restore format -->\n"
                )
                self.assertEqual([], self.findings(self.POINTER + exception))
                self.assertIn(
                    "runtime-version-literal",
                    {
                        f.code
                        for f in self.findings(
                            self.POINTER + exception + "ExampleDB 4.2.3\n"
                        )
                    },
                )

    def test_invalid_or_reasonless_exceptions_do_not_hide_stale_pins(self) -> None:
        for marker in (
            "<!-- runtime-version-exception: compatibility — -->",
            "<!-- runtime-version-exception: anything — rationale -->",
            "<!-- runtime-version-exception: history -->",
        ):
            with self.subTest(marker=marker):
                self.assertIn(
                    "runtime-version-literal",
                    {
                        f.code
                        for f in self.findings(
                            self.POINTER + "ExampleDB 3.9.8 " + marker
                        )
                    },
                )

    def test_frontmatter_and_explicit_document_versions_are_not_runtime_pins(
        self,
    ) -> None:
        text = "---\nversion: 4.2.3\n---\n" + self.POINTER + "Document version: 4.2.3\n"
        self.assertEqual([], self.findings(text))
        self.assertEqual(
            [], self.findings("Document version: 7.8.9\n", "infra/navigation/README.md")
        )

    def test_runtime_endpoint_ipv4_is_not_a_version_literal(self) -> None:
        for endpoint in (
            "http://127.0.0.1:3100/ready",
            "/dev/tcp/127.0.0.1/9000",
            "127.0.0.1:${EXAMPLE_PORT}",
            "172.19.0.2",
        ):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(
                    [], self.findings(self.POINTER + "ExampleDB health: " + endpoint)
                )

    def test_nonruntime_guides_are_outside_scope(self) -> None:
        self.assertEqual(
            [],
            self.findings(
                "Document revision 7.8.9",
                "docs/05.operations/01.guides/0001-editing.md",
            ),
        )

    def test_operation_component_slug_uses_authored_source_authority(self) -> None:
        path = "docs/05.operations/01.guides/0001-exampledb.md"
        pointer = "[Runtime](/infra/04-data/exampledb/docker-compose.yml)\n"
        self.assertEqual([], self.findings(pointer + "Connection setup.", path))
        self.assertIn(
            "runtime-version-literal",
            {f.code for f in self.findings(pointer + "ExampleDB 3.9.8", path)},
        )
        self.assertEqual(
            [],
            self.findings(
                "[Projection](/infra/tech-stack.versions.json)\nConnection setup.",
                path,
            ),
        )

    def test_real_active_cli_rejects_runtime_pin_and_accepts_authority_link(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            profiles = copy_registry_contract_fixture(root)
            registry = root / "infra/tech-stack.versions.json"
            registry.parent.mkdir(parents=True)
            registry.write_text(json.dumps({"entries": list(self.ENTRIES)}))
            document = root / "docs/05.operations/02.policies/9999-exampledb.md"
            document.parent.mkdir(parents=True)
            source = root / "infra/04-data/exampledb/docker-compose.yml"
            source.parent.mkdir(parents=True)
            source.write_text(
                "services:\n  exampledb:\n    image: vendor/exampledb:4.2.3\n"
            )
            today = datetime.datetime.now(datetime.UTC).date()
            review = today + datetime.timedelta(days=30)
            frontmatter = (
                '---\ntitle: "ExampleDB"\nversion: "1.0.0"\n'
                'type: "operation/policy"\nstatus: "active"\n'
                f'owner: "@fixture"\ndocument_scope:\n  subject: ExampleDB\n  layer: workspace\nupdated: "{today}"\n'
                'layer: "operations"\nartifact_id: "POL-9999"\n'
                f'created: "2026-09-19"\nnext_review_at: "{review}"\n'
                "---\n\n# ExampleDB\n\n"
            )
            pointer = "[Runtime](/infra/04-data/exampledb/docker-compose.yml)\n"
            body_prefix = (
                "## Overview\n\nExample policy.\n\n## Scope\n\nFixture.\n\n## Rules\n\n"
            )
            body_suffix = (
                "\n## Exceptions\n\nNone.\n\n## Related Documents\n\n- Fixture.\n"
            )
            document.write_text(
                wrap_document(
                    frontmatter
                    + body_prefix
                    + pointer
                    + "ExampleDB 3.9.8\n"
                    + body_suffix,
                    kind="policy",
                )
            )
            self.assertEqual(0, git(root, "add", ".").returncode)
            result = run_checker(root, "check-active", profiles=profiles)
            self.assertEqual(1, result.returncode, result.stdout + result.stderr)
            self.assertIn("runtime-version-literal", result.stdout)
            document.write_text(
                wrap_document(
                    frontmatter
                    + body_prefix
                    + pointer
                    + "Connection setup.\n"
                    + body_suffix,
                    kind="policy",
                )
            )
            result = run_checker(root, "check-active", profiles=profiles)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)

            runtime_readme = root / "infra/04-data/exampledb/README.md"
            runtime_readme.parent.mkdir(parents=True, exist_ok=True)
            readme_metadata = frontmatter.replace(
                'type: "operation/policy"', 'type: "common/readme"'
            )
            readme_metadata = readme_metadata.replace(
                'layer: "operations"\nartifact_id: "POL-9999"\n', ""
            ).replace(f'next_review_at: "{review}"\n', "")
            runtime_readme.write_text(
                wrap_document(
                    readme_metadata + pointer + "ExampleDB 3.9.8\n", kind="readme"
                )
            )
            unrelated = runtime_readme.parent / "private-config.md"
            unrelated.write_text("---\ninvalid: [\n")
            self.assertEqual(0, git(root, "add", ".").returncode)
            untracked = root / "infra/untracked/README.md"
            untracked.parent.mkdir(parents=True)
            untracked.write_text("---\ninvalid: [\n")
            result = run_checker(root, "check-active", profiles=profiles)
            self.assertEqual(1, result.returncode, result.stdout + result.stderr)
            self.assertIn(
                "infra/04-data/exampledb/README.md: runtime-version-literal",
                result.stdout,
            )
            runtime_readme.write_text(
                wrap_document(
                    readme_metadata + pointer + "Connection setup.\n", kind="readme"
                )
            )
            result = run_checker(root, "check-active", profiles=profiles)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_check_active_selects_an_approved_document(self) -> None:
        """An Architecture Description is `approved`, not `active`; moving it
        to the authority axis must not drop it from the active-document check."""

        counts = {}
        for status in ("draft", "approved"):
            with tempfile.TemporaryDirectory() as directory:
                root = pathlib.Path(directory)
                profiles = copy_registry_contract_fixture(root)
                document = root / "docs/01.requirements/0001-fixture.md"
                document.parent.mkdir(parents=True)
                document.write_text(
                    f'---\ntitle: "Fixture"\nstatus: "{status}"\n---\n\n# Fixture\n'
                )
                self.assertEqual(0, git(root, "add", ".").returncode)
                result = run_checker(root, "check-active", profiles=profiles)
                match = re.search(r"selected=(\d+)", result.stdout)
                self.assertIsNotNone(match, result.stdout + result.stderr)
                counts[status] = int(match.group(1))
        self.assertEqual(counts["draft"] + 1, counts["approved"])

    def test_active_general_readmes_and_architecture_decisions_are_checked(
        self,
    ) -> None:
        text = "[Runtime](/infra/tech-stack.versions.json)\nExampleDB 3.9.8\n"
        for path in (
            "README.md",
            "docs/README.md",
            "docs/02.architecture/01.descriptions/9999-exampledb.md",
            "docs/02.architecture/02.decisions/9999-exampledb.md",
        ):
            with self.subTest(path=path):
                self.assertIn(
                    "runtime-version-literal",
                    {f.code for f in self.findings(text, path)},
                )

    def test_each_component_needs_authority_coverage(self):
        entries = (
            *self.ENTRIES,
            {
                "component": "OtherDB",
                "images": ["vendor/other:8.7.6"],
                "compose_files": ["infra/other/docker-compose.yml"],
                "direct_source": True,
            },
        )
        record = metadata.Record(
            pathlib.Path("docs/02.architecture/01.descriptions/9999-platform.md"),
            {},
            "architecture",
        )
        with patch.object(
            heading_module, "_runtime_version_entries", return_value=entries
        ):
            body = (
                "ExampleDB 4.2.2 and OtherDB 8.7.5 runtime.\n"
                "[First](/infra/04-data/exampledb/docker-compose.yml)\n"
            )
            self.assertIn(
                "runtime-version-source-missing",
                {
                    f.code
                    for f in heading_module._runtime_version_findings(record, body)
                },
            )
            self.assertNotIn(
                "runtime-version-source-missing",
                {
                    f.code
                    for f in heading_module._runtime_version_findings(
                        record, body + "[Second](/infra/other/docker-compose.yml)"
                    )
                },
            )
            self.assertNotIn(
                "runtime-version-source-missing",
                {
                    f.code
                    for f in heading_module._runtime_version_findings(
                        record, body + "[Registry](/infra/tech-stack.versions.json)"
                    )
                },
            )

    def test_cross_subject_mentions_without_versions_add_no_source_obligation(self):
        entries = (
            *self.ENTRIES,
            {
                "component": "OtherDB",
                "images": ["vendor/other:8.7.6"],
                "compose_files": ["infra/other/docker-compose.yml"],
                "direct_source": True,
            },
        )
        record = metadata.Record(
            pathlib.Path("docs/02.architecture/01.descriptions/9999-platform.md"),
            {},
            "architecture",
        )
        with patch.object(
            heading_module, "_runtime_version_entries", return_value=entries
        ):
            self.assertEqual(
                [],
                heading_module._runtime_version_findings(
                    record,
                    "ExampleDB and OtherDB exchange data.\n"
                    "[First](/infra/04-data/exampledb/docker-compose.yml)\n",
                ),
            )

    def test_cross_subject_upgrade_literal_uses_document_context(self) -> None:
        entries = (
            {
                "component": "Airflow",
                "images": ["hy-home/airflow:3.3.1-keycloak"],
                "compose_files": ["infra/07-workflow/airflow/docker-compose.yml"],
                "direct_source": True,
            },
        )
        record = metadata.Record(
            pathlib.Path(
                "docs/05.operations/01.guides/03.identity-and-access/0079-application-auth-integration.md"
            ),
            {},
            "operation/guide",
        )
        with patch.object(
            heading_module, "_runtime_version_entries", return_value=entries
        ):
            findings = heading_module._runtime_version_findings(
                record,
                "Airflow provider integration.\n"
                "[Runtime](/infra/07-workflow/airflow/docker-compose.yml)\n"
                "Provider 0.9.0 upgrade requires permission repair.\n",
            )
        self.assertIn("runtime-version-literal", {item.code for item in findings})

    def test_owned_runtime_docs_reject_unlabelled_patch_literals(self) -> None:
        self.assertIn(
            "runtime-version-literal",
            {
                finding.code
                for finding in self.findings(
                    self.POINTER + "Secure mode is the default as of 4.2.3.\n"
                )
            },
        )

    def test_changed_runtime_literals_preserve_identity_and_multiplicity(self):
        record = metadata.Record(
            pathlib.Path("infra/04-data/exampledb/README.md"), {}, "common/readme"
        )
        base = self.POINTER + "ExampleDB 3.9.8\n"
        with patch.object(
            heading_module, "_runtime_version_entries", return_value=self.ENTRIES
        ):
            for current in (
                base + "ExampleDB 4.1.9\n",
                base + "ExampleDB 3.9.8\n",
                self.POINTER + "ExampleDB 4.1.9\n",
            ):
                self.assertIn(
                    "runtime-version-literal",
                    {
                        f.code
                        for f in heading_module._introduced_body_findings(
                            record, current, record, base, {"profiles": {}}
                        )
                    },
                )
            self.assertEqual(
                [],
                heading_module._introduced_body_findings(
                    record,
                    "ExampleDB 3.9.8\n" + self.POINTER,
                    record,
                    base,
                    {"profiles": {}},
                ),
            )

    def test_exception_reason_requires_explanation(self):
        for reason in (
            "x",
            ".",
            "TBD",
            "TODO",
            "   ",
            "____________",
            "TODO TODO TODO",
            "TBD placeholder TODO",
        ):
            body = (
                self.POINTER
                + "ExampleDB 3.9.8 <!-- runtime-version-exception: history — "
                + reason
                + " -->"
            )
            self.assertIn(
                "runtime-version-literal", {f.code for f in self.findings(body)}
            )
        for reason in (
            "required for the legacy restore format",
            "이전 백업 형식의 복원 호환성을 설명함",
        ):
            self.assertEqual(
                [],
                self.findings(
                    self.POINTER
                    + "ExampleDB 3.9.8 <!-- runtime-version-exception: compatibility — "
                    + reason
                    + " -->"
                ),
            )

    def test_calendar_dates_are_not_runtime_patch_literals(self) -> None:
        body = (
            self.POINTER
            + "ExampleDB review date: 2026.09.20, source audit completed.\n"
        )
        self.assertEqual([], self.findings(body))

    def test_smtp_status_codes_and_section_numbers_are_not_runtime_literals(
        self,
    ) -> None:
        for line in (
            "550 5.7.1 Relay not allowed",
            "The SMTP reply 5.7.1 means the relay was rejected.",
            "5.4.3 Verify the token role",
            "## 5.4.3 Verify the token role",
            "- 5.4.3 Verify the token role",
            "See section 5.4.3 for the token role.",
            "Repeat step 5.4.3 after the restart.",
            "See § 5.4.3.",
            "5.4.3 단계에서 토큰 역할을 확인한다.",
            "토큰 역할은 5.4.3 절을 따른다.",
        ):
            with self.subTest(line=line):
                self.assertEqual([], self.findings(self.POINTER + line + "\n"))
        for line in ("ExampleDB 3.9.8", "Upgrade ExampleDB to 3.9.8 in section 2."):
            with self.subTest(line=line):
                self.assertIn(
                    "runtime-version-literal",
                    {f.code for f in self.findings(self.POINTER + line + "\n")},
                )

    def test_nonnumeric_image_tags_do_not_turn_ordinary_prose_into_literals(
        self,
    ) -> None:
        entries = (
            {
                "component": "Gatus",
                "images": ["hy/gatus:local"],
                "compose_files": ["infra/06-observability/docker-compose.yml"],
                "direct_source": True,
            },
        )
        self.assertFalse(
            heading_module._runtime_literal_line(
                "Keep local validation evidence.", entries, owned_context=True
            )
        )

    def test_noncurated_compose_sources_cover_component_and_cross_subject_literals(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            sources = {
                "infra/04-data/cassandra/docker-compose.yml": (
                    "services:\n  cassandra:\n    image: cassandra:5.0.9\n"
                ),
                "infra/04-data/mongodb/docker-compose.yml": (
                    "services:\n  mongodb:\n    image: mongo:8.3.11-noble\n"
                ),
            }
            for relative, content in sources.items():
                source = root / relative
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text(content)
            self.assertEqual(0, git(root, "add", ".").returncode)

            cases = (
                (
                    "docs/05.operations/02.policies/15.labs/0025-cassandra.md",
                    "[Runtime](/infra/04-data/cassandra/docker-compose.yml)\n"
                    "Cassandra 5.0.8 compatibility boundary.\n",
                ),
                (
                    "docs/05.operations/01.guides/0001-auth.md",
                    "[Runtime](/infra/04-data/mongodb/docker-compose.yml)\n"
                    "MongoDB 8.3.9 migration boundary.\n",
                ),
            )
            for path, body in cases:
                record = metadata.Record(pathlib.Path(path), {}, "operation/policy")
                with self.subTest(path=path):
                    self.assertEqual(
                        {"runtime-version-literal"},
                        {
                            finding.code
                            for finding in heading_module._runtime_version_findings(
                                record, body, root
                            )
                        },
                    )

    def test_root_compose_variants_are_discovered_and_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            source = root / "compose.override.yml"
            source.write_text(
                "services:\n  exampledb:\n    image: vendor/exampledb:4.2.3\n"
            )
            self.assertEqual(0, git(root, "add", ".").returncode)
            self.assertEqual(
                (pathlib.Path("compose.override.yml"),),
                heading_module._runtime_tracked_sources(root),
            )
            record = metadata.Record(pathlib.Path("README.md"), {}, "common/readme")
            self.assertEqual(
                {"runtime-version-literal"},
                {
                    finding.code
                    for finding in heading_module._runtime_version_findings(
                        record,
                        "[Runtime](compose.override.yml)\nExampleDB 4.2.2.\n",
                        root,
                    )
                },
            )

            source.write_text(
                "services:\n  exampledb:\n    image: ${PRIVATE_EXAMPLE_IMAGE}\n"
            )
            with patch.dict(
                os.environ, {"PRIVATE_EXAMPLE_IMAGE": "vendor/exampledb:9.9.9"}
            ):
                self.assertEqual(
                    {"runtime-version-source-invalid"},
                    {
                        finding.code
                        for finding in heading_module._runtime_version_findings(
                            record,
                            "[Runtime](compose.override.yml)\nExampleDB runtime.\n",
                            root,
                        )
                    },
                )

    def test_unresolved_compose_image_authority_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            source = root / "infra/04-data/cassandra/docker-compose.yml"
            source.parent.mkdir(parents=True)
            source.write_text(
                "services:\n  cassandra:\n    image: ${PRIVATE_CASSANDRA_IMAGE}\n"
            )
            self.assertEqual(0, git(root, "add", ".").returncode)
            record = metadata.Record(
                pathlib.Path("infra/04-data/cassandra/README.md"),
                {},
                "common/readme",
            )
            self.assertEqual(
                {"runtime-version-source-invalid"},
                {
                    finding.code
                    for finding in heading_module._runtime_version_findings(
                        record,
                        "[Runtime](docker-compose.yml)\nCassandra runtime.\n",
                        root,
                    )
                },
            )

    def test_compose_merge_keys_remain_an_authored_runtime_source(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            source = root / "infra/09-platform-ops/opentofu/docker-compose.yml"
            source.parent.mkdir(parents=True)
            source.write_text(
                "x-runtime: &runtime\n"
                "  image: hy-home/opentofu:1.12.6-local\n"
                "services:\n"
                "  opentofu:\n"
                "    <<: *runtime\n"
            )
            self.assertEqual(0, git(root, "add", ".").returncode)
            record = metadata.Record(
                pathlib.Path("infra/09-platform-ops/opentofu/README.md"),
                {},
                "common/readme",
            )
            self.assertEqual(
                {"runtime-version-literal"},
                {
                    finding.code
                    for finding in heading_module._runtime_version_findings(
                        record,
                        "[Runtime](docker-compose.yml)\nOpenTofu 1.12.5.\n",
                        root,
                    )
                },
            )

    def test_inline_dockerfile_arg_defaults_are_authored_and_unresolved_fail_closed(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            source = root / "infra/09-platform-ops/opentofu/docker-compose.yml"
            source.parent.mkdir(parents=True)
            source.write_text(
                "services:\n"
                "  opentofu:\n"
                "    build:\n"
                "      context: .\n"
                "      dockerfile_inline: |\n"
                "        ARG TOFU_VERSION=1.12.6\n"
                "        FROM ghcr.io/opentofu/opentofu:${TOFU_VERSION}-minimal AS tofu\n"
                "        FROM alpine:3.22\n"
            )
            self.assertEqual(0, git(root, "add", ".").returncode)
            record = metadata.Record(
                pathlib.Path("infra/09-platform-ops/opentofu/README.md"),
                {},
                "common/readme",
            )
            self.assertEqual(
                {"runtime-version-literal"},
                {
                    finding.code
                    for finding in heading_module._runtime_version_findings(
                        record,
                        "[Runtime](docker-compose.yml)\nOpenTofu 1.12.5.\n",
                        root,
                    )
                },
            )

            source.write_text(
                "services:\n"
                "  opentofu:\n"
                "    build:\n"
                "      context: .\n"
                "      dockerfile_inline: |\n"
                "        ARG TOFU_VERSION\n"
                "        FROM ghcr.io/opentofu/opentofu:${TOFU_VERSION}-minimal\n"
            )
            with patch.dict(os.environ, {"TOFU_VERSION": "9.9.9"}):
                self.assertEqual(
                    {"runtime-version-source-invalid"},
                    {
                        finding.code
                        for finding in heading_module._runtime_version_findings(
                            record,
                            "[Runtime](docker-compose.yml)\nOpenTofu runtime.\n",
                            root,
                        )
                    },
                )

    def test_unmapped_dockerfile_runtime_has_direct_authority(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            source = root / "infra/buildonly/Dockerfile"
            source.parent.mkdir(parents=True)
            source.write_text("FROM vendor/buildonly:9.8.7\n")
            self.assertEqual(0, git(root, "add", ".").returncode)
            record = metadata.Record(
                pathlib.Path("infra/buildonly/README.md"), {}, "common/readme"
            )
            with patch.object(
                heading_module, "_runtime_version_entries", return_value=self.ENTRIES
            ):
                for body in (
                    "[Build](Dockerfile)\nvendor/buildonly:9.8.7",
                    "[Build](Dockerfile)\nBuildonly version: 9.8.6",
                ):
                    self.assertIn(
                        "runtime-version-literal",
                        {
                            f.code
                            for f in heading_module._runtime_version_findings(
                                record, body, root
                            )
                        },
                    )
                self.assertEqual(
                    [],
                    heading_module._runtime_version_findings(
                        record, "[Build](Dockerfile)\nBuild instructions.", root
                    ),
                )
                self.assertEqual(
                    [],
                    heading_module._runtime_version_findings(
                        record,
                        "[Registry](/infra/tech-stack.versions.json)\nBuild instructions.",
                        root,
                    ),
                )

    def test_build_source_defaults_are_authored_and_unresolved_args_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            source = root / "infra/buildonly/Dockerfile"
            source.parent.mkdir(parents=True)
            record = metadata.Record(
                pathlib.Path("infra/buildonly/README.md"), {}, "common/readme"
            )
            with patch.object(
                heading_module, "_runtime_version_entries", return_value=self.ENTRIES
            ):
                source.write_text(
                    "ARG BUILD_VERSION=9.8.7\nFROM vendor/buildonly:${BUILD_VERSION}\n"
                )
                self.assertEqual(0, git(root, "add", ".").returncode)
                findings = heading_module._runtime_version_findings(
                    record, "[Build](Dockerfile)\nvendor/buildonly:9.8.7", root
                )
                self.assertIn("runtime-version-literal", {f.code for f in findings})
                for content in (
                    "ARG BUILD_VERSION\nFROM vendor/buildonly:${BUILD_VERSION}\n",
                    "FROM vendor/buildonly:${BUILD_VERSION}\nARG BUILD_VERSION=9.8.7\n",
                ):
                    source.write_text(content)
                    self.assertIn(
                        "runtime-version-source-invalid",
                        {
                            f.code
                            for f in heading_module._runtime_version_findings(
                                record, "[Build](Dockerfile)", root
                            )
                        },
                    )

    def test_tracked_dockerfile_variants_are_covered_without_private_untracked_files(
        self,
    ):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            source = root / "infra/buildonly/dev.Dockerfile"
            source.parent.mkdir(parents=True)
            source.write_text(
                "FROM vendor/buildonly:9.8.7 AS Builder\nFROM builder AS Final\n"
            )
            self.assertEqual(0, git(root, "add", ".").returncode)
            source.with_name("private.Dockerfile").write_text("FROM ${PRIVATE_IMAGE}\n")
            source.with_name("Dockerfile").write_text("FROM ${PRIVATE_IMAGE}\n")
            record = metadata.Record(
                pathlib.Path("infra/buildonly/README.md"), {}, "common/readme"
            )
            with patch.object(
                heading_module, "_runtime_version_entries", return_value=self.ENTRIES
            ):
                self.assertIn(
                    "runtime-version-literal",
                    {
                        f.code
                        for f in heading_module._runtime_version_findings(
                            record, "[Build](dev.Dockerfile)\nBuildonly 9.8.7", root
                        )
                    },
                )
                self.assertEqual(
                    [],
                    heading_module._runtime_version_findings(
                        record, "[Build](dev.Dockerfile)\nBuild instructions.", root
                    ),
                )

    def test_failed_tracked_build_discovery_fails_closed(self):
        record = metadata.Record(
            pathlib.Path("infra/04-data/exampledb/README.md"), {}, "common/readme"
        )
        with (
            patch.object(
                heading_module, "_runtime_version_entries", return_value=self.ENTRIES
            ),
            patch.object(
                heading_module.subprocess,
                "run",
                return_value=heading_module.subprocess.CompletedProcess(
                    [], 128, b"", b"discovery unavailable"
                ),
            ),
        ):
            self.assertIn(
                "runtime-version-source-invalid",
                {
                    f.code
                    for f in heading_module._runtime_version_findings(
                        record, self.POINTER + "ExampleDB service."
                    )
                },
            )

    def test_runtime_validation_under_inherited_gate_root_descriptor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.assertEqual(0, git(root, "init").returncode)
            source = root / "infra/buildonly/Dockerfile"
            source.parent.mkdir(parents=True)
            source.write_text("FROM vendor/buildonly:9.8.7\n")
            (root / "infra/tech-stack.versions.json").write_text(
                json.dumps({"entries": list(self.ENTRIES)})
            )
            self.assertEqual(0, git(root, "add", ".").returncode)
            descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                program = """import pathlib, sys
from scripts.lib.document_governance.metadata.heading import _runtime_version_findings
from scripts.lib.document_governance.metadata.profile import Record
root = pathlib.Path('/proc/self/fd/' + sys.argv[1])
record = Record(pathlib.Path('infra/buildonly/README.md'), {}, 'common/readme')
findings = _runtime_version_findings(record, '[Build](Dockerfile)\\nBuildonly 9.8.7', root)
assert {f.code for f in findings} == {'runtime-version-literal'}, findings
"""
                result = subprocess.run(
                    [sys.executable, "-c", program, str(descriptor)],
                    cwd=ROOT,
                    check=False,
                    pass_fds=(*gate_root_pass_fds(ROOT), descriptor),
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            finally:
                os.close(descriptor)


class DeclaredLanguageBodyTests(unittest.TestCase):
    """A changed body may not introduce a language mismatch."""

    KOREAN = (
        "\n이 요구사항은 운영자가 서비스 상태를 한 곳에서 확인해야 한다는 요구를 "
        "설명합니다. 설명 문장은 모두 한국어로 작성되어 있습니다.\n"
    )
    ENGLISH = (
        "\nThis requirement describes why an operator needs one place to read "
        "service state. Every sentence here is written in English.\n"
    )

    @classmethod
    def setUpClass(cls) -> None:
        cls.profiles = current_profiles()

    def introduced(self, current: str, base: str | None) -> set[str]:
        record = metadata.Record(
            pathlib.Path("docs/01.requirements/0001-body-fixture.md"),
            {
                **common_fixture_metadata(
                    self.profiles["_registry"], "requirements-package"
                ),
                "profile_id": "requirements-package",
                "artifact_id": "REQ-0001",
                "artifact_type": "requirements-package",
                "parent_ids": [],
                "created": "2026-08-01",
                "updated": "2026-08-01",
            },
            "requirements-package",
            frontmatter_present=True,
        )
        return {
            item.code
            for item in metadata._introduced_body_findings(
                record,
                wrap_document(REQUIREMENT_TARGET_BODY + current, kind="requirement"),
                record if base is not None else None,
                None
                if base is None
                else wrap_document(REQUIREMENT_TARGET_BODY + base, kind="requirement"),
                self.profiles,
            )
        }

    def test_new_body_in_the_undeclared_language_is_introduced(self) -> None:
        self.assertIn("document-language-mismatch", self.introduced(self.KOREAN, None))

    def test_new_body_in_the_declared_language_passes(self) -> None:
        self.assertNotIn(
            "document-language-mismatch", self.introduced(self.ENGLISH, None)
        )

    def test_existing_mismatch_is_not_newly_introduced(self) -> None:
        self.assertNotIn(
            "document-language-mismatch",
            self.introduced(self.KOREAN + "\n추가 문장입니다.\n", self.KOREAN),
        )

    def test_lifecycle_body_check_judges_existing_language(self) -> None:
        from scripts.lib.document_governance.lifecycle import contract

        record = metadata.Record(
            pathlib.Path("docs/01.requirements/0001-body-fixture.md"),
            {
                **common_fixture_metadata(
                    self.profiles["_registry"], "requirements-package"
                ),
                "profile_id": "requirements-package",
                "artifact_id": "REQ-0001",
                "artifact_type": "requirements-package",
                "parent_ids": [],
                "created": "2026-08-01",
                "updated": "2026-08-01",
            },
            "requirements-package",
            frontmatter_present=True,
        )
        text = wrap_document(REQUIREMENT_TARGET_BODY + self.KOREAN, kind="requirement")
        codes = {
            item.code
            for item in metadata.validate_body_contract(
                record, text, self.profiles, True
            )
        }
        self.assertIn("document-language-mismatch", codes)
        self.assertIn(
            "document-language-mismatch",
            {
                item.code
                for item in contract.metadata.validate_body_contract(
                    record, text, self.profiles, True
                )
            },
        )
        self.assertFalse(hasattr(contract, "_CHANGED_ONLY_BODY_CODES"))


class SubsectionContractTests(unittest.TestCase):
    """A profile can declare the H3 sections of each H2."""

    PROFILE: ClassVar[dict[str, object]] = {
        "required_sections": ("Alpha", "Beta"),
        "ordered_sections": True,
        "nonempty_sections": True,
        "required_subsections": {"Alpha": ("First", "Second")},
        "optional_subsections": {"Alpha": ("Extra",)},
    }
    VALID = (
        "# Title\n\n## Alpha\n\n### First\n\nOne.\n\n### Second\n\nTwo.\n\n"
        "## Beta\n\nThree.\n"
    )

    def record(self) -> object:
        return metadata.Record(
            pathlib.Path("docs/01.requirements/0001-body-fixture.md"),
            {"profile_id": "fixture", "status": "active"},
            "fixture",
            frontmatter_present=True,
        )

    def codes(self, text: str) -> list[str]:
        return [
            finding.code
            for finding in heading_module._registered_section_findings(
                self.record(), text, self.PROFILE
            )
        ]

    def test_declared_subsections_pass(self) -> None:
        self.assertEqual([], self.codes(self.VALID))
        optional = self.VALID.replace("## Beta", "### Extra\n\nOptional.\n\n## Beta")
        self.assertEqual([], self.codes(optional))

    def test_comments_do_not_make_an_optional_placeholder_substantive(self) -> None:
        for body in (
            "N/A <!-- author note -->",
            "<!-- author note --> TODO",
            "TBD <!-- a note\ncontinues here -->",
            "- <!-- author note -->",
            "N/A\n\n<!-- unclosed block comment",
            "N/A\n\n> <!-- note inside a quote -->",
            "N/A\n\n- <!-- note inside a bullet -->",
        ):
            with self.subTest(body=body):
                text = self.VALID.replace("## Beta", f"### Extra\n\n{body}\n\n## Beta")
                self.assertIn("body-section-placeholder", self.codes(text))

    def test_optional_section_keeps_visible_explanation_and_examples(self) -> None:
        for body in (
            "<!-- note --> No rollback applies because the check is read-only.",
            "N/A\n\n```text\n### Example\nactual output\n```",
            "N/A\n\n> This command only reads service state.",
            "N/A <!-- looks like an inline comment\n\nVisible text -->",
            "    N/A",
        ):
            with self.subTest(body=body):
                text = self.VALID.replace("## Beta", f"### Extra\n\n{body}\n\n## Beta")
                self.assertEqual([], self.codes(text))

    def test_subsection_violations_are_reported(self) -> None:
        cases = {
            "body-subheading-missing": self.VALID.replace("### Second\n\nTwo.\n\n", ""),
            "body-subheading-order": self.VALID.replace(
                "### First\n\nOne.\n\n### Second\n\nTwo.",
                "### Second\n\nTwo.\n\n### First\n\nOne.",
            ),
            "body-subheading-forbidden": self.VALID.replace(
                "## Beta", "### Stray\n\nNo.\n\n## Beta"
            ),
            "body-subheading-duplicate": self.VALID.replace(
                "## Beta", "### First\n\nAgain.\n\n## Beta"
            ),
            "body-section-placeholder": self.VALID.replace("One.", "N/A"),
        }
        for code, text in cases.items():
            with self.subTest(code=code):
                self.assertIn(code, self.codes(text))

    def test_fenced_subheading_does_not_count(self) -> None:
        fenced = self.VALID.replace("### Second\n\nTwo.", "```text\n### Second\n```")
        self.assertIn("body-subheading-missing", self.codes(fenced))

    def test_commented_headings_cannot_supply_or_duplicate_sections(self) -> None:
        hidden = self.VALID.replace(
            "### Second\n\nTwo.", "<!-- example\n### Second\nTwo.\n-->"
        )
        self.assertIn("body-subheading-missing", self.codes(hidden))
        hidden_parent = self.VALID.replace(
            "## Beta\n\nThree.", "<!-- example\n## Beta\nThree.\n-->"
        )
        self.assertIn("body-heading-missing", self.codes(hidden_parent))
        self.assertEqual(
            [], self.codes(self.VALID + "\n<!-- example\n## Beta\n### First\n-->\n")
        )

    def test_a_quoted_or_list_nested_example_does_not_supply_an_h3(self) -> None:
        for example in (
            "> ### Second\n> Two.",
            "- Example\n\n  ### Second\n\n  Two.",
        ):
            with self.subTest(example=example):
                text = self.VALID.replace("### Second\n\nTwo.", example)
                self.assertIn("body-subheading-missing", self.codes(text))


class RegisteredTableContractTests(unittest.TestCase):
    """W03-A: a role whose template declares a table has it enforced.

    Only `spec_packages.py` and the README Documents check used to read a
    table contract, so a postmortem action table or a glossary table of the
    wrong width, order or value passed.
    """

    TARGETS: ClassVar[dict[str, str]] = {
        "postmortem": "docs/05.operations/04.incidents/2026/inc-0002-airflow-keycloak-native-auth/postmortem.md",
        "governance-vocabulary": ".agents/knowledge/glossary.md",
        "incident": "docs/05.operations/04.incidents/2026/inc-0002-airflow-keycloak-native-auth/incident.md",
        "runbook": "docs/05.operations/03.runbooks/15.labs/0092-wiremock.md",
    }
    HEADERS: ClassVar[dict[str, str]] = {
        "postmortem": "| Action | Owner | Condition | Evidence |",
        "governance-vocabulary": "| Term | Definition | Not to Confuse | Policy Owner |",
        "incident": "| Action | Owner | Condition | Evidence |",
        "runbook": "| Step | Action | Expected Result | On Failure |",
    }
    ROW = "| @buenhyden | 완료 | "

    @classmethod
    def setUpClass(cls) -> None:
        cls.profiles = current_profiles()

    def _body(self, profile_id: str) -> str:
        text = (ROOT / self.TARGETS[profile_id]).read_text(encoding="utf-8")
        return compact_payload(text).split("\n---\n", 1)[1]

    def _table_codes(self, profile_id: str, body: str) -> list[str]:
        record = metadata.Record(
            pathlib.Path(self.TARGETS[profile_id]),
            common_fixture_metadata(
                self.profiles["_registry"], profile_id, path=self.TARGETS[profile_id]
            ),
            profile_id,
            frontmatter_present=True,
        )
        return [
            item.code
            for item in heading_module.validate_body_contract(
                record,
                wrap_document(
                    body,
                    kind=self.profiles["_registry"].common["document_core"][
                        "profile_bindings"
                    ][profile_id]["kind"],
                ),
                self.profiles,
                False,
            )
            if item.code.startswith("table-")
        ]

    def _mutate(self, profile_id: str, old: str, new: str) -> str:
        body = self._body(profile_id)
        self.assertIn(old, body)
        return body.replace(old, new, 1)

    def test_the_current_tables_pass(self) -> None:
        for profile_id in self.TARGETS:
            with self.subTest(profile=profile_id):
                body = self._body(profile_id)
                self.assertEqual([], self._table_codes(profile_id, body))

    def test_a_wrong_table_width_is_rejected(self) -> None:
        for profile_id, header in self.HEADERS.items():
            with self.subTest(profile=profile_id):
                narrower = header.rsplit(" | ", 1)[0] + " |"
                body = self._mutate(profile_id, header, narrower)
                codes = self._table_codes(profile_id, body)
                self.assertIn("table-header-invalid", codes)

    def test_a_wrong_column_order_is_rejected(self) -> None:
        swapped = {
            "postmortem": "| Owner | Action | Condition | Evidence |",
            "governance-vocabulary": "| Definition | Term | Not to Confuse | Policy Owner |",
            "incident": "| Owner | Action | Condition | Evidence |",
            "runbook": "| Action | Step | Expected Result | On Failure |",
        }
        for profile_id, header in self.HEADERS.items():
            with self.subTest(profile=profile_id):
                body = self._mutate(profile_id, header, swapped[profile_id])
                codes = self._table_codes(profile_id, body)
                self.assertIn("table-header-invalid", codes)

    def test_a_missing_core_table_is_rejected(self) -> None:
        body = self._body("postmortem")
        lines = body.split("\n")
        start = lines.index(self.HEADERS["postmortem"])
        end = start
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        body = "\n".join([*lines[:start], "No action table.", *lines[end:]])
        self.assertIn("table-missing", self._table_codes("postmortem", body))

    def test_a_missing_incident_core_table_is_rejected(self) -> None:
        body = self._body("incident")
        lines = body.split("\n")
        start = lines.index(self.HEADERS["incident"])
        end = start
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        body = "\n".join([*lines[:start], "No action table.", *lines[end:]])
        self.assertIn("table-missing", self._table_codes("incident", body))

    def test_a_document_reference_table_beside_the_core_table_is_kept(self) -> None:
        own = "| Command | Effect |\n| --- | --- |\n| `status` | 상태 확인 |\n\n"
        body = self._mutate(
            "incident", self.HEADERS["incident"], own + self.HEADERS["incident"]
        )
        self.assertEqual([], self._table_codes("incident", body))

    def test_a_table_sharing_core_labels_with_other_columns_is_rejected(self) -> None:
        other = "| Action | Effect |\n| --- | --- |\n| 조치 | 결과 |\n\n"
        body = self._mutate(
            "incident", self.HEADERS["incident"], other + self.HEADERS["incident"]
        )
        self.assertIn("table-header-invalid", self._table_codes("incident", body))

    def _without_core_rows(self, profile_id: str) -> str:
        lines = self._body(profile_id).split("\n")
        start = lines.index(self.HEADERS[profile_id]) + 2
        end = start
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        return "\n".join([*lines[:start], *lines[end:]])

    def test_a_runbook_keeps_its_reference_table_beside_the_steps_table(self) -> None:
        body = self._body("runbook")
        self.assertIn("| Command | Effect |", body)
        self.assertEqual([], self._table_codes("runbook", body))

    def test_a_reference_table_without_the_core_table_is_missing(self) -> None:
        lines = self._body("runbook").split("\n")
        start = lines.index(self.HEADERS["runbook"])
        end = start
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        body = "\n".join([*lines[:start], *lines[end:]])
        self.assertIn("| Command | Effect |", body)
        self.assertIn("table-missing", self._table_codes("runbook", body))

    def test_a_reference_table_beside_an_empty_core_table_is_rejected(self) -> None:
        body = self._without_core_rows("runbook")
        self.assertIn("| Command | Effect |", body)
        self.assertIn("table-core-empty", self._table_codes("runbook", body))

    def test_an_unbound_role_still_rejects_a_table_sharing_no_label(self) -> None:
        own = "| Command | Effect |\n| --- | --- |\n| `status` | 상태 |\n\n"
        header = self.HEADERS["governance-vocabulary"]
        body = self._mutate("governance-vocabulary", header, own + header)
        self.assertIn(
            "table-header-invalid", self._table_codes("governance-vocabulary", body)
        )

    def test_a_core_table_with_only_its_header_is_accepted(self) -> None:
        for role in ("incident", "postmortem"):
            with self.subTest(role=role):
                lines = self._body(role).split("\n")
                start = lines.index(self.HEADERS[role]) + 2
                end = start
                while end < len(lines) and lines[end].startswith("|"):
                    end += 1
                body = "\n".join([*lines[:start], *lines[end:]])
                self.assertEqual([], self._table_codes(role, body))

    def test_a_row_of_the_wrong_width_is_rejected(self) -> None:
        body = self._mutate("postmortem", self.ROW, self.ROW + "extra | ")
        self.assertIn("table-row-width", self._table_codes("postmortem", body))

    def test_registered_table_requires_a_matching_markdown_delimiter(self) -> None:
        for delimiter, expected in (
            ("", ["table-delimiter-invalid"]),
            ("| --- | --- | --- |\n", ["table-delimiter-invalid"]),
            ("| invalid | --- | --- | --- |\n", ["table-delimiter-invalid"]),
            ("| \u00a0--- | --- | --- | --- |\n", ["table-delimiter-invalid"]),
            ("| :--- | ---: | :---: | --- |\n", []),
            (":--- | ---: | :---: | ---\n", []),
        ):
            with self.subTest(delimiter=delimiter):
                body = self._mutate(
                    "postmortem", "| --- | --- | --- | --- |\n", delimiter
                )
                self.assertEqual(expected, self._table_codes("postmortem", body))

    def test_a_disallowed_cell_value_is_rejected(self) -> None:
        for cell in ("", "TBD", "{{TRACKING_ID}}"):
            with self.subTest(cell=cell):
                body = self._mutate("postmortem", self.ROW, f"| @buenhyden | {cell} | ")
                codes = self._table_codes("postmortem", body)
                self.assertIn("table-value-invalid", codes)
