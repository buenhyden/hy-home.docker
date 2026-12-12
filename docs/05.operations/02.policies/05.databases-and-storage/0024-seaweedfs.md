---
title: "SeaweedFS Operations Policy"
version: "2.2.0"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "POL-0024"
parent_ids:
- "REQ-0004"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# SeaweedFS Operations Policy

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

이 정책은 현재 소스 구성을 데이터 보호, 보안, 리소스, 생명주기와 독립적으로 검증 가능한
운영 통제에 묶는다.

###### Authority
<!-- core-payload-level:4 -->

- Runtime source: [SeaweedFS Compose](../../../../infra/04-data/seaweedfs/docker-compose.yml).
- Artifact: `POL-0024`; parent: `AD-0004`.
- Runtime 권한은 연결된 Compose/소스 파일에 남아 있으며, 정확한 pin도 그곳에 있다.

##### Applies To

SeaweedFS는 S3 object store이며 SPEC-0180 S07에서 MinIO를 대체했다. HOME 대상이다.
S3 consumer를 선택하는 모든 profile(`storage`, `obs`, `logs`, `tracing`,
`mlops`, `data-science`, `lakehouse`)은 4개 서비스와 `seaweedfs-buckets`도 함께
선택하며, `seaweedfs`와 `storage-seaweedfs` profile도 마찬가지다. root `lakehouse`는 SeaweedFS만
선택하고, `seaweedfs-table-bucket`은 SPEC-0262에서 독립 LAB `labs/lakehouse/docker-compose.yml`로 옮겨졌다. Terrakube는 독립 LAB(`labs/terrakube/`)으로 이동했고 HOME SeaweedFS를 쓰지 않는다.

###### Exclusions
<!-- core-payload-level:4 -->

