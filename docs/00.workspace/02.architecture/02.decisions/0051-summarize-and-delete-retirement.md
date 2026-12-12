---
title: "Summarize-and-Delete Retirement"
version: "1.2.0"
type: "sdlc/architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "architecture"
artifact_id: "ADR-0051"
parent_ids:
- "REQ-0026"
- "AD-0030"
created: "2026-11-03"
---

# ADR-0051: Summarize-and-Delete Retirement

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

[ADR-0037](0037-package-disposition-wait-and-task-cancellation.md) made Stage 98
(`docs/98.archive/`) a preserved record: the last sentence of decision 1 required
whole-package preservation, and decision items 4 to 10 set Retention Catalog
assessments, history-only removal approvals, legacy capture generations,
snapshot and object verification, an ordered citation policy, frozen outbound
links, and whole-unit preservation.
SPEC-0248 then stopped every gate from validating Stage 98, and the user directed
that the archive files be deleted, that their still-current substance move into
Stage 01 and Stage 02, and that retired numbers be kept as a minimal list. The
preservation model has no records left to govern.

- Retirement must stay traceable without a second copy of every removed body.
- Number reuse must stay impossible after the bodies are gone.
- Checks must not depend on files that no longer exist.
- The record of a removal must live in one place that current checks already
  read.
- Current knowledge and recovery must not depend on Git history, because the
  final cutover (P17) resets it.

###### Sources
<!-- core-payload-level:4 -->

