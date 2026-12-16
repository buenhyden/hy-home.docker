#!/usr/bin/env python3
"""Print one JSON line per Docker dataset with its physical disk (read-only)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.lib.ops import storage_inventory as inv  # noqa: E402


def _run(*args: str) -> str:
    return subprocess.run(
        ["docker", *args], check=True, capture_output=True, text=True
    ).stdout


def _inspect(list_args: list[str], inspect_args: list[str]) -> list[dict]:
    ids = _run(*list_args, "-q").split()
    return json.loads(_run(*inspect_args, *ids)) if ids else []


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sizes",
        action="store_true",
        help="also walk each source path for allocated bytes (slow on HDD)",
    )
    args = parser.parse_args(argv)
    try:
        containers = _inspect(["ps", "-a"], ["container", "inspect"])
        volumes = _inspect(["volume", "ls"], ["volume", "inspect"])
        mountinfo = Path("/proc/self/mountinfo").read_text()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 2
    devices = inv.read_devices(inv.parse_mountinfo(mountinfo))
    rows = inv.inventory(containers, volumes, mountinfo, devices)
    for row in rows:
        if args.sizes and row["source"] and row["media"] != "memory":
            row["used_bytes"], row["used_bytes_partial"] = inv.tree_bytes(row["source"])
        row["collector_version"] = inv.COLLECTOR_VERSION
        print(json.dumps(row, sort_keys=True))
    print(
        f"rows={len(rows)} skipped_secret_mounts={inv.skipped_secret_mounts(containers)}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
