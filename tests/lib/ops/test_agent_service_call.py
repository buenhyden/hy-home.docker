import io
import json
import os
import ssl
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from email.message import Message
from pathlib import Path

from scripts.lib.ops import agent_service_call as svc

TOKEN = "t" * 40


class Response:
    def __init__(self, status, body=b"{}", headers=None):
        self.status, self._body = status, body
        self.headers = headers or {}

    def read(self, _limit):
        return self._body


class Opener:
    """Records requests; replays scripted outcomes."""

    def __init__(self, *outcomes):
        self.outcomes, self.requests = list(outcomes), []

    def open(self, request, timeout):
        self.requests.append((request, timeout))
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        if outcome.status >= 300:
            headers = Message()
            for key, value in outcome.headers.items():
                headers[key] = value
            raise urllib.error.HTTPError(
                request.full_url,
                outcome.status,
                "x",
                headers,
                io.BytesIO(outcome._body),
            )
        return outcome


def budget(limit=10, used=0):
    handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump({"limit": limit, "used": used, "exhausted": False}, handle)
    handle.close()
    return svc.Budget(handle.name)


class Build(unittest.TestCase):
    def test_only_fixed_origins(self):
        hosts = {o for o, _ in svc.ORIGINS.values()}
        self.assertTrue(all(h.endswith(".hy.home.arpa") for h in hosts))
        self.assertEqual(svc.ALLOWED_ORIGINS, hosts | {"https://api.firecrawl.dev"})
        with self.assertRaises(svc.CallError):
            svc.build(
                "firecrawl",
                "scrape",
                {"url": "u"},
                TOKEN,
                origin="https://evil.example",
            )
        with self.assertRaises(svc.CallError):
            svc.build("searxng", "search", {"q": "x"}, "u:p", origin=svc.CLOUD_ORIGIN)

    def test_refuses_unknown_and_extra(self):
        for args in [
            ("firecrawl", "delete", {}, TOKEN),
            ("searxng", "search", {"q": "x", "engines": "google"}, "u:p"),
            ("crawl4ai", "crawl", {"urls": ["u"], "profile_id": "stealth"}, TOKEN),
            ("firecrawl", "status", {"job_id": "../admin"}, TOKEN),
            ("searxng", "search", {"q": "x"}, "no-colon"),
            ("firecrawl", "scrape", {"url": "u"}, ""),
            ("firecrawl", "scrape", {"url": "x" * 40000}, TOKEN),
        ]:
            with self.assertRaises(svc.CallError, msg=args[:2]):
                svc.build(*args)

    def test_shapes(self):
        request, timeout = svc.build("searxng", "search", {"q": "a b"}, "u:p")
        self.assertEqual(
            request.full_url, "https://searxng.hy.home.arpa/search?format=json&q=a+b"
        )
        self.assertTrue(request.get_header("Authorization").startswith("Basic "))
        request, timeout = svc.build(
            "firecrawl", "scrape", {"url": "https://example.com/"}, TOKEN
        )
        self.assertEqual((request.get_method(), timeout), ("POST", 80))
        crawl, _ = svc.build(
            "firecrawl", "crawl", {"url": "https://example.com/"}, TOKEN
        )
        self.assertTrue(crawl.get_header("Idempotency-key"))
        _, render = svc.build(
            "crawl4ai", "crawl", {"urls": ["u"], "profile_id": "render"}, TOKEN
        )
        self.assertEqual(render, 50)

    def test_opener_has_no_proxy_or_redirect(self):
        names = {type(h).__name__ for h in svc.opener(None).handlers}
        self.assertIn("_NoRedirect", names)
        self.assertNotIn("HTTPRedirectHandler", names)


class Call(unittest.TestCase):
    def test_typed_outcomes_and_single_attempt(self):
        cases = [
            (Response(200, b'{"ok":1}', {"X-Diagnostic-Id": "d1"}), "OK"),
            (Response(302), "REDIRECT_REFUSED"),
            (Response(401), "AUTH_REFUSED"),
            (Response(429, headers={"Retry-After": "3"}), "RATE_LIMITED"),
            (Response(504), "UNKNOWN_OUTCOME"),
            (TimeoutError(), "UNKNOWN_OUTCOME"),
            (urllib.error.URLError(ConnectionRefusedError()), "TRANSIENT_NETWORK"),
            (urllib.error.URLError(ssl.SSLError("bad ca")), "TLS_REFUSED"),
        ]
        for outcome, expected in cases:
            http = Opener(outcome)
            result = svc.call("firecrawl", "scrape", {"url": "u"}, TOKEN, http)
            self.assertEqual(result["outcome"], expected)
            self.assertEqual(len(http.requests), 1)
        self.assertEqual(
            svc.call(
                "firecrawl",
                "scrape",
                {"url": "u"},
                TOKEN,
                Opener(Response(429, headers={"Retry-After": "3"})),
            )["retry_after"],
            "3",
        )

    def test_sso_page_is_not_passed_on(self):
        result = svc.call(
            "searxng", "search", {"q": "x"}, "u:p", Opener(Response(200, b"<html>"))
        )
        self.assertIsNone(result["body"])

    def test_credential_never_in_result(self):
        result = svc.call(
            "firecrawl", "scrape", {"url": "u"}, TOKEN, Opener(Response(200, b"{}"))
        )
        self.assertNotIn(TOKEN, json.dumps(result))


