from __future__ import annotations

import dataclasses
import importlib
import importlib.util
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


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
    if environment.pop("HYHOME_CI_GATE_ROOT", None) is not None:
        environment.pop("PYTHONPATH", None)
    return environment


ROOT = pathlib.Path(__file__).resolve().parents[3]


def _architecture_module():
    module_name = "scripts.lib.document_governance.architecture"
    if importlib.util.find_spec(module_name) is None:
        raise AssertionError(f"missing production module: {module_name}")
    return importlib.import_module(module_name)


def _document_text(
    profile_id: str,
    number: str,
    *,
    artifact_id: str | None = None,
    status: str | None = None,
    parent_ids: tuple[str, ...] | None = None,
    supersedes: tuple[str, ...] = (),
    superseded_by: str | None = None,
) -> str:
    description = profile_id == "product-architecture-description"
    prefix = "PROD-AD" if description else "PROD-ADR"
    artifact_id = artifact_id or f"{prefix}-{number}"
    status = status or ("approved" if description else "accepted")
    if parent_ids is None:
        parent_ids = ("REQ-0001",) if description else ("PROD-AD-0001",)
    parent_lines = "\n".join(f"  - {item}" for item in parent_ids)
    lineage_lines = "".join(
        (
            "supersedes:\n" + "".join(f"  - {item}\n" for item in supersedes)
            if supersedes
            else "",
            f"superseded_by: {superseded_by}\n" if superseded_by else "",
        )
    )
    return f"""---
title: Fixture {artifact_id}
version: 1.0.0
type: sdlc/{profile_id}
status: {status}
owner: "@buenhyden"
updated: 2026-08-22
artifact_id: {artifact_id}
parent_ids:
{parent_lines}
created: 2026-08-22
{lineage_lines}---

# Fixture {artifact_id}

Bounded fixture body.
"""


def _write_document(
    stage_root: pathlib.Path,
    directory: str,
    name: str,
    text: str,
) -> pathlib.Path:
    target = stage_root / directory / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def _write_minimal_corpus(stage_root: pathlib.Path) -> None:
    stage_root.mkdir(parents=True, exist_ok=True)
    (stage_root / "README.md").write_text("# Architecture\n", encoding="utf-8")
    for directory in ("01.descriptions", "02.decisions"):
        child = stage_root / directory
        child.mkdir()
        (child / "README.md").write_text(f"# {directory}\n", encoding="utf-8")
    _write_document(
        stage_root,
        "01.descriptions",
        "0001-example.md",
        _document_text("product-architecture-description", "0001"),
    )
    _write_document(
        stage_root,
        "02.decisions",
        "0001-example.md",
        _document_text("product-architecture-decision", "0001"),
    )


_POST_P17_TYPES = {
    "PROD-AD": "sdlc/product-architecture-description",
    "PROD-ADR": "sdlc/product-architecture-decision",
    "WS-AD": "governance/workspace-architecture-description",
    "WS-ADR": "governance/workspace-architecture-decision",
}


def _post_p17_document(artifact_id: str, parent_id: str | None) -> str:
    prefix = artifact_id.rsplit("-", 1)[0]
    status = "accepted" if prefix.endswith("ADR") else "approved"
    parents = f"parent_ids:\n  - {parent_id}\n" if parent_id else ""
    return f"""---
title: Fixture {artifact_id}
version: 1.0.0
type: {_POST_P17_TYPES[prefix]}
status: {status}
owner: "@buenhyden"
updated: 2026-12-15
artifact_id: {artifact_id}
{parents}---

# Fixture {artifact_id}
"""


