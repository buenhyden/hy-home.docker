#!/usr/bin/env python3
"""Check the Wiki dispatch binding and its inactive n8n workflow before any registration.

It refuses a wrong endpoint, an undeclared secret, a job schema that is not the
reused job contract, a source the consumer contract does not allow, a node that
can run code, commands or touch files, a credential bound in the public JSON, a
blind resend, an active definition, a second scheduler for the same job, and
an idempotency key that a request node builds itself instead of taking it
from the one Plan Operation value (v6.1 P12-T03, SPEC-0274 TSK-0012).
It reads tracked files only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "infra/07-workflow/n8n/workloads/wiki-dispatch"
CONSUMER = (
    ROOT / "infra/09-platform-ops/project-registration/wiki-consumer/wiki-consumer.json"
)
JOB_SCHEMA = (
    ROOT
    / "infra/09-platform-ops/project-registration/wiki-preparation/schemas/job-outbox-handoff.schema.json"
)
AIRFLOW_DAGS = ROOT / "infra/07-workflow/airflow/workloads"
ALLOWED_NODES = {
    "n8n-nodes-base.scheduleTrigger",
    "n8n-nodes-base.manualTrigger",
    "n8n-nodes-base.httpRequest",
    "n8n-nodes-base.if",
    "n8n-nodes-base.set",
    "n8n-nodes-base.noOp",
    "n8n-nodes-base.wait",
    "n8n-nodes-base.stopAndError",
    "n8n-nodes-base.dataTable",
}
PLANNED_KEY = "={{ $('Plan Operation').item.json.idempotency_key }}"
QUIET = {
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "saveManualExecutions": False,
}


def _under(url: str, base: str) -> bool:
    """True when url has the base scheme, host and port and a path below it."""
    got, want = urlsplit(url), urlsplit(base)
    return (
        (got.scheme, got.hostname, got.port) == (want.scheme, want.hostname, want.port)
        and got.username is None
        and got.path.startswith(want.path.rstrip("/") + "/")
    )


def _allowed_sources(consumer: dict) -> set[str]:
    return {
        f"{s['repository']}@{s['ref']}"
        for s in consumer["sources"]
        if s["collect"] == "allowed"
    }


def check(
    binding: dict,
    workflow: dict,
    consumer: dict,
    job_schema_id: str,
    dag_texts: list[str],
) -> list[str]:
    errors = []
    endpoint = binding["endpoint"]
    base = (
        endpoint["value"]
        if endpoint["status"] == "CONFIRMED"
        else endpoint["placeholder"]
    )
    host = urlsplit(base).hostname or ""
    if endpoint["status"] != "CONFIRMED" and not host.endswith(".invalid"):
        errors.append(
            "endpoint: an unconfirmed endpoint must use a .invalid placeholder"
        )
    secrets = {s["name"] for s in binding["secret_refs"]}
    allowed = _allowed_sources(consumer)
    jobs = {j["id"]: j for j in binding["jobs"]}
    if len(jobs) != len(binding["jobs"]):
        errors.append("jobs: duplicate job id")
    if binding["engines"]["scheduler"] != "n8n":
        errors.append("engines: the scheduler must be n8n alone")
    for job in binding["jobs"]:
        name = f"job {job['id']}"
        if job["credential_ref"] not in secrets:
            errors.append(
                f"{name}: credential {job['credential_ref']} is not a declared secret"
            )
        if job["input_schema"] != job_schema_id:
            errors.append(
                f"{name}: input schema {job['input_schema']} conflicts with {job_schema_id}"
            )
        for source in job["sources"]:
            if source not in allowed:
                errors.append(
                    f"{name}: source {source} is not allowed by the consumer contract"
                )
        if any(
            binding["project_id"] in text or job["id"] in text for text in dag_texts
        ):
            errors.append(f"{name}: an Airflow DAG also schedules it")
    for deployment in binding["deployments"]:
        job = jobs.get(deployment["job"])
        if job is None or job["definition_version"] != deployment["definition_version"]:
            errors.append(
                f"deployment {deployment['job']}: no matching job definition version"
            )
        if deployment["active"] and (
            deployment["registration_id"] is None or endpoint["status"] != "CONFIRMED"
        ):
            errors.append(
                f"deployment {deployment['job']}: active before registration and a confirmed endpoint"
            )

    errors += _intent_errors(binding, workflow)
    if workflow.get("active") is not False:
        errors.append("workflow: the public definition must stay inactive")
    for key, value in QUIET.items():
        if workflow.get("settings", {}).get(key) != value:
            errors.append(f"workflow: setting {key} must be {value!r}")
    for node in workflow["nodes"]:
        label = f"node {node['name']}"
        if node["type"] not in ALLOWED_NODES:
            errors.append(
                f"{label}: type {node['type']} is not allowed (code, commands and files are refused)"
            )
        if node.get("credentials"):
            errors.append(
                f"{label}: credentials are bound only in the private import copy"
            )
        if node["type"] != "n8n-nodes-base.httpRequest":
            continue
        params = node["parameters"]
        if not _under(str(params.get("url", "")), base):
            errors.append(f"{label}: url is not under the bound endpoint")
        if node.get("retryOnFail") is not False:
            errors.append(
                f"{label}: retryOnFail must be false; resends go through reconcile"
            )
        keys = [
            p.get("value")
            for group in ("headerParameters", "queryParameters")
            for p in params.get(group, {}).get("parameters", [])
            if p.get("name", "").lower() in {"idempotency-key", "idempotency_key"}
        ]
        if any(key != PLANNED_KEY for key in keys):
            errors.append(
                f"{label}: idempotency key must come from Plan Operation, computed once per run"
            )
        if params.get("method") == "POST":
            headers = {
                h["name"].lower()
                for h in params.get("headerParameters", {}).get("parameters", [])
            }
            if "idempotency-key" not in headers:
                errors.append(f"{label}: a submit needs an Idempotency-Key header")
            body = _request_body(workflow) or str(params.get("jsonBody", ""))
            sent = set(re.findall(r"'(buenhyden/[^']+)'", body))
            for job in binding["jobs"]:
                if f"'{job['id']}'" in body and sent != set(job["sources"]):
                    errors.append(f"{label}: body sources differ from job {job['id']}")
    return errors


def _request_body(workflow: dict) -> str:
    """The request body built once by the Build Request node, if any."""
    for node in workflow["nodes"]:
        if node["name"] != "Build Request":
            continue
        for item in node["parameters"]["assignments"]["assignments"]:
            if item["name"] == "request_body":
                return str(item["value"])
    return ""


def _targets(workflow: dict, name: str, output: int | None = None) -> list[str]:
    outputs = workflow["connections"].get(name, {}).get("main", [])
    chosen = outputs if output is None else outputs[output : output + 1]
    return [link["node"] for links in chosen for link in links]


def _reachable(workflow: dict, starts, skip=frozenset()) -> set[str]:
    seen, queue = set(), [s for s in starts if s not in skip]
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        queue += [n for n in _targets(workflow, name) if n not in skip]
    return seen


def _intent_errors(binding: dict, workflow: dict) -> list[str]:
    """v6.5 P12-T03: the sender intent is stored before any submit."""
    store = binding.get("intent_store") or {}
    nodes = {n["name"]: n for n in workflow["nodes"]}
    triggers = [n for n, v in nodes.items() if v["type"].endswith("Trigger")]
    posts = {
        n
        for n, v in nodes.items()
        if v["type"] == "n8n-nodes-base.httpRequest"
        and v["parameters"].get("method") == "POST"
    }
    gets = {
        n
        for n, v in nodes.items()
        if v["type"] == "n8n-nodes-base.httpRequest" and n not in posts
    }
    tables = {n for n, v in nodes.items() if v["type"] == "n8n-nodes-base.dataTable"}
    upserts = {n for n in tables if nodes[n]["parameters"].get("operation") == "upsert"}
    errors = []
    for name in sorted(tables):
        table = nodes[name]["parameters"].get("dataTableId", {})
        if (table.get("mode"), table.get("value")) != ("name", store.get("name")):
            errors.append(f"node {name}: table is not the declared intent store")
    if _reachable(workflow, triggers, skip=frozenset(upserts)) & posts:
        errors.append("workflow: a trigger reaches a submit without storing the intent")
    for name in sorted(upserts):
        if nodes[name].get("onError"):
            errors.append(f"node {name}: a failed intent write must stop the run")
    for trigger in triggers:
        first = _targets(workflow, trigger)
        if not first or any(
            nodes[n]["type"] != "n8n-nodes-base.dataTable"
            or nodes[n]["parameters"].get("operation") != "get"
            or _targets(workflow, n) != ["Plan Operation"]
            for n in first
        ):
            errors.append(
                f"trigger {trigger}: Plan Operation must follow the open intent lookup"
            )
    for name in sorted(posts | gets):
        if nodes[name].get("onError") != "continueErrorOutput":
            errors.append(
                f"node {name}: network errors must take the error output to the intent store"
            )
        elif any(n in posts for n in _targets(workflow, name, 1)):
            errors.append(f"node {name}: an error output reaches a submit")
    if _reachable(workflow, [t for g in gets for t in _targets(workflow, g)]) & posts:
        errors.append("workflow: a reconcile reaches a submit in the same run")
    if "attempt" in _request_body(workflow):
        errors.append(
            "Build Request: the body must not carry the attempt; its digest must stay the same across resends"
        )
    return errors


def load(base: Path = BASE):
    binding = json.loads((base / "binding.json").read_text(encoding="utf-8"))
    workflow = json.loads(
        (base / binding["jobs"][0]["workflow"]).read_text(encoding="utf-8")
    )
    consumer = json.loads(CONSUMER.read_text(encoding="utf-8"))
    job_schema_id = json.loads(JOB_SCHEMA.read_text(encoding="utf-8"))["$id"]
    dag_texts = [
        p.read_text(encoding="utf-8") for p in AIRFLOW_DAGS.glob("*/dags/*.py")
    ]
    return binding, workflow, consumer, job_schema_id, dag_texts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    args = load()
    errors = check(*args)
    for error in errors:
        print(error, file=sys.stderr)
    binding, workflow = args[0], args[1]
    print(
        f"wiki dispatch: jobs={len(binding['jobs'])} nodes={len(workflow['nodes'])} "
        f"active={workflow.get('active')} violations={len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
