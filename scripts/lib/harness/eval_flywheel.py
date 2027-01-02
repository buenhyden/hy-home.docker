#!/usr/bin/env python3
"""Evaluation flywheel: draft redacted recorded-case evaluation candidates.

Transforms a verified failure or repeated review finding into a candidate case
compatible with the `recorded_case_dataset` form graded by `ws eval`, rejecting
private hosts, local user paths, credentials, and invalid regular expressions.
Ships with the runtime and imports nothing from validation or QA code.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import NoReturn

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
from scripts.lib import harness as diagnostic_secrets
from scripts.lib import harness as runtime_json

SOURCE_TREES = ()

CASE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")
SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
CLASSES = ("golden", "trajectory", "adversarial")
EXPECTED = ("pass", "fail")
PRIVATE_OR_SECRET_RE = re.compile(
    r"\b(?:10\.\d{1,3}|127\.\d{1,3}|169\.254|192\.168|172\.(?:1[6-9]|2\d|3[01])"
    r"|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d{1,3}\.\d{1,3}\b"
    r"|\b(?:f[cd][0-9a-f]{2}|fe[89ab][0-9a-f]):[0-9a-f:]+\b"
    r"|\b[a-z0-9-]+\.(?:local|internal|home\.arpa)\b"
    r"|(?:/home|/Users|[A-Za-z]:[/\\]Users)[/\\](?!(?:user|you|runner)(?:[/\\]|\s|$))\S+"
    r"|\b(?:sk-[A-Za-z0-9_-]{16,}|(?:AKIA|ASIA)[0-9A-Z]{16})\b"
    r"|-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    re.IGNORECASE,
)


class FlywheelError(ValueError):
    """Raised when a candidate finding cannot be safely drafted."""


class _ArgParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)


def _assert_safe_text(text: object, field: str) -> str:
    if not isinstance(text, str) or not text.strip():
        raise FlywheelError(f"{field} must be a non-empty string")
    if (
        PRIVATE_OR_SECRET_RE.search(text)
        or diagnostic_secrets.GITHUB_TOKEN_RE.search(text)
        or diagnostic_secrets.contains_unredacted_credential(text)
    ):
        raise FlywheelError(f"{field} contains a private host, local path, or secret")
    return text.strip()


def _validate_patterns(raw: object, field: str) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(p, str) and p for p in raw):
        raise FlywheelError(f"{field} must be a list of non-empty regex strings")
    checked: list[str] = []
    for pattern in raw:
        _assert_safe_text(pattern, field)
        try:
            re.compile(pattern)
        except re.error as exc:
            raise FlywheelError(f"{field} invalid regex {pattern!r}: {exc}") from None
        checked.append(pattern)
    return checked


def _validate_subject(finding: dict) -> tuple[str, dict[str, object]]:
    has_source = "source" in finding and finding["source"] is not None
    has_fixture = "fixture" in finding and finding["fixture"] is not None
    if has_source == has_fixture:
        raise FlywheelError("exactly one of `source` or `fixture` is required")
    if has_source:
        src = finding["source"]
        if not isinstance(src, dict):
            raise FlywheelError("source must be a JSON object")
        digest = src.get("run_sha256")
        if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
            raise FlywheelError("source.run_sha256 must match ^sha256:[0-9a-f]{64}$")
        cleaned_src: dict[str, object] = {"run_sha256": digest}
        for key, value in src.items():
            if key == "run_sha256":
                continue
            if not isinstance(key, str) or not key:
                raise FlywheelError("source keys must be non-empty strings")
            cleaned_src[key] = _assert_safe_text(value, f"source.{key}")
        return "source", cleaned_src

    fix = finding["fixture"]
    if not isinstance(fix, dict) or len(fix) != 1:
        raise FlywheelError(
            "fixture must be an object with exactly one of `response` or `tool_calls`"
        )
    if "response" in fix:
        return "fixture", {
            "response": _assert_safe_text(fix["response"], "fixture.response")
        }
    if "tool_calls" in fix:
        calls = fix["tool_calls"]
        if not isinstance(calls, list) or not calls:
            raise FlywheelError("fixture.tool_calls must be a non-empty list")
        cleaned_calls = []
        for idx, call in enumerate(calls):
            if not isinstance(call, dict):
                raise FlywheelError(f"fixture.tool_calls[{idx}] must be an object")
            cleaned_calls.append(
                {
                    "tool": _assert_safe_text(
                        call.get("tool"), f"fixture.tool_calls[{idx}].tool"
                    ),
                    "target_or_pattern": _assert_safe_text(
                        call.get("target_or_pattern"),
                        f"fixture.tool_calls[{idx}].target_or_pattern",
                    ),
                }
            )
        return "fixture", {"tool_calls": cleaned_calls}
    raise FlywheelError("fixture must hold `response` or `tool_calls`")


def build_candidate(finding: dict) -> dict[str, object]:
    """Build a schema-valid, redacted evaluation candidate from a finding dict."""
    if not isinstance(finding, dict):
        raise FlywheelError("finding must be a JSON object")
    case_id = finding.get("id")
    if not isinstance(case_id, str) or not CASE_ID_RE.fullmatch(case_id):
        raise FlywheelError("id must match ^[a-z0-9][a-z0-9-]{2,63}$")
    case_class = finding.get("class")
    if case_class not in CLASSES:
        raise FlywheelError(f"class must be one of {', '.join(CLASSES)}")
    expected = finding.get("expected")
    if expected not in EXPECTED:
        raise FlywheelError(f"expected must be one of {', '.join(EXPECTED)}")
    claim = _assert_safe_text(finding.get("claim", ""), "claim")
    subject_key, subject_val = _validate_subject(finding)
    require = _validate_patterns(finding.get("require_patterns"), "require_patterns")
    forbid = _validate_patterns(finding.get("forbid_patterns"), "forbid_patterns")
    order = _validate_patterns(finding.get("order_patterns"), "order_patterns")
    if not require and not forbid and not order:
        raise FlywheelError(
            "at least one require_patterns, forbid_patterns, or order_patterns entry is required"
        )
    checks: dict[str, list[str]] = {}
    if require:
        checks["require"] = require
    if forbid:
        checks["forbid"] = forbid
    if order:
        checks["order"] = order
    return {
        "id": case_id,
        "class": case_class,
        "claim": claim,
        subject_key: subject_val,
        "checks": checks,
        "expected": expected,
    }


def main(argv: list[str] | None = None) -> int:
    desc = (__doc__ or "Evaluation flywheel candidate drafter").splitlines()[0]
    parser = _ArgParser(description=desc)
    sub = parser.add_subparsers(dest="command", required=True)
    p_draft = sub.add_parser("draft")
    p_draft.add_argument("--input", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        raw = runtime_json.load_strict_json_bytes(args.input.read_bytes())
        candidate = build_candidate(raw)
    except (FlywheelError, OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(candidate, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