- [REQ-0026 Document retention and retirement](../../../01.requirements/0026-document-retention-and-retirement.md)
- [AD-0030 Document lifecycle governance](../01.descriptions/0030-document-lifecycle-governance.md)
- [ADR-0037 Package waiting and Task cancellation](0037-package-disposition-wait-and-task-cancellation.md)
- SPEC-0249 Stage 98 archive deletion (retired)
- [SDLC](../../03.process/sdlc.md#sequence)
- [Documentation protocol](../../03.process/documentation-protocol.md#document-retention-and-retirement)

##### Decision Scope

This decision covers how a document that leaves an active stage is retired: Stage 98 (`docs/98.archive/`) holds no records, retired numbers are kept in the Registry, and durable meaning lives in current owners. It affects the lineage sections of Stage 01 and Stage 02 owners, Stage 03 removals, the checks that read Stage 98 and the final cutover (P17).

#### Options

##### Considered Options

- Keep the Stage 98 preservation model with its catalog and Tombstones:
  rejected; it duplicates version history, and its checks failed unrelated
  changes.
- Delete the archive and read retired lineage from pinned version history at
  check time: rejected; it makes every gate depend on history depth and recovery
  pins.
- Move the full archive metadata into the Registry: rejected; it keeps the
  preservation bookkeeping under a different name.
- Summarize, delete, and keep only retired numbers in the Registry: selected.

##### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep the Stage 98 preservation model with its catalog and Tombstones | The ADR records no benefit for this option. | It duplicates version history, and its checks failed unrelated changes. | Rejected; it duplicates version history, and its checks failed unrelated changes. |
| Delete the archive and read retired lineage from pinned version history at check time | The ADR records no benefit for this option. | It makes every gate depend on history depth and recovery pins. | Rejected; it makes every gate depend on history depth and recovery pins. |
| Move the full archive metadata into the Registry | The ADR records no benefit for this option. | It keeps the preservation bookkeeping under a different name. | Rejected; it keeps the preservation bookkeeping under a different name. |
| Summarize, delete, and keep only retired numbers in the Registry | Keeps retirement traceable without a second copy of every removed body, and lineage is read in the owner's lineage section where the current rule lives. | Retirement needs one extra edit, the `reserved_history` entry, and checks fail without it; a removed body is not a required input. | Selected; the preservation model has no records left to govern after SPEC-0248 stopped every gate from validating Stage 98 and the user directed the archive files be deleted. |

Each rejected alternative is rejected for the reason stated in its entry above: duplication of version history, dependence on history depth and recovery pins, or preservation bookkeeping under a different name. The selected option keeps retirement traceable without a second copy of every removed body.

#### Decision

##### Chosen Option

1. A document that leaves an active stage is summarized into the lineage section
   of its Stage 01 or Stage 02 owner and deleted in the same change.
2. The current owner holds what is kept; no recovery of the removed body is
   required. No recovery ledger, catalog, Tombstone, or Migration record is kept.
   A finished or cancelled package is removed at P17, as [SDLC](../../03.process/sdlc.md) states.
3. Each top-level identity space records retired numbers in the Registry
   `reserved_history`. A reserved number is never issued again, and the list
   only grows.
4. A Stage 01 gap and a Stage 03 removal are legitimate only when their number
   is reserved in the checked tree's own Registry. No archive copy or branch
   receipt substitutes.
5. Stage 98 holds no records. Its README describes the disposition scheme, and
   any other tracked file under `docs/98.archive/` fails the corpus lifecycle
   occupancy check.
6. Current documents do not link into Stage 98 or name a retired identity in a
   typed reference; prose may name it to explain lineage.
7. Durable meaning lives in current owners: `docs/00.workspace/` for the
   workspace, Stage 05 for operations, and the product's own files for product
   behavior. Stage 02 and Stage 03 product designs and Spec packages are
   temporary; their still-current substance is promoted into those owners
   before they are deleted.
8. P17 is the last step and runs only after every earlier obligation ends:
   existing work is finished, actual consumers are switched to current owners,
   current documents, memory, session and temporary material are cleaned up,
   and the final gapless renumbering is applied atomically with its references.
   P17 then resets the Git commit and tag history of the managed heads and tags
   to a new lineage. GitHub pull request refs, server caches and other clones
   are not guaranteed to be erased.
9. No durable document depends on Git history for current knowledge or
   recovery; a reader who needs a removed body's meaning reads its current
   owner. The [SDLC](../../03.process/sdlc.md#sequence) owns the procedure.

##### Authority and Effect

Decided by the owner, @buenhyden, who decided on 2026-11-03 to accept this record; status `accepted`, set in change #723 as the Follow-up records. Effective from 2026-11-03.

###### Supersession
<!-- core-payload-level:4 -->

This decision supersedes ADR-0037 decision items 4 to 10 and the last sentence
of its decision 1 ("Whole-package disposition still requires approval and
preserves every member"). ADR-0048 already replaced the rest of decision 1,
so decision 1 is fully replaced. ADR-0037 decisions 2 and 3, covering Task
cancellation and terminality, are not changed by this record; ADR-0048 already
replaced their completion-receipt clauses. It also supersedes the archive and
preservation wording of ADR-0048 decision 4; the readiness conditions there
stay.

#### Consequences

##### Impacts

- Checks no longer read removed bodies; the current owner holds what is kept.
- Retirement needs one extra edit, the `reserved_history` entry, and checks fail
  without it.
- Lineage moves into the owner's lineage section, so it is read where the
  current rule lives.
- Reversal would re-create the archive files and readers as new content;
  after the P17 history reset no earlier history is available to restore from,
  and none is required.
- The P17 history reset does not guarantee erasure outside the managed heads
  and tags; security response stays a separate workflow.

##### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. In the same
amendment, item 1 of the decision, the scope sentence and the lineage impact
under Impacts name the owner's lineage section instead of Traceability, because the core architecture and
decision forms have no Traceability section; their meaning is unchanged.

The owner decided on 2026-11-03 to accept this record. A new ADR must enter as
`proposed`, so the status changed to `accepted` in the first change after
SPEC-0249 merged (#723), as ADR-0049 did. Completed Spec packages in Stage 03 are retired
under it in the next phase.

On 2026-12-13 the owner, @buenhyden, decided that P17 resets the Git commit
and tag history of the managed heads and tags after every earlier obligation
and the final renumbering; this replaces an earlier answer that kept Git history
unchanged. Decision items 7 to 9, the scope sentence, the drivers and the
Impacts were amended in place to state that choice and the durable owners.

###### Compliance
<!-- core-payload-level:4 -->

`check-document-corpus-lifecycle.py` enforces the empty Stage 98 and the
reserved-number rule for Stage 03; the Requirement loader enforces it for Stage
01; allocation-transition checks reject dropping a reserved number.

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
