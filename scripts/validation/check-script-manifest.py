#!/usr/bin/env python3
"""Validate the script inventory and optionally check maintained generators."""

from __future__ import annotations

import argparse
import ast
import hashlib
import os
import re
import subprocess
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.lib.agent_governance.agent_governance_contract import (
    ContractLoadError,
    canonical_source_paths,
    read_repository_text,
)
from scripts.lib.document_governance.git_provenance import (
    _run_git as run_bounded_git,
)
from scripts.lib.document_governance.registry import (
    classify_path,
    load_registry,
)
from scripts.lib.gate.ci_gate_contract import (
    ManifestContractError,
    load_manifest_document,
)

REQUIRED_FIELDS = frozenset(
    {
        "path",
        "kind",
        "authority",
        "lifecycle",
        "mutation",
        "consumers",
        "disposition",
        "successor",
        "tests",
    }
)
OPTIONAL_FIELDS = frozenset({"check_command", "outputs", "removal_condition"})
KINDS = frozenset(
    {
        "contract",
        "dependency-manifest",
        "generator",
        "hook",
        "library",
        "operations",
        "runner",
        "validator",
    }
)
LIFECYCLES = frozenset({"active", "transition"})
MUTATIONS = frozenset({"none", "check-write", "runtime"})
DISPOSITIONS = frozenset({"retain", "merge", "delete", "rewrite"})
NON_EXECUTABLE_KINDS = frozenset({"contract", "dependency-manifest", "library"})
FORBIDDEN_EVIDENCE_PREFIXES = (
    "docs/04.execution/",
    "docs/98.archive/",
    "graphify-out/",
)
# Automation roots the manifest governs. Declaration and coverage both read
# this tuple, so a root can never become declarable without also becoming
# required: the two rules cannot drift apart the way two literals would.
MANIFEST_ROOTS = (".agents/evaluations/", "scripts/")
SELF_PATH = "scripts/validation/check-script-manifest.py"
REQUIRED_LOCAL_PATHS = frozenset(
    {
        SELF_PATH,
    }
)
APPROVED_TEST_PREFIXES = ("tests/lib/", "tests/validation/")
RUNTIME_AUTHORITY = re.compile(
    r"(?:docs/05\.operations/03\.runbooks/[0-9]{2}\.[a-z0-9][a-z0-9-]*/"
    r"[0-9]{4}-[a-z0-9][a-z0-9-]*\.md|"
    r"docs/00\.workspace/06\.maintenance/[a-z0-9][a-z0-9-]*\.md)"
)
WORKSPACE_AUTHORITY_TYPES = frozenset({"governance/workspace-maintenance-guide"})
MACHINE_AUTHORITIES = frozenset(
    {
        ".github/workflow-contract.yml",
        ".agents/governance/providers/registry.yaml",
        "scripts/manifest.yaml",
    }
)
MAX_OBSERVED_PATHS = 50_000
MAX_OBSERVED_BYTES = 512 * 1_048_576


@dataclass(frozen=True, order=True)
class Finding:
    code: str
    path: str
    message: str


def _finding(code: str, path: object, message: str) -> Finding:
    return Finding(code=code, path=str(path or "<manifest>"), message=message)


