---
title: "Retention and Performance Policies"
version: "2.2.0"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "POL-0048"
parent_ids:
- "REQ-0007"
created: "2026-03-25"
next_review_at: "2027-05-13"
---

# Retention and Performance Policies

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

이 정책은 `06-observability` tier의 metrics, logs, traces, profiles 보관
경계와 performance guardrail을 정의한다. 현재 storage 구현과 요구되는 retention을 구분하며, external long-term archive
또는 S3 Glacier 같은 미구현 보관 계층은 승인된 config 변경과 task evidence
없이는 active 요구사항으로 취급하지 않는다.

###### Authority
<!-- core-payload-level:4 -->

- Declared parent: [Observability optimization hardening policy](0044-observability-optimization-hardening.md)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

##### Applies To

이 정책은 observability stack의 storage, retention, cardinality, resource,
backup 책임 경계를 다룬다.

- **Systems**: Prometheus local TSDB, Loki SeaweedFS bucket `loki-bucket`, Tempo SeaweedFS bucket `tempo-bucket`, Pyroscope local filesystem backend `/var/lib/pyroscope`, Grafana dashboard JSON assets
- **Environments**: 로컬·개발·홈랩 운영

###### Exclusions
<!-- core-payload-level:4 -->

없음: 이 정책 본문에는 명시된 제외 대상이 없다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0048-R1 | Prometheus metrics | 필수: local TSDB와 Prometheus policy의 retention/volume boundary를 따름 | none | none |
| POL-0048-R2 | Loki logs | 필수: `loki-config.yaml`의 `retention_enabled: true`와 `retention_period: 168h`를 기준으로 함 | Loki retention config `rg` 점검 | none |
| POL-0048-R3 | Tempo traces | 필수: `block_retention: 24h`와 `compacted_block_retention: 1h` 요구(`tempo.yaml`의 `backend_worker.compaction`이 선언함) | Tempo 필수값 `rg` 점검(문자열 점검이며 실제 삭제 증거가 아님) | none |
| POL-0048-R4 | Tempo traces | 금지: 별도 승인된 구현 변경과 실제 삭제 검증 전에 retention compliant로 판정 | none | none |
| POL-0048-R5 | Pyroscope profiles | 필수: local filesystem backend 사용과 `limits.retention_period: 168h` 선언 | Pyroscope 필수값 `rg` 점검(`retention_period: 168h`가 출력되어야 정상) | none |
| POL-0048-R6 | Pyroscope profiles | 필수: capacity 추이와 storage usage를 계속 점검 | none | none |
| POL-0048-R7 | Grafana dashboard backup | 필수: `grafana/dashboards/` JSON assets를 version-controlled source로 유지하고 LAB dashboard는 `labs/<name>/dashboards/`에서 따로 관리 | none | none |
| POL-0048-R8 | 항상 | 금지: High-cardinality label(user ID/IP address/request ID 등)을 metrics/log label에 직접 추가 | none | none |
| POL-0048-R9 | SeaweedFS owning policy(POL-0024)와 runbook evidence가 있을 때 | 허용: Loki/Tempo SeaweedFS snapshot 또는 replication 검토 | 수동 | none |
| POL-0048-R10 | 관련 config diff/capacity impact/rollback evidence를 포함한 승인된 active Plan과 Task가 있을 때 | 허용: retention/resource/storage 변경 수행 | 수동 | none |
| POL-0048-R11 | 항상 | 금지: 문서만 수정해서 runtime retention이 변경된 것처럼 선언 | none | none |
| POL-0048-R12 | 항상 | 금지: 구현되지 않은 external archive를 active control로 표기 | none | none |
| POL-0048-R13 | 항상 | 금지: secret 값/credential/token/certificate 원문을 정책 문서나 검증 evidence에 기록 | none | none |
| POL-0048-R14 | 항상 | 필수: Loki 168h 요구와 지속적인 삭제 처리를 유지하고 marker 위치 결함은 별도 구현 변경으로 닫음 | none | none |
| POL-0048-R15 | 항상 | 필수: 동일 컨테이너 재시작과 재생성의 상태 영향을 구분 | none | none |
| POL-0048-R16 | 항상 | 필수: Loki/Tempo SeaweedFS collection(`loki-bucket`/`tempo-bucket`)을 Restic state set에서 제외(owner 2026-10-10, SPEC-0228) | none | none |
| POL-0048-R17 | 항상 | 필수: 보존 기간은 백업이 아니라 각 서비스 설정으로 지킴 | none | none |
| POL-0048-R18 | 항상 | 금지: Prometheus 15d 기본값을 실제 보존 이력을 관찰한 결과로 단정 | none | none |
| POL-0048-R19 | 항상 | 금지: Pyroscope 삭제/Pushgateway 휘발 동작을 승인된 backup/archive로 취급 | none | none |

