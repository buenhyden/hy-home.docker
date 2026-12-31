"""Firecrawl machine API gate (POL-0113; built in a retired Spec task).

Traefik routes firecrawl.<domain>/v2/ here. The gate authenticates each
consumer by the SHA-256 of its own expiring bearer, admits an exact method and
path list (v2 search, scrape, map, crawl and the caller's own crawl status and
cancel), rebuilds each body from an allowlist with target TLS verification on,
``proxy`` basic and no cache, bounds sizes, rate and concurrency, and calls the
Firecrawl API without the caller's headers. A crawl POST needs an
Idempotency-Key: its receipt, request digest, state and upstream job ID go to a
dedicated PostgreSQL schema, the same key with the same body is reconciled, a
different body is refused with 409, and an unanswered POST stays
UNKNOWN_OUTCOME. Job status and cancel are allowed only to the job's owner.

Fails closed: an unreadable consumer file, an expired or revoked token or an
unreachable ledger refuses the request. Never retries. Logs carry the
diagnostic ID, consumer, operation and class only; never a token, query, URL or
page text. Errors follow web-access-error/1.

A scrape the target refused (401, 403, 429, 5xx or a challenge page) comes back
from the API as 200 success with the status in its metadata; the gate answers
it as a typed upstream_target error instead of relaying the page. After a
target 429 the host is refused for every consumer until its wait ends.
"""

from __future__ import annotations

import datetime
import hashlib
import hmac
import http.client
import http.server
import ipaddress
import json
import os
import re
import select
import socket
import sys
import threading
import time
import uuid
from urllib.parse import urlsplit

ERROR_CONTRACT = "web-access-error/1"
POLICY_VERSION = "firecrawl-gate-policy/1"

CONSUMERS_FILE = os.environ.get(
    "FIRECRAWL_GATE_CONSUMERS", "/run/secrets/firecrawl_gate_consumers"
)
UPSTREAM_HOST = os.environ.get("FIRECRAWL_GATE_UPSTREAM_HOST", "firecrawl-api")
UPSTREAM_PORT = int(os.environ.get("FIRECRAWL_GATE_UPSTREAM_PORT", "3002"))
DB_HOST = os.environ.get("FIRECRAWL_GATE_DB_HOST", "firecrawl-nuq-postgres")
DB_NAME = os.environ.get("FIRECRAWL_GATE_DB_NAME", "postgres")
DB_USER = os.environ.get("FIRECRAWL_GATE_DB_USER", "firecrawl_gate")
DB_PASSWORD_FILE = os.environ.get(
    "FIRECRAWL_GATE_DB_PASSWORD_FILE", "/run/secrets/firecrawl_gate_db_password"
)

