"""Behavior tests for scripts/validation/check-wiki-consumer.py."""

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location(
    "check_wiki_consumer", ROOT / "scripts/validation/check-wiki-consumer.py"
)
checker = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(checker)

CONTRACT = json.loads(checker.CONTRACT.read_text(encoding="utf-8"))
SCHEMA = json.loads(checker.SCHEMA.read_text(encoding="utf-8"))
LEDGER = json.loads(checker.LEDGER.read_text(encoding="utf-8"))


def _resource(doc, ident):
    return next(r for r in doc["resources"] if r["id"] == ident)


class WikiConsumerContractTests(unittest.TestCase):
    def _errors(self, mutate):
        doc = copy.deepcopy(CONTRACT)
        mutate(doc)
        return checker.check(doc, SCHEMA, LEDGER)

    def assertRefused(self, mutate, fragment):
        errors = self._errors(mutate)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_repository_contract_passes(self):
        self.assertEqual(checker.main([]), 0)

    def test_missing_owner_fails(self):
        def drop(doc):
            del doc["product"]["repository"]["owner"]

        self.assertRefused(drop, "'owner' is a required property")
        self.assertRefused(
            lambda d: d["handoffs"][0].update(consumer="nobody"), "unknown owner nobody"
        )

    def test_widened_scope_fails(self):
        self.assertRefused(
            lambda d: _resource(d, "wiki-vector")["access"].append("manage"), "schema"
        )
        self.assertRefused(
            lambda d: _resource(d, "wiki-vector")["access"].append("migrate"),
            "widens the vector scope",
        )

        def reuse_vault_notes(doc):
            _resource(doc, "wiki-vector")["allocation"].update(
                value="vault-notes", status="CONFIRMED"
            )

        self.assertRefused(reuse_vault_notes, "vault-notes belongs to another owner")

    def test_missing_resource_fails(self):
        self.assertRefused(
            lambda d: _resource(d, "wiki-db").update(service="wiki-pg/internal"),
            "is not in the interface ledger",
        )
        self.assertRefused(
            lambda d: d["consumers"][0].update(client="CL-NOWHERE"),
            "not in the ledger clients",
        )
        self.assertRefused(
            lambda d: d["reuses"][0].update(path="infra/none.schema.json"),
            "file does not exist",
        )

    def test_version_mismatch_fails(self):
        self.assertRefused(
            lambda d: d["reuses"][0].update(
                id="urn:hyhome:wiki-preparation:consumer-manifest:v2"
            ),
            "version mismatch",
        )
        self.assertRefused(
            lambda d: d["sources"][0].update(ref="main"),
            "buenhyden/blog-data@dev: missing or on another ref",
        )
        self.assertRefused(lambda d: d["sources"][0].update(revision="main"), "schema")

    # C10 (F3): Wiki resources never take a workspace agent store or another
    # owner's database, and the Wiki provision manifest keeps its own identity.
    def test_no_tracked_compose_line_or_symlink_reaches_an_agent_store(self):
        self.assertEqual([], checker.check_store_isolation(ROOT))
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "infra").mkdir()
            compose = root / "infra" / "docker-compose.yml"
            compose.write_text("services:\n  wiki:\n    image: x\n")
            (root / "ok-link").symlink_to("infra")
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            self.assertEqual([], checker.check_store_isolation(root))
            for line in (
                "    volumes: ['../.workspace-memory:/data']",
                "    volumes: ['..:/repo']",
                "    env_file: [../.workspace-capture/capture.sqlite3]",
                "    volumes: ['${UNSET:-..}:/repo']",
                "    volumes: ['${HOST_ROOT}/.workspace-memory:/m']",
                "    build: {context: .., additional_contexts: {x: ..}}",
                "    volumes: !override ['../.workspace-memory:/data']",
                "    volumes: ['${UNSET:-${ALSO_UNSET:-..}}:/repo']",
                "    volumes: ['${PWD:+..}:/repo']",
                "    volumes: ['../${UNSET}:/data']",
                "    volumes: ['${UNSET}..:/repo']",
                "    volumes: ['${UNSET:+..}:/repo']",
            ):
                with self.subTest(line=line):
                    compose.write_text("services:\n  wiki:\n" + line + "\n")
                    self.assertTrue(checker.check_store_isolation(root))
            other = root / "infra" / "common.yml"
            other.write_text("services:\n  base:\n    volumes: ['..:/all']\n")
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            self.assertIn("common.yml", " ".join(checker.check_store_isolation(root)))
            compose.write_text("services:\n  wiki:\n    image: x\n")
            other.write_text(
                "services:\n  b:\n    build: {context: .., dockerfile: infra/D}\n"
            )
            (root / "infra" / "D.dockerignore").write_text("*\n!infra/x\n")
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            self.assertEqual([], checker.check_store_isolation(root))
            other.write_text(
                "services:\n  b:\n    build:\n      context: ..\n      dockerfile: infra/D\n"
                "      additional_contexts: {m: ../.workspace-memory}\n"
            )
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            self.assertIn("common.yml", " ".join(checker.check_store_isolation(root)))
            for rules in ("*\n!.workspace-*\n", "*\n!**\n"):
                (root / "infra" / "D.dockerignore").write_text(rules)
                other.write_text(
                    "services:\n  b:\n    build: {context: .., dockerfile: infra/D}\n"
                )
                subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
                self.assertIn(
                    "common.yml", " ".join(checker.check_store_isolation(root))
                )
            (root / "infra" / "D.dockerignore").write_text("!.workspace-memory\n")
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            self.assertIn("common.yml", " ".join(checker.check_store_isolation(root)))
            other.write_text("volumes:\n  v:\n    driver_opts: {device: ..}\n")
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            self.assertIn("volumes.v", " ".join(checker.check_store_isolation(root)))
            other.write_text("services: [unclosed\n  x: ../.workspace-memory\n")
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            self.assertIn("common.yml", " ".join(checker.check_store_isolation(root)))
            other.unlink()
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            compose.write_text("services:\n  wiki:\n    image: x\n")
            (root / "store-link").symlink_to(".workspace-memory")
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            self.assertIn("symlink", " ".join(checker.check_store_isolation(root)))

    def test_workspace_stores_and_foreign_databases_are_refused(self):
        for value, fragment in (
            ("/home/x/.workspace-capture/memory.sqlite3", "workspace agent store"),
            ("capture.sqlite3", "workspace agent store"),
            ("capacity.sqlite3", "workspace agent store"),
            ("/srv/.workspace-memory/x", "workspace agent store"),
            ("analysis.sqlite3", "workspace agent store"),
            ("n8n", "belongs to another owner"),
            ("opsflow_dev", "belongs to another owner"),
        ):
            with self.subTest(value=value):

                def mutate(doc, value=value):
                    _resource(doc, "wiki-db")["allocation"]["value"] = value

                self.assertRefused(mutate, fragment)

    # LLM Wiki v6.7 R114: Kafka is not selected, so no Wiki resource may sit
    # on the broker, its init job, its exporter or its UI.
    def test_kafka_is_not_allocated_while_not_selected(self):
        for service in (
            "kafka-1/internal",
            "kafka-init/internal",
            "kafbat-ui/internal",
        ):
            with self.subTest(service=service):

                def mutate(doc, service=service):
                    doc["resources"].append(
                        {
                            "id": "wiki-events",
                            "kind": "queue",
                            "service": service,
                            "allocation": {
                                "value": None,
                                "status": "PLANNED_OUTPUT",
                                "owner": "WIKI-02",
                                "need": "domain events",
                            },
                            "access": ["enqueue"],
                            "owner": "WIKI-02",
                        }
                    )

                self.assertRefused(mutate, "Kafka is not selected for the Wiki")

    def test_the_wiki_provision_keeps_its_own_identity(self):
        provision = ROOT / "infra/04-data/dev-db/pg/provision"
        self.assertEqual([], checker._check_provision(provision))
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for name in ("opsflow.json", "hy-home-llm-wiki.json"):
                (folder / name).write_text((provision / name).read_text())
            wiki = json.loads((folder / "hy-home-llm-wiki.json").read_text())
            wiki["schema"] = "ops_flow"
            (folder / "hy-home-llm-wiki.json").write_text(json.dumps(wiki))
            self.assertTrue(
                any("ops_flow" in e for e in checker._check_provision(folder))
            )

    def test_planned_output_is_not_an_existing_resource(self):
        self.assertRefused(
            lambda d: _resource(d, "wiki-db")["allocation"].update(value="wiki_db"),
            "PLANNED_OUTPUT value presented as existing",
        )

        def confirm_before_project(doc):
            doc["product"]["project_id"].update(value=None, status="PLANNED_OUTPUT")
            _resource(doc, "wiki-db")["allocation"].update(
                value="wiki_db", status="CONFIRMED"
            )

        self.assertRefused(
            confirm_before_project, "allocation confirmed before the project ID"
        )

    def test_source_rights_and_completeness(self):
        self.assertRefused(
            lambda d: d["sources"][3]["tree"].update(truncated=True),
            "allowed on a truncated tree",
        )
        self.assertRefused(
            lambda d: d["sources"][3]["rights"].update(
                basis="unverified", granted_by=None, granted_on=None
            ),
            "allowed without a recorded rights grant",
        )
        self.assertRefused(
            lambda d: d["sources"][3]["tree"]["submodules"].append("vendor/sub"),
            "submodule vendor/sub is not excluded",
        )

    def test_blog_data_follows_its_own_manifest(self):
        # #1368 and blog-data's 2026-12-01 request: this repository is public, so
        # the blog-data entry carries only identity, rights and the list digest.
        self.assertRefused(
            lambda d: d["sources"][0].pop("provision"),
            "schema: sources/0: 'revision' is a required property",
        )
        for field, value in (
            ("revision", "a" * 40),
            ("include", ["notes/"]),
            ("topics", ["notes"]),
        ):
            with self.subTest(field=field):
                self.assertRefused(
                    lambda d, f=field, v=value: d["sources"][0].update({f: v}),
                    f"buenhyden/blog-data: {field} belongs in the private config",
                )
        self.assertRefused(
            lambda d: d["sources"][0]["provision"]["listing"].update(digest="abc"),
            "schema",
        )

    def test_public_check_never_reads_the_private_input(self):
        # SPEC-0274 TSK-0011: a public pass says nothing about the private input.
        with tempfile.TemporaryDirectory() as folder:
            private = Path(folder) / "blog-data.private.json"
            private.write_text(json.dumps({"commit": "b" * 40, "digest": "0" * 64}))
            with mock.patch.object(checker, "PRIVATE", private):
                self.assertEqual(checker.check(CONTRACT, SCHEMA, LEDGER), [])

    def test_private_readiness_is_separate_and_strict(self):
        source = CONTRACT["sources"][0]
        listing = [
            {"path": "zeta/secret-topic.md", "sha256": "1" * 64},
            {"path": "alpha/other.md", "sha256": "2" * 64},
        ]
        digest = checker.canonical_digest(listing)
        public = copy.deepcopy(source)
        public["provision"]["listing"]["digest"] = digest
        complete = {
            "repository": "buenhyden/blog-data",
            "ref": "dev",
            "revision": "a" * 40,
            "commit": "a" * 40,
            "digest": digest,
            "digest_method": public["provision"]["listing"]["digest_method"],
            "include": ["zeta/"],
            "exclude": [],
            "tree": {"truncated": False},
            "observed": {"on": "2026-12-01", "provided": 2, "unprocessed": 0},
        }
        ready = checker.private_readiness(public, complete, listing)
        self.assertEqual(ready, ("READY", []))
        cases = {
            "absent": (None, listing, "BLOCKED_DEPENDENCY", "private input absent"),
            "digest only": ({"digest": digest}, listing, "NOT_READY", "missing fields"),
            "no listing": (complete, None, "NOT_READY", "digest not recomputed"),
            "other listing": (
                complete,
                listing[:1],
                "NOT_READY",
                "listing digest differs",
            ),
            "other commit": (
                {**complete, "commit": "b" * 40},
                listing,
                "NOT_READY",
                "commit differs",
            ),
            "other digest": (
                {**complete, "digest": "0" * 64},
                listing,
                "NOT_READY",
                "public digest",
            ),
            "unprocessed": (
                {**complete, "observed": {**complete["observed"], "unprocessed": 1}},
                listing,
                "NOT_READY",
                "listing incomplete",
            ),
            "stale": (
                {**complete, "observed": {**complete["observed"], "on": "2026-11-01"}},
                listing,
                "NOT_READY",
                "before the current grant",
            ),
        }
        for label, (record, items, status, fragment) in cases.items():
            with self.subTest(label):
                got, reasons = checker.private_readiness(public, record, items)
                self.assertEqual(got, status)
                self.assertTrue(any(fragment in r for r in reasons), reasons)
                # Reasons name fields only, never a private path or value.
                self.assertNotIn("secret-topic", " ".join(reasons))
                self.assertNotIn("zeta", " ".join(reasons))

    def test_source_registry_admits_only_bound_and_approved_sources(self):
        fifth = copy.deepcopy(CONTRACT["sources"][1])
        fifth.update(repository="buenhyden/approved-template-project", ref="dev")
        fifth["lineage"] = "buenhyden/Project-Template"
        entry = {
            "repository": "buenhyden/approved-template-project",
            "ref": "dev",
            "kind": "template-derived",
            "approved_by": "@buenhyden",
            "approved_on": "2026-12-01",
        }

        def bound(doc, approved=(entry,)):
            doc["source_registry"]["binding"].update(
                value="1.0.0@sha256:" + "c" * 64, status="CONFIRMED"
            )
            doc["source_registry"]["approved"] = list(approved)
            doc["sources"].append(copy.deepcopy(fifth))

        self.assertEqual(self._errors(bound), [])
        # Template lineage alone is not authorization.
        self.assertRefused(
            lambda d: bound(d, approved=()), "not in the source registry"
        )
        self.assertRefused(
            lambda d: bound(d, approved=({**entry, "ref": "main"},)),
            "not in the source registry",
        )

        def unbound(doc):
            doc["source_registry"]["approved"] = [entry]
            doc["sources"].append(copy.deepcopy(fifth))

        self.assertRefused(unbound, "approved sources need a bound source registry")
        self.assertRefused(
            lambda d: d["sources"].append(copy.deepcopy(fifth)),
            "not in the source registry",
        )
        # The four base sources stay required whatever the registry holds.
        self.assertRefused(
            lambda d: d["sources"].pop(3), "buenhyden/hy-home.k8s@main: missing"
        )

    def test_model_transport_is_local_and_fails_closed(self):
        embedding = _resource(CONTRACT, "wiki-embedding")
        self.assertEqual(embedding["transport"]["class"], "local")
        self.assertEqual(_resource(CONTRACT, "wiki-generation")["access"], ["generate"])
        self.assertRefused(
            lambda d: _resource(d, "wiki-embedding")["transport"].update(
                fallback="cloud"
            ),
            "schema",
        )
        self.assertRefused(
            lambda d: _resource(d, "wiki-embedding")["transport"].update(
                **{"class": "cloud"}
            ),
            "cloud transport needs a credential reference and an approval",
        )
        self.assertRefused(
            lambda d: _resource(d, "wiki-embedding").pop("transport"),
            "model resource needs a transport",
        )

    def test_handoff_states_follow_their_blockers(self):
        self.assertRefused(
            lambda d: d["handoffs"][1]["blocked_by"].append("product.repository"),
            "PRODUCER_READY with open blockers",
        )
        self.assertRefused(
            lambda d: next(h for h in d["handoffs"] if h["state"] == "BLOCKED").update(
                blocked_by=[]
            ),
            "BLOCKED needs blocked_by",
        )
        self.assertRefused(
            lambda d: d["backlog"][0]["takes"].append("wiki-graph"),
            "unknown item wiki-graph",
        )


if __name__ == "__main__":
    unittest.main()
