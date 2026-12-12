"""Shared fixtures for metadata responsibility tests."""

from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys

import yaml

from tests.lib.gate.subprocess_support import gate_root_pass_fds

ROOT = pathlib.Path(__file__).resolve().parents[4]
CHECKER = ROOT / "scripts" / "validation" / "check-document-metadata.py"
REGISTRY = ROOT / "docs/99.templates/registry.json"

spec = importlib.util.spec_from_file_location("check_document_metadata", CHECKER)
if spec is None or spec.loader is None:
    raise RuntimeError(f"unable to load checker module: {CHECKER}")
metadata = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = metadata
spec.loader.exec_module(metadata)


def current_profiles() -> dict[str, object]:
    """Project the current Registry into the metadata validator envelope."""

    return metadata.build_registry_profiles(metadata.load_registry(REGISTRY))


def common_fixture_metadata(
    registry: object, profile_id: str, *, path: str | pathlib.Path | None = None
) -> dict[str, object]:
    """Supply explicit common meanings for a current document body fixture."""
    common = registry.common["document_core"]
    binding = {
        **common["profile_bindings"][profile_id],
        **common.get("path_bindings", {}).get(str(path), {}),
    }
    states = binding["lifecycle_values"]
    state = next(
        (name for name, value in states.items() if value == "active"),
        next(iter(states)),
    )
    return {
        "title": "Fixture",
        "version": "1.0.0",
        "type": registry.profiles[profile_id]["type"],
        "status": state,
        "owner": "@fixture",
        "document_scope": {
            "subject": "Fixture document",
            "layer": binding["scope_layers"][0],
        },
        binding["lifecycle_field"]: state,
    }


def write_doc(
    path: pathlib.Path, frontmatter: dict[str, object] | None, body: str = "# Fixture\n"
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if frontmatter is None:
        path.write_text(body, encoding="utf-8")
        return
    if isinstance(frontmatter.get("artifact_type"), str):
        canonical: dict[str, object] = {}
        for key, value in frontmatter.items():
            canonical[key] = value
            if key == "parent_ids":
                canonical["created"] = frontmatter.get("created", "2026-08-07")
                canonical["updated"] = frontmatter.get("updated", "2026-08-07")
        frontmatter = canonical
    rendered = yaml.safe_dump(frontmatter, sort_keys=False).rstrip()
    path.write_text(f"---\n{rendered}\n---\n\n{body}", encoding="utf-8")


def git(root: pathlib.Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def init_git(root: pathlib.Path) -> None:
    initialized = git(root, "init", "-q")
    if initialized.returncode != 0:
        raise RuntimeError(initialized.stderr)
    git(root, "config", "core.hooksPath", "")
    git(root, "config", "user.name", "Metadata Fixture")
    git(root, "config", "user.email", "metadata@example.invalid")
    if git(root, "rev-parse", "--verify", "-q", "HEAD").returncode == 0:
        named = git(root, "checkout", "-q", "-B", "main")
    else:
        named = git(root, "symbolic-ref", "HEAD", "refs/heads/main")
    if named.returncode != 0:
        raise RuntimeError(named.stderr)
    registry = root / "docs/99.templates/registry.json"
    registry.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REGISTRY, registry)


def copy_registry_contract_fixture(root: pathlib.Path) -> pathlib.Path:
    """Copy the current Registry, schemas, and registered template sources."""

    values = json.loads(REGISTRY.read_text(encoding="utf-8"))
    relative_paths = {
        pathlib.Path("README.md"),
        pathlib.Path("docs/05.operations/04.incidents/README.md"),
        pathlib.Path("docs/99.templates/registry.json"),
        pathlib.Path("docs/99.templates/01.contracts/document-profile.schema.json"),
        pathlib.Path("docs/99.templates/01.contracts/document-frontmatter.schema.json"),
        *(pathlib.Path(role["source"]) for role in values["template_roles"].values()),
        *(
            pathlib.Path(role["native_source"])
            for role in values["template_roles"].values()
            if role.get("native_source")
        ),
        pathlib.Path(values["common"]["document_core"]["source_path"]),
        pathlib.Path(
            values["common"]["document_core"]["payload_adapter"]["source_path"]
        ),
        *(
            pathlib.Path(values["common"]["role_design_contract"][key])
            for key in ("source_path", "schema_path")
        ),
    }
    # The ownership register and every file it names, so its active rows
    # resolve in the fixture as they do in the repository.
    ownership = pathlib.Path("docs/99.templates/01.contracts/governance-ownership.json")
    relative_paths |= {
        ownership,
        pathlib.Path("docs/99.templates/01.contracts/governance-ownership.schema.json"),
    }
    for entry in json.loads((ROOT / ownership).read_text(encoding="utf-8"))["entries"]:
        named = [entry["normative_owner"], *entry["consumers"], *entry["projections"]]
        if "value_owner" in entry:
            named.append(entry["value_owner"])
        relative_paths |= {
            pathlib.Path(item["path"].split("#", 1)[0]) for item in named
        }
    for relative_path in sorted(relative_paths):
        target = root / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative_path, target)
    init_git(root)
    staged = git(root, "add", ".")
    if staged.returncode != 0:
        raise RuntimeError(staged.stderr)
    if git(root, "diff", "--cached", "--quiet").returncode != 0:
        committed = git(root, "commit", "-qm", "registry contract fixture")
        if committed.returncode != 0:
            raise RuntimeError(committed.stderr or committed.stdout)
    return root / "docs/99.templates/registry.json"


