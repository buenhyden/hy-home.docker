"""Immutable, fail-closed loader for the Stage 99 document registry."""

from __future__ import annotations

import dataclasses
import datetime as dt
import functools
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

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError
from jsonschema.protocols import Validator

from scripts.lib.document_governance.taxonomy import (
    registered_path_patterns_overlap as _path_patterns_overlap,
)

LIFECYCLE_PHASES = frozenset({"draft", "review", "current", "closed"})
ROOT = pathlib.Path(__file__).resolve().parents[3]
DEFAULT_REGISTRY = ROOT / "docs/99.templates/registry.json"
DEFAULT_PROFILE_SCHEMA = (
    ROOT / "docs/99.templates/01.contracts/document-profile.schema.json"
)
DEFAULT_FRONTMATTER_SCHEMA = (
    ROOT / "docs/99.templates/01.contracts/document-frontmatter.schema.json"
)
MAX_REGISTRY_BYTES = 1024 * 1024
MAX_SCHEMA_BYTES = 256 * 1024
MAX_JSON_DEPTH = 64
# The authored TemplateDefinition fields (v14.5) a `template_roles` entry
# carries beside its binding; template_definition() derives the rest.
TEMPLATE_DEFINITION_FIELDS = (
    "purpose",
    "responsibility",
    "non_goals",
    "policy_refs",
    "vocabulary_refs",
    "applicability",
    "relationships",
    "consumer_paths",
    "validation",
    "migration",
)
# `conditional_units` is optional: it names the top-level units of a
# heading-less template that are examples or conditional rather than required.
TEMPLATE_ROLE_KEYS = frozenset(
    {
        "source",
        "native_source",
        "profiles",
        "conditional_units",
        # One of these binds the form to the role design core or says why not.
        "core_role",
        "core_exception",
        *TEMPLATE_DEFINITION_FIELDS,
    }
)
FALLBACK_PROFILE_IDS = frozenset({"unsupported"})
# Preserved records live only under this prefix. A record is kept as it was
# when it was live, so its frontmatter is not managed against the current
# contract; scoping that exemption to the archive keeps it off every live
# profile.
PRESERVED_RECORD_PREFIX = "docs/98.archive/"
PRESERVED_DISPOSITIONS = ("completed", "superseded", "retired", "resolved")
# Roots a document may have been retired from besides the implicit `docs/`.
LEGACY_ARCHIVE_SOURCE_ROOTS = frozenset({"archive/"})
GIT_READ_TIMEOUT_SECONDS = 10
MAX_GIT_STDERR_BYTES = 64 * 1024
MAX_TRUSTED_REQUIREMENT_BYTES = 512 * 1024
MAX_TRUSTED_REQUIREMENT_PACKAGES = 9999
MAX_TRUSTED_REQUIREMENT_PATHS = MAX_TRUSTED_REQUIREMENT_PACKAGES + 1
MAX_TRUSTED_CHILD_HIGH_WATER = 9999
MAX_IDENTITY_ALLOCATION_VALUE = 9999
_GIT_OID = re.compile(r"[0-9a-f]{40,64}")
_TRUSTED_REQUIREMENT_PATH = re.compile(
    r"docs/01\.requirements/(?P<package>[0-9]{4})-[a-z0-9][a-z0-9-]*\.md"
)
_TRUSTED_CHILD_ID = re.compile(
    r"REQ-(?P<package>[0-9]{4})-(?P<kind>FR|NFR|IF)-(?P<number>[0-9]{4})"
)
_TRUSTED_REQUIREMENT_SECTION = re.compile(
    r"(?ms)^##(?P<h3>#)? "
    r"(?P<name>Functional Requirements|Quality Requirements|"
    r"Non-functional Requirements|Interface Requirements)\n"
    r"(?P<body>.*?)(?=^(?(h3)#{1,3}|#{1,2}) |\Z)"
)
_REQUIREMENT_PARENT_SECTION = re.compile(r"(?m)^## (?!#)(?P<name>[^\n]+)$")
_TRUSTED_SECTION_KIND = {
    "Functional Requirements": "FR",
    "Quality Requirements": "NFR",
    "Non-functional Requirements": "NFR",
    "Interface Requirements": "IF",
}


def _trusted_requirement_sections(text: str) -> tuple[re.Match[str], ...]:
    """Return historical H2 groups and current H3 groups under Requirements."""

    from scripts.lib.document_governance.common_document import payload_text

    text = payload_text(text)

    sections: list[re.Match[str]] = []
    parents = tuple(_REQUIREMENT_PARENT_SECTION.finditer(text))
    for section in _TRUSTED_REQUIREMENT_SECTION.finditer(text):
        if (
            section.group("h3") is None
            and section.group("name") == "Quality Requirements"
        ):
            # Only the current H3 form names this group.
            continue
        if section.group("h3") is not None:
            preceding = tuple(
                parent for parent in parents if parent.start() < section.start()
            )
            if not preceding or preceding[-1].group("name") != "Requirements":
                continue
        sections.append(section)
    return tuple(sections)


_TRUSTED_CHILD_SPACE_NAME = re.compile(
    r"REQ-(?P<package>[0-9]{4})\.(?P<kind>FR|NFR|IF)"
)


class RegistryError(ValueError):
    """Raised when the Stage 99 registry cannot be trusted."""


@dataclasses.dataclass(frozen=True, order=True)
class RegistryFinding:
    code: str
    path: str
    message: str


@dataclasses.dataclass(frozen=True)
class IdentitySpace:
    prefix: str
    width: int
    high_water: int
    next_number: int
    current_issued: tuple[int, ...]
    reserved_history: tuple[int, ...]
    child_spaces: Mapping[str, IdentitySpace]


@dataclasses.dataclass(frozen=True)
class RequirementAllocationState:
    high_water: int
    next_number: int
    current_issued: tuple[int, ...]
    reserved_history: tuple[int, ...]


@dataclasses.dataclass(frozen=True)
class RequirementAllocationBaseline:
    source: str
    package_high_water: int
    child_spaces: Mapping[str, RequirementAllocationState]


@dataclasses.dataclass(frozen=True)
class DocumentRegistry:
    source: pathlib.PurePosixPath
    profiles: Mapping[str, Mapping[str, object]]
    template_roles: Mapping[str, Mapping[str, object]]
    lifecycles: Mapping[str, tuple[str, ...]]
    lifecycle_initial_statuses: Mapping[str, str]
    lifecycle_terminal_statuses: Mapping[str, tuple[str, ...]]
    identity_spaces: Mapping[str, IdentitySpace]
    transitions: Mapping[str, Mapping[str, tuple[str, ...]]]
    indexes: Mapping[str, str]
    common: Mapping[str, object]


@functools.lru_cache(maxsize=1)
def _registered_types() -> Mapping[str, str]:
    """Cache the Registry-declared family/kind document type per profile."""

    return MappingProxyType(
        {
            profile_id: str(profile["type"])
            for profile_id, profile in load_registry().profiles.items()
            if isinstance(profile.get("type"), str)
        }
    )


def document_type(profile_id: str) -> str:
    """Return the canonical `family/kind` document type for a Registry profile."""

    return _registered_types()[profile_id]


# Lifecycle generation 8 places each Spec Package by its number. A package
# numbered from `common.package_generations.first_package` on is generation 8
# and follows the core Spec, Plan and Task forms; every earlier package keeps
# the generation 7 form it was recorded in, so none of them migrates.
_PACKAGE_MEMBER = re.compile(r"(?:^|/)docs/03\.specs/([0-9]{4})-[^/]+/")
PACKAGE_FORM_PROFILES = ("spec", "plan", "task")


def corpus_generation(common: Mapping[str, object]) -> object:
    """Return the generation the recorded Spec Packages follow.

    Generation 8 changes no recorded package, so the migration and historical
    admission machinery keeps reading generation 7 from a generation 8
    Registry. Any other Registry answers with its own counter.
    """

    generation = common.get("lifecycle_generation")
    placement = common.get("package_generations")
    if generation == 8 and isinstance(placement, Mapping):
        return placement.get("recorded_generation")
    return generation


def package_generation(
    common: Mapping[str, object], path: str | os.PathLike[str]
) -> object:
    """Return the lifecycle generation of the package that holds a path."""

    placement = common.get("package_generations")
    match = _PACKAGE_MEMBER.search(pathlib.PurePath(path).as_posix())
    if (
        common.get("lifecycle_generation") == 8
        and isinstance(placement, Mapping)
        and match is not None
        and int(match.group(1)) >= int(placement.get("first_package", 0))  # type: ignore[arg-type]
    ):
        return 8
    return corpus_generation(common)


def records_packages(common: Mapping[str, object]) -> bool:
    """Whether a Spec Package can keep a form recorded before generation 8.

    A generation 8 Registry whose first generation 8 package is 1 places every
    package in generation 8, so no reader needs an earlier generation's
    Registry or tables. Any other Registry may hold recorded packages.
    """

    def exact(value: object, expected: int) -> bool:
        # The document is unvalidated here: a bool or float never matches.
        return (
            isinstance(value, int) and not isinstance(value, bool) and value == expected
        )

    placement = common.get("package_generations")
    return not (
        exact(common.get("lifecycle_generation"), 8)
        and isinstance(placement, Mapping)
        and exact(placement.get("first_package"), 1)
    )


def recorded_package_profile(
    common: Mapping[str, object],
    profile_id: str,
    profile: Mapping[str, object],
    path: str | os.PathLike[str],
) -> Mapping[str, object] | None:
    """Return the recorded form a Spec Package member keeps, if it keeps one.

    The profile declares the core form of generation 8; a member of an
    earlier package is read with the sections its generation recorded.
    """

    placement = common.get("package_generations")
    if (
        profile_id not in PACKAGE_FORM_PROFILES
        or not isinstance(placement, Mapping)
        or common.get("lifecycle_generation") != 8
        or _PACKAGE_MEMBER.search(pathlib.PurePath(path).as_posix()) is None
        or package_generation(common, path) == 8
    ):
        return None
    recorded = placement.get("recorded_sections")
    form = recorded.get(profile_id) if isinstance(recorded, Mapping) else None
    if not isinstance(form, Mapping):
        return None
    return MappingProxyType({**profile, **form})


def _declares_provider_binding(profile: Mapping[str, object]) -> bool:
    """A provider runtime owns this surface, so the document type system defers."""

    exceptions = profile.get("exceptions")
    # The registry freeze turns declared lists into tuples, so accept both.
    return isinstance(exceptions, (list, tuple)) and any(
        isinstance(item, Mapping) and item.get("kind") == "provider-owned-binding"
        for item in exceptions
    )


def _trusted_requirement_path_match(path: str) -> re.Match[str] | None:
    """Match current or immutable predecessor Requirement Package paths."""

    current = _TRUSTED_REQUIREMENT_PATH.fullmatch(path)
    if current is not None:
        return current
    from scripts.lib.document_governance.identity_history import (
        match_historical_requirement_path,
    )

    return match_historical_requirement_path(path)


