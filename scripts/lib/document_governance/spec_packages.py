"""Bounded immutable parsing for canonical Stage 03 Spec Packages."""

from __future__ import annotations

import dataclasses
import datetime
import functools
import hashlib
import json
import os
import pathlib
import re
import selectors
import stat
import subprocess
import time
from collections.abc import Callable, Mapping, Sequence
from types import MappingProxyType
from typing import TYPE_CHECKING

from scripts.lib.document_governance import identity_history
from scripts.lib.document_governance import registry as registry_module
from scripts.lib.document_governance.common_document import (
    CommonDocumentError,
    payload_text,
)
from scripts.lib.document_governance.frontmatter import (
    FrontmatterError,
    frontmatter_record_from_text,
)
from scripts.lib.document_governance.registry import (
    DocumentRegistry,
    RegistryError,
    corpus_generation,
    document_type,
    load_registry,
    load_registry_at_revision,
    load_registry_document_at_revision,
    package_generation,
    validate_registry,
    validate_registry_at_revision,
)

if TYPE_CHECKING:
    from markdown_it import MarkdownIt
    from markdown_it.rules_inline import StateInline

MAX_SPEC_FILE_BYTES = 4 * 1024 * 1024
MAX_SPEC_PACKAGES = 256
MAX_PACKAGE_ENTRIES = 256
MAX_PACKAGE_TASKS = 128
MAX_PACKAGE_CONTRACTS = 3
MAX_TOTAL_ENTRIES = 4096
MAX_TOTAL_FILE_BYTES = 64 * 1024 * 1024
GIT_COMMAND_TIMEOUT_SECONDS = 30.0
GIT_REAP_TIMEOUT_SECONDS = 1.0
GIT_STREAM_CHUNK_BYTES = 64 * 1024

_PACKAGE_PATH = re.compile(r"(?P<number>[0-9]{4})-(?P<slug>[a-z0-9][a-z0-9-]*)")
_TASKS_DIRECTORY = "01.tasks"
_CONTRACTS_DIRECTORY = "02.contracts"
# A base snapshot before SPEC-0212-TSK-0096 keeps Tasks in the unnumbered folder.
_SNAPSHOT_TASK_DIRECTORIES = frozenset({_TASKS_DIRECTORY, "tasks"})
_TASK_PATH = re.compile(r"tsk-(?P<number>[0-9]{4})-(?P<slug>[a-z0-9][a-z0-9-]*)\.md")
_SPEC_ID = re.compile(r"SPEC-[0-9]{4}")
_PLAN_ID = re.compile(r"SPEC-[0-9]{4}-PLAN-[0-9]{4}")
_TASK_ID = re.compile(r"SPEC-[0-9]{4}-TSK-[0-9]{4}")
_EXTERNAL_PARENT_ID = re.compile(r"(?:REQ|AD|ADR|SPEC)-[0-9]{4}")
_RECOVERY_COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_RECONCILIATION_HEADERS = (
    "Artifact",
    "From",
    "To",
    "Canonical carrier",
    "Canonical source commit",
    "Canonical integration commit",
    "Duplicate source commit",
    "Duplicate integration commit",
    "Disposition",
    "Evidence",
)
_FORBIDDEN_PACKAGE_ROLES = frozenset({"design.md", "tests.md", "task.md"})
_CONTRACT_PROFILES = {
    "openapi.yaml": "openapi-contract",
    "schema.graphql": "graphql-contract",
    "service.proto": "proto-contract",
}
_EXPECTED_PROFILES = {
    "spec": (
        "docs/03.specs/{number:4}-{slug}/spec.md",
        "SPEC-{number:4}",
        "direct",
        "spec",
    ),
    "plan": (
        "docs/03.specs/{package_number:4}-{slug}/plan.md",
        "SPEC-{package_number:4}-PLAN-{member_number:4}",
        "package-member",
        "plan",
    ),
    "task": (
        "docs/03.specs/{package_number:4}-{slug}/01.tasks/tsk-{task_number:4}-{slug}.md",
        "SPEC-{package_number:4}-TSK-{task_number:4}",
        "package-member",
        "task",
    ),
}


class SpecPackageError(ValueError):
    """Raised when the Stage 03 package surface cannot be trusted."""


@dataclasses.dataclass(frozen=True)
class _HistoricalSpecSnapshot:
    root: pathlib.Path
    commit: str
    tree: bytes
    blobs: tuple[tuple[str, bytes], ...]


class HistoricalSpecSnapshotContext:
    """Bounded committed Git inputs shared only by one validation invocation.

    Never retain working files, symbolic ref resolutions, parsed mutable
    metadata, or document verdicts. Each consumer still parses and validates.
    """

    def __init__(self) -> None:
        self._snapshots: tuple[_HistoricalSpecSnapshot, ...] = ()
        self._generation_sources: dict[tuple[pathlib.Path, str, int], str] = {}

    def lookup(self, root: pathlib.Path, commit: str) -> _HistoricalSpecSnapshot | None:
        return next(
            (
                snapshot
                for snapshot in self._snapshots
                if snapshot.root == root.resolve() and snapshot.commit == commit
            ),
            None,
        )

    def remember(self, snapshot: _HistoricalSpecSnapshot) -> None:
        if len(self._snapshots) < 4:
            self._snapshots = (*self._snapshots, snapshot)


@dataclasses.dataclass(frozen=True)
class SpecDocument:
    """One immutable registered Markdown member of a Spec Package."""

    path: pathlib.PurePosixPath
    profile_id: str
    artifact_id: str
    status: str
    parent_ids: tuple[str, ...]
    body: str = ""
    cancellation: object = None
    source_text: str = ""
    items: tuple[tuple[str, ...], ...] = ()
    evidence_registry: DocumentRegistry | None = None


@dataclasses.dataclass(frozen=True)
class PackageEvidence:
    """Generation 6 evidence and acceptance read once for one package."""

    criteria: frozenset[str]
    work: frozenset[str]
    planned_pairs: frozenset[tuple[str, str]]
    pass_pairs: frozenset[tuple[str, str]]
    acceptance: Mapping[str, str]
    unresolved_failures: frozenset[str]
    historically_closed: frozenset[str] = frozenset()
    # (criterion, Task path, its decision row's first four cells, reason): an
    # accepted criterion the sdlc 1.9.0 acceptance rule does not support.
    acceptance_gaps: tuple[
        tuple[str, pathlib.PurePosixPath, tuple[str, ...], str], ...
    ] = ()


@dataclasses.dataclass(frozen=True)
class SpecPackage:
    """One canonical prefixless Stage 03 package."""

    path: pathlib.Path
    number: str
    slug: str
    spec: SpecDocument
    plan: SpecDocument | None
    tasks: tuple[SpecDocument, ...]
    contracts: tuple[pathlib.PurePosixPath, ...]
    evidence: PackageEvidence | None = None


@dataclasses.dataclass(frozen=True, order=True)
class SpecPackageFinding:
    """One deterministic Stage 03 lifecycle finding."""

    code: str
    path: str
    message: str


@dataclasses.dataclass(frozen=True)
class SpecPackageLifecycleValidation:
    """Repository findings plus exact transitions proved by current Task rows."""

    findings: tuple[SpecPackageFinding, ...]
    actual_transitions: frozenset[tuple[str, str, str]]
    actual_normalizations: frozenset[tuple[str, str, str]] = frozenset()
    generation_source: str | None = None


@dataclasses.dataclass(frozen=True)
class _LifecycleEvent:
    artifact_id: str
    source: str
    target: str
    evidence: str
    host_path: pathlib.PurePosixPath


@dataclasses.dataclass(frozen=True)
class _LifecycleReconciliation:
    artifact_id: str
    source: str
    target: str
    canonical_carrier: str
    canonical_source_commit: str
    canonical_integration_commit: str
    duplicate_source_commit: str
    duplicate_integration_commit: str
    disposition: str
    evidence: str
    host_path: pathlib.PurePosixPath


@dataclasses.dataclass(frozen=True)
class _MigrationProof:
    source_revision: str
    host_path: pathlib.PurePosixPath


@dataclasses.dataclass(frozen=True)
class _GenerationIntegration:
    """The exact first-parent merge that joined the new contract to main."""

    revision: str
    main_revision: str


@dataclasses.dataclass(frozen=True)
class _LoadBudget:
    entries: int = 0
    file_bytes: int = 0


def _path_identity(metadata: os.stat_result) -> tuple[int, int]:
    """Return what a symlink swap cannot forge.

    The stat-then-open check exists to prove the descriptor refers to the
    object that was stat'd. Only device and inode carry that. Link count and
    timestamps move whenever anything else writes into the directory, which on
    a shared parent such as /tmp happens continuously and proves nothing; an
    attacker who swaps a directory can match a timestamp with utimensat but
    cannot match an inode. Content that must not move while a load runs is
    guarded separately by the fuller snapshot below.
    """

    return (metadata.st_dev, metadata.st_ino)


def _directory_snapshot(
    metadata: os.stat_result,
) -> tuple[int, int, int, int, int, int]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_nlink,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def _open_directory_at(
    parent_descriptor: int,
    name: str,
    label: str,
) -> tuple[int, tuple[int, int, int, int, int, int]]:
    try:
        metadata = os.stat(name, dir_fd=parent_descriptor, follow_symlinks=False)
    except OSError as error:
        raise SpecPackageError(f"cannot stat {label}: {error}") from error
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISDIR(metadata.st_mode):
        raise SpecPackageError(f"{label} must be a regular non-symlink directory")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    try:
        descriptor = os.open(name, flags, dir_fd=parent_descriptor)
    except OSError as error:
        raise SpecPackageError(f"cannot open {label}: {error}") from error
    opened = os.fstat(descriptor)
    if not stat.S_ISDIR(opened.st_mode) or _path_identity(opened) != _path_identity(
        metadata
    ):
        os.close(descriptor)
        raise SpecPackageError(f"{label} changed while opening")
    return descriptor, _directory_snapshot(opened)


def _open_directory_path(
    path: pathlib.Path,
    label: str,
) -> tuple[int, int, str, tuple[int, int, int, int, int, int]]:
    absolute = pathlib.Path(os.path.abspath(path))
    parts = absolute.parts
    if not parts or parts[0] != os.path.sep or len(parts) < 2:
        raise SpecPackageError(f"{label} path must be an absolute contained path")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    parent_descriptor = os.open(os.path.sep, flags)
    try:
        for component in parts[1:-1]:
            if component in {"", ".", ".."}:
                raise SpecPackageError(f"{label} path contains an unsafe component")
            child_descriptor, _ = _open_directory_at(
                parent_descriptor,
                component,
                f"{label} parent",
            )
            os.close(parent_descriptor)
            parent_descriptor = child_descriptor
        name = parts[-1]
        descriptor, snapshot = _open_directory_at(parent_descriptor, name, label)
        return parent_descriptor, descriptor, name, snapshot
    except BaseException:
        os.close(parent_descriptor)
        raise


def _verify_directory_entry(
    parent_descriptor: int,
    name: str,
    descriptor: int,
    snapshot: tuple[int, int, int, int, int, int],
    label: str,
) -> None:
    try:
        final = os.stat(name, dir_fd=parent_descriptor, follow_symlinks=False)
        opened = os.fstat(descriptor)
    except OSError as error:
        raise SpecPackageError(f"{label} changed while loading: {error}") from error
    if (
        stat.S_ISLNK(final.st_mode)
        or not stat.S_ISDIR(final.st_mode)
        or _directory_snapshot(final) != snapshot
        or _directory_snapshot(opened) != snapshot
    ):
        raise SpecPackageError(f"{label} changed or became a symlink while loading")


def _bounded_directory_names(
    descriptor: int,
    *,
    label: str,
    limit: int,
    limit_message: str,
    budget: _LoadBudget,
) -> tuple[tuple[str, ...], _LoadBudget]:
    before = _directory_snapshot(os.fstat(descriptor))
    names: list[str] = []
    current = budget
    try:
        with os.scandir(descriptor) as iterator:
            for entry in iterator:
                if len(names) >= limit:
                    raise SpecPackageError(limit_message)
                if current.entries >= MAX_TOTAL_ENTRIES:
                    raise SpecPackageError(
                        "Stage 03 exceeds the aggregate entry budget"
                    )
                if entry.name in {"", ".", ".."}:
                    raise SpecPackageError(f"{label} contains an unsafe entry")
                names.append(entry.name)
                current = dataclasses.replace(
                    current,
                    entries=current.entries + 1,
                )
    except SpecPackageError:
        raise
    except OSError as error:
        raise SpecPackageError(f"cannot enumerate {label}: {error}") from error
    after = _directory_snapshot(os.fstat(descriptor))
    if after != before:
        raise SpecPackageError(f"{label} changed while enumerating")
    return tuple(sorted(names)), current


def _file_snapshot(metadata: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def _read_regular_utf8_at(
    parent_descriptor: int,
    name: str,
    label: str,
    budget: _LoadBudget,
) -> tuple[str, _LoadBudget]:
    try:
        metadata = os.stat(name, dir_fd=parent_descriptor, follow_symlinks=False)
    except OSError as error:
        raise SpecPackageError(f"cannot stat {label}: {error}") from error
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise SpecPackageError(f"{label} must be a regular non-symlink file")
    if metadata.st_size > MAX_SPEC_FILE_BYTES:
        raise SpecPackageError(f"{label} exceeds the byte limit")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | os.O_NONBLOCK
    )
    try:
        descriptor = os.open(name, flags, dir_fd=parent_descriptor)
        try:
            opened = os.fstat(descriptor)
            if not stat.S_ISREG(opened.st_mode):
                raise SpecPackageError(f"{label} changed to a non-regular file")
            if _file_snapshot(opened) != _file_snapshot(metadata):
                raise SpecPackageError(f"{label} changed while opening")
            if opened.st_size > MAX_SPEC_FILE_BYTES:
                raise SpecPackageError(f"{label} exceeds the byte limit")
            if budget.file_bytes + opened.st_size > MAX_TOTAL_FILE_BYTES:
                raise SpecPackageError("Stage 03 exceeds the aggregate byte budget")
            chunks: list[bytes] = []
            length = 0
            while True:
                chunk = os.read(
                    descriptor,
                    min(64 * 1024, MAX_SPEC_FILE_BYTES + 1 - length),
                )
                if not chunk:
                    break
                chunks.append(chunk)
                length += len(chunk)
                if length > MAX_SPEC_FILE_BYTES:
                    raise SpecPackageError(f"{label} exceeds the byte limit")
            verified = os.fstat(descriptor)
            if (
                _file_snapshot(verified) != _file_snapshot(opened)
                or length != opened.st_size
            ):
                raise SpecPackageError(
                    f"{label} changed while reading or produced a short read"
                )
            final = os.stat(name, dir_fd=parent_descriptor, follow_symlinks=False)
            if stat.S_ISLNK(final.st_mode) or _file_snapshot(final) != _file_snapshot(
                opened
            ):
                raise SpecPackageError(
                    f"{label} changed or became a symlink while reading"
                )
        finally:
            os.close(descriptor)
    except SpecPackageError:
        raise
    except OSError as error:
        raise SpecPackageError(f"cannot read {label}: {error}") from error
    try:
        text = b"".join(chunks).decode("utf-8")
    except UnicodeDecodeError as error:
        raise SpecPackageError(f"{label} must be UTF-8") from error
    return text, dataclasses.replace(
        budget,
        file_bytes=budget.file_bytes + len(b"".join(chunks)),
    )


def _corpus(common: Mapping[str, object], default: object = None) -> object:
    """The generation the recorded packages follow; see corpus_generation."""

    value = corpus_generation(common)
    return default if value is None else value


# Lifecycle generation 8: a package numbered from
# `package_generations.first_package` on writes the core Spec, Plan and Task
# tables. Each is read with its core columns and values, then projected onto
# the recorded columns through `package_generations.core_columns`, so the
# evidence and acceptance rules read one shape for every generation.
_CORE_TABLES = {
    "plan_columns": ("sdlc/plan", "plan.work_units"),
    "evidence_columns": ("sdlc/task", "task.evidence"),
    "criterion_acceptance_columns": ("sdlc/task", "task.acceptance"),
    "execution_items": ("sdlc/task", "task.work_items"),
}
_RECORDED_VALUES = {("Required", "true"): "required", ("Required", "false"): "optional"}
# A result that ran nothing has no exit code; 0 would claim a passing run.
_NOT_RUN_RESULTS = frozenset({"NOT_RUN", "CANCELLED", "NOT_APPLICABLE"})
_CORE_EXIT = re.compile(r"-|0|-?[1-9][0-9]*")


def _is_generation_8(registry: DocumentRegistry, path: object) -> bool:
    return package_generation(registry.common, str(path)) == 8


def _core_table_rows(
    lines: Sequence[str],
    registry: DocumentRegistry,
    key: str,
    *,
    strict_contiguity: bool = True,
    raw: bool = False,
) -> tuple[tuple[str, ...], ...]:
    """Read a generation 8 core table; ``raw`` keeps every core cell."""

    from scripts.lib.document_governance.template_definition import (
        core_role_definition,
    )

    template_id, table_id = _CORE_TABLES[key]
    try:
        core = core_role_definition(registry, template_id)
    except RegistryError as error:
        raise SpecPackageError(str(error)) from error
    placement = registry.common.get("package_generations")
    sources = (
        placement.get("core_columns", {}).get(key)  # type: ignore[union-attr]
        if isinstance(placement, Mapping)
        else None
    )
    if core is None or not sources:
        raise SpecPackageError(
            f"generation 8 requires {template_id} bound to its core role"
        )
    table = next(
        (item for item in core["tables"] if item["table_id"] == table_id),  # type: ignore[union-attr]
        None,
    )
    if table is None:
        raise SpecPackageError(f"core role has no table {table_id}")
    columns = table["columns"]
    headers = tuple(str(column["label"]) for column in columns)
    if any(
        label not in headers
        for source in sources
        if source is not None
        for label in ([source] if isinstance(source, str) else source)
    ):
        raise SpecPackageError(f"package_generations maps {key} to unknown columns")
    projected: list[tuple[str, ...]] = []
    for row in _registered_table_rows(
        lines, headers, strict_contiguity=strict_contiguity
    ):
        values = dict(zip(headers, row, strict=True))
        for column in columns:
            label = str(column["label"])
            allowed = column.get("allowed_values")
            if allowed is not None and values[label] not in {
                ("true" if item else "false") if isinstance(item, bool) else str(item)
                for item in allowed
            }:
                raise SpecPackageError(
                    f"core {table_id} {label} is outside its core values"
                )
            if (
                column.get("value_type") == "integer-or-none"
                and _CORE_EXIT.fullmatch(values[label]) is None
            ):
                raise SpecPackageError(
                    f"core {table_id} {label} must be an integer or -"
                )
        if values.get("Result") in _NOT_RUN_RESULTS and values.get("Exit") != "-":
            raise SpecPackageError(
                f"core {table_id} Exit must be - for a check that did not run"
            )
        if raw:
            projected.append(tuple(row))
            continue
        projected.append(
            tuple(
                "-"
                if source is None
                else _RECORDED_VALUES.get((source, values[source]), values[source])
                if isinstance(source, str)
                else " / ".join(values[label] for label in source)
                for source in sources
            )
        )
    return tuple(projected)


def _snapshot_folder_pattern(path_pattern: str) -> str:
    """The same profile route as a pre-SPEC-0212-TSK-0096 Registry wrote it."""

    return path_pattern.replace(f"/{_TASKS_DIRECTORY}/", "/tasks/").replace(
        f"/{_CONTRACTS_DIRECTORY}/", "/contracts/"
    )


def _validate_registry_contract(registry: DocumentRegistry) -> None:
    for profile_id, expected in _EXPECTED_PROFILES.items():
        profile = registry.profiles.get(profile_id)
        if not isinstance(profile, Mapping):
            raise SpecPackageError(f"Stage 99 profile is missing: {profile_id}")
        path_pattern, artifact_pattern, identity_relation, lifecycle_id = expected
        if (
            profile.get("path_pattern")
            not in {path_pattern, _snapshot_folder_pattern(path_pattern)}
            or profile.get("artifact_id_pattern") != artifact_pattern
            or profile.get("identity_relation") != identity_relation
            or profile.get("lifecycle_id") != lifecycle_id
        ):
            raise SpecPackageError(
                f"Stage 99 Spec Package profile is not canonical: {profile_id}"
            )
        lifecycle = registry.lifecycles.get(lifecycle_id)
        if not isinstance(lifecycle, tuple):
            raise SpecPackageError(f"Stage 99 lifecycle is missing: {lifecycle_id}")
    for filename, profile_id in _CONTRACT_PROFILES.items():
        profile = registry.profiles.get(profile_id)
        expected_path = (
            "docs/03.specs/{package_number:4}-{slug}/02.contracts/" + filename
        )
        if (
            not isinstance(profile, Mapping)
            or profile.get("path_pattern")
            not in {expected_path, _snapshot_folder_pattern(expected_path)}
            or profile.get("frontmatter_policy") != "absent"
        ):
            raise SpecPackageError(
                f"Stage 99 executable contract profile is not canonical: {profile_id}"
            )


def _string_tuple(value: object, field: str) -> tuple[str, ...]:
    if not isinstance(value, tuple) or not all(
        isinstance(item, str) and item for item in value
    ):
        raise SpecPackageError(
            f"Spec Package frontmatter {field} must be a string list"
        )
    if len(value) != len(set(value)):
        raise SpecPackageError(
            f"Spec Package frontmatter {field} contains duplicate identities"
        )
    return value


def _allowed_statuses(
    registry: DocumentRegistry,
    profile_id: str,
) -> tuple[str, ...]:
    lifecycle_id = _EXPECTED_PROFILES[profile_id][3]
    statuses = registry.lifecycles.get(lifecycle_id)
    if not isinstance(statuses, tuple):
        raise SpecPackageError(f"Stage 99 lifecycle is missing: {lifecycle_id}")
    if not all(isinstance(status, str) for status in statuses):
        raise SpecPackageError(
            f"Stage 99 lifecycle statuses are malformed: {lifecycle_id}"
        )
    if _corpus(registry.common, 0) >= 6:
        # Preserved and historical packages keep the statuses that generation 6
        # normalized away; current packages are held to the lifecycle by
        # _validate_parent_authority.
        legacy = tuple(
            source
            for profile, source, _ in sorted(_registered_normalizations(registry))
            if profile == lifecycle_id and source not in statuses
        )
        return statuses + tuple(dict.fromkeys(legacy))
    return statuses


def _parse_document(
    parent_descriptor: int,
    name: str,
    display_path: pathlib.Path,
    relative: pathlib.PurePosixPath,
    *,
    profile_id: str,
    expected_artifact_id: str,
    registry: DocumentRegistry,
    budget: _LoadBudget,
) -> tuple[SpecDocument, _LoadBudget]:
    text, current = _read_regular_utf8_at(
        parent_descriptor,
        name,
        f"Stage 03 {profile_id}",
        budget,
    )
    try:
        record = frontmatter_record_from_text(display_path, text)
    except FrontmatterError as error:
        raise SpecPackageError(str(error)) from error
    if record.metadata.get("type") != document_type(profile_id):
        raise SpecPackageError(
            f"{relative} must declare type: {document_type(profile_id)}"
        )
    artifact_id = record.metadata.get("artifact_id")
    if artifact_id != expected_artifact_id:
        raise SpecPackageError(
            f"{relative} must own {expected_artifact_id}, found {artifact_id!r}"
        )
    status = record.metadata.get("status")
    items: tuple[tuple[str, ...], ...] = ()
    if profile_id == "task" and _corpus(registry.common, 0) >= 6:
        items = _execution_item_rows(record.body, registry, relative)
        if items:
            if "status" in record.metadata:
                raise SpecPackageError(
                    f"{relative} multi-item Task must not declare a frontmatter status"
                )
            status = _item_status_summary(
                [row[4] for row in items],
                frozenset(registry.lifecycle_terminal_statuses.get("task", ())),
            )
    if not isinstance(status, str) or status not in _allowed_statuses(
        registry, profile_id
    ):
        raise SpecPackageError(
            f"{relative} status is outside the {profile_id} lifecycle: {status!r}"
        )
    parent_ids = _string_tuple(record.metadata.get("parent_ids"), "parent_ids")
    return (
        SpecDocument(
            relative,
            profile_id,
            artifact_id,
            status,
            parent_ids,
            body=record.body,
            cancellation=record.metadata.get("cancellation"),
            source_text=text,
            items=items,
        ),
        current,
    )


def _validate_spec_parents(document: SpecDocument) -> None:
    if any(
        _EXTERNAL_PARENT_ID.fullmatch(parent) is None for parent in document.parent_ids
    ):
        raise SpecPackageError(
            f"{document.path} Spec parents must use canonical uppercase stable IDs"
        )
    if document.artifact_id in document.parent_ids:
        raise SpecPackageError(f"{document.path} may not parent itself")


def _validate_plan_parents(document: SpecDocument, spec_id: str) -> None:
    if document.parent_ids != (spec_id,):
        raise SpecPackageError(
            f"{document.path} plan parent must be exactly its owning {spec_id}"
        )


def _validate_task_parents(
    document: SpecDocument,
    *,
    spec_id: str,
    plan_id: str | None,
    current_contracts: bool,
    task_ids: frozenset[str] = frozenset(),
) -> None:
    if current_contracts:
        valid = plan_id is not None and document.parent_ids == (plan_id,)
    else:
        required = (spec_id, plan_id) if plan_id is not None else (spec_id,)
        valid = (plan_id is not None and document.parent_ids == (plan_id,)) or (
            document.parent_ids[: len(required)] == required
            and all(
                parent in task_ids and parent != document.artifact_id
                for parent in document.parent_ids[len(required) :]
            )
        )
    if not valid:
        raise SpecPackageError(
            f"{document.path} task parent must match its owning Plan contract"
        )


def _validate_parent_authority(
    spec: SpecDocument,
    plan: SpecDocument | None,
    tasks: tuple[SpecDocument, ...],
) -> None:
    """Generation 6: parents record authority; Tasks own execution."""
    authority = {"draft", "in-review", "approved", "cancelled"}
    for parent in (spec, plan):
        if parent is not None and parent.status not in authority:
            raise SpecPackageError(
                f"{parent.path} status is outside the {parent.profile_id} lifecycle: "
                f"{parent.status!r}"
            )
    if plan is None:
        return
    task_terminal = {"completed", "cancelled"}
    parent_terminal = {"cancelled"}
    if spec.status in parent_terminal:
        if plan.status not in parent_terminal or any(
            task.status not in task_terminal for task in tasks
        ):
            raise SpecPackageError(
                f"{plan.path} terminal package contains an active Plan or Task"
            )
        return
    if plan.status in parent_terminal:
        raise SpecPackageError(f"{plan.path} Plan cannot end before its Spec")
    rank = {"draft": 0, "in-review": 1, "approved": 2}
    if rank[plan.status] > rank[spec.status]:
        raise SpecPackageError(f"{plan.path} Plan cannot be ahead of its Spec")
    if spec.status == plan.status == "approved":
        return
    # An item's own status counts: a blocked summary must not hide a running item.
    statuses = [
        status
        for task in tasks
        for status in ([row[4] for row in task.items] if task.items else [task.status])
    ]
    if any(status not in task_terminal | {"draft", "blocked"} for status in statuses):
        raise SpecPackageError(
            f"{plan.path} a Task may run only under an approved Spec and Plan"
        )


