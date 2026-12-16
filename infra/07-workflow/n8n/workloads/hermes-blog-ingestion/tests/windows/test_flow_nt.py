"""Collect -> submit -> outbox -> receipt, end to end on Windows, with a fake gateway and fetcher."""

import hashlib
import json
import os
import unittest
from datetime import UTC, datetime, timedelta
from unittest import mock

if os.name != "nt":
    raise unittest.SkipTest("Windows backend")

from ._bundle import SCRATCH  # noqa: F401  builds the deployed package first

# isort: split

from research_report import source_collection, source_fetch, tools
from research_report import webhook_transport as wt

from .test_tools_nt import JOB, RECEIPT, ToolsBase, fake_response

URL = "https://example.com/post/one"
SENTENCE = "The maintainers released a new storage engine for the project this week."
PAGE = f"<html><head><title>Storage engine released</title></head><body><article><p>{SENTENCE}</p></article></body></html>".encode()


def fetcher(url):
    stamp = (datetime.now(UTC) - timedelta(seconds=5)).strftime(
        "%Y-%m-%dT%H:%M:%S.000Z"
    )
    return source_fetch.FetchResult(
        url,
        200,
        hashlib.sha256(PAGE).hexdigest(),
        stamp,
        "text/html; charset=utf-8",
        PAGE,
    )


class FullFlow(ToolsBase):
    execution = "flow0123abcd"

    def item(self):
        return {
            "item_id": "a1",
            "title": "Storage engine released",
            "body": "The maintainers released a new storage engine for the project this week.",
            "source_url": URL,
            "source_quotes": [SENTENCE],
        }

    def report_text(self):
        return (
            "# Daily news\n\n"
            + f"- Storage engine released: {URL}\n"
            + "Context line of the report.\n" * 40
        )

    def collect(self):
        return source_collection.collect(
            tools.SOURCE_DIR,
            JOB,
            self.execution,
            "2026-12-04T00:00:00.000Z",
            "a1",
            URL,
            fetcher=fetcher,
        )

    def test_collect_then_submit_persists_once_and_replays(self):
        collected = self.collect()
        self.assertTrue(collected["ok"])
        self.assertEqual(
            self.collect()["receipt_id"], collected["receipt_id"]
        )  # one fetch per run/item
        posted = []

        def post(url, body, token, policy, *, timeout):
            posted.append((url, body, token))
            return fake_response()

        path = self.write_report(self.report_text())
        with mock.patch.object(wt, "post", post):
            first = self.submit(path, [self.item()])
            self.assertEqual(
                (first["ok"], first["status"], first["status_code"]),
                (True, "persisted", 201),
            )
            self.assertEqual(first["response"], RECEIPT)
            again = self.submit(path, [self.item()])
        self.assertEqual(again["status"], "already_persisted")
        self.assertEqual(len(posted), 1)
        url, body, token = posted[0]
        self.assertEqual(url, wt.APPROVED_WEBHOOK_URL)
        self.assertEqual(token, "unit-test-secret")
        sent = json.loads(body)
        self.assertEqual(sent["idempotency_key"], f"{JOB}-{self.execution}")
        self.assertEqual(sent["source_text"], self.report_text())
        self.assertEqual(
            sent["source_sha256"],
            hashlib.sha256(self.report_text().encode()).hexdigest(),
        )
        self.assertTrue(sent["source_ref"].startswith("hermes-source-set:"))
        files = first["report"]
        self.assertTrue(
            os.path.isfile(files["email_path"])
            and os.path.isfile(files["telegram_path"])
        )

    def test_gateway_outage_leaves_a_resendable_record_and_stored_report(self):
        self.collect()
        path = self.write_report(self.report_text())
        with (
            mock.patch.object(wt, "post", side_effect=wt.TransportFailure("tls")),
            mock.patch("time.sleep"),
        ):
            result = self.submit(path, [self.item()])
        self.assertFalse(result["ok"])
        self.assertTrue(
            os.path.isfile(result["report"]["telegram_path"]),
            "email/telegram still derive from the store",
        )
        record = json.loads(
            (tools.OUTBOX_DIR / f"{JOB}%3A{JOB}-{self.execution}.json").read_bytes()
        )
        self.assertIn(record["status"], ("uncertain", "pending"))

    def test_item_not_backed_by_its_page_is_refused_before_any_record_exists(self):
        self.collect()
        bad = dict(
            self.item(),
            body="Competitor Acme announced a 40% price cut on all products today.",
            source_quotes=["Acme cut prices."],
        )
        with mock.patch.object(wt, "post", side_effect=AssertionError("must not post")):
            result = self.submit(self.write_report(self.report_text()), [bad])
        self.assertEqual(result["error"], "source_quality")
        self.assertFalse(tools.OUTBOX_DIR.exists() and os.listdir(tools.OUTBOX_DIR))


if __name__ == "__main__":
    unittest.main()
