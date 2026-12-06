"""D-AGENT T04: the agent -> n8n gateway workflow's fixed scope and boundary."""

import json
import os
import secrets
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "infra/07-workflow/n8n/workloads/search-tools"
FLOW = json.loads((DIR / "agent-gateway.json").read_text(encoding="utf-8"))
CONSUMERS = {"claude-a", "claude-b", "codex-a", "codex-b"}
ALLOWED_SUBFLOWS = {"hyhSearxngSrch01", "hyhSearchCollect"}
N8N_IMAGE = (
    "docker.n8n.io/n8nio/n8n:3.4.4@sha256:"
    "239af82b5092901ccf086942e1312a535faf6e329053ba653dad310eba119d19"
)


def node(name):
    return next(n for n in FLOW["nodes"] if n["name"] == name)


def validate(body, consumer="claude-b"):
    """Run the Validate node's own JavaScript under node with stub n8n globals."""
    js = node("Validate")["parameters"]["jsCode"]
    item = {
        "webhookUrl": f"https://n8n.example/webhook/hyhome-agent/{consumer}",
        "body": body,
    }
    prog = (
        f"const $input={{first:()=>({{json:{json.dumps(item)}}})}};"
        f"const f=()=>{{{js}}};"
        "try{process.stdout.write(JSON.stringify({ok:f()[0].json}))}"
        "catch(e){process.stdout.write(JSON.stringify({err:e.message}))}"
    )
    res = subprocess.run(
        ["node", "-e", prog], capture_output=True, text=True, check=True
    )
    return json.loads(res.stdout)