def _validate_execution_states(
    spec: SpecDocument,
    plan: SpecDocument | None,
    tasks: tuple[SpecDocument, ...],
    registry: DocumentRegistry | None = None,
) -> None:
    if registry is not None and _corpus(registry.common, 0) >= 6:
        _validate_parent_authority(spec, plan, tasks)
        return
    if plan is None:
        return
    task_terminal = {"completed", "cancelled"}
    parent_terminal = {"completed", "cancelled"}
    if spec.status in {"cancelled"}:
        if plan.status not in parent_terminal or any(
            task.status not in task_terminal for task in tasks
        ):
            raise SpecPackageError(
                f"{plan.path} terminal package contains an active Plan or Task"
            )
        return
    if spec.status != plan.status:
        raise SpecPackageError(
            f"{plan.path} Spec and Plan must share one status projection"
        )
    if not tasks:
        if spec.status not in {
            "draft",
            "in-review",
            "approved",
            "in-progress",
            "blocked",
        }:
            raise SpecPackageError(
                f"{plan.path} empty package has an invalid status projection"
            )
        return
    remaining = tuple(task for task in tasks if task.status not in task_terminal)
    if spec.status in {"draft", "in-review"}:
        if any(task.status != "draft" for task in remaining):
            raise SpecPackageError(
                f"{plan.path} pre-execution package contains an active Task"
            )
        return
    if not remaining:
        if spec.status not in {"approved", "in-progress", "blocked", "completed"}:
            raise SpecPackageError(
                f"{plan.path} terminal-only package has an invalid status projection"
            )
        return
    if any(task.status == "in-progress" for task in remaining):
        expected = "in-progress"
    elif all(task.status == "blocked" for task in remaining):
        expected = "blocked"
    else:
        if spec.status not in {"approved", "in-progress", "blocked"}:
            raise SpecPackageError(
                f"{plan.path} fallback package has an invalid status projection"
            )
        return
    if spec.status != expected:
        raise SpecPackageError(
            f"{plan.path} parent status projection must be {expected}"
        )


_COMMENT_OPENER = re.compile("<!--")


@functools.cache
def _literal_comment_parser() -> MarkdownIt:
    from markdown_it import MarkdownIt
    from markdown_it.rules_inline import backtick, escape

    def remember(
        rule: Callable[[StateInline, bool], bool], state: StateInline, silent: bool
    ) -> bool:
        start, count = state.pos, len(state.tokens)
        matched = rule(state, silent)
        # Image descriptions tokenize a substring with the same environment.
        if (
            matched
            and not silent
            and len(state.tokens) > count
            and state.src is state.env["literal_comment_source"]
        ):
            token = state.tokens[-1]
            offsets = state.env["literal_comment_openers"]
            if token.type == "code_inline":
                offsets.update(
                    match.start()
                    for match in _COMMENT_OPENER.finditer(state.src, start, state.pos)
                )
            elif token.markup == r"\<" and state.src.startswith("<!--", start + 1):
                offsets.add(start + 1)
        return matched

    parser = MarkdownIt("commonmark")
    parser.inline.ruler.at("backticks", functools.partial(remember, backtick))
    parser.inline.ruler.at("escape", functools.partial(remember, escape))
    return parser


def _literal_comment_openers(body: str, lines: Sequence[str]) -> set[tuple[int, int]]:
    """Locate raw comment openers that the inline lexer consumed as literals."""
    protected: set[tuple[int, int]] = set()
    if "<!--" not in body or ("`" not in body and r"\<!--" not in body):
        return protected
    parser = _literal_comment_parser()
    env = {}
    blocks = parser.block.parse(body, parser, env, []) or ()
    for block in blocks:
        if block.type != "inline" or block.map is None or "<!--" not in block.content:
            continue
        offsets: set[int] = set()
        env["literal_comment_source"] = block.content
        env["literal_comment_openers"] = offsets
        parser.inline.parse(block.content, parser, env, [])
        start = 0
        for index, inline_line in enumerate(block.content.split("\n"), block.map[0]):
            if "<!--" in inline_line:
                # Block prefixes and trailing spaces can differ from the raw line.
                raw = list(_COMMENT_OPENER.finditer(lines[index]))
                inline = list(_COMMENT_OPENER.finditer(inline_line))
                if len(raw) == len(inline):
                    protected.update(
                        (index, source.start())
                        for source, token in zip(raw, inline, strict=True)
                        if start + token.start() in offsets
                    )
            start += len(inline_line) + 1
    return protected


def _completion_line_states(
    lines: Sequence[str], *, literal_openers: set[tuple[int, int]] | None = None
) -> list[tuple[str, str | None]]:
    """Pair each line with its visible text; a fenced line has none."""
    states: list[tuple[str, str | None]] = []
    fence: str | None = None
    comment = False
    for index, line in enumerate(lines):
        if fence is not None:
            if re.fullmatch(
                rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}[ \t]*", line
            ):
                fence = None
            states.append((line, None))
            continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if not comment and opening and not (opening[1][0] == "`" and "`" in opening[2]):
            fence = opening[1]
            states.append((line, None))
            continue
        parts: list[str] = []
        column = 0
        for token in re.split(r"(<!--|--!?>)", line):
            if comment:
                if re.fullmatch(r"--!?>", token):
                    comment = False
            elif token == "<!--" and (
                literal_openers is None or (index, column) not in literal_openers
            ):
                comment = True
                parts.append(" ")
            else:
                parts.append(token)
            column += len(token)
        states.append((line, "".join(parts)))
    return states


def _completion_visible_lines(body: str) -> list[str]:
    """Give each consumer fresh lines from the shared immutable text parse."""

    try:
        return list(_completion_visible_snapshot(payload_text(body)))
    except CommonDocumentError as error:
        raise SpecPackageError(str(error)) from error


@functools.lru_cache(maxsize=8)
def _completion_visible_snapshot(body: str) -> tuple[str, ...]:
    """Keep completion evidence inside the shared Markdown form boundary."""
    from scripts.lib.document_governance.metadata.heading import _markdown_form_lines

    normalized = body.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines[-1]:
        lines.pop()
    form_lines = _markdown_form_lines(body)
    # Scan comments before the mask: hidden HTML can affect later lines.
    # Use the same canonical heading as the metadata form reader.
    result: list[str] = []
    states = _completion_line_states(
        lines, literal_openers=_literal_comment_openers(normalized, lines)
    )
    for index, (_, visible) in enumerate(states):
        _, source, heading = form_lines[index]
        if visible and heading is not None:
            level, title = heading
            visible = f"{'#' * level} {title}"
        result.append((visible or "") if source else "")
    return tuple(result)


# A Registry ``common`` heading value names its legacy H2. A document in the
# common form (COMMON-DOC-FORM-1) carries the same section as an H3 under a
# new H2; Registry ``common.section_forms`` names that H2 and H3, and the
# Registry check binds both to the profile's registered sections. The tracked
# Registry is read directly, as `registry._registered_types` does.
@functools.lru_cache(maxsize=1)
def _common_form_paths() -> Mapping[str, tuple[str, str]]:
    forms = registry_module.load_registry().common.get("section_forms")
    if not isinstance(forms, Mapping):
        # A current Registry without the binding must not read as "no section".
        raise RegistryError("current Registry lacks common.section_forms")
    return MappingProxyType(
        {
            heading: (str(form["section"]), str(form["subsection"]))
            for heading, form in forms.items()  # type: ignore[union-attr]
            if "subsection" in form
        }
    )


def _section_end(lines: list[str], start: int, level: int) -> int:
    return next(
        (
            index
            for index in range(start, len(lines))
            if re.match(rf"#{{1,{level}}} ", lines[index])
        ),
        len(lines),
    )


def _contract_span(body: str, heading: str) -> tuple[list[str], int]:
    """Return the section a common key names and its heading level."""
    lines = _completion_visible_lines(body)
    marker = "## " + heading
    found = [(index, 2) for index, line in enumerate(lines) if line == marker]
    path = _common_form_paths().get(heading)
    if path is not None:
        parents = [index for index, line in enumerate(lines) if line == "## " + path[0]]
        for parent in parents:
            end = _section_end(lines, parent + 1, 2)
            found.extend(
                (index, 3)
                for index in range(parent + 1, end)
                if lines[index] == "### " + path[1]
            )
        if len(parents) > 1:
            found.append((-1, 2))
    if len(found) != 1:
        raise SpecPackageError(f"completion requires one {marker}")
    start, level = found[0]
    return lines[start + 1 : _section_end(lines, start + 1, level)], level


def _contract_section(body: str, heading: str) -> list[str]:
    return _contract_span(body, heading)[0]


def _child_blocks(
    section: list[str], level: int, subsection: str
) -> tuple[str, list[list[str]]]:
    """Return the child marker and each block it opens inside a section.

    A subsection is one heading level below its section: H3 under a legacy H2
    and H4 under a common-form H3.
    """
    prefix = "#" * (level + 1) + " "
    marker = prefix + subsection
    blocks = []
    for index, line in enumerate(section):
        if line == marker:
            end = next(
                (
                    stop
                    for stop in range(index + 1, len(section))
                    if section[stop].startswith(prefix)
                ),
                len(section),
            )
            blocks.append(section[index + 1 : end])
    return marker, blocks


def _has_execution_items(text: str) -> bool:
    """Find a visible Execution Items heading without opening historical schemas."""
    from scripts.lib.document_governance.metadata.heading import _markdown_form_lines

    try:
        text = payload_text(text)
    except CommonDocumentError as error:
        raise SpecPackageError(str(error)) from error
    return "Execution Items" in text and any(
        heading in {(3, "Execution Items"), (4, "Execution Items")}
        for _, _, heading in _markdown_form_lines(text)
    )


def acceptance_criterion_id(number: int) -> str:
    """Display a stable criterion number without reallocating its identity."""
    if type(number) is not int or number < 1:
        raise SpecPackageError("criterion number must be a positive integer")
    return f"AC-{number:04d}"


def acceptance_criterion_number(display: str) -> int:
    match = re.fullmatch(r"AC-([0-9]+)", display) if isinstance(display, str) else None
    if match is None:
        raise SpecPackageError("criterion display must be a canonical AC identity")
    try:
        number = int(match[1])
    except ValueError as error:
        raise SpecPackageError("criterion display number is invalid") from error
    if number < 1 or acceptance_criterion_id(number) != display:
        raise SpecPackageError("criterion display must be a canonical AC identity")
    return number


def _ac_declaration(line: str) -> int | None:
    ordinal = re.match(r"^([1-9][0-9]*)\.\s+", line)
    text = re.sub(r"^(?:[-*+]|[1-9][0-9]*\.)\s+", "", line)
    if text.startswith("|"):
        cells = [cell.strip() for cell in text.strip("|").split("|")]
        token = cells[0]
        if re.match(r"(?:\*\*|`)?AC-", token) and not any(cells[1:]):
            raise SpecPackageError("criterion declaration has no observable outcome")
    else:
        match = re.match(
            r"(?:\*\*(AC-[^*]+)\*\*|`(AC-[^`]+)`|(AC-[^: .]+))[:.]\s+\S", text
        )
        if match is None:
            if ordinal is None and re.match(r"(?:\*\*|`)?AC-", text):
                raise SpecPackageError("criterion declaration is malformed")
            return None
        token = next(value for value in match.groups() if value is not None)
    if token.startswith("**") and token.endswith("**"):
        token = token[2:-2]
    elif token.startswith("`") and token.endswith("`"):
        token = token[1:-1]
    if re.match(r"(?:\*\*|`)?AC-", token) is None:
        return None
    number = acceptance_criterion_number(token)
    if ordinal is not None and int(ordinal[1]) != number:
        raise SpecPackageError("criterion ordinal and AC identity disagree")
    return number


def acceptance_criterion_numbers(spec_body: str, heading: str) -> tuple[int, ...]:
    """Read canonical AC displays or historical numbers, preserving their meaning."""
    canonical: list[int] = []
    historical: list[int] = []
    for line in _contract_section(spec_body, heading):
        number = _ac_declaration(line)
        if number is not None:
            canonical.append(number)
        elif match := re.match(r"^([1-9][0-9]*)\. \S", line):
            historical.append(int(match[1]))
    if canonical and historical:
        raise SpecPackageError(
            "criterion declarations mix AC and historical identities"
        )
    return tuple(canonical or historical)


# sdlc.md says an approval without its source is invalid, and
# approval-boundaries.md#authorization-source-and-records names the channels
# that supply one: the user, an operator through a trusted channel, or a
# native provider permission origin. An agent, hook, schema, CLI argument or
# the Task itself is none of them, because a record cannot authorize itself.
APPROVAL_SOURCES = frozenset({"user", "operator", "native-provider"})
_APPROVAL_SOURCE_MESSAGE = (
    "cancellation {} section must state `Source:` as user, operator or "
    "native-provider; a record cannot name itself or an agent as its source"
)
_SOURCE_LINE = re.compile(r"^[-*]?\s*Source:\s*([A-Za-z][A-Za-z-]*)", re.I)


def task_cancellation_findings(
    task_id: str,
    cancellation: object,
    criteria: frozenset[int],
    task_statuses: Mapping[str, str],
    *,
    generation: int = 4,
    references: frozenset[str] = frozenset(),
    approval_sources: Mapping[str, str | None] | None = None,
) -> tuple[str, ...]:
    """Judge cancellation without changing metadata or exempting completion."""
    if not isinstance(cancellation, Mapping):
        return ("cancellation must be an object",)
    if generation >= 5:
        expected = {"reason", "authorization_ref", "criteria_disposition"}
        if set(cancellation) != expected:
            return (
                "cancellation requires exactly reason, authorization_ref, and criteria_disposition",
            )
        for field in ("reason", "authorization_ref"):
            value = cancellation.get(field)
            if not isinstance(value, str) or not value.strip():
                return (f"cancellation {field} must be a nonempty string",)
        if cancellation["authorization_ref"] not in references:
            return (
                "cancellation authorization_ref must resolve to one unique same-Task heading",
            )
        if (
            approval_sources is not None
            and approval_sources.get(str(cancellation["authorization_ref"]))
            not in APPROVAL_SOURCES
        ):
            return (_APPROVAL_SOURCE_MESSAGE.format("authorization_ref"),)
        entries = cancellation.get("criteria_disposition")
        if not isinstance(entries, (list, tuple)):
            return ("cancellation criteria_disposition must be a list",)
        seen_criteria: set[int] = set()
        for entry in entries:
            if not isinstance(entry, Mapping):
                return ("cancellation criteria disposition must be an object",)
            criterion = entry.get("criterion")
            if type(criterion) is not int or criterion not in criteria:
                return ("cancellation criterion must name a Spec acceptance criterion",)
            if criterion in seen_criteria:
                return ("cancellation criterion must occur only once",)
            seen_criteria.add(criterion)
            alternatives = {"successor", "withdrawal_ref"} & set(entry)
            if set(entry) != {"criterion", *alternatives} or len(alternatives) != 1:
                return (
                    "cancellation criterion needs exactly one successor or approved withdrawal reference",
                )
            if "withdrawal_ref" in entry:
                reference = entry["withdrawal_ref"]
                if not isinstance(reference, str) or not reference.strip():
                    return ("cancellation withdrawal_ref must be nonempty",)
                if reference not in references:
                    return (
                        "cancellation withdrawal_ref must resolve to one unique same-Task heading",
                    )
                if (
                    approval_sources is not None
                    and approval_sources.get(reference) not in APPROVAL_SOURCES
                ):
                    return (_APPROVAL_SOURCE_MESSAGE.format("withdrawal_ref"),)
                continue
            target = entry["successor"]
            if (
                not isinstance(target, str)
                or target == task_id
                or target not in task_statuses
                or task_statuses[target] == "cancelled"
            ):
                return (
                    "cancellation successor must name another non-cancelled package Task",
                )
        return ()
    for field in ("reason", "approved_by"):
        value = cancellation.get(field)
        if not isinstance(value, str) or not value.strip():
            return (f"cancellation {field} must be a nonempty string",)
    approved_at = cancellation.get("approved_at")
    if (
        not isinstance(approved_at, str)
        or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", approved_at) is None
    ):
        return ("cancellation approved_at must be a YYYY-MM-DD date",)
    try:
        datetime.date.fromisoformat(approved_at)
    except ValueError:
        return ("cancellation approved_at must be a valid date",)
    entries = cancellation.get("criteria")
    if not isinstance(entries, (list, tuple)):
        return ("cancellation criteria must be a list",)
    seen_criteria: set[int] = set()
    for entry in entries:
        if not isinstance(entry, Mapping):
            return ("cancellation criteria entry must be an object",)
        criterion = entry.get("criterion")
        if type(criterion) is not int or criterion not in criteria:
            return ("cancellation criterion must name a Spec acceptance criterion",)
        if criterion in seen_criteria:
            return ("cancellation criterion must occur only once",)
        seen_criteria.add(criterion)
        if ("reassigned_to" in entry) == ("withdrawn" in entry):
            return (
                "cancellation criterion needs exactly one of reassigned_to or withdrawn",
            )
        if "withdrawn" in entry:
            if (
                not isinstance(entry["withdrawn"], str)
                or not entry["withdrawn"].strip()
            ):
                return ("cancellation withdrawn must be a nonempty reason",)
        else:
            target = entry["reassigned_to"]
            if (
                not isinstance(target, str)
                or target == task_id
                or target not in task_statuses
                or task_statuses[target] == "cancelled"
            ):
                return (
                    "cancellation reassigned_to must name another non-cancelled package Task",
                )
    return ()


def _v5_cancellation_findings(
    document: SpecDocument,
    criteria: frozenset[int],
    statuses: Mapping[str, str],
) -> tuple[str, ...]:
    findings = task_cancellation_findings(
        document.artifact_id,
        document.cancellation,
        criteria,
        statuses,
        generation=5,
        references=_document_anchor_references(document.source_text),
        approval_sources=_document_anchor_sources(document.source_text),
    )
    if findings:
        return findings
    assert isinstance(document.cancellation, Mapping)
    entries = document.cancellation["criteria_disposition"]
    assert isinstance(entries, (list, tuple))
    disposed = {entry["criterion"] for entry in entries if isinstance(entry, Mapping)}
    if disposed != set(criteria):
        return ("cancellation criteria disposition must match assigned criteria",)
    return ()


def _document_anchor_sources(source_text: str) -> Mapping[str, str | None]:
    """Map each unique heading anchor to the source its section states.

    The first `Source:` line of the section names it; a section without one
    maps to None, and a non-unique heading stays unresolved elsewhere.
    """

    lines = _completion_visible_lines(source_text)
    found: list[tuple[str, int, int]] = []
    for index, line in enumerate(lines):
        match = re.fullmatch(r"(#{1,6}) +(.+?) *#*", line)
        if match is not None:
            found.append(("#" + _heading_anchor(match.group(2)), len(match[1]), index))
    sources: dict[str, str | None] = {}
    for anchor, level, index in found:
        if [name for name, _, _ in found].count(anchor) != 1:
            continue
        end = _section_end(lines, index + 1, level)
        sources[anchor] = next(
            (
                found_source.group(1).lower()
                for line in lines[index + 1 : end]
                if (found_source := _SOURCE_LINE.match(line.strip())) is not None
            ),
            None,
        )
    return sources


def _document_anchor_references(source_text: str) -> frozenset[str]:
    anchors = [
        "#" + _heading_anchor(match.group(1))
        for line in _completion_visible_lines(source_text)
        if (match := re.fullmatch(r"#{1,6} +(.+?) *#*", line)) is not None
    ]
    return frozenset(anchor for anchor in anchors if anchors.count(anchor) == 1)


def _registered_table_rows(
    lines: Sequence[str],
    headers: tuple[str, ...],
    *,
    allowed_headers: frozenset[tuple[str, ...]] = frozenset(),
    strict_contiguity: bool = False,
) -> tuple[tuple[str, ...], ...]:
    def is_visible_pipe_row(line: str) -> bool:
        content = line.lstrip(" ")
        return len(line) - len(content) <= 3 and content.startswith("|")

    matches: list[int] = []
    for index, line in enumerate(lines):
        if not line.startswith("|"):
            continue
        cells = tuple(cell.strip() for cell in line.strip().strip("|").split("|"))
        if cells == headers:
            matches.append(index)
        elif cells and cells[0] == headers[0] and cells not in allowed_headers:
            raise SpecPackageError("registered evidence table has malformed headers")
    if not matches:
        if strict_contiguity and any(is_visible_pipe_row(line) for line in lines):
            raise SpecPackageError("registered evidence table must be contiguous")
        return ()
    if len(matches) != 1:
        raise SpecPackageError("registered evidence table must occur only once")
    index = matches[0]
    if (
        index + 1 >= len(lines)
        or re.fullmatch(rf"\|(?: *:?-+:? *\|){{{len(headers)}}}", lines[index + 1])
        is None
    ):
        raise SpecPackageError(
            f"registered evidence requires a {len(headers)}-column table"
        )
    rows: list[tuple[str, ...]] = []
    table_end = index + 2
    for line in lines[table_end:]:
        if not line.startswith("|"):
            break
        values = tuple(cell.strip() for cell in line.strip().strip("|").split("|"))
        if len(values) != len(headers) or any(not value for value in values):
            raise SpecPackageError("registered evidence table has malformed columns")
        rows.append(values)
        table_end += 1
    if not rows:
        raise SpecPackageError("registered evidence table requires at least one row")
    if strict_contiguity and (
        any(is_visible_pipe_row(line) for line in lines[:index])
        or any(is_visible_pipe_row(line) for line in lines[table_end:])
    ):
        raise SpecPackageError("registered evidence table must be contiguous")
    return tuple(rows)


def _completion_rows(
    task: SpecDocument,
    contract: Mapping[str, object],
) -> tuple[tuple[str, tuple[tuple[str, ...], ...]], ...]:
    lines = _contract_section(task.body, str(contract["task_section"]))
    registered: list[tuple[str, tuple[str, ...]]] = []
    for key in ("table_headers", "item_table_headers"):
        raw_headers = contract.get(key)
        if key == "item_table_headers" and raw_headers is None:
            continue
        if not isinstance(raw_headers, (list, tuple)) or not all(
            isinstance(header, str) and header for header in raw_headers
        ):
            raise SpecPackageError(f"completion evidence {key} is malformed")
        registered.append((key, tuple(raw_headers)))
    allowed = frozenset(headers for _, headers in registered)
    tables: list[tuple[str, tuple[tuple[str, ...], ...]]] = []
    for key, headers in registered:
        try:
            rows = _registered_table_rows(
                lines,
                headers,
                allowed_headers=allowed,
            )
        except SpecPackageError as error:
            raise SpecPackageError(f"completion evidence: {error}") from error
        if rows:
            tables.append((key, _criterion_rows(rows, 0)))
    if len(tables) > 1:
        raise SpecPackageError("Task must use one registered completion table shape")
    return tuple(tables)


def _review_rows(
    task: SpecDocument,
    registry: DocumentRegistry,
) -> tuple[tuple[str, str, str], ...]:
    contract = registry.common.get("review_evidence")
    if not isinstance(contract, Mapping):
        raise SpecPackageError("review evidence contract is missing from Registry")
    section_name = contract.get("section")
    raw_headers = contract.get("table_headers")
    if not isinstance(section_name, str) or not isinstance(raw_headers, (list, tuple)):
        raise SpecPackageError("review evidence contract is malformed")
    headers = tuple(raw_headers)
    if len(headers) != 3 or not all(
        isinstance(header, str) and header for header in headers
    ):
        raise SpecPackageError("review evidence table headers are malformed")
    try:
        rows = _registered_table_rows(
            _contract_section(task.body, section_name),
            headers,
        )
    except SpecPackageError as error:
        raise SpecPackageError(f"review evidence: {error}") from error
    return tuple(
        (_criterion_cell(criterion), acceptance, evidence)
        for criterion, acceptance, evidence in rows
    )


def _task_result_value(result: str, allowed: frozenset[str]) -> str:
    if result not in allowed:
        raise SpecPackageError("Task result is outside the registered result values")
    return result


def _registered_common_values(
    registry: DocumentRegistry, key: str, expected_length: int | None = None
) -> tuple[str, ...]:
    values = registry.common.get(key)
    if (
        not isinstance(values, (list, tuple))
        or not all(isinstance(value, str) and value for value in values)
        or len(values) != len(set(values))
        or (expected_length is not None and len(values) != expected_length)
    ):
        raise SpecPackageError(f"{key} is missing or malformed in Registry")
    return tuple(values)


def _registered_common_section(registry: DocumentRegistry, key: str) -> str:
    value = registry.common.get(key)
    if not isinstance(value, str) or not value:
        raise SpecPackageError(f"{key} is missing or malformed in Registry")
    return value


_TOOL_VERSION = re.compile(r"\d+(?:\.\d+)+")


def _check_fields(check: str) -> dict[str, str] | None:
    """The method, tool and command of a `method=...; tool=...; command=...` Check."""
    fields = {
        key.strip(): value.strip()
        for key, _, value in (
            part.partition("=") for part in check.split(";") if "=" in part
        )
    }
    if not {"method", "tool", "command"} <= set(fields):
        return None
    return fields


def _tool_identity(tool: str) -> tuple[str, tuple[int, ...]]:
    version = _TOOL_VERSION.search(tool)
    name = " ".join(_TOOL_VERSION.sub("", tool).split())
    return name, tuple(int(n) for n in version.group().split(".")) if version else ()


def _equivalent_check(earlier: str, later: str) -> bool:
    """C07 (D-01, D-02): the later Check keeps the earlier guarantee.

    Same method, the same tool at an equal or newer version, and the same
    command or one that extends it; a narrower or different command, another
    tool or an older version is a different Check.
    """
    old, new = _check_fields(earlier), _check_fields(later)
    if old is None or new is None or old["method"] != new["method"]:
        return False
    old_tool, new_tool = _tool_identity(old["tool"]), _tool_identity(new["tool"])
    if old_tool[0] != new_tool[0] or new_tool[1] < old_tool[1]:
        return False
    command = old["command"]
    return new["command"] == command or new["command"].startswith(command + " ")


def _resolution_sentences(task_body: str) -> list[str]:
    section = re.search(
        r"^#{1,6} Resolution Links[ \t]*$(.*?)(?=^#{1,6} |\Z)",
        task_body,
        re.MULTILINE | re.DOTALL,
    )
    return re.split(r"(?<=[.;])\s+", section.group(1) if section else "")


def _names(row_id: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![\w-]){re.escape(row_id)}(?![\w-])")


def _declares_supersedes(
    task_body: str, later: str, earlier: str, cells: tuple[str, ...]
) -> bool:
    """The later row names the earlier one in its Input or Location, or the
    Resolution Links say the later resolves the earlier."""
    named = _names(earlier)
    if any(named.search(cell) for cell in cells):
        return True
    return any(
        _names(later).search(sentence)
        and "resolve" in sentence
        and named.search(sentence)
        for sentence in _resolution_sentences(task_body)
    )


def _check_method(check: str) -> str | None:
    """The method of a generation 7 `method=...` Check or a generation 8
    `Method / Command` pair."""
    fields = _check_fields(check)
    if fields is not None:
        return fields["method"]
    method, separator, _ = check.partition(" / ")
    return method.strip() if separator else None


_COMMIT_CITATION = re.compile(r"`[0-9a-f]{7,40}`")


def _declares_replacement(
    task_body: str, later: str, earlier: str, earlier_check: str, later_check: str
) -> bool:
    """AC-0040: the earlier row's procedure was removed or replaced.

    The later row keeps the earlier method, and one Resolution Links sentence
    says "<later> replaces <earlier>" and cites, in backticks, the commit that
    changed the procedure. The commit is not looked up, and whether the
    replacement keeps the earlier guarantee is a review question recorded in
    the Task; this only refuses an undeclared, reversed, uncited or
    cross-method replacement.
    """
    method = _check_method(earlier_check)
    if method is None or method != _check_method(later_check):
        return False
    for sentence in _resolution_sentences(task_body):
        before, verb, after = sentence.partition(" replaces ")
        # The later row comes before the verb and the earlier one after it.
        if (
            verb
            and _names(later).search(before)
            and _names(earlier).search(after)
            and _COMMIT_CITATION.search(after)
        ):
            return True
    return False


def _cell_references(value: str, label: str) -> tuple[str, ...]:
    references = tuple(item.strip() for item in value.split(","))
    if not references or any(not item for item in references):
        raise SpecPackageError(f"{label} references are malformed")
    return references


