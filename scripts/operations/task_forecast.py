#!/usr/bin/env python3
"""P30, P50 and P80 completion-time forecasts recorded before work starts.

A forecast is fixed before the task starts and never edited: a changed
estimate is a new revision, and SQLite triggers refuse any update or delete.
P30, P50 and P80 are the times by which the task completes with probability
0.3, 0.5 and 0.8, not progress shares. Each revision records its assumptions
and reference class, and the number of comparable tasks (same type and time
basis) that had completed in this store before it was made. An outcome is
recorded once, as completed, failed, cancelled or blocked, names the
revision it is scored against and closes the task. `score` groups by task
type and time basis and reports, per quantile, how often the actual time fell
at or under the forecast with its 95% Wilson interval and the mean pinball
loss, with the sample size; failed, cancelled and blocked tasks are censored
and counted apart, and open forecasts are counted. A forecast is a planning
aid, not a deadline, an approval, a gate or a reason to skip a required
check.

`plan` estimates a WBS before it starts: units with their own P30/P50/P80,
dependencies, external waits and a concurrency limit are list-scheduled over
the dependency DAG in seeded Monte Carlo runs, and P30/P50/P80 are quantiles
of the simulated completion time, reported beside the serial sum and the
critical path of the unit P50s. An outcome may carry its provider envelope,
occurrence ID and resumed segments: a resent occurrence is recorded once, and
the segments of one task are one sample with their interruption apart. Phase
seconds (queue, setup, check, post, hook, cache, external wait) stay separate
fields, and a p95 is reported only from a comparable sample. Readers never
create, change or migrate a store, and samples count within the generation
the forecast was admitted in, so a new generation starts cold.
"""

from __future__ import annotations

import argparse
import datetime as dt
import graphlib
import heapq
import json
import math
import random
import sqlite3
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.lib.hooks import session_capture as capture  # noqa: E402
from scripts.lib.ops import memory_layout, store_identity  # noqa: E402
from scripts.operations.agent_memory import MemoryStoreError  # noqa: E402

UNITS = ("minutes",)
TIME_BASES = ("elapsed", "active")
STATUSES = ("completed", "failed", "cancelled", "blocked")
CENSORED = STATUSES[1:]
# The Provider Registry's provider ids; a test keeps them equal to dispatch's.
PROVIDERS = ("antigravity", "claude", "codex")
PHASES = (
    "queue", "setup", "check", "post", "hook_sync",
    "cache_restore", "cache_save", "external_wait",
)  # fmt: skip
PLAN_RUNS = 2000
FORECAST_COLUMNS = ("comparable_prior INTEGER", "generation INTEGER")
OUTCOME_COLUMNS = (
    "forecast_revision INTEGER", "occurrence_id TEXT", "provider TEXT",
    "provider_surface TEXT", "task_id TEXT", "parent_session TEXT",
    "native_child TEXT", "segments TEXT", "phases TEXT",
    "interruption_minutes REAL",
)  # fmt: skip
QUANTILES = (("p30", 0.3), ("p50", 0.5), ("p80", 0.8))
# ponytail: a flat floor; a per-type calibration rule can replace it with data
MIN_CALIBRATION_SAMPLE = 20
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS forecasts (task_ref TEXT NOT NULL,"
    " revision INTEGER NOT NULL, task_type TEXT NOT NULL, unit TEXT NOT NULL,"
    " time_basis TEXT NOT NULL, p30 REAL NOT NULL, p50 REAL NOT NULL,"
    " p80 REAL NOT NULL, assumptions TEXT, reference_class TEXT,"
    " sample_size INTEGER, forecasted_at TEXT NOT NULL, comparable_prior INTEGER,"
    " PRIMARY KEY (task_ref, revision))",
    "CREATE TABLE IF NOT EXISTS outcomes (task_ref TEXT PRIMARY KEY,"
    " status TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT NOT NULL,"
    " active_minutes REAL, runner_wait_minutes REAL, user_wait_minutes REAL,"
    " observed_at TEXT NOT NULL, forecast_revision INTEGER)",
    "CREATE TRIGGER IF NOT EXISTS forecasts_no_update BEFORE UPDATE ON forecasts"
    " BEGIN SELECT RAISE(ABORT, 'forecasts are append-only'); END",
    "CREATE TRIGGER IF NOT EXISTS forecasts_no_delete BEFORE DELETE ON forecasts"
    " BEGIN SELECT RAISE(ABORT, 'forecasts are append-only'); END",
    # REPLACE deletes without firing DELETE triggers, so refuse the insert itself.
    "CREATE TRIGGER IF NOT EXISTS forecasts_no_replace BEFORE INSERT ON forecasts"
    " WHEN EXISTS (SELECT 1 FROM forecasts WHERE task_ref=NEW.task_ref"
    " AND revision=NEW.revision)"
    " BEGIN SELECT RAISE(ABORT, 'forecasts are append-only'); END",
    "CREATE TRIGGER IF NOT EXISTS outcomes_no_replace BEFORE INSERT ON outcomes"
    " WHEN EXISTS (SELECT 1 FROM outcomes WHERE task_ref=NEW.task_ref)"
    " BEGIN SELECT RAISE(ABORT, 'outcomes are append-only'); END",
    "CREATE TRIGGER IF NOT EXISTS outcomes_no_update BEFORE UPDATE ON outcomes"
    " BEGIN SELECT RAISE(ABORT, 'outcomes are append-only'); END",
    "CREATE TRIGGER IF NOT EXISTS outcomes_no_delete BEFORE DELETE ON outcomes"
    " BEGIN SELECT RAISE(ABORT, 'outcomes are append-only'); END",
)


