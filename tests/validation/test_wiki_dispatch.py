"""Wiki dispatch: binding validator, decision policy and an isolated n8n import (SPEC-0274 TSK-0003).

The validator and policy tests always run. The isolated tests import the
inactive workflow into a throwaway n8n container with no network and export
it back, run a copy against an API stub on the container's loopback, and run
a Code node through the hardened external runner on a test-only internal
network; they run only with HYHOME_INTEGRATION=1, and a skip is NOT_RUN.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import itertools
import json
import os
import secrets
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "infra/07-workflow/n8n/workloads/wiki-dispatch"
N8N_IMAGE = "sha256:63bd16e378543f843b9366039d6e7f5186ed4d534e557b22d1199687c19498e2"
# The runner pinned in the n8n Compose file (2.49.7). n8n does not refuse a
# runner of another release at run time, so the same-release rule is held by
# the static pin check in test_service_runtime_compatibility.
RUNNER_IMAGE = "sha256:be8031ab2badedb7af0ceb68ea46ac5317bb941c06f97b3f0e9bc3bc2b67050e"
LABEL = "hyhome.test=wiki-dispatch"
INTEGRATION = os.environ.get("HYHOME_INTEGRATION") == "1"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


_CHECK_SPEC = importlib.util.spec_from_file_location(
    "check_wiki_dispatch", ROOT / "scripts/validation/check-wiki-dispatch.py"
)
checker = importlib.util.module_from_spec(_CHECK_SPEC)
_CHECK_SPEC.loader.exec_module(checker)
policy = _load("dispatch_policy", BASE / "dispatch_policy.py")
INPUTS = checker.load()


def _node(workflow, name):
    return next(n for n in workflow["nodes"] if n["name"] == name)


class DispatchValidatorTests(unittest.TestCase):
    def errors(self, mutate):
        binding, workflow, consumer, schema_id, dags = copy.deepcopy(INPUTS)
        dags = list(dags)
        mutate(binding, workflow, dags)
        return checker.check(binding, workflow, consumer, schema_id, dags)

    def assertRefused(self, mutate, fragment):
        errors = self.errors(mutate)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_repository_definition_passes(self):
        self.assertEqual(checker.main([]), 0)

    def test_wrong_endpoint(self):
        def mutate(b, w, d):
            _node(w, "Submit Job")["parameters"]["url"] = (
                "http://n8n.hy.home.arpa/v1/jobs"
            )

        self.assertRefused(mutate, "url is not under the bound endpoint")

        def userinfo(b, w, d):
            _node(w, "Submit Job")["parameters"]["url"] = (
                "http://wiki-api.invalid:8080@evil.example/v1/jobs"
            )

        self.assertRefused(userinfo, "url is not under the bound endpoint")
        self.assertRefused(
            lambda b, w, d: b["endpoint"].update(placeholder="http://wiki-api:8080"),
            "must use a .invalid placeholder",
        )

    def test_missing_secret_and_bound_credential(self):
        self.assertRefused(
            lambda b, w, d: b["jobs"][0].update(credential_ref="wiki-admin"),
            "credential wiki-admin is not a declared secret",
        )

        def bind(b, w, d):
            _node(w, "Submit Job")["credentials"] = {"httpHeaderAuth": {"id": "7"}}

        self.assertRefused(
            bind, "credentials are bound only in the private import copy"
        )

    def test_schema_conflict_and_disallowed_source(self):
        self.assertRefused(
            lambda b, w, d: b["jobs"][0].update(input_schema="urn:hyhome:other:v2"),
            "conflicts with urn:hyhome:wiki-preparation:job-outbox-handoff:v1",
        )
        self.assertRefused(
            lambda b, w, d: b["jobs"][0]["sources"].append(
                "buenhyden/hy-home.n8n@main"
            ),
            "source buenhyden/hy-home.n8n@main is not allowed",
        )

        def body(b, w, d):
            body = _node(w, "Build Request")["parameters"]["assignments"][
                "assignments"
            ][0]
            body["value"] = body["value"].replace(
                "'buenhyden/hy-home.k8s@main'", "'buenhyden/blog-data@main'"
            )

        self.assertRefused(body, "body sources differ from job source-refresh")

    def test_forbidden_nodes_and_blind_resend(self):
        def code(b, w, d):
            w["nodes"].append(
                {"name": "Run Text", "type": "n8n-nodes-base.code", "parameters": {}}
            )

        self.assertRefused(code, "type n8n-nodes-base.code is not allowed")

        def command(b, w, d):
            w["nodes"].append(
                {
                    "name": "Shell",
                    "type": "n8n-nodes-base.executeCommand",
                    "parameters": {},
                }
            )

        self.assertRefused(command, "type n8n-nodes-base.executeCommand is not allowed")
        self.assertRefused(
            lambda b, w, d: _node(w, "Submit Job").update(retryOnFail=True),
            "retryOnFail must be false",
        )

        def no_key(b, w, d):
            _node(w, "Submit Job")["parameters"]["headerParameters"]["parameters"] = []

        self.assertRefused(no_key, "needs an Idempotency-Key header")

    def test_activation_and_double_schedule(self):
        self.assertRefused(lambda b, w, d: w.update(active=True), "must stay inactive")
        self.assertRefused(
            lambda b, w, d: b["deployments"][0].update(active=True),
            "active before registration and a confirmed endpoint",
        )
        self.assertRefused(
            lambda b, w, d: d.append("schedule hy-home-llm-wiki source-refresh"),
            "an Airflow DAG also schedules it",
        )
        self.assertRefused(
            lambda b, w, d: w["settings"].update(saveDataSuccessExecution="all"),
            "saveDataSuccessExecution",
        )


class DurableIntentTests(unittest.TestCase):
    """v6.5 P12-T03: the sender intent is stored before the first send."""

    def errors(self, mutate):
        binding, workflow, consumer, schema_id, dags = copy.deepcopy(INPUTS)
        mutate(binding, workflow)
        return checker.check(binding, workflow, consumer, schema_id, dags)

    def assertRefused(self, mutate, fragment):
        errors = self.errors(mutate)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_the_intent_is_persisted_before_any_submit(self):
        def bypass(b, w):
            w["connections"]["Due"]["main"][0] = [
                {"node": "Route Phase", "type": "main", "index": 0}
            ]

        self.assertRefused(bypass, "reaches a submit without storing the intent")
        self.assertRefused(
            lambda b, w: _node(w, "Persist Intent").update(
                onError="continueRegularOutput"
            ),
            "a failed intent write must stop the run",
        )

    def test_the_open_intent_is_read_before_planning(self):
        def fresh(b, w):
            for trigger in ("Daily Schedule", "Manual Run"):
                w["connections"][trigger]["main"][0] = [
                    {"node": "Plan Operation", "type": "main", "index": 0}
                ]

        self.assertRefused(fresh, "Plan Operation must follow the open intent lookup")
        plan = _node(INPUTS[1], "Plan Operation")
        values = {
            a["name"]: a["value"]
            for a in plan["parameters"]["assignments"]["assignments"]
        }
        for field in ("idempotency_key", "scheduled_at", "deadline_at"):
            self.assertIn(f"$json.{field} ||", values[field])
        # A run that stored the intent and then died left it "sending": the
        # send may have happened, so the next run reconciles first.
        self.assertIn("'sending'", values["phase"])

    def test_network_errors_and_unknown_outcomes_never_resend_in_the_run(self):
        self.assertRefused(
            lambda b, w: _node(w, "Submit Job").pop("onError"),
            "network errors must take the error output",
        )

        def resend(b, w):
            w["connections"]["Authoritative Not Found"]["main"][0] = [
                {"node": "Submit Job", "type": "main", "index": 0}
            ]

        self.assertRefused(resend, "a reconcile reaches a submit in the same run")

    def test_the_payload_digest_is_stable_and_the_store_is_declared(self):
        def attempt_in_body(b, w):
            node = _node(w, "Build Request")
            body = node["parameters"]["assignments"]["assignments"][0]
            body["value"] = body["value"].replace(
                "job_type:", "attempt: $('Plan Operation').item.json.attempt, job_type:"
            )

        self.assertRefused(attempt_in_body, "must not carry the attempt")
        self.assertRefused(
            lambda b, w: _node(w, "Persist Intent")["parameters"]["dataTableId"].update(
                value="other_table"
            ),
            "is not the declared intent store",
        )
        store = INPUTS[0]["intent_store"]
        self.assertEqual((store["engine"], store["kind"]), ("n8n", "dataTable"))
        for column in (
            "idempotency_key",
            "payload_digest",
            "request_body",
            "deadline_at",
            "attempt",
            "next_attempt_at",
            "state",
            "last_outcome",
        ):
            self.assertIn(column, store["columns"])


class DispatchPolicyTests(unittest.TestCase):
    def submit(self, status, **kw):
        kw.setdefault("attempt", 1)
        kw.setdefault("max_attempts", 3)
        return policy.on_submit(status, **kw)

    def test_accepted_is_not_finished(self):
        action = self.submit(202, body={"job_id": "j1"})
        self.assertEqual((action.kind, action.job_id), ("accepted", "j1"))
        self.assertEqual(self.submit(202, body={}).kind, "reconcile")

    def test_duplicate_webhook_adopts_the_existing_job(self):
        action = self.submit(409, body={"job_id": "j1"})
        self.assertEqual((action.kind, action.job_id), ("adopt", "j1"))

    def test_unknown_outcome_reconciles_instead_of_resending(self):
        self.assertEqual(self.submit(None, sent=True).kind, "reconcile")
        self.assertEqual(self.submit(500).kind, "reconcile")
        self.assertEqual(self.submit(None, sent=False).kind, "retry")
        found = policy.on_reconcile(
            200, body={"job_id": "j1"}, attempt=1, max_attempts=3
        )
        self.assertEqual((found.kind, found.job_id), ("adopt", "j1"))
        # v6.5 AC-P12-T03-15: only an authoritative 404 for this key is a
        # resend; a proxy or permission-masked 404 keeps the outcome unknown.
        key = "source-refresh:2026-12-01"
        missing = {"code": "idempotency_key_not_found", "idempotency_key": key}
        self.assertEqual(
            policy.on_reconcile(
                404, body=missing, key=key, attempt=1, max_attempts=3
            ).kind,
            "retry",
        )
        for body in ({}, {"code": "not_found"}, {**missing, "idempotency_key": "x"}):
            with self.subTest(body=body):
                self.assertEqual(
                    policy.on_reconcile(
                        404, body=body, key=key, attempt=1, max_attempts=3
                    ).kind,
                    "reconcile",
                )
        down = policy.on_reconcile(None, attempt=3, max_attempts=3)
        self.assertEqual(
            (down.kind, down.reason),
            ("dead_letter", "reconcile-unavailable-quarantined"),
        )

    def test_retry_after_is_never_shortened(self):
        # LOCAL-D02 (SPEC-0274 TSK-0012): a long wait is deferred, not cut to 300 s.
        now = 1_796_083_200.0  # 2026-12-01T00:00:00Z
        long = self.submit(429, headers={"Retry-After": "9999"}, now=now)
        self.assertEqual(
            (long.kind, long.delay_seconds, long.next_attempt_at),
            ("defer", 9999, now + 9999),
        )
        short = self.submit(429, headers={"retry-after": "7"}, now=now)
        self.assertEqual((short.kind, short.delay_seconds), ("retry", 7))
        self.assertEqual(self.submit(429, attempt=3).kind, "dead_letter")
        self.assertEqual(self.submit(None, sent=False, attempt=3).kind, "dead_letter")

    def test_retry_after_http_date(self):
        now = 1_796_083_200.0  # 2026-12-01T00:00:00Z
        date = "Tue, 01 Dec 2026 12:00:00 GMT"
        later = self.submit(503, headers={"Retry-After": date}, now=now)
        self.assertEqual(
            (later.kind, later.delay_seconds, later.next_attempt_at),
            ("defer", 43200, now + 43200),
        )
        soon = self.submit(
            429, headers={"Retry-After": "Tue, 01 Dec 2026 00:01:00 GMT"}, now=now
        )
        self.assertEqual((soon.kind, soon.delay_seconds), ("retry", 60))
        past = self.submit(429, headers={"Retry-After": date}, now=now + 50000)
        self.assertEqual((past.kind, past.delay_seconds), ("retry", 0))
        # Without a clock the absolute time is still kept, never replaced by 5 s.
        unclocked = self.submit(429, headers={"Retry-After": date})
        self.assertEqual(
            (unclocked.kind, unclocked.next_attempt_at), ("defer", now + 43200)
        )
        # An invalid value is ignored (RFC 9110) and falls back to backoff.
        self.assertEqual(
            self.submit(429, headers={"Retry-After": "-5"}, now=now).kind, "retry"
        )
        budget = self.submit(
            429, headers={"Retry-After": "600"}, now=now, wait_budget_seconds=900
        )
        self.assertEqual((budget.kind, budget.delay_seconds), ("retry", 600))

    def test_key_is_planned_once_and_shared(self):
        # AC-P12-T03-15: no node rebuilds the key from the clock.
        for node, where in (("Submit Job", "header"), ("Reconcile By Key", "query")):
            with self.subTest(node):
                binding, workflow, consumer, schema_id, dags = copy.deepcopy(INPUTS)
                params = _node(workflow, node)["parameters"]
                group = "headerParameters" if where == "header" else "queryParameters"
                params[group]["parameters"][0]["value"] = (
                    "={{ 'source-refresh:' + $now.toUTC().toFormat('yyyy-LL-dd') }}"
                )
                errors = checker.check(binding, workflow, consumer, schema_id, dags)
                self.assertTrue(
                    any(
                        "idempotency key must come from Plan Operation" in e
                        for e in errors
                    ),
                    errors,
                )
        workflow = INPUTS[1]
        plan = _node(workflow, "Plan Operation")
        self.assertEqual(plan["type"], "n8n-nodes-base.set")
        for trigger in ("Daily Schedule", "Manual Run"):
            self.assertEqual(
                workflow["connections"][trigger]["main"][0][0]["node"],
                "Find Open Intent",
            )
        body = _node(workflow, "Build Request")["parameters"]["assignments"][
            "assignments"
        ][0]["value"]
        for field in ("idempotency_key", "scheduled_at", "deadline_at"):
            self.assertIn(f"$('Plan Operation').item.json.{field}", body)

    def test_source_change_and_rejection_stop(self):
        self.assertEqual(self.submit(412).kind, "superseded")
        self.assertEqual(self.submit(400).kind, "dead_letter")

    def test_status_needs_a_receipt_and_a_deadline(self):
        ok = {
            "job_id": "j1",
            "state": "succeeded",
            "receipt": {"generation": 2, "verified": True},
        }
        self.assertEqual(policy.on_status(ok, now=0, deadline=10).kind, "done")
        bare = {"job_id": "j1", "state": "succeeded", "receipt": {}}
        self.assertEqual(
            policy.on_status(bare, now=0, deadline=10).reason, "success-without-receipt"
        )
        stuck = {"job_id": "j1", "state": "running"}
        self.assertEqual(policy.on_status(stuck, now=5, deadline=10).kind, "wait")
        late = policy.on_status(stuck, now=11, deadline=10)
        self.assertEqual(late.reason, "deadline-exceeded-cancel-requested")
        self.assertEqual(
            policy.on_status({"state": "lost"}, now=0, deadline=1).kind, "dead_letter"
        )

    def test_notice_failure_is_not_a_job_failure(self):
        done = policy.on_status(
            {
                "job_id": "j1",
                "state": "succeeded",
                "receipt": {"generation": 1, "verified": True},
            },
            now=0,
            deadline=1,
        )
        self.assertEqual(
            policy.notification_outcome(done, False),
            {"job": "succeeded", "notification": "failed"},
        )


@unittest.skipUnless(
    INTEGRATION, "NOT_RUN: set HYHOME_INTEGRATION=1 for the isolated n8n container"
)
class IsolatedN8nImportTests(unittest.TestCase):
    def test_import_keeps_the_definition_inactive_and_unbound(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "workflow.json"
            source.write_text(
                (BASE / "workflow.json").read_text(encoding="utf-8"), encoding="utf-8"
            )
            source.chmod(0o644)
            Path(folder).chmod(0o755)
            script = (
                "n8n import:workflow --input=/in/workflow.json >/dev/null 2>&1 || exit 3;"
                " n8n export:workflow --all --output=/tmp/out.json >/dev/null 2>&1 || exit 4;"
                " cat /tmp/out.json"
            )
            result = subprocess.run(
                (
                    "docker", "run", "--rm", "--network", "none",
                    "--name", _container_name(),
                    "--label", "hyhome.test=wiki-dispatch", "--entrypoint", "sh",
                    "-v", f"{folder}:/in:ro",
                    "--tmpfs", "/home/node/.n8n:uid=1000,gid=1000",
                    "-e", f"N8N_ENCRYPTION_KEY={secrets.token_hex(16)}",
                    N8N_IMAGE, "-c", script,
                ),
                capture_output=True, text=True, timeout=240, check=False,
            )  # fmt: skip
        self.assertEqual(result.returncode, 0, result.stderr[-300:])
        exported = json.loads(result.stdout)
        self.assertEqual(len(exported), 1)
        workflow = exported[0]
        self.assertFalse(workflow["active"])
        original = json.loads((BASE / "workflow.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(n["type"] for n in workflow["nodes"]),
            sorted(n["type"] for n in original["nodes"]),
        )
        self.assertFalse(any(n.get("credentials") for n in workflow["nodes"]))
        submit = next(n for n in workflow["nodes"] if n["name"] == "Submit Job")
        self.assertFalse(submit.get("retryOnFail", False))
        self.assertTrue(
            checker._under(submit["parameters"]["url"], "http://wiki-api.invalid:8080")
        )


STUB = """
const http = require('http'), fs = require('fs');
const e = process.env;
http.createServer((q, r) => {
  let body = '';
  q.on('data', (c) => { body += c; });
  q.on('end', () => {
    fs.appendFileSync('/tmp/stub.log', JSON.stringify({method: q.method,
      url: q.url, key: q.headers['idempotency-key'] || null,
      auth: !!q.headers['authorization'], body}) + '\\n');
    const post = q.method === 'POST';
    const headers = {'content-type': 'application/json'};
    if (post && e.STUB_RETRY_AFTER) headers['retry-after'] = e.STUB_RETRY_AFTER;
    r.writeHead(Number(post ? e.STUB_POST_STATUS : e.STUB_GET_STATUS), headers);
    r.end(post ? e.STUB_POST_BODY : e.STUB_GET_BODY);
  });
}).listen(18080, '127.0.0.1');
"""

PROBE = r"""
const out = {};
try { out.env = String(process.env.N8N_ENCRYPTION_KEY ?? 'unset'); } catch (e) { out.env = 'refused'; }
try { require('fs'); out.fs = 'loaded'; } catch (e) { out.fs = 'refused'; }
try { require('http'); out.http = 'loaded'; } catch (e) { out.http = 'refused'; }
try { await fetch('http://n8n-e08:5678/healthz'); out.peer = 'reached'; } catch (e) { out.peer = 'refused'; }
try { await fetch('http://1.1.1.1/'); out.egress = 'reached'; } catch (e) { out.egress = 'refused'; }
return [{ json: { probe: out } }];
"""


def _probe_result(stdout: str):
    """The Code node's returned probe, or None when it never ran."""
    decoder = json.JSONDecoder()
    for index, char in enumerate(stdout):
        if char != "{":
            continue
        try:
            run, _ = decoder.raw_decode(stdout[index:])
        except ValueError:
            continue
        if isinstance(run, dict) and "data" in run:
            probe = run["data"]["resultData"]["runData"].get("Probe", [{}])[0]
            items = probe.get("data", {}).get("main", [[]])[0]
            return items[0]["json"].get("probe") if items else None
    return None