MAX_BODY = 32768
# Relayed as bytes. Four upstream calls fit in 128 MiB; an answer on its way to a
# slow caller holds no slot and comes on top.
MAX_RESPONSE = 8 * 1024 * 1024
SMALL_JSON = 65536  # the largest reply the gate decodes (errors, crawl receipts)
MAX_URL_LENGTH = 2048
SEARCH_DEADLINE_MS = 10000  # the second search stage's server deadline (Q10)
# Seconds the gate waits for the API; search adds a margin to its own 10 s.
DEADLINES = {"search": 12, "scrape": 75, "map": 35, "crawl": 15, "status": 10}
CONSUMER_RATE = 20  # requests per CONSUMER_WINDOW seconds, every operation
CONSUMER_WINDOW = 60.0
MAX_CONSUMER_IN_FLIGHT = 2
MAX_IN_FLIGHT = 4  # one NuQ worker and one browser page behind the API
TOKEN = re.compile(r"Bearer ([A-Za-z0-9._~+/=-]{32,512})")
IDEMPOTENCY_KEY = re.compile(r"[A-Za-z0-9._:-]{8,128}")
JOB_ID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
BLOCKED_SUFFIXES = (".arpa", ".local", ".internal", ".localhost", ".home", ".lan")
OPERATIONS = {"search", "scrape", "map", "crawl"}
FORMATS = {"markdown", "html", "rawHtml", "links"}
SEARCH_UPSTREAM = {
    "SEARCH_UPSTREAM_BLOCKED": "UPSTREAM_BLOCKED",
    "SEARCH_UPSTREAM_RATE_LIMITED": "UPSTREAM_RATE_LIMITED",
    "SEARCH_UPSTREAM_UNAVAILABLE": "UPSTREAM_UNAVAILABLE",
    "SEARCH_TIMEOUT": "TRANSIENT_NETWORK",
    "SEARCH_NETWORK": "TRANSIENT_NETWORK",
}
# Firecrawl scrape error codes (v2.11.162) that describe the target, not the API.
TARGET_CODES = {
    "SCRAPE_DNS_RESOLUTION_ERROR",
    "SCRAPE_SSL_ERROR",  # target TLS verification is on (T04-1)
    "SCRAPE_SITE_ERROR",
    "SCRAPE_ALL_ENGINES_FAILED",  # also where the egress refusal of a name that
    "SCRAPE_RETRY_LIMIT",  # resolves to a private address ends up
}
# With proxy basic the API answers a refused target as 200 success and puts the
# target status in data.metadata.statusCode. A key is preceded by "{" or ","
# and page text escapes its quotes, so this cannot match inside the markdown.
STATUS_CODE = re.compile(rb'[{,]\s*"statusCode"\s*:\s*([0-9]{3})\s*[,}]')
# The page's final URL (data.metadata.url), after redirects.
FINAL_URL = re.compile(rb'[{,]\s*"url"\s*:\s*"([^"\\]{1,2048})"')
CHALLENGE_MARKERS = (
    (
        "cloudflare",
        (
            b"cf-chl-",
            b"challenge-platform",
            b"just a moment...",
            b"attention required! | cloudflare",
        ),
    ),
    ("recaptcha", (b"g-recaptcha", b"www.google.com/recaptcha")),
    ("hcaptcha", (b"h-captcha", b"hcaptcha.com")),
)
SHORT_PAGE = (
    4096  # a challenge page is short; a long page that names a marker is content
)
TARGET_RETRY_AFTER = 60  # the API does not pass the target's Retry-After on
SCRAPE_KEYS = {
    "formats", "onlyMainContent", "includeTags", "excludeTags", "waitFor",
    "timeout", "mobile", "blockAds", "proxy", "skipTlsVerification",
    "maxAge", "storeInCache",
}  # fmt: skip
SEARCH_KEYS = {"query", "limit", "lang", "country", "tbs", "timeout"}
MAP_KEYS = {
    "url", "limit", "search", "includeSubdomains", "ignoreQueryParameters",
    "sitemap", "timeout",
}  # fmt: skip
CRAWL_KEYS = {
    "url", "limit", "maxDiscoveryDepth", "includePaths", "excludePaths",
    "allowSubdomains", "crawlEntireDomain", "ignoreQueryParameters",
    "sitemap", "deduplicateSimilarURLs", "allowExternalLinks",
    "ignoreRobotsTxt", "scrapeOptions",
}  # fmt: skip

_state_lock = threading.Lock()
_consumer_calls: dict[str, list[float]] = {}
_in_flight: dict[str, int] = {}
_host_not_before: dict[str, float] = {}  # target host -> wall time, every consumer
_consumers_cache: tuple[tuple | None, list | None] = (None, None)
LEDGER = None  # created on first use; tests replace it


class GateError(Exception):
    def __init__(self, http_status, origin, failure, stage="gate", **extra):
        super().__init__(failure)
        self.http_status = http_status
        self.body = {
            "error_origin": origin,
            "failure_class": failure,
            "stage": stage,
            **extra,
        }


class ClientClosed(Exception):
    """The client hung up before the response was written."""

    def __init__(self, status):
        super().__init__(status)
        self.status = status


class LedgerError(Exception):
    pass


def refuse(detail, status=400):
    return GateError(status, "local_policy", "POLICY_DENIED", detail=detail)


# --- consumers -------------------------------------------------------------


def _expiry(value):
    try:
        moment = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except TypeError, ValueError:
        return None
    return moment.replace(tzinfo=datetime.UTC).timestamp()


def _valid_consumer(item):
    return (
        isinstance(item, dict)
        and isinstance(item.get("id"), str)
        and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", item["id"]) is not None
        and re.fullmatch(r"[0-9a-f]{64}", str(item.get("token_sha256", ""))) is not None
        and item.get("status") in ("active", "revoked")
        and _expiry(item.get("expires_at")) is not None
        and isinstance(item.get("operations"), list)
        and set(item["operations"]) <= OPERATIONS
    )


