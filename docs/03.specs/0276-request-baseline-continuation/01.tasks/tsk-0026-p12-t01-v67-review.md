---
title: "P12-T01 v6.7 Readiness Refresh Task"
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
artifact_id: "SPEC-0276-TSK-0026"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-03"
---

# P12-T01 v6.7 Readiness Refresh Task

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

Own AC-0027 and W26 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to run `prompts/hy-home.docker/P12-T01.md` of the LLM Wiki prompt package 6.7.0 through merge. The package observed `main` `d899bc501` (2,812 entries). This refresh runs on `main` `bfd68236c` (2,822 entries, 2,261 blobs, `truncated=false`) on branch `docs/p12-t01-v67-review` under brief p12-t01-v67. The full tree is listed, but only the files named below were read; the unread rest stays with its owners. The earlier records are SPEC-0274 TSK-0010 and this package's TSK-0018 (both completed); this Task refreshes them without editing them. Direct user authorization is the authority; this record is not. The installed brainstorming skill (superpowers 7.0.2) was read. Only one approach fits: refresh the TSK-0018 areas, add the two areas v6.7 adds (the Kafka baseline and the server display names), and change files only where a requirement is unmet. The owner asked that work not stop for approval, so this design is recorded here.

#### Execution Log

##### Work Performed

###### Readiness Refresh

The columns carry the package's `preparation_status`, `source_readiness`, `test_residual`, `implementation_gap` and `runtime_acceptance`, kept apart as `source_vs_recorded_runtime_vs_direct_runtime`. `service_reuse_matrix` and `retired_service_resources` are the rows below.