def _safe_repo_path(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    path = PurePosixPath(value)
    return (
        not path.is_absolute() and ".." not in path.parts and value == path.as_posix()
    )


def _string_list(value: object) -> bool:
    return isinstance(value, list) and all(
        isinstance(item, str) and item for item in value
    )


def _is_companion_library(row: Mapping[str, Any]) -> bool:
    path = row.get("path")
    return (
        row.get("kind") == "library"
        and _safe_repo_path(path)
        and isinstance(path, str)
        and path.startswith("scripts/")
        and not path.startswith("scripts/lib/")
    )


def _requires_behavioral_tests(row: Mapping[str, Any]) -> bool:
    """Shared implementation and executable contracts retain test evidence."""
    return row.get("kind") not in {"contract", "dependency-manifest"} and not (
        _is_companion_library(row) and row.get("mutation") == "none"
    )


def _generator_command_error(row: Mapping[str, Any]) -> str | None:
    command = row.get("check_command")
    if not _string_list(command):
        return "retained check-write generator requires a non-empty argv check_command"
    assert isinstance(command, list)
    path = str(row.get("path", ""))
    allowed = [["python3", path, "--check"], [path, "--check"]]
    if path.endswith(".sh"):
        allowed.append(["bash", path, "--check"])
    if command not in allowed:
        return (
            "generator check_command must be exact non-shell argv: "
            "an admitted interpreter, the registered path, and --check"
        )
    outputs = row.get("outputs")
    if not _string_list(outputs):
        return "retained check-write generator requires a non-empty outputs list"
    if len(outputs) != len(set(outputs)) or outputs != sorted(outputs):
        return "generator outputs must be unique and sorted"
    if any(not _safe_repo_path(output) for output in outputs):
        return "generator outputs must be safe repository-relative paths"
    return None


def validate_manifest_document(
    document: object,
    tracked_paths: Iterable[str],
    *,
    admitted_reference_paths: Iterable[str] = (),
) -> list[Finding]:
    """Return deterministic fail-closed findings for a parsed manifest."""

    tracked = set(tracked_paths)
    references = tracked | set(admitted_reference_paths)
    findings: list[Finding] = []
    if not isinstance(document, dict):
        return [
            _finding("document-invalid", "<manifest>", "document must be a mapping")
        ]
    if document.get("schema_version") != 1:
        findings.append(
            _finding(
                "schema-version-invalid", "<manifest>", "schema_version must equal 1"
            )
        )
    if set(document) != {"schema_version", "files"}:
        findings.append(
            _finding(
                "document-fields-invalid",
                "<manifest>",
                "top-level fields must be schema_version and files",
            )
        )
    rows = document.get("files")
    if not isinstance(rows, list):
        findings.append(_finding("files-invalid", "<manifest>", "files must be a list"))
        return sorted(findings)

    declared: list[str] = []
    manifest_root_names = {root.rstrip("/") for root in MANIFEST_ROOTS}
    tracked_scripts = {
        path
        for path in tracked
        if path in manifest_root_names or path.startswith(MANIFEST_ROOTS)
    }
    for index, raw_row in enumerate(rows):
        if not isinstance(raw_row, dict):
            findings.append(
                _finding("row-invalid", f"files[{index}]", "row must be a mapping")
            )
            continue
        row: Mapping[str, Any] = raw_row
        path = row.get("path")
        label = path if isinstance(path, str) and path else f"files[{index}]"
        fields = set(row)
        missing = REQUIRED_FIELDS - fields
        unknown = fields - REQUIRED_FIELDS - OPTIONAL_FIELDS
        if missing:
            findings.append(
                _finding("fields-missing", label, f"missing fields: {sorted(missing)}")
            )
        if unknown:
            findings.append(
                _finding("fields-unknown", label, f"unknown fields: {sorted(unknown)}")
            )
        if not _safe_repo_path(path) or not str(path).startswith(MANIFEST_ROOTS):
            findings.append(
                _finding(
                    "path-invalid",
                    label,
                    f"path must be below one of {', '.join(MANIFEST_ROOTS)}",
                )
            )
            continue
        path = str(path)
        declared.append(path)
        if path not in tracked:
            findings.append(
                _finding(
                    "path-untracked",
                    path,
                    "manifest path is not tracked in the current tree",
                )
            )

        if row.get("kind") not in KINDS:
            findings.append(
                _finding("kind-invalid", path, f"invalid kind: {row.get('kind')!r}")
            )
        authority = row.get("authority")
        if not _safe_repo_path(authority):
            findings.append(
                _finding(
                    "authority-invalid",
                    path,
                    "authority must be a non-empty repository path",
                )
            )
        elif authority not in references:
            findings.append(
                _finding(
                    "authority-untracked",
                    path,
                    f"authority is not tracked: {authority}",
                )
            )
        if row.get("lifecycle") not in LIFECYCLES:
            findings.append(
                _finding(
                    "lifecycle-invalid",
                    path,
                    f"invalid lifecycle: {row.get('lifecycle')!r}",
                )
            )
        if row.get("mutation") not in MUTATIONS:
            findings.append(
                _finding(
                    "mutation-invalid",
                    path,
                    f"invalid mutation: {row.get('mutation')!r}",
                )
            )
        disposition = row.get("disposition")
        if disposition not in DISPOSITIONS:
            findings.append(
                _finding(
                    "disposition-invalid", path, f"invalid disposition: {disposition!r}"
                )
            )
        if row.get("mutation") == "runtime" and disposition == "retain":
            if (
                not isinstance(authority, str)
                or RUNTIME_AUTHORITY.fullmatch(authority) is None
            ):
                findings.append(
                    _finding(
                        "runtime-authority-invalid",
                        path,
                        "retained runtime script requires a registered Runbook or workspace maintenance owner",
                    )
                )

        for field, empty_code in (
            ("consumers", "consumer-missing"),
            ("tests", "tests-missing"),
        ):
            values = row.get(field)
            if not _string_list(values):
                findings.append(
                    _finding(
                        f"{field}-invalid", path, f"{field} must be a list of paths"
                    )
                )
                continue
            assert isinstance(values, list)
            if values != sorted(set(values)):
                findings.append(
                    _finding(
                        f"{field}-unsorted", path, f"{field} must be unique and sorted"
                    )
                )
            is_library = row.get("kind") == "library"
            requires_evidence = (
                field == "tests" and _requires_behavioral_tests(row)
            ) or (
                field == "consumers" and (not is_library or _is_companion_library(row))
            )
            if disposition == "retain" and requires_evidence and not values:
                findings.append(
                    _finding(
                        empty_code, path, f"retained {row.get('kind')} requires {field}"
                    )
                )
            for value in values:
                if value not in (references if field == "consumers" else tracked):
                    findings.append(
                        _finding(
                            f"{field}-untracked",
                            path,
                            f"{field} path is not tracked: {value}",
                        )
                    )
                if value.startswith(FORBIDDEN_EVIDENCE_PREFIXES):
                    findings.append(
                        _finding(
                            f"{field}-historical",
                            path,
                            f"{field} cannot use historical/generated evidence: {value}",
                        )
                    )
                if field == "tests" and not (
                    value.startswith(APPROVED_TEST_PREFIXES)
                    and value.endswith((".py", ".sh"))
                ):
                    findings.append(
                        _finding(
                            "tests-location-invalid",
                            path,
                            f"test must be executable evidence below an approved test root: {value}",
                        )
                    )

        if row.get("lifecycle") == "transition":
            if disposition == "retain":
                findings.append(
                    _finding(
                        "transition-disposition-invalid",
                        path,
                        "transition rows require a non-retain disposition",
                    )
                )
            condition = row.get("removal_condition")
            if not isinstance(condition, str) or not condition.strip():
                findings.append(
                    _finding(
                        "removal-condition-invalid",
                        path,
                        "transition rows require a nonblank removal_condition",
                    )
                )
        elif "removal_condition" in row:
            findings.append(
                _finding(
                    "removal-condition-unexpected",
                    path,
                    "only transition rows may declare removal_condition",
                )
            )

        successor = row.get("successor")
        if disposition == "retain":
            if successor is not None:
                findings.append(
                    _finding(
                        "successor-invalid",
                        path,
                        "retained rows require successor: null",
                    )
                )
        elif not _safe_repo_path(successor):
            findings.append(
                _finding(
                    "successor-missing",
                    path,
                    "non-retained rows require a successor path",
                )
            )
        elif successor not in tracked:
            findings.append(
                _finding(
                    "successor-untracked",
                    path,
                    f"successor is not tracked: {successor}",
                )
            )
        elif successor == path:
            findings.append(
                _finding(
                    "successor-self",
                    path,
                    "non-retained rows require a distinct successor path",
                )
            )

        maintained_generator = (
            (
                row.get("kind") == "generator"
                or (
                    row.get("kind") == "validator"
                    and ("check_command" in row or "outputs" in row)
                )
            )
            and row.get("mutation") == "check-write"
            and disposition == "retain"
        )
        if maintained_generator:
            if authority not in MACHINE_AUTHORITIES:
                findings.append(
                    _finding(
                        "generated-authority-invalid",
                        path,
                        "retained check-write generator requires canonical machine authority",
                    )
                )
            error = _generator_command_error(row)
            if error:
                findings.append(_finding("generated-check-invalid", path, error))
            outputs = row.get("outputs")
            if isinstance(outputs, list):
                for output in outputs:
                    if isinstance(output, str) and output not in tracked:
                        findings.append(
                            _finding(
                                "generated-output-untracked",
                                path,
                                f"generated output is not tracked: {output}",
                            )
                        )
        elif "check_command" in row or "outputs" in row:
            findings.append(
                _finding(
                    "generated-fields-invalid",
                    path,
                    "generator fields are allowed only on retained check-write producers",
                )
            )

    duplicates = sorted(
        path
        for path, count in __import__("collections").Counter(declared).items()
        if count > 1
    )
    for path in duplicates:
        findings.append(
            _finding("path-duplicate", path, "manifest path appears more than once")
        )
    if declared != sorted(declared):
        findings.append(
            _finding(
                "paths-unsorted", "<manifest>", "manifest rows must be sorted by path"
            )
        )
    for path in sorted(tracked_scripts - set(declared)):
        findings.append(
            _finding(
                "manifest-record-missing", path, "tracked script has no manifest row"
            )
        )
    return sorted(set(findings))


def _git_paths(repo_root: Path) -> set[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "-z"],
        cwd=repo_root,
        text=False,
        check=True,
        capture_output=True,
    )
    paths = {
        raw.decode("utf-8", "surrogateescape")
        for raw in result.stdout.split(b"\0")
        if raw
    }
    for relative in REQUIRED_LOCAL_PATHS:
        candidate = repo_root / relative
        if candidate.is_file() and not candidate.is_symlink():
            paths.add(relative)
    return {
        relative
        for relative in paths
        if _safe_repo_path(relative)
        and (repo_root / relative).is_file()
        and not (repo_root / relative).is_symlink()
    }


