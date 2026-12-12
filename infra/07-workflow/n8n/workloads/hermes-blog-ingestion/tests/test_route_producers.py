"""Route to producer map (deploy/route-producers.json, TSK-0052 E03).

The static tests always run. The offline test starts the blog-data Gateway
(SPEC-0167 WU-0002) with this map and synthetic credentials on loopback and
proves a Publisher credential cannot use a Hermes route; it runs only when
HYHOME_BLOGDATA_ROOT names a blog-data checkout at dev 95320feb or later.
"""

import hashlib
import http.client
import json
import os
import shutil
import signal
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar

import yaml

WORKLOAD = Path(__file__).resolve().parents[1]
REPO = WORKLOAD.parents[4]
MAP = json.loads((WORKLOAD / "deploy" / "route-producers.json").read_text())
DYNAMIC = REPO / "infra" / "01-gateway" / "traefik" / "dynamic" / "blog-export.yml"
SCOPES = ("ingest", "read", "attest", "export_read", "export_ack")
# The live route_producers: Hermes on every Hermes route, gmail on ingest
# (SPEC-0174) and on read and triage for the operator (SPEC-0175), owner 2026-12-12.
LIVE = {
    "ingest": ["hermes", "gmail"],
    "read": ["hermes", "gmail"],
    "attest": ["hermes"],
    "export_read": ["hermes"],
    "export_ack": ["hermes"],
    "delivery_read": ["hermes"],
    "triage": ["gmail"],
}
BLOGDATA = os.environ.get("HYHOME_BLOGDATA_ROOT")


class RouteMapTest(unittest.TestCase):
    def test_every_gateway_router_is_mapped_with_its_method(self):
        routers = yaml.safe_load(DYNAMIC.read_text())["http"]["routers"]
        mapped = {r["router"]: r for r in MAP["routes"]}
        for name, router in routers.items():
            if router["service"] != "blog-ingestion-export":
                continue
            self.assertIn(name, mapped, name)
            self.assertIn(f"Method(`{mapped[name]['method']}`)", router["rule"], name)
            self.assertEqual("active", mapped[name]["status"], name)
        for route in MAP["routes"]:
            if route["status"] == "active" and route["router"].startswith("blog-"):
                self.assertIn(route["router"], routers, route["router"])

    def test_scopes_match_the_live_setting_and_the_publisher_is_off(self):
        # Owner 2026-12-09 (SPEC-0276 TSK-0053): the Publisher stays off until
        # its own approval, route and credential. gmail never signs, exports,
        # ACKs or reads deliveries.
        allowed = MAP["gateway_route_producers"]
        self.assertEqual(LIVE, allowed)
        for scope in ("attest", "export_read", "export_ack", "delivery_read"):
            self.assertNotIn("gmail", allowed[scope], scope)
        self.assertTrue(all("publisher" not in p for p in allowed.values()))
        for route in MAP["routes"]:
            if route["status"] == "active":
                self.assertIn(
                    route["producer"], allowed[route["scope"]], route["route"]
                )
            else:
                self.assertTrue(route["status"].startswith("disabled"), route["route"])
                self.assertNotIn(
                    route["producer"], allowed[route["scope"]], route["route"]
                )
                self.assertFalse(route["router"].startswith("blog-"), route["route"])

    def test_the_map_carries_no_secret(self):
        text = json.dumps(MAP).lower().replace("no token, digest or secret", "")
        for word in ("token", "secret", "password", "bearer", "sha256"):
            self.assertNotIn(word, text)


