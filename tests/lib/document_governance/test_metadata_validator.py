from __future__ import annotations

import contextlib
import io
import pathlib
import subprocess
import tempfile
import unittest
from typing import ClassVar
from unittest import mock

from scripts.lib.document_governance.metadata_validator import (
    _write_or_check_output,
    validate_repository_contracts,
)
from scripts.lib.document_governance.taxonomy import (
    is_valid_incident_path,
    is_valid_internal_requirement_id,
    validate_stable_identity,
)

ROOT = pathlib.Path(__file__).resolve().parents[3]
PROFILES = ROOT / "docs/99.templates/registry.json"


class ChangedMetadataClosureTests(unittest.TestCase):
    def test_native_changed_flow_validates_selected_records_once_with_complete_index(
        self,
    ):
        from scripts.lib.document_governance.metadata import reference
        from scripts.lib.document_governance.metadata.profile import (
            BaseSelection,
            Finding,
            Record,
        )
        from scripts.lib.document_governance.registry import load_registry

        registry = load_registry(PROFILES)
        records = [
            Record(
                pathlib.Path("docs/changed.md"),
                {"artifact_id": "REQ-0001"},
                "requirement",
            ),
            Record(
                pathlib.Path("docs/unrelated.md"),
                {"artifact_id": "REQ-0002"},
                "requirement",
            ),
        ]
        calls = []

        def validate(record, profiles, manifest, **kwargs):
            self.assertIn("REQ-0002", manifest)
            calls.append(record.path.as_posix())
            return (
                [
                    Finding(
                        "docs/unrelated.md", "unrelated-invalid", "preexisting fixture"
                    )
                ]
                if record.path.name == "unrelated.md"
                else []
            )

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            source = root / "registry.json"
            source.write_bytes(PROFILES.read_bytes())
            (root / "docs").mkdir()
            (root / "docs/changed.md").write_text("# Changed\n")
            patches = {
                "load_registry": registry,
                "resolve_base_selection": BaseSelection("explicit", "HEAD", "a" * 40),
                "_changed_paths": {"docs/changed.md"},
                "collect_records_at_ref": [],
                "collect_records": records,
                "_tracked_repository_markdown": [pathlib.Path("docs/unrelated.md")],
                "_reference_delegation_findings": [],
                "_index_membership_findings": [],
                "_allocation_findings": [],
                "_role_design_findings": [],
                "_ownership_findings": [],
                "_introduced_body_findings": [],
                "_generation_task_body_baseline": (None, None),
                "_text_at_ref": None,
                "version_change_findings": [],
                "product_version_findings": [],
                "collect_selected_records_at_ref": {},
            }
            for controls in (
                set(),
                {"scripts/lib/document_governance/metadata/profile.py"},
            ):
                with self.subTest(controls=controls), contextlib.ExitStack() as stack:
                    patches["_changed_paths"] = {"docs/changed.md"} | controls
                    calls.clear()
                    for name, value in patches.items():
                        stack.enter_context(
                            mock.patch.object(reference, name, return_value=value)
                        )
                    stack.enter_context(
                        mock.patch.object(
                            reference, "validate_record", side_effect=validate
                        )
                    )
                    stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                    stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
                    result = reference.main(
                        [
                            "--root",
                            str(root),
                            "--registry",
                            str(source),
                            "--mode",
                            "check-changed",
                            "--base-ref",
                            "HEAD",
                        ]
                    )
                    self.assertEqual(1 if controls else 0, result)
                    self.assertEqual(
                        ["docs/changed.md", "docs/unrelated.md"]
                        if controls
                        else ["docs/changed.md"],
                        calls,
                    )

    def test_actual_control_edit_survives_explicit_content_selection(self):
        from scripts.lib.document_governance.metadata import reference
        from scripts.lib.document_governance.metadata.profile import BaseSelection

        control = "scripts/lib/document_governance/metadata/profile.py"
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            path = root / control
            path.parent.mkdir(parents=True)
            path.write_text("# original fixture\n")
            git = [
                "git",
                "-C",
                str(root),
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=f@example.invalid",
            ]
            subprocess.run([*git, "init", "-q"], check=True)
            subprocess.run([*git, "add", "."], check=True)
            subprocess.run(
                [*git, "-c", "core.hooksPath=", "commit", "-qm", "baseline"], check=True
            )
            base = subprocess.check_output(
                [*git, "rev-parse", "HEAD"], text=True
            ).strip()
            path.write_text("# changed fixture\n")
            selection = reference._changed_paths(
                root,
                ["docs/00.workspace/03.process/sdlc.md"],
                BaseSelection("explicit", base, base),
            )
            self.assertIn(control, selection)
            self.assertIn("docs/00.workspace/03.process/sdlc.md", selection)

    def test_changed_identity_checks_transitive_current_consumers_only(self):
        from scripts.lib.document_governance.metadata import reference
        from scripts.lib.document_governance.metadata.profile import Record

        records = {
            path: Record(pathlib.Path(path), values, "requirement")
            for path, values in {
                "parent.md": {"artifact_id": "REQ-0001"},
                "child.md": {"artifact_id": "REQ-0002", "parent_ids": ["REQ-0001"]},
                "next.md": {"artifact_id": "REQ-0003", "supersedes": ["REQ-0002"]},
                "unrelated.md": {"artifact_id": "REQ-0004"},
            }.items()
        }
        self.assertEqual(
            {"parent.md", "child.md", "next.md"},
            reference._metadata_validation_paths({"parent.md"}, records, {}),
        )

    def test_deleted_or_changed_id_keeps_previous_identity_consumers(self):
        from scripts.lib.document_governance.metadata import reference
        from scripts.lib.document_governance.metadata.profile import Record

        old = Record(pathlib.Path("old.md"), {"artifact_id": "REQ-0001"}, "requirement")
        child = Record(
            pathlib.Path("child.md"), {"parent_ids": ["REQ-0001"]}, "requirement"
        )
        self.assertEqual(
            {"old.md", "child.md"},
            reference._metadata_validation_paths(
                {"old.md"}, {"child.md": child}, {"old.md": old}
            ),
        )
        self.assertEqual(set(), reference._metadata_validation_paths(set(), {}, {}))


