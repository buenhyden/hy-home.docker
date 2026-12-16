from __future__ import annotations

import contextlib
import dataclasses
import functools
import importlib
import importlib.util
import inspect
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
from unittest import mock

from scripts.lib.document_governance.frontmatter import parse_frontmatter_text
from scripts.lib.document_governance.registry import (
    RegistryError,
    _registry_from_document,
    load_registry_at_revision,
)
from scripts.lib.document_governance.registry import (
    load_registry as _load_registry,
)
from tests.lib.document_governance import test_generation6 as _generation6
from tests.lib.document_governance._recorded import (
    recorded_registry,
    recorded_registry_document,
)

ROOT = pathlib.Path(__file__).resolve().parents[3]


def load_current_registry(path=None):
    """The current Registry read with the recorded boundary (before 0271).

    Most fixtures here are recorded generation 7 packages such as
    0001-example; CorePackageGenerationTests checks that the current
    Registry itself places every numbered package in generation 8.
    """

    return recorded_registry(_load_registry(path) if path else _load_registry())


GENERATION_4_SOURCE = "8b85e88fe2dfef54f4cc125ee2687982c86c1942"
GENERATION_3_SOURCE = "2bba11baa1009e673a763a727b0a9e3d7e0bb5a7"
INTEGRATION_BASE = "68e0bfd3edb0895235dc628d03d427ca9fd14736"
# The last generation 5 main revision and the source of the generation 6
# migration. Tests of the generation 5 proof read this snapshot.
GENERATION_5_SOURCE = "2a57d4122dc8dac954afca364b838e4bf97fd44a"
# The last generation 6 main revision; generation 7 reads migration proofs here.
GENERATION_6_SOURCE = "49f8dd661acf37bf292ee0aa59abfe1af16cde10"
RECONCILIATION_MAINLINE = "a31a38ca29ee8e0683a29e61bf41347bfddc3d62"
RECONCILIATION_SIDE_HISTORY = "6aff7433c755feacf659f7654a5ad3b9e70f401d"
RECONCILIATION_BASE = "cac9e10fa584754706598d624654e07e8d6531f4"
CANONICAL_INTEGRATION_PARENT = "e93e0c8223191bf26aea7578a231b2dbf016fc7c"
DUPLICATE_INTEGRATION_PARENT = "34c7d4644fee6541d0d969390abf1bb54c16fd27"
_RECONCILIATION_NEGATIVE_CASES = (
    (
        "unknown",
        "a27163a4f8efcea005d931b7f92e4f616132d8f3",
        "f" * 40,
        "reachable",
    ),
    (
        "same-source",
        "9666aa6b610f1f524893e10095ddd253a381fddc",
        "a27163a4f8efcea005d931b7f92e4f616132d8f3",
        "divergent",
    ),
    (
        "same-integration",
        "80c31405df7983dc4b7d8ad8823f73323247d264",
        "abe2b8b19a2fe17cd08f06681f338a0e07a4c3f9",
        "integration",
    ),
    (
        "task-artifact",
        "| SPEC-0204 | blocked | in-progress | SPEC-0204-TSK-0009",
        "| SPEC-0204-TSK-0008 | blocked | in-progress | SPEC-0204-TSK-0009",
        "Spec or Plan",
    ),
    (
        "self-carrier",
        "| SPEC-0204 | blocked | in-progress | SPEC-0204-TSK-0009",
        "| SPEC-0204 | blocked | in-progress | SPEC-0204-TSK-0008",
        "canonical carrier",
    ),
    (
        "host-mismatch",
        "| SPEC-0204 | blocked | in-progress | #w25-received-execution-handoff |\n",
        "",
        "exact host event",
    ),
    (
        "disposition",
        "concurrent-duplicate-observation",
        "generic-deduplication",
        "disposition",
    ),
    (
        "self-evidence",
        "#w25-concurrent-lifecycle-reconciliation",
        "#lifecycle-event-reconciliation",
        "same-Task anchor",
    ),
)


# Real commits of the old history that these tests read. After the P17
# history reset a new parentless root cannot reach them; a test that needs one
# skips with this reason instead of failing.
_REAL_HISTORY = (
    "2a57d4122dc8dac954afca364b838e4bf97fd44a",
    "2bba11baa1009e673a763a727b0a9e3d7e0bb5a7",
    "34c7d4644fee6541d0d969390abf1bb54c16fd27",
    "49f8dd661acf37bf292ee0aa59abfe1af16cde10",
    "68e0bfd3edb0895235dc628d03d427ca9fd14736",
    "6aff7433c755feacf659f7654a5ad3b9e70f401d",
    "80c31405df7983dc4b7d8ad8823f73323247d264",
    "8b85e88fe2dfef54f4cc125ee2687982c86c1942",
    "9666aa6b610f1f524893e10095ddd253a381fddc",
    "a27163a4f8efcea005d931b7f92e4f616132d8f3",
    "a31a38ca29ee8e0683a29e61bf41347bfddc3d62",
    "abe2b8b19a2fe17cd08f06681f338a0e07a4c3f9",
    "cac9e10fa584754706598d624654e07e8d6531f4",
    "e93e0c8223191bf26aea7578a231b2dbf016fc7c",
)


@functools.lru_cache(maxsize=1)
def _missing_real_history() -> str | None:
    for commit in _REAL_HISTORY:
        if subprocess.run(
            ("git", "cat-file", "-e", f"{commit}^{{commit}}"),
            cwd=pathlib.Path(__file__).resolve().parents[3],
            capture_output=True,
            check=False,
        ).returncode:
            return commit
    return None


def _require_real_history() -> None:
    missing = _missing_real_history()
    if missing is not None:
        raise unittest.SkipTest(
            f"old-history commit {missing[:12]} is not reachable (history reset)"
        )


_PRODUCTION_LOAD_REGISTRY = None


# The generation 4 Registry document as committed at GENERATION_4_SOURCE,
# kept as a fixture because the history reset removed that commit.
GENERATION_4_REGISTRY_FIXTURE = (
    ROOT / "tests/fixtures/document_governance/registry-generation4.json"
)


