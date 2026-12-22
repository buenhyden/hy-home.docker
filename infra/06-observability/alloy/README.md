---
title: "Grafana Alloy Unified Collector"
version: "2.5.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2026-01-12"
---

# Grafana Alloy Unified Collector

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

Alloy는 `hy-home.docker` 플랫폼의 통합 수집 에이전트입니다. 프로그래밍 가능한 설정(Alloy HCL)으로 메트릭, 로그, 트레이스를 수집·처리·내보내며 레거시 에이전트를 대체합니다. 인프라 내 모든 애플리케이션의 기본 OTLP 게이트웨이 역할을 합니다.

###### Audience
<!-- core-payload-level:4 -->

이 README의 주요 독자:

- Developers (데이터 수집 및 계측)
- Operators (파이프라인 모니터링 및 튜닝)
- SREs (계층 간 텔레메트리 거버넌스)

###### Scope
<!-- core-payload-level:4 -->

###### In Scope
<!-- core-payload-level:5 -->

- **Ingestion**: OTLP(gRPC/HTTP), Docker 소켓 디스커버리. 공개 4317/4318은 trace만 받고, 품질 metrics는 `config.home.alloy`의 인증된 OTLP HTTP 수신기(4319, host 비공개, secret `quality_otlp_token`)로만 받습니다. 이 수신기에는 internal network `quality_otlp_net`에 붙은 run별 k6 relay만 닿습니다.
- **blog-data 수신기 실행 신호**: 서버 B의 blog-data 수신기는 실행이 끝날 때마다 Traefik `blog-receiver-otlp`(`POST /v1/metrics`만, 출발지 서버 B)를 거쳐 `config.home.alloy`의 인증된 OTLP HTTP 수신기 `blog_receiver`(4323, secret `blog_receiver_signal_token`, Hermes와 별도 token)로 metric 요청을 한 번 보냅니다. `service.name=blog-data-receiver`와 gauge `blog_receiver_last_success_timestamp_seconds`, `blog_receiver_last_outcome`만 통과하고 나머지는 버리며, 시계열은 `service_name`만 가진 채 Prometheus로 갑니다. Compose는 이 포트를 게시하지 않습니다.
- **Hermes OTLP**: 서버 B의 Hermes agent는 Traefik `hermes-otlp`를 거쳐 `config.home.alloy`의 인증된 OTLP HTTP 수신기(4320, secret `hermes_otlp_token`)로 trace·log·metric을 보냅니다. Compose는 이 포트를 게시하지 않습니다(서버 A의 Hermes용 loopback `127.0.0.1:4320`은 퇴역한 Spec Task 전환 뒤 없앴습니다). trace는 Tempo, log는 Loki(`service_name=~"hermes-(agent|gateway)"`), metric은 `service_name`·`instance`와 hermes-otel이 제한한 속성(`profile`·`platform`·`tool_name`·`token_type`·`gen_ai_request_model` 등)만 남기고 `service_name=~"hermes-(agent|gateway|research)"`인 series만 Prometheus remote write로 전달합니다. `hermes-research`는 보고서 플러그인이 보내는 `hermes_research_*` series이며 `job_kind`·`outcome`·`blocked_reason` label을 유지합니다. Hermes는 누적(cumulative) temporality로 export해야 합니다.
- **OpenClaw OTLP**: 서버 B의 OpenClaw gateway는 Traefik route `openclaw-otlp`(TLS, 출발지 `OPENCLAW_OTLP_SOURCE_IP`/32)를 거쳐 인증된 OTLP HTTP 수신기(4321, host 비공개, secret `openclaw_otlp_token`)로 trace·log·metric을 보냅니다. metric은 `service_name="openclaw-gateway"`만 남깁니다. Grafana dashboard는 `Applications/openclaw-gateway.json`(`hyhome-openclaw-gateway`)입니다.
- **k8s OTLP**: hy-home.k8s의 in-cluster Alloy는 LAN 주소 `${HOST_LAN_BIND_IP}:4322`의 인증된 OTLP HTTP 수신기(secret `k8s_otlp_token`)로 trace·log를 보냅니다(운영자 결정 2026-12-02, metric은 2026-12-03 k8s 결정에 따라 기존 Prometheus remote_write 경로에 남음). 모든 신호에 `cluster="hy-k8s"`를 고정합니다. log는 `k8s.namespace.name`·`k8s.pod.name`·`k8s.container.name`·`k8s.node.name`을 Loki label `namespace`·`pod`·`container`·`node`로, `service.name`을 `app`으로, `deployment.environment`를 `env`로 바꾸고, `service.name=kubernetes-events`인 stream에는 `job="kubernetes-events"`를 붙입니다. 이 수신기에는 metric 출력이 없습니다. 인증 없는 기존 4317/4318 수신기는 다른 사용자가 있어 그대로 둡니다.
- **Processing**: 대상 재레이블링, 메타데이터 보강, 배치 처리.
- **Exporting**:
  - Metrics -> Prometheus가 Alloy `/metrics`를 직접 scrape함; self remote-write는 제거됨. 품질 OTLP metrics는 project·environment·service와 k6의 `condition`·`expected_response`·`method`·`status`·`scenario`·producer `instance`만 남긴 뒤 delta→cumulative 변환과 remote write로 전달합니다.
  - Logs -> Loki
  - Traces -> Tempo
  - Profiling -> 선언된 Go pprof/SeaweedFS scrape 소스(12개, 60초, block/mutex off)에서 Pyroscope writer로 전달
