---
title: "Lakehouse Recovery Runbook"
version: "2.0.1"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "RUN-0094"
parent_ids:
- "GDE-0094"
created: "2026-09-23"
next_review_at: "2027-05-13"
---

# Lakehouse Recovery Runbook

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

레이크하우스의 Spark·Trino·Flink·Great Expectations 실패, 카탈로그 오류, 접근 거부, 테이블 롤백을 다루는 런북이다.

Spark 작업, Trino, Flink 작업 또는 Great Expectations 스위트가 실패하거나,
카탈로그가 오류를 반환하거나, 접근이 거부되거나, 잘못된 쓰기 이후 테이블
롤백이 필요할 때 사용한다.

##### Targets

- [Guide](../../01.guides/15.labs/0094-lakehouse.md) (`GDE-0094`)
- [Policy](../../02.policies/15.labs/0094-lakehouse.md) (`POL-0094`)
- [SeaweedFS runbook](../05.databases-and-storage/0024-seaweedfs.md)
- Analytics labs migration (a Spec retired before the P17 cutover; this document holds its outcome)

- [Lakehouse LAB Compose](../../../../labs/lakehouse/docker-compose.yml)와 [독립 LAB source](../../../../labs/README.md)
- [Spark 패키지 README](../../../../labs/lakehouse/spark/README.md)
- [Trino 패키지 README](../../../../labs/lakehouse/trino/README.md)
- [Flink 패키지 README](../../../../labs/lakehouse/flink/README.md)
- [Great Expectations 패키지 README](../../../../labs/lakehouse/great-expectations/README.md)
- [Iceberg maintenance](https://iceberg.apache.org/docs/latest/maintenance/)

#### Preflight

##### Authority

기동/정지는 [GDE-0099](../../01.guides/01.common/0099-system-operations.md#selection-and-readiness)와 [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary)의 consumer 영향·graceful shutdown 계약을 적용한다. 아래 재기동 예시는 정확한 daemon과 의존성 정상 상태를 owner가 승인했을 때만 사용한다. init/key-generator/provisioning job은 DDL·cluster identity·bucket policy를 변경하므로 routine restart 대상에서 제외한다. `--no-deps`는 이미 준비된 dependency를 유지할 때만 쓰며 최초 provisioning을 대신하지 않는다.

Upgrade/config 변경은 declared image/build/entrypoint와 mount를 비교하고 release 호환성·보존된 recovery point를 승인받은 뒤 대상만 적용한다. Git/image rollback은 schema/data/credential rollback이 아니다. 예상 health와 실제 사용자 기능이 다르거나 data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 scope·실패 신호·다음 검토를 전달한다. 실패한 복원 target과 증거는 보존하며 cleanup은 원래 기록한 identity를 확인한 소유 artifact만 별도 승인한다. 새로운 restore executor·client·network를 즉석에서 만들지 않는다.

##### Environment

대상: `seaweedfs-table-bucket`, `flink-jobmanager`, `flink-taskmanager`, `great-expectations`, `spark`, `trino`. 운영 checkout의 repository root와 승인된 Docker context를 확인한다. static source 점검만 승인된 경우 모든 runtime command는 NOT_RUN이다. raw log, rendered Compose, SQL/문서/벡터 payload, credential URI는 evidence에 붙이지 않고 결과·시간·target·source revision·종료 코드만 요약한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 승인된 대상만 `config`, `seaweedfs-table-bucket` 로그, Spark 네임스페이스 나열(Trino/Flink/GX는 해당 시) 점검 | Spark 명령이 카탈로그 접근을 end-to-end로 증명, Trino `SHOW SCHEMAS`와 Flink `flink list -a` 응답, GX 스위트 종료 `0` | 승인된 `LAB_LAKEHOUSE_S3_ENDPOINT`/`LAB_LAKEHOUSE_CATALOG_URI`가 없거나 provisioning/Trino가 준비되지 않았으면 멈춤 (GX 종료 `1`은 실패한 expectation, `2`는 검사 불가) |
| 2 | Spark/Flink/Trino secret 검증 실패(`64`)와 GX 검사 불가(`2`) 등 종료 코드와 실제 오류 종류 함께 확인 | 문서에 기록 없음 | shell 환경/파일 오류는 다른 종료 코드이므로 오류 종류를 확인 |
| 3 | `table bucket ... not found` 시 원인 확인 후 owner 승인 시 `seaweedfs-table-bucket` 재실행 | 문서에 기록 없음 | owner가 provisioning mutation을 승인하지 않으면 재실행하지 않음 |
| 4 | `ForbiddenException`/`AccessDenied` 시 source/mount 참조와 sanitized 오류 비교, 승인 뒤 소비자 제한 재생성 | signed allow/deny 검증 | 즉시 재생성하지 않으며 table-bucket 재실행은 정책을 덮어쓰고 data restore가 아님 |
| 5 | 잘못된 쓰기 시 writer를 quiesce하고 snapshot 목록/보존 기간 확인 후 승인된 Iceberg rollback 수행 | 문서에 기록 없음 | 롤백은 스냅샷이 만료되기 전에만 동작하며 정확한 table/snapshot과 영향 승인 후에만 수행 |
| 6 | Trino `Failed to list views` 시 카탈로그 파일에 `iceberg.rest-catalog.view-endpoints-enabled=false` 누락 확인 | 문서에 기록 없음 | 문서에 기록 없음 |
| 7 | Flink 체크포인트 `AccessDeniedException` 시 운영자 권한으로 checkpoints 디렉터리 생성, `RESTARTING` 작업은 `flink cancel <job_id>` | 이전 체크포인트에서 커밋된 행은 테이블에 남음 | 이전 체크포인트 재배치는 별도 승인 아래 수동 |

2026-11-28부터 HOME Iceberg 카탈로그는 GHSA-25hp-4mw7-9c75 때문에 꺼져 있다(`-port.iceberg=0`).
수정된 SeaweedFS로 다시 켜기 전에는 카탈로그 점검과 엔진 실행을 하지 않는다.

1. 저장소 루트에서 승인된 대상만 점검한다. 이 엔진들은 독립 LAB `labs/lakehouse/docker-compose.yml`에
   있으며 아래에서 `LAB`은
   `docker compose --env-file labs/.env -f labs/lakehouse/docker-compose.yml --profile lab-lakehouse`를 뜻한다.
   `LAB config`는 렌더링만 한다. 그 외 명령은 `python3 scripts/operations/lab.py up lakehouse`로
   얻은 활성 lease 안에서만 쓰고, 소유자가 승인한 `LAB_LAKEHOUSE_S3_ENDPOINT`·
   `LAB_LAKEHOUSE_CATALOG_URI`가 없으면 멈춘다(HOME은 기본적으로 이 endpoint를 LAB network에
   게시하지 않는 미결정 항목). `--no-deps` 예시는 table-bucket provisioning과 Trino가 이미 준비된
   경우만 해당한다. 준비되지 않았으면 멈추며 진단을 위해 provisioning을 암묵 실행하지 않는다.

   - `docker compose --env-file labs/.env -f labs/lakehouse/docker-compose.yml --profile lab-lakehouse config --quiet`
   - `docker compose --env-file labs/.env -f labs/lakehouse/docker-compose.yml --profile lab-lakehouse logs --tail=100 seaweedfs-table-bucket`
   - `docker compose --env-file labs/.env -f labs/lakehouse/docker-compose.yml --profile lab-lakehouse run --rm --no-deps spark`

   마지막 명령은 네임스페이스를 나열해 카탈로그 접근을 처음부터 끝까지
   증명한다. HOME `seaweedfs-s3` 로그는 HOME root project에서 따로 본다
   ([SeaweedFS runbook](../05.databases-and-storage/0024-seaweedfs.md)). Trino의 경우:
   `LAB logs --tail=100 trino`를 실행한 뒤
   `LAB exec trino trino --execute "SHOW SCHEMAS FROM lakehouse"`를
   실행한다. Flink의 경우:
   `LAB logs --tail=100 flink-jobmanager flink-taskmanager`를
   실행한 뒤 `LAB exec flink-jobmanager /opt/flink/bin/flink list -a`를
   실행한다. 스위트의 경우:
   `LAB run --rm --no-deps great-expectations validate <suite>`를
   실행한다. `"success": false` 앞 줄에 실패한 expectation이 나온다(종료
   `1`). 종료 `2`는 아무것도 검사하지 못했다는 뜻이며 원인은 stderr에
   나온다.
2. Spark/Flink/Trino의 명시적 secret 검증 실패는64일 수 있지만 shell 환경/파일 오류는 다른 종료 코드다. GX는 secret을 읽지 않고 검사 불가2를 사용한다. 종료 코드와 실제 오류 종류를 함께 확인한다.
3. `table bucket … not found`는 table bucket이 없거나 다른 계정 소유라는
   뜻이다. 원인을 확인하고 owner가 provisioning mutation을 승인한 경우에만 `seaweedfs-table-bucket`을 재실행한다(`seaweedfs-table-bucket`이 그 작업이며 수작업으로
   편집한 정책도 재설정한다).
4. `ForbiddenException`/`AccessDenied`는 잘못된 credential, 정책, 시간/SigV4, 대상 bucket 등 여러 원인이 있다. source·mount 참조와 sanitized 오류를 비교하고 즉시 재생성하지 않는다. 수정 승인 뒤 key/config 소비자를 제한 재생성하고 signed allow/deny를 검증한다. table-bucket 재실행은 정책을 덮어쓰며 data restore가 아니다.
5. 잘못된 쓰기라면 writer를 승인 범위에서 quiesce하고 snapshot 목록·보존 기간을 확인한다. 정확한 table/snapshot과 영향 승인 후에만 아래 Iceberg rollback을 수행한다.

   ```sql
   SELECT snapshot_id, committed_at, operation FROM dev.t.snapshots;
   CALL lakehouse.system.rollback_to_snapshot('dev.t', <snapshot_id>);
   ```

   롤백은 스냅샷이 만료되기 전에만 동작한다. Trino에서는
   `SELECT snapshot_id, committed_at FROM lakehouse.dev."t$snapshots"`와
   `ALTER TABLE lakehouse.dev.t EXECUTE rollback_to_snapshot(snapshot_id => <snapshot_id>)`를
   사용한다.
6. Trino의 `Failed to list views`는 카탈로그 파일에
   `iceberg.rest-catalog.view-endpoints-enabled=false`가 누락되었다는
   뜻이다.
7. Flink 체크포인트가 `/opt/flink/checkpoints`에서 `AccessDeniedException`으로
   실패하면 컨테이너가 호스트 디렉터리에 쓸 수 없다는 뜻이다. 운영자
   권한으로
   `install -d -m 2770 -g "${LAB_SECRETS_GID:-1000}" "$LAB_DATA_DIR/lakehouse/flink/checkpoints"`를
   실행해 생성한다. 컨테이너는 `LAB_SECRETS_GID` 그룹을 통해 쓴다. 이전
   `${DEFAULT_DATA_DIR}/flink/checkpoints`의 체크포인트는 옮겨지지 않았으며 재배치는 별도
   승인 아래 수동으로 한다. `RESTARTING`
   상태에 멈춘 작업은 `flink cancel <job_id>`로 취소한다. 이전 체크포인트에서
   커밋된 행은 테이블에 남는다.

##### Stop Conditions

승인된 `LAB_LAKEHOUSE_S3_ENDPOINT`·`LAB_LAKEHOUSE_CATALOG_URI`가 없으면 멈춘다. table-bucket provisioning과 Trino가 준비되지 않았으면 멈추며 provisioning을 암묵 실행하지 않는다. engine에서 admin identity를 사용하거나, 카탈로그를 `object_net` 밖으로 노출하거나, 명시된 사유 없이 스냅샷을 만료시키라는 요청이 있으면 중단한다. data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 scope·실패 신호·다음 검토를 전달한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

네임스페이스를 나열하는 Spark 명령이 카탈로그 접근을 처음부터 끝까지 증명하고, Trino `SHOW SCHEMAS`와 Flink `flink list -a`가 응답하며, Great Expectations 스위트가 종료 `0`으로 끝나야 한다(종료 `1`은 실패한 expectation, `2`는 검사 불가).

###### Evidence
<!-- core-payload-level:4 -->

네임스페이스, 테이블 이름, 스냅샷 ID, 행 개수, 종료 코드, 소스 커밋을
기록한다. 데이터 값이나 시크릿은 절대 기록하지 않는다.

##### Unverified Conditions

이 runbook이 아직 관찰하지 못한 항목은 다음과 같다.

- Spark/Trino/Flink/GX 점검: 승인된 `LAB_LAKEHOUSE_S3_ENDPOINT`와 `LAB_LAKEHOUSE_CATALOG_URI`, 활성 lease가 필요하며 이 문서에는 실행 결과가 기록되어 있지 않다(미결정 항목). 네임스페이스 나열, `SHOW SCHEMAS`, `flink list -a` 응답, GX 종료 `0`이 관찰되면 검증된다.
- `seaweedfs-table-bucket` 재실행과 key/config 소비자 재생성: owner 승인이 필요하며 실행 결과가 기록되어 있지 않다. signed allow/deny 검증이 관찰되면 검증된다.
- Iceberg 스냅샷 rollback: 승인이 필요하며 실행 결과가 기록되어 있지 않다. rollback 후 스냅샷 ID와 행 개수가 관찰되면 검증된다.
- Flink 체크포인트 디렉터리 생성과 작업 취소: 운영자 권한이 필요하며 실행 결과가 기록되어 있지 않다.

#### Escalation

##### Next Owner

엔진에서 admin identity를 사용하거나, 카탈로그를 `object_net` 밖으로
노출하거나, 명시된 사유 없이 테이블의 스냅샷을 만료시키라는 요청이 있으면
중단하고 @buenhyden에게 target·영향·검증되지 않은 항목을 전달한다.

##### Recovery or Forward Repair

테이블 메타데이터와 데이터는 SeaweedFS 객체로, SeaweedFS 복구 세트에서
다룬다(RUN-0024). filer 메타데이터를 잃으면 카탈로그를 잃는다. `dev`와
`test`라는 이름만으로 재생 가능하다고 가정하지 않는다. 원본·revision·재생 절차가 검증된 disposable table만 owner가 backup 제외를 승인한다. 그 외 catalog/object/checkpoint는 보존한다.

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
