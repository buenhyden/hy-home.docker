---
title: "Observability Optimization Hardening Policy"
version: "2.2.5"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "operations"
artifact_id: "POL-0044"
parent_ids:
- "REQ-0007"
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Observability Optimization Hardening Policy

## Purpose and Scope

### Objective

이 문서는 `06-observability` 계층의 최적화/하드닝 운영 정책을 정의한다. 게이트웨이 경계 보안, health 기반 의존성, 커스텀 이미지 런타임 하드닝, CI 기준선 검증, 카탈로그 확장 승인 조건을 통제한다.

#### Authority

- Declared parent: [Telemetry retention policy](0048-telemetry-retention.md)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

### Applies To

- `infra/06-observability/docker-compose.yml`
- `infra/06-observability/loki/{Dockerfile,docker-entrypoint.sh}`
- `infra/06-observability/tempo/{Dockerfile,docker-entrypoint.sh}`
- `scripts/hardening/check-all-hardening.sh`
- `scripts/validation/check-template-security-baseline.sh`
- `.github/workflow-contract.yml` `leaf.infrastructure-hardening` gate (원격 PR의 selected `changed` 검사 또는 별도 승인된 `full` 감사 경로)

- **Systems**: Prometheus, Alertmanager, Grafana, Loki, Tempo, Alloy, Pushgateway, Pyroscope, cAdvisor
- **Environments**: 로컬·개발·홈랩 운영과 운영 환경에 준하는 검증

## Rules

### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0044-R1 | 관측성 라우터 `grafana`/`gatus` | 필수: native OIDC 라우터는 `gateway-standard-chain@file`만 적용하고 application login/role mapping 유지 | none | none |
| POL-0044-R2 | proxy 보호 관측성 라우터 | 필수: `gateway-standard-chain@file,sso-errors@file,sso-auth@file` 유지 | none | none |
| POL-0044-R3 | 핵심 백엔드 `depends_on` | 필수: `service_healthy` 우선 사용 | none | none |
| POL-0044-R4 | host observer(cAdvisor) | 필수: healthcheck 보유 | none | none |
| POL-0044-R5 | Pyroscope를 `obs` 또는 `profiling` profile로 선택할 때 | 필수: route/service port/persistent volume/healthcheck 기준을 동일하게 유지 | none | none |
| POL-0044-R6 | Loki/Tempo 커스텀 이미지 | 필수: non-root 실행 강제 | none | none |
| POL-0044-R7 | Loki/Tempo entrypoint | 필수: secret 파일 존재를 선검증 | none | none |
| POL-0044-R8 | 관측성 변경 | 필수: `infrastructure-hardening` CI 게이트 통과 | `infrastructure-hardening` CI 게이트 | none |
| POL-0044-R9 | 관측성 변경 | 필수: `check-template-security-baseline.sh`/`check-document-links.py --mode traceability`/관련 compose validation 결과를 함께 확인 | `check-template-security-baseline.sh` / `check-document-links.py --mode traceability` / 관련 compose validation | 각 검사 결과 |
| POL-0044-R10 | log/trace/profile retention 변경 | 필수: retention policy와 서비스별 policy/runbook에 함께 반영 | 수동 | none |
| POL-0044-R11 | 대량 scrape 실패/trace·log ingestion 지연 급증/관리경로 인증 실패 급증 | 필수: runbook handoff 조건으로 취급 | 수동 | none |
| POL-0044-R12 | 관측성 변경 | 필수: 영향받는 서비스의 Guide/Policy/Runbook만 함께 갱신하며 전체 문서 세트를 새로 만들 의무는 없다 | none | none |
| POL-0044-R13 | 확장 시 | 허용: 카탈로그 기반 단계 확장(샘플링/retention/pipeline module) | 수동 | none |
| POL-0044-R14 | 운영상 필요할 때 | 허용: profile 기반 선택 기동 | none | none |
| POL-0044-R15 | 항상 | 금지: 무검증 라우터 middleware 변경 | none | none |
| POL-0044-R16 | 항상 | 금지: root 실행 커스텀 이미지 재도입 | none | none |
| POL-0044-R17 | 항상 | 금지: secret guard가 없는 Loki/Tempo object storage 연결 | none | none |
| POL-0044-R18 | 항상 | 금지: 정책 미연계 확장 실행 | none | none |
| POL-0044-R19 | Prometheus 카탈로그 확장 시 | 필수: scrape budget 및 rule evaluation 지연 예산 정의와 remote_write 계층화 운영 절차 준비 | 수동 | none |
| POL-0044-R20 | Loki/Tempo 카탈로그 확장 시 | 필수: cardinality/sampling 가드레일 문서화와 retention/compaction 정책·복구 절차 연동 | 수동 | none |
| POL-0044-R21 | Alloy 카탈로그 확장 시 | 필수: 신규 서비스 온보딩 템플릿 표준화와 파이프라인 모듈 경계/소유권 명시 | 수동 | none |
| POL-0044-R22 | 항상 | 필수: 두 exporter의 HOME 분류 유지 | none | none |
| POL-0044-R23 | host PID/privileged/device/host mount 확대 시 | 필수: 보안 검토 | 수동 | none |
| POL-0044-R24 | 항상 | 필수: node-exporter는 route나 LAN 공개 포트 없이 `obs_net` gateway 주소에만 listen | none | none |
| POL-0044-R25 | 항상 | 필수: cAdvisor는 보호 route 유지 | none | none |
| POL-0044-R26 | 항상 | 금지: cAdvisor에 무관한 secret이나 writable host mount 추가 | none | none |
| POL-0044-R27 | exporter 복구 시 | 필수: 추적 Compose로 복구한 뒤 target과 series 연속성 검증 | none | none |
| POL-0044-R28 | exporter 자원/cardinality 변경 시 | 필수: scrape/host 영향 측정 | none | none |
| POL-0044-R29 | exporter 제거 시 | 필수: rule/dashboard 의존성 검토와 관측 공백 승인 | 수동 | none |
| POL-0044-R30 | 항상 | 필수: cAdvisor는 Disk metric 등 제외 collector, container label/cardinality, 보호 route 유지 | none | none |
| POL-0044-R31 | 항상 | 필수: cAdvisor health(process 응답)와 별도로 Prometheus target과 예상 container series 검증 | none | none |
| POL-0044-R32 | 항상 | 금지: Grafana/Gatus native 인증에 일괄 proxy SSO 적용 | none | none |
| POL-0044-R33 | 항상 | 금지: 검사 통과만으로 통제 완료나 privileged 권한 확대 승인으로 간주 | none | none |
| POL-0044-R34 | 항상 | 필수: `grafana`와 `cadvisor`는 `read_only: true`와 `/tmp` `tmpfs`를 유지한다 | `DTuneStageTwoTests` | 2026-12-26 Compose 반영 |

