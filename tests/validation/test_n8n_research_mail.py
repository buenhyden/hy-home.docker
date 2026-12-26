"""D-N8N research mail: Gmail label ingestion.

Static safety contract, the Code-node logic run in node with fixtures, and,
with HYHOME_INTEGRATION=1, the ledger SQL in a throwaway PostgreSQL, the
ingest payload against the blog-data Gateway verify image and an isolated
import into n8n 3.5.6. Nothing here reaches Gmail or HOME.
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
FLOWS = ["gmail-ingestion"]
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
# The pinned Gateway (blog-data tag ingestion-gateway-a7be17e694), built locally.
GATEWAY_IMAGE = "hy-home/blog-ingestion:a7be17e69437fafd573e5a4d56040fc2b03dd3a7"
INTEGRATION = os.environ.get("HYHOME_INTEGRATION") == "1"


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
            json.dumps(
                {
                    "Every 15 Minutes": [{"timestamp": NOW_ISO()}],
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
            generated = sorted(p.name for p in Path(out).glob("*.json"))
            self.assertEqual(["gmail-ingestion.json"], generated)
            self.assertEqual(
                (DIR / "gmail-ingestion.json").read_bytes(),
                (Path(out) / "gmail-ingestion.json").read_bytes(),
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
            r1 = str(uuid.uuid4())
            g = "gmail-ingestion"
            script = "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
            script += (DIR / "ledger.sql").read_text(encoding="utf-8")
            script += prepared("claim", g, "Claim Message", ["text", "text", "text"])
            script += prepared("outcome", g, "Record Outcome", ["text", "text", "text"])
            script += prepared("screen", g, "Screen Sender", ["text", "text", "text"])
            script += prepared("result", g, "Record Result", ["text"] * 5)
            script += f"""
INSERT INTO research_mail.gmail_sender_allow VALUES ('{sha("owner@example.com")}');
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
\\echo @END
"""
            res, out = psql_markers(name, script)
            self.assertEqual(0, res.returncode, res.stderr[-800:])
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
        finally:
            docker("rm", "-f", name)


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
    def test_gmail_flow_imports_inactive_into_n8n(self):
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