def _load_manifest(manifest_path: Path) -> object:
    try:
        return load_manifest_document(manifest_path)
    except ManifestContractError as exc:
        return {"_load_error": str(exc)}


def _local_reference_paths(repo_root: Path, requested: set[str]) -> set[str]:
    """Admit exact non-ignored registered references without reading their bodies."""
    requested = {path for path in requested if _safe_repo_path(path)}
    if not requested:
        return set()
    result = run_bounded_git(
        repo_root,
        ["ls-files", "--others", "--exclude-standard", "-z", "--", *sorted(requested)],
    )
    if result.returncode or (result.stdout and not result.stdout.endswith(b"\0")):
        raise ValueError("local reference inventory is unavailable or malformed")
    paths = result.stdout.decode("utf-8").split("\0")[:-1]
    if len(paths) != len(set(paths)) or not set(paths).issubset(requested):
        raise ValueError("local reference inventory exceeds its requested scope")
    canonical = (
        {path.as_posix() for path in canonical_source_paths(repo_root)}
        if any(path.startswith((".agents/", "docs/00.workspace/")) for path in paths)
        else set()
    )
    documents = {
        path
        for path in paths
        if path.startswith("docs/") and not path.startswith(FORBIDDEN_EVIDENCE_PREFIXES)
    }
    if documents:
        registry = load_registry(repo_root / "docs/99.templates/registry.json")
        canonical.update(path for path in documents if classify_path(path, registry))
    return {
        path
        for path in paths
        if path in canonical and _repo_regular_path(repo_root, path)
    }


