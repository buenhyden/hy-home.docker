"""Service wiring contracts found stale during a retired Spec."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _service(path: str, name: str) -> dict:
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))["services"][name]


class CadvisorSelfHealTests(unittest.TestCase):
    """A cAdvisor that started before Docker answered sees no container for good."""

    def test_the_check_ends_a_blind_process_and_the_policy_starts_it_again(self):
        path = "infra/06-observability/docker-compose.yml"
        kind, script = _service(path, "cadvisor")["healthcheck"]["test"]
        self.assertEqual("CMD-SHELL", kind)
        script = script.replace("$$", "$").replace("${CADVISOR_PORT:-8080}", "8080")
        # The sandbox gives wget its answer, keeps the marker and only notes the kill.
        for answer, failed, age, code, killed in (
            ('{"/docker-1":{}}', 0, 5, 0, False),
            ("{}", 0, 0, 1, False),
            ("{}", 0, 5, 1, True),
            ("", 1, 5, 1, False),
        ):
            with tempfile.TemporaryDirectory() as folder:
                marker = Path(folder) / "first"
                if age:
                    marker.touch()
                    old = marker.stat().st_mtime - age * 60
                    os.utime(marker, (old, old))
                stubs = (
                    f"wget() {{ printf '%s' '{answer}'; return {failed}; }}\n"
                    f"kill() {{ touch '{folder}/killed'; }}\n"
                )
                done = subprocess.run(
                    ["sh", "-c", stubs + script.replace("/tmp/first", str(marker))],
                    check=False,
                )
                self.assertEqual(code, done.returncode, answer)
                self.assertEqual(killed, (Path(folder) / "killed").exists(), answer)

    def test_the_restart_policy_is_there(self):
        common = yaml.safe_load(
            (ROOT / "infra/common-optimizations.yml").read_text(encoding="utf-8")
        )["services"]["template-host-observer-med"]
        self.assertEqual("unless-stopped", common["restart"])


class OptionalIntegrationContractTests(unittest.TestCase):
    def test_explicit_targets_close_companions_for_direct_and_dependency_starts(self):
        from scripts.lib.document_governance.operations_catalog import _compose_mapping

        root = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
        services = {
            name: service
            for path in root["include"]
            for name, service in _compose_mapping(ROOT, PurePosixPath(path))[
                "services"
            ].items()
        }
        pairs = {
            "mng-pg": {"mng-pg-monitor-provision", "mng-pg-exporter"},
            "mng-valkey": {"mng-valkey-exporter"},
            "dev-pg": {"dev-pg-monitor-provision", "dev-pg-exporter"},
            "dev-valkey": {"dev-valkey-exporter"},
            "kafka-1": {"kafka-exporter"},
        }

        def missing_companions(targets):
            selected, pending = frozenset(), frozenset(targets)
            while pending:
                selected = selected | pending
                pending = (
                    frozenset(
                        dependency
                        for name in pending
                        for dependency, rule in services[name]
                        .get("depends_on", {})
                        .items()
                        if rule.get("required", True)
                    )
                    - selected
                )
            return (
                frozenset(
                    companion
                    for producer, companions in pairs.items()
                    if producer in selected
                    for companion in companions
                )
                - selected
            )

        policy = (
            ROOT
            / "docs/05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md"
        ).read_text()
        for producer in pairs:
            match = re.search(
                r"^\| `" + re.escape(producer) + r"` \| `([^`]+)` \|$", policy, re.M
            )
            self.assertIsNotNone(match, producer)
            self.assertFalse(missing_companions(match[1].split()), producer)
            self.assertTrue(missing_companions({producer}), producer)
        self.assertIn("mng-pg-exporter", missing_companions({"mng-pg-init"}))
        self.assertIn("kafka-exporter", missing_companions({"kafbat-ui"}))

    def test_every_producer_profile_selects_its_existing_exporter_and_provisioner(self):
        for path, producer, companions in (
            (
                "infra/04-data/mng-db/docker-compose.yml",
                "mng-valkey",
                ("mng-valkey-exporter",),
            ),
            (
                "infra/04-data/mng-db/docker-compose.yml",
                "mng-pg",
                ("mng-pg-monitor-provision", "mng-pg-exporter"),
            ),
            (
                "infra/04-data/dev-db/docker-compose.yml",
                "dev-pg",
                ("dev-pg-monitor-provision", "dev-pg-exporter"),
            ),
            (
                "infra/04-data/dev-db/docker-compose.yml",
                "dev-valkey",
                ("dev-valkey-exporter",),
            ),
            (
                "infra/05-messaging/kafka/docker-compose.yml",
                "kafka-1",
                ("kafka-exporter",),
            ),
        ):
            producer_profiles = set(_service(path, producer)["profiles"])
            for companion in companions:
                with self.subTest(producer=producer, companion=companion):
                    self.assertEqual(
                        producer_profiles, set(_service(path, companion)["profiles"])
                    )
                    self.assertNotIn(
                        companion, _service(path, producer).get("depends_on", {})
                    )

    def test_named_account_mount_lives_in_the_base_files_and_ollama_net_is_gone(self):
        root = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
        self.assertEqual(
            "./secrets/db/mng-valkey/n8n_password.txt",
            root["secrets"]["mng_valkey_n8n_password"]["file"],
        )
        valkey = _service("infra/04-data/mng-db/docker-compose.yml", "mng-valkey")
        for secret, file in (
            ("mng_valkey_n8n_password", "n8n_password.txt"),
            ("mng_valkey_oauth2_proxy_password", "oauth2_proxy_password.txt"),
            ("mng_valkey_airflow_password", "airflow_broker_password.txt"),
        ):
            self.assertIn(secret, valkey["secrets"])
            self.assertEqual(
                f"./secrets/db/mng-valkey/{file}", root["secrets"][secret]["file"]
            )
        self.assertEqual("1", str(valkey["environment"]["MNG_VALKEY_N8N_ENABLED"]))
        # N8n-worker reaches Ollama on server B over n8n_net.
        self.assertNotIn("n8n_ollama_net", root["networks"])
        for name in ("n8n", "n8n-worker"):
            service = _service("infra/07-workflow/n8n/docker-compose.yml", name)
            self.assertNotIn("n8n_ollama_net", service["networks"])

    @unittest.skipUnless(shutil.which("docker"), "docker CLI not available")
    def test_public_render_defaults_to_the_named_account_and_keeps_rollback(self):
        def render(rollback: bool = False):
            with tempfile.TemporaryDirectory() as directory:
                env = {
                    "PATH": os.environ["PATH"],
                    "COMPOSE_DISABLE_ENV_FILE": "1",
                    "DOCKER_CONFIG": directory,
                }
                if rollback:
                    env |= {
                        "N8N_VALKEY_USERNAME": "",
                        "N8N_VALKEY_SECRET": "mng_valkey_password",
                    }
                result = subprocess.run(
                    [
                        "docker",
                        "compose",
                        "--env-file",
                        ".env.example",
                        "--profile",
                        "mng",
                        "--profile",
                        "workflow-n8n",
                        "--profile",
                        "ollama",
                        "config",
                        "--format",
                        "json",
                    ],
                    cwd=ROOT,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=60,
                )
                return json.loads(result.stdout)

        base = render()
        shared = render(rollback=True)
        self.assertEqual(set(base["services"]), set(shared["services"]))
        for name in ("n8n", "n8n-worker"):
            named = base["services"][name]["environment"]
            fallback = shared["services"][name]["environment"]
            self.assertEqual("mng-valkey", named["QUEUE_BULL_REDIS_HOST"])
            self.assertEqual("n8n", named["QUEUE_BULL_REDIS_USERNAME"])
            self.assertEqual("0", named["QUEUE_BULL_REDIS_DB"])
            self.assertEqual(
                "/run/secrets/mng_valkey_n8n_password",
                named["QUEUE_BULL_REDIS_PASSWORD_FILE"],
            )
            self.assertEqual("", fallback["QUEUE_BULL_REDIS_USERNAME"])
            self.assertEqual("0", fallback["QUEUE_BULL_REDIS_DB"])
            self.assertEqual(
                "/run/secrets/mng_valkey_password",
                fallback["QUEUE_BULL_REDIS_PASSWORD_FILE"],
            )
        for name, service in base["services"].items():
            self.assertNotIn("n8n_ollama_net", service.get("networks", {}), name)
        self.assertNotIn("ollama", base["services"])


class OpenWebUiVectorStoreTests(unittest.TestCase):
    def test_no_vector_db_url_without_a_selected_vector_db(self) -> None:
        env = _service("labs/open-webui/docker-compose.yml", "open-webui")[
            "environment"
        ]
        if "VECTOR_DB_URL" in env:
            self.assertIn("VECTOR_DB", env)


class AiRuntimeContractTests(unittest.TestCase):
    """Open WebUI LAB limits; Ollama itself runs on server B (POL-0056-R14)."""

    def setUp(self) -> None:
        self.webui = _service("labs/open-webui/docker-compose.yml", "open-webui")

    def test_webui_image_is_the_requested_tag_pinned_by_digest(self) -> None:
        self.assertRegex(
            self.webui["image"],
            r"^ghcr\.io/open-webui/open-webui:v\d+\.\d+\.\d+-cuda@sha256:[0-9a-f]{64}$",
        )

    def test_webui_keeps_no_total_request_timeout(self) -> None:
        # A long streamed answer is not cut off.
        self.assertNotIn("AIOHTTP_CLIENT_TIMEOUT", self.webui["environment"])

    def test_webui_has_no_gpu_docker_socket_or_host_shell(self) -> None:
        for key in ("gpus", "runtime", "devices", "privileged"):
            self.assertNotIn(key, self.webui)
        # deploy may only reserve CPU and memory; a
        # device reservation, limits form or other deploy key stays refused.
        deploy = self.webui.get("deploy") or {}
        self.assertLessEqual(set(deploy), {"resources"})
        self.assertLessEqual(set(deploy.get("resources") or {}), {"reservations"})
        reserved = (deploy.get("resources") or {}).get("reservations") or {}
        self.assertLessEqual(set(reserved), {"cpus", "memory"})
        self.assertNotIn("docker.sock", str(self.webui["volumes"]))
        self.assertNotIn("TERMINAL_SERVER_CONNECTIONS", self.webui["environment"])
        self.assertTrue(
            self.webui["environment"]["WEBUI_SECRET_KEY_FILE"].startswith(
                "/app/backend/data/"
            )
        )

    def test_renovate_tracks_ollama_and_ignores_the_open_webui_lab(self) -> None:
        renovate = json.loads((ROOT / "renovate.json5").read_text(encoding="utf-8"))
        patterns = renovate["docker-compose"]["managerFilePatterns"]
        path = "infra/08-ai/ollama/docker-compose.yml"
        self.assertTrue(any(re.search(pattern[1:-1], path) for pattern in patterns))
        # 2026-11-10 owner decision: Open WebUI is a LAB, outside Renovate's scope.
        self.assertIn("labs/**", renovate["ignorePaths"])


class ComposeCoreReadinessExampleTests(unittest.TestCase):
    def test_example_holds_only_what_the_harness_reads(self) -> None:
        example = ROOT / "examples/operations/compose-core-readiness"
        self.assertEqual(
            {"compose.core-runtime.override.yml", "env.runtime.example"},
            {p.name for p in example.iterdir()},
        )
        for path in example.iterdir():
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("INFRA_SUBNET", text, path.name)
            self.assertNotIn("INFRA_GATEWAY", text, path.name)


class BlogIngestionGatewayTests(unittest.TestCase):
    """The Blog-data Gateway is opt-in; only the n8n worker and Traefik reach it."""

    def render(self, profiles=("mng", "workflow-n8n")):
        with tempfile.TemporaryDirectory() as directory:
            env = {
                "PATH": os.environ["PATH"],
                "COMPOSE_DISABLE_ENV_FILE": "1",
                "DOCKER_CONFIG": directory,
            }
            args = ["docker", "compose", "--env-file", ".env.example"]
            args.extend(("-f", "docker-compose.yml"))
            for profile in profiles:
                args.extend(("--profile", profile))
            args.extend(("config", "--format", "json"))
            result = subprocess.run(
                args,
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            self.assertEqual(0, result.returncode, result.stderr)
            return json.loads(result.stdout)

    @unittest.skipUnless(shutil.which("docker"), "docker CLI not available")
    def test_existing_selections_do_not_start_the_gateway(self):
        self.assertNotIn("blog-ingestion", self.render()["services"])

    @unittest.skipUnless(shutil.which("docker"), "docker CLI not available")
    def test_gateway_is_pinned_isolated_and_least_privileged(self):
        # core brings Traefik, the only other export-network member.
        before = self.render(profiles=("core", "mng", "workflow-n8n"))["services"]
        merged = self.render(profiles=("core", "mng", "workflow-n8n", "blog-ingestion"))
        self.assertEqual(set(before) | {"blog-ingestion"}, set(merged["services"]))
        members = {
            name
            for name, service in merged["services"].items()
            if "n8n_blog_ingest_net" in service.get("networks", {})
        }
        self.assertEqual({"n8n-worker", "blog-ingestion"}, members)
        # Windows B reaches exports only through Traefik's exact-path routes.
        exporters = {
            name
            for name, service in merged["services"].items()
            if "blog_export_net" in service.get("networks", {})
        }
        self.assertEqual({"traefik", "blog-ingestion"}, exporters)
        for name in ("n8n_blog_ingest_net", "blog_export_net"):
            network = merged["networks"][name]
            self.assertTrue(network["internal"], name)
            self.assertEqual(
                "isolated",
                network["driver_opts"]["com.docker.network.bridge.gateway_mode_ipv4"],
                name,
            )

        gateway = merged["services"]["blog-ingestion"]
        # Built locally from a reviewed Blog-data commit; never pulled.
        self.assertRegex(gateway["image"], r"^hy-home/blog-ingestion:[0-9a-f]{40}$")
        # Blog-data commit 351e6dde47: schema 7 unchanged. The queue of the
        # Drive reports keeps a repeated run beside the first one.
        self.assertEqual(
            "hy-home/blog-ingestion:351e6dde47cf9c1c25893940b43c0260a9a304d5",
            gateway["image"],
        )
        self.assertEqual("never", gateway["pull_policy"])
        self.assertEqual(["blog-ingestion"], gateway["profiles"])
        # The metrics network carries only the listener bound to its fixed
        # address; SecondaryListenerContractTests checks its members.
        self.assertEqual(
            {"n8n_blog_ingest_net", "blog_export_net", "blog_ingestion_metrics_net"},
            set(gateway["networks"]),
        )
        self.assertEqual(
            "10.250.58.2",
            gateway["networks"]["blog_ingestion_metrics_net"]["ipv4_address"],
        )
        for absent in ("ports", "secrets", "environment"):
            self.assertNotIn(absent, gateway)
        self.assertEqual("10001:10001", gateway["user"])
        self.assertTrue(gateway["read_only"])
        self.assertEqual(["ALL"], gateway["cap_drop"])
        self.assertIn("no-new-privileges:true", gateway["security_opt"])
        self.assertIn("healthcheck", gateway)
        mounts = {volume["target"]: volume for volume in gateway["volumes"]}
        self.assertEqual({"/data", "/run/config.json"}, set(mounts))
        self.assertTrue(mounts["/run/config.json"]["read_only"])
        self.assertFalse(mounts["/data"].get("read_only", False))
        for mount in mounts.values():
            self.assertEqual("bind", mount["type"])
        # Some Compose versions omit false defaults when rendering; read the source.
        source = yaml.load(
            (ROOT / "infra/07-workflow/n8n/docker-compose.yml").read_text(),
            Loader=yaml.SafeLoader,
        )["services"]["blog-ingestion"]["volumes"]
        self.assertEqual(
            [False, False], [v["bind"]["create_host_path"] for v in source]
        )


if __name__ == "__main__":
    unittest.main()
