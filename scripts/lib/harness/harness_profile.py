#!/usr/bin/env python3
"""Workspace harness profile: adapter pack selection, manifest drift and pruning.

`.agents/config/workspace-profile.json` names the repository's role (`hub`
keeps every pack it distributes; `spoke` keeps one) and its adapter pack.
`.agents/config/harness-adapter-packs.json` is the pack catalog.
`.agents/config/harness-manifest.json` records the SHA-256 of every kept
adapter; `check` reports drift, `write --apply` refreshes it, and
`prune --apply` removes the pack folders a spoke does not use. Every mutating
command previews unless `--apply` is given. Ships with the runtime and imports
nothing from validation or QA code.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
SOURCE_TREES = ()

SCHEMA = "1.0.0"
CONFIG = Path(".agents/config")
CATALOG = CONFIG / "harness-adapter-packs.json"
PROFILE = CONFIG / "workspace-profile.json"
MANIFEST = CONFIG / "harness-manifest.json"
PACK_ROOT = "scripts/harness/packs"
ROLES = ("hub", "spoke")
_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


class ProfileError(ValueError):
    """A profile, catalog or manifest that cannot be used."""


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ProfileError(f"{path.name} is unreadable: {error}") from None
    if not isinstance(data, dict):
        raise ProfileError(f"{path.name} is not a JSON object")
    return data


def validate(profile: dict, catalog: dict) -> list[str]:
    """Problems with a workspace profile; an empty list means it is usable."""
    if not isinstance(profile, dict):
        return ["profile must be an object"]
    problems: list[str] = []
    if profile.get("schema_version") != SCHEMA:
        problems.append(f"schema_version must be {SCHEMA}")
    if profile.get("role") not in ROLES:
        problems.append(f"role must be one of {', '.join(ROLES)}")
    pack = profile.get("pack")
    packs = catalog.get("packs", {})
    if not isinstance(pack, str) or pack not in packs:
        problems.append(f"unknown pack {pack!r}")
    domains = profile.get("domain_profiles", [])
    if not isinstance(domains, list):
        return [*problems, "domain_profiles must be a list"]
    known = catalog.get("domain_profiles", {})
    for name in domains:
        if not isinstance(name, str) or name not in known:
            problems.append(f"unknown domain profile {name!r}")
        elif known[name]["pack"] != pack:
            problems.append(
                f"domain profile {name!r} expects pack {known[name]['pack']!r}, not {pack!r}"
            )
    return problems


def command(catalog: dict, pack: str, adapter: str, root: Path) -> list[str]:
    """The argv that runs one adapter of one pack (interpreter, then script)."""
    entry = catalog["packs"][pack]
    interpreter = list(entry["interpreter"])
    if interpreter == ["python3"]:
        interpreter = [sys.executable]
    return [*interpreter, str(root / entry["adapters"][adapter])]


def kept_packs(profile: dict, catalog: dict) -> list[str]:
    if profile.get("role") == "hub":
        return sorted(catalog["packs"])
    return [profile["pack"]]


def _is_link_or_mount(path: Path, info: os.stat_result | None = None) -> bool:
    st = path.lstat() if info is None else info
    if stat.S_ISLNK(st.st_mode):
        return True
    if getattr(st, "st_file_attributes", 0) & _REPARSE_POINT:
        return True
    if path.is_junction():
        return True
    return path.is_mount()


def _digest(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def expected_manifest(
    root: Path, profile: dict, catalog: dict, *, strict: bool = False
) -> dict:
    packs = kept_packs(profile, catalog)
    adapters: dict[str, str] = {}
    for pack in packs:
        for relative in catalog["packs"][pack]["adapters"].values():
            path = root / relative
            if not os.path.lexists(path):
                if strict:
                    raise ProfileError(f"missing kept adapter: {relative}")
                adapters[relative] = "missing"
                continue
            if _is_link_or_mount(path) or not path.is_file():
                if strict:
                    raise ProfileError(f"adapter must be a regular file: {relative}")
                adapters[relative] = "invalid"
                continue
            adapters[relative] = _digest(path)
    return {
        "schema_version": SCHEMA,
        "role": profile["role"],
        "packs": packs,
        "adapters": dict(sorted(adapters.items())),
    }


def _load(root: Path) -> tuple[dict, dict]:
    catalog, profile = _read(root / CATALOG), _read(root / PROFILE)
    problems = validate(profile, catalog)
    if problems:
        raise ProfileError("; ".join(problems))
    return profile, catalog


def drift(root: Path) -> list[str]:
    """Differences between the committed manifest and the tree; empty when current."""
    try:
        profile, catalog = _load(root)
        recorded = _read(root / MANIFEST)
    except ProfileError as error:
        return [str(error)]
    expected = expected_manifest(root, profile, catalog)
    findings: list[str] = []
    for key in ("schema_version", "role", "packs"):
        if recorded.get(key) != expected[key]:
            findings.append(
                f"{key}: manifest {recorded.get(key)!r}, tree {expected[key]!r}"
            )
    seen = recorded.get("adapters")
    if not isinstance(seen, dict):
        return [*findings, "adapters: manifest field must be an object"]
    for relative in sorted(set(seen) | set(expected["adapters"])):
        tree_val = expected["adapters"].get(relative)
        if tree_val in ("missing", "invalid"):
            findings.append(f"adapter {tree_val}: {relative}")
        elif seen.get(relative) != tree_val:
            findings.append(f"adapter drift: {relative}")
    return findings


def _walk_error(error: OSError) -> None:
    raise ProfileError(f"cannot inspect pack folder: {error}")


def _assert_safe_ancestors(resolved_root: Path) -> None:
    cur = resolved_root
    for segment in Path(PACK_ROOT).parts:
        cur = cur / segment
        if not os.path.lexists(cur):
            return
        info = cur.lstat()
        if _is_link_or_mount(cur, info) or not stat.S_ISDIR(info.st_mode):
            raise ProfileError(f"refusing unsafe ancestor path: {cur}")


def _assert_safe_pack_folder(resolved_root: Path, relative: str) -> Path:
    folder = resolved_root / relative
    info = folder.lstat()
    if _is_link_or_mount(folder, info):
        raise ProfileError(f"refusing linked or mounted pack folder: {relative}")
    if not stat.S_ISDIR(info.st_mode):
        raise ProfileError(f"refusing non-directory pack entry: {relative}")
    resolved_folder = folder.resolve()
    if resolved_folder != folder or not resolved_folder.is_relative_to(resolved_root):
        raise ProfileError(f"pack folder resolves outside repository: {relative}")
    for dirpath, dirnames, filenames in os.walk(
        folder, followlinks=False, onerror=_walk_error
    ):
        current = Path(dirpath)
        for name in (*dirnames, *filenames):
            entry = current / name
            if _is_link_or_mount(entry):
                raise ProfileError(f"refusing link or mount inside {relative}: {entry}")
    return folder


def prune(root: Path, profile: dict, catalog: dict, *, apply: bool = False) -> dict:
    """The pack folders a spoke does not use; removed only with `apply`."""
    problems = validate(profile, catalog)
    if problems:
        raise ProfileError("; ".join(problems))
    resolved_root = root.resolve()
    _assert_safe_ancestors(resolved_root)
    keep = set(kept_packs(profile, catalog))
    remove: list[str] = []
    for pack in sorted(catalog["packs"]):
        folder = resolved_root / PACK_ROOT / pack
        if pack not in keep and os.path.lexists(folder):
            remove.append(f"{PACK_ROOT}/{pack}")
    validated_folders = [_assert_safe_pack_folder(resolved_root, rel) for rel in remove]
    if apply:
        for folder in validated_folders:
            shutil.rmtree(folder)
    return {"remove": remove, "applied": apply}


def _atomic_write(target: Path, text: str) -> None:
    if os.path.lexists(target) and _is_link_or_mount(target):
        raise ProfileError(f"refusing to write through linked manifest: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(dir=target.parent, prefix=".harness-manifest-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check")
    p_check.add_argument("--root", type=Path, default=Path.cwd())
    for name in ("write", "prune"):
        p_mut = sub.add_parser(name)
        p_mut.add_argument("--root", type=Path, default=Path.cwd())
        p_mut.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "check":
            findings = drift(root)
            print(json.dumps({"drift": findings}, ensure_ascii=False))
            return 1 if findings else 0
        profile, catalog = _load(root)
        if args.command == "prune":
            result = prune(root, profile, catalog, apply=args.apply)
        else:
            manifest = expected_manifest(root, profile, catalog, strict=True)
            if args.apply:
                text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
                packs = json.dumps(manifest["packs"])
                text = re.sub(
                    r'"packs": \[[^\]]*\]',
                    lambda _m: f'"packs": {packs}',
                    text,
                    count=1,
                )
                _atomic_write(root / MANIFEST, text)
            result = {"manifest": manifest, "applied": args.apply}
    except (ProfileError, OSError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