def _python_proves_use(text: str, target: str) -> bool:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    scope_nodes = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
    node_scopes: dict[int, ast.AST] = {}

    def bind_scopes(node: ast.AST, scope: ast.AST) -> None:
        node_scopes[id(node)] = scope
        for child in ast.iter_child_nodes(node):
            bind_scopes(child, child if isinstance(child, scope_nodes) else scope)

    bind_scopes(tree, tree)
    target_path = PurePosixPath(target)
    module_path = (
        target_path.parent
        if target_path.name == "__init__.py"
        else target_path.with_suffix("")
    )
    module = module_path.as_posix().replace("/", ".")
    parent_module, _, module_leaf = module.rpartition(".")
    subprocess_modules: set[tuple[ast.AST, str]] = set()
    subprocess_calls: set[tuple[ast.AST, str]] = set()
    runpy_modules: set[tuple[ast.AST, str]] = set()
    importlib_modules: set[tuple[ast.AST, str]] = set()
    spec_calls: set[tuple[ast.AST, str]] = set()
    local_imports: list[tuple[ast.AST, ast.ImportFrom]] = []
    for node in ast.walk(tree):
        scope = node_scopes[id(node)]
        if isinstance(node, ast.Import):
            for alias in node.names:
                local_name = alias.asname or alias.name.split(".", 1)[0]
                if alias.name == module:
                    return True
                if alias.name == "subprocess":
                    subprocess_modules.add((scope, local_name))
                elif alias.name == "runpy":
                    runpy_modules.add((scope, local_name))
                elif alias.name in {"importlib", "importlib.util"}:
                    importlib_modules.add((scope, local_name))
        elif isinstance(node, ast.ImportFrom):
            if node.module == module:
                return True
            if node.module == parent_module and any(
                alias.name == module_leaf for alias in node.names
            ):
                return True
            if node.module == "subprocess":
                subprocess_calls.update(
                    (scope, alias.asname or alias.name)
                    for alias in node.names
                    if alias.name in {"Popen", "check_call", "check_output", "run"}
                )
            elif node.module == "runpy":
                subprocess_calls.update(
                    (scope, alias.asname or alias.name)
                    for alias in node.names
                    if alias.name == "run_path"
                )
            elif node.module == "importlib.util":
                spec_calls.update(
                    (scope, alias.asname or alias.name)
                    for alias in node.names
                    if alias.name == "spec_from_file_location"
                )
            else:
                local_imports.append((scope, node))

    assignments: list[tuple[ast.AST, list[ast.AST], ast.AST]] = []
    for node in ast.walk(tree):
        scope = node_scopes[id(node)]
        if isinstance(node, ast.Assign):
            assignments.append((scope, list(node.targets), node.value))
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            assignments.append((scope, [node.target], node.value))
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            assignments.append((scope, [node.target], node.iter))

    ambiguous_path = object()
    static_paths: dict[tuple[ast.AST, str], str | object] = {
        (node_scopes[id(name)], name.id): ""
        for name in ast.walk(tree)
        if isinstance(name, ast.Name) and name.id in {"ROOT", "REPO_ROOT"}
    }

    def static_path(node: ast.AST) -> str | object | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return PurePosixPath(node.value).as_posix()
        if isinstance(node, ast.Name):
            scope = node_scopes[id(node)]
            local = static_paths.get((scope, node.id))
            if local is not None:
                return local
            return static_paths.get((tree, node.id))
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            left = static_path(node.left)
            right = static_path(node.right)
            if left is None or right is None:
                return None
            if left is ambiguous_path or right is ambiguous_path:
                return ambiguous_path
            assert isinstance(left, str) and isinstance(right, str)
            return (PurePosixPath(left) / right).as_posix()
        if (
            isinstance(node, ast.Call)
            and len(node.args) == 1
            and not node.keywords
            and (
                (isinstance(node.func, ast.Name) and node.func.id in {"Path", "str"})
                or (isinstance(node.func, ast.Attribute) and node.func.attr == "Path")
            )
        ):
            return static_path(node.args[0])
        return None

    changed = True
    while changed:
        changed = False
        for scope, assignment_targets, value in assignments:
            resolved = static_path(value)
            if resolved is None:
                continue
            for assignment_target in assignment_targets:
                if not isinstance(assignment_target, ast.Name):
                    continue
                key = (scope, assignment_target.id)
                current = static_paths.get(key)
                if current is None:
                    joined = resolved
                elif current is ambiguous_path or resolved is ambiguous_path:
                    joined = ambiguous_path
                elif current == resolved:
                    joined = current
                else:
                    joined = ambiguous_path
                if current is not joined:
                    static_paths[key] = joined
                    changed = True

    target_parent = PurePosixPath(target).parent.as_posix()
    for import_scope, node in local_imports:
        if node.module != module_leaf:
            continue
        if any(
            value == target_parent
            and (path_scope is import_scope or path_scope is tree)
            for (path_scope, _), value in static_paths.items()
        ):
            return True

    def contains_exact_target(node: ast.AST, names: set[tuple[ast.AST, str]]) -> bool:
        return any(
            static_path(child) == target
            or (
                isinstance(child, ast.Name)
                and (
                    (node_scopes[id(child)], child.id) in names
                    or (tree, child.id) in names
                )
            )
            for child in ast.walk(node)
        )

    def contains_exact_module(node: ast.AST) -> bool:
        return any(static_path(child) == module for child in ast.walk(node))

    target_names: set[tuple[ast.AST, str]] = set()
    changed = True
    while changed:
        changed = False
        for scope, assignment_targets, value in assignments:
            if not contains_exact_target(value, target_names):
                continue
            assigned = {
                (scope, child.id)
                for assignment_target in assignment_targets
                for child in ast.walk(assignment_target)
                if isinstance(child, ast.Name)
                and static_paths.get((scope, child.id)) is not ambiguous_path
            }
            if not assigned.issubset(target_names):
                target_names.update(assigned)
                changed = True

    invocation_names = {"Popen", "check_call", "check_output", "run", "run_path"}

    def attribute_root(node: ast.AST) -> str:
        current = node
        while isinstance(current, ast.Attribute):
            current = current.value
        return current.id if isinstance(current, ast.Name) else ""

    def visible(names: set[tuple[ast.AST, str]], scope: ast.AST, name: str) -> bool:
        return (scope, name) in names or (tree, name) in names

    def starts_a_child(node: ast.AST) -> bool:
        return any(
            isinstance(call, ast.Call)
            and (
                (
                    isinstance(call.func, ast.Name)
                    and visible(subprocess_calls, node_scopes[id(call)], call.func.id)
                )
                or (
                    isinstance(call.func, ast.Attribute)
                    and call.func.attr in invocation_names
                    and (
                        visible(
                            subprocess_modules,
                            node_scopes[id(call)],
                            attribute_root(call.func),
                        )
                        or visible(
                            runpy_modules,
                            node_scopes[id(call)],
                            attribute_root(call.func),
                        )
                    )
                )
            )
            for call in ast.walk(node)
        )

    # One hop only: a module-level helper that starts a child process is still
    # this module executing the command it is handed. Depth stays at one so the
    # rule cannot grow into general interprocedural analysis.
    child_helpers = {
        definition.name
        for definition in tree.body
        if isinstance(definition, (ast.FunctionDef, ast.AsyncFunctionDef))
        and starts_a_child(definition)
    }

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        scope = node_scopes[id(node)]
        call_name = (
            node.func.id
            if isinstance(node.func, ast.Name)
            else node.func.attr
            if isinstance(node.func, ast.Attribute)
            else ""
        )
        target_argument = any(
            contains_exact_target(argument, target_names)
            for argument in (*node.args, *(keyword.value for keyword in node.keywords))
        )
        root_name = attribute_root(node.func)
        if (
            isinstance(node.func, ast.Attribute)
            and call_name == "import_module"
            and visible(importlib_modules, scope, root_name)
            and any(contains_exact_module(argument) for argument in node.args)
        ):
            return True
        if target_argument and (
            (
                isinstance(node.func, ast.Name)
                and visible(subprocess_calls, scope, node.func.id)
            )
            or (
                isinstance(node.func, ast.Attribute)
                and call_name in invocation_names
                and (
                    visible(subprocess_modules, scope, root_name)
                    or visible(runpy_modules, scope, root_name)
                )
            )
        ):
            return True
        if (
            len(node.args) >= 2
            and contains_exact_target(node.args[1], target_names)
            and (
                (
                    isinstance(node.func, ast.Name)
                    and visible(spec_calls, scope, node.func.id)
                )
                or (
                    isinstance(node.func, ast.Attribute)
                    and call_name == "spec_from_file_location"
                    and visible(importlib_modules, scope, root_name)
                )
            )
        ):
            return True
        if (
            target_argument
            and isinstance(node.func, ast.Name)
            and node.func.id in child_helpers
        ):
            return True
        if (
            isinstance(node.func, ast.Attribute)
            and call_name in {"exists", "is_file", "read_bytes", "read_text"}
            and contains_exact_target(node.func.value, target_names)
        ):
            return True
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "open"
            and node.args
            and contains_exact_target(node.args[0], target_names)
        ):
            return True
    return False


