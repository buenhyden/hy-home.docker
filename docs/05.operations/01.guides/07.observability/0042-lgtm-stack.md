---
title: "LGTM Stack Usage Guide"
version: "2.1.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0042"
created: "2026-03-25"
next_review_at: "2027-05-13"
---

# LGTM Stack Usage Guide

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the guide payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose

##### Audience

개발자, 운영자, SRE, AI Agent. `06-observability` tier의 service role, data path, storage 경계를 파악하고 Grafana 탐색 시 확인할 datasource와 backend를 연결할 때 읽는다.

##### Outcome

이 가이드는 `hy-home.docker`의 `06-observability` tier가 제공하는 통합 관측성 stack을 설명한다. 현재 stack은 Prometheus, Loki, Tempo, Grafana에 Alloy, Alertmanager, Pushgateway, node-exporter, cAdvisor, Pyroscope, Gatus, `obs-gpu` 전용 dcgm-exporter, 일회성 `grafana-db-provision`을 더해 metrics, logs, traces, alerts, profiles, availability를 연결한다. OPTIONAL admin 로그 뷰어 Dozzle은 `infra/06-observability/dozzle/docker-compose.yml`에 따로 있다.

대상 독자: 개발자, 운영자, SRE, AI Agent.

- `06-observability` tier의 service role, data path, storage boundary를 빠르게 파악한다.
- Grafana에서 metrics/logs/traces/profiles/alerts를 탐색할 때 어떤 datasource와 backend를 확인해야 하는지 연결한다.
- 개별 서비스 장애 대응은 service별 runbook으로 넘긴다.

###### Boundaries
<!-- core-payload-level:4 -->

- Governing authority: [Observability optimization hardening policy](../../02.policies/07.observability/0044-observability-optimization-hardening.md)
- Subject peers: 없음. 번호 `0042`를 공유하는 Policy나 Runbook은 없다.

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.
- [Prometheus guide](0045-prometheus.md)
- [Loki guide](0043-loki.md)
- [Tempo guide](0049-tempo.md)
- [Grafana guide](0041-grafana.md)
- [Alloy guide](0040-alloy.md)
- [Alertmanager guide](0039-alertmanager.md)
- [Pushgateway guide](0046-pushgateway.md)
- [Pyroscope guide](0047-pyroscope.md)

#### Prerequisites

##### Environment

사용 전에 다음을 확인한다.

- Secret 값은 문서, 로그, task evidence에 기록하지 않는다.

##### Authority

- `infra/06-observability/docker-compose.yml`과 service README를 읽을 수 있는 권한.
- Grafana UI `https://grafana.${DEFAULT_URL}` 접근 권한.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Tier service inventory를 Common Checks의 첫 `rg` 명령으로 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 2 | Data path를 기준으로 각 component 역할을 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 3 | Grafana datasource wiring을 Common Checks의 명령으로 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 4 | Storage와 retention boundary를 `rg`로 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 5 | 서비스별 문서로 이동한다. | 문서에 기록 없음 | 문서에 기록 없음 |

###### Actions
<!-- core-payload-level:4 -->

일반 순서는 다음과 같다.

