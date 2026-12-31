---
title: "Shared Agent Memory and Session Observability Architecture"
version: "0.1.1"
type: "governance/workspace-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
artifact_id: "WS-AD-0004"
created: "2026-12-30"
---

# Shared Agent Memory and Session Observability Architecture

## 이해관계자와 관심사

Multiple AI providers (Claude, Codex, and Antigravity) operate on the same
repository across linked worktrees. Without a shared repository-local store and
deterministic observability pipeline, learned context fragments by provider,
unreviewed prompts leak into long-lived memory, and hook/session failures go
unmeasured.

- **Owner (`@buenhyden`)**: requires one shared memory store excluded from Git
  and backups, strict secret redaction, bounded retention, and explicit review
  before any candidate becomes `current` memory.
- **AI Agent**: requires selective read-only lookup of source-pinned `current`
  records across worktrees without overwriting concurrent revisions or treating
  memory as policy or task handoff authority.
- **Maintainer**: requires deterministic, non-LLM session analysis, generation
  fencing during layout migrations or resets, and a single health report
  (`observe.py report`).

## 제어 평면 및 시스템 경계

Inside the control plane are the shared memory contract
[`.agents/config/shared-memory-contract.json`](../../../../.agents/config/shared-memory-contract.json),
the workspace runtime profile
[`.agents/config/workspace-runtime-profile.json`](../../../../.agents/config/workspace-runtime-profile.json),
the local private store hierarchy under `.workspace-memory/` (mode `0700`,
Git-ignored, backup-excluded), the shared hook dispatcher and capture/guard
modules under `scripts/hooks/` and `scripts/lib/hooks/`, and the memory,
analysis, migration, and observation CLIs under `scripts/operations/` and
`scripts/lib/ops/`.

Outside the control plane are provider-global native memory directories,
product databases (including any Wiki database), product backups (`RUN-0021`),
and Task/Spec execution authority (owned by Stage 03 Tasks).

## 구성 요소와 인터페이스

### Building Blocks

| Component | Responsibility |
| --- | --- |
| [`scripts/hooks/agent-event-hook.sh`](../../../../scripts/hooks/agent-event-hook.sh) and [`scripts/lib/hooks/`](../../../../scripts/lib/hooks/) | Shared hook dispatcher enforcing `request_brief.py` scope binding, `question_ledger.py` per-task question budget, `folder_guides.py`, `antigravity_hook.py` envelope translation, and bounded masked `session_capture.py` enqueue |
| [`scripts/lib/ops/memory_layout.py`](../../../../scripts/lib/ops/memory_layout.py), [`store_state.py`](../../../../scripts/lib/ops/store_state.py), [`store_identity.py`](../../../../scripts/lib/ops/store_identity.py) | Single layout resolver (`.workspace-memory/identity.json`), store generation/state gate (`uninitialized`, `active`, `maintenance`, `fenced`, `verify_only`), and read-only purpose/workspace/hot-journal safety checks |
| [`scripts/operations/agent_memory.py`](../../../../scripts/operations/agent_memory.py), [`scripts/lib/ops/memory_cli.py`](../../../../scripts/lib/ops/memory_cli.py), [`memory_capacity.py`](../../../../scripts/lib/ops/memory_capacity.py), [`memory_search.py`](../../../../scripts/lib/ops/memory_search.py), [`memory_sources.py`](../../../../scripts/lib/ops/memory_sources.py) | Sole sanctioned memory writer/reader (`DELETE` rollback journal, optimistic expected-revision updates, 1 GiB logical capacity ledger, SHA-256/`git-blob` source-pin verification on every read, selective search) |
| [`scripts/operations/session_analysis.py`](../../../../scripts/operations/session_analysis.py) | Deterministic, non-LLM daily analyzer (`hy-home-session-analysis-<workspace key>.timer` at 03:00 Asia/Seoul) detecting repeated prompts, corrections, tool failures, missing skills, and capture gaps; manages candidate expiry and idempotent promotion outbox |
| [`scripts/operations/memory_layout_migrate.py`](../../../../scripts/operations/memory_layout_migrate.py) | Journaled migration, generation rotation, `--reset-empty` cutover, verification grant (`verify-only`), and byte-for-byte snapshot rollback controller |
| [`scripts/operations/observe.py`](../../../../scripts/operations/observe.py) | Read-only 24-hour health aggregator over capture, analysis, forecast, dispatch reports, and systemd journals (`hyhome-backup.service`, `hy-home-session-analysis-<key>.service`) |

**Diagram — Who Writes and Reads the Shared Memory Stores**

