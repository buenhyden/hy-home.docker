"""Check the governance ownership register: one owner per rule, real references.

The register maps each machine-consumed rule to its normative owner, an
optional value owner, its consumers and projections. It carries no policy text;
this check only proves that the paths, anchors and JSON Pointers it names
resolve inside the workspace root. The schema owns the path grammar; this
module adds realpath containment, existence and duplicate-owner checks.
"""

from __future__ import annotations

import json
import pathlib
import sys
from collections.abc import Iterator, Mapping

from scripts.lib.document_governance.file_access import (
    OperationsAuthorityError,
    read_bounded_regular,
)

ROOT = pathlib.Path(__file__).resolve().parents[3]
REGISTER = pathlib.PurePosixPath(
    "docs/99.templates/01.contracts/governance-ownership.json"
)
SCHEMA = pathlib.PurePosixPath(
    "docs/99.templates/01.contracts/governance-ownership.schema.json"
)
MAX_BYTES = 1024 * 1024
_PATH_FIELDS = frozenset({"path", "generator"})

Finding = tuple[str, str, str]  # (code, location, message)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def _load_json(root: pathlib.Path, path: pathlib.PurePosixPath) -> object:
    raw = read_bounded_regular(root, path, max_bytes=MAX_BYTES)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)


def _resolve_pointer(document: object, pointer: str) -> bool:
    """RFC 6901: the empty pointer is the whole document."""
    current = document
    for raw in pointer.split("/")[1:] if pointer else ():
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict) and token in current:
            current = current[token]
        elif (
            isinstance(current, list)
            and token.isdigit()
            and (token == "0" or not token.startswith("0"))
            and int(token) < len(current)
        ):
            current = current[int(token)]
        else:
            return False
    return True


def _contained(root: pathlib.Path, relative: str) -> bool:
    """The resolved target, or its nearest existing parent, stays in root.

    Containment compares path components after symlinks resolve, never a
    string prefix; the schema has already refused absolute, drive, UNC, URI,
    parent and control-character forms.
    """
    base = root.resolve()
    candidate = root / relative
    while not candidate.exists() and not candidate.is_symlink() and candidate != root:
        candidate = candidate.parent
    return candidate.resolve().is_relative_to(base)


def _sources(entry: Mapping) -> Iterator[tuple[str, Mapping]]:
    yield "normative_owner", entry["normative_owner"]
    if "value_owner" in entry:
        yield "value_owner", entry["value_owner"]
    for item in entry["consumers"]:
        yield "consumer", item
    for item in entry["projections"]:
        yield "projection", {"path": item["path"]}
        yield "generated_from", item["generated_from"]
        if "generator" in item:
            yield "generator", {"path": item["generator"]}


def check(root: pathlib.Path = ROOT) -> list[Finding]:
    from jsonschema import Draft202012Validator

    from scripts.lib.document_governance.links import _headings

    where = REGISTER.as_posix()
    try:
        register = _load_json(root, REGISTER)
        schema = _load_json(root, SCHEMA)
    except (OSError, OperationsAuthorityError, UnicodeError, ValueError) as error:
        return [("ownership-unreadable", where, str(error))]
    errors = sorted(
        Draft202012Validator(schema).iter_errors(register),  # type: ignore[arg-type]
        key=lambda error: list(map(str, error.absolute_path)),
    )
    if errors:
        # One finding per location: an empty path fails minLength and pattern.
        found: dict[tuple[str, str], str] = {}
        for error in errors:
            code = (
                "ownership-path-grammar"
                if error.absolute_path and error.absolute_path[-1] in _PATH_FIELDS
                else "ownership-schema"
            )
            location = f"{where}#/{'/'.join(map(str, error.absolute_path))}"
            found.setdefault((code, location), error.message)
        return [
            (code, location, message) for (code, location), message in found.items()
        ]

    findings: list[Finding] = []
    active_owners: dict[str, str] = {}
    seen: set[str] = set()
    for entry in register["entries"]:  # type: ignore[index]
        rule = entry["rule_id"]
        active = entry["status"] == "active"
        if rule in seen:
            findings.append(("ownership-duplicate-rule", where, rule))
        seen.add(rule)
        if active:
            if rule in active_owners:
                findings.append(
                    (
                        "ownership-duplicate-owner",
                        where,
                        f"{rule}: {active_owners[rule]} and "
                        f"{entry['normative_owner']['path']}",
                    )
                )
            active_owners.setdefault(rule, entry["normative_owner"]["path"])
            if not entry["consumers"]:
                findings.append(("ownership-consumer", where, f"{rule} has none"))
        for role, source in _sources(entry):
            path = source["path"]
            if not _contained(root, path):
                findings.append(("ownership-path-escape", path, f"{rule} {role}"))
                continue
            if not active:
                continue
            if not (root / path).is_file():
                findings.append(("ownership-path-missing", path, f"{rule} {role}"))
                continue
            try:
                if "anchor" in source:
                    text = read_bounded_regular(
                        root, pathlib.PurePosixPath(path), max_bytes=MAX_BYTES
                    ).decode("utf-8")
                    if source["anchor"] not in _headings(text):
                        findings.append(
                            ("ownership-anchor", path, f"{rule} #{source['anchor']}")
                        )
                if "pointer" in source and not _resolve_pointer(
                    _load_json(root, pathlib.PurePosixPath(path)), source["pointer"]
                ):
                    findings.append(
                        ("ownership-pointer", path, f"{rule} {source['pointer']}")
                    )
            except (OperationsAuthorityError, UnicodeError, ValueError) as error:
                findings.append(("ownership-unreadable", path, str(error)))
    return findings


def main() -> int:
    findings = check(ROOT)
    for code, location, message in findings:
        print(f"{location}: {code}: {message}", file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
