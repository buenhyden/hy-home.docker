---
name: "compose-stack-agent"
description: "Use when an approved Compose specification must become a minimal reversible configuration change with static validation. Do NOT use it to choose a pattern, to start the whole stack, or to change a service outside the approved scope."
metadata:
  title: "compose-stack-agent"
  version: "1.4.2"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-23"
  function_id: "compose-stack-agent"
  scope: "infra"
  owner_agent: "infra-implementer"
---

# compose-stack-agent

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

An approved Compose specification, exact service scope, and rollback path must exist before configuration mutation.

### When Not to Use

Choosing a Compose pattern belongs to
[Docker Compose patterns](../docker-compose-patterns/SKILL.md). Starting
every service at once, changing a service outside the approved scope, and
building a service the owner has not selected (the Docker Wiki is
`NOT_SELECTED`) are outside this skill.

## Procedure

### Steps

1. Resolve the complete affected service graph and compare each requested change with workspace Compose conventions.
2. Implement the smallest atomic YAML/configuration change while preserving external secret references and dependency semantics.
3. Run the ledger and image-list commands that the
   [infrastructure guide](../../../infra/AGENTS.md) requires after a Compose edit.
4. Run static Compose validation and any explicitly approved scoped runtime check, then inspect the rendered delta.
   Observe at runtime only the changed service and its dependency closure,
   and only where the Task authorizes it; an unauthorized observation stays
   `NOT_RUN`.

#### Gates

- `bash scripts/validation/validate-docker-compose.sh` succeeds.
- Secret values never enter Compose files, logs, or evidence.

#### Inputs

- Approved Compose specification and current Compose tree.
- Service dependencies, networks, volumes, secrets, health checks, and resource constraints.

### Failure Handling

Stop on unresolved variables, missing secret files, invalid dependency order, or unapproved runtime impact and revert the logical change.

## Outputs

### Artifacts

- A validated Compose change plus exact configuration and safety evidence.

### Handoff

Owning role, policies and related documents:

- [Infrastructure implementer](../../roles/infra-implementer.md)
- [Docker Compose patterns](../docker-compose-patterns/SKILL.md)
- [Infrastructure validation](../infra-validate/SKILL.md)

## Verification

### Checks

- `scripts/validation/validate-docker-compose.sh` passes on the changed stack.
- The delta of `docker compose --env-file .env.example --profile '*' config`, before and after, matches the requested change and nothing else. Without a profile it renders no service, and with the real `.env` it prints secret values.
- No secret value appears in the Compose files, the rendered output, or the evidence.

### Limits

Static validation does not prove that a container starts or stays healthy.