class LabDocumentSelectionTests(unittest.TestCase):
    def test_registered_lab_documents_are_collected_before_and_after_staging(self):
        from scripts.lib.document_governance.metadata.lifecycle import collect_records
        from scripts.lib.document_governance.metadata.profile import (
            build_registry_profiles,
        )
        from scripts.lib.document_governance.registry import load_registry

        profiles = build_registry_profiles(load_registry(PROFILES))
        routes = ("labs/locust/README.md", "labs/postgresql-ha/README.md")
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            for route in routes:
                path = root / route
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(
                    '---\ntitle: "LAB fixture"\ntype: "common/readme"\n'
                    'status: "active"\nowner: "@fixture"\n---\n# LAB fixture\n',
                    encoding="utf-8",
                )
            for staged in (False, True):
                with self.subTest(staged=staged):
                    if staged:
                        subprocess.run(
                            ["git", "-C", str(root), "add", "--", *routes], check=True
                        )
                    records = collect_records(root, profiles, selected_paths=routes)
                    self.assertEqual(set(routes), {r.path.as_posix() for r in records})
                    self.assertEqual(
                        {"package-readme"}, {r.artifact_type for r in records}
                    )

    def test_lab_selection_does_not_accept_parent_traversal(self):
        from scripts.lib.document_governance.metadata.profile import (
            _normalized_target_path,
        )

        for path in (
            "../labs/README.md",
            "labs/../README.md",
            "/labs/README.md",
            "labs\\README.md",
        ):
            with self.subTest(path=path):
                self.assertIsNone(_normalized_target_path(path))


