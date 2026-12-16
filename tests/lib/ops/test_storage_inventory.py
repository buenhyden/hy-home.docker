from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.lib.ops import storage_inventory as inv

MOUNTINFO = (
    "31 1 252:0 / / rw,relatime shared:1 - ext4 /dev/mapper/vg-root rw\n"
    "55 31 8:16 / /srv/storage rw,noatime shared:60 - ext4 /dev/sdb rw\n"
    "60 31 0:40 / /run rw - tmpfs tmpfs rw\n"
)
SSD = {"name": "sda", "model": "SSD-MODEL", "media": "SSD"}
HDD = {"name": "sdb", "model": "HDD-MODEL", "media": "HDD"}
DEVICES = {
    "252:0": {
        "device": "dm-0",
        "disks": [SSD],
        "uuid": "u-root",
        "size": 100,
        "used": 40,
    },
    "8:16": {"device": "sdb", "disks": [HDD], "uuid": "u-hdd", "size": 900, "used": 90},
}
# Fixture shaped like `docker inspect` and `docker volume inspect` JSON.
CONTAINERS = json.loads(
    """
[
 {"Name": "/pg", "Image": "sha256:aaaa", "State": {"Status": "running"},
  "Config": {"Labels": {"com.docker.compose.project": "infra",
                        "com.docker.compose.service": "pg",
                        "secret.like": "label"},
             "Env": ["APP_MODE=env-value-marker"]},
  "Mounts": [
   {"Type": "volume", "Name": "infra_pg", "Destination": "/data"},
   {"Type": "bind", "Source": "/repo/secrets/db/pg_password.txt",
    "Destination": "/run/secrets/pg_password"},
   {"Type": "bind", "Source": "/repo/conf", "Destination": "/conf"},
   {"Type": "tmpfs", "Source": "", "Destination": "/tmp"}]},
 {"Name": "/old", "Image": "sha256:bbbb", "State": {"Status": "exited"},
  "Config": {"Labels": {}},
  "Mounts": [{"Type": "bind", "Source": "/srv/storage/old", "Destination": "/d"}]}
]
"""
)
VOLUMES = json.loads(
    """
[
 {"Name": "infra_pg", "Driver": "local",
  "Mountpoint": "/srv/storage/docker/volumes/infra_pg/_data",
  "Options": {"type": "none", "o": "bind", "device": "/srv/storage/pg"},
  "Labels": {"com.docker.compose.project": "infra"}},
 {"Name": "stray", "Driver": "local",
  "Mountpoint": "/var/lib/docker/volumes/stray/_data",
  "Options": {"type": "cifs", "o": "addr=x,user=opt-value-marker,vers=3"},
  "Labels": null}
]
"""
)


def _rows(devices: dict | None = None) -> list[dict]:
    return inv.inventory(
        CONTAINERS, VOLUMES, MOUNTINFO, DEVICES if devices is None else devices
    )


def _row(rows: list[dict], key: str, value: str) -> dict:
    return next(r for r in rows if r.get(key) == value)


