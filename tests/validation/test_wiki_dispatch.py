"""Wiki dispatch: binding validator, decision policy and an isolated n8n import (SPEC-0274 TSK-0003).

The validator and policy tests always run. The isolated tests import the
inactive workflow into a throwaway n8n container with no network and export
it back, run a copy against an API stub on the container's loopback, and run
a Code node through the hardened external runner on a test-only internal
network; they run only with HYHOME_INTEGRATION=1, and a skip is NOT_RUN.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import secrets
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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
            node = _node(w, "Submit Job")["parameters"]
            node["jsonBody"] = node["jsonBody"].replace(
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
        self.assertEqual(
            policy.on_reconcile(404, attempt=1, max_attempts=3).kind, "retry"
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
                workflow["connections"][trigger]["main"][0][0]["node"], "Plan Operation"
            )
        body = _node(workflow, "Submit Job")["parameters"]["jsonBody"]
        for field in ("idempotency_key", "scheduled_at", "deadline_at", "attempt"):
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
const mode = process.env.STUB_MODE;
http.createServer((q, r) => {
  q.on('data', () => {});
  q.on('end', () => {
    fs.appendFileSync('/tmp/stub.log', JSON.stringify({method: q.method,
      url: q.url, key: q.headers['idempotency-key'] || null,
      auth: !!q.headers['authorization']}) + '\\n');
    r.writeHead(q.method !== 'POST' ? 200 : mode === 'accept' ? 202 : 503,
      {'content-type': 'application/json'});
    r.end(JSON.stringify(q.method !== 'POST' ? {jobs: []}
      : mode === 'accept' ? {job_id: 'j1'} : {}));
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


def _key() -> str:
    return os.urandom(16).hex()


def _n8n(folder, script, *extra, timeout=240):
    return subprocess.run(
        (
            "docker", "run", "--rm", "--label", LABEL, "--entrypoint", "sh",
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


@unittest.skipUnless(
    INTEGRATION, "NOT_RUN: set HYHOME_INTEGRATION=1 for the isolated n8n container"
)
class IsolatedApiStubTests(unittest.TestCase):
    """A copy of the inactive workflow runs once against a loopback stub."""

    def run_against_stub(self, mode: str) -> list[dict]:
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
        credential = [{
            "id": "stubCred01", "name": "stub", "type": "httpHeaderAuth",
            "data": {"name": "Authorization", "value": "Bearer stub-only"},
        }]  # fmt: skip
        folder = _folder(self, {
            "workflow.json": json.dumps(workflow),
            "credential.json": json.dumps(credential),
            "stub.js": STUB,
        })  # fmt: skip
        script = (
            "node /in/stub.js & sleep 1;"
            " n8n import:credentials --input=/in/credential.json >/dev/null 2>&1 || exit 3;"
            " n8n import:workflow --input=/in/workflow.json >/dev/null 2>&1 || exit 4;"
            " n8n execute --id=wikiDispatchStub01 >/dev/null 2>&1 || exit 5;"
            " cat /tmp/stub.log"
        )
        result = _n8n(folder, script, "--network", "none", "-e", f"STUB_MODE={mode}")
        self.assertEqual(result.returncode, 0, result.stderr[-300:])
        return [json.loads(line) for line in result.stdout.splitlines() if line]

    def test_accepted_submit_is_one_post_with_its_key(self):
        calls = self.run_against_stub("accept")
        self.assertEqual(["POST"], [c["method"] for c in calls])
        self.assertTrue(calls[0]["key"].startswith("source-refresh:"))
        self.assertTrue(calls[0]["auth"])

    def test_a_failed_submit_reconciles_by_key_and_never_resends(self):
        calls = self.run_against_stub("fail")
        self.assertEqual(["POST", "GET"], [c["method"] for c in calls])
        self.assertIn(
            "idempotency_key=" + calls[0]["key"].replace(":", "%3A"), calls[1]["url"]
        )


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
            "-e", "N8N_RUNNERS_ENABLED=true", "-e", "N8N_RUNNERS_MODE=external",
            "-e", f"N8N_RUNNERS_AUTH_TOKEN={token}",
            "-e", "N8N_RUNNERS_BROKER_LISTEN_ADDRESS=0.0.0.0",
            "-e", "N8N_RUNNERS_TASK_REQUEST_TIMEOUT=20",
        )  # fmt: skip

    def test_the_runner_refuses_host_secret_module_peer_and_egress(self):
        token = os.urandom(12).hex()
        result = self.run_probe(RUNNER_IMAGE, token, token)
        self.assertEqual(result.returncode, 0, result.stderr[-300:])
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
