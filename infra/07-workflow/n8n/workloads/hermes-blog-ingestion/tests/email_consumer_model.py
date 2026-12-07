"""Test-only model; stale backups need external reconciliation, not implemented here."""

import hashlib
import re
import sqlite3
from datetime import UTC, datetime, timedelta


class CandidateError(ValueError):
    pass


def _fresh(value, now, max_age):
    try:
        return (
            isinstance(value, datetime)
            and value.utcoffset() is not None
            and now.astimezone(UTC) - max_age
            <= value.astimezone(UTC)
            <= now.astimezone(UTC)
        )
    except (OverflowError, ValueError):
        return False


def candidate_state_v1(
    gateway,
    report_export,
    required,
    acks,
    *,
    policy_version,
    policy_registry=None,
    now,
    max_age,
    complete=False,
    held=None,
):
    """Synthetic proposal; issuer labels are not authenticated identities."""
    if (
        complete is not True
        or (held is not True and held is not False)
        or not isinstance(gateway, dict)
    ):
        return "unobserved"
    if held is True:
        return "held"
    if (
        not isinstance(now, datetime)
        or now.utcoffset() is None
        or not isinstance(max_age, timedelta)
        or max_age <= timedelta(0)
        or not _fresh(gateway.get("observed_at"), now, max_age)
    ):
        return "unobserved"
    if (
        gateway.get("schema_version") != "1"
        or gateway.get("issuer") != "gateway"
        or not isinstance(policy_version, str)
        or not policy_version
        or gateway.get("policy_version") != policy_version
    ):
        return "conflict"
    if not isinstance(policy_registry, dict) or policy_version not in policy_registry:
        return "unobserved"
    configured = policy_registry[policy_version]
    if not isinstance(configured, frozenset) or not configured:
        return "unobserved"
    if not isinstance(required, set) or required != configured:
        return "conflict"
    if set(gateway) != {
        "job",
        "run",
        "report_id",
        "sha256",
        "persisted",
        "schema_version",
        "issuer",
        "observed_at",
        "policy_version",
        "manifests",
    }:
        return "conflict"
    if isinstance(acks, list) and any(
        not isinstance(ack, dict)
        or set(ack)
        != {
            "job",
            "run",
            "report_id",
            "sha256",
            "acknowledged",
            "schema_version",
            "export_id",
            "manifest_sha256",
            "ack_id",
            "issuer",
            "event_at",
            "observed_at",
        }
        for ack in acks
    ):
        return "conflict"
    state = candidate_state(
        gateway, report_export, required, acks, complete=True, held=False
    )
    if state in ("conflict", "unobserved"):
        return state
    if gateway.get("persisted") is not True:
        return "waiting"
    manifests = gateway.get("manifests")
    if not isinstance(manifests, dict):
        return "unobserved"
    if any(
        not isinstance(manifests.get(item), str)
        or not re.fullmatch(r"[0-9a-f]{64}", manifests[item])
        for item in required
    ):
        return "unobserved"
    identifiers = {}
    for ack in acks:
        if ack["export_id"] not in required:
            continue
        identifier = ack.get("ack_id")
        if (
            ack.get("schema_version") != "1"
            or ack.get("issuer") != "vault"
            or not isinstance(identifier, str)
            or not identifier
            or ack.get("manifest_sha256") != manifests[ack["export_id"]]
            or (
                identifier in identifiers
                and identifiers[identifier] != ack["export_id"]
            )
        ):
            return "conflict"
        identifiers[identifier] = ack["export_id"]
        event, observed = ack.get("event_at"), ack.get("observed_at")
        if (
            not _fresh(observed, now, max_age)
            or not _fresh(event, now, max_age)
            or event.astimezone(UTC) > observed.astimezone(UTC)
        ):
            return "unobserved"
    return state