_RUNS = itertools.count()


def _container_name() -> str:
    """A recognisable name; an unnamed run shows up as a random container."""
    return f"hyhome-test-wiki-dispatch-{os.getpid()}-{next(_RUNS)}"


def _key() -> str:
    return os.urandom(16).hex()


def _n8n(folder, script, *extra, timeout=240):
    return subprocess.run(
        (
            "docker", "run", "--rm", "--name", _container_name(),
            "--label", LABEL, "--entrypoint", "sh",
            "-v", f"{folder}:/in:ro",
            "--tmpfs", "/home/node/.n8n:uid=1000,gid=1000",
            "-e", f"N8N_ENCRYPTION_KEY={_key()}", *extra, N8N_IMAGE, "-c", script,
        ),
        capture_output=True, text=True, timeout=timeout, check=False,
    )  # fmt: skip


def _folder(test, files: dict) -> Path:
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    path = Path(folder.name)
    for name, text in files.items():
        (path / name).write_text(text, encoding="utf-8")
        (path / name).chmod(0o644)
    path.chmod(0o755)
    return path


CALL = """
const [path, run] = process.argv.slice(2);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  for (let i = 0; i < 120; i++) {
    try { if ((await fetch('http://127.0.0.1:5678/healthz')).ok) break; } catch (e) {}
    await sleep(1000);
  }
  // A published webhook registers a few seconds after healthz; 404 means
  // "not registered yet" and starts no execution, so only 404 is retried.
  let status = 0;
  for (let i = 0; i < 60; i++) {
    try { status = (await fetch('http://127.0.0.1:5678/webhook/' + path)).status; } catch (e) {}
    if (status !== 404) break;
    await sleep(1000);
  }
  require('fs').appendFileSync('/tmp/stub.log',
    JSON.stringify({run: run === 'setup' ? 'setup' : Number(run), status}) + '\\n');
  process.exit(run === 'setup' && status !== 200 ? 1 : 0);
})();
"""


