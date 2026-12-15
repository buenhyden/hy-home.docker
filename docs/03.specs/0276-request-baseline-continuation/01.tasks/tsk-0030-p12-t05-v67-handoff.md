---
title: "P12-T05 v6.7 Handoff Currency Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0030"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-03"
---

# P12-T05 v6.7 Handoff Currency Task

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

Own AC-0031 and W30 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to run `prompts/hy-home.docker/P12-T05.md` of the LLM Wiki prompt package 6.7.0 through merge. It runs on `main` `f7248be5a` on branch `docs/p12-t05-v67-handoff` under brief p12-t05-v67. The earlier records are SPEC-0274 TSK-0014 and this package's TSK-0022 (both completed); this Task re-judges them without editing them. Direct user authorization is the authority; this record is not. The installed brainstorming skill (superpowers 7.0.2) was read. Only one approach fits: take each v6.7 P12 change (TSK-0024 to TSK-0029), search for its direct consumers, and update a consumer only where it no longer states the current meaning. The owner asked that work not stop for approval, so this design is recorded here.

#### Execution Log

##### Work Performed

###### Consumer and Selector Currency

| Change (Task, commit) | Source paths | Direct consumers | Disposition |
| --- | --- | --- | --- |
| P12-I01 re-review (TSK-0024, PR #1444) | Records only | None | NO_CHANGE |
| N8N_RUNNERS_ENABLED removal and runner timeout (TSK-0025, PR #1445) | `tests/validation/test_wiki_dispatch.py` | The workflow contract and the manifest name the module, not its arguments | NO_CHANGE |
| Readiness map and display names (TSK-0026, PR #1446) | `interface-policy.json` `host_identity` | `check-interface-policy.py` and its test (they pass). POL-0111, RUN-0111 and the service-integration README do not describe `host_identity`. The worker readiness 404 is no longer stated in any current document (E01) | NO_CHANGE |
| Kafka refusal (TSK-0027, PR #1447) | `check-wiki-consumer.py`, its test, `wiki-consumer.json`, its README | The contract README was updated in that change. RUN-0112's handoff table had no Kafka row | UPDATE: RUN-0112 gains the Kafka row, observed on 2026-12-03 |
| Dispatch re-review (TSK-0028, PR #1448) | `tests/validation/test_wiki_dispatch.py` (assertion message) | None | NO_CHANGE |
| Recovery re-review (TSK-0029, PR #1449) | Records only | None | NO_CHANGE |

The CI selector reached each changed source: `leaf.wiki-contract-regressions` for the Wiki checkers and tests, and the interface policy routes for `interface-policy.json` (TSK-0026 and TSK-0027 E08). Each PR passed hosted CI before merge.

###### Environment Separation

| Surface | Local or isolated | Hosted CI | Live or native |
| --- | --- | --- | --- |
| Wiki checkers and suites | PASS (TSK-0024 to TSK-0029) | PASS on PRs #1444 to #1449 | Not applicable |
| Isolated n8n import, API stub and runner | PASS, plus one runner-fixture FAIL whose cause was not captured (TSK-0028 E03) | Not run there (opt-in) | Not applicable |
| Worker readiness, backup, dev stanza, Kafka topics, Ollama model | - | - | Observed read-only on 2026-12-03 (TSK-0026, TSK-0027, TSK-0029) |
| Wiki integration, allocation, credentials, Wiki OTLP, real restore | - | - | NOT_RUN: no Wiki application |

###### Single-Writer Handoff

| Open item | Held by | Resume condition |
| --- | --- | --- |
| SPEC-0274 AC-0032 to AC-0034 (real integration and restore) | @buenhyden with the Wiki owner | The Wiki application runs and the owner accepts |
| Approved registry binding | Wiki owner (P05-T01), then P12-T02 | Approved version and digest produced |
| Live allocation and credentials | P12-T02, P12-T04 with WIKI-04 | Owner approves live creation after the app exists |
| Data Table creation, registration and activation; the real Wiki API | P12-T03 with the Wiki owner | The Wiki job API and credential exist |
| Lease issuing and expiry; `--init-fence` floor | P05-T03 with P12-T02 | Wiki lease contract |
| Wiki OTLP receiver and its three signals | P05-T13 and P12-T04; live check P07-T03 | The Wiki identity and its secret exist |
| Kafka | P01-T02 and P05-T03 decide; P12-T02 with the messaging owner issues | A measured consumer and replay need; until then NOT_SELECTED, and its NOT_RUN blocks nothing |
| R2 locked copies | @buenhyden (RUN-0021 section 8.5.1) | After 2026-12-10, with the real unlock, forget and prune receipt; the date alone does not settle it |
| Interface policy, routes, MCP registration | NET-W01, NET-W02, NET-W03 | Unchanged writers |

The P16 ledger (SPEC-0212 TSK-0114) keeps `P17_READY:false` on the R2 copies and the real Wiki integration, and does not list Kafka. It is not changed here (E02). The Hermes Agent and Research dashboards and Criterion 108 keep their original scope; no new Wiki acceptance is inferred from them. The retired `blog-data-handoff` appears only as history. The untracked private input is used only through `--private-readiness`, never assumed to exist.

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T05-01, R64-P12-T05-01 | PASS | Each changed consumer is updated or has a NO_CHANGE reason; only the affected guarantees were re-checked |
| AC-P12-T05-02, -04 | PASS | Local, isolated, hosted and live results stay apart, and unrun consumers stay NOT_RUN |
| AC-P12-T05-03, R64-P12-T05-03 | PASS | Current paths only; no package file is a runtime input |
| AC-P12-T05-05, -06 | PASS | No unmerged proposal is treated as policy, and no receiver, secret or port was created |
| R65-P12-T05-01, R64-P12-T05-02, R64-P12-I01-02 | PASS | `P17_READY:false` stays, with its owners and resume conditions |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0030 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0030 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0030 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- No owner question: every open item already has an owner.
- This closes the Docker P12 inputs of the package for this run. The next inputs are outside this repository, or after W00; none runs automatically.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0031 | W30 | observation | `main` f7248be5a | git | `git grep` for the readiness 404 wording, `host_identity` and Kafka in the operations documents, the n8n README and the ledger | 0 | PASS | No stale readiness statement; no consumer describes `host_identity`; RUN-0112 had no Kafka row | true | - |
| E02 | AC-0031 | W30 | observation | `main` f7248be5a | grep | Read `P17_READY` in SPEC-0212 TSK-0114 | 0 | PASS | `false` on the R2 copies and the Wiki integration; Kafka absent | true | - |
| E03 | AC-0031 | W30 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 33 selected, 0 violations. An earlier run failed because two tables used the `Item` and `Owner` columns of the template's Execution Items table; those headers were renamed | true | - |
| E04 | AC-0031 | W30 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-corpus-lifecycle.py`; `python scripts/validation/check-document-links.py --mode alignment`; `--mode commands`; `python scripts/validation/check-operations-catalog.py` | 0 | PASS | 0 violations; both link modes and the catalog PASS | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0031 | accept | accepted | E01,E02,E03,E04 | #remaining-conditions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

AC-0031 waits for the owner's acceptance. The open items in the handoff table stay with their owners.

2026-12-15: the owner, @buenhyden, accepted AC-0031 in chat on 2026-12-15 (accepted in chat on 2026-12-15); the open items above stay with their named owners. Every Work Unit assigned to this Task has PASS evidence and each criterion it decides is accepted, so the Task is completed.

#### Handoff

##### Promotion Receipt

The Kafka row in RUN-0112.

##### Next Owner

@buenhyden. No further Docker P12 input remains in the package for this run.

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
