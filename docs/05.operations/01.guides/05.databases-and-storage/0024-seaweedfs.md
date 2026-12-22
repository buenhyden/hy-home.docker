---
title: "SeaweedFS Usage Guide"
version: "2.1.3"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "GDE-0024"
parent_ids:
- "POL-0024"
implementation_services:
  infra/04-data/seaweedfs/docker-compose.yml:
  - 'seaweedfs-buckets'
  - 'seaweedfs-filer'
  - 'seaweedfs-master'
  - 'seaweedfs-s3'
  - 'seaweedfs-volume'
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# SeaweedFS Usage Guide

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

SeaweedFS S3를 쓰는 서비스 소유자와 운영자가 consumer별 bucket과 identity, 네트워크·보안 경계, 지표와 경보, 백업·복구 방향을 이해할 때 읽는다.

##### Outcome

SeaweedFS는 S3 object store이며 퇴역한 Spec에서 MinIO를 대체했다.
consumer profile을 통해 HOME에 속한다. `http://seaweedfs-s3:8333`
(path-style, region `us-east-1`)의 S3가 유일한 interface이다. privileged
FUSE mount는 S04에서 제거되었으며 master와 filer에는 route가 없다.

SeaweedFS S3를 쓰는 서비스 소유자와 운영자를 위한 문서다. 목표는 consumer별 bucket과
identity, 네트워크·보안 경계, 지표와 경보, 백업·복구 방향을 이해하고 정적 검사와
rehearsal로 구성을 확인하는 것이다.

###### Boundaries
<!-- core-payload-level:4 -->

- Artifact: `GDE-0024`; governing policy: `POL-0024`.
- Runtime authority: `infra/04-data/seaweedfs/docker-compose.yml`.

- [Operations policy](../../02.policies/05.databases-and-storage/0024-seaweedfs.md)
- [Health and recovery runbook](../../03.runbooks/05.databases-and-storage/0024-seaweedfs.md)
- [Backup policy](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)
- 이 문서는 퇴역한 Spec secondary-listener hardening 결과를 담고 있다. 해당 패키지는 P17 전환 전에 퇴역했다.

#### Prerequisites

##### Environment

이 가이드가 전제하는 구현과 환경 사실은 아래 항목에 정리한다.

###### Current implementation
<!-- core-payload-level:4 -->

[`infra/04-data/seaweedfs/docker-compose.yml`](../../../../infra/04-data/seaweedfs/docker-compose.yml)은
`seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`,
`seaweedfs-buckets`를 정의한다. 다섯 service는 같은 profile 목록 `seaweedfs`, `storage-seaweedfs`, `storage`, `obs`, `logs`, `tracing`, `mlops`, `data-science`, `lakehouse`를 공유하므로 consumer profile을 켜면 SeaweedFS 전체가 함께 선택된다. root `lakehouse` profile은 HOME에서 이 SeaweedFS 서비스만 선택한다. table bucket 작업 `seaweedfs-table-bucket`은
퇴역한 Spec에서 독립 LAB [`labs/lakehouse/docker-compose.yml`](../../../../labs/lakehouse/docker-compose.yml)로 옮겨졌다
([Lakehouse guide](../15.labs/0094-lakehouse.md)). 각 service는 UID 1000으로
[`config/hyhome-seaweedfs.sh`](../../../../infra/04-data/seaweedfs/config/hyhome-seaweedfs.sh)를
통해 시작한다. 이 script는 `security.toml`(volume과 filer JWT key, gRPC
mTLS)을 만들고 S3용 identity 파일은 Docker secret에서 만든다. JWT key는
`seaweedfs_jwt_volume_key`와 `seaweedfs_jwt_filer_key`, S3 관리자 key는
`seaweedfs_s3_admin_secret_key`다.
secret이나 certificate가 없으면 시작을 거부한다.

