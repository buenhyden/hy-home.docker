#!/usr/bin/env python3
"""Fail-closed validator for `.agents/config/secret-scan-allowlist.json` (SPEC-0060)."""

from __future__ import annotations

import argparse
import os
import stat
import sys
from datetime import UTC, date, datetime
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.lib.harness import load_strict_json_bytes  # noqa: E402

ALLOWLIST_RELATIVE_PATH = ".agents/config/secret-scan-allowlist.json"
ALLOWLIST_TOP_KEYS = frozenset({"schema_version", "entries"})
ALLOWLIST_ENTRY_KEYS = frozenset({"path", "detector", "owner", "reason", "expires"})
ALLOWLIST_WILDCARDS = ("*", "?", "[", "]")
MAX_BYTES = 1024 * 1024


def _is_safe_regular_file(path: Path, root: Path) -> bool:
    try:
        current = root
        for part in path.relative_to(root).parts:
            current = current / part
            meta = current.lstat()
            if stat.S_ISLNK(meta.st_mode):
                return False
        final_meta = path.lstat()
        return stat.S_ISREG(final_meta.st_mode) and final_meta.st_nlink == 1
    except OSError, ValueError:
        return False


def _is_concrete_relative_posix_path(raw: str) -> bool:
    if not raw or raw != raw.strip() or "\\" in raw:
        return False
    if any(token in raw for token in ALLOWLIST_WILDCARDS):
        return False
    pure = PurePosixPath(raw)
    return not pure.is_absolute() and pure.as_posix() == raw and ".." not in pure.parts


def validate_allowlist_contract(
    root: Path = ROOT,
    *,
    today: date | None = None,
) -> list[str]:
    """Validate `.agents/config/secret-scan-allowlist.json` fail-closed."""
    resolved_root = root.resolve()
    allowlist_path = resolved_root / ALLOWLIST_RELATIVE_PATH
    if not os.path.lexists(allowlist_path):
        return [
            f"[SECRET_SCAN_POLICY] {ALLOWLIST_RELATIVE_PATH}: "
            "governed allowlist file is missing"
        ]
    if not _is_safe_regular_file(allowlist_path, resolved_root):
        return [
            f"[SECRET_SCAN_POLICY] {ALLOWLIST_RELATIVE_PATH}: "
            "regular single-link file required"
        ]
    try:
        raw = allowlist_path.read_bytes()
        if len(raw) > MAX_BYTES:
            raise ValueError("allowlist exceeds size bound")
        payload = load_strict_json_bytes(raw)
    except OSError, UnicodeDecodeError, ValueError:
        return [
            f"[SECRET_SCAN_POLICY] {ALLOWLIST_RELATIVE_PATH}: "
            "invalid or unreadable strict JSON"
        ]
    if not isinstance(payload, dict) or set(payload) != ALLOWLIST_TOP_KEYS:
        return [
            f"[SECRET_SCAN_POLICY] {ALLOWLIST_RELATIVE_PATH}: "
            "must declare only `schema_version` and `entries`"
        ]
    if payload.get("schema_version") != "1.0.0":
        return [
            f"[SECRET_SCAN_POLICY] {ALLOWLIST_RELATIVE_PATH}: "
            "unsupported schema_version"
        ]
    entries = payload.get("entries")
    if not isinstance(entries, list):
        return [
            f"[SECRET_SCAN_POLICY] {ALLOWLIST_RELATIVE_PATH}: `entries` must be a list"
        ]
    current_day = today if today is not None else datetime.now(UTC).date()
    errors: list[str] = []
    for index, entry in enumerate(entries):
        prefix = f"[SECRET_SCAN_POLICY] {ALLOWLIST_RELATIVE_PATH} entry[{index}]"
        if not isinstance(entry, dict) or set(entry) != ALLOWLIST_ENTRY_KEYS:
            errors.append(
                f"{prefix}: must declare exact keys {sorted(ALLOWLIST_ENTRY_KEYS)}"
            )
            continue
        for key in ("path", "detector", "owner", "reason", "expires"):
            value = entry.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}: `{key}` must be a non-empty string")
        entry_path = entry.get("path")
        if isinstance(entry_path, str) and entry_path.strip():
            if not _is_concrete_relative_posix_path(entry_path):
                errors.append(
                    f"{prefix}: `path` must be a concrete safe relative POSIX path"
                )
        expires = entry.get("expires")
        if isinstance(expires, str) and expires.strip():
            try:
                expiry_day = date.fromisoformat(expires)
            except ValueError:
                errors.append(f"{prefix}: `expires` must be an ISO date (YYYY-MM-DD)")
            else:
                if expiry_day < current_day:
                    errors.append(
                        f"{prefix}: allowlist entry expired on {expiry_day.isoformat()}"
                    )
    return errors


validate_secret_scan_allowlist = validate_allowlist_contract


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    diagnostics = validate_allowlist_contract(args.root)
    if diagnostics:
        for item in diagnostics:
            sys.stderr.write(f"{item}\n")
        return 2
    sys.stdout.write("PASS: allowlist contract is valid (schema=1.0.0)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
