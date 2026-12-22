---
title: "Prometheus Operations Policy"
version: "2.1.1"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "POL-0045"
parent_ids:
- "REQ-0007"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Prometheus Operations Policy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the policy payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose and Scope

##### Objective

이 정책은 scrape target registration, alerting rule management, TSDB
persistence, lifecycle reload, secret file reference, protected access에
대한 Prometheus control을 정의한다. 순서가 있는 recovery나 reload
procedure는 해당 runbook에 있다.

###### Authority
<!-- core-payload-level:4 -->

- Declared parent: [Observability optimization hardening policy](0044-observability-optimization-hardening.md)

- [Runtime image declarations](../../../../infra/06-observability/docker-compose.yml)

##### Applies To

이 정책은 현재 `infra/06-observability/prometheus` compose, config,
alert-rule surface에 적용된다.

- **Systems**: compose service `prometheus`, container `prometheus`, image [Compose image declaration](../../../../infra/06-observability/docker-compose.yml), config `infra/06-observability/prometheus/config/prometheus.dev.yml`(Compose 기본 `PROMETHEUS_CONFIG_FILE`)와 같은 내용의 `prometheus.yml`, rules directory `infra/06-observability/prometheus/config/alert_rules`, volume `prometheus-data`
- **Environments**: 로컬·개발·홈랩 운영

###### Exclusions
<!-- core-payload-level:4 -->

