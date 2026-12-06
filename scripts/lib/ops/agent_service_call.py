"""Fixed-origin HTTPS helper for Claude Code and Codex (SPEC-0276 TSK-0048).

An agent names a registered service and operation and passes a JSON payload;
the helper validates every payload key against that operation's allowlist,
builds the only request the pair allows against a fixed origin, follows no
redirect, uses no proxy, never retries and reports a typed result. It is not a
general proxy: no caller-chosen URL origin, header, method or command, and a
target URL must be a public http(s) page (the Firecrawl gate's own rule).

Owner decision 2026-12-06: the self-hosted Firecrawl gate is always tried
first. The Firecrawl cloud API is a fallback only when the caller marks the
content public, the gate was unavailable (request never delivered, 502/503 or
another 5xx except 504), and a local free-credit budget reserves the cost
first. Auth or policy refusals, 429, 504 and an unanswered request never fall
back. Credentials come from files the owner provides and are never echoed.
"""

from __future__ import annotations

import base64
import datetime
import ipaddress
import json
import math
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

MAX_BODY = 32 * 1024
MAX_RESPONSE = 4 * 1024 * 1024
MAX_URL_LENGTH = 2048
BLOCKED_SUFFIXES = (".arpa", ".local", ".internal", ".localhost", ".home", ".lan")

ORIGINS = {
    "searxng": ("https://searxng.hy.home.arpa", "basic"),
    "firecrawl": ("https://firecrawl.hy.home.arpa", "bearer"),
    "crawl4ai": ("https://crawl4ai.hy.home.arpa", "bearer"),
}
CLOUD_ORIGIN = "https://api.firecrawl.dev"
ALLOWED_ORIGINS = {origin for origin, _ in ORIGINS.values()} | {CLOUD_ORIGIN}

# (service, operation) -> (method, path, timeout s). Timeouts exceed each
# gate's deadline (RUN-0113 step 8, crawl4ai profiles).
OPERATIONS = {
    ("searxng", "search"): ("GET", "/search", 20),
    ("firecrawl", "search"): ("POST", "/v2/search", 20),
    ("firecrawl", "scrape"): ("POST", "/v2/scrape", 80),
    ("firecrawl", "map"): ("POST", "/v2/map", 40),
    ("firecrawl", "crawl"): ("POST", "/v2/crawl", 20),
    ("firecrawl", "status"): ("GET", "/v2/crawl/{job_id}", 15),
    ("crawl4ai", "crawl"): ("POST", "/crawl", 35),
}
FORMATS = {"markdown", "html", "rawHtml", "links"}
SEARXNG_PARAMS = {"q", "pageno", "language", "time_range", "safesearch"}
CRAWL4AI_PROFILES = {"static": 35, "render": 50}
JOB_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

# Cloud fallback: single-request operations only (jobs stay with the gate).
CLOUD_OPERATIONS = {"search", "scrape", "map"}
FALLBACK_OUTCOMES = {"TRANSIENT_NETWORK", "UPSTREAM_UNAVAILABLE", "UPSTREAM_ERROR"}
# A cloud call that definitely did not run is refunded; anything else stays spent.
NOT_BILLED = {
    "TRANSIENT_NETWORK",
    "TLS_REFUSED",
    "AUTH_REFUSED",
    "PAYMENT_REQUIRED",
    "RATE_LIMITED",
    "REFUSED",
    "REDIRECT_REFUSED",
}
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


def public_url(value) -> bool:
    """Mirror of the Firecrawl gate's check_url: a public http(s) page only."""
    if not isinstance(value, str) or not 0 < len(value) <= MAX_URL_LENGTH:
        return False
    if any(ord(ch) <= 32 or ord(ch) == 127 for ch in value):
        return False
    try:
        parts = urllib.parse.urlsplit(value)
        port = parts.port
    except ValueError:
        return False
    host = (parts.hostname or "").rstrip(".").lower()
    if (
        parts.scheme not in ("http", "https")
        or not host
        or parts.username
        or parts.password
        or port not in (None, 80, 443)
        or "[" in parts.netloc
    ):
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return (
            "." in host
            and not host.endswith(BLOCKED_SUFFIXES)
            and re.fullmatch(r"[a-z]{2,63}|xn--[a-z0-9-]{1,59}", host.rsplit(".", 1)[1])
            is not None
        )
    return address.version == 4 and address.is_global


