"""Reference direction under the workspace reference contract (C06, D-06).

Durable documents never depend on temporary artifacts: Stage 02 architecture,
Stage 03 Spec/Plan/Task packages or `_workspace`.  Each link and frontmatter
relation is classified first; a stage-root navigation link is its own class
and never a temporary-artifact reference.  A pre-existing reference whose
source is itself temporary (or non-durable) may be listed, exactly and with
the source's content hash, as pending disposition until its P17 removal; it
is reported as PENDING_DISPOSITION, never as PASS, and a durable source can
never be pending.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
from collections.abc import Iterable, Mapping

CONTRACT_PATH = "docs/99.templates/01.contracts/reference-contract.json"
ADOPTION_PATH = "docs/99.templates/01.contracts/reference-adoption.json"
CONTRACT_VERSION = "1.0.0"
PHASES = ("precutover", "current")
STAGE_ROOTS = frozenset(
    {
        "docs/02.architecture",
        "docs/02.architecture/README.md",
        "docs/03.specs",
        "docs/03.specs/README.md",
    }
)
_ARCH = "docs/02.architecture"
_SPECS = "docs/03.specs"
_NON_DURABLE = ("docs/90.references/", "docs/98.", "_workspace/")
_EXCLUDED = ("tests/fixtures/",)
_RELATION_KEYS = ("parent_ids", "supersedes", "superseded_by")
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
    if len(parts) > 3 and _under(path, _SPECS):
        return "/".join(parts[:3])
    return None


def source_class(path: str) -> str:
    """Classify a source: excluded, temporary, stage index, non-durable or durable."""

    if path.startswith(_EXCLUDED):
        return "excluded"
    if _under(path, _ARCH):
        return "temporary-architecture"
    if _under(path, _SPECS):
        return "spec-package" if _package(path) else "stage-index"
    if path.startswith(_NON_DURABLE):
        return "non-durable"
    return "durable"


def target_class(target: str, anchor: str | None) -> str:
    if target in STAGE_ROOTS and not anchor:
        return "stage-root-navigation"
    if _under(target, _ARCH):
        return "temporary-architecture"
    if _under(target, _SPECS):
        return "spec-package" if _package(target) else "stage-index"
    if _under(target, "_workspace"):
        return "workspace-output"
    return "ordinary"


def decide(source: str, target: str, anchor: str | None) -> str | None:
    """Return the denying rule ID, or None when the reference is allowed.

    Classification comes first and rule order never decides the result.
    """

    src, tgt = source_class(source), target_class(target, anchor)
    if src == "excluded" or tgt == "ordinary":
        return None
    if tgt == "stage-root-navigation":
        # REF-005: only a navigation router (a README) routes to a stage root.
        if source.endswith("README.md") or src != "durable":
            return None
        return "REF-005"
    if tgt == "workspace-output":
        return None if _under(source, "_workspace") else "REF-003"
    if src == "durable":
        return "REF-001"
    if src == "stage-index":
        # The Registry-required stage index routes within its own stage only.
        return None if tgt in {"spec-package", "stage-index"} else "REF-010"
    if tgt in {"spec-package", "stage-index"}:
        same = src == "spec-package" and _package(source) == _package(target)
        return None if same or tgt == "stage-index" else "REF-008"
    return None if src == "temporary-architecture" else "REF-010"


def load_adoption(root: pathlib.Path) -> Mapping[str, object]:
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
        not isinstance(row, dict) or sorted(row) != sorted(PENDING_FIELDS)
        for row in pending
    ):
        raise ReferenceContractError("pending_disposition rows need the exact fields")
    return adoption


def content_hash(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def references(
    nodes: Iterable[object], links: Iterable[object]
) -> list[tuple[str, str, str | None, int]]:
    """Return (source, target, anchor, line) for links and frontmatter ID relations."""

    found = [
        (str(link.source), str(link.target), link.fragment, link.line)
        for link in links
        if not link.outside_repository
    ]
    node_list = list(nodes)
    by_id = {
        str(node.metadata.get("artifact_id")): str(node.path)
        for node in node_list
        if isinstance(node.metadata, Mapping) and node.metadata.get("artifact_id")
    }
    for node in node_list:
        metadata = node.metadata if isinstance(node.metadata, Mapping) else {}
        for key in _RELATION_KEYS:
            values = metadata.get(key)
            for value in values if isinstance(values, list) else [values]:
                if isinstance(value, str) and value in by_id:
                    found.append((str(node.path), by_id[value], None, 0))
    return found


def evaluate(
    root: pathlib.Path,
    nodes: Iterable[object],
    links: Iterable[object],
    selected: frozenset[str] | None = None,
) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """Return (errors, pending) as (location, code, message) tuples."""

    adoption = load_adoption(root)
    node_list = list(nodes)
    texts = {str(node.path): node.text for node in node_list}
    current = adoption["phase"] == "current"
    listed = {
        (row["source_path"], row["normalized_target"], row["anchor"]): row
        for row in adoption["pending_disposition"]
    }
    errors: list[tuple[str, str, str]] = []
    pending: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for source, target, anchor, line in references(node_list, links):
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
            "listed but source changed" if row is not None and not current else rule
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


def pending_rows(
    nodes: Iterable[object], links: Iterable[object]
) -> list[dict[str, str]]:
    """Build the exact pending list for the pre-existing temporary-source references."""

    node_list = list(nodes)
    texts = {str(node.path): node.text for node in node_list}
    rows: dict[tuple[str, str, str], dict[str, str]] = {}
    for source, target, anchor, _ in references(node_list, links):
        if decide(source, target, anchor) is None or source_class(source) == "durable":
            continue
        rows[(source, target, anchor or "")] = {
            "source_path": source,
            "source_content_hash": content_hash(texts.get(source, "")),
            "normalized_target": target,
            "anchor": anchor or "",
            "owner": "@buenhyden",
            "disposition_authority": "C06-CONTRACTS 2026-12-01; the temporary source is removed at P17",
            "remove_at": "P17",
        }
    return [rows[key] for key in sorted(rows)]