class ForecastError(ValueError):
    """A forecast or outcome that the contract refuses."""


def now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def _when(value: str) -> dt.datetime:
    try:
        parsed = dt.datetime.fromisoformat(value)
    except ValueError as error:
        raise ForecastError(f"not an ISO 8601 time: {value}") from error
    if parsed.tzinfo is None:
        raise ForecastError(f"time needs a UTC offset: {value}")
    return parsed


def connect(
    directory: Path, generation: object = memory_layout.NOW
) -> sqlite3.Connection:
    generation = memory_layout.resolve(directory, generation)
    capture.connect(directory, generation).close()  # the same directory checks
    memory_layout.admit(directory, "forecast", "write", generation=generation)
    # The read-only purpose and ownership gate runs before any pragma or DDL.
    connection = store_identity.open_store(
        memory_layout.path(directory, "forecast"),
        "task-forecast",
        timeout=1.0,
        generation=memory_layout.store_generation(directory, generation),
        admission=(directory, generation),
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 1000")
    for statement in SCHEMA:
        connection.execute(statement)
    for table, columns in (
        ("forecasts", FORECAST_COLUMNS),
        ("outcomes", OUTCOME_COLUMNS),
    ):  # a store written before these columns; only a writer adds them
        present = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
        for column in columns:
            if column.split()[0] not in present:
                connection.execute(f"ALTER TABLE {table} ADD COLUMN {column}")
    return connection


def reader(directory: Path) -> sqlite3.Connection | None:
    """The store opened read-only after its purpose gate, or None when missing.

    A reader never creates the store or its folder, changes a file mode or
    adds a column: a store written before a column reads it as null.
    """
    memory_layout.admit(directory, "forecast", "read")
    path = memory_layout.path(directory, "forecast").absolute()
    if store_identity.inspect(path, "task-forecast") == "new":
        return None
    connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def _get(row, name: str):
    return row[name] if row is not None and name in row.keys() else None


def _store_generation(connection) -> int | None:
    """The generation the store was stamped with, for rows without their own."""
    try:
        value = connection.execute(
            "SELECT value FROM store_meta WHERE key='generation'"
        ).fetchone()
    except sqlite3.Error:
        return None
    return int(value[0]) if value else None


def _generation(row, stamped: int | None) -> int | None:
    value = _get(row, "generation")
    return stamped if value is None else value


def _comparable(
    connection, task_type: str, time_basis: str, before: str, generation=None
) -> int:
    """Completed tasks of the same type, basis and generation that ended
    before `before`; an earlier generation's samples are never counted."""
    stamped, count = _store_generation(connection), 0
    for outcome in connection.execute(
        "SELECT * FROM outcomes WHERE status='completed'"
    ).fetchall():
        if _when(outcome["finished_at"]) > _when(before):
            continue
        chosen = _scored(connection, outcome)
        if (
            chosen
            and (chosen["task_type"], chosen["time_basis"]) == (task_type, time_basis)
            and _generation(chosen, stamped) == generation
        ):
            count += 1
    return count


def prior_label(sample: int) -> str:
    return (
        "uncalibrated prior" if sample < MIN_CALIBRATION_SAMPLE else "comparable sample"
    )


def _scored(connection, outcome):
    """The revision an outcome is scored against: the stored link, else the
    last revision fixed before its start (an outcome before the link)."""
    if _get(outcome, "forecast_revision") is not None:
        return connection.execute(
            "SELECT * FROM forecasts WHERE task_ref=? AND revision=?",
            (outcome["task_ref"], outcome["forecast_revision"]),
        ).fetchone()
    return _pre_start(connection, outcome["task_ref"], _when(outcome["started_at"]))[1]


def forecast(
    directory: Path,
    task_ref: str,
    task_type: str,
    p30: float,
    p50: float,
    p80: float,
    *,
    unit: str = "minutes",
    time_basis: str = "elapsed",
    assumptions: str = "",
    reference_class: str = "",
    sample_size: int = 0,
    forecasted_at: str | None = None,
    generation: object = memory_layout.NOW,
) -> int:
    """Append a revision; refuse inversion, bad units and a closed task."""
    if not task_ref or not task_type:
        raise ForecastError("task_ref and task_type are required")
    if not assumptions.strip() or not reference_class.strip():
        raise ForecastError("assumptions and reference_class are required")
    if type(sample_size) is not int or sample_size < 0:
        raise ForecastError("sample_size must be a whole number, 0 or more")
    if unit not in UNITS:
        raise ForecastError(f"unit must be one of {UNITS}")
    if time_basis not in TIME_BASES:
        raise ForecastError(f"time_basis must be one of {TIME_BASES}")
    if not all(math.isfinite(value) for value in (p30, p50, p80)):
        raise ForecastError("quantiles must be finite numbers")
    if not 0 <= p30 <= p50 <= p80:
        raise ForecastError("quantiles must satisfy 0 <= p30 <= p50 <= p80")
    at = forecasted_at or now()
    _when(at)
    generation = memory_layout.resolve(directory, generation)
    connection = connect(directory, generation)
    try:
        connection.execute("BEGIN IMMEDIATE")
        if connection.execute(
            "SELECT 1 FROM outcomes WHERE task_ref=?", (task_ref,)
        ).fetchone():
            connection.execute("ROLLBACK")
            raise ForecastError(f"{task_ref} already has an outcome")
        revision = (
            connection.execute(
                "SELECT COALESCE(MAX(revision), 0) FROM forecasts WHERE task_ref=?",
                (task_ref,),
            ).fetchone()[0]
            + 1
        )
        connection.execute(
            "INSERT INTO forecasts (task_ref, revision, task_type, unit,"
            " time_basis, p30, p50, p80, assumptions, reference_class,"
            " sample_size, forecasted_at, comparable_prior, generation)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                task_ref,
                revision,
                task_type,
                unit,
                time_basis,
                p30,
                p50,
                p80,
                assumptions,
                reference_class,
                sample_size,
                at,
                _comparable(connection, task_type, time_basis, at, generation),
                generation,
            ),
        )
        connection.execute("COMMIT")
        return revision
    finally:
        connection.close()


