import datetime
import io
import json
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
from email.message import Message
from http.client import IncompleteRead, RemoteDisconnected
from pathlib import Path

from scripts.lib.ops import agent_service_call as svc

TOKEN = "t" * 40
PAGE = {"url": "https://example.com/"}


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


NOW = datetime.datetime(2026, 12, 10, 12, 0, tzinfo=datetime.UTC)


def ledger(limit=10, used=0, **extra):
    calls = []
    if used:  # an earlier confirmed call holds the used credits
        calls.append(
            {
                "request_id": "earlier",
                "at": "2026-12-01T00:00:00+00:00",
                "operation": "scrape",
                "operation_hash": "0" * 64,
                "max_cost": used,
                "state": "CONFIRMED",
                "cost": used,
            }
        )
    return {
        "account": "firecrawl-cloud:agents",
        "unit": "credits",
        "policy_version": svc.POLICY_VERSION,
        "period_start": "2026-12-01T00:00:00+00:00",
        "period_end": "2027-01-01T00:00:00+00:00",
        "limit": limit,
        "used": used,
        "exhausted": False,
        "calls": calls,
        **extra,
    }


def budget(limit=10, used=0, now=NOW, **extra):
    handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump(ledger(limit, used, **extra), handle)
    handle.close()
    return svc.Budget(handle.name, now=lambda: now)


def where(request):
    parts = urllib.parse.urlsplit(request.full_url)
    return parts.scheme, parts.hostname, parts.path


def state(b):
    with open(b.path, encoding="utf-8") as handle:
        return json.load(handle)


