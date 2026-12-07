"""Test-only model; stale backups need external reconciliation, not implemented here."""

import hashlib
import re
import sqlite3


class CandidateError(ValueError):
    pass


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
