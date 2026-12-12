"""Gmail page cursor and identity keys (G-GMAIL, DEC-18/DEC-19) on the real SQL.

Loads the research-mail ledger into a throwaway PostgreSQL with no network;
no Gmail API is called. Message IDs and the account are synthetic.
"""

import pathlib
import unittest

from tests.validation.test_n8n_research_mail import (
    INTEGRATION,
    PgCase,
    prepared,
    psql_markers,
    run,
)

LEDGER = (
    pathlib.Path(__file__).resolve().parents[2]
    / "infra/07-workflow/n8n/workloads/research-mail/ledger.sql"
)
FP = "a" * 64
FP2 = "b" * 64
G = "gmail-ingestion"


def flow_sql():
    """The generated flow's cursor nodes as prepared statements (v20 Part B)."""
    return (
        prepared("lease_l", G, "Lease Label", ["text"] * 4)
        + prepared("save_p", G, "Save Page", ["text"] * 5)
        + prepared("load_p", G, "Load Pending", ["text"] * 3)
        + prepared("claim_m", G, "Claim Message", ["text"] * 3)
        + prepared("outcome_m", G, "Record Outcome", ["text"] * 3)
        + prepared("settle_l", G, "Settle Pending", ["text"] * 3)
        + prepared("finish_l", G, "Finish Label", ["text"] * 2)
    )


def news():
    q = run(G, "Label Queries", [{}])["ok"][0]
    assert q["kind"] == "news"
    return q


def lease_l(q):
    return (
        f"EXECUTE lease_l('news', '{q['q']}', '{q['account_ref']}', '{q['policy']}');\n"
    )


def cursor_row():
    return (
        "SELECT scan_generation || '|' || coalesce(next_page_token, '-') || '|' "
        "|| cardinality(pending_ids) || '|' || coalesce(last_outcome, '-') "
        "FROM research_mail.gmail_label_cursor WHERE kind = 'news';\n"
    )


def handled(ids_, acct):
    return "".join(
        f"EXECUTE claim_m('{m}', 'news', '{acct}');\n"
        f"EXECUTE outcome_m(encode(sha256(convert_to('gmail:{m}', 'UTF8')), 'hex'), 'rejected', 'x');\n"
        for m in ids_
    )


def tail(rows):
    """Lease Label rows without the query and account columns."""
    return ["|".join(r.split("|")[3:]) for r in rows]


def lease(kind="news", fp=FP, policy="v19"):
    return (
        "SELECT scan_generation || '|' || action || '|' || coalesce(page_token, '-') || '|' "
        f"|| cardinality(pending_ids) FROM research_mail.gmail_cursor_lease('{kind}', '{fp}', '{policy}', 300);\n"
    )


def ids(prefix, n):
    return "ARRAY[" + ",".join(f"'{prefix}{i:04x}'" for i in range(n)) + "]::text[]"


