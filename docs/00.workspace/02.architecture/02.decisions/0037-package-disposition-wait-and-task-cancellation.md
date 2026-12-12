---
title: "Package Waiting, Cancellation and Archive Reassessment"
version: "2.2.0"
type: "sdlc/architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "architecture"
artifact_id: "ADR-0037"
parent_ids:
- "AD-0030"
created: "2026-09-17"
---

# ADR-0037: Package Waiting, Cancellation and Archive Reassessment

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

#### Context

##### Problem and Drivers

ADR-0036 admitted completed Tasks inside unfinished packages but rejected
cancelled Tasks and completed packages in Stage 03. Completion and disposition
therefore shared an integration, and source comparison allowed narrowly defined
lifecycle metadata changes. Reassessment and history-only availability had no
registered contract. These constraints made truthful cancellation, independent
completion approval, and exact capture preparation difficult.

- Status records actual lifecycle facts; cancellation must retain evidence and
  account for acceptance criteria.
- Completion, promotion and disposition approval are distinct events.
- Captured facts and present assessment have different owners and must not overwrite
  each other. Existing originals and execution ledgers remain immutable.
- Identity and recoverability must be established from Git objects, not a duplicate
  digest or recovery ledger. Incomplete history cannot establish success.
- Current citation permission depends on assessment before source-profile exceptions.
- Registry owns shapes, states and ordered judgments; code implements those contracts.

###### Sources
<!-- core-payload-level:4 -->

