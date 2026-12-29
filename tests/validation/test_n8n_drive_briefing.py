"""Drive briefing: rounds from the trackers, and missing rounds.

Static safety contract, the Code-node logic run in node with synthetic rows, and,
with HYHOME_INTEGRATION=1, the ledger SQL in a throwaway PostgreSQL without a
network. Nothing here reaches Google, Telegram, an SMTP server or HOME.
"""

import concurrent.futures
import datetime
import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

from tests.validation.test_n8n_research_mail import (
    INTEGRATION,
    RUNNER,
    PgCase,
    psql_markers,
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKLOADS = ROOT / "infra/07-workflow/n8n/workloads"
DIR = WORKLOADS / "drive-briefing"
ROUNDS, MISSING = "drive-briefing-rounds", "drive-briefing-missing"
WORLD, IT, BUSINESS = (
    "drive-world-news-briefing",
    "drive-it-news-briefing",
    "drive-business-ideas-briefing",
)
EMAIL, JOBS, MONEY = "drive-email-dev", "drive-jobs-briefing", "drive-money-briefing"
ALL = (WORLD, IT, BUSINESS, EMAIL, JOBS, MONEY)
SPAN = "수집대상_시간구간(KST)"
COUNT = "유효병합 신호수(K=m1+m2+m3)"
KST = datetime.timezone(datetime.timedelta(hours=9))


def load(name):
    return json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))


def node(flow, name):
    return next(n for n in load(flow)["nodes"] if n["name"] == name)


def run(flow, name, items, refs=None, index=0, now=None):
    """`now` sets the clock of the node, for what happens at a month start."""
    clock = f"Date.now = () => Date.parse('{now}');\n" if now else ""
    done = subprocess.run(
        [
            "node",
            "-e",
            RUNNER,
            clock + node(flow, name)["parameters"]["jsCode"],
            json.dumps(refs or {}, ensure_ascii=False),
            str(index),
        ],
        input=json.dumps(items),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)


REPORT = "https://docs.invalid/report"


def news_row(date, slot, span="2026-12-23 19:00 ~ 07:00", report=REPORT, title="제목"):
    """One item of the month tab of the world news."""
    return {
        "row_number": 2,
        "수집일": date,
        "시간대": slot,
        "수집 구간": span,
        "제목": title,
        "분석 보고서 URL": report,
    }


def it_rows(rows):
    """The IT news have the same columns, but another name for the report."""
    return [
        {("보고서 URL" if k == "분석 보고서 URL" else k): v for k, v in r.items()}
        for r in rows
    ]


def email_row(date, slot="오전", report=REPORT):
    return {
        "날짜": date,
        "시간대": slot,
        "수집 지정 구간(KST)": "x",
        "브리핑 제목": "제목",
        "분석 보고서 URL": report,
    }


def business_row(when, slot, count="8"):
    return {"탐색실행일시(KST)": when, "수집시간대_슬롯": slot, SPAN: "x", COUNT: count}


# The real log ends in a total row, and audits share the slot of a round.
BUSINESS_LOG = [
    business_row("2026-12-18 16:30", "T0_기간지정(커스텀구간)", "22"),
    business_row("2026-12-18 16:50", "T0_기간지정(커스텀구간)", "86"),
    business_row("2026-12-18 20:05", "T3_오후집중(12:00~18:00)", "0"),
    business_row("2026-12-23 07:30", "T1_오전정시(07:00~09:00)"),
    business_row("누적 합계 / 최신 탐색 회차", "최신: T1_오전정시(07:00~09:00)", "232"),
]


def jobs_log(report_id, count="1", slot="오전", link="보고서 제목"):
    return {
        "보고서ID": report_id,
        "수집일자": f"{report_id[4:8]}-{report_id[8:10]}-{report_id[10:12]}",
        "지정시간대": slot,
        "수집구간_시작": "x",
        "총신규건수": count,
        "분석보고서_링크": link,
    }


def money_log(report_id, count="2", link=REPORT):
    row = jobs_log(report_id)
    return {
        "보고서ID": report_id,
        "작성일자": row["수집일자"],
        "지정시간대": "오전",
        "수집지정구간_KST": "x",
        "신규수집건수": count,
        "보고서_문서링크": link,
    }


SUFFIXES = ("World", "IT", "Business", "Email", "Jobs", "Money")
NO_TAB = [{"error": {"message": "Sheet with name 01 not found"}}]


