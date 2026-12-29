"""The relays of the study notes and the personal reports, and their ledger.

The Code nodes run in node with synthetic data, and the ledger in a throwaway
PostgreSQL. Nothing here reaches Google, the Gateway or a real database.
"""

import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

from tests.validation.test_n8n_research_mail import INTEGRATION, PgCase, psql_markers
from tests.validation.test_n8n_vault_export_relay import FOLDERS, INFO, RUNNER, sha

DIR = (
    pathlib.Path(__file__).resolve().parents[2]
    / "infra/07-workflow/n8n/workloads/vault-export-relay"
)
FLOW = json.loads((DIR / "study-note-relay.json").read_text(encoding="utf-8"))
NODES = {n["name"]: n for n in FLOW["nodes"]}
PERSONAL = json.loads((DIR / "personal-report-relay.json").read_text(encoding="utf-8"))
PERSONAL_NODES = {n["name"]: n for n in PERSONAL["nodes"]}
ROUND = "civil-20261227-0700-am"
NOTE = "civil-20261227-W01-D05-LAW"
DOCS = [f"synthetic-document-{i:04d}" for i in range(6)]
RUN = f"run_id: {ROUND}\n\n"
NOW = "2026-12-27T08:25:00.000+09:00"


def run(name, items, refs=None, index=0, nodes=NODES):
    given = {"items": items, "refs": refs or {}, "index": index, "now": NOW}
    done = subprocess.run(
        ["node", "-e", RUNNER, nodes[name]["parameters"]["jsCode"]],
        input=json.dumps({**given, "state": {}}),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)["ok"]


def url(doc):
    return f"https://docs.google.com/document/d/{doc}/edit"


def tabs(log, notes, **change):
    head = change.get("head", ["회차 키", "노트 키", "제목", "노트 URL"])
    logs = [["회차 키", "시간대", "수집 구간", "건수", "보고서 URL", "생성 구분"]]
    logs += [[key, "am", "", count, "", "정시"] for key, count in log]
    rows = [[key, note, "제목", link] for key, note, link in notes]
    body = {"valueRanges": [{"values": logs}, {"values": [head, *rows]}]}
    return {"statusCode": 200, "body": body}


def find(answer, job="civil"):
    [out] = run("Find Notes", [answer], {"Trackers": [{"job_id": job}]})
    return out["problem"], json.loads(out["notes"]) if out["notes"] else None


class Contract(unittest.TestCase):
    def test_the_flow_is_generated_inactive_and_without_ids(self):
        with tempfile.TemporaryDirectory() as out:
            command = [sys.executable, str(DIR / "generate_flows.py"), out]
            subprocess.run(command, check=True, capture_output=True)
            made = pathlib.Path(out) / "study-note-relay.json"
            self.assertEqual(FLOW, json.loads(made.read_text(encoding="utf-8")))
        self.assertFalse(FLOW["active"])
        self.assertEqual("OpsErrorAlert001", FLOW["settings"]["errorWorkflow"])
        for state in ("saveDataErrorExecution", "saveDataSuccessExecution"):
            self.assertEqual("none", FLOW["settings"][state])
        for name, node in NODES.items():
            self.assertNotIn("credentials", node, name)
        for name in ("study-note-relay.json", "notes.sql"):
            text = (DIR / name).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"/d/[A-Za-z0-9_-]{20,}")

    def test_it_only_reads_google_and_submits_inside(self):
        web = {n: v for n, v in NODES.items() if v["type"].endswith("httpRequest")}
        names = {"Read Tabs", "List Folders", "Get Info", "Get Text", "Submit"}
        self.assertEqual(names, set(web))
        for name in names - {"Submit"}:
            self.assertEqual("GET", web[name]["parameters"]["method"])
            self.assertRegex(
                web[name]["parameters"]["url"],
                r"^=https://(sheets|www)\.googleapis\.com/",
            )
        self.assertEqual(
            "http://blog-ingestion:8787/v1/drive-notes",
            web["Submit"]["parameters"]["url"],
        )
        self.assertIn("?fields=name,", web["Get Info"]["parameters"]["url"])
        queries = " ".join(
            v["parameters"]["query"]
            for v in NODES.values()
            if v["type"].endswith("postgres")
        )
        self.assertNotIn("drive_briefing", queries, "the reports keep their ledger")

    def test_every_link_leads_to_a_node(self):
        reached = {"In The Windows"}
        for source, outs in FLOW["connections"].items():
            self.assertIn(source, NODES)
            reached |= {t["node"] for out in outs["main"] for t in out}
        self.assertEqual(set(NODES), reached)
        height = {name: node["position"][1] for name, node in NODES.items()}
        self.assertLess(height["Trackers"], height["Problems"], "the notes are first")


