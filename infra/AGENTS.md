---
title: "Infrastructure Agent Guide"
version: "1.0.8"
type: "common/agent-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Infrastructure Agent Guide
  layer: agent
updated: "2026-12-30"
---

# Infrastructure Agent Guide

## Scope

### Allowed Scope

`infra/` holds the service definitions: tier and component directories own
their Compose fragments, build sources and mounted configuration, and the root
`docker-compose.yml` aggregates them through `include`. This guide routes an
agent that changes them. The human guide is [README.md](README.md).

Every Compose fragment, Dockerfile, mounted configuration file and service
README under `infra/`, plus the `infra/*.json` policy inputs.

#### Non-goals

Live container state is out of scope: editing a file never starts, stops or
recreates a service.

### Instruction Precedence

When this guide and the owner of a rule it summarizes disagree, the owner wins
and this guide is corrected
([documentation protocol](../docs/00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd)).
[Bootstrap](../.agents/governance/bootstrap.md#authority-and-precedence)
sets the full precedence order; a folder guide routes only and never overrides
canonical governance or a Stage contract.

## Workflow

### Intake

- [Bootstrap](../.agents/governance/bootstrap.md),
  [agentic governance](../.agents/governance/agentic.md),
  [approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md),
  [environment constraints](../.agents/governance/environment-constraints.md),
  [quality standards](../docs/00.workspace/04.quality/0002-quality-standards.md).
- Roles: [`infra-implementer`](../.agents/roles/infra-implementer.md),
  [`iac-reviewer`](../.agents/roles/iac-reviewer.md),
  [`security-auditor`](../.agents/roles/security-auditor.md),
  [`drift-detector`](../.agents/roles/drift-detector.md).
- Skills: [`docker-compose-patterns`](../.agents/skills/docker-compose-patterns/SKILL.md),
  [`compose-stack-agent`](../.agents/skills/compose-stack-agent/SKILL.md),
  [`infra-validate`](../.agents/skills/infra-validate/SKILL.md),
  [`infra-cross-validate`](../.agents/skills/infra-cross-validate/SKILL.md),
  [`container-threat-modeling`](../.agents/skills/container-threat-modeling/SKILL.md).
- Hook rules: [`block-plaintext-secret-compose`](../.agents/governance/hooks/hookify.block-plaintext-secret-compose.md);
  Claude delivers it through its PreToolUse wrapper `.claude/hooks/docker-compose-pre.sh`,
  Codex through `.codex/hooks.json`, and Antigravity through the generated
  `.agents/hooks.json`.
- Provider loading: [Claude adapter](../.claude/provider.md),
  [Codex adapter](../.codex/provider.md),
  [Antigravity adapter](../.agents/providers/antigravity/provider.md).

### Execution

#### Inspect and Change

- Find the target tier and an existing service pattern first, and follow
  `common-optimizations.yml` for shared settings.
- Add a new fragment to the root `docker-compose.yml` `include` list, give
  each service its `profiles:`, and keep its profile membership in the Compose
  profile vocabulary policy in step.
- Update the service README with the Compose change, using the Service
  Documentation Rubric in [README.md](README.md), and keep the operations
  Guide's `implementation_services` mapping accurate.

#### Local Obligations

- Pin images through their projection or updater owner and record build pins in
  the owning Dockerfile.
- After any edit to a root-included Compose file, comments included, run
  `python3 -m scripts.lib.supply_chain.ledger_rebind --write`, or CI rejects the
  stale hashes. It stops on a changed image or build, which needs the evidence
  that the [security updates README](09-platform-ops/security-updates/README.md)
  describes.
- When a change alters a service, network, port, volume or build stage that a
  diagram shows (`git grep -n "DIAGRAM:START" docs` lists the published ones),
  correct the diagram in the same change, per the
  [documentation protocol](../docs/00.workspace/03.process/0003-documentation-protocol.md#role-specific-authoring).
- After an image change, here or in `labs/`, run
  `bash scripts/operations/sync-tech-stack-versions.sh --write`.

## Boundaries

### Authority

Stop and report when this guide and its canonical owner disagree (the owner
wins and this guide is corrected), when an action needs an approval that
[approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md)
has not granted, or when a required check fails.

### Secrets and External Effects

- Reference secrets only by file or secret name. Never write a secret value
  in Compose, configuration or a README.
- `docker compose up`, `down`, `restart` or any change to live data waits for
  its exact target; once the user names the target, run it without asking
  again. Static validation is the default. The
  [approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md#authorization-source-and-records)
  own the rule.

## Verification

### Checks

- `bash scripts/validation/validate-docker-compose.sh`
- `bash scripts/hardening/check-all-hardening.sh`
- `python3 scripts/validation/check-operations-catalog.py`
- `python3 scripts/validation/check-supply-chain-policy.py`

### Reporting

#### Evidence and Limits

Record each check's command, revision and exit in the current Task, or in the
change description when no Spec applies. These
checks are static or local; they do not prove runtime state, native provider
delivery, remote enforcement or owner acceptance.

#### Handoff

Record progress, decisions and evidence in the same place, and leave the
next owner named there. Human-facing and related documents:

- [Infrastructure README](README.md)
- [Operations index](../docs/05.operations/README.md)
- [Secret management](../secrets/README.md)
