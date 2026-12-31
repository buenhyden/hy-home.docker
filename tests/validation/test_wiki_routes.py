"""The routes from server B to the LLM Wiki: three shapes for agents, one for
Obsidian and three for the app that sends files and links.

That Hermes only reads is held by its grant in the Wiki, not by a route.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
TRAEFIK = ROOT / "infra/01-gateway/traefik"
ENV = re.compile(r'\{\{ env "([A-Z_]+)" \}\}')
SAMPLE = {"DEFAULT_URL": "example.test", "HERMES_OTLP_SOURCE_IP": "10.0.0.122"}
HOST = "Host(`wiki.example.test`)"
RULES = {
    "wiki-mcp": f"{HOST} && Path(`/mcp`) && "
    "(Method(`GET`) || Method(`POST`) || Method(`DELETE`))",
    "wiki-search": f"{HOST} && Path(`/v1/search`) && Method(`POST`)",
    "wiki-related": f"{HOST} && Path(`/v1/related`) && Method(`POST`)",
    "wiki-evidence": f"{HOST} && "
    "PathRegexp(`^/v1/evidence/[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}/[0-9]{1,10}$`) && Method(`GET`)",
    "wiki-library-files": f"{HOST} && Path(`/v1/library/files`) && "
    "(Method(`POST`) || Method(`PUT`) || Method(`DELETE`))",
    "wiki-library-links": f"{HOST} && Path(`/v1/library/links`) && Method(`POST`)",
    "wiki-library-list": f"{HOST} && Path(`/v1/library`) && Method(`GET`)",
}
NETWORK = "wiki_ingress_net"


class WikiRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        text = (TRAEFIK / "dynamic/wiki.yml").read_text(encoding="utf-8")
        rendered = ENV.sub(lambda m: SAMPLE[m[1]], text)
        assert "{{" not in rendered
        cls.http = yaml.safe_load(rendered)["http"]

    def test_only_the_seven_shapes_have_a_route(self) -> None:
        # No website (it has no login), no jobs, sources, pages or proposals.
        rules = {name: router["rule"] for name, router in self.http["routers"].items()}
        self.assertEqual(RULES, rules)
        self.assertEqual(
            {
                "wiki-api": {
                    "loadBalancer": {"servers": [{"url": "http://wiki-api:8080"}]}
                }
            },
            self.http["services"],
        )

    def test_each_route_is_tls_one_source_and_bounded_without_sso(self) -> None:
        middlewares = self.http["middlewares"]
        self.assertEqual(
            ["10.0.0.122/32"], middlewares["wiki-hermes"]["ipAllowList"]["sourceRange"]
        )
        self.assertEqual(
            0, middlewares["wiki-hermes"]["ipAllowList"]["ipStrategy"]["depth"]
        )
        self.assertEqual(
            {"rateLimit": {"average": 120, "period": "1m", "burst": 60}},
            middlewares["wiki-rate"],
        )
        self.assertEqual(
            {"buffering": {"maxRequestBodyBytes": 65536}},
            middlewares["wiki-small-body"],
        )
        self.assertEqual(
            {"rateLimit": {"average": 30, "period": "1m", "burst": 10}},
            middlewares["wiki-library-rate"],
        )
        self.assertEqual(
            {
                "inFlightReq": {
                    "amount": 4,
                    "sourceCriterion": {"ipStrategy": {"depth": 0}},
                }
            },
            middlewares["wiki-library-flight"],
        )
        for name, router in self.http["routers"].items():
            with self.subTest(router=name):
                self.assertEqual(["websecure"], router["entryPoints"])
                self.assertEqual({}, router["tls"])
                library = name.startswith("wiki-library-")
                chain = ["wiki-hermes", "gateway-machine-chain@file"]
                chain += (
                    ["wiki-library-rate", "wiki-library-flight"]
                    if library
                    else ["wiki-rate"]
                )
                # A PDF streams: the buffering middleware would write it to disk.
                if "POST" in router["rule"] and name != "wiki-library-files":
                    chain.append("wiki-small-body")
                self.assertEqual(chain, router["middlewares"])

    def test_the_network_holds_traefik_only_on_this_side(self) -> None:
        root = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
        network = root["networks"][NETWORK]
        self.assertIs(True, network["internal"])
        self.assertEqual(
            "isolated",
            network["driver_opts"]["com.docker.network.bridge.gateway_mode_ipv4"],
        )
        users = [
            path.relative_to(ROOT).as_posix()
            for path in ROOT.glob("infra/**/docker-compose*.yml")
            if NETWORK in path.read_text(encoding="utf-8")
        ]
        self.assertEqual(["infra/01-gateway/traefik/docker-compose.yml"], users)


if __name__ == "__main__":
    unittest.main()
