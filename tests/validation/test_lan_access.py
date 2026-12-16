"""Checks for the LAN DNS instance and the LAN direct-port guard (POL-0111)."""

import json
import os
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUARD = ROOT / "infra/01-gateway/lan-access/lan-port-guard.sh"
LAN = ROOT / "infra/01-gateway/lan-access"
LEDGER = ROOT / "infra/09-platform-ops/service-integration/interface-policy.json"


def _lan_direct_ports():
    """Published LAN ports of restricted-direct rows, from the ledger IDs."""
    ports = set()
    for row in json.loads(LEDGER.read_text(encoding="utf-8"))["interfaces"]:
        service, kind, *ref = row["id"].split("/", 2)
        if kind != "port" or service == "traefik" or ref[0].startswith("127.0.0.1:"):
            continue
        published = ref[0].split(":${", 1)[1]  # second field: ${NAME:-port}
        ports.add(int(re.search(r":-(\d+)}", published).group(1)))
    return ports


class LanPortGuardTests(unittest.TestCase):
    def _plan(self):
        result = subprocess.run(
            [str(GUARD), "plan"], capture_output=True, text=True, check=True
        )
        return result.stdout.splitlines()

    def test_plan_drops_each_ledger_port_on_the_lan_interface_only(self):
        lines = self._plan()
        planned = {
            int(m.group(1))
            for line in lines
            if (m := re.search(r"--ctorigdstport (\d+) -j DROP$", line))
        }
        self.assertEqual(planned, _lan_direct_ports())
        self.assertIn("iptables -I DOCKER-USER 1 -i enp4s0 -j HYHOME-LAN-GUARD", lines)
        self.assertEqual(lines[-2], "iptables -A HYHOME-LAN-GUARD -j RETURN")
        for line in lines:
            if "-j DROP" in line:
                self.assertIn("--ctorigdst 192.168.0.13", line)
                self.assertIn("--ctstate NEW", line)

    @unittest.skipIf(os.geteuid() == 0, "refusal test needs a non-root user")
    def test_root_modes_refuse_without_root(self):
        result = subprocess.run(
            [str(GUARD), "verify"],
            capture_output=True,
            text=True,
            env={**os.environ, "IPTABLES": "/bin/false"},
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("needs root", result.stderr)

    def test_unknown_mode_is_rejected(self):
        result = subprocess.run(
            [str(GUARD), "open"], capture_output=True, text=True, check=False
        )
        self.assertEqual(result.returncode, 64)


class LanDnsTests(unittest.TestCase):
    def test_lan_instance_answers_only_the_zone(self):
        lines = [
            line.strip()
            for line in (LAN / "dnsmasq-hy-home-lan.conf").read_text().splitlines()
            if line.strip() and not line.startswith("#")
        ]
        self.assertIn("listen-address=192.168.0.13", lines)
        self.assertIn("bind-interfaces", lines)
        self.assertIn("no-resolv", lines)
        self.assertIn("local=/hy.home.arpa/", lines)
        self.assertEqual(
            [line for line in lines if line.startswith("address=")],
            ["address=/hy.home.arpa/192.168.0.13"],
        )
        self.assertFalse([line for line in lines if line.startswith("server=")])

    def test_units_run_the_tracked_configs(self):
        dns = (LAN / "dnsmasq-hy-home-lan.service").read_text()
        guard = (LAN / "hyhome-lan-port-guard.service").read_text()
        self.assertIn("--conf-file=/etc/dnsmasq-hy-home-lan.conf", dns)
        self.assertIn("ExecStart=/usr/local/sbin/lan-port-guard.sh apply", guard)
        self.assertIn("ExecStop=/usr/local/sbin/lan-port-guard.sh rollback", guard)
        self.assertIn("After=docker.service", guard)


if __name__ == "__main__":
    unittest.main()