없음: 이 정책 본문에는 명시된 제외 대상이 없다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0045-R1 | 항상 | 필수: `template-stateful-high`, 고정 image, tmpfs `/tmp`와 `/etc/prometheus:size=10M,uid=65534,gid=65534,mode=0755`, read-only config/rules mount, DEV target을 렌더링하는 `start.sh` entrypoint, persistent `prometheus-data` volume 유지 | none | none |
| POL-0045-R2 | 항상 | 필수: runtime command의 `--config.file=/etc/prometheus/prometheus.yml`/`--storage.tsdb.path=/prometheus`/`--web.enable-lifecycle`/`--web.enable-remote-write-receiver` 유지 | none | none |
| POL-0045-R3 | `PROMETHEUS_DEV_DATA_EXPECTED` 설정 시 | 필수: 값은 `on` 또는 `off` | 시작 시 값 검증: 다른 값이면 Prometheus가 시작하지 않음 | none |
| POL-0045-R4 | 항상 | 필수: datastore job은 `db_scope`/`db_engine`/`expected_state` label 유지 | none | none |
| POL-0045-R5 | 항상 | 필수: global cadence는 `scrape_interval: 30s`/`evaluation_interval: 30s` 기준 | none | none |
| POL-0045-R6 | 항상 | 필수: service-specific interval(Prometheus `15s`/cAdvisor `1m` 등)은 의도하고 검토한 값으로 유지 | none | none |
| POL-0045-R7 | 항상 | 필수: scrape job은 `prometheus.yml`과 `prometheus.dev.yml`에서 같은 내용으로 관리 | none | none |
| POL-0045-R8 | 항상 | 금지: 소스 하나를 두 job이 수집 | none | none |
| POL-0045-R9 | 항상 | 필수: 모든 target에 `cluster="hy-home"`/`namespace="hy-home"` 라벨 부여 | none | none |
| POL-0045-R10 | 항상 | 필수: alert/recording rule은 `/etc/prometheus/alert_rules/alert_rules.local.*.yml`/`alert_rules.keycloak.yml`/`alert_rules.openbao.yml`/`recording_rules*.yml`에서 로드 | none | none |
| POL-0045-R11 | alert rule 작성 시 | 필수: `expr`/해당 시 `for`/`labels.severity`/실행 가능한 `annotations`/서비스 runbook 파일을 가리키는 `annotations.runbook_url` 포함 | none | none |
| POL-0045-R12 | alert rule 작성 시 | 필수: `expr`은 소스가 실행 중일 때 방출하는 metric만 사용 | none | none |
| POL-0045-R13 | on-demand job | 금지: `up == 0`으로 알림 | none | none |
| POL-0045-R14 | 항상 | 필수: `openbao_token`/`qdrant_read_only_api_key`/`grafana_metrics_password`/`searxng_metrics_password`는 Docker Secret file reference로만 사용 | none | none |
| POL-0045-R15 | 항상 | 금지: scrape secret 값을 문서/로그/task evidence에 기록 | 수동 | none |
| POL-0045-R16 | 항상 | 금지: Prometheus가 full `qdrant_api_key` 보유 | none | none |
| POL-0045-R17 | 별도 승인된 migration closeout/revocation/file disposition 전 | 금지: 기존 private value를 문서 정리를 이유로 삭제하거나 폐기 | 수동 | none |
| POL-0045-R18 | `SEC-002` / `openbao_token` | 필수: 수동 least-privilege OpenBao `prometheus`-policy credential contract로 취급 | none | none |
| POL-0045-R19 | 항상 | 금지: source declaration을 token 발급/container 로드/UP scrape target의 증거로 사용 | none | none |
| POL-0045-R20 | 항상 | 필수: Prometheus route는 `gateway-standard-chain@file,sso-errors@file,sso-auth@file` 유지 | none | none |
| POL-0045-R21 | `prometheus-api` route | 필수: Prometheus host에서 Basic `Authorization` header를 가진 `/api/v1/` 요청만 `prometheus-api-auth@file` 뒤에서 허용 | none | none |
| POL-0045-R22 | `prometheus-api` route | 필수: UI와 그 외 모든 경로(UI 자체의 `/api/v1/` 호출 포함)는 SSO 뒤에 유지하고 admin API는 비활성 유지 | none | none |
| POL-0045-R23 | `prometheus-api` route | 필수: `OBS-013`/`INFRA-007`/OpenBao `secret/platform/prometheus-api`를 함께 회전 | none | none |
| POL-0045-R24 | TSDB retention 변경 시 | 필수: retention policy/volume impact review/plan/task evidence와 함께 진행 | 수동 | plan/task evidence |
| POL-0045-R25 | target이 도달 가능한 안정적 metrics endpoint를 노출하고 일치하는 alerting 또는 no-alert rationale이 있을 때 | 허용: 새 scrape target 추가 | none | none |
| POL-0045-R26 | dashboard/rule impact review 후 | 허용: expensive PromQL을 recording rule로 이동 | none | none |
| POL-0045-R27 | config/rule validation 후 | 허용: lifecycle reload 사용 | none | none |
| POL-0045-R28 | 항상 | 금지: architectural 승인과 capacity evidence 없이 `10s` 미만 scrape interval 사용 | 수동 | none |
| POL-0045-R29 | 항상 | 금지: cardinality review 없이 high-cardinality label 추가 | 수동 | none |
| POL-0045-R30 | 항상 | 금지: git-managed `prometheus.yml`/`alert_rules`를 우회하는 UI/API 전용 변경 | none | none |
| POL-0045-R31 | 항상 | 금지: 문서/evidence에 secret 값/bearer token/rendered secret content 기록 | 수동 | none |
| POL-0045-R32 | `prometheus-api` route 존재 시 | 금지: `prometheus-api` rule을 Basic-authenticated `/api/v1/` 요청 이상으로 확장 | none | none |
| POL-0045-R33 | `prometheus-api` route 존재 시 | 금지: `--web.enable-admin-api` 활성화 | none | none |
| POL-0045-R34 | `prometheus-api` route 존재 시 | 금지: 인증되지 않은 Prometheus host port 게시 | none | none |
| POL-0045-R35 | 항상 | 금지: compose/config와 retention policy가 뒷받침하지 않는 retention 동작 선언 | none | none |
| POL-0045-R36 | 항상 | 필수: Prometheus를 HOME으로 유지하고 gateway auth/least-privilege scrape secret/검증된 rule/선언된 local TSDB boundary 유지 | none | none |
| POL-0045-R37 | 항상 | 필수: `prometheus-data`는 승인된 consistent stopped copy/snapshot으로만 백업 | 수동 | none |
| POL-0045-R38 | `--web.enable-admin-api`를 별도 검토로 활성화하지 않은 경우 | 금지: `/api/v1/admin/tsdb/snapshot` 호출 | 수동 | none |
| POL-0045-R39 | 항상 | 필수: isolated TSDB storage에서 rehearse하고 WAL replay/historical·current query/target label/rule evaluation/Alertmanager delivery/remote-write receiver client 검증 | none | none |
| POL-0045-R40 | rehearsal 시 | 금지: production remote-write/alert 사용 | none | none |
| POL-0045-R41 | resource/retention 변경 시 | 필수: 측정된 disk 증가/query·scrape pressure/rollback threshold 확보 | none | none |
| POL-0045-R42 | 제거 시 | 필수: scraper/client migration과 명시적인 TSDB-retention/deletion 승인 | 수동 | none |
| POL-0045-R43 | 항상 | 필수: node-exporter는 읽기 전용 권한/timex 비활성화/제한된 collector 유지 | none | none |
| POL-0045-R44 | 항상 | 필수: node-exporter는 host network namespace에서 실행하고 `obs_net` gateway 주소 `10.250.5.1:9100`에만 listen | none | none |
| POL-0045-R45 | `obs_net` subnet 변경 시 | 필수: node-exporter 주소를 Prometheus와 Alloy의 `extra_hosts`까지 세 곳 함께 변경 | none | none |
| POL-0045-R46 | backup textfile 경로 사용 시 | 필수: 소유자가 경로를 미리 준비(`create_host_path: false`) | none | none |
| POL-0045-R47 | 항상 | 필수: HTTP probe와 Prometheus target을 따로 확인 | none | none |
| POL-0045-R48 | 항상 | 필수: Prometheus는 `obs_net`과 자기 ingress 망 외에는 수집 대상 전용 internal metrics 망에만 연결(목록은 Compose가 소유) | none | none |
| POL-0045-R49 | 항상 | 필수: dcgm-exporter는 GPU/DCGM metric/scrape 상태를 구분 | none | none |
| POL-0045-R50 | 항상 | 금지: dcgm-exporter에 SYS_ADMIN 추가 | none | none |
| POL-0045-R51 | 항상 | 금지: image/HTTP 응답만으로 driver 호환성 추정 | none | none |
| POL-0045-R52 | 항상 | 필수: 보존 기간은 GDE-0045가 설명하는 기본값을 따름 | none | none |
| POL-0045-R53 | 항상 | 금지: 무기한 보존 약속 | none | none |
| POL-0045-R54 | 항상 | 필수: 일관된 정지 TSDB 백업은 RUN-0045와 백업 소유자 절차를 따름 | none | none |

