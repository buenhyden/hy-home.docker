"""Crawl4AI gate behaviour against a fake crawler.

Runs the real gate handler on loopback with temporary secret files; no Docker.
"""

from __future__ import annotations

import contextlib
import hashlib
import http.client
import http.server
import importlib.util
import io
import json
import os
import pathlib
import tempfile
import threading
import time
import unittest
from collections.abc import Callable
from typing import ClassVar

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
GATE_PATH = ROOT / "infra/08-ai/crawl4ai/crawl4ai_gate.py"
COMPOSE = ROOT / "infra/08-ai/crawl4ai/docker-compose.yml"
MIDDLEWARE = ROOT / "infra/01-gateway/traefik/dynamic/middleware.yml"
SCHEMA = ROOT / "infra/09-platform-ops/service-integration/web-access-error.schema.json"

TOKENS = {"hermes": "h" * 32, "n8n": "n" * 32, "old": "o" * 32, "readonly": "r" * 32}
UPSTREAM_TOKEN = "u" * 32


def _load_gate():
    spec = importlib.util.spec_from_file_location("crawl4ai_gate", GATE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeCrawler(http.server.BaseHTTPRequestHandler):
    requests: ClassVar[list] = []
    # Returns (status, headers, payload), or None to hang.
    reply: ClassVar[Callable] = lambda body: None

    def log_message(self, format, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeCrawler.requests.append(
            {"headers": dict(self.headers), "body": body, "path": self.path}
        )
        answer = FakeCrawler.reply(body)
        if answer is None:
            time.sleep(3)
            return
        status, headers, payload = answer
        data = json.dumps(payload).encode()
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def page(
    url,
    status=200,
    markdown="x" * 2000,
    html="<html>ok</html>",
    headers=None,
    success=True,
):
    return {
        "url": url,
        "redirected_url": url,
        "status_code": status,
        "success": success,
        "markdown": {"raw_markdown": markdown},
        "html": html,
        "response_headers": headers or {},
        "error_message": None if success else "failed",
    }


class TrackingServer(http.server.ThreadingHTTPServer):
    """Keeps its request threads so a test can wait for them to finish."""

    def __init__(self, *args):
        super().__init__(*args)
        self.handlers = []

    def process_request(self, request, client_address):
        thread = threading.Thread(
            target=self.process_request_thread,
            args=(request, client_address),
            daemon=True,
        )
        self.handlers.append(thread)
        thread.start()

    def join_handlers(self, timeout=5.0):
        while self.handlers:
            self.handlers.pop().join(timeout)


class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gate = _load_gate()
        cls.tmp = tempfile.TemporaryDirectory()
        tmp = pathlib.Path(cls.tmp.name)
        cls.consumers = tmp / "consumers.json"
        cls.upstream_token = tmp / "upstream"
        cls.upstream_token.write_text(UPSTREAM_TOKEN + "\n")
        cls.crawler = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeCrawler)
        threading.Thread(target=cls.crawler.serve_forever, daemon=True).start()
        cls.gate.UPSTREAM_TOKEN_FILE = str(cls.upstream_token)
        cls.gate.UPSTREAM_HOST = "127.0.0.1"
        cls.gate.UPSTREAM_PORT = cls.crawler.server_address[1]
        cls.gate.load_consumers.__defaults__ = (str(cls.consumers),)
        cls.server = TrackingServer(("127.0.0.1", 0), cls.gate.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.schema = json.loads(SCHEMA.read_text())
        cls.stamp = time.time()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.crawler.shutdown()
        cls.tmp.cleanup()

    @classmethod
    def write_consumers(cls, revoke=(), missing=False):
        if missing:
            cls.consumers.unlink(missing_ok=True)
            return
        entries = [
            {
                "id": name,
                "token_sha256": hashlib.sha256(token.encode()).hexdigest(),
                "status": "revoked" if name in revoke else "active",
                "operations": [] if name == "readonly" else ["crawl"],
                "profiles": ["static"] if name == "n8n" else ["static", "render"],
            }
            for name, token in TOKENS.items()
        ]
        cls.consumers.write_text(json.dumps({"version": 1, "consumers": entries}))
        cls.stamp += 1  # a distinct mtime makes the gate reload, as a rotation would
        os.utime(cls.consumers, (cls.stamp, cls.stamp))

    def setUp(self):
        # The gate logs after it answers, so an earlier test's request can still
        # be writing its line when this one starts capturing.
        self.server.join_handlers()
        FakeCrawler.requests = []
        FakeCrawler.reply = lambda body: (
            200,
            {},
            {"success": True, "results": [page(u) for u in body["urls"]]},
        )
        self.gate._host_not_before.clear()
        self.gate._consumer_calls.clear()
        self.gate._pages_in_flight.clear()
        self.write_consumers(revoke=("old",))

    def call(
        self,
        body=None,
        token="hermes",
        method="POST",
        path="/crawl",
        headers=None,
        raw=None,
    ):
        host, port = self.server.server_address[:2]
        connection = http.client.HTTPConnection(host, port, timeout=10)
        data = (
            raw
            if raw is not None
            else (json.dumps(body).encode() if body is not None else b"")
        )
        sent = {"Content-Type": "application/json", "Content-Length": str(len(data))}
        if token:
            sent["Authorization"] = f"Bearer {TOKENS.get(token, token)}"
        sent.update(headers or {})
        connection.request(method, path, data, sent)
        response = connection.getresponse()
        payload = json.loads(response.read() or b"{}")
        connection.close()
        return response.status, payload, response

    def assert_error(self, payload, origin, failure):
        self.assertEqual(
            (origin, failure), (payload["error_origin"], payload["failure_class"])
        )
        props = self.schema["properties"]
        self.assertLessEqual(set(payload), set(props))
        self.assertIn(payload["error_origin"], props["error_origin"]["enum"])
        self.assertIn(payload["failure_class"], props["failure_class"]["enum"])
        for secret in (*TOKENS.values(), UPSTREAM_TOKEN):
            self.assertNotIn(secret, json.dumps(payload))

    # ingress authentication
    def test_missing_wrong_and_revoked_credentials_get_401(self):
        for token in (None, "x" * 32, "old"):
            status, payload, _ = self.call(
                {"urls": ["https://example.com/"]}, token=token
            )
            self.assertEqual(401, status)
            self.assert_error(payload, "ingress_auth", "AUTH_REQUIRED")
        self.assertEqual([], FakeCrawler.requests)

    def test_revocation_and_missing_file_apply_without_restart(self):
        self.assertEqual(200, self.call({"urls": ["https://example.com/"]})[0])
        self.write_consumers(revoke=("old", "hermes"))
        self.assertEqual(401, self.call({"urls": ["https://example.com/"]})[0])
        self.write_consumers(missing=True)
        status, payload, _ = self.call({"urls": ["https://example.com/"]})
        self.assertEqual(503, status)
        self.assert_error(payload, "local_policy", "SERVICE_UNAVAILABLE")

    # method, path and body policy
    def test_only_post_crawl_is_served(self):
        for method, path, code in (
            ("GET", "/crawl", 405),
            ("POST", "/monitor", 404),
            ("POST", "/token", 404),
            ("POST", "/crawl/stream", 404),
            ("POST", "/crawl?x=1", 404),
            ("POST", "//crawl", 404),
            ("POST", "/%63rawl", 404),
            ("POST", "/execute_js", 404),
            ("POST", "/config/dump", 404),
            ("POST", "/mcp/sse", 404),
        ):
            status, payload, _ = self.call(
                {"urls": ["https://example.com/"]}, method=method, path=path
            )
            self.assertEqual(code, status, path)
            self.assert_error(payload, "local_policy", "POLICY_DENIED")
        self.assertEqual([], FakeCrawler.requests)

    def test_consumer_without_the_operation_or_profile_is_refused(self):
        self.assertEqual(
            403, self.call({"urls": ["https://example.com/"]}, token="readonly")[0]
        )
        status, payload, _ = self.call(
            {"urls": ["https://example.com/"], "profile_id": "render"}, token="n8n"
        )
        self.assertEqual(403, status)
        self.assert_error(payload, "local_policy", "POLICY_DENIED")

    def test_caller_config_and_private_targets_are_refused(self):
        bodies = [
            {
                "urls": ["https://example.com/"],
                "hooks": {"hooks": [{"action": "set_headers"}]},
            },
            {
                "urls": ["https://example.com/"],
                "browser_config": {"headers": {"a": "b"}},
            },
            {"urls": ["https://example.com/"], "crawler_config": {"js_code": "1"}},
            {"urls": []},
            {"urls": ["https://example.com/"] * 2},
            {"urls": [f"https://e{i}.com/" for i in range(6)]},
        ] + [
            {"urls": [url]}
            for url in (
                "http://10.0.0.1/",
                "http://127.0.0.1/",
                "http://169.254.169.254/latest/",
                "http://localhost/",
                "http://[::1]/",
                "https://searxng.hy.home.arpa/",
                "http://crawl4ai:11235/",
                "https://example.com:8443/",
                "file:///etc/passwd",
                "https://user:pw@example.com/",
                "https://exa mple.com/",
                "http://192.168.0.1\\.example.com/",
                "http://192.168.0.1%2f.example.com/",
                "http://0x7f000001/",
                "http://127.1/",
                "http://0x7f.0.0.1/",
                "http://0177.0.0.1/",
                "http://10.1/",
                "https://host.123/",
            )
        ]
        for body in bodies:
            status, payload, _ = self.call(body)
            self.assertEqual(400, status, body)
            self.assert_error(payload, "local_policy", "POLICY_DENIED")
        for headers, raw in (
            ({"Content-Type": "text/plain"}, None),
            ({}, b"{" * 70000),
        ):
            status, _, _ = self.call(
                {"urls": ["https://example.com/"]}, headers=headers, raw=raw
            )
            self.assertIn(status, (413, 415))
        self.assertEqual([], FakeCrawler.requests)

    # upstream call
    def test_success_uses_only_the_gate_token_and_a_server_profile(self):
        status, payload, _ = self.call(
            {"urls": ["https://example.com/a"], "profile_id": "render"},
            headers={"X-Forwarded-User": "admin", "X-Consumer": "root"},
        )
        self.assertEqual(200, status)
        self.assertEqual("SUCCEEDED", payload["results"][0]["outcome"])
        self.assertEqual("x" * 2000, payload["results"][0]["markdown"])
        self.assertEqual("web-access-error/1", payload["error_contract"])
        [sent] = FakeCrawler.requests
        self.assertEqual("/crawl", sent["path"])
        self.assertEqual(f"Bearer {UPSTREAM_TOKEN}", sent["headers"]["Authorization"])
        self.assertNotIn("X-Forwarded-User", sent["headers"])
        self.assertNotIn("X-Consumer", sent["headers"])
        self.assertEqual({"urls", "crawler_config"}, set(sent["body"]))
        self.assertEqual(
            self.gate.PROFILES["render"]["crawler"],
            sent["body"]["crawler_config"]["params"],
        )

    def test_target_outcomes_are_classified(self):
        html_challenge = "<html><title>Just a moment...</title><script src=/cdn-cgi/challenge-platform/x>"
        cases = {
            "https://a.example/": (
                page(
                    "https://a.example/", markdown="Just a moment", html=html_challenge
                ),
                "upstream_target",
                "CHALLENGE_REQUIRED",
            ),
            "https://b.example/": (
                page("https://b.example/", 403, headers={"cf-mitigated": "challenge"}),
                "upstream_target",
                "CHALLENGE_REQUIRED",
            ),
            "https://c.example/": (
                page("https://c.example/", 401, headers={"WWW-Authenticate": "Basic"}),
                "upstream_target",
                "AUTH_REQUIRED",
            ),
            "https://d.example/": (
                page("https://d.example/", 403),
                "upstream_target",
                "UPSTREAM_BLOCKED",
            ),
            "https://e.example/": (
                page("https://e.example/", markdown="  "),
                "upstream_target",
                "EMPTY_UNCLASSIFIED",
            ),
        }
        FakeCrawler.reply = lambda body: (
            200,
            {},
            {"success": True, "results": [cases[u][0] for u in body["urls"]]},
        )
        status, payload, _ = self.call({"urls": list(cases)})
        self.assertEqual(200, status)
        for result in payload["results"]:
            _, origin, failure = cases[result["url"]]
            self.assertEqual("FAILED", result["outcome"])
            self.assert_error(result["error"], origin, failure)
            self.assertNotIn("markdown", result)

    def test_a_technical_page_mentioning_cloudflare_is_not_a_challenge(self):
        text = "Cloudflare challenge-platform docs " * 100
        FakeCrawler.reply = lambda body: (
            200,
            {},
            {
                "success": True,
                "results": [
                    page(body["urls"][0], markdown=text, html="<p>" + text + "</p>")
                ],
            },
        )
        result = self.call({"urls": ["https://docs.example/"]})[1]["results"][0]
        self.assertEqual("SUCCEEDED", result["outcome"])

    def test_target_429_sets_a_shared_cooldown(self):
        FakeCrawler.reply = lambda body: (
            200,
            {},
            {
                "success": True,
                "results": [page(body["urls"][0], 429, headers={"Retry-After": "120"})],
            },
        )
        _, payload, _ = self.call({"urls": ["https://slow.example/a"]})
        error = payload["results"][0]["error"]
        self.assert_error(error, "upstream_target", "UPSTREAM_RATE_LIMITED")
        self.assertEqual(120, error["retry_after_seconds"])
        status, payload, response = self.call(
            {"urls": ["https://slow.example/b"]}, token="n8n"
        )
        self.assertEqual(429, status)
        self.assert_error(payload, "upstream_target", "UPSTREAM_RATE_LIMITED")
        self.assertIsNotNone(response.getheader("Retry-After"))
        self.assertEqual(1, len(FakeCrawler.requests))

    def test_hostile_values_get_a_classified_answer(self):
        for body, code in (
            ({"urls": ["https://example.com/"], "profile_id": ["static"]}, 403),
            (None, 400),
        ):
            raw = b"[" * 60000 if body is None else None
            status, payload, _ = self.call(body, raw=raw)
            self.assertEqual(code, status)
            self.assert_error(payload, "local_policy", "POLICY_DENIED")
        status, _, _ = self.call(
            {"urls": ["https://example.com/"]}, headers={"Content-Length": "9" * 5000}
        )
        self.assertEqual(413, status)
        self.assertEqual(60, self.gate.parse_retry_after("9" * 5000))
        self.assertEqual([], FakeCrawler.requests)

    def test_a_replaced_consumer_file_with_the_same_mtime_is_reloaded(self):
        self.assertEqual(200, self.call({"urls": ["https://example.com/"]})[0])
        stamp = self.consumers.stat().st_mtime_ns
        replacement = self.consumers.with_suffix(".new")
        data = json.loads(self.consumers.read_text())
        for entry in data["consumers"]:
            entry["status"] = "revoked"
        replacement.write_text(json.dumps(data))
        os.utime(replacement, ns=(stamp, stamp))
        os.replace(replacement, self.consumers)
        self.assertEqual(401, self.call({"urls": ["https://example.com/"]})[0])

    def test_page_rate_and_in_flight_caps_refuse_without_queueing(self):
        gate = self.gate
        rate = gate.CONSUMER_RATE
        try:
            gate.CONSUMER_RATE = 3
            two = {"urls": ["https://r1.example/", "https://r2.example/"]}
            self.assertEqual(200, self.call(two)[0])  # 2 of 3 pages
            status, payload, _ = self.call(two)  # would be 4
            self.assertEqual(429, status)
            self.assert_error(payload, "local_policy", "DEFERRED")
            # another consumer has its own window
            self.assertEqual(200, self.call(two, token="n8n")[0])
        finally:
            gate.CONSUMER_RATE = rate
            gate._consumer_calls.clear()
        five = {"urls": [f"https://p{i}.example/" for i in range(5)]}
        try:
            gate._pages_in_flight["hermes"] = 1  # one page already running
            status, payload, response = self.call(five)  # 1 + 5 > 5 per consumer
            self.assertEqual(429, status)
            self.assertIsNotNone(response.getheader("Retry-After"))
            gate._pages_in_flight["hermes"] = 0
            gate._pages_in_flight["other"] = 6  # 6 + 5 > 10 in total
            self.assertEqual(429, self.call(five)[0])
            gate._pages_in_flight["other"] = 5
            self.assertEqual(200, self.call(five)[0])  # a full request still fits
        finally:
            gate._pages_in_flight.clear()
        self.assertEqual(3, len(FakeCrawler.requests))
        self.assertEqual({}, {k: v for k, v in gate._pages_in_flight.items() if v})
        self.assertEqual({}, gate._host_locks)  # idle host entries are evicted

    def test_a_deferred_attempt_still_counts_against_the_rate(self):
        gate = self.gate
        rate = gate.CONSUMER_RATE
        try:
            gate.CONSUMER_RATE = 2
            gate._host_not_before["cool.example"] = time.time() + 60
            self.assertEqual(429, self.call({"urls": ["https://cool.example/"]})[0])
            self.assertEqual(429, self.call({"urls": ["https://cool.example/"]})[0])
            status, payload, _ = self.call({"urls": ["https://other.example/"]})
            self.assertEqual(429, status)
            self.assert_error(payload, "local_policy", "DEFERRED")
        finally:
            gate.CONSUMER_RATE = rate
            gate._consumer_calls.clear()
        self.assertEqual([], FakeCrawler.requests)

    def test_retry_after_dates_and_bad_values_are_bounded(self):
        now = 1_000_000_000
        self.assertEqual(
            30, self.gate.parse_retry_after("Sun, 09 Sep 2001 01:47:10 GMT", now)
        )
        self.assertEqual(60, self.gate.parse_retry_after("soon", now))
        self.assertEqual(60, self.gate.parse_retry_after("0", now))
        self.assertEqual(3600, self.gate.parse_retry_after("999999", now))

    def test_unreachable_crawler_is_retryable_and_lost_reply_is_unknown(self):
        port = self.gate.UPSTREAM_PORT
        try:
            self.gate.UPSTREAM_PORT = 1
            status, payload, _ = self.call({"urls": ["https://example.com/"]})
            self.assertEqual(502, status)
            self.assert_error(payload, "network", "TRANSIENT_NETWORK")
        finally:
            self.gate.UPSTREAM_PORT = port
        FakeCrawler.reply = lambda body: None
        deadline = self.gate.PROFILES["static"]["deadline_seconds"]
        try:
            self.gate.PROFILES["static"]["deadline_seconds"] = 1
            status, payload, _ = self.call({"urls": ["https://example.com/"]})
        finally:
            self.gate.PROFILES["static"]["deadline_seconds"] = deadline
        self.assertEqual(504, status)
        self.assert_error(payload, "network", "UNKNOWN_OUTCOME")
        self.assertEqual(1, len(FakeCrawler.requests))  # never resent

    def test_crawler_refusing_the_gate_token_fails_closed(self):
        FakeCrawler.reply = lambda body: (401, {}, {"detail": "unauthorized"})
        status, payload, _ = self.call({"urls": ["https://example.com/"]})
        self.assertEqual(503, status)
        self.assert_error(payload, "local_policy", "SERVICE_UNAVAILABLE")

    def _gone(self, headers, requestline, body=b""):
        """Run one request through a handler whose client has disconnected."""

        class Gone(io.RawIOBase):
            writes = 0

            def write(self, data):
                Gone.writes += 1
                raise BrokenPipeError(32, "Broken pipe")

        handler = self.gate.Handler.__new__(self.gate.Handler)
        handler.command = requestline.split(" ")[0]
        handler.request_version, handler.requestline = "HTTP/1.1", requestline
        handler.headers, handler.rfile, handler.wfile = (
            headers,
            io.BytesIO(body),
            Gone(),
        )
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            handler._handle()  # must not raise
        return Gone.writes, err.getvalue().splitlines()

    def test_client_gone_logs_one_outcome_line(self):
        body = json.dumps({"urls": ["https://example.com/"]}).encode()
        headers = {
            "Authorization": f"Bearer {TOKENS['hermes']}",
            "Content-Type": "application/json",
            "Content-Length": str(len(body)),
        }
        writes, lines = self._gone(headers, "POST /crawl HTTP/1.1", body)
        self.assertEqual(1, writes)  # no second (error) response attempt
        self.assertEqual(1, len(lines), lines)
        self.assertRegex(
            lines[0],
            r"^[0-9a-f]{32} consumer=hermes status=499 class=CLIENT_CLOSED "
            r"ready_status=200 elapsed_ms=[0-9]+$",
        )
        self.assertNotIn("example.com", lines[0])

    def test_gateway_timeout_logs_profile_deadline_and_elapsed(self):
        FakeCrawler.reply = lambda body: None
        deadline = self.gate.PROFILES["static"]["deadline_seconds"]
        err = io.StringIO()
        try:
            self.gate.PROFILES["static"]["deadline_seconds"] = 1
            with contextlib.redirect_stderr(err):
                status, _, _ = self.call({"urls": ["https://example.com/"]})
                # The gate logs after it sends, so the line can trail the response.
                until = time.monotonic() + 2
                while "status=504" not in err.getvalue() and time.monotonic() < until:
                    time.sleep(0.01)
        finally:
            self.gate.PROFILES["static"]["deadline_seconds"] = deadline
        self.assertEqual(504, status)
        self.assertRegex(
            err.getvalue(),
            r"consumer=hermes status=504 origin=network class=UNKNOWN_OUTCOME "
            r"profile=static deadline_s=1 elapsed_ms=[0-9]+",
        )


class DeclarationTests(unittest.TestCase):
    def test_route_admits_only_post_crawl_without_retry(self):
        services = yaml.safe_load(COMPOSE.read_text())["services"]
        labels = services["crawl4ai-gate"]["labels"]
        self.assertEqual(
            "Host(`crawl4ai.${DEFAULT_URL}`) && Path(`/crawl`) && Method(`POST`)",
            labels["traefik.http.routers.crawl4ai-api.rule"],
        )
        chain = labels["traefik.http.routers.crawl4ai-api.middlewares"]
        self.assertTrue(chain.startswith("gateway-machine-chain@file"))
        self.assertNotIn("gateway-standard-chain", chain)
        machine = yaml.safe_load(MIDDLEWARE.read_text())["http"]["middlewares"][
            "gateway-machine-chain"
        ]
        # No retry or breaker on a non-idempotent POST; the shared chain also
        # strips a client's Forwarded header (owner 2026-12-12).
        self.assertEqual(
            ["req-rate-limit", "strip-forwarded"], machine["chain"]["middlewares"]
        )
        for name in ("crawl4ai", "crawl4ai-egress"):
            self.assertEqual("false", services[name]["labels"]["traefik.enable"])
        self.assertEqual(
            {"crawl4ai_net", "crawl4ai_ingress_net"},
            set(services["crawl4ai-gate"]["networks"]),
        )
        self.assertNotIn("ports", services["crawl4ai-gate"])
        # The upstream credential and the consumer hash list, nothing else.
        secrets = services["crawl4ai-gate"]["secrets"]
        self.assertEqual(2, len(secrets))
        self.assertIn("crawl4ai_api_token", secrets)
        self.assertIn("crawl4ai_allowed_consumers", secrets)


if __name__ == "__main__":
    unittest.main()
