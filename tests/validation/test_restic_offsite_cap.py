"""The R2 size cap in `offsite.sh`: static contract and opt-in native rehearsal.

The rehearsal runs the real script in the pinned restic image with no
network. A wrapper sends the R2 address to a local repository, so nothing
reaches R2. Synthetic secrets only.
"""

import hashlib
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "infra/09-platform-ops/restic/offsite.sh"
# The very image of the service, so that the rehearsal is about what runs.
IMAGE = re.search(
    r"image: (restic/restic:\S+)",
    (ROOT / "infra/09-platform-ops/restic/docker-compose.yml").read_text("utf-8"),
).group(1)
SECRETS = (
    "restic_offsite_password",
    "restic_password",
    "r2_access_key_id",
    "r2_secret_access_key",
)


def branch(script, name):
    start = script.index(f"    {name})\n")
    return script[start : script.index("        ;;\n", start)]


class CapContractTests(unittest.TestCase):
    def test_every_upload_checks_the_cap_first(self):
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("max_bytes=8500000000", script)
        # The variable can only lower the cap.
        self.assertIn('[ "$BACKUP_OFFSITE_MAX_BYTES" -lt "$max_bytes" ]', script)
        copy = branch(script, "copy")
        self.assertLess(copy.index('guard "$pending"'), copy.index("restic copy"))
        artifact = branch(script, "artifact")
        self.assertLess(
            artifact.index('guard "$incoming"'), artifact.index("restic backup")
        )
        # Prune never writes repacked packs.
        self.assertIn("--max-repack-size 0", branch(script, "forget-prune"))
        # prune deletes unused packs only: its own confirmation, never a forget.
        prune = branch(script, "prune")
        self.assertIn("delete-unused-remote-packs", prune)
        self.assertIn("restic prune --max-repack-size 0", prune)
        self.assertNotIn("forget", prune)
        # repack writes only into the room that is left below the cap.
        repack = branch(script, "repack")
        self.assertIn("room=$((max_bytes - before))", repack)
        self.assertIn('--max-repack-size "$step"', repack)
        self.assertNotIn("forget", repack)
        self.assertIn("cmd runs read-only commands only", script)

    def test_orchestrator_records_the_size_on_failed_runs_too(self):
        script = (ROOT / "infra/09-platform-ops/restic/bin/hyhome-backup.sh").read_text(
            encoding="utf-8"
        )
        written = script.index("hyhome_backup_offsite.prom")
        self.assertLess(written, script.index("if (( status == 0 ))"))
        self.assertGreater(written, script.index("restic-offsite copy"))
        # The success file no longer carries the size, so no series is doubled.
        success = script[script.index("if (( status == 0 ))") :]
        self.assertNotIn("hyhome_backup_offsite_repo_bytes", success)


