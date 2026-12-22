---
title: "Prometheus"
version: "2.3.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2026-01-12"
---

# Prometheus

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

독자는 아래 역할 본문에서 이 문서가 제공하는 정보와 판단을 확인합니다.

### 책임과 적용 범위

적용 대상과 유지 책임은 frontmatter와 역할 본문의 범위 선언이 소유합니다.

## 내용 계약

### 입력과 전제

실제 입력과 전제는 아래 역할 본문의 해당 항목을 따릅니다.

### 본문과 규칙

#### Service

##### Purpose

###### Overview
<!-- core-payload-level:4 -->

`infra/06-observability/prometheus`는 `hy-home.docker` 플랫폼의 핵심 메트릭 엔진인 Prometheus의 구현 위치입니다. `config/prometheus.yml`에 정의된 대상을 스크레이프하고 시계열 데이터를 `prometheus-data` 볼륨에 저장하며 알림 규칙을 평가합니다. 레이블 카디널리티는 운영 정책을 통해 통제되어야 합니다.

###### Audience
<!-- core-payload-level:4 -->

이 README의 주요 독자:

- Developers
- Operators
- Documentation Writers

###### Scope
<!-- core-payload-level:4 -->

- **Role**: 메트릭 수집 및 알림 엔진.
- **Layer**: `06-observability` (텔레메트리 저장소).
- **Interface**: Traefik을 경유하는 `https://prometheus.${DEFAULT_URL}`.

###### Structure
<!-- core-payload-level:4 -->

```text
infra/06-observability/prometheus/
├── config/   # 하위 구성 영역
├── scripts/  # start.sh: DEV 저장소 대상 렌더링 후 Prometheus 실행
└── README.md # This file
```

###### System Components
<!-- core-payload-level:4 -->

- **Scrape Configs**: `config/prometheus.yml`에 정의됨(정확한 잡 수는 해당 파일을 기준으로 확인).
- **Alerting Rules**: `config/alert_rules/`에 도메인별로 모듈화됨.
- **Datastore Scopes**: PostgreSQL·Valkey job은 `db_scope`(`mng`|`dev`), `db_engine`(`postgresql`|`valkey`),
  `expected_state` 레이블을 붙입니다. 지표 이름(`pg_*`, `redis_*`)은 바꾸지 않습니다.
  DEV 대상은 `scripts/start.sh`가 시작할 때 `PROMETHEUS_DEV_DATA_EXPECTED`(`on`|`off`) 값으로
  `/etc/prometheus/targets/`에 렌더링하며, 그 밖의 값이면 Prometheus가 시작하지 않습니다.
  같은 시작 스크립트는 `OPENBAO_PORT`와 `KEYCLOAK_MANAGEMENT_PORT`를 십진수
  `1..65535`로 검증한 뒤 OpenBao와 Keycloak file-SD 대상을 원자적으로 교체합니다.
  잘못된 포트는 기존 대상 파일을 보존한 채 시작을 거부합니다.
  DEV를 일부러 내릴 때는 `.env`의 이 값을 `off`로 바꾸고 Prometheus를 재생성합니다. 그동안 DEV
  대상은 계속 수집되지만 장애 경보는 울리지 않고, `off`인데 1시간 넘게 응답하면 선언을 고치라는
  경고가 납니다.
- **Storage**: 영속 TSDB 볼륨. 명시적 보존 플래그는 Compose에 선언되어 있지 않습니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `https://prometheus.${DEFAULT_URL}` | `prometheus` | 이 README는 소비자를 기록하지 않는다. | Traefik을 경유하는 Prometheus 인터페이스이며 호스트 게시 포트는 없다. | 이 README는 실패 처리를 기록하지 않는다. |
| 스크레이프 대상(`config/prometheus.yml`) | `obs_net` 또는 전용 metrics 망에서 접근 가능한 대상 서비스 | `prometheus` | `scrape_configs`에 정의되며 전역 간격은 `30s`이다. | 스크레이프 오류 시 설정을 검증하고 대상 엔드포인트가 Prometheus 컨테이너에서 접근 가능한지 확인한다. |
| file-SD 대상(`/etc/prometheus/targets/`) | `scripts/start.sh` | `prometheus` | `PROMETHEUS_DEV_DATA_EXPECTED`(`on`/`off`)로 DEV 대상을 렌더링하고 OpenBao·Keycloak 대상을 원자적으로 교체한다. | 그 밖의 값이나 잘못된 포트면 기존 대상 파일을 보존한 채 시작을 거부한다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

