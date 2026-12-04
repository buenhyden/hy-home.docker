import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

if os.name != "nt":
    raise unittest.SkipTest("Windows backend")

from ._bundle import ROOT, SCRATCH  # builds the deployed package

# isort: split

from research_report import home, tools
from research_report import webhook_transport as wt

PEER = str(Path(__file__).with_name("_peer.py"))
JOB = "6eabd835f969"  # the "news" job id the plugin allows
REPORT = (
    "# Daily brief\n\n" + "A sentence of real report text that is long enough.\n" * 30
)
RECEIPT = {
    "id": "0123abcd-0123-4abc-8abc-0123456789ab",
    "persisted": True,
    "duplicate": False,
    "status": "received",
    "candidate_count": 1,
    "status_url": "/v1/ingestions/0123abcd-0123-4abc-8abc-0123456789ab",
}


def fake_response(status=201):
    body = json.dumps(RECEIPT).encode()
    return wt.Response(status, body, "application/json")


class ToolsBase(unittest.TestCase):
    execution = "e2e0123abcd"

    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.base = Path(tempfile.mkdtemp(prefix="tl-", dir=str(SCRATCH)))
        self.addCleanup(lambda: shutil.rmtree(self.base, ignore_errors=True))
        self.temp = self.base / "temp"
        self.temp.mkdir()
        self.metrics = self.base / "metrics"
        self.metrics.mkdir()
        patches = {
            "HERMES_HOME": self.base,
            "OUTBOX_DIR": self.base / "data" / "outbox",
            "SOURCE_DIR": self.base / "data" / "source",
            "REPORT_DIR": self.base / "data" / "reports",
            "METRICS_STATE_DIR": self.base / "data" / "metrics-state",
            "METRICS_DIR": self.metrics,
            "SECRET_FILE": self.base / "secrets" / "research-webhook.secret",
            "ADDRESS_POLICY_FILE": self.base / "config" / "allowed-cidrs",
        }
        for name, value in patches.items():
            patcher = mock.patch.object(tools, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(
            tools, "_report_roots", lambda: {os.path.normpath(str(self.temp))}
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.run_info = SimpleNamespace(
            job_id=JOB,
            execution_id=self.execution,
            scheduled_instant="2026-12-04T00:00:00Z",
        )
        tools._CTX = SimpleNamespace(current_cron_execution=lambda: self.run_info)
        self.addCleanup(setattr, tools, "_CTX", None)
        env = mock.patch.dict(
            os.environ,
            {
                "RESEARCH_WEBHOOK_SECRET": "unit-test-secret",
                "RESEARCH_WEBHOOK_ALLOWED_CIDRS": "192.0.2.0/24",
            },
        )
        env.start()
        self.addCleanup(env.stop)

    def write_report(self, text=REPORT, dirname="tmp.AbCd123456"):
        directory = self.temp / dirname
        directory.mkdir(exist_ok=True)
        (directory / "report.md").write_bytes(text.encode("utf-8"))
        return str(directory / "report.md")

    def submit(self, path, items=None):
        payload = {"schema_version": "1.0", "items": [] if items is None else items}
        return json.loads(
            tools.handle_submit_report({"payload": payload, "report_path": path})
        )


class SubmitStoresReport(ToolsBase):
    def test_empty_items_run_stores_report_and_derived_files(self):
        result = self.submit(self.write_report())
        self.assertEqual(
            (result["ok"], result["status"], result["gateway"]),
            (True, "stored", "skipped_no_items"),
        )
        files = result["report"]
        self.assertEqual(files["contract_version"], 3)
        for key in ("report_path", "email_path", "telegram_path"):
            self.assertTrue(os.path.isfile(files[key]), key)
            self.assertNotIn(
                "\\", files[key], "paths are handed to Git Bash: forward slashes only"
            )
        stored = Path(files["report_path"]).read_bytes()
        self.assertEqual(stored, REPORT.encode())
        self.assertEqual(files["report_sha256"], hashlib.sha256(stored).hexdigest())
        manifest = json.loads(
            Path(files["report_path"]).with_name("manifest.json").read_bytes()
        )
        self.assertEqual(manifest["job_id"], JOB)
        self.assertEqual(manifest["execution_id"], self.execution)
        self.assertIn(
            "Daily brief", Path(files["telegram_path"]).read_text(encoding="utf-8")
        )

    def test_replay_is_idempotent_and_a_different_report_conflicts(self):
        path = self.write_report()
        first = self.submit(path)
        self.assertEqual(self.submit(path)["report"], first["report"])
        changed = self.write_report(
            REPORT + "one more line\n", dirname="tmp.Other123456"
        )
        conflict = self.submit(changed)
        self.assertEqual(conflict["error"], "report_conflict")
        self.assertEqual(
            conflict["report"], first["report"]
        )  # points at what is stored
        self.assertEqual(
            Path(first["report"]["report_path"]).read_bytes(), REPORT.encode()
        )

    def test_stored_copy_may_be_passed_back_in_any_path_spelling(self):
        first = self.submit(self.write_report())
        stored = first["report"]["report_path"]
        for spelling in (stored, stored.replace("/", "\\"), stored.upper()):
            again = self.submit(spelling)
            self.assertTrue(again["ok"], spelling)

    def test_report_directory_is_private_and_refuses_junctions(self):
        first = self.submit(self.write_report())
        directory = Path(first["report"]["report_path"]).parent
        from research_report import acl_policy, winfs

        self.assertEqual(
            acl_policy.private_acl_problems(
                winfs.sddl_of_path(directory),
                winfs.current_user_sid(),
                elevated=winfs.is_elevated(),
                require_protected=True,
            ),
            [],
        )
        # an attacker swaps the per-run directory for a junction: the next call refuses to use it
        moved = directory.with_name(directory.name + "-moved")
        os.rename(directory, moved)
        target = self.base / "elsewhere"
        target.mkdir()
        r = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(directory), str(target)],
            capture_output=True,
            check=False,
        )
        if r.returncode:
            self.skipTest("no junction")
        try:
            result = self.submit(self.write_report())
            self.assertEqual(result["error"], "report_store_unavailable")
            self.assertEqual(os.listdir(target), [])
        finally:
            os.rmdir(directory)

    def test_report_outside_the_temp_root_is_blocked(self):
        outside = self.base / "tmp.AbCd123456"
        outside.mkdir()
        (outside / "report.md").write_bytes(REPORT.encode())
        result = self.submit(str(outside / "report.md"))
        self.assertEqual(
            (result["error"], result["state"]), ("report_path_not_allowed", "BLOCKED")
        )

    def test_report_directory_must_be_named_tmp_dot_six_or_more_alphanumerics(self):
        # The submit tool inherits report_file's name rule (behavioural pin, see
        # test_report_file_nt): other names are blocked even inside the temp root.
        for dirname in ("tmp.short", "tmp.AbCd12-345", "other.AbCd123456"):
            with self.subTest(dirname=dirname):
                result = self.submit(self.write_report(dirname=dirname))
                self.assertEqual(
                    (result["error"], result["state"]),
                    ("report_path_not_allowed", "BLOCKED"),
                )
        self.assertTrue(self.submit(self.write_report(dirname="tmp.AbCd12"))["ok"])

    def test_metrics_are_written_atomically_for_the_exporter(self):
        self.submit(self.write_report())
        text = (self.metrics / tools.METRICS_FILE).read_text(encoding="utf-8")
        self.assertIn(
            'hermes_research_last_outcome_timestamp_seconds{job_kind="news",outcome="stored_no_items"}',
            text,
        )
        self.assertEqual(
            [n for n in os.listdir(self.metrics) if n.endswith(".tmp")], []
        )
        state = (tools.METRICS_STATE_DIR / "state.json").read_bytes()
        self.assertIn(b"stored_no_items", state)


