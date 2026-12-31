"""Release-age gate: the 7/14/0/trusted policy, artifact identity and Renovate parity."""

from __future__ import annotations

import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path

from scripts.lib.supply_chain.release_age_gate import (
    POLICY_PATH,
    decide,
    load_policy,
    main,
    renovate_findings,
)

ROOT = Path(__file__).resolve().parents[3]
DIGEST = "sha256:" + "a" * 64
OTHER = "sha256:" + "b" * 64
PUBLISHED = datetime(2026, 12, 1, 12, 51, 1, tzinfo=UTC)
CANDIDATE = {
    "ecosystem": "docker",
    "package": "qdrant/qdrant",
    "service": "qdrant",
    "target": "v1.20.3-unprivileged",
    "digest": DIGEST,
    "update_type": "patch",
    "published_at": "2026-12-01T12:51:01Z",
    "source": "https://github.com/qdrant/qdrant",
    "previous": {
        "target": "v1.20.2-unprivileged",
        "digest": OTHER,
        "published_at": "2026-11-01T00:00:00Z",
    },
}
EARLY = datetime(2026, 12, 3, tzinfo=UTC)
LATE = datetime(2026, 12, 8, 12, 51, 1, tzinfo=UTC)
SECOND = timedelta(seconds=1)


def at(days: int) -> datetime:
    return PUBLISHED + timedelta(days=days)


def exception(**changes):
    row = {
        "exception_id": "SEC-EX-1",
        "service": "qdrant",
        "target": "v1.20.3-unprivileged",
        "digest": DIGEST,
        "advisory": "https://github.com/qdrant/qdrant/security/advisories/GHSA-test",
        "severity": "high",
        "approved_by": "@buenhyden",
        "approved_at": "2026-12-02T00:00:00Z",
        "not_before": "2026-12-02T00:00:00Z",
        "expires_at": "2026-12-05T00:00:00Z",
        "consumed": False,
    }
    row.update(changes)
    return row


def trusted(**changes):
    row = {
        "id": "TRUST-1",
        "ecosystem": "docker",
        "package": "qdrant/qdrant",
        "source": "https://github.com/qdrant/qdrant",
        "update_types": ["patch", "minor"],
        "days": None,
        "owner": "@buenhyden",
        "reason": "Upstream signs and publishes its own images",
        "expires_at": "2027-01-01T00:00:00Z",
    }
    row.update(changes)
    return row


def policy(*entries):
    data = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    data["trusted_entries"] = list(entries)
    return load_policy(data)


