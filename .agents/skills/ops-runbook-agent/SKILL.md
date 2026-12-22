---
name: "ops-runbook-agent"
description: "Use when implemented and verified operational behavior needs an executable runbook with expected signals, recovery, and escalation. Also use it to state the resource, external-contract and operator-acceptance boundary of an external product integration such as the Wiki. Do NOT use it to build a Wiki or record a mock acceptance."
metadata:
  title: "ops-runbook-agent"
  version: "1.5.1"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-15"
  function_id: "ops-runbook-agent"
  scope: "ops"
  owner_agent: "doc-writer"
---

# ops-runbook-agent

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

Operational behavior must be implemented and verified; commands, expected outcomes, rollback, and escalation owners must be known.

### When Not to Use

Commands that are unimplemented, destructive without approval or unverifiable are outside this skill, and design gaps route back to the Spec or Plan.
Building or allocating an external product such as the Wiki is outside this
skill. In this repository the Docker Wiki integration branch is
`NOT_SELECTED` by the owner (owner decision, 2026-12-13), so no Wiki runbook,
resource allocation or acceptance is written here.

## Procedure

### Steps

1. Define when the runbook applies, required access, safety checks, and the exact starting state.
2. For stateful recovery, route the sanitized contract through [stateful recovery contract review](../stateful-recovery-contract-review/SKILL.md) before documenting executable recovery steps.
3. Write ordered commands with expected observations, decision points, and stop conditions grounded in current implementation.
4. Add validation, rollback or recovery, evidence capture, and escalation steps, then test links and commands safely.
5. For an external product integration, name the resources this repository
   owns, the consumer contract and its handoff states, and the operator
   acceptance that one real allowed flow and one refusal must show. Route the
   restore, discard and fence risks of its stateful data through
   [stateful recovery contract review](../stateful-recovery-contract-review/SKILL.md).
   An integration the owner has not selected is reported `NOT_SELECTED` with
   its owner and resume condition; an unobserved flow stays `NOT_RUN` and is
   never replaced by a mock `PASS`.

#### Gates

- Procedures are executable and expected outcomes are observable.
- Rollback/recovery and escalation are explicit.
- Recovery readiness, human approval, and operational evidence remain separate.
- Incident packets use `docs/05.operations/04.incidents/<year>/inc-####-<slug>/`; the paired
  postmortem filename is fixed: Filename: `postmortem.md`.

#### Inputs

- Implemented operational behavior and verification commands.
- Preconditions, safety controls, rollback/recovery steps, and escalation boundary.

### Failure Handling

Do not publish commands that are unimplemented, destructive without approval, or unverifiable; route design gaps back to Spec/Plan. A static readiness review cannot be presented as a successful recovery.

## Outputs

### Artifacts

- One typed runbook at `docs/05.operations/03.runbooks/<NN-domain>/####-<slug>.md` with executable, topic-specific procedure.

### Handoff

Owning role, policies and related documents:

- [Documentation writer](../../roles/doc-writer.md)
- [Operations scope](../../../docs/00.workspace/04.quality/0002-quality-standards.md)
- [Documentation protocol](../../../docs/00.workspace/03.process/0003-documentation-protocol.md)
- [Stateful recovery contract review](../stateful-recovery-contract-review/SKILL.md)

## Verification

### Checks

- Every command has an expected observation and a stop condition.
- Rollback or recovery and escalation steps are present.
- `scripts/validation/check-document-metadata.py --mode check-changed` and `scripts/validation/check-document-links.py --mode alignment` pass for the runbook.

### Limits

A static readiness review cannot be presented as a successful recovery.