- **Required**:
  - Prometheus service는 `template-stateful-high`, image
    [Compose image declaration](../../../../infra/06-observability/docker-compose.yml), tmpfs `/tmp`와 `/etc/prometheus:size=10M,uid=65534,gid=65534,mode=0755`,
    read-only config/rules mount, DEV target을 렌더링하는 `start.sh` entrypoint, persistent `prometheus-data` volume을
    유지한다.
  - Runtime command는 `--config.file=/etc/prometheus/prometheus.yml`,
    `--storage.tsdb.path=/prometheus`, `--web.enable-lifecycle`,
    `--web.enable-remote-write-receiver`를 유지한다.
  - `PROMETHEUS_DEV_DATA_EXPECTED`는 `on` 또는 `off`여야 한다. 다른 값이면
    Prometheus가 시작하지 않으며, 이는 오타로 DEV 경보가 꺼지는 것을 막는
    통제다. Datastore job은 `db_scope`, `db_engine`,
    `expected_state` label을 유지한다.
  - Global cadence는 `scrape_interval: 30s`와 `evaluation_interval: 30s`를
    기준으로 한다. Prometheus의 `15s`, cAdvisor의 `1m`과 같은
    service-specific interval은 의도하고 검토한 값으로 유지해야 한다.
  - Scrape job은
    `infra/06-observability/prometheus/config/prometheus.yml`과
    `prometheus.dev.yml`에서 같은 내용으로 관리한다. 소스 하나를 두 job이
    수집하지 않으며, 모든 target은 `cluster="hy-home"`,
    `namespace="hy-home"` 라벨을 가진다.
  - Alert와 recording rule은
    `/etc/prometheus/alert_rules/alert_rules.local.*.yml`,
    `/etc/prometheus/alert_rules/alert_rules.keycloak.yml`,
    `/etc/prometheus/alert_rules/alert_rules.openbao.yml`,
    `/etc/prometheus/alert_rules/recording_rules*.yml`에서 로드된다.
  - Alert rule은 `expr`, 해당되는 경우 `for`, `labels.severity`, 실행
    가능한 `annotations`, 해당 서비스 runbook 파일을 가리키는
    `annotations.runbook_url`을 포함해야 한다. `expr`은 소스가 실행 중일
    때 방출하는 metric만 쓰며, on-demand job은 `up == 0`으로 알리지 않는다.
  - `openbao_token`,
    `qdrant_read_only_api_key`(AI-009, Qdrant read-only key; Prometheus는
    full `qdrant_api_key`를 절대 보유하지 않는다)는 Docker Secret file
    reference일 뿐이다; 그 값이 문서, 로그, task evidence에 나타나서는
    안 된다.
    Active Compose는 scrape secret 네 개(`openbao_token`, `qdrant_read_only_api_key`, `grafana_metrics_password`, `searxng_metrics_password`)를 선언하고 mount한다. 선언은
    실제 credential 발급/target readiness를 증명하지 않는다. 별도 승인된
    migration closeout, revocation, file disposition 전까지 기존 private value를
    그대로 유지하며 문서 정리를 이유로 삭제하거나 폐기하지 않는다.
  - `SEC-002` / `openbao_token`은 수동 least-privilege OpenBao
    `prometheus`-policy credential contract다. Source declaration은
    token이 발급되었거나, 실행 중인 container가 로드했거나, UP scrape
    target을 만들었음을 증명하지 않는다.
  - Prometheus route는
    `gateway-standard-chain@file,sso-errors@file,sso-auth@file`을
    유지해야 한다.
  - `prometheus-api` route는 Prometheus host에서 Basic `Authorization`
    header를 가진 `/api/v1/` 요청만 `prometheus-api-auth@file`(Basic
    Auth from `INFRA-007`, `OBS-012`/`OBS-013`에서 파생) 뒤에서 허용한다.
    이 route는 hy-home.k8s cluster의 remote write와 Kiali query처럼
    SSO를 통과할 수 없는 machine client를 위한 것이다. UI와 그 외 모든
    경로(UI 자체의 `/api/v1/` 호출 포함)는 SSO 뒤에 유지되며
    admin API는 비활성 상태를 유지한다.
    `OBS-013`, `INFRA-007`, OpenBao `secret/platform/prometheus-api`는
    함께 회전한다; OpenBao entry가 stale하면 cluster의 remote write가
    `401`을 받는다.
  - TSDB retention 변경은 [retention policy](0048-telemetry-retention.md), volume impact review,
    plan/task evidence와 함께 진행해야 한다. 현재 compose command는
    명시적인 `--storage.tsdb.retention.*` flag를 선언하지 않는다.