- **Status**: Alloy UI를 통한 실시간 파이프라인 디버깅.

###### Out of Scope
<!-- core-payload-level:5 -->

- **Storage**: 메트릭/로그/트레이스 영속화 (Prometheus/Loki/Tempo에서 관리).
- **Visualization**: 대시보드 (Grafana에서 관리).
- **Instrumentation**: 애플리케이션 측 SDK 구현.

###### Structure
<!-- core-payload-level:4 -->

```text
alloy/
├── config/    # Telemetry pipeline definitions (HCL)
└── README.md  # This file
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| OTLP gRPC/HTTP `4317`/`4318` | OTLP로 계측한 애플리케이션 | Alloy | LAN bind IP에 게시되며 trace만 받는다. | 포트 바인딩(`ALLOY_OTLP_GRPC_PORT`, `ALLOY_OTLP_HTTP_PORT`)과 애플리케이션의 Alloy 엔드포인트를 확인한다. |
| 인증 OTLP HTTP 수신기 `4319` | `quality_otlp_net`에 붙은 run별 k6 relay | Alloy | host 비공개이며 secret `quality_otlp_token`으로 인증한 품질 metrics만 받는다. | 이 README는 실패 처리를 기록하지 않는다. |
| blog-data 수신기 `alloy:4323`(Traefik `blog-receiver-otlp` 경유) | 서버 B blog-data 수신기 | Alloy | `Authorization: Bearer` header(`blog_receiver_signal_token`)로 실행마다 gauge 둘만 한 번 보낸다. | 이 README는 실패 처리를 기록하지 않는다. |
| Hermes OTLP `alloy:4320`(Traefik `hermes-otlp` 경유) | 서버 B의 Hermes agent | Alloy | `Authorization: Bearer` header(`hermes_otlp_token`)로 trace·log·metric을 누적 temporality로 보낸다. | 이 README는 실패 처리를 기록하지 않는다. |
| OpenClaw OTLP `alloy:4321`(Traefik `openclaw-otlp` 경유) | 서버 B OpenClaw gateway | Alloy | `Authorization: Bearer` header(`openclaw_otlp_token`)로 trace·log·metric을 보낸다. | 이 README는 실패 처리를 기록하지 않는다. |
| k8s OTLP `${HOST_LAN_BIND_IP}:${ALLOY_K8S_OTLP_HOST_PORT:-4322}:4322` | hy-home.k8s in-cluster Alloy | Alloy | `Authorization: Bearer` header(`k8s_otlp_token`)로 trace·log만 보낸다(metric은 Prometheus remote_write). token 없는 요청은 401이다. | 이 README는 실패 처리를 기록하지 않는다. |
| Alloy UI `${ALLOY_PORT}`(기본 12345), `https://alloy.${DEFAULT_URL}` | Alloy | 운영자 | 파이프라인 디버깅과 컴포넌트 상태 확인을 제공한다. | 수집기 설정 오류 시 HCL 문법을 검증하고 UI에서 컴포넌트 상태를 확인한다. |
| Alloy `/metrics` | Alloy | Prometheus | Prometheus가 직접 scrape하며 self remote-write는 제거되었다. | 이 README는 실패 처리를 기록하지 않는다. |
| 내보내기(Loki, Tempo, Prometheus remote write, Pyroscope) | Alloy | Loki, Tempo, Prometheus, Pyroscope | logs는 Loki, traces는 Tempo, 품질·Hermes metrics는 remote write, pprof는 Pyroscope writer로 보낸다. | 다운스트림 접근 가능 여부와 `config.alloy` 내보내기 대상 일치를 확인한다. |