def load_consumers(path=None):
    """Return the consumer list, reloaded when the file changes; None if invalid."""
    global _consumers_cache
    path = path or CONSUMERS_FILE
    try:
        info = os.stat(path)
    except OSError:
        return None
    key = (path, info.st_ino, info.st_size, info.st_mtime_ns)
    with _state_lock:
        if key == _consumers_cache[0]:
            return _consumers_cache[1]
    consumers = None
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        items = data["consumers"] if data.get("version") == 1 else None
        if isinstance(items, list) and all(_valid_consumer(c) for c in items):
            consumers = items
    except OSError, ValueError, KeyError, TypeError, AttributeError:
        consumers = None
    with _state_lock:
        _consumers_cache = (key, consumers)
    return consumers


def authenticate(header, consumers):
    if consumers is None:
        raise GateError(503, "local_policy", "SERVICE_UNAVAILABLE")
    match = TOKEN.fullmatch(header or "")
    if not match:
        raise GateError(401, "ingress_auth", "AUTH_REQUIRED", "ingress")
    digest = hashlib.sha256(match.group(1).encode()).hexdigest()
    found = None
    for consumer in consumers:  # compare every entry; no early exit on match
        if hmac.compare_digest(digest, consumer["token_sha256"]):
            found = consumer
    if (
        found is None
        or found["status"] != "active"
        or _expiry(found["expires_at"]) <= time.time()
    ):
        raise GateError(401, "ingress_auth", "AUTH_REQUIRED", "ingress")
    return found


# --- request policy ----------------------------------------------------------


def check_url(value):
    """Refuse what can never be a public page; the egress gateway decides the rest."""
    if not isinstance(value, str) or not 0 < len(value) <= MAX_URL_LENGTH:
        return False
    if any(ord(ch) <= 32 or ord(ch) == 127 for ch in value):
        return False
    try:
        parts = urlsplit(value)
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
    # A browser reads a backslash as "/" and maps other characters, so it could go to
    # another host than the one checked here: only a plain ASCII name goes on.
    try:
        host = host.encode("idna").decode("ascii").lower()
    except UnicodeError:
        return False
    if re.fullmatch(r"[a-z0-9._-]+", host) is None:
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        # A name: the last label must be an alphabetic TLD (or IDN), since
        # browsers also read 127.1 or 0x7f.0.0.1 as IPv4.
        return (
            "." in host
            and not host.endswith(BLOCKED_SUFFIXES)
            and re.fullmatch(r"[a-z]{2,63}|xn--[a-z0-9-]{1,59}", host.rsplit(".", 1)[1])
            is not None
        )
    return address.version == 4 and address.is_global


# firecrawl-py sends these on every request. Each normalizer rebuilds the
# upstream body from its own keys, so ignoring them here drops them; any other
# unknown field is still refused (owner decision 2026-12-17).
SDK_DROPPED_KEYS = frozenset({"fastMode", "origin", "removeBase64Images"})


def _only(body, keys):
    if not isinstance(body, dict):
        raise refuse("body must be an object")
    extra = set(body) - keys - SDK_DROPPED_KEYS
    if extra:
        raise refuse("unsupported fields: " + ",".join(sorted(extra)))


def _int(body, key, low, high):
    value = body[key]
    if type(value) is not int or not low <= value <= high:
        raise refuse(f"{key} must be an integer from {low} to {high}")
    return value


def _bool(body, key, allowed=(True, False)):
    value = body[key]
    if type(value) is not bool or value not in allowed:
        raise refuse(f"{key} is not allowed")
    return value


def _strings(body, key, count, length):
    value = body[key]
    if (
        not isinstance(value, list)
        or len(value) > count
        or not all(isinstance(v, str) and 0 < len(v) <= length for v in value)
    ):
        raise refuse(f"{key} must be at most {count} short strings")
    return value


def _choice(body, key, allowed):
    if body[key] not in allowed:
        raise refuse(f"{key} is not allowed")
    return body[key]


def _url(body):
    if "url" not in body or not check_url(body["url"]):
        raise refuse("url must be a public http(s) URL on port 80 or 443")
    return body["url"]


