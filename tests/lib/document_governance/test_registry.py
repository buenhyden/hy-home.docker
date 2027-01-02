from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from collections.abc import Callable
from unittest import mock

from jsonschema import Draft202012Validator

import scripts.lib.document_governance.registry as registry_module
from scripts.lib.document_governance import metadata_validator
from scripts.lib.document_governance.common_document import wrap_document
from scripts.lib.document_governance.metadata_validator import (
    Record,
    _parse_frontmatter_text,
    build_manifest,
    build_registry_profiles,
    infer_artifact_type,
    validate_body_contract,
    validate_record,
)
from scripts.lib.document_governance.registry import (
    DEFAULT_REGISTRY,
    TEMPLATE_DEFINITION_FIELDS,
    TEMPLATE_ROLE_KEYS,
    RegistryError,
    _declares_provider_binding,
    _path_patterns_overlap,
    classify_path,
    document_type,
    load_registry,
    resolve_template_placeholders,
    validate_frontmatter,
    validate_registry,
)
from scripts.lib.document_governance.semver import NUMERIC_VERSION
from scripts.lib.document_governance.taxonomy import validate_stable_identity


def _child_env() -> dict[str, str]:
    """Environment for a CLI this test spawns itself.

    The CI gate exports `HYHOME_CI_GATE_ROOT` pointing at its sealed
    `/proc/self/fd/N` root. A child started here is not a gate invocation, and
    the CLIs reject that root as invalid and exit 1 instead of the status the
    test asserts. The variable is therefore dropped for children this test owns.
    It surfaced on 2026-08-29, the first time these suites were executed by a
    gate at all; standalone runs never set it.
    """

    environment = dict(os.environ)
    environment.pop("HYHOME_CI_GATE_ROOT", None)
    return environment


ROOT = pathlib.Path(__file__).resolve().parents[3]

_SPEC_SOURCE = """---
title: "Fixture Spec"
version: "0.1.0"
type: "sdlc/spec"
status: "draft"
owner: "@fixture"
updated: "2026-09-04"
layer: "specs"
artifact_id: "SPEC-0001"
parent_ids: []
created: "2026-09-04"
---
"""


