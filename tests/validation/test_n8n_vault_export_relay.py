"""The vault export relay and the shared error alert.

Static contract and the Code-node logic run in node with synthetic data. The ledger
functions of the relay are tested with the drive-briefing ledger. Nothing here
reaches Google, the Gateway, Telegram or a database.
"""

import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKLOADS = ROOT / "infra/07-workflow/n8n/workloads"
RELAY, ALERT = "vault-export-relay", "error-alert"
GENERATORS = {RELAY: "generate_flows.py", ALERT: "generate_flow.py"}
START = "2026-12-25T00:05:00.000+09:00"
DOC = "synthetic-document-0001"
# One Code node with the few parts of n8n that these nodes use.
RUNNER = r"""
const [code, x] = [process.argv[1], JSON.parse(require('fs').readFileSync(0, 'utf8'))];
const wrap = (a) => (a ?? []).map((i) => (Object.hasOwn(i, 'json') || Object.hasOwn(i, 'binary') ? i : { json: i }));
const api = (a) => ({ all: () => wrap(a), first: () => wrap(a)[0], last: () => wrap(a).at(-1) });
if (x.now) { const at = Date.parse(x.now); Date.now = () => at; }
const before = structuredClone(x.state);
const helpers = { getBinaryDataBuffer: async (i, name) => Buffer.from(wrap(x.items)[i].binary[name].base64, 'base64') };
const make = Object.getPrototypeOf(async () => {}).constructor;
make('$input', '$', '$runIndex', '$getWorkflowStaticData', code)
  .call({ helpers }, api(x.items), (n) => api(x.refs[n]), x.index, () => x.state)
  // As in the runner of n8n, the changes of a node that throws are lost.
  .then((out) => ({ ok: out.map((o) => o.json), state: x.state }), (e) => ({ error: e.message, state: before }))
  .then((r) => process.stdout.write(JSON.stringify(r)));
"""


def load(name):
    return json.loads((WORKLOADS / name / f"{name}.json").read_text(encoding="utf-8"))


def node(flow, name):
    return next(n for n in load(flow)["nodes"] if n["name"] == name)


