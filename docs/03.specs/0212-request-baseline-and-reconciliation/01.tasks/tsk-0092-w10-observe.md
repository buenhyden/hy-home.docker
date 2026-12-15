---
title: "W10 Observe Task"
version: "0.11.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0212-TSK-0092"
parent_ids:
- "SPEC-0212-PLAN-0001"
created: "2026-11-19"
---

# W10 Observe Task

## Scope

### Objective and Parent

Own criterion 148 and work unit W164 under the [Spec](../spec.md) and
[Plan](../plan.md). Bring observation to the 4.2.0 W10-OBSERVE design with
D12: what the scheduled and interactive runs leave behind is observed and
reaches an owner's fix.

### Inputs and Authority

The direct 2026-11-19 request runs W10-OBSERVE from the git-ignored 4.2.0
package. On 2026-11-19 the owner chose to run an approved local
forget-prune, then, when it removed nothing, to fix its grouping and prune
again, and chose a separate on-demand observe command over extending the
daily analysis. W08-CAPTURE supplies the capture store and W10-REVIEW the
review timing records.

## Execution Log

### Work Performed

#### Observation on 2026-11-19

The first scheduled session analysis ran at 03:00:22 KST and completed
with 128 events and 4 candidates, which observes W157. The daily
`hyhome-backup.service` ran at 03:52:57 KST and failed: the state Restic
repository used 8216 MiB against the 8 GiB `BACKUP_STATE_MAX_GIB` budget,
so Restic was skipped and nothing was copied offsite, while pgBackRest
completed. The journal shows the same failure on 2026-11-13, 14, 17, 18
and 19 and success on 15 and 16. Nothing surfaced it for a week.

#### Prune that removed nothing

On the owner's approval the runbook step 7 command ran once at
2026-11-18T21:45:12Z and exited 0 but removed no snapshot. Restic grouped
the state set by host and paths by default, and the backed-up path list
changed as volumes were added, so its 48 snapshots formed 10 groups of
1 to 13; within each group restic kept the last snapshot of each day, week
and month and, because the counts were not used up, the oldest one, so
nothing was removed. The host set's 34 snapshots, one path and one per day,
were all kept for the same reason. A read-only `stats --mode raw-data` before the run
gave 48 state snapshots and 7.165 GiB, and 34 host snapshots and 682 KiB.
The remote prune in `offsite.sh` already groups by host and tags.

#### Grouping fix

`infra/09-platform-ops/restic/backup.sh` now runs the local forget with
`--group-by host,tags`, the existing confirmation test asserts it, and
RUN-0021 step 7 explains why. The author's hand-built preview said 15 of 48
state and 1 of 34 host snapshots would go; the independent review showed
that it contradicted the real run, because restic also keeps the oldest
snapshot while a count is unused. Restic's own `forget --dry-run` with the
fixed grouping, run read-only through the `restic` service, removes 14 of
48 state snapshots (2026-09-22 12:12 to 2026-11-11 01:07) and no host
snapshot, a subset of the approved target.

#### Prune with the fixed grouping

After PR 1111 merged, the approved command ran once from 2026-11-18T22:23:51Z
to 22:24:18Z and exited 0. Restic removed 14 state snapshots, the same IDs
as its dry run, and no host snapshot; prune removed 352 MiB of blobs and
left 6.855 GiB with 344 MiB unused. Raw data fell from 7.165 to 6.519 GiB
over 34 state snapshots; the host set is unchanged. The budget check
measures the repository on disk, which the read-only commands do not show:
by the removed size it should fall from 8216 MiB to about 7860 MiB, under
the 8192 MiB budget with about 330 MiB of headroom, while the daily size
moved by up to 250 MiB over the last week. The next daily run at 03:42 KST
on 2026-11-20 is the observation of whether it is under budget.

#### Observe command

`scripts/operations/observe.py report` reads, without writing, the capture,
analysis and forecast stores, the dispatch run reports and the journal of
`hyhome-backup.service` and the user unit `hy-home-session-analysis.service`
over a time window, and lists each failure with its owner and next step.
Journal lines are counted, never copied, and the report states its own run
time and what it cannot measure (queue wait, context loading inside agents,
token and money cost). ENVIRONMENT-CONSTRAINTS-R161 and R162 and RUN-0021
state it. Run on this host for 2026-11-12 to 19, it reported in 0.131 s
373 events, 10 incomplete sessions under the known capture gaps, 2 complete
analysis runs, 1 forecast outcome, 4 dispatch runs and 5 failed and 2
finished backups, naming RUN-0021 as the backup owner; the same failures
had taken a week and a manual journal read to find.