def _pre_start(connection, task_ref: str, started: dt.datetime):
    """The last revision fixed at or before the start, which is what is scored."""
    rows = connection.execute(
        "SELECT * FROM forecasts WHERE task_ref=? ORDER BY revision", (task_ref,)
    ).fetchall()
    eligible = [row for row in rows if _when(row["forecasted_at"]) <= started]
    return rows, (eligible[-1] if eligible else None)


def _minutes(value, name: str = "minutes") -> None:
    if value is not None and not (
        isinstance(value, (int, float)) and math.isfinite(value) and value >= 0
    ):
        raise ForecastError(f"{name} must be finite and not negative")


def _segments(segments: list, status: str, started_at: str, finished_at: str):
    """Collapse resent occurrences and check one task's attempts in order.

    Returns (segments, active minutes or None, interruption minutes)."""
    unique: dict[str, dict] = {}
    for segment in segments:
        if not isinstance(segment, dict) or not segment.get("occurrence_id"):
            raise ForecastError("every segment needs an occurrence_id")
        known = unique.setdefault(segment["occurrence_id"], segment)
        if known != segment:
            raise ForecastError(
                f"occurrence {segment['occurrence_id']} was resent with another body"
            )
    ordered = sorted(unique.values(), key=lambda s: _when(s["started_at"]))
    spans, active = 0.0, 0.0
    for number, segment in enumerate(ordered):
        last = number == len(ordered) - 1
        if segment.get("status") != (status if last else "interrupted"):
            raise ForecastError(
                "every segment but the last is interrupted; the last has the status"
            )
        if segment.get("provider") not in (None, *PROVIDERS):
            raise ForecastError(f"provider must be one of {PROVIDERS}")
        began, ended = _when(segment["started_at"]), _when(segment["finished_at"])
        if ended < began or (
            number and began < _when(ordered[number - 1]["finished_at"])
        ):
            raise ForecastError("segments must not run backwards or overlap")
        span = (ended - began).total_seconds() / 60
        _minutes(segment.get("active_minutes"))
        if active is not None and segment.get("active_minutes") is not None:
            if segment["active_minutes"] > span:
                raise ForecastError("active_minutes exceeds the segment's time")
            active += segment["active_minutes"]
        else:
            active = None
        spans += span
    if (ordered[0]["started_at"], ordered[-1]["finished_at"]) != (
        started_at,
        finished_at,
    ):
        raise ForecastError("started_at and finished_at must bound the segments")
    elapsed = (_when(finished_at) - _when(started_at)).total_seconds() / 60
    return ordered, active, round(elapsed - spans, 6)


