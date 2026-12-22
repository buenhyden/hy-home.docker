---
title: "Tempo Distributed Tracing"
version: "2.0.3"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2026-01-12"
---

# Tempo Distributed Tracing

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

관련 구성요소의 현재 선언은 [버전 레지스트리](../../tech-stack.versions.json)가 가리키는 Compose 원본에서 확인합니다. 로컬 빌드의 기준 이미지는 [Dockerfile](Dockerfile)에서 확인합니다.

#### Service

##### Purpose

###### Overview
<!-- core-payload-level:4 -->

Tempo는 S3 호환 백엔드(SeaweedFS)에 트레이스 데이터를 저장합니다. "TraceQL"로 강력한 쿼리를 지원하며 Span ID를 시작점으로 메트릭, 로그, 트레이스 간 상관관계를 분석할 수 있습니다. 또한 span 메트릭과 서비스 그래프를 자동으로 생성합니다.

###### Audience
<!-- core-payload-level:4 -->

이 README의 주요 독자:

- Backend Developers (지연 시간 분석)
- SRE / DevOps Engineers (시스템 병목 식별)

###### Scope
<!-- core-payload-level:4 -->

###### In Scope
<!-- core-payload-level:5 -->

- Tempo 서비스 설정 및 배포.
- OTLP 트레이스 데이터 수집 및 저장.
- Span 메트릭 및 서비스 그래프 생성.

###### Out of Scope
<!-- core-payload-level:5 -->

- 애플리케이션 수준 계측 (OpenTelemetry SDK에서 처리).
- 장기 트레이스 아카이빙 (Retention Policy(`docs/05.operations/02.policies/07.observability/0049-tempo.md`)에서 관리).

###### Structure
<!-- core-payload-level:4 -->

```text
tempo/
├── README.md           # This file
├── config/
│   └── tempo.yaml      # Main configuration file
├── docker-entrypoint.sh  # Docker Secret에서 S3_SECRET_KEY를 내보냄
└── Dockerfile          # Custom Tempo image build
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| OTLP gRPC `4317`·HTTP `4318` | `tempo` | Grafana Alloy의 Tempo exporter | OTLP 트레이스 데이터를 수집한다. | OTLP 수집 오류 시 포트 바인딩과 Alloy exporter 엔드포인트를 확인한다. |
| `${HOST_LAN_BIND_IP:-192.168.0.13}:${TEMPO_HOST_PORT:-3200}:${TEMPO_PORT:-3200}` | `tempo` | Grafana Tempo 데이터소스 | TraceQL 트레이스 쿼리를 제공한다. | 트레이스 쿼리 오류 시 Grafana 데이터소스 URL과 Tempo 네트워크 주소의 일치를 확인한다. |
| Traefik 라우터(`traefik.http.routers.tempo.*`) | `tempo` | Traefik(`tempo_ingress_net`) | `traefik.http.services.tempo.loadbalancer.server.port` 라벨로 백엔드 포트를 지정한다. | 이 README는 실패 처리를 기록하지 않는다. |
| `/ready`(`http://localhost:${TEMPO_PORT:-3200}/ready`) | `tempo` | 컨테이너 헬스체크 | Tempo 준비 상태를 HTTP로 응답한다. | 이 README는 실패 처리를 기록하지 않는다. |
| SeaweedFS 버킷 `tempo-bucket` | SeaweedFS(S3 호환 오브젝트 스토어) | `tempo` | 트레이스 블록을 S3로 저장하며 secret `seaweedfs_s3_tempo_secret_key`를 참조한다. | 수집 공백 시 버킷 가용성을 확인하고 버킷·WAL 변경 전에는 중지하고 런북 에스컬레이션을 따른다. |

###### Configuration
<!-- core-payload-level:4 -->

- **Ingestion**: gRPC(4317)와 HTTP(4318)를 통한 OTLP를 지원합니다.
- **Persistence**: SeaweedFS의 버킷 `tempo-bucket`.
- **WAL**: write-ahead 로깅에 로컬 디스크를 사용합니다(`/var/tempo/wal`).

###### Security Boundary
<!-- core-payload-level:4 -->