def scrape_options(body):
    """Rebuild scrape options: TLS verified, proxy basic, no cache (T04-1, T04-6)."""
    _only(body, SCRAPE_KEYS)
    out = {}
    if "formats" in body:
        formats = _strings(body, "formats", 4, 16)
        if not set(formats) <= FORMATS:
            raise refuse("formats are limited to " + ",".join(sorted(FORMATS)))
        out["formats"] = formats
    for key in ("onlyMainContent", "mobile", "blockAds"):
        if key in body:
            out[key] = _bool(body, key)
    for key in ("includeTags", "excludeTags"):
        if key in body:
            out[key] = _strings(body, key, 20, 100)
    if "waitFor" in body:
        out["waitFor"] = _int(body, "waitFor", 0, 10000)
    if "timeout" in body:
        out["timeout"] = _int(body, "timeout", 1000, 60000)
    if "skipTlsVerification" in body:
        # firecrawl-py sends true by default; the value is checked as a boolean
        # and then always replaced by false below, so TLS is never skipped
        # (owner decision A of 2026-12-17).
        _bool(body, "skipTlsVerification")
    if "proxy" in body:
        _choice(body, "proxy", ("auto", "basic"))
    if "maxAge" in body:
        _int(body, "maxAge", 0, 2**31)
    if "storeInCache" in body:
        _bool(body, "storeInCache")
    # Self-hosted Firecrawl has no index cache, so no answer is served from one.
    out.update(proxy="basic", storeInCache=False, maxAge=0, skipTlsVerification=False)
    return out


def normalize_search(body):
    _only(body, SEARCH_KEYS)
    query = body.get("query")
    if not isinstance(query, str) or not 0 < len(query) <= 500:
        raise refuse("query must be 1 to 500 characters")
    out = {"query": query}
    if "limit" in body:
        out["limit"] = _int(body, "limit", 1, 10)
    for key, pattern in (
        ("lang", r"[a-z]{2}"),
        ("country", r"[a-z]{2}"),
        ("tbs", r"qdr:[hdwmy]"),
    ):
        if key in body:
            if not isinstance(body[key], str) or not re.fullmatch(pattern, body[key]):
                raise refuse(f"{key} is not allowed")
            out[key] = body[key]
    if "timeout" in body:
        _int(body, "timeout", 1, 600000)
    out["timeout"] = SEARCH_DEADLINE_MS
    return out


def normalize_scrape(body):
    if not isinstance(body, dict):
        raise refuse("body must be an object")
    rest = dict(body)
    url = _url(rest)
    del rest["url"]
    return {"url": url, **scrape_options(rest)}


def normalize_map(body):
    _only(body, MAP_KEYS)
    out = {"url": _url(body)}
    if "limit" in body:
        out["limit"] = _int(body, "limit", 1, 200)
    if "search" in body:
        if not isinstance(body["search"], str) or len(body["search"]) > 200:
            raise refuse("search must be a short string")
        out["search"] = body["search"]
    for key in ("includeSubdomains", "ignoreQueryParameters"):
        if key in body:
            out[key] = _bool(body, key)
    if "sitemap" in body:
        out["sitemap"] = _choice(body, "sitemap", ("include", "skip", "only"))
    if "timeout" in body:
        out["timeout"] = _int(body, "timeout", 1000, 30000)
    return out


def normalize_crawl(body):
    _only(body, CRAWL_KEYS)
    out = {"url": _url(body), "limit": 10}
    if "limit" in body:
        out["limit"] = _int(body, "limit", 1, 50)
    if "maxDiscoveryDepth" in body:
        out["maxDiscoveryDepth"] = _int(body, "maxDiscoveryDepth", 0, 3)
    for key in ("includePaths", "excludePaths"):
        if key in body:
            out[key] = _strings(body, key, 20, 200)
    for key in (
        "allowSubdomains",
        "crawlEntireDomain",
        "ignoreQueryParameters",
        "deduplicateSimilarURLs",
    ):
        if key in body:
            out[key] = _bool(body, key)
    for key in ("allowExternalLinks", "ignoreRobotsTxt"):
        if key in body:
            _bool(body, key, (False,))
    out.update(allowExternalLinks=False, ignoreRobotsTxt=False)
    if "sitemap" in body:
        out["sitemap"] = _choice(body, "sitemap", ("include", "skip"))
    out["scrapeOptions"] = scrape_options(body.get("scrapeOptions", {}))
    return out


NORMALIZERS = {
    "search": normalize_search,
    "scrape": normalize_scrape,
    "map": normalize_map,
    "crawl": normalize_crawl,
}


def route(method, target):
    """Return (operation, upstream path, job ID or None) for an admitted target."""
    path, _, query = target.partition("?")
    simple = {f"/v2/{name}": name for name in OPERATIONS}
    if path in simple:
        if method != "POST":
            raise GateError(405, "local_policy", "POLICY_DENIED")
        if query:
            raise refuse("query parameters are not accepted")
        return simple[path], path, None
    match = re.fullmatch(f"/v2/crawl/({JOB_ID})", path)
    if match is None:
        raise GateError(404, "local_policy", "POLICY_DENIED")
    if method not in ("GET", "DELETE"):
        raise GateError(405, "local_policy", "POLICY_DENIED")
    upstream = path
    if query:
        if method != "GET" or not re.fullmatch(r"skip=[0-9]{1,6}", query):
            raise refuse("only skip is accepted")
        upstream = f"{path}?{query}"
    return ("status" if method == "GET" else "cancel"), upstream, match.group(1)


