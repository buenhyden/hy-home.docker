---
title: "k8s OTLP Ingest Task"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-03"
layer: "specs"
artifact_id: "SPEC-0204-TSK-0029"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-12-02"
---

# k8s OTLP Ingest Task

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

Own criterion 30 and W90 in the [Spec](../spec.md) and [Plan](../plan.md), and the findings of the 2026-12-02 handoff from the hy-home.k8s session.

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to read `_workspace/hy-home-docker-handoff-20261202.md` and act on it, and approved applying the receiver live after merge (generate the token without printing it, recreate only `alloy`, confirm 401). The handoff records the operator decision that k8s telemetry uses its own authenticated OTLP path like Hermes. The user added the public registry row OBS-019 to `secrets/SENSITIVE_ENV_VARS.md.example`, a directory this agent may not read or write. Work runs on branch `feat/k8s-otlp-receiver` from `main` `0f4e46bd0` under brief docker-handoff-20261202. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Tempo long-term storage (handoff 1): not a fault. On 2026-12-02 the backend held 84 blocks (`tempodb_blocklist_length`), had taken 73,600 PUTs and served a search for day-old traces; the single binary does not use the block builder, so its zero consume count is expected. The Tempo README contradiction is real: it still called the 3.1.1 rollout `NOT_RUN` while `hy/tempo:3.1.1-seaweedfs` had run for three days. No approval record for that rollout was found; the README now states the observation and leaves the isolated test, backup restore, rollback and the approval record to the owner.
- Prometheus self-metrics (handoff 2): not reproduced here. `up{job="tempo"}` and `up{job="alloy"}` are 1, `tempo_distributor_spans_received_total` and `otelcol_exporter_sent_spans_total` exist and 313 `otelcol_*` series are stored; `otelcol_exporter_send_failed_spans_total` is absent because no send has failed. The "No data" was most likely read from another Grafana data source; no change.
- Unnamed container (handoff 3): the Alloy tailer errors ran from 11:47 to 13:53 UTC on 2026-12-02, about every three minutes, which matches the owner-approved isolated n8n test containers of SPEC-0276 TSK-0020 (`docker run --rm` without `--name`). The container is gone, so the image was not read back; the match is by time. The isolated tests now name their containers `hyhome-test-wiki-dispatch-<pid>-<n>`.
- k8s receiver (handoff 4): `config.home.alloy` gains `otelcol.receiver.otlp "k8s"` on 4322 with `otelcol.auth.bearer "k8s"` from `k8s_otlp_token`; traces join the default batch to Tempo, logs go to Loki with `cluster="hy-k8s"` and the service and namespace as labels, and metrics go to Prometheus with `cluster` forced to `hy-k8s` and a fixed label allow-list. Compose grants the secret and publishes `${HOST_LAN_BIND_IP:-192.168.0.13}:${ALLOY_K8S_OTLP_HOST_PORT:-4322}:4322`; the LAN publication allow-list, the service interface ledger, the secret catalog (OBS-019), `.env.example`, the service inventory, the Alloy README, guide and runbook follow. The unauthenticated 4317/4318 receiver is unchanged. On 2026-12-03 the owner chose `secret/platform/k8s-otlp` (property `token`) for the k8s ESO copy; `eso-read-platform.hcl` (read) and `operator.hcl` (write) allow it and RUN-0096 holds the steps. Writing the policies needs a root session and the KV write an OIDC login, so the owner runs them.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0029 | draft | ready | #inputs-and-authority |
| SPEC-0204-TSK-0029 | ready | in-progress | #work-performed |
| SPEC-0204-TSK-0029 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The token travels as a bearer header over plain HTTP. The LAN port guard (`HYHOME-LAN-GUARD`) now also drops new connections to 192.168.0.13:4322 that arrive on `enp4s0`, as for 4317 and 4318, so only callers on this host, such as the k3d nodes, reach it. Re-applying the host guard (`hyhome-lan-port-guard.service`) needs root and is the owner's step; until then the LAN can reach 4322, still behind the bearer token. A TLS route like OpenClaw's is the upgrade if a remote cluster sends.
- `tests.validation.test_secret_metadata_sync` fails 15 cases with a missing Python module both on `main` and on this branch; it is not caused by this change.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 30 | W90 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_quality_observability | Branch with the new tests, before the change | FAIL | Witnessed RED: 2 failures (no k8s receiver, port or secret) | required | - |
| E02 | 30 | W90 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_quality_observability | Branch after the change | PASS | 25 tests OK, including the two k8s cases | required | E01 |
| E03 | 30 | W90 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_secret_catalog_contract tests.lib.ops.test_secret_catalog tests.lib.ops.test_secret_structure tests.validation.test_p02_service_contracts | Branch after the owner added the `OBS-019` row | PASS | Secret catalog and the LAN publication allow-list with 4322 | required | - |
| E04 | 30 | W90 | method=automated; tool=docker, Alloy v1.22.0 in the running container; command=alloy fmt /etc/alloy/config.alloy | Branch | PASS | Syntax OK | required | - |
| E05 | 30 | W90 | method=automated; tool=bash, docker compose, Python3; command=bash scripts/validation/validate-docker-compose.sh; bash scripts/hardening/check-all-hardening.sh; python3 scripts/validation/check-operations-catalog.py | Branch after the m0021 row | PASS | selections=61 services_total=282; hardening all passed; operations-catalog PASS | required | - |
| E07 | 30 | W90 | method=automated; tool=Python3; command=python3 -m unittest tests.lib.supply_chain.test_update_gates | PR #1424 `candidate-core` | FAIL | 14 failures: the root and observability Compose edits changed the SEC01 ledger's Compose file hashes for 13 observability rows | required | - |
| E08 | 30 | W90 | method=automated; tool=Python3; command=python3 -m unittest tests.lib.supply_chain.test_update_gates | Branch after `python -m scripts.lib.supply_chain.ledger_rebind --write` (hash-only, 13 rows; no image or build change) | PASS | 43 tests OK | required | E07 |
| E09 | 30 | W90 | method=automated; tool=Python3; command=python3 scripts/validation/check-interface-policy.py | PR #1424 `candidate-core` (`test_interface_policy`) | FAIL | `alloy/port/...:4322` was an unclassified interface | required | - |
| E10 | 30 | W90 | method=automated; tool=Python3; command=python3 scripts/validation/check-interface-policy.py | Branch after the 4322 entry in `interface-policy.json` (restricted-direct, bearer, LAN of A) | PASS | violations=0 | required | E09 |
| E11 | 30 | W90 | method=automated; tool=Python3; command=python3 -m unittest tests.validation.test_lan_access | PR #1424 `candidate-core` | FAIL | The LAN guard plan did not drop the new ledger port 4322 | required | - |
| E12 | 30 | W90 | method=automated; tool=Python3; command=python3 -m unittest tests.validation.test_lan_access | Branch after adding 4322 to `lan-port-guard.sh` | PASS | 5 tests OK | required | E11 |
| E06 | 30 | W90 | method=observation; tool=curl, docker compose; command=after merge: create the token file (0640), recreate alloy, POST without a token to the LAN 4322 receiver and read the other receivers | Live HOME | NOT_RUN | Runs after merge under the user's approval | required | - |
| E13 | 30 | W90 | method=observation; tool=curl, docker compose; command=after merge: create the token file (0640), recreate alloy, POST without a token to the LAN 4322 receiver and read the other receivers | Live HOME, `main` `e59de783e`, 2026-12-03 | PASS | Owner created the token file (mode and group copied from the OpenClaw token); `docker compose -p hy-home-infra --profile obs up -d --no-deps alloy`; alloy healthy with config.home.alloy, 192.168.0.13:4322 and the k8s_otlp_token grant; 4322 and 4320 answer 401 without a token, the anonymous 4318 answers 200 as before; default, hermes and openclaw receivers kept accepting spans (1,342, 115 and 43 in 10 minutes, Prometheus) | required | E06 |

##### Resolution Links

E02 resolves E01, E08 resolves E07, E10 resolves E09 and E12 resolves E11 with the same check; E13 resolves E06.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 30 | accepted | E01,E02,E03,E04,E05,E06,E07,E08,E09,E10,E11,E12,E13 | Owner @buenhyden accepted on 2026-12-03 in this chat for the HOME side: the receiver answers 401 without a token and the other receivers kept working (E13); the k8s switch and the signal readback stay with hy-home.k8s | @buenhyden |

##### Remaining Conditions

Accepted for the HOME side on 2026-12-03. Open with their owners: the k8s switch and the readback of the three signals (hy-home.k8s), the host LAN guard and the OpenBao token copy at `secret/platform/k8s-otlp` (owner). The live 401 check (E06) after merge, then the k8s side's switch and the signal readback in Tempo, Loki and Prometheus; owner acceptance.

#### Handoff

##### Promotion Receipt

The Alloy README, guide and runbook; the Tempo README observation.

##### Next Owner

@buenhyden; hy-home.k8s for the ADR, ESO path and the switch.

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
