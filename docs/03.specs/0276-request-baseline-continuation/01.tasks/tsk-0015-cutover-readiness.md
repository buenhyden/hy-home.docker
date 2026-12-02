---
title: "Cutover Readiness Task"
version: "0.4.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-03"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0015"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# Cutover Readiness Task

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

Own AC-0016 and W15 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/docker/C12-ACCEPT.md` of package 3.2.0 through merge. Work runs on branch `docs/c12-accept` from `main` `4e418ca06` under brief c12-accept. It records observations and corrections only; no acceptance is decided here. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Stale entries corrected in SPEC-0212 TSK-0114: the n8n runner and API-stub runs are no longer listed as untested, and the passt and Codex CLI worker note now states the later installation and the retirement of that route.
- Current observations (2026-12-02): the memory, capture and analysis guards refused copies of foreign stores with bytes unchanged; the observe report shows 0 capture failures and 2 incomplete sessions; private readiness is `NOT_READY`; this session's hooks blocked destructive and secret-reading commands and refused unbound edits; the prompt hook listed matching canonical skills.
- The P16 ledger gains the C12 readiness table with separate fields and states `P17_READY:false` with its reasons. P08 equivalence is judged correct: E17 keeps the probe and guarantee with a newer CLI, and E31 resolves E29.
- Refreshed on 2026-12-02 after the Stage 03 review and the legacy-Task migration (C12 re-input): 5 packages keep open members (0204 TSK-0005, 0006, 0014, 0024; 0212 TSK-0052, 0082, 0092, 0114; 0218 TSK-0002; 0274 TSK-0007; 0276 TSK-0015); SPEC-0263 is closed; the P16 ledger carries the reasons.
- Observed later on 2026-12-02 (E07): the user invoked `/policy-gate-agent`, closing the earlier not-run row. Before that, not run: a representative project skill invocation, which only the user can start (`disable-model-invocation: true`); it stays a P17 reason.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0015 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0015 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0015 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- `P17_READY:false` holds until the locked R2 copies are removed, the Wiki integration is observed and accepted, the six open Stage 03 packages close and one representative skill run is observed.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0016 | W15 | observation | Copies of `.workspace-capture/capture.sqlite3` and `.workspace-memory/memory.sqlite3`, 2026-12-02 | Python 3.12 (.venv) | `refuse_foreign` with the memory, capture and analysis table sets | 0 | PASS | All three refused with `STORE_PURPOSE_MISMATCH`; copies and real stores unchanged | true | - |
| E02 | AC-0016 | W15 | observation | This host's stores and units | Python 3.12 | `python scripts/operations/observe.py report --since 2026-12-01T15:00:00+00:00` | 0 | PASS | 38 events, 0 capture failures, 2 incomplete sessions with owner and next step | true | - |
| E03 | AC-0016 | W15 | observation | The untracked private input | `check-wiki-consumer.py --private-readiness` | `python scripts/validation/check-wiki-consumer.py --private-readiness` | 1 | FAIL | `NOT_READY`, a P17 reason owned by the Blog provider | false | - |
| E04 | AC-0016 | W15 | observation | A representative project skill | Native Claude session | User invocation of one project skill | - | NOT_RUN | Adapters disable model invocation; only the user can start one; a P17 reason | false | - |
| E05 | AC-0016 | W15 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; lifecycle and links also checked | true | - |
| E06 | AC-0016 | W15 | automated | Branch `docs/migrate-legacy-tasks`, 2026-12-02 | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 0 violations after the refresh; open Stage 03 members recounted with `load_spec_packages` | true | - |
| E07 | AC-0016 | W15 | observation | `/policy-gate-agent` invoked by the user in this Claude Code session, `main` a64bf4ed6, 2026-12-02 | Native Claude session | User invocation of one project skill | 0 | PASS | The generated Claude adapter loaded the canonical skill, which was followed: with no governed change named in the request, it failed closed and returned no verdict, as its precondition requires | true | E04 |

##### Resolution Links

E07 resolves E04 with the same observation.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0016 | accept | accepted | E01,E02,E05,E06,E07 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03, within the evidence above; the items this record leaves NOT_RUN, blocked or with another owner stay open with those owners. Owner acceptance. `P17_READY:false` with the reasons in SPEC-0212 TSK-0114.

#### Handoff

##### Promotion Receipt

The C12 readiness table in SPEC-0212 TSK-0114.

##### Next Owner

@buenhyden. P17 waits for the reasons above; the next package input is not executed automatically.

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