def _int(payload, key, low, high, default=None):
    value = payload.get(key, default)
    if type(value) is not int or not low <= value <= high:
        raise CallError(f"{key} must be an integer {low}..{high}")
    return value


def _url(value):
    if not public_url(value):
        raise CallError("url must be a public http(s) URL on port 80 or 443")
    return value


def _clean(service, operation, payload) -> dict:
    """Rebuild the payload from an allowlist; anything else is refused."""
    allowed = {
        ("firecrawl", "search"): {"query", "limit"},
        ("firecrawl", "scrape"): {"url", "formats", "onlyMainContent"},
        ("firecrawl", "map"): {"url", "limit"},
        ("firecrawl", "crawl"): {"url", "limit"},
        ("crawl4ai", "crawl"): {"urls", "profile_id"},
    }[(service, operation)]
    extra = set(payload) - allowed
    if extra:
        raise CallError("unsupported payload keys: " + ",".join(sorted(extra)))
    if operation == "search":
        query = payload.get("query")
        if not isinstance(query, str) or not 0 < len(query.strip()) <= 400:
            raise CallError("query must be 1..400 characters")
        return {"query": query, "limit": _int(payload, "limit", 1, 10, 5)}
    if service == "crawl4ai":
        urls = payload.get("urls")
        if not isinstance(urls, list) or not 1 <= len(urls) <= 5:
            raise CallError("urls must list 1..5 URLs")
        profile = payload.get("profile_id", "static")
        if profile not in CRAWL4AI_PROFILES:
            raise CallError("profile_id must be static or render")
        return {"urls": [_url(u) for u in urls], "profile_id": profile}
    out = {"url": _url(payload.get("url"))}
    if operation == "scrape":
        if "formats" in payload:
            formats = payload["formats"]
            if (
                not isinstance(formats, list)
                or not formats
                or not set(formats) <= FORMATS
            ):
                raise CallError(
                    "formats must be a subset of " + ",".join(sorted(FORMATS))
                )
            out["formats"] = formats
        if "onlyMainContent" in payload:
            if type(payload["onlyMainContent"]) is not bool:
                raise CallError("onlyMainContent must be true or false")
            out["onlyMainContent"] = payload["onlyMainContent"]
    elif operation == "map":
        out["limit"] = _int(payload, "limit", 1, 100, 100)
    else:  # crawl
        out["limit"] = _int(payload, "limit", 1, 10, 10)
    return out


def _auth(scheme: str, credential: str) -> str:
    if not credential or "\n" in credential:
        raise CallError("credential file must hold one non-empty line")
    if scheme == "basic":
        if ":" not in credential:
            raise CallError("searxng credential must be user:password")
        return "Basic " + base64.b64encode(credential.encode()).decode()
    return "Bearer " + credential