def _post_p17_registry(directory: pathlib.Path):
    """The Stage 99 Registry after the P17 profile hand-over.

    The legacy `architecture-description` and `adr` profiles give up their
    paths, and no `pre_p17_*` profile or exception is left, so the `product-*` and
    `ws-*` profiles own Stage 02 and the workspace architecture folders.
    """

    import json

    from scripts.lib.document_governance.registry import load_registry

    raw = json.loads((ROOT / "docs/99.templates/registry.json").read_text("utf-8"))
    for profile in raw["profiles"]:
        if profile["id"] in {"architecture-description", "adr"}:
            profile.pop("additional_path_patterns", None)
            profile["path_pattern"] = profile["path_pattern"].replace(
                "{number:4}", "__retired__/{number:4}"
            )
    contract = raw["common"]["folder_identity_contract"]
    contract["pre_p17_profiles"] = []
    contract["pre_p17_exceptions"] = []
    path = directory / "registry.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return load_registry(path)


class PostP17ProfileTests(unittest.TestCase):
    def _corpus(self, root: pathlib.Path) -> pathlib.Path:
        stage_root = root / "docs/02.architecture"
        workspace = root / "docs/00.workspace/02.architecture"
        for base in (stage_root, workspace):
            for child in ("01.descriptions", "02.decisions"):
                (base / child).mkdir(parents=True)
        (stage_root / "README.md").write_text("# Architecture\n", encoding="utf-8")
        for child in ("01.descriptions", "02.decisions"):
            (stage_root / child / "README.md").write_text("# i\n", encoding="utf-8")
        for base, directory, artifact_id, parent in (
            (stage_root, "01.descriptions", "PROD-AD-0001", "REQ-0001"),
            (stage_root, "02.decisions", "PROD-ADR-0001", "PROD-AD-0001"),
            # The ws-* profiles declare no parent_ids.
            (workspace, "01.descriptions", "WS-AD-0001", None),
            (workspace, "02.decisions", "WS-ADR-0001", None),
        ):
            _write_document(
                base,
                directory,
                "0001-example.md",
                _post_p17_document(artifact_id, parent),
            )
        return stage_root

    def test_post_p17_registry_loads_product_and_workspace_profiles(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            registry = _post_p17_registry(root)
            corpus = architecture.load_architecture_documents(
                self._corpus(root), registry=registry
            )

        self.assertEqual(
            {"PROD-AD-0001", "PROD-ADR-0001", "WS-AD-0001", "WS-ADR-0001"},
            {document.artifact_id for document in corpus},
        )

    def test_post_p17_registry_rejects_a_legacy_identity(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            registry = _post_p17_registry(root)
            stage_root = self._corpus(root)
            # A retired identity: legacy type and unprefixed AD- id.
            legacy = _document_text("product-architecture-description", "0001")
            legacy = legacy.replace("PROD-AD-0001", "AD-0001").replace(
                "sdlc/product-architecture-description", "sdlc/architecture-description"
            )
            (stage_root / "01.descriptions/0001-example.md").write_text(
                legacy, encoding="utf-8"
            )
            with self.assertRaises(architecture.ArchitectureDocumentError):
                architecture.load_architecture_documents(stage_root, registry=registry)

    def test_post_p17_workspace_profile_takes_no_parent_ids(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            registry = _post_p17_registry(root)
            stage_root = self._corpus(root)
            decision = "docs/00.workspace/02.architecture/02.decisions/0001-example.md"
            (root / decision).write_text(
                _post_p17_document("WS-ADR-0001", "WS-AD-0001"), encoding="utf-8"
            )
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "declares no parent_ids"
            ):
                architecture.load_architecture_documents(stage_root, registry=registry)


class ArchitectureDocumentTests(unittest.TestCase):
    def test_loads_frozen_canonical_documents(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            stage_root = pathlib.Path(directory) / "docs/02.architecture"
            _write_minimal_corpus(stage_root)
            decision = _write_document(
                stage_root,
                "02.decisions",
                "0029-successor.md",
                _document_text("product-architecture-decision", "0029"),
            )
            corpus = architecture.load_architecture_documents(stage_root)

        by_id = {document.artifact_id: document for document in corpus}
        self.assertEqual(decision.name, by_id["PROD-ADR-0029"].path.name)
        self.assertIsInstance(by_id["PROD-ADR-0029"].parent_ids, tuple)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            by_id["PROD-ADR-0029"].status = "active"

    def test_a_legacy_status_fails_closed_at_load(self) -> None:
        architecture = _architecture_module()
        for profile, directory_name in (
            ("product-architecture-decision", "02.decisions"),
            ("product-architecture-description", "01.descriptions"),
        ):
            for status in ("superseded", "deprecated", "retired"):
                with self.subTest(profile=profile, status=status):
                    with tempfile.TemporaryDirectory() as directory:
                        stage_root = pathlib.Path(directory) / "docs/02.architecture"
                        _write_minimal_corpus(stage_root)
                        _write_document(
                            stage_root,
                            directory_name,
                            "0027-legacy.md",
                            _document_text(profile, "0027", status=status),
                        )
                        with self.assertRaisesRegex(
                            architecture.ArchitectureDocumentError,
                            "outside lifecycle",
                        ):
                            architecture.load_architecture_documents(stage_root)

    def test_lowercase_stable_id_fails_closed(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            stage_root = pathlib.Path(directory) / "docs/02.architecture"
            _write_minimal_corpus(stage_root)
            target = stage_root / "01.descriptions/0001-example.md"
            target.write_text(
                _document_text(
                    "product-architecture-description", "0001", artifact_id="ad-0001"
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError,
                "PROD-AD-0001|uppercase|artifact",
            ):
                architecture.load_architecture_documents(stage_root)

    def test_path_number_mismatch_fails_closed(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            stage_root = pathlib.Path(directory) / "docs/02.architecture"
            _write_minimal_corpus(stage_root)
            target = stage_root / "02.decisions/0001-example.md"
            target.write_text(
                _document_text("product-architecture-decision", "0002"),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "path|PROD-ADR-0001|mismatch"
            ):
                architecture.load_architecture_documents(stage_root)

    def test_duplicate_identity_fails_closed(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            stage_root = pathlib.Path(directory) / "docs/02.architecture"
            _write_minimal_corpus(stage_root)
            _write_document(
                stage_root,
                "02.decisions",
                "0001-duplicate.md",
                _document_text("product-architecture-decision", "0001"),
            )
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "duplicate.*PROD-ADR-0001"
            ):
                architecture.load_architecture_documents(stage_root)

    def test_symlink_non_regular_oversized_and_non_utf8_inputs_fail_closed(
        self,
    ) -> None:
        architecture = _architecture_module()
        mutations = ("symlink", "non-regular", "oversized", "non-utf8")
        for mutation in mutations:
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage_root = pathlib.Path(directory) / "docs/02.architecture"
                _write_minimal_corpus(stage_root)
                target = stage_root / "02.decisions/0001-example.md"
                if mutation == "symlink":
                    source = stage_root / "outside.md"
                    source.write_text(
                        _document_text("product-architecture-decision", "0001"),
                        encoding="utf-8",
                    )
                    target.unlink()
                    target.symlink_to(source)
                elif mutation == "non-regular":
                    target.unlink()
                    target.mkdir()
                elif mutation == "oversized":
                    target.write_bytes(b"x" * (architecture.MAX_ARCHITECTURE_BYTES + 1))
                else:
                    target.write_bytes(b"\xff\xfe\xfa")
                with self.assertRaises(architecture.ArchitectureDocumentError):
                    architecture.load_architecture_documents(stage_root)

    def test_same_inode_mutation_during_read_fails_closed(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            target = pathlib.Path(directory) / "mixed.md"
            target.write_bytes(b"a" * (70 * 1024))
            # Ensure a same-size mutation is observable on coarse timestamp filesystems.
            created = target.stat()
            architecture.os.utime(
                target,
                ns=(created.st_atime_ns, max(0, created.st_mtime_ns - 10_000_000_000)),
            )
            initial = target.stat()
            real_read = architecture.os.read
            mutated = False

            def mutate_after_first_chunk(descriptor: int, count: int) -> bytes:
                nonlocal mutated
                chunk = real_read(descriptor, count)
                if chunk and not mutated:
                    with target.open("r+b") as stream:
                        stream.seek(64 * 1024)
                        stream.write(b"b" * (6 * 1024))
                        stream.flush()
                        architecture.os.fsync(stream.fileno())
                    mutated = True
                return chunk

            with (
                mock.patch.object(
                    architecture.os,
                    "read",
                    side_effect=mutate_after_first_chunk,
                ),
                self.assertRaisesRegex(
                    architecture.ArchitectureDocumentError,
                    "changed|read",
                ),
            ):
                architecture._read_regular_utf8(target)

            final = target.stat()
            self.assertTrue(mutated)
            self.assertEqual(
                (initial.st_dev, initial.st_ino, initial.st_size),
                (final.st_dev, final.st_ino, final.st_size),
            )

    def test_a_lineage_key_fails_closed_at_load(self) -> None:
        architecture = _architecture_module()
        for keys in ({"supersedes": ("ADR-0026",)}, {"superseded_by": "PROD-ADR-0008"}):
            with self.subTest(keys=keys):
                with tempfile.TemporaryDirectory() as directory:
                    stage_root = pathlib.Path(directory) / "docs/02.architecture"
                    _write_minimal_corpus(stage_root)
                    _write_document(
                        stage_root,
                        "02.decisions",
                        "0027-lineage.md",
                        _document_text("product-architecture-decision", "0027", **keys),
                    )
                    with self.assertRaisesRegex(
                        architecture.ArchitectureDocumentError,
                        "no supersedes or superseded_by",
                    ):
                        architecture.load_architecture_documents(stage_root)

    def test_metadata_cli_rejects_a_legacy_architecture_status(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            stage_root = pathlib.Path(directory) / "docs/02.architecture"
            _write_minimal_corpus(stage_root)
            _write_document(
                stage_root,
                "02.decisions",
                "0027-predecessor.md",
                _document_text(
                    "product-architecture-decision",
                    "0027",
                    status="superseded",
                ),
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/validation/check-document-metadata.py"),
                    "--root",
                    directory,
                    "--registry",
                    str(ROOT / "docs/99.templates/registry.json"),
                    "--mode",
                    "report",
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=False,
                env=_child_env(),
            )

        self.assertEqual(2, result.returncode, result.stdout + result.stderr)
        self.assertNotIn("Error in sitecustomize", result.stderr)
        self.assertIn("configuration-error:", result.stderr)
        self.assertIn("status is outside lifecycle", result.stderr)

    def test_restored_requirements_root_is_forbidden(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            stage_root = pathlib.Path(directory) / "docs/02.architecture"
            _write_minimal_corpus(stage_root)
            stage_root.joinpath("requirements").mkdir()
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "requirements"
            ):
                architecture.load_architecture_documents(stage_root)

    def test_a_claude_shim_needs_its_folder_guide(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            stage_root = pathlib.Path(directory) / "docs/02.architecture"
            _write_minimal_corpus(stage_root)
            stage_root.joinpath("CLAUDE.md").write_text("@AGENTS.md\n")
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "requires AGENTS.md"
            ):
                architecture.load_architecture_documents(stage_root)
            stage_root.joinpath("AGENTS.md").write_text("# Guide\n")
            self.assertTrue(architecture.load_architecture_documents(stage_root))
            (stage_root / "assets/diagrams").mkdir(parents=True)
            self.assertTrue(architecture.load_architecture_documents(stage_root))
            (stage_root / "images").mkdir()
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "images"
            ):
                architecture.load_architecture_documents(stage_root)


if __name__ == "__main__":
    unittest.main()
