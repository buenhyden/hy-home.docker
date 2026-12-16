---
name: "policy-gate-agent"
description: "Use when a governed change needs a read-only verdict on canonical ownership, typed contracts, protected-surface approval, and evidence. Reach for it when someone asks whether a change passes the gates, which gate failed and who owns the fix, what has not been checked yet, or whether a protected file needs approval before merge. Do NOT use it to run the fix, to review code quality, or to approve a protected surface; it reports the verdict and its owner, and changes nothing."
metadata:
  title: "policy-gate-agent"
  version: "1.5.3"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-01"
  function_id: "policy-gate-agent"
  scope: "agentic"
  owner_agent: "rules-engineer"
---

# policy-gate-agent

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

The governed change, canonical policy owner, typed contract, and applicable approval evidence must be identifiable.

### When Not to Use

The skill description states: "Do NOT use it to run the fix, to review code quality, or to approve a protected surface; it reports the verdict and its owner, and changes nothing."

## Procedure

### Steps

1. Resolve the change to exactly one authority profile and identify its owner, contributors, mandatory reviewers, and rollback.
2. Compare the diff with typed metadata, section, lifecycle, provider, and approval obligations without accepting duplicate policy prose.
3. Return a pass or bounded findings with the exact canonical correction owner,
   naming for each finding the gate that produced it and distinguishing a gate
   that passed from one that was skipped, blocked, or never run.

#### Gates

- One canonical authority governs each policy topic.
- Protected changes have explicit approval and review evidence.

#### Inputs

- Governed change and canonical policy.
- Path authority, precedence, protected-surface approvals, and validation evidence.
- The registered gates that decide the verdict this procedure reports. The typed
  gate DAG in `.github/workflow-contract.yml` owns which gates exist and how they
  compose; the [execution boundary](../../../docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary)
  owns which of them may run locally. Deriving that set by hand invites a verdict
  that no gate actually produced, so read `references/reading-the-gate-dag.md`
  for how to expand it into rows before filling any of them in.

### Failure Handling

Fail closed on ambiguous ownership, conflicting policy, unsafe paths, or missing approvals and escalate to the workflow supervisor.

## Outputs

### Artifacts

- A policy-gate verdict with evidence, owner, and unresolved approvals, in the
  shape of `assets/verdict.md`. Its gate table carries one row per in-scope
  gate, written before the results are known, because a gate with no row is a
  gate nobody looked at.

### Handoff

Owning role, policies and related documents:

- [Rules engineer](../../roles/rules-engineer.md)
- Agent governance artifacts contract (`docs/99.templates/registry.json`)
- [Approval boundaries](../../../docs/00.workspace/04.quality/0001-approval-boundaries.md)
- [Documentation index](../../../docs/README.md)

## Verification

### Checks

- The verdict follows `assets/verdict.md`, with one gate row per in-scope gate.
- Each row says passed, failed, skipped, blocked, or not run, and names the gate that produced it.
- Each finding names exactly one canonical correction owner.

### Limits

A gate that is skipped, blocked or not run is reported as such, never as
passed.