_MACHINE_REFERENCE_KEYS = frozenset(
    {
        "argv",
        "command",
        "commands",
        "entry",
        "entrypoint",
        "implementation",
        "path",
        "required_evidence_paths",
        "run",
        "script",
    }
)


class EvidenceTraversalError(ValueError):
    """Raised when machine evidence is cyclic and cannot be bounded safely."""


def _machine_config_proves_use(
    document: object,
    target: str,
    parent: str = "",
    _active: set[int] | None = None,
) -> bool:
    """Return whether a typed machine field names the exact target path."""

    if isinstance(document, (dict, list)):
        active = set() if _active is None else _active
        identity = id(document)
        if identity in active:
            raise EvidenceTraversalError("cyclic machine evidence")
        active.add(identity)
        try:
            if isinstance(document, dict):
                for key, value in document.items():
                    if _machine_config_proves_use(value, target, str(key), active):
                        return True
            else:
                for value in document:
                    if _machine_config_proves_use(value, target, parent, active):
                        return True
            return False
        finally:
            active.remove(identity)
    if parent not in _MACHINE_REFERENCE_KEYS or not isinstance(document, str):
        return False
    # `}/` admits a path joined to a `${ROOT:-...}` expansion.
    return bool(
        re.search(
            rf"(?:(?<![A-Za-z0-9_./-])|(?<=\}}/)){re.escape(target)}(?![A-Za-z0-9_./-])",
            document,
        )
    )