def _criterion_cell(value: str) -> str:
    references = _cell_references(value, "Criterion")
    semantic = tuple(
        str(acceptance_criterion_number(reference))
        if reference.startswith("AC-")
        else reference
        for reference in references
    )
    if any(reference.startswith("AC-") for reference in references) and len(
        set(semantic)
    ) != len(semantic):
        raise SpecPackageError("criterion references repeat the same semantic identity")
    return ", ".join(semantic)


def _criterion_rows(
    rows: tuple[tuple[str, ...], ...], column: int
) -> tuple[tuple[str, ...], ...]:
    return tuple(
        (*row[:column], _criterion_cell(row[column]), *row[column + 1 :])
        for row in rows
    )


def _work_references(value: str) -> tuple[str, ...]:
    if value == "None":
        return ()
    references: list[str] = []
    for item in _cell_references(value, "Plan Dependencies"):
        match = re.fullmatch(r"W([1-9][0-9]*)[–-]W([1-9][0-9]*)", item)
        if match is None:
            references.append(item)
            continue
        start, end = map(int, match.groups())
        if start >= end:
            raise SpecPackageError("Plan dependency range is malformed")
        references.extend(f"W{number}" for number in range(start, end + 1))
    if any(re.fullmatch(r"W[1-9][0-9]*", item) is None for item in references):
        raise SpecPackageError("Plan Dependencies must reference Work Unit identities")
    return tuple(references)


def _v5_plan_rows(
    plan: SpecDocument, registry: DocumentRegistry
) -> tuple[tuple[str, ...], ...]:
    headers = _registered_common_values(registry, "plan_columns", 6)
    if headers != (
        "Work Unit",
        "Criteria",
        "Work",
        "Dependencies",
        "Task",
        "Verification",
    ):
        raise SpecPackageError("generation 5 Plan columns are not canonical")
    lines = _contract_section(
        plan.body, _registered_common_section(registry, "plan_section")
    )
    if _is_generation_8(registry, plan.path):
        rows = _core_table_rows(lines, registry, "plan_columns")
    else:
        rows = _registered_table_rows(lines, headers, strict_contiguity=True)
    return _criterion_rows(rows, 1)


def _v5_evidence_rows(
    task: SpecDocument, registry: DocumentRegistry
) -> tuple[tuple[str, ...], ...]:
    headers = _registered_common_values(registry, "evidence_columns", 8)
    if headers != (
        "Evidence",
        "Criteria",
        "Work Unit",
        "Check",
        "Input",
        "Result",
        "Location",
        "Acceptance",
    ):
        raise SpecPackageError("generation 5 Evidence columns are not canonical")
    return _criterion_rows(
        _registered_table_rows(
            _contract_section(
                task.body, _registered_common_section(registry, "task_section")
            ),
            headers,
            strict_contiguity=True,
        ),
        1,
    )


def _v5_evidence_contract(
    spec: SpecDocument,
    plan: SpecDocument | None,
    tasks: tuple[SpecDocument, ...],
    registry: DocumentRegistry,
    historical_tasks: frozenset[pathlib.PurePosixPath] = frozenset(),
    historical_completed_pairs: Mapping[
        pathlib.PurePosixPath, frozenset[tuple[str, str]]
    ]
    | None = None,
) -> tuple[
    frozenset[str],
    frozenset[str],
    frozenset[tuple[str, str]],
    frozenset[tuple[str, str]],
]:
    criterion_numbers = tuple(
        str(number)
        for number in acceptance_criterion_numbers(
            spec.body, _registered_common_section(registry, "spec_section")
        )
    )
    if not criterion_numbers or len(criterion_numbers) != len(set(criterion_numbers)):
        raise SpecPackageError(
            "generation 5 evidence requires unique numbered Spec criteria"
        )
    criteria = frozenset(criterion_numbers)
    if plan is None:
        if tasks:
            raise SpecPackageError("generation 5 Task evidence requires a Plan")
        return criteria, frozenset(), frozenset(), frozenset()
    plan_rows = _v5_plan_rows(plan, registry)
    work: set[str] = set()
    planned_pairs: set[tuple[str, str]] = set()
    assignments: dict[tuple[str, str], frozenset[str]] = {}
    task_references = _task_references(tasks)
    for unit, raw_criteria, _, dependencies, raw_tasks, _ in plan_rows:
        if re.fullmatch(r"W[1-9][0-9]*", unit) is None or unit in work:
            raise SpecPackageError("Plan Work Unit identities must be unique W labels")
        if any(reference not in work for reference in _work_references(dependencies)):
            raise SpecPackageError(
                "Plan Dependencies must reference earlier Work Units"
            )
        work.add(unit)
        assigned = _cell_references(raw_tasks, "Plan Task")
        if any(reference not in task_references for reference in assigned):
            raise SpecPackageError("Plan Task must name a same-package Task")
        assigned_ids = frozenset(task_references[reference] for reference in assigned)
        for criterion in _cell_references(raw_criteria, "Plan Criteria"):
            if criterion not in criteria:
                raise SpecPackageError("Plan row references an unknown criterion")
            pair = (criterion, unit)
            planned_pairs.add(pair)
            assignments[pair] = assigned_ids
    results = frozenset(_registered_common_values(registry, "result_domain"))
    acceptance = frozenset(_registered_common_values(registry, "acceptance_domain"))
    if results != {"NOT_RUN", "PASS", "FAIL", "DEFER", "NOT_APPLICABLE"}:
        raise SpecPackageError("generation 5 result domain is not canonical")
    if acceptance != {"pending", "accepted", "rejected", "not-required"}:
        raise SpecPackageError("generation 5 acceptance domain is not canonical")
    completed_pairs: set[tuple[str, str]] = set()
    for task in tasks:
        assigned = {
            pair
            for pair, assigned_tasks in assignments.items()
            if task.artifact_id in assigned_tasks
        }
        if task.path in historical_tasks:
            admitted = (historical_completed_pairs or {}).get(task.path, frozenset())
            completed_pairs.update(assigned & admitted)
            continue
        if task.status == "cancelled":
            cancellation = task.cancellation
            entries = (
                cancellation.get("criteria_disposition", ())
                if isinstance(cancellation, Mapping)
                else ()
            )
            disposed = {
                str(entry.get("criterion"))
                for entry in entries
                if isinstance(entry, Mapping)
            }
            assigned_criteria = {criterion for criterion, _ in assigned}
            if disposed != assigned_criteria:
                raise SpecPackageError(
                    "cancelled Task criteria disposition must match its Plan assignment"
                )
            successors = {
                str(entry.get("criterion")): entry.get("successor")
                for entry in entries
                if isinstance(entry, Mapping) and "successor" in entry
            }
            for pair in assigned:
                successor = successors.get(pair[0])
                if successor is None:
                    continue
                successor_id = (
                    task_references.get(successor)
                    if isinstance(successor, str)
                    else None
                )
                if successor_id is None or successor_id not in assignments[pair]:
                    raise SpecPackageError(
                        "cancellation successor must be assigned the disposed Plan work"
                    )
        rows = _v5_evidence_rows(task, registry)
        task_completed_pairs: set[tuple[str, str]] = set()
        for _evidence, raw_criteria, unit, _, _, result, _, disposition in rows:
            if unit not in work:
                raise SpecPackageError("Evidence row references an unknown Work Unit")
            row_criteria = _cell_references(raw_criteria, "Evidence Criteria")
            if any(
                (criterion, unit) not in planned_pairs for criterion in row_criteria
            ):
                raise SpecPackageError(
                    "Evidence row references an unknown criterion/Work Unit pair"
                )
            if any(
                task.artifact_id not in assignments[(criterion, unit)]
                for criterion in row_criteria
            ):
                raise SpecPackageError(
                    f"{task.path}: Evidence row is outside the Plan Task assignment"
                )
            if result not in results:
                raise SpecPackageError(
                    "Evidence Result is outside the registered result domain"
                )
            if disposition not in acceptance:
                raise SpecPackageError(
                    "Evidence Acceptance is outside the registered acceptance domain"
                )
            if result == "PASS" and disposition == "accepted":
                row_pairs = {(criterion, unit) for criterion in row_criteria}
                task_completed_pairs.update(row_pairs)
        if task.status == "completed":
            completed_pairs.update(task_completed_pairs)
            if not assigned <= task_completed_pairs:
                raise SpecPackageError(
                    "completed Task requires PASS and accepted evidence"
                )
    return (
        criteria,
        frozenset(work),
        frozenset(planned_pairs),
        frozenset(completed_pairs),
    )


def _subsection_lines(body: str, section: str, subsection: str) -> list[str]:
    try:
        lines, level = _contract_span(body, section)
    except SpecPackageError:
        return []
    marker, blocks = _child_blocks(lines, level, subsection)
    if not blocks:
        return []
    if len(blocks) != 1:
        raise SpecPackageError(f"{marker} must occur only once")
    return blocks[0]


def _execution_item_rows(
    body: str, registry: DocumentRegistry, relative: pathlib.PurePosixPath
) -> tuple[tuple[str, ...], ...]:
    contract = registry.common.get("execution_items")
    if not isinstance(contract, Mapping):
        raise SpecPackageError("execution items contract is missing from Registry")
    headers = tuple(contract.get("table_headers", ()))
    minimum = contract.get("minimum_rows")
    if len(headers) != 6 or type(minimum) is not int:
        raise SpecPackageError("execution items contract is malformed")
    lines = _subsection_lines(
        body, str(contract.get("section")), str(contract.get("subsection"))
    )
    try:
        rows = (
            _core_table_rows(
                lines, registry, "execution_items", strict_contiguity=False
            )
            if _is_generation_8(registry, relative)
            else _registered_table_rows(lines, headers)
        )
    except SpecPackageError as error:
        raise SpecPackageError(f"{relative}: Execution Items: {error}") from error
    if not rows:
        return ()
    if len(rows) < minimum:
        raise SpecPackageError(
            f"{relative}: Execution Items need at least {minimum} rows"
        )
    allowed = _allowed_statuses(registry, "task")
    names: set[str] = set()
    units: set[str] = set()
    for item, raw_units, _scope, _owner, status, blocker in rows:
        if item in names:
            raise SpecPackageError(f"{relative}: Execution Item names must be unique")
        names.add(item)
        for unit in _cell_references(raw_units, "Execution Item Work Unit"):
            if re.fullmatch(r"W[1-9][0-9]*", unit) is None or unit in units:
                raise SpecPackageError(
                    f"{relative}: each Work Unit belongs to one Execution Item"
                )
            units.add(unit)
        if status not in allowed:
            raise SpecPackageError(
                f"{relative}: Execution Item status is outside the task lifecycle"
            )
        if status in {"blocked", "cancelled"} and blocker == "-":
            raise SpecPackageError(
                f"{relative}: a {status} Execution Item must name its blocker or reason"
            )
    return rows


def _v6_evidence_rows(
    task: SpecDocument, registry: DocumentRegistry
) -> tuple[tuple[str, ...], ...]:
    generation = _corpus(registry.common, 6)
    headers = _registered_common_values(
        registry, "evidence_columns", 9 if generation >= 7 else 8
    )
    if headers[-1] != "Resolves":
        raise SpecPackageError("generation 6 Evidence columns are not canonical")
    lines = _contract_section(
        task.body, _registered_common_section(registry, "task_section")
    )
    if _is_generation_8(registry, task.path):
        rows = _core_table_rows(lines, registry, "evidence_columns")
    else:
        rows = _registered_table_rows(lines, headers, strict_contiguity=True)
    return _criterion_rows(rows, 1)


def _core_evidence_cells(
    task: SpecDocument, registry: DocumentRegistry
) -> tuple[tuple[str, ...], ...]:
    """Core Evidence cells with stable semantic criteria, in core order."""

    return _criterion_rows(
        _core_table_rows(
            _contract_section(
                task.body, _registered_common_section(registry, "task_section")
            ),
            registry,
            "evidence_columns",
            raw=True,
        ),
        1,
    )


def _criterion_acceptance_rows(
    task: SpecDocument, registry: DocumentRegistry
) -> tuple[tuple[str, ...], ...]:
    generation = _corpus(registry.common, 6)
    headers = _registered_common_values(
        registry, "criterion_acceptance_columns", 5 if generation >= 7 else 4
    )
    lines = _contract_section(
        task.body,
        _registered_common_section(registry, "criterion_acceptance_section"),
    )
    if _is_generation_8(registry, task.path):
        rows = _core_table_rows(lines, registry, "criterion_acceptance_columns")
    else:
        rows = _registered_table_rows(lines, headers, strict_contiguity=True)
    return _criterion_rows(rows, 0)


def _historical_pass_pairs(
    task: SpecDocument,
    historical_completed_pairs: Mapping[
        pathlib.PurePosixPath, frozenset[tuple[str, str]]
    ]
    | None,
) -> frozenset[tuple[str, str]]:
    return (historical_completed_pairs or {}).get(task.path, frozenset())


def _unit_is_live(task: SpecDocument, unit: str) -> bool:
    """Whether a Task can still prove a Work Unit; a cancelled Task or item cannot."""

    if task.status == "cancelled":
        return False
    return not task.items or any(
        row[4] != "cancelled"
        and unit in _cell_references(row[1], "Execution Item Work Unit")
        for row in task.items
    )


def _task_references(tasks: Sequence[SpecDocument]) -> dict[str, str]:
    """Map each ID form a Plan Task cell may use to the Task's artifact ID."""

    return {
        reference: task.artifact_id
        for task in tasks
        for reference in (
            task.artifact_id,
            task.artifact_id.rsplit("-", 2)[-2]
            + "-"
            + task.artifact_id.rsplit("-", 1)[-1],
        )
    }


def _citation_gap(
    criterion: str,
    evidence: str,
    names: Mapping[str, tuple[str, frozenset[str], str, str]],
    resolved: set[tuple[str, str]],
) -> str | None:
    """Why an accepted criterion's cited rows fall short of sdlc 1.9.0, if they do."""

    cited = () if evidence == "-" else _cell_references(evidence, "Acceptance Evidence")
    if not any(names[ref][0] == "PASS" and criterion in names[ref][1] for ref in cited):
        return f"criterion {criterion} must cite a PASS row for it"
    for reference in cited:
        if names[reference][0] != "PASS" and (reference, criterion) not in resolved:
            return (
                f"criterion {criterion} cites {reference}, a non-PASS row "
                "no later row resolves"
            )
    return None


def _v6_evidence_contract(
    spec: SpecDocument,
    plan: SpecDocument | None,
    tasks: tuple[SpecDocument, ...],
    registry: DocumentRegistry,
    historical_tasks: frozenset[pathlib.PurePosixPath] = frozenset(),
    historical_completed_pairs: Mapping[
        pathlib.PurePosixPath, frozenset[tuple[str, str]]
    ]
    | None = None,
) -> PackageEvidence:
    """Judge Evidence, criterion acceptance and Task completion together.

    Evidence rows are observations. One Criterion Acceptance row per
    criterion owns the decision; a historical Task closes the pairs its own
    generation admitted and needs no acceptance row.
    """

    criterion_numbers = tuple(
        str(number)
        for number in acceptance_criterion_numbers(
            spec.body, _registered_common_section(registry, "spec_section")
        )
    )
    if not criterion_numbers or len(criterion_numbers) != len(set(criterion_numbers)):
        raise SpecPackageError(
            "generation 6 evidence requires unique numbered Spec criteria"
        )
    criteria = frozenset(criterion_numbers)
    if plan is None:
        if tasks:
            raise SpecPackageError("generation 6 Task evidence requires a Plan")
        return PackageEvidence(
            criteria, frozenset(), frozenset(), frozenset(), {}, frozenset()
        )
    plan_rows = _v5_plan_rows(plan, registry)
    work: set[str] = set()
    planned_pairs: set[tuple[str, str]] = set()
    assignments: dict[tuple[str, str], frozenset[str]] = {}
    task_references = _task_references(tasks)
    for unit, raw_criteria, _, dependencies, raw_tasks, _ in plan_rows:
        if re.fullmatch(r"W[1-9][0-9]*", unit) is None or unit in work:
            raise SpecPackageError("Plan Work Unit identities must be unique W labels")
        if any(reference not in work for reference in _work_references(dependencies)):
            raise SpecPackageError(
                "Plan Dependencies must reference earlier Work Units"
            )
        work.add(unit)
        assigned = _cell_references(raw_tasks, "Plan Task")
        if any(reference not in task_references for reference in assigned):
            raise SpecPackageError("Plan Task must name a same-package Task")
        assigned_ids = frozenset(task_references[reference] for reference in assigned)
        for criterion in _cell_references(raw_criteria, "Plan Criteria"):
            if criterion not in criteria:
                raise SpecPackageError("Plan row references an unknown criterion")
            pair = (criterion, unit)
            planned_pairs.add(pair)
            assignments[pair] = assigned_ids
    decisions = frozenset(_registered_common_values(registry, "acceptance_domain"))
    pass_pairs: set[tuple[str, str]] = set()
    failures: dict[str, set[str]] = {}
    acceptance: dict[str, str] = {}
    owned: dict[str, set[str]] = {}
    task_pass_pairs: dict[str, set[tuple[str, str]]] = {}
    historical_pairs: set[tuple[str, str]] = set()
    live_pairs: set[tuple[str, str]] = set()
    live_pass: set[tuple[str, str]] = set()
    decision_rows: dict[str, tuple[pathlib.PurePosixPath, tuple[str, ...]]] = {}
    gaps: dict[str, str] = {}
    current_tasks = tuple(task for task in tasks if task.path not in historical_tasks)
    # Cancelled Tasks last, so a live decision row is registered before them.
    for task in sorted(tasks, key=lambda task: task.status == "cancelled"):
        assigned_pairs = {
            pair
            for pair, assigned_tasks in assignments.items()
            if task.artifact_id in assigned_tasks
        }
        if task.path in historical_tasks:
            admitted = assigned_pairs & _historical_pass_pairs(
                task, historical_completed_pairs
            )
            pass_pairs.update(admitted)
            historical_pairs.update(admitted)
            live_pass.update(admitted)
            continue
        task_registry = task.evidence_registry or registry
        generation = _corpus(task_registry.common, 6)
        task_results = frozenset(
            _registered_common_values(task_registry, "result_domain")
        )
        names: dict[str, tuple[str, frozenset[str], str, str]] = {}
        resolved: set[tuple[str, str]] = set()
        passed: set[tuple[str, str]] = set()
        for row in _v6_evidence_rows(task, task_registry):
            name, raw_criteria, unit, check, row_input, result, location, *tail = row
            required, resolves = tail if generation >= 7 else ("required", tail[0])
            if required not in {"required", "optional"}:
                raise SpecPackageError("Evidence Required must be required or optional")
            if name in names:
                raise SpecPackageError(f"{task.path}: Evidence names must be unique")
            if unit not in work:
                raise SpecPackageError("Evidence row references an unknown Work Unit")
            row_criteria = frozenset(
                _cell_references(raw_criteria, "Evidence Criteria")
            )
            if any(
                (criterion, unit) not in planned_pairs for criterion in row_criteria
            ):
                raise SpecPackageError(
                    "Evidence row references an unknown criterion/Work Unit pair"
                )
            if any(
                task.artifact_id not in assignments[(criterion, unit)]
                for criterion in row_criteria
            ):
                raise SpecPackageError(
                    f"{task.path}: Evidence row is outside the Plan Task assignment"
                )
            if result not in task_results:
                raise SpecPackageError(
                    "Evidence Result is outside the registered result domain"
                )
            if resolves != "-":
                if result != "PASS":
                    raise SpecPackageError(
                        f"{task.path}: only a PASS row may resolve an earlier FAIL"
                    )
                for target in _cell_references(resolves, "Evidence Resolves"):
                    earlier = names.get(target)
                    if (
                        earlier is None
                        or (
                            earlier[0] == "PASS"
                            if generation >= 7
                            else earlier[0] != "FAIL"
                        )
                        or not (earlier[1] & row_criteria)
                    ):
                        raise SpecPackageError(
                            f"{task.path}: Resolves must name an earlier FAIL row "
                            "that shares a criterion"
                        )
                    if generation >= 7 and (
                        earlier[2] != unit
                        or (
                            earlier[3] != check
                            and not (
                                _equivalent_check(earlier[3], check)
                                and _declares_supersedes(
                                    task.body, name, target, (row_input, location)
                                )
                            )
                            and not _declares_replacement(
                                task.body, name, target, earlier[3], check
                            )
                        )
                    ):
                        raise SpecPackageError(
                            "Resolves requires the same Work Unit and the same Check "
                            "or a declared equivalent one, or a declared replacement "
                            "of a removed procedure"
                        )
                    for criterion in earlier[1] & row_criteria:
                        resolved.add((target, criterion))
                        failures.get(criterion, set()).discard(
                            f"{task.artifact_id}:{target}"
                        )
            # A cancelled Task's open rows stay as history (SDLC acceptance).
            if task.status != "cancelled" and (
                (result != "PASS" and required == "required")
                if generation >= 7
                else result == "FAIL"
            ):
                for criterion in row_criteria:
                    failures.setdefault(criterion, set()).add(
                        f"{task.artifact_id}:{name}"
                    )
            if result == "PASS":
                passed.update((criterion, unit) for criterion in row_criteria)
            names[name] = (result, row_criteria, unit, check)
        pass_pairs.update(passed)
        task_pass_pairs[task.artifact_id] = passed
        live_pairs.update(
            pair for pair in assigned_pairs if _unit_is_live(task, pair[1])
        )
        live_pass.update(pair for pair in passed if _unit_is_live(task, pair[1]))
        for row in _criterion_acceptance_rows(task, task_registry):
            criterion, decision, evidence, rationale, *owner = row
            # A current Task's row is the criterion's one decision (SDLC); a
            # cancelled Task, read last, keeps its earlier row only as history.
            if task.status == "cancelled" and criterion in acceptance:
                continue
            if generation >= 7 and (not owner or owner[0] == "-"):
                raise SpecPackageError("Criterion Acceptance requires a Current Owner")
            if criterion not in criteria:
                raise SpecPackageError(
                    f"{task.path}: Criterion Acceptance names an unknown criterion"
                )
            if criterion in acceptance:
                raise SpecPackageError(
                    f"criterion {criterion} has more than one acceptance decision"
                )
            if not any(pair[0] == criterion for pair in assigned_pairs):
                raise SpecPackageError(
                    f"{task.path}: Criterion Acceptance names a criterion "
                    "outside the Plan Task assignment"
                )
            if decision not in decisions:
                raise SpecPackageError(
                    "Criterion Acceptance is outside the registered acceptance domain"
                )
            if decision in {"rejected", "not-required"} and rationale == "-":
                raise SpecPackageError(
                    f"{task.path}: a {decision} criterion needs a Decision"
                )
            if evidence != "-" and any(
                reference not in names
                for reference in _cell_references(evidence, "Acceptance Evidence")
            ):
                raise SpecPackageError(
                    f"{task.path}: Criterion Acceptance must cite this Task's Evidence"
                )
            acceptance[criterion] = decision
            owned.setdefault(task.artifact_id, set()).add(criterion)
            decision_rows[criterion] = (
                task.path,
                (criterion, decision, evidence, rationale),
            )
            if decision == "accepted":
                reason = _citation_gap(criterion, evidence, names, resolved)
                if reason is not None:
                    gaps[criterion] = reason
    unresolved = frozenset(
        criterion for criterion, open_rows in failures.items() if open_rows
    )
    deciding = {
        task.artifact_id for task in current_tasks if task.status != "cancelled"
    }
    missing_rows = sorted(
        {
            criterion
            for (criterion, _), assigned_tasks in assignments.items()
            if assigned_tasks & deciding
        }
        - set(acceptance),
        key=int,
    )
    if missing_rows:
        raise SpecPackageError(
            f"criterion {missing_rows[0]} has no Criterion Acceptance row"
        )
    for criterion, decision in acceptance.items():
        if decision != "accepted":
            continue
        if not any(pair[0] == criterion for pair in pass_pairs):
            raise SpecPackageError(
                f"accepted criterion {criterion} has no PASS evidence"
            )
        if criterion in unresolved:
            raise SpecPackageError(
                f"accepted criterion {criterion} has an unresolved "
                + ("required observation" if generation >= 7 else "FAIL")
            )
        unproved = sorted(
            pair[1] for pair in live_pairs - live_pass if pair[0] == criterion
        )
        if unproved and criterion not in gaps:
            gaps[criterion] = (
                f"criterion {criterion} has no PASS for Work Unit {unproved[0]}"
            )
    closed = {
        criterion
        for criterion, decision in acceptance.items()
        if decision in {"accepted", "not-required"}
    }
    for task in current_tasks:
        assigned_pairs = {
            pair
            for pair, assigned_tasks in assignments.items()
            if task.artifact_id in assigned_tasks
        }
        passed = task_pass_pairs.get(task.artifact_id, set())
        if task.status == "cancelled":
            _v6_cancelled_task(task, assigned_pairs, assignments, task_references)
            continue
        groups: list[tuple[str, set[tuple[str, str]]]]
        if task.items:
            groups = [
                (
                    row[4],
                    {
                        pair
                        for pair in assigned_pairs
                        if pair[1]
                        in _cell_references(row[1], "Execution Item Work Unit")
                    },
                )
                for row in task.items
            ]
            item_units = {
                unit
                for row in task.items
                for unit in _cell_references(row[1], "Execution Item Work Unit")
            }
            if item_units != {unit for _, unit in assigned_pairs}:
                raise SpecPackageError(
                    f"{task.path}: Execution Items must cover exactly the Task's Plan Work Units"
                )
        else:
            groups = [(task.status, assigned_pairs)]
        owned_here = owned.get(task.artifact_id, set())
        for status, pairs in groups:
            if status != "completed":
                continue
            missing = {
                pair
                for pair in pairs
                if pair not in passed and acceptance.get(pair[0]) != "not-required"
            }
            if missing:
                raise SpecPackageError(
                    f"{task.path}: completed work requires PASS evidence"
                )
            if not {criterion for criterion, _ in pairs} & owned_here <= closed:
                raise SpecPackageError(
                    f"{task.path}: completed work requires its criteria accepted"
                )
    historically_closed = frozenset(
        criterion
        for criterion in criteria - set(acceptance)
        if (pairs := {pair for pair in planned_pairs if pair[0] == criterion})
        and pairs <= historical_pairs
    )
    return PackageEvidence(
        criteria,
        frozenset(work),
        frozenset(planned_pairs),
        frozenset(pass_pairs),
        dict(acceptance),
        unresolved,
        historically_closed,
        tuple(
            (criterion, *decision_rows[criterion], reason)
            for criterion, reason in sorted(gaps.items(), key=lambda item: int(item[0]))
        ),
    )


def _v6_cancelled_task(
    task: SpecDocument,
    assigned: set[tuple[str, str]],
    assignments: Mapping[tuple[str, str], frozenset[str]],
    task_references: Mapping[str, str],
) -> None:
    cancellation = task.cancellation
    entries = (
        cancellation.get("criteria_disposition", ())
        if isinstance(cancellation, Mapping)
        else ()
    )
    disposed = {
        str(entry.get("criterion")) for entry in entries if isinstance(entry, Mapping)
    }
    if disposed != {criterion for criterion, _ in assigned}:
        raise SpecPackageError(
            "cancelled Task criteria disposition must match its Plan assignment"
        )
    successors = {
        str(entry.get("criterion")): entry.get("successor")
        for entry in entries
        if isinstance(entry, Mapping) and "successor" in entry
    }
    for pair in assigned:
        successor = successors.get(pair[0])
        if successor is None:
            continue
        successor_id = (
            task_references.get(successor) if isinstance(successor, str) else None
        )
        if successor_id is None or successor_id not in assignments[pair]:
            raise SpecPackageError(
                "cancellation successor must be assigned the disposed Plan work"
            )