| Area | Preparation or declaration | Recorded operation | Direct observation (2026-12-03) | Change since TSK-0018 | Disposition and owner |
| --- | --- | --- | --- | --- | --- |
| Preparation contracts | Three schemas: consumer-manifest, source-artifact, job-outbox-handoff; `blog-data-handoff` retired | 33 tests passed on 2026-12-02 | 33 tests pass (E01) | None | REUSE_ACCEPTED (PREPARATION_COMPLETED); not runtime acceptance |
| Consumer contract and private source | `wiki-consumer.json`; source registry PLANNED_OUTPUT | Private readiness `READY` on 2026-12-02 | Contract 0 violations, 4 sources; private readiness `READY` against the supplied local listing (E02) | None | REUSE_ACCEPTED (SOURCE_READY for blog-data); the registry binding stays with the Wiki owner (P12-T02) |
| Shared resources (dev-pg, Qdrant) and the alias fence | Wiki manifests; alias switch fenced by a monotonic lease token and a fence ledger (TSK-0019, accepted) | No Wiki database, role, collection or lease | None created (E02) | The fence is implemented and accepted | Implementation REUSE_ACCEPTED. IMPLEMENT_GAP for the live side: allocation, lease issuing and expiry, and the `--init-fence` floor (P12-T02 and the Wiki owner) |
| n8n main, worker and runner | 2.49.7 with external runners 2.49.7. Since `d45e01c89`, the worker server binds only `n8n_worker_metrics_net` with the queue health check on | Worker readiness 404 recorded on 2026-12-01 and 2026-12-02 | Worker `/healthz` 200 and `/healthz/readiness` 200 `{"status":"ok"}` (E03). This is the queue-mode readiness, which covers the DB and Redis connections. The DB and Valkey containers are healthy as separate observations | The readiness residual is resolved | REUSE_ACCEPTED for worker readiness. It is not Wiki acceptance |
| Wiki dispatch and intent store | Inactive workflow; the sender intent is stored before the first send (TSK-0020, accepted) | Runner refusal, wrong token and API stub passed in isolation; the runner harness was fixed in TSK-0025 | Isolated runner tests passed after the TSK-0025 fix (TSK-0025 E06) | The intent store is implemented; the harness race is fixed | Isolated PASS only. Creating, registering and activating the Data Table, and the Wiki job API, are IMPLEMENT_GAP (P12-T03 and the Wiki owner) |
| Access, OpenBao and restore binding | Policies, access contract; backup class and restore order for the intent store and fence ledger (TSK-0021, accepted) | No Wiki credential and no issued resource to restore | None issued | Restore binding implemented | Credentials and a real restore of issued resources are IMPLEMENT_GAP (P12-T04; SPEC-0274 AC-0034) |
| Opsflow roles and Notifier networks | `opsflow_notifier` 5 s, other roles 30 s; `opsflow_notifier_db_net`, `opsflow_capture_net` | Installed and accepted earlier | The worker is on both, plus `n8n_worker_metrics_net`, and on neither `dev_data_net` nor `mail_net` (TSK-0025 E04) | Metrics network added for Prometheus only | RETAIN. The Wiki budget (60-minute job deadline, its own retry rules) stays separate |
| Hermes stages | Producer, signing, export and ACK | Stage map and the 2026-11-15 Criterion 108 acceptance (SPEC-0212 TSK-0055) | No Hermes path changed since TSK-0018 (E05) | None | REUSE_ACCEPTED within its original identity. No Wiki collection exists. The scheduler check, the `scheduled_instant` refusal and the PID greater than 1 guard are untouched, and nothing is re-sent |
| Observability | Authenticated loopback Alloy OTLP for the existing services. Since TSK-0018, a separate authenticated receiver exists for hy-home.k8s (`e3ab362d6` and three follow-ups) | Grafana criteria 32 and 33 accepted (SPEC-0204) | No Wiki receiver, label set or dashboard exists (E05) | k8s receiver added | REUSE_ACCEPTED for existing consumers. The k8s receiver is not the Wiki receiver. The Wiki OTLP receiver and its three signals are IMPLEMENT_GAP (P12-T04 and the Wiki owner) |
| Host mapping and display names | `host_identity` gives each repository host key its host ID, IP, OS and package alias | Recorded 2026-12-01 | Present (E04). This run adds `display_name`: repository A (package B) is HyHomeLinux, Linux 192.168.0.13; repository B (package A) is HyHome, Windows 192.168.0.22 | Display names added | UPDATE. The stable IDs `CL-HERMES-A`, `CL-OPENCLAW-B` and `external:server-b-ollama` keep their names and endpoints. "server B" there means repository B, which is HyHome, the Windows host. The Wiki on B (Linux) calls the existing Ollama on A (Windows), and an A client calls the Wiki on B; these are separate paths. No rename is needed, so no alias or migration plan is written |
| Kafka (HOME) | cp-kafka 8.4.1, one KRaft broker and controller. Replication factor, offsets replication and min ISR are 1, heap 512M. Topic auto-create is off. Listeners are PLAINTEXT on internal `kafka-1:19092`, host `127.0.0.1:9092` and controller 9093. `kafka-init` creates `infra-events` and `application-logs` (RF 1) | Kafbat UI 1.5.1 with OIDC. Its `readonly` role (`/users`) can view and read the messages of every topic (`.*`). POL-0036 R14 and R15 keep CDC, Connect and Schema Registry out of HOME. NET-W02-H04 closed `kafka_net` as NO_CHANGE on 2026-11-30 | `kafka-1`, `kafka-exporter` and `kafbat-ui` healthy. The topics are `application-logs` and `infra-events`, and there is no consumer group (E06). No Connect or Schema Registry container | Kafbat UI metrics added (`d45e01c89`) | NO_CHANGE. Kafka is NOT_SELECTED for the Wiki (package D09). No Wiki topic, group, ACL, credential or network exists, and the broker's health is not Wiki readiness. Kafbat OIDC authenticates the UI, not Kafka clients. The three-broker LAB (`labs/kafka-cluster`) stays outside root Compose. P12-T02 holds R114 if Kafka is ever selected |