def _result(chosen, outcome, duplicate: bool) -> dict:
    """An outcome beside the forecast it was scored against, frozen before."""
    elapsed = (
        _when(outcome["finished_at"]) - _when(outcome["started_at"])
    ).total_seconds() / 60
    actual = (
        None  # a failed, cancelled or blocked task is no completion time
        if outcome["status"] != "completed"
        else outcome["active_minutes"]
        if chosen["time_basis"] == "active"
        else elapsed
    )
    segments = json.loads(_get(outcome, "segments") or "[]")
    return {
        "task_ref": outcome["task_ref"],
        "status": outcome["status"],
        "revision": chosen["revision"],
        "time_basis": chosen["time_basis"],
        "actual_minutes": actual,
        "duplicate": duplicate,
        "resumes": max(len(segments) - 1, 0),
        "interruption_minutes": _get(outcome, "interruption_minutes"),
        "runner_wait_minutes": outcome["runner_wait_minutes"],
        "user_wait_minutes": outcome["user_wait_minutes"],
        "forecast": {
            "p30": chosen["p30"],
            "p50": chosen["p50"],
            "p80": chosen["p80"],
            "within_p80": None if actual is None else actual <= chosen["p80"],
            "forecasted_at": chosen["forecasted_at"],
            "samples_used": _get(chosen, "comparable_prior"),
        },
    }


