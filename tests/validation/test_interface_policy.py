"""Behavior tests for scripts/validation/check-interface-policy.py."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location(
    "check_interface_policy", ROOT / "scripts/validation/check-interface-policy.py"
)
checker = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(checker)

SERVICES = {
    "web": {
        "networks": {"edge_net": {}},
        "labels": ["traefik.enable=true", "traefik.http.routers.web.rule=Host(`web`)"],
    },
    "db": {"ports": ["127.0.0.1:5432:5432"]},
}
ROUTERS = {"file/x.yml/api": ["http://host:1"]}


def _row(ident, current="internal-only", **extra):
    row = {"id": ident, "current": current, "target": current, "status": "NO_CHANGE"}
    row.update(extra)
    return row


def _ledger():
    exception = {
        "reason": "r",
        "scope": "loopback",
        "lifetime": "l",
        "alternative": "a",
    }
    return {
        "interfaces": [
            _row("web/internal"),
            _row("db/internal"),
            _row("web/router/web", "lan-traefik-http", auth="sso", a_access="UI"),
            _row("file/x.yml/api", "lan-traefik-http", auth="bearer", a_access="API"),
            _row(
                "db/port/127.0.0.1:5432:5432", "restricted-direct", exception=exception
            ),
        ],
        "handoffs": [{"id": "NET-W02-H01", "owner": "NET-W02"}],
        "flows": [{"id": "FL-01", "interfaces": ["web/router/web"]}],
    }


class InterfacePolicyTests(unittest.TestCase):
    def setUp(self):
        self.found = checker.derive(SERVICES, ROUTERS)

    def test_complete_ledger_passes(self):
        self.assertEqual(checker.check(_ledger(), self.found), [])

    def test_unclassified_and_stale_interfaces_fail(self):
        ledger = _ledger()
        ledger["interfaces"] = [*ledger["interfaces"][1:], _row("gone/internal")]
        errors = checker.check(ledger, self.found)
        self.assertIn("unclassified interface: web/internal", errors)
        self.assertIn("stale interface (not in source): gone/internal", errors)

    def test_duplicate_id_fails(self):
        ledger = _ledger()
        ledger["interfaces"].append(_row("web/internal"))
        self.assertIn(
            "duplicate interface id: web/internal", checker.check(ledger, self.found)
        )

    def test_router_needs_routed_class_auth_and_a_access(self):
        ledger = _ledger()
        ledger["interfaces"][2] = _row("web/router/web")
        errors = checker.check(ledger, self.found)
        self.assertIn(
            "web/router/web: a router needs a routed or inactive class", errors
        )
        self.assertIn("web/router/web: a router needs auth", errors)

    def test_host_port_needs_a_complete_exception(self):
        ledger = _ledger()
        ledger["interfaces"][4]["exception"] = {"reason": "r"}
        errors = checker.check(ledger, self.found)
        self.assertTrue(any("exception lacks" in e for e in errors), errors)

    def test_unknown_class_handoff_and_flow_fail(self):
        ledger = _ledger()
        ledger["interfaces"][0].update(
            current="public", status="HANDOFF", handoff=["NET-W09-H01"]
        )
        ledger["flows"][0]["interfaces"].append("nowhere/internal")
        errors = checker.check(ledger, self.found)
        self.assertIn("web/internal: current class is not in the vocabulary", errors)
        self.assertIn("web/internal: unknown handoff NET-W09-H01", errors)
        self.assertIn("flow FL-01: unknown interface nowhere/internal", errors)

    def test_d_wdb_may_own_a_handoff(self):
        # D-WLAN hands the dev-pg and mng-pg routes to D-WDB.
        ledger = _ledger()
        ledger["handoffs"].append({"id": "D-WLAN-H01", "owner": "D-WDB"})
        self.assertEqual(checker.check(ledger, self.found), [])

    def test_a_access_cannot_wait_on_a_finished_handoff(self):
        # "reachable until NET-W02-H01" is stale once that handoff is done.
        ledger = _ledger()
        ledger["handoffs"][0]["status"] = "done (TSK-0002 E13)"
        ledger["interfaces"][4]["a_access"] = (
            "none intended; reachable until NET-W02-H01"
        )
        self.assertIn(
            "db/port/127.0.0.1:5432:5432: a_access waits on finished handoff "
            "NET-W02-H01",
            checker.check(ledger, self.found),
        )
        ledger["handoffs"][0]["status"] = "open"
        self.assertEqual(checker.check(ledger, self.found), [])

    def test_host_identity_uses_the_canonical_names(self):
        # D11 (llm-wiki v6.11): A = HyHome Windows .22, B = HyHomeLinux Linux .13;
        # the reverse package_alias mapping is retired.
        ledger = _ledger()
        ledger["hosts"] = {"A": "Windows 192.168.0.22", "B": "Linux 192.168.0.13"}
        ledger["host_identity"] = {
            "A": {
                "host_id": "windows-192.168.0.22",
                "ip": "192.168.0.22",
                "os": "Windows",
            },
            "B": {"host_id": "linux-192.168.0.13", "ip": "192.168.0.13", "os": "Linux"},
        }
        self.assertEqual(checker.check(ledger, self.found), [])
        ledger["host_identity"]["B"].update(ip="192.168.0.99")
        ledger["host_identity"]["A"]["package_alias"] = "B"
        errors = checker.check(ledger, self.found)
        self.assertIn("host_identity B: ip 192.168.0.99 is not in hosts.B", errors)
        self.assertIn(
            "host_identity B: must be linux-192.168.0.13 (Linux 192.168.0.13)", errors
        )
        self.assertIn("host_identity A: package_alias is retired (D11)", errors)
        ledger["host_identity"]["A"], ledger["host_identity"]["B"] = (
            ledger["host_identity"]["B"],
            ledger["host_identity"]["A"],
        )
        self.assertIn(
            "host_identity A: must be windows-192.168.0.22 (Windows 192.168.0.22)",
            checker.check(ledger, self.found),
        )
        del ledger["host_identity"]["B"]
        self.assertIn(
            "host_identity: keys must equal the hosts keys",
            checker.check(ledger, self.found),
        )

    def test_client_uses_need_known_interfaces_and_evidence(self):
        ledger = _ledger()
        ledger["clients"] = [
            {
                "id": "CL-1",
                "uses": [
                    {"interface": "web/router/web", "status": "VERIFIED"},
                    {"interface": "nowhere/internal", "status": "MAYBE"},
                ],
            }
        ]
        errors = checker.check(ledger, self.found)
        self.assertIn("client CL-1: VERIFIED needs evidence", errors)
        self.assertIn("client CL-1: unknown interface nowhere/internal", errors)
        self.assertIn("client CL-1: status is not in the vocabulary", errors)

    def test_b_acceptance_probes_every_guarded_lan_port(self):
        # D-WLAN-H02: Windows must see each port HYHOME-LAN-GUARD drops refused.
        import re

        guard = (ROOT / "infra/01-gateway/lan-access/lan-port-guard.sh").read_text()
        ports = re.search(r"^PORTS=\(([0-9 ]+)\)", guard, re.M).group(1).split()
        script = (
            ROOT / "infra/09-platform-ops/service-integration/b-acceptance.ps1"
        ).read_text()
        probed = re.search(r"foreach \(\$p in ([0-9, ]+)\)", script).group(1)
        probed = {p.strip() for p in probed.split(",")}
        self.assertEqual(set(), set(ports) - probed)

    def test_b_acceptance_covers_machine_and_file_routes(self):
        import json

        script = (
            ROOT / "infra/09-platform-ops/service-integration/b-acceptance.ps1"
        ).read_text(encoding="utf-8")
        ledger = json.loads(
            (
                ROOT / "infra/09-platform-ops/service-integration/interface-policy.json"
            ).read_text(encoding="utf-8")
        )
        required = {
            row["id"]
            for row in ledger["interfaces"]
            if row["id"].startswith("file/")
            or row["id"].endswith(
                ("-api", "/storybook-mcp", "/dashboard", "/oauth2-proxy", "/keycloak")
            )
        }
        missing = sorted(i for i in required if f"'{i}'" not in script)
        self.assertEqual(missing, [])

    def test_bindings_need_every_section_and_known_interfaces(self):
        good = {
            "id": "web.search",
            "interfaces": ["web/router/web"],
            "business": {
                "capability": "c",
                "operation": "search",
                "owner": "o",
                "callers": ["x"],
            },
            "deployment": {"kind": "docker", "owner": "o"},
            "endpoints": {"windows-b-lan": "https://web.example/search"},
            "protocol": "HTTP API",
            "auth": {
                "method": "m",
                "secret_ref": "secrets/x.txt",
                "manager": "o",
                "scope": "s",
                "lifecycle": "l",
            },
            "data": {"class": "public", "export": "e", "retention": "r"},
            "execution": {
                "deadline_s": 15,
                "max_calls": "1",
                "idempotency": "i",
                "retry": "r",
                "unknown": "u",
            },
            "operations": {"health": "h", "owner": "o", "revision": "r"},
        }
        ledger = _ledger()
        ledger["bindings"] = [good]
        self.assertEqual(checker.check(ledger, self.found), [])
        bad = dict(
            good,
            id="web",
            interfaces=["nope"],
            deployment={"kind": "cloud", "owner": "o"},
            data={"class": "secret", "export": "e", "retention": "r"},
            endpoints={},
            auth=dict(good["auth"], secret_ref="hunter2"),
        )
        del bad["operations"]
        ledger["bindings"] = [good, bad, good]
        errors = "\n".join(checker.check(ledger, self.found))
        for part in (
            "duplicate binding id: web.search",
            "binding web: id must be",
            "unknown interface nope",
            "deployment kind",
            "data class",
            "needs endpoints",
            "secret_ref",
            "lacks operations",
        ):
            self.assertIn(part, errors)

    def test_canonical_names_keep_stable_identifiers(self):
        # D11: the host rename moves no client, principal or endpoint. The
        # client IDs keep their historical letters; the hosts are canonical.
        import json

        ledger = json.loads((ROOT / checker.LEDGER).read_text(encoding="utf-8"))
        hosts = {c["id"]: c["host"] for c in ledger["clients"]}
        self.assertEqual("A", hosts["CL-HERMES-B"], "active Hermes is on Windows .22")
        self.assertEqual("B", hosts["CL-HERMES-A"], "retired Hermes was on Linux .13")
        self.assertEqual("A", hosts["CL-OPENCLAW-B"])
        self.assertEqual("B", hosts["CL-CLAUDE-A"])
        self.assertEqual(
            ("windows-192.168.0.22", "192.168.0.22"),
            (
                ledger["host_identity"]["A"]["host_id"],
                ledger["host_identity"]["A"]["ip"],
            ),
        )
        self.assertNotIn("b_access", json.dumps(ledger))

    def test_repository_ledger_matches_source(self):
        self.assertEqual(checker.main([]), 0)


if __name__ == "__main__":
    unittest.main()
