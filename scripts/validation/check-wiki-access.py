#!/usr/bin/env python3
"""Check the Wiki access policy and the retrieval response contract.

The access policy is refused when a machine route accepts a browser SSO
session, when a server B (Windows .22) principal can reach an A-only route or
change anything but the files of the library, when a caller of the library may do
anything else or runs on server A, when a route names a right the Wiki does not have,
when anyone but the provisioner on server A (Linux .13) can manage a store, when a machine
credential lacks its lifetime, rotation or revocation, when a Qdrant grant
names a wildcard, vault-notes or an over-long lifetime, when a database grant
names the owner or an unknown role, and when an OpenBao policy is missing, can
write, uses a wildcard, or holds any path block, duplicate or statement beyond
the exact data and metadata paths its declared stores need: every block is
parsed, not only those under the project namespace (v6.1 LOCAL-D01). Retrieval
responses are refused when their status, answer, evidence, cache use and
generation call disagree, or when a span or a resolved time range is reversed.
It reads tracked files only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "infra/09-platform-ops/project-registration/wiki-consumer"
POLICIES = ROOT / "infra/03-security/openbao/config/policies"
PG_MANIFEST = ROOT / "infra/04-data/dev-db/pg/provision/hy-home-llm-wiki.json"
QDRANT_SPEC = ROOT / "infra/04-data/qdrant/provision/hy-home-llm-wiki.json"
LEDGER = ROOT / "infra/09-platform-ops/service-integration/interface-policy.json"
MAX_CLIENT_DAYS = 90
READ_ONLY = {"read"}
# The rights of the Wiki (its access.py) that may be planned here. An unknown name would
# grant nothing there, and a check that looks for a renamed one would pass in silence.
# answer:external is left out on purpose: it spends money at other companies.
WIKI_RIGHTS = {
    "source:read",
    "source:register",
    "source:approve",
    "source:revoke",
    "job:submit",
    "job:read",
    "job:cancel",
    "evidence:read",
    "document:add",
    "document:remove",
    "page:propose",
    "page:review",
}
# Server B reads. One route changes the library: it adds files and links, and replaces
# or deletes a file. Its caller holds the library rights alone, so no bearer of server B
# can both read and change. A caller that may remove may also add.
SERVER_B_RIGHTS = {"evidence:read"}
LIBRARY_RIGHTS = {"document:add", "document:remove"}
LIBRARY_METHODS = {"GET", "POST", "PUT", "DELETE"}
LIBRARY_CALLERS = (
    ({"document:add"}, {"library": ["add"]}),
    (LIBRARY_RIGHTS, {"library": ["add", "remove"]}),
)
SERVER_B_PATHS = {
    "/",
    "/mcp",
    "/v1/search",
    "/v1/related",
    "/v1/evidence",
    "/v1/library",
}
READ_TOOLS = {
    "wiki_search",
    "wiki_evidence",
    "wiki_pages",
    "wiki_page",
    "wiki_relations",
    "wiki_source_changes",
}
HOSTS = {"A", "B"}


def check_access(
    policy: dict, pg: dict, qdrant: dict, ledger: dict, policies: Path = POLICIES
) -> list[str]:
    errors = []
    routes = {r["id"]: r for r in policy["routes"]}
    clients = {c["id"]: c.get("host") for c in ledger.get("clients", [])}
    max_hours = policy["token_rules"]["qdrant"]["max_ttl_hours"]
    for route in policy["routes"]:
        if not route["from"] or not set(route["from"]) <= HOSTS:
            errors.append(f"route {route['id']}: from must be A or B")
        if "B" in route["from"] and set(route["paths"]) - SERVER_B_PATHS:
            errors.append(
                f"route {route['id']}: server B gets only the paths {sorted(SERVER_B_PATHS)}"
            )
        if route["kind"] == "machine" and route["auth"] != "bearer":
            errors.append(
                f"route {route['id']}: a machine route needs a bearer, not a browser session"
            )
        if unknown := set(route["scopes"]) - WIKI_RIGHTS:
            errors.append(f"route {route['id']}: unknown rights {sorted(unknown)}")
        if "/v1/library" in route["paths"] or LIBRARY_RIGHTS & set(route["scopes"]):
            if (
                route["paths"] != ["/v1/library"]
                or route["from"] != ["B"]
                or set(route["scopes"]) != LIBRARY_RIGHTS
                or (route["kind"], route["auth"]) != ("machine", "bearer")
                or not set(route["methods"]) <= LIBRARY_METHODS
            ):
                errors.append(
                    f"route {route['id']}: the library rights need the library route, server"
                    " B, a bearer and GET, POST, PUT or DELETE, and no other right"
                )
        elif "B" in route["from"] and set(route["scopes"]) - SERVER_B_RIGHTS:
            errors.append(f"route {route['id']}: server B gets only evidence:read")
    for p in policy["principals"]:
        name = f"principal {p['id']}"
        grants = p["grants"]
        if not p["hosts"] or not set(p["hosts"]) <= HOSTS:
            errors.append(f"{name}: hosts must be A or B")
        if "B" in p["hosts"] and p.get("stores"):
            errors.append(f"{name}: a server B principal holds no store")
        for route_id in p["routes"]:
            route = routes.get(route_id)
            if route is None:
                errors.append(f"{name}: unknown route {route_id}")
                continue
            if not set(p["hosts"]) <= set(route["from"]):
                errors.append(
                    f"{name}: route {route_id} is not open to {sorted(set(p['hosts']) - set(route['from']))}"
                )
            if route["auth"] != p["auth"]:
                errors.append(
                    f"{name}: route {route_id} needs {route['auth']}, not {p['auth']}"
                )
        allowed_scopes = {
            s for r in p["routes"] if r in routes for s in routes[r]["scopes"]
        }
        if not set(p["scopes"]) <= allowed_scopes:
            errors.append(
                f"{name}: scopes {sorted(set(p['scopes']) - allowed_scopes)} exceed its routes"
            )
        if set(p["scopes"]) & LIBRARY_RIGHTS or "library" in grants:
            if (set(p["scopes"]), grants) not in LIBRARY_CALLERS:
                errors.append(
                    f"{name}: the library rights are add, or add and remove, and"
                    " nothing else"
                )
        elif "B" in p["hosts"] and any(set(a) - READ_ONLY for a in grants.values()):
            errors.append(f"{name}: a server B principal may only read")
        if any("manage" in a for a in grants.values()) and (
            p["id"] != "provisioner" or p["hosts"] != ["A"]
        ):
            errors.append(f"{name}: only the provisioner on server A may manage")
        if p["kind"] == "machine":
            if p.get("client") and p["client"] not in clients:
                errors.append(f"{name}: client {p['client']} is not in the ledger")
            elif p.get("client") and clients[p["client"]] not in p["hosts"]:
                errors.append(
                    f"{name}: client {p['client']} is on {clients[p['client']]}"
                )
            cred = p.get("credential") or {}
            for key in ("ref", "rotation", "revocation"):
                if not cred.get(key):
                    errors.append(f"{name}: credential lacks {key}")
            if not 0 < cred.get("ttl_days", 0) <= MAX_CLIENT_DAYS:
                errors.append(
                    f"{name}: credential lifetime must be 1 to {MAX_CLIENT_DAYS} days"
                )
        if p["kind"] in ("service", "migration-job"):
            hcl = policies / f"{p['policy']}.hcl"
            if not hcl.is_file():
                errors.append(f"{name}: OpenBao policy {p['policy']} does not exist")
            else:
                text = hcl.read_text(encoding="utf-8")
                caps = set(
                    re.findall(
                        r'"(\w+)"',
                        " ".join(re.findall(r"capabilities\s*=\s*\[([^\]]*)\]", text)),
                    )
                )
                if caps - READ_ONLY:
                    errors.append(
                        f"{name}: OpenBao policy {p['policy']} grants {sorted(caps - READ_ONLY)}"
                    )
                if "*" in text or "+" in re.sub(r"#.*", "", text):
                    errors.append(
                        f"{name}: OpenBao policy {p['policy']} uses a wildcard"
                    )
                items = _policy_items(text, policy["project_id"])
                expected = _expected_items(p)
                errors += _policy_blocks(
                    f"{name}: OpenBao policy {p['policy']}",
                    text,
                    _expected_paths(policy["project_id"], expected),
                )
                if items != expected:
                    errors.append(
                        f"{name}: OpenBao policy {p['policy']} reads {sorted(items)}"
                        f" but its declared stores need {sorted(expected)}"
                    )
            stores = p.get("stores", {})
            role = stores.get("pg_role")
            allowed_roles = (
                {"migrator"} if p["kind"] == "migration-job" else {"runtime", "reader"}
            )
            if role not in pg["roles"] or role not in allowed_roles:
                errors.append(
                    f"{name}: database role {role} is not allowed for a {p['kind']}"
                )
            if p["kind"] == "migration-job":
                if stores.get("qdrant"):
                    errors.append(f"{name}: a migration job gets no Qdrant token")
                continue
            q = stores.get("qdrant") or {}
            target = {"alias": qdrant["alias"], "collection": qdrant["collection"]}.get(
                q.get("name")
            )
            if (
                target is None
                or target in policy["token_rules"]["qdrant"]["forbidden_collections"]
            ):
                errors.append(
                    f"{name}: Qdrant grant needs the Wiki alias or generation collection"
                )
            if (q.get("name"), q.get("access")) not in {
                ("alias", "r"),
                ("collection", "rw"),
            }:
                errors.append(
                    f"{name}: readers get r on the alias and collectors rw on the collection"
                )
            if not 0 < q.get("max_ttl_hours", 0) <= max_hours:
                errors.append(
                    f"{name}: Qdrant token lifetime must be 1 to {max_hours} hours"
                )
    errors += _check_handoffs(policy)
    if not policy["token_rules"]["qdrant"]["exp_required"]:
        errors.append("token rules: Qdrant tokens must carry exp")
    rules = policy["token_rules"]["qdrant"]
    if rules.get("access_claim_required") is not True:
        errors.append("token rules: Qdrant tokens must carry an explicit access claim")
    if not {"manage", "create_collection", "alias"} <= set(
        rules.get("app_forbidden_grants", [])
    ):
        errors.append(
            "token rules: the app never gets manage, create-collection or alias"
        )
    return errors


def _check_handoffs(policy: dict) -> list[str]:
    """What is handed to server B must be what the routes and principals allow."""
    errors = []
    open_to_b = {r["id"] for r in policy["routes"] if "B" in r["from"]}
    if set(policy["handoffs"]["NET-W02"]["from_B"]) != open_to_b:
        errors.append(
            f"handoff NET-W02: from_B differs from the routes {sorted(open_to_b)}"
        )
    holders = {p["client"]: p for p in policy["principals"] if p.get("client")}
    for item in policy["handoffs"]["NET-W03"]:
        name = f"handoff {item['client']}"
        holder = holders.get(item["client"], {})
        if set(item["scopes"]) != set(holder.get("scopes", [])):
            errors.append(f"{name}: scopes differ from its principal")
        if beyond := set(item["tools"]) - READ_TOOLS:
            errors.append(f"{name}: tools beyond reading {sorted(beyond)}")
    return errors


def _policy_items(text: str, project: str) -> set[str]:
    """Return the project KV items a policy reads; data and metadata must pair."""
    found = re.findall(
        r'path "secret/(data|metadata)/projects/' + re.escape(project) + r'/([^"]+)"',
        text,
    )
    data = {item for kind, item in found if kind == "data"}
    meta = {item for kind, item in found if kind == "metadata"}
    return data if data == meta else data | {f"{i} (unpaired)" for i in data ^ meta}


_BLOCK = re.compile(
    r'path\s+"([^"]*)"\s*\{\s*capabilities\s*=\s*\[([^\]]*)\]\s*\}', re.S
)


def _expected_paths(project: str, items: set[str]) -> set[str]:
    return {
        f"secret/{kind}/projects/{project}/{item}"
        for item in items
        for kind in ("data", "metadata")
    }


def _policy_blocks(label: str, text: str, allowed: set[str]) -> list[str]:
    """Parse every path block and refuse anything beyond the exact allowed set."""
    errors = []
    body = re.sub(r"#[^\n]*", "", text)
    paths = [path for path, _ in _BLOCK.findall(body)]
    if _BLOCK.sub("", body).strip():
        errors.append(f"{label} has content outside path blocks")
    for path in sorted({p for p in paths if paths.count(p) > 1}):
        errors.append(f"{label} has a duplicate path {path}")
    for path in sorted(set(paths) - allowed):
        errors.append(f"{label} has path {path} outside its declared paths")
    return errors


def _expected_items(principal: dict) -> set[str]:
    """Return the KV items a principal's declared stores require."""
    stores = principal.get("stores", {})
    items = {f"db-{stores['pg_role']}"} if stores.get("pg_role") else set()
    access = (stores.get("qdrant") or {}).get("access")
    items |= {"r": {"qdrant-reader"}, "rw": {"qdrant-collector"}}.get(access, set())
    return items