호스트로 게시하는 포트 선언이 없다. 연결 네트워크는 `blog_ingestion_metrics_net`, `firecrawl_metrics_net`, `kafbat_ui_metrics_net`, `keycloak_management_net`, `mailpit_metrics_net`, `n8n_worker_metrics_net`, `oauth2_proxy_metrics_net`, `obs_net`, `prometheus_ingress_net`, `seaweedfs_metrics_net`, `seaweedfs_s3_metrics_net`, `traefik_metrics_net`이다. (출처: `infra/06-observability/docker-compose.yml`의 `prometheus` 서비스)

###### Security Boundary
<!-- core-payload-level:4 -->

Compose가 참조하는 secret은 `grafana_metrics_password`, `openbao_token`, `qdrant_read_only_api_key`, `searxng_metrics_password`이며 값은 저장소에 두지 않는다. 호스트로 게시하는 포트 선언은 없다. (출처: `infra/06-observability/docker-compose.yml`의 `prometheus` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

런타임 이미지 고정 값은 [Compose](../docker-compose.yml)에 선언되어 있습니다. [버전 레지스트리](../../tech-stack.versions.json)는 정제된 프로젝션입니다.

| Component | Technology | Runtime source |
| :--- | :--- | :--- |
| Metrics DB | Prometheus | Compose에 선언됨 |
| Configuration | YAML 기반 | 정적 구성 및 파일 기반 서비스 디스커버리 |
| Tooling | promtool | 설정/규칙 검증 |

##### Selected Start

###### Management Guide
<!-- core-payload-level:4 -->

###### 1. Operations & Configuration
<!-- core-payload-level:5 -->

- **Scrape Targets**: `prometheus.yml`의 `scrape_configs`를 업데이트합니다.
- **Alerting Rules**: `config/alert_rules/`의 YAML 파일을 추가/수정합니다. `alert_rules.local.wiki.yml`은 서버 B Ollama 장애(10분 지속 시 warning)와 Wiki 임베딩 모델 누락, 그리고 Wiki 앱이 지표를 보낸 뒤에만 동작하는 작업·색인·조회 경보를 담습니다. 시험 사례는 `tests/validation/fixtures/wiki-alerts.test.yml`입니다.
- **Validation**:

  ```bash
  docker exec prometheus promtool check config /etc/prometheus/prometheus.yml
  ```

###### 2. Traceability
<!-- core-payload-level:5 -->

- **System Guide**: `docs/05.operations/01.guides/07.observability/0045-prometheus.md`
- **Operations Policy**: `docs/05.operations/02.policies/07.observability/0045-prometheus.md`
- **Runbook**: `docs/05.operations/03.runbooks/07.observability/0045-prometheus.md`

###### Usage
<!-- core-payload-level:4 -->

`scripts/operations/compose-start.py plan`은 공개 설정의 선택 및 companion을
확인하는 소비자다. 운영자가 계획을 따로 검토하고 승인·복구 조건을 확인하기 전에는
`up --plan`을 실행하지 않는다. 기대 대상의 갱신과 문제 해결은
Prometheus runbook(`docs/05.operations/03.runbooks/07.observability/0045-prometheus.md`)을 따른다.

공통 실행 및 문서 규칙은 [공통 Agent 거버넌스 agentic governance](../../../.agents/governance/agentic.md)와 [documentation protocol](../../../docs/00.workspace/03.process/0003-documentation-protocol.md)을 따른다.

1. **PromQL Optimization**: 비용이 큰 대시보드 쿼리에는 Recording Rules를 사용합니다.
2. **Rule Management**: 변경 사항을 적용하기 전에 항상 `promtool`로 검증합니다.
3. **Scrape Settings**: 전역 간격은 `30s`이며 Prometheus의 `15s`나 cAdvisor의 `1m`처럼 서비스별 재정의는 의도적으로 유지해야 합니다.
4. **Networking**: 스크레이프 대상은 `obs_net` 또는 Prometheus가 참여한 전용 `*_metrics_net`·`keycloak_management_net`에서 접근 가능해야 합니다.

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

- Compose 또는 설정 참조를 변경한 후에는 `bash scripts/validation/validate-docker-compose.sh`를 실행합니다.
- 문서를 준비 완료로 표시하기 전에 `bash scripts/hardening/check-all-hardening.sh`를 실행합니다.
- `docker exec prometheus promtool check config /etc/prometheus/prometheus.yml`로 Prometheus 설정을 검증합니다.
- `docker exec prometheus /bin/sh -c 'promtool check rules /etc/prometheus/alert_rules/*.yml'`로 알림 규칙을 검증합니다. 컨테이너 셸이 컨테이너 전용 경로를 확장한 뒤 `promtool`이 존재하는 파일을 받습니다.
- `prometheus.yml` 변경 후 Prometheus UI의 Targets 페이지에서 스크레이프 대상이 UP 상태인지 확인합니다.
- 설정이나 규칙 변경 후 `docker logs --tail=200 prometheus`로 알림 규칙이 정상적으로 로드되었는지 확인합니다.

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- [infra/README.md](../../README.md)
- `docs/05.operations/README.md`
- Prometheus usage guide (`docs/05.operations/01.guides/07.observability/0045-prometheus.md`)
- Prometheus operations policy (`docs/05.operations/02.policies/07.observability/0045-prometheus.md`)
- Prometheus recovery runbook (`docs/05.operations/03.runbooks/07.observability/0045-prometheus.md`)
- [Documentation index](../../../docs/README.md)

###### Troubleshooting
<!-- core-payload-level:4 -->

- 네트워크, 볼륨, 시크릿, 레이블 참조가 올바르게 렌더링되는지 `docker compose --profile obs config --quiet`로 먼저 확인합니다.
- 설정이나 시크릿 참조를 변경하기 전에 컨테이너 로그와 연결된 런북을 확인합니다.
- 스크레이프 오류: `prometheus.yml`의 스크레이프 설정을 검증하고 대상 엔드포인트가 Prometheus 컨테이너에서 접근 가능한지 확인합니다.
- 알림 규칙 오류: 규칙 파일의 YAML 문법을 확인하고 `rule_files` 경로가 올바르게 마운트되어 있는지 확인합니다.
- 저장소 문제: Prometheus 데이터 볼륨이 마운트되어 있고 디스크 여유 공간이 충분한지 확인합니다.

###### Convergence contract
<!-- core-payload-level:5 -->

- Classification: **HOME**. Exact profiles: `obs`, `obs-core`, `dev`, `alerting`, `batch-metrics`.
- Source authority: `infra/06-observability/docker-compose.yml`과 이 패키지의 추적 설정/빌드 입력. 이미지 선언이 권위이며 `infra/tech-stack.versions.json`은 파생 값입니다.
- Root preflight: `docker compose --profile obs config --quiet`. Root targeted start: `docker compose --profile obs up -d prometheus`.
- 안정적인 진입점은 [docs/README.md](../../../docs/README.md)입니다. 정확한 Stage 05 경로: `docs/05.operations/01.guides/07.observability/0045-prometheus.md`; ID: `GDE-0045`, `POL-0045`, `RUN-0045`.
- 해당 런북의 계획된 격리 복구 절차를 따릅니다. 날짜가 명시된 근거가 없는 한 아직 실행되지 않은 것으로 간주하며 이 README에서 운영 중인 상태를 변경하지 않습니다.

## 적용과 확인

### 적용 방법

아래 역할 본문의 절차나 탐색 순서에 따라 사용합니다.

### 확인 기준

해당 문서에 선언된 확인 기준과 한계만 적용하며 실행·검증·인수를 구분합니다.

## 관계와 출처

### 관련 문서

현재 소유자와 의존 문서의 연결은 아래 역할 본문의 링크가 소유합니다.

### 외부 근거

외부 출처와 적용 한계는 아래 역할 본문에 선언된 범위이며 권한을 부여하지 않습니다.
