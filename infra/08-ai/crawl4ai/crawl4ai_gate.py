"""Crawl4AI machine API gate (user decision Q07).

Traefik routes only ``POST /crawl`` on crawl4ai.<domain> here. The gate
authenticates each consumer by the SHA-256 of its own bearer token, accepts a
fixed request shape (``urls`` and a server-owned ``profile_id``), calls
Crawl4AI with the upstream token it alone holds, never retries, and returns
each URL's outcome classified by the web-access error contract
(``infra/09-platform-ops/service-integration/web-access-error.schema.json``).

Fails closed: an unreadable consumer file or upstream token refuses every
request. Logs carry the diagnostic ID, consumer ID and classes only; never a
token, URL or page text. Standard library only.
"""

from __future__ import annotations

import email.utils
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
RESULT_CONTRACT = "crawl4ai-gate-result/1"
PROFILE_VERSION = "crawl4ai-gate-profiles/1"

CONSUMERS_FILE = os.environ.get(
    "CRAWL4AI_GATE_CONSUMERS", "/run/secrets/crawl4ai_allowed_consumers"
)
UPSTREAM_TOKEN_FILE = os.environ.get(
    "CRAWL4AI_GATE_UPSTREAM_TOKEN", "/run/secrets/crawl4ai_api_token"
)
UPSTREAM_HOST = os.environ.get("CRAWL4AI_GATE_UPSTREAM_HOST", "crawl4ai")
UPSTREAM_PORT = int(os.environ.get("CRAWL4AI_GATE_UPSTREAM_PORT", "11235"))

MAX_BODY = 65536
MAX_URLS = 5
MAX_URL_LENGTH = 2048
MAX_RESPONSE = 8 * 1024 * 1024
HOST_WAIT_SECONDS = 5.0
# Each crawl may hold a Chromium page: bound them across all consumers, and
# bound each consumer's request rate (Traefik keeps the one shared limiter).
# Charged per URL (page): a full request (MAX_URLS) always fits one consumer,
# and no consumer can hold more than half of the global pages.
MAX_PAGES_IN_FLIGHT = 10
MAX_CONSUMER_PAGES = 5
CONSUMER_RATE = 30  # pages per CONSUMER_WINDOW seconds
CONSUMER_WINDOW = 60.0
DEFAULT_RETRY_AFTER = 60
MAX_RETRY_AFTER = 3600
TOKEN = re.compile(r"Bearer ([A-Za-z0-9._~+/=-]{16,512})")
BLOCKED_SUFFIXES = (".arpa", ".local", ".internal", ".localhost", ".home", ".lan")

# Server-owned profiles; a caller names one and never sends config. Fields are
# a subset of the 0.9.6 UNTRUSTED allowlist. No cookies, headers, sessions,
# proxies, hooks, JS or stealth: none is approved yet.
# Profiles send no browser_config. That does not reach the always-on default
# browser: in 0.9.6 /crawl builds BrowserConfig() defaults, while that browser
# carries config.yml's text_mode and extra_args, and an untrusted request may
# not send extra_args. So a request after 300 s idle cold-starts a browser
# (38-71 s at 07:00 KST on HOME); the static deadline
# stays 30 s because a longer one would not cover that.
# Page JavaScript runs in both profiles, as on Hermes' path; they differ
# only in wait and timeout. The egress gateway, not a JS switch, bounds what
# page code can reach. A JS-disabled profile needs a pre-warmed browser for
# its signature first.
PROFILES = {
    "static": {
        "deadline_seconds": 30,
        "crawler": {
            "cache_mode": "bypass",
            "page_timeout": 20000,
            "wait_until": "domcontentloaded",
        },
    },
    "render": {
        "deadline_seconds": 45,
        "crawler": {
            "cache_mode": "bypass",
            "page_timeout": 30000,
            "wait_until": "load",
        },
    },
}

CHALLENGE_MARKERS = (
    (
        "cloudflare",
        (
            "cf-chl-",
            "challenge-platform",
            "<title>just a moment...</title>",
            "attention required! | cloudflare",
        ),
    ),
    ("recaptcha", ("g-recaptcha", "www.google.com/recaptcha")),
    ("hcaptcha", ("h-captcha", "hcaptcha.com")),
)

_state_lock = threading.Lock()
_host_locks: dict[str, list] = {}  # host -> [lock, users]; evicted at zero users
_host_not_before: dict[str, float] = {}
_pages_in_flight: dict[str, int] = {}
_consumer_calls: dict[str, list[float]] = {}
_consumers_cache: tuple[tuple | None, list | None] = (None, None)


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