def _read_regular_file(path: pathlib.Path, maximum: int) -> bytes:
    try:
        metadata = path.lstat()
    except OSError as error:
        raise RegistryError(f"cannot stat registry input: {error}") from error
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise RegistryError("registry input must be a regular non-symlink file")
    if metadata.st_size > maximum:
        raise RegistryError("registry input exceeds the byte limit")
    absolute = pathlib.Path(os.path.abspath(path))
    directory_flags = (
        os.O_RDONLY
        | os.O_DIRECTORY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    file_flags = (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | os.O_NONBLOCK
    )
    directory_descriptor = -1
    try:
        directory_descriptor = os.open(absolute.anchor, directory_flags)
        for component in absolute.parts[1:-1]:
            next_descriptor = os.open(
                component,
                directory_flags,
                dir_fd=directory_descriptor,
            )
            os.close(directory_descriptor)
            directory_descriptor = next_descriptor
        descriptor = os.open(
            absolute.name,
            file_flags,
            dir_fd=directory_descriptor,
        )
        try:
            opened = os.fstat(descriptor)
            if not stat.S_ISREG(opened.st_mode):
                raise RegistryError("registry input changed to a non-regular file")
            data = os.read(descriptor, maximum + 1)
        finally:
            os.close(descriptor)
    except OSError as error:
        raise RegistryError(f"cannot read registry input: {error}") from error
    finally:
        if directory_descriptor >= 0:
            os.close(directory_descriptor)
    if len(data) > maximum:
        raise RegistryError("registry input exceeds the byte limit")
    return data


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise RegistryError(f"duplicate JSON member: {key}")
        result[key] = value
    return result


def _parse_json(path: pathlib.Path, maximum: int) -> object:
    try:
        source = _read_regular_file(path, maximum).decode("utf-8")
    except UnicodeError as error:
        raise RegistryError("registry input must be UTF-8") from error
    try:
        raw = json.loads(source, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, RecursionError, RegistryError) as error:
        raise RegistryError(f"invalid registry JSON: {error}") from error
    _require_bounded_depth(raw)
    return raw


def load_registry_document(
    path: pathlib.Path = DEFAULT_REGISTRY,
) -> Mapping[str, object]:
    """Load one bounded Registry JSON document without interpreting its contract."""

    raw = _parse_json(path, MAX_REGISTRY_BYTES)
    if not isinstance(raw, Mapping):
        raise RegistryError("registry document must be a mapping")
    return raw


def load_registry_document_at_revision(
    revision: str,
    *,
    root: pathlib.Path = ROOT,
) -> Mapping[str, object]:
    """Load the exact regular Registry blob owned by one committed revision."""

    return _load_json_document_at_revision(
        revision,
        "docs/99.templates/registry.json",
        root=root,
    )


def _load_json_document_at_revision(
    revision: str,
    relative_path: str,
    *,
    root: pathlib.Path = ROOT,
) -> Mapping[str, object]:
    """Load one exact bounded regular JSON blob from a committed revision."""

    if (
        not revision
        or revision.startswith("-")
        or any(ord(character) < 32 for character in revision)
    ):
        raise RegistryError("trusted Registry revision is invalid")
    resolved = (
        _verified_commit(revision, root)
        if _GIT_OID.fullmatch(revision)
        else _resolve_commit(revision, root)
    )
    source = _checked_json_blob(_blob_at(resolved, relative_path, root), root)
    # A fresh object per call: callers may keep or change what they receive.
    raw = json.loads(source, object_pairs_hook=_unique_object)
    if not isinstance(raw, Mapping):
        raise RegistryError("historical JSON document must be a mapping")
    return raw


def _resolve_commit(revision: str, root: pathlib.Path) -> str:
    resolved = _git_read(
        ["rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}"],
        root=root,
    ).strip()
    if _GIT_OID.fullmatch(resolved) is None:
        raise RegistryError("trusted Registry revision did not resolve to a commit")
    return resolved


# The caches below are keyed only by immutable Git object names, so one run
# reads each historical blob once; a moving ref name is resolved every call.
@functools.lru_cache(maxsize=256)
def _verified_commit(revision: str, root: pathlib.Path) -> str:
    return _resolve_commit(revision, root)


@functools.lru_cache(maxsize=1024)
def _blob_at(commit: str, relative_path: str, root: pathlib.Path) -> str:
    listing = _git_read(["ls-tree", "-z", commit, "--", relative_path], root=root)
    entries = [entry for entry in listing.split("\0") if entry]
    if len(entries) != 1:
        raise RegistryError("trusted revision must contain one JSON blob")
    match = re.fullmatch(
        r"(?P<mode>[0-7]{6}) (?P<type>[a-z]+) "
        rf"(?P<oid>[0-9a-f]{{40,64}})\t{re.escape(relative_path)}",
        entries[0],
    )
    if (
        match is None
        or match.group("mode") not in {"100644", "100755"}
        or match.group("type") != "blob"
    ):
        raise RegistryError("trusted revision contains a non-regular JSON object")
    return match.group("oid")


@functools.lru_cache(maxsize=64)
def _checked_json_blob(oid: str, root: pathlib.Path) -> str:
    """The blob text, once it parsed as unique-key JSON within the depth bound."""
    source = _git_read(["cat-file", "blob", oid], root=root)
    try:
        raw = json.loads(source, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, RecursionError, RegistryError) as error:
        raise RegistryError(f"invalid historical JSON: {error}") from error
    _require_bounded_depth(raw)
    return source


def validate_registry_at_revision(
    revision: str,
    *,
    root: pathlib.Path = ROOT,
) -> tuple[RegistryFinding, ...]:
    """Validate a Registry blob against the schema committed beside it."""

    raw = load_registry_document_at_revision(revision, root=root)
    try:
        schema = _load_json_document_at_revision(
            revision,
            "docs/99.templates/01.contracts/document-profile.schema.json",
            root=root,
        )
    except RegistryError as error:
        # A revision before the numbered-folder cutover keeps its schema in the
        # unnumbered folder; only an absent numbered schema falls back, so a
        # malformed one is still reported.
        if str(error) != "trusted revision must contain one JSON blob":
            raise
        schema = _load_json_document_at_revision(
            revision,
            "docs/99.templates/contracts/document-profile.schema.json",
            root=root,
        )

    def owner_exists(path: str) -> bool:
        # A relation owner exists now or in the revision the Registry came from.
        return (ROOT / path).is_file() or (
            subprocess.run(
                ["git", "cat-file", "-e", f"{revision}:{path}"],
                cwd=root,
                capture_output=True,
                check=False,
            ).returncode
            == 0
        )

    return validate_registry(raw, profile_schema=schema, owner_exists=owner_exists)


def _require_bounded_depth(value: object, depth: int = 0) -> None:
    if depth > MAX_JSON_DEPTH:
        raise RegistryError("registry JSON exceeds the depth limit")
    if isinstance(value, Mapping):
        for item in value.values():
            _require_bounded_depth(item, depth + 1)
    elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for item in value:
            _require_bounded_depth(item, depth + 1)


def _freeze(value: object) -> object:
    if isinstance(value, Mapping):
        return MappingProxyType(
            {str(key): _freeze(item) for key, item in value.items()}
        )
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return tuple(_freeze(item) for item in value)
    return value


def _identity_space(raw: Mapping[str, object]) -> IdentitySpace:
    children = raw.get("child_spaces", {})
    if not isinstance(children, Mapping):
        raise RegistryError("identity child_spaces must be a mapping")
    return IdentitySpace(
        prefix=str(raw["prefix"]),
        width=int(raw["width"]),
        high_water=int(raw["high_water"]),
        next_number=int(raw["next_number"]),
        current_issued=tuple(int(number) for number in raw.get("current_issued", ())),
        reserved_history=tuple(
            int(number) for number in raw.get("reserved_history", ())
        ),
        child_spaces=MappingProxyType(
            {
                str(name): _identity_space(child)
                for name, child in children.items()
                if isinstance(child, Mapping)
            }
        ),
    )


def _template_dictionary_findings(raw: Mapping[str, object]) -> list[RegistryFinding]:
    """Every key and column a TemplateDefinition reports needs its dictionary entry."""

    common = raw.get("common")
    roles = raw.get("template_roles")
    profiles = raw.get("profiles")
    if not (
        isinstance(common, Mapping)
        and isinstance(roles, Mapping)
        and isinstance(profiles, list)
    ):
        return []
    by_id = {
        profile.get("id"): profile
        for profile in profiles
        if isinstance(profile, Mapping)
    }
    keys = common.get("frontmatter_key_definitions", {})
    columns = common.get("table_column_definitions", {})
    findings: list[RegistryFinding] = []
    # A historical Registry predates TemplateDefinition; only a role that
    # carries the authored fields is held to the dictionaries.
    defined = [
        (role, definition)
        for role, definition in roles.items()
        if isinstance(definition, Mapping) and "purpose" in definition
    ]
    if not defined:
        return []
    for role, definition in defined:
        for profile_id in definition.get("profiles", ()):
            profile = by_id.get(profile_id, {})
            for field in (
                "required_frontmatter",
                "optional_frontmatter",
            ):
                for key in profile.get(field, ()):
                    if key not in keys:
                        findings.append(
                            RegistryFinding(
                                "template-key-undefined",
                                f"template_roles.{role}",
                                str(key),
                            )
                        )
    for contract in (
        "evidence_columns",
        "plan_columns",
        "criterion_acceptance_columns",
        "readme_documents_columns",
        "readme_documents_optional_columns",
    ):
        for column in common.get(contract, ()):
            if column not in columns:
                findings.append(
                    RegistryFinding(
                        "template-column-undefined", f"common.{contract}", str(column)
                    )
                )
    return findings


def _relation_contract_findings(
    common: Mapping[str, object],
    profiles: Sequence[Mapping[str, object]] = (),
    owner_exists: Callable[[str], bool] | None = None,
) -> list[RegistryFinding]:
    """Check the DOC-07 link types and DOC-09 relations beyond their schema.

    The schema pins every value the policy tables fix; this resolves every
    writer against the frontmatter keys and link types (optionally scoped as
    `profile:ref`), registered profile H3 sections (`profile:H2/H3`), a
    registered section with no registered subsection (`profile:H2`, as the
    product decision sections are) and relation IDs the Registry declares and
    rejects a relation derived from itself.
    """

    names = ("link_types", "link_profiles", "document_relations")
    missing = [name for name in names if not isinstance(common.get(name), Mapping)]
    if missing:
        return [
            RegistryFinding(
                "relation-contract-missing",
                f"common.{name}",
                "the link and relation contract is required",
            )
            for name in missing
        ]
    keys = set(common.get("frontmatter_order", ()))
    relations = common["document_relations"]
    ids = [relation["id"] for relation in relations.values()]
    link_types = set(common["link_types"])
    known = {
        # A writer may be scoped to one profile as `profile:ref`.
        "frontmatter": keys
        | {
            f"{profile.get('id')}:{key}"
            for profile in profiles
            for key in (
                *profile.get("required_frontmatter", ()),
                *profile.get("optional_frontmatter", ()),
            )
        },
        "link": link_types
        | {
            f"{profile.get('id')}:{name}" for profile in profiles for name in link_types
        },
        "section": {
            f"{profile.get('id')}:{section}/{subsection}"
            for profile in profiles
            for form in (profile, *_recorded_forms(common, profile.get("id")))
            for field in ("required_subsections", "optional_subsections")
            for section, children in (form.get(field) or {}).items()
            for subsection in children
        }
        | {
            f"{profile.get('id')}:{section}"
            for profile in profiles
            for field in ("required_sections", "optional_sections")
            for section in profile.get(field) or ()
            if section
            not in {
                *(profile.get("required_subsections") or {}),
                *(profile.get("optional_subsections") or {}),
            }
        },
        "derived": set(ids),
    }
    findings: list[RegistryFinding] = []

    def invalid(location: str, message: str) -> None:
        findings.append(RegistryFinding("relation-contract-invalid", location, message))

    for name, relation in relations.items():
        location = f"common.document_relations.{name}"
        for writer in relation["writers"]:
            if writer["ref"] not in known.get(writer["kind"], ()):
                invalid(location, f"unknown {writer['kind']} writer {writer['ref']}")
            if writer["kind"] == "derived" and writer["ref"] == relation["id"]:
                invalid(location, "a relation cannot be derived from itself")
        exists = owner_exists or (lambda path: (ROOT / path).is_file())
        if not exists(relation["owner"]):
            invalid(location, f"owner {relation['owner']} is not a file")
        if not set(relation.get("retained_reverse_fields", ())) <= keys:
            invalid(location, "a retained reverse field must be a frontmatter key")
    return findings


# The generation 7 Spec, Plan and Task sections that every package numbered
# before generation 8 keeps. They are pinned here as the common columns are,
# so the recorded form cannot drift while the profiles carry the core form.
RECORDED_PACKAGE_SECTIONS: Mapping[str, Mapping[str, object]] = MappingProxyType(
    {
        "spec": {
            "required_sections": [
                "Overview",
                "Scope",
                "Behavior Contract",
                "Acceptance Criteria",
                "References",
            ],
            "required_subsections": {
                "Overview": ["Intent", "Owning Requirements"],
                "Scope": ["In Scope", "Non-goals"],
                "Behavior Contract": ["Normal Behavior", "Failure and Edge Cases"],
                "Acceptance Criteria": ["Criteria", "Evidence Requirements"],
                "References": ["Normative and Evidence", "Historical and Navigation"],
            },
        },
        "plan": {
            "required_sections": [
                "Overview",
                "Dependencies",
                "Implementation Strategy",
                "Verification Plan",
                "Risks",
                "Promotion Map",
            ],
            "required_subsections": {
                "Overview": ["Goal and Boundary", "Assumptions"],
                "Dependencies": ["Prerequisites", "Dependency Order"],
                "Implementation Strategy": ["Work Breakdown", "Change and Rollback"],
                "Verification Plan": ["Verification Matrix", "Stage Placement"],
                "Risks": ["Risks and Mitigations", "Escalation"],
                "Promotion Map": ["Durable Meaning", "Owner and Receipt"],
            },
        },
        "task": {
            "required_sections": [
                "Scope",
                "Execution Log",
                "Verification Evidence",
                "Acceptance Decision",
                "Handoff",
            ],
            "required_subsections": {
                "Scope": ["Objective and Parent", "Inputs and Authority"],
                "Execution Log": ["Work Performed", "Blockers and Decisions"],
                "Verification Evidence": ["Results", "Resolution Links"],
                "Acceptance Decision": ["Criterion Decisions", "Remaining Conditions"],
                "Handoff": ["Promotion Receipt", "Next Owner"],
            },
        },
    }
)


# The core column each recorded column reads, pinned like the recorded form.
# A recorded Check reads Method and Command together, so two observations
# without a Command differ by Method. The first generation 8 package is data:
# `package_generations.first_package` (a package number, as the schema says)
# says where the recorded packages end.
CORE_PACKAGE_COLUMNS: Mapping[str, object] = MappingProxyType(
    {
        "plan_columns": [
            "Work Unit",
            "Acceptance",
            "Outcome",
            "Depends On",
            "Owner",
            "Checks",
        ],
        "evidence_columns": [
            "Evidence ID",
            "Criteria",
            "Work Unit",
            ["Method", "Command"],
            "Input",
            "Result",
            "Location",
            "Required",
            "Resolves",
        ],
        "criterion_acceptance_columns": [
            "Criterion",
            "Acceptance",
            "Evidence",
            "Decision",
            "Current Owner",
        ],
        "execution_items": ["Item", "Work Unit", None, "Owner", "Status", "Blocker"],
    }
)


def _recorded_forms(
    common: object, profile_id: object
) -> tuple[Mapping[str, object], ...]:
    placement = (
        common.get("package_generations") if isinstance(common, Mapping) else None
    )
    recorded = (
        placement.get("recorded_sections") if isinstance(placement, Mapping) else None
    )
    form = recorded.get(profile_id) if isinstance(recorded, Mapping) else None
    return (form,) if isinstance(form, Mapping) else ()


def _package_generation_findings(
    common: Mapping[str, object], spaces: object = None
) -> list[RegistryFinding]:
    """Generation 8 places packages by number and keeps the recorded form.

    The first generation 8 package is data, but it cannot lie beyond the next
    Spec number: every package numbered before it is a recorded one, so it
    starts no later than the Spec space allows (1 on the P17 root).
    """

    def invalid(key: str, message: str) -> RegistryFinding:
        return RegistryFinding(
            "common-contract-invalid", f"common.package_generations{key}", message
        )

    placement = common.get("package_generations")
    if not isinstance(placement, Mapping):
        return [invalid("", "generation 8 requires package_generations")]
    findings: list[RegistryFinding] = []
    if placement.get("recorded_generation") != 7:
        findings.append(
            invalid(".recorded_generation", "generation 8 records generation 7")
        )
    if placement.get("recorded_sections") != RECORDED_PACKAGE_SECTIONS:
        findings.append(
            invalid(".recorded_sections", "the recorded generation 7 form is pinned")
        )
    if placement.get("core_columns") != CORE_PACKAGE_COLUMNS:
        findings.append(
            invalid(
                ".core_columns", "the core column of each recorded column is pinned"
            )
        )
    spec = spaces.get("spec") if isinstance(spaces, Mapping) else None
    first, next_number = (
        placement.get("first_package"),
        spec.get("next_number") if isinstance(spec, Mapping) else None,
    )
    if isinstance(first, int) and isinstance(next_number, int) and first > next_number:
        findings.append(
            invalid(
                ".first_package",
                f"generation 8 starts no later than the next Spec {next_number}",
            )
        )
    return findings


def _validate_section_forms(
    raw: Mapping[str, object], findings: list[RegistryFinding]
) -> None:
    """Bind each `common` heading value to a section its profile registers.

    The heading values stay pinned per generation; `section_forms` says where
    each one sits in the common form. A Registry without it predates the
    binding and is not checked here; the reader needs it for current documents.
    """

    common = raw.get("common")
    forms = common.get("section_forms") if isinstance(common, Mapping) else None
    if not isinstance(forms, Mapping):
        return
    nested = (
        ("execution_items", "section"),
        ("task_lifecycle_events", "section"),
        ("incident_closure", "corrective_section"),
    )
    values = [
        common.get(key)
        for key in (
            "spec_section",
            "plan_section",
            "task_section",
            "criterion_acceptance_section",
        )
    ] + [
        common[key].get(field)
        for key, field in nested
        if isinstance(common.get(key), Mapping)
    ]
    headings = {value for value in values if isinstance(value, str)}
    profiles = {
        profile.get("id"): profile
        for profile in raw.get("profiles", ())  # type: ignore[union-attr]
        if isinstance(profile, Mapping)
    }
    for heading in sorted(headings ^ set(forms)):
        problem = "unbound" if heading in headings else "names no common heading"
        findings.append(
            RegistryFinding(
                "common-section-form", "common.section_forms", f"{heading}: {problem}"
            )
        )
    for heading, form in sorted(forms.items()):
        if heading not in headings or not isinstance(form, Mapping):
            continue
        profile = profiles.get(form.get("profile"), {})
        section, subsection = form.get("section"), form.get("subsection")
        # A heading value binds a section of the current form or, for a Spec
        # Package profile, of the recorded form its earlier packages keep.
        candidates = [profile, *_recorded_forms(common, form.get("profile"))]
        if not any(
            section in candidate.get("required_sections", ())
            and (
                subsection
                in (candidate.get("required_subsections") or {}).get(section, ())
                if subsection is not None
                else section == heading
            )
            for candidate in candidates
        ):
            findings.append(
                RegistryFinding(
                    "common-section-form",
                    f"common.section_forms.{heading}",
                    "not a registered section of its profile",
                )
            )


NEVER_RETIRE_LIFECYCLES = frozenset({"incident", "postmortem"})


def _names_release_role(*values: object) -> bool:
    """documentation-protocol.md Release Evidence Boundary: a name token
    `release` or `releases` marks a Release role; other names are a review."""

    return any(
        {"release", "releases"} & set(re.split(r"[^a-z0-9]+", value.lower()))
        for value in values
        if isinstance(value, str)
    )


# H-12: a Release role is rejected under any name. Besides the name tokens, a
# profile is a Release role when its section names carry release semantics:
# a release token, or the retired Release shape (artifacts, rollout, approvals
# and outcome). A runbook's Rollback and Outcome stay two groups.
_RELEASE_SHAPE_GROUPS = (
    frozenset({"artifact", "artifacts"}),
    frozenset({"rollout", "rollback", "deploy", "deployment", "promotion"}),
    frozenset({"approval", "approvals"}),
    frozenset({"outcome", "outcomes"}),
)


def _section_names(profile: Mapping[str, object]) -> list[str]:
    names: list[str] = []
    for key in ("required_sections", "optional_sections"):
        value = profile.get(key)
        if isinstance(value, (list, tuple)):
            names.extend(item for item in value if isinstance(item, str))
    for key in ("required_subsections", "optional_subsections"):
        value = profile.get(key)
        if isinstance(value, Mapping):
            for parent, children in value.items():
                names.append(str(parent))
                if isinstance(children, (list, tuple)):
                    names.extend(item for item in children if isinstance(item, str))
    return names


def _declares_release_semantics(profile: Mapping[str, object]) -> bool:
    names = _section_names(profile)
    values = profile.get("frontmatter_values")
    if isinstance(values, Mapping):
        names.extend(item for item in values.values() if isinstance(item, str))
    if _names_release_role(*names):
        return True
    tokens = {
        token for name in names for token in re.split(r"[^a-z0-9]+", name.lower())
    }
    return sum(bool(group & tokens) for group in _RELEASE_SHAPE_GROUPS) >= 3


def _declares_reachable_dispositions(schema: Mapping[str, object]) -> bool:
    defs = schema.get("$defs")
    return isinstance(defs, Mapping) and "dispositionStatusList" in defs


def _reachable_statuses(lifecycle: object) -> set[str]:
    if not isinstance(lifecycle, Mapping):
        return set()
    start = lifecycle.get("initial_status")
    edges = lifecycle.get("transitions")
    if not isinstance(start, str) or not isinstance(edges, Mapping):
        return set()
    seen, stack = {start}, [start]
    while stack:
        targets = edges.get(stack.pop())
        for status in targets if isinstance(targets, list) else ():
            if isinstance(status, str) and status not in seen:
                seen.add(status)
                stack.append(status)
    return seen


def _disposition_reachability_findings(
    raw: Mapping[str, object], entries: Mapping[str, object]
) -> list[RegistryFinding]:
    """documentation-protocol.md Retention by status: list only reachable
    statuses, and none for an Incident or Postmortem lifecycle."""

    lifecycles = raw.get("lifecycles")
    lifecycles = lifecycles if isinstance(lifecycles, Mapping) else {}
    profile_lifecycles = {
        profile.get("id"): profile.get("lifecycle_id")
        for profile in raw.get("profiles", ())
        if isinstance(profile, Mapping)
    }
    findings: list[RegistryFinding] = []
    for profile_id, states in entries.items():
        if not isinstance(states, list):
            continue
        location = f"common.archive_retention.disposition_entry_statuses.{profile_id}"
        lifecycle_id = profile_lifecycles.get(profile_id)
        if lifecycle_id in NEVER_RETIRE_LIFECYCLES and states:
            findings.append(
                RegistryFinding(
                    "archive-disposition-never-retire",
                    location,
                    f"a {lifecycle_id} record never retires; list no status",
                )
            )
            continue
        unreachable = sorted(
            set(states) - _reachable_statuses(lifecycles.get(lifecycle_id))
        )
        if unreachable:
            findings.append(
                RegistryFinding(
                    "archive-disposition-unreachable",
                    location,
                    f"lifecycle {lifecycle_id} cannot reach {', '.join(unreachable)}",
                )
            )
    return findings


_TERM_ID = re.compile(r"\bTERM-[A-Z][A-Z0-9-]*\b")


def vocabulary_contract_findings(
    common: Mapping[str, object], glossary_text: str
) -> list[RegistryFinding]:
    """Compare the glossary's common rows with the pinned vocabulary contract.

    Checks Term ID set, order, Term name and Contract Version, and that no
    common Term ID appears under Local Extensions. Meaning is a review.
    """

    from .common_document import payload_text
    from .metadata.heading import _markdown_unfenced_lines

    glossary_text = payload_text(glossary_text)

    contract = common.get("vocabulary_contract")
    if not isinstance(contract, Mapping):
        return [RegistryFinding("vocabulary-contract-missing", "common", "")]
    path = str(contract.get("glossary_path", ""))
    expected = [(str(t["term_id"]), str(t["term"])) for t in contract["terms"]]
    if len({term_id for term_id, _ in expected}) != len(expected):
        return [
            RegistryFinding(
                "vocabulary-contract-duplicate", "common.vocabulary_contract", ""
            )
        ]
    sections: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in _markdown_unfenced_lines(glossary_text):
        if line.startswith("## "):
            current = sections.setdefault(line[3:].strip(), [])
        elif current is not None:
            current.append(line)
    table = sections.get("Repository Vocabulary")
    if table is None:
        return [
            RegistryFinding(
                "vocabulary-table-missing", path, "## Repository Vocabulary not found"
            )
        ]

    def cells(line: str) -> list[str]:
        return [cell.strip() for cell in line.strip().strip("|").split("|")]

    header = next((cells(line) for line in table if line.startswith("| Term ID")), [])
    rows = [cells(line) for line in table if line.startswith("| TERM-")]
    found = [(row[0], row[1] if len(row) > 1 else "") for row in rows]
    names = dict(expected)
    findings: list[RegistryFinding] = []
    # The template's registered table owns the header; each common row must
    # fill it, and the shared contract's Korean label must not be empty.
    korean = header.index("Korean") if "Korean" in header else None
    if korean is None:
        findings.append(
            RegistryFinding("vocabulary-korean-missing", path, "no Korean column")
        )
    for row in rows:
        if len(row) != len(header):
            findings.append(
                RegistryFinding(
                    "vocabulary-row-width",
                    path,
                    f"{row[0]} has {len(row)} cells, header has {len(header)}",
                )
            )
        elif korean is not None and not row[korean]:
            findings.append(RegistryFinding("vocabulary-korean-missing", path, row[0]))
    for term_id in sorted(set(names) - {row[0] for row in found}):
        findings.append(RegistryFinding("vocabulary-term-missing", path, term_id))
    for term_id, term in found:
        if term_id not in names:
            findings.append(
                RegistryFinding("vocabulary-term-unregistered", path, term_id)
            )
        elif term != names[term_id]:
            findings.append(
                RegistryFinding(
                    "vocabulary-term-name",
                    path,
                    f"{term_id} is {term!r}, contract says {names[term_id]!r}",
                )
            )
    common_ids = [term_id for term_id, _ in found if term_id in names]
    if common_ids != [term_id for term_id, _ in expected if term_id in common_ids]:
        findings.append(
            RegistryFinding(
                "vocabulary-term-order", path, "rows differ from contract order"
            )
        )
    version = str(contract["version"])
    for row in rows:
        if row[0] in names and row[-1] != version:
            findings.append(
                RegistryFinding(
                    "vocabulary-contract-version", path, f"{row[0]} cites {row[-1]}"
                )
            )
    shadowed = set(_TERM_ID.findall("\n".join(sections.get("Local Extensions", ()))))
    for term_id in sorted(shadowed & set(names)):
        findings.append(RegistryFinding("vocabulary-local-shadow", path, term_id))
    return findings


# Keyed by the exact schema text: one run validates many Registry variants
# against the same schema.
@functools.lru_cache(maxsize=32)
def _is_draft_2020_12(schema: str) -> bool:
    try:
        Draft202012Validator.check_schema(json.loads(schema))
    except SchemaError:
        return False
    return True


def validate_registry(
    raw: Mapping[str, object],
    *,
    profile_schema: Mapping[str, object] | None = None,
    trusted_requirement_baseline: RequirementAllocationBaseline | None = None,
    allow_requirement_allocation_transition: bool = False,
    owner_exists: Callable[[str], bool] | None = None,
) -> tuple[RegistryFinding, ...]:
    """Return deterministic schema and semantic findings for ``raw``."""

    findings: list[RegistryFinding] = []
    if profile_schema is None:
        try:
            schema = _parse_json(DEFAULT_PROFILE_SCHEMA, MAX_SCHEMA_BYTES)
        except RegistryError as error:
            return (RegistryFinding("schema-unavailable", "$", str(error)),)
    else:
        schema = profile_schema
    if not isinstance(schema, Mapping):
        return (
            RegistryFinding("schema-invalid", "$", "profile schema is not a mapping"),
        )
    if not _is_draft_2020_12(json.dumps(schema, default=dict)):
        return (
            RegistryFinding(
                "schema-invalid", "$", "profile schema is not valid Draft 2020-12"
            ),
        )
    validator = Draft202012Validator(schema)
    for error in sorted(
        validator.iter_errors(raw), key=lambda item: tuple(map(str, item.path))
    ):
        location = ".".join(map(str, error.path)) or "$"
        findings.append(RegistryFinding("schema-invalid", location, error.message))
    if findings:
        spaces = raw.get("identity_spaces")
        if isinstance(spaces, Mapping):
            _validate_identity_space_bounds(spaces, "identity_spaces", findings)
        return tuple(sorted(set(findings)))
    common = raw.get("common")
    generation = (
        common.get("lifecycle_generation") if isinstance(common, Mapping) else None
    )
    if generation in {5, 6, 7, 8}:
        exact_common = {
            "contract_id": "SDLC-COMMON-v4" if generation == 5 else "SDLC-COMMON-v5",
            "spec_section": "Acceptance Criteria",
            "plan_section": "Work Breakdown",
            "task_section": "Evidence",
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
            "evidence_columns": (
                "Evidence",
                "Criteria",
                "Work Unit",
                "Check",
                "Input",
                "Result",
                "Location",
                "Acceptance" if generation == 5 else "Resolves",
            ),
            "plan_columns": (
                "Work Unit",
                "Criteria",
                "Work",
                "Dependencies",
                "Task",
                "Verification",
            ),
        }
        if generation >= 6:
            exact_common["criterion_acceptance_section"] = "Criterion Acceptance"
            exact_common["criterion_acceptance_columns"] = (
                "Criterion",
                "Acceptance",
                "Evidence",
                "Decision",
            )
        if generation in {7, 8}:
            exact_common.update(
                contract_id="SDLC-COMMON-r10-local-v1",
                result_domain=(
                    "PASS",
                    "FAIL",
                    "ERROR",
                    "NOT_RUN",
                    "CANCELLED",
                    "NOT_APPLICABLE",
                ),
                evidence_columns=(
                    "Evidence",
                    "Criteria",
                    "Work Unit",
                    "Check",
                    "Input",
                    "Result",
                    "Location",
                    "Required",
                    "Resolves",
                ),
                criterion_acceptance_columns=(
                    "Criterion",
                    "Acceptance",
                    "Evidence",
                    "Decision",
                    "Current Owner",
                ),
            )
        for key, expected in exact_common.items():
            value = common.get(key)
            valid = value == expected or (
                isinstance(expected, tuple) and value == list(expected)
            )
            if not valid:
                findings.append(
                    RegistryFinding(
                        "common-contract-invalid",
                        f"common.{key}",
                        f"generation {generation} requires the canonical {key}",
                    )
                )
    if generation == 8:
        findings.extend(
            _package_generation_findings(common, raw.get("identity_spaces"))
        )
    # A historical Registry is checked against its own committed schema, which
    # predates the relation contract; require it only where the schema has it.
    if "document_relations" in schema.get("properties", {}).get("common", {}).get(
        "properties", {}
    ):
        findings.extend(
            _relation_contract_findings(
                raw.get("common", {}), raw.get("profiles", ()), owner_exists
            )
        )
    contract = raw.get("common", {}).get("archive_retention")
    if isinstance(contract, Mapping):
        expected = {
            profile["id"]
            for profile in raw["profiles"]
            if profile.get("frontmatter_policy") == "required"
            and not profile["id"].startswith("archive-")
        }
        entries = contract["disposition_entry_statuses"]
        allowed = set(raw["common"]["allowed_statuses"])
        # The current schema names the reachability contract; a historical
        # Registry, checked against its own schema, keeps the older rule.
        reachable_only = _declares_reachable_dispositions(schema)
        if reachable_only:
            findings.extend(_disposition_reachability_findings(raw, entries))
        if set(entries) != expected or any(
            (not states and not reachable_only)
            or len(set(states)) != len(states)
            or not set(states) <= allowed
            for states in entries.values()
        ):
            findings.append(
                RegistryFinding(
                    "archive-disposition-contract-invalid",
                    "common.archive_retention.disposition_entry_statuses",
                    "Every governed current profile needs a disposition entry of unique allowed states",
                )
            )
    profiles = raw.get("profiles")
    profile_ids: list[str] = []
    profile_types: list[str] = []
    profile_lifecycles: dict[str, object] = {}
    profile_entries: list[tuple[int, Mapping[str, object]]] = []
    if isinstance(profiles, list):
        for index, profile in enumerate(profiles):
            if not isinstance(profile, Mapping):
                continue
            profile_entries.append((index, profile))
            profile_id = profile.get("id")
            profile_type = profile.get("type")
            if isinstance(profile_type, str):
                profile_types.append(profile_type)
            if isinstance(profile_id, str):
                profile_ids.append(profile_id)
                profile_lifecycles[profile_id] = profile.get("lifecycle_id")
            if _declares_release_semantics(profile) or _names_release_role(
                *(
                    profile.get(key)
                    for key in ("id", "type", "template_id", "path_pattern")
                ),
                *(
                    value
                    for key in ("additional_path_patterns", "additional_paths")
                    for value in (
                        profile.get(key)
                        if isinstance(profile.get(key), (list, tuple))
                        else ()
                    )
                ),
            ):
                findings.append(
                    RegistryFinding(
                        "retired-profile",
                        f"profiles.{index}",
                        "a release name token marks a Release role, which is not a document role",
                    )
                )
            path_pattern = profile.get("path_pattern")
            if isinstance(path_pattern, str) and not _safe_path_pattern(path_pattern):
                findings.append(
                    RegistryFinding(
                        "path-pattern-invalid", f"profiles.{index}", path_pattern
                    )
                )
            extra_patterns = profile.get("additional_path_patterns", ())
            if isinstance(extra_patterns, (list, tuple)):
                for extra in extra_patterns:
                    if isinstance(extra, str) and (
                        not _safe_path_pattern(extra) or "*" in extra or "?" in extra
                    ):
                        findings.append(
                            RegistryFinding(
                                "path-pattern-invalid", f"profiles.{index}", extra
                            )
                        )
                valid_patterns = profile_path_patterns(profile)
                for offset, pattern in enumerate(valid_patterns):
                    if any(
                        _path_patterns_overlap(pattern, other)
                        for other in valid_patterns[offset + 1 :]
                    ):
                        findings.append(
                            RegistryFinding(
                                "profile-path-overlap",
                                f"profiles.{index}",
                                "one profile has intersecting path patterns",
                            )
                        )
            artifact_pattern = profile.get("artifact_id_pattern")
            if isinstance(artifact_pattern, str) and not _safe_artifact_pattern(
                artifact_pattern
            ):
                findings.append(
                    RegistryFinding(
                        "artifact-pattern-invalid",
                        f"profiles.{index}",
                        artifact_pattern,
                    )
                )
    _validate_section_forms(raw, findings)
    duplicates = sorted({name for name in profile_ids if profile_ids.count(name) > 1})
    for name in duplicates:
        findings.append(RegistryFinding("profile-duplicate", "profiles", name))
    duplicate_types = sorted(
        {name for name in profile_types if profile_types.count(name) > 1}
    )
    for name in duplicate_types:
        owners = [
            profile for _, profile in profile_entries if profile.get("type") == name
        ]
        if name == "common/readme" and all(
            profile.get("lifecycle_id") == "navigation"
            and profile.get("identity_relation") == "none"
            and profile.get("artifact_id_pattern") is None
            for profile in owners
        ):
            continue
        shared_contract = {
            (
                profile.get("lifecycle_id"),
                profile.get("frontmatter_policy"),
                tuple(profile.get("required_frontmatter", ())),
                tuple(profile.get("required_sections", ())),
            )
            for profile in owners
        }
        if len(shared_contract) == 1:
            continue
        findings.append(RegistryFinding("profile-type-duplicate", "profiles", name))
    frozen_profiles = _frozen_profiles(raw.get("common"))
    for left_offset, (left_index, left) in enumerate(profile_entries):
        left_id = left.get("id")
        left_pattern = left.get("path_pattern")
        if (
            not isinstance(left_id, str)
            or left_id in FALLBACK_PROFILE_IDS
            or not isinstance(left_pattern, str)
        ):
            continue
        for right_index, right in profile_entries[left_offset + 1 :]:
            right_id = right.get("id")
            right_pattern = right.get("path_pattern")
            if (
                not isinstance(right_id, str)
                or right_id in FALLBACK_PROFILE_IDS
                or not isinstance(right_pattern, str)
            ):
                continue
            if _declares_provider_binding(left) or _declares_provider_binding(right):
                # A provider-owned binding is a narrower runtime-owned surface
                # inside a generic document route; its runtime owner resolves it.
                continue
            if left_id in frozen_profiles or right_id in frozen_profiles:
                # A02B: a frozen profile owns only the enumerated documents of
                # folder_identity_contract; classify_path routes those to it
                # and every other path to the current profile.
                continue
            if _literal_name_wins(left_pattern, right_pattern):
                continue
            if any(
                _path_patterns_overlap(a, b)
                for a in profile_path_patterns(left)
                for b in profile_path_patterns(right)
            ):
                findings.append(
                    RegistryFinding(
                        "profile-path-overlap",
                        f"profiles.{left_index},profiles.{right_index}",
                        f"profiles {left_id} and {right_id} can own the same path",
                    )
                )
    known_profiles = set(profile_ids)
    additional_owners: dict[str, str] = {}
    for index, profile in profile_entries:
        additional = profile.get("additional_paths", ())
        if not isinstance(additional, (list, tuple)):
            continue
        for path in additional:
            if (
                not isinstance(path, str)
                or not _registry_owned_root(path)
                or not _safe_path_pattern(path)
                or "{" in path
                or "}" in path
                or profile.get("identity_relation") != "none"
            ):
                findings.append(
                    RegistryFinding(
                        "additional-path-invalid",
                        f"profiles.{index}",
                        "additional paths must be exact safe identity-free routes",
                    )
                )
                continue
            owners = [
                other.get("id")
                for _, other in profile_entries
                if other.get("id") != "unsupported"
                and any(
                    path_matches_pattern(path, pattern)
                    for pattern in profile_path_patterns(other)
                )
            ]
            if owners or path in additional_owners:
                findings.append(
                    RegistryFinding("profile-path-overlap", f"profiles.{index}", path)
                )
            additional_owners[path] = str(profile.get("id"))
    roles = raw.get("template_roles")
    known_roles = set(roles) if isinstance(roles, Mapping) else set()
    role_sources: list[str] = []
    if isinstance(roles, Mapping):
        for role, definition in roles.items():
            if not isinstance(definition, Mapping):
                continue
            if _names_release_role(
                role,
                *(
                    definition.get(key)
                    for key in ("source", "purpose", "responsibility", "applicability")
                ),
            ):
                findings.append(
                    RegistryFinding(
                        "retired-profile",
                        f"template_roles.{role}",
                        "a release name token marks a Release role, which is not a document role",
                    )
                )
            extra = set(definition) - TEMPLATE_ROLE_KEYS
            if extra:
                findings.append(
                    RegistryFinding(
                        "template-target-forbidden",
                        f"template_roles.{role}",
                        ",".join(sorted(extra)),
                    )
                )
            role_profile_ids = definition.get("profiles")
            if isinstance(role_profile_ids, list):
                for profile_id in role_profile_ids:
                    if profile_id not in known_profiles:
                        findings.append(
                            RegistryFinding(
                                "template-profile-unknown",
                                f"template_roles.{role}",
                                str(profile_id),
                            )
                        )
                members = [
                    profile
                    for _, profile in profile_entries
                    if profile.get("id") in role_profile_ids
                ]
                if len(members) > 1:
                    # TemplateDefinition renders the first profile. Only routing
                    # selectors, the frontmatter values and exceptions of a
                    # route, and presentation may differ between its members.
                    selectors = {
                        "id",
                        "path_pattern",
                        "additional_paths",
                        "additional_path_patterns",
                        "description",
                        "exceptions",
                        "frontmatter_routes",
                        "frontmatter_values",
                    }
                    contracts = [
                        {
                            key: value
                            for key, value in profile.items()
                            if key not in selectors
                        }
                        for profile in members
                    ]
                    bindings = (
                        raw.get("common", {})
                        .get("document_core", {})
                        .get("profile_bindings", {})
                    )
                    first_binding = bindings.get(members[0].get("id"))
                    if any(
                        contract != contracts[0] for contract in contracts[1:]
                    ) or any(
                        bindings.get(profile.get("id")) != first_binding
                        for profile in members[1:]
                    ):
                        findings.append(
                            RegistryFinding(
                                "template-profile-contract-mismatch",
                                f"template_roles.{role}",
                                "shared template profiles must have equal rendering contracts and CORE bindings",
                            )
                        )
            source = definition.get("source")
            if isinstance(source, str):
                role_sources.append(source)
                if not _safe_template_source(source):
                    findings.append(
                        RegistryFinding(
                            "template-source-invalid",
                            f"template_roles.{role}",
                            "template source must be a canonical Stage 99 path",
                        )
                    )
    for source in sorted(
        {item for item in role_sources if role_sources.count(item) > 1}
    ):
        findings.append(
            RegistryFinding("template-source-duplicate", "template_roles", source)
        )
    findings.extend(_template_dictionary_findings(raw))
    for index, profile in profile_entries:
        profile_id = profile.get("id")
        template_id = profile.get("template_id")
        if template_id is not None:
            definition = roles.get(template_id) if isinstance(roles, Mapping) else None
            if template_id not in known_roles or not isinstance(definition, Mapping):
                findings.append(
                    RegistryFinding(
                        "profile-template-unknown",
                        f"profiles.{index}",
                        str(template_id),
                    )
                )
            elif profile_id not in definition.get("profiles", ()):
                findings.append(
                    RegistryFinding(
                        "profile-template-mismatch",
                        f"profiles.{index}",
                        "template role must reference its owning profile",
                    )
                )
        for required_key, optional_key in (
            ("required_frontmatter", "optional_frontmatter"),
            ("required_sections", "optional_sections"),
        ):
            required_values = profile.get(required_key)
            optional_values = profile.get(optional_key)
            if isinstance(required_values, list) and isinstance(optional_values, list):
                overlap = set(required_values) & set(optional_values)
                if overlap:
                    findings.append(
                        RegistryFinding(
                            "profile-contract-overlap",
                            f"profiles.{index}",
                            ",".join(sorted(overlap)),
                        )
                    )
        findings.extend(_subsection_findings(profile, index))
        traceability = profile.get("traceability")
        parents = (
            traceability.get("allowed_parent_profiles")
            if isinstance(traceability, Mapping)
            else None
        )
        if isinstance(parents, list):
            for parent in parents:
                if parent not in known_profiles:
                    findings.append(
                        RegistryFinding(
                            "traceability-profile-unknown",
                            f"profiles.{index}",
                            str(parent),
                        )
                    )
        exceptions = profile.get("exceptions")
        if isinstance(exceptions, list):
            for exception in exceptions:
                if (
                    isinstance(exception, Mapping)
                    and exception.get("kind") == "native-skill-envelope"
                ):
                    if (
                        profile.get("id") != "governance-skill"
                        or profile.get("path_pattern")
                        != ".agents/skills/{slug}/SKILL.md"
                        or exception.get("owner")
                        != "scripts/lib/document_governance/registry.py"
                    ):
                        findings.append(
                            RegistryFinding(
                                "native-skill-envelope-invalid",
                                f"profiles.{index}",
                                "native envelope belongs only to the canonical governance skill profile",
                            )
                        )
        path_pattern = profile.get("path_pattern")
        artifact_pattern = profile.get("artifact_id_pattern")
        identity_relation = profile.get("identity_relation")
        frontmatter_policy = profile.get("frontmatter_policy")
        required_frontmatter = profile.get("required_frontmatter")
        optional_frontmatter = profile.get("optional_frontmatter")
        common_contract = raw.get("common")
        frontmatter_order = (
            common_contract.get("frontmatter_order")
            if isinstance(common_contract, Mapping)
            else None
        )
        if isinstance(required_frontmatter, list) and isinstance(
            optional_frontmatter, list
        ):
            ordered_keys = (
                set(frontmatter_order) if isinstance(frontmatter_order, list) else set()
            )
            missing_order = (
                set(required_frontmatter) | set(optional_frontmatter)
            ) - ordered_keys
            if missing_order:
                findings.append(
                    RegistryFinding(
                        "frontmatter-order-contract-invalid",
                        f"profiles.{index}",
                        ",".join(sorted(missing_order)),
                    )
                )
            constants = profile.get("frontmatter_values", {})
            invalid_constants = set(constants) - (
                set(required_frontmatter) | set(optional_frontmatter)
            )
            if invalid_constants:
                findings.append(
                    RegistryFinding(
                        "frontmatter-value-contract-invalid",
                        f"profiles.{index}",
                        "literal values must belong to declared frontmatter keys",
                    )
                )
        for status, keys in profile.get("required_frontmatter_by_status", {}).items():
            lifecycle = raw.get("lifecycles", {}).get(profile.get("lifecycle_id"), {})
            if status not in lifecycle.get("statuses", ()) or set(keys) - set(
                optional_frontmatter or ()
            ):
                findings.append(
                    RegistryFinding(
                        "status-frontmatter-contract-invalid",
                        f"profiles.{index}",
                        "conditional requirements must use registered statuses and optional keys",
                    )
                )
        routes = profile.get("frontmatter_routes", {})
        for route, values in routes.items():
            if (
                not _safe_path_pattern(route)
                or "{" in route
                or not (
                    route in profile.get("additional_paths", ())
                    or path_matches_pattern(route, path_pattern)
                )
                or set(values)
                - (set(required_frontmatter or ()) | set(optional_frontmatter or ()))
            ):
                findings.append(
                    RegistryFinding(
                        "frontmatter-route-contract-invalid",
                        f"profiles.{index}",
                        "route literals must target an owned path and required keys",
                    )
                )
        if (
            isinstance(path_pattern, str)
            and path_pattern.endswith(".md")
            and profile_id not in FALLBACK_PROFILE_IDS
            and not path_pattern.startswith(PRESERVED_RECORD_PREFIX)
            and frontmatter_policy != "required"
        ):
            findings.append(
                RegistryFinding(
                    "markdown-frontmatter-policy-invalid",
                    f"profiles.{index}",
                    "canonical Markdown profiles must require frontmatter",
                )
            )
        if frontmatter_policy == "required" and not _declares_provider_binding(profile):
            if (
                not isinstance(required_frontmatter, list)
                or "type" not in required_frontmatter
                or (
                    isinstance(optional_frontmatter, list)
                    and "type" in optional_frontmatter
                )
            ):
                findings.append(
                    RegistryFinding(
                        "type-contract-invalid",
                        f"profiles.{index}",
                        "frontmatter-required profiles must require exact type",
                    )
                )
            common_six = ["title", "version", "type", "status", "owner", "updated"]
            if (
                not isinstance(required_frontmatter, list)
                or required_frontmatter[: len(common_six)] != common_six
                or not isinstance(optional_frontmatter, list)
                or set(common_six) & set(optional_frontmatter)
            ):
                findings.append(
                    RegistryFinding(
                        "common-frontmatter-contract-invalid",
                        f"profiles.{index}",
                        "authored Markdown profiles must require the canonical common six first",
                    )
                )
        elif frontmatter_policy == "absent" and (
            required_frontmatter or optional_frontmatter
        ):
            findings.append(
                RegistryFinding(
                    "frontmatter-policy-invalid",
                    f"profiles.{index}",
                    "frontmatter-absent profiles cannot declare frontmatter keys",
                )
            )
        elif (
            frontmatter_policy == "unmanaged"
            and profile_id != "unsupported"
            and not (
                isinstance(path_pattern, str)
                and path_pattern.startswith(PRESERVED_RECORD_PREFIX)
            )
        ):
            findings.append(
                RegistryFinding(
                    "frontmatter-policy-invalid",
                    f"profiles.{index}",
                    "only the unsupported fallback and preserved archive records "
                    "may leave frontmatter unmanaged",
                )
            )
        path_tokens = (
            set(re.findall(r"\{([^{}:]+)(?::4)?\}", path_pattern))
            if isinstance(path_pattern, str)
            else set()
        )
        artifact_tokens = (
            set(re.findall(r"\{([^{}:]+)(?::4)?\}", artifact_pattern))
            if isinstance(artifact_pattern, str)
            else set()
        )
        relation_valid = (
            (identity_relation == "none" and artifact_pattern is None)
            or (
                # A tombstone reuses the retired document's identity instead of
                # allocating a new one; its owner script derives the exact value.
                identity_relation == "inherited"
                and "retired_artifact_id" in artifact_tokens
            )
            or (
                identity_relation == "direct"
                and "number" in path_tokens
                and "number" in artifact_tokens
            )
            or (
                identity_relation == "package-member"
                and bool({"package_number", "number"} & path_tokens & artifact_tokens)
            )
        )
        if not relation_valid:
            findings.append(
                RegistryFinding(
                    "identity-relation-invalid",
                    f"profiles.{index}",
                    "identity relation must use its registered path and artifact tokens",
                )
            )
        if isinstance(template_id, str) and isinstance(roles, Mapping):
            definition = roles.get(template_id)
            source = (
                definition.get("source") if isinstance(definition, Mapping) else None
            )
            if isinstance(source, str) and not source.endswith(".template.md"):
                media_type = profile.get("media_type")
                if not isinstance(media_type, str) or not media_type:
                    findings.append(
                        RegistryFinding(
                            "machine-media-type-missing",
                            f"profiles.{index}",
                            "machine contract profiles require a media_type",
                        )
                    )
    lifecycles = raw.get("lifecycles")
    lifecycle_status_union: set[object] = set()
    # A Registry from before C06 is validated against its own schema, which
    # does not declare `phases`; only a schema that declares them requires them.
    lifecycle_schema = (
        schema.get("$defs", {}).get("lifecycle", {})
        if isinstance(schema, Mapping)
        else {}
    )
    phases_declared = "phases" in (
        lifecycle_schema.get("properties", {})
        if isinstance(lifecycle_schema, Mapping)
        else {}
    )
    if isinstance(lifecycles, Mapping):
        for lifecycle_id, lifecycle in lifecycles.items():
            if not isinstance(lifecycle, Mapping):
                continue
            statuses = lifecycle.get("statuses")
            transitions = lifecycle.get("transitions")
            status_set = set(statuses) if isinstance(statuses, list) else set()
            lifecycle_status_union.update(status_set)
            initial_status = lifecycle.get("initial_status")
            terminal_statuses = lifecycle.get("terminal_statuses")
            if initial_status not in status_set:
                findings.append(
                    RegistryFinding(
                        "lifecycle-initial-status-invalid",
                        f"lifecycles.{lifecycle_id}",
                        "initial_status must be a registered lifecycle status",
                    )
                )
            if (
                not isinstance(terminal_statuses, list)
                or not set(terminal_statuses) <= status_set
            ):
                findings.append(
                    RegistryFinding(
                        "lifecycle-terminal-status-invalid",
                        f"lifecycles.{lifecycle_id}",
                        "terminal_statuses must be registered lifecycle statuses",
                    )
                )
            phases = lifecycle.get("phases")
            if phases_declared and (
                not isinstance(phases, Mapping)
                or set(phases) != status_set
                or not set(phases.values()) <= LIFECYCLE_PHASES
            ):
                # C06 (D06): every status maps to one common document phase.
                findings.append(
                    RegistryFinding(
                        "lifecycle-phase-invalid",
                        f"lifecycles.{lifecycle_id}",
                        "phases must map every status to draft, review, current or closed",
                    )
                )
            if isinstance(transitions, Mapping):
                if set(transitions) != status_set:
                    findings.append(
                        RegistryFinding(
                            "lifecycle-incomplete",
                            f"lifecycles.{lifecycle_id}",
                            "every status requires one transition entry",
                        )
                    )
                for source, targets in transitions.items():
                    if isinstance(targets, list) and not set(targets) <= status_set:
                        findings.append(
                            RegistryFinding(
                                "transition-unregistered",
                                f"lifecycles.{lifecycle_id}.{source}",
                                "transition target is not a registered status",
                            )
                        )
                if set(transitions) == status_set and all(
                    isinstance(targets, list) for targets in transitions.values()
                ):
                    actual_terminal_statuses = {
                        source for source, targets in transitions.items() if not targets
                    }
                    if set(terminal_statuses or ()) != actual_terminal_statuses:
                        findings.append(
                            RegistryFinding(
                                "lifecycle-terminal-set-invalid",
                                f"lifecycles.{lifecycle_id}",
                                "terminal_statuses must exactly match statuses without outgoing transitions",
                            )
                        )
                    if initial_status in status_set:
                        reachable = {initial_status}
                        pending = [initial_status]
                        while pending:
                            source = pending.pop()
                            for target in transitions.get(source, []):
                                if target not in reachable:
                                    reachable.add(target)
                                    pending.append(target)
                        if reachable != status_set:
                            findings.append(
                                RegistryFinding(
                                    "lifecycle-unreachable-status",
                                    f"lifecycles.{lifecycle_id}",
                                    "every lifecycle status must be reachable from initial_status",
                                )
                            )
    common = raw.get("common")
    common_statuses = (
        set(common.get("allowed_statuses", ()))
        if isinstance(common, Mapping)
        else set()
    )
    if common_statuses != lifecycle_status_union:
        findings.append(
            RegistryFinding(
                "lifecycle-status-union-invalid",
                "common.allowed_statuses",
                "allowed_statuses must exactly equal the lifecycle status union",
            )
        )
    spaces = raw.get("identity_spaces")
    if isinstance(spaces, Mapping):
        allocation_bounds_valid = _validate_identity_space_bounds(
            spaces, "identity_spaces", findings
        )
        if allocation_bounds_valid:
            _validate_identity_spaces(spaces, "identity_spaces", findings)
            requirement_space = spaces.get("requirement")
            if isinstance(requirement_space, Mapping):
                _validate_requirement_child_spaces(requirement_space, findings)
                if allow_requirement_allocation_transition:
                    _validate_requirement_allocation_transition(
                        requirement_space, trusted_requirement_baseline, findings
                    )
    if isinstance(spaces, Mapping) and "identity_namespaces" in raw:
        _validate_identity_namespaces(raw.get("identity_namespaces"), spaces, findings)
    transitions = raw.get("transitions")
    if isinstance(transitions, Mapping):
        for profile_id, lifecycle_id in transitions.items():
            if profile_id not in known_profiles:
                findings.append(
                    RegistryFinding(
                        "transition-profile-unknown", "transitions", str(profile_id)
                    )
                )
            if not isinstance(lifecycles, Mapping) or lifecycle_id not in lifecycles:
                findings.append(
                    RegistryFinding(
                        "transition-lifecycle-unknown",
                        f"transitions.{profile_id}",
                        str(lifecycle_id),
                    )
                )
        for profile_id, lifecycle_id in profile_lifecycles.items():
            mapped_lifecycle = transitions.get(profile_id)
            if lifecycle_id is None and mapped_lifecycle is not None:
                findings.append(
                    RegistryFinding(
                        "transition-profile-mismatch",
                        f"transitions.{profile_id}",
                        "profile without a lifecycle must not have a transition mapping",
                    )
                )
            elif lifecycle_id is not None and mapped_lifecycle != lifecycle_id:
                findings.append(
                    RegistryFinding(
                        "transition-profile-mismatch",
                        f"transitions.{profile_id}",
                        "transition mapping must equal the profile lifecycle_id",
                    )
                )
    indexes = raw.get("indexes")
    if isinstance(indexes, Mapping):
        for index_path, member_profile in indexes.items():
            if member_profile not in known_profiles:
                findings.append(
                    RegistryFinding(
                        "index-profile-unknown",
                        f"indexes.{index_path}",
                        str(member_profile),
                    )
                )
    return tuple(sorted(set(findings)))


TEMPLATE_PLACEHOLDER = re.compile(r"^{{[A-Z][A-Z0-9_]*}}$")
TEMPLATE_DATE_KEYS = frozenset(
    {"created", "updated", "observed_at", "reviewed_at", "next_review_at"}
)
TEMPLATE_TIMESTAMP_KEYS = frozenset({"occurred_at", "resolved_at", "completed_at"})


def _template_sentinel(key: str) -> str:
    if key in TEMPLATE_DATE_KEYS:
        return "2000-01-01"
    if key in TEMPLATE_TIMESTAMP_KEYS:
        return "2000-01-01T00:00:00Z"
    if key == "artifact_id":
        return "EXAMPLE-0001"
    if key in {"parent_ids", "supersedes"}:
        return "PARENT-0001"
    return "example"


def _resolve_template_value(key: str, value: object) -> object:
    if isinstance(value, str) and TEMPLATE_PLACEHOLDER.fullmatch(value):
        return _template_sentinel(key)
    if isinstance(value, list):
        return [_resolve_template_value(key, item) for item in value]
    if isinstance(value, Mapping):
        return {
            str(nested_key): _resolve_template_value(str(nested_key), nested_value)
            for nested_key, nested_value in value.items()
        }
    return value


def resolve_template_placeholders(values: Mapping[str, object]) -> dict[str, object]:
    """Replace uppercase template placeholders with schema-valid sentinels."""

    return {
        str(key): _resolve_template_value(str(key), value)
        for key, value in values.items()
    }


def _frontmatter_format_checker() -> FormatChecker:
    """Enforce dates without jsonschema's optional timestamp dependency."""
    checker = FormatChecker()

    @checker.checks("date", raises=ValueError)
    def valid_date(value: object) -> bool:
        if not isinstance(value, str):
            return True
        return (
            re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) is not None
            and dt.date.fromisoformat(value) is not None
        )

    @checker.checks("date-time", raises=ValueError)
    def valid_timestamp(value: object) -> bool:
        if not isinstance(value, str):
            return True
        if (
            re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}"
                r"(?:\.[0-9]+)?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",
                value,
            )
            is None
        ):
            return False
        parsed = dt.datetime.fromisoformat(value.upper().replace("Z", "+00:00"))
        return parsed.tzinfo is not None

    return checker


