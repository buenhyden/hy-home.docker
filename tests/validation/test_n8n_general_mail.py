"""General email contract (E-EMAIL) on the real SQL.

The submission, authorization, idempotency, account budget and result rules
live in ``general-mail/ledger.sql``. The integration class loads it, after the
research-mail ledger it reads for the shared account budget, into a throwaway
PostgreSQL with no network; no SMTP server exists here.
"""

import json
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid

from tests.validation.test_n8n_research_mail import (
    INTEGRATION,
    RUNNER,
    PgCase,
    docker,
    psql_markers,
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKLOADS = ROOT / "infra/07-workflow/n8n/workloads"
GM = WORKLOADS / "general-mail"
SQL = GM / "ledger.sql"
FLOW = GM / "general-mail-send.json"
N8N_IMAGE = "hyhome/n8n:3.5.6-local"
FUTURE = "2100-01-01T00:00:00Z"


class ContractText(unittest.TestCase):
    def test_functions_exist_and_no_real_address_is_committed(self):
        text = SQL.read_text(encoding="utf-8")
        for fn in (
            "payload_hash",
            "render",
            "submit",
            "account_used",
            "admit_research",
            "claim",
            "prepare",
            "begin_send",
            "record",
            "mail_alert",
            "mail_alert_told",
        ):
            self.assertIn(f"FUNCTION general_mail.{fn}(", text)
        self.assertNotRegex(text, r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]")
        self.assertIn("research_mail.delivery_ledger", text)


def flow_node(name):
    return next(
        n
        for n in json.loads(FLOW.read_text(encoding="utf-8"))["nodes"]
        if n["name"] == name
    )


class SenderFlow(unittest.TestCase):
    def test_committed_flow_is_the_generator_output(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(
                [sys.executable, str(GM / "generate_flow.py"), out],
                check=True,
                capture_output=True,
            )
            self.assertEqual(
                FLOW.read_bytes(), (pathlib.Path(out) / FLOW.name).read_bytes()
            )

    def test_inactive_bounded_single_recipient(self):
        flow = json.loads(FLOW.read_text(encoding="utf-8"))
        self.assertFalse(flow["active"])
        self.assertEqual(390, flow["settings"]["executionTimeout"])
        self.assertEqual("none", flow["settings"]["saveDataSuccessExecution"])
        types = {n["type"] for n in flow["nodes"]}
        self.assertEqual(
            {
                "n8n-nodes-base.scheduleTrigger",
                "n8n-nodes-base.postgres",
                "n8n-nodes-base.code",
                "n8n-nodes-base.emailSend",
                "n8n-nodes-base.if",
                "n8n-nodes-base.telegram",
                "n8n-nodes-base.slack",
            },
            types,
            "no sub-workflow or HTTP node",
        )
        for n in flow["nodes"]:
            self.assertNotIn("credentials", n, n["name"])
        send = flow_node("Send Email")
        p = send["parameters"]
        # Every mail carries the approved text; the page is another form of it.
        self.assertEqual("both", p["emailFormat"])
        for field, name in (
            ("text", "body_text"),
            ("html", "html"),
            ("toEmail", "to_address"),
            ("fromEmail", "from_address"),
            ("subject", "subject"),
        ):
            self.assertEqual(
                f"={{{{ $('Claimed Request').first().json.{name} }}}}", p[field]
            )
        self.assertEqual(
            {"appendAttribution": False, "allowUnauthorizedCerts": False},
            p["options"],
            "no CC/BCC/attachments; TLS verification kept",
        )
        self.assertFalse(send["retryOnFail"])
        self.assertEqual("continueErrorOutput", send["onError"])
        for name, fn in (
            ("Claim Request", "prepare"),
            ("Begin Send", "begin_send"),
            ("Record Result", "record"),
        ):
            self.assertIn(f"general_mail.{fn}(", flow_node(name)["parameters"]["query"])

    def test_nothing_reaches_the_mail_server_before_begin_send(self):
        flow = json.loads(FLOW.read_text(encoding="utf-8"))
        into = [
            source
            for source, out in flow["connections"].items()
            for branch in out["main"]
            for link in branch
            if link["node"] == "Send Email"
        ]
        self.assertEqual(["Begin Send"], into)
        # A refused begin must stop the run.
        self.assertNotIn("onError", flow_node("Begin Send"))

    def test_the_alert_needs_no_task_runner_and_no_run_of_the_mail(self):
        flow = json.loads(FLOW.read_text(encoding="utf-8"))
        way, name = [], "Every 10 Minutes (Alert)"
        while name:
            way.append(name)
            links = flow["connections"].get(name, {"main": [[]]})["main"][0]
            name = links[0]["node"] if links else None
        self.assertEqual(["Mails To Tell", "Any?", "Send Telegram", "Told"], way[1:])
        for name in way:
            self.assertNotEqual("n8n-nodes-base.code", flow_node(name)["type"])
            if name != "Send Telegram":
                self.assertNotIn("onError", flow_node(name), "a refusal is told again")
        # What Telegram does not take goes to Slack, and only then counts as told.
        self.assertEqual("continueErrorOutput", flow_node("Send Telegram")["onError"])
        ways = flow["connections"]["Send Telegram"]["main"]
        self.assertEqual("Send Slack", ways[1][0]["node"])
        self.assertEqual(
            "Told", flow["connections"]["Send Slack"]["main"][0][0]["node"]
        )
        self.assertEqual("n8n-nodes-base.slack", flow_node("Send Slack")["type"])
        self.assertNotIn("onError", flow_node("Send Slack"), "told by the next run")
        fields = flow_node("Send Telegram")["parameters"]["additionalFields"]
        self.assertEqual("HTML", fields["parse_mode"])

    def test_slack_gets_the_alert_as_plain_text(self):
        folder = FLOW.parents[1]
        alert = "🔴 <b>메일 1건</b>\n<b>&lt;!channel&gt; &amp; &quot;x&quot;</b>"
        for file, name, source, field in (
            (FLOW, "Send Slack", "Mails To Tell", "alert"),
            (
                folder / "error-alert/error-alert.json",
                "Send Slack",
                "New Error",
                "text",
            ),
            (
                folder / "drive-briefing/drive-briefing-missing.json",
                "Send Slack (Missing)",
                "Compose Alert",
                "text",
            ),
        ):
            nodes = json.loads(file.read_text(encoding="utf-8"))["nodes"]
            sent = next(n for n in nodes if n["name"] == name)["parameters"]
            self.assertEqual("#n8n-notification", sent["channelId"]["value"])
            self.assertFalse(sent["otherOptions"]["mrkdwn"])
            js = f"const $ = (n) => ({{ first: () => ({{ json: {{ [n === '{source}' ? '{field}' : 'x']: process.argv[1] }} }}) }});"
            expression = sent["text"].removeprefix("={{").removesuffix("}}")
            res = subprocess.run(
                ["node", "-e", f"{js}process.stdout.write({expression})", alert],
                capture_output=True,
                text=True,
                check=True,
            )
            # Slack shows the three escapes as characters, so nobody can be called.
            self.assertEqual(
                '(Telegram 발송 실패로 Slack에 보냄)\n🔴 메일 1건\n&lt;!channel&gt; &amp; "x"',
                res.stdout,
            )

    def page(self, text, subject="제목"):
        item = {"request_id": str(uuid.uuid4()), "to_address": "to@example.com"}
        item |= {"subject": subject, "body_text": text}
        code = flow_node("Claimed Request")["parameters"]["jsCode"]
        res = subprocess.run(
            ["node", "-e", RUNNER, code, "{}", "0"],
            input=json.dumps([item, {"success": True}]),
            capture_output=True,
            text=True,
            check=True,
        )
        out = json.loads(res.stdout)["ok"]
        self.assertEqual(1, len(out))
        self.assertEqual(text, out[0]["body_text"], "the text stays as approved")
        return out[0]["html"]

    BRIEFING = (
        "[확인 전] 안내\n\n뉴스 · 오전 · 1건\n\n분석 보고서: https://docs.example.com/r\n\n"
        "■ 개요\n- 항목: 1건\n\n■ 먼저 볼 것\n- 속보: 첫 제목\n\n■ 경제 (1건)\n\n"
        "1. [높음] 첫 제목\n   핵심 내용: 요약: 둘\n   원문: https://www.news.example.com/a?b=1&c=2"
    )

    def test_a_briefing_becomes_a_report_page(self):
        html = self.page(self.BRIEFING)
        self.assertIn(">뉴스 · 오전 · 1건</h1>", html)
        self.assertIn('href="https://docs.example.com/r"', html)
        self.assertIn(">분석 보고서 열기 · docs.example.com</a>", html)
        self.assertEqual(3, html.count("<h2 "))
        self.assertIn(">높음</span>1. 첫 제목</h3>", html)
        self.assertNotIn(">핵심 내용</td>", html, "the first sentence is no table row")
        self.assertIn(">요약: 둘</p>", html)
        self.assertIn(">1</div>", html, "the number of items is a tile")
        self.assertIn('<div lang="ko" dir="ltr">', html, "Gmail drops the html element")
        self.assertEqual(html.count("<table"), html.count('role="presentation"'))
        self.assertIn("<li>속보: 첫 제목</li>", html, "a colon makes no table here")
        self.assertIn('href="https://www.news.example.com/a?b=1&amp;c=2"', html)
        self.assertIn("원문 보기 · news.example.com", html)
        self.assertNotIn("■", html)
        for tag in ("table", "ul", "div", "td", "tr", "p", "h2", "h3", "a", "span"):
            opened = len(re.findall(rf"<{tag}[ >]", html))
            self.assertEqual(opened, html.count(f"</{tag}>"), tag)

    def test_a_rank_without_a_tile_is_written_out(self):
        text = self.BRIEFING.replace(
            "1건\n\n■ 먼저", "5건 (중요도 높음 1 · 상 4)\n\n■ 먼저"
        )
        self.assertIn(">중요도: 높음 1 · 상 4</p>", self.page(text))
        self.assertNotIn(">중요도: ", self.page(self.BRIEFING))

    def test_cards_close_whatever_lines_they_have(self):
        head = "[확인 전] 안내\n\n제목\n\n■ 경제 (4건)\n\n"
        for cards in (
            "1. 줄 없음\n\n2. 둘\n   출처: a\n\n3. 셋\n   핵심 내용: b\n   출처: c",
            "1. 줄 없음\n\n■ 제목만 싣는 항목 (1건)\n- 넷\n  - 원문: https://e.example/x",
            "1. 넷\n   원문: https://e.example/x\n\n끝",
        ):
            html = self.page(head + cards)
            self.assertNotIn("pre-wrap", html)
            for tag in ("table", "div", "ul", "h3", "p", "tr"):
                opened = len(re.findall(rf"<{tag}[ >]", html))
                self.assertEqual(opened, html.count(f"</{tag}>"), (tag, cards))

    def test_other_mails_get_sections_and_lists(self):
        text = "[요약]\n- 이상 2건\n- 기준: 07:10\n\n[Docker] host\n- 재시작\n  - a (1회)\n- 끝"
        html = self.page(text, "[일일 상태] 제목")
        self.assertIn(">[일일 상태] 제목</h1>", html)
        self.assertEqual(2, html.count("<h2 "))
        self.assertRegex(html, r"<p [^>]*background:#fee2e2\">이상 2건</p>")
        self.assertIn("</span>멈춤</li>", self.page("[먼저 볼 것]\n- [높음] 멈춤"))
        self.assertEqual(html.count("<ul"), html.count("</ul>"))
        self.assertIn("알림 한 줄</p>", self.page("알림 한 줄"))

    def test_text_of_a_mail_cannot_become_markup_or_a_false_link(self):
        evil = "<img src=x onerror=1>\"'&"
        for text in (
            evil,
            self.BRIEFING.replace("첫 제목", evil),
            f"[{evil[:20]}]\n- {evil}",
        ):
            html = self.page(text, evil)
            self.assertNotIn("<img", html)
            self.assertNotIn("onerror=1>", html)
        for url in (
            "https://bank.example@evil.example/",
            "http://plain.example/",
            "javascript:alert(1)",
            'https://e.example/"onmouseover="x',
        ):
            with self.subTest(url=url):
                html = self.page(f"분석 보고서: {url}\n\n본문 {url}")
                self.assertNotIn("분석 보고서 열기", html)
                self.assertNotIn('href="https://bank', html)
                self.assertNotIn('onmouseover="', html)
                self.assertNotIn('href="http:', html)
                self.assertNotIn('href="javascript', html)

    def test_a_strange_rank_keeps_the_layout(self):
        for rank in ("constructor", "__proto__", "toString"):
            html = self.page(self.BRIEFING.replace("[높음]", f"[{rank}]"))
            self.assertIn(f">{rank}</span>1. 첫 제목", html)

    def test_an_address_is_never_linked_in_part(self):
        url = "https://e.example/it's/a"
        html = self.page(f"본문 {url} 끝")
        self.assertIn('href="https://e.example/it&#39;s/a"', html)

    def test_nothing_is_loaded_from_outside(self):
        html = self.page(self.BRIEFING)
        for part in ("<img", "<link", "<script", "url(", "@import", "<style"):
            self.assertNotIn(part, html)

    def test_a_page_that_grows_too_large_falls_back_to_the_text(self):
        item = "\n\n1. [높음] 제목\n   핵심 내용: " + "가" * 100
        html = self.page("[확인 전] 안내\n\n제목" + item * 250)
        self.assertIn("white-space:pre-wrap", html)
        self.assertIn("핵심 내용", html)

    def classify(self, item):
        res = subprocess.run(
            [
                "node",
                "-e",
                RUNNER,
                flow_node("Classify Send")["parameters"]["jsCode"],
                json.dumps(
                    {
                        "Claimed Request": [
                            {"request_id": "r1", "generation": "7", "attempts": 1}
                        ]
                    }
                ),
                "0",
            ],
            # The shared RUNNER reads the items on stdin (one argument is
            # capped at 128 KiB on Linux).
            input=json.dumps([item]),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(res.stdout)["ok"][0]

    def test_classifier_keeps_unclear_answers_unknown(self):
        ok = self.classify(
            {"accepted": ["to@example.com"], "rejected": [], "messageId": "<m@x>"}
        )
        self.assertEqual(
            ("sent", "<m@x>", "7"), (ok["state"], ok["receipt"], ok["generation"])
        )
        cases = {
            "ETIMEDOUT": "unknown",
            "Connection closed unexpectedly": "unknown",
            "Greeting never received": "deferred",
            "Invalid login: 535 5.7.8 rejected": "failed",
            "550 5.1.1 no such user": "failed",
            "421 4.7.0 try later": "deferred",
        }
        for error, state in cases.items():
            with self.subTest(error=error):
                self.assertEqual(state, self.classify({"error": error})["state"])
        self.assertEqual(
            "unknown",
            self.classify({"accepted": ["to@example.com"], "rejected": []})["state"],
            "accepted without a receipt is not recorded as sent",
        )


def submit(
    key,
    recipient="owner",
    subject="Ops notice",
    body="body",
    approval="NULL",
    producer="n8n-ops",
    expires=FUTURE,
    vars=None,
    not_before="NULL",
):
    lit = lambda v, q: "NULL" if v is None else f"${q}${v}${q}$"  # noqa: E731
    extra = "" if vars is None else f", '{json.dumps(vars)}'::jsonb"
    return (
        "SELECT coalesce(request_id::text, '-') || '|' || coalesce(state, '-') || '|' || outcome "
        f"FROM general_mail.submit('{producer}', '{key}', 'ops-notice', '{recipient}', 'main', "
        f"'ops-notice', 1, {lit(subject, 's')}, {lit(body, 'b')}, {not_before}, '{expires}', "
        f"{approval}{extra});\n"
    )


SETUP = """
INSERT INTO research_mail.email_channel (channel, enabled, last_seq, from_address, fallback_enabled, activated_at)
  VALUES ('email', true, 0, 'from@example.com', false, '2026-01-01T00:00:00Z');
INSERT INTO general_mail.recipient VALUES ('owner', 'to@example.com', true), ('other', 'other@example.com', true);
INSERT INTO general_mail.sender_profile VALUES ('main', 'from@example.com', true);
INSERT INTO general_mail.registration VALUES ('n8n-ops', 'ops-notice', 'owner', 'main', 'ops-notice', 1, true);
INSERT INTO general_mail.producer_role VALUES ('postgres', 'n8n-ops');
INSERT INTO general_mail.template VALUES ('ops-notice', 1, 'Ops notice', 'body', '{}');
"""
TEMPLATED = (
    "UPDATE general_mail.template SET subject_template = 'Ops: {{service}}', "
    "body_template = 'Service {{service}} is {{status}}.', allowed_vars = '{service,status}';\n"
)
VARS = {"service": "n8n", "status": "down"}


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class GeneralMailSql(PgCase):
    def load(self, name, extra=""):
        script = (
            "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
        )
        script += (WORKLOADS / "research-mail/ledger.sql").read_text(encoding="utf-8")
        script += SQL.read_text(encoding="utf-8")
        script += SETUP + extra
        return psql_markers(name, script)

    def test_submit_authorization_idempotency_and_validation(self):
        name = self.start_pg("gm-submit")
        approval = str(uuid.uuid4())
        approve = (
            f"INSERT INTO general_mail.approval SELECT '{approval}', general_mail.payload_hash("
            f"'n8n-ops', 'ops-notice', 'other', 'main', 'ops-notice', 1, 'Ops notice', 'body', NULL, "
            f"'{FUTURE}'), 'owner', now() + interval '1 hour';\n"
        )
        res, out = self.load(
            name,
            "\\echo @REG\n"
            + submit("key-reg-0001")
            + "\\echo @DUP\n"
            + submit("key-reg-0001")
            + "\\echo @CONFLICT\n"
            + submit("key-reg-0001", body="changed")
            + "\\echo @OTHER\n"
            + submit("key-oth-0001", recipient="other")
            + approve
            + "\\echo @APPROVED\n"
            + submit("key-oth-0002", recipient="other", approval=f"'{approval}'")
            + "\\echo @TAMPERED\n"
            + submit(
                "key-oth-0003",
                recipient="other",
                body="other body",
                approval=f"'{approval}'",
            )
            + "\\echo @SUBJECT\n"
            + submit("key-bad-0001", subject="a\nBcc: x@example.com")
            + "\\echo @EXPIRED\n"
            + submit("key-exp-0001", expires="2000-01-01T00:00:00Z")
            + "\\echo @UNKNOWNRCPT\n"
            + submit("key-unk-0001", recipient="nobody")
            + "\\echo @IMPOSTOR\n"
            + submit("key-imp-0001", producer="other-producer")
            + "\\echo @ROWS\nSELECT count(*) FROM general_mail.request;\n",
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        rid = out["REG"][0].split("|")[0]
        self.assertTrue(out["REG"][0].endswith("|queued|accepted"), out["REG"])
        self.assertEqual(
            [f"{rid}|queued|duplicate"],
            out["DUP"],
            "same key and payload: the original",
        )
        self.assertEqual([f"{rid}|queued|idempotency_conflict"], out["CONFLICT"])
        self.assertEqual(
            ["-|-|needs_approval"],
            out["OTHER"],
            "unregistered recipient needs approval",
        )
        self.assertTrue(
            out["APPROVED"][0].endswith("|queued|accepted"), out["APPROVED"]
        )
        self.assertEqual(
            ["-|-|needs_approval"],
            out["TAMPERED"],
            "an approval covers one payload only",
        )
        self.assertEqual(
            ["-|-|invalid_subject"], out["SUBJECT"], "header injection refused"
        )
        self.assertEqual(["-|-|expired"], out["EXPIRED"])
        self.assertEqual(["-|-|recipient_not_allowed"], out["UNKNOWNRCPT"])
        self.assertEqual(
            ["-|-|producer_not_allowed"],
            out["IMPOSTOR"],
            "producer comes from the session role map",
        )
        self.assertEqual(["2"], out["ROWS"])

    def test_registered_request_must_be_the_template_rendering(self):
        name = self.start_pg("gm-tpl")
        approval = str(uuid.uuid4())
        evil = "Click https://evil.example.com"
        approve = (
            f"INSERT INTO general_mail.approval SELECT '{approval}', general_mail.payload_hash("
            f"'n8n-ops', 'ops-notice', 'owner', 'main', 'ops-notice', 1, 'Ops: n8n', '{evil}', NULL, "
            f"'{FUTURE}'), 'owner', now() + interval '1 hour';\n"
        )
        res, out = self.load(
            name,
            TEMPLATED
            + "\\echo @MATCH\n"
            + submit(
                "key-tpl-0001",
                subject="Ops: n8n",
                body="Service n8n is down.",
                vars=VARS,
            )
            + "\\echo @RENDERED\n"
            + submit("key-tpl-0002", subject=None, body=None, vars=VARS)
            + "\\echo @STORED\nSELECT subject || '|' || body_text FROM general_mail.request"
            " WHERE idempotency_key = 'key-tpl-0002';\n"
            + "\\echo @MISMATCH\n"
            + submit("key-tpl-0003", subject="Ops: n8n", body=evil, vars=VARS)
            + "\\echo @EXTRAVAR\n"
            + submit(
                "key-tpl-0004",
                subject="Ops: n8n",
                body="Service n8n is down.",
                vars={**VARS, "url": "https://evil.example.com"},
            )
            + "\\echo @NOVARS\n"
            + submit(
                "key-tpl-0005",
                subject="Ops: {{service}}",
                body="Service {{service}} is {{status}}.",
            )
            + "\\echo @INJECT\n"
            + submit(
                "key-tpl-0006",
                subject="Ops: x",
                body="Service x is x.",
                vars={"service": "{{status}}", "status": "x"},
            )
            + approve
            + "\\echo @APPROVED\n"
            + submit(
                "key-tpl-0007",
                subject="Ops: n8n",
                body=evil,
                vars=VARS,
                approval=f"'{approval}'",
            )
            + "\\echo @ROWS\nSELECT authorized_by || ':' || count(*) FROM general_mail.request"
            " GROUP BY authorized_by ORDER BY 1;\n",
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertTrue(out["MATCH"][0].endswith("|queued|accepted"), out["MATCH"])
        self.assertTrue(
            out["RENDERED"][0].endswith("|queued|accepted"), out["RENDERED"]
        )
        self.assertEqual(["Ops: n8n|Service n8n is down."], out["STORED"])
        for key in ("MISMATCH", "EXTRAVAR", "NOVARS", "INJECT"):
            with self.subTest(case=key):
                self.assertEqual(["-|-|template_mismatch"], out[key])
        self.assertTrue(
            out["APPROVED"][0].endswith("|queued|accepted"),
            "an approval bound to the payload still covers a non-template body",
        )
        self.assertEqual(["approved:1", "registered:2"], out["ROWS"])

    def test_payload_hash_ignores_the_session_time_zone(self):
        name = self.start_pg("gm-tz")
        nb = "'2099-06-01T12:00:00Z'"
        h = (
            "SELECT general_mail.payload_hash('n8n-ops', 'ops-notice', 'owner', 'main', "
            f"'ops-notice', 1, 'Ops notice', 'body', {nb}, '{FUTURE}');\n"
        )
        res, out = self.load(
            name,
            "SET TimeZone = 'UTC';\n"
            + submit("key-tz-0001", not_before=nb)
            + "\\echo @UTC\n"
            + h
            + "SET TimeZone = 'Asia/Seoul';\n\\echo @SEOUL\n"
            + h
            + "\\echo @AGAIN\n"
            + submit("key-tz-0001", not_before=nb),
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual(out["UTC"], out["SEOUL"])
        self.assertTrue(out["AGAIN"][0].endswith("|queued|duplicate"), out["AGAIN"])

    def test_interrupted_send_becomes_unknown_and_keeps_its_slot(self):
        name = self.start_pg("gm-stale")
        res, out = self.load(
            name,
            submit("key-stl-0001")
            + submit("key-stl-0002")
            + "INSERT INTO general_mail.account_budget VALUES ('from@example.com', 86400, 1);\n"
            + "SELECT request_id FROM general_mail.claim(1);\n"
            + "UPDATE general_mail.request SET sending_at = now() - interval '601 seconds'"
            " WHERE state = 'sending';\n"
            + "\\echo @NEXT\nSELECT request_id FROM general_mail.claim(2);\n"
            + "\\echo @STATES\nSELECT state || ':' || coalesce(reason, '-') FROM general_mail.request"
            " ORDER BY created_at;\n",
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual([], out.get("NEXT", []), "the unknown still uses the budget")
        self.assertEqual(["unknown:execution_timeout", "queued:-"], out["STATES"])

    def test_a_run_lost_before_the_send_gives_the_request_back(self):
        name = self.start_pg("gm-lost")
        prep = "SELECT subject || '|' || attempts FROM general_mail.prepare({g});\n"
        age = (
            "UPDATE general_mail.request SET sending_at = now() - interval '{s} seconds'"
            " WHERE state = 'sending';\n"
        )
        begin = (
            "SELECT count(general_mail.begin_send(request_id, {g}))"
            " FROM general_mail.request WHERE subject = 'first';\n"
        )
        state = (
            "SELECT state || ':' || coalesce(reason, '-') || ':' || attempts"
            " FROM general_mail.request WHERE subject = 'first';\n"
        )
        res, out = self.load(
            name,
            submit("key-lost-001")
            + "UPDATE general_mail.request SET subject = 'first';\n"
            + "\\echo @TAKEN\n"
            + prep.format(g=1)
            + age.format(s=300)
            + "\\echo @EARLY\n"
            + prep.format(g=2)
            + age.format(s=401)
            + "\\echo @AGAIN\n"
            + prep.format(g=3)
            # The lost run wakes up: it may not send.
            + "\\set ON_ERROR_STOP 0\n\\echo @LATE\n"
            + begin.format(g=1)
            + "\\set ON_ERROR_STOP 1\n"
            + "\\echo @LOSSES\n"
            # More losses than the three attempts of a refused send.
            + "".join(age.format(s=401) + prep.format(g=g) for g in (4, 5, 6))
            + "\\echo @MANY\n"
            + state
            + "\\echo @REST\n"
            # A new request goes before one that keeps failing.
            + submit("key-lost-002")
            + age.format(s=401)
            + "\\echo @NEWFIRST\n"
            + prep.format(g=7)
            + "\\echo @THEN\n"
            + prep.format(g=8)
            + "\\echo @BEGUN\n"
            + begin.format(g=8)
            + "\\set ON_ERROR_STOP 0\n\\echo @TWICE\n"
            + begin.format(g=8)
            + "\\set ON_ERROR_STOP 1\n"
            + "UPDATE general_mail.request SET sending_at = now() - interval '601 seconds'"
            " WHERE subject = 'first';\n"
            + "\\echo @UNCLEAR\nSELECT count(*) FROM general_mail.prepare(9);\n"
            + state,
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual(["first|1"], out["TAKEN"])
        self.assertEqual([], out.get("EARLY", []), "the run may still be alive")
        self.assertEqual(["first|1"], out["AGAIN"], "nothing was sent: no attempt used")
        self.assertEqual([], out.get("LATE", []))
        self.assertEqual(["sending:not_started:1"], out["MANY"])
        self.assertEqual(["Ops notice|1"], out["NEWFIRST"])
        self.assertEqual(["first|1"], out["THEN"])
        self.assertEqual(["1"], out["BEGUN"])
        self.assertEqual([], out.get("TWICE", []), "one run sends once")
        self.assertEqual(["0", "unknown:execution_timeout:1"], out["UNCLEAR"])
        self.assertEqual(2, res.stderr.count("this run may not send"))

    def test_a_request_given_back_and_taken_by_the_old_flow_is_sent_once(self):
        name = self.start_pg("gm-back")
        age = "UPDATE general_mail.request SET sending_at = now() - interval '{s} seconds';\n"
        res, out = self.load(
            name,
            submit("key-back-001")
            + "SELECT request_id FROM general_mail.prepare(1);\n"
            + age.format(s=401)
            + "\\echo @OLD\nSELECT count(*) FROM general_mail.claim(2);\n"
            + age.format(s=601)
            + "\\echo @NEXT\nSELECT count(*) FROM general_mail.claim(3);\n"
            + "SELECT state || ':' || reason FROM general_mail.request;\n",
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual(["1"], out["OLD"])
        self.assertEqual(["0", "unknown:execution_timeout"], out["NEXT"])

    def test_a_mail_that_did_not_go_out_is_told_once_for_each_state(self):
        name = self.start_pg("gm-tell")
        chat = (
            "INSERT INTO research_mail.telegram_destination (job_id, chat_id, enabled)"
            " VALUES ('drive-missing', '42', {on});\n"
            "UPDATE research_mail.telegram_channel SET enabled = true WHERE channel = 'telegram';\n"
            "INSERT INTO research_mail.telegram_channel (channel, enabled, last_seq)"
            " SELECT 'telegram', true, 0 WHERE NOT EXISTS (SELECT 1 FROM research_mail.telegram_channel);\n"
        )
        look = "SELECT chat_id || '|' || (alert LIKE '%{text}%') FROM general_mail.mail_alert();\n"
        told = "SELECT general_mail.mail_alert_told(told) FROM general_mail.mail_alert();\n"
        res, out = self.load(
            name,
            submit("key-tell-001")
            + "UPDATE general_mail.request SET subject = 'a <b> & c';\n"
            + "\\echo @NOCHAT\nUPDATE general_mail.request SET state = 'failed';\n"
            + look.format(text="%")
            + chat.format(on="true")
            + "UPDATE general_mail.request SET state = 'queued';\n"
            + "\\echo @YOUNG\n"
            + look.format(text="%")
            + "UPDATE general_mail.request SET created_at = now() - interval '61 minutes';\n"
            + "\\echo @LATE\n"
            + look.format(text="a &lt;b&gt; &amp; c%1시간 넘게")
            + look.format(text="1시간 넘게")
            + told
            + look.format(text="%")
            + "UPDATE general_mail.request SET state = 'unknown';\n"
            + "\\echo @WORSE\n"
            + look.format(text="이미 도착했을 수")
            + told
            + look.format(text="%")
            + "UPDATE general_mail.request SET state = 'sent', told = NULL;\n"
            + "\\echo @SENT\n"
            + look.format(text="%"),
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual([], out.get("NOCHAT", []))
        self.assertEqual([], out.get("YOUNG", []))
        self.assertEqual(["42|true", "42|true", "1"], out["LATE"])
        self.assertEqual(["42|true", "1"], out["WORSE"])
        self.assertEqual([], out.get("SENT", []))

    def test_a_request_given_back_after_its_expiry_is_not_sent(self):
        name = self.start_pg("gm-late")
        res, out = self.load(
            name,
            submit("key-late-001")
            + "SELECT request_id FROM general_mail.prepare(1);\n"
            + "UPDATE general_mail.request SET sending_at = now() - interval '401 seconds',"
            " expires_at = now() - interval '1 second';\n"
            + "\\echo @NEXT\nSELECT count(*) FROM general_mail.prepare(2);\n"
            + "SELECT state FROM general_mail.request;\n",
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual(["0", "expired"], out["NEXT"])

    def test_flow_imports_inactive_into_n8n_3_4_4(self):
        script = (
            "set -e; n8n import:workflow --input=/in/general-mail-send.json >/dev/null 2>&1; "
            "n8n export:workflow --all --output=/tmp/x.json >/dev/null 2>&1; "
            "node -e \"const w=require('/tmp/x.json');process.stdout.write(JSON.stringify(w.map(f=>[f.id,f.active,f.nodes.length])))\""
        )
        res = docker(
            "run",
            "--rm",
            "--network",
            "none",
            "-v",
            f"{GM}:/in:ro",
            "-e",
            f"N8N_ENCRYPTION_KEY={uuid.uuid4().hex}",
            "--entrypoint",
            "sh",
            N8N_IMAGE,
            "-c",
            script,
            timeout=600,
        )
        self.assertEqual(0, res.returncode, res.stderr[-500:])
        flow = json.loads(FLOW.read_text(encoding="utf-8"))
        self.assertEqual(
            [[flow["id"], False, len(flow["nodes"])]],
            json.loads(res.stdout.strip().splitlines()[-1]),
        )

    def test_budget_generation_and_unknown(self):
        name = self.start_pg("gm-claim")
        claim = "SELECT request_id || '|' || to_address || '|' || attempts FROM general_mail.claim({g});\n"
        sending = (
            "(SELECT request_id FROM general_mail.request WHERE state = 'sending')"
        )
        res, out = self.load(
            name,
            submit("key-bud-0001")
            + submit("key-bud-0002")
            + submit("key-bud-0003")
            + "INSERT INTO general_mail.account_budget VALUES ('from@example.com', 86400, NULL);\n"
            + "\\echo @NOBUDGET\n"
            + claim.format(g=1)
            + "UPDATE general_mail.account_budget SET max_messages = 2;\n"
            + "INSERT INTO research_mail.delivery_ledger (channel, report_id, delivery_seq, job_id, state, generation)"
            " VALUES ('email', gen_random_uuid(), 1, 'jobA', 'sent', 1);\n"
            + "\\echo @FIRST\n"
            + claim.format(g=1)
            + "\\echo @FULL\n"
            + claim.format(g=1)
            + f"\\echo @LATE\nSELECT * FROM general_mail.record({sending}, 9, 'sent', '', 'smtp:{'a' * 64}', NULL);\n"
            + f"\\echo @NORECEIPT\nSELECT * FROM general_mail.record({sending}, 1, 'sent', '', '', NULL);\n"
            + f"\\echo @UNKNOWN\nSELECT state FROM general_mail.record({sending}, 1, 'unknown', 'smtp_timeout', '', NULL);\n"
            + "\\echo @AFTER\n"
            + claim.format(g=2)
            + "\\echo @STATES\nSELECT state || ':' || count(*) FROM general_mail.request GROUP BY state ORDER BY state;\n",
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual(
            [], out.get("NOBUDGET", []), "max_messages NULL: nothing is sent"
        )
        self.assertEqual(
            1, len(out["FIRST"]), "one slot left (the research email counts)"
        )
        self.assertTrue(out["FIRST"][0].endswith("|to@example.com|1"), out["FIRST"])
        self.assertEqual([], out.get("FULL", []), "budget of 2 reached")
        self.assertEqual(
            [], out.get("LATE", []), "another generation's answer changes nothing"
        )
        self.assertEqual([], out.get("NORECEIPT", []), "sent needs a receipt")
        self.assertEqual(["unknown"], out["UNKNOWN"])
        self.assertEqual(
            [], out.get("AFTER", []), "unknown keeps its slot; nothing is resent"
        )
        self.assertEqual(["queued:2", "unknown:1"], out["STATES"])

    def test_two_runs_cannot_both_take_the_last_slot(self):
        name = self.start_pg("gm-race")
        res, _ = self.load(
            name,
            submit("key-race-0001")
            + submit("key-race-0002")
            + "INSERT INTO general_mail.account_budget VALUES ('from@example.com', 86400, 1);\n",
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        results = []

        def run():
            r = docker(
                "exec",
                name,
                "psql",
                "-qAt",
                "-U",
                "postgres",
                "-c",
                "SELECT request_id FROM general_mail.claim(1);",
            )
            results.append(r.stdout.strip())

        threads = [threading.Thread(target=run) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(1, sum(1 for r in results if r), results)


CLAIM_GENERAL = "SELECT request_id FROM general_mail.claim(1);\n"


def research_send(r, t0=None):
    """Insert a claimed research_mail.delivery_ledger row and run the shared
    account-budget admission SQL (general_mail.admit_research). Prints the
    admitted row: none means deferred due to budget."""
    wait = (
        f"SELECT pg_sleep(GREATEST(0, {t0} - extract(epoch FROM clock_timestamp())));\n"
        if t0
        else ""
    )
    return (
        "INSERT INTO research_mail.delivery_ledger "
        "(channel, report_id, delivery_seq, job_id, state, generation) "
        f"VALUES ('email', '{r}'::uuid, 7, 'jobA', 'claimed', 1);\n"
        + wait
        + f"""WITH c AS (
  SELECT generation, from_address FROM research_mail.email_channel
  WHERE channel = 'email' AND enabled FOR SHARE
), dst AS (
  SELECT d.job_id, d.to_address FROM research_mail.email_destination d
  JOIN research_mail.delivery_ledger l0 ON l0.job_id = d.job_id
  WHERE l0.channel = 'email' AND l0.report_id = '{r}'::uuid AND d.enabled FOR SHARE OF d
), own AS (
  SELECT l.report_id, l.job_id FROM research_mail.delivery_ledger l, dst d, c
  WHERE l.channel = 'email' AND l.report_id = '{r}'::uuid AND l.state = 'claimed'
    AND d.job_id = l.job_id AND l.generation = c.generation
  FOR UPDATE OF l
), adm AS (
  SELECT own.report_id, own.job_id, general_mail.admit_research(c.from_address) AS ok
  FROM own, c
), held AS (
  UPDATE research_mail.delivery_ledger l
  SET state = 'deferred', reason = 'account_budget',
      next_attempt_at = now() + interval '30 minutes', updated_at = now()
  FROM adm
  WHERE NOT adm.ok AND l.channel = 'email' AND l.report_id = adm.report_id AND l.state = 'claimed'
)
UPDATE research_mail.delivery_ledger l
SET state = 'sending', attempts = l.attempts + 1, content_sha256 = '{"f" * 64}',
    intent_at = now(), updated_at = now()
FROM dst d, c, adm
WHERE adm.ok AND l.channel = 'email' AND l.report_id = adm.report_id AND l.state = 'claimed'
  AND d.job_id = adm.job_id
RETURNING l.report_id::text AS report_id;\n"""
    )


def research_row(r):
    return (
        "SELECT state || '|' || coalesce(reason, '-') || '|' || "
        "(next_attempt_at BETWEEN now() + interval '29 minutes' AND now() + interval '31 minutes') "
        f"FROM research_mail.delivery_ledger WHERE report_id = '{r}';\n"
    )


SENT_RESEARCH = (
    "INSERT INTO research_mail.delivery_ledger (channel, report_id, delivery_seq, job_id, state, generation, sent_at)"
    " SELECT 'email', gen_random_uuid(), 1, 'jobA', 'sent', 1, now() FROM generate_series(1, {n});\n"
)


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class SharedAccountSql(PgCase):
    """General mail and research Email share one account lock and one budget
    (DEC: 50 per rolling 86,400 s when no budget row is set)."""

    load = GeneralMailSql.load
    DEST = "INSERT INTO research_mail.email_destination VALUES ('jobA', 'to@example.com', true);\n"

    def test_full_budget_defers_research_without_a_send(self):
        name = self.start_pg("gm-shared")
        r = str(uuid.uuid4())
        res, out = self.load(
            name,
            self.DEST
            + "INSERT INTO general_mail.account_budget VALUES ('from@example.com', 86400, 1);\n"
            + submit("key-shr-0001")
            + "SELECT state FROM general_mail.record((SELECT request_id FROM general_mail.claim(1)),"
            f" 1, 'sent', '', 'smtp:{'a' * 64}', NULL);\n"
            + "\\echo @SEND\n"
            + research_send(r)
            + "\\echo @ROW\n"
            + research_row(r),
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual([], out.get("SEND", []), "budget used by general mail")
        self.assertEqual(["deferred|account_budget|true"], out["ROW"])

    def test_general_and_research_race_for_the_last_slot(self):
        name = self.start_pg("gm-shrace")
        r = str(uuid.uuid4())
        res, _ = self.load(
            name,
            self.DEST
            + "INSERT INTO general_mail.account_budget VALUES ('from@example.com', 86400, 1);\n"
            + submit("key-shr-0002"),
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        t0 = time.time() + 3
        wait = f"SELECT pg_sleep(GREATEST(0, {t0} - extract(epoch FROM clock_timestamp())));\n"
        bodies = [
            "\\pset tuples_only on\n" + wait + CLAIM_GENERAL,
            "\\pset tuples_only on\n" + research_send(r, t0),
        ]
        results = [None, None]

        def run(i):
            results[i] = docker(
                "exec", "-i", name, "psql", "-qAt", "-U", "postgres", input=bodies[i]
            )

        threads = [threading.Thread(target=run, args=(i,)) for i in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        for x in results:
            self.assertNotIn("ERROR:", x.stderr, x.stderr[-800:])
        general, research = (bool(x.stdout.strip()) for x in results)
        self.assertEqual(1, int(general) + int(research), [x.stdout for x in results])

    def test_no_budget_row_means_fifty_for_both_paths(self):
        name = self.start_pg("gm-default")
        r = str(uuid.uuid4())
        res, out = self.load(
            name,
            self.DEST
            + SENT_RESEARCH.format(n=49)
            + submit("key-shr-0003")
            + submit("key-shr-0004")
            + "\\echo @GENERAL50\n"
            + CLAIM_GENERAL
            + "\\echo @GENERAL51\n"
            + CLAIM_GENERAL
            + "\\echo @RESEARCH51\n"
            + research_send(r)
            + "\\echo @ROW\n"
            + research_row(r),
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual(1, len(out.get("GENERAL50", [])), "the 50th message is sent")
        self.assertEqual([], out.get("GENERAL51", []))
        self.assertEqual([], out.get("RESEARCH51", []))
        self.assertEqual(["deferred|account_budget|true"], out["ROW"])

    def test_null_max_messages_stops_both_paths(self):
        name = self.start_pg("gm-null")
        r = str(uuid.uuid4())
        res, out = self.load(
            name,
            self.DEST
            + "INSERT INTO general_mail.account_budget VALUES ('from@example.com', 86400, NULL);\n"
            + submit("key-shr-0005")
            + "\\echo @GENERAL\n"
            + CLAIM_GENERAL
            + "\\echo @RESEARCH\n"
            + research_send(r)
            + "\\echo @ROW\n"
            + research_row(r),
        )
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        self.assertEqual([], out.get("GENERAL", []))
        self.assertEqual([], out.get("RESEARCH", []))
        self.assertEqual(["deferred|account_budget|true"], out["ROW"])
