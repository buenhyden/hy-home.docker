"""D-N8N search-tools workflows: static safety contract and isolated import."""

import json
import os
import secrets
import subprocess
import unittest
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "infra/07-workflow/n8n/workloads/search-tools"
FLOWS = [
    "searxng-search",
    "firecrawl-collect",
    "crawl4ai-collect",
    "search-and-collect",
]
# Owner decision 2026-12-06 (revised): the self-hosted Firecrawl gate first;
# the official cloud API only on the guarded fallback branch.
CLOUD = "https://api.firecrawl.dev/v2/scrape"
APPROVED = {
    "https://searxng.hy.home.arpa/search": ("GET", "httpBasicAuth", 20000),
    "https://firecrawl.hy.home.arpa/v2/scrape": ("POST", "httpHeaderAuth", 80000),
    CLOUD: ("POST", "httpHeaderAuth", 80000),
    "https://crawl4ai.hy.home.arpa/crawl": ("POST", "httpHeaderAuth", 35000),
}
# Gate deadlines in ms (SearXNG: 6 s admission wait plus upstream search).
DEADLINES = {"searxng": 12000, "firecrawl": 75000, "api": 75000, "crawl4ai": 30000}
N8N_IMAGE = (
    "docker.n8n.io/n8nio/n8n:3.4.4@sha256:"
    "239af82b5092901ccf086942e1312a535faf6e329053ba653dad310eba119d19"
)


def load(name):
    return json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))


def http_nodes(flow):
    return [n for n in flow["nodes"] if n["type"] == "n8n-nodes-base.httpRequest"]


