---
title: "Namespace Consumers Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0014"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# Namespace Consumers Task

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

Own AC-0015 and W14 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/docker/C11-PREPARE-CUTOVER.md` of package 3.2.0 (designs D11 and D17) through merge. Work runs on branch `feat/c11-namespace-consumers` from `main` `02cba9d7b` under brief c11-cutover. No real number changes; the cutover itself is P17's. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Found: the history check collected every number in the HEAD-reachable history and refused a space below it, and a removed Stage 03 package needed its number in the active space's `reserved_history`. After a cutover both would refuse the new namespace, so a new SPEC-0001 could not be issued (the D11 circular dependency).
- Changed: the Registry may name the closed namespace's last commit as `identity_namespaces.predecessor_commit` (schema: a full commit only). `identity_history.namespace_history_refs` then scans `^predecessor HEAD`, and the full-scope metadata check uses it; a missing or malformed value keeps the whole history in scope. `_recorded_retirements` also records a package that the closed commit holds when every member is in a disposition-entry status; an open member still blocks it. DOCUMENTATION-PROTOCOL R262 and R263 state the rules.
- Rehearsal on a throwaway worktree of `02cba9d7b`, removed afterwards: the prepared namespace allocates `SPEC-0001`; after a simulated cutover commit the whole history still yields Spec numbers up to 276, while the namespace-scoped scan, current files included, yields only 1.
- Disposition count on `main`: 14 Stage 03 packages, 8 whose members are all in disposition states and 6 with open members (0204, 0212, 0218, 0263, 0274, 0276), which block the cutover until their obligations close; SPEC-0274 stays among them.
- Already current and not changed: the skill and bootstrap texts named in D32-SKILL-02 and D-07 no longer require old documents or history as input; the postflight rule names Git only for reverting a change; shared memory provenance needs no Spec or Git revision.
- SPEC-0212 TSK-0114 Remaining Conditions were refreshed: 162 accepted; the locked R2 copies and any foreign worktree, stash or branch stay required conditions.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0014 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0014 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0014 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The 86 pending-disposition references and the renumbering itself stay with P17; this Task changes no number and removes no document.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0015 | W14 | automated | New namespace history tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_identity_history.NamespaceHistoryTests` | 1 | FAIL | Witnessed RED: no namespace-scoped history | true | - |
| E02 | AC-0015 | W14 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_identity_history.NamespaceHistoryTests` | 0 | PASS | The closed namespace's 276 is not an input; SPEC-0001 is the only Spec number; a malformed value falls back; the schema takes only a full commit | true | E01 |
| E03 | AC-0015 | W14 | automated | New cutover retirement test before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_spec_packages -k cutover_retires` | 1 | FAIL | Witnessed RED: no cutover retirement | true | - |
| E04 | AC-0015 | W14 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_spec_packages -k cutover_retires` | 0 | PASS | Only the finished closed-namespace package is recorded; the open one and a new one are not | true | E03 |
| E05 | AC-0015 | W14 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_identity_history tests.lib.document_governance.test_spec_packages tests.lib.document_governance.test_registry` | 0 | PASS | 398 tests OK | true | - |
| E06 | AC-0015 | W14 | observation | Throwaway worktree of `02cba9d7b`, removed | Python 3.12 | Rehearsed allocation and a simulated cutover commit | 0 | PASS | `SPEC-0001` allocated; whole history yields up to 276, the namespace-scoped scan only 1 | true | - |
| E07 | AC-0015 | W14 | observation | `main` `02cba9d7b` | Python 3.12, `load_spec_packages` | Disposition count of Stage 03 packages | 0 | PASS | 14 packages: 8 retirable, 6 with open members (0204, 0212, 0218, 0263, 0274, 0276) | true | - |
| E08 | AC-0015 | W14 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; lifecycle, links and governance contract also checked | true | - |

##### Resolution Links

E02 resolves E01 and E04 resolves E03 with the same checks.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0015 | accept | accepted | E02,E04,E05,E06,E07,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. Owner acceptance. The real cutover stays with P17 after the open obligations close.

#### Handoff

##### Promotion Receipt

DOCUMENTATION-PROTOCOL R262 and R263, the profile schema field and the namespace-aware consumers.

##### Next Owner

@buenhyden. The next input for this workspace is C12-ACCEPT; it is not executed automatically.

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
