"""Behavior of the n8n workflow backup, with a fake Docker and a local remote."""

from __future__ import annotations

import json
import os
import pathlib
import random
import shutil
import string
import subprocess
import sys
import tempfile
import time
import unittest

from scripts.lib.gate import ci_gate_contract as contract

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "infra/07-workflow/n8n/backup/workflow_backup.py"
UNITS = ROOT / "infra/07-workflow/n8n/backup/systemd"

FAKE_DOCKER = """#!{python}
import io, json, os, sys, tarfile, time
argv = sys.argv[1:]
source = os.environ["FAKE_EXPORT"]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(argv) + "\\n")
if "rm" in argv and "sh" not in argv and os.environ.get("FAKE_STOP_ON_REMOVE"):
    os.kill(os.getppid(), 15)
    time.sleep(0.5)
if "export:workflow" in argv:
    time.sleep(float(os.environ.get("FAKE_EXPORT_SLEEP", "0")))
    sys.exit(int(os.environ.get("FAKE_EXPORT_RC", "0")))
if "tar" in argv:
    out = tarfile.open(fileobj=sys.stdout.buffer, mode=os.environ.get("FAKE_TAR_MODE", "w|"))
    for name in sorted(os.listdir(source)):
        out.add(os.path.join(source, name), arcname="./" + name)
    out.close()
"""
FAKE_GITLEAKS = """#!{python}
import pathlib, sys
text = "".join(p.read_text() for p in pathlib.Path(sys.argv[2]).rglob("*") if p.is_file())
sys.exit(1 if "LEAKED-VALUE" in text else 0)
"""


def workflow(identity: str, name: str, **extra: object) -> dict[str, object]:
    return {
        "id": identity,
        "name": name,
        "active": True,
        "nodes": [
            {
                "name": "Code",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [0, 0],
                "parameters": {"jsCode": "return [];"},
            }
        ],
        "connections": {},
        "settings": {"executionOrder": "v1"},
        "tags": [{"id": "t1", "name": "ops", "createdAt": "2026-01-01"}],
        "updatedAt": "2026-12-23T00:00:00Z",
        "versionId": "v1",
        "staticData": {"last": "personal"},
        "pinData": {"Code": [{"json": {"mail": "person@example.invalid"}}]},
        "shared": [{"project": {"name": "Owner <person@example.invalid>"}}],
        **extra,
    }