- **Required**:
  - Prometheus metrics는 local TSDB와 Prometheus policy의 retention/volume
    boundary를 따른다. External long-term metric storage는 현재 tracked
    compose에 선언되어 있지 않다.
  - Loki logs는 `infra/06-observability/loki/config/loki-config.yaml`의
    `retention_enabled: true`와 `retention_period: 168h`를 기준으로 한다.
  - Tempo traces는 `block_retention: 24h`와 `compacted_block_retention: 1h`를
    요구하며 `tempo.yaml`의 `backend_worker.compaction`이 이를 선언한다. 이 키가
    없으면 upstream 기본값(336h)이 적용되어 24h 요구를 충족하지 않는다. 실제
    삭제 검증 전에는 retention compliant로 판정하지 않는다.
  - Pyroscope profiles는 local filesystem backend를 사용하며 `pyroscope.yaml`의
    `limits.retention_period: 168h`(7일)를 선언한다. v2 저장소는 block의 모든
    데이터가 기간을 넘기고 metastore 유예(`cleanup_grace_period`, 기본 6h)가
    지난 뒤 block 단위로 지우므로 디스크 사용량은 그만큼 늦게 줄어든다. capacity
    추이와 storage usage를 계속 점검한다.
  - Grafana dashboard backup은 `infra/06-observability/grafana/dashboards/`
    JSON assets를 version-controlled source로 유지한다. LAB 서비스 dashboard는
    SPEC-0225부터 각 LAB 폴더의 `labs/<name>/dashboards/`에서 따로 관리한다.
  - High-cardinality labels(user IDs, IP addresses, request IDs 등)는
    metrics/log labels에 직접 추가하지 않는다.
- **Allowed**:
  - Loki/Tempo SeaweedFS snapshot 또는 replication은 SeaweedFS owning policy (POL-0024)와
    runbook evidence가 있을 때 검토한다.
  - Retention, resource, storage 변경은 관련 config diff, capacity impact,
    rollback evidence를 포함한 승인된 active Plan과 Task가 있을 때 수행한다.
- **Disallowed**:
  - 문서만 수정해서 runtime retention이 변경된 것처럼 선언하는 행위
  - 구현되지 않은 external archive를 active control로 표기하는 행위
  - secret 값, credential, token, certificate 원문을 정책 문서나 검증
    evidence에 기록하는 행위

###### Implementation and recovery gaps
<!-- core-payload-level:4 -->

Loki marker는 영속 `/loki` 밖의 `/tmp/loki/compactor`에 있고 object-store prefix도 없다. 재생성 시 marker가 사라질 수 있으며 `loki-data`만 백업하면 보존되지 않는다. 168h 요구와 지속적인 삭제 처리는 유지하되 이 결함은 별도 구현 변경으로 닫아야 한다. 동일 컨테이너 재시작과 재생성의 상태 영향을 구분한다.

Loki와 Tempo는 각자 SeaweedFS bucket(`loki-bucket`, `tempo-bucket`)과 별도 S3 identity(`loki`, `tempo`)를 쓰며 secret key는 Docker secret(`seaweedfs_s3_loki_secret_key`, `seaweedfs_s3_tempo_secret_key`)으로만 주입한다. 두 bucket collection은 Restic state set에서 제외한다. 보존 기간이 짧은 telemetry라 손실 시 복원하지 않고 새로 수집하며, 위 보존 기간은 백업이 아니라 각 서비스 설정으로 지킨다. 이 제외는 telemetry 이력에만 적용되며, tracked config·provisioning, Prometheus TSDB, Grafana `grafana-data` SQLite state, Gatus `gatus-data` SQLite history 같은 운영 설정·상태를 backup에서 빼는 근거가 아니다([POL-0021](../10.platform-and-backup/0021-backup-and-restore.md)).

