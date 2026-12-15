"""SearXNG machine search gate (SPEC-0276 TSK-0033, D-SEARX).

Traefik's ``searxng-api`` router sends authenticated ``GET /search`` requests
here; its Basic middleware puts the verified user name in
``X-Searxng-Consumer`` (overwriting any caller copy) and drops the
Authorization header. The gate applies a per-consumer budget, passes only a
fixed set of query parameters to SearXNG once (no retry, 15 s deadline) and
returns SearXNG's JSON with a ``search_status``:

- ``SUCCEEDED``: results and no engine failed;
- ``PARTIAL_SUCCESS``: results, but some engines failed (``engine_failures``);
- ``NO_RESULTS``: a web engine answered and nothing matched.

When every web engine failed and there are no results, the gate answers 503
with a ``web-access-error/1`` body (``error_origin: upstream_engine``) and a
``Retry-After``, and refuses further searches until then without calling
SearXNG, so a blocked host is not hit again at once.

A search needs a token and a free slot from its consumer's budget and from the
global budget all consumers share. Over either it waits a bounded time before
it is refused with 429 DEFERRED; the refusal names the limit in ``detail`` and
``Retry-After``. Every response carries ``X-Diagnostic-Id``.

Logs carry the diagnostic ID, consumer, status, classes, the limit and the
wait only; never the query. Standard library only.
"""

from __future__ import annotations

import email.utils
import http.client
import http.server
import json
import math
import os
import re
import select
import socket
import sys
import threading
import time
import uuid
from urllib.parse import parse_qsl, urlencode, urlsplit

ERROR_CONTRACT = "web-access-error/1"
UPSTREAM_HOST = os.environ.get("SEARXNG_GATE_UPSTREAM_HOST", "searxng")
UPSTREAM_PORT = int(os.environ.get("SEARXNG_GATE_UPSTREAM_PORT", "8080"))
CONSUMER_HEADER = "X-Searxng-Consumer"
CONSUMER = re.compile(r"[A-Za-z0-9._-]{1,64}")

DEADLINE_SECONDS = 15.0
MAX_RESPONSE = 4 * 1024 * 1024
# Budgets are (searches a minute, burst, concurrency). TOTAL is the global
# budget every consumer shares; a search spends one token from it and one
# from its consumer's share. Owner decisions 2026-12-06: 15 a minute, below
# the about 20 a minute at which Google CSE answered 429 from HOME on
# 2026-12-03, split hermes 7, openclaw 4 and one agent pool of 4 (D-AGENT J).
# TOTAL is the one value to change; (10, 5, 2) gives 5/2/1, 3/1/1 and 3/1/1.
TOTAL = (15, 6, 3)
# Owner decision 2026-12-11 (v20 D-TUNE): n8n gets a named share equal to the
# former fallback; the shares may sum above TOTAL because the global bucket
# still caps the upstream rate at 15 a minute.
SHARES = {"hermes": 7 / 15, "openclaw": 4 / 15, "agents": 4 / 15, "n8n": 4 / 15}
# Basic users that spend one shared share: each Claude Code and Codex client
# keeps its own credential (revocable alone) but the four draw on one bucket.
POOLS = {name: "agents" for name in ("claude-a", "claude-b", "codex-a", "codex-b")}
# Every other Basic user, including the legacy shared `searxng-api` kept until
# the Windows host has switched to `hermes`, gets the openclaw share; the
# global budget still caps the sum.
LIMITS = {
    "*": TOTAL,
    **{
        name: tuple(max(1, round(value * share)) for value in TOTAL)
        for name, share in SHARES.items()
    },
}
GLOBAL = "*"
# A search over that budget waits up to ADMIT_WAIT_SECONDS for a token or a
# free slot before it is refused, so callers that start together are paced
# rather than refused; every admitted search still spends one token, so the
# upstream rate does not rise. At most MAX_WAITERS wait per consumer; any
# more are refused at once instead of parking threads.
ADMIT_WAIT_SECONDS = 6.0
MAX_WAITERS = 4
CONFIG_TTL = 300.0

# Only these parameters reach SearXNG; anything else (engines, categories,
# theme, ...) is dropped, so a caller cannot pick an engine or category.
PARAMS = {
    "q": re.compile(r"(?s).{1,400}"),
    "format": re.compile(r"json"),
    "pageno": re.compile(r"[1-5]"),
    "language": re.compile(r"auto|all|[A-Za-z]{2,3}(-[A-Za-z]{2,4})?"),
    "time_range": re.compile(r"day|week|month|year"),
    "safesearch": re.compile(r"[012]"),
}