class FindNotes(unittest.TestCase):
    def test_each_note_of_a_finished_round_is_found(self):
        second = "civil-20261227-W01-D05-KOR"
        rows = [(ROUND, NOTE, url(DOCS[0])), (ROUND, second, url(DOCS[1]))]
        problem, notes = find(tabs([(ROUND, "2")], rows))
        self.assertEqual("", problem)
        self.assertEqual(
            [(ROUND, NOTE, DOCS[0], None), (ROUND, second, DOCS[1], None)],
            [tuple(n.values()) for n in notes],
        )
        # The round log is written last. Without its row the round may not be finished.
        _, notes = find(tabs([], rows))
        self.assertEqual(["no_round"] * 2, [n["invalid"] for n in notes])

    def test_older_rounds_are_left_out_and_repeats_are_notes_of_their_own(self):
        old, again = "civil-20261225-0700-am", f"{ROUND}-r2"
        rows = [
            (old, "civil-20261225-W01-D04-LAW", url(DOCS[0])),
            (ROUND, NOTE, url(DOCS[1])),
            (again, NOTE, url(DOCS[2])),
        ]
        problem, notes = find(tabs([(old, "9"), (ROUND, "1"), (again, "1")], rows))
        self.assertEqual(("", [ROUND, again]), (problem, [n["run_key"] for n in notes]))

    def test_the_keys_are_those_of_the_gateway(self):
        for job, key, good in (
            ("civil", NOTE, True),
            ("civil", "civil-20261227-W01-00-LAW-weekly", True),
            ("civil", "civil-20261227-W01-D05", False),
            ("civil", "civil-20261227-W1-D05-LAW", False),
            ("civil", "civil-20261232-W01-D05-LAW", False),
            ("civil", "cs-20261227-W01-D05", False),
            # One document for all subjects, only of the kinds that cover several.
            ("civil", "civil-20261227-W01-D07-ALL-review", True),
            ("civil", "civil-20261227-W01-D07-ALL-mock", True),
            ("civil", "civil-20261227-W01-D07-ALL-exam", True),
            ("civil", "civil-20261227-W01-D07-ALL", False),
            ("civil", "civil-20261227-W01-00-ALL-weekly", False),
            ("cs", "cs-20261227-W01-D07-ALL-mock", False),
            ("cs", "cs-20261227-W01-D05-experiment", True),
            ("cs", "cs-20261227-W01-D05-LAW", False),
            ("ai", "ai-20261227-EW01-D01", True),
            ("english", "english-20261227-W01-D05-other", False),
        ):
            row = f"{job}-20261227-0700-am"
            _, notes = find(tabs([(row, "1")], [(row, key, url(DOCS[0]))]), job)
            self.assertEqual(None if good else "bad_note_key", notes[0]["invalid"], key)

    def test_a_wrong_row_does_not_stop_the_others(self):
        good = (ROUND, NOTE, url(DOCS[0]))
        for row, problem, invalid in (
            ((ROUND, "civil-20261227-W01-D05-KOR", "없음"), "", "bad_url"),
            ((ROUND, "한글", url(DOCS[1])), "bad_note_key", None),
            (("civil-20261227", NOTE, url(DOCS[1])), "bad_run_key", None),
            (("cs-20261227-0700-am", NOTE, url(DOCS[1])), "bad_run_key", None),
        ):
            count = "1" if problem == "bad_run_key" else "2"
            told, notes = find(tabs([(ROUND, count)], [good, row]))
            self.assertEqual(problem, told, row)
            self.assertIsNone(notes[0]["invalid"])
            self.assertEqual(
                [invalid] if invalid else [], [n["invalid"] for n in notes[1:]]
            )
        _, [note] = find(tabs([(ROUND, "2")], [good, (ROUND, NOTE, url(DOCS[1]))]))
        self.assertEqual("key_twice", note["invalid"], "nobody can tell which counts")

    def test_one_document_is_one_note(self):
        other, again = "civil-20261227-W01-D05-KOR", f"{ROUND}-r2"
        # Two rows of one round: nobody can tell which is right, so neither goes.
        rows = [(ROUND, NOTE, url(DOCS[0])), (ROUND, other, url(DOCS[0]))]
        _, notes = find(tabs([(ROUND, "2")], rows))
        self.assertEqual(["doc_twice"] * 2, [n["invalid"] for n in notes])
        # Another round that names it again adds nothing. The first round stays.
        rows = [(ROUND, NOTE, url(DOCS[0])), (again, NOTE, url(DOCS[0]))]
        _, notes = find(tabs([(ROUND, "1"), (again, "1")], rows))
        self.assertEqual([None, "doc_twice"], [n["invalid"] for n in notes])

        # Nor does it go when the first one is not finished, or has a key of another name.
        for first, problem in ((again, ""), ("eng-20261227-0700-am", "bad_run_key")):
            rows = [(first, NOTE, url(DOCS[0])), (ROUND, NOTE, url(DOCS[0]))]
            told, notes = find(tabs([(ROUND, "1")], rows))
            self.assertEqual((problem, "doc_twice"), (told, notes[-1]["invalid"]))

    def test_only_a_repeat_may_name_a_note_again(self):
        repeat, extra = f"{ROUND}-r2", "civil-20261227-2100-adhoc"
        for second, invalid in ((repeat, None), (extra, "key_twice")):
            rows = [(ROUND, NOTE, url(DOCS[0])), (second, NOTE, url(DOCS[1]))]
            _, notes = find(tabs([(ROUND, "1"), (second, "1")], rows))
            self.assertEqual([invalid] * 2, [n["invalid"] for n in notes], second)

    def test_a_round_with_another_count_is_not_sent_at_all(self):
        other, late = "civil-20261227-W01-D05-KOR", "civil-20261227-2100-adhoc"
        rows = [
            (ROUND, NOTE, url(DOCS[0])),
            (ROUND, other, url(DOCS[1])),
            (late, "civil-20261227-W01-00-LAW-weekly", url(DOCS[2])),
        ]
        for count in ("3", "1", "0", "", "둘"):
            problem, notes = find(tabs([(ROUND, count), (late, "1")], rows))
            self.assertEqual("", problem)
            self.assertEqual(
                ["bad_count", "bad_count", None], [n["invalid"] for n in notes], count
            )
        # Without any row there is no note to tell it.
        self.assertEqual(("bad_count", []), find(tabs([(ROUND, "1")], [])))
        self.assertEqual(("", []), find(tabs([(ROUND, "0")], [])))

    def test_a_round_of_another_name_is_told_only_with_notes(self):
        for key, count, problem in (
            ("eng-20261227-0700-am", "0", ""),
            ("eng-20261227-0700-am", "1", "bad_run_key"),
            ("eng-20261227-0700-am", "", ""),
            ("eng-20261225-0700-am", "4", ""),
            ("english-20261227-0700-am", "2", "bad_count"),
            ("civil-20261227-0700-am", "2", "bad_run_key"),
        ):
            log = [("english-20261227-0600-am", "0"), (key, count)]
            self.assertEqual((problem, []), find(tabs(log, []), "english"), key)
        # Its rows in the list are told too, but not those from before the first day.
        for day, problem in (("20261227", "bad_run_key"), ("20261225", "")):
            row = (f"eng-{day}-0700-am", f"english-{day}-W01-D05", url(DOCS[0]))
            self.assertEqual((problem, []), find(tabs([], [row]), "english"))

    def test_a_tracker_that_cannot_be_read_says_nothing_about_its_notes(self):
        renamed = tabs([], [], head=["회차 키", "키", "제목", "노트 URL"])
        for answer, problem in (
            ({"statusCode": 400, "body": {}}, "no_tab"),
            ({"statusCode": 403, "body": {}}, "read_403"),
            ({"error": "timeout"}, "read_no_answer"),
            ({"statusCode": 200, "body": {}}, "read_200"),
            ({"statusCode": 200, "body": {"valueRanges": [{}, {}]}}, "columns_changed"),
            (renamed, "columns_changed"),
        ):
            self.assertEqual((problem, None), find(answer))
        # The answers keep the order of the trackers.
        trackers = {"Trackers": [{"job_id": "ai"}, {"job_id": "civil"}]}
        good = tabs([(ROUND, "1")], [(ROUND, NOTE, url(DOCS[0]))])
        out = run("Find Notes", [{"statusCode": 500}, good], trackers)
        self.assertEqual(
            [("ai", "read_500"), ("civil", "")],
            [(o["job_id"], o["problem"]) for o in out],
        )