state는 data disk에 있다: `${DEFAULT_DATA_DIR}/seaweedfs/master`, `/volume`,
`/filer`(embedded leveldb2 store). master, volume, filer는
`seaweed_internal`과 metric 전용 internal network `seaweedfs_metrics_net`에
있다. S3는 `seaweed_internal`에 더해 client용 `object_net`과
`s3.${DEFAULT_URL}` route용 `edge_net`에도 join한다.

S3는 `-metricsPort=9327`로 metric을 제공하고 `-metricsIp=10.250.41.2`로
`seaweedfs_s3_metrics_net`의 고정 주소에만 바인딩되며, Prometheus가 그
네트워크를 통해 job `seaweedfs-s3`로 scrape한다. master, volume, filer는 각각 9324, 9325,
9326에서 metric을 제공하며 Prometheus가 `seaweedfs_metrics_net`을 통해 job
`seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`로 scrape한다. 이
network의 다른 구성원은 Prometheus뿐이며 Prometheus는 SeaweedFS 신뢰 경계
안에 있다([POL-0024](../../02.policies/05.databases-and-storage/0024-seaweedfs.md)). Alert:
`SeaweedFSS3Down`(target down 2분), `SeaweedFSNodeMetricsDown`(master·volume·filer metric
target down 5분)과 `SeaweedFSDataDiskLow`(node-exporter 기준 data-disk
filesystem free 15% 미만 10분).

##### Authority

필요한 secret은 `seaweedfs_jwt_volume_key`, `seaweedfs_jwt_filer_key`, `seaweedfs_s3_admin_secret_key`와 `SEAWEEDFS_S3_ADMIN_ACCESS_KEY`다. 값은 문서에 남기지 않으며, LAB S3 endpoint 게시는 소유자 승인 전에는 실행하지 않는다.

#### Procedure

##### Steps

###### Actions
<!-- core-payload-level:4 -->

정상 사용 절차는 아래 항목에 정리한다.

###### Identity-specific behavior
<!-- core-payload-level:4 -->

master는 topology/volume 배정, volume은 객체 bytes, filer는 metadata/leveldb2를 보존한다. s3는 Docker secret과 `config/s3-identities.conf`에서 시작 시 생성한 S3 identity config와 gRPC mTLS를 쓰며 네트워크 4개(`edge_net`, `seaweed_internal`, `object_net`, `seaweedfs_s3_metrics_net`)에 참여한다. Iceberg listener는 GHSA-25hp-4mw7-9c75로 2026-11-28부터 꺼져 있다(`-port.iceberg=0`). 다시 켜려면 `object_net` 한정 격리를 먼저 구현한다. host mapping과 catalog router는 없다. `s3.${DEFAULT_URL}` router는 `gateway-standard-chain@file`만 쓰며 요청 인증은 S3 signature identity가 담당한다. buckets job은 admin으로 bucket을 생성하며 table-bucket은 GDE-0094 소유다. 인증서 교체는 모든 peer의 새 CA/leaf 수용을 검증한 승인 작업이다.

| 정확한 식별자 | 목적·상태·기동 차이 | 준비 상태 판단의 한계 | 구현 소유자 |
| --- | --- | --- | --- |
| `seaweedfs-buckets` | admin bucket provisioning job; 기존 bucket 보존 | HTTP health 없음; 종료 코드와 변경된 대상의 실제 상태 확인 | [선택·의존·접속·입력·mount](../../../../infra/04-data/seaweedfs/docker-compose.yml) |
| `seaweedfs-filer` | filer metadata/leveldb2 보존 | 선언된 역할별 health; 사용자 기능 별도 | [선택·의존·접속·입력·mount](../../../../infra/04-data/seaweedfs/docker-compose.yml) |
| `seaweedfs-master` | topology/volume 배정; master metadata 보존 | 선언된 역할별 health; 사용자 기능 별도 | [선택·의존·접속·입력·mount](../../../../infra/04-data/seaweedfs/docker-compose.yml) |
| `seaweedfs-s3` | S3·metrics listener(Iceberg listener는 GHSA-25hp-4mw7-9c75로 2026-11-28부터 꺼짐); 생성 config, 자체 durable data 없음 | 선언된 역할별 health; 사용자 기능 별도 | [선택·의존·접속·입력·mount](../../../../infra/04-data/seaweedfs/docker-compose.yml) |
| `seaweedfs-volume` | object bytes 보존; 최소 여유 공간에서 write 거부 | 선언된 역할별 health; 사용자 기능 별도 | [선택·의존·접속·입력·mount](../../../../infra/04-data/seaweedfs/docker-compose.yml) |

