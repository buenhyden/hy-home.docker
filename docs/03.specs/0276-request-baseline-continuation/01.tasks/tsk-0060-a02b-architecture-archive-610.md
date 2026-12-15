---
title: "A02B Architecture and Archive Task for Package 6.1.0"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0060"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-13"
---

# A02B Architecture and Archive Task for Package 6.1.0

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the task payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Objective and Parent

Own AC-0070 and W69 in the [Spec](../spec.md) and [Plan](../plan.md): the owner-added step A02B of package 6.1.0, placed after A02A. It splits workspace and product architecture templates, gives every `docs/00.workspace` folder its template and prefix, sets the archive and references reset policy, and adds four deterministic checks.

##### Inputs and Authority

The owner's A02B contract (common frontmatter, the 4 H2 and 8 H3 envelope, ten templates with required H4 sections, archive fields, Stage 90 reset, four checks; Docker runs document and validator unit tests only) and the owner decisions of 2026-12-13 (`NNNN-kebab-case` names applied at P17). The contract's `kind`, `lifecycle` and `scope` keys map to the local `type`, `status`, `document_scope` and `document_lifecycle` keys through the core 1.1.1 field adapter rules, as the contract's "preserve the existing contract" rule requires.

#### Execution Log

##### Work Performed

###### Templates and registry

- Eight workspace templates under `docs/99.templates/02.templates/00.workspace/` (`ws-project-doc`, `ws-glossary`, `ws-architecture-description`, `ws-architecture-decision`, `ws-process-policy`, `ws-quality-standard`, `ws-environment-spec`, `ws-maintenance-guide`) and the two product templates renamed in place from the Stage 02 description and decision templates (`product-architecture-description`, `product-architecture-decision`, which also allow `target_persistent_owner`). Each keeps the marker and the 4 H2 and 8 H3 envelope, places the contract's Korean H4 sections under `### 본문과 규칙`, and replaces the generic envelope sentences with role-specific guide comments (SSOT-D03 for templates).
- Registry profiles, template roles, transitions and nine identity spaces with `high_water` 0. New documents use `{number:4}-{slug}.md` (the glossary `{number:4}-glossary.md`) per the owner's naming rule.
- `folder_identity_contract` maps each folder to its prefix and freezes the 76 existing documents as pre-P17 exceptions. Classification sends a listed document to its legacy profile and every other path to the current profile; a literal file name beats the generic slug route of its folder.

###### Policy

- DOCUMENTATION-PROTOCOL-R213: Stage 98 keeps only formally deprecated durable documents that need an audit or security basis, read-only, with `archived_at`, `archive_reason` and `superseded_by`; Stage 02/03 and `.workspace` material is deleted at P17, never archived; P17 resets Stage 98 to its README. This replaces the earlier "Stage 98 holds no records" rule, which conflicted with the owner's contract.
- New R267: after P17 Stage 90 keeps only its README and the three category READMEs; the `DELETE_AT_P17` dispositions are in TSK-0058.
- The Stage 98 README describes the scheme and no longer points to Git history as a recovery source.

###### Four checks

- Folder prefix: `artifact-id-folder-prefix` from the metadata validator; a new document with a foreign prefix or no ID fails, an enumerated pre-P17 document passes.
- Required H4: `body-heading-missing` from the existing body contract check, pinned to the contract's H4 table.
- Archive fields: `archive-metadata-missing`, `archive-lifecycle-invalid` and `archive-forbidden-material`; the Stage 98 occupancy check now admits a valid archive record instead of README only.
- Reference direction: a durable source (`docs/00.workspace`, `docs/05.operations`, `.agents`) citing a Stage 98 record is denied as `REF-001`; the Stage 02 denial already existed.

###### Identity history

Every registry prefix stays a history scan root. The scan output ceiling moved from 8 MiB to 16 MiB: the existing roots already used about 8.37 of 8.39 MiB, and the five workspace policy folders need headroom.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0060 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0060 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0060 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- A future Stage 98 record still needs its own record profile (today it draws generic profile findings besides the archive checks), and the Stage 02 corpus loader reads only `####-slug.md`, which the new `{number:4}-{slug}.md` routes keep.
- No question was asked (budget 4 of 5).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0070 | W69 | automated | Four counterexamples | unittest | `FolderIdentityPrefixTests`, `A02bPayloadSectionTests`, `ArchiveRecordTests`, `DurableReferenceDirectionTests` | 0 | PASS | Each counterexample RED with its wiring disabled and GREEN with it | true | - |
| E02 | AC-0070 | W69 | automated | Routing and tie-breaks | unittest | `test_registry -k a02b_routes`; `test_registry`, `test_template_definition`, `test_metadata_validator` | 0 | PASS | Routing test RED with the pre-P17 tie-break disabled; 270 tests OK | true | - |
| E03 | AC-0070 | W69 | automated | Identity history and occupancy | unittest | `test_identity_history`; `tests.validation.lifecycle.test_occupancy`; `tests.lib.test_surface_ownership` | 0 | PASS | 51 OK including the real bounded scan; occupancy and surface OK | true | - |
| E04 | AC-0070 | W69 | automated | Real repository | check-document-metadata, check-document-corpus-lifecycle, check-document-links, check-script-manifest | `check-document-metadata.py --mode check-changed`; `check-document-corpus-lifecycle.py`; `check-document-links.py --mode alignment`; `check-script-manifest.py` | 0 | PASS | 1024 documents 0 violations; lifecycle and occupancy 0; links and manifest PASS | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0070 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Owner acceptance: given on 2026-12-15 ("b5 수용").
- P17 renames the 76 enumerated documents to the new prefixes and names, removes the legacy profiles and the exception list, and resets Stage 98 and Stage 90.
- Other workspaces adopt the same contract in their own A02B.

#### Handoff

##### Promotion Receipt

The workspace and product architecture contract, archive policy and four checks are current; the existing documents wait for P17.

##### Next Owner

A03-NATIVE.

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
