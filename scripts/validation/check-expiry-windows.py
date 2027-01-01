#!/usr/bin/env python3
"""Check time-bound security/release-age exceptions and Renovate policy parity.

Intended for nightly security audits and local pre-checks:
1. Verifies every entry in ``infra/supply-chain.vulnerability-exceptions.json``
   is unexpired (and warns when within ``--warn-days``).
2. Verifies ``infra/09-platform-ops/renovate/release-age-policy.json`` matches
   ``renovate.json5`` and carries no expired ``trusted_entries``.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.lib.supply_chain.release_age_gate import (  # noqa: E402
    POLICY_PATH,
    load_policy,
    renovate_findings,
)

VULN_EXCEPTIONS_PATH = ROOT / "infra/supply-chain.vulnerability-exceptions.json"
RENOVATE_PATH = ROOT / "renovate.json5"


def check_expiry_windows(
    *,
    now: datetime,
    warn_days: int = 30,
    vuln_exceptions_path: Path = VULN_EXCEPTIONS_PATH,
    policy_path: Path = POLICY_PATH,
    renovate_path: Path = RENOVATE_PATH,
) -> tuple[dict[str, object], int]:
    """Return structured audit report and exit code (0=ok, 1=expired/drift, 2=invalid)."""
    errors: list[str] = []
    warnings: list[str] = []
    today = now.date()
    warn_cutoff = today + timedelta(days=warn_days)

    try:
        vuln_data = json.loads(vuln_exceptions_path.read_text(encoding="utf-8"))
        entries = vuln_data["exceptions"]
        if not isinstance(entries, list):
            raise ValueError("exceptions must be a list")
    except (OSError, ValueError, KeyError, TypeError) as error:
        return {
            "status": "INVALID",
            "errors": [f"vulnerability-exceptions: {error}"],
        }, 2

    for row in entries:
        exc_id = row.get("id", "<unknown>")
        raw_exp = row.get("expires_on")
        try:
            exp_date = date.fromisoformat(str(raw_exp))
        except ValueError:
            errors.append(f"{exc_id}: invalid expires_on {raw_exp!r}")
            continue
        if exp_date < today:
            errors.append(f"{exc_id}: expired on {exp_date.isoformat()}")
        elif exp_date <= warn_cutoff:
            warnings.append(
                f"{exc_id}: expires soon on {exp_date.isoformat()} (within {warn_days}d)"
            )

    try:
        policy = load_policy(json.loads(policy_path.read_text(encoding="utf-8")))
        renovate = json.loads(renovate_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return {"status": "INVALID", "errors": [f"release-age-policy: {error}"]}, 2

    parity = renovate_findings(policy, renovate, now)
    errors.extend(f"renovate-parity: {item}" for item in parity)

    status = "FAIL" if errors else "PASS"
    report = {
        "status": status,
        "checked_at": now.isoformat(),
        "warn_days": warn_days,
        "vulnerability_exceptions_checked": len(entries),
        "trusted_entries_checked": len(policy["trusted_entries"]),
        "warnings": warnings,
        "errors": errors,
    }
    return report, (1 if errors else 0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--warn-days", type=int, default=30)
    parser.add_argument("--now", help="ISO-8601 UTC timestamp override")
    args = parser.parse_args(argv)
    now = (
        datetime.fromisoformat(args.now.replace("Z", "+00:00"))
        if args.now
        else datetime.now(UTC)
    )
    report, code = check_expiry_windows(now=now, warn_days=args.warn_days)
    print(json.dumps(report, indent=2, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
