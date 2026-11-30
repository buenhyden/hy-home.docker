#!/usr/bin/env python3
"""Create a project collection, its payload indexes and its alias in Qdrant, idempotently.

It reads the management key from a file and never prints it. An existing
collection with another vector size or distance is refused, never recreated;
an alias that points elsewhere is refused, never moved. A generation switch is
a reviewed alias change, not a rerun of this script.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

NAME = re.compile(r"[a-z][a-z0-9-]{1,62}\Z")
INDEX_TYPES = {"keyword", "integer", "bool", "float", "datetime"}
RESERVED = {"vault-notes"}


def validate(spec: dict) -> dict:
    """Return the spec or raise ValueError before any network call."""
    keys = {
        "schema_version",
        "project_id",
        "alias",
        "collection",
        "vectors",
        "payload_indexes",
        "embedding",
        "access",
    }
    if not isinstance(spec, dict) or set(spec) != keys or spec["schema_version"] != 1:
        raise ValueError("spec fields do not match schema version 1")
    project, alias, collection = spec["project_id"], spec["alias"], spec["collection"]
    for value in (project, alias, collection):
        if not isinstance(value, str) or not NAME.fullmatch(value) or value in RESERVED:
            raise ValueError("invalid or reserved name")
    if alias != project or not re.fullmatch(
        re.escape(project) + r"-g\d{4}", collection
    ):
        raise ValueError(
            "alias must be the project ID and the collection <project>-gNNNN"
        )
    vectors = spec["vectors"]
    if set(vectors) != {"size", "distance"} or vectors["distance"] not in {
        "Cosine",
        "Dot",
        "Euclid",
    }:
        raise ValueError("invalid vector parameters")
    if type(vectors["size"]) is not int or vectors["size"] != spec["embedding"].get(
        "dimension"
    ):
        raise ValueError("vector size must equal the embedding dimension")
    if not all(t in INDEX_TYPES for t in spec["payload_indexes"].values()):
        raise ValueError("unknown payload index type")
    return spec


class Qdrant:
    def __init__(self, url: str, key: str, timeout: float = 10):
        self.url, self.key, self.timeout = url.rstrip("/"), key, timeout

    def call(self, method: str, path: str, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            self.url + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json", "api-key": self.key},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return response.status, json.loads(response.read() or b"{}")
        except urllib.error.HTTPError as error:
            return error.code, {}


def provision(spec: dict, client: Qdrant, link_alias: bool = True) -> list[str]:
    """Apply the spec and return what changed; raise RuntimeError on a conflict.

    With link_alias False only the generation collection and its indexes are
    made, so a new generation can be filled while the alias serves the old one.
    """
    spec = validate(spec)
    name, changes = spec["collection"], []
    status, body = client.call("GET", f"/collections/{name}")
    if status == 404:
        status, _ = client.call(
            "PUT", f"/collections/{name}", {"vectors": spec["vectors"]}
        )
        if status != 200:
            raise RuntimeError(f"collection create failed ({status})")
        changes.append("collection")
    elif status == 200:
        current = body["result"]["config"]["params"]["vectors"]
        if (current.get("size"), current.get("distance")) != (
            spec["vectors"]["size"],
            spec["vectors"]["distance"],
        ):
            raise RuntimeError(
                "existing collection has other vector parameters; refused"
            )
    else:
        raise RuntimeError(f"collection read failed ({status})")
    status, body = client.call("GET", f"/collections/{name}")
    existing = set(body["result"].get("payload_schema", {})) if status == 200 else set()
    for field, kind in sorted(spec["payload_indexes"].items()):
        if field in existing:
            continue
        status, _ = client.call(
            "PUT",
            f"/collections/{name}/index?wait=true",
            {"field_name": field, "field_schema": kind},
        )
        if status != 200:
            raise RuntimeError(f"payload index {field} failed ({status})")
        changes.append(f"index:{field}")
    if not link_alias:
        return changes
    target = _alias_target(client, spec["alias"])
    if target is None:
        action = {
            "create_alias": {"collection_name": name, "alias_name": spec["alias"]}
        }
        status, _ = client.call("POST", "/collections/aliases", {"actions": [action]})
        if status != 200:
            raise RuntimeError(f"alias create failed ({status})")
        changes.append("alias")
    elif target != name:
        raise RuntimeError("alias points to another collection; switch it by review")
    return changes


def _alias_target(client: Qdrant, alias: str):
    status, body = client.call("GET", "/aliases")
    if status != 200:
        raise RuntimeError(f"alias read failed ({status})")
    aliases = {a["alias_name"]: a["collection_name"] for a in body["result"]["aliases"]}
    return aliases.get(alias)


def _generation(spec: dict, name: str) -> int:
    match = re.fullmatch(re.escape(spec["project_id"]) + r"-g(\d{4})", name)
    if match is None:
        raise ValueError(f"{name} is not a generation of {spec['project_id']}")
    return int(match[1])


def switch(
    spec: dict, client: Qdrant, expected: str, target: str, rollback=False
) -> None:
    """Move the alias from the expected generation to the target in one request.

    The move is refused when the alias no longer points at the expected
    generation, when the target is missing or has other vector parameters, and
    when the target is older than the current one unless it is a rollback.
    """
    spec = validate(spec)
    if _generation(spec, target) <= _generation(spec, expected) and not rollback:
        raise RuntimeError("target generation is not newer; use --rollback")
    if _alias_target(client, spec["alias"]) != expected:
        raise RuntimeError("alias does not point at the expected generation")
    status, body = client.call("GET", f"/collections/{target}")
    if status != 200:
        raise RuntimeError(f"target generation unavailable ({status})")
    vectors = body["result"]["config"]["params"]["vectors"]
    if (vectors.get("size"), vectors.get("distance")) != (
        spec["vectors"]["size"],
        spec["vectors"]["distance"],
    ):
        raise RuntimeError("target generation has other vector parameters")
    actions = [
        {"delete_alias": {"alias_name": spec["alias"]}},
        {"create_alias": {"collection_name": target, "alias_name": spec["alias"]}},
    ]
    status, _ = client.call("POST", "/collections/aliases", {"actions": actions})
    if status != 200:
        raise RuntimeError(f"alias switch failed ({status})")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("spec", type=Path)
    parser.add_argument("--url", default="http://qdrant:6333")
    parser.add_argument(
        "--key-file", type=Path, default=Path("/run/secrets/qdrant_api_key")
    )
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument(
        "--generation-only",
        action="store_true",
        help="create the spec collection and indexes without touching the alias",
    )
    parser.add_argument("--switch-from", help="generation the alias points at now")
    parser.add_argument("--switch-to", help="generation the alias moves to")
    parser.add_argument(
        "--rollback", action="store_true", help="allow moving to an older generation"
    )
    args = parser.parse_args(argv)
    if bool(args.switch_from) != bool(args.switch_to):
        parser.error("--switch-from and --switch-to go together")
    try:
        spec = validate(json.loads(args.spec.read_text(encoding="utf-8")))
        if args.validate_only:
            print("collection spec valid")
            return 0
        key = args.key_file.read_text(encoding="utf-8").strip()
        client = Qdrant(args.url, key)
        if args.switch_to:
            switch(spec, client, args.switch_from, args.switch_to, args.rollback)
            print(f"alias {spec['alias']} -> {args.switch_to}")
            return 0
        changes = provision(spec, client, link_alias=not args.generation_only)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"invalid spec or key file: {error}", file=sys.stderr)
        return 64
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 65
    print("changed: " + (", ".join(changes) or "nothing"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
