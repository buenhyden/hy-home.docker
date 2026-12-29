"""Static contract of the self-hosted Firecrawl stack (POL-0113)."""

from __future__ import annotations

import pathlib
import re
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIRECRAWL = ROOT / "infra/08-ai/firecrawl"
COMPOSE = FIRECRAWL / "docker-compose.yml"
SERVICES = {
    "firecrawl-api",
    "firecrawl-egress",
    "firecrawl-gate",
    "firecrawl-metrics-proxy",
    "firecrawl-nuq-postgres",
    "firecrawl-playwright",
    "firecrawl-rabbitmq",
    "firecrawl-redis",
}
COMMIT = "7666c1f9ae8720a6bba271e0f60b6a217f8a5210"
DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")
EGRESS = "10.250.201.2"


class FirecrawlStackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        data = yaml.safe_load(COMPOSE.read_text())
        cls.services = data["services"]
        cls.networks = data["networks"]

    def test_profile_service_set_and_include(self) -> None:
        self.assertEqual(SERVICES, set(self.services))
        for name, service in self.services.items():
            with self.subTest(service=name):
                self.assertEqual(["firecrawl"], service["profiles"])
        root = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
        self.assertIn("infra/08-ai/firecrawl/docker-compose.yml", root["include"])

    def test_no_host_port_and_only_the_gate_is_routed(self) -> None:
        for name, service in self.services.items():
            with self.subTest(service=name):
                self.assertNotIn("ports", service)
                self.assertEqual(
                    "true" if name == "firecrawl-gate" else "false",
                    service["labels"]["traefik.enable"],
                )

    def test_images_are_pinned_or_built_from_the_pinned_commit(self) -> None:
        for name, service in self.services.items():
            with self.subTest(service=name):
                if "build" in service:
                    text = (FIRECRAWL / service["build"]["dockerfile"]).read_text()
                    stages: set[str] = set()
                    for line in text.splitlines():
                        if line.startswith("FROM "):
                            words = line.split()
                            if words[1] not in stages:
                                self.assertRegex(words[1], DIGEST)
                            if len(words) == 4 and words[2].upper() == "AS":
                                stages.add(words[3])
                    self.assertTrue(service["image"].endswith("-local"))
                else:
                    self.assertRegex(service["image"], DIGEST)
        for kind in ("api", "playwright"):
            text = (FIRECRAWL / f"{kind}.Dockerfile").read_text()
            self.assertIn(f"ARG FIRECRAWL_COMMIT={COMMIT}", text)
            self.assertIn(f"COPY patches/{kind} /patches", text)
            self.assertIn("patch -p1 --forward --batch", text)
            self.assertTrue(sorted((FIRECRAWL / "patches" / kind).glob("*.patch")))

    def test_prometheus_shares_no_network_with_the_api(self) -> None:
        # The pinned API binds every port (3002 and the worker metrics on
        # 3006-3008) on all addresses without authentication, so a network it
        # shares with Prometheus would expose the API, not just /metrics.
        # Worker metrics go through firecrawl-metrics-proxy, the only other
        # member of firecrawl_metrics_net (D-OBS stage 2).
        observability = yaml.safe_load(
            (ROOT / "infra/06-observability/docker-compose.yml").read_text()
        )
        prometheus = set(observability["services"]["prometheus"]["networks"])
        api = set(self.services["firecrawl-api"]["networks"])
        self.assertEqual(set(), prometheus & api)
        proxy = self.services["firecrawl-metrics-proxy"]
        self.assertEqual(
            {"firecrawl_data_net", "firecrawl_metrics_net"}, set(proxy["networks"])
        )
        self.assertEqual({"firecrawl_metrics_net"}, prometheus & set(proxy["networks"]))
        members = {
            name
            for name, service in self.services.items()
            if "firecrawl_metrics_net" in (service.get("networks") or {})
        }
        self.assertEqual({"firecrawl-metrics-proxy"}, members)
        # It listens on its metrics address only and mounts nothing writable.
        self.assertEqual("10.250.57.2", proxy["command"][-1])
        self.assertEqual(
            "10.250.57.2", proxy["networks"]["firecrawl_metrics_net"]["ipv4_address"]
        )
        self.assertTrue(all(v.endswith(":ro") for v in proxy["volumes"]))

    def test_only_egress_leaves_the_internal_networks(self) -> None:
        for name in (
            "firecrawl_data_net",
            "firecrawl_browser_net",
            "firecrawl_egress_net",
            "firecrawl_inspect_net",
        ):
            with self.subTest(network=name):
                self.assertIs(True, self.networks[name]["internal"])
        self.assertNotIn("internal", self.networks["firecrawl_outbound_net"])
        outbound = {
            name
            for name, service in self.services.items()
            if "firecrawl_outbound_net" in service["networks"]
        }
        self.assertEqual({"firecrawl-egress"}, outbound)
        egress = self.services["firecrawl-egress"]["networks"]["firecrawl_egress_net"]
        self.assertEqual(EGRESS, egress["ipv4_address"])
        for name in ("firecrawl-api", "firecrawl-playwright"):
            with self.subTest(service=name):
                self.assertEqual([EGRESS], self.services[name]["dns"])
                self.assertEqual(
                    f"http://{EGRESS}:3128",
                    self.services[name]["environment"]["PROXY_SERVER"],
                )
        self.assertNotIn(
            "firecrawl_data_net", self.services["firecrawl-playwright"]["networks"]
        )

    def test_dedicated_stores_not_the_shared_ones(self) -> None:
        env = self.services["firecrawl-api"]["environment"]
        self.assertEqual("firecrawl-nuq-postgres", env["POSTGRES_HOST"])
        script = (FIRECRAWL / "entrypoint-secrets.sh").read_text()
        for host in ("firecrawl-nuq-postgres", "firecrawl-rabbitmq", "firecrawl-redis"):
            self.assertIn(host, script)
        for shared in ("mng-pg", "mng-valkey", "mng_data_net"):
            self.assertNotIn(shared, COMPOSE.read_text() + script)

    def test_search_and_concurrency_settings(self) -> None:
        env = self.services["firecrawl-api"]["environment"]
        for unset in (
            "SEARXNG_ENDPOINT",
            "FIRE_ENGINE_BETA_URL",
            "TEST_SUITE_SELF_HOSTED",
            "BULL_AUTH_KEY",
            "OPENAI_API_KEY",
            "ALLOW_LOCAL_WEBHOOKS",
        ):
            self.assertNotIn(unset, env)
        self.assertEqual("pg", env["NUQ_BACKEND"])
        self.assertEqual("1", env["NUQ_WORKER_COUNT"])
        self.assertEqual("2", env["SCRAPE_MAX_ATTEMPTS"])
        self.assertEqual("false", env["USE_DB_AUTHENTICATION"])
        playwright = self.services["firecrawl-playwright"]
        self.assertEqual("1", playwright["environment"]["MAX_CONCURRENT_PAGES"])
        self.assertEqual(["node", "dist/api.js"], playwright["command"])

    def test_idle_database_does_not_log_each_job(self) -> None:
        # pg_cron must not log each run: that was nearly all its disk load.
        command = self.services["firecrawl-nuq-postgres"]["command"]
        self.assertIn("cron.log_run=off", command)

    def test_secrets_only_through_files(self) -> None:
        postgres = self.services["firecrawl-nuq-postgres"]["environment"]
        self.assertEqual(
            "/run/secrets/firecrawl_nuq_db_password", postgres["POSTGRES_PASSWORD_FILE"]
        )
        for script in ("entrypoint-secrets.sh", "valkey-start.sh", "rabbitmq-start.sh"):
            with self.subTest(script=script):
                body = (FIRECRAWL / script).read_text()
                self.assertIn("/run/secrets/", body)
                self.assertNotIn("set -x", body)

    def test_patches_cover_the_reviewed_defects(self) -> None:
        api = "".join(
            p.read_text() for p in sorted((FIRECRAWL / "patches/api").glob("*.patch"))
        )
        for marker in (
            "skipTlsVerification ?? false",
            "SearchUpstreamError",
            "SEARCH_DEADLINE_MS",
            "maxRedirections",
            "redactionFormat",
            "b8ebc4a710810dbc36e189d9a0df87b877702b3c",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, api)
        self.assertTrue(sorted((FIRECRAWL / "patches/playwright").glob("*.patch")))


if __name__ == "__main__":
    unittest.main()