class Contract(unittest.TestCase):
    def test_committed_flows_are_the_generator_output(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(
                [sys.executable, str(DIR / "generate_flows.py"), out],
                check=True,
                capture_output=True,
            )
            for name in (ROUNDS, MISSING):
                self.assertEqual(
                    (pathlib.Path(out) / f"{name}.json").read_text(encoding="utf-8"),
                    (DIR / f"{name}.json").read_text(encoding="utf-8"),
                    name,
                )

    def test_inactive_without_credentials_ids_or_saved_execution_data(self):
        for name in (ROUNDS, MISSING):
            flow = load(name)
            self.assertFalse(flow["active"])
            self.assertEqual({}, flow["pinData"])
            self.assertEqual("Asia/Seoul", flow["settings"]["timezone"])
            self.assertEqual("none", flow["settings"]["saveDataErrorExecution"])
            self.assertEqual("none", flow["settings"]["saveDataSuccessExecution"])
            for n in flow["nodes"]:
                self.assertNotIn("credentials", n, n["name"])
                self.assertNotIn(
                    n["type"],
                    ("n8n-nodes-base.emailSend", "n8n-nodes-base.httpRequest"),
                )
                document = n["parameters"].get("documentId")
                if document:
                    self.assertRegex(document["value"], r"^=\{\{")
        for path in DIR.iterdir():
            if path.is_file():
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("docs.google.com/spreadsheets/d/", text, path.name)
                self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[a-z]{2,}", path.name)

    def test_the_sheet_nodes_only_read_as_a_service_account(self):
        for name in (ROUNDS, MISSING):
            for n in load(name)["nodes"]:
                if "googleSheets" not in n["type"]:
                    continue
                p = n["parameters"]
                self.assertEqual("serviceAccount", p["authentication"])
                self.assertEqual("read", p["operation"])
                self.assertTrue(n["alwaysOutputData"], n["name"])
                self.assertEqual("continueRegularOutput", n["onError"])

    def test_the_schedule_is_the_only_start(self):
        def crons(flow):
            return [
                interval["expression"]
                for n in load(flow)["nodes"]
                if n["type"].endswith("scheduleTrigger")
                for interval in n["parameters"]["rule"]["interval"]
            ]

        windows = ["5-55/10 7-10 * * *", "5-55/10 13-14 * * *", "5-55/10 19-20 * * *"]
        self.assertEqual([*windows, "5-15/10 23 * * *"], crons(ROUNDS))
        self.assertEqual(["47 8 * * *", "2 10,14,20 * * *"], crons(MISSING))
        for name in (ROUNDS, MISSING):
            starts = [n for n in load(name)["nodes"] if "Trigger" in n["type"]]
            self.assertEqual(1, len(starts), "a sheet trigger needs a file ID here")

    def test_every_job_has_its_own_message_node_and_ledger_entry(self):
        names = {n["name"] for n in load(ROUNDS)["nodes"]}
        rules = node(ROUNDS, "Route Job")["parameters"]["rules"]["values"]
        self.assertEqual(list(ALL), [r["outputKey"] for r in rules])
        self.assertEqual(6, len([n for n in names if n.startswith("Send Telegram (")]))
        ledger = (DIR / "ledger.sql").read_text(encoding="utf-8")
        for job in ALL:
            self.assertIn(f"'{job}'", ledger)

    def test_telegram_is_reached_only_through_the_ledger(self):
        for flow, claim in ((ROUNDS, "Prepare Round"), (MISSING, "Claim Missing")):
            into = {}
            for source, outs in load(flow)["connections"].items():
                for targets in outs["main"]:
                    for t in targets:
                        into.setdefault(t["node"], set()).add(source)
            for n in load(flow)["nodes"]:
                if n["type"] != "n8n-nodes-base.telegram":
                    continue
                self.assertFalse(n["retryOnFail"])
                seen, todo = set(), [n["name"]]
                while todo:
                    here = todo.pop()
                    if here in seen or here == claim:
                        continue
                    seen.add(here)
                    self.assertTrue(into.get(here), f"{n['name']} skips {claim}")
                    todo += into[here]

    def test_the_loop_returns_and_the_problem_check_comes_last(self):
        flow = load(ROUNDS)
        links = {
            (source, i): [t["node"] for t in targets]
            for source, outs in flow["connections"].items()
            for i, targets in enumerate(outs["main"])
        }
        loop = "Loop Over Rounds"
        self.assertEqual([], links[(loop, 0)])
        self.assertEqual(["Item Tabs"], links[(loop, 1)])
        self.assertEqual([loop], links[("Route Job", 6)], "nothing to send")
        self.assertEqual([loop], links[("Record Telegram", 0)])
        # n8n finishes the branch that is drawn higher before it starts the next.
        after = links[("Register Rounds", 0)]
        height = {n["name"]: n["position"][1] for n in flow["nodes"]}
        self.assertEqual({"Open Rounds", "Read Round Log (World)"}, set(after))
        # The briefings go out first, whatever the round log holds.
        self.assertLess(height["Open Rounds"], height["Read Round Log (World)"])
        self.assertEqual(["Run Problems"], links[("Register Reports", 0)])

    def test_sql_values_are_bound_never_interpolated(self):
        for name in (ROUNDS, MISSING):
            for n in load(name)["nodes"]:
                if n["type"] == "n8n-nodes-base.postgres":
                    self.assertNotIn("{{", n["parameters"]["query"], n["name"])


class FindRounds(unittest.TestCase):
    def find(self, world=None, it=None, business=None, email=None, jobs=None, **more):
        now = more.pop("now", None)
        read = {"World": world, "IT": it, "Business": business, "Email": email}
        read |= {"Jobs": more.get("job_log"), "Money": more.get("money")}
        refs = {f"Read Log ({k})": [{}] if v is None else v for k, v in read.items()}
        jobs = jobs or ALL
        refs["Sources"] = [{"job_id": j} for j in jobs]
        out = run(ROUNDS, "Find Rounds", [], refs, now=now)["ok"]
        return {
            o["job_id"]: (o["read_ok"], o["problem"], json.loads(o["rounds"]))
            for o in out
        }

    def test_total_custom_and_audit_rows_are_no_round(self):
        ok, problem, rounds = self.find(business=BUSINESS_LOG)[BUSINESS]
        self.assertEqual((True, ""), (ok, problem))
        self.assertEqual(
            [
                {"date": "2026-12-18", "slot": "t3", "count": 0, "record": "empty"},
                {"date": "2026-12-23", "slot": "t1", "count": 8, "record": None},
            ],
            rounds,
            "a log row has no `complete`: it is written last",
        )

    def test_a_month_tab_is_counted_by_date_and_slot(self):
        rows = [
            *[news_row("2026-12-24", "오전")] * 3,
            news_row("2026. 12. 24", "수시"),
            news_row("2026-12-24", "오후", title=" "),
            news_row("", ""),
        ]
        am = {"date": "2026-12-24", "slot": "am", "count": 3, "record": None}
        found = self.find(world=rows, it=it_rows(rows), email=[email_row("2026-12-24")])
        for job in (WORLD, IT):
            self.assertEqual(
                [
                    {**am, "complete": True},
                    {**am, "slot": "adhoc", "count": 1, "complete": True},
                ],
                found[job][2],
                "a row without a title is no item",
            )
        self.assertEqual([{**am, "count": 1, "complete": True}], found[EMAIL][2])

    def test_a_round_is_complete_when_every_row_names_the_report(self):
        for reports, complete in (
            ((REPORT, REPORT), True),
            ((REPORT, ""), False),
            (("", REPORT), False),
            (("열기", REPORT), False),
        ):
            with self.subTest(reports=reports):
                rows = [news_row("2026-12-24", "오전", report=r) for r in reports]
                found = self.find(it=it_rows(rows))[IT][2][0]
                self.assertEqual(complete, found["complete"])

    def test_a_slot_has_an_old_and_a_new_name(self):
        # A tab can hold both, and a renamed row must not become a second round.
        rows = [news_row("2026-12-23", s) for s in ("오전", "am", "야간", "night")]
        found = self.find(world=rows)[WORLD][2]
        self.assertEqual(
            [("am", 2), ("night", 2)], [(r["slot"], r["count"]) for r in found]
        )
        for name in ("T1_오전정시(07:00~09:00)", "오전", "am"):
            row = business_row("2026-12-23 07:30", name)
            _, problem, found = self.find(business=[row])[BUSINESS]
            self.assertEqual(("", ["t1"]), (problem, [r["slot"] for r in found]), name)

    def test_the_own_log_starts_no_extra_business_run(self):
        for name in ("수시", "adhoc", "T0_기간지정"):
            row = business_row("2026-12-23 22:17", name)
            self.assertEqual((True, "", []), self.find(business=[row])[BUSINESS], name)

    def test_a_marked_backfill_is_only_recorded(self):
        rows = [
            news_row("2026-12-24", "오전", span="[소급] 2026-12-23 19:00 ~ 07:00"),
            news_row("2026-12-24", "오후", span="[시범] 2026-12-24 07:00 ~ 13:00"),
            news_row("2026-12-24", "야간"),
        ]
        self.assertEqual(
            [("am", "backfilled"), ("pm", "backfilled"), ("night", None)],
            [(r["slot"], r["record"]) for r in self.find(world=rows)[WORLD][2]],
        )
        log = [{**business_row("2026-12-24 07:30", "T1_오전"), SPAN: "[소급] x"}]
        rounds = self.find(business=log)[BUSINESS][2]
        self.assertEqual("backfilled", rounds[0]["record"])

    def test_a_marked_row_does_not_silence_the_other_rows_of_its_round(self):
        marked = news_row("2026-12-24", "수시", span="[소급] x")
        plain = news_row("2026-12-24", "수시")
        for rows in ([marked, plain], [plain, marked]):
            got = self.find(world=rows)[WORLD][2]
            self.assertEqual([(2, None)], [(r["count"], r["record"]) for r in got])

    def test_an_unreadable_or_changed_tab_is_a_problem_and_no_empty_day(self):
        renamed = [{"날짜": "2026-12-24", "시간대": "오전"}]
        no_report = [
            {k: v for k, v in email_row("2026-12-24").items() if "보고서" not in k}
        ]
        found = self.find(world=[{"error": "403"}], it=renamed, email=no_report)
        self.assertEqual((False, "read_failed", []), found[WORLD])
        self.assertEqual((False, "columns_changed", []), found[IT])
        self.assertEqual((False, "columns_changed", []), found[EMAIL])
        self.assertEqual((True, "", []), found[BUSINESS], "an empty tab is fine")

    def test_a_bad_row_is_told_and_does_not_stop_the_others(self):
        today = str(datetime.datetime.now(KST).date())
        rows = [news_row("2026-13-45", "오전"), news_row(today, "오전")]
        ok, problem, rounds = self.find(world=rows)[WORLD]
        self.assertEqual((True, "bad_date", 1), (ok, problem, len(rounds)))
        self.assertEqual(
            "unknown_slot", self.find(world=[news_row(today, "심야")])[WORLD][1]
        )
        for row in (
            news_row(today, ""),
            news_row("", "오전"),
            news_row("0001-01-01", "오전"),
        ):
            with self.subTest(row=row):
                problem = self.find(world=[row])[WORLD][1]
                self.assertIn(problem, ("unknown_slot", "bad_date"), "an item is lost")
        blank = self.find(business=[business_row("", "T1_오전")])[BUSINESS]
        self.assertEqual((True, "", []), blank, "a prefilled slot is no round")
        old = [business_row("2026-01-02", "심야"), business_row("2026-13-45", "T1")]
        found = self.find(business=[*old, *[business_row("", "")] * 10])[BUSINESS]
        self.assertEqual((True, "", []), found, "one old row must not fail every run")
        for slot, key in (("새벽", "dawn"), ("종일", "day")):
            found = self.find(it=it_rows([news_row(today, slot)]))[IT]
            self.assertEqual(("", key), (found[1], found[2][0]["slot"]))

    def test_only_a_plain_zero_or_blank_count_is_empty(self):
        for text, count, record in (
            ("0건", 0, "empty"),
            ("", 0, "empty"),
            ("12건 (신규 5)", 12, None),
            ("1,204건", 1204, None),
            ("약 5건", 0, None),
            ("99999999999", 999999, None),
        ):
            with self.subTest(text=text):
                log = [business_row("2026-12-24 07:30", "T1_오전", text)]
                got = self.find(business=log)[BUSINESS][2][0]
                self.assertEqual((count, record), (got["count"], got["record"]))

    def test_an_audit_row_does_not_hide_the_round_of_its_slot(self):
        log = [business_row("2026-12-24 07:30", "T1_오전", n) for n in ("0", "4", "9")]
        rounds = self.find(business=log)[BUSINESS][2]
        self.assertEqual([(4, None)], [(r["count"], r["record"]) for r in rounds])

    def test_a_report_id_names_each_round_of_a_day(self):
        log = [
            jobs_log("RPT-20261214-ALL", "33", "종일"),
            jobs_log("RPT-20261221-0800-SKIP", "0"),
            jobs_log("RPT-20261224-0800", "0"),
            jobs_log("RPT-20261224-2236", "4"),
        ]
        ok, problem, rounds = self.find(job_log=log)[JOBS]
        self.assertEqual((True, ""), (ok, problem))
        self.assertEqual(
            [
                ("2026-12-14", "hall", 33, None),
                ("2026-12-21", "h0800", 0, "empty"),
                ("2026-12-24", "h0800", 0, "empty"),
                ("2026-12-24", "h2236", 4, None),
            ],
            [(r["date"], r["slot"], r["count"], r["record"]) for r in rounds],
            "two morning rounds of one day stay apart",
        )
        again = [money_log("RPT-20261224-2251"), money_log("RPT-20261224-2251-r2")]
        found = self.find(money=again)[MONEY]
        self.assertEqual(1, len(found[2]), "a repeated run is the same round")
        self.assertEqual("h2251", found[2][0]["slot"])

    def test_a_report_id_that_does_not_fit_its_day_is_a_problem(self):
        today = str(datetime.datetime.now(KST).date())
        for report_id in ("RPT-20200101-0800", "RPT-1", ""):
            with self.subTest(report_id=report_id):
                log = [{**jobs_log("RPT-20261224-0800"), "수집일자": today}]
                log[0]["보고서ID"] = report_id
                found = self.find(job_log=log)[JOBS]
                self.assertEqual(("unknown_slot", []), found[1:])
        undated = [{**jobs_log("RPT-20261224-0800"), "수집일자": "어제"}]
        self.assertEqual(("bad_date", []), self.find(job_log=undated)[JOBS][1:])

    def test_a_month_tab_is_awaited_on_the_first_day_only(self):
        first, second = "2027-01-01T09:00:00+09:00", "2027-01-02T09:00:00+09:00"
        plain = [{"error": NO_TAB[0]["error"]["message"]}]
        found = self.find(world=NO_TAB, it=plain, business=NO_TAB, now=first)
        self.assertEqual((False, "", []), found[WORLD])
        self.assertEqual((False, "", []), found[IT])
        self.assertEqual("read_failed", found[BUSINESS][1], "its log always exists")
        found = self.find(world=NO_TAB, now=second)
        self.assertEqual((False, "read_failed", []), found[WORLD])
        found = self.find(world=[{"error": "403"}], now=first)
        self.assertEqual("read_failed", found[WORLD][1])

    def test_a_disabled_tracker_is_left_out(self):
        self.assertEqual([IT], list(self.find(jobs=(IT,))))


SPAN_OF_LOG = "[2026-12-24 08:00, 2026-12-25 08:00) KST"


class FindReports(unittest.TestCase):
    URL = "https://docs.google.com/document/d/synthetic-document-00{}/edit"

    def find(self, rows, job=JOBS):
        suffix = {JOBS: "Jobs", BUSINESS: "Business", WORLD: "World"}[job]
        refs = {"Sources": [{"job_id": job}], f"Read Round Log ({suffix})": rows}
        out = run(ROUNDS, "Find Reports", [], refs)["ok"][0]
        return out["problem"], json.loads(out["reports"])

    def row(self, key, n=1, **change):
        row = {"회차 키": key, "보고서 URL": self.URL.format(n), "시간대": "am"}
        row |= {"수집 구간": SPAN_OF_LOG, "건수": "1", "생성 구분": "정시"}
        return {**row, **change}

    def logged(self, rows, own, job=JOBS, clock="09:05", seeded=True):
        suffix = {JOBS: "Jobs", BUSINESS: "Business", WORLD: "World"}[job]
        refs = {"Sources": [{"job_id": job, "seeded": seeded}]}
        refs[f"Read Round Log ({suffix})"] = rows
        refs[f"Read Log ({suffix})"] = own
        now = f"2026-12-25T{clock}:00+09:00"
        out = run(ROUNDS, "Find Reports", [], refs, now=now)["ok"][0]
        return json.loads(out["rounds"])

    def test_the_morning_round_can_come_from_the_common_log(self):
        first = self.row("job-20261225-0730-am", 건수="3")
        others = [
            self.row("job-20261225-0730-am-r2", 건수="5"),
            self.row("job-20261225-0900-am", 건수="6"),
            self.row("job-20261225-0730-adhoc", 건수="7"),
            self.row("job-20261224-0800-am", 건수="2"),
        ]
        own = [jobs_log("RPT-20261224-0800")]
        new = {"date": "2026-12-25", "slot": "h0730", "count": 3, "record": None}
        # One round at most, or the ledger refuses the whole statement.
        self.assertEqual([new], self.logged([first, first, *others], own))
        self.assertEqual([], self.logged(others[:1] + others[2:], own))
        self.assertEqual([], self.logged([first], own, clock="08:55"), "too early")
        self.assertEqual([], self.logged([first], [{"error": "403"}]), "no guess")
        # A late round of the own log says nothing about the morning, an early one does.
        late = [*own, jobs_log("RPT-20261225-2236")]
        self.assertEqual([new], self.logged([first], late))
        self.assertEqual([], self.logged([first], [jobs_log("RPT-20261225-0800")]))
        # Neither does an early run of another slot, but a morning run without items does.
        dawn = jobs_log("RPT-20261225-0030", slot="새벽")
        skipped = jobs_log("RPT-20261225-0730-SKIP", "0")
        self.assertEqual([new], self.logged([first], [dawn]))
        self.assertEqual([], self.logged([first], [dawn, skipped]))
        unclear = jobs_log("RPT-20261225-0800", "약 5건")
        self.assertEqual([], self.logged([first], [unclear]), "no zero")

    def test_a_common_row_without_items_or_from_the_past_is_only_recorded(self):
        for change, record in (
            ({"건수": "0", "보고서 URL": ""}, "empty"),
            ({"건수": ""}, None),
            ({"건수": "약 5건", "보고서 URL": ""}, None),
            ({"건수": "3", "수집 구간": "[a, b) KST (소급 4소스)"}, None),
        ):
            row = {**self.row("job-20261225-0730-am"), **change}
            self.assertEqual(record, self.logged([row], [{}])[0]["record"], change)
        row = self.row("job-20261225-0730-am", 건수="3")
        for clock in ("08:05", "09:35"):
            first = self.logged([row], [{}], clock=clock, seeded=False)
            self.assertEqual(
                "history", first[0]["record"], "a first read sends nothing"
            )
        # A marked row is no morning round, and an unfinished one is awaited.
        real = self.row("job-20261225-0900-am", 건수="3")
        for change in ({"생성 구분": "소급"}, {"수집 구간": "[소급] x"}):
            found = self.logged([row | change, real], [{}])
            self.assertEqual(["h0900"], [r["slot"] for r in found], change)
        blank = {**row, "건수": "", "보고서 URL": ""}
        self.assertEqual([], self.logged([blank, real], [{}]), "one round a day")
        own = [{**jobs_log("RPT-20261225-0800"), "수집구간_시작": "[소급] x"}]
        self.assertEqual("h0730", self.logged([row], own)[0]["slot"])
        own = [{**jobs_log("RPT-20261225-0730"), "수집구간_시작": "x (소급)"}]
        self.assertEqual([], self.logged([row], own), "the own log knows this round")
        # A renamed column of the own log is no log without a morning.
        own = [
            {
                k: v
                for k, v in jobs_log("RPT-20261224-0800").items()
                if k != "총신규건수"
            }
        ]
        self.assertEqual([], self.logged([row], own, seeded=False))
        self.assertEqual([], self.logged([blank], [{}]), "not written yet")

    def test_the_business_round_of_the_common_log_is_t1(self):
        def log(slot, count="8"):
            return business_row("2026-12-25 07:30", slot, count)

        rows = [
            self.row("biz-20261225-0730-am", 건수="1") | {"보고서 URL": ""},
            self.row("biz-20261225-0900-am", 건수="2"),
            self.row("biz-20261225-1300-pm", 건수="3"),
        ]
        found = self.logged(rows, [log("T0_감사")], BUSINESS)
        self.assertEqual([("t1", 1)], [(r["slot"], r["count"]) for r in found])
        self.assertEqual([], self.logged(rows, [log("T1_오전")], BUSINESS))
        self.assertEqual([], self.logged(rows, [log("T1_오전", "0")], BUSINESS))
        # A month tab names its report itself and needs no second source.
        row = self.row("news-20261225-0700-am")
        self.assertEqual([], self.logged([row], [{}], WORLD))

    def test_an_extra_business_run_starts_a_briefing(self):
        # The own log names it T0, like old backfills and audits, so it starts nothing.
        own = [business_row("2026-12-25 22:17", "T0_기간지정(커스텀구간)", "3")]
        key = "biz-20261225-{}-adhoc"
        extra = self.row(key.format("2217"), 건수="3")
        new = {"date": "2026-12-25", "slot": "adhoc2217", "count": 3, "record": None}
        clock = {"clock": "23:05"}
        self.assertEqual([], self.logged([{}], own, BUSINESS, **clock))
        for own_log in (own, [{}], [{"error": "429"}]):
            found = self.logged([extra, extra], own_log, BUSINESS, **clock)
            self.assertEqual([new], found, "once, whatever the own log says")
        rows = [
            self.row(key.format("2217") + "-r2", 건수="1"),
            self.row(key.format("1500"), 건수="2") | {"생성 구분": "소급"},
            self.row(key.format("1600")) | {"건수": "", "보고서 URL": ""},
            self.row("biz-20261223-1700-adhoc", 건수="2"),
        ]
        self.assertEqual([], self.logged(rows, own, BUSINESS, **clock))
        empty = self.row(key.format("2217"), 건수="0")
        for row, seeded, record in ((empty, True, "empty"), (extra, False, "history")):
            found = self.logged([row], own, BUSINESS, seeded=seeded, **clock)
            self.assertEqual([record], [r["record"] for r in found])
        # A first read that lacks the own log is no first read.
        lost = self.logged([extra], [{"error": "429"}], BUSINESS, seeded=False, **clock)
        self.assertEqual([], lost)
        for count, problem in (("", ""), ("약 3건", "bad_extra_count")):
            row = extra | {"건수": count}
            self.assertEqual([], self.logged([row], own, BUSINESS, **clock))
            today = datetime.datetime.now(KST).strftime("%Y%m%d")
            row |= {"회차 키": f"biz-{today}-0001-adhoc"}
            self.assertEqual(problem, self.find([row], BUSINESS)[0])
        # Its report has the same slot, and other trackers have their own adhoc rounds.
        _, reports = self.find([extra], BUSINESS)
        self.assertEqual(["adhoc2217"], [r["slot"] for r in reports])
        jobs = self.row("job-20261225-2217-adhoc", 건수="3")
        self.assertEqual([], self.logged([jobs], [{}], **clock))

    def test_each_repeat_is_a_report_of_its_own(self):
        rows = [
            self.row("job-20261224-0800-am-r2", 2),
            self.row("job-20261224-0800-am", 1),
            self.row("job-20261225-0800-am", 3),
        ]
        problem, found = self.find(rows)
        self.assertEqual("", problem)
        self.assertEqual(
            [
                ("2026-12-24", "h0800", "job-20261224-0800-am-r2", 2),
                ("2026-12-24", "h0800", "job-20261224-0800-am", 1),
                ("2026-12-25", "h0800", "job-20261225-0800-am", 1),
            ],
            [(r["date"], r["slot"], r["run_key"], r["revision"]) for r in found],
        )
        self.assertEqual("synthetic-document-002", found[0]["doc_id"])
        self.assertEqual([None] * 3, [r["invalid"] for r in found])
        # A corrected row further down counts.
        fixed = self.row("job-20261225-0800-am", 4)
        found = self.find([*rows, fixed])[1]
        self.assertEqual("synthetic-document-004", found[2]["doc_id"])

    def test_a_row_that_breaks_the_rules_names_its_fault(self):
        good = "job-20261224-0800-am"
        for key, change, fault in (
            (good, {}, None),
            (good, {"시간대": "night"}, None),
            (good, {"수집 구간": "[소급] " + SPAN_OF_LOG}, None),
            (good, {"시간대": "오전"}, "bad_slot"),
            (good, {"시간대": ""}, "bad_slot"),
            (
                good,
                {"수집 구간": "2026-12-24 07:00 ~ 2026-12-24 13:00 KST"},
                "bad_span",
            ),
            (good, {"수집 구간": ""}, "bad_span"),
            (good, {"보고서 URL": "https://e.invalid/x"}, "bad_url"),
            ("job-20261224-0800-dawn", {}, "bad_key"),
            (good + "-r1", {}, "bad_key"),
        ):
            _, found = self.find([self.row(key, **change)])
            self.assertEqual([fault], [r["invalid"] for r in found], (key, change))
        row = self.row(good)
        del row["생성 구분"]
        self.assertEqual("bad_columns", self.find([row])[1][0]["invalid"])
        # A round and its extra run named one document on 2026-12-24.
        twice = [self.row(good), self.row("job-20261224-2236-adhoc")]
        found = self.find(twice)[1]
        self.assertEqual([None, "doc_twice"], [r["invalid"] for r in found])
        # A corrected row no longer holds the document that it named before.
        moved = [self.row(good), self.row(good, 2), self.row("job-20261224-2236-adhoc")]
        found = self.find(moved)[1]
        self.assertEqual([None, None], [r["invalid"] for r in found])

    def test_a_round_keeps_the_slot_of_its_briefing(self):
        for job, key, slot in (
            (BUSINESS, "biz-20261224-0730-am", "t1"),
            (WORLD, "news-20261224-1900-night", "night"),
        ):
            self.assertEqual(slot, self.find([self.row(key)], job)[1][0]["slot"])

    def test_a_key_keeps_a_slot_name_that_the_tabs_do_not_know(self):
        # The ledger refuses an empty slot, and that would stop every report.
        for name in ("dawn", "day", "t2"):
            _, found = self.find([self.row(f"news-20261226-0030-{name}")], WORLD)
            self.assertEqual([name], [r["slot"] for r in found])

    def test_two_rounds_of_one_slot_keep_both_reports(self):
        rows = [
            self.row("news-20261225-1630-adhoc", 2),
            self.row("news-20261225-1030-adhoc-r2", 1),
            self.row("news-20261225-0700-am", 3),
        ]
        _, found = self.find(rows, WORLD)
        self.assertEqual(
            {("adhoc1630", 1), ("adhoc", 2), ("am", 1)},
            {(r["slot"], r["revision"]) for r in found},
        )

    def test_an_old_bad_row_does_not_fail_every_run(self):
        good = [self.row(f"job-2026122{n}-0800-am") for n in range(5)]
        old = self.row("job-20260101-0800", 9)
        self.assertEqual("", self.find([old, *good])[0])
        link = self.row("job-20260101-0800-am", **{"보고서 URL": "https://e.invalid"})
        self.assertEqual("", self.find([link, *good])[0])

    def test_no_tab_and_no_report_wait_in_silence(self):
        gone = [{"error": "Sheet with name 회차 로그 not found"}]
        self.assertEqual(("", []), self.find(gone))
        self.assertEqual(("", []), self.find([{}]))
        row = {"회차 키": "job-20261225-0800-am", "보고서 URL": "신규 적격 0건"}
        self.assertEqual(("", []), self.find([row]))

    def test_what_cannot_be_used_is_told_and_stops_no_other(self):
        today = str(datetime.datetime.now(KST).date()).replace("-", "")
        good = self.row("job-20261225-0800-am")
        for bad, problem in (
            (self.row("RPT-0800"), "bad_run_key"),
            (self.row("job-20261399-0800-am"), "bad_run_key"),
            # The Gateway refuses these: a report ID, no real time, a repeat without a slot.
            (self.row(f"RPT-{today}-0800-am"), "bad_run_key"),
            (self.row(f"job-{today}-2460-am"), "bad_run_key"),
            (self.row(f"job-{today}-0800-r2"), "bad_run_key"),
            (self.row(f"{'j' * 61}-{today}-0800-am"), "bad_run_key"),
            (
                self.row(
                    f"job-{today}-0800-am",
                    **{"보고서 URL": "https://e.invalid/document/d/x"},
                ),
                "bad_report_url",
            ),
        ):
            found = self.find([bad, good])
            usable = [r for r in found[1] if r["invalid"] is None]
            self.assertEqual((problem, 1), (found[0], len(usable)))
        self.assertEqual("read_failed", self.find([{"error": "403"}])[0])
        self.assertEqual("columns_changed", self.find([{"키": "x"}])[0])


ROUND = {
    "round_id": "r1",
    "job_id": WORLD,
    "round_date": "2026-12-24",
    "slot": "am",
}


class BuildBriefing(unittest.TestCase):
    def build(self, rows, **change):
        logs = change.pop("logs", {})
        second = change.pop("second", None)
        refs = {
            "Open Rounds": [{"round_id": "r0"}, {**ROUND, **change}],
            "Item Tabs": [{"second": "tab" if second is not None else ""}],
            "Read Items": rows,
            "Read Second Tab": [{"unused": "x"}] if second is None else second,
            **logs,
        }
        return run(ROUNDS, "Build Briefing", rows, refs, index=1)["ok"][0]

    def row(self, title="제목", slot="오전", rank="보통", url="https://e.invalid/a"):
        return {
            "수집일": "2026-12-24",
            "시간대": slot,
            "제목": title,
            "핵심 요약": "요약",
            "원문 URL": url,
            "중요도": rank,
            "출처": "매체",
            "분석 보고서 URL": REPORT,
        }

    def test_the_report_link_comes_before_the_items(self):
        out = self.build([self.row()])
        mail = out["mail"]
        self.assertLess(mail.index(f"분석 보고서: {REPORT}"), mail.index("제목"))
        self.assertIn(f'📄 <a href="{REPORT}">분석 보고서 열기</a>', out["telegram"])
        for link in ("", "javascript:alert(1)"):
            out = self.build([{**self.row(), "분석 보고서 URL": link}])
            self.assertIn("분석 보고서: 아직 없음", out["mail"])
            self.assertNotIn("javascript", out["mail"] + out["telegram"])
        business = {
            "수집일": "2026-12-24",
            "수집시간대": "T1_오전",
            "아이템명 / 클러스터명": "아이템",
            "한줄피치 / Zero-PII 핵심가치": "",
            "원문_URL": "",
            "총점(/35)": "30",
            "검증상태": "",
        }
        out = self.build([business], job_id=BUSINESS, slot="t1")
        self.assertEqual(1, out["count"])
        self.assertNotIn("분석 보고서", out["mail"] + out["telegram"])

    def test_the_email_tracker_has_its_own_columns(self):
        row = {
            **email_row("2026-12-24"),
            "핵심 내용 요약(What)": "요약",
            "원문 URL": "https://mail.invalid/thread",
            "중요도": "높음",
            "발신자/매체": "레터",
            "분류": "보안",
            "기술·실무 시사점(Why It Matters)": "시사점 글",
        }
        out = self.build([row], job_id=EMAIL)
        self.assertEqual((1, "이메일 개발·IT"), (out["count"], out["label"]))
        self.assertIn(
            "[높음] 제목\n   핵심 내용: 요약\n   시사점: 시사점 글", out["mail"]
        )
        self.assertIn("   출처: 레터\n", out["mail"])

    def test_the_items_of_a_report_id_come_from_all_its_tabs(self):
        opened = {"job_id": JOBS, "document_id": "d", "month_tab": "2026-12"}
        tabs = run(ROUNDS, "Item Tabs", [opened])["ok"]
        # The node reads one tab for all its items, so there is one item only.
        self.assertEqual(1, len(tabs))
        self.assertTrue(tabs[0]["tab"] and tabs[0]["second"] != tabs[0]["tab"])
        tabs = run(ROUNDS, "Item Tabs", [{**opened, "job_id": WORLD}])["ok"]
        self.assertEqual([{"document_id": "d", "tab": "2026-12", "second": ""}], tabs)
        shared = {
            "회사": "회사",
            "근무지": "창원",
            "마감일": "2027-01-10",
            "등급": "A",
            "공고 URL": "https://e.invalid/job",
        }
        mine = {**shared, "연결보고서ID": "RPT-20261224-2236"}
        pay = "연 3,300만 원"
        hidden = {"이력서매칭·보완전략": pay, "전이강점·주의사항": pay}
        second = [{**mine, **hidden, "직무": "비개발", "T3_점수": "83"}]
        rows = [
            {**mine, "직무": "개발", "대표점수": "90"},
            {
                **mine,
                "직무": "아침",
                "대표점수": "",
                "연결보고서ID": "RPT-20261224-0800",
            },
        ]
        log = [jobs_log("RPT-20261224-0800", link="다른 보고서")]
        log.append(jobs_log("RPT-20261224-2236", link="저녁 보고서"))
        log.append(jobs_log("RPT-20261224-2236-SKIP", "0", link="무변동"))
        change = {"job_id": JOBS, "slot": "h2236", "logs": {"Read Log (Jobs)": log}}
        for broken, problem in (
            ([{k: v for k, v in second[0].items() if k != "직무"}], "columns_changed"),
            ([{"error": "403"}], "read_failed"),
        ):
            out = self.build(rows, second=broken, **change)
            self.assertEqual((0, problem), (out["count"], out["problem"]))
        out = self.build(rows, second=[{}], **change)
        self.assertEqual(
            (1, ""), (out["count"], out["problem"]), "an empty tab is fine"
        )
        out = self.build(rows, second=second, **change)
        self.assertEqual(
            (2, "22:36", ""), (out["count"], out["slot_label"], out["problem"])
        )
        self.assertLess(
            out["mail"].index("[90] 개발"), out["mail"].index("[83] 비개발")
        )
        self.assertIn("   근무지: 창원\n   마감: 2027-01-10\n   등급: A", out["mail"])
        self.assertIn("- 수집 시작: x", out["mail"], "the log row of the round")
        self.assertIn("분석 보고서: 저녁 보고서", out["mail"], "a title, no address")
        self.assertNotIn(pay, out["rows"] + out["mail"] + out["telegram"])

    def test_the_report_of_the_money_log_is_a_link(self):
        row = {
            "연결보고서ID": "RPT-20261224-2251",
            "기회_공고명": "공고",
            "지역_수행형태": "원격",
            "예상단가_수익규모": "월 100만 원",
            "검토판정": "Go",
            "참고URL": "https://e.invalid/money",
            "검증보정점수_100": "80",
            "출처플랫폼": "플랫폼",
        }
        skipped = money_log("RPT-20261224-2251-SKIP", "0", "신규 적격 0건")
        logs = {"Read Log (Money)": [skipped, money_log("RPT-20261224-2251")]}
        out = self.build([row], job_id=MONEY, slot="h2251", logs=logs)
        self.assertEqual((1, "돈벌이"), (out["count"], out["label"]))
        self.assertIn(f'<a href="{REPORT}">', out["telegram"])
        for text in (out["rows"], out["mail"], out["telegram"]):
            self.assertNotIn("100만", text, "no price in a briefing")
        # Without a row in the own log the ledger knows the document.
        only = dict(job_id=MONEY, slot="h2251", doc_id="d" * 30)
        text = self.build([row], **only, logs={"Read Log (Money)": [skipped]})["mail"]
        self.assertIn(
            f"분석 보고서: https://docs.google.com/document/d/{'d' * 30}/", text
        )

    def test_the_mail_is_a_report_and_telegram_a_summary(self):
        rows = [
            {**self.row(f"제목{i}", rank=rank), "분류": group, "수집 구간": "구간"}
            for i, (rank, group) in enumerate(
                (("보통", "정치"), ("높음", "경제"), ("보통", "경제"), ("보통", ""))
            )
        ]
        mail = self.build(rows)["mail"]
        self.assertIn(
            "■ 개요\n- 항목: 4건 (중요도 높음 1 · 보통 3)\n- 수집 구간: 구간\n"
            "- 분류: 경제 2 · 정치 1 · 기타 1\n\n■ 먼저 볼 것\n- 제목1 (본문 1번)\n\n■ 경제 (2건)",
            mail,
        )
        order = [mail.index(f". [{r}] 제목{i}") for r, i in (("높음", 1), ("보통", 2))]
        self.assertEqual(sorted(order), order, "a group keeps the order of importance")
        self.assertIn("4. [보통]", mail)
        telegram = self.build(rows)["telegram"]
        lines = telegram.split("\n")
        self.assertEqual("<b>국내·세계 뉴스 12-24 오전 · 4건</b>", lines[0])
        self.assertEqual("🔴 높음 1 · 🟡 보통 3", lines[1])
        self.assertIn(
            '1. 🔴 <a href="https://e.invalid/a">제목1</a>\n요약\n\n2. ', telegram
        )
        self.assertNotIn("[확인 전]", lines[0])
        self.assertIn("전체 내용은 메일로", telegram)

    def test_a_renamed_detail_column_only_leaves_its_line_out(self):
        row = {**self.row(), "태그": "-", "구분·권역": "국내"}
        out = self.build([row])
        self.assertEqual("", out["problem"])
        self.assertIn("   출처: 매체 · 국내\n   원문: ", out["mail"], "no empty line")

    def test_the_overview_describes_the_run_of_the_link(self):
        row = {"연결보고서ID": "RPT-20261224-2251", "기회_공고명": "공고"}
        row |= {"지역_수행형태": "", "검토판정": "", "참고URL": "", "출처플랫폼": ""}
        row |= {"검증보정점수_100": "80", "예상단가_수익규모": "월 100만 원"}
        real = {**money_log("RPT-20261224-2251"), "핵심검토요약": "실제 회차"}
        skip = money_log("RPT-20261224-2251-SKIP", "0", "신규 적격 0건")
        for log in ([real, {**skip, "핵심검토요약": "건너뜀"}], [skip, real]):
            logs = {"Read Log (Money)": log}
            out = self.build([row], job_id=MONEY, slot="h2251", logs=logs)
            self.assertIn("- 회차 요약: 실제 회차", out["mail"])
            self.assertNotIn("100만", out["rows"] + out["mail"] + out["telegram"])

    def test_strange_values_neither_fill_nor_flatten_the_report(self):
        rows = [
            {**self.row(f"제목{i}", rank="constructor"), "분류": f"분류{i}" * 12}
            for i in range(1, 110)
        ]
        rows.append({**self.row("제목0", rank="높음"), "분류": "분류0"})
        out = self.build(rows)
        self.assertIn(" · 그 밖 102종", out["mail"])
        self.assertIn("(중요도 높음 1 · constructor 109)", out["mail"])
        self.assertIn("■ 먼저 볼 것\n- 제목0 (본문 1번)\n\n", out["mail"])
        self.assertIn("1. [높음] 제목0", out["mail"])
        self.assertLess(len(out["mail"].encode()), 100_000)

    def test_a_full_report_still_becomes_a_page(self):
        flow = WORKLOADS / "general-mail/general-mail-send.json"
        nodes = json.loads(flow.read_text(encoding="utf-8"))["nodes"]
        code = next(n for n in nodes if n["name"] == "Claimed Request")
        rows = [
            {**self.row(f"제목{i}"), "태그": "가" * 90, "구분·권역": "국내"}
            for i in range(110)
        ]
        mail = self.build(rows)["mail"]
        self.assertRegex(mail, r"■ 제목만 싣는 항목 \(\d+건\)")
        for i in range(110):
            self.assertRegex(mail, rf"제목{i}\b", "the mail leaves no item out")
        item = {"request_id": "0" * 8 + "-0000-0000-0000-" + "0" * 12}
        item |= {"to_address": "to@example.invalid", "subject": "s", "body_text": mail}
        done = subprocess.run(
            ["node", "-e", RUNNER, code["parameters"]["jsCode"], "{}", "0"],
            input=json.dumps([item]),
            capture_output=True,
            text=True,
            check=True,
        )
        page = json.loads(done.stdout)["ok"][0]["html"]
        self.assertNotIn("pre-wrap", page, "the cut must fit the page of the sender")

    def test_the_items_are_found_under_both_names_of_a_slot(self):
        out = self.build(
            [self.row("하나"), self.row("둘", slot="am"), self.row("셋", slot="pm")]
        )
        self.assertEqual(2, out["count"])
        item = {
            "수집일": "2026-12-24",
            "아이템명 / 클러스터명": "하나",
            "한줄피치 / Zero-PII 핵심가치": "요약",
            "원문_URL": "https://e.invalid/a",
            "총점(/35)": "30",
            "검증상태": "x",
        }
        for name in ("T1_오전", "am"):
            row = {**item, "수집시간대": name}
            out = self.build([row], job_id=BUSINESS, slot="t1")
            self.assertEqual(1, out["count"], name)

    def test_an_extra_business_run_is_told_with_its_key(self):
        def item(title, slot, day="2026-12-24"):
            return {
                "수집일": day,
                "수집시간대": slot,
                "아이템명 / 클러스터명": title,
                "한줄피치 / Zero-PII 핵심가치": "요약",
                "원문_URL": "https://e.invalid/a",
                "총점(/35)": "30",
                "검증상태": "x",
            }

        run_name = "biz-20261224-2217-adhoc"
        change = {"job_id": BUSINESS, "slot": "adhoc2217", "log_count": 2}
        change |= {"run_key": run_name + "-r2", "doc_id": "synthetic-document-009"}
        rows = [
            item("정시", "T1_오전"),
            item("추가", "T0_기간지정"),
            item("옛", "T0_x", "2026-12-23"),
        ]
        out = self.build(rows, **change)
        self.assertEqual(
            (1, f"추가 수집 {run_name}"), (out["count"], out["slot_label"])
        )
        for text in (out["mail"], out["telegram"]):
            self.assertIn(f"추가 수집 {run_name} · 1건", text)
            self.assertIn("synthetic-document-009", text)
            self.assertNotIn("정시", text)
            self.assertNotIn("옛", text)
        # Its finds can be in items of earlier rounds: it is told with its report.
        out = self.build(rows[:1], **change)
        self.assertEqual((2, "[]"), (out["count"], out["rows"]))
        for text in (out["mail"], out["telegram"]):
            self.assertIn(f"추가 수집 {run_name} · 2건", text)
            self.assertIn("2건이고, 항목 표에서 0건을", text)
        self.assertEqual(2, self.build(NO_TAB, **change)["count"], "a new month")
        # An unreadable tab is tried again, and a scheduled round needs its items.
        self.assertEqual(0, self.build([{"error": "403"}], **change)["count"])
        self.assertEqual(0, self.build([], **{**change, "slot": "t1"})["count"])
        out = self.build(rows, **{**change, "run_key": None})
        self.assertEqual("추가 수집 22:17", out["slot_label"])

    def test_only_the_rows_of_the_round_important_first(self):
        rows = [
            self.row("둘"),
            self.row("하나", rank="높음"),
            self.row("다른 회차", slot="오후"),
        ]
        out = self.build(rows)
        self.assertEqual(("r1", 2), (out["round_id"], out["count"]))
        self.assertLess(out["mail"].index("하나"), out["mail"].index("둘"))
        self.assertNotIn("다른 회차", out["telegram"])
        self.assertRegex(out["mail"], r"^\[확인 전\]")
        self.assertIn("확인 전", out["telegram"])

    def test_telegram_is_escaped_and_both_texts_say_what_is_left_out(self):
        out = self.build([self.row(f"<b>{i} & " + "가" * 280) for i in range(110)])
        # Telegram counts what is left when the tags are read.
        seen = html.unescape(re.sub(r"<[^>]+>", "", out["telegram"]))
        self.assertLessEqual(len(seen.encode("utf-16-le")) // 2, 4096)
        self.assertIn("&lt;b&gt;0 &amp;", out["telegram"])
        self.assertIn("<blockquote expandable>", out["telegram"])
        self.assertEqual(1, out["telegram"].count("</blockquote>"))
        self.assertRegex(out["telegram"], r"\(나머지 \d+건은 메일에 있습니다\)")
        self.assertLessEqual(len(out["mail"].encode()), 100_000)

    def test_long_addresses_do_not_make_the_summary_too_large(self):
        rows = [
            self.row(f"제목{i}", url="https://e.invalid/" + "a" * 1900)
            for i in range(60)
        ]
        text = self.build(rows)["telegram"]
        self.assertLess(len(text.encode()), 32_000)
        self.assertRegex(text, r"\(나머지 \d+건은 메일에 있습니다\)")

    def test_a_template_mark_and_a_foreign_link_are_made_harmless(self):
        out = self.build([self.row("{{{{body}}}}", url="javascript:alert(1)")])
        self.assertNotIn("{{", out["mail"])
        self.assertNotIn("javascript", out["mail"] + out["telegram"])
        out = self.build([self.row(url="https://e.invalid/" + "a" * 2500)])
        self.assertNotIn("e.invalid", out["mail"], "no link rather than a cut one")

    def test_no_rows_and_a_failed_read_are_told_apart(self):
        for rows, problem in (
            ([{}], ""),
            ([self.row(slot="야간")], ""),
            ([{"error": "timeout"}], "read_failed"),
            ([{"수집일": "2026-12-24", "시간대": "오전"}], "columns_changed"),
        ):
            with self.subTest(problem=problem):
                out = self.build(rows)
                self.assertEqual((0, problem), (out["count"], out["problem"]))

    def test_a_cut_emoji_and_a_nul_do_not_break_the_ledger(self):
        out = self.build([self.row("가" * 299 + "\U0001f600" + "\u0000나")])
        for text in (out["rows"], out["mail"], out["telegram"]):
            self.assertNotRegex(text, "[\ud800-\udfff\\x00]|\\\\ud[89a-f]|\\\\u0000")


class Telegram(unittest.TestCase):
    def test_only_a_definite_failure_is_tried_again(self):
        cases = (
            ({"ok": True, "result": {"message_id": 7}}, "sent", 1),
            ({"error": "Too Many Requests: retry after 30"}, "deferred", 1),
            ({"error": "Too Many Requests: retry after 30"}, "failed", 3),
            ({"error": "Bad Request: chat not found"}, "failed", 1),
            ({"error": "getaddrinfo ENOTFOUND api.telegram.org"}, "deferred", 1),
            ({"error": "socket hang up"}, "unknown", 1),
            ({"ok": True}, "unknown", 1),
        )
        for answer, state, attempts in cases:
            with self.subTest(answer=answer, attempts=attempts):
                row = {"round_id": "r", "generation": "4", "attempts": attempts}
                refs = {"Prepare Round": [{"round_id": "earlier"}, row]}
                out = run(ROUNDS, "Classify Telegram", [answer], refs)["ok"][0]
                self.assertEqual(
                    ("r", state, "4"),
                    (out["round_id"], out["state"], out["generation"]),
                )

    def test_a_problem_fails_the_run_and_a_clean_run_does_not(self):
        clean = {"Find Rounds": [{"job_id": WORLD, "problem": ""}]}
        out = run(ROUNDS, "Fail On Problem", [{"problems": 0}], clean)
        self.assertEqual({"ok": []}, out)
        broken = {"Find Rounds": [{"job_id": WORLD, "problem": "read_failed"}]}
        out = run(ROUNDS, "Fail On Problem", [{"problems": 2}], broken)
        self.assertEqual(
            "DRIVE_BRIEFING drive-world-news-briefing:read_failed rounds:2",
            out["error"],
        )


class FindMissing(unittest.TestCase):
    def find(self, hour, world=(), it=(), business=(), email=(), jobs=None, **more):
        refs = {
            "Check Times": [{"timestamp": f"2026-12-24T{hour}:00.000+09:00"}],
            "Sources": [{"job_id": j} for j in jobs or ALL],
            "Read Log (World)": list(world) or [{}],
            "Read Log (IT)": list(it) or [{}],
            "Read Log (Business)": list(business) or [{}],
            "Read Log (Email)": list(email) or [{}],
            "Read Log (Jobs)": more.get("job_log") or [{}],
            "Read Log (Money)": more.get("money") or [{}],
            "Read Runs (World)": more.get("runs") or [{}],
            # An empty tab is one empty item.
            **{f"Read Round Log ({s})": [{}] for s in SUFFIXES},
            **more.get("logs", {}),
        }
        out = run(MISSING, "Find Missing", [], refs, now=more.get("now"))["ok"]
        return [(m["job_id"], m["slot"]) for o in out for m in json.loads(o["missing"])]

    def test_complete_logs_are_silent(self):
        news = [news_row("2026-12-24", s) for s in ("오전", "오후", "야간")]
        business = [business_row("2026-12-24 07:30", "T1_오전정시(07:00~09:00)")]
        email = [{"날짜": "2026-12-24", "시간대": "오전"}]
        # A round without items has a row in these two logs, so it is not missing.
        more = {
            "job_log": [jobs_log("RPT-20261224-0800", "0")],
            "money": [money_log("RPT-20261224-0730", "0")],
        }
        for hour in ("07:45", "08:15", "08:45", "10:00", "14:00", "20:00"):
            found = self.find(hour, news, news, business, email, **more)
            self.assertEqual([], found)

    def test_a_run_of_the_world_news_without_items_is_not_missing(self):
        def runs(state, count, when="2026-12-24 7:24:36"):
            row = {"실행 시각(KST)": when, "시간대": "오전"}
            return [{**row, "상태": state, "적재 건수": count}]

        for log, missing in (
            (runs("ZERO_ITEMS_CARRIED_OVER", "0"), False),
            (runs("SKIPPED_NO_NEWS", ""), False),
            (runs("SUCCESS", "0"), False),
            (runs("WARN_SOURCE_SKEW", "0건"), False),
            (runs("SKIPPED_BUSY", "") + runs("SUCCESS", "12"), True),
            (runs("FAILED", "0"), True),
            (runs("FAILED", "") + runs("SKIPPED_BUSY", ""), True),
            (runs("SUCCESS", "12") + runs("SKIPPED_BUSY", ""), True),
            (runs("ERROR", "") + runs("SUCCESS", "0"), False),
            (runs("SUCCESS", "12"), True),
            (runs("ERROR", "0"), True),
            (runs("SUCCESS", "0", "2026-12-23 7:24:36"), True),
            ([{"error": "403"}], True),
        ):
            with self.subTest(log=log):
                found = self.find("10:00", jobs=(WORLD,), runs=log)
                self.assertEqual([(WORLD, "am")] if missing else [], found)
        found = self.find("10:00", jobs=(IT,), runs=runs("SUCCESS", "0"))
        self.assertEqual([(IT, "am")], found, "the log speaks for its tracker only")

    def test_no_month_tab_yet_is_a_missing_round_and_no_read_failure(self):
        for day, slot in ((1, "am"), (2, "unreadable")):
            now = f"2027-01-0{day}T10:00:00+09:00"
            found = self.find("10:00", NO_TAB, jobs=(WORLD,), now=now)
            self.assertEqual([(WORLD, slot)], found)

    def test_the_alert_says_where_zero_items_look_the_same(self):
        def compose(why):
            items = [
                {"job_id": j, "date": "2026-12-24", "slot": "am"} for j in (IT, JOBS)
            ]
            claimed = {"chat_id": "1", "run_id": "r", "items": items}
            found = json.dumps([{**i, "why": why} for i in items])
            refs = {"Find Missing": [{"missing": found}]}
            return run(MISSING, "Compose Alert", [claimed], refs)["ok"][0]["text"]

        text = compose("missing")
        self.assertNotIn("RUN_MISSING", compose("unreadable"))
        self.assertIn("회차 로그를 읽지 못함", compose("unreadable"))
        title, it_line, jobs_line = text.split("\n")[:3]
        self.assertEqual("🔴 <b>브리핑 회차 누락 2건</b>", title)
        self.assertIn("0건이거나", it_line)
        self.assertTrue(jobs_line.endswith("오전 회차 누락(RUN_MISSING)"), jobs_line)

    def test_a_check_looks_at_the_rounds_due_by_then(self):
        self.assertEqual(
            [(j, "t1" if j == BUSINESS else "am") for j in ALL],
            self.find("10:00", business=BUSINESS_LOG),
            "yesterday's row does not count",
        )
        # Earlier rounds stay in the list; the ledger tells each one once.
        self.assertEqual(
            [(WORLD, "am"), (WORLD, "pm")], self.find("14:00", jobs=(WORLD,))
        )
        done = [news_row("2026-12-24", s) for s in ("오전", "오후")]
        self.assertEqual([(WORLD, "night")], self.find("20:00", done, jobs=(WORLD,)))

    def test_each_round_is_due_at_its_own_time(self):
        def due(time):
            return {job for job, _ in self.find(time)}

        self.assertEqual(set(), due("08:15"))
        self.assertEqual({JOBS}, due("08:47"), "the jobs are checked early too")
        self.assertEqual(set(ALL), due("10:02"), "the IT news wait for an approval")
        for time, slot in (("14:02", "pm"), ("20:02", "night")):
            found = self.find(time)
            self.assertIn((WORLD, slot), found)
            self.assertIn((IT, slot), found)

    def test_both_names_of_a_slot_prove_a_round(self):
        news = [news_row("2026-12-24", s) for s in ("am", "PM", " night ")]
        more = {
            "job_log": [jobs_log("RPT-20261224-0800", slot="am")],
            "money": [money_log("RPT-20261224-0730") | {"지정시간대": "am"}],
        }
        business = [business_row("2026-12-24 07:30", "am")]
        email = [email_row("2026-12-24", "am")]
        found = self.find("20:02", news, news, business, email, **more)
        self.assertEqual([], found)
        runs = [{"실행 시각(KST)": "2026-12-24 07:24", "시간대": "am", "상태": "ZERO"}]
        self.assertEqual([], self.find("10:02", jobs=(WORLD,), runs=runs))

    def test_the_common_round_log_proves_a_round_too(self):
        def row(key):
            return {"회차 키": key, "건수": "0", "보고서 URL": ""}

        logs = {
            "Read Round Log (Jobs)": [row("job-20261224-0730-am")],
            "Read Round Log (Business)": [row("biz-20261224-0730-am")],
            "Read Round Log (IT)": [row("it-20261224-0700-am")],
            "Read Round Log (Money)": [row("money-20261223-0730-am")],
            "Read Round Log (World)": [
                {"error": "Sheet with name 회차 로그 not found"}
            ],
        }
        found = {job for job, _ in self.find("10:00", logs=logs)}
        self.assertEqual({WORLD, EMAIL, MONEY}, found, "yesterday proves nothing")
        # Items need their month tab, and a repeat is never briefed.
        logs["Read Round Log (IT)"][0]["건수"] = "4"
        logs["Read Round Log (Jobs)"] = [row("job-20261224-0730-am-r2")]
        found = {job for job, _ in self.find("10:00", logs=logs)}
        self.assertEqual({WORLD, EMAIL, MONEY, IT, JOBS}, found)
        # A row that is not finished, a strange count and another run with items prove no 0.
        one = "Read Round Log (IT)"
        zero = row("it-20261224-0700-am")
        for rows in (
            [zero | {"건수": ""}],
            [zero | {"건수": "약 5건"}],
            [zero | {"건수": "4"}, zero | {"회차 키": "it-20261224-0700-am-r2"}],
        ):
            found = self.find("10:00", jobs=(IT,), logs={one: rows})
            self.assertEqual([(IT, "am")], found, rows)
        blank = [row("job-20261224-0730-am") | {"건수": ""}]
        found = self.find("10:00", jobs=(JOBS,), logs={"Read Round Log (Jobs)": blank})
        self.assertEqual([(JOBS, "am")], found)

    def test_an_unreadable_common_log_does_not_hide_a_later_round(self):
        # The ledger tells each name once a day, so every round keeps its own.
        logs = {"Read Round Log (IT)": [{"error": "429"}]}
        found = self.find("20:02", jobs=(IT,), logs=logs)
        self.assertEqual([(IT, "am"), (IT, "pm"), (IT, "night")], found)
        one = "Read Round Log (Jobs)"
        for rows in ([{"error": "429"}], [{"키": "job-20261224-0730-am", "건수": "3"}]):
            found = self.find("08:47", jobs=(JOBS,), logs={one: rows})
            self.assertEqual([(JOBS, "am")], found)
            # It does not matter while the own log has the round.
            own = [jobs_log("RPT-20261224-0800")]
            found = self.find("08:47", jobs=(JOBS,), job_log=own, logs={one: rows})
            self.assertEqual([], found)

    def test_a_run_of_the_evening_is_not_the_morning_round(self):
        own = [money_log("RPT-20261224-2251")]
        self.assertEqual([(MONEY, "am")], self.find("10:02", jobs=(MONEY,), money=own))

    def test_an_unreadable_tracker_is_told_as_such(self):
        found = self.find("14:00", world=[{"error": "403"}], jobs=(WORLD,))
        self.assertEqual([(WORLD, "unreadable")], found)

    def test_slack_takes_an_alert_that_telegram_refused(self):
        refs = {"Compose Alert": [{"run_id": "7"}]}
        for answer, state in (
            ({"ok": True, "channel": "C1"}, "sent"),
            ({"error": 'Slack error response: "channel_not_found"'}, "failed"),
            ({"error": "socket hang up"}, "failed"),
        ):
            out = run(MISSING, "Classify Alert", [answer], refs)["ok"][0]
            self.assertEqual(state, out["state"])
        flow = json.loads(
            (
                ROOT / f"infra/07-workflow/n8n/workloads/drive-briefing/{MISSING}.json"
            ).read_text(encoding="utf-8")
        )
        ways = flow["connections"]
        after = ways["Send Telegram (Missing)"]["main"]
        self.assertEqual("Send Slack (Missing)", after[1][0]["node"])
        slack = ways["Send Slack (Missing)"]["main"]
        self.assertEqual(["Classify Alert"] * 2, [way[0]["node"] for way in slack])
        nodes = {n["name"]: n for n in flow["nodes"]}
        for name in ("Send Telegram (Missing)", "Send Slack (Missing)"):
            self.assertEqual("continueErrorOutput", nodes[name]["onError"])

    def test_an_alert_that_was_not_sent_fails_the_run(self):
        for state, failed in (("sent", False), ("failed", True), ("unknown", True)):
            refs = {"Classify Alert": [{"state": state}]}
            out = run(MISSING, "Fail On Unsent", [{"recorded": 1}], refs)
            self.assertEqual(failed, "error" in out, state)


def month_tab(day):
    return day[:7] if day < "2027" else day[5:7]


SETUP = """
INSERT INTO research_mail.email_channel (channel, enabled, last_seq, from_address) VALUES ('email', true, 0, 'from@example.invalid');
INSERT INTO research_mail.telegram_channel (channel, enabled, last_seq) VALUES ('telegram', true, 0);
INSERT INTO research_mail.telegram_destination VALUES ('drive-world-news-briefing', '-1001', true), ('drive-missing', '-1002', true);
INSERT INTO general_mail.recipient VALUES ('owner', 'to@example.invalid', true);
INSERT INTO general_mail.sender_profile VALUES ('main', 'from@example.invalid', true);
INSERT INTO general_mail.producer_role VALUES ('postgres', 'n8n-ops');
"""
SOURCE = """
INSERT INTO drive_briefing.source (job_id, document_id, enabled) VALUES ('drive-world-news-briefing', 'synthetic-document-0001', true);
"""


def register(rounds, ok="true"):
    return (
        f"SELECT added FROM drive_briefing.register_rounds('{WORLD}', {ok}, "
        f"'{json.dumps(rounds)}');\n"
    )


def entry(date, slot="am", record=None, **month):
    """`count` and `complete` are given as for a month tab."""
    return {"date": date, "slot": slot, "count": 3, "record": record, **month}


# On the host the function has fewer columns, which REPLACE alone would refuse.
OLDER = """
DROP FUNCTION drive_briefing.open_rounds();
CREATE FUNCTION drive_briefing.open_rounds() RETURNS TABLE (round_id text) LANGUAGE sql AS 'SELECT NULL::text';
"""


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class LedgerSql(PgCase):
    def load(self, body):
        name = self.name = self.start_pg("drive")
        script = (
            "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
        )
        for part in ("research-mail", "general-mail"):
            script += (WORKLOADS / part / "ledger.sql").read_text(encoding="utf-8")
        ledger = (DIR / "ledger.sql").read_text(encoding="utf-8")
        # The addresses exist first, as on the host. Twice: the file may run again.
        res, out = psql_markers(
            name, script + SETUP + ledger + OLDER + ledger + SOURCE + body
        )
        self.assertEqual(0, res.returncode, res.stderr[-1500:])
        return out

    def test_rounds_from_the_first_read_to_the_sent_message(self):
        day = datetime.datetime.now(KST).date()
        old, today = str(day - datetime.timedelta(days=5)), str(day)
        rid = "(SELECT round_id FROM drive_briefing.round WHERE slot = 'pm')"
        prepare = (
            "SELECT route, chat_id, telegram_text, attempts, generation "
            f"FROM drive_briefing.prepare_round({rid}, "
            "'{problem}', {count}, '[]', '국내·세계 뉴스', '오후', '{text}', '{text}');\n"
        )
        record = (
            f"SELECT state FROM drive_briefing.record_telegram({rid}, "
            "{gen}, {n}, '{state}', '', '7', 0);\n"
        )
        seeded = "SELECT seeded FROM drive_briefing.source;\n"
        later = [
            entry(today),
            entry(today, "pm"),
            entry(today, "night", "empty"),
            entry(old, "adhoc"),
        ]
        out = self.load(
            "\\echo @FAILED\n"
            + register([], "false")
            + seeded
            + "\\echo @SEED\n"
            + register([entry(today)])
            + seeded
            + "\\echo @NEW\n"
            + register(later)
            + register([entry(today, "pm")])
            + "SELECT slot, state, telegram_state FROM drive_briefing.round ORDER BY slot;\n"
            + "\\echo @OPEN\n"
            + "SELECT job_id, slot, document_id, month_tab FROM drive_briefing.open_rounds();\n"
            + "\\echo @NOROWS\n"
            + prepare.format(problem="read_failed", count=0, text="")
            + "SELECT problems FROM drive_briefing.recent_problems();\n"
            + "\\echo @READY\n"
            + prepare.format(problem="", count=2, text="first")
            + "\\echo @BUSY\n"
            + prepare.format(problem="", count=9, text="second")
            + "\\echo @LATE\n"
            + record.format(gen=99, n=1, state="sent")
            + record.format(gen=1, n=1, state="deferred")
            + "\\echo @AGAIN\n"
            + prepare.format(problem="", count=9, text="second")
            + record.format(gen=1, n=2, state="sent")
            + "\\echo @DONE\n"
            + "SELECT count(*) FROM drive_briefing.open_rounds();\n"
            + "SELECT problems FROM drive_briefing.recent_problems();\n"
            + "\\echo @MAIL\n"
            + "SELECT subject, body_text, state FROM general_mail.request;\n"
        )
        self.assertEqual(["0", "f"], out["FAILED"], "a failed read ends no seeding")
        self.assertEqual(["1", "t"], out["SEED"])
        self.assertEqual(
            [
                "3",
                "0",
                "adhoc|backfill|pending",
                "am|backfill|pending",
                "night|recorded|pending",
                "pm|pending|pending",
            ],
            out["NEW"],
        )
        self.assertEqual(
            [f"{WORLD}|pm|synthetic-document-0001|{month_tab(today)}"], out["OPEN"]
        )
        self.assertEqual(["none||||", "1"], out["NOROWS"], "a failed read is seen")
        self.assertEqual([f"{WORLD}|-1001|first|1|1"], out["READY"])
        self.assertEqual(["none||||"], out["BUSY"], "one send at a time")
        self.assertEqual(["not_recorded", "deferred"], out["LATE"])
        self.assertEqual(
            [f"{WORLD}|-1001|first|2|1", "sent"], out["AGAIN"], "the snapshot stays"
        )
        self.assertEqual(["0", "0"], out["DONE"])
        self.assertEqual(
            [f"[확인 전] 국내·세계 뉴스 {today} 오후 브리핑 2건|first|queued"],
            out["MAIL"],
        )

    def test_the_statement_of_the_flow_takes_a_round_of_the_common_log(self):
        flow = json.loads((DIR / f"{ROUNDS}.json").read_text(encoding="utf-8"))
        query = {n["name"]: n["parameters"].get("query") for n in flow["nodes"]}
        today = str(datetime.datetime.now(KST).date())
        doc = "synthetic-document-009"
        key = f"news-{today.replace('-', '')}-0730-am"
        report = {
            "date": today,
            "slot": "am",
            "run_key": key,
            "revision": 1,
            "doc_id": doc,
        }
        new = {"date": today, "slot": "am", "count": 3, "record": None}
        call = (
            f"EXECUTE q('{WORLD}', '{json.dumps([report])}', true, "
            f"'{json.dumps([new])}', true);\n"
        )
        out = self.load(
            register([entry(today, "night")])
            + "PREPARE q(text, jsonb, boolean, jsonb, boolean) AS "
            + query["Register Reports"]
            + "\n\\echo @TWICE\n"
            + call
            + call
            + "\\echo @ROUND\n"
            + "SELECT slot, state, doc_id FROM drive_briefing.round WHERE slot = 'am';\n"
            + "SELECT slot, doc_id FROM drive_briefing.open_rounds();\n"
            + "\\echo @SOURCES\n"
            + query["Sources"]
            + "\n"
        )
        self.assertEqual(2, len(out["TWICE"]))
        self.assertEqual([f"am|pending|{doc}", f"am|{doc}"], out["ROUND"])
        self.assertTrue(out["SOURCES"][0].endswith("|t"), out["SOURCES"])

    def test_a_round_of_the_first_read_stays_history(self):
        today = str(datetime.datetime.now(KST).date())
        report = {
            "date": today,
            "slot": "am",
            "run_key": f"news-{today.replace('-', '')}-0730-am",
            "revision": 1,
            "doc_id": "synthetic-document-009",
        }
        out = self.load(
            register([entry(today, "night")])
            # The report comes first in the statement of the flow.
            + f"SELECT added FROM drive_briefing.register_reports('{WORLD}', '{json.dumps([report])}');\n"
            + "\\echo @REPORT\n"
            + "SELECT state FROM drive_briefing.round WHERE slot = 'am';\n"
            + register([entry(today, "am", "history")])
            + register([entry(today, "am")])
            + "\\echo @STATE\n"
            + "SELECT slot, state FROM drive_briefing.round ORDER BY slot;\n"
        )
        # Then the first read makes it history, and a later run changes nothing.
        self.assertEqual(["recorded", "1", "0"], out["REPORT"])
        self.assertEqual(["am|backfill", "night|backfill"], out["STATE"])

    def test_a_round_of_the_jobs_waits_one_run_for_its_report(self):
        today = str(datetime.datetime.now(KST).date())
        opened = "SELECT slot FROM drive_briefing.open_rounds() ORDER BY slot;\n"
        change = "UPDATE drive_briefing.round SET {} WHERE slot = '{}';\n"
        both = [entry(today, "h0800"), entry(today, "h0900")]
        out = self.load(
            f"INSERT INTO drive_briefing.source (job_id, document_id, enabled, seeded) VALUES ('{JOBS}', 'synthetic-document-0002', true, true);\n"
            + register(both).replace(WORLD, JOBS)
            + "\\echo @NEW\n"
            + opened
            + change.format("doc_id = 'synthetic-document-009'", "h0800")
            + "\\echo @KNOWN\n"
            + opened
            + change.format("created_at = now() - interval '6 minutes'", "h0900")
            + "\\echo @RESTED\n"
            + opened
        )
        self.assertEqual([], out["NEW"])
        self.assertEqual(["h0800"], out["KNOWN"])
        self.assertEqual(["h0800", "h0900"], out["RESTED"])

    def test_an_extra_business_run_is_sent_once_with_its_key(self):
        now = datetime.datetime.now(KST).date()
        today, day = str(now), str(now).replace("-", "")
        report = {
            "date": today,
            "slot": "adhoc2217",
            "run_key": f"biz-{day}-2217-adhoc",
            "revision": 1,
            "doc_id": "synthetic-document-009",
        }
        extra = entry(today, "adhoc2217")
        label = f"추가 수집 biz-{day}-2217-adhoc"
        prepare = (
            "SELECT p.route FROM drive_briefing.round r, drive_briefing.prepare_round(r.round_id, '', 2, "
            f"'[]', '사업화 아이템', '{label}', '본문', '요약') p WHERE r.slot = 'adhoc2217';\n"
        )
        opened = "SELECT slot, run_key, log_count FROM drive_briefing.open_rounds();\n"
        out = self.load(
            f"INSERT INTO drive_briefing.source (job_id, document_id, enabled, seeded) VALUES ('{BUSINESS}', 'synthetic-document-0002', true, true);\n"
            f"INSERT INTO research_mail.telegram_destination VALUES ('{BUSINESS}', '-1003', true);\n"
            + register([extra]).replace(WORLD, BUSINESS)
            + "\\echo @WAITS\n"
            + opened
            + f"SELECT added FROM drive_briefing.register_reports('{BUSINESS}', '{json.dumps([report])}');\n"
            + "\\echo @OPEN\n"
            + opened
            + "\\echo @SENT\n"
            + prepare
            + prepare
            + register([extra]).replace(WORLD, BUSINESS)
            + "SELECT count(*), max(state) FROM drive_briefing.round;\n"
            + "SELECT count(*) FROM general_mail.request;\n"
        )
        self.assertEqual(["1"], out["WAITS"], "only the row of register_reports")
        self.assertEqual([f"adhoc2217|biz-{day}-2217-adhoc|3"], out["OPEN"])
        self.assertEqual([BUSINESS, "none", "0", "1|ready", "1"], out["SENT"])

    def test_extra_runs_from_before_the_switch_stay_unsent(self):
        readme = (DIR / "README.md").read_text(encoding="utf-8")
        switch = readme.split("```sql\nUPDATE drive_briefing.round r")[1].split("```")[
            0
        ]
        today = str(datetime.datetime.now(KST).date())
        old = {
            "date": today,
            "slot": "adhoc",
            "run_key": f"biz-{today.replace('-', '')}-1010-adhoc-r2",
            "revision": 2,
            "doc_id": "synthetic-document-009",
        }
        new = {**old, "slot": "adhoc1010"}
        report = "SELECT added FROM drive_briefing.register_reports('{}', '{}');\n"
        out = self.load(
            f"INSERT INTO drive_briefing.source (job_id, document_id, enabled, seeded) VALUES ('{BUSINESS}', 'synthetic-document-0002', true, true);\n"
            + report.format(BUSINESS, json.dumps([old]))
            + "UPDATE drive_briefing.round r"
            + switch
            + register([entry(today, "adhoc1010")]).replace(WORLD, BUSINESS)
            + report.format(BUSINESS, json.dumps([new]))
            + "\\echo @ROUNDS\n"
            + "SELECT slot, state FROM drive_briefing.round;\n"
        )
        self.assertEqual(["adhoc1010|backfill"], out["ROUNDS"])

    def test_the_month_tab_loses_its_year_in_2027(self):
        days = ("2026-12-31", "2027-01-01", "2027-12-31", "2028-01-01")
        tabs = ", ".join(f"drive_briefing.month_tab('{day}')" for day in days)
        at = "drive_briefing.month_tab(drive_briefing.source_day('2027-01-01T07:{}:00+09:00'))"
        old = (
            "INSERT INTO drive_briefing.round (job_id, round_date, slot, state, complete, counted_at) VALUES "
            f"('{WORLD}', '2026-12-31', 'night', 'pending', true, now() - interval '10 minutes');\n"
        )
        out = self.load(
            "\\echo @TABS\n"
            + f"SELECT {tabs};\n"
            + f"SELECT {at.format('10')}, {at.format('20')};\n"
            + old
            + "\\echo @OPEN\n"
            + "SELECT round_date, month_tab FROM drive_briefing.open_rounds();\n"
        )
        self.assertEqual(["2026-12|01|12|01", "2026-12|01"], out["TABS"])
        self.assertEqual(["2026-12-31|2026-12"], out["OPEN"])

    def test_a_month_tab_round_waits_until_it_is_written(self):
        today = str(datetime.datetime.now(KST).date())
        opened = "SELECT count(*) FROM drive_briefing.open_rounds();\n"

        def older(column, minutes):
            return (
                f"UPDATE drive_briefing.round SET {column} = {column} "
                f"- interval '{minutes} minutes';\n"
            )

        def seen(count, complete):
            return register([entry(today, count=count, complete=complete)])

        out = self.load(
            "UPDATE drive_briefing.source SET seeded = true;\n\\echo @GROWS\n"
            + seen(2, True)
            + opened
            + older("counted_at", 6)
            + seen(5, True)
            + opened
            + "\\echo @RESTS\n"
            + older("counted_at", 6)
            + seen(5, True)
            + opened
            + "\\echo @NOREPORT\n"
            + seen(5, False)
            + opened
            + older("created_at", 61)
            + opened
            + "SELECT state, log_count, reason IS NULL FROM drive_briefing.round;\n"
        )
        self.assertEqual(["1", "0", "1", "0"], out["GROWS"], "still being written")
        self.assertEqual(["0", "1"], out["RESTS"], "the same count for 5 minutes")
        self.assertEqual(
            ["1", "0", "1", "pending|5|t"], out["NOREPORT"], "an hour, then without"
        )

    def test_the_job_list_of_an_existing_ledger_is_replaced(self):
        old = "CHECK (job_id IN ('drive-world-news-briefing'))"
        ledger = (DIR / "ledger.sql").read_text(encoding="utf-8")
        new = "INSERT INTO drive_briefing.source VALUES ('{}', 'synthetic-document-0002');\n"
        table = "ALTER TABLE drive_briefing.source"
        out = self.load(
            f"{table} DROP CONSTRAINT source_job_id_check;\n"
            f"{table} ADD CONSTRAINT source_job_id_check {old};\n"
            + ledger
            + new.format(JOBS)
            + new.format(MONEY)
            + "\\echo @R\nSELECT count(*) FROM drive_briefing.source;\n"
            + register([entry("2026-12-24", "h0800")])
            + "SELECT drive_briefing.source_day('2027-01-01T07:10:00+09:00'), "
            "drive_briefing.source_day('2027-01-01T07:20:00+09:00');\n"
        )
        self.assertEqual(["3", "1", "2026-12-31|2027-01-01"], out["R"])

    def test_a_report_goes_from_the_round_log_to_a_final_answer(self):
        today = str(datetime.datetime.now(KST).date())
        doc = "synthetic-document-00{}"

        def reports(revision, n, slot="am"):
            key = f"news-{today.replace('-', '')}-0700-{slot}"
            key += f"-r{revision}" if revision > 1 else ""
            item = {"date": today, "slot": slot, "run_key": key}
            item |= {"revision": revision, "doc_id": doc.format(n)}
            return (
                "SELECT added FROM drive_briefing.register_reports("
                f"'{WORLD}', '{json.dumps([item])}');\n"
            )

        def result(kind, sha="", modified="m1", error="", n=1, revision=1, answer=""):
            key = f"news-{today.replace('-', '')}-0700-am"
            key += f"-r{revision}" if revision > 1 else ""
            return (
                "SELECT state FROM drive_briefing.record_export((SELECT report_id FROM "
                f"drive_briefing.report WHERE run_key = '{key}'), '{key}', '{doc.format(n)}', "
                f"'{kind}', '{sha}', '{modified}', '{error}', '{answer}');\n"
            )

        due = "SELECT count(*) FROM drive_briefing.due_exports(40);\n"
        state = (
            "SELECT export_state, attempts, last_error, left(export_sha256, 2) "
            "FROM drive_briefing.report ORDER BY run_key DESC LIMIT 1;\n"
        )
        problems = "SELECT message FROM drive_briefing.export_problems();\n"
        out = self.load(
            "\\echo @UNSEEDED\n"
            + reports(1, 1)
            + "UPDATE drive_briefing.source SET seeded = true;\n"
            + "\\echo @FIRST\n"
            + reports(1, 1)
            + reports(1, 1)
            + due
            + "INSERT INTO drive_briefing.relay (enabled) VALUES (true);\n"
            + due
            + state
            + "\\echo @BRIEFING\n"
            + register([entry(today)])
            + "SELECT state, run_key LIKE '%-0700-am' FROM drive_briefing.round;\n"
            + "\\echo @DOWN\n"
            + result("down", error="gateway_503")
            + problems
            + "UPDATE drive_briefing.report SET export_since = now() - interval '61 minutes';\n"
            + problems
            + problems
            + "\\echo @FINAL\n"
            + result("final", "a" * 64)
            + due
            + problems
            + state
            + "\\echo @EDITED\n"
            + result("final", "d" * 64, "m2")
            + state
            + "UPDATE drive_briefing.report SET round_date = round_date - 7;\n"
            + due
            + "UPDATE drive_briefing.report SET round_date = round_date - 1;\n"
            + due
            + "UPDATE drive_briefing.report SET round_date = round_date + 8;\n"
            + "\\echo @REPEAT\n"
            + reports(2, 2)
            + reports(1, 1)
            + "SELECT run_key LIKE '%-r2', export_state FROM drive_briefing.report ORDER BY run_key;\n"
            + "SELECT doc_id FROM drive_briefing.round;\n"
            + result("final", "b" * 64, n=3)
            + due
            + "\\echo @AGAIN\n"
            + result("again", error="doc_empty", n=2, revision=2) * 7
            + state
            + problems
            + result("final", "b" * 64, n=2, revision=2)
            + problems
            + result("again", error="doc_empty", n=2, revision=2)
            + result("same", n=2, revision=2)
            + state
            + result("down", error="drive_403", n=2, revision=2)
            + result("same", n=2, revision=2)
            + state
            + "\\echo @REFUSED\n"
            + result("final", "c" * 64, "m2", n=2, revision=2)
            + result("refused", "", "m3", "refused_400", n=2, revision=2)
            + result("same", "", "m3", n=2, revision=2)
            + result("down", "", "", "drive_503", n=2, revision=2)
            + state
            + "UPDATE drive_briefing.report SET round_date = round_date - 20;\n"
            + due
            + "UPDATE drive_briefing.report SET round_date = round_date - 20;\n"
            + due
            + problems
        )
        self.assertEqual(["0"], out["UNSEEDED"], "the first read is history")
        self.assertEqual(["1", "0", "0", "1", "new|0||"], out["FIRST"], "off, then on")
        self.assertEqual(
            ["1", "pending|t"], out["BRIEFING"], "its briefing still goes out"
        )
        self.assertEqual(["retry", "VAULT_RELAY late gateway_503"], out["DOWN"])
        self.assertEqual(["done", "1", "done|0||aa"], out["FINAL"])
        self.assertEqual(
            ["done", "done|0||dd", "1", "0"], out["EDITED"], "looked at for seven days"
        )
        self.assertEqual(
            ["1", "0", "f|done", "t|new", doc.format(1), "not_recorded", "2"],
            out["REPEAT"],
            "both are kept, the briefing links the first, a late answer changes nothing",
        )
        key = f"news-{today.replace('-', '')}-0700-am-r2"
        self.assertEqual(
            [
                *["retry"] * 6,
                "failed",
                "failed|7|doc_empty|",
                f"VAULT_RELAY {key} doc_empty",
                "done",
                "retry",
                "done",
                "done|0||bb",
                "done",
                "done",
                "done|0||bb",
            ],
            out["AGAIN"],
            "a solved failure is over, and a good look starts the count again",
        )
        self.assertEqual(
            ["done", *["failed"] * 3, "failed|0|refused_400|cc", "1", "0"],
            out["REFUSED"],
            "it stays failed until the document changes, and is looked at for longer",
        )

    def test_a_late_correction_survives_an_outage_of_the_gateway(self):
        """The seven days can end while the Gateway or Google does not answer.

        It stays `done`: a delivered document may be archived later."""
        today = datetime.datetime.now(KST).date()
        old = today - datetime.timedelta(days=8)

        def key(day):
            return f"news-{day:%Y%m%d}-0700-am"

        def result(kind, error=""):
            return (
                "SELECT r.state FROM drive_briefing.report x, drive_briefing.record_export("
                f"x.report_id, x.run_key, x.doc_id, '{kind}', '', 'm', '{error}', '') r "
                f"WHERE x.run_key = '{key(old)}';\n"
            )

        due = "SELECT run_key FROM drive_briefing.due_exports(40);\n"
        rows = ", ".join(
            f"('{WORLD}', '{day}', '{key(day)}', 'synthetic-document-00{n}', 'done', "
            f"now() - interval '{age}')"
            for n, day, age in (
                (1, old, "2 days"),
                (2, old - datetime.timedelta(1), "0"),
            )
        )
        out = self.load(
            "INSERT INTO drive_briefing.relay (enabled) VALUES (true);\n"
            "INSERT INTO drive_briefing.report "
            f"(job_id, round_date, run_key, doc_id, export_state, checked_at) VALUES {rows};\n"
            + "\\echo @LAST\n"
            + due
            + "\\echo @DOWN\n"
            + result("down", "gateway_503")
            + result("down", "drive_no_answer")
            + due
            + "\\echo @OLD\n"
            + "UPDATE drive_briefing.report SET round_date = round_date - 30;\n"
            + due
            + "UPDATE drive_briefing.report SET round_date = round_date + 30;\n"
            + "\\echo @UP\n"
            + result("same")
            + due
        )
        self.assertEqual([key(old)], out["LAST"], "one last look after the days")
        self.assertEqual(
            ["done", "done", key(old)], out["DOWN"], "still delivered, and not given up"
        )
        self.assertEqual([], out["OLD"], "but not for ever")
        self.assertEqual(["done"], out["UP"], "and then it is over")

    def test_the_next_email_tells_once_what_became_of_the_reports(self):
        today = str(datetime.datetime.now(KST).date())
        day = today.replace("-", "")

        def item(slot, n, revision=1, **change):
            key = f"news-{day}-{slot}" + (f"-r{revision}" if revision > 1 else "")
            given = {"date": today, "slot": slot[5:], "run_key": key}
            given |= {"revision": revision, "doc_id": f"synthetic-document-00{n}"}
            return {**given, "invalid": None, **change}

        def result(key, kind, error="", answer=""):
            return (
                "SELECT r.state FROM drive_briefing.report x, drive_briefing.record_export("
                f"x.report_id, x.run_key, x.doc_id, '{kind}', '{'a' * 64 if answer else ''}', 'm', "
                f"'{error}', '{answer}') r WHERE x.run_key = 'news-{day}-{key}';\n"
            )

        items = [
            item("0700-am", 1),
            item("0700-am", 2, 2),
            item("1300-pm", 3),
            item("1900-night", 4, invalid="bad_span"),
            item("2100-adhoc", None, doc_id=None, invalid="bad_url"),
        ]
        store = (
            "SELECT added FROM drive_briefing.register_reports("
            f"'{WORLD}', '{json.dumps(items)}');\n"
        )
        note = "SELECT drive_briefing.vault_note();\n"
        states = (
            "SELECT string_agg(export_state, '|' ORDER BY run_key) "
            "FROM drive_briefing.report;\n"
        )
        due = "SELECT run_key FROM drive_briefing.due_exports(40);\n"
        mail = (
            "SELECT p.route FROM drive_briefing.round r, drive_briefing.prepare_round(r.round_id, '', 1, "
            "'[]', '뉴스', '오전', '본문', '요약') p WHERE r.slot = 'am';\n"
            "SELECT replace(mail_text, E'\\n', '/') FROM drive_briefing.round WHERE slot = 'am';\n"
            "SELECT replace(telegram_text, E'\\n', '/') FROM drive_briefing.round WHERE slot = 'am';\n"
        )
        out = self.load(
            "UPDATE drive_briefing.source SET seeded = true;\n"
            + "\\echo @OFF\n"
            + store
            + store
            + "SELECT drive_briefing.vault_note() IS NULL;\n"
            + "INSERT INTO drive_briefing.relay (enabled) VALUES (true);\n"
            + "\\echo @DUE\n"
            + due
            + "\\echo @MAIL\n"
            + result("0700-am", "final", answer="accepted")
            + result("0700-am-r2", "final", answer="held")
            + result("1300-pm", "refused", "archived")
            + "SELECT kept FROM drive_briefing.record_vault(3, NULL, NULL, NULL);\n"
            + register([entry(today)])
            + mail
            + "\\echo @LATER\n"
            + "SELECT pg_sleep(0.01);\n"
            + result("1300-pm", "refused", "archived")
            + "SELECT kept FROM drive_briefing.record_vault(5, NULL, NULL, NULL);\n"
            + note
            + result("1300-pm", "refused", "folder_unknown")
            + "SELECT kept FROM drive_briefing.record_vault(1, NULL, NULL, NULL);\n"
            + note
            + "\\echo @FIXED\n"
            + store.replace("bad_span", "bad_slot").replace('"bad_slot"', "null")
            + "SELECT export_state FROM drive_briefing.report WHERE run_key LIKE '%night';\n"
            + "\\echo @GONE\n"
            + store.replace('"invalid": null', '"invalid": "bad_columns"')
            + states
            + store.replace(json.dumps(items), json.dumps(items[2:3])).replace(
                "');", "', true);"
            )
            + states
            + "\\echo @HELD\n"
            + "UPDATE drive_briefing.report SET round_date = round_date - 20;\n"
            + "SELECT run_key FROM drive_briefing.due_exports(40) WHERE export_state = 'done';\n"
            + "SELECT kept FROM drive_briefing.record_vault(NULL, NULL, NULL, NULL);\n"
            + note
            + "\\echo @MANY\n"
            + "INSERT INTO drive_briefing.report (job_id, round_date, run_key, invalid, export_state, last_error, failed_at) "
            f"SELECT '{WORLD}', '{today}', 'x-' || n, 'bad_key', 'failed', 'bad_key', now() FROM generate_series(1, 12) n;\n"
            + "SELECT split_part(drive_briefing.vault_note(), E'\\n', 12);\n"
        )
        self.assertEqual(["5", "0", "t"], out["OFF"])
        rounds = ["0700-am", "0700-am-r2", "1300-pm"]
        self.assertEqual([f"news-{day}-{r}" for r in rounds], out["DUE"])
        self.assertEqual(
            [
                "done",
                "done",
                "failed",
                "1",
                "1",
                WORLD,
                "본문//vault: 반영 3 · 보류 1 · 거절 3"
                f"/검증 실패: _archive 안 보고서 news-{day}-1300-pm"
                f"/검증 실패: 수집 구간 news-{day}-1900-night"
                f"/검증 실패: 보고서 URL news-{day}-2100-adhoc",
                "요약//vault: 반영 3 · 보류 1 · 거절 3",
            ],
            out["MAIL"],
        )
        self.assertEqual(
            [
                *["failed", "1", "vault: 반영 2 · 보류 0 · 거절 0", "failed", "1"],
                "vault: 반영 0 · 보류 0 · 거절 1",
                f"검증 실패: 폴더 확인 못 함 news-{day}-1300-pm",
            ],
            out["LATER"],
            "only what is new, and never less than none",
        )
        self.assertEqual(["1", "new"], out["FIXED"])
        # A lost column does not touch what was delivered, and a key that left the log
        # takes its undelivered report along.
        self.assertEqual(
            ["2", "done|done|failed|failed|failed", "1", "done|done|new"], out["GONE"]
        )
        self.assertEqual(
            [
                f"news-{day}-0700-am-r2",
                "1",
                "vault: 반영 확인 못 함 · 보류 0 · 거절 0",
            ],
            out["HELD"],
            "a held report can be corrected for thirty days",
        )
        self.assertEqual(["검증 실패: 그 밖 2건"], out["MANY"])

    def test_the_line_about_the_vault_tells_the_backup(self):
        today = str(datetime.datetime.now(KST).date())
        # Told as they are now, not since the last email: the backup runs once a day.
        line = (
            "SELECT drive_briefing.vault_note();\n"
            "SELECT kept FROM drive_briefing.record_vault({});\n"
        )
        out = self.load(
            "INSERT INTO drive_briefing.relay (enabled) VALUES (true);\n"
            "UPDATE drive_briefing.source SET seeded = true;\n"
            + "\\echo @NONE\n"
            + "SELECT kept FROM drive_briefing.record_vault(4, NULL, NULL, NULL);\n"
            "SELECT backup_at IS NULL, looked_at > now() - interval '1 minute' FROM drive_briefing.relay;\n"
            # An answer without anything is no look.
            "UPDATE drive_briefing.relay SET looked_at = now() - interval '2 days';\n"
            "SELECT kept FROM drive_briefing.record_vault(NULL, NULL, NULL, NULL);\n"
            "SELECT looked_at < now() - interval '1 day' FROM drive_briefing.relay;\n"
            "UPDATE drive_briefing.relay SET mailed_written = 0, written = NULL;\n"
            + "\\echo @LINES\n"
            + line.format("4, 2, NULL, now() - interval '25 hours'")
            + line.format("4, 2, NULL, NULL")
            + line.format("4, 0, NULL, now() - interval '1 hour'")
            + line.format("4, NULL, NULL, now() + interval '9 days'")
            + "SELECT backup_at <= now(), backup_stalled FROM drive_briefing.relay;\n"
            + "UPDATE drive_briefing.relay SET backup_at = now() - interval '27 hours', "
            "backup_stalled = 3;\n"
            + line.format("NULL, NULL, NULL, now() - interval '20 days'")
            + "SELECT backup_at > now() - interval '28 hours' FROM drive_briefing.relay;\n"
            + "\\echo @LATER\n"
            # No news, for example after 14 days: the last backup is as old as it was.
            + line.format("5, NULL, NULL, NULL")
            + line.format("NULL, NULL, NULL, NULL")
            + "UPDATE drive_briefing.relay SET backup_at = now() - interval '31 hours', "
            "looked_at = now() - interval '7 hours 47 minutes', backup_stalled = 0;\n"
            # At 07:05 the ledger knows the look of 23:18, before the backup of 23:50.
            "SELECT drive_briefing.vault_note();\n"
            + "UPDATE drive_briefing.relay SET backup_at = now() - interval '27 hours', "
            "looked_at = now(), backup_stalled = 3, written = NULL;\n"
            + "\\echo @TEXTS\n"
            + register([entry(today)])
            + "SELECT p.route FROM drive_briefing.round r, drive_briefing.prepare_round(r.round_id, '', 1, "
            "'[]', '뉴스', '오전', '본문', '요약') p WHERE r.slot = 'am';\n"
            + "SELECT replace(mail_text, E'\\n', '/'), replace(telegram_text, E'\\n', '/') "
            "FROM drive_briefing.round WHERE slot = 'am';\n"
        )
        plain = "vault: 반영 {} · 보류 0 · 거절 0"
        zero = plain.format(0)
        self.assertEqual(
            [
                *[plain.format("확인 못 함"), "1"],
                *[plain.format(4) + " · 백업 멈춤 2건", "1"],
                *[zero + " · 백업 멈춤 2건", "1", zero, "1"],
                "t|0",
                *[zero + " · 백업 멈춤 3건 · 백업 안 돎", "1"],
                "t",
            ],
            [x for x in out["LINES"] if x != "0"],
        )
        self.assertEqual(["1", "t|t", "1", "t"], out["NONE"])
        late = " · 백업 멈춤 3건 · 백업 안 돎"
        self.assertEqual(
            [
                *[plain.format("확인 못 함") + late, "1"],
                *[plain.format(1) + late, "1"],
                plain.format("확인 못 함"),
            ],
            [x for x in out["LATER"] if x != "0"],
        )
        told = plain.format("확인 못 함") + " · 백업 멈춤 3건 · 백업 안 돎"
        self.assertEqual([f"본문//{told}|요약//{told}"], out["TEXTS"][-1:])

    def test_the_line_tells_why_a_backup_failed(self):
        ends = {
            "0, 0": "",
            "0, 2": "",
            "NULL, 2": " · 백업 멈춤 2건",
            "NULL, 0": "",
            "1, 2": " · 백업 멈춤 2건",
            "2, 0": " · 백업 실패(도구 없음)",
            "3, 0": " · 백업 실패(올리기 실패)",
            "4, 0": " · 백업 실패(오류)",
            "9, 0": " · 백업 실패(알 수 없는 값)",
            "-1, 0": " · 백업 실패(알 수 없는 값)",
        }
        body = "INSERT INTO drive_briefing.relay (enabled) VALUES (true);\n"
        for n, end in enumerate(ends):
            outcome, stalled = end.split(", ")
            body += (
                f"\\echo @N{n}\n"
                "UPDATE drive_briefing.relay SET backup_outcome = NULL;\n"
                "SELECT kept FROM drive_briefing.record_vault("
                f"0, {stalled}, {outcome}, now());\n"
                "SELECT drive_briefing.vault_note();\n"
            )
        body += (
            "\\echo @OLD\n"
            "UPDATE drive_briefing.relay SET backup_outcome = 3, "
            "backup_at = now() - interval '27 hours', looked_at = now();\n"
            "SELECT drive_briefing.vault_note();\n"
        )
        out = self.load(body)
        plain = "vault: 반영 0 · 보류 0 · 거절 0"
        for n, (given, end) in enumerate(ends.items()):
            self.assertEqual(["1", plain + end], out[f"N{n}"], given)
        both = plain + " · 백업 실패(올리기 실패) · 백업 안 돎"
        self.assertEqual([both], out["OLD"])

    def test_reports_from_before_the_first_day_stay_out(self):
        old = {"date": "2026-12-23", "slot": "am", "run_key": "news-20261223-0700-am"}
        old |= {"revision": 1, "doc_id": "synthetic-document-001"}
        out = self.load(
            "UPDATE drive_briefing.source SET seeded = true;\n\\echo @R\n"
            f"SELECT added FROM drive_briefing.register_reports('{WORLD}', "
            f"'{json.dumps([old])}');\n"
        )
        self.assertEqual(["0"], out["R"])

    def test_the_spreadsheet_of_a_year_takes_over(self):
        # The day of the sources turns at 07:15.
        turn = datetime.timedelta(hours=7, minutes=15)
        day = (datetime.datetime.now(KST) - turn).date()
        source = "SELECT * FROM drive_briefing.sources();\n"
        year = (
            "INSERT INTO drive_briefing.source_year VALUES "
            f"('{WORLD}', {{}}, 'synthetic-document-year1');\n"
        )
        out = self.load(
            "\\echo @R\n"
            + year.format(day.year + 1)
            + source
            + f"SELECT drive_briefing.document_of('{WORLD}', '{day.year + 1}-01-01');\n"
            + year.format(day.year)
            + source
        )
        month = month_tab(str(day))
        self.assertEqual(
            [
                f"{WORLD}|synthetic-document-0001|{month}",
                "synthetic-document-year1",
                f"{WORLD}|synthetic-document-year1|{month}",
            ],
            out["R"],
        )

    def test_a_hold_an_interrupted_send_and_the_mail_budget(self):
        today = str(datetime.datetime.now(KST).date())
        prepare = (
            "SELECT route FROM drive_briefing.prepare_round("
            "(SELECT round_id FROM drive_briefing.round), '', 1, '[]', 'L', 'S', 'm', 't');\n"
        )
        state = "SELECT telegram_state FROM drive_briefing.round;\n"
        out = self.load(
            "UPDATE drive_briefing.source SET seeded = true;\n"
            "UPDATE research_mail.telegram_channel SET enabled = false;\n"
            "INSERT INTO general_mail.account_budget VALUES ('from@example.invalid', 86400, 0);\n"
            + register([entry(today)])
            + "\\echo @HELD\n"
            + prepare
            + state
            + "SELECT count(*) FROM drive_briefing.open_rounds();\n"
            + "SELECT count(*) FROM general_mail.claim(1);\n"
            + "UPDATE research_mail.telegram_channel SET enabled = true;\n"
            + "\\echo @RESUMED\n"
            + prepare
            + "UPDATE drive_briefing.round SET telegram_intent_at = now() - interval '1 hour';\n"
            + "\\echo @CUT\n"
            + "SELECT count(*) FROM drive_briefing.open_rounds();\n"
            + state
            + "SELECT problems FROM drive_briefing.recent_problems();\n"
        )
        self.assertEqual(
            ["none", "pending", "0", "0"],
            out["HELD"],
            "a held round takes no place, and the mail waits for the budget",
        )
        self.assertEqual([WORLD], out["RESUMED"])
        self.assertEqual(["0", "unknown", "1"], out["CUT"], "never sent twice")

    def test_an_empty_row_gives_way_to_the_round_and_overlapping_runs_send_once(self):
        today = str(datetime.datetime.now(KST).date())
        state = "SELECT state, log_count FROM drive_briefing.round;\n"
        out = self.load(
            "UPDATE drive_briefing.source SET seeded = true;\n\\echo @EMPTY\n"
            + register([entry(today, record="empty")])
            + state
            + register([entry(today)])
            + state
            + register([entry(today, record="empty")])
            + state
            + "\\echo @MARKED\n"
            + register([entry(today, "adhoc", "backfilled", complete=True)])
            + register([entry(today, "adhoc", count=5, complete=True)])
            + "SELECT state, log_count FROM drive_briefing.round WHERE slot = 'adhoc';\n"
            + "DELETE FROM drive_briefing.round WHERE slot = 'adhoc';\n"
        )
        self.assertEqual(["1", "1", "pending|5"], out["MARKED"])
        self.assertEqual(
            ["1", "recorded|3", "1", "pending|3", "0", "pending|3"], out["EMPTY"]
        )
        # The round is ready and only its message is open, as after a held channel;
        # then two sessions keep their transaction open at the same time.
        prepare = (
            "SELECT route FROM drive_briefing.prepare_round((SELECT round_id FROM "
            "drive_briefing.round), '', 1, '[]', 'L', 'S', 'm', 't');\n"
        )
        switch = "UPDATE research_mail.telegram_channel SET enabled = {};\n"
        held = switch.format("false") + prepare + switch.format("true")
        self.assertEqual(0, psql_markers(self.name, held)[0].returncode)
        script = (
            "\\pset tuples_only on\n\\pset format unaligned\nBEGIN;\n\\echo @R\n"
            + prepare
            + "\\echo @END\nSELECT 1 FROM pg_sleep(2);\nCOMMIT;\n"
        )
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            both = list(pool.map(psql_markers, [self.name] * 2, [script] * 2))
        for res, _ in both:
            self.assertEqual(0, res.returncode, res.stderr)
        self.assertCountEqual([["none"], [WORLD]], [o["R"] for _, o in both])

    def test_an_expired_mail_is_told_once_and_telegram_goes_on(self):
        old = datetime.datetime.now(KST).date() - datetime.timedelta(days=3)
        out = self.load(
            "UPDATE research_mail.telegram_channel SET enabled = false;\n"
            "INSERT INTO drive_briefing.round (job_id, round_date, slot, state) "
            f"VALUES ('{WORLD}', '{old}', 'am', 'pending');\n\\echo @R\n"
            "SELECT route FROM drive_briefing.prepare_round((SELECT round_id FROM "
            "drive_briefing.round), '', 1, '[]', 'L', 'S', 'm', 't');\n"
            "SELECT mail_outcome FROM drive_briefing.round;\n"
            "SELECT problems FROM drive_briefing.recent_problems();\n"
            "SELECT count(*) FROM drive_briefing.open_rounds();\n"
            "UPDATE research_mail.telegram_channel SET enabled = true;\n"
            "SELECT count(*) FROM drive_briefing.open_rounds();\n"
        )
        self.assertEqual(["none", "expired", "1", "0", "1"], out["R"])

    def test_a_missing_round_is_told_once_unless_the_send_failed(self):
        def claim(run_id, slot="am"):
            missing = json.dumps(
                [{"job_id": WORLD, "date": "2026-12-24", "slot": slot}]
            )
            return (
                "SELECT chat_id, jsonb_array_length(items) "
                f"FROM drive_briefing.claim_missing('{missing}', '{run_id}');\n"
            )

        def record(run_id, state):
            return (
                "SELECT recorded FROM "
                f"drive_briefing.record_missing('{run_id}', '{state}');\n"
            )

        out = self.load(
            "\\echo @ONE\n"
            + claim("r1")
            + claim("r2")
            + record("r1", "failed")
            + claim("r3")
            + record("r3", "sent")
            + claim("r4")
            + "\\echo @CUT\n"
            + claim("r6", "night")
            + "UPDATE drive_briefing.missing_alert SET updated_at = now() - interval '1 hour' WHERE slot = 'night';\n"
            + claim("r7", "night")
            + "SELECT state FROM drive_briefing.missing_alert WHERE slot = 'night';\n"
            + "\\echo @OFF\n"
            + "UPDATE research_mail.telegram_destination SET enabled = false;\n"
            + claim("r5", "pm")
            + "SELECT count(*) FROM drive_briefing.missing_alert WHERE slot = 'pm';\n"
        )
        self.assertEqual(["-1002|1", "1", "-1002|1", "1"], out["ONE"])
        self.assertEqual(["-1002|1", "unknown"], out["CUT"], "never told twice")
        self.assertEqual(["0"], out["OFF"], "an alert nobody gets is not spent")


if __name__ == "__main__":
    unittest.main()