def _sibling_import_proves_use(reference: str, text: str, target: str) -> bool:
    """Accept a bare import of a module that sits beside the importing script."""

    target_path = PurePosixPath(target)
    if PurePosixPath(reference).parent != target_path.parent:
        return False
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    stem = target_path.stem
    return any(
        (isinstance(node, ast.ImportFrom) and node.level == 0 and node.module == stem)
        or (
            isinstance(node, ast.Import)
            and any(alias.name == stem for alias in node.names)
        )
        for node in ast.walk(tree)
    )


def _reference_proves_use(
    reference: str, text: str, target: str, *, is_test: bool
) -> bool:
    basename = PurePosixPath(target).name
    if reference.endswith(".py"):
        return _python_proves_use(text, target) or _sibling_import_proves_use(
            reference, text, target
        )
    if reference.endswith(".sh"):
        module = PurePosixPath(target).with_suffix("").as_posix().replace("/", ".")
        module_use = re.compile(rf"(?<![\w.]){re.escape(module)}(?![\w.])")
        return any(
            (target in line or basename in line or module_use.search(line))
            and not line.lstrip().startswith("#")
            for line in text.splitlines()
        )
    if is_test:
        return False
    if reference.endswith((".yaml", ".yml")):
        try:
            value = yaml.safe_load(text)
        except yaml.YAMLError:
            return False
        return _machine_config_proves_use(value, target)
    if reference.endswith(".json"):
        try:
            value = __import__("json").loads(text)
        except ValueError:
            return False
        return _machine_config_proves_use(value, target)
    if reference.endswith(".md"):
        in_fence = False
        for line in text.splitlines():
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if (target in line or basename in line) and (
                in_fence
                or any(
                    target in span or basename in span
                    for span in __import__("re").findall(r"`([^`]+)`", line)
                )
                or ("[" in line and "](" in line)
            ):
                return True
    return False


def _semantic_findings(repo_root: Path, document: object) -> list[Finding]:
    if not isinstance(document, dict) or not isinstance(document.get("files"), list):
        return []
    findings: list[Finding] = []
    for row in document["files"]:
        if not isinstance(row, dict) or not isinstance(row.get("path"), str):
            continue
        path = row["path"]
        for field in ("consumers", "tests"):
            values = row.get(field)
            if not isinstance(values, list):
                continue
            for reference in values:
                try:
                    text = read_repository_text(repo_root, str(reference))
                except (ContractLoadError, OSError, UnicodeError):
                    findings.append(
                        _finding(
                            f"{field}-unreadable", path, f"cannot read {reference}"
                        )
                    )
                    continue
                try:
                    proven = _reference_proves_use(
                        reference, text, path, is_test=field == "tests"
                    )
                except EvidenceTraversalError:
                    findings.append(
                        _finding(
                            f"{field}-invalid",
                            path,
                            f"{reference} contains cyclic machine evidence",
                        )
                    )
                    continue
                if not proven:
                    findings.append(
                        _finding(
                            f"{field}-unproven",
                            path,
                            f"{reference} does not prove invocation/import/API fixture use",
                        )
                    )
    return findings


def _repo_regular_path(repo_root: Path, relative: str) -> bool:
    try:
        root = repo_root.resolve(strict=True)
        candidate = repo_root / relative
        current = root
        for part in PurePosixPath(relative).parts:
            current = current / part
            if current.is_symlink():
                return False
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(root)
        return resolved.is_file() and not resolved.is_symlink()
    except (OSError, RuntimeError, ValueError):
        return False


def _declared_path_findings(repo_root: Path, document: object) -> list[Finding]:
    if not isinstance(document, dict) or not isinstance(document.get("files"), list):
        return []
    findings: list[Finding] = []
    for row in document["files"]:
        if not isinstance(row, dict) or not isinstance(row.get("path"), str):
            continue
        declared = [row["path"]]
        if isinstance(row.get("outputs"), list):
            declared.extend(value for value in row["outputs"] if isinstance(value, str))
        for relative in declared:
            if not _safe_repo_path(relative) or not _repo_regular_path(
                repo_root, relative
            ):
                findings.append(
                    _finding(
                        "declared-path-invalid",
                        row["path"],
                        f"declared executable/output must be a repository-contained regular non-symlink path: {relative}",
                    )
                )
    return findings