# scheduled_at / collected_at: stable across retries
FIXED_AT = "2020-01-01T00:00:00.000Z"


def stamp(seconds_ago=0):
    moment = datetime.now(UTC) - timedelta(seconds=seconds_ago)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def payload_for(
    execution, generated_at=None, collected_at=FIXED_AT, scheduled_at=FIXED_AT
):
    # Only generated_at is allowed to differ between a first send and its replay: the
    # product compares the stored record against a payload rebuilt with the stored
    # generated_at (tools._send expected_payload).  scheduled_at and collected_at come
    # from the cron slot and from the stored source receipts, so they are fixed here;
    # stamping all three with the wall clock made a replay that crossed a second
    # boundary look like a changed payload (record_unverifiable) -- a test flake.
    generated_at = generated_at or stamp()
    return {
        "schema_version": "1.0",
        "producer": "hermes",
        "job_id": JOB,
        "run_id": execution,
        "idempotency_key": f"{JOB}-{execution}",
        "generated_at": generated_at,
        "collected_at": collected_at,
        "scheduled_at": scheduled_at,
        "items": [{"item_id": "a1", "title": "t", "body": "b" * 50, "kind": "news"}],
    }


class ReportRoots(unittest.TestCase):
    def test_protected_research_tmp_is_a_report_root(self):
        # Git Bash mktemp inherits its parent's ACL, so the agent needs one root
        # the owner created private (Hermes review t_cfda37c2).
        expected = os.path.normpath(str(tools.HERMES_HOME / "cache" / "research-tmp"))
        self.assertIn(expected, tools._report_roots())