수집 경로는 Alloy 하나로 단일화되어 있지 않다. Alloy는 Docker log, OTLP trace, pprof target과 HOME의 인증 OTLP receiver를 담당하고, Prometheus는 exporter·service·Alloy self-metrics를 직접 scrape하며, Traefik은 trace를 Tempo로 직접 보낸다. Grafana와 Gatus의 observability SQLite는 각 서비스 volume에 두며 workspace memory나 Wiki DB 같은 다른 SQLite 저장소와 합치지 않는다.

Prometheus는 시간·크기 override가 없어 선언 릴리스의 15d 기본값을 따른다. 이는 실제 보존 이력을 관찰한 결과가 아니다. Pyroscope는 `retention_period: 168h`를 선언하지만 삭제는 block 단위·유예 이후이며 backup/archive가 아니다. Pushgateway는 process restart 때 metric을 잃는다. 어느 것도 승인된 backup/archive를 대신하지 않는다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

- Retention, archive, resource cap 예외는 사용자 승인과 관련 plan/task
  evidence가 있을 때만 허용한다.
- 긴급 장애 대응으로 임시 보관 또는 삭제 정책을 조정한 경우, 변경 후
  incident 또는 task evidence에 원인, 범위, rollback 상태를 기록한다.

###### Approval and Review
<!-- core-payload-level:4 -->

- 서비스 storage, retention, resource cap, SeaweedFS bucket, dashboard provisioning
  config가 변경될 때 검토한다.
- 정기 검토는 분기마다 수행한다.

#### Enforcement

##### Mechanisms

- Loki retention config:
  `rg -n 'retention_enabled: true|retention_period: 168h' infra/06-observability/loki/config/loki-config.yaml`
- Tempo 필수값 점검(두 줄이 출력되어야 하며 이는 선언 확인일 뿐 실제 삭제 증거가 아니다):
  `rg -n 'block_retention: 24h|compacted_block_retention: 1h' infra/06-observability/tempo/config/tempo.yaml`
- Pyroscope 필수값 점검(`retention_period: 168h`가 출력되어야 정상):
  `rg -n 'retention_period' infra/06-observability/pyroscope/config/pyroscope.yaml`
- Documentation contracts:
  원격 PR public `changed` 검사 ([quality policy](../../../00.workspace/04.quality/validation-routing.md#canonical-delivery-phase-matrix))

##### Limits

정책 본문이 이름 붙인 검사로 강제하는 규칙은 일부이며 아래 항목은 기계적으로 강제되지 않는다.

- 보존 기준: `POL-0048-R1`, `POL-0048-R4`, `POL-0048-R6`, `POL-0048-R7`는 이름 붙은 검사가 지정되지 않았다.
- 금지 행위: `POL-0048-R8`, `POL-0048-R11`, `POL-0048-R12`, `POL-0048-R13`는 이름 붙은 검사가 지정되지 않았다.
- 변경 절차: `POL-0048-R9`, `POL-0048-R10`는 승인/검토 등 수동 절차에 의존한다.
- 구현/복구 결함: `POL-0048-R14`, `POL-0048-R15`, `POL-0048-R16`, `POL-0048-R17`, `POL-0048-R18`, `POL-0048-R19`는 이름 붙은 검사가 지정되지 않았다.
- 정책은 보존 설정 문자열 점검만 이름 붙여 두며 실제 삭제 동작은 증명하지 않는다고 명시한다.
- Tempo 필수값은 `tempo.yaml`에 선언되어 있으나 실제 만료·삭제는 관찰되지 않았다. Loki marker 위치 결함은 열려 있다.

#### Ownership

##### Owner

책임 소유자는 **@buenhyden**이다. 예외·통제 변경에는 기존 범위별 승인 기록이 필요하며 문서 수정은 승인 근거가 아니다. 통제 실패나 복구 증거 누락은 수용을 중단하고 정제된 증거로 에스컬레이션한다.

##### Review Triggers

- Subject peers: 없음. 번호 `0048`을 공유하는 Guide나 Runbook은 없다.

- [Operations index](../../README.md)
- [Observability policy index](../../README.md)
- [Prometheus policy](0045-prometheus.md)
- [Loki policy](0043-loki.md)
- [Tempo policy](0049-tempo.md)
- [Pyroscope policy](0047-pyroscope.md)
- [Loki guide](../../01.guides/07.observability/0043-loki.md)
- [Tempo runbook](../../03.runbooks/07.observability/0049-tempo.md)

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
