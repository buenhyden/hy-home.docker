---
title: "n8n Workflow Backup Task"
version: 0.1.7
type: sdlc/task
status: completed
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-26"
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
- W2, alerts: on 2026-12-23 the rules passed `promtool` and Prometheus read them
  without a restart. The three alerts were loaded, and `N8nWorkflowDrift` went
  pending for the known differences.
- W2, differences: the owner ordered the three workflows aligned. Only the code of
  the one differing node was replaced in each, so credentials, settings and tags
  stayed. The two mail flows then ran on schedule with success. The Hermes
  webhook still refuses a request without its header; no real report has passed
  the new version yet (`NOT_RUN`). Commit `6290697` records the result, the
  difference count is 0 and the alert is inactive.
- W2, restore: on the owner's instruction the inactive `AI Chat Test` was restored
  from commit `f48ebdc` with the command of RUN-0053 step 73. It stayed inactive,
  equals the commit, kept its four credential links, and no other workflow
  changed.
- W2, timer: the first run of the installed timer started on 2026-12-24 04:44:54 KST and
  ended with success at 04:47:41. It read 14 workflows and made no commit, because
  nothing had changed since `6290697`.
- After that run two workflows of SPEC-0007 were added to n8n, so the next timer run
  has a change to commit.
- W2, failure: the timer run of 2026-12-25 started at 04:42:29 KST and failed at 04:47:33
  with `n8n export: TimeoutExpired`. Nothing was committed. The host had no free memory
  and no free swap, and the full backup, which started at 03:40, was still running.
- The timer moves from 04:40 to 05:45 KST. This gives room for a long full backup and is
  no remedy for that failure: in the journal since 2026-11-20 the full backup ends within
  ten minutes, except for 92 minutes on 2026-12-24 and the 252 minutes until it was
  stopped on 2026-12-25. The cause was the memory of the host, which was still short at
  05:45. The limit of 300 s stays.
- W2, new timer: the owner installed it on 2026-12-25. It ran at once, at 11:21:12 KST, for
  the missed time and failed at 11:26:16 with the same timeout, while the full backup and
  a database test of this work loaded the disk. The owner started the service again at
  11:55:51, and it stored 16 workflows and committed 6. The next timer run is due on
  2026-12-26 at 05:53 KST.
- W2, timer commit (2026-12-26): the scheduled timer run started at 05:49:58 KST and
  finished at 05:51:41 with `workflows=17 committed=5`, resolving E07. It reported four
  workflows differing from `origin/main` (from pull requests 1848 and 1849 merged the night
  before). After the four workflows were imported and published during the 11:00 KST quiet
  window, a follow-up run at 11:02 KST committed those four updates (`workflows=17
  committed=4`) and reported `drifted_workflows=0`.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0006 | draft | approved | #package-approval |
| SPEC-0006-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0006-TSK-0001 | draft | ready | #package-approval |
| SPEC-0006-TSK-0001 | ready | in-progress | #work-performed |
| SPEC-0006-TSK-0001 | in-progress | completed | #acceptance-decision |

### Blockers and Decisions

- The three workflows that differed were a finding of the trial and are aligned
  now: `Hermes Blog Ingestion` checked the Gateway response with an older, looser
  pattern in its saved version, and the two research mail flows differed in one
  comment. The sources hold no credential links, so importing them as they are
  would break the links; RUN-0053 says so now.
- The running Prometheus last read its rules on 2026-12-22, so the three alerts
  were not loaded after the install. RUN-0053 step 72 had no reload; it has one
  now, and the owner approved the reload.