1. Tier service inventory를 [Common Checks](#common-checks)의 첫 `rg` 명령으로 확인한다.

2. Data path를 기준으로 각 component 역할을 확인한다.

   - **Metrics**: Prometheus가 exporter, service, Alloy self-metrics(`alloy:12345`)를 직접 scrape하고 TSDB 데이터를 `prometheus-data`에 저장한다. Alloy가 모든 metric을 대신 수집하는 구조가 아니다.
   - **Logs**: Alloy가 Docker 로그를 `http://loki:3100/loki/api/v1/push`로 Loki에 보내며, Loki는 chunk/index를 SeaweedFS bucket `loki-bucket`에 저장한다.
   - **Traces**: Alloy가 `4317/4318`에서 OTLP를 받아 Tempo로 trace를 export하며, Tempo는 block을 SeaweedFS bucket `tempo-bucket`에 저장한다. Traefik은 자체 trace를 Alloy를 거치지 않고 `tempo:4317`로 직접 보낸다.
   - **Authenticated OTLP receivers**: HOME은 `.env.example`의 `ALLOY_CONFIG_FILE=config.home.alloy`로 bearer 인증 OTLP/HTTP receiver를 추가한다. k6 quality metric은 `4319` receiver를 거쳐 Prometheus remote write로, Hermes telemetry는 `4320` receiver를 거쳐 Tempo·Loki·Prometheus로 간다. token은 Docker secret 파일로만 읽는다.
   - **Visualization**: Grafana가 Prometheus, Loki, Tempo, Alertmanager, Pyroscope를 위한 datasource를 provision한다.
   - **Alerting**: Prometheus가 `alertmanager:9093`으로 alert를 보낸다.
   - **Batch metrics**: Pushgateway가 단기 job을 위해 metric을 버퍼링한다.
   - **Container metrics**: cAdvisor가 container 리소스 metric을 노출한다.
   - **Host metrics**: node-exporter는 SPEC-0225부터 host network namespace에서 실행하며 `obs_net` gateway 주소에 listen한다. Prometheus와 Alloy는 `extra_hosts`의 `node-exporter:10.250.5.1`로 접근한다.
   - **Profiles**: Alloy가 선언한 pprof target을 scrape해 Pyroscope로 보내며, Pyroscope는 local filesystem backend(`pyroscope-data`)에 저장하고 Grafana datasource를 제공한다. target 선언만으로 수집 성공은 증명되지 않는다.
   - **Availability**: Gatus가 선언된 endpoint를 probe하고 history를 SQLite `gatus-data`에 저장한다.
   - **Grafana state**: Grafana는 외부 PostgreSQL을 구성하지 않으며 dashboard·사용자 등 mutable state를 `grafana-data`의 SQLite에 둔다. `mng-pg`는 `grafana_reader` 계정으로 조회하는 PostgreSQL datasource일 뿐 Grafana state 저장소가 아니다.
   - **GPU metrics**: dcgm-exporter는 `obs-gpu`에서만 선택되며 Prometheus가 `dcgm-exporter:9400`을 scrape한다.

3. Grafana datasource wiring을 확인한다.

   명령은 [Common Checks](#common-checks)에 있다.

4. Storage와 retention boundary를 확인한다.

   ```bash
   rg -n 'bucketnames: loki-bucket|retention_period: 168h|bucket: tempo-bucket|storage.tsdb|pyroscope-data' infra/06-observability/loki/config/loki-config.yaml infra/06-observability/tempo/config/tempo.yaml infra/06-observability/docker-compose.yml
   ```

5. Service-specific 문서로 이동한다.

   - Prometheus: metric과 alert rule
   - Loki: log와 SeaweedFS storage
   - Tempo: trace와 SeaweedFS storage
   - Grafana: dashboard, datasource, SSO
   - Alloy: telemetry 수집 pipeline
   - Alertmanager: alert routing과 silence
   - Pushgateway: ephemeral/batch metric
   - Pyroscope: profile
   - Gatus: availability probe
   - Dozzle: admin 로그 조회

###### Exceptions
<!-- core-payload-level:4 -->

예외와 제한 사항은 아래 항목에 정리한다.

###### 운영 시 주의점
<!-- core-payload-level:4 -->

- **Single-pane assumption**: Grafana UI가 정상이어도 backend datasource가 unhealthy이면 일부 panels만 실패할 수 있다.
- **Retention assumption**: Loki `168h` 요구에는 marker persistence gap이 있고 Tempo는 `block_retention: 24h`를 선언하지만 실제 삭제는 검증되지 않았다. [POL-0048](../../02.policies/07.observability/0048-telemetry-retention.md)의 미준수 구분과 Pyroscope capacity 경계를 따른다. 다른 항목의 regex match는 retention 검증이 아니다.
- **Collector assumption**: Alloy pipeline이 실패하면 Loki/Tempo/Prometheus/Grafana가 정상이어도 telemetry가 비어 보일 수 있다.
- **Recovery split**: Loki·Tempo의 SeaweedFS bucket(`loki-bucket`, `tempo-bucket`) 이력은 backup하지 않고 손실 시 새로 수집하는 데이터다. Prometheus local TSDB는 metric의 durable authority이며 remote-write receiver가 켜져 있어도 외부 장기 저장소를 뜻하지 않는다. tracked config·provisioning, Prometheus TSDB, Grafana SQLite state, Gatus SQLite history는 복구 대상 운영 상태이며 [POL-0048](../../02.policies/07.observability/0048-telemetry-retention.md)과 [POL-0021](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)의 범위를 따른다. observability SQLite는 workspace memory나 Wiki DB 같은 다른 SQLite 저장소와 합치지 않는다.
- **Secret evidence**: SeaweedFS, Grafana, Alertmanager, Prometheus secret 값은 기록하지 않는다.
- **Runbook scope**: 이 stack guide는 복구 절차가 아니다. 장애 대응은 service별 runbook을 따른다.

##### Expected Results

확인 항목과 기대 결과는 아래와 같다.

###### Common Checks
<!-- core-payload-level:4 -->

- `docker compose --profile obs ps`
- `rg -n '^  (prometheus|loki|tempo|alloy|grafana|grafana-db-provision|node-exporter|cadvisor|gatus|pyroscope|alertmanager|pushgateway|dcgm-exporter|dozzle):' infra/06-observability/docker-compose.yml infra/06-observability/dozzle/docker-compose.yml`
- `rg -n 'uid: Prometheus|uid: Loki|uid: Tempo|uid: alertmanager|type: grafana-pyroscope-datasource' infra/06-observability/grafana/provisioning/datasources/datasource.yml`
- `bash scripts/validation/validate-docker-compose.sh`

#### Troubleshooting

##### Symptoms

위 점검 결과가 기대와 다르면 증상별 진단, 재시작과 rollback은 [RUN-0045](../../03.runbooks/07.observability/0045-prometheus.md)으로 넘긴다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

stack 전체를 다루는 runbook은 없다. 반복 실행 절차와 장애 대응은 서비스별 runbook을 따른다: [Prometheus](../../03.runbooks/07.observability/0045-prometheus.md), [Loki](../../03.runbooks/07.observability/0043-loki.md), [Tempo](../../03.runbooks/07.observability/0049-tempo.md), [Grafana](../../03.runbooks/07.observability/0041-grafana.md), [Alloy](../../03.runbooks/07.observability/0040-alloy.md), [Alertmanager](../../03.runbooks/07.observability/0039-alertmanager.md), [Pushgateway](../../03.runbooks/07.observability/0046-pushgateway.md), [Pyroscope](../../03.runbooks/07.observability/0047-pyroscope.md).

- [Operations index](../../README.md)
- [Runbook index](../../README.md)

##### Next Action

stack 전체를 다루는 runbook은 없다. 서비스별 runbook(Prometheus [RUN-0045](../../03.runbooks/07.observability/0045-prometheus.md) 등)을 따른다.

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
