"""SMART state of the host disks, and what of the host journal may leave the host."""

import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
OBS = ROOT / "infra/06-observability"
SPEC = importlib.util.spec_from_file_location(
    "smart_metrics", OBS / "host-metrics/smart_metrics.py"
)
smart = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(smart)


def row(number, name, raw):
    return {"id": number, "name": name, "raw": {"value": raw}}


SSD = {
    "model_name": 'Synthetic "SSD"',
    "serial_number": "SECRET-SERIAL",
    "smart_status": {"passed": True},
    "temperature": {"current": 31},
    "ata_smart_attributes": {
        "table": [
            row(5, "Reallocate_NAND_Blk_Cnt", 2),
            row(9, "Power_On_Hours", 4000),
            row(202, "Percent_Lifetime_Remain", 17),
        ]
    },
}
HDD = {
    "model_name": "Synthetic HDD",
    "smart_status": {"passed": False},
    "ata_smart_attributes": {
        "table": [row(197, "Current_Pending_Sector", 8), row(202, "Other", 5)]
    },
}


class SmartTests(unittest.TestCase):
    def write(self, disks):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "hyhome_smart.prom"
            with (
                mock.patch.object(smart, "disks", return_value=list(disks)),
                mock.patch.object(smart, "read", side_effect=lambda d: disks[d]),
            ):
                code = smart.main(str(target))
            self.assertLessEqual(len(list(Path(folder).iterdir())), 1, "no leftovers")
            return code, target.read_text("utf-8") if target.exists() else None

    def test_the_disks_become_one_file(self):
        code, text = self.write({"sda": SSD, "sdb": HDD, "sdc": {"smartctl": {}}})
        self.assertEqual(0, code)
        ssd = '{device="sda",model="Synthetic SSD"}'
        hdd = '{device="sdb",model="Synthetic HDD"}'
        for line in (
            f"hyhome_smart_healthy{ssd} 1",
            f"hyhome_smart_healthy{hdd} 0",
            f"hyhome_smart_temperature_celsius{ssd} 31",
            f"hyhome_smart_reallocated_sectors{ssd} 2",
            f"hyhome_smart_life_used_percent{ssd} 17",
            f"hyhome_smart_pending_sectors{hdd} 8",
        ):
            self.assertIn(line + "\n", text)
        self.assertNotIn("sdc", text)
        self.assertNotIn("SECRET-SERIAL", text)
        self.assertNotIn(f"hyhome_smart_life_used_percent{hdd}", text)
        self.assertRegex(text, r"\nhyhome_smart_last_run_timestamp_seconds \d+\n$")

    def test_one_broken_disk_hides_no_other(self):
        def read(disk):
            if disk == "sdb":
                raise smart.subprocess.TimeoutExpired("smartctl", 60)
            return SSD

        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "out.prom"
            with (
                mock.patch.object(smart, "disks", return_value=["sda", "sdb"]),
                mock.patch.object(smart, "read", side_effect=read),
            ):
                self.assertEqual(0, smart.main(str(target)))
            text = target.read_text("utf-8")
            self.assertEqual(0o644, target.stat().st_mode & 0o777)
        self.assertIn('device="sda"', text)
        self.assertNotIn("sdb", text)

    def test_a_model_name_cannot_add_a_line(self):
        [first, *_] = smart.samples("sda", {**SSD, "model_name": 'a"\nup 0\\'})
        self.assertEqual('device="sda",model="aup 0"', first[2])

    def test_without_an_answer_the_old_file_stays(self):
        self.assertEqual((1, None), self.write({"sda": {"smartctl": {}}}))

    def test_root_runs_only_the_installed_copy(self):
        unit = (OBS / "host-metrics/hyhome-smart.service").read_text("utf-8")
        [command] = re.findall(r"^ExecStart=(.*)$", unit, re.MULTILINE)
        self.assertEqual("/usr/local/libexec/hyhome/smart_metrics.py", command)
        folder = str(Path(smart.TARGET).parent)
        self.assertIn(f"\nReadWritePaths={folder}\n", unit)


class JournalTests(unittest.TestCase):
    """The relabel rules, as Alloy applies them: in order, each a full match."""

    def setUp(self):
        text = (OBS / "alloy/config/config.home.alloy").read_text("utf-8")
        block = text[text.index('loki.relabel "journal"') :]
        block = block[: block.index("\n}\n")]
        self.rules = []
        for rule in re.findall(r"  rule \{\n(.*?)\n  \}", block, re.DOTALL):
            found = dict(re.findall(r"(\w+)\s+= (.*)", rule))
            if found.get("action") in ('"drop"', '"keep"'):
                self.rules.append(
                    (
                        json.loads(found["action"]),
                        json.loads(found["source_labels"]),
                        json.loads(found["regex"]),
                    )
                )

    def kept(self, **fields):
        for action, labels, regex in self.rules:
            value = ";".join(
                fields.get(x.removeprefix("__journal_"), "") for x in labels
            )
            if bool(re.fullmatch(regex, value)) != (action == "keep"):
                return False
        return True

    def test_problems_and_the_own_units_reach_loki(self):
        self.assertEqual(5, len(self.rules))
        self.assertTrue(self.kept(priority="4", syslog_identifier="kernel"))
        own = {"_systemd_unit": "hyhome-backup.service"}
        self.assertTrue(self.kept(priority="6", **own))
        self.assertFalse(self.kept(priority="7", **own))
        self.assertFalse(self.kept(priority="6", _systemd_unit="cron.service"))
        failed = {"syslog_identifier": "systemd", "unit": "hyhome-backup.service"}
        self.assertTrue(self.kept(priority="3", _systemd_unit="init.scope", **failed))

    def test_lines_that_can_hold_a_command_stay_on_the_host(self):
        for fields in (
            {"syslog_identifier": "sudo"},
            {"syslog_identifier": "sudo-rs"},
            {"syslog_identifier": "sudoedit"},
            {"syslog_identifier": "su"},
            {"syslog_identifier": "pkexec"},
            {"syslog_identifier": "anything", "syslog_facility": "10"},
            {"syslog_identifier": "sshd-session", "syslog_facility": "4"},
            {"syslog_identifier": "systemd", "unit": "run-p12-i34.service"},
            {"_systemd_unit": "run-p12-i34.service"},
            {"_systemd_unit": "user@1000.service"},
            {"_systemd_unit": "x.service", "_systemd_user_unit": "app.service"},
        ):
            for priority in "0345":
                self.assertFalse(self.kept(priority=priority, **fields), fields)

    def test_the_dashboard_uses_known_datasources(self):
        path = OBS / "grafana/dashboards/Infrastructure/host-health.json"
        board = json.loads(path.read_text("utf-8"))
        used = {p["datasource"]["uid"] for p in board["panels"]}
        self.assertEqual({"Prometheus", "Loki"}, used)


if __name__ == "__main__":
    unittest.main()