- **Required**:
  - Native OIDC routers `grafana`/`gatus`는
    `gateway-standard-chain@file`만 적용하고 application login/role mapping을
    유지한다.
  - Proxy-protected observability routers는
    `gateway-standard-chain@file,sso-errors@file,sso-auth@file`을 유지한다.
  - `depends_on`은 핵심 백엔드에 대해 `service_healthy`를 우선 사용한다.
  - host observer(cAdvisor)는 healthcheck를 필수로 가진다.
  - Pyroscope는 `obs`와 `profiling` profile 어느 쪽으로 선택되든 route, service port,
    persistent volume, healthcheck 기준을 동일하게 유지한다.
  - Loki/Tempo 커스텀 이미지는 non-root 실행을 강제한다.
  - entrypoint는 secret 파일 존재를 선검증한다.
  - 관측성 변경은 `infrastructure-hardening` CI 게이트를 통과해야 한다.
  - 관측성 변경은 `check-template-security-baseline.sh`,
    `check-document-links.py --mode traceability`, 관련 compose validation 결과를 함께 확인한다.
  - log/trace/profile retention 변경은 [retention policy](0048-telemetry-retention.md)와
    서비스별 policy/runbook에 함께 반영한다.
  - 대량 scrape 실패, trace/log ingestion 지연 급증, 관리경로 인증 실패 급증은
    runbook handoff 조건으로 취급한다.
  - 관측성 변경은 영향받는 서비스의 Guide/Policy/Runbook만 함께 갱신한다.
    모든 변경마다 전체 문서 세트를 새로 만들 의무는 없다.
- **Allowed**:
  - 카탈로그 기반 단계 확장(샘플링/retention/pipeline module)
  - 운영상 필요한 profile 기반 선택 기동
- **Disallowed**:
  - 무검증 라우터 middleware 변경
  - root 실행 커스텀 이미지 재도입
  - secret guard가 없는 Loki/Tempo object storage 연결
  - 정책 미연계 확장 실행

#### Route authentication boundary

관리 UI/API 인증은 서비스별로 다르며 모든 route에 ForwardAuth를 일괄 적용하지 않는다.

| Route | Middleware | 인증 주체 |
| --- | --- | --- |
| `grafana`, `gatus` | `gateway-standard-chain@file` | 서비스 자체 Keycloak OIDC |
| `dozzle` | `gateway-standard-chain@file,dozzle-admin-ip@docker` | Dozzle 자체 OIDC(`DOZZLE_AUTH_PROVIDER: oidc`)와 관리자 IP allowlist |
| `prometheus-api` | `gateway-machine-chain@file,prometheus-api-auth@file` | `/api/v1/`와 `Authorization: Basic` 요청만 받는 Traefik Basic auth (`POL-0013-R8`) |
| `prometheus`, `loki`, `tempo`, `alloy`, `cadvisor`, `pyroscope`, `alertmanager`, `pushgateway` | `gateway-standard-chain@file,sso-errors@file,sso-auth@file` | ForwardAuth SSO |

