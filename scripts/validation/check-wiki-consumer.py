#!/usr/bin/env python3
"""Check the Wiki consumer contract against its schema, the interface ledger and the reused schemas.

The contract names what the independent Wiki consumes from this workspace.
Values that are not decided stay null with an owner; this check refuses a
missing owner, a widened access scope, a reference to a resource that does not
exist, a source or schema version that does not match, and a planned value
presented as confirmed. It reads tracked files only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
BASE = "infra/09-platform-ops/project-registration/wiki-consumer"
CONTRACT = ROOT / BASE / "wiki-consumer.json"
SCHEMA = ROOT / BASE / "contract.schema.json"
LEDGER = ROOT / "infra/09-platform-ops/service-integration/interface-policy.json"
SOURCES = {
    ("buenhyden/blog-data", "dev"),
    ("buenhyden/Project-Template", "dev"),
    ("buenhyden/hy-home.docker", "main"),
    ("buenhyden/hy-home.k8s", "main"),
}
ACCESS = {
    "database": {"read", "write", "migrate"},
    "vector": {"read", "write"},
    "object": {"read", "write"},
    "cache": {"read", "write"},
    "queue": {"enqueue", "consume"},
    "workflow": {"enqueue", "consume"},
    "model": {"embed", "generate"},
    "identity": {"login"},
    "secret": {"secret-read"},
    "telemetry": {"emit"},
}
# Services outside the Docker ledger, each tied to the ledger client that records it.
EXTERNAL = {"external:server-b-ollama": ("CL-OPENCLAW-B", "Ollama")}
RESERVED_COLLECTIONS = {"vault-notes"}
WORK_OWNER = re.compile(r"^(WIKI-0[1-7]|NET-W0[1-4]|@buenhyden)$")
ITEM_ID = re.compile(r"^(wiki-[a-z-]+|WIKI-01-H\d{2}|CL-[A-Z-]+|[a-z]+_seconds)$")


def _slots(doc):
    """Yield (path, slot) for every status slot in the contract."""
    product = doc["product"]
    yield "product.repository", product["repository"]
    yield "product.visibility", product["visibility"]
    yield "product.project_id", product["project_id"]
    yield from doc["operations"].items()
    for res in doc["resources"]:
        yield f"{res['id']}.allocation", res["allocation"]


def _owners(doc):
    yield "product.template", doc["product"]["template"]["owner"]
    for comp in doc["product"]["components"]:
        yield comp["id"], comp["owner"]
    for path, slot in _slots(doc):
        yield path, slot["owner"]
    for res in doc["resources"]:
        yield res["id"], res["owner"]
    for con in doc["consumers"]:
        yield con["client"], con["owner"]
    for item in doc["data_ownership"]:
        yield item["data"], item["owner"]
    for hand in doc["handoffs"]:
        yield hand["id"], hand["producer"]
        yield hand["id"], hand["consumer"]
    for item in doc["backlog"]:
        yield item["work"], item["owner"]


def _under(path, prefix):
    prefix = prefix.rstrip("/")
    return path.rstrip("/") == prefix or path.startswith(prefix + "/")


def _check_reuses(doc, root):
    errors = []
    for item in doc["reuses"]:
        path = root / item["path"]
        if not path.is_file():
            errors.append(f"reuse {item['path']}: file does not exist")
            continue
        found = json.loads(path.read_text(encoding="utf-8")).get("$id")
        if found != item["id"]:
            errors.append(
                f"reuse {item['path']}: version mismatch ({found} != {item['id']})"
            )
    return errors


def _check_slots(doc):
    errors = []
    for where, owner in _owners(doc):
        if not WORK_OWNER.match(owner) and owner not in doc["owners"]:
            errors.append(f"{where}: unknown owner {owner}")
    for path, slot in _slots(doc):
        if slot["status"] == "CONFIRMED" and slot["value"] is None:
            errors.append(f"{path}: CONFIRMED needs a value")
        if slot["status"] != "CONFIRMED" and slot["value"] is not None:
            errors.append(f"{path}: {slot['status']} value presented as existing")
    return errors


PRIVATE_FIELDS = {"revision", "include", "exclude", "tree", "topics", "source_types"}
PRIVATE = (
    ROOT
    / "infra/09-platform-ops/project-registration/wiki-consumer/blog-data.private.json"
)


def _check_private(name, provision):
    """Check the untracked private config only where it exists (server A)."""
    if not PRIVATE.is_file():
        return []
    record = json.loads(PRIVATE.read_text(encoding="utf-8"))
    errors = []
    if record.get("commit") != record.get("revision"):
        errors.append(f"{name}: private config commit differs from its revision")
    if record.get("digest") != provision["listing"]["digest"]:
        errors.append(f"{name}: private config digest differs from the public digest")
    return errors


def _check_sources(doc):
    errors = []
    pairs = [(s["repository"], s["ref"]) for s in doc["sources"]]
    for pair in sorted(set(pairs)):
        if pairs.count(pair) > 1:
            errors.append(f"source {pair[0]}@{pair[1]}: duplicate")
    for pair in sorted(SOURCES - set(pairs)):
        errors.append(f"source {pair[0]}@{pair[1]}: missing or on another ref")
    for pair in sorted(set(pairs) - SOURCES):
        errors.append(f"source {pair[0]}@{pair[1]}: ref does not match the requirement")
    for src in doc["sources"]:
        name = f"source {src['repository']}"
        rights = src["rights"]
        if src["collect"] == "allowed":
            granted = rights["granted_by"] and rights["granted_on"]
            if rights["basis"] != "owner-grant" or not granted:
                errors.append(f"{name}: allowed without a recorded rights grant")
            if src.get("tree", {}).get("truncated"):
                errors.append(f"{name}: allowed on a truncated tree")
        provision = src.get("provision")
        if provision:
            # A private source binds its list by digest; its revision, scope and
            # rules stay in the untracked private config.
            for field in PRIVATE_FIELDS & set(src):
                errors.append(f"{name}: {field} belongs in the private config")
            errors += _check_private(name, provision)
            continue
        if src["repository"] == "buenhyden/blog-data":
            # #1368: blog-data's own manifest, not a hand-written list, decides.
            errors.append(f"{name}: needs its manifest provision")
        excluded = [e["path"] for e in src["exclude"]]
        for sub in src["tree"]["submodules"]:
            if not any(_under(sub, p) for p in excluded):
                errors.append(f"{name}: submodule {sub} is not excluded")
        for inc in src["include"]:
            if any(_under(inc, p) for p in excluded):
                errors.append(f"{name}: include {inc} is excluded")
    return errors


def _check_resources(doc, ledger):
    errors = []
    interfaces = {row["id"] for row in ledger["interfaces"]}
    clients = {c["id"]: c for c in ledger.get("clients", [])}
    project_confirmed = doc["product"]["project_id"]["status"] == "CONFIRMED"
    for res in doc["resources"]:
        service = res["service"]
        if service in EXTERNAL:
            client, word = EXTERNAL[service]
            if word not in str(clients.get(client, {}).get("external", "")):
                errors.append(
                    f"{res['id']}: external service {service} not recorded by {client}"
                )
        elif service not in interfaces:
            errors.append(
                f"{res['id']}: service {service} is not in the interface ledger"
            )
        wider = set(res["access"]) - ACCESS[res["kind"]]
        if wider:
            errors.append(
                f"{res['id']}: access {sorted(wider)} widens the {res['kind']} scope"
            )
        if res["allocation"]["value"] in RESERVED_COLLECTIONS:
            errors.append(
                f"{res['id']}: {res['allocation']['value']} belongs to another owner"
            )
        if res["allocation"]["status"] == "CONFIRMED" and not project_confirmed:
            errors.append(f"{res['id']}: allocation confirmed before the project ID")
    for con in doc["consumers"]:
        if con["client"] not in clients:
            errors.append(f"consumer {con['client']}: not in the ledger clients")
    return errors


def _check_handoffs(doc):
    errors = []
    slots = dict(_slots(doc))
    for hand in doc["handoffs"]:
        if hand["state"] in {"READY", "PRODUCER_READY"} and hand["blocked_by"]:
            errors.append(f"{hand['id']}: {hand['state']} with open blockers")
        if hand["state"].startswith("BLOCKED") and not hand["blocked_by"]:
            errors.append(f"{hand['id']}: {hand['state']} needs blocked_by")
        for ref in hand["blocked_by"]:
            if ref not in slots:
                errors.append(f"{hand['id']}: blocker {ref} is not a contract slot")
            elif slots[ref]["status"] == "CONFIRMED":
                errors.append(f"{hand['id']}: blocker {ref} is already confirmed")
    known = (
        {r["id"] for r in doc["resources"]}
        | {h["id"] for h in doc["handoffs"]}
        | set(doc["operations"])
        | {c["client"] for c in doc["consumers"]}
    )
    for item in doc["backlog"]:
        for ref in item["takes"]:
            if ITEM_ID.match(ref) and ref not in known:
                errors.append(f"backlog {item['work']}: unknown item {ref}")
    return errors


def check(doc: dict, schema: dict, ledger: dict, root: Path = ROOT) -> list[str]:
    """Return every violation; an empty list means the contract holds."""
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [
        f"schema: {'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
        for e in validator.iter_errors(doc)
    ]
    if errors:
        return errors
    return (
        _check_reuses(doc, root)
        + _check_slots(doc)
        + _check_sources(doc)
        + _check_resources(doc, ledger)
        + _check_handoffs(doc)
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("contract", nargs="?", type=Path, default=CONTRACT)
    args = parser.parse_args(argv)
    doc = json.loads(args.contract.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    errors = check(doc, schema, ledger)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        print(f"wiki consumer: violations={len(errors)}")
        return 1
    counts = {}
    for _, slot in _slots(doc):
        counts[slot["status"]] = counts.get(slot["status"], 0) + 1
    allowed = sum(s["collect"] == "allowed" for s in doc["sources"])
    print(
        f"wiki consumer: sources={len(doc['sources'])} allowed={allowed} "
        f"resources={len(doc['resources'])} "
        + " ".join(f"{k.lower()}={v}" for k, v in sorted(counts.items()))
        + f" handoffs={len(doc['handoffs'])} violations=0"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