class Build(unittest.TestCase):
    def test_only_fixed_origins(self):
        hosts = {o for o, _ in svc.ORIGINS.values()}
        self.assertTrue(all(h.endswith(".hy.home.arpa") for h in hosts))
        self.assertEqual(svc.ALLOWED_ORIGINS, hosts | {"https://api.firecrawl.dev"})
        with self.assertRaises(svc.CallError):
            svc.build("firecrawl", "scrape", PAGE, TOKEN, origin="https://evil.example")
        with self.assertRaises(svc.CallError):
            svc.build("searxng", "search", {"q": "x"}, "u:p", origin=svc.CLOUD_ORIGIN)
        with self.assertRaises(svc.CallError):
            svc.build("firecrawl", "crawl", PAGE, TOKEN, origin=svc.CLOUD_ORIGIN)

    def test_refuses_unknown_and_extra(self):
        for args in [
            ("firecrawl", "delete", {}, TOKEN),
            ("searxng", "search", {"q": "x", "engines": "google"}, "u:p"),
            (
                "crawl4ai",
                "crawl",
                {"urls": [PAGE["url"]], "profile_id": "stealth"},
                TOKEN,
            ),
            ("firecrawl", "status", {"job_id": "../admin"}, TOKEN),
            ("searxng", "search", {"q": "x"}, "no-colon"),
            ("firecrawl", "scrape", PAGE, ""),
        ]:
            with self.assertRaises(svc.CallError, msg=args[:2]):
                svc.build(*args)

    def test_firecrawl_payload_allowlist(self):
        for extra in [
            {"webhook": "https://evil.example/hook"},
            {"headers": {"Cookie": "x"}},
            {"actions": [{"type": "click"}]},
            {"proxy": "stealth"},
            {"skipTlsVerification": True},
            {"formats": ["screenshot"]},
            {"onlyMainContent": "yes"},
        ]:
            with self.assertRaises(svc.CallError, msg=extra):
                svc.build("firecrawl", "scrape", {**PAGE, **extra}, TOKEN)
        with self.assertRaises(svc.CallError):
            svc.build("firecrawl", "search", {"query": "q", "scrapeOptions": {}}, TOKEN)

    def test_only_public_target_urls(self):
        for url in [
            "http://192.168.0.13/",
            "http://10.0.0.1/",
            "http://192.168.0.1\\.example.com/",
            "http://192.168.0.1%2f.example.com/",
            "http://127.0.0.1:3002/",
            "http://169.254.169.254/latest/meta-data",
            "https://firecrawl.hy.home.arpa/v2/scrape",
            "http://localhost/",
            "http://intranet/",
            "file:///etc/passwd",
            "https://user:pw@example.com/",
            "https://example.com:8443/",
            "http://[::1]/",
        ]:
            with self.assertRaises(svc.CallError, msg=url):
                svc.build("firecrawl", "scrape", {"url": url}, TOKEN)
            with self.assertRaises(svc.CallError, msg=url):
                svc.build("crawl4ai", "crawl", {"urls": [url]}, TOKEN)
        self.assertTrue(svc.public_url("https://example.com/a?b=c"))

    def test_limits_are_bounded_integers(self):
        for limit in [0, -1, 11, 10**9, "5", 5.0, True, None]:
            with self.assertRaises(svc.CallError, msg=limit):
                svc.build("firecrawl", "search", {"query": "q", "limit": limit}, TOKEN)

    def test_shapes(self):
        request, timeout, _ = svc.build("searxng", "search", {"q": "a b"}, "u:p")
        self.assertEqual(
            request.full_url, "https://searxng.hy.home.arpa/search?format=json&q=a+b"
        )
        self.assertTrue(request.get_header("Authorization").startswith("Basic "))
        request, timeout, _ = svc.build("firecrawl", "scrape", PAGE, TOKEN)
        self.assertEqual((request.get_method(), timeout), ("POST", 80))
        self.assertEqual(json.loads(request.data), PAGE)
        crawl, _, _ = svc.build("firecrawl", "crawl", PAGE, TOKEN)
        self.assertTrue(crawl.get_header("Idempotency-key"))
        _, render, _ = svc.build(
            "crawl4ai", "crawl", {"urls": [PAGE["url"]], "profile_id": "render"}, TOKEN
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
            (
                urllib.error.URLError(ssl.SSLCertVerificationError("bad ca")),
                "TLS_REFUSED",
            ),
            (urllib.error.URLError(socket.gaierror()), "TRANSIENT_NETWORK"),
            # Not proof that nothing was sent (policy outcome_rules.UNKNOWN).
            (urllib.error.URLError(TimeoutError()), "UNKNOWN_OUTCOME"),
            (urllib.error.URLError(ConnectionResetError()), "UNKNOWN_OUTCOME"),
            (urllib.error.URLError(ssl.SSLEOFError()), "UNKNOWN_OUTCOME"),
            (RemoteDisconnected(), "UNKNOWN_OUTCOME"),  # ty: ignore[missing-argument]
            (IncompleteRead(b""), "UNKNOWN_OUTCOME"),
        ]
        for outcome, expected in cases:
            http = Opener(outcome)
            result = svc.call("firecrawl", "scrape", PAGE, TOKEN, http)
            self.assertEqual(result["outcome"], expected)
            self.assertEqual(len(http.requests), 1)
        limited = Opener(Response(429, headers={"Retry-After": "3"}))
        self.assertEqual(
            svc.call("firecrawl", "scrape", PAGE, TOKEN, limited)["retry_after"], "3"
        )

    def test_diagnostic_id_falls_back_to_the_body(self):
        # The Crawl4AI gate puts its diagnostic ID in the JSON body, not a header.
        diag = "8bb102af596e43689d29770020f71d01"
        body = json.dumps(
            {"contract": "crawl4ai-gate-result/1", "diagnostic_id": diag}
        ).encode()
        result = svc.call(
            "crawl4ai",
            "crawl",
            {"urls": [PAGE["url"]]},
            TOKEN,
            Opener(Response(200, body)),
        )
        self.assertEqual(diag, result["diagnostic_id"])
        # A header still wins, and a malformed body value is not taken.
        both = Opener(Response(200, body, {"X-Diagnostic-Id": "h1"}))
        self.assertEqual(
            "h1",
            svc.call("crawl4ai", "crawl", {"urls": [PAGE["url"]]}, TOKEN, both)[
                "diagnostic_id"
            ],
        )
        odd = Opener(Response(200, b'{"diagnostic_id":"<x>"}'))
        self.assertIsNone(
            svc.call("crawl4ai", "crawl", {"urls": [PAGE["url"]]}, TOKEN, odd)[
                "diagnostic_id"
            ]
        )

    def test_sso_page_is_not_passed_on(self):
        result = svc.call(
            "searxng", "search", {"q": "x"}, "u:p", Opener(Response(200, b"<html>"))
        )
        self.assertIsNone(result["body"])

    def test_credential_never_in_result(self):
        result = svc.call(
            "firecrawl", "scrape", PAGE, TOKEN, Opener(Response(200, b"{}"))
        )
        self.assertNotIn(TOKEN, json.dumps(result))


