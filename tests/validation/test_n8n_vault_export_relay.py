"""Vault export relay: Drive exports to the Gateway, and the alert for failures.

Static contract and the Code-node logic run in node with synthetic files. Nothing
here reaches Google, the Gateway, Telegram or a database.
"""

import base64
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
DIR = ROOT / "infra/07-workflow/n8n/workloads/vault-export-relay"
RELAY, ALERT = "vault-export-relay", "vault-export-alert"
COLUMNS = "path,run_id,doc_id,doc_modified,exported_at,sha256,export_file_id"
START = "2026-12-25T00:05:00.000+09:00"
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
    return json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))


def node(flow, name):
    return next(n for n in load(flow)["nodes"] if n["name"] == name)


def run(flow, name, items, state=None, refs=None, index=0, now=START):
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


def file(data, name="job-20261224-0800-am.md"):
    data = data.encode() if isinstance(data, str) else data
    return [
        {
            "json": {},
            "binary": {
                "data": {"base64": base64.b64encode(data).decode(), "fileName": name}
            },
        }
    ]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def row(name="job-20261224-0800-am", text="본문", **change):
    given = {
        "path": f"R-Jobs/2026/12/{name}.md",
        "run_id": name,
        "doc_id": "synthetic-doc-01",
        "doc_modified": "2026-12-24T08:10:00+09:00",
        "exported_at": "2026-12-24T08:30:00+09:00",
        "sha256": sha(text),
        "export_file_id": "synthetic-file-01",
    }
    return {**given, **change}


def manifest(*rows, head=COLUMNS):
    lines = [head, *(",".join(r[c] for c in COLUMNS.split(",")) for r in rows)]
    return file("\r\n".join(lines) + "\r\n")