def _authority_findings(repo_root: Path, document: object) -> list[Finding]:
    if not isinstance(document, dict) or not isinstance(document.get("files"), list):
        return []
    findings: list[Finding] = []
    for row in document["files"]:
        if not isinstance(row, dict) or not isinstance(row.get("path"), str):
            continue
        if not (
            row.get("mutation") == "runtime" and row.get("disposition") == "retain"
        ):
            continue
        authority = row.get("authority")
        if not isinstance(authority, str):
            continue
        authority_type = _runtime_authority_type(repo_root, authority)
        if authority_type is None:
            findings.append(
                _finding(
                    "runtime-authority-invalid",
                    row["path"],
                    f"{authority} is not a registered runtime operation owner",
                )
            )
            continue
        try:
            text = read_repository_text(repo_root, authority)
        except (ContractLoadError, OSError, UnicodeError):
            findings.append(
                _finding(
                    "runtime-authority-unreadable",
                    row["path"],
                    f"cannot read {authority}",
                )
            )
            continue
        metadata: object = {}
        if text.startswith("---\n"):
            try:
                metadata = yaml.safe_load(text.split("---\n", 2)[1]) or {}
            except yaml.YAMLError:
                metadata = {}
        scope = metadata.get("document_scope") if isinstance(metadata, dict) else None
        valid_scope = authority_type not in WORKSPACE_AUTHORITY_TYPES or (
            isinstance(scope, dict)
            and set(scope) == {"subject", "layer"}
            and isinstance(scope["subject"], str)
            and bool(scope["subject"].strip())
            and scope["layer"] == "workspace"
        )
        if (
            not isinstance(metadata, dict)
            or metadata.get("status") != "active"
            or metadata.get("type") != authority_type
            or not valid_scope
        ):
            findings.append(
                _finding(
                    "runtime-authority-inactive",
                    row["path"],
                    f"{authority} is not an active typed owner with the required scope",
                )
            )
        if not _reference_proves_use(authority, text, row["path"], is_test=False):
            findings.append(
                _finding(
                    "runtime-authority-unproven",
                    row["path"],
                    f"{authority} does not semantically govern the runtime script",
                )
            )
    return findings


def _runtime_authority_type(repo_root: Path, authority: str) -> str | None:
    """Resolve an eligible runtime owner through the caller's Registry."""

    if RUNTIME_AUTHORITY.fullmatch(authority) is None:
        return None
    try:
        registry = load_registry(repo_root / "docs/99.templates/registry.json")
    except (OSError, ValueError, TypeError, KeyError):
        return None
    return {
        "runbook": "operation/runbook",
        "ws-maintenance-guide": "governance/workspace-maintenance-guide",
    }.get(classify_path(PurePosixPath(authority), registry))


def check_manifest(repo_root: Path, manifest_path: Path) -> list[Finding]:
    """Validate manifest syntax, working-tree coverage, and semantic references."""

    document = _load_manifest(manifest_path)
    if isinstance(document, dict) and "_load_error" in document:
        return [
            _finding("manifest-unreadable", manifest_path, str(document["_load_error"]))
        ]
    tracked = _git_paths(repo_root)
    rows = document.get("files") if isinstance(document, dict) else None
    requested = {
        value
        for row in (rows if isinstance(rows, list) else [])
        if isinstance(row, dict)
        for value in [
            row.get("authority"),
            *(row["consumers"] if isinstance(row.get("consumers"), list) else []),
        ]
        if isinstance(value, str) and value not in tracked
    }
    try:
        local_references = _local_reference_paths(repo_root, requested)
    except (OSError, ValueError) as error:
        return [_finding("reference-inventory-unavailable", manifest_path, str(error))]
    structural_findings = validate_manifest_document(
        document,
        tracked,
        admitted_reference_paths=local_references,
    ) + _declared_path_findings(repo_root, document)
    if structural_findings:
        return sorted(set(structural_findings))
    return sorted(
        set(
            _semantic_findings(repo_root, document)
            + _authority_findings(repo_root, document)
        )
    )


def _git_visible_state(repo_root: Path) -> tuple[str, tuple[tuple[str, str], ...]]:
    diff = subprocess.run(
        ["git", "diff", "--binary", "HEAD"],
        cwd=repo_root,
        text=False,
        check=True,
        capture_output=True,
    ).stdout
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "-z"],
        cwd=repo_root,
        text=False,
        check=True,
        capture_output=True,
    ).stdout.split(b"\0")
    fingerprints: list[tuple[str, str]] = []
    for raw in sorted(untracked):
        if not raw:
            continue
        relative = raw.decode("utf-8", "surrogateescape")
        path = repo_root / relative
        if path.is_file() and not path.is_symlink():
            fingerprints.append(
                (relative, hashlib.sha256(path.read_bytes()).hexdigest())
            )
    return hashlib.sha256(diff).hexdigest(), tuple(fingerprints)


def _declared_output_state(
    repo_root: Path, outputs: Sequence[str]
) -> tuple[tuple[str, str], ...]:
    state: list[tuple[str, str]] = []
    for relative in sorted(outputs):
        if not _repo_regular_path(repo_root, relative):
            raise ValueError(f"unsafe declared output: {relative}")
        state.append(
            (relative, hashlib.sha256((repo_root / relative).read_bytes()).hexdigest())
        )
    return tuple(state)


