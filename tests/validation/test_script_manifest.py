import ast
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import tokenize
import unittest
from copy import deepcopy
from pathlib import Path, PurePosixPath
from unittest import mock

import yaml

import scripts.lib.document_governance as document_governance
from tests.validation._script_manifest_support import (
    DISPOSITIONS,
    FORBIDDEN_EVIDENCE_PREFIXES,
    KINDS,
    LIFECYCLES,
    MUTATION_OVERRIDES,
    MUTATIONS,
    OPERATIONS_MANIFEST_PATHS,
    REQUIRED_FIELDS,
    ROOT,
    is_runtime_authority,
    reference_proves_use,
    tracked_paths,
)

MANIFEST = ROOT / "scripts/manifest.yaml"
MANIFEST_CHECKER = ROOT / "scripts/validation/check-script-manifest.py"
WORKSPACE_MAINTENANCE = "docs/00.workspace/06.maintenance/0001-harness-maintenance.md"
WORKSPACE_ENVIRONMENT = "docs/00.workspace/05.environment/0001-onboarding.md"
_DOCUMENT_PATH_DECLARATIONS = {
    "scripts/lib/document_governance/registry.py": "_NON_DOCS_FILES",
    "scripts/lib/document_governance/metadata/profile.py": "TARGET_MARKDOWN_FILES",
}


def _admitted_readme_literals(
    tree: ast.Module, text: str, script_path: str, registered_readmes: frozenset[str]
) -> tuple[ast.Constant, ...]:
    constant = _DOCUMENT_PATH_DECLARATIONS.get(script_path)
    admitted: tuple[ast.Constant, ...] = ()
    for statement in tree.body:
        if not isinstance(statement, ast.Assign) or len(statement.targets) != 1:
            continue
        target, value = statement.targets[0], statement.value
        if not isinstance(target, ast.Name) or target.id != constant:
            continue
        if not (
            isinstance(value, ast.Call)
            and isinstance(value.func, ast.Name)
            and value.func.id == "frozenset"
            and len(value.args) == 1
            and not value.keywords
            and isinstance(value.args[0], ast.Set)
            and all(
                isinstance(item, ast.Constant) and isinstance(item.value, str)
                for item in value.args[0].elts
            )
        ):
            continue
        for item in value.args[0].elts:
            segment = ast.get_source_segment(text, item) or ""
            tokens = tuple(
                token
                for token in tokenize.generate_tokens(io.StringIO(segment).readline)
                if token.type not in {tokenize.NEWLINE, tokenize.NL, tokenize.ENDMARKER}
            )
            if (
                item.value in registered_readmes
                and item.value.startswith("tests/fixtures/")
                and PurePosixPath(item.value).name == "README.md"
                and item.value in segment
                and len(tokens) == 1
                and tokens[0].type == tokenize.STRING
            ):
                admitted = (*admitted, item)
    return admitted


def _has_fixture_data_reference(
    text: str, script_path: str, registered_readmes: frozenset[str]
) -> bool:
    if 'ROOT / "tests"' in text:
        return True
    if not script_path.endswith(".py"):
        return "tests/fixtures/" in text
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return True
    admitted = _admitted_readme_literals(tree, text, script_path, registered_readmes)
    identities = frozenset(id(node) for node in admitted)
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and "tests/fixtures/" in node.value
            and id(node) not in identities
        ):
            return True
        if (
            isinstance(node, ast.BinOp)
            and isinstance(node.op, ast.Div)
            and isinstance(node.left, ast.Name)
            and node.left.id == "ROOT"
            and isinstance(node.right, ast.Constant)
            and node.right.value == "tests"
        ):
            return True
    return text.count("tests/fixtures/") > len(admitted)