# SearXNG's English engine error texts (webutils.exception_classname_to_text,
# pin 2026.11.30). The gate sends no Accept-Language, so they stay English.
ENGINE_CLASSES = (
    ("captcha", "CHALLENGE_REQUIRED"),
    ("too many requests", "UPSTREAM_RATE_LIMITED"),
    ("access denied", "UPSTREAM_BLOCKED"),
    ("timeout", "UPSTREAM_UNAVAILABLE"),
    ("http", "UPSTREAM_UNAVAILABLE"),
    ("network error", "UPSTREAM_UNAVAILABLE"),
    ("ssl", "UPSTREAM_UNAVAILABLE"),
    ("proxy error", "UPSTREAM_UNAVAILABLE"),
)
# Worst first; the overall class of an all-engine failure.
SEVERITY = (
    "CHALLENGE_REQUIRED",
    "UPSTREAM_RATE_LIMITED",
    "UPSTREAM_BLOCKED",
    "UPSTREAM_UNAVAILABLE",
    "UNCLASSIFIED",
)
# Engine refusals that start the shared cooldown.
REFUSALS = frozenset(
    {"CHALLENGE_REQUIRED", "UPSTREAM_RATE_LIMITED", "UPSTREAM_BLOCKED"}
)
# Seconds until SearXNG tries a suspended engine again; mirrors
# search.suspended_times in settings.yml (a test keeps them equal). A
# timeout or HTTP error suspends for ban_time_on_fail, 5 s doubling to 120 s.
RETRY_AFTER = {
    "CHALLENGE_REQUIRED": 3600,
    "UPSTREAM_RATE_LIMITED": 180,
    "UPSTREAM_BLOCKED": 180,
    "UPSTREAM_UNAVAILABLE": 30,
    "UNCLASSIFIED": 30,
}

_lock = threading.Lock()
_cond = threading.Condition(_lock)
_waiting: dict[str, int] = {}
_buckets: dict[str, list[float]] = {}  # consumer -> [tokens, last refill]
_in_flight: dict[str, int] = {}
_cooldown = {"until": 0.0, "body": None}
_web_engines = {"at": 0.0, "names": frozenset()}


class GateError(Exception):
    def __init__(self, http_status, origin, failure, stage, **extra):
        super().__init__(failure)
        self.http_status = http_status
        self.body = {
            "error_origin": origin,
            "failure_class": failure,
            "stage": stage,
            **extra,
        }


def retry_after_seconds(value, now=None):
    """Seconds from a Retry-After value (delta or HTTP date), bounded 1..3600."""
    value = (value or "").strip()
    if re.fullmatch(r"[0-9]{1,9}", value):
        seconds = int(value)
    else:
        try:
            when = email.utils.parsedate_to_datetime(value).timestamp()
        except (TypeError, ValueError, IndexError, OverflowError):
            return None
        seconds = math.ceil(when - (time.time() if now is None else now))
    return min(max(seconds, 1), 3600)


def is_query_syntax(token):
    """True for a token SearXNG parses as a bang or a forced timeout.

    Mirrors searx/query.py: BangParser and ExternalBangParser take any token
    starting with "!", TimeoutParser any "<" followed by str.isdigit() digits
    (Unicode digits included).
    """
    return token.startswith("!") or (token.startswith("<") and token[1:].isdigit())


def parse_query(target):
    parts = urlsplit(target)
    if parts.path != "/search":
        raise GateError(404, "local_policy", "POLICY_DENIED", "gate")
    params = {}
    for name, value in parse_qsl(parts.query, keep_blank_values=True):
        if name not in PARAMS:
            continue
        if name in params or not PARAMS[name].fullmatch(value):
            raise GateError(400, "local_policy", "POLICY_DENIED", "gate")
        params[name] = value
    if "q" not in params or not params["q"].strip():
        raise GateError(400, "local_policy", "POLICY_DENIED", "gate")
    # SearXNG reads every whitespace-separated token: "<N" forces the engine
    # timeout and "!name", "!!name" or "!!" pick an engine or category or
    # redirect. A caller must not steer engines or shared cooldown through q.
    if any(is_query_syntax(token) for token in params["q"].split()):
        raise GateError(
            400, "local_policy", "POLICY_DENIED", "gate", detail="query syntax token"
        )
    params["format"] = "json"
    params["categories"] = "general"
    return params


