"""Wiki observability rules, operations contract and an isolated restore drill.

Static tests always run. The promtool test needs the cached Prometheus image;
the restore drill needs HYHOME_INTEGRATION=1 and throwaway containers. A skip
is NOT_RUN, never a pass.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import secrets
import subprocess
import time
import unittest
from pathlib import Path

import yaml

from tests.validation import test_wiki_shared_resources as shared

ROOT = Path(__file__).resolve().parents[2]
RULES = (
    ROOT
    / "infra/06-observability/prometheus/config/alert_rules/alert_rules.local.wiki.yml"
)
CASES = ROOT / "tests/validation/fixtures/wiki-alerts.test.yml"
CONTRACT = (
    ROOT
    / "infra/09-platform-ops/project-registration/wiki-consumer/operations-contract.json"
)
CONSUMER = (
    ROOT / "infra/09-platform-ops/project-registration/wiki-consumer/wiki-consumer.json"
)
PROM_IMAGE = "sha256:a6f2ddb4d32d78318cb4b13444db5bc15121785be19b74599ae1067a9a20761c"
INTEGRATION = os.environ.get("HYHOME_INTEGRATION") == "1"
OPS = json.loads(CONTRACT.read_text(encoding="utf-8"))
RULE_DOC = yaml.safe_load(RULES.read_text(encoding="utf-8"))
DEPENDENCY_METRICS = {"ollama_up", "ollama_model_info"}
SERIES_LABELS = {"job", "instance", "expected_state", "model_name", "service_name"}


def _rules():
    return [rule for group in RULE_DOC["groups"] for rule in group["rules"]]


class OperationsContractTests(unittest.TestCase):
    def test_rules_use_only_contract_metrics_and_bounded_labels(self):
        metrics = set(OPS["observability"]["metrics"]) | DEPENDENCY_METRICS
        labels = set(OPS["observability"]["label_values"]) | SERIES_LABELS
        for rule in _rules():
            with self.subTest(rule["alert"]):
                used = set(
                    re.findall(r"\b(wiki_[a-z_]+|ollama_[a-z_]+)\b", rule["expr"])
                )
                self.assertTrue(used <= metrics, used - metrics)
                matchers = set(re.findall(r"([a-z_]+)\s*!?=~?\s*\"", rule["expr"]))
                grouped = {
                    g.strip()
                    for part in re.findall(r"(?:by|on) \(([^)]*)\)", rule["expr"])
                    for g in part.split(",")
                }
                self.assertTrue(
                    (matchers | grouped) <= labels, (matchers | grouped) - labels
                )
                self.assertIn(rule["labels"]["severity"], {"warning", "critical"})
                self.assertTrue(
                    rule["annotations"]["runbook_url"].endswith("0112-llm-wiki.md")
                )

    def test_metric_labels_never_carry_forbidden_fields(self):
        observability = OPS["observability"]
        forbidden = set(observability["forbidden_fields"])
        for name, metric in observability["metrics"].items():
            with self.subTest(name):
                self.assertFalse(set(metric["labels"]) & forbidden)
                self.assertTrue(
                    set(metric["labels"]) <= set(observability["label_values"])
                )
        ids = set(observability["correlation"]["ids"])
        every = {lab for m in observability["metrics"].values() for lab in m["labels"]}
        self.assertFalse(ids & every, "correlation IDs must not become metric labels")

    def test_backup_covers_every_owned_data_class(self):
        classes = {item["class"] for item in OPS["backup"]}
        self.assertTrue(
            {"canonical", "derived", "original", "custody", "configuration"} <= classes
        )
        derived = next(i for i in OPS["backup"] if i["class"] == "derived")
        self.assertIn("vault-notes keeps its own contract", derived["mechanism"])
        order = OPS["restore_order"]
        self.assertLess(
            order.index("apply tombstones"),
            order.index("regenerate vectors for live chunks only"),
        )
        # Tokens and rights that a restore brings back end before any vector
        # returns and before the API is opened, and a target without an
        # alias gets it created instead of a switch that would refuse.
        revocation = next(i for i, s in enumerate(order) if "`callers end" in s)
        self.assertIn("before the API is opened", order[revocation])
        self.assertLess(order.index("apply tombstones"), revocation)
        self.assertLess(
            revocation, order.index("regenerate vectors for live chunks only")
        )
        alias = next(s for s in order if "alias" in s and "verified generation" in s)
        for word in ("create", "switch", "no alias", "never delete"):
            self.assertIn(word, alias)
        consumer = json.loads(CONSUMER.read_text(encoding="utf-8"))
        self.assertNotEqual(
            consumer["operations"]["rpo_seconds"]["status"], "CONFIRMED"
        )

    def test_new_wiki_state_has_a_backup_and_restore_rule(self):
        # v6.5 P12-T04: the dispatch intent store (P12-T03) and the alias
        # fence ledger (P12-T02) are state a restore must not reset.
        by_data = {item["data"]: item for item in OPS["backup"]}
        intent = next(
            v for k, v in by_data.items() if "dispatch sender intent" in k.lower()
        )
        self.assertEqual(intent["class"], "state")
        self.assertIn("wiki_dispatch_intent", intent["data"])
        self.assertIn("pgBackRest", intent["mechanism"])
        fence = next(v for k, v in by_data.items() if "fence ledger" in k)
        self.assertEqual(fence["class"], "state")
        self.assertIn("not backed up", fence["mechanism"])
        order = OPS["restore_order"]
        reconcile = next(i for i, s in enumerate(order) if "open dispatch intent" in s)
        self.assertIn("unknown", order[reconcile])
        self.assertLess(reconcile, order.index("switch consumers"))
        ledger = next(i for i, s in enumerate(order) if "fence ledger" in s)
        alias = next(
            i
            for i, s in enumerate(order)
            if "alias" in s and "verified generation" in s
        )
        self.assertLess(ledger, alias)
        self.assertIn("never below", order[ledger])

    def test_statuses_match_the_retrieval_contract(self):
        schema = json.loads(
            (CONTRACT.parent / "retrieval-response.schema.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(
            set(OPS["observability"]["label_values"]["status"]),
            set(schema["properties"]["status"]["enum"]),
        )


class WikiAlertRuleNativeTests(unittest.TestCase):
    def test_promtool_cases(self):
        try:
            present = subprocess.run(
                ["docker", "image", "inspect", PROM_IMAGE],
                capture_output=True,
                check=False,
                timeout=30,
            )
        except subprocess.TimeoutExpired, OSError:
            self.skipTest("NOT_RUN: cached promtool container did not finish")
        if present.returncode:
            self.skipTest("NOT_RUN: the running Prometheus image is not cached")
        try:
            result = subprocess.run(
                [
                    "docker", "run", "--rm", "--network", "none", "--read-only",
                    "--tmpfs", "/tmp:size=32m", "--entrypoint", "/bin/promtool",
                    "--mount", f"type=bind,src={RULES.parent},dst=/rules,readonly",
                    "--mount", f"type=bind,src={CASES},dst=/p/cases.yml,readonly",
                    "--workdir", "/p", PROM_IMAGE, "test", "rules", "/p/cases.yml",
                ],
                capture_output=True, text=True, check=False, timeout=120,
            )  # fmt: skip
        except subprocess.TimeoutExpired, OSError:
            self.skipTest("NOT_RUN: cached promtool container did not finish")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)


def _vector(text: str) -> list[float]:
    digest = hashlib.sha256(text.encode()).digest()
    return [(digest[i % 32] - 127.5) / 128 for i in range(768)]


SCHEMA_SQL = """
CREATE TABLE llm_wiki.chunks (id int PRIMARY KEY, path text NOT NULL, body text NOT NULL,
  generation int NOT NULL, tombstoned boolean NOT NULL DEFAULT false);
