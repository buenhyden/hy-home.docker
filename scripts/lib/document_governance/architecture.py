"""Bounded parsing and supersession validation for Stage 02 documents."""

from __future__ import annotations

import dataclasses
import os
import pathlib
import re
import stat
from collections.abc import Mapping

from scripts.lib.document_governance.frontmatter import (
    FrontmatterError,
    frontmatter_record_from_text,
)
from scripts.lib.document_governance.registry import (
    DocumentRegistry,
    load_registry,
    path_matches_pattern,
    profile_path_patterns,
)

MAX_ARCHITECTURE_BYTES = 512 * 1024
MAX_ARCHITECTURE_DOCUMENTS = 256
_DOCUMENT_PATH = re.compile(r"(?P<number>[0-9]{4})-[a-z0-9][a-z0-9-]*\.md")
_ID_PATTERN = re.compile(r"(?P<prefix>[A-Z]+(?:-[A-Z]+)*)-\{number:4\}")
# Folder -> lifecycle. The Registry decides which profiles own each folder:
# the `product-*` and `ws-*` profiles (PROD-AD-/PROD-ADR-, WS-AD-/WS-ADR-).
_FOLDER_LIFECYCLES = {
    "01.descriptions": "architecture-description",
    "02.decisions": "architecture-decision",
}
_REQUIRED_FOLDERS = (
    "docs/02.architecture/01.descriptions/0001-x.md",
    "docs/02.architecture/02.decisions/0001-x.md",
)


class ArchitectureDocumentError(ValueError):
    """Raised when the Stage 02 corpus cannot be loaded safely."""


@dataclasses.dataclass(frozen=True)
class ArchitectureDocument:
    """One canonical, deeply immutable Stage 02 document record."""

    path: pathlib.PurePosixPath
    artifact_id: str
    artifact_type: str
    status: str
    parent_ids: tuple[str, ...]


def _require_directory(path: pathlib.Path, label: str) -> None:
    try:
        metadata = path.lstat()
    except OSError as error:
        raise ArchitectureDocumentError(f"cannot stat {label}: {error}") from error
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISDIR(metadata.st_mode):
        raise ArchitectureDocumentError(
            f"{label} must be a regular non-symlink directory"
        )


def _file_snapshot(metadata: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def _read_regular_utf8(path: pathlib.Path) -> str:
    try:
        metadata = path.lstat()
    except OSError as error:
        raise ArchitectureDocumentError(
            f"cannot stat architecture document: {error}"
        ) from error
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise ArchitectureDocumentError(
            "architecture document must be a regular non-symlink file"
        )
    if metadata.st_size > MAX_ARCHITECTURE_BYTES:
        raise ArchitectureDocumentError("architecture document exceeds the byte limit")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | os.O_NONBLOCK
    )
    try:
        descriptor = os.open(path, flags)
        try:
            opened = os.fstat(descriptor)
            if not stat.S_ISREG(opened.st_mode):
                raise ArchitectureDocumentError(
                    "architecture document changed to a non-regular file"
                )
            if _file_snapshot(opened) != _file_snapshot(metadata):
                raise ArchitectureDocumentError(
                    "architecture document changed while opening"
                )
            if opened.st_size > MAX_ARCHITECTURE_BYTES:
                raise ArchitectureDocumentError(
                    "architecture document exceeds the byte limit"
                )
            chunks: list[bytes] = []
            length = 0
            while True:
                chunk = os.read(
                    descriptor,
                    min(64 * 1024, MAX_ARCHITECTURE_BYTES + 1 - length),
                )
                if not chunk:
                    break
                chunks.append(chunk)
                length += len(chunk)
                if length > MAX_ARCHITECTURE_BYTES:
                    raise ArchitectureDocumentError(
                        "architecture document exceeds the byte limit"
                    )
            verified = os.fstat(descriptor)
            if (
                _file_snapshot(verified) != _file_snapshot(opened)
                or length != opened.st_size
            ):
                raise ArchitectureDocumentError(
                    "architecture document changed while reading"
                )
        finally:
            os.close(descriptor)
    except ArchitectureDocumentError:
        raise
    except OSError as error:
        raise ArchitectureDocumentError(
            f"cannot read architecture document: {error}"
        ) from error
    try:
        return b"".join(chunks).decode("utf-8")
    except UnicodeDecodeError as error:
        raise ArchitectureDocumentError(
            "architecture document is not valid UTF-8"
        ) from error


