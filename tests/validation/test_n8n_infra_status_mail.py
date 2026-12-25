"""Daily infra status mail: GitHub, Docker, Kubernetes.

The flow only reads (GitHub REST with a read-only token, Prometheus and
Alertmanager on obs_net) and submits one templated request to the
general-mail ledger; it never holds an SMTP credential or an address. The
integration class loads both ledgers and ``register.sql`` into a throwaway
PostgreSQL with no network and submits exactly what the flow's query sends.
"""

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
DIR = WORKLOADS / "infra-status-mail"
FLOW = DIR / "infra-status-mail.json"
REGISTER = DIR / "register.sql"
EMAIL = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]"
INTERNAL = (
    "https://api.github.com/",
    "http://prometheus:9090/",
    "http://alertmanager:9093/",
)


def load():
    return json.loads(FLOW.read_text(encoding="utf-8"))


def flow_node(name):
    return next(n for n in load()["nodes"] if n["name"] == name)


def ok(body, status=200):
    return [{"statusCode": status, "headers": {}, "body": body}]


def vector(*rows):
    return ok(
        {
            "status": "success",
            "data": {
                "resultType": "vector",
                "result": [{"metric": m, "value": [0, str(v)]} for m, v in rows],
            },
        }
    )


def healthy_refs(pushed="2026-12-13T21:00:00Z"):
    return {
        "GitHub Repos": ok(
            [
                {
                    "name": "hy-home.docker",
                    "archived": False,
                    "fork": False,
                    "pushed_at": pushed,
                    "open_issues_count": 3,
                },
                {
                    "name": "old-notes",
                    "archived": False,
                    "fork": False,
                    "pushed_at": "2025-01-01T00:00:00Z",
                    "open_issues_count": 0,
                },
                {
                    "name": "a-fork",
                    "archived": False,
                    "fork": True,
                    "pushed_at": pushed,
                    "open_issues_count": 9,
                },
            ]
        ),
        "GitHub Open PRs": ok(
            {
                "total_count": 2,
                "items": [
                    {
                        "repository_url": "https://api.github.com/repos/buenhyden/hy-home.docker",
                        "number": 1700,
                        "title": "feat: status mail",
                        "user": {"login": "buenhyden"},
                        "created_at": "2026-12-12T00:00:00Z",
                    },
                    {
                        "repository_url": "https://api.github.com/repos/buenhyden/hy-home.docker",
                        "number": 1701,
                        "title": "chore(deps): bump",
                        "user": {"login": "dependabot[bot]"},
                        "created_at": "2026-12-13T00:00:00Z",
                    },
                ],
            }
        ),
        "Docker Running": vector(({}, 63)),
        "Docker Restarts": vector(),
        "Targets Down": vector(),
        "K8s Nodes": vector(
            ({"node": "server-0"}, 1),
            ({"node": "agent-0"}, 1),
            ({"node": "agent-1"}, 1),
        ),
        "K8s Pods": vector(({"phase": "Running"}, 38), ({"phase": "Pending"}, 0)),
        "K8s Restarts": vector(),
        "Alertmanager Alerts": ok([]),
        "Gatus Statuses": vector(({"group": "core", "name": "traefik"}, 1)),
    }