애플리케이션 인증 연동은 이 정책이 아니라 [POL-0079](../03.identity-and-access/0079-application-auth-integration.md)가 정한다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0024-R1 | 항상 | 필수: master(`-mdir=/data`)/volume(`-dir=/data`)/filer 내장 leveldb2 store(`/data/filerldb2`)는 각각 `${DEFAULT_DATA_DIR}/seaweedfs` 아래 bind volume을 갖는다 | none | none |
| POL-0024-R2 | 영속 경로 확인 | 필수: rehearsal이 파일이 실제로 그 위치에 있는지 확인한다(`/data` mount만으로는 경로를 증명하지 못한다) | none | none |
| POL-0024-R3 | `seaweedfs-s3` 시작 | 필수: secret으로 구성된 명시적 identity(admin: `SEAWEEDFS_S3_ADMIN_ACCESS_KEY`와 STRG-010)로만 시작한다 | none | none |
| POL-0024-R4 | 항상 | 금지: anonymous 접근 허용 | none | none |
| POL-0024-R5 | S07에서 consumer 추가 | 필수: `config/s3-identities.conf`에 자신의 bucket(loki/tempo/mlflow/lakehouse)으로 범위가 한정된 identity를 둔다 | none | none |
| POL-0024-R6 | 항상 | 금지: consumer의 admin 사용 | none | none |
| POL-0024-R7 | 항상 | 금지: `anonymous` identity 정의 | none | none |
| POL-0024-R8 | bucket 생성 | 필수: bucket은 consumer가 아니라 `seaweedfs-buckets`가 생성한다 | none | none |
| POL-0024-R9 | volume/filer HTTP 읽기/쓰기 | 필수: STRG-008과 STRG-009로 서명된 JWT를 요구한다 | `tests.validation.test_compose_baseline_gates.SeaweedfsRehearsalTests` | none |
| POL-0024-R10 | 항상 | 금지: master와 filer의 Traefik route | none | none |
| POL-0024-R11 | gRPC port | 필수: SeaweedFS 전용 CA(`infra/04-data/seaweedfs/bin/gen-grpc-certs.sh`)로 mutual TLS를 사용한다 | `tests.validation.test_compose_baseline_gates.SeaweedfsRehearsalTests` | none |
| POL-0024-R12 | CA 발급 후 | 필수: CA key를 폐기한다 | none | none |
| POL-0024-R13 | S3 전송 | 필수: `object_net`에서 SigV4 서명을 사용한 plain HTTP를 쓰고 host client에는 Traefik을 통한 HTTPS를 제공한다 | none | none |
| POL-0024-R14 | network 배치 | 필수: master/volume/filer는 `seaweed_internal`(internal)과 `seaweedfs_metrics_net`(internal, host 주소 없음)에만 둔다 | none | none |
| POL-0024-R15 | `seaweedfs_metrics_net` 구성 | 필수: 이 망의 다른 구성원은 Prometheus뿐이다 | none | none |
| POL-0024-R16 | master `/dir/assign`/`/col/delete` | 필수: 이 두 network의 구성원만 접근하게 하고 Prometheus도 신뢰 경계 안에 둔다 | none | none |
| POL-0024-R17 | 항상 | 필수: Lance listener와 내장 IAM API를 끈다 | none | none |
| POL-0024-R18 | Iceberg REST catalog | 필수: `object_net`에서만 접근 가능하게 하고 route/host port를 두지 않는다 | none | none |
| POL-0024-R19 | Iceberg 격리 | 필수: 별도 source 변경과 network별 부정 접근 검증으로 격리한다(단순 `expose` 제거로는 격리되지 않는다) | none | none |
| POL-0024-R20 | S3 router | 필수: `s3.${DEFAULT_URL}`는 `gateway-standard-chain@file`만 쓰고 인증은 SigV4 identity가 맡는다 | none | none |
| POL-0024-R21 | table bucket | 필수: table bucket은 `lakehouse` 하나뿐이며 admin이 소유한다 | none | none |
| POL-0024-R22 | table bucket policy | 필수: `lakehouse` identity에 catalog와 table action만 부여한다 | none | none |
| POL-0024-R23 | table bucket policy | 금지: `lakehouse` identity에 policy 변경이나 bucket 삭제 권한 부여 | none | none |
| POL-0024-R24 | LAB이 S3/catalog를 LAB network/host port/route에 게시 | 필수: 소유자의 별도 승인을 받는다 | 수동 | none |
| POL-0024-R25 | S3 metrics | 필수: `9327` metrics listener를 `-metricsIp=10.250.41.2`로 internal 네트워크 `seaweedfs_s3_metrics_net`의 고정 주소에만 바인딩한다 | none | none |
| POL-0024-R26 | S3 metrics | 금지: S3 metrics listener 게시와 Traefik route | none | none |
| POL-0024-R27 | `seaweedfs_s3_metrics_net` 구성 | 필수: 이 망의 구성원은 S3/Prometheus/Alloy뿐이다 | none | none |
| POL-0024-R28 | 수집 | 필수: Prometheus가 job `seaweedfs-s3`와 `seaweedfs_metrics_net`으로 `seaweedfs-master`/`seaweedfs-volume`/`seaweedfs-filer`(9324/9325/9326)를 수집한다 | none | none |
| POL-0024-R29 | 알림 | 필수: `SeaweedFSS3Down`/`SeaweedFSNodeMetricsDown`/`SeaweedFSDataDiskLow`를 `alert_rules.local.datastores.yml`에 둔다 | none | none |
| POL-0024-R30 | `DEFAULT_MOUNT_VOLUME_PATH` 이동 시 | 필수: disk rule의 data-disk node-exporter mountpoint를 함께 갱신한다 | 수동 | none |
| POL-0024-R31 | data disk 여유 공간 20 GiB 미만 | 필수: volume server가 쓰기를 중단한다(`-minFreeSpace`, POL-0035) | none | none |
| POL-0024-R32 | 항상 | 필수: replication을 `000`으로 둔다(동일 host replica는 host 가용성이 아니다) | none | none |
| POL-0024-R33 | 일일 백업 | 필수: RUN-0021 orchestrator가 vacuum을 멈추고 `fs.meta.save`로 filer metadata를 저장하며 Restic이 volume과 master tree를 읽게 하고 종료 시 vacuum을 다시 활성화한다 | none | none |
| POL-0024-R34 | 복원 | 필수: `volume.fsck`로 확인한다 | none | none |
| POL-0024-R35 | 세트 보관 | 필수: 다른 물리 디스크의 암호화된 Restic state repository에 5 GiB 예산(POL-0021) 안에서 보관한다 | none | none |
| POL-0024-R36 | 보관 기간 | 필수: 일일 세트 30일, 주간 세트 90일 보관한다 | none | none |
| POL-0024-R37 | 목표 | 필수: RPO 24시간/RTO 8시간을 목표로 한다 | none | none |
| POL-0024-R38 | 복원 | 필수: 동일 버전의 빈 대상으로 복원한다 | none | none |
| POL-0024-R39 | 복원 | 필수: volume과 master tree를 제자리에 두고 filer store를 비운 뒤 `fs.meta.load`를 실행하고 S3 읽기를 확인한다 | none | none |
| POL-0024-R40 | HOME cutover/삭제/state 재사용 | 필수: 별도 승인을 받는다 | 수동 | none |
| POL-0024-R41 | image 갱신 | 필수: 공식 release와 license를 검토한다 | 수동 | none |
| POL-0024-R42 | image 갱신 | 필수: 통과한 `SeaweedfsRehearsalTests` 실행을 갖춘다 | `tests.validation.test_compose_baseline_gates.SeaweedfsRehearsalTests` | none |
| POL-0024-R43 | identity/key/certificate 교체 | 필수: 모든 구성 요소를 재시작하고 승인을 받는다 | 수동 | none |
| POL-0024-R44 | 새 consumer identity | 필수: 해당 consumer의 cutover와 같은 change에서 추가한다 | none | none |
| POL-0024-R45 | root 구성 검증 | 필수: `docker compose --env-file .env.example --profile seaweedfs config --quiet`로 root 구성을 정적 검증한다 | `docker compose --env-file .env.example --profile seaweedfs config --quiet` | none |
| POL-0024-R46 | 승격/cutover 전 | 필수: application 수준 acceptance를 갖춘 isolated compatible restore를 요구한다 | none | none |
| POL-0024-R47 | 항상 | 필수: 검증되지 않은 runtime 속성을 명시적으로 기록한다 | none | none |
| POL-0024-R48 | `seaweedfs-table-bucket` | 필수: `POL-0094`가 적용된다 | none | none |
| POL-0024-R49 | 적용 identity 변경/운영 | 필수: 문서의 정적 검증과 runtime 운영 승인을 분리한다 | none | none |
| POL-0024-R50 | service image/profile/port/secret/mount, DDL·init, capacity 또는 backup 범위 변경 시 | 필수: 이 Policy와 linked Guide/Runbook을 함께 검토한다 | 수동 | none |
| POL-0024-R51 | engine secret/certificate | 필수: 이 subject의 credential 계약을 따른다 | none | none |
| POL-0024-R52 | 앱 인증 연동 | 필수: 적용되는 `POL-0079`의 통제를 따른다 | none | none |
| POL-0024-R53 | source 반영/재기동 | 필수: `POL-0006`의 적용 통제를 따른다 | none | none |
| POL-0024-R54 | 보존/삭제 | 필수: `POL-0021`의 적용 통제를 따른다 | none | none |
| POL-0024-R55 | exporter/stateless job | 필수: 설정·credential과 그 작업이 변경하는 upstream state를 통제 대상에서 제외하지 않고 포함한다 | none | none |
| POL-0024-R56 | 소유 artifact·복구 지점·expiry가 불명확할 때 | 필수: 삭제/재생성을 중단한다 | none | none |
| POL-0024-R57 | 항상 | 금지: 기존 Exceptions 외의 새 예외를 승인된 것으로 간주 | none | none |
| POL-0024-R58 | Loki·Tempo object 저장 | 필수: 각자 `loki-bucket`·`tempo-bucket`과 그 bucket만 허용된 identity(`seaweedfs_s3_loki_secret_key`·`seaweedfs_s3_tempo_secret_key`, Docker Secret 주입)를 쓴다 | none | none |
| POL-0024-R59 | telemetry collection backup | 필수: Restic state set에서는 `loki-bucket`·`tempo-bucket` collection volume file만 제외하고 나머지 volume·master tree와 filer metadata export는 계속 백업한다 | none | none |
| POL-0024-R60 | telemetry 제외 | 금지: 운영 state 전체의 backup 제외나 telemetry 수집 흐름 변경으로 확대 해석한다 | none | none |

