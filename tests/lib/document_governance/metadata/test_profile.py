"""Profile, Registry, frontmatter, and template-role tests."""

from __future__ import annotations

import pathlib
import re
import tempfile
import unittest

from scripts.lib.document_governance import metadata_contract
from scripts.lib.document_governance.common_document import load_contract, payload_text
from scripts.lib.document_governance.metadata import heading as heading_module
from scripts.lib.document_governance.metadata import profile as profile_module
from scripts.lib.document_governance.registry import (
    _declares_provider_binding,
    document_type,
    normalize_profile_frontmatter,
)
from tests.lib.document_governance.metadata._support import (
    REGISTRY,
    ROOT,
    body_with_headings,
    common_fixture_metadata,
    current_profiles,
    metadata,
    write_doc,
)


class SharedFrontmatterExtractionTests(unittest.TestCase):
    def test_metadata_checker_uses_the_shared_frontmatter_parser(self) -> None:
        from scripts.lib.document_governance import frontmatter

        self.assertIs(frontmatter.read_frontmatter_values, metadata.parse_frontmatter)
        self.assertIs(
            frontmatter.parse_frontmatter_text, metadata._parse_frontmatter_text
        )


class FrontmatterParsingTests(unittest.TestCase):
    def test_valid_yaml_frontmatter_is_parsed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "valid.md"
            write_doc(path, {"status": "active", "parent_ids": ["PRD-001"]})
            self.assertEqual(
                {"status": "active", "parent_ids": ["PRD-001"]},
                metadata.parse_frontmatter(path),
            )

    def test_missing_frontmatter_returns_empty_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "README.md"
            write_doc(path, None)
            self.assertEqual({}, metadata.parse_frontmatter(path))

    def test_invalid_yaml_frontmatter_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "invalid.md"
            path.write_text("---\nstatus: [active\n---\n# Invalid\n", encoding="utf-8")
            with self.assertRaises(metadata.FrontmatterError):
                metadata.parse_frontmatter(path)

    def test_duplicate_yaml_key_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "duplicate.md"
            path.write_text(
                "---\nstatus: active\nstatus: completed\n---\n", encoding="utf-8"
            )
            with self.assertRaises(metadata.FrontmatterError):
                metadata.parse_frontmatter(path)

    def test_unhashable_yaml_mapping_key_is_normalized(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "unhashable.md"
            path.write_text("---\n? [a, b]: c\n---\n", encoding="utf-8")
            with self.assertRaises(metadata.FrontmatterError) as context:
                metadata.parse_frontmatter(path)
            self.assertEqual("malformed-yaml", context.exception.code)


class CurrentRegistryContractTests(unittest.TestCase):
    def test_current_requirement_packages_load(self) -> None:
        # The full-profile metadata gate owns the real-tree contract run.
        from scripts.lib.document_governance.requirements import (
            load_requirement_packages,
        )

        self.assertTrue(load_requirement_packages(ROOT / "docs/01.requirements"))


class TemplateRoleInferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = metadata_contract.load_registry(REGISTRY)
        cls.profiles = metadata_contract.build_registry_profiles(cls.registry)

    def test_registered_targets_have_one_exact_role(self) -> None:
        token_values = {
            "number": "0901",
            "package_number": "0901",
            "task_number": "0001",
            "year": "2026",
            "member_number": "0001",
            "domain": "00-workspace",
            "stage": "03.specs",
            "slug": "fixture",
            "hook_slug": "fixture",
            "category": "audits",
            "subpath": "01-gateway/traefik",
        }

        def witness(pattern: str) -> str:
            return re.sub(
                r"\{(?P<name>[a-z_]+)(?::4)?\}",
                lambda match: token_values[match.group("name")],
                pattern,
            )

        for role_name, role in self.registry.template_roles.items():
            for profile_id in role["profiles"]:
                path_text = witness(
                    str(self.registry.profiles[profile_id]["path_pattern"])
                )
                with self.subTest(role=role_name, profile=profile_id, path=path_text):
                    self.assertEqual(
                        role_name,
                        profile_module.classify_template_role(
                            pathlib.Path(path_text), profile_id, self.profiles
                        ),
                    )

    def test_workspace_guides_route_only_their_exact_profile(self) -> None:
        # Each workspace guide has its own numbered profile and template.
        routes = {
            "ws-environment-spec": "docs/00.workspace/05.environment/0001-onboarding.md",
            "ws-maintenance-guide": "docs/00.workspace/06.maintenance/0001-harness-maintenance.md",
        }
        # Check the projection itself as well as Registry-backed matching, so
        # the Registry's outer classifier cannot conceal crossed member routes.
        projected_only = {
            key: value for key, value in self.profiles.items() if key != "_registry"
        }
        for adapted in (self.profiles, projected_only):
            for profile_id, path in routes.items():
                with self.subTest(registry="_registry" in adapted, profile=profile_id):
                    self.assertEqual(
                        self.registry.profiles[profile_id]["template_id"],
                        profile_module.classify_template_role(
                            pathlib.Path(path), profile_id, adapted
                        ),
                    )
                    for wrong_profile in {*routes, "workspace-unregistered"} - {
                        profile_id
                    }:
                        with self.subTest(wrong_profile=wrong_profile):
                            self.assertEqual(
                                [],
                                profile_module.matching_template_roles(
                                    pathlib.Path(path), wrong_profile, adapted
                                ),
                            )
                    with self.assertRaises(profile_module.ProfileError):
                        profile_module.classify_template_role(
                            pathlib.Path(path).with_name("unregistered.md"),
                            profile_id,
                            adapted,
                        )

    def test_legacy_single_profile_fixture_still_routes(self) -> None:
        profiles = {
            "template_roles": {
                "fixture/guide": {
                    "artifact_profile": "fixture",
                    "target_globs": ["docs/fixture/*.md"],
                }
            }
        }
        self.assertEqual(
            "fixture/guide",
            profile_module.classify_template_role(
                pathlib.Path("docs/fixture/guide.md"), "fixture", profiles
            ),
        )
        with self.assertRaises(profile_module.ProfileError):
            profile_module.classify_template_role(
                pathlib.Path("docs/fixture/guide.md"), "other", profiles
            )

    def test_changed_workspace_guides_consume_the_registered_body_contract(
        self,
    ) -> None:
        for profile_id, path in (
            (
                "ws-environment-spec",
                "docs/00.workspace/05.environment/0001-onboarding.md",
            ),
            (
                "ws-maintenance-guide",
                "docs/00.workspace/06.maintenance/0001-harness-maintenance.md",
            ),
        ):
            path = pathlib.Path(path)
            text = (ROOT / path).read_text(encoding="utf-8")
            record = metadata._record_from_text(path, text, profiles=self.profiles)
            first = "#### " + self.registry.profiles[profile_id]["required_sections"][0]
            with self.subTest(profile=profile_id):
                self.assertEqual(profile_id, record.artifact_type)
                self.assertIn(first, text)
                self.assertEqual(
                    [],
                    metadata.validate_body_contract(
                        record, text, self.profiles, changed_boundary=True
                    ),
                )
                self.assertIn(
                    "body-heading-missing",
                    {
                        item.code
                        for item in metadata.validate_body_contract(
                            record,
                            text.replace(first, "#### Unsupported", 1),
                            self.profiles,
                            changed_boundary=True,
                        )
                    },
                )

    def test_common_readme_role_covers_every_additional_registered_path(self) -> None:
        readme = self.registry.profiles["readme"]
        for path_text in readme["additional_paths"]:
            with self.subTest(path=path_text):
                self.assertEqual(
                    "common/readme",
                    profile_module.classify_template_role(
                        pathlib.Path(path_text), "readme", self.profiles
                    ),
                )

    def test_common_readme_role_rejects_unregistered_routes(self) -> None:
        for path_text in (
            "docs/not-a-stage/README.md",
            "docs/02.architecture/unknown/README.md",
        ):
            with (
                self.subTest(path=path_text),
                self.assertRaises(profile_module.ProfileError),
            ):
                profile_module.classify_template_role(
                    pathlib.Path(path_text), "readme", self.profiles
                )


class TemplateMetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from scripts.lib.document_governance.registry import load_registry

        cls.profiles = current_profiles()
        cls.registry = load_registry(REGISTRY)

    def test_task_2_forms_match_their_registered_required_heading_envelopes(
        self,
    ) -> None:
        for role_name, role in self.registry.template_roles.items():
            with self.subTest(role=role_name):
                source = ROOT / str(role["source"])
                if source.suffix != ".md":
                    continue
                profile = self.registry.profiles[str(role["profiles"][0])]
                text = source.read_text(encoding="utf-8")
                self.assertEqual(
                    {f"## {title}" for title in load_contract()["headings"]},
                    {line for line in text.splitlines() if line.startswith("## ")},
                )
                headings = [
                    line
                    for line in payload_text(text).splitlines()
                    if line.startswith("## ")
                ]
                if role.get("native_source"):
                    self.assertEqual(
                        {"## Native Payload", "## Consumption"}, set(headings)
                    )
                    continue
                required = [f"## {item}" for item in profile["required_sections"]]
                optional = [f"## {item}" for item in profile["optional_sections"]]
                self.assertLessEqual(set(required), set(headings))
                self.assertLessEqual(set(headings), set(required) | set(optional))

    def test_audit_has_a_distinct_registered_form(self) -> None:
        role = self.registry.template_roles["reference/audit-pack"]
        self.assertEqual(("audit",), role["profiles"])
        self.assertTrue((ROOT / role["source"]).read_bytes())

    def test_task_has_one_registered_source(self) -> None:
        roles = self.registry.template_roles
        task_sources = [
            role["source"] for role in roles.values() if "task" in role["profiles"]
        ]
        self.assertEqual(
            ["docs/99.templates/02.templates/03.specs/task.template.md"],
            task_sources,
        )

    def test_governance_policy_profile_binds_policy_body(self) -> None:
        profile = self.registry.profiles["governance-policy"]
        self.assertEqual(
            ("Purpose and Scope", "Rules", "Enforcement", "Ownership"),
            profile["required_sections"],
        )
        self.assertFalse(profile["free_form_sections"])
        # The policy profile's own path is the live governance-policy body.
        path = pathlib.Path(".agents/governance/bootstrap.md")
        record = metadata.Record(
            path,
            common_fixture_metadata(self.registry, "governance-policy", path=path),
            "governance-policy",
            frontmatter_present=True,
        )

        def section_codes(body: str) -> list[str]:
            return [
                finding.code
                for finding in heading_module._registered_section_findings(
                    record, payload_text(body), profile
                )
            ]

        text = (ROOT / path).read_text(encoding="utf-8")
        self.assertEqual([], section_codes(text))
        self.assertEqual(
            [],
            section_codes(
                body_with_headings(
                    "## Purpose and Scope",
                    "### Objective",
                    "### Applies To",
                    "## Rules",
                    "### Requirements",
                    "### Exceptions",
                    "## Enforcement",
                    "### Mechanisms",
                    "### Limits",
                    "## Ownership",
                    "### Owner",
                    "### Review Triggers",
                )
            ),
        )
        self.assertIn(
            "body-heading-missing",
            section_codes(
                body_with_headings(
                    "## Purpose and Scope",
                    "### Objective",
                    "### Applies To",
                    "## Rules",
                    "### Requirements",
                    "### Exceptions",
                    "## Enforcement",
                    "### Mechanisms",
                    "### Limits",
                )
            ),
        )
        self.assertIn(
            "body-heading-missing",
            section_codes(body_with_headings("## Purpose", "## Rules")),
        )
        approval = (
            ROOT / "docs/00.workspace/04.quality/0001-approval-boundaries.md"
        ).read_text(encoding="utf-8")
        for label in ("Core Rules", "Shared-worktree Safeguards", "Protected Surfaces"):
            self.assertIn(f"**{label}**", approval)

    def test_registered_templates_declare_profile_ids_without_target_paths(
        self,
    ) -> None:
        for role_name, role in self.registry.template_roles.items():
            source = ROOT / str(role["source"])
            with self.subTest(role=role_name):
                self.assertTrue(source.is_file())
                if source.suffix != ".md":
                    continue
                profile = self.registry.profiles[str(role["profiles"][0])]
                if role.get("native_source"):
                    definition = metadata.parse_frontmatter(source)
                    self.assertEqual("common/template-source", definition["type"])
                    self.assertEqual(role_name, definition["template_id"])
                    self.assertEqual("template", definition["document_scope"]["layer"])
                    source = ROOT / role["native_source"]
                    self.assertTrue(source.is_file())
                    if source.suffix != ".md":
                        continue
                values = normalize_profile_frontmatter(
                    metadata.parse_frontmatter(source), profile
                )
                if _declares_provider_binding(profile):
                    # A provider runtime owns this binding, so it carries no type.
                    self.assertIn("name", values)
                    self.assertIn("description", values)
                    self.assertIsNone(values.get("type"))
                    continue
                self.assertEqual(
                    document_type(str(role["profiles"][0])), values.get("type")
                )
                text = source.read_text(encoding="utf-8")
                if role.get("native_source"):
                    continue
                for target_prefix in (
                    "docs/01.requirements/",
                    "docs/02.architecture/",
                    "docs/03.specs/",
                    "docs/05.operations/",
                    "docs/90.references/",
                    "docs/98.archive/",
                ):
                    self.assertNotIn(target_prefix, text)

    def test_registered_markdown_templates_cover_profile_section_contracts(
        self,
    ) -> None:
        for role_name, role in self.registry.template_roles.items():
            source = ROOT / str(role["source"])
            if source.suffix != ".md":
                continue
            profile = self.registry.profiles[str(role["profiles"][0])]
            text = payload_text(source.read_text(encoding="utf-8"))
            headings = {
                line.removeprefix("## ")
                for line in text.splitlines()
                if line.startswith("## ")
            }
            with self.subTest(role=role_name):
                if role.get("native_source"):
                    self.assertEqual({"Native Payload", "Consumption"}, headings)
                else:
                    self.assertLessEqual(set(profile["required_sections"]), headings)
                self.assertEqual(
                    1, sum(line.startswith("# ") for line in text.splitlines())
                )

    def test_readme_template_uses_registered_minimum_envelope(self) -> None:
        path_text = "docs/99.templates/02.templates/93.common/readme-stage.template.md"
        values = metadata.parse_frontmatter(ROOT / path_text)
        self.assertEqual(
            {
                "title": "{{TITLE}}",
                "version": "0.1.0",
                "type": "common/readme",
                "status": "active",
                "owner": "{{OWNER}}",
                "document_scope": {
                    "subject": "{{DOCUMENT_SUBJECT}}",
                    "layer": "workspace",
                },
                "updated": "{{UPDATED}}",
                "layer": "{{LAYER}}",
            },
            values,
        )

    def test_governance_template_source_rejects_typed_leaf_metadata(self) -> None:
        record = metadata.Record(
            pathlib.Path(
                "docs/99.templates/02.templates/91.agent-governance/README.md"
            ),
            {
                "status": "draft",
                "artifact_id": "template-source:invalid",
                "artifact_type": "template-source",
                "parent_ids": [],
            },
            "template-source",
            frontmatter_present=True,
        )
        codes = {
            finding.code
            for finding in metadata.validate_record(
                record,
                self.profiles,
                metadata.build_manifest([record]),
            )
        }
        self.assertIn("type-inappropriate-key", codes)