class CloudFallback(unittest.TestCase):
    def cloud(self, http, public=True, b=None):
        return ("cloudkey" * 5, http, b or budget(), public)

    def scrape(self, gate, cloud):
        return svc.call("firecrawl", "scrape", PAGE, TOKEN, gate, cloud=cloud)

    def test_gate_is_always_first(self):
        gate, cloud = Opener(Response(200)), Opener()
        result = self.scrape(gate, self.cloud(cloud))
        self.assertEqual((result["route"], cloud.requests), ("self-hosted", []))
        self.assertTrue(
            where(gate.requests[0][0])
            == ("https", "firecrawl.hy.home.arpa", "/v2/scrape")
        )

    def test_falls_back_only_on_unavailability(self):
        for outcome in [
            urllib.error.URLError(ConnectionRefusedError()),
            Response(503),
            Response(500),
        ]:
            cloud = Opener(Response(200))
            result = self.scrape(Opener(outcome), self.cloud(cloud))
            self.assertEqual(result["route"], "cloud-fallback")
            sent = cloud.requests[0][0]
            self.assertTrue(where(sent) == ("https", "api.firecrawl.dev", "/v2/scrape"))
            self.assertEqual(json.loads(sent.data), PAGE)
        for outcome in [
            Response(401),
            Response(403),
            Response(429),
            Response(504),
            TimeoutError(),
            Response(400),
        ]:
            cloud = Opener()
            result = self.scrape(Opener(outcome), self.cloud(cloud))
            self.assertEqual(
                (result["route"], cloud.requests), ("self-hosted", []), outcome
            )

    def test_no_cloud_for_private_jobs_or_other_services(self):
        cloud = Opener()
        result = self.scrape(Opener(Response(503)), self.cloud(cloud, public=False))
        self.assertEqual((result["cloud"], cloud.requests), ("SKIPPED_PRIVATE", []))
        for service, op, payload in [
            ("firecrawl", "crawl", PAGE),
            ("crawl4ai", "crawl", {"urls": [PAGE["url"]]}),
        ]:
            svc.call(
                service,
                op,
                payload,
                TOKEN,
                Opener(Response(503)),
                cloud=self.cloud(cloud),
            )
        self.assertEqual(cloud.requests, [])

    def test_budget_reserves_before_the_call(self):
        b = budget(limit=10, used=9)  # the file's limit is the cap: 9+2 refused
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
        b = budget(limit=10)
        self.assertIsNone(b.reserve("r1", "scrape", "h", 4))
        self.assertIsNone(b.reserve("r2", "scrape", "h", 4))
        # a second concurrent caller cannot overrun
        self.assertEqual(b.reserve("r3", "scrape", "h", 4), "SKIPPED_BUDGET")
        self.assertEqual(b.reserve("r4", "scrape", "h", 0), "SKIPPED_BUDGET")
        self.assertEqual(state(b)["used"], 8)
        self.assertEqual({c["state"] for c in state(b)["calls"]}, {"RESERVED"})

    def test_budget_limit_is_the_final_cap(self):
        b = budget(limit=50)  # the owner lease; 90 % is applied once at the account
        self.assertIsNone(b.reserve("r1", "scrape", "h", 50))
        self.assertEqual(b.reserve("r2", "scrape", "h", 1), "SKIPPED_BUDGET")
        self.assertEqual(state(b)["used"], 50)

    def test_refund_only_when_not_billed(self):
        for outcome in [
            (Response(401), 0, "CONFIRMED"),
            (Response(400), 0, "CONFIRMED"),
            (urllib.error.URLError(ConnectionRefusedError()), 0, "CONFIRMED"),
            (urllib.error.URLError(TimeoutError()), 1, "UNKNOWN"),
            (TimeoutError(), 1, "UNKNOWN"),
            (Response(504), 1, "UNKNOWN"),
            (Response(200, b'{"id": "fc-1"}'), 1, "CONFIRMED"),
        ]:
            b = budget(limit=100)
            self.scrape(Opener(Response(503)), self.cloud(Opener(outcome[0]), b=b))
            entry = state(b)["calls"][-1]
            self.assertEqual(
                (state(b)["used"], entry["state"]), outcome[1:], outcome[0]
            )
        self.assertEqual(entry["provider_request_id"], "fc-1")

    def test_payment_required_stops_further_calls(self):
        b = budget(limit=100)
        result = self.scrape(
            Opener(Response(503)), self.cloud(Opener(Response(402)), b=b)
        )
        self.assertEqual(result["outcome"], "PAYMENT_REQUIRED")
        self.assertTrue(state(b)["exhausted"])
        cloud = Opener()
        result = self.scrape(Opener(Response(503)), self.cloud(cloud, b=b))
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
        self.assertEqual(state(b)["used"], 2)
        self.assertNotIn("secret topic", json.dumps(state(b)))

    def test_cloud_search_gets_the_step_2b_budget(self):
        cloud = Opener(Response(200))
        svc.call(
            "firecrawl",
            "search",
            {"query": "q"},
            TOKEN,
            Opener(Response(503)),
            cloud=self.cloud(cloud, b=budget(limit=100)),
        )
        self.assertEqual(cloud.requests[0][1], svc.CLOUD_SEARCH_SECONDS)

    def test_rate_limit_persists_a_not_before(self):
        b = budget(limit=100)
        self.scrape(
            Opener(Response(503)),
            self.cloud(Opener(Response(429, headers={"Retry-After": "120"})), b=b),
        )
        self.assertEqual(state(b)["used"], 0)
        self.assertEqual(state(b)["not_before"], "2026-12-10T12:02:00+00:00")
        self.assertFalse(state(b)["not_before_estimated"])
        cloud = Opener()
        result = self.scrape(Opener(Response(503)), self.cloud(cloud, b=b))
        self.assertEqual(
            (result["cloud"], cloud.requests), ("SKIPPED_RATE_LIMITED", [])
        )
        later = svc.Budget(b.path, now=lambda: NOW + datetime.timedelta(minutes=3))
        self.assertIsNone(later.reserve("r", "scrape", "h", 1))
        b = budget(limit=100)
        self.scrape(Opener(Response(503)), self.cloud(Opener(Response(429)), b=b))
        self.assertTrue(state(b)["not_before_estimated"])

    def test_unusable_ledger_refuses_every_cloud_call(self):
        cases = {
            "legacy": {"limit": 10, "used": 0, "exhausted": False},
            "bool limit": ledger(limit=True),
            "negative": ledger(used=-1),
            "over": ledger(limit=1, used=2),
            "unit": ledger(unit="usd_micros"),
            "version": ledger(policy_version="0.9.0"),
            "mismatch": {**ledger(used=3), "used": 1},
            "negative cost": {
                **ledger(),
                "calls": [{**ledger(used=1)["calls"][0], "cost": -1}],
                "used": 0,
            },
            "state": {
                **ledger(used=1),
                "calls": [{**ledger(used=1)["calls"][0], "state": "DONE"}],
            },
        }
        for name, content in cases.items():
            b = budget()
            with open(b.path, "w", encoding="utf-8") as handle:
                json.dump(content, handle)
            cloud = Opener()
            result = self.scrape(Opener(Response(503)), self.cloud(cloud, b=b))
            self.assertEqual(
                (result["cloud"], cloud.requests), ("SKIPPED_LEDGER", []), name
            )
        with open(b.path, "w", encoding="utf-8") as handle:
            handle.write("{not json")
        self.assertEqual(
            self.scrape(Opener(Response(503)), self.cloud(Opener(), b=b))["cloud"],
            "SKIPPED_LEDGER",
        )

    def test_period_and_clock_guard(self):
        for now in [
            datetime.datetime(2027, 1, 1, tzinfo=datetime.UTC),  # next period
            datetime.datetime(2026, 11, 30, tzinfo=datetime.UTC),  # before it
        ]:
            with self.assertRaises(svc.LedgerError):
                budget(now=now).reserve("r", "scrape", "h", 1)
        b = budget(used=1, now=datetime.datetime(2026, 11, 30, 23, tzinfo=datetime.UTC))
        with self.assertRaises(svc.LedgerError):  # clock went back past an entry
            b.reserve("r", "scrape", "h", 1)

    def test_reservation_is_written_before_the_call(self):
        b = budget(limit=100)

        class Peek(Opener):
            def open(self, request, timeout):
                self.seen = state(b)["calls"][-1]["state"]
                return super().open(request, timeout)

        cloud = Peek(Response(200))
        self.scrape(Opener(Response(503)), self.cloud(cloud, b=b))
        self.assertEqual(cloud.seen, "RESERVED")
        self.assertFalse(os.path.exists(b.path + ".tmp"))


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        root = Path(__file__).resolve().parents[3]
        env = {k: v for k, v in os.environ.items() if k != "HYHOME_CA_FILE"}
        with tempfile.NamedTemporaryFile("w", delete=False) as cred:
            cred.write(TOKEN)
        try:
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
                input=json.dumps(PAGE),
                capture_output=True,
                text=True,
            )
        finally:
            os.unlink(cred.name)

    def test_refuses_without_home_ca_and_never_prints_the_credential(self):
        done = self.run_cli("firecrawl", "scrape")
        self.assertEqual(done.returncode, 2)
        self.assertEqual(json.loads(done.stdout)["outcome"], "REFUSED_LOCAL")
        self.assertNotIn(TOKEN, done.stdout + done.stderr)

    def test_refuses_unknown_operation_before_sending(self):
        done = self.run_cli("firecrawl", "admin", "--ca-file", "/nonexistent")
        self.assertEqual(done.returncode, 2)
        self.assertNotIn(TOKEN, done.stdout + done.stderr)


