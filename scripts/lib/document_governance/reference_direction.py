"""Reference direction under the workspace reference contract (C06, D-06).

Durable documents never depend on temporary artifacts: Stage 02 architecture,
Stage 03 Spec/Plan/Task packages or `_workspace`, and never cite an archived
Stage 98 record (A02B; the Stage 98 README stays navigation).  Each link, image, HTML
target, repository URL and frontmatter relation or path is classified first;
a stage-root navigation link is its own class and never a temporary-artifact
reference.  A pre-existing reference whose source is itself temporary (or
non-durable) may be listed exactly, with the source's content hash, as
pending disposition (its `remove_at` is `P17`); the list may only shrink against the base
revision, it is reported as PENDING_DISPOSITION and never as PASS, and a
durable source can never be pending.
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import subprocess
from collections import Counter
from collections.abc import Iterable, Mapping

CONTRACT_PATH = "docs/99.templates/01.contracts/reference-contract.json"
ADOPTION_PATH = "docs/99.templates/01.contracts/reference-adoption.json"
CONTRACT_VERSION = "1.0.0"
PHASES = ("precutover", "current")
BASE_REF_ENV = "HY_REFERENCE_BASE_REF"
STAGE_ROOTS = frozenset(
    {
        "docs/02.architecture",
        "docs/02.architecture/README.md",
        "docs/03.specs",
        "docs/03.specs/README.md",
    }
)
STAGE_INDEX = "docs/03.specs/README.md"
_ARCH = "docs/02.architecture"
_SPECS = "docs/03.specs"
# A02B: an archived record is never a current normative target; its README is
# Stage 98 navigation, not a record.
_ARCHIVE = "docs/98.archive"
_ARCHIVE_NAVIGATION = frozenset({_ARCHIVE, _ARCHIVE + "/README.md"})
_STAGE_FILES = frozenset({"README.md", "AGENTS.md", "CLAUDE.md"})
_NON_DURABLE = ("docs/90.references/", "docs/98.", "_workspace/")
_RELATION_KEYS = ("parent_ids", "supersedes", "superseded_by")
_TEMPORARY_PREFIXES = (_ARCH + "/", _SPECS + "/", "_workspace/")
_IMAGE = re.compile(r"!\[[^\]\n]*\]\(\s*<?([^)\s>]+)")
# Reference-style images: `![alt][label]`, `![label][]` and `![label]`.
_IMAGE_REFERENCE = re.compile(r"!\[([^\]\n]*)\](?:\[([^\]\n]*)\])?(?!\()")
_DEFINITION = re.compile(r"^\s{0,3}\[(?!\^)([^\]]+)\]:\s*<?([^\s>]+)")
_SRC = re.compile(r"\bsrc\s*=\s*[\"']([^\"']+)[\"']", re.IGNORECASE)
_REPO_URL = re.compile(
    r"https?://(?:github\.com/buenhyden/hy-home\.docker/(?:blob|tree|raw)/[^/\s)]+"
    r"|raw\.githubusercontent\.com/buenhyden/hy-home\.docker/[^/\s)]+)"
    r"/((?:docs/0[23]\.[a-z]+|_workspace)(?:/[^\s)#\"'>]*)?)(?:#([^\s)\"'>]*))?",
    re.IGNORECASE,
)
PENDING_FIELDS = (
    "source_path",
    "source_content_hash",
    "normalized_target",
    "anchor",
    "owner",
    "disposition_authority",
    "remove_at",
)


class ReferenceContractError(ValueError):
    """The adopted contract or its local binding is missing or invalid."""


def _under(path: str, root: str) -> bool:
    return path == root or path.startswith(root + "/")


def _package(path: str) -> str | None:
    parts = path.split("/")
    if _under(path, _SPECS) and len(parts) >= 3 and parts[2] not in _STAGE_FILES:
        return "/".join(parts[:3])
    return None


def source_class(path: str) -> str:
    """Classify a source: temporary, stage file, non-durable or durable."""

    if _under(path, _ARCH):
        return "temporary-architecture"
    if _under(path, _SPECS):
        return "spec-package" if _package(path) else "stage-file"
    if path.startswith(_NON_DURABLE):
        return "non-durable"
    return "durable"


def target_class(target: str, anchor: str | None) -> str:
    if target in STAGE_ROOTS and not anchor:
        return "stage-root-navigation"
    if _under(target, _ARCH):
        return "temporary-architecture"
    if _under(target, _SPECS):
        return "spec-package" if _package(target) else "stage-file"
    if _under(target, "_workspace"):
        return "workspace-output"
    if _under(target, _ARCHIVE) and target not in _ARCHIVE_NAVIGATION:
        return "archive-record"
    return "ordinary"


def decide(source: str, target: str, anchor: str | None) -> str | None:
    """Return the denying rule ID, or None when the reference is allowed.

    Classification comes first and rule order never decides the result.
    """

    src, tgt = source_class(source), target_class(target, anchor)
    if tgt == "ordinary":
        return None
    if tgt == "stage-root-navigation":
        # REF-005: only a navigation router (a README) routes to a stage root.
        if pathlib.PurePosixPath(source).name == "README.md" or src != "durable":
            return None
        return "REF-005"
    if tgt == "workspace-output":
        return None if _under(source, "_workspace") else "REF-003"
    if src == "durable":
        return "REF-001"
    if tgt == "archive-record":
        return None
    if tgt == "temporary-architecture":
        return None if src == "temporary-architecture" else "REF-010"
    # Spec package or Stage 03 file.  The Registry-required Stage 03 index is
    # the one local routing exception; it reaches package roots only.
    if source == STAGE_INDEX and tgt == "spec-package" and not anchor:
        return None
    if src == "spec-package" and _package(source) == _package(target):
        return None
    return "REF-008"


def _git(root: pathlib.Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def base_rows(root: pathlib.Path) -> list[dict[str, str]] | None:
    """Return the pending rows at the merge base, [] if the file is absent there.

    Any pending row missing from the base list is refused, so [] refuses every
    row; None means the base cannot be determined and a non-empty list is
    refused too.
    """

    # The hosted gate passes its comparison base as TEMPLATE_GATE_BASE.
    ref = (
        os.environ.get(BASE_REF_ENV)
        or os.environ.get("TEMPLATE_GATE_BASE")
        or "origin/main"
    )
    base = _git(root, "merge-base", "HEAD", ref)
    if base is None:
        return None
    blob = _git(root, "show", f"{base.strip()}:{ADOPTION_PATH}")
    if blob is None:
        return [] if _git(root, "cat-file", "-e", base.strip()) is not None else None
    try:
        rows = json.loads(blob).get("pending_disposition", [])
    except (ValueError, AttributeError):
        return None
    return rows if isinstance(rows, list) else None


def load_adoption(
    root: pathlib.Path,
    baseline: list[dict[str, str]] | None = None,
    *,
    check_base: bool = True,
) -> Mapping[str, object]:
    try:
        contract = json.loads((root / CONTRACT_PATH).read_text(encoding="utf-8"))
        adoption = json.loads((root / ADOPTION_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ReferenceContractError(
            f"reference contract unreadable: {error}"
        ) from error
    if contract.get("version") != CONTRACT_VERSION:
        raise ReferenceContractError("reference contract version is not 1.0.0")
    if adoption.get("contract_version") != CONTRACT_VERSION:
        raise ReferenceContractError("adoption binds another contract version")
    if adoption.get("phase") not in PHASES:
        raise ReferenceContractError("adoption phase must be precutover or current")
    pending = adoption.get("pending_disposition")
    if not isinstance(pending, list) or any(
        not isinstance(row, dict)
        or sorted(row) != sorted(PENDING_FIELDS)
        or not all(isinstance(row[key], str) for key in PENDING_FIELDS)
        or not all(row[key] for key in PENDING_FIELDS if key != "anchor")
        or row["remove_at"] != "P17"
        for row in pending
    ):
        raise ReferenceContractError(
            "pending_disposition rows need the exact non-empty fields and remove_at P17"
        )
    keys = Counter(
        (r["source_path"], r["normalized_target"], r["anchor"]) for r in pending
    )
    if any(count > 1 for count in keys.values()):
        raise ReferenceContractError("pending_disposition repeats a reference")
    if check_base and pending:
        base = base_rows(root) if baseline is None else baseline
        if base is None:
            raise ReferenceContractError(
                "pending baseline unavailable; set " + BASE_REF_ENV
            )
        # N1: an adopted list that is empty at the base still takes no row.
        if any(row not in base for row in pending):
            # D06: the list only shrinks; no new or re-hashed row after adoption.
            raise ReferenceContractError("pending_disposition adds or changes a row")
    return adoption


def content_hash(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _text_references(node: object) -> list[tuple[str, str, str | None, int]]:
    """Images, HTML src and repository URLs that the link graph does not carry."""

    from scripts.lib.document_governance.links import _normalized_target

    source = pathlib.PurePosixPath(str(node.path))
    found = []
    lines = str(node.text).splitlines()
    definitions = {}
    for line in lines:
        if match := _DEFINITION.match(line):
            definitions.setdefault(
                " ".join(match.group(1).split()).casefold(), match.group(2)
            )

    def add(raw: str, number: int) -> None:
        resolved = _normalized_target(source, raw)
        if resolved is not None and not resolved[3]:
            found.append((str(source), str(resolved[0]), resolved[1], number))

    for number, line in enumerate(lines, 1):
        for pattern in (_IMAGE, _SRC):
            for match in pattern.finditer(line):
                add(match.group(1), number)
        for match in _IMAGE_REFERENCE.finditer(line):
            label = match.group(2) or match.group(1)
            target = definitions.get(" ".join(label.split()).casefold())
            if target is not None:
                add(target, number)
        for match in _REPO_URL.finditer(line):
            target = str(pathlib.PurePosixPath(match.group(1))).rstrip("/")
            found.append((str(source), target, match.group(2) or None, number))
    return found


def references(
    nodes: Iterable[object], links: Iterable[object]
) -> tuple[list[tuple[str, str, str | None, int]], list[str]]:
    """Return (references, ambiguous IDs) for links, text forms and frontmatter."""

    found = [
        (str(link.source), str(link.target), link.fragment, link.line)
        for link in links
        if not link.outside_repository
    ]
    node_list = list(nodes)
    ids = Counter(
        str(node.metadata.get("artifact_id"))
        for node in node_list
        if isinstance(node.metadata, Mapping)
        and node.metadata.get("artifact_id")
        and not str(node.metadata.get("artifact_id")).startswith("{{")
    )
    by_id = {
        str(node.metadata.get("artifact_id")): str(node.path)
        for node in node_list
        if isinstance(node.metadata, Mapping)
        and node.metadata.get("artifact_id")
        and not str(node.metadata.get("artifact_id")).startswith("{{")
    }
    for node in node_list:
        found.extend(_text_references(node))
        metadata = node.metadata if isinstance(node.metadata, Mapping) else {}
        for key, values in metadata.items():
            for value in values if isinstance(values, list) else [values]:
                if not isinstance(value, str):
                    continue
                if key in _RELATION_KEYS and value in by_id:
                    found.append((str(node.path), by_id[value], None, 0))
                elif value.startswith(_TEMPORARY_PREFIXES):
                    path, _, anchor = value.partition("#")
                    found.append((str(node.path), path.rstrip("/"), anchor or None, 0))
    return found, sorted(identifier for identifier, count in ids.items() if count > 1)


def evaluate(
    root: pathlib.Path,
    nodes: Iterable[object],
    links: Iterable[object],
    selected: frozenset[str] | None = None,
    baseline: list[dict[str, str]] | None = None,
) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """Return (errors, pending) as (location, code, message) tuples."""

    adoption = load_adoption(root, baseline)
    node_list = list(nodes)
    texts = {str(node.path): node.text for node in node_list}
    current = adoption["phase"] == "current"
    listed = {
        (row["source_path"], row["normalized_target"], row["anchor"]): row
        for row in adoption["pending_disposition"]
    }
    found, ambiguous = references(node_list, links)
    errors: list[tuple[str, str, str]] = [
        (
            identifier,
            "reference-ambiguous-id",
            "an artifact ID names more than one document",
        )
        for identifier in ambiguous
    ]
    pending: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for source, target, anchor, line in found:
        if selected is not None and source not in selected:
            continue
        rule = decide(source, target, anchor)
        if rule is None:
            continue
        key = (source, target, anchor or "")
        seen.add(key)
        where = f"{source}:{line}" if line else source
        row = listed.get(key)
        if (
            row is not None
            and not current
            and source_class(source) != "durable"
            and row["source_content_hash"] == content_hash(texts.get(source, ""))
        ):
            pending.append((where, "PENDING_DISPOSITION", f"{rule} -> {target}"))
            continue
        reason = (
            "source changed after listing" if row is not None and not current else rule
        )
        errors.append(
            (where, f"reference-direction-{rule.lower()}", f"{reason}: -> {target}")
        )
    for key in listed:
        if source_class(key[0]) == "durable":
            errors.append(
                (
                    key[0],
                    "reference-pending-durable",
                    "a durable source is never pending",
                )
            )
        elif selected is None and key not in seen:
            errors.append(
                (
                    key[0],
                    "reference-pending-stale",
                    f"listed reference is gone: -> {key[1]}",
                )
            )
    return errors, pending
