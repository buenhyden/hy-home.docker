---
title: "P12-T04 v6.7 Recovery Contract Task"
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
artifact_id: "SPEC-0276-TSK-0029"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-03"
---

# P12-T04 v6.7 Recovery Contract Task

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

Own AC-0030 and W29 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to run `prompts/hy-home.docker/P12-T04.md` of the LLM Wiki prompt package 6.7.0 through merge. It runs on `main` `d7aa07a93` on branch `docs/p12-t04-v67-review` under brief p12-t04-v67. The earlier records are SPEC-0274 TSK-0013 and this package's TSK-0021 (both completed); this Task re-judges them without editing them. Direct user authorization is the authority; this record is not. The installed brainstorming skill (superpowers 7.0.2) was read. The v6.7 delta for P12-T04 has two parts. Kafka's restore case applies only when Kafka is selected. The Wiki OTLP receiver must be added only together with its secret. Neither part asks for a change while Kafka is off and no Wiki identity exists, so the design is to re-observe each protection axis and keep the contracts. The owner asked that work not stop for approval, so this design is recorded here.

#### Execution Log

##### Work Performed

###### Protection Axes

The rows carry the package's `P12-T04-resource-recovery-contract` fields. Declaration, recorded operation and this run's direct observation stay apart.

| Axis | Declaration (`operations-contract.json`, RUN-0112) | Recorded operation | Direct observation (2026-12-03) | Disposition and owner |
| --- | --- | --- | --- | --- |
| Wiki database (`namespace`, `backup_id`, `database_revision`) | Canonical. The dev-pg pgBackRest stanza `dev` with WAL archive, full 2 and differential 6, then Restic offsite. Restore role is administrator | No Wiki database exists | The stanza `dev` is ok with 7 backups; the latest differential finished 2026-12-02 18:52 UTC (E03). This shows the mechanism only: there is no Wiki data in it | `backup_materialized` for the Wiki: none. IMPLEMENT_GAP after live allocation (P12-T02) |
| Qdrant generations and alias (`index_generation`) | Derived. Not backed up; regenerated from the restored database at the pinned revisions, then the alias is recreated by `collection.py` | None | None | REUSE_ACCEPTED (contract) |
| Fence ledger and dispatch intent (`revoke_sequence`, `restore_receipt`) | The ledger is kept, or recreated with `--init-fence` only after every earlier lease has expired, before any alias publication. Restored open intents are set to `unknown` and reconciled by key before any resend (TSK-0021) | Accepted 2026-12-03 | The contract and the suites pass (E01, E02) | REUSE_ACCEPTED. The `--init-fence` floor stays handed off to the `collection.py` owner (P12-T02) with the lease issuer (P05-T03) |
| Tombstones and revocation | Current ACL, revocation ledger and tombstones apply before vectors. Alias-less first publication versus the protected switch | Synthetic 3-chunk restore earlier (E12 of SPEC-0274 TSK-0013) | Suites pass (E02) | REUSE_ACCEPTED for the contract and the synthetic restore. A real Wiki restore (E07, AC-0034) is NOT_RUN |
| Secrets and access (`secret_ref`, `rotation_owner`, `transport_auth`) | `wiki-api.hcl`, `wiki-worker.hcl` and `wiki-migrator.hcl`; exact path blocks; access policy, retrieval contract and fixtures | No Wiki credential issued | `check-wiki-access.py` 0 violations (E01) | REUSE_ACCEPTED. Issue and rotation wait for allocated resources (P12-T04 with WIKI-04). The isolated decrypt of the daily OpenBao snapshot stays BLOCKED_SCOPE on unseal custody (RUN-0105) |
| Daily HOME backup | RUN-0021 state paths | Green daily | `success` 2026-12-03 03:56 KST (E04) | NO_CHANGE. A green run is not Wiki or memory protection: agent memory stays outside backup by the 2026-11-18 owner decision. Removing the 30 locked R2 copies after 2026-12-10, with its receipt, stays open (RUN-0021 section 8.5.1) |
| Telemetry (`wiki_otel_receiver_contract`, `signal_backend_mapping`) | Wiki receiver PLANNED_OUTPUT (WIKI-05): its own bearer secret and a bounded label filter, added only together with that secret. Metrics go to Prometheus, logs to Loki, traces to Tempo | Hermes, OpenClaw and quality receivers accepted. Criterion 108 accepted 2026-11-15 (SPEC-0212 TSK-0055). Grafana criteria 32 and 33 accepted (SPEC-0204) | `config.home.alloy` has receivers quality 4319, Hermes 4320, OpenClaw 4321 and k8s 4322, each with its own bearer auth, and the default 4317/4318, which outputs traces only. There is no Wiki receiver (E05) | REUSE_ACCEPTED for existing consumers. The k8s receiver is not the Wiki receiver, and no token is shared. The Wiki receiver and its three signals are IMPLEMENT_GAP for P05-T13 and P12-T04; a live check of all three signals is R66-P12-T04-OTLP-LIVE under P07-T03 |
| RPO and RTO (`rpo_target`, `rto_target`, `observed_rpo`, `observed_rto`) | PLANNED_OUTPUT, owner value | - | - | Owner value (@buenhyden); the 12.9 to 13.1 s synthetic 3-chunk restore is not a target. Observed values are UNMEASURED |
| Kafka | Not a Wiki data class (not selected, D09) | - | No Wiki topic or group (TSK-0026 E06) | NOT_SELECTED. Topic retention and replication are not backup. R67-P12-T04-KAFKA-RESTORE-CONTRACT stays `SKIPPED_NOT_SELECTED` |
| Memory stores | The Docker agent-context memory (1 GiB ledger, outside backup) and the Template SQLite (1 GiB database, 4 GiB total) | - | Docker store 22 revisions, 11,408 body bytes (SPEC-0276 TSK-0024 E03) | NO_CHANGE; kept apart from each other and from any Wiki store |

