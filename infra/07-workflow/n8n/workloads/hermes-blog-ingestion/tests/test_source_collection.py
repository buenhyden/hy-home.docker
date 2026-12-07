"""Run-bound source receipts and private record boundary tests."""

from __future__ import annotations

import hashlib
import io
import json
import os
import stat
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

WORKLOAD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKLOAD))

from publisher import private_records, source_collection  # noqa: E402
from publisher.source_fetch import FetchFailure, FetchResult  # noqa: E402

JOB = "25674fbc0bf3"
RUN = "0123456789abcdef"
SCHEDULED = "2026-11-01T00:00:00Z"
URL = "https://example.org/original"
FINAL_URL = "https://example.org/final"
SENTENCE = "Example released version 2.1 of its build tool on 31 October."


def fetched(body=None, *, fetched_at="2026-11-01T00:00:01.123Z"):
    body = body or f"<html><body><p>{SENTENCE}</p></body></html>".encode()
    return FetchResult(
        final_url=FINAL_URL,
        status=200,
        sha256=hashlib.sha256(body).hexdigest(),
        fetched_at=fetched_at,
        content_type="text/html; charset=utf-8",
        body=body,
    )


def item(item_id="item-1", *, source_url=FINAL_URL):
    return {
        "item_id": item_id,
        "kind": "devops",
        "title": "Example ships version 2.1",
        "body": SENTENCE,
        "source_url": source_url,
        "source_quotes": [SENTENCE],
    }


BOUND = {"url": URL, "final_url": FINAL_URL}
GOOD = {**BOUND, "outcome": "SUCCEEDED", "upstream_status": 200, "markdown": SENTENCE}


def gate_result(*results):
    return {
        "contract": "crawl4ai-gate-result/1",
        "error_contract": "web-access-error/1",
        "profile_id": "static",
        "attempt_count": 1,
        "results": list(results),
    }