- `AI Chat Test` has no source here. It is inactive and is only counted.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0002, AC-0003 | W1 | automated | The script and units of this change | Python 3.12.3 unittest | `python3 -m unittest tests.validation.test_n8n_workflow_backup` | 0 | PASS | This Task, 28 tests, one of them with the real scanner; each failed before its change | true | - |
| E02 | AC-0002 | W1 | observation | The running n8n, 2026-12-23 | The script with a local remote | `python3 -I infra/07-workflow/n8n/backup/workflow_backup.py` | 0 | PASS | This Task: 14 workflows stored, no commit on the second run, 3 different and 1 without a source | true | - |
| E03 | AC-0001 | W2 | observation | The first run to GitHub, 2026-12-23 | Owner-run | `python3 -I infra/07-workflow/n8n/backup/workflow_backup.py` | 0 | PASS | `hy-home.n8n` commit `f48ebdc`: 14 workflows stored; started by hand, not by the timer | true | - |
| E04 | AC-0001 | W2 | observation | The first run of the installed timer, due 2026-12-24 | systemd | `hyhome-n8n-workflow-backup.service` | 0 | PASS | Unit journal: `workflows=14 committed=0`; an unchanged n8n made no commit | true | - |
| E05 | AC-0003 | W2 | observation | The three alerts in the running Prometheus, 2026-12-23 | Rules API | `wget -qO- http://localhost:9090/api/v1/rules` | 0 | PASS | Loaded without an error; the difference alert went pending and cleared. The failure and missing-run alerts have fired only in the timing tests | true | - |
| E06 | AC-0004 | W2 | observation | One restore, 2026-12-23 | Run on the owner's instruction | `n8n import:workflow --activeState=false` | 0 | PASS | `AI Chat Test` from `f48ebdc`: inactive, equal to the commit, four credential links kept | true | - |
| E07 | AC-0001 | W2 | observation | A changed workflow committed by the timer, due 2026-12-25 | systemd | `hyhome-n8n-workflow-backup.service` | 1 | FAIL | Unit journal: `n8n export: TimeoutExpired`, nothing committed; waits for the next run | true | - |
| E08 | AC-0001 | W2 | observation | Changed workflows committed by the service, started by hand 2026-12-25 11:55 KST | systemd | `hyhome-n8n-workflow-backup.service` | 0 | PASS | Unit journal: `workflows=16 committed=6`; the timer itself has not committed a change yet | true | - |
| E09 | AC-0001 | W2 | observation | Changed workflows committed by the scheduled timer on 2026-12-26 05:49:58–05:51:41 KST | systemd | `hyhome-n8n-workflow-backup.service` | 0 | PASS | Unit journal: `workflows=17 committed=5`; four drifts matched unimported PRs 1848–1849 | true | E07 |
| E10 | AC-0003 | W2 | observation | Post-sync backup run on 2026-12-26 11:02 KST after aligning the four drifted workflows | Python 3.12.3 | `/usr/bin/python3 -I infra/07-workflow/n8n/backup/workflow_backup.py` | 0 | PASS | `workflows=17 committed=4`, `drifted_workflows=0`, `last_run_success=1` | false | - |
| E11 | AC-0002 | W3 | observation | Cleanup of unused backup templates in private repository `buenhyden/hy-home.n8n`, 2026-12-23 | GitHub PR 1 | - | 0 | PASS | `buenhyden/hy-home.n8n` merge `20b7afa`: seven unused backup templates and their descriptions removed | true | - |

### Resolution Links

E09 resolves E07: the scheduled timer committed changed workflows cleanly on 2026-12-26.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | accepted | E03, E04, E09 | Owner accepted, 2026-12-26 | @buenhyden | @buenhyden | - |
| AC-0002 | accept | accepted | E01, E02, E11 | Owner accepted, 2026-12-26 | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E01, E05, E10 | Owner accepted, 2026-12-26 | @buenhyden | @buenhyden | - |
| AC-0004 | accept | accepted | E06 | Owner accepted, 2026-12-26 | @buenhyden | @buenhyden | - |

### Remaining Conditions

None.

## Handoff

### Promotion Receipt

- AC-0001 to AC-0004 (W1–W3): [POL-0053](../../../05.operations/02.policies/08.workflows-and-automation/0053-n8n.md) (`R73`–`R75`), [RUN-0053](../../../05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md), and [n8n README](../../../../infra/07-workflow/n8n/README.md) hold the durable rules, restore/install procedures, and backup interface; `buenhyden/hy-home.n8n` commit `20b7afa` retired the unused templates.

### Next Owner

@buenhyden, for the separately approved retirement of the package.