# A repository path in a code span. Promotion Map prose that names a target
# without one ("the glossary") and a package-local link are not read.
_PROMOTION_TARGET = re.compile(
    r"`((?!01\.tasks/|02\.contracts/)[^`\s]+/[^`\s/]+\.(?:md|json|ya?ml|py|sh|toml))`"
)


def _promotion_findings(package: SpecPackage) -> tuple[str, ...]:
    """Each target path the Plan's Promotion Map names must reach a receipt.

    A receipt of a Task that is not cancelled covers a target by naming its
    repository path, or its bare file name when no other target shares that
    name, with the update or the reason none is needed; the commit, the reason
    and any target the Plan names in prose stay a review.
    """

    if package.plan is None:
        return ()
    targets = tuple(
        dict.fromkeys(
            _PROMOTION_TARGET.findall(
                "\n".join(
                    line
                    for subsection in (
                        "Durable Meaning",
                        "Owner and Receipt",
                        "Durable Owners",
                        "Consumer Updates",
                    )
                    for line in _subsection_lines(
                        package.plan.body, "Promotion Map", subsection
                    )
                )
            )
        )
    )
    receipts = "\n".join(
        line
        for task in package.tasks
        if task.status != "cancelled"
        for line in _subsection_lines(task.body, "Handoff", "Promotion Receipt")
    )
    names = [pathlib.PurePosixPath(target).name for target in targets]

    def covered(target: str, name: str) -> bool:
        if re.search(rf"(?<![\w.-]){re.escape(target)}(?![\w-])", receipts):
            return True
        # A bare name abbreviates a target only when no other target shares it.
        return names.count(name) == 1 and bool(
            re.search(rf"(?<![\w./-]){re.escape(name)}(?![\w-])", receipts)
        )

    return tuple(
        f"Promotion Map target {target} appears in no Promotion Receipt"
        for target, name in zip(targets, names, strict=True)
        if not covered(target, name)
    )


def archive_readiness_findings(
    package: SpecPackage, evidence: PackageEvidence
) -> tuple[str, ...]:
    """Why a package is not yet ready for archive review; empty means ready.

    Readiness is derived on read and is never archive approval.
    """

    findings: list[str] = []
    authority = {"approved", "cancelled"}
    if package.spec.status not in authority:
        findings.append(f"Spec is {package.spec.status}")
    if package.plan is None or package.plan.status not in authority:
        findings.append(
            "Plan is missing"
            if package.plan is None
            else f"Plan is {package.plan.status}"
        )
    if package.spec.status in {"cancelled"}:
        return tuple(findings)
    for task in package.tasks:
        if task.status not in {"completed", "cancelled"}:
            findings.append(f"{task.artifact_id} is {task.status}")
    closed = evidence.historically_closed | {
        criterion
        for criterion, decision in evidence.acceptance.items()
        if decision in {"accepted", "not-required"}
    }
    open_criteria = sorted(evidence.criteria - closed, key=int)
    findings.extend(
        f"criterion {criterion} is not accepted" for criterion in open_criteria
    )
    findings.extend(
        f"criterion {criterion} has an unresolved FAIL"
        for criterion in sorted(evidence.unresolved_failures, key=int)
    )
    findings.extend(_promotion_findings(package))
    return tuple(findings)


def _item_status_summary(
    statuses: Sequence[str], terminal_statuses: frozenset[str]
) -> str:
    if "blocked" in statuses:
        return "blocked"
    terminal = [status in terminal_statuses for status in statuses]
    if "in-progress" in statuses or (any(terminal) and not all(terminal)):
        return "in-progress"
    if "ready" in statuses:
        return "ready"
    if "draft" in statuses:
        return "draft"
    if all(status == "cancelled" for status in statuses):
        return "cancelled"
    return "completed"


def _validate_task_item_evidence(
    spec: SpecDocument,
    plan: SpecDocument | None,
    tasks: tuple[SpecDocument, ...],
    registry: DocumentRegistry,
    historical_tasks: frozenset[pathlib.PurePosixPath] = frozenset(),
    historical_completed_pairs: Mapping[
        pathlib.PurePosixPath, frozenset[tuple[str, str]]
    ]
    | None = None,
) -> PackageEvidence | None:
    if _corpus(registry.common, 0) >= 6:
        return _v6_evidence_contract(
            spec,
            plan,
            tasks,
            registry,
            historical_tasks,
            historical_completed_pairs,
        )
    if _corpus(registry.common) == 5:
        _v5_evidence_contract(
            spec,
            plan,
            tasks,
            registry,
            historical_tasks,
            historical_completed_pairs,
        )
        return
    contract = registry.common.get("spec_completion_evidence")
    if not isinstance(contract, Mapping):
        raise SpecPackageError("completion evidence contract is missing from Registry")
    raw_result_values = contract.get("task_result_values")
    if not isinstance(raw_result_values, (list, tuple)) or not all(
        isinstance(value, str) and value for value in raw_result_values
    ):
        raise SpecPackageError("Task result values are missing from Registry")
    result_values = frozenset(raw_result_values)
    review_contract = registry.common.get("review_evidence")
    allowed_acceptance = (
        review_contract.get("acceptance_values")
        if isinstance(review_contract, Mapping)
        else None
    )
    if not isinstance(allowed_acceptance, (list, tuple)) or not all(
        isinstance(value, str) and value for value in allowed_acceptance
    ):
        raise SpecPackageError("review acceptance values are missing from Registry")
    acceptance_values = frozenset(allowed_acceptance)
    tables = tuple((task, _completion_rows(task, contract)) for task in tasks)
    terminal_statuses = frozenset(registry.lifecycle_terminal_statuses["task"])
    legacy_tables = tuple(
        (task, rows)
        for task, task_tables in tables
        for key, rows in task_tables
        if key == "table_headers"
    )
    if any(
        len(rows) > 1 and task.status not in terminal_statuses
        for task, rows in legacy_tables
    ):
        raise SpecPackageError("multi-row completion evidence requires item statuses")
    evidence_tables = tuple(
        (task, key, rows) for task, task_tables in tables for key, rows in task_tables
    )
    if not evidence_tables:
        return
    if plan is None:
        raise SpecPackageError("item evidence requires a Plan")
    criteria = frozenset(
        str(number)
        for number in acceptance_criterion_numbers(
            spec.body, str(contract["spec_section"])
        )
    )
    work = frozenset(
        re.findall(
            r"^[1-9][0-9]*\. (?:\*\*)?(W[1-9][0-9]*)(?:\*\*)?: \S",
            "\n".join(_contract_section(plan.body, str(contract["plan_section"]))),
            re.M,
        )
    )
    if not criteria or not work:
        raise SpecPackageError(
            "item evidence requires criterion and Plan work identities"
        )
    allowed_statuses = frozenset(registry.lifecycles["task"])
    task_statuses = {task.artifact_id: task.status for task in tasks}
    pairs: set[tuple[str, str]] = set()
    for task, key, raw_rows in evidence_tables:
        rows = tuple(
            (
                criterion,
                unit,
                task.status,
                result,
                owner,
            )
            if key == "table_headers"
            else (criterion, unit, status, result, owner)
            for criterion, unit, *tail in raw_rows
            for status, result, owner in (
                (task.status, tail[0], tail[1])
                if key == "table_headers"
                else (tail[0], tail[1], tail[2]),
            )
        )
        statuses: list[str] = []
        reviews = _review_rows(task, registry)
        legacy_terminal_without_review = (
            key == "table_headers" and task.status in terminal_statuses and not reviews
        )
        if legacy_terminal_without_review:
            for criterion, unit, _, _ in raw_rows:
                pair = (criterion, unit)
                if pair in pairs:
                    raise SpecPackageError(
                        f"{task.path}: item evidence duplicates a criterion/work pair: "
                        f"{criterion}/{unit}"
                    )
                pairs.add(pair)
            continue
        if not reviews and not legacy_terminal_without_review:
            raise SpecPackageError(f"{task.path}: Review Evidence table is required")
        review_by_criterion: dict[str, str] = {}
        for criterion, acceptance, _ in reviews:
            if criterion in review_by_criterion:
                raise SpecPackageError("review evidence duplicates acceptance criteria")
            if acceptance not in acceptance_values:
                raise SpecPackageError(
                    "review evidence acceptance is outside the registered values"
                )
            review_by_criterion[criterion] = acceptance
        cancelled_criteria: frozenset[int] = frozenset()
        if any(row[2] == "cancelled" for row in rows):
            findings = task_cancellation_findings(
                task.artifact_id,
                task.cancellation,
                frozenset(int(criterion) for criterion in criteria),
                task_statuses,
            )
            if findings:
                raise SpecPackageError(f"{task.path}: {findings[0]}")
            assert isinstance(task.cancellation, Mapping)
            cancelled_criteria = frozenset(
                entry["criterion"]
                for entry in task.cancellation["criteria"]
                if isinstance(entry, Mapping)
            )
        for criterion, unit, status, result, owner in rows:
            if criterion not in criteria or unit not in work:
                raise SpecPackageError(
                    "item evidence has an unknown criterion or Plan work unit"
                )
            pair = (criterion, unit)
            if pair in pairs:
                raise SpecPackageError(
                    f"{task.path}: item evidence duplicates a criterion/work pair: "
                    f"{criterion}/{unit}"
                )
            pairs.add(pair)
            if status not in allowed_statuses:
                raise SpecPackageError(
                    "item evidence status is outside the Task lifecycle"
                )
            if status == "cancelled" and int(criterion) not in cancelled_criteria:
                raise SpecPackageError(
                    "cancelled item requires its acceptance criterion disposition"
                )
            result_value = _task_result_value(result, result_values)
            if status == "completed":
                if result_value != "PASS":
                    raise SpecPackageError("completed item needs PASS evidence")
                if re.fullmatch(r"N/A: \S.*|\[[^]\n]+\]\([^()\s]+\)", owner) is None:
                    raise SpecPackageError(
                        "completed item needs a durable owner link or N/A reason"
                    )
            statuses.append(status)
        assigned = {criterion for criterion, *_ in rows}
        if not legacy_terminal_without_review and set(review_by_criterion) != assigned:
            raise SpecPackageError(
                "review evidence criteria must match the Task item criteria"
            )
        if (
            task.status == "completed"
            and not legacy_terminal_without_review
            and any(
                review_by_criterion[criterion] != "accepted" for criterion in assigned
            )
        ):
            raise SpecPackageError("completed Task requires accepted review evidence")
        if key == "item_table_headers" and task.status != _item_status_summary(
            statuses, terminal_statuses
        ):
            raise SpecPackageError(
                f"{task.path} frontmatter does not match its item status summary"
            )


def _legacy_completed_task_pairs(
    spec: SpecDocument,
    plan: SpecDocument | None,
    tasks: tuple[SpecDocument, ...],
    registry: DocumentRegistry,
) -> dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]]:
    """Return only completion pairs admitted by the exact source contract."""

    _validate_task_item_evidence(spec, plan, tasks, registry)
    contract = registry.common.get("spec_completion_evidence")
    if not isinstance(contract, Mapping):
        raise SpecPackageError("completion evidence contract is missing from Registry")
    result_values = frozenset(contract.get("task_result_values", ()))
    completed: dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]] = {}
    for task in tasks:
        if task.status != "completed":
            continue
        reviews = {
            criterion: acceptance
            for criterion, acceptance, _ in _review_rows(task, registry)
        }
        if not reviews:
            completed[task.path] = frozenset()
            continue
        admitted: set[tuple[str, str]] = set()
        for key, raw_rows in _completion_rows(task, contract):
            for criterion, unit, *tail in raw_rows:
                status, result = (
                    (task.status, tail[0]) if key == "table_headers" else tail[:2]
                )
                if (
                    status == "completed"
                    and _task_result_value(result, result_values) == "PASS"
                    and reviews.get(criterion) == "accepted"
                ):
                    admitted.add((criterion, unit))
        completed[task.path] = frozenset(admitted)
    return completed


def _generation_three_completed_task_pairs(
    package: SpecPackage,
    registry: DocumentRegistry,
    admitted_paths: frozenset[pathlib.PurePosixPath],
) -> dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]]:
    """Read exact PASS pairs from source-bound generation-three receipts."""

    contract = registry.common.get("spec_completion_evidence")
    if not isinstance(contract, Mapping):
        raise SpecPackageError("completion evidence contract is missing from Registry")
    completed: dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]] = {}
    for task in package.tasks:
        if task.path not in admitted_paths or task.status != "completed":
            continue
        pairs: set[tuple[str, str]] = set()
        for key, rows in _completion_rows(task, contract):
            if key != "table_headers":
                continue
            for criterion, unit, result, _owner in rows:
                if re.fullmatch(r"PASS(?:: \S.*)?", result) is None:
                    raise SpecPackageError(
                        f"{task.path}: historical completed Task requires PASS evidence"
                    )
                pair = (criterion, unit)
                if pair in pairs:
                    raise SpecPackageError(
                        f"{task.path}: historical evidence duplicates {criterion}/{unit}"
                    )
                pairs.add(pair)
        if not pairs:
            raise SpecPackageError(
                f"{task.path}: historical completed Task requires evidence"
            )
        completed[task.path] = frozenset(pairs)
    return completed


def _validate_completion_evidence(
    spec: SpecDocument,
    plan: SpecDocument | None,
    tasks: tuple[SpecDocument, ...],
    registry: DocumentRegistry,
    *,
    current_contracts: bool = True,
    historical_tasks: frozenset[pathlib.PurePosixPath] = frozenset(),
    historical_completed_pairs: Mapping[
        pathlib.PurePosixPath, frozenset[tuple[str, str]]
    ]
    | None = None,
    source_criteria: frozenset[str] | None = None,
    source_work: frozenset[str] | None = None,
    source_closed_pairs: frozenset[tuple[str, str]] | None = None,
) -> None:
    """Check structural coverage only; reported results are not execution proof."""
    if spec.status != "completed":
        return
    if _corpus(registry.common) == 5:
        if plan is None or plan.status != "completed" or not tasks:
            raise SpecPackageError(
                "completion requires a completed Plan and Task evidence"
            )
        if any(task.status not in {"completed", "cancelled"} for task in tasks):
            raise SpecPackageError(
                "completion requires every remaining Task to be terminal"
            )
        criteria, work, planned_pairs, completed_pairs = _v5_evidence_contract(
            spec,
            plan,
            tasks,
            registry,
            historical_tasks,
            historical_completed_pairs,
        )
        if (
            source_criteria is not None
            and source_work is not None
            and (criteria != source_criteria or work != source_work)
        ):
            raise SpecPackageError(
                "completed migrated package must preserve source criteria and work identities"
            )
        if source_closed_pairs is not None and planned_pairs != source_closed_pairs:
            raise SpecPackageError(
                "completed historical package Plan pairs must match source closure evidence"
            )
        if (
            {criterion for criterion, _ in completed_pairs} != criteria
            or {unit for _, unit in completed_pairs} != work
            or not planned_pairs <= completed_pairs
        ):
            raise SpecPackageError(
                "completion evidence must cover every acceptance criterion and Plan work unit"
            )
        return
    contract = registry.common.get("spec_completion_evidence")
    if not isinstance(contract, Mapping):
        raise SpecPackageError("completion evidence contract is missing from Registry")
    if plan is None or plan.status != "completed" or not tasks:
        raise SpecPackageError("completion requires a completed Plan and Task evidence")

    if any(
        task.status not in registry.lifecycle_terminal_statuses["task"]
        for task in tasks
    ):
        raise SpecPackageError(
            "completion requires every remaining Task to be terminal"
        )

    def section(document: SpecDocument, key: str) -> list[str]:
        return _contract_section(document.body, str(contract[key]))

    criteria = tuple(
        str(number)
        for number in acceptance_criterion_numbers(
            spec.body, str(contract["spec_section"])
        )
    )
    work = re.findall(
        r"^[1-9][0-9]*\. (?:\*\*)?(W[1-9][0-9]*)(?:\*\*)?: \S",
        "\n".join(section(plan, "plan_section")),
        re.M,
    )
    if (
        not criteria
        or len(criteria) != len(set(criteria))
        or not work
        or len(work) != len(set(work))
    ):
        raise SpecPackageError(
            "completion requires unique numbered criteria and Plan work units"
        )
    covered: set[str] = set()
    pairs: set[tuple[str, str]] = set()
    completed_pairs: set[tuple[str, str]] = set()
    for task in tasks:
        reviews = (
            {
                criterion: acceptance
                for criterion, acceptance, _ in _review_rows(task, registry)
            }
            if current_contracts
            else {}
        )
        for key, rows in _completion_rows(task, contract):
            if key == "table_headers" and task.status != "completed":
                raise SpecPackageError("completion receipt Task must be completed")
            for values in rows:
                if key == "table_headers":
                    criterion, unit, result, owner = values
                    row_status = task.status
                else:
                    criterion, unit, row_status, result, owner = values
                if criterion not in criteria or unit not in work:
                    raise SpecPackageError(
                        "completion receipt has an unknown criterion or Plan work unit"
                    )
                if (criterion, unit) in pairs:
                    raise SpecPackageError(
                        "completion receipt duplicates a criterion/work pair"
                    )
                pairs.add((criterion, unit))
                if row_status != "completed":
                    continue
                result_is_pass = (
                    _task_result_value(
                        result,
                        frozenset(contract["task_result_values"]),
                    )
                    == "PASS"
                    if current_contracts
                    else re.fullmatch(r"PASS: \S.*", result) is not None
                )
                if not result_is_pass:
                    raise SpecPackageError(
                        "completion result needs PASS evidence; SKIP does not satisfy acceptance"
                    )
                if re.fullmatch(r"N/A: \S.*|\[[^]\n]+\]\([^()\s]+\)", owner) is None:
                    raise SpecPackageError(
                        "completion needs a durable owner link or N/A reason"
                    )
                if not current_contracts or reviews.get(criterion) == "accepted":
                    completed_pairs.add((criterion, unit))
                    covered.add(criterion)
    if covered != set(criteria) or {unit for _, unit in completed_pairs} != set(work):
        raise SpecPackageError(
            "completion evidence must cover every acceptance criterion and Plan work unit"
        )


def _load_contracts(
    package_descriptor: int,
    package_path: pathlib.Path,
    relative_package: pathlib.PurePosixPath,
    budget: _LoadBudget,
) -> tuple[tuple[pathlib.PurePosixPath, ...], _LoadBudget]:
    descriptor, snapshot = _open_directory_at(
        package_descriptor,
        _CONTRACTS_DIRECTORY,
        "Stage 03 contracts",
    )
    try:
        entries, current = _bounded_directory_names(
            descriptor,
            label="Stage 03 contracts",
            limit=MAX_PACKAGE_CONTRACTS,
            limit_message="Stage 03 package contains too many executable contracts",
            budget=budget,
        )
        contracts: list[pathlib.PurePosixPath] = []
        for name in entries:
            if name not in _CONTRACT_PROFILES:
                raise SpecPackageError(f"unregistered Stage 03 contract path: {name}")
            _, current = _read_regular_utf8_at(
                descriptor,
                name,
                "Stage 03 executable contract",
                current,
            )
            contracts.append(relative_package / _CONTRACTS_DIRECTORY / name)
        _verify_directory_entry(
            package_descriptor,
            _CONTRACTS_DIRECTORY,
            descriptor,
            snapshot,
            "Stage 03 contracts",
        )
        return tuple(contracts), current
    finally:
        os.close(descriptor)


def _load_tasks(
    package_descriptor: int,
    package_path: pathlib.Path,
    relative_package: pathlib.PurePosixPath,
    *,
    package_number: str,
    registry: DocumentRegistry,
    budget: _LoadBudget,
) -> tuple[tuple[SpecDocument, ...], _LoadBudget]:
    descriptor, snapshot = _open_directory_at(
        package_descriptor,
        _TASKS_DIRECTORY,
        "Stage 03 tasks",
    )
    try:
        entries, current = _bounded_directory_names(
            descriptor,
            label="Stage 03 tasks",
            limit=MAX_PACKAGE_TASKS,
            limit_message="Stage 03 package contains too many Task records",
            budget=budget,
        )
        tasks: list[SpecDocument] = []
        seen_numbers: set[str] = set()
        for name in entries:
            match = _TASK_PATH.fullmatch(name)
            if match is None:
                raise SpecPackageError(f"unregistered Stage 03 task path: {name}")
            task_number = match.group("number")
            if task_number in seen_numbers:
                raise SpecPackageError(
                    f"duplicate Task number in Stage 03 package: {task_number}"
                )
            seen_numbers.add(task_number)
            relative = relative_package / _TASKS_DIRECTORY / name
            task, current = _parse_document(
                descriptor,
                name,
                package_path / _TASKS_DIRECTORY / name,
                relative,
                profile_id="task",
                expected_artifact_id=f"SPEC-{package_number}-TSK-{task_number}",
                registry=registry,
                budget=current,
            )
            tasks.append(task)
        _verify_directory_entry(
            package_descriptor,
            _TASKS_DIRECTORY,
            descriptor,
            snapshot,
            "Stage 03 tasks",
        )
        return tuple(tasks), current
    finally:
        os.close(descriptor)


def _load_package(
    stage_descriptor: int,
    package: pathlib.Path,
    match: re.Match[str],
    *,
    registry: DocumentRegistry,
    budget: _LoadBudget,
    completion_evidence: bool,
    current_contracts: bool,
) -> tuple[SpecPackage, _LoadBudget]:
    descriptor, snapshot = _open_directory_at(
        stage_descriptor,
        package.name,
        "Stage 03 package",
    )
    number = match.group("number")
    slug = match.group("slug")
    relative_package = pathlib.PurePosixPath("docs/03.specs", package.name)
    try:
        entries, current = _bounded_directory_names(
            descriptor,
            label="Stage 03 package",
            limit=MAX_PACKAGE_ENTRIES,
            limit_message="Stage 03 package contains too many entries",
            budget=budget,
        )
        allowed = {
            "README.md",
            "spec.md",
            "plan.md",
            _TASKS_DIRECTORY,
            _CONTRACTS_DIRECTORY,
        }
        for name in entries:
            if name in _FORBIDDEN_PACKAGE_ROLES:
                raise SpecPackageError(f"forbidden Stage 03 package role: {name}")
            if name not in allowed:
                raise SpecPackageError(f"unregistered Stage 03 package entry: {name}")
        if "README.md" in entries:
            _, current = _read_regular_utf8_at(
                descriptor,
                "README.md",
                "Stage 03 package README",
                current,
            )
        if "spec.md" not in entries:
            raise SpecPackageError(f"{relative_package} must retain spec.md")
        spec, current = _parse_document(
            descriptor,
            "spec.md",
            package / "spec.md",
            relative_package / "spec.md",
            profile_id="spec",
            expected_artifact_id=f"SPEC-{number}",
            registry=registry,
            budget=current,
        )
        _validate_spec_parents(spec)
        plan: SpecDocument | None = None
        if "plan.md" in entries:
            plan, current = _parse_document(
                descriptor,
                "plan.md",
                package / "plan.md",
                relative_package / "plan.md",
                profile_id="plan",
                expected_artifact_id=f"SPEC-{number}-PLAN-0001",
                registry=registry,
                budget=current,
            )
            _validate_plan_parents(plan, spec.artifact_id)
        tasks: tuple[SpecDocument, ...] = ()
        if _TASKS_DIRECTORY in entries:
            tasks, current = _load_tasks(
                descriptor,
                package,
                relative_package,
                package_number=number,
                registry=registry,
                budget=current,
            )
        task_ids = frozenset(task.artifact_id for task in tasks)
        if len(task_ids) != len(tasks):
            raise SpecPackageError(f"duplicate Task identity in {relative_package}")
        for task in tasks:
            _validate_task_parents(
                task,
                spec_id=spec.artifact_id,
                plan_id=None if plan is None else plan.artifact_id,
                current_contracts=current_contracts,
                task_ids=task_ids,
            )
        if current_contracts:
            _validate_execution_states(spec, plan, tasks, registry)
        evidence: PackageEvidence | None = None
        if completion_evidence:
            task_statuses = {task.artifact_id: task.status for task in tasks}
            for task in tasks:
                if task.status != "cancelled":
                    continue
                generation = int(_corpus(registry.common, 4))
                heading = (
                    _registered_common_section(registry, "spec_section")
                    if generation >= 5
                    else str(
                        registry.common["spec_completion_evidence"]["spec_section"]
                    )
                )
                findings = task_cancellation_findings(
                    task.artifact_id,
                    task.cancellation,
                    frozenset(acceptance_criterion_numbers(spec.body, heading)),
                    task_statuses,
                    generation=generation,
                    references=_document_anchor_references(task.source_text),
                    approval_sources=_document_anchor_sources(task.source_text),
                )
                if findings:
                    raise SpecPackageError(f"{task.path}: {findings[0]}")
            evidence = _validate_task_item_evidence(spec, plan, tasks, registry)
            _validate_completion_evidence(
                spec,
                plan,
                tasks,
                registry,
                current_contracts=current_contracts,
            )
        contracts: tuple[pathlib.PurePosixPath, ...] = ()
        if _CONTRACTS_DIRECTORY in entries:
            contracts, current = _load_contracts(
                descriptor,
                package,
                relative_package,
                current,
            )
        _verify_directory_entry(
            stage_descriptor,
            package.name,
            descriptor,
            snapshot,
            "Stage 03 package",
        )
        return (
            SpecPackage(
                package,
                number,
                slug,
                spec,
                plan,
                tasks,
                contracts,
                evidence,
            ),
            current,
        )
    finally:
        os.close(descriptor)


def _v5_historical_admission(
    stage_root: pathlib.Path,
    packages: Sequence[SpecPackage],
    active_registry: DocumentRegistry,
    _historical_context: HistoricalSpecSnapshotContext | None,
    proof_packages: Sequence[SpecPackage] | None = None,
) -> tuple[
    frozenset[pathlib.PurePosixPath],
    dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]],
    dict[
        str,
        tuple[frozenset[str], frozenset[str], frozenset[tuple[str, str]] | None],
    ],
]:
    """Admit Tasks closed under generations 3 and 4 through the generation 5 proof."""

    proof = _migration_proof(
        packages if proof_packages is None else proof_packages,
        active_registry,
        root=stage_root.parent.parent,
        target_generation=5,
    )
    source_registry = load_registry_document_at_revision(
        proof.source_revision,
        root=stage_root.parent.parent,
    )
    if validate_registry_at_revision(
        proof.source_revision, root=stage_root.parent.parent
    ):
        raise SpecPackageError("generation 5 source Registry is invalid")
    source_common = source_registry.get("common")
    if not isinstance(source_common, Mapping) or _corpus(source_common) != 4:
        raise SpecPackageError(
            "generation 5 migration source must be lifecycle generation 4"
        )
    source_packages = _load_base_spec_packages(
        stage_root.parent.parent,
        base_ref=proof.source_revision,
        context=_historical_context,
    )
    source_contract = load_registry_at_revision(
        proof.source_revision,
        root=stage_root.parent.parent,
    )
    integration = _generation_integration(
        stage_root.parent.parent,
        proof,
        target_generation=5,
    )
    main_packages = _load_base_spec_packages(
        stage_root.parent.parent,
        base_ref=integration.main_revision,
        context=_historical_context,
    )
    integrated_packages = _load_base_spec_packages(
        stage_root.parent.parent,
        base_ref=integration.revision,
        context=_historical_context,
    )
    mainline_historical_tasks = _mainline_historical_terminal_tasks(
        source_packages,
        main_packages,
        integrated_packages,
        packages,
    )
    source_tasks = {
        task.path: task for package in source_packages for task in package.tasks
    }
    historical_tasks = frozenset(
        {
            task.path
            for package in packages
            for task in package.tasks
            if task.status in {"completed", "cancelled"}
            and task.path in source_tasks
            and source_tasks[task.path].status in {"completed", "cancelled"}
            and _same_task_source(source_tasks[task.path], task)
        }
        | set(mainline_historical_tasks)
    )
    historical_completed_pairs: dict[
        pathlib.PurePosixPath, frozenset[tuple[str, str]]
    ] = {}
    source_semantics: dict[
        str,
        tuple[
            frozenset[str],
            frozenset[str],
            frozenset[tuple[str, str]] | None,
        ],
    ] = {}
    source_completion = source_contract.common.get("spec_completion_evidence")
    if not isinstance(source_completion, Mapping):
        raise SpecPackageError("generation 5 source completion contract is missing")
    for source_package in source_packages:
        admitted = _legacy_completed_task_pairs(
            source_package.spec,
            source_package.plan,
            source_package.tasks,
            source_contract,
        )
        historical_completed_pairs.update(
            {
                path: pairs
                for path, pairs in admitted.items()
                if path in historical_tasks
            }
        )
        source_criteria = frozenset(
            str(number)
            for number in acceptance_criterion_numbers(
                source_package.spec.body,
                str(source_completion["spec_section"]),
            )
        )
        source_work = (
            frozenset(
                re.findall(
                    r"^[1-9][0-9]*\. (?:\*\*)?(W[1-9][0-9]*)(?:\*\*)?: \S",
                    "\n".join(
                        _contract_section(
                            source_package.plan.body,
                            str(source_completion["plan_section"]),
                        )
                    ),
                    re.M,
                )
            )
            if source_package.plan is not None
            else frozenset()
        )
        source_closed_pairs = None
        if (
            source_package.spec.status == "completed"
            and source_package.plan is not None
            and source_package.plan.status == "completed"
        ):
            _validate_completion_evidence(
                source_package.spec,
                source_package.plan,
                source_package.tasks,
                source_contract,
                current_contracts=True,
            )
            source_closed_pairs = frozenset(
                pair for pairs in admitted.values() for pair in pairs
            )
        source_semantics[source_package.spec.artifact_id] = (
            source_criteria,
            source_work,
            source_closed_pairs,
        )
    main_contract = load_registry_at_revision(
        integration.main_revision,
        root=stage_root.parent.parent,
    )
    for main_package in main_packages:
        admitted = _generation_three_completed_task_pairs(
            main_package,
            main_contract,
            mainline_historical_tasks,
        )
        historical_completed_pairs.update(admitted)
    return historical_tasks, historical_completed_pairs, source_semantics


