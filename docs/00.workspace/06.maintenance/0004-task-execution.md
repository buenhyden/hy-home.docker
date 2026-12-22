---
title: "Task Execution Maintenance"
version: "2.0.1"
type: "governance/workspace-maintenance-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-MNT-0004"
created: "2026-12-01"
---

# Task Execution Maintenance

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

How a person plans and runs task work: completion forecasts, the work breakdown and dependency graph of a dispatch plan, native subagent dispatch (claim, settle, release, integrate), shell dispatch, leases, integration, cancellation and managed-execution recovery. Each tool's command line and output contract stays in its script; how an agent dispatches work is agent procedure in `.agents/governance/`.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 대상 자산과 보존 기간(TTL)

##### Prerequisites

Included: `scripts/operations/task_forecast.py`, `scripts/operations/work_dispatch.py`, `scripts/lib/ops/environment_admission.py`, `scripts/lib/ops/dispatch_process.py` and the stores the layout resolver (`scripts/lib/ops/memory_layout.py`) names plus `$XDG_STATE_HOME/hy-home/dispatch/`. Excluded: product services and any approval, gate or Task acceptance. A forecast or dispatch result is never an approval; [approval boundaries](../04.quality/0001-approval-boundaries.md) remain applicable.

#### 정기 점검 및 분석 절차

##### Procedure

###### Task forecasts
<!-- core-payload-level:4 -->

`scripts/operations/task_forecast.py` records P30, P50 and P80 completion
minutes before a task starts, records the outcome once afterwards, and scores
each quantile. P30, P50 and P80 are the times by which the task completes with
probability 0.3, 0.5 and 0.8, not progress shares. A forecast needs
`--assumptions` (including expected blocking waits) and `--reference-class`;
the store counts the completed tasks of the same type and time basis that had
ended before it (`comparable_prior`), and below 20 the forecast is shown as an
`uncalibrated prior`. Records live in the runtime `forecast` store the layout
resolver names (`.workspace-memory/runtime/forecast.sqlite3` after the layout
switch), excluded
from Git and backup. The default time basis is elapsed time; to measure working
time only, use `--time-basis active` and `--active-minutes` on the outcome.

```bash
python3 scripts/operations/task_forecast.py forecast TASK-REF --type ci-run --p30 10 --p50 15 --p80 25 --assumptions "one runner, no queue" --reference-class "hosted CI runs of this repository"
python3 scripts/operations/task_forecast.py observe TASK-REF --status completed --started-at 2026-11-18T10:00:00+09:00 --finished-at 2026-11-18T10:18:00+09:00
python3 scripts/operations/task_forecast.py score --type ci-run --time-basis elapsed
```

A changed estimate adds a revision; existing values cannot be edited or
replaced (REPLACE), and a task with an outcome takes no new estimate. This
protection stops SQL edits only, not dropping triggers or replacing the store
file. Minutes must be finite, and a future finish time or active time longer
than elapsed time is refused. An outcome is completed, failed, cancelled or
blocked (ended waiting on a permission or decision), stores the last revision
fixed before the task started and is scored against it; an outcome whose only
estimates came after the start is refused.
`score` reports per-quantile sample size, the share of actual values at or
under the estimate (coverage) with its 95% Wilson interval, and pinball loss,
counting failed, cancelled and blocked tasks apart as censored samples and
forecasts without an outcome as `open`. It lists each task type and time basis
group; a selection mixing elapsed and active time shows `mixed time bases`,
fewer than 20 completed samples show `insufficient sample`, and a mix of task
types shows `pooled across types`; none reads as a calibrated 80% guarantee.
A forecast error never blocks a commit; under- and over-estimation per group
is read in the observe report. A forecast
is a planning reference, never a deadline, an approval or a reason to skip a
required check, and the completion distribution of parallel work is not the sum
of per-task P80s.

`plan WBS.json --concurrency N [--integration M]` estimates a work breakdown
before it starts. Each unit carries its own P30/P50/P80 minutes, `depends_on`
and an optional external `wait` (approval, runner) that delays the unit without
holding a worker slot. Seeded Monte Carlo runs list-schedule the ready units on
N slots over the dependency graph; P30/P50/P80 are quantiles of the simulated
completion time, so P30 ≤ P50 ≤ P80 holds. The output shows the serial sum and
the critical path of the unit P50s beside them, the assumptions, the
comparable sample (`--type` counts it read-only) and `cold_start` when that
sample is 0. With `--record TASK-REF --type T` the estimate is fixed as a
forecast revision before execution, so it is compared with the outcome later
and never edited.

