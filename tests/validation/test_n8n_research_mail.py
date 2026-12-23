"""D-N8N research mail: Gmail label ingestion and report email delivery.

Static safety contract, the Code-node logic run in node with fixtures, and,
with HYHOME_INTEGRATION=1, the ledger SQL in a throwaway PostgreSQL, the
ingest payload against the blog-data Gateway verify image and an isolated
import into n8n 3.5.6. Nothing here reaches Gmail, an SMTP server or HOME.
"""

import base64
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "infra/07-workflow/n8n/workloads/research-mail"
GENERAL_SQL = ROOT / "infra/07-workflow/n8n/workloads/general-mail/ledger.sql"
FLOWS = ["gmail-ingestion", "research-email-delivery", "research-telegram-delivery"]
TG = "research-telegram-delivery"
BOTS = {
    "6eabd835f969": ("Send Telegram (News)", "Classify Telegram (News)"),
    "25674fbc0bf3": ("Send Telegram (DevOps)", "Classify Telegram (DevOps)"),
    "8d0925bc571d": ("Send Telegram (Business)", "Classify Telegram (Business)"),
}
GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
GATEWAY = "http://blog-ingestion:8787"
# One page of one label: the exact query, and the stored pageToken when the
# cursor has one (v20 G-GMAIL Part B). No labelIds array: it would mean AND.
LIST_URL = (
    "=" + GMAIL + "?q={{ encodeURIComponent($json.q) }}&maxResults=100"
    "{{ $json.page_token ? '&pageToken=' + encodeURIComponent($json.page_token) : '' }}"
)
N8N_IMAGE = "docker.n8n.io/n8nio/n8n:3.5.6@sha256:9a233a6b05e1265c17b6969e4e8514529981cb2b9711c8b8e3d5be2b6b44eb03"
PG_IMAGE = "postgres:18.7-alpine"
# The deployed Gateway (blog-data 593d511855, its SPEC-0174 `mail` kind), built locally.
GATEWAY_IMAGE = "hy-home/blog-ingestion:8830163cb0739d24fbce6ae78d1a45091daf4aee"
INTEGRATION = os.environ.get("HYHOME_INTEGRATION") == "1"
# The restore statements, exactly as the README gives them (placeholders in <>).
HOLD = """UPDATE research_mail.{ch}_channel SET enabled = false, generation = GREATEST(generation, <RECORDED_GENERATION>) + 1, updated_at = now() WHERE channel = '{ch}'"""
RECONCILE = """UPDATE research_mail.delivery_ledger l
SET state = 'unknown', reason = 'restore_reconcile', updated_at = now()
FROM research_mail.{ch}_channel c
WHERE l.channel = '{ch}' AND c.channel = '{ch}' AND l.state = 'sending' AND l.generation < c.generation
RETURNING l.report_id::text AS report_id, l.state"""
RECORD = """SELECT channel, last_seq, generation, now() AS recorded_at FROM research_mail.{ch}_channel"""
LIST_CLOSED = """SELECT l.report_id::text AS report_id, l.delivery_seq, l.job_id FROM research_mail.delivery_ledger l WHERE l.channel = '{ch}' AND l.state = 'not_eligible' AND l.reason = 'restore_closed' ORDER BY l.delivery_seq"""
LIST_DONE = """SELECT l.report_id::text AS report_id, l.delivery_seq FROM research_mail.delivery_ledger l WHERE l.channel = '{ch}' AND l.state IN ('sent', 'unknown') ORDER BY l.delivery_seq"""
STALE_SENDING = """SELECT l.channel, l.report_id::text AS report_id, l.delivery_seq, l.intent_at FROM research_mail.delivery_ledger l WHERE l.state = 'sending' AND l.intent_at < now() - interval '300 seconds' ORDER BY l.intent_at"""
STALE_UNKNOWN = """UPDATE research_mail.delivery_ledger l SET state = 'unknown', reason = 'execution_timeout', updated_at = now() WHERE l.state = 'sending' AND l.intent_at < now() - interval '300 seconds' RETURNING l.channel, l.report_id::text AS report_id, l.state"""
RESET_CURSOR = """UPDATE research_mail.{ch}_channel SET last_seq = <GATEWAY_MAX_SEQ>, activated_at = now(), updated_at = now() WHERE channel = '{ch}'"""
CLOSE_OPEN = """UPDATE research_mail.delivery_ledger l
SET state = 'not_eligible', reason = 'restore_closed', updated_at = now()
FROM research_mail.{ch}_channel c
WHERE l.channel = '{ch}' AND c.channel = '{ch}' AND l.state IN ('claimed', 'deferred') AND l.generation < c.generation
RETURNING l.report_id::text AS report_id, l.state"""


def load(name):
    return json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))


def node(flow, name):
    return next(n for n in load(flow)["nodes"] if n["name"] == name)


def js(flow, name):
    return node(flow, name)["parameters"]["jsCode"]


def query(flow, name):
    return node(flow, name)["parameters"]["query"]


def preds(flow):
    out = {}
    for src, outs in load(flow)["connections"].items():
        for index, targets in enumerate(outs["main"]):
            for t in targets:
                out.setdefault(t["node"], []).append((src, index))
    return out


RUNNER = r"""
// Items come on stdin: one argument is capped at 128 KiB on Linux.
const [code, items, refs, $runIndex] = [process.argv[1], JSON.parse(require('fs').readFileSync(0, 'utf8')), JSON.parse(process.argv[2]), Number(process.argv[3])];
const wrap = (a) => a.map((x) => (x && Object.hasOwn(x, 'json') ? x : { json: x }));
const $input = { all: () => wrap(items), first: () => wrap(items)[0] };
const $ = (n) => ({ all: () => wrap(refs[n] ?? []), last: () => wrap(refs[n] ?? []).at(-1), first: () => wrap(refs[n] ?? [])[0] });
try {
  const out = new Function('$input', '$', '$runIndex', code)($input, $, $runIndex);
  process.stdout.write(JSON.stringify({ ok: out.map((o) => o.json) }));
} catch (e) {
  process.stdout.write(JSON.stringify({ error: e.message }));
}
"""