class RegisteredReadmeSelectionTests(unittest.TestCase):
    def test_registered_root_and_docs_readmes_are_collected(self):
        from scripts.lib.document_governance.metadata.lifecycle import collect_records
        from scripts.lib.document_governance.metadata.profile import (
            build_registry_profiles,
        )
        from scripts.lib.document_governance.registry import load_registry

        profiles = build_registry_profiles(load_registry(PROFILES))
        routes = ("README.md", "docs/README.md")
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            for route in routes:
                path = root / route
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(
                    '---\ntitle: "README fixture"\ntype: "common/readme"\n'
                    'status: "active"\nowner: "@fixture"\n---\n# README fixture\n',
                    encoding="utf-8",
                )
            records = collect_records(root, profiles, selected_paths=routes)
            self.assertEqual(set(routes), {r.path.as_posix() for r in records})
            self.assertEqual(
                {"repository-readme", "documentation-readme"},
                {r.artifact_type for r in records},
            )

    def test_registry_frontmatter_profiles_are_selected(self):
        from scripts.lib.document_governance.metadata.profile import (
            _normalized_target_path,
        )

        for path in (
            "scripts/README.md",
            "tests/README.md",
            "projects/README.md",
            "infra/AGENTS.md",
            ".github/repository-surface.md",
            "_workspace/README.md",
            "_workspace/repo-support/README.md",
        ):
            with self.subTest(path=path):
                self.assertEqual(pathlib.Path(path), _normalized_target_path(path))
        for path in ("_workspace/diagnostics/notes.md", "scripts/notes.md"):
            with self.subTest(path=path):
                self.assertIsNone(_normalized_target_path(path))

    def test_base_ref_collects_registered_paths_outside_fixed_roots(self):
        from scripts.lib.document_governance.metadata.lifecycle import (
            collect_records_at_ref,
        )
        from scripts.lib.document_governance.metadata.profile import (
            build_registry_profiles,
        )
        from scripts.lib.document_governance.registry import load_registry

        profiles = build_registry_profiles(load_registry(PROFILES))
        routes = ("labs/README.md", "tests/fixtures/README.md", "scripts/README.md")
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t"]
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            for route in (*routes, "scripts/notes.md"):
                path = root / route
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("# fixture\n", encoding="utf-8")
            subprocess.run([*git, "add", "."], check=True)
            subprocess.run([*git, "commit", "-q", "-m", "fixture"], check=True)
            records = collect_records_at_ref(root, profiles, "HEAD")
        self.assertEqual(set(routes), {r.path.as_posix() for r in records})

    def test_tracked_registry_paths_are_collected_without_selection(self):
        from scripts.lib.document_governance.metadata.lifecycle import collect_records
        from scripts.lib.document_governance.metadata.profile import (
            build_registry_profiles,
        )
        from scripts.lib.document_governance.registry import load_registry

        profiles = build_registry_profiles(load_registry(PROFILES))
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t"]
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            for route in ("scripts/README.md", "scripts/notes.md"):
                path = root / route
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("# fixture\n", encoding="utf-8")
            subprocess.run([*git, "add", "."], check=True)
            subprocess.run([*git, "commit", "-q", "-m", "fixture"], check=True)
            records = collect_records(root, profiles)
        self.assertEqual({"scripts/README.md"}, {r.path.as_posix() for r in records})

    def test_generated_provenance_keeps_the_registry_profile(self):
        from scripts.lib.document_governance.metadata.lifecycle import (
            _record_from_text,
        )
        from scripts.lib.document_governance.metadata.profile import (
            build_registry_profiles,
        )
        from scripts.lib.document_governance.registry import load_registry

        profiles = build_registry_profiles(load_registry(PROFILES))
        text = (
            '---\ntitle: "Route"\ntype: "common/readme"\nstatus: "active"\n'
            'generated_by: "scripts/operations/provider_surface_renderer.py"\n'
            "---\n# Route\n"
        )
        registered = _record_from_text(
            pathlib.Path(".claude/README.md"), text, profiles=profiles
        )
        unregistered = _record_from_text(
            pathlib.Path("notes/out.md"), text, profiles=profiles
        )
        self.assertEqual("runtime-governance-readme", registered.artifact_type)
        self.assertEqual("generated", unregistered.artifact_type)


