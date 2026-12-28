"""The routes and producers admitted to the Blog-data Gateway on this host."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LIVE = ROOT / "infra/01-gateway/traefik/dynamic"
WORKLOAD = ROOT / "infra/07-workflow/n8n/workloads/blog-gateway"
MAP = json.loads((WORKLOAD / "deploy/route-producers.json").read_text("utf-8"))
ENV = re.compile(r'\{\{ env "([A-Z_]+)" \}\}')
# Deliberately unlike any real site, so a value left in a route fails the tests.
SAMPLE = {
    "DEFAULT_URL": "example.test",
    "BLOG_EXPORT_RECEIVER_IP": "10.0.0.22",
    "HERMES_OTLP_SOURCE_IP": "10.0.0.122",
}
HOST = f"Host(`blog-export.{SAMPLE['DEFAULT_URL']}`)"
UUID = "[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}"
# Low-volume machine APIs avoid req-circuit-breaker (which tripped on a
# Gateway restart on 2026-12-26 and blocked the next 15-min receiver run
# with 503) and req-retry (avoiding duplicate non-idempotent POSTs).
MACHINE = "gateway-machine-chain@file"
WINDOWS = [f"{SAMPLE['BLOG_EXPORT_RECEIVER_IP']}/32"]
RULES = {
    "blog-export-read": (
        f"{HOST} && Method(`GET`) && (Path(`/v1/exports`) || "
        f"PathRegexp(`^/v1/exports/{UUID}(/files/[0-9]{{1,3}})?$`))"
    ),
    "blog-export-ack": (
        f"{HOST} && Method(`POST`) && PathRegexp(`^/v1/exports/{UUID}/acks$`)"
    ),
    "blog-mail-triage-read": f"{HOST} && Method(`GET`) && Path(`/v1/candidates`)",
    "blog-mail-triage": (
        f"{HOST} && Method(`POST`) && PathRegexp(`^/v1/candidates/{UUID}/triage$`)"
    ),
    "drive-export-read": f"{HOST} && Method(`GET`) && Path(`/v1/drive-exports`)",
    "drive-export-ack": (
        f"{HOST} && Method(`POST`) && PathRegexp(`^/v1/drive-exports/{UUID}/acks$`)"
    ),
    "drive-note-read": f"{HOST} && Method(`GET`) && Path(`/v1/drive-notes`)",
    "drive-note-ack": (
        f"{HOST} && Method(`POST`) && PathRegexp(`^/v1/drive-notes/{UUID}/acks$`)"
    ),
}


class GatewayRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        text = (LIVE / "blog-export.yml").read_text(encoding="utf-8")
        rendered = ENV.sub(lambda m: SAMPLE[m[1]], text)
        assert "{{" not in rendered
        http = yaml.safe_load(rendered)["http"]
        cls.routers, cls.middlewares = http["routers"], http["middlewares"]
        cls.services = http["services"]

    def test_only_these_request_shapes_reach_the_gateway(self) -> None:
        self.assertEqual(
            RULES, {name: router["rule"] for name, router in self.routers.items()}
        )
        self.assertEqual(
            {
                "blog-ingestion-export": {
                    "loadBalancer": {"servers": [{"url": "http://blog-ingestion:8787"}]}
                }
            },
            self.services,
        )

    def test_every_route_is_tls_windows_only_and_bounded(self) -> None:
        for name, router in self.routers.items():
            with self.subTest(router=name):
                self.assertEqual(["websecure"], router["entryPoints"])
                self.assertEqual({}, router["tls"])
                self.assertEqual("blog-ingestion-export", router["service"])
                # POL-0013: the shared chain follows the source check. Then rate,
                # then buffering: a limited request is never buffered.
                self.assertEqual(MACHINE, router["middlewares"][1])
                kinds = [
                    next(iter(self.middlewares[item].items()))
                    for item in router["middlewares"]
                    if item != MACHINE
                ]
                expected = ["ipAllowList", "rateLimit"]
                if "POST" in router["rule"]:
                    expected.append("buffering")
                self.assertEqual(expected, [kind for kind, _ in kinds])
                values = dict(kinds)
                self.assertEqual(WINDOWS, values["ipAllowList"]["sourceRange"])
                self.assertEqual(0, values["ipAllowList"]["ipStrategy"]["depth"])
                rate = values["rateLimit"]
                self.assertEqual("1m", rate["period"])
                limit = 60 if "triage" in name else 120
                self.assertLessEqual(rate["average"], limit)
                self.assertLessEqual(rate["burst"], rate["average"])
                if "buffering" in values:
                    self.assertEqual(16384, values["buffering"]["maxRequestBodyBytes"])
        used = {m for r in self.routers.values() for m in r["middlewares"]}
        self.assertEqual(set(self.middlewares), used - {MACHINE})

    def test_site_values_come_from_the_traefik_environment(self) -> None:
        names = {
            m[1] for f in LIVE.glob("*.yml") for m in ENV.finditer(f.read_text("utf-8"))
        }
        self.assertEqual(set(SAMPLE), names)
        compose = yaml.safe_load((LIVE.parent / "docker-compose.yml").read_text())
        environment = compose["services"]["traefik"]["environment"]
        for name in names:
            self.assertEqual(f"${{{name}", str(environment[name])[: len(name) + 2])


class ProducerMapTests(unittest.TestCase):
    def test_nobody_signs_and_hermes_submits_nothing(self) -> None:
        # The owner ended the submission and the signing on 2026-12-24. The Gateway
        # refuses an empty list, so a scope without a producer is left out.
        allowed = MAP["gateway_route_producers"]
        self.assertEqual(
            {
                "ingest": ["gmail"],
                "read": ["gmail"],
                "export_read": ["hermes"],
                "export_ack": ["hermes"],
                "triage": ["gmail"],
                "drive_submit": ["drive-export"],
                "drive_read": ["drive-export"],
                "drive_ack": ["drive-export"],
            },
            allowed,
        )
        # All Drive export scopes are promoted to gateway_route_producers (SPEC-0008 W2).
        planned = MAP["planned_route_producers"]
        self.assertEqual({}, planned)
        for route in MAP["routes"]:
            scopes = planned if route["status"] == "planned" else allowed
            self.assertIn(route["producer"], scopes[route["scope"]], route["route"])

    def test_every_gateway_router_is_mapped_with_its_method(self) -> None:
        mapped = {r["router"]: r for r in MAP["routes"] if " " not in r["router"]}
        self.assertEqual(set(RULES), set(mapped))
        for name, route in mapped.items():
            self.assertIn(f"Method(`{route['method']}`)", RULES[name])

    def test_the_drive_submission_has_no_route_from_outside(self) -> None:
        for name, rule in RULES.items():
            if "/v1/drive-" in rule and "POST" in rule:
                self.assertIn("/acks$", rule, name)

    def test_the_map_carries_no_secret(self) -> None:
        text = json.dumps(MAP).lower().replace("no token, digest or secret", "")
        for word in ("token", "secret", "password", "bearer", "sha256"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