###### Configuration
<!-- core-payload-level:4 -->

###### Environment Variables
<!-- core-payload-level:5 -->

| Variable               | Required | Description                        |
| :--------------------- | :------: | :--------------------------------- |
| `ALLOY_PORT`           |    No    | UI 리스닝 포트 (기본값: 12345) |
| `ALLOY_OTLP_GRPC_PORT` |    No    | OTLP gRPC 포트 (기본값: 4317)     |
| `ALLOY_OTLP_HTTP_PORT` |    No    | OTLP HTTP 포트 (기본값: 4318)     |

###### Hermes 연결
<!-- core-payload-level:5 -->

서버 B(native Windows)의 Hermes는 설정(`monitoring.export.otlp`)의 endpoint를 `https://hermes-otlp.hy.home.arpa`(Traefik `hermes-otlp`, 출발지 `HERMES_OTLP_SOURCE_IP`)로 둡니다. 서버 A의 Hermes용 loopback 게시는 전환 뒤 없앴습니다. `Authorization: Bearer <token>` header 값은 `secrets/observability/alloy/hermes_otlp_token.txt` 파일에서 읽습니다. 값은 문서나 설정에 쓰지 않습니다. `monitoring.gateway_health_export`도 같은 endpoint를 씁니다. Grafana의 `Applications/hermes-agent` 대시보드가 `{service_name=~"hermes-(agent|gateway)"}` 로그와 `service.name =~ "hermes-(agent|gateway)"` trace를 보여 줍니다.

###### Security Boundary
<!-- core-payload-level:4 -->

