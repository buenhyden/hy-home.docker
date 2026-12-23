from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import io
import itertools
import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import yaml

from scripts.lib.gate import ci_gate_adapters as adapters
from scripts.lib.gate import ci_gate_contract as contract
from scripts.validation import ci_gate_runner as runner
from tests.lib.gate.subprocess_support import root_owned_system_git_fixture

ROOT = pathlib.Path(__file__).resolve().parents[2]


REAL_SUBPROCESS_RUN = subprocess.run
REAL_SHUTIL_RMTREE = shutil.rmtree


def _invocation(
    gate_id: str,
    entrypoint: str,
    *,
    cwd: str = ".",
    allowed_env_keys: tuple[str, ...] = (),
) -> runner.GateInvocation:
    return runner.GateInvocation(
        gate_id=gate_id,
        entrypoint=pathlib.PurePosixPath(entrypoint),
        argv=(),
        cwd=pathlib.PurePosixPath(cwd),
        allowed_env_keys=allowed_env_keys,
        timeout_seconds=60,
    )


def _real_public_plan(
    selected_suites: tuple[str, ...],
    environ: dict[str, str],
) -> tuple[
    runner.GateInvocation,
    ...,
]:
    root = pathlib.Path(__file__).resolve().parents[2]
    document = contract.load_contract_document(root)
    gates = contract.parse_gate_registry(document, ".github/workflow-contract.yml")
    public = contract.parse_public_gate_contract(document)
    return runner.build_public_validation_plan(
        gates,
        contract.public_root_gate_ids(public, selected_suites),
        public,
        selected_suites,
        runner.derive_execution_context(environ),
    )


def build_public_plan(
    profile: str,
    context: runner.ExecutionContext,
    changed_paths: tuple[str, ...] = (),
) -> tuple[runner.GateInvocation, ...]:
    root = pathlib.Path(__file__).resolve().parents[2]
    document = contract.load_contract_document(root)
    gates = contract.parse_gate_registry(document, ".github/workflow-contract.yml")
    public = contract.parse_public_gate_contract(document)
    selected = contract.select_public_suites(public, profile, changed_paths)
    return runner.build_public_validation_plan(
        gates,
        contract.public_root_gate_ids(
            public,
            selected,
            changed_paths=changed_paths if profile == "changed" else None,
        ),
        public,
        selected,
        context,
        profile=profile,
    )


def _explained_identity(line: str) -> tuple[str, str, tuple[str, ...]]:
    _, entrypoint, gate_id, argv = line.split("\t")
    return gate_id, entrypoint, tuple(json.loads(argv))


def _invocation_identity(
    invocation: runner.GateInvocation,
) -> tuple[str, str, tuple[str, ...]]:
    return invocation.gate_id, invocation.entrypoint.as_posix(), invocation.argv


def _rebind_diff_gate(
    gates: contract.GateRegistry,
    entrypoint: pathlib.PurePosixPath,
    argv: tuple[str, ...] = (),
) -> contract.GateRegistry:
    return dataclasses.replace(
        gates,
        nodes=tuple(
            dataclasses.replace(node, entrypoint=entrypoint, argv=argv)
            if node.gate_id == "leaf.local-shell-syntax"
            else node
            for node in gates.nodes
        ),
    )