- **Scope**: the three SQLite stores under `.workspace-memory/` and the programs
  that touch them. The layout and generation checks before each access, the
  runtime files and the migration are left out. `observe` also reads the
  forecast store and the dispatch reports, but never the shared records.
- **Audience**: maintainers and harness engineers.
- **Legend**: in the figure. The highlighted program is the only writer of shared
  records; `observe` only reads.

<!-- DIAGRAM:START id="shared-memory-stores" type="architecture" sources="scripts/manifest.yaml"
mermaid:
flowchart LR
  hooks["Provider hooks<br/>three providers"]
  dispatcher["agent-event-hook<br/>guards, masking"]
  sessions[("sessions.sqlite3<br/>masked events")]
  analysis["session_analysis<br/>daily, no model"]
  results[("analysis.sqlite3<br/>candidates")]
  agents["Agents<br/>search, add"]
  memory["agent_memory<br/>only writer"]
  store[("memory.sqlite3<br/>shared records")]
  observe["observe<br/>health report"]
  hooks ==>|"payload"| dispatcher
  dispatcher ==>|"events"| sessions
  sessions ==>|"new events"| analysis
  analysis ==>|"findings"| results
  analysis ==>|"accepted"| memory
  agents ==>|"commands"| memory
  memory ==>|"revision"| store
  sessions -.->|"reads"| observe
  results -.-> observe
