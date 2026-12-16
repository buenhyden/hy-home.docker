"""Synthetic checks for the retired Spec task write-rate comparison."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.lib.ops import storage_write_rate as rate

GB = 10**9
NAMES = ("prometheus", "loki", "tempo", "pyroscope", "alloy")
STARTED = "2026-01-01T00:00:00Z"


def _disk(sda_bytes: int, sdb_bytes: int) -> str:
    def line(minor: int, name: str, written: int) -> str:
        fields = [8, minor, name, 1, 0, 8, 1, 1, 0, written // 512, 1, 0, 1, 1]
        return " ".join(str(f) for f in fields)

    return f"{line(0, 'sda', sda_bytes)}\n{line(16, 'sdb', sdb_bytes)}\n"


def _snap(time: str, sda: int, rows: dict[str, tuple[str, int]]) -> dict[str, str]:
    return {
        "time": time + "\n",
        "diskstats": _disk(sda, 0),
        "wbytes": "".join(f"{n}\t{s}\t{b}\n" for n, (s, b) in rows.items()),
    }


def _rows(scale: int) -> dict[str, tuple[str, int]]:
    return {store: (STARTED, scale * GB) for store in NAMES}


T0 = "2026-01-01T00:00:00+09:00"
T1 = "2026-01-02T00:00:00+09:00"
# 50% used after 50 TB: the remaining 50% lasts another 50 TB.
SMART = {"smart_used_percent": 50.0, "smart_host_bytes": 50 * 10**12}


class CompareTests(unittest.TestCase):
    def test_full_day_projects_years_and_dispositions(self) -> None:
        later = _rows(1)
        later["alloy"] = (STARTED, 101 * GB)  # +100 GB/day
        later["loki"] = (STARTED, 2 * GB)  # +1 GB/day
        result = rate.compare(
            _snap(T0, 0, _rows(1)), _snap(T1, 10 * GB, later), ssd_device="sda", **SMART
        )
        # 50 TB left at 10 GB/day is 5000 days.
        self.assertAlmostEqual(result["ssd_years_baseline"], 5000 / 365.25)
        self.assertEqual(result["stores"]["loki"]["disposition"], "ELIGIBLE")
        self.assertEqual(result["stores"]["loki"]["bytes_bound"], "upper")
        # A store with no measured writes is not evidence for a move.
        self.assertEqual(result["stores"]["prometheus"]["disposition"], "DEFER")
        self.assertEqual(result["stores"]["prometheus"]["reason"], "no writes measured")
        self.assertIn("cumulative", result["endurance_basis"])
        alloy = result["stores"]["alloy"]
        self.assertEqual(alloy["bytes_per_day"], 100 * GB)
        self.assertAlmostEqual(alloy["ssd_years_with_store"], 50_000 / 110 / 365.25)
        self.assertEqual(alloy["disposition"], "KEEP_HDD")

    def test_short_window_defers_every_store(self) -> None:
        result = rate.compare(
            _snap(T0, 0, _rows(1)),
            _snap("2026-01-01T23:59:59+09:00", GB, _rows(2)),
            ssd_device="sda",
            **SMART,
        )
        self.assertIsNone(result["ssd_years_baseline"])
        for store in result["stores"].values():
            self.assertEqual(store["disposition"], "DEFER")
            self.assertEqual(store["reason"], "window shorter than 24 h")

    def test_restart_decrease_and_missing_rows_are_invalid(self) -> None:
        later = _rows(2)
        later["loki"] = ("2026-01-01T12:00:00Z", 3 * GB)
        later["tempo"] = (STARTED, 0)
        del later["pyroscope"]
        result = rate.compare(
            _snap(T0, 0, _rows(1)), _snap(T1, GB, later), ssd_device="sda", **SMART
        )
        reasons = {name: s.get("reason") for name, s in result["stores"].items()}
        self.assertEqual(reasons["loki"], "container restarted (counter reset)")
        self.assertEqual(reasons["tempo"], "counter decreased")
        self.assertEqual(reasons["pyroscope"], "missing from a snapshot")
        self.assertEqual(result["stores"]["alloy"]["status"], "valid")

    def test_reboot_or_missing_smart_defers(self) -> None:
        rebooted = rate.compare(
            _snap(T0, 5 * GB, _rows(1)),
            _snap(T1, GB, _rows(2)),
            ssd_device="sda",
            **SMART,
        )
        self.assertEqual(rebooted["disks"]["sda"]["status"], "invalid")
        self.assertEqual(rebooted["stores"]["alloy"]["reason"], "SSD rate unavailable")
        no_smart = rate.compare(
            _snap(T0, 0, _rows(1)), _snap(T1, GB, _rows(2)), ssd_device="sda"
        )
        self.assertEqual(
            no_smart["stores"]["alloy"]["reason"], "SMART counters not supplied"
        )

    def test_time_reversal_and_naive_time_raise(self) -> None:
        with self.assertRaises(ValueError):
            rate.compare(
                _snap(T1, 0, _rows(1)), _snap(T0, 0, _rows(1)), ssd_device="sda"
            )
        with self.assertRaises(ValueError):
            rate.parse_time("2026-01-01T00:00:00")

    def test_duplicate_row_raises(self) -> None:
        with self.assertRaises(ValueError):
            rate.parse_wbytes(f"alloy\t{STARTED}\t1\nalloy\t{STARTED}\t2\n")

    def test_changed_device_numbers_defer_the_stores(self) -> None:
        later = _snap(T1, GB, _rows(2))
        later["diskstats"] = later["diskstats"].replace("8 0 sda", "259 7 sda")
        result = rate.compare(_snap(T0, 0, _rows(1)), later, ssd_device="sda", **SMART)
        self.assertEqual(result["disks"]["sda"]["status"], "invalid")
        self.assertIsNone(result["ssd_years_baseline"])
        self.assertTrue(
            all(s["disposition"] == "DEFER" for s in result["stores"].values())
        )

    def test_invalid_smart_values_are_rejected(self) -> None:
        invalid = [
            {"smart_used_percent": value, "smart_host_bytes": 50 * 10**12}
            for value in (-1, 101, float("nan"), float("inf"), True, "50")
        ] + [
            {"smart_used_percent": 50, "smart_host_bytes": value}
            for value in (-1, 0, True, 1.5, float("inf"), 10**400)
        ]
        for arguments in invalid:
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                rate.compare(
                    _snap(T0, 0, _rows(1)),
                    _snap(T1, GB, _rows(2)),
                    ssd_device="sda",
                    **arguments,
                )

    def test_zero_missing_and_exhausted_smart_boundaries(self) -> None:
        for percent, written in ((0, 50 * 10**12), (None, None), (50, None)):
            with self.subTest(percent=percent, written=written):
                result = rate.compare(
                    _snap(T0, 0, _rows(1)),
                    _snap(T1, GB, _rows(2)),
                    ssd_device="sda",
                    smart_used_percent=percent,
                    smart_host_bytes=written,
                )
                self.assertTrue(
                    all(s["disposition"] == "DEFER" for s in result["stores"].values())
                )
        result = rate.compare(
            _snap(T0, 0, _rows(1)),
            _snap(T1, GB, _rows(2)),
            ssd_device="sda",
            smart_used_percent=100,
            smart_host_bytes=50 * 10**12,
        )
        self.assertEqual(result["ssd_years_baseline"], 0)
        self.assertTrue(
            all(s["disposition"] == "KEEP_HDD" for s in result["stores"].values())
        )

    def test_zero_ssd_delta_remains_deferred(self) -> None:
        result = rate.compare(
            _snap(T0, 0, _rows(1)), _snap(T1, 0, _rows(2)), ssd_device="sda", **SMART
        )
        self.assertTrue(
            all(s["disposition"] == "DEFER" for s in result["stores"].values())
        )

    def test_unrepresentable_rates_and_lifetime_are_rejected(self) -> None:
        for later, smart in (
            (_snap(T1, 10**310, _rows(2)), SMART),
            (_snap(T1, GB, _rows(2)), {**SMART, "smart_used_percent": 1e-320}),
        ):
            with self.subTest(smart=smart), self.assertRaises(ValueError):
                rate.compare(_snap(T0, 0, _rows(1)), later, ssd_device="sda", **smart)


class DiscoveryAndReceiptTests(unittest.TestCase):
    def test_stores_are_discovered_from_the_snapshots(self) -> None:
        rows0, rows1 = _rows(1), _rows(2)
        rows0["mng-pg"] = (STARTED, GB)
        rows1["mng-pg"] = (STARTED, 3 * GB)
        rows1["new-only"] = (STARTED, GB)
        result = rate.compare(
            _snap(T0, 0, rows0), _snap(T1, GB, rows1), ssd_device="sda", **SMART
        )
        self.assertEqual(result["stores"]["mng-pg"]["bytes"], 2 * GB)
        self.assertEqual(
            result["stores"]["new-only"]["reason"], "missing from a snapshot"
        )
        self.assertEqual(result["receipts"], "absent")

    def test_cgroup_dir_follows_the_process_cgroup(self) -> None:
        self.assertEqual(
            rate.cgroup_dir("abc", "0::/system.slice/docker-abc.scope\n"),
            rate.CGROUP_FS / "system.slice/docker-abc.scope",
        )
        self.assertEqual(
            rate.cgroup_dir("abc", "0::/user.slice/x/docker-abc.scope\n"),
            rate.CGROUP_FS / "user.slice/x/docker-abc.scope",
        )
        self.assertEqual(
            rate.cgroup_dir("abc", ""),
            rate.CGROUP_FS / "system.slice/docker-abc.scope",
        )

    def _pair(self, **changes: object) -> tuple[dict[str, str], dict[str, str]]:
        def with_receipt(snap: dict[str, str], boot: str, cid: str) -> dict[str, str]:
            containers = {
                n: {"id": "id-" + n, "image_id": "img", "cgroup": "x"} for n in NAMES
            }
            containers["alloy"]["id"] = cid
            receipt = rate.make_receipt(
                snap,
                boot_id=boot,
                containers=containers,
                devices={"sda": {"major_minor": "8:0", "uuid": None}},
            )
            return {**snap, "receipt": json.dumps(receipt)}

        t0 = with_receipt(_snap(T0, 0, _rows(1)), "boot-a", "id-alloy")
        t1 = with_receipt(
            _snap(T1, GB, _rows(2)),
            str(changes.get("boot", "boot-a")),
            str(changes.get("cid", "id-alloy")),
        )
        return t0, t1

    def test_receipts_are_verified_and_record_identity(self) -> None:
        t0, t1 = self._pair()
        receipt = json.loads(t0["receipt"])
        self.assertEqual(receipt["collector_version"], rate.COLLECTOR_VERSION)
        self.assertEqual(set(receipt["sha256"]), set(rate.SUFFIXES))
        result = rate.compare(t0, t1, ssd_device="sda", **SMART)
        self.assertEqual(result["receipts"], "verified")
        self.assertEqual(result["stores"]["alloy"]["status"], "valid")

    def test_edited_snapshot_file_is_rejected(self) -> None:
        t0, t1 = self._pair()
        t1["wbytes"] = t1["wbytes"].replace("2000000000", "2000000001", 1)
        with self.assertRaises(ValueError):
            rate.compare(t0, t1, ssd_device="sda", **SMART)
        for bad in ("[]", '{"sha256": null}'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rate.compare(t0, {**t1, "receipt": bad}, ssd_device="sda", **SMART)

    def test_reboot_between_receipts_defers_everything(self) -> None:
        t0, t1 = self._pair(boot="boot-b")
        result = rate.compare(t0, t1, ssd_device="sda", **SMART)
        self.assertEqual(result["disks"]["sda"]["reason"], "boot ID changed (reboot)")
        self.assertTrue(
            all(s["disposition"] == "DEFER" for s in result["stores"].values())
        )

    def test_replaced_container_with_same_name_is_rejected(self) -> None:
        t0, t1 = self._pair(cid="id-new")
        result = rate.compare(t0, t1, ssd_device="sda", **SMART)
        self.assertEqual(result["stores"]["alloy"]["reason"], "container replaced")
        self.assertEqual(result["stores"]["loki"]["status"], "valid")


class AccountingTests(unittest.TestCase):
    def test_iostat_sum_counts_every_line_like_t0(self) -> None:
        # The 2026-10-19 t0 recorded 2x the SSD line for an SSD-only writer.
        stat = (
            "8:0 rbytes=1 wbytes=6004736 rios=1 wios=1 dbytes=0 dios=0\n"
            "252:0 rbytes=1 wbytes=6004736 rios=1 wios=1 dbytes=0 dios=0\n"
            "8:16 rbytes=1 wbytes=0 rios=1 wios=0 dbytes=0 dios=0\n"
        )
        self.assertEqual(rate.iostat_wbytes(stat), 12009472)

    def test_diskstats_reads_sectors_written(self) -> None:
        self.assertEqual(
            rate.parse_diskstats(_disk(1024, 512)), {"sda": 1024, "sdb": 512}
        )

    def test_invalid_disk_and_container_counters_are_rejected(self) -> None:
        for text in (_disk(-512, 0), _disk(0, 0) + _disk(0, 0), "malformed\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                rate.parse_diskstats(text)
        for text in (f"alloy\t{STARTED}\t-1\n", f"alloy\t{STARTED}\t{'1' * 400}\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                rate.parse_wbytes(text)
        with self.assertRaises(ValueError):
            rate.iostat_wbytes("8:0 wbytes=-1\n")

    def test_collect_refuses_to_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "t1.time").write_text(T1)
            with self.assertRaises(FileExistsError):
                rate.collect(Path(tmp), "t1", ("sda",))


SSD, DM, HDD = "8:0", "252:0", "8:16"
BLOCK = {
    SSD: {"name": "sda", "disk": SSD, "rotational": False},
    DM: {"name": "dm-0", "disk": SSD, "rotational": False},
    HDD: {"name": "sdb", "disk": HDD, "rotational": True},
}


def _v3(snap: dict[str, str], containers: dict, host: dict) -> dict[str, str]:
    doc = {"block": BLOCK, "containers": containers, "host": host}
    return {**snap, "devices": json.dumps(doc)}


def _host(root: int, user: int, system: int, k3s: int) -> dict:
    return {
        "/": {SSD: root * GB, DM: root * GB},
        "user.slice": {SSD: user * GB},
        "system.slice": {SSD: system * GB},
        "system.slice/k3s.service": {SSD: k3s * GB},
    }


def _pair(prom_ssd: int, loki_hdd: int) -> tuple[dict[str, str], dict[str, str]]:
    rows0 = {"prometheus": (STARTED, 0), "loki": (STARTED, 0)}
    rows1 = {
        "prometheus": (STARTED, 2 * prom_ssd * GB),
        "loki": (STARTED, loki_hdd * GB),
    }
    t0 = _v3(
        _snap(T0, 0, rows0),
        {"prometheus": {SSD: 0, DM: 0}, "loki": {HDD: 0}},
        _host(0, 0, 0, 0),
    )
    t1 = _v3(
        _snap(T1, 10 * GB, rows1),
        # dm-0 repeats the SSD line: the same bytes must not count twice.
        {
            "prometheus": {SSD: prom_ssd * GB, DM: prom_ssd * GB},
            "loki": {HDD: loki_hdd * GB},
        },
        _host(30, 10, 12, 4),
    )
    return t0, t1


class PerDeviceTests(unittest.TestCase):
    def test_dm_line_is_not_added_to_its_disk(self) -> None:
        t0, t1 = _pair(2, 1)
        prom = rate.compare(t0, t1, ssd_device="sda", **SMART)["stores"]["prometheus"]
        self.assertEqual(prom["ssd_bytes"], 2 * GB)
        self.assertEqual(prom["hdd_bytes"], 0)
        self.assertEqual(prom["bytes_bound"], "exact")

    def test_stores_split_into_ssd_and_hdd(self) -> None:
        t0, t1 = _pair(2, 1)
        loki = rate.compare(t0, t1, ssd_device="sda", **SMART)["stores"]["loki"]
        self.assertEqual((loki["ssd_bytes"], loki["hdd_bytes"]), (0, GB))
        self.assertEqual(loki["hdd_bytes_per_day"], GB)

    def test_unclassified_device_marks_upper_bound(self) -> None:
        t0, t1 = _pair(2, 1)
        doc = json.loads(t1["devices"])
        doc["containers"]["loki"]["9:9"] = GB
        doc0 = json.loads(t0["devices"])
        doc0["containers"]["loki"]["9:9"] = 0
        result = rate.compare(
            {**t0, "devices": json.dumps(doc0)},
            {**t1, "devices": json.dumps(doc)},
            ssd_device="sda",
            **SMART,
        )
        self.assertEqual(result["stores"]["loki"]["bytes_bound"], "upper")

    def test_host_cgroups_and_unattributed_remainder(self) -> None:
        t0, t1 = _pair(2, 1)
        host = rate.compare(t0, t1, ssd_device="sda", **SMART)["host_ssd_bytes_per_day"]
        self.assertEqual(host["containers"], 2 * GB)
        self.assertEqual(host["user.slice"], 10 * GB)
        self.assertEqual(host["system.slice/k3s.service"], 4 * GB)
        self.assertEqual(
            host["unattributed"], {"bytes_per_day": 8 * GB, "derived": True}
        )
        self.assertEqual(
            host["system.slice other"], {"bytes_per_day": 6 * GB, "derived": True}
        )

    def test_host_rows_are_invalid_after_reboot(self) -> None:
        t0, t1 = _pair(2, 1)
        t0 = {
            **t0,
            "receipt": json.dumps(
                rate.make_receipt(t0, boot_id="a", containers={}, devices={})
            ),
        }
        t1 = {
            **t1,
            "receipt": json.dumps(
                rate.make_receipt(t1, boot_id="b", containers={}, devices={})
            ),
        }
        result = rate.compare(t0, t1, ssd_device="sda", **SMART)
        self.assertEqual(
            result["host_ssd_bytes_per_day"],
            {"status": "invalid", "reason": "boot ID changed (reboot)"},
        )

    def test_rated_tbw_years_and_without_store(self) -> None:
        t0, t1 = _pair(2, 1)
        result = rate.compare(
            t0, t1, ssd_device="sda", rated_tbw_bytes=100 * 10**12, **SMART
        )
        # 100 TB rated - 50 TB written = 50 TB left at 10 GB/day.
        self.assertAlmostEqual(result["ssd_years_rated_tbw"], 5000 / 365.25)
        self.assertEqual(result["binding_basis"], "rated_tbw")
        self.assertAlmostEqual(
            result["ssd_years_wear_indicator"], result["ssd_years_baseline"]
        )
        prom = result["stores"]["prometheus"]
        self.assertAlmostEqual(
            prom["ssd_years_rated_tbw_without_store"], 50 * 10**12 / (8 * GB) / 365.25
        )
        # Moving loki onto the SSD adds its HDD writes to today's SSD rate.
        loki = result["stores"]["loki"]
        self.assertAlmostEqual(
            loki["ssd_years_rated_tbw_with_store"], 50 * 10**12 / (11 * GB) / 365.25
        )
        self.assertEqual(loki["disposition"], "ELIGIBLE")

    def test_without_rated_tbw_the_wear_indicator_binds(self) -> None:
        t0, t1 = _pair(2, 1)
        result = rate.compare(t0, t1, ssd_device="sda", **SMART)
        self.assertEqual(result["binding_basis"], "wear_indicator")
        self.assertIsNone(result["ssd_years_rated_tbw"])

    def test_rated_tbw_needs_host_bytes(self) -> None:
        t0, t1 = _pair(2, 1)
        with self.assertRaises(ValueError):
            rate.compare(t0, t1, ssd_device="sda", rated_tbw_bytes=100 * 10**12)

    def test_v2_and_v3_mix_keeps_v2_accounting(self) -> None:
        t0, t1 = _pair(2, 1)
        t0 = {k: v for k, v in t0.items() if k != "devices"}
        result = rate.compare(t0, t1, ssd_device="sda", **SMART)
        self.assertEqual(result["stores"]["prometheus"]["bytes_bound"], "upper")
        self.assertNotIn("ssd_bytes", result["stores"]["prometheus"])
        self.assertIsNone(result["host_ssd_bytes_per_day"])

    def test_edited_devices_file_is_rejected(self) -> None:
        t0, t1 = _pair(2, 1)
        receipt = rate.make_receipt(t1, boot_id="a", containers={}, devices={})
        self.assertIn("devices", receipt["sha256"])
        t0 = {
            **t0,
            "receipt": json.dumps(
                rate.make_receipt(t0, boot_id="a", containers={}, devices={})
            ),
        }
        edited = {**t1, "receipt": json.dumps(receipt), "devices": t1["devices"] + " "}
        with self.assertRaises(ValueError):
            rate.compare(t0, edited, ssd_device="sda", **SMART)

    def test_block_roles_follow_sysfs(self) -> None:
        # Real sysfs: /sys/class/block/<name> links into the device tree, a
        # partition sits inside its disk's directory, and dm lists slaves.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            klass = root / "class"
            klass.mkdir()

            def dev(path: str, devno: str, rota: str | None = None) -> Path:
                base = root / "devices" / path
                base.mkdir(parents=True)
                (base / "dev").write_text(devno + "\n")
                if rota is not None:
                    (base / "queue").mkdir()
                    (base / "queue" / "rotational").write_text(rota + "\n")
                (klass / base.name).symlink_to(base)
                return base

            dev("sda", "8:0", rota="0")
            part = dev("sda/sda3", "8:3")
            (part / "partition").write_text("3\n")
            dm = dev("dm-0", "252:0", rota="0")
            (dm / "slaves").mkdir()
            (dm / "slaves" / "sda3").symlink_to(part)
            dev("sdb", "8:16", rota="1")
            roles = rate.block_roles(klass)
        self.assertEqual(
            roles["252:0"], {"name": "dm-0", "disk": "8:0", "rotational": False}
        )
        self.assertEqual(
            roles["8:3"], {"name": "sda3", "disk": "8:0", "rotational": False}
        )
        self.assertEqual(
            roles["8:16"], {"name": "sdb", "disk": "8:16", "rotational": True}
        )


class CliTests(unittest.TestCase):
    def _run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "scripts/operations/storage-write-rate.py", *args],
            cwd=Path(__file__).resolve().parents[3],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_compare_reads_v3_files_and_rated_tbw(self) -> None:
        t0, t1 = _pair(2, 1)
        with tempfile.TemporaryDirectory() as tmp:
            for label, snap in (("t0", t0), ("t1", t1)):
                for key, suffix in {**rate.SUFFIXES, **rate.OPTIONAL}.items():
                    (Path(tmp) / f"{label}{suffix}").write_text(snap[key])
            done = self._run(
                "compare",
                tmp,
                "--smart-used-percent",
                "50",
                "--smart-host-bytes",
                str(50 * 10**12),
                "--rated-tbw-bytes",
                str(100 * 10**12),
            )
        result = json.loads(done.stdout)
        self.assertEqual(result["binding_basis"], "rated_tbw")
        self.assertEqual(result["stores"]["prometheus"]["ssd_bytes"], 2 * GB)

    def test_compare_prints_json_and_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for label, snap in (
                ("t0", _snap(T0, 0, _rows(1))),
                ("t1", _snap(T1, GB, _rows(2))),
            ):
                for key, suffix in rate.SUFFIXES.items():
                    Path(tmp, label + suffix).write_text(snap[key])
            smart = [
                "--smart-used-percent",
                "50",
                "--smart-host-bytes",
                str(50 * 10**12),
            ]
            done = self._run("compare", tmp, *smart)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(
                json.loads(done.stdout)["stores"]["alloy"]["status"], "valid"
            )
            self.assertEqual(self._run("compare", tmp).returncode, 1)
            self.assertEqual(self._run("compare", tmp, "--t1", "absent").returncode, 2)

    def test_cli_rejects_nonfinite_smart_without_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for label, snap in (
                ("t0", _snap(T0, 0, _rows(1))),
                ("t1", _snap(T1, GB, _rows(2))),
            ):
                for key, suffix in rate.SUFFIXES.items():
                    Path(tmp, label + suffix).write_text(snap[key])
            for value in ("nan", "inf", "-1", "101"):
                with self.subTest(value=value):
                    result = self._run(
                        "compare",
                        tmp,
                        "--smart-used-percent",
                        value,
                        "--smart-host-bytes",
                        str(50 * 10**12),
                    )
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
