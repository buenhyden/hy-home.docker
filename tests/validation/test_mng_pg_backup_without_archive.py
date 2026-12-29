"""The nightly `mng-pg` backup restores without the WAL archive.

After a good backup the Restic state set leaves the WAL segments of pgBackRest out, so a
restore from Restic or R2 has only the backups. `--archive-copy` puts the WAL that a backup needs
into the backup itself. The rehearsal takes the options of the scheduler and the
pattern of the Restic job, and runs on synthetic data in one container without a
network, in memory only.
"""

import os
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESTIC = ROOT / "infra/09-platform-ops/restic"
IMAGE = "hy-home/mng-pg:18.7-pgbackrest2.60.1"
ARCHIVE = "/src/state/pgbackrest/archive/mng/"


def options():
    script = (RESTIC / "bin/hyhome-backup.sh").read_text(encoding="utf-8")
    line = re.search(r"pgbackrest --stanza=mng (.*) backup; then", script).group(1)
    return line.replace('--type="$type"', "").strip()


def excluded():
    text = (RESTIC / "backup.sh").read_text(encoding="utf-8")
    return re.findall(rf"--exclude '{re.escape(ARCHIVE)}(\S+)'", text)


REHEARSAL = r"""
set -eu
export PGDATA=/w/pg PGHOST=/w PGUSER=postgres
export PGBACKREST_REPO1_PATH=/w/repo PGBACKREST_PG1_PATH=/w/pg PGBACKREST_PG1_SOCKET_PATH=/w
export PGBACKREST_SPOOL_PATH=/w/spool PGBACKREST_LOG_LEVEL_FILE=off PGBACKREST_LOG_LEVEL_CONSOLE=error
export PGBACKREST_LOCK_PATH=/w/lock PGBACKREST_CONFIG=/dev/null PGBACKREST_COMPRESS_TYPE=zst PGBACKREST_START_FAST=y
export PGBACKREST_REPO1_CIPHER_TYPE=aes-256-cbc PGBACKREST_REPO1_CIPHER_PASS=synthetic
B="pgbackrest --stanza=mng"
initdb -D $PGDATA -A trust >/dev/null
cat >>$PGDATA/postgresql.conf <<C
listen_addresses=''
unix_socket_directories='/w'
archive_mode=on
archive_command='pgbackrest --stanza=mng archive-push %p'
C
pg_ctl -w -s -l /w/log start
$B stanza-create
psql -qc "create table t(v text); insert into t values ('full')"
# As on the first nights: the full backup is from before the option.
$B --type=full backup
psql -qc "insert into t values ('incr')"
$B --type=incr $OPTIONS backup
psql -qc "insert into t values ('later'); select pg_switch_wal()" >/dev/null
sleep 2
pg_ctl -w -s -m fast stop
cd /w/repo/archive/mng
echo "segments $(find . -name '*.zst' | wc -l)"
for p in $EXCLUDED; do rm -r ./$p; done
echo "left $(find . -name '*.zst' | wc -l) info $(ls archive.info | wc -l)"
label=$(ls /w/repo/backup/mng | grep -E '^[0-9]{8}-.*I$')
echo "wal in backup $(ls /w/repo/backup/mng/$label/pg_data/pg_wal 2>/dev/null | grep -cE '^[0-9A-F]{24}')"
$B --set=$label verify >/w/verify 2>&1 && echo "verify 0" || echo "verify $?"
mv /w/pg /w/old && mkdir -m 700 /w/pg
$B --type=immediate --target-action=promote --archive-mode=off restore
pg_ctl -w -s -t 40 -l /w/log2 start || { grep -E "FATAL|PANIC" /w/log2; echo "restored no"; exit 0; }
for i in $(seq 1 20); do [ "$(psql -Atc 'select pg_is_in_recovery()')" = f ] && break; sleep 1; done
echo "restored $(psql -Atc "select string_agg(v, ',') from t") recovery $(psql -Atc 'select pg_is_in_recovery()')"
"""


class ContractTests(unittest.TestCase):
    def test_the_wal_is_left_out_only_with_the_option_that_replaces_it(self):
        self.assertIn("--archive-copy", options())
        [pattern] = excluded()
        regex = re.compile(pattern.replace("*", "[^/]*"))
        self.assertTrue(regex.fullmatch("18-1/000000010000006A"))
        for kept in ("archive.info", "archive.info.copy", "18-1/00000002.history"):
            self.assertFalse(regex.fullmatch(kept), kept)

    def test_a_failed_backup_keeps_the_wal_in_the_set(self):
        script = (RESTIC / "bin/hyhome-backup.sh").read_text(encoding="utf-8")
        self.assertIn("\nmng_wal_in_backup=0\n", script)
        self.assertRegex(
            script, r"--archive-copy backup; then\n\s+mng_wal_in_backup=1\n"
        )
        self.assertEqual(1, script.count("mng_wal_in_backup=1"))
        self.assertIn('HYHOME_MNG_WAL_IN_BACKUP="$mng_wal_in_backup" restic', script)
        job = (RESTIC / "backup.sh").read_text(encoding="utf-8")
        self.assertRegex(
            job, r"HYHOME_MNG_WAL_IN_BACKUP:-\}\" = 1 \]; then\n\s+set -- --exclude"
        )
        excludes = (RESTIC / "sets/state-exclude.txt").read_text(encoding="utf-8")
        self.assertNotIn(ARCHIVE, excludes)


@unittest.skipUnless(
    os.environ.get("HYHOME_BACKUP_REHEARSAL") == "1",
    "HYHOME_BACKUP_REHEARSAL=1 runs a throwaway container",
)
class RehearsalTests(unittest.TestCase):
    def rehearse(self, backup_options):
        argv = ["docker", "run", "--rm", "--network", "none", "--user", "70"]
        argv += ["--tmpfs", "/w:mode=1777,size=1g", "--entrypoint", "sh"]
        argv += ["-e", f"OPTIONS={backup_options}"]
        argv += ["-e", f"EXCLUDED={' '.join(excluded())}", IMAGE, "-c", REHEARSAL]
        res = subprocess.run(
            argv, capture_output=True, text=True, timeout=180, check=False
        )
        self.assertEqual(0, res.returncode, res.stdout + res.stderr[-1500:])
        return res.stdout

    def test_the_last_backup_restores_without_the_archive(self):
        out = self.rehearse(options())
        self.assertRegex(out, r"segments [1-9]")
        self.assertIn("left 0 info 1", out)
        self.assertRegex(out, r"wal in backup [1-9]")
        self.assertIn("verify 0", out)
        self.assertIn("restored full,incr recovery f", out)

    def test_without_the_option_it_does_not(self):
        out = self.rehearse(options().replace("--archive-copy", ""))
        self.assertIn("wal in backup 0", out)
        self.assertIn("restored no", out)


if __name__ == "__main__":
    unittest.main()
