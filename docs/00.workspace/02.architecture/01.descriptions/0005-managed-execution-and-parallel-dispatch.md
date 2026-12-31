---
title: "Managed Task Execution, Dispatch and Host Admission Architecture"
version: "0.1.1"
type: "governance/workspace-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
artifact_id: "WS-AD-0005"
created: "2026-12-30"
---

# Managed Task Execution, Dispatch and Host Admission Architecture

## 이해관계자와 관심사

Parallel agent execution, isolated shell workers, LAB topologies, and root
Docker Compose starts share one physical host (CPU, memory, disk, ports, and
repository files). Without explicit forecasting, non-overlapping file leases,
and host-scoped resource admission, concurrent work corrupts dirty worktrees,
over-commits host memory/disk, or leaves orphaned containers and processes.

- **Owner (`@buenhyden`)**: requires bounded host resource reservations,
  explicit recovery tokens for uncertain starts, and strict separation between
  worktrees, LAB sandboxes, and HOME operating services.
- **Orchestrating Agent**: requires dependency-aware scheduling, non-overlapping
  path/resource leases, brief-checked native subagent brokering, and
  reproducible post-integration verification.
- **Maintainer**: requires calibrated completion forecasts (`P30`/`P50`/`P80`)
  and safe cleanup that only removes verified token-owned resources.

## 제어 평면 및 시스템 경계

Inside the control plane are the completion forecast engine
(`scripts/operations/task_forecast.py`), the parallel work dispatcher
(`scripts/operations/work_dispatch.py`), the managed process and host admission
libraries (`scripts/lib/ops/dispatch_process.py`,
`scripts/lib/ops/environment_admission.py`), the admission-gated Compose and
LAB entrypoints (`scripts/operations/compose-start.py`,
`scripts/operations/lab.py`), the private host admission store under
`~/.hy-home-execution/`, the native dispatch claim/lease store under
`$XDG_STATE_HOME/hy-home/dispatch/`, and the runtime forecast/shell-dispatch
stores resolved by `scripts/lib/ops/memory_layout.py`.

Outside the control plane are unmanaged host processes, another user's Docker
or OS allocations, provider model billing/transport controls, and root
operating secret custody.

## 구성 요소와 인터페이스

### Building Blocks

| Component | Responsibility |
| --- | --- |
| [`scripts/operations/task_forecast.py`](../../../../scripts/operations/task_forecast.py) | Append-only `P30`/`P50`/`P80` completion forecasts, seeded Monte Carlo WBS DAG scheduling (`plan`), outcome recording (`completed`, `failed`, `cancelled`, `blocked`), phase timing, and Wilson-interval/pinball scoring (`score`) in `.workspace-memory/runtime/forecast.sqlite3` |
| [`scripts/operations/work_dispatch.py`](../../../../scripts/operations/work_dispatch.py) | Executes JSON plans of either shell `command` units (`run`, `cancel`, `cleanup`) or `native` provider subagent units (`claim`, `settle`, `release`, `integrate`), enforcing dependency graphs, rising fencing-generation leases, and integration checks |
| [`scripts/lib/ops/dispatch_process.py`](../../../../scripts/lib/ops/dispatch_process.py) | Launches gated plain shell workers inside token-named user systemd cgroups (`/usr/bin/systemd-run --user`) and allowlisted Bubblewrap (`/usr/bin/bwrap`) filesystem/network boundaries with stable PID/start-time/boot identity |
| [`scripts/lib/ops/environment_admission.py`](../../../../scripts/lib/ops/environment_admission.py) | Private host-namespace resource admission ledger under `~/.hy-home-execution/` coordinating atomic pending/live CPU, memory, and disk reservations across dispatch, LAB, and root Compose starts |
| [`scripts/operations/compose-start.py`](../../../../scripts/operations/compose-start.py) and [`scripts/lib/ops/compose_start.py`](../../../../scripts/lib/ops/compose_start.py) | Admission-gated root Compose start and `recover [--token <token>]` handoff that reconciles live containers against the current root definition |
| [`scripts/operations/lab.py`](../../../../scripts/operations/lab.py) | Admission-gated LAB lifecycle entrypoint preserving per-LAB provenance ledgers and non-destructive cleanup boundaries |

**Diagram — How Work Is Dispatched and Admitted**