The HOME custody record is reused without a new approval, because no new Wiki exposure, user or credential scope was decided. Interface policy, routes and MCP registration stay with NET-W01, NET-W02 and NET-W03. Runner credential and network work stays with P12-T03.

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T04-01, -03, -06, -08, -10 | PASS | A green job, the dev stanza's backups, declarations and receivers are not recorded as a Wiki backup or restore |
| AC-P12-T04-02, -04, -07, R64-P12-T04-03 | PASS for the contract; real restore NOT_RUN | Revocation applies before vectors; there is no issued Wiki data to restore |
| AC-P12-T04-05, R64-P12-T04-02 | NOT_RUN | Need issued resources and the snapshot decrypt approval |
| AC-P12-T04-09, -11, -12, -13, -14 | PASS | Reused acceptances and the passing suites (E01, E02) |
| R65-P12-T04-01, R66-P12-T04-OTLP-CONTRACT | PASS | No Wiki receiver is added without its identity and secret; no other receiver or token is reused (E05) |
| R64-P12-T04-01 | NOT_RUN | Integration only: there is no Wiki identity yet |
| R66-P12-T04-OTLP-LIVE | NOT_RUN | Integration under P07-T03 |
| R67-P12-T04-KAFKA-RESTORE-CONTRACT | NOT_RUN | `applicability=KAFKA_SELECTED`, `applicability_disposition=SKIPPED_NOT_SELECTED`; not counted as PASS |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0029 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0029 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0029 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- No owner question: no new Wiki exposure or credential scope was decided, and every open item already has an owner.
- The next package input is P12-T05; it does not run automatically.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0030 | W29 | automated | `main` d7aa07a93 | Python 3.12 (.venv) | `python scripts/validation/check-wiki-access.py` | 0 | PASS | routes 5, principals 9, retrieval cases 19, 0 violations | true | - |
| E02 | AC-0030 | W29 | automated | `main` d7aa07a93 | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_access tests.validation.test_wiki_operations tests.validation.test_wiki_shared_resources tests.validation.test_wiki_consumer_contract` | 0 | PASS | 54 tests OK; 5 opt-in isolated skipped and NOT_RUN here | true | - |
| E03 | AC-0030 | W29 | observation | `dev-pg`, 2026-12-03 | pgBackRest in the container, read-only | `pgbackrest info --stanza=dev --output=json` as `postgres` | 0 | PASS | Status ok, 7 backups, latest differential 2026-12-02 18:52 UTC | true | - |
| E04 | AC-0030 | W29 | observation | This host, 2026-12-03 | systemd 255 | `systemctl show hyhome-backup.service` | 0 | PASS | `success` at 03:56 KST | true | - |
| E05 | AC-0030 | W29 | observation | `main` d7aa07a93 | grep | `otelcol.receiver.otlp`, endpoints, auth and the default outputs in `config.home.alloy` | 0 | PASS | Five receivers as in the table; default traces only; no Wiki receiver | true | - |
| E06 | AC-0030 | W29 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 31 selected, 0 violations; corpus lifecycle and both link modes also pass | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0030 | accept | accepted | E01,E02,E03,E04,E05,E06 | #remaining-conditions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

AC-0030 waits for the owner's acceptance. Still open with their owners: a real Wiki restore (AC-0034), the snapshot decrypt, the Wiki receiver and its three signals, RPO and RTO, the `--init-fence` floor and the R2 removal after 2026-12-10.

2026-12-15: the owner, @buenhyden, accepted AC-0030 in chat on 2026-12-15 (accepted in chat on 2026-12-15); the open items above stay with their named owners. Every Work Unit assigned to this Task has PASS evidence and each criterion it decides is accepted, so the Task is completed.

#### Handoff

##### Promotion Receipt

None: no durable rule changed.

##### Next Owner

@buenhyden. The next package input is P12-T05; it does not run automatically.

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