def _v6_historical_admission(
    stage_root: pathlib.Path,
    packages: Sequence[SpecPackage],
    active_registry: DocumentRegistry,
    context: HistoricalSpecSnapshotContext | None,
    v5_tasks: frozenset[pathlib.PurePosixPath],
    v5_pairs: Mapping[pathlib.PurePosixPath, frozenset[tuple[str, str]]],
    proof_packages: Sequence[SpecPackage] | None = None,
) -> tuple[
    frozenset[pathlib.PurePosixPath],
    dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]],
]:
    """Keep terminal Tasks unchanged since the generation 6 source as written.

    Such a Task keeps the meaning of the generation that closed it: a
    generation 3 or 4 Task keeps its generation 5 admission, and a generation 5
    Task closes the pairs of its own PASS and accepted Evidence rows.
    """

    root = stage_root.parent.parent
    proof = _migration_proof(
        packages if proof_packages is None else proof_packages,
        active_registry,
        root=root,
        target_generation=6,
    )
    source_packages = _load_base_spec_packages(
        root, base_ref=proof.source_revision, context=context
    )
    source_registry = load_registry_at_revision(proof.source_revision, root=root)
    source_tasks = {
        task.path: task for package in source_packages for task in package.tasks
    }
    terminal = {"completed", "cancelled"}
    historical: set[pathlib.PurePosixPath] = set()
    pairs: dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]] = {}
    for package in packages:
        for task in package.tasks:
            source = source_tasks.get(task.path)
            if (
                task.status not in terminal
                or source is None
                or source.status not in terminal
                or not _same_task_source(source, task)
            ):
                continue
            historical.add(task.path)
            if task.path in v5_tasks:
                pairs[task.path] = v5_pairs.get(task.path, frozenset())
                continue
            admitted: set[tuple[str, str]] = set()
            for row in _v5_evidence_rows(source, source_registry):
                if row[5] == "PASS" and row[7] == "accepted":
                    admitted.update(
                        (criterion, row[2])
                        for criterion in _cell_references(row[1], "Evidence Criteria")
                    )
            pairs[task.path] = frozenset(admitted)
    return frozenset(historical), pairs


def previous_generation_revision(
    root: pathlib.Path,
    generation: int,
    *,
    context: HistoricalSpecSnapshotContext | None = None,
) -> str:
    """Find an actual ancestor Registry, without making a Task an authority."""
    head = "HEAD"
    if context is not None:
        root = root.resolve()
        head = (
            _bounded_git(root, "rev-parse", "--verify", "HEAD^{commit}", byte_limit=256)
            .decode("ascii")
            .strip()
        )
        if _RECOVERY_COMMIT.fullmatch(head) is None:
            raise SpecPackageError("Spec Package HEAD did not resolve to a commit")
        key = (root, head, generation)
        if (revision := context._generation_sources.get(key)) is not None:
            return revision
    for revision in _first_parent_history(root, head):
        raw = load_registry_document_at_revision(revision, root=root)
        common = raw.get("common")
        if isinstance(common, Mapping) and _corpus(common) == generation - 1:
            _validate_source_registry(
                raw, generation, source_revision=revision, root=root
            )
            if context is not None and len(context._generation_sources) < 4:
                context._generation_sources = {
                    **context._generation_sources,
                    key: revision,
                }
            return revision
    raise SpecPackageError("previous Registry generation is unavailable")


# Generation 7 history frozen for a parentless root (A12; the P17 history
# reset). The generation 6 Registry and the Contract Migration sources live
# only in the old history, so a HEAD without a parent reads what the history
# walk proved on main bf52af333 instead: the generation 6 evidence contract,
# each legacy-table Task's table digest, and each historically admitted Task's
# source digest with its admitted (criterion, Work Unit) pairs, and each
# carried reconciliation receipt's digest. A Task whose digest no longer
# matches is refused or loses its admission. Only a history that starts after
# the freeze reads this record (_frozen_history); any other still walks.
_FROZEN_GENERATION = 7
_FROZEN_SOURCE_COMMON: Mapping[str, object] = MappingProxyType(
    {
        "lifecycle_generation": 6,
        "evidence_columns": (
            "Evidence",
            "Criteria",
            "Work Unit",
            "Check",
            "Input",
            "Result",
            "Location",
            "Resolves",
        ),
        "criterion_acceptance_columns": (
            "Criterion",
            "Acceptance",
            "Evidence",
            "Decision",
        ),
        "result_domain": ("NOT_RUN", "PASS", "FAIL", "DEFER", "NOT_APPLICABLE"),
        "task_section": "Evidence",
        "criterion_acceptance_section": "Criterion Acceptance",
    }
)
_FROZEN_LEGACY_TABLES: Mapping[str, str] = MappingProxyType(
    {
        "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0001-runtime-compatibility-and-security.md": "62802966dcc607f62d8dcdb46bc96f37a7d6cda0f7f268891e97f7287dcba4e0",
        "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0007-cln01-material-retirement.md": "992c77dfb7da9e5f9fe31f7db280cb316b1672e49159bf434e7ad536c739bc36",
        "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0010-p02-secret-catalog-and-views.md": "c7f4eb7393837744edf0da82896dd3c07724654e061521a8e4113ef02fb58204",
        "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0011-p03-service-integration-contracts.md": "b6f132a14cab92fa7e285e98c9e7701b9a2d6e88a3f5cc53109e4c0ea83a4283",
        "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0012-p04-airflow-manifest-pipeline.md": "542fadb3a86c11cfbe6788f6486e0b8e476eaa3a0f3e6411f36f025698d48e8a",
        "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0014-p06-openbao-consumer-migration.md": "5a5e6cb7d26243ebb4a40e9a89bf22b7460cdc483b3f5d636b28e38d14efc59c",
        "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0015-p08-operations-document-layout.md": "fc14c449bd7a0c568a330e964b9bb625a3b0ac56b95fd3dac9cb90e17d087a40",
        "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0016-p10-opsflow-acceptance.md": "a8ef907848eda78cb20f8cd0b76a32a5682b830574412bd78deb0ed116eb3304",
        "docs/03.specs/0218-common-controls-and-exceptions/01.tasks/tsk-0001-common-controls-and-exceptions.md": "abb919b104983d6be5b109d13fc018db6fcbb87f26172647dc185a7cdf7175d3",
        "docs/03.specs/0218-common-controls-and-exceptions/01.tasks/tsk-0002-p07-root-resource-optimization.md": "a79d6f24e6e87791659ea59acaeb3ff81190f9b3bb88995af28f2a27a30aaa3b",
    }
)
_FROZEN_HISTORICAL: Mapping[str, tuple[str, tuple[tuple[str, str], ...]]] = (
    MappingProxyType(
        {
            "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0002-external-project-integration.md": (
                "c6ee4352858bdf58fa43a7af1556e7516d48cc95ccf2c903873521752b931a57",
                (),
            ),
            "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0003-backup-and-cross-tier-operations.md": (
                "a508df53dc43c2204c9f4850a4ec9b9e840c7261a445f975c65b30da8629fdcc",
                (),
            ),
            "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0004-secret-layout-and-environment-parity.md": (
                "6420b63fde0a00ba6968e1ba74a9124c10bda89d9c4f0bd2a61154c1b409d166",
                (),
            ),
            "docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0008-llm-wiki-preparation.md": (
                "3b1f914e3ce1240dd398dae254a4b662d758994eecb53c721675664b95174f7f",
                (("13", "W25"),),
            ),
            "docs/03.specs/0212-request-baseline-and-reconciliation/01.tasks/tsk-0001-request-baseline-and-inventory.md": (
                "6dab663bfa7670e13ebd0c10174ea18eb7c9dbb20258b74db8fdff8fb7407a42",
                (
                    ("1", "W1"),
                    ("2", "W2"),
                    ("3", "W3"),
                    ("4", "W3"),
                    ("5", "W4"),
                    ("6", "W5"),
                ),
            ),
            "docs/03.specs/0212-request-baseline-and-reconciliation/01.tasks/tsk-0002-twenty-item-reconciliation.md": (
                "60845a7fc3d9b8c7ed595dcadafa67e186205ab58353d98980f570e4488fbe27",
                (
                    ("1", "W6"),
                    ("2", "W6"),
                    ("3", "W7"),
                    ("7", "W8"),
                ),
            ),
            "docs/03.specs/0212-request-baseline-and-reconciliation/01.tasks/tsk-0003-active-contract-and-exclusions.md": (
                "f0a0600683713ba92db7188efb070bbe8d9f226386a1599736b09c5876863884",
                (
                    ("1", "W9"),
                    ("2", "W10"),
                    ("2", "W11"),
                    ("3", "W10"),
                    ("4", "W11"),
                    ("4", "W12"),
                    ("5", "W12"),
                    ("6", "W10"),
                    ("7", "W10"),
                ),
            ),
            "docs/03.specs/0212-request-baseline-and-reconciliation/01.tasks/tsk-0005-smtp01-request-contract.md": (
                "aaf0e63ebaaf35b410d32d2aefe2ae8f61dff7755abaef6d9fe765e545c07a89",
                (("8", "W13"),),
            ),
        }
    )
)

# Digests of the lifecycle reconciliation receipts the frozen tree carries
# (Task path and every receipt field); see _receipt_digest.
_FROZEN_RECEIPTS = frozenset(
    {
        "3712ddf518f0fd151024d1e49cf2990e8e725da5529c4bfa08d4d8895641d58b",
        "92e60d1914587b000475bcca244c70660424b176e98305fdd64d194ddeaa8e9d",
    }
)


def _source_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _frozen_history(root: pathlib.Path) -> bool:
    """Whether HEAD's history starts after the generation 7 freeze.

    True only for a complete history whose first-parent chain ends at a commit
    with no parent in its own object (no replace ref or graft is honoured) and
    whose Registry already records generation 7 or later: the new root of the
    P17 reset and every commit or merge on top of it. The old history, a
    shallow clone (its boundary only looks parentless) or a cut chain walks
    history instead and fails closed there.
    """

    if (
        _bounded_git(
            root, "rev-parse", "--is-shallow-repository", byte_limit=16
        ).strip()
        != b"false"
    ):
        return False
    chain = (
        _bounded_git(
            root,
            "--no-replace-objects",
            "rev-list",
            "--first-parent",
            f"--max-count={MAX_TOTAL_ENTRIES}",
            "HEAD",
            byte_limit=MAX_TOTAL_ENTRIES * 65,
        )
        .decode("ascii")
        .split()
    )
    if not chain or _RECOVERY_COMMIT.fullmatch(chain[-1]) is None:
        return False
    header = (
        _bounded_git(
            root,
            "--no-replace-objects",
            "cat-file",
            "commit",
            chain[-1],
            byte_limit=65536,
        )
        .split(b"\n\n", 1)[0]
        .splitlines()
    )
    if any(line.startswith(b"parent ") for line in header):
        return False
    try:
        common = load_registry_document_at_revision(chain[-1], root=root).get("common")
    except RegistryError:
        return False
    return isinstance(common, Mapping) and _corpus(common, 0) >= _FROZEN_GENERATION


def _receipt_digest(
    path: pathlib.PurePosixPath, receipt: _LifecycleReconciliation
) -> str:
    return _source_digest(
        json.dumps([path.as_posix(), *map(str, dataclasses.astuple(receipt))])
    )


def _frozen_source_registry(registry: DocumentRegistry) -> DocumentRegistry:
    common = {
        key: value
        for key, value in registry.common.items()
        if key != "package_generations"
    }
    return dataclasses.replace(
        registry, common=MappingProxyType({**common, **_FROZEN_SOURCE_COMMON})
    )


def _frozen_historical_admission(
    packages: Sequence[SpecPackage],
) -> tuple[
    frozenset[pathlib.PurePosixPath],
    dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]],
]:
    admitted: set[pathlib.PurePosixPath] = set()
    pairs: dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]] = {}
    for package in packages:
        for task in package.tasks:
            record = _FROZEN_HISTORICAL.get(task.path.as_posix())
            if (
                record is not None
                and task.status in {"completed", "cancelled"}
                and record[0] == _source_digest(task.source_text)
            ):
                admitted.add(task.path)
                pairs[task.path] = frozenset(record[1])
    return frozenset(admitted), pairs


def _legacy_table_lines(body: str, name: str, joined: bool | None) -> tuple[str, ...]:
    """Read a legacy section's table lines; a moved Task joins every legacy H2.

    ``joined`` is None for the Task itself, and says for its source whether the
    Task moved to the common form, where one H3 holds every legacy H2 that
    maps to it.
    """
    if not joined:
        lines = _contract_section(body, name)
    else:
        target = _common_form_paths()[name][1]
        visible = _completion_visible_lines(body)
        lines = [
            line
            for index, heading in enumerate(visible)
            if heading.startswith("## ")
            and _TASK_LEGACY_TARGETS.get(heading[3:]) == target
            for line in visible[index + 1 : _section_end(visible, index + 1, 2)]
        ]
    return tuple(line for line in lines if line.lstrip().startswith("|"))


def _bind_legacy_task_tables(
    task: SpecDocument,
    source: SpecDocument | None,
    source_registry: DocumentRegistry,
    *,
    frozen: bool = False,
) -> SpecDocument:
    """Admit unchanged table text; prose edits cannot manufacture old decisions.

    ``frozen`` compares the tables with their recorded digest instead of a
    source Task read from history (a parentless root, see _frozen_history).
    """
    old_columns = tuple(source_registry.common["evidence_columns"])
    if not any(
        tuple(cell.strip() for cell in line.strip().strip("|").split("|"))
        == old_columns
        for line in task.body.splitlines()
        if line.lstrip().startswith("|")
    ):
        return task
    sections = tuple(
        str(source_registry.common[key])
        for key in ("task_section", "criterion_acceptance_section")
    )
    current = tuple(_legacy_table_lines(task.body, name, None) for name in sections)
    if (
        not current[0]
        or tuple(cell.strip() for cell in current[0][0].strip().strip("|").split("|"))
        != old_columns
    ):
        return task
    if frozen:
        matches = _FROZEN_LEGACY_TABLES.get(task.path.as_posix()) == _source_digest(
            json.dumps([task.artifact_id, current])
        )
    else:
        moved = tuple(_contract_span(task.body, name)[1] == 3 for name in sections)
        original = (
            tuple(
                _legacy_table_lines(source.body, name, moved[index])
                for index, name in enumerate(sections)
            )
            if source is not None
            else ()
        )
        matches = (
            source is not None
            and source.artifact_id == task.artifact_id
            and current == original
        )
    if not matches:
        raise SpecPackageError(
            f"{task.path}: legacy Evidence and Acceptance tables must match their pre-generation-7 source"
        )
    _v6_evidence_rows(task, source_registry)
    _criterion_acceptance_rows(task, source_registry)
    return dataclasses.replace(task, evidence_registry=source_registry)


def _v7_historical_admission(
    stage_root: pathlib.Path,
    packages: Sequence[SpecPackage],
    registry: DocumentRegistry,
    context: HistoricalSpecSnapshotContext | None,
    historical: frozenset[pathlib.PurePosixPath],
    historical_pairs: Mapping[pathlib.PurePosixPath, frozenset[tuple[str, str]]],
    proof_packages: Sequence[SpecPackage],
) -> tuple[
    frozenset[pathlib.PurePosixPath],
    dict[pathlib.PurePosixPath, frozenset[tuple[str, str]]],
]:
    root = stage_root.parent.parent
    revision = previous_generation_revision(root, 7, context=context)
    # Only a package still in the tree can admit a Task; a deleted one's
    # number is reserved instead, so its historical tables are not re-read.
    # The migration proofs come from the full generation 6 tree instead.
    current_packages = {package.spec.path.parent for package in packages}
    sources = tuple(
        package
        for package in proof_packages
        if package.spec.path.parent in current_packages
    )
    source_registry = load_registry_at_revision(revision, root=root)
    source_historical, source_pairs = _v6_historical_admission(
        stage_root,
        sources,
        source_registry,
        context,
        historical,
        historical_pairs,
        proof_packages,
    )
    candidates = {task.path: task for package in packages for task in package.tasks}
    admitted = set(historical)
    pairs = dict(historical_pairs)
    for package in sources:
        evidence = _v6_evidence_contract(
            package.spec,
            package.plan,
            package.tasks,
            source_registry,
            source_historical,
            source_pairs,
        )
        for task in package.tasks:
            current = candidates.get(task.path)
            if (
                current is None
                or task.status not in {"completed", "cancelled"}
                or not _same_task_source(task, current)
            ):
                continue
            admitted.add(task.path)
            if task.path in source_historical:
                pairs[task.path] = source_pairs.get(task.path, frozenset())
            else:
                pairs[task.path] = frozenset(
                    (criterion, row[2])
                    for row in _v6_evidence_rows(task, source_registry)
                    if row[5] == "PASS"
                    for criterion in _cell_references(row[1], "Evidence Criteria")
                    if evidence.acceptance.get(criterion)
                    in {"accepted", "not-required"}
                )
    return frozenset(admitted), pairs


def _bind_legacy_evidence(
    packages: Sequence[SpecPackage],
    root: pathlib.Path,
    context: HistoricalSpecSnapshotContext | None = None,
    registry: DocumentRegistry | None = None,
) -> tuple[SpecPackage, ...]:
    if registry is not None and _frozen_history(root):
        frozen_registry = _frozen_source_registry(registry)
        return tuple(
            dataclasses.replace(
                package,
                tasks=tuple(
                    _bind_legacy_task_tables(task, None, frozen_registry, frozen=True)
                    for task in package.tasks
                ),
            )
            for package in packages
        )
    revision = previous_generation_revision(root, 7, context=context)
    source_registry = load_registry_at_revision(revision, root=root)
    source_tasks = {
        task.path: task
        for package in _load_base_spec_packages(
            root, base_ref=revision, context=context
        )
        for task in package.tasks
    }
    return tuple(
        dataclasses.replace(
            package,
            tasks=tuple(
                _bind_legacy_task_tables(
                    task, source_tasks.get(task.path), source_registry
                )
                for task in package.tasks
            ),
        )
        for package in packages
    )


def load_spec_packages(
    stage_root: pathlib.Path,
    *,
    registry: DocumentRegistry | None = None,
    _completion_evidence: bool = True,
    _current_contracts: bool = True,
    _historical_context: HistoricalSpecSnapshotContext | None = None,
) -> tuple[SpecPackage, ...]:
    """Load and validate the complete canonical Stage 03 package surface."""

    stage_root = pathlib.Path(stage_root)
    active_registry = load_registry() if registry is None else registry
    _validate_registry_contract(active_registry)
    defer_v5_evidence = (
        _completion_evidence
        and _current_contracts
        and _corpus(active_registry.common) in {5, 6, 7}
    )
    parent_descriptor, descriptor, stage_name, snapshot = _open_directory_path(
        stage_root,
        "Stage 03",
    )
    try:
        try:
            stage04 = os.stat(
                "04.execution",
                dir_fd=parent_descriptor,
                follow_symlinks=False,
            )
        except FileNotFoundError:
            stage04 = None
        except OSError as error:
            raise SpecPackageError(f"cannot inspect Stage 04: {error}") from error
        if stage04 is not None:
            raise SpecPackageError(
                "Stage 04 must not exist after Spec Package convergence"
            )
        entries, budget = _bounded_directory_names(
            descriptor,
            label="Stage 03",
            limit=MAX_SPEC_PACKAGES + 1,
            limit_message="Stage 03 exceeds the package count limit",
            budget=_LoadBudget(),
        )
        packages: list[SpecPackage] = []
        seen_numbers: set[str] = set()
        for name in entries:
            if name == "CLAUDE.md" and "AGENTS.md" not in entries:
                raise SpecPackageError(
                    "Stage 03 CLAUDE.md requires AGENTS.md beside it"
                )
            if name in {"README.md", "AGENTS.md", "CLAUDE.md"}:
                _, budget = _read_regular_utf8_at(
                    descriptor,
                    name,
                    f"Stage 03 {name}",
                    budget,
                )
                continue
            match = _PACKAGE_PATH.fullmatch(name)
            if match is None:
                raise SpecPackageError(
                    f"Stage 03 package path is not canonical: {name}"
                )
            if len(packages) >= MAX_SPEC_PACKAGES:
                raise SpecPackageError("Stage 03 exceeds the package count limit")
            number = match.group("number")
            if number in seen_numbers:
                raise SpecPackageError(
                    f"duplicate Stage 03 package identity: SPEC-{number}"
                )
            seen_numbers.add(number)
            package, budget = _load_package(
                descriptor,
                stage_root / name,
                match,
                registry=active_registry,
                budget=budget,
                completion_evidence=_completion_evidence and not defer_v5_evidence,
                current_contracts=_current_contracts,
            )
            packages.append(package)
        artifact_ids = tuple(package.spec.artifact_id for package in packages)
        if len(artifact_ids) != len(set(artifact_ids)):
            raise SpecPackageError("duplicate Stage 03 Spec identity")
        if defer_v5_evidence:
            # From generation 7 the migration proofs are read from the
            # generation 6 tree, so a proof package may leave the working tree.
            proof_packages: tuple[SpecPackage, ...] | None = None
            frozen = _corpus(
                active_registry.common, 0
            ) >= _FROZEN_GENERATION and _frozen_history(stage_root.parent.parent)
            if _corpus(active_registry.common, 0) >= 7:
                _historical_context = (
                    _historical_context or HistoricalSpecSnapshotContext()
                )
                packages = list(
                    _bind_legacy_evidence(
                        packages,
                        stage_root.parent.parent,
                        _historical_context,
                        active_registry,
                    )
                )
            if frozen:
                historical_tasks, historical_completed_pairs = (
                    _frozen_historical_admission(packages)
                )
                source_semantics = {}
            else:
                if _corpus(active_registry.common, 0) >= 7:
                    proof_packages = _load_base_spec_packages(
                        stage_root.parent.parent,
                        base_ref=previous_generation_revision(
                            stage_root.parent.parent, 7, context=_historical_context
                        ),
                        context=_historical_context,
                    )
                (
                    historical_tasks,
                    historical_completed_pairs,
                    source_semantics,
                ) = _v5_historical_admission(
                    stage_root,
                    packages,
                    active_registry,
                    _historical_context,
                    proof_packages,
                )
                if _corpus(active_registry.common, 0) >= 6:
                    historical_tasks, historical_completed_pairs = (
                        _v6_historical_admission(
                            stage_root,
                            packages,
                            active_registry,
                            _historical_context,
                            historical_tasks,
                            historical_completed_pairs,
                            proof_packages,
                        )
                    )
                    source_semantics = {}
                if _corpus(active_registry.common, 0) >= 7:
                    assert proof_packages is not None
                    historical_tasks, historical_completed_pairs = (
                        _v7_historical_admission(
                            stage_root,
                            packages,
                            active_registry,
                            _historical_context,
                            historical_tasks,
                            historical_completed_pairs,
                            proof_packages,
                        )
                    )
            spec_statuses = {
                package.spec.artifact_id: package.spec.status for package in packages
            }
            plan_statuses = {
                package.plan.artifact_id: package.plan.status
                for package in packages
                if package.plan is not None
            }
            for package in packages:
                if package.spec.status == "cancelled":
                    numbers = acceptance_criterion_numbers(
                        package.spec.body,
                        _registered_common_section(active_registry, "spec_section"),
                    )
                    if len(numbers) != len(set(numbers)):
                        raise SpecPackageError(
                            f"{package.spec.path}: cancellation criteria must be unique"
                        )
                    findings = _v5_cancellation_findings(
                        package.spec, frozenset(numbers), spec_statuses
                    )
                    if findings:
                        raise SpecPackageError(f"{package.spec.path}: {findings[0]}")
                if package.plan is not None and package.plan.status == "cancelled":
                    spec_criteria = frozenset(
                        str(number)
                        for number in acceptance_criterion_numbers(
                            package.spec.body,
                            _registered_common_section(active_registry, "spec_section"),
                        )
                    )
                    raw_plan_criteria = tuple(
                        criterion
                        for row in _v5_plan_rows(package.plan, active_registry)
                        for criterion in _cell_references(row[1], "Plan Criteria")
                    )
                    if any(
                        criterion not in spec_criteria
                        for criterion in raw_plan_criteria
                    ):
                        raise SpecPackageError(
                            f"{package.plan.path}: Plan row references an unknown criterion"
                        )
                    plan_criteria = frozenset(map(int, raw_plan_criteria))
                    findings = _v5_cancellation_findings(
                        package.plan, plan_criteria, plan_statuses
                    )
                    if findings:
                        raise SpecPackageError(f"{package.plan.path}: {findings[0]}")
                task_statuses = {
                    task.artifact_id: task.status for task in package.tasks
                }
                cancelled = tuple(
                    task
                    for task in package.tasks
                    if task.status == "cancelled" and task.path not in historical_tasks
                )
                if cancelled:
                    criteria = frozenset(
                        acceptance_criterion_numbers(
                            package.spec.body,
                            _registered_common_section(active_registry, "spec_section"),
                        )
                    )
                for task in cancelled:
                    findings = task_cancellation_findings(
                        task.artifact_id,
                        task.cancellation,
                        criteria,
                        task_statuses,
                        generation=5,
                        references=_document_anchor_references(task.source_text),
                        approval_sources=_document_anchor_sources(task.source_text),
                    )
                    if findings:
                        raise SpecPackageError(f"{task.path}: {findings[0]}")
                evidence = _validate_task_item_evidence(
                    package.spec,
                    package.plan,
                    package.tasks,
                    active_registry,
                    historical_tasks,
                    historical_completed_pairs,
                )
                if evidence is not None:
                    packages[packages.index(package)] = dataclasses.replace(
                        package, evidence=evidence
                    )
                source_semantic = source_semantics.get(package.spec.artifact_id)
                _validate_completion_evidence(
                    package.spec,
                    package.plan,
                    package.tasks,
                    active_registry,
                    historical_tasks=historical_tasks,
                    historical_completed_pairs=historical_completed_pairs,
                    source_criteria=(
                        source_semantic[0] if source_semantic is not None else None
                    ),
                    source_work=(
                        source_semantic[1] if source_semantic is not None else None
                    ),
                    source_closed_pairs=(
                        source_semantic[2] if source_semantic is not None else None
                    ),
                )
        _verify_directory_entry(
            parent_descriptor,
            stage_name,
            descriptor,
            snapshot,
            "Stage 03",
        )
        return tuple(packages)
    finally:
        os.close(descriptor)
        os.close(parent_descriptor)


