#!/usr/bin/env python3
"""Commit the n8n workflow definitions to a private Git repository.

One run exports every workflow, keeps only its definition, refuses to publish
when anything looks like a secret, and commits what changed under `live/`.
Credential values are never exported: a node names its credential, and the
encrypted values stay in the database backup (RUN-0053).
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import io
import json
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
from collections.abc import Iterator

HOME = pathlib.Path(os.environ.get("HOME", "/nonexistent"))


def _setting(name: str, default: object) -> str:
    return os.environ.get(f"N8N_BACKUP_{name}") or str(default)


CONTAINER = _setting("CONTAINER", "n8n")
DOCKER = _setting("DOCKER", "docker")
GITLEAKS = _setting("GITLEAKS", HOME / ".local/bin/gitleaks")
REMOTE = _setting("REMOTE", "git@github.com:buenhyden/hy-home.n8n.git")
CONFIG_DIR = pathlib.Path(
    _setting("CONFIG_DIR", HOME / ".config/hyhome/n8n-workflow-backup")
)
STATE_DIR = pathlib.Path(
    _setting("STATE_DIR", HOME / ".local/state/hyhome/n8n-workflow-backup")
)
METRICS_DIR = pathlib.Path(_setting("METRICS_DIR", HOME / "backups/metrics"))
SOURCE_REPO = _setting("SOURCE_REPO", pathlib.Path(__file__).resolve().parents[4])
SOURCE_REF = _setting("SOURCE_REF", "origin/main")
SOURCE_PATH = "infra/07-workflow/n8n/workloads"
BRANCH = "main"
FOLDER = "live"
MAX_EXPORT_BYTES = int(_setting("MAX_EXPORT_BYTES", 64 * 1024 * 1024))
# Run state, pinned test data, owners and version counters are left out.
KEPT = (
    "id",
    "name",
    "description",
    "active",
    "isArchived",
    "nodes",
    "nodeGroups",
    "connections",
    "settings",
)
_IDENTITY = re.compile(r"[A-Za-z0-9_-]{1,64}")
_SECRET_NAME = re.compile(
    r"pass(word|wd|phrase)|secret|token|cookie|signature|credential|authorization"
    r"|(api|access|auth|private|encryption)[-_ ]?key",
    re.IGNORECASE,
)
# These name a kind of credential, not a value.
_KIND_NAMES = frozenset({"nodecredentialtype", "genericauthtype", "credentialtype"})
_EXPRESSION = re.compile(r"\{\{.*?\}\}", re.DOTALL)
# Quoted text that is no property (`$json['x']`) or node (`$('x')`) lookup.
_QUOTED = re.compile(r"""(?<![\[(])(['"`])[^'"`]{4,}\1""")
_SCHEMES = re.compile(r"^(bearer|basic|token|apikey)$", re.IGNORECASE)


class BackupError(Exception):
    """The run stops and publishes nothing."""


def _run(command: list[str], label: str, **kwargs: object) -> bytes:
    """Run a command; the message names the step and never its output."""
    try:
        result = subprocess.run(
            command, capture_output=True, check=False, timeout=300, **kwargs
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise BackupError(f"{label}: {type(error).__name__}") from None
    if result.returncode != 0:
        raise BackupError(f"{label}: exit {result.returncode}")
    return result.stdout


def _read_limited(command: list[str], label: str) -> bytes:
    """Return the output of a command, stopping at the size limit."""
    try:
        with subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        ) as process:
            data = process.stdout.read(MAX_EXPORT_BYTES + 1)
            if len(data) > MAX_EXPORT_BYTES:
                process.kill()
                raise BackupError(f"{label}: larger than the limit")
            if process.wait(timeout=60) != 0:
                raise BackupError(f"{label}: exit {process.returncode}")
    except (OSError, subprocess.TimeoutExpired) as error:
        raise BackupError(f"{label}: {type(error).__name__}") from None
    return data


def _is_workflow(flow: object, name: str) -> bool:
    return (
        isinstance(flow, dict)
        and isinstance(flow.get("id"), str)
        and _IDENTITY.fullmatch(flow["id"]) is not None
        and flow["id"] == name
        and isinstance(flow.get("name"), str)
        and isinstance(flow.get("connections"), dict)
        and isinstance(flow.get("nodes"), list)
        and all(
            isinstance(node, dict) and isinstance(node.get("name"), str)
            for node in flow["nodes"]
        )
        and all(isinstance(tag, dict) for tag in flow.get("tags") or [])
    )


def export_workflows() -> dict[str, dict[str, object]]:
    """Export through a file: stdout mixes in log lines and can be cut off."""
    folder = f"/tmp/hyhome-n8n-export-{secrets.token_hex(8)}"
    inside = [DOCKER, "exec", CONTAINER]
    try:
        _run([*inside, "mkdir", "-m", "700", "--", folder], "export folder")
        _run(
            [*inside, "n8n", "export:workflow", "--backup", f"--output={folder}/"],
            "n8n export",
        )
        archive = _read_limited(
            [*inside, "tar", "-C", folder, "-cf", "-", "."], "export copy"
        )
    finally:
        with contextlib.suppress(BackupError):
            _run([*inside, "rm", "-r", "--", folder], "export cleanup")
    flows: dict[str, dict[str, object]] = {}
    try:
        # Plain tar only: a compressed copy could grow past the limit above.
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as bundle:
            for member in bundle:
                name = pathlib.PurePosixPath(member.name)
                if not member.isreg() or name.suffix != ".json":
                    continue
                if member.issparse() or member.size > len(archive):
                    raise BackupError("export: a file has a false size")
                flow = json.loads(bundle.extractfile(member).read())
                if not _is_workflow(flow, name.stem):
                    raise BackupError("export: a file is not a workflow")
                flows[flow["id"]] = flow
    except (tarfile.TarError, ValueError):
        raise BackupError("export: a file cannot be read") from None
    if not flows:
        raise BackupError("export: no workflow")
    return flows


def definition(flow: dict[str, object]) -> dict[str, object]:
    kept = {key: flow[key] for key in KEPT if key in flow}
    kept["tags"] = [
        {"id": tag.get("id"), "name": tag.get("name")} for tag in flow.get("tags") or []
    ]
    return kept


def _is_fixed(text: str) -> bool:
    """Tell whether a value holds fixed text besides expressions and a scheme."""
    if any(_QUOTED.search(part) for part in _EXPRESSION.findall(text)):
        return True
    rest = _EXPRESSION.sub(" ", text.removeprefix("=")).split()
    return any(not _SCHEMES.match(word) for word in rest)


def _embedded(text: str) -> object:
    """Return the JSON a text holds, with each expression as an empty value."""
    body = text.removeprefix("=").strip()
    if body[:1] not in ("{", "["):
        return None
    # An expression inside quotes becomes empty text, one outside a number.
    quoted = re.sub(r'"[^"\n]*"', lambda match: _EXPRESSION.sub("", match[0]), body)
    with contextlib.suppress(ValueError):
        return json.loads(_EXPRESSION.sub("0", quoted), strict=False)
    return None


def _in_address(text: str) -> Iterator[str]:
    if "://" not in text:
        return
    address = _EXPRESSION.sub("", text.removeprefix("="))
    with contextlib.suppress(ValueError):
        parts = urllib.parse.urlsplit(address)
        if parts.password:
            yield "address password"
        for key, value in urllib.parse.parse_qsl(parts.query):
            if _SECRET_NAME.search(key) and value:
                yield f"address {key}"


def literal_secrets(value: object) -> Iterator[str]:
    """Yield the names of secret-like fields that hold a fixed value."""
    if isinstance(value, dict):
        pairs = [*value.items()]
        if isinstance(value.get("name"), str):
            pairs.append((value["name"], value.get("value")))
        for key, item in pairs:
            if (
                isinstance(item, str)
                and _SECRET_NAME.search(str(key))
                and str(key).lower() not in _KIND_NAMES
                and _is_fixed(item)
            ):
                yield str(key)
        for item in value.values():
            yield from literal_secrets(item)
    elif isinstance(value, list):
        for item in value:
            yield from literal_secrets(item)
    elif isinstance(value, str):
        yield from _in_address(value)
        yield from literal_secrets(_embedded(value))


def check_secrets(flows: dict[str, dict[str, object]], folder: pathlib.Path) -> None:
    for flow in flows.values():
        for node in flow["nodes"]:
            found = sorted(set(literal_secrets(node.get("parameters"))))
            if found:
                raise BackupError(
                    f"secret check: {flow['name']}: {node.get('name')}: "
                    f"fixed value in {', '.join(found)}"
                )
    # Default rules only: neither the scanned text nor the environment may relax them.
    _run(
        [
            GITLEAKS,
            "dir",
            str(folder),
            "--no-banner",
            "--redact",
            "--ignore-gitleaks-allow",
            "--gitleaks-ignore-path",
            "/dev/null",
            "--exit-code",
            "1",
        ],
        "secret scan",
        cwd="/",
        env={"PATH": os.environ.get("PATH", os.defpath), "HOME": str(STATE_DIR)},
    )


def _git(*args: str, cwd: pathlib.Path | None = None) -> str:
    # The global Git configuration of the user (hooks, signing) does not apply.
    environment = {
        "PATH": os.environ.get("PATH", os.defpath),
        "HOME": str(STATE_DIR),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_SSH_COMMAND": (
            f"ssh -F none -i '{CONFIG_DIR}/deploy_key' -o IdentitiesOnly=yes"
            " -o BatchMode=yes -o StrictHostKeyChecking=yes"
            f" -o UserKnownHostsFile='{CONFIG_DIR}/known_hosts'"
        ),
    }
    for role in ("AUTHOR", "COMMITTER"):
        environment[f"GIT_{role}_NAME"] = "hyhome-n8n-workflow-backup"
        environment[f"GIT_{role}_EMAIL"] = "n8n-workflow-backup@localhost"
    return _run(["git", *args], f"git {args[0]}", cwd=cwd, env=environment).decode()


def publish(folder: pathlib.Path, allow_removals: bool) -> list[str]:
    """Replace `live/` with the new definitions and push one commit."""
    clone = STATE_DIR / "repository"
    if not (clone / ".git").is_dir():
        shutil.rmtree(clone, ignore_errors=True)
        _git("clone", "--quiet", "--branch", BRANCH, REMOTE, str(clone))
    _git("remote", "set-url", "origin", REMOTE, cwd=clone)
    _git("fetch", "--quiet", "origin", BRANCH, cwd=clone)
    _git("reset", "--quiet", "--hard", "FETCH_HEAD", cwd=clone)
    target = clone / FOLDER
    before = {path.name for path in target.glob("*.json")}
    after = {path.name for path in folder.glob("*.json")}
    if len(before - after) * 2 > len(before) and not allow_removals:
        raise BackupError(
            f"removal check: {len(before - after)} of {len(before)} workflows are gone"
        )
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(folder, target)
    _git("add", "--all", "--", FOLDER, cwd=clone)
    changed = _git("diff", "--cached", "--name-only", cwd=clone).split()
    if changed:
        _git(
            "commit",
            "--quiet",
            "-m",
            f"chore(live): Record {len(changed)} changed n8n workflows",
            cwd=clone,
        )
        _git("push", "--quiet", "origin", f"HEAD:refs/heads/{BRANCH}", cwd=clone)
    return changed


_EMPTY = ("", None, False, [], {})


def _differs(live: object, source: object) -> bool:
    """Compare two values; n8n drops default values and adds empty ones."""
    if isinstance(live, dict) and isinstance(source, dict):
        return any(
            _differs(item, source[key]) if key in source else item not in _EMPTY
            for key, item in live.items()
        )
    if isinstance(live, list) and isinstance(source, list):
        return len(live) != len(source) or any(map(_differs, live, source))
    return live != source


def _behavior(node: dict[str, object]) -> dict[str, object]:
    """Return the settings of a node that change how it runs."""
    kept = {
        key: node.get(key)
        for key in (
            "type",
            "typeVersion",
            "onError",
            "continueOnFail",
            "retryOnFail",
            "executeOnce",
            "alwaysOutputData",
        )
    }
    kept["disabled"] = bool(node.get("disabled"))
    return kept


def _rebound(live: dict[str, object], source: dict[str, object]) -> bool:
    """Compare credential types; most sources leave the binding to the import."""
    named = source.get("credentials")
    return bool(named) and sorted(named) != sorted(live.get("credentials") or {})


def drift(flows: dict[str, dict[str, object]]) -> tuple[list[str], list[str]]:
    """Return (changed nodes, workflows without a source in this repository)."""
    paths = _run(
        ["git", "ls-tree", "-r", "-z", "--name-only", SOURCE_REF, "--", SOURCE_PATH],
        "source list",
        cwd=SOURCE_REPO,
    ).decode()
    sources: list[dict[str, object]] = []
    for path in filter(None, paths.split("\0")):
        if not path.endswith(".json"):
            continue
        text = _run(
            ["git", "show", f"{SOURCE_REF}:{path}"], "source read", cwd=SOURCE_REPO
        )
        with contextlib.suppress(ValueError):
            source = json.loads(text)
            if (
                isinstance(source, dict)
                and isinstance(source.get("nodes"), list)
                and isinstance(source.get("connections"), dict)
            ):
                sources.append(source)
    by_id = {source["id"]: source for source in sources if source.get("id")}
    by_name = {source.get("name"): source for source in sources}
    changed: list[str] = []
    untracked: list[str] = []
    for flow in sorted(flows.values(), key=lambda item: str(item["name"])):
        source = by_id.get(flow["id"]) or by_name.get(flow["name"])
        if source is None:
            untracked.append(str(flow["name"]))
            continue
        live_nodes = {node["name"]: node for node in flow["nodes"]}
        source_nodes = {node["name"]: node for node in source["nodes"]}
        names = [
            name
            for name in sorted(live_nodes.keys() | source_nodes.keys())
            if name not in live_nodes
            or name not in source_nodes
            or _behavior(live_nodes[name]) != _behavior(source_nodes[name])
            or _rebound(live_nodes[name], source_nodes[name])
            or _differs(
                live_nodes[name].get("parameters") or {},
                source_nodes[name].get("parameters") or {},
            )
        ]
        if flow["connections"] != source["connections"]:
            names.append("connections")
        if names:
            changed.append(f"{flow['name']}: {', '.join(names)}")
    return changed, untracked


def write_metrics(values: dict[str, float]) -> None:
    lines = []
    for name, value in values.items():
        metric = f"hyhome_n8n_workflow_backup_{name}"
        lines += [f"# TYPE {metric} gauge", f"{metric} {value:.0f}"]
    temporary = METRICS_DIR / ".hyhome_n8n_workflow_backup.tmp"
    temporary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    temporary.chmod(0o644)
    temporary.replace(METRICS_DIR / "hyhome_n8n_workflow_backup.prom")


def _previous_success() -> float:
    try:
        text = (METRICS_DIR / "hyhome_n8n_workflow_backup.prom").read_text()
    except OSError:
        return 0
    match = re.search(r"^\S+_last_success_timestamp_seconds (\d+)$", text, re.MULTILINE)
    return float(match[1]) if match else 0


def backup(allow_removals: bool) -> dict[str, float]:
    flows = export_workflows()
    with tempfile.TemporaryDirectory(dir=STATE_DIR) as raw:
        folder = pathlib.Path(raw)
        for identity, flow in flows.items():
            text = json.dumps(
                definition(flow), ensure_ascii=False, indent=2, sort_keys=True
            )
            (folder / f"{identity}.json").write_text(text + "\n", encoding="utf-8")
        check_secrets(flows, folder)
        changed = publish(folder, allow_removals)
    print(f"workflows={len(flows)} committed={len(changed)}")
    drifted, untracked = drift(flows)
    for row in drifted:
        print(f"differs from {SOURCE_REF}: {row}")
    for name in untracked:
        print(f"no source in {SOURCE_REF}: {name}")
    return {
        "workflows": len(flows),
        "drifted_workflows": len(drifted),
        "untracked_workflows": len(untracked),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--allow-removals",
        action="store_true",
        help="publish although more than half of the stored workflows are gone",
    )
    arguments = parser.parse_args(argv)
    os.umask(0o077)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with (STATE_DIR / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("another run is active", file=sys.stderr)
            return 1
        success = _previous_success()
        counts: dict[str, float] = {}
        status = 1
        try:
            counts = backup(arguments.allow_removals)
            success = time.time()
            status = 0
        except BackupError as error:
            print(f"n8n workflow backup failed: {error}", file=sys.stderr)
        # Only the type: the text of an unexpected error could quote a value.
        except Exception as error:
            print(
                f"n8n workflow backup failed: {type(error).__name__}", file=sys.stderr
            )
        write_metrics(
            {
                "last_run_success": 1 - status,
                "last_success_timestamp_seconds": success,
                **counts,
            }
        )
    return status


if __name__ == "__main__":
    raise SystemExit(main())