선택 profile, version, port, 환경 입력, secret identifier와 mount의 정확한 값은 각 행의 구현이 소유한다. [공통 template](../../../../infra/common-optimizations.yml)의 resource·security 상속과 서비스 override를 함께 읽는다. 값의 2026-10-01 source snapshot과 official version/build 검토는 P17 전환 전에 퇴역한 Spec의 Task가 기록했다. 반복 OOM, disk/WAL/checkpoint 증가와 metrics 누락은 capacity 검토 trigger이며 health는 사용자 기능이나 복원을 증명하지 않는다.

###### Consumers, buckets and migration
<!-- core-payload-level:4 -->

| Consumer | Bucket | Identity (access key ID) | Secret |
| --- | --- | --- | --- |
| Loki | `loki-bucket` | `loki` | STRG-011 |
| Tempo | `tempo-bucket` | `tempo` | STRG-012 |
| MLflow | `mlflow-artifacts` | `mlflow` | STRG-013 |
| Spark (Iceberg) | `lakehouse` table bucket | `lakehouse` | STRG-015 |
| Opsflow worker (Airflow) | `opsflow-dev` (`manifest-*` prefix 한정, delete 거부 정책 별도) | `opsflow-worker` | STRG-016 |

`seaweedfs-buckets`(aws-cli, admin identity)는 세 개 bucket(`loki-bucket`, `tempo-bucket`, `mlflow-artifacts`)을 생성하고,
`lakehouse` table bucket과 그 policy, `dev`/`test` namespace는 lakehouse LAB의
`seaweedfs-table-bucket`이 `LAB_LAKEHOUSE_S3_ENDPOINT`에 idempotent하게 생성한다. HOME은 기본적으로
S3를 LAB network에 게시하지 않으므로 소유자가 endpoint를 승인하기 전까지 이 작업은 실행되지 않는다
(소유자 승인 전 미결정 항목). bucket을
소유한 모든 consumer는 이를 기다린다.
S07 cutover는 각 MinIO bucket을 S3 API를 통해 복사하고
`hyhome-migration/<bucket>.cutover` marker object를 남겼다. copy job은
MinIO와 함께 제거되었다. 보존되어 있던 MinIO data, volume, image는
2026-09-25에 폐기되어 S07 rollback path가
종료되었다.

###### Images, configuration and resource controls
<!-- core-payload-level:4 -->

Compose 파일은 고정된 `chrislusf/seaweedfs` image를 소유한다. Renovate가
update를 제안할 수 있으며 version projection은 파생물이다. root의
`SEAWEEDFS_*_HTTP_PORT`와 `SEAWEEDFS_*_GRPC_PORT` key가 listener를 제어한다.
`SEAWEEDFS_S3_ADMIN_ACCESS_KEY`가 admin identity의 이름을 정한다. 그 secret
key(STRG-010)와 JWT key(STRG-008, STRG-009)는 secret 파일이며 gRPC
certificate는 `bin/gen-grpc-certs.sh`로 만든다. master와 filer는
`template-stateful-med`를, volume은 `template-stateful-high`를, S3는
`template-infra-med`를 extend한다. 모든 service에 health check가 있다.
volume server는 free 20 GiB 미만에서 write를 거부한다. flow: master →
volume, filer → master/volume, 그다음 S3 → filer.

###### Static preflight and rehearsal
<!-- core-payload-level:4 -->

