"""Task forecasts run on temporary capture stores only."""

from __future__ import annotations

import math
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.lib.ops import memory_layout
from scripts.operations import task_forecast as forecast

START = "2026-11-18T10:00:00+00:00"
REQUIRED = {"assumptions": "one runner, no waits", "reference_class": "ci runs"}


class ForecastTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name) / ".workspace-capture"

    def predict(self, task="T1", quantiles=(10, 20, 30), **extra) -> int:
        return forecast.forecast(
            self.directory,
            task,
            "ci-run",
            *quantiles,
            forecasted_at=extra.pop("at", "2026-11-18T09:00:00+00:00"),
            **{**REQUIRED, **extra},
        )

    def test_inverted_negative_or_unknown_inputs_are_refused(self) -> None:
        for quantiles, extra in (
            ((20, 10, 30), {}),
            ((-1, 10, 30), {}),
            ((10, 20, 30), {"unit": "hours"}),
            ((10, 20, 30), {"time_basis": "wall"}),
        ):
            with self.subTest(quantiles=quantiles, extra=extra):
                with self.assertRaises(forecast.ForecastError):
                    self.predict(quantiles=quantiles, **extra)

    def test_non_finite_values_are_refused(self) -> None:
        for quantiles in ((1, 2, math.inf), (math.nan, 2, 3)):
            with self.subTest(quantiles=quantiles):
                with self.assertRaises(forecast.ForecastError):
                    self.predict(quantiles=quantiles)
        self.predict(time_basis="active")
        with self.assertRaises(forecast.ForecastError):
            forecast.observe(
                self.directory,
                "T1",
                "completed",
                START,
                "2026-11-18T10:05:00+00:00",
                active_minutes=math.nan,
            )
        self.assertEqual(0, forecast.score(self.directory)["completed"])

    def test_insert_or_replace_cannot_rewrite_a_row(self) -> None:
        self.predict()
        forecast.observe(
            self.directory, "T1", "failed", START, "2026-11-18T10:05:00+00:00"
        )
        connection = forecast.connect(self.directory)
        for statement in (
            "INSERT OR REPLACE INTO forecasts SELECT * FROM forecasts",
            "REPLACE INTO outcomes SELECT task_ref, 'completed', started_at,"
            " finished_at, active_minutes, runner_wait_minutes,"
            " user_wait_minutes, observed_at FROM outcomes",
        ):
            with self.subTest(statement=statement):
                with self.assertRaises(sqlite3.DatabaseError):
                    connection.execute(statement)
        connection.close()
        self.assertEqual(1, forecast.score(self.directory)["failed"])

    def test_a_future_end_or_active_time_over_elapsed_is_refused(self) -> None:
        self.predict(time_basis="active")
        for finished, active in (
            ("2999-01-01T00:00:00+00:00", 5),
            ("2026-11-18T10:10:00+00:00", 11),
        ):
            with self.subTest(finished=finished, active=active):
                with self.assertRaises(forecast.ForecastError):
                    forecast.observe(
                        self.directory,
                        "T1",
                        "completed",
                        START,
                        finished,
                        active_minutes=active,
                    )

    def test_calibration_is_claimed_per_type_only(self) -> None:
        for task, task_type in (("T1", "ci-run"), ("T2", "build")):
            forecast.forecast(
                self.directory,
                task,
                task_type,
                1,
                2,
                3,
                forecasted_at="2026-11-18T09:00:00+00:00",
                **REQUIRED,
            )
            forecast.observe(
                self.directory, task, "completed", START, "2026-11-18T10:02:00+00:00"
            )
        with mock.patch.object(forecast, "MIN_CALIBRATION_SAMPLE", 2):
            pooled = forecast.score(self.directory)
            one = forecast.score(self.directory, "ci-run")
        self.assertEqual(2, pooled["completed"])
        self.assertNotEqual("empirical", pooled["calibration"])
        self.assertEqual(1, one["completed"])
        self.assertEqual("insufficient sample", one["calibration"])
        with mock.patch.object(forecast, "MIN_CALIBRATION_SAMPLE", 1):
            typed = forecast.score(self.directory, "ci-run")
        self.assertEqual("empirical", typed["calibration"])

    def test_the_cli_refuses_with_exit_2_instead_of_a_traceback(self) -> None:
        self.directory.mkdir(parents=True)
        with mock.patch.dict(os.environ, {"HY_HOME_CAPTURE_DIR": str(self.directory)}):
            refused = forecast.main(
                [
                    "observe",
                    "missing",
                    "--status",
                    "completed",
                    "--started-at",
                    START,
                    "--finished-at",
                    START,
                ]
            )
            (memory_layout.path(self.directory, "forecast")).unlink()
            (memory_layout.path(self.directory, "forecast")).symlink_to(
                self.directory / "x"
            )
            broken = forecast.main(["score"])
        self.assertEqual((2, 2), (refused, broken))

    def test_a_changed_estimate_is_a_new_revision_and_rows_are_immutable(
        self,
    ) -> None:
        self.assertEqual(1, self.predict())
        self.assertEqual(2, self.predict(quantiles=(15, 25, 40)))
        connection = forecast.connect(self.directory)
        for statement in (
            "UPDATE forecasts SET p80 = 99",
            "DELETE FROM forecasts",
        ):
            with self.subTest(statement=statement):
                with self.assertRaises(sqlite3.DatabaseError):
                    connection.execute(statement)
        connection.close()

    def test_an_outcome_needs_a_forecast_made_before_the_start(self) -> None:
        with self.assertRaises(forecast.ForecastError):
            forecast.observe(self.directory, "T1", "completed", START, START)
        self.predict(at="2026-11-18T11:00:00+00:00")
        with self.assertRaises(forecast.ForecastError):
            forecast.observe(
                self.directory, "T1", "completed", START, "2026-11-18T10:20:00+00:00"
            )

    def test_an_outcome_is_recorded_once_and_closes_the_forecast(self) -> None:
        self.predict()
        with self.assertRaises(forecast.ForecastError):
            forecast.observe(
                self.directory, "T1", "completed", START, "2026-11-18T09:59:00+00:00"
            )
        forecast.observe(
            self.directory, "T1", "completed", START, "2026-11-18T10:25:00+00:00"
        )
        for call in (
            lambda: forecast.observe(
                self.directory, "T1", "cancelled", START, "2026-11-18T10:30:00+00:00"
            ),
            lambda: self.predict(at="2026-11-18T12:00:00+00:00"),
        ):
            with self.assertRaises(forecast.ForecastError):
                call()

    def test_active_basis_scores_the_active_minutes(self) -> None:
        self.predict(time_basis="active")
        with self.assertRaises(forecast.ForecastError):
            forecast.observe(
                self.directory, "T1", "completed", START, "2026-11-18T11:00:00+00:00"
            )
        record = forecast.observe(
            self.directory,
            "T1",
            "completed",
            START,
            "2026-11-18T11:00:00+00:00",
            active_minutes=18,
            user_wait_minutes=42,
        )
        self.assertEqual(18, record["actual_minutes"])

    def test_score_reports_coverage_pinball_and_censoring_per_quantile(
        self,
    ) -> None:
        for task, minutes in (("T1", 5), ("T2", 25), ("T3", 50)):
            self.predict(task)
            end = f"2026-11-18T{10 + minutes // 60:02d}:{minutes % 60:02d}:00+00:00"
            forecast.observe(self.directory, task, "completed", START, end)
        self.predict("T4")
        forecast.observe(
            self.directory, "T4", "cancelled", START, "2026-11-18T10:03:00+00:00"
        )
        self.predict("T5")
        forecast.observe(
            self.directory, "T5", "failed", START, "2026-11-18T10:40:00+00:00"
        )
        result = forecast.score(self.directory)
        self.assertEqual(3, result["completed"])
        self.assertEqual(1, result["cancelled"])
        self.assertEqual(1, result["failed"])
        self.assertEqual("insufficient sample", result["calibration"])
        p50 = result["quantiles"]["p50"]
        self.assertEqual(3, p50["n"])
        self.assertAlmostEqual(1 / 3, p50["coverage"])
        # 95% Wilson interval for 1 of 3
        low, high = p50["coverage_95"]
        self.assertAlmostEqual(0.0615, low, places=4)
        self.assertAlmostEqual(0.7923, high, places=4)
        # pinball at p=0.5 for actuals 5, 25, 50 against q=20
        self.assertAlmostEqual((7.5 + 2.5 + 15) / 3, p50["pinball"])

    def finish(self, task, minutes, status="completed", **extra):
        end = f"2026-11-18T{10 + minutes // 60:02d}:{minutes % 60:02d}:00+00:00"
        return forecast.observe(self.directory, task, status, START, end, **extra)

    def test_a_score_never_mixes_time_bases(self) -> None:
        self.predict("T1")
        self.finish("T1", 15)
        self.predict("T2", time_basis="active")
        self.finish("T2", 40, active_minutes=15)
        with mock.patch.object(forecast, "MIN_CALIBRATION_SAMPLE", 1):
            mixed = forecast.score(self.directory, "ci-run")
            elapsed = forecast.score(self.directory, "ci-run", "elapsed")
        self.assertEqual("mixed time bases; score one basis", mixed["calibration"])
        self.assertEqual(
            [("ci-run", "active", 1), ("ci-run", "elapsed", 1)],
            [
                (g["task_type"], g["time_basis"], g["completed"])
                for g in mixed["groups"]
            ],
        )
        self.assertEqual(
            ("empirical", 1), (elapsed["calibration"], elapsed["completed"])
        )

    def test_the_comparable_sample_is_counted_from_earlier_completed_tasks(self):
        self.predict("T1")
        self.finish("T1", 30)  # done at 10:30
        for task, at, extra in (
            ("T2", "2026-11-18T11:00:00+00:00", {}),
            ("T3", "2026-11-18T11:00:00+00:00", {"time_basis": "active"}),
            ("T4", "2026-11-18T10:10:00+00:00", {}),
        ):
            self.predict(task, at=at, sample_size=10, **extra)
        connection = forecast.connect(self.directory)
        prior = dict(
            connection.execute("SELECT task_ref, comparable_prior FROM forecasts")
        )
        connection.close()
        self.assertEqual({"T1": 0, "T2": 1, "T3": 0, "T4": 0}, prior)

    def test_an_outcome_names_its_forecast_and_blocked_or_open_is_not_scored(self):
        self.predict("T1")
        self.predict("T1", quantiles=(12, 22, 32), at="2026-11-18T09:30:00+00:00")
        self.assertEqual(2, self.finish("T1", 20)["revision"])
        connection = forecast.connect(self.directory)
        linked = connection.execute(
            "SELECT forecast_revision FROM outcomes WHERE task_ref='T1'"
        ).fetchone()[0]
        connection.close()
        self.assertEqual(2, linked)
        self.predict("T2")
        self.finish("T2", 90, status="blocked")
        self.predict("T3")
        result = forecast.score(self.directory, "ci-run", "elapsed")
        self.assertEqual(
            (1, 1, 1), (result["completed"], result["blocked"], result["open"])
        )

    def test_a_forecast_without_assumptions_or_reference_class_is_refused(self):
        for missing in ("assumptions", "reference_class"):
            with self.subTest(missing=missing):
                with self.assertRaises(forecast.ForecastError):
                    self.predict(**{missing: " "})
        with self.assertRaises(forecast.ForecastError):
            self.predict(sample_size=True)

    def test_an_empty_score_has_no_coverage_or_bound(self) -> None:
        p50 = forecast.score(self.directory)["quantiles"]["p50"]
        self.assertEqual(
            (0, None, None), (p50["n"], p50["coverage"], p50["coverage_95"])
        )

    # A10: readers, envelope, DAG plan, resumes, phases and cold start.
    def test_a_score_on_a_missing_store_creates_nothing(self) -> None:
        result = forecast.score(self.directory)
        self.assertEqual(
            (0, "insufficient sample", True),
            (result["completed"], result["calibration"], result["cold_start"]),
        )
        self.assertFalse(self.directory.exists())

    def test_a_score_refuses_a_foreign_store_without_changing_it(self) -> None:
        self.directory.mkdir()
        store = memory_layout.path(self.directory, "forecast")
        foreign = sqlite3.connect(store)
        foreign.execute("CREATE TABLE notes (body TEXT)")
        foreign.commit()
        foreign.close()
        os.chmod(store, 0o600)
        before = (store.read_bytes(), store.stat().st_mode)
        with self.assertRaises(OSError):
            forecast.score(self.directory)
        self.assertEqual(before, (store.read_bytes(), store.stat().st_mode))
        self.assertEqual(
            ["forecast.sqlite3"], sorted(p.name for p in self.directory.iterdir())
        )

    def test_a_plan_follows_the_critical_path_under_its_concurrency_limit(self):
        units = [
            {"id": "a", "p30": 10, "p50": 10, "p80": 10},
            {"id": "b", "p30": 10, "p50": 10, "p80": 10},
            {"id": "c", "p30": 5, "p50": 5, "p80": 5, "depends_on": ["a", "b"]},
        ]
        two = forecast.plan(units, concurrency=2)
        self.assertEqual((15, 15, 15), (two["p30"], two["p50"], two["p80"]))
        self.assertEqual((25, 15), (two["serial_sum_p50"], two["critical_path_p50"]))
        one = forecast.plan(units, concurrency=1)
        self.assertEqual(25, one["p50"])
        waited = forecast.plan(
            [*units[:2], {**units[2], "wait": 30}], concurrency=2, integration=4
        )
        self.assertEqual(49, waited["p50"])

    def test_plan_quantiles_are_ordered_and_marked_uncalibrated(self) -> None:
        result = forecast.plan(
            [
                {"id": "a", "p30": 5, "p50": 10, "p80": 30},
                {"id": "b", "p30": 2, "p50": 8, "p80": 20},
                {"id": "c", "p30": 1, "p50": 3, "p80": 9, "depends_on": ["a"]},
            ],
            concurrency=2,
        )
        self.assertLessEqual(result["p30"], result["p50"])
        self.assertLessEqual(result["p50"], result["p80"])
        self.assertEqual(0, result["samples_used"])
        self.assertEqual(
            ("uncalibrated prior", True), (result["calibration"], result["cold_start"])
        )
        self.assertTrue(result["assumptions"])
        self.assertEqual(
            result,
            forecast.plan(
                [
                    {"id": "a", "p30": 5, "p50": 10, "p80": 30},
                    {"id": "b", "p30": 2, "p50": 8, "p80": 20},
                    {"id": "c", "p30": 1, "p50": 3, "p80": 9, "depends_on": ["a"]},
                ],
                concurrency=2,
            ),
        )  # fixed seed: the same plan gives the same estimate

    def test_a_plan_refuses_a_cycle_an_unknown_unit_or_a_bad_limit(self) -> None:
        for units, limit in (
            ([{"id": "a", "p30": 1, "p50": 1, "p80": 1, "depends_on": ["a"]}], 1),
            ([{"id": "a", "p30": 1, "p50": 1, "p80": 1, "depends_on": ["z"]}], 1),
            ([{"id": "a", "p30": 2, "p50": 1, "p80": 1}], 1),
            ([{"id": "a", "p30": 1, "p50": 1, "p80": 1}], 0),
            ([], 1),
        ):
            with self.subTest(units=units, limit=limit):
                with self.assertRaises(forecast.ForecastError):
                    forecast.plan(units, concurrency=limit)

    def test_a_cancelled_or_failed_outcome_is_never_a_zero_minute_sample(self):
        self.predict()
        record = forecast.observe(self.directory, "T1", "cancelled", START, START)
        self.assertIsNone(record["actual_minutes"])
        self.assertEqual(0, forecast.score(self.directory)["completed"])

    def test_the_outcome_is_compared_with_the_frozen_forecast(self) -> None:
        self.predict()
        record = self.finish("T1", 25)
        self.assertEqual(
            {"p30": 10, "p50": 20, "p80": 30, "within_p80": True,
             "forecasted_at": "2026-11-18T09:00:00+00:00", "samples_used": 0},
            record["forecast"],
        )  # fmt: skip

    def test_a_resent_occurrence_is_recorded_once(self) -> None:
        self.predict()
        envelope = {"occurrence_id": "occ-1", "provider": "antigravity",
                    "provider_surface": "cli", "task_id": "SPEC-0276-TSK-0069",
                    "parent_session": "p-1", "native_child": "c-1"}  # fmt: skip
        first = forecast.observe(
            self.directory, "T1", "completed", START, "2026-11-18T10:20:00+00:00",
            **envelope,
        )  # fmt: skip
        again = forecast.observe(
            self.directory, "T1", "completed", START, "2026-11-18T10:20:00+00:00",
            **envelope,
        )  # fmt: skip
        self.assertEqual((False, True), (first["duplicate"], again["duplicate"]))
        self.assertEqual(1, forecast.score(self.directory)["completed"])
        connection = forecast.connect(self.directory)
        row = connection.execute("SELECT * FROM outcomes").fetchone()
        connection.close()
        self.assertEqual(
            ("antigravity", "cli", "SPEC-0276-TSK-0069", "p-1", "c-1"),
            (row["provider"], row["provider_surface"], row["task_id"],
             row["parent_session"], row["native_child"]),
        )  # fmt: skip
        with self.assertRaises(forecast.ForecastError):
            forecast.observe(
                self.directory, "T1", "completed", START,
                "2026-11-18T10:21:00+00:00", **envelope,
            )  # fmt: skip

    def test_an_unknown_provider_is_refused(self) -> None:
        self.predict()
        with self.assertRaises(forecast.ForecastError):
            forecast.observe(
                self.directory, "T1", "completed", START,
                "2026-11-18T10:20:00+00:00", provider="gemini",
            )  # fmt: skip

    def test_resumed_segments_are_one_sample_with_their_interruption(self) -> None:
        self.predict(time_basis="active")
        record = forecast.observe(
            self.directory, "T1", "completed", START, "2026-11-18T11:00:00+00:00",
            segments=[
                {"occurrence_id": "s1", "provider": "claude", "status": "interrupted",
                 "started_at": START, "finished_at": "2026-11-18T10:10:00+00:00",
                 "active_minutes": 8},
                {"occurrence_id": "s1", "provider": "claude", "status": "interrupted",
                 "started_at": START, "finished_at": "2026-11-18T10:10:00+00:00",
                 "active_minutes": 8},
                {"occurrence_id": "s2", "provider": "antigravity",
                 "status": "completed",
                 "started_at": "2026-11-18T10:40:00+00:00",
                 "finished_at": "2026-11-18T11:00:00+00:00", "active_minutes": 15},
            ],
        )  # fmt: skip
        self.assertEqual(
            (23, 30, 1), (record["actual_minutes"], record["interruption_minutes"],
                          record["resumes"]),
        )  # fmt: skip
        result = forecast.score(self.directory)
        self.assertEqual(1, result["completed"])
        self.predict("T2")
        with self.assertRaises(forecast.ForecastError):
            forecast.observe(
                self.directory, "T2", "completed", START, START,
                segments=[{"occurrence_id": "x", "status": "completed",
                           "started_at": START, "finished_at": START,
                           "active_minutes": 0, "provider": "codex"}] * 2
                + [{"occurrence_id": "x", "status": "completed",
                    "started_at": START, "finished_at": START,
                    "active_minutes": 1, "provider": "codex"}],
            )  # fmt: skip

    def test_phases_are_separate_and_one_run_is_never_a_p95(self) -> None:
        self.predict()
        forecast.observe(
            self.directory, "T1", "completed", START, "2026-11-18T10:13:00+00:00",
            phases={"queue": 25, "setup": 19, "check": 678, "post": 3},
        )  # fmt: skip
        phases = forecast.score(self.directory)["phases"]
        self.assertEqual({"n": 1, "median": 678, "p95": None}, phases["check"])
        self.assertEqual({"n": 0, "median": None, "p95": None}, phases["hook_sync"])
        self.predict("T2")
        with self.assertRaises(forecast.ForecastError):
            forecast.observe(
                self.directory, "T2", "completed", START,
                "2026-11-18T10:13:00+00:00", phases={"warmup": 3},
            )  # fmt: skip

    def test_a_new_generation_starts_cold_without_earlier_samples(self) -> None:
        self.predict(generation=1)
        self.finish("T1", 30)
        self.predict("T2", at="2026-11-18T11:00:00+00:00", generation=2)
        connection = forecast.connect(self.directory, 2)
        prior = connection.execute(
            "SELECT comparable_prior FROM forecasts WHERE task_ref='T2'"
        ).fetchone()[0]
        connection.close()
        self.assertEqual(0, prior)
        fresh = forecast.score(self.directory, generation=2)
        self.assertEqual((0, True), (fresh["completed"], fresh["cold_start"]))
        self.assertEqual(1, forecast.score(self.directory, generation=1)["completed"])

    def test_the_providers_match_native_dispatch(self) -> None:
        from scripts.operations import work_dispatch

        self.assertEqual(work_dispatch.NATIVE_PROVIDERS, set(forecast.PROVIDERS))


if __name__ == "__main__":
    unittest.main()
