#!/usr/bin/env python3
"""Plan the database accounts of an app that is still being designed.

`plan` prints, as JSON, what creating the accounts takes: the dev-pg project
manifest (validated by the provisioning engine itself,
infra/04-data/dev-db/pg/provision/project.py), the secret files the owner
generates, catalog row drafts with the next free PG-* IDs, the public-registry
lines the owner pastes, the Compose job and apply command, and for a Windows
runtime the LAN route checklist. It writes nothing and never reads a secret
value: the manifest goes into the PR as printed. mng-pg has no
project engine, so for `--cluster mng` it prints the manual path instead
(GDE/RUN-0100).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROVISION = ROOT / "infra/04-data/dev-db/pg/provision"
CATALOG = ROOT / "infra/03-security/openbao/secret-catalog.json"
LOGINS = ("migrator", "runtime", "reader")
TODAY_FIELD = "YYYY-MM-DD"

_spec = importlib.util.spec_from_file_location(
    "dev_pg_project", PROVISION / "project.py"
)
project = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(project)


def short_name(project_id: str) -> str:
    if not project.PROJECT_ID.fullmatch(project_id) or project_id.startswith("pg"):
        raise ValueError(
            "project id must match [a-z][a-z0-9-]{0,62} and not start with pg"
        )
    name = project_id.removeprefix("hyhome-").replace("-", "_")
    if len(name) > 40:  # keeps <name>_migrator etc. inside 63 characters
        raise ValueError("project id is too long for its role names")
    return name


def next_ids(count: int) -> list[str]:
    entries = json.loads(CATALOG.read_text(encoding="utf-8"))["entries"]
    used = [int(e["id"][3:]) for e in entries if re.fullmatch(r"PG-\d+", e["id"])]
    start = max(used, default=0) + 1
    return [f"PG-{n:03d}" for n in range(start, start + count)]


def lan_route(name: str) -> list[str]:
    return [
        "Activation requires owner approval of this program and its login (POL-0111-R6).",
        "Traefik TCP entryPoint on 192.168.0.13:15432; router HostSNI(`dev-pg.hy.home.arpa`) with tls passthrough (Postgres STARTTLS).",
        "TCP ipAllowList sourceRange 192.168.0.22/32 and HYHOME-LAN-GUARD admitting only 192.168.0.22 on 15432.",
        "Dedicated internal network for Traefik and dev-pg only; dev-pg ssl=on with a HOME-CA certificate whose SAN is dev-pg.hy.home.arpa.",
        f"pg_hba: hostssl {name}_dev {name}_runtime <traefik peer>/32 scram-sha-256, then reject the rest of that network.",
        "Client: host=dev-pg.hy.home.arpa port=15432 sslmode=verify-full sslrootcert=<HOME root CA>.",
        "Design and isolated test: summarized in GDE/RUN-0100 (retired Spec task before the P17 cutover).",
    ]


def plan(project_id: str, cluster: str, runtime: str) -> dict:
    name = short_name(project_id)
    if cluster == "mng":
        return {
            "project_id": project_id,
            "cluster": "mng",
            "manual_path": (
                "mng-pg has no project engine. Write an owner-approved, idempotent SQL "
                "file modelled on infra/04-data/mng-db/pg/provision/windows-reader.sql "
                "and init_users_dbs.sql, with its own one-shot job and secret, and "
                "follow GDE/RUN-0028 and GDE/RUN-0100 (app database accounts)."
            ),
        }
    login_refs = {kind: f"dev_pg_{name}_{kind}_password" for kind in LOGINS}
    manifest = {
        "schema_version": 1,
        "project_id": project_id,
        "environment": "development",
        "database": f"{name}_dev",
        "schema": "app",
        "roles": {kind: f"{name}_{kind}" for kind in ("owner", *LOGINS)},
        "password_secrets": login_refs,
    }
    project.validate(manifest)  # the engine's own rules, before anything else
    files = [
        {
            "path": f"secrets/db/dev-pg/{name}_{kind}_password.txt",
            "secret_name": login_refs[kind],
            "mode": "0640",
        }
        for kind in LOGINS
    ]
    rows = [
        {
            "id": row_id,
            "automation": "X",
            "value_type": "Pass",
            "env_key": None,
            "source_path": f["path"],
            "source_recorded_at": TODAY_FIELD,
            "purpose": f"{project_id} {kind} login password ({name}_dev)",
        }
        for row_id, kind, f in zip(next_ids(len(LOGINS)), LOGINS, files, strict=True)
    ]
    ref_lines = "".join(f"      - {s}\n" for s in login_refs.values())
    out = {
        "project_id": project_id,
        "cluster": "dev",
        "runtime": runtime,
        "manifest_path": f"infra/04-data/dev-db/pg/provision/{project_id}.json",
        "manifest": manifest,
        "secret_files": files,
        "catalog_rows": rows,
        "registry_lines": [
            f"| {r['id']} | X | Pass | (비어있음) | - | {r['source_path']} | {r['source_recorded_at']} | {r['purpose']} |"
            for r in rows
        ],
        "compose_job": (
            f"  dev-{name.replace('_', '-')}-provision:  # copy of dev-platform-provision\n"
            f"    entrypoint: ['python3', '/work/project.py', '/work/{project_id}.json']\n"
            f"    secrets:\n      - dev_pg_admin_password\n{ref_lines}"
        ),
        "apply": f"docker compose --profile <profile> run --rm dev-{name.replace('_', '-')}-provision",
    }
    if runtime == "windows":
        out["lan_route"] = lan_route(name)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--project-id", required=True)
    p.add_argument("--cluster", choices=("dev", "mng"), required=True)
    p.add_argument(
        "--runtime", choices=("docker", "windows", "undecided"), default="undecided"
    )
    args = parser.parse_args(argv)
    try:
        result = plan(args.project_id, args.cluster, args.runtime)
    except ValueError as error:
        print(f"app-db-account: {error}", file=sys.stderr)
        return 64
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