명령은 [RUN-0024 절차](../../03.runbooks/05.databases-and-storage/0024-seaweedfs.md#steps)가 소유한다. repository
root에서 실행한다. rehearsal은 Docker가 필요하며 disposable data만 사용한다.

###### Verified S3 behaviour (2026-09-22 rehearsal)
<!-- core-payload-level:4 -->

| Area | Result |
| --- | --- |
| Anonymous PUT/list, wrong secret | 403; `SignatureDoesNotMatch` |
| Filer GET/PUT and volume POST without JWT | 401 |
| gRPC without a client certificate | TLS alert `certificate required` |
| PUT with content type, user metadata and tags; HEAD; tagging read | preserved (보존됨) |
| Range GET, list with prefix, URL-encoded key with space and `+` | correct bytes and key (정확함) |
| 20 MiB multipart upload | round trip identical; ETag has the `-N` part suffix, so it is not an MD5 (MD5가 아님) |
| Presigned GET | correct bytes (정확함) |
| Key `a` then `a/b` | both stored and readable with their own bytes (모두 저장 및 자체 바이트로 읽기 가능) |
| Volume server stopped | GET fails instead of returning data (data를 반환하는 대신 실패) |
| Restart; restore of volume and master trees plus `fs.meta.load` into empty stores | objects identical (동일함) |

Versioning, Object Lock, SSE, notification, lifecycle rule은 테스트하지
않았다. S07은 cutover 전에 consumer에게 필요한 것을 테스트한다.

###### Recovery and lifecycle
<!-- core-payload-level:4 -->

backup set은 filer metadata export, volume tree, master tree로 이루어지며
vacuum을 일시 중지한 채 이 순서대로 수행한다
([RUN-0024](../../03.runbooks/05.databases-and-storage/0024-seaweedfs.md), RUN-0021).

image를 upgrade하려면 공식 release를 검토하고 rehearsal을 통과해야 한다.
SeaweedFS의 license는 Apache-2.0이다.

###### Official references
<!-- core-payload-level:4 -->

- [SeaweedFS data backup](https://github.com/seaweedfs/seaweedfs/wiki/Data-Backup)
- [SeaweedFS security configuration](https://github.com/seaweedfs/seaweedfs/wiki/Security-Configuration)
- [SeaweedFS repository and license](https://github.com/seaweedfs/seaweedfs)

###### Exceptions
<!-- core-payload-level:4 -->

이 가이드는 별도 예외 절을 두지 않으며, 한계와 경계는 Environment와 Actions의 해당 본문과 Troubleshooting에 함께 적혀 있다.

##### Expected Results

정확한 root profile, service, health/resource control, writable-state
ownership, secret reference, exposure, engine별 recovery boundary를
확인한다. static pass는 configuration 증거일 뿐이다. runtime과 restore는
별개로 남는다.

#### Troubleshooting

##### Symptoms

- consumer가 bucket을 찾지 못함: `seaweedfs-buckets` job의 종료 코드를 확인한다. job은 `seaweedfs-s3` healthy 이후에만 실행된다.
- 서비스가 시작 직후 종료: `hyhome-seaweedfs.sh`는 JWT secret, `${DEFAULT_CERT_DIR}/seaweedfs` 인증서 또는 `SEAWEEDFS_S3_ADMIN_ACCESS_KEY`가 없으면 시작을 거부한다.
- write 거부: volume의 `-minFreeSpace=20GiB` 한계와 `SeaweedFSDataDiskLow` 경보를 확인하고 [RUN-0035](../../03.runbooks/05.databases-and-storage/0035-storage-exhaustion.md)로 넘긴다.

##### Next Action

write 거부는 [RUN-0035](../../03.runbooks/05.databases-and-storage/0035-storage-exhaustion.md)로 넘긴다. 그 밖의 상태 확인과 복구는 [Health and recovery runbook](../../03.runbooks/05.databases-and-storage/0024-seaweedfs.md)을 따른다.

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