def _documents(
    packages: Sequence[SpecPackage],
) -> dict[pathlib.PurePosixPath, SpecDocument]:
    result: dict[pathlib.PurePosixPath, SpecDocument] = {}
    for package in packages:
        members = [package.spec, *package.tasks]
        if package.plan is not None:
            members.append(package.plan)
        for member in members:
            if member.path in result:
                raise SpecPackageError(
                    f"duplicate Spec Package member path: {member.path}"
                )
            result[member.path] = member
    return result


def _with_missing_historical_tasks(
    primary: Sequence[SpecPackage],
    fallback: Sequence[SpecPackage],
    admitted_paths: frozenset[pathlib.PurePosixPath],
) -> tuple[SpecPackage, ...]:
    """Add only Git-bound Task paths absent from the generation snapshot."""

    fallback_by_name = {package.spec.path.parts[2]: package for package in fallback}
    merged: list[SpecPackage] = []
    for package in primary:
        name = package.spec.path.parts[2]
        supplement = fallback_by_name.get(name)
        existing = {task.path for task in package.tasks}
        additional = (
            tuple(
                task
                for task in supplement.tasks
                if task.path in admitted_paths and task.path not in existing
            )
            if supplement is not None
            else ()
        )
        tasks = tuple(
            sorted(
                (*package.tasks, *additional),
                key=lambda task: task.path.as_posix(),
            )
        )
        merged.append(dataclasses.replace(package, tasks=tasks))
    return tuple(merged)


def disposition_entry_statuses(
    profile_id: str, registry: DocumentRegistry | None = None
) -> frozenset[str]:
    """Read disposition states separately from lifecycle terminal states."""
    active = registry if registry is not None else load_registry()
    contract = active.common.get("archive_retention", {})
    statuses = contract.get("disposition_entry_statuses", {}).get(profile_id)
    if not isinstance(statuses, (list, tuple)) or not all(
        isinstance(status, str) for status in statuses
    ):
        raise SpecPackageError(f"disposition entry statuses missing for {profile_id}")
    return frozenset(statuses)


def validate_spec_package_lifecycle(
    previous: Sequence[SpecPackage],
    current: Sequence[SpecPackage],
    *,
    retired_paths: frozenset[pathlib.PurePosixPath] = frozenset(),
    registry: DocumentRegistry | None = None,
) -> tuple[SpecPackageFinding, ...]:
    """Enforce the canonical retention contract on Spec Package removals.

    A retained package keeps its non-terminal members. A package that leaves
    Stage 03 is legitimate only when its Spec number is in the Registry
    `reserved_history` (`retired_paths`); Stage 98 holds no records, so no
    archive copy can stand in for that.
    """

    active_registry = registry if registry is not None else load_registry()
    previous_documents = _documents(previous)
    current_documents = _documents(current)
    retained_packages = frozenset(package.spec.path.parts[2] for package in current)
    findings: list[SpecPackageFinding] = []
    retired_packages: dict[str, SpecPackage] = {}
    for package in previous:
        if package.spec.path.parts[2] in retained_packages:
            continue
        retired_packages[package.spec.path.parts[2]] = package
    for path, document in sorted(previous_documents.items()):
        if path in current_documents or path.parts[2] not in retained_packages:
            continue
        if document.status not in disposition_entry_statuses(
            document.profile_id, active_registry
        ):
            findings.append(
                SpecPackageFinding(
                    "execution-evidence-deletion-forbidden",
                    path.as_posix(),
                    "a retained package keeps non-terminal Spec Package members",
                )
            )
    for name, package in sorted(retired_packages.items()):
        if package.spec.path not in retired_paths:
            findings.append(
                SpecPackageFinding(
                    "package-retirement-unrecorded",
                    f"docs/03.specs/{name}",
                    "retirement requires the Spec number in the Registry reserved_history",
                )
            )
    return tuple(findings)


def _bounded_git(
    root: pathlib.Path,
    *arguments: str,
    byte_limit: int,
) -> bytes:
    if type(byte_limit) is not int or byte_limit < 0:
        raise SpecPackageError("Spec Package Git snapshot byte budget is invalid")
    process: subprocess.Popen[bytes] | None = None
    selector = selectors.DefaultSelector()
    streams: list[object] = []

    def reap() -> None:
        if process is None or process.poll() is not None:
            return
        process.kill()
        try:
            process.wait(timeout=GIT_REAP_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired as error:
            raise SpecPackageError(
                "cannot reap Spec Package Git snapshot process"
            ) from error

    try:
        process = subprocess.Popen(
            ["git", *arguments],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )
        if process.stdout is None or process.stderr is None:
            raise SpecPackageError("cannot open Spec Package Git snapshot streams")
        streams = [process.stdout, process.stderr]
        for stream in streams:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, stream is process.stdout)

        deadline = time.monotonic() + GIT_COMMAND_TIMEOUT_SECONDS
        total = 0
        stdout_chunks: list[bytes] = []
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise SpecPackageError(
                    "Spec Package Git snapshot exceeded its deadline"
                )
            events = selector.select(remaining)
            if not events:
                if time.monotonic() >= deadline:
                    raise SpecPackageError(
                        "Spec Package Git snapshot exceeded its deadline"
                    )
                continue
            for key, _ in events:
                try:
                    chunk = os.read(
                        key.fd,
                        min(GIT_STREAM_CHUNK_BYTES, byte_limit + 1 - total),
                    )
                except BlockingIOError:
                    continue
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                total += len(chunk)
                if total > byte_limit:
                    raise SpecPackageError(
                        "Spec Package Git snapshot exceeds the byte budget"
                    )
                if key.data:
                    stdout_chunks.append(chunk)

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise SpecPackageError("Spec Package Git snapshot exceeded its deadline")
        try:
            return_code = process.wait(timeout=remaining)
        except subprocess.TimeoutExpired as error:
            raise SpecPackageError(
                "Spec Package Git snapshot exceeded its deadline"
            ) from error
        if return_code != 0:
            raise SpecPackageError("cannot read Spec Package Git snapshot")
        return b"".join(stdout_chunks)
    except SpecPackageError:
        reap()
        raise
    except OSError as error:
        reap()
        raise SpecPackageError(
            f"cannot read Spec Package Git snapshot: {error}"
        ) from error
    finally:
        selector.close()
        for stream in streams:
            stream.close()


def _safe_repository_path(value: str) -> bool:
    path = pathlib.PurePosixPath(value)
    return (
        bool(value)
        and not value.startswith("-")
        and not path.is_absolute()
        and all(
            part not in {"", ".", ".."}
            and not part.startswith("-")
            and "\\" not in part
            and not any(
                ord(character) < 32 or ord(character) == 127 for character in part
            )
            for part in path.parts
        )
        and path.as_posix() == value
    )


def _snapshot_document(
    path: pathlib.PurePosixPath,
    text: str,
    *,
    registry: DocumentRegistry | None = None,
) -> SpecDocument | None:
    package_match = (
        _PACKAGE_PATH.fullmatch(path.parts[2]) if len(path.parts) >= 4 else None
    )
    if path.parts[:2] != ("docs", "03.specs") or package_match is None:
        return None
    number = package_match.group("number")
    profile_id: str
    artifact_id: str
    if len(path.parts) == 4 and path.name == "spec.md":
        profile_id = "spec"
        artifact_id = f"SPEC-{number}"
    elif len(path.parts) == 4 and path.name == "plan.md":
        profile_id = "plan"
        artifact_id = f"SPEC-{number}-PLAN-0001"
    elif len(path.parts) == 5 and path.parts[3] in _SNAPSHOT_TASK_DIRECTORIES:
        match = _TASK_PATH.fullmatch(path.name)
        if match is None:
            raise SpecPackageError(f"base Task path is not canonical: {path}")
        profile_id = "task"
        artifact_id = f"SPEC-{number}-TSK-{match.group('number')}"
    else:
        return None
    try:
        record = frontmatter_record_from_text(pathlib.Path(path.as_posix()), text)
    except FrontmatterError as error:
        raise SpecPackageError(
            f"cannot parse base Spec Package member: {path}"
        ) from error
    status = record.metadata.get("status")
    items: tuple[tuple[str, ...], ...] = ()
    if (
        profile_id == "task"
        and registry is not None
        and _corpus(registry.common, 0) >= 6
    ):
        items = _execution_item_rows(record.body, registry, path)
        if items:
            _validate_registry_contract(registry)
            if "status" in record.metadata:
                raise SpecPackageError(
                    f"{path} multi-item Task must not declare a frontmatter status"
                )
            status = _item_status_summary(
                [row[4] for row in items],
                frozenset(registry.lifecycle_terminal_statuses["task"]),
            )
    parents = record.metadata.get("parent_ids")
    if (
        record.metadata.get("artifact_id") != artifact_id
        or not isinstance(status, str)
        or not isinstance(parents, tuple)
    ):
        raise SpecPackageError(f"base Spec Package metadata is malformed: {path}")
    parent_ids = tuple(parent for parent in parents if isinstance(parent, str))
    if len(parent_ids) != len(parents):
        raise SpecPackageError(f"base Spec Package parents are malformed: {path}")
    if profile_id == "task" and path.parts[3] != _TASKS_DIRECTORY:
        # A pre-SPEC-0212-TSK-0096 snapshot keeps the Task under `tasks/`; it is
        # compared with the same Task at its current numbered path.
        path = pathlib.PurePosixPath(*path.parts[:3], _TASKS_DIRECTORY, *path.parts[4:])
    return SpecDocument(
        path,
        profile_id,
        artifact_id,
        status,
        parent_ids,
        body=record.body,
        cancellation=record.metadata.get("cancellation"),
        source_text=text,
        items=items,
    )


def _load_base_spec_packages(
    root: pathlib.Path,
    *,
    base_ref: str,
    context: HistoricalSpecSnapshotContext | None = None,
) -> tuple[SpecPackage, ...]:
    commit = (
        _bounded_git(
            root,
            "rev-parse",
            "--verify",
            f"{base_ref}^{{commit}}",
            byte_limit=256,
        )
        .decode("ascii")
        .strip()
    )
    if _RECOVERY_COMMIT.fullmatch(commit) is None:
        raise SpecPackageError("Spec Package base ref did not resolve to a commit")
    snapshot = context.lookup(root, commit) if context is not None else None
    tree = (
        snapshot.tree
        if snapshot is not None
        else _bounded_git(
            root,
            "ls-tree",
            "-r",
            "-z",
            commit,
            "--",
            "docs/03.specs",
            "docs/04.execution",
            byte_limit=4 * 1024 * 1024,
        )
    )
    documents: dict[pathlib.PurePosixPath, SpecDocument] = {}
    blobs = dict(snapshot.blobs) if snapshot is not None else {}
    total_bytes = 0
    snapshot_registry: DocumentRegistry | None = None
    for raw in tree.split(b"\0"):
        if not raw:
            continue
        try:
            metadata, raw_path = raw.split(b"\t", 1)
            mode = metadata.split(b" ", 1)[0]
            source = raw_path.decode("utf-8")
        except (ValueError, UnicodeDecodeError) as error:
            raise SpecPackageError("Spec Package base tree is malformed") from error
        path = pathlib.PurePosixPath(source)
        if not (
            len(path.parts) >= 4
            and path.parts[:2] == ("docs", "03.specs")
            and _PACKAGE_PATH.fullmatch(path.parts[2]) is not None
            and (
                path.name in {"spec.md", "plan.md"}
                or (
                    len(path.parts) == 5 and path.parts[3] in _SNAPSHOT_TASK_DIRECTORIES
                )
            )
        ):
            continue
        if mode not in {b"100644", b"100755"}:
            raise SpecPackageError(
                f"base Spec Package member is not a regular blob: {source}"
            )
        payload = (
            blobs[source]
            if snapshot is not None
            else _bounded_git(
                root,
                "show",
                f"{commit}:{source}",
                byte_limit=MAX_SPEC_FILE_BYTES,
            )
        )
        if len(payload) > MAX_SPEC_FILE_BYTES:
            raise SpecPackageError(
                f"base Spec Package member exceeds the byte limit: {source}"
            )
        if snapshot is None and context is not None:
            blobs = {**blobs, source: payload}
        total_bytes += len(payload)
        if total_bytes > MAX_TOTAL_FILE_BYTES:
            raise SpecPackageError("base Spec Package snapshot exceeds aggregate bytes")
        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError as error:
            raise SpecPackageError(
                f"base Spec Package member is not UTF-8: {source}"
            ) from error
        if _has_execution_items(text):
            snapshot_registry = snapshot_registry or load_registry_at_revision(
                commit, root=root
            )
        document = _snapshot_document(path, text, registry=snapshot_registry)
        if document is not None:
            if path in documents:
                raise SpecPackageError(f"duplicate base Spec Package member: {path}")
            documents[path] = document
        if len(documents) > MAX_TOTAL_ENTRIES:
            raise SpecPackageError(
                "base Spec Package snapshot exceeds aggregate entries"
            )
    grouped: dict[str, list[SpecDocument]] = {}
    for document in documents.values():
        grouped.setdefault(document.path.parts[2], []).append(document)
    packages: list[SpecPackage] = []
    for package_name, members in sorted(grouped.items()):
        match = _PACKAGE_PATH.fullmatch(package_name)
        assert match is not None
        specs = [member for member in members if member.profile_id == "spec"]
        plans = [member for member in members if member.profile_id == "plan"]
        tasks = tuple(
            sorted(
                (member for member in members if member.profile_id == "task"),
                key=lambda member: member.path.as_posix(),
            )
        )
        if len(specs) != 1 or len(plans) > 1:
            raise SpecPackageError(
                f"base Spec Package ownership is incomplete: {package_name}"
            )
        packages.append(
            SpecPackage(
                root / "docs/03.specs" / package_name,
                match.group("number"),
                match.group("slug"),
                specs[0],
                plans[0] if plans else None,
                tasks,
                (),
            )
        )
    if context is not None and snapshot is None:
        context.remember(
            _HistoricalSpecSnapshot(root.resolve(), commit, tree, tuple(blobs.items()))
        )
    return tuple(packages)


def _heading_anchor(heading: str) -> str:
    normalized = re.sub(r"[^a-z0-9 -]", "", heading.lower()).strip()
    return re.sub(r"-+", "-", re.sub(r"[ ]+", "-", normalized))


def _migration_proof(
    current: Sequence[SpecPackage],
    registry: DocumentRegistry,
    *,
    root: pathlib.Path | None = None,
    target_generation: int | None = None,
) -> _MigrationProof:
    events_contract = registry.common.get("task_lifecycle_events")
    migration = (
        events_contract.get("migration")
        if isinstance(events_contract, Mapping)
        else None
    )
    section_name = (
        events_contract.get("section") if isinstance(events_contract, Mapping) else None
    )
    if not isinstance(migration, Mapping) or not isinstance(section_name, str):
        raise SpecPackageError("lifecycle generation migration contract is missing")
    subsection = migration.get("subsection")
    raw_headers = migration.get("table_headers")
    if (
        not isinstance(subsection, str)
        or not isinstance(raw_headers, (list, tuple))
        or len(raw_headers) != 3
        or not all(isinstance(header, str) and header for header in raw_headers)
    ):
        raise SpecPackageError("lifecycle generation migration contract is malformed")
    proofs: list[_MigrationProof] = []
    for package in current:
        for task in package.tasks:
            section, level = _contract_span(task.body, section_name)
            _, blocks = _child_blocks(section, level, subsection)
            if not blocks:
                continue
            if len(blocks) != 1:
                raise SpecPackageError("Contract Migration subsection must occur once")
            rows = _registered_table_rows(blocks[0], tuple(raw_headers))
            if len(rows) != 1:
                raise SpecPackageError(
                    "Contract Migration requires exactly one proof row"
                )
            date, revision, evidence = rows[0]
            try:
                datetime.date.fromisoformat(date)
            except ValueError as error:
                raise SpecPackageError("Contract Migration date is invalid") from error
            if _RECOVERY_COMMIT.fullmatch(revision) is None:
                raise SpecPackageError(
                    "Contract Migration source revision must be a full object ID"
                )
            evidence_match = re.fullmatch(
                r"#(?P<anchor>[a-z0-9][a-z0-9-]*): \S.*", evidence
            )
            if evidence_match is None:
                raise SpecPackageError(
                    "Contract Migration evidence must name one same-Task anchor"
                )
            anchor = evidence_match.group("anchor")
            visible = _completion_visible_lines(task.body)
            anchor_count = sum(
                line == f'<a id="{anchor}"></a>'
                or (
                    (match := re.fullmatch(r"#{1,6} +(.+?) *#*", line)) is not None
                    and _heading_anchor(match.group(1)) == anchor
                )
                for line in visible
            )
            if anchor == _heading_anchor(subsection) or anchor_count != 1:
                raise SpecPackageError(
                    "Contract Migration evidence must name one unique same-Task anchor"
                )
            proofs.append(_MigrationProof(revision, task.path))
    if root is not None and target_generation is not None:
        expected_source_generation = (
            target_generation - 1 if target_generation > 4 else None
        )
        matching: list[_MigrationProof] = []
        for proof in proofs:
            raw = load_registry_document_at_revision(proof.source_revision, root=root)
            common = raw.get("common")
            source_generation = _corpus(common) if isinstance(common, Mapping) else None
            if source_generation == expected_source_generation:
                matching.append(proof)
        proofs = matching
    if len(proofs) != 1:
        raise SpecPackageError("lifecycle generation migration requires one proof")
    return proofs[0]


def resolve_contract_migration_source(
    root: pathlib.Path,
    current: Sequence[SpecPackage],
    registry: DocumentRegistry,
    *,
    target_generation: int = 5,
) -> str:
    """Resolve proven historical type provenance without changing lifecycle baselines."""

    if target_generation != 5 or _corpus(registry.common) not in {
        5,
        6,
        7,
    }:
        raise SpecPackageError("historical type source requires lifecycle generation 5")
    try:
        proof = _migration_proof(
            current, registry, root=root, target_generation=target_generation
        )
        source_registry = load_registry_document_at_revision(
            proof.source_revision, root=root
        )
        _validate_source_registry(
            source_registry,
            target_generation,
            source_revision=proof.source_revision,
            root=root,
        )
    except RegistryError as error:
        raise SpecPackageError(str(error)) from error
    ancestor = (
        _bounded_git(root, "merge-base", proof.source_revision, "HEAD", byte_limit=256)
        .decode("ascii")
        .strip()
    )
    if ancestor != proof.source_revision:
        raise SpecPackageError(
            "Contract Migration source revision is not a current ancestor"
        )
    _generation_integration(root, proof, target_generation=target_generation)
    return proof.source_revision


def _generation_integration(
    root: pathlib.Path,
    proof: _MigrationProof,
    *,
    target_generation: int,
) -> _GenerationIntegration:
    """Find the one first-parent merge that admitted the typed migration.

    The migration Task binds the generation-4 source, while a local integration
    can also bring a terminal generation-3 Task from main.  The merge is usable
    only when its non-main parent descends from that exact source and its tree
    contains the target Registry generation.  This avoids treating an
    arbitrary current revision as a historical source.
    """

    raw_revisions = _bounded_git(
        root,
        "rev-list",
        "--first-parent",
        "--merges",
        f"--max-count={MAX_TOTAL_ENTRIES}",
        "HEAD",
        byte_limit=MAX_TOTAL_ENTRIES * 41,
    )
    revisions = tuple(raw_revisions.decode("ascii").splitlines())
    if len(revisions) > MAX_TOTAL_ENTRIES or any(
        _RECOVERY_COMMIT.fullmatch(revision) is None for revision in revisions
    ):
        raise SpecPackageError("generation integration history is malformed")
    matches: list[_GenerationIntegration] = []
    for revision in revisions:
        parent_line = (
            _bounded_git(
                root,
                "rev-list",
                "--parents",
                "-n",
                "1",
                revision,
                byte_limit=256,
            )
            .decode("ascii")
            .strip()
            .split()
        )
        if len(parent_line) != 3 or parent_line[0] != revision:
            continue
        main_parent, migration_parent = parent_line[1:]
        try:
            current_registry = load_registry_document_at_revision(revision, root=root)
        except RegistryError:
            continue
        current_common = current_registry.get("common")
        if (
            not isinstance(current_common, Mapping)
            or _corpus(current_common) != target_generation
        ):
            continue
        try:
            main_registry = load_registry_document_at_revision(main_parent, root=root)
        except RegistryError:
            continue
        main_common = main_registry.get("common")
        if (
            isinstance(main_common, Mapping)
            and _corpus(main_common) == target_generation
        ):
            continue
        ancestor = (
            _bounded_git(
                root,
                "merge-base",
                proof.source_revision,
                migration_parent,
                byte_limit=256,
            )
            .decode("ascii")
            .strip()
        )
        if ancestor == proof.source_revision:
            matches.append(_GenerationIntegration(revision, main_parent))
    if len(matches) != 1:
        raise SpecPackageError(
            "lifecycle generation migration requires one main integration"
        )
    return matches[0]


def _validate_source_registry(
    raw: Mapping[str, object],
    target_generation: int = 4,
    *,
    source_revision: str | None = None,
    root: pathlib.Path = pathlib.Path("."),
) -> None:
    findings = (
        validate_registry_at_revision(source_revision, root=root)
        if source_revision is not None
        else validate_registry(raw)
    )
    if findings:
        raise SpecPackageError("migration source Registry is invalid")
    common = raw.get("common")
    if not isinstance(common, Mapping):
        raise SpecPackageError("migration source Registry common contract is missing")
    if target_generation in {5, 6, 7}:
        if _corpus(common) != target_generation - 1:
            raise SpecPackageError(
                f"generation {target_generation} migration source must be "
                f"lifecycle generation {target_generation - 1}"
            )
        return
    if "lifecycle_generation" in common:
        raise SpecPackageError(
            "migration source must be the original lifecycle generation"
        )
    expected_lifecycles = {
        "spec": (
            "draft",
            "review",
            "approved",
            "active",
            "completed",
            "cancelled",
            "superseded",
        ),
        "plan": ("draft", "approved", "active", "completed", "cancelled"),
        "task": ("draft", "ready", "in-progress", "blocked", "completed", "cancelled"),
    }
    lifecycles = raw.get("lifecycles")
    if not isinstance(lifecycles, Mapping):
        raise SpecPackageError("migration source lifecycle contracts are missing")
    for name, expected in expected_lifecycles.items():
        contract = lifecycles.get(name)
        if (
            not isinstance(contract, Mapping)
            or tuple(contract.get("statuses", ())) != expected
        ):
            raise SpecPackageError(
                f"migration source {name} lifecycle is not canonical"
            )
    profiles = raw.get("profiles")
    by_id = (
        {
            profile.get("id"): profile
            for profile in profiles
            if isinstance(profile, Mapping)
        }
        if isinstance(profiles, list)
        else {}
    )
    expected_parents = {"plan": ("spec",), "task": ("spec", "plan", "task")}
    for profile_id, expected in expected_parents.items():
        traceability = by_id.get(profile_id, {}).get("traceability")
        if (
            not isinstance(traceability, Mapping)
            or tuple(traceability.get("allowed_parent_profiles", ())) != expected
            or "parent_count" in traceability
        ):
            raise SpecPackageError(
                f"migration source {profile_id} traceability is not canonical"
            )


def _registered_normalizations(
    registry: DocumentRegistry,
) -> frozenset[tuple[str, str, str]]:
    events = registry.common.get("task_lifecycle_events")
    migration = events.get("migration") if isinstance(events, Mapping) else None
    entries = (
        migration.get("normalizations", ()) if isinstance(migration, Mapping) else ()
    )
    return frozenset(
        (
            str(entry.get("lifecycle_id")),
            str(entry.get("from_status")),
            str(entry.get("to_status")),
        )
        for entry in entries
        if isinstance(entry, Mapping)
    )


def _generation_normalizations(
    source: Sequence[SpecPackage],
    current: Sequence[SpecPackage],
    registry: DocumentRegistry,
) -> frozenset[tuple[str, str, str]]:
    source_documents = _documents(source)
    current_documents = _documents(current)
    source_tasks = {
        path: document
        for path, document in source_documents.items()
        if document.profile_id == "task"
    }
    appended_by_artifact: dict[str, list[_LifecycleEvent]] = {}
    for task in (
        document
        for document in current_documents.values()
        if document.profile_id == "task"
    ):
        before = source_tasks.get(task.path)
        current_rows = _lifecycle_event_rows(task, registry)
        source_rows = _lifecycle_event_rows(before, registry) if before else ()
        if current_rows[: len(source_rows)] != source_rows:
            raise SpecPackageError(
                "existing lifecycle event rows must remain an exact prefix"
            )
        for event in current_rows[len(source_rows) :]:
            appended_by_artifact.setdefault(event.artifact_id, []).append(event)
    normalizations: set[tuple[str, str, str]] = set()
    registered = _registered_normalizations(registry)
    for path, document in current_documents.items():
        before = source_documents.get(path)
        if before is None or before.status == document.status:
            continue
        if document.profile_id not in {"spec", "plan"}:
            continue
        if _corpus(registry.common, 0) >= 6:
            if (document.profile_id, before.status, document.status) not in registered:
                raise SpecPackageError(
                    f"unsupported lifecycle generation normalization: {path}"
                )
            normalizations.add((path.as_posix(), before.status, document.status))
            continue
        events = appended_by_artifact.get(document.artifact_id, ())
        if events and events[0].source == before.status:
            continue
        if before.status != "active":
            raise SpecPackageError(
                f"unsupported lifecycle generation normalization: {path}"
            )
        target = document.status
        if target not in {"approved", "in-progress", "blocked"}:
            target = events[0].source if events else ""
            if target not in {"approved", "in-progress", "blocked"}:
                raise SpecPackageError(
                    f"unsupported lifecycle generation normalization: {path}"
                )
        normalizations.add((path.as_posix(), before.status, target))
    return frozenset(normalizations)


def _validate_terminal_task_migration(
    source: Sequence[SpecPackage], current: Sequence[SpecPackage]
) -> None:
    current_documents = _documents(current)
    current_packages = {package.spec.path.parts[2] for package in current}
    for path, before in _documents(source).items():
        if before.profile_id != "task" or before.status not in {
            "completed",
            "cancelled",
        }:
            continue
        task = current_documents.get(path)
        if task is None:
            if path.parts[2] not in current_packages:
                continue
            raise SpecPackageError(
                f"terminal Task removed during contract migration: {path}"
            )
        if not _terminal_task_migration_matches(before, task):
            raise SpecPackageError(f"terminal Task body or identity changed: {path}")


_TASK_FIXED = (
    "None: nothing was recorded here before this Task moved to the common form."
)


# COMMON-DOC-FORM-1 for a Task: each registered H2 and its H3s, in order.
@functools.lru_cache(maxsize=1)
def _task_common_form() -> Mapping[str, tuple[str, ...]]:
    task = registry_module.load_registry().profiles["task"]
    subsections = task["required_subsections"]
    return MappingProxyType(
        {
            str(name): tuple(subsections[name])  # type: ignore[index]
            for name in task["required_sections"]  # type: ignore[union-attr]
        }
    )