def load_consumers(path=CONSUMERS_FILE):
    """Return the consumer list, reloaded when the file changes; None if invalid."""
    global _consumers_cache
    # Keyed on the inode too: a file bind mount pins the inode, so an edit must
    # be made in place, and a replaced file is only seen after a recreate.
    try:
        info = os.stat(path)
    except OSError:
        return None
    mtime = (info.st_ino, info.st_size, info.st_mtime_ns)
    with _state_lock:
        if mtime == _consumers_cache[0]:
            return _consumers_cache[1]
    consumers = None
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        items = data["consumers"] if data.get("version") == 1 else None
        if isinstance(items, list) and all(
            isinstance(c, dict)
            and isinstance(c.get("id"), str)
            and re.fullmatch(r"[0-9a-f]{64}", str(c.get("token_sha256", "")))
            and c.get("status") in ("active", "revoked")
            and isinstance(c.get("operations"), list)
            and isinstance(c.get("profiles"), list)
            for c in items
        ):
            consumers = items
    except OSError, ValueError, KeyError, TypeError, AttributeError:
        consumers = None
    with _state_lock:
        _consumers_cache = (mtime, consumers)
    return consumers


def authenticate(header, consumers):
    if consumers is None:
        raise GateError(503, "local_policy", "SERVICE_UNAVAILABLE", "gate")
    match = TOKEN.fullmatch(header or "")
    if not match:
        raise GateError(401, "ingress_auth", "AUTH_REQUIRED", "ingress")
    digest = hashlib.sha256(match.group(1).encode()).hexdigest()
    found = None
    for consumer in consumers:  # compare every entry; no early exit on match
        if hmac.compare_digest(digest, consumer["token_sha256"]):
            found = consumer
    if found is None or found["status"] != "active":
        raise GateError(401, "ingress_auth", "AUTH_REQUIRED", "ingress")
    return found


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
    ):
        return False
    if port not in (None, 80, 443) or "[" in parts.netloc:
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
        # A name, not a literal: browsers also read 127.1 or 0x7f.0.0.1 as
        # IPv4, so the last label must be an alphabetic TLD (or IDN xn--).
        return (
            "." in host
            and not host.endswith(BLOCKED_SUFFIXES)
            and re.fullmatch(r"[a-z]{2,63}|xn--[a-z0-9-]{1,59}", host.rsplit(".", 1)[1])
            is not None
        )
    return address.version == 4 and address.is_global


def parse_request(raw, consumer):
    try:
        body = json.loads(raw)
    except ValueError, RecursionError:
        raise GateError(
            400, "local_policy", "POLICY_DENIED", "gate", detail="body is not JSON"
        ) from None
    if not isinstance(body, dict) or not set(body) <= {"urls", "profile_id"}:
        raise GateError(
            400,
            "local_policy",
            "POLICY_DENIED",
            "gate",
            detail="only urls and profile_id are accepted",
        )
    urls = body.get("urls")
    if (
        not isinstance(urls, list)
        or not 0 < len(urls) <= MAX_URLS
        or len(set(map(str, urls))) != len(urls)
    ):
        raise GateError(
            400,
            "local_policy",
            "POLICY_DENIED",
            "gate",
            detail=f"urls must be 1 to {MAX_URLS} distinct URLs",
        )
    if not all(check_url(url) for url in urls):
        raise GateError(
            400,
            "local_policy",
            "POLICY_DENIED",
            "gate",
            detail="each URL must be a public http(s) URL on port 80 or 443",
        )
    profile_id = body.get("profile_id", "static")
    if (
        not isinstance(profile_id, str)
        or profile_id not in PROFILES
        or profile_id not in consumer["profiles"]
    ):
        raise GateError(
            403, "local_policy", "POLICY_DENIED", "gate", detail="profile not allowed"
        )
    return urls, profile_id


def parse_retry_after(value, now=None):
    """Seconds to wait from a Retry-After of seconds or an HTTP date, bounded."""
    now = time.time() if now is None else now
    seconds = None
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,9}", value.strip()):
        seconds = int(value.strip())
    elif isinstance(value, str) and value.strip():
        try:
            seconds = int(email.utils.parsedate_to_datetime(value).timestamp() - now)
        except TypeError, ValueError, OverflowError:
            seconds = None
    if seconds is None or seconds < 1:
        seconds = DEFAULT_RETRY_AFTER
    return min(seconds, MAX_RETRY_AFTER)


def _iso(epoch):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