Compose가 참조하는 secret은 `seaweedfs_s3_tempo_secret_key`이며 값은 저장소에 두지 않는다. 호스트로 게시되는 포트는 `${HOST_LAN_BIND_IP:-192.168.0.13}:${TEMPO_HOST_PORT:-3200}:${TEMPO_PORT:-3200}`이다. (출처: `infra/06-observability/docker-compose.yml`의 `tempo` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

런타임 이미지 고정 값은 [Compose](../docker-compose.yml)에 선언되어 있습니다. [버전 레지스트리](../../tech-stack.versions.json)는 정제된 프로젝션입니다.

| Category | Technology | Runtime source | Role |
| :--- | :--- | :--- | :--- |
| Tracing | [Grafana Tempo](https://github.com/grafana/tempo) | Compose에 선언됨 | 분산 트레이싱 백엔드 |
| Storage | [SeaweedFS](../../04-data/seaweedfs/README.md) | [Compose](../../04-data/seaweedfs/docker-compose.yml) | S3 호환 오브젝트 스토어 |
| Ingestion | [Grafana Alloy](../alloy/README.md) | Compose에 선언됨 | OTLP 수신 및 전달 |

##### Selected Start

###### Available Scripts
<!-- core-payload-level:4 -->

| Command | Description |
| :--- | :--- |
| `docker compose --profile obs up -d tempo` | 저장소 루트에서 Tempo 서비스 시작 |
| `docker compose --profile obs logs -f tempo` | 저장소 루트에서 Tempo 로그 확인 |

###### Usage
<!-- core-payload-level:4 -->

공통 실행 및 문서 규칙은 [공통 Agent 거버넌스 agentic governance](../../../.agents/governance/agentic.md)와 [documentation protocol](../../../docs/00.workspace/03.process/0003-documentation-protocol.md)을 따른다.

1. **TraceQL Analysis**: TraceQL로 지연 시간이 높은 span을 특정 서비스명과 상태 코드와 연관 짓습니다.
2. **Service Graphs**: Grafana에서 서비스 의존성 맵을 시각화하려면 `metrics_generator`가 활성 상태인지 확인합니다.
3. **Storage Health**: 트레이스 수집 공백이 발생하면 SeaweedFS 버킷 가용성을 모니터링합니다.

###### SEC01 후보와 저장 형식 경계
<!-- core-payload-level:5 -->

upstream 바이너리 태그와 공개 OCI index digest는 [Dockerfile](Dockerfile),
로컬 빌드 태그는 [Compose](../docker-compose.yml)가 소유한다. 비밀값 wrapper,
`10001:10001`, SeaweedFS endpoint·bucket·path-style·WAL·OTLP·HTTP streaming은 유지한다.

[공식 업그레이드 지침](https://grafana.com/docs/tempo/latest/set-up-for-tracing/setup-tempo/upgrade/#upgrade-to-tempo-31)에
따라 새 블록 쓰기 기본값(vParquet5)을 바로 사용하지 않고 `storage.trace.block.version`을
vParquet4로 명시한다. 이는 이전 쓰기 형식을 보존하며 최신 후보를 이전 버전으로
대체하는 조치가 아니다. 실제 기존 블록 형식·WAL 및 snapshot 복원 호환성은 아직
미확인이다. Redis/Sentinel/cache 설정은 선언되지 않아 해당 키 변경은 적용하지 않는다.

현재 증거는 소스 계약과 합성 wrapper 시험이다. 이미지 build·native config parser·
합성 trace 수집/조회·SeaweedFS 저장 및 백업 복원·이전 3.0.3 이미지로 되돌리기는 <!-- runtime-version-exception: migration — 기존 저장 블록과 WAL의 읽기 복원 검증 대상 -->
`NOT_RUN`이다. 그 작업을 맡은 현재 Task의 격리 시험에서 이를 통과한 뒤에만 운영 반영한다.
그러나 2026-12-02 관찰에서 운영 컨테이너는 이미 Compose가 고정한 현재 Tempo 이미지로 3일째 실행 중이었고, 이 반영을 승인한 기록은 찾지 못했다. 같은 관찰에서 SeaweedFS backend는 동작했다: `tempodb_blocklist_length` 84, backend PUT 73,600회, 하루 전 trace가 검색되었다. 단일 binary에서는 block builder를 쓰지 않으므로 `tempo_block_builder_consume_cycle_duration_seconds_count 0`은 결함이 아니다. 격리 시험·백업 복원·되돌리기는 여전히 `NOT_RUN`이며 운영 반영 승인 근거는 소유자가 기록한다.
검증된 백업과 지정된 빈 복원 경로에서 읽기 호환성을 먼저 확인하고, 운영 데이터에
대한 일괄 변환·삭제 없이 변경한다. vParquet5 전환은 별도 검증과 명시적 변경으로 남긴다.

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

- Compose 또는 설정 참조를 변경한 후에는 `bash scripts/validation/validate-docker-compose.sh`를 실행합니다.
- 문서를 준비 완료로 표시하기 전에 `bash scripts/hardening/check-all-hardening.sh`를 실행합니다.
- 설정 변경 후 `docker logs --tail=200 tempo`로 트레이스 수집을 확인합니다.
- Grafana Tempo 데이터소스에 트레이스가 나타나는지 보고 Alloy에서 OTLP 엔드포인트에 접근할 수 있는지 확인합니다.
- `docker exec tempo wget --no-verbose --tries=1 --spider http://localhost:3200/ready`로 Tempo 준비 상태를 확인합니다.

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- Usage guide (`docs/05.operations/01.guides/07.observability/0049-tempo.md`)
- Operations policy (`docs/05.operations/02.policies/07.observability/0049-tempo.md`)
- Recovery runbook (`docs/05.operations/03.runbooks/07.observability/0049-tempo.md`)
- [Documentation index](../../../docs/README.md)

###### Operational Status
<!-- core-payload-level:4 -->

> [!IMPORTANT]
> [config/tempo.yaml](config/tempo.yaml)의 `backend_worker.compaction`이 블록 보존을 `block_retention: 24h`, 압축 후 남은 블록을 `compacted_block_retention: 1h`로 선언합니다(POL-0048). 이 키가 없으면 upstream 기본값인 336시간이 적용되므로, 값을 바꿀 때는 설정 파일과 정책을 함께 갱신합니다.

###### Troubleshooting
<!-- core-payload-level:4 -->

- 네트워크, 볼륨, 시크릿, 레이블 참조가 올바르게 렌더링되는지 `docker compose --profile obs config --quiet`로 먼저 확인합니다.
- 설정이나 시크릿 참조를 변경하기 전에 컨테이너 로그와 연결된 런북을 확인합니다.
- OTLP 수집 오류: 포트 바인딩과 Alloy의 Tempo exporter가 올바른 엔드포인트를 가리키는지 확인합니다.
- 트레이스 쿼리 오류: Grafana의 Tempo 데이터소스 URL이 Tempo 컨테이너의 네트워크 주소와 일치하는지 확인합니다.
- 저장소 문제: Tempo 데이터 볼륨이 마운트되어 있고 백엔드 저장소 경로가 올바르게 설정되어 있는지 확인합니다.
- WAL, 버킷, 보존, 오브젝트 변경: 데이터 손실 위험이 있는 작업을 하기 전에 중지하고 연결된 런북의 에스컬레이션 경로를 사용합니다.

###### Convergence contract
<!-- core-payload-level:5 -->

- Classification: **HOME**. Exact profiles: `obs`, `tracing`.
- Source authority: `infra/06-observability/docker-compose.yml`과 이 패키지의 추적 설정/빌드 입력. 이미지 선언이 권위이며 `infra/tech-stack.versions.json`은 파생 값입니다.
- Root preflight: `docker compose --profile obs config --quiet`. Root targeted start: `docker compose --profile obs up -d tempo`.
- 안정적인 진입점은 [docs/README.md](../../../docs/README.md)입니다. 정확한 Stage 05 경로: `docs/05.operations/01.guides/07.observability/0049-tempo.md`; ID: `GDE-0049`, `POL-0049`, `RUN-0049`.
- 해당 런북의 계획된 격리 복구 절차를 따릅니다. 날짜가 명시된 근거가 없는 한 아직 실행되지 않은 것으로 간주합니다. 이 README에서는 운영 중인 상태를 변경하지 않습니다.

###### Service Readiness
<!-- core-payload-level:4 -->

| Field | Evidence |
| --- | --- |
| Purpose | `06-observability`의 Tempo Distributed Tracing 서비스 leaf; compose 서비스 `tempo`, 이미지 출처는 [Compose](../docker-compose.yml) |
| Config files | `config`, `config/tempo.yaml` |
| Config values | `S3_ACCESS_KEY`(`tempo`), `S3_SECRET_KEY_FILE`(secret 파일 경로) |
| Compose linkage | `../docker-compose.yml`에 선언되고 루트 파일이 이를 무조건 include합니다. `tempo`는 `obs`, `tracing` 프로필에서 해석됩니다 |
| Networks | `tempo_ingress_net`(Traefik만 함께 붙는 전용 내부 ingress망), `object_net`, `obs_net` |
| Volumes | `./tempo/config/tempo.yaml:/etc/tempo.yaml:ro`, `tempo-data:/var/tempo:rw` |
| Ports | `${TEMPO_HOST_PORT:-3200}:${TEMPO_PORT:-3200}` |
| Labels | `traefik.http.routers.tempo.*`, `traefik.http.services.tempo.loadbalancer.server.port` |
| Secret refs | `seaweedfs_s3_tempo_secret_key` |
| Healthcheck | `http://localhost:${TEMPO_PORT:-3200}/ready` |
| Operations | Guide (`docs/05.operations/01.guides/07.observability/0049-tempo.md`), Policy (`docs/05.operations/02.policies/07.observability/0049-tempo.md`), Runbook (`docs/05.operations/03.runbooks/07.observability/0049-tempo.md`) |
| Validation | [validate-docker-compose.sh](../../../scripts/validation/validate-docker-compose.sh); [run-ci-gate.py](../../../scripts/validation/run-ci-gate.py) (`python3 scripts/validation/run-ci-gate.py --profile changed`) |
| Troubleshooting | `docker compose --profile obs config --quiet`로 시작한 뒤 서비스 로그와 연결된 운영/런북 근거를 확인합니다. |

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
