---
title: "n8n Workflow Backup Task"
version: 0.1.1
type: sdlc/task
status: in-progress
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-23"
layer: specs
artifact_id: "SPEC-0006-TSK-0001"
parent_ids:
- "SPEC-0006-PLAN-0001"
created: "2026-12-23"
---

# n8n Workflow Backup Task

## Scope

### Objective and Parent

This Task executes W1 to W3 of [SPEC-0006-PLAN-0001](../plan.md).

### Inputs and Authority

#### Package Approval

Source: user. On 2026-12-23 @buenhyden was shown the design (daily export,
secret check, private repository, no credentials, difference report, restore
procedure and cleanup) and answered "n8n 워크플로 백업 대상을 hy-home.n8n으로
확정" and "n8n 워크플로 백업의 Spec과 구현 PR을 만든다". The answers cover this
package and its pull requests. They cover no merge and no step on the host.

## Execution Log

### Work Performed

- W1: tests were written first and failed, then the script passed them. A trial
  run read the real n8n and pushed to a local throwaway repository, which was
  deleted afterwards. Nothing was sent to GitHub.
- Review: an independent security review of the first version found one blocker:
  the scanner read JSON, where an escaped quote hides most secrets in code. It was
  reproduced with a synthetic value. The scan now reads the decoded text too. The
  eight further defects and the findings of the automated review are fixed with
  tests that failed before. The re-check found the blocker closed and nothing
  against a merge; its three defects before an install (the local history lost
  when GitHub is unreachable, a stop signal taken for a failed step, a restore
  command that zsh misreads) and a pattern with unbounded time are fixed too.
  Short passwords written in an object inside an expression or code can still
  pass; the runbook says so.
- W2, install: on 2026-12-23 the owner added the deploy key, ran the script once
  and enabled the timer. Commit `f48ebdc` of the private repository holds 14
  files in `live/`. Read back, they carry only the kept fields, and a credential
  appears only as its name and id. The installed units equal the source, and the
  temporary folder in the container is gone.
- W3: `buenhyden/hy-home.n8n` pull request 1, merged as `20b7afa`, removed the
  seven unused backup templates and their descriptions.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0006 | draft | approved | #package-approval |
| SPEC-0006-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0006-TSK-0001 | draft | ready | #package-approval |
| SPEC-0006-TSK-0001 | ready | in-progress | #work-performed |

### Blockers and Decisions

- The three workflows that differ today are a finding of the trial, not changed
  here: `Hermes Blog Ingestion` checks the Gateway response with an older, looser
  pattern in its saved version, and the two research mail flows differ in one
  comment.
  `N8nWorkflowDrift` will fire for them after the install until the owner imports
  the sources again.
- The running Prometheus last read its rules on 2026-12-22, so the three alerts
  were not loaded after the install. RUN-0053 step 72 had no reload; it has one
  now. The reload itself is `NOT_RUN` and needs the owner's approval.
- `AI Chat Test` has no source here. It is inactive and is only counted.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0002, AC-0003 | W1 | automated | The script and units of this change | Python 3.12.3 unittest | `python3 -m unittest tests.validation.test_n8n_workflow_backup` | 0 | PASS | This Task, 28 tests, one of them with the real scanner; each failed before its change | true | - |
| E02 | AC-0002 | W1 | observation | The running n8n, 2026-12-23 | The script with a local remote | `python3 -I infra/07-workflow/n8n/backup/workflow_backup.py` | 0 | PASS | This Task: 14 workflows stored, no commit on the second run, 3 different and 1 without a source | true | - |
| E03 | AC-0001 | W2 | observation | The first run to GitHub, 2026-12-23 | Owner-run | `python3 -I infra/07-workflow/n8n/backup/workflow_backup.py` | 0 | PASS | `hy-home.n8n` commit `f48ebdc`: 14 workflows stored; started by hand, not by the timer | true | - |
| E04 | AC-0001 | W2 | observation | The first run of the installed timer, due 2026-12-24 | systemd | - | - | NOT_RUN | Waits for the timer | true | - |
| E05 | AC-0003 | W2 | observation | The three alerts in the running Prometheus | Rules API | - | - | NOT_RUN | Waits for the reload | true | - |
| E06 | AC-0004 | W2 | observation | One restore | Owner-run | - | - | NOT_RUN | Waits for the owner | true | - |

### Resolution Links

E04 to E06 stay open until the timer has run, the rules are loaded and the owner
has restored one workflow.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0004 | undecided | pending | - | - | - | @buenhyden | - |

### Remaining Conditions

E04 to E06 of W2, and the owner's acceptance.

## Handoff

### Promotion Receipt

Pending. The rules and the procedure are already in POL-0053 and RUN-0053 in this
change.

### Next Owner

@buenhyden, for the rule reload in RUN-0053 step 72 and the restore in step 73.
