"""General email contract (E-EMAIL, SPEC-0276 TSK-0046) on the real SQL.

The submission, authorization, idempotency, account budget and result rules
live in ``general-mail/ledger.sql``. The integration class loads it, after the
research-mail ledger it reads for the shared account budget, into a throwaway
PostgreSQL with no network; no SMTP server exists here.
"""

import pathlib
import threading
import time
import unittest
import uuid

from tests.validation.test_n8n_research_mail import (
    INTEGRATION,
    PgCase,
    docker,
    prepared,
    psql_markers,
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKLOADS = ROOT / "infra/07-workflow/n8n/workloads"
SQL = WORKLOADS / "general-mail/ledger.sql"
FUTURE = "2100-01-01T00:00:00Z"


class ContractText(unittest.TestCase):
    def test_functions_exist_and_no_real_address_is_committed(self):
        text = SQL.read_text(encoding="utf-8")
        for fn in (
            "payload_hash",
            "submit",
            "account_used",
            "admit_research",
            "claim",
            "record",
        ):
            self.assertIn(f"FUNCTION general_mail.{fn}(", text)
        self.assertNotRegex(text, r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]")
        self.assertIn("research_mail.delivery_ledger", text)


def submit(
    key,
    recipient="owner",
    subject="Ops notice",
    body="body",
    approval="NULL",
    producer="n8n-ops",
    expires=FUTURE,
):
    return (
        "SELECT coalesce(request_id::text, '-') || '|' || coalesce(state, '-') || '|' || outcome "
        f"FROM general_mail.submit('{producer}', '{key}', 'ops-notice', '{recipient}', 'main', "
        f"'ops-notice', 1, $s${subject}$s$, $b${body}$b$, NULL, '{expires}', {approval});\n"
    )


SETUP = """
INSERT INTO research_mail.email_channel (channel, enabled, last_seq, from_address, fallback_enabled, activated_at)
  VALUES ('email', true, 0, 'from@example.com', false, '2026-01-01T00:00:00Z');
INSERT INTO general_mail.recipient VALUES ('owner', 'to@example.com', true), ('other', 'other@example.com', true);
INSERT INTO general_mail.sender_profile VALUES ('main', 'from@example.com', true);
INSERT INTO general_mail.registration VALUES ('n8n-ops', 'ops-notice', 'owner', 'main', 'ops-notice', 1, true);
INSERT INTO general_mail.producer_role VALUES ('postgres', 'n8n-ops');
"""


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

    def test_budget_generation_and_unknown(self):
        name = self.start_pg("gm-claim")
        claim = "SELECT request_id || '|' || to_address || '|' || attempts FROM general_mail.claim({g});\n"
        sending = (
            "(SELECT request_id FROM general_mail.request WHERE state = 'sending')"
        )
        res, out = self.load(
            name,
            submit("key-bud-0001")
            + submit("key-bud-0002", subject="Second")
            + submit("key-bud-0003", subject="Third")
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
            + submit("key-race-0002", subject="Second")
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


D = "research-email-delivery"
R_FUTURE = "2100-01-01T00:00:00Z"
CLAIM_GENERAL = "SELECT request_id FROM general_mail.claim(1);\n"


def research_send(r, t0=None):
    """Claim one research report and run Mark Sending as the flow does. Prints
    the row Mark Sending returns: none means no provider call."""
    wait = (
        f"SELECT pg_sleep(GREATEST(0, {t0} - extract(epoch FROM clock_timestamp())));\n"
        if t0
        else ""
    )
    return (
        prepared("claimd", D, "Claim Delivery", ["text"] * 4)
        + prepared("sending", D, "Mark Sending", ["text"] * 3)
        + f"EXECUTE claimd('{r}', '7', 'jobA', '{R_FUTURE}') \\gset c_\n"
        + wait
        + f"EXECUTE sending('{r}', '{'f' * 64}', :'c_generation');\n"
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
            + submit("key-shr-0004", subject="Second")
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
