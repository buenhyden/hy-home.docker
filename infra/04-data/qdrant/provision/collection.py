#!/usr/bin/env python3
"""Create a project collection, its payload indexes and its alias in Qdrant, idempotently.

It reads the management key from a file and never prints it. An existing
collection with another vector size or distance is refused, never recreated;
an alias that points elsewhere is refused, never moved. A generation switch is
a reviewed alias change, not a rerun of this script.

An existing payload index whose data type differs from the spec is refused
before any change. The spec records an embedding fingerprint per generation,
so a changed model, digest, dimension, prefix or input limit needs a new
generation. A switch runs under one publisher lock, re-reads the alias as the
last step before the move and returns the alias it observes afterwards.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

NAME = re.compile(r"[a-z][a-z0-9-]{1,62}\Z")
INDEX_TYPES = {"keyword", "integer", "bool", "float", "datetime"}
RESERVED = {"vault-notes"}
STORAGE = {"hnsw_config", "quantization_config"}
# The fields whose change makes stored vectors incomparable.
FINGERPRINTED = (
    "model",
    "digest",
    "dimension",
    "query_prefix",
    "document_prefix",
    "truncate",
    "max_input_tokens",
    "piece_characters",
)


def fingerprint(spec: dict) -> str:
    """Return the sha256 of the embedding fields and the payload indexes."""
    embedding = {k: spec["embedding"].get(k) for k in FINGERPRINTED}
    data = {"embedding": embedding, "payload_indexes": spec["payload_indexes"]}
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def validate(spec: dict) -> dict:
    """Return the spec or raise ValueError before any network call."""
    keys = {
        "schema_version",
        "project_id",
        "alias",
        "collection",
        "vectors",
        "storage",
        "payload_indexes",
        "embedding",
        "access",
        "generations",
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
    if not isinstance(spec["storage"], dict) or not set(spec["storage"]) <= STORAGE:
        raise ValueError("storage names an unknown setting")
    if not all(t in INDEX_TYPES for t in spec["payload_indexes"].values()):
        raise ValueError("unknown payload index type")
    recorded = spec["generations"].get(collection.rsplit("-", 1)[1])
    if recorded is None:
        raise ValueError(f"{collection}: embedding fingerprint not recorded")
    if recorded != fingerprint(spec):
        raise ValueError(
            f"{collection}: embedding or indexes changed; record a new generation"
        )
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
            "PUT",
            f"/collections/{name}",
            {"vectors": spec["vectors"], **spec["storage"]},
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
        if not _holds(spec["storage"], body["result"]["config"]):
            raise RuntimeError(
                "existing collection has other storage settings; refused"
            )
    else:
        raise RuntimeError(f"collection read failed ({status})")
    status, body = client.call("GET", f"/collections/{name}")
    existing = _index_types(body) if status == 200 else {}
    _refuse_drift(spec, existing)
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


def _holds(stated, actual) -> bool:
    """Whether every stated setting has its value; the server adds defaults."""
    if isinstance(stated, dict):
        return isinstance(actual, dict) and all(
            _holds(value, actual.get(key)) for key, value in stated.items()
        )
    return stated == actual


def _index_types(body: dict) -> dict:
    schema = body["result"].get("payload_schema", {})
    return {field: info.get("data_type") for field, info in schema.items()}


def _refuse_drift(spec: dict, existing: dict) -> None:
    """Raise before any change when an existing index has another data type."""
    drift = sorted(
        f
        for f, kind in spec["payload_indexes"].items()
        if f in existing and existing[f] != kind
    )
    if drift:
        raise RuntimeError(
            f"payload index type drift on {', '.join(drift)}; refused without change"
        )


@contextlib.contextmanager
def publisher_lock(path: Path):
    """Hold the single-publisher lock or raise at once.

    ponytail: a host file lock serializes publishers that share this path on
    the provisioning host only. Only that host holds the management key, and
    a switch also checks the publisher lease's fencing token under this lock.
    """
    # O_NOFOLLOW: a planted symlink is refused, never opened or created through.
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        if os.fstat(fd).st_uid != os.getuid():
            raise RuntimeError("alias lock file is owned by another user")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("another publisher holds the alias lock") from None
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _read_fence(ledger: Path) -> dict:
    """The fencing ledger: the highest spent token and the published generation.

    A missing ledger is refused, never read as fence 0: a lost or relocated
    ledger would otherwise readmit every expired token.
    """
    try:
        fd = os.open(ledger, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        raise RuntimeError(
            "fence ledger is missing; create it with --init-fence"
        ) from None
    try:
        if os.fstat(fd).st_uid != os.getuid():
            raise RuntimeError("fence ledger is owned by another user")
        with os.fdopen(os.dup(fd), encoding="utf-8") as handle:
            state = json.load(handle)
    finally:
        os.close(fd)
    if (
        not isinstance(state, dict)
        or type(state.get("fence")) is not int
        or not isinstance(state.get("generation"), str)
    ):
        raise RuntimeError("fence ledger is malformed")
    return state


def _write_fence(ledger: Path, state: dict) -> None:
    temporary = ledger.with_name(ledger.name + ".tmp")
    fd = os.open(
        temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600
    )
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(state, handle)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, ledger)


def init_fence(ledger: Path, generation: str) -> None:
    """Create the ledger once, at fence 0, for the generation the alias serves."""
    fd = os.open(ledger, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump({"fence": 0, "generation": generation}, handle)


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
    spec: dict,
    client: Qdrant,
    expected: str,
    target: str,
    rollback=False,
    fence: tuple[Path, int] | None = None,
) -> dict:
    """Move the alias from the expected generation to the target in one request.

    The move is refused when there is no alias (a fresh restore target gets
    it from provision), when the alias no longer points at the expected
    generation, when the target is missing or has other vector parameters or
    index types, and when the target is older than the current one unless it
    is a rollback. The alias is read again as the last step before the move;
    the returned receipt carries the alias observed after it.

    With ``fence`` (ledger, token), a token not greater than the highest one
    already accepted is refused before any write, as is a ledger whose
    published generation is not the expected one. The token comes from the
    publisher's lease (P05-T03); held with the publisher lock on the one host
    that has the management key, the check and the move share one boundary.
    """
    spec = validate(spec)
    if fence is not None:
        ledger, token = fence
        if type(token) is not int or token < 1:
            raise RuntimeError("fencing token must be a positive integer")
        state = _read_fence(ledger)
        if token <= state["fence"]:
            raise RuntimeError("stale fencing token: a later publisher holds the lease")
        # A switch whose reply was lost leaves its target pending; the alias
        # re-read below decides which of the two it actually serves.
        if expected not in (state["generation"], state.get("pending")):
            raise RuntimeError("fence ledger records another published generation")
    if _generation(spec, target) <= _generation(spec, expected) and not rollback:
        raise RuntimeError("target generation is not newer; use --rollback")
    current = _alias_target(client, spec["alias"])
    if current is None:
        raise RuntimeError("no alias; create it with provision on the target")
    if current != expected:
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
    if not _holds(spec["storage"], body["result"]["config"]):
        raise RuntimeError("target generation has other storage settings")
    _refuse_drift(spec, _index_types(body))
    if _alias_target(client, spec["alias"]) != expected:
        raise RuntimeError("alias does not point at the expected generation")
    actions = [
        {"delete_alias": {"alias_name": spec["alias"]}},
        {"create_alias": {"collection_name": target, "alias_name": spec["alias"]}},
    ]
    if fence is not None:
        # Spend the token before the write, so a lost reply cannot reuse it.
        _write_fence(
            fence[0], {"fence": token, "generation": expected, "pending": target}
        )
    try:
        status, _ = client.call("POST", "/collections/aliases", {"actions": actions})
        observed = _alias_target(client, spec["alias"]) if status == 200 else None
    except OSError as error:
        raise RuntimeError(
            f"alias switch sent but not confirmed ({error}); the ledger keeps "
            f"{target} pending, read the alias before the next switch"
        ) from error
    if status != 200:
        raise RuntimeError(f"alias switch failed ({status})")
    if observed != target:
        raise RuntimeError(f"alias moved to {observed} after the switch")
    receipt = {
        "alias": spec["alias"],
        "from": expected,
        "to": target,
        "observed": observed,
    }
    if fence is not None:
        _write_fence(fence[0], {"fence": token, "generation": target})
        receipt["fence"] = token
    return receipt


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
    parser.add_argument(
        "--fence",
        type=int,
        help="monotonic fencing token from the publisher lease; required to switch",
    )
    parser.add_argument(
        "--init-fence",
        action="store_true",
        help="create the fence ledger once for the generation the alias serves",
    )
    parser.add_argument(
        "--fence-ledger",
        type=Path,
        default=Path.home() / ".hy-home-qdrant-alias.fence.json",
        help="highest accepted fencing token and the published generation",
    )
    parser.add_argument(
        "--lock-file",
        type=Path,
        default=Path.home() / ".hy-home-qdrant-alias.lock",
        help="single-publisher lock held for provision and switch",
    )
    args = parser.parse_args(argv)
    if bool(args.switch_from) != bool(args.switch_to):
        parser.error("--switch-from and --switch-to go together")
    if args.switch_to and args.fence is None:
        parser.error("--switch-to needs --fence from the publisher lease")
    try:
        spec = validate(json.loads(args.spec.read_text(encoding="utf-8")))
        if args.validate_only:
            print("collection spec valid")
            return 0
        key = args.key_file.read_text(encoding="utf-8").strip()
        client = Qdrant(args.url, key)
        with publisher_lock(args.lock_file):
            if args.init_fence:
                served = _alias_target(client, spec["alias"])
                if served is None:
                    raise RuntimeError("no alias; create it before the fence ledger")
                init_fence(args.fence_ledger, served)
                print(f"fence ledger created for {served}")
                return 0
            if args.switch_to:
                receipt = switch(
                    spec,
                    client,
                    args.switch_from,
                    args.switch_to,
                    args.rollback,
                    fence=(args.fence_ledger, args.fence),
                )
                print(json.dumps(receipt, sort_keys=True))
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
