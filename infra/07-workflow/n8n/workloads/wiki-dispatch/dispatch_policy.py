"""Decide what the Wiki dispatcher does with each job API answer.

The n8n dispatch workflow and the Wiki job API both follow this table. It is
pure: no network, no clock, no storage. A 202 means the job was accepted, never
that it finished (RFC 9110 section 15.3.3). A submit whose outcome is unknown
is reconciled by its idempotency key before anything is sent again, so a
non-idempotent apply is never blindly repeated.

Retry-After (RFC 9110 section 10.2.3) is honoured as delay-seconds or as an
HTTP-date and is never shortened. A wait longer than the run's wait budget
becomes a defer with the absolute next_attempt_at. The n8n workflow keeps
that time, with the original key, body digest and deadline, in its sender
intent store (an n8n Data Table, v6.5 P12-T03) before the first send; this
module keeps no state.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from email.utils import parsedate_to_datetime

JOB_STATES = {"pending", "running", "partial", "succeeded", "failed", "cancelled"}
TERMINAL = {"succeeded", "failed", "cancelled"}
WAIT_BUDGET_SECONDS = 300


@dataclass(frozen=True)
class Action:
    # accepted, adopt, retry, defer, reconcile, superseded, dead_letter, wait, done
    kind: str
    delay_seconds: int = 0
    reason: str = ""
    job_id: str | None = None
    next_attempt_at: float | None = None


def _retry_after(headers: dict, now: float | None):
    """Return (delay_seconds or None, next_attempt_at or None); (None, None) if absent or invalid."""
    value = {k.lower(): v for k, v in (headers or {}).items()}.get("retry-after")
    if value is None:
        return None, None
    text = str(value).strip()
    if text.isdigit():
        delay = int(text)
        return delay, (None if now is None else now + delay)
    try:
        moment = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None, None
    if moment is None or moment.tzinfo is None:
        return None, None
    at = moment.timestamp()
    if now is None:
        return None, at
    return max(0, math.ceil(at - now)), at


def _backoff(attempt: int) -> int:
    return min(2 ** max(attempt - 1, 0) * 5, WAIT_BUDGET_SECONDS)


def on_submit(
    status: int | None,
    *,
    headers: dict | None = None,
    body: dict | None = None,
    attempt: int,
    max_attempts: int,
    sent: bool = True,
    now: float | None = None,
    wait_budget_seconds: int = WAIT_BUDGET_SECONDS,
) -> Action:
    """Map one submit outcome to the next action.

    status None means no HTTP answer: sent False is a connection that never
    carried the request (safe to resend), sent True is a timeout or a reset
    after sending (unknown outcome). now is the caller's clock in epoch
    seconds; without it an HTTP-date Retry-After is kept as an absolute defer.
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
        if exhausted:
            return Action("dead_letter", reason=f"http-{status}-retries-exhausted")
        delay, at = _retry_after(headers, now)
        if delay is None and at is None:
            return Action("retry", _backoff(attempt), f"http-{status}")
        if delay is None or delay > wait_budget_seconds:
            return Action(
                "defer",
                delay or 0,
                f"http-{status}-retry-after-"
                + ("date-without-clock" if delay is None else "beyond-budget"),
                next_attempt_at=at,
            )
        return Action("retry", delay, f"http-{status}-retry-after", next_attempt_at=at)
    if 400 <= status < 500:
        return Action("dead_letter", reason=f"http-{status}-rejected")
    return Action("reconcile", reason=f"http-{status}-outcome-unknown")


def on_reconcile(
    status: int | None,
    *,
    body: dict | None = None,
    key: str | None = None,
    attempt: int,
    max_attempts: int,
) -> Action:
    """Map a lookup by idempotency key; only an authoritative 404 allows a resubmit.

    Authoritative means the job API itself says it holds no job for this
    key: code idempotency_key_not_found naming the same key. A bare 404 from
    a proxy, or one that hides a permission failure, keeps the outcome unknown.
    """
    body = body or {}
    if status == 200 and body.get("job_id"):
        return Action("adopt", job_id=body["job_id"], reason="found-by-idempotency-key")
    if (
        status == 404
        and body.get("code") == "idempotency_key_not_found"
        and key is not None
        and body.get("idempotency_key") == key
    ):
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
