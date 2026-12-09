"""Queue cursor mode against the blog-data SPEC-0167 queue contract (TSK-0052 E02).

ContractGateway models the contract at blog-data dev 95320feb: reports carry a
stored queue_seq, the queue lists unattested, undeferred reports above `after`,
`next_after` is the last listed sequence or null on the last page, due
deferrals return above every number issued, `requeue` renumbers waiting
reports after a restore, and a restore hold refuses every POST with 503
RESTORE_HOLD.
"""

import copy
import hashlib
import http.client
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

WORKLOAD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKLOAD))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from publisher import attester  # noqa: E402
from publisher.http_transport import HttpResponse  # noqa: E402
from publisher.source_fetch import FetchFailure  # noqa: E402
from test_attester import GOOD, T0, Fetcher, item, page, request  # noqa: E402

HOLD = HttpResponse(503, b'{"error":"RESTORE_HOLD"}', "application/json")


def rid(n):
    return f"00000000-0000-4000-8000-{n:012d}"


class ContractGateway:
    def __init__(self, clock):
        self.clock = clock
        self.last = 0
        self.reports = {}  # id -> {"seq", "retry_at", "attested", "request"}
        self.afters = []
        self.attest_posts = []
        self.hold = False

    def _next(self):
        self.last += 1
        return self.last

    def ingest(self, report_id, raw):
        self.reports[report_id] = {
            "seq": self._next(),
            "retry_at": None,
            "attested": False,
            "request": raw,
        }

    # reader side
    def pages(self, after=0, limit=attester.MAX_ITEMS):
        while True:
            self.afters.append(after)
            if not self.hold:
                for rep in sorted(self.reports.values(), key=lambda r: r["seq"]):
                    if rep["retry_at"] is not None and rep["retry_at"] <= self.clock():
                        rep.update(seq=self._next(), retry_at=None)
            rows = sorted(
                (r["seq"], i)
                for i, r in self.reports.items()
                if r["seq"] > after and not r["attested"] and r["retry_at"] is None
            )[: limit + 1]
            chosen = rows[:limit]
            following = chosen[-1][0] if len(rows) > limit else None
            yield [i for _, i in chosen], following
            if following is None:
                return
            after = following

    def request(self, report_id):
        return self.reports[report_id]["request"]

    def defer(self, report_id, retry_at):
        if self.hold:
            raise attester.RestoreHold("RESTORE_HOLD")
        rep = self.reports[report_id]
        if rep["attested"]:
            return
        if not self.clock() < retry_at <= self.clock() + timedelta(hours=24):
            raise attester.GatewayError("defer_status")
        rep["retry_at"] = retry_at

    # sender side
    def send(self, report_id, body):
        if self.hold:
            return HOLD
        self.attest_posts.append((report_id, body))
        rep = self.reports[report_id]
        status = 200 if rep["attested"] else 201
        rep["attested"] = True
        return HttpResponse(status, b"{}", "application/json")

    # operator side
    def snapshot(self):
        return copy.deepcopy(self.reports)

    def restore(self, snap):
        """An older copy loses later attestations; requeue renumbers above all."""
        self.reports = copy.deepcopy(snap)
        for rep in sorted(self.reports.values(), key=lambda r: r["seq"]):
            if not rep["attested"] and rep["retry_at"] is None:
                rep["seq"] = self._next()


class CursorTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "state"
        self.evidence = Path(tmp.name) / "evidence"
        self.key = Ed25519PrivateKey.generate()
        self.now = T0
        self.gateway = ContractGateway(lambda: self.now)

    def go(self, fetcher):
        return attester.run(
            self.gateway,
            self.gateway.send,
            key_id="k1",
            key=self.key,
            state_dir=self.state,
            evidence_dir=self.evidence,
            fetcher=fetcher,
            now=lambda: self.now,
            cursor=True,
            page_size=2,
        )

    def fill(self, count, start=1):
        ids = [rid(n) for n in range(start, start + count)]
        for report_id in ids:
            self.gateway.ingest(report_id, request([item("a")]))
        return ids

    def cursor(self):
        path = self.state / attester.CURSOR_RECORD
        return json.loads(path.read_bytes())["after"] if path.exists() else 0

    def attested_once(self, ids):
        posts = [r for r, _ in self.gateway.attest_posts]
        return sorted(posts) == sorted(ids)

    def test_reports_past_ten_pages_are_reached_by_the_next_run(self):
        ids = self.fill(23)  # 12 pages of 2
        first = self.go(Fetcher({GOOD: page()}))
        self.assertEqual(20, first["attested"])  # ten pages, then stop quietly
        self.assertNotIn("errors", first)
        self.assertGreater(self.cursor(), 0)
        second = self.go(Fetcher({GOOD: page()}))
        self.assertEqual(3, second["attested"])
        self.assertTrue(self.attested_once(ids))

    def test_restart_resumes_from_the_stored_cursor(self):
        self.fill(6)
        self.go(Fetcher({GOOD: page()}))
        stored = self.cursor()
        self.assertGreater(stored, 0)
        self.gateway.afters.clear()
        self.go(Fetcher({GOOD: page()}))
        self.assertEqual(stored, self.gateway.afters[0])

    def test_pending_source_is_deferred_and_returns_above_the_cursor(self):
        flaky = "https://example.org/flaky"
        self.gateway.ingest(rid(1), request([item("a", url=flaky)]))
        later = self.fill(4, start=2)
        fetcher = Fetcher({GOOD: page(), flaky: FetchFailure("connect", True)})
        counts = self.go(fetcher)
        self.assertEqual(1, counts["deferred"])
        self.assertEqual(4, counts["attested"])  # later reports are not starved
        self.assertEqual(
            self.now + attester.DEFER_STEP, self.gateway.reports[rid(1)]["retry_at"]
        )
        self.now += attester.DEFER_STEP
        fetcher.table[flaky] = page()
        counts = self.go(fetcher)
        self.assertEqual(1, counts["attested"])
        self.assertTrue(self.attested_once([rid(1), *later]))

    def test_deferral_stops_at_the_six_hour_window_then_signs(self):
        flaky = "https://example.org/flaky"
        self.gateway.ingest(rid(1), request([item("a", url=flaky)]))
        fetcher = Fetcher({flaky: FetchFailure("connect", True)})
        for _ in range(40):
            self.go(fetcher)
            retry_at = self.gateway.reports[rid(1)]["retry_at"]
            if retry_at is None:
                break
            self.assertLessEqual(retry_at, T0 + timedelta(hours=6))
            self.now = retry_at
        body = json.loads(self.gateway.attest_posts[-1][1])
        self.assertEqual([], body["verified_items"])  # unverified after 6 h
        self.assertTrue(self.attested_once([rid(1)]))

    def test_restore_resends_the_stored_signature_without_new_work(self):
        ids = self.fill(4)
        snap = self.gateway.snapshot()  # older copy: nothing attested yet
        fetcher = Fetcher({GOOD: page()})
        self.go(fetcher)
        posts = list(self.gateway.attest_posts)
        self.gateway.restore(snap)
        counts = self.go(fetcher)
        self.assertEqual(len(ids), counts["resent"])
        self.assertEqual(1, len(fetcher.calls))  # no new fetch, no new signature
        self.assertEqual(
            [b for _, b in posts],
            [b for _, b in self.gateway.attest_posts[len(posts) :]],
        )
        self.assertTrue(all(r["attested"] for r in self.gateway.reports.values()))

    def test_restore_hold_stops_the_run_and_keeps_the_cursor(self):
        self.fill(4)
        self.gateway.hold = True
        counts = self.go(Fetcher({GOOD: page()}))
        self.assertEqual(0, counts["attested"])
        self.assertEqual(1, counts["errors"]["RestoreHold"])
        self.assertEqual(0, self.cursor())
        self.gateway.hold = False
        counts = self.go(Fetcher({GOOD: page()}))
        self.assertEqual(4, counts["attested"])
        self.assertTrue(all(r["attested"] for r in self.gateway.reports.values()))

    def test_legacy_mode_keeps_its_output(self):
        self.fill(1)

        class Legacy:
            queue = staticmethod(lambda: iter([rid(1)]))
            request = staticmethod(self.gateway.request)

        counts = attester.run(
            Legacy(),
            self.gateway.send,
            key_id="k1",
            key=self.key,
            state_dir=self.state,
            evidence_dir=self.evidence,
            fetcher=Fetcher({GOOD: page()}),
            now=lambda: self.now,
        )
        self.assertEqual(
            {"attested": 1, "held_items": 0, "skipped": 0, "retry": 0, "rejected": 0},
            counts,
        )


