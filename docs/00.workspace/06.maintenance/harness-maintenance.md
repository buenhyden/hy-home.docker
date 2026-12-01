---
title: "Harness Maintenance"
version: "2.12.0"
type: "governance/workspace-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-01"
created: "2026-11-19"
observed_at: "2026-11-19"
reviewed_at: "2026-11-20"
review_cycle: "on-tool-change"
---

# Harness Maintenance

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the guide payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose

The maintenance entry point for the workspace's local agent tooling. It routes a maintainer to the guide for each area, keeps end-of-work cleanup and the failure branches, and leaves each tool's command line and output contract in its script. How an agent uses these tools is agent procedure in `.agents/governance/`, and product backup and restore stays in
[RUN-0021](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md).

#### Prerequisites

Included: the local stores under `.workspace-memory/` and `.workspace-capture/` and the tools the three area guides name. Excluded: product services, backups (the shared memory store is excluded from backup, as RUN-0021 records), and any approval, gate or Task acceptance. No store here is evidence of approval or acceptance.

This active workspace-maintenance guide and its three area guides are the registered documentation owners for the manifest entries that name them. Session capture retains its agent-policy owner. This registration does not grant execution permission or accept those tools;
[approval boundaries](../04.quality/approval-boundaries.md) remain applicable.

#### Procedure

##### Maintenance areas

Each area has one guide; this guide keeps the entry point, end-of-work cleanup and failure branches.

- Shared agent memory store, capacity ledger, lookup, baselines and deletion: [shared memory maintenance](shared-memory.md).
- Session capture, redaction, retention, scheduled analysis, candidate expiry, run logs, improvement candidates and the observe report: [session observability maintenance](session-observability.md).
- Task forecasts, work breakdown, native and shell dispatch, leases, integration, cancellation and managed-execution recovery: [task execution maintenance](task-execution.md).

This guide remains the manifest authority for these scripts while the three
guides above are drafts; each script's procedure is in the guide named here.

| Script | Procedure |
| --- | --- |
| `scripts/operations/agent_memory.py`, `scripts/lib/ops/memory_cli.py`, `scripts/lib/ops/memory_capacity.py` | [shared memory maintenance](shared-memory.md) |
| `scripts/operations/session_analysis.py`, `scripts/operations/observe.py` | [session observability maintenance](session-observability.md) |
| `scripts/operations/task_forecast.py`, `scripts/operations/work_dispatch.py`, `scripts/lib/ops/dispatch_process.py`, `scripts/lib/ops/environment_admission.py` | [task execution maintenance](task-execution.md) |

##### Failure branches

A failure is resolved in the guide of its area: backup failures go to RUN-0021, memory failures to shared memory maintenance, capture, analysis and observe failures to session observability maintenance, and forecast, dispatch and admission failures to task execution maintenance. A failure never blocks a commit, push or other work by itself, and no store is evidence of approval or acceptance.

##### End-of-work cleanup

When a Task or run ends, list what it made outside its durable owners: probes,
one-off tests and scripts, dumps, traces, copied fixtures and
`_workspace/repo-support/<task>/` output. For each, record the owner, the
consumer that still reads it and the condition that ends it
(ENVIRONMENT-CONSTRAINTS R169-R172). Move any lasting conclusion into its
canonical owner first, then remove only what the Task owns and nothing reads.
Keep the shared memory, capture, analysis, forecast and dispatch stores, the
scheduled units, current regressions, LAB data and another Task's material; a
dispatch run folder expires on its own schedule. Delete exact paths only:
never follow a symlink or mount out, and never prune the host. Material kept
to recover a failure, or an input package a later step still reads, names its
owner, the point where work resumes and the condition that deletes it. Confirm
`git ls-files _workspace/` still lists only the seven contract READMEs.

#### Verification

##### Provenance

The memory, capture, analysis, forecast, dispatch and observe procedures moved from RUN-0021 into this guide on 2026-11-19 and, on 2026-12-01, into the three area guides above without changing a command, limit or exit code. RUN-0021 keeps product backup and restore and the backup exclusion of shared memory. This guide executes no maintenance command and does not complete any outstanding runtime or owner acceptance.

##### Refresh Triggers

- An area guide is added, retired or renamed.
- The cleanup or failure branches change.
- The backup exclusion of shared memory changes.

#### Related Documents

- [Shared memory maintenance](shared-memory.md)
- [Session observability maintenance](session-observability.md)
- [Task execution maintenance](task-execution.md)
- [Environment onboarding](../05.environment/onboarding.md)
- [RUN-0021 Backup and Restore](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)
- [Scripts README](../../../scripts/README.md)

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