def build(service, operation, payload, credential, origin=None):
    """Return (Request, timeout, clean payload) or raise CallError."""
    if (service, operation) not in OPERATIONS:
        raise CallError("unknown service or operation")
    if not isinstance(payload, dict):
        raise CallError("payload must be a JSON object")
    method, path, timeout = OPERATIONS[(service, operation)]
    base, scheme = ORIGINS[service]
    origin = origin or base
    if origin not in ALLOWED_ORIGINS or (
        origin == CLOUD_ORIGIN
        and (service != "firecrawl" or operation not in CLOUD_OPERATIONS)
    ):
        raise CallError("origin not allowed")
    headers = {"Accept": "application/json", "Authorization": _auth(scheme, credential)}
    data, clean = None, payload
    if service == "searxng":
        extra = set(payload) - SEARXNG_PARAMS
        if extra or not isinstance(payload.get("q"), str) or not payload["q"].strip():
            raise CallError(
                "searxng takes q and " + ",".join(sorted(SEARXNG_PARAMS - {"q"}))
            )
        query = {k: str(v) for k, v in payload.items()}
        query["format"] = "json"
        path += "?" + urllib.parse.urlencode(sorted(query.items()))
    elif operation == "status":
        if set(payload) != {"job_id"} or not JOB_ID.fullmatch(str(payload["job_id"])):
            raise CallError("status takes exactly one job_id")
        path = path.format(job_id=payload["job_id"])
    else:
        clean = _clean(service, operation, payload)
        if service == "crawl4ai":
            timeout = CRAWL4AI_PROFILES[clean["profile_id"]]
        data = json.dumps(clean, separators=(",", ":")).encode()
        if len(data) > MAX_BODY:
            raise CallError("payload over 32 KiB")
        headers["Content-Type"] = "application/json"
        if (service, operation) == ("firecrawl", "crawl"):
            headers["Idempotency-Key"] = uuid.uuid4().hex
    request = urllib.request.Request(
        origin + path, data=data, method=method, headers=headers
    )
    return request, timeout, clean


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


def cloud_credits(operation, clean) -> int:
    """Credits for a validated payload (search: 2 per 10 results), at least 1."""
    if operation == "search":
        return max(1, 2 * math.ceil(clean["limit"] / 10))
    return 1


class Budget:
    """Local free-credit guard backed by an owner-chosen JSON file.

    File: {"limit": <free credits>, "used": <n>, "exhausted": false, "calls": []}.
    The owner sets ``limit`` from the provider's current free-credit terms.
    Credits are reserved under a lock before the call, so concurrent helpers
    cannot overrun the cap, and refunded only when the call surely did not run.
    """

    def __init__(self, path):
        self.path = path

    def _locked(self, update):
        lock = self.path + ".lock"
        for _ in range(100):  # ponytail: mkdir spin lock, a real lock if contended
            try:
                os.mkdir(lock)
                break
            except FileExistsError:
                time.sleep(0.05)
        else:
            raise CallError("budget file is locked")
        try:
            with open(self.path, encoding="utf-8") as handle:
                state = json.load(handle)
            result = update(state)
            with open(self.path, "w", encoding="utf-8") as handle:
                json.dump(state, handle, indent=1)
            return result
        finally:
            os.rmdir(lock)

    def reserve(self, credits) -> bool:
        def update(state):
            if state.get("exhausted") or credits < 1:
                return False
            if state["used"] + credits > state["limit"] * (1 - BUDGET_MARGIN):
                return False
            state["used"] += credits
            return True

        return self._locked(update)

    def settle(self, operation, credits, outcome):
        def update(state):
            refund = outcome in NOT_BILLED
            if refund:
                state["used"] -= credits
            if outcome == "PAYMENT_REQUIRED":
                state["exhausted"] = True
            state.setdefault("calls", []).append(
                {
                    "at": datetime.datetime.now(datetime.UTC).isoformat(
                        timespec="seconds"
                    ),
                    "operation": operation,
                    "credits": 0 if refund else credits,
                    "outcome": outcome,
                }
            )

        self._locked(update)


def call(service, operation, payload, credential, http, *, cloud=None) -> dict:
    """Self-hosted first. ``cloud`` = (credential, opener, Budget, public)."""
    request, timeout, clean = build(service, operation, payload, credential)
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
    request, timeout, _ = build(
        service, operation, clean, cloud_credential, origin=CLOUD_ORIGIN
    )
    credits = cloud_credits(operation, clean)
    if not budget.reserve(credits):
        result["cloud"] = "SKIPPED_BUDGET"
        return result
    fallback = send(request, timeout, cloud_http)
    budget.settle(operation, credits, fallback["outcome"])
    return {
        "service": service,
        "operation": operation,
        "route": "cloud-fallback",
        "self_hosted_outcome": result["outcome"],
        **fallback,
    }
