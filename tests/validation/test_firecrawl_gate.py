"""Firecrawl gate behaviour against a fake API and ledger.

Runs the real gate handler on loopback with a temporary consumer file; no
Docker and no PostgreSQL (the ledger is replaced by an in-memory one).
"""

from __future__ import annotations

import contextlib
import hashlib
import http.client
import http.server
import importlib.util
import io
import json
import pathlib
import socket
import tempfile
import threading
import time
import unittest
from typing import ClassVar

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
GATE_PATH = ROOT / "infra/08-ai/firecrawl/firecrawl_gate.py"
COMPOSE = ROOT / "infra/08-ai/firecrawl/docker-compose.yml"
LEDGER_SQL = ROOT / "infra/08-ai/firecrawl/gate-ledger.sql"
JOB = "0f6c4b1e-6a2a-4c55-9a4b-6a8f5f1e2d3c"
TOKENS = {
    "hermes": "h" * 40,
    "openclaw": "o" * 40,
    "n8n": "n" * 40,
    "old": "x" * 40,
    "late": "l" * 40,
}


def _load_gate():
    spec = importlib.util.spec_from_file_location("firecrawl_gate", GATE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MemoryLedger:
    def __init__(self):
        self.receipts = {}
        self.jobs = {}
        self.broken = False

    def _check(self):
        if self.broken:
            raise gate.LedgerError("down")

    def claim(self, consumer, key, digest):
        self._check()
        row = self.receipts.get((consumer, key))
        if row is None:
            self.receipts[(consumer, key)] = {
                "digest": digest,
                "state": "ACCEPTED",
                "job_id": None,
            }
            return "new", None
        return ("replay" if row["digest"] == digest else "conflict"), dict(row)

    def release(self, consumer, key):
        self._check()
        self.receipts.pop((consumer, key), None)

    def record(self, consumer, key, state, job_id=None):
        self._check()
        self.receipts[(consumer, key)].update(state=state, job_id=job_id)
        if job_id:
            self.jobs[job_id] = consumer

    def owner(self, job_id):
        self._check()
        return self.jobs.get(job_id)


class FakeApi(http.server.BaseHTTPRequestHandler):
    requests: ClassVar[list] = []
    hang = False
    reply = None  # callable() -> (status, payload) for scrape, map and search

    def log_message(self, format, *args):
        pass

    def _serve(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length)) if length else None
        FakeApi.requests.append(
            {
                "method": self.command,
                "path": self.path,
                "headers": dict(self.headers),
                "body": body,
            }
        )
        if FakeApi.hang:
            time.sleep(3)
            return
        status = 200
        if self.path == "/v2/crawl" and self.command == "POST":
            payload = {
                "success": True,
                "id": JOB,
                "url": f"http://{self.headers['Host']}/v2/crawl/{JOB}",
            }
        elif self.path.startswith("/v2/crawl/"):
            payload = {
                "status": "scraping",
                "data": [],
                "next": f"http://{self.headers['Host']}/v2/crawl/{JOB}?skip=10",
            }
        elif FakeApi.reply is not None:
            status, payload = FakeApi.reply()
        else:
            payload = {"success": True, "data": {"markdown": "ok"}}
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_DELETE = _serve


gate = _load_gate()


class FirecrawlGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        consumers = pathlib.Path(cls.tmp.name) / "consumers.json"
        entries = []
        for name, token in TOKENS.items():
            entries.append(
                {
                    "id": name,
                    "token_sha256": hashlib.sha256(token.encode()).hexdigest(),
                    "status": "revoked" if name == "old" else "active",
                    "expires_at": "2020-01-01T00:00:00Z"
                    if name == "late"
                    else "2099-01-01T00:00:00Z",
                    "operations": ["search", "scrape"]
                    if name == "openclaw"
                    else ["search", "scrape", "map", "crawl"],
                }
            )
        consumers.write_text(json.dumps({"version": 1, "consumers": entries}))
        cls.consumers = consumers
        gate.CONSUMERS_FILE = str(consumers)
        cls.api = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
        threading.Thread(target=cls.api.serve_forever, daemon=True).start()
        gate.UPSTREAM_HOST, gate.UPSTREAM_PORT = cls.api.server_address
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), gate.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.api.shutdown()
        cls.tmp.cleanup()

    def setUp(self):
        FakeApi.requests.clear()
        FakeApi.hang = False
        FakeApi.reply = None
        gate._host_not_before.clear()
        self.ledger = MemoryLedger()
        gate.LEDGER = self.ledger
        gate._consumer_calls.clear()
        # Clearing before the last test's release made it raise KeyError.
        self.drain()
        gate._in_flight.clear()
        gate.CONSUMERS_FILE = str(self.consumers)

    def drain(self):
        """Wait for the slots: a request whose caller left may still be served."""
        deadline = time.monotonic() + 2
        while any(gate._in_flight.values()) and time.monotonic() < deadline:
            time.sleep(0.01)

    def call(self, method, path, body=None, consumer="hermes", headers=None, raw=None):
        host, port = self.server.server_address[:2]
        connection = http.client.HTTPConnection(host, port, timeout=10)
        sent = {"Content-Type": "application/json"}
        if consumer:
            sent["Authorization"] = f"Bearer {TOKENS[consumer]}"
        sent.update(headers or {})
        data = (
            raw
            if raw is not None
            else (json.dumps(body).encode() if body is not None else None)
        )
        connection.request(method, path, data, sent)
        response = connection.getresponse()
        payload = json.loads(response.read() or b"null")
        connection.close()
        return response.status, payload, response

    def test_tokens_are_checked_and_fail_closed(self):
        body = {"query": "docker compose"}
        self.assertEqual(401, self.call("POST", "/v2/search", body, consumer=None)[0])
        for consumer in ("old", "late"):
            with self.subTest(consumer=consumer):
                status, payload, _ = self.call(
                    "POST", "/v2/search", body, consumer=consumer
                )
                self.assertEqual(401, status)
                self.assertEqual("AUTH_REQUIRED", payload["failure_class"])
        status, _, _ = self.call(
            "POST",
            "/v2/search",
            body,
            consumer=None,
            headers={"Authorization": "Bearer " + "z" * 40},
        )
        self.assertEqual(401, status)
        gate.CONSUMERS_FILE = str(self.consumers) + ".missing"
        status, payload, _ = self.call("POST", "/v2/search", body)
        self.assertEqual(
            (503, "SERVICE_UNAVAILABLE"), (status, payload["failure_class"])
        )
        self.assertEqual([], FakeApi.requests)

    def test_only_listed_methods_and_paths_reach_the_api(self):
        for method, path, code in (
            ("POST", "/v1/scrape", 404),
            ("POST", "/v2/agent", 404),
            ("POST", "/v2/batch/scrape", 404),
            ("GET", "/v2/crawl/ongoing", 404),
            ("POST", "/admin/queues", 404),
            ("GET", "/v2/scrape", 405),
            ("POST", "//v2/scrape", 404),
        ):
            with self.subTest(path=path, method=method):
                body = {"url": "https://example.com"} if method == "POST" else None
                self.assertEqual(code, self.call(method, path, body)[0])
        self.assertEqual([], FakeApi.requests)

    def test_scope_is_per_consumer(self):
        status, payload, _ = self.call(
            "POST",
            "/v2/crawl",
            {"url": "https://example.com"},
            consumer="openclaw",
            headers={"Idempotency-Key": "k-openclaw-1"},
        )
        self.assertEqual((403, "POLICY_DENIED"), (status, payload["failure_class"]))

    def test_unsafe_or_oversized_bodies_are_refused(self):
        for label, path, body in (
            (
                "header",
                "/v2/scrape",
                {"url": "https://example.com", "headers": {"Cookie": "a"}},
            ),
            (
                "actions",
                "/v2/scrape",
                {"url": "https://example.com", "actions": [{"type": "click"}]},
            ),
            (
                "stealth",
                "/v2/scrape",
                {"url": "https://example.com", "proxy": "stealth"},
            ),
            ("private", "/v2/scrape", {"url": "http://10.0.0.1/"}),
            ("backslash", "/v2/scrape", {"url": "http://192.168.0.1\\.example.com/"}),
            ("encoded", "/v2/scrape", {"url": "http://192.168.0.1%2f.example.com/"}),
            ("home", "/v2/scrape", {"url": "https://grafana.hy.home.arpa/"}),
            (
                "format",
                "/v2/scrape",
                {"url": "https://example.com", "formats": ["json"]},
            ),
            ("search-limit", "/v2/search", {"query": "a", "limit": 100}),
            (
                "webhook",
                "/v2/crawl",
                {"url": "https://example.com", "webhook": "https://x.example"},
            ),
            ("crawl-limit", "/v2/crawl", {"url": "https://example.com", "limit": 1000}),
            (
                "robots",
                "/v2/crawl",
                {"url": "https://example.com", "ignoreRobotsTxt": True},
            ),
        ):
            with self.subTest(label=label):
                self.drain()
                status, payload, _ = self.call(
                    "POST", path, body, headers={"Idempotency-Key": f"k-{label}-1"}
                )
                self.assertEqual(
                    (400, "POLICY_DENIED"), (status, payload["failure_class"])
                )
        status, _, _ = self.call("POST", "/v2/scrape", raw=b"{" + b" " * 40000 + b"}")
        self.assertEqual(413, status)
        self.assertEqual([], FakeApi.requests)

    def test_bodies_are_normalized_and_caller_headers_dropped(self):
        status, _, _ = self.call(
            "POST",
            "/v2/scrape",
            {
                "url": "https://example.com",
                "proxy": "auto",
                "storeInCache": True,
                "maxAge": 99,
            },
            headers={"X-Consumer": "n8n", "X-Forwarded-For": "1.2.3.4"},
        )
        self.assertEqual(200, status)
        sent = FakeApi.requests[-1]
        self.assertEqual(
            {
                "url": "https://example.com",
                "proxy": "basic",
                "storeInCache": False,
                "maxAge": 0,
                "skipTlsVerification": False,
            },
            sent["body"],
        )
        names = {name.lower() for name in sent["headers"]}
        self.assertFalse(names & {"authorization", "x-consumer", "x-forwarded-for"})

    def test_search_keeps_its_server_deadline(self):
        status, _, _ = self.call(
            "POST", "/v2/search", {"query": "docker", "timeout": 60000}
        )
        self.assertEqual(200, status)
        self.assertEqual(10000, FakeApi.requests[-1]["body"]["timeout"])

    def test_crawl_receipts_replay_conflict_and_ownership(self):
        body = {"url": "https://example.com", "limit": 5}
        key = {"Idempotency-Key": "job-0001"}
        self.assertEqual(400, self.call("POST", "/v2/crawl", body)[0])
        first = self.call("POST", "/v2/crawl", body, headers=key)
        self.assertEqual(200, first[0])
        self.assertEqual(JOB, first[1]["id"])
        self.assertNotIn("127.0.0.1", json.dumps(first[1]))
        again = self.call("POST", "/v2/crawl", body, headers=key)
        self.assertEqual(
            (200, JOB, True), (again[0], again[1]["id"], again[1]["replayed"])
        )
        other = self.call("POST", "/v2/crawl", {**body, "limit": 6}, headers=key)
        self.assertEqual(409, other[0])
        self.assertEqual(1, sum(r["path"] == "/v2/crawl" for r in FakeApi.requests))
        status, payload, _ = self.call("GET", f"/v2/crawl/{JOB}?skip=10")
        self.assertEqual(200, status)
        self.assertEqual(f"/v2/crawl/{JOB}?skip=10", FakeApi.requests[-1]["path"])
        self.assertEqual(f"/v2/crawl/{JOB}?skip=10", payload["next"])
        for method in ("GET", "DELETE"):
            with self.subTest(method=method):
                self.assertEqual(
                    403, self.call(method, f"/v2/crawl/{JOB}", consumer="n8n")[0]
                )
        self.assertEqual(
            404, self.call("GET", "/v2/crawl/1b4e28ba-2fa1-41d2-883f-0016d3cca427")[0]
        )
        self.assertEqual(400, self.call("GET", f"/v2/crawl/{JOB}?skip=x")[0])
        self.assertEqual(200, self.call("DELETE", f"/v2/crawl/{JOB}")[0])

    def test_a_lost_answer_is_kept_as_unknown_outcome(self):
        gate.DEADLINES["crawl"] = 1
        try:
            FakeApi.hang = True
            body = {"url": "https://example.com"}
            key = {"Idempotency-Key": "job-lost-1"}
            status, payload, _ = self.call("POST", "/v2/crawl", body, headers=key)
            self.assertEqual(
                (504, "UNKNOWN_OUTCOME"), (status, payload["failure_class"])
            )
            FakeApi.hang = False
            sent = len(FakeApi.requests)
            status, payload, _ = self.call("POST", "/v2/crawl", body, headers=key)
            self.assertEqual(409, status)
            self.assertEqual("UNKNOWN_OUTCOME", payload["receipt_state"])
            self.assertEqual(sent, len(FakeApi.requests))
        finally:
            gate.DEADLINES["crawl"] = 15

    def test_ledger_failure_closes_crawl_paths(self):
        self.ledger.broken = True
        status, payload, _ = self.call(
            "POST",
            "/v2/crawl",
            {"url": "https://example.com"},
            headers={"Idempotency-Key": "job-down-1"},
        )
        self.assertEqual(
            (503, "SERVICE_UNAVAILABLE"), (status, payload["failure_class"])
        )
        self.assertEqual(503, self.call("GET", f"/v2/crawl/{JOB}")[0])
        self.assertEqual([], FakeApi.requests)

    def test_consumer_rate_is_bounded(self):
        statuses = [
            self.call("POST", "/v2/search", {"query": f"q{i}"}, consumer="n8n")[0]
            for i in range(gate.CONSUMER_RATE + 1)
        ]
        self.assertEqual([200] * gate.CONSUMER_RATE, statuses[:-1])
        status, payload, response = self.call(
            "POST", "/v2/search", {"query": "q"}, consumer="n8n"
        )
        self.assertEqual((429, "DEFERRED"), (status, payload["failure_class"]))
        self.assertTrue(response.getheader("Retry-After"))

    def test_the_slot_is_free_before_the_answer_leaves(self):
        # A caller that has its answer may call again at once.
        held = []
        send = gate.Handler._send

        def spy(handler, *args):
            held.append(sum(gate._in_flight.values()))
            return send(handler, *args)

        gate.Handler._send = spy
        try:
            self.assertEqual(200, self.call("POST", "/v2/search", {"query": "q"})[0])
            FakeApi.reply = self.page(403, markdown="denied")
            self.assertEqual(502, self.scrape()[0])
        finally:
            gate.Handler._send = send
        self.assertEqual([0, 0], held)

    @staticmethod
    def page(status, markdown="", title="Example", url="https://example.com/a"):
        return lambda: (
            200,
            {
                "success": True,
                "data": {
                    "markdown": markdown,
                    "metadata": {
                        "title": title,
                        "sourceURL": "https://example.com/a",
                        "url": url,
                        "statusCode": status,
                        "proxyUsed": "basic",
                    },
                },
            },
        )

    def scrape(self, url="https://example.com/a", consumer="hermes"):
        return self.call("POST", "/v2/scrape", {"url": url}, consumer=consumer)

    def test_target_failures_are_typed_not_relayed(self):
        # With proxy basic the API answers a refused target as 200 success
        # whose metadata carries the target status (observed on HOME).
        cases = [
            (401, "AUTH_REQUIRED"),
            (403, "UPSTREAM_BLOCKED"),
            (503, "UPSTREAM_UNAVAILABLE"),
        ]
        for target, failure in cases:
            FakeApi.reply = self.page(target, markdown="denied")
            status, payload, _ = self.scrape()
            self.assertEqual(502, status, (target, payload))
            self.assertEqual("upstream_target", payload["error_origin"])
            self.assertEqual(failure, payload["failure_class"])
            self.assertEqual(target, payload["upstream_status"])
            self.assertNotIn("denied", json.dumps(payload))  # no page text
        FakeApi.reply = self.page(404, markdown="not here")
        self.assertEqual(200, self.scrape()[0])  # a missing page is an answer

    def test_challenge_pages_are_never_relayed_as_content(self):
        FakeApi.reply = self.page(
            403, markdown="Checking your browser", title="Just a moment..."
        )
        status, payload, _ = self.scrape()
        self.assertEqual(
            (502, "CHALLENGE_REQUIRED"), (status, payload["failure_class"])
        )
        self.assertEqual("cloudflare", payload["challenge_type"])
        FakeApi.reply = self.page(200, markdown='<div class="g-recaptcha"></div>')
        status, payload, _ = self.scrape()
        self.assertEqual("recaptcha", payload.get("challenge_type"), payload)
        # A long page that only mentions a marker is content.
        FakeApi.reply = self.page(200, markdown="cf-chl- explained. " * 400)
        self.assertEqual(200, self.scrape()[0])

    def test_a_target_429_holds_that_host_for_every_consumer(self):
        FakeApi.reply = self.page(429)
        status, payload, response = self.scrape()
        self.assertEqual(
            (429, "UPSTREAM_RATE_LIMITED"), (status, payload["failure_class"])
        )
        self.assertEqual("upstream_target", payload["error_origin"])
        self.assertEqual(
            str(payload["retry_after_seconds"]), response.getheader("Retry-After")
        )
        FakeApi.reply = self.page(200, markdown="x" * 2000)
        before = len(FakeApi.requests)
        status, payload, _ = self.scrape(
            url="https://EXAMPLE.com/b", consumer="openclaw"
        )
        self.assertEqual(429, status, payload)
        self.assertIn("retry_not_before", payload)
        self.assertEqual(before, len(FakeApi.requests))  # the API was not called
        self.assertEqual(200, self.scrape(url="https://example.org/")[0])

    def test_a_redirected_429_holds_only_the_host_that_answered(self):
        FakeApi.reply = self.page(429, url="https://other.example/landing")
        self.assertEqual(429, self.scrape(url="https://victim.example/go")[0])
        FakeApi.reply = self.page(200, markdown="x" * 2000)
        self.assertEqual(200, self.scrape(url="https://victim.example/b")[0])
        status, _, _ = self.scrape(url="https://other.example/c", consumer="openclaw")
        self.assertEqual(429, status)

    def test_firecrawl_error_codes_are_typed(self):
        cases = [
            (408, "SCRAPE_TIMEOUT", 504, "network", "TRANSIENT_NETWORK"),
            (
                500,
                "SCRAPE_DNS_RESOLUTION_ERROR",
                502,
                "upstream_target",
                "UPSTREAM_UNAVAILABLE",
            ),
            (500, "SCRAPE_SSL_ERROR", 502, "upstream_target", "UPSTREAM_UNAVAILABLE"),
            (
                500,
                "SCRAPE_ALL_ENGINES_FAILED",
                502,
                "upstream_target",
                "UPSTREAM_UNAVAILABLE",
            ),
            (500, "SCRAPE_SITE_ERROR", 502, "upstream_target", "UPSTREAM_UNAVAILABLE"),
            (403, "unsafe_domain_blocked", 403, "local_policy", "POLICY_DENIED"),
        ]
        for api_status, code, status, origin, failure in cases:
            FakeApi.reply = lambda a=api_status, c=code: (
                a,
                {
                    "success": False,
                    "code": c,
                    "error": "long text with https://example.com/a",
                },
            )
            got, payload, _ = self.scrape()
            self.assertEqual(
                (status, origin, failure, code),
                (
                    got,
                    payload["error_origin"],
                    payload["failure_class"],
                    payload.get("upstream_code"),
                ),
            )
            self.assertNotIn("example.com", json.dumps(payload))

    def test_logs_carry_no_query_or_url(self):
        captured = io.StringIO()
        with contextlib.redirect_stderr(captured):
            self.call("POST", "/v2/search", {"query": "very-private-term"})
            self.call("POST", "/v2/scrape", {"url": "https://example.com/private/path"})
        text = captured.getvalue()
        self.assertIn("consumer=hermes", text)
        self.assertNotIn("very-private-term", text)
        self.assertNotIn("/private/path", text)

    def _gone_client(self, reply):
        """Run one scrape through a handler whose client has disconnected."""

        class Gone(io.RawIOBase):
            writes = 0

            def write(self, data):
                Gone.writes += 1
                raise BrokenPipeError(32, "Broken pipe")

        body = json.dumps({"url": "https://example.com/"}).encode()
        handler = gate.Handler.__new__(gate.Handler)
        handler.command, handler.request_version = "POST", "HTTP/1.1"
        handler.requestline = "POST /v2/scrape HTTP/1.1"
        handler.headers = {
            "Authorization": f"Bearer {TOKENS['hermes']}",
            "Content-Type": "application/json",
            "Content-Length": str(len(body)),
        }
        handler.rfile, handler.wfile = io.BytesIO(body), Gone()
        original = gate.serve
        gate.serve = reply
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                handler._handle()  # must not raise
        finally:
            gate.serve = original
        # A server thread of an earlier test may still log here: keep the lines of this
        # request only, which was the only one whose client was gone.
        lines = err.getvalue().splitlines()
        own = {line.split()[0] for line in lines if "class=CLIENT_CLOSED" in line}
        return Gone.writes, [line for line in lines if line.split()[0] in own]

    def test_client_gone_after_success_logs_one_outcome_line(self):
        writes, lines = self._gone_client(lambda *args: {"success": True})
        self.assertEqual(1, writes)  # no second (error) response attempt
        self.assertEqual(1, len(lines), lines)
        self.assertRegex(
            lines[0],
            r"^[0-9a-f]{32} consumer=hermes op=scrape status=499 "
            r"class=CLIENT_CLOSED ready_status=200 elapsed_ms=[0-9]+$",
        )
        self.assertEqual(0, gate._in_flight.get("hermes", 0))  # slot released

    def test_client_gone_after_failure_logs_one_outcome_line(self):
        def fail(*args):
            raise gate.GateError(504, "network", "UNKNOWN_OUTCOME", "crawler")

        writes, lines = self._gone_client(fail)
        self.assertEqual(1, writes)
        self.assertEqual(1, len(lines), lines)
        self.assertIn(
            "consumer=hermes op=scrape status=499 class=CLIENT_CLOSED", lines[0]
        )
        self.assertIn("ready_status=504", lines[0])
        self.assertNotIn("example.com", lines[0])

    def test_client_closed_cleanly_is_seen_before_the_write(self):
        # A clean close still accepts one write, so the gate must look first.
        mine, theirs = socket.socketpair()
        theirs.close()
        self.addCleanup(mine.close)
        body = json.dumps({"url": "https://example.com/"}).encode()
        handler = gate.Handler.__new__(gate.Handler)
        handler.command, handler.request_version = "POST", "HTTP/1.1"
        handler.requestline = "POST /v2/scrape HTTP/1.1"
        handler.headers = {
            "Authorization": f"Bearer {TOKENS['hermes']}",
            "Content-Type": "application/json",
            "Content-Length": str(len(body)),
        }
        handler.connection, handler.rfile = mine, io.BytesIO(body)
        handler.wfile = mine.makefile("wb")
        original, gate.serve = gate.serve, lambda *args: {"success": True}
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                handler._handle()
        finally:
            gate.serve = original
        lines = err.getvalue().splitlines()
        self.assertEqual(1, len(lines), lines)
        self.assertIn("status=499 class=CLIENT_CLOSED ready_status=200", lines[0])