내부 scrape, OTLP, log·trace 전송은 Traefik을 거치지 않고 `obs_net` 같은 내부 network에서 흐른다. 장기 metrics 저장소, HA, 샘플링 재설계는 현재 기본 요구사항이 아니며 필요할 때 아래 확장 승인 조건을 따른다.

#### 관측 스택을 고른 이유

metrics, log, trace를 한 화면에서 이어 보고, log·OTLP·profile은 수집기 하나로 모으며,
object storage는 이미 운영하는 공용 S3를 쓴다. 외부 cloud 관측 서비스에 의존하지
않는다. 소유자 `@buenhyden`이 정했고, 스택과 저장소는 2026-11-06부터, 단계 확장은
2026-03-28부터 적용한다.

| 선택 | 결과 | 이유 |
| --- | --- | --- |
| Loki·Grafana·Tempo·Prometheus와 Alloy, Loki·Tempo는 공용 SeaweedFS S3 | 채택 | 화면은 Grafana 하나이고 log·OTLP·profile은 Alloy가 모으며 Loki·Tempo의 object는 공용 S3에 둔다. Prometheus scrape와 Traefik trace는 Alloy를 거치지 않는다. 대신 SeaweedFS가 멈추면 log와 trace의 보존이 끊긴다 |
| ELK stack | 거절 | memory와 저장 공간을 많이 쓰고 trace 연동이 약하다. 특수한 검색 요구가 생기면 따로 평가한다 |
| 기본 OpenTelemetry Collector | 거절 | Loki·Prometheus 연동과 대상 탐지가 Alloy보다 약하다 |
| Loki·Tempo 전용 MinIO | 거절 | 공용 SeaweedFS S3와 중복된다 |
| 먼저 hardening하고 카탈로그 확장은 승인을 거쳐 단계로 진행 | 채택 | 변경 범위를 작게 유지해 장애를 가려내고 되돌리기 쉽다 |
| 카탈로그 확장을 한 번에 구현 | 거절 | 변경 범위가 커져 장애 격리와 되돌리기가 어렵다 |
| 문서만 고치고 runtime과 CI는 유지 | 거절 | 회귀를 실제로 막지 못한다 |

다시 볼 때: 전문 검색이나 장기 metrics 저장소가 요구사항이 되거나, SeaweedFS 중단으로
생기는 관측 공백을 받아들일 수 없게 될 때.

#### Catalog Expansion Approval Gates

- **Prometheus 승인 조건**:
  - scrape budget 및 rule evaluation 지연 예산 정의
  - remote_write 계층화 운영 절차 준비
- **Loki/Tempo 승인 조건**:
  - cardinality/sampling 가드레일 문서화
  - retention/compaction 정책과 복구 절차 연동
- **Alloy 승인 조건**:
  - 신규 서비스 온보딩 템플릿 표준화
  - 파이프라인 모듈 경계와 소유권 명시

#### Lifecycle and data controls

- 두 exporter의 HOME 분류를 유지하고 host PID·privileged·device/host mount 확대에는 보안 검토를 요구한다.
- node-exporter는 route나 LAN 공개 포트 없이 `obs_net` gateway 주소에만 listen하고(internal이 아닌 bridge의 container는 접근 가능), cAdvisor는 보호 route를 유지하며 무관한 secret이나 writable host mount를 추가하지 않는다.
- 관측 core는 단일 노드이며 multi-cluster·multi-region 도입은 범위 밖이다. Prometheus local TSDB가 durable authority이고 활성화된 remote-write receiver는 외부 장기 저장소를 뜻하지 않으며, 장기 metrics 저장소와 Loki/Tempo 샘플링 재설계는 승인된 변경이 필요하다.
- Loki와 Tempo는 SeaweedFS S3에 각자의 bucket(`loki-bucket`/`tempo-bucket`)과 각자의 Docker Secret credential로 저장한다. 두 collection은 HOME Restic state set에서 제외되며 손실된 telemetry는 복원하지 않고 새로 수집한다([retention 정책](0048-telemetry-retention.md)).
- HOME profile을 시작해도 이미 실행 중인 OPTIONAL container(Pushgateway)는 멈추지 않는다.
- 별도 영속 exporter backup은 없다. 추적 Compose로 복구한 뒤 target과 series 연속성을 검증한다.
- 자원/cardinality 변경에는 scrape/host 영향 측정이 필요하다. 제거에는 rule/dashboard 의존성 검토와 관측 공백 승인이 필요하다.