class _Fixture(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.export = self.dir / "export"
        self.export.mkdir()
        self.sources = self.dir / "sources"
        self.remote = self.dir / "remote.git"
        self.state = self.dir / "state"
        self.metrics = self.dir / "metrics"
        self.metrics.mkdir()
        self.log = self.dir / "docker.log"
        for name, body in (("docker", FAKE_DOCKER), ("gitleaks", FAKE_GITLEAKS)):
            path = self.dir / name
            path.write_text(body.replace("{python}", sys.executable), encoding="utf-8")
            path.chmod(0o755)
        seed = self.dir / "seed"
        self.git("init", "-q", "-b", "main", str(seed), cwd=self.dir)
        (seed / "README.md").write_text("human\n", encoding="utf-8")
        self.git("add", ".", cwd=seed)
        self.git("commit", "-qm", "seed", cwd=seed)
        self.git("clone", "-q", "--bare", str(seed), str(self.remote), cwd=self.dir)
        self.source_repo(workflow("w1", "One"))

    def git(self, *args: str, cwd: pathlib.Path) -> str:
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True,
        ).stdout

    def source_repo(self, *flows: dict[str, object]) -> None:
        if self.sources.exists():
            shutil.rmtree(self.sources)
        folder = self.sources / "infra/07-workflow/n8n/workloads/x"
        folder.mkdir(parents=True)
        for flow in flows:
            path = folder / f"{flow['name']}.json"
            path.write_text(json.dumps(flow), encoding="utf-8")
        (folder / "binding.json").write_text('{"nodes": 1}', encoding="utf-8")
        self.git("init", "-q", "-b", "main", cwd=self.sources)
        self.git("add", ".", cwd=self.sources)
        self.git("commit", "-qm", "sources", cwd=self.sources)

    def put(self, *flows: dict[str, object]) -> None:
        for old in self.export.iterdir():
            old.unlink()
        for flow in flows:
            path = self.export / f"{flow['id']}.json"
            path.write_text(json.dumps(flow), encoding="utf-8")

    def environment(self, **env: str) -> dict[str, str]:
        return {
            "PATH": os.environ["PATH"],
            "HOME": str(self.dir),
            "N8N_BACKUP_DOCKER": str(self.dir / "docker"),
            "N8N_BACKUP_GITLEAKS": str(self.dir / "gitleaks"),
            "N8N_BACKUP_REMOTE": str(self.remote),
            "N8N_BACKUP_STATE_DIR": str(self.state),
            "N8N_BACKUP_METRICS_DIR": str(self.metrics),
            "N8N_BACKUP_SOURCE_REPO": str(self.sources),
            "N8N_BACKUP_SOURCE_REF": "main",
            "FAKE_EXPORT": str(self.export),
            "FAKE_LOG": str(self.log),
            **env,
        }

    def run_backup(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
            env=self.environment(**env),
        )

    def remote_files(self) -> list[str]:
        return self.git("ls-tree", "-r", "--name-only", "main", cwd=self.remote).split()

    def commits(self) -> int:
        return int(self.git("rev-list", "--count", "main", cwd=self.remote))

    def metric(self, name: str) -> float:
        text = (self.metrics / "hyhome_n8n_workflow_backup.prom").read_text()
        rows = dict(
            line.rsplit(" ", 1) for line in text.splitlines() if line[:1] != "#"
        )
        return float(rows["hyhome_n8n_workflow_backup_" + name])

    def assert_refused(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual(1, self.commits(), "nothing may be published")
        self.assertEqual(0, self.metric("last_run_success"))


class WorkflowBackupTests(_Fixture):
    def test_only_the_definition_is_stored_and_other_files_stay(self) -> None:
        self.put(workflow("w1", "One"))
        result = self.run_backup()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(["README.md", "live/w1.json"], self.remote_files())
        text = self.git("show", "main:live/w1.json", cwd=self.remote)
        stored = json.loads(text)
        self.assertEqual("One", stored["name"])
        self.assertEqual([{"id": "t1", "name": "ops"}], stored["tags"])
        self.assertNotIn("example.invalid", text)
        for key in ("staticData", "pinData", "shared", "updatedAt", "versionId"):
            self.assertNotIn(key, stored)
        self.assertEqual(1, self.metric("last_run_success"))
        self.assertEqual(1, self.metric("workflows"))

    def test_a_sheet_id_is_not_published_and_is_no_difference(self) -> None:
        source = {"__rl": True, "mode": "id", "value": "SET_AT_IMPORT"}

        def sheet(document: object, tab: object = None) -> dict[str, object]:
            flow = workflow("w1", "One")
            poll = {
                "name": "Poll",
                "type": "n8n-nodes-base.googleSheetsTrigger",
                "typeVersion": 1,
                "position": [0, 0],
                "parameters": {
                    "documentId": document,
                    "sheetName": tab or source,
                },
            }
            flow["nodes"].append(poll)
            return flow

        self.source_repo(sheet(source))
        for live in (
            {**source, "value": "PrivateSheetIdentity", "cachedResultName": "Mine"},
            "PrivateSheetIdentity",
            "=PrivateSheetIdentity",
            "={{ 'PrivateSheetIdentity" + "x" * 24 + "' }}",
        ):
            with self.subTest(live=live):
                link = "https://example.invalid/PrivateSheetIdentity"
                tab = {"__rl": True, "mode": "list", "value": 123}
                self.put(sheet(live, {**tab, "cachedResultUrl": link}))
                result = self.run_backup()
                self.assertEqual(0, result.returncode, result.stderr)
                text = self.git("show", "main:live/w1.json", cwd=self.remote)
                self.assertNotIn("PrivateSheetIdentity", text)
                self.assertNotIn("Mine", text)
                self.assertEqual(0, self.metric("drifted_workflows"))
        reader = sheet({**source, "value": "={{ $json.document_id }}"})
        reader["nodes"][-1]["type"] = "n8n-nodes-base.googleSheets"
        link = "https://example.invalid/PrivateSheetIdentity"
        reader["nodes"][-1]["parameters"]["sheetName"] = {"mode": "url", "value": link}
        self.put(reader)
        self.run_backup()
        text = self.git("show", "main:live/w1.json", cwd=self.remote)
        self.assertNotIn("PrivateSheetIdentity", text)
        self.put(sheet({**source, "value": "={{ $json.document_id }}"}))
        self.run_backup()
        self.assertEqual(1, self.metric("drifted_workflows"), "an expression is code")

    def test_an_unchanged_export_makes_no_commit(self) -> None:
        self.put(workflow("w1", "One"))
        self.run_backup()
        self.put(workflow("w1", "One", updatedAt="later", versionId="v2"))
        result = self.run_backup()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(2, self.commits())
        self.assertEqual(1, self.metric("last_run_success"))

    def test_a_removed_workflow_is_removed_but_a_mass_removal_is_refused(self) -> None:
        flows = [workflow(f"w{n}", f"Flow {n}") for n in range(6)]
        self.put(*flows)
        self.run_backup()
        self.put(*flows[:5])
        self.assertEqual(0, self.run_backup().returncode)
        self.assertNotIn("live/w5.json", self.remote_files())
        self.put(*flows[:1])
        result = self.run_backup()
        self.assertEqual(1, result.returncode)
        self.assertIn("live/w4.json", self.remote_files())
        self.assertEqual(0, self.run_backup("--allow-removals").returncode)
        self.assertEqual(["README.md", "live/w0.json"], self.remote_files())

    def test_a_secret_stops_the_backup_before_anything_is_published(self) -> None:
        node = workflow("w1", "One")["nodes"][0]
        literal = {
            "scanner": {"jsCode": "const a = 'LEAKED-VALUE'"},
            "named field": {"options": {"apiKey": "abc123"}},
            "header row": {
                "headers": [{"name": "Authorization", "value": "Basic abc123"}]
            },
            "name in the middle": {
                "headers": [{"name": "X-Api-Key-Id", "value": "abc123"}]
            },
            "short name": {"smtpPass": "abc123"},
            "short name in an address": {"url": "https://host.invalid/?pass=abc123"},
            "literal argument": {"token": "=Basic {{ btoa('user:abc123') }}"},
            "literal in an address expression": {
                "url": "=https://host.invalid/?token={{ 'abc123' }}"
            },
            "literal in a JSON expression": {
                "jsonBody": '={"client_secret": "{{ \'abc123\' }}"}'
            },
            "pwd": {"pwd": "abc123"},
            "dollar value": {"url": "https://host.invalid/?token=$abc123"},
            "dollar password": {"url": "https://user:$abc123@host.invalid/"},
            "mail address as user": {"url": "https://a@b.invalid:abc123@host/"},
            "bracketed key": {"url": "https://host.invalid/?auth%5Btoken%5D=abc123"},
            "padded value beside an expression": {"token": "=YWJjMTIz= {{ $json.x }}"},
            "query inside an expression": {
                "url": "={{ 'https://host.invalid/?token=abc123&id=' + $json.id }}"
            },
            "password inside an expression": {
                "url": "={{ 'https://user:abc123@host.invalid/' }}"
            },
            "address after an expression": {"url": "={{ $json.base }}/x?token=abc123"},
            "address in code": {
                "jsCode": "const u = 'postgres://user:abc123@host';\nreturn u;"
            },
            "cookie": {"headers": [{"name": "Cookie", "value": "sid=abc123"}]},
            "expression around a value": {"token": "=Bearer abc123"},
            "value inside an expression": {"token": "={{ 'abc123' }}"},
            "JSON text": {"jsonBody": '{"client_secret": "abc123"}'},
            "templated JSON text": {
                "jsonBody": '={"id": {{ $json.id }}, "client_secret": "abc123"}'
            },
            "address user": {"url": "https://user:abc123@host.invalid/"},
            "address query": {"url": "=https://host.invalid/?a=1&token=abc123"},
        }
        for label, parameters in literal.items():
            with self.subTest(label=label):
                self.put(
                    workflow("w1", "One", nodes=[{**node, "parameters": parameters}])
                )
                result = self.run_backup()
                self.assert_refused(result)
                self.assertNotIn("abc123", result.stdout + result.stderr)

    def test_repeated_open_expressions_are_checked_in_bounded_time(self) -> None:
        node = workflow("w1", "One")["nodes"][0]
        for text in ('{"a": "' + "{{ }}" * 20000, '{"a": "' + "{{" * 20000):
            with self.subTest(text=text[:12]):
                body = {**node, "parameters": {"jsonBody": text}}
                self.put(workflow("w1", "One", nodes=[body]))
                # run_backup() gives up after 60 seconds.
                self.assertEqual(0, self.run_backup().returncode)

    def test_an_expression_is_not_a_literal_secret(self) -> None:
        node = workflow("w1", "One")["nodes"][0]
        parameters = {
            "headers": [
                {"name": "X-Token", "value": "={{ $json.token }}"},
                {
                    "name": "Authorization",
                    "value": "=Bearer {{ $('Set').item.json.t }}",
                },
                {"name": "X-Key-Token", "value": "={{ $json['token'] }}"},
            ],
            "cookie": "=sid={{ $json.sid }}; lang={{ $json.lang }}",
            "tight": "https://u:{{$json.p}}@host.invalid/?token={{$json.t}}",
            "grant": "https://host.invalid/?token_type=bearer",
            "jsCode": "return `https://${u}:${p}@host/?token=${t}`;",
            "authentication": "genericCredentialType",
            "nodeCredentialType": "telegramApi",
            "url": "=https://host.invalid/?token={{ $json.token }}",
            "jsonBody": '={"token": "{{ $json.token }}", "n": {{ $json.n }}}',
        }
        self.put(workflow("w1", "One", nodes=[{**node, "parameters": parameters}]))
        self.assertEqual(0, self.run_backup().returncode)

    def test_a_broken_export_or_scanner_publishes_nothing(self) -> None:
        self.put(workflow("w1", "One"))
        with self.subTest("export fails"):
            self.assert_refused(self.run_backup(FAKE_EXPORT_RC="3"))
        with self.subTest("scanner missing"):
            self.assert_refused(self.run_backup(N8N_BACKUP_GITLEAKS="/nonexistent"))
        with self.subTest("scanner error"):
            broken = self.dir / "broken-gitleaks"
            broken.write_text("#!/bin/sh\nexit 2\n", encoding="utf-8")
            broken.chmod(0o755)
            self.assert_refused(self.run_backup(N8N_BACKUP_GITLEAKS=str(broken)))
        with self.subTest("empty"):
            self.put()
            self.assert_refused(self.run_backup())
        with self.subTest("cut off"):
            (self.export / "w1.json").write_text('{"id": "w1", "na', encoding="utf-8")
            self.assert_refused(self.run_backup())
        with self.subTest("identity differs from the file"):
            self.put()
            (self.export / "w9.json").write_text(
                json.dumps(workflow("w1", "One")), encoding="utf-8"
            )
            self.assert_refused(self.run_backup())

    def test_the_scanner_ignores_allow_comments_and_foreign_settings(self) -> None:
        self.put(workflow("w1", "One"))
        record = self.dir / "gitleaks.log"
        fake = self.dir / "gitleaks"
        fake.write_text(
            f"#!{sys.executable}\nimport json, os, sys\n"
            f"open({str(record)!r}, 'w').write(json.dumps([sys.argv[1:], "
            "sorted(k for k in os.environ if k.startswith('GITLEAKS'))]))\n",
            encoding="utf-8",
        )
        self.assertEqual(0, self.run_backup(GITLEAKS_CONFIG="/x.toml").returncode)
        arguments, inherited = json.loads(record.read_text())
        self.assertIn("--ignore-gitleaks-allow", arguments)
        self.assertEqual([], inherited)

    def test_an_unexpected_shape_is_a_failed_run_and_not_a_crash(self) -> None:
        for label, change in {
            "node is not a mapping": {"nodes": ["x"]},
            "node without a name": {"nodes": [{"type": "x"}]},
            "name is not text": {"name": 5},
            "tags are not mappings": {"tags": ["x"]},
        }.items():
            with self.subTest(label=label):
                self.put({**workflow("w1", "One"), **change})
                result = self.run_backup()
                self.assert_refused(result)
                self.assertNotIn("Traceback", result.stderr)

    def test_an_oversized_or_compressed_copy_is_refused(self) -> None:
        self.put(workflow("w1", "One"))
        with self.subTest("size"):
            self.assert_refused(self.run_backup(N8N_BACKUP_MAX_EXPORT_BYTES="100"))
        with self.subTest("compression"):
            self.assert_refused(self.run_backup(FAKE_TAR_MODE="w|gz"))

    def test_the_container_folder_is_removed_also_after_a_failure(self) -> None:
        self.put(workflow("w1", "One"))
        for env in ({}, {"FAKE_EXPORT_RC": "3"}):
            self.log.unlink(missing_ok=True)
            self.run_backup(**env)
            calls = [json.loads(line) for line in self.log.read_text().splitlines()]
            folder = next(
                part.removeprefix("--output=").rstrip("/")
                for call in calls
                for part in call
                if part.startswith("--output=")
            )
            self.assertRegex(folder, r"^/tmp/hyhome-n8n-export-[0-9a-f]{16}$")
            self.assertIn("rm", calls[-1])
            self.assertEqual(folder, calls[-1][-1])

    def test_a_stop_signal_still_removes_the_container_folder(self) -> None:
        self.put(workflow("w1", "One"))
        process = subprocess.Popen(
            [sys.executable, "-I", str(SCRIPT)],
            env=self.environment(FAKE_EXPORT_SLEEP="30"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        limit = time.monotonic() + 30
        while "export:workflow" not in (
            self.log.read_text() if self.log.exists() else ""
        ):
            self.assertLess(time.monotonic(), limit)
            time.sleep(0.05)
        process.terminate()
        _, errors = process.communicate(timeout=30)
        self.assertEqual(1, process.returncode, errors)
        self.assertIn("rm", json.loads(self.log.read_text().splitlines()[-1]))
        self.assertEqual(0, self.metric("last_run_success"))

    def test_a_failed_run_keeps_the_last_counts(self) -> None:
        self.put(workflow("w1", "One", active=True), workflow("w2", "Two"))
        self.run_backup()
        before = self.metric("last_success_timestamp_seconds")
        self.assertEqual(1, self.run_backup(FAKE_EXPORT_RC="3").returncode)
        self.assertEqual(1, self.metric("untracked_workflows"))
        self.assertEqual(before, self.metric("last_success_timestamp_seconds"))

    def test_nothing_is_published_when_the_sources_cannot_be_read(self) -> None:
        self.put(workflow("w1", "One"))
        self.assert_refused(self.run_backup(N8N_BACKUP_SOURCE_REF="missing"))

    def test_an_ignore_file_or_a_link_in_the_remote_does_not_hide_a_change(
        self,
    ) -> None:
        other = self.dir / "other"
        self.git("clone", "-q", str(self.remote), str(other), cwd=self.dir)
        (other / ".gitignore").write_text("*.json\n", encoding="utf-8")
        (other / "live").symlink_to(self.dir)
        self.git("add", ".", cwd=other)
        self.git("commit", "-qm", "hostile", cwd=other)
        self.git("push", "-q", "origin", "HEAD:main", cwd=other)
        self.put(workflow("w1", "One"))
        result = self.run_backup()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("live/w1.json", self.remote_files())
        self.assertFalse((self.dir / "w1.json").exists())

    def test_a_broken_clone_is_replaced(self) -> None:
        self.put(workflow("w1", "One"))
        self.run_backup()
        (self.state / "repository/.git/index.lock").touch()
        self.put(workflow("w1", "One", active=False))
        self.assertEqual(0, self.run_backup().returncode)
        self.assertEqual(3, self.commits())

    def test_an_unreachable_remote_keeps_the_local_history(self) -> None:
        self.put(workflow("w1", "One"))
        self.run_backup()
        missing = str(self.dir / "missing.git")
        self.assertEqual(1, self.run_backup(N8N_BACKUP_REMOTE=missing).returncode)
        self.assertTrue((self.state / "repository/live/w1.json").is_file())

    def test_a_folder_without_a_repository_does_not_reach_the_parent(self) -> None:
        self.state.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", "-b", "main", cwd=self.state)
        self.git("remote", "add", "origin", "keep-me", cwd=self.state)
        (self.state / "repository").mkdir()
        self.put(workflow("w1", "One"))
        self.assertEqual(0, self.run_backup().returncode)
        config = (self.state / ".git/config").read_text()
        self.assertIn("keep-me", config)

    def test_a_stop_while_cleaning_up_ends_the_run(self) -> None:
        self.put(workflow("w1", "One"))
        before = self.commits()
        self.assertEqual(1, self.run_backup(FAKE_STOP_ON_REMOVE="1").returncode)
        self.assertEqual(before, self.commits())
        self.assertEqual(0, self.metric("last_run_success"))

    def test_scratch_folders_of_a_killed_run_are_removed(self) -> None:
        left = self.state / "scan-left"
        left.mkdir(parents=True)
        self.put(workflow("w1", "One"))
        self.assertEqual(0, self.run_backup().returncode)
        self.assertFalse(left.exists())

    def test_a_commit_by_somebody_else_is_kept(self) -> None:
        self.put(workflow("w1", "One"))
        self.run_backup()
        other = self.dir / "other"
        self.git("clone", "-q", str(self.remote), str(other), cwd=self.dir)
        (other / "note.md").write_text("mine\n", encoding="utf-8")
        self.git("add", ".", cwd=other)
        self.git("commit", "-qm", "note", cwd=other)
        self.git("push", "-q", "origin", "HEAD:main", cwd=other)
        self.put(workflow("w1", "One", active=False))
        self.assertEqual(0, self.run_backup().returncode)
        self.assertIn("note.md", self.remote_files())
        self.assertEqual(4, self.commits())

    def test_drift_counts_changed_code_and_ignores_n8n_defaults(self) -> None:
        source = workflow("w1", "One")
        source["nodes"][0]["parameters"]["mode"] = "runOnceForAllItems"
        self.source_repo(source, workflow("w3", "Not Imported"))
        self.put(workflow("w1", "One"), workflow("w2", "Two"))
        result = self.run_backup()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(0, self.metric("drifted_workflows"))
        self.assertEqual(1, self.metric("untracked_workflows"))
        changed = workflow("w1", "One")
        changed["nodes"][0]["parameters"]["jsCode"] = "return [1];"
        self.put(changed, workflow("w2", "Two"))
        result = self.run_backup()
        self.assertEqual(1, self.metric("drifted_workflows"))
        self.assertIn("'One': 'Code'", result.stdout)

    def test_a_binding_the_source_leaves_open_is_not_drift(self) -> None:
        node = {
            **workflow("w1", "One")["nodes"][0],
            "credentials": {"smtp": {"id": "1", "name": "mail"}},
        }
        self.put(workflow("w1", "One", nodes=[node]))
        self.assertEqual(0, self.run_backup().returncode)
        self.assertEqual(0, self.metric("drifted_workflows"))

    def test_a_dropped_setting_is_drift_unless_it_is_the_default(self) -> None:
        for key, value, expected in (
            ("authentication", "none", 0),
            ("authentication", "headerAuth", 1),
            ("authentication", False, 1),
            ("errorType", "errorMessage", 0),
            ("outputPropertyName", "data", 0),
            ("action", "hash", 0),
            ("type", "SHA256", 0),
            ("encoding", "hex", 0),
            ("batchSize", 1, 0),
            ("batchSize", 5, 1),
        ):
            with self.subTest(key=key, value=value):
                source = workflow("w1", "One")
                source["nodes"][0]["parameters"][key] = value
                self.source_repo(source)
                self.put(workflow("w1", "One"))
                self.assertEqual(0, self.run_backup().returncode)
                self.assertEqual(expected, self.metric("drifted_workflows"))

    def test_drift_sees_added_disabled_and_rebound_nodes(self) -> None:
        source = workflow("w1", "One")
        source["nodes"][0]["credentials"] = {"smtp": {"id": "PLACEHOLDER"}}
        self.source_repo(source)
        bound = {"credentials": {"smtp": {"id": "1", "name": "mail"}}}
        for label, change in {
            "added option": {"parameters": {"jsCode": "return [];", "extra": "x"}},
            "disabled": {"disabled": True},
            "error handling": {"onError": "continueRegularOutput"},
            "credential type": {"credentials": {"httpBasicAuth": {"id": "1"}}},
        }.items():
            with self.subTest(label=label):
                node = {**source["nodes"][0], **bound, **change}
                self.put(workflow("w1", "Renamed in the editor", nodes=[node]))
                self.assertEqual(0, self.run_backup().returncode)
                self.assertEqual(1, self.metric("drifted_workflows"))
                self.assertEqual(0, self.metric("untracked_workflows"))

    def test_a_change_to_the_script_a_unit_or_this_test_selects_this_module(
        self,
    ) -> None:
        public = contract.parse_public_gate_contract(
            contract.load_contract_document(ROOT)
        )
        for path in (
            "infra/07-workflow/n8n/backup/workflow_backup.py",
            "infra/07-workflow/n8n/backup/systemd/hyhome-n8n-workflow-backup.timer",
            "tests/validation/test_n8n_workflow_backup.py",
        ):
            with self.subTest(path=path):
                suites = contract.select_public_suites(public, "changed", (path,))
                self.assertIn(
                    "leaf.n8n-workflow-regressions",
                    contract.public_root_gate_ids(
                        public, suites, changed_paths=(path,)
                    ),
                )

    def test_units_run_the_script_as_the_owner_and_only_on_the_timer(self) -> None:
        service = (UNITS / "hyhome-n8n-workflow-backup.service").read_text()
        timer = (UNITS / "hyhome-n8n-workflow-backup.timer").read_text()
        self.assertIn("User=hyunyoun", service)
        self.assertIn("infra/07-workflow/n8n/backup/workflow_backup.py", service)
        self.assertNotIn("[Install]", service.splitlines())
        self.assertIn("WantedBy=timers.target", timer)
        self.assertIn(
            "OnCalendar=*-*-* 05:45:00 Asia/Seoul",
            timer,
            "after the full backup, before the first briefings",
        )


@unittest.skipUnless(shutil.which("gitleaks"), "gitleaks is not installed")
class RealScannerTests(_Fixture):
    def test_the_real_scanner_sees_a_double_quoted_value_in_code(self) -> None:
        generator = random.Random(3)
        value = "".join(
            generator.choice(string.ascii_letters + string.digits) for _ in range(40)
        )
        node = workflow("w1", "One")["nodes"][0]
        for suffix in ("", " // gitleaks:" + "allow"):
            code = f'const apiKey = "{value}";{suffix}\nreturn [];'
            with self.subTest(suffix=suffix):
                self.put(
                    workflow(
                        "w1", "One", nodes=[{**node, "parameters": {"jsCode": code}}]
                    )
                )
                result = self.run_backup(N8N_BACKUP_GITLEAKS=shutil.which("gitleaks"))
                self.assert_refused(result)
                self.assertNotIn(value, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