POLICY = (
    Path(__file__).resolve().parents[3]
    / "infra/09-platform-ops/service-integration/search-provider-policy.json"
)


class SearchProviderPolicy(unittest.TestCase):
    """The single provider policy (v18) the helper and n8n consume."""

    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads(POLICY.read_text())
        cls.steps = {s["id"]: s for s in cls.policy["steps"]}

    def test_order_and_branches(self):
        self.assertEqual(
            ["1", "2a", "2b", "3a", "3b", "4"], [s["id"] for s in self.policy["steps"]]
        )
        self.assertEqual(
            [
                "searxng",
                "firecrawl-self",
                "firecrawl-cloud",
                "tavily",
                "exa",
                "parallel",
            ],
            [s["provider"] for s in self.policy["steps"]],
        )
        # Exa is reached only through Tavily's free-budget branch.
        self.assertNotIn("TRANSIENT_NETWORK", self.steps["3a"]["to_3b_on"])
        self.assertIsNone(self.steps["4"]["next"])

    def test_helper_follows_policy_version_and_step_budgets(self):
        self.assertEqual(svc.POLICY_VERSION, self.policy["policy_version"])
        self.assertEqual(
            svc.OPERATIONS[("firecrawl", "search")][2],
            self.steps["2a"]["budget_seconds"],
        )
        self.assertEqual(svc.CLOUD_SEARCH_SECONDS, self.steps["2b"]["budget_seconds"])
        self.assertEqual(set(self.policy["ledger"]["states"]), svc.LEDGER_STATES)

    def test_helper_cloud_fallback_matches_the_policy(self):
        # The helper's self-hosted -> cloud switch must not be wider than step 2a.
        self.assertEqual(
            set(svc.FALLBACK_OUTCOMES), set(self.steps["2a"]["to_next_on"])
        )
        for unsafe in ("UNKNOWN_OUTCOME", "RATE_LIMITED", "AUTH_REQUIRED", "FORBIDDEN"):
            self.assertNotIn(unsafe, svc.FALLBACK_OUTCOMES)
            self.assertIn(unsafe, self.policy["stop_outcomes"])

    def test_time_budget_is_fifty_seconds(self):
        step3 = self.steps["3a"]["budget_seconds"]
        self.assertEqual(step3, self.steps["3b"]["budget_seconds"])  # shared
        total = sum(
            s["budget_seconds"] for s in self.policy["steps"] if s["id"] != "3b"
        )
        self.assertEqual(
            self.policy["total_deadline_seconds"],
            total + self.policy["control_seconds"],
        )
        self.assertEqual(50, self.policy["total_deadline_seconds"])

    def test_caps_are_ninety_percent_in_integer_units(self):
        for name, p in self.policy["free_allowances"]["providers"].items():
            with self.subTest(provider=name):
                self.assertIsInstance(p["published_recurring_free"], int)
                self.assertEqual(
                    p["published_recurring_free"] * 90 // 100, p["account_cap"]
                )

    def test_firecrawl_shares_stay_within_the_cap(self):
        shares = self.policy["allocations"]["firecrawl-cloud"]
        cap = self.policy["free_allowances"]["providers"]["firecrawl-cloud"][
            "account_cap"
        ]
        assigned = {
            k: v
            for k, v in shares.items()
            if k not in ("unallocated", "rule", "agents_host_leases")
        }
        self.assertEqual({"hermes": 400, "n8n": 150, "agents_pooled": 50}, assigned)
        self.assertEqual(cap, sum(assigned.values()) + shares["unallocated"])

    def test_agent_host_leases_fit_the_pool(self):
        # Owner 2026-12-11: 25/25 between Linux .13 and Windows .22, never copied.
        shares = self.policy["allocations"]["firecrawl-cloud"]
        leases = {
            k: v for k, v in shares["agents_host_leases"].items() if isinstance(v, int)
        }
        self.assertEqual({"linux-192.168.0.13": 25, "windows-192.168.0.22": 25}, leases)
        self.assertLessEqual(sum(leases.values()), shares["agents_pooled"])


if __name__ == "__main__":
    unittest.main()