def _webhook(path, node_id, name):
    """A test-only trigger; the product copy keeps its schedule and manual triggers."""
    return {
        "parameters": {
            "httpMethod": "GET",
            "path": path,
            "responseMode": "lastNode",
            "options": {},
        },
        "id": node_id,
        "webhookId": f"00000000-0000-4000-8000-{abs(hash(path)) % 10**12:012d}",
        "name": name,
        "type": "n8n-nodes-base.webhook",
        "typeVersion": 2,
        "position": [0, 400],
    }


@unittest.skipUnless(
    INTEGRATION, "NOT_RUN: set HYHOME_INTEGRATION=1 for the isolated n8n container"
)
class IsolatedApiStubTests(unittest.TestCase):
    """A copy of the inactive workflow runs against a loopback stub.

    Each run is a separate n8n process in one container, so the Data Table
    intent store survives between runs the way it survives a restart.
    """

    COLUMNS: ClassVar[dict[str, str]] = {
        "idempotency_key": "string",
        "payload_digest": "string",
        "request_body": "string",
        "scheduled_at": "string",
        "deadline_at": "string",
        "attempt": "number",
        "next_attempt_at": "string",
        "state": "string",
        "last_outcome": "string",
        "job_id": "string",
    }
    OLD_KEY = "source-refresh:2026-01-01"
    # The flow builds bodies with JSON.stringify, and n8n sends a JSON body
    # compactly, so the planted body uses the same compact form.
    OLD_BODY = json.dumps(
        {"job_type": "source-refresh", "idempotency_key": OLD_KEY},
        separators=(",", ":"),
    )

    def setup_workflow(self, row):
        table = {"__rl": True, "mode": "name", "value": "wiki_dispatch_intent"}
        columns = [{"name": k, "type": v} for k, v in self.COLUMNS.items()]
        nodes = [
            _webhook("wiki-setup", "s1", "Start"),
            {"parameters": {"resource": "table", "operation": "create",
                            "tableName": "wiki_dispatch_intent",
                            "columns": {"column": columns}, "options": {}},
             "id": "s2", "name": "Create Store", "type": "n8n-nodes-base.dataTable",
             "typeVersion": 1.1, "position": [200, 0]},
        ]  # fmt: skip
        link = {
            "Start": {"main": [[{"node": "Create Store", "type": "main", "index": 0}]]}
        }
        if row:
            nodes.append(
                {"parameters": {"resource": "row", "operation": "insert", "dataTableId": table,
                                "columns": {"mappingMode": "defineBelow", "value": row,
                                            "matchingColumns": [], "schema": []},
                                "options": {}},
                 "id": "s3", "name": "Plant Intent", "type": "n8n-nodes-base.dataTable",
                 "typeVersion": 1.1, "position": [400, 0]}
            )  # fmt: skip
            link["Create Store"] = {
                "main": [[{"node": "Plant Intent", "type": "main", "index": 0}]]
            }
        return {"id": "wikiDispatchSetup1", "name": "setup", "active": False,
                "nodes": nodes, "connections": link, "settings": {}}  # fmt: skip

    def run_sequence(self, runs, row=None, store=True):
        """Run the dispatch copy once per entry, restarting n8n between runs.

        `n8n execute` loads no Data Table module in 2.49.7, so each run goes
        through `n8n start` (main loads every default module, as the
        deployed main and worker do) and a published webhook copy whose only
        change is the trigger. Returns (calls, webhook statuses).
        """
        workflow = json.loads((BASE / "workflow.json").read_text(encoding="utf-8"))
        workflow["id"] = "wikiDispatchStub01"
        for node in workflow["nodes"]:
            if node["type"] == "n8n-nodes-base.httpRequest":
                node["parameters"]["url"] = node["parameters"]["url"].replace(
                    "http://wiki-api.invalid:8080", "http://127.0.0.1:18080"
                )
                node["credentials"] = {
                    "httpHeaderAuth": {"id": "stubCred01", "name": "stub"}
                }
        workflow["nodes"].append(_webhook("wiki-run", "t1", "Test Run"))
        workflow["connections"]["Test Run"] = workflow["connections"]["Manual Run"]
        credential = [{
            "id": "stubCred01", "name": "stub", "type": "httpHeaderAuth",
            "data": {"name": "Authorization", "value": "Bearer stub-only"},
        }]  # fmt: skip
        folder = _folder(self, {
            "workflow.json": json.dumps(workflow),
            "setup.json": json.dumps(self.setup_workflow(row)),
            "credential.json": json.dumps(credential),
            "stub.js": STUB,
            "call.js": CALL,
        })  # fmt: skip
        quiet = ">/dev/null 2>&1"
        script = [
            f"n8n import:credentials --input=/in/credential.json {quiet} || exit 3",
            f"n8n import:workflow --input=/in/workflow.json {quiet} || exit 4",
            f"n8n publish:workflow --id=wikiDispatchStub01 {quiet} || exit 4",
        ]
        if store:
            script += [
                f"n8n import:workflow --input=/in/setup.json {quiet} || exit 5",
                f"n8n publish:workflow --id=wikiDispatchSetup1 {quiet} || exit 5",
                f"n8n start {quiet} & srv=$!",
                "node /in/call.js wiki-setup setup || exit 6",
                "kill $srv; wait $srv 2>/dev/null",
            ]
        for number, run in enumerate(runs):
            settings = {
                "STUB_POST_STATUS": "202", "STUB_POST_BODY": json.dumps({"job_id": "j1"}),
                "STUB_GET_STATUS": "200", "STUB_GET_BODY": json.dumps({"jobs": []}),
                "STUB_RETRY_AFTER": "", **run,
            }  # fmt: skip
            env = " ".join(f"{k}={shlex.quote(v)}" for k, v in settings.items())
            script += [
                f"{env} node /in/stub.js & stub=$!",
                # Wait until the stub listens; a TCP connect is not a request.
                "node -e \"const n=require('net');(function t(i){const s=n.connect(18080,'127.0.0.1',()=>{s.end();process.exit(0)});s.on('error',()=>i>50?process.exit(1):setTimeout(()=>t(i+1),100))})(0)\"",
                f"n8n start > /tmp/srv{number}.log 2>&1 & srv=$!",
                f"node /in/call.js wiki-run {number}",
                "kill $srv $stub; wait $srv $stub 2>/dev/null",
            ]
        script.append("cat /tmp/stub.log 2>/dev/null; true")
        script.append(
            "grep -h -i 'error\\|problem\\|Execution' /tmp/srv*.log 2>/dev/null"
            " | tail -20 >&2; true"
        )
        result = _n8n(folder, "; ".join(script), "--network", "none", timeout=900)
        self.assertEqual(result.returncode, 0, result.stderr[-300:])
        self.server_log = result.stderr[-3000:]
        lines = [json.loads(line) for line in result.stdout.splitlines() if line]
        calls, statuses, run = [], {}, 0
        for line in lines:
            if line.get("run") == "setup":
                continue
            if "run" in line:
                statuses[line["run"]] = line["status"]
                run = line["run"] + 1
            else:
                calls.append({**line, "run": run})
        return calls, statuses

    def methods(self, calls, run):
        return [c["method"] for c in calls if c["run"] == run]

    def planted(self, outcome):
        return {
            "idempotency_key": self.OLD_KEY,
            "payload_digest": hashlib.sha256(self.OLD_BODY.encode()).hexdigest(),
            "request_body": self.OLD_BODY,
            "scheduled_at": "2026-01-01T03:00:00.000Z",
            "deadline_at": "2026-01-01T04:00:00.000Z",
            "attempt": 1,
            "next_attempt_at": "2026-01-01T03:00:00.000Z",
            "state": "open",
            "last_outcome": outcome,
            "job_id": "",
        }

    def test_accepted_submit_is_one_post_after_the_intent_is_stored(self):
        calls, statuses = self.run_sequence([{}])
        self.assertEqual(statuses, {0: 200})
        self.assertEqual(["POST"], self.methods(calls, 0))
        self.assertTrue(calls[0]["key"].startswith("source-refresh:"))
        self.assertTrue(calls[0]["auth"])
        self.assertNotIn("attempt", json.loads(calls[0]["body"]))

    def test_a_failed_intent_write_sends_nothing(self):
        calls, statuses = self.run_sequence([{}], store=False)
        self.assertNotEqual(statuses[0], 200)
        self.assertEqual(calls, [])

    def test_an_unknown_outcome_reconciles_and_never_resends_in_the_run(self):
        calls, statuses = self.run_sequence([{"STUB_POST_STATUS": "500"}, {}])
        self.assertEqual(statuses, {0: 200, 1: 200}, self.server_log)
        self.assertEqual(["POST", "GET"], self.methods(calls, 0))
        self.assertIn(
            "idempotency_key=" + calls[0]["key"].replace(":", "%3A"), calls[1]["url"]
        )
        # After a restart the open intent is reconciled again, not resent.
        self.assertEqual(["GET"], self.methods(calls, 1))
        self.assertEqual(calls[1]["url"], calls[2]["url"])

    def test_a_lost_reply_resends_the_original_after_an_authoritative_404(self):
        missing = json.dumps(
            {"code": "idempotency_key_not_found", "idempotency_key": self.OLD_KEY}
        )
        calls, statuses = self.run_sequence(
            [{"STUB_GET_STATUS": "404", "STUB_GET_BODY": missing}, {}],
            row=self.planted("unknown"),
        )
        self.assertEqual(statuses, {0: 200, 1: 200})
        self.assertEqual(["GET"], self.methods(calls, 0))
        self.assertIn("2026-01-01", calls[0]["url"])
        # The next run, on another day, sends the stored key and body unchanged.
        self.assertEqual(["POST"], self.methods(calls, 1))
        self.assertEqual(calls[1]["key"], self.OLD_KEY)
        self.assertEqual(calls[1]["body"], self.OLD_BODY)
        self.assertEqual(
            hashlib.sha256(calls[1]["body"].encode()).hexdigest(),
            self.planted("unknown")["payload_digest"],
        )

    def test_a_run_that_died_after_storing_reconciles_first(self):
        calls, statuses = self.run_sequence([{}], row=self.planted("sending"))
        self.assertEqual(statuses, {0: 200}, self.server_log)
        self.assertEqual(["GET"], [c["method"] for c in calls], self.server_log)

    def test_a_masked_404_keeps_the_outcome_unknown(self):
        calls, statuses = self.run_sequence(
            [{"STUB_GET_STATUS": "404", "STUB_GET_BODY": "{}"}] * 2,
            row=self.planted("unknown"),
        )
        self.assertEqual(statuses, {0: 200, 1: 200}, self.server_log)
        self.assertEqual(["GET", "GET"], [c["method"] for c in calls])

    def test_retry_after_is_kept_as_the_next_attempt(self):
        calls, statuses = self.run_sequence(
            [{"STUB_POST_STATUS": "503", "STUB_RETRY_AFTER": "9999"}, {}]
        )
        self.assertEqual(statuses, {0: 200, 1: 200}, self.server_log)
        self.assertEqual(["POST"], self.methods(calls, 0))
        self.assertEqual([], self.methods(calls, 1))


