---
title: "Harness Maintenance"
version: "3.0.8"
type: "governance/workspace-maintenance-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-MNT-0001"
created: "2026-11-19"
---

# Harness Maintenance

## Purpose and Scope

The maintenance entry point for the workspace's local agent tooling. It routes a maintainer to the guide for each area, keeps end-of-work cleanup and the failure branches, and leaves each tool's command line and output contract in its script. How an agent uses these tools is agent procedure in `.agents/governance/`, and product backup and restore stays in
[RUN-0021](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md).

## 대상 자산과 보존 기간(TTL)

### Prerequisites

Included: the local stores under `.workspace-memory/` and the tools the three area guides name. Excluded: product services, backups (the shared memory store is excluded from backup, as RUN-0021 records), and any approval, gate or Task acceptance. No store here is evidence of approval or acceptance.

This active `ws-maintenance-guide` document and its three area guides are the registered documentation owners for the manifest entries that name them. Session capture retains its agent-policy owner. This registration does not grant execution permission or accept those tools;
[approval boundaries](../04.quality/0001-approval-boundaries.md) remain applicable.

### End-of-work cleanup

When a Task or run ends, list what it made outside its durable owners: probes,
one-off tests and scripts, dumps, traces, copied fixtures, temporary request
work under `.workspace-tmp/`
([DOCUMENTATION-PROTOCOL-R266](../03.process/0003-documentation-protocol.md#document-retention-and-retirement))
and any legacy ignored `_workspace/repo-support/<task>/` output. For each, record the
owner, the consumer that still reads it and the condition that ends it
(ENVIRONMENT-CONSTRAINTS R169-R172). Move any lasting conclusion into its
canonical owner first, then remove `.workspace-tmp/` including the directory itself
(`sh scripts/harness/packs/posix-shell/clean-workspace-tmp.sh`) and only what the
Task owns and nothing reads. Keep `.workspace-memory/`, `.workspace-sessions/`,
scheduled units, current regressions, LAB data and another Task's material; a
dispatch run folder expires on its own schedule. Delete exact paths only:
never follow a symlink or mount out, and never prune the host. Material kept
to recover a failure, or an input package a later step still reads, names its
owner, the point where work resumes and the condition that deletes it. Confirm
`git ls-files _workspace/` reports zero tracked files and `.workspace-tmp/` does not exist.

## 정기 점검 및 분석 절차

### Maintenance areas

Each area has one guide; this guide keeps the entry point, end-of-work cleanup and failure branches.

- Shared agent memory store, capacity ledger, lookup, baselines and deletion: [shared memory maintenance](0003-shared-memory.md).
- Session capture, redaction, retention, scheduled analysis, candidate expiry, run logs, improvement candidates and the observe report: [session observability maintenance](0002-session-observability.md).
- Task forecasts, work breakdown, native and shell dispatch, leases, integration, cancellation and managed-execution recovery: [task execution maintenance](0004-task-execution.md).

Each script's procedure and manifest authority is the guide named here.

| Script | Procedure |
| --- | --- |
| `scripts/operations/agent_memory.py`, `scripts/lib/ops/memory_cli.py`, `scripts/lib/ops/memory_capacity.py` | [shared memory maintenance](0003-shared-memory.md) |
| `scripts/operations/session_analysis.py`, `scripts/operations/observe.py` | [session observability maintenance](0002-session-observability.md) |
| `scripts/operations/task_forecast.py`, `scripts/operations/work_dispatch.py`, `scripts/lib/ops/dispatch_process.py`, `scripts/lib/ops/environment_admission.py` | [task execution maintenance](0004-task-execution.md) |
| `scripts/harness/packs/posix-shell/clean-workspace-tmp.sh`, `scripts/lib/harness/workspace_scratch.py` | [End-of-work cleanup](#end-of-work-cleanup) |

The weekly report of improvements to the workspace template is not a maintenance
area: the [template-feedback skill](../../../.agents/skills/template-feedback/SKILL.md)
holds its procedure, and the session start names it when a report is due.

### Verification

#### Provenance

The memory, capture, analysis, forecast, dispatch and observe procedures moved from RUN-0021 into this guide on 2026-11-19 and, on 2026-12-01, into the three area guides above without changing a command, limit or exit code. RUN-0021 keeps product backup and restore and the backup exclusion of shared memory. This guide executes no maintenance command and does not complete any outstanding runtime or owner acceptance.

#### Refresh Triggers

- An area guide is added, retired or renamed.
- The cleanup or failure branches change.
- The backup exclusion of shared memory changes.

## 장애 복구 및 롤백 절차

A failure is resolved in the guide of its area: backup failures go to RUN-0021, memory failures to shared memory maintenance, capture, analysis and observe failures to session observability maintenance, and forecast, dispatch and admission failures to task execution maintenance. A failure never blocks a commit, push or other work by itself, and no store is evidence of approval or acceptance.

## 중단 조건(Stop Conditions)

None: this entry point names no stop condition of its own; each area guide holds its own, and a failure is resolved in the guide of its area ([Failure branches](#장애-복구-및-롤백-절차)).

## Related Documents

- [Shared memory maintenance](0003-shared-memory.md)
- [Session observability maintenance](0002-session-observability.md)
- [Task execution maintenance](0004-task-execution.md)
- [Shared memory and session observability architecture](../02.architecture/01.descriptions/0004-shared-memory-and-session-observability.md)
- [Managed execution and parallel dispatch architecture](../02.architecture/01.descriptions/0005-managed-execution-and-parallel-dispatch.md)
- [Environment onboarding](../05.environment/0001-onboarding.md)
- [RUN-0021 Backup and Restore](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)
- [Scripts README](../../../scripts/README.md)
