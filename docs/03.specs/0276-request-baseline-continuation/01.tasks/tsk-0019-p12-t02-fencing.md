---
title: "P12-T02 Alias Fencing and Resource Task"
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
artifact_id: "SPEC-0276-TSK-0019"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# P12-T02 Alias Fencing and Resource Task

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

Own AC-0020 and W19 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/hy-home.docker/P12-T02.md` of the LLM Wiki prompt package 6.5.0 through merge. Work runs on branch `feat/p12-t02-alias-fencing` from `main` `a7937cc98` under brief p12-t02-v65. The earlier P12-T02 record is SPEC-0274 TSK-0011 (completed, AC-0039 accepted). The model host is the user-confirmed one (Q6-MODEL-HOST RESOLVED_BY_USER, direction USER_CONFIRMED). No live Wiki resource was created, no model was pulled and no secret was read. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Implemented the remaining cross-host gap (AC-P12-T02-14, R64-P12-T02-03, R62-04): `collection.py switch` takes `fence=(ledger, token)`, and the CLI requires `--fence` for every switch and rollback. Under the existing single-publisher lock, a token not greater than the highest one in the ledger, or a ledger whose published generation is not the expected one, is refused before any Qdrant call that writes; a successful switch records the token and generation in the ledger (0600, owner-checked, symlink refused) and returns the token in its receipt. The management key exists on one host only, so this CLI is the single mutation path, and the token check, the final alias re-read and the POST share one boundary. An independent review (read-only, separate context) found that a missing ledger read as fence 0 and that a reply lost after the POST left the ledger behind; both were fixed before merge: a missing ledger is refused and is created once with `--init-fence` for the served generation, the token and the pending target are recorded before the POST so a lost reply cannot reuse the token and the next publisher continues from the generation actually served, and a failure after the POST is reported as sent but not confirmed. Issuing tokens and expiring leases stays with the Wiki application's lease contract (P05-T03). A GET followed by a POST is still not a compare-and-swap in Qdrant; the fence and the single path close that window.
- Observed the embedding model read-only on the user-confirmed host (R64-P12-T02-04): `embeddinggemma-2:740m` and `embeddinggemma-2:740m-q8_0` share the full digest `f4981a15b998…`, size, quantization Q8_0, architecture, context length, pooling, template, parameters and modelfile; both embed a probe to 768 dimensions with identical leading values, matching the recorded 768-dimension spec and the recorded full digest. The 512 `embedding_length` in the model info is an internal width, not the output dimension. No re-index is needed for the alias.
- Re-judged the rest without change: Wiki allocation targets stay the dedicated dev-pg database, schema and roles and the Qdrant generation collection behind its alias; `opsflow_dev`, the n8n metadata database, `vault-notes` and the agent memory stores are refused as Wiki allocations (SPEC-0276 TSK-0013); payload index type drift is refused (TSK-0011); the public digest and private readiness are current (`READY`, 2026-12-02); the Docker 1 GiB memory ledger and the Template limits stay apart.

###### Disposition Summary

| Area | Disposition | Owner and resume condition |
| --- | --- | --- |
| Cross-host alias fencing | IMPLEMENT_GAP, done here | Lease issue and expiry with the Wiki application (P05-T03) |
| Embedding model identity | VERIFY_REMAINING, done here (PASS) | A digest, dimension or preprocessing change means a new generation |
| Source registry binding | BLOCKED_DEPENDENCY | The Wiki owner produces the approved registry version and digest (P05-T01) |
| Live allocation (database, roles, collection, credentials) | BLOCKED_SCOPE | The Wiki application exists and the owner approves live creation (R64-P12-T02-01) |
| Generation and payload index contracts, namespace refusals, private readiness, memory separation | REUSE_ACCEPTED | - |
| Model generation candidates (Bonsai, TEv1) | NOT_SELECTED here | P05-T10 evaluation; no default is set |

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T02-01, -06, -07, -08 | NOT_RUN | No Wiki resource is issued yet; only declarations exist |
| AC-P12-T02-02, -09, -10 | PASS | Shared databases, opsflow and memory stores are refused as Wiki allocations; the ledgers stay apart |
| AC-P12-T02-03 | PASS | No cloud fallback or model download; the model contract is local only |
| AC-P12-T02-04, -05 | PASS | Readers get alias-scoped Qdrant tokens and no BYPASSRLS role (TSK-0011); no unauthenticated external binding is accepted |
| AC-P12-T02-11 | PASS | The HOME custody record is reused; no new exposure was decided |
| AC-P12-T02-12, -13 | PASS | Registry and private readiness cases and payload type drift stay covered by their tests |
| AC-P12-T02-14 | PASS | A late publisher's older token is refused before any write (E01, E02) |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0019 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0019 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0019 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Live allocation and the registry binding wait for the Wiki application and its owner. The next consumer is P12-T03.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0020 | W19 | automated | New fencing tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_shared_resources` | 1 | FAIL | Witnessed RED: 2 errors and 1 failure (no fence argument; the CLI switched without a token) | true | - |
| E02 | AC-0020 | W19 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_shared_resources` | 0 | PASS | 17 tests OK, 3 opt-in isolated skipped: a late token is refused with no write, a mismatched ledger generation is refused, a planted symlink is refused and the CLI requires `--fence` | true | E01 |
| E06 | AC-0020 | W19 | automated | Review findings as tests before the fix | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_shared_resources` | 1 | FAIL | Witnessed RED: a missing ledger was accepted and a lost reply raised an unhandled error | true | - |
| E07 | AC-0020 | W19 | automated | Candidate after the fix | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_shared_resources` | 0 | PASS | 18 tests OK, 3 opt-in isolated skipped | true | E06 |
| E03 | AC-0020 | W19 | observation | User-confirmed Ollama 0.40.19 on 192.168.0.22:11434, 2026-12-02 | curl, read-only | `/api/tags`, `/api/show` and one `/api/embed` probe for both tags | 0 | PASS | Same full digest, quantization, model info, template and parameters; 768 output dimensions and identical leading values for both | true | - |
| E04 | AC-0020 | W19 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract tests.validation.test_wiki_access tests.validation.test_wiki_dispatch tests.validation.test_wiki_operations` | 0 | PASS | The other Wiki suites pass | true | - |
| E05 | AC-0020 | W19 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; links and lifecycle also checked | true | - |

##### Resolution Links

E02 resolves E01 and E07 resolves E06 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0020 | accept | accepted | E02,E03,E04,E05,E07 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03, within the evidence above; the items this record leaves NOT_RUN, blocked or with another owner stay open with those owners. Owner acceptance. Live allocation and the registry binding stay with their owners.

#### Handoff

##### Promotion Receipt

The fencing rule in the Qdrant README and RUN-0112.

##### Next Owner

@buenhyden. The next package input is P12-T03; it is not executed automatically.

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
