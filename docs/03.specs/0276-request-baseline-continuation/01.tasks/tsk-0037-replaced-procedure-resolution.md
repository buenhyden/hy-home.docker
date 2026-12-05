---
title: "Replaced Procedure Resolution Task"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-05"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0037"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-05"
---

# Replaced Procedure Resolution Task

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

Own AC-0040 and W39 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-05 (KST), during the v13 D-FIRE work, the spec-package check refused to record the owner's acceptance of AC-0037 in [TSK-0034](tsk-0034-d-fire-firecrawl.md), because its required observation E22 failed on a ledger procedure (`pg_read_file`) that `cf4887255` removed, so its Check can never run again. After a review of the options (re-running the removed procedure, `rejected`, `not-required`, dropping the criterion, staying pending), the user chose in this chat to narrow-change the rule and then accept AC-0037 ("규칙을 좁게 바꾼 뒤 AC-0037 수용"). Work runs on branch `feat/sdlc-replaced-procedure-resolution`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Rule (W39)

The [SDLC](../../../00.workspace/03.process/sdlc.md#sequence) and the glossary's Resolves row gain one path: when an earlier required non-PASS row's procedure has been removed or replaced so its Check can no longer run, a later PASS that checks the replacement's result on the same Work Unit with the same method resolves it only when one Resolution Links sentence says `<later> replaces <earlier>` and cites, in backticks, the commit that changed the procedure. Before acceptance an independent rules review or the accepting owner records in the Task, as a review row, that the procedure is gone and that the replacement keeps the earlier guarantee; a replacement that proves less is not one. The generation 8 sentence of the SDLC names the exception. AC-0011 keeps its accepted text; AC-0040 adds the path.

###### Checker

`spec_packages` adds `_declares_replacement`, tried only after the same-Check and declared-equivalent paths fail. It needs the same method (read from a generation 7 `method=...` Check or a generation 8 `Method / Command` pair) and one Resolution Links sentence with the later row ID before ` replaces ` and the earlier row ID and a backticked 7 to 40 character commit hash after it. It does not verify that the commit exists or what it changed; that is the review question. The Resolution Links parsing is shared with the declared-equivalent path.

###### Registry

The Registry's Resolves column meaning, already stale before this change ("of the same Check and Work Unit"), now names the three paths: the same Check, a declared equivalent one, or a declared replacement of a removed procedure. The edit replaces one string; no other copy of the old wording exists.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0037 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0037 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0037 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- 2026-12-05: the owner chose the narrow rule change over keeping AC-0037 pending.
- The completed [TSK-0010](tsk-0010-check-equivalence.md), which owns AC-0011, is not edited.
- E22 of TSK-0034 records Exit `-` for a check that ran (its exit was not captured); the row keeps its text.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0040 | W39 | automated | New replacement test before the checker change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_generation7` | 1 | FAIL | Witnessed RED: the declared replacement was refused as a different Check | true | - |
| E02 | AC-0040 | W39 | automated | Branch after the checker change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_generation7` | 0 | PASS | 18 tests: a declared, commit-cited replacement resolves; no declaration, no commit, `resolves` instead of `replaces`, another row ID, the reversed order or another method stays refused; the method is read from both Check forms | true | E01 |
| E03 | AC-0040 | W39 | automated | Branch head with TSK-0034 E40 resolving E22 and AC-0037 accepted | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 992 documents selected (the SDLC change selects the corpus), 0 violations, so SPEC-0276 validates with the first replacement applied | true | - |
| E04 | AC-0040 | W39 | review | `rules-engineer` independent review, read-only, of the branch diff, two passes on 2026-12-05 | Claude subagent `rules-engineer`, Read/Grep/Glob only | Review the rule, the checker and the first application | 0 | PASS | First pass: approve with changes (B1 the generation 8 sentence had no exception; B2 no named confirmer or record; B3 AC-0011's accepted text was altered). Second pass after the fixes: approve; B1 to B3 resolved, the reversed-order refusal added. Left open by choice: the commit is not looked up (stated in the rule), no generation 8 contract fixture, the free-text ` / ` edge, the stale Resolves meaning in `docs/99.templates/registry.json` (handed off below) | true | - |
| E05 | AC-0040 | W39 | automated | Branch head with the reversed-order check | Python 3.12 (.venv) unittest | `python -m unittest discover -s tests/lib/document_governance -t .` | 0 | PASS | 1207 tests OK in 2207 s; no existing resolution, equivalence or acceptance case changed | true | - |
| E06 | AC-0040 | W39 | automated | New Registry test before the meaning change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_generation7 tests.lib.document_governance.test_template_definition` | 1 | FAIL | Witnessed RED: the Resolves meaning lacked `declared equivalent` and `declared replacement` | true | - |
| E07 | AC-0040 | W39 | automated | Branch `docs/close-dfire-registry` after the meaning change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_generation7 tests.lib.document_governance.test_template_definition` | 0 | PASS | 81 tests OK, including the Registry meaning and the template definition suite that reads the column definitions | true | E06 |

##### Resolution Links

E02 resolves E01 and E07 resolves E06 with the same suite after the change.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0040 | accept | accepted | E02,E03,E04,E05,E07 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-05: the owner chose this change in order to accept AC-0037 ("규칙을 좁게 바꾼 뒤 AC-0037 수용") and then confirmed AC-0040 in this chat ("AC-0040 수용"), with the independent review E04.
- The checker does not look up the cited commit and cannot judge whether a replacement keeps the earlier guarantee; the review row the SDLC requires is the control.
- The Registry Resolves meaning is updated (E06, E07); no handoff remains.

#### Handoff

##### Promotion Receipt

The SDLC replacement rule, the glossary Resolves row, the Registry Resolves meaning, `_declares_replacement` in `spec_packages` and its tests.

##### Next Owner

None: the Task is completed. TSK-0034 applies the rule to E22 (E40, E41).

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