def candidate_state(
    gateway, report_export, required, acks, *, complete=False, held=None
):
    """Classify synthetic evidence only; this is not a provider contract."""
    if (
        complete is not True
        or not isinstance(required, set)
        or not isinstance(report_export, str)
        or not report_export
        or report_export not in required
    ):
        return "unobserved"
    if held is True:
        return "held"
    if held is not False:
        return "unobserved"
    if not isinstance(gateway, dict) or not isinstance(acks, list):
        return "unobserved"
    keys = ("job", "run", "report_id", "sha256")
    if (
        any(not isinstance(gateway.get(k), str) or not gateway[k] for k in keys)
        or not re.fullmatch(r"[0-9a-f]{64}", gateway["sha256"])
        or any(not isinstance(item, str) or not item for item in required)
    ):
        return "conflict"
    if gateway.get("persisted") is not True:
        return "waiting"
    seen = {}
    for ack in acks:
        if not isinstance(ack, dict):
            return "conflict"
        export_id = ack.get("export_id")
        if (
            not isinstance(export_id, str)
            or not export_id
            or any(ack.get(k) != gateway[k] for k in keys)
            or (export_id in seen and seen[export_id] != ack)
        ):
            return "conflict"
        seen[export_id] = ack
    return (
        "ready"
        if all(seen.get(item, {}).get("acknowledged") is True for item in required)
        else "waiting"
    )


class Model:
    """Model the proposed delivery boundary using an isolated SQLite ledger."""

    def __init__(self, path):
        self.path = str(path)
        with sqlite3.connect(self.path) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS deliveries ("
                "job TEXT NOT NULL, run TEXT NOT NULL, report_id TEXT NOT NULL, source_sha TEXT NOT NULL, "
                "body_sha TEXT NOT NULL, state TEXT NOT NULL, PRIMARY KEY (job, run))"
            )

    def reserve_v1(self, gateway, report_export, required, acks, body, **options):
        if (
            candidate_state_v1(gateway, report_export, required, acks, **options)
            != "ready"
        ):
            raise CandidateError("candidate not ready")
        report_ack = next(ack for ack in acks if ack["export_id"] == report_export)
        return self.reserve(gateway, report_ack, body)

    def reserve(self, gateway, ack, body):
        if not isinstance(gateway, dict) or not isinstance(ack, dict):
            raise CandidateError("missing evidence")
        job, run, report_id, digest = (
            gateway.get(k) for k in ("job", "run", "report_id", "sha256")
        )
        if (
            not isinstance(job, str)
            or not job
            or not isinstance(run, str)
            or not run
            or not isinstance(report_id, str)
            or not report_id
            or not isinstance(digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
            or gateway.get("persisted") is not True
            or ack.get("acknowledged") is not True
            or any(
                ack.get(key) != gateway.get(key)
                for key in ("job", "run", "report_id", "sha256")
            )
            or not isinstance(body, bytes)
        ):
            raise CandidateError("evidence mismatch")
        body_sha = hashlib.sha256(body).hexdigest()
        with sqlite3.connect(self.path, timeout=5) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT report_id, source_sha, body_sha FROM deliveries WHERE job=? AND run=?",
                (job, run),
            ).fetchone()
            if row:
                if row != (report_id, digest, body_sha):
                    raise CandidateError("conflict")
                return False
            db.execute(
                "INSERT INTO deliveries VALUES (?, ?, ?, ?, ?, 'reserved')",
                (job, run, report_id, digest, body_sha),
            )
        return True

    def send(self, job, run, sink, body, *, fail_ack=False):
        body_sha = hashlib.sha256(body).hexdigest()
        with sqlite3.connect(self.path) as db:
            result = db.execute(
                "UPDATE deliveries SET state='sending' "
                "WHERE job=? AND run=? AND body_sha=? AND state='reserved'",
                (job, run, body_sha),
            )
            if result.rowcount != 1:
                raise CandidateError("not reserved")
        try:
            sink("synthetic-route", body)
            if fail_ack:
                raise OSError("synthetic ack failure")
        except Exception:
            state = "unknown"
        else:
            state = "accepted"
        with sqlite3.connect(self.path) as db:
            db.execute(
                "UPDATE deliveries SET state=? WHERE job=? AND run=? AND state='sending'",
                (state, job, run),
            )

    def recover(self, *, fenced):
        """Quarantine present in-flight rows; fencing cannot recover absent history."""
        if fenced is not True:
            raise RuntimeError("external sender fence required")
        with sqlite3.connect(self.path) as db:
            db.execute(
                "UPDATE deliveries SET state='unknown' WHERE state IN ('reserved', 'sending')"
            )

    def state(self, job, run):
        with sqlite3.connect(self.path) as db:
            return db.execute(
                "SELECT state, source_sha, body_sha FROM deliveries WHERE job=? AND run=?",
                (job, run),
            ).fetchone()