class FrontmatterValidator:
    """Reuse one bounded schema snapshot only within a validator invocation."""

    def __init__(self, schema_path: pathlib.Path = DEFAULT_FRONTMATTER_SCHEMA) -> None:
        self._schema_path = schema_path

    @functools.cached_property
    def _validator(self) -> Validator | str:
        try:
            schema = _parse_json(self._schema_path, MAX_SCHEMA_BYTES)
        except RegistryError as error:
            return str(error)
        if not isinstance(schema, Mapping):
            return "frontmatter schema is not a mapping"
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError:
            return "frontmatter schema is not valid Draft 2020-12"
        return Draft202012Validator(
            schema, format_checker=_frontmatter_format_checker()
        )

    def __call__(self, values: Mapping[str, object]) -> tuple[RegistryFinding, ...]:
        validator = self._validator
        if isinstance(validator, str):
            raise RegistryError(validator)
        normalized = _json_schema_value(values)
        return tuple(
            RegistryFinding(
                "frontmatter-schema-invalid",
                ".".join(map(str, error.path)) or "$",
                error.message,
            )
            for error in sorted(
                validator.iter_errors(normalized),
                key=lambda item: tuple(map(str, item.path)),
            )
        )


def validate_frontmatter(
    values: Mapping[str, object],
    schema_path: pathlib.Path = DEFAULT_FRONTMATTER_SCHEMA,
) -> tuple[RegistryFinding, ...]:
    """Validate one mapping, rereading the bounded schema for standalone calls."""

    return FrontmatterValidator(schema_path)(values)