Compose가 참조하는 secret은 `blog_receiver_signal_token`, `hermes_otlp_token`, `quality_otlp_token`, `openclaw_otlp_token`, `k8s_otlp_token`이며 값은 저장소에 두지 않는다. 호스트로 게시되는 포트는 `${HOST_LAN_BIND_IP:-192.168.0.13}:${ALLOY_OTLP_GRPC_HOST_PORT:-4317}:${ALLOY_OTLP_GRPC_PORT:-4317}`, `${HOST_LAN_BIND_IP:-192.168.0.13}:${ALLOY_OTLP_HTTP_HOST_PORT:-4318}:${ALLOY_OTLP_HTTP_PORT:-4318}`, `${HOST_LAN_BIND_IP:-192.168.0.13}:${ALLOY_K8S_OTLP_HOST_PORT:-4322}:4322`이다. (출처: `infra/06-observability/docker-compose.yml`의 `alloy` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

런타임 이미지 고정 값은 [Compose](../docker-compose.yml)에 선언되어 있습니다. [버전 레지스트리](../../tech-stack.versions.json)는 정제된 프로젝션입니다.

| Category  | Technology    | Runtime source | Notes                    |
| :-------- | :------------ | :------ | :----------------------- |
| Collector | Grafana Alloy | Compose에 선언됨 | 통합 에이전트            |
| Protocol  | OTLP          | v1.x    | 표준 인터페이스       |
| Runtime   | Docker        | Latest  | 컨테이너화된 배포 |

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

공통 실행 및 문서 규칙은 [공통 Agent 거버넌스 agentic governance](../../../.agents/governance/agentic.md)와 [documentation protocol](../../../docs/00.workspace/03.process/0003-documentation-protocol.md)을 따른다.

1. Alloy 가이드(`docs/05.operations/01.guides/07.observability/0040-alloy.md`)를 따릅니다.
2. 새로운 파이프라인 컴포넌트나 재레이블링 규칙을 추가하려면 `config/config.home.alloy`를 수정합니다(HOME은 `ALLOY_CONFIG_FILE=config.home.alloy`를 쓰며 `config/config.alloy`는 Compose 기본값입니다).
3. 파이프라인을 디버깅하고 컴포넌트 상태를 확인하려면 `https://alloy.${DEFAULT_URL}`의 Alloy UI에 접속합니다.
4. 변경 사항은 Alloy Operation Policy(`docs/05.operations/02.policies/07.observability/0040-alloy.md`)에서 확인합니다.
5. 컨테이너 메타데이터를 자동으로 보강하려면 Alloy의 `discovery.docker`를 사용합니다.

6. **OTLP First**: 향후 호환성을 보장하도록 새로운 애플리케이션 계측에는 `OTLP` 수집을 우선 사용합니다.
7. **Performance**: 고부하 기간의 데이터 손실이나 지연을 방지하려면 Alloy UI로 `batch` 처리 메트릭을 모니터링합니다.
8. **Relabeling Rules**: 새 서비스를 추가할 때는 `config/config.home.alloy`의 재레이블링 규칙이 `scope`(infra vs app)를 올바르게 지정하는지 확인합니다.

###### Available Scripts
<!-- core-payload-level:4 -->

| Command                        | Description                 |
| :----------------------------- | :-------------------------- |
| `docker compose --profile obs restart alloy` | 저장소 루트에서 설정 변경 사항 적용 |
| `docker compose --profile obs logs -f alloy` | 저장소 루트에서 수집기 로그 확인 |

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

- Compose 또는 설정 참조를 변경한 후에는 `bash scripts/validation/validate-docker-compose.sh`를 실행합니다.
- 문서를 준비 완료로 표시하기 전에 `bash scripts/hardening/check-all-hardening.sh`를 실행합니다.
- `config/config.home.alloy` 변경 후 `docker logs --tail=200 alloy`로 OTLP 파이프라인 상태를 확인합니다.
- Loki/Tempo 전달, Prometheus의 Alloy scrape, 선언된 pprof 소스의 Pyroscope 전달을 각각 확인합니다. 추적 설정 `config/config.home.alloy`에 scrape 소스가 있어도 실제 수집 성공은 별도 관찰로 검증합니다.

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- **System Guide**: `docs/05.operations/01.guides/07.observability/0040-alloy.md`
- **Policy**: `docs/05.operations/02.policies/07.observability/0040-alloy.md`
- **Runbooks**: `docs/05.operations/03.runbooks/07.observability/0040-alloy.md`
- [Documentation index](../../../docs/README.md)

###### Troubleshooting
<!-- core-payload-level:4 -->

- 네트워크, 볼륨, 시크릿, 레이블 참조가 올바르게 렌더링되는지 `docker compose --profile obs config --quiet`로 먼저 확인합니다.
- 설정이나 시크릿 참조를 변경하기 전에 컨테이너 로그와 연결된 런북을 확인합니다.
- OTLP 수집 오류: 포트 바인딩(`ALLOY_OTLP_GRPC_PORT`, `ALLOY_OTLP_HTTP_PORT`)을 확인하고 애플리케이션이 올바른 Alloy 엔드포인트를 대상으로 하는지 확인합니다.
- 수집기 설정 오류: `config.alloy`의 HCL 문법을 검증하고 `https://alloy.${DEFAULT_URL}`의 Alloy UI에서 컴포넌트 상태를 확인합니다.
- exporter 오류: 다운스트림 서비스(Prometheus, Loki, Tempo, Pyroscope)에 접근 가능한지, 엔드포인트가 `config.alloy`의 내보내기 대상과 일치하는지 확인합니다.
- Docker 소켓/컨테이너 마운트 또는 재레이블링 카디널리티 변경: 현재 정책 경계를 변경하기 전에 중지하고 연결된 런북의 에스컬레이션 경로를 사용합니다.

###### Convergence contract
<!-- core-payload-level:5 -->

- Classification: **HOME**. Exact profiles: `obs`, `logs`, `tracing`, `profiling`.
- Source authority: `infra/06-observability/docker-compose.yml`과 이 패키지의 추적 설정/빌드 입력. 이미지 선언이 권위이며 `infra/tech-stack.versions.json`은 파생 값입니다.
- Root preflight: `docker compose --profile obs config --quiet`. Root targeted start: `docker compose --profile obs up -d alloy`.
- 안정적인 진입점은 [docs/README.md](../../../docs/README.md)입니다. 정확한 Stage 05 경로: `docs/05.operations/01.guides/07.observability/0040-alloy.md`; ID: `GDE-0040`, `POL-0040`, `RUN-0040`.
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