#### cAdvisor and static-check limits

cAdvisor는 읽기 전용 filesystem/device mount와 `/dev/kmsg`를 사용하는 privileged 관측기다. 공통 template이 capability를 제거한다고 격리를 보장하지 않는다. Disk metric 등 제외 collector, container label/cardinality와 보호 route를 유지한다. Health는 process 응답만 확인하므로 Prometheus target과 예상 container series를 따로 검증한다. 자체 애플리케이션 데이터나 Docker Secret은 없고 복구 대상은 승인된 image/config와 telemetry 기준이다.

관측 hardening 함수는 일부 문자열·파일만 검사하며 모든 Dockerfile, retention 시행, 인증 거부, 전달, host 호환성이나 용량을 증명하지 않는다. Loki/Tempo LAN 접근은 POL-0096의 기존 예외이고 retention에 따른 실제 삭제의 미관찰은 POL-0048에 남는다. Grafana/Gatus native 인증에 일괄 proxy SSO를 붙이지 않는다. 검사 통과만으로 통제를 완료하거나 privileged 권한 확대를 승인하지 않는다.

### Exceptions

- 긴급 장애 대응 시 일시적으로 인증 경계 완화가 필요할 수 있다.
- 단, 동일 릴리스 내 원상 복구 및 검증 증적 확보가 필수다.

#### Approval and Review

- 월 1회 정기 검토
- 관측성 주요 버전 변경/보안 이슈 발생 시 수시 검토

## Enforcement

### Mechanisms

- `bash scripts/hardening/check-all-hardening.sh 06-observability`
- `bash scripts/validation/check-template-security-baseline.sh`
- `python3 scripts/validation/check-document-links.py --mode traceability`
- `HYHOME_COMPOSE_PROFILES=obs bash scripts/validation/validate-docker-compose.sh`
- Service-local compose 검증은 root network/secret context 또는 임시 overlay 포함

### Limits

정책 본문이 이름 붙인 검사로 강제하는 규칙은 일부이며 아래 항목은 기계적으로 강제되지 않는다.

- 라우터/의존성 기준: `POL-0044-R1`, `POL-0044-R2`, `POL-0044-R3`, `POL-0044-R4`, `POL-0044-R5`는 이름 붙은 검사가 지정되지 않았다.
- 이미지/entrypoint 기준: `POL-0044-R6`, `POL-0044-R7`는 이름 붙은 검사가 지정되지 않았다.
- retention/운영 handoff: `POL-0044-R10`, `POL-0044-R11`는 승인/검토 등 수동 절차에 의존한다.
- 문서 링크: `POL-0044-R12`는 이름 붙은 검사가 지정되지 않았다.
- 카탈로그 확장: `POL-0044-R13`, `POL-0044-R19`, `POL-0044-R20`, `POL-0044-R21`는 승인/검토 등 수동 절차에 의존한다.
- 카탈로그 확장: `POL-0044-R14`는 이름 붙은 검사가 지정되지 않았다.
- 금지 행위: `POL-0044-R15`, `POL-0044-R16`, `POL-0044-R17`, `POL-0044-R18`, `POL-0044-R32`, `POL-0044-R33`는 이름 붙은 검사가 지정되지 않았다.
- exporter 수명주기: `POL-0044-R22`, `POL-0044-R24`, `POL-0044-R25`, `POL-0044-R26`, `POL-0044-R27`, `POL-0044-R28`, `POL-0044-R30`, `POL-0044-R31`는 이름 붙은 검사가 지정되지 않았다.
- exporter 수명주기: `POL-0044-R23`, `POL-0044-R29`는 승인/검토 등 수동 절차에 의존한다.
- 관측 hardening 함수는 일부 문자열·파일만 검사하므로 모든 Dockerfile, retention 시행, 인증 거부, 전달, host 호환성, 용량은 기계적으로 증명되지 않는다고 정책이 명시한다.
- 정책 미연계 확장 금지에는 지정된 검사나 증거가 없다.

## Ownership

### Owner

책임 소유자는 **@buenhyden**이다. 예외·통제 변경에는 기존 범위별 승인 기록이 필요하며 문서 수정은 승인 근거가 아니다. 통제 실패나 복구 증거 누락은 수용을 중단하고 정제된 증거로 에스컬레이션한다.

### Review Triggers

- Subject peers: [Guide](../../01.guides/07.observability/0044-observability-optimization-hardening.md) (`GDE-0044`), [Runbook](../../03.runbooks/07.observability/0044-observability-optimization-hardening.md) (`RUN-0044`)

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/07.observability/0044-observability-optimization-hardening.md)
- [Recovery runbook](../../03.runbooks/07.observability/0044-observability-optimization-hardening.md)
- [Retention policy](0048-telemetry-retention.md)