def normalize_profile_frontmatter(
    values: Mapping[str, object],
    profile: Mapping[str, object],
    path: str | None = None,
) -> dict[str, object]:
    """Expose governance metadata only from the registered native skill envelope.

    The envelope is a serialization boundary, not a metadata or permission
    exemption. Its nested fields still pass the ordinary profile/schema checks.
    A missing path is used only when validating the profile's copy template.
    """

    if not any(
        item.get("kind") == "native-skill-envelope"
        for item in profile.get("exceptions", ())
    ):
        return dict(values)
    metadata = values.get("metadata")
    name = values.get("name")
    description = values.get("description")
    if (
        set(values) != {"name", "description", "metadata"}
        or not isinstance(metadata, Mapping)
        or not isinstance(name, str)
        or not name.strip()
        or not isinstance(description, str)
        or not description.strip()
        or metadata.get("type") != "governance/skill"
        or metadata.get("function_id") != name
        or (
            path is not None
            and (
                not path_matches_pattern(path, profile.get("path_pattern"))
                or pathlib.PurePosixPath(path).parent.name != name
                or re.search(r"{{[A-Z][A-Z0-9_]*}}", description) is not None
            )
        )
    ):
        raise RegistryError(
            "native skill requires exact name/description/metadata and matching folder/function identity"
        )
    return dict(metadata)