class OutboxDedupe(ToolsBase):
    def send(self, execution, post, **fields):
        run = SimpleNamespace(job_id=JOB, execution_id=execution)
        payload = payload_for(execution, **fields)
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        _, validator, records = tools._modules()
        with mock.patch.object(wt, "post", post):
            return tools._send(
                run, payload, raw, "0" * 64, payload["items"], records, validator
            ), payload

    def test_persisted_once_then_replays_from_the_receipt_without_a_second_post(self):
        calls = []

        def post(*args, **kwargs):
            calls.append(1)
            return fake_response()

        first, _ = self.send(self.execution, post)
        self.assertEqual((first["ok"], first["status"]), (True, "persisted"))
        again, _ = self.send(self.execution, post)
        self.assertEqual((again["ok"], again["status"]), (True, "already_persisted"))
        self.assertEqual(len(calls), 1)
        raw_names = os.listdir(tools.OUTBOX_DIR)
        self.assertIn(f"{JOB}%3A{JOB}-{self.execution}.json", raw_names)
        self.assertNotIn(
            JOB,
            raw_names,
            "a colon in the name would have made an NTFS alternate stream",
        )

    def test_failing_gateway_is_attempted_three_times_then_refused_to_resend(self):
        calls = []

        def post(*args, **kwargs):
            calls.append(1)
            raise wt.TransportFailure("timeout", retryable=True)

        with mock.patch("time.sleep"):
            first, _ = self.send(self.execution, post)
            self.assertEqual(first["error"], "delivery_uncertain")
            self.assertEqual(len(calls), 3)
            second, _ = self.send(self.execution, post)
        self.assertEqual(second["error"], "delivery_uncertain")
        self.assertEqual(
            len(calls), 3, "an unconfirmed record is not resent by a plain replay"
        )

    def test_replay_in_another_clock_second_is_still_a_replay(self):
        # Deterministic form of the old flake: the replay's generated_at is never the
        # first call's (here 5 s apart, no sleeping, no dependence on the wall clock).
        calls = []

        def post(*args, **kwargs):
            calls.append(1)
            return fake_response()

        first, _ = self.send(self.execution, post, generated_at=stamp(5))
        self.assertEqual((first["ok"], first["status"]), (True, "persisted"))
        again, _ = self.send(self.execution, post, generated_at=stamp(0))
        self.assertEqual((again["ok"], again["status"]), (True, "already_persisted"))
        self.assertEqual(len(calls), 1)

    def test_unconfirmed_record_stays_refused_when_generated_at_drifts(self):
        calls = []

        def post(*args, **kwargs):
            calls.append(1)
            raise wt.TransportFailure("timeout", retryable=True)

        with mock.patch("time.sleep"):
            first, _ = self.send(self.execution, post, generated_at=stamp(5))
            self.assertEqual(first["error"], "delivery_uncertain")
            second, _ = self.send(self.execution, post, generated_at=stamp(0))
        self.assertEqual(second["error"], "delivery_uncertain")
        self.assertEqual(len(calls), 3)

    def test_replay_with_a_changed_scheduled_or_collected_at_is_refused_not_resent(
        self,
    ):
        # The product invariant the flake exposed, pinned on purpose: a stored record is
        # only replayed for the same payload.  Only generated_at may differ.
        for field in ("scheduled_at", "collected_at"):
            with self.subTest(field=field):
                execution = f"e2e{field[:4]}0001"
                calls = []

                def post(*args, _calls=calls, **kwargs):
                    _calls.append(1)
                    return fake_response()

                first, _ = self.send(execution, post)
                self.assertEqual(first["status"], "persisted")
                changed, _ = self.send(
                    execution, post, **{field: "2020-01-02T00:00:00.000Z"}
                )
                self.assertEqual(
                    (changed["ok"], changed["error"]), (False, "record_unverifiable")
                )
                self.assertEqual(len(calls), 1, "a changed payload is never posted")

    def test_idempotency_conflict_on_different_input(self):
        self.send(self.execution, lambda *a, **k: fake_response())
        run = SimpleNamespace(job_id=JOB, execution_id=self.execution)
        payload = payload_for(self.execution)
        _, validator, records = tools._modules()
        result = tools._send(
            run, payload, b"{}", "f" * 64, payload["items"], records, validator
        )
        self.assertEqual(result["error"], "idempotency_conflict")

    def test_tampered_record_is_refused_not_resent(self):
        calls = []
        self.send(self.execution, lambda *a, **k: (calls.append(1), fake_response())[1])
        record = tools.OUTBOX_DIR / f"{JOB}%3A{JOB}-{self.execution}.json"
        data = json.loads(record.read_bytes())
        data["attempts"] = 0
        data["status"] = "pending"
        data["receipt"] = None
        data["payload_b64"] = base64.b64encode(b'{"evil":1}').decode()
        # the record file is replaced behind the plugin's back, with a hard link left behind
        os.link(record, self.base / "alias")
        result, _ = self.send(
            self.execution, lambda *a, **k: self.fail("must not post")
        )
        self.assertEqual(
            result["error"], "record_unavailable"
        )  # nlink != 1: unsafe_record

    def test_redrive_resends_an_earlier_unconfirmed_record_once(self):
        old_execution = "e2eold0001"
        old_calls = []

        def failing(*args, **kwargs):
            old_calls.append(1)
            raise wt.TransportFailure("timeout", retryable=True)

        with mock.patch("time.sleep"):
            self.send(old_execution, failing)
        posts = []

        def good(*args, **kwargs):
            posts.append(args[1])
            return fake_response()

        run = SimpleNamespace(job_id=JOB, execution_id=self.execution)
        _, validator, records = tools._modules()
        counts = {"attempted": 0, "persisted": 0, "still_uncertain": 0}
        with (
            mock.patch.object(wt, "post", good),
            mock.patch.object(tools, "_redrive_payload_ok", lambda *a: True),
        ):
            tools._redrive(
                run, f"{JOB}:{JOB}-{self.execution}", records, validator, counts
            )
        self.assertEqual(counts, {"attempted": 1, "persisted": 1, "still_uncertain": 0})
        self.assertEqual(len(posts), 1)
        record = json.loads(
            (tools.OUTBOX_DIR / f"{JOB}%3A{JOB}-{old_execution}.json").read_bytes()
        )
        self.assertEqual(record["status"], "persisted")
        self.assertEqual(record["attempts"], 4)

    def test_redrive_skips_a_record_another_process_is_working_on(self):
        old_execution = "e2eold0002"
        with mock.patch("time.sleep"):
            self.send(
                old_execution,
                mock.Mock(side_effect=wt.TransportFailure("timeout", retryable=True)),
            )
        key = f"{JOB}:{JOB}-{old_execution}"  # the logical key _send used for its lock
        holder = subprocess.Popen(
            [sys.executable, "-B", PEER, "hold", str(tools.OUTBOX_DIR), key],
            stdout=subprocess.PIPE,
            text=True,
            cwd=str(ROOT),
        )
        try:
            self.assertEqual(holder.stdout.readline().strip(), "READY")
            run = SimpleNamespace(job_id=JOB, execution_id=self.execution)
            _, validator, records = tools._modules()
            counts = {"attempted": 0, "persisted": 0, "still_uncertain": 0}
            post = mock.Mock(
                side_effect=AssertionError("busy record must not be posted")
            )
            with (
                mock.patch.object(wt, "post", post),
                mock.patch.object(tools, "_redrive_payload_ok", lambda *a: True),
            ):
                tools._redrive(run, "other-key", records, validator, counts)
            self.assertEqual(counts["attempted"], 0)
        finally:
            holder.kill()
            holder.wait(10)
            holder.stdout.close()