An outcome may carry its envelope: `--provider` (claude, codex or
antigravity), `--provider-surface`, `--task-id`, `--parent-session`,
`--native-child` and `--occurrence-id`. The same occurrence sent again returns
the recorded outcome (`duplicate: true`) and counts once; a different body
under that occurrence is refused. `--segments` lists a task's resumed attempts
(each with its occurrence ID, interrupted except the last); they are one
sample, their active minutes add up and the gaps between them are reported as
`interruption_minutes`. `--phases` records seconds per `queue`, `setup`,
`check`, `post`, `hook_sync`, `cache_restore`, `cache_save` and
`external_wait`; `score` shows each phase's n and median and a p95 only from
20 or more completed tasks, never from one run. The observe result names the
frozen P30/P50/P80, the samples used and whether the actual time fell within
P80; a failed, cancelled or blocked outcome has no actual minutes and never
enters as a completion of 0 minutes.

`score` opens the store read-only: a missing store is an empty, `cold_start`
score and is not created, and a store of another purpose is refused unchanged.
Samples count within the generation their forecast was admitted in, so after
a generation change (P17) the new generation starts with 0 samples and
`cold_start`; the method and neutral settings stay, earlier calibration is not
restored.

###### Parallel work dispatch
<!-- core-payload-level:4 -->

`scripts/operations/work_dispatch.py` runs the work units of a JSON plan. A unit
is either a shell `command` or a `native` unit, and a plan holds only one kind.
Both name dependencies, owned paths and shared resources (for example
`port:5432`, `registry:writer`). A native plan also names the brief `session`,
`request_revision` and `brief_revision`. No external provider CLI worker, API key, model SDK or USD
budget is involved.

A shell unit runs its `command` in its own Git worktree under bubblewrap with no
network, and its patch is integrated on the base commit. A native unit
`{"id": ..., "native": {"role": "<canonical role>", "provider": "<id>"},
"owned_paths": [...], "depends_on": [...], "timeout": seconds}` is run by a
subagent of the parent's own provider session in the shared work tree. The
`provider` is required and is the parent's: `claude`, `codex` or `antigravity`
(the Provider Registry ids), one per plan, because the dispatcher cannot observe
which session calls it. The dispatcher only brokers it in three steps:
`claim` admits the workspace identity of the main checkout (also from a linked
worktree under `.worktrees/`) and records its `workspace_id` and generation,
runs the brief's `check ... dispatch` for the unit's owned paths, fails
the unit if the brief does not allow it, takes the leases and prints the
envelope for the child (unit, role, provider, owned paths, fence, workspace_id,
generation and brief identity); `settle --child CHILD_ID [--outcome
completed|failed|cancelled]` admits the claim's workspace and generation again,
then checks the changed paths, the HEAD and the lease, frees the leases and
records the provider, child id, claim and settle times, an output digest and
the checks it applied; `release` cancels, and the parent stops the child
itself. A `fenced` identity refuses with `WRITE_FENCED`, `maintenance` with
`STATE_DISALLOWED`, a newer generation with `STALE_GENERATION` and a changed
workspace with `WORKSPACE_MISMATCH`; a refused settle leaves the unit running.
Every settle check runs whatever the child reported: a rewritten `.git`
pointer, a moved HEAD, a change outside ownership or an owned link settles to
`rejected` with each finding in `violations` and a non-zero exit, and
`verification` lists only the checks that passed. Otherwise a failed or
cancelled child settles to `failed` or `cancelled` and is never integrated.
`claim` records the absolute Git and common directories outside the work tree;
`settle` and `integrate` run Git through them, never through a `.git` pointer a
child could rewrite. Before any Git command they compare the Git control files
with the claim snapshot and reject a change without running Git, and they
compare them again after Git returns. Git runs with `core.fsmonitor=false`,
`core.hooksPath=/dev/null`, `core.attributesFile=/dev/null` and
`core.autocrlf=false`, without system or global config and without replace
objects; HEAD is recorded with its tree id, and every tracked path is also
compared by its raw bytes; a configured filter driver
(`filter.*.process|clean|smudge`) or `include`/`includeIf` entry is refused,
also at `claim`. Changes are computed against HEAD with a private index read
outside the repository, and each path's entry and flag in the real index are
part of its digest, so assume-unchanged or skip-worktree hides nothing. A
settled sibling's paths are accepted only while they still match its output
digest. `integrate` runs one gate (control files, HEAD, unsettled changes and
output digests) before its checks and again after them, and fails on any path
or control change between the two. A native child already runs as the same
user as the parent, so these checks protect the integrity of the dispatch
verdict; they are not a privilege boundary. A deliberately adversarial
same-user child is out of scope, since it could also rewrite the claim records
under the user's state directory; the checks catch accidental or careless
out-of-scope writes. A verification token (`HY_HOME_VERIFY_TOKEN`) is cutover control:
native work refuses it with `VERIFY_TOKEN_NOT_DELEGABLE` and never puts it in an
envelope. The child id is the one the provider reported, never one
a script invents. The claim snapshot covers changed, untracked and ignored
files with their index state and mode, plus the `.git` entry, the common
`config`, `info/exclude`, `info/attributes` and `hooks` and the worktree's
`HEAD`, `commondir`, `gitdir`, `config.worktree` and `info/sparse-checkout`; a
change is accepted only under the unit's own paths, a running sibling's owned
paths or the exact paths a settled sibling recorded, and an owned symlink is
refused. Changes inside an ignored or nested-repository directory are not seen, except
in an owned path or a `.venv`, `venv`, `node_modules` or `__pycache__` folder.
`integrate` refuses a plan it already integrated successfully, admits each
claim's generation again, refuses any change since the first claim that no
settled unit recorded, then runs the plan's checks with the parent's own permissions, each
within `integration_timeout`, killing a timed-out check's process group, and
honours `cancel`. The native `timeout` (1 to 86400 seconds, default 1800) is the
lease lifetime. Claim records and leases live outside the work tree, under
`$XDG_STATE_HOME/hy-home/dispatch/`, so a child cannot rewrite them; a state
directory inside the work tree is refused. The plan file must not change
between `claim` and `integrate`, because its digest names the run.
A unit starts only when every dependency succeeded and it holds leases on all its
owned paths and shared resources; each lease carries a rising fencing
generation, and a result from an expired or taken-over lease is refused, as is
a result that changes anything outside its owned paths, renames included. When
a managed shell worker ends, its owned control group and processes are stopped
before its result is read. A failed
unit blocks only its descendants; a cancel stops running workers and the
integration check and starts nothing new. When every shell unit succeeds, the
patches apply in turn to the base commit and the integration check runs again within
`integration_timeout` (default 600 seconds); a worker's success never stands in
for the integrated result. Each daily analysis run removes worker logs and
patches 30 days after a finished run's report and the run folder after 90 days,
keeping a folder that still has a process record for `cleanup`.
Result patches stay in the run folder until then and a person or
integrator applies them to a real branch after checking that the patch's
SHA-256 equals the `sha256` the dispatcher printed. Treat result files as
untrusted data, not permission or acceptance. A worktree separates files only;
the selected managed shell profile adds the resource and namespace controls
described by the environment guide.