class OneNote(unittest.TestCase):
    def check(self, text, title="W01-D05 행정법", verdict="", error="", **change):
        note = {"report_id": "n1", "job_id": "civil", "run_key": ROUND}
        note |= {"note_key": NOTE, "doc_id": DOCS[0], "export_sha256": None, **change}
        item = {"report": note, "modified": "m", "text": text, "sha256": sha(text)}
        refs = {"Get Info": [{"statusCode": 200, "body": {**INFO, "name": title}}]}
        [out] = run("Check Text", [{**item, "verdict": verdict, "error": error}], refs)
        return out

    def test_the_payload_is_what_the_gateway_takes(self):
        text = RUN + "본문"
        self.assertEqual(
            {
                "run_id": ROUND,
                "note_key": NOTE,
                "title": "W01-D05 행정법",
                "doc_id": DOCS[0],
                "doc_modified": "m",
                "sha256": sha(text),
                "source_url": url(DOCS[0]),
                "content": text,
            },
            self.check(text, title=" W01-D05 행정법 ")["payload"],
        )

    def test_what_is_not_sent(self):
        text = RUN + "본문"
        for change, verdict, error in (
            ({"title": "[예정] W01-D05"}, "wait", "planned"),
            (
                {"title": "[예정] x", "verdict": "again", "error": "doc_empty"},
                "wait",
                "planned",
            ),
            (
                {"title": "[예정] x", "verdict": "down", "error": "drive_500"},
                "down",
                "drive_500",
            ),
            ({"verdict": "again", "error": "doc_empty"}, "again", "doc_empty"),
            ({"title": ""}, "refused", "bad_title"),
            ({"title": "가" * 201}, "refused", "bad_title"),
            ({"export_sha256": sha(text)}, "final", ""),
            ({"export_sha256": sha(text), "answer": "duplicate"}, "final", ""),
        ):
            out = self.check(text, **change)
            self.assertEqual(
                (False, None, verdict, error),
                (out["send"], out["payload"], out["verdict"], out["error"]),
            )
        for body, error in (
            ("본문", "no_run_id"),
            (f"run_id: {ROUND}-r2\n", "wrong_run_id"),
            (RUN + "가" * 400_000, "too_large"),
        ):
            self.assertEqual(("refused", error), tuple(self.check(body).values())[-2:])

    def test_a_held_note_is_sent_again_with_the_same_text(self):
        # Only its title may have changed, and the Gateway looks at the title too.
        text = RUN + "본문"
        self.assertTrue(
            self.check(text, export_sha256=sha(text), answer="held")["send"]
        )

    def test_an_archived_note_stops_here(self):
        refs = {
            "Due Reports": [{"export_state": "new", "doc_id": DOCS[0]}],
            "List Folders": [{"statusCode": 200, "body": {"files": FOLDERS}}],
        }
        for parent, error in (("month", ""), ("old", "archived")):
            answer = {"statusCode": 200, "body": {**INFO, "parents": [parent]}}
            self.assertEqual(error, run("Check Info", [answer], refs)[0]["error"])


