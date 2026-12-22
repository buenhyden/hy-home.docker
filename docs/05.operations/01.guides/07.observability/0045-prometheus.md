---
title: "Prometheus Usage Guide"
version: "2.1.2"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "GDE-0045"
parent_ids:
- "POL-0045"
implementation_services:
  infra/06-observability/docker-compose.yml:
  - dcgm-exporter
  - node-exporter
  - prometheus
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Prometheus Usage Guide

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

Prometheus compose service, scrape config, alert rule, TSDB 경계를 확인하거나 새 scrape target과 alert rule을 검토하는 운영자, SRE, 개발자, AI agent.

##### Outcome

이 가이드는 `06-observability` 계층의 Prometheus 사용 맥락과 설정 확인 방법을 설명한다. Prometheus는 `PROMETHEUS_CONFIG_FILE`이 고른 config(Compose 기본값 `prometheus.dev.yml`, 같은 내용의 `prometheus.yml`)를 `/etc/prometheus/prometheus.yml`로 마운트해 그 scrape job을 기준으로 metrics를 수집하고, `config/alert_rules/`의 rule files를 평가하며, `prometheus-data` TSDB volume에 데이터를 저장한다.

대상 독자는 운영자, SRE, 개발자, AI agent다.

- Prometheus compose service, scrape config, alert rule, TSDB 경계를 빠르게 파악한다.
- 새 scrape target이나 alert rule을 검토할 때 확인할 파일과 검증 명령을 찾는다.
- 반복 실행, reload, restart, TSDB 증상 분류는 연결된 runbook으로 넘긴다.

###### Boundaries
<!-- core-payload-level:4 -->

- Declared parent: [Prometheus Operations Policy](../../02.policies/07.observability/0045-prometheus.md) (`POL-0045`)
- Governing authority: [Observability optimization hardening policy](../../02.policies/07.observability/0044-observability-optimization-hardening.md)
- Subject peers: [Policy](../../02.policies/07.observability/0045-prometheus.md) (`POL-0045`), [Runbook](../../03.runbooks/07.observability/0045-prometheus.md) (`RUN-0045`)

- [Runtime image declarations](../../../../infra/06-observability/docker-compose.yml)

#### Prerequisites

##### Environment

실행 환경은 `obs` profile의 `prometheus` container와 `infra/06-observability/prometheus/config/` 아래 config다.

##### Authority

Repository checkout과 `infra/06-observability/docker-compose.yml`, `infra/06-observability/prometheus/config/` 아래 config를 읽을 권한이 필요하다. 실행 중인 서비스를 볼 때는 `obs` profile과 `prometheus` container에 대한 읽기 전용 점검 권한이면 충분하다. Docker Secret 값은 열람하지 않고, 문서에는 secret ID와 file reference만 적는다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Compose service 경계, scrape job, rule file 경계를 Common Checks의 명령으로 확인 | 문서에 기록 없음 | reload, restart, scrape 장애, TSDB 증상은 `RUN-0045`로 넘긴다 |
| 2 | config나 rule을 바꾸기 전후에 `promtool`로 검증 (명령은 `RUN-0045` 절차가 소유) | 문서에 기록 없음 | 검증하지 않은 rule은 reload 시 evaluation failure로 이어질 수 있다; 복구는 `RUN-0045`로 넘긴다 |
| 3 | Prometheus UI `Targets` page나 API로 target 상태 확인 (route `https://prometheus.${DEFAULT_URL}`, 내부 health `http://localhost:9090/-/healthy`) | 문서에 기록 없음 | reload, restart, scrape 장애, TSDB 증상은 `RUN-0045`로 넘긴다 |
| 4 | reload, restart, scrape 장애 대응, TSDB 증상 분류가 필요하면 runbook으로 이동 | 문서에 기록 없음 | reload, restart, scrape 장애, TSDB 증상은 `RUN-0045`로 넘긴다 |

###### Actions
<!-- core-payload-level:4 -->

정상 사용과 확인 절차는 아래 항목을 따른다.