```bash
python3 scripts/operations/work_dispatch.py run PLAN.json
python3 scripts/operations/work_dispatch.py cancel
python3 scripts/operations/work_dispatch.py cleanup
python3 scripts/operations/work_dispatch.py claim PLAN.json UNIT
python3 scripts/operations/work_dispatch.py settle PLAN.json UNIT --child CHILD_ID --outcome completed
python3 scripts/operations/work_dispatch.py release PLAN.json UNIT
python3 scripts/operations/work_dispatch.py integrate PLAN.json
```

`run`, `cancel` and `cleanup` serve shell units; `claim`, `settle`, `release`
and `integrate` serve native units.

A native unit runs only as a child of the parent's own provider session. Claude
uses the Agent tool and Codex its native subagents; Codex native observations
are deferred while its subscription is ended. Antigravity (provider id
`antigravity`) has a repository adapter
([provider adapter](../../../.agents/providers/antigravity/provider.md)) and
rendered roles under `.agents/agents/`; its parent starts a child with its
native `invoke_subagent` and passes the claim envelope explicitly, because the
child starts in a fresh context. Two overlapping Antigravity children and
their parent integration have not been observed here, so that runtime remains
`NOT_RUN`; static role files are not that observation. Parallel work through a
model API, an SDK or an external model CLI is not a dispatch route; a plan unit
naming a top-level `provider` is refused, while an ordinary shell `command`
such as a quality tool runs as before.

When a task branch of the same request is handed to another session or
provider, the receiver writes a new brief inside the approval already given
for that request and does not ask again for what was answered there
([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)).
It works from the current branch, the Task and current owners; an earlier
commit whose source reference no longer resolves is not a required input.