class ReleaseAgeGateTests(unittest.TestCase):
    def test_soak_not_elapsed_waits(self):
        result = decide(CANDIDATE, EARLY)
        self.assertEqual(result["result"], "WAIT")
        self.assertEqual(result["eligible_after"], "2026-12-08T12:51:01+00:00")

    def test_soak_elapsed_passes_at_exactly_seven_days(self):
        result = decide(CANDIDATE, LATE)
        self.assertEqual((result["result"], result["via"]), ("PASS", "soak"))
        self.assertEqual((result["classification"], result["wait_days"]), ("patch", 7))

    def test_missing_timestamp_never_claims_age(self):
        for value in (None, "", "2026-12-01T12:51:01"):
            with self.subTest(value=value):
                result = decide({**CANDIDATE, "published_at": value}, LATE)
                self.assertEqual(
                    (result["result"], result["reason"], result["timestamp_status"]),
                    ("REFUSED", "no_release_timestamp", "unverified"),
                )

    def test_future_timestamp_is_unverified_not_elapsed(self):
        result = decide({**CANDIDATE, "published_at": "2026-12-20T00:00:00Z"}, LATE)
        self.assertEqual(
            (result["result"], result["reason"], result["timestamp_status"]),
            ("REFUSED", "future_release_timestamp", "unverified"),
        )

    def test_update_type_must_be_explicit(self):
        for value in (None, "pin", "lockFileMaintenance"):
            with self.subTest(value=value):
                result = decide({**CANDIDATE, "update_type": value}, LATE)
                self.assertEqual(
                    (result["result"], result["reason"]),
                    ("REFUSED", "unclassified_update"),
                )

    def test_minor_patch_major_boundaries(self):
        cases = [
            ("patch", 7),
            ("minor", 7),
            ("major", 14),
        ]
        for kind, days in cases:
            with self.subTest(kind=kind):
                row = {**CANDIDATE, "update_type": kind}
                self.assertEqual(decide(row, at(days) - SECOND)["result"], "WAIT")
                passed = decide(row, at(days))
                self.assertEqual(passed["result"], "PASS")
                self.assertEqual(passed["wait_days"], days)

    def test_major_still_waits_after_seven_days(self):
        result = decide({**CANDIDATE, "update_type": "major"}, at(7))
        self.assertEqual((result["result"], result["wait_days"]), ("WAIT", 14))

    def test_trusted_entry_allows_one_to_three_days(self):
        for days, expected in ((1, 1), (2, 2), (3, 3), (None, 2)):
            with self.subTest(days=days):
                rules = policy(trusted(days=days))
                self.assertEqual(
                    decide(CANDIDATE, at(expected) - SECOND, policy=rules)["result"],
                    "WAIT",
                )
                passed = decide(CANDIDATE, at(expected), policy=rules)
                self.assertEqual(
                    (passed["result"], passed["classification"], passed["trusted"]),
                    ("PASS", "trusted", "TRUST-1"),
                )

    def test_trusted_entry_outside_range_or_scope_is_invalid(self):
        bad = [
            trusted(days=0),
            trusted(days=4),
            trusted(package="qdrant/*"),
            trusted(package="/^qdrant/"),
            trusted(update_types=["major"]),
            trusted(update_types=[]),
            trusted(owner=""),
            trusted(reason=""),
            trusted(source="http://example.invalid"),
            trusted(expires_at="2027-01-01"),
            {k: v for k, v in trusted().items() if k != "owner"},
        ]
        for row in bad:
            with self.subTest(row=row), self.assertRaises(ValueError):
                policy(row)

    def test_trusted_entry_does_not_cover_other_scope_or_expired(self):
        cases = [
            ("other package", trusted(package="qdrant/other")),
            ("other ecosystem", trusted(ecosystem="github-tags")),
            ("type not listed", trusted(update_types=["patch"])),
            ("expired", trusted(expires_at="2026-12-02T00:00:00Z")),
        ]
        candidate = {**CANDIDATE, "update_type": "minor"}
        for name, row in cases:
            with self.subTest(name=name):
                result = decide(candidate, at(3), policy=policy(row))
                self.assertEqual((result["result"], result["wait_days"]), ("WAIT", 7))

    def test_trusted_entry_never_shortens_major(self):
        rules = policy(trusted())
        result = decide({**CANDIDATE, "update_type": "major"}, at(3), policy=rules)
        self.assertEqual((result["result"], result["wait_days"]), ("WAIT", 14))

    def test_label_bot_or_requester_text_grants_nothing(self):
        claims = {
            "labels": ["security", "trusted"],
            "author": "renovate[bot]",
            "security": True,
            "trusted": True,
            "note": "requester says this is a verified security fix",
        }
        result = decide({**CANDIDATE, **claims}, at(1))
        self.assertEqual((result["result"], result["wait_days"]), ("WAIT", 7))

    def test_valid_exception_passes_early_as_security_and_keeps_other_gates(self):
        result = decide(CANDIDATE, EARLY, exception())
        self.assertEqual((result["result"], result["via"]), ("PASS", "exception"))
        self.assertEqual(
            (result["classification"], result["wait_days"]), ("security", 0)
        )
        self.assertIn("apply approval", result["still_required"])

    def test_backport_security_fix_is_bound_by_exception_not_update_type(self):
        backport = {
            **CANDIDATE,
            "target": "v1.19.9-unprivileged",
            "update_type": "major",
        }
        row = exception(target="v1.19.9-unprivileged")
        result = decide(backport, EARLY, row)
        self.assertEqual(
            (result["result"], result["classification"]), ("PASS", "security")
        )

    def test_exception_refusals(self):
        cases = [
            ("target_mismatch", exception(digest=OTHER)),
            ("target_mismatch", exception(service="loki")),
            ("target_mismatch", exception(target="v1.20.4-unprivileged")),
            ("unapproved", exception(approved_by="")),
            ("consumed", exception(consumed=True)),
            ("expired", exception(expires_at="2026-12-02T12:00:00Z")),
            ("invalid_window", exception(not_before="2026-12-05T00:00:00Z")),
            ("invalid_exception", exception(advisory="http://example.invalid/x")),
            ("severity_below_threshold", exception(severity="low")),
            ("severity_below_threshold", exception(severity="moderate")),
            ("severity_below_threshold", exception(severity="medium")),
            ("cvss_below_threshold", exception(severity="high", cvss=6.9)),
            ("invalid_exception", exception(severity="unknown")),
            ("invalid_exception", exception(severity="high", cvss=11.0)),
            ("invalid_exception", exception(severity="high", kev="yes")),
            ("invalid_exception", exception(severity="high", epss=1.5)),
        ]
        for reason, row in cases:
            with self.subTest(reason=reason, row=row):
                result = decide(CANDIDATE, EARLY, row)
                self.assertEqual(
                    (result["result"], result["reason"]), ("REFUSED", reason)
                )

    def test_critical_and_high_with_cvss_kev_epss_pass_early(self):
        for row in (
            exception(severity="critical", cvss=9.8, kev=True, epss=0.92),
            exception(severity="high", cvss=7.0, kev=False, epss=0.15),
        ):
            with self.subTest(row=row):
                result = decide(CANDIDATE, EARLY, row)
                self.assertEqual(
                    (result["result"], result["via"]), ("PASS", "exception")
                )
                self.assertEqual(result["severity"], row["severity"])
                self.assertEqual(result["cvss"], row["cvss"])

    def test_exception_before_not_before_waits(self):
        row = exception(not_before="2026-12-04T00:00:00Z")
        self.assertEqual(decide(CANDIDATE, EARLY, row)["result"], "WAIT")

    def test_same_tag_new_digest_cannot_reuse_old_release_time(self):
        previous = {
            "target": CANDIDATE["target"],
            "digest": OTHER,
            "published_at": CANDIDATE["published_at"],
        }
        result = decide(
            {**CANDIDATE, "update_type": "digest", "previous": previous}, LATE
        )
        self.assertEqual(
            (result["result"], result["reason"], result["timestamp_status"]),
            ("REFUSED", "reused_release_timestamp", "unverified"),
        )

    def test_same_tag_new_digest_waits_from_its_own_publication(self):
        previous = {
            "target": CANDIDATE["target"],
            "digest": OTHER,
            "published_at": "2026-11-01T00:00:00Z",
        }
        row = {**CANDIDATE, "update_type": "digest", "previous": previous}
        self.assertEqual(decide(row, at(7) - SECOND)["result"], "WAIT")
        self.assertEqual(decide(row, at(7))["classification"], "digest")

    def test_same_tag_identity_change_must_be_classified_as_digest(self):
        previous = {
            "target": CANDIDATE["target"],
            "digest": OTHER,
            "published_at": "2026-11-01T00:00:00Z",
        }
        result = decide({**CANDIDATE, "previous": previous}, LATE)
        self.assertEqual(
            (result["result"], result["reason"]),
            ("REFUSED", "artifact_identity_changed"),
        )

    def test_digest_update_without_previous_identity_is_refused(self):
        result = decide({**CANDIDATE, "update_type": "digest"}, LATE)
        self.assertEqual(
            (result["result"], result["reason"]),
            ("REFUSED", "artifact_identity_changed"),
        )

    def test_action_commit_sha_change_under_same_tag(self):
        old_sha, new_sha = "1" * 40, "2" * 40
        action = {
            "ecosystem": "github-tags",
            "package": "actions/checkout",
            "service": "ci",
            "target": "v6.1.0",
            "digest": new_sha,
            "update_type": "digest",
            "published_at": "2026-12-01T12:51:01Z",
            "previous": {
                "target": "v6.1.0",
                "digest": old_sha,
                "published_at": "2026-12-01T12:51:01Z",
            },
        }
        self.assertEqual(decide(action, LATE)["reason"], "reused_release_timestamp")
        action["previous"]["published_at"] = "2026-10-01T00:00:00Z"
        self.assertEqual(decide(action, LATE)["result"], "PASS")

    def test_invalid_identity_is_refused(self):
        for value in ("", "sha256:abc", "latest", "g" * 40):
            with self.subTest(value=value):
                result = decide({**CANDIDATE, "digest": value}, LATE)
                self.assertEqual(result["reason"], "invalid_candidate")

    def test_policy_values_are_the_approved_ones(self):
        data = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
        load_policy(data)
        for key, value in (
            ("patch_days", 6),
            ("minor_days", 8),
            ("digest_days", 1),
            ("major_days", 13),
            ("security_days", 1),
            ("trusted_default_days", 4),
            ("trusted_allowed_days", [1, 2, 3, 5]),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                load_policy({**data, key: value})

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "candidate.json"
            path.write_text(json.dumps(CANDIDATE), encoding="utf-8")
            runs = {}
            for now in ("2026-12-03T00:00:00Z", "2026-12-09T00:00:00Z"):
                out = io.StringIO()
                with redirect_stdout(out):
                    code = main(["--candidate", str(path), "--now", now])
                runs[now] = (code, json.loads(out.getvalue())["result"])
            bad = Path(tmp) / "policy.json"
            bad.write_text(json.dumps({"schema_version": "1.0.0"}), encoding="utf-8")
            with redirect_stdout(io.StringIO()) as out:
                code = main(["--candidate", str(path), "--policy", str(bad)])
            runs["bad policy"] = (code, json.loads(out.getvalue())["reason"])
        self.assertEqual(runs["2026-12-03T00:00:00Z"], (1, "WAIT"))
        self.assertEqual(runs["2026-12-09T00:00:00Z"], (0, "PASS"))
        self.assertEqual(runs["bad policy"], (2, "invalid_policy"))


class RenovateParityTests(unittest.TestCase):
    def setUp(self):
        self.renovate = json.loads(
            (ROOT / "renovate.json5").read_text(encoding="utf-8")
        )
        self.policy = load_policy(json.loads(POLICY_PATH.read_text(encoding="utf-8")))

    def test_tracked_renovate_config_matches_the_policy(self):
        self.assertEqual(
            renovate_findings(self.policy, self.renovate, datetime.now(UTC)), []
        )

    def drift(self, change, rules=None):
        config = copy.deepcopy(self.renovate)
        change(config)
        return renovate_findings(rules or self.policy, config, EARLY)

    def test_drift_is_reported(self):
        def major_rule(config):
            return next(
                rule
                for rule in config["packageRules"]
                if rule.get("matchUpdateTypes") == ["major"]
                and "minimumReleaseAge" in rule
            )

        cases = {
            "base age": lambda c: c.update(minimumReleaseAge="3 days"),
            "major age": lambda c: major_rule(c).update(minimumReleaseAge="7 days"),
            "major scoped": lambda c: major_rule(c).update(matchManagers=["npm"]),
            "major removed": lambda c: c["packageRules"].remove(major_rule(c)),
            "automerge": lambda c: c["packageRules"].append(
                {"matchManagers": ["npm"], "automerge": True}
            ),
            "global automerge": lambda c: c.update(automerge=True),
            "security automerge": lambda c: c["vulnerabilityAlerts"].update(
                automerge=True
            ),
            "security delay": lambda c: c["vulnerabilityAlerts"].update(
                minimumReleaseAge="1 day"
            ),
            "osv alerts off": lambda c: c.update(osvVulnerabilityAlerts=False),
            "unlisted trusted": lambda c: c["packageRules"].append(
                {"matchPackageNames": ["qdrant/qdrant"], "minimumReleaseAge": "2 days"}
            ),
        }
        for name, change in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(self.drift(change), [])

    def test_trusted_entry_needs_its_exact_renovate_rule(self):
        rules = policy(trusted(days=3))
        self.assertNotEqual(renovate_findings(rules, self.renovate, EARLY), [])
        rule = {
            "description": "TRUST-1",
            "matchDatasources": ["docker"],
            "matchPackageNames": ["qdrant/qdrant"],
            "matchSourceUrls": ["https://github.com/qdrant/qdrant"],
            "matchUpdateTypes": ["patch", "minor"],
            "minimumReleaseAge": "3 days",
        }
        config = copy.deepcopy(self.renovate)
        config["packageRules"].append(rule)
        self.assertEqual(renovate_findings(rules, config, EARLY), [])
        rule["matchPackageNames"] = ["qdrant/*"]
        self.assertNotEqual(renovate_findings(rules, config, EARLY), [])


class ReviewFixTests(unittest.TestCase):
    def test_previous_release_time_must_be_verifiable(self):
        for value in (None, "not-a-time", "2026-11-01T00:00:00"):
            with self.subTest(value=value):
                previous = {**CANDIDATE["previous"], "published_at": value}
                if value is None:
                    del previous["published_at"]
                result = decide({**CANDIDATE, "previous": previous}, LATE)
                self.assertEqual(
                    (result["result"], result["reason"], result["timestamp_status"]),
                    ("REFUSED", "no_previous_release_timestamp", "unverified"),
                )

    def test_same_tag_previous_time_must_be_verifiable(self):
        previous = {"target": CANDIDATE["target"], "digest": OTHER}
        result = decide(
            {**CANDIDATE, "update_type": "digest", "previous": previous}, LATE
        )
        self.assertEqual(result["reason"], "no_previous_release_timestamp")

    def test_trusted_entry_needs_the_same_source(self):
        rules = policy(trusted(days=2))
        for source in ("https://github.com/other/qdrant", None):
            with self.subTest(source=source):
                row = {**CANDIDATE, "source": source}
                if source is None:
                    del row["source"]
                result = decide(row, at(3), policy=rules)
                self.assertEqual((result["result"], result["wait_days"]), ("WAIT", 7))

    def test_previous_identity_is_required_unless_first_adoption(self):
        bare = {k: v for k, v in CANDIDATE.items() if k != "previous"}
        self.assertEqual(decide(bare, LATE)["reason"], "missing_previous")
        bad = [
            {"target": "", "digest": OTHER, "published_at": "2026-11-01T00:00:00Z"},
            {
                "target": "v1",
                "digest": "sha256:abc",
                "published_at": "2026-11-01T00:00:00Z",
            },
            "v1.20.2",
        ]
        for previous in bad:
            with self.subTest(previous=previous):
                result = decide({**bare, "previous": previous}, LATE)
                self.assertEqual(result["reason"], "invalid_previous")
        for marker in ("true", 1):
            with self.subTest(marker=marker):
                result = decide({**bare, "first_adoption": marker}, LATE)
                self.assertEqual(result["reason"], "missing_previous")
        first = decide({**bare, "first_adoption": True}, LATE)
        self.assertEqual(first["result"], "PASS")
        digest_first = decide(
            {**bare, "update_type": "digest", "first_adoption": True}, LATE
        )
        self.assertEqual(digest_first["reason"], "artifact_identity_changed")

    def test_expired_trusted_entry_is_a_parity_finding(self):
        renovate = json.loads((ROOT / "renovate.json5").read_text(encoding="utf-8"))
        rules = policy(trusted(days=2, expires_at="2026-12-02T00:00:00Z"))
        findings = renovate_findings(rules, renovate, EARLY)
        self.assertTrue(any("expired" in item for item in findings))
        rule = {
            "matchDatasources": ["docker"],
            "matchPackageNames": ["qdrant/qdrant"],
            "matchSourceUrls": ["https://github.com/qdrant/qdrant"],
            "matchUpdateTypes": ["patch", "minor"],
            "minimumReleaseAge": "2 days",
        }
        renovate["packageRules"].append(rule)
        findings = renovate_findings(rules, renovate, EARLY)
        self.assertTrue(any("expired" in item for item in findings))
        self.assertTrue(any("not in the policy" in item for item in findings))


if __name__ == "__main__":
    unittest.main()
