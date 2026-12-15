"""D16 generation/state control on bounded synthetic identities only."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.lib.ops import store_state as ss

OWNER = "owner-secret-token"
VERIFY = "verify-secret-token"
T0 = "2026-12-13T00:00:00+00:00"
T1 = "2026-12-13T00:05:00+00:00"
T2 = "2026-12-13T00:10:00+00:00"
LATE = "2026-12-13T01:00:00+00:00"


def _request(identity, operation="write", **extra):
    return ss.Request(
        identity["workspace_id"], identity["generation"], operation, **extra
    )


def _fenced(identity):
    identity = ss.transition(
        identity, "maintenance", OWNER, T0, inflight=(), drain_until=T1
    )
    return ss.transition(identity, "fenced", OWNER, T0)


def _verify(identity, generation, operations=("read", "write")):
    return ss.transition(
        _fenced(identity),
        "verify_only",
        OWNER,
        T0,
        generation=generation,
        verify=ss.VerifyGrant(VERIFY, "run-1", operations, T2),
    )


class StoreStateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.identity = ss.new_identity("ws-fixture", "1.0.0", OWNER, T0)

    def assertRefused(self, code, identity, request, now=T1):
        with self.assertRaises(ss.StoreStateError) as caught:
            ss.authorize(identity, request, now)
        self.assertEqual(code, caught.exception.code)

    def _active(self, generation=1):
        return ss.transition(_verify(self.identity, generation), "active", OWNER, T0)

    def test_states_are_the_five_lowercase_values(self) -> None:
        self.assertEqual(
            ("uninitialized", "maintenance", "fenced", "verify_only", "active"),
            ss.STATES,
        )
        self.assertEqual("uninitialized", self.identity["state"])
        self.assertEqual(0, self.identity["generation"])
        self.assertNotIn(OWNER, json.dumps(self.identity))

    def test_only_active_admits_normal_writers(self) -> None:
        active = self._active()
        ss.authorize(active, _request(active), T1)
        ss.authorize(active, _request(active, "read"), T1)
        self.assertRefused("STATE_DISALLOWED", self.identity, _request(self.identity))
        maintenance = ss.transition(
            active, "maintenance", OWNER, T0, inflight=("a1",), drain_until=T1
        )
        self.assertRefused("STATE_DISALLOWED", maintenance, _request(maintenance))
        fenced = ss.transition(maintenance, "fenced", OWNER, T2)
        self.assertRefused("WRITE_FENCED", fenced, _request(fenced))

    def test_maintenance_drains_only_frozen_admissions_of_the_owner(self) -> None:
        maintenance = ss.transition(
            self._active(), "maintenance", OWNER, T0, inflight=("a1",), drain_until=T2
        )
        drain = _request(maintenance, "drain", actor=OWNER, admission_id="a1")
        ss.authorize(maintenance, drain, T1)
        for request in (
            _request(maintenance, "drain", actor="other", admission_id="a1"),
            _request(maintenance, "drain", actor=OWNER, admission_id="new"),
            _request(maintenance, "retry"),
        ):
            with self.subTest(request=request):
                self.assertRefused("STATE_DISALLOWED", maintenance, request)
        # The drain is bounded: past its deadline it is refused.
        self.assertRefused("STATE_DISALLOWED", maintenance, drain, LATE)

    def test_fence_waits_for_the_drain_until_its_deadline(self) -> None:
        maintenance = ss.transition(
            self._active(), "maintenance", OWNER, T0, inflight=("a1",), drain_until=T2
        )
        with self.assertRaises(ss.StoreStateError) as caught:
            ss.transition(maintenance, "fenced", OWNER, T1)
        self.assertEqual("STATE_DISALLOWED", caught.exception.code)
        drained = ss.complete_drain(maintenance, OWNER, "a1")
        self.assertEqual("fenced", ss.transition(drained, "fenced", OWNER, T1)["state"])
        # Past the deadline the fence proceeds and the remainder is abandoned.
        late = ss.transition(maintenance, "fenced", OWNER, LATE)
        self.assertEqual("fenced", late["state"])
        self.assertIsNone(late["control"]["drain"])

    def test_verify_only_accepts_only_the_owner_issued_limited_token(self) -> None:
        identity = _verify(self.identity, 1, ("read",))
        self.assertNotIn(VERIFY, json.dumps(identity))
        ss.authorize(identity, _request(identity, "read", verify_token=VERIFY), T1)
        self.assertRefused("STATE_DISALLOWED", identity, _request(identity))
        for request, now in (
            (_request(identity, "write", verify_token=VERIFY), T1),
            (_request(identity, "read", verify_token="forged"), T1),
            (_request(identity, "read", verify_token=VERIFY), LATE),
        ):
            with self.subTest(request=request, now=now):
                self.assertRefused("VERIFY_TOKEN_INVALID", identity, request, now)
        active = ss.transition(identity, "active", OWNER, T1)
        self.assertIsNone(active["control"]["verify"])
        # A revoked token is not a normal admission either.
        self.assertRefused(
            "VERIFY_TOKEN_INVALID",
            active,
            _request(active, "read", verify_token=VERIFY),
        )

    def test_late_events_of_an_old_generation_are_never_relabelled(self) -> None:
        old = self._active(generation=1)
        new = ss.transition(_verify(old, 2), "active", OWNER, T0)
        self.assertEqual(2, new["generation"])
        # A late Stop, SessionEnd, outbox or retry write still carries generation 1.
        for operation in ("write", "read"):
            with self.subTest(operation=operation):
                self.assertRefused(
                    "STALE_GENERATION", new, ss.Request("ws-fixture", 1, operation)
                )
        self.assertRefused("WRITE_FENCED", new, ss.Request("ws-foreign", 2, "write"))
        # The old generation's verify token or drain grant never opens the new one.
        maintenance = ss.transition(
            new, "maintenance", OWNER, T0, inflight=("a1",), drain_until=T2
        )
        self.assertRefused(
            "STALE_GENERATION",
            maintenance,
            ss.Request("ws-fixture", 1, "drain", actor=OWNER, admission_id="a1"),
        )

    def test_a_generation_mismatch_is_stale_and_a_workspace_mismatch_fenced(
        self,
    ) -> None:
        active = self._active(generation=2)
        for generation in (None, 1, 3):  # missing, older, newer
            with self.subTest(generation=generation):
                self.assertRefused(
                    "STALE_GENERATION",
                    active,
                    ss.Request("ws-fixture", generation, "write"),
                )
        self.assertRefused("WRITE_FENCED", active, ss.Request("ws-foreign", 2, "write"))

    def test_a_missing_generation_is_refused(self) -> None:
        active = self._active()
        for generation in (None, True, "1", -1):
            with self.subTest(generation=generation):
                self.assertRefused(
                    "STALE_GENERATION",
                    active,
                    ss.Request("ws-fixture", generation, "write"),
                )

    def test_generation_never_goes_back(self) -> None:
        fenced = _fenced(self._active(generation=3))
        with self.assertRaises(ss.StoreStateError) as caught:
            ss.transition(
                fenced,
                "verify_only",
                OWNER,
                T0,
                generation=2,
                verify=ss.VerifyGrant(VERIFY, "run", ("read",), T2),
            )
        self.assertEqual("STATE_DISALLOWED", caught.exception.code)

    def test_only_listed_transitions_by_the_owner(self) -> None:
        with self.assertRaises(ss.StoreStateError) as caught:
            ss.transition(self.identity, "active", OWNER, T0)
        self.assertEqual("STATE_DISALLOWED", caught.exception.code)
        with self.assertRaises(ss.StoreStateError) as caught:
            ss.transition(
                self.identity,
                "maintenance",
                "intruder",
                T0,
                inflight=(),
                drain_until=T1,
            )
        self.assertEqual("WRITE_FENCED", caught.exception.code)
        # Verify failure returns to fenced; owner recovery returns to maintenance.
        fenced = ss.transition(_verify(self.identity, 1), "fenced", OWNER, T0)
        self.assertIsNone(fenced["control"]["verify"])
        back = ss.transition(
            fenced, "maintenance", OWNER, T0, inflight=(), drain_until=T1
        )
        self.assertEqual("maintenance", back["state"])

    def test_fenced_allows_only_owner_control_and_read(self) -> None:
        fenced = _fenced(self.identity)
        ss.authorize(fenced, _request(fenced, "control", actor=OWNER), T1)
        ss.authorize(fenced, _request(fenced, "read", actor=OWNER), T1)
        self.assertRefused("WRITE_FENCED", fenced, _request(fenced, "read"))
        self.assertRefused(
            "WRITE_FENCED", fenced, _request(fenced, "control", actor="other")
        )

    def test_identity_file_round_trip_and_refusals(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "identity.json"
            ss.save(path, self.identity)
            self.assertEqual(self.identity, ss.load(path))
            self.assertEqual(0o600, path.stat().st_mode & 0o777)
            updated = ss.update(
                path,
                lambda i: ss.transition(
                    i, "maintenance", OWNER, T0, inflight=(), drain_until=T1
                ),
            )
            self.assertEqual("maintenance", ss.load(path)["state"])
            self.assertEqual(updated, ss.load(path))
            for broken in (
                {**self.identity, "state": "ACTIVE"},
                {**self.identity, "generation": True},
                {**self.identity, "lineage_epoch": 1},
                {**self.identity, "contract_version": "1.0"},
            ):
                with self.subTest(broken=broken):
                    path.write_text(json.dumps(broken))
                    with self.assertRaises(ss.StoreStateError) as caught:
                        ss.load(path)
                    self.assertEqual("STATE_DISALLOWED", caught.exception.code)


if __name__ == "__main__":
    unittest.main()