- **영속 세트.** Master(`-mdir=/data`), volume(`-dir=/data`)과 filer의 내장
  leveldb2 store(`/data/filerldb2`)는 각각 `${DEFAULT_DATA_DIR}/seaweedfs` 아래
  bind volume을 갖는다. 내장 store를 외부 database 대신 선택한 이유는 시작이나
  복구 의존성을 추가하지 않고 filer metadata export가 이식 가능한 형태이기
  때문이다. `/data` mount만으로는 경로를 증명하지 못하며, rehearsal이 파일이
  실제로 그 위치에 있는지 확인한다.
- **S3 identity.** `seaweedfs-s3`는 secret으로 구성된 명시적 identity(admin:
  `SEAWEEDFS_S3_ADMIN_ACCESS_KEY`와 STRG-010)로만 시작한다. Identity 구성은 scoped 인증을 요구하며 anonymous 접근은 허용하지 않는다. S07에서 추가된 모든 consumer는
  `config/s3-identities.conf`에 자신의 bucket(loki, tempo, mlflow,
  lakehouse)으로 범위가 한정된 identity를 갖는다. 어떤 consumer도 admin을 쓰지
  않으며, `anonymous` identity는 정의하지 않는다(Nginx `/cdn/`과 `cdn-bucket`은 2026-11-10에 퇴역). Bucket은 consumer가
  아니라 `seaweedfs-buckets`가 생성한다.