def load_manifest_checker():
    """Load the gate checker here so this module proves it tests that file."""
    spec = importlib.util.spec_from_file_location(
        "check_script_manifest", MANIFEST_CHECKER
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {MANIFEST_CHECKER}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class ScriptManifestTests(unittest.TestCase):
    def test_local_reference_admission_is_exact_registered_and_nonignored(self) -> None:
        checker = load_manifest_checker()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            names = {
                ".agents/governance/quality.md",
                ".agents/governance/private.md",
                ".agents/governance/ignored.md",
                ".agents/governance/linked.md",
            }
            for name in sorted(names - {".agents/governance/linked.md"}):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("not read by path admission\n", encoding="utf-8")
            (root / ".gitignore").write_text(".agents/governance/ignored.md\n")
            (root / ".agents/governance/linked.md").symlink_to(root / ".gitignore")
            registered = names - {".agents/governance/private.md"}
            with mock.patch.object(
                checker,
                "canonical_source_paths",
                return_value=tuple(PurePosixPath(name) for name in registered),
            ):
                self.assertEqual(
                    {".agents/governance/quality.md"},
                    checker._local_reference_paths(root, names),
                )

    @classmethod
    def setUpClass(cls) -> None:
        # Read the roots from the checker rather than restating "scripts": the
        # manifest governs every root in MANIFEST_ROOTS, and a second literal
        # here would let coverage and the contract drift apart.
        roots = load_manifest_checker().MANIFEST_ROOTS
        cls.tracked = tracked_paths(*(root.rstrip("/") for root in roots))
        cls.repository_paths = tracked_paths(":(top)")
        cls.manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
        cls.rows = cls.manifest["files"]
        cls.rows_by_path = {row["path"]: row for row in cls.rows}

    def test_every_tracked_script_has_one_manifest_record(self) -> None:
        declared = [row["path"] for row in self.rows]
        self.assertEqual(len(declared), len(set(declared)))
        self.assertEqual(self.tracked, set(declared))

    def test_production_scripts_do_not_reference_tests_tree(self) -> None:
        from scripts.lib.document_governance.registry import load_registry

        registered = frozenset(
            load_registry().profiles["package-readme"]["additional_paths"]
        )
        violations: list[str] = []
        for path in sorted((ROOT / "scripts").rglob("*")):
            if path.is_file() and path.suffix in {".py", ".sh"}:
                text = path.read_text(encoding="utf-8")
                if _has_fixture_data_reference(
                    text, path.relative_to(ROOT).as_posix(), registered
                ):
                    violations.append(path.relative_to(ROOT).as_posix())

        self.assertEqual([], violations)

    def test_registered_readme_declarations_are_exact_document_paths(self) -> None:
        from scripts.lib.document_governance.registry import load_registry

        registered = frozenset(
            load_registry().profiles["package-readme"]["additional_paths"]
        )
        for script, constant in (
            ("scripts/lib/document_governance/registry.py", "_NON_DOCS_FILES"),
            (
                "scripts/lib/document_governance/metadata/profile.py",
                "TARGET_MARKDOWN_FILES",
            ),
        ):
            with self.subTest(script=script):
                declaration = (
                    f'{constant} = frozenset({{\n    "tests/fixtures/README.md",\n}})\n'
                )
                self.assertFalse(
                    _has_fixture_data_reference(declaration, script, registered)
                )

    def test_runtime_and_computed_fixture_references_remain_forbidden(self) -> None:
        script = "scripts/lib/document_governance/registry.py"
        registered = frozenset({"tests/fixtures/README.md"})
        denied = (
            'open("tests/fixtures/README.md")',
            'Path("tests/fixtures/README.md").read_text()',
            '_NON_DOCS_FILES = frozenset({open("tests/fixtures/README.md")})',
            '_NON_DOCS_FILES = frozenset({"tests/fixtures/private/README.md"})',
            '_NON_DOCS_FILES = frozenset({"tests/fixtures/reviewed-map.json"})',
            '_NON_DOCS_FILES = frozenset({"tests/fixtures/README.md/private.md"})',
            '_NON_DOCS_FILES = frozenset({"tests/fixtures/" + "README.md"})',
            '_NON_DOCS_FILES = frozenset({"tests/fixtures/" "README.md"})',
            '_NON_DOCS_FILES = frozenset({"tests/fixtures/README.md", variable})',
            '_NON_DOCS_FILES = frozenset({x for x in ["tests/fixtures/README.md"]})',
            '_NON_DOCS_FILES = frozenset(values=["tests/fixtures/README.md"])',
            '_NON_DOCS_FILES = {"tests/fixtures/README.md"}',
            'OTHER = frozenset({"tests/fixtures/README.md"})',
            'def nested():\n    _NON_DOCS_FILES = frozenset({"tests/fixtures/README.md"})',
            'class Nested:\n    _NON_DOCS_FILES = frozenset({"tests/fixtures/README.md"})',
            '_NON_DOCS_FILES = frozenset({"tests/fixtures/README.md"}',
            "# tests/fixtures/README.md",
            'path = ROOT / "tests"',
        )
        for text in denied:
            with self.subTest(text=text):
                self.assertTrue(_has_fixture_data_reference(text, script, registered))
        self.assertTrue(
            _has_fixture_data_reference(
                '_NON_DOCS_FILES = frozenset({"tests/fixtures/README.md"})',
                "scripts/operations/arbitrary.py",
                registered,
            )
        )

    def test_operations_move_helper_uses_current_registry_authority(self) -> None:
        self.assertEqual(
            "docs/99.templates/registry.json",
            self.rows_by_path["scripts/lib/document_governance/operations_moves.py"][
                "authority"
            ],
        )

    def test_records_are_sorted_and_use_the_complete_schema(self) -> None:
        paths = [row["path"] for row in self.rows]
        self.assertEqual(paths, sorted(paths))
        for row in self.rows:
            expected_fields = REQUIRED_FIELDS
            if (
                row["kind"] in {"generator", "validator"}
                and row["mutation"] == "check-write"
                and row["disposition"] == "retain"
                and ("check_command" in row or "outputs" in row)
            ):
                expected_fields = REQUIRED_FIELDS | {"check_command", "outputs"}
            if row["lifecycle"] == "transition":
                expected_fields = expected_fields | {"removal_condition"}
            self.assertEqual(expected_fields, set(row))
            self.assertIn(row["kind"], KINDS)
            self.assertIn(row["lifecycle"], LIFECYCLES)
            self.assertIn(row["mutation"], MUTATIONS)
            self.assertIn(row["disposition"], DISPOSITIONS)
            self.assertIsInstance(row["authority"], str)
            self.assertTrue(row["authority"])
            self.assertNotEqual(row["authority"], "sdlc-taxonomy-convergence")
            self.assertIn(row["authority"], self.repository_paths)

    def test_consumer_successor_and_test_references_are_evidenced(self) -> None:
        checker = load_manifest_checker()
        for row in self.rows:
            with self.subTest(path=row["path"]):
                self.assertIsInstance(row["consumers"], list)
                self.assertEqual(row["consumers"], sorted(set(row["consumers"])))
                self.assertIsInstance(row["tests"], list)
                self.assertEqual(row["tests"], sorted(set(row["tests"])))
                for field in ("consumers", "tests"):
                    for reference in row[field]:
                        self.assertIn(reference, self.repository_paths)
                        self.assertTrue((ROOT / reference).is_file())
                        self.assertFalse(
                            reference.startswith(FORBIDDEN_EVIDENCE_PREFIXES)
                        )
                        self.assertTrue(
                            reference_proves_use(
                                reference, row["path"], is_test=field == "tests"
                            ),
                            f"{reference} does not invoke/import {row['path']}",
                        )
                successor = row["successor"]
                if row["disposition"] == "retain":
                    self.assertIsNone(successor)
                else:
                    self.assertIsInstance(successor, str)
                    self.assertIn(successor, self.repository_paths)
                if row["disposition"] == "retain" and (
                    row["kind"] != "library" or checker._is_companion_library(row)
                ):
                    self.assertTrue(row["consumers"])
                if row[
                    "disposition"
                ] == "retain" and checker._requires_behavioral_tests(row):
                    self.assertTrue(row["tests"])

    def test_nonretained_successor_is_distinct(self) -> None:
        for row in self.rows:
            if row["disposition"] != "retain":
                with self.subTest(path=row["path"]):
                    self.assertNotEqual(row["path"], row.get("successor"))

    def test_document_governance_package_marker_is_registered(self) -> None:
        marker = "scripts/lib/document_governance/__init__.py"
        self.assertEqual("retain", self.rows_by_path[marker]["disposition"])
        self.assertIn("document-governance", document_governance.__doc__ or "")

    def test_retained_public_entrypoint_has_current_consumer(self) -> None:
        for row in self.rows:
            if (
                row["kind"] in {"validator", "runner", "operations"}
                and row["disposition"] == "retain"
            ):
                with self.subTest(path=row["path"]):
                    self.assertTrue(row["consumers"])
                if row["mutation"] == "runtime" and row["disposition"] == "retain":
                    self.assertTrue(is_runtime_authority(row["authority"]))
                    self.assertTrue(row["tests"])
                if (
                    row["kind"] in {"generator", "validator"}
                    and row["mutation"] == "check-write"
                    and row["disposition"] == "retain"
                    and "check_command" in row
                ):
                    self.assertIn("--check", row["check_command"])
                    self.assertNotIn("--write", row["check_command"])
                    self.assertTrue(row["outputs"])

    def test_manifest_inventory_is_not_a_consumer_of_other_scripts(self) -> None:
        offenders = [
            row["path"]
            for row in self.rows
            if row["path"] != "scripts/manifest.yaml"
            and "scripts/manifest.yaml" in row["consumers"]
        ]
        self.assertEqual([], offenders)

    def test_python_import_evidence_recognizes_package_member_imports(self) -> None:
        adapter = "scripts/validation/check-document-metadata.py"
        for member in (
            "scripts/lib/document_governance/metadata_contract.py",
            "scripts/lib/document_governance/metadata_validator.py",
        ):
            with self.subTest(member=member):
                self.assertTrue(reference_proves_use(adapter, member))

    def test_mutation_classes_follow_observed_script_behavior(self) -> None:
        for row in self.rows:
            with self.subTest(path=row["path"]):
                expected = MUTATION_OVERRIDES.get(row["path"], "none")
                self.assertEqual(expected, row["mutation"])
                if (
                    row["kind"] in {"generator", "validator"}
                    and row["mutation"] == "check-write"
                    and row["disposition"] == "retain"
                    and "check_command" in row
                ):
                    self.assertEqual(row["path"], row["check_command"][1])

    def test_authority_is_specific_and_runtime_retention_is_owner_bound(self) -> None:
        unrelated = {
            "docs/05.operations/03.runbooks/04.security-and-secrets/0031-vault.md",
            "docs/05.operations/03.runbooks/15.labs/0031-postgresql-cluster.md",
        }
        for row in self.rows:
            with self.subTest(path=row["path"]):
                authority = row["authority"]
                self.assertFalse(
                    authority.startswith("docs/03.specs/"),
                    "script authority must be a current policy, architecture, "
                    "operations, registry, or workflow owner",
                )
                authority_text = (ROOT / authority).read_text(encoding="utf-8")
                basename = PurePosixPath(row["path"]).name
                if (
                    authority in unrelated
                    and basename not in authority_text
                    and row["path"] not in authority_text
                ):
                    self.fail(
                        f"blanket authority {authority} does not govern {row['path']}"
                    )
                if row["mutation"] == "runtime" and row["disposition"] == "retain":
                    self.assertTrue(is_runtime_authority(authority))
                    self.assertTrue(
                        basename in authority_text or row["path"] in authority_text,
                        f"runtime owner does not name {row['path']}",
                    )
                elif row["mutation"] == "runtime" and not is_runtime_authority(
                    authority
                ):
                    self.assertNotEqual("retain", row["disposition"])
                    self.assertEqual(row["path"], row["successor"])

    def test_operations_implementation_and_gate_use_the_registry_authority(
        self,
    ) -> None:
        for path in OPERATIONS_MANIFEST_PATHS:
            with self.subTest(path=path):
                row = self.rows_by_path[path]
                self.assertEqual("docs/99.templates/registry.json", row["authority"])
                self.assertNotIn("current_authorities", row)
                self.assertNotIn("semantic_witnesses", row)

    def test_runtime_authority_preserves_canonical_product_runbook_paths(self) -> None:
        self.assertTrue(
            is_runtime_authority(
                "docs/05.operations/03.runbooks/"
                "05.databases-and-storage/"
                "0028-management-database.md"
            )
        )
        rejected = (
            "docs/05.operations/04-data/ops-0032-example/runbook.md",
            "docs/05.operations/03.runbooks/04.data/example.md",
            "docs/05.operations/03.runbooks/04-security-and-secrets.md",
            "docs/05.operations/03.runbooks/05-databases-and-storage/0028-management-database.md",
            "docs/05.operations/runbooks/05-databases-and-storage/0028-management-database.md",
            "docs/05.operations/03.runbooks/security-and-secrets/0032-example.md",
            "docs/05.operations/03.runbooks/032-example.md",
            "docs/05.operations/03.runbooks/ops-0032-example.md",
            "docs/05.operations/03.runbooks/nested/0032-example.md",
            "docs/05.operations/03.runbooks/04-Security-and-secrets/0032-example.md",
            "docs/05.operations/03.runbooks/04.security-and-secrets/deeper/0032-example.md",
            "docs/05.operations/03.runbooks/99.unknown/0032-example.md",
            "docs/05.operations/01.guides/0032-example.md",
            "docs/05.operations/catalog/04-data/0032-example/runbook.md",
        )
        for path in rejected:
            with self.subTest(path=path):
                self.assertFalse(is_runtime_authority(path))

    def test_semantic_helpers_reject_inventory_only_evidence(self) -> None:
        taxonomy = "scripts/lib/document_governance/taxonomy.py"
        self.assertFalse(reference_proves_use("scripts/manifest.yaml", taxonomy))
        self.assertFalse(reference_proves_use(".github/CODEOWNERS", taxonomy))


class ScriptManifestValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.checker = load_manifest_checker()
        self.tracked = {
            ".github/workflow-contract.yml",
            "docs/authority.md",
            "docs/consumer.md",
            "docs/output.md",
            "scripts/example.py",
            "tests/validation/test_example.py",
        }

    def row(self, **updates: object) -> dict[str, object]:
        row: dict[str, object] = {
            "path": "scripts/example.py",
            "kind": "validator",
            "authority": "docs/authority.md",
            "lifecycle": "active",
            "mutation": "none",
            "consumers": ["docs/consumer.md"],
            "disposition": "retain",
            "successor": None,
            "tests": ["tests/validation/test_example.py"],
        }
        return {**row, **updates}

    def codes(
        self, row: dict[str, object], tracked: set[str] | None = None
    ) -> set[str]:
        document = {"schema_version": 1, "files": [row]}
        return {
            finding.code
            for finding in self.checker.validate_manifest_document(
                document, self.tracked if tracked is None else tracked
            )
        }

    def test_manifest_rejects_unreferenced_executable(self) -> None:
        findings = self.checker.validate_manifest_document(
            {
                "schema_version": 1,
                "files": [
                    {
                        "path": "scripts/example.sh",
                        "kind": "validator",
                        "authority": "docs/authority.md",
                        "lifecycle": "active",
                        "mutation": "none",
                        "consumers": [],
                        "disposition": "retain",
                        "successor": None,
                        "tests": ["tests/validation/test_example.py"],
                    }
                ],
            },
            {
                "scripts/example.sh",
                "docs/authority.md",
                "tests/validation/test_example.py",
            },
        )
        self.assertIn("consumer-missing", {finding.code for finding in findings})

    def test_rejected_consumer_is_not_read_by_followup_validation(self) -> None:
        document = {"schema_version": 1, "files": [self.row(consumers=["private.md"])]}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "private.md").write_text("must not be read\n")
            with (
                mock.patch.object(
                    self.checker, "_load_manifest", return_value=document
                ),
                mock.patch.object(
                    self.checker, "_git_paths", return_value=self.tracked
                ),
                mock.patch.object(
                    self.checker, "_local_reference_paths", return_value=set()
                ),
                mock.patch.object(
                    Path, "read_text", side_effect=AssertionError("private body read")
                ),
            ):
                findings = self.checker.check_manifest(root, root / "manifest.yaml")
        self.assertIn("consumers-untracked", {item.code for item in findings})

    def test_admitted_reference_cannot_satisfy_generated_output_tracking(self) -> None:
        document = {
            "schema_version": 1,
            "files": [
                self.row(
                    kind="generator",
                    mutation="check-write",
                    authority=".github/workflow-contract.yml",
                    consumers=["docs/output.md"],
                    check_command=["python3", "scripts/example.py", "--check"],
                    outputs=["docs/output.md"],
                )
            ],
        }
        findings = self.checker.validate_manifest_document(
            document,
            self.tracked - {"docs/output.md"},
            admitted_reference_paths={"docs/output.md"},
        )
        codes = {item.code for item in findings}
        self.assertIn("generated-output-untracked", codes)
        self.assertNotIn("consumers-untracked", codes)

    def test_semantic_reader_rejects_linked_parent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside"
            outside.mkdir()
            (outside / "consumer.md").write_text("scripts/example.py\n")
            (root / "docs").symlink_to(outside, target_is_directory=True)
            findings = self.checker._semantic_findings(
                root,
                {
                    "files": [self.row(tests=[])],
                },
            )
        self.assertIn("consumers-unreadable", {item.code for item in findings})

    def test_manifest_rejects_missing_and_invalid_authority(self) -> None:
        self.assertIn(
            "fields-missing",
            self.codes(
                {key: value for key, value in self.row().items() if key != "authority"}
            ),
        )
        self.assertIn("authority-invalid", self.codes(self.row(authority="")))
        self.assertIn(
            "authority-untracked", self.codes(self.row(authority="docs/unknown.md"))
        )

    def test_manifest_rejects_invalid_disposition_and_successor_contract(self) -> None:
        self.assertIn(
            "disposition-invalid", self.codes(self.row(disposition="deprecated"))
        )
        self.assertIn(
            "successor-invalid", self.codes(self.row(successor="scripts/next.py"))
        )
        self.assertIn(
            "successor-missing",
            self.codes(self.row(disposition="merge", successor=None)),
        )
        self.assertIn(
            "successor-untracked",
            self.codes(self.row(disposition="merge", successor="scripts/next.py")),
        )
        self.assertIn(
            "successor-self",
            self.codes(self.row(disposition="rewrite", successor="scripts/example.py")),
        )

    def test_transition_requires_nonretained_disposition_and_removal_condition(
        self,
    ) -> None:
        self.assertIn(
            "transition-disposition-invalid",
            self.codes(self.row(lifecycle="transition")),
        )
        transition = self.row(
            lifecycle="transition", disposition="merge", successor="docs/consumer.md"
        )
        for condition in (None, "", "   ", 42):
            with self.subTest(condition=condition):
                self.assertIn(
                    "removal-condition-invalid",
                    self.codes({**transition, "removal_condition": condition}),
                )
        self.assertIn("removal-condition-invalid", self.codes(transition))
        valid = {
            **transition,
            "removal_condition": "Remove after the consumer cutover test passes.",
        }
        self.assertEqual(set(), self.codes(valid))
        self.assertIn(
            "successor-self", self.codes({**valid, "successor": "scripts/example.py"})
        )
        self.assertIn("successor-missing", self.codes({**valid, "successor": None}))
        self.assertIn(
            "removal-condition-unexpected",
            self.codes(self.row(removal_condition="No active removal.")),
        )

    def test_manifest_rejects_missing_behavioral_tests_and_invalid_mutation(
        self,
    ) -> None:
        self.assertIn("tests-missing", self.codes(self.row(tests=[])))
        self.assertIn(
            "mutation-invalid", self.codes(self.row(mutation="default-write"))
        )

    def test_companion_library_uses_current_consumer_without_dedicated_tests(
        self,
    ) -> None:
        companion = self.row(
            path="scripts/hooks/companion.py", kind="library", tests=[]
        )
        tracked = (self.tracked - {"scripts/example.py"}) | {
            "scripts/hooks/companion.py"
        }
        self.assertEqual(set(), self.codes(companion, tracked))
        self.assertIn(
            "consumer-missing", self.codes({**companion, "consumers": []}, tracked)
        )
        for consumer, code in (
            ("private.md", "consumers-untracked"),
            ("../outside.py", "consumers-untracked"),
            ("docs/98.archive/completed/consumer.md", "consumers-historical"),
        ):
            with self.subTest(consumer=consumer):
                self.assertIn(
                    code,
                    self.codes({**companion, "consumers": [consumer]}, tracked),
                )
        self.assertIn(
            "tests-location-invalid",
            self.codes({**companion, "tests": ["docs/consumer.md"]}, tracked),
        )

    def test_companion_library_consumer_requires_actual_import(self) -> None:
        row = self.row(
            path="scripts/hooks/companion.py",
            kind="library",
            consumers=["scripts/consumer.py"],
            tests=[],
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            consumer = root / "scripts/consumer.py"
            consumer.parent.mkdir(parents=True)
            consumer.write_text("from scripts.hooks import companion\n")
            document = {"schema_version": 1, "files": [row]}
            self.assertEqual([], self.checker._semantic_findings(root, document))
            consumer.write_text("# scripts/hooks/companion.py\n")
            self.assertEqual(
                {"consumers-unproven"},
                {item.code for item in self.checker._semantic_findings(root, document)},
            )

    def test_mutating_companion_and_shared_libraries_require_tests(self) -> None:
        companion = self.row(
            path="scripts/hooks/companion.py", kind="library", tests=[]
        )
        tracked = self.tracked | {"scripts/hooks/companion.py"}
        for mutation in ("check-write", "runtime"):
            with self.subTest(mutation=mutation):
                self.assertIn(
                    "tests-missing",
                    self.codes({**companion, "mutation": mutation}, tracked),
                )
                self.assertIn(
                    "consumer-missing",
                    self.codes(
                        {**companion, "mutation": mutation, "consumers": []}, tracked
                    ),
                )
        for path in (
            "scripts/lib/document_governance/example.py",
            "scripts/lib/gate/example.py",
            "scripts/lib/ops/example.py",
            "scripts/lib/hardening-lib.sh",
        ):
            with self.subTest(path=path):
                self.assertIn(
                    "tests-missing",
                    self.codes({**companion, "path": path}, self.tracked | {path}),
                )
        for kind in ("validator", "runner", "operations", "hook", "generator"):
            with self.subTest(kind=kind):
                self.assertIn(
                    "tests-missing",
                    self.codes({**companion, "kind": kind}, tracked),
                )

    def test_manifest_rejects_retired_placeholder_test_roots(self) -> None:
        for root in ("docs", "qa", "setup"):
            test_path = f"tests/{root}/test_example.py"
            with self.subTest(root=root):
                self.assertIn(
                    "tests-location-invalid",
                    self.codes(
                        self.row(tests=[test_path]),
                        self.tracked | {test_path},
                    ),
                )

    def test_manifest_requires_meaningful_registered_library_tests(
        self,
    ) -> None:
        source_path = "scripts/lib/document_governance/example.py"
        test_path = "tests/validation/test_example.py"
        library = self.row(
            path=source_path,
            kind="library",
            consumers=[],
            tests=[],
        )
        tracked = (self.tracked - {"scripts/example.py"}) | {source_path}
        self.assertIn("tests-missing", self.codes(library, tracked))

        library["tests"] = [test_path]
        self.assertEqual(set(), self.codes(library, tracked))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / source_path
            source.parent.mkdir(parents=True)
            source.write_text("VALUE = 1\n", encoding="utf-8")
            test = root / test_path
            test.parent.mkdir(parents=True)
            test.write_text(
                "from scripts.lib.document_governance import example\n"
                "assert example.VALUE == 1\n",
                encoding="utf-8",
            )
            self.assertEqual(
                [],
                self.checker._semantic_findings(
                    root, {"schema_version": 1, "files": [library]}
                ),
            )

    def test_manifest_rejects_invalid_generated_check_command(self) -> None:
        generator = self.row(
            kind="generator",
            mutation="check-write",
            authority=".github/workflow-contract.yml",
        )
        self.assertIn("generated-check-invalid", self.codes(generator))
        adversarial = (
            ["python3", "scripts/example.py", "--write"],
            ["bash", "scripts/example.py", "--check"],
            ["sh", "-c", "python3 scripts/example.py --check"],
            ["python3", "-c", "pass", "scripts/example.py", "--check"],
            ["python3", "-m", "scripts.example", "--check"],
            ["python3", "scripts/example.py", "--check", "extra"],
            [
                "python3",
                "scripts/validation/check-script-manifest.py",
                "scripts/example.py",
                "--check",
            ],
        )
        for command in adversarial:
            with self.subTest(command=command):
                self.assertIn(
                    "generated-check-invalid",
                    self.codes(
                        self.row(
                            kind="generator",
                            mutation="check-write",
                            authority=".github/workflow-contract.yml",
                            check_command=command,
                            outputs=["docs/output.md"],
                        )
                    ),
                )
        self.assertNotIn(
            "generated-check-invalid",
            self.codes(
                self.row(
                    kind="generator",
                    mutation="check-write",
                    authority=".github/workflow-contract.yml",
                    check_command=["python3", "scripts/example.py", "--check"],
                    outputs=["docs/output.md"],
                )
            ),
        )
        self.assertIn(
            "generated-output-untracked",
            self.codes(
                self.row(
                    kind="generator",
                    mutation="check-write",
                    authority=".github/workflow-contract.yml",
                    check_command=["python3", "scripts/example.py", "--check"],
                    outputs=["docs/unknown-output.md"],
                )
            ),
        )

    def test_manifest_rejects_executable_composition_fields(self) -> None:
        values = {
            "public_suites": ["repository-integrity"],
            "execution_argv": ["--check"],
            "execution_contexts": ["local"],
        }
        for field, value in values.items():
            with self.subTest(field=field):
                self.assertIn("fields-unknown", self.codes(self.row(**{field: value})))

    def test_manifest_rejects_unknown_fields_and_untracked_paths(self) -> None:
        self.assertIn("fields-unknown", self.codes(self.row(legacy=True)))
        self.assertIn(
            "path-untracked",
            self.codes(self.row(path="scripts/unknown.py")),
        )
        self.assertIn(
            "consumers-untracked",
            self.codes(self.row(consumers=["docs/unknown.md"])),
        )
        self.assertIn(
            "tests-untracked",
            self.codes(self.row(tests=["tests/unknown.py"])),
        )

    def test_manifest_rejects_tests_outside_approved_roots(self) -> None:
        tracked = {*self.tracked, "docs/test_example.py"}
        self.assertIn(
            "tests-location-invalid",
            self.codes(self.row(tests=["docs/test_example.py"]), tracked),
        )

    def test_retained_runtime_rejects_unrelated_spec_authority(self) -> None:
        self.assertIn(
            "runtime-authority-invalid",
            self.codes(
                self.row(
                    kind="operations",
                    mutation="runtime",
                    authority="docs/authority.md",
                )
            ),
        )

    def test_retained_runtime_rejects_a_retired_catalog_runbook_authority(
        self,
    ) -> None:
        # WS-ADR-0008 retired the domain catalog; only a role-directory Runbook binds.
        self.assertIn(
            "runtime-authority-invalid",
            self.codes(
                self.row(
                    kind="operations",
                    mutation="runtime",
                    authority="docs/05.operations/catalog/04-data/0032-example/runbook.md",
                )
            ),
        )

    def test_retained_runtime_admits_workspace_maintenance_path_shape(self) -> None:
        self.assertNotIn(
            "runtime-authority-invalid",
            self.codes(
                self.row(
                    kind="operations",
                    mutation="runtime",
                    authority=WORKSPACE_MAINTENANCE,
                ),
                self.tracked | {WORKSPACE_MAINTENANCE},
            ),
        )

    def _runtime_authority_fixture(
        self,
        root: Path,
        authority: str = WORKSPACE_MAINTENANCE,
        script: str = "scripts/operations/session_analysis.py",
    ) -> tuple[dict, dict, str]:
        shutil.copytree(ROOT / "docs/99.templates", root / "docs/99.templates")
        _, frontmatter, body = (ROOT / authority).read_text().split("---\n", 2)
        metadata = {
            **yaml.safe_load(frontmatter),
            "status": "active",
            "type": "governance/workspace-maintenance-guide",
            "document_scope": {"subject": "fixture workspace", "layer": "workspace"},
        }
        self._write_runtime_authority(root, authority, metadata, body)
        return (
            {
                "schema_version": 1,
                "files": [
                    self.row(path=script, mutation="runtime", authority=authority)
                ],
            },
            metadata,
            body,
        )

    @staticmethod
    def _write_runtime_authority(
        root: Path, authority: str, metadata: dict, body: str
    ) -> None:
        path = root / authority
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "---\n" + yaml.safe_dump(metadata, sort_keys=False) + "---\n" + body
        )

    def test_runtime_owner_accepts_active_registered_workspace_maintenance(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, _, _ = self._runtime_authority_fixture(root)
            self.assertEqual([], self.checker._authority_findings(root, document))

    def test_workspace_runtime_owner_rejects_draft_type_and_scope_mismatches(
        self,
    ) -> None:
        mutations = (
            {"status": "draft"},
            {"status": "in-review"},
            {"type": "governance/control"},
            {"document_scope": {"subject": "fixture workspace", "layer": "product"}},
            {"document_scope": {"subject": "", "layer": "workspace"}},
            {
                "document_scope": {
                    "subject": "fixture workspace",
                    "layer": "workspace",
                    "extra": True,
                }
            },
            {"document_scope": None},
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, metadata, body = self._runtime_authority_fixture(root)
            for mutation in mutations:
                with self.subTest(mutation=mutation):
                    self._write_runtime_authority(
                        root, WORKSPACE_MAINTENANCE, {**metadata, **mutation}, body
                    )
                    self.assertEqual(
                        {"runtime-authority-inactive"},
                        {
                            finding.code
                            for finding in self.checker._authority_findings(
                                root, document
                            )
                        },
                    )

    def test_workspace_runtime_owner_rejects_other_registered_profiles(self) -> None:
        for authority in (
            WORKSPACE_ENVIRONMENT,
            "docs/00.workspace/01.project/0001-glossary.md",
        ):
            with (
                self.subTest(authority=authority),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                document, _, _ = self._runtime_authority_fixture(root, authority)
                self.assertEqual(
                    {"runtime-authority-invalid"},
                    {
                        finding.code
                        for finding in self.checker._authority_findings(root, document)
                    },
                )

    def test_workspace_runtime_owner_rejects_a_third_profile_with_the_same_type(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, metadata, body = self._runtime_authority_fixture(root)
            alias_id, authority = self._register_runtime_alias(root)
            registry_path = root / "docs/99.templates/registry.json"
            self.assertEqual(
                alias_id,
                self.checker.classify_path(
                    PurePosixPath(authority), self.checker.load_registry(registry_path)
                ),
            )
            self._write_runtime_authority(root, authority, metadata, body)
            rows = [{**document["files"][0], "authority": authority}]
            self.assertEqual(
                {"runtime-authority-invalid"},
                {
                    finding.code
                    for finding in self.checker._authority_findings(
                        root, {**document, "files": rows}
                    )
                },
            )

    @staticmethod
    def _register_runtime_alias(root: Path) -> tuple[str, str]:
        registry_path = root / "docs/99.templates/registry.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        profiles = registry["profiles"]
        source_id = "ws-maintenance-guide"
        source = next(row for row in profiles if row["id"] == source_id)
        alias_id = "workspace-other"
        # A valid third profile with the same type: its own numbered path.
        pattern = "docs/00.workspace/06.maintenance/other-{number:4}.md"
        authority = "docs/00.workspace/06.maintenance/other-0001.md"
        role_id = source["template_id"]
        role = registry["template_roles"][role_id]
        common = registry["common"]
        archive = common["archive_retention"]
        core = common["document_core"]

        def extend(mapping: dict) -> dict:
            return {**mapping, alias_id: mapping[source_id]}

        changed = {
            **registry,
            "profiles": [
                *profiles,
                {
                    **{k: v for k, v in source.items() if k != "additional_paths"},
                    "id": alias_id,
                    "path_pattern": pattern,
                },
            ],
            "template_roles": {
                **registry["template_roles"],
                role_id: {**role, "profiles": [*role["profiles"], alias_id]},
            },
            "transitions": extend(registry["transitions"]),
            "common": {
                **common,
                "archive_retention": {
                    **archive,
                    "disposition_entry_statuses": extend(
                        archive["disposition_entry_statuses"]
                    ),
                },
                "document_core": {
                    **core,
                    "profile_bindings": extend(core["profile_bindings"]),
                },
            },
        }
        registry_path.write_text(json.dumps(changed), encoding="utf-8")
        return alias_id, authority

    def test_workspace_runtime_owner_requires_actual_script_use(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, metadata, body = self._runtime_authority_fixture(root)
            self.assertIn("session_analysis.py", body)
            changed = body.replace("session_analysis.py", "unrelated.py")
            self.assertNotEqual(body, changed)
            self._write_runtime_authority(
                root, WORKSPACE_MAINTENANCE, metadata, changed
            )
            self.assertEqual(
                {"runtime-authority-unproven"},
                {
                    finding.code
                    for finding in self.checker._authority_findings(root, document)
                },
            )

    def test_workspace_runtime_owner_uses_only_the_callers_registry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, _, _ = self._runtime_authority_fixture(root)
            (root / "docs/99.templates/registry.json").unlink()
            self.assertEqual(
                {"runtime-authority-invalid"},
                {
                    finding.code
                    for finding in self.checker._authority_findings(root, document)
                },
            )

    def test_workspace_runtime_owner_rejects_linked_authority(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, _, _ = self._runtime_authority_fixture(root)
            path = root / WORKSPACE_MAINTENANCE
            target = root / "linked-guide.md"
            path.rename(target)
            path.symlink_to(target)
            self.assertEqual(
                {"runtime-authority-unreadable"},
                {
                    finding.code
                    for finding in self.checker._authority_findings(root, document)
                },
            )

    def test_runtime_owner_preserves_product_runbook_admission(self) -> None:
        authority = "docs/05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md"
        script = "scripts/operations/mng-pg-immediate-restore-rehearsal.py"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, metadata, body = self._runtime_authority_fixture(
                root, authority, script
            )
            self._write_runtime_authority(
                root, authority, {**metadata, "type": "operation/runbook"}, body
            )
            self.assertEqual([], self.checker._authority_findings(root, document))

    def _generator_repo(
        self, root: Path, script: str, script_path: str = "scripts/example.py"
    ) -> Path:
        for relative in ("scripts", "docs", "tests"):
            (root / relative).mkdir(parents=True, exist_ok=True)
        (root / script_path).parent.mkdir(parents=True, exist_ok=True)
        (root / script_path).write_text(script, encoding="utf-8")
        (root / ".github").mkdir(parents=True, exist_ok=True)
        (root / ".github/workflow-contract.yml").write_text(
            f'entrypoint: "{script_path}"\n', encoding="utf-8"
        )
        (root / "docs/authority.md").write_text("authority\n", encoding="utf-8")
        (root / "docs/consumer.md").write_text(
            f"`{script_path}`\n`scripts/manifest.yaml`\n", encoding="utf-8"
        )
        (root / "docs/output.md").write_text("before\n", encoding="utf-8")
        (root / "tests/validation").mkdir(parents=True, exist_ok=True)
        (root / "tests/validation/test_example.py").write_text(
            f"import subprocess\nsubprocess.run(['python3', '{script_path}', '--check'], check=False)\n",
            encoding="utf-8",
        )
        generator = self.row(
            path=script_path,
            kind="generator",
            mutation="check-write",
            authority=".github/workflow-contract.yml",
            check_command=["python3", script_path, "--check"],
            outputs=["docs/output.md"],
        )
        manifest = {
            "schema_version": 1,
            "files": [
                generator,
                {
                    "path": "scripts/manifest.yaml",
                    "kind": "contract",
                    "authority": "docs/authority.md",
                    "lifecycle": "active",
                    "mutation": "none",
                    "consumers": ["docs/consumer.md"],
                    "disposition": "retain",
                    "successor": None,
                    "tests": [],
                },
            ],
        }
        manifest["files"].sort(key=lambda row: row["path"])
        manifest_path = root / "scripts/manifest.yaml"
        manifest_path.write_text(
            yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8"
        )
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "add", "."], cwd=root, check=True)
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Task Test",
                "-c",
                "user.email=task@example.invalid",
                "commit",
                "-qm",
                "fixture",
            ],
            cwd=root,
            check=True,
        )
        return manifest_path

    def test_generated_checks_fail_closed_on_stale_missing_and_mutating_commands(
        self,
    ) -> None:
        valid_script = "import argparse\nargparse.ArgumentParser().add_argument('--check', action='store_true')\n"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script_path = "scripts/validation/check-supply-chain-policy.py"
            manifest_path = self._generator_repo(root, valid_script, script_path)
            self.assertEqual([], self.checker.check_generated(root, manifest_path))

            (root / script_path).write_text("raise SystemExit(9)\n", encoding="utf-8")
            self.assertIn(
                "generated-check-failed",
                {
                    finding.code
                    for finding in self.checker.check_generated(root, manifest_path)
                },
            )
            producer = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
            next(row for row in producer["files"] if row["path"] == script_path).update(
                kind="validator",
            )
            manifest_path.write_text(
                yaml.safe_dump(producer, sort_keys=False), encoding="utf-8"
            )
            self.assertIn(
                "generated-check-failed",
                {
                    finding.code
                    for finding in self.checker.check_generated(root, manifest_path)
                },
            )

            (root / script_path).write_text(
                "from pathlib import Path\nPath('docs/output.md').write_text('mutated\\n')\n",
                encoding="utf-8",
            )
            self.assertIn(
                "generated-check-mutated",
                {
                    finding.code
                    for finding in self.checker.check_generated(root, manifest_path)
                },
            )

            for surface in ("docs", "tests", "infra"):
                with self.subTest(ignored_surface=surface):
                    subprocess.run(
                        ["git", "restore", "docs/output.md"], cwd=root, check=True
                    )
                    marker = f"{surface}/.ignored-mutation"
                    (root / surface).mkdir(parents=True, exist_ok=True)
                    (root / script_path).write_text(
                        f"from pathlib import Path\nPath('{marker}').write_text('mutated\\n')\n",
                        encoding="utf-8",
                    )
                    (root / ".gitignore").write_text(f"{marker}\n", encoding="utf-8")
                    self.assertIn(
                        "generated-check-mutated",
                        {
                            finding.code
                            for finding in self.checker.check_generated(
                                root, manifest_path
                            )
                        },
                    )
                    (root / marker).unlink()

            subprocess.run(["git", "restore", "docs/output.md"], cwd=root, check=True)
            document = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
            missing = deepcopy(document)
            next(row for row in missing["files"] if row["path"] == script_path)[
                "check_command"
            ] = [
                "missing-task9-generator-command",
                script_path,
                "--check",
            ]
            manifest_path.write_text(
                yaml.safe_dump(missing, sort_keys=False), encoding="utf-8"
            )
            self.assertIn(
                "generated-check-invalid",
                {
                    finding.code
                    for finding in self.checker.check_generated(root, manifest_path)
                },
            )

    def test_semantic_evidence_rejects_prose_comments_and_non_test_paths(self) -> None:
        valid_script = "import argparse\nargparse.ArgumentParser().add_argument('--check', action='store_true')\n"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = self._generator_repo(root, valid_script)
            (root / "docs/consumer.md").write_text(
                "This prose merely mentions scripts/example.py.\n", encoding="utf-8"
            )
            (root / "tests/validation/test_example.py").write_text(
                "# subprocess.run(['python3', 'scripts/example.py', '--check'])\n",
                encoding="utf-8",
            )
            codes = {
                finding.code
                for finding in self.checker.check_manifest(root, manifest_path)
            }
            self.assertIn("consumers-unproven", codes)
            self.assertIn("tests-unproven", codes)
            (root / "tests/validation/test_example.py").write_text(
                '"""Prose only: scripts/example.py."""\n', encoding="utf-8"
            )
            codes = {
                finding.code
                for finding in self.checker.check_manifest(root, manifest_path)
            }
            self.assertIn("tests-unproven", codes)
            (root / "tests/validation/test_example.py").write_text(
                "TARGET = 'scripts/example.py'\nprint('unrelated')\n",
                encoding="utf-8",
            )
            codes = {
                finding.code
                for finding in self.checker.check_manifest(root, manifest_path)
            }
            self.assertIn("tests-unproven", codes)

    def test_python_evidence_follows_a_module_local_child_helper(self) -> None:
        """A child started through one module-local helper is still execution."""
        target = ".agents/evaluations/example-runner.sh"
        delegated = (
            "import subprocess\n"
            "def _run_child(argv):\n"
            "    return subprocess.run(list(argv), check=False)\n"
            "def run():\n"
            "    return _run_child(('bash', '.agents/evaluations/example-runner.sh'))\n"
        )
        self.assertTrue(
            self.checker._reference_proves_use(
                "scripts/example.py", delegated, target, is_test=False
            )
        )
        inert = (
            "def _describe(argv):\n"
            "    return list(argv)\n"
            "def run():\n"
            "    return _describe(('bash', '.agents/evaluations/example-runner.sh'))\n"
        )
        self.assertFalse(
            self.checker._reference_proves_use(
                "scripts/example.py", inert, target, is_test=False
            )
        )

    def test_yaml_semantic_evidence_accepts_exact_entry_only(self) -> None:
        target = "scripts/example.py"
        exact = "entry: python3 scripts/example.py --check\n"
        comment = "# entry: python3 scripts/example.py --check\n"
        collision = "entry: python3 scripts/example.py-extra --check\n"

        self.assertTrue(
            self.checker._reference_proves_use(
                ".pre-commit-config.yaml", exact, target, is_test=False
            )
        )
        self.assertFalse(
            self.checker._reference_proves_use(
                ".pre-commit-config.yaml", comment, target, is_test=False
            )
        )
        self.assertFalse(
            self.checker._reference_proves_use(
                ".pre-commit-config.yaml", collision, target, is_test=False
            )
        )

    def test_yaml_semantic_evidence_cycle_is_an_explicit_finding(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            consumer = root / ".pre-commit-config.yaml"
            consumer.write_text("entry: &loop\n  - *loop\n", encoding="utf-8")
            document = {
                "files": [
                    {
                        "path": "scripts/example.py",
                        "consumers": [".pre-commit-config.yaml"],
                        "tests": [],
                    }
                ]
            }
            codes = {
                finding.code
                for finding in self.checker._semantic_findings(root, document)
            }
        self.assertIn("consumers-invalid", codes)

    def test_python_semantic_evidence_accepts_target_linked_uses(self) -> None:
        positives = (
            "import scripts.example\n",
            "import subprocess\nsubprocess.run(['python3', 'scripts/example.py', '--check'])\n",
            "from scripts import example\nexample.validate_manifest_document({}, set())\n",
            "import importlib.util\nfrom pathlib import Path\n"
            "TARGET = Path('scripts/example.py')\n"
            "importlib.util.spec_from_file_location('scripts.example', TARGET)\n",
        )
        for source in positives:
            with self.subTest(source=source):
                self.assertTrue(
                    self.checker._python_proves_use(source, "scripts/example.py")
                )

    def test_python_semantic_evidence_rejects_unrelated_calls_and_collisions(
        self,
    ) -> None:
        negatives = (
            "from unrelated import example\n",
            "TARGET = 'scripts/example.py'\nlen(TARGET)\n",
            "len('scripts/example.py')\n",
            "import logging\nTARGET = 'scripts/example.py'\nlogging.info(TARGET)\n",
            "import logging\nlogging.info('scripts/example.py')\n",
            "from pathlib import Path\nTARGET = Path('scripts/example.py')\nTARGET.unrelated()\n",
            "import subprocess\nsubprocess.run(['python3', 'other/scripts/example.py'])\n",
            "import scripts.example_extra\n",
        )
        for source in negatives:
            with self.subTest(source=source):
                self.assertFalse(
                    self.checker._python_proves_use(source, "scripts/example.py")
                )

    def test_reference_evidence_accepts_launcher_shapes_and_rejects_collisions(
        self,
    ) -> None:
        cases = (
            (
                "scripts/validation/run.py",
                "from runner import main\n",
                "scripts/validation/runner.py",
                True,
            ),
            (
                "scripts/validation/run.py",
                "import runner\n",
                "scripts/validation/runner.py",
                True,
            ),
            (
                "scripts/other/run.py",
                "from runner import main\n",
                "scripts/validation/runner.py",
                False,
            ),
            (
                "scripts/validation/check.sh",
                "python3 - <<'PY'\nfrom scripts.lib.gate.contract import load\nPY\n",
                "scripts/lib/gate/contract.py",
                True,
            ),
            (
                "scripts/validation/check.sh",
                "# from scripts.lib.gate.contract import load\n",
                "scripts/lib/gate/contract.py",
                False,
            ),
            (
                "scripts/validation/check.sh",
                "python3 -c 'import scripts.lib.gate.contract_extra'\n",
                "scripts/lib/gate/contract.py",
                False,
            ),
            (
                ".codex/hooks.json",
                '{"command": "bash \\"${ROOT:-.}/scripts/hooks/hook.sh\\" Start"}',
                "scripts/hooks/hook.sh",
                True,
            ),
            (
                ".codex/hooks.json",
                '{"command": "bash foo/scripts/hooks/hook.sh"}',
                "scripts/hooks/hook.sh",
                False,
            ),
        )
        for reference, text, target, expected in cases:
            with self.subTest(reference=reference, text=text):
                self.assertEqual(
                    expected,
                    self.checker._reference_proves_use(
                        reference, text, target, is_test=False
                    ),
                )

    def test_python_semantic_evidence_rejects_ambiguous_path_reassignment(self) -> None:
        source = (
            "import subprocess\n"
            "TARGET = 'scripts/example.py'\n"
            "TARGET = 'scripts/other.py'\n"
            "subprocess.run(['python3', TARGET])\n"
        )
        self.assertFalse(self.checker._python_proves_use(source, "scripts/example.py"))

    def test_python_semantic_evidence_rejects_sibling_function_scope_join(self) -> None:
        source = (
            "from pathlib import Path\n"
            "def one():\n"
            "    BASE = Path('scripts')\n"
            "def two():\n"
            "    from example import helper\n"
        )
        self.assertFalse(self.checker._python_proves_use(source, "scripts/example.py"))

    def test_python_semantic_evidence_rejects_sibling_class_scope_join(self) -> None:
        source = (
            "from pathlib import Path\n"
            "class One:\n"
            "    BASE = Path('scripts')\n"
            "class Two:\n"
            "    from example import helper\n"
        )
        self.assertFalse(self.checker._python_proves_use(source, "scripts/example.py"))

    def test_python_semantic_evidence_allows_explicit_module_path_visibility(
        self,
    ) -> None:
        source = (
            "from pathlib import Path\n"
            "BASE = Path('scripts')\n"
            "def use():\n"
            "    from example import helper\n"
        )
        self.assertTrue(self.checker._python_proves_use(source, "scripts/example.py"))

    def test_declared_paths_reject_symlinks_before_execution(self) -> None:
        valid_script = "raise SystemExit('must not execute')\n"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = self._generator_repo(root, valid_script)
            outside = root.parent / f"{root.name}-outside.py"
            outside.write_text(valid_script, encoding="utf-8")
            (root / "scripts/example.py").unlink()
            (root / "scripts/example.py").symlink_to(outside)
            try:
                codes = {
                    finding.code
                    for finding in self.checker.check_generated(root, manifest_path)
                }
                self.assertIn("declared-path-invalid", codes)
                self.assertNotIn("generated-check-failed", codes)
            finally:
                outside.unlink(missing_ok=True)

    def test_declared_output_symlink_outside_repo_is_never_followed(self) -> None:
        valid_script = "raise SystemExit('must not execute')\n"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = self._generator_repo(root, valid_script)
            outside = root.parent / f"{root.name}-outside-output.md"
            outside.write_text("outside\n", encoding="utf-8")
            (root / "docs/output.md").unlink()
            (root / "docs/output.md").symlink_to(outside)
            try:
                codes = {
                    finding.code
                    for finding in self.checker.check_generated(root, manifest_path)
                }
                self.assertIn("declared-path-invalid", codes)
                self.assertEqual("outside\n", outside.read_text(encoding="utf-8"))
                self.assertNotIn("generated-check-failed", codes)
            finally:
                outside.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