# The common-form H3 that carries each legacy H2. A legacy H2 outside this
# table cannot be placed, so its Task stays byte-strict.
_TASK_LEGACY_TARGETS = {
    "Overview": "Objective and Parent",
    "Objective": "Objective and Parent",
    "Related Documents": "Objective and Parent",
    "Inputs and Authorization": "Inputs and Authority",
    "Inputs": "Inputs and Authority",
    "Work Log": "Work Performed",
    "Commit Ledger": "Work Performed",
    "Blocked and Deferred": "Blockers and Decisions",
    "Rulings": "Blockers and Decisions",
    "Evidence": "Results",
    "Verification Evidence": "Results",
    "Review Evidence": "Results",
    "Criterion Acceptance": "Criterion Decisions",
    "Review and Completion": "Remaining Conditions",
    "Deferred Items": "Remaining Conditions",
    "Handoff": "Next Owner",
}


_BLANK = ("blank",)


def _blank_between_lines(items: list[tuple]) -> list[tuple]:
    """Keep one blank only between two content lines; drop it at every edge."""
    kept: list[tuple] = []
    pending = False
    for item in items:
        if item == _BLANK:
            pending = True
            continue
        if pending and item[0] == "line" and kept and kept[-1][0] == "line":
            kept.append(_BLANK)
        pending = False
        kept.append(item)
    return kept


def _task_items(body: str, legacy: bool) -> dict[str, list[tuple]] | None:
    """Read a Task body as its ordered content per common-form H3 target.

    Legacy: every H2 names a target through ``_TASK_LEGACY_TARGETS`` and
    leaves an ``anchor`` item at its position, and a repeated target joins in
    document order. Common: every registered H2 and H3 must appear once, in
    order. A deeper heading is kept with its level, which a move changes by
    exactly one (a legacy H6 cannot move). Every other line is content
    verbatim, fenced and commented text included, and one blank counts only
    between two content lines. A common target holding only the fixed sentence
    is empty. None means the body cannot be read, so the caller falls back to
    byte equality.
    """
    if re.search(r"[\r\x0b\x0c\x1c-\x1e\x85\u2028\u2029]", body):
        return None
    children = {
        child: parent
        for parent, group in _task_common_form().items()
        for child in group
    }
    expected = [
        name
        for parent, group in _task_common_form().items()
        for name in (parent, *group)
    ]
    structure: list[str] = []
    items: dict[str, list[tuple]] = {"": []}
    current: str | None = ""
    parent: str | None = None
    seen_section = False
    for raw, visible in _completion_line_states(body.splitlines()):
        heading = None if visible is None else re.fullmatch(r"(#{1,6}) (.*)", visible)
        if heading is not None and visible != raw:
            return None
        if heading is None or (not seen_section and len(heading[1]) != 2):
            if visible is not None and not raw.strip():
                if current is not None:
                    items[current].append(_BLANK)
            elif current is None:
                return None
            else:
                items[current].append(("line", raw))
            continue
        level, text = len(heading[1]), heading[2]
        if level == 1:
            return None
        if level == 2:
            seen_section = True
            if legacy:
                current = _TASK_LEGACY_TARGETS.get(text)
                if current is None:
                    return None
                items.setdefault(current, []).append(("anchor", text))
            elif text in _task_common_form():
                structure.append(text)
                parent, current = text, None
            else:
                return None
        elif level == 3 and not legacy:
            if children.get(text) != parent:
                return None
            structure.append(text)
            current = text
            items.setdefault(current, [])
        elif current is None or (legacy and level == 6):
            return None
        else:
            items[current].append(("heading", level + legacy, text))
    if not legacy and structure != expected:
        return None
    result: dict[str, list[tuple]] = {}
    for key, bucket in items.items():
        bucket = _blank_between_lines(bucket)
        if legacy and all(item[0] == "anchor" for item in bucket):
            continue
        if not legacy and key and bucket == [("line", _TASK_FIXED)]:
            continue
        if bucket:
            result[key] = bucket
    return result


def _same_task_bucket(old: list[tuple], new: list[tuple]) -> bool:
    """Match legacy items to common items; an anchor stands for an optional H4.

    A keeper must sit at its anchor's position with its text. Where an unkept
    anchor joins two content lines, the new body must keep one blank between
    them. A keeper cannot repeat a common H2 name, whose slug the common H2
    already owns. The headings of a kept section may move one level deeper
    than the usual one, all together, so a section made only of subsections
    still has them under its keeper.
    """

    def walk(i: int, j: int, shift: int = 0) -> bool:
        while i < len(old) and old[i][0] != "anchor":
            item = old[i]
            if item[0] == "heading":
                item = ("heading", item[1] + shift, item[2])
            if j >= len(new) or new[j] != item:
                return False
            i, j = i + 1, j + 1
        if i == len(old):
            return j == len(new)
        text = old[i][1]
        if (
            text not in _task_common_form()
            and j < len(new)
            and new[j] == ("heading", 4, text)
            and any(walk(i + 1, j + 1, shift) for shift in (0, 1))
        ):
            return True
        blank = j < len(new) and new[j] == _BLANK
        joins_lines = (
            j > 0
            and new[j - 1][0] == "line"
            and i + 1 < len(old)
            and old[i + 1][0] == "line"
        )
        return (blank or not joins_lines) and walk(i + 1, j + blank)

    return walk(0, 0)


_ANCHOR_POINTER = re.compile(r"(?<![\w&/#])#([a-z0-9][a-z0-9_-]*)", re.IGNORECASE)


def _anchor_pointers(body: str) -> frozenset[str]:
    """Collect the same-file ``#slug`` pointers of a body's visible lines."""
    return frozenset(
        "#" + match.group(1).lower()
        for line in _completion_visible_lines(body)
        if re.match(r"#{1,6} ", line) is None
        for match in _ANCHOR_POINTER.finditer(line)
    )


def _same_task_body(before: str, after: str) -> bool:
    """Match a terminal Task body, relaxing only a legacy to common-form move.

    A pointer that resolved to a heading before the move must still resolve to
    one afterwards, because a keeper heading is otherwise optional.
    """
    if before == after:
        return True
    old, new = _task_items(before, True), _task_items(after, False)
    return (
        old is not None
        and new is not None
        and old.keys() == new.keys()
        and all(_same_task_bucket(old[key], new[key]) for key in old)
        and not (
            _anchor_pointers(before)
            & _document_anchor_references(before) - _document_anchor_references(after)
        )
    )


def _same_task_source(before: SpecDocument, after: SpecDocument) -> bool:
    """Match a terminal Task file: the same frontmatter text and Task body."""
    if before.source_text == after.source_text:
        return True
    try:
        records = tuple(
            frontmatter_record_from_text(
                pathlib.Path(document.path.as_posix()), document.source_text
            )
            for document in (before, after)
        )
    except FrontmatterError:
        return False
    first, second = records
    return (
        first.frontmatter_present
        and second.frontmatter_present
        and before.source_text[: len(before.source_text) - len(first.body)]
        == after.source_text[: len(after.source_text) - len(second.body)]
        and _same_task_body(first.body, second.body)
    )


def _terminal_task_migration_matches(before: SpecDocument, task: SpecDocument) -> bool:
    """Match a terminal Task while allowing only the approved envelope move."""

    if (
        before.path != task.path
        or before.profile_id != "task"
        or task.profile_id != "task"
        or before.artifact_id != task.artifact_id
        or before.status not in {"completed", "cancelled"}
        or before.status != task.status
        or not before.source_text
        or not task.source_text
    ):
        return False
    try:
        before_record = frontmatter_record_from_text(
            pathlib.Path(before.path.as_posix()), before.source_text
        )
        current_record = frontmatter_record_from_text(
            pathlib.Path(task.path.as_posix()), task.source_text
        )
    except FrontmatterError:
        return False
    before_metadata = {
        key: value
        for key, value in before_record.metadata.items()
        if key not in {"parent_ids", "updated"}
    }
    current_metadata = {
        key: value
        for key, value in current_record.metadata.items()
        if key not in {"parent_ids", "updated"}
    }
    return before_metadata == current_metadata and _same_task_body(
        before_record.body, current_record.body
    )


def _mainline_historical_terminal_tasks(
    generation_source: Sequence[SpecPackage],
    main_source: Sequence[SpecPackage],
    integration: Sequence[SpecPackage],
    current: Sequence[SpecPackage],
) -> frozenset[pathlib.PurePosixPath]:
    """Admit terminal Tasks added on main before the typed migration merge.

    A candidate must be absent from the Task-declared generation source,
    already terminal on the merge's main parent, preserve its body and identity
    through that merge, and remain byte-for-byte identical to the merge blob in
    the current tree. UTF-8 decoding is lossless here, so newline changes remain
    observable in the complete source-text comparison.
    """

    generation_paths = set(_documents(generation_source))
    integration_documents = _documents(integration)
    current_documents = _documents(current)
    admitted: set[pathlib.PurePosixPath] = set()
    for path, before in _documents(main_source).items():
        if (
            path in generation_paths
            or before.profile_id != "task"
            or before.status not in {"completed", "cancelled"}
        ):
            continue
        merged = integration_documents.get(path)
        task = current_documents.get(path)
        if (
            merged is None
            or task is None
            or not _terminal_task_migration_matches(before, merged)
            or merged.path != task.path
            or merged.profile_id != task.profile_id
            or merged.artifact_id != task.artifact_id
            or merged.status != task.status
            or not merged.source_text
            or not _same_task_source(merged, task)
        ):
            continue
        admitted.add(path)
    return frozenset(admitted)


def _lifecycle_event_rows(
    task: SpecDocument,
    registry: DocumentRegistry,
) -> tuple[_LifecycleEvent, ...]:
    contract = registry.common.get("task_lifecycle_events")
    if contract is None:
        return ()
    if not isinstance(contract, Mapping):
        raise SpecPackageError("Task lifecycle event contract is malformed")
    section_name = contract.get("section")
    subsection_name = contract.get("subsection")
    raw_headers = contract.get("table_headers")
    if (
        not isinstance(section_name, str)
        or not isinstance(subsection_name, str)
        or not isinstance(raw_headers, (list, tuple))
        or not all(isinstance(header, str) and header for header in raw_headers)
    ):
        raise SpecPackageError("Task lifecycle event contract is malformed")
    section, level = _contract_span(task.body, section_name)
    marker, blocks = _child_blocks(section, level, subsection_name)
    if not blocks:
        return ()
    if len(blocks) != 1:
        raise SpecPackageError(f"Task lifecycle evidence requires one {marker}")
    rows = _registered_table_rows(blocks[0], tuple(raw_headers))
    if not rows:
        return ()
    anchor_counts: dict[str, int] = {}
    for line in _completion_visible_lines(task.body):
        match = re.fullmatch(r"#{1,6} +(.+?) *#*", line)
        if match is None:
            continue
        anchor = _heading_anchor(match.group(1))
        anchor_counts[anchor] = anchor_counts.get(anchor, 0) + 1
    events: list[_LifecycleEvent] = []
    for artifact_id, source, target, evidence in rows:
        if (
            re.fullmatch(r"#[a-z0-9][a-z0-9-]*", evidence) is None
            or evidence == "#" + _heading_anchor(subsection_name)
            or anchor_counts.get(evidence[1:]) != 1
        ):
            raise SpecPackageError(
                "Task lifecycle event evidence must be one unique same-Task heading anchor"
            )
        events.append(
            _LifecycleEvent(
                artifact_id,
                source,
                target,
                evidence,
                task.path,
            )
        )
    return tuple(events)


def _reconciliation_contract(
    registry: DocumentRegistry,
) -> tuple[str, str, tuple[str, ...], str]:
    events = registry.common.get("task_lifecycle_events")
    reconciliation = (
        events.get("reconciliation") if isinstance(events, Mapping) else None
    )
    section = events.get("section") if isinstance(events, Mapping) else None
    if not isinstance(reconciliation, Mapping) or set(reconciliation) != {
        "subsection",
        "table_headers",
        "disposition",
    }:
        raise SpecPackageError("lifecycle reconciliation contract is malformed")
    subsection = reconciliation.get("subsection")
    headers = reconciliation.get("table_headers")
    disposition = reconciliation.get("disposition")
    if (
        not isinstance(section, str)
        or not isinstance(subsection, str)
        or not isinstance(headers, (list, tuple))
    ):
        raise SpecPackageError("lifecycle reconciliation contract is malformed")
    if tuple(headers) != _RECONCILIATION_HEADERS:
        raise SpecPackageError("lifecycle reconciliation headers are invalid")
    if disposition != "concurrent-duplicate-observation":
        raise SpecPackageError("lifecycle reconciliation disposition is invalid")
    return section, subsection, tuple(headers), disposition


def _parse_reconciliation_row(
    row: tuple[str, ...],
    task: SpecDocument,
    disposition: str,
    anchor_counts: Mapping[str, int],
    forbidden_evidence: str,
) -> _LifecycleReconciliation:
    if not all(row) or _TASK_ID.fullmatch(row[3]) is None:
        raise SpecPackageError("lifecycle reconciliation identity is invalid")
    if any(_RECOVERY_COMMIT.fullmatch(value) is None for value in row[4:8]):
        raise SpecPackageError("lifecycle reconciliation commits must be full IDs")
    if row[8] != disposition:
        raise SpecPackageError("lifecycle reconciliation disposition is invalid")
    evidence = row[9]
    if (
        re.fullmatch(r"#[a-z0-9][a-z0-9-]*", evidence) is None
        or evidence == forbidden_evidence
        or anchor_counts.get(evidence[1:]) != 1
    ):
        raise SpecPackageError(
            "lifecycle reconciliation evidence must be one same-Task anchor"
        )
    return _LifecycleReconciliation(*row[:9], evidence, task.path)


def _lifecycle_reconciliation_rows(
    task: SpecDocument,
    registry: DocumentRegistry,
) -> tuple[_LifecycleReconciliation, ...]:
    events = registry.common.get("task_lifecycle_events")
    reconciliation = (
        events.get("reconciliation") if isinstance(events, Mapping) else None
    )
    if reconciliation is None:
        visible = _completion_visible_lines(task.body)
        if {
            "### Lifecycle Event Reconciliation",
            "#### Lifecycle Event Reconciliation",
        } & set(visible):
            raise SpecPackageError("lifecycle reconciliation contract is malformed")
        return ()
    section_name, subsection, headers, disposition = _reconciliation_contract(registry)
    section, level = _contract_span(task.body, section_name)
    marker, blocks = _child_blocks(section, level, subsection)
    if not blocks:
        return ()
    if len(blocks) != 1:
        raise SpecPackageError(f"lifecycle reconciliation requires one {marker}")
    rows = _registered_table_rows(blocks[0], headers)
    anchor_counts: dict[str, int] = {}
    for line in _completion_visible_lines(task.body):
        match = re.fullmatch(r"#{1,6} +(.+?) *#*", line)
        if match is not None:
            anchor = _heading_anchor(match.group(1))
            anchor_counts[anchor] = anchor_counts.get(anchor, 0) + 1
    receipts = tuple(
        _parse_reconciliation_row(
            row,
            task,
            disposition,
            anchor_counts,
            "#" + _heading_anchor(subsection),
        )
        for row in rows
    )
    if len(receipts) != len(set(receipts)):
        raise SpecPackageError("lifecycle reconciliation row is duplicated")
    return receipts


def _reconciliation_key(
    receipt: _LifecycleReconciliation,
) -> tuple[str, str, str, str]:
    return (
        receipt.host_path.as_posix(),
        receipt.artifact_id,
        receipt.source,
        receipt.target,
    )


def _reconciliation_merge_base(root: pathlib.Path, left: str, right: str) -> str:
    try:
        value = _bounded_git(root, "merge-base", left, right, byte_limit=256)
    except SpecPackageError as error:
        raise SpecPackageError(
            "lifecycle reconciliation commit is not reachable"
        ) from error
    commit = value.decode("ascii").strip()
    if _RECOVERY_COMMIT.fullmatch(commit) is None:
        raise SpecPackageError("lifecycle reconciliation history is malformed")
    return commit


def _require_reconciliation_history(
    root: pathlib.Path, receipt: _LifecycleReconciliation
) -> str:
    head = (
        _bounded_git(root, "rev-parse", "--verify", "HEAD^{commit}", byte_limit=256)
        .decode("ascii")
        .strip()
    )
    commits = (
        receipt.canonical_source_commit,
        receipt.canonical_integration_commit,
        receipt.duplicate_source_commit,
        receipt.duplicate_integration_commit,
    )
    if any(
        _reconciliation_merge_base(root, commit, head) != commit for commit in commits
    ):
        raise SpecPackageError("lifecycle reconciliation commit is not reachable")
    if _reconciliation_merge_base(root, *commits[:2]) != commits[0]:
        raise SpecPackageError("canonical source is not integrated by its receipt")
    if _reconciliation_merge_base(root, *commits[2:]) != commits[2]:
        raise SpecPackageError("duplicate source is not integrated by its receipt")
    source_base = _reconciliation_merge_base(root, commits[0], commits[2])
    if source_base in {commits[0], commits[2]}:
        raise SpecPackageError("lifecycle reconciliation sources are not divergent")
    return source_base


def _require_integration_boundary(
    root: pathlib.Path, source: str, integration: str
) -> str:
    row = (
        _bounded_git(
            root, "rev-list", "--parents", "-n", "1", integration, byte_limit=256
        )
        .decode("ascii")
        .strip()
        .split()
    )
    if len(row) != 3 or row[0] != integration:
        raise SpecPackageError("lifecycle reconciliation integration is not a merge")
    main_parent, branch_parent = row[1:]
    if _reconciliation_merge_base(root, source, branch_parent) != source:
        raise SpecPackageError("lifecycle reconciliation source is not on the branch")
    if _reconciliation_merge_base(root, source, main_parent) == source:
        raise SpecPackageError("lifecycle reconciliation source predates integration")
    return main_parent


def _first_parent_history(root: pathlib.Path, revision: str) -> tuple[str, ...]:
    # The newest MAX_TOTAL_ENTRIES first-parent commits: a longer branch stays
    # usable, and an ancestor older than that is reported unavailable by the
    # caller rather than failing every check (main passed 4096 in 2026-12).
    revisions = tuple(
        _bounded_git(
            root,
            "rev-list",
            "--first-parent",
            f"--max-count={MAX_TOTAL_ENTRIES}",
            revision,
            byte_limit=MAX_TOTAL_ENTRIES * 65,
        )
        .decode("ascii")
        .splitlines()
    )
    if len(revisions) > MAX_TOTAL_ENTRIES or any(
        _RECOVERY_COMMIT.fullmatch(item) is None for item in revisions
    ):
        raise SpecPackageError(
            "lifecycle reconciliation first-parent history is malformed"
        )
    return revisions


def _require_first_parent_order(
    root: pathlib.Path, receipt: _LifecycleReconciliation
) -> None:
    revisions = _first_parent_history(root, "HEAD")
    canonical = receipt.canonical_integration_commit
    duplicate = receipt.duplicate_integration_commit
    if canonical not in revisions or duplicate not in revisions:
        raise SpecPackageError(
            "lifecycle reconciliation integration is not on HEAD first-parent history"
        )
    if revisions.index(duplicate) >= revisions.index(canonical):
        raise SpecPackageError(
            "lifecycle reconciliation integrations are not in first-parent order"
        )


def _snapshot_member_path(path: pathlib.PurePosixPath) -> pathlib.PurePosixPath:
    """The same package member as a pre-SPEC-0212-TSK-0096 commit stored it."""

    parts = path.parts
    if len(parts) == 5 and parts[3] in {_TASKS_DIRECTORY, _CONTRACTS_DIRECTORY}:
        folder = "tasks" if parts[3] == _TASKS_DIRECTORY else "contracts"
        return pathlib.PurePosixPath(*parts[:3], folder, parts[4])
    return path


def _git_reconciliation_document(
    root: pathlib.Path, commit: str, path: pathlib.PurePosixPath
) -> SpecDocument:
    text = None
    for candidate in dict.fromkeys((path, _snapshot_member_path(path))):
        try:
            payload = _bounded_git(
                root,
                "show",
                f"{commit}:{candidate.as_posix()}",
                byte_limit=MAX_SPEC_FILE_BYTES,
            )
            text = payload.decode("utf-8")
        except (SpecPackageError, UnicodeDecodeError):
            continue
        path = candidate
        break
    if text is None:
        raise SpecPackageError("lifecycle reconciliation commit tree is incomplete")
    document = _snapshot_document(
        path,
        text,
        registry=load_registry_at_revision(commit, root=root)
        if _has_execution_items(text)
        else None,
    )
    if document is None:
        raise SpecPackageError("lifecycle reconciliation document is invalid")
    return document


def _git_optional_reconciliation_document(
    root: pathlib.Path, commit: str, path: pathlib.PurePosixPath
) -> SpecDocument | None:
    # A pre-SPEC-0212-TSK-0096 commit keeps the member under its unnumbered
    # folder; the document is still read and reported by its current path.
    for candidate in dict.fromkeys((path, _snapshot_member_path(path))):
        if _git_reconciliation_member_exists(root, commit, candidate):
            return _git_reconciliation_document(root, commit, path)
    return None


def _git_reconciliation_member_exists(
    root: pathlib.Path, commit: str, path: pathlib.PurePosixPath
) -> bool:
    try:
        listing = _bounded_git(
            root,
            "ls-tree",
            "-z",
            commit,
            "--",
            path.as_posix(),
            byte_limit=512,
        )
    except SpecPackageError as error:
        raise SpecPackageError(
            "lifecycle reconciliation commit tree is incomplete"
        ) from error
    rows = tuple(row for row in listing.split(b"\0") if row)
    if not rows:
        return False
    if len(rows) != 1:
        raise SpecPackageError("lifecycle reconciliation commit tree is malformed")
    try:
        metadata, listed_path = rows[0].split(b"\t", 1)
        mode, object_type, object_id = metadata.split(b" ", 2)
        object_name = object_id.decode("ascii")
    except (ValueError, UnicodeDecodeError) as error:
        raise SpecPackageError(
            "lifecycle reconciliation commit tree is malformed"
        ) from error
    if (
        mode not in {b"100644", b"100755"}
        or object_type != b"blob"
        or listed_path != path.as_posix().encode()
        or _RECOVERY_COMMIT.fullmatch(object_name) is None
    ):
        raise SpecPackageError("lifecycle reconciliation commit tree is malformed")
    return True


def _require_reconciliation_task_identity(task: SpecDocument, artifact_id: str) -> None:
    if task.profile_id != "task" or task.artifact_id != artifact_id:
        raise SpecPackageError(
            "lifecycle reconciliation commit tree has the wrong Task identity"
        )


def _historical_reconciliation_event_count(
    task: SpecDocument,
    receipt: _LifecycleReconciliation,
    registry: DocumentRegistry,
) -> int:
    return sum(
        (event.artifact_id, event.source, event.target)
        == (receipt.artifact_id, receipt.source, receipt.target)
        for event in _lifecycle_event_rows(task, registry)
    )


def _require_historical_reconciliation_event(
    root: pathlib.Path,
    commit: str,
    task_path: pathlib.PurePosixPath,
    task_artifact_id: str,
    receipt: _LifecycleReconciliation,
    registry: DocumentRegistry,
    *,
    expected: int = 1,
) -> None:
    task = _git_reconciliation_document(root, commit, task_path)
    _require_reconciliation_task_identity(task, task_artifact_id)
    if _historical_reconciliation_event_count(task, receipt, registry) != expected:
        raise SpecPackageError(
            "lifecycle reconciliation event was not introduced at its integration"
        )


def _require_optional_historical_event_absent(
    root: pathlib.Path,
    commit: str,
    task_path: pathlib.PurePosixPath,
    task_artifact_id: str,
    receipt: _LifecycleReconciliation,
    registry: DocumentRegistry,
) -> None:
    task = _git_optional_reconciliation_document(root, commit, task_path)
    if task is None:
        return
    _require_reconciliation_task_identity(task, task_artifact_id)
    if _historical_reconciliation_event_count(task, receipt, registry):
        raise SpecPackageError(
            "lifecycle reconciliation event predates its integration boundary"
        )


def _require_historical_reconciliation_target(
    root: pathlib.Path,
    commit: str,
    document: SpecDocument,
    receipt: _LifecycleReconciliation,
    status: str,
) -> None:
    historical = _git_reconciliation_document(root, commit, document.path)
    if (
        historical.artifact_id != receipt.artifact_id
        or historical.profile_id != document.profile_id
        or historical.status != status
    ):
        raise SpecPackageError(
            "lifecycle reconciliation commit tree has the wrong boundary state"
        )


def _validate_current_reconciliation(
    package: SpecPackage,
    task: SpecDocument,
    receipt: _LifecycleReconciliation,
    registry: DocumentRegistry,
) -> tuple[SpecDocument, SpecDocument]:
    members = (package.spec,) + ((package.plan,) if package.plan is not None else ())
    targets = [
        member for member in members if member.artifact_id == receipt.artifact_id
    ]
    carriers = [
        candidate
        for candidate in package.tasks
        if candidate.artifact_id == receipt.canonical_carrier
    ]
    if len(targets) != 1:
        raise SpecPackageError(
            "reconciliation Artifact must be a same-package Spec or Plan"
        )
    if len(carriers) != 1 or carriers[0].path == task.path:
        raise SpecPackageError("lifecycle reconciliation canonical carrier is invalid")
    target, carrier = targets[0], carriers[0]
    registered = (
        _registered_normalizations(registry)
        if _corpus(registry.common, 0) >= 6
        else frozenset()
    )
    normalized_away = {(profile, source) for profile, source, _ in registered}
    # A receipt recorded under generation 5 keeps its edge; the normalized
    # status of its target stands in for the status it recorded.
    legacy_edge = {
        (target.profile_id, receipt.source),
        (target.profile_id, receipt.target),
    } <= normalized_away
    if (
        target.status != receipt.target
        and (target.profile_id, receipt.target, target.status) not in registered
    ) or (
        receipt.target
        not in registry.transitions.get(target.profile_id, {}).get(receipt.source, ())
        and not legacy_edge
    ):
        raise SpecPackageError("lifecycle reconciliation transition is invalid")
    host_matches = [
        event
        for event in _lifecycle_event_rows(task, registry)
        if (event.artifact_id, event.source, event.target)
        == (receipt.artifact_id, receipt.source, receipt.target)
    ]
    carrier_matches = [
        event
        for event in _lifecycle_event_rows(carrier, registry)
        if (event.artifact_id, event.source, event.target)
        == (receipt.artifact_id, receipt.source, receipt.target)
    ]
    if len(host_matches) != 1:
        raise SpecPackageError("lifecycle reconciliation lacks one exact host event")
    if len(carrier_matches) != 1:
        raise SpecPackageError("canonical carrier lacks one exact lifecycle event")
    return target, carrier


def _require_common_base_reconciliation(
    root: pathlib.Path,
    common_base: str,
    target: SpecDocument,
    task: SpecDocument,
    carrier: SpecDocument,
    receipt: _LifecycleReconciliation,
    registry: DocumentRegistry,
) -> None:
    _require_historical_reconciliation_target(
        root, common_base, target, receipt, receipt.source
    )
    for candidate in (task, carrier):
        _require_optional_historical_event_absent(
            root,
            common_base,
            candidate.path,
            candidate.artifact_id,
            receipt,
            registry,
        )


def _require_integration_introduction(
    root: pathlib.Path,
    main_parent: str,
    integration: str,
    target: SpecDocument,
    task: SpecDocument,
    receipt: _LifecycleReconciliation,
    registry: DocumentRegistry,
    parent_status: str,
) -> None:
    _require_optional_historical_event_absent(
        root, main_parent, task.path, task.artifact_id, receipt, registry
    )
    _require_historical_reconciliation_event(
        root, integration, task.path, task.artifact_id, receipt, registry
    )
    _require_historical_reconciliation_target(
        root, main_parent, target, receipt, parent_status
    )
    _require_historical_reconciliation_target(
        root, integration, target, receipt, receipt.target
    )