def classify(result):
    """Return (outcome, error or None, cooldown seconds or None) for one URL result."""
    headers = {
        str(k).lower(): str(v)
        for k, v in (result.get("response_headers") or {}).items()
    }
    status = (
        result.get("status_code") if type(result.get("status_code")) is int else None
    )
    markdown = result.get("markdown")
    if isinstance(markdown, dict):
        markdown = markdown.get("raw_markdown")
    text = markdown.strip() if isinstance(markdown, str) else ""
    html = str(result.get("html") or "")[:20000].lower()

    def failed(origin, failure, **extra):
        error = {"error_origin": origin, "failure_class": failure, "stage": "target"}
        if status is not None:
            error["upstream_status"] = status
        error.update(extra)
        return "FAILED", error

    challenge = (
        "cloudflare" if headers.get("cf-mitigated", "").lower() == "challenge" else None
    )
    if challenge is None and (status in (403, 429, 503) or len(text) < 1500):
        for kind, markers in CHALLENGE_MARKERS:
            if any(marker in html for marker in markers):
                challenge = kind
                break
    if challenge:
        return (
            *failed("upstream_target", "CHALLENGE_REQUIRED", challenge_type=challenge),
            None,
        )
    if status == 429:
        wait = parse_retry_after(headers.get("retry-after"))
        outcome, error = failed(
            "upstream_target",
            "UPSTREAM_RATE_LIMITED",
            retry_after_seconds=wait,
            retry_not_before=_iso(time.time() + wait),
        )
        return outcome, error, wait
    if status == 401:
        return (*failed("upstream_target", "AUTH_REQUIRED"), None)
    if status == 403:
        return (*failed("upstream_target", "UPSTREAM_BLOCKED"), None)
    if status is not None and status >= 500:
        return (*failed("upstream_target", "UPSTREAM_UNAVAILABLE"), None)
    if result.get("success") is not True:
        message = str(result.get("error_message") or "").lower()
        if any(
            w in message
            for w in (
                "blocked",
                "ssrf",
                "not allowed",
                "forbidden",
                "private",
                "refused by",
            )
        ):
            return (*failed("local_policy", "POLICY_DENIED", stage="egress"), None)
        if any(
            w in message
            for w in (
                "timeout",
                "timed out",
                "dns",
                "name resolution",
                "err_",
                "connection",
            )
        ):
            return (*failed("network", "TRANSIENT_NETWORK", stage="egress"), None)
        return (*failed("upstream_target", "UNCLASSIFIED"), None)
    if status is None or not 200 <= status < 300:
        return (*failed("upstream_target", "UNCLASSIFIED"), None)
    if not text:
        return (*failed("upstream_target", "EMPTY_UNCLASSIFIED"), None)
    return "SUCCEEDED", None, None


def _host_of(url):
    return (urlsplit(url).hostname or "").rstrip(".").lower()


def reserve_hosts(hosts, deadline):
    """Hold one in-flight request per target host; refuse a host in cooldown."""
    now = time.time()
    hosts = sorted(hosts)
    with _state_lock:
        for host in [h for h, t in _host_not_before.items() if t <= now]:
            del _host_not_before[host]  # expired cooldowns do not accumulate
        waiting = [_host_not_before[h] for h in hosts if h in _host_not_before]
        if not waiting:
            for host in hosts:
                _host_locks.setdefault(host, [threading.Lock(), 0])[1] += 1
    if waiting:
        until = max(waiting)
        raise GateError(
            429,
            "upstream_target",
            "UPSTREAM_RATE_LIMITED",
            "gate",
            retry_after_seconds=max(1, int(until - now)),
            retry_not_before=_iso(until),
        )
    held = []
    try:
        for host in hosts:
            wait = max(0.0, min(HOST_WAIT_SECONDS, deadline - time.monotonic()))
            if not _host_locks[host][0].acquire(timeout=wait):
                raise GateError(
                    429,
                    "local_policy",
                    "DEFERRED",
                    "gate",
                    retry_after_seconds=int(HOST_WAIT_SECONDS),
                )
            held.append(host)
    except GateError:
        release_hosts(hosts, held)
        raise
    return hosts, held


def release_hosts(hosts, held):
    with _state_lock:
        for host in held:
            _host_locks[host][0].release()
        for host in hosts:
            entry = _host_locks[host]
            entry[1] -= 1
            if entry[1] == 0:
                del _host_locks[host]


