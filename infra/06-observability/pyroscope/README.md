---
title: "Pyroscope Continuous Profiling"
version: "2.1.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-10"
created: "2026-03-19"
---

# Pyroscope Continuous Profiling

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

Pyroscope는 애플리케이션을 연속적으로 프로파일링하여 성능 병목, CPU 핫 패스, 메모리 누수를 식별합니다. 프로파일링 데이터(CPU, 메모리 등)를 수집합니다. 개발자는 플레임그래프로 시간 경과에 따른 변화를 시각화할 수 있습니다.

###### Audience
<!-- core-payload-level:4 -->

이 README의 주요 독자:

- Backend Developers (성능 최적화)
- SRE / DevOps Engineers (리소스 관리)

###### Scope
<!-- core-payload-level:4 -->

###### In Scope
<!-- core-payload-level:5 -->

- Pyroscope 서비스 설정 및 배포.
- 연속 프로파일링 데이터 수집 및 저장.
- 시각화를 위한 Grafana 연동.

###### Out of Scope
<!-- core-payload-level:5 -->

- 애플리케이션 수준 프로파일링 SDK/에이전트: Go pprof는 [Grafana Alloy](../alloy/README.md)가 가져옵니다. n8n(Node)·Python·Java 서비스는 SDK나 eBPF가 필요해 아직 수집하지 않으며 계획은 GDE-0047의 Open item에 있습니다.
- 프로파일링 데이터의 장기 보관 (Retention Policy(`docs/05.operations/02.policies/07.observability/0047-pyroscope.md`)에서 관리).

###### Structure
<!-- core-payload-level:4 -->

```text
pyroscope/
├── README.md  # This file
└── config/    # Main configuration file
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `127.0.0.1:${PYROSCOPE_HOST_PORT:-4040}:${PYROSCOPE_PORT:-4040}` push API | Grafana Alloy | Pyroscope | HTTP를 통한 Protobuf 프로파일링 데이터를 받는다. | `profilecli ready`로 준비 상태를 확인하고 Alloy exporter 엔드포인트가 push API와 일치하는지 본다. |
| Grafana 데이터소스 UID `Pyroscope` | Pyroscope | Grafana(Drilldown Profiles 앱, `Observability/pyroscope` 대시보드) | 서비스별 시계열과 flamegraph를 조회하고 Tempo `tracesToProfiles`는 서비스 단위 시간창으로 연결한다. | 프로파일 누락 시 Alloy 서비스명 레이블과 앱 이름이 일치하는지 확인한다. |

###### Configuration
<!-- core-payload-level:4 -->

- **Ingestion**: HTTP를 통한 Protobuf로 프로파일링 데이터를 수신합니다 (포트 4040).
- **Storage**: 로컬 파일시스템 백엔드(`/var/lib/pyroscope`). 데이터는 Compose 볼륨 `pyroscope-data`/`pyroscope-metastore`가 호스트 폴더 `${DEFAULT_OBSERVABILITY_DIR}/pyroscope`·`pyroscope-metastore`(HDD)로 bind되어 있습니다. Docker named volume이 아니라 이미 호스트 폴더입니다.
- **Retention**: `limits.retention_period: 168h`(7일). 2026-11-10 측정에서 30초 scrape 기준 하루 약 0.12 GB가 쌓였고(2026-10-16/17에 2.7 GB 급증이 있어 총 5.2 GB), 기본값 31일은 개인 PC HDD에 비해 길어서 7일로 줄였습니다. v2 저장소는 block 안의 모든 데이터가 기간을 넘기고 `cleanup_grace_period`(6h)가 지난 뒤 block 단위로 지우므로 용량은 적용 뒤 점진적으로 줄어듭니다(첫 정리 시점은 미검증). 근거: [Configuration parameters](https://grafana.com/docs/pyroscope/latest/configure-server/reference-configuration-parameters/)(핀된 Pyroscope 버전의 문서).
- **Scrape cost**: Alloy는 60초 간격으로 가져오고 block/mutex profile을 끕니다(CPU·memory·goroutine만). 두 profile은 서비스가 sampling rate를 켠 경우(tempo, alloy, pyroscope, grafana)에만 값이 있어 가치가 낮습니다.
- **Write churn**: v2 저장소의 segment writer는 기본 500ms마다 segment를 디스크에 flush해, HDD에 하루 약 12 GB의 작은 동기 쓰기를 만들었습니다(SPEC-0276 TSK-0041 E16·E17). `-segment-writer.segment-duration=10s`로 flush를 1/20로 줄이고, 더 긴 segment에서 Alloy push가 timeout에 걸리지 않도록 `-async-ingest=true`로 flush 전에 응답합니다. 대가는 비정상 종료 때 마지막 10초분 profile 유실이며, 관측 데이터이므로 수용합니다. 적용 전후 `sdb`의 Pyroscope 쓰기량과 IOPS로 효과를 확인합니다.
- **Grafana**: 데이터소스 UID `Pyroscope`, Drilldown > Profiles 앱(`grafana-pyroscope-app`), `Observability/pyroscope` 대시보드(서비스별 시계열과 flamegraph). Tempo `tracesToProfiles`는 서비스 단위 시간창으로 연결됩니다(span ID 라벨이 없어 span 단위는 아님).

###### Security Boundary
<!-- core-payload-level:4 -->

이 서비스 정의에는 `secrets` 참조가 없다. 호스트로 게시되는 포트는 `127.0.0.1:${PYROSCOPE_HOST_PORT:-4040}:${PYROSCOPE_PORT:-4040}`이다. (출처: `infra/06-observability/docker-compose.yml`의 `pyroscope` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

런타임 이미지 고정 값은 [Compose](../docker-compose.yml)에 선언되어 있습니다. [버전 레지스트리](../../tech-stack.versions.json)는 정제된 프로젝션입니다.

| Category | Technology | Runtime source | Role |
| :--- | :--- | :--- | :--- |
| Profiling | [Grafana Pyroscope](https://github.com/grafana/pyroscope) | Compose에 선언됨 | 연속 프로파일링 엔진 |
| Collector | [Grafana Alloy](../alloy/README.md) | Compose에 선언됨 | 프로파일 스크레이핑 및 재매핑 |
| Visualization | [Grafana](../grafana/README.md) | Compose에 선언됨 | 통합 대시보드 |

##### Selected Start

###### Available Scripts
<!-- core-payload-level:4 -->

| Command | Description |
| :--- | :--- |
| `docker compose --profile obs up -d pyroscope` | 저장소 루트에서 Pyroscope 서비스 시작 |
| `docker compose --profile obs restart pyroscope` | 저장소 루트에서 설정 변경 사항 적용 |

###### Usage
<!-- core-payload-level:4 -->

공통 실행 및 문서 규칙은 [공통 Agent 거버넌스 agentic governance](../../../.agents/governance/agentic.md)와 [documentation protocol](../../../docs/00.workspace/03.process/documentation-protocol.md)을 따른다.

1. **Flamegraph Analysis**: Grafana의 Drilldown > Profiles 또는 `Observability / Pyroscope` 대시보드에서 서비스별 flamegraph를 봅니다. Tempo span 상세의 프로파일 링크는 같은 `service_name`의 시간창을 엽니다.
2. **Resource Monitoring**: 프로파일링 수집은 CPU 사용량이 클 수 있으므로, 피크 부하 동안 `pyroscope` 컨테이너 통계를 모니터링합니다.
3. **Traceability**: 재매핑 로직과 커스텀 레이블은 전용 시스템 가이드를 참고합니다.

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

- Compose 또는 설정 참조를 변경한 후에는 `bash scripts/validation/validate-docker-compose.sh`를 실행합니다.
- 문서를 준비 완료로 표시하기 전에 `bash scripts/hardening/check-all-hardening.sh`를 실행합니다.
- 설정 변경 후 `docker logs --tail=200 pyroscope`로 프로파일링 수집을 확인합니다.
- Alloy가 프로파일링 데이터를 전송한 후 Grafana Pyroscope 데이터소스에 프로파일이 나타나는지 확인합니다.
- `docker compose exec -T pyroscope /usr/bin/profilecli ready --url=http://127.0.0.1:4040`로 Pyroscope 준비 상태를 확인합니다.

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- Usage guide (`docs/05.operations/01.guides/07.observability/0047-pyroscope.md`)
- Operations policy (`docs/05.operations/02.policies/07.observability/0047-pyroscope.md`)
- Recovery runbook (`docs/05.operations/03.runbooks/07.observability/0047-pyroscope.md`)
- [Documentation index](../../../docs/README.md)

