"""The renewal of the two Qdrant tokens of the LLM Wiki."""

from __future__ import annotations

import base64
import hashlib
import hmac
import importlib.util
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROVISION = ROOT / "infra/04-data/qdrant/provision"
_SPEC = importlib.util.spec_from_file_location(
    "wiki_tokens", PROVISION / "wiki_tokens.py"
)
tokens = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(tokens)
POLICY = json.loads(
    (
        ROOT
        / "infra/09-platform-ops/project-registration/wiki-consumer/access-policy.json"
    ).read_text("utf-8")
)
KEY = "synthetic-management-key-of-the-test-0123"
NOW = 1_800_000_000


def _raw(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def claims(token, key=KEY):
    head, body, signature = token.split(".")
    made = hmac.new(key.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
    assert hmac.compare_digest(made, _raw(signature))
    assert json.loads(_raw(head)) == {"alg": "HS256", "typ": "JWT"}
    return json.loads(_raw(body))


class RenewalTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = Path(folder.name)
        self.home, self.metric = base / "wiki", base / "metric.prom"
        self.key = base / "management_key"
        self.key.write_text(KEY + "\n")
        for name in ("qdrant-reader", "qdrant-collector"):
            (self.home / name).mkdir(parents=True, mode=0o750)

    def renew(self, now=NOW):
        return tokens.renew(self.key, self.home, self.metric, now)

    def read(self, name):
        return (self.home / name / "key").read_text()

    def test_each_token_opens_one_name_for_two_hours(self):
        self.renew()
        for folder, name, access in (
            ("qdrant-reader", "hy-home-llm-wiki", "r"),
            ("qdrant-collector", "hy-home-llm-wiki-g0001", "rw"),
        ):
            self.assertEqual(
                {
                    "exp": NOW + 7200,
                    "access": [{"collection": name, "access": access}],
                },
                claims(self.read(folder)),
            )

    def test_the_contract_allows_the_lifetime_and_the_names(self):
        stores = {
            p["id"]: p["stores"]["qdrant"]
            for p in POLICY["principals"]
            if p.get("stores", {}).get("qdrant")
        }
        self.assertEqual({"wiki-api", "wiki-worker"}, set(stores))
        planned = {
            ("qdrant-reader", "alias", "r"): stores["wiki-api"],
            ("qdrant-collector", "collection", "rw"): stores["wiki-worker"],
        }
        self.assertEqual(set(tokens.TOKENS), set(planned))
        for (_, name, access), store in planned.items():
            self.assertEqual((name, access), (store["name"], store["access"]))
            self.assertLessEqual(tokens.LIFETIME, store["max_ttl_hours"] * 3600)

    def test_the_file_is_replaced_whole_with_its_group_and_mode(self):
        self.renew()
        path = self.home / "qdrant-reader" / "key"
        before, old = path.stat().st_ino, path.read_text()
        with path.open() as held:
            self.renew(NOW + 1800)
            self.assertEqual(old, held.read(), "a reader saw a half-written file")
        self.assertNotEqual(before, path.stat().st_ino)
        self.assertEqual(0o640, path.stat().st_mode & 0o777)
        self.assertEqual(path.parent.stat().st_gid, path.stat().st_gid)
        self.assertEqual(["key"], os.listdir(path.parent))
        # One word without a line break, as the Wiki wants it.
        self.assertRegex(path.read_text(), r"\A[!-~]+\Z")

    def test_the_metric_tells_the_expiry_and_no_token(self):
        self.renew()
        text = self.metric.read_text()
        for name in ("qdrant-reader", "qdrant-collector"):
            self.assertIn(
                "hyhome_wiki_qdrant_token_expiry_timestamp_seconds"
                f'{{token="{name}"}} {NOW + 7200}\n',
                text,
            )
            self.assertNotIn(self.read(name), text)
        self.assertEqual(0o644, self.metric.stat().st_mode & 0o777)

    def test_a_missing_folder_or_a_link_changes_nothing(self):
        self.renew()
        old = self.read("qdrant-reader"), self.metric.read_text()
        folder = self.home / "qdrant-collector"
        (folder / "key").unlink()
        folder.rmdir()
        with self.assertRaises(OSError):
            self.renew(NOW + 60)
        folder.symlink_to(self.home / "qdrant-reader")
        with self.assertRaises(OSError):
            self.renew(NOW + 60)
        self.assertEqual(old, (self.read("qdrant-reader"), self.metric.read_text()))

    def test_a_short_key_is_refused_and_not_told(self):
        self.key.write_text("short-synthetic-value")
        with self.assertLogs("wiki_tokens", "ERROR") as seen:
            code = tokens.main([str(self.key), str(self.home), str(self.metric)])
        self.assertEqual(1, code)
        self.assertIn("management key", "".join(seen.output))
        self.assertNotIn("short-synthetic-value", "".join(seen.output))
        self.assertFalse(self.metric.exists())

    def test_a_name_of_another_project_is_refused(self):
        spec = json.loads(tokens.SPEC.read_text("utf-8"))
        other = self.home / "spec.json"
        other.write_text(json.dumps({**spec, "collection": "vault-notes"}))
        self.addCleanup(setattr, tokens, "SPEC", tokens.SPEC)
        tokens.SPEC = other
        with self.assertRaisesRegex(ValueError, "not a name of the Wiki"):
            self.renew()
        self.assertFalse((self.home / "qdrant-reader" / "key").exists())

    def test_the_timer_leaves_room_for_two_missed_runs(self):
        timer = (PROVISION / "hyhome-wiki-tokens.timer").read_text("utf-8")
        self.assertIn("\nOnCalendar=*:10/30\n", timer)
        self.assertIn("\nOnBootSec=20s\n", timer)
        self.assertIn("\nAccuracySec=1s\n", timer)
        self.assertGreaterEqual(tokens.LIFETIME, 4 * 1800)

    def test_the_service_runs_as_the_user_and_writes_two_places(self):
        unit = (PROVISION / "hyhome-wiki-tokens.service").read_text("utf-8")
        self.assertIn("\nUser=hyunyoun\n", unit)
        [paths] = re.findall(r"^ReadWritePaths=(.*)$", unit, re.MULTILINE)
        self.assertEqual(2, len(paths.split()))
        [command] = re.findall(r"^ExecStart=(.*)$", unit, re.MULTILINE)
        self.assertTrue(command.startswith("/usr/bin/python3 -I "), command)
        for path in paths.split():
            self.assertIn(path, command)


if __name__ == "__main__":
    unittest.main()