def call_upstream(urls, profile, deadline):
    try:
        with open(UPSTREAM_TOKEN_FILE, encoding="utf-8") as handle:
            token = handle.read().strip()
    except OSError:
        token = ""
    if len(token) < 16:
        raise GateError(503, "local_policy", "SERVICE_UNAVAILABLE", "gate")
    payload = json.dumps(
        {
            "urls": urls,
            "crawler_config": {
                "type": "CrawlerRunConfig",
                "params": profile["crawler"],
            },
        }
    ).encode()
    remaining = deadline - time.monotonic()
    connection = http.client.HTTPConnection(
        UPSTREAM_HOST, UPSTREAM_PORT, timeout=max(1.0, remaining)
    )
    try:
        try:
            connection.connect()
        except OSError:
            # Nothing was sent, so a caller may retry this safely.
            raise GateError(502, "network", "TRANSIENT_NETWORK", "crawler") from None
        try:
            connection.request(
                "POST",
                "/crawl",
                payload,
                {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {token}",
                },
            )
            response = connection.getresponse()
            raw = response.read(MAX_RESPONSE + 1)
        except OSError:
            # Sent but unanswered: the crawl may have run. Never resend here.
            raise GateError(504, "network", "UNKNOWN_OUTCOME", "crawler") from None
    finally:
        connection.close()
    if response.status in (400, 422):
        raise GateError(
            502,
            "local_policy",
            "POLICY_DENIED",
            "crawler",
            upstream_status=response.status,
        )
    if response.status in (401, 403):
        raise GateError(
            503,
            "local_policy",
            "SERVICE_UNAVAILABLE",
            "crawler",
            upstream_status=response.status,
        )
    if response.status == 429:
        wait = parse_retry_after(response.getheader("Retry-After"))
        raise GateError(
            503,
            "local_policy",
            "SERVICE_UNAVAILABLE",
            "crawler",
            upstream_status=429,
            retry_after_seconds=wait,
        )
    if response.status != 200 or len(raw) > MAX_RESPONSE:
        raise GateError(
            502, "network", "UNCLASSIFIED", "crawler", upstream_status=response.status
        )
    try:
        results = json.loads(raw)["results"]
        if not isinstance(results, list):
            raise TypeError
    except ValueError, KeyError, TypeError:
        raise GateError(502, "network", "UNCLASSIFIED", "crawler") from None
    return results


def charge_rate(consumer_id, pages):
    """Count every authenticated attempt against the consumer's page rate first."""
    now = time.monotonic()
    with _state_lock:
        calls = [
            t for t in _consumer_calls.get(consumer_id, []) if now - t < CONSUMER_WINDOW
        ]
        _consumer_calls[consumer_id] = calls
        if len(calls) + pages > CONSUMER_RATE:
            wait = max(1, int(CONSUMER_WINDOW - (now - calls[0])) + 1) if calls else 1
            raise GateError(
                429, "local_policy", "DEFERRED", "gate", retry_after_seconds=wait
            )
        calls.extend([now] * pages)


def admit(consumer_id, pages):
    """Charge in-flight pages against the consumer and total ceilings; never queue."""
    with _state_lock:
        mine = _pages_in_flight.get(consumer_id, 0)
        if (
            mine + pages > MAX_CONSUMER_PAGES
            or sum(_pages_in_flight.values()) + pages > MAX_PAGES_IN_FLIGHT
        ):
            raise GateError(
                429,
                "local_policy",
                "DEFERRED",
                "gate",
                retry_after_seconds=int(HOST_WAIT_SECONDS),
            )
        _pages_in_flight[consumer_id] = mine + pages


def release_pages(consumer_id, pages):
    with _state_lock:
        _pages_in_flight[consumer_id] -= pages


