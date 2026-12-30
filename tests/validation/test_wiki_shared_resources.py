"""Wiki shared resources: dev-pg project manifest and Qdrant collection spec.

The static tests always run. The isolated tests start throwaway containers
from the locally cached dev-pg and Qdrant images, with synthetic data only,
and remove exactly the containers they created. They run only with
HYHOME_INTEGRATION=1; a skip is NOT_RUN, not a pass.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import hmac
import importlib.util
import json
import os
import secrets
import subprocess
import time
import unittest
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PG_DIR = ROOT / "infra/04-data/dev-db/pg/provision"
QDRANT_DIR = ROOT / "infra/04-data/qdrant/provision"
CONTRACT = (
    ROOT / "infra/09-platform-ops/project-registration/wiki-consumer/wiki-consumer.json"
)
PG_IMAGE = "sha256:f5b3b3c9806cce7b3aaf6be1b5819002964db393b49f77541a47cb3a406a2a38"
QDRANT_IMAGE = "sha256:f60765106f26981dabc593d88fe4d0c8138893442c7c59d62257390891b65277"
LABEL = "hyhome.test=wiki-shared-resources"
INTEGRATION = os.environ.get("HYHOME_INTEGRATION") == "1"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


project = _load("dev_pg_project", PG_DIR / "project.py")
collection = _load("qdrant_collection", QDRANT_DIR / "collection.py")
PG_MANIFEST = json.loads((PG_DIR / "hy-home-llm-wiki.json").read_text(encoding="utf-8"))
Q_SPEC = json.loads((QDRANT_DIR / "hy-home-llm-wiki.json").read_text(encoding="utf-8"))


class StaticResourceTests(unittest.TestCase):
    def test_pg_manifest_is_valid_and_owned_by_the_contract_project(self):
        manifest = project.validate(PG_MANIFEST)
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
        self.assertEqual(
            manifest["project_id"], contract["product"]["project_id"]["value"]
        )
        others = [
            json.loads((PG_DIR / n).read_text())
            for n in ("platform.json", "opsflow.json")
        ]
        taken = {r for o in others for r in o["roles"].values()} | {
            o["database"] for o in others
        }
        self.assertFalse(set(manifest["roles"].values()) & taken)
        self.assertNotIn(manifest["database"], taken)

    def test_qdrant_spec_matches_the_embedding_contract(self):
        spec = collection.validate(copy.deepcopy(Q_SPEC))
        self.assertEqual(spec["vectors"]["size"], spec["embedding"]["dimension"])
        self.assertFalse(spec["embedding"]["truncate"])
        self.assertEqual(spec["alias"], PG_MANIFEST["project_id"])

    def test_qdrant_spec_refusals(self):
        cases = {
            "reserved": lambda s: s.update(alias="vault-notes"),
            "size": lambda s: s["vectors"].update(size=512),
            "generation name": lambda s: s.update(collection="hy-home-llm-wiki"),
            "extra field": lambda s: s.update(master_key="x"),
        }
        for label, mutate in cases.items():
            spec = copy.deepcopy(Q_SPEC)
            mutate(spec)
            with self.subTest(label), self.assertRaises(ValueError):
                collection.validate(spec)


class _MockQdrant:
    """In-memory Qdrant for the provisioning helper.

    ``payload_type`` sets the data type every existing index reports;
    ``on_target_read`` runs when the switch reads the target collection, to
    inject another publisher's alias change between the helper's reads.
    """

    def __init__(
        self, alias_target, payload_type=None, on_target_read=None, storage=None
    ):
        self.storage = storage
        self.alias = alias_target
        self.payload_type = payload_type
        self.on_target_read = on_target_read
        self.calls = []

    def call(self, method, path, body=None):
        self.calls.append((method, path))
        if path == "/aliases":
            aliases = (
                []
                if self.alias is None
                else [{"alias_name": Q_SPEC["alias"], "collection_name": self.alias}]
            )
            return 200, {"result": {"aliases": aliases}}
        if method == "GET" and path.startswith("/collections/"):
            if self.on_target_read and path.endswith("g0002"):
                self.on_target_read(self)
            schema = {
                f: {"data_type": self.payload_type or kind}
                for f, kind in Q_SPEC["payload_indexes"].items()
            }
            return 200, {
                "result": {
                    "config": {
                        "params": {"vectors": Q_SPEC["vectors"]},
                        **(self.storage or Q_SPEC["storage"]),
                    },
                    "payload_schema": schema,
                }
            }
        if method == "POST" and path == "/collections/aliases":
            self.alias = body["actions"][-1]["create_alias"]["collection_name"]
            return 200, {"result": True}
        return 500, {}

    def mutations(self):
        return [c for c in self.calls if c[0] != "GET"]


class ProvisionHelperTests(unittest.TestCase):
    """LOCAL-D05 to D07 of the v6.1 audit, against the helper without a server."""

    G1, G2 = f"{Q_SPEC['alias']}-g0001", f"{Q_SPEC['alias']}-g0002"

    def spec(self, collection_name=None):
        spec = copy.deepcopy(Q_SPEC)
        if collection_name:
            spec["collection"] = collection_name
            spec["generations"][collection_name.rsplit("-", 1)[1]] = (
                collection.fingerprint(spec)
            )
        return spec

    def test_existing_index_with_another_type_is_refused_without_change(self):
        mock = _MockQdrant(self.G1, payload_type="float")
        with self.assertRaisesRegex(RuntimeError, "payload index type drift"):
            collection.provision(self.spec(), mock)
        self.assertEqual(mock.mutations(), [])

    def test_a_collection_kept_on_disk_is_refused_without_change(self):
        # Without these settings a first search read the slow disk for 10 to 20 s.
        for storage in (
            {"hnsw_config": {"m": 16}, "quantization_config": None},
            {**Q_SPEC["storage"], "quantization_config": {"scalar": {"type": "int8"}}},
        ):
            mock = _MockQdrant(self.G1, storage=storage)
            with (
                self.subTest(storage=storage),
                self.assertRaisesRegex(RuntimeError, "storage settings"),
            ):
                collection.provision(self.spec(), mock)
            self.assertEqual(mock.mutations(), [])

    def test_the_definition_is_the_collection_the_wiki_makes(self):
        # Wiki: vectors.py, create. Literal, because the mock reads the definition.
        self.assertEqual({"size": 768, "distance": "Cosine"}, Q_SPEC["vectors"])
        self.assertEqual(
            {
                "hnsw_config": {"memory": "pinned"},
                "quantization_config": {
                    "scalar": {"type": "int8", "quantile": 0.99, "memory": "pinned"}
                },
            },
            Q_SPEC["storage"],
        )
        self.assertEqual(
            {
                "source": "integer",
                "from": "integer",
                "to": "integer",
                "document": "keyword",
            },
            Q_SPEC["payload_indexes"],
        )

    def test_a_switch_refuses_a_generation_kept_on_disk(self):
        mock = _MockQdrant(self.G1, storage={"hnsw_config": {}})
        with self.assertRaisesRegex(RuntimeError, "storage settings"):
            collection.switch(self.spec(self.G2), mock, self.G1, self.G2)
        self.assertEqual(mock.mutations(), [])

    def test_storage_names_only_known_settings(self):
        spec = self.spec()
        spec["storage"]["optimizers_config"] = {}
        with self.assertRaisesRegex(ValueError, "storage"):
            collection.validate(spec)

    def test_matching_indexes_are_left_alone(self):
        mock = _MockQdrant(self.G1)
        self.assertEqual(collection.provision(self.spec(), mock), [])
        self.assertEqual(mock.mutations(), [])

    def test_changed_embedding_needs_a_new_generation(self):
        for field, value in {
            "model": "other:1",
            "digest": "0" * 64,
            "query_prefix": "q: ",
            "document_prefix": "d: ",
            "max_input_tokens": 512,
            "piece_characters": 100,
        }.items():
            spec = self.spec()
            spec["embedding"][field] = value
            with (
                self.subTest(field),
                self.assertRaisesRegex(ValueError, "new generation"),
            ):
                collection.validate(spec)
        spec = self.spec()
        del spec["generations"]["g0001"]
        with self.assertRaisesRegex(ValueError, "not recorded"):
            collection.validate(spec)

    def test_switch_refuses_when_another_publisher_moved_the_alias(self):
        def other_publisher(mock):
            mock.alias = f"{Q_SPEC['alias']}-g0003"

        mock = _MockQdrant(self.G1, on_target_read=other_publisher)
        with self.assertRaisesRegex(RuntimeError, "expected generation"):
            collection.switch(self.spec(self.G2), mock, self.G1, self.G2)
        self.assertEqual(mock.alias, f"{Q_SPEC['alias']}-g0003")
        self.assertEqual(mock.mutations(), [])

    def test_switch_returns_a_verified_receipt(self):
        mock = _MockQdrant(self.G1)
        receipt = collection.switch(self.spec(self.G2), mock, self.G1, self.G2)
        self.assertEqual(
            receipt,
            {
                "alias": Q_SPEC["alias"],
                "from": self.G1,
                "to": self.G2,
                "observed": self.G2,
            },
        )

    def test_switch_refuses_a_target_with_drifted_indexes(self):
        mock = _MockQdrant(self.G1, payload_type="float")
        with self.assertRaisesRegex(RuntimeError, "payload index type drift"):
            collection.switch(self.spec(self.G2), mock, self.G1, self.G2)
        self.assertEqual(mock.mutations(), [])

    def test_missing_alias_is_a_create_not_a_switch(self):
        mock = _MockQdrant(None)
        with self.assertRaisesRegex(RuntimeError, "no alias; create it"):
            collection.switch(self.spec(self.G2), mock, self.G1, self.G2)
        self.assertEqual(mock.mutations(), [])
        self.assertEqual(collection.provision(self.spec(self.G2), mock), ["alias"])
        self.assertEqual(mock.alias, self.G2)

    # v6.5 P12-T02 (AC-P12-T02-14): a monotonic fencing token is checked at
    # the mutation boundary, so a late publisher is refused before any write.
    G3 = f"{Q_SPEC['alias']}-g0003"

    def spec_with(self, *names):
        spec = copy.deepcopy(Q_SPEC)
        for name in names:
            spec["generations"][name.rsplit("-", 1)[1]] = collection.fingerprint(spec)
        spec["collection"] = names[-1]
        return spec

    def test_a_late_publisher_with_an_older_fence_is_refused(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "alias.fence.json"
            mock = _MockQdrant(self.G1)
            spec = self.spec_with(self.G2, self.G3)
            # A missing ledger is not fence 0: it is refused until initialised.
            with self.assertRaisesRegex(RuntimeError, "fence ledger is missing"):
                collection.switch(spec, mock, self.G1, self.G2, fence=(ledger, 2))
            self.assertEqual(mock.mutations(), [])
            collection.init_fence(ledger, self.G1)
            with self.assertRaises(FileExistsError):
                collection.init_fence(ledger, self.G1)
            # host2 holds the newer lease (token 2) and publishes g0002 first.
            receipt = collection.switch(spec, mock, self.G1, self.G2, fence=(ledger, 2))
            self.assertEqual(receipt["fence"], 2)
            self.assertEqual(ledger.stat().st_mode & 0o777, 0o600)
            # host1's lease (token 1) expired; its late write is refused.
            before = list(mock.mutations())
            with self.assertRaisesRegex(RuntimeError, "stale fencing token"):
                collection.switch(spec, mock, self.G2, self.G3, fence=(ledger, 1))
            with self.assertRaisesRegex(RuntimeError, "stale fencing token"):
                collection.switch(spec, mock, self.G2, self.G3, fence=(ledger, 2))
            self.assertEqual(mock.mutations(), before)
            self.assertEqual(mock.alias, self.G2)
            collection.switch(spec, mock, self.G2, self.G3, fence=(ledger, 3))
            self.assertEqual(mock.alias, self.G3)

    def test_the_fence_ledger_must_match_the_expected_generation(self):
        import json as _json
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "alias.fence.json"
            ledger.write_text(_json.dumps({"fence": 4, "generation": self.G3}))
            ledger.chmod(0o600)
            mock = _MockQdrant(self.G1)
            with self.assertRaisesRegex(RuntimeError, "fence ledger"):
                collection.switch(
                    self.spec_with(self.G2), mock, self.G1, self.G2, fence=(ledger, 5)
                )
            self.assertEqual(mock.mutations(), [])
            link = Path(tmp) / "planted.fence.json"
            link.symlink_to(Path(tmp) / "victim")
            with self.assertRaises(OSError):
                collection.switch(
                    self.spec_with(self.G2), mock, self.G1, self.G2, fence=(link, 5)
                )

    def test_a_switch_lost_after_the_post_keeps_its_fence(self):
        import tempfile

        class LostReply(_MockQdrant):
            def call(self, method, path, body=None):
                if self.mutations() and path == "/aliases":
                    raise OSError("connection reset")
                return super().call(method, path, body)

        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "alias.fence.json"
            collection.init_fence(ledger, self.G1)
            spec = self.spec_with(self.G2, self.G3)
            lost = LostReply(self.G1)
            with self.assertRaisesRegex(RuntimeError, "not confirmed"):
                collection.switch(spec, lost, self.G1, self.G2, fence=(ledger, 5))
            self.assertEqual(lost.alias, self.G2)
            # The token was spent before the POST: an older one stays refused,
            # and the next publisher continues from the pending generation.
            mock = _MockQdrant(lost.alias)
            with self.assertRaisesRegex(RuntimeError, "stale fencing token"):
                collection.switch(spec, mock, self.G2, self.G3, fence=(ledger, 5))
            receipt = collection.switch(spec, mock, self.G2, self.G3, fence=(ledger, 6))
            self.assertEqual(receipt["fence"], 6)

    def test_the_cli_switch_requires_a_fencing_token(self):
        import contextlib
        import io

        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            collection.main(
                ["spec.json", "--switch-from", self.G1, "--switch-to", self.G2]
            )

    def test_a_second_publisher_cannot_take_the_lock(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "alias.lock"
            with collection.publisher_lock(lock):
                with self.assertRaisesRegex(RuntimeError, "another publisher"):
                    with collection.publisher_lock(lock):
                        pass
            with collection.publisher_lock(lock):
                pass
            self.assertEqual(lock.stat().st_mode & 0o777, 0o600)
            # A planted symlink is never followed.
            target = Path(tmp) / "victim"
            link = Path(tmp) / "planted.lock"
            link.symlink_to(target)
            with self.assertRaises(OSError):
                with collection.publisher_lock(link):
                    pass
            self.assertFalse(target.exists())


def _docker(*args, check=True, input_=None):
    result = subprocess.run(
        ("docker", *args),
        capture_output=True,
        text=True,
        input=input_,
        timeout=120,
        check=False,
    )
    if check and result.returncode:
        raise AssertionError(f"docker {args[0]} failed: {result.stderr.strip()[:200]}")
    return result


class _Owned:
    """A container this test created, removed only if its labels still match."""

    def __init__(self, args):
        self.name = f"wiki02-{secrets.token_hex(6)}"
        self.id = _docker(
            "run", "-d", "--name", self.name, "--label", LABEL, *args
        ).stdout.strip()

    def remove(self):
        item = json.loads(_docker("inspect", self.id).stdout)[0]
        labels = item["Config"]["Labels"] or {}
        if (
            item["Name"] != "/" + self.name
            or labels.get("hyhome.test") != "wiki-shared-resources"
        ):
            raise AssertionError("container ownership changed; cleanup refused")
        _docker("rm", "-f", self.id)


@unittest.skipUnless(
    INTEGRATION, "NOT_RUN: set HYHOME_INTEGRATION=1 for the isolated containers"
)
class IsolatedPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pg = _Owned(
            (
                "--network",
                "none",
                "--user",
                "postgres",
                "--cap-drop",
                "ALL",
                "--memory",
                "768m",
                "--tmpfs",
                "/var/lib/postgresql:rw,mode=1777,size=512m",
                "--tmpfs",
                "/var/run/postgresql:rw,mode=1777,size=16m",
                "--entrypoint",
                "/bin/sh",
                PG_IMAGE,
                "-ceu",
                "initdb -D /var/lib/postgresql/data --auth-local=trust"
                " --auth-host=reject --username=postgres;"
                " exec postgres -D /var/lib/postgresql/data -c listen_addresses=''"
                " -c unix_socket_directories=/var/run/postgresql"
                " -c shared_preload_libraries=timescaledb",
            )
        )
        for _ in range(120):
            ready = _docker(
                "exec", cls.pg.id, "pg_isready", "-U", "postgres", check=False
            )
            if ready.returncode == 0:
                break
            time.sleep(0.5)

    @classmethod
    def tearDownClass(cls):
        cls.pg.remove()

    def provision(self, manifest):
        env = []
        for kind in ("migrator", "runtime", "reader"):
            env += ["-e", f"DEV_{kind.upper()}_PASSWORD={secrets.token_hex(16)}"]
        sql = project.sql_for(project.validate(manifest))
        return _docker(
            "exec", "-i", *env, self.pg.id, "psql", "-X", "-q", "-U", "postgres",
            "-d", "postgres", input_=sql, check=False,
        )  # fmt: skip

    def sql(self, role, db, statement):
        return _docker(
            "exec", "-i", self.pg.id, "psql", "-X", "-qAt", "-v", "ON_ERROR_STOP=1",
            "-U", role, "-d", db, input_=statement, check=False,
        )  # fmt: skip

    def test_provision_rerun_isolation_and_rls(self):
        platform = json.loads((PG_DIR / "platform.json").read_text())
        self.assertEqual(self.provision(PG_MANIFEST).returncode, 0)
        self.assertEqual(self.provision(platform).returncode, 0)
        db, r = PG_MANIFEST["database"], PG_MANIFEST["roles"]
        setup = (
            f"SET ROLE {r['owner']};\n"
            "CREATE TABLE llm_wiki.notes (id int PRIMARY KEY, acl text NOT NULL, body text);\n"
            "ALTER TABLE llm_wiki.notes ENABLE ROW LEVEL SECURITY;\n"
            "CREATE POLICY by_acl ON llm_wiki.notes"
            " USING (acl = current_setting('app.acl', true));\n"
            "INSERT INTO llm_wiki.notes VALUES (1, 'a', 'x'), (2, 'b', 'y');\n"
            # As the Wiki's migrations do: only what the role needs.
            f"GRANT SELECT ON llm_wiki.notes TO {r['runtime']};\n"
            "CREATE TABLE llm_wiki.permission (id int);\n"
        )
        self.assertEqual(self.sql(r["migrator"], db, setup).returncode, 0)
        self.assertEqual(self.provision(PG_MANIFEST).returncode, 0, "rerun failed")
        # Neither may a table and a sequence made after the rerun be open.
        later = (
            f"SET ROLE {r['owner']};\n"
            "CREATE TABLE llm_wiki.later (id int);\nCREATE SEQUENCE llm_wiki.later_seq;\n"
        )
        self.assertEqual(self.sql(r["migrator"], db, later).returncode, 0)
        count = self.sql("postgres", db, "SELECT count(*) FROM llm_wiki.notes;")
        self.assertEqual(count.stdout.strip(), "2", "rerun lost data")
        seen = self.sql(
            r["runtime"],
            db,
            "SET app.acl = 'a'; SELECT string_agg(id::text, ',') FROM llm_wiki.notes;",
        )
        self.assertEqual(
            seen.stdout.strip(), "1", "RLS did not filter the runtime role"
        )
        none = self.sql(r["runtime"], db, "SELECT count(*) FROM llm_wiki.notes;")
        self.assertEqual(none.stdout.strip(), "0", "no ACL must see nothing")
        refusals = {
            "runtime DDL": (r["runtime"], db, "CREATE TABLE llm_wiki.extra (id int);"),
            # After the rerun above, which must not widen the grants.
            "runtime write beyond its grant": (
                r["runtime"],
                db,
                "SET app.acl = 'a'; INSERT INTO llm_wiki.notes VALUES (3, 'a', 'z');",
            ),
            "runtime to an ungranted table": (
                r["runtime"],
                db,
                "INSERT INTO llm_wiki.permission VALUES (1);",
            ),
            "runtime to a later table": (
                r["runtime"],
                db,
                "SELECT count(*) FROM llm_wiki.later;",
            ),
            "runtime to a later sequence": (
                r["runtime"],
                db,
                "SELECT nextval('llm_wiki.later_seq');",
            ),
            "reader to a later table": (
                r["reader"],
                db,
                "SELECT count(*) FROM llm_wiki.later;",
            ),
            "reader read": (r["reader"], db, "SELECT count(*) FROM llm_wiki.notes;"),
            "migrator without SET ROLE": (
                r["migrator"],
                db,
                "SELECT count(*) FROM llm_wiki.notes;",
            ),
            "runtime to other project": (
                r["runtime"],
                platform["database"],
                "SELECT 1;",
            ),
            "other project to wiki": (platform["roles"]["runtime"], db, "SELECT 1;"),
            "runtime public schema": (
                r["runtime"],
                db,
                "CREATE TABLE public.leak (id int);",
            ),
        }
        for label, (role, database, statement) in refusals.items():
            with self.subTest(label):
                self.assertNotEqual(self.sql(role, database, statement).returncode, 0)
        flags = self.sql(
            "postgres",
            "postgres",
            "SELECT count(*) FROM pg_roles WHERE rolname LIKE 'hy_home_llm_wiki_%'"
            " AND (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb"
            " OR rolreplication);",
        )
        self.assertEqual(flags.stdout.strip(), "0")

        # A logical backup by the reader must fail, never come out short.
        reader_dump = _docker(
            "exec", self.pg.id, "pg_dump", "-U", r["reader"], "-d", db,
            "--data-only", "-t", "llm_wiki.notes", check=False,
        )  # fmt: skip
        self.assertNotEqual(reader_dump.returncode, 0, "reader dump hid rows")
        self.assertIn("permission denied", reader_dump.stderr)
        full = _docker("exec", self.pg.id, "pg_dump", "-U", "postgres", "-d", db)
        restore = (
            "CREATE DATABASE wiki_restore_check;\n\\connect wiki_restore_check\n"
            + full.stdout
            + "\nSELECT count(*) FROM llm_wiki.notes;\n"
        )
        restored = self.sql("postgres", "postgres", restore)
        self.assertEqual(restored.returncode, 0, restored.stderr[-300:])
        self.assertEqual(restored.stdout.strip().splitlines()[-1], "2")

        # Last, because it leaves the broad grants behind: a database that was once
        # provisioned without the field is refused, not taken for a narrow one.
        broad = {k: v for k, v in PG_MANIFEST.items() if k != "table_grants"}
        self.assertEqual(self.provision(broad).returncode, 0)
        self.assertNotEqual(self.provision(PG_MANIFEST).returncode, 0)


def _jwt(key, claims):
    def part(value):
        raw = json.dumps(value, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=")

    head = part({"alg": "HS256", "typ": "JWT"}) + b"." + part(claims)
    digest = hmac.new(key.encode(), head, hashlib.sha256).digest()
    return (head + b"." + base64.urlsafe_b64encode(digest).rstrip(b"=")).decode()


@unittest.skipUnless(
    INTEGRATION, "NOT_RUN: set HYHOME_INTEGRATION=1 for the isolated containers"
)
class IsolatedQdrantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = secrets.token_hex(24)
        cls.qd = _Owned(
            (
                "-p",
                "127.0.0.1::6333",
                "--memory",
                "512m",
                "-e",
                f"QDRANT__SERVICE__API_KEY={cls.key}",
                "-e",
                "QDRANT__SERVICE__JWT_RBAC=true",
                "-e",
                "QDRANT__TELEMETRY_DISABLED=true",
                "--tmpfs",
                "/qdrant/storage:uid=1000,gid=1000,size=256m",
                QDRANT_IMAGE,
            )
        )
        port = _docker("port", cls.qd.id, "6333/tcp").stdout.split(":")[-1].strip()
        cls.url = f"http://127.0.0.1:{port}"
        cls.admin = collection.Qdrant(cls.url, cls.key)
        for _ in range(120):
            try:
                if cls.admin.call("GET", "/collections")[0] == 200:
                    break
            except urllib.error.URLError, ConnectionError:
                pass
            time.sleep(0.5)

    @classmethod
    def tearDownClass(cls):
        cls.qd.remove()

    def as_token(self, claims, ttl=600):
        token = _jwt(self.key, {"exp": int(time.time()) + ttl, **claims})
        return collection.Qdrant(self.url, token)

    def test_provision_idempotence_and_access_separation(self):
        first = collection.provision(copy.deepcopy(Q_SPEC), self.admin)
        self.assertIn("collection", first)
        self.assertIn("alias", first)
        self.assertEqual(collection.provision(copy.deepcopy(Q_SPEC), self.admin), [])
        # What the server kept is what the Wiki's own command makes.
        made = self.admin.call("GET", f"/collections/{Q_SPEC['collection']}")[1]
        config = made["result"]["config"]
        self.assertEqual("pinned", config["hnsw_config"]["memory"])
        self.assertEqual(
            {"type": "int8", "quantile": 0.99, "memory": "pinned"},
            config["quantization_config"]["scalar"],
        )
        self.assertEqual(
            {"source", "from", "to", "document"}, set(made["result"]["payload_schema"])
        )
        other_size = copy.deepcopy(Q_SPEC)
        other_size["vectors"]["size"] = other_size["embedding"]["dimension"] = 512
        # Recorded, so the live size conflict is what refuses it.
        other_size["generations"]["g0001"] = collection.fingerprint(other_size)
        with self.assertRaises(RuntimeError):
            collection.provision(other_size, self.admin)
        moved = copy.deepcopy(Q_SPEC)
        moved["collection"] = "hy-home-llm-wiki-g0002"
        moved["generations"]["g0002"] = collection.fingerprint(moved)
        with self.assertRaises(RuntimeError):
            collection.provision(moved, self.admin)
        decoy = {"vectors": {"size": 4, "distance": "Cosine"}}
        self.assertEqual(
            self.admin.call("PUT", "/collections/vault-notes", decoy)[0], 200
        )

        name, alias = Q_SPEC["collection"], Q_SPEC["alias"]
        rw = self.as_token({"access": [{"collection": name, "access": "rw"}]})
        reader = self.as_token({"access": [{"collection": alias, "access": "r"}]})
        stale = self.as_token({"access": [{"collection": alias, "access": "r"}]}, -120)
        point = {
            "points": [{"id": 1, "vector": [0.01] * 768, "payload": {"generation": 1}}]
        }
        wrong = {"points": [{"id": 2, "vector": [0.1] * 512}]}
        query = {"vector": [0.01] * 768, "limit": 1}
        unalias = {"actions": [{"delete_alias": {"alias_name": alias}}]}
        upsert = f"/collections/{name}/points?wait=true"
        expected = {
            "collector upsert": (rw, "PUT", upsert, point, 200),
            "collector wrong dimension": (rw, "PUT", upsert, wrong, 400),
            "collector drops collection": (rw, "DELETE", f"/collections/{name}", None, 403),
            "collector creates collection": (rw, "PUT", "/collections/stray", decoy, 403),
            "collector moves alias": (rw, "POST", "/collections/aliases", unalias, 403),
            "collector reads vault-notes": (
                rw, "POST", "/collections/vault-notes/points/scroll", {"limit": 1}, 403,
            ),
            "reader searches alias": (
                reader, "POST", f"/collections/{alias}/points/search", query, 200,
            ),
            "reader bypasses alias": (
                reader, "POST", f"/collections/{name}/points/search", query, 403,
            ),
            "reader writes": (
                reader, "PUT", f"/collections/{alias}/points?wait=true", point, 403,
            ),
            "reader snapshots": (
                reader, "POST", f"/collections/{name}/snapshots", None, 403,
            ),
            "expired reader": (
                stale, "POST", f"/collections/{alias}/points/search", query, 403,
            ),
        }  # fmt: skip
        for label, (client, method, path, body, status) in expected.items():
            with self.subTest(label):
                self.assertEqual(client.call(method, path, body)[0], status)

    def test_generation_switch_rollback_and_stale_refusal(self):
        spec = copy.deepcopy(Q_SPEC)
        project_id = "hy-home-llm-wiki-switch"
        spec.update(project_id=project_id, alias=project_id)
        g1, g2 = f"{project_id}-g0001", f"{project_id}-g0002"
        # g0002 is the same embedding filled again; record it as such.
        spec["generations"]["g0002"] = collection.fingerprint(spec)
        spec["collection"] = g1
        self.assertIn("alias", collection.provision(copy.deepcopy(spec), self.admin))
        spec["collection"] = g2
        made = collection.provision(copy.deepcopy(spec), self.admin, link_alias=False)
        self.assertIn("collection", made)
        self.assertNotIn("alias", made)
        reader = self.as_token({"access": [{"collection": project_id, "access": "r"}]})
        query = {"vector": [0.01] * 768, "limit": 1}
        search = f"/collections/{project_id}/points/search"
        with self.assertRaises(RuntimeError):
            collection.switch(copy.deepcopy(spec), self.admin, g2, g1)
        with self.assertRaises(RuntimeError):
            collection.switch(
                copy.deepcopy(spec), self.admin, g1, f"{project_id}-g0003"
            )
        collection.switch(copy.deepcopy(spec), self.admin, g1, g2)
        aliases = self.admin.call("GET", "/aliases")[1]["result"]["aliases"]
        self.assertIn({"alias_name": project_id, "collection_name": g2}, aliases)
        self.assertEqual(reader.call("POST", search, query)[0], 200)
        with self.assertRaises(RuntimeError):
            collection.switch(copy.deepcopy(spec), self.admin, g2, g1)
        collection.switch(copy.deepcopy(spec), self.admin, g2, g1, rollback=True)
        aliases = self.admin.call("GET", "/aliases")[1]["result"]["aliases"]
        self.assertIn({"alias_name": project_id, "collection_name": g1}, aliases)
        self.assertEqual(reader.call("POST", search, query)[0], 200)


if __name__ == "__main__":
    unittest.main()