def _fixture_git(root: pathlib.Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _allocation_git_fixture(root: pathlib.Path) -> str:
    registry = root / "docs/99.templates/registry.json"
    registry.parent.mkdir(parents=True)
    shutil.copyfile(DEFAULT_REGISTRY, registry)
    stage = root / "docs/01.requirements"
    stage.mkdir(parents=True)
    for source in (ROOT / "docs/01.requirements").glob("*.md"):
        if source.name != "README.md":
            shutil.copyfile(source, stage / source.name)
    for args in (
        ("init", "-q"),
        ("config", "user.name", "Registry Fixture"),
        ("config", "user.email", "registry@example.invalid"),
        ("add", "."),
        ("commit", "-qm", "baseline"),
    ):
        result = _fixture_git(root, *args)
        if result.returncode != 0:
            raise RuntimeError(result.stderr)
    return _fixture_git(root, "rev-parse", "HEAD").stdout.strip()


def _reclassify_fixture_allocation(root: pathlib.Path) -> None:
    registry_path = root / "docs/99.templates/registry.json"
    raw = json.loads(registry_path.read_text(encoding="utf-8"))
    allocation = raw["identity_spaces"]["requirement"]["child_spaces"]["REQ-0003.FR"]
    allocation["reserved_history"].remove(5)
    allocation["current_issued"].append(5)
    registry_path.write_text(json.dumps(raw), encoding="utf-8")
    package_path = root / "docs/01.requirements/0003-security.md"
    package_path.write_text(
        package_path.read_text(encoding="utf-8").replace(
            "\n### Quality Requirements\n",
            (
                "\n| REQ-0003-FR-0005 | Reintroduced History | A retired "
                "number must remain unavailable. |\n\n"
                "### Quality Requirements\n"
            ),
            1,
        ),
        encoding="utf-8",
    )


def _stage_01_to_03_sources() -> dict[str, str]:
    """A current Stage 01 document and, as Stages 02 and 03 may hold none, the
    registered Stage 02-03 templates at document paths."""

    requirement = "docs/01.requirements/0012-laboratory.md"
    sources = {requirement: (ROOT / requirement).read_text(encoding="utf-8")}
    templates = ROOT / "docs/99.templates/02.templates"
    for relative, template in (
        ("docs/03.specs/0001-fixture/spec.md", "03.specs/spec.template.md"),
        ("docs/03.specs/0001-fixture/plan.md", "03.specs/plan.template.md"),
        ("docs/03.specs/0001-fixture/design.md", "03.specs/design.template.md"),
        (
            "docs/03.specs/0001-fixture/01.tasks/tsk-0001-fixture.md",
            "03.specs/task.template.md",
        ),
    ):
        sources[relative] = (templates / template).read_text(encoding="utf-8")
    return sources


class DocumentRegistryTests(unittest.TestCase):
    def test_a02b_routes_use_the_nnnn_names_and_resolve_shared_folders(self) -> None:
        # Owner naming rule: NNNN-kebab-case; no frozen document is left, so
        # each path takes the current profile, and a literal file
        # name beats the generic {slug} route of its folder.
        registry = load_registry()
        frozen = registry.common["folder_identity_contract"]["pre_p17_exceptions"]
        self.assertEqual([], list(frozen))
        cases = {
            "docs/00.workspace/02.architecture/02.decisions/0901-new-choice.md": (
                "ws-architecture-decision"
            ),
            "docs/00.workspace/02.architecture/01.descriptions/0901-new-view.md": (
                "ws-architecture-description"
            ),
            "docs/00.workspace/03.process/0001-flow.md": "ws-process-policy",
            "docs/00.workspace/01.project/0001-identity.md": "ws-project-doc",
            "docs/00.workspace/01.project/0002-glossary.md": "ws-glossary",
        }
        for path, profile in cases.items():
            with self.subTest(path=path):
                self.assertEqual(profile, classify_path(path, registry))
        for profile in cases.values():
            self.assertNotRegex(
                registry.profiles[profile]["path_pattern"], r"/(ws|prod)-[a-z]+-"
            )

    def test_identity_space_without_a_profile_is_accepted(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        registry = load_registry()
        for space_id in ("product-architecture-description", "product-adr"):
            self.assertIn(space_id, registry.identity_spaces)
        self.assertNotIn("product-architecture-description", registry.profiles)
        self.assertNotIn("product-architecture-decision", registry.profiles)
        self.assertEqual((), validate_registry(raw))

    def test_a_package_design_has_the_plan_lifecycle_and_no_counter(self) -> None:
        registry = load_registry()
        path = "docs/03.specs/0001-fixture/design.md"
        self.assertEqual("design", classify_path(path, registry))
        design, plan = registry.profiles["design"], registry.profiles["plan"]
        for key in ("lifecycle_id", "identity_relation", "traceability"):
            self.assertEqual(plan[key], design[key], key)
        self.assertEqual(
            "SPEC-{package_number:4}-DESIGN-{member_number:4}",
            design["artifact_id_pattern"],
        )
        self.assertEqual(
            (
                "Context and Boundaries",
                "Structure",
                "Runtime Behavior",
                "Quality Scenarios",
                "Decisions and Adoption",
            ),
            tuple(design["required_sections"]),
        )
        self.assertFalse(
            [name for name in registry.identity_spaces if "design" in name]
        )
        for owner in ("structural_ownership",):
            writers = registry.common["document_relations"][owner]["writers"]
            self.assertIn("design:parent_ids", {item["ref"] for item in writers})

    def test_section_forms_bind_each_common_heading_to_its_profile_form(
        self,
    ) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        forms = raw["common"]["section_forms"]
        self.assertEqual(
            {
                "Acceptance Criteria",
                "Work Breakdown",
                "Evidence",
                "Criterion Acceptance",
                "Work Log",
                "Owners and Checks",
            },
            set(forms),
        )
        self.assertEqual((), validate_registry(raw))

        def broken(change) -> set[str]:
            candidate = json.loads(json.dumps(raw))
            change(candidate["common"])
            return {finding.code for finding in validate_registry(candidate)}

        def drop(common) -> None:
            del common["section_forms"]["Work Log"]

        def wrong_parent(common) -> None:
            common["section_forms"]["Evidence"]["section"] = "Scope"

        def unknown_child(common) -> None:
            common["section_forms"]["Work Breakdown"]["subsection"] = "Work Plan"

        def unknown_profile(common) -> None:
            common["section_forms"]["Evidence"]["profile"] = "missing"

        def stale(common) -> None:
            common["section_forms"]["Retired"] = {
                "profile": "task",
                "section": "Handoff",
                "subsection": "Next Owner",
            }

        def renamed_h2(common) -> None:
            common["section_forms"]["Acceptance Criteria"]["section"] = "Scope"

        for change in (
            drop,
            wrong_parent,
            unknown_child,
            unknown_profile,
            stale,
            renamed_h2,
        ):
            with self.subTest(change=change.__name__):
                self.assertIn("common-section-form", broken(change))

        def messages(change) -> set[str]:
            candidate = json.loads(json.dumps(raw))
            change(candidate["common"])
            return {
                finding.message
                for finding in validate_registry(candidate)
                if finding.code == "common-section-form"
            }

        details = {"drop": messages(drop), "stale": messages(stale)}
        self.assertEqual({"Work Log: unbound"}, details["drop"])
        self.assertEqual({"Retired: names no common heading"}, details["stale"])
        historical = json.loads(json.dumps(raw))
        del historical["common"]["section_forms"]
        self.assertNotIn(
            "common-section-form",
            {finding.code for finding in validate_registry(historical)},
        )

    def test_records_packages_needs_exact_integer_markers(self) -> None:
        from scripts.lib.document_governance.registry import records_packages

        def common(generation, first):
            return {
                "lifecycle_generation": generation,
                "package_generations": {"first_package": first},
            }

        self.assertFalse(records_packages(common(8, 1)))
        for generation, first in (
            (8, True),
            (8, 1.0),
            (8, "1"),
            (8.0, 1),
            (True, 1),
            (8, 271),
            (7, 1),
        ):
            with self.subTest(generation=generation, first=first):
                self.assertTrue(records_packages(common(generation, first)))
        self.assertTrue(records_packages({"lifecycle_generation": 8}))

    def test_generation_8_places_new_packages_and_keeps_the_recorded_form(
        self,
    ) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        common = raw["common"]
        self.assertEqual(8, common["lifecycle_generation"])
        packages = common["package_generations"]
        self.assertEqual(7, packages["recorded_generation"])
        # Every Spec Package, from 0001 on, is generation 8.
        self.assertEqual(1, packages["first_package"])
        self.assertEqual({"spec", "plan", "task"}, set(packages["recorded_sections"]))
        self.assertEqual((), validate_registry(raw))

        def broken(change) -> set[str]:
            candidate = json.loads(json.dumps(raw))
            change(candidate["common"])
            return {finding.code for finding in validate_registry(candidate)}

        def missing(common) -> None:
            del common["package_generations"]

        def other_recorded(common) -> None:
            common["package_generations"]["recorded_generation"] = 6

        def short_columns(common) -> None:
            common["package_generations"]["core_columns"]["evidence_columns"].pop()

        def other_first_package(common) -> None:
            # Past the next Spec number: packages 0001.. would read as recorded.
            # Derived from the Registry, so allocating a Spec keeps the case broken.
            next_number = raw["identity_spaces"]["spec"]["next_number"]
            common["package_generations"]["first_package"] = next_number + 1

        def no_first_package(common) -> None:
            common["package_generations"]["first_package"] = 0

        def permuted_columns(common) -> None:
            columns = common["package_generations"]["core_columns"]["plan_columns"]
            columns[1], columns[2] = columns[2], columns[1]

        def wrong_recorded_form(common) -> None:
            common["package_generations"]["recorded_sections"]["plan"][
                "required_sections"
            ].remove("Risks")

        # The recorded generation 7 form is pinned like the common columns;
        # the first generation 8 package is data, but no later than the next
        # Spec number, and a package number.
        for change in (
            missing,
            other_recorded,
            short_columns,
            wrong_recorded_form,
            other_first_package,
            permuted_columns,
        ):
            with self.subTest(change=change.__name__):
                self.assertIn("common-contract-invalid", broken(change))
        self.assertIn("schema-invalid", broken(no_first_package))

    def test_additional_operation_patterns_preserve_flat_route_and_reject_overlap(
        self,
    ) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        guide = next(profile for profile in raw["profiles"] if profile["id"] == "guide")
        nested = "docs/05.operations/01.guides/15.labs/{number:4}-{slug}.md"
        guide["additional_path_patterns"] = [nested]
        self.assertEqual((), validate_registry(raw))
        primary = guide["path_pattern"]
        self.assertEqual("docs/05.operations/01.guides/{number:4}-{slug}.md", primary)
        for value in (
            [],
            [nested, nested],
            [""],
            [None],
            ["docs/05.operations/01.guides/../{slug}.md"],
        ):
            with self.subTest(value=value):
                candidate = json.loads(json.dumps(raw))
                target = next(
                    profile
                    for profile in candidate["profiles"]
                    if profile["id"] == "guide"
                )
                target["additional_path_patterns"] = value
                self.assertTrue(validate_registry(candidate))
        candidate = json.loads(json.dumps(raw))
        policy = next(
            profile for profile in candidate["profiles"] if profile["id"] == "policy"
        )
        policy["additional_path_patterns"] = [nested]
        self.assertIn(
            "profile-path-overlap",
            {finding.code for finding in validate_registry(candidate)},
        )
        guide["additional_path_patterns"] = [primary]
        self.assertTrue(validate_registry(raw))

    def test_registered_operations_domains_keep_the_typed_identity(self) -> None:
        registry = load_registry()
        for domain in (
            "01.common",
            "02.gateway-and-networking",
            "03.identity-and-access",
            "04.security-and-secrets",
            "05.databases-and-storage",
            "06.messaging-and-cdc",
            "07.observability",
            "08.workflows-and-automation",
            "09.ai-and-search",
            "10.platform-and-backup",
            "11.mail-and-notifications",
            "12.testing-and-quality",
            "13.analytics-and-data-quality",
            "14.design-system",
            "15.labs",
        ):
            for family, profile, prefix in (
                ("01.guides", "guide", "GDE"),
                ("02.policies", "policy", "POL"),
                ("03.runbooks", "runbook", "RUN"),
            ):
                with self.subTest(domain=domain, family=family):
                    path = pathlib.PurePosixPath(
                        f"docs/05.operations/{family}/{domain}/0099-example.md"
                    )
                    self.assertEqual(profile, classify_path(path, registry))
                    metadata = {
                        "type": f"operation/{profile}",
                        "artifact_id": f"{prefix}-0099",
                    }
                    self.assertEqual(
                        [], validate_stable_identity(path, metadata, registry.profiles)
                    )
                    self.assertTrue(
                        validate_stable_identity(
                            path,
                            {**metadata, "artifact_id": f"{prefix}-0098"},
                            registry.profiles,
                        )
                    )
                    readme = path.with_name("README.md")
                    readme_profile = classify_path(readme, registry)
                    self.assertIsNotNone(readme_profile)
                    self.assertEqual(
                        "common/readme", registry.profiles[readme_profile]["type"]
                    )

    def test_numbered_operations_readmes_have_literal_frontmatter_routes(self) -> None:
        registry = load_registry()
        readme = registry.profiles["readme"]
        paths = (
            path
            for path in readme["additional_paths"]
            if re.fullmatch(
                r"docs/05\.operations/(?:guides|policies|runbooks)/"
                r"[0-9]{2}-[a-z0-9-]+/README\.md",
                path,
            )
        )
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(
                    (),
                    registry_module.validate_profile_values(
                        {"layer": "operations"}, readme, path
                    ),
                )

    def test_typed_lab_readmes_are_governed_navigation(self) -> None:
        registry = load_registry()
        profiles = build_registry_profiles(registry)
        for family in ("01.guides", "02.policies", "03.runbooks"):
            with self.subTest(family=family):
                path = f"docs/05.operations/{family}/15.labs/README.md"
                profile_id = classify_path(path, registry)
                self.assertIsNotNone(profile_id)
                self.assertEqual("common/readme", registry.profiles[profile_id]["type"])
                self.assertEqual(
                    profile_id, infer_artifact_type(pathlib.Path(path), profiles)
                )

    def test_typed_nested_operations_do_not_admit_arbitrary_directories(self) -> None:
        registry = load_registry()
        for suffix in (
            "unknown-domain/0099-lab-example.md",
            "unknown-domain/README.md",
            "Labs/0099-lab-example.md",
            "15.labs/nested/0099-lab-example.md",
            "15.labs/nested/README.md",
            "15.labs/../0099-lab-example.md",
            "15.labs//0099-lab-example.md",
            "./15.labs/0099-lab-example.md",
            "15.labs/0099-Lab-Example.md",
            "15.labs/ops-0099-lab-example.md",
        ):
            with self.subTest(suffix=suffix):
                self.assertIsNone(
                    classify_path(f"docs/05.operations/01.guides/{suffix}", registry)
                )

    def test_typed_operations_lab_paths_keep_the_family_profile(self) -> None:
        registry = load_registry()
        profiles = build_registry_profiles(registry)
        for family, profile, prefix in (
            ("01.guides", "guide", "GDE"),
            ("02.policies", "policy", "POL"),
            ("03.runbooks", "runbook", "RUN"),
        ):
            with self.subTest(family=family):
                path = pathlib.PurePosixPath(
                    f"docs/05.operations/{family}/15.labs/0099-lab-example.md"
                )
                self.assertEqual(profile, classify_path(path, registry))
                self.assertEqual(
                    profile, infer_artifact_type(pathlib.Path(path), profiles)
                )
                self.assertEqual(
                    [],
                    validate_stable_identity(
                        path,
                        {
                            "type": f"operation/{profile}",
                            "artifact_id": f"{prefix}-0099",
                        },
                        profiles["profiles"],
                        profile_id=profile,
                    ),
                )

    def test_additional_pattern_safety_and_exact_route_collisions(self) -> None:
        for pattern in (
            "docs/05.operations/01.guides/15.labs/*-example.md",
            "docs/05.operations/01.guides/./{number:4}-{slug}.md",
            "docs/05.operations/01.guides/15.labs/{unknown}.md",
            "/docs/05.operations/01.guides/15.labs/{number:4}-{slug}.md",
            "docs/05.operations/01.guides/15.labs/{number:4}-?.md",
        ):
            with self.subTest(pattern=pattern):
                raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
                guide = next(p for p in raw["profiles"] if p["id"] == "guide")
                guide["additional_path_patterns"] = [pattern]
                self.assertTrue(validate_registry(raw))
        for owner in ("readme", "package-readme"):
            with self.subTest(owner=owner):
                raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
                profile = next(p for p in raw["profiles"] if p["id"] == owner)
                profile["additional_paths"] = [
                    *profile.get("additional_paths", ()),
                    "docs/05.operations/01.guides/15.labs/0099-example.md",
                ]
                self.assertIn(
                    "profile-path-overlap",
                    {finding.code for finding in validate_registry(raw)},
                )
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        readme = next(p for p in raw["profiles"] if p["id"] == "readme")
        readme["additional_paths"] = [
            *readme["additional_paths"],
            readme["path_pattern"],
        ]
        self.assertIn(
            "profile-path-overlap", {finding.code for finding in validate_registry(raw)}
        )
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        guide = next(p for p in raw["profiles"] if p["id"] == "guide")
        guide["additional_path_patterns"] = [
            "docs/05.operations/01.guides/15.labs/{number:4}-{slug}.md",
            "docs/05.operations/01.guides/{domain}/{number:4}-{slug}.md",
        ]
        self.assertIn(
            "profile-path-overlap", {finding.code for finding in validate_registry(raw)}
        )

    def test_projected_patterns_support_identity_and_template_routes(self) -> None:
        registry = load_registry()
        adapted = build_registry_profiles(registry)
        for role, family in (
            ("guide", "01.guides"),
            ("policy", "02.policies"),
            ("runbook", "03.runbooks"),
        ):
            with self.subTest(role=role):
                path = pathlib.PurePosixPath(
                    f"docs/05.operations/{family}/15.labs/0099-example.md"
                )
                self.assertEqual(role, infer_artifact_type(pathlib.Path(path)))
                self.assertIn(
                    f"docs/05.operations/{family}/15.labs/[0-9][0-9][0-9][0-9]-*.md",
                    adapted["template_roles"][f"operation/{role}"]["target_globs"],
                )

    def test_taxonomy_projection_and_legacy_inference_agree_on_nested_routes(
        self,
    ) -> None:
        from scripts.lib.document_governance.taxonomy import (
            classify_path as classify_taxonomy,
        )

        registry = load_registry()
        adapted = build_registry_profiles(registry)
        path = pathlib.PurePosixPath(
            "docs/05.operations/01.guides/15.labs/0099-example.md"
        )
        self.assertEqual("guide", classify_taxonomy(path, registry.profiles))
        self.assertEqual("guide", classify_taxonomy(path, adapted["profiles"]))
        readme = path.with_name("README.md")
        self.assertEqual("readme", classify_taxonomy(readme, registry.profiles))
        self.assertEqual("readme", classify_taxonomy(readme, adapted["profiles"]))
        self.assertEqual(
            "unsupported",
            infer_artifact_type(
                pathlib.Path(
                    "docs/05.operations/01.guides/unknown-domain/0099-example.md"
                )
            ),
        )
        self.assertEqual(
            "unsupported",
            infer_artifact_type(
                pathlib.Path(
                    "docs/05.operations/01.guides/15.labs/nested/0099-example.md"
                )
            ),
        )

    def test_repeated_overlap_reuses_only_pure_pattern_results(self) -> None:
        from scripts.lib.document_governance import taxonomy

        overlap = taxonomy._segment_patterns_overlap
        if hasattr(overlap, "cache_clear"):
            overlap.cache_clear()
            self.addCleanup(overlap.cache_clear)
        with mock.patch.object(
            taxonomy, "_segment_nfa", wraps=taxonomy._segment_nfa
        ) as nfa:
            self.assertTrue(overlap("a{slug}", "abc"))
            self.assertTrue(overlap("a{slug}", "abc"))
            self.assertEqual(2, nfa.call_count)

    def test_overlap_cache_is_bounded_and_changed_registry_still_rejects_conflicts(
        self,
    ) -> None:
        from scripts.lib.document_governance import taxonomy

        overlap = taxonomy._segment_patterns_overlap
        overlap.cache_clear()
        self.addCleanup(overlap.cache_clear)
        self.assertFalse(overlap("a{slug}", "bcd"))
        self.assertTrue(overlap("b{slug}", "bcd"))
        for index in range(4097):
            self.assertIs(False, overlap(f"literal-{index}", "different"))
        self.assertEqual(4096, overlap.cache_info().maxsize)
        self.assertEqual(4096, overlap.cache_info().currsize)
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        self.assertEqual((), validate_registry(raw))
        policy = next(p for p in raw["profiles"] if p["id"] == "policy")
        policy["additional_path_patterns"] = [
            "docs/05.operations/01.guides/15.labs/{number:4}-{slug}.md",
        ]
        self.assertIn(
            "profile-path-overlap", {finding.code for finding in validate_registry(raw)}
        )

    def test_generation5_common_contract_is_exact(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        self.assertEqual((), validate_registry(raw))
        self.assertNotIn("spec_completion_evidence", raw["common"])
        self.assertNotIn("review_evidence", raw["common"])
        cases = {
            "contract_id": "SDLC-COMMON-v3",
            "spec_section": "Acceptance Contract",
            "plan_columns": ["Work Unit", "Criteria"],
            "evidence_columns": ["Evidence", "Result"],
            "result_domain": ["PASS", "SKIP"],
            "acceptance_domain": ["pending", "accepted", "waived"],
        }
        for key, value in cases.items():
            with self.subTest(key=key):
                changed = json.loads(json.dumps(raw))
                changed["common"][key] = value
                self.assertIn(
                    f"common.{key}",
                    {finding.path for finding in validate_registry(changed)},
                )

    def test_historical_registry_validation_uses_its_committed_schema(self) -> None:
        contracts = ROOT / "docs/99.templates/01.contracts"
        schema = (contracts / "document-profile.schema.json").read_text(
            encoding="utf-8"
        )
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            registry = root / "docs/99.templates/registry.json"
            registry.parent.mkdir(parents=True)
            shutil.copyfile(DEFAULT_REGISTRY, registry)
            # A revision before the numbered-folder cutover keeps its schema in
            # the unnumbered folder.
            legacy = root / "docs/99.templates/contracts/document-profile.schema.json"
            legacy.parent.mkdir(parents=True)
            legacy.write_text(schema, encoding="utf-8")
            for args in (
                ("init", "-q"),
                ("config", "user.name", "Registry Fixture"),
                ("config", "user.email", "registry@example.invalid"),
                ("add", "."),
                ("commit", "-qm", "unnumbered schema"),
            ):
                self.assertEqual(0, _fixture_git(root, *args).returncode)
            legacy_commit = _fixture_git(root, "rev-parse", "HEAD").stdout.strip()
            numbered = root / "docs/99.templates/01.contracts"
            numbered.mkdir()
            (numbered / "document-profile.schema.json").write_text(
                '{"type": "object", "required": ["missing_property"]}\n',
                encoding="utf-8",
            )
            for args in (
                ("add", "."),
                ("commit", "-qm", "numbered schema"),
            ):
                self.assertEqual(0, _fixture_git(root, *args).returncode)
            numbered_commit = _fixture_git(root, "rev-parse", "HEAD").stdout.strip()

            raw = registry_module.load_registry_document_at_revision(
                legacy_commit, root=root
            )
            self.assertEqual(
                json.loads(registry.read_text(encoding="utf-8")), dict(raw)
            )
            self.assertEqual(
                (),
                registry_module.validate_registry_at_revision(legacy_commit, root=root),
            )
            # The numbered revision is judged by its own committed schema, not
            # by the current one.
            self.assertNotEqual(
                (),
                registry_module.validate_registry_at_revision(
                    numbered_commit, root=root
                ),
            )

    def test_registry_revision_document_uses_exact_committed_blob(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            registry = root / "docs/99.templates/registry.json"
            registry.parent.mkdir(parents=True)
            registry.write_text(
                '{"common":{"lifecycle_generation":3}}\n', encoding="utf-8"
            )
            for args in (
                ("init", "-q"),
                ("config", "user.name", "Registry Fixture"),
                ("config", "user.email", "registry@example.invalid"),
                ("add", "."),
                ("commit", "-qm", "baseline"),
            ):
                self.assertEqual(0, _fixture_git(root, *args).returncode)
            registry.write_text(
                '{"common":{"lifecycle_generation":4}}\n', encoding="utf-8"
            )

            historical = registry_module.load_registry_document_at_revision(
                "HEAD", root=root
            )

            self.assertEqual(3, historical["common"]["lifecycle_generation"])
            with self.assertRaises(RegistryError):
                registry_module.load_registry_document_at_revision(
                    "missing-revision", root=root
                )

    def test_revision_reads_share_git_objects_but_return_fresh_documents(self):
        from unittest import mock

        for cached in (
            registry_module._verified_commit,
            registry_module._blob_at,
            registry_module._checked_json_blob,
        ):
            cached.cache_clear()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            registry = root / "docs/99.templates/registry.json"
            registry.parent.mkdir(parents=True)
            registry.write_text('{"common":{"generation":3}}\n', encoding="utf-8")
            for args in (
                ("init", "-q"),
                ("config", "user.name", "Registry Fixture"),
                ("config", "user.email", "registry@example.invalid"),
                ("add", "."),
                ("commit", "-qm", "baseline"),
            ):
                self.assertEqual(0, _fixture_git(root, *args).returncode)
            commit = _fixture_git(root, "rev-parse", "HEAD").stdout.strip()
            real = registry_module._git_read
            with mock.patch.object(
                registry_module, "_git_read", side_effect=real
            ) as git:
                first = registry_module.load_registry_document_at_revision(
                    commit, root=root
                )
                first["common"]["generation"] = 99
                second = registry_module.load_registry_document_at_revision(
                    commit, root=root
                )
            # One immutable commit/blob read; each caller still gets its own copy.
            self.assertEqual(3, second["common"]["generation"])
            self.assertEqual(3, git.call_count)
            # A moving ref name is resolved again on every call.
            registry.write_text('{"common":{"generation":4}}\n', encoding="utf-8")
            for args in (("add", "."), ("commit", "-qm", "next")):
                self.assertEqual(0, _fixture_git(root, *args).returncode)
            self.assertEqual(
                4,
                registry_module.load_registry_document_at_revision("HEAD", root=root)[
                    "common"
                ]["generation"],
            )

    def test_evaluation_navigation_registers_only_exact_sources(self) -> None:
        from scripts.lib.agent_governance import agent_governance_contract as contract

        registry = load_registry()
        self.assertEqual(
            "repository-readme",
            classify_path(".agents/evaluations/README.md", registry),
        )
        self.assertIsNone(classify_path("evals/README.md", registry))
        self.assertIsNone(classify_path(".agents/evaluations/unknown.md", registry))
        sources = contract.canonical_source_paths(ROOT)
        expected = {
            pathlib.PurePosixPath(".agents/evaluations") / name
            for name in ("README.md",)
        }
        self.assertEqual(
            expected,
            {p for p in sources if p.parent.as_posix() == ".agents/evaluations"},
        )
        raw = dict(contract._load_yaml(ROOT, contract.REGISTRY))
        raw["canonical_sources"] = [str(p) for p in sources] + [
            ".agents/evaluations/unknown.md"
        ]
        with self.assertRaises(contract.ContractLoadError):
            contract._canonical_source_paths(raw)

    def test_evaluation_readme_inherits_only_exact_typed_baseline(self) -> None:
        from scripts.lib.document_governance.common_document import (
            compact_payload,
            wrap_document,
        )
        from scripts.lib.document_governance.metadata import lifecycle

        profiles = build_registry_profiles(load_registry())
        target = pathlib.Path(".agents/evaluations/README.md")
        source = '---\ntype: "common/readme"\nstatus: "active"\n---\n# Evaluations\n'
        with (
            mock.patch.object(
                lifecycle, "_text_at_ref", return_value=source
            ) as historical,
            mock.patch.object(
                lifecycle, "read_bounded_regular", return_value=source.encode()
            ),
        ):
            record, text = lifecycle._governance_moved_body_baseline(
                ROOT, target, profiles, "a" * 40
            )
            self.assertIsNotNone(record)
            self.assertEqual("active", record.metadata["status"])
            self.assertEqual(source, text)
            from scripts.lib.document_governance.metadata.heading import (
                _introduced_body_findings,
            )

            complete = (ROOT / target).read_text(encoding="utf-8")
            complete_record = metadata_validator._record_from_text(
                target, complete, profiles=profiles
            )
            self.assertEqual(
                [],
                _introduced_body_findings(
                    complete_record, complete, complete_record, complete, profiles
                ),
            )
            changed = wrap_document(
                compact_payload(complete).replace(
                    "## Purpose", "## Missing Purpose", 1
                ),
                kind="readme",
            )
            self.assertNotEqual(complete, changed)
            self.assertIn(
                "body-heading-missing",
                {
                    finding.code
                    for finding in _introduced_body_findings(
                        complete_record, changed, complete_record, complete, profiles
                    )
                },
            )
            self.assertEqual(
                pathlib.Path("evals/README.md"), historical.call_args.args[1]
            )
            for previous in (
                source.replace("common/readme", "governance/policy"),
                source.replace(
                    'status: "active"', 'status: "active"\nartifact_id: "different"'
                ),
            ):
                historical.return_value = previous
                self.assertEqual(
                    (None, None),
                    lifecycle._governance_moved_body_baseline(
                        ROOT, target, profiles, "a" * 40
                    ),
                )
            historical.reset_mock()
            self.assertEqual(
                (None, None),
                lifecycle._governance_moved_body_baseline(
                    ROOT,
                    pathlib.Path(".agents/evaluations/other.md"),
                    profiles,
                    "a" * 40,
                ),
            )
            historical.assert_not_called()

    def test_a_renumbered_workspace_policy_has_no_governance_baseline(self) -> None:
        # The ws-* profiles own the workspace policies, so no governance-home
        # blob is a baseline for them.
        from scripts.lib.document_governance.metadata import lifecycle

        profiles = build_registry_profiles(load_registry())
        target = pathlib.Path("docs/00.workspace/03.process/0006-sdlc.md")
        source = '---\ntype: "governance/workflow"\nstatus: "active"\n---\n# SDLC\n'
        with (
            mock.patch.object(
                lifecycle, "_text_at_ref", return_value=source
            ) as historical,
            mock.patch.object(
                lifecycle, "read_bounded_regular", return_value=source.encode()
            ),
        ):
            self.assertEqual(
                (None, None),
                lifecycle._governance_moved_body_baseline(
                    ROOT, target, profiles, "a" * 40
                ),
            )
            historical.assert_not_called()

    def test_canonical_agent_home_routes_replace_active_stage00(self) -> None:
        registry = load_registry()
        expected = {
            ".agents/README.md": "readme",
            ".agents/governance/bootstrap.md": "governance-policy",
            ".agents/governance/hooks/safety.md": "governance-hook-policy",
            ".agents/roles/qa-engineer.md": "governance-role",
            ".agents/skills/test-authoring/SKILL.md": "governance-skill",
            ".agents/governance/providers/README.md": "governance-provider-index",
            ".agents/governance/workflows.md": "governance-sdlc",
            "docs/00.workspace/03.process/0006-sdlc.md": "ws-process-policy",
            ".claude/provider.md": "governance-provider",
            ".codex/provider.md": "governance-provider",
        }
        for path, profile in expected.items():
            with self.subTest(path=path):
                self.assertEqual(profile, classify_path(path, registry))
        for path in (
            "docs/00.agent-governance/README.md",
            "docs/00.agent-governance/policies/bootstrap.md",
            ".agents/skills/test-authoring.md",
            ".other/policy.md",
        ):
            with self.subTest(path=path):
                self.assertIn(classify_path(path, registry), (None, "unsupported"))

    def test_native_skill_metadata_is_exact_and_profile_specific(self) -> None:
        registry = load_registry()
        profile = registry.profiles["governance-skill"]
        values = {
            "name": "test-authoring",
            "description": "Write focused tests.",
            "metadata": {"function_id": "test-authoring", "type": "governance/skill"},
        }
        path = ".agents/skills/test-authoring/SKILL.md"
        normalize = registry_module.normalize_profile_frontmatter
        self.assertEqual(values["metadata"], normalize(values, profile, path))
        invalid_values = (
            {**values, "allowed-tools": "Bash"},
            {**values, "description": " "},
            {**values, "description": "Write {{DESCRIPTION}} here."},
            {**values, "name": "another"},
            {**values, "metadata": []},
            {
                **values,
                "metadata": {"function_id": "other", "type": "governance/skill"},
            },
        )
        for invalid in invalid_values:
            with self.subTest(invalid=invalid):
                with self.assertRaises(RegistryError):
                    normalize(invalid, profile, path)
        self.assertEqual(
            values,
            normalize(
                values,
                registry.profiles["governance-policy"],
                ".agents/governance/test.md",
            ),
        )

    def test_native_skill_reader_keeps_common_contract_enforcement(self) -> None:
        import yaml

        profiles = build_registry_profiles(load_registry())
        metadata = {
            "title": "Tests",
            "version": "1.0.0",
            "type": "governance/skill",
            "status": "active",
            "owner": "@fixture",
            "updated": "2026-09-06",
            "function_id": "test-authoring",
            "scope": "common",
            "owner_agent": "qa-engineer",
        }
        envelope = {
            "name": "test-authoring",
            "description": "Write tests.",
            "metadata": metadata,
        }

        def record(values):
            return metadata_validator._record_from_text(
                pathlib.Path(".agents/skills/test-authoring/SKILL.md"),
                "---\n" + yaml.safe_dump(values, sort_keys=False) + "---\n",
                profiles=profiles,
            )

        self.assertEqual([], validate_record(record(envelope), profiles, {}))
        invalid = {
            **envelope,
            "metadata": {
                key: value for key, value in metadata.items() if key != "owner"
            },
        }
        self.assertTrue(validate_record(record(invalid), profiles, {}))
        invalid = {**envelope, "metadata": {**metadata, "allowed-tools": "Bash"}}
        self.assertIn(
            "frontmatter-schema-invalid",
            {item.code for item in validate_record(record(invalid), profiles, {})},
        )
        self.assertIsNotNone(record({**envelope, "allowed-tools": "Bash"}).parse_error)

    def test_native_skill_exception_cannot_exempt_other_profiles(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text())
        policy = next(
            profile
            for profile in raw["profiles"]
            if profile["id"] == "governance-policy"
        )
        policy["exceptions"] = [
            {
                "kind": "native-skill-envelope",
                "owner": "scripts/lib/document_governance/registry.py",
            }
        ]
        self.assertIn(
            "native-skill-envelope-invalid",
            {finding.code for finding in validate_registry(raw)},
        )

    def test_the_retired_frozen_legacy_status_exception_is_rejected(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text())
        policy = next(
            profile
            for profile in raw["profiles"]
            if profile["id"] == "governance-policy"
        )
        policy["exceptions"] = [
            {
                "kind": "frozen-legacy-status",
                "status": "deprecated",
                "paths": [".agents/governance/bootstrap.md"],
            }
        ]
        self.assertIn(
            "schema-invalid", {finding.code for finding in validate_registry(raw)}
        )

    def test_native_skill_ingestion_preserves_previous_lifecycle_status(self) -> None:
        from scripts.lib.document_governance.metadata import lifecycle

        profiles = build_registry_profiles(load_registry())
        path = pathlib.Path(".agents/skills/test-authoring/SKILL.md")
        source = "---\nname: test-authoring\ndescription: Write tests.\nmetadata:\n  type: governance/skill\n  function_id: test-authoring\n  status: active\n---\n"
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / path).parent.mkdir(parents=True)
            (root / path).write_text(source)
            with (
                mock.patch.object(lifecycle, "_tracked_markdown", return_value=[path]),
                mock.patch.object(
                    lifecycle,
                    "resolve_git_provenance",
                    return_value=mock.Mock(is_regular_blob=True),
                ),
                mock.patch.object(
                    lifecycle,
                    "_run_git",
                    return_value=subprocess.CompletedProcess([], 0, source, ""),
                ),
            ):
                records = lifecycle.collect_records(root, profiles, base_ref="a" * 40)
            self.assertEqual(1, len(records))
            self.assertEqual("active", records[0].metadata["status"])
            self.assertEqual("active", records[0].previous_status)

    def test_historical_corpus_discovery_admits_the_canonical_hidden_roots(
        self,
    ) -> None:
        from scripts.lib.document_governance.metadata import lifecycle

        profiles = build_registry_profiles(load_registry())
        with mock.patch.object(
            lifecycle,
            "_run_git",
            return_value=subprocess.CompletedProcess([], 0, b"", b""),
        ) as run:
            self.assertEqual(
                [], lifecycle.collect_records_at_ref(ROOT, profiles, "a" * 40)
            )
        # The listing is not narrowed by a pathspec; the shared selector admits
        # the hidden roots from the full tree.
        self.assertNotIn("--", run.call_args.args[1])
        for path in (
            ".agents/governance/bootstrap.md",
            ".claude/provider.md",
            ".codex/provider.md",
        ):
            self.assertIsNotNone(lifecycle._normalized_target_path(path))

    def test_governance_relocation_requires_matching_baseline_identity(self) -> None:
        from scripts.lib.document_governance.metadata import lifecycle

        profiles = build_registry_profiles(load_registry())
        target = pathlib.Path(".agents/skills/test-authoring/SKILL.md")
        source = "---\ntype: governance/skill\nfunction_id: test-authoring\nstatus: active\n---\n# Tests\n"
        current = b"---\nname: test-authoring\ndescription: Write tests.\nmetadata:\n  type: governance/skill\n  function_id: test-authoring\n  status: active\n---\n# Tests\n"
        with (
            mock.patch.object(
                lifecycle, "_text_at_ref", return_value=source
            ) as historical,
            mock.patch.object(
                lifecycle, "read_bounded_regular", return_value=current
            ) as current_read,
        ):
            record, text = lifecycle._governance_moved_body_baseline(
                ROOT, target, profiles, "a" * 40
            )
            self.assertEqual("active", record.metadata["status"])
            self.assertEqual(source, text)
            self.assertEqual(
                pathlib.Path("docs/00.agent-governance/skills/test-authoring.md"),
                historical.call_args.args[1],
            )
            self.assertEqual(target, current_read.call_args.args[1])
            self.assertEqual("a" * 40, historical.call_args.args[2])
            historical.return_value = source.replace(
                "function_id: test-authoring", "function_id: another"
            )
            self.assertEqual(
                (None, None),
                lifecycle._governance_moved_body_baseline(
                    ROOT, target, profiles, "a" * 40
                ),
            )
            self.assertTrue(
                all(call.args[1] == target for call in current_read.call_args_list)
            )

    def test_operations_move_inherits_only_a_unique_same_identity_predecessor(
        self,
    ) -> None:
        from scripts.lib.document_governance.metadata import lifecycle

        profiles = build_registry_profiles(load_registry())
        target = pathlib.Path(
            "docs/05.operations/02.policies/08.workflows-and-automation/"
            "0052-airflow-dag-lifecycle.md"
        )
        source = pathlib.Path(
            "docs/05.operations/catalog/07-workflow/0051-airflow-dag-lifecycle/policy.md"
        )
        historical = '---\ntype: "operation/policy"\nstatus: "active"\nartifact_id: "POL-0052"\n---\n# Policy\n'
        current = historical.replace("# Policy", "# Policy moved").encode()

        def base(*records: tuple[pathlib.Path, str]) -> list[object]:
            return [
                lifecycle.Record(
                    path, {"type": "operation/policy", "artifact_id": aid}, "policy"
                )
                for path, aid in records
            ]

        with (
            mock.patch.object(lifecycle, "_text_at_ref", return_value=historical),
            mock.patch.object(lifecycle, "read_bounded_regular", return_value=current),
        ):
            record, text = lifecycle._operations_moved_body_baseline(
                ROOT, target, profiles, base((source, "POL-0052")), "a" * 40
            )
            self.assertEqual("active", record.metadata["status"])
            self.assertEqual(historical, text)
            # A generic catalog slug moved with its domain word as a prefix.
            renamed, _ = lifecycle._operations_moved_body_baseline(
                ROOT,
                pathlib.Path(
                    "docs/05.operations/02.policies/05.databases-and-storage/"
                    "0030-data-optimization-hardening.md"
                ),
                profiles,
                base(
                    (
                        pathlib.Path(
                            "docs/05.operations/catalog/04-data/"
                            "0030-optimization-hardening/policy.md"
                        ),
                        "POL-0052",
                    )
                ),
                "a" * 40,
            )
            self.assertIsNotNone(renamed)
            for records in (
                base((source, "POL-0051")),
                # The same identifier under another subject is a new document.
                base(
                    (
                        pathlib.Path(
                            "docs/05.operations/catalog/07-workflow/0052-other/policy.md"
                        ),
                        "POL-0052",
                    )
                ),
                base(
                    (source, "POL-0052"), (source.with_name("runbook.md"), "POL-0052")
                ),
                base(
                    (
                        pathlib.Path("docs/05.operations/02.policies/0052-x.md"),
                        "POL-0052",
                    )
                ),
            ):
                with self.subTest(records=records):
                    self.assertEqual(
                        (None, None),
                        lifecycle._operations_moved_body_baseline(
                            ROOT, target, profiles, records, "a" * 40
                        ),
                    )

    def test_numbered_operations_move_keeps_exact_role_basename_and_identity(self):
        from scripts.lib.document_governance.metadata import lifecycle

        profiles = build_registry_profiles(load_registry())
        target = pathlib.Path(
            "docs/05.operations/02.policies/08.workflows-and-automation/"
            "0052-airflow-dag-lifecycle.md"
        )
        historical = (
            '---\ntype: "operation/policy"\nstatus: "active"\n'
            'artifact_id: "POL-0052"\n---\n# Policy\n'
        )
        values = {"type": "operation/policy", "artifact_id": "POL-0052"}
        flat = target.parent.parent / target.name
        unnumbered = target.parent.parent / "workflows-and-automation" / target.name
        sibling = target.parent.parent / "15.labs" / target.name

        def base(path, metadata=values):
            return lifecycle.Record(path, metadata, "policy")

        with (
            mock.patch.object(lifecycle, "_text_at_ref", return_value=historical),
            mock.patch.object(
                lifecycle, "read_bounded_regular", return_value=historical.encode()
            ),
        ):
            for source in (flat, unnumbered, sibling):
                with self.subTest(source=source):
                    record, text = lifecycle._operations_moved_body_baseline(
                        ROOT, target, profiles, [base(source)], "a" * 40
                    )
                    self.assertIsNotNone(record)
                    self.assertEqual("active", record.metadata["status"])
                    self.assertEqual(historical, text)
            for records in (
                [base(flat.with_name("0052-another.md"))],
                [base(flat, {**values, "artifact_id": "POL-0053"})],
                [base(flat, {**values, "type": "operation/guide"})],
                [base(pathlib.Path(str(flat).replace("/02.policies/", "/01.guides/")))],
                [base(unnumbered.parent.parent / "another" / target.name)],
                [base(flat), base(unnumbered)],
                [base(sibling), base(flat)],
                [base(sibling.parent.parent / "15.labs" / "0052-another.md")],
            ):
                with self.subTest(records=records):
                    self.assertEqual(
                        (None, None),
                        lifecycle._operations_moved_body_baseline(
                            ROOT, target, profiles, records, "a" * 40
                        ),
                    )

    def test_explicit_initial_transition_evidence_requires_exact_path_and_legal_edge(
        self,
    ) -> None:
        from scripts.lib.document_governance.metadata.profile import TransitionOverride

        profiles = build_registry_profiles(load_registry())
        path = "docs/00.workspace/02.architecture/02.decisions/0099-fixture.md"
        values = {
            "title": "Fixture",
            "version": "1.0.0",
            "type": "governance/workspace-architecture-decision",
            "status": "accepted",
            "owner": "@fixture",
            "updated": "2026-09-06",
            "artifact_id": "WS-ADR-0099",
        }

        def codes(status, evidence_path=None):
            overrides = {}
            if evidence_path is not None:
                key = (evidence_path, "proposed", status)
                overrides[key] = TransitionOverride(
                    *key,
                    "docs/03.specs/0001-fixture/01.tasks/tsk-0001-review.md",
                    "Fixture review approval",
                    "Reviewed transition within one uncommitted task",
                )
            record = Record(
                pathlib.Path(path),
                {**values, "status": status},
                "ws-architecture-decision",
                frontmatter_present=True,
            )
            return {
                finding.code
                for finding in validate_record(
                    record,
                    profiles,
                    {},
                    transition_overrides=overrides,
                    enforce_initial_status=True,
                )
            }

        self.assertIn("invalid-initial-status", codes("accepted"))
        self.assertIn(
            "invalid-initial-status",
            codes(
                "accepted",
                "docs/00.workspace/02.architecture/02.decisions/0098-other.md",
            ),
        )
        self.assertIn("invalid-initial-status", codes("retired", path))
        self.assertNotIn("invalid-initial-status", codes("accepted", path))

    def test_router_layer_is_selected_by_registered_destination(self) -> None:
        registry = load_registry()
        profiles = build_registry_profiles(registry)
        for path in (
            "docs/03.specs/README.md",
            "docs/05.operations/01.guides/README.md",
            "docs/90.references/01.research/README.md",
        ):
            with self.subTest(path=path):
                source = (ROOT / path).read_text(encoding="utf-8")
                source = re.sub(
                    r"^layer: .*$", 'layer: "wrong-layer"', source, count=1, flags=re.M
                )
                record = metadata_validator._record_from_text(
                    pathlib.Path(path), source, profiles=profiles
                )
                self.assertIn(
                    "frontmatter-value-invalid",
                    {item.code for item in validate_record(record, profiles, {})},
                )

    def test_router_contract_requires_new_destination_registration(self) -> None:
        profile = load_registry().profiles["readme"]
        codes = {
            item.code
            for item in registry_module.validate_profile_values(
                {"layer": "unregistered"}, profile, "docs/77.unregistered/README.md"
            )
        }
        self.assertEqual({"frontmatter-route-missing"}, codes)

    def test_router_contract_rejects_unowned_destination(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        profile = next(item for item in raw["profiles"] if item["id"] == "readme")
        profile["frontmatter_routes"] = {"outside/README.md": {"layer": "specs"}}
        self.assertIn(
            "frontmatter-route-contract-invalid",
            {item.code for item in validate_registry(raw)},
        )

    def test_retired_catalog_subject_identity_is_not_a_registrable_shape(self) -> None:
        # WS-ADR-0008 removed the only subject-member profiles; the relation and its
        # `{subject_number}` token cannot come back as a current path contract.
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        guide = next(item for item in raw["profiles"] if item["id"] == "guide")
        guide["identity_relation"] = "subject-member"
        guide["path_pattern"] = (
            "docs/05.operations/catalog/{domain}/{subject_number:4}-{slug}/guide.md"
        )
        self.assertTrue(validate_registry(raw))

    def test_superseded_adr_has_no_stale_retain_in_place_exception(self) -> None:
        self.assertNotIn(
            "retain-superseded-in-place",
            {
                item["kind"]
                for item in load_registry().profiles["ws-architecture-decision"][
                    "exceptions"
                ]
            },
        )

    def test_authored_stage_layer_uses_registry_literal(self) -> None:
        path = pathlib.Path("docs/03.specs/0001-fixture/spec.md")
        profiles = build_registry_profiles(load_registry())
        source = _SPEC_SOURCE
        record = metadata_validator._record_from_text(
            path,
            source.replace('layer: "specs"', 'layer: "wrong-layer"'),
            profiles=profiles,
        )
        codes = {item.code for item in validate_record(record, profiles, {})}
        self.assertIn("frontmatter-value-invalid", codes)

    def test_registry_rejects_constant_for_undeclared_frontmatter_key(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        profile = next(item for item in raw["profiles"] if item["id"] == "spec")
        profile["frontmatter_values"] = {"unregistered_key": "specs"}
        self.assertIn(
            "frontmatter-value-contract-invalid",
            {item.code for item in validate_registry(raw)},
        )

    def test_optional_empty_values_are_rejected_without_banning_root_parents(
        self,
    ) -> None:
        path = pathlib.Path("docs/03.specs/0001-fixture/spec.md")
        profiles = build_registry_profiles(load_registry())
        source = _SPEC_SOURCE
        for value in ("[]", "null", '""'):
            with self.subTest(value=value):
                changed = source.replace(
                    'created: "2026-09-04"',
                    f'supersedes: {value}\ncreated: "2026-09-04"',
                )
                record = metadata_validator._record_from_text(
                    path, changed, profiles=profiles
                )
                self.assertIn(
                    "empty-optional-frontmatter",
                    {item.code for item in validate_record(record, profiles, {})},
                )
        self.assertEqual((), validate_frontmatter({"parent_ids": []}))

    def test_document_version_is_numeric_string_only(self) -> None:
        valid = (
            "0.1.0",
            "1.2.3",
            "1.10.0",
            "10.20.30",
        )
        # Q03: a document version is three ASCII integers; prerelease and
        # build metadata belong to product versions only.
        invalid = (
            "1.0.0-rc.1",
            "1.0.0-0",
            "1.0.0-alpha-beta.1",
            "1.2.3+build.7",
            "1.2.3-rc.1+build.7",
            "1.2.3+001",
            "1.2",
            "01.2.3",
            "1.02.3",
            "1.2.03",
            "-1.2.3",
            "v1.2.3",
            "1.2.3.4",
            "1.2.3-01",
            "1.2.3-rc.01",
            "1.2.3-rc..1",
            "1.2.3-",
            "1.2.3+",
            "1.2.3+build..1",
            "1.2.3-rc.1\n",
            "1.2.3\n",
            "1.2.3 ",
            "",
            1.2,
            123,
        )
        for version in valid:
            with self.subTest(valid=version):
                self.assertEqual((), validate_frontmatter({"version": version}))
        for version in invalid:
            with self.subTest(invalid=version):
                self.assertNotEqual((), validate_frontmatter({"version": version}))

    def test_old_and_new_schema_producer_consumer_combinations(self) -> None:
        # W06 widened the pattern to full SemVer; Q03 narrows it back to the
        # numeric X.X.X form. Narrowing is breaking in principle: a widened
        # producer's prerelease or build value is now refused. No tracked
        # document carries one, and release-only values stay valid.
        # The pre-widening schema pattern, frozen as a literal.
        old = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$(?!\n)")
        self.assertNotIn("(?:-", old.pattern)
        old_values = ("0.1.0", "1.10.0")
        new_values = ("1.0.0-rc.1", "1.2.3+build.7")
        for value in old_values:
            with self.subTest(producer="old", consumer="old", value=value):
                self.assertIsNotNone(old.match(value))
            with self.subTest(producer="old", consumer="new", value=value):
                self.assertEqual((), validate_frontmatter({"version": value}))
        for value in new_values:
            with self.subTest(producer="widened", consumer="old", value=value):
                self.assertIsNone(old.match(value))
            with self.subTest(producer="widened", consumer="current", value=value):
                self.assertNotEqual((), validate_frontmatter({"version": value}))

    def test_every_schema_version_pattern_is_the_same_numeric_pattern(self) -> None:
        contracts = ROOT / "docs/99.templates/01.contracts"
        profile = json.loads(
            (contracts / "document-profile.schema.json").read_text(encoding="utf-8")
        )
        frontmatter = json.loads(
            (contracts / "document-frontmatter.schema.json").read_text(encoding="utf-8")
        )
        definition = json.loads(
            (contracts / "template-definition.schema.json").read_text(encoding="utf-8")
        )
        common = profile["properties"]["common"]["properties"]
        patterns = {
            frontmatter["properties"]["version"]["pattern"],
            common["template_initial_version"]["pattern"],
            common["vocabulary_contract"]["properties"]["version"]["pattern"],
            common["contract_version"]["pattern"],
            definition["properties"]["contract_version"]["pattern"],
        }
        self.assertEqual({rf"^{NUMERIC_VERSION.pattern}$(?!\n)"}, patterns)
        # Q03: document and contract versions are three ASCII integers only;
        # prerelease and build extensions belong to product versions.
        pattern = re.compile(patterns.pop())
        for value in ("0.1.0", "1.10.0", "10.0.12"):
            self.assertIsNotNone(pattern.fullmatch(value), value)
        for value in (
            "1.0.0-rc.1",
            "1.0.0+build.7",
            "01.0.0",
            "x1.0.0",
            "1.0",
            "1.0.0\n",
            " 1.0.0",
        ):
            self.assertIsNone(pattern.fullmatch(value), repr(value))

    def test_registered_initial_version_is_numeric_in_profile_schema(self) -> None:
        raw = json.loads(
            (ROOT / "docs/99.templates/registry.json").read_text(encoding="utf-8")
        )
        schema = json.loads(
            (
                ROOT / "docs/99.templates/01.contracts/document-profile.schema.json"
            ).read_text(encoding="utf-8")
        )
        validator = Draft202012Validator(schema)
        for version, accepted in (
            ("0.1.0", True),
            ("1.10.0", True),
            ("0.1", False),
            ("00.1.0", False),
            ("v0.1.0", False),
            ("0.1.0-01", False),
            ("0.1.0-rc.1", False),
            ("0.1.0+build.7", False),
            ("0.1.0-", False),
            ("0.1.0\n", False),
        ):
            with self.subTest(version=version):
                raw["common"]["template_initial_version"] = version
                errors = [
                    error
                    for error in validator.iter_errors(raw)
                    if list(error.path) == ["common", "template_initial_version"]
                ]
                self.assertEqual(accepted, not errors)

    def test_template_optional_empty_value_uses_same_profile_guard(self) -> None:
        path = pathlib.Path("docs/99.templates/02.templates/03.specs/spec.template.md")
        profiles = build_registry_profiles(load_registry())
        source = (ROOT / path).read_text(encoding="utf-8")
        original = source
        source = re.sub(r"(?m)^(created:.*)$", r"cancellation: []\n\1", source, count=1)
        self.assertNotEqual(original, source)
        record = metadata_validator._record_from_text(path, source, profiles=profiles)
        self.assertIn(
            "empty-optional-frontmatter",
            {item.code for item in validate_record(record, profiles, {})},
        )

    def test_guide_routes_runbook_handoff_through_troubleshooting(self) -> None:
        registry = load_registry()
        guide = registry.profiles["guide"]
        self.assertNotIn("Runbook Handoff", guide["optional_sections"])
        self.assertIn("Procedure", guide["required_sections"])
        self.assertIn("Troubleshooting", guide["required_sections"])
        self.assertIn("Next Action", guide["required_subsections"]["Troubleshooting"])

    def test_workspace_guides_have_narrow_typed_profiles(self) -> None:
        # Each workspace guide has its own numbered profile and template.
        registry = load_registry()
        metadata_profiles = build_registry_profiles(registry)
        paths = {
            "docs/00.workspace/05.environment/0001-onboarding.md": "ws-environment-spec",
            "docs/00.workspace/06.maintenance/0001-harness-maintenance.md": "ws-maintenance-guide",
        }
        self.assertNotIn("governance/workspace-guide", registry.template_roles)
        for path, profile_id in paths.items():
            with self.subTest(path=path):
                self.assertEqual(profile_id, classify_path(path, registry))
                profile = registry.profiles[profile_id]
                self.assertEqual(profile["template_id"], profile["type"])
                self.assertEqual(
                    (profile_id,),
                    registry.template_roles[profile["template_id"]]["profiles"],
                )
                self.assertEqual("ko", profile["language"])
                binding = registry.common["document_core"]["profile_bindings"][
                    profile_id
                ]
                self.assertEqual("guide", binding["kind"])
                self.assertEqual(("workspace",), binding["scope_layers"])
                self.assertNotIn(
                    path, registry.profiles["governance-knowledge"]["additional_paths"]
                )
                record = metadata_validator._record_from_text(
                    pathlib.Path(path),
                    (ROOT / path).read_text(encoding="utf-8"),
                    profiles=metadata_profiles,
                )
                self.assertEqual([], validate_record(record, metadata_profiles, {}))
        self.assertIsNone(
            classify_path("docs/00.workspace/06.maintenance/unregistered.md", registry)
        )

    @staticmethod
    def _shared_maintenance_role(raw: dict) -> dict:
        """Register a second profile on the maintenance guide's template role.

        No current role is shared, so the shared-template checks run on this
        synthetic member.
        """
        source_id, alias_id = "ws-maintenance-guide", "ws-maintenance-alias"
        source = next(item for item in raw["profiles"] if item["id"] == source_id)
        alias = {
            **json.loads(json.dumps(source)),
            "id": alias_id,
            "path_pattern": "docs/00.workspace/06.maintenance/alias/{number:4}-{slug}.md",
        }
        raw["profiles"].append(alias)
        raw["template_roles"][source["template_id"]]["profiles"].append(alias_id)
        common = raw["common"]
        for mapping in (
            common["archive_retention"]["disposition_entry_statuses"],
            common["document_core"]["profile_bindings"],
            raw["transitions"],
        ):
            mapping[alias_id] = json.loads(json.dumps(mapping[source_id]))
        return alias

    def test_workspace_guide_shared_type_rejects_divergent_contracts(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        profile = self._shared_maintenance_role(raw)
        self.assertEqual((), validate_registry(raw))
        profile["required_sections"] = profile["required_sections"][1:]
        self.assertIn(
            "profile-type-duplicate",
            {finding.code for finding in validate_registry(raw)},
        )

    def test_shared_template_rejects_incompatible_rendering_contracts(self) -> None:
        schema = json.loads(registry_module.DEFAULT_PROFILE_SCHEMA.read_text())
        schema["$defs"]["templateRole"]["properties"]["profiles"].pop("maxItems", None)
        for field, value in (
            ("type", "governance/control"),
            ("language", "en"),
            ("optional_frontmatter", ["next_review_at"]),
            ("scope_layers", ["product"]),
            ("kind", "knowledge"),
        ):
            with self.subTest(field=field):
                raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
                profile = self._shared_maintenance_role(raw)
                if field in {"scope_layers", "kind"}:
                    raw["common"]["document_core"]["profile_bindings"][profile["id"]][
                        field
                    ] = value
                elif field == "optional_frontmatter":
                    self.assertNotIn(value[0], profile[field])
                    profile[field] = [*profile[field], *value]
                else:
                    profile[field] = value
                self.assertIn(
                    "template-profile-contract-mismatch",
                    {
                        item.code
                        for item in validate_registry(raw, profile_schema=schema)
                    },
                )

    def test_conditional_frontmatter_contract_rejects_unknown_status_or_key(
        self,
    ) -> None:
        for rule in ({"imagined": ["reviewed_at"]}, {"published": ["imagined"]}):
            raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
            next(item for item in raw["profiles"] if item["id"] == "postmortem")[
                "required_frontmatter_by_status"
            ] = rule
            self.assertIn(
                "status-frontmatter-contract-invalid",
                {item.code for item in validate_registry(raw)},
            )

    def test_retired_archive_vocabulary_is_rejected(self) -> None:
        # The pre-A02B archive scheme's keys stay retired.
        retired = (
            "archived_from",
            "archive_disposition",
            "archived_commit",
            "archived_blob",
        )
        for key in retired:
            with self.subTest(key=key):
                # A valid value proves the key itself is rejected.
                self.assertNotEqual((), validate_frontmatter({key: "x"}))
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        self.assertNotIn("archive_source_prefixes", raw["common"])
        self.assertFalse(set(retired) & set(raw["common"]["frontmatter_order"]))
        # A02B: a deprecated durable record in Stage 98 carries archived_at
        # (a date) and archive_reason again; superseded_by already exists.
        self.assertEqual(
            (),
            validate_frontmatter(
                {"archived_at": "2026-12-13", "archive_reason": "Audit basis"}
            ),
        )
        self.assertNotEqual((), validate_frontmatter({"archived_at": "x"}))
        self.assertEqual(
            ["archived_at", "archive_reason", "superseded_by"],
            raw["common"]["archive_record_contract"]["required_frontmatter"],
        )

    def test_archive_authorization_schema_requires_scoped_explicit_approval(
        self,
    ) -> None:
        approved = {
            "unit": "completed/03.specs/0001-example/",
            "action": "assess",
            "approved_by": "@fixture",
            "approved_at": "2026-09-28",
            "evidence": "#owner-approval",
            "status": "approved",
        }
        for action in ("assess", "rehabilitate", "remove"):
            with self.subTest(action=action):
                self.assertEqual(
                    (),
                    validate_frontmatter(
                        {"archive_authorizations": [{**approved, "action": action}]}
                    ),
                )
        invalid = [
            None,
            [],
            approved,
            *(
                [{key: value for key, value in approved.items() if key != missing}]
                for missing in approved
            ),
            *(
                [{**approved, key: value}]
                for key, value in (
                    ("unit", "   "),
                    ("action", "delete"),
                    ("status", "proposed"),
                    ("approved_by", ""),
                    ("approved_by", "   "),
                    ("approved_at", "2026-02-30"),
                    ("approved_at", "2026-9-28"),
                    ("evidence", ""),
                    ("evidence", "#"),
                    ("evidence", "other-task.md#approval"),
                    ("unexpected", True),
                )
            ),
        ]
        for value in invalid:
            with self.subTest(invalid=value):
                self.assertIn(
                    "frontmatter-schema-invalid",
                    {
                        item.code
                        for item in validate_frontmatter(
                            {"archive_authorizations": value}
                        )
                    },
                )

    def test_cancelled_task_requires_nonempty_cancellation(self) -> None:
        profile = load_registry().profiles["task"]
        for values in (
            {"status": "cancelled"},
            *(
                {"status": "cancelled", "cancellation": value}
                for value in (None, "", "   ", {})
            ),
        ):
            with self.subTest(values=values):
                self.assertIn(
                    "status-frontmatter-required",
                    {
                        item.code
                        for item in registry_module.validate_profile_values(
                            values, profile
                        )
                    },
                )
        self.assertEqual(
            (),
            registry_module.validate_profile_values({"status": "in-progress"}, profile),
        )

    def test_task_cancellation_schema_requires_approval_and_one_destination(
        self,
    ) -> None:
        valid = {
            "reason": "Scope consolidated",
            "authorization_ref": "#cancellation-authorization",
            "criteria_disposition": [],
        }
        for criteria_disposition in (
            [],
            [{"criterion": 1, "withdrawal_ref": "#approved-withdrawal"}],
            [{"criterion": 1, "successor": "SPEC-0001-TSK-0002"}],
        ):
            with self.subTest(valid_criteria=criteria_disposition):
                self.assertEqual(
                    (),
                    validate_frontmatter(
                        {
                            "cancellation": {
                                **valid,
                                "criteria_disposition": criteria_disposition,
                            }
                        }
                    ),
                )
        invalid = [
            None,
            "cancelled",
            {},
            *(
                {key: value for key, value in valid.items() if key != missing}
                for missing in valid
            ),
            *(
                {**valid, key: value}
                for key in ("reason", "authorization_ref")
                for value in (None, "", "   ")
            ),
            {**valid, "criteria_disposition": {}},
            *(
                {**valid, "criteria_disposition": [entry]}
                for entry in (
                    {"criterion": 1},
                    {
                        "criterion": 1,
                        "withdrawal_ref": "#approved-withdrawal",
                        "successor": "SPEC-0001-TSK-0002",
                    },
                    {"criterion": True, "withdrawal_ref": "#approved-withdrawal"},
                    {"criterion": "1", "withdrawal_ref": "#approved-withdrawal"},
                    {"criterion": 1, "withdrawal_ref": "   "},
                    {"criterion": 1, "successor": "   "},
                )
            ),
        ]
        for value in invalid:
            with self.subTest(invalid=value):
                self.assertIn(
                    "frontmatter-schema-invalid",
                    {
                        item.code
                        for item in validate_frontmatter({"cancellation": value})
                    },
                )

    def test_task_template_has_the_registered_lifecycle_event_table(self) -> None:
        # A Task can leave its initial status only through recorded lifecycle
        # events; without the table a template-made Task stays draft forever.
        source = (
            ROOT / "docs/99.templates/02.templates/03.specs/task.template.md"
        ).read_text()
        contract = load_registry().common["task_lifecycle_events"]
        form = load_registry().common["section_forms"][contract["section"]]
        lines = source.splitlines()
        log = lines.index("## " + form["section"])
        work = lines.index("### " + form["subsection"], log)
        end = next(
            index
            for index in range(work + 1, len(lines))
            if re.match(r"#{1,3} ", lines[index])
        )
        block = lines[work:end]
        self.assertIn("#### " + contract["subsection"], block)
        header = "| " + " | ".join(contract["table_headers"]) + " |"
        self.assertIn(header, block)

    def test_cancelled_task_template_needs_authored_cancellation(self) -> None:
        source = (
            ROOT / "docs/99.templates/02.templates/03.specs/task.template.md"
        ).read_text()
        self.assertNotIn("cancellation", _parse_frontmatter_text(source))
        values = {
            "TITLE": "Cancelled fixture",
            "OWNER": "@fixture",
            "UPDATED": "2026-09-28",
            "CREATED": "2026-09-28",
            "ARTIFACT_ID": "SPEC-0001-TSK-0001",
            "PARENT_ID": "SPEC-0001",
        }
        rendered = re.sub(
            r"\{\{([A-Z_]+)\}\}",
            lambda match: values.get(match[1], "Fixture evidence"),
            source,
        )
        draft = rendered
        rendered = re.sub(r"(?m)^status:.*$", "status: cancelled", rendered, count=1)
        self.assertNotEqual(draft, rendered)
        profiles = build_registry_profiles(load_registry())
        path = pathlib.Path("docs/03.specs/0001-fixture/01.tasks/tsk-0001-fixture.md")
        manifest = {"SPEC-0001": path.parent.parent / "spec.md"}
        with tempfile.TemporaryDirectory() as temp:
            target = pathlib.Path(temp) / path
            target.parent.mkdir(parents=True)
            target.write_text(rendered)
            record = metadata_validator._record_from_text(
                path, target.read_text(), profiles=profiles
            )
            self.assertIn(
                "status-frontmatter-required",
                {item.code for item in validate_record(record, profiles, manifest)},
            )
            supplied = re.sub(
                r"(?m)^(created:.*)$",
                r"\1\ncancellation:\n"
                '  reason: "Scope consolidated"\n'
                '  authorization_ref: "#inputs-and-authorization"\n'
                "  criteria_disposition: []",
                rendered,
                count=1,
            )
            self.assertNotEqual(rendered, supplied)
            target.write_text(supplied)
            record = metadata_validator._record_from_text(
                path, target.read_text(), profiles=profiles
            )
            codes = {item.code for item in validate_record(record, profiles, manifest)}
            self.assertEqual(set(), codes)

    def test_published_postmortem_uses_frontmatter_lifecycle_status(self) -> None:
        profile = load_registry().profiles["postmortem"]
        self.assertEqual(
            (), registry_module.validate_profile_values({"status": "draft"}, profile)
        )
        self.assertEqual(
            (),
            registry_module.validate_profile_values({"status": "published"}, profile),
        )
        self.assertEqual(
            (),
            registry_module.validate_profile_values(
                {"status": "published", "reviewed_at": "2026-09-05"}, profile
            ),
        )

    def test_draft_postmortem_does_not_require_a_future_review_date(self) -> None:
        profile = load_registry().profiles["postmortem"]
        self.assertNotIn("reviewed_at", profile["required_frontmatter"])
        self.assertIn("reviewed_at", profile["optional_frontmatter"])

    def test_resolved_incident_requires_a_closure_date(self) -> None:
        """A `resolved/` record names its closure, so the Incident carries the date."""

        profile = load_registry().profiles["incident"]
        self.assertEqual(
            (),
            registry_module.validate_profile_values({"status": "mitigated"}, profile),
        )
        for values in (
            {"status": "resolved"},
            {"status": "resolved", "resolved_at": None},
            {"status": "resolved", "resolved_at": ""},
        ):
            with self.subTest(values=values):
                self.assertIn(
                    "status-frontmatter-required",
                    {
                        item.code
                        for item in registry_module.validate_profile_values(
                            values, profile
                        )
                    },
                )
        self.assertEqual(
            (),
            registry_module.validate_profile_values(
                {"status": "resolved", "resolved_at": "2026-09-16T09:00:00+09:00"},
                profile,
            ),
        )

    def test_frozen_transition_fields_are_a_declared_contract(self) -> None:
        """The comparison reads the free fields from Stage 99, never from itself."""

        registry = load_registry()
        self.assertEqual(
            ["status", "version", "updated", "superseded_by"],
            list(registry.common["frozen_transition_fields"]),
        )
        schema = json.loads(
            registry_module.DEFAULT_PROFILE_SCHEMA.read_text(encoding="utf-8")
        )
        self.assertIn(
            "frozen_transition_fields",
            schema["properties"]["common"]["required"],
        )
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        del raw["common"]["frozen_transition_fields"]
        self.assertNotEqual((), tuple(validate_registry(raw)))

    def test_required_markdown_profiles_share_the_canonical_common_six(self) -> None:
        registry = load_registry()
        common_six = ["title", "version", "type", "status", "owner", "updated"]

        self.assertEqual(
            common_six,
            [key for key in registry.common["frontmatter_order"] if key in common_six],
        )
        for profile_id, profile in registry.profiles.items():
            if profile.get("frontmatter_policy") != "required" or any(
                item.get("kind") == "provider-owned-binding"
                for item in profile.get("exceptions", ())
            ):
                continue
            with self.subTest(profile_id=profile_id):
                required = list(profile["required_frontmatter"])
                optional = set(profile["optional_frontmatter"])
                self.assertEqual(
                    common_six, [key for key in required if key in common_six]
                )
                self.assertTrue(set(common_six).isdisjoint(optional))

    def test_every_profile_frontmatter_key_has_canonical_order(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        adapted = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        adapted["common"]["frontmatter_order"].remove("identity_recovery")

        findings = validate_registry(adapted)

        self.assertIn(
            "frontmatter-order-contract-invalid", {item.code for item in findings}
        )
        self.assertFalse(validate_registry(raw))

    def test_profile_lifecycles_encode_semantic_entry_and_terminal_states(
        self,
    ) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        expected_profiles = {
            "requirements-package": "requirement",
            "ws-architecture-description": "architecture-description",
            "ws-architecture-decision": "architecture-decision",
            "spec": "spec",
            "plan": "plan",
            "design": "plan",
            "task": "task",
            "policy": "operational-policy",
            "incident": "incident",
            "postmortem": "postmortem",
            "research": "publication",
            "audit": "publication",
            "data": "publication",
        }

        self.assertEqual(
            expected_profiles,
            {
                profile_id: raw["transitions"][profile_id]
                for profile_id in expected_profiles
            },
        )
        for lifecycle_id, lifecycle in raw["lifecycles"].items():
            with self.subTest(lifecycle_id=lifecycle_id):
                statuses = set(lifecycle["statuses"])
                self.assertIn(lifecycle["initial_status"], statuses)
                self.assertEqual(statuses, set(lifecycle["transitions"]))
                self.assertEqual(
                    set(lifecycle["terminal_statuses"]),
                    {
                        status
                        for status, targets in lifecycle["transitions"].items()
                        if not targets
                    },
                )
                reachable = {lifecycle["initial_status"]}
                pending = [lifecycle["initial_status"]]
                while pending:
                    source = pending.pop()
                    for target in lifecycle["transitions"][source]:
                        if target not in reachable:
                            reachable.add(target)
                            pending.append(target)
                self.assertEqual(statuses, reachable)

        lifecycle_statuses = {
            status
            for lifecycle in raw["lifecycles"].values()
            for status in lifecycle["statuses"]
        }
        self.assertEqual(
            lifecycle_statuses,
            set(raw["common"]["allowed_statuses"]),
        )

        orphan = json.loads(json.dumps(raw))
        orphan["common"]["allowed_statuses"].append("orphan-status")
        self.assertIn(
            "lifecycle-status-union-invalid",
            {finding.code for finding in validate_registry(orphan)},
        )

    def test_lifecycle_graph_rejects_incomplete_terminal_and_reachability(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))

        missing_terminal = json.loads(json.dumps(raw))
        missing_terminal["lifecycles"]["task"]["terminal_statuses"].remove("cancelled")
        self.assertIn(
            "lifecycle-terminal-set-invalid",
            {finding.code for finding in validate_registry(missing_terminal)},
        )

        unreachable = json.loads(json.dumps(raw))
        for targets in unreachable["lifecycles"]["task"]["transitions"].values():
            if "cancelled" in targets:
                targets.remove("cancelled")
        self.assertIn(
            "lifecycle-unreachable-status",
            {finding.code for finding in validate_registry(unreachable)},
        )

    def test_every_lifecycle_status_maps_to_one_common_phase(self) -> None:
        # C06 (D06): each kind's status strings map to the common document
        # phases; Release is a product operation, never a document phase.
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        self.assertEqual((), validate_registry(raw))
        for lifecycle in raw["lifecycles"].values():
            self.assertEqual(set(lifecycle["statuses"]), set(lifecycle["phases"]))
            self.assertLessEqual(
                set(lifecycle["phases"].values()),
                {"draft", "review", "current", "closed"},
            )

        missing = json.loads(json.dumps(raw))
        del missing["lifecycles"]["task"]["phases"]["cancelled"]
        unknown = json.loads(json.dumps(raw))
        unknown["lifecycles"]["task"]["phases"]["completed"] = "released"
        self.assertIn(
            "lifecycle-phase-invalid",
            {finding.code for finding in validate_registry(missing)},
        )
        # The schema enum refuses an unknown phase before the semantic check.
        self.assertIn(
            "schema-invalid",
            {finding.code for finding in validate_registry(unknown)},
        )
        schema = json.loads(
            (
                ROOT / "docs/99.templates/01.contracts/document-profile.schema.json"
            ).read_text(encoding="utf-8")
        )
        lifecycle_schema = schema["$defs"]["lifecycle"]["properties"]
        # Without the enum the validator's own phase set still refuses it.
        open_enum = json.loads(json.dumps(schema))
        open_enum["$defs"]["lifecycle"]["properties"]["phases"] = {"type": "object"}
        self.assertIn(
            "lifecycle-phase-invalid",
            {
                finding.code
                for finding in validate_registry(unknown, profile_schema=open_enum)
            },
        )
        # A schema from before the map declares no phases and requires none.
        old_schema = json.loads(json.dumps(schema))
        del old_schema["$defs"]["lifecycle"]["properties"]["phases"]
        historical = json.loads(json.dumps(raw))
        for lifecycle in historical["lifecycles"].values():
            del lifecycle["phases"]
        self.assertNotIn(
            "lifecycle-phase-invalid",
            {
                finding.code
                for finding in validate_registry(historical, profile_schema=old_schema)
            },
        )
        self.assertIn("phases", lifecycle_schema)

    def test_semantic_transition_graphs_reject_lifecycle_shortcuts(self) -> None:
        registry = load_registry()

        self.assertEqual(
            ("in-review", "approved"),
            registry.transitions["requirements-package"]["draft"],
        )
        self.assertEqual(
            ("approved", "draft"),
            registry.transitions["requirements-package"]["in-review"],
        )
        self.assertNotIn(
            "active", registry.transitions["requirements-package"]["approved"]
        )
        self.assertEqual(("ready", "cancelled"), registry.transitions["task"]["draft"])
        self.assertIn("in-progress", registry.transitions["task"]["ready"])
        self.assertIn("blocked", registry.transitions["task"]["in-progress"])
        self.assertIn("in-progress", registry.transitions["task"]["blocked"])
        self.assertNotIn("completed", registry.transitions["task"]["blocked"])
        self.assertIn("ready", registry.transitions["task"]["blocked"])
        self.assertEqual(
            ("investigating",),
            registry.transitions["incident"]["open"],
        )
        self.assertEqual(
            ("mitigated", "resolved"),
            registry.transitions["incident"]["investigating"],
        )
        self.assertEqual(
            ("investigating", "resolved"),
            registry.transitions["incident"]["mitigated"],
        )

    def test_static_generated_outputs_match_the_manifest_owners(self) -> None:
        from scripts.lib.document_governance.references import (
            generated_reference_owners,
        )

        registry = json.loads(
            (ROOT / "docs/99.templates/registry.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            generated_reference_owners(ROOT),
            registry["common"]["generated_outputs"],
        )

    def test_changed_generated_body_requires_exact_manifest_owner_and_output(
        self,
    ) -> None:
        from scripts.lib.document_governance.metadata_validator import (
            build_registry_profiles,
        )
        from scripts.lib.document_governance.references import (
            generated_reference_owners,
        )

        profiles = build_registry_profiles(load_registry())
        # No tracked generator writes a Stage 90 body any more, so
        # `generated_reference_owners` is legitimately empty and cannot supply a
        # positive case. The owner map is built here instead, which keeps the
        # rule under test: a generated body must name its exact manifest owner.
        self.assertEqual({}, generated_reference_owners(ROOT))
        path = pathlib.Path(
            "docs/90.references/03.data/0065-audit-implementation-matrix/README.md"
        )
        owner = "scripts/validation/generate-audit-implementation-matrix.sh"
        profiles["common"]["generated_outputs"] = {path.as_posix(): owner}
        for candidate, generated_by, allowed in (
            (path, owner, True),
            (path, "scripts/forged.py", False),
            (path.with_name("undeclared.md"), owner, False),
        ):
            with self.subTest(path=candidate, owner=generated_by):
                record = Record(
                    candidate,
                    {"profile_id": "data", "generated_by": generated_by},
                    "data",
                )
                findings = validate_body_contract(
                    record, "# Generated\n", profiles, changed_boundary=True
                )
                self.assertEqual(allowed, not findings)

    def test_exact_additional_readme_paths_preserve_profile_validation(self) -> None:
        from scripts.lib.document_governance.metadata_validator import (
            build_registry_profiles,
        )

        registry = load_registry()
        for path in (
            "docs/99.templates/README.md",
            "docs/99.templates/02.templates/README.md",
        ):
            with self.subTest(path=path):
                self.assertEqual("readme", classify_path(path, registry))
                record = Record(
                    pathlib.Path(path),
                    {"status": "active", "type": "sdlc/spec"},
                    "readme",
                )
                self.assertIn(
                    "type-mismatch",
                    {
                        item.code
                        for item in validate_record(
                            record,
                            build_registry_profiles(registry),
                            build_manifest([record]),
                        )
                    },
                )
                self.assertIn(
                    "body-heading-missing",
                    {
                        item.code
                        for item in validate_body_contract(
                            record,
                            "# Navigation\n",
                            build_registry_profiles(registry),
                            changed_boundary=True,
                        )
                    },
                )
        self.assertIsNone(
            classify_path("docs/02.architecture/unknown/README.md", registry)
        )
        for path in ("../outside.md", "docs/03.specs/0104-collision/spec.md"):
            raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
            next(item for item in raw["profiles"] if item["id"] == "readme")[
                "additional_paths"
            ] = [path]
            self.assertTrue(validate_registry(raw))

    def test_operations_move_fixture_readmes_are_exact_package_routes(self) -> None:
        registry = load_registry()
        adapted = build_registry_profiles(registry)
        for path in (
            "tests/fixtures/README.md",
            "tests/fixtures/document_governance/README.md",
            "tests/fixtures/document_governance/operations-moves/README.md",
            "tests/fixtures/opsflow-acceptance/README.md",
        ):
            with self.subTest(path=path):
                self.assertEqual("package-readme", classify_path(path, registry))
                self.assertEqual(
                    "package-readme",
                    infer_artifact_type(pathlib.Path(path), adapted),
                )

        for rejected in (
            "tests/fixtures/opsflow-acceptance/cases.json",
            "tests/fixtures/opsflow-acceptance/candidate.md",
            "tests/fixtures/opsflow-acceptance/nested/README.md",
            "tests/fixtures/Opsflow-Acceptance/README.md",
        ):
            with self.subTest(rejected=rejected):
                self.assertIsNone(classify_path(rejected, registry))
                self.assertEqual(
                    "unsupported", infer_artifact_type(pathlib.Path(rejected), adapted)
                )

        adjacent_fixture = (
            "tests/fixtures/document_governance/operations-moves/candidate.md"
        )
        self.assertIsNone(classify_path(adjacent_fixture, registry))
        self.assertEqual(
            "unsupported",
            infer_artifact_type(pathlib.Path(adjacent_fixture), adapted),
        )

    def test_operations_move_fixture_readmes_are_selected_metadata_records(
        self,
    ) -> None:
        from scripts.lib.document_governance.metadata import lifecycle, profile

        selected_paths = (
            "tests/fixtures/README.md",
            "tests/fixtures/document_governance/README.md",
            "tests/fixtures/document_governance/operations-moves/README.md",
            "tests/fixtures/opsflow-acceptance/README.md",
        )
        adjacent_fixture = (
            "tests/fixtures/document_governance/operations-moves/candidate.md"
        )
        for path in selected_paths:
            with self.subTest(path=path):
                self.assertEqual(
                    pathlib.Path(path), profile._normalized_target_path(path)
                )
        self.assertIsNone(profile._normalized_target_path(adjacent_fixture))

        profiles = build_registry_profiles(load_registry())
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for path in selected_paths:
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, target)
            adjacent = root / adjacent_fixture
            adjacent.write_text("# Unregistered fixture\n", encoding="utf-8")
            with mock.patch.object(lifecycle, "_tracked_markdown", return_value=[]):
                records = lifecycle.collect_records(
                    root,
                    profiles,
                    selected_paths=(*selected_paths, adjacent_fixture),
                )

        self.assertEqual(
            list(selected_paths), [record.path.as_posix() for record in records]
        )
        self.assertEqual(
            {"package-readme"}, {record.artifact_type for record in records}
        )

    def test_bounded_readers_reject_regular_to_fifo_swaps_without_blocking(
        self,
    ) -> None:
        from scripts.lib.document_governance import (
            architecture,
            identity_history,
            requirements,
            spec_packages,
        )

        def read_spec(path):
            descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                return spec_packages._read_regular_utf8_at(
                    descriptor, path.name, str(path), spec_packages._LoadBudget()
                )
            finally:
                os.close(descriptor)

        readers = (
            lambda path: registry_module._read_regular_file(path, 1024),
            architecture._read_regular_utf8,
            identity_history._read_identity_source,
            requirements._read_regular_utf8,
            read_spec,
        )
        real_open = os.open
        for reader in readers:
            with (
                self.subTest(reader=reader.__name__),
                tempfile.TemporaryDirectory() as directory,
            ):
                path = pathlib.Path(directory) / "input.md"
                path.write_text("safe\n", encoding="utf-8")

                def swap(name, flags, *args, **kwargs):
                    if pathlib.Path(name).name == path.name:
                        path.unlink()
                        os.mkfifo(path)
                        self.assertTrue(
                            flags & os.O_NONBLOCK, "FIFO open must not block"
                        )
                    return real_open(name, flags, *args, **kwargs)

                with mock.patch.object(os, "open", side_effect=swap):
                    with self.assertRaises(
                        (ValueError, identity_history.IdentityHistoryError)
                    ):
                        reader(path)

    def test_default_authority_is_registry_json(self) -> None:
        registry = load_registry()

        self.assertEqual(registry.source.as_posix(), "docs/99.templates/registry.json")
        self.assertEqual(DEFAULT_REGISTRY, ROOT / registry.source)
        self.assertNotIn("release", registry.profiles)
        self.assertGreater(registry.identity_spaces["requirement"].next_number, 0)

    def test_shared_navigation_type_keeps_distinct_path_profiles(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        profiles = raw["profiles"]

        self.assertTrue(profiles)
        self.assertTrue(all("id" in profile for profile in profiles))
        self.assertTrue(all("profile_id" not in profile for profile in profiles))
        profile_ids = [profile["id"] for profile in profiles]
        self.assertEqual(len(profile_ids), len(set(profile_ids)))
        navigation = [
            profile for profile in profiles if profile["type"] == "common/readme"
        ]
        self.assertGreater(len(navigation), 1)
        self.assertTrue(
            all(
                profile["lifecycle_id"] == "navigation"
                and profile["identity_relation"] == "none"
                and profile.get("artifact_id_pattern") is None
                for profile in navigation
            )
        )
        self.assertNotIn(
            "profile-type-duplicate", {item.code for item in validate_registry(raw)}
        )
        registry = load_registry()
        self.assertEqual(
            "reference-category-readme",
            classify_path("docs/90.references/01.research/README.md", registry),
        )
        self.assertEqual(
            "research",
            classify_path(
                "docs/90.references/01.research/0002-agentic-engineering-research-pack/README.md",
                registry,
            ),
        )

        duplicate_type = json.loads(json.dumps(raw))
        duplicate_type["profiles"][1]["type"] = duplicate_type["profiles"][0]["type"]
        self.assertIn(
            "profile-type-duplicate",
            {finding.code for finding in validate_registry(duplicate_type)},
        )

    def test_template_roles_declare_explicit_profile_lists(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        known_profiles = {profile["id"] for profile in raw["profiles"]}
        sources: list[str] = []

        for role, definition in raw["template_roles"].items():
            with self.subTest(role=role):
                self.assertLessEqual(
                    {"source", "profiles", *TEMPLATE_DEFINITION_FIELDS}, set(definition)
                )
                self.assertLessEqual(set(definition), TEMPLATE_ROLE_KEYS)
                profiles = definition["profiles"]
                self.assertIsInstance(profiles, list)
                self.assertTrue(profiles)
                self.assertEqual(len(profiles), len(set(profiles)))
                self.assertLessEqual(set(profiles), known_profiles)
                self.assertEqual(
                    set(profiles),
                    {
                        profile["id"]
                        for profile in raw["profiles"]
                        if profile.get("template_id") == role
                    },
                )
                sources.append(definition["source"])

        self.assertEqual(len(sources), len(set(sources)))

    def test_template_role_consumers_are_tracked_files(self) -> None:
        # TemplateDefinition contract: consumer_paths lists consumers actually
        # found; a `role:` token or a missing path is not evidence of a file.
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        tracked = set(
            subprocess.run(
                ["git", "ls-files", "-z"],
                cwd=ROOT,
                capture_output=True,
                check=True,
                text=True,
            ).stdout.split("\0")
        )
        for role, definition in raw["template_roles"].items():
            for path in definition["consumer_paths"]:
                with self.subTest(role=role, path=path):
                    self.assertIn(path, tracked)

    def test_authored_frontmatter_schema_is_closed_and_unambiguous(self) -> None:
        schema_path = (
            ROOT / "docs/99.templates/01.contracts/document-frontmatter.schema.json"
        )
        self.assertTrue(schema_path.is_file())
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(
            "https://hy-home.invalid/schemas/document-frontmatter.schema.json",
            schema["$id"],
        )
        findings = validate_frontmatter(
            {"version": "0.1.0", "unexpected_key": "value"}, schema_path
        )
        self.assertEqual(
            {"frontmatter-schema-invalid"},
            {finding.code for finding in findings},
        )
        self.assertIs(schema["additionalProperties"], False)
        hook_values = _parse_frontmatter_text(
            (
                ROOT / ".agents/governance/hooks/hookify.block-absolute-file-link.md"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual((), validate_frontmatter(hook_values, schema_path))

    def test_retired_branch_integration_receipt_is_rejected(self) -> None:
        registry = load_registry()
        schema_path = (
            ROOT / "docs/99.templates/01.contracts/document-frontmatter.schema.json"
        )
        self.assertTrue(
            all(
                "branch_integration_receipts" not in profile["optional_frontmatter"]
                for profile in registry.profiles.values()
            )
        )
        self.assertNotIn(
            "branch_integration_receipts", registry.common["frontmatter_order"]
        )
        self.assertEqual(
            {"frontmatter-schema-invalid"},
            {
                finding.code
                for finding in validate_frontmatter(
                    {"branch_integration_receipts": [{"disposition": "x"}]},
                    schema_path,
                )
            },
        )

    def test_a_legacy_status_in_stage_01_to_03_is_an_invalid_status(self) -> None:
        import re

        from scripts.lib.document_governance import metadata_validator

        profiles = build_registry_profiles(load_registry())
        for relative, source in _stage_01_to_03_sources().items():
            for status in ("deprecated", "superseded", "retired", "archived"):
                with self.subTest(path=relative, status=status):
                    changed = re.sub(
                        r"^status: .*$",
                        f'status: "{status}"',
                        source,
                        count=1,
                        flags=re.M,
                    )
                    self.assertNotEqual(source, changed)
                    record = metadata_validator._record_from_text(
                        pathlib.Path(relative), changed, profiles=profiles
                    )
                    self.assertIn(
                        "invalid-status",
                        {item.code for item in validate_record(record, profiles, {})},
                    )

    def test_a_lineage_key_in_stage_01_to_03_is_type_inappropriate(self) -> None:
        from scripts.lib.document_governance import metadata_validator

        profiles = build_registry_profiles(load_registry())
        sources = _stage_01_to_03_sources()
        for relative in (
            "docs/01.requirements/0012-laboratory.md",
            "docs/03.specs/0001-fixture/spec.md",
        ):
            source = sources[relative]
            for key in ("supersedes", "superseded_by"):
                with self.subTest(path=relative, key=key):
                    changed = source.replace(
                        "\ncreated:", f'\n{key}: "REQ-0099"\ncreated:', 1
                    )
                    self.assertNotEqual(source, changed)
                    record = metadata_validator._record_from_text(
                        pathlib.Path(relative), changed, profiles=profiles
                    )
                    self.assertIn(
                        "type-inappropriate-key",
                        {item.code for item in validate_record(record, profiles, {})},
                    )

    def test_stage_01_to_03_lifecycles_offer_no_legacy_status(self) -> None:
        registry = load_registry()
        legacy = {"deprecated", "superseded", "retired", "archived"}
        stage_roots = ("docs/01.", "docs/02.", "docs/03.")
        stage_profiles = sorted(
            profile_id
            for profile_id, profile in registry.profiles.items()
            if profile.get("lifecycle_id")
            and any(
                str(path).startswith(stage_roots)
                for path in (
                    profile.get("path_pattern", ""),
                    *profile.get("additional_paths", ()),
                )
            )
        )
        self.assertIn("folder-agent-guide", stage_profiles)
        self.assertIn("task", stage_profiles)
        for profile_id in stage_profiles:
            with self.subTest(profile=profile_id):
                profile = registry.profiles[profile_id]
                statuses = set(registry.lifecycles[profile["lifecycle_id"]])
                self.assertFalse(statuses & legacy)
                self.assertFalse(
                    {"supersedes", "superseded_by"}
                    & set(profile.get("optional_frontmatter", ()))
                )

    def test_guide_implementation_services_has_one_optional_typed_contract(
        self,
    ) -> None:
        registry = load_registry()
        schema_path = (
            ROOT / "docs/99.templates/01.contracts/document-frontmatter.schema.json"
        )
        guide = registry.profiles["guide"]
        self.assertIn("implementation_services", guide["optional_frontmatter"])
        self.assertTrue(
            all(
                "implementation_services" not in profile["optional_frontmatter"]
                for profile_id, profile in registry.profiles.items()
                if profile_id != "guide"
            )
        )
        self.assertIn("implementation_services", registry.common["frontmatter_order"])

        valid = {
            "implementation_services": {
                "infra/04-data/cassandra/docker-compose.yml": [
                    "cassandra-node1",
                    "cassandra-exporter",
                ]
            }
        }
        self.assertEqual((), validate_frontmatter(valid, schema_path))
        for value in (
            {},
            {"infra/example/docker-compose.yml": []},
            {"infra/example/docker-compose.yml": ["service", "service"]},
            {"/infra/example/docker-compose.yml": ["service"]},
            {"infra/example/../docker-compose.yml": ["service"]},
            {"docs/example/docker-compose.yml": ["service"]},
            {"infra/example/docker-compose.yml": ["invalid service"]},
        ):
            with self.subTest(value=value):
                self.assertEqual(
                    {"frontmatter-schema-invalid"},
                    {
                        finding.code
                        for finding in validate_frontmatter(
                            {"implementation_services": value}, schema_path
                        )
                    },
                )

        template = (
            ROOT / "docs/99.templates/02.templates/05.operations/guide.template.md"
        ).read_text(encoding="utf-8")
        self.assertIn("implementation_services", template)
        self.assertIn("Service Guides", template)
        self.assertIn("workspace and process Guides omit", template)

    def test_guide_lab_binding_is_the_lab_entrypoint_and_cannot_escape(self):
        schema = (
            ROOT / "docs/99.templates/01.contracts/document-frontmatter.schema.json"
        )
        self.assertEqual(
            (),
            validate_frontmatter(
                {
                    "implementation_services": {
                        "labs/supabase/docker-compose.yml": ["auth"]
                    }
                },
                schema,
            ),
        )
        for source in (
            "labs/nested/supabase.yml",
            "labs/../supabase.yml",
            "/labs/supabase/docker-compose.yml",
            "Labs/supabase.yml",
            "labs/Supabase.yml",
            "labs/.supabase.yml",
            "labs/supabase.yaml",
            "labs/*.yml",
            "labs/supabase.yml",
            "labs/supabase/nested/docker-compose.yml",
        ):
            with self.subTest(source=source):
                self.assertTrue(
                    validate_frontmatter(
                        {"implementation_services": {source: ["auth"]}}, schema
                    )
                )

    def test_registered_templates_use_one_placeholder_grammar(self) -> None:
        registry = load_registry()

        for role, definition in registry.template_roles.items():
            source = ROOT / str(definition.get("native_source", definition["source"]))
            text = source.read_text(encoding="utf-8")
            with self.subTest(role=role):
                if source.suffix == ".md":
                    tokens = re.findall(r"{{([^{}]+)}}", text)
                    self.assertTrue(tokens)
                    self.assertTrue(
                        all(re.fullmatch(r"[A-Z][A-Z0-9_]*", token) for token in tokens)
                    )
                    self.assertNotRegex(text, r"<[a-z][a-z0-9_ -]*>")
                    self.assertNotIn("YYYY-MM-DD", text)
                    self.assertNotIn('"#.#.#"', text)
                    self.assertIn("<!-- Author prompt:", text)
                    values = _parse_frontmatter_text(text)
                    if "version" in values:
                        self.assertEqual("0.1.0", values["version"])
                else:
                    native_tokens = re.findall(r"__([^_][A-Za-z0-9_]*)__", text)
                    self.assertTrue(native_tokens)
                    self.assertTrue(
                        all(
                            re.fullmatch(r"[A-Z][A-Z0-9_]*", token)
                            for token in native_tokens
                        )
                    )

    def test_operations_templates_prompt_for_applicable_service_contracts(self) -> None:
        template_root = ROOT / "docs/99.templates/02.templates/05.operations"
        expected = {
            "guide.template.md": (
                "actual implementation",
                "service profiles",
                "network and exposure",
                "data and persistence",
                "dependency",
                "environment and secret names",
                "resources",
                "security",
                "normal use",
                "backup prerequisites and recovery",
                "upgrade and migration",
                "official sources",
            ),
            "policy.template.md": (
                "authentication",
                "secret handling",
                "data retention",
                "resource limits",
                "upgrade and migration",
                "removal or decommission",
            ),
            "runbook.template.md": (
                "preconditions",
                "static checks",
                "diagnosis and logs",
                "authorized start, stop, and restart",
                "backup and restore",
                "upgrade and migration",
                "rollback",
                "verification",
                "escalation",
                "current image",
            ),
        }

        for name, phrases in expected.items():
            text = (template_root / name).read_text(encoding="utf-8").casefold()
            with self.subTest(template=name):
                self.assertIn("for a service subject", text)
                self.assertIn("omit nonapplicable fields without filler", text)
                for phrase in phrases:
                    self.assertIn(phrase, text)

    def test_registry_is_deeply_immutable(self) -> None:
        registry = load_registry()

        with self.assertRaises(TypeError):
            registry.profiles["spec"] = {}
        with self.assertRaises(TypeError):
            registry.profiles["spec"]["statuses"] = ()

    def test_prefixless_profiles_and_full_requirement_ids(self) -> None:
        registry = load_registry()

        self.assertEqual(
            classify_path(
                pathlib.PurePosixPath("docs/03.specs/0153-example/spec.md"),
                registry,
            ),
            "spec",
        )
        requirement = registry.identity_spaces["requirement"]
        self.assertEqual("REQ-", requirement.prefix)
        self.assertTrue(
            {"REQ-0001.FR", "REQ-0001.NFR", "REQ-0001.IF"}
            <= set(requirement.child_spaces)
        )
        self.assertEqual(
            (1, 2, 3, 4), requirement.child_spaces["REQ-0001.FR"].current_issued
        )
        self.assertEqual((), requirement.child_spaces["REQ-0001.IF"].current_issued)
        self.assertEqual((1,), requirement.child_spaces["REQ-0001.IF"].reserved_history)

    def test_specific_profile_wins_over_unsupported_fallback(self) -> None:
        registry = load_registry()

        self.assertEqual(
            "requirements-package",
            classify_path("docs/01.requirements/0001-example.md", registry),
        )

    def test_package_indexes_and_machine_contracts_are_registered(self) -> None:
        registry = load_registry()

        expected = {
            "docs/90.references/02.audits/README.md": "reference-category-readme",
            "docs/03.specs/0153-example/02.contracts/openapi.yaml": "openapi-contract",
            "docs/03.specs/0153-example/02.contracts/schema.graphql": "graphql-contract",
            "docs/03.specs/0153-example/02.contracts/service.proto": "proto-contract",
            "docs/05.operations/01.guides/README.md": "readme",
            "docs/05.operations/02.policies/README.md": "readme",
            "docs/05.operations/03.runbooks/README.md": "readme",
        }
        for path, profile_id in expected.items():
            with self.subTest(path=path):
                self.assertEqual(profile_id, classify_path(path, registry))

        guide = registry.profiles["guide"]
        self.assertEqual("GDE-{number:4}", guide["artifact_id_pattern"])
        self.assertEqual("direct", guide["identity_relation"])
        member = pathlib.PurePosixPath("docs/05.operations/01.guides/0051-example.md")
        self.assertEqual(
            [],
            validate_stable_identity(
                member,
                {"type": "operation/guide", "artifact_id": "GDE-0051"},
                registry.profiles,
            ),
        )
        # The file number is the artifact number, so a renumbered file fails.
        self.assertNotEqual(
            [],
            validate_stable_identity(
                member,
                {"type": "operation/guide", "artifact_id": "GDE-0052"},
                registry.profiles,
            ),
        )

    def test_operations_subject_readme_profile_is_absent(self) -> None:
        registry = load_registry()

        self.assertNotIn("operations-subject-readme", registry.profiles)
        self.assertNotIn("operations-subject-readme", registry.transitions)
        self.assertNotIn("operations-domain-readme", registry.profiles)
        self.assertNotIn("operations-domain-readme", registry.transitions)
        self.assertIsNone(
            classify_path("docs/05.operations/catalog/04-data/README.md", registry)
        )
        self.assertIsNone(
            classify_path(
                "docs/05.operations/catalog/04-data/0051-example/README.md",
                registry,
            )
        )

    def test_registered_numeric_identities_do_not_use_substring_matches(self) -> None:
        profiles = load_registry().profiles
        examples = (
            (
                pathlib.PurePosixPath("docs/05.operations/01.guides/10012-wrong.md"),
                {"type": "operation/guide", "artifact_id": "GDE-0012"},
            ),
            (
                pathlib.PurePosixPath("docs/03.specs/9999-contains-0015/plan.md"),
                {"type": "sdlc/plan", "artifact_id": "SPEC-0015-PLAN-0001"},
            ),
        )
        for path, metadata in examples:
            with self.subTest(path=path):
                self.assertIn(
                    "path-id-mismatch",
                    {
                        finding.code
                        for finding in validate_stable_identity(
                            path, metadata, profiles
                        )
                    },
                )

    def test_every_markdown_template_references_a_profile_not_a_target_path(
        self,
    ) -> None:
        registry = load_registry()

        for role, template in registry.template_roles.items():
            source = template["source"]
            if not str(source).endswith(".md"):
                continue
            with self.subTest(role=role):
                text = (ROOT / str(source)).read_text(encoding="utf-8")
                values = _parse_frontmatter_text(text)
                profile = registry.profiles[
                    "template-source"
                    if template.get("native_source")
                    else str(template["profiles"][0])
                ]
                self.assertEqual(
                    (),
                    validate_frontmatter(
                        resolve_template_placeholders(
                            registry_module.normalize_profile_frontmatter(
                                values, profile
                            )
                        )
                    ),
                )
                output = template.get("native_source", source)
                if str(output).endswith(".md"):
                    text = (ROOT / str(output)).read_text(encoding="utf-8")
                    values = _parse_frontmatter_text(text)
                    profile = registry.profiles[str(template["profiles"][0])]
                elif template.get("native_source"):
                    self.assertEqual("common/template-source", values["type"])
                    self.assertEqual(role, values["template_id"])
                if _declares_provider_binding(profile):
                    # A provider runtime owns this binding, so it declares no type.
                    self.assertIn("name:", text)
                    self.assertNotIn("type:", text)
                else:
                    self.assertIn("type:", text)
                self.assertEqual(
                    (),
                    validate_frontmatter(
                        resolve_template_placeholders(
                            registry_module.normalize_profile_frontmatter(
                                values, profile
                            )
                        )
                    ),
                )
                self.assertNotIn("docs/01.requirements/", text)
                self.assertNotIn("docs/02.architecture/", text)
                self.assertNotIn("docs/03.specs/", text)
                self.assertNotIn("docs/05.operations/", text)
                self.assertNotIn("docs/90.references/", text)
                self.assertNotIn("docs/98.archive/", text)

    def test_operations_profiles_do_not_delegate_current_membership_to_archive(
        self,
    ) -> None:
        from scripts.lib.document_governance.metadata_validator import (
            build_registry_profiles,
        )

        registry = load_registry()
        profiles = build_registry_profiles(registry)["profiles"]

        for profile_id in ("guide", "policy", "runbook"):
            with self.subTest(profile_id=profile_id):
                traceability = registry.profiles[profile_id]["traceability"]
                self.assertNotIn("membership_authority", traceability)
                self.assertTrue(profiles[profile_id]["allow_empty_parents"])

    def test_every_copy_template_is_registered(self) -> None:
        registry = load_registry()
        registered = {
            pathlib.Path(str(source))
            for value in registry.template_roles.values()
            for source in (
                value["source"],
                *([value["native_source"]] if value.get("native_source") else []),
            )
        }
        actual = {
            path.relative_to(ROOT)
            for path in (ROOT / "docs/99.templates/02.templates").rglob("*")
            if path.is_file()
            and ".template." in path.name
            # Runtime projections are provider-owned bindings, not copy sources.
            and not path.name.endswith("-projection.template.md")
        }

        self.assertEqual(actual, registered)

    def test_invalid_registry_mutations_fail_closed(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        mutations: dict[str, Callable[[dict], object]] = {
            "duplicate-profile-id": lambda value: value["profiles"].append(
                dict(value["profiles"][0])
            ),
            "non-monotonic-identity": lambda value: value["identity_spaces"][
                "requirement"
            ].update(
                {"next_number": value["identity_spaces"]["requirement"]["high_water"]}
            ),
            "reserved-history-reissue": lambda value: value["identity_spaces"][
                "requirement"
            ]["child_spaces"]["REQ-0003.FR"]["current_issued"].append(5),
            "incomplete-allocation-history": lambda value: value["identity_spaces"][
                "requirement"
            ]["child_spaces"]["REQ-0003.FR"]["reserved_history"].remove(5),
            "unknown-transition": lambda value: value["lifecycles"]["living"][
                "transitions"
            ]["draft"].append("completed"),
            "release-profile": lambda value: value["profiles"].append(
                {
                    **value["profiles"][0],
                    "id": "release",
                    "path_pattern": "docs/05.operations/releases/{number:4}-{slug}.md",
                }
            ),
            "concrete-template-target": lambda value: value["template_roles"][
                "sdlc/requirement"
            ].update({"target_path": "docs/01.requirements/0001-example.md"}),
            "profile-transition-mismatch": lambda value: value["transitions"].update(
                {"spec": "execution"}
            ),
            "index-profile-unknown": lambda value: value["indexes"].update(
                {"docs/03.specs/README.md": "typo-profile"}
            ),
            "template-source-traversal": lambda value: value["template_roles"][
                "sdlc/requirement"
            ].update(
                {"source": ("docs/99.templates/02.templates/../../outside.template.md")}
            ),
            "artifact-token-unknown": lambda value: value["profiles"][0].update(
                {"artifact_id_pattern": "REQ-{bogus:4}"}
            ),
            "traceability-profile-unknown": lambda value: value["profiles"][0][
                "traceability"
            ].update({"allowed_parent_profiles": ["typo-profile"]}),
            "template-id-mismatch": lambda value: value["profiles"][0].update(
                {"template_id": "sdlc/architecture-decision"}
            ),
            "frontmatter-overlap": lambda value: value["profiles"][0][
                "optional_frontmatter"
            ].append(value["profiles"][0]["required_frontmatter"][0]),
            "flattened-requirement-child-space": lambda value: value["identity_spaces"][
                "requirement"
            ]["child_spaces"].update(
                {
                    "FR": value["identity_spaces"]["requirement"]["child_spaces"].pop(
                        "REQ-0001.FR"
                    )
                }
            ),
            "missing-requirement-package-spaces": lambda value: [
                value["identity_spaces"]["requirement"]["child_spaces"].pop(
                    f"REQ-0001.{kind}"
                )
                for kind in ("FR", "NFR", "IF")
            ],
            "repeated-path-separator": lambda value: value["profiles"][0].update(
                {"path_pattern": "docs//01.requirements/{number:4}-{slug}.md"}
            ),
            "dot-path-segment": lambda value: value["profiles"][0].update(
                {"path_pattern": "docs/./01.requirements/{number:4}-{slug}.md"}
            ),
            "parent-path-segment": lambda value: value["profiles"][0].update(
                {"path_pattern": "docs/../01.requirements/{number:4}-{slug}.md"}
            ),
            "backslash-path-separator": lambda value: value["profiles"][0].update(
                {"path_pattern": "docs\\01.requirements\\{number:4}-{slug}.md"}
            ),
            "unmatched-opening-brace": lambda value: value["profiles"][0].update(
                {"path_pattern": "docs/01.requirements/{number:4}-{slug.md"}
            ),
            "unmatched-closing-brace": lambda value: value["profiles"][0].update(
                {"path_pattern": "docs/01.requirements/number:4}-{slug}.md"}
            ),
            "path-control-character": lambda value: value["profiles"][0].update(
                {"path_pattern": "docs/01.requirements/\n{number:4}-{slug}.md"}
            ),
            "path-unicode-control": lambda value: value["profiles"][0].update(
                {"path_pattern": "docs/01.requirements/\u0085{number:4}-{slug}.md"}
            ),
            "path-unicode-format": lambda value: value["profiles"][0].update(
                {"path_pattern": "docs/01.requirements/\u200b{number:4}-{slug}.md"}
            ),
            "markdown-frontmatter-policy-bypass": lambda value: next(
                profile for profile in value["profiles"] if profile["id"] == "guide"
            ).update(
                {
                    "frontmatter_policy": "absent",
                    "required_frontmatter": [],
                    "optional_frontmatter": [],
                }
            ),
        }

        for name, mutate in mutations.items():
            candidate = json.loads(json.dumps(raw))
            mutate(candidate)
            with self.subTest(name=name):
                self.assertTrue(validate_registry(candidate))

    def test_requirement_allocation_transition_rejects_coherent_reclassification(
        self,
    ) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        allocation = raw["identity_spaces"]["requirement"]["child_spaces"][
            "REQ-0003.FR"
        ]
        allocation["reserved_history"].remove(5)
        allocation["current_issued"].append(5)
        baseline = registry_module.load_trusted_requirement_allocation_baseline(":")

        self.assertEqual((), validate_registry(raw))
        findings = validate_registry(
            raw,
            trusted_requirement_baseline=baseline,
            allow_requirement_allocation_transition=True,
        )

        self.assertIn(
            "requirement-reserved-history-reclassified",
            {finding.code for finding in findings},
        )

    def test_sibling_space_may_advance_by_reservation_but_not_by_a_gap(
        self,
    ) -> None:
        """FR, NFR, and IF share one sequence: the non-issuing siblings advance
        their high-water by recording the same numbers as reservations."""

        baseline = registry_module.load_trusted_requirement_allocation_baseline(":")

        allocated = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        spaces = allocated["identity_spaces"]["requirement"]["child_spaces"]
        issuing = spaces["REQ-0014.FR"]
        allocation = issuing["high_water"] + 1
        issuing["current_issued"].append(allocation)
        issuing["high_water"] = allocation
        issuing["next_number"] = allocation + 1
        for sibling in ("REQ-0014.NFR", "REQ-0014.IF"):
            space = spaces[sibling]
            space["reserved_history"] = sorted(
                set(space["reserved_history"])
                | set(range(1, allocation + 1)) - set(space["current_issued"])
            )
            space["high_water"] = allocation
            space["next_number"] = allocation + 1

        self.assertEqual(
            (),
            validate_registry(
                allocated,
                trusted_requirement_baseline=baseline,
                allow_requirement_allocation_transition=True,
            ),
        )

        gapped = json.loads(json.dumps(allocated))
        gapped_space = gapped["identity_spaces"]["requirement"]["child_spaces"][
            "REQ-0014.NFR"
        ]
        gapped_space["reserved_history"].remove(allocation)
        gapped_space["high_water"] = allocation + 1
        gapped_space["next_number"] = allocation + 2

        self.assertIn(
            "requirement-allocation-transition-invalid",
            {
                finding.code
                for finding in validate_registry(
                    gapped,
                    trusted_requirement_baseline=baseline,
                    allow_requirement_allocation_transition=True,
                )
            },
        )

    def test_requirement_allocation_transition_requires_trusted_baseline(
        self,
    ) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))

        findings = validate_registry(
            raw,
            allow_requirement_allocation_transition=True,
        )

        self.assertIn(
            "requirement-allocation-baseline-required",
            {finding.code for finding in findings},
        )

    def test_requirement_root_high_water_cannot_regress_or_orphan_child_spaces(
        self,
    ) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        requirement = raw["identity_spaces"]["requirement"]
        # Three below the current high-water orphans three child spaces.
        requirement["high_water"] -= 3
        requirement["next_number"] = requirement["high_water"] + 1
        baseline = registry_module.load_trusted_requirement_allocation_baseline(":")

        snapshot_codes = {finding.code for finding in validate_registry(raw)}
        transition_codes = {
            finding.code
            for finding in validate_registry(
                raw,
                trusted_requirement_baseline=baseline,
                allow_requirement_allocation_transition=True,
            )
        }

        self.assertIn(
            "requirement-child-space-above-package-high-water", snapshot_codes
        )
        self.assertIn("requirement-package-high-water-regressed", transition_codes)

        advanced = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        advanced_requirement = advanced["identity_spaces"]["requirement"]
        allocated = advanced_requirement["high_water"] + 1
        advanced_requirement["high_water"] = allocated
        advanced_requirement["next_number"] = allocated + 1
        for kind in ("FR", "NFR", "IF"):
            child = json.loads(
                json.dumps(advanced_requirement["child_spaces"][f"REQ-0001.{kind}"])
            )
            child["prefix"] = f"REQ-{allocated:04d}-{kind}-"
            advanced_requirement["child_spaces"][f"REQ-{allocated:04d}.{kind}"] = child
        self.assertEqual(
            (),
            validate_registry(
                advanced,
                trusted_requirement_baseline=baseline,
                allow_requirement_allocation_transition=True,
            ),
        )

    def test_candidate_allocation_bounds_fail_without_finding_expansion(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        requirement = raw["identity_spaces"]["requirement"]
        requirement["high_water"] = 10_000
        requirement["next_number"] = 10_001

        # CPU time: the bound is on the work done, not on the load of the host.
        started = time.process_time()
        findings = validate_registry(raw)
        elapsed = time.process_time() - started

        self.assertLess(elapsed, 2.0)
        self.assertLessEqual(len(findings), 6)
        self.assertIn(
            "identity-allocation-bound-exceeded",
            {finding.code for finding in findings},
        )
        self.assertNotIn(
            "requirement-package-space-missing",
            {finding.code for finding in findings},
        )

        schema = json.loads(
            registry_module.DEFAULT_PROFILE_SCHEMA.read_text(encoding="utf-8")
        )["$defs"]["identitySpace"]["properties"]
        self.assertEqual(9_999, schema["high_water"]["maximum"])
        self.assertEqual(9_999, schema["next_number"]["maximum"])
        for field in ("current_issued", "reserved_history"):
            self.assertEqual(9_999, schema[field]["maxItems"])
            self.assertEqual(9_999, schema[field]["items"]["maximum"])
        self.assertEqual(9_999, schema["child_spaces"]["maxProperties"])

    def test_trusted_commit_ref_is_resolved_once_before_blob_reads(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            baseline_oid = _allocation_git_fixture(root)
            self.assertEqual(
                0, _fixture_git(root, "branch", "moving", baseline_oid).returncode
            )
            _reclassify_fixture_allocation(root)
            self.assertEqual(0, _fixture_git(root, "add", ".").returncode)
            self.assertEqual(
                0,
                _fixture_git(root, "commit", "-qm", "candidate").returncode,
            )
            candidate_oid = _fixture_git(root, "rev-parse", "HEAD").stdout.strip()
            original = registry_module._git_read
            calls: list[tuple[str, ...]] = []
            moved = False

            def moving_ref(args, *, root):
                nonlocal moved
                calls.append(tuple(args))
                result = original(args, root=root)
                if args[:2] == ["rev-parse", "--verify"]:
                    self.assertEqual(
                        0,
                        _fixture_git(
                            root, "branch", "-f", "moving", candidate_oid
                        ).returncode,
                    )
                    moved = True
                return result

            with mock.patch.object(
                registry_module, "_git_read", side_effect=moving_ref
            ):
                baseline = registry_module.load_trusted_requirement_allocation_baseline(
                    "moving", root=root
                )

            self.assertTrue(moved)
            self.assertEqual(baseline_oid, baseline.source)
            self.assertNotIn(5, baseline.child_spaces["REQ-0003.FR"].current_issued)
            self.assertEqual(
                1,
                sum(any("moving" in argument for argument in call) for call in calls),
            )

    def test_trusted_index_snapshot_reads_captured_blob_oids(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            _allocation_git_fixture(root)
            original = registry_module._git_read
            index_changed = False

            def moving_index(args, *, root):
                nonlocal index_changed
                result = original(args, root=root)
                if args[:2] == ["ls-files", "--stage"]:
                    _reclassify_fixture_allocation(root)
                    self.assertEqual(0, _fixture_git(root, "add", ".").returncode)
                    index_changed = True
                return result

            with mock.patch.object(
                registry_module, "_git_read", side_effect=moving_index
            ):
                baseline = registry_module.load_trusted_requirement_allocation_baseline(
                    ":", root=root
                )

            self.assertTrue(index_changed)
            self.assertNotIn(5, baseline.child_spaces["REQ-0003.FR"].current_issued)

    def test_bounded_process_caps_stdout_and_stderr_before_buffering(self) -> None:
        cases = {
            "stdout": "import sys; sys.stdout.write('x' * 4096)",
            "stderr": "import sys; sys.stderr.write('x' * 4096)",
        }
        for channel, source in cases.items():
            with self.subTest(channel=channel):
                with self.assertRaisesRegex(RegistryError, f"{channel}.*byte limit"):
                    registry_module._run_bounded_process(
                        [sys.executable, "-c", source],
                        stdout_limit=64,
                        stderr_limit=64,
                    )

    def test_explicit_pinned_commit_allocation_baseline_is_supported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            oid = _allocation_git_fixture(root)

            baseline = registry_module.load_trusted_requirement_allocation_baseline(
                oid, root=root
            )

            self.assertEqual(oid, baseline.source)
            self.assertEqual(
                load_registry().identity_spaces["requirement"].high_water,
                baseline.package_high_water,
            )

    def test_every_canonical_markdown_profile_has_a_satisfiable_profile_id_contract(
        self,
    ) -> None:
        registry = load_registry()
        adapted = build_registry_profiles(registry)
        profile_map = adapted["profiles"]

        def render(value: str) -> str:
            replacements = {
                "{number:4}": "0001",
                "{package_number:4}": "0001",
                "{task_number:4}": "0001",
                "{member_number:4}": "0001",
                "{retired_artifact_id}": "SPEC-0001",
                "{year:4}": "2026",
                "{slug}": "example",
                "{domain}": "04-data",
                "{stage}": "01.requirements",
            }
            for token, replacement in replacements.items():
                value = value.replace(token, replacement)
            return value

        values_by_key: dict[str, object] = {
            "status": "draft",
            "artifact_id": "EXAMPLE-0001",
            "title": "Example",
            "owner": "@buenhyden",
            "version": "0.1.0",
            "type": "",
            "document_scope": {"subject": "Example", "layer": "workspace"},
            "parent_ids": [],
            "created": "2026-08-20",
            "updated": "2026-08-20",
            "next_review_at": "2026-09-20",
            "observed_at": "2026-08-20",
            "reviewed_at": "2026-08-20",
            "occurred_at": "2026-08-20T00:00:00Z",
            "layer": "governance",
            "scope": "common",
            "function_id": "example",
            "owner_agent": "rules-engineer",
            "agent_id": "rules-engineer",
            "tier": "worker",
            "work_profile": "routine-validation",
            "permission_profile": "read-only",
            "tool_profile": "inspection",
            "skill_ids": ["policy-gate-agent"],
            "generated_by": "scripts/validation/check-document-metadata.py",
        }
        markdown_profiles = {
            profile_id: profile
            for profile_id, profile in registry.profiles.items()
            if profile.get("frontmatter_policy") == "required"
            and not any(
                item.get("kind") == "provider-owned-binding"
                for item in profile.get("exceptions", ())
            )
        }
        self.assertTrue(
            {
                "reference-category-readme",
                "readme",
                "governance-policy",
                "governance-hook-policy",
                "governance-role",
                "governance-skill",
                "governance-provider",
                "governance-sdlc",
                "generated",
                "documentation-readme",
            }
            <= set(markdown_profiles)
        )
        for profile_id, profile in markdown_profiles.items():
            with self.subTest(profile_id=profile_id):
                required = set(profile["required_frontmatter"])
                optional = set(profile["optional_frontmatter"])
                self.assertIn("type", required)
                self.assertNotIn("type", optional)
                adapted_profile = profile_map[profile_id]
                self.assertIn("type", adapted_profile["required"])
                self.assertNotIn("type", adapted_profile["optional"])

                unordered_values = {
                    key: values_by_key[key]
                    for key in required
                    if key not in {"type", "artifact_id"}
                }
                unordered_values["type"] = document_type(profile_id)
                unordered_values.update(profile.get("frontmatter_values", {}))
                destination = next(iter(profile.get("frontmatter_routes", {})), None)
                if destination is not None:
                    unordered_values.update(profile["frontmatter_routes"][destination])
                artifact_pattern = profile.get("artifact_id_pattern")
                if "artifact_id" in required and isinstance(artifact_pattern, str):
                    unordered_values["artifact_id"] = render(artifact_pattern)
                allowed_parents = profile.get("traceability", {}).get(
                    "allowed_parent_profiles", ()
                )
                if "parent_ids" in required and allowed_parents:
                    unordered_values["parent_ids"] = ["PARENT-0001"]
                statuses = (
                    registry.lifecycles.get(str(profile.get("lifecycle_id")), ())
                    if profile.get("lifecycle_id") is not None
                    else ()
                )
                if "status" in required and statuses:
                    unordered_values["status"] = statuses[0]
                frontmatter_order = adapted["common"]["frontmatter_order"]
                metadata_values = {
                    key: unordered_values[key]
                    for key in frontmatter_order
                    if key in unordered_values
                }
                metadata_values.update(
                    {
                        key: value
                        for key, value in unordered_values.items()
                        if key not in metadata_values
                    }
                )
                path = pathlib.Path(destination or render(str(profile["path_pattern"])))
                folder_contract = registry.common["folder_identity_contract"]
                if profile_id in folder_contract["pre_p17_profiles"]:
                    # A02B: a frozen `pre_p17_profiles` profile accepts only its listed
                    # documents, so a listed one stands in for a new path.
                    path = pathlib.Path(
                        next(
                            item
                            for item in folder_contract["pre_p17_exceptions"]
                            if classify_path(item, registry) == profile_id
                            and "/0001-" in item
                        )
                    )
                record = Record(
                    path,
                    metadata_values,
                    profile_id,
                    frontmatter_present=True,
                )
                findings = validate_record(
                    record,
                    adapted,
                    {"PARENT-0001": pathlib.Path("docs/parent.md")},
                )
                self.assertEqual([], findings)

    def test_registry_rejects_duplicate_path_authority(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        duplicate = dict(raw["profiles"][0])
        duplicate.update(
            {
                "id": "requirements-duplicate",
                "template_id": None,
            }
        )
        raw["profiles"].append(duplicate)
        raw["transitions"]["requirements-duplicate"] = "living"

        self.assertIn(
            "profile-path-overlap",
            {finding.code for finding in validate_registry(raw)},
        )

    def test_registry_rejects_nonidentical_path_language_overlap(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        generated = next(
            profile for profile in raw["profiles"] if profile["id"] == "generated"
        )
        specialized = {
            **generated,
            "id": "generated-report",
            "path_pattern": (
                "docs/90.references/03.data/{number:4}-{slug}/m{member_number:4}-report.md"
            ),
            "template_id": None,
        }
        raw["profiles"].append(specialized)
        raw["transitions"]["generated-report"] = generated["lifecycle_id"]

        self.assertIn(
            "profile-path-overlap",
            {finding.code for finding in validate_registry(raw)},
        )
        self.assertTrue(
            _path_patterns_overlap(
                "docs/90.references/03.data/{number:4}-{slug}/m{member_number:4}-{slug}.md",
                "docs/90.references/03.data/{number:4}-{slug}/m{member_number:4}-report.md",
            )
        )
        self.assertFalse(
            _path_patterns_overlap(
                "docs/90.references/03.data/{number:4}-{slug}/m{member_number:4}-report.md",
                "docs/90.references/03.data/{number:4}-{slug}/summary.md",
            )
        )

    def test_loader_rejects_malformed_oversized_deep_and_symlink_sources(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            malformed = root / "malformed.json"
            malformed.write_text("{", encoding="utf-8")
            with self.assertRaises(RegistryError):
                load_registry(malformed)

            deep = root / "deep.json"
            nested: object = "leaf"
            for _ in range(80):
                nested = [nested]
            deep.write_text(json.dumps(nested), encoding="utf-8")
            with self.assertRaises(RegistryError):
                load_registry(deep)

            oversized = root / "oversized.json"
            oversized.write_bytes(b" " * (2 * 1024 * 1024))
            with self.assertRaises(RegistryError):
                load_registry(oversized)

            valid = root / "valid.json"
            valid.write_text(json.dumps(raw), encoding="utf-8")
            linked = root / "linked.json"
            linked.symlink_to(valid)
            with self.assertRaises(RegistryError):
                load_registry(linked)

    def test_default_report_uses_the_bounded_corpus_transition_adapter(self) -> None:
        checker = ROOT / "scripts/validation/check-document-metadata.py"
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            target = root / "docs/01.requirements/0001-example.md"
            target.parent.mkdir(parents=True)
            target.write_text(
                "---\nstatus: active\nartifact_id: REQ-0001\n"
                "artifact_type: requirements-package\nparent_ids: []\n"
                "created: 2026-08-20\nupdated: 2026-08-20\n---\n\n"
                "# Example\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(checker),
                    "--root",
                    str(root),
                    "--mode",
                    "report",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
                env=_child_env(),
            )

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertNotIn("unknown-profile", result.stdout)

    def test_default_registry_contract_includes_repository_body_findings(self) -> None:
        checker = ROOT / "scripts/validation/check-document-metadata.py"
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            readme = root / "docs/99.templates/README.md"
            readme.parent.mkdir(parents=True)
            readme.write_text("# Incomplete Index\n", encoding="utf-8")
            shutil.copy2(DEFAULT_REGISTRY, root / "docs/99.templates/registry.json")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    "commit",
                    "-qm",
                    "registry baseline",
                ],
                cwd=root,
                check=True,
                capture_output=True,
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(checker),
                    "--root",
                    str(root),
                    "--mode",
                    "check-contracts",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
                env=_child_env(),
            )

        findings = [
            line
            for line in result.stdout.splitlines()
            if not line.startswith("metadata repository contracts:")
        ]
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertTrue(
            any(
                "readme-heading-missing: docs/99.templates/README.md:" in line
                for line in findings
            ),
            result.stdout,
        )
        self.assertEqual(len(findings), len(set(findings)))
        self.assertNotIn("release-template-cardinality", result.stdout)
        self.assertNotIn("release-route-incomplete", result.stdout)
        self.assertNotIn("registry-array-duplicated", result.stdout)

    def test_cli_rejects_registry_symlink_before_path_resolution(self) -> None:
        checker = ROOT / "scripts/validation/check-document-metadata.py"
        with tempfile.TemporaryDirectory() as directory:
            linked = pathlib.Path(directory) / "registry.json"
            linked.symlink_to(DEFAULT_REGISTRY)
            result = subprocess.run(
                [
                    sys.executable,
                    str(checker),
                    "--mode",
                    "check-contracts",
                    "--registry",
                    str(linked),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
                env=_child_env(),
            )

        self.assertEqual(2, result.returncode, result.stdout + result.stderr)
        self.assertIn("regular non-symlink", result.stderr)

    def test_transition_adapter_preserves_profile_lifecycle_graphs(self) -> None:
        adapted = build_registry_profiles(load_registry())
        profile_map = adapted["profiles"]
        self.assertIsInstance(profile_map, dict)
        spec = profile_map["spec"]
        self.assertIn("cancelled", spec["transitions"]["approved"])
        self.assertEqual([], spec["transitions"]["cancelled"])

    def test_adapter_rejects_every_unregistered_target_route(self) -> None:
        """A route the Registry does not own is unsupported, with no fallback.

        Stage 01 files must use the registered four-digit package route.
        """

        adapted = build_registry_profiles(load_registry())

        for unregistered in ("docs/01.requirements/not-numbered.md",):
            with self.subTest(path=unregistered):
                self.assertEqual(
                    "unsupported",
                    infer_artifact_type(pathlib.Path(unregistered), adapted),
                )

    def test_transition_adapter_projects_registry_body_roles(self) -> None:
        registry = load_registry()
        adapted = build_registry_profiles(registry)
        profile = registry.profiles["requirements-package"]
        sections = list(profile["required_sections"])
        subsections = profile.get("required_subsections") or {}
        body = "# Example\n\n" + "\n\n".join(
            f"## {section}\n\nContract content."
            + "".join(
                f"\n\n### {child}\n\nContract content."
                for child in subsections.get(section, ())
            )
            for section in sections
        ).replace(
            "## Requirements\n\nContract content.",
            "## Requirements\n\nContract content.\n\n"
            "| Requirement ID | Statement | Rationale | Acceptance | Priority |\n"
            "| --- | --- | --- | --- | --- |",
            1,
        )
        body = wrap_document(body, kind="requirement")
        record = Record(
            pathlib.Path("docs/01.requirements/0001-example.md"),
            {
                "title": "Example",
                "version": "0.1.0",
                "status": "draft",
                "owner": "@buenhyden",
                "document_scope": {"subject": "Example", "layer": "workspace"},
            },
            "requirements-package",
        )

        self.assertEqual(
            [], validate_body_contract(record, body, adapted, changed_boundary=True)
        )
        missing = body.replace("#### Traceability\n\nContract content.\n\n", "", 1)
        self.assertNotEqual(body, missing)
        self.assertIn(
            "body-heading-missing",
            {
                finding.code
                for finding in validate_body_contract(
                    record, missing, adapted, changed_boundary=True
                )
            },
        )

    def test_null_template_profile_enforces_registry_native_body_sections(self) -> None:
        registry = load_registry()
        adapted = build_registry_profiles(registry)
        path = pathlib.Path(".agents/governance/workflows.md")
        valid = Record(
            path,
            {
                "title": "Lifecycle",
                "version": "0.1.0",
                "status": "active",
                "owner": "@buenhyden",
                "document_scope": {"subject": "Example", "layer": "workspace"},
                "profile_id": "governance-sdlc",
            },
            "governance-sdlc",
            frontmatter_present=True,
        )
        body = (
            "# Lifecycle\n\n## Purpose\n\nPurpose.\n\n## Inputs\n\nInputs.\n\n"
            "## Sequence\n\nSequence.\n\n## Stop Conditions\n\nStop.\n\n"
            "## Outputs\n\nOutputs.\n\n## Related Documents\n\nLinks.\n"
        )
        body = wrap_document(body, kind="contract")
        self.assertEqual(
            [],
            validate_body_contract(
                valid,
                body,
                adapted,
                changed_boundary=True,
            ),
        )
        missing = body.replace("#### Inputs\n\nInputs.\n\n", "", 1)
        self.assertNotEqual(body, missing)
        findings = validate_body_contract(
            valid,
            missing,
            adapted,
            changed_boundary=True,
        )
        self.assertIn("body-heading-missing", {item.code for item in findings})
        invalid = Record(
            path,
            {},
            "governance-sdlc",
            frontmatter_present=True,
        )
        self.assertTrue(
            {"missing-required-key"}
            <= {
                finding.code
                for finding in validate_record(
                    invalid, adapted, build_manifest([invalid])
                )
            }
        )

    def test_canonical_target_profile_id_must_equal_inferred_profile(self) -> None:
        adapted = build_registry_profiles(load_registry())
        record = Record(
            pathlib.Path("docs/01.requirements/0001-example.md"),
            {
                "title": "Example",
                "type": "sdlc/spec",
                "layer": "requirements",
                "status": "draft",
                "owner": "@buenhyden",
                "artifact_id": "REQ-0001",
                "parent_ids": [],
                "created": "2026-08-20",
                "updated": "2026-08-20",
            },
            "requirements-package",
        )

        self.assertIn(
            "type-mismatch",
            {finding.code for finding in validate_record(record, adapted, {})},
        )

    def test_frontmatter_schema_enforces_date_formats(self) -> None:
        findings = validate_frontmatter(
            {"created": "not-a-date", "updated": "2026-99-99"}
        )

        self.assertEqual(
            ["frontmatter-schema-invalid", "frontmatter-schema-invalid"],
            sorted(finding.code for finding in findings),
        )

    def test_frontmatter_schema_rejects_unquoted_yaml_dates(self) -> None:
        unquoted = _parse_frontmatter_text(
            '---\ncreated: 2026-02-28\nupdated: "2026-02-28"\n---\n'
        )

        self.assertEqual(
            ["created"],
            [finding.path for finding in validate_frontmatter(unquoted)],
        )


class FolderAgentGuidePlacementTests(unittest.TestCase):
    """Folder AGENTS.md files and the Registry profile list the same paths."""

    def test_every_folder_agent_guide_is_registered_and_present(self) -> None:
        registry = json.loads(
            (ROOT / "docs/99.templates/registry.json").read_text(encoding="utf-8")
        )
        (profile,) = (
            item for item in registry["profiles"] if item["id"] == "folder-agent-guide"
        )
        registered = {profile["path_pattern"], *profile["additional_paths"]}
        tracked = subprocess.run(
            ["git", "ls-files", "-z", "--", "*AGENTS.md"],
            cwd=ROOT,
            check=True,
            capture_output=True,
        ).stdout.decode("utf-8")
        # The root AGENTS.md is the bootstrap entry shim, not a folder guide.
        guides = {path for path in tracked.split("\0") if path} - {"AGENTS.md"}
        self.assertEqual(registered, guides)
        self.assertEqual("en", profile["language"])

    def test_stage_loaders_require_a_regular_folder_guide(self) -> None:
        from scripts.lib.document_governance.requirements import (
            RequirementPackageError,
            load_requirement_packages,
        )

        for stage, loader, error in (
            ("01.requirements", load_requirement_packages, RequirementPackageError),
        ):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as temp:
                copy = pathlib.Path(temp) / stage
                shutil.copytree(ROOT / "docs" / stage, copy)
                (copy / "AGENTS.md").unlink()
                (copy / "AGENTS.md").symlink_to(ROOT / "docs" / stage / "AGENTS.md")
                with self.assertRaisesRegex(error, "regular non-symlink"):
                    loader(copy, registry=load_registry())


class ProfileLanguageTests(unittest.TestCase):
    """Every prose profile declares its language."""

    README_KO = frozenset(
        {
            "readme",
            "documentation-readme",
            "repository-readme",
            "package-readme",
            "reference-category-readme",
            "incident-year-readme",
            "research",
            "audit",
            "data",
            "governance-provider-index",
            "governance-knowledge-index",
            "governance-prompt-index",
        }
    )
    OPERATIONS_KO = frozenset({"guide", "policy", "runbook", "incident", "postmortem"})
    WORKSPACE_POLICY_KO = frozenset(
        {
            "ws-process-policy",
            "ws-quality-standard",
            "ws-environment-spec",
            "ws-maintenance-guide",
        }
    )
    UNJUDGED = frozenset(
        {
            "runtime-governance-readme",
            "template-source",
            "generated",
            "unsupported",
            "runtime-projection-claude",
            "runtime-projection-codex",
            "openapi-contract",
            "graphql-contract",
            "proto-contract",
        }
    )

    def test_schema_rejects_an_undeclared_language(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        raw["profiles"][0]["language"] = "fr"
        self.assertIn(
            "schema-invalid", {finding.code for finding in validate_registry(raw)}
        )

    def test_profiles_declare_the_language_their_role_requires(self) -> None:
        registry = load_registry()
        for profile_id, profile in registry.profiles.items():
            declared = profile.get("language")
            if profile_id in (
                self.README_KO | self.OPERATIONS_KO | self.WORKSPACE_POLICY_KO
            ):
                expected = "ko"
            elif profile_id in self.UNJUDGED:
                expected = None
            else:
                expected = "en"
            with self.subTest(profile=profile_id):
                self.assertEqual(expected, declared)

    def test_support_readmes_classify_to_one_profile(self) -> None:
        registry = load_registry()
        for path in (
            "tests/lib/README.md",
            "tests/validation/README.md",
        ):
            with self.subTest(path=path):
                self.assertEqual("repository-readme", classify_path(path, registry))


if __name__ == "__main__":
    unittest.main()


class FreeFormProfileTests(unittest.TestCase):
    """A profile with no shared heading vocabulary declares itself free-form.

    `governance-knowledge` documents share no H2 set, so an unregistered H2 is
    allowed there. `governance-policy` moved to the common form, whose shared
    H2 set every governance policy now follows, so it is no longer free-form.
    """

    def _adapted(self):
        return build_registry_profiles(load_registry())

    def _codes(self, profile_id: str, path: str, headings: tuple[str, ...]):
        record = Record(
            path=pathlib.Path(path),
            metadata={"profile_id": profile_id, "status": "active"},
            artifact_type=profile_id,
        )
        body = "# Title\n\n" + "".join(f"## {h}\n\ncontent\n\n" for h in headings)
        return {
            finding.code
            for finding in validate_body_contract(record, body, self._adapted(), True)
        }

    def test_free_form_profile_permits_an_unregistered_heading(self) -> None:
        codes = self._codes(
            "governance-knowledge",
            ".agents/knowledge/repository-map.md",
            ("Overview", "Scope", "Rules", "Evidence", "Anything At All"),
        )
        self.assertNotIn("body-heading-forbidden", codes)

    def test_governance_policy_now_rejects_an_unregistered_heading(self) -> None:
        # The common form gives every governance policy one shared H2 set.
        codes = self._codes(
            "governance-policy",
            ".agents/governance/standards.md",
            ("Anything At All", "Ownership"),
        )
        self.assertIn("body-heading-forbidden", codes)
        self.assertIn("body-heading-missing", codes)

    def test_a_contracted_profile_still_rejects_an_unregistered_heading(self) -> None:
        codes = self._codes(
            "governance-role",
            ".agents/roles/qa-engineer.md",
            (
                "Purpose",
                "Use When",
                "Inputs",
                "Outputs",
                "Permissions",
                "Success Criteria",
                "Failure and Escalation",
                "Related Documents",
                "Anything At All",
            ),
        )
        self.assertIn("body-heading-forbidden", codes)


class ExecutionLifecycleTests(unittest.TestCase):
    """Execution records expose reviewable semantic progress without shortcuts."""

    def _transitions(self, profile_id: str) -> dict[str, list[str]]:
        registry = load_registry()
        return {
            key: list(value)
            for key, value in dict(registry.transitions[profile_id]).items()
        }

    def _spec_record(self, status: str = "draft", **metadata: object) -> Record:
        values: dict[str, object] = {
            "title": "Fixture Specification",
            "version": "0.1.0",
            "type": "sdlc/spec",
            "status": status,
            "owner": "@buenhyden",
            "updated": "2026-09-04",
            "layer": "specs",
            "artifact_id": "SPEC-0172",
            "parent_ids": ["REQ-0015"],
            "created": "2026-09-04",
            **metadata,
        }
        return Record(
            path=pathlib.Path("docs/03.specs/0172-fixture/spec.md"),
            metadata=values,
            artifact_type="spec",
            frontmatter_present=True,
        )

    def test_new_document_must_use_registered_initial_status(self) -> None:
        profiles = build_registry_profiles(load_registry())
        self.assertNotIn(
            "invalid-initial-status",
            {
                finding.code
                for finding in validate_record(
                    self._spec_record(), profiles, {}, enforce_initial_status=True
                )
            },
        )
        self.assertIn(
            "invalid-initial-status",
            {
                finding.code
                for finding in validate_record(
                    self._spec_record("active"),
                    profiles,
                    {},
                    enforce_initial_status=True,
                )
            },
        )

    def test_authored_record_executes_frontmatter_value_schema(self) -> None:
        profiles = build_registry_profiles(load_registry())
        codes = {
            finding.code
            for finding in validate_record(
                self._spec_record(version=123, owner=123), profiles, {}
            )
        }
        self.assertIn("frontmatter-schema-invalid", codes)

    def test_task_lifecycle_requires_ready_and_in_progress(self) -> None:
        transitions = self._transitions("task")
        self.assertEqual(["ready", "cancelled"], transitions["draft"])
        self.assertIn("in-progress", transitions["ready"])
        self.assertIn("completed", transitions["in-progress"])

    def test_plan_lifecycle_records_authority_only(self) -> None:
        # Generation 6: execution state belongs to Tasks, never to the Plan.
        transitions = self._transitions("plan")
        self.assertEqual(
            ["in-review", "approved", "cancelled"],
            transitions["draft"],
        )
        self.assertIn("approved", transitions["in-review"])
        self.assertEqual(["in-review", "cancelled"], transitions["approved"])
        for status in ("in-progress", "blocked", "completed"):
            self.assertNotIn(status, transitions)

    def test_execution_lifecycle_still_refuses_to_reopen(self) -> None:
        self.assertEqual([], self._transitions("task")["completed"])

    def test_spec_package_lifecycle_stays_strict(self) -> None:
        # A Spec Package is reviewed and approved before activation.
        self.assertNotIn("completed", self._transitions("spec")["draft"])
        self.assertEqual(
            ["in-review", "approved", "cancelled"],
            self._transitions("spec")["draft"],
        )


class ActualTaskLifecycleTransitionTests(unittest.TestCase):
    def test_exact_validated_current_event_path_satisfies_initial_guard(self) -> None:
        profiles = build_registry_profiles(load_registry())
        path = pathlib.Path("docs/03.specs/9998-fixture/01.tasks/tsk-0001-implement.md")
        record = Record(
            path=path,
            metadata={
                "title": "Fixture",
                "version": "1.0.0",
                "type": "sdlc/task",
                "status": "in-progress",
                "owner": "@owner",
                "updated": "2026-10-04",
                "layer": "specs",
                "artifact_id": "SPEC-9998-TSK-0001",
                "parent_ids": ["SPEC-9998-PLAN-0001"],
                "created": "2026-10-04",
            },
            artifact_type="task",
            frontmatter_present=True,
        )

        def codes(actual=frozenset()):
            return {
                finding.code
                for finding in validate_record(
                    record,
                    profiles,
                    {},
                    enforce_initial_status=True,
                    actual_lifecycle_transitions=actual,
                )
            }

        self.assertIn("invalid-initial-status", codes())
        transition = (path.as_posix(), "draft", "in-progress")
        self.assertNotIn("invalid-initial-status", codes(frozenset({transition})))
        self.assertIn(
            "invalid-initial-status",
            codes(frozenset({("docs/03.specs/9998-other/spec.md", *transition[1:])})),
        )

    def test_exact_generation_normalization_satisfies_lifecycle_guards(self) -> None:
        profiles = build_registry_profiles(load_registry())
        path = pathlib.Path("docs/03.specs/9998-fixture/spec.md")
        record = Record(
            path=path,
            metadata={
                "title": "Fixture",
                "version": "1.0.0",
                "type": "sdlc/spec",
                "status": "in-progress",
                "owner": "@owner",
                "updated": "2026-10-05",
                "layer": "specs",
                "artifact_id": "SPEC-9998",
                "parent_ids": [],
                "created": "2026-10-04",
            },
            artifact_type="spec",
            previous_status="active",
            frontmatter_present=True,
        )
        exact = frozenset({(path.as_posix(), "active", "in-progress")})
        without = {finding.code for finding in validate_record(record, profiles, {})}
        with_exact = {
            finding.code
            for finding in validate_record(
                record,
                profiles,
                {},
                actual_lifecycle_normalizations=exact,
            )
        }
        wrong_path = {
            finding.code
            for finding in validate_record(
                record,
                profiles,
                {},
                actual_lifecycle_normalizations=frozenset(
                    {("docs/03.specs/9998-other/spec.md", "active", "in-progress")}
                ),
            )
        }
        self.assertIn("invalid-transition", without)
        self.assertNotIn("invalid-transition", with_exact)
        self.assertIn("invalid-transition", wrong_path)

    def test_initial_generation_normalization_requires_its_source_status(self) -> None:
        profiles = build_registry_profiles(load_registry())
        path = pathlib.Path("docs/03.specs/9998-fixture/spec.md")
        record = Record(
            path=path,
            metadata={
                "title": "Fixture",
                "version": "1.0.0",
                "type": "sdlc/spec",
                "status": "in-progress",
                "owner": "@owner",
                "updated": "2026-10-05",
                "layer": "specs",
                "artifact_id": "SPEC-9998",
                "parent_ids": [],
                "created": "2026-10-04",
            },
            artifact_type="spec",
            frontmatter_present=True,
        )
        exact = frozenset({(path.as_posix(), "active", "in-progress")})

        def codes(source: str) -> set[str]:
            return {
                finding.code
                for finding in validate_record(
                    record,
                    profiles,
                    {},
                    enforce_initial_status=True,
                    actual_lifecycle_normalizations=exact,
                    actual_lifecycle_normalization_sources={path.as_posix(): source},
                )
            }

        self.assertNotIn("invalid-initial-status", codes("active"))
        self.assertIn("invalid-initial-status", codes("draft"))

    def test_initial_guard_accepts_exact_normalization_event_composition(self) -> None:
        profiles = build_registry_profiles(load_registry())
        path = pathlib.Path("docs/03.specs/9998-fixture/spec.md")
        record = Record(
            path=path,
            metadata={
                "title": "Fixture",
                "version": "1.0.0",
                "type": "sdlc/spec",
                "status": "completed",
                "owner": "@owner",
                "updated": "2026-10-05",
                "layer": "specs",
                "artifact_id": "SPEC-9998",
                "parent_ids": [],
                "created": "2026-10-04",
            },
            artifact_type="spec",
            previous_status="active",
            frontmatter_present=True,
        )
        normalization = frozenset({(path.as_posix(), "active", "in-progress")})

        def codes(source: str, transition_source: str) -> set[str]:
            return {
                finding.code
                for finding in validate_record(
                    record,
                    profiles,
                    {},
                    enforce_initial_status=True,
                    actual_lifecycle_normalizations=normalization,
                    actual_lifecycle_normalization_sources={path.as_posix(): source},
                    actual_lifecycle_transitions=frozenset(
                        {(path.as_posix(), transition_source, "completed")}
                    ),
                )
            }

        self.assertNotIn("invalid-transition", codes("active", "active"))
        self.assertIn("invalid-transition", codes("active", "blocked"))

    def test_current_task_parent_cardinality_is_registered(self) -> None:
        profiles = build_registry_profiles(load_registry())
        record = Record(
            path=pathlib.Path(
                "docs/03.specs/9998-fixture/01.tasks/tsk-0001-implement.md"
            ),
            metadata={
                "title": "Fixture",
                "version": "1.0.0",
                "type": "sdlc/task",
                "status": "draft",
                "owner": "@owner",
                "updated": "2026-10-05",
                "layer": "specs",
                "artifact_id": "SPEC-9998-TSK-0001",
                "parent_ids": ["SPEC-9998", "SPEC-9998-PLAN-0001"],
                "created": "2026-10-05",
            },
            artifact_type="task",
            frontmatter_present=True,
        )
        self.assertIn(
            "parent-cardinality",
            {finding.code for finding in validate_record(record, profiles, {})},
        )


class RegistryIndexContractTests(unittest.TestCase):
    """The index binding is a Registry fact, not a path hardcoded in Python."""

    def test_unknown_member_profile_is_named_exactly(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        raw["indexes"]["docs/03.specs/README.md"] = "typo-profile"
        self.assertEqual(
            ["index-profile-unknown"],
            [finding.code for finding in validate_registry(raw)],
        )

    def test_every_index_binds_a_registered_profile(self) -> None:
        registry = load_registry()
        self.assertTrue(registry.indexes)
        for index_path, member_profile in registry.indexes.items():
            with self.subTest(index=index_path):
                self.assertIn(member_profile, registry.profiles)


class RepositoryVocabularyProfileTests(unittest.TestCase):
    """The glossary follows the Repository Vocabulary form."""

    VOCABULARY_SECTIONS = (
        "Purpose",
        "Scope",
        "Normative Language",
        "Repository Vocabulary",
        "Local Extensions",
        "Maintenance",
        "References",
    )

    def test_glossary_has_its_own_vocabulary_profile(self) -> None:
        registry = load_registry()
        self.assertEqual(
            "governance-vocabulary",
            classify_path(".agents/knowledge/glossary.md", registry),
        )
        profile = registry.profiles["governance-vocabulary"]
        self.assertEqual(self.VOCABULARY_SECTIONS, tuple(profile["required_sections"]))
        self.assertTrue(profile["ordered_sections"])
        self.assertTrue(profile["nonempty_sections"])

    def test_local_glossary_is_separate_from_the_pinned_common_contract(self) -> None:
        registry = load_registry()
        self.assertEqual(
            "ws-glossary",
            classify_path("docs/00.workspace/01.project/0001-glossary.md", registry),
        )
        self.assertEqual(
            ".agents/knowledge/glossary.md",
            registry.common["vocabulary_contract"]["glossary_path"],
        )

    def test_other_knowledge_members_keep_the_knowledge_profile(self) -> None:
        registry = load_registry()
        for name in ("repository-map.md", "verification-surface-map.md"):
            with self.subTest(member=name):
                self.assertEqual(
                    "governance-knowledge",
                    classify_path(f".agents/knowledge/{name}", registry),
                )


class SubsectionRegistryTests(unittest.TestCase):
    """Declared H3 sections must hang off declared H2s."""

    def candidate(self, required: object, optional: object = None) -> dict:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        profile = next(item for item in raw["profiles"] if item["id"] == "incident")
        profile["required_subsections"] = required
        if optional is not None:
            profile["optional_subsections"] = optional
        return raw

    def codes(self, raw: dict) -> set[str]:
        return {finding.code for finding in validate_registry(raw)}

    def test_subsections_of_declared_sections_are_valid(self) -> None:
        raw = self.candidate({"Impact": ["Scope"]}, {"Impact": ["Notes"]})
        self.assertEqual(set(), self.codes(raw))

    def test_invalid_subsection_declarations_are_rejected(self) -> None:
        self.assertIn(
            "profile-subsection-unknown",
            self.codes(self.candidate({"Not A Section": ["Scope"]})),
        )
        self.assertIn(
            "profile-contract-overlap",
            self.codes(self.candidate({"Impact": ["Scope"]}, {"Impact": ["Scope"]})),
        )
        self.assertTrue(self.codes(self.candidate({"Impact": "Scope"})))


def _reachable_statuses(lifecycle: dict) -> set[str]:
    seen = {lifecycle["initial_status"]}
    stack = [lifecycle["initial_status"]]
    while stack:
        for status in lifecycle["transitions"].get(stack.pop(), ()):
            if status not in seen:
                seen.add(status)
                stack.append(status)
    return seen


class DispositionReachabilityTests(unittest.TestCase):
    """documentation-protocol.md Retention by status: Incident and Postmortem
    never retire, and an entry listing an unreachable status is a defect."""

    def setUp(self) -> None:
        self.raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        self.entries = self.raw["common"]["archive_retention"][
            "disposition_entry_statuses"
        ]

    def codes(self) -> set[str]:
        return {finding.code for finding in validate_registry(self.raw)}

    def test_current_entries_list_only_reachable_statuses(self) -> None:
        lifecycles = {p["id"]: p.get("lifecycle_id") for p in self.raw["profiles"]}
        for profile_id, statuses in self.entries.items():
            with self.subTest(profile=profile_id):
                lifecycle = lifecycles[profile_id]
                reachable = (
                    _reachable_statuses(self.raw["lifecycles"][lifecycle])
                    if lifecycle
                    else set()
                )
                self.assertLessEqual(set(statuses), reachable)
        self.assertEqual([], self.entries["incident"])
        self.assertEqual([], self.entries["postmortem"])
        self.assertEqual((), validate_registry(self.raw))

    def test_unreachable_status_is_rejected(self) -> None:
        for profile_id, status in (
            ("guide", "completed"),
            ("requirements-package", "cancelled"),
            ("readme", "retired"),
            ("runtime-projection-claude", "retired"),
        ):
            with self.subTest(profile=profile_id, status=status):
                self.setUp()
                self.entries[profile_id].append(status)
                self.assertIn("archive-disposition-unreachable", self.codes())

    def test_incident_and_postmortem_admit_no_status_even_a_reachable_one(
        self,
    ) -> None:
        for profile_id, status in (("incident", "closed"), ("postmortem", "published")):
            with self.subTest(profile=profile_id):
                self.setUp()
                self.entries[profile_id] = [status]
                self.assertIn("archive-disposition-never-retire", self.codes())

    def test_a_profile_on_the_incident_lifecycle_never_retires_under_any_id(
        self,
    ) -> None:
        profile = next(
            p for p in self.raw["profiles"] if p.get("lifecycle_id") == "incident"
        )
        profile_id = profile["id"]
        renamed = f"{profile_id}-record"
        profile["id"] = renamed
        self.raw["transitions"][renamed] = self.raw["transitions"].pop(profile_id)
        self.entries[renamed] = ["closed"]
        del self.entries[profile_id]
        self.assertIn("archive-disposition-never-retire", self.codes())

    def test_an_empty_entry_is_still_required_for_every_governed_profile(
        self,
    ) -> None:
        del self.entries["incident"]
        self.assertIn("archive-disposition-contract-invalid", self.codes())


class VocabularyContractTests(unittest.TestCase):
    """H-W01-4: the glossary's common rows match the adopted contract pinned
    in the Registry; meaning stays an independent review."""

    def setUp(self) -> None:
        from scripts.lib.document_governance.common_document import compact_payload

        self.common = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))["common"]
        self.path = ROOT / self.common["vocabulary_contract"]["glossary_path"]
        self.wrapped_text = self.path.read_text(encoding="utf-8")
        self.text = compact_payload(self.wrapped_text)

    def codes(self, text: str | None = None, common: dict | None = None) -> list[str]:
        from scripts.lib.document_governance.common_document import wrap_document

        return [
            finding.code
            for finding in registry_module.vocabulary_contract_findings(
                common or self.common,
                wrap_document(self.text if text is None else text, kind="glossary"),
            )
        ]

    def test_the_glossary_matches_the_pinned_contract(self) -> None:
        contract = self.common["vocabulary_contract"]
        self.assertEqual(43, len(contract["terms"]))
        self.assertEqual("3.0.1", contract["version"])
        self.assertEqual("3.0.1", contract["source_label"])
        self.assertEqual([], self.codes())
        for text in (self.wrapped_text, self.text):
            with self.subTest(enveloped=text == self.wrapped_text):
                self.assertEqual(
                    [], registry_module.vocabulary_contract_findings(self.common, text)
                )

    def test_a_package_label_is_not_a_contract_version(self) -> None:
        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        for value in ("v14.5", "14.5", "v1.1.0", "01.1.0"):
            with self.subTest(value=value):
                raw["common"]["vocabulary_contract"]["version"] = value
                self.assertIn(
                    "schema-invalid",
                    {finding.code for finding in validate_registry(raw)},
                )

    def test_a_missing_row_is_rejected(self) -> None:
        text = re.sub(r"^\| TERM-HOLD \|.*\n", "", self.text, flags=re.MULTILINE)
        self.assertIn("vocabulary-term-missing", self.codes(text))

    def test_a_renamed_term_is_rejected(self) -> None:
        text = self.text.replace("| TERM-KEEP | Keep |", "| TERM-KEEP | Retain |")
        self.assertIn("vocabulary-term-name", self.codes(text))

    def test_a_wrong_contract_version_is_rejected(self) -> None:
        text = re.sub(
            r"(^\| TERM-TASK \|.*\| )3\.0\.1( \|)$",
            r"\g<1>1.0.0\2",
            self.text,
            flags=re.MULTILINE,
        )
        self.assertNotEqual(self.text, text)
        self.assertIn("vocabulary-contract-version", self.codes(text))

    def test_an_extra_common_row_is_rejected(self) -> None:
        text = self.text.replace(
            "| TERM-KEEP |",
            "| TERM-LOCAL | Local | 지역 | x | y | z | 3.0.1 |\n| TERM-KEEP |",
            1,
        )
        self.assertIn("vocabulary-term-unregistered", self.codes(text))

    def test_a_row_without_the_korean_column_is_rejected(self) -> None:
        text = re.sub(
            r"^(\| TERM-TASK \| Task \| )[^|]+\| ",
            r"\1",
            self.text,
            flags=re.MULTILINE,
        )
        self.assertNotEqual(self.text, text)
        self.assertIn("vocabulary-row-width", self.codes(text))

    def test_an_empty_korean_cell_is_rejected(self) -> None:
        text = re.sub(
            r"^(\| TERM-TASK \| Task \| )[^|]+\|",
            r"\1 |",
            self.text,
            flags=re.MULTILINE,
        )
        self.assertNotEqual(self.text, text)
        self.assertIn("vocabulary-korean-missing", self.codes(text))

    def test_out_of_order_rows_are_rejected(self) -> None:
        lines = self.text.splitlines(keepends=True)
        first = next(i for i, line in enumerate(lines) if line.startswith("| TERM-"))
        lines[first], lines[first + 1] = lines[first + 1], lines[first]
        self.assertIn("vocabulary-term-order", self.codes("".join(lines)))

    def test_a_common_id_under_local_extensions_is_rejected(self) -> None:
        text = self.text.replace(
            "## Local Extensions\n",
            "## Local Extensions\n\nTERM-ACCEPTANCE is narrowed here.\n",
            1,
        )
        self.assertIn("vocabulary-local-shadow", self.codes(text))

    def test_a_duplicate_contract_term_id_is_rejected(self) -> None:
        common = json.loads(json.dumps(self.common))
        common["vocabulary_contract"]["terms"].append(
            {"term_id": "TERM-KEEP", "term": "Retain"}
        )
        self.assertEqual(["vocabulary-contract-duplicate"], self.codes(common=common))

    def test_a_heading_in_a_code_fence_is_not_the_table(self) -> None:
        start = self.text.index("## Repository Vocabulary")
        end = self.text.index("## Local Extensions")
        fenced = (
            self.text[:start]
            + "```\n"
            + self.text[start:end]
            + "```\n\n"
            + self.text[end:]
        )
        self.assertIn("vocabulary-table-missing", self.codes(fenced))


class ApprovedRegistryIsNotAnExemptionTests(unittest.TestCase):
    """H-W01-4: approved Registry content stays open to reform (TERM-REGISTRY),
    and no entry can mark itself exempt (TERM-KEEP is a verdict in a Task)."""

    def setUp(self) -> None:
        self.raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))

    def codes(self, raw: dict | None = None) -> set[tuple[str, str]]:
        return {
            (finding.code, finding.path)
            for finding in validate_registry(self.raw if raw is None else raw)
        }

    def test_the_approved_registry_passes_with_no_exemption_marker(self) -> None:
        self.assertEqual(set(), self.codes())

    def test_a_keep_or_approved_marker_exempts_no_entry(self) -> None:
        for marker in ("keep", "exempt", "approved", "status"):
            for place in ("profile", "common", "role", "root"):
                with self.subTest(marker=marker, place=place):
                    self.setUp()
                    target = {
                        "profile": self.raw["profiles"][0],
                        "common": self.raw["common"],
                        "role": self.raw["template_roles"]["sdlc/task"],
                        "root": self.raw,
                    }[place]
                    target[marker] = True
                    self.assertTrue(
                        any(
                            finding.code == "schema-invalid"
                            and f"'{marker}'" in finding.message
                            for finding in validate_registry(self.raw)
                        ),
                        marker,
                    )


class ReleaseRoleGuardTests(unittest.TestCase):
    """H-12: a `release` name token marks a Release role, which is not a
    document role (documentation-protocol.md Release Evidence Boundary)."""

    def setUp(self) -> None:
        self.raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))

    def codes(self) -> set[str]:
        return {finding.code for finding in validate_registry(self.raw)}

    def test_the_current_registry_has_no_release_role(self) -> None:
        self.assertNotIn("retired-profile", self.codes())

    def test_a_renamed_release_profile_is_rejected(self) -> None:
        for key, value in (
            ("id", "release-record"),
            ("type", "operation/release"),
            ("template_id", "operation/release-record"),
            ("path_pattern", "docs/05.operations/releases/{number:4}-{slug}.md"),
            ("additional_path_patterns", ["docs/05.operations/releases/index.md"]),
        ):
            with self.subTest(key=key):
                self.setUp()
                profile = dict(self.raw["profiles"][0])
                profile["id"] = "ship-record"
                profile[key] = value
                self.raw["profiles"].append(profile)
                self.assertIn("retired-profile", self.codes())

    def test_a_neutral_profile_copy_is_not_a_release_role(self) -> None:
        profile = dict(self.raw["profiles"][0])
        profile["id"] = "ship-record"
        self.raw["profiles"].append(profile)
        self.assertNotIn("retired-profile", self.codes())

    def test_a_release_template_role_is_rejected(self) -> None:
        roles = self.raw["template_roles"]
        roles["operation/release-record"] = dict(roles["sdlc/requirement"])
        self.assertIn("retired-profile", self.codes())

    def test_a_release_runbook_name_inside_a_slug_is_not_a_role(self) -> None:
        profile = dict(self.raw["profiles"][0])
        profile["id"] = "prereleased-notes"
        self.raw["profiles"].append(profile)
        self.assertNotIn("retired-profile", self.codes())

    # H-12 structural guard: the role is rejected under any id, type or
    # template, because its sections and purpose still describe a release.

    def _renamed(self, **changes: object) -> dict:
        profile = dict(self.raw["profiles"][0])
        profile.update(id="ship-record", type="operation/ship", **changes)
        self.raw["profiles"].append(profile)
        return profile

    def test_a_renamed_role_with_the_release_section_shape_is_rejected(self) -> None:
        self._renamed(
            required_sections=[
                "Scope",
                "Artifacts",
                "Rollout",
                "Approvals",
                "Outcome",
            ],
            required_subsections={"Scope": ["Boundaries"]},
            optional_subsections={"Outcome": ["Observed Impact"]},
        )
        self.assertIn("retired-profile", self.codes())

    def test_a_release_section_name_hides_under_a_neutral_profile_id(self) -> None:
        self._renamed(
            required_subsections={"Overview": ["Release Artifacts"]},
        )
        self.assertIn("retired-profile", self.codes())

    def test_a_release_frontmatter_value_is_rejected(self) -> None:
        self._renamed(frontmatter_values={"layer": "release"})
        self.assertIn("retired-profile", self.codes())

    def test_a_template_role_describing_a_release_is_rejected(self) -> None:
        roles = self.raw["template_roles"]
        role = dict(roles["sdlc/requirement"])
        role["purpose"] = "Records the verified outcome of a release."
        roles["operation/ship-record"] = role
        self.assertIn("retired-profile", self.codes())

    def test_the_runbook_rollback_and_outcome_sections_are_not_a_release(self) -> None:
        self.assertNotIn("retired-profile", self.codes())


class StateAxisLifecycleTests(unittest.TestCase):
    """D-02: a Stage 01 to 03 lifecycle records one axis, authority or
    execution (sdlc.md): approval by `approved`, execution by the Task statuses.
    No lifecycle keeps an alias of a state another one already names."""

    AUTHORITY = frozenset({"draft", "in-review", "approved", "cancelled"})
    EXECUTION = frozenset(
        {"draft", "ready", "in-progress", "blocked", "completed", "cancelled"}
    )

    def setUp(self) -> None:
        self.raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))

    def test_a_stage_03_lifecycle_never_mixes_authority_with_currency(self) -> None:
        registry = load_registry()
        for profile_id, profile in registry.profiles.items():
            lifecycle_id = profile.get("lifecycle_id")
            if not lifecycle_id or not str(profile.get("path_pattern", "")).startswith(
                "docs/03.specs/"
            ):
                continue
            with self.subTest(profile=profile_id):
                statuses = set(registry.lifecycles[lifecycle_id])
                self.assertTrue(
                    statuses <= self.AUTHORITY or statuses <= self.EXECUTION,
                    sorted(statuses),
                )

    def test_architecture_description_records_authority_only(self) -> None:
        lifecycle = self.raw["lifecycles"]["architecture-description"]
        self.assertEqual(["draft", "in-review", "approved"], lifecycle["statuses"])
        self.assertEqual("draft", lifecycle["initial_status"])
        self.assertEqual([], lifecycle["terminal_statuses"])
        self.assertEqual(
            {
                "draft": ["in-review", "approved"],
                "in-review": ["approved", "draft"],
                "approved": ["in-review"],
            },
            lifecycle["transitions"],
        )

    def test_the_architecture_description_status_migration_is_registered(
        self,
    ) -> None:
        """The change-check reads this one registered normalization instead of
        an override file, so the one-time `active` to `approved` move passes."""

        normalizations = self.raw["common"]["task_lifecycle_events"]["migration"][
            "normalizations"
        ]
        self.assertIn(
            {
                "lifecycle_id": "architecture-description",
                "from_status": "active",
                "to_status": "approved",
            },
            normalizations,
        )

    def test_no_lifecycle_mixes_approval_with_a_currency_state(self) -> None:
        currency = {"active", "deprecated", "superseded", "retired"}
        for lifecycle_id, lifecycle in self.raw["lifecycles"].items():
            statuses = set(lifecycle["statuses"])
            if "approved" in statuses:
                with self.subTest(lifecycle=lifecycle_id):
                    self.assertFalse(statuses & currency, sorted(statuses))

    def test_no_current_architecture_description_is_active(self) -> None:
        registry = load_registry()
        pattern = registry.profiles["ws-architecture-description"]["path_pattern"]
        root = pathlib.Path(pattern.split("{")[0])
        for path in sorted((ROOT / root).glob("[0-9]*.md")):
            with self.subTest(path=path.name):
                self.assertIn('\nstatus: "approved"\n', path.read_text("utf-8"))

    def test_no_lifecycle_keeps_the_review_alias_of_in_review(self) -> None:
        for lifecycle_id, lifecycle in self.raw["lifecycles"].items():
            with self.subTest(lifecycle=lifecycle_id):
                self.assertNotIn("review", lifecycle["statuses"])
        self.assertNotIn("review", self.raw["common"]["allowed_statuses"])