def _limits(key):
    return LIMITS.get(key) or LIMITS["openclaw"]


def _refill(key, now):
    rate, burst, _ = _limits(key)
    tokens, last = _buckets.get(key, (float(burst), now))
    tokens = min(float(burst), tokens + (now - last) * rate / 60.0)
    _buckets[key] = [tokens, now]
    return tokens


def _deferred(limit, retry_after, waited):
    error = GateError(
        429,
        "local_policy",
        "DEFERRED",
        "gate",
        retry_after_seconds=max(retry_after, 1),
        detail=limit,
    )
    error.waited = waited
    return error


def admit(consumer):
    """Charge one search to the consumer and return the seconds it waited.

    Waits up to ADMIT_WAIT_SECONDS for a token and a free slot in both the
    consumer's and the global budget, then raises 429 DEFERRED whose
    ``detail`` names the limit: ``consumer_rate``, ``consumer_concurrency``,
    ``global_rate``, ``global_concurrency`` or ``admission_queue_full``.
    """
    share = POOLS.get(consumer, consumer)
    started = time.monotonic()
    deadline = started + ADMIT_WAIT_SECONDS
    queued = False
    with _cond:
        try:
            while True:
                now = time.monotonic()
                limit = refill = None
                for key, name in ((share, "consumer"), (GLOBAL, "global")):
                    rate, _, concurrency = _limits(key)
                    tokens = _refill(key, now)
                    if tokens < 1.0:
                        limit = f"{name}_rate"
                        refill = (1.0 - tokens) * 60.0 / rate
                        break
                    if _in_flight.get(key, 0) >= concurrency:
                        limit = f"{name}_concurrency"
                        break
                if limit is None:
                    for key in (share, GLOBAL):
                        _buckets[key][0] -= 1.0
                        _in_flight[key] = _in_flight.get(key, 0) + 1
                    return now - started
                retry_after = 1 if refill is None else math.ceil(refill)
                remaining = deadline - now
                if remaining <= 0:
                    raise _deferred(limit, retry_after, now - started)
                if not queued:
                    if _waiting.get(consumer, 0) >= MAX_WAITERS:
                        raise _deferred(
                            "admission_queue_full", retry_after, now - started
                        )
                    _waiting[consumer] = _waiting.get(consumer, 0) + 1
                    queued = True
                _cond.wait(remaining if refill is None else min(remaining, refill))
        finally:
            if queued:
                count = _waiting.get(consumer, 1) - 1
                if count > 0:
                    _waiting[consumer] = count
                else:
                    _waiting.pop(consumer, None)


def release(consumer):
    with _cond:
        for key in (POOLS.get(consumer, consumer), GLOBAL):
            count = _in_flight.get(key, 1) - 1
            if count > 0:
                _in_flight[key] = count
            else:
                _in_flight.pop(key, None)
        _cond.notify_all()


def upstream(path, timeout):
    """One GET to SearXNG; returns (status, headers, body). Never retries."""
    conn = http.client.HTTPConnection(UPSTREAM_HOST, UPSTREAM_PORT, timeout=timeout)
    try:
        try:
            conn.connect()
        except OSError:
            raise GateError(502, "network", "TRANSIENT_NETWORK", "gate") from None
        try:
            # No caller header is forwarded; no Accept-Language keeps engine
            # error texts in English for classification.
            conn.request("GET", path, headers={"Accept": "application/json"})
            response = conn.getresponse()
            body = response.read(MAX_RESPONSE + 1)
        except OSError:
            raise GateError(504, "network", "TRANSIENT_NETWORK", "gate") from None
        if len(body) > MAX_RESPONSE:
            raise GateError(502, "local_policy", "SERVICE_UNAVAILABLE", "gate")
        return response.status, response.headers, body
    finally:
        conn.close()