def _generation_4_registry_document() -> dict:
    return json.loads(GENERATION_4_REGISTRY_FIXTURE.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def _generation_4_registry():
    return _registry_from_document(
        _generation_4_registry_document(),
        pathlib.PurePosixPath(f"{GENERATION_4_SOURCE}:docs/99.templates/registry.json"),
    )


def _current_spec_rows(index_text: str) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in index_text.splitlines():
        if line.startswith("| SPEC-"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            rows[cells[0]] = " | ".join(cells[1:])
    return rows


def _spec_packages_module():
    global _PRODUCTION_LOAD_REGISTRY
    module_name = "scripts.lib.document_governance.spec_packages"
    if importlib.util.find_spec(module_name) is None:
        raise AssertionError(f"missing production module: {module_name}")
    module = importlib.import_module(module_name)
    if _PRODUCTION_LOAD_REGISTRY is None:
        _PRODUCTION_LOAD_REGISTRY = module.load_registry
    module.load_registry = _generation_4_registry
    return module


def tearDownModule() -> None:
    if _PRODUCTION_LOAD_REGISTRY is None:
        return
    module = importlib.import_module("scripts.lib.document_governance.spec_packages")
    module.load_registry = _PRODUCTION_LOAD_REGISTRY


def _document_text(
    profile_id: str,
    artifact_id: str,
    parent_ids: tuple[str, ...],
    *,
    status: str = "in-progress",
) -> str:
    parents = "\n".join(f"  - {parent}" for parent in parent_ids)
    text = f"""---
title: Fixture {profile_id}
version: 1.0.0
type: sdlc/{profile_id}
status: {status}
owner: "@buenhyden"
updated: 2026-08-22
layer: specification
artifact_id: {artifact_id}
parent_ids:
{parents}
created: 2026-08-22
---

# Fixture {profile_id}

## Objective

Fixture objective.

## Inputs

Fixture inputs.

## Work Log

Fixture work log.

## Verification Evidence

Fixture verification evidence.

## Review Evidence

Fixture review evidence.

## Commit Ledger

Fixture commit ledger.
"""
    if profile_id == "spec":
        text += "\n## Acceptance Contract\n\n1. Validate the fixture.\n"
    elif profile_id == "plan":
        text += "\n## Execution Sequence\n\n1. W1: Validate the fixture.\n"
    elif profile_id == "task":
        text = text.replace(
            "Fixture verification evidence.",
            "| Acceptance criterion | Plan work unit | Task result | Durable owner |\n"
            "| --- | --- | --- | --- |\n"
            "| 1 | W1 | PASS | N/A: local validation only |",
        )
    return text


def _write_package(
    stage: pathlib.Path,
    *,
    number: str = "0001",
    slug: str = "example",
    spec_id: str | None = None,
    spec_status: str = "in-progress",
    plan: bool = False,
    plan_status: str = "in-progress",
    task: bool = False,
    task_status: str = "in-progress",
    task_parent_ids: tuple[str, ...] | None = None,
) -> pathlib.Path:
    fixture_registry = stage.parent / "99.templates/registry.json"
    if not fixture_registry.exists():
        fixture_registry.parent.mkdir(parents=True, exist_ok=True)
        fixture_registry.write_text(
            json.dumps(_generation_4_registry_document()), encoding="utf-8"
        )
    package = stage / f"{number}-{slug}"
    package.mkdir(parents=True)
    package.joinpath("spec.md").write_text(
        _document_text(
            "spec",
            spec_id or f"SPEC-{number}",
            ("REQ-0001",),
            status=spec_status,
        ),
        encoding="utf-8",
    )
    if plan:
        package.joinpath("plan.md").write_text(
            _document_text(
                "plan",
                f"SPEC-{number}-PLAN-0001",
                (f"SPEC-{number}",),
                status=plan_status,
            ),
            encoding="utf-8",
        )
    if task:
        tasks = package / "01.tasks"
        tasks.mkdir()
        parents = task_parent_ids or (
            (f"SPEC-{number}-PLAN-0001",) if plan else (f"SPEC-{number}",)
        )
        tasks.joinpath("tsk-0001-implement.md").write_text(
            _document_text(
                "task",
                f"SPEC-{number}-TSK-0001",
                parents,
                status=task_status,
            ),
            encoding="utf-8",
        )
        if task_status == "completed":
            task_path = _set_item_rows(
                package,
                (("1", "W1", "completed", "PASS", "N/A: local validation only"),),
            )
            _set_review_rows(task_path, (("1", "accepted", "Fixture review."),))
        else:
            _set_review_rows(
                tasks / "tsk-0001-implement.md",
                (("1", "pending", "Fixture review."),),
            )
    return package


def _set_frontmatter_value(path: pathlib.Path, key: str, value: object) -> None:
    text = path.read_text(encoding="utf-8")
    marker = "created: 2026-08-22\n"
    if marker not in text:
        raise AssertionError(f"missing frontmatter insertion point: {path}")
    path.write_text(
        text.replace(marker, f"{key}: {json.dumps(value)}\n{marker}", 1),
        encoding="utf-8",
    )


def _set_status(path: pathlib.Path, before: str, after: str) -> None:
    text = path.read_text(encoding="utf-8")
    marker = f"status: {before}\n"
    if marker not in text:
        raise AssertionError(f"missing status {before}: {path}")
    path.write_text(text.replace(marker, f"status: {after}\n", 1), encoding="utf-8")


def _set_item_rows(
    package: pathlib.Path,
    rows: tuple[tuple[str, str, str, str, str], ...],
    *,
    add_reviews: bool = True,
) -> pathlib.Path:
    spec = package / "spec.md"
    plan = package / "plan.md"
    task = package / "01.tasks/tsk-0001-implement.md"
    if len(rows) > 1:
        spec.write_text(
            spec.read_text(encoding="utf-8")
            + "\n2. Validate the second fixture item.\n",
            encoding="utf-8",
        )
        plan.write_text(
            plan.read_text(encoding="utf-8")
            + "\n2. W2: Validate the second fixture item.\n",
            encoding="utf-8",
        )
    old = (
        "| Acceptance criterion | Plan work unit | Task result | Durable owner |\n"
        "| --- | --- | --- | --- |\n"
        "| 1 | W1 | PASS | N/A: local validation only |"
    )
    current = (
        "| Acceptance criterion | Plan work unit | Status | Task result | Durable owner |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| 1 | W1 | completed | PASS | N/A: local validation only |"
    )
    rendered = [
        "| Acceptance criterion | Plan work unit | Status | Task result | Durable owner |",
        "| --- | --- | --- | --- | --- |",
        *("| " + " | ".join(row) + " |" for row in rows),
    ]
    text = task.read_text(encoding="utf-8")
    source = old if old in text else current
    if source not in text:
        raise AssertionError("missing Task receipt fixture")
    task.write_text(text.replace(source, "\n".join(rendered), 1), encoding="utf-8")
    if add_reviews:
        reviews = tuple(
            (
                criterion,
                "accepted"
                if status == "completed" and result.startswith("PASS")
                else "pending",
                "Fixture review record.",
            )
            for criterion, _, status, result, _ in rows
        )
        _set_review_rows(task, tuple(dict.fromkeys(reviews)))
    return task


def _set_review_rows(
    task: pathlib.Path,
    rows: tuple[tuple[str, str, str], ...],
) -> None:
    rendered = [
        "| Acceptance criterion | Acceptance | Evidence |",
        "| --- | --- | --- |",
        *("| " + " | ".join(row) + " |" for row in rows),
    ]
    text = task.read_text(encoding="utf-8")
    if "Fixture review evidence." in text:
        text = text.replace("Fixture review evidence.", "\n".join(rendered), 1)
    else:
        text = re.sub(
            r"(?m)^\| Acceptance criterion \| Acceptance \| Evidence \|\n"
            r"^\| --- \| --- \| --- \|\n(?:^\|.*\|\n?)+",
            "\n".join(rendered) + "\n",
            text,
            count=1,
        )
    task.write_text(text, encoding="utf-8")


def _add_lifecycle_events(
    task: pathlib.Path,
    rows: tuple[tuple[str, str, str, str], ...],
) -> None:
    anchors = "\n\n".join(
        f"### {evidence.removeprefix('#').replace('-', ' ').title()}\n\nObserved."
        for *_, evidence in rows
    )
    table = "\n".join(
        (
            "### Lifecycle Events",
            "",
            "| Artifact | From | To | Evidence |",
            "| --- | --- | --- | --- |",
            *("| " + " | ".join(row) + " |" for row in rows),
        )
    )
    text = task.read_text(encoding="utf-8")
    task.write_text(
        text.replace(
            "Fixture work log.", f"Fixture work log.\n\n{anchors}\n\n{table}", 1
        ),
        encoding="utf-8",
    )


def _generation_event_body() -> str:
    event = ("SPEC-0001", "blocked", "in-progress", "#package-started")
    return "\n".join(
        (
            "## Work Log",
            "",
            "### Package Started",
            "",
            "Observed.",
            "",
            "### Lifecycle Events",
            "",
            "| Artifact | From | To | Evidence |",
            "| --- | --- | --- | --- |",
            "| " + " | ".join(event) + " |",
        )
    )


def _generation_event_fixture(module, carrier_count: int):
    package_path = pathlib.Path("docs/03.specs/0001-example")
    spec_path = pathlib.PurePosixPath(f"{package_path.as_posix()}/spec.md")
    source = module.SpecPackage(
        package_path,
        "0001",
        "example",
        module.SpecDocument(spec_path, "spec", "SPEC-0001", "blocked", ()),
        None,
        (),
        (),
    )
    tasks = []
    for index in range(1, carrier_count + 1):
        task_path = pathlib.PurePosixPath(
            f"{package_path.as_posix()}/01.tasks/tsk-{index:04d}-carrier.md"
        )
        body = _generation_event_body()
        tasks.append(
            module.SpecDocument(
                task_path,
                "task",
                f"SPEC-0001-TSK-{index:04d}",
                "ready",
                (),
                body=body,
                source_text=body,
            )
        )
    current = dataclasses.replace(
        source,
        spec=dataclasses.replace(source.spec, status="in-progress"),
        tasks=tuple(tasks),
    )
    return source, current


def _replace_task_body(packages, task_path, old: str, new: str):
    changed = []
    for package in packages:
        tasks = []
        for task in package.tasks:
            if task.path != task_path:
                tasks.append(task)
                continue
            body = task.body.replace(old, new, 1)
            if body == task.body:
                raise AssertionError(f"missing Task body fixture: {old}")
            tasks.append(dataclasses.replace(task, body=body, source_text=body))
        changed.append(dataclasses.replace(package, tasks=tuple(tasks)))
    return tuple(changed)


@contextlib.contextmanager
def _history_root(revision: str):
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory) / "repository"
        subprocess.run(
            ("git", "clone", "--shared", "--no-checkout", "--quiet", ROOT, root),
            check=True,
        )
        subprocess.run(
            ("git", "checkout", "--detach", "--quiet", revision),
            cwd=root,
            check=True,
        )
        yield root


def _mainline_history_root():
    _require_real_history()
    return _history_root(RECONCILIATION_MAINLINE)


def _generation_5_snapshot(module):
    _require_real_history()
    registry = load_registry_at_revision(GENERATION_5_SOURCE, root=ROOT)
    return registry, module._load_base_spec_packages(ROOT, base_ref=GENERATION_5_SOURCE)


def _reconciliation_fixture(module):
    _require_real_history()
    registry = load_current_registry()
    packages = module.load_spec_packages(ROOT / "docs/03.specs", registry=registry)
    previous = module._load_base_spec_packages(ROOT, base_ref=INTEGRATION_BASE)
    package = next(package for package in packages if package.number == "0204")
    task = next(
        task for task in package.tasks if task.artifact_id == "SPEC-0204-TSK-0008"
    )
    carrier = next(
        task for task in package.tasks if task.artifact_id == "SPEC-0204-TSK-0009"
    )
    return registry, packages, previous, task, carrier


def _branch_handoff_fixture(
    root: pathlib.Path,
    *,
    carrier: str = "current",
    completed_record: str = "committed",
    completed_slug: str = "source",
    receipt_updates: dict[str, str] | None = None,
) -> tuple[pathlib.Path, str, dict[str, str]]:
    subprocess.run(("git", "init", "--quiet"), cwd=root, check=True)
    stage = root / "docs/03.specs"
    source = _write_package(
        stage,
        number="0001",
        slug="source",
        plan=True,
        task=True,
    )
    contracts = source / "02.contracts"
    contracts.mkdir()
    contracts.joinpath("openapi.yaml").write_text(
        "openapi: 3.1.0\ninfo: {title: source, version: 1.0.0}\npaths: {}\n",
        encoding="utf-8",
    )
    target = _write_package(
        stage,
        number="0002",
        slug="target",
        plan=True,
        task=True,
    )
    subprocess.run(("git", "add", "-A"), cwd=root, check=True)
    subprocess.run(
        (
            "git",
            "-c",
            "user.name=Spec Fixture",
            "-c",
            "user.email=spec@example.invalid",
            "commit",
            "-qm",
            "baseline",
        ),
        cwd=root,
        check=True,
    )
    commit = subprocess.run(
        ("git", "rev-parse", "HEAD"),
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    _write_package(
        root / "docs/98.archive/completed/03.specs",
        number="0001",
        slug=completed_slug,
        spec_status="completed",
    )
    if completed_record == "committed":
        subprocess.run(("git", "add", "-A"), cwd=root, check=True)
        subprocess.run(
            (
                "git",
                "-c",
                "user.name=Spec Fixture",
                "-c",
                "user.email=spec@example.invalid",
                "commit",
                "-qm",
                "preserve completed record",
            ),
            cwd=root,
            check=True,
        )
    elif completed_record != "uncommitted":
        raise AssertionError(f"unsupported completed record: {completed_record}")
    preserved = root / "docs/98.archive/superseded/03.specs/0001-source"
    preserved.parent.mkdir(parents=True)
    shutil.copytree(source, preserved)
    shutil.rmtree(source)
    receipt = {
        "source_commit": commit,
        "source_package_path": "docs/03.specs/0001-source",
        "source_artifact_id": "SPEC-0001",
        "preserved_package_path": ("docs/98.archive/superseded/03.specs/0001-source"),
        "target_package_path": "docs/03.specs/0002-target",
        "target_artifact_id": "SPEC-0002",
        "disposition": "historical-superseded",
    }
    receipt.update(receipt_updates or {})
    if carrier == "current":
        task = target / "01.tasks/tsk-0001-implement.md"
    elif carrier == "completed":
        archived_target = root / "docs/98.archive/completed/03.specs/0002-target"
        archived_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(target, archived_target)
        _set_status(archived_target / "spec.md", "in-progress", "completed")
        _set_status(archived_target / "plan.md", "in-progress", "completed")
        task = archived_target / "01.tasks/tsk-0001-implement.md"
        _set_status(task, "in-progress", "completed")
        task.write_text(
            task.read_text(encoding="utf-8").replace(
                "| 1 | W1 | PASS | N/A: local validation only |",
                "| 1 | W1 | PASS: focused check | N/A: local validation only |",
                1,
            ),
            encoding="utf-8",
        )
        _set_review_rows(task, (("1", "accepted", "Fixture review."),))
        shutil.rmtree(target)
    elif carrier == "missing":
        return stage, commit, receipt
    else:
        raise AssertionError(f"unsupported carrier: {carrier}")
    _set_frontmatter_value(task, "branch_integration_receipts", [receipt])
    return stage, commit, receipt


class SpecPackageTests(unittest.TestCase):
    def test_mainline_generation_terminal_task_requires_exact_integration_blob(
        self,
    ) -> None:
        module = _spec_packages_module()
        task_path = pathlib.PurePosixPath(
            "docs/03.specs/0001-example/01.tasks/tsk-0002-historical.md"
        )

        def task_text(*, updated: str, parents: tuple[str, ...], newline: str = "\n"):
            parent_rows = newline.join(f'- "{parent}"' for parent in parents)
            return newline.join(
                (
                    "---",
                    'title: "Historical Task"',
                    'version: "1.0.0"',
                    'type: "sdlc/task"',
                    'status: "completed"',
                    'owner: "@buenhyden"',
                    f'updated: "{updated}"',
                    'artifact_id: "SPEC-0001-TSK-0002"',
                    "parent_ids:",
                    parent_rows,
                    'created: "2026-10-04"',
                    "---",
                    "",
                    "# Historical Task",
                    "",
                    "## Verification Evidence",
                    "",
                    "Preserved generation-three receipt.",
                    "",
                )
            )

        def document(text: str, *, path=task_path, artifact_id="SPEC-0001-TSK-0002"):
            return module.SpecDocument(
                path,
                "task",
                artifact_id,
                "completed",
                ("SPEC-0001-PLAN-0001",),
                body=module.frontmatter_record_from_text(
                    pathlib.Path(path.as_posix()), text
                ).body,
                source_text=text,
            )

        def package(task):
            return module.SpecPackage(
                pathlib.Path("docs/03.specs/0001-example"),
                "0001",
                "example",
                module.SpecDocument(
                    pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md"),
                    "spec",
                    "SPEC-0001",
                    "in-progress",
                    ("REQ-0001",),
                ),
                None,
                (task,),
                (),
            )

        main_text = task_text(
            updated="2026-10-04",
            parents=("SPEC-0001", "SPEC-0001-PLAN-0001"),
        )
        integrated_text = task_text(
            updated="2026-10-05",
            parents=("SPEC-0001-PLAN-0001",),
        )
        main_task = document(main_text)
        integrated_task = document(integrated_text)
        self.assertEqual(
            frozenset({task_path}),
            module._mainline_historical_terminal_tasks(
                (),
                (package(main_task),),
                (package(integrated_task),),
                (package(integrated_task),),
            ),
        )

        for label, changed in (
            ("identity", document(integrated_text, artifact_id="SPEC-0001-TSK-9999")),
            (
                "status",
                dataclasses.replace(integrated_task, status="cancelled"),
            ),
            (
                "body",
                document(
                    integrated_text.replace(
                        "Preserved generation-three receipt.", "Changed receipt."
                    )
                ),
            ),
            (
                "crlf",
                document(integrated_text.replace("\n", "\r\n")),
            ),
            (
                "new-path",
                document(
                    integrated_text,
                    path=pathlib.PurePosixPath(
                        "docs/03.specs/0001-example/01.tasks/tsk-0003-new.md"
                    ),
                    artifact_id="SPEC-0001-TSK-0003",
                ),
            ),
        ):
            with self.subTest(label=label):
                self.assertEqual(
                    frozenset(),
                    module._mainline_historical_terminal_tasks(
                        (),
                        (package(main_task),),
                        (package(integrated_task),),
                        (package(changed),),
                    ),
                )

    def test_unreviewed_historical_completion_rows_do_not_become_v5_proof(
        self,
    ) -> None:
        module = _spec_packages_module()
        registry = _generation_4_registry()
        contract = registry.common["spec_completion_evidence"]
        spec = module.SpecDocument(
            pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md"),
            "spec",
            "SPEC-0001",
            "in-progress",
            ("REQ-0001",),
            f"## {contract['spec_section']}\n\n1. First.\n",
        )
        plan = module.SpecDocument(
            pathlib.PurePosixPath("docs/03.specs/0001-example/plan.md"),
            "plan",
            "SPEC-0001-PLAN-0001",
            "in-progress",
            ("SPEC-0001",),
            f"## {contract['plan_section']}\n\n1. W1: First.\n",
        )
        task = module.SpecDocument(
            pathlib.PurePosixPath(
                "docs/03.specs/0001-example/01.tasks/tsk-0001-example.md"
            ),
            "task",
            "SPEC-0001-TSK-0001",
            "completed",
            ("SPEC-0001-PLAN-0001",),
            f"""## {contract["task_section"]}

| Acceptance criterion | Plan work unit | Task result | Durable owner |
| --- | --- | --- | --- |
| 1 | W1 | PASS: preserved historical result | N/A: historical record |

## Review Evidence

Narrative historical review without a structured acceptance table.
""",
        )

        self.assertEqual(
            {task.path: frozenset()},
            module._legacy_completed_task_pairs(spec, plan, (task,), registry),
        )

    def test_v5_evidence_uses_frontmatter_status_and_exact_eight_columns(self) -> None:
        module = _spec_packages_module()
        registry = load_current_registry()
        registry = dataclasses.replace(
            registry,
            common={
                **registry.common,
                "lifecycle_generation": 5,
                "plan_columns": (
                    "Work Unit",
                    "Criteria",
                    "Work",
                    "Dependencies",
                    "Task",
                    "Verification",
                ),
                "evidence_columns": (
                    "Evidence",
                    "Criteria",
                    "Work Unit",
                    "Check",
                    "Input",
                    "Result",
                    "Location",
                    "Acceptance",
                ),
                "result_domain": (
                    "NOT_RUN",
                    "PASS",
                    "FAIL",
                    "DEFER",
                    "NOT_APPLICABLE",
                ),
                "acceptance_domain": (
                    "pending",
                    "accepted",
                    "rejected",
                    "not-required",
                ),
                "spec_section": "Acceptance Criteria",
                "plan_section": "Work Breakdown",
                "task_section": "Evidence",
            },
        )
        spec = module.SpecDocument(
            pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md"),
            "spec",
            "SPEC-0001",
            "completed",
            ("REQ-0001",),
            "## Acceptance Criteria\n\n1. First.\n2. Second.\n",
        )
        plan = module.SpecDocument(
            pathlib.PurePosixPath("docs/03.specs/0001-example/plan.md"),
            "plan",
            "SPEC-0001-PLAN-0001",
            "completed",
            ("SPEC-0001",),
            """## Work Breakdown

| Work Unit | Criteria | Work | Dependencies | Task | Verification |
| --- | --- | --- | --- | --- | --- |
| W1 | 1 | First | None | TSK-0001 | Check |
| W2 | 2 | Second | W1 | TSK-0001 | Check |
""",
        )
        task = module.SpecDocument(
            pathlib.PurePosixPath(
                "docs/03.specs/0001-example/01.tasks/tsk-0001-implement.md"
            ),
            "task",
            "SPEC-0001-TSK-0001",
            "completed",
            ("SPEC-0001-PLAN-0001",),
            """## Evidence

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| First check | 1 | W1 | Unit | fixture | PASS | test | accepted |
| Second check | 2 | W2 | Unit | fixture | PASS | test | accepted |
""",
        )

        module._validate_task_item_evidence(spec, plan, (task,), registry)
        module._validate_completion_evidence(spec, plan, (task,), registry)

        supplemental = dataclasses.replace(
            task,
            body=task.body.replace(
                "| First check | 1 | W1 | Unit | fixture | PASS | test | accepted |",
                "| First check | 1 | W1 | Context | fixture | NOT_APPLICABLE | test | not-required |\n"
                "| First check | 1 | W1 | Unit | fixture | PASS | test | accepted |",
            ),
        )
        module._validate_task_item_evidence(spec, plan, (supplemental,), registry)
        module._validate_completion_evidence(spec, plan, (supplemental,), registry)

        cancelled = dataclasses.replace(
            task,
            status="cancelled",
            cancellation={
                "reason": "Scope moved",
                "authorization_ref": "#authorization",
                "criteria_disposition": [
                    {"criterion": 1, "withdrawal_ref": "#withdrawal"},
                    {"criterion": 2, "withdrawal_ref": "#withdrawal"},
                ],
            },
        )
        with self.assertRaisesRegex(module.SpecPackageError, "cover every"):
            module._validate_completion_evidence(spec, plan, (cancelled,), registry)

        reassigned_plan = dataclasses.replace(
            plan,
            body=plan.body.replace("TSK-0001 | Check", "TSK-0001, TSK-0002 | Check"),
        )
        reassigned = dataclasses.replace(
            task,
            path=pathlib.PurePosixPath(
                "docs/03.specs/0001-example/01.tasks/tsk-0002-implement.md"
            ),
            artifact_id="SPEC-0001-TSK-0002",
        )
        module._validate_task_item_evidence(
            spec, reassigned_plan, (cancelled, reassigned), registry
        )
        module._validate_completion_evidence(
            spec, reassigned_plan, (cancelled, reassigned), registry
        )
        handoff = dataclasses.replace(
            cancelled,
            cancellation={
                **cancelled.cancellation,
                "criteria_disposition": [
                    {"criterion": 1, "successor": reassigned.artifact_id},
                    {"criterion": 2, "withdrawal_ref": "#withdrawal"},
                ],
            },
        )
        with self.assertRaisesRegex(module.SpecPackageError, "assigned the disposed"):
            module._validate_task_item_evidence(
                spec, plan, (handoff, reassigned), registry
            )
        module._validate_task_item_evidence(
            spec, reassigned_plan, (handoff, reassigned), registry
        )

        historical_paths = frozenset({task.path})
        historical_pairs = {task.path: frozenset({("1", "W1"), ("2", "W2")})}
        module._validate_task_item_evidence(
            spec,
            plan,
            (task,),
            registry,
            historical_paths,
            historical_pairs,
        )
        module._validate_completion_evidence(
            spec,
            plan,
            (task,),
            registry,
            historical_tasks=historical_paths,
            historical_completed_pairs=historical_pairs,
            source_criteria=frozenset({"1", "2"}),
            source_work=frozenset({"W1", "W2"}),
            source_closed_pairs=frozenset({("1", "W1"), ("2", "W2")}),
        )
        added_criterion = dataclasses.replace(
            spec, body=spec.body + "3. New obligation.\n"
        )
        with self.assertRaisesRegex(module.SpecPackageError, "preserve source"):
            module._validate_completion_evidence(
                added_criterion,
                plan,
                (task,),
                registry,
                historical_tasks=historical_paths,
                historical_completed_pairs=historical_pairs,
                source_criteria=frozenset({"1", "2"}),
                source_work=frozenset({"W1", "W2"}),
                source_closed_pairs=frozenset({("1", "W1"), ("2", "W2")}),
            )
        reduced_spec = dataclasses.replace(
            spec, body=spec.body.replace("2. Second.\n", "")
        )
        reduced_plan = dataclasses.replace(
            plan,
            body="\n".join(
                line for line in plan.body.splitlines() if "| W2 |" not in line
            ),
        )
        with self.assertRaisesRegex(module.SpecPackageError, "preserve source"):
            module._validate_completion_evidence(
                reduced_spec,
                reduced_plan,
                (task,),
                registry,
                historical_tasks=historical_paths,
                historical_completed_pairs=historical_pairs,
                source_criteria=frozenset({"1", "2"}),
                source_work=frozenset({"W1", "W2"}),
                source_closed_pairs=frozenset({("1", "W1"), ("2", "W2")}),
            )
        removed_work_plan = dataclasses.replace(
            plan,
            body="\n".join(
                line.replace("| W1 | 1 |", "| W1 | 1, 2 |")
                for line in plan.body.splitlines()
                if "| W2 |" not in line
            ),
        )
        with self.assertRaisesRegex(module.SpecPackageError, "preserve source"):
            module._validate_completion_evidence(
                spec,
                removed_work_plan,
                (task,),
                registry,
                historical_tasks=historical_paths,
                historical_completed_pairs={
                    task.path: frozenset({("1", "W1"), ("2", "W1")})
                },
                source_criteria=frozenset({"1", "2"}),
                source_work=frozenset({"W1", "W2"}),
                source_closed_pairs=frozenset({("1", "W1"), ("2", "W2")}),
            )
        remapped_plan = dataclasses.replace(
            plan,
            body=plan.body.replace("| W1 | 1 |", "| W1 | 1, 2 |").replace(
                "| W2 | 2 |", "| W2 | 1 |"
            ),
        )
        with self.assertRaisesRegex(module.SpecPackageError, "Plan pairs"):
            module._validate_completion_evidence(
                spec,
                remapped_plan,
                (task,),
                registry,
                historical_tasks=historical_paths,
                historical_completed_pairs={
                    task.path: frozenset({("1", "W1"), ("2", "W1"), ("1", "W2")})
                },
                source_criteria=frozenset({"1", "2"}),
                source_work=frozenset({"W1", "W2"}),
                source_closed_pairs=frozenset({("1", "W1"), ("2", "W2")}),
            )
        malformed_plan = dataclasses.replace(
            plan,
            body=plan.body.replace("| Verification |", "|"),
        )
        with self.assertRaisesRegex(module.SpecPackageError, "malformed headers"):
            module._validate_task_item_evidence(
                spec,
                malformed_plan,
                (task,),
                registry,
                historical_paths,
                historical_pairs,
            )

        duplicate_criterion = dataclasses.replace(
            spec, body=spec.body + "1. A distinct duplicate-number obligation.\n"
        )
        with self.assertRaisesRegex(module.SpecPackageError, "unique numbered"):
            module._validate_task_item_evidence(
                duplicate_criterion, plan, (task,), registry
            )
        with self.assertRaisesRegex(module.SpecPackageError, "unique numbered"):
            module._validate_task_item_evidence(duplicate_criterion, None, (), registry)
        with self.assertRaisesRegex(module.SpecPackageError, "malformed headers"):
            module._validate_task_item_evidence(spec, malformed_plan, (), registry)

        missing_disposition = dataclasses.replace(
            cancelled,
            cancellation={
                **cancelled.cancellation,
                "criteria_disposition": [],
            },
        )
        with self.assertRaisesRegex(module.SpecPackageError, "Plan assignment"):
            module._validate_task_item_evidence(
                spec, plan, (missing_disposition,), registry
            )
        extra_disposition = dataclasses.replace(
            cancelled,
            cancellation={
                **cancelled.cancellation,
                "criteria_disposition": [
                    *cancelled.cancellation["criteria_disposition"],
                    {"criterion": 3, "withdrawal_ref": "#withdrawal"},
                ],
            },
        )
        with self.assertRaisesRegex(module.SpecPackageError, "Plan assignment"):
            module._validate_task_item_evidence(
                spec, plan, (extra_disposition,), registry
            )

        unassigned_cancelled = dataclasses.replace(
            cancelled,
            path=pathlib.PurePosixPath(
                "docs/03.specs/0001-example/01.tasks/tsk-0002-cancelled.md"
            ),
            artifact_id="SPEC-0001-TSK-0002",
            cancellation={
                **cancelled.cancellation,
                "criteria_disposition": [],
            },
            body="""## Evidence

No Plan work is assigned to this cancelled Task.
""",
        )
        module._validate_task_item_evidence(
            spec, plan, (task, unassigned_cancelled), registry
        )

        bad = dataclasses.replace(task, body=task.body.replace("PASS", "SKIP", 1))
        with self.assertRaisesRegex(module.SpecPackageError, "registered result"):
            module._validate_task_item_evidence(spec, plan, (bad,), registry)
        for old, new, message in (
            ("| Evidence | Criteria |", "| Evidence | Broken |", "malformed headers"),
            (
                "| PASS | test | accepted |",
                "| DEFER | test | accepted |",
                "PASS and accepted",
            ),
            (
                "| PASS | test | accepted |",
                "| PASS | test | not-required |",
                "PASS and accepted",
            ),
            (
                "| First check | 1 | W1 |",
                "| First check | 2 | W1 |",
                "unknown criterion/Work Unit pair",
            ),
        ):
            with self.subTest(message=message):
                invalid = dataclasses.replace(task, body=task.body.replace(old, new, 1))
                with self.assertRaisesRegex(module.SpecPackageError, message):
                    module._validate_task_item_evidence(
                        spec, plan, (invalid,), registry
                    )
        wrong_assignment = dataclasses.replace(
            plan, body=plan.body.replace("TSK-0001", "TSK-9999", 1)
        )
        with self.assertRaisesRegex(module.SpecPackageError, "same-package Task"):
            module._validate_task_item_evidence(
                spec, wrong_assignment, (task,), registry
            )
        incomplete = dataclasses.replace(
            task,
            body="\n".join(
                line for line in task.body.splitlines() if "Second check" not in line
            ),
        )
        with self.assertRaisesRegex(
            module.SpecPackageError,
            "completed Task requires PASS and accepted evidence",
        ):
            module._validate_completion_evidence(spec, plan, (incomplete,), registry)

    def test_v5_registered_tables_reject_fragmented_pipe_rows(self) -> None:
        module = _spec_packages_module()
        registry = load_current_registry()
        plan_path = pathlib.PurePosixPath("docs/03.specs/0001-example/plan.md")
        task_path = pathlib.PurePosixPath(
            "docs/03.specs/0001-example/01.tasks/tsk-0001-implement.md"
        )
        plan_header = (
            "| Work Unit | Criteria | Work | Dependencies | Task | Verification |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
        )
        plan_row = "| W1 | 1 | First | None | TSK-0001 | Unit |"
        evidence_header = (
            "| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Acceptance |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        )
        evidence_row = (
            "| First check | 1 | W1 | Unit | fixture | PASS | test | accepted |"
        )
        cases = (
            (
                "plan-orphan-before-header",
                "plan",
                f"## Work Breakdown\n\n{plan_row}\n\n{plan_header}{plan_row}\n",
            ),
            (
                "plan-blank-split",
                "plan",
                f"## Work Breakdown\n\n{plan_header}{plan_row}\n\n"
                "| W2 | 1 | Hidden | W1 | TSK-0001 | Unit |\n",
            ),
            (
                "plan-prose-split",
                "plan",
                f"## Work Breakdown\n\n{plan_header}{plan_row}\n\n"
                "A narrative break.\n"
                "| W2 | 1 | Hidden | W1 | TSK-0001 | Unit |\n",
            ),
            (
                "plan-headerless-fragment",
                "plan",
                f"## Work Breakdown\n\n{plan_row}\n",
            ),
            (
                "plan-malformed-width-orphan",
                "plan",
                f"## Work Breakdown\n\n| orphan | row |\n\n{plan_header}{plan_row}\n",
            ),
            (
                "evidence-orphan-before-header",
                "task",
                f"## Evidence\n\n{evidence_row}\n\n{evidence_header}{evidence_row}\n",
            ),
            (
                "evidence-blank-split",
                "task",
                f"## Evidence\n\n{evidence_header}{evidence_row}\n\n"
                "| Hidden failure | 1 | W1 | Unit | fixture | FAIL | test | rejected |\n",
            ),
            (
                "evidence-prose-split",
                "task",
                f"## Evidence\n\n{evidence_header}{evidence_row}\n\n"
                "A narrative break.\n"
                "| Hidden failure | 1 | W1 | Unit | fixture | FAIL | test | rejected |\n",
            ),
            (
                "evidence-headerless-fragment",
                "task",
                f"## Evidence\n\n{evidence_row}\n",
            ),
            (
                "evidence-malformed-width-fragment",
                "task",
                f"## Evidence\n\n{evidence_header}{evidence_row}\n\n"
                "| hidden | malformed |\n",
            ),
            (
                "evidence-indented-fragment",
                "task",
                f"## Evidence\n\n{evidence_header}{evidence_row}\n\n"
                "Narrative break.\n"
                "  | hidden | malformed |\n",
            ),
        )
        for label, document_type, body in cases:
            with self.subTest(case=label):
                if document_type == "plan":
                    document = module.SpecDocument(
                        plan_path,
                        "plan",
                        "SPEC-0001-PLAN-0001",
                        "in-progress",
                        ("SPEC-0001",),
                        body,
                    )
                    reader = module._v5_plan_rows
                else:
                    document = module.SpecDocument(
                        task_path,
                        "task",
                        "SPEC-0001-TSK-0001",
                        "in-progress",
                        ("SPEC-0001-PLAN-0001",),
                        body,
                    )
                    reader = module._v5_evidence_rows
                with self.assertRaises(module.SpecPackageError):
                    reader(document, registry)

    def test_v5_strict_tables_preserve_examples_prose_and_legacy_default(self) -> None:
        _require_real_history()
        module = _spec_packages_module()
        registry = load_registry_at_revision(GENERATION_5_SOURCE, root=ROOT)
        row = (
            "First check",
            "1",
            "W1",
            "Unit",
            "fixture",
            "PASS",
            "test",
            "accepted",
        )
        body = """## Evidence

Narrative before the registered table.

```markdown
| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fenced example | 9 | W9 | Example | fixture | FAIL | nowhere | rejected |
```

<!--
| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Comment example | 9 | W9 | Example | fixture | FAIL | nowhere | rejected |
-->

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| First check | 1 | W1 | Unit | fixture | PASS | test | accepted |

Narrative after the registered table.
"""
        task = module.SpecDocument(
            pathlib.PurePosixPath(
                "docs/03.specs/0001-example/01.tasks/tsk-0001-implement.md"
            ),
            "task",
            "SPEC-0001-TSK-0001",
            "in-progress",
            ("SPEC-0001-PLAN-0001",),
            body,
        )
        self.assertEqual((row,), module._v5_evidence_rows(task, registry))

        legacy_lines = (
            "| Legacy | Result |",
            "| --- | --- |",
            "| visible | PASS |",
            "",
            "| ignored by the legacy default | FAIL |",
        )
        self.assertEqual(
            (("visible", "PASS"),),
            module._registered_table_rows(legacy_lines, ("Legacy", "Result")),
        )

    def test_v5_cancellation_requires_authorization_and_criterion_disposition(
        self,
    ) -> None:
        module = _spec_packages_module()
        task_id = "SPEC-0001-TSK-0001"
        successor = "SPEC-0001-TSK-0002"
        statuses = {task_id: "cancelled", successor: "ready"}
        valid = {
            "reason": "Scope moved",
            "authorization_ref": "#authorization",
            "criteria_disposition": [
                {"criterion": 1, "successor": successor},
                {
                    "criterion": 2,
                    "withdrawal_ref": "#withdrawal",
                },
            ],
        }
        self.assertEqual(
            (),
            module.task_cancellation_findings(
                task_id,
                valid,
                frozenset({1, 2}),
                statuses,
                generation=5,
                references=frozenset({"#authorization", "#withdrawal"}),
            ),
        )
        for key in ("reason", "authorization_ref", "criteria_disposition"):
            with self.subTest(key=key):
                invalid = {name: value for name, value in valid.items() if name != key}
                self.assertTrue(
                    module.task_cancellation_findings(
                        task_id, invalid, frozenset({1, 2}), statuses, generation=5
                    )
                )
        mismatched = {**valid, "authorization_ref": "#missing"}
        self.assertTrue(
            module.task_cancellation_findings(
                task_id,
                mismatched,
                frozenset({1, 2}),
                statuses,
                generation=5,
                references=frozenset({"#authorization", "#withdrawal"}),
            )
        )
        for profile_id, artifact_id, filename in (
            ("spec", "SPEC-0001", "spec.md"),
            ("plan", "SPEC-0001-PLAN-0001", "plan.md"),
        ):
            with self.subTest(profile=profile_id):
                document = module.SpecDocument(
                    pathlib.PurePosixPath(f"docs/03.specs/0001-example/{filename}"),
                    profile_id,
                    artifact_id,
                    "cancelled",
                    (),
                    cancellation={
                        "reason": "Approved scope withdrawal",
                        "authorization_ref": "#authorization",
                        "criteria_disposition": [
                            {"criterion": 1, "withdrawal_ref": "#withdrawal"}
                        ],
                    },
                    source_text=(
                        "## Authorization\n\nSource: user\n\nApproved record.\n\n"
                        "## Withdrawal\n\nSource: user\n\nApproved withdrawal.\n"
                    ),
                )
                statuses = {artifact_id: "cancelled"}
                self.assertEqual(
                    (),
                    module._v5_cancellation_findings(
                        document, frozenset({1}), statuses
                    ),
                )
                missing_anchor = dataclasses.replace(
                    document,
                    cancellation={
                        **document.cancellation,
                        "authorization_ref": "#missing",
                    },
                )
                self.assertTrue(
                    module._v5_cancellation_findings(
                        missing_anchor, frozenset({1}), statuses
                    )
                )
                mismatched = dataclasses.replace(
                    document,
                    cancellation={
                        **document.cancellation,
                        "criteria_disposition": [
                            {"criterion": 2, "withdrawal_ref": "#withdrawal"}
                        ],
                    },
                )
                self.assertTrue(
                    module._v5_cancellation_findings(
                        mismatched, frozenset({1}), statuses
                    )
                )

    def test_v5_cancellation_approval_must_name_an_allowed_source(self) -> None:
        """SDLC-07: sdlc.md says an approval without its source is invalid, so
        a cancellation's authorization and withdrawal records name one."""

        module = _spec_packages_module()

        def findings(authorization: str, withdrawal: str) -> tuple[str, ...]:
            document = module.SpecDocument(
                pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md"),
                "spec",
                "SPEC-0001",
                "cancelled",
                (),
                cancellation={
                    "reason": "Approved scope withdrawal",
                    "authorization_ref": "#authorization",
                    "criteria_disposition": [
                        {"criterion": 1, "withdrawal_ref": "#withdrawal"}
                    ],
                },
                source_text=(
                    f"## Authorization\n\n{authorization}\n\n"
                    f"## Withdrawal\n\n{withdrawal}\n"
                ),
            )
            return module._v5_cancellation_findings(
                document, frozenset({1}), {"SPEC-0001": "cancelled"}
            )

        for source in ("user", "operator", "native-provider"):
            with self.subTest(source=source):
                self.assertEqual(
                    (),
                    findings(f"Source: {source}", "Source: user, message of the day"),
                )
        for authorization, withdrawal in (
            ("Approved record.", "Source: user"),
            ("Source: user", "Approved withdrawal."),
            ("Source: agent", "Source: user"),
            ("Source: user", "Source: this Task"),
            ("Source:", "Source: user"),
            ("Source: hook", "Source: operator"),
        ):
            with self.subTest(authorization=authorization, withdrawal=withdrawal):
                found = findings(authorization, withdrawal)
                self.assertTrue(found)
                self.assertIn("source", found[0])

    def test_v4_four_column_completion_requires_registered_result_and_review(
        self,
    ) -> None:
        spec_packages = _spec_packages_module()
        for result, acceptance, valid in (
            ("PASS", "accepted", True),
            ("BLOCKED", "accepted", False),
            ("PASS", "not-required", False),
        ):
            with (
                self.subTest(result=result, acceptance=acceptance),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(
                    stage,
                    plan=True,
                    task=True,
                    spec_status="completed",
                    plan_status="completed",
                    task_status="completed",
                )
                task = package / "01.tasks/tsk-0001-implement.md"
                text = task.read_text(encoding="utf-8")
                current = (
                    "| Acceptance criterion | Plan work unit | Status | Task result | Durable owner |\n"
                    "| --- | --- | --- | --- | --- |\n"
                    "| 1 | W1 | completed | PASS | N/A: local validation only |"
                )
                legacy = (
                    "| Acceptance criterion | Plan work unit | Task result | Durable owner |\n"
                    "| --- | --- | --- | --- |\n"
                    f"| 1 | W1 | {result} | N/A: local validation only |"
                )
                if current not in text:
                    raise AssertionError("missing current receipt fixture")
                text = text.replace(current, legacy, 1)
                task.write_text(text, encoding="utf-8")
                _set_review_rows(task, (("1", acceptance, "Fixture review."),))
                if valid:
                    self.assertEqual(1, len(spec_packages.load_spec_packages(stage)))
                else:
                    with self.assertRaises(spec_packages.SpecPackageError):
                        spec_packages.load_spec_packages(stage)

    def test_v4_task_results_and_review_evidence_are_closed_contracts(self) -> None:
        spec_packages = _spec_packages_module()
        cases = (
            ("invalid-result", "BLOCKED", (("1", "pending", "Pending."),), "result"),
            (
                "result-suffix",
                "PASS: arbitrary detail",
                (("1", "pending", "Pending."),),
                "result",
            ),
            ("missing-review", "NOT_RUN", (), "review evidence"),
            (
                "invalid-acceptance",
                "NOT_RUN",
                (("1", "approved", "Not a registered value."),),
                "acceptance",
            ),
            (
                "wrong-criterion",
                "NOT_RUN",
                (("2", "pending", "Wrong criterion."),),
                "criteria",
            ),
        )
        for label, result, reviews, message in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(
                    stage,
                    plan=True,
                    task=True,
                    spec_status="in-progress",
                    plan_status="in-progress",
                    task_parent_ids=("SPEC-0001-PLAN-0001",),
                )
                task = _set_item_rows(
                    package,
                    (("1", "W1", "in-progress", result, "Task owner"),),
                    add_reviews=bool(reviews),
                )
                if reviews:
                    _set_review_rows(task, reviews)
                else:
                    _set_review_rows(task, ())
                with self.assertRaisesRegex(spec_packages.SpecPackageError, message):
                    spec_packages.load_spec_packages(stage)

    def test_v4_completed_task_requires_pass_and_accepted_review(self) -> None:
        spec_packages = _spec_packages_module()
        for acceptance, accepted in (
            ("pending", False),
            ("not-required", False),
            ("accepted", True),
        ):
            with (
                self.subTest(acceptance=acceptance),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(
                    stage,
                    plan=True,
                    task=True,
                    spec_status="in-progress",
                    plan_status="in-progress",
                    task_status="completed",
                    task_parent_ids=("SPEC-0001-PLAN-0001",),
                )
                task = _set_item_rows(
                    package,
                    (("1", "W1", "completed", "PASS", "N/A: fixture"),),
                )
                _set_review_rows(task, (("1", acceptance, "Review record."),))
                if accepted:
                    self.assertEqual(1, len(spec_packages.load_spec_packages(stage)))
                else:
                    with self.assertRaisesRegex(
                        spec_packages.SpecPackageError, "accepted review"
                    ):
                        spec_packages.load_spec_packages(stage)

    def test_v4_parent_status_projection_matches_remaining_tasks(self) -> None:
        spec_packages = _spec_packages_module()
        cases = (
            ("in-progress", "in-progress", True),
            ("blocked", "blocked", True),
            ("ready", "approved", True),
            ("completed", "in-progress", True),
            ("blocked", "in-progress", False),
        )
        for task_status, parent_status, valid in cases:
            with (
                self.subTest(states=(task_status, parent_status)),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                _write_package(
                    stage,
                    plan=True,
                    task=True,
                    spec_status=parent_status,
                    plan_status=parent_status,
                    task_status=task_status,
                    task_parent_ids=("SPEC-0001-PLAN-0001",),
                )
                if valid:
                    self.assertEqual(1, len(spec_packages.load_spec_packages(stage)))
                else:
                    with self.assertRaisesRegex(
                        spec_packages.SpecPackageError, "status projection"
                    ):
                        spec_packages.load_spec_packages(stage)

        spec = spec_packages.SpecDocument(
            pathlib.PurePosixPath("docs/03.specs/0001-fixture/spec.md"),
            "spec",
            "SPEC-0001",
            "approved",
            (),
        )
        plan = spec_packages.SpecDocument(
            pathlib.PurePosixPath("docs/03.specs/0001-fixture/plan.md"),
            "plan",
            "SPEC-0001-PLAN-0001",
            "approved",
            ("SPEC-0001",),
        )
        mixed = (
            spec_packages.SpecDocument(
                pathlib.PurePosixPath(
                    "docs/03.specs/0001-fixture/01.tasks/tsk-0001-ready.md"
                ),
                "task",
                "SPEC-0001-TSK-0001",
                "ready",
                ("SPEC-0001-PLAN-0001",),
            ),
            spec_packages.SpecDocument(
                pathlib.PurePosixPath(
                    "docs/03.specs/0001-fixture/01.tasks/tsk-0002-blocked.md"
                ),
                "task",
                "SPEC-0001-TSK-0002",
                "blocked",
                ("SPEC-0001-PLAN-0001",),
            ),
        )
        spec_packages._validate_execution_states(spec, plan, mixed)
        for retained in ("in-progress", "blocked"):
            spec_packages._validate_execution_states(
                dataclasses.replace(spec, status=retained),
                dataclasses.replace(plan, status=retained),
                mixed,
            )
        spec_packages._validate_execution_states(spec, plan, ())
        spec_packages._validate_execution_states(
            dataclasses.replace(spec, status="blocked"),
            dataclasses.replace(plan, status="blocked"),
            (),
        )

    def test_v4_preexecution_and_terminal_package_occupancy(self) -> None:
        spec_packages = _spec_packages_module()
        spec = spec_packages.SpecDocument(
            pathlib.PurePosixPath("docs/03.specs/0001-fixture/spec.md"),
            "spec",
            "SPEC-0001",
            "draft",
            (),
        )
        plan = spec_packages.SpecDocument(
            pathlib.PurePosixPath("docs/03.specs/0001-fixture/plan.md"),
            "plan",
            "SPEC-0001-PLAN-0001",
            "draft",
            ("SPEC-0001",),
        )
        task = spec_packages.SpecDocument(
            pathlib.PurePosixPath(
                "docs/03.specs/0001-fixture/01.tasks/tsk-0001-fixture.md"
            ),
            "task",
            "SPEC-0001-TSK-0001",
            "draft",
            ("SPEC-0001-PLAN-0001",),
        )
        spec_packages._validate_execution_states(spec, plan, ())
        spec_packages._validate_execution_states(spec, plan, (task,))
        spec_packages._validate_execution_states(
            dataclasses.replace(spec, status="in-review"),
            dataclasses.replace(plan, status="in-review"),
            (task,),
        )
        spec_packages._validate_execution_states(
            dataclasses.replace(spec, status="cancelled"),
            dataclasses.replace(plan, status="cancelled"),
            (dataclasses.replace(task, status="cancelled"),),
        )
        with self.assertRaisesRegex(
            spec_packages.SpecPackageError, "active Plan or Task"
        ):
            spec_packages._validate_execution_states(
                dataclasses.replace(spec, status="cancelled"), plan, (task,)
            )

    def test_v4_rejects_previous_status_aliases_and_dual_task_parents(self) -> None:
        spec_packages = _spec_packages_module()
        cases = (
            ("active-spec", "active", ("SPEC-0001-PLAN-0001",), "lifecycle"),
            (
                "dual-task-parent",
                "in-progress",
                ("SPEC-0001", "SPEC-0001-PLAN-0001"),
                "owning Plan",
            ),
        )
        for label, spec_status, parents, message in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                stage = pathlib.Path(directory) / "docs/03.specs"
                _write_package(
                    stage,
                    plan=True,
                    task=True,
                    spec_status=spec_status,
                    plan_status="in-progress",
                    task_parent_ids=parents,
                )
                with self.assertRaisesRegex(spec_packages.SpecPackageError, message):
                    spec_packages.load_spec_packages(stage)

    ACTIVE_ROUTE_FILES = (
        ROOT / "docs/00.workspace/03.process/0003-documentation-protocol.md",
        ROOT / "docs/00.workspace/04.quality/0002-quality-standards.md",
        ROOT / ".agents/skills/execution-plan-agent/SKILL.md",
        ROOT / ".claude/skills/execution-plan-agent/SKILL.md",
        ROOT / "README.md",
        ROOT / ".github/ISSUE_TEMPLATE/bug_report.yml",
        ROOT / "scripts/validation/run-agent-precommit-all-files.sh",
    )

    def test_multi_item_task_status_is_derived_from_registered_rows(self) -> None:
        spec_packages = _spec_packages_module()
        cases = (
            (
                "blocked",
                (
                    ("1", "W1", "completed", "PASS", "N/A: local"),
                    ("2", "W2", "blocked", "DEFER", "Task owner"),
                ),
            ),
            (
                "in-progress",
                (
                    ("1", "W1", "completed", "PASS", "N/A: local"),
                    ("2", "W2", "ready", "NOT_RUN", "Task owner"),
                ),
            ),
        )
        for expected, rows in cases:
            with (
                self.subTest(expected=expected),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(
                    stage,
                    plan=True,
                    task=True,
                    task_status=expected,
                    spec_status="blocked" if expected == "blocked" else "in-progress",
                    plan_status="blocked" if expected == "blocked" else "in-progress",
                )
                _set_item_rows(package, rows)
                self.assertEqual(1, len(spec_packages.load_spec_packages(stage)))

        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(
                stage,
                plan=True,
                task=True,
                task_status="in-progress",
            )
            _set_item_rows(
                package,
                (("1", "W1", "blocked", "DEFER", "Task owner"),),
            )
            with self.assertRaisesRegex(
                spec_packages.SpecPackageError,
                "item status summary",
            ):
                spec_packages.load_spec_packages(stage)

    def test_multi_item_rows_reject_invalid_status_result_and_cancellation(
        self,
    ) -> None:
        spec_packages = _spec_packages_module()
        cases = (
            (
                "invalid-status",
                "in-progress",
                (("1", "W1", "queued", "NOT_RUN: queued", "Task owner"),),
                "outside the Task lifecycle",
            ),
            (
                "missing-cancellation",
                "in-progress",
                (
                    ("1", "W1", "cancelled", "NOT_APPLICABLE: withdrawn", "Owner"),
                    ("2", "W2", "in-progress", "NOT_RUN: active", "Owner"),
                ),
                "cancellation",
            ),
        )
        for label, task_status, rows, message in cases:
            with (
                self.subTest(case=label),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(
                    stage,
                    plan=True,
                    task=True,
                    task_status=task_status,
                )
                _set_item_rows(package, rows)
                with self.assertRaisesRegex(spec_packages.SpecPackageError, message):
                    spec_packages.load_spec_packages(stage)

    def test_current_multi_row_receipt_requires_item_statuses(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            subprocess.run(("git", "init", "--quiet"), cwd=root, check=True)
            root.joinpath("baseline.txt").write_text("baseline\n", encoding="utf-8")
            subprocess.run(("git", "add", "-A"), cwd=root, check=True)
            subprocess.run(
                (
                    "git",
                    "-c",
                    "user.name=Spec Fixture",
                    "-c",
                    "user.email=spec@example.invalid",
                    "commit",
                    "-qm",
                    "baseline",
                ),
                cwd=root,
                check=True,
            )
            stage = root / "docs/03.specs"
            package = _write_package(
                stage,
                plan=True,
                task=True,
                task_status="completed",
            )
            spec = package / "spec.md"
            spec.write_text(
                spec.read_text(encoding="utf-8")
                + "\n2. Validate the blocked fixture item.\n",
                encoding="utf-8",
            )
            plan = package / "plan.md"
            plan.write_text(
                plan.read_text(encoding="utf-8")
                + "\n2. W2: Validate the blocked fixture item.\n",
                encoding="utf-8",
            )
            task = package / "01.tasks/tsk-0001-implement.md"
            item_table = (
                "| Acceptance criterion | Plan work unit | Status | Task result | Durable owner |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| 1 | W1 | completed | PASS | N/A: local validation only |"
            )
            legacy_table = (
                "| Acceptance criterion | Plan work unit | Task result | Durable owner |\n"
                "| --- | --- | --- | --- |\n"
                "| 1 | W1 | PASS | N/A: local validation only |\n"
                "| 2 | W2 | PASS | N/A: historical completion |"
            )
            task.write_text(
                task.read_text(encoding="utf-8").replace(item_table, legacy_table, 1),
                encoding="utf-8",
            )
            _set_review_rows(
                task,
                (
                    ("1", "accepted", "Fixture review."),
                    ("2", "accepted", "Fixture review."),
                ),
            )
            current = spec_packages.load_spec_packages(stage)
            result = spec_packages._validate_legacy_multirow_receipts(
                (),
                current,
                _generation_4_registry(),
            )
            self.assertIn(
                "task-completion-items-invalid",
                {finding.code for finding in result},
            )

    def test_nonterminal_multi_row_receipt_requires_item_statuses_at_load(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(stage, plan=True, task=True)
            task = package / "01.tasks/tsk-0001-implement.md"
            task.write_text(
                task.read_text(encoding="utf-8").replace(
                    "| 1 | W1 | PASS | N/A: local validation only |",
                    "| 1 | W1 | PASS | N/A: local validation only |\n"
                    "| 2 | W2 | BLOCKED: runtime | Task owner |",
                    1,
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                spec_packages.SpecPackageError,
                "multi-row completion evidence requires item statuses",
            ):
                spec_packages.load_spec_packages(stage)

    def test_unchanged_terminal_multi_row_receipt_is_grandfathered(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            subprocess.run(("git", "init", "--quiet"), cwd=root, check=True)
            stage = root / "docs/03.specs"
            package = _write_package(
                stage,
                plan=True,
                task=True,
                task_status="completed",
            )
            task = package / "01.tasks/tsk-0001-implement.md"
            task.write_text(
                task.read_text(encoding="utf-8").replace(
                    "| 1 | W1 | PASS | N/A: local validation only |",
                    "| 1 | W1 | PASS | N/A: local validation only |\n"
                    "| 2 | W2 | PARTIAL: historical | Task owner |",
                    1,
                ),
                encoding="utf-8",
            )
            subprocess.run(("git", "add", "-A"), cwd=root, check=True)
            subprocess.run(
                (
                    "git",
                    "-c",
                    "user.name=Spec Fixture",
                    "-c",
                    "user.email=spec@example.invalid",
                    "commit",
                    "-qm",
                    "baseline",
                ),
                cwd=root,
                check=True,
            )
            result = spec_packages.validate_repository_spec_package_lifecycle_details(
                root,
                spec_packages.load_spec_packages(stage),
                base_ref="HEAD",
            )
            self.assertNotIn(
                "task-completion-items-invalid",
                {finding.code for finding in result.findings},
            )

    def test_item_pairs_cannot_duplicate_legacy_receipt_pairs(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(
                stage,
                plan=True,
                task=True,
                task_status="blocked",
                spec_status="blocked",
                plan_status="blocked",
            )
            _set_item_rows(
                package,
                (("1", "W1", "blocked", "DEFER", "Task owner"),),
            )
            second = package / "01.tasks/tsk-0002-legacy.md"
            second.write_text(
                _document_text(
                    "task",
                    "SPEC-0001-TSK-0002",
                    ("SPEC-0001-PLAN-0001",),
                    status="completed",
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                spec_packages.SpecPackageError,
                "duplicates a criterion/work pair",
            ):
                spec_packages.load_spec_packages(stage)
        for result in (
            "FAIL: focused",
            "BLOCKED: runtime",
            "NOT_RUN: pending",
            "SKIP: waived",
        ):
            with (
                self.subTest(result=result),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(
                    stage,
                    plan=True,
                    task=True,
                    task_status="completed",
                )
                task = _set_item_rows(
                    package,
                    (("1", "W1", "completed", result, "N/A: local"),),
                )
                _set_review_rows(task, (("1", "accepted", "Fixture review."),))
                with self.assertRaisesRegex(
                    spec_packages.SpecPackageError,
                    "registered result values|completed item needs PASS",
                ):
                    spec_packages.load_spec_packages(stage)

    def test_completed_spec_counts_only_completed_pass_item_rows(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(
                stage,
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="completed",
            )
            _set_item_rows(
                package,
                (("1", "W1", "completed", "PASS", "N/A: local"),),
            )
            self.assertEqual(1, len(spec_packages.load_spec_packages(stage)))
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(
                stage,
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="cancelled",
            )
            task = _set_item_rows(
                package,
                (("1", "W1", "cancelled", "NOT_APPLICABLE", "Owner"),),
            )
            _set_frontmatter_value(
                task,
                "cancellation",
                {
                    "reason": "withdrawn",
                    "approved_by": "@owner",
                    "approved_at": "2026-10-04",
                    "criteria": [{"criterion": 1, "withdrawn": "obsolete"}],
                },
            )
            with self.assertRaisesRegex(
                spec_packages.SpecPackageError,
                "must cover every acceptance criterion",
            ):
                spec_packages.load_spec_packages(stage)

    def test_old_registry_and_preserved_load_do_not_require_new_tables(self) -> None:
        spec_packages = _spec_packages_module()
        registry = _generation_4_registry()
        common = dict(registry.common)
        completion = dict(common["spec_completion_evidence"])
        completion.pop("item_table_headers", None)
        common["spec_completion_evidence"] = completion
        common.pop("task_lifecycle_events", None)
        legacy = dataclasses.replace(registry, common=common)
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(stage, plan=True, task=True)
            task = package / "01.tasks/tsk-0001-implement.md"
            task.write_text(
                task.read_text(encoding="utf-8").replace(
                    "| Acceptance criterion | Plan work unit | Task result | Durable owner |",
                    "| Acceptance criterion | Plan work unit | Status | Broken |",
                ),
                encoding="utf-8",
            )
            self.assertEqual(
                1,
                len(
                    spec_packages.load_spec_packages(
                        stage,
                        registry=legacy,
                        _completion_evidence=False,
                    )
                ),
            )

    def test_package_lifecycle_events_validate_the_actual_transition_chain(
        self,
    ) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            subprocess.run(("git", "init", "--quiet"), cwd=root, check=True)
            root.joinpath("baseline.txt").write_text("baseline\n", encoding="utf-8")
            subprocess.run(("git", "add", "-A"), cwd=root, check=True)
            subprocess.run(
                (
                    "git",
                    "-c",
                    "user.name=Spec Fixture",
                    "-c",
                    "user.email=spec@example.invalid",
                    "commit",
                    "-qm",
                    "baseline",
                ),
                cwd=root,
                check=True,
            )
            stage = root / "docs/03.specs"
            package = _write_package(
                stage,
                spec_status="in-progress",
                plan=True,
                plan_status="in-progress",
                task=True,
                task_status="in-progress",
            )
            task = package / "01.tasks/tsk-0001-implement.md"
            _add_lifecycle_events(
                task,
                (
                    ("SPEC-0001", "draft", "in-review", "#spec-review"),
                    ("SPEC-0001", "in-review", "approved", "#spec-approved"),
                    ("SPEC-0001", "approved", "in-progress", "#spec-active"),
                    ("SPEC-0001-PLAN-0001", "draft", "in-review", "#plan-review"),
                    ("SPEC-0001-PLAN-0001", "in-review", "approved", "#plan-approved"),
                    ("SPEC-0001-PLAN-0001", "approved", "in-progress", "#plan-active"),
                    ("SPEC-0001-TSK-0001", "draft", "ready", "#task-ready"),
                    (
                        "SPEC-0001-TSK-0001",
                        "ready",
                        "in-progress",
                        "#task-started",
                    ),
                    (
                        "SPEC-0001-TSK-0001",
                        "in-progress",
                        "blocked",
                        "#task-blocked-first",
                    ),
                    (
                        "SPEC-0001-TSK-0001",
                        "blocked",
                        "in-progress",
                        "#task-resumed-first",
                    ),
                    (
                        "SPEC-0001-TSK-0001",
                        "in-progress",
                        "blocked",
                        "#task-blocked-second",
                    ),
                    (
                        "SPEC-0001-TSK-0001",
                        "blocked",
                        "in-progress",
                        "#task-resumed-second",
                    ),
                ),
            )
            current = spec_packages.load_spec_packages(stage)
            result = spec_packages.validate_repository_spec_package_lifecycle_details(
                root,
                current,
                base_ref="HEAD",
            )
            self.assertEqual((), result.findings)
            self.assertEqual(
                frozenset(
                    {
                        ("docs/03.specs/0001-example/spec.md", "draft", "in-progress"),
                        (
                            "docs/03.specs/0001-example/plan.md",
                            "draft",
                            "in-progress",
                        ),
                        (
                            "docs/03.specs/0001-example/01.tasks/tsk-0001-implement.md",
                            "draft",
                            "in-progress",
                        ),
                    }
                ),
                result.actual_transitions,
            )

    def test_package_lifecycle_events_reject_unbound_or_broken_chains(self) -> None:
        spec_packages = _spec_packages_module()
        valid = (
            ("SPEC-0001", "draft", "in-review", "#spec-review"),
            ("SPEC-0001", "in-review", "approved", "#spec-approved"),
            ("SPEC-0001", "approved", "in-progress", "#spec-active"),
            ("SPEC-0001-PLAN-0001", "draft", "in-review", "#plan-review"),
            ("SPEC-0001-PLAN-0001", "in-review", "approved", "#plan-approved"),
            ("SPEC-0001-PLAN-0001", "approved", "in-progress", "#plan-active"),
            ("SPEC-0001-TSK-0001", "draft", "ready", "#task-ready"),
            (
                "SPEC-0001-TSK-0001",
                "ready",
                "in-progress",
                "#task-started",
            ),
        )
        cases = {
            "missing-step": (*valid[:1], *valid[2:]),
            "wrong-base": (
                ("SPEC-0001", "in-review", "approved", "#spec-approved"),
                *valid[2:],
            ),
            "wrong-end": (
                *valid[:-1],
                ("SPEC-0001-TSK-0001", "ready", "blocked", "#task-started"),
            ),
            "cross-package": (
                ("SPEC-9999", "draft", "review", "#spec-review"),
                *valid[1:],
            ),
            "missing-anchor": (
                *valid[:-1],
                ("SPEC-0001-TSK-0001", "ready", "in-progress", "#missing"),
            ),
            "outside-anchor": (
                *valid[:-1],
                (
                    "SPEC-0001-TSK-0001",
                    "ready",
                    "in-progress",
                    "other.md#task-started",
                ),
            ),
            "duplicate": (*valid, valid[-1]),
        }
        for label, rows in cases.items():
            with (
                self.subTest(case=label),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = pathlib.Path(directory)
                subprocess.run(("git", "init", "--quiet"), cwd=root, check=True)
                root.joinpath("baseline.txt").write_text("baseline\n", encoding="utf-8")
                subprocess.run(("git", "add", "-A"), cwd=root, check=True)
                subprocess.run(
                    (
                        "git",
                        "-c",
                        "user.name=Spec Fixture",
                        "-c",
                        "user.email=spec@example.invalid",
                        "commit",
                        "-qm",
                        "baseline",
                    ),
                    cwd=root,
                    check=True,
                )
                stage = root / "docs/03.specs"
                package = _write_package(
                    stage,
                    spec_status="in-progress",
                    plan=True,
                    plan_status="in-progress",
                    task=True,
                    task_status="in-progress",
                )
                task = package / "01.tasks/tsk-0001-implement.md"
                _add_lifecycle_events(task, rows)
                if label == "missing-anchor":
                    task.write_text(
                        task.read_text(encoding="utf-8").replace(
                            "### Missing\n\nObserved.\n\n",
                            "",
                            1,
                        ),
                        encoding="utf-8",
                    )
                result = (
                    spec_packages.validate_repository_spec_package_lifecycle_details(
                        root,
                        spec_packages.load_spec_packages(stage),
                        base_ref="HEAD",
                    )
                )
                self.assertIn(
                    "task-lifecycle-events-invalid",
                    {finding.code for finding in result.findings},
                )
                self.assertEqual(frozenset(), result.actual_transitions)

    def test_lifecycle_event_table_errors_use_registered_evidence_context(
        self,
    ) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            subprocess.run(("git", "init", "--quiet"), cwd=root, check=True)
            root.joinpath("baseline.txt").write_text("baseline\n", encoding="utf-8")
            subprocess.run(("git", "add", "-A"), cwd=root, check=True)
            subprocess.run(
                (
                    "git",
                    "-c",
                    "user.name=Spec Fixture",
                    "-c",
                    "user.email=spec@example.invalid",
                    "commit",
                    "-qm",
                    "baseline",
                ),
                cwd=root,
                check=True,
            )
            stage = root / "docs/03.specs"
            package = _write_package(
                stage,
                spec_status="in-progress",
                plan=True,
                plan_status="in-progress",
                task=True,
                task_status="in-progress",
            )
            task = package / "01.tasks/tsk-0001-implement.md"
            _add_lifecycle_events(
                task,
                (("SPEC-0001", "draft", "in-review", "#spec-review"),),
            )
            task.write_text(
                task.read_text(encoding="utf-8").replace(
                    "| Artifact | From | To | Evidence |",
                    "| Artifact | Before | To | Evidence |",
                    1,
                ),
                encoding="utf-8",
            )

            result = spec_packages.validate_repository_spec_package_lifecycle_details(
                root,
                spec_packages.load_spec_packages(stage),
                base_ref="HEAD",
            )

            self.assertIn(
                "registered evidence table has malformed headers",
                {finding.message for finding in result.findings},
            )

    def test_completed_coverage_accepts_pass_and_ignores_examples(
        self,
    ) -> None:
        spec_packages = _spec_packages_module()
        for result in ("PASS",):
            with (
                self.subTest(result=result),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(
                    stage,
                    spec_status="completed",
                    plan=True,
                    plan_status="completed",
                    task=True,
                    task_status="completed",
                )
                task = package / "01.tasks/tsk-0001-implement.md"
                task.write_text(
                    task.read_text()
                    .replace("PASS", result)
                    .replace(
                        "N/A: local validation only",
                        "[Current policy](../../../../.agents/governance/bootstrap.md)",
                    )
                )
                spec = package / "spec.md"
                spec.write_text(
                    spec.read_text()
                    + "\n```markdown\n## Acceptance Contract\n2. Example only.\n```\n> 3. Historical example.\n"
                )
                loaded = spec_packages.load_spec_packages(stage)
                self.assertIn("1. Validate the fixture.", loaded[0].spec.body)

    def test_completion_comments_and_fences_do_not_hide_visible_evidence(self) -> None:
        spec_packages = _spec_packages_module()
        for example in (
            "```markdown\n<!--\n```\n",
            "~~~~markdown\n<!--\n~~~~\n",
            "<!--\n```markdown\n-->\n",
        ):
            with (
                self.subTest(example=example),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(
                    stage,
                    spec_status="completed",
                    plan=True,
                    plan_status="completed",
                    task=True,
                    task_status="completed",
                )
                for relative in (
                    "spec.md",
                    "plan.md",
                    "01.tasks/tsk-0001-implement.md",
                ):
                    path = package / relative
                    path.write_text(
                        path.read_text().replace(
                            "\n# Fixture", "\n" + example + "\n# Fixture", 1
                        )
                    )
                self.assertEqual(1, len(spec_packages.load_spec_packages(stage)))

    def test_disposition_members_follow_profile_registry_not_terminal_union(self):
        module = _spec_packages_module()
        registry = _generation_4_registry()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            _write_package(stage, plan=True, task=True, task_status="completed")
            previous = module.load_spec_packages(stage, registry=registry)
            current = (dataclasses.replace(previous[0], tasks=()),)
            contract = dict(registry.common["archive_retention"])
            states = {**contract.get("disposition_entry_statuses", {}), "task": ()}
            narrowed = dataclasses.replace(
                registry,
                common={
                    **registry.common,
                    "archive_retention": {
                        **contract,
                        "disposition_entry_statuses": states,
                    },
                },
            )
            self.assertEqual(
                (),
                module.validate_spec_package_lifecycle(
                    previous, current, registry=registry
                ),
            )
            self.assertEqual(
                "execution-evidence-deletion-forbidden",
                module.validate_spec_package_lifecycle(
                    previous, current, registry=narrowed
                )[0].code,
            )

    def test_task_cancellation_contract(self) -> None:
        module = _spec_packages_module()
        task_id = "SPEC-0001-TSK-0001"
        target = "SPEC-0001-TSK-0002"
        statuses = {task_id: "cancelled", target: "completed"}
        valid = {
            "reason": "Scope merged",
            "approved_by": "@owner",
            "approved_at": "2026-09-28",
            "criteria": [],
        }
        invalid = [
            None,
            "",
            " ",
            {},
            *[
                {**valid, key: value}
                for key, values in {
                    "reason": (None, "", " "),
                    "approved_by": (None, "", " "),
                    "approved_at": (None, "2026-02-30", "20260928", "2026-9-28"),
                    "criteria": (
                        None,
                        "1",
                        {},
                        [{"criterion": True, "withdrawn": "x"}],
                        [{"criterion": 2, "withdrawn": "x"}],
                        [{"criterion": 1}],
                        [{"criterion": 1, "withdrawn": "x", "reassigned_to": target}],
                        [{"criterion": 1, "withdrawn": " "}],
                        [{"criterion": 1, "reassigned_to": "SPEC-0002-TSK-0001"}],
                        [{"criterion": 1, "reassigned_to": task_id}],
                        [{"criterion": 1, "reassigned_to": []}],
                        [
                            {"criterion": 1, "withdrawn": "x"},
                            {"criterion": 1, "reassigned_to": target},
                        ],
                    ),
                }.items()
                for value in values
            ],
        ]
        for cancellation in invalid:
            with self.subTest(cancellation=cancellation):
                self.assertTrue(
                    module.task_cancellation_findings(
                        task_id, cancellation, frozenset({1}), statuses
                    )
                )
        for criteria in (
            [],
            [{"criterion": 1, "withdrawn": "Approved withdrawal"}],
            [{"criterion": 1, "reassigned_to": target}],
        ):
            self.assertEqual(
                (),
                module.task_cancellation_findings(
                    task_id, {**valid, "criteria": criteria}, frozenset({1}), statuses
                ),
            )
        self.assertTrue(
            module.task_cancellation_findings(
                task_id,
                {**valid, "criteria": [{"criterion": 1, "reassigned_to": target}]},
                frozenset({1}),
                {**statuses, target: "cancelled"},
            )
        )

    def test_cancelled_task_requires_cancellation_during_package_load(self) -> None:
        module = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(
                stage, plan=True, task=True, task_status="cancelled"
            )
            with self.assertRaisesRegex(module.SpecPackageError, "cancellation"):
                module.load_spec_packages(stage)
            _set_frontmatter_value(
                package / "01.tasks/tsk-0001-implement.md",
                "cancellation",
                {
                    "reason": "Withdrawn",
                    "approved_by": "@owner",
                    "approved_at": "2026-09-28",
                    "criteria": [{"criterion": 1, "withdrawn": "obsolete"}],
                },
            )
            self.assertEqual(1, len(module.load_spec_packages(stage)))

    def test_acceptance_criterion_numbers_ignores_examples(self) -> None:
        module = _spec_packages_module()
        self.assertEqual(
            (1, 3),
            module.acceptance_criterion_numbers(
                "## Acceptance Contract\n1. First.\n```\n2. Example.\n```\n"
                "<!-- 2. Hidden. -->\n3. Third.\n## Other\n4. Outside.\n",
                "Acceptance Contract",
            ),
        )

    def test_ac_display_ids_preserve_numeric_semantic_identity(self) -> None:
        module = _spec_packages_module()
        for number in (1, 3, 158, 10000):
            with self.subTest(number=number):
                display = module.acceptance_criterion_id(number)
                self.assertEqual(f"AC-{number:04d}", display)
                self.assertEqual(number, module.acceptance_criterion_number(display))
        for invalid in ("AC-0000", "AC-001", "AC-00001", "AC-0001\n", "1"):
            with (
                self.subTest(invalid=invalid),
                self.assertRaises(module.SpecPackageError),
            ):
                module.acceptance_criterion_number(invalid)

    def test_historical_numeric_criterion_can_start_with_an_ac_citation(self) -> None:
        module = _spec_packages_module()
        self.assertEqual(
            (3,),
            module.acceptance_criterion_numbers(
                "## Acceptance Criteria\n\n3. **AC-0001** is cited without redefining criterion three.\n",
                "Acceptance Criteria",
            ),
        )

    def test_acceptance_parser_reads_canonical_ac_declarations_not_examples(
        self,
    ) -> None:
        module = _spec_packages_module()
        for declaration in (
            "- **AC-0001**: First.\n- **AC-0003**: Third.\n",
            "1. **AC-0001**: First.\n3. **AC-0003**: Third.\n",
            "| Criterion | Outcome |\n| --- | --- |\n"
            "| AC-0001 | First. |\n| AC-0003 | Third. |\n",
        ):
            with self.subTest(declaration=declaration):
                body = (
                    "## Acceptance Criteria\n\n"
                    "```md\n- **AC-0090**: Example.\n```\n"
                    "<div>\n- **AC-0091**: Example.\n</div>\n\n" + declaration
                )
                self.assertEqual(
                    (1, 3),
                    module.acceptance_criterion_numbers(body, "Acceptance Criteria"),
                )

    def test_acceptance_parser_refuses_mixed_or_disagreeing_identities(self) -> None:
        module = _spec_packages_module()
        for declarations in (
            "1. **AC-0002**: Disagreeing ordinal.\n",
            "- **AC-0001**: First.\n2. A second independent identity form.\n",
            "- **AC-001**: Malformed identity.\n",
            "| AC-0000 | Invalid zero. |\n",
            "| AC-0001 | |\n",
            "| **AC-0001 | Missing closing markup. |\n",
        ):
            with self.subTest(declarations=declarations):
                with self.assertRaises(module.SpecPackageError):
                    module.acceptance_criterion_numbers(
                        "## Acceptance Criteria\n\n" + declarations,
                        "Acceptance Criteria",
                    )

    def test_common_envelope_exposes_ac_payload_and_refuses_a_broken_boundary(
        self,
    ) -> None:
        from scripts.lib.document_governance.common_document import wrap_document

        module = _spec_packages_module()
        text = wrap_document(
            "# Spec\n\n## Acceptance Criteria\n\n- **AC-0001**: Observable outcome.\n",
            kind="spec",
        )
        self.assertEqual(
            (1,), module.acceptance_criterion_numbers(text, "Acceptance Criteria")
        )
        with self.assertRaises(module.SpecPackageError):
            module.acceptance_criterion_numbers(
                text.replace("### 본문과 규칙", "### Broken payload", 1),
                "Acceptance Criteria",
            )

    def test_acceptance_criteria_read_only_markdown_outside_raw_html(self) -> None:
        module = _spec_packages_module()
        body = "## Acceptance Criteria\n\n<div>\n90. Example.\n</div>\n\n1. Actual.\n"
        self.assertEqual(
            (1,), module.acceptance_criterion_numbers(body, "Acceptance Criteria")
        )
        with self.assertRaises(module.SpecPackageError):
            module.acceptance_criterion_numbers(
                "<div>\n## Acceptance Criteria\n90. Example.\n</div>\n",
                "Acceptance Criteria",
            )

    def test_common_section_ignores_duplicate_heading_inside_raw_html(self) -> None:
        module = _spec_packages_module()
        body = (
            "## Acceptance Decision\n\n"
            "<div>\n### Criterion Decisions\n</div>\n\n"
            "### Criterion Decisions\n\nOwner decision goes here.\n"
        )
        section, level = module._contract_span(body, "Criterion Acceptance")
        self.assertEqual(3, level)
        self.assertIn("Owner decision goes here.", section)

    def test_acceptance_criteria_keep_comment_boundaries_across_raw_html(self) -> None:
        module = _spec_packages_module()
        for example in (
            "<div>\n<!--\n</div>\n\n90. Hidden.\n-->\n",
            "Intro <!--\n<div>\n-->\n</div>\n\n",
        ):
            with self.subTest(example=example):
                body = f"## Acceptance Criteria\n\n{example}1. Actual.\n"
                self.assertEqual(
                    (1,),
                    module.acceptance_criterion_numbers(body, "Acceptance Criteria"),
                )

    def test_acceptance_criteria_use_registered_atx_headings(self) -> None:
        module = _spec_packages_module()
        body = (
            "  ##\tAcceptance Criteria ##\n\n1. Actual.\n\n"
            "  ##\tOther ##\n\n9. Outside.\n"
        )
        self.assertEqual(
            (1,), module.acceptance_criterion_numbers(body, "Acceptance Criteria")
        )

    def test_acceptance_criteria_keep_literal_comment_openers_visible(self) -> None:
        module = _spec_packages_module()
        for example in (
            "The literal `<!--` starts a comment.\n",
            "The literal \\<!-- starts a comment.\n",
            "A multiline span starts `here\nand contains <!--`.\n",
            "Literal `<!--` next to a real <!-- comment -->.\n",
        ):
            with self.subTest(example=example):
                body = f"{example}\n## Acceptance Criteria\n\n1. Actual.\n"
                self.assertEqual(
                    (1,),
                    module.acceptance_criterion_numbers(body, "Acceptance Criteria"),
                )

    def test_acceptance_criteria_keep_malformed_comment_openers_hidden(self) -> None:
        module = _spec_packages_module()
        for example in (
            "A literal `<!--` and a real <!-- opener.\n",
            "An unmatched ` next to a real <!-- opener.\n",
            "An escaped backslash \\\\<!-- does not protect the opener.\n",
        ):
            with self.subTest(example=example):
                body = f"{example}\n## Acceptance Criteria\n\n1. Hidden.\n"
                with self.assertRaises(module.SpecPackageError):
                    module.acceptance_criterion_numbers(body, "Acceptance Criteria")

    def test_nested_image_opener_only_has_a_local_source_offset(self) -> None:
        module = _spec_packages_module()
        body = "abc <!-- malformed ![xx `<!--`](photo.png)\n"
        self.assertEqual(["abc  "], module._completion_visible_lines(body))

    def test_execution_item_detection_uses_visible_atx_headings(self) -> None:
        module = _spec_packages_module()
        for example in (
            "```md\n### Execution Items\n```\n",
            "<div>\n#### Execution Items\n</div>\n",
            "<!--\n### Execution Items\n-->\n",
        ):
            with self.subTest(example=example):
                self.assertFalse(module._has_execution_items(example))
        self.assertTrue(
            module._has_execution_items(
                '---\ntitle: "Literal <!--"\n---\n\n  ####\tExecution Items ####\n'
            )
        )
        from scripts.lib.document_governance.common_document import wrap_document

        wrapped = wrap_document(
            '---\ntitle: "Literal <!--"\n---\n\n# Task\n\n'
            "## Execution Log\n\n### Execution Items\n\nAn actual item.\n",
            kind="task",
        )
        self.assertTrue(module._has_execution_items(wrapped))

    def test_common_key_resolves_the_legacy_h2_or_the_common_form_h3(self) -> None:
        module = _spec_packages_module()
        legacy = "## Work Breakdown\n1. W1: Old.\n## Verification Plan\nx\n"
        common = (
            "## Implementation Strategy ##\n###\tWork Breakdown ###\n1. W1: New.\n"
            "#### Detail\nkept\n### Change and Rollback\nx\n## Risks\ny\n"
        )
        self.assertEqual(
            ["1. W1: Old."], module._contract_section(legacy, "Work Breakdown")
        )
        self.assertEqual(
            (["1. W1: New.", "#### Detail", "kept"], 3),
            module._contract_span(common, "Work Breakdown"),
        )
        for broken in (
            legacy + common,
            common.replace("Work Breakdown", "Work Plan"),
            common + "## Implementation Strategy\n### Work Breakdown\n2. W2.\n",
            common.replace("### Change", "### Work Breakdown\n### Change"),
            "## Overview\n### Work Breakdown\n1. W1: Wrong parent.\n",
        ):
            with self.subTest(broken=broken):
                with self.assertRaises(module.SpecPackageError):
                    module._contract_section(broken, "Work Breakdown")

        tasks = {
            "Evidence": ("Verification Evidence", "Results"),
            "Criterion Acceptance": ("Acceptance Decision", "Criterion Decisions"),
            "Work Log": ("Execution Log", "Work Performed"),
        }
        for key, (parent, child) in tasks.items():
            legacy = f"## {key}\nold\n## Next\nx\n"
            common = (
                f"## {parent}\n### {child}\nnew\n#### Detail\nkept\n"
                f"### Other\nz\n## Next\nx\n"
            )
            with self.subTest(key=key):
                self.assertEqual(["old"], module._contract_section(legacy, key))
                self.assertEqual(
                    (["new", "#### Detail", "kept"], 3),
                    module._contract_span(common, key),
                )
                for broken in (
                    legacy + common,
                    common.replace(f"### {child}", "### Wrong"),
                    common + f"## {parent}\n### {child}\nagain\n",
                    common.replace("### Other", f"### {child}\n### Other"),
                    f"## Overview\n### {child}\nWrong parent.\n",
                ):
                    with self.subTest(key=key, broken=broken):
                        with self.assertRaises(module.SpecPackageError):
                            module._contract_section(broken, key)

    def test_common_form_paths_come_from_the_registry(self) -> None:
        module = _spec_packages_module()
        registry = load_current_registry()
        self.assertEqual(
            {
                "Work Breakdown": ("Implementation Strategy", "Work Breakdown"),
                "Evidence": ("Verification Evidence", "Results"),
                "Criterion Acceptance": ("Acceptance Decision", "Criterion Decisions"),
                "Work Log": ("Execution Log", "Work Performed"),
                "Owners and Checks": ("Actions", "Owners and Checks"),
            },
            dict(module._common_form_paths()),
        )
        task = registry.profiles["task"]
        self.assertEqual(
            {
                name: tuple(task["required_subsections"][name])
                for name in task["required_sections"]
            },
            dict(module._task_common_form()),
        )
        common = dict(registry.common)
        forms = {key: dict(value) for key, value in common["section_forms"].items()}
        forms["Work Breakdown"]["subsection"] = "Task List"
        common["section_forms"] = forms
        renamed = dataclasses.replace(registry, common=common)
        module._common_form_paths.cache_clear()
        try:
            with mock.patch.object(
                module.registry_module, "load_registry", return_value=renamed
            ):
                self.assertEqual(
                    (["1. W1: New."], 3),
                    module._contract_span(
                        "## Implementation Strategy\n### Task List\n1. W1: New.\n",
                        "Work Breakdown",
                    ),
                )
            common.pop("section_forms")
            unbound = dataclasses.replace(registry, common=common)
            module._common_form_paths.cache_clear()
            with mock.patch.object(
                module.registry_module, "load_registry", return_value=unbound
            ):
                with self.assertRaises(module.RegistryError):
                    module._contract_span("## Work Breakdown\nx\n", "Work Breakdown")
        finally:
            module._common_form_paths.cache_clear()

    def test_task_subsection_readers_are_level_aware(self) -> None:
        module = _spec_packages_module()
        registry = load_current_registry()
        revision = "a" * 40
        events = (
            "| Artifact | From | To | Evidence |\n| --- | --- | --- | --- |\n"
            "| SPEC-0001 | draft | in-progress | #w1-start |\n"
        )
        migration = (
            "| Date | Source revision | Evidence |\n| --- | --- | --- |\n"
            f"| 2026-11-13 | {revision} | #w1-start: Moved. |\n"
        )
        reconciliation = (
            "| Artifact | From | To | Canonical carrier | Canonical source commit "
            "| Canonical integration commit | Duplicate source commit "
            "| Duplicate integration commit | Disposition | Evidence |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
            f"| SPEC-0001 | draft | in-progress | SPEC-0001-TSK-0002 | {revision} "
            f"| {revision} | {revision} | {revision} "
            "| concurrent-duplicate-observation | #w1-start |\n"
        )

        def body(legacy: bool, name: str, rows: str, repeated: bool = False) -> str:
            hashes = "###" if legacy else "####"
            part = f"{hashes} {name}\n{rows}\n"
            tail = f"{hashes} W1 Start\nStarted.\n"
            if legacy:
                return f"## Work Log\n{part * (2 if repeated else 1)}{tail}## Evidence\ny\n"
            return (
                f"## Execution Log\n### Work Performed\n{part * (2 if repeated else 1)}"
                f"{tail}### Blockers and Decisions\nz\n"
            )

        def task(text: str):
            return module.SpecDocument(
                pathlib.PurePosixPath("docs/03.specs/0001-x/01.tasks/tsk-0001-x.md"),
                "task",
                "SPEC-0001-TSK-0001",
                "completed",
                (),
                body=text,
            )

        def package(text: str):
            document = task(text)
            return module.SpecPackage(
                pathlib.Path("docs/03.specs/0001-x"),
                "0001",
                "x",
                document,
                None,
                (document,),
                (),
            )

        for legacy in (True, False):
            hashes = "###" if legacy else "####"
            with self.subTest(legacy=legacy):
                lines = module._subsection_lines(
                    body(legacy, "Execution Items", events),
                    "Work Log",
                    "Execution Items",
                )
                self.assertEqual(events.splitlines(), [line for line in lines if line])
                self.assertEqual(
                    [],
                    module._subsection_lines(
                        body(legacy, "Other", events), "Work Log", "Execution Items"
                    ),
                )
                with self.assertRaisesRegex(
                    module.SpecPackageError,
                    f"{hashes} Execution Items must occur only once",
                ):
                    module._subsection_lines(
                        body(legacy, "Execution Items", events, True),
                        "Work Log",
                        "Execution Items",
                    )
                found = module._lifecycle_event_rows(
                    task(body(legacy, "Lifecycle Events", events)), registry
                )
                self.assertEqual(
                    [("SPEC-0001", "draft", "in-progress", "#w1-start")],
                    [(e.artifact_id, e.source, e.target, e.evidence) for e in found],
                )
                self.assertEqual(
                    (),
                    module._lifecycle_event_rows(
                        task(body(legacy, "Other", events)), registry
                    ),
                )
                with self.assertRaisesRegex(
                    module.SpecPackageError,
                    f"requires one {hashes} Lifecycle Events",
                ):
                    module._lifecycle_event_rows(
                        task(body(legacy, "Lifecycle Events", events, True)), registry
                    )
                receipts = module._lifecycle_reconciliation_rows(
                    task(
                        body(legacy, "Lifecycle Event Reconciliation", reconciliation)
                    ),
                    registry,
                )
                self.assertEqual(
                    ["#w1-start"], [receipt.evidence for receipt in receipts]
                )
                self.assertEqual(
                    (),
                    module._lifecycle_reconciliation_rows(
                        task(body(legacy, "Other", reconciliation)), registry
                    ),
                )
                with self.assertRaisesRegex(
                    module.SpecPackageError,
                    f"requires one {hashes} Lifecycle Event Reconciliation",
                ):
                    module._lifecycle_reconciliation_rows(
                        task(
                            body(
                                legacy,
                                "Lifecycle Event Reconciliation",
                                reconciliation,
                                True,
                            )
                        ),
                        registry,
                    )
                proof = module._migration_proof(
                    (package(body(legacy, "Contract Migration", migration)),),
                    registry,
                )
                self.assertEqual(revision, proof.source_revision)
                with self.assertRaisesRegex(module.SpecPackageError, "must occur once"):
                    module._migration_proof(
                        (package(body(legacy, "Contract Migration", migration, True)),),
                        registry,
                    )
        # A reader never takes the other form's level, so a level-3 heading in
        # the common form is a sibling of Work Performed, not its subsection.
        misplaced = (
            f"## Execution Log\n### Work Performed\nx\n### Lifecycle Events\n{events}\n"
            "### W1 Start\nStarted.\n"
        )
        self.assertEqual((), module._lifecycle_event_rows(task(misplaced), registry))

    def test_execution_items_probe_accepts_the_legacy_or_common_heading(self) -> None:
        module = _spec_packages_module()
        for text in ("### Execution Items", "x\n#### Execution Items\ny"):
            with self.subTest(text=text):
                self.assertTrue(module._has_execution_items(text))
        for text in (
            "##### Execution Items",
            "## Execution Items",
            "#### Execution Items extra",
            "text #### Execution Items",
            "",
        ):
            with self.subTest(text=text):
                self.assertFalse(module._has_execution_items(text))

    def test_withdrawn_criterion_does_not_exempt_completion(self) -> None:
        module = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(
                stage,
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="completed",
            )
            spec = package / "spec.md"
            spec.write_text(spec.read_text() + "2. Still requires PASS.\n")
            task = package / "01.tasks/tsk-0002-cancelled.md"
            task.write_text(
                re.sub(
                    r"(?m)^\|.*\n?",
                    "",
                    _document_text(
                        "task",
                        "SPEC-0001-TSK-0002",
                        ("SPEC-0001-PLAN-0001",),
                        status="cancelled",
                    ),
                )
            )
            _set_frontmatter_value(
                task,
                "cancellation",
                {
                    "reason": "Withdrawn",
                    "approved_by": "@owner",
                    "approved_at": "2026-09-28",
                    "criteria": [{"criterion": 2, "withdrawn": "No longer requested"}],
                },
            )
            with self.assertRaisesRegex(module.SpecPackageError, "cover every"):
                module.load_spec_packages(stage)

    def test_completed_package_allows_cancelled_task_without_receipt(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(
                stage,
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="completed",
            )
            cancelled = _document_text(
                "task",
                "SPEC-0001-TSK-0002",
                ("SPEC-0001-PLAN-0001",),
                status="cancelled",
            )
            (package / "01.tasks/tsk-0002-cancelled.md").write_text(
                re.sub(r"(?m)^\|.*\n?", "", cancelled)
            )
            _set_frontmatter_value(
                package / "01.tasks/tsk-0002-cancelled.md",
                "cancellation",
                {
                    "reason": "No assigned criteria",
                    "approved_by": "@owner",
                    "approved_at": "2026-09-28",
                    "criteria": [],
                },
            )
            self.assertEqual(2, len(spec_packages.load_spec_packages(stage)[0].tasks))

    def test_completed_package_requires_structural_acceptance_evidence(self) -> None:
        spec_packages = _spec_packages_module()
        rows = "| 1 | W1 | completed | PASS | N/A: local validation only |"
        cases = {
            "missing-criterion": ("spec.md", "2. Another criterion.\n"),
            "uncovered-work": ("plan.md", "2. W2: Additional planned work.\n"),
            "skipped-criterion": (
                "row",
                rows.replace("PASS", "SKIP: runtime unavailable"),
            ),
            "draft-unreceipted-task": ("extra-task", "draft"),
            "commented-task": ("comment", "01.tasks/tsk-0001-implement.md"),
            "commented-spec": ("comment", "spec.md"),
            "commented-plan": ("comment", "plan.md"),
            "unknown-work": ("row", rows.replace("W1", "W9")),
            "unknown-criterion": ("row", rows.replace("| 1 |", "| 9 |")),
            "empty-result": ("row", rows.replace("PASS", "")),
            "empty-owner": ("row", rows.replace("N/A: local validation only", "")),
            "bare-na": ("row", rows.replace("N/A: local validation only", "N/A")),
            "unlinked-owner": (
                "row",
                rows.replace("N/A: local validation only", "some owner"),
            ),
            "fenced-receipt": ("row", "```markdown\n" + rows + "\n```"),
            "quoted-receipt": ("row", "> " + rows),
            "duplicate-receipt": ("row", rows + "\n" + rows),
            "draft-task": ("status", "task"),
            "draft-plan": ("status", "plan"),
        }
        for label, (surface, value) in cases.items():
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(
                    stage,
                    spec_status="completed",
                    plan=True,
                    plan_status="completed",
                    task=True,
                    task_status="completed",
                )
                task = package / "01.tasks/tsk-0001-implement.md"
                if surface == "row":
                    task.write_text(task.read_text().replace(rows, value))
                elif surface == "extra-task":
                    (package / "01.tasks/tsk-0002-follow-up.md").write_text(
                        re.sub(
                            r"(?m)^\|.*\n?",
                            "",
                            _document_text(
                                "task",
                                "SPEC-0001-TSK-0002",
                                ("SPEC-0001-PLAN-0001",),
                                status=value,
                            ),
                        )
                    )
                elif surface == "comment":
                    path = package / value
                    body = path.read_text()
                    prefix, _, content = body.partition("\n# Fixture")
                    path.write_text(prefix + "\n<!--\n# Fixture" + content + "\n-->\n")
                elif surface == "status":
                    path = task if value == "task" else package / "plan.md"
                    path.write_text(
                        path.read_text().replace("status: completed", "status: draft")
                    )
                else:
                    path = package / surface
                    path.write_text(path.read_text() + value)
                with self.assertRaisesRegex(
                    spec_packages.SpecPackageError,
                    "completion|item evidence|Task result|status projection|completed item",
                ):
                    spec_packages.load_spec_packages(stage)

    def test_spec_package_roles_are_frozen_and_exact(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package_path = _write_package(stage, plan=True, task=True)
            contracts = package_path / "02.contracts"
            contracts.mkdir()
            contracts.joinpath("openapi.yaml").write_text(
                "openapi: 3.1.0\ninfo: {title: fixture, version: 1.0.0}\npaths: {}\n",
                encoding="utf-8",
            )
            packages = spec_packages.load_spec_packages(stage)

        self.assertEqual(1, len(packages))
        package = packages[0]
        self.assertEqual("SPEC-0001", package.spec.artifact_id)
        self.assertEqual("SPEC-0001-PLAN-0001", package.plan.artifact_id)
        self.assertEqual("SPEC-0001-TSK-0001", package.tasks[0].artifact_id)
        self.assertEqual(
            ("openapi.yaml",), tuple(path.name for path in package.contracts)
        )
        self.assertTrue(dataclasses.is_dataclass(package))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            package.number = "9999"

    def test_loader_rejects_symlink_non_regular_oversized_non_utf8_and_race(
        self,
    ) -> None:
        spec_packages = _spec_packages_module()
        for mutation in ("symlink", "non-regular", "oversized", "non-utf8"):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(stage)
                target = package / "spec.md"
                if mutation == "symlink":
                    source = stage.parent / "source.md"
                    source.write_text(
                        target.read_text(encoding="utf-8"), encoding="utf-8"
                    )
                    target.unlink()
                    target.symlink_to(source)
                elif mutation == "non-regular":
                    target.unlink()
                    target.mkdir()
                elif mutation == "oversized":
                    target.write_bytes(b"x" * (spec_packages.MAX_SPEC_FILE_BYTES + 1))
                else:
                    target.write_bytes(b"\xff\xfe")
                with self.assertRaises(spec_packages.SpecPackageError):
                    spec_packages.load_spec_packages(stage)

        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(stage)
            target = package / "spec.md"
            registry = spec_packages.load_registry()
            opened = target.stat()
            changed_values = list(opened)
            changed_values[6] += 1
            changed = type(opened)(changed_values)
            with (
                mock.patch.object(
                    spec_packages.os,
                    "fstat",
                    side_effect=(opened, changed),
                ),
                self.assertRaisesRegex(spec_packages.SpecPackageError, "changed"),
            ):
                spec_packages.load_spec_packages(stage, registry=registry)

    def test_directory_parent_swaps_and_final_file_symlink_fail_closed(self) -> None:
        spec_packages = _spec_packages_module()

        for surface in ("stage", "package", "tasks", "contracts"):
            with (
                self.subTest(surface=surface),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = pathlib.Path(directory)
                stage = root / "docs/03.specs"
                package = _write_package(stage, task=surface == "tasks")
                if surface == "contracts":
                    contracts = package / "02.contracts"
                    contracts.mkdir()
                    contracts.joinpath("openapi.yaml").write_text(
                        "openapi: 3.1.0\ninfo: {title: fixture, version: 1.0.0}\npaths: {}\n",
                        encoding="utf-8",
                    )
                target = {
                    "stage": stage,
                    "package": package,
                    "tasks": package / "01.tasks",
                    "contracts": package / "02.contracts",
                }[surface]
                target_call = {"stage": 1, "package": 2, "tasks": 3, "contracts": 3}[
                    surface
                ]
                original_scandir = spec_packages.os.scandir
                calls = 0

                def swap_on_scan(path):
                    nonlocal calls
                    calls += 1
                    if calls == target_call:
                        backup = target.with_name(target.name + ".original")
                        target.rename(backup)
                        target.symlink_to(backup, target_is_directory=True)
                    return original_scandir(path)

                with (
                    mock.patch.object(
                        spec_packages.os,
                        "scandir",
                        side_effect=swap_on_scan,
                    ),
                    self.assertRaisesRegex(
                        spec_packages.SpecPackageError, "changed|symlink"
                    ),
                ):
                    spec_packages.load_spec_packages(stage)

        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(stage)
            spec_path = package / "spec.md"
            original_stat = spec_packages.os.stat
            calls = 0

            def replace_after_open(path, *args, **kwargs):
                nonlocal calls
                if path == "spec.md" and kwargs.get("dir_fd") is not None:
                    calls += 1
                    if calls == 2:
                        saved = package / "saved-spec.md"
                        spec_path.rename(saved)
                        spec_path.symlink_to(saved)
                result = original_stat(path, *args, **kwargs)
                return result

            with (
                mock.patch.object(
                    spec_packages.os,
                    "stat",
                    side_effect=replace_after_open,
                ),
                self.assertRaisesRegex(
                    spec_packages.SpecPackageError, "changed|symlink"
                ),
            ):
                spec_packages.load_spec_packages(stage)

    def test_enumeration_and_aggregate_budgets_fail_before_unbounded_loading(
        self,
    ) -> None:
        spec_packages = _spec_packages_module()
        registry = spec_packages.load_registry()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(stage, plan=True)
            package.joinpath("README.md").write_text("# fixture\n", encoding="utf-8")
            with (
                mock.patch.object(spec_packages, "MAX_PACKAGE_ENTRIES", 2),
                self.assertRaisesRegex(
                    spec_packages.SpecPackageError, "too many entries"
                ),
            ):
                spec_packages.load_spec_packages(stage, registry=registry)

        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            _write_package(stage, number="0001")
            _write_package(stage, number="0002")
            with (
                mock.patch.object(spec_packages, "MAX_TOTAL_ENTRIES", 3),
                self.assertRaisesRegex(
                    spec_packages.SpecPackageError, "aggregate entry"
                ),
            ):
                spec_packages.load_spec_packages(stage, registry=registry)

        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            first = _write_package(stage, number="0001") / "spec.md"
            second = _write_package(stage, number="0002") / "spec.md"
            aggregate_limit = first.stat().st_size + second.stat().st_size - 1
            self.assertGreater(
                aggregate_limit, max(first.stat().st_size, second.stat().st_size)
            )
            with (
                mock.patch.object(
                    spec_packages,
                    "MAX_TOTAL_FILE_BYTES",
                    aggregate_limit,
                ),
                self.assertRaisesRegex(
                    spec_packages.SpecPackageError, "aggregate byte"
                ),
            ):
                spec_packages.load_spec_packages(stage, registry=registry)

    def test_duplicate_and_mismatched_package_identities_fail_closed(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            _write_package(stage, number="0001", slug="one")
            _write_package(stage, number="0001", slug="two")
            with self.assertRaisesRegex(spec_packages.SpecPackageError, "duplicate"):
                spec_packages.load_spec_packages(stage)

        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            _write_package(stage, number="0002", spec_id="SPEC-0001")
            with self.assertRaisesRegex(spec_packages.SpecPackageError, "SPEC-0002"):
                spec_packages.load_spec_packages(stage)

    def test_forbidden_design_tests_and_singular_task_roles_fail_closed(self) -> None:
        spec_packages = _spec_packages_module()
        for role in ("design.md", "tests.md", "task.md"):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as directory:
                stage = pathlib.Path(directory) / "docs/03.specs"
                package = _write_package(stage)
                package.joinpath(role).write_text("# forbidden\n", encoding="utf-8")
                with self.assertRaisesRegex(spec_packages.SpecPackageError, role):
                    spec_packages.load_spec_packages(stage)

    def test_invalid_task_naming_and_ownership_fail_closed(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(stage)
            tasks = package / "01.tasks"
            tasks.mkdir()
            tasks.joinpath("task-0001.md").write_text(
                _document_text("task", "SPEC-0001-TSK-0001", ("SPEC-0001",)),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(spec_packages.SpecPackageError, "task.*path"):
                spec_packages.load_spec_packages(stage)

        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(stage, task=True)
            task = package / "01.tasks/tsk-0001-implement.md"
            task.write_text(
                _document_text("task", "SPEC-0002-TSK-0001", ("SPEC-0001",)),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                spec_packages.SpecPackageError, "SPEC-0001-TSK-0001"
            ):
                spec_packages.load_spec_packages(stage)

    def test_dangling_plan_and_task_parents_fail_closed(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(stage, plan=True)
            package.joinpath("plan.md").write_text(
                _document_text("plan", "SPEC-0001-PLAN-0001", ("SPEC-9999",)),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(spec_packages.SpecPackageError, "plan.*parent"):
                spec_packages.load_spec_packages(stage)

        for parents in (
            ("SPEC-0001", "SPEC-0001-PLAN-0001"),
            ("SPEC-0001", "SPEC-0001-TSK-9999"),
        ):
            with (
                self.subTest(parents=parents),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                _write_package(stage, task=True, task_parent_ids=parents)
                with self.assertRaisesRegex(spec_packages.SpecPackageError, "parent"):
                    spec_packages.load_spec_packages(stage)

    def test_current_execution_states_require_consistent_parents(self) -> None:
        spec_packages = _spec_packages_module()
        cases = (
            ("approved", "in-progress", "ready", "share one status"),
            ("completed", "in-progress", "in-progress", "share one status"),
            ("in-progress", "completed", "blocked", "share one status"),
            ("completed", "in-progress", "completed", "share one status"),
        )
        for spec_status, plan_status, task_status, message in cases:
            with (
                self.subTest(message=message),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                _write_package(
                    stage,
                    spec_status=spec_status,
                    plan=True,
                    plan_status=plan_status,
                    task=True,
                    task_status=task_status,
                )
                with self.assertRaisesRegex(spec_packages.SpecPackageError, message):
                    spec_packages.load_spec_packages(stage)

        for spec_status, plan_status, task_status in (
            ("approved", "approved", "ready"),
            ("in-progress", "in-progress", "in-progress"),
            ("blocked", "blocked", "blocked"),
        ):
            with (
                self.subTest(states=(spec_status, plan_status, task_status)),
                tempfile.TemporaryDirectory() as directory,
            ):
                stage = pathlib.Path(directory) / "docs/03.specs"
                _write_package(
                    stage,
                    spec_status=spec_status,
                    plan=True,
                    plan_status=plan_status,
                    task=True,
                    task_status=task_status,
                )
                self.assertEqual(1, len(spec_packages.load_spec_packages(stage)))

    def test_recorded_terminal_retirement_needs_no_recovery_ledger(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            before_stage = root / "before/docs/03.specs"
            after_stage = root / "after/docs/03.specs"
            _write_package(
                before_stage,
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="completed",
            )
            _write_package(before_stage, number="0002", slug="keeper")
            _write_package(after_stage, number="0002", slug="keeper")
            self.assertEqual(
                (),
                spec_packages.validate_spec_package_lifecycle(
                    spec_packages.load_spec_packages(before_stage),
                    spec_packages.load_spec_packages(
                        after_stage,
                        _current_contracts=False,
                        _completion_evidence=False,
                    ),
                    retired_paths=frozenset(
                        {pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md")}
                    ),
                ),
            )

    def test_unrecorded_retirement_fails_closed_whatever_the_status(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            before_stage = root / "before/docs/03.specs"
            after_stage = root / "after/docs/03.specs"
            _write_package(before_stage, plan=True, task=True)
            _write_package(after_stage, number="0002", slug="keeper")
            _write_package(before_stage, number="0002", slug="keeper")
            self.assertEqual(
                {("package-retirement-unrecorded", "docs/03.specs/0001-example")},
                {
                    (finding.code, finding.path)
                    for finding in spec_packages.validate_spec_package_lifecycle(
                        spec_packages.load_spec_packages(before_stage),
                        spec_packages.load_spec_packages(after_stage),
                    )
                },
            )

    def test_retained_package_keeps_non_terminal_execution_evidence(self) -> None:
        spec_packages = _spec_packages_module()
        for plan_status, task_status, removed in (
            ("in-progress", "in-progress", "docs/03.specs/0001-example/plan.md"),
            (
                "in-progress",
                "in-progress",
                "docs/03.specs/0001-example/01.tasks/tsk-0001-implement.md",
            ),
        ):
            with (
                self.subTest(removed=removed),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = pathlib.Path(directory)
                before_stage = root / "before/docs/03.specs"
                after_stage = root / "after/docs/03.specs"
                _write_package(
                    before_stage,
                    plan=True,
                    plan_status=plan_status,
                    task=True,
                    task_status=task_status,
                )
                _write_package(
                    after_stage,
                    plan=removed.endswith("tsk-0001-implement.md"),
                    task=removed.endswith("plan.md"),
                )
                findings = spec_packages.validate_spec_package_lifecycle(
                    spec_packages.load_spec_packages(before_stage),
                    spec_packages.load_spec_packages(
                        after_stage,
                        _current_contracts=False,
                        _completion_evidence=False,
                    ),
                )
                self.assertEqual(
                    {("execution-evidence-deletion-forbidden", removed)},
                    {(finding.code, finding.path) for finding in findings},
                )

    def test_retained_completed_package_keeps_execution_evidence(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            before_stage = root / "before/docs/03.specs"
            after_stage = root / "after/docs/03.specs"
            _write_package(
                before_stage,
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="completed",
            )
            _write_package(after_stage, spec_status="completed")
            spec_packages.load_spec_packages(before_stage)
            with self.assertRaisesRegex(spec_packages.SpecPackageError, "completion"):
                spec_packages.load_spec_packages(after_stage)

    def test_open_time_identity_ignores_benign_parent_churn(self) -> None:
        """Another process writing to a traversed parent is not a swap."""

        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            before = os.stat(root)
            (root / "sibling").mkdir()
            after = os.stat(root)
            # This is what /tmp does continuously on a shared machine: the
            # directory's link count and mtime move while the directory itself
            # is untouched.
            self.assertNotEqual(
                spec_packages._directory_snapshot(before),
                spec_packages._directory_snapshot(after),
            )
            # Identity is what a symlink swap cannot forge, and it is the only
            # thing the stat-then-open check is entitled to require. An
            # attacker can match mtime with utimensat; nobody can match st_ino.
            self.assertEqual(
                spec_packages._path_identity(before),
                spec_packages._path_identity(after),
            )

    def test_open_time_identity_still_separates_distinct_directories(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / "one").mkdir()
            (root / "two").mkdir()
            self.assertNotEqual(
                spec_packages._path_identity(os.stat(root / "one")),
                spec_packages._path_identity(os.stat(root / "two")),
            )

    def test_whole_package_retirement_requires_a_tombstone(self) -> None:
        """Stage 00 retires a package with a Tombstone, not by silent deletion."""

        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            before_stage = root / "before/docs/03.specs"
            after_stage = root / "after/docs/03.specs"
            _write_package(
                before_stage,
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="completed",
            )
            _write_package(before_stage, number="0002", slug="keeper")
            _write_package(after_stage, number="0002", slug="keeper")
            before = spec_packages.load_spec_packages(before_stage)
            after = spec_packages.load_spec_packages(after_stage)
            self.assertEqual(
                {("package-retirement-unrecorded", "docs/03.specs/0001-example")},
                {
                    (finding.code, finding.path)
                    for finding in spec_packages.validate_spec_package_lifecycle(
                        before, after
                    )
                },
            )
            self.assertEqual(
                (),
                spec_packages.validate_spec_package_lifecycle(
                    before,
                    after,
                    retired_paths=frozenset(
                        {pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md")}
                    ),
                ),
            )

    def test_only_a_reserved_number_records_a_package_removal(self) -> None:
        """A completed package that leaves Stage 03 needs its number reserved."""

        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            before_stage = root / "before/docs/03.specs"
            after_stage = root / "after/docs/03.specs"
            _write_package(
                before_stage,
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="completed",
            )
            after_stage.mkdir(parents=True, exist_ok=True)
            before = spec_packages.load_spec_packages(before_stage)
            after = spec_packages.load_spec_packages(after_stage)
            retired = frozenset(
                {pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md")}
            )
            self.assertEqual(
                (),
                spec_packages.validate_spec_package_lifecycle(
                    before, after, retired_paths=retired
                ),
            )
            self.assertEqual(
                {("package-retirement-unrecorded", "docs/03.specs/0001-example")},
                {
                    (finding.code, finding.path)
                    for finding in spec_packages.validate_spec_package_lifecycle(
                        before, after
                    )
                },
            )

    def test_lifecycle_validator_accepts_injected_retirements(self) -> None:
        spec_packages = _spec_packages_module()
        signature = inspect.signature(spec_packages.validate_spec_package_lifecycle)
        # The reserved removal set is a caller-injected fact in the public API.
        self.assertEqual(
            ["previous", "current", "retired_paths", "registry"],
            list(signature.parameters),
        )

    def test_an_archive_copy_does_not_record_an_unreserved_removal(self) -> None:
        """A terminal copy under Stage 98 is not a substitute for a reserved number."""

        import json

        from scripts.lib.document_governance.registry import DEFAULT_REGISTRY

        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            subprocess.run(("git", "init", "--quiet"), cwd=root, check=True)
            raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
            raw["identity_spaces"]["spec"]["reserved_history"] = []
            registry_path = root / "docs/99.templates/registry.json"
            registry_path.parent.mkdir(parents=True)
            registry_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
            stage = root / "docs/03.specs"
            package = _write_package(
                stage,
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="completed",
            )
            subprocess.run(("git", "add", "-A"), cwd=root, check=True)
            subprocess.run(
                (
                    "git",
                    "-c",
                    "user.name=Spec Fixture",
                    "-c",
                    "user.email=spec@example.invalid",
                    "commit",
                    "-qm",
                    "baseline",
                ),
                cwd=root,
                check=True,
            )
            copy = root / "docs/98.archive/superseded/03.specs" / package.name
            copy.parent.mkdir(parents=True)
            shutil.copytree(package, copy)
            shutil.rmtree(package)
            findings = spec_packages.validate_repository_spec_package_lifecycle(
                root,
                spec_packages.load_spec_packages(stage),
                base_ref="HEAD",
            )
            self.assertIn(
                "package-retirement-unrecorded",
                {finding.code for finding in findings},
            )

    def test_public_repository_validator_enforces_snapshot_lifecycle(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            subprocess.run(("git", "init", "--quiet"), cwd=root, check=True)
            stage = root / "docs/03.specs"
            _write_package(stage, plan=True)
            subprocess.run(["git", "add", "-A"], cwd=root, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Spec Fixture",
                    "-c",
                    "user.email=spec@example.invalid",
                    "commit",
                    "-qm",
                    "baseline",
                ],
                cwd=root,
                check=True,
            )
            stage.joinpath("0001-example/plan.md").unlink()
            findings = spec_packages.validate_repository_spec_package_lifecycle(
                root,
                spec_packages.load_spec_packages(stage),
                base_ref="HEAD",
            )
            self.assertEqual(
                {"execution-evidence-deletion-forbidden"},
                {finding.code for finding in findings},
            )

    def test_a_branch_integration_receipt_grants_no_removal(self) -> None:
        """The handoff is gone: a receipt never stands in for a reserved number."""

        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            stage, commit, _ = _branch_handoff_fixture(root)
            findings = spec_packages.validate_repository_spec_package_lifecycle(
                root,
                spec_packages.load_spec_packages(stage),
                base_ref=commit,
            )
            codes = {finding.code for finding in findings}
            self.assertIn("package-retirement-unrecorded", codes)
            self.assertFalse(
                any(code.startswith("branch-integration-receipt") for code in codes)
            )

    def _retirement_fixture(self, root: pathlib.Path, mutate=None):
        """Write the repository Registry, optionally mutated, under `root`."""

        import json
        import types

        from scripts.lib.document_governance.registry import DEFAULT_REGISTRY

        raw = json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))
        # The spec space issues no number: issue SPEC-0001 and SPEC-0002
        # (retired) and SPEC-0003 (live) so the fixture has both kinds.
        raw["identity_spaces"]["spec"].update(
            high_water=3, next_number=4, reserved_history=[1, 2]
        )
        if mutate is not None:
            mutate(raw)
        path = root / "docs/99.templates/registry.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
        space = raw["identity_spaces"]["spec"]
        reserved = space["reserved_history"][0]
        free = max(
            n
            for n in range(1, space["high_water"] + 1)
            if n not in space["reserved_history"]
        )

        def package(number: int):
            spec = pathlib.PurePosixPath(f"docs/03.specs/{number:04d}-x/spec.md")
            return types.SimpleNamespace(
                number=f"{number:04d}", spec=types.SimpleNamespace(path=spec)
            )

        return path, (package(reserved), package(free))

    def test_a_removal_is_recorded_only_by_a_reserved_spec_number(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            _, previous = self._retirement_fixture(root)
            self.assertEqual(
                frozenset({previous[0].spec.path}),
                spec_packages._recorded_retirements(root, previous),
            )

    def test_a_root_without_its_own_valid_registry_grants_no_retirement(self) -> None:
        """No Registry, a symlinked one, or an unreadable one: no exemption."""

        spec_packages = _spec_packages_module()
        for case in ("missing", "symlink", "directory"):
            with (
                self.subTest(case=case),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = pathlib.Path(directory)
                path, previous = self._retirement_fixture(root)
                if case == "missing":
                    path.unlink()
                elif case == "symlink":
                    real = root / "real-registry.json"
                    path.rename(real)
                    path.symlink_to(real)
                else:
                    path.unlink()
                    path.mkdir()
                self.assertEqual(
                    frozenset(), spec_packages._recorded_retirements(root, previous)
                )

    def test_a_malformed_reserved_history_grants_no_retirement(self) -> None:
        from scripts.lib.document_governance.registry import validate_registry

        spec_packages = _spec_packages_module()

        def unsorted(raw):
            raw["identity_spaces"]["spec"]["reserved_history"].reverse()

        def out_of_range(raw):
            space = raw["identity_spaces"]["spec"]
            space["reserved_history"].append(space["high_water"] + 1)

        def not_an_integer(raw):
            raw["identity_spaces"]["spec"]["reserved_history"].append("0001")

        for mutate in (unsorted, out_of_range, not_an_integer):
            with (
                self.subTest(case=mutate.__name__),
                tempfile.TemporaryDirectory() as directory,
            ):
                import json

                root = pathlib.Path(directory)
                path, previous = self._retirement_fixture(root, mutate)
                self.assertTrue(
                    validate_registry(json.loads(path.read_text(encoding="utf-8")))
                )
                self.assertEqual(
                    frozenset(), spec_packages._recorded_retirements(root, previous)
                )

    def test_a_number_reserved_in_another_space_does_not_retire_a_spec(self) -> None:
        spec_packages = _spec_packages_module()
        moved: list[int] = []

        def move_to_adr(raw):  # the product ADR space
            spec = raw["identity_spaces"]["spec"]
            number = spec["reserved_history"].pop(0)
            moved.append(number)
            adr = raw["identity_spaces"]["product-adr"]
            if number <= adr["high_water"] and number not in adr["reserved_history"]:
                adr["reserved_history"] = sorted([*adr["reserved_history"], number])

        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            _, (_, free) = self._retirement_fixture(root, move_to_adr)
            import types

            spec = pathlib.PurePosixPath(f"docs/03.specs/{moved[0]:04d}-x/spec.md")
            only_adr = types.SimpleNamespace(
                number=f"{moved[0]:04d}", spec=types.SimpleNamespace(path=spec)
            )
            self.assertEqual(
                frozenset(),
                spec_packages._recorded_retirements(root, (only_adr, free)),
            )

    def test_a_cutover_retires_only_closed_packages_without_open_work(self) -> None:
        """C11: a package of the closed namespace leaves only when no member is
        still open; a new or unfinished package is never exempted."""

        import json
        import types

        spec_packages = _spec_packages_module()

        def git(root, *arguments):
            return subprocess.run(
                ["git", *arguments], cwd=root, check=True, text=True,
                capture_output=True,
            ).stdout.strip()  # fmt: skip

        def done(profile):
            return sorted(spec_packages.disposition_entry_statuses(profile))[0]

        def package(number, task_status):
            base = pathlib.PurePosixPath(f"docs/03.specs/{number:04d}-x")
            member = types.SimpleNamespace
            return types.SimpleNamespace(
                number=f"{number:04d}",
                spec=member(path=base / "spec.md", profile_id="spec", status=done("spec")),
                plan=member(path=base / "plan.md", profile_id="plan", status=done("plan")),
                tasks=(
                    member(
                        path=base / "01.tasks/tsk-0001-x.md",
                        profile_id="task", status=task_status,
                    ),
                ),
            )  # fmt: skip

        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            git(root, "init", "-q")
            git(root, "config", "user.name", "Registry Test")
            git(root, "config", "user.email", "registry@example.invalid")
            for number in (274, 276):
                path = root / f"docs/03.specs/{number:04d}-x/spec.md"
                path.parent.mkdir(parents=True)
                path.write_text("closed namespace\n", encoding="utf-8")
            git(root, "add", ".")
            git(root, "commit", "-qm", "closed namespace")
            closed = git(root, "rev-parse", "HEAD")
            registry = root / "docs/99.templates/registry.json"
            registry.parent.mkdir(parents=True)
            registry.write_text(
                json.dumps({"identity_namespaces": {"predecessor_commit": closed}}),
                encoding="utf-8",
            )
            finished, open_work, new = (
                package(276, done("task")),
                package(274, "in-progress"),
                package(1, done("task")),
            )
            self.assertNotIn(
                "in-progress", spec_packages.disposition_entry_statuses("task")
            )
            self.assertEqual(
                frozenset({finished.spec.path}),
                spec_packages._recorded_retirements(root, (finished, open_work, new)),
            )

    def test_bounded_git_streams_both_pipes_and_reaps_on_failure(self) -> None:
        spec_packages = _spec_packages_module()
        real_popen = subprocess.Popen

        def invoke(
            script: str, *, byte_limit: int, timeout: float = 1.0
        ) -> tuple[bytes, list]:
            processes = []

            def spawn(_command, **kwargs):
                process = real_popen([sys.executable, "-c", script], **kwargs)
                processes.append(process)
                return process

            with (
                mock.patch.object(spec_packages.subprocess, "Popen", side_effect=spawn),
                mock.patch.object(
                    spec_packages,
                    "GIT_COMMAND_TIMEOUT_SECONDS",
                    timeout,
                ),
            ):
                result = spec_packages._bounded_git(
                    ROOT,
                    "fixture",
                    byte_limit=byte_limit,
                )
            return result, processes

        exact, exact_processes = invoke(
            "import sys; sys.stdout.buffer.write(b'x' * 64); sys.stdout.flush()",
            byte_limit=64,
        )
        self.assertEqual(b"x" * 64, exact)
        self.assertIsNotNone(exact_processes[0].poll())

        for stream in ("stdout", "stderr"):
            with self.subTest(stream=stream):
                processes = []

                def spawn(_command, **kwargs):
                    script = (
                        "import sys; "
                        f"sys.{stream}.buffer.write(b'x' * 65); "
                        f"sys.{stream}.flush()"
                    )
                    process = real_popen([sys.executable, "-c", script], **kwargs)
                    processes.append(process)
                    return process

                with (
                    mock.patch.object(
                        spec_packages.subprocess,
                        "Popen",
                        side_effect=spawn,
                    ),
                    mock.patch.object(
                        spec_packages,
                        "GIT_COMMAND_TIMEOUT_SECONDS",
                        1.0,
                    ),
                    self.assertRaisesRegex(
                        spec_packages.SpecPackageError, "byte budget"
                    ),
                ):
                    spec_packages._bounded_git(ROOT, "fixture", byte_limit=64)
                self.assertIsNotNone(processes[0].poll())

        timed_processes = []

        def spawn_timeout(_command, **kwargs):
            process = real_popen(
                [sys.executable, "-c", "import time; time.sleep(10)"],
                **kwargs,
            )
            timed_processes.append(process)
            return process

        started = time.monotonic()
        with (
            mock.patch.object(
                spec_packages.subprocess,
                "Popen",
                side_effect=spawn_timeout,
            ),
            mock.patch.object(
                spec_packages,
                "GIT_COMMAND_TIMEOUT_SECONDS",
                0.05,
            ),
            self.assertRaisesRegex(spec_packages.SpecPackageError, "deadline"),
        ):
            spec_packages._bounded_git(ROOT, "fixture", byte_limit=64)
        self.assertLess(time.monotonic() - started, 2.0)
        self.assertIsNotNone(timed_processes[0].poll())

    def test_base_snapshot_rejects_file_at_limit_plus_one(self) -> None:
        spec_packages = _spec_packages_module()
        commit = b"a" * 40 + b"\n"
        tree = b"100644 blob " + b"b" * 40 + b"\tdocs/03.specs/0001-example/spec.md\0"
        body = _document_text("spec", "SPEC-0001", ("REQ-0001",)).encode("utf-8")
        exact = body + b"\n" * (spec_packages.MAX_SPEC_FILE_BYTES - len(body))
        with mock.patch.object(
            spec_packages,
            "_bounded_git",
            side_effect=(commit, tree, exact),
        ):
            packages = spec_packages._load_base_spec_packages(
                ROOT,
                base_ref="HEAD",
            )
        self.assertEqual(1, len(packages))

        with (
            mock.patch.object(
                spec_packages,
                "_bounded_git",
                side_effect=(commit, tree, exact + b"\n"),
            ),
            self.assertRaisesRegex(spec_packages.SpecPackageError, "byte limit"),
        ):
            spec_packages._load_base_spec_packages(
                ROOT,
                base_ref="HEAD",
            )

    def test_restored_stage04_fails_closed(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            stage = root / "docs/03.specs"
            _write_package(stage)
            root.joinpath("docs/04.execution").mkdir()
            with self.assertRaisesRegex(spec_packages.SpecPackageError, "Stage 04"):
                spec_packages.load_spec_packages(stage)

    def test_historical_type_source_rejects_untrusted_provenance(self) -> None:
        _require_real_history()
        spec_packages = _spec_packages_module()
        registry = load_current_registry()
        proof = spec_packages._MigrationProof(
            GENERATION_4_SOURCE, pathlib.PurePosixPath("docs/03.specs/fixture/task.md")
        )
        with (
            mock.patch.object(spec_packages, "_migration_proof", return_value=proof),
            mock.patch.object(
                spec_packages,
                "load_registry_document_at_revision",
                side_effect=spec_packages.RegistryError("missing source"),
            ),
            self.assertRaisesRegex(spec_packages.SpecPackageError, "missing source"),
        ):
            spec_packages.resolve_contract_migration_source(ROOT, (), registry)
        for stage, message in (
            ("registry", "migration source Registry is invalid"),
            ("ancestor", "not a current ancestor"),
            ("integration", "requires one main integration"),
        ):
            with (
                self.subTest(stage=stage),
                mock.patch.object(
                    spec_packages, "_migration_proof", return_value=proof
                ),
                mock.patch.object(
                    spec_packages, "load_registry_document_at_revision", return_value={}
                ),
                mock.patch.object(
                    spec_packages,
                    "_validate_source_registry",
                    side_effect=(
                        spec_packages.SpecPackageError(message)
                        if stage == "registry"
                        else None
                    ),
                ),
                mock.patch.object(
                    spec_packages,
                    "_bounded_git",
                    return_value=(
                        ("f" * 40 if stage == "ancestor" else GENERATION_4_SOURCE)
                        + "\n"
                    ).encode(),
                ),
                mock.patch.object(
                    spec_packages,
                    "_generation_integration",
                    side_effect=(
                        spec_packages.SpecPackageError(message)
                        if stage == "integration"
                        else None
                    ),
                ),
                self.assertRaisesRegex(spec_packages.SpecPackageError, message),
            ):
                spec_packages.resolve_contract_migration_source(ROOT, (), registry)

    def test_same_generation_alias_source_preserves_lifecycle_baseline(self) -> None:
        _require_real_history()
        spec_packages = _spec_packages_module()
        registry, packages = _generation_5_snapshot(spec_packages)
        with _mainline_history_root() as history_root:
            lifecycle = (
                spec_packages.validate_repository_spec_package_lifecycle_details(
                    history_root, packages, registry=registry
                )
            )
            after = spec_packages.validate_repository_spec_package_lifecycle_details(
                history_root, packages, registry=registry
            )
        self.assertIsNone(lifecycle.generation_source)
        self.assertEqual(frozenset(), lifecycle.actual_normalizations)
        revision = spec_packages.resolve_contract_migration_source(
            ROOT, packages, registry
        )
        self.assertEqual(GENERATION_4_SOURCE, revision)
        self.assertEqual(lifecycle, after)
        proof_task = next(
            task
            for package in packages
            for task in package.tasks
            if GENERATION_4_SOURCE in task.body
            and "### Contract Migration" in task.body
        )
        for body, message in (
            (
                proof_task.body.split("### Contract Migration", 1)[0],
                "migration requires one proof",
            ),
            (
                proof_task.body.replace(GENERATION_4_SOURCE, "not-a-full-object-id"),
                "full object ID",
            ),
        ):
            changed_task = dataclasses.replace(proof_task, body=body)
            changed_packages = tuple(
                dataclasses.replace(
                    package,
                    tasks=tuple(
                        changed_task if task.path == changed_task.path else task
                        for task in package.tasks
                    ),
                )
                for package in packages
            )
            with (
                self.subTest(proof_error=message),
                self.assertRaisesRegex(spec_packages.SpecPackageError, message),
            ):
                spec_packages.resolve_contract_migration_source(
                    ROOT, changed_packages, registry
                )

    def test_generation_6_tree_supplies_retired_migration_proofs(self) -> None:
        # Exercises the history walk, which a parentless root replaces.
        _require_real_history()
        spec_packages = _spec_packages_module()
        retired = ("0209", "0231")
        self.assertFalse(
            [
                path
                for path in (ROOT / "docs/03.specs").iterdir()
                if path.name[:4] in retired
            ]
        )
        with mock.patch.object(
            spec_packages, "_migration_proof", wraps=spec_packages._migration_proof
        ) as proof:
            current = spec_packages.load_spec_packages(
                ROOT / "docs/03.specs", registry=load_current_registry()
            )
        self.assertFalse([package for package in current if package.number in retired])
        hosts = {
            call.kwargs["target_generation"]: {
                package.number for package in call.args[0]
            }
            for call in proof.call_args_list
        }
        self.assertEqual({5, 6}, set(hosts))
        for numbers in hosts.values():
            self.assertTrue(set(retired) <= numbers)

    def test_missing_migration_proof_package_fails_closed(self) -> None:
        _require_real_history()
        spec_packages = _spec_packages_module()
        original = spec_packages._load_base_spec_packages

        def without_proof(root, *, base_ref, context=None):
            packages = original(root, base_ref=base_ref, context=context)
            if base_ref != GENERATION_6_SOURCE:
                return packages
            return tuple(package for package in packages if package.number != "0209")

        with (
            mock.patch.object(
                spec_packages, "_load_base_spec_packages", side_effect=without_proof
            ),
            self.assertRaisesRegex(
                spec_packages.SpecPackageError, "migration requires one proof"
            ),
        ):
            spec_packages.load_spec_packages(
                ROOT / "docs/03.specs", registry=load_current_registry()
            )

    def test_missing_generation_6_revision_fails_closed(self) -> None:
        # Exercises the history walk, which a parentless root replaces.
        _require_real_history()
        spec_packages = _spec_packages_module()
        with (
            mock.patch.object(
                spec_packages,
                "previous_generation_revision",
                return_value="0" * 40,
            ),
            self.assertRaises(Exception) as raised,
        ):
            spec_packages.load_spec_packages(
                ROOT / "docs/03.specs", registry=load_current_registry()
            )
        self.assertIsInstance(
            raised.exception, (spec_packages.SpecPackageError, RegistryError)
        )

    def test_current_repository_spec_packages_cover_spec_directories(self) -> None:
        _require_real_history()
        spec_packages = _spec_packages_module()
        current = spec_packages.load_spec_packages(
            ROOT / "docs/03.specs", registry=load_current_registry()
        )
        registry, packages = _generation_5_snapshot(spec_packages)
        expected_paths = {
            path
            for path in (ROOT / "docs/03.specs").iterdir()
            if path.is_dir() and (path / "spec.md").is_file()
        }
        self.assertEqual(expected_paths, {package.path for package in current})
        self.assertTrue(
            all(not package.path.name.startswith("spec-") for package in current)
        )
        self.assertFalse((ROOT / "docs/04.execution").exists())
        self.assertFalse(tuple((ROOT / "docs/03.specs").glob("*/design.md")))
        self.assertFalse(tuple((ROOT / "docs/03.specs").glob("*/tests.md")))
        self.assertFalse(tuple((ROOT / "docs/03.specs").glob("*/task.md")))
        self.assertFalse((ROOT / "DESIGN.md").exists())
        with _mainline_history_root() as history_root:
            lifecycle = (
                spec_packages.validate_repository_spec_package_lifecycle_details(
                    history_root,
                    packages,
                    base_ref=INTEGRATION_BASE,
                    registry=registry,
                )
            )
        self.assertEqual((), lifecycle.findings)
        self.assertEqual(GENERATION_4_SOURCE, lifecycle.generation_source)
        self.assertEqual(frozenset(), lifecycle.actual_normalizations)
        self.assertTrue(
            {
                (
                    "docs/03.specs/0204-service-integration-security-and-operations/spec.md",
                    "blocked",
                    "in-progress",
                ),
                (
                    "docs/03.specs/0204-service-integration-security-and-operations/plan.md",
                    "blocked",
                    "in-progress",
                ),
            }.issubset(lifecycle.actual_transitions)
        )
        generation_3 = spec_packages.load_registry_document_at_revision(
            GENERATION_3_SOURCE, root=ROOT
        )
        generation_4 = spec_packages.load_registry_document_at_revision(
            GENERATION_4_SOURCE, root=ROOT
        )
        self.assertNotIn("lifecycle_generation", generation_3["common"])
        self.assertEqual(4, generation_4["common"]["lifecycle_generation"])
        self.assertEqual(5, registry.common["lifecycle_generation"])

        proof_task = next(
            task
            for package in packages
            for task in package.tasks
            if lifecycle.generation_source in task.body
        )
        missing = dataclasses.replace(
            proof_task,
            body=proof_task.body.split("### Contract Migration", 1)[0],
        )
        altered_packages = tuple(
            dataclasses.replace(
                package,
                tasks=tuple(
                    missing if task.path == missing.path else task
                    for task in package.tasks
                ),
            )
            for package in packages
        )
        with self.assertRaisesRegex(
            spec_packages.SpecPackageError, "migration requires one proof"
        ):
            spec_packages._migration_proof(
                altered_packages,
                registry,
                root=ROOT,
                target_generation=5,
            )

        malformed_task = dataclasses.replace(
            proof_task,
            body=proof_task.body.replace(
                lifecycle.generation_source or "missing-source",
                "not-a-full-object-id",
            ),
        )
        malformed_packages = tuple(
            dataclasses.replace(
                package,
                tasks=tuple(
                    malformed_task if task.path == malformed_task.path else task
                    for task in package.tasks
                ),
            )
            for package in packages
        )
        with self.assertRaisesRegex(spec_packages.SpecPackageError, "full object ID"):
            spec_packages._migration_proof(
                malformed_packages,
                registry,
                root=ROOT,
                target_generation=5,
            )

        source_registry = json.loads(
            json.dumps(
                spec_packages.load_registry_document_at_revision(
                    lifecycle.generation_source,
                    root=ROOT,
                )
            )
        )
        source_registry["common"]["lifecycle_generation"] = 5
        with self.assertRaisesRegex(
            spec_packages.SpecPackageError,
            "migration source Registry is invalid",
        ):
            spec_packages._validate_source_registry(
                source_registry,
                target_generation=5,
            )

        real_bounded_git = spec_packages._bounded_git

        def nonancestor(root, *arguments, byte_limit):
            if arguments and arguments[0] == "merge-base":
                return ("f" * 40 + "\n").encode()
            return real_bounded_git(root, *arguments, byte_limit=byte_limit)

        with (
            mock.patch.object(spec_packages, "_bounded_git", side_effect=nonancestor),
            self.assertRaisesRegex(
                spec_packages.SpecPackageError, "not a current ancestor"
            ),
        ):
            spec_packages.validate_repository_spec_package_lifecycle_details(
                ROOT,
                packages,
                base_ref=INTEGRATION_BASE,
                registry=registry,
            )

        source = spec_packages._load_base_spec_packages(
            ROOT, base_ref=lifecycle.generation_source
        )
        completed_package = next(
            package
            for package in packages
            if any(task.status == "completed" for task in package.tasks)
        )
        completed_task = next(
            task for task in completed_package.tasks if task.status == "completed"
        )
        changed_task = dataclasses.replace(
            completed_task,
            body=completed_task.body + "\nChanged terminal body.\n",
            source_text=completed_task.source_text + "\nChanged terminal body.\n",
        )
        changed_packages = tuple(
            dataclasses.replace(
                package,
                tasks=tuple(
                    changed_task if task.path == changed_task.path else task
                    for task in package.tasks
                ),
            )
            if package.path == completed_package.path
            else package
            for package in packages
        )
        with self.assertRaisesRegex(spec_packages.SpecPackageError, "body or identity"):
            spec_packages._validate_terminal_task_migration(source, changed_packages)

    def test_postcutover_v4_baseline_needs_no_migration_proof(self) -> None:
        spec_packages = _spec_packages_module()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            stage = root / "docs/03.specs"
            _write_package(stage, plan=True, task=True)
            terminal_package = _write_package(
                stage,
                number="0002",
                slug="terminal",
                spec_status="completed",
                plan=True,
                plan_status="completed",
                task=True,
                task_status="completed",
            )
            subprocess.run(("git", "init", "--quiet"), cwd=root, check=True)
            subprocess.run(("git", "add", "-A"), cwd=root, check=True)
            subprocess.run(
                (
                    "git",
                    "-c",
                    "user.name=Spec Fixture",
                    "-c",
                    "user.email=spec@example.invalid",
                    "commit",
                    "-qm",
                    "v4 baseline",
                ),
                cwd=root,
                check=True,
            )
            registry = _generation_4_registry()
            current = spec_packages.load_spec_packages(stage, registry=registry)
            result = spec_packages.validate_repository_spec_package_lifecycle_details(
                root,
                current,
                base_ref="HEAD",
                registry=registry,
            )
            self.assertEqual((), result.findings)
            self.assertIsNone(result.generation_source)
            self.assertEqual(frozenset(), result.actual_normalizations)

            terminal_task = terminal_package / "01.tasks/tsk-0001-implement.md"
            terminal_task.write_text(
                terminal_task.read_text(encoding="utf-8") + "\nChanged body.\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                spec_packages.SpecPackageError, "body or identity"
            ):
                spec_packages.validate_repository_spec_package_lifecycle_details(
                    root,
                    spec_packages.load_spec_packages(stage, registry=registry),
                    base_ref="HEAD",
                    registry=registry,
                )

    def test_cross_generation_completion_composes_migration_and_v4_events(
        self,
    ) -> None:
        spec_packages = _spec_packages_module()
        registry = _generation_4_registry()
        spec_path = pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md")
        plan_path = pathlib.PurePosixPath("docs/03.specs/0001-example/plan.md")
        task_path = pathlib.PurePosixPath(
            "docs/03.specs/0001-example/01.tasks/tsk-0001-implement.md"
        )
        prefix = (
            ("SPEC-0001", "draft", "review", "#spec-review"),
            ("SPEC-0001", "review", "approved", "#spec-approved"),
            ("SPEC-0001", "approved", "active", "#spec-active"),
            ("SPEC-0001-PLAN-0001", "draft", "approved", "#plan-approved"),
            ("SPEC-0001-PLAN-0001", "approved", "active", "#plan-active"),
            ("SPEC-0001-TSK-0001", "draft", "ready", "#task-ready"),
            (
                "SPEC-0001-TSK-0001",
                "ready",
                "in-progress",
                "#task-started",
            ),
        )
        appended = (
            ("SPEC-0001", "in-progress", "completed", "#spec-completed"),
            (
                "SPEC-0001-PLAN-0001",
                "in-progress",
                "completed",
                "#plan-completed",
            ),
            (
                "SPEC-0001-TSK-0001",
                "in-progress",
                "completed",
                "#task-completed",
            ),
        )

        def task_body(rows):
            anchors = "\n\n".join(
                f"### {evidence[1:].replace('-', ' ').title()}\n\nObserved."
                for *_, evidence in rows
            )
            table = "\n".join(
                (
                    "### Lifecycle Events",
                    "",
                    "| Artifact | From | To | Evidence |",
                    "| --- | --- | --- | --- |",
                    *("| " + " | ".join(row) + " |" for row in rows),
                )
            )
            return f"## Work Log\n\n{anchors}\n\n{table}\n"

        def document(path, profile, artifact, status, body=""):
            return spec_packages.SpecDocument(
                path, profile, artifact, status, (), body=body, source_text=body
            )

        source = spec_packages.SpecPackage(
            pathlib.Path("docs/03.specs/0001-example"),
            "0001",
            "example",
            document(spec_path, "spec", "SPEC-0001", "active"),
            document(plan_path, "plan", "SPEC-0001-PLAN-0001", "active"),
            (
                document(
                    task_path,
                    "task",
                    "SPEC-0001-TSK-0001",
                    "in-progress",
                    task_body(prefix),
                ),
            ),
            (),
        )
        current = dataclasses.replace(
            source,
            spec=dataclasses.replace(source.spec, status="completed"),
            plan=dataclasses.replace(source.plan, status="completed"),
            tasks=(
                dataclasses.replace(
                    source.tasks[0],
                    status="completed",
                    body=task_body((*prefix, *appended)),
                    source_text=task_body((*prefix, *appended)),
                ),
            ),
        )
        source_registry = {
            "lifecycles": {
                "spec": {
                    "initial_status": "draft",
                    "transitions": {
                        "draft": ["review"],
                        "review": ["approved"],
                        "approved": ["active"],
                    },
                },
                "plan": {
                    "initial_status": "draft",
                    "transitions": {
                        "draft": ["approved"],
                        "approved": ["active"],
                    },
                },
                "task": {
                    "initial_status": "draft",
                    "transitions": {
                        "draft": ["ready"],
                        "ready": ["in-progress"],
                    },
                },
            }
        }
        normalizations = spec_packages._generation_normalizations(
            (source,), (current,), registry
        )
        self.assertEqual(
            frozenset(
                {
                    (spec_path.as_posix(), "active", "in-progress"),
                    (plan_path.as_posix(), "active", "in-progress"),
                }
            ),
            normalizations,
        )
        spec_packages._validate_terminal_task_migration((source,), (current,))
        findings, transitions = spec_packages._validate_task_lifecycle_events(
            (source,),
            (current,),
            registry,
            prefix_previous=(source,),
            normalizations=normalizations,
            source_registry=source_registry,
        )
        self.assertEqual((), findings)
        self.assertEqual(
            frozenset(
                {
                    (spec_path.as_posix(), "active", "completed"),
                    (plan_path.as_posix(), "active", "completed"),
                    (task_path.as_posix(), "in-progress", "completed"),
                }
            ),
            transitions,
        )
        missing = dataclasses.replace(
            current,
            tasks=(
                dataclasses.replace(
                    current.tasks[0],
                    body=task_body(prefix),
                    source_text=task_body(prefix),
                ),
            ),
        )
        with self.assertRaisesRegex(
            spec_packages.SpecPackageError, "unsupported lifecycle generation"
        ):
            spec_packages._generation_normalizations((source,), (missing,), registry)

        wrong_rows = (
            *prefix,
            ("SPEC-0001", "approved", "completed", "#spec-completed"),
            *appended[1:],
        )
        wrong = dataclasses.replace(
            current,
            tasks=(
                dataclasses.replace(
                    current.tasks[0],
                    body=task_body(wrong_rows),
                    source_text=task_body(wrong_rows),
                ),
            ),
        )
        wrong_normalizations = spec_packages._generation_normalizations(
            (source,), (wrong,), registry
        )
        wrong_findings, _ = spec_packages._validate_task_lifecycle_events(
            (),
            (wrong,),
            registry,
            prefix_previous=(source,),
            normalizations=wrong_normalizations,
            source_registry=source_registry,
        )
        self.assertIn(
            "lifecycle event is not a registered direct edge: approved -> completed",
            {finding.message for finding in wrong_findings},
        )

        source_terminal = dataclasses.replace(
            source,
            tasks=(dataclasses.replace(source.tasks[0], status="completed"),),
        )
        changed_status = dataclasses.replace(
            source_terminal,
            tasks=(dataclasses.replace(source_terminal.tasks[0], status="cancelled"),),
        )
        with self.assertRaisesRegex(spec_packages.SpecPackageError, "changed"):
            spec_packages._validate_terminal_task_migration(
                (source_terminal,), (changed_status,)
            )
        changed_body = dataclasses.replace(
            source_terminal,
            tasks=(
                dataclasses.replace(
                    source_terminal.tasks[0],
                    body=source_terminal.tasks[0].body + "\nChanged.\n",
                    source_text=source_terminal.tasks[0].source_text + "\nChanged.\n",
                ),
            ),
        )
        with self.assertRaisesRegex(spec_packages.SpecPackageError, "body or identity"):
            spec_packages._validate_terminal_task_migration(
                (source_terminal,), (changed_body,)
            )
        with self.assertRaisesRegex(spec_packages.SpecPackageError, "removed"):
            spec_packages._validate_terminal_task_migration(
                (source_terminal,), (dataclasses.replace(current, tasks=()),)
            )

    def test_post_generation_event_from_frozen_status_needs_no_normalization(
        self,
    ) -> None:
        spec_packages = _spec_packages_module()
        registry = _generation_4_registry()
        source, current = _generation_event_fixture(spec_packages, 1)

        normalizations = spec_packages._generation_normalizations(
            (source,), (current,), registry
        )
        findings, transitions = spec_packages._validate_task_lifecycle_events(
            (source,), (current,), registry, normalizations=normalizations
        )

        self.assertEqual(frozenset(), normalizations)
        self.assertEqual((), findings)
        self.assertIn(
            (source.spec.path.as_posix(), "blocked", "in-progress"), transitions
        )

    def test_duplicate_post_generation_event_remains_invalid(self) -> None:
        spec_packages = _spec_packages_module()
        registry = _generation_4_registry()
        source, current = _generation_event_fixture(spec_packages, 2)

        normalizations = spec_packages._generation_normalizations(
            (source,), (current,), registry
        )
        findings, transitions = spec_packages._validate_task_lifecycle_events(
            (source,), (current,), registry, normalizations=normalizations
        )

        self.assertEqual(frozenset(), normalizations)
        self.assertEqual(frozenset(), transitions)
        self.assertEqual(1, len(findings))
        self.assertEqual(current.tasks[1].path.as_posix(), findings[0].path)
        self.assertEqual(
            "lifecycle event chain expected in-progress, found blocked",
            findings[0].message,
        )

    def test_current_reconciliation_receipt_binds_exact_duplicate_events(self) -> None:
        spec_packages = _spec_packages_module()
        registry, packages, previous, _, _ = _reconciliation_fixture(spec_packages)

        with _mainline_history_root() as history_root:
            reconciled = spec_packages._lifecycle_event_reconciliations(
                history_root, previous, packages, registry
            )

        host = (
            "docs/03.specs/0204-service-integration-security-and-operations/"
            "01.tasks/tsk-0008-llm-wiki-preparation.md"
        )
        self.assertEqual(
            frozenset(
                {
                    (host, "SPEC-0204", "blocked", "in-progress"),
                    (host, "SPEC-0204-PLAN-0001", "blocked", "in-progress"),
                }
            ),
            reconciled,
        )

    def test_reconciliation_requires_actual_head_first_parent_introduction(
        self,
    ) -> None:
        _require_real_history()
        spec_packages = _spec_packages_module()
        registry, packages, previous, _, _ = _reconciliation_fixture(spec_packages)

        with _history_root(RECONCILIATION_SIDE_HISTORY) as side_history:
            with self.assertRaisesRegex(spec_packages.SpecPackageError, "first-parent"):
                spec_packages._lifecycle_event_reconciliations(
                    side_history, previous, packages, registry
                )
        with _mainline_history_root() as history_root:
            reconciled = spec_packages._lifecycle_event_reconciliations(
                history_root, previous, packages, registry
            )
        self.assertEqual(2, len(reconciled))

    def test_reconciliation_binds_common_base_state_and_event_absence(self) -> None:
        _require_real_history()
        spec_packages = _spec_packages_module()
        registry, packages, previous, task, _ = _reconciliation_fixture(spec_packages)
        package = next(package for package in packages if package.number == "0204")
        original = spec_packages._git_reconciliation_document

        def wrong_base(root, commit, path):
            document = original(root, commit, path)
            if commit == RECONCILIATION_BASE and path == package.spec.path:
                return dataclasses.replace(document, status="in-progress")
            return document

        def copied_base_event(root, commit, path):
            if commit == RECONCILIATION_BASE and path == task.path:
                return original(
                    root,
                    "9666aa6b610f1f524893e10095ddd253a381fddc",
                    path,
                )
            return original(root, commit, path)

        def wrong_base_identity(root, commit, path):
            document = original(root, commit, path)
            if commit == RECONCILIATION_BASE and path == package.spec.path:
                return dataclasses.replace(document, artifact_id="SPEC-9999")
            return document

        cases = (
            (wrong_base, "boundary state"),
            (wrong_base_identity, "boundary state"),
            (copied_base_event, "predates"),
        )
        with _mainline_history_root() as history_root:
            for reader, message in cases:
                with (
                    self.subTest(message=message),
                    mock.patch.object(
                        spec_packages,
                        "_git_reconciliation_document",
                        side_effect=reader,
                    ),
                    self.assertRaisesRegex(spec_packages.SpecPackageError, message),
                ):
                    spec_packages._lifecycle_event_reconciliations(
                        history_root, previous, packages, registry
                    )

    def test_reconciliation_binds_historical_task_identity(self) -> None:
        spec_packages = _spec_packages_module()
        registry, packages, previous, task, carrier = _reconciliation_fixture(
            spec_packages
        )
        original = spec_packages._git_reconciliation_document

        def reused_carrier(root, commit, path):
            document = original(root, commit, path)
            if commit.startswith("a27163a4") and path == carrier.path:
                return dataclasses.replace(document, artifact_id="SPEC-0204-TSK-0999")
            return document

        def reused_integration_profile(root, commit, path):
            document = original(root, commit, path)
            if commit.startswith("abe2b8b1") and path == task.path:
                return dataclasses.replace(document, profile_id="plan")
            return document

        with _mainline_history_root() as history_root:
            for reader in (reused_carrier, reused_integration_profile):
                with (
                    mock.patch.object(
                        spec_packages,
                        "_git_reconciliation_document",
                        side_effect=reader,
                    ),
                    self.assertRaisesRegex(
                        spec_packages.SpecPackageError, "Task identity"
                    ),
                ):
                    spec_packages._lifecycle_event_reconciliations(
                        history_root, previous, packages, registry
                    )
        self.assertNotEqual(task.artifact_id, carrier.artifact_id)

    def test_reconciliation_rejects_preexisting_edge_and_wrong_boundary_state(
        self,
    ) -> None:
        _require_real_history()
        spec_packages = _spec_packages_module()
        registry, packages, previous, task, _ = _reconciliation_fixture(spec_packages)
        package = next(package for package in packages if package.number == "0204")
        original = spec_packages._git_reconciliation_document

        def preexisting_event(root, commit, path):
            if commit == DUPLICATE_INTEGRATION_PARENT and path == task.path:
                return original(
                    root,
                    "abe2b8b19a2fe17cd08f06681f338a0e07a4c3f9",
                    path,
                )
            return original(root, commit, path)

        def wrong_prestate(root, commit, path):
            document = original(root, commit, path)
            if commit == DUPLICATE_INTEGRATION_PARENT and path == package.spec.path:
                return dataclasses.replace(document, status="blocked")
            return document

        def wrong_poststate(root, commit, path):
            document = original(root, commit, path)
            if commit.startswith("abe2b8b1") and path == package.spec.path:
                return dataclasses.replace(document, status="blocked")
            return document

        cases = (
            (preexisting_event, "predates"),
            (wrong_prestate, "boundary state"),
            (wrong_poststate, "boundary state"),
        )
        with _mainline_history_root() as history_root:
            for reader, message in cases:
                with (
                    self.subTest(message=message),
                    mock.patch.object(
                        spec_packages,
                        "_git_reconciliation_document",
                        side_effect=reader,
                    ),
                    self.assertRaisesRegex(spec_packages.SpecPackageError, message),
                ):
                    spec_packages._lifecycle_event_reconciliations(
                        history_root, previous, packages, registry
                    )

    def test_reconciliation_rejects_untrusted_scope_and_history(self) -> None:
        _require_real_history()
        spec_packages = _spec_packages_module()
        registry = load_current_registry()
        packages = spec_packages.load_spec_packages(
            ROOT / "docs/03.specs", registry=registry
        )
        previous = spec_packages._load_base_spec_packages(
            ROOT, base_ref=INTEGRATION_BASE
        )
        task = next(
            task
            for package in packages
            for task in package.tasks
            if task.artifact_id == "SPEC-0204-TSK-0008"
        )
        for label, old, new, message in _RECONCILIATION_NEGATIVE_CASES:
            changed = _replace_task_body(packages, task.path, old, new)
            with (
                self.subTest(label=label),
                self.assertRaisesRegex(spec_packages.SpecPackageError, message),
            ):
                spec_packages._lifecycle_event_reconciliations(
                    ROOT, previous, changed, registry
                )

    def test_reconciliation_rows_are_unique_and_append_only(self) -> None:
        spec_packages = _spec_packages_module()
        registry = load_current_registry()
        revision = "a" * 40
        row = (
            f"| SPEC-0001 | blocked | in-progress | SPEC-0001-TSK-0002 | {revision} "
            f"| {revision} | {revision} | {revision} "
            "| concurrent-duplicate-observation | #w1-start |"
        )
        later = row.replace("| blocked | in-progress |", "| in-progress | completed |")

        def packages(rows: str):
            body = (
                "## Execution Log\n### Work Performed\n"
                "#### Lifecycle Event Reconciliation\n"
                "| Artifact | From | To | Canonical carrier | Canonical source commit "
                "| Canonical integration commit | Duplicate source commit "
                "| Duplicate integration commit | Disposition | Evidence |\n"
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
                f"{rows}\n#### W1 Start\nStarted.\n### Blockers and Decisions\nz\n"
            )
            task = spec_packages.SpecDocument(
                pathlib.PurePosixPath("docs/03.specs/0001-x/01.tasks/tsk-0001-x.md"),
                "task",
                "SPEC-0001-TSK-0001",
                "in-progress",
                (),
                body=body,
            )
            return (
                spec_packages.SpecPackage(
                    pathlib.Path("docs/03.specs/0001-x"),
                    "0001",
                    "x",
                    task,
                    None,
                    (task,),
                    (),
                ),
            )

        recorded = packages(f"{row}\n{later}")
        self.assertEqual(
            2,
            len(
                spec_packages._lifecycle_reconciliation_rows(
                    recorded[0].tasks[0], registry
                )
            ),
        )
        with self.assertRaisesRegex(spec_packages.SpecPackageError, "duplicated"):
            spec_packages._lifecycle_event_reconciliations(
                ROOT, (), packages(f"{row}\n{row}"), registry
            )
        with self.assertRaisesRegex(spec_packages.SpecPackageError, "exact prefix"):
            spec_packages._lifecycle_event_reconciliations(
                ROOT, recorded, packages(later), registry
            )
        events = dict(registry.common["task_lifecycle_events"])
        events.pop("reconciliation")
        unregistered = dataclasses.replace(
            registry,
            common={**registry.common, "task_lifecycle_events": events},
        )
        with self.assertRaisesRegex(spec_packages.SpecPackageError, "contract"):
            spec_packages._lifecycle_event_reconciliations(
                ROOT, (), recorded, unregistered
            )

    def test_reconciliation_requires_canonical_first_parent_order(self) -> None:
        _require_real_history()
        spec_packages = _spec_packages_module()
        registry = load_current_registry()
        packages = spec_packages.load_spec_packages(
            ROOT / "docs/03.specs", registry=registry
        )
        task = next(
            task
            for package in packages
            for task in package.tasks
            if task.artifact_id == "SPEC-0204-TSK-0008"
        )
        swaps = (
            ("a27163a4f8efcea005d931b7f92e4f616132d8f3", "0" * 40),
            (
                "9666aa6b610f1f524893e10095ddd253a381fddc",
                "a27163a4f8efcea005d931b7f92e4f616132d8f3",
            ),
            ("0" * 40, "9666aa6b610f1f524893e10095ddd253a381fddc"),
            ("80c31405df7983dc4b7d8ad8823f73323247d264", "1" * 40),
            (
                "abe2b8b19a2fe17cd08f06681f338a0e07a4c3f9",
                "80c31405df7983dc4b7d8ad8823f73323247d264",
            ),
            ("1" * 40, "abe2b8b19a2fe17cd08f06681f338a0e07a4c3f9"),
        )
        changed = packages
        for old, new in swaps:
            changed = _replace_task_body(changed, task.path, old, new)
        with self.assertRaisesRegex(spec_packages.SpecPackageError, "first-parent"):
            spec_packages._lifecycle_event_reconciliations(ROOT, (), changed, registry)

    def test_current_index_routes_each_current_package_by_directory(self) -> None:
        """One directory-link row per package, no status copy."""

        rows = _current_spec_rows(
            (ROOT / "docs/03.specs/README.md").read_text(encoding="utf-8")
        )
        statuses = re.compile(
            r"\b(?:draft|review|approved|active|completed|cancelled|superseded)\b"
        )
        packages = sorted((ROOT / "docs/03.specs").glob("*/spec.md"))
        self.assertEqual(len(packages), len(rows))
        for spec_path in packages:
            metadata = parse_frontmatter_text(spec_path.read_text(encoding="utf-8"))
            row = rows[metadata["artifact_id"]]
            self.assertIn(f"](./{spec_path.parent.name}/)", row)
            self.assertIsNone(statuses.search(row), row)

    def test_active_route_authority_uses_only_canonical_spec_execution_paths(
        self,
    ) -> None:
        forbidden = (
            re.compile(r"docs/04\.execution(?:/|`|$)"),
            re.compile(r"docs/03\.specs/spec-[0-9]{4}-"),
            re.compile(r"docs/03\.specs/[0-9]{1,3}-[a-z0-9-]+"),
            re.compile(r"docs/03\.specs/[^\s`]+/task\.md"),
        )
        violations: list[str] = []
        for path in self.ACTIVE_ROUTE_FILES:
            text = path.read_text(encoding="utf-8")
            for pattern in forbidden:
                for match in pattern.finditer(text):
                    violations.append(f"{path.relative_to(ROOT)}:{match.group(0)}")
        metadata_sources = (
            ROOT / "scripts/lib/document_governance/metadata_validator.py",
            *sorted((ROOT / "scripts/lib/document_governance/metadata").glob("*.py")),
        )
        for stale in (
            "docs/03.specs/005-data-analytics",
            "docs/03.specs/133-target-surface-contract-convergence",
        ):
            for path in metadata_sources:
                if stale in path.read_text(encoding="utf-8"):
                    violations.append(f"{path.relative_to(ROOT)}:{stale}")
        registry = load_current_registry(ROOT / "docs/99.templates/registry.json")
        self.assertEqual(
            "docs/03.specs/{package_number:4}-{slug}/plan.md",
            registry.profiles["plan"]["path_pattern"],
        )
        self.assertEqual(
            "docs/03.specs/{package_number:4}-{slug}/01.tasks/tsk-{task_number:4}-{slug}.md",
            registry.profiles["task"]["path_pattern"],
        )
        self.assertEqual([], violations)


class CompletionParseReuseTests(unittest.TestCase):
    def test_identical_text_reuses_mask_without_sharing_mutable_lines(self):
        module = _spec_packages_module()
        body = "# Cache fixture\n\n## Evidence\nKeep `<!-- literal -->`.\n"
        with mock.patch.object(
            module, "_completion_line_states", wraps=module._completion_line_states
        ) as scan:
            first = module._completion_visible_lines(body)
            expected = list(first)
            first.clear()
            self.assertEqual(expected, module._completion_visible_lines(body))
        self.assertEqual(1, scan.call_count)

    def test_changed_text_never_reuses_a_previous_mask(self):
        module = _spec_packages_module()
        first = module._completion_visible_lines("## Evidence\nOriginal parse fixture")
        second = module._completion_visible_lines("## Evidence\nChanged parse fixture")
        self.assertNotEqual(first, second)
        self.assertIn("Changed parse fixture", second)


class HistoricalSpecSnapshotReuseTests(unittest.TestCase):
    def fixture_git(self, revision):
        module = _spec_packages_module()
        reads = []
        tree = b"100644 blob " + b"b" * 40 + b"\tdocs/03.specs/0001-example/spec.md\0"
        body = _document_text("spec", "SPEC-0001", ("REQ-0001",)).encode()

        def read(root, *arguments, byte_limit):
            if arguments[0] == "rev-parse":
                return (revision[0] + "\n").encode()
            reads.append((pathlib.Path(root).absolute(), revision[0], arguments[0]))
            return tree if arguments[0] == "ls-tree" else body

        return module, reads, read

    def test_same_committed_snapshot_reads_git_once_but_reparses(self):
        module, reads, read = self.fixture_git(["a" * 40])
        context = module.HistoricalSpecSnapshotContext()
        with mock.patch.object(module, "_bounded_git", side_effect=read):
            first = module._load_base_spec_packages(
                ROOT, base_ref="HEAD", context=context
            )
            second = module._load_base_spec_packages(
                ROOT, base_ref="HEAD", context=context
            )
        self.assertEqual(first, second)
        self.assertIsNot(first[0].spec, second[0].spec)
        self.assertEqual(["ls-tree", "show"], [call[2] for call in reads])

    def test_ref_movement_and_different_roots_cannot_reuse_snapshot(self):
        revision = ["a" * 40]
        module, reads, read = self.fixture_git(revision)
        context = module.HistoricalSpecSnapshotContext()
        with mock.patch.object(module, "_bounded_git", side_effect=read):
            module._load_base_spec_packages(ROOT, base_ref="HEAD", context=context)
            revision[0] = "c" * 40
            module._load_base_spec_packages(ROOT, base_ref="HEAD", context=context)
            module._load_base_spec_packages(
                ROOT / "other", base_ref="HEAD", context=context
            )
        self.assertEqual(3, sum(call[2] == "ls-tree" for call in reads))

    def test_context_retains_at_most_four_snapshots(self):
        revision = ["a" * 40]
        module, reads, read = self.fixture_git(revision)
        context = module.HistoricalSpecSnapshotContext()
        with mock.patch.object(module, "_bounded_git", side_effect=read):
            for character in "abcde":
                revision[0] = character * 40
                module._load_base_spec_packages(ROOT, base_ref="HEAD", context=context)
            module._load_base_spec_packages(ROOT, base_ref="HEAD", context=context)
        self.assertEqual(
            2, sum(call[1] == "e" * 40 and call[2] == "ls-tree" for call in reads)
        )

    def test_changed_root_alias_and_new_invocation_cannot_reuse_snapshot(self):
        module, reads, read = self.fixture_git(["a" * 40])
        context = module.HistoricalSpecSnapshotContext()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            first = root / "first"
            second = root / "second"
            first.mkdir()
            second.mkdir()
            alias = root / "alias"
            alias.symlink_to(first, target_is_directory=True)
            with mock.patch.object(module, "_bounded_git", side_effect=read):
                module._load_base_spec_packages(alias, base_ref="HEAD", context=context)
                alias.unlink()
                alias.symlink_to(second, target_is_directory=True)
                module._load_base_spec_packages(alias, base_ref="HEAD", context=context)
                module._load_base_spec_packages(
                    alias,
                    base_ref="HEAD",
                    context=module.HistoricalSpecSnapshotContext(),
                )
        self.assertEqual(3, sum(call[2] == "ls-tree" for call in reads))

    def test_cached_bytes_still_enforce_per_file_budget(self):
        module, _reads, read = self.fixture_git(["a" * 40])
        context = module.HistoricalSpecSnapshotContext()
        with mock.patch.object(module, "_bounded_git", side_effect=read):
            module._load_base_spec_packages(ROOT, base_ref="HEAD", context=context)
            with (
                mock.patch.object(module, "MAX_SPEC_FILE_BYTES", 1),
                self.assertRaisesRegex(module.SpecPackageError, "byte limit"),
            ):
                module._load_base_spec_packages(ROOT, base_ref="HEAD", context=context)

    def test_context_does_not_reuse_worktree_or_completion_options(self):
        module = _spec_packages_module()
        context = module.HistoricalSpecSnapshotContext()
        registry = _generation_4_registry()
        with tempfile.TemporaryDirectory() as directory:
            stage = pathlib.Path(directory) / "docs/03.specs"
            package = _write_package(stage, plan=True, task=True)
            task = package / "01.tasks/tsk-0001-implement.md"
            task.write_text(
                task.read_text().replace(
                    "| Acceptance criterion | Plan work unit | Task result | Durable owner |",
                    "| Acceptance criterion | Plan work unit | Status | Broken |",
                )
            )
            module.load_spec_packages(
                stage,
                registry=registry,
                _completion_evidence=False,
                _historical_context=context,
            )
            with self.assertRaises(module.SpecPackageError):
                module.load_spec_packages(
                    stage, registry=registry, _historical_context=context
                )
            task.write_text("invalid changed worktree")
            with self.assertRaises(module.SpecPackageError):
                module.load_spec_packages(
                    stage,
                    registry=registry,
                    _completion_evidence=False,
                    _historical_context=context,
                )


_FIXED = "None: nothing was recorded here before this Task moved to the common form."
_LEGACY_TASK_BODY = """
# T

## Overview

### Objective

Do the thing.

## Inputs and Authorization

Spec criterion 1.

## Work Log

### Execution Items

Item rows.

### Notes

Worked on it.

## Evidence

| Evidence | Result |

## Criterion Acceptance

| Criterion | accepted |

## Review and Completion

All done.

## Related Documents

- [Spec](../spec.md)
"""
_COMMON_TARGETS = (
    ("Scope", ("Objective and Parent", "Inputs and Authority")),
    ("Execution Log", ("Work Performed", "Blockers and Decisions")),
    ("Verification Evidence", ("Results", "Resolution Links")),
    ("Acceptance Decision", ("Criterion Decisions", "Remaining Conditions")),
    ("Handoff", ("Promotion Receipt", "Next Owner")),
)
_COMMON_TASK_CONTENT = {
    "Objective and Parent": "#### Objective\n\nDo the thing.\n\n- [Spec](../spec.md)",
    "Inputs and Authority": "Spec criterion 1.",
    "Work Performed": "#### Execution Items\n\nItem rows.\n\n#### Notes\n\nWorked on it.",
    "Results": "| Evidence | Result |",
    "Criterion Decisions": "| Criterion | accepted |",
    "Remaining Conditions": "All done.",
}


def _common_task_body(changes: dict[str, str] | None = None) -> str:
    """Build the COMMON-DOC-FORM-1 form of ``_LEGACY_TASK_BODY``."""
    content = {**_COMMON_TASK_CONTENT, **(changes or {})}
    lines = ["", "# T"]
    for parent, children in _COMMON_TARGETS:
        lines += ["", f"## {parent}"]
        for child in children:
            lines += ["", f"### {child}", "", content.get(child, _FIXED)]
    return "\n".join(lines) + "\n"


class TerminalTaskBodyTests(unittest.TestCase):
    """A terminal Task body admits no change, not even a Resolves correction."""

    PATH = pathlib.PurePosixPath("docs/03.specs/0001-example/01.tasks/tsk-0002-x.md")
    ROW = (
        "| Final hosted candidate recovery | 2, 3 | W70 | Actual PR candidate "
        "| PR 505 | PASS | Passed | required | {} |"
    )
    TEXT = (
        '---\ntitle: "T"\nversion: "0.2.0"\ntype: "sdlc/task"\n'
        'status: "completed"\nupdated: "{}"\n---\n\n# T\n\n{}\n'
    )

    def _task(self, updated: str, resolves: str, path=None):
        text = self.TEXT.format(updated, self.ROW.format(resolves))
        return _spec_packages_module().SpecDocument(
            path or self.PATH,
            "task",
            "SPEC-0001-TSK-0002",
            "completed",
            (),
            source_text=text,
        )

    def test_the_former_resolves_correction_is_rejected(self) -> None:
        before = self._task("2026-10-22", "Final hosted candidate")
        after = self._task(
            "2026-10-22",
            "First hosted candidate RED, Hosted retry, Final hosted candidate",
        )
        self.assertFalse(
            _spec_packages_module()._terminal_task_migration_matches(before, after)
        )

    def test_unchanged_task_still_matches(self) -> None:
        before = self._task("2026-10-22", "Final hosted candidate")
        self.assertTrue(
            _spec_packages_module()._terminal_task_migration_matches(before, before)
        )

    def test_other_resolves_change_is_rejected(self) -> None:
        before = self._task("2026-10-22", "Final hosted candidate")
        self.assertFalse(
            _spec_packages_module()._terminal_task_migration_matches(
                before, self._task("2026-10-22", "Hosted retry")
            )
        )

    def test_correction_does_not_apply_to_another_task(self) -> None:
        other = pathlib.PurePosixPath("docs/03.specs/0001-x/01.tasks/tsk-0001-x.md")
        before = self._task("2026-10-22", "Final hosted candidate", other)
        after = self._task(
            "2026-10-22",
            "First hosted candidate RED, Hosted retry, Final hosted candidate",
            other,
        )
        self.assertFalse(
            _spec_packages_module()._terminal_task_migration_matches(before, after)
        )

    FRONT = (
        '---\ntitle: "T"\nversion: "0.2.0"\ntype: "sdlc/task"\n'
        'status: "completed"\nupdated: "2026-10-22"\n---\n'
    )

    def _document(self, body: str, front: str | None = None):
        return _spec_packages_module().SpecDocument(
            self.PATH,
            "task",
            "SPEC-0001-TSK-0002",
            "completed",
            (),
            source_text=(front or self.FRONT) + body,
        )

    def _same(self, before: str, after: str, front: str | None = None) -> bool:
        return _spec_packages_module()._terminal_task_migration_matches(
            self._document(before), self._document(after, front)
        )

    def test_a_legacy_task_moves_to_the_common_form(self) -> None:
        self.assertTrue(self._same(_LEGACY_TASK_BODY, _common_task_body()))
        spaced = re.sub(r"\n+", "\n\n\n", _common_task_body())
        self.assertTrue(self._same(_LEGACY_TASK_BODY, spaced))

    def test_anchor_headings_keep_their_slugs(self) -> None:
        anchored = _common_task_body(
            {
                "Objective and Parent": "#### Overview\n\n#### Objective\n\n"
                "Do the thing.\n\n#### Related Documents\n\n- [Spec](../spec.md)",
                "Inputs and Authority": "#### Inputs and Authorization\n\n"
                "Spec criterion 1.",
                "Work Performed": "#### Work Log\n\n#### Execution Items\n\n"
                "Item rows.\n\n#### Notes\n\nWorked on it.",
                "Results": "#### Evidence\n\n#### Rows\n\n| Evidence | Result |",
                "Criterion Decisions": "#### Criterion Acceptance\n\n"
                "| Criterion | accepted |",
                "Remaining Conditions": "#### Review and Completion\n\nAll done.",
            }
        )
        legacy = _LEGACY_TASK_BODY.replace(
            "## Evidence\n\n", "## Evidence\n\n### Rows\n\n"
        )
        self.assertTrue(self._same(legacy, anchored))
        misplaced = anchored.replace(
            "#### Evidence\n", "#### Review and Completion\n", 1
        )
        self.assertFalse(self._same(legacy, misplaced))

    def test_repeated_legacy_sections_join_in_order(self) -> None:
        legacy = _LEGACY_TASK_BODY.replace(
            "## Criterion Acceptance",
            "## Review Evidence\n\n| Review | PASS |\n\n## Criterion Acceptance",
        )
        joined = {"Results": "| Evidence | Result |\n\n| Review | PASS |"}
        swapped = {"Results": "| Review | PASS |\n\n| Evidence | Result |"}
        self.assertTrue(self._same(legacy, _common_task_body(joined)))
        self.assertFalse(self._same(legacy, _common_task_body(swapped)))

    def test_a_moved_body_admits_no_other_change(self) -> None:
        common = _common_task_body()
        for label, after in {
            "edited": common.replace("Do the thing.", "Do a thing."),
            "dropped": common.replace("Worked on it.", ""),
            "moved": _common_task_body(
                {
                    "Remaining Conditions": _FIXED,
                    "Blockers and Decisions": "All done.",
                }
            ),
            "reordered": _common_task_body(
                {
                    "Objective and Parent": "#### Objective\n\n"
                    "- [Spec](../spec.md)\n\nDo the thing.",
                }
            ),
            "sentence beside content": _common_task_body(
                {"Remaining Conditions": f"All done.\n\n{_FIXED}"}
            ),
            "sentence twice": _common_task_body(
                {"Resolution Links": f"{_FIXED}\n\n{_FIXED}"}
            ),
            "added text": common.replace(
                "Spec criterion 1.", "Spec criterion 1.\n\nMore."
            ),
            "added to an empty target": _common_task_body(
                {"Resolution Links": "A link."}
            ),
            "added heading": common.replace("Item rows.", "Item rows.\n\n#### Extra"),
            "heading as text": common.replace("#### Notes", "Notes"),
        }.items():
            with self.subTest(label=label):
                self.assertFalse(self._same(_LEGACY_TASK_BODY, after))

    def test_fenced_and_commented_lines_are_content(self) -> None:
        block = "```text\n## Fake\nWorked on it.\n```\n<!-- note -->"
        legacy = _LEGACY_TASK_BODY.replace("Worked on it.", block)
        moved = _common_task_body(
            {
                "Work Performed": "#### Execution Items\n\nItem rows.\n\n"
                f"#### Notes\n\n{block}"
            }
        )
        self.assertTrue(self._same(legacy, moved))
        for old, new in (("## Fake", "## Fakes"), ("<!-- note -->", "<!-- x -->")):
            with self.subTest(old=old):
                self.assertFalse(self._same(legacy, moved.replace(old, new)))

    def test_only_a_legacy_to_common_move_is_relaxed(self) -> None:
        common = _common_task_body()
        self.assertTrue(self._same(common, common))
        edited = common.replace("Do the thing.", "Do a thing.")
        shifted = common.replace("#### Notes", "##### Notes")
        for label, before, after in (
            ("common to common edit", common, edited),
            ("common to common heading move", common, shifted),
            ("common to legacy", common, _LEGACY_TASK_BODY),
            (
                "legacy to legacy edit",
                _LEGACY_TASK_BODY,
                _LEGACY_TASK_BODY.replace("Do the thing.", "Do a thing."),
            ),
        ):
            with self.subTest(label=label):
                self.assertFalse(self._same(before, after))
        for label, front in (
            ("version", self.FRONT.replace('"0.2.0"', '"0.2.1"')),
            ("title", self.FRONT.replace('"T"', '"U"')),
        ):
            with self.subTest(label=label):
                self.assertFalse(self._same(_LEGACY_TASK_BODY, common, front))
        self.assertTrue(
            self._same(
                _LEGACY_TASK_BODY,
                common,
                self.FRONT.replace("2026-10-22", "2026-11-13"),
            )
        )

    def test_a_legacy_heading_is_never_dropped(self) -> None:
        for label, content in {
            "deleted": "Do the thing.\n\n- [Spec](../spec.md)",
            "moved": "Do the thing.\n\n#### Objective\n\n- [Spec](../spec.md)",
        }.items():
            with self.subTest(label=label):
                moved = _common_task_body({"Objective and Parent": content})
                self.assertFalse(self._same(_LEGACY_TASK_BODY, moved))

    def test_a_keeper_matches_only_its_own_legacy_heading(self) -> None:
        keepers = "#### Overview\n\n#### Objective\n\nDo the thing.\n\n"
        spec = "- [Spec](../spec.md)"
        self.assertTrue(
            self._same(
                _LEGACY_TASK_BODY,
                _common_task_body({"Objective and Parent": keepers + spec}),
            )
        )
        for label, content in {
            "another position": "#### Objective\n\n#### Overview\n\n"
            f"Do the thing.\n\n{spec}",
            "another level": keepers.replace("#### Overview", "##### Overview") + spec,
            "after its content": "#### Objective\n\nDo the thing.\n\n"
            f"#### Overview\n\n{spec}",
            "twice": keepers.replace("#### Overview", "#### Overview\n\n#### Overview")
            + spec,
            "an absent legacy heading": keepers + "#### Rulings\n\n" + spec,
        }.items():
            with self.subTest(label=label):
                moved = _common_task_body({"Objective and Parent": content})
                self.assertFalse(self._same(_LEGACY_TASK_BODY, moved))

    def test_a_keeper_never_repeats_a_common_h2_anchor(self) -> None:
        handoff = _LEGACY_TASK_BODY + "\n## Handoff\n\nNext owner text.\n"
        evidence = _LEGACY_TASK_BODY.replace(
            "## Criterion Acceptance",
            "## Verification Evidence\n\n| Check | PASS |\n\n## Criterion Acceptance",
        )
        for legacy, key, content, keeper in (
            (handoff, "Next Owner", "Next owner text.", "#### Handoff"),
            (
                evidence,
                "Results",
                "| Evidence | Result |\n\n| Check | PASS |",
                "#### Verification Evidence",
            ),
        ):
            with self.subTest(keeper=keeper):
                self.assertTrue(self._same(legacy, _common_task_body({key: content})))
                kept = {key: f"{keeper}\n\n{content}"}
                self.assertFalse(self._same(legacy, _common_task_body(kept)))

    def test_a_heading_level_moves_by_exactly_one(self) -> None:
        for label, notes in {
            "nested under the previous heading": "##### Notes",
            "two levels down": "###### Notes",
        }.items():
            with self.subTest(label=label):
                moved = _common_task_body(
                    {
                        "Work Performed": "#### Execution Items\n\nItem rows."
                        f"\n\n{notes}\n\nWorked on it."
                    }
                )
                self.assertFalse(self._same(_LEGACY_TASK_BODY, moved))
        deep = _LEGACY_TASK_BODY.replace(
            "Worked on it.", "###### Deep\n\nWorked on it."
        )
        for level in ("######", "#######"):
            moved = _common_task_body(
                {
                    "Work Performed": "#### Execution Items\n\nItem rows.\n\n"
                    f"#### Notes\n\n{level} Deep\n\nWorked on it."
                }
            )
            with self.subTest(level=level):
                self.assertFalse(self._same(deep, moved))

    def test_blank_lines_between_content_lines_are_content(self) -> None:
        fenced = "```text\nA\n\nB\n```"
        legacy = _LEGACY_TASK_BODY.replace("Worked on it.", fenced)

        def moved(block: str) -> str:
            return _common_task_body(
                {
                    "Work Performed": f"#### Execution Items\n\nItem rows.\n\n#### Notes\n\n{block}"
                }
            )

        self.assertTrue(self._same(legacy, moved(fenced)))
        for label, block in {
            "fence blank removed": "```text\nA\nB\n```",
            "fence blank doubled": "```text\nA\n\n\nB\n```",
        }.items():
            with self.subTest(label=label):
                self.assertFalse(self._same(legacy, moved(block)))
        table = "| Evidence | Result |\n| E1 | PASS |\n\nProse after the table."
        legacy = _LEGACY_TASK_BODY.replace("| Evidence | Result |", table)
        self.assertTrue(self._same(legacy, _common_task_body({"Results": table})))
        for label, results in {
            "blank removed": "| Evidence | Result |\n| E1 | PASS |\nProse after the table.",
            "blank added": "| Evidence | Result |\n\n| E1 | PASS |\n\nProse after the table.",
        }.items():
            with self.subTest(label=label):
                moved_results = _common_task_body({"Results": results})
                self.assertFalse(self._same(legacy, moved_results))
        # A blank beside a heading or at a section edge is layout only.
        common = _common_task_body()
        for layout in (
            common.replace("#### Notes\n\n", "#### Notes\n"),
            common.replace("\n\n#### Notes", "\n#### Notes"),
            common.replace("### Results\n\n", "### Results\n"),
        ):
            self.assertTrue(self._same(_LEGACY_TASK_BODY, layout))

    def test_the_common_form_lists_each_heading_once_in_order(self) -> None:
        common = _common_task_body()
        swapped = (
            common.replace("### Promotion Receipt", "### TMP")
            .replace("### Next Owner", "### Promotion Receipt")
            .replace("### TMP", "### Next Owner")
        )
        for label, after in {
            "repeated": common.replace(
                "### Resolution Links", "### Results\n\n### Resolution Links", 1
            ),
            "reordered": swapped,
            "missing": common.replace(f"### Resolution Links\n\n{_FIXED}\n", ""),
            "repeated parent": common.replace("## Handoff", "## Scope\n\n## Handoff"),
        }.items():
            with self.subTest(label=label):
                self.assertFalse(self._same(_LEGACY_TASK_BODY, after))

    def test_nothing_moves_into_the_preamble(self) -> None:
        common = _common_task_body()
        with_heading = common.replace("# T\n", "# T\n\n#### Objective\n", 1)
        self.assertFalse(
            self._same(
                _LEGACY_TASK_BODY,
                with_heading.replace(
                    "#### Objective\n\nDo the thing.", "Do the thing."
                ),
            )
        )
        titled = common.replace("# T\n", f"# T\n\n{_FIXED}\n", 1)
        self.assertFalse(self._same(_LEGACY_TASK_BODY, titled))
        untitled = _LEGACY_TASK_BODY.replace("# T\n", "", 1)
        sentence_first = _common_task_body().replace("# T", _FIXED, 1)
        self.assertTrue(
            self._same(untitled, _common_task_body().replace("# T\n", "", 1))
        )
        self.assertFalse(self._same(untitled, sentence_first))

    def test_the_controller_migration_form_passes(self) -> None:
        fence = "```text\nA\n\nB\n```"
        legacy = (
            "\n# T\n\n## Overview\n\n### Objective\n\nDo the thing.\n\n"
            f"{fence}\n\n## Inputs and Authorization\n\n### Authorization\n\n"
            "Spec criterion 1.\n\n| a |\n| b |\n\nTail.\n\n## Work Log\n\n"
            "### Execution Items\n\nItem rows.\n\n#### Detail\n\nDeep.\n\n"
            "## Evidence\n\n| Evidence | Result |\n\n## Criterion Acceptance\n\n"
            "| Criterion | accepted |\n\n## Review and Completion\n\nAll done.\n\n"
            "## Related Documents\n\n- [Spec](../spec.md)\n"
        )
        migrated = _common_task_body(
            {
                "Objective and Parent": "#### Overview\n\n#### Objective\n\n"
                f"Do the thing.\n\n{fence}\n\n- [Spec](../spec.md)",
                "Inputs and Authority": "#### Inputs and Authorization\n\n"
                "#### Authorization\n\nSpec criterion 1.\n\n| a |\n| b |\n\nTail.",
                "Work Performed": "#### Execution Items\n\nItem rows.\n\n"
                "##### Detail\n\nDeep.",
                "Results": "#### Evidence\n\n| Evidence | Result |",
            }
        )
        self.assertTrue(self._same(legacy, migrated))
        keeper = migrated.replace(
            "- [Spec](../spec.md)", "#### Related Documents\n\n- [Spec](../spec.md)"
        )
        self.assertTrue(self._same(legacy, keeper))

    def test_a_recorded_pointer_keeps_its_target_heading(self) -> None:
        row = "| SPEC-0001 | draft | approved | {} |"
        table = "| Artifact | From | To | Evidence |\n| --- | --- | --- | --- |\n" + row
        work = "#### Execution Items\n\nItem rows.\n\n#### Notes\n\nWorked on it."
        for label, pointer in {
            "table cell": row.format("#evidence"),
            "migration cell": "| 2026-11-13 | " + "a" * 40 + " | #evidence: Moved. |",
            "link": "See [the evidence](#evidence).",
        }.items():
            legacy = _LEGACY_TASK_BODY.replace(
                "Worked on it.",
                f"Worked on it.\n\n{table.split(chr(10))[0]}\n{pointer}",
            )
            work_moved = f"{work}\n\n{table.split(chr(10))[0]}\n{pointer}"
            bare = _common_task_body(
                {"Work Performed": work_moved, "Results": "| Evidence | Result |"}
            )
            kept = _common_task_body(
                {
                    "Work Performed": work_moved,
                    "Results": "#### Evidence\n\n| Evidence | Result |",
                }
            )
            with self.subTest(label=label):
                self.assertFalse(self._same(legacy, bare))
                self.assertTrue(self._same(legacy, kept))
        # A pointer to a heading that moves with its text, or to the slug of a
        # common H2, still resolves without a keeper.
        notes = _LEGACY_TASK_BODY.replace(
            "Item rows.", "Item rows. See [notes](#notes) and [owner](#handoff)."
        ).replace(
            "## Related Documents",
            "## Handoff\n\nNext owner text.\n\n## Related Documents",
        )
        moved = _common_task_body(
            {
                "Work Performed": "#### Execution Items\n\nItem rows. See "
                "[notes](#notes) and [owner](#handoff).\n\n#### Notes\n\nWorked on it.",
                "Next Owner": "Next owner text.",
            }
        )
        self.assertTrue(self._same(notes, moved))

    def test_joined_legacy_sections_stay_apart_in_the_new_body(self) -> None:
        legacy = _LEGACY_TASK_BODY
        apart = "#### Objective\n\nDo the thing.\n\n- [Spec](../spec.md)"
        glued = "#### Objective\n\nDo the thing.\n- [Spec](../spec.md)"
        kept = "#### Objective\n\nDo the thing.\n\n#### Related Documents\n- [Spec](../spec.md)"
        self.assertTrue(
            self._same(legacy, _common_task_body({"Objective and Parent": apart}))
        )
        self.assertTrue(
            self._same(legacy, _common_task_body({"Objective and Parent": kept}))
        )
        self.assertFalse(
            self._same(legacy, _common_task_body({"Objective and Parent": glued}))
        )
        # Two empty legacy headings between the sections need one blank, once.
        chain = _LEGACY_TASK_BODY.replace(
            "## Related Documents", "## Objective\n\n## Related Documents"
        )
        self.assertTrue(
            self._same(chain, _common_task_body({"Objective and Parent": apart}))
        )
        self.assertFalse(
            self._same(chain, _common_task_body({"Objective and Parent": glued}))
        )

    def test_a_kept_section_may_demote_its_headings_by_two_levels(self) -> None:
        legacy = _LEGACY_TASK_BODY.replace(
            "## Evidence\n\n| Evidence | Result |",
            "## Evidence\n\n### Run A\n\n| Evidence | Result |\n\n"
            "#### Detail\n\nDetail text.\n\n### Run B\n\nSecond run.",
        )

        def moved(results: str) -> str:
            return _common_task_body({"Results": results})

        run_a = "| Evidence | Result |"
        for label, results in {
            "all one level": "#### Evidence\n\n#### Run A\n\n"
            f"{run_a}\n\n##### Detail\n\nDetail text.\n\n#### Run B\n\nSecond run.",
            "all two levels": "#### Evidence\n\n##### Run A\n\n"
            f"{run_a}\n\n###### Detail\n\nDetail text.\n\n##### Run B\n\nSecond run.",
        }.items():
            with self.subTest(accept=label):
                self.assertTrue(self._same(legacy, moved(results)))
        for label, results in {
            "two levels without a keeper": "##### Run A\n\n"
            f"{run_a}\n\n###### Detail\n\nDetail text.\n\n##### Run B\n\nSecond run.",
            "one and two levels mixed": "#### Evidence\n\n##### Run A\n\n"
            f"{run_a}\n\n###### Detail\n\nDetail text.\n\n#### Run B\n\nSecond run.",
            "three levels": "#### Evidence\n\n###### Run A\n\n"
            f"{run_a}\n\n####### Detail\n\nDetail text.\n\n###### Run B\n\nSecond run.",
        }.items():
            with self.subTest(reject=label):
                self.assertFalse(self._same(legacy, moved(results)))
        # A legacy H5 cannot move two levels, so that choice is invalid.
        deep = legacy.replace("Second run.", "Second run.\n\n##### Deep\n\nDeep text.")
        for label, deep_heading in {
            "one level": "###### Deep",
            "two levels": "####### Deep",
        }.items():
            results = (
                "#### Evidence\n\n##### Run A\n\n"
                f"{run_a}\n\n###### Detail\n\nDetail text.\n\n##### Run B\n\n"
                f"Second run.\n\n{deep_heading}\n\nDeep text."
            )
            with self.subTest(beyond=label):
                self.assertFalse(self._same(deep, moved(results)))
        # The shift is per legacy section: Overview may use two levels and
        # Related Documents one.
        legacy = _LEGACY_TASK_BODY.replace(
            "## Related Documents\n\n- [Spec](../spec.md)",
            "## Related Documents\n\n### Links\n\n- [Spec](../spec.md)",
        )
        parent = (
            "#### Overview\n\n##### Objective\n\nDo the thing.\n\n"
            "#### Related Documents\n\n#### Links\n\n- [Spec](../spec.md)"
        )
        self.assertTrue(
            self._same(legacy, _common_task_body({"Objective and Parent": parent}))
        )

    def test_unmappable_legacy_bodies_stay_byte_strict(self) -> None:
        unknown = _LEGACY_TASK_BODY + "\n## Mystery\n\nKept.\n"
        moved = _common_task_body({"Remaining Conditions": "All done.\n\nKept."})
        self.assertFalse(self._same(unknown, moved))
        crlf = _LEGACY_TASK_BODY.replace("\n", "\r\n")
        self.assertFalse(self._same(crlf, _common_task_body().replace("\n", "\r\n")))

    def _body_document(self, body: str, status: str = "completed"):
        module = _spec_packages_module()
        text = self.FRONT + body
        record = module.frontmatter_record_from_text(
            pathlib.Path(self.PATH.as_posix()), text
        )
        return module.SpecDocument(
            self.PATH,
            "task",
            "SPEC-0001-TSK-0002",
            status,
            (),
            body=record.body,
            source_text=text,
        )

    def test_legacy_receipt_probe_reads_the_moved_task(self) -> None:
        module = _spec_packages_module()
        receipt = (
            "| Acceptance criterion | Plan work unit | Task result | Durable owner |\n"
            "| --- | --- | --- | --- |\n| 1 | W1 | PASS | N/A: a |\n"
            "| 2 | W2 | PASS | N/A: b |"
        )
        review = (
            "| Acceptance criterion | Acceptance | Evidence |\n| --- | --- | --- |\n"
            "| 1 | accepted | ok |\n| 2 | accepted | ok |"
        )
        registry = mock.Mock(
            common={
                "spec_completion_evidence": {
                    "task_section": "Evidence",
                    "table_headers": (
                        "Acceptance criterion",
                        "Plan work unit",
                        "Task result",
                        "Durable owner",
                    ),
                },
                "review_evidence": {
                    "section": "Criterion Acceptance",
                    "table_headers": ("Acceptance criterion", "Acceptance", "Evidence"),
                    "acceptance_values": ("accepted",),
                },
            }
        )
        legacy = self._body_document(
            _LEGACY_TASK_BODY.replace("| Evidence | Result |", receipt).replace(
                "| Criterion | accepted |", review
            )
        )
        moved_body = _common_task_body(
            {"Results": receipt, "Criterion Decisions": review}
        )
        moved = self._body_document(moved_body)
        edited = self._body_document(moved_body.replace("N/A: a", "N/A: z"))

        def codes(before, current) -> set[str]:
            return {
                finding.code
                for finding in module._validate_legacy_multirow_receipts(
                    (self._package(before),) if before else (),
                    (self._package(current),),
                    registry,
                )
            }

        self.assertEqual({"task-completion-items-invalid"}, codes(None, moved))
        self.assertEqual(set(), codes(legacy, moved))
        self.assertEqual({"task-completion-items-invalid"}, codes(legacy, edited))

    def test_reconciliation_probe_accepts_either_heading_level(self) -> None:
        module = _spec_packages_module()
        registry = mock.Mock(
            common={"task_lifecycle_events": {"section": "Work Log", "subsection": "x"}}
        )
        for body in (
            "## Work Log\n### Lifecycle Event Reconciliation\nx\n",
            "## Execution Log\n### Work Performed\n"
            "#### Lifecycle Event Reconciliation\nx\n",
        ):
            with self.subTest(body=body):
                with self.assertRaisesRegex(
                    module.SpecPackageError, "reconciliation contract is malformed"
                ):
                    module._lifecycle_reconciliation_rows(
                        self._body_document(body), registry
                    )
        self.assertEqual(
            (),
            module._lifecycle_reconciliation_rows(
                self._body_document("## Work Log\n#### Other\nx\n"), registry
            ),
        )

    def test_legacy_table_binding_joins_every_results_section(self) -> None:
        _require_real_history()
        module = _spec_packages_module()
        registry = load_registry_at_revision(GENERATION_6_SOURCE, root=ROOT)
        columns = registry.common["evidence_columns"]
        evidence = (
            f"| {' | '.join(columns)} |\n| {' | '.join('---' for _ in columns)} |\n"
            f"| {' | '.join('x' for _ in columns)} |"
        )
        review = "| Review | Acceptance |\n| --- | --- |\n| 1 | accepted |"
        acceptance = "| Criterion | Acceptance |\n| --- | --- |\n| 1 | accepted |"
        legacy_body = _LEGACY_TASK_BODY.replace(
            "| Evidence | Result |",
            f"{evidence}\n\n## Review Evidence\n\n{review}",
        ).replace("| Criterion | accepted |", acceptance)
        legacy = self._body_document(legacy_body)
        moved_body = _common_task_body(
            {"Results": f"{evidence}\n\n{review}", "Criterion Decisions": acceptance}
        )
        with (
            mock.patch.object(module, "_v6_evidence_rows"),
            mock.patch.object(module, "_criterion_acceptance_rows"),
        ):
            for label, task in (
                ("unmoved", legacy),
                ("moved", self._body_document(moved_body)),
            ):
                with self.subTest(label=label):
                    bound = module._bind_legacy_task_tables(task, legacy, registry)
                    self.assertIs(registry, bound.evidence_registry)
            changed = self._body_document(
                moved_body.replace("| 1 | accepted |\n", "| 2 | accepted |\n", 1)
            )
            with self.assertRaisesRegex(module.SpecPackageError, "must match"):
                module._bind_legacy_task_tables(changed, legacy, registry)

    def _package(self, *tasks):
        module = _spec_packages_module()
        return module.SpecPackage(
            pathlib.Path("docs/03.specs/0001-example"),
            "0001",
            "example",
            module.SpecDocument(
                pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md"),
                "spec",
                "SPEC-0001",
                "in-progress",
                ("REQ-0001",),
                body="## Acceptance Criteria\n1. First.\n",
            ),
            None,
            tuple(tasks),
            (),
        )

    def _twins(self):
        legacy = self._document(_LEGACY_TASK_BODY)
        moved = self._document(_common_task_body())
        edited = self._document(
            _common_task_body().replace("Do the thing.", "Do a thing.")
        )
        return legacy, ((moved, True), (edited, False))

    def test_mainline_admission_keeps_a_heading_moved_task(self) -> None:
        module = _spec_packages_module()
        legacy, twins = self._twins()
        for current, admitted in twins:
            with self.subTest(admitted=admitted):
                self.assertEqual(
                    frozenset({self.PATH}) if admitted else frozenset(),
                    module._mainline_historical_terminal_tasks(
                        (),
                        (self._package(legacy),),
                        (self._package(legacy),),
                        (self._package(current),),
                    ),
                )

    def test_v6_admission_keeps_a_heading_moved_task_and_reads_its_source(
        self,
    ) -> None:
        module = _spec_packages_module()
        legacy, twins = self._twins()
        rows = (("E1", "1", "W1", "check", "input", "PASS", "here", "accepted"),)
        proof = module._MigrationProof("a" * 40, self.PATH)
        for current, admitted in twins:
            with (
                self.subTest(admitted=admitted),
                mock.patch.object(module, "_migration_proof", return_value=proof),
                mock.patch.object(
                    module,
                    "_load_base_spec_packages",
                    return_value=(self._package(legacy),),
                ),
                mock.patch.object(module, "load_registry_at_revision"),
                mock.patch.object(
                    module, "_v5_evidence_rows", return_value=rows
                ) as read,
            ):
                historical, pairs = module._v6_historical_admission(
                    pathlib.Path("/repo/docs/03.specs"),
                    (self._package(current),),
                    mock.sentinel.registry,
                    None,
                    frozenset(),
                    {},
                )
                self.assertEqual(
                    frozenset({self.PATH}) if admitted else frozenset(), historical
                )
                if admitted:
                    self.assertEqual({self.PATH: frozenset({("1", "W1")})}, pairs)
                    self.assertIs(legacy, read.call_args.args[0])
                else:
                    read.assert_not_called()

    def test_v7_admission_keeps_a_heading_moved_task(self) -> None:
        module = _spec_packages_module()
        legacy, twins = self._twins()
        source = self._package(legacy)
        for current, admitted in twins:
            with (
                self.subTest(admitted=admitted),
                mock.patch.object(
                    module, "previous_generation_revision", return_value="b" * 40
                ),
                mock.patch.object(module, "load_registry_at_revision"),
                mock.patch.object(
                    module, "_v6_historical_admission", return_value=(frozenset(), {})
                ),
                mock.patch.object(
                    module,
                    "_v6_evidence_contract",
                    return_value=mock.Mock(acceptance={}),
                ),
                mock.patch.object(module, "_v6_evidence_rows", return_value=()),
            ):
                historical, _ = module._v7_historical_admission(
                    pathlib.Path("/repo/docs/03.specs"),
                    (self._package(current),),
                    mock.sentinel.registry,
                    None,
                    frozenset(),
                    {},
                    (source,),
                )
                self.assertEqual(
                    frozenset({self.PATH}) if admitted else frozenset(), historical
                )

    def test_v5_admission_keeps_a_heading_moved_task(self) -> None:
        module = _spec_packages_module()
        legacy, twins = self._twins()
        registry = mock.Mock(
            common={
                "spec_completion_evidence": {
                    "spec_section": "Acceptance Criteria",
                    "plan_section": "Work Breakdown",
                }
            }
        )
        integration = mock.Mock(revision="c" * 40, main_revision="d" * 40)
        proof = module._MigrationProof("a" * 40, self.PATH)

        def base(root, *, base_ref, context):
            return (self._package(legacy),) if base_ref == "a" * 40 else ()

        for current, admitted in twins:
            with (
                self.subTest(admitted=admitted),
                mock.patch.object(module, "_migration_proof", return_value=proof),
                mock.patch.object(
                    module,
                    "load_registry_document_at_revision",
                    return_value={"common": {"lifecycle_generation": 4}},
                ),
                mock.patch.object(
                    module, "validate_registry_at_revision", return_value=[]
                ),
                mock.patch.object(
                    module, "load_registry_at_revision", return_value=registry
                ),
                mock.patch.object(module, "_load_base_spec_packages", side_effect=base),
                mock.patch.object(
                    module, "_generation_integration", return_value=integration
                ),
                mock.patch.object(
                    module, "_legacy_completed_task_pairs", return_value={}
                ),
            ):
                historical, _, _ = module._v5_historical_admission(
                    pathlib.Path("/repo/docs/03.specs"),
                    (self._package(current),),
                    mock.sentinel.registry,
                    None,
                )
                self.assertEqual(
                    frozenset({self.PATH}) if admitted else frozenset(), historical
                )


_HANDOFF_ROOT = pathlib.PurePosixPath("docs/03.specs/0001-example")
# W2 also carries criterion 1, so criterion 1 has two Plan Work Units.
_TWO_UNIT_PLAN = dataclasses.replace(
    _generation6.PLAN,
    body=_generation6.PLAN.body.replace(
        "| W2 | 2 | Second | W1 | TSK-0001 |", "| W2 | 1, 2 | Second | W1 | TSK-0001 |"
    ),
)
# W2 is assigned to a second Task too.
_SHARED_UNIT_PLAN = dataclasses.replace(
    _TWO_UNIT_PLAN,
    body=_TWO_UNIT_PLAN.body.replace(
        "| W1 | TSK-0001 |", "| W1 | TSK-0001, TSK-0002 |"
    ),
)
_EVIDENCE_HEADER = (
    "## Evidence\n\n"
    "| Evidence | Criteria | Work Unit | Check | Input | Result | Location "
    "| Required | Resolves |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
)
_DECISION_HEADER = (
    "\n## Criterion Acceptance\n\n"
    "| Criterion | Acceptance | Evidence | Decision | Current Owner |\n"
    "| --- | --- | --- | --- | --- |\n"
)


def _evidence_row(
    name: str,
    criteria: str,
    unit: str,
    result: str = "PASS",
    *,
    required: str = "required",
    resolves: str = "-",
) -> str:
    return (
        f"| {name} | {criteria} | {unit} | Unit | candidate A | {result} | receipt "
        f"| {required} | {resolves} |\n"
    )


def _decision_row(
    criterion: str, evidence: str = "-", acceptance: str = "accepted"
) -> str:
    return (
        f"| {criterion} | {acceptance} | {evidence} | reviewed "
        "| [Owner](../spec.md) |\n"
    )


def _handoff_task(
    evidence: str,
    decisions: str | None,
    *,
    number: int = 1,
    status: str = "in-progress",
    items: tuple[tuple[str, ...], ...] = (),
    cancellation: object = None,
):
    return _spec_packages_module().SpecDocument(
        _HANDOFF_ROOT / f"01.tasks/tsk-000{number}-work.md",
        "task",
        f"SPEC-0001-TSK-000{number}",
        status,
        ("SPEC-0001-PLAN-0001",),
        f"{_EVIDENCE_HEADER}{evidence}"
        + (
            "\n## Criterion Acceptance\n\nNone.\n"
            if decisions is None
            else f"{_DECISION_HEADER}{decisions}"
        ),
        cancellation=cancellation,
        items=items,
    )


class AcceptanceDecisionTests(unittest.TestCase):
    """H-W04-1: acceptance under sdlc.md 1.9.0 and the cited-evidence rules."""

    def findings(
        self,
        tasks,
        *,
        spec=_generation6.SPEC,
        plan=_TWO_UNIT_PLAN,
        before=(),
        before_plan=None,
    ):
        spec_packages = _spec_packages_module()
        registry = load_current_registry()

        def package(members, members_plan, evidence=None):
            return spec_packages.SpecPackage(
                pathlib.Path(_HANDOFF_ROOT),
                "0001",
                "example",
                spec,
                members_plan,
                tuple(members),
                (),
                evidence,
            )

        evidence = spec_packages._v6_evidence_contract(
            spec, plan, tuple(tasks), registry
        )
        return spec_packages._acceptance_findings(
            (package(before, before_plan or plan),) if before else (),
            (package(tasks, plan, evidence),),
            registry,
            registry,
        )

    def test_draft_package_cannot_record_a_fresh_acceptance(self) -> None:
        task = _handoff_task(
            _evidence_row("One", "1", "W1") + _evidence_row("Two", "1, 2", "W2"),
            _decision_row("1", "One") + _decision_row("2", "Two"),
            status="draft",
        )
        self.assertEqual((), self.findings((task,)))
        draft = {
            "spec": dataclasses.replace(_generation6.SPEC, status="draft"),
            "plan": dataclasses.replace(_TWO_UNIT_PLAN, status="draft"),
        }
        findings = self.findings((task,), **draft)
        self.assertEqual(
            {"acceptance-without-approved-parents"}, {f.code for f in findings}
        )
        self.assertEqual((), self.findings((task,), before=(task,), **draft))
        disposed = dataclasses.replace(
            task,
            body=task.body.replace(
                _decision_row("1", "One"),
                _decision_row("1", "-", "not-required"),
            ),
        )
        self.assertNotEqual(disposed.body, task.body)
        self.assertEqual((), self.findings((disposed,)))
        for before in ((), (task,)):
            with self.subTest(new=not before):
                findings = self.findings((disposed,), before=before, **draft)
                self.assertTrue(any("criterion 1" in f.message for f in findings))
        self.assertEqual((), self.findings((disposed,), before=(disposed,), **draft))

    def test_accepted_needs_a_pass_for_every_assigned_pair(self) -> None:
        for second, expected in (
            (
                _evidence_row("Two", "2", "W2"),
                "criterion 1 has no PASS for Work Unit W2",
            ),
            (_evidence_row("Two", "1, 2", "W2"), None),
        ):
            task = _handoff_task(
                _evidence_row("One", "1", "W1") + second,
                _decision_row("1", "One") + _decision_row("2", "Two"),
            )
            with self.subTest(expected=expected):
                found = self.findings((task,))
                if expected is None:
                    self.assertEqual((), found)
                else:
                    self.assertEqual(
                        [("acceptance-unsupported", task.path.as_posix())],
                        [(finding.code, finding.path) for finding in found],
                    )
                    self.assertIn(expected, found[0].message)

    def test_accepted_cites_a_pass_row_for_its_own_criterion(self) -> None:
        rows = (
            _evidence_row("Broken", "1", "W1", "ERROR", required="optional")
            + _evidence_row("One", "1", "W1")
            + _evidence_row("Two", "1, 2", "W2")
        )
        for cited, expected in (
            ("Broken", "must cite a PASS row"),
            ("Two, Broken", "Broken, a non-PASS row no later row resolves"),
            ("One", None),
        ):
            task = _handoff_task(
                rows, _decision_row("1", cited) + _decision_row("2", "Two")
            )
            with self.subTest(cited=cited):
                found = self.findings((task,))
                if expected is None:
                    self.assertEqual((), found)
                else:
                    self.assertEqual(1, len(found))
                    self.assertIn(expected, found[0].message)

    def test_a_later_row_resolves_a_cited_non_pass_row(self) -> None:
        rows = (
            _evidence_row("Broken", "1", "W1", "ERROR", required="optional")
            + _evidence_row("Fixed", "1", "W1", resolves="Broken")
            + _evidence_row("Two", "1, 2", "W2")
        )
        task = _handoff_task(
            rows, _decision_row("1", "Broken, Fixed") + _decision_row("2", "Two")
        )
        self.assertEqual((), self.findings((task,)))

    def test_a_cancelled_task_or_item_leaves_its_pairs_open(self) -> None:
        first = _evidence_row("One", "1", "W1")
        decisions = _decision_row("1", "One") + _decision_row("2", "-", "pending")
        # W2 sits only in a cancelled item, so criterion 1 owes it no PASS.
        items = (
            ("A", "W1", "First", "@owner", "completed", "-"),
            ("B", "W2", "Second", "@owner", "cancelled", "Withdrawn"),
        )
        self.assertEqual(
            (), self.findings((_handoff_task(first, decisions, items=items),))
        )
        running = (items[0], ("B", "W2", "Second", "@owner", "in-progress", "-"))
        found = self.findings((_handoff_task(first, decisions, items=running),))
        self.assertEqual(1, len(found))
        self.assertIn("criterion 1 has no PASS for Work Unit W2", found[0].message)
        # A PASS recorded only in a cancelled Task does not close a live Task's pair.
        cancelled = _handoff_task(
            _evidence_row("Elsewhere", "1", "W2"),
            None,
            number=2,
            status="cancelled",
            cancellation={
                "criteria_disposition": [{"criterion": "1"}, {"criterion": "2"}]
            },
        )
        found = self.findings(
            (_handoff_task(first, decisions), cancelled), plan=_SHARED_UNIT_PLAN
        )
        self.assertEqual(1, len(found))
        self.assertIn("criterion 1 has no PASS for Work Unit W2", found[0].message)

    def test_a_cancelled_task_neither_decides_nor_blocks_a_criterion(self) -> None:
        # The SDLC gives a criterion's one acceptance row to a current,
        # non-cancelled Task. A cancelled Task's leftover decision row and its
        # open rows stay as history; they do not count against the live owner.
        live = _handoff_task(
            _evidence_row("One", "1", "W1") + _evidence_row("Two", "1", "W2"),
            _decision_row("1", "One, Two") + _decision_row("2", "-", "pending"),
        )
        cancelled = _handoff_task(
            _evidence_row("Old", "1", "W2", "FAIL"),
            _decision_row("1", "Old", "pending"),
            number=2,
            status="cancelled",
            cancellation={
                "criteria_disposition": [{"criterion": "1"}, {"criterion": "2"}]
            },
        )
        self.assertEqual((), self.findings((live, cancelled), plan=_SHARED_UNIT_PLAN))

    def test_a_decision_recorded_earlier_stands_as_recorded(self) -> None:
        unsupported = _handoff_task(
            _evidence_row("One", "1", "W1") + _evidence_row("Two", "2", "W2"),
            _decision_row("1", "One") + _decision_row("2", "Two"),
        )
        self.assertEqual(1, len(self.findings((unsupported,))))
        self.assertEqual((), self.findings((unsupported,), before=(unsupported,)))
        other_owner = dataclasses.replace(
            unsupported,
            body=unsupported.body.replace("[Owner](../spec.md)", "[Other](../plan.md)"),
        )
        self.assertEqual((), self.findings((other_owner,), before=(unsupported,)))
        pending = dataclasses.replace(
            unsupported,
            body=unsupported.body.replace(
                "| 1 | accepted | One |", "| 1 | pending | - |"
            ),
        )
        self.assertEqual(1, len(self.findings((unsupported,), before=(pending,))))

    def test_a_later_change_to_a_cited_row_re_records_the_decision(self) -> None:
        one = _evidence_row("One", "1", "W1")
        two = _evidence_row("Two", "1, 2", "W2")
        supported = _handoff_task(
            one + two, _decision_row("1", "One") + _decision_row("2", "Two")
        )
        self.assertEqual((), self.findings((supported,), before=(supported,)))
        # A cited PASS row edited to an optional ERROR no longer supports it.
        failed = dataclasses.replace(
            supported,
            body=supported.body.replace(
                one, _evidence_row("One", "1", "W1", "ERROR", required="optional")
            ),
        )
        found = self.findings((failed,), before=(supported,))
        self.assertEqual(1, len(found))
        self.assertIn("must cite a PASS row", found[0].message)
        # A cited non-PASS row whose resolving row loses its Resolves is open again.
        broken = _evidence_row("Broken", "1", "W1", "ERROR", required="optional")
        fixed = _evidence_row("Fixed", "1", "W1", resolves="Broken")
        resolved = _handoff_task(
            broken + fixed + two,
            _decision_row("1", "Broken, Fixed") + _decision_row("2", "Two"),
        )
        unresolved = dataclasses.replace(
            resolved,
            body=resolved.body.replace(
                fixed, _evidence_row("Fixed", "1", "W1", resolves="-")
            ),
        )
        self.assertEqual((), self.findings((resolved,), before=(resolved,)))
        found = self.findings((unresolved,), before=(resolved,))
        self.assertEqual(1, len(found))
        self.assertIn("no later row resolves", found[0].message)
        # A row field the rule does not read leaves the decision standing.
        relocated = dataclasses.replace(
            supported, body=supported.body.replace("receipt", "other receipt")
        )
        self.assertEqual((), self.findings((relocated,), before=(supported,)))

    def test_changed_cited_input_needs_approved_parents(self) -> None:
        cited = _evidence_row("One", "1", "W1")
        uncited = _evidence_row("Extra", "1", "W1")
        task = _handoff_task(
            cited + _evidence_row("Two", "1, 2", "W2") + uncited,
            _decision_row("1", "One") + _decision_row("2", "Two"),
            status="blocked",
        )
        review = {
            "spec": dataclasses.replace(_generation6.SPEC, status="in-review"),
            "plan": dataclasses.replace(_TWO_UNIT_PLAN, status="in-review"),
        }
        for original, correction in (
            (cited, cited.replace("receipt", "updated receipt location")),
            (uncited, uncited.replace("candidate A", "candidate B")),
        ):
            with self.subTest(row=original):
                retained = dataclasses.replace(
                    task, body=task.body.replace(original, correction)
                )
                self.assertEqual(
                    (), self.findings((retained,), before=(task,), **review)
                )

        changed = dataclasses.replace(
            task,
            body=task.body.replace(cited, cited.replace("candidate A", "candidate B")),
        )
        self.assertEqual((), self.findings((changed,), before=(task,)))
        findings = self.findings((changed,), before=(task,), **review)
        self.assertEqual(
            [("acceptance-without-approved-parents", task.path.as_posix())],
            [(finding.code, finding.path) for finding in findings],
        )
        self.assertIn("criterion 1", findings[0].message)

    def test_a_work_unit_newly_assigned_to_the_criterion_needs_its_pass(self) -> None:
        # W2 carries only criterion 2 in the base Plan, then criterion 1 as well.
        task = _handoff_task(
            _evidence_row("One", "1", "W1") + _evidence_row("Two", "2", "W2"),
            _decision_row("1", "One") + _decision_row("2", "Two"),
        )
        self.assertEqual(
            (),
            self.findings(
                (task,),
                plan=_generation6.PLAN,
                before=(task,),
                before_plan=_generation6.PLAN,
            ),
        )
        found = self.findings(
            (task,),
            plan=_TWO_UNIT_PLAN,
            before=(task,),
            before_plan=_generation6.PLAN,
        )
        self.assertEqual(1, len(found))
        self.assertIn("criterion 1 has no PASS for Work Unit W2", found[0].message)

    def test_the_gate_route_surfaces_an_unsupported_decision(self) -> None:
        """The lifecycle gate, not only the helper, reports the finding."""

        spec_packages = _spec_packages_module()
        registry = load_current_registry()
        registry_path = pathlib.Path("docs/99.templates/registry.json")
        schema_path = pathlib.Path(
            "docs/99.templates/01.contracts/document-profile.schema.json"
        )
        legacy = _generation6.generation6_registry()
        earlier = json.loads((ROOT / registry_path).read_text())
        for key in (
            "contract_id",
            "lifecycle_generation",
            "evidence_columns",
            "criterion_acceptance_columns",
            "result_domain",
        ):
            earlier["common"][key] = legacy.common[key]
        rows = (
            _evidence_row("One", "1", "W1")
            + _evidence_row("Broken", "1", "W1", "ERROR", required="optional")
            + _evidence_row("Two", "2", "W2")
        )
        pending = _decision_row("1", "-", "pending") + _decision_row(
            "2", "-", "pending"
        )

        def with_log(task):  # the event reader needs a Work Log section
            return dataclasses.replace(
                task, body=f"{task.body}\n## Work Log\n\nNone.\n"
            )

        base_task = with_log(_handoff_task(rows, pending))
        accepted = with_log(
            _handoff_task(
                rows, _decision_row("1", "Broken") + _decision_row("2", "Two")
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)

            def git(*args):
                subprocess.run(
                    ["git", "-C", str(root), *args], check=True, capture_output=True
                )

            def write(document):
                target = root / document.path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
                    f"---\nartifact_id: {document.artifact_id}\n"
                    f"status: {document.status}\n"
                    f"parent_ids: {json.dumps(document.parent_ids)}\n---\n\n"
                    f"{document.body}"
                )

            git("init", "-q")
            git("config", "core.hooksPath", "")
            git("config", "user.name", "Gate Fixture")
            git("config", "user.email", "fixture@example.invalid")
            (root / schema_path).parent.mkdir(parents=True)
            (root / schema_path).write_text((ROOT / schema_path).read_text())
            (root / registry_path).write_text(json.dumps(earlier))
            for document in (
                _generation6.SPEC,
                _generation6.PLAN,
                _generation6.task("", ""),
            ):
                write(document)
            git("add", ".")
            git("commit", "-qm", "generation 6 source")
            (root / registry_path).write_text(
                json.dumps(
                    recorded_registry_document(
                        json.loads((ROOT / registry_path).read_text())
                    )
                )
            )
            write(base_task)
            git("add", ".")
            git("commit", "-qm", "base")

            def codes(task):
                package = spec_packages.SpecPackage(
                    root / _HANDOFF_ROOT,
                    "0001",
                    "example",
                    _generation6.SPEC,
                    _generation6.PLAN,
                    (task,),
                    (),
                    spec_packages._v6_evidence_contract(
                        _generation6.SPEC, _generation6.PLAN, (task,), registry
                    ),
                )
                result = (
                    spec_packages.validate_repository_spec_package_lifecycle_details(
                        root, (package,), base_ref="HEAD", registry=registry
                    )
                )
                return {finding.code for finding in result.findings}

            self.assertNotIn("acceptance-unsupported", codes(base_task))
            self.assertIn("acceptance-unsupported", codes(accepted))

    def test_acceptance_with_only_a_merged_pull_request_note_is_rejected(self) -> None:
        spec_packages = _spec_packages_module()
        run = _evidence_row("Run", "1", "W1", "NOT_RUN")
        for evidence, cited, message in (
            (_evidence_row("Two", "2", "W2"), "PR 12 merged", "this Task's Evidence"),
            (run, "-", "no PASS evidence"),
            (run, "Run", "no PASS evidence"),
        ):
            task = _handoff_task(
                evidence,
                _decision_row("1", cited).replace("reviewed", "PR 12 merged")
                + _decision_row("2", "-", "pending"),
            )
            with self.subTest(evidence=evidence, cited=cited):
                with self.assertRaisesRegex(spec_packages.SpecPackageError, message):
                    spec_packages._v6_evidence_contract(
                        _generation6.SPEC,
                        _generation6.PLAN,
                        (task,),
                        load_current_registry(),
                    )

    def test_a_cancelled_pair_blocks_the_older_format_rule(self) -> None:
        spec_packages = _spec_packages_module()
        spec = dataclasses.replace(
            _generation6.SPEC, body="## Acceptance Criteria\n\n1. First.\n"
        )
        plan = dataclasses.replace(
            _generation6.PLAN,
            body=_generation6.PLAN.body.replace(
                "| W2 | 2 | Second | W1 | TSK-0001 |",
                "| W2 | 1 | Second | W1 | TSK-0002 |",
            ),
        )
        first = _handoff_task("", None, status="completed")

        def readiness(admitted, *tasks):
            evidence = spec_packages._v6_evidence_contract(
                spec,
                plan,
                tasks,
                load_current_registry(),
                frozenset(admitted),
                admitted,
            )
            package = spec_packages.SpecPackage(
                pathlib.Path(_HANDOFF_ROOT), "0001", "example", spec, plan, tasks, ()
            )
            return spec_packages.archive_readiness_findings(package, evidence)

        cancelled = _handoff_task(
            _evidence_row("Dropped", "1", "W2", "CANCELLED", required="optional"),
            None,
            number=2,
            status="cancelled",
            cancellation={"criteria_disposition": [{"criterion": "1"}]},
        )
        self.assertEqual(
            ("criterion 1 is not accepted",),
            readiness({first.path: frozenset({("1", "W1")})}, first, cancelled),
        )
        second = _handoff_task("", None, number=2, status="completed")
        self.assertEqual(
            (),
            readiness(
                {
                    first.path: frozenset({("1", "W1")}),
                    second.path: frozenset({("1", "W2")}),
                },
                first,
                second,
            ),
        )
        # A criterion held only by a cancelled Task stays open as well.
        only_cancelled = dataclasses.replace(
            plan, body=plan.body.replace("| TSK-0001 |", "| TSK-0002 |")
        )
        package = spec_packages.SpecPackage(
            pathlib.Path(_HANDOFF_ROOT),
            "0001",
            "example",
            spec,
            only_cancelled,
            (cancelled,),
            (),
        )
        evidence = spec_packages._v6_evidence_contract(
            spec, only_cancelled, (cancelled,), load_current_registry()
        )
        self.assertEqual(
            ("criterion 1 is not accepted",),
            spec_packages.archive_readiness_findings(package, evidence),
        )


class ParentAuthorityBranchTests(unittest.TestCase):
    """H-W04-4: the Plan, cancelled-Spec and orphan-Task branches."""

    def authority(self, spec: str, plan: str, *tasks: str) -> None:
        spec_packages = _spec_packages_module()
        spec_packages._validate_execution_states(
            spec_packages.SpecDocument(
                _HANDOFF_ROOT / "spec.md", "spec", "SPEC-0001", spec, ()
            ),
            spec_packages.SpecDocument(
                _HANDOFF_ROOT / "plan.md", "plan", "SPEC-0001-PLAN-0001", plan, ()
            ),
            tuple(
                spec_packages.SpecDocument(
                    _HANDOFF_ROOT / f"01.tasks/tsk-000{number}-work.md",
                    "task",
                    f"SPEC-0001-TSK-000{number}",
                    status,
                    (),
                )
                for number, status in enumerate(tasks, 1)
            ),
            load_current_registry(),
        )

    def test_a_plan_cannot_end_before_its_spec(self) -> None:
        spec_packages = _spec_packages_module()
        for spec in ("draft", "in-review", "approved"):
            with self.subTest(spec=spec):
                with self.assertRaisesRegex(
                    spec_packages.SpecPackageError, "Plan cannot end before its Spec"
                ):
                    self.authority(spec, "cancelled")
        self.authority("cancelled", "cancelled")

    def test_new_task_or_item_closure_needs_approved_parents(self) -> None:
        module = _spec_packages_module()
        registry = load_current_registry()
        for status, items in (
            ("completed", ()),
            (
                "blocked",
                (
                    ("A", "W1", "First", "@owner", "completed", "-"),
                    ("B", "W2", "Second", "@owner", "blocked", "Waiting"),
                ),
            ),
        ):
            with self.subTest(status=status):
                task = _handoff_task("", None, status=status, items=items)
                edges = (
                    (("ready", "in-progress"), ("in-progress", "completed"))
                    if status == "completed"
                    else (("ready", "blocked"),)
                )
                event_rows = "".join(
                    f"| {task.artifact_id} | {before} | {after} | #execution |\n"
                    for before, after in (("draft", "ready"), *edges)
                )
                task = dataclasses.replace(
                    task,
                    body=task.body
                    + (
                        "\n## Work Log\n\n### Execution\n\nResult recorded.\n\n"
                        "### Lifecycle Events\n\n| Artifact | From | To | Evidence |\n"
                        "| --- | --- | --- | --- |\n" + event_rows
                    ),
                )
                package = module.SpecPackage(
                    pathlib.Path(_HANDOFF_ROOT),
                    "0001",
                    "example",
                    dataclasses.replace(_generation6.SPEC, status="draft"),
                    dataclasses.replace(_TWO_UNIT_PLAN, status="draft"),
                    (task,),
                    (),
                )
                approved = dataclasses.replace(
                    package, spec=_generation6.SPEC, plan=_TWO_UNIT_PLAN
                )
                empty = dataclasses.replace(package, tasks=())
                empty_approved = dataclasses.replace(approved, tasks=())

                def codes(base, candidate):
                    findings, _ = module._validate_task_lifecycle_events(
                        (base,), (candidate,), registry
                    )
                    return {finding.code for finding in findings}

                code = "completion-without-approved-parents"
                self.assertEqual({code}, codes(empty, package))
                self.assertEqual(set(), codes(package, package))
                self.assertEqual(set(), codes(empty_approved, approved))

    def test_a_cancelled_spec_needs_a_cancelled_plan_and_terminal_tasks(self) -> None:
        spec_packages = _spec_packages_module()
        self.authority("cancelled", "cancelled", "completed", "cancelled")
        for plan, tasks in (
            ("approved", ()),
            ("draft", ("cancelled",)),
            ("cancelled", ("in-progress",)),
            ("cancelled", ("completed", "blocked")),
            ("cancelled", ("draft",)),
        ):
            with self.subTest(plan=plan, tasks=tasks):
                with self.assertRaisesRegex(
                    spec_packages.SpecPackageError,
                    "terminal package contains an active Plan or Task",
                ):
                    self.authority("cancelled", plan, *tasks)

    def test_an_orphan_task_is_rejected_where_it_meets_evidence(self) -> None:
        spec_packages = _spec_packages_module()
        registry = load_current_registry()
        task = _handoff_task(_evidence_row("One", "1", "W1"), _decision_row("1", "One"))
        legacy = dataclasses.replace(
            registry, common={**registry.common, "lifecycle_generation": 5}
        )
        for call, registry_in_use, message in (
            (spec_packages._v6_evidence_contract, registry, "generation 6 Task"),
            (spec_packages._v5_evidence_contract, legacy, "generation 5 Task"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(
                    spec_packages.SpecPackageError,
                    f"{message} evidence requires a Plan",
                ):
                    call(_generation6.SPEC, None, (task,), registry_in_use)
        # A package with no Task and no Plan has nothing to prove.
        self.assertEqual(
            frozenset(),
            spec_packages._v6_evidence_contract(
                _generation6.SPEC, None, (), registry
            ).pass_pairs,
        )

    def test_an_orphan_task_file_is_rejected_by_the_loader(self) -> None:
        spec_packages = _spec_packages_module()
        for contracts, message in (
            ({}, "task parent must match its owning Plan contract"),
            ({"_current_contracts": False}, "item evidence requires a Plan"),
        ):
            with self.subTest(message=message), tempfile.TemporaryDirectory() as root:
                stage = pathlib.Path(root) / "docs/03.specs"
                _write_package(stage, plan=False, task=True)
                with self.assertRaisesRegex(spec_packages.SpecPackageError, message):
                    spec_packages.load_spec_packages(stage, **contracts)


_PROMOTION_MAP = """
## Promotion Map

### Durable Meaning

The contract lives in `docs/00.workspace/03.process/0006-sdlc.md` and
`docs/99.templates/registry.json`, the glossary and [the Task](01.tasks/tsk-0001-work.md).

### Owner and Receipt

Owner @owner; the receipt is TSK-0001.
"""


class PromotionReadinessTests(unittest.TestCase):
    """H-W04-2: readiness reads each target path the Promotion Map names."""

    def readiness(
        self,
        receipt: str | None,
        *,
        promotion_map: str = _PROMOTION_MAP,
        status: str = "approved",
    ) -> tuple[str, ...]:
        spec_packages = _spec_packages_module()
        registry = _generation6.generation6_registry()
        spec = dataclasses.replace(_generation6.SPEC, status=status)
        plan = dataclasses.replace(
            _generation6.PLAN,
            status=status,
            body=_generation6.PLAN.body + promotion_map,
        )
        done = _generation6.task(_generation6.PASS_BOTH, _generation6.ACCEPT_BOTH)
        done = dataclasses.replace(
            done,
            status="completed",
            body=done.body
            + (
                ""
                if receipt is None
                else f"\n## Handoff\n\n### Promotion Receipt\n\n{receipt}\n"
                "\n### Next Owner\n\n@owner\n"
            ),
        )
        evidence = spec_packages._v6_evidence_contract(spec, plan, (done,), registry)
        package = spec_packages.SpecPackage(
            pathlib.Path(_HANDOFF_ROOT), "0001", "example", spec, plan, (done,), ()
        )
        return spec_packages.archive_readiness_findings(package, evidence)

    def test_a_target_in_no_receipt_keeps_the_package_unready(self) -> None:
        self.assertEqual(
            (
                "Promotion Map target docs/99.templates/registry.json "
                "appears in no Promotion Receipt",
            ),
            self.readiness(
                "Updated `docs/00.workspace/03.process/0006-sdlc.md` in commit abc1234."
            ),
        )
        self.assertEqual(
            (
                "Promotion Map target docs/00.workspace/03.process/0006-sdlc.md "
                "appears in no Promotion Receipt",
                "Promotion Map target docs/99.templates/registry.json "
                "appears in no Promotion Receipt",
            ),
            self.readiness(None),
        )
        # A longer file name does not stand for the target's own name.
        self.assertEqual(
            (
                "Promotion Map target docs/00.workspace/03.process/0006-sdlc.md "
                "appears in no Promotion Receipt",
            ),
            self.readiness("`docs/other-sdlc.md` and `registry.json`"),
        )

    def test_a_receipt_naming_every_target_or_its_no_update_reason_is_ready(
        self,
    ) -> None:
        for receipt in (
            "`docs/00.workspace/03.process/0006-sdlc.md`, `docs/99.templates/registry.json` (abc1234)",
            "Updated `docs/00.workspace/03.process/0006-sdlc.md`; `registry.json` abbreviates its path.",
            "Updated `0006-sdlc.md`. No durable update to `registry.json` is needed: "
            "the change is read-only.",
        ):
            with self.subTest(receipt=receipt):
                self.assertEqual((), self.readiness(receipt))

    def test_only_a_named_target_path_is_read(self) -> None:
        # Prose targets and package-local links name no repository path.
        prose = """
## Promotion Map

### Durable Meaning

The glossary and the Task and Plan templates hold it, per
[the Task](01.tasks/tsk-0001-work.md) and `01.tasks/tsk-0001-work.md`.

### Owner and Receipt

Owner @owner.
"""
        self.assertEqual((), self.readiness("None.", promotion_map=prose))
        self.assertEqual((), self.readiness(None, promotion_map=prose))

    def test_a_cancelled_package_needs_no_promotion(self) -> None:
        self.assertEqual((), self.readiness(None, status="cancelled"))

    def test_a_shared_file_name_needs_the_full_path(self) -> None:
        def promotion_map(*paths: str) -> str:
            named = ", ".join(f"`{path}`" for path in paths)
            return (
                "\n## Promotion Map\n\n### Durable Meaning\n\n"
                f"The contract lives in {named}.\n\n"
                "### Owner and Receipt\n\nOwner @owner.\n"
            )

        both = promotion_map("docs/03.specs/README.md", "scripts/README.md")
        message = "Promotion Map target {} appears in no Promotion Receipt"
        # The other README does not stand for the target of the same name.
        self.assertEqual(
            (message.format("docs/03.specs/README.md"),),
            self.readiness("`scripts/README.md`", promotion_map=both),
        )
        self.assertEqual(
            (),
            self.readiness(
                "`docs/03.specs/README.md` and `scripts/README.md`",
                promotion_map=both,
            ),
        )
        # A bare shared name is ambiguous between two targets.
        self.assertEqual(
            (
                message.format("docs/03.specs/README.md"),
                message.format("scripts/README.md"),
            ),
            self.readiness("`README.md`", promotion_map=both),
        )
        # A lone target may be abbreviated to its bare name, not to another path.
        lone = promotion_map("docs/03.specs/README.md")
        self.assertEqual((), self.readiness("`README.md`", promotion_map=lone))
        self.assertEqual(
            (message.format("docs/03.specs/README.md"),),
            self.readiness("`scripts/README.md`", promotion_map=lone),
        )

    def test_a_cancelled_task_receipt_covers_no_target(self) -> None:
        spec_packages = _spec_packages_module()
        receipt = (
            "\n## Handoff\n\n### Promotion Receipt\n\n"
            "`docs/00.workspace/03.process/0006-sdlc.md` and `docs/99.templates/registry.json`\n"
            "\n### Next Owner\n\n@owner\n"
        )
        plan = dataclasses.replace(
            _generation6.PLAN, body=_generation6.PLAN.body + _PROMOTION_MAP
        )
        live = dataclasses.replace(
            _generation6.task("", ""), status="completed", body="## Evidence\n"
        )

        def findings(status: str):
            carrier = dataclasses.replace(
                _generation6.second_task("", ""), status=status, body=receipt
            )
            return spec_packages._promotion_findings(
                spec_packages.SpecPackage(
                    pathlib.Path(_HANDOFF_ROOT),
                    "0001",
                    "example",
                    _generation6.SPEC,
                    plan,
                    (live, carrier),
                    (),
                )
            )

        self.assertEqual((), findings("completed"))
        self.assertEqual(2, len(findings("cancelled")))


_CORE_PLAN_TABLE = (
    "## Work Breakdown\n\n### Work Units\n\n"
    "| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |\n"
    "| --- | --- | --- | --- | --- | --- | --- |\n"
    "| W1 | First | None | TSK-0001 | docs/ | 1 | C1 |\n"
    "| W2 | Second | W1 | TSK-0001 | docs/ | 2 | C1 |\n"
    "\n### Dependency Edges\n\nW2 follows W1.\n"
)
_CORE_EVIDENCE_HEADER = (
    "## Verification Evidence\n\n### Results\n\n"
    "| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config "
    "| Command | Exit | Result | Location | Required | Resolves |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
)
_CORE_DECISION_HEADER = (
    "\n## Acceptance Decision\n\n### Criterion Decisions\n\n"
    "| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By "
    "| Current Owner | Reassigned To |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
)


def _core_evidence_row(
    name: str,
    criteria: str,
    unit: str,
    result: str = "PASS",
    *,
    method: str = "automated",
    exit_code: str = "0",
    required: str = "true",
    resolves: str = "-",
    command: str = "unit run",
) -> str:
    return (
        f"| {name} | {criteria} | {unit} | {method} | candidate A | python 3 "
        f"| {command} | {exit_code} | {result} | receipt | {required} | {resolves} |\n"
    )


def two_rows() -> str:
    return _core_evidence_row("One", "1", "W1") + _core_evidence_row("Two", "2", "W2")


def _core_decision_row(criterion: str, evidence: str, intent: str = "accept") -> str:
    return (
        f"| {criterion} | {intent} | accepted | {evidence} | reviewed | owner "
        "| [Owner](../spec.md) | - |\n"
    )


class SpecParentIdentityTests(unittest.TestCase):
    """A Spec cites the parents the Registry spec profile allows."""

    def test_spec_parents_accept_product_and_workspace_architecture(self):
        module = _spec_packages_module()
        allowed = load_current_registry().profiles["spec"]["traceability"][
            "allowed_parent_profiles"
        ]
        self.assertIn("ws-architecture-description", allowed)
        self.assertIn("ws-architecture-decision", allowed)

        def spec(*parents: str):
            return module.SpecDocument(
                pathlib.PurePosixPath("docs/03.specs/0001-example/spec.md"),
                "spec",
                "SPEC-0001",
                "draft",
                parents,
                "",
            )

        module._validate_spec_parents(
            spec(
                "REQ-0001", "PROD-AD-0001", "PROD-ADR-0001", "WS-AD-0001", "WS-ADR-0001"
            )
        )
        for parent in ("ws-ad-0001", "WS-AR-0001", "WS-ADR-01", "WS-ADRX-0001"):
            with (
                self.subTest(parent=parent),
                self.assertRaises(module.SpecPackageError),
            ):
                module._validate_spec_parents(spec(parent))


class ShallowNewRootTests(unittest.TestCase):
    """A Registry that records no package (first_package 1) needs no earlier
    generation, so even a depth-1 clone reads Stage 03; a Registry whose
    recorded packages end later still refuses without its history."""

    @staticmethod
    def _spec_text() -> str:
        template = (
            ROOT / "docs/99.templates/02.templates/03.specs/spec.template.md"
        ).read_text(encoding="utf-8")
        values = {
            "ARTIFACT_ID": "SPEC-0001",
            "PARENT_ID": "REQ-0012",
            "OWNER": "@buenhyden",
            "UPDATED": "2026-12-16",
            "CREATED": "2026-12-16",
            "TITLE": "Fixture",
            "ACCEPTANCE_CRITERIA": "- **AC-0001**: The fixture loads.",
        }
        return re.sub(
            r"\{\{([A-Z_]+)\}\}",
            lambda match: values.get(match.group(1), "Fixture value."),
            template,
        )

    def _shallow(self, tmp: pathlib.Path, registry_text: str, package: bool):
        source = tmp / "source"
        stage = source / "docs/03.specs"
        stage.mkdir(parents=True)
        (stage / "README.md").write_text("# Specs\n", encoding="utf-8")
        if package:
            (stage / "0001-fixture").mkdir()
            (stage / "0001-fixture/spec.md").write_text(
                self._spec_text(), encoding="utf-8"
            )
        shutil.copytree(
            ROOT / "docs/99.templates/01.contracts",
            source / "docs/99.templates/01.contracts",
        )
        (source / "docs/99.templates/registry.json").write_text(
            registry_text, encoding="utf-8"
        )
        subprocess.run(("git", "init", "-q"), cwd=source, check=True)
        subprocess.run(("git", "add", "-A"), cwd=source, check=True)
        _git_commit(source, "root")
        _git_commit(source, "child", allow_empty=True)
        clone = tmp / "clone"
        subprocess.run(
            ("git", "clone", "-q", "--depth", "1", f"file://{source}", str(clone)),
            check=True,
        )
        return clone

    def test_a_depth_1_clone_of_the_new_root_loads_stage_03(self):
        from scripts.lib.document_governance import spec_packages

        current = (ROOT / "docs/99.templates/registry.json").read_text()
        for package in (False, True):
            with self.subTest(package=package), tempfile.TemporaryDirectory() as tmp:
                clone = self._shallow(pathlib.Path(tmp), current, package)
                self.assertTrue(spec_packages._frozen_history(clone))
                loaded = spec_packages.load_spec_packages(
                    clone / "docs/03.specs", registry=_load_registry()
                )
                self.assertEqual(
                    ["0001"] if package else [], [p.number for p in loaded]
                )

    def test_a_registry_that_records_packages_still_refuses_without_history(self):
        from scripts.lib.document_governance import spec_packages

        recorded = json.dumps(
            recorded_registry_document(
                json.loads((ROOT / "docs/99.templates/registry.json").read_text())
            )
        )
        with tempfile.TemporaryDirectory() as tmp:
            clone = self._shallow(pathlib.Path(tmp), recorded, False)
            self.assertFalse(spec_packages._frozen_history(clone))
            with self.assertRaisesRegex(
                spec_packages.SpecPackageError, "previous Registry generation"
            ):
                spec_packages.load_spec_packages(
                    clone / "docs/03.specs", registry=recorded_registry()
                )


class CorePackageGenerationTests(unittest.TestCase):
    """W147: a package of lifecycle generation 8 reads the core Spec, Plan and
    Task tables; a package numbered before it keeps its recorded generation."""

    CORE = pathlib.PurePosixPath("docs/03.specs/0271-example")
    RECORDED = pathlib.PurePosixPath("docs/03.specs/0001-example")

    @staticmethod
    def registry():
        # Read the recorded form through a Registry whose recorded packages
        # end before 0271.
        return recorded_registry()

    def documents(self, root, plan_body, task_body):
        module = _spec_packages_module()
        number = root.name[:4]
        spec = module.SpecDocument(
            root / "spec.md",
            "spec",
            f"SPEC-{number}",
            "approved",
            ("REQ-0001",),
            "## Acceptance Criteria\n\n### Criteria\n\n1. First.\n2. Second.\n",
        )
        plan = module.SpecDocument(
            root / "plan.md",
            "plan",
            f"SPEC-{number}-PLAN-0001",
            "approved",
            (f"SPEC-{number}",),
            plan_body,
        )
        task = module.SpecDocument(
            root / "01.tasks/tsk-0001-work.md",
            "task",
            f"SPEC-{number}-TSK-0001",
            "in-progress",
            (f"SPEC-{number}-PLAN-0001",),
            task_body,
        )
        return spec, plan, task

    def evidence(self, root, plan_body, task_body):
        spec, plan, task = self.documents(root, plan_body, task_body)
        return _spec_packages_module()._v6_evidence_contract(
            spec, plan, (task,), self.registry()
        )

    @staticmethod
    def core_task(rows: str | None = None, decisions: str | None = None) -> str:
        return (
            _CORE_EVIDENCE_HEADER
            + (
                rows
                if rows is not None
                else _core_evidence_row("One", "1", "W1")
                + _core_evidence_row("Two", "2", "W2")
            )
            + _CORE_DECISION_HEADER
            + (
                decisions
                if decisions is not None
                else _core_decision_row("1", "One") + _core_decision_row("2", "Two")
            )
        )

    def test_the_registry_places_new_packages_in_generation_8(self) -> None:
        from scripts.lib.document_governance.registry import (
            corpus_generation,
            package_generation,
        )

        # The current Registry places every numbered package in generation 8.
        current = _load_registry().common
        self.assertEqual(1, current["package_generations"]["first_package"])
        self.assertEqual(8, package_generation(current, self.RECORDED / "spec.md"))
        self.assertEqual(8, package_generation(current, self.CORE / "plan.md"))
        self.assertEqual(7, package_generation(current, "docs/03.specs/README.md"))
        common = self.registry().common
        self.assertEqual(8, common["lifecycle_generation"])
        self.assertEqual(7, corpus_generation(common))
        self.assertEqual(8, package_generation(common, self.CORE / "plan.md"))
        self.assertEqual(
            7,
            package_generation(
                common,
                "docs/03.specs/0212-request-baseline-and-reconciliation/01.tasks/x.md",
            ),
        )
        self.assertEqual(7, package_generation(common, self.RECORDED / "spec.md"))
        self.assertEqual(
            7, package_generation(common, "docs/03.specs/0270-example/spec.md")
        )
        self.assertEqual(7, package_generation(common, "docs/03.specs/README.md"))
        # A Registry before generation 8 has one generation for every package.
        earlier = {**common, "lifecycle_generation": 6}
        self.assertEqual(6, package_generation(earlier, self.CORE / "plan.md"))

    def test_a_generation_8_package_reads_the_core_tables(self) -> None:
        evidence = self.evidence(self.CORE, _CORE_PLAN_TABLE, self.core_task())
        self.assertEqual({("1", "W1"), ("2", "W2")}, set(evidence.pass_pairs))
        self.assertEqual({"1": "accepted", "2": "accepted"}, dict(evidence.acceptance))

    def test_a_recorded_package_keeps_its_recorded_tables(self) -> None:
        recorded_task = (
            _EVIDENCE_HEADER
            + _evidence_row("One", "1", "W1")
            + _evidence_row("Two", "2", "W2")
            + _DECISION_HEADER
            + _decision_row("1", "One")
            + _decision_row("2", "Two")
        )
        evidence = self.evidence(self.RECORDED, _generation6.PLAN.body, recorded_task)
        self.assertEqual({("1", "W1"), ("2", "W2")}, set(evidence.pass_pairs))
        error = _spec_packages_module().SpecPackageError
        with self.assertRaisesRegex(error, "malformed headers"):
            self.evidence(self.RECORDED, _CORE_PLAN_TABLE, self.core_task())
        with self.assertRaisesRegex(error, "malformed headers"):
            self.evidence(self.CORE, _generation6.PLAN.body, recorded_task)
        with self.assertRaisesRegex(error, "must be contiguous"):
            self.evidence(self.CORE, _CORE_PLAN_TABLE, recorded_task)

    def test_a_core_cell_outside_its_core_values_is_rejected(self) -> None:
        error = _spec_packages_module().SpecPackageError
        one = _core_evidence_row("One", "1", "W1")
        two = _core_evidence_row("Two", "2", "W2")
        did_not_run = "Exit must be - for a check that did not run"
        for label, rows, decisions, message in (
            (
                "method",
                _core_evidence_row("One", "1", "W1", method="manual") + two,
                None,
                "Method is outside its core values",
            ),
            (
                "exit",
                _core_evidence_row("One", "1", "W1", exit_code="zero") + two,
                None,
                "Exit must be an integer or -",
            ),
            (
                "required",
                _core_evidence_row("One", "1", "W1", required="yes") + two,
                None,
                "Required is outside its core values",
            ),
            (
                "intent",
                None,
                _core_decision_row("1", "One", intent="maybe")
                + _core_decision_row("2", "Two"),
                "Intent is outside its core values",
            ),
            *(
                (
                    f"{result} with Exit 0",
                    _core_evidence_row(
                        "Skip", "1", "W1", result, exit_code="0", required="false"
                    )
                    + one
                    + two,
                    None,
                    did_not_run,
                )
                for result in ("NOT_RUN", "CANCELLED", "NOT_APPLICABLE")
            ),
            (
                # The core admits DEFER; the recorded result domain does not.
                "DEFER",
                _core_evidence_row(
                    "Later", "1", "W1", "DEFER", exit_code="-", required="false"
                )
                + one
                + two,
                None,
                "outside the registered result domain",
            ),
        ):
            with self.subTest(column=label):
                with self.assertRaisesRegex(error, message):
                    self.evidence(
                        self.CORE, _CORE_PLAN_TABLE, self.core_task(rows, decisions)
                    )
        for result in ("NOT_RUN", "CANCELLED", "NOT_APPLICABLE"):
            with self.subTest(result=result, exit="-"):
                self.evidence(
                    self.CORE,
                    _CORE_PLAN_TABLE,
                    self.core_task(
                        _core_evidence_row(
                            "Skip", "1", "W1", result, exit_code="-", required="false"
                        )
                        + one
                        + two
                    ),
                )

    def test_core_required_and_command_keep_the_recorded_meaning(self) -> None:
        # Required false is optional, so its NOT_RUN leaves nothing open;
        # Resolves needs the same Command and Work Unit, as it needed the Check.
        optional = (
            _core_evidence_row(
                "Skip", "1", "W1", "NOT_RUN", exit_code="-", required="false"
            )
            + _core_evidence_row("One", "1", "W1")
            + _core_evidence_row("Two", "2", "W2")
        )
        evidence = self.evidence(self.CORE, _CORE_PLAN_TABLE, self.core_task(optional))
        self.assertEqual(frozenset(), evidence.unresolved_failures)
        failed = _core_evidence_row("Bad", "1", "W1", "FAIL", exit_code="1")
        for command, raises in (("unit run", False), ("other run", True)):
            rows = (
                failed
                + _core_evidence_row("One", "1", "W1", resolves="Bad", command=command)
                + _core_evidence_row("Two", "2", "W2")
            )
            with self.subTest(command=command):
                if raises:
                    with self.assertRaisesRegex(
                        _spec_packages_module().SpecPackageError, "same Check"
                    ):
                        self.evidence(self.CORE, _CORE_PLAN_TABLE, self.core_task(rows))
                else:
                    self.evidence(self.CORE, _CORE_PLAN_TABLE, self.core_task(rows))

    def test_resolves_needs_the_same_method_as_well(self) -> None:
        # Two reviews without a Command resolve each other; an automated row
        # without a Command is a different check from a review.
        def rows(fixed_method: str) -> str:
            return (
                _core_evidence_row(
                    "Found",
                    "1",
                    "W1",
                    "FAIL",
                    method="review",
                    exit_code="-",
                    command="-",
                )
                + _core_evidence_row(
                    "Fixed",
                    "1",
                    "W1",
                    method=fixed_method,
                    exit_code="-",
                    command="-",
                    resolves="Found",
                )
                + _core_evidence_row("Two", "2", "W2")
            )

        decisions = _core_decision_row("1", "Fixed") + _core_decision_row("2", "Two")
        self.evidence(
            self.CORE, _CORE_PLAN_TABLE, self.core_task(rows("review"), decisions)
        )
        with self.assertRaisesRegex(
            _spec_packages_module().SpecPackageError, "same Check"
        ):
            self.evidence(
                self.CORE,
                _CORE_PLAN_TABLE,
                self.core_task(rows("automated"), decisions),
            )

    def test_a_failed_core_observation_keeps_every_core_cell(self) -> None:
        # Every core cell of a FAIL or ERROR row but Resolves is the observation.
        module = _spec_packages_module()
        registry = self.registry()
        failed = _core_evidence_row("Bad", "1", "W1", "FAIL", exit_code="1")
        spec, plan, before = self.documents(
            self.CORE, _CORE_PLAN_TABLE, self.core_task(failed + two_rows())
        )
        package = module.SpecPackage(
            pathlib.Path(self.CORE), "0271", "example", spec, plan, (before,), ()
        )

        def findings(body: str) -> list[str]:
            after = dataclasses.replace(
                package, tasks=(dataclasses.replace(before, body=body),)
            )
            return [
                finding.code
                for finding in module._failed_observation_findings(
                    (package,), (after,), registry, registry
                )
            ]

        for label, changed in (
            ("Exit", failed.replace("| 1 | FAIL |", "| 2 | FAIL |")),
            ("Method", failed.replace("| automated |", "| observation |")),
            ("Tool and Config", failed.replace("| python 3 |", "| python 3.12 |")),
        ):
            with self.subTest(column=label):
                self.assertNotEqual(failed, changed)
                self.assertEqual(
                    ["failed-observation-changed"],
                    findings(self.core_task(changed + two_rows())),
                )
        resolved = failed + _core_evidence_row("Fixed", "1", "W1", resolves="Bad")
        self.assertEqual([], findings(self.core_task(resolved + two_rows())))

    def test_core_execution_items_read_the_core_columns(self) -> None:
        body = (
            "## Execution Log\n\n### Work Performed\n\n#### Execution Items\n\n"
            "| Item | Work Unit | Owner | Status | Blocker |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| First | W1 | owner | completed | - |\n"
            "| Second | W2 | owner | in-progress | - |\n"
        )
        module = _spec_packages_module()
        rows = module._execution_item_rows(
            body, self.registry(), self.CORE / "01.tasks/tsk-0001-work.md"
        )
        self.assertEqual(
            [("First", "W1", "completed"), ("Second", "W2", "in-progress")],
            [(row[0], row[1], row[4]) for row in rows],
        )
        with self.assertRaisesRegex(module.SpecPackageError, "malformed headers"):
            module._execution_item_rows(
                body, self.registry(), self.RECORDED / "01.tasks/tsk-0001-x.md"
            )

    def test_a_core_plan_promotion_map_reaches_the_receipt(self) -> None:
        module = _spec_packages_module()
        spec, plan, task = self.documents(
            self.CORE,
            _CORE_PLAN_TABLE + "\n## Promotion Map\n\n### Durable Owners\n\n"
            "`docs/05.operations/01.guides/x.md` holds it.\n\n"
            "### Consumer Updates\n\nNone.\n",
            "## Handoff\n\n### Promotion Receipt\n\nNothing yet.\n",
        )
        package = module.SpecPackage(
            pathlib.Path(self.CORE), "0271", "example", spec, plan, (task,), ()
        )
        self.assertEqual(
            (
                "Promotion Map target docs/05.operations/01.guides/x.md appears "
                "in no Promotion Receipt",
            ),
            module._promotion_findings(package),
        )


if __name__ == "__main__":
    unittest.main()


class FirstParentHistoryBoundTests(unittest.TestCase):
    """A branch longer than MAX_TOTAL_ENTRIES first-parent commits stays usable:
    the walk reads the newest entries instead of refusing the whole history."""

    def test_long_history_returns_the_newest_entries(self):
        from scripts.lib.document_governance import spec_packages

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            env = {
                **os.environ,
                "GIT_AUTHOR_NAME": "t",
                "GIT_AUTHOR_EMAIL": "t@example.invalid",
                "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.invalid",
            }
            subprocess.run(["git", "init", "-q", str(root)], check=True, env=env)
            for i in range(8):
                subprocess.run(
                    [
                        "git",
                        "-C",
                        str(root),
                        "commit",
                        "-q",
                        "--allow-empty",
                        "-m",
                        str(i),
                    ],
                    check=True,
                    env=env,
                )
            newest = subprocess.run(
                ["git", "-C", str(root), "rev-list", "--max-count=5", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.split()
            with mock.patch.object(spec_packages, "MAX_TOTAL_ENTRIES", 5):
                self.assertEqual(
                    tuple(newest), spec_packages._first_parent_history(root, "HEAD")
                )


def _write_recorded_registry(root: pathlib.Path) -> None:
    """The Registry with packages before 0271 recorded, as the old history had."""

    raw = json.loads((ROOT / "docs/99.templates/registry.json").read_text("utf-8"))
    (root / "docs/99.templates").mkdir(parents=True, exist_ok=True)
    (root / "docs/99.templates/registry.json").write_text(
        json.dumps(recorded_registry_document(raw), indent=2) + "\n", encoding="utf-8"
    )


def _parentless_repo(root: pathlib.Path, *, recorded: bool = False) -> pathlib.Path:
    """A one-commit repository holding the Registry and no package.

    ``recorded`` writes a Registry that still records packages before 0271.
    """

    stage = root / "docs/03.specs"
    stage.mkdir(parents=True, exist_ok=True)
    # The index keeps an empty Stage 03 in the commit.
    (stage / "README.md").write_text("# Specs\n", encoding="utf-8")
    if recorded:
        _write_recorded_registry(root)
    else:
        (root / "docs/99.templates").mkdir(parents=True)
        shutil.copy2(
            ROOT / "docs/99.templates/registry.json", root / "docs/99.templates"
        )
    # The Registry schema validates a Registry read at a revision.
    shutil.copytree(
        ROOT / "docs/99.templates/01.contracts",
        root / "docs/99.templates/01.contracts",
    )
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.invalid",
    }
    subprocess.run(("git", "init", "-q"), cwd=root, check=True, env=env)
    subprocess.run(("git", "add", "-A"), cwd=root, check=True, env=env)
    subprocess.run(("git", "commit", "-q", "-m", "root"), cwd=root, check=True, env=env)
    return stage


def _git_commit(
    root: pathlib.Path,
    message: str,
    *,
    allow_empty: bool = False,
    merge: str | None = None,
) -> None:
    command = (
        ("merge", "-q", "--no-ff", "-m", message, merge)
        if merge
        else (
            "commit",
            "-q",
            *(("--allow-empty",) if allow_empty else ()),
            "-m",
            message,
        )
    )
    subprocess.run(
        ("git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *command),
        cwd=root,
        check=True,
    )


class ParentlessRootTests(unittest.TestCase):
    """A history whose root already records generation 7 or later neither
    walks history nor binds legacy tables; any other history still walks."""

    def test_a_history_starting_before_the_freeze_still_walks(self):
        # The old history starts without a generation 7 Registry: it walks,
        # and with no generation 6 Registry on it the walk fails closed.
        from scripts.lib.document_governance import spec_packages

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            subprocess.run(("git", "init", "-q"), cwd=root, check=True)
            _git_commit(root, "old root", allow_empty=True)
            # A Registry that still records packages is checked as before.
            _write_recorded_registry(root)
            subprocess.run(("git", "add", "-A"), cwd=root, check=True)
            _git_commit(root, "registry")
            self.assertFalse(spec_packages._frozen_history(root))
            with self.assertRaises((spec_packages.SpecPackageError, RegistryError)):
                spec_packages.previous_generation_revision(root, 7)

    def test_root_and_child_load_without_history(self):
        from scripts.lib.document_governance import spec_packages

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            stage = _parentless_repo(root)
            _git_commit(root, "child", allow_empty=True)
            self.assertTrue(spec_packages._frozen_history(root))
            packages = spec_packages.load_spec_packages(
                stage, registry=load_current_registry()
            )
            spec_packages.validate_repository_spec_package_lifecycle_details(
                root, packages, base_ref="HEAD", registry=load_current_registry()
            )

    def test_root_child_and_merge_load_without_history(self):
        from scripts.lib.document_governance import spec_packages

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            stage = _parentless_repo(root)
            subprocess.run(("git", "branch", "-q", "side"), cwd=root, check=True)
            _git_commit(root, "main child", allow_empty=True)
            subprocess.run(("git", "checkout", "-q", "side"), cwd=root, check=True)
            _git_commit(root, "side child", allow_empty=True)
            subprocess.run(("git", "checkout", "-q", "-"), cwd=root, check=True)
            _git_commit(root, "merge", merge="side")
            self.assertTrue(spec_packages._frozen_history(root))
            spec_packages.load_spec_packages(stage, registry=load_current_registry())

    def test_shallow_clone_is_not_frozen(self):
        """A shallow clone of a recorded-generation history is not frozen."""
        from scripts.lib.document_governance import spec_packages

        with tempfile.TemporaryDirectory() as tmp:
            source = pathlib.Path(tmp) / "source"
            _parentless_repo(source, recorded=True)
            _git_commit(source, "child", allow_empty=True)
            clone = pathlib.Path(tmp) / "clone"
            subprocess.run(
                (
                    "git",
                    "clone",
                    "-q",
                    "--depth",
                    "1",
                    f"file://{source}",
                    str(clone),
                ),
                check=True,
            )
            self.assertFalse(spec_packages._frozen_history(clone))
            with self.assertRaisesRegex(
                spec_packages.SpecPackageError, "previous Registry generation"
            ):
                spec_packages.load_spec_packages(
                    clone / "docs/03.specs", registry=load_current_registry()
                )

    def test_replace_graft_is_not_frozen(self):
        from scripts.lib.document_governance import spec_packages

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            subprocess.run(("git", "init", "-q"), cwd=root, check=True)
            _git_commit(root, "old root", allow_empty=True)
            # A Registry that still records packages is checked as before.
            _write_recorded_registry(root)
            subprocess.run(("git", "add", "-A"), cwd=root, check=True)
            _git_commit(root, "registry")
            subprocess.run(("git", "replace", "--graft", "HEAD"), cwd=root, check=True)
            self.assertFalse(spec_packages._frozen_history(root))

    def test_a_legacy_table_without_its_source_is_refused(self):
        # No root history holds a pre-generation-7 source Task, so a Task that
        # still carries the generation 6 Evidence table never binds to it.
        from types import MappingProxyType

        from scripts.lib.document_governance import spec_packages

        registry = load_current_registry()
        generation_6 = dataclasses.replace(
            registry,
            common=MappingProxyType(
                {
                    **registry.common,
                    "lifecycle_generation": 6,
                    "evidence_columns": ("Evidence", "Result"),
                    "task_section": "Evidence",
                    "criterion_acceptance_section": "Criterion Acceptance",
                }
            ),
        )
        task = spec_packages.SpecDocument(
            pathlib.PurePosixPath("docs/03.specs/0001-example/01.tasks/tsk-0001-x.md"),
            "task",
            "SPEC-0001-TSK-0001",
            "completed",
            (),
            body=_LEGACY_TASK_BODY,
        )
        with self.assertRaisesRegex(
            spec_packages.SpecPackageError, "pre-generation-7 source"
        ):
            spec_packages._bind_legacy_task_tables(task, None, generation_6)

    def test_a_generation_6_results_table_is_refused_on_the_root(self):
        # The current Registry records no package, so the root binds no legacy
        # table: a Task that still carries the generation 6 Results table meets
        # the generation 8 core Task reader, which refuses it.
        from scripts.lib.document_governance import spec_packages
        from scripts.lib.document_governance.registry import records_packages

        registry = _load_registry()
        self.assertFalse(records_packages(registry.common))
        core = CorePackageGenerationTests()
        decisions = (
            _CORE_DECISION_HEADER
            + _core_decision_row("1", "One")
            + _core_decision_row("2", "Two")
        )
        generation_6 = (
            "## Verification Evidence\n\n### Results\n\n"
            "| Evidence | Criteria | Work Unit | Check | Input | Result | Location "
            "| Resolves |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
            "| One | 1 | W1 | Fixture check | fixture | PASS | here | - |\n"
            "| Two | 2 | W2 | Fixture check | fixture | PASS | here | - |\n"
        )

        def evidence(task_body):
            spec, plan, task = core.documents(
                core.RECORDED, _CORE_PLAN_TABLE, task_body
            )
            return spec_packages._v6_evidence_contract(spec, plan, (task,), registry)

        # Control: the same package with the core Results table is read.
        self.assertEqual(
            {("1", "W1"), ("2", "W2")}, set(evidence(core.core_task()).pass_pairs)
        )
        with self.assertRaisesRegex(
            spec_packages.SpecPackageError,
            "registered evidence table must be contiguous",
        ):
            evidence(generation_6 + decisions)

    def test_a_receipt_outside_the_root_history_fails_closed(self):
        from scripts.lib.document_governance import spec_packages

        receipt = spec_packages._LifecycleReconciliation(
            "SPEC-0001",
            "blocked",
            "in-progress",
            "SPEC-0001-TSK-0001",
            "1" * 40,
            "2" * 40,
            "3" * 40,
            "4" * 40,
            "concurrent-duplicate-observation",
            "#evidence",
            pathlib.PurePosixPath("docs/03.specs/0001-example/01.tasks/tsk-0001-x.md"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _parentless_repo(root)
            self.assertTrue(spec_packages._frozen_history(root))
            with self.assertRaisesRegex(
                spec_packages.SpecPackageError, "not reachable"
            ):
                spec_packages._require_reconciliation_history(root, receipt)
