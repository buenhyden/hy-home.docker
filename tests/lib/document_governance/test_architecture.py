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
    """Environment for a CLI this test spawns itself."""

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
    description = profile_id == "ws-architecture-description"
    prefix = "WS-AD" if description else "WS-ADR"
    doc_type = (
        "governance/workspace-architecture-description"
        if description
        else "governance/workspace-architecture-decision"
    )
    artifact_id = artifact_id or f"{prefix}-{number}"
    status = status or ("approved" if description else "accepted")
    parent_block = (
        "parent_ids:\n" + "".join(f"  - {item}\n" for item in parent_ids)
        if parent_ids is not None
        else ""
    )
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
type: {doc_type}
status: {status}
owner: "@buenhyden"
updated: 2026-08-22
artifact_id: {artifact_id}
{parent_block}created: 2026-08-22
{lineage_lines}---

# Fixture {artifact_id}

Bounded fixture body.
"""


def _write_document(
    arch_root: pathlib.Path,
    directory: str,
    name: str,
    text: str,
) -> pathlib.Path:
    target = arch_root / directory / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def _write_minimal_corpus(arch_root: pathlib.Path) -> None:
    arch_root.mkdir(parents=True, exist_ok=True)
    for directory in ("01.descriptions", "02.decisions"):
        (arch_root / directory).mkdir(exist_ok=True)
    _write_document(
        arch_root,
        "01.descriptions",
        "0001-example.md",
        _document_text("ws-architecture-description", "0001"),
    )
    _write_document(
        arch_root,
        "02.decisions",
        "0001-example.md",
        _document_text("ws-architecture-decision", "0001"),
    )


class PostP17ProfileTests(unittest.TestCase):
    def _corpus(self, root: pathlib.Path) -> pathlib.Path:
        workspace = root / "docs/00.workspace/02.architecture"
        _write_minimal_corpus(workspace)
        return workspace

    def test_workspace_profiles_load_without_stage_02(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            corpus = architecture.load_architecture_documents(self._corpus(root))

        self.assertEqual(
            {"WS-AD-0001", "WS-ADR-0001"},
            {document.artifact_id for document in corpus},
        )

    def test_retired_stage_02_directory_is_rejected(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            workspace = self._corpus(root)
            (root / "docs/02.architecture").mkdir(parents=True)
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError,
                "retired Stage 02 directory",
            ):
                architecture.load_architecture_documents(workspace)

    def test_workspace_profile_rejects_legacy_identity_and_parent_ids(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            workspace = self._corpus(root)
            legacy = _document_text("ws-architecture-description", "0001")
            legacy = legacy.replace("WS-AD-0001", "AD-0001").replace(
                "governance/workspace-architecture-description",
                "sdlc/architecture-description",
            )
            (workspace / "01.descriptions/0001-example.md").write_text(
                legacy, encoding="utf-8"
            )
            with self.assertRaises(architecture.ArchitectureDocumentError):
                architecture.load_architecture_documents(workspace)

        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            workspace = self._corpus(root)
            (workspace / "02.decisions/0001-example.md").write_text(
                _document_text(
                    "ws-architecture-decision",
                    "0001",
                    parent_ids=("WS-AD-0001",),
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "declares no parent_ids"
            ):
                architecture.load_architecture_documents(workspace)


class ArchitectureDocumentTests(unittest.TestCase):
    def test_loads_frozen_canonical_documents(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            arch_root = pathlib.Path(directory) / "docs/00.workspace/02.architecture"
            _write_minimal_corpus(arch_root)
            decision = _write_document(
                arch_root,
                "02.decisions",
                "0029-successor.md",
                _document_text("ws-architecture-decision", "0029"),
            )
            corpus = architecture.load_architecture_documents(arch_root)

        by_id = {document.artifact_id: document for document in corpus}
        self.assertEqual(decision.name, by_id["WS-ADR-0029"].path.name)
        self.assertIsInstance(by_id["WS-ADR-0029"].parent_ids, tuple)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            by_id["WS-ADR-0029"].status = "active"

    def test_a_legacy_status_fails_closed_at_load(self) -> None:
        architecture = _architecture_module()
        for profile, directory_name in (
            ("ws-architecture-decision", "02.decisions"),
            ("ws-architecture-description", "01.descriptions"),
        ):
            for status in ("superseded", "deprecated", "retired"):
                with self.subTest(profile=profile, status=status):
                    with tempfile.TemporaryDirectory() as directory:
                        arch_root = (
                            pathlib.Path(directory)
                            / "docs/00.workspace/02.architecture"
                        )
                        _write_minimal_corpus(arch_root)
                        _write_document(
                            arch_root,
                            directory_name,
                            "0027-legacy.md",
                            _document_text(profile, "0027", status=status),
                        )
                        with self.assertRaisesRegex(
                            architecture.ArchitectureDocumentError,
                            "outside lifecycle",
                        ):
                            architecture.load_architecture_documents(arch_root)

    def test_lowercase_stable_id_fails_closed(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            arch_root = pathlib.Path(directory) / "docs/00.workspace/02.architecture"
            _write_minimal_corpus(arch_root)
            target = arch_root / "01.descriptions/0001-example.md"
            target.write_text(
                _document_text(
                    "ws-architecture-description", "0001", artifact_id="ad-0001"
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError,
                "WS-AD-0001|uppercase|artifact",
            ):
                architecture.load_architecture_documents(arch_root)

    def test_path_number_mismatch_fails_closed(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            arch_root = pathlib.Path(directory) / "docs/00.workspace/02.architecture"
            _write_minimal_corpus(arch_root)
            target = arch_root / "02.decisions/0001-example.md"
            target.write_text(
                _document_text("ws-architecture-decision", "0002"),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "path|WS-ADR-0001|mismatch"
            ):
                architecture.load_architecture_documents(arch_root)

    def test_duplicate_identity_fails_closed(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            arch_root = pathlib.Path(directory) / "docs/00.workspace/02.architecture"
            _write_minimal_corpus(arch_root)
            _write_document(
                arch_root,
                "02.decisions",
                "0001-duplicate.md",
                _document_text("ws-architecture-decision", "0001"),
            )
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "duplicate.*WS-ADR-0001"
            ):
                architecture.load_architecture_documents(arch_root)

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
                arch_root = (
                    pathlib.Path(directory) / "docs/00.workspace/02.architecture"
                )
                _write_minimal_corpus(arch_root)
                target = arch_root / "02.decisions/0001-example.md"
                if mutation == "symlink":
                    source = arch_root / "outside.md"
                    source.write_text(
                        _document_text("ws-architecture-decision", "0001"),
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
                    architecture.load_architecture_documents(arch_root)

    def test_same_inode_mutation_during_read_fails_closed(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            target = pathlib.Path(directory) / "mixed.md"
            target.write_bytes(b"a" * (70 * 1024))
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
        for keys in ({"supersedes": ("ADR-0026",)}, {"superseded_by": "WS-ADR-0008"}):
            with self.subTest(keys=keys):
                with tempfile.TemporaryDirectory() as directory:
                    arch_root = (
                        pathlib.Path(directory) / "docs/00.workspace/02.architecture"
                    )
                    _write_minimal_corpus(arch_root)
                    _write_document(
                        arch_root,
                        "02.decisions",
                        "0027-lineage.md",
                        _document_text("ws-architecture-decision", "0027", **keys),
                    )
                    with self.assertRaisesRegex(
                        architecture.ArchitectureDocumentError,
                        "no supersedes or superseded_by",
                    ):
                        architecture.load_architecture_documents(arch_root)

    def test_metadata_cli_rejects_a_legacy_architecture_status(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            arch_root = pathlib.Path(directory) / "docs/00.workspace/02.architecture"
            _write_minimal_corpus(arch_root)
            _write_document(
                arch_root,
                "02.decisions",
                "0027-predecessor.md",
                _document_text(
                    "ws-architecture-decision",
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

    def test_unregistered_workspace_architecture_entry_is_rejected(self) -> None:
        architecture = _architecture_module()
        with tempfile.TemporaryDirectory() as directory:
            arch_root = pathlib.Path(directory) / "docs/00.workspace/02.architecture"
            _write_minimal_corpus(arch_root)
            (arch_root / "03.diagrams").mkdir()
            self.assertTrue(architecture.load_architecture_documents(arch_root))
            (arch_root / "images").mkdir()
            with self.assertRaisesRegex(
                architecture.ArchitectureDocumentError, "images"
            ):
                architecture.load_architecture_documents(arch_root)


if __name__ == "__main__":
    unittest.main()
