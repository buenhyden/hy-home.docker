---
title: "Tempo Readiness and Recovery Runbook"
version: "2.0.2"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "RUN-0049"
parent_ids:
- "GDE-0049"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Tempo Readiness and Recovery Runbook

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the runbook payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Trigger and Scope

##### Trigger

이 런북은 Tempo 장애 대응 절차를 정의한다. 범위는 준비 상태, OTLP 수집, SeaweedFS S3 저장, metrics generator, WAL 증상 진단과 재시작이다. 데이터 손실 가능성이 있는 WAL·bucket 조치는 별도 승인으로 격리한다.

- Grafana Tempo datasource에서 최근 trace가 검색되지 않을 때.
- Alloy는 trace를 수신하지만 Tempo에 trace가 도착하지 않는다고 의심될 때.
- Tempo log에 S3, bucket, access denied, compaction, WAL 관련 오류가 보일 때.
- Service graph or span metrics가 Prometheus/Grafana에서 보이지 않을 때.
- Config 변경 후 readiness, route, storage, remote write evidence가 필요할 때.

##### Targets

- Declared parent: [Tempo Usage Guide](../../01.guides/07.observability/0049-tempo.md) (`GDE-0049`)
- Governing authority: [Observability optimization hardening policy](../../02.policies/07.observability/0044-observability-optimization-hardening.md)
- Subject peers: [Guide](../../01.guides/07.observability/0049-tempo.md) (`GDE-0049`), [Policy](../../02.policies/07.observability/0049-tempo.md) (`POL-0049`)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/07.observability/0049-tempo.md)
- [Operations policy](../../02.policies/07.observability/0049-tempo.md)

#### Preflight

##### Authority

승인·접근 조건은 아래 항목을 따른다.

###### Execution Boundary
<!-- core-payload-level:4 -->

저장소 root에서 아래의 정확한 service/profile과 기존 container를 선택한다. 변경 전에 승인 대상, source/image, 선행 readiness, 필요한 운영 권한과 부작용 범위를 확인한다. `up`은 dependency/provisioning job을 만들 수 있고 profile은 격리가 아니다. 진단은 기존 container의 `exec`를 사용하고 단순 조회를 위해 client/provisioner를 띄우지 않는다. 재시작은 요청 중단·memory/queue 손실·부작용 반복을 일으킬 수 있으므로 대상 drain/backup 조건을 먼저 충족한다. `restart`는 바뀐 Compose 설정이나 교체된 secret bind를 불러오지 않는다.

Log를 보존하기 전에 payload·credential·header/cookie·private path를 제거하고 명령·시각·상태·제한된 시험 증거만 남긴다.  Config rollback은 data/schema 복구가 아니다. 전체 기동·중지는 [cold-start Runbook](../01.common/0098-cold-start-and-reboot.md)의 대상 선택·의존성 확인 절차를 사용한다. 공통 절차는 [백업](../10.platform-and-backup/0021-backup-and-restore.md), [image 변경](../10.platform-and-backup/0086-dependency-version-management.md), [시크릿](../04.security-and-secrets/0085-openbao.md), [계정](../03.identity-and-access/0014-keycloak.md), [gateway·인증서](../02.gateway-and-networking/0013-traefik.md)가 소유한다. 대상이 실제 사용하는 자격 증명·상태에만 적용하며 secret 값은 증거로 요구하지 않는다.

##### Environment

- [ ] `tempo` service, `tempo` container, and `tempo-data` volume 상태를 확인한다.
- [ ] Secret values를 열람하지 않는다. `seaweedfs_s3_tempo_secret_key` ID만 evidence에 기록한다.
- [ ] 문제 유형을 readiness, ingestion, storage, metrics generator, query, WAL symptom 중 하나로 분류한다.

###### Service lifecycle prerequisites
<!-- core-payload-level:4 -->

`tempo` 최초 기동의 `seaweedfs-buckets` 완료 의존성은 bucket provision을 실행할 수 있다. Bucket·정책·secret 준비는 RUN-0024가 소유한다. Monolithic 구성에는 Kafka를 추가하지 않는다. retention은 `tempo.yaml`에 선언되어 있으나 실제 삭제는 검증되지 않았으므로 수용 완료로 표시하지 않고, 입력을 중지하고 WAL·object store 복구 시점이 일치하는지 확인한 뒤 변경을 승인한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Diagnosis and steps: service 상태, ready endpoint, 최근 로그 캡처 | `/ready`가 성공 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | Diagnosis and steps: Compose 및 config boundary가 policy와 일치하는지 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 3 | Diagnosis and steps: Alloy exporter가 Tempo endpoint를 가리키는지 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | Diagnosis and steps: storage / secret 증상의 로그 문구와 bucket/config boundary만 캡처 | `tempo-bucket`, SeaweedFS endpoint, secret reference boundary가 policy와 일치 | Secret value를 출력하지 않고 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | Diagnosis and steps: metrics generator 실패 시 `remote_write` endpoint와 Prometheus readiness 확인 | Prometheus remote write와 Grafana dashboard timestamp가 갱신됨 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 6 | Diagnosis and steps: ready/ingestion이 config와 맞지만 회복되지 않으면 Tempo 재시작 (필요 시 Alloy 함께) | Grafana Tempo datasource에서 최근 trace가 조회됨 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 7 | Diagnosis and steps: WAL / local-block corruption 의심 시 삭제 없이 evidence만 수집 | 문서에 기록 없음 | WAL 삭제, bucket mutation, retention 변경, secret rotation이 필요해 보이면 중단하고 @buenhyden approval을 받음 |