class PersonalReports(unittest.TestCase):
    def find(self, rows, job="brief", **change):
        head = change.get("head", ["회차 키", "시간대", "건수", "보고서 URL"])
        values = [head, *([key, "am", count, link] for key, count, link in rows)]
        body = {"valueRanges": [{"values": values}]}
        answer = change.get("answer", {"statusCode": 200, "body": body})
        refs = {"Trackers": [{"job_id": job}]}
        [out] = run("Find Notes", [answer], refs, nodes=PERSONAL_NODES)
        return out["problem"], json.loads(out["notes"]) if out["notes"] else None

    def test_no_briefing_and_no_title_can_come_from_this_flow(self):
        self.assertFalse(PERSONAL["active"])
        kinds = {n["type"].rsplit(".", 1)[1] for n in PERSONAL["nodes"]}
        self.assertFalse(kinds & {"telegram", "emailSend", "slack", "gmail"})
        queries = " ".join(n["parameters"].get("query", "") for n in PERSONAL["nodes"])
        self.assertNotIn("general_mail", queries)
        self.assertNotIn("drive_briefing", queries)
        self.assertEqual(5, queries.count("vault_note."))
        self.assertEqual(3, queries.count("'personal'"))
        self.assertNotIn(
            "name",
            PERSONAL_NODES["Get Info"]["parameters"]["url"]
            .split("fields=")[1]
            .split("&")[0],
        )
        self.assertIn(
            "/v1/drive-exports", PERSONAL_NODES["Submit"]["parameters"]["url"]
        )
        self.assertNotIn(
            "%EB%85%B8%ED%8A%B8", PERSONAL_NODES["Read Tabs"]["parameters"]["url"]
        )
        self.assertNotRegex(json.dumps(PERSONAL), r"/d/[A-Za-z0-9_-]{20,}")

    def test_each_time_of_the_jobs_lies_in_a_window(self):
        rules = PERSONAL_NODES["In The Windows"]["parameters"]["rule"]["interval"]
        self.assertEqual(
            {
                "8-58/10 7-10 * * *",
                "8-58/10 13-14 * * *",
                "8-58/10 19-20 * * *",
                "8-18/10 23 * * *",
            },
            {rule["expression"] for rule in rules},
        )

    def test_only_the_rounds_of_the_job_are_taken(self):
        for job, key, taken in (
            ("brief", "brief-20261230-0710-am", True),
            ("brief", "brief-20261230-0710-am-r2", True),
            ("brief", "brief-20261230-0710-am-r1", False),
            ("brief", "brief-20261230-0800-am", False),
            ("brief", "brief-20261232-0710-am", False),
            ("brief", "2026-12-28_0710", False),
            ("brief", "subscription-20261230-0710-am", False),
            ("brief", "daily-review-20261230-2000-night", False),
            ("daily-review", "daily-review-20261230-2000-night", True),
            ("weekly-review", "weekly-review-20270103-2100-night-r3", True),
        ):
            problem, notes = self.find([(key, "3", url(DOCS[0]))], job)
            self.assertEqual("", problem, "another row is no failure")
            self.assertEqual([key] if taken else [], [n["run_key"] for n in notes], key)

    def test_a_round_without_a_document_is_normal_only_with_0(self):
        run_id = "brief-20261230-0710-am"
        self.assertEqual(("", []), self.find([(run_id, "0", "")]))
        self.assertEqual(("", []), self.find([(run_id, "", "")]), "not finished")
        for count, link, invalid in (
            ("3", "", "bad_url"),
            ("0", "없음", "bad_url"),
            ("0", url(DOCS[0]), None),
        ):
            _, [note] = self.find([(run_id, count, link)])
            self.assertEqual(invalid, note["invalid"], (count, link))

    def test_a_key_or_a_document_that_stands_twice_is_held_back(self):
        run_id = "brief-20261230-0710-am"
        rows = [(run_id, "1", url(DOCS[0])), (run_id, "1", url(DOCS[1]))]
        self.assertEqual(["key_twice"], [n["invalid"] for n in self.find(rows)[1]])
        # An old row owns its document too, although it is never sent itself.
        rows = [("2026-12-29_0710", "1", url(DOCS[0])), (run_id, "1", url(DOCS[0]))]
        self.assertEqual(["doc_twice"], [n["invalid"] for n in self.find(rows)[1]])

    def test_a_tracker_that_cannot_be_read_is_told(self):
        for answer, problem in (
            ({"statusCode": 400}, "no_tab"),
            ({"statusCode": 403}, "read_403"),
            ({"error": "x"}, "read_no_answer"),
        ):
            self.assertEqual((problem, None), self.find([], answer=answer))
        found = self.find([], head=["회차 키", "건수", "주소"])
        self.assertEqual(("columns_changed", None), found)

    def test_the_payload_has_the_one_bundle_and_no_title(self):
        for job in ("brief", "daily-review", "weekly-review"):
            run_id = f"{job}-20261230-0710-am"
            text = f"run_id: {run_id}\n본문"
            note = {
                "job_id": job,
                "run_key": run_id,
                "doc_id": DOCS[0],
                "export_sha256": None,
            }
            item = {"report": note, "modified": "m", "text": text, "sha256": sha(text)}
            item |= {"verdict": "", "error": ""}
            [out] = run("Check Text", [item], nodes=PERSONAL_NODES)
            self.assertEqual(
                {
                    "run_id": run_id,
                    "bundle": "R-Personal-Briefing",
                    "doc_id": DOCS[0],
                    "doc_modified": "m",
                    "source_url": url(DOCS[0]),
                    "sha256": sha(text),
                    "content": text,
                },
                out["payload"],
            )
            [out] = run("Check Text", [{**item, "text": "본문"}], nodes=PERSONAL_NODES)
            self.assertEqual("no_run_id", out["error"])


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class LedgerSql(PgCase):
    def load(self, body):
        name = self.start_pg("study")
        ledger = (DIR / "notes.sql").read_text(encoding="utf-8")
        script = (
            "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
        )
        # Twice: the file may run again.
        script += ledger + ledger
        script += (
            "INSERT INTO vault_note.source (job_id, document_id, enabled) VALUES "
            f"('civil', '{DOCS[0]}', true), ('ai', '{DOCS[1]}', false);\n"
        )
        res, out = psql_markers(name, script + body)
        self.assertEqual(0, res.returncode, res.stderr[-1500:])
        return out

    @staticmethod
    def register(*notes, problem="", read=True):
        keys = ("run_key", "note_key", "doc_id", "invalid")
        given = json.dumps([dict(zip(keys, n, strict=True)) for n in notes])
        value = f"'{given}'" if read else "NULL"
        return (
            f"SELECT added FROM vault_note.register('civil', '{problem}', {value});\n"
        )

    @staticmethod
    def record(result, sha256="", error="", answer="", key=ROUND, doc=DOCS[2]):
        found = f"(SELECT report_id FROM vault_note.note WHERE run_key = '{key}')"
        return (
            f"SELECT state FROM vault_note.record({found}, '{key}', '{doc}', "
            f"'{result}', '{sha256}', 'm', '{error}', '{answer}');\n"
        )

    def test_a_note_from_the_list_to_the_answer(self):
        note, again = (ROUND, NOTE, DOCS[2], None), (f"{ROUND}-r2", NOTE, DOCS[3], None)
        due = "SELECT run_key FROM vault_note.due('study', 40);\n"
        state = "SELECT export_state, last_error FROM vault_note.note;\n"
        problems = "SELECT message FROM vault_note.problems('study');\n"
        out = self.load(
            "\\echo @SOURCES\nSELECT job_id FROM vault_note.sources('study');\n"
            + "\\echo @NEW\n"
            + self.register(again, note)
            + self.register(again, note)
            + due
            + "\\echo @UNREAD\n"
            + self.register(problem="read_500", read=False)
            + due
            + problems
            + "\\echo @GONE\n"
            + self.register(note)
            + due
            + "\\echo @WAIT\n"
            + "UPDATE vault_note.note SET export_since = now() - interval '1 day';\n"
            + self.record("wait", error="planned")
            + state
            + problems
            + "\\echo @DOWN\n"
            + self.record("down", error="gateway_503")
            + "UPDATE vault_note.note SET export_since = now() - interval '3 hours';\n"
            + problems
            + problems
            + "\\echo @SENT\n"
            + self.record("final", sha("a"), answer="accepted")
            + state
            + problems
            + self.register()
            + "SELECT count(*) FROM vault_note.note;\n"
            + "\\echo @HELD\n"
            + self.register(note)
            + "SELECT answer, doc_modified FROM vault_note.due('study', 40);\n"
            + self.record("final", sha("a"), answer="held")
            + "SELECT answer, doc_modified FROM vault_note.due('study', 40);\n"
            + self.record("final", sha("a"), answer="accepted")
            # A round whose count is wrong later keeps the notes that were delivered.
            + self.register(
                (ROUND, NOTE, DOCS[2], "bad_count"), (ROUND, "x", DOCS[4], "bad_count")
            )
            + "SELECT note_key, export_state, last_error FROM vault_note.note ORDER BY 1;\n"
            + self.register(note)
            + self.record("same")
            + "\\echo @LATER\n"
            + "UPDATE vault_note.note SET created_at = now() - interval '8 days';\n"
            + due
            + "UPDATE vault_note.note SET answer = 'held';\n"
            + due
            + problems
        )
        self.assertEqual(["civil"], out["SOURCES"], "a tracker is off until enabled")
        self.assertEqual(["2", "0", ROUND, f"{ROUND}-r2"], out["NEW"])
        self.assertEqual(
            ["0", ROUND, f"{ROUND}-r2"], out["UNREAD"], "and nothing is told"
        )
        self.assertEqual(["0", ROUND], out["GONE"])
        self.assertEqual(["new", "new|planned"], out["WAIT"], "no failure, never late")
        self.assertEqual(
            ["retry", "VAULT_RELAY late gateway_503"], out["DOWN"], "told once"
        )
        self.assertEqual(["done", "done|", "0", "1"], out["SENT"])
        held = f"VAULT_RELAY {ROUND}/{NOTE} held"
        self.assertEqual(
            [
                "0",
                "accepted|m",
                "done",
                "held|",
                "done",
                "1",
                f"{NOTE}|done|",
                "x|failed|bad_count",
                "0",
                "done",
            ],
            out["HELD"],
            "a held note is looked at in every run",
        )
        self.assertEqual([ROUND, held], out["LATER"], "only a held one is due and told")

    def test_a_late_correction_survives_an_outage_of_the_gateway(self):
        due = "SELECT run_key FROM vault_note.due('study', 40);\n"
        out = self.load(
            self.register((ROUND, NOTE, DOCS[2], None))
            + self.record("final", sha("a"), answer="accepted")
            + "UPDATE vault_note.note SET created_at = now() - interval '8 days', "
            "checked_at = now() - interval '2 days', looked_at = now() - interval '2 days';\n"
            + "\\echo @LAST\n"
            + due
            # A row from before the column has only the other time.
            + "UPDATE vault_note.note SET looked_at = NULL;\n"
            + due
            + "\\echo @DOWN\n"
            + self.record("down", error="gateway_503")
            + due
            + "\\echo @OLD\n"
            + "UPDATE vault_note.note SET created_at = created_at - interval '30 days';\n"
            + due
            + "UPDATE vault_note.note SET created_at = created_at + interval '30 days';\n"
            + "\\echo @UP\n"
            + self.record("same")
            + due
        )
        self.assertEqual([ROUND, ROUND], out["LAST"], "one last look after the days")
        self.assertEqual(["done", ROUND], out["DOWN"], "not given up")
        self.assertEqual([], out["OLD"], "but not for ever")
        self.assertEqual(["done"], out["UP"], "and then it is over")

    def test_a_contradiction_also_stops_corrections_until_it_is_mended(self):
        due = "SELECT run_key FROM vault_note.due('study', 40);\n"
        problems = "SELECT message FROM vault_note.problems('study');\n"
        note = (ROUND, NOTE, DOCS[2], None)
        wrong = (ROUND, NOTE, DOCS[2], "bad_count")
        old = "UPDATE vault_note.note SET created_at = now() - interval '40 days';\n"
        out = self.load(
            self.register(note)
            + self.record("final", sha("a"), answer="accepted")
            + old
            + "\\echo @QUIET\n"
            + due
            + "\\echo @WRONG\n"
            + self.register(wrong)
            + due
            + "SELECT export_state, export_sha256 = '"
            + sha("a")
            + "' FROM vault_note.note;\n"
            + problems
            + "\\echo @MENDED\n"
            + self.register(note)
            + due
            + self.record("down", error="gateway_503")
            + due
            + self.record("same")
            + due
            + problems
        )
        self.assertEqual([], out["QUIET"], "old and delivered")
        told = f"VAULT_RELAY {ROUND}/{NOTE} bad_count"
        self.assertEqual(["0", "done|t", told], out["WRONG"], "kept, but not looked at")
        self.assertEqual(
            ["0", ROUND, "done", ROUND, "done"], out["MENDED"], "looked at once more"
        )

    def test_a_row_without_its_round_is_told_after_the_second_run(self):
        problems = "SELECT message FROM vault_note.problems('study');\n"
        row = (ROUND, NOTE, DOCS[2], "no_round")
        out = self.load(
            "\\echo @FRESH\n"
            + self.register(row)
            + problems
            + "UPDATE vault_note.note SET export_since = now() - interval '1 hour';\n"
            + "\\echo @LEFT\n"
            + self.register(row)
            + problems
            + "\\echo @FINISHED\n"
            + self.register((ROUND, NOTE, DOCS[2], None))
            + problems
            + "SELECT run_key FROM vault_note.due('study', 40);\n"
        )
        self.assertEqual(["1"], out["FRESH"], "the round log is written last")
        self.assertEqual(["0", f"VAULT_RELAY {ROUND}/{NOTE} no_round"], out["LEFT"])
        self.assertEqual(["1", ROUND], out["FINISHED"])

    def test_the_two_kinds_see_nothing_of_each_other(self):
        run_id = "brief-20261230-0710-am"
        note = json.dumps(
            [
                {
                    "run_key": run_id,
                    "note_key": "report",
                    "doc_id": None,
                    "invalid": "bad_url",
                }
            ]
        )
        good = json.dumps(
            [
                {
                    "run_key": f"{run_id}-r2",
                    "note_key": "report",
                    "doc_id": DOCS[3],
                    "invalid": None,
                }
            ]
        )
        both = "".join(
            f"SELECT '{kind}', job_id FROM vault_note.sources('{kind}');\n"
            f"SELECT '{kind}', run_key FROM vault_note.due('{kind}', 40);\n"
            f"SELECT '{kind}', message FROM vault_note.problems('{kind}');\n"
            for kind in ("study", "personal")
        )
        out = self.load(
            "INSERT INTO vault_note.source (job_id, document_id, enabled) VALUES "
            f"('brief', '{DOCS[4]}', true), ('daily-review', '{DOCS[5]}', false);\n"
            + self.register((ROUND, NOTE, DOCS[2], None))
            + "\\echo @WRONG\n"
            + f"SELECT added FROM vault_note.register('brief', '', '{note}');\n"
            + both
            + "\\echo @GOOD\n"
            + f"SELECT added FROM vault_note.register('brief', '', '{good}');\n"
            + both
        )
        study = ["study|civil", f"study|{ROUND}"]
        told = f"personal|VAULT_RELAY {run_id} bad_url"
        self.assertEqual(["1", *study, "personal|brief", told], out["WRONG"])
        self.assertEqual(
            ["1", *study, "personal|brief", f"personal|{run_id}-r2"], out["GOOD"]
        )

    def test_a_failure_is_told_once_a_day_and_ends_with_a_mended_row(self):
        problems = "SELECT message FROM vault_note.problems('study');\n"
        wrong = (ROUND, NOTE, None, "bad_url")
        out = self.load(
            "\\echo @WRONG\n"
            + self.register(wrong, problem="bad_count")
            + "SELECT count(*) FROM vault_note.due('study', 40);\n"
            + problems
            + problems
            + "UPDATE vault_note.told SET at = now() - interval '1 day';\n"
            + problems
            + "\\echo @MENDED\n"
            + self.register((ROUND, NOTE, DOCS[2], None))
            + problems
            + self.record("refused", error="no_run_id")
            + problems
            + "\\echo @AGAIN\n"
            + self.register((ROUND, NOTE, DOCS[3], None))
            + "SELECT export_state, last_error FROM vault_note.note;\n"
            + self.record("again", error="doc_empty", doc=DOCS[3]) * 7
            + "\\echo @OUTAGE\n"
            + self.register(problem="read_500", read=False)
            + "UPDATE vault_note.source SET problem_since = now() - interval '1 hour';\n"
            + self.register(problem="read_500", read=False)
            + problems
        )
        told = f"VAULT_RELAY civil bad_count / {ROUND}/{NOTE} bad_url"
        self.assertEqual(["1", "0", told, told], out["WRONG"])
        self.assertEqual(
            ["1", "failed", f"VAULT_RELAY {ROUND}/{NOTE} no_run_id"], out["MENDED"]
        )
        self.assertEqual(["1", "new|", *["retry"] * 6, "failed"], out["AGAIN"])
        [message] = out["OUTAGE"][2:]
        self.assertTrue(message.startswith("VAULT_RELAY civil read_500 / "), message)
        # The form that the shared error alert shows in full.
        for line in (told, message):
            self.assertRegex(line, re.compile(r"^VAULT_RELAY [\w:.,/ -]{1,1500}$"))


if __name__ == "__main__":
    unittest.main()
