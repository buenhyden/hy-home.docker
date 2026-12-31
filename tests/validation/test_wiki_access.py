"""Wiki access policy, retrieval states and isolated OpenBao issuance.

Static tests always run. The isolated test starts a throwaway OpenBao dev
server from the running image with no network, loads the Wiki policies and a
second consumer, and checks allow, deny, rotation and revocation; it runs only
with HYHOME_INTEGRATION=1, and a skip is NOT_RUN.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location(
    "check_wiki_access", ROOT / "scripts/validation/check-wiki-access.py"
)
checker = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(checker)
DATA = checker.load()
OPENBAO_IMAGE = (
    "sha256:240e4a8870b2732eb24c3851611f3c5bda296e25ae4521691023f169afbdf8fa"
)
INTEGRATION = os.environ.get("HYHOME_INTEGRATION") == "1"


def _principal(policy, ident):
    return next(p for p in policy["principals"] if p["id"] == ident)


class TelemetryReceiverTests(unittest.TestCase):
    """The Alloy receiver passes what the operations contract names, nothing else."""

    @classmethod
    def setUpClass(cls):
        text = (
            ROOT / "infra/06-observability/alloy/config/config.home.alloy"
        ).read_text("utf-8")
        cls.config = text[text.index('local.file "wiki_otlp_token"') :].split(
            "// The hy-home.k8s cluster's", 1
        )[0]
        contract = json.loads(
            (
                ROOT / "infra/09-platform-ops/project-registration/wiki-consumer"
                "/operations-contract.json"
            ).read_text("utf-8")
        )
        cls.contract = contract["observability"]

    def test_metrics_labels_and_forbidden_fields_match_the_contract(self):
        metrics = self.contract["metrics"]
        self.assertEqual(set(metrics), set(re.findall(r'name != "(\w+)"', self.config)))
        labels = {label for item in metrics.values() for label in item["labels"]}
        kept = re.search(
            r'keep_keys\(attributes, \["service_name", (.*?)\]', self.config
        )
        self.assertEqual(labels, set(re.findall(r'"(\w+)"', kept[1])))
        relabel = re.search(r'regex  = "__name__\|([^"]+)"', self.config)[1]
        self.assertEqual(
            labels | {"service_name", "instance", "le"}, set(relabel.split("|"))
        )
        fields = re.findall(
            r'delete_matching_keys\(attributes, "\(\?i\)\(\^\|\[\.\]\)\((.*?)\)\$',
            self.config,
        )
        self.assertEqual(3, len(fields))
        for found in fields:
            self.assertEqual(
                set(self.contract["forbidden_fields"]), set(found.split("|"))
            )
        # Traces, logs and metrics each refuse another service.
        self.assertEqual(3, self.config.count('["service.name"] != "hy-home-llm-wiki"'))
        self.assertEqual(3, self.config.count('["service.instance.id"] != "worker"'))

    def test_only_alloy_holds_the_token_and_the_port_is_unpublished(self):
        text = (ROOT / "infra/06-observability/docker-compose.yml").read_text("utf-8")
        services = yaml.safe_load(text)["services"]
        holders = [
            n for n, s in services.items() if "wiki_otlp_token" in s.get("secrets", [])
        ]
        self.assertEqual(["alloy"], holders)
        self.assertNotIn("4324", str(services["alloy"]["ports"]))
        self.assertIn("auth     = otelcol.auth.bearer.wiki.handler", self.config)
        root = yaml.safe_load((ROOT / "docker-compose.yml").read_text("utf-8"))
        self.assertTrue(root["networks"]["wiki_otlp_net"]["internal"])
        members = [
            n
            for n, s in services.items()
            if "wiki_otlp_net" in (s.get("networks") or {})
        ]
        self.assertEqual(["alloy"], members)


class AccessPolicyTests(unittest.TestCase):
    def errors(self, mutate):
        policy = copy.deepcopy(DATA["policy"])
        mutate(policy)
        return checker.check_access(policy, DATA["pg"], DATA["qdrant"], DATA["ledger"])

    def assertRefused(self, mutate, fragment):
        errors = self.errors(mutate)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_repository_contract_passes(self):
        self.assertEqual(checker.main([]), 0)

    def test_sso_session_is_not_a_machine_credential(self):
        def sso(policy):
            next(r for r in policy["routes"] if r["id"] == "retrieval")["auth"] = (
                "keycloak-sso"
            )

        self.assertRefused(sso, "needs a bearer, not a browser session")

    def test_server_b_stays_read_only_and_off_a_routes(self):
        self.assertRefused(
            lambda p: _principal(p, "client-hermes-a")["routes"].append("jobs"),
            "route jobs is not open to ['B']",
        )
        self.assertRefused(
            lambda p: _principal(p, "client-hermes-a")["grants"].update(
                documents=["read", "write"]
            ),
            "a server B principal may only read",
        )

        def open_jobs(policy):
            next(r for r in policy["routes"] if r["id"] == "jobs")["from"].append("B")

        self.assertRefused(open_jobs, "server B gets only evidence:read")
        # The owner chose reading only for Hermes (2026-12-30). A proposal is a write.
        for scope in ("page:propose", "page:review", "job:read"):
            with self.subTest(scope=scope):
                self.assertRefused(
                    lambda p, s=scope: next(r for r in p["routes"] if r["id"] == "mcp")[
                        "scopes"
                    ].append(s),
                    "server B gets only evidence:read",
                )

    def test_no_other_way_gives_server_b_more_than_reading(self):
        def hermes(policy):
            return _principal(policy, "client-hermes-a")

        def handoff(policy):
            return policy["handoffs"]["NET-W03"][0]

        def route(policy, ident):
            return next(r for r in policy["routes"] if r["id"] == ident)

        cases = {
            "handoff scope": (
                lambda p: handoff(p)["scopes"].append("page:propose"),
                "handoff CL-HERMES-B: scopes differ",
            ),
            "handoff tool": (
                lambda p: handoff(p)["tools"].append("wiki_propose"),
                "handoff CL-HERMES-B: tools beyond reading ['wiki_propose']",
            ),
            "handoff route": (
                lambda p: p["handoffs"]["NET-W02"]["from_B"].append("jobs"),
                "handoff NET-W02: from_B differs",
            ),
            "no host": (lambda p: hermes(p).update(hosts=[]), "hosts must be A or B"),
            "other spelling": (
                lambda p: route(p, "jobs")["from"].append("b"),
                "from must be A or B",
            ),
            "other host than the ledger's": (
                lambda p: hermes(p).update(hosts=["A"]),
                "client CL-HERMES-B is on B",
            ),
            "a store on B": (
                lambda p: _principal(p, "wiki-worker").update(
                    hosts=["B"], grants={"documents": ["read"]}
                ),
                "a server B principal holds no store",
            ),
            "a path beyond the route": (
                lambda p: route(p, "retrieval")["paths"].append("/v1/jobs"),
                "server B gets only the paths",
            ),
        }
        for label, (mutate, fragment) in cases.items():
            with self.subTest(label):
                self.assertRefused(mutate, fragment)

    def test_a_caller_may_add_or_add_and_remove(self):
        def both(policy):
            app = _principal(policy, "receiver-library")
            app["scopes"].append("document:remove")
            app["grants"]["library"].append("remove")

        # The grant itself is a separate decision of the owner; today the app only adds.
        app = _principal(DATA["policy"], "receiver-library")
        self.assertEqual(["document:add"], app["scopes"])
        self.assertEqual([], self.errors(both))

    def test_the_right_to_add_files_stands_alone(self):
        def app(policy):
            return _principal(policy, "receiver-library")

        def library(policy):
            return next(r for r in policy["routes"] if r["id"] == "library")

        def also_reads(policy):
            library(policy)["scopes"].append("evidence:read")
            app(policy)["scopes"].append("evidence:read")

        def removes_only(policy):
            app(policy).update(
                scopes=["document:remove"], grants={"library": ["remove"]}
            )

        def right_without_grant(policy):
            app(policy)["scopes"].append("document:remove")

        def grant_without_right(policy):
            app(policy)["grants"]["library"].append("remove")

        def hermes_removes(policy):
            _principal(policy, "client-hermes-a")["scopes"].append("document:remove")

        def the_host_changes_the_library(policy):
            library(policy)["from"].append("A")
            app(policy)["hosts"] = ["A"]
            app(policy).pop("client", None)

        def grant_without_any_right(policy):
            _principal(policy, "wiki-dispatch")["grants"]["library"] = ["remove"]

        only = "the library rights need the library route"
        alone = "the library rights are add, or add and remove, and nothing else"
        cases = {
            "the app reads too": (also_reads, alone),
            "the route reads too": (also_reads, only),
            "a browser session adds files": (
                lambda p: library(p).update(kind="browser", auth="keycloak-sso"),
                only,
            ),
            "a caller of this host changes files": (the_host_changes_the_library, only),
            "another caller holds the grant alone": (grant_without_any_right, alone),
            "the app only removes": (removes_only, alone),
            "the app removes without the grant": (right_without_grant, alone),
            "the app has the grant without the right": (grant_without_right, alone),
            "Hermes removes files": (hermes_removes, alone),
            "the route patches": (
                lambda p: library(p)["methods"].append("PATCH"),
                only,
            ),
            "a route of this host adds files": (
                lambda p: next(r for r in p["routes"] if r["id"] == "admin")[
                    "scopes"
                ].append("document:add"),
                only,
            ),
            "the app changes documents": (
                lambda p: app(p)["grants"].update(documents=["write"]),
                alone,
            ),
            "the route takes another path": (
                lambda p: library(p)["paths"].append("/v1/search"),
                only,
            ),
            "Hermes adds files": (
                lambda p: _principal(p, "client-hermes-a")["scopes"].append(
                    "document:add"
                ),
                alone,
            ),
            "another route adds files": (
                lambda p: next(r for r in p["routes"] if r["id"] == "mcp")[
                    "scopes"
                ].append("document:add"),
                only,
            ),
        }
        for label, (mutate, fragment) in cases.items():
            with self.subTest(label):
                self.assertRefused(mutate, fragment)

    def test_a_right_the_wiki_does_not_know_is_refused(self):
        def old_name(policy):
            next(r for r in policy["routes"] if r["id"] == "jobs")["scopes"].append(
                "wiki:jobs"
            )

        self.assertRefused(old_name, "unknown rights ['wiki:jobs']")

    def test_the_api_reads_no_token_hashes_from_openbao(self):
        # The Wiki keeps them in its own database.
        policy = (checker.POLICIES / "wiki-api.hcl").read_text(encoding="utf-8")
        self.assertNotIn("client-token-hashes", policy)

    def test_scope_and_manage_widening(self):
        self.assertRefused(
            lambda p: _principal(p, "client-hermes-a")["scopes"].append(
                "source:approve"
            ),
            "exceed its routes",
        )
        self.assertRefused(
            lambda p: _principal(p, "wiki-worker")["grants"].update(
                collection=["manage"]
            ),
            "only the provisioner on server A may manage",
        )

    def test_credentials_need_lifetime_rotation_and_revocation(self):
        self.assertRefused(
            lambda p: _principal(p, "client-hermes-a")["credential"].update(
                ttl_days=365
            ),
            "credential lifetime must be 1 to 90 days",
        )
        self.assertRefused(
            lambda p: _principal(p, "wiki-dispatch")["credential"].pop("revocation"),
            "credential lacks revocation",
        )
        self.assertRefused(
            lambda p: _principal(p, "client-hermes-a").update(client="CL-NOWHERE"),
            "is not in the ledger",
        )

    def test_store_grants(self):
        self.assertRefused(
            lambda p: _principal(p, "wiki-api")["stores"].update(pg_role="owner"),
            "database role owner is not allowed for a service",
        )
        self.assertRefused(
            lambda p: _principal(p, "wiki-api")["stores"]["qdrant"].update(access="rw"),
            "readers get r on the alias",
        )
        self.assertRefused(
            lambda p: _principal(p, "wiki-worker")["stores"]["qdrant"].update(
                max_ttl_hours=0
            ),
            "Qdrant token lifetime",
        )
        self.assertRefused(
            lambda p: _principal(p, "wiki-api").update(policy="wiki-admin"),
            "OpenBao policy wiki-admin does not exist",
        )
        self.assertRefused(
            lambda p: p["token_rules"]["qdrant"].update(exp_required=False),
            "Qdrant tokens must carry exp",
        )
        # v18 R17-W01: an explicit per-collection access claim, never manage.
        self.assertRefused(
            lambda p: p["token_rules"]["qdrant"].update(access_claim_required=False),
            "Qdrant tokens must carry an explicit access claim",
        )
        self.assertRefused(
            lambda p: p["token_rules"]["qdrant"].update(
                app_forbidden_grants=["manage"]
            ),
            "the app never gets manage, create-collection or alias",
        )

    def test_openbao_policy_must_stay_read_only(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for name in ("wiki-api", "wiki-worker", "wiki-migrator"):
                text = (checker.POLICIES / f"{name}.hcl").read_text()
                (folder / f"{name}.hcl").write_text(text)
            hcl = folder / "wiki-api.hcl"
            hcl.write_text(hcl.read_text().replace('["read"]', '["read", "update"]', 1))
            errors = checker.check_access(
                DATA["policy"], DATA["pg"], DATA["qdrant"], DATA["ledger"], folder
            )
            self.assertTrue(any("grants ['update']" in e for e in errors), errors)
            wildcard = (
                '\npath "secret/data/projects/*" {\n  capabilities = ["read"]\n}\n'
            )
            hcl.write_text(hcl.read_text() + wildcard)
            errors = checker.check_access(
                DATA["policy"], DATA["pg"], DATA["qdrant"], DATA["ledger"], folder
            )
            self.assertTrue(any("uses a wildcard" in e for e in errors), errors)

    def test_policy_paths_match_the_declared_stores(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for name in ("wiki-api", "wiki-worker", "wiki-migrator"):
                text = (checker.POLICIES / f"{name}.hcl").read_text()
                (folder / f"{name}.hcl").write_text(text)
            worker = folder / "wiki-worker.hcl"
            extra = "".join(
                f'\npath "secret/{kind}/projects/hy-home-llm-wiki/db-migrator" {{\n'
                '  capabilities = ["read"]\n}\n'
                for kind in ("data", "metadata")
            )
            worker.write_text(worker.read_text() + extra)
            errors = checker.check_access(
                DATA["policy"], DATA["pg"], DATA["qdrant"], DATA["ledger"], folder
            )
            self.assertTrue(
                any("wiki-worker reads ['db-migrator'" in e for e in errors), errors
            )
        self.assertRefused(
            lambda p: _principal(p, "wiki-worker")["stores"].update(pg_role="migrator"),
            "database role migrator is not allowed for a service",
        )
        self.assertRefused(
            lambda p: _principal(p, "wiki-migrator")["stores"].update(
                qdrant={"name": "collection", "access": "rw", "max_ttl_hours": 2}
            ),
            "a migration job gets no Qdrant token",
        )

    def test_every_policy_block_is_compared_exactly(self):
        # LOCAL-D01: a block outside the project namespace
        # is not ignored just because the namespace pattern does not match it.
        blocks = {
            "other project": '\npath "secret/data/projects/other-project/private" {\n'
            '  capabilities = ["read"]\n}\n',
            "sys path": '\npath "sys/policies/acl/wiki-api" {\n  capabilities = ["read"]\n}\n',
            "auth path": '\npath "auth/approle/role/wiki-api/secret-id" {\n'
            '  capabilities = ["read"]\n}\n',
            "duplicate": '\npath "secret/data/projects/hy-home-llm-wiki/db-runtime" {\n'
            '  capabilities = ["read"]\n}\n',
            "stray statement": '\nmax_ttl = "768h"\n',
        }
        expected = {
            "other project": "outside its declared paths",
            "sys path": "outside its declared paths",
            "auth path": "outside its declared paths",
            "duplicate": "duplicate path",
            "stray statement": "content outside path blocks",
        }
        for label, extra in blocks.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as folder:
                folder = Path(folder)
                for name in ("wiki-api", "wiki-worker", "wiki-migrator"):
                    text = (checker.POLICIES / f"{name}.hcl").read_text()
                    (folder / f"{name}.hcl").write_text(text)
                hcl = folder / "wiki-api.hcl"
                hcl.write_text(hcl.read_text() + extra)
                errors = checker.check_access(
                    DATA["policy"], DATA["pg"], DATA["qdrant"], DATA["ledger"], folder
                )
                self.assertTrue(any(expected[label] in e for e in errors), errors)


class RetrievalContractTests(unittest.TestCase):
    def _answered(self):
        return copy.deepcopy(
            next(
                c["response"]
                for c in DATA["cases"]
                if c["expect"] == "valid" and c["response"]["status"] == "ANSWERED"
            )
        )

    def test_reversed_span_and_time_range_are_refused(self):
        # LOCAL-D04: coordinates and time scope must be ordered.
        bad = self._answered()
        bad["evidence"][0]["span"] = {"start": 100, "end": 1}
        found = checker.check_retrieval(bad, DATA["schema"])
        self.assertTrue(any("span start is after its end" in f for f in found), found)
        bad = self._answered()
        bad["time_scope"] = {
            "requested": "range",
            "resolved": {"from": "2026-12-02T00:00:00Z", "to": "2026-12-01T00:00:00Z"},
        }
        found = checker.check_retrieval(bad, DATA["schema"])
        self.assertTrue(any("resolved range is reversed" in f for f in found), found)

    def test_each_case_behaves_as_declared(self):
        for case in DATA["cases"]:
            with self.subTest(case["name"]):
                found = checker.check_retrieval(case["response"], DATA["schema"])
                if case["expect"] == "valid":
                    self.assertEqual(found, [])
                else:
                    self.assertTrue(any(case["reason"] in f for f in found), found)

    def test_cases_cover_every_status(self):
        statuses = {
            c["response"]["status"] for c in DATA["cases"] if c["expect"] == "valid"
        }
        self.assertEqual(statuses, set(DATA["schema"]["properties"]["status"]["enum"]))


SCRIPT = r"""
set -u
export BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN=dev-root
bao server -dev -dev-root-token-id=dev-root -dev-listen-address=127.0.0.1:8200 >/tmp/server.log 2>&1 &
for i in $(seq 1 60); do bao status >/dev/null 2>&1 && break; sleep 0.5; done
bao auth enable approle >/dev/null
for p in wiki-api wiki-worker renderer; do bao policy write $p /policies/$p.hcl >/dev/null; done
P=secret/projects/hy-home-llm-wiki
for k in db-runtime qdrant-reader db-migrator qdrant-collector; do
  bao kv put $P/$k value=synthetic >/dev/null
