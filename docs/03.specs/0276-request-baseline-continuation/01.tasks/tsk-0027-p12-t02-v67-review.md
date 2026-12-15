---
title: "P12-T02 v6.7 Resource Contract Task"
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
artifact_id: "SPEC-0276-TSK-0027"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-03"
---

# P12-T02 v6.7 Resource Contract Task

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

Own AC-0028 and W27 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to run `prompts/hy-home.docker/P12-T02.md` of the LLM Wiki prompt package 6.7.0 through merge. It runs on `main` `3066d2c6d` on branch `feat/p12-t02-v67-kafka-no-allocation` under brief p12-t02-v67. The earlier records are SPEC-0274 TSK-0011 and this package's TSK-0019 (both completed); this Task re-judges them without editing them. Direct user authorization is the authority; this record is not. The installed brainstorming skill (superpowers 7.0.2) was read. The v6.7 delta for P12-T02 is R114: when Kafka is not selected, issue nothing and keep a decision record. Two ways were weighed. The first records the decision in the contract only. The second also makes the checker refuse a Wiki resource on Kafka, so that "zero issued" is enforced rather than just stated; this one was chosen. The owner asked that work not stop for approval, so this design is recorded here.

#### Execution Log

##### Work Performed

- **Kafka no-allocation (R67-P12-T02-KAFKA-NO-ALLOCATION, R114):** `check-wiki-consumer.py` now refuses any Wiki resource whose service is `kafka-1`, `kafka-init`, `kafka-exporter` or `kafbat-ui`, with the message "Kafka is not selected for the Wiki". `wiki-consumer.json` records the decision in a `backlog` item (`takes: kafka`):
  - It is NOT_SELECTED for the initial Wiki (package D09: PostgreSQL outbox and the existing n8n dispatch).
  - Selecting it needs a measured consumer and replay need.
  - The Wiki owner would then name the events, consumers, retention and capacity.
  - The existing messaging owner would issue topics, groups, principals and ACLs, after broker and Kafbat access are validated against the PLAINTEXT listeners, the Kafbat `readonly` role and NET-W02-H04.

  The README lists the new refusal. No topic, group, principal, ACL, retention change, network or HOME CDC was issued. The live broker still holds only `application-logs` and `infra-events`, with no consumer group (TSK-0026 E06).
- **Model identity (R64-P12-T02-04):** re-observed read-only on the user-confirmed host, Windows HyHome 192.168.0.22:11434 (package A): Ollama 0.40.19. `embeddinggemma-2:740m` and `:740m-q8_0` still share digest `f4981a15b998`, Q8_0 (E03). TSK-0019 E03's full manifest, preprocessing and 768-dimension evidence is reused, so no re-index is needed. The route is the Wiki on B (Linux HyHomeLinux .13) calling this Ollama on A (Q6-MODEL-HOST RESOLVED_BY_USER, USER_CONFIRMED). It is separate from the A-to-B authenticated Wiki API.
- **Reused without change:**
  - The cross-host fence in `collection.py` (TSK-0019, accepted). A token not greater than the ledger's highest, or an unexpected generation, is refused before any write, under the single-publisher lock on the one host with the management key.
  - Payload index type drift refusal (TSK-0011).
  - The dev-pg Wiki manifest's own identity.
  - Namespace refusals: `opsflow_dev`, n8n metadata, `vault-notes` and the agent memory stores are refused as Wiki allocations.
  - Alias-scoped Qdrant tokens with no BYPASSRLS role.
  - The local-only model transport, which fails closed with no cloud fallback and no model download.
  - The versioned source registry with public and private checks kept apart (private readiness `READY`, TSK-0026 E02).
  - The Docker 1 GiB memory ledger, kept apart from the Template's 1 GiB and 4 GiB limits.
  - The HOME custody record.

###### Resource Contract Dispositions