def validate_profile_values(
    values: Mapping[str, object], profile: Mapping[str, object], path: str | None = None
) -> tuple[RegistryFinding, ...]:
    """Check present literals and optional values from the selected profile."""

    constants = dict(profile.get("frontmatter_values", {}))
    routes = profile.get("frontmatter_routes", {})
    if routes and path is not None:
        if path not in routes:
            return (
                RegistryFinding(
                    "frontmatter-route-missing",
                    path,
                    "destination has no registered literal values",
                ),
            )
        constants.update(routes[path])
    findings = [
        RegistryFinding(
            "frontmatter-value-invalid", key, "value differs from the profile literal"
        )
        for key, expected in constants.items()
        if key in values and values[key] != expected
    ]
    optional = profile.get("optional_frontmatter", profile.get("optional", ()))
    findings.extend(
        RegistryFinding(
            "empty-optional-frontmatter", key, "omit an empty optional value"
        )
        for key in optional
        if key in values and values[key] in (None, "", [], ())
    )
    for key in profile.get("required_frontmatter_by_status", {}).get(
        values.get("status"), ()
    ):
        if (
            key not in values
            or values[key] in (None, "", [], (), {})
            or (isinstance(values[key], str) and not values[key].strip())
        ):
            findings.append(
                RegistryFinding(
                    "status-frontmatter-required",
                    key,
                    "status requires a nonempty value",
                )
            )
    return tuple(sorted(findings))


