---
title: "P12-T05 Handoff Currency Task"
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
artifact_id: "SPEC-0276-TSK-0022"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# P12-T05 Handoff Currency Task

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

Own AC-0023 and W22 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/hy-home.docker/P12-T05.md` of the LLM Wiki prompt package 6.5.0 through merge. Work runs on branch `docs/p12-t05-handoff-currency` from `main` `0ec109f8c` under brief p12-t05-v65. The earlier P12-T05 record is SPEC-0274 TSK-0014 (completed, AC-0042 accepted). Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Searched the current documents, contracts and tests outside the Specs for statements the P12-T02 to P12-T04 changes replaced. One was stale: the RUN-0112 handoff table still said the Qdrant alias switch had no cross-host lease or fencing. It now states the fencing token check and the dispatch intent store with their owners and resume conditions.
- Already current, reused: the WIKI-01-H01 wording and the `wiki-app` owner note (fixed in `40eef4419`, so the TSK-0014 handoff is closed), the retired blog-data-handoff pointer (README states the 2026-12-01 retirement), the three preparation contracts, the H04 wording, the CI leaf `leaf.wiki-contract-regressions` that runs all five Wiki suites with their isolated classes optional, and the dashboard and OTLP contracts. `wiki-consumer.json` need texts for `wiki-jobs` and `wiki-vector` do not mention the intent store or the fence, but they are not wrong; that file's writer is P12-T02 and nothing was changed there.
- No unmerged proposal was adopted as policy, and no OTLP receiver, secret or port was added.

###### Single Writers

| File or surface | Writer | Consumers |
| --- | --- | --- |
| `wiki-consumer.json`, `infra/04-data/**/provision/`, `collection.py` | P12-T02 | P05, P06, RUN-0112 |
| `infra/07-workflow/n8n/workloads/wiki-dispatch/`, `check-wiki-dispatch.py` | P12-T03 | P05-T03, P06-T02 |
| `access-policy.json`, `retrieval-response.schema.json`, `operations-contract.json`, `check-wiki-access.py`, RUN-0112 | P12-T04 | P05, P06, P10 |
| `interface-policy.json`, routes, MCP registration | NET-W01, NET-W02, NET-W03 | P05-T09 |

###### Open Items by Owner

| Area | Environment axis reached | Owner and resume condition |
| --- | --- | --- |
| AC-0032 to AC-0034 (SPEC-0274) | Local and isolated | Owner acceptance; AC-0034 needs an issued Wiki restore |
| Private readiness | Local `READY` 2026-12-02 | Blog provider when the listing changes |
| Registry binding | Not reached | Wiki owner produces the approved version and digest (P05-T01) |
| Live allocation | Isolated only | Wiki app ready and owner approval |
| Sender intent and cross-host fencing | Isolated n8n and local | Data Table creation and registration with the API; lease issue and the `--init-fence` floor (P05-T03, P12-T02) |
| API stub and runner applicability | Isolated | Live API call with the credential |
| Wiki restore, OTLP receiver | Not reached | Issued resources; Wiki telemetry identity (WIKI-05) |
| R2 unlock and cleanup | Not reached | A real receipt after 2026-12-10 |
| Dashboard viewer check | NOT_RUN | Dashboard owner |

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T05-01, -03 | PASS | The changed consumer row was updated; the rest have a NO_CHANGE reason above |
| AC-P12-T05-02, -04 | PASS | Each open item names the environment it reached; the dashboard viewer stays NOT_RUN |
| AC-P12-T05-05, -06 | PASS | No unmerged proposal adopted; no receiver, secret or port added |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0022 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0022 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0022 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- C12 stays false for the reasons in the P16 ledger; P17 is not run here.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0023 | W22 | review | `main` `0ec109f8c` | git grep | Search outside the Specs for fencing, lease, intent, stub and retired handoff statements | 0 | PASS | One stale RUN-0112 row found and corrected; the others are current | true | - |
| E02 | AC-0023 | W22 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; links, lifecycle and the operations catalog also checked | true | - |

##### Resolution Links

None: no failed row needs a resolution.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0023 | accept | accepted | E01,E02 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03, within the evidence above; the items this record leaves NOT_RUN, blocked or with another owner stay open with those owners. Owner acceptance. The open items above stay with their owners.

#### Handoff

##### Promotion Receipt

The RUN-0112 handoff table.

##### Next Owner

@buenhyden and the owners in the table above. No further package prompt runs automatically.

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