class CiGateRunnerContractTests(unittest.TestCase):
    @staticmethod
    def _git(root: pathlib.Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *arguments],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        )

    def _changed_path_repo(self, directory: pathlib.Path) -> pathlib.Path:
        repo = directory / "repo"
        repo.mkdir()
        self._git(repo, "init", "-q")
        self._git(repo, "config", "user.email", "t@example.com")
        self._git(repo, "config", "user.name", "Test")
        for relative in (
            "modified.txt",
            "deleted.txt",
            "rename-old.txt",
            "space name.txt",
        ):
            (repo / relative).write_text("before\n", encoding="utf-8")
        self._git(repo, "add", "-A")
        self._git(repo, "commit", "-qm", "seed")
        return repo

    def test_local_changed_paths_cover_real_git_snapshots(self) -> None:
        def modify(repo: pathlib.Path) -> None:
            (repo / "modified.txt").write_text("after\n", encoding="utf-8")

        def stage(repo: pathlib.Path) -> None:
            modify(repo)
            self._git(repo, "add", "modified.txt")

        def partially_stage(repo: pathlib.Path) -> None:
            stage(repo)
            (repo / "modified.txt").write_text("after again\n", encoding="utf-8")

        def add(repo: pathlib.Path) -> None:
            (repo / "added.txt").write_text("added\n", encoding="utf-8")

        def stage_add(repo: pathlib.Path) -> None:
            add(repo)
            self._git(repo, "add", "added.txt")

        def delete(repo: pathlib.Path) -> None:
            (repo / "deleted.txt").unlink()

        def stage_delete(repo: pathlib.Path) -> None:
            delete(repo)
            self._git(repo, "add", "deleted.txt")

        def rename(repo: pathlib.Path) -> None:
            target = repo / "scripts/rename-new.txt"
            target.parent.mkdir()
            (repo / "rename-old.txt").rename(target)

        def stage_rename(repo: pathlib.Path) -> None:
            target = repo / "scripts/rename-new.txt"
            target.parent.mkdir()
            self._git(repo, "mv", "rename-old.txt", target.relative_to(repo).as_posix())

        def modify_space(repo: pathlib.Path) -> None:
            (repo / "space name.txt").write_text("after\n", encoding="utf-8")

        def change_type(repo: pathlib.Path) -> None:
            (repo / "modified.txt").unlink()
            (repo / "modified.txt").symlink_to("deleted.txt")

        def stage_type(repo: pathlib.Path) -> None:
            change_type(repo)
            self._git(repo, "add", "modified.txt")

        cases = (
            ("unstaged", modify, ("modified.txt",)),
            ("staged", stage, ("modified.txt",)),
            ("partially-staged", partially_stage, ("modified.txt",)),
            ("unstaged-add", add, ("added.txt",)),
            ("staged-add", stage_add, ("added.txt",)),
            ("unstaged-delete", delete, ("deleted.txt",)),
            ("staged-delete", stage_delete, ("deleted.txt",)),
            ("unstaged-rename", rename, ("rename-old.txt", "scripts/rename-new.txt")),
            (
                "staged-rename",
                stage_rename,
                ("rename-old.txt", "scripts/rename-new.txt"),
            ),
            ("space", modify_space, ("space name.txt",)),
            ("unstaged-type", change_type, ("modified.txt",)),
            ("staged-type", stage_type, ("modified.txt",)),
        )
        for name, mutate, expected in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                repo = self._changed_path_repo(pathlib.Path(directory))
                mutate(repo)
                self.assertEqual(
                    expected,
                    runner.collect_changed_paths(repo, {"PATH": os.defpath}),
                )

        with tempfile.TemporaryDirectory() as directory:
            repo = self._changed_path_repo(pathlib.Path(directory))
            self.assertEqual(
                (), runner.collect_changed_paths(repo, {"PATH": os.defpath})
            )

    def test_local_paths_include_committed_branch_work_since_origin_main(self) -> None:
        # CI compares base...head, so committed branch work must
        # select the same suites locally; without origin/main (no push target)
        # the working-tree view stays, and the explain output names that base.
        environment = {"PATH": os.defpath}
        with tempfile.TemporaryDirectory() as directory:
            repo = self._changed_path_repo(pathlib.Path(directory))
            self._git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
            (repo / "modified.txt").write_text("branch commit\n", encoding="utf-8")
            self._git(repo, "commit", "-qam", "branch")
            (repo / "deleted.txt").write_text("second commit\n", encoding="utf-8")
            self._git(repo, "commit", "-qam", "second")
            # Every outgoing commit counts, not only the last one.
            self.assertEqual(
                ("deleted.txt", "modified.txt"),
                runner.collect_changed_paths(repo, environment),
            )
            git_environment = runner._changed_path_sources(repo, environment)[0]
            self.assertEqual(
                "merge-base", runner.local_lineage(repo, git_environment)[0]
            )
            self._git(repo, "update-ref", "-d", "refs/remotes/origin/main")
            self.assertEqual(
                ("no-origin", ""), runner.local_lineage(repo, git_environment)
            )
            self.assertEqual((), runner.collect_changed_paths(repo, environment))

    def test_push_from_a_reset_root_reads_the_whole_tree(self) -> None:
        # After the P17 reset GitHub's push `before` is the old main, which a
        # new parentless root cannot resolve: that push is an initial tree.
        # With a parent, an unresolvable `before` still fails closed.
        environment = {
            "PATH": os.defpath,
            "EVENT_NAME": "push",
            "PUSH_BEFORE_SHA": "c" * 40,
        }
        hosted = {
            **environment,
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "push",
        }
        with tempfile.TemporaryDirectory() as directory:
            repo = self._changed_path_repo(pathlib.Path(directory))
            self.assertEqual(
                ("deleted.txt", "modified.txt", "rename-old.txt", "space name.txt"),
                runner.collect_changed_paths(repo, environment),
            )
            self.assertIs(
                runner.ExecutionContext.PUSH_INITIAL,
                runner.derive_execution_context(hosted, root=repo),
            )
            self.assertIs(
                runner.ExecutionContext.PUSH, runner.derive_execution_context(hosted)
            )
            self._git(repo, "commit", "-q", "--allow-empty", "-m", "child")
            self.assertIs(
                runner.ExecutionContext.PUSH,
                runner.derive_execution_context(hosted, root=repo),
            )
            with self.assertRaises(runner.GateContractError):
                runner.collect_changed_paths(repo, environment)

    def test_shallow_or_grafted_head_is_not_a_reset_root(self) -> None:
        # A shallow boundary or a replace graft only looks parentless: an
        # unresolvable `before` there still fails closed.
        environment = {"PATH": os.defpath}
        with tempfile.TemporaryDirectory() as directory:
            repo = self._changed_path_repo(pathlib.Path(directory))
            self._git(repo, "commit", "-q", "--allow-empty", "-m", "child")
            clone = pathlib.Path(directory) / "shallow"
            self._git(
                pathlib.Path(directory),
                "clone",
                "-q",
                "--depth",
                "1",
                f"file://{repo}",
                str(clone),
            )
            self.assertFalse(runner._reset_root_push(clone, environment, "c" * 40))
            self._git(repo, "replace", "--graft", "HEAD")
            self.assertFalse(runner._reset_root_push(repo, environment, "c" * 40))

    def test_local_lineage_separates_first_states_from_errors(self) -> None:
        environment = {"PATH": os.defpath}
        with tempfile.TemporaryDirectory() as directory:
            base = pathlib.Path(directory)
            repo = self._changed_path_repo(base)
            git_environment = runner._changed_path_sources(repo, environment)[0]
            # A new parentless root shares no ancestor with origin/main: it is
            # an initial tree, not an empty diff.
            self._git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
            self._git(repo, "checkout", "-q", "--orphan", "new-root")
            self._git(repo, "commit", "-qm", "new root")
            self.assertEqual(
                ("unrelated", ""), runner.local_lineage(repo, git_environment)
            )
            self.assertEqual(
                ("deleted.txt", "modified.txt", "rename-old.txt", "space name.txt"),
                runner.collect_changed_paths(repo, environment),
            )
            # No tag exists anywhere here; selection never depends on tags.
            self.assertEqual("", self._git(repo, "tag", "--list").stdout)
            # An unborn branch keeps the staged and untracked view.
            empty = base / "empty"
            empty.mkdir()
            self._git(empty, "init", "-q")
            self.assertEqual(
                ("unborn", ""), runner.local_lineage(empty, git_environment)
            )
            # A broken origin/main ref is a real error, not a first state.
            (repo / ".git/refs/remotes/origin/main").write_text(
                "f" * 40 + "\n", encoding="utf-8"
            )
            with self.assertRaises(contract.GateContractError) as raised:
                runner.collect_changed_paths(repo, environment)
            self.assertEqual("ci-gate-changed-paths", raised.exception.code)

    def _image_pin_repo(self, directory: pathlib.Path) -> pathlib.Path:
        repo = directory / "repo"
        (repo / "infra/04-data/svc").mkdir(parents=True)
        (repo / "docs").mkdir()
        self._git(repo, "init", "-q")
        self._git(repo, "config", "user.email", "t@example.com")
        self._git(repo, "config", "user.name", "Test")
        old = "svc:1.0@sha256:" + "a" * 64
        (repo / "infra/04-data/svc/docker-compose.yml").write_text(
            f"services:\n  svc:\n    image: {old}\n    ports:\n      - 80\n",
            encoding="utf-8",
        )
        (repo / "infra/tech-stack.versions.json").write_text(
            json.dumps({"svc": old}) + "\n", encoding="utf-8"
        )
        (repo / "docs/readme.md").write_text("svc docs\n", encoding="utf-8")
        self._git(repo, "add", "-A")
        self._git(repo, "commit", "-qm", "seed")
        self._git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        return repo

    def test_image_pin_change_requires_image_lines_and_closed_consumers(self) -> None:
        route = contract.ImagePinRoute(
            ("infra/",),
            "docker-compose.yml",
            ("infra/tech-stack.versions.json",),
            ("leaf.repository-integrity-regressions",),
        )
        compose = "infra/04-data/svc/docker-compose.yml"
        versions = "infra/tech-stack.versions.json"
        new = "svc:1.0@sha256:" + "b" * 64

        def bump(repo: pathlib.Path) -> None:
            for relative in (compose, versions):
                target = repo / relative
                target.write_text(
                    target.read_text(encoding="utf-8").replace("a" * 64, "b" * 64),
                    encoding="utf-8",
                )

        def ports(repo: pathlib.Path) -> None:
            bump(repo)
            target = repo / compose
            target.write_text(
                target.read_text(encoding="utf-8").replace("- 80", "- 81"),
                encoding="utf-8",
            )

        def other_repository(repo: pathlib.Path) -> None:
            target = repo / compose
            target.write_text(
                target.read_text(encoding="utf-8").replace("svc:1.0", "evil:1.0"),
                encoding="utf-8",
            )

        def consumer(repo: pathlib.Path) -> None:
            bump(repo)
            (repo / "docs/readme.md").write_text(f"pinned {new}\n", encoding="utf-8")

        def docs(repo: pathlib.Path) -> None:
            bump(repo)
            (repo / "docs/readme.md").write_text("more docs\n", encoding="utf-8")

        def set_image(repo: pathlib.Path, value: str, indent: str = "    ") -> None:
            # The registry follows the new value, so only the line shape decides.
            (repo / compose).write_text(
                f"services:\n  svc:\n{indent}image: {value}\n    ports:\n      - 80\n",
                encoding="utf-8",
            )
            (repo / versions).write_text(
                json.dumps({"svc": value}) + "\n", encoding="utf-8"
            )

        def manifest_only(repo: pathlib.Path) -> None:
            # A ledger-style field change with no Compose image line.
            (repo / versions).write_text(
                json.dumps({"svc": "svc:1.0@sha256:" + "a" * 64, "native_test": "PASS"})
                + "\n",
                encoding="utf-8",
            )

        def digest_removed(repo: pathlib.Path) -> None:
            set_image(repo, "svc:1.0")

        def latest(repo: pathlib.Path) -> None:
            set_image(repo, "svc:latest")

        def floating(repo: pathlib.Path) -> None:
            set_image(repo, "svc:alpine")

        def reindent(repo: pathlib.Path) -> None:
            set_image(repo, new, indent="      ")

        def moved(repo: pathlib.Path) -> None:
            # Only image lines change, but the image leaves one service and
            # reappears under another one, in a different hunk.
            other = "other:2.0@sha256:" + "c" * 64
            body = "    ports:\n      - 80\n      - 81\n      - 82\n      - 83\n"
            (repo / compose).write_text(
                f"services:\n  svc:\n    image: svc:1.0@sha256:{'a' * 64}\n"
                f"{body}  other:\n    image: {other}\n",
                encoding="utf-8",
            )
            self._git(repo, "commit", "-qam", "two services")
            self._git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
            (repo / compose).write_text(
                f"services:\n  svc:\n{body}  other:\n    image: {other}\n"
                f"    image: {new}\n",
                encoding="utf-8",
            )
            bump(repo)

        def interpolated(repo: pathlib.Path) -> None:
            set_image(repo, "svc:${TAG}")
            self._git(repo, "commit", "-qam", "interpolated base")
            self._git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
            set_image(repo, "svc:${TAG}@sha256:" + "b" * 64)

        cases = (
            ("digest-only", bump, True),
            ("committed-digest-only", bump, True),
            ("ports-too", ports, False),
            ("repository-swap", other_repository, False),
            ("pinned-elsewhere", consumer, False),
            ("unrelated-path", docs, False),
            ("manifest-only", manifest_only, False),
            ("digest-removed", digest_removed, False),
            ("latest-swap", latest, False),
            ("floating-tag", floating, False),
            ("reindented", reindent, False),
            ("cross-hunk-move", moved, False),
            ("interpolated", interpolated, False),
        )
        environment = {"PATH": os.defpath}
        for name, mutate, expected in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                repo = self._image_pin_repo(pathlib.Path(directory))
                mutate(repo)
                if name.startswith("committed"):
                    self._git(repo, "commit", "-qam", "bump")
                paths = runner.collect_changed_paths(repo, environment)
                applies, reason = runner.image_pin_change(
                    repo, environment, paths, route
                )
                self.assertEqual(expected, applies, reason)
                self.assertTrue(reason)
        with tempfile.TemporaryDirectory() as directory:
            repo = self._image_pin_repo(pathlib.Path(directory))
            added = repo / "infra/05-new/docker-compose.yml"
            added.parent.mkdir()
            added.write_text(f"services:\n  n:\n    image: {new}\n", encoding="utf-8")
            paths = runner.collect_changed_paths(repo, environment)
            self.assertFalse(
                runner.image_pin_change(repo, environment, paths, route)[0]
            )
            self.assertFalse(runner.image_pin_change(repo, environment, (), route)[0])
        # A pull request is judged on its cumulative merge-base diff: a port
        # change in an earlier commit is not hidden by a digest-only last commit.
        for earlier_ports, expected in ((False, True), (True, False)):
            with (
                self.subTest(earlier_ports=earlier_ports),
                tempfile.TemporaryDirectory() as directory,
            ):
                repo = self._image_pin_repo(pathlib.Path(directory))
                base = self._git(repo, "rev-parse", "HEAD").stdout.strip()
                if earlier_ports:
                    target = repo / compose
                    target.write_text(
                        target.read_text(encoding="utf-8").replace("- 80", "- 81"),
                        encoding="utf-8",
                    )
                    self._git(repo, "commit", "-qam", "ports")
                bump(repo)
                self._git(repo, "commit", "-qam", "digest")
                head = self._git(repo, "rev-parse", "HEAD").stdout.strip()
                pull_request = {
                    "EVENT_NAME": "pull_request",
                    "PR_BASE_SHA": base,
                    "PR_HEAD_SHA": head,
                    "PATH": os.defpath,
                }
                paths = runner.collect_changed_paths(repo, pull_request)
                self.assertEqual((compose, versions), paths)
                self.assertEqual(
                    expected,
                    runner.image_pin_change(repo, pull_request, paths, route)[0],
                )

    def test_image_pin_route_keeps_pin_checks_and_drops_unrelated_bundles(
        self,
    ) -> None:
        # PR1528 shape: Neo4j digest, update ledger and tech-stack registry.
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document, ".github/workflow-contract.yml"
        )
        public = contract.parse_public_gate_contract(document)
        paths = (
            "infra/04-data/neo4j/docker-compose.yml",
            "infra/09-platform-ops/security-updates/update-ledger.json",
            "infra/tech-stack.versions.json",
        )
        suites = contract.select_public_suites(public, "changed", paths)
        bundles = {
            "leaf.compose-baseline-regressions",
            "leaf.wiki-contract-regressions",
            "leaf.execution-environment-regressions",
            "leaf.repository-integrity-regressions",
        }
        kept = {
            "leaf.supply-chain-fixture-policy",
            "leaf.supply-chain-deterministic-policy",
            "leaf.compose-validation",
            "leaf.template-security-baseline",
            "leaf.image-pin-regressions",
            "leaf.local-tech-stack-version-drift",
        }
        for pin_only in (False, True):
            with self.subTest(pin_only=pin_only):
                roots = contract.public_root_gate_ids(
                    public, suites, changed_paths=paths, image_pin_only=pin_only
                )
                plan = runner.build_public_validation_plan(
                    registry,
                    roots,
                    public,
                    suites,
                    runner.ExecutionContext.PULL_REQUEST,
                    profile="changed",
                    root=ROOT,
                    omitted_gate_ids=contract.image_pin_omissions(public, pin_only),
                )
                selected = {invocation.gate_id for invocation in plan}
                self.assertLessEqual(kept, selected)
                # The n8n ledger and build-input binding check runs either way.
                pin_argv = next(
                    item.argv
                    for item in plan
                    if item.gate_id == "leaf.image-pin-regressions"
                )
                self.assertIn("tests.validation.test_workflow_version_bundle", pin_argv)
                if pin_only:
                    self.assertFalse(bundles & selected)
                else:
                    self.assertLessEqual(bundles, selected)

    def test_full_profile_reaches_each_unittest_module_once(self) -> None:
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document, ".github/workflow-contract.yml"
        )
        nodes = {node["gate_id"]: node for node in document["gate_nodes"]}
        modules: list[str] = []
        for gate_id in contract.expand_public_gate_ids(registry, registry.public_roots):
            argv = nodes[gate_id].get("argv", [])
            if argv[:1] == ["run-unittest"]:
                end = (
                    argv.index("--optional-runtime-skips")
                    if "--optional-runtime-skips" in argv
                    else len(argv) - 1
                )
                modules.extend(argv[1:end])
        self.assertEqual(len(modules), len(set(modules)))

    def test_initial_repository_collects_staged_and_untracked_paths(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = pathlib.Path(directory)
            self._git(repo, "init", "-q")
            (repo / "staged.txt").write_text("staged\n", encoding="utf-8")
            (repo / "untracked.txt").write_text("untracked\n", encoding="utf-8")
            self._git(repo, "add", "staged.txt")
            self.assertEqual(
                ("staged.txt", "untracked.txt"),
                runner.collect_changed_paths(repo, {"PATH": os.defpath}),
            )
        with tempfile.TemporaryDirectory() as directory:
            repo = self._changed_path_repo(pathlib.Path(directory))
            (repo / "modified.txt").write_text("second commit\n", encoding="utf-8")
            self._git(repo, "add", "modified.txt")
            self._git(repo, "commit", "-qm", "second")
            self.assertEqual(
                (
                    "deleted.txt",
                    "modified.txt",
                    "rename-old.txt",
                    "space name.txt",
                ),
                runner.collect_changed_paths(
                    repo,
                    {
                        "EVENT_NAME": "push",
                        "PUSH_BEFORE_SHA": "0" * 40,
                        "PATH": os.defpath,
                    },
                ),
            )

    def test_changed_name_status_parser_fails_closed(self) -> None:
        for label, output in (
            ("missing-rename-target", b"R100\0old.txt\0"),
            ("unknown-status", b"X\0path.txt\0"),
            ("unmerged-status", b"U\0path.txt\0"),
            ("invalid-utf8", b"M\0\xff\0"),
            ("unterminated", b"M\0path.txt"),
        ):
            result = subprocess.CompletedProcess(["git"], 0, stdout=output)
            with (
                self.subTest(label=label),
                mock.patch.object(runner.subprocess, "run", return_value=result),
                self.assertRaises(contract.GateContractError) as raised,
            ):
                runner.collect_changed_paths(ROOT, {"PATH": os.defpath})
            self.assertEqual("ci-gate-changed-paths", raised.exception.code)

    def test_hosted_comparison_includes_both_rename_paths_and_requires_base(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = self._changed_path_repo(pathlib.Path(directory))
            base = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            target = repo / "scripts/rename-new.txt"
            target.parent.mkdir()
            self._git(repo, "mv", "rename-old.txt", target.relative_to(repo).as_posix())
            self._git(repo, "commit", "-qm", "rename")
            head = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            for event, key in (
                ("pull_request", "PR_BASE_SHA"),
                ("push", "PUSH_BEFORE_SHA"),
            ):
                with self.subTest(event=event):
                    environment = {"EVENT_NAME": event, key: base, "PATH": os.defpath}
                    if event == "pull_request":
                        environment["PR_HEAD_SHA"] = head
                    self.assertEqual(
                        ("rename-old.txt", "scripts/rename-new.txt"),
                        runner.collect_changed_paths(repo, environment),
                    )
            with self.assertRaises(contract.GateContractError) as missing:
                runner.collect_changed_paths(
                    repo,
                    {
                        "EVENT_NAME": "pull_request",
                        "PR_BASE_SHA": "f" * 40,
                        "PR_HEAD_SHA": head,
                        "PATH": os.defpath,
                    },
                )
            self.assertEqual("ci-gate-changed-paths", missing.exception.code)

    def test_shallow_hosted_comparison_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base_dir = pathlib.Path(directory)
            source = self._changed_path_repo(base_dir)
            missing_base = self._git(source, "rev-parse", "HEAD").stdout.strip()
            (source / "modified.txt").write_text("second\n", encoding="utf-8")
            self._git(source, "add", "modified.txt")
            self._git(source, "commit", "-qm", "second")
            shallow = base_dir / "shallow"
            subprocess.run(
                ["git", "clone", "-q", "--depth", "1", source.as_uri(), str(shallow)],
                check=True,
            )
            with self.assertRaises(contract.GateContractError) as raised:
                shallow_head = self._git(shallow, "rev-parse", "HEAD").stdout.strip()
                runner.collect_changed_paths(
                    shallow,
                    {
                        "EVENT_NAME": "pull_request",
                        "PR_BASE_SHA": missing_base,
                        "PR_HEAD_SHA": shallow_head,
                        "PATH": os.defpath,
                    },
                )
            self.assertEqual("ci-gate-changed-paths", raised.exception.code)

    def test_automatic_pre_commit_sees_index_content_and_untracked_paths(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base_dir = pathlib.Path(directory)
            repo = self._changed_path_repo(base_dir)
            probe = repo / "probe.py"
            probe.write_text(
                "import os, pathlib, sys\n"
                f"sys.path.insert(0, {str(ROOT)!r})\n"
                "from scripts.validation import ci_gate_runner as runner\n"
                "print('OBSERVED=' + '|'.join(runner.collect_changed_paths("
                "pathlib.Path.cwd(), os.environ)))\n"
                "print('BYTES=' + pathlib.Path('modified.txt').read_text().strip())\n",
                encoding="utf-8",
            )
            (repo / ".pre-commit-config.yaml").write_text(
                "repos:\n"
                "  - repo: local\n"
                "    hooks:\n"
                "      - id: index-snapshot\n"
                "        name: index snapshot\n"
                "        entry: python3 probe.py\n"
                "        language: system\n"
                "        verbose: true\n"
                "        files: ^.*$\n"
                "        pass_filenames: false\n",
                encoding="utf-8",
            )
            self._git(repo, "add", "probe.py", ".pre-commit-config.yaml")
            self._git(repo, "commit", "-qm", "add probe")
            (repo / "modified.txt").write_text("staged\n", encoding="utf-8")
            self._git(repo, "add", "modified.txt")
            (repo / "modified.txt").write_text("unstaged remainder\n", encoding="utf-8")
            (repo / "space name.txt").write_text("unstaged only\n", encoding="utf-8")
            (repo / "untracked.txt").write_text("visible\n", encoding="utf-8")
            hook = repo / ".git/hooks/pre-commit"
            hook.write_text(
                "#!/bin/sh\nexec pre-commit hook-impl --config=.pre-commit-config.yaml "
                '--hook-type=pre-commit --hook-dir=.git/hooks -- "$@"\n',
                encoding="utf-8",
            )
            hook.chmod(0o755)
            environment = dict(os.environ)
            environment["PRE_COMMIT_HOME"] = str(base_dir / "pre-commit-cache")
            result = subprocess.run(
                ["git", "-c", "core.hooksPath=.git/hooks", "commit", "-m", "snapshot"],
                cwd=repo,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            output = result.stdout + result.stderr
            self.assertIn("OBSERVED=modified.txt|untracked.txt", output)
            self.assertIn("BYTES=staged", output)
            self.assertNotIn("space name.txt", output)
            self.assertEqual(
                "unstaged remainder\n", (repo / "modified.txt").read_text()
            )

    def test_changed_document_plan_omits_irrelevant_expensive_roots(self) -> None:
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document, ".github/workflow-contract.yml"
        )
        public = contract.parse_public_gate_contract(document)
        optional = {
            "ci.dependency-vulnerability-audit",
            "ci.frontend-quality",
            "ci.storybook-coverage",
            "ci.zizmor",
            *contract.DOCUMENT_REGRESSION_GATE_IDS,
            "leaf.local-document-corpus-lifecycle-tests",
            "leaf.local-document-metadata-tests",
            "local.workflow-harness",
        }
        paths = ("docs/03.specs/0173-governance-qa-surface-convergence/plan.md",)
        selected = contract.select_public_suites(public, "changed", paths)
        roots = contract.public_root_gate_ids(public, selected, changed_paths=paths)
        self.assertFalse(optional & set(roots))
        plan = runner.build_public_validation_plan(
            registry,
            roots,
            public,
            selected,
            runner.ExecutionContext.PULL_REQUEST,
        )
        gate_ids = {invocation.gate_id for invocation in plan}
        self.assertIn("leaf.changed-style", gate_ids)
        self.assertIn("leaf.commit-message-contract", gate_ids)
        self.assertNotIn("leaf.dependency-vulnerability-audit", gate_ids)
        self.assertFalse(
            {
                "leaf.frontend-lint",
                "leaf.frontend-typecheck",
                "leaf.frontend-build",
                "leaf.frontend-quality",
                "leaf.storybook-coverage",
            }
            & gate_ids
        )

    def test_document_only_plan_keeps_content_and_common_checks_only(
        self,
    ) -> None:
        plan = build_public_plan(
            "changed",
            runner.ExecutionContext.PULL_REQUEST,
            ("docs/03.specs/0200-path-aware-pr-regressions/spec.md",),
        )
        ids = {item.gate_id for item in plan}
        self.assertEqual(
            {
                "leaf.repo-metadata-base",
                "leaf.repo-document-metadata",
                "leaf.local-document-corpus-lifecycle",
                "leaf.docs-traceability",
                "leaf.operations-catalog",
                "leaf.changed-style",
                "leaf.commit-message-contract",
            },
            ids,
        )
        self.assertFalse(
            {
                "leaf.local-document-corpus-lifecycle-tests",
                "leaf.local-document-metadata-tests",
                *contract.DOCUMENT_REGRESSION_GATE_IDS,
            }
            & ids
        )

    def test_operations_doc_plan_keeps_catalog(self) -> None:
        paths = ("docs/05.operations/01.guides/0001-example.md",)
        plan = build_public_plan(
            "changed",
            runner.ExecutionContext.PULL_REQUEST,
            paths,
        )
        ids = {item.gate_id for item in plan}
        self.assertEqual(
            {
                "leaf.repo-metadata-base",
                "leaf.repo-document-metadata",
                "leaf.local-document-corpus-lifecycle",
                "leaf.docs-traceability",
                "leaf.operations-catalog",
                "leaf.changed-style",
                "leaf.commit-message-contract",
            },
            ids,
        )
        self.assertNotIn("leaf.local-document-metadata-tests", ids)
        self.assertFalse(set(contract.DOCUMENT_REGRESSION_GATE_IDS) & ids)
        self.assertFalse(
            {
                "leaf.compose-validation",
                "leaf.compose-baseline-regressions",
                "leaf.infrastructure-hardening",
                "leaf.template-security-baseline",
            }
            & ids
        )
        self.assertEqual(
            runner.SelectedPrerequisites(node=False, docker=False, precommit=True),
            runner.selected_prerequisites(plan, paths),
        )

    def test_every_change_runs_the_repository_wide_document_checks_once(self) -> None:
        # A moved script or a renamed heading breaks links in other files, and
        # the operations catalog scans text files everywhere, so neither check
        # depends on a changed document.
        for path in (
            "docs/03.specs/0001-example/spec.md",
            "scripts/hooks/pre-push-guard.sh",
            "tests/lib/gate/test_ci_gate_plan.py",
            ".github/CODEOWNERS",
            "CONTRIBUTING.md",
            "docs/99.templates/registry.json",
            "infra/04-data/dev-db/pg/provision/project.py",
            "ruff.toml",
        ):
            for context in (
                runner.ExecutionContext.LOCAL,
                runner.ExecutionContext.PULL_REQUEST,
            ):
                with self.subTest(path=path, context=context):
                    plan = build_public_plan("changed", context, (path,))
                    ids = [item.gate_id for item in plan]
                    self.assertEqual(1, ids.count("leaf.docs-traceability"))
                    self.assertEqual(1, ids.count("leaf.operations-catalog"))
        hosted_full = build_public_plan(
            "full", runner.ExecutionContext.WORKFLOW_DISPATCH
        )
        self.assertLessEqual(
            {"leaf.docs-traceability", "leaf.operations-catalog"},
            {item.gate_id for item in hosted_full},
        )

    def test_navigation_and_document_form_have_distinct_regressions(self) -> None:
        document_tests = {
            "leaf.local-document-corpus-lifecycle-tests",
            "leaf.local-document-metadata-tests",
            *contract.DOCUMENT_REGRESSION_GATE_IDS,
        }
        for path, expected in (
            ("docs/README.md", set()),
            ("docs/99.templates/registry.json", document_tests),
            (
                "docs/99.templates/01.contracts/document-profile.schema.json",
                document_tests,
            ),
        ):
            with self.subTest(path=path):
                plan = build_public_plan(
                    "changed", runner.ExecutionContext.PULL_REQUEST, (path,)
                )
                ids = {item.gate_id for item in plan}
                self.assertEqual(expected, ids & document_tests)
                self.assertIn("leaf.repo-document-metadata", ids)

    def test_implementation_regressions_have_explicit_execution_owners(
        self,
    ) -> None:
        cases = {
            "scripts/lib/document_governance/spec_packages.py": (
                "leaf.document-governance-lifecycle-regressions",
                "leaf.repo-document-metadata",
                True,
            ),
            ".github/workflow-contract.yml": (
                "leaf.workflow-contract-regressions",
                "leaf.workflow-contract",
                True,
            ),
            "scripts/hooks/hook_rules.py": (
                "leaf.local-hook-rule-tests",
                "leaf.local-agent-governance-contract",
                True,
            ),
            "scripts/validation/check-script-manifest.py": (
                "leaf.repository-integrity-regressions",
                "leaf.local-script-manifest",
                True,
            ),
        }
        for path, (regression, remote_owner, hosted) in cases.items():
            with self.subTest(path=path):
                local_ids = {
                    item.gate_id
                    for item in build_public_plan(
                        "changed", runner.ExecutionContext.LOCAL, (path,)
                    )
                }
                remote_ids = {
                    item.gate_id
                    for item in build_public_plan(
                        "changed", runner.ExecutionContext.PULL_REQUEST, (path,)
                    )
                }
                self.assertIn(regression, local_ids)
                if hosted:
                    self.assertIn(regression, remote_ids)
                else:
                    self.assertNotIn(regression, remote_ids)
                self.assertIn(remote_owner, remote_ids)

    def test_changed_contract_paths_run_required_local_and_hosted_regressions(
        self,
    ) -> None:
        cases = {
            ".github/workflow-contract.yml": {
                "leaf.ci-gate-contract-regressions",
            },
            "docker-compose.yml": {
                "leaf.compose-baseline-regressions",
                "leaf.repository-integrity-regressions",
            },
            "infra/07-workflow/airflow/workloads/manifest-pipeline/sql/001_opsflow.sql": {
                "leaf.compose-baseline-regressions",
                "leaf.repository-integrity-regressions",
            },
            "infra/07-workflow/n8n/workloads/manifest-outbox-notifier/workflow.json": {
                "leaf.compose-baseline-regressions",
                "leaf.repository-integrity-regressions",
            },
        }
        for path, expected in cases.items():
            for context in (
                runner.ExecutionContext.LOCAL,
                runner.ExecutionContext.PULL_REQUEST,
            ):
                with self.subTest(path=path, context=context):
                    plan = build_public_plan("changed", context, (path,))
                    gate_ids = [item.gate_id for item in plan]
                    for gate_id in expected:
                        self.assertEqual(1, gate_ids.count(gate_id))

    def test_promoted_contract_failure_propagates_from_hosted_plan(self) -> None:
        plan = build_public_plan(
            "changed",
            runner.ExecutionContext.PULL_REQUEST,
            (".github/workflow-contract.yml",),
        )
        target = "leaf.ci-gate-contract-regressions"
        seen: list[str] = []

        def execute(invocation: runner.GateInvocation) -> int:
            seen.append(invocation.gate_id)
            return 19 if invocation.gate_id == target else 0

        self.assertEqual(
            19,
            runner.execute_execution_plan(
                ROOT,
                plan,
                {"PATH": os.defpath},
                executor=execute,
            ),
        )
        self.assertEqual(target, seen[-1])

    def test_promoted_gate_id_rejects_another_valid_unit_binding(self) -> None:
        document = contract.load_contract_document(ROOT)
        public = contract.parse_public_gate_contract(document)
        changed_paths = (".github/workflow-contract.yml",)
        plan = build_public_plan(
            "changed",
            runner.ExecutionContext.PULL_REQUEST,
            changed_paths,
        )
        forged = dataclasses.replace(
            next(
                item
                for item in plan
                if item.gate_id == "leaf.ci-gate-contract-regressions"
            ),
            argv=(
                "run-unittest",
                "tests.validation.test_ci_gate_model",
                "-v",
            ),
        )
        mutated = tuple(
            forged if item.gate_id == "leaf.ci-gate-contract-regressions" else item
            for item in plan
        )
        with self.assertRaises(contract.GateContractError) as raised:
            runner.validate_public_execution_parity(
                public,
                contract.select_public_suites(public, "changed", changed_paths),
                mutated,
                runner.ExecutionContext.PULL_REQUEST,
            )
        self.assertEqual("ci-gate-public-execution-parity", raised.exception.code)

    def test_local_only_plan_intersects_normal_changed_selection(self) -> None:
        document = contract.load_contract_document(ROOT)
        public = contract.parse_public_gate_contract(document)

        document_plan = build_public_plan(
            "changed",
            runner.ExecutionContext.LOCAL,
            ("docs/03.specs/0001-example/spec.md",),
        )
        self.assertEqual(
            (
                "leaf.local-candidate-preflight",
                "leaf.local-diff-hygiene",
            ),
            tuple(
                invocation.gate_id
                for invocation in runner.build_local_only_validation_plan(
                    document_plan,
                    public,
                    runner.ExecutionContext.LOCAL,
                )
            ),
        )
        deduplicated_ids = {
            invocation.gate_id
            for invocation in runner.deduplicate_local_execution_plan(document_plan)
        }
        self.assertIn("leaf.repo-document-metadata", deduplicated_ids)
        self.assertNotIn("leaf.local-candidate-preflight", deduplicated_ids)

        implementation_plan = build_public_plan(
            "changed",
            runner.ExecutionContext.LOCAL,
            (".github/workflow-contract.yml",),
        )
        local_only_ids = {
            invocation.gate_id
            for invocation in runner.build_local_only_validation_plan(
                implementation_plan,
                public,
                runner.ExecutionContext.LOCAL,
            )
        }
        self.assertIn("leaf.ci-precommit-regressions", local_only_ids)
        self.assertNotIn("leaf.workflow-contract-regressions", local_only_ids)
        self.assertNotIn("leaf.workflow-contract", local_only_ids)

        # A representative service change (Compose plus its guide) gets the
        # candidate preflight locally, which hosted runs never execute twice.
        service_change = (
            "infra/08-ai/crawl4ai/docker-compose.yml",
            "docs/05.operations/01.guides/09.ai-and-search/0091-crawl4ai.md",
        )
        service_plan = build_public_plan(
            "changed", runner.ExecutionContext.LOCAL, service_change
        )
        service_ids = {
            invocation.gate_id
            for invocation in runner.build_local_only_validation_plan(
                service_plan, public, runner.ExecutionContext.LOCAL
            )
        }
        self.assertIn("leaf.local-candidate-preflight", service_ids)
        hosted = build_public_plan(
            "changed", runner.ExecutionContext.PULL_REQUEST, service_change
        )
        hosted_ids = {invocation.gate_id for invocation in hosted}
        self.assertNotIn("leaf.local-candidate-preflight", hosted_ids)
        self.assertIn("leaf.local-tech-stack-version-drift", hosted_ids)
        self.assertNotIn("leaf.changed-style", local_only_ids)
        self.assertNotIn("leaf.commit-message-contract", local_only_ids)

    def test_local_only_cli_rejects_authenticated_hosted_context_before_execution(
        self,
    ) -> None:
        environment = {
            "HYHOME_CI_GATE_ROOT": str(ROOT),
            "PATH": os.defpath,
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "pull_request",
            "EVENT_NAME": "pull_request",
            "PR_BASE_SHA": "a" * 40,
            "PR_HEAD_SHA": "b" * 40,
        }
        with (
            mock.patch.dict(os.environ, environment, clear=True),
            mock.patch.object(
                runner,
                "_authenticated_execution_environment",
                return_value=environment,
            ),
            mock.patch.object(runner, "collect_changed_paths", return_value=()),
            mock.patch.object(runner, "execute_execution_plan") as execute,
            mock.patch("sys.stderr", new_callable=io.StringIO) as stderr,
        ):
            self.assertEqual(
                1,
                runner.main(["--profile", "changed", "--local-only"]),
            )
        execute.assert_not_called()
        self.assertIn("ci-gate-local-only-context", stderr.getvalue())

    def test_local_run_with_a_mismatched_toolchain_executes_nothing(self) -> None:
        environment = {"HYHOME_CI_GATE_ROOT": str(ROOT), "PATH": os.defpath}
        stderr = io.StringIO()
        with (
            mock.patch.dict(os.environ, environment, clear=True),
            mock.patch.object(
                runner,
                "_authenticated_execution_environment",
                return_value=environment,
            ),
            mock.patch.object(
                runner,
                "collect_changed_paths",
                return_value=(".github/workflow-contract.yml",),
            ),
            mock.patch.object(
                runner,
                "local_toolchain_mismatch",
                return_value="Python 3.0.0 differs from the hosted 3.14.8",
            ),
            mock.patch.object(runner, "execute_execution_plan") as execute,
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(1, runner.main(["--profile", "changed"]))
        execute.assert_not_called()
        self.assertIn("ci-gate-local-toolchain", stderr.getvalue())

    def test_local_only_cli_executes_and_explains_only_the_selected_local_slice(
        self,
    ) -> None:
        environment = {
            "HYHOME_CI_GATE_ROOT": str(ROOT),
            "PATH": os.defpath,
        }
        selected_plans: list[tuple[runner.GateInvocation, ...]] = []

        def capture_execution(
            root: pathlib.Path,
            plan: tuple[runner.GateInvocation, ...],
            environ: dict[str, str],
            **_: object,
        ) -> int:
            self.assertEqual(ROOT, root)
            self.assertEqual(os.defpath, environ["PATH"])
            selected_plans.append(plan)
            return 0

        with (
            mock.patch.dict(os.environ, environment, clear=True),
            mock.patch.object(
                runner,
                "_authenticated_execution_environment",
                return_value=environment,
            ),
            mock.patch.object(
                runner,
                "collect_changed_paths",
                return_value=(".github/workflow-contract.yml",),
            ),
            mock.patch.object(
                runner,
                "execute_execution_plan",
                side_effect=capture_execution,
            ),
            # Plan selection is under test, not the local interpreter.
            mock.patch.object(runner, "local_toolchain_mismatch", return_value=None),
        ):
            self.assertEqual(
                0,
                runner.main(["--profile", "changed", "--local-only"]),
            )

        self.assertEqual(1, len(selected_plans))
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        selected_ids = {invocation.gate_id for invocation in selected_plans[0]}
        self.assertLessEqual(selected_ids, set(public.local_only_gate_ids))
        self.assertIn("leaf.ci-precommit-regressions", selected_ids)
        self.assertNotIn("leaf.workflow-contract-regressions", selected_ids)
        self.assertNotIn("leaf.workflow-contract", selected_ids)

        with (
            mock.patch.dict(os.environ, environment, clear=True),
            mock.patch.object(
                runner,
                "_authenticated_execution_environment",
                return_value=environment,
            ),
            mock.patch.object(
                runner,
                "collect_changed_paths",
                return_value=(".github/workflow-contract.yml",),
            ),
            mock.patch.object(runner, "execute_execution_plan") as execute,
            mock.patch("sys.stdout", new_callable=io.StringIO) as stdout,
        ):
            self.assertEqual(
                0,
                runner.main(["--profile", "changed", "--local-only", "--explain"]),
            )
        execute.assert_not_called()
        lines = tuple(stdout.getvalue().splitlines())
        self.assertTrue(lines)
        self.assertTrue(all(line.startswith("local-only\t") for line in lines))
        self.assertTrue(any("leaf.ci-precommit-regressions" in line for line in lines))

    def test_document_owner_changes_select_regressions(self) -> None:
        owners = (
            "scripts/lib/document_governance/metadata/reference.py",
            "scripts/validation/check-document-metadata.py",
            "tests/lib/document_governance/metadata/test_reference.py",
        )
        targets = {
            "leaf.local-document-metadata-tests",
            "leaf.document-governance-contract-regressions",
        }
        for path in owners:
            with self.subTest(path=path):
                plan = build_public_plan(
                    "changed", runner.ExecutionContext.LOCAL, (path,)
                )
                self.assertLessEqual(targets, {item.gate_id for item in plan})

    def test_hook_changes_select_their_regressions_without_whole_harness(self) -> None:
        for path in (
            "scripts/hooks/hook_rules.py",
            "scripts/hooks/agent-event-hook.sh",
            "scripts/hooks/pre-push-guard.sh",
            "scripts/hooks/install-pre-push-guard.sh",
            "scripts/lib/hooks/tool_payload.py",
            "scripts/lib/agent_governance/agent_governance_contract.py",
            ".agents/governance/hooks/hookify.block-direct-main-push.md",
        ):
            with self.subTest(path=path):
                local = build_public_plan(
                    "changed", runner.ExecutionContext.LOCAL, (path,)
                )
                ids = [item.gate_id for item in local]
                self.assertEqual(
                    1, ids.count("leaf.repo-contracts-control-plane-regressions")
                )
                self.assertNotIn("leaf.ci-gate-runner-regressions", ids)
                hosted = build_public_plan(
                    "changed", runner.ExecutionContext.PULL_REQUEST, (path,)
                )
                self.assertEqual(
                    1,
                    [item.gate_id for item in hosted].count(
                        "leaf.repo-contracts-control-plane-regressions"
                    ),
                )
                self.assertEqual(
                    1,
                    [item.gate_id for item in hosted].count(
                        "leaf.local-hook-rule-tests"
                    ),
                )

    def test_gate_and_workflow_implementation_changes_omit_document_regressions(
        self,
    ) -> None:
        targets = {
            "leaf.local-document-metadata-tests",
            *contract.DOCUMENT_REGRESSION_GATE_IDS,
        }
        for path in (
            ".github/workflow-contract.yml",
            "scripts/lib/gate/ci_gate_contract.py",
            "scripts/validation/ci_gate_runner.py",
            "tests/lib/gate/test_ci_gate_contract.py",
            "tests/validation/test_ci_gate_plan.py",
        ):
            with self.subTest(path=path):
                plan = build_public_plan(
                    "changed", runner.ExecutionContext.LOCAL, (path,)
                )
                self.assertFalse(targets & {item.gate_id for item in plan})

    def test_release_owner_changes_select_release_regression_locally_and_hosted(
        self,
    ) -> None:
        release_inputs = (
            "scripts/operations/release.py",
            "tests/validation/test_release.py",
            ".github/workflows/publish-release.yml",
            ".cz.toml",
            "CHANGELOG.md",
        )
        for path in release_inputs:
            with self.subTest(path=path):
                hosted = build_public_plan(
                    "changed", runner.ExecutionContext.PULL_REQUEST, (path,)
                )
                local = build_public_plan(
                    "changed", runner.ExecutionContext.LOCAL, (path,)
                )
                hosted_ids = {item.gate_id for item in hosted}
                local_ids = {item.gate_id for item in local}
                self.assertIn("leaf.release-regressions", hosted_ids)
                self.assertIn("leaf.release-regressions", local_ids)
                self.assertFalse(
                    {
                        "leaf.compose-validation",
                        "leaf.compose-baseline-regressions",
                        "leaf.infrastructure-hardening",
                        "leaf.template-security-baseline",
                    }
                    & hosted_ids
                )
                self.assertFalse(runner.selected_prerequisites(hosted, (path,)).docker)

        ordinary_document = build_public_plan(
            "changed",
            runner.ExecutionContext.PULL_REQUEST,
            ("docs/03.specs/0001-example/spec.md",),
        )
        self.assertNotIn(
            "leaf.release-regressions",
            {item.gate_id for item in ordinary_document},
        )

    def test_workspace_inventory_changes_select_synthetic_regressions_once(
        self,
    ) -> None:
        inputs = (
            "scripts/operations/workspace-inventory.py",
            "scripts/lib/ops/workspace_inventory.py",
            "scripts/lib/ops/_workspace_render.py",
            "scripts/lib/ops/_workspace_services.py",
            "tests/lib/ops/test_workspace_inventory.py",
            "tests/lib/ops/test_workspace_services.py",
            "tests/validation/test_workspace_inventory.py",
        )
        modules = {
            "tests.lib.ops.test_workspace_inventory",
            "tests.lib.ops.test_workspace_services",
            "tests.validation.test_workspace_inventory",
        }
        for path in inputs:
            for context in (
                runner.ExecutionContext.LOCAL,
                runner.ExecutionContext.PULL_REQUEST,
            ):
                with self.subTest(path=path, context=context):
                    plan = build_public_plan("changed", context, (path,))
                    regressions = [
                        item
                        for item in plan
                        if item.gate_id == "leaf.repository-integrity-regressions"
                    ]
                    self.assertEqual(1, len(regressions))
                    self.assertLessEqual(modules, set(regressions[0].argv))
                    self.assertFalse(
                        runner.selected_prerequisites(plan, (path,)).docker
                    )

    def test_p02_connection_contract_changes_select_mandatory_regressions_once(
        self,
    ) -> None:
        inputs = (
            "scripts/lib/ops/_workspace_connection_sources.py",
            "scripts/lib/ops/_workspace_connections.py",
            "tests/lib/ops/test_workspace_connections.py",
            "tests/validation/test_p02_service_contracts.py",
            "tests/validation/test_p02_gateway_port_validation.py",
            "tests/validation/test_p02_prometheus_contracts.py",
            "tests/validation/test_p02_valkey_mount_scope.py",
            "infra/02-auth/keycloak/docker-compose.yml",
            "infra/04-data/mng-db/docker-compose.yml",
            "infra/06-observability/docker-compose.yml",
            "infra/06-observability/prometheus/scripts/start.sh",
            "infra/07-workflow/airflow/docker-compose.yml",
            "labs/open-notebook/docker-compose.yml",
        )
        modules = {
            "tests.lib.ops.test_workspace_connections",
            "tests.validation.test_p02_service_contracts",
            "tests.validation.test_p02_gateway_port_validation",
            "tests.validation.test_p02_prometheus_contracts",
            "tests.validation.test_p02_valkey_mount_scope",
        }
        opt_in_modules = {
            "tests.validation.test_p02_native_contracts",
            "tests.validation.test_p02_oauth_native",
        }
        for path in inputs:
            for context in (
                runner.ExecutionContext.LOCAL,
                runner.ExecutionContext.PULL_REQUEST,
            ):
                with self.subTest(path=path, context=context):
                    plan = build_public_plan("changed", context, (path,))
                    regressions = [
                        item
                        for item in plan
                        if item.gate_id == "leaf.repository-integrity-regressions"
                    ]
                    self.assertEqual(1, len(regressions))
                    self.assertLessEqual(modules, set(regressions[0].argv))
                    self.assertTrue(opt_in_modules.isdisjoint(regressions[0].argv))
                    self.assertEqual((), regressions[0].allowed_env_keys)
                    # Compose leaves under infra/ and labs/ render with Docker.
                    if not path.startswith(("infra/", "labs/")):
                        self.assertFalse(
                            runner.selected_prerequisites(plan, (path,)).docker
                        )

    def test_p02_native_contracts_are_registered_as_explicit_local_opt_ins(
        self,
    ) -> None:
        plan = build_public_plan("full", runner.ExecutionContext.LOCAL, ())
        invocation = next(
            item for item in plan if item.gate_id == "leaf.compose-baseline-regressions"
        )
        marker = invocation.argv.index("--optional-runtime-skips")
        optional_selectors = {
            "tests.validation.test_p02_native_contracts.GrafanaStaticRouteNativeTests",
            "tests.validation.test_p02_oauth_native.OAuth2ProxyOidcNativeTests",
        }
        self.assertTrue(optional_selectors.isdisjoint(invocation.argv[:marker]))
        self.assertLessEqual(optional_selectors, set(invocation.argv[marker + 1 :]))
        self.assertEqual((), invocation.allowed_env_keys)

    def test_changed_unit_owners_follow_their_declared_execution_boundary(
        self,
    ) -> None:
        cases = {
            "tests/validation/test_compose_baseline_gates.py": (
                "leaf.compose-baseline-regressions",
                None,
                True,
            ),
            "tests/validation/test_supply_chain_wrapper.py": (
                "leaf.supply-chain-fixture-policy",
                None,
                True,
            ),
            "infra/11-quality/conftest/policy/compose.rego": (
                "leaf.conftest-policy-tests",
                "leaf.conftest-policy",
                True,
            ),
        }
        conftest_entrypoint = pathlib.PurePosixPath(
            "scripts/validation/check-conftest-policy.sh"
        )
        for path, (local_unit, hosted_corpus, hosted_unit) in cases.items():
            with self.subTest(path=path):
                local = build_public_plan(
                    "changed", runner.ExecutionContext.LOCAL, (path,)
                )
                hosted = build_public_plan(
                    "changed", runner.ExecutionContext.PULL_REQUEST, (path,)
                )
                local_ids = [item.gate_id for item in local]
                hosted_ids = [item.gate_id for item in hosted]
                self.assertEqual(1, local_ids.count(local_unit))
                if hosted_unit:
                    self.assertEqual(1, hosted_ids.count(local_unit))
                else:
                    self.assertNotIn(local_unit, hosted_ids)
                if hosted_corpus is not None:
                    self.assertEqual(1, hosted_ids.count(hosted_corpus))
                    self.assertEqual(
                        [
                            ("--mode", "corpus"),
                            ("--mode", "verify"),
                        ],
                        [
                            item.argv
                            for item in local
                            if item.entrypoint == conftest_entrypoint
                        ],
                    )
                    self.assertEqual(
                        [
                            ("--mode", "corpus"),
                            ("--mode", "verify"),
                        ],
                        [
                            item.argv
                            for item in hosted
                            if item.entrypoint == conftest_entrypoint
                        ],
                    )
                    self.assertTrue(
                        runner.selected_prerequisites(local, (path,)).docker
                    )
                    self.assertTrue(
                        runner.selected_prerequisites(hosted, (path,)).docker
                    )

    def test_changed_implementation_owners_are_explicit_and_unknown_code_fails_closed(
        self,
    ) -> None:
        cases = {
            "scripts/hardening/check-all-hardening.sh": {
                "leaf.infrastructure-hardening"
            },
            "scripts/validation/check-template-security-baseline.sh": {
                "leaf.template-security-baseline"
            },
            "scripts/validation/compose_controls.py": {
                "leaf.template-security-baseline"
            },
            "scripts/validation/check-supply-chain-policy.py": {
                "leaf.supply-chain-deterministic-policy"
            },
            "tests/validation/test_compose_baseline_gates.py": {
                "leaf.compose-baseline-regressions"
            },
            "scripts/lib/agent_governance/agent_governance_contract.py": {
                "leaf.local-agent-governance-contract"
            },
            "scripts/hooks/hook_rules.py": {"leaf.local-hook-rule-tests"},
            "scripts/operations/provider_surface_renderer.py": {
                "leaf.local-provider-surface-drift"
            },
            "scripts/operations/use-qa-ci-tools.sh": {
                "leaf.repo-contracts-control-plane-regressions"
            },
            "scripts/operations/sync-tech-stack-versions.sh": {
                "leaf.local-tech-stack-version-drift",
                "leaf.repository-integrity-regressions",
            },
            "scripts/validation/check-script-manifest.py": {
                "leaf.local-script-manifest",
                "leaf.repository-integrity-regressions",
            },
            "tests/validation/_script_manifest_support.py": {
                "leaf.local-script-manifest",
                "leaf.repository-integrity-regressions",
            },
        }
        for path, expected_gate_ids in cases.items():
            with self.subTest(path=path):
                local_plan = build_public_plan(
                    "changed", runner.ExecutionContext.LOCAL, (path,)
                )
                remote_plan = build_public_plan(
                    "changed", runner.ExecutionContext.PULL_REQUEST, (path,)
                )
                local_ids = {item.gate_id for item in local_plan}
                remote_ids = {item.gate_id for item in remote_plan}
                self.assertLessEqual(expected_gate_ids, local_ids | remote_ids)
                if path == "scripts/operations/provider_surface_renderer.py":
                    self.assertNotIn("leaf.compose-validation", remote_ids)
                    self.assertNotIn("leaf.compose-baseline-regressions", remote_ids)
                    self.assertFalse(
                        runner.selected_prerequisites(remote_plan, (path,)).docker
                    )
                if path == "scripts/operations/use-qa-ci-tools.sh":
                    self.assertNotIn("leaf.compose-validation", remote_ids)
                    self.assertNotIn("leaf.compose-baseline-regressions", remote_ids)
                    self.assertFalse(
                        runner.selected_prerequisites(remote_plan, (path,)).docker
                    )

        document = contract.load_contract_document(ROOT)
        public = contract.parse_public_gate_contract(document)
        for path in (
            "scripts/future_domain/unmapped.py",
            "tests/validation/test_future_unmapped.py",
        ):
            with self.subTest(path=path):
                with self.assertRaisesRegex(contract.GateContractError, "unmapped"):
                    contract.select_public_suites(public, "changed", (path,))

    def test_style_controller_inputs_select_their_harness_without_npm_audit(
        self,
    ) -> None:
        controller_inputs = (
            ".pre-commit-config.yaml",
            ".markdownlint-cli2.yaml",
            ".cz.toml",
            ".hadolint.yaml",
            ".shellcheckrc",
            ".yamllint",
            "ruff.toml",
            "scripts/requirements-pre-commit.txt",
            "scripts/requirements.txt",
            "tests/validation/test_agent_governance_ci_routing.py",
        )
        for path in controller_inputs:
            with self.subTest(path=path):
                ids = {
                    item.gate_id
                    for item in build_public_plan(
                        "changed", runner.ExecutionContext.LOCAL, (path,)
                    )
                }
                self.assertIn("leaf.ci-precommit-regressions", ids)
                self.assertIn("leaf.repo-contracts-control-plane-regressions", ids)
                if path.startswith("scripts/requirements"):
                    self.assertNotIn("leaf.dependency-vulnerability-audit", ids)

    def test_registered_test_sources_select_their_own_leaf(self) -> None:
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document, ".github/workflow-contract.yml"
        )
        expected_by_path: dict[str, set[str]] = {}
        for node in registry.nodes:
            if node.entrypoint is not None:
                entrypoint = node.entrypoint.as_posix()
                if entrypoint.startswith("tests/") and (ROOT / entrypoint).is_file():
                    expected_by_path.setdefault(entrypoint, set()).add(node.gate_id)
            if not node.argv or node.argv[0] != "run-unittest":
                continue
            for module in node.argv[1:]:
                if module.startswith("-"):
                    break
                source = f"{module.replace('.', '/')}.py"
                if (ROOT / source).is_file():
                    expected_by_path.setdefault(source, set()).add(node.gate_id)

        for path, expected_gate_ids in sorted(expected_by_path.items()):
            with self.subTest(path=path):
                actual_gate_ids = {
                    item.gate_id
                    for item in build_public_plan(
                        "changed", runner.ExecutionContext.LOCAL, (path,)
                    )
                }
                self.assertTrue(
                    expected_gate_ids & actual_gate_ids,
                    f"{path} does not select one of {sorted(expected_gate_ids)}",
                )

    def test_execution_environment_changes_select_their_consumer_leaf(self) -> None:
        # R01: a LAB, admission, dispatch or Compose-start change runs its own
        # consumers in local and hosted plans, not both broad bundles.
        # A LAB or Compose-start path still reaches compose-baseline through
        # the template-security aggregate; that deploy guarantee is kept.
        leaf = "leaf.execution-environment-regressions"
        baseline = "leaf.compose-baseline-regressions"
        integrity = "leaf.repository-integrity-regressions"
        for path, excluded in (
            ("scripts/operations/lab.py", {integrity}),
            ("labs/couchdb/docker-compose.yml", {integrity}),
            ("tests/validation/test_lab_controller.py", {integrity}),
            ("scripts/lib/ops/environment_admission.py", {baseline, integrity}),
            ("scripts/lib/ops/dispatch_process.py", {baseline, integrity}),
            ("scripts/lib/ops/compose_start.py", {integrity}),
        ):
            for context in (
                runner.ExecutionContext.LOCAL,
                runner.ExecutionContext.PULL_REQUEST,
            ):
                with self.subTest(path=path, context=context):
                    ids = {
                        item.gate_id
                        for item in build_public_plan("changed", context, (path,))
                    }
                    self.assertIn(leaf, ids)
                    self.assertFalse(excluded & ids)

    def test_newly_routed_producers_retain_their_existing_guarantees(self) -> None:
        baseline = "leaf.compose-baseline-regressions"
        control = "leaf.repo-contracts-control-plane-regressions"
        integrity = "leaf.repository-integrity-regressions"
        shell = "leaf.local-shell-syntax"
        supply = "leaf.supply-chain-fixture-policy"
        for path, expected in (
            ("scripts/operations/storybook_image.py", {baseline}),
            ("scripts/operations/storybook_design_export.py", {baseline}),
            ("tests/validation/test_storybook_image.py", {baseline}),
            ("scripts/validation/check-text-style.py", {control}),
            ("scripts/validation/check-agent-governance-contract.py", {integrity}),
            ("scripts/knowledge/report-graphify-health.sh", {shell, integrity}),
            ("scripts/lib/ops/compose-core-readiness.sh", {shell, supply}),
            ("scripts/operations/sync-update-ledger.sh", {shell, supply, integrity}),
            ("scripts/security/seed-grype-db-cache.sh", {shell, supply}),
            ("scripts/security/verify-sample-service-supply-chain.sh", {shell, supply}),
            ("scripts/validation/check-candidate-preflight.sh", {shell, integrity}),
            ("tests/lib/ops/_support.py", {supply}),
        ):
            with self.subTest(path=path):
                plan = build_public_plan(
                    "changed", runner.ExecutionContext.LOCAL, (path,)
                )
                ids = {item.gate_id for item in plan}
                self.assertLessEqual(expected, ids)
                self.assertFalse(set(contract.DOCUMENT_REGRESSION_GATE_IDS) & ids)

    def test_prerequisites_follow_the_selected_plan(self) -> None:
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document, ".github/workflow-contract.yml"
        )
        public = contract.parse_public_gate_contract(document)

        def requirements(paths: tuple[str, ...]):
            selected = contract.select_public_suites(public, "changed", paths)
            plan = runner.build_public_validation_plan(
                registry,
                contract.public_root_gate_ids(public, selected, changed_paths=paths),
                public,
                selected,
                runner.ExecutionContext.PULL_REQUEST,
                root=ROOT,
            )
            return runner.selected_prerequisites(plan, paths)

        self.assertEqual(
            runner.SelectedPrerequisites(node=False, docker=False, precommit=True),
            requirements(("docs/03.specs/0001-example/spec.md",)),
        )
        self.assertEqual(
            runner.SelectedPrerequisites(node=False, docker=False, precommit=True),
            requirements(("README.md",)),
        )
        self.assertEqual(
            # A LAB path also renders its Compose (labs/ prefix).
            runner.SelectedPrerequisites(
                node=True, docker=True, compose=True, playwright=True, precommit=True
            ),
            requirements(("labs/storybook/nextjs/package.json",)),
        )
        self.assertEqual(
            runner.SelectedPrerequisites(
                node=True, docker=True, compose=True, playwright=False, precommit=True
            ),
            requirements(("infra/01-gateway/docker-compose.yml",)),
        )

    def test_promoted_node_consumers_require_node_directly(self) -> None:
        for gate_id in (
            "leaf.compose-baseline-regressions",
            "leaf.repository-integrity-regressions",
        ):
            with self.subTest(gate_id=gate_id):
                invocation = _invocation(
                    gate_id,
                    "scripts/lib/gate/ci_gate_adapters.py",
                )
                self.assertEqual(
                    runner.SelectedPrerequisites(
                        node=True,
                        docker=False,
                        compose=gate_id == "leaf.repository-integrity-regressions",
                    ),
                    runner.selected_prerequisites((invocation,), ()),
                )

    def test_opsflow_smtp_hosted_leaf_requires_node_without_docker(self) -> None:
        invocation = dataclasses.replace(
            _invocation(
                "leaf.opsflow-smtp-node-coverage",
                "scripts/lib/gate/ci_gate_adapters.py",
            ),
            argv=("run-opsflow-smtp-npm", "coverage"),
        )
        self.assertEqual(
            runner.SelectedPrerequisites(node=True, docker=False),
            runner.selected_prerequisites(
                (invocation,),
                (
                    "infra/07-workflow/n8n/workloads/manifest-outbox-notifier/"
                    "nodes/OpsflowSmtp/transport.ts",
                ),
            ),
        )

    def test_unknown_path_blocks_even_with_an_admitted_document(self) -> None:
        for paths in (
            (
                "docs/03.specs/0200-path-aware-pr-regressions/spec.md",
                "unknown-root.txt",
            ),
            ("unknown-root.txt",),
        ):
            with self.subTest(paths=paths):
                with self.assertRaisesRegex(contract.GateContractError, "unmapped"):
                    build_public_plan("changed", runner.ExecutionContext.LOCAL, paths)

    def test_full_plan_keeps_document_regressions_once(self) -> None:
        plan = build_public_plan("full", runner.ExecutionContext.LOCAL)
        ids = [item.gate_id for item in plan]
        self.assertEqual(1, ids.count("leaf.local-document-metadata-tests"))
        for gate_id in contract.DOCUMENT_REGRESSION_GATE_IDS:
            self.assertEqual(1, ids.count(gate_id))

    def test_relevant_frontend_failure_propagates(self) -> None:
        document = contract.load_contract_document(ROOT)
        registry = contract.parse_gate_registry(
            document, ".github/workflow-contract.yml"
        )
        public = contract.parse_public_gate_contract(document)
        paths = ("labs/storybook/nextjs/package-lock.json",)
        selected = contract.select_public_suites(public, "changed", paths)
        plan = runner.build_public_validation_plan(
            registry,
            contract.public_root_gate_ids(public, selected, changed_paths=paths),
            public,
            selected,
            runner.ExecutionContext.PULL_REQUEST,
        )
        self.assertIn("leaf.frontend-quality", {item.gate_id for item in plan})
        self.assertEqual(
            23,
            runner.execute_execution_plan(
                ROOT,
                plan,
                {"PATH": os.defpath},
                executor=lambda invocation: (
                    23 if invocation.gate_id == "leaf.frontend-quality" else 0
                ),
            ),
        )

    def test_every_public_plan_has_unique_canonical_invocations(self) -> None:
        cases = (
            ("changed", runner.ExecutionContext.LOCAL),
            ("changed", runner.ExecutionContext.PULL_REQUEST),
            ("full", runner.ExecutionContext.LOCAL),
            ("full", runner.ExecutionContext.PUSH),
            ("full", runner.ExecutionContext.WORKFLOW_DISPATCH),
        )
        for profile, context in cases:
            with self.subTest(profile=profile, context=context):
                plan = build_public_plan(profile, context)
                keys = [
                    runner.canonical_invocation_key(
                        ROOT, item, profile=profile, context=context
                    )
                    for item in plan
                ]
                self.assertEqual(len(keys), len(set(keys)))

    def test_required_runner_interfaces_are_exact(self) -> None:
        self.assertEqual(
            (
                "gate_id",
                "entrypoint",
                "argv",
                "cwd",
                "allowed_env_keys",
                "timeout_seconds",
                "security_db",
            ),
            tuple(field.name for field in dataclasses.fields(runner.GateInvocation)),
        )

    def test_fake_executor_receives_each_leaf_once_in_order(self) -> None:
        seen: list[str] = []
        plan = (
            _invocation("setup.frontend", "scripts/validation/setup.py"),
            _invocation("leaf.repository", "scripts/validation/leaf.py"),
        )
        result = runner.execute_execution_plan(
            pathlib.Path.cwd(),
            plan,
            environ={"PATH": "/usr/bin", "GIT_DIR": "/tmp/hostile"},
            executor=lambda invocation: seen.append(invocation.gate_id) or 0,
        )
        self.assertEqual(0, result)
        self.assertEqual(["setup.frontend", "leaf.repository"], seen)

    def test_nonzero_fake_child_is_propagated_and_stops_plan(self) -> None:
        seen: list[str] = []

        def execute(invocation: runner.GateInvocation) -> int:
            seen.append(invocation.gate_id)
            return 17

        self.assertEqual(
            17,
            runner.execute_execution_plan(
                pathlib.Path.cwd(),
                (
                    _invocation("leaf.first", "first.py"),
                    _invocation("leaf.second", "second.py"),
                ),
                {"PATH": "/usr/bin"},
                executor=execute,
            ),
        )
        self.assertEqual(["leaf.first"], seen)

    def test_cli_rejects_obsolete_and_unknown_arguments(self) -> None:
        for arguments in (
            ["--profile", "full", "--gate", "leaf.repo-contracts"],
            ["--profile", "full", "--all"],
            ["--profile", "full", "--list"],
            ["--profile", "full", "--dry-run"],
        ):
            with self.subTest(arguments=arguments):
                stderr = io.StringIO()
                with mock.patch("sys.stderr", stderr):
                    result = runner.main(arguments)
                self.assertEqual(2, result)
                self.assertIn("ci-gate-cli-arguments", stderr.getvalue())
        stderr = io.StringIO()
        root = pathlib.Path(__file__).resolve().parents[2]
        with (
            mock.patch("sys.stderr", stderr),
            mock.patch.dict(
                os.environ, {"HYHOME_CI_GATE_ROOT": str(root)}, clear=False
            ),
        ):
            self.assertEqual(1, runner.main(["--profile", "local-harness"]))
        self.assertIn("ci-gate-profile-unknown", stderr.getvalue())

    def test_full_explain_is_deterministic_and_does_not_execute(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        plan = build_public_plan("full", runner.ExecutionContext.LOCAL)
        expected = runner.render_public_validation_plan(
            plan,
            public,
            public.suite_names,
            runner.ExecutionContext.LOCAL,
            profile="full",
        )
        with (
            mock.patch.object(runner, "execute_execution_plan") as execute,
            mock.patch("sys.stdout", new_callable=io.StringIO) as stdout,
            mock.patch.dict(
                os.environ, {"HYHOME_CI_GATE_ROOT": str(root)}, clear=False
            ),
        ):
            self.assertEqual(0, runner.main(["--profile", "full", "--explain"]))
        execute.assert_not_called()
        self.assertEqual(expected, tuple(stdout.getvalue().splitlines()))

    def test_explain_reports_admitted_invocations_its_rows_do_not_show(self) -> None:
        # A plan of internal admissions only printed nothing and exited 0, the
        # same output as "no gate selected" (a retired Spec task recorded it as NOT_RUN).
        root = pathlib.Path(__file__).resolve().parents[2]
        with (
            mock.patch.object(runner, "execute_execution_plan") as execute,
            mock.patch.object(
                runner,
                "collect_changed_paths",
                return_value=("scripts/validation/check-p03-hermes.py",),
            ),
            mock.patch("sys.stdout", new_callable=io.StringIO) as stdout,
            mock.patch("sys.stderr", new_callable=io.StringIO) as stderr,
            mock.patch.dict(
                os.environ, {"HYHOME_CI_GATE_ROOT": str(root)}, clear=False
            ),
        ):
            self.assertEqual(0, runner.main(["--profile", "changed", "--explain"]))
        execute.assert_not_called()
        self.assertNotIn("leaf.p03-hermes", stdout.getvalue())
        self.assertIn("leaf.p03-hermes", stderr.getvalue())
        self.assertIn("not listed above", stderr.getvalue())

    def test_crosswalk_reports_every_leaf_without_executing(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        with (
            mock.patch.object(runner, "execute_execution_plan") as execute,
            mock.patch("sys.stdout", new_callable=io.StringIO) as stdout,
            mock.patch.dict(
                os.environ, {"HYHOME_CI_GATE_ROOT": str(root)}, clear=False
            ),
        ):
            self.assertEqual(0, runner.main(["--profile", "full", "--crosswalk"]))
        execute.assert_not_called()
        lines = stdout.getvalue().splitlines()
        registry = contract.parse_gate_registry(
            contract.load_contract_document(ROOT), "contract"
        )
        leaves = [n.gate_id for n in registry.nodes if n.kind is contract.GateKind.LEAF]
        self.assertEqual(leaves, [line.split("\t")[0] for line in lines[1:-1]])
        self.assertTrue(lines[-1].startswith(f"# leaves={len(leaves)} "))

    def test_crosswalk_rejects_every_other_report_option(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        for option in ("--explain", "--requirements", "--local-only"):
            with self.subTest(option=option):
                with (
                    mock.patch("sys.stdout", new_callable=io.StringIO) as stdout,
                    mock.patch("sys.stderr", new_callable=io.StringIO) as stderr,
                    mock.patch.dict(
                        os.environ, {"HYHOME_CI_GATE_ROOT": str(root)}, clear=False
                    ),
                ):
                    status = runner.main(["--profile", "full", "--crosswalk", option])
                self.assertEqual(2, status)
                self.assertEqual("", stdout.getvalue())
                self.assertIn("ci-gate-cli-arguments", stderr.getvalue())

    def _hosted_job_main(
        self,
        *arguments: str,
        paths: tuple[str, ...] = ("scripts/lib/document_governance/example.py",),
    ) -> tuple[int, str, str]:
        environment = {
            "HYHOME_CI_GATE_ROOT": str(ROOT),
            "PATH": os.defpath,
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "pull_request",
            "EVENT_NAME": "pull_request",
            "PR_BASE_SHA": "a" * 40,
            "PR_HEAD_SHA": "b" * 40,
        }
        with (
            mock.patch.dict(os.environ, environment, clear=True),
            mock.patch.object(
                runner,
                "_authenticated_execution_environment",
                return_value=environment,
            ),
            mock.patch.object(
                runner,
                "collect_changed_paths",
                return_value=paths,
            ),
            mock.patch("sys.stdout", new_callable=io.StringIO) as stdout,
            mock.patch("sys.stderr", new_callable=io.StringIO) as stderr,
        ):
            status = runner.main(["--profile", "changed", *arguments])
        return status, stdout.getvalue(), stderr.getvalue()

    def test_job_option_selects_only_that_jobs_leaves(self) -> None:
        documents = {
            *contract.DOCUMENT_REGRESSION_GATE_IDS,
            "leaf.local-document-metadata-tests",
            "leaf.local-document-corpus-lifecycle-tests",
            "leaf.docs-traceability",
            "leaf.operations-catalog",
            "leaf.repo-metadata-base",
            "leaf.repo-document-metadata",
            "leaf.local-document-corpus-lifecycle",
        }
        status, out, err = self._hosted_job_main(
            "--explain", "--job", "candidate-documents"
        )
        self.assertEqual((0, ""), (status, err))
        selected = {line.split("\t")[1] for line in out.splitlines()}
        self.assertEqual(documents, selected)
        status, out, err = self._hosted_job_main("--explain", "--job", "candidate-core")
        self.assertEqual((0, ""), (status, err))
        selected = {line.split("\t")[1] for line in out.splitlines()}
        self.assertTrue(selected)
        self.assertFalse(selected & documents)
        self.assertFalse(selected & set(self._local_only_ids()))

    @staticmethod
    def _local_only_ids() -> tuple[str, ...]:
        return contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        ).local_only_gate_ids

    def test_job_option_rejects_unknown_job_and_report_options(self) -> None:
        status, out, err = self._hosted_job_main("--explain", "--job", "candidate-x")
        self.assertEqual((1, ""), (status, out))
        self.assertIn("ci-gate-job-unknown", err)
        for option in ("--crosswalk", "--local-only"):
            with self.subTest(option=option):
                status, out, err = self._hosted_job_main(
                    option, "--job", "candidate-core"
                )
                self.assertEqual((2, ""), (status, out))
                self.assertIn("ci-gate-cli-arguments", err)

    def test_job_plans_partition_every_hosted_leaf_exactly_once(self) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        local_only = set(public.local_only_gate_ids)
        for profile, paths in (
            ("changed", ("scripts/lib/document_governance/example.py",)),
            # No document rule maps this path: only the two gates
            # that every change selects are left.
            ("changed", ("scripts/lib/gate/example.py",)),
            ("full", ()),
        ):
            plan = build_public_plan(
                profile, runner.ExecutionContext.PULL_REQUEST, paths
            )
            hosted = [item.gate_id for item in plan if item.gate_id not in local_only]
            by_job = [
                [item.gate_id for item in runner.select_job_plan(plan, public, job)]
                for job in public.job_names
            ]
            with self.subTest(profile=profile, paths=paths):
                self.assertEqual(
                    sorted(hosted), sorted(itertools.chain.from_iterable(by_job))
                )
                self.assertEqual(
                    paths == ("scripts/lib/gate/example.py",),
                    by_job[1] == ["leaf.docs-traceability", "leaf.operations-catalog"],
                )
                self.assertTrue(by_job[0])
        self.assertIn("leaf.release-regressions", {item.gate_id for item in plan})
        self.assertIn("leaf.docs-traceability", {item.gate_id for item in plan})

    def test_empty_job_plan_is_inapplicable_only_before_execution(
        self,
    ) -> None:
        # Every change selects the link gate today. A job left without a gate
        # must still neither seed evidence nor execute, and must say so.
        path = ("scripts/lib/gate/example.py",)
        with (
            mock.patch.object(runner, "execute_execution_plan") as execute,
            mock.patch.object(runner, "seed_execution_evidence") as seed,
            mock.patch.object(runner, "select_job_plan", return_value=()),
        ):
            status, out, err = self._hosted_job_main(
                "--requirements", "--job", "candidate-documents", paths=path
            )
            self.assertEqual((0, ""), (status, err))
            self.assertEqual(
                "node=false\ndocker=false\ncompose=false\n"
                "playwright=false\nprecommit=false\nselected=false\n",
                out,
            )
            status, out, err = self._hosted_job_main(
                "--job", "candidate-documents", paths=path
            )
            self.assertEqual((1, ""), (status, out))
            self.assertIn("ci-gate-empty-job-plan", err)
            status, out, err = self._hosted_job_main(
                "--explain", "--job", "candidate-documents", paths=path
            )
            self.assertEqual((0, "", ""), (status, out, err))
        execute.assert_not_called()
        seed.assert_not_called()
        status, out, err = self._hosted_job_main(
            "--requirements", "--job", "candidate-core", paths=path
        )
        self.assertEqual((0, ""), (status, err))
        self.assertIn("selected=true\n", out)

    def test_routing_reports_a_job_without_a_gate_as_unselected(self) -> None:
        with (
            mock.patch.object(runner, "select_job_plan", return_value=()),
            mock.patch.object(
                runner, "prepare_candidate_plan", return_value=("{}", "digest")
            ),
        ):
            status, out, err = self._hosted_job_main(
                "--routing", "--job", "candidate-documents"
            )
        self.assertEqual((0, ""), (status, err))
        self.assertIn("selected=false\n", out)

    def test_selected_hosted_job_requires_seed_evidence(self) -> None:
        with mock.patch.object(runner, "execute_execution_plan") as execute:
            status, stdout, stderr = self._hosted_job_main("--job", "candidate-core")
        self.assertEqual((1, ""), (status, stdout))
        self.assertIn("ci-gate-required-job-evidence", stderr)
        execute.assert_not_called()

    def test_routing_accepts_only_changed_document_selection(self) -> None:
        for arguments in (
            (),
            ("--job", "candidate-core"),
            ("--job", "candidate-documents", "--profile", "full"),
            *(
                ("--job", "candidate-documents", option)
                for option in (
                    "--crosswalk",
                    "--explain",
                    "--local-only",
                    "--requirements",
                )
            ),
        ):
            with self.subTest(arguments=arguments):
                status, out, err = self._hosted_job_main("--routing", *arguments)
                self.assertEqual((2, ""), (status, out))
                self.assertIn("ci-gate-cli-arguments", err)
        with (
            mock.patch.dict(os.environ, {}, clear=True),
            contextlib.redirect_stdout(io.StringIO()) as out,
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            status = runner.main(
                ["--profile", "changed", "--job", "candidate-documents", "--routing"]
            )
        self.assertEqual((1, ""), (status, out.getvalue()))
        self.assertIn("ci-gate-routing-context", err.getvalue())

    def test_routing_uses_stdlib_and_authenticated_merge_without_evidence(self) -> None:
        from scripts.lib.document_governance.common_document import (
            ADAPTER_PATH,
            CORE_PATH,
        )

        contract_path = ".github/workflow-contract.yml"
        registry = contract.parse_gate_registry(
            contract.load_contract_document(ROOT), contract_path
        )
        input_paths = {contract_path, "scripts/manifest.yaml", CORE_PATH, ADAPTER_PATH}
        for node in registry.nodes:
            if node.entrypoint is not None:
                input_paths.add(node.entrypoint.as_posix())
            if node.rule_owner:
                input_paths.add(node.rule_owner.partition("#")[0])
        with tempfile.TemporaryDirectory() as directory:
            repo = self._changed_path_repo(pathlib.Path(directory))
            for relative in sorted(input_paths):
                target = repo / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            for node in registry.nodes:
                if node.cwd is not None:
                    (repo / node.cwd).mkdir(parents=True, exist_ok=True)
            self._git(repo, "add", "-A")
            self._git(repo, "commit", "-qm", "gate contract inputs")
            base = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            command = (
                sys.executable,
                "-S",
                "-B",
                "-c",
                "import pathlib, runpy, sys\n"
                "from tests.lib.gate.subprocess_support import root_owned_system_git_fixture\n"
                "entrypoint = pathlib.Path(sys.argv.pop(1))\n"
                "sys.path.insert(0, str(entrypoint.parent))\n"
                "with root_owned_system_git_fixture():\n"
                "    runpy.run_path(str(entrypoint), run_name='__main__')\n",
                str(ROOT / "scripts/validation/run-ci-gate.py"),
                "--profile",
                "changed",
                "--job",
                "candidate-documents",
                "--routing",
            )
            evidence = pathlib.Path(directory, "evidence")
            for index, (relative, selected) in enumerate(
                (
                    # A test path selects the documents job for the link gate.
                    ("tests/validation/test_wiki_access.py", "true"),
                    ("scripts/lib/document_governance/example.py", "true"),
                )
            ):
                with self.subTest(relative=relative):
                    self._git(repo, "checkout", "-qb", f"candidate-{index}", base)
                    candidate = repo / relative
                    candidate.parent.mkdir(parents=True, exist_ok=True)
                    candidate.write_text("candidate\n", encoding="utf-8")
                    self._git(repo, "add", relative)
                    self._git(repo, "commit", "-qm", "candidate input")
                    head = self._git(repo, "rev-parse", "HEAD").stdout.strip()
                    self._git(repo, "checkout", "-q", "--detach", base)
                    self._git(repo, "merge", "--no-ff", "-qm", "candidate merge", head)
                    merge = self._git(repo, "rev-parse", "HEAD").stdout.strip()
                    environment = {
                        "PATH": os.defpath,
                        "HYHOME_CI_GATE_ROOT": str(repo),
                        "GITHUB_ACTIONS": "true",
                        "GITHUB_EVENT_NAME": "pull_request",
                        "GITHUB_SHA": merge,
                        "TRUSTED_EVENT_NAME": "pull_request",
                        "TRUSTED_MERGE_SHA": merge,
                        "TRUSTED_BASE_SHA": base,
                        "TRUSTED_HEAD_SHA": head,
                        "TRUSTED_GIT_PATH": (
                            shutil.which("git", path=os.defpath) or "/usr/bin/git"
                        ),
                        "CI_GATE_EVIDENCE_DIR": str(evidence),
                    }
                    result = subprocess.run(
                        command,
                        cwd=ROOT,
                        env=environment,
                        capture_output=True,
                        text=True,
                        check=False,
                        timeout=30,
                    )
                    self.assertEqual(0, result.returncode, result.stderr)
                    outputs = dict(
                        line.split("=", 1) for line in result.stdout.splitlines()
                    )
                    self.assertEqual(
                        {"selected", "plan", "plan-sha256"}, outputs.keys()
                    )
                    self.assertEqual(selected, outputs["selected"])
                    self.assertEqual(
                        hashlib.sha256(outputs["plan"].encode()).hexdigest(),
                        outputs["plan-sha256"],
                    )
                    prepared = json.loads(outputs["plan"])
                    self.assertEqual(
                        (base, head, merge),
                        tuple(
                            prepared[key]
                            for key in ("base_sha", "head_sha", "merge_sha")
                        ),
                    )
                    self.assertEqual("", result.stderr)
            result = subprocess.run(
                command,
                cwd=ROOT,
                env={**environment, "TRUSTED_BASE_SHA": head},
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertEqual((1, ""), (result.returncode, result.stdout))
            self.assertIn("ci-gate-execution-context", result.stderr)
            (repo / CORE_PATH).unlink()
            missing_contract = subprocess.run(
                command,
                cwd=ROOT,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertEqual(
                (1, ""), (missing_contract.returncode, missing_contract.stdout)
            )
            self.assertIn("ci-gate-rule-owner", missing_contract.stderr)
            self.assertFalse(evidence.exists())

    def test_requirements_reports_prerequisites_without_executing(self) -> None:
        environment = {
            "HYHOME_CI_GATE_ROOT": str(ROOT),
            "PATH": os.defpath,
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "pull_request",
            "EVENT_NAME": "pull_request",
            "PR_BASE_SHA": "a" * 40,
            "PR_HEAD_SHA": "b" * 40,
        }
        with (
            mock.patch.dict(os.environ, environment, clear=True),
            mock.patch.object(
                runner,
                "_authenticated_execution_environment",
                return_value=environment,
            ),
            mock.patch.object(
                runner,
                "collect_changed_paths",
                return_value=("docs/03.specs/example.md",),
            ),
            mock.patch.object(runner, "execute_execution_plan") as execute,
            mock.patch("sys.stdout", new_callable=io.StringIO) as stdout,
        ):
            self.assertEqual(
                0,
                runner.main(["--profile", "changed", "--requirements"]),
            )
        execute.assert_not_called()
        self.assertEqual(
            "node=false\ndocker=false\ncompose=false\n"
            "playwright=false\nprecommit=true\nselected=true\n",
            stdout.getvalue(),
        )

    def test_requirements_seeds_authenticated_evidence_before_reporting(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            evidence = pathlib.Path(directory) / "ci-gate-evidence"
            environment = {
                "HYHOME_CI_GATE_ROOT": str(ROOT),
                "PATH": os.defpath,
                "GITHUB_ACTIONS": "true",
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_SHA": "c" * 40,
                "EVENT_NAME": "pull_request",
                "PR_BASE_SHA": "a" * 40,
                "PR_HEAD_SHA": "b" * 40,
                "GITHUB_RUN_ID": "12345",
                "GITHUB_RUN_ATTEMPT": "2",
                "GITHUB_JOB": "candidate-quality",
                "CI_GATE_EVIDENCE_DIR": str(evidence),
            }
            with (
                mock.patch.dict(os.environ, environment, clear=True),
                mock.patch.object(
                    runner,
                    "_authenticated_execution_environment",
                    return_value=environment,
                ),
                mock.patch.object(
                    runner,
                    "collect_changed_paths",
                    return_value=(".github/workflow-contract.yml",),
                ),
                mock.patch.object(
                    runner,
                    "_controller_toolchain",
                    return_value={"status": "fixture"},
                ),
                mock.patch.object(runner, "seed_execution_evidence") as seed,
                mock.patch("sys.stdout", new_callable=io.StringIO),
            ):
                self.assertEqual(
                    0,
                    runner.main(["--profile", "changed", "--requirements"]),
                )
            seed.assert_called_once()
            request = seed.call_args.args[3]
            self.assertEqual(evidence, request.directory)
            self.assertEqual("c" * 40, request.identity["input_sha"])
            self.assertEqual("a" * 40, request.identity["base_sha"])
            self.assertEqual("b" * 40, request.identity["head_sha"])
            self.assertTrue(request.selection_reasons)
            self.assertEqual({"status": "fixture"}, request.toolchain)
            self.assertTrue(
                all(
                    reason.startswith(("suite:", "root:", "dependency:"))
                    for reason in request.selection_reasons.values()
                )
            )

    def test_explicit_local_evidence_uses_clean_head_and_local_identity(self) -> None:
        toolchain = {"status": "CAPTURED"}
        runtime = {"node": {"status": "NOT_SELECTED"}}
        with (
            mock.patch.object(runner, "_local_clean_head", return_value="a" * 40),
            mock.patch.object(
                runner,
                "_local_toolchain_environment",
                return_value={"LOCAL_CAPTURE": "true"},
            ) as local_environment,
            mock.patch.object(
                runner, "_controller_toolchain", return_value=toolchain
            ) as capture_toolchain,
            mock.patch.object(
                runner, "_runtime_observation", return_value=runtime
            ) as capture_runtime,
            mock.patch.object(runner.time, "time_ns", return_value=123456789),
        ):
            request = runner._execution_evidence_request(
                {
                    "PATH": os.defpath,
                    "CI_GATE_EVIDENCE_DIR": "/tmp/local-evidence",
                },
                root=ROOT,
                profile="full",
                context=runner.ExecutionContext.LOCAL,
                selection_reasons={"leaf.example": "root:ci.full"},
                node_selected=False,
                observe_runtime=True,
            )
        self.assertIsNotNone(request)
        assert request is not None
        self.assertEqual(
            {
                "event_name": "local",
                "profile": "full",
                "execution_context": "local",
                "input_sha": "a" * 40,
                "base_sha": "NOT_AVAILABLE",
                "head_sha": "a" * 40,
                "run_id": "123456789",
                "run_attempt": "1",
                "job": "local",
            },
            request.identity,
        )
        self.assertIs(request.toolchain, toolchain)
        self.assertIs(request.runtime_observation, runtime)
        local_environment.assert_called_once_with(
            {
                "PATH": os.defpath,
                "CI_GATE_EVIDENCE_DIR": "/tmp/local-evidence",
            },
            node_selected=False,
        )
        capture_toolchain.assert_called_once_with(
            ROOT, {"LOCAL_CAPTURE": "true"}, node_selected=False
        )
        capture_runtime.assert_called_once_with(
            {"LOCAL_CAPTURE": "true"}, node_selected=False
        )

    def test_local_evidence_head_rejects_tracked_worktree_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = self._changed_path_repo(pathlib.Path(directory))
            expected = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            self.assertEqual(expected, runner._local_clean_head(repo))
            tracked = repo / "modified.txt"
            tracked.write_text("drift\n", encoding="utf-8")
            with self.assertRaisesRegex(runner.GateContractError, "clean Git HEAD"):
                runner._local_clean_head(repo)

    def test_local_toolchain_environment_records_resolved_allowlisted_tools(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            bin_path = pathlib.Path(directory)
            for name, version in (("uv", "uv 0.12.18"), ("node", "v26.13.1")):
                executable = bin_path / name
                executable.write_text(
                    f"#!/bin/sh\nprintf '%s\\n' '{version}'\n",
                    encoding="utf-8",
                )
                executable.chmod(0o755)
            captured = runner._local_toolchain_environment(
                {"PATH": str(bin_path)}, node_selected=True
            )
        for name in ("GIT", "PYTHON", "UV", "NODE"):
            path = pathlib.Path(captured[f"TRUSTED_{name}_PATH"])
            self.assertTrue(path.is_absolute())
            self.assertRegex(captured[f"TRUSTED_{name}_SHA256"], r"^[0-9a-f]{64}$")
            self.assertTrue(captured[f"TRUSTED_{name}_VERSION"])
        self.assertEqual("uv 0.12.18", captured["TRUSTED_UV_VERSION"])
        self.assertEqual("v26.13.1", captured["TRUSTED_NODE_VERSION"])
        self.assertTrue(captured["TRUSTED_IMAGE_OS"].startswith("LOCAL-"))

    def test_trusted_git_rejects_unsafe_executable_metadata(self) -> None:
        regular = stat.S_IFREG | 0o755
        cases = (
            ("root-owned", "/usr/bin/git", regular, 0, True, True),
            ("unmapped-owner", "/usr/bin/git", regular, 65534, True, False),
            ("user-owned", "/tmp/user-git", regular, 1000, True, False),
            ("group-writable", "/usr/bin/git", regular | stat.S_IWGRP, 0, True, False),
            ("other-writable", "/usr/bin/git", regular | stat.S_IWOTH, 0, True, False),
            ("directory", "/usr/bin/git", stat.S_IFDIR | 0o755, 0, True, False),
            ("not-executable", "/usr/bin/git", regular, 0, False, False),
            ("relative", "git", regular, 0, True, False),
            ("parent-traversal", "/usr/bin/../bin/git", regular, 0, True, False),
        )
        for label, path, mode, owner, executable, accepted in cases:
            metadata = os.stat_result((mode, 0, 0, 1, owner, 0, 0, 0, 0, 0))
            with (
                self.subTest(case=label),
                mock.patch.object(pathlib.Path, "stat", return_value=metadata),
                mock.patch.object(os, "access", return_value=executable),
            ):
                environment = {"TRUSTED_GIT_PATH": path}
                if accepted:
                    self.assertEqual(path, runner._trusted_git_executable(environment))
                else:
                    with self.assertRaisesRegex(runner.GateContractError, "system Git"):
                        runner._trusted_git_executable(environment)
        with (
            mock.patch.object(pathlib.Path, "stat", side_effect=FileNotFoundError),
            self.assertRaisesRegex(runner.GateContractError, "system Git"),
        ):
            runner._trusted_git_executable({"TRUSTED_GIT_PATH": "/missing/git"})

    def test_hosted_paths_include_base_side_rename_in_merge_candidate(self) -> None:
        with (
            tempfile.TemporaryDirectory() as directory,
            root_owned_system_git_fixture(),
        ):
            repo = self._changed_path_repo(pathlib.Path(directory))
            old_path = repo / "old.md"
            original = "one\ntwo\nthree\nfour\nfive\n"
            old_path.write_text(original, encoding="utf-8")
            self._git(repo, "add", "old.md")
            self._git(repo, "commit", "-qm", "original path")
            branch = self._git(repo, "branch", "--show-current").stdout.strip()
            self._git(repo, "checkout", "-qb", "candidate")
            old_path.write_text(original + "PR contribution\n", encoding="utf-8")
            self._git(repo, "commit", "-qam", "edit old path")
            head = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            self._git(repo, "checkout", "-q", branch)
            self._git(repo, "mv", "old.md", "renamed.md")
            self._git(repo, "commit", "-qm", "rename on base")
            base = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            self._git(repo, "merge", "--no-ff", "-qm", "merge candidate", "candidate")
            merge = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            authenticated = runner._authenticated_execution_environment(
                repo,
                {
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_SHA": merge,
                    "TRUSTED_EVENT_NAME": "pull_request",
                    "TRUSTED_MERGE_SHA": merge,
                    "TRUSTED_BASE_SHA": base,
                    "TRUSTED_HEAD_SHA": head,
                    "TRUSTED_GIT_PATH": shutil.which("git") or "/usr/bin/git",
                },
            )
            self.assertEqual(
                ("old.md", "renamed.md"),
                runner.collect_changed_paths(repo, authenticated),
            )

    def test_pull_request_identity_is_bound_to_raw_merge_topology(self) -> None:
        with (
            tempfile.TemporaryDirectory() as directory,
            root_owned_system_git_fixture(),
        ):
            repo = self._changed_path_repo(pathlib.Path(directory))
            base = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            initial_branch = self._git(
                repo, "rev-parse", "--abbrev-ref", "HEAD"
            ).stdout.strip()
            self._git(repo, "checkout", "-qb", "candidate")
            (repo / "candidate.txt").write_text("candidate\n", encoding="utf-8")
            self._git(repo, "add", "candidate.txt")
            self._git(repo, "commit", "-qm", "candidate")
            head = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            self._git(repo, "checkout", "-q", initial_branch)
            self._git(repo, "merge", "--no-ff", "-qm", "merge candidate", "candidate")
            merge = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            self._git(repo, "replace", merge, base)
            environment = {
                "PATH": str(pathlib.Path(directory) / "hostile-bin"),
                "GITHUB_ACTIONS": "true",
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_SHA": merge,
                "TRUSTED_EVENT_NAME": "pull_request",
                "TRUSTED_MERGE_SHA": merge,
                "TRUSTED_BASE_SHA": base,
                "TRUSTED_HEAD_SHA": head,
                "TRUSTED_GIT_PATH": shutil.which("git") or "/usr/bin/git",
                "GIT_DIR": "/tmp/hostile",
                "GIT_CONFIG_GLOBAL": "/tmp/hostile-config",
            }
            hostile_bin = pathlib.Path(environment["PATH"])
            hostile_bin.mkdir()
            fake_git = hostile_bin / "git"
            fake_git.write_text("#!/bin/sh\nexit 99\n", encoding="utf-8")
            fake_git.chmod(0o755)
            authenticated = runner._authenticated_execution_environment(
                repo, environment
            )
            self.assertEqual(base, authenticated["PR_BASE_SHA"])
            self.assertEqual(head, authenticated["PR_HEAD_SHA"])
            self.assertEqual("pull_request", authenticated["EVENT_NAME"])
            self.assertEqual(
                ("candidate.txt",),
                runner.collect_changed_paths(repo, authenticated),
            )

            workflow_environment = {
                **environment,
                "HYHOME_CI_GATE_ROOT": str(repo),
            }
            document = contract.load_contract_document(ROOT)
            with (
                mock.patch.dict(os.environ, workflow_environment, clear=True),
                mock.patch.object(
                    runner, "load_contract_document", return_value=document
                ),
                mock.patch.object(runner, "validate_gate_registry", return_value=()),
                mock.patch.object(runner, "validate_rule_owners", return_value=()),
                mock.patch.object(
                    runner,
                    "collect_changed_paths",
                    return_value=("docs/03.specs/example.md",),
                ),
                mock.patch.object(
                    runner, "build_public_validation_plan", return_value=()
                ),
                mock.patch("sys.stdout", new_callable=io.StringIO) as stdout,
            ):
                self.assertEqual(
                    0,
                    runner.main(["--profile", "changed", "--requirements"]),
                )
            self.assertEqual(
                "node=false\ndocker=false\ncompose=false\n"
                "playwright=false\nprecommit=false\nselected=true\n",
                stdout.getvalue(),
            )

            poisoned = {
                **environment,
                "EVENT_NAME": "push",
                "PUSH_BEFORE_SHA": "0" * 40,
            }
            with self.assertRaises(contract.GateContractError) as raised:
                runner._authenticated_execution_environment(repo, poisoned)
            self.assertEqual("ci-gate-execution-context", raised.exception.code)

            for key, value in (
                ("PR_BASE_SHA", "f" * 40),
                ("PR_HEAD_SHA", "e" * 40),
                ("TRUSTED_BASE_SHA", "d" * 40),
                ("TRUSTED_MERGE_SHA", "c" * 40),
                ("TRUSTED_GIT_PATH", str(fake_git)),
            ):
                with self.subTest(key=key):
                    with self.assertRaises(contract.GateContractError):
                        runner._authenticated_execution_environment(
                            repo, {**environment, key: value}
                        )

    def test_moved_pull_request_base_is_not_reused_after_the_check(self) -> None:
        """W06 counterexample: the base branch moved after the candidate check."""
        row = {
            "gate_id": "leaf.example",
            "argv": ["scripts/validation/example.py"],
            "selection_reason": "changed_path",
            "environment_keys": [],
            "source": {
                "path": "scripts/validation/example.py",
                "sha256": "4" * 64,
                "git_object": "5" * 40,
                "size_bytes": 1,
            },
            "tool_image_digest": "NOT_AVAILABLE",
        }

        def request_identity(environment, root):
            with mock.patch.object(runner, "_controller_toolchain", return_value=None):
                request = runner._execution_evidence_request(
                    {
                        **environment,
                        "GITHUB_RUN_ID": "1",
                        "GITHUB_RUN_ATTEMPT": "1",
                        "GITHUB_JOB": "candidate-quality",
                        "CI_GATE_EVIDENCE_DIR": str(root / "unused"),
                    },
                    root=root,
                    profile="changed",
                    context=runner.ExecutionContext.PULL_REQUEST,
                    selection_reasons={},
                    node_selected=False,
                    observe_runtime=False,
                )
            return request.identity

        with (
            tempfile.TemporaryDirectory() as directory,
            root_owned_system_git_fixture(),
        ):
            repo = self._changed_path_repo(pathlib.Path(directory))
            git = self._git
            trunk = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
            base_one = git(repo, "rev-parse", "HEAD").stdout.strip()
            git(repo, "checkout", "-qb", "candidate")
            (repo / "candidate.txt").write_text("candidate\n", encoding="utf-8")
            git(repo, "add", "candidate.txt")
            git(repo, "commit", "-qm", "candidate")
            head = git(repo, "rev-parse", "HEAD").stdout.strip()
            git(repo, "checkout", "-q", trunk)
            git(repo, "merge", "--no-ff", "-qm", "merge one", "candidate")
            merge_one = git(repo, "rev-parse", "HEAD").stdout.strip()
            # The base branch moves; GitHub rebuilds the merge on the new base.
            git(repo, "checkout", "-qb", "moved", base_one)
            (repo / "other.txt").write_text("other\n", encoding="utf-8")
            git(repo, "add", "other.txt")
            git(repo, "commit", "-qm", "base moved")
            base_two = git(repo, "rev-parse", "HEAD").stdout.strip()
            git(repo, "merge", "--no-ff", "-qm", "merge two", "candidate")
            merge_two = git(repo, "rev-parse", "HEAD").stdout.strip()

            def event(merge: str, base: str, **extra: str) -> dict[str, str]:
                return {
                    "PATH": os.defpath,
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_SHA": merge,
                    "TRUSTED_EVENT_NAME": "pull_request",
                    "TRUSTED_MERGE_SHA": merge,
                    "TRUSTED_BASE_SHA": base,
                    "TRUSTED_HEAD_SHA": head,
                    "TRUSTED_GIT_PATH": shutil.which("git") or "/usr/bin/git",
                    **extra,
                }

            # Candidate checked against the first base: record a PASS.
            git(repo, "checkout", "-q", merge_one)
            first = runner._authenticated_execution_environment(
                repo, event(merge_one, base_one)
            )
            first_identity = request_identity(first, repo)
            self.assertEqual(base_one, first_identity["base_sha"])
            evidence = pathlib.Path(directory) / "ci-gate-evidence"
            store = runner.EvidenceStore.create(
                evidence, identity=first_identity, rows=[row], retention_days=14
            )
            store.initialize_result()
            store.mark_started("leaf.example", started_at_utc="2026-10-16T00:00:00Z")
            store.mark_terminal(
                "leaf.example",
                status="PASS",
                exit_code=0,
                ended_at_utc="2026-10-16T00:00:01Z",
                duration_ms=1,
            )
            store.close()
            runner.EvidenceStore.open(
                evidence, identity=first_identity, rows=[row], retention_days=14
            ).close()

            # The base moved to base_two, so the event now names the new merge.
            # The old checkout cannot be authenticated as the moved candidate.
            for label, moved in (
                ("moved-base-old-merge", event(merge_one, base_two)),
                ("old-checkout-new-merge", event(merge_two, base_two)),
                (
                    "stale-mutable-base",
                    event(merge_one, base_one, PR_BASE_SHA=base_two),
                ),
            ):
                with self.subTest(label=label):
                    with self.assertRaises(contract.GateContractError):
                        runner._authenticated_execution_environment(repo, moved)

            # A fresh run on the moved base authenticates, but its identity
            # must not reopen the PASS recorded against the old base.
            git(repo, "checkout", "-q", merge_two)
            second = runner._authenticated_execution_environment(
                repo, event(merge_two, base_two)
            )
            second_identity = request_identity(second, repo)
            self.assertEqual(base_two, second_identity["base_sha"])
            for label, identity in (
                ("fresh-run", second_identity),
                ("base-only", {**first_identity, "base_sha": base_two}),
            ):
                with self.subTest(label=label):
                    with self.assertRaisesRegex(
                        runner.EvidenceError, "plan does not match"
                    ):
                        runner.EvidenceStore.open(
                            evidence, identity=identity, rows=[row], retention_days=14
                        )

    def test_poisoned_custom_event_fails_before_prerequisite_selection(self) -> None:
        document = contract.load_contract_document(ROOT)
        environment = {
            "HYHOME_CI_GATE_ROOT": str(ROOT),
            "PATH": os.defpath,
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "pull_request",
            "EVENT_NAME": "push",
            "PUSH_BEFORE_SHA": "0" * 40,
        }
        with (
            mock.patch.dict(os.environ, environment, clear=True),
            mock.patch.object(runner, "load_contract_document", return_value=document),
            mock.patch.object(runner, "collect_changed_paths") as collect,
            mock.patch("sys.stderr", new_callable=io.StringIO) as stderr,
        ):
            self.assertEqual(1, runner.main(["--profile", "changed", "--requirements"]))
        collect.assert_not_called()
        self.assertIn("ci-gate-execution-context", stderr.getvalue())

    def test_standalone_validator_explain_and_fake_execution_have_exact_parity(
        self,
    ) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        suites = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        selected = ("agent-governance",)
        plan = _real_public_plan(selected, {})
        explained = runner.render_public_validation_plan(
            plan, suites, selected, runner.ExecutionContext.LOCAL
        )
        explained_identities = tuple(_explained_identity(line) for line in explained)
        executed: list[runner.GateInvocation] = []
        result = runner.execute_execution_plan(
            root,
            plan,
            {"PATH": os.defpath},
            executor=lambda invocation: executed.append(invocation) or 0,
        )
        validator_gate_ids = {
            item.gate_id
            for item in suites.validators
            if item.suite in selected and "local" in item.contexts
        }
        executed_validators = tuple(
            _invocation_identity(invocation)
            for invocation in executed
            if invocation.gate_id in validator_gate_ids
        )
        self.assertEqual(0, result)
        self.assertEqual(explained_identities, executed_validators)
        self.assertEqual(
            1,
            sum(
                identity[1] == "scripts/validation/check-agent-governance-contract.py"
                for identity in executed_validators
            ),
        )

    def test_public_validator_missing_or_duplicate_invocation_fails_closed(
        self,
    ) -> None:
        suites = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        selected = suites.suite_names
        plan = _real_public_plan(selected, {})
        validator_path = next(
            item.entrypoint for item in suites.validators if "local" in item.contexts
        )
        invocation = next(item for item in plan if item.entrypoint == validator_path)
        mutations = (
            tuple(item for item in plan if item is not invocation),
            (*plan, invocation),
        )
        for mutated in mutations:
            with (
                self.subTest(size=len(mutated)),
                self.assertRaises(contract.GateContractError) as raised,
            ):
                runner.validate_public_execution_parity(
                    suites,
                    selected,
                    mutated,
                    runner.ExecutionContext.LOCAL,
                )
            self.assertEqual("ci-gate-public-execution-parity", raised.exception.code)
        duplicate_ownership = dataclasses.replace(
            suites,
            validators=(*suites.validators, suites.validators[0]),
        )
        with self.assertRaises(contract.GateContractError) as raised:
            runner.validate_public_execution_parity(
                duplicate_ownership,
                selected,
                plan,
                runner.ExecutionContext.LOCAL,
            )
        self.assertEqual("ci-gate-public-execution-parity", raised.exception.code)

    def test_real_execution_contexts_filter_only_their_admitted_leaves(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        document = contract.load_contract_document(root)
        public = contract.parse_public_gate_contract(document)
        suites = public
        changed = contract.select_public_suites(
            public, "changed", ("scripts/validation/check-document-links.py",)
        )
        full = contract.select_public_suites(public, "full", ())
        contexts = {
            "local-changed": (changed, {}),
            "local-full": (full, {}),
            "pull_request": (
                changed,
                {
                    "CI": "true",
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "EVENT_NAME": "pull_request",
                    "PR_BASE_SHA": "a" * 40,
                    "PR_HEAD_SHA": "b" * 40,
                },
            ),
            "push": (
                full,
                {
                    "CI": "true",
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "push",
                    "EVENT_NAME": "push",
                    "PUSH_BEFORE_SHA": "b" * 40,
                },
            ),
            "initial_push": (
                full,
                {
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "push",
                    "EVENT_NAME": "push",
                    "PUSH_BEFORE_SHA": "0" * 40,
                },
            ),
            "workflow_dispatch": (
                full,
                {
                    "CI": "true",
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "workflow_dispatch",
                    "EVENT_NAME": "workflow_dispatch",
                },
            ),
        }
        plans = {
            name: _real_public_plan(selected, environ)
            for name, (selected, environ) in contexts.items()
        }
        for name, (selected, environ) in contexts.items():
            context = runner.derive_execution_context(environ)
            explained = runner.render_public_validation_plan(
                plans[name], suites, selected, context
            )
            executed: list[runner.GateInvocation] = []
            self.assertEqual(
                0,
                runner.execute_execution_plan(
                    root,
                    plans[name],
                    {"PATH": os.defpath},
                    executor=lambda invocation: executed.append(invocation) or 0,
                ),
            )
            explained_identities = tuple(
                _explained_identity(line) for line in explained
            )
            # Count every validator gate, not only eligible gates: otherwise a
            # hidden ineligible invocation can evade this explain comparison.
            validator_gate_ids = {item.gate_id for item in suites.validators}
            self.assertEqual(
                explained_identities,
                tuple(
                    _invocation_identity(invocation)
                    for invocation in executed
                    if invocation.gate_id in validator_gate_ids
                ),
            )
        # Parsed for its assertion that the registry is well formed; the result
        # is unused because the checks below read the plans, not the registry.
        contract.parse_gate_registry(document, ".github/workflow-contract.yml")
        for name in ("local-changed", "local-full"):
            gate_ids = {item.gate_id for item in plans[name]}
            with self.subTest(context=name):
                self.assertFalse(any(item.startswith("setup.") for item in gate_ids))
                self.assertFalse(gate_ids & runner._LOCAL_EXCLUDED_GATE_IDS)
                self.assertNotIn(
                    pathlib.PurePosixPath("scripts/hardening/check-all-hardening.sh"),
                    {item.entrypoint for item in plans[name]},
                )
        self.assertIn(
            "leaf.commit-message-contract",
            {item.gate_id for item in plans["pull_request"]},
        )
        for name in ("push", "initial_push", "workflow_dispatch"):
            self.assertNotIn(
                "leaf.commit-message-contract",
                {item.gate_id for item in plans[name]},
            )

    def test_local_full_plan_excludes_ci_only_hardening(self) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        plan = _real_public_plan(public.suite_names, {})
        self.assertNotIn(
            pathlib.PurePosixPath("scripts/hardening/check-all-hardening.sh"),
            {item.entrypoint for item in plan},
        )

    def test_real_full_plan_carries_the_declared_security_db(self) -> None:
        """QA-C07: the runner sees security_db on exactly the declared leaves."""
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        plan = _real_public_plan(public.suite_names, {})
        self.assertEqual(
            {
                "leaf.supply-chain-deterministic-policy",
                "leaf.supply-chain-fixture-policy",
            },
            {item.gate_id for item in plan if item.security_db == "grype"},
        )

    def test_base_plan_rejects_runtime_validator_rebind(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        document = contract.load_contract_document(root)
        gates = contract.parse_gate_registry(document, ".github/workflow-contract.yml")
        public = contract.parse_public_gate_contract(document)
        public_paths = {item.entrypoint for item in public.validators}
        manifest = yaml.safe_load(
            (root / "scripts/manifest.yaml").read_text(encoding="utf-8")
        )
        manual_paths = tuple(
            pathlib.PurePosixPath(row["path"])
            for row in manifest["files"]
            if row.get("kind") == "validator"
            and pathlib.PurePosixPath(row["path"]) not in public_paths
        )
        self.assertTrue(manual_paths)
        forbidden_paths = (
            *manual_paths,
            pathlib.PurePosixPath(
                "scripts/operations/rehearse-sample-service-delivery.sh"
            ),
            pathlib.PurePosixPath("scripts/validation/run-ci-gate.py"),
            pathlib.PurePosixPath("scripts/validation/run-ci-precommit.sh"),
            pathlib.PurePosixPath(
                "scripts/validation/run-agent-precommit-all-files.sh"
            ),
        )
        # These exact pairs are registered internal gate invocations rather than
        # validator rebinds, so the parity check admits them by design. The
        # staged authoring mode remains outside the public gate; only the exact
        # authenticated PR mode is reachable here.
        admitted_pairs = {
            (runner._INTERNAL_ADAPTER_PATH, ("check-diff-hygiene",)),
            (
                pathlib.PurePosixPath(
                    "scripts/validation/check-github-workflow-contract.py"
                ),
                (),
            ),
            (
                pathlib.PurePosixPath("scripts/validation/check-operations-catalog.py"),
                (),
            ),
            (
                pathlib.PurePosixPath("scripts/validation/check-script-manifest.py"),
                (),
            ),
            (
                pathlib.PurePosixPath("scripts/validation/check-storybook-contract.sh"),
                (),
            ),
            (pathlib.PurePosixPath("scripts/validation/check-p03-hermes.py"), ()),
            (pathlib.PurePosixPath("scripts/validation/check-p11-hermes.py"), ()),
            (
                pathlib.PurePosixPath("scripts/validation/run-ci-precommit.sh"),
                ("--mode", "pr-merge"),
            ),
        }
        candidate_argv = (
            (),
            ("check-diff-hygiene",),
            ("--mode", "pr-merge"),
            ("--mode", "local-staged"),
            ("--mode", "unknown"),
        )
        self.assertTrue(
            admitted_pairs.issubset(
                {(path, argv) for path in forbidden_paths for argv in candidate_argv}
                | {(runner._INTERNAL_ADAPTER_PATH, ("check-diff-hygiene",))}
            )
        )
        for context in runner.ExecutionContext:
            for path in forbidden_paths:
                for argv in candidate_argv:
                    if (path, argv) in admitted_pairs and (
                        path
                        != pathlib.PurePosixPath(
                            "scripts/validation/run-ci-precommit.sh"
                        )
                        or context is runner.ExecutionContext.PULL_REQUEST
                    ):
                        continue
                    with self.subTest(context=context, path=path, argv=argv):
                        with self.assertRaises(contract.GateContractError) as raised:
                            runner.build_public_validation_plan(
                                _rebind_diff_gate(gates, path, argv),
                                contract.public_root_gate_ids(
                                    public, public.suite_names
                                ),
                                public,
                                public.suite_names,
                                context,
                            )
                        self.assertEqual(
                            "ci-gate-public-execution-parity", raised.exception.code
                        )

    def test_internal_adapters_require_exact_argv_and_context(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        document = contract.load_contract_document(root)
        gates = contract.parse_gate_registry(document, ".github/workflow-contract.yml")
        public = contract.parse_public_gate_contract(document)
        roots = contract.public_root_gate_ids(public, public.suite_names)
        for context, argv in (
            (runner.ExecutionContext.LOCAL, ("check-diff-hygiene", "--write")),
            (runner.ExecutionContext.LOCAL, ("run-unittest", "tests.lib.ops", "-v")),
            (runner.ExecutionContext.LOCAL, ("run-unittest", "-v")),
            (runner.ExecutionContext.LOCAL, ("run-zizmor-sarif",)),
            (runner.ExecutionContext.LOCAL, ("install-playwright",)),
            (runner.ExecutionContext.PUSH, ("check-commit-range",)),
            (runner.ExecutionContext.WORKFLOW_DISPATCH, ("verify-metadata-base",)),
            (runner.ExecutionContext.PULL_REQUEST, ("publish-qa-recommendations",)),
        ):
            with self.subTest(context=context, argv=argv):
                with self.assertRaises(contract.GateContractError) as raised:
                    runner.build_public_validation_plan(
                        _rebind_diff_gate(gates, runner._INTERNAL_ADAPTER_PATH, argv),
                        roots,
                        public,
                        public.suite_names,
                        context,
                    )
                self.assertEqual(
                    "ci-gate-public-execution-parity", raised.exception.code
                )
        duplicate_invocations = (
            (runner.ExecutionContext.PULL_REQUEST, ("check-commit-range",)),
            (runner.ExecutionContext.PUSH, ("run-zizmor-sarif",)),
            (runner.ExecutionContext.WORKFLOW_DISPATCH, ("install-playwright",)),
        )
        for context, argv in duplicate_invocations:
            with self.subTest(context=context, argv=argv):
                with self.assertRaises(contract.GateContractError) as raised:
                    runner.build_public_validation_plan(
                        _rebind_diff_gate(gates, runner._INTERNAL_ADAPTER_PATH, argv),
                        roots,
                        public,
                        public.suite_names,
                        context,
                    )
                self.assertEqual("ci-gate-invocation-duplicate", raised.exception.code)

        unique_argv = (
            "run-unittest",
            "tests.validation.test_ci_gate_runner.UniqueAdmissionProbe",
            "-v",
        )
        plan = runner.build_public_validation_plan(
            _rebind_diff_gate(gates, runner._INTERNAL_ADAPTER_PATH, unique_argv),
            roots,
            public,
            public.suite_names,
            runner.ExecutionContext.LOCAL,
        )
        self.assertIn(
            ("leaf.local-shell-syntax", runner._INTERNAL_ADAPTER_PATH, unique_argv),
            {(item.gate_id, item.entrypoint, item.argv) for item in plan},
        )

    def test_final_parity_and_explain_reject_hidden_or_mutated_invocations(
        self,
    ) -> None:
        suites = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        plan = _real_public_plan(suites.suite_names, {})
        forbidden = [
            _invocation("leaf.injected", item.entrypoint.as_posix())
            for item in suites.validators
            if "local" not in item.contexts
        ]
        forbidden.extend(
            dataclasses.replace(_invocation("leaf.injected", path), argv=argv)
            for path, argv in (
                ("scripts/validation/run-ci-gate.py", ("--profile", "full")),
                (
                    "scripts/operations/rehearse-sample-service-delivery.sh",
                    ("rehearse",),
                ),
                ("scripts/knowledge/generate-llm-wiki.py", ("--write",)),
                ("scripts/validation/report-provider-hook-parity.sh", ()),
                ("scripts/lib/gate/ci_gate_adapters.py", ("run-zizmor-sarif",)),
            )
        )
        for invocation in forbidden:
            for validate in (
                lambda candidate: runner.validate_public_execution_parity(
                    suites,
                    suites.suite_names,
                    candidate,
                    runner.ExecutionContext.LOCAL,
                ),
                lambda candidate: runner.render_public_validation_plan(
                    candidate,
                    suites,
                    suites.suite_names,
                    runner.ExecutionContext.LOCAL,
                ),
            ):
                with self.subTest(invocation=invocation, validate=validate):
                    with self.assertRaises(contract.GateContractError) as raised:
                        validate((*plan, invocation))
                    self.assertEqual(
                        "ci-gate-public-execution-parity", raised.exception.code
                    )

    def test_runtime_rebind_fails_before_cli_execution(self) -> None:
        document = contract.load_contract_document(pathlib.Path.cwd())
        for node in document["gate_nodes"]:
            if node["gate_id"] == "leaf.local-diff-hygiene":
                node["entrypoint"] = (
                    "scripts/operations/check-compose-core-readiness.sh"
                )
                node["argv"] = []
        with (
            mock.patch.object(runner, "load_contract_document", return_value=document),
            mock.patch.object(runner, "execute_execution_plan") as execute,
            mock.patch.dict(os.environ, {"PATH": os.defpath}, clear=True),
            mock.patch("sys.stderr", new_callable=io.StringIO) as stderr,
        ):
            self.assertEqual(1, runner.main(["--profile", "full"]))
        execute.assert_not_called()
        self.assertIn("ci-gate-public-execution-parity", stderr.getvalue())

    def test_malformed_execution_context_fails_closed(self) -> None:
        invalid = (
            {"EVENT_NAME": "push"},
            {"GITHUB_ACTIONS": "true", "EVENT_NAME": "schedule"},
            {"GITHUB_ACTIONS": "true", "EVENT_NAME": "push"},
            {
                "GITHUB_ACTIONS": "true",
                "EVENT_NAME": "push",
                "PUSH_BEFORE_SHA": "invalid",
            },
            {
                "GITHUB_ACTIONS": "true",
                "EVENT_NAME": "workflow_dispatch",
                "PUSH_BEFORE_SHA": "a" * 40,
            },
        )
        for environ in invalid:
            with (
                self.subTest(environ=environ),
                self.assertRaises(contract.GateContractError) as raised,
            ):
                runner.derive_execution_context(environ)
            self.assertEqual("ci-gate-execution-context", raised.exception.code)

    def test_metadata_base_policy_reaches_the_real_adapter(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        for label, environ, expected_base in (
            (
                "pull_request",
                {
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "EVENT_NAME": "pull_request",
                    "PR_BASE_SHA": "a" * 40,
                    "PR_HEAD_SHA": "b" * 40,
                    "PATH": os.defpath,
                },
                "a" * 40,
            ),
            (
                "push",
                {
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "push",
                    "EVENT_NAME": "push",
                    "PUSH_BEFORE_SHA": "b" * 40,
                    "PATH": os.defpath,
                },
                "b" * 40,
            ),
        ):
            with self.subTest(label=label):
                plan = _real_public_plan(
                    runner.public_suite_names(),
                    environ,
                )
                invocation = next(
                    item for item in plan if item.gate_id == "leaf.repo-metadata-base"
                )
                with tempfile.TemporaryDirectory(dir="/tmp") as directory:
                    child = runner._child_environment(
                        root,
                        pathlib.Path(directory),
                        invocation,
                        "python",
                        environ,
                        python_bootstrap=pathlib.Path(directory),
                    )
                self.assertEqual(expected_base, child["TEMPLATE_GATE_BASE"])
                for name in (
                    "check-document-metadata.py",
                    "check-document-corpus-lifecycle.py",
                ):
                    validator = next(
                        item for item in plan if item.entrypoint.name == name
                    )
                    with tempfile.TemporaryDirectory(dir="/tmp") as directory:
                        validator_child = runner._child_environment(
                            root,
                            pathlib.Path(directory),
                            validator,
                            "python",
                            environ,
                            python_bootstrap=pathlib.Path(directory),
                        )
                    self.assertEqual(
                        expected_base, validator_child["TEMPLATE_GATE_BASE"]
                    )
                with mock.patch.object(
                    adapters,
                    "_run_child",
                    return_value=subprocess.CompletedProcess((), 0),
                ) as run_child:
                    self.assertEqual(
                        0,
                        adapters.run_adapter(root, ("verify-metadata-base",), child),
                    )
                self.assertEqual(2, run_child.call_count)

        for label, environ in (
            (
                "initial_push",
                {
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "push",
                    "EVENT_NAME": "push",
                    "PUSH_BEFORE_SHA": "0" * 40,
                },
            ),
            (
                "workflow_dispatch",
                {
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "workflow_dispatch",
                    "EVENT_NAME": "workflow_dispatch",
                },
            ),
        ):
            with self.subTest(label=label):
                plan = _real_public_plan(
                    runner.public_suite_names(),
                    environ,
                )
                self.assertNotIn(
                    "leaf.repo-metadata-base",
                    {item.gate_id for item in plan},
                )
                metadata = next(
                    item
                    for item in plan
                    if item.entrypoint
                    == pathlib.PurePosixPath(
                        "scripts/validation/check-document-metadata.py"
                    )
                )
                self.assertEqual(("--mode", "check-active"), metadata.argv)
                self.assertEqual((), metadata.allowed_env_keys)