class InventoryTests(unittest.TestCase):
    def test_volume_row_resolves_bind_device_to_hdd(self) -> None:
        row = _row(_rows(), "volume", "infra_pg")
        self.assertEqual(row["project"], "infra")
        self.assertEqual(row["service"], "pg")
        self.assertEqual(row["state"], "running")
        self.assertEqual(row["source"], "/srv/storage/pg")
        self.assertEqual(row["major_minor"], "8:16")
        self.assertEqual(row["media"], "HDD")
        self.assertEqual(row["fs_uuid"], "u-hdd")
        self.assertEqual(row["fs_used_bytes"], 90)
        self.assertEqual(row["image_id"], "sha256:aaaa")
        self.assertEqual(row["flags"], [])

    def test_bind_on_lvm_reports_the_physical_ssd(self) -> None:
        row = _row(_rows(), "destination", "/conf")
        self.assertEqual(row["device"], "dm-0")
        self.assertEqual(row["disks"], [SSD])
        self.assertEqual(row["media"], "SSD")

    def test_secrets_env_and_option_values_never_appear(self) -> None:
        rows = _rows()
        text = json.dumps(rows)
        for leaked in (
            "secrets",
            "env-value-marker",
            "opt-value-marker",
            "secret.like",
        ):
            self.assertNotIn(leaked, text)
        self.assertEqual(
            _row(rows, "volume", "stray")["options"]["o"], "addr,user,vers"
        )
        self.assertEqual(inv.skipped_secret_mounts(CONTAINERS), 1)

    def test_orphan_stopped_and_unlabelled_are_flagged(self) -> None:
        rows = _rows()
        stray = _row(rows, "volume", "stray")
        self.assertIsNone(stray["container"])
        self.assertIn("orphan", stray["flags"])
        old = _row(rows, "container", "old")
        self.assertEqual(old["state"], "exited")
        self.assertIn("no_compose_labels", old["flags"])
        self.assertEqual(_row(rows, "destination", "/tmp")["media"], "memory")

    def test_unknown_device_is_flagged_not_guessed(self) -> None:
        row = _row(_rows({}), "volume", "infra_pg")
        self.assertEqual(row["media"], "unknown")
        self.assertIn("unknown_device", row["flags"])

    def test_mixed_disks_are_reported_as_mixed(self) -> None:
        devices = dict(DEVICES, **{"252:0": dict(DEVICES["252:0"], disks=[SSD, HDD])})
        self.assertEqual(_row(_rows(devices), "destination", "/conf")["media"], "mixed")


class HostTests(unittest.TestCase):
    def test_device_chain_follows_dm_slaves_to_the_parent_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sys_root = Path(tmp)
            disk = sys_root / "devices/ata/block/sda"
            part = disk / "sda3"
            dm = sys_root / "devices/virtual/block/dm-0"
            for path in (part, dm / "slaves", disk / "queue", disk / "device"):
                path.mkdir(parents=True)
            (part / "partition").write_text("3\n")
            (disk / "queue/rotational").write_text("0\n")
            (disk / "device/model").write_text("SSD-MODEL \n")
            (sys_root / "dev/block").mkdir(parents=True)
            os.symlink(dm, sys_root / "dev/block/252:0")
            os.symlink(part, dm / "slaves/sda3")
            self.assertEqual(inv.resolve_device("252:0", sys_root), ("dm-0", [SSD]))
            self.assertEqual(inv.resolve_device("9:9", sys_root), (None, []))

    def test_mount_lookup_uses_the_longest_prefix(self) -> None:
        mounts = inv.parse_mountinfo(MOUNTINFO)
        self.assertEqual(inv.mount_for("/srv/storage/x", mounts)["major_minor"], "8:16")
        self.assertEqual(inv.mount_for("/srv/storagex", mounts)["major_minor"], "252:0")

    def test_mountinfo_unescapes_octal_spaces(self) -> None:
        mounts = inv.parse_mountinfo("1 0 8:1 / /a\\040b rw - ext4 /dev/x rw\n")
        self.assertEqual(mounts[0]["mount_point"], "/a b")

    def test_tree_bytes_counts_blocks_and_marks_unreadable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a").write_bytes(b"x" * 10000)
            size, partial = inv.tree_bytes(tmp)
            self.assertGreaterEqual(size, 8192)
            self.assertFalse(partial)
            self.assertEqual(inv.tree_bytes(tmp + "/absent"), (None, True))


class CliTests(unittest.TestCase):
    def test_help_runs(self) -> None:
        done = subprocess.run(
            [sys.executable, "scripts/operations/storage-inventory.py", "--help"],
            cwd=Path(__file__).resolve().parents[3],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("--sizes", done.stdout)


if __name__ == "__main__":
    unittest.main()