- [AD-0030](../01.descriptions/0030-document-lifecycle-governance.md)
- [ADR-0048](0048-authority-parents-and-criterion-acceptance.md)
- [REQ-0026](../../../01.requirements/0026-document-retention-and-retirement.md)
- SPEC-0179
- [Retention policy](../../03.process/documentation-protocol.md#retention-by-status)

##### Decision Scope

This decision covers package waiting, task cancellation and archive reassessment for Stage 03 packages, and is implemented by SPEC-0179. Its approval does not authorize actual payload removal, commits, remote integration, runtime operations or secret access.

#### Options

##### Considered Options

1. **Keep retained-only storage and simultaneous completion/disposition.** Rejected:
   this cannot express approved waiting, truthful cancellation or reassessment.
2. **Add a waiting status and duplicate machine catalog.** Rejected: waiting is
   derivable from member statuses, and a second catalog creates conflicting authority.
3. **Extend existing package judgments, Task metadata and Markdown catalog.** Selected:
   preserves identities and historical rows while making current management explicit.
4. **Rewrite all old captures to exact bytes.** Rejected: original lifecycle evidence
   and historical transformations cannot be retroactively manufactured.

##### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| 1. Keep retained-only storage and simultaneous completion/disposition | The ADR records no benefit for this option. | Cannot express approved waiting, truthful cancellation or reassessment. | Rejected because it cannot express approved waiting, truthful cancellation or reassessment. |
| 2. Add a waiting status and duplicate machine catalog | The ADR records no benefit for this option. | Waiting is derivable from member statuses, and a second catalog creates conflicting authority. | Rejected because a duplicate machine catalog creates conflicting authority. |
| 3. Extend existing package judgments, Task metadata and Markdown catalog | Preserves identities and historical rows while making current management explicit. | Exact capture needs a prepared source commit, and Git availability is required for verification (Consequences). | Selected because it preserves identities and historical rows while making current management explicit. |
| 4. Rewrite all old captures to exact bytes | The ADR records no benefit for this option. | Original lifecycle evidence and historical transformations cannot be retroactively manufactured. | Rejected because original lifecycle evidence cannot be retroactively manufactured. |

Each rejected option is rejected for the reason stated in its entry above: retained-only storage cannot express waiting, cancellation or reassessment; a duplicate machine catalog creates conflicting authority; rewriting old captures cannot manufacture original lifecycle evidence. The selected option preserves identities and historical rows while making current management explicit.

#### Decision

##### Chosen Option

1. A completed Spec may wait in Stage 03 when its Plan is completed and
   every Task is completed or validly cancelled. Nonterminal members fail. Waiting
   is a calculated index label, not a status or permission to resume execution.
   Cancelled/superseded Spec packages do not gain this exception. Whole-package
   disposition still requires approval and preserves every member. A finished or
   cancelled package is not kept as a permanent archive: it is removed at P17 after
   its live obligations and current information move to their owners, as
   [SDLC](../../03.process/sdlc.md) states.
2. In an unfinished package, completed and validly cancelled Tasks may remain;
   terminal Plans may not. `cancellation` requires a nonblank reason and approver,
   a real date and a criterion list. Each numbered criterion belongs to the Spec
   and has exactly one nonblank withdrawal reason or a same-package Task target
   that exists, is not itself and is not cancelled. An empty list means no criteria
   were assigned. Withdrawal never exempts the completed Spec's PASS receipt.
3. Registry profile lifecycles determine member terminality. Disposition-entry
   statuses are registered separately; a union of all terminal lifecycles is invalid.
   Templates do not seed approvals. Completion receipts are checked before moving.
4. Existing Retention Catalog capture rows remain immutable. Optional `Current
   Assessments` rows record one actual evaluation per unit. Assessment values are
   `unreviewed`, `usable`, `superseded`, `withdrawn`, `invalidated`; availability is
   `retained` or `git-history-only`. No row means unreviewed/retained, never approved.
   A superseded assessment resolves a unique current owner. Existing rows cannot
   disappear; changed assessments need fresh evidence and rehabilitation is explicit.
5. History-only removal requires a separate unit/action/date-scoped approval, no hold,
   complete unit absence, consumer cutover and recoverable source objects. The pinned
   Task revision must have the registered status, owner, structured authorization and
   actual approval quotation. A proposed ADR, unrelated Task or this general adoption
   cannot authorize a unit's removal. Historical approval is verified at its own
   revision even after its Task moves. Capture/assessment rows survive removal;
   partial removal and unexplained resurrection fail. `purged` is not supported.
6. Captures present at Registry's `legacy_capture_revision` retain their original
   generation. Only the explicitly named ADR-0036 bootstrap capture also permits
   the former lifecycle-field comparison, using exactly that revision and original
   path. Its final superseded metadata cannot exist in a source commit without
   separately authorized committing. This finite exception cannot label arbitrary
   new captures legacy. Every other new capture preserves the exact prepared source
   commit/path, complete member set, Git modes and raw blob bytes.
7. HEAD/target, index and worktree are separate snapshots with their own catalogs.
   Canonical identity uses raw Git objects; checkout line-ending representation is
   checked separately. External filters never run. Unsupported encoding, filter,
   LFS/gitlink, missing objects or shallow history produce explicit limitations or
   failures. Resource limits never authorize deletion. Reachable history exposes
   units even when both payload and catalog rows disappear.
8. Citation order is unit resolution, assessment/availability blocking, route-record
   blocking, source-profile/disposition permission, context resolution, then physical
   integrity. Withdrawn, invalidated and history-only payloads are blocked before
   Incident exceptions. Current rules cite current owners; completed/resolved bodies
   are historical evidence. Tombstone/Migration bodies are never direct evidence.
9. Frozen outbound links are evaluated at the source revision/path without editing
   the original. Legacy broken or unavailable historical links are explicit
   observations; new exact captures must pass. Current catalog/index links remain
   current links, and unavailable bodies are navigated through their catalog.
10. Original Task Commit Ledgers, capture paths and dated facts are preserved. Current
    metadata, authoring guidance and indexes change in place. Incident `resolved_at`,
    Postmortem `reviewed_at`, whole-unit preservation and external-route-only records
    remain required. No new document ID or second recovery ledger is needed.

##### Authority and Effect

On 2026-09-28 the repository owner explicitly approved this decision's acceptance,
waiting/cancellation, reassessment/history-only adoption, and completing Standard
3.0.0 adoption. The still-proposed decision and SPEC-0179 were expanded together
before acceptance. This approval does not authorize actual payload removal,
commits, remote integration, runtime operations or secret access.

Decided by the owner, @buenhyden; status `accepted`. No separate approval record is linked. The effective date is not recorded separately; the document was created on 2026-09-17.

###### Supersession
<!-- core-payload-level:4 -->

Status: the current meaning of this record is owned by
[ADR-0048](0048-authority-parents-and-criterion-acceptance.md) decision 5;
this record is retired at P17.

ADR-0036 predecessor; its number is reserved in the Registry.

[ADR-0048](0048-authority-parents-and-criterion-acceptance.md), accepted on
2026-10-13, replaces decision 1 except its last sentence, and the
completion-receipt clauses of decisions 2 and 3: that withdrawal never exempts
the completed Spec's PASS receipt, and that completion receipts are checked
before moving. [ADR-0051](0051-summarize-and-delete-retirement.md), accepted after the
owner decision of 2026-11-03, supersedes decision items 4 to
10 and the last sentence of decision 1. Decision 1 is therefore fully replaced
by ADR-0048 and ADR-0051; decisions 2 and 3 stay in force except their
completion-receipt clauses.

- **Partially superseded**:
  [ADR-0051](0051-summarize-and-delete-retirement.md), it supersedes decision
  items 4 to 10 and the last sentence of decision 1, because Stage 98 holds no
  records and retirement summarizes then deletes. With ADR-0048, decision 1 is
  fully replaced; decisions 2 and 3 remain this decision except their
  completion-receipt clauses. The decision body above is kept as accepted.

- **Superseded archive-model decisions**: ADR-0030 made a Tombstone the record of a retirement; ADR-0031 made Stage 98 a preserved record keyed by Retired Path; ADR-0033 preserved whole Spec packages; ADR-0035 introduced Stage 98 retention classes and route dispositions; ADR-0036 added occupancy, citation, and frozen identity rules. This decision replaces ADR-0036. Under SPEC-0249 the Stage 98 records were later summarized into Stage 01 and Stage 02 and deleted; their current content lives in those owners and retired numbers live in the Registry.

#### Consequences

##### Impacts

- Authors can record cancellation and completion without inventing execution states.
- Assessment is mutable management information; captured lifecycle facts are immutable.
- Exact capture needs a prepared source commit. Without commit authorization the agent
  prepares changes and reports the integration boundary instead of inventing a source.
- Git availability is required for verification. Local static success is not hosted
  CI, service health, deployment, or actual removal evidence.
- Existing legacy verification limits remain visible; adopting a new generation does
  not certify previously unavailable history.
- Rollback restores the scoped current-contract diff before integration; later rollback
  uses an approved change and never rewrites frozen records or published history.

##### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

SPEC-0179, now retired, owned implementation and local verification. Its lifecycle followed
registered integration edges; the adoption approval does not fabricate intervening
commits or authorize remote integration. A real unit disposition remains a separate
scoped operation after recoverability and consumer checks.

###### Compliance
<!-- core-payload-level:4 -->

Policy owns meaning; Registry owns shapes and generation boundaries; validators own
executable judgments. SPEC-0179 recorded actual RED/GREEN, snapshot, metadata, corpus,
link and independent review evidence, with S01–S16 and V01–V40 scope and limitations.
This accepted decision is not itself a test result or per-unit removal authorization.

Amended in place on 2026-11-15 at the owner's direction (SPEC-0255
TSK-0001, criterion 2): SPEC-0179 is retired, so the two sentences above
now say it owned and recorded these, in the past tense. The decision does not
change.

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
