"""Decide what the Wiki dispatcher does with each job API answer.

The n8n dispatch workflow and the Wiki job API both follow this table. It is
pure: no network, no clock, no storage. A 202 means the job was accepted, never
that it finished (RFC 9110 section 15.3.3). A submit whose outcome is unknown
is reconciled by its idempotency key before anything is sent again, so a
non-idempotent apply is never blindly repeated.
"""

from __future__ import annotations

from dataclasses import dataclass

JOB_STATES = {"pending", "running", "partial", "succeeded", "failed", "cancelled"}
TERMINAL = {"succeeded", "failed", "cancelled"}
MAX_RETRY_AFTER_SECONDS = 300


@dataclass(frozen=True)
class Action:
    kind: str  # accepted, adopt, retry, reconcile, superseded, dead_letter, wait, done
    delay_seconds: int = 0
    reason: str = ""
    job_id: str | None = None


def _retry_after(headers: dict) -> int | None:
    value = {k.lower(): v for k, v in (headers or {}).items()}.get("retry-after")
    if value is None or not str(value).isdigit():
        return None
    return min(int(value), MAX_RETRY_AFTER_SECONDS)


def _backoff(attempt: int) -> int:
    return min(2 ** max(attempt - 1, 0) * 5, MAX_RETRY_AFTER_SECONDS)


def on_submit(
    status: int | None,
    *,
    headers: dict | None = None,
    body: dict | None = None,
    attempt: int,
    max_attempts: int,
    sent: bool = True,
) -> Action:
    """Map one submit outcome to the next action.

    status None means no HTTP answer: sent False is a connection that never
    carried the request (safe to resend), sent True is a timeout or a reset
    after sending (unknown outcome).
    """
    body = body or {}
    job_id = body.get("job_id")
    exhausted = attempt >= max_attempts
    if status is None:
        if not sent:
            if exhausted:
                return Action("dead_letter", reason="connect-retries-exhausted")
            return Action("retry", _backoff(attempt), "not-sent")
        return Action("reconcile", reason="outcome-unknown")
    if status in (200, 201, 202):
        if not job_id:
            return Action("reconcile", reason="accepted-without-job-id")
        return Action("accepted", job_id=job_id, reason=f"http-{status}")
    if status == 409:
        if job_id:
            return Action("adopt", job_id=job_id, reason="duplicate-idempotency-key")
        return Action("reconcile", reason="conflict-without-job-id")
    if status == 412:
        return Action("superseded", reason="source-revision-changed")
    if status in (429, 503):
        delay = _retry_after(headers)
        if exhausted:
            return Action("dead_letter", reason=f"http-{status}-retries-exhausted")
        return Action(
            "retry", delay if delay is not None else _backoff(attempt), f"http-{status}"
        )
    if 400 <= status < 500:
        return Action("dead_letter", reason=f"http-{status}-rejected")
    return Action("reconcile", reason=f"http-{status}-outcome-unknown")


def on_reconcile(
    status: int | None, *, body: dict | None = None, attempt: int, max_attempts: int
) -> Action:
    """Map a lookup by idempotency key; only a clear 404 allows a resubmit."""
    body = body or {}
    if status == 200 and body.get("job_id"):
        return Action("adopt", job_id=body["job_id"], reason="found-by-idempotency-key")
    if status == 404:
        if attempt >= max_attempts:
            return Action("dead_letter", reason="not-found-retries-exhausted")
        return Action("retry", _backoff(attempt), "not-found-resubmit")
    if attempt >= max_attempts:
        return Action("dead_letter", reason="reconcile-unavailable-quarantined")
    return Action("reconcile", _backoff(attempt), "reconcile-unavailable")


def on_status(job: dict, *, now: float, deadline: float) -> Action:
    """Judge a polled job; success needs a receipt with a verified generation."""
    state = job.get("state")
    if state not in JOB_STATES:
        return Action(
            "dead_letter", reason="unknown-job-state", job_id=job.get("job_id")
        )
    if state == "succeeded":
        receipt = job.get("receipt") or {}
        if not receipt.get("generation") or not receipt.get("verified"):
            return Action(
                "dead_letter",
                reason="success-without-receipt",
                job_id=job.get("job_id"),
            )
        return Action("done", reason="succeeded", job_id=job.get("job_id"))
    if state in TERMINAL:
        return Action("done", reason=state, job_id=job.get("job_id"))
    if now > deadline:
        return Action(
            "dead_letter",
            reason="deadline-exceeded-cancel-requested",
            job_id=job.get("job_id"),
        )
    return Action("wait", 30, state, job.get("job_id"))


def notification_outcome(job_action: Action, sent_ok: bool) -> dict:
    """Keep a failed notice apart from the job result it reports."""
    return {"job": job_action.reason, "notification": "sent" if sent_ok else "failed"}