- **Allowed**:
  - target이 Prometheus network에서 도달 가능한 안정적인 metrics
    endpoint를 노출하고 일치하는 alerting이나 문서화된 no-alert
    rationale이 있다면 새 scrape target을 추가할 수 있다.
  - dashboard와 rule impact review 후 expensive PromQL을 recording
    rule로 옮길 수 있다.
  - config/rule validation 후 lifecycle reload를 사용할 수 있다;
    operational reload 단계는 runbook에 있다.
- **Disallowed**:
  - architectural 승인과 capacity evidence 없이 `10s` 미만의 scrape
    interval
  - cardinality review 없는 high-cardinality label 추가
  - git-managed `prometheus.yml`이나 `alert_rules`를 우회하는 UI/API
    전용 변경
  - 문서나 evidence에 secret 값, bearer token, rendered secret
    content를 기록하는 행위
  - `prometheus-api` rule을 Basic-authenticated `/api/v1/` 요청 이상으로
    확장하거나, 이 route가 존재하는 동안
    `--web.enable-admin-api`를 활성화하거나, 인증되지 않은 Prometheus
    host port를 게시하는 행위
  - compose/config와 retention policy가 뒷받침하지 않는 retention
    동작을 선언하는 행위

###### Lifecycle and data controls
<!-- core-payload-level:4 -->

- Prometheus는 `HOME`으로 유지한다; gateway auth, least-privilege scrape secret, 검증된 rule, 선언된 local TSDB boundary를 유지한다.
- `prometheus-data`는 현재 source 아래에서 승인된 consistent stopped copy/snapshot으로만 백업한다. 별도 검토를 거쳐 `--web.enable-admin-api`를 활성화하지 않는 한 `/api/v1/admin/tsdb/snapshot`을 호출하지 않는다.
- isolated TSDB storage에서 rehearse하며 production remote-write/alert는 사용하지 않는다. WAL replay, historical/current query, target label, rule evaluation, Alertmanager delivery, remote-write receiver client를 검증한다.
- Resource/retention 변경에는 측정된 disk 증가, query/scrape pressure, rollback threshold가 필요하다. Removal에는 scraper/client migration과 명시적인 TSDB-retention/deletion 승인이 필요하다.

###### Host and GPU exporter boundary
<!-- core-payload-level:4 -->

`node-exporter`는 `obs`/`obs-host`/`dev`로 선택하는 HOME host 관측기다.