def crawl(urls, profile_id, consumer_id="-"):
    profile = PROFILES[profile_id]
    deadline = time.monotonic() + profile["deadline_seconds"]
    # The rate is charged before any wait; in-flight pages only once the
    # host locks are held.
    charge_rate(consumer_id, len(urls))
    hosts, held = reserve_hosts({_host_of(url) for url in urls}, deadline)
    try:
        admit(consumer_id, len(urls))
        try:
            results = call_upstream(urls, profile, deadline)
        finally:
            release_pages(consumer_id, len(urls))
    finally:
        release_hosts(hosts, held)
    by_url = {r.get("url"): r for r in results if isinstance(r, dict)}
    out = []
    for url in urls:
        result = by_url.get(url)
        if result is None:
            out.append(
                {
                    "url": url,
                    "outcome": "FAILED",
                    "error": {
                        "error_origin": "network",
                        "failure_class": "UNCLASSIFIED",
                        "stage": "crawler",
                    },
                }
            )
            continue
        outcome, error, cooldown = classify(result)
        if cooldown:
            host = _host_of(url)
            with _state_lock:
                _host_not_before[host] = max(
                    _host_not_before.get(host, 0), time.time() + cooldown
                )
        item = {"url": url, "outcome": outcome}
        if isinstance(result.get("redirected_url"), str):
            item["final_url"] = result["redirected_url"]
        if type(result.get("status_code")) is int:
            item["upstream_status"] = result["status_code"]
        if outcome == "SUCCEEDED":
            markdown = result.get("markdown")
            item["markdown"] = (
                markdown.get("raw_markdown") if isinstance(markdown, dict) else markdown
            )
        else:
            item["error"] = error
        out.append(item)
    return out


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
    server_version = "crawl4ai-gate"
    sys_version = ""

    def log_message(
        self, format, *args
    ):  # the default line would print the path and peer
        pass

    def _send(self, status, body, retry_after=None):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if retry_after:
            self.send_header("Retry-After", str(retry_after))
        try:
            if _peer_gone(getattr(self, "connection", None)):
                raise BrokenPipeError(32, "client closed before the response")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except BrokenPipeError, ConnectionResetError:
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

    def _handle(self):
        diagnostic_id = uuid.uuid4().hex
        consumer_id = profile_id = "-"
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
            if target != "/crawl":
                raise GateError(404, "local_policy", "POLICY_DENIED", "gate")
            if self.command != "POST":
                raise GateError(405, "local_policy", "POLICY_DENIED", "gate")
            if "crawl" not in consumer["operations"]:
                raise GateError(403, "local_policy", "POLICY_DENIED", "gate")
            if self.headers.get("Transfer-Encoding"):
                raise GateError(411, "local_policy", "POLICY_DENIED", "gate")
            if not (self.headers.get("Content-Type") or "").startswith(
                "application/json"
            ):
                raise GateError(415, "local_policy", "POLICY_DENIED", "gate")
            length = self.headers.get("Content-Length", "")
            if not re.fullmatch(r"[0-9]{1,6}", length) or int(length) > MAX_BODY:
                raise GateError(413, "local_policy", "POLICY_DENIED", "gate")
            urls, profile_id = parse_request(self.rfile.read(int(length)), consumer)
            results = crawl(urls, profile_id, consumer_id)
            sent = self._send(
                200,
                {
                    "contract": RESULT_CONTRACT,
                    "error_contract": ERROR_CONTRACT,
                    "profile_id": profile_id,
                    "profile_version": PROFILE_VERSION,
                    "diagnostic_id": diagnostic_id,
                    "attempt_count": 1,
                    "results": results,
                },
            )
            if not sent:
                self._closed(diagnostic_id, consumer_id, 200)
                return
            classes = ",".join(
                r.get("error", {}).get("failure_class", r["outcome"]) for r in results
            )
            print(
                f"{diagnostic_id} consumer={consumer_id} status=200 results={classes}",
                file=sys.stderr,
                flush=True,
            )
        except GateError as error:
            body = {
                "contract": ERROR_CONTRACT,
                "operation": "crawl",
                "http_status": error.http_status,
                "attempt_count": 1,
                "profile_version": PROFILE_VERSION,
                "diagnostic_id": diagnostic_id,
                **error.body,
            }
            if not self._send(
                error.http_status, body, error.body.get("retry_after_seconds")
            ):
                self._closed(diagnostic_id, consumer_id, error.http_status)
                return
            timing = ""
            if (
                error.http_status == 504
            ):  # lets a 504 be matched to the crawler's own log
                deadline = PROFILES.get(profile_id, {}).get("deadline_seconds", "-")
                elapsed = round((time.monotonic() - self._started) * 1000)
                timing = (
                    f" profile={profile_id} deadline_s={deadline} elapsed_ms={elapsed}"
                )
            print(
                f"{diagnostic_id} consumer={consumer_id} status={error.http_status} "
                f"origin={error.body['error_origin']} class={error.body['failure_class']}"
                + timing,
                file=sys.stderr,
                flush=True,
            )
        except Exception as error:  # never drop a request unanswered
            body = {
                "contract": ERROR_CONTRACT,
                "operation": "crawl",
                "http_status": 500,
                "attempt_count": 1,
                "profile_version": PROFILE_VERSION,
                "diagnostic_id": diagnostic_id,
                "error_origin": "local_policy",
                "failure_class": "UNCLASSIFIED",
                "stage": "gate",
            }
            if not self._send(500, body):
                self._closed(diagnostic_id, consumer_id, 500)
            # The type only: the message could echo request content.
            print(
                f"{diagnostic_id} consumer={consumer_id} status=500 "
                f"error={type(error).__name__}",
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
