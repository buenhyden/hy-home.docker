#!/usr/bin/env python3
"""OpenTelemetry GenAI span exporter and multi-dimension budget checker.

Converts safe `run-events.jsonl` metadata into an OTLP/JSON `resourceSpans`
payload without ever exporting prompts, environment values or secrets, and
checks observed execution metrics against the four budget ceilings declared in
`.agents/config/workspace-runtime-profile.json`. Ships with the runtime and
imports nothing from validation or QA code.
"""

import argparse
import hashlib
import json
import math
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import NoReturn

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
from scripts.lib import harness as diagnostic_secrets
from scripts.lib import harness as runtime_json

SOURCE_TREES = ()

PROFILE_PATH = Path(".agents/config/workspace-runtime-profile.json")
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
SAFE_TOKEN_RE = re.compile(r"^[A-Za-z0-9._/:+-]{1,192}$")
BARE_SECRET_RE = re.compile(r"(?:sk-[A-Za-z0-9_-]{16,}|(?:AKIA|ASIA)[0-9A-Z]{16})")
OK_OUTCOMES = frozenset({"pass", "passed", "accepted", "ok", "returned"})
ERROR_OUTCOMES = frozenset(
    {"fail", "failed", "error", "rejected", "stale", "blocked", "outside", "timeout"}
)
BUDGET_MAP = (
    ("steps", "max_steps", True),
    ("wall_time_sec", "max_wall_time_sec", False),
    ("tokens", "max_tokens", True),
    ("cost_usd", "max_cost_usd", False),
)
SAFE_STRING_ATTRS = (
    ("task_id", "workspace.task_id"),
    ("unit_id", "workspace.unit_id"),
    ("request_ref", "workspace.request_ref"),
    ("stage", "workspace.stage"),
    ("branch", "workspace.branch"),
    ("check_id", "workspace.check_id"),
    ("outcome", "workspace.outcome"),
)
SAFE_NUMERIC_ATTRS = (
    ("execution_ms", "workspace.duration_ms"),
    ("queue_ms", "workspace.queue_ms"),
    ("setup_ms", "workspace.setup_ms"),
    ("input_tokens", "gen_ai.usage.input_tokens"),
    ("output_tokens", "gen_ai.usage.output_tokens"),
    ("cost_usd", "gen_ai.usage.cost_usd"),
)


class BudgetError(ValueError):
    """Raised when budget limits or observed metrics are malformed."""


class _ArgParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)


def _hex_id(seed: str, length: int) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:length]


def _unix_nanos(raw: object) -> str:
    if not isinstance(raw, str) or not raw:
        return "0"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return "0"
    if dt.utcoffset() is None:
        return "0"
    delta = dt.astimezone(UTC) - EPOCH
    nanos = (
        delta.days * 86_400 + delta.seconds
    ) * 1_000_000_000 + delta.microseconds * 1_000
    return str(max(0, nanos))


def _is_finite_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _safe_str(value: object) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    if not SAFE_TOKEN_RE.fullmatch(value):
        return None
    if (
        diagnostic_secrets.contains_unredacted_credential(value)
        or diagnostic_secrets.GITHUB_TOKEN_RE.search(value)
        or BARE_SECRET_RE.search(value)
    ):
        return None
    return value


def _status_code(outcome: object) -> int:
    if not isinstance(outcome, str) or not outcome:
        return 0
    low = outcome.lower()
    if low in OK_OUTCOMES:
        return 1
    if low in ERROR_OUTCOMES:
        return 2
    return 0


def _attr(key: str, value: object) -> dict[str, object]:
    if isinstance(value, int) and not isinstance(value, bool):
        return {"key": key, "value": {"intValue": str(value)}}
    if isinstance(value, float):
        return {"key": key, "value": {"doubleValue": value}}
    return {"key": key, "value": {"stringValue": str(value)}}


def to_otlp_spans(
    events: list[dict], *, service_name: str = "workspace-harness"
) -> dict[str, object]:
    """Convert safe run-event dicts into an OTLP/JSON `resourceSpans` document."""
    records: list[tuple[int, dict, str, str, str | None, str]] = []
    run_span_id: dict[str, str] = {}
    run_parent: dict[str, str | None] = {}
    run_seed: dict[str, str] = {}

    for index, event in enumerate(events):
        if not isinstance(event, dict):
            continue
        run_id = _safe_str(event.get("run_id")) or f"run-{index}"
        parent_raw = _safe_str(event.get("parent_run_id"))
        parent = parent_raw if parent_raw and parent_raw != run_id else None
        seed = (
            _safe_str(event.get("request_ref"))
            or _safe_str(event.get("task_id"))
            or parent
            or run_id
        )
        span_id = _hex_id(f"{run_id}:{index}", 16)
        run_span_id.setdefault(run_id, span_id)
        run_parent.setdefault(run_id, parent)
        run_seed.setdefault(run_id, seed)
        records.append((index, event, run_id, span_id, parent, seed))

    def _root_seed(run_id: str, fallback_seed: str) -> str:
        cur = run_id
        visited = {cur}
        while (
            (nxt := run_parent.get(cur)) is not None
            and nxt in run_seed
            and nxt not in visited
        ):
            visited.add(nxt)
            cur = nxt
        return run_seed.get(cur, fallback_seed)

    spans: list[dict[str, object]] = []
    for _index, event, run_id, span_id, parent, seed in records:
        provider = _safe_str(event.get("provider")) or "unknown"
        action = _safe_str(event.get("action")) or "run"
        attributes: list[dict[str, object]] = [
            _attr("gen_ai.system", provider),
            _attr("gen_ai.operation.name", action),
        ]
        for field, attr_key in SAFE_STRING_ATTRS:
            val = _safe_str(event.get(field))
            if val is not None:
                attributes.append(_attr(attr_key, val))
        for field, attr_key in SAFE_NUMERIC_ATTRS:
            val = event.get(field)
            if _is_finite_number(val) and val >= 0:
                attributes.append(_attr(attr_key, val))
        span: dict[str, object] = {
            "traceId": _hex_id(_root_seed(run_id, seed), 32),
            "spanId": span_id,
            "name": f"{provider}.{action}",
            "kind": 1,
            "startTimeUnixNano": _unix_nanos(event.get("started_at")),
            "endTimeUnixNano": _unix_nanos(event.get("ended_at")),
            "attributes": attributes,
            "status": {"code": _status_code(event.get("outcome"))},
        }
        if parent and parent in run_span_id:
            span["parentSpanId"] = run_span_id[parent]
        spans.append(span)

    safe_service = _safe_str(service_name) or "workspace-harness"
    return {
        "resourceSpans": [
            {
                "resource": {"attributes": [_attr("service.name", safe_service)]},
                "scopeSpans": [
                    {
                        "scope": {"name": "workspace.harness.otel", "version": "1.0.0"},
                        "spans": spans,
                    }
                ],
            }
        ]
    }