def datetime_iso(ms):
    import datetime

    return (
        datetime.datetime.fromtimestamp(ms / 1000, datetime.UTC)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def NOW_ISO():
    import datetime

    return datetime.datetime.now(datetime.UTC).isoformat()


def run(flow, name, items, refs=None, run_index=0):
    res = subprocess.run(
        [
            "node",
            "-e",
            RUNNER,
            js(flow, name),
            # Decide Send reads the trigger time for its run budget; a run
            # started now is within it unless a test says otherwise.
            json.dumps(
                {
                    "Every 10 Minutes": [{"timestamp": NOW_ISO()}],
                    "Every 15 Minutes": [{"timestamp": NOW_ISO()}],
                    "Advance Cursor": [
                        {
                            "last_seq": 0,
                            "activated_at": "2026-01-01T00:00:00Z",
                            "due_rows": [],
                        }
                    ],
                    **(refs or {}),
                }
            ),
            str(run_index),
        ],
        input=json.dumps(items),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(res.stdout)


def b64(text):
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")


def message(
    mid="18c0ffee0000aaaa",
    text=None,
    html=None,
    frm="Owner <Owner@Example.com>",
    size=2000,
    attach=0,
    auth="mx.google.com; dkim=pass header.i=@example.com; spf=pass; dmarc=pass (p=NONE) header.from=example.com",
    labels=("INBOX",),
    internal=None,
    parts=None,
):
    # A message received an hour ago is inside the two-day window.
    internal = internal or str(int((time.time() - 3600) * 1000))
    parts = list(parts or [])
    if text is not None:
        parts.append({"mimeType": "text/plain", "body": {"data": b64(text)}})
    if html is not None:
        parts.append({"mimeType": "text/html", "body": {"data": b64(html)}})
    parts += [
        {
            "mimeType": "application/zip",
            "filename": f"a{i}.zip",
            "body": {"attachmentId": "x"},
        }
        for i in range(attach)
    ]
    return {
        "id": mid,
        "labelIds": list(labels),
        "sizeEstimate": size,
        "internalDate": internal,
        "payload": {
            "mimeType": "multipart/mixed",
            "headers": [
                *([{"name": "Authentication-Results", "value": auth}] if auth else []),
                {"name": "From", "value": frm},
                {"name": "Subject", "value": "  Weekly\tnotes  "},
            ],
            "parts": parts,
        },
    }


CLAIM = {
    "message_id": "18c0ffee0000aaaa",
    "message_sha256": "a" * 64,
    "kind": "news",
    "identity_sha256": "c" * 64,
}


def normalize(response):
    return run(
        "gmail-ingestion", "Normalize Mail", [response], {"Claimed Only": [CLAIM]}
    )["ok"][0]


class Contract(unittest.TestCase):
    def test_committed_flows_are_the_generator_output(self):
        # generate_flows.py is the only source; the JSON is never hand-edited.
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(
                [sys.executable, str(DIR / "generate_flows.py"), out],
                check=True,
                capture_output=True,
            )
            for name in (
                "gmail-ingestion.json",
                "research-email-delivery.json",
                "research-telegram-delivery.json",
            ):
                with self.subTest(flow=name):
                    self.assertEqual(
                        (DIR / name).read_bytes(), (Path(out) / name).read_bytes()
                    )

    def test_inactive_without_credentials_or_saved_execution_data(self):
        for name in FLOWS:
            flow = load(name)
            self.assertFalse(flow["active"], name)
            self.assertEqual(16, len(flow["id"]))
            s = flow["settings"]
            self.assertEqual(
                ("none", "none", False),
                (
                    s["saveDataSuccessExecution"],
                    s["saveDataErrorExecution"],
                    s["saveManualExecutions"],
                ),
            )
            for n in flow["nodes"]:
                self.assertNotIn("credentials", n, f"{name}: {n['name']}")
                self.assertNotIn(
                    n["type"],
                    {
                        "n8n-nodes-base.gmail",
                        "n8n-nodes-base.gmailTrigger",
                        "n8n-nodes-base.webhook",
                    },
                )

    def test_http_calls_have_fixed_origins_and_no_redirect_or_retry(self):
        allowed = {
            ("GET", LIST_URL, "googleOAuth2Api"),
            ("GET", "=" + GMAIL + "/{{ $json.message_id }}", "googleOAuth2Api"),
            ("POST", GATEWAY + "/v1/ingestions", "httpHeaderAuth"),
            ("GET", GATEWAY + "/v1/deliveries", "httpHeaderAuth"),
            (
                "GET",
                "=" + GATEWAY + "/v1/deliveries/{{ $json.report_id }}",
                "httpHeaderAuth",
            ),
        }
        seen = set()
        for name in FLOWS:
            text = (DIR / f"{name}.json").read_text(encoding="utf-8")
            self.assertNotIn("/attachments", text, "attachments are never downloaded")
            for n in load(name)["nodes"]:
                if n["type"] != "n8n-nodes-base.httpRequest":
                    continue
                p = n["parameters"]
                key = (
                    p["method"],
                    p["url"],
                    p.get("nodeCredentialType") or p.get("genericAuthType"),
                )
                self.assertIn(key, allowed, n["name"])
                seen.add(key)
                o = p["options"]
                self.assertEqual(20000, o["timeout"])
                self.assertFalse(o["redirect"]["redirect"]["followRedirects"])
                self.assertTrue(o["response"]["response"]["neverError"])
                self.assertFalse(n.get("retryOnFail", False))
                # A dropped connection or a timeout must reach the classifier
                # as "no answer", not abort the run with a claim left behind.
                self.assertEqual("continueRegularOutput", n.get("onError"), n["name"])
        self.assertEqual(allowed, seen)

    def test_postgres_values_are_bound_never_interpolated(self):
        for name in FLOWS:
            for n in load(name)["nodes"]:
                if n["type"] == "n8n-nodes-base.postgres":
                    self.assertGreaterEqual(
                        n["typeVersion"], 2.8, "one bind value per expression"
                    )
                    self.assertNotIn("{{", n["parameters"]["query"], n["name"])

    def test_gateway_post_only_after_sender_screen_and_source_hash(self):
        p = preds("gmail-ingestion")
        chain, cur = [], "Send to Gateway"
        while cur in p:
            self.assertEqual(1, len(p[cur]), cur)
            cur, index = p[cur][0]
            chain.append((cur, index))
        names = [c for c, _ in chain]
        self.assertLess(names.index("Hash Source"), names.index("Screen Sender"))
        self.assertIn(("Screen?", 0), chain)
        self.assertLess(names.index("Screen Sender"), names.index("Claim Message"))

    def test_provider_calls_follow_durable_intent_and_fallback_only_after_primary(self):
        p = preds("research-email-delivery")
        self.assertEqual([("Join Message", 0)], p["Send Email"])
        self.assertEqual([("Mark Sending", 0)], p["Join Message"])
        self.assertEqual([("Join Fallback", 0)], p["Send Email (Fallback)"])
        self.assertEqual([("Fallback Intent", 0)], p["Join Fallback"])
        self.assertEqual([("Use Fallback?", 0)], p["Fallback Intent"])
        self.assertEqual([("Classify Send", 0)], p["Use Fallback?"])
        self.assertEqual(
            sorted([("Send Email", 0), ("Send Email", 1)]), sorted(p["Classify Send"])
        )
        for name in ("Send Email", "Send Email (Fallback)"):
            n = node("research-email-delivery", name)
            self.assertEqual("continueErrorOutput", n["onError"])
            self.assertFalse(n["retryOnFail"])

    def test_telegram_sends_only_after_intent_through_its_job_bot(self):
        p = preds(TG)
        self.assertEqual([("Mark Sending", 0)], p["Join Message"])
        self.assertEqual([("Join Message", 0)], p["Route Job"])
        rules = node(TG, "Route Job")["parameters"]["rules"]["values"]
        for index, (job, (send, cls)) in enumerate(BOTS.items()):
            self.assertEqual(
                job, rules[index]["conditions"]["conditions"][0]["rightValue"]
            )
            self.assertEqual([("Route Job", index)], p[send])
            self.assertEqual(sorted([(send, 0), (send, 1)]), sorted(p[cls]))
            n = node(TG, send)
            self.assertEqual("continueErrorOutput", n["onError"])
            self.assertFalse(n["retryOnFail"])
            extra = n["parameters"]["additionalFields"]
            # n8n sends Markdown when parse_mode is empty; HTML with escaped text is exact.
            self.assertEqual("HTML", extra["parse_mode"])
            self.assertFalse(extra["appendAttribution"])
        self.assertEqual([("Route Job", len(BOTS))], p["No Bot"])
        self.assertEqual(
            "extra", node(TG, "Route Job")["parameters"]["options"]["fallbackOutput"]
        )
        for q in (
            "Advance Cursor",
            "Claim Delivery",
            "Mark Sending",
            "Record Deferral",
            "Record Send",
        ):
            text = query(TG, q)
            self.assertNotIn("'email'", text, q)
            self.assertNotIn("email_", text, q)

    def test_mark_sending_is_the_restore_fence_and_late_hold(self):
        for flow, ch in (("research-email-delivery", "email"), (TG, "telegram")):
            text = query(flow, "Mark Sending")
            # The channel row is locked FOR SHARE: a committed hold is never passed.
            self.assertIn(f"WHERE channel = '{ch}' AND enabled FOR SHARE", text, flow)
            self.assertIn(
                "l.generation = $3::bigint AND l.generation = c.generation", text, flow
            )
            self.assertEqual(
                "={{ $json.report_id }},{{ $json.content_sha256 }},{{ $json.generation }}",
                node(flow, "Mark Sending")["parameters"]["options"]["queryReplacement"],
            )
            claim = query(flow, "Claim Delivery")
            self.assertIn(
                f"FROM research_mail.{ch}_channel c WHERE c.channel = '{ch}' AND c.enabled",
                claim,
            )
            self.assertIn("c.generation\nFROM", claim)
            self.assertIn("generation = EXCLUDED.generation", claim)
            self.assertIn("l.generation < EXCLUDED.generation", claim)
            self.assertIn("l.state, l.generation;", claim)
            adv = query(flow, "Advance Cursor")
            self.assertIn("l.delivery_seq > c.last_seq", adv)
            self.assertIn(f"l.channel = '{ch}' AND l.generation = c.generation", adv)

    def test_one_run_cannot_outlive_the_execution_timeout_on_rechecks(self):
        for flow in ("research-email-delivery", TG):
            params = node(flow, "List Deliveries")["parameters"]["queryParameters"][
                "parameters"
            ]
            limit = int(next(p["value"] for p in params if p["name"] == "limit"))
            timeout_ms = node(flow, "Recheck Delivery")["parameters"]["options"][
                "timeout"
            ]
            budget = load(flow)["settings"]["executionTimeout"]
            self.assertEqual(10, limit, flow)
            self.assertLess(
                limit * timeout_ms / 1000, budget, flow
            )  # 10 x 20 s < 300 s
            self.assertIn(
                "README step 4", query(flow, "Advance Cursor"), "bump needs the reset"
            )

    def test_fallback_smtp_has_its_own_fence(self):
        flow = "research-email-delivery"
        text = query(flow, "Fallback Intent")
        for part in (
            "l.state = 'sending'",
            "WHERE channel = 'email' AND enabled AND fallback_enabled FOR SHARE",
            "d.enabled FOR SHARE OF d",
            "l.generation = $2::bigint AND l.generation = c.generation",
            "RETURNING",
            "reason = 'fallback_held'",
            "NOT EXISTS (SELECT 1 FROM ok)",
        ):
            self.assertIn(part, text)
        self.assertEqual(
            "={{ $json.report_id }},{{ $json.generation }}",
            node(flow, "Fallback Intent")["parameters"]["options"]["queryReplacement"],
        )
        report = str(uuid.uuid4())
        sent = {"report_id": report, "subject": "s", "generation": 2}
        guard = {
            "report_id": report,
            "to_address": "a@example.com",
            "from_address": "b@example.com",
        }
        refs = {"Use Fallback?": [sent]}
        out = run(flow, "Join Fallback", [guard, {"success": True}], refs)["ok"]
        self.assertEqual(
            [{**sent, "to_address": "a@example.com", "from_address": "b@example.com"}],
            out,
        )
        self.assertEqual([], run(flow, "Join Fallback", [{}], refs)["ok"])

    def test_one_delivery_at_a_time_and_the_next_starts_after_the_record(self):
        for flow in ("research-email-delivery", TG):
            wf = load(flow)
            loop = next(n for n in wf["nodes"] if n["name"] == "Loop Over Items")
            self.assertEqual("n8n-nodes-base.splitInBatches", loop["type"])
            self.assertEqual(1, loop["parameters"]["batchSize"], flow)
            p = preds(flow)
            conn = wf["connections"]
            # Claim stays outside the loop; the loop feeds Recheck only through its loop output.
            self.assertEqual(
                [("Claimed Deliveries", 0)],
                [x for x in p["Loop Over Items"] if x[0] == "Claimed Deliveries"],
            )
            self.assertEqual([("Loop Over Items", 1)], p["Recheck Delivery"], flow)
            self.assertEqual(
                [], conn["Loop Over Items"]["main"][0], "done output is unused"
            )
            # The next row starts only when this row's ledger record (or deferral) finished.
            self.assertEqual(
                sorted(
                    [
                        ("Claimed Deliveries", 0),
                        ("Record Send", 0),
                        ("Record Deferral", 0),
                    ]
                ),
                sorted(p["Loop Over Items"]),
                flow,
            )
            for end in ("Record Send", "Record Deferral"):
                self.assertEqual(
                    [[{"node": "Loop Over Items", "type": "main", "index": 0}]],
                    conn[end]["main"],
                    (flow, end),
                )
            self.assertNotIn("Loop Over Items", p.get("Claim Delivery", []))

    def test_decide_send_follows_the_run_index_of_the_loop(self):
        a, b = str(uuid.uuid4()), str(uuid.uuid4())
        claims = [
            {"report_id": a, "generation": 4},
            {"report_id": b, "generation": 5},
        ]
        body = {
            "report_id": b,
            "job_id": "8d0925bc571d",
            "report_date": "2026-12-09",
            "items": [],
        }
        out = run(
            "research-email-delivery",
            "Decide Send",
            [{"statusCode": 200, "body": body}],
            {"Claimed Deliveries": claims},
            run_index=1,
        )["ok"][0]
        self.assertEqual(
            (b, 5, "send"), (out["report_id"], out["generation"], out["action"])
        )
        # The answer of another report is never taken for this iteration.
        out = run(
            "research-email-delivery",
            "Decide Send",
            [{"statusCode": 200, "body": body}],
            {"Claimed Deliveries": claims},
            run_index=0,
        )["ok"][0]
        self.assertEqual((a, "deferred"), (out["report_id"], out["action"]))

    def test_no_provider_node_is_reachable_without_its_fence(self):
        providers = {
            "research-email-delivery": [
                ("Send Email", "Mark Sending"),
                ("Send Email (Fallback)", "Mark Sending"),
                ("Send Email (Fallback)", "Fallback Intent"),
            ],
            TG: [(send, "Mark Sending") for send, _ in BOTS.values()],
        }
        for flow, pairs in providers.items():
            edges = {}
            for src, outs in load(flow)["connections"].items():
                for targets in outs["main"]:
                    edges.setdefault(src, set()).update(t["node"] for t in targets)
            for name, cut in pairs:
                seen, todo = set(), ["Every 10 Minutes"]
                while todo:  # walk the graph as if the fence answered nothing
                    cur = todo.pop()
                    if cur in seen or cur == cut:
                        continue
                    seen.add(cur)
                    todo.extend(edges.get(cur, ()))
                self.assertIn("Record Deferral", seen, flow)
                self.assertNotIn(name, seen, f"{flow}: {name} bypasses {cut}")

    def test_readme_carries_the_exact_restore_statements(self):
        readme = (DIR / "README.md").read_text(encoding="utf-8")
        flat = readme.replace("\n   ", "\n")
        # The README prints the email form of the two ledger statements and says
        # to swap email for telegram; the other two it prints for both channels.
        for tpl, channels in (
            (HOLD, ("email", "telegram")),
            (RESET_CURSOR, ("email", "telegram")),
            (RECONCILE, ("email",)),
            (CLOSE_OPEN, ("email",)),
            (RECORD, ("email",)),
            (LIST_CLOSED, ("email",)),
            (LIST_DONE, ("email",)),
            (STALE_SENDING, ("email",)),
            (STALE_UNKNOWN, ("email",)),
        ):
            for ch in channels:
                self.assertIn(tpl.format(ch=ch) + ";", flat, (tpl[:40], ch))

    def test_join_message_passes_only_rows_mark_sending_moved(self):
        email = {
            "report_id": str(uuid.uuid4()),
            "text": "t",
            "subject": "s",
            "html": "h",
        }
        for flow, row in (
            (
                "research-email-delivery",
                {
                    "to_address": "a@example.com",
                    "from_address": "b@example.com",
                    "fallback_enabled": False,
                },
            ),
            (TG, {"chat_id": "-1001", "job_id": "jobA"}),
        ):
            refs = {"Hash Content": [email]}
            ok = {**row, "report_id": email["report_id"], "attempts": 1}
            self.assertEqual(1, len(run(flow, "Join Message", [ok], refs)["ok"]), flow)
            for bad in (
                {},
                {"success": True},
                {**ok, "attempts": 0},
                {**ok, "report_id": None},
            ):
                self.assertEqual(
                    [], run(flow, "Join Message", [bad], refs)["ok"], (flow, bad)
                )


class RunnerSandbox(unittest.TestCase):
    """The n8n 3.4.4 task runner has no URL global; node here does (2026-12-12)."""

    def test_no_code_node_uses_the_url_global(self):
        for name in FLOWS:
            for n in load(name)["nodes"]:
                with self.subTest(flow=name, node=n["name"]):
                    self.assertNotIn("new URL(", n["parameters"].get("jsCode", ""))

    def test_every_parse_url_caller_defines_it(self):
        for name in FLOWS:
            for n in load(name)["nodes"]:
                js = n["parameters"].get("jsCode", "")
                if "parseUrl(" in js:
                    with self.subTest(flow=name, node=n["name"]):
                        self.assertIn("const parseUrl", js)


class GmailLogic(unittest.TestCase):
    def test_label_queries_cover_the_four_kinds_and_no_backfill(self):
        out = run("gmail-ingestion", "Label Queries", [{}])["ok"]
        self.assertEqual(
            ["news", "devops", "business_idea", "infrastructure"],
            [o["kind"] for o in out],
        )
        for o in out:
            self.assertRegex(
                o["q"], r"^label:hy-ingest-[a-z-]+ newer_than:2d -in:spam -in:trash$"
            )
            # One approved account by reference name, never an address.
            self.assertRegex(o["account_ref"], r"^[a-z0-9-]+$")
            self.assertTrue(o["policy"])

    def test_query_is_stable_across_runs_so_a_scan_resumes(self):
        # No per-run epoch in the query or the fingerprint input: a later run
        # leases the same cursor fingerprint and resumes its pending page.
        early = run(
            "gmail-ingestion",
            "Label Queries",
            [{}],
            {"Every 15 Minutes": [{"timestamp": "2026-12-11T00:00:00Z"}]},
        )["ok"]
        late = run(
            "gmail-ingestion",
            "Label Queries",
            [{}],
            {"Every 15 Minutes": [{"timestamp": "2026-12-11T05:15:00Z"}]},
        )["ok"]
        self.assertEqual(early, late)
        lease = query("gmail-ingestion", "Lease Label")
        self.assertIn(
            "'gmail-query:v1:' || $3 || ':' || $2",
            lease,
            "the fingerprint binds the account and the exact query",
        )
        self.assertNotIn("now()", lease, "no per-run epoch")

    def test_only_listing_labels_call_gmail_with_their_stored_token(self):
        leases = [
            {
                "kind": "news",
                "scan_generation": "3",
                "action": "pending",
                "page_token": "t1",
                "q": "q1",
            },
            {
                "kind": "devops",
                "scan_generation": "4",
                "action": "list",
                "page_token": "t2",
                "q": "q2",
            },
            {
                "kind": "business_idea",
                "scan_generation": "5",
                "action": "list",
                "page_token": None,
                "q": "q3",
            },
        ]
        out = run("gmail-ingestion", "Lists To Make", leases)["ok"]
        self.assertEqual(["devops", "business_idea"], [o["kind"] for o in out])
        p = node("gmail-ingestion", "List Page")["parameters"]
        self.assertEqual(LIST_URL, p["url"])
        self.assertNotIn("labelIds", p["url"])
        self.assertNotIn("format=raw", json.dumps(load("gmail-ingestion")).lower())

    def test_check_page_keeps_ids_and_token_and_spots_a_refused_token(self):
        ids = [f"{i:016x}" for i in range(5)]
        asked = {
            "Lists To Make": [
                {"kind": "news", "scan_generation": "7", "page_token": None},
                {"kind": "devops", "scan_generation": "8", "page_token": "tok-old"},
            ]
        }
        ok = {
            "statusCode": 200,
            "body": {
                "messages": [{"id": x} for x in ids + ids[:1]],
                "nextPageToken": "tok-2",
            },
        }
        refused = {
            "statusCode": 400,
            "body": {"error": {"message": "Invalid pageToken"}},
        }
        out = run("gmail-ingestion", "Check Page", [ok, refused], asked)["ok"]
        self.assertEqual(
            {
                "kind": "news",
                "scan_generation": "7",
                "ids": ",".join(ids),
                "next_page_token": "tok-2",
                "token_refused": False,
            },
            out[0],
        )
        self.assertEqual(
            {
                "kind": "devops",
                "scan_generation": "8",
                "ids": "",
                "next_page_token": "",
                "token_refused": True,
            },
            out[1],
        )
        last = run(
            "gmail-ingestion", "Check Page", [{"statusCode": 200, "body": {}}], asked
        )["ok"]
        self.assertEqual(("", ""), (last[0]["ids"], last[0]["next_page_token"]))
        for bad, word in (
            ({"statusCode": 400, "body": {}}, "GMAIL_LIST_FAILED 400"),  # no token sent
            ({"statusCode": 503, "body": {}}, "GMAIL_LIST_FAILED 503"),
            ({}, "GMAIL_LIST_FAILED none"),
            (
                {"statusCode": 200, "body": {"messages": [{"id": "../x"}]}},
                "GMAIL_LIST_INVALID",
            ),
        ):
            self.assertIn(
                word, run("gmail-ingestion", "Check Page", [bad], asked)["error"]
            )

    def test_labels_are_interleaved_and_the_first_label_rotates(self):
        rows = [
            {"kind": "news", "message_id": f"{i:016x}", "account_ref": "a"}
            for i in range(12)
        ]
        rows += [
            {"kind": "devops", "message_id": f"{i + 100:016x}", "account_ref": "a"}
            for i in range(2)
        ]
        rows += [
            {
                "kind": "business_idea",
                "message_id": f"{i + 200:016x}",
                "account_ref": "a",
            }
            for i in range(3)
        ]
        rows += [
            {
                "kind": "infrastructure",
                "message_id": f"{i + 300:016x}",
                "account_ref": "a",
            }
            for i in range(3)
        ]
        rows.append({"kind": "devops", "message_id": f"{0:016x}", "account_ref": "a"})

        def pick(ts):
            return run(
                "gmail-ingestion",
                "Pick Messages",
                rows,
                {"Every 15 Minutes": [{"timestamp": ts}]},
            )["ok"]

        first = pick("2026-12-11T00:00:00Z")
        self.assertEqual(
            ["news", "devops", "business_idea", "infrastructure"] * 2,
            [o["kind"] for o in first[:8]],
        )
        self.assertEqual(20, len(first), "a message in two labels is taken once")
        nxt = pick("2026-12-11T00:15:00Z")
        self.assertEqual(
            ["devops", "business_idea", "infrastructure", "news"],
            [o["kind"] for o in nxt[:4]],
            "the next run starts at the next label",
        )
        self.assertIn(
            "GMAIL_LIST_INVALID",
            run(
                "gmail-ingestion",
                "Pick Messages",
                [{"kind": "news", "message_id": "../x"}],
            )["error"],
        )

    def test_take_ten_caps_the_run_and_its_time_budget(self):
        import datetime

        items = [{"message_id": f"{i:016x}", "kind": "news"} for i in range(14)]
        out = run("gmail-ingestion", "Take Ten", items)["ok"]
        self.assertEqual(6, len(out), "6 x 40 s fit before 270 s of the 300 s run")
        late = (
            datetime.datetime.now(datetime.UTC) - datetime.timedelta(seconds=200)
        ).isoformat()
        out = run(
            "gmail-ingestion",
            "Take Ten",
            items,
            {"Every 15 Minutes": [{"timestamp": late}]},
        )["ok"]
        self.assertEqual(1, len(out), "a late run claims only what still fits")
        p = preds("gmail-ingestion")
        self.assertEqual([("Load Pending", 0)], p["Pick Messages"])
        self.assertEqual([("Pick Messages", 0)], p["Take Ten"])
        self.assertEqual([("Take Ten", 0)], p["Claim Message"])

    def test_cursor_is_closed_after_every_decision_and_only_while_leased(self):
        flow = load("gmail-ingestion")
        p = preds("gmail-ingestion")
        self.assertEqual([("Lease Label", 0)], p["Lists To Make"])
        self.assertEqual([("Lease Label", 0)], p["Load Pending"])
        self.assertEqual([("Lease Label", 0)], p["Settle Pending"])
        self.assertEqual([("Settle Pending", 0)], p["Finish Label"])
        self.assertEqual([("Check Page", 0)], p["Save Page"])
        # Execution order v1 runs a node's branches one after another, top to
        # bottom on the canvas: pages are saved, then decided, then closed.
        kids = [t["node"] for t in flow["connections"]["Lease Label"]["main"][0]]
        self.assertEqual(["Lists To Make", "Load Pending", "Settle Pending"], kids)
        y = {n["name"]: n["position"][1] for n in flow["nodes"]}
        self.assertLess(y["Lists To Make"], y["Load Pending"])
        self.assertLess(y["Load Pending"], y["Settle Pending"])
        self.assertEqual("v1", flow["settings"]["executionOrder"])
        self.assertNotIn(
            "Finish Label", flow["connections"], "nothing runs after finish"
        )
        callers = {
            fn: sorted(
                n["name"]
                for n in flow["nodes"]
                if fn in n["parameters"].get("query", "")
            )
            for fn in (
                "gmail_cursor_done",
                "gmail_cursor_finish",
                "gmail_cursor_save_page",
            )
        }
        self.assertEqual(
            {
                "gmail_cursor_done": ["Settle Pending"],
                "gmail_cursor_finish": ["Finish Label", "Save Page"],
                "gmail_cursor_save_page": ["Save Page"],
            },
            callers,
        )
        for name in ("Settle Pending", "Finish Label", "Load Pending"):
            self.assertIn("lease_until > now()", query("gmail-ingestion", name), name)

    def test_normalize_plain_text_keeps_only_safe_fields(self):
        text = "See http://a.example.com https://10.0.0.1/x https://metadata.google.internal/ https://user:pw@b.example.com/ https://news.example.com/a?b=1 end"
        internal = str(int((time.time() - 7200) * 1000))
        out = normalize(
            {"statusCode": 200, "body": message(text=text, attach=2, internal=internal)}
        )
        self.assertEqual("screen", out["action"])
        self.assertEqual("owner@example.com", out["sender"])
        self.assertEqual("Weekly notes", out["title"])
        self.assertEqual("https://news.example.com/a", out["source_url"])
        self.assertEqual(2, out["attachments"])
        self.assertEqual(datetime_iso(int(internal)), out["received_at"])
        self.assertNotIn("headers", json.dumps(out))

    def test_mail_older_than_two_days_expires_without_reading_its_body(self):
        old = str(int((time.time() - 2 * 86400 - 60) * 1000))
        body = message(text="x", internal=old)
        body["payload"]["parts"][0]["body"]["data"] = "!!not base64!!"
        out = normalize({"statusCode": 200, "body": body})
        self.assertEqual(
            ("reject", "EXPIRED_OUT_OF_WINDOW"), (out["action"], out["reason"])
        )
        self.assertNotIn("text", out)

    def test_body_cleaning_removes_personal_data_and_the_signature(self):
        text = (
            "Hello team,\r\n"
            "Mail jane.doe@example.com or call +1 555-010-0199 / (555) 010-0123 / 010-5555-0100.\r\n"
            "Read https://news.example.com/post?utm_source=x&id=1#frag today.\r\n"
            "Release 2026-12-11 at 10.0.0.1\r\n"
            "-- \r\nJane Doe\r\nCEO, example.com\r\n+1 555-010-0100\r\n"
        )
        out = normalize({"statusCode": 200, "body": message(text=text)})
        self.assertEqual(
            "Hello team,\nMail [email] or call [phone] / [phone] / [phone].\n"
            "Read https://news.example.com/post today.\nRelease 2026-12-11 at 10.0.0.1",
            out["text"],
        )
        self.assertEqual("https://news.example.com/post", out["source_url"])
        html = (
            "<html><head><style>p{}</style></head><body><p>Hi <b>there</b></p>"
            '<img src="https://track.example.com/open.gif?u=1" width="1" height="1">'
            "<p>Contact ops@example.com</p></body></html>"
        )
        out = normalize({"statusCode": 200, "body": message(html=html)})
        self.assertEqual("Hi there\nContact [email]", out["text"])

    def test_attachment_parts_are_never_the_body_and_detached_text_is_held(self):
        att = {
            "mimeType": "text/plain",
            "filename": "notes.txt",
            "headers": [
                {
                    "name": "Content-Disposition",
                    "value": "attachment; filename=notes.txt",
                }
            ],
            "body": {"data": b64("ATTACHMENT TEXT")},
        }
        disp = {
            "mimeType": "text/plain",
            "headers": [{"name": "Content-Disposition", "value": "attachment"}],
            "body": {"data": b64("DISPOSITION TEXT")},
        }
        out = normalize(
            {"statusCode": 200, "body": message(text="real body", parts=[att, disp])}
        )
        self.assertEqual(
            ("screen", "real body", 2), (out["action"], out["text"], out["attachments"])
        )
        # A large body Gmail moved behind an attachmentId is not downloaded.
        detached = {
            "mimeType": "text/plain",
            "body": {"attachmentId": "ANGjdJ8", "size": 90000},
        }
        out = normalize({"statusCode": 200, "body": message(parts=[detached])})
        self.assertEqual(
            ("reject", "HELD_BODY_INSUFFICIENT"), (out["action"], out["reason"])
        )
        only_att = normalize({"statusCode": 200, "body": message(parts=[att])})
        self.assertEqual(
            ("reject", "HELD_BODY_INSUFFICIENT"),
            (only_att["action"], only_att["reason"]),
        )

    def test_base64url_decode_size_is_capped(self):
        out = normalize(
            {"statusCode": 200, "body": message(text="y" * 1_100_000, size=900)}
        )
        self.assertEqual(("reject", "too_large"), (out["action"], out["reason"]))

    def test_mail_sent_by_the_account_itself_needs_no_dmarc_header(self):
        out = normalize(
            {
                "statusCode": 200,
                "body": message(text="note", auth=None, labels=("SENT",)),
            }
        )
        self.assertEqual(
            ("screen", "owner@example.com"), (out["action"], out["sender"])
        )

    def test_normalize_html_drops_script_and_markup(self):
        html = "<html><head><title>t</title></head><body><script>alert(1)</script><p>Hello &amp; welcome</p><div>line</div></body></html>"
        out = normalize({"statusCode": 200, "body": message(html=html)})
        self.assertEqual("Hello & welcome\nline", out["text"])

    def test_normalize_failures(self):
        cases = [
            ({"statusCode": 429, "body": {}}, ("release", "gmail_429")),
            ({"statusCode": 503, "body": {}}, ("release", "gmail_503")),
            ({}, ("release", "gmail_none")),
            ({"statusCode": 404, "body": {}}, ("reject", "gmail_404")),
            (
                {"statusCode": 200, "body": message(mid="ffffffffffffffff", text="x")},
                ("reject", "gmail_id_mismatch"),
            ),
            (
                {"statusCode": 200, "body": message(text="x", size=2_000_000)},
                ("reject", "too_large"),
            ),
            (
                {"statusCode": 200, "body": message(text="x" * 40000)},
                ("reject", "body_too_large"),
            ),
            ({"statusCode": 200, "body": message(text="   ")}, ("reject", "empty")),
            (
                {"statusCode": 200, "body": message(text="x", frm="no address")},
                ("reject", "no_sender"),
            ),
            # A display name carrying the allowed address beside the real one.
            (
                {
                    "statusCode": 200,
                    "body": message(
                        text="x", frm='"<owner@example.com>" <x@evil.example>'
                    ),
                },
                ("reject", "sender_ambiguous"),
            ),
            # From is forgeable: without Gmail's DMARC pass for the same domain it is not trusted.
            (
                {"statusCode": 200, "body": message(text="x", auth=None)},
                ("reject", "sender_unauthenticated"),
            ),
            (
                {
                    "statusCode": 200,
                    "body": message(
                        text="x",
                        auth="mx.google.com; dmarc=fail header.from=example.com",
                    ),
                },
                ("reject", "sender_unauthenticated"),
            ),
            (
                {
                    "statusCode": 200,
                    "body": message(
                        text="x",
                        auth="mx.google.com; dmarc=pass header.from=evil.example",
                    ),
                },
                ("reject", "sender_unauthenticated"),
            ),
            (
                {
                    "statusCode": 200,
                    "body": message(
                        text="x",
                        auth="evil.example; dmarc=pass header.from=example.com",
                    ),
                },
                ("reject", "sender_unauthenticated"),
            ),
            # Parser differential: a pass only in a comment, or header.from of another clause.
            *(
                (
                    {"statusCode": 200, "body": message(text="x", auth=forged)},
                    ("reject", "sender_unauthenticated"),
                )
                for forged in (
                    "mx.google.com; dmarc=fail (dmarc=pass) header.from=example.com",
                    "mx.google.com; dkim=pass header.from=example.com; dmarc=fail header.from=evil.example",
                    "mx.google.com; dmarc=pass header.from=evil.example; x=1 header.from=example.com",
                    "mx.google.com; dmarc=pass header.from=example.com; dmarc=fail header.from=example.com",
                    "mx.google.com.evil.example; dmarc=pass header.from=example.com",
                )
            ),
        ]
        for response, want in cases:
            out = normalize(response)
            self.assertEqual(
                want, (out["action"], out["reason"]), response.get("statusCode")
            )
            self.assertNotIn("sender", out)

    def test_build_payload_uses_the_gmail_producer_and_stable_key(self):
        mail = normalize(
            {"statusCode": 200, "body": message(text="Body https://news.example.com/a")}
        )
        out = run(
            "gmail-ingestion",
            "Build Payload",
            [
                {"message_sha256": "a" * 64, "state": "admitted"},
                {"message_sha256": "b" * 64, "state": "rejected"},
            ],
            {"Normalize Mail": [mail]},
        )["ok"]
        self.assertEqual(1, len(out))
        p = out[0]["payload"]
        self.assertEqual(
            (
                "gmail",
                "mail",
                "gmail-label-news",
                "gmail-" + "c" * 32,
                "gmail-" + "c" * 40,
                "gmail:" + "c" * 64,
            ),
            (
                p["producer"],
                p["report_kind"],
                p["job_id"],
                p["run_id"],
                p["idempotency_key"],
                p["source_ref"],
            ),
        )
        self.assertEqual(
            [
                {
                    "item_id": "mail-1",
                    "kind": "mail",
                    "title": "Weekly notes",
                    "body": "Body https://news.example.com/a",
                    "source_url": "https://news.example.com/a",
                }
            ],
            p["items"],
        )
        self.assertNotIn("sender", json.dumps(out))
        # blog-data SPEC-0174: no identity v2, no request (the legacy key is never sent).
        bare = dict(mail, identity_sha256=None)
        res = run(
            "gmail-ingestion",
            "Build Payload",
            [{"message_sha256": "a" * 64, "state": "admitted"}],
            {"Normalize Mail": [bare]},
        )
        self.assertIn("GMAIL_IDENTITY_MISSING", res["error"])

    def test_gateway_reply_classes(self):
        rid = str(uuid.uuid4())
        cases = [
            (
                {"statusCode": 201, "body": {"persisted": True, "id": rid}},
                ("persisted", "", rid),
            ),
            (
                {"statusCode": 200, "body": {"persisted": True, "id": rid}},
                ("persisted", "duplicate", rid),
            ),
            (
                {"statusCode": 201, "body": {"persisted": False, "id": rid}},
                ("unknown", "gateway_201", ""),
            ),
            (
                {"statusCode": 409, "body": {"error": "CONFLICT"}},
                ("rejected", "gateway_409_CONFLICT", ""),
            ),
            (
                {"statusCode": 503, "body": {"error": "RESTORE_HOLD"}},
                ("released", "gateway_restore_hold", ""),
            ),
            ({"statusCode": 502, "body": {}}, ("unknown", "gateway_502", "")),
            ({"statusCode": 429, "body": {}}, ("unknown", "gateway_429", "")),
            ({}, ("unknown", "gateway_no_response", "")),
        ]
        for response, want in cases:
            out = run(
                "gmail-ingestion",
                "Classify Gateway",
                [response],
                {"Finalize Payload": [{"message_sha256": "a" * 64}]},
            )["ok"][0]
            self.assertEqual(
                want, (out["state"], out["reason"], out["ingestion_id"]), response
            )

    def test_the_submitted_source_hash_is_recorded_as_content(self):
        out = run(
            "gmail-ingestion",
            "Classify Gateway",
            [{"statusCode": 201, "body": {"persisted": True, "id": str(uuid.uuid4())}}],
            {
                "Finalize Payload": [
                    {"message_sha256": "a" * 64, "payload": {"source_sha256": "c" * 64}}
                ]
            },
        )["ok"][0]
        self.assertEqual("c" * 64, out["content_sha256"])
        self.assertIn("content_sha256", query("gmail-ingestion", "Record Result"))


REPORT = "0d9f6c1e-5a4b-4c3d-8e2f-1a2b3c4d5e6f"


class DeliveryLogic(unittest.TestCase):
    def decide(self, response):
        return run(
            "research-email-delivery",
            "Decide Send",
            [response],
            {"Claimed Deliveries": [{"report_id": REPORT}]},
        )["ok"][0]

    def test_only_a_200_for_this_report_sends_and_html_is_escaped(self):
        body = {
            "report_id": REPORT,
            "job_id": "8d0925bc571d",
            "report_date": "2026-12-09",
            "items": [
                {
                    "title": "<script>x</script> & co",
                    "source_url": "https://a.example.com/",
                },
                {"title": "plain", "source_url": "javascript:alert(1)"},
            ],
        }
        out = self.decide({"statusCode": 200, "body": body})
        self.assertEqual("send", out["action"])
        self.assertEqual("[사업 아이디어] 2026-12-09 연구 보고서 2건", out["subject"])
        self.assertIn("&lt;script&gt;x&lt;/script&gt; &amp; co", out["html"])
        self.assertNotIn("<script>", out["html"])
        self.assertNotIn("javascript:", out["html"] + out["text"])
        self.assertEqual(
            ("deferred", "recheck_503"),
            (lambda o: (o["action"], o["reason"]))(
                self.decide({"statusCode": 503, "body": {"error": "RESTORE_HOLD"}})
            ),
        )
        self.assertEqual(
            ("not_eligible", "gateway_404"),
            (lambda o: (o["action"], o["reason"]))(
                self.decide({"statusCode": 404, "body": {}})
            ),
        )
        self.assertEqual(
            "deferred",
            self.decide(
                {"statusCode": 200, "body": {**body, "report_id": str(uuid.uuid4())}}
            )["action"],
        )
        self.assertEqual(
            ("deferred", "recheck_no_response"),
            (lambda o: (o["action"], o["reason"]))(self.decide({})),
        )

    def test_list_stops_quietly_on_hold_and_refuses_bad_items(self):
        good = {
            "report_id": REPORT,
            "delivery_seq": 3,
            "job_id": "j",
            "acknowledged_at": "2026-12-09T00:00:00.000Z",
        }
        out = run(
            "research-email-delivery",
            "Plan Deliveries",
            [{"statusCode": 200, "body": {"items": [good]}}],
        )["ok"]
        self.assertEqual([good], out, "the acknowledgement time reaches the claim")
        self.assertEqual(
            [],
            run(
                "research-email-delivery",
                "Plan Deliveries",
                [{"statusCode": 503, "body": {}}],
            )["ok"],
        )
        self.assertIn(
            "DELIVERY_LIST_FAILED",
            run(
                "research-email-delivery",
                "Plan Deliveries",
                [{"statusCode": 403, "body": {}}],
            )["error"],
        )
        bad = [
            {
                "statusCode": 200,
                "body": {
                    "items": [{"report_id": "x", "delivery_seq": 1, "job_id": "j"}]
                },
            }
        ]
        self.assertIn(
            "DELIVERY_ITEM_INVALID",
            run("research-email-delivery", "Plan Deliveries", bad)["error"],
        )

    def classify(self, name, result, attempts=1, fallback=True, paired=0):
        m = {
            "report_id": REPORT,
            "attempts": attempts,
            "fallback_enabled": fallback,
            "subject": "s",
        }
        source = "Join Message" if name == "Classify Send" else "Join Fallback"
        other = {
            "report_id": str(uuid.uuid4()),
            "attempts": 1,
            "fallback_enabled": False,
        }
        refs = {source: [other, m] if paired else [m]}
        return run(
            "research-email-delivery",
            name,
            [{"json": result, "pairedItem": {"item": paired}}],
            refs,
        )["ok"][0]

    def tg_classify(self, job, result, attempts=1, paired=0):
        mine = {"report_id": REPORT, "job_id": job, "attempts": attempts}
        other_job = {
            "report_id": str(uuid.uuid4()),
            "job_id": "25674fbc0bf3",
            "attempts": 1,
        }
        same_job = {"report_id": str(uuid.uuid4()), "job_id": job, "attempts": 1}
        refs = {"Join Message": [other_job, same_job, mine] if paired else [mine]}
        cls = BOTS[job][1]
        return run(TG, cls, [{"json": result, "pairedItem": {"item": paired}}], refs)[
            "ok"
        ][0]

    def test_telegram_result_classes(self):
        job = "8d0925bc571d"
        cases = [
            ({"ok": True, "result": {"message_id": 7}}, 1, ("sent", "")),
            (
                {"error": "Bad Request: chat not found"},
                1,
                ("failed", "telegram_refused"),
            ),
            (
                {"error": "Forbidden: bot was blocked by the user"},
                1,
                ("failed", "telegram_refused"),
            ),
            (
                {"error": "Too Many Requests: retry after 5"},
                1,
                ("deferred", "telegram_429"),
            ),
            (
                # A provider wait is not an attempt failure (D-DELIVERY T03).
                {"error": "Too Many Requests: retry after 5"},
                3,
                ("deferred", "telegram_429"),
            ),
            (
                {"error": "Too Many Requests"},
                1,
                ("deferred", "telegram_429_estimated"),
            ),
            (
                {"error": "getaddrinfo ENOTFOUND api.telegram.org"},
                1,
                ("deferred", "telegram_definite"),
            ),
            ({"error": "ETIMEDOUT"}, 1, ("unknown", "telegram_unknown")),
            ({"error": "Internal Server Error"}, 1, ("unknown", "telegram_unknown")),
            ({"ok": True}, 1, ("unknown", "telegram_unknown")),
        ]
        for result, attempts, want in cases:
            o = self.tg_classify(job, result, attempts)
            self.assertEqual(want, (o["state"], o["reason"]), result)
        self.assertEqual(
            REPORT,
            self.tg_classify(job, {"ok": True, "result": {"message_id": 1}}, paired=1)[
                "report_id"
            ],
        )
        out = run(TG, "No Bot", [{"report_id": REPORT, "job_id": "other"}])["ok"][0]
        self.assertEqual(("failed", "no_bot_for_job"), (out["state"], out["reason"]))

    def test_telegram_message_fits_the_4096_limit_by_whole_lines(self):
        items = [
            {
                "title": f"제목 {i} " + "x" * 200,
                "source_url": f"https://e.example.com/{i}",
            }
            for i in range(50)
        ]
        body = {
            "report_id": REPORT,
            "job_id": "6eabd835f969",
            "report_date": "2026-12-09",
            "items": items,
        }
        out = run(
            TG,
            "Decide Send",
            [{"statusCode": 200, "body": body}],
            {"Claimed Deliveries": [{"report_id": REPORT}]},
        )["ok"][0]
        self.assertLessEqual(len(out["text"]), 4000)
        self.assertRegex(out["text"], r"\n전체 \d+건 중 \d+건 표시: \d+건 생략$")
        self.assertTrue(
            out["text"].startswith("뉴스 연구 보고서 (2026-12-09)\n\n- 제목 0 ")
        )
        body["items"] = [
            {
                "title": "<b>a_b*c</b> & [x]",
                "source_url": "https://e.example.com/?a=1&b=2",
            }
        ]
        out = run(
            TG,
            "Decide Send",
            [{"statusCode": 200, "body": body}],
            {"Claimed Deliveries": [{"report_id": REPORT}]},
        )["ok"][0]
        self.assertIn(
            "- &lt;b&gt;a_b*c&lt;/b&gt; &amp; [x]\n  https://e.example.com/?a=1&amp;b=2",
            out["text"],
        )

    def test_receipts_and_retry_after_reach_record_send(self):
        job = "6eabd835f969"
        o = self.tg_classify(job, {"ok": True, "result": {"message_id": 4711}})
        self.assertEqual(
            ("sent", "4711", ""), (o["state"], o["receipt"], o["retry_after"])
        )
        o = self.tg_classify(job, {"error": "Too Many Requests: retry after 37"})
        self.assertEqual(
            ("deferred", "", "37"), (o["state"], o["receipt"], o["retry_after"])
        )
        o = self.tg_classify(job, {"error": "Too Many Requests"})
        self.assertEqual("600", o["retry_after"])  # estimated, never sooner
        o = self.tg_classify(job, {"error": "Too Many Requests: retry after 99999999"})
        # A known long wait is kept, never cut to the 600 s estimate (v4 §4.2).
        self.assertEqual(("telegram_429", "99999999"), (o["reason"], o["retry_after"]))
        o = self.classify(
            "Classify Send",
            {"accepted": ["x"], "rejected": [], "messageId": "<a,b@mail.example>"},
        )
        self.assertEqual(("sent", "<ab@mail.example>"), (o["state"], o["receipt"]))
        o = self.classify("Classify Send", {"error": "ETIMEDOUT"})
        self.assertEqual(("unknown", ""), (o["state"], o["receipt"]))
        for flow, sql in (
            (
                "research-email-delivery",
                "'smtp:' || encode(sha256(convert_to($4, 'UTF8')), 'hex')",
            ),
            ("research-telegram-delivery", "'telegram:' || $4"),
        ):
            q = query(flow, "Record Send")
            self.assertIn(sql, q)
            self.assertIn("next_attempt_at = CASE WHEN $2 = 'deferred'", q)
            self.assertIn(
                "{{ $json.receipt || '' }},{{ $json.retry_after || '' }}",
                node(flow, "Record Send")["parameters"]["options"]["queryReplacement"],
            )

    def test_late_run_starts_no_new_delivery(self):
        import datetime

        old = (
            datetime.datetime.now(datetime.UTC) - datetime.timedelta(seconds=200)
        ).isoformat()
        for flow in ("research-email-delivery", "research-telegram-delivery"):
            out = run(
                flow,
                "Decide Send",
                [
                    {
                        "statusCode": 200,
                        "body": {
                            "report_id": REPORT,
                            "items": [],
                            "job_id": "x",
                            "report_date": "d",
                        },
                    }
                ],
                {
                    "Claimed Deliveries": [{"report_id": REPORT}],
                    "Every 10 Minutes": [{"timestamp": old}],
                },
            )["ok"][0]
            self.assertEqual(
                ("deferred", "time_budget"), (out["action"], out["reason"]), flow
            )
            q = query(flow, "Claim Delivery")
            self.assertIn("l.next_attempt_at IS NULL OR l.next_attempt_at <= now()", q)

    def test_counts_are_exact_for_cap_empty_titles_and_escape(self):
        items = [
            {"title": f"제목 {i} <b>&", "source_url": "https://a.example/x"}
            for i in range(53)
        ]
        items += [{"title": "  "}, {"source_url": "https://b.example/"}]
        body = {
            "report_id": REPORT,
            "job_id": "6eabd835f969",
            "report_date": "2026-12-09",
            "items": items,
        }
        out = self.decide({"statusCode": 200, "body": body})
        self.assertEqual("[뉴스] 2026-12-09 연구 보고서 53건", out["subject"])
        self.assertEqual(
            (55, 53, 50, 2, 3),
            (
                out["items_total"],
                out["items_valid"],
                out["items_shown"],
                out["items_excluded"],
                out["items_omitted"],
            ),
        )
        self.assertTrue(
            out["text"].endswith(
                "전체 53건 중 50건 표시: 3건 생략(상한 50), 2건 제외(제목 없음)"
            )
        )
        self.assertNotIn("<b>", out["html"])
        self.assertIn("&lt;b&gt;&amp;", out["html"])
        tg = run(
            TG,
            "Decide Send",
            [{"statusCode": 200, "body": body}],
            {"Claimed Deliveries": [{"report_id": REPORT}]},
        )["ok"][0]
        self.assertEqual(53, tg["items_valid"])
        self.assertEqual(53 - tg["items_shown"], tg["items_omitted"])
        self.assertLessEqual(len(tg["text"]), 4000)
        self.assertTrue(tg["text"].endswith("2건 제외(제목 없음)"))

    def test_plan_adds_due_ledger_rows_once(self):
        listed = {
            "report_id": REPORT,
            "delivery_seq": 30,
            "job_id": "jobA",
            "acknowledged_at": "2026-12-10T00:00:00Z",
        }
        other = str(uuid.uuid4())
        cur = {
            "last_seq": 20,
            "activated_at": "2026-12-01T00:00:00Z",
            "due_rows": [
                {"report_id": REPORT, "delivery_seq": 30, "job_id": "jobA"},
                {"report_id": other, "delivery_seq": 12, "job_id": "jobA"},
                {"report_id": "../x", "delivery_seq": 13, "job_id": "jobA"},
            ],
        }
        for flow in ("research-email-delivery", TG):
            out = run(
                flow,
                "Plan Deliveries",
                [{"statusCode": 200, "body": {"items": [listed]}}],
                {"Advance Cursor": [cur]},
            )["ok"]
            self.assertEqual([REPORT, other], [o["report_id"] for o in out], flow)
            self.assertEqual("2026-12-01T00:00:00.000Z", out[1]["acknowledged_at"])
            q = query(flow, "Record Send")
            self.assertIn("AND generation = $6::bigint", q)

    def test_send_result_classes_and_fallback_rule(self):
        sent = {"accepted": ["x"], "rejected": []}
        self.assertEqual(
            ("sent", "record"),
            (lambda o: (o["state"], o["next"]))(self.classify("Classify Send", sent)),
        )
        o = self.classify(
            "Classify Send", {"error": "connect ECONNREFUSED 10.0.0.1:587"}
        )
        self.assertEqual(
            ("deferred", "smtp_definite", "fallback"),
            (o["state"], o["reason"], o["next"]),
        )
        self.assertEqual("s", o["subject"], "the fallback branch carries the message")
        o = self.classify(
            "Classify Send", {"error": "Invalid login: 535 5.7.8"}, fallback=False
        )
        self.assertEqual(
            ("failed", "smtp_5xx", "record"), (o["state"], o["reason"], o["next"])
        )
        o = self.classify(
            "Classify Send",
            {"error": "getaddrinfo ENOTFOUND smtp"},
            attempts=3,
            fallback=False,
        )
        self.assertEqual(("failed", "record"), (o["state"], o["next"]))
        o = self.classify("Classify Send", {"error": "550 5.1.1 mailbox unavailable"})
        self.assertEqual(("failed", "record"), (o["state"], o["next"]))
        for err in ("Connection timeout", "ETIMEDOUT", "Unexpected socket close"):
            o = self.classify("Classify Send", {"error": err})
            self.assertEqual(("unknown", "record"), (o["state"], o["next"]), err)
        o = self.classify("Classify Fallback", {"error": "connect ECONNREFUSED"})
        self.assertEqual(
            ("deferred", "fallback_smtp_definite", "record"),
            (o["state"], o["reason"], o["next"]),
        )
        self.assertEqual(
            ("sent", "fallback_smtp"),
            (lambda o: (o["state"], o["reason"]))(
                self.classify("Classify Fallback", sent)
            ),
        )
        self.assertEqual(
            REPORT,
            self.classify("Classify Send", sent, paired=1)["report_id"],
            "the latest item of the source, earlier iterations ignored",
        )


def docker(*args, **kw):
    return subprocess.run(
        ["docker", *args],
        capture_output=True,
        text=True,
        timeout=kw.pop("timeout", 300),
        check=False,
        **kw,
    )


def prepared(name, flow, node_name, types):
    head = f"PREPARE {name}({','.join(types)})" if types else f"PREPARE {name}"
    return f"{head} AS {query(flow, node_name).rstrip().rstrip(';')};\n"


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class LedgerSql(unittest.TestCase):
    def test_claims_screens_and_cursor_in_postgres(self):
        name = f"rm-ledger-{secrets.token_hex(4)}"
        started = docker(
            "run",
            "-d",
            "--rm",
            "--name",
            name,
            "--network",
            "none",
            "-e",
            f"POSTGRES_PASSWORD={secrets.token_hex(12)}",
            PG_IMAGE,
        )
        self.assertEqual(0, started.returncode, started.stderr)
        try:
            wait_pg_ready(self, name)
            m1, m2 = "18c0ffee0000aaaa", "18c0ffee0000bbbb"
            h1, h2 = sha("gmail:" + m1), sha("gmail:" + m2)
            m3, m4 = "18c0ffee0000cccc", "18c0ffee0000dddd"
            # The two sender policies come from the ledger's CHECK constraint.
            closed, open_ = re.search(
                r"policy IN \('(\w+)', '(\w+)'\)",
                (DIR / "ledger.sql").read_text(encoding="utf-8"),
            ).groups()
            POLICY_ROWS = f"'infrastructure', '{open_}'), ('business_idea', '{closed}'"
            h3, h4 = sha("gmail:" + m3), sha("gmail:" + m4)
            r1, r2, r3, r4, r5, r6 = (str(uuid.uuid4()) for _ in range(6))
            g, d = "gmail-ingestion", "research-email-delivery"
            script = "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
            script += (DIR / "ledger.sql").read_text(encoding="utf-8")
            script += GENERAL_SQL.read_text(encoding="utf-8")
            script += prepared("claim", g, "Claim Message", ["text", "text", "text"])
            script += prepared("outcome", g, "Record Outcome", ["text", "text", "text"])
            script += prepared("screen", g, "Screen Sender", ["text", "text", "text"])
            script += prepared("result", g, "Record Result", ["text"] * 5)
            script += prepared("advance", d, "Advance Cursor", [])
            script += prepared(
                "claimd", d, "Claim Delivery", ["text", "text", "text", "text"]
            )
            script += prepared(
                "deferral", d, "Record Deferral", ["text", "text", "text"]
            )
            script += prepared("sending", d, "Mark Sending", ["text", "text", "text"])
            script += prepared("recsend", d, "Record Send", ["text"] * 6)
            script += prepared("tadvance", TG, "Advance Cursor", [])
            script += prepared(
                "tclaim", TG, "Claim Delivery", ["text", "text", "text", "text"]
            )
            script += prepared("tsending", TG, "Mark Sending", ["text", "text", "text"])
            script += prepared("trecsend", TG, "Record Send", ["text"] * 6)
            script += f"""
INSERT INTO research_mail.gmail_sender_allow VALUES ('{sha("owner@example.com")}');
INSERT INTO research_mail.email_channel (channel, enabled, last_seq, from_address) VALUES ('email', true, 0, 'from@example.com');
INSERT INTO research_mail.email_destination VALUES ('jobA', 'to@example.com', true);
\\echo @C1
EXECUTE claim('{m1}', 'news', 'acct-1');
\\echo @C2
EXECUTE claim('{m1}', 'news', 'acct-1');
\\echo @C3
EXECUTE outcome('{h1}', 'released', 'gmail_503');
\\echo @C4
EXECUTE claim('{m1}', 'news', 'acct-1');
\\echo @C5
EXECUTE screen('{h1}', 'owner@example.com', '0');
\\echo @C6
EXECUTE claim('{m2}', 'devops', 'acct-1');
EXECUTE screen('{h2}', 'stranger@example.com', '2');
\\echo @C6a
INSERT INTO research_mail.gmail_sender_policy SELECT k, p FROM (VALUES ({POLICY_ROWS})) v(k, p);
EXECUTE claim('{m3}', 'infrastructure', 'acct-1');
EXECUTE screen('{h3}', 'stranger@example.com', '0');
\\echo @C6b
EXECUTE claim('{m4}', 'business_idea', 'acct-1');
EXECUTE screen('{h4}', 'stranger@example.com', '0');
\\echo @C7
EXECUTE result('{h1}', 'persisted', '', '{r1}', '{"c" * 64}');
\\echo @C8
EXECUTE result('{h1}', 'unknown', 'x', '', '');
\\echo @C9
SELECT account_ref || '|' || (identity_sha256 = research_mail.gmail_identity('acct-1', '{m1}')) || '|' || content_sha256 FROM research_mail.gmail_ingest WHERE message_sha256 = '{h1}';
\\echo @D1
EXECUTE claimd('{r1}', '5', 'jobA', '2100-01-01T00:00:00Z');
\\echo @D2
EXECUTE claimd('{r2}', '6', 'jobB', '2100-01-01T00:00:00Z');
\\echo @D3
EXECUTE claimd('{r1}', '5', 'jobA', '2100-01-01T00:00:00Z');
\\echo @D4
EXECUTE deferral('{r1}', 'deferred', 'recheck_503');
\\echo @D5
EXECUTE advance;
\\echo @D6
EXECUTE claimd('{r1}', '5', 'jobA', '2100-01-01T00:00:00Z');
\\echo @D7
EXECUTE sending('{r1}', '{"c" * 64}', '1');
\\echo @D8
EXECUTE claimd('{r1}', '5', 'jobA', '2100-01-01T00:00:00Z');
\\echo @D9
EXECUTE recsend('{r1}', 'sent', '', '', '', '1');
\\echo @D10
EXECUTE advance;
\\echo @D11
EXECUTE claimd('{r3}', '7', 'jobA', '2100-01-01T00:00:00Z');
EXECUTE deferral('{r3}', 'not_eligible', 'gateway_404');
\\echo @D12
EXECUTE claimd('{r3}', '7', 'jobA', '2100-01-01T00:00:00Z');
\\echo @D13
EXECUTE claimd('{r3}', '9', 'jobA', '2100-01-01T00:00:00Z');
INSERT INTO research_mail.telegram_channel (channel, enabled, last_seq) VALUES ('telegram', true, 0);
INSERT INTO research_mail.telegram_destination VALUES ('jobA', '-1001234567890', true);
\\echo @T1
EXECUTE tclaim('{r1}', '5', 'jobA', '2100-01-01T00:00:00Z');
\\echo @T2
EXECUTE tsending('{r1}', '{"d" * 64}', '1');
\\echo @T3
EXECUTE trecsend('{r1}', 'unknown', 'telegram_unknown', '', '', '1');
\\echo @T4
EXECUTE tclaim('{r1}', '5', 'jobA', '2100-01-01T00:00:00Z');
\\echo @T5
EXECUTE tadvance;
\\echo @T6
SELECT channel || '|' || state FROM research_mail.delivery_ledger WHERE report_id = '{r1}' ORDER BY channel;
\\echo @R1
EXECUTE claimd('{r1}', '99', 'jobA', '2100-01-01T00:00:00Z');
\\echo @R2
EXECUTE tclaim('{r1}', '99', 'jobA', '2100-01-01T00:00:00Z');
\\echo @B1
EXECUTE claimd('{r4}', '10', 'jobA', '2000-01-01T00:00:00Z');
INSERT INTO research_mail.delivery_ledger (channel, report_id, delivery_seq, job_id, state, updated_at)
  VALUES ('email', '{r5}', 11, 'jobA', 'claimed', now() - interval '2 hours'),
         ('email', '{r6}', 12, 'jobA', 'claimed', now());
\\echo @S1
EXECUTE claimd('{r5}', '11', 'jobA', '2100-01-01T00:00:00Z');
\\echo @S2
EXECUTE claimd('{r6}', '12', 'jobA', '2100-01-01T00:00:00Z');
\\echo @S3
EXECUTE advance;
\\echo @END
"""
            res = docker(
                "exec",
                "-i",
                name,
                "psql",
                "-q",
                "-U",
                "postgres",
                "-v",
                "ON_ERROR_STOP=1",
                input=script,
            )
            self.assertEqual(0, res.returncode, res.stderr[-800:])
            out, key = {}, None
            for line in res.stdout.splitlines():
                if line.startswith("@"):
                    key = line[1:]
                    out[key] = []
                elif key and line.strip():
                    out[key].append(line)
            # The claim returns the DEC-19 identity v2 that Build Payload keys on.
            id1 = sha(f"gmail-identity:v2:acct-1:{m1}")
            id2 = sha(f"gmail-identity:v2:acct-1:{m2}")
            self.assertEqual([f"{h1}|news|{m1}|{id1}"], out["C1"])
            self.assertEqual([], out["C2"], "a handled message is not claimed again")
            self.assertEqual([f"{h1}|released"], out["C3"])
            self.assertEqual(
                [f"{h1}|news|{m1}|{id1}"],
                out["C4"],
                "a released message is claimed again",
            )
            self.assertEqual([f"{h1}|admitted"], out["C5"])
            self.assertEqual([f"{h2}|devops|{m2}|{id2}", f"{h2}|rejected"], out["C6"])
            # Owner option B (2026-12-12): a label with the 'authenticated'
            # policy admits any sender that passed the DMARC or own-mail check;
            # 'allowlist', or no row, keeps the address allowlist.
            self.assertEqual(f"{h3}|admitted", out["C6a"][-1])
            self.assertEqual(f"{h4}|rejected", out["C6b"][-1])
            self.assertEqual([f"{h1}|persisted"], out["C7"])
            self.assertEqual([], out["C8"])
            self.assertEqual(
                [f"acct-1|true|{'c' * 64}"],
                out["C9"],
                "claim fills account and identity, submit the content hash; the legacy key stays the row key",
            )
            self.assertEqual([f"{r1}|claimed|1"], out["D1"])
            self.assertEqual(
                [f"{r2}|not_configured|1"], out["D2"], "no default recipient"
            )
            self.assertEqual([], out["D3"])
            self.assertEqual([f"{r1}|deferred"], out["D4"])
            self.assertEqual(
                ["4"],
                seq(out["D5"]),
                "a deferred delivery holds the cursor",
            )
            self.assertEqual([f"{r1}|claimed|1"], out["D6"])
            self.assertEqual([f"{r1}|1|to@example.com|from@example.com|f|1"], out["D7"])
            self.assertEqual([], out["D8"], "sending is never claimed again")
            self.assertEqual([f"{r1}|sent"], out["D9"])
            self.assertEqual(["6"], seq(out["D10"]))
            self.assertEqual([f"{r3}|claimed|1", f"{r3}|not_eligible"], out["D11"])
            self.assertEqual([], out["D12"])
            self.assertEqual(
                [f"{r3}|claimed|1"], out["D13"], "reappears with a larger delivery_seq"
            )
            self.assertEqual(
                [f"{r1}|claimed|1"],
                out["T1"],
                "a report sent by email is still open on Telegram",
            )
            self.assertEqual([f"{r1}|1|jobA|-1001234567890|1"], out["T2"])
            self.assertEqual([f"{r1}|unknown"], out["T3"])
            self.assertEqual([], out["T4"], "unknown is never claimed again")
            self.assertEqual(["5"], seq(out["T5"]))
            self.assertEqual(
                ["email|sent", "telegram|unknown"],
                out["T6"],
                "channels are independent",
            )
            # A restore renumbers every delivery (Rev 10 B): a report already
            # sent, or left unknown, comes back with a larger delivery_seq
            # and must not be claimed or sent again.
            self.assertEqual([], out["R1"], "a sent report renumbered by a restore")
            self.assertEqual([], out["R2"], "an unknown report renumbered by a restore")
            self.assertEqual(
                [f"{r4}|backfill|1"],
                out["B1"],
                "acknowledged before activation: never sent, even after a renumbering restore",
            )
            # A run that died after claiming (blog-data question, 2026-12-09):
            # the claim holds the cursor, so the report is listed again, and a
            # claim older than an hour is taken back; a fresh one is left alone.
            self.assertEqual(
                [f"{r5}|claimed|1"], out["S1"], "a stale claim is reprocessed"
            )
            self.assertEqual(
                [], out["S2"], "a claim under an hour old is not taken twice"
            )
            self.assertEqual(
                ["8"],
                seq(out["S3"]),
                "the lowest open claim (r3 at 9, from D13) holds the cursor",
            )
        finally:
            docker("rm", "-f", name)


def seq(rows):
    """The cursor column of Advance Cursor rows (it also returns activation and due rows)."""
    return [r.split("|")[0] for r in rows]


def psql_markers(name, script):
    res = docker(
        "exec",
        "-i",
        name,
        "psql",
        "-q",
        "-U",
        "postgres",
        "-v",
        "ON_ERROR_STOP=1",
        input=script,
    )
    out, key = {}, None
    for line in res.stdout.splitlines():
        if line.startswith("@"):
            key = line[1:]
            out[key] = []
        elif key and line.strip():
            out[key].append(line)
    return res, out


def restore_template(text, ch, recorded=1, gateway_max=0):
    return (
        text.format(ch=ch)
        .replace("<RECORDED_GENERATION>", str(recorded))
        .replace("<GATEWAY_MAX_SEQ>", str(gateway_max))
    )


def wait_pg_ready(case, name, deadline=300):
    """Wait for the image's final server (TCP), and fail instead of running on.

    The entrypoint's init server listens on the socket only, so a TCP answer
    means init is over. initdb can take minutes on a saturated disk.
    """
    end = time.monotonic() + deadline
    while time.monotonic() < end:
        probe = ("exec", name, "pg_isready", "-U", "postgres", "-h", "127.0.0.1")
        if docker(*probe).returncode == 0:
            return
        time.sleep(1)
    case.fail(f"throwaway PostgreSQL {name} not ready within {deadline} s")


class PgCase(unittest.TestCase):
    def start_pg(self, prefix):
        name = f"rm-{prefix}-{secrets.token_hex(4)}"
        started = docker(
            "run",
            "-d",
            "--rm",
            "--name",
            name,
            "--network",
            "none",
            # In memory: initdb on a busy disk outlives the ready check.
            "--tmpfs",
            "/var/lib/postgresql",
            "-e",
            f"POSTGRES_PASSWORD={secrets.token_hex(12)}",
            PG_IMAGE,
        )
        self.assertEqual(0, started.returncode, started.stderr)
        self.addCleanup(docker, "rm", "-f", name)
        wait_pg_ready(self, name)
        return name

    def preamble(self):
        d = "research-email-delivery"
        script = (
            "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
        )
        script += (DIR / "ledger.sql").read_text(encoding="utf-8")
        # Mark Sending admits through the shared account budget.
        script += GENERAL_SQL.read_text(encoding="utf-8")
        script += prepared("advance", d, "Advance Cursor", [])
        script += prepared("claimd", d, "Claim Delivery", ["text"] * 4)
        script += prepared("sending", d, "Mark Sending", ["text"] * 3)
        script += prepared("recsend", d, "Record Send", ["text"] * 6)
        script += prepared("fbintent", d, "Fallback Intent", ["text"] * 2)
        script += prepared("tadvance", TG, "Advance Cursor", [])
        script += prepared("tclaim", TG, "Claim Delivery", ["text"] * 4)
        script += prepared("tsending", TG, "Mark Sending", ["text"] * 3)
        return script


ROW = "SELECT state || '|' || generation FROM research_mail.delivery_ledger WHERE channel = '{ch}' AND report_id = '{r}'"
SETUP = """
INSERT INTO research_mail.email_channel (channel, enabled, last_seq, from_address, fallback_enabled, activated_at) VALUES ('email', true, 0, 'from@example.com', true, '2026-01-01T00:00:00Z');
INSERT INTO research_mail.email_destination VALUES ('jobA', 'to@example.com', true);
INSERT INTO research_mail.telegram_channel (channel, enabled, last_seq, activated_at) VALUES ('telegram', true, 0, '2026-01-01T00:00:00Z');
INSERT INTO research_mail.telegram_destination VALUES ('jobA', '-1001234567890', true);
"""
FUTURE = "2100-01-01T00:00:00Z"


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class RestoreFenceSql(PgCase):
    """Hold, fence, drain and ledger restore on the real SQL; no provider exists here."""

    def test_hold_fence_drain_and_channel_independence(self):
        name = self.start_pg("fence")
        ra, rb, rt = (str(uuid.uuid4()) for _ in range(3))
        script = self.preamble()
        script += SETUP
        script += f"""
\\echo @A1
EXECUTE claimd('{ra}', '1', 'jobA', '{FUTURE}');
EXECUTE tclaim('{rt}', '3', 'jobA', '{FUTURE}');
\\echo @A2
UPDATE research_mail.email_channel SET enabled = false WHERE channel = 'email';
EXECUTE sending('{ra}', '{"a" * 64}', '1');
\\echo @A3
{ROW.format(ch="email", r=ra)};
\\echo @A4
EXECUTE advance;
\\echo @A5
UPDATE research_mail.email_channel SET enabled = true WHERE channel = 'email';
EXECUTE sending('{ra}', '{"a" * 64}', '1');
\\echo @B1
EXECUTE claimd('{rb}', '2', 'jobA', '{FUTURE}');
\\echo @B2
{restore_template(HOLD, "email").replace("enabled = false", "enabled = true")} RETURNING generation;
\\echo @B3
EXECUTE sending('{rb}', '{"b" * 64}', '1');
\\echo @B4
{ROW.format(ch="email", r=rb)};
\\echo @B5
EXECUTE claimd('{rb}', '2', 'jobA', '{FUTURE}');
\\echo @B6
{ROW.format(ch="email", r=rb)};
\\echo @B7
EXECUTE sending('{rb}', '{"b" * 64}', '2');
\\echo @C1
EXECUTE claimd('{ra}', '1', 'jobA', '{FUTURE}');
\\echo @C2
{restore_template(RECONCILE, "email")};
\\echo @C3
{restore_template(RECONCILE, "email")};
\\echo @C4
EXECUTE recsend('{ra}', 'sent', '', '', '', '1');
\\echo @C5
SELECT report_id::text || '|' || state || '|' || generation FROM research_mail.delivery_ledger WHERE channel = 'email' ORDER BY delivery_seq;
\\echo @D1
{ROW.format(ch="telegram", r=rt)};
\\echo @D2
EXECUTE tsending('{rt}', '{"d" * 64}', '1');
\\echo @D3
{restore_template(RECONCILE, "telegram")};
\\echo @D4
SELECT channel || '|' || enabled || '|' || generation || '|' || last_seq FROM research_mail.email_channel UNION ALL
SELECT channel || '|' || enabled || '|' || generation || '|' || last_seq FROM research_mail.telegram_channel ORDER BY 1;
\\echo @D5
EXECUTE tadvance;
\\echo @E0
DEALLOCATE ALL;
"""
        script += (DIR / "ledger.sql").read_text(encoding="utf-8")
        script += """
\\echo @E1
SELECT count(*) FROM information_schema.columns WHERE table_schema = 'research_mail' AND column_name = 'generation';
SELECT count(*) FROM pg_constraint WHERE conrelid::regclass::text LIKE 'research_mail.%' AND pg_get_constraintdef(oid) LIKE '%generation >= 1%';
ALTER TABLE research_mail.email_channel DROP COLUMN generation;
ALTER TABLE research_mail.telegram_channel DROP COLUMN generation;
ALTER TABLE research_mail.delivery_ledger DROP COLUMN generation;
"""
        script += (DIR / "ledger.sql").read_text(encoding="utf-8")
        script += """
\\echo @E2
SELECT count(*) FROM information_schema.columns WHERE table_schema = 'research_mail' AND column_name = 'generation';
SELECT count(*) FROM pg_constraint WHERE conrelid::regclass::text LIKE 'research_mail.%' AND pg_get_constraintdef(oid) LIKE '%generation >= 1%';
"""
        res, out = psql_markers(name, script)
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        # A hold set after the claim: the provider step gets no row, the row stays claimed.
        self.assertEqual([], out["A2"], "held channel: Mark Sending returns no row")
        self.assertEqual(["claimed|1"], out["A3"])
        self.assertEqual([], seq(out["A4"]), "held channel: the cursor does not move")
        self.assertEqual(1, len(out["A5"]), "released hold: the claim sends")
        # A late run of an older generation is fenced, then taken back at once.
        self.assertEqual("2", out["B2"][0])
        self.assertEqual([], out["B3"], "older generation: no provider step")
        self.assertEqual(["claimed|1"], out["B4"], "the fenced row is left as it is")
        self.assertEqual(
            1, len(out["B5"]), "an older-generation claim is released to the new one"
        )
        self.assertEqual(["claimed|2"], out["B6"])
        self.assertEqual(1, len(out["B7"]), "the new generation can send")
        # A sending row of the old generation is not claimed again and is reconciled to unknown.
        self.assertEqual([], out["C1"])
        self.assertEqual([f"{ra}|unknown"], out["C2"])
        self.assertEqual([], out["C3"], "the reconcile touches nothing the second time")
        self.assertEqual(
            [], out["C4"], "a late result cannot overwrite the reconciled state"
        )
        self.assertEqual([f"{ra}|unknown|1", f"{rb}|sending|2"], out["C5"])
        # The email hold and generation bump leave the Telegram channel as it was.
        self.assertEqual(["claimed|1"], out["D1"])
        self.assertEqual(
            1, len(out["D2"]), "telegram still sends under its own generation"
        )
        self.assertEqual([], out["D3"], "email reconcile never touches telegram")
        self.assertEqual(["email|true|2|0", "telegram|true|1|0"], out["D4"])
        self.assertEqual(
            ["3"],
            seq(out["D5"]),
            "telegram cursor moves on its own rows",
        )
        # One generation check per table; a re-run adds none (no duplicate CHECK).
        self.assertEqual(["3", "3"], out["E1"], "the re-run adds no duplicate CHECK")
        self.assertEqual(["3", "3"], out["E2"], "an older ledger gains the columns")

    def test_run_generation_held_claim_fallback_guard_and_cursor(self):
        name = self.start_pg("runfence")
        rh, rg, r5, r30, rold = (str(uuid.uuid4()) for _ in range(5))
        h = "e" * 64
        script = self.preamble()
        script += SETUP
        script += f"""
\\echo @H1
UPDATE research_mail.email_channel SET enabled = false;
EXECUTE claimd('{rh}', '1', 'jobA', '{FUTURE}');
SELECT count(*) FROM research_mail.delivery_ledger;
UPDATE research_mail.email_channel SET enabled = true;
\\echo @G1
EXECUTE claimd('{rg}', '2', 'jobA', '{FUTURE}');
\\echo @G2
UPDATE research_mail.email_channel SET generation = 2;
EXECUTE claimd('{rg}', '2', 'jobA', '{FUTURE}');
\\echo @G3
EXECUTE sending('{rg}', '{h}', '1');
\\echo @G4
EXECUTE sending('{rg}', '{h}', '2');
\\echo @F1
EXECUTE fbintent('{rg}', '1');
\\echo @F1b
{ROW.format(ch="email", r=rg)};
\\echo @F2
EXECUTE fbintent('{rg}', '2');
\\echo @F3
UPDATE research_mail.email_channel SET enabled = false;
EXECUTE fbintent('{rg}', '2');
\\echo @F3b
SELECT state || '|' || generation || '|' || reason FROM research_mail.delivery_ledger WHERE report_id = '{rg}';
\\echo @F4
UPDATE research_mail.email_channel SET enabled = true;
EXECUTE claimd('{rg}', '2', 'jobA', '{FUTURE}');
EXECUTE sending('{rg}', '{h}', '2');
UPDATE research_mail.email_channel SET generation = 3;
EXECUTE fbintent('{rg}', '2');
\\echo @F4b
SELECT state || '|' || generation || '|' || reason FROM research_mail.delivery_ledger WHERE report_id = '{rg}';
\\echo @F5
EXECUTE claimd('{rg}', '2', 'jobA', '{FUTURE}');
EXECUTE sending('{rg}', '{h}', '3');
EXECUTE fbintent('{rg}', '2');
\\echo @F5b
{ROW.format(ch="email", r=rg)};
\\echo @F6
EXECUTE recsend('{rg}', 'unknown', 'smtp_unknown', '', '', '3');
EXECUTE fbintent('{rg}', '3');
\\echo @F6b
{ROW.format(ch="email", r=rg)};
\\echo @M0
UPDATE research_mail.email_channel SET last_seq = 12;
INSERT INTO research_mail.delivery_ledger (channel, report_id, delivery_seq, job_id, state, generation) VALUES
  ('email', '{r5}', 5, 'jobA', 'claimed', 1),
  ('email', gen_random_uuid(), 20, 'jobA', 'sent', 3);
EXECUTE advance;
\\echo @M1
INSERT INTO research_mail.delivery_ledger (channel, report_id, delivery_seq, job_id, state, generation) VALUES
  ('email', '{r30}', 30, 'jobA', 'deferred', 1);
EXECUTE advance;
\\echo @M2
{restore_template(RESET_CURSOR, "email", gateway_max=25)};
{restore_template(CLOSE_OPEN, "email")};
\\echo @M3
SELECT delivery_seq || '|' || state FROM research_mail.delivery_ledger WHERE delivery_seq IN (5, 30) ORDER BY delivery_seq;
\\echo @M4
EXECUTE claimd('{r30}', '30', 'jobA', '2026-06-01T00:00:00Z');
EXECUTE claimd('{r5}', '5', 'jobA', '2026-06-01T00:00:00Z');
\\echo @M5
{restore_template(LIST_CLOSED, "email")};
\\echo @M6
EXECUTE advance;
\\echo @M7
INSERT INTO research_mail.delivery_ledger (channel, report_id, delivery_seq, job_id, state, generation)
  VALUES ('email', gen_random_uuid(), 27, 'jobA', 'sent', 3);
EXECUTE advance;
\\echo @N1
INSERT INTO research_mail.delivery_ledger (channel, report_id, delivery_seq, job_id, state, generation, attempts, intent_at) VALUES
  ('email', '{rold}', 40, 'jobA', 'sending', 3, 1, now() - interval '10 minutes'),
  ('email', gen_random_uuid(), 41, 'jobA', 'sending', 3, 1, now());
{restore_template(STALE_SENDING, "email")};
\\echo @N2
{restore_template(STALE_UNKNOWN, "email")};
\\echo @N3
SELECT delivery_seq || '|' || state FROM research_mail.delivery_ledger WHERE delivery_seq IN (40, 41) ORDER BY delivery_seq;
"""
        res, out = psql_markers(name, script)
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual(
            1, len(out["N1"]), "only the sending row older than the timeout"
        )
        self.assertTrue(out["N1"][0].startswith(f"email|{rold}|40|"), out["N1"])
        self.assertEqual([f"email|{rold}|unknown"], out["N2"])
        self.assertEqual(["40|unknown", "41|sending"], out["N3"])
        self.assertEqual(["0"], out["H1"], "a held channel claims nothing")
        self.assertEqual([f"{rg}|claimed|1"], out["G1"])
        self.assertEqual(
            [f"{rg}|claimed|2"], out["G2"], "another run re-claims under generation 2"
        )
        self.assertEqual(
            [], out["G3"], "the older run never passes, though the row is now current"
        )
        self.assertEqual(1, len(out["G4"]), "the run of the current generation does")
        self.assertEqual(
            [], out["F1"], "fallback guard: a run of another generation gets no row"
        )
        self.assertEqual(["sending|2"], out["F1b"], "and the row is left as it is")
        self.assertEqual([f"{rg}|to@example.com|from@example.com"], out["F2"])
        self.assertEqual([], out["F3"], "fallback guard: held channel")
        self.assertEqual(
            ["deferred|2|fallback_held"],
            out["F3b"],
            "a held fallback is deferred, not stranded in sending",
        )
        self.assertEqual(2, len(out["F4"]), "deferred is re-claimable, then sends")
        self.assertEqual(f"{rg}|claimed|2", out["F4"][0])
        self.assertEqual(
            ["deferred|2|fallback_held"], out["F4b"], "the channel moved on"
        )
        self.assertEqual(2, len(out["F5"]), "re-claimed under 3, then marked sending")
        self.assertEqual(f"{rg}|claimed|3", out["F5"][0])
        self.assertEqual(
            ["sending|3"], out["F5b"], "an older run never touches a newer row"
        )
        self.assertEqual(
            [f"{rg}|unknown"], out["F6"], "a row that is not sending gets none"
        )
        self.assertEqual(["unknown|3"], out["F6b"])
        self.assertEqual(
            ["20"], seq(out["M0"]), "an open row behind the cursor holds nothing"
        )
        self.assertEqual(
            ["29"], seq(out["M1"]), "an open row ahead of the cursor still holds it"
        )
        self.assertEqual(
            sorted([f"{r5}|not_eligible", f"{r30}|not_eligible"]),
            sorted(out["M2"]),
            "after the cursor reset, the close statement shuts every old-generation open row",
        )
        self.assertEqual(["5|not_eligible", "30|not_eligible"], out["M3"])
        self.assertEqual(
            [],
            out["M4"],
            "closed reports were acknowledged before the reset: backfill, never re-claimed",
        )
        self.assertEqual(
            [f"{r5}|5|jobA", f"{r30}|30|jobA"], out["M5"], "manual-send candidates"
        )
        # Rows numbered by an older generation (a restored Gateway numbers below
        # them) never move the cursor; a row of the current generation does.
        self.assertEqual(
            ["25"], seq(out["M6"]), "an old-generation row at 30 cannot jump the cursor"
        )
        self.assertEqual(["27"], seq(out["M7"]), "a current-generation row moves it")

    def test_ledger_restore_with_lost_rows_is_backfill_not_resend(self):
        name = self.start_pg("lost")
        r1, r2, r3 = (str(uuid.uuid4()) for _ in range(3))
        ack = "2026-06-01T00:00:00Z"
        script = self.preamble()
        script += SETUP
        script += f"""
UPDATE research_mail.email_channel SET last_seq = 10;
\\echo @L00
{restore_template(RECORD, "email")};
\\echo @Lx
EXECUTE claimd('{r1}', '11', 'jobA', '{ack}');
EXECUTE sending('{r1}', '{"a" * 64}', '1');
EXECUTE recsend('{r1}', 'sent', '', '', '', '1');
EXECUTE claimd('{r2}', '12', 'jobA', '{ack}');
EXECUTE sending('{r2}', '{"b" * 64}', '1');
EXECUTE recsend('{r2}', 'sent', '', '', '', '1');
\\echo @L0
SELECT count(*) FROM research_mail.delivery_ledger WHERE state = 'sent';
\\echo @L01
{restore_template(LIST_DONE, "email")};
DELETE FROM research_mail.delivery_ledger;
\\echo @L1
EXECUTE claimd('{r1}', '11', 'jobA', '{ack}');
DELETE FROM research_mail.delivery_ledger;
\\echo @L2
{restore_template(HOLD, "email", recorded=1)};
{restore_template(RESET_CURSOR, "email", gateway_max=12)};
EXECUTE claimd('{r1}', '11', 'jobA', '{ack}');
\\echo @L3
UPDATE research_mail.email_channel SET enabled = true;
EXECUTE claimd('{r1}', '11', 'jobA', '{ack}');
EXECUTE claimd('{r2}', '12', 'jobA', '{ack}');
\\echo @L4
EXECUTE sending('{r1}', '{"a" * 64}', '2');
\\echo @L5
EXECUTE claimd('{r3}', '13', 'jobA', '{FUTURE}');
\\echo @L6
SELECT count(*) FROM research_mail.delivery_ledger WHERE state IN ('sending', 'sent');
SELECT last_seq FROM research_mail.email_channel;
"""
        res, out = psql_markers(name, script)
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual(1, len(out["L00"]))
        self.assertTrue(out["L00"][0].startswith("email|10|1|"), out["L00"])
        self.assertEqual(["2"], out["L0"])
        self.assertEqual([f"{r1}|11", f"{r2}|12"], out["L01"])
        self.assertEqual(
            [f"{r1}|claimed|1"],
            out["L1"],
            "control: without the restore statements a lost row is sent again",
        )
        self.assertEqual([], out["L2"], "held after the restore: nothing is claimed")
        self.assertEqual(
            [f"{r1}|backfill|2", f"{r2}|backfill|2"],
            out["L3"],
            "reports acknowledged before the restore are backfill",
        )
        self.assertEqual([], out["L4"], "a backfill row never reaches a provider")
        self.assertEqual(
            [f"{r3}|claimed|2"], out["L5"], "a report acknowledged later is sent"
        )
        self.assertEqual(["0", "12"], out["L6"])


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class DueAndReceiptSql(PgCase):
    """D-DELIVERY T03: a provider wait is persisted and honoured, receipts are
    bounded references, and arrival stays separate from acceptance."""

    def test_retry_after_due_receipt_and_arrival_are_separate(self):
        name = self.start_pg("due")
        r1, r2, r3 = (str(uuid.uuid4()) for _ in range(3))
        script = self.preamble()
        script += prepared("trecsend", TG, "Record Send", ["text"] * 6)
        script += SETUP
        script += f"""
EXECUTE tclaim('{r1}', '1', 'jobA', '{FUTURE}');
EXECUTE tsending('{r1}', '{"a" * 64}', '1');
EXECUTE trecsend('{r1}', 'deferred', 'telegram_429', '', '3600', '1');
\\echo @D1
SELECT state || '|' || (next_attempt_at > now() + interval '59 minutes') FROM research_mail.delivery_ledger WHERE channel = 'telegram' AND report_id = '{r1}';
\\echo @D2
EXECUTE tclaim('{r1}', '1', 'jobA', '{FUTURE}');
\\echo @D3
UPDATE research_mail.delivery_ledger SET next_attempt_at = now() - interval '1 second' WHERE report_id = '{r1}';
EXECUTE tclaim('{r1}', '1', 'jobA', '{FUTURE}');
\\echo @D4
SELECT (next_attempt_at IS NULL)::text FROM research_mail.delivery_ledger WHERE channel = 'telegram' AND report_id = '{r1}';
\\echo @Z
EXECUTE claimd('{r2}', '2', 'jobA', '{FUTURE}');
EXECUTE sending('{r2}', '{"b" * 64}', '1');
EXECUTE recsend('{r2}', 'sent', '', '<id@mail.example>', '', '1');
EXECUTE tclaim('{r3}', '3', 'jobA', '{FUTURE}');
EXECUTE tsending('{r3}', '{"c" * 64}', '1');
EXECUTE trecsend('{r3}', 'sent', '', '4711', '', '1');
\\echo @R
SELECT channel || '|' || provider_receipt_ref || '|' || (sent_at IS NOT NULL) || '|' || (delivery_confirmed_at IS NULL) FROM research_mail.delivery_ledger WHERE report_id IN ('{r2}', '{r3}') ORDER BY channel;
\\echo @X
SELECT encode(sha256(convert_to('<id@mail.example>', 'UTF8')), 'hex');
"""
        res, out = psql_markers(name, script)
        self.assertEqual(0, res.returncode, res.stderr)
        self.assertEqual(
            ["deferred|true"], out["D1"], "a 429 waits at least retry_after"
        )
        self.assertEqual([], out.get("D2", []), "not claimed again before it is due")
        self.assertEqual([f"{r1}|claimed|1"], out["D3"], "claimed once due")
        self.assertEqual(["true"], out["D4"], "the claim clears the wait")
        digest = out["X"][0]
        self.assertEqual(
            [f"email|smtp:{digest}|true|true", "telegram|telegram:4711|true|true"],
            out["R"],
            "acceptance receipts are recorded; arrival is not inferred",
        )
        bad = docker(
            "exec",
            "-i",
            name,
            "psql",
            "-q",
            "-U",
            "postgres",
            "-v",
            "ON_ERROR_STOP=1",
            input=f"UPDATE research_mail.delivery_ledger SET provider_receipt_ref = 'smtp:<id@mail.example>' WHERE report_id = '{r2}';",
        )
        self.assertNotEqual(
            0, bad.returncode, "a raw messageId never fits the receipt column"
        )


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class CursorAndGenerationSql(PgCase):
    """v4 §4.2: waiting rows never hide newer reports, and a late answer of an
    older-generation run never lands on a newer run's row."""

    def test_future_retry_releases_the_cursor_and_returns_when_due(self):
        name = self.start_pg("cursor")
        rows = [str(uuid.uuid4()) for _ in range(10)]
        late = str(uuid.uuid4())
        script = self.preamble()
        script += SETUP
        for i, r in enumerate(rows, start=1):
            script += f"EXECUTE claimd('{r}', '{i}', 'jobA', '{FUTURE}');\n"
            script += f"EXECUTE sending('{r}', '{'a' * 64}', '1');\n"
            script += f"EXECUTE recsend('{r}', 'deferred', 'smtp_definite', '', '3600', '1');\n"
        script += "\\echo @C1\nEXECUTE advance;\n"
        script += f"UPDATE research_mail.delivery_ledger SET next_attempt_at = now() - interval '1 second' WHERE report_id = '{rows[0]}';\n"
        script += "\\echo @C2\nEXECUTE advance;\n"
        script += f"EXECUTE claimd('{late}', '11', 'jobA', '{FUTURE}');\n"
        script += f"EXECUTE sending('{late}', '{'b' * 64}', '1');\n"
        script += (
            "UPDATE research_mail.email_channel SET generation = generation + 1;\n"
        )
        script += f"UPDATE research_mail.delivery_ledger SET generation = 2 WHERE report_id = '{late}';\n"
        script += (
            f"\\echo @G1\nEXECUTE recsend('{late}', 'sent', '', '<x@y>', '', '1');\n"
        )
        script += f"\\echo @G2\nSELECT state FROM research_mail.delivery_ledger WHERE report_id = '{late}';\n"
        res, out = psql_markers(name, script)
        self.assertEqual(0, res.returncode, res.stderr)
        c1 = out["C1"][0]
        self.assertTrue(c1.startswith("10|") and c1.endswith("|[]"), c1)
        self.assertIn(
            rows[0], out["C2"][0], "a retry that is due comes back from the ledger"
        )
        self.assertEqual(
            [], out["G1"], "an older generation's late answer is not recorded"
        )
        self.assertEqual(["sending"], out["G2"])


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class GmailCandidateSql(PgCase):
    """v18 G-GMAIL T02, v20 Part B: handled mail never hides a new message."""

    def test_new_mail_behind_ten_handled_messages_is_found(self):
        name = self.start_pg("gmail")
        g = "gmail-ingestion"
        handled = [f"{i:016x}" for i in range(10)]
        new, released, stale = "a" * 16, "b" * 16, "c" * 16
        page = [*handled, new, released, stale]
        script = (
            "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
        )
        script += (DIR / "ledger.sql").read_text(encoding="utf-8")
        script += prepared("lease", g, "Lease Label", ["text"] * 4)
        script += prepared("save", g, "Save Page", ["text"] * 5)
        script += prepared("pending", g, "Load Pending", ["text"] * 3)
        script += prepared("claimm", g, "Claim Message", ["text"] * 3)
        for m in handled:
            script += f"EXECUTE claimm('{m}', 'news', 'acct-1');\n"
        script += "UPDATE research_mail.gmail_ingest SET state = 'persisted';\n"
        script += f"EXECUTE claimm('{released}', 'devops', 'acct-1');\n"
        script += f"UPDATE research_mail.gmail_ingest SET state = 'released' WHERE message_sha256 = encode(sha256(convert_to('gmail:{released}', 'UTF8')), 'hex');\n"
        script += f"EXECUTE claimm('{stale}', 'devops', 'acct-1');\n"
        script += f"UPDATE research_mail.gmail_ingest SET updated_at = now() - interval '2 hours' WHERE message_sha256 = encode(sha256(convert_to('gmail:{stale}', 'UTF8')), 'hex');\n"
        script += "EXECUTE lease('news', 'q', 'acct-1', 'p');\n"
        script += f"EXECUTE save('news', '1', '{','.join(page)}', '', 'false');\n"
        script += "\\echo @U\nEXECUTE pending('news', '1', 'acct-1');\n"
        res, out = psql_markers(name, script)
        self.assertEqual(0, res.returncode, res.stderr)
        self.assertEqual(
            [f"news|{new}|acct-1", f"news|{released}|acct-1", f"news|{stale}|acct-1"],
            out["U"],
            "only what Claim Message could take survives",
        )


def prepares():
    d = "research-email-delivery"
    return (
        prepared("claimd", d, "Claim Delivery", ["text"] * 4)
        + prepared("sending", d, "Mark Sending", ["text"] * 3)
        + prepared("recsend", d, "Record Send", ["text"] * 6)
        + prepared("deferral", d, "Record Deferral", ["text"] * 3)
        + prepared("fbintent", d, "Fallback Intent", ["text"] * 2)
        + prepared("tclaim", TG, "Claim Delivery", ["text"] * 4)
        + prepared("tsending", TG, "Mark Sending", ["text"] * 3)
    )


def run_one(ch, r):
    """One run as the flow does it: claim, then Mark Sending with the claimed
    generation only when the claim answered. {t0} is the shared start epoch."""
    claim, send = ("claimd", "sending") if ch == "email" else ("tclaim", "tsending")
    return (
        "SELECT pg_sleep(GREATEST(0, {t0} - extract(epoch FROM clock_timestamp())));\n"
        f"EXECUTE {claim}('{r}', '7', 'jobA', '{FUTURE}') \\gset c_\n"
        "\\if :{{?c_generation}}\n\\echo CLAIMED\n"
        f"EXECUTE {send}('{r}', '{'f' * 64}', :'c_generation') \\gset s_\n"
        "\\if :{{?s_report_id}}\n\\echo SENT\n\\endif\n\\endif\n"
    )


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class ConcurrentRunsSql(PgCase):
    def setUp(self):
        self.pg = self.start_pg("conc")
        res, _ = psql_markers(self.pg, self.preamble() + SETUP)
        self.assertEqual(0, res.returncode, res.stderr[-800:])

    def sql(self, body):
        head = "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
        res, out = psql_markers(self.pg, head + prepares() + body)
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        return out

    def parallel(self, bodies, lead=3):
        t0 = time.time() + lead
        head = "\\pset tuples_only on\n\\pset format unaligned\n" + prepares()
        procs = []
        for b in bodies:
            p = subprocess.Popen(
                ["docker", "exec", "-i", self.pg, "psql", "-q", "-U", "postgres"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            p.stdin.write(head + b.format(t0=t0))
            p.stdin.close()
            procs.append(p)
        outs = [p.stdout.read() for p in procs]
        for p in procs:
            err = p.stderr.read()
            self.assertEqual(0, p.wait(120), err[-800:])
            # A run that loses the claim gets no row (psql notes "no rows
            # returned for \\gset"); any SQL error fails the case.
            self.assertNotIn("ERROR:", err, err[-800:])
        return outs

    @staticmethod
    def count(outs, word):
        return sum(o.split().count(word) for o in outs)

    def test_overlapping_runs_send_once_per_channel(self):
        r1, r2, rs, ru, rd = (str(uuid.uuid4()) for _ in range(5))
        outs = self.parallel([run_one("email", r1)] * 12)
        self.assertEqual(1, self.count(outs, "CLAIMED"))
        self.assertEqual(1, self.count(outs, "SENT"))
        self.sql(f"EXECUTE recsend('{r1}', 'sent', '', '', '', '1');")
        outs = self.parallel([run_one("email", r1)] * 12)
        self.assertEqual(0, self.count(outs, "CLAIMED"))
        outs = self.parallel([run_one("email", r2)] * 6 + [run_one("telegram", r2)] * 6)
        self.assertEqual(1, self.count(outs[:6], "SENT"))
        self.assertEqual(1, self.count(outs[6:], "SENT"))
        self.sql(
            "INSERT INTO research_mail.delivery_ledger (channel, report_id, delivery_seq, job_id, state, generation, updated_at, intent_at) VALUES "
            f"('email', '{rs}', 7, 'jobA', 'claimed', 1, now() - interval '2 hours', NULL), "
            f"('email', '{ru}', 7, 'jobA', 'sending', 1, now() - interval '10 minutes', now() - interval '10 minutes');"
        )
        outs = self.parallel([run_one("email", rs)] * 12)
        self.assertEqual(1, self.count(outs, "CLAIMED"))
        self.assertEqual(1, self.count(outs, "SENT"))
        out = self.sql(f"\\echo @U\n{STALE_UNKNOWN};")
        self.assertEqual([f"email|{ru}|unknown"], out["U"])
        outs = self.parallel([run_one("email", ru)] * 12)
        self.assertEqual(0, self.count(outs, "CLAIMED"))
        out = self.sql(
            f"EXECUTE claimd('{rd}', '7', 'jobA', '{FUTURE}');\n"
            f"\\echo @D\nEXECUTE deferral('{rd}', 'deferred', 'recheck_503');"
        )
        self.assertEqual([f"{rd}|deferred"], out["D"])
        outs = self.parallel([run_one("email", rd)] * 12)
        self.assertEqual(1, self.count(outs, "SENT"))

    def hold_race(self, prep, fenced, hold_sql):
        """Locker holds the ledger row t0..t0+3, the fenced statement starts at
        t0+1 and waits on it, the hold starts at t0+2. Returns whether the
        fenced statement answered and the AT of fence and hold and the locker's
        REL, printed just before its COMMIT releases the row."""
        r = str(uuid.uuid4())
        self.sql(prep.format(r=r))
        locker = (
            "SELECT pg_sleep(GREATEST(0, {t0} - extract(epoch FROM clock_timestamp())));\n"
            "BEGIN;\n"
            f"SELECT 1 FROM research_mail.delivery_ledger WHERE report_id = '{r}' FOR UPDATE;\n"
            "SELECT pg_sleep(3);\n"
            "SELECT 'REL ' || extract(epoch FROM clock_timestamp());\nCOMMIT;\n"
        )
        fence = (
            "SELECT pg_sleep(GREATEST(0, {t0} + 1 - extract(epoch FROM clock_timestamp())));\n"
            + fenced.format(r=r)
            + " \\gset s_\n\\if :{{?s_report_id}}\n\\echo ANSWERED\n\\endif\n"
            "SELECT 'AT ' || extract(epoch FROM clock_timestamp());\n"
        )
        hold = (
            "SELECT pg_sleep(GREATEST(0, {t0} + 2 - extract(epoch FROM clock_timestamp())));\n"
            + hold_sql.replace("{", "{{").replace("}", "}}")
            + ";\nSELECT 'AT ' || extract(epoch FROM clock_timestamp());\n"
        )
        l_out, f_out, h_out = self.parallel([locker, fence, hold])

        def at(o, tag="AT "):
            return float(o.split(tag)[1].split()[0])

        return "ANSWERED" in f_out, at(f_out), at(h_out), at(l_out, "REL ")

    def test_a_hold_is_never_passed_by_a_statement_waiting_on_the_row(self):
        claim = "EXECUTE claimd('{r}', '7', 'jobA', '" + FUTURE + "');"
        email_hold = restore_template(HOLD, "email")
        cases = [
            (
                "hold",
                claim,
                "EXECUTE sending('{r}', '" + "a" * 64 + "', '1')",
                email_hold,
            ),
            (
                "hold",
                "EXECUTE tclaim('{r}', '7', 'jobA', '" + FUTURE + "');",
                "EXECUTE tsending('{r}', '" + "b" * 64 + "', '1')",
                restore_template(HOLD, "telegram"),
            ),
            (
                "hold",
                claim + " EXECUTE sending('{r}', '" + "c" * 64 + "', '1');",
                "EXECUTE fbintent('{r}', '1')",
                email_hold,
            ),
            (
                "destination off",
                claim,
                "EXECUTE sending('{r}', '" + "e" * 64 + "', '1')",
                "UPDATE research_mail.email_destination SET enabled = false WHERE job_id = 'jobA'",
            ),
        ]
        for kind, prep, fenced, hold_sql in cases:
            with self.subTest(kind=kind, fenced=fenced.split("(")[0]):
                self.sql(
                    "UPDATE research_mail.email_channel SET enabled = true, generation = 1;"
                    "UPDATE research_mail.telegram_channel SET enabled = true, generation = 1;"
                    "UPDATE research_mail.email_destination SET enabled = true;"
                )
                answered, fence_at, hold_at, rel = self.hold_race(
                    prep, fenced, hold_sql
                )
                # The race happened: the fenced statement waited for the locker.
                self.assertTrue(answered, "the fenced statement did not answer")
                self.assertGreaterEqual(
                    fence_at, rel, "the fenced statement did not wait"
                )
                # The hold did not commit while that statement was waiting.
                self.assertGreaterEqual(
                    hold_at, rel, "the hold committed under a waiting statement"
                )

    def test_fallback_switched_off_makes_no_fallback_call(self):
        r = str(uuid.uuid4())
        out = self.sql(
            f"EXECUTE claimd('{r}', '7', 'jobA', '{FUTURE}');\n"
            f"EXECUTE sending('{r}', '{'f' * 64}', '1');\n"
            "UPDATE research_mail.email_channel SET fallback_enabled = false;\n"
            f"\\echo @F\nEXECUTE fbintent('{r}', '1');\n"
            "\\echo @S\nSELECT state || '|' || reason FROM research_mail.delivery_ledger "
            f"WHERE channel = 'email' AND report_id = '{r}';"
        )
        self.assertEqual([], out["F"])
        self.assertEqual(["deferred|fallback_held"], out["S"])

    def test_a_hold_during_the_provider_call_ends_the_row_and_sends_nothing_more(self):
        r = str(uuid.uuid4())
        out = self.sql(
            f"EXECUTE claimd('{r}', '7', 'jobA', '{FUTURE}');\n"
            f"EXECUTE sending('{r}', '{'d' * 64}', '1');\n"
            f"{restore_template(HOLD, 'email')};\n"
            f"\\echo @R\nEXECUTE recsend('{r}', 'sent', '', '', '', '1');\n"
            "UPDATE research_mail.email_channel SET enabled = true;"
        )
        outs = self.parallel([run_one("email", r)] * 12)
        self.assertEqual([f"{r}|sent"], out["R"])
        self.assertEqual(0, self.count(outs, "CLAIMED"))


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class GatewayContract(unittest.TestCase):
    def test_payload_is_accepted_by_the_gateway_as_producer_gmail(self):
        if docker("image", "inspect", GATEWAY_IMAGE).returncode != 0:
            self.skipTest("blog-data Gateway verify image not built on this host")
        mail = normalize(
            {"statusCode": 200, "body": message(text="Body https://news.example.com/a")}
        )
        payload = run(
            "gmail-ingestion",
            "Build Payload",
            [{"message_sha256": "a" * 64, "state": "admitted"}],
            {"Normalize Mail": [mail]},
        )["ok"][0]["payload"]
        payload["source_sha256"] = sha(payload["source_text"])
        token = secrets.token_hex(24)
        config = {
            "schema_version": "1.0",
            "data_dir": "/data",
            "host": "127.0.0.1",
            "port": 8787,
            "credentials": [
                {"producer": "gmail", "token_sha256": sha(token), "scopes": ["ingest"]}
            ],
        }
        name = f"rm-gateway-{secrets.token_hex(4)}"
        boot = "while [ ! -f /run/config.json ]; do sleep 0.2; done; exec node scripts/ops/ingestion-gateway.mjs serve --config /run/config.json"
        started = docker(
            "run",
            "-d",
            "--rm",
            "--name",
            name,
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--tmpfs",
            "/data:uid=10001,gid=10001,mode=0700",
            "--tmpfs",
            "/run:uid=10001,gid=10001,mode=0700",
            "--tmpfs",
            "/tmp",
            "--entrypoint",
            "sh",
            GATEWAY_IMAGE,
            "-c",
            boot,
        )
        self.assertEqual(0, started.returncode, started.stderr)
        try:
            docker(
                "exec",
                "-i",
                name,
                "sh",
                "-c",
                "umask 077; cat > /run/config.tmp && mv /run/config.tmp /run/config.json",
                input=json.dumps(config),
            )
            probe = (
                "const [t,b]=[process.argv[1],process.argv[2]];const go=()=>fetch('http://127.0.0.1:8787/v1/ingestions',"
                "{method:'POST',headers:{Authorization:'Bearer '+t,'Content-Type':'application/json'},body:b}).then(async r=>[r.status,await r.json()]);"
                "(async()=>{for(let i=0;i<50;i++){try{const a=await go();const c=await go();console.log(JSON.stringify([a,c]));return}catch{await new Promise(r=>setTimeout(r,200))}}process.exit(2)})()"
            )
            res = docker("exec", name, "node", "-e", probe, token, json.dumps(payload))
            self.assertEqual(
                0,
                res.returncode,
                res.stderr[-500:] + docker("logs", name).stderr[-500:],
            )
            (s1, b1), (s2, b2) = json.loads(res.stdout.strip().splitlines()[-1])
            self.assertEqual((201, True), (s1, b1.get("persisted")), b1)
            self.assertEqual(
                (200, True, b1["id"]), (s2, b2.get("duplicate"), b2.get("id")), b2
            )
        finally:
            docker("rm", "-f", name)


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class IsolatedImport(unittest.TestCase):
    def test_both_flows_import_inactive_into_n8n_3_4_4(self):
        script = (
            "set -e; for f in "
            + " ".join(FLOWS)
            + "; do n8n import:workflow --input=/in/$f.json >/dev/null 2>&1; done; "
            "n8n export:workflow --all --output=/tmp/x.json >/dev/null 2>&1; "
            "node -e \"const w=require('/tmp/x.json');process.stdout.write(JSON.stringify(w.map(f=>[f.id,f.active,f.nodes.length])))\""
        )
        res = docker(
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
            timeout=600,
        )
        self.assertEqual(0, res.returncode, res.stderr[-500:])
        got = {i: (a, n) for i, a, n in json.loads(res.stdout.strip().splitlines()[-1])}
        self.assertEqual(
            {load(f)["id"]: (False, len(load(f)["nodes"])) for f in FLOWS}, got
        )


if __name__ == "__main__":
    unittest.main()