class FourDigitDocumentIdentityTests(unittest.TestCase):
    def test_full_repository_contracts_reaches_active_record_validation(self) -> None:
        from scripts.lib.document_governance import metadata_validator as metadata

        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "docs/99.templates/registry.json"
            source.parent.mkdir(parents=True)
            source.write_bytes(PROFILES.read_bytes())
            document = root / "docs/03.specs/0104-example/spec.md"
            document.parent.mkdir(parents=True)
            document.write_text(
                "---\nstatus: active\ntype: sdlc/plan\nartifact_id: SPEC-0104\n---\n# Invalid\n",
                encoding="utf-8",
            )
            for args in (
                ("init", "-q"),
                ("add", "."),
                (
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    "commit",
                    "-qm",
                    "baseline",
                ),
            ):
                subprocess.run(
                    ["git", *args], cwd=root, check=True, capture_output=True
                )
            findings = validate_repository_contracts(
                root, metadata.build_registry_profiles(self.registry)
            )
            self.assertIn("type-mismatch", {item.code for item in findings})

    def test_current_profile_envelope_never_loads_legacy_authority(self) -> None:
        from scripts.lib.document_governance import metadata_validator

        profiles = metadata_validator.build_registry_profiles(self.registry)
        self.assertEqual(set(self.registry.profiles), set(profiles["profiles"]))
        self.assertNotIn("_legacy_profiles", profiles)
        self.assertEqual(
            "unsupported",
            metadata_validator.infer_artifact_type(
                pathlib.Path("docs/90.references/ref-9999-legacy.md"), profiles
            ),
        )

    @classmethod
    def setUpClass(cls) -> None:
        from scripts.lib.document_governance.registry import load_registry

        cls.registry = load_registry(PROFILES)
        cls.profiles = cls.registry.profiles

    def test_profiles_parse_and_publish_exact_incident_selector(self) -> None:
        incident = self.profiles["incident"]
        postmortem = self.profiles["postmortem"]
        self.assertEqual("inc-{year:4}-{number:4}", incident["artifact_id_pattern"])
        self.assertEqual(
            "docs/05.operations/04.incidents/{year:4}/inc-{number:4}-{slug}/incident.md",
            incident["path_pattern"],
        )
        self.assertEqual(
            "docs/05.operations/04.incidents/{year:4}/inc-{number:4}-{slug}/postmortem.md",
            postmortem["path_pattern"],
        )

    def test_profile_loader_accepts_only_bounded_digit_classes(self) -> None:
        from scripts.lib.document_governance.metadata_validator import (
            ProfileError,
            load_profiles,
        )

        loaded = load_profiles(PROFILES)
        self.assertEqual(self.profiles["incident"], loaded["incident"])
        unsafe = PROFILES.read_text(encoding="utf-8").replace(
            "{year:4}/inc-{number:4}", "{year:3}/inc-{number:4}", 1
        )
        with tempfile.TemporaryDirectory() as directory:
            temporary = pathlib.Path(directory) / "registry.json"
            temporary.write_text(unsafe, encoding="utf-8")
            with self.assertRaises(ProfileError):
                load_profiles(temporary)

    def test_internal_requirement_ids_are_four_digits(self) -> None:
        self.assertFalse(is_valid_internal_requirement_id("PRD-001-R001"))
        self.assertTrue(is_valid_internal_requirement_id("REQ-0001-FR-0001"))
        self.assertTrue(is_valid_internal_requirement_id("REQ-0001-NFR-0001"))
        self.assertTrue(is_valid_internal_requirement_id("REQ-0001-IF-0001"))
        self.assertFalse(is_valid_internal_requirement_id("FR-0001"))

    def test_incident_route_requires_year_and_four_digit_id(self) -> None:
        self.assertTrue(
            is_valid_incident_path(
                pathlib.PurePosixPath(
                    "docs/05.operations/04.incidents/2026/"
                    "inc-0001-control-plane-outage/incident.md"
                )
            )
        )
        self.assertTrue(
            is_valid_incident_path(
                pathlib.PurePosixPath(
                    "docs/05.operations/04.incidents/2026/"
                    "inc-0001-control-plane-outage/postmortem.md"
                )
            )
        )
        self.assertFalse(
            is_valid_incident_path(
                pathlib.PurePosixPath(
                    "docs/05.operations/04.incidents/inc-0001-control-plane-outage/"
                    "incident.md"
                )
            )
        )

    def test_stable_identity_allows_only_the_exact_incident_year_route(self) -> None:
        profiles = {
            "operation/incident": {
                "id_pattern": r"inc-[0-9]{4}-[0-9]{4}",
                "path_identity": "direct",
            }
        }
        metadata = {"type": "operation/incident", "artifact_id": "inc-2026-0001"}
        accepted = validate_stable_identity(
            pathlib.PurePosixPath(
                "docs/05.operations/04.incidents/2026/"
                "inc-0001-control-plane-outage/incident.md"
            ),
            metadata,
            profiles,
        )
        rejected = validate_stable_identity(
            pathlib.PurePosixPath(
                "docs/05.operations/04.incidents/inc-0001-control-plane-outage/incident.md"
            ),
            metadata,
            profiles,
        )
        self.assertEqual([], accepted)
        self.assertIn("incident-path-invalid", {finding.code for finding in rejected})
        self.assertFalse(
            is_valid_incident_path(
                pathlib.PurePosixPath(
                    "docs/05.operations/04.incidents/2026/"
                    "inc-001-control-plane-outage/incident.md"
                )
            )
        )

    def test_stable_identity_rejects_incident_role_file_swaps(self) -> None:
        profiles = {
            "operation/incident": {
                "id_pattern": r"inc-[0-9]{4}-[0-9]{4}",
                "path_identity": "direct",
            },
            "operation/postmortem": {
                "id_pattern": r"inc-[0-9]{4}-[0-9]{4}-PM",
                "path_identity": "inherited",
                "parent_id_pattern": r"inc-(?P<identity>[0-9]{4})-[a-z0-9-]+",
                "artifact_id_identity_pattern": r"inc-[0-9]{4}-(?P<identity>[0-9]{4})-PM",
                "identity_capture": "identity",
            },
        }
        packet = "docs/05.operations/04.incidents/2026/inc-0001-outage"
        swaps = (
            (
                pathlib.PurePosixPath(f"{packet}/postmortem.md"),
                {"type": "operation/incident", "artifact_id": "inc-2026-0001"},
            ),
            (
                pathlib.PurePosixPath(f"{packet}/incident.md"),
                {
                    "type": "operation/postmortem",
                    "artifact_id": "inc-2026-0001-PM",
                },
            ),
        )
        for path, metadata in swaps:
            with self.subTest(path=path, document_type=metadata["type"]):
                self.assertIn(
                    "incident-path-invalid",
                    {
                        finding.code
                        for finding in validate_stable_identity(
                            path, metadata, profiles
                        )
                    },
                )

    def test_metadata_validator_write_and_check_modes_are_explicit(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = pathlib.Path(directory) / "inventory.md"
            self.assertTrue(_write_or_check_output(output, "current\n", False))
            self.assertEqual("current\n", output.read_text(encoding="utf-8"))
            self.assertTrue(_write_or_check_output(output, "current\n", True))
            self.assertFalse(_write_or_check_output(output, "stale\n", True))
            self.assertEqual("current\n", output.read_text(encoding="utf-8"))


class _A02bRegistryCase(unittest.TestCase):
    """A02B checks run through the metadata validator's validate_record."""

    @classmethod
    def setUpClass(cls) -> None:
        from tests.lib.document_governance.metadata._support import (
            current_profiles,
            metadata,
        )

        cls.metadata = metadata
        cls.profiles = current_profiles()
        cls.registry = cls.profiles["_registry"]

    def codes(self, path: str, values: dict[str, object]) -> list[str]:
        record = self.metadata.Record(
            pathlib.Path(path),
            values,
            self.metadata.infer_artifact_type(pathlib.Path(path), self.profiles),
            frontmatter_present=True,
        )
        return [
            item.code
            for item in self.metadata.validate_record(record, self.profiles, {})
        ]


class FolderIdentityPrefixTests(_A02bRegistryCase):
    """A02B check a: a folder issues one artifact_id prefix."""

    NEW_DOCUMENTS: ClassVar[dict[str, str]] = {
        "ws-project-doc": "docs/00.workspace/01.project/ws-prj-0001-identity.md",
        "ws-glossary": "docs/00.workspace/01.project/ws-prj-glossary-0002.md",
        "ws-architecture-description": (
            "docs/00.workspace/02.architecture/01.descriptions/ws-ad-0001-control.md"
        ),
        "ws-architecture-decision": (
            "docs/00.workspace/02.architecture/02.decisions/ws-adr-0001-choice.md"
        ),
        "ws-process-policy": "docs/00.workspace/03.process/ws-prc-0001-flow.md",
        "ws-quality-standard": "docs/00.workspace/04.quality/ws-qua-0001-gates.md",
        "ws-environment-spec": "docs/00.workspace/05.environment/ws-env-0001-host.md",
        "ws-maintenance-guide": "docs/00.workspace/06.maintenance/ws-mnt-0001-ttl.md",
        "product-architecture-description": (
            "docs/02.architecture/01.descriptions/prod-ad-0001-gateway.md"
        ),
        "product-architecture-decision": (
            "docs/02.architecture/02.decisions/prod-adr-0001-engine.md"
        ),
    }

    def test_a_new_document_with_a_foreign_prefix_is_rejected(self) -> None:
        from scripts.lib.document_governance.registry import folder_identity_findings

        for path, artifact_id in (
            ("docs/00.workspace/04.quality/ws-qua-0001-gates.md", "WS-PRC-0001"),
            ("docs/00.workspace/04.quality/new-gates.md", None),
            (
                "docs/00.workspace/02.architecture/02.decisions/ws-adr-0001-x.md",
                "WS-AD-0001",
            ),
            # A legacy-shaped identity is no pass for an unlisted new file.
            ("docs/02.architecture/01.descriptions/0099-new.md", "AD-0099"),
            ("docs/02.architecture/02.decisions/prod-adr-0001-x.md", "PROD-AD-0001"),
        ):
            values = {} if artifact_id is None else {"artifact_id": artifact_id}
            with self.subTest(path=path):
                self.assertEqual(
                    ["artifact-id-folder-prefix"],
                    [
                        code
                        for code, _ in folder_identity_findings(
                            path, values, self.registry
                        )
                    ],
                )
                self.assertIn("artifact-id-folder-prefix", self.codes(path, values))

    def test_the_folder_prefix_passes(self) -> None:
        import re

        from scripts.lib.document_governance.registry import (
            classify_path,
            folder_identity_findings,
        )

        folders = self.registry.common["folder_identity_contract"]["folders"]
        for profile_id, path in self.NEW_DOCUMENTS.items():
            folder = max((item for item in folders if path.startswith(item)), key=len)
            artifact_id = folders[folder] + re.findall(r"[0-9]{4}", path)[-1]
            with self.subTest(profile=profile_id):
                self.assertEqual(profile_id, classify_path(path, self.registry))
                self.assertEqual(
                    [],
                    folder_identity_findings(
                        path, {"artifact_id": artifact_id}, self.registry
                    ),
                )
                self.assertNotIn(
                    "artifact-id-folder-prefix",
                    self.codes(path, {"artifact_id": artifact_id}),
                )

    def test_each_folder_prefix_owns_an_allocated_identity_space(self) -> None:
        from scripts.lib.document_governance.identity_history import (
            HISTORICAL_ID_PATTERN,
            IDENTITY_PREFIX_SPACES,
            _record,
        )

        folders = self.registry.common["folder_identity_contract"]["folders"]
        spaces = {
            space.prefix: name for name, space in self.registry.identity_spaces.items()
        }
        tracked = {prefix: space for prefix, space, _ in IDENTITY_PREFIX_SPACES}
        # The Stage 02 folders sit inside the Git-history scan roots; the
        # other workspace folders' prefixes are recognized but not scanned.
        for prefix in folders.values():
            identifier = f"{prefix}0007"
            self.assertEqual(
                [identifier],
                [m.group(0) for m in HISTORICAL_ID_PATTERN.finditer(identifier)],
            )
            if prefix not in tracked:
                continue
            collected: dict[str, set[int]] = {}
            _record(identifier, collected)
            with self.subTest(prefix=prefix):
                self.assertEqual(spaces[prefix], tracked[prefix])
                self.assertEqual({spaces[prefix]: {7}}, collected)
        self.assertLessEqual(
            {"WS-AD-", "WS-ADR-", "PROD-AD-", "PROD-ADR-"}, set(tracked)
        )

    def test_pre_p17_documents_are_an_enumerated_exception(self) -> None:
        from scripts.lib.document_governance.registry import folder_identity_findings

        exceptions = self.registry.common["folder_identity_contract"][
            "pre_p17_exceptions"
        ]
        self.assertIn("docs/00.workspace/04.quality/quality-standards.md", exceptions)
        self.assertIn(
            "docs/02.architecture/01.descriptions/0001-gateway-architecture.md",
            exceptions,
        )
        self.assertEqual(sorted(exceptions), list(exceptions))
        for path in exceptions:
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file(), "names real files only")
                self.assertEqual([], folder_identity_findings(path, {}, self.registry))
        # Navigation files carry no identity and are not exceptions.
        self.assertEqual(
            [],
            folder_identity_findings(
                "docs/02.architecture/01.descriptions/README.md", {}, self.registry
            ),
        )