def _bounded_repository_state(
    repo_root: Path,
) -> tuple[tuple[str, str, int, int, int, str], ...]:
    """Hash the whole in-repo tree without traversing `.git` or symlinks."""

    state: list[tuple[str, str, int, int, int, str]] = []
    observed_bytes = 0
    for directory, names, filenames in os.walk(repo_root, followlinks=False):
        directory_path = Path(directory)
        if directory_path != repo_root:
            relative_directory = directory_path.relative_to(repo_root).as_posix()
            directory_stat = directory_path.lstat()
            state.append(
                (
                    relative_directory,
                    "directory",
                    directory_stat.st_mode,
                    directory_stat.st_size,
                    directory_stat.st_mtime_ns,
                    "",
                )
            )
        kept_names: list[str] = []
        for name in sorted(names):
            path = directory_path / name
            relative = path.relative_to(repo_root).as_posix()
            if relative == ".git":
                continue
            if path.is_symlink():
                stat = path.lstat()
                state.append(
                    (
                        relative,
                        "symlink",
                        stat.st_mode,
                        stat.st_size,
                        stat.st_mtime_ns,
                        os.readlink(path),
                    )
                )
            else:
                kept_names.append(name)
        names[:] = kept_names
        for name in sorted(filenames):
            path = directory_path / name
            relative = path.relative_to(repo_root).as_posix()
            if relative == ".git":
                continue
            stat = path.lstat()
            if path.is_symlink():
                state.append(
                    (
                        relative,
                        "symlink",
                        stat.st_mode,
                        stat.st_size,
                        stat.st_mtime_ns,
                        os.readlink(path),
                    )
                )
            elif path.is_file():
                observed_bytes += stat.st_size
                if observed_bytes > MAX_OBSERVED_BYTES:
                    raise RuntimeError(
                        "bounded repository snapshot exceeds safe byte limit"
                    )
                digest = hashlib.sha256()
                with path.open("rb") as handle:
                    for chunk in iter(lambda: handle.read(1_048_576), b""):
                        digest.update(chunk)
                state.append(
                    (
                        relative,
                        "file",
                        stat.st_mode,
                        stat.st_size,
                        stat.st_mtime_ns,
                        digest.hexdigest(),
                    )
                )
        if len(state) > MAX_OBSERVED_PATHS:
            raise RuntimeError("bounded repository snapshot exceeds safe path limit")
    return tuple(sorted(state))


def check_generated(repo_root: Path, manifest_path: Path) -> list[Finding]:
    """Run registered read-only generator checks and reject visible mutation."""

    findings = check_manifest(repo_root, manifest_path)
    if findings:
        return findings
    document = _load_manifest(manifest_path)
    assert isinstance(document, dict)
    for row in document["files"]:
        if not (
            row["kind"] in {"generator", "validator"}
            and row["mutation"] == "check-write"
            and row["disposition"] == "retain"
            and "check_command" in row
            and "outputs" in row
        ):
            continue
        command = row["check_command"]
        outputs = row["outputs"]
        try:
            before = (
                _git_visible_state(repo_root),
                _declared_output_state(repo_root, outputs),
                _bounded_repository_state(repo_root),
            )
        except (OSError, RuntimeError, ValueError) as exc:
            findings.append(_finding("generated-check-boundary", row["path"], str(exc)))
            continue
        try:
            result = subprocess.run(
                command,
                cwd=repo_root,
                text=True,
                check=False,
                capture_output=True,
            )
        except OSError as exc:
            findings.append(_finding("generated-check-missing", row["path"], str(exc)))
            continue
        try:
            after = (
                _git_visible_state(repo_root),
                _declared_output_state(repo_root, outputs),
                _bounded_repository_state(repo_root),
            )
        except (OSError, RuntimeError, ValueError) as exc:
            findings.append(_finding("generated-check-mutated", row["path"], str(exc)))
            continue
        if after != before:
            findings.append(
                _finding(
                    "generated-check-mutated",
                    row["path"],
                    "registered check command changed declared outputs, Git-visible state, or bounded repository surfaces",
                )
            )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip().splitlines()
            findings.append(
                _finding(
                    "generated-check-failed",
                    row["path"],
                    detail[-1] if detail else f"exit {result.returncode}",
                )
            )
    return sorted(set(findings))


def _print_findings(findings: Sequence[Finding]) -> int:
    if findings:
        for finding in findings:
            print(
                f"FAIL [{finding.code}] {finding.path}: {finding.message}",
                file=sys.stderr,
            )
        print(f"script_manifest_failures={len(findings)}", file=sys.stderr)
        return 1
    print("PASS: script manifest is valid")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("scripts/manifest.yaml"))
    parser.add_argument("--check-generated", action="store_true")
    args = parser.parse_args(argv)
    repo_root = Path(
        subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            text=True,
            check=True,
            capture_output=True,
        ).stdout.strip()
    )
    manifest_path = (
        args.manifest if args.manifest.is_absolute() else repo_root / args.manifest
    )
    findings = (
        check_generated(repo_root, manifest_path)
        if args.check_generated
        else check_manifest(repo_root, manifest_path)
    )
    return _print_findings(findings)


if __name__ == "__main__":
    raise SystemExit(main())
