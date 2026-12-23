#!/usr/bin/env python3
"""Check the Wiki consumer contract against its schema, the interface ledger and the reused schemas.

The contract names what the independent Wiki consumes from this workspace.
Values that are not decided stay null with an owner; this check refuses a
missing owner, a widened access scope, a reference to a resource that does not
exist, a source or schema version that does not match, and a planned value
presented as confirmed. It reads tracked files only.

The four base sources are always required. Any other source is accepted only
when the source registry is bound to a producer version and digest and lists
it, with the exact ref, as approved; template lineage is not approval.

`--private-readiness` is a separate check for the deployer who holds the
untracked private input: it verifies the input's presence, fields, identity,
grant date, completeness and canonical digest against a supplied listing and
reports field names only. The public check never reads the private input, so
its pass says nothing about that input.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
BASE = "infra/09-platform-ops/project-registration/wiki-consumer"
CONTRACT = ROOT / BASE / "wiki-consumer.json"
SCHEMA = ROOT / BASE / "contract.schema.json"
LEDGER = ROOT / "infra/09-platform-ops/service-integration/interface-policy.json"
BASE_SOURCES = {
    ("buenhyden/blog-data", "main"),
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
# LLM Wiki v6.7 R114: Kafka is not selected for the Wiki, so nothing is
# issued on it. Selecting it is a new decision: the Wiki owner names the
# events and consumers, and the messaging owner issues topics, groups,
# principals and ACLs before this set changes.
KAFKA_SERVICES = {"kafka-1", "kafka-init", "kafka-exporter", "kafbat-ui"}
# C10 (F3): agent work memory, the capacity ledger and session evidence are
# workspace stores, never a Wiki knowledge store.
WORKSPACE_STORES = (
    "memory.sqlite3",
    "capacity.sqlite3",
    "capture.sqlite3",
    "sessions.sqlite3",
    "analysis.sqlite3",
    "forecast.sqlite3",
    "dispatch.sqlite3",
    ".workspace-capture",
    ".workspace-memory",
)
# A Compose source or tracked symlink that is, contains or sits in an agent
# store would hand it to a service (A04: no mount, secret or alias).
PROVISION = Path("infra/04-data/dev-db/pg/provision")
WIKI_PROVISION = "hy-home-llm-wiki.json"
# The n8n metadata database lives on mng-pg, outside the dev-pg manifests.
FOREIGN_DATABASES = {"n8n"}
REGISTRY_VALUE = re.compile(r"^\d+\.\d+\.\d+@sha256:[0-9a-f]{64}$")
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
    yield "source_registry.binding", doc["source_registry"]["binding"]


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
PRIVATE_REQUIRED = (
    "repository",
    "ref",
    "revision",
    "commit",
    "digest",
    "digest_method",
    "include",
    "exclude",
    "tree",
    "observed",
)


def canonical_digest(items: list) -> str:
    """sha256 of the items sorted by path, as the public digest_method states."""
    ordered = sorted(items, key=lambda item: item["path"])
    raw = json.dumps(ordered, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def private_readiness(source: dict, record, listing) -> tuple[str, list[str]]:
    """Return (READY | NOT_READY | BLOCKED_DEPENDENCY, reasons) for a private source.

    Reasons name fields and checks only; no private path or value is echoed.
    """
    if record is None:
        return "BLOCKED_DEPENDENCY", ["private input absent"]
    listing_spec = source["provision"]["listing"]
    missing = [f for f in PRIVATE_REQUIRED if f not in record]
    if missing:
        return "NOT_READY", [f"missing fields: {', '.join(missing)}"]
    reasons = []
    if (record["repository"], record["ref"]) != (source["repository"], source["ref"]):
        reasons.append("identity differs from the public source")
    if record["commit"] != record["revision"]:
        reasons.append("commit differs from revision")
    if record["digest"] != listing_spec["digest"]:
        reasons.append("digest differs from the public digest")
    if record["digest_method"] != listing_spec["digest_method"]:
        reasons.append("provision policy fingerprint (digest_method) differs")
    if record["tree"].get("truncated") is not False:
        reasons.append("tree truncated or not stated")
    observed = record["observed"]
    if observed.get("unprocessed") != 0:
        reasons.append("listing incomplete: unprocessed entries")
    if str(observed.get("on", "")) < str(source["rights"]["granted_on"] or "9999"):
        reasons.append("observed before the current grant")
    if listing is None:
        reasons.append("listing not supplied; digest not recomputed")
    else:
        if canonical_digest(listing) != record["digest"]:
            reasons.append("listing digest differs")
        if len(listing) != observed.get("provided"):
            reasons.append("listing count differs from observed.provided")
    return ("READY" if not reasons else "NOT_READY"), reasons


def _check_registry(doc, pairs):
    """Refuse any non-base source the bound registry does not approve exactly."""
    errors = []
    registry = doc["source_registry"]
    binding = registry["binding"]
    bound = binding["status"] == "CONFIRMED"
    if bound and not REGISTRY_VALUE.match(binding["value"] or ""):
        errors.append("source_registry.binding: value is not <version>@sha256:<digest>")
    if registry["approved"] and not bound:
        errors.append("source_registry: approved sources need a bound source registry")
        bound = False
    approved = {(a["repository"], a["ref"]) for a in registry["approved"] if bound}
    for pair in sorted(set(pairs) - BASE_SOURCES):
        if pair not in approved:
            errors.append(f"source {pair[0]}@{pair[1]}: not in the source registry")
    return errors


def _check_sources(doc):
    errors = []
    pairs = [(s["repository"], s["ref"]) for s in doc["sources"]]
    for pair in sorted(set(pairs)):
        if pairs.count(pair) > 1:
            errors.append(f"source {pair[0]}@{pair[1]}: duplicate")
    for pair in sorted(BASE_SOURCES - set(pairs)):
        errors.append(f"source {pair[0]}@{pair[1]}: missing or on another ref")
    errors += _check_registry(doc, pairs)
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
        if service.split("/")[0] in KAFKA_SERVICES:
            errors.append(f"{res['id']}: Kafka is not selected for the Wiki")
        wider = set(res["access"]) - ACCESS[res["kind"]]
        if wider:
            errors.append(
                f"{res['id']}: access {sorted(wider)} widens the {res['kind']} scope"
            )
        if res["allocation"]["value"] in RESERVED_COLLECTIONS:
            errors.append(
                f"{res['id']}: {res['allocation']['value']} belongs to another owner"
            )
        transport = res.get("transport")
        if res["kind"] == "model" and transport is None:
            errors.append(f"{res['id']}: model resource needs a transport")
        if (
            transport
            and transport["class"] == "cloud"
            and not (transport["credential_ref"] and transport["approval"])
        ):
            errors.append(
                f"{res['id']}: cloud transport needs a credential reference and an approval"
            )
        if res["allocation"]["status"] == "CONFIRMED" and not project_confirmed:
            errors.append(f"{res['id']}: allocation confirmed before the project ID")
    for con in doc["consumers"]:
        if con["client"] not in clients:
            errors.append(f"consumer {con['client']}: not in the ledger clients")
    return errors


def _foreign_names(provision: Path) -> set[str]:
    """Databases and schemas that other dev-pg projects own."""
    names = set(FOREIGN_DATABASES)
    for path in sorted(provision.glob("*.json")):
        if path.name == WIKI_PROVISION:
            continue
        other = json.loads(path.read_text(encoding="utf-8"))
        names.update(str(other.get(key)) for key in ("database", "schema"))
    return names


def _check_provision(provision: Path) -> list[str]:
    """The Wiki manifest keeps a database, schema and roles of its own."""
    wiki = json.loads((provision / WIKI_PROVISION).read_text(encoding="utf-8"))
    foreign = _foreign_names(provision)
    errors = []
    for key in ("database", "schema"):
        if wiki[key] in foreign:
            errors.append(
                f"{WIKI_PROVISION}: {key} {wiki[key]} belongs to another owner"
            )
    for role, name in wiki["roles"].items():
        if not name.startswith("hy_home_llm_wiki_"):
            errors.append(f"{WIKI_PROVISION}: role {role} {name} is not the Wiki's own")
    return errors


def _check_namespaces(doc, root: Path) -> list[str]:
    errors = []
    foreign = _foreign_names(root / PROVISION)
    for res in doc["resources"]:
        value = res["allocation"]["value"]
        if not isinstance(value, str):
            continue
        if any(store in value for store in WORKSPACE_STORES):
            errors.append(f"{res['id']}: {value} is a workspace agent store")
        elif res["kind"] == "database" and value in foreign:
            errors.append(f"{res['id']}: {value} belongs to another owner")
    return errors + _check_provision(root / PROVISION)


# Host observers bind the host root read-only to measure it; they are the only
# reviewed sources that contain an agent store directory.
STORE_MOUNT_EXCEPTIONS = {
    ("infra/06-observability/docker-compose.yml", "cadvisor", "/"),
    ("infra/06-observability/docker-compose.yml", "node-exporter", "/"),
}
STORE_DIRS = (".workspace-memory", ".workspace-capture")


def _short_source(volume: str) -> str:
    """Source of a short-form volume, ignoring colons inside ${...}."""
    depth = 0
    for index, char in enumerate(volume):
        if volume.startswith("${", index):
            depth += 1
        elif char == "}" and depth:
            depth -= 1
        elif char == ":" and not depth:
            return volume[:index]
    return volume


def _sources(document: dict):
    """Yield (owner, source, may_be_named_volume) for every host path a file can bind."""
    services = document.get("services")
    for name, service in (services if isinstance(services, dict) else {}).items():
        if not isinstance(service, dict):
            continue
        for volume in service.get("volumes") or []:
            if isinstance(volume, dict):
                yield (
                    name,
                    volume.get("source"),
                    volume.get("type", "volume") == "volume",
                )
            elif isinstance(volume, str):
                yield name, _short_source(volume), True
        env = service.get("env_file") or []
        for item in [env] if isinstance(env, (str, dict)) else env:
            yield name, item.get("path") if isinstance(item, dict) else item, False
        build = service.get("build")
        if isinstance(build, str):
            yield name, build, False
        elif isinstance(build, dict):
            if not build.get("_sealed"):
                yield name, build.get("context"), False
            extra = build.get("additional_contexts") or {}
            for value in extra.values() if isinstance(extra, dict) else extra:
                yield name, str(value).split("=", 1)[-1], False
        watch = (service.get("develop") or {}).get("watch") or []
        for rule in watch if isinstance(watch, list) else []:
            if isinstance(rule, dict):
                yield name, rule.get("path"), False
    for section in ("secrets", "configs"):
        entries = document.get(section)
        for name, item in (entries if isinstance(entries, dict) else {}).items():
            if isinstance(item, dict):
                yield f"{section}.{name}", item.get("file"), False
    volumes = document.get("volumes")
    for name, item in (volumes if isinstance(volumes, dict) else {}).items():
        if isinstance(item, dict):
            device = (item.get("driver_opts") or {}).get("device")
            yield f"volumes.{name}", device, False


def _literal_inside_context(rule: str, context: Path, stores: list[Path]) -> bool:
    """A re-include is safe only as a literal path that is not a store or its ancestor."""
    import os

    if not rule or any(char in rule for char in "*?[]\\") or ".." in rule.split("/"):
        return False
    path = Path(os.path.normpath(context / rule))
    return not any(
        path == store or path in store.parents or store in path.parents
        for store in stores
    )


def _seal_builds(document: dict, folder: Path, stores: list[Path]) -> None:
    """Mark a build whose Dockerfile ignore file denies everything by default."""
    services = document.get("services")
    for service in (services if isinstance(services, dict) else {}).values():
        build = service.get("build") if isinstance(service, dict) else None
        if not isinstance(build, dict) or not isinstance(build.get("context"), str):
            continue
        context = Path(os.path.normpath(folder / build["context"]))
        if any(context == store or store in context.parents for store in stores) or any(
            name in build["context"] for name in WORKSPACE_STORES
        ):
            continue
        dockerfile = context / str(build.get("dockerfile", "Dockerfile"))
        for ignore in (Path(f"{dockerfile}.dockerignore"), context / ".dockerignore"):
            if ignore.is_file():
                rules = [
                    line.strip()
                    for line in ignore.read_text(encoding="utf-8").splitlines()
                    if line.strip() and not line.lstrip().startswith("#")
                ]
                if (
                    rules[:1] == ["*"]
                    and all(
                        _literal_inside_context(rule[1:], context, stores)
                        for rule in rules[1:]
                        if rule.startswith("!")
                    )
                    and not any(store in rule for rule in rules for store in STORE_DIRS)
                ):
                    build["_sealed"] = True
                break


class _ComposeLoader(yaml.SafeLoader):
    """Safe loader that reads Compose merge tags (!override, !reset) as plain values."""


def _plain(loader, suffix, node):
    if isinstance(node, yaml.MappingNode):
        return loader.construct_mapping(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_scalar(node)


_ComposeLoader.add_multi_constructor("!", _plain)


def _expand(source: str, folder: Path) -> list[str]:
    """Every value Compose interpolation can give; an unknown variable may be unset or set."""
    known = {"PWD": str(folder), "HOME": str(Path.home())}

    def expand(text: str) -> list[str]:
        results = [""]
        index = 0
        while index < len(text):
            if text.startswith("$$", index):
                pieces, index = ["$"], index + 2
            elif text.startswith("${", index):
                depth, end = 0, index
                while end < len(text):
                    if text.startswith("${", end):
                        depth += 1
                        end += 2
                        continue
                    if text[end] == "}":
                        depth -= 1
                        if not depth:
                            break
                    end += 1
                if depth:  # malformed: read the rest literally
                    pieces, index = [text[index:]], len(text)
                else:
                    pieces, index = substitute(text[index + 2 : end]), end + 1
            elif text[index] == "$":
                match = re.match(r"[A-Za-z_][A-Za-z0-9_]*", text[index + 1 :])
                name = match.group(0) if match else ""
                pieces = [known.get(name, "")]
                index += 1 + (match.end() if match else 0)
            else:
                pieces, index = [text[index]], index + 1
            results = [head + piece for head in results for piece in pieces]
        return list(dict.fromkeys(results))

    def substitute(body: str) -> list[str]:
        match = re.match(r"([A-Za-z_][A-Za-z0-9_]*)(:?[-+?])?(.*)\Z", body, re.S)
        if not match:
            return [""]
        name, operator, word = match.groups()
        if name in known:
            value = known[name]
            if operator and operator.endswith("-"):
                return [value] if value else expand(word)
            if operator and operator.endswith("+"):
                return expand(word) if value else [""]
            return [value]
        # Unknown here: the variable may be unset (empty) or set to anything.
        if operator and operator.endswith("-"):
            return [*expand(word), ""]
        if operator and operator.endswith("+"):
            return [*expand(word), ""]
        return [""]

    return expand(source)


def check_store_isolation(root: Path) -> list[str]:
    """Refuse a Compose source or tracked symlink that is, contains or sits in an agent store."""
    import os
    import subprocess

    root = root.resolve()
    stores = [root / name for name in STORE_DIRS]
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-s", "-z"],
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8", "surrogateescape")
    errors = []
    for entry in filter(None, listed.split("\0")):
        meta, path = entry.split("\t", 1)
        target = root / path
        if meta.split(" ", 1)[0] == "120000":
            link = str(target.readlink()) if target.is_symlink() else ""
            if any(store in link for store in WORKSPACE_STORES):
                errors.append(f"{path}: symlink reaches workspace agent store {link}")
            continue
        if not path.endswith((".yml", ".yaml")) or not target.is_file():
            continue
        text = target.read_text(encoding="utf-8", errors="replace")
        try:
            documents = [
                d
                for d in yaml.load_all(text, Loader=_ComposeLoader)
                if isinstance(d, dict)
            ]
        except yaml.YAMLError:
            documents = None
        if documents is None:
            # Unparseable: the raw store-name scan is the backstop, never a pass.
            for number, line in enumerate(text.splitlines(), 1):
                if any(store in line for store in WORKSPACE_STORES):
                    errors.append(f"{path}:{number}: names a workspace agent store")
            continue
        for document in documents:
            if not {"services", "secrets", "configs", "volumes"} & set(document):
                continue
            _seal_builds(document, target.parent, stores)
            for owner, source, may_be_volume in _sources(document):
                if not isinstance(source, str) or not source:
                    continue
                named = any(store in source for store in WORKSPACE_STORES)
                reaches = named
                for expanded in _expand(source, target.parent):
                    if may_be_volume and not expanded.startswith(("/", ".", "~")):
                        continue  # a named volume, not a host path
                    if not expanded:
                        continue
                    resolved = Path(
                        os.path.normpath(target.parent / os.path.expanduser(expanded))
                    )
                    reaches = reaches or any(
                        resolved == store
                        or resolved in store.parents
                        or store in resolved.parents
                        for store in stores
                    )
                if reaches and (path, owner, source) not in STORE_MOUNT_EXCEPTIONS:
                    errors.append(
                        f"{path}: {owner} source {source} reaches a workspace agent store"
                    )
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
        + _check_namespaces(doc, root)
        + _check_handoffs(doc)
        + check_store_isolation(root)
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("contract", nargs="?", type=Path, default=CONTRACT)
    parser.add_argument(
        "--private-readiness",
        action="store_true",
        help="check the untracked private input instead of the public contract",
    )
    parser.add_argument(
        "--listing", type=Path, help="provided listing (JSON array) to recompute"
    )
    args = parser.parse_args(argv)
    doc = json.loads(args.contract.read_text(encoding="utf-8"))
    if args.private_readiness:
        worst = 0
        for src in doc["sources"]:
            if "provision" not in src:
                continue
            record = (
                json.loads(PRIVATE.read_text(encoding="utf-8"))
                if PRIVATE.is_file()
                else None
            )
            listing = (
                json.loads(args.listing.read_text(encoding="utf-8"))
                if args.listing
                else None
            )
            status, reasons = private_readiness(src, record, listing)
            print(f"source {src['repository']}: {status}")
            for reason in reasons:
                print(f"  {reason}")
            worst = max(worst, 0 if status == "READY" else 1)
        return worst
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
