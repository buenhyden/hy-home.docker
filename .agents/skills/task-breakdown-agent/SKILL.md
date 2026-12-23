---
name: "task-breakdown-agent"
description: "Use when an approved plan needs reversible logical work units with one implementer, acceptance checks, dependencies, and review by risk. Do NOT use it to write the Plan itself (execution-plan-agent), to start the work, or to record a result that has not run."
metadata:
  title: "task-breakdown-agent"
  version: "1.4.5"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-23"
  function_id: "task-breakdown-agent"
  scope: "agentic"
  owner_agent: "workflow-supervisor"
---

# task-breakdown-agent

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

An approved Plan, dependency map, acceptance criteria, and protected-surface decisions must be complete.

### When Not to Use

Do not use it to write the Plan itself (execution-plan-agent), to start the
work, or to record a result that has not run.

## Procedure

### Steps

1. Split work into independently reversible logical units whose combined output satisfies the approved acceptance map.
2. Assign one implementer scope, RED/GREEN evidence, validation set, commit boundary, and review class (independent for high-risk, a primary reviewer who did not write it for medium-risk, author check for low-risk) to each unit.
3. Order dependencies, isolate protected/runtime work, and define the terminal evidence needed before the task can close.

#### Gates

- Each unit maps to one logical commit or explicitly coupled small commit group.
- Implementation and independent review roles remain separate for high-risk units.

#### Inputs

- Approved plan and dependency map.
- Exact files, validation gates, role ownership, review requirements, and rollback boundaries.

### Failure Handling

Return to planning when a unit cannot be made reversible, testable, or independently reviewable without hidden dependencies.

## Outputs

### Artifacts

- Bounded work units suitable for co-located Task evidence and logical commits.

### Handoff

Owning role, policies and related documents:

- [Workflow supervisor](../../roles/workflow-supervisor.md)
- [Execution plan function](../execution-plan-agent/SKILL.md)
- [Agentic policy](../../governance/agentic.md)

## Verification

### Checks

- Every acceptance criterion is covered by at least one work unit.
- Each work unit names one implementer scope, its validation, its commit boundary, and its review class, with an independent reviewer for a high-risk unit.
- Protected or runtime work is isolated into its own unit.

### Limits

The checks prove the Task form, not that the breakdown is complete or its order is right.
