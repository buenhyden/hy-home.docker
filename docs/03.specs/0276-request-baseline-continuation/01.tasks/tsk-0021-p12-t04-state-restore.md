---
title: "P12-T04 State Backup and Restore Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-03"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0021"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# P12-T04 State Backup and Restore Task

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

Own AC-0022 and W21 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/hy-home.docker/P12-T04.md` of the LLM Wiki prompt package 6.5.0 through merge. Work runs on branch `docs/p12-t04-state-restore` from `main` `6336f926f` under brief p12-t04-v65. The earlier P12-T04 record is SPEC-0274 TSK-0013 (completed, AC-0041 accepted). No restore, snapshot decrypt, secret read or rotation was done. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- New gap: P12-T02 (TSK-0019) and P12-T03 (TSK-0020) added two pieces of Wiki state that the operations contract did not cover. The n8n Data Table `wiki_dispatch_intent` lives in the n8n database on management PostgreSQL, which the mng-pg pgBackRest set already backs up (POL-0021); a restored copy can be older than the Wiki job store. The alias fence ledger is a file on server A that no backup covers; restoring an old copy, or recreating it while earlier leases are alive, would readmit a token already spent.
- `operations-contract.json` now lists both as `state` with mechanism and restore role, and the restore order keeps the ledger (recreated with `--init-fence` only after every earlier publisher lease has expired) before the alias publication, and sets restored open intents to `last_outcome=unknown` before the dispatch runs again, so the flow reconciles them by key before any resend. RUN-0112 carries both steps.
- Handoff to the `collection.py` owner (P12-T02), not changed here: `--init-fence` always starts at fence 0. Counterexample: the ledger is lost while host 1 still holds lease token 7; an operator runs `--init-fence` at once; host 1's late switch with token 7 is accepted although host 2 already published with token 8 before the loss. A floor option fed by the Wiki lease issuer (P05-T03) would remove the wait-for-expiry rule.
- Re-judged without change: the OpenBao policy validator with exact path blocks (AC-P12-T04-13), the access policy, retrieval contract and fixtures, the alert rules and the alias-less first publication in RUN-0112 (AC-P12-T04-14) are reused; the HOME custody record is reused without a new approval because no new Wiki exposure or credential scope was decided (AC-P12-T04-12); the agent memory store stays outside backup by the 2026-11-18 owner decision and apart from the Template SQLite and the Wiki store (AC-P12-T04-10, -11); TSK-0055 criterion 108 stays accepted for its identity, and a Wiki telemetry identity remains PLANNED_OUTPUT (AC-P12-T04-09).

###### Disposition Summary

| Area | Disposition | Owner and resume condition |
| --- | --- | --- |
| Dispatch intent and fence ledger backup and restore | IMPLEMENT_GAP, done here | - |
| `--init-fence` floor | Handed off | `collection.py` owner (P12-T02) with the lease issuer (P05-T03) |
| Isolated decrypt of the daily OpenBao snapshot | BLOCKED_SCOPE | Unseal custody and its own owner approval (RUN-0105) |
| Restore of issued Wiki resources (E07, AC-0034) | BLOCKED_SCOPE | NEW_WIKI_RESOURCE_RESTORE_ONLY after issue (P12-T02 live allocation) |
| RPO and RTO | Owner value | @buenhyden; the synthetic 3-chunk restore is not a target |
| Access, alert, custody, memory and telemetry contracts | REUSE_ACCEPTED | - |

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T04-01, -03, -06, -08, -10 | PASS | A green job, a declaration or a skipped export is never recorded as a restore; E01 to E03 keep each data class apart |
| AC-P12-T04-02, -04, -07 | PASS for the contract; restore NOT_RUN | Tombstones and the revocation ledger apply before vectors; no issued Wiki data exists to restore |
| AC-P12-T04-05 | NOT_RUN | Needs issued resources and the snapshot decrypt approval |
| AC-P12-T04-09, -11, -12, -13, -14 | PASS | Reused records and the passing Wiki suites |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0021 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0021 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0021 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Live restores, the snapshot decrypt and secret rotation are separate approved operations; none ran.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0022 | W21 | automated | New test before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_operations` | 1 | FAIL | Witnessed RED: the contract had no dispatch intent or fence ledger entry | true | - |
| E02 | AC-0022 | W21 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_operations` | 0 | PASS | 7 tests OK, 1 opt-in skipped | true | E01 |
| E03 | AC-0022 | W21 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_access tests.validation.test_wiki_consumer_contract tests.validation.test_wiki_dispatch tests.validation.test_wiki_shared_resources` | 0 | PASS | The other Wiki suites pass | true | - |
| E04 | AC-0022 | W21 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; links, lifecycle and the operations catalog also checked | true | - |
| E05 | AC-0022 | W21 | observation | Issued Wiki resources and the daily OpenBao snapshot | - | Isolated restore and decrypt | - | NOT_RUN | No issued resource; the decrypt needs its own approval | false | - |

##### Resolution Links

E02 resolves E01 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0022 | accept | accepted | E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03, within the evidence above; the items this record leaves NOT_RUN, blocked or with another owner stay open with those owners. Owner acceptance. The issued-resource restore, the snapshot decrypt, RPO and RTO stay with their owners.

#### Handoff

##### Promotion Receipt

The operations contract and RUN-0112 restore steps.

##### Next Owner

@buenhyden. The `--init-fence` floor goes to the P12-T02 owner. The next package input is P12-T05; it is not executed automatically.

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