@unittest.skipUnless(INTEGRATION, "HYHOME_INTEGRATION=1 runs throwaway containers")
class GmailCursorSql(PgCase):
    def run_sql(self, body):
        name = self.start_pg("gmcur")
        script = (
            "\\set ON_ERROR_STOP 1\n\\pset tuples_only on\n\\pset format unaligned\n"
        )
        script += LEDGER.read_text(encoding="utf-8") + body
        res, out = psql_markers(name, script)
        self.assertEqual(0, res.returncode, res.stderr[-800:])
        return out

    def test_half_read_page_is_finished_before_the_next_token(self):
        out = self.run_sql(
            "\\echo @L1\n"
            + lease()
            + "\\echo @HELD\n"
            + lease()
            + f"\\echo @SAVE\nSELECT * FROM research_mail.gmail_cursor_save_page('news', 1, {ids('aa', 100)}, 'tok-2');\n"
            + "\\echo @_\nSELECT research_mail.gmail_cursor_done('news', 1, 'aa' || lpad(to_hex(g), 4, '0')) FROM generate_series(0, 9) g;\n"
            + "\\echo @F1\nSELECT * FROM research_mail.gmail_cursor_finish('news', 1, false);\n"
            + "\\echo @L2\n"
            + lease()
            + "\\echo @STALE\nSELECT * FROM research_mail.gmail_cursor_done('news', 1, 'aa000a');\n"
            + "\\echo @_\nSELECT research_mail.gmail_cursor_done('news', 2, 'aa' || lpad(to_hex(g), 4, '0')) FROM generate_series(10, 99) g;\n"
            + "\\echo @F2\nSELECT * FROM research_mail.gmail_cursor_finish('news', 2, false);\n"
            + "\\echo @L3\n"
            + lease()
            + "\\echo @SAVE3\nSELECT * FROM research_mail.gmail_cursor_save_page('news', 3, ARRAY['bb0001']::text[], NULL);\n"
            + "\\echo @_\nSELECT research_mail.gmail_cursor_done('news', 3, 'bb0001');\n"
            + "\\echo @F3\nSELECT * FROM research_mail.gmail_cursor_finish('news', 3, false);\n"
            + "\\echo @L4\n"
            + lease()
        )
        self.assertEqual(["1|list|-|0"], out["L1"])
        self.assertEqual(
            [], out.get("HELD", []), "a leased label is not given to another run"
        )
        self.assertEqual(["100"], out["SAVE"])
        self.assertEqual(["DEFERRED_WITH_CURSOR"], out["F1"])
        self.assertEqual(
            ["2|pending|tok-2|90"], out["L2"], "the 90 left on the page come first"
        )
        self.assertEqual(
            [], out.get("STALE", []), "an older generation cannot touch the cursor"
        )
        self.assertEqual(
            ["DEFERRED_WITH_CURSOR"], out["F2"], "the next page is still to read"
        )
        self.assertEqual(
            ["3|list|tok-2|0"], out["L3"], "only now the next token is used"
        )
        self.assertEqual(["1"], out["SAVE3"])
        self.assertEqual(["COMPLETE"], out["F3"])
        self.assertEqual(
            ["4|list|-|0"],
            out["L4"],
            "a complete scan starts again from the first page",
        )

    def test_query_change_and_refused_token_reset_the_scan(self):
        out = self.run_sql(
            lease()
            + f"SELECT * FROM research_mail.gmail_cursor_save_page('news', 1, {ids('cc', 5)}, 'tok-x');\n"
            + "SELECT * FROM research_mail.gmail_cursor_finish('news', 1, false);\n"
            + "\\echo @CHANGED\n"
            + lease(fp=FP2)
            + f"\\echo @_\nSELECT * FROM research_mail.gmail_cursor_save_page('news', 2, {ids('dd', 3)}, 'tok-y');\n"
            + "\\echo @REFUSED\nSELECT * FROM research_mail.gmail_cursor_finish('news', 2, true);\n"
            + "\\echo @AFTER\n"
            + lease(fp=FP2)
            + "\\echo @OTHER\n"
            + lease(kind="devops")
        )
        self.assertEqual(
            ["2|list|-|0"], out["CHANGED"], "a new query starts a new scan"
        )
        self.assertEqual(["RESET_TOKEN_EXPIRED"], out["REFUSED"])
        self.assertEqual(["3|list|-|0"], out["AFTER"], "a refused token is dropped")
        self.assertEqual(["1|list|-|0"], out["OTHER"], "each label has its own cursor")

    def test_identity_key_and_legacy_alias(self):
        legacy = "encode(sha256(convert_to('gmail:' || 'ee0001', 'UTF8')), 'hex')"
        out = self.run_sql(
            f"INSERT INTO research_mail.gmail_ingest (message_sha256, kind, state) VALUES ({legacy}, 'news', 'persisted');\n"
            + "\\echo @LEGACY\nSELECT research_mail.gmail_seen('acct-1', 'ee0001');\n"
            + "\\echo @NEW\nSELECT research_mail.gmail_seen('acct-1', 'ee0002');\n"
            + "INSERT INTO research_mail.gmail_ingest (message_sha256, kind, state, account_ref, identity_sha256, content_sha256) "
            "VALUES (research_mail.gmail_identity('acct-1', 'ee0003'), 'news', 'admitted', 'acct-1', "
            "research_mail.gmail_identity('acct-1', 'ee0003'), repeat('c', 64));\n"
            + "\\echo @IDENTITY\nSELECT research_mail.gmail_seen('acct-1', 'ee0003');\n"
            + "\\echo @OTHERACCT\nSELECT research_mail.gmail_seen('acct-2', 'ee0003');\n"
        )
        self.assertEqual(
            ["t"],
            out["LEGACY"],
            "a message handled under the old key is not resubmitted",
        )
        self.assertEqual(["f"], out["NEW"])
        self.assertEqual(["t"], out["IDENTITY"])
        self.assertEqual(["f"], out["OTHERACCT"], "identity includes the account")

    def test_flow_takes_only_new_mail_and_walks_the_next_page_after_settling(self):
        q, acct = news(), news()["account_ref"]
        done = [f"{i:016x}" for i in range(100)]
        new = "f" * 16
        out = self.run_sql(
            flow_sql()
            + handled(done, acct)
            + "\\echo @L1\n"
            + lease_l(q)
            + f"\\echo @SAVE\nEXECUTE save_p('news', '1', '{','.join([new, *done[:99]])}', 'tok-2', 'false');\n"
            + "\\echo @NEW\nEXECUTE load_p('news', '1', '"
            + acct
            + "');\n"
            + "\\echo @_\n"
            + f"EXECUTE claim_m('{new}', 'news', '{acct}');\n"
            + f"EXECUTE outcome_m(encode(sha256(convert_to('gmail:{new}', 'UTF8')), 'hex'), 'rejected', 'x');\n"
            + "\\echo @SETTLE\nEXECUTE settle_l('news', '1', '"
            + acct
            + "');\n"
            + "\\echo @FIN\nEXECUTE finish_l('news', '1');\n"
            + "\\echo @LATE\nEXECUTE settle_l('news', '1', '"
            + acct
            + "');\nEXECUTE finish_l('news', '1');\n"
            + "\\echo @ROW1\n"
            + cursor_row()
            + "\\echo @L2\n"
            + lease_l(q)
            + "\\echo @_\n"
            + f"EXECUTE save_p('news', '2', '{done[99]}', '', 'false');\n"
            + "\\echo @NONE\nEXECUTE load_p('news', '2', '"
            + acct
            + "');\n"
            + "\\echo @SETTLE2\nEXECUTE settle_l('news', '2', '"
            + acct
            + "');\n"
            + "\\echo @FIN2\nEXECUTE finish_l('news', '2');\n"
            + "\\echo @L3\n"
            + lease_l(q)
        )
        self.assertEqual(["1|list|"], tail(out["L1"]))
        self.assertEqual(["news|100"], out["SAVE"])
        self.assertEqual(
            [f"news|{new}|{acct}"],
            out["NEW"],
            "100 handled and 1 new: only the new one",
        )
        self.assertEqual(["news|1|100"], out["SETTLE"])
        self.assertEqual(["news|DEFERRED_WITH_CURSOR"], out["FIN"])
        self.assertEqual(
            ["news|1|0", "news|NOT_LEASED"],
            out["LATE"],
            "a late close after finish changes nothing",
        )
        self.assertEqual(["1|tok-2|0|DEFERRED_WITH_CURSOR"], out["ROW1"])
        self.assertEqual(
            ["2|list|tok-2"], tail(out["L2"]), "same query next run: the scan resumes"
        )
        self.assertEqual([], out.get("NONE", []))
        self.assertEqual(["news|2|1"], out["SETTLE2"])
        self.assertEqual(["news|COMPLETE"], out["FIN2"])
        self.assertEqual(["3|list|"], tail(out["L3"]))

    def test_a_stopped_worker_leaves_its_page_to_the_next_lease_only(self):
        q, acct = news(), news()["account_ref"]
        page = [f"{i + 0x500:016x}" for i in range(5)]
        out = self.run_sql(
            flow_sql()
            + lease_l(q)
            + f"EXECUTE save_p('news', '1', '{','.join(page)}', 'tok-9', 'false');\n"
            + handled(page[:1], acct)
            # The worker stops here: no settle, no finish.
            + "\\echo @HELD\n"
            + lease_l(q)
            + "UPDATE research_mail.gmail_label_cursor SET lease_until = now() - interval '1 second';\n"
            + "\\echo @EXPIRED\nEXECUTE settle_l('news', '1', '"
            + acct
            + "');\nEXECUTE finish_l('news', '1');\n"
            + "\\echo @ROW1\n"
            + cursor_row()
            + "\\echo @L2\n"
            + lease_l(q)
            + "\\echo @REST\nEXECUTE load_p('news', '2', '"
            + acct
            + "');\n"
            + "\\echo @OLD\nEXECUTE settle_l('news', '1', '"
            + acct
            + "');\nEXECUTE finish_l('news', '1');\n"
            + "\\echo @NOW\nEXECUTE settle_l('news', '2', '"
            + acct
            + "');\nEXECUTE finish_l('news', '2');\n"
            + "\\echo @ROW2\n"
            + cursor_row()
        )
        self.assertEqual([], out.get("HELD", []), "a live lease is not given away")
        self.assertEqual(
            ["news|1|0", "news|NOT_LEASED"],
            out["EXPIRED"],
            "an expired lease closes nothing",
        )
        self.assertEqual(["1|tok-9|5|-"], out["ROW1"])
        self.assertEqual(["2|pending|tok-9"], tail(out["L2"]))
        self.assertEqual(
            [f"news|{m}|{acct}" for m in page[1:]],
            out["REST"],
            "the decided one is not repeated",
        )
        self.assertEqual(["news|1|0", "news|NOT_LEASED"], out["OLD"])
        self.assertEqual(["news|2|1", "news|DEFERRED_WITH_CURSOR"], out["NOW"])
        self.assertEqual(["2|tok-9|4|DEFERRED_WITH_CURSOR"], out["ROW2"])

    def test_a_refused_token_resets_the_label_and_the_close_leaves_it(self):
        q, acct = news(), news()["account_ref"]
        page = [f"{i + 0x900:016x}" for i in range(3)]
        out = self.run_sql(
            flow_sql()
            + handled(page, acct)
            + lease_l(q)
            + f"EXECUTE save_p('news', '1', '{','.join(page)}', 'tok-old', 'false');\n"
            + "EXECUTE settle_l('news', '1', '"
            + acct
            + "');\nEXECUTE finish_l('news', '1');\n"
            + "\\echo @L2\n"
            + lease_l(q)
            + "\\echo @REFUSED\nEXECUTE save_p('news', '2', '', '', 'true');\n"
            + "\\echo @CLOSE\nEXECUTE settle_l('news', '2', '"
            + acct
            + "');\nEXECUTE finish_l('news', '2');\n"
            + "\\echo @ROW\n"
            + cursor_row()
            + "\\echo @L3\n"
            + lease_l(q)
        )
        self.assertEqual(["2|list|tok-old"], tail(out["L2"]))
        self.assertEqual(["news|RESET_TOKEN_EXPIRED"], out["REFUSED"])
        self.assertEqual(["news|2|0", "news|NOT_LEASED"], out["CLOSE"])
        self.assertEqual(
            ["2|-|0|RESET_TOKEN_EXPIRED"],
            out["ROW"],
            "the reset is not overwritten by the close",
        )
        self.assertEqual(
            ["3|list|"], tail(out["L3"]), "the next run lists the first page"
        )