class GatewayScope(unittest.TestCase):
    def test_inactive_and_no_bound_credentials(self):
        self.assertFalse(FLOW["active"])
        for n in FLOW["nodes"]:
            self.assertNotIn("credentials", n, n["name"])

    def test_one_header_auth_webhook_per_agent_consumer(self):
        hooks = [n for n in FLOW["nodes"] if n["type"] == "n8n-nodes-base.webhook"]
        self.assertEqual(
            {h["parameters"]["path"] for h in hooks},
            {f"hyhome-agent/{c}" for c in CONSUMERS},
        )
        for h in hooks:
            p = h["parameters"]
            self.assertEqual(
                (p["httpMethod"], p["authentication"], p["responseMode"]),
                ("POST", "headerAuth", "responseNode"),
            )

    def test_only_the_approved_subworkflows_and_no_direct_calls(self):
        types = {n["type"] for n in FLOW["nodes"]}
        self.assertNotIn("n8n-nodes-base.httpRequest", types)
        self.assertFalse(any("firecrawl" in t.lower() for t in types))
        calls = [
            n for n in FLOW["nodes"] if n["type"] == "n8n-nodes-base.executeWorkflow"
        ]
        self.assertEqual(
            {c["parameters"]["workflowId"]["value"] for c in calls}, ALLOWED_SUBFLOWS
        )
        for c in calls:
            self.assertTrue(c["parameters"]["options"]["waitForSubWorkflow"])
            self.assertEqual(c["onError"], "continueErrorOutput")

    def test_bounded_wait_and_no_saved_payloads(self):
        s = FLOW["settings"]
        self.assertLessEqual(s["executionTimeout"], 180)
        self.assertEqual(
            (s["saveDataSuccessExecution"], s["saveDataErrorExecution"]),
            ("none", "none"),
        )

    def test_reply_never_carries_secrets(self):
        js = node("Shape Reply")["parameters"]["jsCode"]
        self.assertIn("token|authorization|cookie|secret|key$", js)

    def test_idempotency_is_one_atomic_postgres_claim(self):
        types = {n["type"] for n in FLOW["nodes"]}
        self.assertNotIn("n8n-nodes-base.dataTable", types)  # get+upsert raced
        claim = node("Claim Request")
        p = claim["parameters"]
        self.assertEqual(
            (claim["type"], p["operation"]),
            ("n8n-nodes-base.postgres", "executeQuery"),
        )
        q = p["query"]
        self.assertIn("ON CONFLICT (consumer, idem_key) DO NOTHING", q)
        self.assertIn("RETURNING 1 AS claimed", q)
        self.assertNotIn("{{", q)  # values only as bound parameters
        self.assertIn("$3", q)
        self.assertTrue(p["options"]["queryReplacement"].startswith("={{ ["))
        self.assertTrue(claim["alwaysOutputData"])  # no row must still reach 409
        flow = FLOW["connections"]
        self.assertEqual(flow["Validate"]["main"][0][0]["node"], "Claim Request")
        self.assertEqual(flow["Claim Request"]["main"][0][0]["node"], "Duplicate?")
        dup = flow["Duplicate?"]["main"]
        self.assertEqual(
            (dup[0][0]["node"], dup[1][0]["node"]), ("Reply 409", "Search Only?")
        )
        ddl = (DIR / "agent-gateway.sql").read_text(encoding="utf-8")
        self.assertIn("PRIMARY KEY (consumer, idem_key)", ddl)
        self.assertIn("GRANT SELECT, INSERT ON agent_gateway.requests", ddl)
        self.assertNotIn("PASSWORD", ddl.split("--")[-1])

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_validate_accepts_and_refuses(self):
        ok = validate(
            {"op": "search_and_collect", "query": "x", "idempotency_key": "abcd1234"}
        )
        self.assertEqual(
            ok["ok"],
            {
                "consumer": "claude-b",
                "op": "search_and_collect",
                "query": "x",
                "key": "claude-b:abcd1234",
                "crawler": "crawl4ai",
                "max_urls": 3,
                "allow_cloud": False,
            },
        )
        k = {"idempotency_key": "abcd1234"}
        bad = {
            "consumer": ({"op": "search", "query": "x", **k}, "admin"),
            "key:webhook": ({"op": "search", "query": "x", "webhook": "u", **k}, None),
            "key:allow_cloud": (
                {"op": "search_and_collect", "query": "x", "allow_cloud": True, **k},
                None,
            ),
            "op": ({"op": "run_workflow", "query": "x", **k}, None),
            "query": ({"op": "search", "query": "a\u0000b", **k}, None),
            "idempotency_key": (
                {"op": "search", "query": "x", "idempotency_key": "short"},
                None,
            ),
            "max_urls": (
                {"op": "search_and_collect", "query": "x", "max_urls": 9, **k},
                None,
            ),
            "crawler": (
                {"op": "search_and_collect", "query": "x", "crawler": "cloud", **k},
                None,
            ),
            "search_keys": ({"op": "search", "query": "x", "max_urls": 2, **k}, None),
        }
        for code, (body, consumer) in bad.items():
            got = validate(body, consumer or "claude-b")
            self.assertEqual(got.get("err"), f"INVALID_REQUEST {code}", code)


@unittest.skipUnless(os.environ.get("HYHOME_INTEGRATION") == "1", "needs Docker")
class IsolatedImport(unittest.TestCase):
    def test_gateway_imports_inactive_with_its_subworkflows(self):
        flows = [
            "searxng-search",
            "firecrawl-collect",
            "crawl4ai-collect",
            "search-and-collect",
            "agent-gateway",
        ]
        script = (
            "set -e; for f in " + " ".join(flows) + "; do "
            "n8n import:workflow --input=/in/$f.json >/dev/null 2>&1; done; "
            "n8n export:workflow --all --output=/tmp/x.json >/dev/null 2>&1; "
            "node -e \"const w=require('/tmp/x.json');"
            'process.stdout.write(JSON.stringify(w.map(f=>[f.id,f.active])))"'
        )
        res = subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--name",
                "agw-import",
                "--network",
                "none",
                "-v",
                f"{DIR}:/in:ro",
                "-e",
                f"N8N_ENCRYPTION_KEY={secrets.token_hex(16)}",
                "--entrypoint",
                "sh",
                N8N_IMAGE,
                "-c",
                script,
            ],
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr[-500:])
        got = dict(json.loads(res.stdout.strip().splitlines()[-1]))
        self.assertIn("hyhAgentGateway1", got)
        self.assertFalse(any(got.values()))


if __name__ == "__main__":
    unittest.main()