| Area | Disposition | Owner and resume condition |
| --- | --- | --- |
| Kafka for Wiki events | NOT_SELECTED; zero issued; refusal enforced (this Task) | P01-T02 and P05-T03 decide a selection. P12-T02 with the existing messaging owner then issues the scoped resources |
| Cross-host alias fencing | REUSE_ACCEPTED (TSK-0019) | Lease issuing and expiry and the `--init-fence` floor stay with the Wiki owner (P05-T03) |
| Embedding model identity | REUSE_ACCEPTED; re-observed | A digest, dimension or preprocessing change means a new generation (P05-T10, T11, T03) |
| Source registry binding | BLOCKED_DEPENDENCY | The Wiki owner produces the approved registry version and digest (P05-T01) |
| Live allocation (database, roles, collection, object prefix, keyspace, credentials) | BLOCKED_SCOPE | The Wiki application exists and the owner approves live creation (R64-P12-T02-01) |
| Namespace refusals, payload index, private readiness, memory separation, custody | REUSE_ACCEPTED | - |
| Model generation candidates (Bonsai, TEv1) | NOT_SELECTED here | P05-T10 evaluation; no default changes |

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| R67-P12-T02-KAFKA-NO-ALLOCATION | PASS | Nothing is issued on Kafka, and the checker refuses it (E01, E02); the core Wiki resources are not blocked |
| R67-P12-T02-KAFKA-SECURE-BINDING | NOT_RUN | `applicability=KAFKA_SELECTED`, `applicability_disposition=SKIPPED_NOT_SELECTED`; not counted as PASS |
| AC-P12-T02-01, -06, -07, -08, R64-P12-T02-01 | NOT_RUN | No Wiki resource is issued yet; only declarations exist |
| AC-P12-T02-02, -09, -10 | PASS | Shared databases, opsflow and memory stores are refused, and the ledgers stay apart (E04) |
| AC-P12-T02-03 | PASS | Local-only transport, with no cloud fallback or model download (E04) |
| AC-P12-T02-04, -05 | PASS | Alias-scoped readers, no BYPASSRLS role, no unauthenticated external binding accepted (E04) |
| AC-P12-T02-11 | PASS | The HOME custody record is reused; no new exposure was decided |
| AC-P12-T02-12, -13 | PASS | Registry and private readiness cases and payload type drift stay covered (E04) |
| AC-P12-T02-14, R64-P12-T02-03, R65-P12-T02-01 | PASS | The fence suite still refuses a late token before any write (E04) |
| R64-P12-T02-04 | PASS | Both tags share the digest, so no re-index is forced (E03) |
| R64-P12-T02-02 | NOT_RUN | Integration only: no new Blog listing has arrived; the current listing stays `READY` |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0027 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0027 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0027 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- No owner question: Kafka non-adoption is the package's confirmed decision, and every open item already has an owner.
- The next package input is P12-T03; it does not run automatically.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0028 | W27 | automated | New test before the checker change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract` | 1 | FAIL | Witnessed RED: a Wiki queue on `kafka-1`, `kafka-init` and `kafbat-ui` produced no error (3 subtests) | true | - |
| E02 | AC-0028 | W27 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract` | 0 | PASS | 16 tests OK; the repository contract has 0 violations | true | E01 |
| E03 | AC-0028 | W27 | observation | Ollama on 192.168.0.22:11434, 2026-12-03 | curl, read-only | `GET /api/version`; `GET /api/tags` | 0 | PASS | 0.40.19; both tags digest `f4981a15b998`, Q8_0 | true | - |
| E04 | AC-0028 | W27 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract tests.validation.test_wiki_access tests.validation.test_wiki_dispatch tests.validation.test_wiki_operations tests.validation.test_wiki_shared_resources` | 0 | PASS | 83 tests OK; 15 opt-in isolated skipped and NOT_RUN here | true | - |
| E05 | AC-0028 | W27 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 30 selected, 0 violations | true | - |
| E06 | AC-0028 | W27 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-corpus-lifecycle.py`; `python scripts/validation/check-document-links.py --mode alignment`; `--mode commands`; `python scripts/validation/check-script-manifest.py`; `python scripts/operations/provider_surface_renderer.py --check`; `python scripts/validation/check-agent-governance-contract.py`; `python -m unittest tests.lib.test_surface_ownership` | 0 | PASS | All pass; renderer drift 0 | true | - |

##### Resolution Links

E02 resolves E01 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0028 | accept | accepted | E02,E03,E04,E05,E06 | #remaining-conditions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

AC-0028 waits for the owner's acceptance. Live allocation, the registry binding, credentials, the lease issuer and the fence floor stay with their owners.

2026-12-15: the owner, @buenhyden, accepted AC-0028 in chat on 2026-12-15 (accepted in chat on 2026-12-15); the open items above stay with their named owners. Every Work Unit assigned to this Task has PASS evidence and each criterion it decides is accepted, so the Task is completed.

#### Handoff

##### Promotion Receipt

The Kafka refusal in `check-wiki-consumer.py`, the `backlog` decision record in `wiki-consumer.json` and the failure list in its README.

##### Next Owner

@buenhyden. The next package input is P12-T03; it does not run automatically.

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