def run(name, refs, items=None):
    res = subprocess.run(
        [
            "node",
            "-e",
            RUNNER,
            flow_node(name)["parameters"]["jsCode"],
            json.dumps(refs),
            "0",
        ],
        input=json.dumps(items or [{}]),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(res.stdout)


class StatusFlow(unittest.TestCase):
    def test_committed_flow_is_the_generator_output(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(
                [sys.executable, str(DIR / "generate_flow.py"), out],
                check=True,
                capture_output=True,
            )
            self.assertEqual(
                FLOW.read_bytes(), (pathlib.Path(out) / FLOW.name).read_bytes()
            )

    def test_inactive_read_only_and_no_mail_node(self):
        flow = load()
        self.assertFalse(flow["active"])
        s = flow["settings"]
        self.assertEqual(120, s["executionTimeout"])
        self.assertEqual("Asia/Seoul", s["timezone"])
        self.assertEqual("none", s["saveDataSuccessExecution"])
        self.assertEqual(
            {
                "n8n-nodes-base.scheduleTrigger",
                "n8n-nodes-base.httpRequest",
                "n8n-nodes-base.code",
                "n8n-nodes-base.postgres",
                "n8n-nodes-base.telegram",
            },
            {n["type"] for n in flow["nodes"]},
            "the general-mail sender sends; this flow holds no SMTP node",
        )
        trigger = flow_node("Daily 07:10")["parameters"]["rule"]["interval"][0]
        self.assertEqual(
            {"field": "cronExpression", "expression": "10 7 * * *"}, trigger
        )
        for n in flow["nodes"]:
            self.assertNotIn("credentials", n, n["name"])
            if n["type"] != "n8n-nodes-base.httpRequest":
                continue
            p = n["parameters"]
            self.assertEqual("GET", p["method"], n["name"])
            self.assertTrue(p["url"].startswith(INTERNAL), n["name"])
            self.assertFalse(p["options"]["redirect"]["redirect"]["followRedirects"])
            self.assertFalse(n["retryOnFail"])
            self.assertEqual("continueRegularOutput", n["onError"])
            if p["url"].startswith("https://api.github.com/"):
                self.assertEqual("httpHeaderAuth", p["genericAuthType"], n["name"])
            else:
                self.assertEqual("none", p["authentication"], n["name"])
        text = FLOW.read_text(encoding="utf-8") + REGISTER.read_text(encoding="utf-8")
        self.assertNotRegex(text, EMAIL)

    def test_targets_declared_off_are_not_counted_as_down(self):
        query = flow_node("Targets Down")["parameters"]["queryParameters"]
        self.assertEqual(
            [{"name": "query", "value": 'up{expected_state!="off"} == 0'}],
            query["parameters"],
        )

    def test_submit_goes_through_the_registered_general_mail_combination(self):
        q = flow_node("Submit Mail")["parameters"]["query"]
        self.assertIn(
            "general_mail.submit('n8n-ops', $1::text, 'infra-status', 'owner', 'main', "
            "'infra-status', 1,",
            q,
        )
        self.assertNotIn("INSERT", q.upper())

    def test_healthy_inputs_give_zero_issues(self):
        out = run("Build Report", healthy_refs())["ok"][0]
        self.assertRegex(out["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(f"infra-status:{out['date']}", out["key"])
        self.assertEqual("0", out["issues"])
        body = out["body"]
        self.assertIn("이상 없음", body)
        self.assertTrue(out["summary"].startswith("<b>🟢 이상 없음"), out["summary"])
        self.assertIn("저장소 2개", body, "forks and archives are not counted")
        self.assertIn("열린 PR 2건 (Dependabot 1건)", body)
        self.assertIn("old-notes", body, "listed as over 90 days without a push")
        self.assertIn("실행 중 컨테이너 63개", body)
        self.assertIn("노드 Ready 3/3", body)
        self.assertNotIn("{{", body)

    def test_problems_and_failed_sources_are_counted(self):
        refs = healthy_refs()
        refs["Docker Restarts"] = vector(({"name": "n8n-worker"}, 2))
        refs["Targets Down"] = vector(
            ({"job": "pyroscope", "instance": "pyroscope:4040"}, 0)
        )
        refs["K8s Nodes"] = vector(({"node": "server-0"}, 1), ({"node": "agent-0"}, 0))
        refs["K8s Pods"] = vector(({"phase": "Running"}, 30), ({"phase": "Failed"}, 2))
        refs["K8s Restarts"] = vector(
            (
                {
                    "namespace": "istio-system",
                    "pod": "istiod-1",
                    "container": "discovery",
                },
                4,
            )
        )
        refs["Alertmanager Alerts"] = ok(
            [{"labels": {"alertname": "HostIoPressure", "severity": "warning"}}]
        )
        refs["Gatus Statuses"] = vector(
            ({"group": "core", "name": "traefik"}, 1),
            ({"group": "core", "name": "kiali {{x}}"}, 0),
        )
        refs["GitHub Repos"] = ok({"message": "Bad credentials"}, status=401)
        out = run("Build Report", refs)["ok"][0]
        # restart 1, down 1, node 1, failed pods 2, k8s restart 1, alert 1,
        # gatus 1, failed source 1
        self.assertEqual("9", out["issues"])
        body = out["body"]
        for text in (
            "n8n-worker",
            "pyroscope",
            "agent-0",
            "Failed 2",
            "istiod-1",
            "HostIoPressure",
            "Gatus 실패 엔드포인트: 1건",
            "core/kiali",
            "GitHub Repos",
        ):
            self.assertIn(text, body)
        self.assertNotIn("{{", body, "a template placeholder in data would fail render")

    def test_the_summary_goes_to_the_chat_unless_it_is_held(self):
        refs = {"Build Report": [{"summary": "s"}]}
        self.assertEqual(
            [{"chat_id": "42", "text": "s"}],
            run("Summary", refs, [{"chat_id": "42"}])["ok"],
        )
        self.assertEqual([], run("Summary", refs, [{"success": True}])["ok"])

    def test_the_mail_names_everything_and_a_flood_is_cut(self):
        refs = healthy_refs()
        refs["Docker Restarts"] = vector(*(({"name": f"c{i}."}, 1) for i in range(63)))
        out = run("Build Report", refs)["ok"][0]
        for i in range(63):
            self.assertIn(f"  - c{i}. (1회)", out["body"])
        # Each value is cut at 160 characters, and one argument holds 128 KiB.
        long = {k: "a" * 160 for k in ("namespace", "pod", "container")}
        refs["K8s Restarts"] = vector(*((long, 1) for _ in range(190)))
        body = run("Build Report", refs)["ok"][0]["body"]
        self.assertLess(len(body.encode()), 81_000)
        self.assertTrue(body.endswith("(너무 길어 여기서 줄였습니다)"))

    def test_lists_are_sorted_shortened_and_joined(self):
        refs = healthy_refs()
        refs["Docker Restarts"] = vector(({"name": "ab" * 32}, 1))
        pods = [
            ({"namespace": "n", "pod": f"p{v}", "container": "c"}, v) for v in (1, 9, 4)
        ]
        refs["K8s Restarts"] = vector(*pods)
        alert = {"labels": {"alertname": "Same", "severity": "warning"}}
        other = {"labels": {"alertname": "Other", "severity": "critical"}}
        refs["Alertmanager Alerts"] = ok([alert, other, alert])
        out = run("Build Report", refs)["ok"][0]
        self.assertIn("  - " + "ab" * 6 + " (1회)", out["body"])
        self.assertIn("n/p9/c (9회)\n  - n/p4/c (4회)\n  - n/p1/c", out["body"])
        self.assertIn("Same (warning) 2건\n  - Other (critical)\n", out["body"])
        self.assertEqual("7", out["issues"], "each alert still counts")

    def test_empty_required_data_is_a_failed_source(self):
        for source in ("K8s Nodes", "Gatus Statuses"):
            with self.subTest(source=source):
                refs = healthy_refs()
                refs[source] = vector()
                out = run("Build Report", refs)["ok"][0]
                self.assertEqual("1", out["issues"])
                self.assertIn(f"[수집 실패] {source}", out["body"])

    def test_check_submit_fails_the_run_on_a_refusal(self):
        for outcome, goes_on in (
            ("accepted", 1),
            ("duplicate", 0),
            ("idempotency_conflict", 0),
        ):
            with self.subTest(outcome=outcome):
                out = run("Check Submit", {}, [{"outcome": outcome}])["ok"]
                self.assertEqual(goes_on, len(out), "one summary a day")
        for outcome in ("needs_approval", "template_mismatch", "producer_not_allowed"):
            with self.subTest(outcome=outcome):
                self.assertIn(
                    outcome, run("Check Submit", {}, [{"outcome": outcome}])["error"]
                )


class RegisterText(unittest.TestCase):
    def test_template_uses_exactly_the_allowed_variables(self):
        text = REGISTER.read_text(encoding="utf-8")
        self.assertIn("'infra-status', 1,", text)
        self.assertEqual(
            {"date", "issues", "body"}, set(re.findall(r"\{\{(\w+)\}\}", text))
        )
        self.assertIn("'{date,issues,body}'", text)


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class StatusSubmitSql(PgCase):
    def test_flow_query_is_accepted_once_per_day(self):
        name = self.start_pg("ism")
        q = flow_node("Submit Mail")["parameters"]["query"].rstrip().rstrip(";")
        report = run("Build Report", healthy_refs())["ok"][0]
        args = ", ".join(
            "$q$" + report[k] + "$q$" for k in ("key", "date", "issues", "body")
        )
        script = (
            "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
        )
        script += (WORKLOADS / "research-mail/ledger.sql").read_text(encoding="utf-8")
        script += (WORKLOADS / "general-mail/ledger.sql").read_text(encoding="utf-8")
        script += (
            "INSERT INTO general_mail.recipient VALUES ('owner', 'to@example.com', true);\n"
            "INSERT INTO general_mail.sender_profile VALUES ('main', 'from@example.com', true);\n"
            "INSERT INTO general_mail.producer_role VALUES ('postgres', 'n8n-ops');\n"
        )
        script += REGISTER.read_text(encoding="utf-8")
        script += f"PREPARE s(text, text, text, text) AS {q};\n"
        script += (
            f"\\echo @FIRST\nEXECUTE s({args});\n\\echo @AGAIN\nEXECUTE s({args});\n"
        )
        res, out = psql_markers(name, script)
        self.assertEqual(0, res.returncode, res.stderr)
        self.assertTrue(out["FIRST"][0].endswith("|queued|accepted"), out)
        self.assertTrue(out["AGAIN"][0].endswith("|duplicate"), out)


if __name__ == "__main__":
    unittest.main()