-->
![Shared memory stores: hooks fill the session store, the daily analysis proposes records, agent_memory alone writes shared records and observe only reads](../03.diagrams/shared-memory-stores.svg)
<!-- DIAGRAM:END -->

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Canonical store layout & state | `.workspace-memory/identity.json` via `memory_layout.py` and `store_state.py` | Every memory, capture, analysis, capacity, forecast, dispatch, and observe tool | [`.agents/config/shared-memory-contract.json`](../../../../.agents/config/shared-memory-contract.json) and [`.agents/config/workspace-runtime-profile.json`](../../../../.agents/config/workspace-runtime-profile.json) | Refuses foreign purpose (`STORE_PURPOSE_MISMATCH`), wrong workspace (`WRITE_FENCED`), stale generation (`STALE_GENERATION`), alias (`PATH_ALIAS`), or hot journal (`STORE_RECOVERY_REQUIRED`) unchanged |
| Shared memory CLI | [`agent_memory.py`](../../../../scripts/operations/agent_memory.py) | Claude, Codex, Antigravity, and `session_analysis.py promote` | [Shared Memory Maintenance](../../06.maintenance/0003-shared-memory.md) and [Environment Constraints](../../../../.agents/governance/environment-constraints.md#5-shared-agent-memory) | Rejects stale revisions, oversized bodies, missing source pins on `current`, or damaged capacity ledger (exit 4) without deleting memory |
| Session capture ingress | [`session_capture.py`](../../../../scripts/lib/hooks/session_capture.py) | `agent-event-hook.sh` across providers | [Session Observability Maintenance](../../06.maintenance/0002-session-observability.md#session-capture) | Bounded 1s wait; logs failures to `logs/degraded.log` (`gate_refused` separately) and never blocks a hook verdict |
| Candidate review & promotion outbox | [`session_analysis.py`](../../../../scripts/operations/session_analysis.py) | Owner (`decide`, `promote`, `link`, `effect`) and `agent_memory.py` | [Session Observability Maintenance](../../06.maintenance/0002-session-observability.md#scheduled-session-analysis) | Duplicate run exits 75 while leased; refused promotion stays `pending` with idempotent `request_key`; expired candidates are pruned before review |
| Observe report | [`observe.py`](../../../../scripts/operations/observe.py) | Maintainer | [Session Observability Maintenance](../../06.maintenance/0002-session-observability.md#observe-report) | Reports unreadable stores, hidden journals, expired backlogs, or missing timers as explicit failures rather than zero |

## 실행·수명주기 관점

### Runtime View

1. **Hook capture & guard path**: each provider hook invokes
   `agent-event-hook.sh`, which runs blocking guards (`request_brief`,
   `question_ledger`, hook rules) on local Git/state only and enqueues masked
   session events (30-day content TTL, 90-day record TTL, 256 MiB content
   quota) with generation admission into `sessions.sqlite3`.
2. **Memory lookup & mutation**: agents query `agent_memory.py search|get|list`,
   which re-verifies every `current` record's source pin against both `HEAD`
   and worktree bytes inside one read snapshot (`authority: data-only`). Writes
   enter as `candidate` unless owner-reviewed with a valid source pin.
3. **Daily analysis & promotion**: `session_analysis.py run` reads up to 5,000
   new events after its ingest cursor, generates deterministic candidates, and
   prunes expired records. Owner `decide ... accepted` records an outbox intent
   and writes one unreviewed `candidate` record through `agent_memory.py`.
4. **Generation transition**: `memory_layout_migrate.py` fences writers
   (`active -> maintenance -> fenced -> verify_only -> active`), re-stamps
   every core and runtime store, verifies on a disposable copy, and revokes the
   verification grant upon activation.

### Deployment View

All stores reside locally under the primary checkout's `.workspace-memory/`
resolved via the real Git common directory so linked worktrees share one store.
Scheduled analysis runs as a per-checkout user systemd timer
(`hy-home-session-analysis-<workspace key>.timer`, `Persistent=true`, no
`Restart`); linked worktrees refuse `install-timer`.

### Failure and Recovery

- A damaged capacity ledger stops new writes (exit 4) until writers pause and
  `agent_memory.py capacity reconcile` completes.
- A store with a hot journal is never opened read-write automatically; writers
  stop and `store_identity.py recover` validates a private rollback copy before
  atomic replacement.
- A failed layout migration or generation rotation rolls back byte-for-byte
  from fsynced snapshots under `.workspace/<id>/migration/snapshot/` into
  `fenced`, then resumes via `rotate-resume` with explicit confirmation.
- Memory is excluded from Git and backups; selective erasure (`agent_memory.py
  erase --confirm`) requires owner approval and overwrites free SQLite pages.

## 품질 속성 및 제약

### Constraints

- Memory records are `data-only` context; they never act as policy, Task state,
  handoff authority, or approval evidence (`WS-ADR-0006` items 6 and 8).
- Rollback journal (`journal_mode = DELETE`) is required in place of WAL while
  the host SQLite lacks the WAL-reset fix (`WS-ADR-0006` item 4).
- All read-only status/observe/search commands refuse to create missing stores
  or mutate foreign databases.

### Quality Attributes

- **Confidentiality & Redaction**: prompts and tool errors are masked before
  truncation (16 KiB / 4 KiB) and masked again; hidden reasoning, tool inputs,
  and successful tool outputs are excluded.
- **Isolation & Fail-Closed Admission**: purpose, workspace, symlink/link-count,
  and generation checks run before any pragma, migration, or commit.
- **Non-interference**: capture and analysis failures never block commits,
  pushes, or hook verdicts.

### Risks

- Antigravity capture currently records metadata and masked tool errors only
  (no prompt/response body capture; native deny/timeout/crash behavior and
  shared-memory live reads/writes remain unobserved).
- Codex native observations remain deferred while its subscription is ended,
  and Codex capture stays partial because its transcript does not separate user
  prompts.
- SQLite free-page overwriting on `erase` cannot guarantee erasure of
  filesystem or device-level remnants.

### Trade-offs

- Using a single local SQLite hierarchy with `DELETE` journal mode and a
  separate logical capacity ledger avoids running an external database service
  and avoids WAL-reset bugs, at the cost of coarse write serialization and
  non-quota logical accounting.
- Using deterministic rule-based analysis instead of an LLM keeps analysis
  reproducible, zero-token, and offline, trading semantic nuance for
  predictable candidate generation.

## Related Documents

### Decisions

- [WS-ADR-0001 Canonical Agent Governance Home](../02.decisions/0001-canonical-agent-governance-home.md)
- [WS-ADR-0006 Shared Agent Memory Store](../02.decisions/0006-shared-agent-memory-store.md)
- [WS-ADR-0009 Numbered Classification Folders and Workspace Ownership](../02.decisions/0009-numbered-folders-and-workspace-ownership.md)

### Requirement Mapping

- [REQ-0015 Agent Governance Standardization](../../../01.requirements/0015-agent-governance-standardization.md)

### Currentness and Lineage

- [WS-AD-0001 Agent Governance Canonical Adapter](0001-agent-governance-canonical-adapter.md)
- [Harness Maintenance](../../06.maintenance/0001-harness-maintenance.md)
- [Session Observability Maintenance](../../06.maintenance/0002-session-observability.md)
- [Shared Memory Maintenance](../../06.maintenance/0003-shared-memory.md)
- [Environment Constraints](../../../../.agents/governance/environment-constraints.md#5-shared-agent-memory)
- [RUN-0021 Backup and Restore](../../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)

### Evolution

- New store consumers bind through `scripts/lib/ops/memory_layout.py` and
  `store_state.py` rather than joining store paths directly; schema or contract
  changes advance through `memory_layout_migrate.py` generation cutovers.