# --- limits ---------------------------------------------------------------


def charge(consumer_id):
    """Count the request against the consumer's rate, then hold an in-flight slot."""
    now = time.monotonic()
    with _state_lock:
        calls = [
            t for t in _consumer_calls.get(consumer_id, []) if now - t < CONSUMER_WINDOW
        ]
        _consumer_calls[consumer_id] = calls
        if len(calls) >= CONSUMER_RATE:
            wait = max(1, int(CONSUMER_WINDOW - (now - calls[0])) + 1)
            raise GateError(429, "local_policy", "DEFERRED", retry_after_seconds=wait)
        calls.append(now)
        mine = _in_flight.get(consumer_id, 0)
        if mine >= MAX_CONSUMER_IN_FLIGHT or sum(_in_flight.values()) >= MAX_IN_FLIGHT:
            raise GateError(429, "local_policy", "DEFERRED", retry_after_seconds=5)
        _in_flight[consumer_id] = mine + 1


def release(consumer_id):
    with _state_lock:
        _in_flight[consumer_id] -= 1


# --- ledger ---------------------------------------------------------------


class PgLedger:
    """Receipts and job ownership in the firecrawl_gate schema (gate-ledger.sql)."""

    def _run(self, sql, **params):
        try:
            import pg8000.native

            with open(DB_PASSWORD_FILE, encoding="utf-8") as handle:
                password = handle.read().strip()
            # ponytail: one connection per call; pool if the request rate grows.
            connection = pg8000.native.Connection(
                DB_USER, host=DB_HOST, database=DB_NAME, password=password, timeout=5
            )
        except Exception:
            raise LedgerError("connect") from None
        try:
            return connection.run(sql, **params)
        except Exception:
            raise LedgerError("query") from None
        finally:
            try:
                connection.close()
            except Exception:  # a failed close leaves nothing to undo
                pass

    def claim(self, consumer, key, digest):
        inserted = self._run(
            "INSERT INTO firecrawl_gate.receipts (consumer_id, idem_key, request_sha256, state)"
            " VALUES (:c, :k, :d, 'ACCEPTED') ON CONFLICT DO NOTHING RETURNING 1",
            c=consumer,
            k=key,
            d=digest,
        )
        if inserted:
            return "new", None
        rows = self._run(
            "SELECT request_sha256, state, upstream_job_id FROM firecrawl_gate.receipts"
            " WHERE consumer_id = :c AND idem_key = :k",
            c=consumer,
            k=key,
        )
        if not rows:
            raise LedgerError("vanished")
        stored, state, job_id = rows[0]
        outcome = "replay" if hmac.compare_digest(stored, digest) else "conflict"
        return outcome, {"state": state, "job_id": job_id}

    def release(self, consumer, key):
        self._run(
            "DELETE FROM firecrawl_gate.receipts"
            " WHERE consumer_id = :c AND idem_key = :k AND state = 'ACCEPTED'",
            c=consumer,
            k=key,
        )

    def record(self, consumer, key, state, job_id=None):
        self._run(
            "UPDATE firecrawl_gate.receipts SET state = :s, upstream_job_id = :j,"
            " updated_at = now() WHERE consumer_id = :c AND idem_key = :k",
            s=state,
            j=job_id,
            c=consumer,
            k=key,
        )
        if job_id:
            self._run(
                "INSERT INTO firecrawl_gate.jobs (upstream_job_id, consumer_id)"
                " VALUES (:j, :c) ON CONFLICT DO NOTHING",
                j=job_id,
                c=consumer,
            )

    def owner(self, job_id):
        rows = self._run(
            "SELECT consumer_id FROM firecrawl_gate.jobs WHERE upstream_job_id = :j",
            j=job_id,
        )
        return rows[0][0] if rows else None


def ledger():
    global LEDGER
    if LEDGER is None:
        LEDGER = PgLedger()
    return LEDGER


# --- upstream -------------------------------------------------------------


