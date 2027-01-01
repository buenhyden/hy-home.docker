from __future__ import annotations

import ast
import dataclasses
import hashlib
import importlib.util
import io
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import ClassVar
from unittest import mock

from tests.lib.document_governance._recorded import (
    recorded_registry,
    recorded_registry_document,
)

ROOT = pathlib.Path(__file__).resolve().parents[3]
CLI = ROOT / "scripts/validation/check-document-links.py"
METADATA_CLI = ROOT / "scripts/validation/check-document-metadata.py"
LIFECYCLE_CLI = ROOT / "scripts/validation/check-document-corpus-lifecycle.py"
LIFECYCLE_CONTRACT = ROOT / "scripts/lib/document_governance/lifecycle/contract.py"
SCRIPT_MANIFEST_CLI = ROOT / "scripts/validation/check-script-manifest.py"


def track_repository(root: pathlib.Path) -> None:
    """Index a fixture tree so the selection can read it as tracked content."""

    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)


def load_metadata_cli():
    spec = importlib.util.spec_from_file_location(
        "task10_document_metadata", METADATA_CLI
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("metadata validator unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_script_manifest_cli():
    spec = importlib.util.spec_from_file_location(
        "task10_script_manifest", SCRIPT_MANIFEST_CLI
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("script manifest validator unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class DeclaredHistoricalLinkTests(unittest.TestCase):
    def setUp(self) -> None:
        from scripts.lib.document_governance import links

        self.links = links
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.source = self.root / (
            "docs/90.references/01.research/0001-fixture/m0001-source.md"
        )
        self.target = self.source.parent / "m0002-target.md"
        self.source.parent.mkdir(parents=True)
        self.git("init", "-q")
        self.git("config", "user.name", "Historical Link Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("branch", "-m", "main")

    def git(self, *arguments: str) -> str:
        return subprocess.run(
            ["git", *arguments],
            cwd=self.root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def capture(
        self,
        *,
        fragment="old-anchor",
        adjacent=False,
        target=True,
        target_symlink=False,
        newline="\n",
        identity="RES-0001-m0001",
        target_body="# Old Anchor\n",
        reference=False,
    ):
        from scripts.lib.agent_governance.agent_governance_contract import (
            HISTORICAL_TABLE_MARKER,
        )

        destination = os.path.relpath(self.target, self.source.parent)
        if fragment:
            destination += "#" + fragment
        citation = "[Retired][evidence]" if reference else f"[Retired]({destination})"
        source_text = (
            "---\ntitle: Fixture\ntype: reference/research\nstatus: published\n"
            f"artifact_id: {identity}\n---\n\n# Source\n\n## Sources\n\n"
            f"> {HISTORICAL_TABLE_MARKER}\n"
            "> | Source | Observation |\n> | --- | --- |\n"
            f"> | {citation} | Dated evidence |\n"
            + (f"\n[Current]({destination.split('#')[0]})\n" if adjacent else "")
            + (f"\n[evidence]: {destination}\n" if reference else "")
        )
        self.source.write_bytes(source_text.replace("\n", newline).encode("utf-8"))
        if target:
            self.target.parent.mkdir(parents=True, exist_ok=True)
            if target_symlink:
                self.target.symlink_to("untracked.md")
            else:
                self.target.write_text(target_body)
        self.git("add", "-A")
        self.git("commit", "-qm", "capture")
        self.git("checkout", "-qb", "feature")
        if target:
            self.target.unlink()
            self.git("add", "-A")
            self.git("commit", "-qm", "retire target")

    def findings(self):
        graph = self.links.build_document_graph([self.source], repo_root=self.root)
        return self.links.check_alignment(graph)

    def test_declared_history_recovers_original_target_and_anchor(self):
        self.capture()
        self.assertEqual([], self.findings())

    def test_original_reference_style_history_remains_recoverable(self):
        self.capture(reference=True)
        self.assertEqual([], self.findings())

    def test_changed_reference_definition_cannot_redirect_historical_row(self):
        alternate = self.source.parent / "m0003-alternate.md"
        alternate.write_text("# Old Anchor\n")
        self.capture(reference=True)
        alternate.unlink()
        self.git("add", "docs")
        self.git("commit", "-qm", "retire alternate target")
        original_row = next(
            line
            for line in self.source.read_bytes().splitlines(keepends=True)
            if b"[Retired][evidence]" in line
        )
        self.source.write_text(
            self.source.read_text().replace(
                self.target.name + "#old-anchor", alternate.name + "#old-anchor"
            )
        )
        self.assertIn(original_row, self.source.read_bytes().splitlines(keepends=True))
        self.assertEqual(
            ["historical-evidence-source-invalid"],
            [item.code for item in self.findings()],
        )

    def assert_target_body_unread(self, *, fragment="old-anchor", expected):
        from scripts.lib.document_governance import git_provenance

        self.capture(fragment=fragment)
        target_oid = self.git(
            "rev-parse", "main:" + self.target.relative_to(self.root).as_posix()
        )
        original = git_provenance._run_git
        commands = []

        def observe(root, arguments, **kwargs):
            commands.append(tuple(arguments))
            return original(root, arguments, **kwargs)

        with mock.patch.object(git_provenance, "_run_git", side_effect=observe):
            self.assertEqual(expected, [item.code for item in self.findings()])
        self.assertNotIn(("cat-file", "blob", target_oid), commands)

    def test_unregistered_markdown_anchor_body_is_not_read(self):
        self.target = self.source.parent / "unknown.md"
        self.assert_target_body_unread(
            expected=["historical-evidence-target-unadmitted"]
        )

    def test_unsupported_markdown_anchor_body_is_not_read(self):
        self.target = self.root / "docs/unmanaged/notes.md"
        self.assertEqual(
            "unsupported", self.links.classify_path(self.target.relative_to(self.root))
        )
        self.assert_target_body_unread(
            expected=["historical-evidence-target-unadmitted"]
        )

    def test_private_markdown_anchor_body_is_not_read(self):
        self.target = self.root / "secrets/private.md"
        self.assert_target_body_unread(
            expected=["historical-evidence-target-unadmitted"]
        )

    def test_non_markdown_existence_never_reads_target_body(self):
        self.target = self.root / "scripts/helper.py"
        self.assert_target_body_unread(fragment=None, expected=[])

    def test_a_stage_98_anchor_is_no_longer_admitted(self):
        # Stage 98 holds no records and no archive profile classifies one.
        self.target = self.root / "docs/98.archive/completed/fixture.md"
        self.assert_target_body_unread(
            expected=["historical-evidence-target-unadmitted"]
        )

    def test_original_crlf_is_preserved_and_normalization_is_rejected(self):
        self.capture(newline="\r\n")
        self.assertEqual([], self.findings())
        self.source.write_bytes(self.source.read_bytes().replace(b"\r\n", b"\n"))
        failures = self.findings()
        self.assertEqual(
            ["historical-evidence-source-invalid"], [item.code for item in failures]
        )
        self.assertTrue(all(item.severity == "error" for item in failures))

    def test_missing_main_and_unsafe_blame_source_remain_failures(self):
        from scripts.lib.document_governance import git_provenance

        self.capture()
        original = git_provenance._run_git

        def unsafe_source(root, arguments, **kwargs):
            result = original(root, arguments, **kwargs)
            if arguments[0] == "blame":
                result.stdout = re.sub(
                    rb"(?m)^filename .*", b"filename ../../outside.md", result.stdout
                )
            return result

        with mock.patch.object(git_provenance, "_run_git", side_effect=unsafe_source):
            self.assertIn(
                "historical-evidence-source-invalid",
                {item.code for item in self.findings()},
            )
        self.git("branch", "-m", "main", "untrusted-baseline")
        self.assertIn(
            "historical-evidence-source-invalid",
            {item.code for item in self.findings()},
        )

    def test_historical_source_identity_cannot_be_replaced(self):
        self.capture(identity="RES-0001-m0002")
        self.source.write_text(
            self.source.read_text().replace("RES-0001-m0002", "RES-0001-m0001")
        )
        self.assertIn(
            "historical-evidence-source-invalid",
            {item.code for item in self.findings()},
        )

    def test_oversized_historical_target_is_not_admitted(self):
        self.capture(target_body="# Old Anchor\n" + "x" * 5000)
        with mock.patch.object(self.links, "_MAX_ANCHOR_BYTES", 4096):
            self.assertIn(
                "historical-evidence-target-invalid",
                {item.code for item in self.findings()},
            )

    def test_adjacent_current_link_and_tampered_history_remain_failures(self):
        self.capture(adjacent=True)
        self.assertEqual(
            ["missing-link-target"], [item.code for item in self.findings()]
        )
        self.source.write_text(self.source.read_text().replace("Retired", "Altered"))
        self.assertIn(
            "historical-evidence-source-invalid",
            {item.code for item in self.findings()},
        )

    def test_missing_historical_target_and_anchor_are_not_resolved(self):
        self.capture(fragment="absent", target=False)
        self.assertIn(
            "historical-evidence-target-missing",
            {item.code for item in self.findings()},
        )
        self.target.write_text("# Other Heading\n")
        self.git("add", "docs")
        self.git("commit", "-qm", "different target")
        self.target.unlink()
        self.git("add", "docs")
        self.git("commit", "-qm", "retire different target")
        self.assertIn(
            "historical-evidence-target-missing",
            {item.code for item in self.findings()},
        )

    def test_history_reset_names_the_unprovable_target(self):
        # After the P17 reset every row blames to the parentless root, where a
        # retired target is absent: the finding says the history is
        # unavailable, and the row still fails.
        self.capture()
        self.git("checkout", "-q", "--orphan", "reset")
        self.git("commit", "-qm", "reset")
        self.git("branch", "-f", "main", "reset")
        findings = self.findings()
        self.assertEqual(
            ["historical-evidence-target-missing"],
            [item.code for item in findings],
        )
        self.assertIn("parentless root", findings[0].message)

    def test_a_graft_does_not_make_a_row_look_reset(self):
        # A replace graft hides the capture commit's parent; the finding still
        # names no parentless root, because the commit object has a parent.
        self.git("commit", "-q", "--allow-empty", "-m", "before")
        self.capture(target=False)
        self.git("replace", "--graft", "main")
        findings = self.findings()
        self.assertEqual(
            ["historical-evidence-target-missing"],
            [item.code for item in findings],
        )
        self.assertNotIn("parentless root", findings[0].message)

    def test_missing_historical_anchor_is_not_resolved(self):
        self.capture(fragment="absent")
        self.assertIn(
            "historical-evidence-anchor-missing",
            {item.code for item in self.findings()},
        )

    def test_unmerged_historical_row_cannot_authorize_recovery(self):
        self.capture()
        self.target.write_text("# Old Anchor\n")
        self.source.write_text(self.source.read_text().replace("Retired", "New row"))
        self.git("add", "docs")
        self.git("commit", "-qm", "feature evidence")
        self.target.unlink()
        self.git("add", "docs")
        self.git("commit", "-qm", "feature retirement")
        self.assertIn(
            "historical-evidence-source-invalid",
            {item.code for item in self.findings()},
        )

    def test_current_or_historical_identity_change_is_not_admitted(self):
        self.capture()
        text = self.source.read_text()
        for changed in (
            text.replace("published", "draft"),
            text.replace("RES-0001-m0001", "RES-0001-m0002"),
            text.replace("reference/research", "guide"),
        ):
            with self.subTest(changed=changed):
                self.source.write_text(changed)
                self.assertIn(
                    "missing-link-target", {item.code for item in self.findings()}
                )

    def test_historical_symlink_target_is_not_regular_evidence(self):
        self.capture(target_symlink=True)
        self.assertIn(
            "historical-evidence-target-missing",
            {item.code for item in self.findings()},
        )

    def test_current_source_swap_and_ancestor_symlink_reject_proof(self):
        self.capture()
        graph = self.links.build_document_graph([self.source], repo_root=self.root)
        original = self.source.read_bytes()
        self.source.unlink()
        outside = self.root / "outside.md"
        outside.write_bytes(original)
        self.source.symlink_to(outside)
        self.assertIn(
            "historical-evidence-source-invalid",
            {item.code for item in self.links.check_alignment(graph)},
        )
        self.source.unlink()
        self.source.write_bytes(original)
        moved = self.root / "moved"
        self.source.parent.rename(moved)
        self.source.parent.symlink_to(moved, target_is_directory=True)
        self.assertIn(
            "link-target-symlink-ancestor",
            {item.code for item in self.links.check_alignment(graph)},
        )

    def test_marker_inside_fence_or_comment_is_not_admitted(self):
        self.capture()
        original = self.source.read_text()
        for text in (
            original.replace("> <!-- Historical", "> ```text\n> <!-- Historical")
            + "> ```\n",
            original.replace("> <!-- Historical", "<!-- surrounding\n> <!-- Historical")
            + "-->\n",
            original.replace("## Sources", "## Current Guidance"),
        ):
            with self.subTest(text=text):
                self.assertEqual(
                    frozenset(), self.links._declared_historical_rows(text)
                )

    def test_malformed_marker_or_table_retains_current_link_validation(self):
        self.capture()
        original = self.source.read_text()
        for text in (
            original.replace("Historical evidence table", "Historical table"),
            original.replace("| --- | --- |", "| --- |"),
            original.replace("> | [Retired]", ">\n> A new paragraph.\n> | [Retired]"),
        ):
            with self.subTest(text=text):
                self.source.write_text(text)
                self.assertIn(
                    "missing-link-target", {item.code for item in self.findings()}
                )


class SharedDocumentGovernanceTests(unittest.TestCase):
    def test_authored_adapter_parent_symlink_is_reported_without_body_read(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import build_document_graph

        spec = importlib.util.spec_from_file_location("agent_home_safe_links", CLI)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with (
            tempfile.TemporaryDirectory() as directory,
            tempfile.TemporaryDirectory() as external,
        ):
            root = pathlib.Path(directory)
            outside = pathlib.Path(external)
            (outside / "provider.md").write_text("private fixture sentinel\n")
            for provider in (".claude", ".codex"):
                (root / provider).symlink_to(outside, target_is_directory=True)
            track_repository(root)
            with mock.patch.object(
                pathlib.Path,
                "read_text",
                side_effect=AssertionError("unbounded source body read"),
            ):
                paths = module._paths(root)
                graph = build_document_graph(paths, repo_root=root)
            self.assertEqual(2, len(graph.input_findings))
            self.assertEqual(
                {"document-symlink-ancestor"},
                {finding.code for finding in graph.input_findings},
            )

    def test_hidden_governance_and_stage98_links_are_checked(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        spec = importlib.util.spec_from_file_location("agent_home_links", CLI)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            bodies = {
                ".agents/README.md": "# Home\n",
                ".agents/governance/bootstrap.md": "[Home](.agents/README.md)\n[Old](docs/00.agent-governance/README.md)\n",
                "docs/98.archive/superseded/02.architecture/decisions/0029-old.md": "[Historical](docs/00.agent-governance/README.md)\n",
            }
            for relative, body in bodies.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body)
            track_repository(root)
            paths = module._paths(root)
            self.assertEqual(
                set(bodies), {path.relative_to(root).as_posix() for path in paths}
            )
            findings = check_alignment(build_document_graph(paths, repo_root=root))
            self.assertEqual(
                [
                    ".agents/governance/bootstrap.md:2",
                    "docs/98.archive/superseded/02.architecture/decisions/0029-old.md:1",
                ],
                sorted(finding.path for finding in findings),
            )

    def test_exited_git_process_requires_complete_successful_drains(self) -> None:
        from scripts.lib.document_governance import git_provenance

        class DeferredDrain:
            def __init__(self, *, target, args=(), daemon=True):
                self.target, self.args = target, args

            def start(self):
                pass

            def join(self, timeout=None):
                self.target(*self.args)

            def is_alive(self):
                return False

        class BrokenStream(io.BytesIO):
            def read(self, size=-1):
                raise OSError("drain failed")

        for channel in ("stdout", "stderr"):
            for case in ("overflow", "error", "exact"):
                with self.subTest(channel=channel, case=case):
                    streams = {"stdout": io.BytesIO(), "stderr": io.BytesIO()}
                    streams[channel] = (
                        BrokenStream()
                        if case == "error"
                        else io.BytesIO(
                            b"x"
                            * (git_provenance._GIT_OUTPUT_BYTES + (case == "overflow"))
                        )
                    )
                    process = mock.Mock(**streams, stdin=None, returncode=0)
                    process.poll.return_value = 0
                    with (
                        mock.patch.object(
                            git_provenance.subprocess, "Popen", return_value=process
                        ),
                        mock.patch.object(
                            git_provenance.threading, "Thread", DeferredDrain
                        ),
                    ):
                        result = git_provenance._run_git(
                            ROOT, ["cat-file", "blob", "object"]
                        )
                    if case == "exact":
                        self.assertEqual(result.returncode, 0)
                        self.assertEqual(
                            len(getattr(result, channel)),
                            git_provenance._GIT_OUTPUT_BYTES,
                        )
                    else:
                        self.assertNotEqual(result.returncode, 0)
                        self.assertEqual(result.stdout, b"")

    def test_historical_document_requires_exact_regular_blob_recovery(self) -> None:
        from scripts.lib.document_governance.git_provenance import HistoricalDocument

        with tempfile.TemporaryDirectory() as directory:
            repo = pathlib.Path(directory)
            for arguments in (
                ("init", "-q", "-b", "main"),
                ("config", "user.name", "Links Fixture"),
                ("config", "user.email", "links@example.invalid"),
            ):
                subprocess.run(["git", "-C", str(repo), *arguments], check=True)
            support = repo / "docs/99.templates/support/README.md"
            support.parent.mkdir(parents=True)
            support.write_text("# Support\n", encoding="utf-8")
            (repo / "README.md").write_text("# Root\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "commit", "-qm", "base"], check=True
            )
            commit = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            document = HistoricalDocument(
                repo, commit, "docs/99.templates/support/README.md"
            )
            self.assertIn("#", document.read_text())
            for invalid_commit, invalid_path in (
                ("HEAD", "README.md"),
                (None, "README.md"),
                (commit, "../README.md"),
                (commit, "docs"),
                (commit, "missing.md"),
            ):
                with self.subTest(commit=invalid_commit, path=invalid_path):
                    with self.assertRaises(ValueError):
                        HistoricalDocument(
                            repo, invalid_commit, invalid_path
                        ).read_text()

    def test_graph_reads_large_task_evidence_and_keeps_a_finite_byte_limit(
        self,
    ) -> None:
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "source.md"
            target = root / "task.md"
            source.write_text(
                "# Source\n[Evidence](task.md#evidence)\n", encoding="utf-8"
            )
            target.write_text(
                "# Evidence\n" + ("bounded evidence\n" * 140_000), encoding="utf-8"
            )
            graph = links.build_document_graph((source, target), repo_root=root)
            self.assertEqual((), graph.input_findings)
            self.assertEqual(2, len(graph.nodes))
            target.write_text("x" * (4 * 1024 * 1024 + 1), encoding="utf-8")
            oversized = links.build_document_graph((target,), repo_root=root)
            self.assertEqual((), oversized.nodes)
            self.assertEqual("document-too-large", oversized.input_findings[0].code)

    def test_frontmatter_record_is_frozen_and_rejects_duplicate_keys(self) -> None:
        from scripts.lib.document_governance.frontmatter import (
            FrontmatterError,
            FrontmatterRecord,
            read_frontmatter,
        )

        self.assertTrue(dataclasses.is_dataclass(FrontmatterRecord))
        self.assertTrue(FrontmatterRecord.__dataclass_params__.frozen)
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / "record.md"
            path.write_text("---\nstatus: active\nstatus: draft\n---\n# Body\n")
            with self.assertRaises(FrontmatterError) as raised:
                read_frontmatter(path)
        self.assertEqual("duplicate-key", raised.exception.code)

    def test_frontmatter_record_metadata_is_deeply_immutable_and_copy_isolated(
        self,
    ) -> None:
        from scripts.lib.document_governance.frontmatter import (
            read_frontmatter,
            read_frontmatter_values,
        )

        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / "record.md"
            path.write_text(
                "---\nlabels: [one, two]\nnested:\n  key: value\n---\n# Body\n",
                encoding="utf-8",
            )
            record = read_frontmatter(path)
            first = read_frontmatter_values(path)
            first["labels"].append("changed")
            second = read_frontmatter_values(path)
        with self.assertRaises(TypeError):
            record.metadata["new"] = "value"
        self.assertEqual(("one", "two"), record.metadata["labels"])
        self.assertEqual(["one", "two"], second["labels"])

    def test_frontmatter_rejects_cyclic_aliases_during_deep_freeze(self) -> None:
        from scripts.lib.document_governance.frontmatter import (
            FrontmatterError,
            frontmatter_record_from_text,
        )

        source = "---\ncycle: &cycle\n  - *cycle\n---\n# Body\n"
        with self.assertRaises(FrontmatterError) as raised:
            frontmatter_record_from_text(pathlib.Path("cycle.md"), source)
        self.assertEqual("cyclic-value", raised.exception.code)

    def test_metadata_cli_uses_the_shared_frontmatter_parser(self) -> None:
        from scripts.lib.document_governance import frontmatter

        metadata = load_metadata_cli()
        self.assertIs(frontmatter.read_frontmatter_values, metadata.parse_frontmatter)
        self.assertIs(
            frontmatter.parse_frontmatter_text, metadata._parse_frontmatter_text
        )

    def test_git_provenance_is_frozen_and_proves_regular_blob(self) -> None:
        from scripts.lib.document_governance.git_provenance import (
            Provenance,
            resolve_git_provenance,
        )

        self.assertTrue(dataclasses.is_dataclass(Provenance))
        self.assertTrue(Provenance.__dataclass_params__.frozen)
        proven = resolve_git_provenance(
            pathlib.PurePosixPath("README.md"), "HEAD", repo_root=ROOT
        )
        self.assertTrue(proven.is_regular_blob)
        self.assertEqual("blob", proven.object_type)
        missing = resolve_git_provenance(
            pathlib.PurePosixPath("docs/does-not-exist.md"), "HEAD", repo_root=ROOT
        )
        self.assertFalse(missing.exists)
        self.assertFalse(missing.is_regular_blob)

    def test_git_provenance_rejects_nul_tree_and_missing_objects(self) -> None:
        from scripts.lib.document_governance import git_provenance
        from scripts.lib.document_governance.git_provenance import (
            resolve_git_provenance,
        )

        nul = resolve_git_provenance("README.md\x00other", "HEAD", repo_root=ROOT)
        nul_commit = resolve_git_provenance(
            "README.md", "HEAD\x00other", repo_root=ROOT
        )
        tree = resolve_git_provenance("docs", "HEAD", repo_root=ROOT)
        missing_object = resolve_git_provenance("README.md", "f" * 40, repo_root=ROOT)
        self.assertFalse(nul.exists)
        self.assertFalse(nul_commit.exists)
        self.assertFalse(tree.is_regular_blob)
        self.assertFalse(missing_object.exists)

        completed = subprocess.CompletedProcess
        responses = iter(
            (
                completed([], 0, stdout=("a" * 40 + "\n").encode(), stderr=b""),
                completed(
                    [],
                    0,
                    stdout=(f"100644 blob {'b' * 40}\tREADME.md\0").encode(),
                    stderr=b"",
                ),
                completed([], 1, stdout=b"", stderr=b"missing"),
            )
        )
        with mock.patch.object(
            git_provenance, "_run_git", side_effect=lambda *_: next(responses)
        ):
            missing_blob = resolve_git_provenance("README.md", "HEAD", repo_root=ROOT)
        self.assertTrue(missing_blob.exists)
        self.assertFalse(missing_blob.is_regular_blob)

    def test_git_provenance_rejects_ambiguous_ls_tree_records(self) -> None:
        from scripts.lib.document_governance import git_provenance

        completed = subprocess.CompletedProcess
        row = f"100644 blob {'b' * 40}\tREADME.md\0".encode()
        responses = iter(
            (
                completed([], 0, stdout=("a" * 40 + "\n").encode(), stderr=b""),
                completed([], 0, stdout=row + row, stderr=b""),
            )
        )
        with mock.patch.object(
            git_provenance, "_run_git", side_effect=lambda *_: next(responses)
        ):
            provenance = git_provenance.resolve_git_provenance(
                "README.md", "HEAD", repo_root=ROOT
            )
        self.assertFalse(provenance.exists)
        self.assertFalse(provenance.is_regular_blob)

    def test_lifecycle_imports_shared_governance_instead_of_metadata_cli(self) -> None:
        entrypoint_source = LIFECYCLE_CLI.read_text()
        contract_source = LIFECYCLE_CONTRACT.read_text()
        tree = ast.parse(f"{entrypoint_source}\n{contract_source}")
        imported = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
            for alias in node.names
        }
        self.assertNotIn("check-document-metadata", imported)
        self.assertNotIn("check_document_metadata", imported)
        self.assertNotIn("_load_metadata_module", entrypoint_source)
        self.assertNotIn("_load_metadata_module", contract_source)
        self.assertIn("metadata_contract", contract_source)

    def test_manifest_yaml_evidence_requires_an_exact_typed_entry(self) -> None:
        checker = load_script_manifest_cli()
        target = "scripts/example.py"
        self.assertTrue(
            checker._reference_proves_use(
                ".pre-commit-config.yaml",
                "entry: python3 scripts/example.py --check\n",
                target,
                is_test=False,
            )
        )
        for invalid in (
            "# entry: python3 scripts/example.py --check\n",
            "entry: python3 scripts/example.py-extra --check\n",
        ):
            self.assertFalse(
                checker._reference_proves_use(
                    ".pre-commit-config.yaml", invalid, target, is_test=False
                )
            )

    def test_manifest_yaml_cycle_is_an_explicit_finding(self) -> None:
        checker = load_script_manifest_cli()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / ".pre-commit-config.yaml").write_text(
                "entry: &loop\n  - *loop\n", encoding="utf-8"
            )
            codes = {
                finding.code
                for finding in checker._semantic_findings(
                    root,
                    {
                        "files": [
                            {
                                "path": "scripts/example.py",
                                "consumers": [".pre-commit-config.yaml"],
                                "tests": [],
                            }
                        ]
                    },
                )
            }
        self.assertIn("consumers-invalid", codes)


class IgnoredLinkTargetTests(unittest.TestCase):
    """A tracked document may not link into a path Git ignores.

    The link checker resolves a target against the filesystem, so an ignored
    directory that exists on the contributor's disk satisfies it while a fresh
    CI checkout has nothing there. That gap is not hypothetical: untracking
    `graphify-out/` left seventeen tracked research modules linking to a report
    that only existed locally, and the local run reported zero failures while
    the hosted run failed. Resolving against Git rather than the disk is what
    closes it.
    """

    LINK = re.compile(r"\]\(\s*(?P<target>[^)\s]+)")

    @staticmethod
    def _tracked_markdown() -> tuple[str, ...]:
        completed = subprocess.run(
            ["git", "ls-files", "-z", "--", "*.md"],
            cwd=ROOT,
            capture_output=True,
            check=True,
        )
        return tuple(
            item for item in completed.stdout.decode("utf-8").split("\0") if item
        )

    def _relative_targets(self) -> dict[str, set[str]]:
        """Map each repository-relative link target to the documents using it."""

        targets: dict[str, set[str]] = {}
        for relative in self._tracked_markdown():
            document = pathlib.PurePosixPath(relative)
            if not (ROOT / relative).exists():
                continue  # The worktree may contain an authorized unstaged deletion.
            body = (ROOT / relative).read_text(encoding="utf-8", errors="replace")
            for match in self.LINK.finditer(body):
                target = match.group("target").split("#", 1)[0]
                if not target or ":" in target or target.startswith("/"):
                    continue
                resolved = os.path.normpath(
                    (document.parent / target).as_posix()
                ).replace(os.sep, "/")
                if resolved.startswith(".."):
                    continue
                targets.setdefault(resolved, set()).add(relative)
        return targets

    def test_no_tracked_document_links_to_an_ignored_path(self) -> None:
        targets = self._relative_targets()
        self.assertTrue(targets, "no tracked Markdown links were parsed")

        completed = subprocess.run(
            ["git", "check-ignore", "--stdin", "-z"],
            cwd=ROOT,
            input="\0".join(sorted(targets)).encode("utf-8"),
            capture_output=True,
            check=False,
        )
        # check-ignore exits 0 when something matched and 1 when nothing did.
        self.assertIn(completed.returncode, (0, 1), completed.stderr.decode("utf-8"))
        ignored = {
            item for item in completed.stdout.decode("utf-8").split("\0") if item
        }

        offenders = sorted(
            f"{document} -> {target}"
            for target in ignored
            for document in targets[target]
        )
        self.assertEqual([], offenders)


class DocumentGraphTests(unittest.TestCase):
    def test_uri_components_decode_once_without_losing_query_followed_by_fragment(
        self,
    ) -> None:
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            source = root / "source.md"
            target = root / "name#part.md"
            source.write_text("[read](name%23part.md?view=1#details)\n")
            target.write_text("# Details\n")
            graph = links.build_document_graph([source, target], repo_root=root)
            self.assertEqual([], links.check_alignment(graph))
            self.assertEqual("name#part.md", graph.links[0].target.as_posix())
            self.assertEqual("details", graph.links[0].fragment)

    def test_nfc_paths_and_fragments_reach_the_actual_document(self) -> None:
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            source = root / "source.md"
            target = root / "caf\u00e9.md"
            source.write_text("[read](cafe%CC%81.md#cafe%CC%81)\n")
            target.write_text("# Caf\u00e9\n")
            graph = links.build_document_graph([source, target], repo_root=root)
            self.assertEqual([], links.check_alignment(graph))
            self.assertEqual("caf\u00e9.md", graph.links[0].target.as_posix())
            self.assertEqual("caf\u00e9", graph.links[0].fragment)

    def test_unicode_path_collisions_are_reported_without_choosing_a_target(
        self,
    ) -> None:
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            files = [root / "caf\u00e9.md", root / "cafe\u0301.md"]
            for path in files:
                path.write_text("# Heading\n")
            graph = links.build_document_graph(files, repo_root=root)
            self.assertIn(
                "document-path-normalization-collision",
                {finding.code for finding in links.check_alignment(graph)},
            )

    def test_a_unicode_collision_cannot_select_one_documents_fragment(self) -> None:
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            source = root / "source.md"
            source.write_text("[read](caf\u00e9.md#heading)\n")
            targets = [root / "caf\u00e9.md", root / "cafe\u0301.md"]
            for path in targets:
                path.write_text("# Heading\n")
            graph = links.build_document_graph([source, *targets], repo_root=root)
            with mock.patch.object(
                links,
                "_target_headings",
                side_effect=AssertionError("ambiguous target"),
            ):
                self.assertIn(
                    "ambiguous-link-target",
                    {f.code for f in links.check_alignment(graph)},
                )

    def test_renderer_suffixes_cannot_generate_duplicate_fragment_ids(self) -> None:
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            source = root / "source.md"
            target = root / "target.md"
            source.write_text("[last](target.md#repeat-1-1)\n")
            target.write_text("# Repeat\n## Repeat\n## Repeat-1\n")
            graph = links.build_document_graph([source, target], repo_root=root)
            headings = next(
                n.headings for n in graph.nodes if n.path.name == "target.md"
            )
            self.assertEqual(("repeat", "repeat-1", "repeat-1-1"), headings)
            self.assertEqual([], links.check_alignment(graph))

    def test_local_markdown_link_parser_bounds_malformed_opening_brackets(
        self,
    ) -> None:
        program = """
import pathlib
import sys

sys.path.insert(0, sys.argv[1])
from scripts.lib.document_governance.links import parse_local_markdown_links

source = pathlib.PurePosixPath("docs/source.md")
for prefix in ("[" * 2_048, "[[" * 2_048):
    assert parse_local_markdown_links(source, prefix + "x" * 100_000) == ()
assert parse_local_markdown_links(
    source, "[x](" * 256 + "a" * 100_000
) == ()
assert parse_local_markdown_links(source, "<a " + " " * 100_000) == ()
"""
        result = subprocess.run(
            [sys.executable, "-c", program, str(ROOT)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=2,
        )

        self.assertEqual(0, result.returncode, result.stderr)

    def test_fence_info_comment_opener_does_not_hide_later_rendered_links(self) -> None:
        from scripts.lib.document_governance.links import parse_local_markdown_links

        links = parse_local_markdown_links(
            pathlib.PurePosixPath("docs/source.md"),
            """```text <!--
[hidden](hidden.md)
```
[visible](visible.md)
""",
        )

        self.assertEqual(
            ("docs/visible.md",),
            tuple(link.target.as_posix() for link in links),
        )

    def test_unclosed_angle_destination_stops_only_its_line(self) -> None:
        from scripts.lib.document_governance.links import parse_local_markdown_links

        links = parse_local_markdown_links(
            pathlib.PurePosixPath("docs/source.md"),
            "[broken](<missing [hidden](hidden.md)\n"
            "[visible](visible.md) [next](next.md)\n",
        )

        self.assertEqual(
            ("docs/visible.md", "docs/next.md"),
            tuple(link.target.as_posix() for link in links),
        )

    def test_inline_link_titles_are_consumed_before_following_links(self) -> None:
        from scripts.lib.document_governance.links import parse_local_markdown_links

        links = parse_local_markdown_links(
            pathlib.PurePosixPath("docs/source.md"),
            '[vendor](<https://example.test> "[hidden](hidden.md)") '
            "[double](double.md \"title\") [single](single.md 'title') "
            "[parenthesized](parenthesized.md (title)) [next](next.md)\n"
            "[invalid](invalid.md title-without-close [spoof](spoof.md)\n",
        )

        self.assertEqual(
            (
                "docs/double.md",
                "docs/single.md",
                "docs/parenthesized.md",
                "docs/next.md",
            ),
            tuple(link.target.as_posix() for link in links),
        )

    def test_link_grammars_do_not_rescan_titles_or_html_attributes(self) -> None:
        from scripts.lib.document_governance.links import parse_local_markdown_links

        cases = {
            "reference use in title": (
                '[vendor](<https://example.test> "[hidden][run]") '
                "[visible](visible.md)\n[run]: hidden.md\n"
            ),
            "wiki link in title": (
                '[vendor](<https://example.test> "[[hidden.md]]") '
                "[visible](visible.md)\n"
            ),
            "html link in title": (
                "[vendor](<https://example.test> '<a href=\"hidden.md\">') "
                "[visible](visible.md)\n"
            ),
            "markdown link in html attribute": (
                '<a title="[hidden](hidden.md)" href="https://example.test">vendor</a> '
                "[visible](visible.md)\n"
            ),
            "greater-than in double-quoted html attribute": (
                '<a title="x > [hidden](hidden.md)" '
                'href="https://example.test">vendor</a> [visible](visible.md)\n'
            ),
            "greater-than in single-quoted html attribute": (
                "<a title='x > [hidden](hidden.md)' "
                'href="https://example.test">vendor</a> [visible](visible.md)\n'
            ),
            "unquoted html attribute and empty tags": (
                "<a title=[hidden](hidden.md)><a/></a> [visible](visible.md)\n"
            ),
            "href text inside another attribute": (
                '<a title="href=\'hidden.md\'" href="https://example.test">vendor</a> '
                "[visible](visible.md)\n"
            ),
            "data href is not href": (
                '<a data-href="hidden.md" href="https://example.test">vendor</a> '
                "[visible](visible.md)\n"
            ),
            "escaped markdown opener": (
                r"\[hidden](hidden.md) [visible](visible.md)" "\n"
            ),
        }

        for name, text in cases.items():
            with self.subTest(name=name):
                links = parse_local_markdown_links(
                    pathlib.PurePosixPath("docs/source.md"), text
                )
                self.assertEqual(
                    ("docs/visible.md",),
                    tuple(link.target.as_posix() for link in links),
                )

        even_escape = parse_local_markdown_links(
            pathlib.PurePosixPath("docs/source.md"),
            r"\\[visible](visible.md)",
        )
        self.assertEqual(
            ("docs/visible.md",),
            tuple(link.target.as_posix() for link in even_escape),
        )

        local_href = parse_local_markdown_links(
            pathlib.PurePosixPath("docs/source.md"),
            '<a href="local.md">local</a>',
        )
        self.assertEqual(
            ("docs/local.md",),
            tuple(link.target.as_posix() for link in local_href),
        )

    def test_navigation_html_uses_only_exact_href_attributes(self) -> None:
        from scripts.lib.document_governance.links import (
            DocumentNode,
            _navigation_destinations,
        )

        node = DocumentNode(
            path=pathlib.PurePosixPath("docs/README.md"),
            text=(
                '<a title="href=\'spoof.md\'" data-href="data.md" '
                'href="actual.md">actual</a>\n'
            ),
            metadata={},
            headings=(),
        )

        self.assertEqual(
            ((1, "", "actual.md"),),
            tuple(_navigation_destinations(node)),
        )

    def test_inline_code_comment_opener_does_not_hide_later_rendered_links(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import parse_local_markdown_links

        links = parse_local_markdown_links(
            pathlib.PurePosixPath("docs/source.md"),
            """`<!--`
[visible](visible.md)
<!--
[hidden](hidden.md)
-->
[after](after.md)
""",
        )

        self.assertEqual(
            ("docs/visible.md", "docs/after.md"),
            tuple(link.target.as_posix() for link in links),
        )
        self.assertEqual(("visible", "after"), tuple(link.label for link in links))

    def test_reference_html_wiki_and_footnote_links_share_normalization(self) -> None:
        from scripts.lib.document_governance.links import parse_local_markdown_links

        text = """[full][ ARCHIVE target ]
[collapsed][]
<a href="docs%2F98.archive/completed/03.specs/0001-done/spec.md#top">html</a>
[[docs/98.archive/completed/03.specs/0001-done/spec.md#top|wiki]]
[^note]: [footnote](docs/98.archive/completed/03.specs/0001-done/spec.md#top)
[archive TARGET]: docs/98.archive/completed/03.specs/0001-done/spec.md#top
[collapsed]: docs/98.archive/completed/03.specs/0001-done/spec.md#top
`[hidden][archive target] <a href="hidden.md"> [[hidden.md]]`
<!-- [hidden][archive target] -->
"""
        links = parse_local_markdown_links(
            pathlib.PurePosixPath("docs/source.md"), text
        )
        self.assertEqual([1, 2, 3, 4, 5], [link.line for link in links])
        self.assertEqual(
            {"docs/98.archive/completed/03.specs/0001-done/spec.md"},
            {link.target.as_posix() for link in links},
        )
        self.assertEqual({"top"}, {link.fragment for link in links})

    def test_local_markdown_link_parser_ignores_nonrendered_links(self) -> None:
        from scripts.lib.document_governance.links import parse_local_markdown_links

        links = parse_local_markdown_links(
            pathlib.PurePosixPath("docs/source.md"),
            """[rendered](rendered.md)
`[inline](inline.md)`
![image](image.md)
![[embedded-image.md]]
![reference-image][image]
[image]: image.md
```markdown
[fenced](fenced.md)
```
<!-- [single-comment](single-comment.md) -->
<!--
[multi-comment](multi-comment.md)
-->
""",
        )

        self.assertEqual(
            ("docs/rendered.md",),
            tuple(link.target.as_posix() for link in links),
        )

    def test_local_markdown_link_parser_is_immutable_and_normalizes_without_io(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import parse_local_markdown_links

        source = pathlib.PurePosixPath("docs/05.operations/README.md")
        links = parse_local_markdown_links(
            source,
            """[angle](<catalog/>)
[query](incidents/?view=all)
[fragment](releases/#latest)
[encoded](%63atalog/)
[nested](incidents/(current)/../)
`[inline](inline-fake/)`
```markdown
[fenced](fenced-fake/)
```
[external](https://example.com/reference/)
[absolute](/docs/05.operations/catalog/)
[outside](%2e%2e/%2e%2e/%2e%2e/escape/)
[self](#top)
[file](history.md)
[query-control](catalog/?bad=%00)
[fragment-control](catalog/#bad=%1F)
""",
        )

        self.assertIsInstance(links, tuple)
        self.assertEqual(
            (
                "docs/05.operations/catalog",
                "docs/05.operations/incidents",
                "docs/05.operations/releases",
                "docs/05.operations/catalog",
                "docs/05.operations/incidents",
                "docs/05.operations/catalog",
                "../escape",
                "docs/05.operations/README.md",
                "docs/05.operations/history.md",
                "docs/05.operations/catalog",
                "docs/05.operations/catalog",
            ),
            tuple(link.target.as_posix() for link in links),
        )
        self.assertEqual(
            (
                False,
                False,
                False,
                False,
                False,
                True,
                False,
                False,
                False,
                False,
                False,
            ),
            tuple(link.absolute for link in links),
        )
        self.assertEqual(
            (
                False,
                False,
                False,
                False,
                False,
                False,
                True,
                False,
                False,
                False,
                False,
            ),
            tuple(link.outside_repository for link in links),
        )
        self.assertEqual(
            (True, True, True, True, True, True, True, False, False, True, True),
            tuple(link.is_directory_route for link in links),
        )
        self.assertEqual(
            (False, False, False, False, False, True, True, False, False, True, True),
            tuple(link.has_unsafe_target for link in links),
        )
        self.assertIn("\x00", links[-2].decoded_target)
        self.assertIn("\x1f", links[-1].decoded_target)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            links[0].line = 99

    def test_graph_ignores_fences_and_resolves_relative_links_and_anchors(self) -> None:
        from scripts.lib.document_governance.links import build_document_graph

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "docs/source.md"
            target = root / "docs/target.md"
            source.parent.mkdir(parents=True)
            source.write_text(
                "# Source\n\n[ok](target.md#target)\n\n"
                "```markdown\n[example](missing.md)\n```\n",
                encoding="utf-8",
            )
            target.write_text("# Target\n", encoding="utf-8")
            graph = build_document_graph([source, target], repo_root=root)
        self.assertEqual(2, len(graph.nodes))
        self.assertEqual(1, len(graph.links))
        self.assertEqual("docs/target.md", graph.links[0].target.as_posix())
        self.assertEqual("target", graph.links[0].fragment)

    def test_graph_ignores_inline_code_and_parses_angle_and_nested_destinations(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import build_document_graph

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "docs/source.md"
            target = root / "docs/target_(one).md"
            source.parent.mkdir(parents=True)
            source.write_text(
                "`[example](missing.md)` [angle](<target_(one).md>) "
                "[nested](target_(one).md)\n",
                encoding="utf-8",
            )
            target.write_text("# Target\n", encoding="utf-8")
            graph = build_document_graph([source, target], repo_root=root)
        self.assertEqual(2, len(graph.links))
        self.assertEqual(
            {"docs/target_(one).md"}, {link.target.as_posix() for link in graph.links}
        )

    def test_graph_reports_unreadable_invalid_utf8_and_symlink_escape_inputs(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            invalid = root / "docs/invalid.md"
            invalid.parent.mkdir(parents=True)
            invalid.write_bytes(b"\xff")
            outside = root.parent / f"{root.name}-outside.md"
            outside.write_text("# Outside\n", encoding="utf-8")
            escaped = root / "docs/escaped.md"
            escaped.symlink_to(outside)
            try:
                graph = build_document_graph(
                    [invalid, escaped, outside], repo_root=root
                )
                codes = {finding.code for finding in check_alignment(graph)}
            finally:
                outside.unlink(missing_ok=True)
        self.assertIn("document-invalid-utf8", codes)
        self.assertIn("document-symlink", codes)
        self.assertIn("document-outside-repository", codes)

    def test_graph_rejects_source_symlink_ancestors_and_lexical_parent_escape(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp) / "repo"
            outside = pathlib.Path(temp) / "outside"
            root.mkdir()
            outside.mkdir()
            (outside / "source.md").write_text("# Outside\n", encoding="utf-8")
            (root / "linked").symlink_to(outside, target_is_directory=True)
            graph = build_document_graph(
                [root / "linked/source.md", root / "../outside/source.md"],
                repo_root=root,
            )
            codes = {finding.code for finding in check_alignment(graph)}
        self.assertIn("document-symlink-ancestor", codes)
        self.assertIn("document-outside-repository", codes)

    def test_malformed_frontmatter_is_immutable_and_reported(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "docs/source.md"
            source.parent.mkdir(parents=True)
            source.write_text("---\nstatus: [\n---\n# Source\n", encoding="utf-8")
            graph = build_document_graph([source], repo_root=root)
            codes = {finding.code for finding in check_alignment(graph)}
        self.assertIn("document-frontmatter-invalid", codes)
        with self.assertRaises(TypeError):
            graph.nodes[0].metadata["status"] = "active"

    def test_link_diagnostics_escape_controls_and_bound_target_length(self) -> None:
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "source.md"
            source.write_text("[escape](bad\x1b[31m)\n[long](" + "a" * 1024 + ")\n")
            findings = links.check_alignment(
                links.build_document_graph([source], repo_root=root)
            )
            self.assertTrue(findings)
            for finding in findings:
                self.assertFalse(any(ord(char) < 32 for char in finding.message))
                self.assertLessEqual(len(finding.message), 512)

    def test_alignment_rejects_decoded_controls_in_rendered_link_destinations(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "source.md"
            source.write_text("[control](source.md?value=%00)\n")
            findings = check_alignment(build_document_graph([source], repo_root=root))
            self.assertIn("unsafe-local-link", {item.code for item in findings})

    def test_historical_operations_sources_resolve_unique_numbered_role_target(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        for source_type, status, allowed, former in (
            ("operation/postmortem", "published", True, ""),
            ("sdlc/task", "completed", True, ""),
            ("operation/runbook", "published", False, ""),
            ("sdlc/task", "blocked", False, ""),
            # A move between numbered families.
            ("sdlc/task", "completed", True, "13-analytics-and-data-quality/"),
            ("sdlc/task", "blocked", False, "13-analytics-and-data-quality/"),
            # A numbered route written after a retired Spec, then moved to another
            # numbered family.
            ("sdlc/task", "completed", True, "@13.analytics-and-data-quality/"),
            ("sdlc/task", "blocked", False, "@13.analytics-and-data-quality/"),
        ):
            with (
                self.subTest(source_type=source_type, status=status, former=former),
                tempfile.TemporaryDirectory() as temp,
            ):
                root = pathlib.Path(temp)
                source = (
                    root
                    / "docs/05.operations/04.incidents/2026/inc-0001-example/postmortem.md"
                )
                if source_type == "sdlc/task":
                    source = (
                        root / "docs/03.specs/0158-example/01.tasks/tsk-0001-example.md"
                    )
                target = (
                    root
                    / "docs/05.operations/03.runbooks/08.workflows-and-automation/0050-airflow.md"
                )
                source.parent.mkdir(parents=True)
                target.parent.mkdir(parents=True)
                family = "runbooks/"
                if former.startswith("@"):
                    family, former = "03.runbooks/", former[1:]
                raw = os.path.relpath(
                    root / f"docs/05.operations/{family}{former}0050-airflow.md",
                    source.parent,
                )
                source.write_text(
                    "---\n"
                    f'type: "{source_type}"\n'
                    f'status: "{status}"\n'
                    "---\n\n"
                    f"[Airflow]({raw}#recovery)\n",
                    encoding="utf-8",
                )
                target.write_text("# Recovery\n", encoding="utf-8")
                graph = build_document_graph([source, target], repo_root=root)
                codes = {finding.code for finding in check_alignment(graph)}
                self.assertEqual(allowed, "missing-link-target" not in codes)
                if allowed:
                    self.assertNotIn("missing-link-anchor", codes)

    def test_open_task_resolves_unnumbered_routes_only_in_evidence_rows(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        for section, allowed in (
            ("## Verification Evidence", True),
            ("## Acceptance Decision", True),
            ("## Scope", False),
            # A fenced heading is example text and opens no evidence section.
            ("## Scope\n\n```markdown\n## Verification Evidence\n```", False),
        ):
            with (
                self.subTest(section=section),
                tempfile.TemporaryDirectory() as temp,
            ):
                root = pathlib.Path(temp)
                source = (
                    root / "docs/03.specs/0158-example" / "01.tasks/tsk-0001-example.md"
                )
                target = root / "docs/02.architecture/01.descriptions/0001-example.md"
                source.parent.mkdir(parents=True)
                target.parent.mkdir(parents=True)
                source.write_text(
                    "---\n"
                    'type: "sdlc/task"\n'
                    'status: "in-progress"\n'
                    "---\n\n"
                    f"{section}\n\n"
                    "| Evidence | Location |\n| --- | --- |\n"
                    "| Row | [AD](../../../02.architecture/descriptions/0001-example.md) |\n",
                    encoding="utf-8",
                )
                target.write_text("# Example\n", encoding="utf-8")
                graph = build_document_graph([source, target], repo_root=root)
                codes = {finding.code for finding in check_alignment(graph)}
                self.assertEqual(allowed, "missing-link-target" not in codes)

    def test_historical_operations_resolution_requires_registered_source_and_graph_target(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        for mutation in ("wrong-source-profile", "target-absent-from-graph"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                source = (
                    root
                    / "docs/05.operations/04.incidents/2026/inc-0001-example/postmortem.md"
                )
                if mutation == "wrong-source-profile":
                    source = (
                        root
                        / "docs/05.operations/01.guides/01.common/0099-system-operations.md"
                    )
                target = (
                    root
                    / "docs/05.operations/03.runbooks/08.workflows-and-automation/0050-airflow.md"
                )
                source.parent.mkdir(parents=True)
                target.parent.mkdir(parents=True)
                raw = os.path.relpath(
                    root / "docs/05.operations/03.runbooks/0050-airflow.md",
                    source.parent,
                )
                source.write_text(
                    '---\ntype: "operation/postmortem"\nstatus: "published"\n---\n'
                    f"[Airflow]({raw})\n",
                    encoding="utf-8",
                )
                target.write_text("# Airflow\n", encoding="utf-8")
                paths = (
                    [source, target] if mutation == "wrong-source-profile" else [source]
                )
                graph = build_document_graph(paths, repo_root=root)
                codes = {finding.code for finding in check_alignment(graph)}
                self.assertIn("missing-link-target", codes)

    def test_historical_operations_resolution_rejects_ambiguous_numbered_target(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = (
                root
                / "docs/05.operations/04.incidents/2026/inc-0001-example/postmortem.md"
            )
            source.parent.mkdir(parents=True)
            source.write_text(
                "---\n"
                'type: "operation/postmortem"\n'
                'status: "published"\n'
                "---\n\n"
                "[Airflow](../../../runbooks/0050-airflow.md)\n",
                encoding="utf-8",
            )
            targets = []
            for domain in ("08-workflows-and-automation", "09-ai-and-search"):
                target = (
                    root / f"docs/05.operations/03.runbooks/{domain}/0050-airflow.md"
                )
                target.parent.mkdir(parents=True)
                target.write_text("# Airflow\n", encoding="utf-8")
                targets.append(target)
            graph = build_document_graph([source, *targets], repo_root=root)
            codes = {finding.code for finding in check_alignment(graph)}
        self.assertIn("missing-link-target", codes)

    def test_historical_operations_resolution_rejects_unregistered_case_and_symlink(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        for mutation, raw, expected in (
            (
                "unregistered",
                "../../../runbooks/0050-airflow.md",
                "missing-link-target",
            ),
            (
                "case",
                "../../../Runbooks/0050-airflow.md",
                "missing-link-target",
            ),
            (
                "symlink",
                "../../../runbooks/0050-airflow.md",
                "missing-link-target",
            ),
        ):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                source = (
                    root
                    / "docs/05.operations/04.incidents/2026/inc-0001-example/postmortem.md"
                )
                source.parent.mkdir(parents=True)
                source.write_text(
                    "---\n"
                    'type: "operation/postmortem"\n'
                    'status: "published"\n'
                    "---\n\n"
                    f"[Airflow]({raw})\n",
                    encoding="utf-8",
                )
                domain = (
                    "08-workflows-and-automation"
                    if mutation == "symlink"
                    else "99-unregistered"
                )
                target = (
                    root / f"docs/05.operations/03.runbooks/{domain}/0050-airflow.md"
                )
                target.parent.mkdir(parents=True)
                if mutation == "symlink":
                    real = root / "real.md"
                    real.write_text("# Airflow\n", encoding="utf-8")
                    target.symlink_to(real)
                else:
                    target.write_text("# Airflow\n", encoding="utf-8")
                graph = build_document_graph([source, target], repo_root=root)
                codes = {finding.code for finding in check_alignment(graph)}
                self.assertIn(expected, codes)

    def _archive_boundary_codes(
        self, model: str | None, folder: str, profile: str | None = None
    ) -> set[str]:
        """Link one outside document into one Stage 98 folder under a model."""

        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            if model is not None:
                registry = root / "docs/99.templates/registry.json"
                registry.parent.mkdir(parents=True)
                registry.write_text(
                    '{"common": {}}\n',
                    encoding="utf-8",
                )
            source = root / "docs/05.operations/04.incidents/0001-outage.md"
            target = root / f"docs/98.archive/{folder}/0001-record.md"
            source.parent.mkdir(parents=True)
            target.parent.mkdir(parents=True)
            front = f'---\ntype: "{profile}"\n---\n\n' if profile else ""
            source.write_text(
                f"{front}# Source\n\n[record](../../98.archive/{folder}/0001-record.md)\n",
                encoding="utf-8",
            )
            target.write_text("# Record\n", encoding="utf-8")
            graph = build_document_graph([source, target], repo_root=root)
            return {finding.code for finding in check_alignment(graph)}

    def _archive_index_codes(self, profile: str | None) -> set[str]:
        """Link one outside document at the Stage 98 index, which is always citable."""

        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            registry = root / "docs/99.templates/registry.json"
            registry.parent.mkdir(parents=True)
            registry.write_text(
                '{"common": {}}\n',
                encoding="utf-8",
            )
            source = root / "docs/05.operations/04.incidents/0001-outage.md"
            target = root / "docs/98.archive/README.md"
            source.parent.mkdir(parents=True)
            target.parent.mkdir(parents=True)
            front = f'---\ntype: "{profile}"\n---\n\n' if profile else ""
            source.write_text(
                f"{front}# Source\n\n[index](../../98.archive/README.md)\n",
                encoding="utf-8",
            )
            target.write_text("# Archive\n", encoding="utf-8")
            graph = build_document_graph([source, target], repo_root=root)
            return {finding.code for finding in check_alignment(graph)}

    def test_alignment_preserves_removed_template_detection(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "docs/03.specs/spec-0001/example.md"
            source.parent.mkdir(parents=True)
            source.write_text("Use operation.template.md.\n", encoding="utf-8")
            graph = build_document_graph([source], repo_root=root)
            codes = {finding.code for finding in check_alignment(graph)}
        self.assertIn("removed-template-name", codes)

    def test_alignment_validates_same_document_and_unselected_markdown_anchors(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "docs/source.md"
            target = root / "other/target.md"
            source.parent.mkdir(parents=True)
            target.parent.mkdir(parents=True)
            source.write_text(
                "# Source\n[same](#missing) [other](../other/target.md#missing)\n",
                encoding="utf-8",
            )
            target.write_text("# Present\n", encoding="utf-8")
            graph = build_document_graph([source], repo_root=root)
            findings = check_alignment(graph)
        self.assertEqual(
            2, sum(item.code == "missing-link-anchor" for item in findings)
        )

    def test_alignment_rejects_symlink_and_non_regular_targets(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "docs/source.md"
            target_dir = root / "docs/directory"
            outside = root.parent / f"{root.name}-target.md"
            source.parent.mkdir(parents=True)
            target_dir.mkdir()
            outside.write_text("# Outside\n", encoding="utf-8")
            escaped = root / "docs/escaped.md"
            escaped.symlink_to(outside)
            source.write_text(
                "[dir](directory) [escape](escaped.md)\n", encoding="utf-8"
            )
            try:
                graph = build_document_graph([source], repo_root=root)
                codes = {finding.code for finding in check_alignment(graph)}
            finally:
                outside.unlink(missing_ok=True)
        self.assertIn("link-target-not-regular", codes)
        self.assertIn("link-target-symlink", codes)

    def test_alignment_accepts_a_folder_route_without_an_index(self) -> None:
        """A child folder with no README is linked as a folder."""

        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "docs/README.md"
            nested = root / "docs/lakehouse/spark/docker-compose.yml"
            nested.parent.mkdir(parents=True)
            nested.write_text("services: {}\n", encoding="utf-8")
            source.write_text(
                "[lakehouse](./lakehouse/)\n[anchor](./lakehouse/#x)\n",
                encoding="utf-8",
            )
            graph = build_document_graph([source], repo_root=root)
            findings = check_alignment(graph)
        self.assertEqual(
            {("docs/README.md:2", "missing-link-anchor")},
            {(finding.path, finding.code) for finding in findings},
        )

    def test_alignment_rejects_target_symlink_ancestors(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp) / "repo"
            outside = pathlib.Path(temp) / "outside"
            source = root / "docs/source.md"
            root.mkdir()
            outside.mkdir()
            source.parent.mkdir()
            (outside / "target.md").write_text("# Target\n", encoding="utf-8")
            (root / "linked").symlink_to(outside, target_is_directory=True)
            source.write_text("[escape](../linked/target.md)\n", encoding="utf-8")
            graph = build_document_graph([source], repo_root=root)
            codes = {finding.code for finding in check_alignment(graph)}
        self.assertIn("link-target-symlink-ancestor", codes)

    def test_traceability_fixture_accepts_reciprocal_indexes_and_catalog_pairs(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_traceability,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            specs = root / "docs/03.specs/README.md"
            ops = root / "docs/05.operations/README.md"
            catalog = (
                root
                / "docs/05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md"
            )
            guide = root / "docs/05.operations/01.guides/01.common/0001-subject.md"
            runbook = root / "docs/05.operations/03.runbooks/01.common/0001-subject.md"
            for path in (specs, ops, catalog, guide, runbook):
                path.parent.mkdir(parents=True, exist_ok=True)
            specs.write_text("[Operations](../05.operations/README.md)\n")
            ops.write_text("[Specs](../03.specs/README.md)\n")
            catalog.write_text(
                "[OPER](../../01.guides/01.common/0001-subject.md), "
                "[RUN](../../03.runbooks/01.common/0001-subject.md)\n"
            )
            guide.write_text("# Guide\n")
            runbook.write_text("# Runbook\n")
            graph = build_document_graph(
                [specs, ops, catalog, guide, runbook], repo_root=root
            )
            findings = check_traceability(graph)
        self.assertEqual([], findings)


class DocumentLinksCliTests(unittest.TestCase):
    def test_alignment_cli_reports_malformed_registry_without_traceback(self) -> None:
        spec = importlib.util.spec_from_file_location("archive_invalid_cli", CLI)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for raw in ("null", "[]", '{"common":{"archive_retention":{}}}'):
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                registry = root / "docs/99.templates/registry.json"
                registry.parent.mkdir(parents=True)
                registry.write_text(raw)
                track_repository(root)
                stderr = io.StringIO()
                with mock.patch("sys.stderr", stderr):
                    self.assertEqual(
                        1, module.main(["--root", str(root), "--mode", "alignment"])
                    )
                self.assertIn("document-link-input-invalid", stderr.getvalue())

    def test_entrypoint_mode_allows_readme_and_directory_navigation(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_entrypoint,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            outside = root / "infra/README.md"
            inside = root / "docs/03.specs/0001-example/spec.md"
            index = root / "docs/README.md"
            outside.parent.mkdir(parents=True)
            inside.parent.mkdir(parents=True)
            outside.write_text(
                "[index](../docs/README.md)\n"
                "[stage file](../docs/03.specs/0001-example/spec.md)\n"
                "[stage index](../docs/03.specs/README.md)\n"
                "[stage directory](../docs/03.specs/)\n"
                "path as text: `docs/03.specs/0001-example/spec.md`\n",
                encoding="utf-8",
            )
            inside.write_text("[peer](../../README.md)\n", encoding="utf-8")
            index.write_text("# Docs\n", encoding="utf-8")
            (root / "docs/03.specs/README.md").write_text("# Specs\n", encoding="utf-8")
            findings = check_entrypoint(
                build_document_graph(
                    [outside, inside, index, root / "docs/03.specs/README.md"],
                    repo_root=root,
                )
            )

        self.assertEqual(
            ["infra/README.md:2"],
            [finding.path for finding in findings],
        )
        self.assertEqual(
            {"stage-link-outside-docs"}, {finding.code for finding in findings}
        )

    def test_workspace_policy_links_are_canonical_not_stage_links(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_entrypoint,
            run_mode,
        )

        files = {
            "infra/README.md": "[sdlc](../docs/00.workspace/03.process/0006-sdlc.md)\n"
            "[spec](../docs/03.specs/0001-x/spec.md)\n",
            "docs/README.md": "# Docs\n\n[sdlc](00.workspace/02.process/sdlc.md)\n",
            "docs/00.workspace/README.md": "# W\n",
            "docs/00.workspace/03.process/0006-sdlc.md": "# SDLC\n",
            "docs/03.specs/0001-x/spec.md": "# Spec\n",
        }
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            for relative, text in files.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            track_repository(root)
            graph = build_document_graph(
                [root / name for name in files], repo_root=root
            )
            entry = check_entrypoint(graph)
            navigation = run_mode("navigation", graph)
        self.assertEqual(["infra/README.md:2"], [item.path for item in entry])
        self.assertNotIn(
            "navigation-descendant-link",
            {
                item.code
                for item in navigation
                if item.path.startswith("docs/README.md")
            },
        )

    def test_entrypoint_normalizes_stage_link_forms(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_entrypoint,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "infra/README.md"
            source.parent.mkdir()
            target = "docs/03.specs/0001-example/spec.md"
            forms = (
                f"[rule](../{target}#contract)",
                f"[rule](/{target})",
                f"[rule]({root}/{target})",
                f"[rule](file://{root}/{target})",
                f"[rule](../{target}/)",
                "[rule](../DOCS\\03.SPECS\\0001-example\\spec.md)",
                "[rule](../%64ocs/%30%33.specs/0001-example/spec.md)",
                f"[rule](https://github.com/buenhyden/hy-home.docker/blob/main/{target})",
                f"[rule](https://raw.githubusercontent.com/buenhyden/hy-home.docker/main/{target})",
                f"[rule](https://github.com/buenhyden/hy-home.docker/blob/feature/w2/{target})",
                f"[rule](https://raw.githubusercontent.com/buenhyden/hy-home.docker/feature/w2/{target})",
                f"[rule](https://github.com/buenhyden/hy-home.docker/blob/feature/docs/rework/{target})",
                f"[rule](https://raw.githubusercontent.com/buenhyden/hy-home.docker/feature/docs/rework/{target})",
                f"<https://github.com/buenhyden/hy-home.docker/blob/main/{target}>",
                f"<https://raw.githubusercontent.com/buenhyden/hy-home.docker/main/{target}>",
                f"[rule][owner]\n[owner]: ../{target}",
                f'<a href="../{target}#rule">rule</a>',
                f"[[../{target}|rule]]",
                f"```markdown\n[rule](../{target})\n```",
                f"```markdown\n<!--\n[rule](../{target})\n-->\n```",
            )
            for text in forms:
                with self.subTest(text=text):
                    source.write_text(text, encoding="utf-8")
                    findings = check_entrypoint(
                        build_document_graph([source], repo_root=root)
                    )
                    self.assertEqual(
                        ["stage-link-outside-docs"], [f.code for f in findings]
                    )
                    self.assertEqual(text, source.read_text(encoding="utf-8"))

    def test_multiline_html_entrypoint_links_preserve_start_lines_and_attributes(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_entrypoint,
            parse_local_markdown_links,
        )

        target = "docs/03.specs/0001-example/spec.md"
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "README.md"
            for tag in (
                f'<a\n href="{target}">rule</a>',
                f"<a\n href='{target}'\n>rule</a>",
                f'<a title="value >\n[spoof](hidden.md)"\n href="{target}">rule</a>',
                f'<a\n data-href="hidden.md" title="href=\'spoof.md\'"\n href="{target}">rule</a>',
            ):
                with self.subTest(tag=tag):
                    text = "Intro\n" + tag + " [next](next.md)\n"
                    source.write_text(text, encoding="utf-8")
                    findings = check_entrypoint(
                        build_document_graph([source], repo_root=root)
                    )
                    self.assertEqual(["README.md:2"], [f.path for f in findings])
                    links = parse_local_markdown_links(
                        pathlib.PurePosixPath("README.md"), text
                    )
                    self.assertEqual(
                        {target, "next.md"}, {str(link.target) for link in links}
                    )
                    self.assertEqual(
                        2,
                        next(link.line for link in links if str(link.target) == target),
                    )
                    self.assertEqual(
                        2 + tag.count("\n"),
                        next(
                            link.line for link in links if str(link.target) == "next.md"
                        ),
                    )
            for text in (
                f'<a\n title="href=\'{target}\'" data-href="{target}"\n href="https://example.test">safe</a>',
                f'<!-- <a\n href="{target}">hidden</a> -->',
                f'`<a`\n href="{target}">literal',
            ):
                with self.subTest(safe=text):
                    source.write_text(text, encoding="utf-8")
                    self.assertEqual(
                        [],
                        check_entrypoint(
                            build_document_graph([source], repo_root=root)
                        ),
                    )

    def test_entrypoint_preserves_navigation_and_non_authoritative_examples(
        self,
    ) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_entrypoint,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "README.md"
            text = (
                "[docs](docs/README.md)\n[stage](docs/03.specs/README.md)\n"
                "[directory](docs/03.specs/)\n[stage root](docs/03.specs)\n"
                "<!-- [history](docs/03.specs/example.md) -->\n"
                "<!--\n[history](docs/03.specs/example.md)\n-->\n"
                "Output example: `docs/03.specs/0001-example/spec.md`\n"
                "Historical decision: WS-ADR-0001 (`docs/02.architecture/02.decisions/0032-old.md`).\n"
                "```text\ndocs/03.specs/0001-example/tasks/tsk-0001-example.md\n```\n"
                "[external](https://example.org/docs/03.specs/example.md)\n"
                "<https://github.com/other/project/blob/main/docs/03.specs/example.md>\n"
                "[other repository](https://github.com/other/project/blob/main/docs/03.specs/example.md)\n"
            )
            source.write_text(text, encoding="utf-8")
            self.assertEqual(
                [], check_entrypoint(build_document_graph([source], repo_root=root))
            )
            self.assertEqual(text, source.read_text(encoding="utf-8"))

    def test_entrypoint_mode_leaves_links_between_docs_documents_alone(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_entrypoint,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "docs/01.requirements/0001-example.md"
            target = root / "docs/03.specs/0001-example/spec.md"
            source.parent.mkdir(parents=True)
            target.parent.mkdir(parents=True)
            source.write_text(
                "[spec](../03.specs/0001-example/spec.md)\n", encoding="utf-8"
            )
            target.write_text("# Spec\n", encoding="utf-8")
            findings = check_entrypoint(
                build_document_graph([source, target], repo_root=root)
            )

        self.assertEqual([], findings)

    def test_repository_modes_are_deterministic_and_non_mutating(self) -> None:
        # `leaf.docs-traceability` already runs `--mode all` over the real
        # tree; this test checks only what that gate cannot see, on a small
        # committed fixture: two runs agree and leave the tree untouched.
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            templates = root / "docs/99.templates"
            shutil.copytree(
                ROOT / "docs/99.templates/01.contracts", templates / "contracts"
            )
            shutil.copy2(ROOT / "docs/99.templates/registry.json", templates)
            readme = root / "docs/01.requirements/README.md"
            readme.parent.mkdir(parents=True)
            readme.write_text("# Requirements\n\n[x](./missing.md)\n", encoding="utf-8")
            git = ["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t"]
            subprocess.run([*git, "init", "-q"], check=True)
            subprocess.run([*git, "add", "-A"], check=True)
            subprocess.run([*git, "commit", "-qm", "fixture"], check=True)
            runs = [
                subprocess.run(
                    [sys.executable, str(CLI), "--root", str(root), "--mode", "all"],
                    cwd=ROOT,
                    # Regular modes do not adopt the metadata gate's descriptor.
                    env={
                        **os.environ,
                        "HYHOME_CI_GATE_ROOT": "/proc/self/fd/2147483647",
                    },
                    text=True,
                    check=False,
                    capture_output=True,
                )
                for _ in range(2)
            ]
            status = subprocess.run(
                [*git, "status", "--porcelain"],
                text=True,
                check=True,
                capture_output=True,
            ).stdout
        self.assertIn("mode=all", runs[0].stdout)
        self.assertEqual(
            (runs[0].returncode, runs[0].stdout, runs[0].stderr),
            (runs[1].returncode, runs[1].stdout, runs[1].stderr),
        )
        self.assertEqual("", status)

    def test_cli_rejects_unknown_mode(self) -> None:
        result = subprocess.run(
            [sys.executable, str(CLI), "--mode", "unknown"],
            cwd=ROOT,
            text=True,
            check=False,
            capture_output=True,
        )
        self.assertNotEqual(0, result.returncode)


def load_links_cli():
    spec = importlib.util.spec_from_file_location("task10_document_links", CLI)
    if spec is None or spec.loader is None:
        raise RuntimeError("link validator unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class ChangedDocumentScopeTests(unittest.TestCase):
    def committed_tree(self, root, files):
        self.graph(root, files)
        track_repository(root)
        git = [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=f@example.invalid",
        ]
        subprocess.run(
            [*git, "-c", "core.hooksPath=", "commit", "-qm", "baseline"], check=True
        )
        return subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()

    def graph(self, root, files):
        from scripts.lib.document_governance.links import build_document_graph

        for relative, text in files.items():
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        return build_document_graph([root / path for path in files], repo_root=root)

    def test_changed_anchor_checks_all_inbound_types_without_unrelated_failures(self):
        from scripts.lib.document_governance.links import (
            run_mode,
            select_changed_documents,
        )

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            graph = self.graph(
                root,
                {
                    "docs/target.md": "# New heading\n",
                    "docs/source.md": '[read](target.md#old "historical")\n',
                    "docs/other.md": "[old unrelated](missing.md)\n",
                },
            )
            selected = select_changed_documents(graph, {"docs/target.md"})
            findings = run_mode("alignment", selected)
            self.assertEqual(
                {"docs/target.md", "docs/source.md"},
                {path.as_posix() for path in selected.selected_paths},
            )
            self.assertEqual(["docs/source.md:1"], [item.path for item in findings])
            self.assertEqual("missing-link-anchor", findings[0].code)

    def test_unrelated_nfc_collision_does_not_expand_a_changed_document_check(self):
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            graph = self.graph(
                root,
                {
                    "caf\u00e9.md": "# One\n",
                    "cafe\u0301.md": "# Two\n",
                    "other.md": "# Other\n",
                },
            )
            selected = links.select_changed_documents(graph, {"other.md"})
            self.assertEqual([], links.check_alignment(selected))

    def test_nfd_change_selects_consumers_of_its_colliding_canonical_path(self):
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            graph = self.graph(
                root,
                {
                    "caf\u00e9.md": "# One\n",
                    "cafe\u0301.md": "# Two\n",
                    "source.md": '[read](caf\u00e9.md#heading "cites")\n',
                    "other.md": "# Other\n",
                },
            )
            selected = links.select_changed_documents(graph, {"cafe\u0301.md"})
            self.assertIn(pathlib.PurePosixPath("source.md"), selected.selected_paths)
            self.assertNotIn(pathlib.PurePosixPath("other.md"), selected.selected_paths)
            self.assertIn(
                "ambiguous-link-target",
                {f.code for f in links.check_alignment(selected)},
            )

    def test_deleted_folder_tree_selects_documents_that_link_to_its_root(self):
        from scripts.lib.document_governance.links import (
            run_mode,
            select_changed_documents,
        )

        with tempfile.TemporaryDirectory() as raw:
            graph = self.graph(
                pathlib.Path(raw),
                {
                    "docs/source.md": "[tree](../gone/)\n",
                    "docs/other.md": "[docs](../docs/)\n",
                },
            )
            selected = select_changed_documents(graph, {"gone/sub/deep/file.txt"})
            self.assertEqual(
                {pathlib.PurePosixPath("docs/source.md")}, set(selected.selected_paths)
            )
            self.assertEqual(
                {"missing-link-target"},
                {item.code for item in run_mode("alignment", selected)},
            )

    def test_deleted_target_and_deleted_command_still_select_consumers(self):
        from scripts.lib.document_governance.links import (
            run_mode,
            select_changed_documents,
        )

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            graph = self.graph(
                root,
                {
                    "docs/source.md": "[read](deleted.md)\n```sh\npython3 scripts/gone.py\n```\n",
                    "docs/other.md": "# Other\n",
                },
            )
            (root / "scripts").mkdir()
            selected = select_changed_documents(
                graph, {"docs/deleted.md", "scripts/gone.py"}
            )
            self.assertEqual(
                {"missing-link-target"},
                {item.code for item in run_mode("alignment", selected)},
            )
            self.assertEqual(
                {"document-command-path-missing"},
                {item.code for item in run_mode("commands", selected)},
            )

    def test_global_parser_change_expands_scope_and_empty_change_is_not_applicable(
        self,
    ):
        from scripts.lib.document_governance.links import (
            run_mode,
            select_changed_documents,
        )

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            graph = self.graph(root, {"docs/source.md": "[bad](missing.md)\n"})
            self.assertEqual(
                [], run_mode("alignment", select_changed_documents(graph, set()))
            )
            self.assertIsNone(
                select_changed_documents(
                    graph, {"scripts/lib/document_governance/links.py"}
                ).selected_paths
            )
            self.assertTrue(
                run_mode(
                    "alignment",
                    select_changed_documents(
                        graph, {"docs/99.templates/registry.json"}
                    ),
                )
            )

    def test_unsafe_change_paths_are_rejected(self):
        from scripts.lib.document_governance.links import select_changed_documents

        with tempfile.TemporaryDirectory() as raw:
            graph = self.graph(pathlib.Path(raw), {"docs/source.md": "# Source\n"})
            for path in (
                "../outside.md",
                "/tmp/x.md",
                "docs/../x.md",
                "docs\\x.md",
                "docs/new\nline.md",
            ):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    select_changed_documents(graph, {path})

    def test_structural_consumers_use_bare_artifact_ids_and_transitive_relations(self):
        from scripts.lib.document_governance.links import select_changed_documents

        with tempfile.TemporaryDirectory() as raw:
            graph = self.graph(
                pathlib.Path(raw),
                {
                    "docs/parent.md": "---\nartifact_id: REQ-0001\n---\n# Parent\n",
                    "docs/child.md": "---\nartifact_id: REQ-0002\nparent_ids: [REQ-0001]\n---\n# Child\n",
                    "docs/next.md": "---\nsupersedes: [REQ-0002]\n---\n# Next\n",
                    "docs/unrelated.md": "# Unrelated\n",
                },
            )
            selected = select_changed_documents(graph, {"docs/parent.md"})
            self.assertEqual(
                {"docs/parent.md", "docs/child.md", "docs/next.md"},
                {path.as_posix() for path in selected.selected_paths},
            )

    def test_navigation_cycles_do_not_widen_a_content_change_to_unrelated_docs(self):
        from scripts.lib.document_governance.links import (
            run_mode,
            select_changed_documents,
        )

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            graph = self.graph(
                root,
                {
                    "README.md": "[docs](docs/README.md)\n",
                    "docs/README.md": "[root](../README.md)\n[page](page.md)\n",
                    "docs/page.md": "# Changed\n",
                    "docs/unrelated.md": "[home](README.md)\n[broken](missing.md)\n",
                },
            )
            selected = select_changed_documents(graph, {"docs/page.md"})
            self.assertNotIn(
                pathlib.PurePosixPath("docs/unrelated.md"), selected.selected_paths
            )
            self.assertNotIn(
                pathlib.PurePosixPath("README.md"), selected.selected_paths
            )
            self.assertEqual([], run_mode("alignment", selected))

    def test_changed_source_with_colon_keeps_its_alignment_failure(self):
        from scripts.lib.document_governance.links import (
            run_mode,
            select_changed_documents,
        )

        with tempfile.TemporaryDirectory() as raw:
            graph = self.graph(
                pathlib.Path(raw),
                {
                    "docs/source:part.md": "[read](target.md#missing)\n",
                    "docs/target.md": "# Target\n",
                },
            )
            findings = run_mode(
                "alignment", select_changed_documents(graph, {"docs/source:part.md"})
            )
            self.assertEqual(
                ["docs/source:part.md:1"], [item.path for item in findings]
            )

    def test_git_discovery_failure_is_not_an_empty_diff(self):
        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            base = self.committed_tree(root, {"docs/source.md": "# Source\n"})
            self.assertEqual(set(), module._changed_paths(root, base))
            failure = subprocess.CompletedProcess(["git", "diff"], 1, b"", b"failed")
            with (
                mock.patch(
                    "scripts.lib.document_governance.metadata.identity._run_git",
                    return_value=failure,
                ),
                mock.patch("sys.stderr", io.StringIO()),
                mock.patch("sys.stdout", io.StringIO()) as output,
            ):
                self.assertEqual(
                    1,
                    module.main(
                        [
                            "--root",
                            str(root),
                            "--mode",
                            "alignment",
                            "--changed",
                            "--base-ref",
                            base,
                        ]
                    ),
                )
            self.assertNotIn("NOT_APPLICABLE", output.getvalue())

    def test_changed_cli_rejects_missing_base_and_uses_whole_branch_union(self):
        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            self.graph(
                root, {"docs/changed.md": "# First\n", "docs/other.md": "# Other\n"}
            )
            track_repository(root)
            git = [
                "git",
                "-C",
                str(root),
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=f@example.invalid",
            ]
            subprocess.run(
                [*git, "-c", "core.hooksPath=", "commit", "-qm", "baseline"], check=True
            )
            base = subprocess.check_output(
                [*git, "rev-parse", "HEAD"], text=True
            ).strip()
            (root / "docs/changed.md").write_text("# Second\n")
            subprocess.run([*git, "add", "."], check=True)
            subprocess.run(
                [*git, "-c", "core.hooksPath=", "commit", "-qm", "first"], check=True
            )
            (root / "docs/other.md").write_text("# Third\n")
            with (
                mock.patch.object(module, "run_mode", return_value=[]) as run,
                mock.patch("sys.stdout", io.StringIO()),
            ):
                self.assertEqual(
                    0,
                    module.main(
                        [
                            "--root",
                            str(root),
                            "--mode",
                            "alignment",
                            "--changed",
                            "--base-ref",
                            base,
                        ]
                    ),
                )

            self.assertEqual(
                {"docs/changed.md", "docs/other.md"},
                {path.as_posix() for path in run.call_args.args[1].selected_paths},
            )
            with mock.patch("sys.stderr", io.StringIO()):
                self.assertEqual(
                    1,
                    module.main(
                        [
                            "--root",
                            str(root),
                            "--mode",
                            "alignment",
                            "--changed",
                            "--base-ref",
                            "missing-base",
                        ]
                    ),
                )

    def test_changed_cli_preserves_global_edits_alongside_explicit_content(self):
        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            base = self.committed_tree(
                root,
                {
                    "docs/source.md": "# Source\n",
                    "docs/other.md": "# Other\n",
                    "scripts/lib/document_governance/parser.py": "# parser fixture\n",
                },
            )
            (root / "scripts/lib/document_governance/parser.py").write_text(
                "# changed\n"
            )
            with (
                mock.patch.object(module, "run_mode", return_value=[]) as run,
                mock.patch("sys.stdout", io.StringIO()),
            ):
                self.assertEqual(
                    0,
                    module.main(
                        [
                            "--root",
                            str(root),
                            "--mode",
                            "alignment",
                            "--changed",
                            "--base-ref",
                            base,
                            "--changed-path",
                            "docs/source.md",
                        ]
                    ),
                )
            self.assertIsNone(run.call_args.args[1].selected_paths)

    def test_changed_cli_empty_diff_and_invalid_environment_base_are_distinct(self):
        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            base = self.committed_tree(
                root, {"docs/source.md": "[old unrelated](missing.md)\n"}
            )
            output = io.StringIO()
            with mock.patch("sys.stdout", output):
                self.assertEqual(
                    0,
                    module.main(
                        [
                            "--root",
                            str(root),
                            "--mode",
                            "alignment",
                            "--changed",
                            "--base-ref",
                            base,
                        ]
                    ),
                )
            self.assertIn("NOT_APPLICABLE", output.getvalue())
            with (
                mock.patch.dict(os.environ, {"TEMPLATE_GATE_BASE": "missing-base"}),
                mock.patch("sys.stderr", io.StringIO()),
            ):
                self.assertEqual(
                    1,
                    module.main(
                        ["--root", str(root), "--mode", "alignment", "--changed"]
                    ),
                )

    def test_rename_selection_keeps_both_paths_and_old_inbound_links(self):
        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            base = self.committed_tree(
                root, {"docs/old.md": "# Old\n", "docs/source.md": "[read](old.md)\n"}
            )
            (root / "docs/old.md").rename(root / "docs/new.md")
            changes = module._changed_paths(root, base)
            self.assertIn("docs/old.md", changes)
            self.assertIn("docs/new.md", changes)
            with (
                mock.patch("sys.stderr", io.StringIO()),
                mock.patch("sys.stdout", io.StringIO()),
            ):
                self.assertEqual(
                    1,
                    module.main(
                        [
                            "--root",
                            str(root),
                            "--mode",
                            "alignment",
                            "--changed",
                            "--base-ref",
                            base,
                        ]
                    ),
                )

    def test_commonmark_parse_is_shared_and_new_graph_reads_changed_content(self):
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            graph = self.graph(
                root,
                {
                    "docs/source.md": "[read](target.md)\n",
                    "docs/target.md": "# Target\n",
                },
            )
            with mock.patch.object(
                links, "MarkdownIt", side_effect=AssertionError("reparse")
            ):
                self.assertEqual([], links.check_alignment(graph))
                links.inbound_link_lookup(
                    graph,
                    pathlib.PurePosixPath("docs/target.md"),
                    links.load_registry(),
                )
                links.select_changed_documents(graph, {"docs/target.md"})
            (root / "docs/target.md").unlink()
            rebuilt = links.build_document_graph(
                [root / "docs/source.md"], repo_root=root
            )
            self.assertEqual(
                {"missing-link-target"},
                {item.code for item in links.check_alignment(rebuilt)},
            )


class LinkSelectionScopeTests(unittest.TestCase):
    """The gate must read the corpus it is supposed to protect."""

    def _tree(self, root: pathlib.Path, *relatives: str) -> None:
        for relative in relatives:
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# x\n", encoding="utf-8")
        track_repository(root)

    def test_selection_reads_tracked_documents_only(self) -> None:
        """Selection follows the index, not the directory listing.

        `projects/` carries over a thousand Markdown files on disk and three in
        the index; a directory walk would pull a dependency tree into the graph.
        """

        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            self._tree(root, "docs/90.references/02.audits/0001-a/README.md")
            untracked = root / "projects/vendor/README.md"
            untracked.parent.mkdir(parents=True, exist_ok=True)
            untracked.write_text("# vendored\n", encoding="utf-8")
            selected = {
                path.relative_to(root).as_posix() for path in module._paths(root)
            }
        self.assertIn("docs/90.references/02.audits/0001-a/README.md", selected)
        self.assertNotIn("projects/vendor/README.md", selected)

    def test_selection_covers_every_tracked_documentation_root(self) -> None:
        module = load_links_cli()
        expected = (
            ".agents/governance/x.md",
            "docs/01.requirements/0001-a.md",
            "docs/02.architecture/02.decisions/0001-a.md",
            "docs/03.specs/0001-a/spec.md",
            "docs/05.operations/catalog/00-workspace/0001-a/guide.md",
            "docs/90.references/02.audits/0001-a/README.md",
            "docs/98.archive/migrations/0001-a.md",
            "docs/99.templates/README.md",
        )
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            self._tree(root, *expected)
            selected = {
                path.relative_to(root).as_posix() for path in module._paths(root)
            }
            for relative in expected:
                self.assertIn(relative, selected)

    def test_selection_skips_superseded_and_retired_documents(self) -> None:
        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            for name, status in (
                ("a", "superseded"),
                ("b", "retired"),
                ("c", "active"),
            ):
                target = root / f"docs/90.references/02.audits/0001-{name}/README.md"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
                    f"---\nstatus: {status}\n---\n\n# {name}\n", encoding="utf-8"
                )
            track_repository(root)
            selected = {
                node.path.as_posix() for node in module._current_graph(root).nodes
            }
            self.assertNotIn("docs/90.references/02.audits/0001-a/README.md", selected)
            self.assertNotIn("docs/90.references/02.audits/0001-b/README.md", selected)
            self.assertIn("docs/90.references/02.audits/0001-c/README.md", selected)

    def test_all_mode_reads_each_tracked_document_once(self) -> None:
        from scripts.lib.document_governance import links
        from scripts.lib.document_governance.operations_catalog import (
            read_bounded_regular,
        )

        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            self._tree(root, "docs/current.md")
            with (
                mock.patch.object(
                    links, "read_bounded_regular", wraps=read_bounded_regular
                ) as graph_read,
                mock.patch.object(
                    module,
                    "read_bounded_regular",
                    wraps=read_bounded_regular,
                    create=True,
                ) as selection_read,
                mock.patch.object(module, "run_mode", return_value=[]),
                mock.patch("sys.stdout", io.StringIO()),
            ):
                self.assertEqual(0, module.main(["--root", str(root), "--mode", "all"]))
            self.assertEqual(1, graph_read.call_count + selection_read.call_count)

    def test_configured_root_reuses_registry_across_modes(self) -> None:
        from scripts.lib.document_governance import links
        from scripts.lib.document_governance.registry import DEFAULT_REGISTRY

        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            self._tree(root, "docs/current.md")
            registry_path = root / "docs/99.templates/registry.json"
            registry_path.parent.mkdir(parents=True)
            shutil.copyfile(DEFAULT_REGISTRY, registry_path)

            def run_mode(mode, graph):
                if mode in {"alignment", "language", "commands"}:
                    return links.run_mode(mode, graph)
                return []

            with (
                mock.patch.object(
                    module, "load_registry", wraps=module.load_registry
                ) as load,
                mock.patch.object(
                    links, "load_registry", wraps=links.load_registry
                ) as fallback_load,
                mock.patch.object(module, "run_mode", side_effect=run_mode),
                mock.patch("sys.stdout", io.StringIO()),
            ):
                self.assertEqual(0, module.main(["--root", str(root), "--mode", "all"]))
            load.assert_called_once_with(registry_path)
            fallback_load.assert_not_called()

    def test_all_modes_share_the_current_graph(self) -> None:
        module = load_links_cli()
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            self._tree(root, "docs/current.md", "docs/retired.md")
            (root / "docs/retired.md").write_text(
                "---\nstatus: retired\n---\n\n# Retired\n", encoding="utf-8"
            )
            track_repository(root)
            with (
                mock.patch.object(module, "run_mode", return_value=[]) as run,
                mock.patch("sys.stdout", io.StringIO()),
            ):
                self.assertEqual(0, module.main(["--root", str(root), "--mode", "all"]))
        self.assertEqual(
            tuple(module.MODE_HANDLERS), tuple(c.args[0] for c in run.call_args_list)
        )
        graph = run.call_args_list[0].args[1]
        for call in run.call_args_list:
            self.assertIs(graph, call.args[1])
        self.assertEqual(
            ["docs/current.md"], [node.path.as_posix() for node in graph.nodes]
        )

    def test_selection_has_no_path_exemption(self) -> None:
        """Nothing is skipped for where it lives, only for what it claims.

        The two agentic research packs were exempted by path while the retired Spec's
        disposition was undecided. That Spec Package is now `completed` and the
        exemption is gone: a research document is read like any other, and a
        superseded one is skipped by its own status, not by its directory.
        """

        module = load_links_cli()
        self.assertFalse(hasattr(module, "DEFERRED_PREFIXES"))
        self.assertFalse(hasattr(module, "_deferred"))
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            self._tree(
                root,
                "docs/90.references/01.research/0001-agentic-research-pack-refresh/x.md",
                "docs/90.references/01.research/0002-agentic-engineering-research-pack/x.md",
                "docs/90.references/01.research/0084-github-actions-platform/README.md",
            )
            selected = {
                path.relative_to(root).as_posix() for path in module._paths(root)
            }
            for relative in (
                "docs/90.references/01.research/0001-agentic-research-pack-refresh/x.md",
                "docs/90.references/01.research/0002-agentic-engineering-research-pack/x.md",
                "docs/90.references/01.research/0084-github-actions-platform/README.md",
            ):
                self.assertIn(relative, selected)


class NavigationModeTests(unittest.TestCase):
    """A folder router links only its direct children."""

    ROUTER_TREE: ClassVar[dict[str, str]] = {
        "docs/x/a/README.md": "# A\n",
        "docs/x/a/spec.md": "# Spec\n",
        "docs/x/a/plan.md": "# Plan\n",
        "docs/x/a/tasks/tsk-0001-x.md": "# Task\n",
        "docs/x/a/b/README.md": "# B\n",
        "docs/x/c/.gitkeep": "",
        "docs/other/y.md": "# Y\n",
    }

    def _findings(self, readme: str, extra: dict[str, str] | None = None):
        from scripts.lib.document_governance.links import (
            build_document_graph,
            run_mode,
        )

        files = dict(self.ROUTER_TREE, **(extra or {}))
        files["docs/x/README.md"] = readme
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            for relative, text in files.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            track_repository(root)
            documents = [root / name for name in files if name.endswith(".md")]
            return run_mode(
                "navigation", build_document_graph(documents, repo_root=root)
            )

    def _codes(self, readme: str, extra: dict[str, str] | None = None) -> set[str]:
        return {
            finding.code
            for finding in self._findings(readme, extra)
            if finding.path.startswith("docs/x/README.md")
        }

    def test_router_descendant_links_fail(self) -> None:
        cases = {
            "spec": "[a](a/spec.md)\n",
            "task": "[t](a/tasks/tsk-0001-x.md)\n",
            "grandchild directory": "[b](a/b/)\n",
            "grandchild readme": "[b](a/b/README.md)\n",
            "reference definition": "[plan][p]\n\n[p]: a/plan.md\n",
            "html href": '<a href="a/plan.md">plan</a>\n',
        }
        for name, body in cases.items():
            with self.subTest(case=name):
                self.assertEqual(
                    {"navigation-descendant-link"}, self._codes("# X\n\n" + body)
                )

    def test_a_folder_agent_guide_keeps_a_router_a_router(self) -> None:
        guide = {"docs/x/AGENTS.md": "# Guide\n"}
        self.assertEqual(
            {"navigation-descendant-link"},
            self._codes("# X\n\n[a](a/spec.md)\n", guide),
        )
        self.assertEqual(set(), self._codes("# X\n\n[g](AGENTS.md)\n", guide))

    def test_router_tree_naming_a_grandchild_file_fails(self) -> None:
        body = "```text\nx/\n├── README.md\n└── a/\n    └── spec.md\n```\n"
        self.assertEqual({"navigation-descendant-tree"}, self._codes("# X\n\n" + body))

    def test_three_space_tree_naming_a_grandchild_file_fails(self) -> None:
        body = "```text\nx/\n├── README.md\n└── a/\n   └── spec.md\n```\n"
        self.assertEqual({"navigation-descendant-tree"}, self._codes("# X\n\n" + body))

    def test_tree_directory_without_trailing_slash_passes(self) -> None:
        body = "```text\nx/\n└── a\n    └── b\n```\n"
        self.assertEqual(set(), self._codes("# X\n\n" + body))

    def test_folder_label_on_a_leaf_fails(self) -> None:
        self.assertIn(
            "navigation-label-mismatch", self._codes("# X\n\n[a/](a/spec.md)\n")
        )

    def test_direct_children_citations_and_trees_pass(self) -> None:
        body = (
            "# X\n\n[a](a/)\n[a readme](a/README.md)\n[c/](c/)\n"
            "[other](../other/y.md)\n\n"
            "```text\nx/\n├── README.md\n├── a/\n│   └── README.md\n└── c/\n```\n"
        )
        self.assertEqual(set(), self._codes(body))

    def test_collection_readme_deeper_links_are_citations(self) -> None:
        body = "# X\n\n[own](own.md)\n[a](a/spec.md)\n"
        self.assertEqual(set(), self._codes(body, {"docs/x/own.md": "# Own\n"}))

    def test_backticked_folder_label_on_a_leaf_fails(self) -> None:
        self.assertIn(
            "navigation-label-mismatch", self._codes("# X\n\n[`a/`](a/spec.md)\n")
        )

    def test_folder_label_naming_another_folder_fails(self) -> None:
        self.assertIn(
            "navigation-label-mismatch", self._codes("# X\n\n[`c/`](a/README.md)\n")
        )

    def test_untracked_tree_is_reported_not_passed(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            run_mode,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            (root / "docs/x/a").mkdir(parents=True)
            (root / "docs/x/README.md").write_text("# X\n", encoding="utf-8")
            codes = {
                f.code
                for f in run_mode(
                    "navigation",
                    build_document_graph([root / "docs/x/README.md"], repo_root=root),
                )
            }
        self.assertEqual({"navigation-tree-unavailable"}, codes)

    def test_placeholder_only_directory_is_a_router_child(self) -> None:
        self.assertEqual(set(), self._codes("# X\n\n[c](c/)\n"))


class LanguageModeTests(unittest.TestCase):
    """Every document reads in its declared language."""

    KOREAN = (
        "# X\n\n## Overview\n\n이 디렉터리는 요구사항 문서를 모아 두는 공간이며, "
        "각 문서의 목적과 작성 방법을 한국어로 안내합니다.\n"
    )
    ENGLISH = (
        "# X\n\n## Overview\n\nThis directory collects requirement documents "
        "and explains the purpose and authoring flow of each one.\n"
    )

    def _codes(self, files: dict[str, str]) -> dict[str, set[str]]:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            run_mode,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            for relative, text in files.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            findings = run_mode(
                "language",
                build_document_graph([root / name for name in files], repo_root=root),
            )
        result: dict[str, set[str]] = {}
        for finding in findings:
            result.setdefault(finding.path, set()).add(finding.code)
        return result

    def test_english_readme_fails_and_korean_readme_passes(self) -> None:
        self.assertEqual(
            {"docs/01.requirements/README.md": {"document-language-mismatch"}},
            self._codes({"docs/01.requirements/README.md": self.ENGLISH}),
        )
        self.assertEqual(
            {}, self._codes({"docs/01.requirements/README.md": self.KOREAN})
        )

    def test_frozen_and_generated_readmes_are_not_judged(self) -> None:
        self.assertEqual(
            {},
            self._codes(
                {
                    "docs/98.archive/retired/05.operations/x/README.md": self.ENGLISH,
                    ".claude/README.md": self.ENGLISH,
                }
            ),
        )

    def test_non_readme_documents_are_judged_by_their_profile(self) -> None:
        """The whole corpus, not only READMEs, reads in its language."""

        self.assertEqual(
            {"docs/05.operations/01.guides/0001-x.md": {"document-language-mismatch"}},
            self._codes({"docs/05.operations/01.guides/0001-x.md": self.ENGLISH}),
        )
        self.assertEqual(
            {
                "docs/00.workspace/02.architecture/02.decisions/0001-x.md": {
                    "document-language-mismatch"
                }
            },
            self._codes(
                {
                    "docs/00.workspace/02.architecture/02.decisions/0001-x.md": self.KOREAN
                }
            ),
        )
        self.assertEqual(
            {},
            self._codes(
                {
                    "docs/05.operations/01.guides/0001-x.md": self.KOREAN,
                    "docs/00.workspace/02.architecture/02.decisions/0001-x.md": (
                        self.ENGLISH
                    ),
                }
            ),
        )

    def test_frozen_non_readme_records_are_not_judged(self) -> None:
        self.assertEqual(
            {},
            self._codes(
                {"docs/98.archive/retired/05.operations/guides/0001-x.md": self.ENGLISH}
            ),
        )


class RetiredPackageLinkTests(unittest.TestCase):
    """A terminal Task may keep a link into a package whose number is retired."""

    TASK = (
        "---\ntitle: Fixture\ntype: sdlc/task\nstatus: {status}\n---\n"
        "# Fixture\n\n[gone](../../{target}/spec.md)\n"
    )

    def _codes(
        self, bodies: dict[str, str], *, registry: bool | str = True
    ) -> list[str]:
        import json

        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )
        from scripts.lib.document_governance.registry import DEFAULT_REGISTRY

        spec = importlib.util.spec_from_file_location("agent_home_retired", CLI)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            if registry:
                raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
                # These spaces issue no number; issue 0001 (retired) and
                # 0002 (the live fixture package).
                for space in ("spec", "data"):
                    entry = raw["identity_spaces"][space]
                    entry["high_water"] = max(entry["high_water"], 2)
                    entry["next_number"] = entry["high_water"] + 1
                    entry["reserved_history"] = [1]
                path = root / "docs/99.templates/registry.json"
                path.parent.mkdir(parents=True)
                text = json.dumps(raw)
                path.write_text(
                    text if registry is True else registry, encoding="utf-8"
                )
            for relative, body in bodies.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding="utf-8")
            track_repository(root)
            graph = build_document_graph(module._paths(root), repo_root=root)
            return [finding.code for finding in check_alignment(graph)]

    def _task(self, status: str, target: str) -> dict[str, str]:
        return {
            "docs/03.specs/0002-live/01.tasks/tsk-0001-a.md": self.TASK.format(
                status=status, target=target
            )
        }

    def test_a_terminal_task_link_into_a_reserved_package_is_excused(self) -> None:
        self.assertNotIn(
            "missing-link-target", self._codes(self._task("completed", "0001-gone"))
        )

    DATA_TASK = (
        "---\ntitle: Fixture\ntype: sdlc/task\nstatus: {status}\n---\n"
        "# Fixture\n\n[gone](../../../90.references/data/{target}/README.md)\n"
    )

    def test_a_terminal_task_link_into_a_reserved_data_package_is_excused(
        self,
    ) -> None:
        cases = (
            ("completed", "0001-gone", False),
            ("in-progress", "0001-gone", True),
            ("completed", "0002-gone", True),
        )
        for status, target, reported in cases:
            with self.subTest(status=status, target=target):
                codes = self._codes(
                    {
                        "docs/03.specs/0002-live/01.tasks/tsk-0001-a.md": (
                            self.DATA_TASK.format(status=status, target=target)
                        )
                    }
                )
                self.assertEqual(reported, "missing-link-target" in codes)

    MULTI_ITEM = (
        "---\ntitle: Fixture\ntype: sdlc/task\n---\n# Fixture\n\n"
        "## Work Log\n\n### Execution Items\n\n"
        "| Item | Work Unit | Scope | Owner | Status | Blocker |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| A | W1 | a | @o | completed | - |\n"
        "| B | W2 | b | @o | {second} | - |\n\n"
        "[gone](../../0001-gone/spec.md)\n"
    )

    def test_a_row_derived_status_decides_a_multi_item_task(self) -> None:
        import json

        from scripts.lib.document_governance.registry import DEFAULT_REGISTRY

        # Package 0002 reads the recorded six-column Execution Items through a
        # Registry whose recorded packages end before 0271; the current
        # Registry reads the five-column core form there.
        recorded = recorded_registry_document(
            json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        )
        recorded["identity_spaces"]["spec"]["reserved_history"] = [1]
        core = self.MULTI_ITEM.replace(
            "| Item | Work Unit | Scope | Owner | Status | Blocker |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| A | W1 | a | @o | completed | - |\n"
            "| B | W2 | b | @o | {second} | - |\n",
            "| Item | Work Unit | Owner | Status | Blocker |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| A | W1 | @o | completed | - |\n"
            "| B | W2 | @o | {second} | - |\n",
        )
        self.assertNotEqual(self.MULTI_ITEM, core)
        for second, excused in (("completed", True), ("in-progress", False)):
            for label, body, registry in (
                ("recorded", self.MULTI_ITEM, json.dumps(recorded)),
                ("core", core, True),
            ):
                with self.subTest(second=second, form=label):
                    codes = self._codes(
                        {
                            "docs/03.specs/0002-live/01.tasks/tsk-0001-a.md": (
                                body.format(second=second)
                            )
                        },
                        registry=registry,
                    )
                    self.assertEqual(not excused, "missing-link-target" in codes)

    def test_a_malformed_registry_exempts_nothing(self) -> None:
        from scripts.lib.document_governance import links

        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            path = root / "docs/99.templates/registry.json"
            path.parent.mkdir(parents=True)
            path.write_text("{", encoding="utf-8")
            registry = links._checked_root_registry(root)
        self.assertIsNone(registry)
        self.assertEqual(frozenset(), links._reserved_spec_numbers(registry))
        node = links.DocumentNode(
            path=pathlib.PurePosixPath(
                "docs/03.specs/0002-live/01.tasks/tsk-0001-a.md"
            ),
            text=self.TASK.format(status="completed", target="0001-gone"),
            metadata={"status": "completed"},
            headings=(),
        )
        self.assertFalse(links._is_terminal_task(node, registry))

    def test_every_other_missing_package_link_still_fails(self) -> None:
        cases = {
            "editable task": (self._task("in-progress", "0001-gone"), True),
            "unreserved number": (self._task("completed", "0003-gone"), True),
            "no registry": (self._task("completed", "0001-gone"), False),
            "outside Stage 03": (
                {
                    "docs/03.specs/0002-live/01.tasks/tsk-0001-a.md": (
                        self.TASK.format(status="completed", target="../../0001-gone")
                    )
                },
                True,
            ),
            "self-declared task": (
                {
                    "docs/03.specs/0002-live/notes.md": (
                        "---\ntitle: Fixture\ntype: sdlc/task\nstatus: completed\n"
                        "---\n# Fixture\n\n[gone](../0001-gone/spec.md)\n"
                    )
                },
                True,
            ),
        }
        for name, (bodies, registry) in cases.items():
            with self.subTest(case=name):
                self.assertIn(
                    "missing-link-target", self._codes(bodies, registry=registry)
                )


class MovedWorkspacePolicyLinkTests(RetiredPackageLinkTests):
    """A terminal Task keeps a link to a policy that moved to docs/00.workspace."""

    POLICY = "docs/00.workspace/03.process/0006-sdlc.md"
    LINK = "---\ntitle: Fixture\ntype: sdlc/task\nstatus: {status}\n---\n# Fixture\n\n[sdlc](../../../../.agents/governance/{name}.md{fragment})\n"

    def _moved(self, status: str, name: str = "sdlc", fragment: str = "") -> list[str]:
        return self._codes(
            {
                self.POLICY: "# SDLC\n\n## Sequence\n",
                "docs/03.specs/0002-live/01.tasks/tsk-0001-a.md": self.LINK.format(
                    status=status, name=name, fragment=fragment
                ),
            }
        )

    def test_a_terminal_task_link_to_a_moved_policy_resolves(self) -> None:
        for fragment in ("", "#sequence"):
            with self.subTest(fragment=fragment):
                codes = self._moved("completed", fragment=fragment)
                self.assertNotIn("missing-link-target", codes)
                self.assertNotIn("missing-link-anchor", codes)

    def test_the_moved_anchor_is_still_checked(self) -> None:
        self.assertIn("missing-link-anchor", self._moved("completed", fragment="#gone"))

    def test_an_editable_task_or_an_unmoved_name_still_fails(self) -> None:
        self.assertIn("missing-link-target", self._moved("in-progress"))
        self.assertIn("missing-link-target", self._moved("completed", name="gone"))


class FencedCommandPathTests(unittest.TestCase):
    """A fenced command must name repository paths a reader can actually open."""

    def _findings(self, bodies: dict[str, str], registry=None) -> list:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_commands,
        )

        spec = importlib.util.spec_from_file_location("agent_home_commands", CLI)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for relative, body in bodies.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding="utf-8")
            track_repository(root)
            paths = module._paths(root)
            return check_commands(
                build_document_graph(paths, repo_root=root, registry=registry)
            )

    def test_command_naming_a_present_path_is_accepted(self) -> None:
        findings = self._findings(
            {
                "scripts/run.sh": "#!/usr/bin/env bash\n",
                "README.md": "```bash\nbash scripts/run.sh\n```\n",
            }
        )
        self.assertEqual([], findings)

    def test_command_naming_an_absent_path_is_reported(self) -> None:
        findings = self._findings(
            {
                "scripts/keep.sh": "",
                "README.md": "```bash\nbash scripts/gone.sh\n```\n",
            }
        )
        self.assertEqual(1, len(findings))
        self.assertEqual("document-command-path-missing", findings[0].code)
        self.assertEqual("README.md:2", findings[0].path)
        self.assertIn("scripts/gone.sh", findings[0].message)

    def test_command_check_reuses_registry_for_path_classification(self) -> None:
        from scripts.lib.document_governance import registry

        with mock.patch.object(
            registry, "load_registry", wraps=registry.load_registry
        ) as repeated_load:
            findings = self._findings(
                {
                    "scripts/keep.sh": "",
                    "README.md": "```bash\nbash scripts/gone.sh\n```\n",
                    "docs/readme.md": "# Also tracked\n",
                }
            )
        self.assertEqual(1, len(findings))
        repeated_load.assert_not_called()

    def test_only_a_terminal_task_body_may_name_a_retired_script(self) -> None:
        task = (
            "---\ntitle: Fixture\ntype: sdlc/task\nstatus: {status}\n---\n"
            "# Fixture\n\n```bash\nbash scripts/gone.sh\n```\n"
        )
        for status, expected in (("completed", 0), ("in-progress", 1)):
            with self.subTest(status=status):
                findings = self._findings(
                    {
                        "scripts/keep.sh": "",
                        "docs/03.specs/0001-a/01.tasks/tsk-0001-a.md": task.format(
                            status=status
                        ),
                    }
                )
                self.assertEqual(expected, len(findings))

    def test_a_multi_item_task_is_exempt_only_when_every_item_is_terminal(
        self,
    ) -> None:
        task = (
            "---\ntitle: Fixture\ntype: sdlc/task\n---\n"
            "# Fixture\n\n## Work Log\n\n### Execution Items\n\n"
            "| Item | Work Unit | Scope | Owner | Status | Blocker |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| I1 | W1 | a | @o | completed | - |\n"
            "| I2 | W2 | b | @o | {second} | - |\n\n"
            "```bash\nbash scripts/gone.sh\n```\n"
        )
        core = (
            "---\ntitle: Fixture\ntype: sdlc/task\n---\n"
            "# Fixture\n\n## Work Log\n\n### Execution Items\n\n"
            "| Item | Work Unit | Owner | Status | Blocker |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| I1 | W1 | @o | completed | - |\n"
            "| I2 | W2 | @o | {second} | - |\n\n"
            "```bash\nbash scripts/gone.sh\n```\n"
        )
        # Package 0001 reads the recorded six-column form through a Registry
        # whose recorded packages end before 0271; the current one reads core.
        for second, expected in (("completed", 0), ("in-progress", 1)):
            for label, body, registry in (
                ("recorded", task, recorded_registry()),
                ("core", core, None),
            ):
                with self.subTest(second=second, form=label):
                    findings = self._findings(
                        {
                            "scripts/keep.sh": "",
                            "docs/03.specs/0001-a/01.tasks/tsk-0001-a.md": (
                                body.format(second=second)
                            ),
                        },
                        registry,
                    )
                    self.assertEqual(expected, len(findings))

    def test_a_self_declared_task_outside_the_task_path_is_not_exempt(self) -> None:
        body = (
            "---\ntitle: Fixture\ntype: sdlc/task\nstatus: completed\n---\n"
            "# Fixture\n\n```bash\nbash scripts/gone.sh\n```\n"
        )
        findings = self._findings(
            {"scripts/keep.sh": "", "docs/03.specs/0001-a/notes.md": body}
        )
        self.assertEqual(1, len(findings))

    def test_operator_created_secret_files_are_not_repository_artifacts(self) -> None:
        findings = self._findings(
            {
                "secrets/.gitkeep": "",
                "README.md": "```bash\ncat secrets/db_password\n```\n",
            }
        )
        self.assertEqual([], findings)

    def test_private_lab_env_file_is_not_a_repository_artifact(self) -> None:
        findings = self._findings(
            {
                "labs/.env.example": "",
                "README.md": "```bash\ndocker compose --env-file labs/.env config\n```\n",
            }
        )
        self.assertEqual([], findings)

    def test_illustrative_marker_exempts_its_own_block_only(self) -> None:
        body = (
            "```bash\n# doc-paths: illustrative\nls docs/03.specs/0158-example/spec.md\n```\n"
            "\n```bash\nbash scripts/gone.sh\n```\n"
        )
        findings = self._findings(
            {"docs/README.md": "# Docs\n", "scripts/keep.sh": "", "README.md": body}
        )
        self.assertEqual(1, len(findings))
        self.assertEqual("README.md:7", findings[0].path)

    def test_only_command_fences_and_non_comment_lines_are_scanned(self) -> None:
        body = (
            "```python\nopen('scripts/gone.sh')\n```\n"
            "\n```bash\n# see scripts/also-gone.sh for detail\n```\n"
        )
        self.assertEqual([], self._findings({"scripts/keep.sh": "", "README.md": body}))

    def test_placeholder_tokens_are_not_treated_as_paths(self) -> None:
        body = "```bash\nbash scripts/${NAME}.sh docs/<slug>/spec.md tests/*.py\n```\n"
        self.assertEqual(
            [],
            self._findings(
                {
                    "scripts/keep.sh": "",
                    "docs/README.md": "# Docs\n",
                    "tests/keep.py": "",
                    "README.md": body,
                }
            ),
        )


class ManagedDiagramTests(unittest.TestCase):
    def test_a_broken_block_is_reported(self):
        from scripts.lib.document_governance.links import managed_diagram_findings

        source = 'flowchart LR\n  a["A"] ==> b["B"]'
        digest = hashlib.sha256(source.encode()).hexdigest()
        folder = "docs/00.workspace/02.architecture/03.diagrams"
        row = "#### Diagrams\n\n| id | what | document | section |\n"
        image = {f"{folder}/x.svg": f'<svg data-mermaid-sha256="{digest}"/>'}

        def block(body=source, name="x", kind="architecture", up=""):
            return (
                f'<!-- DIAGRAM:START id="{name}" type="{kind}"\nmermaid:\n{body}\n-->\n'
                f"![X]({up or '02.architecture/'}03.diagrams/{name}.svg)\n"
                "<!-- DIAGRAM:END -->\n"
            )

        def check(text, images=image, path="docs/00.workspace/a.md", rows=None):
            readme = row + (rows if rows is not None else "| `x` | w | d | S |\n")
            found = managed_diagram_findings(
                {path: text, "docs/00.workspace/README.md": readme}, images
            )
            return " ".join(item.message for item in found)

        titled = "## S\n\n" + block()
        self.assertEqual(check(titled), "")
        self.assertIn("row of x", check(titled, rows=""))
        self.assertIn("row of x", check(titled, rows="| `x` | w | d | T |\n"))
        self.assertIn("row of y", check(titled, rows="| `y` | w | d | S |\n"))
        self.assertIn("without a managed", check(titled + "```mermaid\na\n```\n"))
        self.assertIn("unknown type", check(block(kind="other")))
        area = "docs/00.workspace/02.architecture/"
        for heading, kind, message in (
            ("구성 요소와 인터페이스", "architecture", ""),
            ("구성 요소와 인터페이스", "context", "type context is in the section"),
        ):
            found = check(
                f"## {heading}\n\n" + block(kind=kind, up="../"),
                path=area + "01.descriptions/0001-a.md",
                rows=f"| `x` | w | d | {heading} |\n",
            )
            self.assertEqual(bool(message), bool(found), found)
            self.assertIn(message, found)
        decision = check(block(up="../"), path=area + "02.decisions/0001-a.md")
        self.assertIn("in a decision", decision)
        plain = "![X](../03.diagrams/x.svg)\n"
        for shown in (plain, "- " + plain, "![X\nY](../03.diagrams/x.svg)\n"):
            self.assertIn(
                "an image without",
                check(shown, path=area + "02.decisions/0001-a.md"),
            )
        self.assertNotIn("an image without", check(titled + "`![X](x.svg)`\n"))
        for prefix in ("> ", "- "):
            quoted = f"{prefix}```mermaid\n{prefix}a\n{prefix}```\n"
            self.assertIn("without a managed", check(titled + quoted))
        example = "````markdown\n```mermaid\na\n```\n````\n"
        self.assertEqual("", check(titled + example))
        self.assertIn("not redrawn", check(block(source + "\n  b ==> a")))
        self.assertIn("ends its comment", check(block('a["A"] --> b["B"]')))
        self.assertIn("malformed", check(block().replace("DIAGRAM:END", "END")))
        self.assertIn("repeated", check(block() + block()))
        self.assertIn("does not show", check(block(name="y"), {}))
        self.assertIn("no document shows it", check("text"))
        self.assertIn("does not show", check(block(), path="docs/02.architecture/a.md"))
        self.assertIn("outside the stages", check(block(), path="docs/03.specs/a.md"))
        nodes = "\n".join(f'  n{i}["N"] ==> m{i}["M"]' for i in range(4))
        framed = '\n  subgraph s["Frame"]\n  o["O"]\n  end'
        self.assertNotIn("more than nine", check(block(source + framed)))
        nodes = "flowchart LR\n" + nodes + '\n  o["O"]'
        self.assertNotIn("more than nine", check(block(nodes + framed)))
        self.assertIn("more than nine", check(block(nodes + "\n  o ==> bare")))
        for loose in ("a[Old] ==> b", "a ==>|old_net| b", "a == old ==> b"):
            text = check(block("flowchart LR\n  " + loose))
            self.assertIn("without quotes", text)
        for part in ("@import 'x'", "URL(https://x)", '<a href = "//x"/>'):
            loads = {k: v + part for k, v in image.items()}
            self.assertIn("loads another", check(block(), loads))
        stray = {**image, "docs/05.operations/y.png": ""}
        self.assertIn("no document shows it", check(block(), stray))

    def test_names_and_ports_must_occur_in_the_sources(self):
        from scripts.lib.document_governance.links import managed_diagram_findings

        source = 'flowchart LR\n  a["my-app<br/>:8080"] ==>|"app_net"| b["Store"]'
        digest = hashlib.sha256(source.encode()).hexdigest()
        image = "docs/00.workspace/02.architecture/03.diagrams/x.svg"

        def check(compose, figure="my-app", sources=' sources="c.yml"'):
            text = (
                f'<!-- DIAGRAM:START id="x" type="architecture"{sources}\nmermaid:\n'
                f"{source}\n-->\n![X](02.architecture/03.diagrams/x.svg)\n"
                "<!-- DIAGRAM:END -->\n"
            )
            found = managed_diagram_findings(
                {
                    "docs/00.workspace/a.md": "## S\n" + text,
                    "docs/00.workspace/README.md": "#### Diagrams\n| `x` | w | d | S |\n",
                },
                {image: f'<svg data-mermaid-sha256="{digest}">{figure}</svg>'},
                {"c.yml": compose}.get,
            )
            return " ".join(item.message for item in found)

        good = "my-app:\n  ports: ['${P:-8080}']\n  networks: [app_net]\n"
        self.assertEqual("", check(good))
        self.assertEqual("", check(good.replace("my-app:", "h: ${H:-my-app}")))
        self.assertIn("sources: app_net", check(good.replace("app_net", "app_net2")))
        self.assertIn("sources: my-app", check("# my-app\n" + good[7:]))
        self.assertIn("sources: 8080", check(good.replace("8080", "18080")))
        self.assertIn("sources: 8080", check(good.replace("8080", "0") + "x: bd8080db"))
        for figure in ("other", "my-app-image", "not-my-app"):
            self.assertIn("not in its figure: my-app", check(good, figure=figure))
        self.assertIn("missing source", check(None))
        self.assertIn("not in its sources", check(good, sources=""))

    def test_only_tracked_regular_files_serve_as_sources(self):
        spec = importlib.util.spec_from_file_location(
            "check_document_links",
            pathlib.Path(__file__).resolve().parents[3]
            / "scripts/validation/check-document-links.py",
        )
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for name in ("good.yml", "untracked.yml", "binary.yml"):
                root.joinpath(name).write_bytes(b"\xff" * (name == "binary.yml"))
            root.joinpath("link.yml").symlink_to("good.yml")
            tracked = ("good.yml", "binary.yml", "link.yml")
            with (
                mock.patch.object(
                    cli,
                    "tracked_paths",
                    return_value=map(pathlib.PurePosixPath, tracked),
                ),
                mock.patch.object(
                    cli, "managed_diagram_findings", side_effect=lambda *args: args[2]
                ),
            ):
                read = cli._diagram_findings(root, mock.Mock(nodes=()))
            self.assertEqual("", read("good.yml"))
            self.assertIsNotNone(read("binary.yml"))
            for name in ("untracked.yml", "link.yml", "../good.yml", "/etc/hostname"):
                self.assertIsNone(read(name))


if __name__ == "__main__":
    unittest.main()


class LinkTypeTitleTests(unittest.TestCase):
    """documentation-protocol.md Link types: the link title carries the type;
    an untitled link is normative or navigation."""

    SHA = "0123456789abcdef0123456789abcdef01234567"

    def codes(self, body: str) -> set[str]:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "docs/03.specs/0001-example/spec.md"
            target = root / "docs/03.specs/0001-example/plan.md"
            source.parent.mkdir(parents=True)
            target.write_text("# Plan\n", encoding="utf-8")
            source.write_text(f"# Spec\n\n{body}\n", encoding="utf-8")
            graph = build_document_graph([source, target], repo_root=root)
            return {finding.code for finding in check_alignment(graph)}

    def test_untitled_and_typed_links_pass(self) -> None:
        url = f"https://github.com/o/r/blob/{self.SHA}/docs/x.md"
        for body in (
            "[Plan](plan.md)",
            '[Plan](plan.md "normative")',
            "[Plan](plan.md 'navigation')",
            '[Plan](plan.md "historical")',
            f'[Run]({url} "evidence")',
        ):
            with self.subTest(body=body):
                self.assertFalse(
                    {"link-type-unknown", "link-evidence-unpinned"} & self.codes(body)
                )

    def test_semantic_relations_are_distinct_from_legacy_link_categories(self) -> None:
        for relation in (
            "requires",
            "designs",
            "implements",
            "verifies",
            "operates",
            "defines",
            "cites",
        ):
            with self.subTest(relation=relation):
                self.assertEqual(set(), self.codes(f'[Plan](plan.md "{relation}")'))
        self.assertIn(
            "link-evidence-unpinned", self.codes('[Plan](plan.md "verifies evidence")')
        )
        self.assertEqual(set(), self.codes('[Plan](plan.md "requires normative")'))

    def test_external_citation_does_not_grant_normative_authority_or_fetch_http(
        self,
    ) -> None:
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("HTTP")):
            self.assertEqual(
                set(), self.codes('[Source](https://example.invalid/standard "cites")')
            )
        self.assertIn(
            "link-relation-authority", self.codes('[Plan](plan.md "cites normative")')
        )
        self.assertIn(
            "link-relation-external",
            self.codes('[Owner](https://example.invalid/standard "requires")'),
        )

    def test_ambiguous_semantic_title_does_not_gain_a_default_relation(self) -> None:
        for title in ("requires cites", "requires normative navigation", "requres"):
            with self.subTest(title=title):
                self.assertIn(
                    "link-type-unknown", self.codes(f'[Plan](plan.md "{title}")')
                )

    def test_an_unknown_type_is_rejected(self) -> None:
        self.assertIn("link-type-unknown", self.codes('[Plan](plan.md "normtive")'))

    def test_an_unpinned_evidence_link_is_rejected(self) -> None:
        for body in (
            '[Plan](plan.md "evidence")',
            '[Run](https://github.com/o/r/blob/main/docs/x.md "evidence")',
        ):
            with self.subTest(body=body):
                self.assertIn("link-evidence-unpinned", self.codes(body))

    def test_wrapped_bracketed_and_reference_links_are_checked(self) -> None:
        for body, code in (
            ('[Run\nlog](plan.md "evidence")', "link-evidence-unpinned"),
            ('[Plan](plan.md\n"normtive")', "link-type-unknown"),
            ('[See [Plan]](plan.md "normtive")', "link-type-unknown"),
            ('[r]: plan.md "evidence"\n\nUse [r].', "link-evidence-unpinned"),
            ("[r]: plan.md 'normtive'\n\nUse [r].", "link-type-unknown"),
        ):
            with self.subTest(body=body):
                self.assertIn(code, self.codes(body))

    def test_titles_in_code_are_not_links(self) -> None:
        for body in (
            '`[Plan](plan.md "normtive")`',
            '```\n[Plan](plan.md "normtive")\n```',
            '<!-- [Plan](plan.md "normtive") -->',
        ):
            with self.subTest(body=body):
                self.assertNotIn("link-type-unknown", self.codes(body))

    def test_the_types_are_the_registry_link_types(self) -> None:
        import json

        from scripts.lib.document_governance.links import LINK_TYPES
        from scripts.lib.document_governance.registry import DEFAULT_REGISTRY

        common = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))["common"]
        self.assertEqual(set(common["link_types"]), set(LINK_TYPES))


class RelationLookupTests(unittest.TestCase):
    """documentation-protocol.md Relations: reverse lookups and Change Impact
    are derived from the forward records, never kept by hand."""

    def lookup(self, files: dict[str, str], target: str) -> dict[str, tuple[str, ...]]:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            relation_lookup,
        )

        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            for name, body in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding="utf-8")
            graph = build_document_graph(
                [root / name for name in files], repo_root=root
            )
            return relation_lookup(graph, pathlib.PurePosixPath(target))

    SPEC = "---\nartifact_id: SPEC-0001\n---\n# Spec\n"
    PLAN = (
        '---\nartifact_id: SPEC-0001-PLAN-0001\nparent_ids:\n- "SPEC-0001"\n---\n'
        "# Plan\n\n[Spec](spec.md)\n"
    )
    TASK = (
        '---\nartifact_id: SPEC-0001-TSK-0001\nparent_ids:\n- "SPEC-0001-PLAN-0001"\n'
        "---\n# Task\n"
    )

    def test_children_consumers_and_transitive_impact(self) -> None:
        result = self.lookup(
            {
                "docs/s/spec.md": self.SPEC,
                "docs/s/plan.md": self.PLAN,
                "docs/s/tasks/tsk.md": self.TASK,
                "docs/s/readme.md": "# R\n\n[Plan](plan.md)\n",
            },
            "docs/s/spec.md",
        )
        self.assertEqual(result["children"], ("docs/s/plan.md",))
        self.assertEqual(result["consumers"], ("docs/s/plan.md",))
        self.assertEqual(
            result["impact"],
            ("docs/s/plan.md", "docs/s/readme.md", "docs/s/tasks/tsk.md"),
        )

    def test_non_normative_titled_links_are_not_consumers(self) -> None:
        for title in ("navigation", "historical", "evidence"):
            with self.subTest(title=title):
                result = self.lookup(
                    {
                        "docs/s/spec.md": self.SPEC,
                        "docs/s/note.md": f'# N\n\n[Spec](spec.md "{title}")\n',
                    },
                    "docs/s/spec.md",
                )
                self.assertEqual(result["consumers"], ())
                self.assertEqual(result["impact"], ())

    def test_citations_never_become_consumers_but_named_dependencies_do(self) -> None:
        result = self.lookup(
            {
                "docs/s/spec.md": self.SPEC,
                "docs/s/citation.md": '[Spec](spec.md "cites")\n',
                "docs/s/requirement.md": '[Spec](spec.md "requires")\n',
                "docs/s/verification.md": '[Spec](spec.md "verifies")\n',
                "docs/s/navigation.md": '[Spec](spec.md "requires navigation")\n',
            },
            "docs/s/spec.md",
        )
        self.assertEqual(
            ("docs/s/requirement.md", "docs/s/verification.md"), result["consumers"]
        )

    def test_each_repeated_reference_preserves_its_non_authoritative_title(
        self,
    ) -> None:
        for title in (
            "cites",
            "navigation",
            "historical",
            "evidence",
            "requires navigation",
            "verifies evidence",
        ):
            with self.subTest(title=title):
                result = self.lookup(
                    {
                        "docs/s/spec.md": self.SPEC,
                        "docs/s/citation.md": (
                            "[First][ref]\n\n[Second][ref]\n\n[ref][] and [ref].\n\n"
                            f'[ref]: spec.md "{title}"\n'
                        ),
                    },
                    "docs/s/spec.md",
                )
                self.assertEqual((), result["consumers"])
                self.assertEqual((), result["impact"])

    def test_inbound_semantics_preserve_the_independent_legacy_category(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            inbound_link_lookup,
        )
        from scripts.lib.document_governance.registry import load_registry

        files = {
            "spec.md": self.SPEC,
            "requires.md": '[Spec](spec.md "requires normative")',
            "verifies.md": '[Spec](spec.md "verifies")',
            "cites.md": '[Spec](spec.md "cites")',
            "invalid-authority.md": '[Spec](spec.md "cites normative")',
        }
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            for name, body in files.items():
                (root / name).write_text(body)
            graph = build_document_graph(
                [root / name for name in files], repo_root=root
            )
            result = inbound_link_lookup(
                graph, pathlib.PurePosixPath("spec.md"), load_registry()
            )
        self.assertEqual(("requires.md",), result.get("inbound_requires"))
        self.assertEqual(("verifies.md",), result.get("inbound_verifies"))
        self.assertEqual(
            ("cites.md", "invalid-authority.md"), result.get("inbound_cites")
        )
        self.assertEqual(("requires.md",), result["inbound_normative"])
        self.assertEqual((), result["inbound_untitled"])

    def test_a_normative_title_or_a_second_untitled_link_still_consumes(self) -> None:
        result = self.lookup(
            {
                "docs/s/spec.md": self.SPEC,
                "docs/s/a.md": '# A\n\n[Spec](spec.md "normative")\n',
                "docs/s/b.md": (
                    '# B\n\n[Spec](spec.md "historical") and [again](spec.md)\n'
                ),
            },
            "docs/s/spec.md",
        )
        self.assertEqual(result["consumers"], ("docs/s/a.md", "docs/s/b.md"))

    def test_successors_come_from_supersedes(self) -> None:
        result = self.lookup(
            {
                "docs/s/spec.md": self.SPEC,
                "docs/s/new.md": '---\nartifact_id: SPEC-0002\nsupersedes:\n- "SPEC-0001"\n---\n# New\n',
            },
            "docs/s/spec.md",
        )
        self.assertEqual(result["successors"], ("docs/s/new.md",))

    def test_folder_links_reach_the_readme_and_self_links_do_not_count(self) -> None:
        result = self.lookup(
            {
                "docs/s/README.md": "# S\n\n[Self](README.md) [Here](./)\n",
                "docs/a.md": "# A\n\n[S](s/)\n",
            },
            "docs/s/README.md",
        )
        self.assertEqual(result["consumers"], ("docs/a.md",))

    def test_successors_stay_out_of_impact_and_ids_may_be_absent(self) -> None:
        result = self.lookup(
            {
                "docs/s/spec.md": self.SPEC,
                "docs/s/new.md": '---\nsupersedes:\n- "SPEC-0001"\n---\n# New\n',
                "docs/s/plain.md": "# Plain\n",
            },
            "docs/s/spec.md",
        )
        self.assertEqual(result["successors"], ("docs/s/new.md",))
        self.assertEqual(result["impact"], ())

    def test_an_escaped_titled_link_does_not_hide_an_untitled_one(self) -> None:
        result = self.lookup(
            {
                "docs/s/spec.md": self.SPEC,
                "docs/s/b.md": '# B\n\n\\[x](spec.md "evidence") [Spec](spec.md)\n',
            },
            "docs/s/spec.md",
        )
        self.assertEqual(result["consumers"], ("docs/s/b.md",))

    def test_inbound_inventory_keeps_each_link_type_and_missing_type(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            inbound_link_lookup,
        )
        from scripts.lib.document_governance.registry import load_registry

        files = {
            "spec.md": self.SPEC,
            "norm.md": '[Spec](spec.md "normative")',
            "nav.md": '[Spec][s]\n\n[s]: spec.md "navigation"\n',
            "nav-wrapped.md": '[Spec](spec.md\n    "navigation")',
            "old.md": "[Spec](<spec.md> (historical)) and [again](spec.md)",
            "old-shortcut.md": '[s]\n\n[s]: spec.md "historical"\n',
            "evidence.md": '[Spec](spec.md "evidence")',
            "pinned.md": (
                f'[Spec](https://github.com/o/r/blob/{LinkTypeTitleTests.SHA}/spec.md "evidence")'
            ),
            "unknown.md": '[Spec](spec.md "other")',
            "example.md": '```\n[Spec](spec.md "navigation")\n```',
        }
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            for name, body in files.items():
                (root / name).write_text(body, encoding="utf-8")
            graph = build_document_graph(
                [root / name for name in files], repo_root=root
            )
            result = inbound_link_lookup(
                graph, pathlib.PurePosixPath("spec.md"), load_registry()
            )

        self.assertEqual(
            result,
            {
                "inbound_evidence": ("evidence.md",),
                "inbound_historical": ("old-shortcut.md", "old.md"),
                "inbound_navigation": ("nav-wrapped.md", "nav.md"),
                "inbound_normative": ("norm.md",),
                "inbound_untitled": ("old.md", "unknown.md"),
            },
        )

    def test_inbound_preflight_and_path_relation_survive_rename(self) -> None:
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
            inbound_link_lookup,
            relation_lookup,
        )
        from scripts.lib.document_governance.registry import load_registry

        registry = load_registry()
        old, new = map(pathlib.PurePosixPath, ("spec.md", "current.md"))
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            consumer = root / "plan.md"
            target = root / old
            target.write_text(self.SPEC, encoding="utf-8")
            source = self.PLAN.replace("(spec.md)", '(spec.md\n  "navigation")')
            source += '\n[Contract].\n\n[Contract]: spec.md "normative"\n'
            consumer.write_text(source, encoding="utf-8")
            before = build_document_graph([target, consumer], repo_root=root)
            self.assertEqual(
                inbound_link_lookup(before, old, registry)["inbound_navigation"],
                ("plan.md",),
            )
            moved = target.rename(root / new)
            stale = build_document_graph([moved, consumer], repo_root=root)
            self.assertEqual(
                2,
                sum(
                    finding.code == "missing-link-target"
                    for finding in check_alignment(stale)
                ),
            )
            self.assertEqual(relation_lookup(stale, new)["children"], ("plan.md",))
            consumer.write_text(source.replace(old.name, new.name), encoding="utf-8")
            corrected = build_document_graph([moved, consumer], repo_root=root)
            self.assertEqual([], check_alignment(corrected))
            self.assertEqual(
                inbound_link_lookup(corrected, new, registry)["inbound_navigation"],
                ("plan.md",),
            )
            self.assertEqual(relation_lookup(corrected, new)["children"], ("plan.md",))

    def test_deleting_a_linked_target_requires_the_current_references_to_change(
        self,
    ) -> None:
        from scripts.lib.document_governance.frontmatter import parse_frontmatter_text
        from scripts.lib.document_governance.links import (
            build_document_graph,
            check_alignment,
        )
        from scripts.lib.document_governance.registry import load_registry
        from tests.lib.document_governance.metadata._support import metadata

        package = pathlib.Path("docs/03.specs/0001-example")
        pinned = f'[Evidence](https://github.com/o/r/blob/{LinkTypeTitleTests.SHA}/spec.md "evidence")'
        historical = '[Former].\n\n[Former]: spec.md "historical"'
        profiles = metadata.build_registry_profiles(load_registry())
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            target = root / package / "spec.md"
            consumer = root / package / "plan.md"
            target.parent.mkdir(parents=True)
            target.write_text(self.SPEC, encoding="utf-8")
            source = (
                self.PLAN.replace("[Spec](spec.md)", historical) + f"\n\n{pinned}\n"
            )
            consumer.write_text(source, encoding="utf-8")
            self.assertEqual(
                [],
                check_alignment(
                    build_document_graph([target, consumer], repo_root=root)
                ),
            )
            target.unlink()
            stale = build_document_graph([consumer], repo_root=root)
            self.assertEqual(
                ["missing-link-target"], [item.code for item in check_alignment(stale)]
            )

            consumer.write_text(
                source.replace(historical, "Former spec.md."),
                encoding="utf-8",
            )
            corrected = build_document_graph([consumer], repo_root=root)
            self.assertEqual([], check_alignment(corrected))
            self.assertIn(pinned, corrected.nodes[0].text)

            record = metadata.Record(
                package / "plan.md",
                parse_frontmatter_text(corrected.nodes[0].text),
                "plan",
                frontmatter_present=True,
            )
            findings = metadata.validate_record(
                record, profiles, metadata.build_manifest([record])
            )
            self.assertIn("unresolved-parent", {item.code for item in findings})

    def test_cli_rejects_a_path_that_is_not_a_current_document(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                "scripts/validation/check-document-links.py",
                "--impact",
                "docs/no-such-document.md",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 2)
        self.assertIn("is not a current document", completed.stderr)

    def test_cli_reports_without_failing(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                "scripts/validation/check-document-links.py",
                "--impact",
                "docs/00.workspace/03.process/0006-sdlc.md",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("consumers:", completed.stdout)
        self.assertIn("impact:", completed.stdout)
        self.assertIn("inbound_navigation:", completed.stdout)