def run(flow, name, items, refs=None, index=0, now=START, state=None):
    given = {"items": items, "state": state if state is not None else {}}
    given |= {"refs": refs or {}, "index": index, "now": now}
    done = subprocess.run(
        ["node", "-e", RUNNER, node(flow, name)["parameters"]["jsCode"]],
        input=json.dumps(given),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def report(**change):
    given = {
        "report_id": "r1",
        "job_id": "drive-jobs-briefing",
        "run_key": "job-20261225-0800-am",
        "doc_id": DOC,
    }
    given |= {"export_state": "new", "export_sha256": None, "doc_modified": None}
    return {**given, **change}


class Contract(unittest.TestCase):
    def test_committed_flows_are_the_generator_output(self):
        for name, script in GENERATORS.items():
            with tempfile.TemporaryDirectory() as out:
                subprocess.run(
                    [sys.executable, str(WORKLOADS / name / script), out],
                    check=True,
                    capture_output=True,
                )
                self.assertEqual(
                    (pathlib.Path(out) / f"{name}.json").read_text(encoding="utf-8"),
                    (WORKLOADS / name / f"{name}.json").read_text(encoding="utf-8"),
                )

    def test_inactive_and_without_credentials_ids_or_saved_data(self):
        for name in GENERATORS:
            flow = load(name)
            self.assertFalse(flow["active"])
            self.assertEqual("none", flow["settings"]["saveDataErrorExecution"])
            self.assertEqual("none", flow["settings"]["saveDataSuccessExecution"])
            for n in flow["nodes"]:
                self.assertNotIn("credentials", n, n["name"])
                # A Code node that throws would lose its static data.
                self.assertNotIn("throw ", n["parameters"].get("jsCode", ""))
            for path in (WORKLOADS / name).iterdir():
                if path.is_file():
                    text = path.read_text(encoding="utf-8")
                    self.assertNotRegex(text, r"/d/[A-Za-z0-9_-]{20,}", path.name)
                    self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[a-z]{2,}", path.name)

    def test_the_relay_only_reads_drive_and_submits_inside(self):
        web = [n for n in load(RELAY)["nodes"] if n["type"].endswith("httpRequest")]
        names = ["List Folders", "Get Info", "Get Text", "Submit", "Get Vault State"]
        self.assertEqual(names, [n["name"] for n in web])
        for n in web[:3]:
            p = n["parameters"]
            self.assertEqual("GET", p["method"])
            self.assertRegex(
                p["url"], r"^=https://www\.googleapis\.com/drive/v3/files[/?]"
            )
            self.assertFalse(n["retryOnFail"])
        self.assertTrue(web[0]["executeOnce"])
        metrics = web[4]["parameters"]
        self.assertEqual("GET", metrics["method"])
        # The Gateway shows its metrics to Prometheus only.
        base = "http://prometheus:9090/api/v1/query?query="
        self.assertTrue(metrics["url"].startswith(base))
        query = urllib.parse.unquote(metrics["url"][len(base) :])
        # The signals of the receiver, by the names that Alloy lets through.
        for of, series in {
            "written": 'blog_ingestion_drive_exports{state="written"}',
            "stalled": "last_over_time(blog_receiver_backup_stalled_notes[14d])",
            "outcome": "last_over_time(blog_receiver_backup_last_outcome[14d])",
            "backup": "last_over_time(blog_receiver_backup_last_run_timestamp_seconds[14d])",
        }.items():
            self.assertIn(f'label_replace(max({series}), "of", "{of}", "", "")', query)
        # In the order of the parameters of record_vault.
        keep = node(RELAY, "Keep Vault State")["parameters"]
        self.assertEqual(
            "={{ $json.written }},{{ $json.stalled }},{{ $json.outcome }},{{ $json.backup }}",
            keep["options"]["queryReplacement"],
        )
        submit = web[3]
        self.assertEqual(
            "http://blog-ingestion:8787/v1/drive-exports", submit["parameters"]["url"]
        )
        self.assertEqual((True, 3), (submit["retryOnFail"], submit["maxTries"]))
        for n in web:
            options = n["parameters"]["options"]
            self.assertTrue(options["response"]["response"]["neverError"])
            self.assertFalse(options["redirect"]["redirect"]["followRedirects"])
            self.assertEqual("continueRegularOutput", n["onError"])

    def test_every_report_reaches_the_answer_once(self):
        flow = load(RELAY)
        links = {
            (source, i): [t["node"] for t in targets]
            for source, outs in flow["connections"].items()
            for i, targets in enumerate(outs["main"])
        }
        loop = "Loop Over Reports"
        self.assertEqual(["List Folders"], links[("Due Reports", 0)])
        self.assertEqual(["Each Report"], links[("List Folders", 0)])
        self.assertEqual([loop], links[("Each Report", 0)])
        self.assertEqual([], links[(loop, 0)])
        self.assertEqual(["Get Info"], links[(loop, 1)])
        self.assertEqual(["Read Answer"], links[("Changed?", 1)])
        self.assertEqual(["Read Answer"], links[("Send It?", 1)])
        self.assertEqual(["Read Answer"], links[("Submit", 0)])
        self.assertEqual(["Record Result"], links[("Read Answer", 0)])
        self.assertEqual([loop], links[("Go On?", 0)])
        self.assertNotIn(("Go On?", 1), links)
        self.assertEqual(["Fail The Run"], links[("Problems", 0)])
        height = {n["name"]: n["position"][1] for n in flow["nodes"]}
        self.assertLess(height["Due Reports"], height["Problems"], "the loop is first")

    def test_the_relay_follows_each_run_of_the_briefings(self):
        def starts(folder, name, trigger):
            path = WORKLOADS / folder / f"{name}.json"
            nodes = json.loads(path.read_text(encoding="utf-8"))["nodes"]
            rule = next(n for n in nodes if n["name"] == trigger)["parameters"]["rule"]
            found = set()
            for item in rule["interval"]:
                minute, hour = item["expression"].split(" ")[:2]
                first, _, step = minute.partition("/")
                low, _, high = first.partition("-")
                begin, _, end = hour.partition("-")
                for h in range(int(begin), int(end or begin) + 1):
                    minutes = range(int(low), int(high or low) + 1, int(step or 1))
                    found |= {h * 60 + m for m in minutes}
            return found

        reads = starts("drive-briefing", "drive-briefing-rounds", "Catch Up")
        self.assertEqual(50, len(reads))
        self.assertEqual(
            {at + 3 for at in reads}, starts(RELAY, RELAY, "In The Windows")
        )

    def test_failures_go_to_the_shared_alert(self):
        alert = load(ALERT)
        self.assertNotIn("errorWorkflow", alert["settings"])
        for name in ("vault-export-relay/vault-export-relay",):
            path = WORKLOADS / f"{name}.json"
            flow = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(alert["id"], flow["settings"]["errorWorkflow"])
        for name in ("rounds", "missing"):
            path = WORKLOADS / f"drive-briefing/drive-briefing-{name}.json"
            flow = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(alert["id"], flow["settings"]["errorWorkflow"])


DENIED = {"error": {"errors": [{"reason": "insufficientFilePermissions"}]}}
LIMIT = {"error": {"errors": [{"reason": "userRateLimitExceeded"}]}}
INFO = {
    "mimeType": "application/vnd.google-apps.document",
    "modifiedTime": "2026-12-25T00:01:00.000Z",
    "parents": ["month"],
}
FOLDERS = [
    {"id": "month", "name": "2026-12", "parents": ["year"]},
    {"id": "year", "name": "2026", "parents": ["not-shared"]},
    {"id": "old", "name": "2025", "parents": ["archive"]},
    {"id": "archive", "name": "_archive", "parents": ["not-shared"]},
]
RUN = "run_id: job-20261225-0800-am\n\n"


class OneReport(unittest.TestCase):
    def info(self, answer, folders=None, **change):
        refs = {"Due Reports": [report(run_key="other"), report(**change)]}
        listed = {"statusCode": 200, "body": {"files": FOLDERS}}
        refs["List Folders"] = [folders or listed]
        return run(RELAY, "Check Info", [answer], refs, index=1)["ok"][0]

    def test_a_document_is_fetched_when_it_is_new_or_changed(self):
        answer = {"statusCode": 200, "body": INFO}
        same = INFO["modifiedTime"]
        for state, modified, fetch in (
            ("new", None, True),
            ("retry", same, True),
            ("done", same, False),
            ("failed", same, False),
            ("done", "2026-12-24T00:00:00Z", True),
            ("failed", "2026-12-24T00:00:00Z", True),
        ):
            out = self.info(answer, export_state=state, doc_modified=modified)
            self.assertEqual(fetch, out["fetch"], state)
            self.assertEqual("" if fetch else "same", out["verdict"])

    def test_a_document_that_cannot_be_read_is_told_apart_from_an_outage(self):
        for answer, verdict, error in (
            ({"statusCode": 404, "body": {}}, "again", "doc_unreadable"),
            ({"statusCode": 403, "body": DENIED}, "again", "doc_unreadable"),
            ({"statusCode": 403, "body": {}}, "down", "drive_403"),
            ({"statusCode": 500, "body": {}}, "down", "drive_500"),
            ({"statusCode": 401, "body": {}}, "down", "drive_401"),
            ({"error": {"message": "timeout"}}, "down", "drive_no_answer"),
            (
                {"statusCode": 200, "body": {**INFO, "trashed": True}},
                "again",
                "doc_unusable",
            ),
        ):
            out = self.info(answer)
            self.assertEqual(
                (False, verdict, error), (out["fetch"], out["verdict"], out["error"])
            )

    def test_the_folder_of_a_report_must_be_known_and_no_archive(self):
        def info(*parents, **change):
            body = {**INFO, "parents": list(parents)}
            return self.info({"statusCode": 200, "body": body}, **change)

        self.assertEqual((True, ""), (info("month")["fetch"], info("month")["error"]))
        for parents, error in (
            (["old"], "archived"),
            (["archive"], "archived"),
            (["elsewhere"], "folder_unknown"),
            ([], "folder_unknown"),
        ):
            out = info(*parents)
            self.assertEqual(
                (False, "refused", error), (out["fetch"], out["verdict"], out["error"])
            )
            # Sharing or moving a folder does not change the document.
            self.assertEqual("", out["modified"])
        # A delivered report may be archived later.
        same = {"export_state": "done", "doc_modified": INFO["modifiedTime"]}
        self.assertEqual("same", info("old", **same)["verdict"])
        # Without the whole list nothing can be said about a report.
        for listed, error in (
            ({"statusCode": 500, "body": {}}, "drive_folders_500"),
            ({"error": "timeout"}, "drive_folders_no_answer"),
            (
                {"statusCode": 200, "body": {"files": [], "nextPageToken": "x"}},
                "drive_folders_incomplete",
            ),
        ):
            out = info("month", folders=listed)
            self.assertEqual(("down", error), (out["verdict"], out["error"]))

    def test_the_first_line_must_name_the_key(self):
        key = "job-20261225-0800-am"
        for text, error in (
            (f"run_id: {key}\n본문", ""),
            (f"\ufeff\n**run\\_id:** {key}  \n본문", ""),
            (f"run\\_id: {key}, 실행 시각: 2026-12-25 08:00 KST\n", ""),
            (f"run_id: {key}-r2\n본문", "wrong_run_id"),
            ("run_id: job-20261224-2236-adhoc\n본문", "wrong_run_id"),
            (f"제목\nrun_id: {key}\n", "no_run_id"),
            ("본문", "no_run_id"),
        ):
            out = self.text({"statusCode": 200, "data": text})
            self.assertEqual((error == "", error), (out["send"], out["error"]), text)
        out = self.answer({"statusCode": 400, "body": {"error": "RUN_ID_MISMATCH"}})
        self.assertEqual(("refused", "wrong_run_id"), (out["result"], out["error"]))

    def test_the_state_of_the_vault_is_read_or_unknown(self):
        def read(**values):
            result = [{"metric": {"of": k}, "value": [1, v]} for k, v in values.items()]
            answer = {"statusCode": 200, "body": {"data": {"result": result}}}
            return run(RELAY, "Read Vault State", [answer])["ok"][0]

        state = read(written="17", stalled="2", outcome="1", backup="1798210200.5")
        self.assertEqual(
            {
                "written": "17",
                "stalled": "2",
                "outcome": "1",
                "backup": "2026-12-25T14:50:00.500Z",
            },
            state,
        )
        unknown = {"written": "", "stalled": "", "outcome": "", "backup": ""}
        self.assertEqual(unknown, read())
        self.assertEqual(
            unknown, read(written="NaN", stalled="-1", outcome="NaN", backup="NaN")
        )
        for given, told in {
            "0": "0",
            "4": "4",
            "5": "-1",
            "-1": "-1",
            "1.5": "-1",
        }.items():
            self.assertEqual(told, read(outcome=given)["outcome"], given)
        # Milliseconds instead of seconds would be a year that the ledger refuses.
        self.assertEqual(unknown, read(backup="1798210200500"))
        self.assertEqual(
            [unknown], run(RELAY, "Read Vault State", [{"error": "x"}])["ok"]
        )

    def text(self, answer, **change):
        refs = {"Check Info": [{"report": report(**change), "modified": "m"}]}
        out = run(RELAY, "Read Text", [answer], refs)["ok"][0]
        return run(RELAY, "Check Text", [{**out, "sha256": sha(out["text"] or " ")}])[
            "ok"
        ][0]

    def test_the_payload_is_what_the_gateway_takes(self):
        text = RUN + "본문"
        out = self.text({"statusCode": 200, "data": text})
        self.assertTrue(out["send"])
        self.assertEqual(
            {
                "run_id": "job-20261225-0800-am",
                "bundle": "R-Job-Briefing",
                "doc_id": DOC,
                "doc_modified": "m",
                "source_url": f"https://docs.google.com/document/d/{DOC}/edit",
                "sha256": sha(text),
                "content": text,
            },
            out["payload"],
        )

    def test_every_job_of_the_briefings_has_a_folder(self):
        source = (WORKLOADS / "drive-briefing/generate_flows.py").read_text("utf-8")
        jobs = set(re.findall(r'^    \("(drive-[a-z-]+)", "[A-Z]', source, re.M))
        self.assertEqual(6, len(jobs))
        folders = {
            self.text({"statusCode": 200, "data": RUN}, job_id=job)["payload"]["bundle"]
            for job in jobs
        }
        self.assertEqual(6, len(folders))
        for folder in folders:
            self.assertRegex(folder, r"^R-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$")

    def test_a_job_without_a_folder_is_looked_at_again_once_it_has_one(self):
        out = self.text({"statusCode": 200, "data": "a"}, job_id="drive-new")
        self.assertEqual(("refused", ""), (out["verdict"], out["modified"]))
        again = self.info(
            {"statusCode": 200, "body": INFO},
            export_state="failed",
            doc_modified=out["modified"],
        )
        self.assertTrue(again["fetch"])

    def test_what_is_not_sent(self):
        for answer, change, verdict, error in (
            (
                {"statusCode": 200, "data": "a"},
                {"job_id": "drive-new"},
                "refused",
                "no_bundle",
            ),
            (
                {"statusCode": 200, "data": RUN + "a"},
                {"export_sha256": sha(RUN + "a")},
                "final",
                "",
            ),
            ({"statusCode": 403, "data": json.dumps(LIMIT)}, {}, "down", "drive_403"),
            (
                {"statusCode": 403, "data": json.dumps(DENIED)},
                {},
                "again",
                "doc_unreadable",
            ),
            (
                {"statusCode": 200, "data": RUN + "가" * 400_000},
                {},
                "refused",
                "too_large",
            ),
            ({"statusCode": 200, "data": " "}, {}, "again", "doc_empty"),
            ({"statusCode": 404}, {}, "again", "doc_unreadable"),
            ({"error": "x"}, {}, "down", "drive_no_answer"),
        ):
            out = self.text(answer, **change)
            self.assertEqual(
                (False, verdict, error), (out["send"], out["verdict"], out["error"])
            )
            self.assertIsNone(out["payload"])
        # A text that goes back to an earlier one is sent again: only the last counts.
        self.assertTrue(
            self.text({"statusCode": 200, "data": RUN}, export_sha256=sha("b"))["send"]
        )

    def answer(self, response, now=START, fetch=True, **checked):
        base = {"report": report(), "modified": "m", "verdict": "", "error": ""}
        refs = {
            "Check Info": [{**base, "fetch": fetch, **({} if fetch else checked)}],
            "Check Text": [{**base, "sha256": sha("a"), **checked}],
            "In The Windows": [{"timestamp": START}],
        }
        return run(RELAY, "Read Answer", [response], refs, now=now)["ok"][0]

    def test_three_results_are_final(self):
        for result in ("accepted", "duplicate", "held"):
            out = self.answer({"statusCode": 200, "body": {"result": result}})
            self.assertEqual(
                ("final", sha("a"), True), (out["result"], out["sha256"], out["go"])
            )
            self.assertEqual(result, out["answer"])

    def test_an_older_document_is_told_and_waits_for_an_edit(self):
        # The row names document A again after a newer one, B, was delivered.
        out = self.answer({"statusCode": 200, "body": {"result": "superseded"}})
        self.assertEqual(
            ("refused", "superseded", "", True),
            (out["result"], out["error"], out["sha256"], out["go"]),
        )
        self.assertEqual("m", out["modified"], "kept, so it is not sent in every run")
        body = {"statusCode": 200, "body": INFO}
        seen = {"export_state": "failed", "doc_modified": INFO["modifiedTime"]}
        self.assertFalse(self.info(body, **seen)["fetch"])
        seen["doc_modified"] = "2026-12-24T00:00:00.000Z"
        self.assertTrue(self.info(body, **seen)["fetch"], "edited, so it is sent")

    def test_other_answers_are_never_taken_as_sent(self):
        for response, result, error, go in (
            ({"statusCode": 400, "body": {}}, "refused", "refused_400", True),
            ({"statusCode": 413, "body": {}}, "refused", "refused_413", True),
            ({"statusCode": 401, "body": {}}, "down", "gateway_401", False),
            ({"statusCode": 404, "body": {}}, "down", "gateway_404", False),
            ({"statusCode": 503, "body": {}}, "down", "gateway_503", False),
            ({"statusCode": 500, "body": {}}, "again", "gateway_500", True),
            (
                {"error": {"message": "ECONNREFUSED"}},
                "down",
                "gateway_no_answer",
                False,
            ),
            (
                {"statusCode": 200, "body": {"state": "accepted"}},
                "down",
                "gateway_200",
                False,
            ),
        ):
            out = self.answer(response)
            self.assertEqual(
                (result, error, go), (out["result"], out["error"], out["go"])
            )
            self.assertEqual("", out["sha256"])

    def test_a_report_that_was_not_sent_keeps_its_verdict(self):
        out = self.answer({}, verdict="again", error="doc_empty")
        self.assertEqual(
            ("again", "doc_empty", True), (out["result"], out["error"], out["go"])
        )
        out = self.answer({}, fetch=False, verdict="down", error="drive_500")
        self.assertEqual(
            ("down", "drive_500", False), (out["result"], out["error"], out["go"])
        )
        # The Gateway knows this text already: a failure before it is over.
        out = self.answer({}, verdict="final")
        self.assertEqual(("final", sha("a")), (out["result"], out["sha256"]))
        out = self.answer({}, fetch=False, verdict="same")
        self.assertEqual("same", out["result"])

    def test_no_new_report_is_started_after_the_budget(self):
        done = {"statusCode": 201, "body": {"result": "accepted"}}
        out = self.answer(done, now="2026-12-25T00:10:01+09:00")
        self.assertEqual(("final", False), (out["result"], out["go"]))


class ErrorAlert(unittest.TestCase):
    def tell(self, message, state=None, now=START, name="Drive Briefing: Rounds"):
        failed = {"workflow": {"name": name}}
        failed["execution"] = {"error": {"message": message}}
        refs = {"Workflow Failed": [failed]}
        out = run(ALERT, "New Error", [{"chat_id": "-1"}], refs, now=now, state=state)
        return (out["ok"][0] if out["ok"] else None), out["state"]

    def test_only_our_own_messages_are_shown(self):
        for message in (
            "DRIVE_BRIEFING drive-it-news-briefing:read_failed rounds:2",
            "VAULT_RELAY job-20261225-0800-am refused_400 / VAULT_RELAY late gateway_503",
        ):
            self.assertIn(message, self.tell(message)[0]["text"])
            thrown = self.tell(f"{message} [line 12]")[0]["text"]
            self.assertEqual(self.tell(message)[0]["text"], thrown)
        for message in (
            "ECONNREFUSED 10.0.0.5:5432",
            "비공개 제목",
            'DRIVE "x@y.z"',
            "Bad <b>",
            "",
            None,
        ):
            told = self.tell(message, name="<b>이름")[0]
            self.assertIn(
                "• 실행 실패(오류 문구는 비공개일 수 있어 싣지 않음)\n", told["text"]
            )
            self.assertIn("&lt;b&gt;이름", told["text"])
            self.assertNotIn("<", re.sub(r"</?b>", "", told["text"]))

    def test_a_long_message_is_told_in_full(self):
        message = "DRIVE_BRIEFING " + ", ".join(
            f"job{i}:read_failed" for i in range(40)
        )
        self.assertIn(message, self.tell(message)[0]["text"])

    def test_the_same_error_is_told_once_an_hour(self):
        told, _ = self.tell("DRIVE_BRIEFING a:read_failed")
        refs = {"New Error": [told]}
        out = run(ALERT, "Remember", [{"ok": True}], refs)
        state = out["state"]
        self.assertIsNone(self.tell("DRIVE_BRIEFING a:read_failed", state)[0])
        self.assertIsNotNone(self.tell("DRIVE_BRIEFING b:read_failed", state)[0])
        self.assertIsNotNone(
            self.tell("DRIVE_BRIEFING a:read_failed", state, name="x")[0]
        )
        later = "2026-12-25T01:05:01+09:00"
        self.assertIsNotNone(
            self.tell("DRIVE_BRIEFING a:read_failed", state, now=later)[0]
        )

    def test_an_error_counts_as_told_only_when_a_channel_took_it(self):
        path = ROOT / "infra/07-workflow/n8n/workloads/error-alert/error-alert.json"
        flow = json.loads(path.read_text(encoding="utf-8"))
        ways = flow["connections"]
        telegram, slack = ways["Send Telegram"]["main"], ways["Send Slack"]["main"]
        self.assertEqual("Remember", telegram[0][0]["node"])
        self.assertEqual("Send Slack", telegram[1][0]["node"])
        self.assertEqual([["Remember"]], [[x["node"] for x in out] for out in slack])
        node = {n["name"]: n for n in flow["nodes"]}
        self.assertEqual("continueErrorOutput", node["Send Telegram"]["onError"])
        self.assertNotIn("onError", node["Send Slack"])
        # No chat: the channel is held, and Slack must stay silent too.
        failed = {"workflow": {"name": "x"}, "execution": {"error": {"message": "y"}}}
        refs = {"Workflow Failed": [failed]}
        for held in ({}, {"success": True}):
            self.assertEqual([], run(ALERT, "New Error", [held], refs)["ok"])


if __name__ == "__main__":
    unittest.main()
