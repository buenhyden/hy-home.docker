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

    def test_private_config_must_match_the_public_digest(self):
        public = CONTRACT["sources"][0]["provision"]["listing"]["digest"]
        with tempfile.TemporaryDirectory() as folder:
            private = Path(folder) / "blog-data.private.json"
            record = {"revision": "a" * 40, "commit": "a" * 40, "digest": public}
            private.write_text(json.dumps(record))
            with mock.patch.object(checker, "PRIVATE", private):
                self.assertEqual(checker.check(CONTRACT, SCHEMA, LEDGER), [])
                private.write_text(json.dumps({**record, "commit": "b" * 40}))
                errors = checker.check(CONTRACT, SCHEMA, LEDGER)
                self.assertTrue(any("commit differs" in e for e in errors), errors)
                private.write_text(json.dumps({**record, "digest": "0" * 64}))
                errors = checker.check(CONTRACT, SCHEMA, LEDGER)
                self.assertTrue(any("digest differs" in e for e in errors), errors)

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