def check_budgets(metrics: dict, budgets: dict) -> dict[str, object]:
    """Compare observed metrics against the four multi-dimension ceilings."""
    if not isinstance(metrics, dict) or not isinstance(budgets, dict):
        raise BudgetError("metrics and budgets must be JSON objects")
    violations: list[dict[str, object]] = []
    unmeasured: list[str] = []
    for metric_key, limit_key, integer_only in BUDGET_MAP:
        limit = budgets.get(limit_key)
        if not _is_finite_number(limit) or limit <= 0:
            raise BudgetError(f"{limit_key} must be a positive finite number")
        if integer_only and not (isinstance(limit, int) or limit.is_integer()):
            raise BudgetError(f"{limit_key} must be a positive integer")
        if metric_key not in metrics or metrics[metric_key] is None:
            unmeasured.append(limit_key)
            continue
        observed = metrics[metric_key]
        if not _is_finite_number(observed) or observed < 0:
            raise BudgetError(f"{metric_key} must be a non-negative finite number")
        if integer_only and not (isinstance(observed, int) or observed.is_integer()):
            raise BudgetError(f"{metric_key} must be a non-negative integer")
        if observed > limit:
            violations.append(
                {"dimension": limit_key, "observed": observed, "limit": limit}
            )
    return {
        "status": "exceeded" if violations else "within_budget",
        "violations": violations,
        "unmeasured": unmeasured,
    }


def _load_budgets(root: Path) -> dict:
    path = root / PROFILE_PATH
    if os.path.lexists(path) and (path.is_symlink() or not path.is_file()):
        raise BudgetError("runtime profile must be a regular non-symlink file")
    try:
        data = runtime_json.load_strict_json_bytes(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise BudgetError(f"cannot read runtime profile: {exc}") from None
    budgets = data.get("budgets") if isinstance(data, dict) else None
    if not isinstance(budgets, dict):
        raise BudgetError("runtime profile lacks a budgets object")
    return budgets


def _load_jsonl(path: Path) -> tuple[list[dict], int]:
    events: list[dict] = []
    skipped = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            obj = runtime_json.load_strict_json_bytes(line.encode("utf-8"))
        except ValueError:
            skipped += 1
            continue
        if isinstance(obj, dict):
            events.append(obj)
        else:
            skipped += 1
    return events, skipped


def main(argv: list[str] | None = None) -> int:
    desc = (__doc__ or "OTel GenAI exporter and budget checker").splitlines()[0]
    parser = _ArgParser(description=desc)
    sub = parser.add_subparsers(dest="command", required=True)
    p_export = sub.add_parser("export")
    p_export.add_argument("--input", type=Path, required=True)
    p_export.add_argument("--service", default="workspace-harness")
    p_budget = sub.add_parser("budget")
    p_budget.add_argument("--root", type=Path, default=Path.cwd())
    p_budget.add_argument("--steps", type=int, default=None)
    p_budget.add_argument("--wall-sec", type=float, default=None)
    p_budget.add_argument("--tokens", type=int, default=None)
    p_budget.add_argument("--cost", type=float, default=None)
    args = parser.parse_args(argv)
    try:
        if args.command == "export":
            events, skipped = _load_jsonl(args.input)
            payload = to_otlp_spans(events, service_name=args.service)
            if skipped:
                print(json.dumps({"skipped_lines": skipped}), file=sys.stderr)
            print(json.dumps(payload, ensure_ascii=False))
            return 0
        budgets = _load_budgets(args.root.resolve())
        result = check_budgets(
            {
                "steps": args.steps,
                "wall_time_sec": args.wall_sec,
                "tokens": args.tokens,
                "cost_usd": args.cost,
            },
            budgets,
        )
        print(json.dumps(result, ensure_ascii=False))
        return 1 if result["status"] == "exceeded" else 0
    except (BudgetError, OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