Unchanged from TSK-0018 and still open with their owners: the real Wiki integration (SPEC-0274 AC-0032 to AC-0034, E04 to E06 NOT_RUN), the registry binding, live allocation and credentials, the Wiki route, OTLP and MCP, and the R2 removal after 2026-12-10. Other repositories' heads and services were not looked up (NOT_OBSERVED before W00). DevOps report delivery and the Windows receiver stay with P10 and P06, and nothing was re-sent.

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T01-01, -04, R64-P12-T01-02 | PASS | Preparation contracts are reused as PREPARATION_COMPLETED only, and E04 to E06 of SPEC-0274 TSK-0007 stay NOT_RUN |
| AC-P12-T01-02, -08 | PASS | Declarations, samples, schema passes, broker health and HTTP 200 are not counted as allocation, operation or Wiki acceptance |
| AC-P12-T01-03, -07, -12 | PASS | The Hermes stage map, its failures and its residuals stay as their owner Tasks record them; nothing is re-sent and no scheduler check is bypassed |
| AC-P12-T01-05, -06, R64-P12-T01-03 | PASS | Worker liveness, worker readiness and the DB and Valkey container health are separate observations. Readiness 200 closes the n8n residual only |
| AC-P12-T01-09, -10 | PASS | The dedicated networks and role time limits are kept; the Wiki budget is separate |
| AC-P12-T01-11, -14 | PASS | Later resolutions and the Criterion 108 acceptance are reused within their original scope; the Notifier is not reinstalled |
| AC-P12-T01-13 | PASS | No HOME process was stopped; the PID greater than 1 guard and its isolated tests are kept |
| R64-P12-T01-01 | PASS | The full tree is listed; only the named files were read |
| R66-P12-T01-HOST | PASS | Display names follow the user's naming, and no stable ID, endpoint, client or secret reference changed (E04, E07) |
| R67-P12-T01-KAFKA-BASELINE | PASS | The Kafka row separates the declaration, the recorded policy and UI scope, and this run's observation; there is no Wiki Kafka test, and that stays SKIPPED_NOT_SELECTED |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0026 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0026 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0026 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- No owner question: the display names come from the package's confirmed conditions, and every open item already has an owner.
- The next package input is P12-T02; it does not run automatically.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0027 | W26 | automated | `main` bfd68236c | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.ops.test_wiki_preparation tests.validation.test_wiki_preparation_contracts` | 0 | PASS | 33 tests OK | true | - |
| E02 | AC-0027 | W26 | observation | `main` bfd68236c and the untracked private input | Python 3.12 (.venv) | `python scripts/validation/check-wiki-consumer.py` and `--private-readiness --listing <private listing>` | 0 | PASS | Contract 0 violations; private readiness `READY`; the Wiki resources stay PLANNED_OUTPUT | true | - |
| E03 | AC-0027 | W26 | observation | This host, 2026-12-03 | Docker; BusyBox wget in the worker | `wget -qS` to `/healthz` and `/healthz/readiness` on `10.250.53.2:5678` | 0 | PASS | Both 200; readiness `{"status":"ok"}` | true | - |
| E04 | AC-0027 | W26 | observation | `main` bfd68236c | git | `git ls-tree -r -t HEAD`; `git ls-tree -r HEAD`; `host_identity` and the `external:server-b-ollama` consumers | 0 | PASS | 2,822 entries, 2,261 blobs; the mapping and stable IDs present | true | - |
| E05 | AC-0027 | W26 | observation | `fe8c501f1..bfd68236c` | git | `git log --no-merges` on the Hermes, Alloy and wiki-preparation paths | 0 | PASS | Four Alloy commits for the k8s receiver; none on Hermes or wiki-preparation | true | - |
| E06 | AC-0027 | W26 | observation | This host, 2026-12-03 | Docker; cp-kafka 8.4.1 CLI with `KAFKA_OPTS` cleared | `kafka-topics --list`; `kafka-consumer-groups --list`; `docker ps` | 0 | PASS | Two topics, no consumer group; broker, exporter and UI healthy | true | - |
| E07 | AC-0027 | W26 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-interface-policy.py`; `python -m unittest tests.validation.test_interface_policy` | 0 | PASS | 0 violations; 10 tests OK | true | - |
| E08 | AC-0027 | W26 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 28 selected, 0 violations | true | - |
| E09 | AC-0027 | W26 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-corpus-lifecycle.py`; `python scripts/validation/check-document-links.py --mode alignment`; `--mode commands`; `python scripts/validation/check-operations-catalog.py` | 0 | PASS | 0 violations; both link modes and the catalog PASS | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0027 | accept | accepted | E01,E02,E03,E04,E05,E06,E07,E08,E09 | #remaining-conditions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

AC-0027 waits for the owner's acceptance. The open Wiki items above stay with their owners.

2026-12-15: the owner, @buenhyden, accepted AC-0027 in chat on 2026-12-15 (accepted in chat on 2026-12-15); the open items above stay with their named owners. Every Work Unit assigned to this Task has PASS evidence and each criterion it decides is accepted, so the Task is completed.

#### Handoff

##### Promotion Receipt

`interface-policy.json` `host_identity` now carries the display names.

##### Next Owner

@buenhyden. The next package input is P12-T02; it does not run automatically.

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