###### 선택 계획과 기대 대상
<!-- core-payload-level:4 -->

`scripts/operations/compose-start.py plan`은 공개 Compose와 companion 정책을
기준으로 전체 선택 또는 특정 대상을 계획한다. 계획은 승인이나 기동이 아니다.
전체 선택의 기대 대상, scrape 성공, backend 상태와 최신 수집 시각은 각각 확인한다.
단일 대상 계획으로 전체 기대 대상을 덮어쓰지 않는다. 생성된 계획 적용과 복구
경계는 [RUN-0045](../../03.runbooks/07.observability/0045-prometheus.md)를 따른다.
기존 DEV 의도 설정 `PROMETHEUS_DEV_DATA_EXPECTED=on|off`와 전체 선택이 충돌하면
자동으로 값을 바꾸지 않고 원인을 확인한다. 과거 수용이나 정적 규칙 검증은
실제 운영 재적재·경보 전달의 증거가 아니다.
`ObservationSamplesStale`은 수집 간격의 세 배와 120초 중 큰 신선도 기준을
초과한 뒤 1분 유예가 지속될 때 발화한다. 따라서 기준을 넘은 즉시 경보가
발생한다고 해석하지 않는다.
생성된 기대 설정의 임시 경로는 재부팅이나 정리로 사라질 수 있다. 재생성과
컨테이너 재시작 전 경로 확인은 연결된 runbook을 따른다.

###### Normal use
<!-- core-payload-level:4 -->