CREATE TABLE llm_wiki.jobs (job_id text PRIMARY KEY, idempotency_key text UNIQUE NOT NULL,
  state text NOT NULL);
CREATE TABLE llm_wiki.receipts (job_id text REFERENCES llm_wiki.jobs, generation int NOT NULL,
  verified boolean NOT NULL);
INSERT INTO llm_wiki.chunks VALUES (1,'docs/a.md','alpha',1,false),(2,'docs/b.md','beta',1,false),
  (3,'docs/c.md','gamma',1,true);
INSERT INTO llm_wiki.jobs VALUES ('j1','source-refresh:2026-11-30','succeeded');
INSERT INTO llm_wiki.receipts VALUES ('j1',1,true);
GRANT INSERT ON llm_wiki.jobs TO hy_home_llm_wiki_runtime;
"""
DIGEST_SQL = (
    "SELECT md5(string_agg(id || ':' || path || ':' || body || ':' || tombstoned, ','"
    " ORDER BY id)) || ' ' || (SELECT count(*) FROM llm_wiki.jobs) || ' '"
    " || (SELECT count(*) FROM llm_wiki.receipts) FROM llm_wiki.chunks;"
)
PG_ARGS = (
    "--network", "none", "--user", "postgres", "--cap-drop", "ALL", "--memory", "768m",
    "--tmpfs", "/var/lib/postgresql:rw,mode=1777,size=512m",
    "--tmpfs", "/var/run/postgresql:rw,mode=1777,size=16m",
    "--entrypoint", "/bin/sh", shared.PG_IMAGE, "-ceu",
    "initdb -D /var/lib/postgresql/data --auth-local=trust --auth-host=reject"
    " --username=postgres; exec postgres -D /var/lib/postgresql/data -c listen_addresses=''"
    " -c unix_socket_directories=/var/run/postgresql -c shared_preload_libraries=timescaledb",
)  # fmt: skip


@unittest.skipUnless(
    INTEGRATION, "NOT_RUN: set HYHOME_INTEGRATION=1 for the restore drill"
)
class IsolatedRestoreDrillTests(unittest.TestCase):
    def _pg(self):
        fixture = shared.IsolatedPostgresTests()
        fixture.pg = shared._Owned(PG_ARGS)
        self.addCleanup(fixture.pg.remove)
        for _ in range(120):
            ready = shared._docker(
                "exec", fixture.pg.id, "pg_isready", "-U", "postgres", check=False
            )
            if ready.returncode == 0:
                break
            time.sleep(0.5)
        self.assertEqual(fixture.provision(shared.PG_MANIFEST).returncode, 0)
        return fixture

    def _qdrant(self, key):
        qd = shared._Owned(
            (
                "-p", "127.0.0.1::6333", "--memory", "512m",
                "-e", f"QDRANT__SERVICE__API_KEY={key}", "-e", "QDRANT__SERVICE__JWT_RBAC=true",
                "-e", "QDRANT__TELEMETRY_DISABLED=true",
                "--tmpfs", "/qdrant/storage:uid=1000,gid=1000,size=256m", shared.QDRANT_IMAGE,
            )
        )  # fmt: skip
        self.addCleanup(qd.remove)
        port = shared._docker("port", qd.id, "6333/tcp").stdout.split(":")[-1].strip()
        url = f"http://127.0.0.1:{port}"
        admin = shared.collection.Qdrant(url, key)
        for _ in range(120):
            try:
                if admin.call("GET", "/collections")[0] == 200:
                    break
            except OSError:
                pass
            time.sleep(0.5)
        return url, admin

    def test_independent_restore_regenerates_without_deleted_bodies(self):
        db, roles = shared.PG_MANIFEST["database"], shared.PG_MANIFEST["roles"]
        source = self._pg()
        setup = f"SET ROLE {roles['owner']};\n" + SCHEMA_SQL
        self.assertEqual(source.sql(roles["migrator"], db, setup).returncode, 0)
        before = source.sql("postgres", db, DIGEST_SQL).stdout.strip()
        dump = shared._docker(
            "exec",
            source.pg.id,
            "pg_dump",
            "-U",
            "postgres",
            "-d",
            db,
            "--clean",
            "--if-exists",
        ).stdout

        started = time.monotonic()
        target = self._pg()
        restored = target.sql("postgres", db, dump)
        self.assertEqual(restored.returncode, 0, restored.stderr[-300:])
        self.assertEqual(target.sql("postgres", db, DIGEST_SQL).stdout.strip(), before)
        again = target.sql(
            roles["runtime"], db,
            "INSERT INTO llm_wiki.jobs VALUES ('j2','source-refresh:2026-11-30','pending');",
        )  # fmt: skip
        self.assertNotEqual(
            again.returncode, 0, "the same idempotency key applied twice"
        )
        self.assertIn("duplicate key", again.stderr)
        live = target.sql(
            "postgres", db,
            "SELECT id || '|' || body FROM llm_wiki.chunks WHERE NOT tombstoned ORDER BY id;",
        ).stdout.split()  # fmt: skip

        key = secrets.token_hex(24)
        url, admin = self._qdrant(key)
        spec = copy.deepcopy(shared.Q_SPEC)
        self.assertIn("alias", shared.collection.provision(spec, admin))
        name, alias = spec["collection"], spec["alias"]
        exp = int(time.time()) + 600
        rw = shared.collection.Qdrant(
            url,
            shared._jwt(
                key, {"exp": exp, "access": [{"collection": name, "access": "rw"}]}
            ),
        )
        reader = shared.collection.Qdrant(
            url,
            shared._jwt(
                key, {"exp": exp, "access": [{"collection": alias, "access": "r"}]}
            ),
        )
        points = [
            {
                "id": int(row.split("|")[0]),
                "vector": _vector(row.split("|")[1]),
                "payload": {"generation": 1},
            }
            for row in live
        ]
        upsert = rw.call(
            "PUT", f"/collections/{name}/points?wait=true", {"points": points}
        )
        self.assertEqual(upsert[0], 200)
        status, body = reader.call(
            "POST", f"/collections/{alias}/points/scroll", {"limit": 10}
        )
        rto = time.monotonic() - started
        self.assertEqual(status, 200)
        ids = sorted(p["id"] for p in body["result"]["points"])
        self.assertEqual(
            ids, [1, 2], "a tombstoned chunk came back or a live one is missing"
        )
        denied = reader.call("POST", f"/collections/{name}/points/scroll", {"limit": 1})
        self.assertEqual(denied[0], 403)
        print(f"\nrestore drill: synthetic RTO {rto:.1f}s, digest {before}", flush=True)


if __name__ == "__main__":
    unittest.main()