class Crawl4aiFallbackTests(unittest.TestCase):
    """POL-0091 fallback through the Crawl4AI gate (SPEC-0276 TSK-0032/0036)."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        (self.home / "secrets").mkdir(mode=0o700)
        self.token = self.home / "secrets" / "crawl4ai-gate.token"
        self.token.write_text("synthetic-token\n")
        self.token.chmod(0o600)
        patcher = mock.patch.dict(os.environ, {"HERMES_HOME": str(self.home)})
        patcher.start()
        for name in ("CRAWL4AI_API_TOKEN", "CRAWL4AI_GATE_URL"):
            os.environ.pop(name, None)
        self.addCleanup(patcher.stop)

    @staticmethod
    def response(payload):
        return mock.Mock(**{"read.return_value": json.dumps(payload).encode()})

    def crawl(self, *results, payload=None):
        calls = []

        def opener(request, timeout):
            calls.append((request, timeout))
            return self.response(
                payload if payload is not None else gate_result(*results)
            )

        return source_collection._crawl4ai_fetch(URL, opener=opener), calls

    def test_gate_text_becomes_a_plain_text_receipt(self):
        fetched_result, calls = self.crawl(GOOD)
        self.assertEqual(FINAL_URL, fetched_result.final_url)
        self.assertEqual(200, fetched_result.status)
        self.assertEqual(SENTENCE.encode(), fetched_result.body)
        self.assertEqual(
            hashlib.sha256(SENTENCE.encode()).hexdigest(), fetched_result.sha256
        )
        self.assertEqual("text/plain", fetched_result.content_type.split(";")[0])
        self.assertIn("x-collector=crawl4ai", fetched_result.content_type)
        ((request, timeout),) = calls
        self.assertEqual("https://crawl4ai.hy.home.arpa/crawl", request.full_url)
        self.assertEqual("POST", request.get_method())
        self.assertEqual(source_collection.CRAWL4AI_TIMEOUT, timeout)
        # Exactly the gate's request shape: no caller config, headers or cookies.
        self.assertEqual(
            {"urls": [URL], "profile_id": "static"}, json.loads(request.data)
        )
        self.assertEqual(
            {
                "Content-type": "application/json",
                "Authorization": "Bearer synthetic-token",
            },
            dict(request.header_items()),
        )

    def test_resolved_token_home_is_not_expanded_again(self):
        home = "/synthetic/%USERPROFILE%/hermes"
        with (
            mock.patch.object(source_collection, "hermes_home") as resolver,
            mock.patch.object(
                source_collection.secret_file, "read", return_value="token"
            ) as read,
        ):
            self.assertEqual(source_collection._crawl4ai_token(home=home), "token")
        resolver.assert_not_called()
        read.assert_called_once_with(Path(home) / source_collection.CRAWL4AI_TOKEN_FILE)

    def test_failed_unbound_or_malformed_results_are_failures(self):
        failed = {
            **BOUND,
            "outcome": "FAILED",
            "upstream_status": 403,
            "error": {"failure_class": "UPSTREAM_BLOCKED"},
        }
        for payload in (
            gate_result(failed),
            gate_result({**GOOD, "markdown": "  "}),
            gate_result({**GOOD, "markdown": None}),
            gate_result({**GOOD, "upstream_status": 403}),
            gate_result({k: v for k, v in GOOD.items() if k != "upstream_status"}),
            gate_result({k: v for k, v in GOOD.items() if k != "final_url"}),
            gate_result({**GOOD, "url": "https://example.org/other"}),
            gate_result({**GOOD, "final_url": "http://example.org/plain"}),
            gate_result(GOOD, GOOD),
            {**gate_result(GOOD), "contract": "web-access-error/1"},
            {"results": [GOOD]},
            [GOOD],
        ):
            with (
                self.subTest(payload=payload),
                self.assertRaises((ValueError, FetchFailure)),
            ):
                self.crawl(payload=payload)

    def test_gate_error_is_a_failure_after_exactly_one_call(self):
        calls = []
        body = {
            "contract": "web-access-error/1",
            "failure_class": "DEFERRED",
            "retry_after_seconds": 30,
        }
        for status in (401, 403, 429, 502, 504):
            with self.subTest(status=status):
                calls.clear()

                def opener(request, timeout, status=status):
                    calls.append(request)
                    raise urllib.error.HTTPError(
                        request.full_url,
                        status,
                        "refused",
                        {"Retry-After": "30"},
                        io.BytesIO(json.dumps(body).encode()),
                    )

                with self.assertRaises(ValueError) as caught:
                    source_collection._crawl4ai_fetch(URL, opener=opener)
                self.assertEqual(1, len(calls))
                self.assertNotIn("synthetic-token", str(caught.exception))
                self.assertNotIn("example.org", str(caught.exception))

    def test_missing_or_shared_token_disables_the_fallback(self):
        for prepare in (lambda: self.token.chmod(0o644), self.token.unlink):
            with self.subTest(prepare=prepare):
                prepare()
                opener = mock.Mock()
                with self.assertRaises(ValueError):
                    source_collection._crawl4ai_fetch(URL, opener=opener)
                opener.assert_not_called()

    def test_the_old_env_token_is_not_used(self):
        self.token.unlink()
        (self.home / ".env").write_text('CRAWL4AI_API_TOKEN="synthetic-token"\n')
        opener = mock.Mock()
        with (
            mock.patch.dict(os.environ, {"CRAWL4AI_API_TOKEN": "synthetic-token"}),
            self.assertRaises(ValueError),
        ):
            source_collection._crawl4ai_fetch(URL, opener=opener)
        opener.assert_not_called()

    def test_gate_url_is_exact_and_rejected_before_token_read(self):
        default = source_collection.CRAWL4AI_GATE_URL
        for url in ("", default):
            with (
                self.subTest(url=url),
                mock.patch.dict(os.environ, {"CRAWL4AI_GATE_URL": url}),
            ):
                _, calls = self.crawl(GOOD)
                self.assertEqual(default, calls[0][0].full_url)
        for url in (
            "https://gate.example.test/crawl",
            "http://crawl4ai.hy.home.arpa/crawl",
            "https://user@crawl4ai.hy.home.arpa/crawl",
            "https://crawl4ai.hy.home.arpa:443/crawl",
            "https://crawl4ai.hy.home.arpa/other",
            default + "?x=1",
            default + "#fragment",
            default + "\n",
            "https://crawl4ai.hy.home.arpa/%63rawl",
        ):
            with (
                self.subTest(url=url),
                mock.patch.dict(os.environ, {"CRAWL4AI_GATE_URL": url}),
                mock.patch.object(source_collection, "_crawl4ai_token") as token,
            ):
                opener = mock.Mock()
                with self.assertRaisesRegex(ValueError, "crawl4ai_gate_url_refused"):
                    source_collection._crawl4ai_fetch(URL, opener=opener)
                token.assert_not_called()
                opener.assert_not_called()

    def test_redirects_and_environment_proxies_are_not_followed(self):
        handlers = source_collection._GATE_OPENER.handlers
        self.assertTrue(
            any(isinstance(h, source_collection._NoRedirect) for h in handlers)
        )
        self.assertFalse(
            any(type(h) is urllib.request.HTTPRedirectHandler for h in handlers)
        )
        proxies = [h for h in handlers if isinstance(h, urllib.request.ProxyHandler)]
        self.assertTrue(all(not h.proxies for h in proxies))

    def test_fallback_runs_only_for_listed_primary_failures(self):
        rendered = fetched()
        for reason, used in (
            ("status", True),
            ("redirects", True),
            ("connect", True),
            ("scheme", False),
            ("too_large", False),
            ("private_address", False),
        ):
            with self.subTest(reason=reason):
                crawler = mock.Mock(return_value=rendered)
                with mock.patch.object(
                    source_collection.source_fetch,
                    "fetch",
                    side_effect=FetchFailure(reason),
                ):
                    if used:
                        self.assertIs(
                            rendered,
                            source_collection._fetch_with_fallback(
                                URL, crawler=crawler
                            ),
                        )
                    else:
                        with self.assertRaises(FetchFailure):
                            source_collection._fetch_with_fallback(URL, crawler=crawler)
                        crawler.assert_not_called()

    def test_failed_crawl_reports_the_primary_failure(self):
        crawler = mock.Mock(side_effect=ValueError("crawl4ai_refused"))
        with (
            mock.patch.object(
                source_collection.source_fetch,
                "fetch",
                side_effect=FetchFailure("status"),
            ),
            self.assertRaises(FetchFailure) as caught,
        ):
            source_collection._fetch_with_fallback(URL, crawler=crawler)
        self.assertEqual("status", caught.exception.reason)


class SourceCollectionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "receipts"

    def collect(self, **overrides):
        values = {
            "root": self.root,
            "job": JOB,
            "run": RUN,
            "scheduled": SCHEDULED,
            "item": "item-1",
            "url": URL,
            "fetcher": mock.Mock(return_value=fetched()),
        }
        values.update(overrides)
        return source_collection.collect(**values), values["fetcher"]

    def test_contended_lock_respects_deadline_without_consuming_attempt(self):
        store = private_records.PrivateRecords(self.root)
        self.addCleanup(store.close)
        name = source_collection._index_name(JOB, RUN)
        fetcher = mock.Mock(return_value=fetched())
        with store.lock(name):
            with self.assertRaisesRegex(private_records.RecordError, "lock_busy"):
                self.collect(fetcher=fetcher, deadline=time.monotonic() + 0.1)
            fetcher.assert_not_called()
            self.assertIsNone(store.read(name))
        result, _ = self.collect(fetcher=fetcher, deadline=time.monotonic() + 2)
        self.assertTrue(result["ok"])
        fetcher.assert_called_once_with(URL)

    def test_expired_deadline_does_not_start_fetch_or_write_attempt(self):
        fetcher = mock.Mock(return_value=fetched())
        with self.assertRaisesRegex(private_records.RecordError, "lock_busy"):
            self.collect(fetcher=fetcher, deadline=time.monotonic() - 1)
        fetcher.assert_not_called()

    def test_nonfinite_deadline_is_refused_before_waiting(self):
        fetcher = mock.Mock(return_value=fetched())
        for deadline in (float("nan"), float("inf"), float("-inf")):
            with (
                self.subTest(deadline=deadline),
                self.assertRaisesRegex(private_records.RecordError, "lock_busy"),
            ):
                self.collect(fetcher=fetcher, deadline=deadline)
        fetcher.assert_not_called()

    def test_deadline_expires_immediately_after_lock(self):
        fetcher = mock.Mock(return_value=fetched())
        with (
            mock.patch.object(
                source_collection,
                "_remaining",
                side_effect=[1, private_records.RecordError("lock_busy")],
            ),
            self.assertRaisesRegex(private_records.RecordError, "lock_busy"),
        ):
            self.collect(fetcher=fetcher, deadline=time.monotonic() + 1)
        fetcher.assert_not_called()
        store = private_records.PrivateRecords(self.root)
        self.addCleanup(store.close)
        name = source_collection._index_name(JOB, RUN)
        with store.lock(name):
            self.assertIsNone(store.read(name))

    def test_collect_persists_actual_bytes_before_returning_receipt(self):
        result, fetcher = self.collect()
        self.assertTrue(result["ok"])
        self.assertEqual(result["source_url"], FINAL_URL)
        self.assertEqual(result["normalized_text"], SENTENCE)
        self.assertRegex(result["collection_call_id"], r"^[a-f0-9]{32}$")
        self.assertNotEqual(result["collection_call_id"], result["receipt_id"])
        records = list(self.root.glob("*.json"))
        self.assertEqual(len(records), 1)
        record = json.loads(records[0].read_bytes())
        self.assertEqual(record["body_sha256"], result["body_sha256"])
        self.assertEqual(record["collection_call_id"], result["collection_call_id"])
        self.assertEqual(fetcher.call_args.args, (URL,))

    def test_same_run_and_item_is_idempotent_but_url_replacement_conflicts(self):
        first, first_fetcher = self.collect()
        second_fetcher = mock.Mock(side_effect=AssertionError("must not refetch"))
        second, _ = self.collect(fetcher=second_fetcher)
        self.assertEqual(first, second)
        self.assertEqual(first_fetcher.call_count, 1)
        second_fetcher.assert_not_called()
        with self.assertRaisesRegex(ValueError, "source_conflict"):
            self.collect(url="https://example.org/replacement")

    def test_other_execution_cannot_reuse_receipt(self):
        receipt, _ = self.collect()
        with self.assertRaises(source_collection.SourceQuality) as caught:
            source_collection.resolve(
                self.root,
                JOB,
                "another-execution",
                SCHEDULED,
                [item()],
                [receipt["receipt_id"]],
            )
        self.assertEqual(
            caught.exception.failures,
            [{"item_id": "item-1", "codes": ["source_missing"]}],
        )

    def resolve(self, items, receipts=None):
        return source_collection.resolve(
            self.root, JOB, RUN, SCHEDULED, items, receipts
        )

    def test_items_pair_with_their_own_record_whatever_the_receipts(self):
        # 2026-11-12 news: one wrong receipt id refused the whole report.
        first, _ = self.collect(item="item-1")
        second, _ = self.collect(item="item-2", url="https://example.org/second")
        items = [item("item-1"), item("item-2")]
        expected = self.resolve(items, [first["receipt_id"], second["receipt_id"]])
        self.assertEqual([row["item_id"] for row in expected], ["item-1", "item-2"])
        self.assertEqual(
            [row["receipt_id"] for row in expected],
            [first["receipt_id"], second["receipt_id"]],
        )
        for receipts in (
            None,
            [],
            [second["receipt_id"], first["receipt_id"]],
            [first["receipt_id"], "f" * 32],
            [first["receipt_id"]],
            [first["receipt_id"], second["receipt_id"], "e" * 32],
        ):
            with self.subTest(receipts=receipts):
                self.assertEqual(self.resolve(items, receipts), expected)

    def test_complete_item_receipt_pairs_may_be_reordered_together(self):
        first, _ = self.collect(item="item-1")
        second, _ = self.collect(item="item-2", url="https://example.org/second")
        rows = self.resolve(
            [item("item-2"), item("item-1")],
            [second["receipt_id"], first["receipt_id"]],
        )
        self.assertEqual([row["item_id"] for row in rows], ["item-2", "item-1"])

    def test_uncollected_item_fails_alone_as_source_missing(self):
        self.collect(item="item-1")
        with self.assertRaises(source_collection.SourceQuality) as caught:
            self.resolve([item("item-1"), item("never-collected")])
        self.assertEqual(
            caught.exception.failures,
            [{"item_id": "never-collected", "codes": ["source_missing"]}],
        )

    def test_item_url_other_than_collected_final_url_fails_alone(self):
        self.collect(item="item-1")
        self.collect(item="item-2", url="https://example.org/second")
        moved = item("item-2", source_url="https://example.org/elsewhere")
        with self.assertRaises(source_collection.SourceQuality) as caught:
            self.resolve([item("item-1"), moved])
        self.assertEqual(
            caught.exception.failures,
            [{"item_id": "item-2", "codes": ["source_url_mismatch"]}],
        )

    def test_duplicate_item_id_is_still_a_hard_error(self):
        self.collect(item="item-1")
        with self.assertRaisesRegex(ValueError, "source_identity"):
            self.resolve([item("item-1"), item("item-1")])

    def test_quality_failures_name_every_failing_item(self):
        receipts = [
            self.collect(item=name, url=f"https://example.org/{name}")[0]["receipt_id"]
            for name in ("item-1", "item-2", "item-3")
        ]
        bad = {**item("item-1"), "title": "Example ships version 9.9"}
        worse = {**item("item-3"), "source_quotes": ["A sentence the page never says."]}
        with self.assertRaises(source_collection.SourceQuality) as caught:
            source_collection.resolve(
                self.root, JOB, RUN, SCHEDULED, [bad, item("item-2"), worse], receipts
            )
        self.assertEqual(str(caught.exception), "source_quality")
        self.assertEqual(
            caught.exception.failures,
            [
                {"item_id": "item-1", "codes": ["number_not_found"]},
                {"item_id": "item-3", "codes": ["quote_not_found"]},
            ],
        )
        rows = source_collection.resolve(
            self.root, JOB, RUN, SCHEDULED, [item("item-2")], receipts[1:2]
        )
        self.assertEqual([row["item_id"] for row in rows], ["item-2"])

    def test_tampered_source_bytes_are_rejected(self):
        self.collect()
        path = next(self.root.glob("*.json"))
        record = json.loads(path.read_bytes())
        record["body_b64"] = "dGFtcGVyZWQ="
        path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "invalid_record"):
            self.resolve([item()])

    def test_receipt_is_not_returned_when_atomic_write_fails(self):
        with mock.patch.object(
            private_records.PrivateRecords,
            "write",
            side_effect=private_records.RecordError("write_failed"),
        ):
            with self.assertRaisesRegex(private_records.RecordError, "write_failed"):
                self.collect()
        self.assertEqual(list(self.root.glob("*.json")), [])

    def test_fetch_before_scheduled_instant_is_rejected(self):
        early = fetched(fetched_at="2026-10-31T23:59:59Z")
        with self.assertRaisesRegex(ValueError, "invalid_record"):
            self.collect(fetcher=mock.Mock(return_value=early))

    def test_run_rejects_the_101st_item_before_fetch(self):
        shared_fetcher = mock.Mock(return_value=fetched())
        for index in range(source_collection.MAX_RUN_ITEMS):
            self.collect(
                item=f"item-{index}",
                url=f"https://example.org/{index}",
                fetcher=shared_fetcher,
            )
        denied = mock.Mock(side_effect=AssertionError("must not fetch item 101"))
        with self.assertRaisesRegex(ValueError, "source_item_limit"):
            self.collect(item="item-101", url="https://example.org/101", fetcher=denied)
        denied.assert_not_called()

    def test_failed_fetch_budget_is_persisted_before_network(self):
        fetcher = mock.Mock(side_effect=RuntimeError("synthetic fetch failure"))
        for _ in range(source_collection.MAX_ITEM_FETCH_ATTEMPTS):
            with self.assertRaisesRegex(RuntimeError, "synthetic fetch failure"):
                self.collect(fetcher=fetcher)
        with self.assertRaisesRegex(ValueError, "source_attempt_limit"):
            self.collect(fetcher=fetcher)
        self.assertEqual(fetcher.call_count, source_collection.MAX_ITEM_FETCH_ATTEMPTS)

    def test_timeout_after_attempt_keeps_attempt_and_allows_retry(self):
        with self.assertRaises(FetchFailure):
            self.collect(
                fetcher=mock.Mock(side_effect=FetchFailure("timeout", True)),
                deadline=time.monotonic() + 2,
            )
        store = private_records.PrivateRecords(self.root)
        self.addCleanup(store.close)
        name = source_collection._index_name(JOB, RUN)
        with store.lock(name):
            index = json.loads(store.read(name))
            self.assertIsNone(
                store.read(source_collection._key(JOB, RUN, "item-1") + ".json")
            )
        self.assertEqual(index["items"]["item-1"]["attempts"], 1)
        self.assertTrue(self.collect(deadline=time.monotonic() + 2)[0]["ok"])

    def test_concurrent_same_item_fetches_once_and_returns_one_receipt(self):
        entered = threading.Event()
        release = threading.Event()
        results = []
        errors = []

        def fetcher(_url):
            entered.set()
            self.assertTrue(release.wait(timeout=2))
            return fetched()

        def invoke():
            try:
                results.append(self.collect(fetcher=fetcher)[0])
            except BaseException as error:
                errors.append(error)

        first = threading.Thread(target=invoke)
        second = threading.Thread(target=invoke)
        first.start()
        self.assertTrue(entered.wait(timeout=2))
        second.start()
        release.set()
        first.join(timeout=5)
        second.join(timeout=5)
        self.assertEqual(errors, [])
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["receipt_id"], results[1]["receipt_id"])


class PrivateRecordsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "private"
        self.store = private_records.PrivateRecords(self.root)
        self.addCleanup(self.store.close)

    def test_written_records_are_private_single_link_files(self):
        self.store.write("state.json", b"payload")
        info = (self.root / "state.json").stat()
        self.assertEqual(stat.S_IMODE(info.st_mode), 0o600)
        self.assertEqual(info.st_nlink, 1)
        self.assertEqual(self.store.read("state.json"), b"payload")

    def test_symlink_hardlink_fifo_and_unsafe_mode_are_rejected(self):
        outside = self.root.parent / "outside"
        outside.write_bytes(b"outside")
        os.chmod(outside, 0o600)
        (self.root / "link.json").symlink_to(outside)
        with self.assertRaises((OSError, private_records.RecordError)):
            self.store.read("link.json")
        os.link(outside, self.root / "hard.json")
        with self.assertRaisesRegex(private_records.RecordError, "unsafe_record"):
            self.store.read("hard.json")
        os.mkfifo(self.root / "fifo.json", 0o600)
        with self.assertRaisesRegex(private_records.RecordError, "unsafe_record"):
            self.store.read("fifo.json")
        unsafe = self.root / "unsafe.json"
        unsafe.write_bytes(b"unsafe")
        unsafe.chmod(0o644)
        with self.assertRaisesRegex(private_records.RecordError, "unsafe_record"):
            self.store.read("unsafe.json")

    def test_oversized_record_is_rejected_without_content_in_error(self):
        path = self.root / "large.json"
        path.write_bytes(b"synthetic-secret" * 32)
        path.chmod(0o600)
        with self.assertRaisesRegex(
            private_records.RecordError, "record_too_large"
        ) as caught:
            self.store.read("large.json", limit=16)
        self.assertNotIn("synthetic-secret", str(caught.exception))

    def test_failed_replace_preserves_previous_record(self):
        self.store.write("state.json", b"old")
        with mock.patch.object(
            private_records.os, "replace", side_effect=OSError("synthetic failure")
        ):
            with self.assertRaises(OSError):
                self.store.write("state.json", b"new")
        self.assertEqual(self.store.read("state.json"), b"old")
        self.assertEqual(list(self.root.glob(".tmp-*")), [])

    def test_lock_path_rebinding_is_rejected_before_critical_section(self):
        key = "report-1"
        lock_name = ".lock-" + hashlib.sha256(key.encode()).hexdigest()
        opened = threading.Event()
        entered = []
        failures = []
        original_open = private_records.os.open

        def observed_open(path, *args, **kwargs):
            descriptor = original_open(path, *args, **kwargs)
            if path == lock_name and threading.current_thread().name == "contender":
                opened.set()
            return descriptor

        def contend():
            other = private_records.PrivateRecords(self.root)
            try:
                with other.lock(key):
                    entered.append(True)
            except BaseException as error:
                failures.append(error)
            finally:
                other.close()

        with self.store.lock(key):
            with mock.patch.object(
                private_records.os, "open", side_effect=observed_open
            ):
                thread = threading.Thread(target=contend, name="contender")
                thread.start()
                self.assertTrue(opened.wait(timeout=2))
                (self.root / lock_name).unlink()
                descriptor = original_open(
                    self.root / lock_name,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    0o600,
                )
                os.close(descriptor)
        thread.join(timeout=5)
        self.assertEqual(entered, [])
        self.assertEqual(len(failures), 1)
        self.assertIsInstance(failures[0], private_records.RecordError)


if __name__ == "__main__":
    unittest.main()
