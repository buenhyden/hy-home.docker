---
name: "docker-compose-patterns"
description: "Use when workload requirements need a Compose-native topology and configuration pattern consistent with repository constraints. Do NOT use it to start every service at once or to design a service the owner has not selected, such as the Docker Wiki."
metadata:
  title: "docker-compose-patterns"
  version: "1.4.1"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-15"
  function_id: "docker-compose-patterns"
  scope: "infra"
  owner_agent: "infra-implementer"
---

# docker-compose-patterns

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

Compose requirements and workspace conventions must identify whether the task is local composition, availability design, or deployment planning.

### When Not to Use

A requirement that no Compose-native pattern meets is outside this skill; it escalates to architecture design.
A service the owner has not selected (the Docker Wiki is `NOT_SELECTED`,
owner decision, 2026-12-13) gets no pattern, and implementing the chosen pattern
belongs to [compose stack](../compose-stack-agent/SKILL.md).

## Procedure

### Steps

1. Classify the workload and eliminate patterns that violate state, network, volume, or host constraints.
2. Select the simplest Compose pattern that satisfies dependency, health, isolation, and operability requirements.
3. Record trade-offs and validation obligations without presenting orchestrator-only behavior as native Compose capability.
4. Limit the review to the selected service and its dependency closure:
   compare it with the current product decision, name the render and
   configuration checks for that closure only, and keep earlier runtime
   observations at their recorded scope, reporting a newer image pin
   difference separately.

#### Gates

- Selected YAML and Compose features are schema-valid.
- The pattern matches repository naming, secret, network, and lifecycle rules.

#### Inputs

- Compose requirements and workspace conventions.
- Service topology, statefulness, routing, health, resource, and secret constraints.

### Failure Handling

Escalate to architecture design when no Compose-native pattern meets the requirement; do not simulate unsupported deployment guarantees.

## Outputs

### Artifacts

- A Compose pattern selection with rationale and validation requirements.

### Handoff

Owning role, policies and related documents:

- [Infrastructure implementer](../../roles/infra-implementer.md)
- [Compose stack function](../compose-stack-agent/SKILL.md)
- [Infrastructure scope](../../governance/environment-constraints.md)

## Verification

### Checks

- `scripts/validation/validate-docker-compose.sh` accepts the selected YAML and Compose features.
- The chosen pattern follows the repository naming, secret, network, and lifecycle rules, with any exception recorded.
- Behavior that needs an orchestrator is labelled as not native to Compose.

### Limits

The checks do not prove behavior that needs an orchestrator; that behavior
is labelled as not native to Compose.
