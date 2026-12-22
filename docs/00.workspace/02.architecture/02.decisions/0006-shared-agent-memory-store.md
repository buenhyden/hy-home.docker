---
title: "Shared Agent Memory Store"
version: "3.0.1"
type: "governance/workspace-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-ADR-0006"
created: "2026-10-13"
---

# WS-ADR-0006: Shared Agent Memory Store

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-decision payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 현재 맥락과 결정 동인

##### Context

###### Problem and Drivers
<!-- core-payload-level:4 -->

Each supported provider (Claude Code, Codex and Antigravity) keeps native
memory in its own home directory. What one provider learns about this
repository never reaches another, and
Claude's native memory sat outside the repository's hook rules through a
special exemption. WS-ADR-0001 decided that no memory and no `.codex/config.toml`
are created for formal symmetry. The prompt v9 request (findings F24, F27 and
F36) asks for one memory every provider shares, which is a working need rather
than symmetry.

One store for every worktree and provider. No silent lost update. No claim of
a limit or a concurrency guarantee the host cannot keep. Memory never becomes
a second owner of Task state or governance rules.

###### Sources
<!-- core-payload-level:5 -->

- [WS-AD-0001](../01.descriptions/0001-agent-governance-canonical-adapter.md)
- [WS-ADR-0001](0001-canonical-agent-governance-home.md)
- [REQ-0015](../../../01.requirements/0015-agent-governance-standardization.md)

###### Decision Scope
<!-- core-payload-level:4 -->

This decision covers the memory store shared by the supported providers (Claude Code, Codex and Antigravity) for this repository and all of its worktrees, and its boundary to temporary request work and to any Wiki database. Memory is context only and never becomes a second owner of Task state or governance rules.

#### 검토한 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

- Keep separate native memories: rejected; knowledge stays split by provider.
- A store per worktree: rejected; a removed worktree loses its memory.
- WAL with a single-writer rule: rejected; nothing enforces one writer, and
  two providers writing is the purpose.
- A remote database: rejected; it adds a service for a local, small store.

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep separate native memories | The ADR records no benefit for this option. | Knowledge stays split by provider. | Rejected; knowledge stays split by provider. |
| A store per worktree | The ADR records no benefit for this option. | A removed worktree loses its memory. | Rejected; a removed worktree loses its memory. |
| WAL with a single-writer rule | The ADR records no benefit for this option. | Nothing enforces one writer, and two providers writing is the purpose. | Rejected; nothing enforces one writer, and two providers writing is the purpose. |
| A remote database | The ADR records no benefit for this option. | It adds a service for a local, small store. | Rejected; it adds a service for a local, small store. |
| One shared SQLite store `.workspace-memory/memory.sqlite3` written only through `scripts/operations/agent_memory.py`, with native provider memory off (chosen) | Every provider reads and writes the same records through one CLI, and a removed worktree keeps them. | The store is not in Git, so its backup is a runbook step and Restic coverage is deferred; native memory written before this decision stops loading unless copied into the store. | Chosen; it gives one store for every worktree and provider with no silent lost update, using a rollback journal because the host's SQLite lacks the WAL-reset fix. |

Each rejected option is rejected for the reason stated in its entry above: separate native memories keep knowledge split by provider, a per-worktree store loses memory with a removed worktree, WAL with a single-writer rule has no enforced writer, and a remote database adds a service for a local, small store.

#### 선택된 결정과 이유

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

1. The supported providers share one SQLite store,
   `.workspace-memory/memory.sqlite3` in the main checkout. Git ignores it,
   and every linked worktree reaches it through the Git common directory.
   Antigravity consumes it through the same CLI; Codex stays
   configured while its native observations are deferred.
2. Native provider memory is off where the provider exposes a control:
   `autoMemoryEnabled` is `false` in `.claude/settings.json`, and
   `.codex/config.toml` turns Codex memory generation and use off.
   No repository setting that turns Antigravity's off was found; its authored
   adapter records that.
   Native memory files are not deleted.
3. `scripts/operations/agent_memory.py` is the only sanctioned writer. Every
   update names the revision it expects, and a stale one changes nothing.
   Edit tools are refused on the store; shell access is a rule, not a guard.
4. The store uses a rollback journal (`journal_mode = DELETE`, set in
   `agent_memory.py`), not WAL, because the host's SQLite lacks the WAL-reset
   fix. A change of journal mode needs evidence from the current library and its
   verification, not this record.
5. Limits are logical, enforced by the CLI, and never presented as a quota.
6. A memory record is context only. What a record may not hold is stated
   once, in `environment-constraints.md` section 5.
7. The operating contract (capacity, lookup, baselines and deletion) is in
   [shared memory maintenance](../../06.maintenance/0003-shared-memory.md).
8. Memory is not a handoff channel. When work for the same request continues
   on another branch or worktree, the controller re-briefs from the current
   Task and the trusted request, not from memory records.
9. Roots stay separate: `.workspace-memory/` holds only the store,
   `.workspace/<request-id>/` holds temporary request work, and `.worktrees/`
   holds branch checkouts.
10. The store is not a Wiki database. A Wiki product database has its own
    purpose (published knowledge for readers), mount and permissions; the store
    is not mounted into it, and neither grants write access to the other. This
    decision creates no Wiki database platform.

###### Authority and Effect
<!-- core-payload-level:4 -->

Decided by the owner, @buenhyden, who decided on 2026-10-13 to accept it; status `accepted`, set in change #450 (`40f194e99`) as the Follow-up records. Effective from 2026-10-13.

###### Supersession
<!-- core-payload-level:5 -->

This narrows WS-ADR-0001's rule against creating memory or `.codex/config.toml`
for these two items only. The rest of that rule, on plugins, servers and
extra common directories, stays in force.

#### 긍정적·부정적 영향 및 후속 조치

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

Every supported provider reads and writes the same records through one CLI,
and a removed worktree keeps them. The store is not in Git and is excluded from
backups; the remote copies of the earlier memory export were removed before the P17 cutover.
Native memory written before this decision stops
loading unless it is copied into the store.

###### Follow-up
<!-- core-payload-level:4 -->

On 2026-12-13, at the owner's direction, the record was amended in place for
the three supported providers, the same-request re-briefing boundary, the
separate request, memory and worktree roots, the Wiki database boundary and the
current journal-mode evidence.

On 2026-11-18 the owner, @buenhyden, directed that the store be excluded from
backups and its backup code removed; the Impacts sentence on backups is
amended in place to match.

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

Proposed on 2026-10-13 from the owner's decisions. A Spec retired before the P17
cutover implemented and verified it; WS-MNT-0003 now owns the store's operation. The owner decided on 2026-10-13 to accept it ("Accept both", for
WS-ADR-0005 and WS-ADR-0006). A new ADR must enter the repository as `proposed`, so
the status changed to `accepted` in the first change after that Spec merged
(#450, `40f194e99`).

On 2026-12-22, with the owner's approval, decision items 1 and 2 were updated in
place for the adopted Antigravity adapter.

###### Compliance
<!-- core-payload-level:5 -->

The `environment-constraints.md` section 5 policy owns the rules. The memory
CLI tests and the edit hook tests check the store contract; live two-provider
acceptance is separate evidence.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

Parent trace (formerly the `parent_ids` frontmatter): [WS-AD-0001 Agent Governance Canonical Adapter Architecture](../01.descriptions/0001-agent-governance-canonical-adapter.md).
The role payload retains the other owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