def _time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def check_retrieval(response: dict, schema: dict) -> list[str]:
    errors = [
        e.message
        for e in Draft202012Validator(
            schema, format_checker=FormatChecker()
        ).iter_errors(response)
    ]
    if errors:
        return [f"schema: {e}" for e in errors]
    status, evidence = response["status"], response["evidence"]
    if status == "ANSWERED":
        if not evidence:
            errors.append("ANSWERED needs evidence")
        if not response["answer"] or not response["generation_called"]:
            errors.append("ANSWERED needs an answer from a generation call")
    else:
        if response["answer"] is not None:
            errors.append(f"{status} must not answer")
        if response["generation_called"]:
            errors.append(f"{status} must not call generation")
        if evidence:
            errors.append(f"{status} must not return evidence")
        if response["served_from_cache"]:
            errors.append(f"{status} must not serve a cache")
    if (
        status == "TIME_SCOPE_UNRESOLVED"
        and response["time_scope"]["resolved"] is not None
    ):
        errors.append("TIME_SCOPE_UNRESOLVED has no resolved range")
    resolved = response["time_scope"]["resolved"]
    if resolved and _time(resolved["from"]) > _time(resolved["to"]):
        errors.append("time_scope resolved range is reversed")
    for item in evidence:
        if item["span"]["start"] > item["span"]["end"]:
            errors.append(f"evidence {item['path']}: span start is after its end")
        if item["tombstoned"]:
            errors.append(f"tombstoned evidence {item['path']} must not be returned")
        if _time(item["acl_checked_at"]) < _time(item["indexed_at"]):
            errors.append(f"evidence {item['path']}: acl_checked_at before indexed_at")
    return errors


def load():
    read = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    return {
        "policy": read(BASE / "access-policy.json"),
        "pg": read(PG_MANIFEST),
        "qdrant": read(QDRANT_SPEC),
        "ledger": read(LEDGER),
        "schema": read(BASE / "retrieval-response.schema.json"),
        "cases": read(BASE / "fixtures/retrieval-cases.json")["cases"],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    data = load()
    errors = check_access(data["policy"], data["pg"], data["qdrant"], data["ledger"])
    for case in data["cases"]:
        found = check_retrieval(case["response"], data["schema"])
        if case["expect"] == "valid" and found:
            errors.append(f"case {case['name']}: expected valid, got {found}")
        if case["expect"] == "invalid" and not any(case["reason"] in f for f in found):
            errors.append(
                f"case {case['name']}: expected refusal '{case['reason']}', got {found}"
            )
    for error in errors:
        print(error, file=sys.stderr)
    print(
        f"wiki access: routes={len(data['policy']['routes'])} principals={len(data['policy']['principals'])} "
        f"retrieval_cases={len(data['cases'])} violations={len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
