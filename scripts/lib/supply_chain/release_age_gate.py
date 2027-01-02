"""Release-age gate for manual update rounds (POL-0086-R44, R59, R61, R62).

The wait comes from ``infra/09-platform-ops/renovate/release-age-policy.json``:
patch, minor and digest 7 days, major 14, a verified security fix 0 (the exact
exception record), and an explicit trusted entry 1 to 3 days. The wait counts
from the upstream release timestamp only. PASS proves that wait and nothing
else: compatibility, backup, restore and apply approval stay separate.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
POLICY_PATH = ROOT / "infra/09-platform-ops/renovate/release-age-policy.json"
IDENTITY = re.compile(r"sha256:[0-9a-f]{64}|[0-9a-f]{40}")
UPDATE_TYPES = ("patch", "minor", "major", "digest")
STILL_REQUIRED = ["compatibility", "backup and restore", "apply approval"]
APPROVED = {
    "patch_days": 7,
    "minor_days": 7,
    "digest_days": 7,
    "security_days": 0,
    "security_bypass_severities": ["critical", "high"],
    "security_min_severities": ["high", "critical"],
    "security_automerge": False,
    "security_bypass_min_cvss": 7.0,
    "security_priority_signals": ["kev", "epss"],
    "trusted_default_days": 2,
    "trusted_allowed_days": [1, 2, 3],
}
POLICY_FIELDS = {
    "schema_version",
    "authority",
    "consumers",
    "major_days",
    "trusted_entries",
    *APPROVED,
}
TRUSTED_FIELDS = {
    "id",
    "ecosystem",
    "package",
    "source",
    "update_types",
    "days",
    "owner",
    "reason",
    "expires_at",
}
EXCEPTION_FIELDS = (
    "exception_id",
    "service",
    "target",
    "digest",
    "advisory",
    "severity",
    "approved_by",
    "approved_at",
    "not_before",
    "expires_at",
    "consumed",
)
OPTIONAL_EXCEPTION_FIELDS = frozenset({"cvss", "kev", "epss"})
VALID_SEVERITIES = frozenset({"critical", "high", "moderate", "medium", "low"})


def _time(value: object) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timezone")
    return parsed


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _trusted(row: object, allowed: list[int]) -> dict:
    if not isinstance(row, dict) or set(row) != TRUSTED_FIELDS:
        raise ValueError("trusted entry fields")
    if not all(_text(row[key]) for key in ("id", "ecosystem", "reason")):
        raise ValueError("trusted entry identity")
    package = row["package"]
    if (
        not _text(package)
        or any(c in package for c in "*?![]")
        or package.startswith("/")
    ):
        raise ValueError("trusted package must be one exact name")
    if not _text(row["source"]) or not row["source"].startswith("https://"):
        raise ValueError("trusted source")
    types = row["update_types"]
    if not isinstance(types, list) or not types or not set(types) <= {"patch", "minor"}:
        raise ValueError("trusted entries cover patch and minor only")
    if row["days"] is not None and row["days"] not in allowed:
        raise ValueError("trusted days outside the allowed range")
    if not _text(row["owner"]) or not row["owner"].startswith("@"):
        raise ValueError("trusted owner")
    _time(row["expires_at"])
    return row


def load_policy(data: object) -> dict:
    """Validate the typed policy; raise ValueError on any drift from POL-0086."""
    if not isinstance(data, dict) or set(data) != POLICY_FIELDS:
        raise ValueError("policy fields")
    for key, value in APPROVED.items():
        if data[key] != value:
            raise ValueError(f"{key} differs from the approved policy")
    if not isinstance(data["major_days"], int) or data["major_days"] < 14:
        raise ValueError("major_days must be at least 14")
    if not isinstance(data["trusted_entries"], list):
        raise ValueError("trusted_entries")
    ids = [
        _trusted(row, data["trusted_allowed_days"])["id"]
        for row in data["trusted_entries"]
    ]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate trusted entry")
    return data


def _result(result: str, reason: str, **extra) -> dict:
    return {"result": result, "reason": reason, **extra}


def _exception(
    candidate: dict, row: dict, now: datetime, eligible: str, policy: dict
) -> dict:
    try:
        if not isinstance(row, dict):
            raise ValueError("fields")
        keys = set(row)
        required = set(EXCEPTION_FIELDS)
        if not required.issubset(keys) or not (keys - required).issubset(
            OPTIONAL_EXCEPTION_FIELDS
        ):
            raise ValueError("fields")
        if not str(row["advisory"]).startswith("https://"):
            raise ValueError("advisory")
        severity = row["severity"]
        if not isinstance(severity, str):
            raise ValueError("severity")
        severity = severity.strip().lower()
        if severity not in VALID_SEVERITIES:
            raise ValueError("severity")
        cvss = row.get("cvss")
        if cvss is not None and (
            isinstance(cvss, bool)
            or not isinstance(cvss, (int, float))
            or not (0.0 <= float(cvss) <= 10.0)
        ):
            raise ValueError("cvss")
        kev = row.get("kev")
        if kev is not None and not isinstance(kev, bool):
            raise ValueError("kev")
        epss = row.get("epss")
        if epss is not None and (
            isinstance(epss, bool)
            or not isinstance(epss, (int, float))
            or not (0.0 <= float(epss) <= 1.0)
        ):
            raise ValueError("epss")
        if not isinstance(row["consumed"], bool):
            raise ValueError("consumed")
        start, end = _time(row["not_before"]), _time(row["expires_at"])
        approved = row["approved_at"] and _time(row["approved_at"])
    except ValueError, TypeError:
        return _result("REFUSED", "invalid_exception", eligible_after=eligible)
    if severity not in set(policy["security_bypass_severities"]):
        return _result(
            "REFUSED",
            "severity_below_threshold",
            severity=severity,
            eligible_after=eligible,
        )
    if cvss is not None and float(cvss) < float(policy["security_bypass_min_cvss"]):
        return _result(
            "REFUSED",
            "cvss_below_threshold",
            severity=severity,
            cvss=float(cvss),
            eligible_after=eligible,
        )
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
    extra: dict[str, object] = {"severity": severity}
    if cvss is not None:
        extra["cvss"] = float(cvss)
    if kev is not None:
        extra["kev"] = kev
    if epss is not None:
        extra["epss"] = float(epss)
    return _result(
        "PASS",
        "security_exception",
        via="exception",
        classification="security",
        wait_days=0,
        exception_id=row["exception_id"],
        eligible_after=eligible,
        still_required=STILL_REQUIRED,
        **extra,
    )


def _wait(
    candidate: dict, kind: str, policy: dict, now: datetime
) -> tuple[str, int, str | None]:
    if kind == "major":
        return "major", policy["major_days"], None
    if kind == "digest":
        return "digest", policy["digest_days"], None
    for row in policy["trusted_entries"]:
        if (
            row["ecosystem"] == candidate.get("ecosystem")
            and row["package"] == candidate.get("package")
            and row["source"] == candidate.get("source")
            and kind in row["update_types"]
            and now < _time(row["expires_at"])
        ):
            return "trusted", row["days"] or policy["trusted_default_days"], row["id"]
    return kind, policy[f"{kind}_days"], None


def decide(
    candidate: dict,
    now: datetime,
    exception: dict | None = None,
    policy: dict | None = None,
) -> dict:
    """Return PASS, WAIT or REFUSED for one target at ``now``.

    ``previous`` is the artifact being replaced (target, digest or commit SHA,
    and its release time); only ``"first_adoption": true`` with no
    ``previous`` admits a dependency that had no earlier artifact. Labels,
    author names and free text on the candidate are never read.
    """
    if policy is None:
        policy = load_policy(json.loads(POLICY_PATH.read_text(encoding="utf-8")))
    if not IDENTITY.fullmatch(str(candidate.get("digest", ""))):
        return _result("REFUSED", "invalid_candidate")
    kind = candidate.get("update_type")
    if kind not in UPDATE_TYPES:
        return _result("REFUSED", "unclassified_update")
    try:
        published = _time(candidate.get("published_at"))
    except ValueError, TypeError:
        # POL-0086-R19: without a release timestamp no age is claimed.
        return _result("REFUSED", "no_release_timestamp", timestamp_status="unverified")
    if published > now:
        return _result(
            "REFUSED", "future_release_timestamp", timestamp_status="unverified"
        )
    previous = candidate.get("previous")
    if previous is None and candidate.get("first_adoption") is True:
        same_tag, previous_at = False, None
    elif previous is None:
        return _result("REFUSED", "missing_previous")
    else:
        if (
            not isinstance(previous, dict)
            or not _text(previous.get("target"))
            or not IDENTITY.fullmatch(str(previous.get("digest", "")))
        ):
            return _result("REFUSED", "invalid_previous")
        try:
            previous_at = _time(previous.get("published_at"))
        except ValueError, TypeError:
            return _result(
                "REFUSED",
                "no_previous_release_timestamp",
                timestamp_status="unverified",
            )
        same_tag = previous["target"] == candidate.get("target")
    if kind == "digest" or same_tag:
        if (
            not same_tag
            or kind != "digest"
            or previous["digest"] == candidate["digest"]
        ):
            return _result("REFUSED", "artifact_identity_changed")
        if published <= previous_at:
            # A new digest or commit under the same tag never inherits the
            # old artifact's age.
            return _result(
                "REFUSED", "reused_release_timestamp", timestamp_status="unverified"
            )
    classification, days, trusted = _wait(candidate, kind, policy, now)
    eligible = (published + timedelta(days=days)).isoformat()
    detail = {
        "classification": classification,
        "wait_days": days,
        "timestamp_status": "verified",
        "eligible_after": eligible,
    }
    if trusted:
        detail["trusted"] = trusted
    if now >= published + timedelta(days=days):
        return _result("PASS", "soak_elapsed", via="soak", **detail)
    if exception is None:
        return _result("WAIT", "soak_not_elapsed", **detail)
    return _exception(candidate, exception, now, eligible, policy)


def _age(days: int) -> str:
    return f"{days} day" if days == 1 else f"{days} days"


def _matchers(rule: dict) -> dict:
    return {k: v for k, v in rule.items() if k.startswith("match")}


def renovate_findings(policy: dict, renovate: dict, now: datetime) -> list[str]:
    """Compare the Renovate repository config with the policy it projects.

    An expired trusted entry is a finding: the entry and its Renovate rule
    are removed together, so Renovate never keeps a shorter wait than the gate.
    """
    findings = []
    live = []
    for row in policy["trusted_entries"]:
        if now >= _time(row["expires_at"]):
            findings.append(
                f"trusted entry {row['id']} expired; remove it and its rule"
            )
        else:
            live.append(row)
    if renovate.get("minimumReleaseAge") != _age(policy["minor_days"]):
        findings.append("base minimumReleaseAge differs from patch/minor days")
    if renovate.get("automerge") is True:
        findings.append("global automerge is on")
    alerts = renovate.get("vulnerabilityAlerts")
    if not isinstance(alerts, dict) or alerts.get("automerge") is not False:
        findings.append("vulnerability alerts must keep automerge off")
    elif "minimumReleaseAge" in alerts or "minimumReleaseAgeBuffer" in alerts:
        findings.append("vulnerability alerts must keep Renovate's built-in bypass")
    if renovate.get("osvVulnerabilityAlerts") is not True:
        findings.append(
            "osvVulnerabilityAlerts must be enabled for multi-ecosystem security coverage"
        )
    rules = renovate.get("packageRules") or []
    if any(rule.get("automerge") is True for rule in rules):
        findings.append("a packageRule enables automerge")
    aged = [rule for rule in rules if "minimumReleaseAge" in rule]
    major = {"matchUpdateTypes": ["major"]}
    expected = [(major, _age(policy["major_days"]))] + [
        (
            {
                "matchDatasources": [row["ecosystem"]],
                "matchPackageNames": [row["package"]],
                "matchSourceUrls": [row["source"]],
                "matchUpdateTypes": row["update_types"],
            },
            _age(row["days"] or policy["trusted_default_days"]),
        )
        for row in live
    ]
    actual = [(_matchers(rule), rule["minimumReleaseAge"]) for rule in aged]
    for item in expected:
        if item not in actual:
            findings.append(f"missing release-age rule {item}")
    for item in actual:
        if item not in expected:
            findings.append(f"release-age rule not in the policy {item}")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--exception", type=Path)
    parser.add_argument("--policy", type=Path, default=POLICY_PATH)
    parser.add_argument("--now", help="ISO time with zone; default is now")
    args = parser.parse_args(argv)
    try:
        policy = load_policy(json.loads(args.policy.read_text(encoding="utf-8")))
    except (ValueError, OSError) as error:
        print(json.dumps(_result("REFUSED", "invalid_policy", detail=str(error))))
        return 2
    candidate = json.loads(args.candidate.read_text(encoding="utf-8"))
    exception = (
        json.loads(args.exception.read_text(encoding="utf-8"))
        if args.exception
        else None
    )
    now = _time(args.now) if args.now else datetime.now(UTC)
    result = decide(candidate, now, exception, policy)
    print(json.dumps(result, sort_keys=True))
    return {"PASS": 0, "WAIT": 1}.get(result["result"], 2)


if __name__ == "__main__":
    sys.exit(main())