- **IAM 우회 금지.** Volume과 filer HTTP는 읽기/쓰기 모두 STRG-008과 STRG-009로
  서명된 JWT를 요구한다. S3 route만 있고 master와 filer에는 Traefik route가
  없다.
- **내부 전송.** 모든 gRPC port는 SeaweedFS 전용 CA(`infra/04-data/seaweedfs/bin/gen-grpc-certs.sh`; CA
  key는 발급 후 폐기)로 mutual TLS를 사용한다. S3는 `object_net`에서 SigV4
  서명을 사용한 plain HTTP이며, host client에는 Traefik을 통한 HTTPS를
  제공한다. Master, volume, filer는 `seaweed_internal`(internal)과 지표 수집 전용
  `seaweedfs_metrics_net`(internal, host 주소 없음)에만 있으며, 후자의 다른 구성원은
  Prometheus뿐이다. Master의 인증되지 않은 `/dir/assign`과 `/col/delete`에는 이 두
  network의 구성원만 접근할 수 있으므로 Prometheus도 신뢰 경계 안에 둔다.
- **최소 노출면.** Lance listener와 내장 IAM API는 꺼져 있다. Iceberg REST
  catalog는 `object_net`에서만 접근 가능해야 하며 route/host port를 두지 않는다. **현재 구현 미준수**: `seaweedfs-s3`의 Iceberg listener는 `0.0.0.0:8181`로 edge_net/seaweed_internal/object_net 모두에서 도달 가능하다. host port와 catalog router는 없다. S3 router `s3.${DEFAULT_URL}`는 `gateway-standard-chain@file`만 쓰고 인증은 SigV4 identity가 맡는다. 단순 `expose` 제거로 격리되지 않으며 별도 source 변경과 network별 부정 접근 검증이 필요하다. 예외는 승인되지 않았다. 2026-11-28부터 GHSA-25hp-4mw7-9c75(수정 release 없음, 익명 S3 Tables·Iceberg·Lance 관리 접근)로 listener를 껐다(`-port.iceberg=0`). 다시 켜려면 수정된 SeaweedFS와 이 `object_net` 한정 통제를 먼저 충족해야 한다. 동일 identity(SigV4)를 사용한다. Table bucket은 `lakehouse`
  하나뿐이며 admin이 소유한다. 해당 policy는 `lakehouse` identity에 catalog와
  table action만 부여한다(policy 변경이나 bucket 삭제는 불가). Run마다
  lakehouse LAB의 `seaweedfs-table-bucket`이 이를 재작성하므로 수동 편집한 policy는 유지되지
  않는다. LAB은 HOME network에 합류하지 않으므로, 이 작업이나 LAB 엔진을 위해 S3·catalog를 LAB
  network·host port·route에 게시하는 것은 소유자의 별도 승인 대상이다(SPEC-0262 미결정 항목).
- **Metrics.** `seaweedfs-s3`는 `9327`에서 metrics를 제공하며 Prometheus가
  job `seaweedfs-s3`로 수집한다. Listener는 게시되지 않고 Traefik route도
  없으며, `-metricsIp=10.250.41.2`로 internal 네트워크
  `seaweedfs_s3_metrics_net`의 고정 주소에만 바인딩된다. 이 네트워크의 구성원은
  S3, Prometheus, Alloy뿐이므로 `edge_net` 서비스는 접근할 수 없다. Master, volume, filer는
  각각 `9324`, `9325`, `9326`에서 metrics를 제공하고 Prometheus가
  `seaweedfs_metrics_net`으로 job `seaweedfs-master`·`seaweedfs-volume`·
  `seaweedfs-filer`를 수집한다. `SeaweedFSS3Down`, `SeaweedFSNodeMetricsDown`과 `SeaweedFSDataDiskLow`는
  `alert_rules.local.datastores.yml`에 있다. Disk rule은 data-disk 파일시스템의
  node-exporter mountpoint를 고정하며, `DEFAULT_MOUNT_VOLUME_PATH`가 이동하면
  함께 갱신해야 한다.