def call_upstream(method, path, payload, seconds):
    """Return (status, raw body, Retry-After). Never resends."""
    data = json.dumps(payload).encode() if payload is not None else None
    connection = http.client.HTTPConnection(
        UPSTREAM_HOST, UPSTREAM_PORT, timeout=seconds
    )
    try:
        try:
            connection.connect()
        except OSError:
            raise GateError(
                502, "network", "TRANSIENT_NETWORK", "crawler", sent=False
            ) from None
        try:
            headers = {"Content-Type": "application/json"} if data is not None else {}
            connection.request(method, path, data, headers)
            response = connection.getresponse()
            raw = response.read(MAX_RESPONSE + 1)
        except OSError:
            raise GateError(504, "network", "UNKNOWN_OUTCOME", "crawler") from None
    finally:
        connection.close()
    if len(raw) > MAX_RESPONSE:
        raise GateError(
            502, "network", "UNCLASSIFIED", "crawler", upstream_status=response.status
        )
    return response.status, raw, response.getheader("Retry-After")


def _small_json(raw):
    """Parse a small reply only: success bodies are relayed as bytes, so the
    gate holds at most MAX_RESPONSE per request, never a decoded copy of it."""
    if len(raw) > SMALL_JSON:
        return None
    try:
        parsed = json.loads(raw)
    except ValueError, RecursionError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _relay(operation, status, raw, retry_after):
    """Return a success body as bytes, without the API's internal origin."""
    if not 200 <= status < 300 or not raw.lstrip().startswith(b"{"):
        raise upstream_error(operation, status, raw, retry_after)
    return raw.replace(f"http://{UPSTREAM_HOST}:{UPSTREAM_PORT}".encode(), b"")


def _iso(epoch):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


def _target_host(body):
    return (urlsplit(body.get("url") or "").hostname or "").rstrip(".").lower()


def check_host(host):
    """Refuse a host that answered 429, for every consumer, until it may be asked again."""
    now = time.time()
    with _state_lock:
        for name in [h for h, t in _host_not_before.items() if t <= now]:
            del _host_not_before[name]  # expired waits do not accumulate
        until = _host_not_before.get(host)
    if until:
        raise GateError(
            429,
            "upstream_target",
            "UPSTREAM_RATE_LIMITED",
            "gate",
            retry_after_seconds=max(1, int(until - now)),
            retry_not_before=_iso(until),
        )


def _final_host(raw):
    """The one host the reply's final URL names, or None when absent or ambiguous."""
    hosts = {
        (urlsplit(match.decode("ascii", "replace")).hostname or "").rstrip(".").lower()
        for match in FINAL_URL.findall(raw)
    }
    return hosts.pop() if len(hosts) == 1 and "" not in hosts else None


def target_error(raw):
    """Type a scrape the target refused, so it is never relayed as page content."""
    match = STATUS_CODE.search(raw)
    status = int(match.group(1)) if match else None
    head = raw[:65536].lower()
    if status in (403, 429, 503) or len(raw) < SHORT_PAGE:
        for kind, markers in CHALLENGE_MARKERS:
            if any(marker in head for marker in markers):
                extra = {"upstream_status": status} if status else {}
                return GateError(
                    502,
                    "upstream_target",
                    "CHALLENGE_REQUIRED",
                    "target",
                    challenge_type=kind,
                    **extra,
                )
    if status == 429:
        until = time.time() + TARGET_RETRY_AFTER
        # Hold the host that answered 429, not the one asked for: a redirect
        # must not let one consumer hold another site for everyone.
        host = _final_host(raw)
        if host:
            with _state_lock:
                _host_not_before[host] = max(_host_not_before.get(host, 0), until)
        return GateError(
            429,
            "upstream_target",
            "UPSTREAM_RATE_LIMITED",
            "target",
            upstream_status=status,
            retry_after_seconds=TARGET_RETRY_AFTER,
            retry_not_before=_iso(until),
        )
    failure = {401: "AUTH_REQUIRED", 403: "UPSTREAM_BLOCKED"}.get(status)
    if failure is None and status is not None and status >= 500:
        failure = "UPSTREAM_UNAVAILABLE"
    if failure:
        return GateError(
            502, "upstream_target", failure, "target", upstream_status=status
        )
    return None


