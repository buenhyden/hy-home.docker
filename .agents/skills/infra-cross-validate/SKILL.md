---
name: "infra-cross-validate"
description: "Use when a proposed infrastructure diff needs independent read-only cross-file review against architecture, operations, security, and rollback contracts. Do NOT use it to run static checks (infra-validate), to apply the change, or to answer a runtime-only question."
metadata:
  title: "infra-cross-validate"
  version: "1.4.1"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-22"
  function_id: "infra-cross-validate"
  scope: "infra"
  owner_agent: "iac-reviewer"
---

# infra-cross-validate

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

A proposed infrastructure diff, declared runtime contract, and static validation evidence must be available for independent review.

### When Not to Use

The skill description states: "Do NOT use it to run static checks (infra-validate), to apply the change, or to answer a runtime-only question."

Applying the infrastructure change is outside this read-only review. Runtime-only questions go to `drift-detector` and security-sensitive gaps to `security-auditor`.

## Procedure

### Steps

1. Trace each changed service, network, volume, secret, health, and resource edge across all affected files.
2. Compare the proposal with architecture and operations contracts, distinguishing pre-change static risk from post-change observed drift.
3. When persistent state or recovery changes, route the sanitized recovery contract through [stateful recovery contract review](../stateful-recovery-contract-review/SKILL.md) before any operational recommendation.
4. Report conflicts and required corrections without applying the infrastructure change.

#### Gates

- Review remains read-only.
- Cross-file dependencies and declared behavior are mutually consistent.
- A recovery-readiness verdict never authorizes or reports an operational restore.

#### Inputs

- Proposed infrastructure diff and declared runtime contract.
- Related architecture, operations, security, and rollback constraints.

### Failure Handling

Mark runtime-only questions for `drift-detector` and security-sensitive gaps for `security-auditor`; never infer live state from configuration. Keep recovery readiness blocked when its required contract facts are missing.

## Outputs

### Artifacts

- Cross-validation findings with exact file evidence, downstream observation needs, and any separate recovery-readiness verdict.

### Handoff

Owning role, policies and related documents:

- [IaC reviewer](../../roles/iac-reviewer.md)
- [Drift detector](../../roles/drift-detector.md)
- [Infrastructure validation](../infra-validate/SKILL.md)
- [Stateful recovery contract review](../stateful-recovery-contract-review/SKILL.md)

## Verification

### Checks

- Every changed service, network, volume, secret, health, and resource edge is traced to each affected file.
- The review leaves the working tree unchanged and reports conflicts with exact file evidence.
- Any recovery-readiness verdict is reported apart from, and never as, an executed restore.

### Limits

The review reads configuration only and never infers live state from it;
runtime-only questions go to `drift-detector`. A recovery-readiness verdict
is not an executed restore.
