"""SearXNG search gate behaviour against a fake SearXNG.

Runs the real gate handler on loopback; no Docker.
"""

from __future__ import annotations

import contextlib
import email.utils
import http.client
import http.server
import importlib.util
import io
import json
import math
import pathlib
import socket
import threading
import time
import unittest
from collections.abc import Callable
from typing import ClassVar
from urllib.parse import parse_qs, urlsplit

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
GATE_PATH = ROOT / "infra/08-ai/searxng/searxng_gate.py"
COMPOSE = ROOT / "infra/08-ai/searxng/docker-compose.yml"
SETTINGS = ROOT / "infra/08-ai/searxng/settings.yml"
MIDDLEWARE = ROOT / "infra/01-gateway/traefik/dynamic/middleware.yml"
SCHEMA = ROOT / "infra/09-platform-ops/service-integration/web-access-error.schema.json"

CONFIG = {
    "engines": [
        {"name": "bing", "categories": ["general", "web"], "enabled": True},
        {"name": "yahoo", "categories": ["general", "web"], "enabled": True},
        {"name": "wikidata", "categories": ["general"], "enabled": True},
        {"name": "old", "categories": ["general", "web"], "enabled": False},
    ]
}


def _load_gate():
    spec = importlib.util.spec_from_file_location("searxng_gate", GATE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def answer(results=(), unresponsive=(), **extra):
    return (
        200,
        {},
        {
            "query": "q",
            "results": [{"url": u, "title": u} for u in results],
            "answers": [],
            "infoboxes": [],
            "unresponsive_engines": [list(u) for u in unresponsive],
            **extra,
        },
    )


class FakeSearxng(http.server.BaseHTTPRequestHandler):
    searches: ClassVar[list] = []
    # Returns (status, headers, payload), or None to hang.
    reply: ClassVar[Callable] = lambda: None

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == "/config":
            status, headers, payload = 200, {}, CONFIG
        else:
            FakeSearxng.searches.append(
                {
                    "headers": dict(self.headers),
                    "query": parse_qs(urlsplit(self.path).query),
                }
            )
            result = FakeSearxng.reply()
            if result is None:
                time.sleep(3)
                return
            status, headers, payload = result
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gate = _load_gate()
        cls.upstream = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeSearxng)
        threading.Thread(target=cls.upstream.serve_forever, daemon=True).start()
        cls.gate.UPSTREAM_HOST = "127.0.0.1"
        cls.gate.UPSTREAM_PORT = cls.upstream.server_address[1]
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), cls.gate.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.schema = json.loads(SCHEMA.read_text())

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.upstream.shutdown()

    def setUp(self):
        FakeSearxng.searches = []
        FakeSearxng.reply = lambda: answer(["https://a.example/"])
        self.gate._buckets.clear()
        self.gate._in_flight.clear()
        self.gate._cooldown.update(until=0.0, body=None)
        self.gate._web_engines.update(at=0.0, names=frozenset())
        self.gate.DEADLINE_SECONDS = 15.0
        self.gate.UPSTREAM_PORT = self.upstream.server_address[1]
        # Most tests check the refusal itself, so admission does not wait.
        self.gate.ADMIT_WAIT_SECONDS = 0.0
        self.addCleanup(self.wait_idle)

    def call(self, path="/search?q=test&format=json", consumer="hermes", method="GET"):
        host, port = self.server.server_address[:2]
        conn = http.client.HTTPConnection(host, port, timeout=10)
        headers = {"X-Searxng-Consumer": consumer} if consumer else {}
        held = sum(self.gate._in_flight.values())
        conn.request(method, path, headers=headers)
        response = conn.getresponse()
        body = json.loads(response.read())
        conn.close()
        self.wait_idle(held=held)  # the next call must not find this slot taken
        return response.status, body, response.headers

    def assert_error(self, body, status, origin, failure):
        props = self.schema["properties"]
        self.assertEqual(status, body["http_status"])
        self.assertEqual(origin, body["error_origin"])
        self.assertEqual(failure, body["failure_class"])
        self.assertLessEqual(set(body), set(props))
        self.assertIn(origin, props["error_origin"]["enum"])
        self.assertIn(failure, props["failure_class"]["enum"])
        self.assertIn(body["stage"], props["stage"]["enum"])
        self.assertNotIn("test", json.dumps(body))  # never echoes the query

    def test_ingress_method_and_path_are_checked_before_searxng(self):
        status, body, _ = self.call(consumer=None)
        self.assertEqual(401, status)
        self.assert_error(body, 401, "ingress_auth", "AUTH_REQUIRED")
        status, body, _ = self.call(consumer="bad name")
        self.assertEqual(401, status)
        status, body, _ = self.call(method="POST")
        self.assert_error(body, 405, "local_policy", "POLICY_DENIED")
        for path in ("/", "/config", "/stats", "/search/../config", "//search?q=x"):
            status, body, _ = self.call(path=path)
            self.assertEqual(404, status, path)
        self.assertEqual([], FakeSearxng.searches)

    def test_only_allowed_parameters_reach_searxng(self):
        status, _body, _ = self.call(
            "/search?q=test&format=json&engines=duckduckgo&categories=images"
            "&pageno=2&language=ko-KR&time_range=week&safesearch=1&theme=simple"
        )
        self.assertEqual(200, status)
        [sent] = FakeSearxng.searches
        self.assertEqual(
            {
                "q": ["test"],
                "format": ["json"],
                "categories": ["general"],
                "pageno": ["2"],
                "language": ["ko-KR"],
                "time_range": ["week"],
                "safesearch": ["1"],
            },
            sent["query"],
        )
        self.assertNotIn("X-Searxng-Consumer", sent["headers"])
        self.assertNotIn("Accept-Language", sent["headers"])
        for path in (
            "/search?format=json",
            "/search?q=&format=json",
            "/search?q=a&q=b",
            "/search?q=test&format=html",
            "/search?q=test&pageno=9",
            "/search?q=" + "x" * 401,
        ):
            status, _body, _ = self.call(path)
            self.assertEqual(400, status, path)
        self.assertEqual(1, len(FakeSearxng.searches))

    def test_success_partial_and_true_zero_are_distinct(self):
        status, body, _ = self.call()
        self.assertEqual(
            (200, "SUCCEEDED", []),
            (status, body["search_status"], body["engine_failures"]),
        )
        self.assertEqual("web-access-error/1", body["error_contract"])
        self.assertEqual(["https://a.example/"], [r["url"] for r in body["results"]])
        FakeSearxng.reply = lambda: answer(
            ["https://a.example/"], [("yahoo", "Suspended: too many requests")]
        )
        status, body, _ = self.call()
        self.assertEqual("PARTIAL_SUCCESS", body["search_status"])
        self.assertEqual(
            [
                {
                    "engine": "yahoo",
                    "failure_class": "UPSTREAM_RATE_LIMITED",
                    "suspended": True,
                }
            ],
            body["engine_failures"],
        )
        # A web engine (bing) answered with nothing, and only wikidata and yahoo
        # failed: a real zero, not an engine failure.
        FakeSearxng.reply = lambda: answer(
            [], [("wikidata", "timeout"), ("yahoo", "CAPTCHA")]
        )
        status, body, _ = self.call()
        self.assertEqual((200, "NO_RESULTS"), (status, body["search_status"]))

    def test_every_web_engine_failing_is_an_error_with_a_cooldown(self):
        FakeSearxng.reply = lambda: answer(
            [],
            [("bing", "access denied"), ("yahoo", "CAPTCHA"), ("wikidata", "timeout")],
        )
        status, body, headers = self.call()
        self.assertEqual(503, status)
        self.assert_error(body, 503, "upstream_engine", "CHALLENGE_REQUIRED")
        self.assertEqual("engine", body["stage"])
        self.assertEqual(3600, body["retry_after_seconds"])
        self.assertEqual("3600", headers["Retry-After"])
        self.assertRegex(body["retry_not_before"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        # Until the cooldown ends no search reaches SearXNG.
        status, body, headers = self.call()
        self.assertEqual(503, status)
        self.assertEqual("CHALLENGE_REQUIRED", body["failure_class"])
        self.assertLessEqual(int(headers["Retry-After"]), 3600)
        self.assertEqual(1, len(FakeSearxng.searches))
        # After it ends the next search is the single probe.
        self.gate._cooldown["until"] = 0.0
        FakeSearxng.reply = lambda: answer(["https://b.example/"])
        status, body, _ = self.call()
        self.assertEqual((200, "SUCCEEDED"), (status, body["search_status"]))

    def test_query_syntax_cannot_steer_engines_or_the_cooldown(self):
        # SearXNG parses these anywhere in q: a forced engine timeout could make
        # every engine fail and start the shared cooldown for other consumers.
        for q in (
            "%3C1+test",
            "test+%3C850",
            "%21images+test",
            "test+%21%21g",
            "%21%21+test",
        ):
            status, body, _ = self.call(f"/search?q={q}&format=json")
            self.assertEqual(400, status, q)
            self.assertEqual("query syntax token", body["detail"])
        self.assertEqual([], FakeSearxng.searches)
        # TimeoutParser uses str.isdigit(), so Unicode digits count too.
        for token in ("<\u0661", "<\uff13", "<850", "!", "!!", "!wp"):
            self.assertTrue(self.gate.is_query_syntax(token), token)
        for token in ("<vector>", "<1a", "hello!", ":hover"):
            self.assertFalse(self.gate.is_query_syntax(token), token)
        for q in ("C%2B%2B+%3Cvector%3E", "hello%21", "css+%3Ahover"):
            self.assertEqual(200, self.call(f"/search?q={q}&format=json")[0], q)

    def test_timeouts_alone_never_block_other_consumers(self):
        FakeSearxng.reply = lambda: answer(
            [], [("bing", "timeout"), ("yahoo", "HTTP error")]
        )
        status, body, headers = self.call()
        self.assertEqual(503, status)
        self.assert_error(body, 503, "upstream_engine", "UPSTREAM_UNAVAILABLE")
        self.assertEqual("30", headers["Retry-After"])
        FakeSearxng.reply = lambda: answer(["https://a.example/"])
        self.assertEqual(200, self.call(consumer="openclaw")[0])
        self.assertEqual(2, len(FakeSearxng.searches))

    def test_mixed_refusal_and_timeout_does_not_block_others(self):
        FakeSearxng.reply = lambda: answer(
            [], [("bing", "CAPTCHA"), ("yahoo", "timeout")]
        )
        status, body, _ = self.call()
        self.assertEqual(503, status)
        self.assertEqual("CHALLENGE_REQUIRED", body["failure_class"])
        FakeSearxng.reply = lambda: answer(["https://a.example/"])
        self.assertEqual(200, self.call(consumer="openclaw")[0])

    def test_rate_limited_engines_wait_their_suspension(self):
        FakeSearxng.reply = lambda: answer(
            [], [("bing", "too many requests"), ("yahoo", "Suspended: timeout")]
        )
        _status, body, headers = self.call()
        self.assert_error(body, 503, "upstream_engine", "UPSTREAM_RATE_LIMITED")
        self.assertEqual("180", headers["Retry-After"])

    def test_internal_refusals_are_not_engine_failures(self):
        # Five calls; the budget is not under test here.
        self._limits(LIMITS={"*": (60, 10, 3), "hermes": (60, 10, 2)})
        FakeSearxng.reply = lambda: (403, {}, b"Forbidden")
        status, body, _ = self.call()
        self.assert_error(body, 403, "local_policy", "POLICY_DENIED")
        stamp = email.utils.formatdate(time.time() + 120, usegmt=True)
        for value, low, high in (("30", 30, 30), (stamp, 110, 121)):
            FakeSearxng.reply = lambda value=value: (429, {"Retry-After": value}, b"{}")
            status, body, _headers = self.call()
            self.assertEqual(429, status)
            self.assert_error(body, 429, "local_policy", "DEFERRED")
            self.assertTrue(low <= body["retry_after_seconds"] <= high, body)
        FakeSearxng.reply = lambda: (500, {}, b"boom")
        _status, body, _ = self.call()
        self.assert_error(body, 503, "local_policy", "SERVICE_UNAVAILABLE")
        FakeSearxng.reply = lambda: (200, {}, b"<html>not json</html>")
        _status, body, _ = self.call()
        self.assert_error(body, 503, "local_policy", "SERVICE_UNAVAILABLE")

    def test_retry_after_parsing_is_bounded(self):
        parse = self.gate.retry_after_seconds
        self.assertEqual(1, parse("0"))
        self.assertEqual(3600, parse("999999999"))
        self.assertIsNone(parse("soon"))
        self.assertIsNone(parse("9" * 20))
        self.assertEqual(
            1, parse(email.utils.formatdate(time.time() - 60, usegmt=True))
        )

    def test_network_failures_are_transient_and_never_retried(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.gate.UPSTREAM_PORT = sock.getsockname()[1]
        _status, body, _ = self.call()
        self.assert_error(body, 502, "network", "TRANSIENT_NETWORK")
        self.gate.UPSTREAM_PORT = self.upstream.server_address[1]
        self.gate._web_engines.update(at=time.monotonic(), names=frozenset({"bing"}))
        self.gate.DEADLINE_SECONDS = 1.0
        FakeSearxng.reply = lambda: None
        _status, body, _ = self.call()
        self.assert_error(body, 504, "network", "TRANSIENT_NETWORK")
        self.assertEqual(1, len(FakeSearxng.searches))

    def test_owner_limits_split_seven_four_four_under_fifteen(self):
        # Owner decision 2026-12-06 (D-AGENT J) & 2026-12-27 retirement: hermes 7, n8n 4 and one
        # agent pool of 4 inside the unchanged global 15 a minute.
        limits = self.gate.LIMITS
        self.assertEqual((15, 6, 3), self.gate.TOTAL)
        self.assertEqual(self.gate.TOTAL, limits["*"])
        self.assertEqual((7, 3, 1), limits["hermes"])
        self.assertNotIn("openclaw", limits)
        self.assertEqual((4, 2, 1), limits["n8n"])
        self.assertEqual((4, 2, 1), limits["agents"])
        self.assertEqual(
            limits["*"][0],
            limits["hermes"][0] + limits["n8n"][0] + limits["agents"][0],
        )

    def test_n8n_has_an_explicit_share(self):
        # Owner decision 2026-12-11 (v20 D-TUNE): n8n gets its own named share
        # equal to the former fallback, still capped by the global bucket.
        self.assertEqual((4, 2, 1), self.gate.LIMITS["n8n"])
        self.assertIn("n8n", self.gate.SHARES)

    def test_agent_users_share_one_pool(self):
        # claude-a/b and codex-a/b are separate Basic users but one budget.
        self.assertEqual(
            {"claude-a", "claude-b", "codex-a", "codex-b"},
            {name for name, pool in self.gate.POOLS.items() if pool == "agents"},
        )
        _rate, burst, _ = self.gate.LIMITS["agents"]
        users = ["claude-a", "codex-b", "claude-b", "codex-a"]
        for name in users[:burst]:
            self.assertEqual(200, self.call(consumer=name)[0])
            self.wait_idle()
        _status, body, _ = self.call(consumer=users[burst])
        self.assertEqual("consumer_rate", body["detail"])
        self.assertEqual(200, self.call(consumer="hermes")[0])  # other shares untouched
        self.assertEqual({}, self.wait_idle())

    def test_consumer_budget_burst_rate_and_concurrency(self):
        rate, burst, _ = self.gate.LIMITS["hermes"]
        for _ in range(burst):
            self.assertEqual(200, self.call()[0])
            self.wait_idle()
        _status, body, headers = self.call()
        self.assert_error(body, 429, "local_policy", "DEFERRED")
        self.assertEqual(0, body["attempt_count"])
        self.assertIn(
            int(headers["Retry-After"]),
            {math.ceil(60 / rate) - 1, math.ceil(60 / rate)},
        )
        self.assertEqual("consumer_rate", body["detail"])
        self.assertEqual(body["diagnostic_id"], headers["X-Diagnostic-Id"])
        self.assertEqual(200, self.call(consumer="n8n")[0])  # its own budget
        self.assertEqual(burst + 1, len(FakeSearxng.searches))
        # Concurrency: two hung searches hold the slots; a third is deferred.
        self.gate._buckets.clear()
        self.gate.DEADLINE_SECONDS = 2.0
        FakeSearxng.reply = lambda: None
        threads = [threading.Thread(target=self.call) for _ in range(2)]
        for thread in threads:
            thread.start()
        time.sleep(0.5)
        _status, body, headers = self.call()
        self.assert_error(body, 429, "local_policy", "DEFERRED")
        self.assertEqual("1", headers["Retry-After"])
        self.assertEqual("consumer_concurrency", body["detail"])
        for thread in threads:
            thread.join()
        self.assertEqual({}, self.wait_idle())

    def wait_idle(self, timeout=5.0, held=0):
        # The gate releases a slot after it has sent the response, so a caller
        # can see the answer a moment before the slot is free.
        end = time.monotonic() + timeout
        while sum(self.gate._in_flight.values()) > held and time.monotonic() < end:
            time.sleep(0.02)
        return dict(self.gate._in_flight)

    def test_global_bucket_caps_every_consumer_together(self):
        self._limits(LIMITS={"*": (60, 2, 3), "hermes": (60, 2, 2), "n8n": (60, 2, 1)})
        self.assertEqual(200, self.call()[0])
        self.assertEqual(200, self.call()[0])
        _status, body, _ = self.call(consumer="n8n")
        self.assert_error(body, 429, "local_policy", "DEFERRED")
        self.assertEqual("global_rate", body["detail"])

    def test_global_concurrency_is_shared(self):
        self._limits(
            LIMITS={"*": (600, 10, 1), "hermes": (600, 5, 2), "n8n": (600, 5, 1)}
        )
        self.gate.DEADLINE_SECONDS = 2.0
        FakeSearxng.reply = lambda: None
        hung = threading.Thread(target=self.call)
        hung.start()
        time.sleep(0.5)
        _status, body, _ = self.call(consumer="n8n")
        self.assert_error(body, 429, "local_policy", "DEFERRED")
        self.assertEqual("global_concurrency", body["detail"])
        hung.join()
        self.assertEqual({}, self.wait_idle())

    def test_legacy_and_other_users_get_the_fallback_share(self):
        # searxng-api is kept for the switch; it can never exceed 6 a minute.
        _rate, burst, _ = self.gate.LIMITS["n8n"]
        for name in ("searxng-api", "someone-else"):
            for _ in range(burst):
                self.assertEqual(200, self.call(consumer=name)[0])
                self.wait_idle()
            _status, body, _ = self.call(consumer=name)
            self.assertEqual("consumer_rate", body["detail"])
            self.wait_idle()
            self.gate._buckets.clear()

    def test_refusals_log_the_wait(self):
        self._limits(
            LIMITS={"*": (1, 1, 3), "hermes": (1, 1, 2)}, ADMIT_WAIT_SECONDS=0.3
        )
        self.assertEqual(200, self.call()[0])
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            _status, body, _ = self.call()
            # The gate logs after it sends, so the line can trail the response.
            until = time.monotonic() + 2
            while (
                body["diagnostic_id"] not in log.getvalue() and time.monotonic() < until
            ):
                time.sleep(0.01)
        line = next(
            x for x in log.getvalue().splitlines() if body["diagnostic_id"] in x
        )
        self.assertIn("status=429", line)
        waited = int(line.split("waited_ms=")[1].split()[0])
        self.assertGreaterEqual(waited, 250)

    def _limits(self, **values):
        for name, value in values.items():
            self.addCleanup(setattr, self.gate, name, getattr(self.gate, name))
            setattr(self.gate, name, value)

    def test_admission_waits_for_the_next_token(self):
        # Three jobs that start together are paced, not refused: the second
        # search waits for the bucket to refill instead of getting 429.
        self._limits(
            LIMITS={"*": (60, 6, 3), "hermes": (60, 1, 2)}, ADMIT_WAIT_SECONDS=3.0
        )
        self.assertEqual(200, self.call()[0])
        started = time.monotonic()
        status, body, headers = self.call()
        self.assertEqual(200, status, body)
        self.assertGreaterEqual(time.monotonic() - started, 0.5)
        self.assertEqual(body["diagnostic_id"], headers["X-Diagnostic-Id"])
        self.assertEqual(2, len(FakeSearxng.searches))  # one upstream call each

    def test_admission_waits_for_a_free_slot(self):
        self._limits(
            LIMITS={"*": (60, 6, 3), "hermes": (60, 4, 1)}, ADMIT_WAIT_SECONDS=3.0
        )

        def slow():
            time.sleep(1.0)
            return answer(["https://a.example/"])

        FakeSearxng.reply = slow
        first = threading.Thread(target=self.call)
        first.start()
        time.sleep(0.3)
        status, body, _ = self.call()
        first.join()
        self.assertEqual(200, status, body)
        self.assertEqual({}, self.wait_idle())

    def test_admission_wait_is_bounded_and_names_the_limit(self):
        self._limits(
            LIMITS={"*": (60, 6, 3), "hermes": (1, 1, 2)}, ADMIT_WAIT_SECONDS=0.5
        )
        self.assertEqual(200, self.call()[0])
        started = time.monotonic()
        _status, body, headers = self.call()
        waited = time.monotonic() - started
        self.assert_error(body, 429, "local_policy", "DEFERRED")
        self.assertEqual("consumer_rate", body["detail"])
        self.assertTrue(0.4 <= waited < 3.0, waited)
        self.assertEqual(str(body["retry_after_seconds"]), headers["Retry-After"])

    def test_waiters_are_capped(self):
        # A full queue refuses at once rather than parking more threads.
        self._limits(
            LIMITS={"*": (60, 6, 3), "hermes": (1, 1, 2)},
            ADMIT_WAIT_SECONDS=30.0,
            MAX_WAITERS=0,
        )
        self.assertEqual(200, self.call()[0])
        started = time.monotonic()
        _status, body, _ = self.call()
        self.assert_error(body, 429, "local_policy", "DEFERRED")
        self.assertEqual("admission_queue_full", body["detail"])
        self.assertLess(time.monotonic() - started, 15)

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
        writes, lines = self._gone(
            {"X-Searxng-Consumer": "hermes"}, "GET /search?q=test&format=json HTTP/1.1"
        )
        self.assertEqual(1, writes)  # no second (error) response attempt
        self.assertEqual(1, len(lines), lines)
        self.assertRegex(
            lines[0],
            r"^[0-9a-f]{32} consumer=hermes status=499 class=CLIENT_CLOSED "
            r"ready_status=200 elapsed_ms=[0-9]+$",
        )
        writes, lines = self._gone({}, "GET /search?q=test&format=json HTTP/1.1")
        self.assertEqual((1, 1), (writes, len(lines)), lines)
        self.assertIn("status=499 class=CLIENT_CLOSED ready_status=401", lines[0])
        self.assertNotIn("q=test", lines[0])

    def test_cooldown_times_mirror_searxng_suspension(self):
        suspended = yaml.safe_load(SETTINGS.read_text())["search"]["suspended_times"]
        retry = self.gate.RETRY_AFTER
        self.assertEqual(suspended["SearxEngineCaptcha"], retry["CHALLENGE_REQUIRED"])
        self.assertEqual(
            suspended["SearxEngineTooManyRequests"], retry["UPSTREAM_RATE_LIMITED"]
        )
        self.assertEqual(
            suspended["SearxEngineAccessDenied"], retry["UPSTREAM_BLOCKED"]
        )


class DeclarationTests(unittest.TestCase):
    def test_compose_runs_the_gate_without_secrets_or_host_ports(self):
        services = yaml.safe_load(COMPOSE.read_text())["services"]
        gate = services["searxng-gate"]
        self.assertEqual(["searxng"], gate["profiles"])
        self.assertEqual("65534:65534", gate["user"])
        self.assertNotIn("ports", gate)
        self.assertNotIn("secrets", gate)
        self.assertEqual(
            {
                "searxng_api_ingress_net": {"ipv4_address": "10.250.55.2"},
                "search_net": {},
            },
            gate["networks"],
        )
        self.assertEqual(["./searxng_gate.py:/app/searxng_gate.py:ro"], gate["volumes"])
        self.assertNotIn(
            "traefik.http.routers.searxng-api.rule", services["searxng"]["labels"]
        )
        labels = gate["labels"]
        self.assertEqual(
            "searxng-gate", labels["traefik.http.routers.searxng-api.service"]
        )
        self.assertEqual(
            "gateway-machine-chain@file,searxng-api-auth@file",
            labels["traefik.http.routers.searxng-api.middlewares"],
        )
        self.assertEqual(
            "8080",
            labels["traefik.http.services.searxng-gate.loadbalancer.server.port"],
        )

    def test_basic_auth_names_the_consumer_and_drops_the_credential(self):
        middlewares = yaml.safe_load(MIDDLEWARE.read_text())["http"]["middlewares"]
        auth = middlewares["searxng-api-auth"]["basicAuth"]
        self.assertEqual("X-Searxng-Consumer", auth["headerField"])
        self.assertIs(True, auth["removeHeader"])


if __name__ == "__main__":
    unittest.main()