class ArchiveRecordTests(_A02bRegistryCase):
    """A02B check c: a Stage 98 record carries the archive fields."""

    PATH = "docs/98.archive/00.workspace/03.process/retired-flow.md"
    VALID: ClassVar[dict[str, object]] = {
        "title": "Retired flow",
        "version": "1.0.0",
        "type": "governance/policy",
        "status": "retired",
        "owner": "@buenhyden",
        "updated": "2026-12-13",
        "archived_at": "2026-12-13",
        "archive_reason": "Security audit basis for the replaced approval flow.",
        "superseded_by": "none",
    }

    def findings(self, path: str, values: dict[str, object] | None) -> list[str]:
        from scripts.lib.document_governance.registry import archive_record_findings

        return [
            code for code, _ in archive_record_findings(path, values, self.registry)
        ]

    def test_a_complete_deprecated_record_passes(self) -> None:
        self.assertEqual([], self.findings(self.PATH, self.VALID))
        self.assertEqual([], self.findings("docs/98.archive/README.md", {}))
        codes = self.codes(self.PATH, dict(self.VALID))
        self.assertNotIn("archive-metadata-missing", codes)
        self.assertNotIn("archive-lifecycle-invalid", codes)

    def test_each_missing_archive_field_is_rejected(self) -> None:
        for key in ("archived_at", "archive_reason", "superseded_by"):
            values = {k: v for k, v in self.VALID.items() if k != key}
            with self.subTest(key=key):
                self.assertEqual(
                    ["archive-metadata-missing"], self.findings(self.PATH, values)
                )
                self.assertIn("archive-metadata-missing", self.codes(self.PATH, values))

    def test_a_current_lifecycle_is_rejected(self) -> None:
        for status in ("active", "draft", "invented"):
            values = {**self.VALID, "status": status}
            with self.subTest(status=status):
                self.assertEqual(
                    ["archive-lifecycle-invalid"], self.findings(self.PATH, values)
                )
                self.assertIn(
                    "archive-lifecycle-invalid", self.codes(self.PATH, values)
                )

    def test_stage_02_03_material_is_never_archived(self) -> None:
        self.assertEqual(
            ["archive-forbidden-material"],
            self.findings(
                "docs/98.archive/superseded/03.specs/0245-x/spec.md", self.VALID
            ),
        )
        self.assertEqual(
            ["archive-forbidden-material"],
            self.findings(
                self.PATH, {**self.VALID, "type": "sdlc/architecture-decision"}
            ),
        )


if __name__ == "__main__":
    unittest.main()