class Contract(unittest.TestCase):
    def test_committed_flows_are_the_generator_output(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(
                [sys.executable, str(DIR / "generate_flows.py"), out],
                check=True,
                capture_output=True,
            )
            for name in (RELAY, ALERT):
                self.assertEqual(
                    (pathlib.Path(out) / f"{name}.json").read_text(encoding="utf-8"),
                    (DIR / f"{name}.json").read_text(encoding="utf-8"),
                    name,
                )

    def test_inactive_and_without_credentials_ids_or_saved_data(self):
        for name in (RELAY, ALERT):
            flow = load(name)
            self.assertFalse(flow["active"])
            self.assertEqual("none", flow["settings"]["saveDataErrorExecution"])
            self.assertEqual("none", flow["settings"]["saveDataSuccessExecution"])
            for n in flow["nodes"]:
                self.assertNotIn("credentials", n, n["name"])
                if "fileId" in n["parameters"]:
                    self.assertRegex(
                        n["parameters"]["fileId"]["value"], r"^=\{\{ \$json"
                    )
        for path in DIR.iterdir():
            if path.is_file():
                text = path.read_text(encoding="utf-8")
                self.assertNotRegex(text, r"(drive|docs)\.google\.com/", path.name)
                self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[a-z]{2,}", path.name)

    def test_the_relay_only_reads_drive_and_submits_inside(self):
        nodes = load(RELAY)["nodes"]
        drive = [n for n in nodes if "googleDrive" in n["type"]]
        self.assertEqual(["Get Manifest", "Get File"], [n["name"] for n in drive])
        for n in drive:
            self.assertEqual("download", n["parameters"]["operation"])
            self.assertEqual("serviceAccount", n["parameters"]["authentication"])
        submit = node(RELAY, "Submit")
        self.assertEqual(
            "http://blog-ingestion:8787/v1/drive-exports", submit["parameters"]["url"]
        )
        self.assertEqual({False}, {n["retryOnFail"] for n in drive})
        self.assertEqual((True, 3), (submit["retryOnFail"], submit["maxTries"]))
        for n in (*drive, submit):
            self.assertEqual("continueRegularOutput", n["onError"])
        # A refusal is an answer: only a connection that failed is tried again.
        response = submit["parameters"]["options"]["response"]["response"]
        self.assertTrue(response["neverError"])

    def test_the_schedule_and_the_alert_flow(self):
        rule = node(RELAY, "Every Half Hour")["parameters"]["rule"]
        self.assertEqual("5,35 * * * *", rule["interval"][0]["expression"])
        self.assertEqual(load(ALERT)["id"], load(RELAY)["settings"]["errorWorkflow"])
        self.assertNotIn("errorWorkflow", load(ALERT)["settings"])

    def test_the_problem_check_comes_after_the_loop(self):
        flow = load(RELAY)
        after = [t["node"] for t in flow["connections"]["Read Manifest"]["main"][0]]
        self.assertEqual(["Pick Files", "Report Problems"], after)
        links = {
            (source, i): [t["node"] for t in targets]
            for source, outs in flow["connections"].items()
            for i, targets in enumerate(outs["main"])
        }
        loop = "Loop Over Files"
        self.assertEqual([], links[(loop, 0)])
        self.assertEqual(["Get File"], links[(loop, 1)])
        # Every file reaches Record Answer once, or the run index names another one.
        self.assertEqual(["Submit"], links[("Send It?", 0)])
        self.assertEqual(["Record Answer"], links[("Send It?", 1)])
        self.assertEqual(["Record Answer"], links[("Submit", 0)])
        self.assertEqual([loop], links[("Go On?", 0)])
        self.assertNotIn(("Go On?", 1), links)
        # A Code node that throws would lose what it has told.
        self.assertEqual(["Fail The Run"], links[("Report Problems", 0)])
        self.assertIn("stopAndError", node(RELAY, "Fail The Run")["type"])
        for n in flow["nodes"]:
            self.assertNotIn("throw ", n["parameters"].get("jsCode", ""), n["name"])
        height = {n["name"]: n["position"][1] for n in flow["nodes"]}
        self.assertLess(height["Pick Files"], height["Report Problems"])


class ReadManifest(unittest.TestCase):
    def read(self, items, state=None):
        out = run(RELAY, "Read Manifest", items, state)
        return [r["run_id"] for r in out["ok"][0]["rows"]], out["state"]

    def test_only_new_content_is_taken(self):
        old, new = row("a-1"), row("a-2")
        changed = row("a-3", "새 본문")
        sent = {r["path"]: r["sha256"] for r in (old, row("a-3"))}
        found, state = self.read(manifest(old, new, changed), {"sent": sent})
        self.assertEqual(["a-2", "a-3"], found)
        self.assertEqual(sent, state["sent"])

    def test_a_row_without_a_file_id_waits_in_silence(self):
        found, state = self.read(manifest(row(export_file_id="")))
        self.assertEqual(([], {}), (found, state["fail"]))

    def test_repeats_and_older_run_ids_are_welcome(self):
        names = ("job-20261224-0800-am-r2", "job-20261224-2236-am-r3", "x-20261224-ALL")
        found, state = self.read(manifest(*[row(n) for n in names]))
        self.assertEqual((list(names), {}), (found, state["fail"]))

    def test_a_bad_row_is_a_problem_and_does_not_stop_the_others(self):
        bad = (
            row("b-1", path=""),
            row("b-2", path="../b-2.md"),
            row("b-3", sha256="x"),
            row("b-4", doc_modified="2026-12-24 08:10:00"),
            row("b 5"),
            row("b-6", export_file_id="a/b"),
        )
        found, state = self.read(manifest(*bad, row("ok-1")))
        self.assertEqual(["ok-1"], found)
        self.assertEqual({"bad_row"}, {f["reason"] for f in state["fail"].values()})
        self.assertEqual(6, len(state["fail"]))

    def test_an_unusable_manifest_forgets_nothing(self):
        before = {"sent": {"p": "s"}, "fail": {}, "down": None}
        for items, reason in (
            ([{"error": "404"}], "manifest_unreadable"),
            (file(""), "manifest_changed"),
            (
                manifest(row(), head=COLUMNS.replace("sha256", "hash")),
                "manifest_changed",
            ),
            (file(COLUMNS + '\n"a'), "manifest_changed"),
        ):
            with self.subTest(reason=reason):
                found, state = self.read(items, before)
                self.assertEqual(([], {"p": "s"}), (found, state["sent"]))
                self.assertEqual(
                    (reason, 1), (state["down"]["reason"], state["down"]["n"])
                )
        found, state = self.read(manifest(row()), {"down": {"reason": reason, "n": 4}})
        self.assertIsNone(state["down"])
        self.assertEqual({}, state["sent"])
        _, state = self.read(manifest(row()), {"sent": {"gone": "s"}})
        self.assertEqual({}, state["sent"], "a removed path is forgotten")

    def test_an_emptied_manifest_is_no_reason_to_forget(self):
        found, state = self.read(manifest(), {"sent": {"p": "s"}})
        self.assertEqual(([], {"p": "s"}), (found, state["sent"]))
        self.assertEqual("manifest_empty", state["down"]["reason"])
        _, state = self.read(manifest())
        self.assertIsNone(state.get("down"), "the first export is still to come")

    def test_a_failure_ends_with_its_version(self):
        given = row()
        path = given["path"]
        failed = {"sha": given["sha256"], "n": 3, "reason": "hash_mismatch", "run": "a"}
        for change, fail, sent, kept in (
            ({}, failed, {}, True),
            ({}, {**failed, "sha": sha("B")}, {path: given["sha256"]}, False),
            ({"sha256": sha("새 본문")}, failed, {}, False),
            ({"export_file_id": ""}, failed, {}, False),
        ):
            with self.subTest(change=change):
                state = {"fail": {path: fail}, "sent": sent}
                _, state = self.read(manifest({**given, **change}), state)
                self.assertEqual(kept, path in state["fail"])

    def test_an_outage_that_this_run_did_not_meet_is_over(self):
        before = "2026-12-24T23:35:00.000+09:00"
        state = {"down": {"reason": "gateway_502", "n": 2, "at": 0}}
        _, state = self.read(manifest(row()), state)
        out = run(RELAY, "Report Problems", [{}], state)
        self.assertEqual(([], None), (out["ok"], out["state"]["down"]))
        # Met again, it is the third run in a row.
        refs = {"Check File": [{"row": row(), "reason": "", "send": True}]}
        refs["Every Half Hour"] = [{"timestamp": before}]
        answer = [{"statusCode": 502, "body": {}}]
        out = run(RELAY, "Record Answer", answer, state, refs)
        out = run(RELAY, "Report Problems", [{}], out["state"])
        self.assertEqual("VAULT_RELAY relay:gateway_502:none", out["ok"][0]["message"])
        self.assertEqual(3, out["state"]["down"]["n"])

    def test_the_path_ends_in_the_run_id(self):
        wrong = (row("n-1", path="R/n-2.md"), row("n-3", path="R/n-3-r2.md"))
        good = (row("n-4", path="n-4.md"), row("n-5-r2"))
        found, state = self.read(manifest(*wrong, *good))
        self.assertEqual(["n-4", "n-5-r2"], found)
        reasons = [f["reason"] for f in state["fail"].values()]
        self.assertEqual(["name_mismatch"] * 2, reasons)

    def test_quoted_cells_and_a_byte_order_mark(self):
        given = row()
        line = ",".join(f'"{given[c]}"' for c in COLUMNS.split(","))
        found, _ = self.read(file("\ufeff" + COLUMNS + "\n" + line))
        self.assertEqual([given["run_id"]], found)

    def test_forty_files_a_run_and_failed_ones_last(self):
        rows = [row(f"r-{i}") for i in range(50)]
        fail = {r["path"]: {"n": 2} for r in rows[:20]}
        out = run(RELAY, "Pick Files", [{"rows": rows}], {"fail": fail})["ok"]
        self.assertEqual(40, len(out))
        self.assertEqual("r-20", out[0]["run_id"])
        self.assertEqual("r-9", out[-1]["run_id"])


class OneFile(unittest.TestCase):
    def check(self, given, text, items=None):
        refs = {"Pick Files": [row("other"), given]}
        read = run(RELAY, "Read File", items or file(text), refs=refs, index=1)["ok"][0]
        read["actual"] = sha(read["content"])
        return run(RELAY, "Check File", [read])["ok"][0]

    def test_the_payload_is_what_the_gateway_takes(self):
        out = self.check(row(), "본문")
        self.assertEqual((True, ""), (out["send"], out["reason"]))
        self.assertEqual(
            {"path", "run_id", "doc_id", "doc_modified", "sha256", "content"},
            set(out["payload"]),
        )
        # A byte order mark is part of the hashed file, so it stays in the text.
        marked = "\ufeff본문"
        self.assertEqual(
            marked, self.check(row(text=marked), marked)["payload"]["content"]
        )

    def test_what_cannot_be_sent(self):
        large = "가" * 400_000
        for given, text, items, reason in (
            (row(), "다른 본문", None, "hash_mismatch"),
            (row(text=large), large, None, "too_large"),
            (row(), "", [{"error": "404"}], "file_unreadable"),
            (row(text=" "), " ", None, "file_empty"),
            (
                row(),
                "본문",
                file("본문", "job-20261224-0800-am (1).md"),
                "name_mismatch",
            ),
        ):
            with self.subTest(reason=reason):
                out = self.check(given, text, items)
                self.assertEqual((False, reason), (out["send"], out["reason"]))
                self.assertIsNone(out["payload"])

    def record(self, answer, state=None, now=START, **checked):
        checked = {"row": row(), "reason": "", "send": True, **checked}
        refs = {"Check File": [checked], "Every Half Hour": [{"timestamp": START}]}
        out = run(RELAY, "Record Answer", [answer], state, refs, now=now)
        return out["ok"][0]["go"], out["state"]

    def test_each_of_the_four_states_is_final(self):
        for state in ("accepted", "duplicate", "superseded", "held"):
            with self.subTest(state=state):
                before = {"down": {"reason": "gateway_502", "n": 1}}
                before["fail"] = {row()["path"]: {"n": 2}, "other": {"n": 1}}
                answer = {"statusCode": 200, "body": {"result": state}}
                go, after = self.record(answer, before)
                self.assertTrue(go)
                self.assertEqual({row()["path"]: row()["sha256"]}, after["sent"])
                self.assertEqual({"other": {"n": 1}}, after["fail"])
                self.assertIsNone(after["down"])

    def test_a_refused_report_does_not_stop_the_others(self):
        for error in (
            {"httpCode": "413"},
            {"status": 413},
            {"message": "413 - refused"},
            "413 refused",
            None,
        ):
            answer = {"error": error} if error else {"statusCode": 413, "body": {}}
            go, after = self.record(answer, {"down": {"reason": "x", "n": 5}})
            self.assertTrue(go)
            self.assertIsNone(after["down"], "a Gateway that refuses does serve")
            self.assertNotIn("sent", after)
            self.assertEqual("refused_413", after["fail"][row()["path"]]["reason"])

    def test_a_400_is_told_at_once_and_never_taken_as_sent(self):
        _, state = self.record({"statusCode": 400, "body": {"error": "BAD_REQUEST"}})
        self.assertNotIn("sent", state)
        out = run(RELAY, "Report Problems", [{}], state)
        self.assertIn("-0800-am:refused_400:", out["ok"][0]["message"])
        found = run(RELAY, "Read Manifest", manifest(row()), out["state"])["ok"][0]
        self.assertEqual(1, len(found["rows"]), "it is submitted again")

    def test_a_gateway_that_does_not_serve_ends_the_run(self):
        for answer, reason in (
            ({"statusCode": 404, "body": {}}, "gateway_404"),
            ({"statusCode": 401, "body": {}}, "gateway_401"),
            ({"statusCode": 503, "body": {}}, "gateway_503"),
            ({"statusCode": 200, "body": {"state": "accepted"}}, "gateway_200"),
            (
                {"error": {"message": "timeout of 25000ms exceeded"}},
                "gateway_no_answer",
            ),
            ({"statusCode": 200, "body": {"result": "new"}}, "gateway_200"),
            ({"statusCode": 200, "body": "<html>"}, "gateway_200"),
        ):
            with self.subTest(reason=reason):
                go, after = self.record(answer, {"down": {"reason": "x", "n": 1}})
                self.assertFalse(go)
                self.assertNotIn("sent", after)
                self.assertEqual(
                    (reason, 2), (after["down"]["reason"], after["down"]["n"])
                )
                # A report that breaks the Gateway goes last in the next run.
                other = row("other")
                picked = run(RELAY, "Pick Files", [{"rows": [row(), other]}], after)
                self.assertEqual("other", picked["ok"][0]["run_id"])

    def test_failures_in_a_row_are_counted_for_one_version(self):
        path = row()["path"]
        state = {}
        for n in (1, 2, 3):
            _, state = self.record({}, state, send=False, reason="hash_mismatch")
            self.assertEqual(n, state["fail"][path]["n"])
        _, mixed = self.record({}, state, send=False, reason="file_unreadable")
        self.assertEqual(4, mixed["fail"][path]["n"], "another reason goes on")
        change = {"row": row(text="새 본문"), "send": False, "reason": "hash_mismatch"}
        _, state = self.record({}, state, **change)
        self.assertEqual(1, state["fail"][path]["n"])

    def test_no_new_file_is_started_after_the_budget(self):
        answer = {"statusCode": 200, "body": {"result": "accepted"}}
        go, after = self.record(answer, now="2026-12-25T00:15:01+09:00")
        self.assertFalse(go)
        self.assertEqual(1, len(after["sent"]))


class Problems(unittest.TestCase):
    def report(self, **state):
        out = run(RELAY, "Report Problems", [{}], state)["ok"]
        return out[0]["message"] if out else None

    def failed(self, reason, n=1, name="job-1"):
        return {"p": {"sha": sha("x"), "n": n, "reason": reason, "run": name}}

    def test_what_mends_itself_is_told_when_it_lasts(self):
        self.assertIsNone(self.report())
        self.assertIsNone(self.report(fail=self.failed("hash_mismatch", 2)))
        self.assertIsNone(self.report(down={"reason": "gateway_502", "n": 1, "at": 1}))
        for code in (401, 403):
            down = {"reason": f"gateway_{code}", "n": 1, "at": 1}
            self.assertIn(str(code), self.report(down=down), "a token is told at once")
        entry = f"job-1:hash_mismatch:{sha('x')[:8]}"
        self.assertEqual(
            f"VAULT_RELAY relay:gateway_502:none {entry}",
            self.report(
                fail=self.failed("hash_mismatch", 3),
                down={"reason": "gateway_502", "n": 2, "at": 1},
            ),
        )
        self.assertIn("refused_422", self.report(fail=self.failed("refused_422")))

    def test_the_message_holds_no_text_of_the_manifest(self):
        bad = [row("<b> 개인 정보", path=f"p{i}", sha256="?") for i in (1, 2)]
        state = run(RELAY, "Read Manifest", manifest(*bad), {})["state"]
        self.assertEqual(
            "VAULT_RELAY line-2:bad_row:none line-3:bad_row:none", self.report(**state)
        )

    def test_a_lasting_problem_fails_one_run_a_day(self):
        state = {"fail": self.failed("refused_422")}
        first = run(RELAY, "Report Problems", [{}], state)
        self.assertEqual(1, len(first["ok"]))
        again = run(RELAY, "Report Problems", [{}], first["state"])
        self.assertEqual([], again["ok"])
        later = "2026-12-26T00:05:00+09:00"
        third = run(RELAY, "Report Problems", [{}], again["state"], now=later)
        self.assertEqual(1, len(third["ok"]))
        many = {f"p{i}": self.failed("bad_row", name=f"r-{i}")["p"] for i in range(25)}
        first = run(RELAY, "Report Problems", [{}], {"fail": many})
        self.assertEqual(21, len(first["ok"][0]["message"].split(" ")))
        rest = run(RELAY, "Report Problems", [{}], first["state"])
        self.assertEqual(
            6, len(rest["ok"][0]["message"].split(" ")), "the rest follows"
        )

    def tell(self, message, state=None, now=START):
        refs = {"Relay Failed": [{"execution": {"error": {"message": message}}}]}
        out = run(ALERT, "New Problems", [{"chat_id": "-1"}], state, refs, now=now)
        return out["ok"][0] if out["ok"] else None

    def test_a_problem_is_told_once_a_day_until_it_is_solved(self):
        message = "VAULT_RELAY relay:gateway_502:none job-1:too_large:0123abcd"
        first = self.tell(message)
        self.assertIn("job-1: 1 MiB를 넘음", first["text"])
        self.assertIn("중계 전체: Gateway 응답 이상(502)", first["text"])
        state = run(
            ALERT,
            "Remember Told",
            [{"ok": True, "result": {"message_id": 1}}],
            {},
            {"New Problems": [first]},
        )["state"]
        self.assertEqual(set(first["keys"]), set(state["told"]))
        self.assertIsNone(self.tell(message, state))
        later = self.tell(message, state, now="2026-12-26T00:05:00+09:00")
        self.assertEqual(first["keys"], later["keys"])
        newer = self.tell("VAULT_RELAY job-1:too_large:99999999", state)
        self.assertEqual(1, len(newer["keys"]), "a new version is a new problem")

    def test_every_text_is_plain_for_telegram(self):
        reasons = (
            *("bad_row", "name_mismatch", "file_unreadable", "file_empty", "too_large"),
            *("hash_mismatch", "refused_400", "gateway_503", "gateway_no_answer"),
            *("manifest_unreadable", "manifest_changed", "manifest_empty"),
        )
        entries = " ".join(f"r-{i}:{r}:none" for i, r in enumerate(reasons))
        told = self.tell(f"VAULT_RELAY {entries}")
        self.assertEqual(len(reasons), len(told["keys"]))
        self.assertNotRegex(told["text"], r"[<>]|undefined")

    def test_another_failure_is_told_without_its_text(self):
        told = self.tell("some secret-looking text")
        self.assertEqual(["relay:run_failed:none"], told["keys"])
        self.assertNotIn("secret", told["text"])

    def test_an_alert_that_was_refused_is_not_remembered(self):
        refs = {"New Problems": [{"keys": ["a"]}]}
        out = run(ALERT, "Remember Told", [{"error": "Bad Request"}], {}, refs)
        self.assertEqual(
            ("VAULT_RELAY_ALERT not sent", {}), (out["error"], out["state"])
        )
        out = run(ALERT, "Remember Told", [{"error": "socket hang up"}], {}, refs)
        self.assertIn("a", out["state"]["told"], "it may have arrived")


if __name__ == "__main__":
    unittest.main()
