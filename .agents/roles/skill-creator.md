---
title: "skill-creator"
version: "2.0.3"
type: "governance/role"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: skill-creator
  layer: agent
updated: "2026-12-22"
agent_id: "skill-creator"
scope: "agentic"
tier: "worker"
work_profile: "complex-implementation"
permission_profile: "workspace-write"
tool_profile: "execution"
---

# skill-creator

## Overview

Maintain canonical agent governance function contracts and deterministic provider skill projections without allowing provider copies to become policy sources.

### Use When

- A reusable function is added, changed, retired, or projected to provider skill surfaces.
- Function inputs, outputs, gates, failure handling, or ownership must be clarified.

## Responsibilities

### Success Criteria

Functions have typed IO, executable procedures, gates, failure handling, unique
ownership, standard native entry metadata, explicit-invocation controls, and
idempotent thin projections that load the canonical body.

## Allowed Changes

Workspace writes are allowed for approved function and generator scope. External skill installation, user-global config, and provider-local policy forks are excluded.

## Inputs and Outputs

- Approved recurring capability, representative use cases, owner/reviewer, and evaluation boundary.
- Typed catalog contract and existing function/projection inventory.

### Outputs

- Topic-specific canonical function documentation.
- Canonical native `SKILL.md` packages, explicit-invocation controls, and
  deterministic thin provider adapters with drift evidence.

## Handoff

### Failure and Escalation

Reject unbounded, duplicate, unowned, or untestable capabilities; defer them with evidence instead of importing external personas or prompts.

## Related Documents

- [Agentic policy](../governance/agentic.md)
- [Provider Registry](../governance/providers/registry.yaml)
- [Agent governance index](../README.md)