- **용량.** Volume server는 data disk의 여유 공간이 20 GiB 아래로 내려가면
  쓰기를 중단한다(`-minFreeSpace`, POL-0035). 동일 host replica는 host
  가용성이 아니므로 replication은 `000`이다.

###### Backup and restore
<!-- core-payload-level:4 -->

일일 orchestrator(RUN-0021)는 vacuum을 멈추고 `fs.meta.save`로 filer metadata를
저장한 뒤, Restic이 volume과 master tree를 읽게 하고 종료 시 vacuum을 다시
활성화한다. Needle은 append-only이므로 metadata export 이전에 작성된 객체는
온전히 복원된다. Restic이 volume 파일을 읽는 동안 덮어쓰거나 삭제된 객체는
누락으로 복원될 수 있고, data 파일 이후 복사된 volume index는 그 끝을 넘어선
needle을 나열할 수 있다(복원 시 `volume.fsck`로 확인). 따라서 recovery point는
export 시각에서 Restic 창 안에서 변경된 객체를 뺀 시점이다. 세트는 다른
물리 디스크의 암호화된 Restic state repository에 `BACKUP_STATE_MAX_GIB`(8 GiB) 예산(POL-0021) 안에서
보관된다. 일일 세트는 30일, 주간 세트는 90일 보관한다. 목표는 RPO 24시간,
RTO 8시간이며, isolated rehearsal은 HOME 타이밍이 아니라 방법을 증명한다.

동일 버전의 빈 대상으로 복원한다. Volume과 master tree를 제자리에 두고, filer
store를 비운 뒤 `fs.meta.load`를 실행하고 S3 읽기를 확인한다. HOME에서의
cutover, 삭제, state 재사용은 별도 승인이 필요하다.

Loki와 Tempo는 이 공유 S3에 각자의 bucket(`loki-bucket`, `tempo-bucket`)과 그 bucket만 허용된
identity를 쓰며, credential은 Docker Secret으로 주입된다. 이 telemetry는 다시 수집할 수 있으므로
Restic state set은 두 collection의 volume file(`loki-bucket_*`, `tempo-bucket_*`)만 제외한다. 다른
bucket, master tree, filer metadata export는 그대로 백업한다. 이 제외는 운영 state 전체의 backup 제외가
아니며 수집 흐름도 바꾸지 않는다. Alloy가 OTLP와 log를 모으지만 Prometheus의 직접 scrape도 그대로다.
SeaweedFS가 멈추면 log·trace 수집이 멈춘다.

###### Change policy
<!-- core-payload-level:4 -->

Image 갱신에는 공식 release와 license 검토, 통과한 `SeaweedfsRehearsalTests`
실행이 필요하다. Identity, key, certificate 교체는 모든 구성 요소를 재시작하며
승인이 필요하다. 새 consumer identity는 해당 consumer의 cutover와 같은
change에서 추가한다.

###### Accountable lifecycle boundary
<!-- core-payload-level:4 -->

적용 identity: `seaweedfs-buckets`, `seaweedfs-filer`, `seaweedfs-master`, `seaweedfs-s3`, `seaweedfs-volume`. `seaweedfs-table-bucket`은 [POL-0094](../15.labs/0094-lakehouse.md)가 적용된다. 문서의 정적 검증과 runtime 운영 승인을 분리한다. service image/profile/port/secret/mount, DDL·init, capacity 또는 backup 범위 변경 시 이 Policy와 linked Guide/Runbook을 함께 검토한다. engine secret/certificate는 이 subject의 credential 계약을, 앱 인증 연동은 적용되는 [POL-0079](../03.identity-and-access/0079-application-auth-integration.md)를, source 반영·재기동은 [POL-0006](../01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary), 보존·삭제는 [POL-0021](../10.platform-and-backup/0021-backup-and-restore.md)의 적용 통제를 따른다. exporter와 stateless job 자체에는 database restore가 없지만 설정·credential와 그 작업이 변경하는 upstream state는 제외되지 않는다. 소유 artifact·복구 지점·expiry가 불명확하면 삭제/재생성을 중단한다. 기존 Exceptions 외의 새 예외는 승인된 것으로 간주하지 않는다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

