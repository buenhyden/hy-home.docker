#!/usr/bin/env python3
"""Join the root Compose closure and Traefik file routes with the interface policy ledger.

Every derived interface (one internal row per service, each Traefik router,
each host publication, each file-provider router) must have exactly one
ledger row, and every ledger row must still exist in source. The check reads
tracked source only: no dotenv, no interpolation, no Docker.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

LEDGER = PurePosixPath(
    "infra/09-platform-ops/service-integration/interface-policy.json"
)
DYNAMIC = PurePosixPath("infra/01-gateway/traefik/dynamic")
CLASSES = {
    "internal-only",
    "lan-traefik-http",
    "lan-traefik-tcp-udp",
    "restricted-direct",
    "inactive-optional",
    "excluded-docs-only",
}
STATUSES = {"NO_CHANGE", "NOT_RUN", "HANDOFF", "BLOCKED"}
ROUTED = {"lan-traefik-http", "lan-traefik-tcp-udp", "inactive-optional"}
OWNERS = {"NET-W02", "NET-W03", "NET-W04", "D-CLIENT", "D-N8N", "D-OBS", "D-WDB"}
CLIENT_STATUSES = {
    "VERIFIED",
    "UNSUPPORTED",
    "IMPLEMENTED_UNVERIFIED",
    "NOT_RUN",
    "BLOCKED",
}
ROUTER_LABEL = re.compile(r"traefik\.(http|tcp|udp)\.routers\.([^.]+)\.rule$")
EXCEPTION_KEYS = {"reason", "scope", "lifetime", "alternative"}
# The owner's canonical host names (decision of 2026-12-22, replacing D11).
CANONICAL_HOSTS = {
    "A": ("linux-192.168.0.13", "Linux", "192.168.0.13"),
    "B": ("windows-192.168.0.22", "Windows", "192.168.0.22"),
}
# service_id + operation bindings (v4 §5.1): one versioned record per operation
# a product calls, resolving to endpoint profiles by caller environment.
BINDING_ID = re.compile(r"[a-z0-9-]+\.[a-z0-9_-]+")
BINDING_SECTIONS = {
    "business": {"capability", "operation", "owner", "callers"},
    "deployment": {"kind", "owner"},
    "auth": {"method", "secret_ref", "manager", "scope", "lifecycle"},
    "data": {"class", "export", "retention"},
    "execution": {"deadline_s", "max_calls", "idempotency", "retry", "unknown"},
    "operations": {"health", "owner", "revision"},
}
DEPLOYMENT_KINDS = {"docker", "k8s", "host", "external"}
DATA_CLASSES = {"public", "internal", "sensitive"}
# A secret is named by its file or owner reference, never given as a value.
SECRET_REF = re.compile(r"(secrets/\S+( \(.*\))?|external:\S.*|none(\b.*)?)")


def _labels(service):
    value = service.get("labels") or {}
    if isinstance(value, list):
        return dict(item.split("=", 1) for item in value)
    return dict(value)


def _port_ref(port):
    if isinstance(port, str):
        return port
    return f"{port.get('host_ip', '')}:{port.get('published', '')}:{port.get('target', '')}"


def root_services(root: Path) -> dict:
    """Return the root include closure services as parsed from tracked source."""
    from scripts.lib.document_governance.operations_catalog import (
        _ComposeLoader,
        read_bounded_regular,
    )
    from scripts.lib.supply_chain.latest_version_gate import expected_from_root

    expected, evidence = expected_from_root(root)
    services = {}
    for item in evidence["input_files"]:
        raw = read_bounded_regular(root, PurePosixPath(item["path"]))
        document = yaml.load(raw, Loader=_ComposeLoader) or {}
        services.update(document.get("services", {}))
    if set(services) != set(expected):
        raise SystemExit("root closure membership mismatch")
    return services


def file_routers(root: Path) -> dict:
    """Return file-provider routers as `file/<file>/<router>` -> upstream servers."""
    routers = {}
    for path in sorted((root / DYNAMIC).glob("*.y*ml")):
        document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for protocol in ("http", "tcp", "udp"):
            section = document.get(protocol) or {}
            services = section.get("services") or {}
            for name, router in (section.get("routers") or {}).items():
                target = (services.get(router.get("service", "")) or {}).get(
                    "loadBalancer", {}
                )
                upstream = [
                    s.get("url") or s.get("address") for s in target.get("servers", [])
                ]
                routers[f"file/{path.name}/{name}"] = upstream
    return routers


def derive(services: dict, routers: dict) -> dict:
    """Return every interface ID with its kind and the facts the rules need."""
    found = {}
    for name, service in services.items():
        found[f"{name}/internal"] = {"kind": "internal"}
        for label in _labels(service):
            match = ROUTER_LABEL.match(label)
            if match:
                found[f"{name}/router/{match[2]}"] = {
                    "kind": "router",
                    "protocol": match[1],
                }
        for port in service.get("ports", []) or []:
            found[f"{name}/port/{_port_ref(port)}"] = {"kind": "host-port"}
    for ident, upstream in routers.items():
        found[ident] = {"kind": "file-router", "upstream": upstream}
    return found


def check(ledger: dict, found: dict) -> list[str]:
    """Return every violation of the ledger against the derived interfaces."""
    errors = []
    rows = ledger.get("interfaces", [])
    ids = [row.get("id") for row in rows]
    for ident in sorted({i for i in ids if ids.count(i) > 1}):
        errors.append(f"duplicate interface id: {ident}")
    declared = set(ids)
    for ident in sorted(set(found) - declared):
        errors.append(f"unclassified interface: {ident}")
    for ident in sorted(declared - set(found)):
        errors.append(f"stale interface (not in source): {ident}")
    handoffs = {h.get("id") for h in ledger.get("handoffs", [])}
    finished = {
        h.get("id")
        for h in ledger.get("handoffs", [])
        if str(h.get("status", "")).startswith(("done", "closed"))
    }
    for row in rows:
        ident = row.get("id")
        for field in ("current", "target"):
            if row.get(field) not in CLASSES:
                errors.append(f"{ident}: {field} class is not in the vocabulary")
        if row.get("status") not in STATUSES:
            errors.append(f"{ident}: status is not in the vocabulary")
        if row.get("status") in {"HANDOFF", "BLOCKED"} and not row.get("handoff"):
            errors.append(f"{ident}: {row.get('status')} needs a handoff")
        for ref in row.get("handoff", []):
            if ref not in handoffs:
                errors.append(f"{ident}: unknown handoff {ref}")
        # "reachable until <handoff>" goes stale once that handoff is finished.
        for ref in re.findall(r"until ([A-Z][A-Z0-9-]+-H\d+)", row.get("b_access", "")):
            if ref in finished:
                errors.append(f"{ident}: b_access waits on finished handoff {ref}")
        fact = found.get(ident)
        if fact is None:
            continue
        if fact["kind"] in {"router", "file-router"}:
            if row.get("current") not in ROUTED:
                errors.append(f"{ident}: a router needs a routed or inactive class")
            for field in ("auth", "b_access"):
                if not row.get(field):
                    errors.append(f"{ident}: a router needs {field}")
        if fact["kind"] == "host-port" and not ident.startswith("traefik/"):
            if row.get("current") != "restricted-direct":
                errors.append(f"{ident}: a host publication must be restricted-direct")
            exception = row.get("exception") or {}
            missing = EXCEPTION_KEYS - {k for k, v in exception.items() if v}
            if missing:
                errors.append(
                    f"{ident}: direct-access exception lacks {sorted(missing)}"
                )
    for flow in ledger.get("flows", []):
        for ref in flow.get("interfaces", []):
            if ref not in declared:
                errors.append(f"flow {flow.get('id')}: unknown interface {ref}")
    for client in ledger.get("clients", []):
        cid = client.get("id")
        for use in client.get("uses", []):
            if use.get("interface") not in declared:
                errors.append(f"client {cid}: unknown interface {use.get('interface')}")
            if use.get("status") not in CLIENT_STATUSES:
                errors.append(f"client {cid}: status is not in the vocabulary")
            if use.get("status") == "VERIFIED" and not use.get("evidence"):
                errors.append(f"client {cid}: VERIFIED needs evidence")
    errors.extend(check_bindings(ledger.get("bindings", []), declared))
    hosts, identity = ledger.get("hosts", {}), ledger.get("host_identity")
    if identity is not None:
        # The owner's names are canonical (2026-12-22): A = HyHomeLinux Linux
        # .13 and B = HyHome Windows .22; IP and OS stay the stable identity
        # and the reverse package_alias mapping is retired.
        if set(identity) != set(hosts):
            errors.append("host_identity: keys must equal the hosts keys")
        for key, row in identity.items():
            if row.get("ip", "") not in hosts.get(key, ""):
                errors.append(
                    f"host_identity {key}: ip {row.get('ip')} is not in hosts.{key}"
                )
            if "package_alias" in row:
                errors.append(f"host_identity {key}: package_alias is retired")
            want = CANONICAL_HOSTS.get(key)
            if want and (row.get("host_id"), row.get("os"), row.get("ip")) != want:
                errors.append(
                    f"host_identity {key}: must be {want[0]} ({want[1]} {want[2]})"
                )
    for handoff in ledger.get("handoffs", []):
        if handoff.get("owner") not in OWNERS:
            errors.append(
                f"handoff {handoff.get('id')}: owner must be one of {sorted(OWNERS)}"
            )
    return errors


def check_bindings(bindings: list, declared: set) -> list[str]:
    """Each binding names known interfaces and carries every contract section."""
    errors = []
    ids = [b.get("id") for b in bindings]
    for ident in sorted({i for i in ids if ids.count(i) > 1}):
        errors.append(f"duplicate binding id: {ident}")
    for b in bindings:
        bid = b.get("id")
        if not BINDING_ID.fullmatch(str(bid)):
            errors.append(f"binding {bid}: id must be <service_id>.<operation>")
        for ref in b.get("interfaces", []):
            if ref not in declared:
                errors.append(f"binding {bid}: unknown interface {ref}")
        if not b.get("endpoints") or not all(b["endpoints"].values()):
            errors.append(f"binding {bid}: needs endpoints by caller profile")
        if not b.get("protocol"):
            errors.append(f"binding {bid}: needs protocol")
        for section, keys in BINDING_SECTIONS.items():
            value = b.get(section)
            if not isinstance(value, dict):
                errors.append(f"binding {bid}: lacks {section}")
                continue
            missing = sorted(
                k for k in keys if value.get(k) in (None, "", []) and k != "deadline_s"
            )
            if "deadline_s" in keys and "deadline_s" not in value:
                missing.append("deadline_s")
            if missing:
                errors.append(f"binding {bid}: {section} lacks {missing}")
        if b.get("deployment", {}).get("kind") not in DEPLOYMENT_KINDS:
            errors.append(
                f"binding {bid}: deployment kind must be one of {sorted(DEPLOYMENT_KINDS)}"
            )
        if b.get("data", {}).get("class") not in DATA_CLASSES:
            errors.append(
                f"binding {bid}: data class must be one of {sorted(DATA_CLASSES)}"
            )
        ref = str(b.get("auth", {}).get("secret_ref", ""))
        if ref and not SECRET_REF.fullmatch(ref):
            errors.append(
                f"binding {bid}: secret_ref must be a secrets/ path, external:<owner> or none"
            )
    return errors


def report(ledger: dict, found: dict) -> str:
    """Return the joined interface policy table as Markdown."""
    lines = [
        "| ID | Kind | Current | Target | Consumers | Auth | B access | Status | Handoff |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in sorted(ledger.get("interfaces", []), key=lambda r: r["id"]):
        cells = [
            row["id"],
            found.get(row["id"], {}).get("kind", "stale"),
            row.get("current", ""),
            row.get("target", ""),
            ", ".join(row.get("consumers", [])),
            row.get("auth", ""),
            row.get("b_access", ""),
            row.get("status", ""),
            ", ".join(row.get("handoff", [])),
        ]
        lines.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--report", action="store_true", help="print the joined policy table"
    )
    args = parser.parse_args(argv)
    ledger = json.loads((ROOT / LEDGER).read_text(encoding="utf-8"))
    found = derive(root_services(ROOT), file_routers(ROOT))
    if args.report:
        print(report(ledger, found))
    errors = check(ledger, found)
    for error in errors:
        print(error, file=sys.stderr)
    kinds = {}
    for fact in found.values():
        kinds[fact["kind"]] = kinds.get(fact["kind"], 0) + 1
    services = len({i.split("/")[0] for i in found if not i.startswith("file/")})
    print(
        f"interface policy: services={services} interfaces={len(found)} "
        + " ".join(f"{k}={v}" for k, v in sorted(kinds.items()))
        + f" violations={len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