class OperatorInputs(ToolsBase):
    def test_home_matches_hermes_constants_rules(self):
        env = {"LOCALAPPDATA": r"C:\Users\x\AppData\Local"}
        self.assertEqual(
            str(home.hermes_home(env, "win32")), r"C:\Users\x\AppData\Local\hermes"
        )
        self.assertEqual(
            str(home.hermes_home({**env, "HERMES_DATA_DIR_SUFFIX": "-dev"}, "win32")),
            r"C:\Users\x\AppData\Local\hermes-dev",
        )
        self.assertEqual(
            str(home.hermes_home({"HERMES_HOME": r"D:\h"}, "win32")), r"D:\h"
        )
        self.assertEqual(
            home.hermes_home({}, "linux", lambda: Path("/home/u")),
            Path("/home/u/.hermes"),
        )

    def test_plugin_home_is_not_the_posix_dotdir_on_windows(self):
        original = Path(__file__).resolve().parents[2] / "hermes-plugin" / "tools.py"
        self.assertIn('Path.home() / ".hermes"', original.read_text(encoding="utf-8"))
        self.assertEqual(
            home.hermes_home(),
            Path(os.environ["LOCALAPPDATA"]) / "hermes"
            if "HERMES_HOME" not in os.environ
            else Path(os.environ["HERMES_HOME"]),
        )

    def test_policy_and_secret_files(self):
        policy = tools.ADDRESS_POLICY_FILE
        policy.parent.mkdir(parents=True)
        policy.write_bytes(
            "\ufeff192.0.2.0/24\r\n".encode("utf-8")
        )  # Notepad-style BOM and CRLF
        with mock.patch.dict(os.environ):
            os.environ.pop("RESEARCH_WEBHOOK_ALLOWED_CIDRS")
            os.environ.pop("RESEARCH_WEBHOOK_SECRET")
            self.assertEqual(tools._load_address_policy(), "192.0.2.0/24")
            tools.SECRET_FILE.parent.mkdir(parents=True)
            tools.SECRET_FILE.write_bytes(b"\xef\xbb\xbfs3cret\r\n")
            self.assertEqual(tools._load_secret(), "s3cret")
            # other accounts may not be able to change the policy
            subprocess.run(
                ["icacls", str(policy), "/grant", "*S-1-5-32-545:(M)"],
                capture_output=True,
                check=True,
            )
            self.assertEqual(tools._load_address_policy(), "")
            # a link is never followed
            policy.unlink()
            target = self.base / "real-policy"
            target.write_text("192.0.2.0/24", encoding="utf-8")
            try:
                os.symlink(target, policy)
            except OSError:
                self.skipTest("no symlink privilege")
            self.assertEqual(tools._load_address_policy(), "")


if __name__ == "__main__":
    unittest.main()