실행 절차는 아래 항목을 따른다.

###### Diagnosis and steps
<!-- core-payload-level:4 -->

1. 현재 service 상태, ready endpoint, 최근 로그를 캡처한다.

   ```bash
   docker compose --profile obs ps tempo
   docker logs --tail=200 tempo
   docker exec tempo wget --no-verbose --tries=1 --spider http://localhost:3200/ready
   ```

2. Compose and config boundary가 policy와 일치하는지 확인한다.

   ```bash
   rg -n 'service: template-stateful-high|image: hy/tempo:|container_name: tempo|user: .10001:10001.|tempo-data|TEMPO_PORT|seaweedfs_s3_tempo_secret_key|tempo.middlewares' infra/06-observability/docker-compose.yml
   rg -n 'endpoint: 0.0.0.0:4317|endpoint: 0.0.0.0:4318|metrics_generator:|remote_write:|url: http://prometheus:9090/api/v1/write|bucket: tempo-bucket|endpoint: seaweedfs-s3:8333|secret_key: \$\{S3_SECRET_KEY\}' infra/06-observability/tempo/config/tempo.yaml
   ```

3. Alloy exporter가 Tempo endpoint를 가리키는지 확인한다.

   ```bash
   rg -n 'otelcol.exporter.otlp "tempo"|endpoint = "tempo:4317"|traces +=? \[otelcol.exporter.otlp.tempo.input\]' infra/06-observability/alloy/config/config.alloy infra/06-observability/alloy/config/config.home.alloy
   ```

4. Storage or secret symptom은 로그 문구와 bucket/config boundary만 캡처한다. Secret value를 출력하지 않는다.

   ```bash
   docker logs --tail=500 tempo | grep -Ei 's3|bucket|tempo-bucket|seaweedfs|access denied|secret|wal|compact|block'
   ```

5. Metrics generator failure가 의심되면 Tempo config의 `remote_write` endpoint와 Prometheus readiness를 확인한다.

   ```bash
   rg -n 'metrics_generator:|span_metrics:|service_graphs:|remote_write:|url: http://prometheus:9090/api/v1/write' infra/06-observability/tempo/config/tempo.yaml
   docker exec prometheus wget -qO- http://localhost:9090/-/healthy
   ```

6. Readiness or ingestion state가 config와 맞지만 회복되지 않으면 Tempo를 재시작한다. Alloy exporter state도 함께 의심될 때만 Alloy를 같이 재시작한다.

   ```bash
   docker compose --profile obs restart tempo
   docker compose --profile obs restart tempo alloy
   ```

7. WAL corruption or local-block corruption이 의심되면 삭제하지 말고 evidence만 수집한다.

   ```bash
   docker logs --tail=500 tempo | grep -Ei 'wal|corrupt|local block|compactor|failed to replay'
   rg -n 'tempo-data|/var/tempo|tempo-bucket' infra/06-observability/docker-compose.yml infra/06-observability/tempo/config/tempo.yaml
   ```

   이 런북은 WAL 삭제, bucket mutation, or volume file mutation을 검증된 복구 절차로 제공하지 않는다. 데이터 손실 가능성이 있는 조치는 별도 incident/task approval과 backup evidence가 필요하다.

###### Retention and LAN exposure
<!-- core-payload-level:4 -->