class FirecrawlGateDeclarationTests(unittest.TestCase):
    def test_gate_service_route_and_ledger_declarations(self):
        services = yaml.safe_load(COMPOSE.read_text())["services"]
        gate_service = services["firecrawl-gate"]
        self.assertNotIn("ports", gate_service)
        labels = gate_service["labels"]
        self.assertEqual("true", labels["traefik.enable"])
        self.assertEqual("firecrawl_api_ingress_net", labels["traefik.docker.network"])
        self.assertTrue(
            labels["traefik.http.routers.firecrawl-api.middlewares"].startswith(
                "gateway-machine-chain@file"
            )
        )
        self.assertNotIn("retry", json.dumps(labels).lower())
        self.assertIn("firecrawl_gate_consumers", gate_service["secrets"])
        self.assertIn("firecrawl_gate_db_password", gate_service["secrets"])
        sql = LEDGER_SQL.read_text()
        for marker in ("CREATE SCHEMA", "firecrawl_gate", "UNKNOWN_OUTCOME", "REVOKE"):
            self.assertIn(marker, sql)


if __name__ == "__main__":
    unittest.main()


class FirecrawlSdkFieldTests(unittest.TestCase):
    """firecrawl-py's fixed request fields are dropped, not forwarded or refused."""

    SDK: ClassVar[dict] = {
        "fastMode": False,
        "origin": "python-sdk@4.53.2",
        "removeBase64Images": True,
    }

    def setUp(self):
        self.gate = _load_gate()

    def test_scrape_drops_the_sdk_fields(self):
        body = {"url": "https://example.com", "formats": ["markdown"], **self.SDK}
        out = self.gate.normalize_scrape(body)
        self.assertEqual(out["url"], "https://example.com")
        self.assertEqual(out["formats"], ["markdown"])
        self.assertFalse(set(self.SDK) & set(out))

    def test_crawl_scrape_options_drop_the_sdk_fields(self):
        out = self.gate.scrape_options({"onlyMainContent": True, **self.SDK})
        self.assertEqual(out["onlyMainContent"], True)
        self.assertFalse(set(self.SDK) & set(out))

    def test_other_unknown_fields_are_still_refused(self):
        with self.assertRaises(self.gate.GateError) as raised:
            self.gate.normalize_scrape(
                {"url": "https://example.com", "actions": [], **self.SDK}
            )
        self.assertEqual(raised.exception.http_status, 400)
        self.assertIn("actions", raised.exception.body["detail"])

    def test_skip_tls_request_is_accepted_but_never_forwarded(self):
        for value in (True, False):
            with self.subTest(value=value):
                out = self.gate.normalize_scrape(
                    {"url": "https://example.com", "skipTlsVerification": value}
                )
                self.assertIs(out["skipTlsVerification"], False)
                options = self.gate.scrape_options({"skipTlsVerification": value})
                self.assertIs(options["skipTlsVerification"], False)

    def test_a_non_boolean_skip_tls_value_is_refused(self):
        with self.assertRaises(self.gate.GateError) as raised:
            self.gate.normalize_scrape(
                {"url": "https://example.com", "skipTlsVerification": "yes"}
            )
        self.assertEqual(raised.exception.http_status, 400)