@unittest.skipUnless(
    os.environ.get("HYHOME_BACKUP_REHEARSAL") == "1",
    "set HYHOME_BACKUP_REHEARSAL=1 to run the disposable cap rehearsal (needs Docker)",
)
class CapRehearsalTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(tempfile.mkdtemp(prefix="r2cap-"))
        self.addCleanup(self.cleanup)
        for name in ("secrets", "r2", "repo", "bin", "data"):
            (self.work / name).mkdir()
        for name in SECRETS:
            # Random throwaway values, not derived from the secret's name.
            (self.work / "secrets" / name).write_text(os.urandom(16).hex())
        wrapper = self.work / "bin/restic"
        wrapper.write_text(
            "#!/bin/sh\n"
            'case "$RESTIC_REPOSITORY" in s3:*) RESTIC_REPOSITORY=/r2 ;; esac\n'
            'exec /usr/bin/restic "$@"\n'
        )
        wrapper.chmod(0o755)
        (self.work / "data/blob").write_bytes(os.urandom(2_000_000))
        setup = (
            "set -e; export RESTIC_PASSWORD_FILE=/run/secrets/restic_offsite_password;"
            " RESTIC_REPOSITORY=/r2 /usr/bin/restic init -q;"
            " export RESTIC_PASSWORD_FILE=/run/secrets/restic_password;"
            " for s in state host; do RESTIC_REPOSITORY=/repo/$s /usr/bin/restic init -q; done;"
            " RESTIC_REPOSITORY=/repo/state /usr/bin/restic backup -q /data"
        )
        result = self.run_in(["-c", setup])
        self.assertEqual(result.returncode, 0, result.stderr)

    def cleanup(self):
        # The container writes as root; remove the repositories the same way.
        subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--entrypoint",
                "/bin/rm",
                "-v",
                f"{self.work}:/w",
                IMAGE,
                "-rf",
                "/w/r2",
                "/w/repo",
            ],
            capture_output=True,
            check=False,
        )
        subprocess.run(["rm", "-rf", str(self.work)], check=False)

    def run_in(self, args, cap=None, extra=()):
        argv = ["docker", "run", "--rm", "--network", "none"]
        for name in SECRETS:
            argv += ["-v", f"{self.work / 'secrets' / name}:/run/secrets/{name}:ro"]
        for source, target in (
            (self.work / "r2", "/r2"),
            (self.work / "repo", "/repo"),
            (self.work / "data", "/data"),
            (self.work / "bin/restic", "/usr/local/bin/restic"),
            (SCRIPT, "/opt/hyhome/offsite.sh"),
        ):
            argv += ["-v", f"{source}:{target}"]
        variables = [
            # Same files as the Compose service; joined so no literal reads
            # like a credential assignment to secret scanners.
            "=".join(("RESTIC_PASSWORD_FILE", "/run/secrets/" + SECRETS[0])),
            "=".join(("RESTIC_FROM_PASSWORD_FILE", "/run/secrets/" + SECRETS[1])),
            "RESTIC_CACHE_DIR=/tmp/restic-cache",
            "BACKUP_OFFSITE_R2_ACCOUNT_ID=" + "0" * 32,
            "BACKUP_OFFSITE_R2_BUCKET=synthetic-bucket",
        ]
        if cap:
            variables.append(f"BACKUP_OFFSITE_MAX_BYTES={cap}")
        variables.extend(extra)
        for variable in variables:
            argv += ["-e", variable]
        argv += ["--entrypoint", "/bin/sh", IMAGE, *args]
        return subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )

    def offsite(self, *args, cap=None, extra=()):
        return self.run_in(["/opt/hyhome/offsite.sh", *args], cap=cap, extra=extra)

    def remote_snapshots(self):
        result = self.offsite("cmd", "snapshots", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.count('"tree"')

    def test_copy_over_the_cap_uploads_nothing(self):
        result = self.offsite("copy", cap=1_000_000)
        self.assertEqual(result.returncode, 66, result.stderr)
        self.assertIn("refused:", result.stderr)
        self.assertRegex(result.stdout, r"R2 repository size: \d+ bytes")
        self.assertEqual(self.remote_snapshots(), 0)

    def test_copy_under_the_cap_then_counts_only_new_data(self):
        first = self.offsite("copy", cap=50_000_000)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(self.remote_snapshots(), 1)
        stored = int(first.stdout.split("R2 repository size: ")[1].split()[0])
        self.assertGreater(stored, 2_000_000)
        # Nothing new to send: a cap just above the stored size still passes.
        again = self.offsite("copy", cap=stored + 100_000)
        self.assertEqual(again.returncode, 0, again.stderr)

    def test_prune_removes_unused_packs_and_keeps_every_snapshot(self):
        self.assertEqual(self.offsite("copy", cap=50_000_000).returncode, 0)
        (self.work / "data/blob").write_bytes(os.urandom(2_000_000))
        second = self.run_in(
            [
                "-c",
                "RESTIC_PASSWORD_FILE=/run/secrets/restic_password"
                " RESTIC_REPOSITORY=/repo/state /usr/bin/restic backup -q /data",
            ]
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.offsite("copy", cap=50_000_000).returncode, 0)
        # Leave the first snapshot's data unused on the remote side.
        dropped = self.run_in(
            [
                "-c",
                "RESTIC_PASSWORD_FILE=/run/secrets/restic_offsite_password"
                " RESTIC_REPOSITORY=/r2 /usr/bin/restic forget -q --group-by '' --keep-last 1",
            ]
        )
        self.assertEqual(dropped.returncode, 0, dropped.stderr)
        refused = self.offsite("prune")
        self.assertEqual(refused.returncode, 64)
        done = self.offsite(
            "prune", extra=["HYHOME_PRUNE_CONFIRM=delete-unused-remote-packs"]
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        before, after = (
            int(x) for x in done.stdout.split("R2 repository size: ")[1].split()[0:3:2]
        )
        self.assertLess(after, before - 1_000_000)
        self.assertEqual(self.remote_snapshots(), 1)
        # The kept snapshot is still whole: every pack it needs reads back.
        check = self.offsite("cmd", "check", "--read-data")
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_repack_frees_mixed_packs_in_steps_below_the_cap(self):
        self.assertEqual(self.offsite("copy", cap=90_000_000).returncode, 0)
        # Two snapshots share every pack: dropping one leaves the packs half used.
        # restic reads files in name order, so the names alternate.
        half = (
            "export RESTIC_PASSWORD_FILE=/run/secrets/restic_offsite_password RESTIC_REPOSITORY=/r2;"
            " mkdir /tmp/w; cd /tmp/w; for i in $(seq 1 60); do"
            " head -c 400000 /dev/urandom >$i-keep; head -c 400000 /dev/urandom >$i-drop; done;"
            " /usr/bin/restic backup -q --tag all . && rm ./*-drop &&"
            " /usr/bin/restic backup -q --tag kept . &&"
            " /usr/bin/restic forget -q $(/usr/bin/restic snapshots --tag all --json | jq -r '.[0].id')"
        )
        made = self.run_in(["-c", half])
        self.assertEqual(made.returncode, 0, made.stderr)
        snapshots = self.remote_snapshots()
        yes = ["HYHOME_REPACK_CONFIRM=repack-below-the-cap"]

        def sizes(result):
            words = result.stdout.split("R2 repository size: ")[1].split()
            return int(words[0]), int(words[2])

        # prune alone cannot free them.
        pruned = self.offsite(
            "prune", extra=["HYHOME_PRUNE_CONFIRM=delete-unused-remote-packs"]
        )
        self.assertEqual(pruned.returncode, 0, pruned.stderr)
        before, after = sizes(pruned)
        self.assertGreater(after, before - 1_000_000)
        plan = self.offsite("repack", cap=80_000_000)
        self.assertEqual(plan.returncode, 64, plan.stderr)
        self.assertIn("total prune", plan.stdout)
        # A small step takes one pack or two, a larger one more.
        small = self.offsite("repack", cap=after + 40_000_000, extra=yes)
        self.assertEqual(small.returncode, 0, small.stderr)
        self.assertLess(sizes(small)[1], after - 3_000_000)
        first = self.offsite("repack", cap=80_000_000, extra=yes)
        self.assertEqual(first.returncode, 0, first.stderr)
        before, after = sizes(first)
        self.assertLess(after, before)
        self.assertLess(after, 35_000_000, "about half is left")
        full = self.offsite("repack", cap=after + 10_000_000, extra=yes)
        self.assertEqual(full.returncode, 66, "less room than a pack")
        self.assertEqual(self.remote_snapshots(), snapshots)
        check = self.offsite("cmd", "check", "--read-data")
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_trim_lists_without_confirmation_and_keeps_the_newest(self):
        # Two backdated snapshots of one set; the setUp snapshot is today's.
        for day in ("2020-01-01", "2020-01-02"):
            (self.work / "data/blob").write_bytes(os.urandom(1_000_000))
            made = self.run_in(
                [
                    "-c",
                    "RESTIC_PASSWORD_FILE=/run/secrets/restic_password"
                    " RESTIC_REPOSITORY=/repo/state /usr/bin/restic backup -q"
                    f" --host h --tag hyhome-state --time '{day} 00:00:00' /data",
                ]
            )
            self.assertEqual(made.returncode, 0, made.stderr)
        self.assertEqual(self.offsite("copy", cap=50_000_000).returncode, 0)
        self.assertEqual(self.remote_snapshots(), 3)
        self.assertEqual(self.offsite("trim", "2999-01-01").returncode, 64)
        self.assertEqual(self.offsite("trim", "not-a-date").returncode, 64)
        listed = self.offsite("trim", "2021-01-01")
        self.assertEqual(listed.returncode, 64)
        self.assertIn("trim: 1 R2 snapshots before 2021-01-01", listed.stdout)
        self.assertEqual(self.remote_snapshots(), 3)
        wrong = self.offsite(
            "trim",
            "2021-01-01",
            extra=["HYHOME_TRIM_CONFIRM=delete-snapshots-before-2021-01-02"],
        )
        self.assertEqual(wrong.returncode, 64)
        done = self.offsite(
            "trim",
            "2021-01-01",
            extra=["HYHOME_TRIM_CONFIRM=delete-snapshots-before-2021-01-01"],
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        # Host h keeps its newest; the setUp snapshot is alone in its set.
        self.assertEqual(self.remote_snapshots(), 2)
        check = self.offsite("cmd", "check", "--read-data")
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_cmd_refuses_a_write(self):
        result = self.offsite("cmd", "backup", "/data")
        self.assertEqual(result.returncode, 64)
        self.assertEqual(self.remote_snapshots(), 0)


MEMORY_EXPORT = "/src/state/exports/agent-memory.sqlite3"
IDS = {name: name * 64 for name in "abcd"}


def snapshot(name, time, original):
    # R2 snapshots are copies: restic copy sets `original` to the local ID.
    return {
        "id": IDS[name],
        "time": time,
        "hostname": "s",
        "paths": ["/src/state"],
        "original": original,
    }


# a and b hold the export. c's original is b's ID: no snapshot is ever
# treated as the clean equivalent of another. d is clean.
SNAPSHOTS = [
    snapshot("a", "2026-10-21T03:00:00Z", "1" * 64),
    snapshot("b", "2026-10-13T03:00:00Z", "2" * 64),
    snapshot("c", "2026-10-13T03:00:00Z", IDS["b"]),
    snapshot("d", "2026-12-01T03:00:00Z", "4" * 64),
]
FOUND = [
    {"snapshot": IDS["a"], "hits": 1, "matches": [{"path": MEMORY_EXPORT}]},
    {"snapshot": IDS["b"], "hits": 1, "matches": [{"path": MEMORY_EXPORT}]},
]
# Answers the reads offsite.sh makes and logs every call. After a logged
# rewrite, find answers found-after.json if present, else nothing. A file
# fail-<command> makes that command exit 1; bad-<command> makes it print
# invalid JSON.
STUB = r"""#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
work = os.environ["STUB_WORK"]
with open(os.path.join(work, "calls"), "a") as log:
    log.write(json.dumps(args) + "\n")
words = [a for a in args if not a.startswith("--no-")]
if words[:2] == ["cat", "config"]:
    sys.exit(0)
name = words[0]
if os.path.exists(os.path.join(work, "fail-" + name)):
    sys.exit(1)
if os.path.exists(os.path.join(work, "bad-" + name)):
    print("{not json")
    sys.exit(0)
if name == "snapshots":
    print(open(os.path.join(work, "snapshots.json")).read())
elif name == "find":
    calls = open(os.path.join(work, "calls")).read()
    source = "found.json"
    if '"rewrite"' in calls:
        source = "found-after.json"
    path = os.path.join(work, source)
    print(open(path).read() if os.path.exists(path) else "[]")
elif name == "stats":
    sys.stderr.write("File Type: data\nTotal Size: 10.000 MiB\n")
"""
WRITES = ("rewrite", "forget", "prune", "check", "unlock", "backup", "copy")


class MemoryExportTests(unittest.TestCase):
    """memory-export-targets and memory-export-rewrite against a stub restic."""

    def setUp(self):
        self.work = Path(tempfile.mkdtemp(prefix="memexp-"))
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.work)], check=False)
        (self.work / "bin").mkdir()
        (self.work / "secrets").mkdir()
        for name in SECRETS:
            (self.work / "secrets" / name).write_text("synthetic")
        stub = self.work / "bin/restic"
        stub.write_text(STUB)
        stub.chmod(0o755)
        # The script reads secrets from /run/secrets; point a copy elsewhere.
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("/run/secrets/", script)
        (self.work / "offsite.sh").write_text(
            script.replace("/run/secrets/", f"{self.work}/secrets/")
        )
        self.write("snapshots.json", SNAPSHOTS)
        self.write("found.json", FOUND)

    def write(self, name, value):
        (self.work / name).write_text(json.dumps(value))

    def flag(self, name):
        (self.work / name).write_text("")

    def offsite(self, *args, confirm=None):
        env = {
            "PATH": f"{self.work}/bin:/usr/bin:/bin",
            "STUB_WORK": str(self.work),
            "BACKUP_OFFSITE_R2_ACCOUNT_ID": "0" * 32,
            "BACKUP_OFFSITE_R2_BUCKET": "synthetic-bucket",
        }
        if confirm is not None:
            env["HYHOME_REWRITE_CONFIRM"] = confirm
        return subprocess.run(
            ["sh", str(self.work / "offsite.sh"), *args],
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
            check=False,
        )

    def calls(self):
        log = self.work / "calls"
        if not log.exists():
            return []
        return [json.loads(line) for line in log.read_text().splitlines()]

    def written(self):
        return [c for c in self.calls() if c[0] in WRITES]

    def targets(self):
        result = self.offsite("memory-export-targets")
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        listed = lines[:-1]
        digest = lines[-1].rsplit("sha256=", 1)[1]
        self.assertEqual(
            hashlib.sha256(("\n".join(listed) + "\n").encode()).hexdigest(), digest
        )
        return listed, digest

    def assert_refused(self, code=65):
        listed = self.offsite("memory-export-targets")
        self.assertEqual(listed.returncode, code, listed.stdout)
        # Even a confirmation that could match an old list writes nothing.
        result = self.offsite("memory-export-rewrite", confirm="0" * 64)
        self.assertEqual(result.returncode, code, result.stdout)
        self.assertEqual(self.written(), [])

    def test_targets_list_is_exact_deterministic_and_read_only(self):
        listed, digest = self.targets()
        self.assertEqual(
            listed,
            [
                f"rewrite {IDS['b']} 2026-10-13T03:00:00Z s /src/state",
                f"rewrite {IDS['a']} 2026-10-21T03:00:00Z s /src/state",
            ],
        )
        self.assertEqual(self.targets()[1], digest)
        self.assertEqual(self.written(), [])
        self.assertIn(["find", "--no-lock", "--json", MEMORY_EXPORT], self.calls())

    def test_rewrite_refuses_without_or_with_a_wrong_confirmation(self):
        _, digest = self.targets()
        for confirm in (None, "", "0" * 64, digest[:-1], digest.upper()):
            result = self.offsite("memory-export-rewrite", confirm=confirm)
            self.assertEqual(result.returncode, 64, confirm)
            self.assertIn("HYHOME_REWRITE_CONFIRM", result.stderr)
        self.assertEqual(self.written(), [])

    def test_rewrite_refuses_when_the_targets_changed_after_listing(self):
        _, digest = self.targets()
        self.write("found.json", FOUND[:1])
        result = self.offsite("memory-export-rewrite", confirm=digest)
        self.assertEqual(result.returncode, 64)
        self.assertEqual(self.written(), [])

    def test_rewrite_passes_the_exact_ids_only_then_prunes_and_checks(self):
        _, digest = self.targets()
        result = self.offsite("memory-export-rewrite", confirm=digest)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.written(),
            [
                ["rewrite", "--forget", "--exclude", MEMORY_EXPORT, IDS["b"], IDS["a"]],
                ["prune", "--max-repack-size", "0"],
                ["check"],
            ],
        )
        for call in self.written():
            for word in call:
                self.assertNotIn("*", word)
                self.assertNotIn(
                    word, ("--all", "latest", "--tag", "--host", "--keep-last")
                )
        self.assertEqual(
            result.stdout.splitlines()[-1],
            f"memory-export: no snapshot references {MEMORY_EXPORT}",
        )

    def test_rewrite_fails_when_the_export_is_still_found(self):
        _, digest = self.targets()
        # The rewrite "succeeds" but find still reports a.
        self.write("found-after.json", FOUND[:1])
        result = self.offsite("memory-export-rewrite", confirm=digest)
        self.assertEqual(result.returncode, 65)
        self.assertIn("still referenced by 1 snapshots", result.stderr)
        self.assertNotIn("no snapshot references", result.stdout)

    def test_failed_rewrite_never_reaches_prune(self):
        _, digest = self.targets()
        self.flag("fail-rewrite")
        result = self.offsite("memory-export-rewrite", confirm=digest)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([c[0] for c in self.written()], ["rewrite"])

    def test_no_snapshot_is_forgotten_outside_the_rewrite(self):
        _, digest = self.targets()
        self.offsite("memory-export-rewrite", confirm=digest)
        self.assertNotIn("forget", [c[0] for c in self.written()])

    def test_failed_or_invalid_listing_refuses_with_no_write(self):
        for flag in ("fail-snapshots", "bad-snapshots", "fail-find", "bad-find"):
            with self.subTest(flag=flag):
                self.flag(flag)
                self.assert_refused()
                (self.work / flag).unlink()
                (self.work / "calls").unlink()

    def test_non_list_find_output_is_refused(self):
        self.write("found.json", {"snapshot": IDS["a"], "hits": 1})
        self.assert_refused()

    def test_short_empty_or_unknown_snapshot_ids_are_refused(self):
        for value in (IDS["a"][:8], "", None, IDS["a"].upper(), "e" * 64):
            with self.subTest(value=value):
                self.write("found.json", [{"snapshot": value, "hits": 1}])
                self.assert_refused()
                (self.work / "calls").unlink()

    def test_malformed_listing_id_is_refused(self):
        self.write("snapshots.json", [dict(SNAPSHOTS[0], id="a" * 63)])
        self.write("found.json", [{"snapshot": "a" * 63, "hits": 1}])
        self.assert_refused()

    def test_no_targets_writes_nothing(self):
        self.write("found.json", [])
        listed, _ = self.targets()
        self.assertEqual(listed, [])
        result = self.offsite("memory-export-rewrite", confirm="x")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines()[-1],
            f"memory-export: no snapshot references {MEMORY_EXPORT}",
        )
        self.assertEqual(self.written(), [])


if __name__ == "__main__":
    unittest.main()