def observe(
    directory: Path,
    task_ref: str,
    status: str,
    started_at: str,
    finished_at: str,
    *,
    active_minutes: float | None = None,
    runner_wait_minutes: float | None = None,
    user_wait_minutes: float | None = None,
    occurrence_id: str | None = None,
    provider: str | None = None,
    provider_surface: str | None = None,
    task_id: str | None = None,
    parent_session: str | None = None,
    native_child: str | None = None,
    segments: list | None = None,
    phases: dict | None = None,
) -> dict:
    """Record the one outcome of a task that had a forecast before it started.

    The same occurrence sent again returns the recorded outcome unchanged.
    `segments` are the task's resumed attempts, one sample in all; `phases`
    are seconds per PHASES name.
    """
    if status not in STATUSES:
        raise ForecastError(f"status must be one of {STATUSES}")
    if provider not in (None, *PROVIDERS):
        raise ForecastError(f"provider must be one of {PROVIDERS}")
    started, finished = _when(started_at), _when(finished_at)
    if finished < started:
        raise ForecastError("finished_at precedes started_at")
    if finished > dt.datetime.now(dt.UTC):
        raise ForecastError("finished_at is in the future")
    elapsed = (finished - started).total_seconds() / 60
    for value in (active_minutes, runner_wait_minutes, user_wait_minutes):
        _minutes(value)
    if active_minutes is not None and active_minutes > elapsed:
        raise ForecastError("active_minutes exceeds the elapsed time")
    if not isinstance(phases or {}, dict) or set(phases or {}) - set(PHASES):
        raise ForecastError(f"phases are seconds named one of {PHASES}")
    for name, value in (phases or {}).items():
        _minutes(value, f"phase {name}")
    interruption = None
    if segments:
        if active_minutes is not None:
            raise ForecastError("give active_minutes per segment, not both")
        segments, active_minutes, interruption = _segments(
            segments, status, started_at, finished_at
        )
    connection = connect(directory)
    try:
        connection.execute("BEGIN IMMEDIATE")
        rows, chosen = _pre_start(connection, task_ref, started)
        recorded = connection.execute(
            "SELECT * FROM outcomes WHERE task_ref=?", (task_ref,)
        ).fetchone()
        if (
            recorded is not None
            and occurrence_id is not None
            and (recorded["occurrence_id"] == occurrence_id)
        ):
            connection.execute("ROLLBACK")
            if (recorded["status"], recorded["started_at"], recorded["finished_at"]) != (
                status, started_at, finished_at,
            ):  # fmt: skip
                raise ForecastError(
                    f"occurrence {occurrence_id} was resent with another body"
                )
            return _result(_scored(connection, recorded), recorded, True)
        problem = (
            f"{task_ref} has no forecast"
            if not rows
            else f"{task_ref} has no forecast fixed before it started"
            if chosen is None
            else f"{task_ref} already has an outcome"
            if recorded is not None
            else "an active-time forecast needs active_minutes"
            if chosen["time_basis"] == "active"
            and active_minutes is None
            and status == "completed"
            else None
        )
        if problem:
            connection.execute("ROLLBACK")
            raise ForecastError(problem)
        connection.execute(
            "INSERT INTO outcomes (task_ref, status, started_at, finished_at,"
            " active_minutes, runner_wait_minutes, user_wait_minutes, observed_at,"
            " forecast_revision, occurrence_id, provider, provider_surface,"
            " task_id, parent_session, native_child, segments, phases,"
            " interruption_minutes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                task_ref,
                status,
                started_at,
                finished_at,
                active_minutes,
                runner_wait_minutes,
                user_wait_minutes,
                now(),
                chosen["revision"],
                occurrence_id,
                provider,
                provider_surface,
                task_id,
                parent_session,
                native_child,
                json.dumps(segments) if segments else None,
                json.dumps(phases) if phases else None,
                interruption,
            ),
        )
        connection.execute("COMMIT")
        outcome = connection.execute(
            "SELECT * FROM outcomes WHERE task_ref=?", (task_ref,)
        ).fetchone()
        return _result(chosen, outcome, False)
    finally:
        connection.close()