- **Scope**: the programs that estimate, start and account for a unit of work. The
  steps of each path are in the Runtime View.
- **Audience**: maintainers and infrastructure reviewers.
- **Legend**: in the figure. The highlighted program runs shell units; the parent
  starts a native child, and the program claims and settles it.

<!-- DIAGRAM:START id="dispatch-and-admission" type="architecture" sources="scripts/manifest.yaml"
mermaid:
flowchart LR
  plan["Work plan<br/>JSON"]
  forecast["task_forecast<br/>completion estimate"]
  dispatch["work_dispatch<br/>leases, integration"]
  brief["request_brief<br/>scope and paths"]
  worker["Shell worker<br/>worktree, cgroup, bwrap"]
  child["Native subagent<br/>parent's provider"]
  claims[("Claims and leases<br/>private state")]
  admission["environment_admission<br/>CPU, memory, disk"]
  starts["compose-start, lab<br/>root and LAB starts"]
  plan ==>|"estimate"| forecast
  plan ==>|"units"| dispatch
  dispatch ==>|"check, native"| brief
  dispatch ==>|"run"| worker
  dispatch ==>|"claim"| child
  dispatch ==>|"record"| claims
  dispatch ==>|"reserve, shell"| admission
  starts ==>|"reserve"| admission
-->
![Work dispatch: work_dispatch runs shell workers with a host reservation, checks a native unit before it hands out a claim, and shares the reservation ledger with Compose and LAB starts](../03.diagrams/dispatch-and-admission.svg)
<!-- DIAGRAM:END -->

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Forecast CLI | [`task_forecast.py`](../../../../scripts/operations/task_forecast.py) | Maintainers, agents, and `observe.py report` | [Task Execution Maintenance](../../06.maintenance/0004-task-execution.md#task-forecasts) | Refuses SQL overwrites, post-start-only estimates, future finish times, or foreign-purpose stores |
| Native dispatch broker | [`work_dispatch.py`](../../../../scripts/operations/work_dispatch.py) (`claim`, `settle`, `release`, `integrate`) | Parent provider sessions (Claude, Codex, Antigravity) | [Task Execution Maintenance](../../06.maintenance/0004-task-execution.md#parallel-work-dispatch) and [`request_brief.py`](../../../../scripts/lib/hooks/request_brief.py) | Rejects brief violation, `HY_HOME_VERIFY_TOKEN` delegation (`VERIFY_TOKEN_NOT_DELEGABLE`), rewritten `.git` controls, moved `HEAD`, out-of-scope edits, or stale generation (`STALE_GENERATION`) |
| Shell worker launcher | [`dispatch_process.py`](../../../../scripts/lib/ops/dispatch_process.py) | `work_dispatch.py run` | [Environment Onboarding](../../05.environment/0001-onboarding.md#managed-execution-and-shared-resource-admission) | Refuses execution when `systemd-run --user` or `bwrap` is absent rather than falling back to an unrestricted process |
| Host admission store | [`environment_admission.py`](../../../../scripts/lib/ops/environment_admission.py) | `work_dispatch.py`, `compose-start.py`, `lab.py` | [Environment Onboarding](../../05.environment/0001-onboarding.md#managed-execution-and-shared-resource-admission) and [Task Execution Maintenance](../../06.maintenance/0004-task-execution.md#managed-execution-recovery) | Refuses start on missing capacity data or exceeded ceilings; keeps uncertain/interrupted reservations charged until verified absence |

## 실행·수명주기 관점

### Runtime View

1. **Forecast & plan**: before execution, `task_forecast.py plan` simulates
   parallel WBS completion quantiles and optionally freezes a forecast revision
   in the current generation.
2. **Shell unit path**: `work_dispatch.py run` acquires host admission and
   path/resource leases, spawns each ready unit in a disposable Git worktree
   under a token-named user cgroup and network-less Bubblewrap sandbox (at most
   2 representative workers, 1 CPU / 512 MiB memory / 256 MiB scratch / 600s
   cap), stops the cgroup before reading outputs, applies patches to the base
   commit, and runs the integration check within `integration_timeout`.
3. **Native subagent path**: `claim` validates workspace generation and request
   brief scope, records Git control-file snapshots outside the worktree under
   `$XDG_STATE_HOME/hy-home/dispatch/`, and returns a claim envelope. After the
   child finishes, `settle` verifies Git control files, `HEAD`, index flags,
   and raw file bytes through external Git directory paths before freeing
   leases. `integrate` verifies no unrecorded drift occurred and runs
   integration checks with parent permissions.
4. **Root Compose / LAB path**: `compose-start.py` and `lab.py` reserve host
   CPU/memory/disk atomically, compute dependency closures, and hand accounting
   to a verified live container snapshot upon successful start.

### Deployment View

Host admission binds to the real machine under `~/.hy-home-execution/` across
independent clones, while workspace identity binds to the real Git common
directory so linked worktrees share workspace state. Native dispatch claims
live outside the worktree under `$XDG_STATE_HOME/hy-home/dispatch/` (a state
directory inside the worktree is refused). Shell dispatch logs and patches
expire after 30 days and run folders after 90 days via daily session analysis.

### Failure and Recovery

- A failed dispatch unit blocks only its descendants; `cancel` stops running
  worker control groups and integration checks without starting new units.
- `work_dispatch.py cleanup` terminates orphaned shell workers, removes
  disposable worktrees, and releases leases only after verified resource
  absence matching the token and stable process identity.
- Uncertain root Compose starts retain their host reservation until
  `compose-start.py recover [--token <token>]` reconciles running selected
  containers against the current root definition; recovery never tears down the
  operating HOME project.

## 품질 속성 및 제약

### Constraints

- Parallel work through external model APIs, model SDKs, or external model CLIs
  is prohibited; a plan unit naming a top-level `provider` is refused.
- A branch, worktree, or LAB name provides source separation only, never OS,
  network, or Docker isolation.
- Never erase `~/.hy-home-execution/` or expire tokens to fabricate capacity.

### Quality Attributes

- **Containment**: managed shell workers enforce CPU/memory/runtime limits via
  systemd user cgroups and exclude home data, Docker sockets, and network via
  Bubblewrap.
- **Verdict Integrity**: native `claim`/`settle`/`integrate` runs Git with
  isolated config/hooks/attributes and checks raw bytes and index flags before
  and after integration checks.
- **Honest Accounting**: forecasts label fewer than 20 completed samples
  `insufficient sample` (`cold_start` at 0), and censored outcomes never enter
  as 0-minute completions.

### Risks

- A native subagent executes as the same OS user as its parent; dispatch checks
  catch accidental or out-of-scope edits but are not a privilege boundary
  against an adversarial same-user process.
- Overlapping Antigravity subagent dispatch and parent integration remain
  `NOT_RUN` (static rendered roles under `.agents/agents/` are not runtime
  evidence).
- Host admission covers only registered entrypoints; unmanaged processes or
  other users can consume host resources outside its ledger.

### Trade-offs

- Refusing plain shell execution when `systemd-run --user` or `bwrap` is
  missing reduces portability to minimal hosts, trading convenience for
  fail-closed containment.
- Conservatively reserving all admissible disk during root operating starts
  serializes concurrent root starts, trading concurrency for protection against
  unbounded disk contention without a serving-lifetime disk quota.

## Related Documents

### Decisions

- [WS-ADR-0001 Canonical Agent Governance Home](../02.decisions/0001-canonical-agent-governance-home.md)
- [WS-ADR-0006 Shared Agent Memory Store](../02.decisions/0006-shared-agent-memory-store.md)

### Requirement Mapping

- [REQ-0015 Agent Governance Standardization](../../../01.requirements/0015-agent-governance-standardization.md)
- [REQ-0018 Home and Development Host Requirements](../../../01.requirements/0018-home-development-host.md)

### Currentness and Lineage

- [WS-AD-0004 Shared Agent Memory and Session Observability](0004-shared-memory-and-session-observability.md)
- [Environment Onboarding](../../05.environment/0001-onboarding.md)
- [Harness Maintenance](../../06.maintenance/0001-harness-maintenance.md)
- [Task Execution Maintenance](../../06.maintenance/0004-task-execution.md)
- [Approval Boundaries](../../04.quality/0001-approval-boundaries.md)
- [Git Workflow Governance](../../03.process/0004-git-workflow.md)

### Evolution

- Any new managed launcher or parallel worker route integrates with
  `environment_admission.py`, `memory_layout.py`, and `observe.py` so resource
  accounting and failure diagnostics remain unified.
