#!/usr/bin/env python3
"""Safe cleanup of the ephemeral `.workspace-tmp/` tree (files and folder).

Refuses symlinks, Windows reparse points/junctions, mount points, unreadable
subdirectories, and any path escaping the declared repository root. Ships with
the runtime and imports nothing from validation or QA code.
"""

import argparse
import json
import os
import shutil
import stat
import sys
from pathlib import Path
from typing import NoReturn

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
SOURCE_TREES = ()

TMP_DIR_NAME = ".workspace-tmp"
_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


class CleanupError(ValueError):
    """Raised when `.workspace-tmp/` cannot be removed safely."""


def _is_link_or_mount(path: Path, info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    if getattr(info, "st_file_attributes", 0) & _REPARSE_POINT:
        return True
    if path.is_junction():
        return True
    return path.is_mount()


def _walk_error(error: OSError) -> None:
    raise CleanupError(f"cannot inspect directory inside workspace-tmp: {error}")


def _verify_safe_tree(target: Path) -> None:
    info = target.lstat()
    if _is_link_or_mount(target, info):
        raise CleanupError(f"refusing linked or mounted workspace-tmp root: {target}")
    if not stat.S_ISDIR(info.st_mode):
        raise CleanupError(f"refusing non-directory workspace-tmp path: {target}")
    for dirpath, dirnames, filenames in os.walk(
        target, followlinks=False, onerror=_walk_error
    ):
        current = Path(dirpath)
        for name in [*dirnames, *filenames]:
            entry = current / name
            entry_info = entry.lstat()
            if _is_link_or_mount(entry, entry_info):
                raise CleanupError(
                    f"refusing link, junction, or mount inside workspace-tmp: {entry}"
                )


def clean_workspace_tmp(root: Path) -> dict[str, object]:
    """Remove `<root>/.workspace-tmp` (files and the directory itself)."""
    resolved_root = root.resolve()
    target = resolved_root / TMP_DIR_NAME
    if not os.path.lexists(target):
        return {"path": str(target), "removed": False, "existed": False}
    _verify_safe_tree(target)
    if target.resolve() != target:
        raise CleanupError(
            f"workspace-tmp resolves away from repository root: {target}"
        )
    shutil.rmtree(target)
    return {"path": str(target), "removed": True, "existed": True}


class _ArgParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(1)


def main(argv: list[str] | None = None) -> int:
    parser = _ArgParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        result = clean_workspace_tmp(args.root)
    except (CleanupError, OSError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