- Host PID와 읽기 전용 root/proc/sys/textfile은 민감한 host 정보를 노출한다. 읽기 전용 권한, timex 비활성화, 제한된 collector를 유지한다.
- Host network namespace에서 실행하며 `obs_net` gateway 주소 `10.250.5.1:9100`에만 listen한다. Prometheus와 Alloy의 `extra_hosts`는 같은 주소를 `node-exporter` 이름에 연결하며, `obs_net` subnet을 바꾸면 세 곳을 함께 바꾼다.
- Backup textfile 경로는 `create_host_path: false`여서 소유자가 미리 준비한다. HTTP probe와 Prometheus target은 따로 확인한다.
- Prometheus는 `obs_net`과 자기 ingress 망 외에는 수집 대상 전용 internal metrics 망에만 연결한다(목록은 Compose가 소유).

`dcgm-exporter`는 POL-0078에 따라 HOME에 포함되는 `obs-gpu` 전용 서비스이고 선언 GPU를 예약하며 Compose healthcheck는 `/metrics` HTTP 200만 확인한다. GPU, DCGM metric, scrape 상태를 구분하며 SYS_ADMIN을 추가하거나 image/HTTP 응답만으로 driver 호환성을 추정하지 않는다. 두 exporter 모두 애플리케이션 상태나 Docker Secret이 없으며 복구 자산은 image/config와 metric 기준이다. GPU 유지보수는 [RUN-0055](../../03.runbooks/09.ai-and-search/0055-gpu-recovery.md)가 맡는다.