#### Observe review and fixes

The fresh-context review of `9cfb6e1ff` returned after 229 s with 35 tool
calls and blocked. Its blocker was a test window fixed to 2026-11-18 UTC
while the forecast outcome and the run report took the test's own clock, so
the suite failed from 2026-11-19 UTC. It also found that analysis failures
never reach the runs table, only `analysis-status.json` (high); incomplete
sessions counted over the whole store, not the window (medium); a
restricted journal or a day without any run reading as clean (medium); and
lows on worker-written run report fields, the runbook step named, store
errors, a reversed window and test gaps. The tests now derive the window
from the current time and seed old records outside it; the report reads
the last analysis status, counts only sessions with events in the window
and merges reasons that differ only in counts, treats a journal hint about
hidden lines, an unreadable or symlinked store and a day with no run as
failures, echoes run report values only when they match a run id, a status
or a Task reference, names RUN-0021 step 4, and refuses a reversed window
and an outside-repository run with exit 2. A rerun of the 7-day report
gave the same 5 failed backups in 0.149 s with the capture gaps grouped by
cause. Round 2, sent at 2026-11-18T22:44:04Z, resolved all nine findings
after 102 s with 6 tool calls and approved with four low follow-ups: a
missed-run check that a randomly delayed backup could trip inside 24 hours,
a forecast reference echoed unchecked, a store reported twice, and the
status file and `degraded.log` outside the unavailable rule. The window for
a missed run is now 29 hours, forecast references are echoed only in Task
form, each unavailable store is reported once, a symlinked status file and
an unreadable `degraded.log` are failures, and the tests take the clock in
`setUp`; the follow-up closed with an author check.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0212-TSK-0092 | draft | ready | #inputs-and-authority |
| SPEC-0212-TSK-0092 | ready | in-progress | #grouping-fix |
| SPEC-0212-TSK-0092 | in-progress | completed | #owner-decision-2026-12-15 |

#### Owner decision 2026-12-15

Source: user

On 2026-12-12 the owner ran RUN-0021 8.5 `forget-prune` on the R2 repository
after the locks ended; SPEC-0276 TSK-0044 records it as E35 (exit 0, 7.06 GB
to 6.82 GB). Remote forget-prune 2026-12-12 records that run with the same
check and resolves Remote forget-prune. In chat on 2026-12-15 the owner
accepted the pending criteria of these records ("모두 수용"), so criterion 148
is accepted and this Task is completed. A forget-prune on 2026-12-15 left
snapshot 34361701 locked; that is a new RUN-0021 8.5 round, not an open row
of this criterion.

### Blockers and Decisions

Correlation of capture events to a Task, and the queue and context-loading
times, are not recorded by any store and stay unmeasured.

## Verification Evidence

### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Scheduled analysis | 148 | W164 | `analysis-status.json` and the analysis runs table | 2026-11-19 03:00 KST run | PASS | Scheduled, complete, 128 events, 4 candidates | required | - |
| Daily backup | 148 | W164 | `journalctl -u hyhome-backup.service` | 2026-11-13 to 19 runs | FAIL | 5 of 7 failed over the 8 GiB state budget; Restic and offsite skipped | required | - |
| First prune | 148 | W164 | Runbook step 7 `forget-prune` | Approved command, both local repositories | FAIL | Exit 0, no snapshot removed: 10 path groups under the keep counts | required | - |
| Grouping RED | 148 | W164 | `test_destructive_restic_actions_need_explicit_confirmation` | New grouping assertion on `ae3c60af8` | FAIL | `--group-by host,tags` missing | required | - |
| Grouping GREEN | 148 | W164 | `test_destructive_restic_actions_need_explicit_confirmation` | Fixed `backup.sh` | PASS | Restic gate tests pass, 1 skipped | required | Grouping RED |
| Grouping review | 148 | W164 | Fresh-context `code-reviewer` review | PR 1111 at `d50615a8c` | PASS | Approve with follow-up: preview contradicted the real run (medium), substring test (low), runbook reason (low); 146 s, 1 round; all three fixed | required | - |
| Restic dry run | 148 | W164 | `restic forget --dry-run` with the fixed grouping | Both local repositories, read-only | PASS | State: remove 14 of 48; host: remove 0 of 34 | required | - |
| Hosted lab isolation | 148 | W164 | `test_no_document_or_script_starts_the_root_with_every_profile` | PR 1111 candidate-core at `a2eb4c866` | FAIL | The whole-stack hook rule from PR 1101 quotes its BLOCKED examples; first selected by this backup change | required | - |
| Lab isolation fixed | 148 | W164 | `test_no_document_or_script_starts_the_root_with_every_profile` | Exemption for the blocking hook rule, like `lab.py` | PASS | Lab isolation tests pass | required | Hosted lab isolation |
| Prune after fix | 148 | W164 | Runbook step 7 `forget-prune` | Approved command after PR 1111, host and tags grouping | PASS | 14 state snapshots removed, IDs equal to the dry run; 352 MiB of blobs removed; raw data 7.165 to 6.519 GiB | required | First prune |
| Observe RED | 148 | W164 | `test_observe` | New tests before the module | FAIL | Import error: no observe module | required | - |
| Observe GREEN | 148 | W164 | `test_observe` | `observe.py` | PASS | 6 tests: window counts, owners and next steps, no log text, window and cost, unreadable journal, empty store | required | Observe RED |
| Real observe report | 148 | W164 | `observe.py report` | This host, 2026-11-12 to 19 | PASS | 5 failed backups with RUN-0021 as owner, known capture gaps, 0.131 s | required | - |
| Observe review | 148 | W164 | Fresh-context `code-reviewer` review | `9cfb6e1ff` | FAIL | Block: 1 blocker, 1 high, 2 medium, 5 low; 229 s, 1 round | required | - |
| Observe fix RED | 148 | W164 | `test_observe` | Rewritten tests on `9cfb6e1ff` | FAIL | 7 failures, 1 error | required | - |
| Observe fix GREEN | 148 | W164 | `test_observe` | Fixed `observe.py` | PASS | 11 tests | required | Observe fix RED |
| Observe re-review | 148 | W164 | Fresh-context `code-reviewer` review | `4194f807e`, round 2 | PASS | Approve with follow-up: nine findings resolved, four low follow-ups fixed; 102 s | required | Observe review |
| Follow-up RED | 148 | W164 | `test_observe` | New tests on `4194f807e` | FAIL | 3 failures, 1 error | required | - |
| Follow-up GREEN | 148 | W164 | `test_observe` | Follow-up fix | PASS | 13 tests | required | Follow-up RED |
| Backup under budget | 148 | W164 | Daily `hyhome-backup.service` | 2026-11-20 03:42 KST run | FAIL | Exit 1: local Restic and checks ran, the state repository ended at 8200 MiB (over 8 GiB), and the offsite copy was refused at the R2 cap (9.41 GB after upload against 9 GB); read from the journal on 2026-11-24 by TSK-0111 | required | - |
| Daily backups after | 148 | W164 | `journalctl -u hyhome-backup.service`, lifecycle and size lines only | 2026-11-21 to 24 runs, read 2026-11-24 by TSK-0111 | FAIL | 4 of 4 failed: 11-21 and 11-24 skipped Restic at 8267 and 8269 MiB of state; 11-22 and 11-23 ran local Restic and checks (8075 and 8208 MiB) but the offsite copy was refused at the R2 cap (9.59 GB after upload against 9 GB, owner limit 10 GB; R2 held 7.75 GB) | required | - |
| Second dry run | 148 | W164 | `restic forget --prune --dry-run` with the step 7 policy | State repository only, read-only, 2026-11-24, after the owner approved one state forget-prune | PASS | Remove 2 of 37 state snapshots (92aae3b4 of 2026-10-08, ed693e17 of 2026-10-10); prune 1.124 GiB; host would also drop 2, so the runbook command covering both sets was not used | required | - |
| Second state prune | 148 | W164 | `restic forget --prune` with the step 7 policy, state set only | Owner approval of 2026-11-24 for one state forget-prune | PASS | Removed IDs equal the dry run; 1.124 GiB pruned; `restic check` on state: no errors, 35 snapshots; restic part 6402 MiB, about 7.1 GiB with pgBackRest against the 8 GiB budget; host and R2 untouched | required | - |
| OpenBao keep RED | 148 | W164 | `test_offsite_script_copies_without_deleting_and_samples_remote_data` | New `--keep-tag hy-home-openbao-w3` assertion on `707451061` | FAIL | The policy grouped by host and tags would have thinned the two distinct RUN-0105 OpenBao snapshots of 2026-10-22 (c07dcd25, 8fe28d5c) to one | required | - |
| OpenBao keep GREEN | 148 | W164 | `test_offsite_script_copies_without_deleting_and_samples_remote_data` | `offsite.sh` with `--keep-tag hy-home-openbao-w3`, PR 1162 | PASS | Test passes; shellcheck clean; RUN-0021 2.2.0 states the exception | required | OpenBao keep RED |
| Remote forget-prune | 148 | W164 | RUN-0021 8.5 `restic-offsite forget-prune` | Owner approval of 2026-11-24, merged `c6aec1ab6`, 11:16 to 11:30 KST | FAIL | Exit 3: 30 of 31 selected snapshots removed (107 to 77; both OpenBao snapshots kept); snapshot d0f50bdd of 2026-10-13 refused, "The object is locked by the bucket policy", so restic stopped before prune and no pack was deleted; R2 stored 7,745,258,882 bytes, unchanged | required | - |
| Remote check after | 148 | W164 | `restic-offsite cmd check` | R2 repository after the refused run | PASS | No errors; 77 snapshots | required | - |
| Daily backup 2026-11-30 | 148 | W164 | `journalctl -u hyhome-backup.service` | HOME, 2026-11-27 to 2026-11-30 | PASS | 4 of 4 runs finished successfully with Restic, checks and the offsite copy | required | Daily backup |
| Backup under budget 2026-11-30 | 148 | W164 | Daily `hyhome-backup.service` | Run of 2026-11-30 03:52 KST | PASS | Exit 0; Restic check found no errors in 15 snapshots and the R2 copy saved | required | Backup under budget |
| Daily backups after 2026-11-30 | 148 | W164 | `journalctl -u hyhome-backup.service`, lifecycle and size lines only | HOME, 2026-11-27 to 2026-11-30 | PASS | 4 of 4 succeeded; no budget or cap refusal | required | Daily backups after |
| Remote forget-prune 2026-12-12 | 148 | W164 | RUN-0021 8.5 `restic-offsite forget-prune` | Owner-run on Linux .13, 2026-12-12 21:4x KST, after the R2 locks ended; recorded as SPEC-0276 TSK-0044 E35; follows Remote forget-prune | PASS | Exit 0: `forget-prune` and `prune` completed; R2 stored 7.06 GB before and 6.82 GB after, with 1.71 GiB unused still under the lock | required | Remote forget-prune |