def web_engines():
    """Enabled engines in the web category, from SearXNG /config (cached)."""
    now = time.monotonic()
    if now - _web_engines["at"] < CONFIG_TTL and _web_engines["names"]:
        return _web_engines["names"]
    try:
        status, _, body = upstream("/config", 5.0)
        engines = json.loads(body)["engines"] if status == 200 else []
        names = frozenset(
            e["name"]
            for e in engines
            if e.get("enabled") and "web" in (e.get("categories") or [])
        )
    except (GateError, ValueError, KeyError, TypeError):
        names = frozenset()
    if names:
        _web_engines.update(at=now, names=names)
    return names


def engine_failures(unresponsive):
    failures = []
    for item in unresponsive if isinstance(unresponsive, list) else []:
        if not (isinstance(item, list) and len(item) == 2):
            continue
        name, message = (str(item[0])[:64], str(item[1]).lower())
        failure = next(
            (cls for text, cls in ENGINE_CLASSES if text in message), "UNCLASSIFIED"
        )
        failures.append(
            {
                "engine": name,
                "failure_class": failure,
                "suspended": message.startswith("suspended"),
            }
        )
    return failures


def classify(data, web):
    """search_status for a 200 answer, or raise the all-engine failure."""
    failures = engine_failures(data.get("unresponsive_engines"))
    found = any(data.get(k) for k in ("results", "answers", "infoboxes"))
    if found:
        return ("PARTIAL_SUCCESS" if failures else "SUCCEEDED"), failures
    failed = {f["engine"] for f in failures}
    # Without a known web engine set, any failure on an empty answer counts.
    all_failed = failed >= web if web else bool(failures)
    if not all_failed:
        return "NO_RESULTS", failures
    worst = min(
        (f["failure_class"] for f in failures),
        key=SEVERITY.index,
        default="UNCLASSIFIED",
    )
    seconds = min(
        RETRY_AFTER[f["failure_class"]] for f in failures if f["failure_class"] == worst
    )
    extra = {"retry_after_seconds": seconds}
    if worst == "CHALLENGE_REQUIRED":
        extra["challenge_type"] = "other"
    error = GateError(503, "upstream_engine", worst, "engine", **extra)
    # The shared cooldown needs every failed web engine to have refused.
    web_failures = [f for f in failures if not web or f["engine"] in web]
    error.shared = bool(web_failures) and all(
        f["failure_class"] in REFUSALS for f in web_failures
    )
    raise error


def search(params, deadline):
    now = time.time()
    with _lock:
        if _cooldown["until"] > now:
            body = dict(_cooldown["body"])
            body["retry_after_seconds"] = max(1, math.ceil(_cooldown["until"] - now))
            raise GateError(503, **body)
    status, headers, body = upstream("/search?" + urlencode(params), deadline)
    if status == 403:  # json missing from search.formats
        raise GateError(403, "local_policy", "POLICY_DENIED", "gate")
    if status == 429:  # SearXNG's own limiter, if it is ever turned on
        seconds = retry_after_seconds(headers.get("Retry-After")) or 60
        raise GateError(
            429, "local_policy", "DEFERRED", "gate", retry_after_seconds=seconds
        )
    if status != 200:
        raise GateError(503, "local_policy", "SERVICE_UNAVAILABLE", "gate")
    try:
        data = json.loads(body)
        if not isinstance(data, dict):
            raise ValueError
    except ValueError:
        raise GateError(503, "local_policy", "SERVICE_UNAVAILABLE", "gate") from None
    try:
        search_status, failures = classify(data, web_engines())
    except GateError as error:
        until = time.time() + error.body["retry_after_seconds"]
        # Only an engine's own refusal blocks every consumer; a timeout or
        # HTTP error could come from one caller's request and stays per call.
        if getattr(error, "shared", False):
            with _lock:
                _cooldown["until"] = until
                _cooldown["body"] = {
                    "origin": "upstream_engine",
                    "failure": error.body["failure_class"],
                    "stage": "engine",
                    **(
                        {"challenge_type": "other"}
                        if "challenge_type" in error.body
                        else {}
                    ),
                }
        error.body["retry_not_before"] = time.strftime(
            "%Y-%m-%dT%H:%M:%SZ", time.gmtime(until)
        )
        raise
    data["search_status"] = search_status
    data["engine_failures"] = failures
    return data