class ReaderHttpTest(unittest.TestCase):
    def reader(self, answer):
        self.posts, self.gets = [], []

        def poster(host, port, path, headers, body):
            self.posts.append((path, json.loads(body)))
            return answer

        def opener(host, port, path, headers):
            self.gets.append(path)
            return 200, json.dumps({"items": [], "next_after": None}).encode()

        return attester.GatewayReader(
            "https://gateway.test",
            ("Authorization", "Bearer x"),
            opener=opener,
            poster=poster,
        )

    def test_defer_posts_the_contract_body_and_maps_answers(self):
        when = T0 + timedelta(minutes=15, microseconds=123456)
        self.reader((201, b"{}")).defer(rid(1), when)
        self.assertEqual(
            [
                (
                    f"/v1/ingestions/{rid(1)}/deferrals",
                    {"retry_at": "2026-11-01T12:15:00.123Z"},
                )
            ],
            self.posts,
        )
        self.reader((409, b'{"error":"ALREADY_ATTESTED"}')).defer(rid(1), when)
        with self.assertRaises(attester.RestoreHold):
            self.reader((503, b'{"error":"RESTORE_HOLD"}')).defer(rid(1), when)
        for answer in [(404, b'{"error":"NOT_FOUND"}'), (503, b"{}"), (422, b"x")]:
            with self.assertRaises(attester.GatewayError) as caught:
                self.reader(answer).defer(rid(1), when)
            self.assertNotIsInstance(caught.exception, attester.RestoreHold)

    def test_pages_start_at_the_given_cursor_and_limit(self):
        reader = self.reader((201, b"{}"))
        self.assertEqual([([], None)], list(reader.pages(41, 2)))
        self.assertEqual(["/v1/attestation-queue?limit=2&after=41"], self.gets)

    def test_cli_flag_turns_cursor_mode_on(self):
        from publisher import cli

        seen = {}
        original = attester.run
        self.addCleanup(setattr, attester, "run", original)
        attester.run = lambda *a, **kw: seen.update(kw) or {"rejected": 0}
        with tempfile.TemporaryDirectory() as tmp:
            auth = Path(tmp) / "auth"
            auth.write_text("Authorization: Bearer x\n")
            auth.chmod(0o600)
            key = Path(tmp) / "key"
            from cryptography.hazmat.primitives import serialization

            key.write_bytes(
                Ed25519PrivateKey.generate().private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
            key.chmod(0o600)
            base = [
                "attest-queue",
                "--gateway",
                "https://gateway.test",
                "--auth-header-file",
                str(auth),
                "--signing-key",
                str(key),
                "--key-id",
                "k1",
                "--state-dir",
                tmp,
                "--evidence-dir",
                tmp,
            ]
            for argv, expected in [(base, False), ([*base, "--queue-cursor"], True)]:
                seen.clear()
                try:
                    cli.main(argv)
                except SystemExit:
                    pass
                self.assertIs(expected, seen.get("cursor"))


BLOGDATA = os.environ.get("HYHOME_BLOGDATA_ROOT")


@unittest.skipUnless(
    BLOGDATA and shutil.which("node"),
    "set HYHOME_BLOGDATA_ROOT to a blog-data checkout at dev 95320feb or later",
)
class BlogDataGatewayTest(unittest.TestCase):
    """WU-0003 procedure against the real blog-data Gateway, loopback only.

    Synthetic tokens, a temporary data folder and an unapproved fetch: nothing
    touches HOME's Gateway, its credentials or the network.
    """

    INGEST, ATTEST = "synthetic-ingest-credential", "synthetic-attest-credential"
    FLAKY = "https://example.org/flaky"

    def setUp(self):
        from cryptography.hazmat.primitives import serialization

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.data = self.tmp / "data"
        self.state = self.tmp / "state"
        self.evidence = self.tmp / "evidence"
        self.key = Ed25519PrivateKey.generate()
        public = self.key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        sha = lambda text: hashlib.sha256(text.encode()).hexdigest()  # noqa: E731
        self.config = self.tmp / "gateway.json"
        self.config.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "data_dir": str(self.data),
                    "host": "127.0.0.1",
                    "port": 0,
                    "credentials": [
                        {
                            "producer": "hermes",
                            "token_sha256": sha(self.INGEST),
                            "scopes": ["ingest"],
                        },
                        {
                            "producer": "hermes",
                            "token_sha256": sha(self.ATTEST),
                            "scopes": ["read", "attest"],
                        },
                    ],
                    "export": {
                        "attestation_keys": [
                            {"key_id": "k1", "public_key": public.decode()}
                        ]
                    },
                }
            )
        )
        self.config.chmod(0o600)
        self.proc = None
        self.addCleanup(self.stop)

    def node(self, *args, stdin=None):
        return subprocess.run(
            ["node", *args],
            cwd=BLOGDATA,
            input=stdin,
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        ).stdout

    def start(self):
        self.proc = subprocess.Popen(
            [
                "node",
                "scripts/ops/ingestion-gateway.mjs",
                "serve",
                "--config",
                str(self.config),
            ],
            cwd=BLOGDATA,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        self.port = json.loads(self.proc.stdout.readline())["port"]

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGTERM)
            self.proc.wait(10)
        if self.proc:
            self.proc.stdout.close()
        self.proc = None

    def http(self, method, path, token, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Authorization": f"Bearer {token}"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        answer = response.status, response.read()
        connection.close()
        return answer

    def sql(self, statement):
        return json.loads(
            self.node(
                "--input-type=module",
                "-e",
                "import {DatabaseSync} from 'node:sqlite';"
                "const db=new DatabaseSync(process.argv[1]);"
                "const s=process.argv[2];"
                "console.log(JSON.stringify(/^select/i.test(s)?db.prepare(s).all():db.exec(s)??null));",
                str(self.data / "ingestion.sqlite3"),
                statement,
            )
        )

    def ingest(self, count):
        payloads = json.loads(
            self.node(
                "--input-type=module",
                "-e",
                "import {report} from './tests/workspace/ingestion-export-fixtures.mjs';"
                "console.log(JSON.stringify(Array.from({length:+process.argv[1]},"
                "(_,i)=>report('25674fbc0bf3',`run-${i}`,[['devops',`item ${i}`]]))));",
                str(count),
            )
        )
        payloads[-1]["items"][0]["source_url"] = self.FLAKY
        for payload in payloads:
            status, _ = self.http(
                "POST", "/v1/ingestions", self.INGEST, json.dumps(payload).encode()
            )
            self.assertEqual(201, status)

    def attest(self):
        def opener(host, port, path, headers):
            return self.http("GET", path, self.ATTEST)

        def poster(host, port, path, headers, body):
            return self.http("POST", path, self.ATTEST, body)

        def send(report_id, body):
            status, answer = self.http(
                "POST", f"/v1/ingestions/{report_id}/attestations", self.ATTEST, body
            )
            return HttpResponse(status, answer, "application/json")

        def fetcher(url):
            self.fetches.append(url)
            if url == self.FLAKY:
                raise FetchFailure("connect", True)
            raise FetchFailure("url")  # final: sign without the network

        reader = attester.GatewayReader(
            "https://gateway.test",
            ("Authorization", "unused"),
            opener=opener,
            poster=poster,
        )
        return attester.run(
            reader,
            send,
            key_id="k1",
            key=self.key,
            state_dir=self.state,
            evidence_dir=self.evidence,
            fetcher=fetcher,
            cursor=True,
            page_size=2,
        )

    def test_pages_vacuum_deferral_restore_hold_and_resend(self):
        self.fetches = []
        self.start()
        self.ingest(23)  # 12 pages of 2
        self.stop()
        older = self.tmp / "older.sqlite3"
        shutil.copyfile(self.data / "ingestion.sqlite3", older)

        self.start()
        first = self.attest()
        self.assertEqual((20, 0), (first["attested"], first["deferred"]))
        self.stop()
        self.sql("VACUUM")  # rowid may change; queue_seq must not
        self.start()
        second = self.attest()
        self.assertEqual((2, 1), (second["attested"], second["deferred"]))
        self.assertEqual([{"n": 22}], self.sql("SELECT count(*) n FROM attestations"))
        signed = len(list(self.evidence.iterdir()))
        fetched = len(self.fetches)

        # Restore the older copy under a hold, requeue, then lift the hold.
        self.stop()
        for suffix in ("", "-wal", "-shm"):
            (self.data / f"ingestion.sqlite3{suffix}").unlink(missing_ok=True)
        shutil.copyfile(older, self.data / "ingestion.sqlite3")
        (self.data / "ingestion.sqlite3").chmod(0o600)
        (self.data / "RESTORE_HOLD").write_text("")
        self.node(
            "scripts/ops/ingestion-gateway.mjs", "requeue", "--config", str(self.config)
        )
        self.start()
        held = self.attest()
        self.assertEqual(1, held["errors"]["RestoreHold"])
        self.assertEqual(0, held["resent"] + held["attested"])
        self.assertEqual([{"n": 0}], self.sql("SELECT count(*) n FROM attestations"))
        self.stop()
        (self.data / "RESTORE_HOLD").unlink()
        self.start()
        totals = {"resent": 0, "deferred": 0, "attested": 0}
        for _ in range(3):
            counts = self.attest()
            for key in totals:
                totals[key] += counts[key]
        self.assertEqual({"resent": 22, "deferred": 1, "attested": 0}, totals)
        self.assertEqual([{"n": 22}], self.sql("SELECT count(*) n FROM attestations"))
        # Nothing was signed again; only the still-pending source was fetched again.
        self.assertEqual(signed, len(list(self.evidence.iterdir())))
        self.assertEqual({self.FLAKY}, set(self.fetches[fetched:]))


if __name__ == "__main__":
    unittest.main()
