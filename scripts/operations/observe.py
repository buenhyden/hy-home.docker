#!/usr/bin/env python3
"""Join what the agent tools and scheduled jobs left in one time window.

`report` reads, without writing, the capture, analysis and forecast stores,
the dispatch run reports and the journal of the scheduled units, and counts
what happened between `--since` and `--until` (default: the last 24 hours).
Every failure names its owner and the next step. Journal lines are only
counted, and fields that workers can write are echoed only in a fixed shape, so no log text, prompt
or secret is copied into the report. A store that cannot be read, a journal
that hides lines, and a daily unit with no run in a window of a day or more
are failures, not zeros; a day here is 29 hours, for the timer delay and run time. The report states its own run time as the
observation cost, and what it cannot measure. It is an on-demand view,
never a gate and never an approval.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import re
import sqlite3
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.lib.hooks import session_capture as capture  # noqa: E402
from scripts.lib.ops import memory_layout, store_identity  # noqa: E402
from scripts.operations import session_analysis as analysis  # noqa: E402
from scripts.operations import task_forecast  # noqa: E402
from scripts.operations.agent_memory import MemoryStoreError  # noqa: E402

# C03: CLI provider workers are retired; their run reports stay readable
# until the dispatch runs expire.
LEGACY_CLI_PROVIDERS = ("claude", "codex")
# The only provider labels the report echoes; any other name is unrecognised.
KNOWN_PROVIDERS = frozenset(
    {*LEGACY_CLI_PROVIDERS, "native", *(f"native:{p}" for p in task_forecast.PROVIDERS)}
)
RUNBOOK = "RUN-0021"
# unit -> (journal scope, owner, next step); each runs at least once a day.
WATCHED = {
    "hyhome-backup.service": (
        "system",
        f"{RUNBOOK} backup / @buenhyden",
        f"journalctl -u hyhome-backup.service; {RUNBOOK} step 4 and step 7",
    ),
    f"{analysis.UNIT}.service": (
        "user",
        "HARNESS-MAINTENANCE scheduled session analysis / @buenhyden",
        f"journalctl --user -u {analysis.UNIT}.service; session_analysis.py status",
    ),
}
# A renamed unit keeps the runs it made under its earlier name.
ALIASES = {f"{analysis.UNIT}.service": (f"{analysis.LEGACY_UNIT}.service",)}
CAPTURE_OWNER = "HARNESS-MAINTENANCE session capture / @buenhyden"
ANALYSIS_OWNER = WATCHED[f"{analysis.UNIT}.service"][1]
DISPATCH_OWNER = "HARNESS-MAINTENANCE parallel work dispatch / @buenhyden"
FORECAST_OWNER = "HARNESS-MAINTENANCE task forecast / @buenhyden"
TASK_REF = re.compile(r"SPEC-\d{4}-TSK-\d{4}")
RUN_ID = re.compile(r"\d{8}T\d{6}-[0-9a-f]{6}|native-[0-9a-f]{16}")
RUN_STATES = ("succeeded", "failed", "cancelled")
FAILED_ANALYSIS = ("failed", "cancelled", "fenced")
RESTRICTED = "not seeing messages from other users"
# A daily unit may start up to 30 minutes late and run up to 4 hours, so two
# finished runs can lie further apart than one day.
MISSED_RUN_WINDOW = dt.timedelta(hours=29)
UNMEASURED = [
    "queue wait before jobs outside dispatch runs",
    "context loading inside agents and reviewers",
    "billed money cost; dispatch shows only the provider CLI's own estimate",
    "analysis runs before the last one that ended other than complete",
    "whether a backup run was started by its timer or by hand",
]
TIMER_RESULT = re.compile(r"[a-z][a-z-]{0,30}")
# The tables each store may hold; anything else is another purpose's store,
# reported unavailable and never read.
OWN_TABLES = {
    "sessions": capture.CAPTURE_TABLES,
    "analysis": analysis.ANALYSIS_TABLES,
    "forecast": store_identity.TABLES["task-forecast"] | {"store_meta"},
}
# A task type whose check phase exceeds this share of its phase time in at
# least analysis.REPEAT_MIN completed tasks becomes a review candidate.
CHECK_SHARE = 0.5
SAFE_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}")


def _recorded(text, kind: type):
    """A forecast row's JSON column as `kind` (list of objects or object of
    numbers), {} or [] when absent, or None when malformed."""
    if text is None:
        return kind()
    try:
        value = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(value, kind):
        return None
    if kind is list and not all(isinstance(item, dict) for item in value):
        return None
    if kind is dict and not all(
        item is None or _number(item) is not None for item in value.values()
    ):
        return None
    return value


class StoreUnavailable(Exception):
    """A store that exists but cannot be read as one."""


def _when(value: str) -> dt.datetime:
    parsed = dt.datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError(f"time needs a UTC offset: {value}")
    return parsed


def _in(value, since: dt.datetime, until: dt.datetime) -> bool:
    try:
        return isinstance(value, str) and since <= _when(value) < until
    except ValueError:
        return False


def _rows(path: Path, query: str, own: frozenset[str] | None = None) -> list:
    """Rows from a store opened read-only; [] when it does not exist.

    A store holding a table outside `own` is unavailable, read no further."""
    if not path.exists() and not path.is_symlink():
        return []
    if path.is_symlink() or not path.is_file():
        raise StoreUnavailable(path.name)
    try:
        if own is not None:
            capture.refuse_foreign(path, own)
    except (OSError, sqlite3.Error) as error:
        raise StoreUnavailable(path.name) from error
    try:
        connection = sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
        connection.row_factory = sqlite3.Row
        try:
            return connection.execute(query).fetchall()
        finally:
            connection.close()
    except sqlite3.Error as error:
        raise StoreUnavailable(path.name) from error


def system_journal(unit: str, scope: str, since: str, until: str) -> list[str]:
    stamp = "%Y-%m-%d %H:%M:%S UTC"
    command = ["journalctl", "--no-pager", "-o", "cat", "-u", unit]
    if scope == "user":
        command.insert(1, "--user")
    command += [
        "--since", _when(since).astimezone(dt.UTC).strftime(stamp),
        "--until", _when(until).astimezone(dt.UTC).strftime(stamp),
    ]  # fmt: skip
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise OSError(f"journalctl exited {done.returncode}")
    if RESTRICTED in done.stderr:
        raise OSError("journal hides other users' and system lines")
    return done.stdout.splitlines()


def system_timer(unit: str, scope: str) -> dict:
    """The unit's timer: last trigger, next run and the service's last result."""

    def show(name: str, *props: str) -> dict:
        command = ["systemctl", "show", name, *(f"--property={p}" for p in props)]
        if scope == "user":
            command.insert(1, "--user")
        done = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "TZ": "UTC", "LC_ALL": "C"},
        )
        if done.returncode != 0:
            raise OSError(f"systemctl exited {done.returncode}")
        return dict(
            line.split("=", 1) for line in done.stdout.splitlines() if "=" in line
        )

    def stamp(value: str | None) -> str | None:
        try:
            parsed = dt.datetime.strptime(value or "", "%a %Y-%m-%d %H:%M:%S UTC")
        except ValueError:
            return None
        return parsed.replace(tzinfo=dt.UTC).isoformat()

    timer = show(
        unit.removesuffix(".service") + ".timer",
        "LastTriggerUSec", "NextElapseUSecRealtime",
    )  # fmt: skip
    service = show(unit, "Result")
    return {
        "last_trigger": stamp(timer.get("LastTriggerUSec")),
        "next_run": stamp(timer.get("NextElapseUSecRealtime")),
        "last_result": service.get("Result"),
    }


def _reason(text: str | None) -> str:
    """A capture reason without the counts it embeds, so one cause is one row."""
    return re.sub(r"\b\d+ ", "", text or "unknown").strip()


def _number(value) -> float | None:
    return (
        value
        if isinstance(value, (int, float)) and not isinstance(value, bool)
        else None
    )


def report(
    directory: Path,
    since: str,
    until: str,
    journal=system_journal,
    timers=None,
    native_runs: Path | None = None,
) -> dict:
    started = time.monotonic()
    low, high = _when(since), _when(until)
    if low >= high:
        raise ValueError("--since must be earlier than --until")
    failures = []

    def fail(source: str, item: str, count: int, owner: str, step: str) -> None:
        failures.append(
            {
                "source": source,
                "item": item,
                "count": count,
                "owner": owner,
                "next": step,
            }
        )

    unavailable: set[str] = set()

    def rows(source: str, owner: str, key: str, query: str) -> list[sqlite3.Row]:
        store = memory_layout.path(directory, key)
        try:
            return _rows(store, query, OWN_TABLES.get(key))
        except StoreUnavailable:
            if key not in unavailable:
                unavailable.add(key)
                fail(source, f"{store.name} unavailable", 1, owner, f"check {store}")
            return []

    # Capture: events and the incomplete sessions active inside the window.
    events = rows(
        "capture", CAPTURE_OWNER, "sessions",
        "SELECT session_id, occurred_at FROM events",
    )  # fmt: skip
    active = {row["session_id"] for row in events if _in(row["occurred_at"], low, high)}
    sessions = rows(
        "capture", CAPTURE_OWNER, "sessions",
        "SELECT session_id, completeness, reason FROM sessions",
    )  # fmt: skip
    incomplete = collections.Counter(
        _reason(row["reason"])
        for row in sessions
        if row["completeness"] != "complete" and row["session_id"] in active
    )
    degraded = memory_layout.path(directory, "degraded_log")
    try:
        lines = capture.degraded_lines(directory)
    except (OSError, UnicodeDecodeError):
        lines = []
        fail("capture", "degraded.log unavailable", 1, CAPTURE_OWNER,
             f"check {degraded}")  # fmt: skip
    # A write the state/generation gate refused is expected under a fence and
    # is counted apart; only the rest are capture failures.
    window = [line for line in lines if _in(line[:25], low, high)]
    refused = sum(capture.GATE_REFUSED in line.split()[3:4] for line in window)
    degraded_count = len(window) - refused
    result = {
        "since": since,
        "until": until,
        "capture": {
            "events": sum(_in(row["occurred_at"], low, high) for row in events),
            "incomplete_sessions": sum(incomplete.values()),
            "capture_failures": degraded_count,
            "gate_refusals": refused,
        },
    }
    for reason, count in sorted(incomplete.items()):
        fail(
            "capture", reason, count, CAPTURE_OWNER,
            "session_capture status; decide the capture-gap candidate",
        )  # fmt: skip
    if degraded_count:
        fail(
            "capture", "degraded.log", degraded_count, CAPTURE_OWNER,
            f"read {degraded}",
        )  # fmt: skip

    # Analysis: the runs table holds complete runs only; the status file holds
    # the last run whatever its end.
    runs = rows(
        "analysis", ANALYSIS_OWNER, "analysis",
        "SELECT state, trigger, started_at FROM runs",
    )  # fmt: skip
    windowed = [row for row in runs if _in(row["started_at"], low, high)]
    run_states = collections.Counter(row["state"] for row in windowed)
    # Scheduled and manual runs apart, so a hand run never stands in for the timer.
    triggers = collections.Counter(
        row["trigger"] if row["trigger"] in ("manual", "scheduled") else "unknown"
        for row in windowed
    )
    pending = rows(
        "analysis", ANALYSIS_OWNER, "analysis",
        "SELECT COUNT(*) AS n FROM candidates WHERE decision = 'pending'",
    )  # fmt: skip
    status_path = memory_layout.path(directory, "analysis_status")
    last = None
    if status_path.is_symlink() or (status_path.exists() and not status_path.is_file()):
        fail("analysis", "analysis-status.json unavailable", 1, ANALYSIS_OWNER,
             f"check {status_path}")  # fmt: skip
    elif status_path.is_file():
        try:
            status = json.loads(status_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            status = None
            fail("analysis", "analysis-status.json unreadable", 1, ANALYSIS_OWNER,
                 "session_analysis.py status")  # fmt: skip
        if isinstance(status, dict) and _in(status.get("started_at"), low, high):
            state = status.get("state")
            last = (
                state
                if state in (*FAILED_ANALYSIS, "complete", "skipped")
                else "unknown"
            )
            if last in FAILED_ANALYSIS or last == "unknown":
                fail("analysis", f"last run {last}", 1, ANALYSIS_OWNER,
                     "session_analysis.py status")  # fmt: skip
    # The improvement chain as it stands now, not windowed: source events ->
    # hypothesis -> review -> Task -> check -> effect. An effect not yet
    # observed is counted apart, never as a zero.
    found = rows(
        "analysis", ANALYSIS_OWNER, "analysis", "SELECT * FROM candidates"
    )  # fmt: skip
    promoted = rows(
        "analysis", ANALYSIS_OWNER, "analysis",
        "SELECT COUNT(*) AS n FROM promotions WHERE state='promoted'",
    )  # fmt: skip

    def column(row, name):
        return row[name] if name in row.keys() else None

    decisions = collections.Counter(row["decision"] for row in found)
    linked = [row for row in found if column(row, "task_ref")]
    result["analysis"] = {
        "runs": dict(run_states),
        "triggers": dict(triggers),
        "last_status": last,
        "pending_candidates": pending[0]["n"] if pending else 0,
        "chain": {
            "candidates": len(found),
            "with_sources": sum(
                (row["source_event_ids"] or "[]") != "[]" for row in found
            ),
            **{d: decisions[d] for d in ("pending", "rejected", "accepted")},
            "promoted": promoted[0]["n"] if promoted else 0,
            "linked_to_task": len(linked),
            "effect": dict(
                collections.Counter(
                    column(row, "effect")
                    for row in linked
                    if column(row, "effect") in analysis.EFFECTS
                )
            ),
            "effect_unobserved": sum(
                column(row, "effect") not in analysis.EFFECTS for row in linked
            ),
        },
    }

    # Expiry as it stands now: candidates past the 90/30-day limit that the
    # next analysis run deletes, captured text past its expiry, and the
    # promotion outbox by state. A backlog means expiry is not running.
    current = dt.datetime.now(dt.UTC)
    created_limit = current - dt.timedelta(days=analysis.CANDIDATE_DAYS)
    decided_limit = current - dt.timedelta(days=analysis.CLOSED_CANDIDATE_DAYS)

    def before(value, limit) -> bool:
        try:
            return isinstance(value, str) and _when(value) < limit
        except ValueError:
            return False

    overdue = sum(
        before(column(row, "created_at"), created_limit)
        or (
            row["decision"] != "pending"
            and before(column(row, "decided_at"), decided_limit)
        )
        for row in found
    )
    text_overdue = sum(
        column(row, "pattern") is not None
        and before(column(row, "pattern_expires_at"), current)
        for row in found
    )
    outbox = rows(
        "analysis", ANALYSIS_OWNER, "analysis",
        "SELECT state, COUNT(*) AS n FROM promotions GROUP BY state",
    )  # fmt: skip
    result["expiry"] = {
        "candidates_overdue": overdue,
        "pattern_text_overdue": text_overdue,
        "outbox": {row["state"]: row["n"] for row in outbox},
    }
    if overdue or text_overdue:
        fail("analysis", "records past their expiry", overdue + text_overdue,
             ANALYSIS_OWNER,
             "the next session_analysis.py run expires them; check its timer")  # fmt: skip

    # Forecast outcomes recorded inside the window.
    recorded = rows(
        "forecast",
        FORECAST_OWNER,
        "forecast",
        "SELECT * FROM outcomes",
    )
    # A malformed segments or phases column is a failure of that row only.
    parsed = {}
    for row in recorded:
        segments = _recorded(column(row, "segments"), list)
        phases = _recorded(column(row, "phases"), dict)
        for name, value in (("segments", segments), ("phases", phases)):
            if value is None:
                fail("forecast", f"malformed {name} in an outcome", 1,
                     FORECAST_OWNER,
                     "task_forecast.py score; inspect the outcome row")  # fmt: skip
        parsed[row["task_ref"]] = (segments or [], phases or {})
    outcomes = [row for row in recorded if _in(row["observed_at"], low, high)]
    completed_total = sum(row["status"] == "completed" for row in recorded)
    result["forecast"] = {
        "outcomes": dict(collections.Counter(r["status"] for r in outcomes)),
        # A small sample is a state, not a missing feature (R154).
        "completed_total": completed_total,
        "cold_start": completed_total == 0,
        "calibration": (
            "insufficient sample"
            if completed_total < task_forecast.MIN_CALIBRATION_SAMPLE
            else "score per task type with task_forecast.py score"
        ),
        # Resumed attempts of one task are one outcome; they are counted here.
        "resumed_outcomes": sum(
            len(parsed[row["task_ref"]][0]) > 1 for row in outcomes
        ),
    }
    # Review-only candidates from recorded phases: never promoted from here.
    heavy = collections.Counter()
    types = {
        (row["task_ref"], row["revision"]): row["task_type"]
        for row in rows(
            "forecast", FORECAST_OWNER, "forecast",
            "SELECT task_ref, revision, task_type FROM forecasts",
        )
    }  # fmt: skip
    for row in recorded:
        phases = parsed[row["task_ref"]][1]
        total = sum(v for v in phases.values() if _number(v) is not None)
        kind = types.get((row["task_ref"], column(row, "forecast_revision")))
        if (
            row["status"] == "completed"
            and total
            and _number(phases.get("check")) is not None
            and phases["check"] > CHECK_SHARE * total
            and isinstance(kind, str)
        ):
            heavy[kind if SAFE_KEY.fullmatch(kind) else "unrecognised type"] += 1
    result["improvement_candidates"] = [
        {
            "rule": "gate-over-selection",
            "key": kind,
            "count": count,
            "hypothesis": "checks take most of the phase time; the selected gates"
            " may be wider than the change needs",
            "next": "compare the selected gates with the changed paths"
            " (run-ci-gate.py --explain) before changing any selection",
            "review": "human",
            "promoted": False,
        }
        for kind, count in sorted(heavy.items())
        if count >= analysis.REPEAT_MIN
    ]
    for row in outcomes:
        if row["status"] == "failed":
            # Any worktree can record a forecast, so the reference is a claim.
            ref = row["task_ref"]
            known = isinstance(ref, str) and TASK_REF.fullmatch(ref)
            fail("forecast", f"task {ref if known else 'with an unrecognised reference'} failed",
                 1, ref if known else FORECAST_OWNER, "the task's own record")  # fmt: skip

    # Dispatch reports sit in a folder workers can write: read them as claims
    # and echo only values that match a fixed shape.
    dispatched = collections.Counter()
    unit_states = collections.Counter()
    elapsed = unit_seconds = 0.0
    waits = []
    providers = {}
    folders = [memory_layout.path(directory, "dispatch") / "runs"]
    if native_runs is not None:
        folders.append(native_runs)
    for path in sorted(p for f in folders for p in f.glob("*/report.json")):
        name = (
            path.parent.name
            if RUN_ID.fullmatch(path.parent.name)
            else "unrecognised run folder"
        )
        try:
            modified = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.UTC)
            if not low <= modified < high:
                continue
            run = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(run, dict):
                raise ValueError("not an object")
        except (OSError, ValueError):
            fail("dispatch", f"{name} unreadable", 1, DISPATCH_OWNER,
                 "inspect that run folder")  # fmt: skip
            continue
        status = run.get("status") if run.get("status") in RUN_STATES else "unknown"
        units = [u for u in run.get("units") or [] if isinstance(u, dict)]
        for u in units:
            state = u.get("status") if u.get("status") in RUN_STATES else "unknown"
            began = _number(u.get("started"))
            # A unit that failed before it started was refused by the brief,
            # the plan or admission: blocked, not a worker failure.
            unit_states[
                "blocked" if state == "failed" and began is None else state
            ] += 1
            if began is not None:
                waits.append(began)
            provider = u.get("provider")
            if "native_child" in u:
                # A native subagent reports no cost or turns: unmeasured. Its
                # parent's provider is kept apart, never pooled across them.
                parent = (
                    provider
                    if isinstance(provider, str) and provider in task_forecast.PROVIDERS
                    else None
                )
                provider = {"name": f"native:{parent}" if parent else "native"}
            if isinstance(provider, dict):
                given = provider.get("name")
                label = (
                    given
                    if isinstance(given, str) and given in KNOWN_PROVIDERS
                    else "unrecognised"
                )
                seen = providers.setdefault(
                    label,
                    {
                        "units": 0,
                        "cli_estimate_usd": 0.0,
                        "turns": 0,
                        "cost_unknown": 0,
                    },
                )
                seen["units"] += 1
                cost = _number(provider.get("cost_usd"))
                if cost is None or cost < 0:
                    seen["cost_unknown"] += 1
                else:
                    seen["cli_estimate_usd"] = round(seen["cli_estimate_usd"] + cost, 6)
                turns = provider.get("num_turns")
                seen["turns"] += turns if type(turns) is int and turns > 0 else 0
        if (
            status == "failed"
            and units
            and not any(_number(u.get("started")) is not None for u in units)
        ):
            status = "blocked"
        elapsed += _number(run.get("elapsed_seconds")) or 0
        unit_seconds += _number(run.get("unit_seconds")) or 0
        task = run.get("task")
        owner = (
            task
            if isinstance(task, str) and TASK_REF.fullmatch(task)
            else DISPATCH_OWNER
        )
        dispatched[status] += 1
        if status not in ("succeeded", "cancelled"):
            fail("dispatch", f"{name} {status}", 1, owner,
                 "work_dispatch.py report in that run folder")  # fmt: skip
    result["dispatch"] = {
        "runs": dict(dispatched),
        "units": dict(unit_states),
        "elapsed_seconds": round(elapsed, 3),
        "unit_seconds": round(unit_seconds, 3),
        # Seconds from a run's start to each unit's start: plan, admission and setup.
        "start_wait_seconds": (
            {
                "n": len(waits),
                "median": round(statistics.median(waits), 3),
                "max": round(max(waits), 3),
            }
            if waits
            else {"n": 0, "median": None, "max": None}
        ),
        "providers": providers,
    }

    # Scheduled units: count, never copy, journal lines.
    daily = high - low >= MISSED_RUN_WINDOW
    units = {}
    for unit, (scope, owner, step) in WATCHED.items():
        try:
            lines = [
                line
                for name in (unit, *ALIASES.get(unit, ()))
                for line in journal(name, scope, since, until)
            ]
        except OSError:
            units[unit] = {"state": "unreadable"}
            fail("unit", unit, 1, owner,
                 "the journal could not be read in full; check it with access to it")  # fmt: skip
            continue
        failed = sum("Failed with result" in line for line in lines)
        succeeded = sum(line.startswith("Finished ") for line in lines)
        units[unit] = {"state": "read", "failed": failed, "succeeded": succeeded}
        if timers is not None:
            try:
                timer = timers(unit, scope)
            except OSError:
                timer = {"last_trigger": None, "next_run": None, "last_result": None}
            result_value = timer.get("last_result")
            units[unit].update(
                last_trigger=timer.get("last_trigger"),
                next_run=timer.get("next_run"),
                last_result=(
                    result_value
                    if isinstance(result_value, str)
                    and TIMER_RESULT.fullmatch(result_value)
                    else None
                ),
            )
            if timer.get("next_run") is None:
                fail("unit", f"{unit} has no next scheduled run", 1, owner,
                     f"systemctl list-timers; enable the timer for {unit}")  # fmt: skip
        if failed:
            fail("unit", unit, failed, owner, step)
        elif daily and not succeeded:
            fail("unit", unit, 1, owner,
                 "no finished or failed run in the window; check the timer and"
                 f" systemctl status {unit}")  # fmt: skip
    result["units"] = units
    result["failures"] = failures
    result["unmeasured"] = UNMEASURED
    result["observed_at"] = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    result["cost_seconds"] = round(time.monotonic() - started, 3)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("report")
    now = dt.datetime.now(dt.UTC)
    show.add_argument(
        "--since", default=(now - dt.timedelta(days=1)).isoformat(timespec="seconds")
    )
    show.add_argument("--until", default=now.isoformat(timespec="seconds"))
    args = parser.parse_args(argv)
    try:
        from scripts.operations.work_dispatch import native_state_default

        directory = capture.capture_dir()
        memory_layout.admit(directory, "sessions", "read")
        result = report(
            directory, args.since, args.until,
            timers=system_timer, native_runs=native_state_default() / "runs",
        )  # fmt: skip
    except (ValueError, OSError, sqlite3.Error, MemoryStoreError) as error:
        print(f"OBSERVE_REFUSED: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