def body_with_headings(*headings: str) -> str:
    """Build a concrete target body for tests whose subject is not body validation."""

    sections = "\n\n".join(f"{heading}\n\nFixture content." for heading in headings)
    return f"# Fixture\n\n{sections}\n"


REQUIREMENT_TARGET_BODY = body_with_headings(
    "## Overview",
    "### Problem and Outcome",
    "### Stakeholders",
    "## Scope",
    "### In Scope",
    "### Constraints and Exclusions",
    "## Requirements",
    "### Functional Requirements",
    "### Quality Requirements",
    "## Traceability",
    "### Sources",
    "### Verification Links",
).replace(
    "## Requirements\n\nFixture content.\n\n",
    "## Requirements\n\nFixture content.\n\n"
    "| Requirement ID | Statement | Rationale | Acceptance | Priority |\n"
    "| --- | --- | --- | --- | --- |\n\n",
)

POLICY_TARGET_BODY = body_with_headings(
    "## Purpose and Scope",
    "### Objective",
    "### Applies To",
    "## Rules",
    "### Requirements",
    "### Exceptions",
    "## Enforcement",
    "### Mechanisms",
    "### Limits",
    "## Ownership",
    "### Owner",
    "### Review Triggers",
).replace(
    "### Requirements\n\n",
    "### Requirements\n\n| Rule ID | Condition | Requirement | Enforcement | Evidence |\n"
    "| --- | --- | --- | --- | --- |\n\n",
)


def _materialised_profiles() -> pathlib.Path:
    """Return the sole current document-profile authority."""

    return REGISTRY


def run_checker(
    root: pathlib.Path,
    mode: str = "report",
    *extra: str,
    env: dict[str, str] | None = None,
    profiles: pathlib.Path | None = None,
) -> subprocess.CompletedProcess[str]:
    resolved_profiles = _materialised_profiles() if profiles is None else profiles
    return _run_checker_process(
        root,
        mode,
        extra,
        env,
        resolved_profiles,
        gate_root_pass_fds(ROOT),
    )


def _run_checker_process(
    root: pathlib.Path,
    mode: str,
    extra: tuple[str, ...],
    env: dict[str, str] | None,
    resolved_profiles: pathlib.Path,
    descriptors: tuple[int, ...],
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(CHECKER),
            "--root",
            str(root),
            "--registry",
            str(resolved_profiles),
            "--mode",
            mode,
            *extra,
        ],
        cwd=ROOT,
        env={**os.environ, **(env or {})},
        pass_fds=descriptors,
        capture_output=True,
        text=True,
        check=False,
    )
