"""Blog-data receiver run signal, server A source side.

Static contract only: the Traefik route, the Alloy receiver and filter, the
Compose secret wiring and the alert rules. Nothing here reads a secret or
reaches a container.
"""

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
ROUTE = ROOT / "infra/01-gateway/traefik/dynamic/blog-receiver-otlp.yml"
ALLOY = ROOT / "infra/06-observability/alloy/config/config.home.alloy"
OBS_COMPOSE = ROOT / "infra/06-observability/docker-compose.yml"
ROOT_COMPOSE = ROOT / "docker-compose.yml"
RULES = (
    ROOT
    / "infra/06-observability/prometheus/config/alert_rules/alert_rules.local.infra.yml"
)
SECRET = "blog_receiver_signal_token"
PORT = "4323"


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = ROUTE.read_text(encoding="utf-8")
        cls.http = yaml.safe_load(cls.text)["http"]
        cls.router = cls.http["routers"]["blog-receiver-otlp"]

    def test_only_post_v1_metrics_on_its_own_host(self) -> None:
        rule = self.router["rule"]
        self.assertIn('Host(`blog-receiver-otlp.{{ env "DEFAULT_URL" }}`)', rule)
        self.assertIn("Method(`POST`)", rule)
        self.assertEqual(["/v1/metrics"], re.findall(r"Path\(`([^`]+)`\)", rule))
        self.assertNotIn("PathPrefix", rule)
        self.assertNotIn("||", rule)

    def test_source_is_host_b_through_the_existing_variable(self) -> None:
        source = self.http["middlewares"]["blog-receiver-otlp-source"]["ipAllowList"]
        self.assertEqual(
            ['{{ env "HERMES_OTLP_SOURCE_IP" }}/32'], source["sourceRange"]
        )
        self.assertEqual(0, source["ipStrategy"]["depth"])
        self.assertIn("blog-receiver-otlp-source", self.router["middlewares"])
        self.assertIn("gateway-machine-chain@file", self.router["middlewares"])
        # No new variable: only the two already used by the sibling routes.
        self.assertEqual(
            {"DEFAULT_URL", "HERMES_OTLP_SOURCE_IP"},
            set(re.findall(r'env "([A-Z_]+)"', self.text)),
        )

    def test_one_request_per_run_limits_and_alloy_target(self) -> None:
        rate = self.http["middlewares"]["blog-receiver-otlp-rate"]["rateLimit"]
        self.assertLessEqual(rate["average"], 60)
        self.assertLessEqual(rate["burst"], 20)
        body = self.http["middlewares"]["blog-receiver-otlp-body"]["buffering"]
        self.assertEqual(65536, body["maxRequestBodyBytes"])
        urls = [
            server["url"]
            for server in self.http["services"]["blog-receiver-otlp"]["loadBalancer"][
                "servers"
            ]
        ]
        self.assertEqual([f"http://alloy:{PORT}"], urls)


class AlloyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = ALLOY.read_text(encoding="utf-8")

    def block(self, header: str) -> str:
        start = self.config.index(header)
        return self.config[start : self.config.index("\n}\n", start)]

    def test_receiver_has_its_own_token_and_bearer(self) -> None:
        self.assertIn(f'filename  = "/run/secrets/{SECRET}"', self.config)
        local = self.block(f'local.file "{SECRET}"')
        self.assertIn("is_secret = true", local)
        auth = self.block('otelcol.auth.bearer "blog_receiver"')
        self.assertIn(f"local.file.{SECRET}.content", auth)
        self.assertNotIn("hermes", auth)
        receiver = self.block('otelcol.receiver.otlp "blog_receiver"')
        self.assertIn(f'endpoint = "0.0.0.0:{PORT}"', receiver)
        self.assertIn("auth     = otelcol.auth.bearer.blog_receiver.handler", receiver)
        self.assertNotIn("hermes_otlp_token", receiver)
        # Metrics only: no traces or logs output, and the port is unique.
        self.assertRegex(receiver, r"output \{\s+metrics = \[")
        self.assertNotIn("traces", receiver)
        self.assertNotIn("logs", receiver)
        self.assertEqual(1, self.config.count(f'"0.0.0.0:{PORT}"'))

    def test_only_the_service_and_the_five_gauges_pass(self) -> None:
        filt = self.block('otelcol.processor.filter "blog_receiver"')
        self.assertIn(
            'resource.attributes["service.name"] != "blog-data-receiver"', filt
        )
        # The receiver and this filter share these names; a metric must equal none of them
        # to be dropped.
        names = (
            "blog_receiver_last_success_timestamp_seconds",
            "blog_receiver_last_outcome",
            "blog_receiver_backup_stalled_notes",
            "blog_receiver_backup_last_run_timestamp_seconds",
            "blog_receiver_backup_last_outcome",
        )
        self.assertIn(" and ".join(f'name != "{n}"' for n in names) + "`", filt)
        self.assertEqual(5, filt.count("name != "))
        transform = self.block('otelcol.processor.transform "blog_receiver"')
        self.assertIn('keep_keys(attributes, ["service_name"])', transform)
        self.assertNotIn("service.instance.id", transform)
        relabel = self.block('prometheus.relabel "blog_receiver"')
        self.assertIn('regex         = "blog-data-receiver"', relabel)
        self.assertIn('regex  = "__name__|service_name|instance"', relabel)
        self.assertIn("prometheus.remote_write.local_prometheus.receiver", relabel)