def _require_reconciliation_sources(
    root: pathlib.Path,
    receipt: _LifecycleReconciliation,
    target: SpecDocument,
    task: SpecDocument,
    carrier: SpecDocument,
    registry: DocumentRegistry,
) -> None:
    for commit, source_task in (
        (receipt.canonical_source_commit, carrier),
        (receipt.duplicate_source_commit, task),
    ):
        _require_historical_reconciliation_event(
            root,
            commit,
            source_task.path,
            source_task.artifact_id,
            receipt,
            registry,
        )
        _require_historical_reconciliation_target(
            root, commit, target, receipt, receipt.target
        )


def _validate_reconciliation_history(
    root: pathlib.Path,
    receipt: _LifecycleReconciliation,
    target: SpecDocument,
    task: SpecDocument,
    carrier: SpecDocument,
    registry: DocumentRegistry,
) -> None:
    common_base = _require_reconciliation_history(root, receipt)
    canonical_parent = _require_integration_boundary(
        root, receipt.canonical_source_commit, receipt.canonical_integration_commit
    )
    duplicate_parent = _require_integration_boundary(
        root, receipt.duplicate_source_commit, receipt.duplicate_integration_commit
    )
    _require_first_parent_order(root, receipt)
    _require_common_base_reconciliation(
        root, common_base, target, task, carrier, receipt, registry
    )
    _require_reconciliation_sources(root, receipt, target, task, carrier, registry)
    _require_integration_introduction(
        root,
        canonical_parent,
        receipt.canonical_integration_commit,
        target,
        carrier,
        receipt,
        registry,
        receipt.source,
    )
    _require_integration_introduction(
        root,
        duplicate_parent,
        receipt.duplicate_integration_commit,
        target,
        task,
        receipt,
        registry,
        receipt.target,
    )


def _lifecycle_event_reconciliations(
    root: pathlib.Path,
    previous: Sequence[SpecPackage],
    current: Sequence[SpecPackage],
    registry: DocumentRegistry,
) -> frozenset[tuple[str, str, str, str]]:
    previous_tasks = {task.path: task for package in previous for task in package.tasks}
    reconciled: set[tuple[str, str, str, str]] = set()
    canonical_events: set[tuple[str, str, str, str]] = set()
    # A history that starts after the freeze cannot reach the commits a
    # receipt names. A row it carries unchanged from the base and that the
    # frozen record names was proven before the freeze; any other row still
    # needs its history and fails closed there.
    frozen = _frozen_history(root)
    for package in current:
        for task in package.tasks:
            current_rows = _lifecycle_reconciliation_rows(task, registry)
            before = previous_tasks.get(task.path)
            previous_rows = (
                _lifecycle_reconciliation_rows(before, registry) if before else ()
            )
            if current_rows[: len(previous_rows)] != previous_rows:
                raise SpecPackageError(
                    "existing lifecycle reconciliation rows must remain an exact prefix"
                )
            for receipt in current_rows:
                key = _reconciliation_key(receipt)
                canonical = (
                    receipt.canonical_carrier,
                    receipt.artifact_id,
                    receipt.source,
                    receipt.target,
                )
                if key in reconciled or canonical in canonical_events:
                    raise SpecPackageError(
                        "lifecycle reconciliation proof is duplicated"
                    )
                target, carrier = _validate_current_reconciliation(
                    package, task, receipt, registry
                )
                if not (
                    frozen
                    and receipt in previous_rows
                    and _receipt_digest(task.path, receipt) in _FROZEN_RECEIPTS
                ):
                    _validate_reconciliation_history(
                        root, receipt, target, task, carrier, registry
                    )
                reconciled.add(key)
                canonical_events.add(canonical)
    return frozenset(reconciled)


def _event_finding(path: pathlib.PurePosixPath, message: str) -> SpecPackageFinding:
    return SpecPackageFinding(
        "task-lifecycle-events-invalid",
        path.as_posix(),
        message,
    )


def _completed_work(task: SpecDocument | None) -> frozenset[str]:
    if task is None:
        return frozenset()
    if not task.items:
        return (
            frozenset({task.artifact_id}) if task.status == "completed" else frozenset()
        )
    return frozenset(
        unit
        for row in task.items
        if row[4] == "completed"
        for unit in _cell_references(row[1], "Execution Item Work Unit")
    )


def _validate_task_lifecycle_events(
    previous: Sequence[SpecPackage],
    current: Sequence[SpecPackage],
    registry: DocumentRegistry,
    *,
    prefix_previous: Sequence[SpecPackage] | None = None,
    normalizations: frozenset[tuple[str, str, str]] = frozenset(),
    source_registry: Mapping[str, object] | None = None,
    reconciled_events: frozenset[tuple[str, str, str, str]] = frozenset(),
) -> tuple[tuple[SpecPackageFinding, ...], frozenset[tuple[str, str, str]]]:
    previous_by_name = {package.spec.path.parts[2]: package for package in previous}
    prefix_by_name = {
        package.spec.path.parts[2]: package
        for package in (prefix_previous if prefix_previous is not None else previous)
    }
    normalization_by_path = {
        pathlib.PurePosixPath(path): (source, target)
        for path, source, target in normalizations
    }
    historical_transitions: Mapping[str, object] = {}
    if isinstance(source_registry, Mapping):
        raw_lifecycles = source_registry.get("lifecycles")
        if isinstance(raw_lifecycles, Mapping):
            historical_transitions = raw_lifecycles
    findings: list[SpecPackageFinding] = []
    actual: set[tuple[str, str, str]] = set()
    for package in current:
        prior = previous_by_name.get(package.spec.path.parts[2])
        prior_tasks = {task.path: task for task in prior.tasks} if prior else {}
        prefix = prefix_by_name.get(package.spec.path.parts[2])
        prefix_tasks = {task.path: task for task in prefix.tasks} if prefix else {}
        closure_needs_authority = (
            _corpus(registry.common, 0) >= 7
            and package.plan is not None
            and (package.spec.status, package.plan.status) != ("approved", "approved")
        )
        historical_suffix: list[_LifecycleEvent] = []
        current_suffix: list[_LifecycleEvent] = []
        for task in package.tasks:
            if closure_needs_authority and (
                _completed_work(task) - _completed_work(prefix_tasks.get(task.path))
            ):
                findings.append(
                    SpecPackageFinding(
                        "completion-without-approved-parents",
                        task.path.as_posix(),
                        "new Task or item completion requires an approved Spec and Plan",
                    )
                )
            try:
                current_rows = _lifecycle_event_rows(task, registry)
                previous_rows = (
                    _lifecycle_event_rows(prefix_tasks[task.path], registry)
                    if task.path in prefix_tasks
                    else ()
                )
            except SpecPackageError as error:
                findings.append(_event_finding(task.path, str(error)))
                continue
            if current_rows[: len(previous_rows)] != previous_rows:
                findings.append(
                    _event_finding(
                        task.path,
                        "existing lifecycle event rows must remain an exact prefix",
                    )
                )
                continue
            base_rows = (
                _lifecycle_event_rows(prior_tasks[task.path], registry)
                if task.path in prior_tasks
                else ()
            )
            if current_rows[: len(base_rows)] != base_rows:
                findings.append(
                    _event_finding(
                        task.path,
                        "base lifecycle event rows must remain an exact prefix",
                    )
                )
                continue
            if task.path in prefix_tasks:
                historical_suffix.extend(previous_rows[len(base_rows) :])
                appended = current_rows[len(previous_rows) :]
            else:
                appended = current_rows[len(base_rows) :]
            current_suffix.extend(
                event
                for event in appended
                if (
                    event.host_path.as_posix(),
                    event.artifact_id,
                    event.source,
                    event.target,
                )
                not in reconciled_events
            )

        members = [package.spec, *package.tasks]
        if package.plan is not None:
            members.append(package.plan)
        by_artifact = {member.artifact_id: member for member in members}
        previous_members = _documents((prior,)) if prior is not None else {}
        historical_grouped: dict[str, list[_LifecycleEvent]] = {}
        grouped: dict[str, list[_LifecycleEvent]] = {}
        for event, historical in (
            *((event, True) for event in historical_suffix),
            *((event, False) for event in current_suffix),
        ):
            document = by_artifact.get(event.artifact_id)
            if document is None:
                findings.append(
                    _event_finding(
                        event.host_path,
                        "lifecycle event Artifact must name a current member of the same package",
                    )
                )
                continue
            lifecycle = historical_transitions.get(document.profile_id)
            transitions = (
                lifecycle.get("transitions", {})
                if historical and isinstance(lifecycle, Mapping)
                else registry.transitions.get(document.profile_id, {})
            )
            if event.target not in transitions.get(event.source, ()):
                findings.append(
                    _event_finding(
                        event.host_path,
                        f"lifecycle event is not a registered direct edge: {event.source} -> {event.target}",
                    )
                )
                continue
            target = historical_grouped if historical else grouped
            target.setdefault(event.artifact_id, []).append(event)

        for document in members:
            previous_document = previous_members.get(document.path)
            prefix_document = (
                _documents((prefix,)).get(document.path) if prefix is not None else None
            )
            historical_baseline = (
                previous_document.status
                if previous_document is not None
                else (
                    historical_transitions.get(document.profile_id, {}).get(
                        "initial_status"
                    )
                    if isinstance(
                        historical_transitions.get(document.profile_id), Mapping
                    )
                    else registry.lifecycle_initial_statuses[document.profile_id]
                )
            )
            historical_events = historical_grouped.get(document.artifact_id, [])
            historical_target = (
                prefix_document.status
                if prefix_document is not None
                else historical_baseline
            )
            expected = historical_baseline
            historical_lifecycle = historical_transitions.get(document.profile_id)
            historical_edges = (
                historical_lifecycle.get("transitions", {})
                if isinstance(historical_lifecycle, Mapping)
                else {}
            )
            for event in historical_events:
                if event.source != expected:
                    findings.append(
                        _event_finding(
                            event.host_path,
                            f"lifecycle event chain expected {expected}, found {event.source}",
                        )
                    )
                    break
                expected = event.target
            else:
                historical_direct = historical_target in historical_edges.get(
                    historical_baseline, ()
                )
                if expected != historical_target and not (
                    not historical_events and historical_direct
                ):
                    findings.append(
                        _event_finding(
                            document.path,
                            "checkpoint lifecycle event chain does not match its status",
                        )
                    )

            normalization = normalization_by_path.get(document.path)
            baseline = (
                normalization[1]
                if normalization is not None
                else (
                    prefix_document.status
                    if prefix_document is not None
                    else (
                        previous_document.status
                        if previous_document is not None
                        else registry.lifecycle_initial_statuses[document.profile_id]
                    )
                )
            )
            events = grouped.get(document.artifact_id, [])
            transitions = registry.transitions.get(document.profile_id, {})
            direct = document.status in transitions.get(baseline, ())
            if not events:
                if baseline != document.status and (
                    prefix_document is not None or not direct
                ):
                    findings.append(
                        _event_finding(
                            document.path,
                            f"lifecycle event chain is required for {baseline} -> {document.status}",
                        )
                    )
                elif prefix_document is not None and normalization is None:
                    actual.add(
                        (
                            document.path.as_posix(),
                            historical_baseline,
                            document.status,
                        )
                    )
                continue
            expected = baseline
            for event in events:
                if event.source != expected:
                    findings.append(
                        _event_finding(
                            event.host_path,
                            f"lifecycle event chain expected {expected}, found {event.source}",
                        )
                    )
                    break
                expected = event.target
            else:
                if expected != document.status:
                    findings.append(
                        _event_finding(
                            events[-1].host_path,
                            f"lifecycle event chain ends at {expected}, not {document.status}",
                        )
                    )
                else:
                    if prefix_document is None or normalization is not None:
                        actual.add(
                            (
                                document.path.as_posix(),
                                historical_baseline
                                if prefix_document is not None
                                else baseline,
                                document.status,
                            )
                        )
            if (
                prefix_document is not None
                and normalization is None
                and not any(
                    finding.path == document.path.as_posix() for finding in findings
                )
            ):
                actual.add(
                    (
                        document.path.as_posix(),
                        historical_baseline,
                        document.status,
                    )
                )
    if findings:
        return tuple(sorted(set(findings))), frozenset()
    return (), frozenset(actual)


def _validate_legacy_multirow_receipts(
    previous: Sequence[SpecPackage],
    current: Sequence[SpecPackage],
    registry: DocumentRegistry,
    *,
    migration_source: Sequence[SpecPackage] | None = None,
) -> tuple[SpecPackageFinding, ...]:
    contract = registry.common.get("spec_completion_evidence")
    if not isinstance(contract, Mapping):
        return ()
    previous_documents = _documents(previous)
    migration_documents = (
        _documents(migration_source) if migration_source is not None else {}
    )
    findings: list[SpecPackageFinding] = []
    for package in current:
        for task in package.tasks:
            legacy_section = contract.get("task_section")
            if not isinstance(legacy_section, str):
                continue
            try:
                _contract_span(task.body, legacy_section)
            except SpecPackageError:
                continue
            legacy_rows = next(
                (
                    rows
                    for key, rows in _completion_rows(task, contract)
                    if key == "table_headers"
                ),
                (),
            )
            missing_review = not _review_rows(task, registry)
            if len(legacy_rows) <= 1 and not missing_review:
                continue
            before = migration_documents.get(task.path) or previous_documents.get(
                task.path
            )
            if (
                before is not None
                and before.status == task.status == "completed"
                and bool(before.source_text)
                and (
                    _same_task_source(before, task)
                    or (migration_source is not None and before.body == task.body)
                )
            ):
                continue
            findings.append(
                SpecPackageFinding(
                    "task-completion-items-invalid",
                    task.path.as_posix(),
                    "new or changed legacy completion evidence requires item statuses "
                    "and Review Evidence",
                )
            )
    return tuple(findings)


def _acceptance_basis(
    package: SpecPackage,
    path: pathlib.PurePosixPath,
    criterion: str,
    registry: DocumentRegistry,
) -> object | None:
    """What one accepted criterion's decision rests on, or None if unreadable.

    The decision row, each Evidence row it cites (name, criteria, Work Unit,
    Check, Input, Result, Required and whether a later row resolves it) and the live
    (Work Unit, Task) pairs the Plan assigns to the criterion.
    """

    task = next((member for member in package.tasks if member.path == path), None)
    if task is None or package.plan is None:
        return None
    task_registry = task.evidence_registry or registry
    try:
        decision = next(
            row
            for row in _criterion_acceptance_rows(task, task_registry)
            if row[0] == criterion
        )
        rows = {row[0]: row for row in _v6_evidence_rows(task, task_registry)}
        cited = () if decision[2] == "-" else _cell_references(decision[2], "Evidence")
        resolved = {
            target
            for row in rows.values()
            if row[-1] != "-"
            for target in _cell_references(row[-1], "Evidence Resolves")
        }
        generation = _corpus(task_registry.common, 6)
        evidence = tuple(
            (
                name,
                *rows[name][1:6],
                rows[name][7] if generation >= 7 else "required",
                name in resolved,
            )
            for name in sorted(cited)
        )
        references = _task_references(package.tasks)
        members = {member.artifact_id: member for member in package.tasks}
        live = frozenset(
            (unit, members[references[reference]].artifact_id)
            for unit, raw_criteria, _, _, raw_tasks, _ in _v5_plan_rows(
                package.plan, registry
            )
            if criterion in _cell_references(raw_criteria, "Plan Criteria")
            for reference in _cell_references(raw_tasks, "Plan Task")
            if _unit_is_live(members[references[reference]], unit)
        )
    except (StopIteration, KeyError, SpecPackageError):
        return None
    return decision[:4], evidence, live


def _acceptance_findings(
    previous: Sequence[SpecPackage],
    current: Sequence[SpecPackage],
    previous_registry: DocumentRegistry,
    registry: DocumentRegistry,
) -> tuple[SpecPackageFinding, ...]:
    """Hold a decision recorded in this change to the sdlc 1.9.0 acceptance rule.

    A decision recorded under 1.9.0 or later is a Criterion Acceptance row that is
    new or changed against the base, or one whose cited Evidence rows or live
    Plan pairs changed; the Current Owner cell does not re-record it. A decision
    left as recorded stands, so the rule never reaches back.
    """

    if _corpus(previous_registry.common, 0) < 6:
        return ()
    base = {package.spec.artifact_id: package for package in previous}
    findings: list[SpecPackageFinding] = []
    for package in current:
        earlier = base.get(package.spec.artifact_id)
        if (
            _corpus(registry.common, 0) >= 7
            and package.evidence is not None
            and package.plan is not None
            and (package.spec.status, package.plan.status) != ("approved", "approved")
        ):
            for criterion, state in package.evidence.acceptance.items():
                if state not in {"accepted", "not-required"}:
                    continue
                for task in package.tasks:
                    current_basis = _acceptance_basis(
                        package, task.path, criterion, registry
                    )
                    if current_basis is not None and (
                        earlier is None
                        or current_basis
                        != _acceptance_basis(
                            earlier, task.path, criterion, previous_registry
                        )
                    ):
                        findings.append(
                            SpecPackageFinding(
                                "acceptance-without-approved-parents",
                                task.path.as_posix(),
                                f"new {state} disposition for criterion {criterion} requires an approved Spec and Plan",
                            )
                        )
        for criterion, path, _, reason in (
            package.evidence.acceptance_gaps if package.evidence is not None else ()
        ):
            recorded = (
                None
                if earlier is None
                else _acceptance_basis(earlier, path, criterion, previous_registry)
            )
            if recorded is None or recorded != _acceptance_basis(
                package, path, criterion, registry
            ):
                findings.append(
                    SpecPackageFinding(
                        "acceptance-unsupported", path.as_posix(), f"accepted {reason}"
                    )
                )
    return tuple(findings)


def _failed_observation_findings(
    previous: Sequence[SpecPackage],
    current: Sequence[SpecPackage],
    previous_registry: DocumentRegistry,
    registry: DocumentRegistry,
) -> tuple[SpecPackageFinding, ...]:
    """Keep failed observations while allowing later resolution and pending work."""
    if _corpus(previous_registry.common, 0) < 6:
        return ()
    current_tasks = {task.path: task for package in current for task in package.tasks}
    findings: list[SpecPackageFinding] = []
    for package in previous:
        for source in package.tasks:
            task = current_tasks.get(source.path)
            if task is None or source.status in {"completed", "cancelled"}:
                continue  # Unit retention and terminal byte preservation own these cases.
            if _is_generation_8(previous_registry, source.path) and _is_generation_8(
                registry, task.path
            ):
                # Every core cell but Resolves is the observation; the
                # projection would hide Method, Tool and Config and Exit.
                read = _core_evidence_cells
            else:
                read = _v6_evidence_rows
            failed = tuple(
                row
                for row in read(source, source.evidence_registry or previous_registry)
                if (row[8] if read is _core_evidence_cells else row[5])
                in {"FAIL", "ERROR"}
            )
            if not failed:
                continue
            rows = read(task, task.evidence_registry or registry)
            for row in failed:
                observation_width = (
                    len(row) - 1
                    if read is _core_evidence_cells
                    else 8
                    if len(row) == 9
                    else 7
                )
                expected = row[:observation_width]
                candidates = tuple(candidate[:observation_width] for candidate in rows)
                if expected not in candidates:
                    findings.append(
                        SpecPackageFinding(
                            "failed-observation-changed",
                            task.path.as_posix(),
                            f"failed Evidence {row[0]} must retain its observation and known Required value; add a later resolution row",
                        )
                    )
    return tuple(findings)


def validate_repository_spec_package_lifecycle_details(
    root: pathlib.Path,
    current: Sequence[SpecPackage],
    *,
    base_ref: str | None = None,
    registry: DocumentRegistry | None = None,
    _historical_context: HistoricalSpecSnapshotContext | None = None,
) -> SpecPackageLifecycleValidation:
    """Validate current package lifecycle and return exact observed transitions."""

    root = pathlib.Path(root)
    base_commit = resolve_lifecycle_base(root, base_ref)
    previous = _load_base_spec_packages(
        root,
        base_ref=base_commit,
        context=_historical_context,
    )
    registry = registry if registry is not None else load_registry()
    generation = _corpus(registry.common)
    current_surface = any(
        package.plan is not None
        and any(
            task.parent_ids == (package.plan.artifact_id,) for task in package.tasks
        )
        for package in current
    )
    source_registry: Mapping[str, object] | None = None
    source_registry_contract: DocumentRegistry | None = None
    source_packages: tuple[SpecPackage, ...] | None = None
    mainline_historical_tasks: frozenset[pathlib.PurePosixPath] = frozenset()
    normalizations: frozenset[tuple[str, str, str]] = frozenset()
    generation_source: str | None = None
    if generation == 7 and not _frozen_history(root):
        generation_source = previous_generation_revision(
            root, 7, context=_historical_context
        )
    if current_surface:
        if generation not in {4, 5, 6, 7}:
            raise SpecPackageError("current lifecycle generation must be 4, 5, 6 or 7")
        try:
            base_registry = load_registry_document_at_revision(
                base_commit,
                root=root,
            )
        except RegistryError as error:
            if previous:
                raise SpecPackageError(str(error)) from error
            base_registry = {}
        base_common = base_registry.get("common")
        base_generation = (
            _corpus(base_common) if isinstance(base_common, Mapping) else None
        )
        if previous and base_generation != generation:
            if generation == 7:
                proof = None
                generation_source = generation_source or previous_generation_revision(
                    root, 7, context=_historical_context
                )
            else:
                proof = _migration_proof(
                    current,
                    registry,
                    root=root,
                    target_generation=int(generation),
                )
                generation_source = proof.source_revision
            head = (
                _bounded_git(
                    root,
                    "rev-parse",
                    "--verify",
                    "HEAD^{commit}",
                    byte_limit=256,
                )
                .decode("ascii")
                .strip()
            )
            ancestor = (
                _bounded_git(
                    root,
                    "merge-base",
                    generation_source,
                    head,
                    byte_limit=256,
                )
                .decode("ascii")
                .strip()
            )
            if ancestor != generation_source:
                raise SpecPackageError(
                    "Contract Migration source revision is not a current ancestor"
                )
            try:
                source_registry = load_registry_document_at_revision(
                    generation_source,
                    root=root,
                )
            except RegistryError as error:
                raise SpecPackageError(str(error)) from error
            _validate_source_registry(
                source_registry,
                int(generation),
                source_revision=generation_source,
                root=root,
            )
            source_registry_contract = load_registry_at_revision(
                generation_source,
                root=root,
            )
            source_packages = _load_base_spec_packages(
                root,
                base_ref=generation_source,
                context=_historical_context,
            )
            integration = (
                _generation_integration(root, proof, target_generation=int(generation))
                if proof is not None
                else None
            )
            if integration is not None and base_commit == integration.main_revision:
                integrated_packages = _load_base_spec_packages(
                    root,
                    base_ref=integration.revision,
                    context=_historical_context,
                )
                mainline_historical_tasks = _mainline_historical_terminal_tasks(
                    source_packages,
                    previous,
                    integrated_packages,
                    current,
                )
            normalizations = _generation_normalizations(
                source_packages, current, registry
            )
            _validate_terminal_task_migration(source_packages, current)
        elif previous:
            _validate_terminal_task_migration(previous, current)
    reconciled_events = _lifecycle_event_reconciliations(
        root, previous, current, registry
    )
    event_baseline = (
        _with_missing_historical_tasks(
            source_packages,
            previous,
            mainline_historical_tasks,
        )
        if generation in {5, 6, 7} and source_packages is not None
        else previous
    )
    event_findings, actual_transitions = _validate_task_lifecycle_events(
        event_baseline,
        current,
        registry,
        prefix_previous=source_packages if generation == 4 else None,
        normalizations=normalizations,
        source_registry=source_registry if generation == 4 else None,
        reconciled_events=reconciled_events,
    )
    receipt_shape_findings = _validate_legacy_multirow_receipts(
        previous,
        current,
        source_registry_contract or registry,
        migration_source=source_packages,
    )
    lifecycle_findings = validate_spec_package_lifecycle(
        previous,
        current,
        retired_paths=_recorded_retirements(root, previous),
        registry=registry,
    )
    observation_findings: tuple[SpecPackageFinding, ...] = ()
    if generation == 7:
        previous_registry = load_registry_at_revision(base_commit, root=root)
        observation_base = (
            _bind_legacy_evidence(
                previous, root, _historical_context, previous_registry
            )
            if _corpus(previous_registry.common, 0) >= 7
            else previous
        )
        observation_findings = (
            *_failed_observation_findings(
                observation_base, current, previous_registry, registry
            ),
            *_acceptance_findings(
                observation_base, current, previous_registry, registry
            ),
        )
    return SpecPackageLifecycleValidation(
        tuple(
            sorted(
                (
                    *event_findings,
                    *receipt_shape_findings,
                    *lifecycle_findings,
                    *observation_findings,
                )
            )
        ),
        actual_transitions,
        normalizations,
        generation_source,
    )


def validate_repository_spec_package_lifecycle(
    root: pathlib.Path,
    current: Sequence[SpecPackage],
    *,
    base_ref: str | None = None,
    registry: DocumentRegistry | None = None,
    _historical_context: HistoricalSpecSnapshotContext | None = None,
) -> tuple[SpecPackageFinding, ...]:
    """Validate current removals and lifecycle events against bounded Git."""

    return validate_repository_spec_package_lifecycle_details(
        root,
        current,
        base_ref=base_ref,
        registry=registry,
        _historical_context=_historical_context,
    ).findings


def _recorded_retirements(
    root: pathlib.Path, previous: Sequence[SpecPackage]
) -> frozenset[pathlib.PurePosixPath]:
    """A removed package is recorded when the checked root's Registry reserves it.

    The Registry is read from `root`, never the code-time default, so a tree
    without its own valid, regular Registry grants no exemption.
    """

    path = pathlib.Path(root) / "docs/99.templates/registry.json"
    try:
        space = registry_module.load_registry(path).identity_spaces.get("spec")
    except (RegistryError, OSError, ValueError):
        space = None
    reserved = frozenset(space.reserved_history) if space is not None else frozenset()
    recorded = {
        package.spec.path for package in previous if int(package.number) in reserved
    }
    # C11 (D11): at the cutover a package of the closed namespace leaves when
    # every member is in a disposition state; an open obligation still blocks.
    closed = identity_history.namespace_predecessor_commit(root)
    if closed is not None:
        for package in previous:
            members = (package.spec, package.plan, *package.tasks)
            if all(
                member is None
                or member.status in disposition_entry_statuses(member.profile_id)
                for member in members
            ) and _in_commit(root, closed, package.spec.path):
                recorded.add(package.spec.path)
    return frozenset(recorded)


def _in_commit(root: pathlib.Path, commit: str, path: pathlib.PurePosixPath) -> bool:
    done = subprocess.run(
        ("git", "cat-file", "-e", f"{commit}:{path.as_posix()}"),
        cwd=root, capture_output=True, check=False, timeout=30,
    )  # fmt: skip
    return done.returncode == 0


def resolve_lifecycle_base(root: pathlib.Path, explicit: str | None = None) -> str:
    """Pin the explicit/CI base; local no-base compares HEAD to working bytes."""

    selected = (
        explicit if explicit is not None else os.environ.get("TEMPLATE_GATE_BASE")
    )
    if selected is None:
        if os.environ.get("EVENT_NAME") in {"pull_request", "push"}:
            raise SpecPackageError("CI lifecycle comparison requires a trusted base")
        selected = "HEAD"
    if (
        not selected
        or selected.startswith("-")
        or any(ord(character) < 32 for character in selected)
    ):
        raise SpecPackageError("lifecycle comparison base is invalid")
    commit = (
        _bounded_git(
            root,
            "rev-parse",
            "--verify",
            "--end-of-options",
            f"{selected}^{{commit}}",
            byte_limit=256,
        )
        .decode("ascii")
        .strip()
    )
    if _RECOVERY_COMMIT.fullmatch(commit) is None:
        raise SpecPackageError("lifecycle comparison base is not a commit")
    return commit