@unittest.skipUnless(
    INTEGRATION, "NOT_RUN: set HYHOME_INTEGRATION=1 for the isolated runner"
)
class IsolatedRunnerTests(unittest.TestCase):
    """A Code node runs only through the hardened external runner."""

    NETWORK = "hyhome-test-wiki-runner"

    def setUp(self):
        subprocess.run(
            ("docker", "network", "create", "--internal", "--label", LABEL,
             self.NETWORK),
            check=True, capture_output=True,
        )  # fmt: skip
        self.addCleanup(
            subprocess.run, ("docker", "network", "rm", self.NETWORK),
            capture_output=True, check=False,
        )  # fmt: skip
        workflow = {
            "id": "runnerProbe01", "name": "runner probe", "active": False,
            "settings": {},
            "nodes": [
                {"id": "a", "name": "Manual", "type": "n8n-nodes-base.manualTrigger",
                 "typeVersion": 1, "position": [0, 0], "parameters": {}},
                {"id": "b", "name": "Probe", "type": "n8n-nodes-base.code",
                 "typeVersion": 2, "position": [200, 0],
                 "parameters": {"jsCode": PROBE}},
            ],
            "connections": {
                "Manual": {"main": [[{"node": "Probe", "type": "main", "index": 0}]]}
            },
        }  # fmt: skip
        self.folder = _folder(self, {"probe.json": json.dumps(workflow)})

    def run_probe(self, runner_image: str, runner_token: str, token: str):
        # The runner carries the Compose hardening: read-only root, 1000:1000,
        # no capabilities, no-new-privileges, noexec /tmp, one internal network.
        subprocess.run(
            (
                "docker", "run", "-d", "--rm", "--name", "runner-e08",
                "--network", self.NETWORK, "--label", LABEL, "--read-only",
                "--user", "1000:1000", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges",
                "--tmpfs", "/tmp:rw,noexec,size=64m",
                "-e", "N8N_RUNNERS_TASK_BROKER_URI=http://n8n-e08:5679",
                "-e", f"N8N_RUNNERS_AUTH_TOKEN={runner_token}",
                runner_image,
            ),
            check=True, capture_output=True,
        )  # fmt: skip
        self.addCleanup(
            subprocess.run, ("docker", "rm", "-f", "runner-e08"),
            capture_output=True, check=False,
        )  # fmt: skip
        script = (
            "n8n import:workflow --input=/in/probe.json >/dev/null 2>&1 || exit 4;"
            " timeout 90 n8n execute --id=runnerProbe01 --rawOutput"
        )
        return _n8n(
            self.folder, script,
            "--name", "n8n-e08", "--network", self.NETWORK,
            "-e", "N8N_RUNNERS_MODE=external",
            "-e", f"N8N_RUNNERS_AUTH_TOKEN={token}",
            "-e", "N8N_RUNNERS_BROKER_LISTEN_ADDRESS=0.0.0.0",
            # The broker listens only after the import; the runner's readiness
            # retry backs off to 26 s, so 20 s could expire before it connects.
            "-e", "N8N_RUNNERS_TASK_REQUEST_TIMEOUT=60",
        )  # fmt: skip

    def test_the_runner_refuses_host_secret_module_peer_and_egress(self):
        token = os.urandom(12).hex()
        result = self.run_probe(RUNNER_IMAGE, token, token)
        # n8n prints an execution error on stdout, so keep both tails.
        self.assertEqual(
            result.returncode, 0, result.stdout[-600:] + result.stderr[-300:]
        )
        probe = _probe_result(result.stdout)
        self.assertEqual(
            {"env": "refused", "fs": "refused", "http": "refused",
             "peer": "refused", "egress": "refused"},
            probe,
        )  # fmt: skip

    def test_a_wrong_token_runs_nothing(self):
        result = self.run_probe(
            RUNNER_IMAGE, os.urandom(12).hex(), os.urandom(12).hex()
        )
        # The runner's grant request is refused (403), so the task waits for a
        # runner until it times out and the Code node never runs.
        self.assertIsNone(_probe_result(result.stdout))
        self.assertIn("Task request timed out", result.stdout)


if __name__ == "__main__":
    unittest.main()