class ComposeTests(unittest.TestCase):
    def test_secret_goes_only_to_alloy_and_the_port_stays_unpublished(self) -> None:
        compose = yaml.safe_load(OBS_COMPOSE.read_text(encoding="utf-8"))
        holders = [
            name
            for name, service in compose["services"].items()
            if SECRET in service.get("secrets", [])
        ]
        self.assertEqual(["alloy"], holders)
        for port in compose["services"]["alloy"]["ports"]:
            self.assertNotIn(PORT, str(port))
        self.assertNotIn(PORT, str(compose["services"]["alloy"].get("expose", [])))
        # Sibling fragments never receive the secret.
        for path in sorted((ROOT / "infra").rglob("docker-compose.yml")):
            if path != OBS_COMPOSE:
                self.assertNotIn(SECRET, path.read_text(encoding="utf-8"), path)

    def test_root_secret_is_a_file_beside_the_hermes_token(self) -> None:
        secrets = yaml.safe_load(ROOT_COMPOSE.read_text(encoding="utf-8"))["secrets"]
        self.assertEqual(
            {"file": f"./secrets/observability/alloy/{SECRET}.txt"}, secrets[SECRET]
        )
        self.assertNotEqual(secrets[SECRET], secrets["hermes_otlp_token"])


class AlertTests(unittest.TestCase):
    def test_rules_cover_stale_absent_and_failed(self) -> None:
        rules = {
            rule["alert"]: rule
            for group in yaml.safe_load(RULES.read_text(encoding="utf-8"))["groups"]
            for rule in group["rules"]
            if "alert" in rule
        }
        # Q001/Q002 (llm-wiki v6.11, owner-approved 2026-12-10): no completed
        # run for 3600 s, then 300 s pending. The Failed rule keeps 26 h and 5 m.
        stale = rules["BlogReceiverRunStale"]
        self.assertIn(
            "time() - max(last_over_time(blog_receiver_last_success_timestamp_seconds[1h])) > 3600",
            stale["expr"],
        )
        self.assertIn(
            "absent_over_time(blog_receiver_last_success_timestamp_seconds[1h])",
            stale["expr"],
        )
        self.assertNotIn("26", stale["expr"])
        # Only while a report waits, and as before without the metric.
        waiting = 'blog_ingestion_drive_export_oldest_age_seconds{state="waiting"}'
        self.assertIn(f"max({waiting}) > 3600", stale["expr"])
        self.assertIn(f"or absent({waiting})", stale["expr"])
        self.assertEqual("5m", stale["for"])
        failed = rules["BlogReceiverRunFailed"]
        self.assertEqual(
            "last_over_time(blog_receiver_last_outcome[26h]) == -1",
            failed["expr"].strip(),
        )
        self.assertEqual("5m", failed["for"])
        for name in (
            "BlogReceiverRunStale",
            "BlogReceiverRunFailed",
            "BlogReceiverRunIncomplete",
            "BlogDriveExportNotTaken",
            "BlogDriveExportHeld",
        ):
            self.assertEqual("warning", rules[name]["labels"]["severity"])
            self.assertEqual("apps", rules[name]["labels"]["domain"])


if __name__ == "__main__":
    unittest.main()
