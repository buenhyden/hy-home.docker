"""Fixed-origin HTTPS helper for Claude Code and Codex (SPEC-0276 TSK-0048).

An agent names a registered service and operation and passes a JSON payload;
the helper builds the only request that pair allows, against a fixed origin,
follows no redirect, uses no proxy, never retries and reports a typed result.
It is not a general proxy: no caller-chosen URL, header, method or command.

Owner decision 2026-12-06: the self-hosted Firecrawl gate is always tried
first. The Firecrawl cloud API is a fallback only when the caller marks the
content public, the gate was unavailable (request never delivered, 502/503 or
another 5xx except 504), and a local free-credit budget allows it. Auth or
policy refusals, 429, 504 and an unanswered request never fall back.
Credentials come from files the owner provides and are never echoed.
"""

from __future__ import annotations

import base64
import datetime
import json
import math
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
import uuid

MAX_BODY = 32 * 1024
MAX_RESPONSE = 4 * 1024 * 1024

ORIGINS = {
    "searxng": ("https://searxng.hy.home.arpa", "basic"),
    "firecrawl": ("https://firecrawl.hy.home.arpa", "bearer"),
    "crawl4ai": ("https://crawl4ai.hy.home.arpa", "bearer"),
}
CLOUD_ORIGIN = "https://api.firecrawl.dev"
ALLOWED_ORIGINS = {origin for origin, _ in ORIGINS.values()} | {CLOUD_ORIGIN}

# (service, operation) -> (method, path, required payload keys, timeout s).
# Timeouts exceed each gate's deadline (RUN-0113 step 8, crawl4ai profiles).
OPERATIONS = {
    ("searxng", "search"): ("GET", "/search", {"q"}, 20),
    ("firecrawl", "search"): ("POST", "/v2/search", {"query"}, 20),
    ("firecrawl", "scrape"): ("POST", "/v2/scrape", {"url"}, 80),
    ("firecrawl", "map"): ("POST", "/v2/map", {"url"}, 40),
    ("firecrawl", "crawl"): ("POST", "/v2/crawl", {"url"}, 20),
    ("firecrawl", "status"): ("GET", "/v2/crawl/{job_id}", {"job_id"}, 15),
    ("crawl4ai", "crawl"): ("POST", "/crawl", {"urls"}, 35),
}
SEARXNG_PARAMS = {"q", "pageno", "language", "time_range", "safesearch"}
CRAWL4AI_PROFILES = {"static": 35, "render": 50}
JOB_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

# Cloud fallback: single-request operations only (jobs stay with the gate).
CLOUD_OPERATIONS = {"search", "scrape", "map"}
FALLBACK_OUTCOMES = {"TRANSIENT_NETWORK", "UPSTREAM_UNAVAILABLE", "UPSTREAM_ERROR"}
BUDGET_MARGIN = 0.1  # stop at 90% of the owner-set free credits