def _json_schema_value(value: object) -> object:
    if isinstance(value, Mapping):
        return {str(key): _json_schema_value(item) for key, item in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [_json_schema_value(item) for item in value]
    # An unquoted YAML date stays a date object, so the schema's string type
    # rejects it; the documentation protocol requires quoted date scalars.
    return value


def _validate_identity_spaces(
    spaces: Mapping[str, object], location: str, findings: list[RegistryFinding]
) -> None:
    for name, value in spaces.items():
        if not isinstance(value, Mapping):
            continue
        high_water = value.get("high_water")
        next_number = value.get("next_number")
        if (
            type(high_water) is int
            and type(next_number) is int
            and next_number != high_water + 1
        ):
            findings.append(
                RegistryFinding(
                    "identity-not-monotonic",
                    f"{location}.{name}",
                    "next_number must equal high_water plus one",
                )
            )
        current_issued = value.get("current_issued")
        reserved_history = value.get("reserved_history")
        for field_name, numbers in (
            ("current_issued", current_issued),
            ("reserved_history", reserved_history),
        ):
            if not isinstance(numbers, list) or type(high_water) is not int:
                continue
            if numbers != sorted(numbers):
                findings.append(
                    RegistryFinding(
                        "identity-allocation-order",
                        f"{location}.{name}",
                        f"{field_name} must be numerically sorted",
                    )
                )
            if any(
                type(number) is not int or number < 1 or number > high_water
                for number in numbers
            ):
                findings.append(
                    RegistryFinding(
                        "identity-allocation-invalid",
                        f"{location}.{name}",
                        f"{field_name} must stay within the allocation high-water",
                    )
                )
        if (
            isinstance(current_issued, list)
            and isinstance(reserved_history, list)
            and type(high_water) is int
        ):
            current_numbers = set(current_issued)
            reserved_numbers = set(reserved_history)
            if current_numbers & reserved_numbers:
                findings.append(
                    RegistryFinding(
                        "identity-reserved-history-reissued",
                        f"{location}.{name}",
                        "reserved_history numbers can never be currently issued again",
                    )
                )
            if current_numbers | reserved_numbers != set(range(1, high_water + 1)):
                findings.append(
                    RegistryFinding(
                        "identity-allocation-history-incomplete",
                        f"{location}.{name}",
                        "current and permanently reserved numbers must classify the full allocation history",
                    )
                )
        children = value.get("child_spaces")
        if isinstance(children, Mapping):
            _validate_identity_spaces(
                children, f"{location}.{name}.child_spaces", findings
            )


def _validate_identity_namespaces(
    namespaces: object,
    spaces: Mapping[str, object],
    findings: list[RegistryFinding],
) -> None:
    """D-17/DOC-12: the next numbering namespace is prepared and untouched.

    It mirrors the current top-level spaces, so the Q-07 cutover (after the cold start runbook
    work only) can start each at 1 without a space, prefix or width drifting. It
    issues nothing and reserves nothing until that cutover.
    """

    from scripts.lib.document_governance.identity_history import cutover_findings

    location = "identity_namespaces"

    def invalid(message: str) -> None:
        findings.append(
            RegistryFinding("identity-namespace-invalid", location, message)
        )

    if not isinstance(namespaces, Mapping) or not isinstance(
        namespaces.get("next"), Mapping
    ):
        invalid("the Registry must declare the prepared next namespace")
        return
    following = namespaces["next"]
    for message in cutover_findings({"identity_namespaces": namespaces}):
        invalid(message)
    if following.get("id") == namespaces.get("active"):
        invalid("the next namespace must differ from the active baseline")
    declared = following.get("spaces")
    if not isinstance(declared, Mapping):
        return
    if set(declared) != set(spaces):
        invalid("the next namespace must declare exactly the current identity spaces")
    for name, space in declared.items():
        current = spaces.get(name)
        if isinstance(current, Mapping) and isinstance(space, Mapping):
            if (space.get("prefix"), space.get("width")) != (
                current.get("prefix"),
                current.get("width"),
            ):
                invalid(f"{name} must keep the current prefix and width")
    _validate_identity_spaces(declared, f"{location}.next.spaces", findings)


def _validate_identity_space_bounds(
    spaces: Mapping[str, object],
    location: str,
    findings: list[RegistryFinding],
) -> bool:
    """Reject allocation sizes before semantic range/set expansion."""

    if len(spaces) > MAX_IDENTITY_ALLOCATION_VALUE:
        findings.append(
            RegistryFinding(
                "identity-allocation-bound-exceeded",
                location,
                "identity-space count exceeds the four-digit allocation bound",
            )
        )
        return False
    valid = True
    for name, value in spaces.items():
        if not isinstance(value, Mapping):
            continue
        item_location = f"{location}.{name}"
        for field_name in ("high_water", "next_number"):
            number = value.get(field_name)
            if type(number) is int and number > MAX_IDENTITY_ALLOCATION_VALUE:
                findings.append(
                    RegistryFinding(
                        "identity-allocation-bound-exceeded",
                        f"{item_location}.{field_name}",
                        f"{field_name} exceeds the four-digit allocation bound",
                    )
                )
                valid = False
        for field_name in ("current_issued", "reserved_history"):
            numbers = value.get(field_name)
            if not isinstance(numbers, list):
                continue
            if len(numbers) > MAX_IDENTITY_ALLOCATION_VALUE:
                findings.append(
                    RegistryFinding(
                        "identity-allocation-bound-exceeded",
                        f"{item_location}.{field_name}",
                        f"{field_name} count exceeds the four-digit allocation bound",
                    )
                )
                valid = False
                continue
            if any(
                type(number) is int and number > MAX_IDENTITY_ALLOCATION_VALUE
                for number in numbers
            ):
                findings.append(
                    RegistryFinding(
                        "identity-allocation-bound-exceeded",
                        f"{item_location}.{field_name}",
                        f"{field_name} contains a value above the four-digit allocation bound",
                    )
                )
                valid = False
        children = value.get("child_spaces")
        if isinstance(children, Mapping) and not _validate_identity_space_bounds(
            children, f"{item_location}.child_spaces", findings
        ):
            valid = False
    return valid


def _validate_requirement_child_spaces(
    requirement: Mapping[str, object], findings: list[RegistryFinding]
) -> None:
    children = requirement.get("child_spaces")
    if not isinstance(children, Mapping):
        return
    packages: dict[str, set[str]] = {}
    for name, value in children.items():
        match = re.fullmatch(r"(REQ-[0-9]{4})\.(FR|NFR|IF)", str(name))
        if match is None or not isinstance(value, Mapping):
            findings.append(
                RegistryFinding(
                    "requirement-child-space-invalid",
                    f"identity_spaces.requirement.child_spaces.{name}",
                    "Requirement child spaces must be package-qualified",
                )
            )
            continue
        package_id, kind = match.groups()
        packages.setdefault(package_id, set()).add(kind)
        if value.get("prefix") != f"{package_id}-{kind}-":
            findings.append(
                RegistryFinding(
                    "requirement-child-prefix-invalid",
                    f"identity_spaces.requirement.child_spaces.{name}",
                    "child prefix must contain its full Requirement package ID",
                )
            )
        if not isinstance(value.get("current_issued"), list):
            findings.append(
                RegistryFinding(
                    "requirement-current-issued-missing",
                    f"identity_spaces.requirement.child_spaces.{name}",
                    "Requirement child spaces must record current_issued numbers",
                )
            )
        if not isinstance(value.get("reserved_history"), list):
            findings.append(
                RegistryFinding(
                    "requirement-reserved-history-missing",
                    f"identity_spaces.requirement.child_spaces.{name}",
                    "Requirement child spaces must record permanently reserved history",
                )
            )
    for package_id, kinds in packages.items():
        if kinds != {"FR", "NFR", "IF"}:
            findings.append(
                RegistryFinding(
                    "requirement-child-space-incomplete",
                    f"identity_spaces.requirement.child_spaces.{package_id}",
                    "each Requirement package needs FR, NFR, and IF allocation spaces",
                )
            )
    high_water = requirement.get("high_water")
    if type(high_water) is int:
        for package_id in sorted(packages):
            package_number = int(package_id.removeprefix("REQ-"))
            if package_number > high_water:
                findings.append(
                    RegistryFinding(
                        "requirement-child-space-above-package-high-water",
                        f"identity_spaces.requirement.child_spaces.{package_id}",
                        "Requirement child spaces cannot exceed the package high-water",
                    )
                )
        expected_packages = {f"REQ-{number:04d}" for number in range(1, high_water + 1)}
        for package_id in sorted(expected_packages - set(packages)):
            findings.append(
                RegistryFinding(
                    "requirement-package-space-missing",
                    "identity_spaces.requirement.child_spaces",
                    f"reserved package has no child allocation spaces: {package_id}",
                )
            )


def _terminate_process(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is None:
        process.kill()
    try:
        process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def _run_bounded_process(
    argv: Sequence[str],
    *,
    stdout_limit: int,
    stderr_limit: int,
    timeout: float = GIT_READ_TIMEOUT_SECONDS,
) -> tuple[int, bytes, bytes]:
    """Run an argv-only process while bounding both output streams in flight."""

    if (
        not argv
        or stdout_limit < 0
        or stderr_limit < 0
        or timeout <= 0
        or any(not isinstance(part, str) or "\0" in part for part in argv)
    ):
        raise RegistryError("trusted subprocess invocation is invalid")
    try:
        process = subprocess.Popen(
            list(argv),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError as error:
        raise RegistryError(f"cannot run trusted subprocess: {error}") from error
    assert process.stdout is not None
    assert process.stderr is not None
    streams = selectors.DefaultSelector()
    buffers = {"stdout": bytearray(), "stderr": bytearray()}
    limits = {"stdout": stdout_limit, "stderr": stderr_limit}
    streams.register(process.stdout, selectors.EVENT_READ, "stdout")
    streams.register(process.stderr, selectors.EVENT_READ, "stderr")
    deadline = time.monotonic() + timeout
    try:
        while streams.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RegistryError("trusted subprocess timed out")
            events = streams.select(min(remaining, 0.1))
            for key, _ in events:
                channel = str(key.data)
                allowance = limits[channel] - len(buffers[channel]) + 1
                chunk = os.read(key.fd, min(64 * 1024, max(1, allowance)))
                if not chunk:
                    streams.unregister(key.fileobj)
                    continue
                buffers[channel].extend(chunk)
                if len(buffers[channel]) > limits[channel]:
                    raise RegistryError(
                        f"trusted subprocess {channel} exceeds the byte limit"
                    )
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RegistryError("trusted subprocess timed out")
        returncode = process.wait(timeout=remaining)
        return returncode, bytes(buffers["stdout"]), bytes(buffers["stderr"])
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RegistryError(
            f"cannot read trusted subprocess output: {error}"
        ) from error
    finally:
        _terminate_process(process)
        streams.close()
        process.stdout.close()
        process.stderr.close()


def _git_read(args: Sequence[str], *, root: pathlib.Path = ROOT) -> str:
    try:
        returncode, stdout, stderr = _run_bounded_process(
            ["git", "-C", str(root), *args],
            stdout_limit=MAX_REGISTRY_BYTES,
            stderr_limit=MAX_GIT_STDERR_BYTES,
        )
    except RegistryError as error:
        raise RegistryError(
            f"cannot read trusted Git allocation state: {error}"
        ) from error
    if returncode != 0:
        message = stderr.decode("utf-8", errors="replace").strip()
        raise RegistryError(
            "cannot read trusted Git allocation state"
            + (f": {message}" if message else "")
        )
    try:
        return stdout.decode("utf-8")
    except UnicodeError as error:
        raise RegistryError("trusted Git allocation state must be UTF-8") from error


def _trusted_blob_snapshot(
    revision: str,
    *,
    root: pathlib.Path,
) -> tuple[str, str, Mapping[str, str]]:
    if revision == ":":
        source = "git-index"
        listing = _git_read(
            [
                "ls-files",
                "--stage",
                "-z",
                "--",
                "docs/99.templates/registry.json",
                "docs/01.requirements",
            ],
            root=root,
        )
        entry_pattern = re.compile(
            r"(?P<mode>[0-7]{6}) (?P<oid>[0-9a-f]{40,64}) "
            r"(?P<stage>[0-3])\t(?P<path>.+)",
            re.DOTALL,
        )
    else:
        resolved = _git_read(
            [
                "rev-parse",
                "--verify",
                "--end-of-options",
                f"{revision}^{{commit}}",
            ],
            root=root,
        ).strip()
        if _GIT_OID.fullmatch(resolved) is None:
            raise RegistryError(
                "trusted Git predecessor did not resolve to a commit OID"
            )
        source = resolved
        listing = _git_read(
            [
                "ls-tree",
                "-r",
                "-z",
                resolved,
                "--",
                "docs/99.templates/registry.json",
                "docs/01.requirements",
            ],
            root=root,
        )
        entry_pattern = re.compile(
            r"(?P<mode>[0-7]{6}) (?P<type>[a-z]+) "
            r"(?P<oid>[0-9a-f]{40,64})\t(?P<path>.+)",
            re.DOTALL,
        )

    entries = [entry for entry in listing.split("\0") if entry]
    if len(entries) > MAX_TRUSTED_REQUIREMENT_PATHS:
        raise RegistryError("trusted Requirement predecessor has too many paths")
    blobs: dict[str, str] = {}
    for entry in entries:
        match = entry_pattern.fullmatch(entry)
        if match is None:
            raise RegistryError("trusted Git allocation snapshot entry is malformed")
        path = match.group("path")
        if (
            path != "docs/99.templates/registry.json"
            and path
            not in {
                "docs/01.requirements/README.md",
                "docs/01.requirements/AGENTS.md",
                "docs/01.requirements/CLAUDE.md",
            }
            and _trusted_requirement_path_match(path) is None
        ):
            raise RegistryError(
                f"trusted Requirement predecessor path is not canonical: {path}"
            )
        if revision == ":" and match.group("stage") != "0":
            raise RegistryError("trusted Git index allocation snapshot is conflicted")
        if revision != ":" and match.group("type") != "blob":
            raise RegistryError("trusted Git allocation snapshot contains a non-blob")
        if match.group("mode") not in {"100644", "100755"}:
            raise RegistryError(
                "trusted Git allocation snapshot contains a non-regular blob"
            )
        if path in blobs:
            raise RegistryError(
                "trusted Git allocation snapshot contains duplicate paths"
            )
        blobs[path] = match.group("oid")
    registry_oid = blobs.pop("docs/99.templates/registry.json", None)
    blobs.pop("docs/01.requirements/README.md", None)
    blobs.pop("docs/01.requirements/AGENTS.md", None)
    blobs.pop("docs/01.requirements/CLAUDE.md", None)
    if registry_oid is None:
        raise RegistryError("trusted Registry predecessor is missing")
    registry_text = _git_read(["cat-file", "blob", registry_oid], root=root)
    package_texts: dict[str, str] = {}
    for path, oid in sorted(blobs.items()):
        text = _git_read(["cat-file", "blob", oid], root=root)
        if len(text.encode("utf-8")) > MAX_TRUSTED_REQUIREMENT_BYTES:
            raise RegistryError(
                f"trusted Requirement predecessor exceeds the byte limit: {path}"
            )
        package_texts[path] = text
    return source, registry_text, MappingProxyType(package_texts)


def load_trusted_requirement_allocation_baseline(
    revision: str,
    *,
    root: pathlib.Path = ROOT,
) -> RequirementAllocationBaseline:
    """Derive the strict allocation baseline at `revision`."""
    return _load_strict_requirement_allocation_baseline(revision, root=root)


def _load_strict_requirement_allocation_baseline(
    revision: str,
    *,
    root: pathlib.Path = ROOT,
) -> RequirementAllocationBaseline:
    """Derive immutable history from an explicit index marker or commit."""

    source, registry_text, package_texts = _trusted_blob_snapshot(revision, root=root)
    try:
        raw = json.loads(registry_text, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, RegistryError) as error:
        raise RegistryError(
            f"trusted Registry predecessor is invalid: {error}"
        ) from error
    if not isinstance(raw, Mapping):
        raise RegistryError("trusted Registry predecessor must be a mapping")
    identity_spaces = raw.get("identity_spaces")
    requirement = (
        identity_spaces.get("requirement")
        if isinstance(identity_spaces, Mapping)
        else None
    )
    children = (
        requirement.get("child_spaces") if isinstance(requirement, Mapping) else None
    )
    package_high_water = (
        requirement.get("high_water") if isinstance(requirement, Mapping) else None
    )
    package_next_number = (
        requirement.get("next_number") if isinstance(requirement, Mapping) else None
    )
    if (
        not isinstance(children, Mapping)
        or type(package_high_water) is not int
        or type(package_next_number) is not int
        or not 1 <= package_high_water <= MAX_TRUSTED_REQUIREMENT_PACKAGES
        or package_next_number != package_high_water + 1
    ):
        raise RegistryError("trusted Requirement allocation predecessor is missing")

    trusted_paths = sorted(package_texts)
    expected_packages = {f"{number:04d}" for number in range(1, package_high_water + 1)}
    actual_packages = {
        match.group("package")
        for path in trusted_paths
        if (match := _trusted_requirement_path_match(path)) is not None
    }
    # A retired Requirement leaves its number allocated and its document gone,
    # so the trusted snapshot is a subset of the allocated run rather than the
    # whole of it. What must never appear is a package outside that run: the
    # allocation history is what this baseline exists to establish, and a
    # retired package simply contributes no declarations.
    if actual_packages and not actual_packages <= expected_packages:
        raise RegistryError(
            "trusted Requirement predecessor declares a package outside its high-water"
        )

    from scripts.lib.document_governance.identity_history import (
        IdentityHistoryError,
        parse_historical_requirement_declarations,
    )

    try:
        legacy_predecessor, declarations = parse_historical_requirement_declarations(
            package_texts
        )
    except IdentityHistoryError as error:
        raise RegistryError(str(error)) from error
    if not legacy_predecessor:
        for path in trusted_paths:
            path_match = _TRUSTED_REQUIREMENT_PATH.fullmatch(path)
            assert path_match is not None
            package_number = path_match.group("package")
            for section in _trusted_requirement_sections(package_texts[path]):
                expected_kind = _TRUSTED_SECTION_KIND[section.group("name")]
                for match in _TRUSTED_CHILD_ID.finditer(section.group("body")):
                    if (
                        match.group("package") != package_number
                        or match.group("kind") != expected_kind
                    ):
                        raise RegistryError(
                            f"trusted Requirement predecessor has a foreign child ID: {path}"
                        )
                    name = f"REQ-{package_number}.{expected_kind}"
                    declarations.setdefault(name, set()).add(int(match.group("number")))

    states: dict[str, RequirementAllocationState] = {}
    expected_children = {
        f"REQ-{number:04d}.{kind}"
        for number in range(1, package_high_water + 1)
        for kind in ("FR", "NFR", "IF")
    }
    if set(map(str, children)) != expected_children:
        raise RegistryError(
            "trusted Requirement predecessor child allocation coverage is incomplete"
        )
    for name, value in children.items():
        if not isinstance(value, Mapping):
            raise RegistryError(f"trusted Requirement child space is invalid: {name}")
        high_water = value.get("high_water")
        next_number = value.get("next_number")
        if (
            type(high_water) is not int
            or type(next_number) is not int
            or not 0 <= high_water <= MAX_TRUSTED_CHILD_HIGH_WATER
            or next_number != high_water + 1
        ):
            raise RegistryError(f"trusted Requirement allocation is invalid: {name}")
        child_name = _TRUSTED_CHILD_SPACE_NAME.fullmatch(str(name))
        if child_name is None:
            raise RegistryError(f"trusted Requirement child space is invalid: {name}")
        if legacy_predecessor:
            high_water = max(
                high_water,
                max(declarations.get(str(name), {0})),
            )
            next_number = high_water + 1
        declared = tuple(sorted(declarations.get(str(name), set())))
        explicit_current = value.get("current_issued")
        explicit_reserved = value.get("reserved_history")
        has_explicit_history = isinstance(explicit_current, list) and isinstance(
            explicit_reserved, list
        )
        if has_explicit_history:
            if any(
                type(number) is not int
                for number in (*explicit_current, *explicit_reserved)
            ):
                raise RegistryError(f"trusted Requirement history is invalid: {name}")
            current = tuple(sorted(set(explicit_current)))
            reserved = tuple(sorted(set(explicit_reserved)))
            if (
                current != tuple(explicit_current)
                or reserved != tuple(explicit_reserved)
                or set(current) & set(reserved)
                or set(current) | set(reserved) != set(range(1, high_water + 1))
            ):
                raise RegistryError(f"trusted Requirement history is invalid: {name}")
            if actual_packages and current != declared:
                raise RegistryError(
                    f"trusted Requirement declarations disagree with allocation history: {name}"
                )
        elif explicit_current is not None or explicit_reserved is not None:
            raise RegistryError(f"trusted Requirement history is incomplete: {name}")
        elif actual_packages:
            current = declared
            current_set = set(current)
            reserved = tuple(
                number
                for number in range(1, high_water + 1)
                if number not in current_set
            )
        else:
            raise RegistryError(
                "trusted Requirement predecessor needs packages or durable history"
            )
        if any(number < 1 or number > high_water for number in current):
            raise RegistryError(
                f"trusted Requirement declaration exceeds high-water: {name}"
            )
        states[str(name)] = RequirementAllocationState(
            high_water=high_water,
            next_number=next_number,
            current_issued=current,
            reserved_history=reserved,
        )
    return RequirementAllocationBaseline(
        source=source,
        package_high_water=package_high_water,
        child_spaces=MappingProxyType(states),
    )


def _validate_requirement_allocation_transition(
    requirement: Mapping[str, object],
    baseline: RequirementAllocationBaseline | None,
    findings: list[RegistryFinding],
) -> None:
    if baseline is None:
        findings.append(
            RegistryFinding(
                "requirement-allocation-baseline-required",
                "identity_spaces.requirement",
                "allocation transition validation requires a trusted baseline predecessor",
            )
        )
        return
    children = requirement.get("child_spaces")
    if not isinstance(children, Mapping):
        return
    package_high_water = requirement.get("high_water")
    if (
        type(package_high_water) is int
        and package_high_water < baseline.package_high_water
    ):
        findings.append(
            RegistryFinding(
                "requirement-package-high-water-regressed",
                "identity_spaces.requirement.high_water",
                "Requirement package high-water cannot regress below its trusted predecessor",
            )
        )
    for name, prior in baseline.child_spaces.items():
        candidate = children.get(name)
        if not isinstance(candidate, Mapping):
            findings.append(
                RegistryFinding(
                    "requirement-allocation-history-missing",
                    f"identity_spaces.requirement.child_spaces.{name}",
                    "trusted allocation history cannot be removed",
                )
            )
            continue
        high_water = candidate.get("high_water")
        current = candidate.get("current_issued")
        reserved = candidate.get("reserved_history")
        if (
            type(high_water) is not int
            or not isinstance(current, list)
            or not isinstance(reserved, list)
            or any(type(number) is not int for number in (*current, *reserved))
        ):
            continue
        current_numbers = set(current)
        reserved_numbers = set(reserved)
        prior_current = set(prior.current_issued)
        prior_reserved = set(prior.reserved_history)
        if not prior_reserved <= reserved_numbers:
            findings.append(
                RegistryFinding(
                    "requirement-reserved-history-reclassified",
                    f"identity_spaces.requirement.child_spaces.{name}",
                    "trusted terminal reservations must remain reserved",
                )
            )
        if high_water < prior.high_water:
            findings.append(
                RegistryFinding(
                    "requirement-allocation-high-water-regressed",
                    f"identity_spaces.requirement.child_spaces.{name}",
                    "allocation high-water cannot regress below its trusted predecessor",
                )
            )
            continue
        # FR, NFR, and IF share one numeric sequence, so an allocation advances
        # the high-water of every sibling while only one of them issues the new
        # numbers; the others record the same numbers as reservations. Measuring
        # the advance by newly issued numbers alone made that state
        # unrepresentable: the reserving sibling could satisfy either "the union
        # must classify 1..high_water" or "the advance must be contiguous", never
        # both. Classify the advance by everything newly accounted for instead.
        newly_classified = (current_numbers | reserved_numbers) - (
            prior_current | prior_reserved
        )
        expected_new = set(range(prior.high_water + 1, high_water + 1))
        if newly_classified != expected_new:
            findings.append(
                RegistryFinding(
                    "requirement-allocation-transition-invalid",
                    f"identity_spaces.requirement.child_spaces.{name}",
                    "new current IDs must be the contiguous advance above trusted high-water",
                )
            )
        if not prior_current <= current_numbers | reserved_numbers:
            findings.append(
                RegistryFinding(
                    "requirement-allocation-history-lost",
                    f"identity_spaces.requirement.child_spaces.{name}",
                    "trusted current IDs may remain current or retire, but cannot disappear",
                )
            )


def validate_requirement_allocation_transition(
    registry: DocumentRegistry,
    baseline: RequirementAllocationBaseline | None,
) -> tuple[RegistryFinding, ...]:
    """Validate one loaded Registry against explicit trusted allocation history."""

    requirement = registry.identity_spaces.get("requirement")
    if requirement is None:
        return (
            RegistryFinding(
                "requirement-allocation-space-missing",
                "identity_spaces.requirement",
                "Requirement allocation space is missing",
            ),
        )
    raw = {
        "high_water": requirement.high_water,
        "child_spaces": {
            name: {
                "high_water": space.high_water,
                "next_number": space.next_number,
                "current_issued": list(space.current_issued),
                "reserved_history": list(space.reserved_history),
            }
            for name, space in requirement.child_spaces.items()
        },
    }
    findings: list[RegistryFinding] = []
    _validate_requirement_allocation_transition(raw, baseline, findings)
    return tuple(sorted(set(findings)))


_TOKEN_PATTERN = re.compile(
    r"\{(?:number|package_number|task_number|member_number|year):4\}"
    r"|\{(?:slug|hook_slug|domain|stage|category|subpath|archived_subpath)\}"
)
_ARTIFACT_TOKEN_PATTERN = re.compile(
    r"\{(?:number|package_number|task_number|member_number|year):4\}"
    r"|\{retired_artifact_id\}"
)


# Registry authority admits canonical governance plus explicitly registered
# repository surfaces. Unrelated hidden roots stay outside the contract.
_NON_DOCS_ROOTS = (
    ".agents/",
    "examples/",
    "infra/",
    "labs/",
    "projects/",
)
_NON_DOCS_FILES = frozenset(
    {
        ".claude/README.md",
        ".claude/provider.md",
        ".codex/README.md",
        ".codex/provider.md",
        ".github/repository-surface.md",
        "README.md",
        "_workspace/README.md",
        "_workspace/repo-support/README.md",
        ".agents/evaluations/README.md",
        "infra/README.md",
        "projects/README.md",
        "scripts/AGENTS.md",
        "scripts/README.md",
        "secrets/README.md",
        "tests/AGENTS.md",
        "tests/README.md",
        "tests/fixtures/README.md",
        "tests/fixtures/document_governance/README.md",
        "tests/fixtures/document_governance/operations-moves/README.md",
        "tests/fixtures/opsflow-acceptance/README.md",
        "tests/lib/README.md",
        "tests/validation/README.md",
    }
)


def _subsection_findings(
    profile: Mapping[str, object], index: int
) -> list[RegistryFinding]:
    """Declared H3 sections must hang off declared H2s, once each."""

    sections = {
        name
        for key in ("required_sections", "optional_sections")
        for name in (profile.get(key) or ())
        if isinstance(name, str)
    }
    required = profile.get("required_subsections") or {}
    optional = profile.get("optional_subsections") or {}
    findings: list[RegistryFinding] = []
    if not isinstance(required, Mapping) or not isinstance(optional, Mapping):
        return findings
    for parent in sorted(set(required) | set(optional)):
        if parent not in sections:
            findings.append(
                RegistryFinding(
                    "profile-subsection-unknown", f"profiles.{index}", str(parent)
                )
            )
        overlap = set(required.get(parent) or ()) & set(optional.get(parent) or ())
        if overlap:
            findings.append(
                RegistryFinding(
                    "profile-contract-overlap",
                    f"profiles.{index}",
                    ",".join(sorted(map(str, overlap))),
                )
            )
    return findings


def _registry_owned_root(value: str) -> bool:
    return (
        value.startswith("docs/")
        or value in _NON_DOCS_FILES
        or value.startswith(_NON_DOCS_ROOTS)
    )


def _safe_path_pattern(value: str) -> bool:
    path = pathlib.PurePosixPath(value)
    tokens = re.findall(r"\{[^{}]+\}", value)
    without_tokens = _TOKEN_PATTERN.sub("", value)
    return bool(
        _registry_owned_root(value)
        and not value.startswith("/")
        and "\\" not in value
        and all(character.isprintable() for character in value)
        and "//" not in value
        and ".." not in path.parts
        and all(part not in {"", "."} for part in path.parts)
        and path.as_posix() == value
        and all(_TOKEN_PATTERN.fullmatch(token) is not None for token in tokens)
        and "{" not in without_tokens
        and "}" not in without_tokens
    )


def _safe_artifact_pattern(value: str) -> bool:
    tokens = re.findall(r"\{[^{}]+\}", value)
    rendered = _ARTIFACT_TOKEN_PATTERN.sub("0000", value)
    return bool(
        tokens
        and all(
            _ARTIFACT_TOKEN_PATTERN.fullmatch(token) is not None for token in tokens
        )
        and re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*", rendered) is not None
    )


def _safe_template_source(value: str) -> bool:
    path = pathlib.PurePosixPath(value)
    return bool(
        # The unnumbered folder is the pre-numbered-folder history route;
        # the current schema pattern admits only the numbered one.
        value.startswith(
            ("docs/99.templates/02.templates/", "docs/99.templates/templates/")
        )
        and not value.startswith("/")
        and "\\" not in value
        and ".." not in path.parts
        and path.as_posix() == value
        and value.endswith(
            (
                ".template.md",
                ".template.yaml",
                ".template.graphql",
                ".template.proto",
                ".template.toml",
            )
        )
    )


# Artifact patterns may also carry the inherited-identity token, which never
# appears in a path pattern.
_RENDER_TOKEN_PATTERN = re.compile(_TOKEN_PATTERN.pattern + r"|\{retired_artifact_id\}")


@functools.lru_cache(maxsize=4096)
def _path_regex(pattern: str) -> re.Pattern[str]:
    cursor = 0
    rendered: list[str] = ["^"]
    for match in _RENDER_TOKEN_PATTERN.finditer(pattern):
        rendered.append(re.escape(pattern[cursor : match.start()]))
        token = match.group(0)
        if token == "{retired_artifact_id}":
            rendered.append(r"[A-Za-z][A-Za-z0-9]*-[0-9]{4}")
        elif token.endswith(":4}"):
            rendered.append(r"[0-9]{4}")
        elif token == "{hook_slug}":
            rendered.append(r"[a-z0-9][a-z0-9.-]*")
        elif token == "{slug}":
            rendered.append(r"[a-z0-9][a-z0-9-]*")
        elif token == "{stage}":
            rendered.append(
                r"(?:00\.agent-governance|01\.requirements|02\.architecture|03\.specs|05\.operations|90\.references|98\.archive|99\.templates)"
            )
        elif token == "{category}":
            # The unnumbered names are the pre-numbered-folder snapshot
            # routes; the current corpus admits only the numbered folders.
            rendered.append(
                r"(?:01\.research|02\.audits|03\.data|audits|data|research)"
            )
        elif token == "{archived_subpath}":
            # A preserved record keeps the name it had when it was live, so the
            # archive must express filenames current authoring patterns forbid:
            # `README`, `01.setup`, three-digit package numbers. No live pattern
            # uses this token, so nothing outside the archive is loosened.
            rendered.append(
                r"(?:[A-Za-z0-9][A-Za-z0-9._-]*/)*[A-Za-z0-9][A-Za-z0-9._-]*"
            )
        elif token == "{subpath}":
            # One or more lowercase path segments, so one profile can own a
            # nested entrypoint tree without a profile per depth.
            rendered.append(r"(?:[a-z0-9][a-z0-9-]*/)*[a-z0-9][a-z0-9-]*")
        elif token == "{domain}":
            # A classification folder may be numbered `NN.name`.
            rendered.append(r"(?:[0-9]{2}\.)?[a-z0-9][a-z0-9-]*")
        else:
            rendered.append(r"[a-z0-9][a-z0-9-]*")
        cursor = match.end()
    rendered.append(re.escape(pattern[cursor:]))
    rendered.append("$")
    return re.compile("".join(rendered))


def preserved_origin_path(path: str | pathlib.PurePosixPath) -> str | None:
    """Return the live path a preserved record was moved from, else None.

    Preservation changes a document's location, never its identity or its type.
    Callers that need the original contract — a parent-type check, a placement
    correspondence — read it back through this mapping rather than from the
    archive profile, which only says the record is frozen.
    """

    normalized = pathlib.PurePosixPath(path).as_posix()
    if not normalized.startswith(PRESERVED_RECORD_PREFIX):
        return None
    remainder = normalized.removeprefix(PRESERVED_RECORD_PREFIX)
    disposition, separator, rest = remainder.partition("/")
    if not separator or disposition not in PRESERVED_DISPOSITIONS or not rest:
        return None
    # Retirement predates the `docs/` reorganization for some records, so the
    # source root is part of what is preserved. A record whose first segment
    # names a `LEGACY_ARCHIVE_SOURCE_ROOTS` entry keeps it, and every other
    # record is a stage under `docs/`.
    head = rest.partition("/")[0]
    if f"{head}/" in LEGACY_ARCHIVE_SOURCE_ROOTS:
        return rest
    return f"docs/{rest}"


@functools.lru_cache(maxsize=16384)
def _posix_text(path: str) -> str:
    return pathlib.PurePosixPath(path).as_posix()


def path_matches_pattern(
    path: str | pathlib.PurePosixPath,
    pattern: object,
) -> bool:
    """Return whether one repository path matches a Registry path pattern."""

    if not isinstance(pattern, str):
        return False
    return _path_regex(pattern).fullmatch(_posix_text(str(path))) is not None


def artifact_identifier_regex(patterns: tuple[str, ...]) -> re.Pattern[str]:
    """Return one pattern that finds an identifier any given artifact pattern issues."""

    bodies = sorted(
        {_path_regex(pattern).pattern[1:-1] for pattern in patterns},
        key=len,
        reverse=True,
    )
    return re.compile(rf"(?<![A-Za-z0-9-])(?:{'|'.join(bodies)})(?![A-Za-z0-9-])")


def profile_path_patterns(profile: Mapping[str, object]) -> tuple[str, ...]:
    """Project the primary and optional patterns from one Registry owner."""

    primary = profile.get("path_pattern")
    extra = profile.get("additional_path_patterns", ())
    return tuple(
        pattern
        for pattern in (primary, *(extra if isinstance(extra, (list, tuple)) else ()))
        if isinstance(pattern, str)
    )


def _frozen_profiles(common: object) -> frozenset[str]:
    """A02B: profiles that own only the enumerated frozen documents (none after P17)."""

    contract = (
        common.get("folder_identity_contract") if isinstance(common, Mapping) else None
    )
    if not isinstance(contract, Mapping):
        return frozenset()
    return frozenset(contract.get("pre_p17_profiles", ()))


def _frozen_paths(common: object) -> frozenset[str]:
    contract = (
        common.get("folder_identity_contract") if isinstance(common, Mapping) else None
    )
    if not isinstance(contract, Mapping):
        return frozenset()
    return frozenset(contract.get("pre_p17_exceptions", ()))


def _literal_name_wins(left: str, right: str) -> bool:
    """A literal file name beats a `{slug}` route in the same folder."""

    if left.rsplit("/", 1)[0] != right.rsplit("/", 1)[0]:
        return False
    return ("{slug}" in left) != ("{slug}" in right)


def classify_path(
    path: str | pathlib.PurePosixPath,
    registry: DocumentRegistry | None = None,
) -> str | None:
    """Return the unique registered profile for one canonical path."""

    active = registry or load_registry()
    normalized = pathlib.PurePosixPath(path).as_posix()
    if (
        str(path) != normalized
        or ".." in pathlib.PurePosixPath(path).parts
        or "\\" in normalized
    ):
        return None
    matches = [
        profile_id
        for profile_id, profile in active.profiles.items()
        if normalized in profile.get("additional_paths", ())
        or any(
            path_matches_pattern(normalized, pattern)
            for pattern in profile_path_patterns(profile)
        )
    ]
    specific = [item for item in matches if item not in FALLBACK_PROFILE_IDS]
    if len(specific) > 1:
        frozen = _frozen_profiles(active.common)
        if frozen & set(specific):
            listed = normalized in _frozen_paths(active.common)
            specific = [item for item in specific if (item in frozen) == listed]
    if len(specific) > 1:
        literal = [
            item
            for item in specific
            if any(
                "{slug}" not in pattern and path_matches_pattern(normalized, pattern)
                for pattern in profile_path_patterns(active.profiles[item])
            )
        ]
        if len(literal) == 1:
            return literal[0]
    if len(specific) > 1:
        # Same rule the overlap validation already applies: a provider-owned
        # binding is a narrower runtime-owned surface inside a generic document
        # route, so it wins rather than leaving the path unclassified.
        owned = [
            item
            for item in specific
            if _declares_provider_binding(active.profiles[item])
        ]
        if len(owned) == 1:
            return owned[0]
    if specific:
        return specific[0] if len(specific) == 1 else None
    return matches[0] if len(matches) == 1 else None


def folder_identity_findings(
    path: str, metadata: Mapping[str, object], registry: DocumentRegistry
) -> list[tuple[str, str]]:
    """A02B: reject a document whose artifact_id lacks its folder's prefix."""

    contract = registry.common.get("folder_identity_contract")
    if not isinstance(contract, Mapping) or not path.endswith(".md"):
        return []
    if path.rsplit("/", 1)[-1] in contract["navigation_files"]:
        return []
    if path in contract["pre_p17_exceptions"]:
        return []
    folders = [folder for folder in contract["folders"] if path.startswith(folder)]
    if not folders:
        return []
    prefix = contract["folders"][max(folders, key=len)]
    artifact_id = metadata.get("artifact_id")
    if isinstance(artifact_id, str) and re.fullmatch(
        re.escape(prefix) + r"[0-9]{4}", artifact_id
    ):
        return []
    return [
        (
            "artifact-id-folder-prefix",
            f"artifact_id {artifact_id!r} must be {prefix}#### in this folder; "
            "only documents listed in folder_identity_contract keep another identity",
        )
    ]


def archive_record_findings(
    path: str, metadata: Mapping[str, object] | None, registry: DocumentRegistry
) -> list[tuple[str, str]]:
    """A02B: judge one Stage 98 file against the archive record contract."""

    contract = registry.common.get("archive_record_contract")
    if not isinstance(contract, Mapping):
        return []
    root = str(contract["root"])
    if not path.startswith(root) or path in contract["navigation_files"]:
        return []
    sources = tuple(str(source) for source in contract["forbidden_sources"])
    stage_02_03 = {
        profile.get("type")
        for profile in registry.profiles.values()
        if str(profile.get("path_pattern", "")).startswith(sources)
    }
    inner = "/" + path.removeprefix(root)
    if any("/" + source.removeprefix("docs/") in inner for source in sources) or (
        metadata is not None and metadata.get("type") in stage_02_03
    ):
        return [
            (
                "archive-forbidden-material",
                "Stage 02/03 material and workspace output are never archived",
            )
        ]
    if not path.endswith(".md"):
        return [("archive-record-not-markdown", "Stage 98 holds Markdown records")]
    if metadata is None:
        return [
            ("archive-metadata-missing", "archive record frontmatter is unreadable")
        ]
    findings = []
    missing = [
        key
        for key in contract["required_frontmatter"]
        if not isinstance(metadata.get(key), dt.date)
        and not (isinstance(metadata.get(key), str) and metadata[key].strip())
    ]
    if missing:
        findings.append(
            ("archive-metadata-missing", "archive record lacks " + ", ".join(missing))
        )
    # The local status must be one the core binding of the document's own
    # type maps to the core lifecycle (deprecated); no new status is invented.
    bindings = registry.common.get("document_core", {}).get("profile_bindings", {})
    lifecycle = {
        bindings[profile_id]["lifecycle_values"].get(metadata.get("status"))
        for profile_id, profile in registry.profiles.items()
        if profile.get("type") == metadata.get("type") and profile_id in bindings
    }
    if lifecycle != {contract["core_lifecycle"]}:
        findings.append(
            (
                "archive-lifecycle-invalid",
                f"status {metadata.get('status')!r} of type {metadata.get('type')!r} "
                f"is not a local value the core maps to {contract['core_lifecycle']}",
            )
        )
    return findings


def _registry_from_document(
    raw: Mapping[str, object], source: pathlib.PurePosixPath
) -> DocumentRegistry:
    """Deeply freeze one already validated Registry document."""

    profiles_raw = raw["profiles"]
    roles_raw = raw["template_roles"]
    lifecycles_raw = raw["lifecycles"]
    spaces_raw = raw["identity_spaces"]
    transition_map = raw["transitions"]
    indexes_raw = raw["indexes"]
    if not (
        isinstance(profiles_raw, list)
        and isinstance(roles_raw, Mapping)
        and isinstance(lifecycles_raw, Mapping)
        and isinstance(spaces_raw, Mapping)
        and isinstance(transition_map, Mapping)
        and isinstance(indexes_raw, Mapping)
    ):
        raise RegistryError("registry members have invalid shapes")
    profiles = MappingProxyType(
        {
            str(profile["id"]): _freeze(profile)
            for profile in profiles_raw
            if isinstance(profile, Mapping)
        }
    )
    lifecycles = MappingProxyType(
        {
            str(name): tuple(str(item) for item in value["statuses"])
            for name, value in lifecycles_raw.items()
            if isinstance(value, Mapping) and isinstance(value.get("statuses"), list)
        }
    )
    lifecycle_initial_statuses = MappingProxyType(
        {
            str(name): str(value["initial_status"])
            for name, value in lifecycles_raw.items()
            if isinstance(value, Mapping)
            and isinstance(value.get("initial_status"), str)
        }
    )
    lifecycle_terminal_statuses = MappingProxyType(
        {
            str(name): tuple(str(item) for item in value["terminal_statuses"])
            for name, value in lifecycles_raw.items()
            if isinstance(value, Mapping)
            and isinstance(value.get("terminal_statuses"), list)
        }
    )
    lifecycle_transitions = {
        str(name): MappingProxyType(
            {
                str(source): tuple(str(target) for target in targets)
                for source, targets in value["transitions"].items()
                if isinstance(targets, list)
            }
        )
        for name, value in lifecycles_raw.items()
        if isinstance(value, Mapping) and isinstance(value.get("transitions"), Mapping)
    }
    transitions = MappingProxyType(
        {
            str(profile_id): lifecycle_transitions[str(lifecycle_id)]
            for profile_id, lifecycle_id in transition_map.items()
            if str(lifecycle_id) in lifecycle_transitions
        }
    )
    return DocumentRegistry(
        source=source,
        profiles=profiles,
        lifecycle_initial_statuses=lifecycle_initial_statuses,
        lifecycle_terminal_statuses=lifecycle_terminal_statuses,
        template_roles=_freeze(roles_raw),  # type: ignore[arg-type]
        lifecycles=lifecycles,
        identity_spaces=MappingProxyType(
            {
                str(name): _identity_space(value)
                for name, value in spaces_raw.items()
                if isinstance(value, Mapping)
            }
        ),
        transitions=transitions,
        indexes=MappingProxyType(
            {str(key): str(value) for key, value in indexes_raw.items()}
        ),
        common=_freeze(raw.get("common", {})),  # type: ignore[arg-type]
    )


def load_registry_at_revision(
    revision: str,
    *,
    root: pathlib.Path = ROOT,
) -> DocumentRegistry:
    """Load and freeze the Registry contract committed at one exact revision."""

    raw = load_registry_document_at_revision(revision, root=root)
    findings = validate_registry_at_revision(revision, root=root)
    if findings:
        first = findings[0]
        raise RegistryError(f"{first.code} at {first.path}: {first.message}")
    resolved = _git_read(
        ["rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}"],
        root=root,
    ).strip()
    return _registry_from_document(
        raw,
        pathlib.PurePosixPath(f"{resolved}:docs/99.templates/registry.json"),
    )


def load_registry(
    path: pathlib.Path = DEFAULT_REGISTRY,
    *,
    trusted_requirement_baseline: RequirementAllocationBaseline | None = None,
    allow_requirement_allocation_transition: bool = False,
) -> DocumentRegistry:
    """Load, validate, and deeply freeze the sole Stage 99 machine authority."""

    raw = load_registry_document(path)
    findings = validate_registry(
        raw,
        trusted_requirement_baseline=trusted_requirement_baseline,
        allow_requirement_allocation_transition=allow_requirement_allocation_transition,
    )
    if findings:
        first = findings[0]
        raise RegistryError(f"{first.code} at {first.path}: {first.message}")
    source = (
        pathlib.PurePosixPath(path.relative_to(ROOT).as_posix())
        if path.is_absolute() and path.is_relative_to(ROOT)
        else pathlib.PurePosixPath(path.as_posix())
    )
    return _registry_from_document(raw, source)