def _peer_gone(sock):
    """True when the client already closed its side; a clean close still accepts one write."""
    if sock is None:
        return False
    try:
        readable, _, _ = select.select([sock], [], [], 0)
        return bool(readable) and sock.recv(1, socket.MSG_PEEK) == b""
    except (OSError, ValueError):
        return True


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "searxng-gate"
    sys_version = ""

    def log_message(self, *args):  # the default line would print the query
        pass

    def _send(self, status, body, retry_after=None):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if body.get("diagnostic_id"):
            # Lets a caller's proxy log the ID without parsing the body.
            self.send_header("X-Diagnostic-Id", body["diagnostic_id"])
        if retry_after:
            self.send_header("Retry-After", str(retry_after))
        try:
            if _peer_gone(getattr(self, "connection", None)):
                raise BrokenPipeError(32, "client closed before the response")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            return False  # the client hung up; the caller logs one 499 line
        return True

    def _closed(self, diagnostic_id, consumer, ready_status):
        elapsed = round((time.monotonic() - self._started) * 1000)
        print(
            f"{diagnostic_id} consumer={consumer} status=499 class=CLIENT_CLOSED "
            f"ready_status={ready_status} elapsed_ms={elapsed}",
            file=sys.stderr,
            flush=True,
        )

    def _log(self, diagnostic_id, consumer, status, detail):
        print(
            f"{diagnostic_id} consumer={consumer} status={status} {detail}",
            file=sys.stderr,
            flush=True,
        )

    def _handle(self):
        diagnostic_id = uuid.uuid4().hex
        consumer = "-"
        admitted = False
        waited = None
        self._started = time.monotonic()
        try:
            name = self.headers.get(CONSUMER_HEADER) or ""
            if not CONSUMER.fullmatch(name):
                raise GateError(401, "ingress_auth", "AUTH_REQUIRED", "ingress")
            consumer = name
            if self.command != "GET":
                raise GateError(405, "local_policy", "POLICY_DENIED", "gate")
            target = (
                self.requestline.split(" ")[1]
                if self.requestline.count(" ") == 2
                else ""
            )
            params = parse_query(target)
            waited = admit(consumer)
            admitted = True
            data = search(params, DEADLINE_SECONDS)
            data["error_contract"] = ERROR_CONTRACT
            data["diagnostic_id"] = diagnostic_id
            if not self._send(200, data):
                self._closed(diagnostic_id, consumer, 200)
                return
            classes = sorted({f["failure_class"] for f in data["engine_failures"]})
            self._log(
                diagnostic_id,
                consumer,
                200,
                f"search_status={data['search_status']} "
                f"results={len(data.get('results') or [])} "
                f"engine_failures={','.join(classes) or '-'}"
                f" waited_ms={round(waited * 1000)}",
            )
        except GateError as error:
            waited = getattr(error, "waited", waited)
            body = {
                "contract": ERROR_CONTRACT,
                "operation": "search",
                "http_status": error.http_status,
                "attempt_count": 1 if admitted else 0,
                "diagnostic_id": diagnostic_id,
                **error.body,
            }
            if not self._send(
                error.http_status, body, error.body.get("retry_after_seconds")
            ):
                self._closed(diagnostic_id, consumer, error.http_status)
                return
            self._log(
                diagnostic_id,
                consumer,
                error.http_status,
                f"origin={error.body['error_origin']} class={error.body['failure_class']}"
                + (f" limit={error.body['detail']}" if "detail" in error.body else "")
                + (
                    f" retry_after={error.body['retry_after_seconds']}"
                    if "retry_after_seconds" in error.body
                    else ""
                )
                + (f" waited_ms={round(waited * 1000)}" if waited is not None else ""),
            )
        except Exception as error:  # never drop a request unanswered
            body = {
                "contract": ERROR_CONTRACT,
                "operation": "search",
                "http_status": 500,
                "attempt_count": 1 if admitted else 0,
                "diagnostic_id": diagnostic_id,
                "error_origin": "local_policy",
                "failure_class": "UNCLASSIFIED",
                "stage": "gate",
            }
            if not self._send(500, body):
                self._closed(diagnostic_id, consumer, 500)
            # The type only: the message could echo the query.
            self._log(diagnostic_id, consumer, 500, f"error={type(error).__name__}")
        finally:
            if admitted:
                release(consumer)

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = _handle


def main(argv):
    address = argv[1] if len(argv) > 1 else "0.0.0.0"
    server = http.server.ThreadingHTTPServer((address, 8080), Handler)
    server.daemon_threads = True
    server.serve_forever()


if __name__ == "__main__":
    main(sys.argv)