done
bao kv put secret/hy-home/02-auth/keycloak value=synthetic >/dev/null
bao write auth/approle/role/wiki-api token_policies=wiki-api token_ttl=1h token_max_ttl=4h \
  secret_id_ttl=720h bind_secret_id=true >/dev/null
bao write auth/approle/role/renderer token_policies=renderer token_ttl=1h >/dev/null
RID=$(bao read -field=role_id auth/approle/role/wiki-api/role-id)
OLD=$(bao write -f -field=secret_id auth/approle/role/wiki-api/secret-id)
login() { bao write -field=token auth/approle/login role_id="$1" secret_id="$2" 2>/dev/null; }
probe() { name=$1; shift; if "$@" >/dev/null 2>&1; then echo "$name=allowed"; else echo "$name=denied"; fi; }
TOKEN=$(login "$RID" "$OLD")
probe read-own env BAO_TOKEN="$TOKEN" bao kv get $P/db-runtime
probe read-worker-secret env BAO_TOKEN="$TOKEN" bao kv get $P/db-migrator
probe read-other-consumer env BAO_TOKEN="$TOKEN" bao kv get secret/hy-home/02-auth/keycloak
probe write-own env BAO_TOKEN="$TOKEN" bao kv put $P/db-runtime value=x
probe list-project env BAO_TOKEN="$TOKEN" bao kv list $P
NEW=$(bao write -f -field=secret_id auth/approle/role/wiki-api/secret-id)
probe login-new env BAO_TOKEN= bao write auth/approle/login role_id="$RID" secret_id="$NEW"
bao write auth/approle/role/wiki-api/secret-id/destroy secret_id="$OLD" >/dev/null
probe login-old-after-destroy env BAO_TOKEN= bao write auth/approle/login role_id="$RID" secret_id="$OLD"
RR=$(bao read -field=role_id auth/approle/role/renderer/role-id)
RS=$(bao write -f -field=secret_id auth/approle/role/renderer/secret-id)
RT=$(login "$RR" "$RS")
probe other-consumer-unaffected env BAO_TOKEN="$RT" bao kv get secret/hy-home/02-auth/keycloak
bao token revoke "$TOKEN" >/dev/null
probe read-after-revoke env BAO_TOKEN="$TOKEN" bao kv get $P/db-runtime
NT=$(login "$RID" "$NEW")
echo "token-ttl=$(env BAO_TOKEN="$NT" bao token lookup -field=ttl)"
"""


@unittest.skipUnless(
    INTEGRATION, "NOT_RUN: set HYHOME_INTEGRATION=1 for the isolated OpenBao container"
)
class IsolatedOpenBaoTests(unittest.TestCase):
    def test_issue_rotate_revoke_and_isolation(self):
        result = subprocess.run(
            (
                "docker", "run", "--rm", "--network", "none",
                "--label", "hyhome.test=wiki-access",
                "-v", f"{checker.POLICIES}:/policies:ro",
                "--entrypoint", "sh", OPENBAO_IMAGE, "-c", SCRIPT,
            ),
            capture_output=True, text=True, timeout=240, check=False,
        )  # fmt: skip
        seen = dict(
            line.split("=", 1) for line in result.stdout.splitlines() if "=" in line
        )
        expected = {
            "read-own": "allowed",
            "read-worker-secret": "denied",
            "read-other-consumer": "denied",
            "write-own": "denied",
            "list-project": "denied",
            "login-new": "allowed",
            "login-old-after-destroy": "denied",
            "other-consumer-unaffected": "allowed",
            "read-after-revoke": "denied",
        }
        for key, value in expected.items():
            with self.subTest(key):
                self.assertEqual(seen.get(key), value, result.stderr[-300:])
        ttl = seen.get("token-ttl", "0s").rstrip("s")
        self.assertTrue(ttl.isdigit() and 0 < int(ttl) <= 3600, seen.get("token-ttl"))


if __name__ == "__main__":
    unittest.main()