def _architecture_profiles(
    registry: DocumentRegistry,
) -> dict[str, tuple[Mapping[str, object], str]]:
    """Return every Registry profile that owns a Stage 02-shaped folder.

    Each value is the profile and its artifact ID prefix. A profile that owns
    an architecture folder must keep the direct identity, the folder's
    lifecycle and a `PREFIX-{number:4}` ID pattern, or the load fails closed.
    """

    owners: dict[str, tuple[Mapping[str, object], str]] = {}
    for profile_id, profile in registry.profiles.items():
        folders = {
            folder
            for pattern in profile_path_patterns(profile)
            for folder in _FOLDER_LIFECYCLES
            if pattern.endswith(f"02.architecture/{folder}/{{number:4}}-{{slug}}.md")
        }
        if not folders:
            continue
        match = _ID_PATTERN.fullmatch(str(profile.get("artifact_id_pattern")))
        lifecycle_id = profile.get("lifecycle_id")
        if (
            match is None
            or len(folders) != 1
            or profile.get("identity_relation") != "direct"
            or lifecycle_id != _FOLDER_LIFECYCLES[folders.pop()]
            or not isinstance(profile.get("type"), str)
        ):
            raise ArchitectureDocumentError(
                f"Stage 99 architecture profile is not canonical: {profile_id}"
            )
        if lifecycle_id not in registry.lifecycles:
            raise ArchitectureDocumentError(
                f"Stage 99 lifecycle is missing: {lifecycle_id}"
            )
        owners[profile_id] = (profile, match.group("prefix"))
    for required in _REQUIRED_FOLDERS:
        if not any(
            path_matches_pattern(required, pattern)
            for profile, _prefix in owners.values()
            for pattern in profile_path_patterns(profile)
        ):
            raise ArchitectureDocumentError(
                f"Stage 99 profile is missing for {required.rsplit('/', 1)[0]}"
            )
    return owners


def _string_tuple(value: object, field: str) -> tuple[str, ...]:
    if not isinstance(value, tuple) or not all(
        isinstance(item, str) and item for item in value
    ):
        raise ArchitectureDocumentError(
            f"architecture frontmatter {field} must be a string list"
        )
    if len(value) != len(set(value)):
        raise ArchitectureDocumentError(
            f"architecture frontmatter {field} contains duplicates"
        )
    return value