def upstream_error(operation, status, raw, retry_after):
    parsed = _small_json(raw)
    code = parsed.get("code") if parsed else None
    extra = {"upstream_status": status}
    if isinstance(code, str) and re.fullmatch(r"[A-Za-z_]{3,64}", code):
        extra["upstream_code"] = code
    if code == "SCRAPE_TIMEOUT":
        return GateError(504, "network", "TRANSIENT_NETWORK", "crawler", **extra)
    if code == "unsafe_domain_blocked":
        return GateError(403, "local_policy", "POLICY_DENIED", "crawler", **extra)
    if code in TARGET_CODES:
        return GateError(
            502, "upstream_target", "UPSTREAM_UNAVAILABLE", "target", **extra
        )
    if operation == "search" and code in SEARCH_UPSTREAM:
        failure = SEARCH_UPSTREAM[code]
        if retry_after and re.fullmatch(r"[0-9]{1,6}", retry_after):
            extra["retry_after_seconds"] = int(retry_after)
        http_status = 504 if status == 504 else 502
        return GateError(http_status, "upstream_engine", failure, "engine", **extra)
    if status == 404:
        return GateError(404, "local_policy", "POLICY_DENIED", "crawler", **extra)
    if status == 429:
        return GateError(503, "local_policy", "SERVICE_UNAVAILABLE", "crawler", **extra)
    if status in (400, 422):
        return GateError(502, "local_policy", "POLICY_DENIED", "crawler", **extra)
    return GateError(502, "network", "UPSTREAM_UNAVAILABLE", "crawler", **extra)


def submit_crawl(consumer_id, key, body):
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    store = ledger()
    outcome, row = store.claim(consumer_id, key, digest)
    if outcome == "conflict":
        raise refuse("the Idempotency-Key was used with a different body", 409)
    if outcome == "replay":
        if row["state"] == "SUBMITTED" and row["job_id"]:
            job = row["job_id"]
            return {
                "success": True,
                "id": job,
                "url": f"/v2/crawl/{job}",
                "replayed": True,
            }
        error = refuse("this Idempotency-Key has no submitted job", 409)
        error.body["receipt_state"] = row["state"]
        raise error
    try:
        status, raw, retry_after = call_upstream(
            "POST", "/v2/crawl", body, DEADLINES["crawl"]
        )
    except GateError as error:
        if error.body.pop("sent", True) is False:
            store.release(consumer_id, key)  # nothing was sent: the key may be reused
        else:
            store.record(consumer_id, key, "UNKNOWN_OUTCOME")
        raise
    parsed = _small_json(raw)
    job = parsed.get("id") if parsed else None
    if 200 <= status < 300 and isinstance(job, str) and re.fullmatch(JOB_ID, job):
        store.record(consumer_id, key, "SUBMITTED", job)
        return {**parsed, "url": f"/v2/crawl/{job}"}
    store.record(consumer_id, key, "REJECTED")
    raise upstream_error("crawl", status, raw, retry_after)


def serve(operation, consumer, upstream_path, job_id, raw, key):
    consumer_id = consumer["id"]
    needed = "crawl" if operation in ("status", "cancel") else operation
    if needed not in consumer["operations"]:
        raise GateError(
            403, "local_policy", "POLICY_DENIED", detail="operation not allowed"
        )
    if job_id is not None:
        owner = ledger().owner(job_id)
        if owner is None:
            raise GateError(404, "local_policy", "POLICY_DENIED")
        if owner != consumer_id:
            raise GateError(
                403, "local_policy", "POLICY_DENIED", detail="job of another consumer"
            )
        method = "GET" if operation == "status" else "DELETE"
        status, raw, retry_after = call_upstream(
            method, upstream_path, None, DEADLINES["status"]
        )
        return _relay(operation, status, raw, retry_after)
    try:
        body = json.loads(raw)
    except ValueError, RecursionError:
        raise refuse("body is not JSON") from None
    body = NORMALIZERS[operation](body)
    host = _target_host(body)
    if host:
        check_host(host)
    if operation == "crawl":
        if key is None or not IDEMPOTENCY_KEY.fullmatch(key):
            raise refuse("a crawl needs an Idempotency-Key of 8 to 128 safe characters")
        return submit_crawl(consumer_id, key, body)
    status, raw, retry_after = call_upstream(
        "POST", upstream_path, body, DEADLINES[operation]
    )
    result = _relay(operation, status, raw, retry_after)
    if operation == "scrape":
        error = target_error(result)
        if error:
            raise error
    return result