class SearchToolsContract(unittest.TestCase):
    def test_inactive_and_no_bound_credentials(self):
        for name in FLOWS:
            flow = load(name)
            self.assertFalse(flow["active"], name)
            for n in flow["nodes"]:
                self.assertNotIn("credentials", n, f"{name}: {n['name']}")

    def test_only_approved_gate_origins_and_no_firecrawl_cloud_nodes(self):
        for name in FLOWS:
            for n in load(name)["nodes"]:
                self.assertNotIn(
                    "firecrawl", n["type"].lower(), f"{name}: community/cloud node"
                )
                if n["type"] == "n8n-nodes-base.httpRequest":
                    url = n["parameters"]["url"]
                    self.assertIn(url, APPROVED, f"{name}: {url}")
                    self.assertNotIn(
                        "{{", url, "the origin is fixed, never an expression"
                    )
                    if urlsplit(url).hostname == "api.firecrawl.dev":
                        self.assertEqual(
                            name,
                            "firecrawl-collect",
                            "cloud only in the Firecrawl flow",
                        )

    def test_cloud_is_reachable_only_from_the_fallback_branch(self):
        flow = load("firecrawl-collect")
        preds = {}
        for src, outs in flow["connections"].items():
            for index, targets in enumerate(outs["main"]):
                for t in targets:
                    preds.setdefault(t["node"], []).append((src, index))
        cloud = [n["name"] for n in http_nodes(flow) if n["parameters"]["url"] == CLOUD]
        self.assertEqual(len(cloud), 1)
        # Walk back from the cloud call: the only way in is Use Cloud's true
        # output (index 0), after the budget check reserved a credit.
        path, node = [], cloud[0]
        while node != "Use Cloud":
            self.assertEqual(len(preds.get(node, [])), 1, f"{node} has one predecessor")
            node, index = preds[node][0]
            path.append(node)
        self.assertEqual(index, 0, "true branch of Use Cloud")
        self.assertEqual(
            path[:3], ["Reserve Cloud Credit", "Budget Check", "Read Cloud Usage"]
        )
        self.assertEqual(preds["Use Cloud"], [("Fallback Decision", 0)])

    def test_fallback_rules(self):
        script = next(
            n
            for n in load("firecrawl-collect")["nodes"]
            if n["name"] == "Fallback Decision"
        )["parameters"]["jsCode"]
        cases = [
            ({"outcome": "unavailable"}, True, True),
            (
                {"outcome": "failed", "http_status": 503, "error_origin": "gate"},
                True,
                True,
            ),
            (
                {
                    "outcome": "failed",
                    "http_status": 502,
                    "error_origin": "upstream_target",
                },
                True,
                False,
            ),
            (
                {
                    "outcome": "refused",
                    "http_status": 401,
                    "error_origin": "ingress_auth",
                },
                True,
                False,
            ),
            ({"outcome": "unknown", "http_status": 499}, True, False),
            (
                {
                    "outcome": "unknown",
                    "http_status": 504,
                    "failure_class": "UNKNOWN_OUTCOME",
                },
                True,
                False,
            ),
            ({"outcome": "unavailable"}, False, False),
        ]
        for reply, allow, want in cases:
            program = (
                "const item=JSON.parse(process.argv[1]);const allow=process.argv[3]==='1';"
                "const $input={first:()=>({json:item})};"
                "const $=()=>({first:()=>({json:{allow_cloud:allow}})});"
                "const out=new Function('$input','$',process.argv[2])($input,$);"
                "process.stdout.write(String(out[0].json.use_cloud));"
            )
            res = subprocess.run(
                [
                    "node",
                    "-e",
                    program,
                    json.dumps(reply),
                    script,
                    "1" if allow else "0",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(res.stdout, str(want).lower(), (reply, allow))

    def test_budget_stops_at_the_limit_or_after_402(self):
        script = next(
            n for n in load("firecrawl-collect")["nodes"] if n["name"] == "Budget Check"
        )["parameters"]["jsCode"]
        for row, ok in [
            ({"used": 0}, True),
            ({"used": 149}, True),
            # n8n's share of the shared free Firecrawl cloud key (decision K).
            ({"used": 150}, False),
            ({"used": 3, "exhausted": True}, False),
        ]:
            program = (
                "const item=JSON.parse(process.argv[1]);"
                "const $input={first:()=>({json:item})};"
                "const $=()=>({first:()=>({json:{urls:['https://example.com/']}})});"
                "try{new Function('$input','$',process.argv[2])($input,$);process.stdout.write('ok')}"
                "catch(e){process.stdout.write(e.message)}"
            )
            res = subprocess.run(
                ["node", "-e", program, json.dumps(row), script],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(res.stdout == "ok", ok, (row, res.stdout))

    def test_call_boundaries(self):
        for name in FLOWS:
            for n in http_nodes(load(name)):
                method, auth, timeout = APPROVED[n["parameters"]["url"]]
                p = n["parameters"]
                self.assertEqual((p["method"], p["genericAuthType"]), (method, auth))
                self.assertEqual(p["authentication"], "genericCredentialType")
                o = p["options"]
                self.assertEqual(o["timeout"], timeout)
                self.assertFalse(o["allowUnauthorizedCerts"])
                self.assertFalse(o["redirect"]["redirect"]["followRedirects"])
                self.assertTrue(o["response"]["response"]["neverError"])
                self.assertFalse(n.get("retryOnFail", False), "no automatic resend")
                host = urlsplit(p["url"]).hostname.split(".")[0]
                self.assertGreater(
                    timeout, DEADLINES[host], "client waits longer than the gate"
                )

    def test_subworkflow_ids_resolve(self):
        ids = {load(n)["id"] for n in FLOWS}
        for n in load("search-and-collect")["nodes"]:
            if n["type"] == "n8n-nodes-base.executeWorkflow":
                self.assertIn(n["parameters"]["workflowId"]["value"], ids)

    def test_classifier_maps_gate_replies(self):
        code = next(
            n
            for n in load("firecrawl-collect")["nodes"]
            if n["name"] == "Classify Reply"
        )
        script = code["parameters"]["jsCode"]
        cases = {
            200: "ok",
            429: "deferred",
            401: "refused",
            403: "refused",
            499: "unknown",
            504: "unknown",
            0: "unknown",
            502: "failed",
        }
        for status, want in cases.items():
            reply = {
                "statusCode": status,
                "headers": {"x-diagnostic-id": "d1", "retry-after": "7"},
                "body": json.dumps({"failure_class": "X", "error_origin": "network"}),
            }
            program = (
                "const item=JSON.parse(process.argv[1]);"
                "const $input={first:()=>({json:item})};"
                "const out=new Function('$input',process.argv[2])($input);"
                "process.stdout.write(JSON.stringify(out[0].json));"
            )
            res = subprocess.run(
                ["node", "-e", program, json.dumps(reply), script],
                capture_output=True,
                text=True,
                check=True,
            )
            got = json.loads(res.stdout)
            self.assertEqual(got["outcome"], want, status)
            self.assertEqual(got["diagnostic_id"], "d1")
            self.assertEqual(got["retry_after_seconds"], 7)


@unittest.skipUnless(os.environ.get("HYHOME_INTEGRATION") == "1", "needs Docker")
class IsolatedImport(unittest.TestCase):
    def test_all_flows_import_inactive_into_n8n_3_4_4(self):
        script = (
            "set -e; for f in " + " ".join(FLOWS) + "; do "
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
        self.assertEqual(set(got), {load(n)["id"] for n in FLOWS})
        self.assertFalse(any(got.values()))


if __name__ == "__main__":
    unittest.main()