def parse_architecture_document(
    path: pathlib.Path,
    *,
    registry: DocumentRegistry | None = None,
    relative_root: str = "docs/02.architecture",
) -> ArchitectureDocument:
    """Parse one registered prefixless Architecture Description or ADR.

    The profile is the Registry owner of the path whose `type` the document
    declares; its `artifact_id_pattern` fixes the expected stable ID.
    """

    path = pathlib.Path(path)
    directory = path.parent.name
    if directory not in _FOLDER_LIFECYCLES:
        raise ArchitectureDocumentError(
            "architecture document parent must be 01.descriptions or 02.decisions"
        )
    match = _DOCUMENT_PATH.fullmatch(path.name)
    if match is None:
        raise ArchitectureDocumentError("architecture document path is not prefixless")
    text = _read_regular_utf8(path)
    try:
        record = frontmatter_record_from_text(path, text)
    except FrontmatterError as error:
        raise ArchitectureDocumentError(str(error)) from error
    active_registry = load_registry() if registry is None else registry
    owners = _architecture_profiles(active_registry)
    relative_path = pathlib.PurePosixPath(relative_root, directory, path.name)
    candidates = {
        profile_id: entry
        for profile_id, entry in owners.items()
        if any(
            path_matches_pattern(relative_path, pattern)
            for pattern in profile_path_patterns(entry[0])
        )
    }
    if not candidates:
        raise ArchitectureDocumentError(
            "architecture document path has no registered identity"
        )
    declared_type = record.metadata.get("type")
    selected = [
        (profile_id, entry)
        for profile_id, entry in candidates.items()
        if entry[0]["type"] == declared_type
    ]
    if len(selected) != 1:
        raise ArchitectureDocumentError(
            "architecture document has the wrong type: "
            + " or ".join(
                sorted(str(entry[0]["type"]) for entry in candidates.values())
            )
        )
    artifact_type, (profile, prefix) = selected[0]
    expected_artifact_id = f"{prefix}-{match.group('number')}"
    artifact_id = record.metadata.get("artifact_id")
    if artifact_id != expected_artifact_id:
        raise ArchitectureDocumentError(
            f"path requires uppercase {expected_artifact_id}, found {artifact_id!r}"
        )
    lifecycle_id = str(profile["lifecycle_id"])
    status = record.metadata.get("status")
    if (
        not isinstance(status, str)
        or status not in active_registry.lifecycles[lifecycle_id]
    ):
        raise ArchitectureDocumentError(
            f"architecture document status is outside lifecycle: {status!r}"
        )
    # A profile that declares no parent_ids (the ws-* profiles) takes none.
    declared = {
        *profile.get("required_frontmatter", ()),
        *profile.get("optional_frontmatter", ()),
    }
    if "parent_ids" in declared:
        parent_ids = _string_tuple(record.metadata.get("parent_ids"), "parent_ids")
    elif "parent_ids" in record.metadata:
        raise ArchitectureDocumentError(
            f"architecture profile {artifact_type} declares no parent_ids"
        )
    else:
        parent_ids = ()
    # A description cites Requirements; a decision may also cite any
    # description the Registry currently declares.
    parent_prefixes = {"REQ"}
    if lifecycle_id == "architecture-decision":
        parent_prefixes |= {
            owner_prefix
            for owner, owner_prefix in owners.values()
            if owner["lifecycle_id"] == "architecture-description"
        }
    if any(
        re.fullmatch(r"[A-Z]+(?:-[A-Z]+)*-[0-9]{4}", parent) is None
        or parent.rsplit("-", 1)[0] not in parent_prefixes
        for parent in parent_ids
    ):
        raise ArchitectureDocumentError(
            "architecture parent_ids must use uppercase canonical stable IDs"
        )
    if {"supersedes", "superseded_by"} & set(record.metadata):
        raise ArchitectureDocumentError(
            "Stage 02 documents carry no supersedes or superseded_by"
        )
    return ArchitectureDocument(
        relative_path,
        artifact_id,
        artifact_type,
        status,
        parent_ids,
    )


_WORKSPACE_ROOT = "00.workspace/02.architecture"


def _load_workspace_architecture(
    root: pathlib.Path, registry: DocumentRegistry
) -> tuple[ArchitectureDocument, ...]:
    """Load workspace-scope ADs and ADRs; none is required."""

    if not (root.exists() or root.is_symlink()):
        return ()
    _require_directory(root, "workspace architecture")
    unexpected = sorted(
        entry.name
        for entry in root.iterdir()
        # The link check reads the published figures (R269).
        if entry.name not in {"01.descriptions", "02.decisions", "03.diagrams"}
    )
    if unexpected:
        raise ArchitectureDocumentError(
            f"unregistered workspace architecture entry: {', '.join(unexpected)}"
        )
    paths: list[pathlib.Path] = []
    for directory in _FOLDER_LIFECYCLES:
        pattern = _DOCUMENT_PATH
        child_root = root / directory
        if not (child_root.exists() or child_root.is_symlink()):
            continue
        _require_directory(child_root, f"workspace architecture {directory}")
        for entry in sorted(child_root.iterdir(), key=lambda item: item.name):
            if pattern.fullmatch(entry.name) is None:
                raise ArchitectureDocumentError(
                    f"unregistered workspace architecture entry: {directory}/{entry.name}"
                )
            paths.append(entry)
            if len(paths) > MAX_ARCHITECTURE_DOCUMENTS:
                raise ArchitectureDocumentError(
                    "workspace architecture exceeds the architecture document limit"
                )
    return tuple(
        parse_architecture_document(
            path, registry=registry, relative_root="docs/" + _WORKSPACE_ROOT
        )
        for path in paths
    )


