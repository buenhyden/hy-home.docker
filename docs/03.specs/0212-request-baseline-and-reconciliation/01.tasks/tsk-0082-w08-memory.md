---
title: "W08 Shared Memory Task"
version: "0.9.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0212-TSK-0082"
parent_ids:
- "SPEC-0212-PLAN-0001"
created: "2026-11-18"
---

# W08 Shared Memory Task

## Scope

### Objective and Parent

Own criterion 138 and work units W148 to W151 under the [Spec](../spec.md)
and [Plan](../plan.md). Bring the shared agent memory to the 4.2.0
W08-MEMORY design: restore capacity admission for the daily memory
snapshots that D-11 in [TSK-0067](tsk-0067-w00-delta-gap-closure.md#new-items)
assigned here, and add the D06 record semantics the store lacks.

### Inputs and Authority

The direct 2026-11-18 request runs W08-MEMORY from the git-ignored 4.2.0
package, with designs D06 and D16. On 2026-11-18 the owner chose to charge
each snapshot its actual memory export size, and to implement the full D06
record semantics with an explicit migration. Live backup runs, a reconcile
of the real ledger and changes to the real store each need their own
approval of that exact target.

## Execution Log

### Work Performed

#### Gap analysis

`scripts/operations/agent_memory.py` (SPEC-0236) already keeps one store per
clone at the Git common directory, refuses another repository's CLI, writes
immutable revisions under a compare-and-swap expected revision, records
conflicts, binds a request key to a digest of the whole request, separates
busy, full and capacity errors, and pins sources with a reuse state. It
holds no Task approval or status. It uses a rollback journal because the
linked SQLite is 3.45.1 in both the system and controller Python, which has
neither the WAL-reset fix of 3.51.3 nor a listed backport; Node links 3.53.4
but does not write the store.

D06 items it lacks: a baseline identity with default exclusion of other
baselines, a record kind separate from the time tier, validity times,
supersession and invalidation links, and selective export and erase. The
`usage` command reports the read-only connection's default page limit
instead of the enforced write limit.

D-11 is an accepted requirement left unmet. The capacity ledger charged
every snapshot and local copy 64 MiB against the 1 GiB allocation. A
read-only `usage` on 2026-11-18 showed 60 external snapshots charged
4,026,531,840 bytes, generation 1 and zero available bytes, so each daily
memory export was refused with exit 4 and dropped with a warning since
2026-11-11, and memory was missing from the daily snapshots.

#### W148 design

The backup inventory already reads the memory export size of each snapshot
from `restic ls --json` and bounds it to 64 MiB. Pass that size into the
inventory and charge it: an external allocation now requires
`memory_bytes` from 1 byte to 64 MiB and charges exactly that. Reservations
keep 64 MiB per new snapshot, local copies keep their 64 MiB charge, and
compression or deduplication still earns no credit. Settlement may never
lower an existing charge; only a reconciliation from a complete inventory
recalculates charges, and it replaces every allocation, so earlier 64 MiB
rows convert on the next reconcile without a separate migration. The daily
orchestrator reconciles before admitting the export, and any refused or
failed export now fails the run. Reverting the change restores the fixed
charge and the warning path.

ENVIRONMENT-CONSTRAINTS-R98, its prose, RUN-0021 and the Restic README
state the new charge. PR 1085 merged W148 as `b3f589aff`.

#### W149 memory excluded from backups

On 2026-11-18, while W149 was moving the daily snapshots onto the admission
route, the owner directed that `.workspace-memory` be excluded from backups
and that its earlier backups be removed. That withdraws the D-11 requirement
for daily memory snapshots, so the admission route work was discarded
before any commit. The only path that put memory into a backup was the
orchestrator step that staged `agent-memory.sqlite3` into the exports
directory; neither `.workspace-memory` nor the checkout is in a Restic
include list. The step, including the W148 reconcile before it, is removed.
R113, its prose, RUN-0021 and the Restic README state the exclusion.

The owner then directed removal of the memory backup code, its documents,
tests and QA routes, keeping the store and its put, get and search
commands. Removed: `memory_backup.py`, `memory_local.py`, the `backup`,
`restore` and `backup-run` commands, the Restic `budget-backup` and
`budget-copy` admission branches, their three test modules and their
workflow-contract and manifest entries. The capacity ledger no longer
charges backup copies or snapshots; `capacity reconcile` takes no inventory
and drops allocations that earlier backups left. The exclusion contract test
added above was removed with the rest, since no memory backup route remains
to guard. ENVIRONMENT-CONSTRAINTS drops R94, R95, R98, R99, R112, R113 and
R114 and amends R97, R100, R108 and R111; RUN-0021, the Restic README and
ADR-0049's Impacts are amended in place.

Earlier memory backups exist in the local state repository, as offsite R2
copies and possibly as manual files. Local snapshots can be rewritten
without the export and pruned. R2 objects under the 30-day bucket lock
cannot be deleted until their lock expires. The removal is destructive, so
it runs only after the exact targets are listed and confirmed.

On 2026-11-18 the owner confirmed the local and ledger removal now and the
R2 removal after its lock expires. The 30 local state snapshots holding
`/src/state/exports/agent-memory.sqlite3` were rewritten without it by
`restic rewrite --forget --exclude` through the restic service entrypoint,
since `backup.sh` has no rewrite route. `prune` and then
`prune --max-unused 0` removed the unreferenced data, and `restic check`
found no errors. `capacity reconcile` then cleared the 60 allocations that
the earlier snapshots left in the real ledger.

The 2026-11-18 daily run failed for a separate reason: the state
repository held 8,289 MiB against its 8 GiB budget, so the Restic backup
was skipped. Retention pruning of that repository is outside this Task and
needs its own approval.

The owner then approved the retention prune. A dry run of the policy
(`--keep-daily 30 --keep-weekly 13 --keep-monthly 12`) listed 6 state and 16
host snapshots, and `backup.sh forget-prune` with its confirmation removed
exactly those; deduplication left only about 2 MiB to free. Measured the way
the daily run measures it, `BACKUP_STATE_REPO_DIR` now holds 8,161 MiB
against the 8,192 MiB budget, with 7,385 MiB in Restic and the rest in
pgBackRest. The next daily run measures after pgBackRest adds a backup, so
it may still skip Restic; raising the budget or shortening a retention
policy is a separate owner decision.

#### W150 D06 record semantics

The store already met D06 on immutable revisions, compare-and-swap writes,
whole-request digests, source pins, conflict preservation, private paths and
the capacity limits; those stay. W150 adds the missing D06 fields to the
provenance metadata of each new revision, so the revisions table and its
rows are unchanged and the request digest covers every new field. A record
now carries a kind (`session-context`, `decision`, `experience`) separate
from the tier, the store baseline, an observation time, an optional validity
window and optional `supersedes` links, with `invalidated_by` derived in
reverse. Default reads return a record only when it is reviewed and
source-current, in the current baseline, valid at `--as-of` and not
superseded by an eligible current record; the reason shows as
`other-baseline`, `outside-validity` or `superseded`. Records without the
new fields derive their kind from the tier and belong to the `initial`
baseline.

A new `store_meta` table holds the schema version and the current baseline.
A new store starts at schema 3; an existing store refuses writes with
`MEMORY_MIGRATION_REQUIRED` and keeps serving reads until an explicit
`migrate`, which adds only `store_meta`. `baseline cutover` moves the store
to a new baseline against the expected one. `export --memory-id` and
`--history` export named records, and `erase` removes every revision,
provenance row and conflict of the named records after `--confirm` repeats
their sorted IDs, with SQLite `secure_delete` on and no claim of journal or
device erasure. `usage` now reports the page limit that writers enforce
instead of a read-only connection's default. ENVIRONMENT-CONSTRAINTS-R124 to
R131 and RUN-0021 state the behavior; the same change drops two enforcement
gap lines and a rule range that still named the removed backup rules.

Removing the backup tests in the W149 change also removed the
`WorktreeStoreTests` class header, so those cases ran inside `StoreTests`;
the header is restored. A rehearsal of the migration on a private copy of
the real store was declined, so the synthetic schema-2 migration test
stands as the migration evidence. The real store (9 records, 15 revisions,
schema 2) needs the owner-approved `migrate` before its next write.

#### W150 migration and W151 cross-provider check

After the merge the owner-approved `migrate` ran on the real store, which
now reports schema 3 with no migration required. For W151, Claude Code
wrote probe `w151-cross-provider-probe` at revision 1. Codex, through
`codex exec` in this workspace, read that revision and wrote revision 2
against it. Claude Code then read revision 2 with Codex as owner. A Claude
write still expecting revision 1 was refused with
`MEMORY_REVISION_CONFLICT`, recorded as a stale-revision conflict, and left
revision 2 in place. A plain `get` hides the probe because its reuse state
is `candidate`, which is the designed behavior. The probe stays in the
store.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0212-TSK-0082 | draft | ready | #inputs-and-authority |
| SPEC-0212-TSK-0082 | ready | in-progress | #w148-design |
| SPEC-0212-TSK-0082 | in-progress | completed | #owner-decision-2026-12-15 |

#### Owner decision 2026-12-15

Source: user

The 30 R2 copies of the memory export are gone. On 2026-12-15 the owner
approved the RUN-0021 8.5.1 run that SPEC-0276 TSK-0070 records as E14:
`memory-export-targets` listed 0 snapshots referencing the export, the
guarded `memory-export-rewrite` was a no-op, and `check` found no errors.
That rewrite procedure, added in commit `af3e9f84d` and accepted with
AC-0080, replaces the manual rewrite and prune planned here. The row R2 removal
observed records that result on W149 and resolves the two open R2 rows; R2
removal replacement review records why the replacement keeps their guarantee.
In chat on 2026-12-15 the owner accepted the pending criteria of these records
("모두 수용"), so criterion 138 is accepted and this Task is completed.

### Blockers and Decisions

No live Docker, Restic or ledger operation ran. The real ledger converts on
the first reconcile after delivery, which a daily run or an approved manual
`capacity reconcile` performs. W148 is high risk; on 2026-11-18 the owner
chose to deliver it without the Q08 independent review, on the local tests
and the hosted candidate checks.

## Verification Evidence

### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Memory baseline | 138 | W148 | memory unittest suites | Capacity, backup, local copy, store, CLI capacity and backup contract modules at `320b17bdd` | PASS | 106 tests, 11 s | required | - |
| Real ledger observation | 138 | W148 | read-only `agent_memory.py usage` | Real store and ledger on 2026-11-18 | PASS | 60 external snapshots at 64 MiB each, 0 bytes available | optional | - |
| Size charge RED | 138 | W148 | capacity and backup charging tests | New size, settlement and inventory cases on the earlier code | FAIL | Six errors and two failures: `memory_bytes` refused, 64 MiB charged, no lower-charge guard | required | - |
| Size charge GREEN | 138 | W148 | capacity and backup charging tests | Size-charged allocations and the settlement guard | PASS | 55 tests; 40 snapshots of 50,000 bytes leave room for a new reservation | required | Size charge RED |
| Daily export RED | 138 | W148 | orchestrator memory step contract | Reconcile, capacity and reconcile-failure cases on the earlier orchestrator | FAIL | Three cases failed: no reconcile, capacity refusal passed | required | - |
| Daily export GREEN | 138 | W148 | orchestrator memory step contract | Reconcile before export; refusal fails the run | PASS | Backup contract tests passed; shellcheck clean | required | Daily export RED |
| Memory regression | 138 | W148 | memory, offsite and backup contract suites | Changed capacity, backup and orchestrator sources | PASS | 119 tests, seven opt-in Docker rehearsals skipped | required | - |
| Exclusion RED | 138 | W149 | orchestrator memory exclusion contract | Exclusion tests on the W148 orchestrator | FAIL | Two failures: the daily run still called `agent_memory.py` and staged the export | required | - |
| Exclusion GREEN | 138 | W149 | orchestrator memory exclusion contract | Orchestrator without the memory step | PASS | Backup contract and memory suites, 127 tests with three opt-in rehearsals skipped; shellcheck clean | required | Exclusion RED |
| Local removal dry run | 138 | W149 | `restic rewrite --dry-run --exclude` on the 30 listed state snapshots | Local state repository on 2026-11-18 | PASS | Would modify 30 snapshots | required | - |
| Local memory removal | 138 | W149 | `restic rewrite --forget --exclude`, `prune`, `prune --max-unused 0`, `restic check`, `restic find` | Local state repository on 2026-11-18 | PASS | 30 snapshots rewritten; 126 MiB pruned, 0 B unused; check clean; no snapshot holds the export | required | - |
| Ledger reconcile | 138 | W149 | `agent_memory.py capacity reconcile` | Real ledger on 2026-11-18 | PASS | Generation 1 to 2, 60 legacy allocations to 0 | required | - |
| Retention prune dry run | 138 | W149 | `restic forget --dry-run` with the daily retention policy | State and host repositories on 2026-11-18 | PASS | Would remove 6 state and 16 host snapshots | optional | - |
| Retention prune | 138 | W149 | `backup.sh forget-prune` and the daily run's `du` budget measure | State and host repositories on 2026-11-18 | PASS | Removed 6 and 16 snapshots, about 2 MiB freed; directory 8,161 of 8,192 MiB | optional | - |
| R2 memory removal | 138 | W149 | rewrite and prune of the 30 R2 copies | R2 repository under the 30-day bucket lock | NOT_RUN | Owner deferred it until the lock expires, about mid-December | required | - |
| D06 records RED | 138 | W150 | `RecordSemanticsTests` and the erase and baseline CLI test | New tests on the pre-change code at `dcdffa56d` | FAIL | Seven errors and one failure: no kind, validity, supersession, baseline, export, erase or migration; reader page limit wrong | required | - |
| D06 records GREEN | 138 | W150 | `RecordSemanticsTests` and the erase and baseline CLI test | D06 store and CLI on `dcdffa56d` | PASS | All eight cases passed | required | D06 records RED |
| D06 regression | 138 | W150 | memory store, CLI, search, capacity and routing suites | D06 store and CLI on `dcdffa56d` | PASS | 147 tests in 60 s | required | - |
| Real store state | 138 | W150 | read-only `agent_memory.py usage` and `list --all` | Real store on 2026-11-18 | PASS | Schema 2, migration required, 9 records and 15 revisions, page limit 16,384 | optional | - |
| Real store migration | 138 | W150 | read-only `agent_memory.py usage` | Real store after the owner-approved `migrate` | PASS | Schema 3, migration not required, 19 revisions | required | - |
| Cross-provider round trip | 138 | W151 | Claude `put`, Codex `get --historical` and `put`, Claude `get --historical` | Probe `w151-cross-provider-probe` in the real store | PASS | Codex read revision 1 by Claude and wrote revision 2; Claude read revision 2 owned by Codex; both Codex commands exited 0 | required | - |
| Cross-provider stale write | 138 | W151 | Claude `put --expected-revision 1` after Codex's write | Same probe | PASS | `MEMORY_REVISION_CONFLICT` at revision 2; conflict stored; revision 2 kept | required | - |
| Daily run without memory | 138 | W149 | `hyhome-backup.timer` run after the W149 merge | Host systemd | NOT_RUN | Last run 2026-11-18 03:57 KST, before the merge; next 2026-11-19 03:52 KST | required | - |
| Backup code removal | 138 | W149 | memory, offsite, backup contract and routing suites; manifest, workflow contract, ruff, shellcheck | Working tree without memory backup code, on `b3f589aff` | PASS | 163 tests in 59 s, seven opt-in Docker rehearsals skipped; manifest and workflow contract PASS | required | - |
| First run without memory | 138 | W149 | `journalctl -u hyhome-backup.service`, memory lines per run | Daily runs of 2026-11-16 to 19 | PASS | 2 memory lines on each of 16, 17 and 18, none on 19; Restic skipped over budget on 19, so snapshot content stays unobserved | required | - |
| R2 memory removal attempt | 138 | W149 | rewrite and prune of the 30 R2 copies | Snapshot `eec729a7` (2026-10-13), owner request 2026-11-19 | FAIL | R2 refused removing the old snapshot file: "The object is locked by the bucket policy"; the R2 copies were uploaded from the 2026-10-20 re-initialization on, so the lock counts from upload. The rewrite left a new snapshot `d0f50bdd` without the export and no lock file; nothing was deleted | required | - |
| Daily run without memory 2026-12-01 | 138 | W149 | `hyhome-backup.timer` run after the W149 merge | Host systemd runs of 2026-11-28 to 2026-12-01; read-only `restic cmd state ls --no-lock` of state snapshot `ed6738fd` (2026-12-01 03:39 KST), recorded under SPEC-0274 TSK-0008 E04 | PASS | Each run finished with Restic backup, check and copy and logged no memory line; `ed6738fd` holds 20,243 entries and no `exports/agent-memory.sqlite3` | required | Daily run without memory |
| R2 removal observed | 138 | W149 | rewrite and prune of the 30 R2 copies | R2 repository on 2026-12-15 through the guarded `memory-export-rewrite` of commit `af3e9f84d` (RUN-0021 8.5.1, owner-approved); recorded as SPEC-0276 TSK-0070 E14; follows R2 memory removal and R2 memory removal attempt | PASS | `memory-export-targets` listed 0 snapshots referencing `/src/state/exports/agent-memory.sqlite3`; `memory-export-rewrite` had nothing to rewrite, exit 0; `check` found no errors, exit 0 | required | R2 memory removal, R2 memory removal attempt |
| R2 removal replacement review | 138 | W149 | review that the replacement procedure keeps the removal guarantee | Commit `af3e9f84d` (`offsite.sh` `memory-export-targets` and `memory-export-rewrite`, stub-restic tests) and the owner's acceptance of SPEC-0276 AC-0080 on 2026-12-15 | PASS | The manual rewrite and prune of the 30 copies is replaced by a listing of every R2 snapshot referencing the export by exact ID and a hash-confirmed rewrite that fails while any reference remains; an empty listing therefore proves the same thing the manual removal was to prove: no R2 snapshot holds the export | required | - |

### Resolution Links

Size charge GREEN resolves Size charge RED, Daily export GREEN resolves
Daily export RED, Exclusion GREEN resolves Exclusion RED and D06 records
GREEN resolves D06 records RED. Daily run without memory 2026-12-01
resolves Daily run without memory. R2 removal observed resolves R2 memory
removal and R2 memory removal attempt with the same check. R2 removal observed
replaces R2 memory removal and R2 memory removal attempt: their manual rewrite
and prune gave way to the guarded `memory-export-rewrite` of commit
`af3e9f84d`, and R2 removal replacement review confirms the replacement keeps
their guarantee.

## Acceptance Decision

### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 138 | accepted | Exclusion GREEN, Local memory removal, Ledger reconcile, D06 records GREEN, Real store migration, Cross-provider round trip, Cross-provider stale write, First run without memory, R2 removal observed, R2 removal replacement review | On 2026-11-19 the owner chose to accept once the open required rows are resolved; R2 removal observed resolved them on 2026-12-15 and the owner accepted that day (#owner-decision-2026-12-15) | @buenhyden |

### Remaining Conditions

On 2026-11-19 the owner kept criterion 138 pending: the SDLC accepts it only
after its open required rows are resolved; TSK-0095 lists them with their
next check. A removal attempt on 2026-11-19 was refused by the R2 lock: 2 of the 30
copies were uploaded at about 20:10 to 20:30 KST on 2026-10-20 and unlock
around then on 2026-11-19, and the other 28 unlock one a day until about
2026-12-10; `eec729a7` then needs a `forget`, since its rewrite
`d0f50bdd` already exists.

W149 still removes the 30 R2 copies of the memory export after their
30-day lock ends. On 2026-11-24 the owner chose one pass after 2026-12-10,
when the last copy unlocks: rewrite without the export, forget the old
snapshots, prune, then check, with the exact targets listed before it runs.
A read-only `restic-offsite snapshots` on 2026-11-24 listed 107 snapshots;
it does not show upload times, so no partial removal was attempted; the local snapshots and the ledger are clean. The first daily run after W149, on 2026-11-19, ran without the memory step
(First run without memory), but Restic was skipped over the state budget,
and the runs of 2026-11-28 to 2026-12-01 completed; state snapshot `ed6738fd` of 2026-12-01 holds no memory export (Daily run without memory 2026-12-01).
W150 and W151 are observed.

2026-12-15: none remain. No R2 snapshot references the memory export (R2
removal observed), and criterion 138 is accepted (#owner-decision-2026-12-15).

## Handoff

### Promotion Receipt

`memory_capacity.py`, `agent_memory.py`, the daily orchestrator,
ENVIRONMENT-CONSTRAINTS section 5 and RUN-0021 hold the W149 behavior; the
W148 size charge was removed with the backup code. `agent_memory.py`,
`memory_cli.py`, ENVIRONMENT-CONSTRAINTS-R124 to R131 and RUN-0021 hold the
W150 record semantics.

### Next Owner

None since 2026-12-15: criterion 138 is accepted and this Task is completed. RUN-0021 8.5.1 keeps the guarded rewrite procedure.