class CallError(ValueError):
    """The request was refused before anything was sent."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # a 3xx comes back as an HTTPError, never followed


def opener(ca_file: str | None) -> urllib.request.OpenerDirector:
    """No proxy, no redirect. ``ca_file`` pins the HOME CA; None = public CAs."""
    if ca_file:
        context = ssl.create_default_context(cafile=ca_file)
    else:
        context = ssl.create_default_context()
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=context),
        _NoRedirect(),
    )


def _auth(scheme: str, credential: str) -> str:
    if not credential or "\n" in credential:
        raise CallError("credential file must hold one non-empty line")
    if scheme == "basic":
        if ":" not in credential:
            raise CallError("searxng credential must be user:password")
        return "Basic " + base64.b64encode(credential.encode()).decode()
    return "Bearer " + credential


def build(service, operation, payload, credential, origin=None):
    """Return (Request, timeout) or raise CallError; nothing is sent here."""
    if (service, operation) not in OPERATIONS:
        raise CallError("unknown service or operation")
    if not isinstance(payload, dict):
        raise CallError("payload must be a JSON object")
    method, path, required, timeout = OPERATIONS[(service, operation)]
    missing = required - set(payload)
    if missing:
        raise CallError("missing payload keys: " + ",".join(sorted(missing)))
    base, scheme = ORIGINS[service]
    origin = origin or base
    if origin not in ALLOWED_ORIGINS or (
        origin == CLOUD_ORIGIN and service != "firecrawl"
    ):
        raise CallError("origin not allowed")
    headers = {"Accept": "application/json", "Authorization": _auth(scheme, credential)}
    data = None
    if service == "searxng":
        extra = set(payload) - SEARXNG_PARAMS
        if extra:
            raise CallError("unsupported search parameters: " + ",".join(sorted(extra)))
        query = {k: str(v) for k, v in payload.items()}
        query["format"] = "json"
        path += "?" + urllib.parse.urlencode(sorted(query.items()))
    elif operation == "status":
        if len(payload) != 1 or not JOB_ID.fullmatch(str(payload["job_id"])):
            raise CallError("status takes exactly one job_id")
        path = path.format(job_id=payload["job_id"])
    else:
        if service == "crawl4ai":
            profile = payload.get("profile_id", "static")
            if profile not in CRAWL4AI_PROFILES or set(payload) - {
                "urls",
                "profile_id",
            }:
                raise CallError("crawl4ai takes urls and profile_id static|render")
            timeout = CRAWL4AI_PROFILES[profile]
        data = json.dumps(payload, separators=(",", ":")).encode()
        if len(data) > MAX_BODY:
            raise CallError("payload over 32 KiB")
        headers["Content-Type"] = "application/json"
        if (service, operation) == ("firecrawl", "crawl"):
            headers["Idempotency-Key"] = uuid.uuid4().hex
    request = urllib.request.Request(
        origin + path, data=data, method=method, headers=headers
    )
    return request, timeout


def classify(status, sent, tls=False):
    """Typed outcome; UNKNOWN_OUTCOME is never retried or failed over."""
    if status is None:
        if tls:
            return "TLS_REFUSED"
        return "UNKNOWN_OUTCOME" if sent else "TRANSIENT_NETWORK"
    if 200 <= status < 300:
        return "OK"
    if 300 <= status < 400:
        return "REDIRECT_REFUSED"  # e.g. SearXNG without Basic -> SSO page
    if status in (401, 403):
        return "AUTH_REFUSED"
    if status == 402:
        return "PAYMENT_REQUIRED"
    if status == 429:
        return "RATE_LIMITED"
    if status in (502, 503):
        return "UPSTREAM_UNAVAILABLE"
    if status == 504:
        return "UNKNOWN_OUTCOME"
    return "REFUSED" if status < 500 else "UPSTREAM_ERROR"


def send(request, timeout, http) -> dict:
    """One attempt. A URLError means the request was not delivered (connect or
    send failed); a timeout while waiting for the answer is UNKNOWN_OUTCOME."""
    status, headers, body, sent, tls = None, {}, None, True, False
    try:
        response = http.open(request, timeout=timeout)
        status, headers = response.status, dict(response.headers)
        body = response.read(MAX_RESPONSE + 1)
    except urllib.error.HTTPError as exc:
        status, headers = exc.code, dict(exc.headers or {})
        body = exc.read(MAX_RESPONSE + 1) if exc.fp else b""
    except urllib.error.URLError as exc:
        sent, tls = False, isinstance(exc.reason, ssl.SSLError)
    except TimeoutError:
        pass
    lower = {k.lower(): v for k, v in headers.items()}
    result = {
        "outcome": classify(status, sent, tls),
        "http_status": status,
        "diagnostic_id": lower.get("x-diagnostic-id"),
        "retry_after": lower.get("retry-after"),
    }
    if body is not None:
        if len(body) > MAX_RESPONSE:
            result["truncated"], body = True, body[:MAX_RESPONSE]
        try:
            result["body"] = json.loads(body) if body else None
        except ValueError:
            result["body"] = None  # non-JSON (an SSO page) is not passed on
    return result


def cloud_credits(operation, payload) -> int:
    """Conservative per-call credit estimate (search: 2 per 10 results)."""
    if operation == "search":
        return 2 * math.ceil(int(payload.get("limit", 5)) / 10)
    return 1


class Budget:
    """Local free-credit guard backed by an owner-chosen JSON file.

    File: {"limit": <free credits>, "used": <n>, "exhausted": false, "calls": []}.
    The owner sets ``limit`` from the provider's current free-credit terms.
    """

    def __init__(self, path):
        self.path = path
        with open(path, encoding="utf-8") as handle:
            self.state = json.load(handle)

    def allows(self, credits) -> bool:
        s = self.state
        if s.get("exhausted"):
            return False
        return s["used"] + credits <= s["limit"] * (1 - BUDGET_MARGIN)

    def record(self, operation, credits, outcome):
        s = self.state
        if outcome == "PAYMENT_REQUIRED":
            s["exhausted"] = True
        elif outcome == "OK":
            s["used"] += credits
        s.setdefault("calls", []).append(
            {
                "at": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
                "operation": operation,
                "credits": credits if outcome == "OK" else 0,
                "outcome": outcome,
            }
        )
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(s, handle, indent=1)


def call(service, operation, payload, credential, http, *, cloud=None) -> dict:
    """Self-hosted first. ``cloud`` = (credential, opener, Budget, public)."""
    request, timeout = build(service, operation, payload, credential)
    result = {"service": service, "operation": operation, "route": "self-hosted"}
    result.update(send(request, timeout, http))
    if not (
        cloud
        and service == "firecrawl"
        and operation in CLOUD_OPERATIONS
        and result["outcome"] in FALLBACK_OUTCOMES
    ):
        return result
    cloud_credential, cloud_http, budget, public = cloud
    if not public:
        result["cloud"] = "SKIPPED_PRIVATE"
        return result
    credits = cloud_credits(operation, payload)
    if not budget.allows(credits):
        result["cloud"] = "SKIPPED_BUDGET"
        return result
    request, timeout = build(
        service, operation, payload, cloud_credential, origin=CLOUD_ORIGIN
    )
    fallback = send(request, timeout, cloud_http)
    budget.record(operation, credits, fallback["outcome"])
    return {
        "service": service,
        "operation": operation,
        "route": "cloud-fallback",
        "self_hosted_outcome": result["outcome"],
        **fallback,
    }