FUSE mount는 별도 승인이 필요하다. 예외는 runtime mutation, plaintext secret,
raw active storage 복사, 동일 host 가용성 주장을 허용하지 않는다.

###### Approval and Review
<!-- core-payload-level:4 -->

Profile, image, volume, credential, consumer, retention 또는 upstream
lifecycle 변경 후, 그리고 보관되는 동안 최소 연 1회 검토한다.

#### Enforcement

##### Mechanisms

`docker compose --env-file .env.example --profile seaweedfs config --quiet`로 root 구성을 정적 검증하고, 승인된 disposable rehearsal(`tests.validation.test_compose_baseline_gates.SeaweedfsRehearsalTests`, [RUN-0024](../../03.runbooks/05.databases-and-storage/0024-seaweedfs.md#steps))으로 identity·JWT·mTLS 거부를 확인한 뒤, 승격이나 cutover
전에 application 수준 acceptance를 갖춘 isolated compatible restore를
요구한다. 검증되지 않은 runtime 속성은 명시적으로 기록한다.

##### Limits

이 정책은 아래 규칙에 명명된 자동 검사를 연결하지 않으며, 해당 규칙은 사전 검증·검토·승인 절차에 의존합니다.

- 영속: 자동 검사 없음(none) `POL-0024-R1`, `POL-0024-R2`
- S3 identity: 자동 검사 없음(none) `POL-0024-R3`, `POL-0024-R4`, `POL-0024-R5`, `POL-0024-R6`, `POL-0024-R7`, `POL-0024-R8`
- 전송/접근: 자동 검사 없음(none) `POL-0024-R10`, `POL-0024-R12`, `POL-0024-R13`, `POL-0024-R14`, `POL-0024-R15`, `POL-0024-R16`
- 노출면: 자동 검사 없음(none) `POL-0024-R17`, `POL-0024-R18`, `POL-0024-R19`, `POL-0024-R20`, `POL-0024-R21`, `POL-0024-R22`, `POL-0024-R23`; 수동 검토/승인 `POL-0024-R24`
- Metrics: 자동 검사 없음(none) `POL-0024-R25`, `POL-0024-R26`, `POL-0024-R27`, `POL-0024-R28`, `POL-0024-R29`; 수동 검토/승인 `POL-0024-R30`
- 용량: 자동 검사 없음(none) `POL-0024-R31`, `POL-0024-R32`
- 백업/복원: 자동 검사 없음(none) `POL-0024-R33`, `POL-0024-R34`, `POL-0024-R35`, `POL-0024-R36`, `POL-0024-R37`, `POL-0024-R38`, `POL-0024-R39`; 수동 검토/승인 `POL-0024-R40`
- 변경: 자동 검사 없음(none) `POL-0024-R44`; 수동 검토/승인 `POL-0024-R41`, `POL-0024-R43`
- 검증: 자동 검사 없음(none) `POL-0024-R46`, `POL-0024-R47`
- telemetry 저장: 자동 검사 없음(none) `POL-0024-R58`, `POL-0024-R59`, `POL-0024-R60`
- lifecycle: 자동 검사 없음(none) `POL-0024-R48`, `POL-0024-R49`, `POL-0024-R51`, `POL-0024-R52`, `POL-0024-R53`, `POL-0024-R54`, `POL-0024-R55`, `POL-0024-R56`, `POL-0024-R57`; 수동 검토/승인 `POL-0024-R50`
- 정책이 밝힌 공백: Iceberg REST catalog의 `object_net` 한정은 구현되지 않았다. 2026-11-28부터 listener가 꺼져(GHSA-25hp-4mw7-9c75) 현재는 도달할 수 없지만, 다시 켜기 전에 격리를 구현해야 하며 예외는 승인되지 않았다.
- 정책이 밝힌 공백: isolated rehearsal은 HOME 타이밍이 아니라 방법만 증명한다.

#### Ownership

##### Owner

@buenhyden이 named consumer·target·중단 영향·보존 기간과 예외를 소유한다.

##### Review Triggers

- [Domain catalog](../../README.md)
- [Runbook](../../03.runbooks/05.databases-and-storage/0024-seaweedfs.md)
- [Data backup](https://github.com/seaweedfs/seaweedfs/wiki/Data-Backup)
- [Security configuration](https://github.com/seaweedfs/seaweedfs/wiki/Security-Configuration)
- 이 문서는 SPEC-0267 secondary-listener hardening 결과를 담고 있다. 해당 패키지는 retire되었고 본문은 version history에 있다.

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