class CloudFallback(unittest.TestCase):
    def cloud(self, http, public=True, b=None):
        return ("cloudkey" * 5, http, b or budget(), public)

    def test_gate_is_always_first(self):
        gate, cloud = Opener(Response(200)), Opener()
        result = svc.call(
            "firecrawl", "scrape", {"url": "u"}, TOKEN, gate, cloud=self.cloud(cloud)
        )
        self.assertEqual((result["route"], cloud.requests), ("self-hosted", []))
        self.assertTrue(
            gate.requests[0][0].full_url.startswith("https://firecrawl.hy.home.arpa")
        )

    def test_falls_back_only_on_unavailability(self):
        for outcome in [
            urllib.error.URLError(ConnectionRefusedError()),
            Response(503),
            Response(500),
        ]:
            cloud = Opener(Response(200))
            result = svc.call(
                "firecrawl",
                "scrape",
                {"url": "u"},
                TOKEN,
                Opener(outcome),
                cloud=self.cloud(cloud),
            )
            self.assertEqual(result["route"], "cloud-fallback")
            self.assertTrue(
                cloud.requests[0][0].full_url.startswith(
                    "https://api.firecrawl.dev/v2/scrape"
                )
            )
        for outcome in [
            Response(401),
            Response(403),
            Response(429),
            Response(504),
            TimeoutError(),
            Response(400),
        ]:
            cloud = Opener()
            result = svc.call(
                "firecrawl",
                "scrape",
                {"url": "u"},
                TOKEN,
                Opener(outcome),
                cloud=self.cloud(cloud),
            )
            self.assertEqual(
                (result["route"], cloud.requests), ("self-hosted", []), outcome
            )

    def test_no_cloud_for_private_jobs_or_other_services(self):
        cloud = Opener()
        result = svc.call(
            "firecrawl",
            "scrape",
            {"url": "u"},
            TOKEN,
            Opener(Response(503)),
            cloud=self.cloud(cloud, public=False),
        )
        self.assertEqual((result["cloud"], cloud.requests), ("SKIPPED_PRIVATE", []))
        for service, op, payload, cred in [
            ("firecrawl", "crawl", {"url": "u"}, TOKEN),
            ("crawl4ai", "crawl", {"urls": ["u"]}, TOKEN),
        ]:
            svc.call(
                service,
                op,
                payload,
                cred,
                Opener(Response(503)),
                cloud=self.cloud(cloud),
            )
        self.assertEqual(cloud.requests, [])

    def test_budget_guard_and_payment_required(self):
        b = budget(limit=10, used=8)  # 90% margin: 9 allowed, 8+2 refused
        cloud = Opener()
        result = svc.call(
            "firecrawl",
            "search",
            {"query": "q"},
            TOKEN,
            Opener(Response(503)),
            cloud=self.cloud(cloud, b=b),
        )
        self.assertEqual((result["cloud"], cloud.requests), ("SKIPPED_BUDGET", []))
        b = budget(limit=100)
        cloud = Opener(Response(402))
        result = svc.call(
            "firecrawl",
            "scrape",
            {"url": "u"},
            TOKEN,
            Opener(Response(503)),
            cloud=self.cloud(cloud, b=b),
        )
        self.assertEqual(result["outcome"], "PAYMENT_REQUIRED")
        self.assertTrue(svc.Budget(b.path).state["exhausted"])
        cloud = Opener()
        result = svc.call(
            "firecrawl",
            "scrape",
            {"url": "u"},
            TOKEN,
            Opener(Response(503)),
            cloud=self.cloud(cloud, b=svc.Budget(b.path)),
        )
        self.assertEqual((result["cloud"], cloud.requests), ("SKIPPED_BUDGET", []))

    def test_budget_records_without_query_text(self):
        b = budget(limit=100)
        svc.call(
            "firecrawl",
            "search",
            {"query": "secret topic"},
            TOKEN,
            Opener(Response(503)),
            cloud=self.cloud(Opener(Response(200)), b=b),
        )
        state = svc.Budget(b.path).state
        self.assertEqual(state["used"], 2)
        self.assertNotIn("secret topic", json.dumps(state))


class Cli(unittest.TestCase):
    def run_cli(self, *args, env_ca=None):
        root = Path(__file__).resolve().parents[3]
        env = {k: v for k, v in os.environ.items() if k != "HYHOME_CA_FILE"}
        with tempfile.NamedTemporaryFile("w", delete=False) as cred:
            cred.write(TOKEN)
        return subprocess.run(
            [
                sys.executable,
                "scripts/operations/agent-service-call.py",
                *args,
                "--credential-file",
                cred.name,
            ],
            check=False,
            cwd=root,
            env=env,
            input='{"url": "u"}',
            capture_output=True,
            text=True,
        )

    def test_refuses_without_home_ca_and_never_prints_the_credential(self):
        done = self.run_cli("firecrawl", "scrape")
        self.assertEqual(done.returncode, 2)
        self.assertEqual(json.loads(done.stdout)["outcome"], "REFUSED_LOCAL")
        self.assertNotIn(TOKEN, done.stdout + done.stderr)

    def test_refuses_unknown_operation_before_sending(self):
        done = self.run_cli("firecrawl", "admin", "--ca-file", "/nonexistent")
        self.assertEqual(done.returncode, 2)
        self.assertNotIn(TOKEN, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