@unittest.skipUnless(
    BLOGDATA and shutil.which("node"),
    "set HYHOME_BLOGDATA_ROOT to a blog-data checkout at dev 95320feb or later",
)
class OfflineCrossProducerTest(unittest.TestCase):
    # The planned HOME credential set is Hermes on every scope. The Publisher
    # token exists only as a stray credential the Gateway must refuse.
    TOKENS: ClassVar[dict] = {
        ("hermes", "ingest"): "synthetic-hermes-ingest",
        ("hermes", "read"): "synthetic-hermes-read-attest",
        ("hermes", "export_read"): "synthetic-hermes-export-read",
        ("hermes", "export_ack"): "synthetic-hermes-export-ack",
        ("publisher", "ingest"): "synthetic-publisher-ingest",
    }
    PLANNED = ("hermes",)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.proc = None
        self.addCleanup(self.stop)

    @staticmethod
    def credential(producer, scope, token):
        return {
            "producer": producer,
            "token_sha256": hashlib.sha256(token.encode()).hexdigest(),
            # One Hermes credential carries read and attest together, as the Attester's.
            "scopes": ["read", "attest"] if scope == "read" else [scope],
        }

    def serve(self, credentials):
        config = self.root / "gateway.json"
        config.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "data_dir": str(self.root / "data"),
                    "host": "127.0.0.1",
                    "port": 0,
                    "credentials": credentials,
                    # The Hermes scopes this test exercises (95320feb has no
                    # delivery_read or triage scope).
                    "route_producers": {
                        k: MAP["gateway_route_producers"][k] for k in SCOPES
                    },
                }
            )
        )
        config.chmod(0o600)
        self.stop()
        self.proc = subprocess.Popen(
            [
                "node",
                "scripts/ops/ingestion-gateway.mjs",
                "serve",
                "--config",
                str(config),
            ],
            cwd=BLOGDATA,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        line = self.proc.stdout.readline()
        if not line:
            self.proc.wait(10)
            return None
        self.port = json.loads(line)["port"]
        return self.port

    def stop(self):
        if self.proc is None:
            return
        if self.proc.poll() is None:
            self.proc.send_signal(signal.SIGTERM)
            self.proc.wait(10)
        self.proc.stdout.close()
        self.proc = None

    def planned(self):
        return [
            self.credential(p, s, t)
            for (p, s), t in self.TOKENS.items()
            if p in self.PLANNED
        ]

    def stray_publisher(self):
        return self.credential(
            "publisher", "ingest", self.TOKENS[("publisher", "ingest")]
        )

    def test_startup_refuses_a_publisher_credential_on_a_hermes_scope(self):
        for scope in ("read", "export_read", "export_ack"):
            extra = self.credential("publisher", scope, f"synthetic-publisher-{scope}")
            self.assertIsNone(self.serve([*self.planned(), extra]), scope)
            self.assertNotEqual(0, self.proc.returncode, scope)
        self.assertIsNotNone(self.serve(self.planned()))

    def call(self, method, path, producer, scope, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Authorization": f"Bearer {self.TOKENS[(producer, scope)]}"}
        if body is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(body).encode()
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        answer = response.status, json.loads(response.read() or b"null")
        connection.close()
        return answer

    def report(self, producer, run):
        payload = json.loads(
            subprocess.run(
                [
                    "node",
                    "--input-type=module",
                    "-e",
                    "import {report} from './tests/workspace/ingestion-export-fixtures.mjs';"
                    "console.log(JSON.stringify(report('25674fbc0bf3',process.argv[1],"
                    "[['devops','item']])));",
                    run,
                ],
                cwd=BLOGDATA,
                capture_output=True,
                text=True,
                check=True,
                timeout=60,
            ).stdout
        )
        payload["producer"] = producer
        return payload

    def test_startup_refuses_a_stray_publisher_ingest_credential(self):
        # With ingest Hermes-only, any Publisher credential is a configuration
        # error: the Gateway does not start, so a Publisher can never submit.
        # Applying this map live therefore needs a config with no Publisher entry.
        self.assertIsNone(self.serve([*self.planned(), self.stray_publisher()]))
        self.assertNotEqual(0, self.proc.returncode)

    def test_hermes_keeps_its_routes(self):
        self.assertIsNotNone(self.serve(self.planned()))
        status, receipt = self.call(
            "POST", "/v1/ingestions", "hermes", "ingest", self.report("hermes", "run")
        )
        self.assertEqual(201, status)
        rid = receipt["id"]
        status, page = self.call(
            "GET", "/v1/attestation-queue?limit=10&after=0", "hermes", "read"
        )
        self.assertEqual(200, status)
        self.assertEqual([rid], [i["report_id"] for i in page["items"]])

    def test_hermes_cannot_forge_another_producer_or_cross_routes(self):
        self.assertIsNotNone(self.serve(self.planned()))
        # The credential, never the request body, decides the producer.
        forged = self.report("publisher", "forged-run")
        self.assertEqual(
            (403, {"error": "FORBIDDEN"}),
            self.call("POST", "/v1/ingestions", "hermes", "ingest", forged),
        )
        rid = self.call(
            "POST", "/v1/ingestions", "hermes", "ingest", self.report("hermes", "own")
        )[1]["id"]
        # The ingest credential holds no other scope.
        for method, path, body in (
            ("GET", "/v1/attestation-queue?limit=10&after=0", None),
            ("GET", f"/v1/ingestions/{rid}/request", None),
            ("GET", "/v1/exports?limit=10", None),
            ("POST", f"/v1/exports/{rid}/acks", {}),
        ):
            status, _ = self.call(method, path, "hermes", "ingest", body)
            self.assertIn(status, (401, 403), path)


if __name__ == "__main__":
    unittest.main()
