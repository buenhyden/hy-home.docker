"""Release-age gate for manual update rounds (POL-0086-R44, R59, Q12 exception).

PASS only proves the 168 h age rule or one valid exact-target security
exception. Compatibility, backup, restore and apply approval stay separate.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

SOAK = timedelta(hours=168)
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
STILL_REQUIRED = ["compatibility", "backup and restore", "apply approval"]
EXCEPTION_FIELDS = (
    "exception_id",
    "service",
    "target",
    "digest",
    "advisory",
    "approved_by",
    "approved_at",
    "not_before",
    "expires_at",
    "consumed",
)


def _time(value: object) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timezone")
    return parsed


def _result(result: str, reason: str, **extra) -> dict:
    return {"result": result, "reason": reason, **extra}


def _exception(candidate: dict, row: dict, now: datetime, eligible: str) -> dict:
    try:
        if not isinstance(row, dict) or set(row) != set(EXCEPTION_FIELDS):
            raise ValueError("fields")
        if not str(row["advisory"]).startswith("https://"):
            raise ValueError("advisory")
        if not isinstance(row["consumed"], bool):
            raise ValueError("consumed")
        start, end = _time(row["not_before"]), _time(row["expires_at"])
        approved = row["approved_at"] and _time(row["approved_at"])
    except (ValueError, TypeError):
        return _result("REFUSED", "invalid_exception", eligible_after=eligible)
    if any(row[key] != candidate.get(key) for key in ("service", "target", "digest")):
        return _result("REFUSED", "target_mismatch", eligible_after=eligible)
    if not row["approved_by"] or not approved:
        return _result("REFUSED", "unapproved", eligible_after=eligible)
    if row["consumed"]:
        return _result("REFUSED", "consumed", eligible_after=eligible)
    if end <= start:
        return _result("REFUSED", "invalid_window", eligible_after=eligible)
    if now >= end:
        return _result("REFUSED", "expired", eligible_after=eligible)
    if now < start:
        return _result("WAIT", "exception_not_before", eligible_after=eligible)
    return _result(
        "PASS",
        "security_exception",
        via="exception",
        exception_id=row["exception_id"],
        eligible_after=eligible,
        still_required=STILL_REQUIRED,
    )


def decide(candidate: dict, now: datetime, exception: dict | None = None) -> dict:
    """Return PASS, WAIT or REFUSED for one service target at ``now``."""
    if not DIGEST.fullmatch(str(candidate.get("digest", ""))):
        return _result("REFUSED", "invalid_candidate")
    try:
        published = _time(candidate.get("published_at"))
    except (ValueError, TypeError):
        # POL-0086-R19: without a release timestamp no age is claimed.
        return _result("REFUSED", "no_release_timestamp")
    eligible = (published + SOAK).isoformat()
    if now >= published + SOAK:
        return _result("PASS", "soak_elapsed", via="soak", eligible_after=eligible)
    if exception is None:
        return _result("WAIT", "soak_not_elapsed", eligible_after=eligible)
    return _exception(candidate, exception, now, eligible)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--exception", type=Path)
    parser.add_argument("--now", help="ISO time with zone; default is now")
    args = parser.parse_args(argv)
    candidate = json.loads(args.candidate.read_text(encoding="utf-8"))
    exception = (
        json.loads(args.exception.read_text(encoding="utf-8"))
        if args.exception
        else None
    )
    now = _time(args.now) if args.now else datetime.now(UTC)
    result = decide(candidate, now, exception)
    print(json.dumps(result, sort_keys=True))
    return {"PASS": 0, "WAIT": 1}.get(result["result"], 2)


if __name__ == "__main__":
    sys.exit(main())
