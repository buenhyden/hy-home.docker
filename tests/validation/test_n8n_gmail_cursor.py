"""Gmail page cursor and identity keys (G-GMAIL, DEC-18/DEC-19) on the real SQL.

Loads the research-mail ledger into a throwaway PostgreSQL with no network;
no Gmail API is called. Message IDs and the account are synthetic.
"""

import pathlib
import unittest

from tests.validation.test_n8n_research_mail import INTEGRATION, PgCase, psql_markers

LEDGER = (
    pathlib.Path(__file__).resolve().parents[2]
    / "infra/07-workflow/n8n/workloads/research-mail/ledger.sql"
)
FP = "a" * 64
FP2 = "b" * 64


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