1. Compose service 경계, scrape job, rule file 경계를 [Common Checks](#common-checks)의 명령으로 확인한다. Scrape/rule 목록은 선택된 config와 `rule_files`가 가리키는 파일에서 읽는다. 아래 퇴역한 Spec 수치는 그 시점의 근거이며 현재 목록을 복제하지 않는다.
2. Config나 rule을 바꾸기 전후에는 `promtool`로 검증한다. 명령과 rule glob 확장 주의는 [RUN-0045 절차](../../03.runbooks/07.observability/0045-prometheus.md#steps)가 소유한다.
3. Target 상태는 Prometheus UI `Targets` page나 API로 확인한다. Route는 `https://prometheus.${DEFAULT_URL}`이고, container 내부 health endpoint는 `http://localhost:9090/-/healthy`다.
4. Reload, restart, scrape 장애 대응, TSDB 증상 분류가 필요하면 runbook으로 이동한다.

###### Architecture
<!-- core-payload-level:4 -->

```mermaid
graph TD
    subgraph "Scrape Targets"
        A[Traefik]
        B[Infrastructure Services]
        C[Application Services]
        D[Alloy Collector]
    end

    subgraph "Prometheus"
        P[Core Engine]
        Rules[Alerting Rules]
        TSDB[(TSDB Storage)]
    end

    A & B & C & D -->|Scrape| P
    P --> Rules
    P --> TSDB
    Rules -->|Trigger| AM[Alertmanager]
    P -.->|Query| G[Grafana]
```

###### Key Components
<!-- core-payload-level:4 -->

주요 구성 요소는 아래 항목으로 나눈다.

###### Scrape Configurations
<!-- core-payload-level:5 -->

`prometheus.yml`과 `prometheus.dev.yml`은 같은 job 목록을 담는다(2026-11-06 기준 38개, 개수는 config가 소유한다). Compose는
`PROMETHEUS_CONFIG_FILE`로 둘 중 하나를 고르며, 계약 테스트가 두 파일의 `scrape_configs`가
같은지 확인한다.

- **Host and containers**: node-exporter, cAdvisor, DCGM exporter.
- **Observability**: Prometheus, Alertmanager, Alloy, Loki, Tempo, Pyroscope, Grafana, Gatus.
- **Gateway, auth, security**: Traefik, Keycloak, OAuth2 Proxy(`:44180`), OpenBao.
- **Datastores and tooling**: `mng-pg`와 `mng-valkey` exporter, Qdrant, SeaweedFS S3·master·volume·filer, registry(debug listener `:5001`).
- **Workflow and AI**: Airflow statsd exporter(`airflow-monitor`), Flower, n8n, Ollama exporter.
- **On-demand**: Kafka broker(JMX agent), Kafka exporter. Valkey cluster, PostgreSQL HA/HAProxy, etcd, MongoDB, Cassandra, OpenSearch는 독립 LAB(`labs/`)으로 옮겨져 HOME이 수집하지 않는다. 이 서비스가 멈춰 있으면 target이 down인 것이 정상이며, `up`을 보는 alert는 이 job을 감시하지 않는다.

규칙:

- Datastore job은 `domain="datastores"` 외에 `db_scope`(`mng`/`dev`), `db_engine`, `expected_state` label을 붙여 MNG와 DEV를 따로 알린다. DEV exporter target(`dev-pg-exporter`, `dev-valkey-exporter`)은 시작 script가 `/etc/prometheus/targets/`에 렌더링하며, `PROMETHEUS_DEV_DATA_EXPECTED`는 `on` 또는 `off`여야 한다.
- SeaweedFS는 S3·master·volume·filer를 job 하나씩 수집한다. Prometheus는 master·volume·filer를 위해 전용 internal `seaweedfs_metrics_net`에 연결된다.
- 소스 하나는 job 하나가 수집한다. 같은 target을 두 job이 긁으면 series가 두 벌 생긴다(이전 `airflow-exporter`, Alloy self remote-write의 `integrations/self`).
- 모든 target에 `cluster="hy-home"`, `namespace="hy-home"` 라벨을 붙인다. mixin 대시보드가 이 라벨로 변수를 채운다. PostgreSQL HA의 클러스터 이름은 `pg_cluster` 라벨이다.
- Prometheus는 `--enable-feature=exemplar-storage`로 exemplar를 저장해 Grafana에서 metric → trace 링크가 동작한다.

###### GPU metrics (DCGM Exporter, `obs-gpu`)
<!-- core-payload-level:5 -->

`dcgm-exporter`는 `obs-gpu`에서만 선택되며, 퇴역한 Spec Task에서 소유자가 `obs-gpu`를
HOME에 추가했으므로 HOME이 이를 시작한다(POL-0078). Compose device reservation을 통해 모든 NVIDIA GPU를 예약하고,
추가 capability 없이 실행되며(host GPU가 제공할 수 없어 DCP profiling field용
`SYS_ADMIN` grant는 제거됨), `obs_net`에서만 `9400`을 노출한다. `prometheus.yml`과
`prometheus.dev.yml` 모두 항상 `domain="gpu"` label로 `dcgm-exporter:9400`을
scrape한다. 그래서 profile이 꺼져 있으면 target은 down 상태가 되고
`PrometheusInfraTargetsMissing`(10분, warning)이 울린다.

Grafana dashboard `Infrastructure/dcgm-exporter.json`과 `alert_rules.local.gpu.yml`
rule(temperature, framebuffer; XID rule은 이 GPU가 XID series를 내지 않아 퇴역한 Spec에서 제거)은 DCGM metric만 읽는다. Dashboard가 있거나
rule이 조용하다고 해서 collection의 증거가 되지는 않는다. 2026-09-21 read-only host
check에서 GeForce GTX 1060 6 GB 1대, 설치된 NVIDIA driver, `nvidia` Docker runtime,
NVIDIA Container Toolkit을 확인했다(정확한 버전은 pin이 아니라 Task evidence다).
DCGM은 data-center GPU를 대상으로 하며 이 consumer card에서는 일부 field가 누락될
수 있다. 그래서 승인된 실행이 `up{job="dcgm-exporter"} == 1`과 비어있지 않은
`DCGM_FI_DEV_GPU_TEMP_CELSIUS`, `DCGM_FI_DEV_FB_USED_BYTES` series를 예상되는 `gpu`/`modelName`
label과 함께 보여주기 전까지 collection은 **미검증** 상태다.

###### Alerting Rule System
<!-- core-payload-level:5 -->

Rule은 `config/alert_rules/`에 domain별 file로 나뉘어 있다.

- Local domain file은 `alert_rules.local.*.yml` naming pattern을 사용한다.
- Keycloak, OpenBao(`alert_rules.openbao.yml`, OpenBao가 유지하는 `vault_` metric
  prefix를 읽음)와 recording rule(`recording_rules*.yml`)은 explicit file 또는 glob으로
  loading된다. recording rule은 Loki·Tempo mixin의 것만 있으며 upstream 그대로 둔다.
- Rule 변경은 reload 전에 validate해야 한다.

퇴역한 Spec(2026-09-30)의 rule 기준:

- 각 rule은 소스 서비스가 실행 중일 때 실제로 방출하는 metric 이름만 쓴다. 2026-09-29 감사에서
  78개 중 26개가 방출되지 않는 이름을 써서 발화할 수 없었다(Keycloak 전부, OpenSearch의
  `elasticsearch_*`, `TraefikServiceDown`, `N8nWorkflowFailed`, `GpuXidError` 등). 이름을 고칠 수
  있는 rule은 고치고, 소스가 없는 rule과 역할이 겹치는 rule은 지웠다(78 → 66).
  `ContainerVolumeUsage`도 나중에 지웠다(→ 65). cAdvisor는 컨테이너별 rootfs 사용량을 읽지 못하고
  (Docker root가 `/var/lib/docker` 밖에 있고 containerd snapshotter를 쓴다), 로그 오류만 남겼다.
  이제 `disk` metric을 끄고, 호스트 디스크는 node-exporter의 `HostSystemDiskLow`가 맡는다.
  퇴역한 Spec Task가 R2 무료 한도 경고 `HyhomeOffsiteRepoNearFreeTier`를 더했다(→ 66).
- on-demand 서비스는 `up == 0`으로 알리지 않는다. 서비스가 떠 있을 때만 생기는 metric(`redis_up`,
  `pg_up`, `opensearch_cluster_status` 등)으로 판단한다.
- 이후 rule이 추가되어 2026-11-06 기준 tracked alert rule은 84개다. 현재 개수와 목록은 rule 파일이 소유한다.
- 모든 rule의 `runbook_url`은 해당 서비스의 runbook 파일을 가리킨다. 계약 테스트가 파일 존재를
  확인한다.

###### Storage (TSDB)
<!-- core-payload-level:5 -->

- Prometheus data는 `prometheus-data` volume에 저장된다.
- Compose에는 명시적 `--storage.tsdb.retention.*` flag가 없어 upstream 기본 보존 기간이 적용된다.
- Recording rule로 비용이 큰 PromQL expression을 미리 계산한다.

###### Integration Patterns
<!-- core-payload-level:4 -->

연동 패턴은 아래 항목으로 나눈다.

###### Grafana DataSource
<!-- core-payload-level:5 -->

Prometheus는 Grafana dashboard의 primary metrics datasource다.

###### Alertmanager Integration
<!-- core-payload-level:5 -->

Prometheus는 설정된 `evaluation_interval`로 rule을 평가하고, active alert를
deduplication과 notification routing을 위해 Alertmanager로 전달한다.

###### HTTP API for hy-home.k8s
<!-- core-payload-level:5 -->

hy-home.k8s cluster처럼 SSO를 통과할 수 없는 machine client는 Traefik을 통해
`https://prometheus.${DEFAULT_URL}/api/v1/`에서 Prometheus HTTP API를 사용한다.
Alloy는 `/api/v1/write`로 remote write하고, Kiali는 `/api/v1/query*`로 query한다.
`prometheus-api` router는 Basic `Authorization` header를 가진 `/api/v1/` request만
허용하고, `prometheus-api-auth`는 `gen-secrets.sh`가 `PROMETHEUS_API_USERNAME`
(`OBS-012`)과 `secrets/observability/prometheus/prometheus_api_password.txt`(`OBS-013`)에서
유도한 `INFRA-007`에 대해 Basic Auth를 확인한다. Client는 해당 username과 password,
Traefik bind address로 resolve된 Prometheus host name, gateway certificate에 대한
신뢰가 필요하다. Cluster series에는 `cluster` 같은 구분되는 external label을 부여한다.
UI는 SSO 뒤에 있고, UI 자체의 `/api/v1/` 호출도 SSO cookie를 가지고 Basic header
없이 동작하므로 로그인된 browser에는 두 번째 로그인을 요구하지 않는다. Prometheus
host port는 publish되지 않는다. hy-home.k8s는 External Secrets를 통해 OpenBao
`secret/platform/prometheus-api`에서 credential을 읽으므로, password rotation은
해당 entry도 갱신해야 한다. [integration runbook](../../03.runbooks/10.platform-and-backup/0096-k8s-integration.md#rotating-the-prometheus-api-credential)이
세 곳을 모두 다룬다.

###### Keycloak Observation
<!-- core-payload-level:5 -->

Prometheus는 현재 config에서 `domain: "auth"` label로
`keycloak-management:${KEYCLOAK_MANAGEMENT_PORT:-9000}`(`keycloak_management_net`)을 scrape한다. 이 관리 listener는
Keycloak application listener와 다르며, 기본값이 `9000`이라는 선언은 현재 scrape
성공이나 Keycloak 전체 준비 상태를 뜻하지 않는다.

###### Source-backed operating contract
<!-- core-payload-level:4 -->

- **목적/분류/출처**: `prometheus`는 `HOME` metrics/rules service이며, mapping된 `node-exporter`도 `HOME`이다. `obs`/`obs-core`/`dev`와 더 좁은 alerting/batch profile이 이를 선택한다. [Compose](../../../../infra/06-observability/docker-compose.yml), scrape config, rule file이 authoritative하다.
- **Flow/state**: Prometheus는 exporter/service를 scrape하고, rule을 평가하고, Alertmanager로 alert를 보내며, explicit하게 설정된 remote-write를 받아들이고, `prometheus-data:/prometheus`에 local TSDB block/WAL을 저장한다. External long-term metrics store는 선언되어 있지 않다.
- **Secrets/dependencies/security**: Qdrant read-only key `qdrant_read_only_api_key`(AI-009), staged `openbao_token`, `grafana_metrics_password`, `searxng_metrics_password`가 scrape secret이다. Tracked token/policy contract는 실행 중인 target이 이를 loading했음을 증명하지 않는다. Exporter, Alertmanager, gateway auth, root CA, storage, `obs_net`이 dependency이며, secret이 포함된 rendered config는 절대 노출하지 않는다.
- **Resources/normal use**: source의 retention/resource flag는 headroom이 아니라 configuration이다. Root에서 render하고, `promtool` config/rules check을 실행하고, readiness, target, rule health, bounded query를 변경 전에 확인한다.
- **Lifecycle**: `--web.enable-lifecycle`과 remote-write receiver는 활성화되어 있지만 `--web.enable-admin-api`는 아니다. 따라서 online snapshot endpoint를 처방하지 않는다. 승인된 stopped consistent copy/storage snapshot을 사용하거나 admin-API design을 별도로 승인하고 검증한다. TSDB 호환성을 검토하며 upgrade하고 WAL replay, query, rule, alert, remote-write를 검증한다.
- **Upstream/license**: 공식 [Prometheus storage and backup](https://prometheus.io/docs/prometheus/latest/storage/) 가이드를 따른다. Prometheus는 Apache-2.0 라이선스다.

###### Exceptions
<!-- core-payload-level:4 -->

예외와 제한 사항은 아래 항목에 정리한다.

###### Host and GPU exporter boundary
<!-- core-payload-level:4 -->

`node-exporter`는 `obs`/`obs-host`/`dev`로 선택하는 HOME host 관측기다. Host PID와 읽기 전용 root/proc/sys/textfile mount는 민감한 host 정보를 노출하므로, Compose에 정의된 읽기 전용 권한과 제한된 collector를 바꾸기 전에 검토한다. Network collector가 host를 보도록 host network namespace에서 실행하며, `obs_net` gateway 주소 `10.250.5.1:9100`에만 listen한다. Prometheus와 Alloy는 `extra_hosts`로 이 주소를 `node-exporter` 이름에 연결하므로 scrape target과 `instance` label은 그대로다. Backup textfile 경로는 `create_host_path: false`여서 소유자가 미리 준비해야 한다. 자세한 전제와 복구는 [RUN-0045](../../03.runbooks/07.observability/0045-prometheus.md), 통제는 [POL-0045](../../02.policies/07.observability/0045-prometheus.md#host-and-gpu-exporter-boundary)를 따른다.

`dcgm-exporter`는 POL-0078에 따라 HOME에 포함되는 `obs-gpu` 전용 서비스다. 선언된 GPU를 예약하고 Compose healthcheck는 `/metrics` HTTP 200만 확인한다. GPU, DCGM metric, scrape 상태를 구분해서 본다. GPU 유지보수는 [RUN-0055](../../03.runbooks/09.ai-and-search/0055-gpu-recovery.md)가 맡는다.

`PROMETHEUS_CONFIG_FILE`이 마운트 파일을 선택하며 Compose 기본값은 `prometheus.dev.yml`이다. 두 tracked config의 job은 현재 동일하다. Retention flag가 없어 선언 버전의 15d 기본값이 적용되며 무기한 보존을 약속하지 않는다. Admin snapshot API는 비활성 상태다. 일관된 정지 TSDB 백업은 [RUN-0045](../../03.runbooks/07.observability/0045-prometheus.md)와 백업 소유자 절차를 따른다.

##### Expected Results

확인 항목과 기대 결과는 아래와 같다.

###### Common Checks
<!-- core-payload-level:4 -->

- `rg -n 'service: template-stateful-high|image: prom/prometheus:|container_name: prometheus|--web.enable-lifecycle|prometheus-data|prometheus.middlewares' infra/06-observability/docker-compose.yml`
- `rg -n '^  - job_name:' infra/06-observability/prometheus/config/prometheus.dev.yml infra/06-observability/prometheus/config/prometheus.yml`
- `rg --files infra/06-observability/prometheus/config/alert_rules`
- `docker exec prometheus promtool check config /etc/prometheus/prometheus.yml`
- `docker exec prometheus /bin/sh -c 'promtool check rules /etc/prometheus/alert_rules/*.yml'`

Rule glob은 container 안의 shell이 확장해야 한다. Config 검사는 참조된 credential file도 읽으므로 staged `openbao_token`이 준비되지 않으면 멈출 수 있다. 이때 rule 문법 증거는 container 안의 rule 검사로 따로 얻는다.

#### Troubleshooting

##### Symptoms

- Prometheus restart 명령에서 profile과 compose file을 생략하면 다른 project context에서 실행될 수 있다. 운영 절차는 runbook의 profile 포함 명령을 따른다.
- High-cardinality label을 추가하면 TSDB memory와 query cost가 커진다. label 추가는 policy의 cardinality review 대상이다.
- Rule file 변경 후 `promtool`을 실행하지 않으면 reload 시점에 rule evaluation failure로 이어질 수 있다.
- 복구 절차, WAL/TSDB 조치, rollback 판단을 guide에 직접 넣지 않는다. 해당 내용은 runbook에서 evidence와 escalation 기준으로 처리한다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

반복 실행 절차, 장애 대응, rollback 또는 escalation 기준은 [recovery runbook](../../03.runbooks/07.observability/0045-prometheus.md)을 따른다.

- [Operations index](../../README.md)
- [Operations policy](../../02.policies/07.observability/0045-prometheus.md)
- [Recovery runbook](../../03.runbooks/07.observability/0045-prometheus.md)

##### Next Action

증상이 계속되거나 점검 결과가 기대와 다르면 [RUN-0045](../../03.runbooks/07.observability/0045-prometheus.md)의 진단, 재시작, rollback, escalation 기준을 따른다. 이 가이드는 복구, WAL/TSDB 조치, rollback 판단을 직접 다루지 않는다.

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