def load_architecture_documents(
    stage_root: pathlib.Path,
    *,
    registry: DocumentRegistry | None = None,
) -> tuple[ArchitectureDocument, ...]:
    """Load only the bounded, registered Stage 02 regular-file corpus."""

    stage_root = pathlib.Path(stage_root)
    _require_directory(stage_root, "Stage 02")
    forbidden = stage_root / "requirements"
    if forbidden.exists() or forbidden.is_symlink():
        raise ArchitectureDocumentError(
            "docs/02.architecture/requirements is forbidden"
        )
    allowed_root_entries = {"README.md", "01.descriptions", "02.decisions"}
    root_names = {entry.name for entry in stage_root.iterdir()}
    if "CLAUDE.md" in root_names and "AGENTS.md" not in root_names:
        raise ArchitectureDocumentError(
            "Stage 02 CLAUDE.md requires AGENTS.md beside it"
        )
    actual_root_entries = root_names - {"AGENTS.md", "CLAUDE.md"}
    # Published diagrams (documentation protocol R269); the link check reads them.
    unexpected = sorted(actual_root_entries - allowed_root_entries - {"03.diagrams"})
    missing = sorted(allowed_root_entries - actual_root_entries)
    if unexpected or missing:
        detail = ", ".join(unexpected or missing)
        raise ArchitectureDocumentError(f"unregistered Stage 02 entry: {detail}")
    _read_regular_utf8(stage_root / "README.md")
    for guide_name in ("AGENTS.md", "CLAUDE.md"):
        guide = stage_root / guide_name
        if guide.exists() or guide.is_symlink():
            _read_regular_utf8(guide)
    active_registry = load_registry() if registry is None else registry
    _architecture_profiles(active_registry)
    paths: list[pathlib.Path] = []
    for directory in ("01.descriptions", "02.decisions"):
        child_root = stage_root / directory
        _require_directory(child_root, f"Stage 02 {directory}")
        has_index = False
        for entry in sorted(child_root.iterdir(), key=lambda item: item.name):
            if entry.name == "README.md":
                _read_regular_utf8(entry)
                has_index = True
                continue
            if _DOCUMENT_PATH.fullmatch(entry.name) is None:
                raise ArchitectureDocumentError(
                    f"unregistered Stage 02 entry: {directory}/{entry.name}"
                )
            paths.append(entry)
            if len(paths) > MAX_ARCHITECTURE_DOCUMENTS:
                raise ArchitectureDocumentError(
                    "Stage 02 exceeds the architecture document limit"
                )
        if not has_index:
            raise ArchitectureDocumentError(f"Stage 02 {directory} index is missing")
    documents = tuple(
        parse_architecture_document(path, registry=active_registry) for path in paths
    ) + _load_workspace_architecture(
        stage_root.parent / _WORKSPACE_ROOT, active_registry
    )
    # Product (PROD-) and workspace (WS-) architecture identities are separate
    # spaces; no artifact_id may still appear in both trees.
    identities = tuple(document.artifact_id for document in documents)
    if len(identities) != len(set(identities)):
        duplicate = next(
            identity for identity in identities if identities.count(identity) > 1
        )
        raise ArchitectureDocumentError(f"duplicate architecture identity: {duplicate}")
    return documents