### Resolution Links

Grouping GREEN resolves Grouping RED, Lab isolation fixed resolves Hosted
lab isolation, Prune after fix resolves First prune, Observe GREEN
resolves Observe RED, Observe fix GREEN resolves Observe fix RED, Observe re-review resolves
Observe review, and Follow-up GREEN resolves Follow-up RED. Remote
forget-prune 2026-12-12 resolves Remote forget-prune with the same check.

## Acceptance Decision

### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 148 | accepted | Scheduled analysis, Grouping GREEN, Prune after fix, Observe GREEN, Real observe report, Remote forget-prune 2026-12-12 | On 2026-11-19 the owner chose to accept once the open required rows are resolved; the last one was resolved by the 2026-12-12 run and the owner accepted on 2026-12-15 (#owner-decision-2026-12-15) | @buenhyden |

### Remaining Conditions

2026-11-30: four consecutive daily backups succeeded with the offsite copy, which resolves the backup rows; the remote forget-prune row stays open until the locked R2 copies unlock around 2026-12-10.

On 2026-11-19 the owner kept criterion 148 pending: the SDLC accepts it only
after its open required rows are resolved; TSK-0095 lists them with their
next check.

The daily backup must show the state repository under budget and the
offsite copy within the R2 cap. Every run from 2026-11-20 to 24 failed
(Backup under budget, Daily backups after): the state repository grew back
over 8 GiB and the R2 copy hits its 9 GB cap while the locked memory copies
of criterion138 remain. On 2026-11-24 the owner approved one state
forget-prune (Second state prune), which brought the state repository to
about 7.1 GiB; the next daily backup must still succeed, and the R2 cap,
which a local prune does not lower, is still open: the approved remote
forget-prune removed 30 snapshots but a locked snapshot stopped it before
prune (Remote forget-prune), so R2 holds the same bytes. Per RUN-0021 8.5 the
run stopped there; the lock was not weakened and no object was deleted
directly. A later 8.5 run after that lock ends, or an R2 cap decision, is the
owner's. Elapsed time does not close these rows.

2026-12-15: none remain. The 2026-12-12 remote forget-prune resolved the last
open row and criterion 148 is accepted (#owner-decision-2026-12-15). Later remote rounds,
including the snapshot 34361701 still locked on 2026-12-15, follow RUN-0021
8.5.

## Handoff

### Promotion Receipt

`backup.sh` and RUN-0021 step 7 hold the grouping rule.

### Next Owner

None since 2026-12-15: criterion 148 is accepted and this Task is completed. RUN-0021 owns later backup budget and remote prune rounds.
