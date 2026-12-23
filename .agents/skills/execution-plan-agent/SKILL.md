---
name: "execution-plan-agent"
description: "Use when an approved specification needs an executable plan mapping acceptance criteria to exact files, ordered work, risks, and checks, including the current request's brief, its task-wide question budget and a same-request branch or worktree handoff. Do NOT use it to split an existing Plan into Tasks (task-breakdown-agent), to re-ask a decision already answered, or to merge the authority of two different Tasks."
metadata:
  title: "execution-plan-agent"
  version: "1.6.2"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-23"
  function_id: "execution-plan-agent"
  scope: "agentic"
  owner_agent: "workflow-supervisor"
---

# execution-plan-agent

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

An approved specification and corroborated repository baseline must exist; unresolved decisions that alter scope remain blocking.

### When Not to Use

Interfaces, authority or completion criteria that cannot be made concrete are outside this skill; they return to the specification.
Splitting an existing Plan into Task records belongs to
[task breakdown](../task-breakdown-agent/SKILL.md). A question whose answer is
already recorded in the Task, the brief or the question ledger is not asked
again, and two Tasks with different authority are never joined into one
handoff.

## Procedure

### Steps

The owner role is read-only: it returns the Plan text and the commands below,
and a `workspace-write` contributor named in the Task or the session
controller runs them and records the Plan.

1. Reconcile read-only discovery with the latest request using the
   [request brief](../../governance/agentic.md#request-brief). For a registered
   brief, consume the same request binding, exact paths, affected questions
   and acceptance criteria in the Plan and in each native child's envelope
   from `scripts/operations/work_dispatch.py claim`.
2. Before asking, read the task's question count with
   `python3 -m scripts.lib.hooks.question_ledger status SESSION`. Ask only a
   material question whose answer an affected action needs, through the
   structured question tool, so the shared gateway reserves it against the
   one task budget that the parent, its native children, a resume, a provider
   switch and a linked worktree share. When the budget is spent or the ledger
   refuses, record the item under `unresolved_questions`, hold only its
   affected actions and continue independent work; never repeat it as free
   text.
3. For a branch or worktree handoff of the same request and authority, join
   the task with `python3 -m scripts.lib.hooks.question_ledger task SESSION
   TASK_ID GENERATION` and bind a new brief revision rather than a new
   request; a widened scope is re-confirmed for its added part only.
4. Delegate a unit only to a role in `.agents/roles/` through the
   [delegation contract](../../governance/agentic.md#delegation-contract):
   `work_dispatch.py claim`, the native child of the current session, then
   `settle` or `release`. A role or adapter tool list is not a sandbox; the
   claim's owned paths, the brief check and the provider permission are the
   boundary.
5. Map every acceptance criterion to exact files, implementation steps,
   tests and task evidence without claiming prospective results.
6. Order work by dependency and reversibility, isolating protected or runtime changes into separately approved tasks.
7. Define RED/GREEN checks, review gates, commit boundaries, and terminal completion criteria.

#### Gates

- File scope and ownership are explicit.
- Verification commands prove each acceptance criterion and name skipped/CI-only gates.

#### Inputs

- Approved specification and repository evidence.
- File ownership, dependencies, risks, verification commands, and rollback boundaries.

### Failure Handling

Return to specification when interfaces, authority, or completion criteria cannot be made concrete; do not fill gaps with assumptions.
A missing approved specification, session binding or task id blocks only the
dependent step and is reported as missing input. A question ledger that cannot
be read or locked stops the question, not the independent work.

## Outputs

### Artifacts

- An executable Plan co-located at `docs/03.specs/####-<slug>/plan.md` with exact file map, sequence, risks, and verification ladder.

### Handoff

Owning role, policies and related documents:

- [Workflow supervisor](../../roles/workflow-supervisor.md)
- [Task breakdown](../task-breakdown-agent/SKILL.md)
- [Task checklists](../../../docs/00.workspace/04.quality/0003-task-checklists.md)

## Verification

### Checks

- Every acceptance criterion maps to at least one Work Unit with exact files and a verification command.
- `scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` reports no violation for the Plan.
- Skipped and CI-only gates are named in the Plan.

### Limits

The local checks do not prove skipped or CI-only gates; the Plan names them.