def read_body(headers, stream):
    if headers.get("Transfer-Encoding"):
        raise GateError(411, "local_policy", "POLICY_DENIED")
    if not (headers.get("Content-Type") or "").startswith("application/json"):
        raise GateError(415, "local_policy", "POLICY_DENIED")
    length = headers.get("Content-Length", "")
    if not re.fullmatch(r"[0-9]{1,6}", length) or int(length) > MAX_BODY:
        raise GateError(413, "local_policy", "POLICY_DENIED")
    return stream.read(int(length))


def _peer_gone(sock):
    """True when the client already closed its side; a clean close still accepts one write."""
    if sock is None:
        return False
    try:
        readable, _, _ = select.select([sock], [], [], 0)
        return bool(readable) and sock.recv(1, socket.MSG_PEEK) == b""
    except OSError, ValueError:
        return True


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "firecrawl-gate"
    sys_version = ""

    def log_message(
        self, format, *args
    ):  # the default line would print the path and peer
        pass

    def _send(self, status, body, diagnostic_id, retry_after=None):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Diagnostic-Id", diagnostic_id)
        if retry_after:
            self.send_header("Retry-After", str(retry_after))
        try:
            if _peer_gone(getattr(self, "connection", None)):
                raise BrokenPipeError(32, "client closed before the response")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except BrokenPipeError, ConnectionResetError:
            raise ClientClosed(status) from None

    def _closed(self, diagnostic_id, consumer_id, operation, ready_status):
        # One outcome line instead of a traceback, so the caller's request id still matches.
        elapsed = int((time.monotonic() - self._started) * 1000)
        print(
            f"{diagnostic_id} consumer={consumer_id} op={operation} status=499 "
            f"class=CLIENT_CLOSED ready_status={ready_status} elapsed_ms={elapsed}",
            file=sys.stderr,
            flush=True,
        )

    def _fail(self, error, diagnostic_id, consumer_id, operation):
        body = {
            "contract": ERROR_CONTRACT,
            "operation": operation,
            "http_status": error.http_status,
            "attempt_count": 1,
            "profile_version": POLICY_VERSION,
            "diagnostic_id": diagnostic_id,
            **error.body,
        }
        try:
            self._send(
                error.http_status,
                body,
                diagnostic_id,
                error.body.get("retry_after_seconds"),
            )
        except ClientClosed:
            self._closed(diagnostic_id, consumer_id, operation, error.http_status)
            return
        print(
            f"{diagnostic_id} consumer={consumer_id} op={operation} status={error.http_status} "
            f"origin={error.body['error_origin']} class={error.body['failure_class']}",
            file=sys.stderr,
            flush=True,
        )

    def _handle(self):
        diagnostic_id = uuid.uuid4().hex
        consumer_id = operation = "-"
        self._started = time.monotonic()
        try:
            consumer = authenticate(self.headers.get("Authorization"), load_consumers())
            consumer_id = consumer["id"]
            # The raw target: the handler folds a leading "//" into self.path.
            target = (
                self.requestline.split(" ")[1]
                if self.requestline.count(" ") == 2
                else ""
            )
            operation, upstream_path, job_id = route(self.command, target)
            raw = read_body(self.headers, self.rfile) if self.command == "POST" else b""
            key = self.headers.get("Idempotency-Key")
            charge(consumer_id)
            # Free the slot before the answer leaves: the caller may call again at once.
            try:
                result = serve(operation, consumer, upstream_path, job_id, raw, key)
            finally:
                release(consumer_id)
            self._send(200, result, diagnostic_id)
            print(
                f"{diagnostic_id} consumer={consumer_id} op={operation} status=200",
                file=sys.stderr,
                flush=True,
            )
        except ClientClosed as gone:
            self._closed(diagnostic_id, consumer_id, operation, gone.status)
        except LedgerError:
            error = GateError(
                503, "local_policy", "SERVICE_UNAVAILABLE", detail="ledger"
            )
            self._fail(error, diagnostic_id, consumer_id, operation)
        except GateError as error:
            self._fail(error, diagnostic_id, consumer_id, operation)
        except Exception as error:  # never drop a request unanswered
            failure = GateError(500, "local_policy", "UNCLASSIFIED")
            self._fail(failure, diagnostic_id, consumer_id, operation)
            # The type only: the message could echo request content.
            print(
                f"{diagnostic_id} error={type(error).__name__}",
                file=sys.stderr,
                flush=True,
            )

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = _handle


def main(argv):
    address = argv[1] if len(argv) > 1 else "0.0.0.0"
    server = http.server.ThreadingHTTPServer((address, 8080), Handler)
    server.daemon_threads = True
    server.serve_forever()


if __name__ == "__main__":
    main(sys.argv)
