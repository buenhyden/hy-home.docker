"""Synthetic contract checks; these do not test a real n8n or Blog-data API."""

import hashlib
import sqlite3
import tempfile
import threading
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from email_consumer_model import (
    CandidateError,
    Model,
    candidate_state,
    candidate_state_v1,
)

JOB = "synthetic-job"
RUN = "synthetic-run"
SOURCE = hashlib.sha256(b"synthetic report").hexdigest()
BODY = b"synthetic email body"


def evidence():
    return (
        {
            "job": JOB,
            "run": RUN,
            "report_id": "synthetic-report",
            "sha256": SOURCE,
            "persisted": True,
        },
        {
            "job": JOB,
            "run": RUN,
            "report_id": "synthetic-report",
            "sha256": SOURCE,
            "acknowledged": True,
        },
    )


def observed(gateway, required, acks):
    return candidate_state(gateway, "report", required, acks, complete=True, held=False)


class EmailModelTests(unittest.TestCase):
    def test_versioned_candidate_requires_fresh_independent_matching_evidence(self):
        now = datetime(2026, 12, 7, 0, 10, tzinfo=UTC)
        gateway, ack = evidence()
        gateway.update(
            schema_version="1",
            issuer="gateway",
            observed_at=now,
            policy_version="policy-1",
            manifests={"report": "c" * 64, "ref": "d" * 64},
        )
        report = dict(
            ack,
            schema_version="1",
            export_id="report",
            manifest_sha256="c" * 64,
            ack_id="ack-1",
            issuer="vault",
            event_at=now,
            observed_at=now,
        )
        reference = dict(
            report, export_id="ref", manifest_sha256="d" * 64, ack_id="ack-2"
        )

        def classify(g=gateway, a=None, **kw):
            return candidate_state_v1(
                g,
                "report",
                {"report", "ref"},
                [report, reference] if a is None else a,
                policy_version="policy-1",
                policy_registry={"policy-1": frozenset({"report", "ref"})},
                now=now,
                max_age=timedelta(minutes=5),
                complete=True,
                held=kw.get("held", False),
            )

        self.assertEqual(classify(), "ready")
        self.assertEqual(classify(a=[report]), "waiting")
        self.assertEqual(classify(held=True), "held")
        self.assertEqual(
            classify(a=[dict(report, issuer="gateway"), reference]), "conflict"
        )
        self.assertEqual(
            classify(a=[dict(report, manifest_sha256="e" * 64), reference]), "conflict"
        )
        self.assertEqual(classify(a=[dict(report, ack_id=""), reference]), "conflict")
        self.assertEqual(
            classify(a=[dict(report, schema_version="999"), reference]), "conflict"
        )
        self.assertEqual(
            classify(a=[dict(report, status="conflict"), reference]), "conflict"
        )
        self.assertEqual(
            classify(a=[dict(report, ack_id="ack-2"), reference]), "conflict"
        )
        self.assertEqual(
            classify(
                a=[dict(report, observed_at=now - timedelta(minutes=6)), reference]
            ),
            "unobserved",
        )
        self.assertEqual(
            classify(a=[dict(report, event_at=now + timedelta(seconds=1)), reference]),
            "unobserved",
        )
        self.assertEqual(
            classify(a=[dict(report, event_at=now - timedelta(days=2)), reference]),
            "unobserved",
        )
        self.assertEqual(classify(g=dict(gateway, policy_version="other")), "conflict")
        self.assertEqual(classify(g=dict(gateway, observed_at=None)), "unobserved")
        self.assertEqual(
            candidate_state_v1(
                gateway,
                "report",
                {"report"},
                [report],
                policy_version="policy-1",
                policy_registry={"policy-1": frozenset({"report", "ref"})},
                now=now,
                max_age=timedelta(minutes=5),
                complete=True,
                held=False,
            ),
            "conflict",
        )
        self.assertEqual(
            candidate_state_v1(
                gateway,
                "report",
                {"report"},
                [report],
                policy_version="policy-1",
                policy_registry={},
                now=now,
                max_age=timedelta(minutes=5),
                complete=True,
                held=False,
            ),
            "unobserved",
        )
        with self.assertRaises(CandidateError):
            self.model.reserve_v1(
                gateway,
                "report",
                {"report"},
                [report],
                BODY,
                policy_version="policy-1",
                policy_registry={"policy-1": frozenset({"report", "ref"})},
                now=now,
                max_age=timedelta(minutes=5),
                complete=True,
                held=False,
            )
        self.assertEqual(
            candidate_state_v1(
                gateway,
                "report",
                {"report"},
                [report],
                policy_version="policy-1",
                policy_registry={"policy-1": frozenset({"report"})},
                now=now,
                max_age=timedelta.max,
                complete=True,
                held=False,
            ),
            "unobserved",
        )
        with self.assertRaises(CandidateError):
            self.model.reserve_v1(
                gateway,
                "report",
                {"report", "ref"},
                [report],
                BODY,
                policy_version="policy-1",
                policy_registry={"policy-1": frozenset({"report", "ref"})},
                now=now,
                max_age=timedelta(minutes=5),
                complete=True,
                held=False,
            )
        self.assertTrue(
            self.model.reserve_v1(
                gateway,
                "report",
                {"report", "ref"},
                [report, reference],
                BODY,
                policy_version="policy-1",
                policy_registry={"policy-1": frozenset({"report", "ref"})},
                now=now,
                max_age=timedelta(minutes=5),
                complete=True,
                held=False,
            )
        )

    def test_future_observation_during_clock_fold_is_not_fresh(self):
        zone = ZoneInfo("America/New_York")
        now = datetime(2026, 11, 1, 1, 45, tzinfo=zone, fold=0)
        future = datetime(2026, 11, 1, 1, 15, tzinfo=zone, fold=1)
        gateway, ack = evidence()
        gateway.update(
            schema_version="1",
            issuer="gateway",
            observed_at=future,
            policy_version="policy-1",
            manifests={"report": "c" * 64},
        )
        ack.update(
            schema_version="1",
            export_id="report",
            manifest_sha256="c" * 64,
            ack_id="ack-1",
            issuer="vault",
            event_at=future,
            observed_at=future,
        )
        self.assertEqual(
            candidate_state_v1(
                gateway,
                "report",
                {"report"},
                [ack],
                policy_version="policy-1",
                policy_registry={"policy-1": frozenset({"report"})},
                now=now,
                max_age=timedelta(hours=1),
                complete=True,
                held=False,
            ),
            "unobserved",
        )

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "synthetic.sqlite3"
        self.model = Model(self.path)

    def test_multiple_exports_require_every_selected_ack(self):
        gateway, ack = evidence()
        report = dict(ack, export_id="report")
        reference = dict(ack, export_id="reference")
        required = {"report", "reference"}
        self.assertEqual(observed(gateway, required, [report, reference]), "ready")
        self.assertEqual(observed(gateway, required, [reference]), "waiting")
        self.assertEqual(observed(gateway, required, [report]), "waiting")
        self.assertEqual(observed(gateway, {"report"}, [report]), "ready")

    def test_multiple_export_evidence_fails_closed(self):
        gateway, ack = evidence()
        report = dict(ack, export_id="report")
        wrong = dict(report, sha256="a" * 64)
        self.assertEqual(observed(gateway, {"report"}, [wrong]), "conflict")
        self.assertEqual(observed(gateway, {"report"}, [report, wrong]), "conflict")
        self.assertEqual(
            candidate_state(gateway, "report", {"report"}, [], complete=False),
            "unobserved",
        )
        self.assertEqual(
            candidate_state(
                gateway, "report", {"report"}, [report], complete=True, held=True
            ),
            "held",
        )
        self.assertEqual(
            candidate_state(gateway, "report", {"report"}, [report], complete=True),
            "unobserved",
        )
        self.assertEqual(observed(gateway, set(), []), "unobserved")
        self.assertEqual(observed(gateway, {"reference"}, []), "unobserved")

    def test_gateway_and_ack_fields_must_match_exact_run_and_hash(self):
        for field, value in (
            ("job", "other"),
            ("run", "other"),
            ("report_id", "other"),
            ("sha256", "a" * 64),
            ("acknowledged", False),
        ):
            gateway, ack = evidence()
            ack[field] = value
            with self.subTest(field=field), self.assertRaises(CandidateError):
                self.model.reserve(gateway, ack, BODY)
        gateway, ack = evidence()
        gateway["persisted"] = False
        with self.assertRaises(CandidateError):
            self.model.reserve(gateway, ack, BODY)
        with self.assertRaises(CandidateError):
            self.model.reserve(gateway, None, BODY)

    def test_one_run_cannot_change_source_or_body(self):
        gateway, ack = evidence()
        self.assertTrue(self.model.reserve(gateway, ack, BODY))
        self.assertFalse(self.model.reserve(gateway, ack, BODY))
        with self.assertRaises(CandidateError):
            self.model.reserve(gateway, ack, b"different")
        gateway, ack = evidence()
        gateway["sha256"] = ack["sha256"] = "b" * 64
        with self.assertRaises(CandidateError):
            self.model.reserve(gateway, ack, BODY)

    def test_parallel_claim_allows_only_one(self):
        barrier = threading.Barrier(2)
        results = []

        def reserve():
            barrier.wait()
            results.append(Model(self.path).reserve(*evidence(), BODY))

        threads = [threading.Thread(target=reserve) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(results), [False, True])

    def test_parallel_senders_cannot_reuse_reservation(self):
        self.assertTrue(self.model.reserve(*evidence(), BODY))
        barrier = threading.Barrier(2)
        sends = []
        refused = []

        def send():
            barrier.wait()
            try:
                Model(self.path).send(
                    JOB, RUN, lambda route, body: sends.append(body), BODY
                )
            except CandidateError:
                refused.append(True)

        threads = [threading.Thread(target=send) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sends, [BODY])
        self.assertEqual(refused, [True])

    def test_success_records_separate_hashes_and_fixed_route(self):
        self.assertTrue(self.model.reserve(*evidence(), BODY))
        sends = []
        self.model.send(JOB, RUN, lambda route, body: sends.append((route, body)), BODY)
        self.assertEqual(sends, [("synthetic-route", BODY)])
        self.assertEqual(
            self.model.state(JOB, RUN),
            ("accepted", SOURCE, hashlib.sha256(BODY).hexdigest()),
        )
        self.assertFalse(self.model.reserve(*evidence(), BODY))
        with self.assertRaises(CandidateError):
            self.model.send(
                JOB, RUN, lambda route, body: sends.append((route, body)), BODY
            )
        self.assertEqual(len(sends), 1)

    def test_timeout_and_lost_ack_remain_unknown_without_resend(self):
        for mode in ("timeout", "ack_error"):
            with self.subTest(mode=mode):
                job = JOB + mode
                gateway, ack = evidence()
                gateway["job"] = ack["job"] = job
                self.assertTrue(self.model.reserve(gateway, ack, BODY))
                sends = []

                def sink(route, body, sent=sends, behavior=mode):
                    sent.append((route, body))
                    if behavior == "timeout":
                        raise TimeoutError

                self.model.send(job, RUN, sink, BODY, fail_ack=(mode == "ack_error"))
                self.assertEqual(self.model.state(job, RUN)[0], "unknown")
                self.assertFalse(Model(self.path).reserve(gateway, ack, BODY))
                self.assertEqual(len(sends), 1)

    def test_crash_and_restore_require_fence_and_quarantine(self):
        self.assertTrue(self.model.reserve(*evidence(), BODY))
        sends = []

        def crash(route, body):
            sends.append((route, body))
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self.model.send(JOB, RUN, crash, BODY)
        restored = Path(self.temp.name) / "restored.sqlite3"
        with sqlite3.connect(self.path) as source, sqlite3.connect(restored) as target:
            source.backup(target)
        reopened = Model(restored)
        with self.assertRaises(RuntimeError):
            reopened.recover(fenced=False)
        reopened.recover(fenced=True)
        self.assertEqual(reopened.state(JOB, RUN)[0], "unknown")
        self.assertFalse(reopened.reserve(*evidence(), BODY))
        with self.assertRaises(CandidateError):
            reopened.send(JOB, RUN, crash, BODY)
        self.assertEqual(len(sends), 1)

    def test_stale_snapshot_requires_external_delivery_reconciliation(self):
        stale = Path(self.temp.name) / "stale.sqlite3"
        with sqlite3.connect(self.path) as source, sqlite3.connect(stale) as target:
            source.backup(target)
        sends = []

        def sink(route, body):
            sends.append((route, body))

        self.assertTrue(self.model.reserve(*evidence(), BODY))
        self.model.send(JOB, RUN, sink, BODY)

        restored = Model(stale)
        restored.recover(fenced=True)
        self.assertTrue(restored.reserve(*evidence(), BODY))
        restored.send(JOB, RUN, sink, BODY)
        self.assertEqual(len(sends), 2)  # Fencing alone cannot recover missing history.


if __name__ == "__main__":
    unittest.main()