def _wilson(hits: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """95% Wilson score interval for a coverage share; None without a sample."""
    if not n:
        return None
    share, spread = hits / n, z * z / n
    centre = (share + spread / 2) / (1 + spread)
    margin = z * math.sqrt(share * (1 - share) / n + spread / (4 * n)) / (1 + spread)
    return (round(centre - margin, 4), round(centre + margin, 4))


def _spread(values: list[float]) -> dict:
    """n and median of one phase; a p95 only from a comparable sample."""
    return {
        "n": len(values),
        "median": statistics.median(values) if values else None,
        "p95": (
            statistics.quantiles(values, n=20)[18]
            if len(values) >= MIN_CALIBRATION_SAMPLE
            else None
        ),
    }


def score(
    directory: Path,
    task_type: str | None = None,
    time_basis: str | None = None,
    generation: object = memory_layout.NOW,
) -> dict:
    """Coverage and pinball per quantile over completed tasks; censored apart.

    Only one task type on one time basis is a comparable group; a wider
    selection is reported with its groups and never labelled empirical.
    Read-only: a missing store is an empty score. Only forecasts of
    `generation` (the current one by default) are scored.
    """
    generation = memory_layout.resolve(directory, generation)
    connection = reader(directory)
    completed, censored = [], dict.fromkeys(CENSORED, 0)
    groups: dict[tuple[str, str], dict] = {}
    phases: dict[str, list[float]] = {name: [] for name in PHASES}
    opened = 0
    try:
        outcomes = (
            connection.execute("SELECT * FROM outcomes ORDER BY task_ref").fetchall()
            if connection
            else []
        )
        closed = {outcome["task_ref"] for outcome in outcomes}
        latest = (
            connection.execute(
                "SELECT f.* FROM forecasts f WHERE revision=(SELECT max(revision)"
                " FROM forecasts g WHERE g.task_ref=f.task_ref)"
            ).fetchall()
            if connection
            else []
        )
        stamped = _store_generation(connection) if connection else None

        def selected(row) -> bool:
            return (
                (task_type is None or row["task_type"] == task_type)
                and (time_basis is None or row["time_basis"] == time_basis)
                and _generation(row, stamped) == generation
            )

        def group(row) -> dict:
            key = (row["task_type"], row["time_basis"])
            return groups.setdefault(
                key,
                {"task_type": key[0], "time_basis": key[1], "completed": 0,
                 "censored": 0, "open": 0},
            )  # fmt: skip

        for outcome in outcomes:
            chosen = _scored(connection, outcome)
            if chosen is None or not selected(chosen):
                continue
            if outcome["status"] in censored:
                censored[outcome["status"]] += 1
                group(chosen)["censored"] += 1
                continue
            elapsed = (
                _when(outcome["finished_at"]) - _when(outcome["started_at"])
            ).total_seconds() / 60
            actual = (
                outcome["active_minutes"]
                if chosen["time_basis"] == "active"
                else elapsed
            )
            completed.append((chosen, actual))
            group(chosen)["completed"] += 1
            for name, value in json.loads(_get(outcome, "phases") or "{}").items():
                if name in phases:
                    phases[name].append(value)
        for row in latest:
            if row["task_ref"] not in closed and selected(row):
                opened += 1
                group(row)["open"] += 1
    finally:
        if connection:
            connection.close()
    quantiles = {}
    for name, p in QUANTILES:
        pairs = [(row[name], actual) for row, actual in completed]
        n = len(pairs)
        hits = sum(actual <= q for q, actual in pairs)
        quantiles[name] = {
            "n": n,
            "coverage": hits / n if n else None,
            "coverage_95": _wilson(hits, n),
            # pinball L_p(y, q) = (p - 1[y < q]) * (y - q), not doubled
            "pinball": (
                sum((p - (actual < q)) * (actual - q) for q, actual in pairs) / n
                if n
                else None
            ),
        }
    bases = {basis for _, basis in groups}
    types = {kind for kind, _ in groups}
    calibration = (
        "mixed time bases; score one basis"
        if len(bases) > 1
        else "insufficient sample"
        if len(completed) < MIN_CALIBRATION_SAMPLE
        else "pooled across types; score one type"
        if task_type is None or len(types) > 1
        else "empirical"
    )
    return {
        "task_type": task_type,
        "time_basis": time_basis,
        "completed": len(completed),
        **censored,
        "open": opened,
        "calibration": calibration,
        "cold_start": not completed,
        "generation": generation,
        "groups": [groups[key] for key in sorted(groups)],
        "note": "completed tasks only; failed, cancelled and blocked tasks are"
        " censored, open forecasts are not scored",
        "quantiles": quantiles,
        # Seconds per phase over the completed tasks; one run is never a p95.
        "phases": {name: _spread(values) for name, values in phases.items()},
    }


def _draw(unit: dict, u: float) -> float:
    """A unit duration at probability `u`: linear between its P30, P50 and
    P80 and along the nearest slope outside them, never below zero.

    ponytail: a piecewise-linear quantile function with independent units;
    correlated units (one shared cause) widen the true spread beyond this.
    """
    p30, p50, p80 = unit["p30"], unit["p50"], unit["p80"]
    low, high = (p50 - p30) / 0.2, (p80 - p50) / 0.3
    value = p30 + (u - 0.3) * low if u <= 0.5 else p50 + (u - 0.5) * high
    return max(value, 0.0)


def plan(
    units: list,
    concurrency: int,
    *,
    integration: float = 0,
    samples_used: int = 0,
    runs: int = PLAN_RUNS,
    seed: int = 0,
) -> dict:
    """P30/P50/P80 of a WBS's completion time over its dependency DAG.

    Each unit is {id, p30, p50, p80, depends_on?, wait?} in minutes; `wait`
    is an external wait (approval, runner) that delays the unit's start
    without holding a worker slot. Every run draws each unit's duration and
    list-schedules ready units on `concurrency` slots in input order; the
    quantiles are those of the run completion times plus `integration`.
    """
    if type(concurrency) is not int or concurrency < 1:
        raise ForecastError("concurrency must be a whole number, 1 or more")
    if not isinstance(units, list) or not units:
        raise ForecastError("a plan needs at least one unit")
    _minutes(integration, "integration")
    index: dict[str, dict] = {}
    for unit in units:
        if not isinstance(unit, dict) or not unit.get("id") or unit["id"] in index:
            raise ForecastError("every unit needs a unique id")
        values = [unit.get(name) for name in ("p30", "p50", "p80")]
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
            raise ForecastError(f"{unit['id']}: quantiles must be finite numbers")
        if not 0 <= values[0] <= values[1] <= values[2]:
            raise ForecastError(f"{unit['id']}: needs 0 <= p30 <= p50 <= p80")
        _minutes(unit.get("wait", 0), f"{unit['id']} wait")
        index[unit["id"]] = unit
    needs = {uid: list(unit.get("depends_on", [])) for uid, unit in index.items()}
    for uid, deps in needs.items():
        if set(deps) - set(index):
            raise ForecastError(f"{uid} depends on an unknown unit")
    try:
        order = list(graphlib.TopologicalSorter(needs).static_order())
    except graphlib.CycleError as error:
        raise ForecastError(f"the dependencies form a cycle: {error.args[1]}") from None

    def wait(uid: str) -> float:
        return index[uid].get("wait", 0)

    path: dict[str, float] = {}
    for uid in order:
        before = max((path[d] for d in needs[uid]), default=0.0)
        path[uid] = before + wait(uid) + index[uid]["p50"]
    rng = random.Random(seed)
    finishes = []
    for _ in range(runs):
        duration = {uid: _draw(index[uid], rng.random()) for uid in index}
        free = [0.0] * concurrency
        done: dict[str, float] = {}
        waiting = list(index)
        while waiting:
            ready = min(
                (max((done[d] for d in needs[uid]), default=0.0) + wait(uid), n, uid)
                for n, uid in enumerate(waiting)
                if all(d in done for d in needs[uid])
            )
            start = max(ready[0], heapq.heappop(free))
            done[ready[2]] = start + duration[ready[2]]
            heapq.heappush(free, done[ready[2]])
            waiting.remove(ready[2])
        finishes.append(max(done.values()) + integration)
    finishes.sort()

    def quantile(p: float) -> float:
        return round(finishes[max(math.ceil(p * runs) - 1, 0)], 1)

    return {
        "method": "seeded Monte Carlo list scheduling over the WBS dependency DAG",
        "unit": "minutes",
        "p30": quantile(0.3),
        "p50": quantile(0.5),
        "p80": quantile(0.8),
        "serial_sum_p50": round(
            sum(u["p50"] + wait(uid) for uid, u in index.items()) + integration, 1
        ),
        "critical_path_p50": round(max(path.values()) + integration, 1),
        "concurrency": concurrency,
        "units": len(index),
        "samples_used": samples_used,
        "calibration": prior_label(samples_used),
        "cold_start": samples_used == 0,
        "assumptions": [
            "unit durations are linear between each unit's P30, P50 and P80"
            " and along the nearest slope outside them; units are independent",
            "a wait delays its unit without holding a worker slot",
            f"at most {concurrency} units run at once, ready units in input order",
            f"integration of {integration} minutes follows the last unit",
            f"{runs} runs with seed {seed}; the same plan gives the same estimate",
        ],
        "meaning": "P30/P50/P80: completion within that time with probability"
        " 0.3/0.5/0.8, not progress",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    predict = commands.add_parser("forecast")
    predict.add_argument("task_ref")
    predict.add_argument("--type", required=True, dest="task_type")
    for name in ("p30", "p50", "p80"):
        predict.add_argument(f"--{name}", type=float, required=True)
    predict.add_argument("--time-basis", default="elapsed", choices=TIME_BASES)
    predict.add_argument("--assumptions", default="")
    predict.add_argument("--reference-class", default="")
    predict.add_argument("--sample-size", type=int, default=0)
    seen = commands.add_parser("observe")
    seen.add_argument("task_ref")
    seen.add_argument("--status", required=True, choices=STATUSES)
    seen.add_argument("--started-at", required=True)
    seen.add_argument("--finished-at", required=True)
    for name in ("active", "runner-wait", "user-wait"):
        seen.add_argument(f"--{name}-minutes", type=float)
    for name in ("occurrence-id", "provider-surface", "task-id", "parent-session",
                 "native-child"):  # fmt: skip
        seen.add_argument(f"--{name}")
    seen.add_argument("--provider", choices=PROVIDERS)
    seen.add_argument("--segments", type=json.loads, help="JSON list of attempts")
    seen.add_argument("--phases", type=json.loads, help="JSON seconds per phase")
    planning = commands.add_parser("plan")
    planning.add_argument("wbs", type=Path, help='JSON {"units": [...]}')
    planning.add_argument("--concurrency", type=int, required=True)
    planning.add_argument("--integration", type=float, default=0)
    planning.add_argument("--record", metavar="TASK_REF")
    planning.add_argument("--type", dest="task_type")
    planning.add_argument("--time-basis", default="elapsed", choices=TIME_BASES)
    scoring = commands.add_parser("score")
    scoring.add_argument("--type", dest="task_type")
    scoring.add_argument("--time-basis", choices=TIME_BASES)
    args = parser.parse_args(argv)
    try:
        directory = capture.capture_dir()
        if args.command == "forecast":
            result = {
                "task_ref": args.task_ref,
                "revision": forecast(
                    directory,
                    args.task_ref,
                    args.task_type,
                    args.p30,
                    args.p50,
                    args.p80,
                    time_basis=args.time_basis,
                    assumptions=args.assumptions,
                    reference_class=args.reference_class,
                    sample_size=args.sample_size,
                ),
            }
            connection = connect(directory)
            try:
                prior = connection.execute(
                    "SELECT comparable_prior FROM forecasts WHERE task_ref=?"
                    " AND revision=?",
                    (args.task_ref, result["revision"]),
                ).fetchone()[0]
            finally:
                connection.close()
            result.update(
                comparable_prior=prior,
                calibration=prior_label(prior),
                cold_start=prior == 0,
                meaning="P30/P50/P80: completion within that time with"
                " probability 0.3/0.5/0.8, not progress",
            )
        elif args.command == "observe":
            result = observe(
                directory,
                args.task_ref,
                args.status,
                args.started_at,
                args.finished_at,
                active_minutes=args.active_minutes,
                runner_wait_minutes=args.runner_wait_minutes,
                user_wait_minutes=args.user_wait_minutes,
                occurrence_id=args.occurrence_id,
                provider=args.provider,
                provider_surface=args.provider_surface,
                task_id=args.task_id,
                parent_session=args.parent_session,
                native_child=args.native_child,
                segments=args.segments,
                phases=args.phases,
            )
        elif args.command == "plan":
            if args.record and not args.task_type:
                raise ForecastError("--record needs --type")
            wbs = json.loads(args.wbs.read_text(encoding="utf-8"))
            used = (
                score(directory, args.task_type, args.time_basis)["completed"]
                if args.task_type
                else 0
            )
            result = plan(
                wbs.get("units") if isinstance(wbs, dict) else None,
                args.concurrency,
                integration=args.integration,
                samples_used=used,
            )
            if args.record:  # fixed before the work starts, never edited
                result["revision"] = forecast(
                    directory,
                    args.record,
                    args.task_type,
                    result["p30"],
                    result["p50"],
                    result["p80"],
                    time_basis=args.time_basis,
                    assumptions="; ".join(
                        [
                            *result["assumptions"],
                            f"serial sum P50 {result['serial_sum_p50']},"
                            f" critical path P50 {result['critical_path_p50']}",
                        ]
                    ),
                    reference_class=f"wbs-dag {args.task_type}",
                    sample_size=used,
                )
        else:
            result = score(directory, args.task_type, args.time_basis)
    except (
        ForecastError, MemoryStoreError, OSError, sqlite3.Error, ValueError
    ) as error:  # fmt: skip
        print(f"FORECAST_REFUSED: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