Retention gap과 Tempo HTTP `3200`의 LAN 게시 예외는 [POL-0049](../../02.policies/07.observability/0049-tempo.md#retention-enforcement-gap)가 소유하며, 이 런북은 그 경계를 바꾸지 않는다. Bucket/receiver에 일치한 `rg`를 retention 검증으로 보지 않는다. 노출 확대나 재바인딩은 통합 소유자와 조정한 별도 승인 변경이다.

##### Stop Conditions

- [ ] WAL deletion, bucket mutation, retention change, or secret rotation이 필요해 보이면 중단하고 repository owner @buenhyden approval을 받는다.

예상 밖 출력, backup 누락, dependency 실패나 승인되지 않은 부작용이면 중단하고 @buenhyden에게 넘긴다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

- [ ] `docker exec tempo wget --no-verbose --tries=1 --spider http://localhost:3200/ready`가 성공한다.
- [ ] Grafana Tempo datasource에서 최근 trace가 조회된다.
- [ ] Service graph or span metrics가 필요한 경우 Prometheus remote write와 Grafana dashboard timestamp가 갱신된다.
- [ ] Storage symptom이면 `tempo-bucket`, SeaweedFS endpoint, secret reference boundary가 policy와 일치한다.
- [ ] 문서 또는 config만 바꾼 경우 관련 repository validation을 실행하고 evidence에 기록한다.

###### Evidence
<!-- core-payload-level:4 -->

- 실행한 명령, timestamp, operator or agent action을 기록한다.
- Secret values는 기록하지 않는다.
- Trace ingestion 장애는 Alloy exporter check, Tempo ready state, Grafana datasource result를 함께 기록한다.
- Storage/WAL symptom은 로그 발췌, `tempo-data` volume 경계, approval state를 기록한다.

###### Evidence sources
<!-- core-payload-level:4 -->

- **Logs**: `docker logs --tail=200 tempo`
- **Health**: Tempo `/ready`, Grafana Tempo datasource, Grafana service graph dashboards
- **Config**: `tempo.yaml`, Alloy Tempo exporter, Prometheus `/-/healthy`
- **Storage**: `tempo-bucket` 경계와 SeaweedFS endpoint `seaweedfs-s3:8333`, `tempo-data` volume
- **Evidence to Capture**: 실패 증상, secret을 제거한 로그, 영향받은 경로·endpoint, 재시작 시각, 최종 복구 또는 보고 상태

##### Unverified Conditions

이 런북에서 아직 관찰되었다고 기록되지 않은 항목과, 이를 확인할 관찰은 다음과 같다.

- Tempo(및 Alloy) 재시작(6단계): 이 문서에는 실행 결과가 기록되어 있지 않다. `/ready` 성공과 Grafana Tempo datasource의 최근 trace 조회로 확인한다.
- metrics generator의 Prometheus remote write(5단계): 필요한 경우에만 해당하며 결과가 기록되어 있지 않다. Grafana dashboard timestamp 갱신으로 확인한다.
- WAL / local-block corruption 복구: 검증된 복구 절차를 제공하지 않으며 별도 incident/task approval과 backup evidence가 필요하다.
- Retention 적용 및 Tempo HTTP `3200`의 LAN 게시 예외: POL-0049가 소유하는 경계이며 이 문서에는 관찰 결과가 기록되어 있지 않다.

#### Escalation

##### Next Owner

verification이 실패하거나, secret exposure risk가 보이거나, destructive data change가 필요하거나, WAL/bucket/object mutation이 필요하거나, 관찰된 상태가 예상 절차와 다르면 repository owner @buenhyden에게 escalation한다. 캡처한 evidence, 시도한 step, 현재 rollback/recovery 상태를 함께 제공한다.

##### Recovery or Forward Repair

이 런북에 명시된 validation, restart, and Git-managed config rollback만 사용한다. 데이터 손실 가능성이 있는 WAL, bucket, object, retention 조치는 검증된 안전 복구 절차가 아니므로 Escalation으로 이동한다.

###### Safe rollback
<!-- core-payload-level:4 -->

- Git-managed `tempo.yaml`, Alloy exporter, or Compose 변경이 원인이면 직전 Git diff 단위로 되돌리고 readiness를 다시 확인한다.
- Runtime restart는 `obs` profile compose 명령만 사용한다.
- WAL deletion, bucket deletion, object mutation, retention change, or secret rotation은 이 런북의 안전 롤백 범위를 벗어난다.

###### Planned isolated restore rehearsal
<!-- core-payload-level:4 -->

**project 이름만 바꾸어서는 실행할 수 없다.** rehearsal 전에 고정된 container-name,
host port, bind-path, external-network와 route의 충돌을 제거하고 운영 환경으로의
알림 전송과 workflow egress를 차단하는 별도 Compose 정의와 storage 구성을 승인받는다.
이 격리 구성과 해당 subject의 backup 계약을 검토하기 전까지 계획은 NOT_RUN으로
유지한다. 임시 project에 운영 volume을 연결하거나 credential을 복사하지 않는다.

상태: **계획됨, 미실행**. 이 계획은 별도 승인으로 일관된 bucket과 WAL 상태를
확보한 경우에만 적용한다. [HOME 백업 정책](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)은
`tempo-bucket` collection을 일일 Restic snapshot에서 제외한다. 손실된 trace 이력은
그 snapshot에서 복원할 수 없으며 서비스 복구 뒤 새 trace를 수집한다.

1. image/config digest, block/WAL 시간 범위, tenant/trace 기준값, bucket 목록, local-state identity와 checksum을 기록한다. Alloy/producer의 trace 입력을 일시 중단하고, 일관된 `tempo-bucket` snapshot과 정지 상태의 `tempo-data` 복사본을 함께 확보하도록 조율한다.
2. test credential을 사용하고 운영 route가 없는 별도 project/network의 새 bucket/prefix와 local path에 복구한다.
3. Tempo를 시작하고 readiness/WAL replay를 검증한다. 과거 trace를 조회하고 격리된 Alloy를 통해 새 label을 붙인 trace를 전송·조회한 뒤 Grafana와 metrics-generator 동작을 검증한다.
4. 불일치가 있으면 격리된 project를 중지하고 evidence를 보존한다. 수정하지 않은 object/local backup으로 돌아간다. 운영 bucket/path/route 교체는 별도로 승인받는다.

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