###### Operational Status
<!-- core-payload-level:4 -->

> [!IMPORTANT]
> Pyroscope는 현재 `/var/lib/pyroscope`에 마운트된 로컬 파일시스템 백엔드를 사용하며 보존 기간은 7일(`retention_period: 168h`)입니다. 용량 및 보존 변경에는 승인된 설정 업데이트가 필요합니다. 설정 변경은 컨테이너를 재생성해야 적용됩니다.

###### Troubleshooting
<!-- core-payload-level:4 -->

- 네트워크, 볼륨, 시크릿, 레이블 참조가 올바르게 렌더링되는지 `docker compose --profile obs config --quiet`로 먼저 확인합니다.
- 설정이나 시크릿 참조를 변경하기 전에 컨테이너 로그와 연결된 런북을 확인합니다.
- 수집 오류: Alloy의 Pyroscope exporter 엔드포인트가 Pyroscope 컨테이너의 push API와 일치하는지 확인합니다.
- 프로파일 누락: Alloy의 프로파일링 설정에 있는 서비스명 레이블이 예상되는 Pyroscope 앱 이름과 일치하는지 확인합니다.
- 저장소 문제: Pyroscope 데이터 볼륨이 마운트되어 있고 디스크 여유 공간이 충분한지 확인합니다.
- 보존, 저장소 백엔드, 수집 한도, 프로파일 데이터 삭제: 데이터 손실 위험이 있는 작업을 하기 전에 중지하고 연결된 런북의 에스컬레이션 경로를 사용합니다.

###### Convergence contract
<!-- core-payload-level:5 -->

- Classification: **HOME**. Exact profiles: `obs`, `profiling`.
- Source authority: `infra/06-observability/docker-compose.yml`과 이 패키지의 추적 설정/빌드 입력. 이미지 선언이 권위이며 `infra/tech-stack.versions.json`은 파생 값입니다.
- Root preflight: `docker compose --profile obs config --quiet`. Root targeted start: `docker compose --profile obs up -d pyroscope`.
- 안정적인 진입점은 [docs/README.md](../../../docs/README.md)입니다. 정확한 Stage 05 경로: `docs/05.operations/01.guides/07.observability/0047-pyroscope.md`; ID: `GDE-0047`, `POL-0047`, `RUN-0047`.
- 해당 런북의 계획된 격리 복구 절차를 따릅니다. 날짜가 명시된 근거가 없는 한 아직 실행되지 않은 것으로 간주합니다. 이 README에서는 운영 중인 상태를 변경하지 않습니다.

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