보존 기간은 [GDE-0045](../../01.guides/07.observability/0045-prometheus.md#host-and-gpu-exporter-boundary)가 설명하는 기본값을 따르며 무기한 보존을 약속하지 않는다. 일관된 정지 TSDB 백업은 [RUN-0045](../../03.runbooks/07.observability/0045-prometheus.md)와 백업 소유자 절차를 따른다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

- Scrape interval, retention, secret reference, route, rule-loading
  예외는 사용자 승인과 관련 plan/task evidence가 있을 때만 허용한다.
- 긴급 reload나 target suppression은 rollback evidence와 함께 Prometheus
  runbook을 통해 기록해야 한다.

###### SEC01 image acceptance — 2026-10-15
<!-- core-payload-level:4 -->

owner는 P17 전환 전에 퇴역한 SEC01 Task("Traefik and Prometheus upstream candidates")에서 Compose가 고정한
Prometheus image(index `efd719c9`)의 잔여 위험을 받아들였다. 적용 가능한 것은 서비스 거부뿐이다.
GO-2026-6608과 GO-2026-6609는 Traefik 인증 뒤에, 그리고 Docker network 안에서는 인증 없이 닿는다.
만료는 이 결함들을 고친 Go와 x/net으로 빌드된 upstream 릴리스가 나온 뒤 7일, 또는 2026-11-15 중 이른
날이다. WAN 노출이나 공개 exploit이 생기면 수용을 앞당겨 철회한다. publisher 서명 확인은 아직
하지 않았으며 수용 범위가 아니라 열린 증거다. 다른 image로 고정을 바꾸면 이 수용은 이어지지 않는다.

**Superseded — 2026-10-30.** 위 수용은 고친 Go와 x/net으로 빌드된 upstream 릴리스가 나온
뒤 7일이 지난 2026-10-28에 만료되었다. owner는 2026-10-30에 Compose 고정을 그 릴리스(index
`fa330227`)로 바꾸기로 결정했으므로 이 수용은 채택한 고정 image로 대체된다. 정확한 tag와
빌드 정보는 Compose 고정과 `infra/09-platform-ops/security-updates/` 장부가 소유한다. 위 기록은 이력으로 보존하며 새 image에는 이어지지 않는다. 새 image의 pull,
offline scan, 독립 applicability 검토, `promtool` 검사, HOME 재생성과 rollback은 아직 `NOT_RUN`이고
남은 owner 단계는 POL-0086에 따라 그 작업을 맡은 현재 Task가 기록한다.

###### Approval and Review
<!-- core-payload-level:4 -->

- Prometheus image, runtime flags, scrape jobs, alert rules, recording rules,
  secret references, route, retention, mounted paths가 변경될 때 검토한다.
- 정기 검토는 quarterly cadence로 수행한다.

#### Enforcement

##### Mechanisms

- Compose service boundary:
  `rg -n 'service: template-stateful-high|image: prom/prometheus:|--web.enable-lifecycle|--web.enable-remote-write-receiver|prometheus-data|openbao_token|prometheus.middlewares' infra/06-observability/docker-compose.yml`
- Prometheus config:
  `rg -n 'scrape_interval: 30s|evaluation_interval: 30s|rule_files:|alert_rules.local|recording_rules|bearer_token_file: /run/secrets/openbao_token' infra/06-observability/prometheus/config/prometheus.yml`
- Repository contracts:
  원격 PR public `changed` 검사 ([quality policy](../../../00.workspace/04.quality/0004-validation-routing.md#canonical-delivery-phase-matrix))

##### Limits

정책 본문이 이름 붙인 검사로 강제하는 규칙은 일부이며 아래 항목은 기계적으로 강제되지 않는다.

- 서비스/command 경계: `POL-0045-R1`, `POL-0045-R2`는 이름 붙은 검사가 지정되지 않았다.
- scrape/rule 설정: `POL-0045-R4`, `POL-0045-R5`, `POL-0045-R6`, `POL-0045-R7`, `POL-0045-R8`, `POL-0045-R9`, `POL-0045-R10`, `POL-0045-R11`, `POL-0045-R12`, `POL-0045-R13`는 이름 붙은 검사가 지정되지 않았다.
- secret: `POL-0045-R14`, `POL-0045-R16`, `POL-0045-R18`, `POL-0045-R19`는 이름 붙은 검사가 지정되지 않았다.
- secret: `POL-0045-R15`, `POL-0045-R17`, `POL-0045-R31`는 승인/검토 등 수동 절차에 의존한다.
- Mechanisms의 `rg` 패턴은 `template-stateful-high`, `prometheus-data`, secret 이름, `scrape_interval: 30s`, `rule_files` 같은 값이 있는지만 찾으며, 위 규칙의 준수를 강제하지 않는다.
- route/API 접근: `POL-0045-R20`, `POL-0045-R21`, `POL-0045-R22`, `POL-0045-R23`, `POL-0045-R32`, `POL-0045-R33`, `POL-0045-R34`는 이름 붙은 검사가 지정되지 않았다.
- retention: `POL-0045-R24`는 승인/검토 등 수동 절차에 의존한다.
- 변경 절차: `POL-0045-R25`, `POL-0045-R26`, `POL-0045-R27`는 이름 붙은 검사가 지정되지 않았다.
- 금지 행위: `POL-0045-R28`, `POL-0045-R29`는 승인/검토 등 수동 절차에 의존한다.
- 금지 행위: `POL-0045-R30`는 이름 붙은 검사가 지정되지 않았다.
- retention: `POL-0045-R35`, `POL-0045-R52`, `POL-0045-R53`는 이름 붙은 검사가 지정되지 않았다.
- 수명주기/데이터: `POL-0045-R36`, `POL-0045-R39`, `POL-0045-R40`, `POL-0045-R41`, `POL-0045-R54`는 이름 붙은 검사가 지정되지 않았다.
- 수명주기/데이터: `POL-0045-R37`, `POL-0045-R38`, `POL-0045-R42`는 승인/검토 등 수동 절차에 의존한다.
- exporter 경계: `POL-0045-R43`, `POL-0045-R44`, `POL-0045-R45`, `POL-0045-R46`, `POL-0045-R47`, `POL-0045-R48`, `POL-0045-R49`, `POL-0045-R50`, `POL-0045-R51`는 이름 붙은 검사가 지정되지 않았다.
- 새 image의 pull, offline scan, 독립 applicability 검토, `promtool` 검사, HOME 재생성과 rollback은 `NOT_RUN`이며 남은 owner 단계는 POL-0086에 따라 현재 Task가 기록하고, 이전 image 수용(SEC01)은 대체되었으며 publisher 서명 확인은 열린 증거다.
- dcgm-exporter의 Compose healthcheck는 `/metrics` HTTP 200만 확인한다.

#### Ownership

##### Owner

책임 소유자는 **@buenhyden**이다. 예외·통제 변경에는 기존 범위별 승인 기록이 필요하며 문서 수정은 승인 근거가 아니다. 통제 실패나 복구 증거 누락은 수용을 중단하고 정제된 증거로 에스컬레이션한다.

##### Review Triggers

- Subject peers: [Guide](../../01.guides/07.observability/0045-prometheus.md) (`GDE-0045`), [Runbook](../../03.runbooks/07.observability/0045-prometheus.md) (`RUN-0045`)

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/07.observability/0045-prometheus.md)
- [Recovery runbook](../../03.runbooks/07.observability/0045-prometheus.md)
- [Retention policy](0048-telemetry-retention.md)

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