The memory, capture and analysis stores, the forecast store and the dispatch
lease store refuse a database of another purpose before any write, through the
read-only purpose check
([shared memory](0003-shared-memory.md#providers-handoff-and-store-purpose)).
Native claim records are JSON files outside the work tree, not a database;
their workspace and generation binding is the admission above.

Shell leases and run records live in the runtime `dispatch` folder the layout
resolver names (`.workspace-memory/runtime/dispatch/` after the layout switch,
`.workspace-capture/dispatch/` before it). `cleanup`
stops the workers of a shell run whose dispatcher died, removes its worktrees and
releases its path leases only after verified owned-resource absence; a native
lease ends at `settle`, `release` or its timeout. Native run reports stay under
the native state directory and are read there by `observe`. Environment
reservations remain charged while a child/control group is live or unknown.
Measure a parallel gain against the same plan with one worker,
setup and integration included, and state the sample size.

##### Verification

Run `python3 scripts/operations/task_forecast.py score --type <type> --time-basis elapsed` and the dispatcher's own run report; a result is untrusted data until its integrated check passes. This guide executes no maintenance command and completes no runtime or owner acceptance.

###### Refresh Triggers
<!-- core-payload-level:4 -->

- A command, store path, limit or exit code of a tool above changes.
- A tool is added to or retired from task execution.

#### 장애 복구 및 롤백 절차

##### Managed execution recovery

The runtime libraries
[`environment_admission.py`](../../../scripts/lib/ops/environment_admission.py)
and [`dispatch_process.py`](../../../scripts/lib/ops/dispatch_process.py)
are maintained through this guide and consumed only by the registered
Compose/LAB/dispatch entrypoints. The [environment guide](../05.environment/0001-onboarding.md#managed-execution-and-shared-resource-admission)
owns setup and boundary semantics; product limits and service lifecycle remain
with product policies and LAB procedures. This registration is documentation
ownership, not execution authorization or acceptance.

The admission store contains private pending/live ownership and numeric
reservations in the host namespace, separate from a dispatch plan's path
leases and a LAB's provenance ledger. Use existing runner status and cleanup
entrypoints for their own runs; never erase the store or expire a token merely
to make capacity available. Before retry, reconcile source/daemon identity,
current ownership and live resources. Keep unknown or inaccessible resources
charged, and report the specific missing observation or permission.

A managed worker starts gated, with durable token and stable process identity.
Cancellation/timeout stops the token-matching control group and namespace before
releasing the reservation. A reused PID, stale process group or mismatched LAB
token is not ownership. After a controller interruption, inspect the recorded
identity and owned resources through the existing recovery path; release only
on verified absence. LAB cleanup keeps unrelated projects and persistent data;
no global prune or automatic operating-root teardown is part of recovery.

The root operating-start command reports a recovery token when its result is
uncertain. Run `python3 scripts/operations/compose-start.py recover --token
<token>` from this checkout. Recovery stops only the matching controller scope
and releases its reservation once every running selected container is
accounted in the current live inventory. A partial start is released and its
missing or failed services are reported as `incomplete_services`; an unknown
controller or unaccounted running container keeps the reservation charged.
A start that was killed before printing its token is recovered by running
`recover` without `--token`, which reconciles each owned start claim whose
process has exited. Recovery accounts running containers against the current
root definition, so a running selected container whose service was removed
or renamed cannot be measured and keeps the claim charged; restore the
definition, recover, then reapply the edit. Recovery never tears down the
operating Compose project.

Changes to these libraries select their mirrored behavior regressions and
actual LAB/Compose/dispatch consumers. A temporary dummy environment can prove
admission, read/write boundaries, readiness and owned cleanup; it does not
prove product authentication, persistence, backup or every service's health.
Record actual commands, scopes and failure dispositions in the current Task,
then delete completed owned probes. Persistent state and tests remain.

#### 중단 조건(Stop Conditions)

- A failed unit blocks only its descendants; a cancel stops running workers and the integration check and starts nothing new ([Parallel work dispatch](#parallel-work-dispatch)).
- A `fenced` identity refuses with `WRITE_FENCED`, `maintenance` with `STATE_DISALLOWED`, a newer generation with `STALE_GENERATION` and a changed workspace with `WORKSPACE_MISMATCH` ([Parallel work dispatch](#parallel-work-dispatch)).
- Never erase the admission store or expire a token merely to make capacity available; keep unknown or inaccessible resources charged and report the specific missing observation or permission ([Managed execution recovery](#managed-execution-recovery)).

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

- [Harness maintenance](0001-harness-maintenance.md)
- [Environment onboarding](../05.environment/0001-onboarding.md)
- [Session observability maintenance](0002-session-observability.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
