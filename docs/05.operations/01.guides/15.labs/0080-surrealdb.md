---
title: "SurrealDB LAB Guide"
version: "2.0.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-05"
layer: "operations"
artifact_id: "GDE-0080"
parent_ids:
- "POL-0080"
implementation_services:
  labs/open-notebook/docker-compose.yml:
  - 'surrealdb'
created: "2026-09-19"
next_review_at: "2027-05-13"
---

# SurrealDB LAB Guide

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

운영자, 개발자, AI Agent. Open Notebook용 SurrealDB의 profile, 노출, 영속성, 인증, 버전 제약(v2 전용), 복원 계약을 확인할 때 읽는다.

##### Outcome

SurrealDB는 Open Notebook을 위한 `OPTIONAL` 데이터베이스로, 업스트림 호환성을 위해
운영 계약이 SurrealDB v2로 제한되어 있다.
[Compose 구현](../../../../labs/open-notebook/docker-compose.yml)은
정확히 `surrealdb`와 `notebook` profile 아래에 `surrealdb` 서비스 하나를 정의한다.
`admin`은 더 이상 이를 선택하지 않는다. 커스텀 Dockerfile과 entrypoint가 서버
프로세스를 소유하고, `surrealdb-data`가 `/mydata`를 영속화하며,
root 사용자 이름은 `SURREALDB_USERNAME` 환경 변수, 비밀번호는 `surreal_db_password` secret(`/run/secrets/surreal_db_password`)이 Compose에 리터럴 없이 제공한다.

대상 독자: 운영자, 개발자, AI Agent.

목적: 라이브 복구 테스트를 주장하지 않으면서 현재 profile, 노출, 영속성, 인증,
namespace/database 범위, 버전 제약(v2 전용), 복원 계약을 설명한다.

###### Boundaries
<!-- core-payload-level:4 -->

- 선언된 상위 문서: [SurrealDB LAB Policy](../../02.policies/15.labs/0080-surrealdb.md) (`POL-0080`)
- 관장 아키텍처: [Lab promotion policy](../../02.policies/15.labs/0107-lab-promotion.md)
- 관련 대상 문서: [Policy](../../02.policies/15.labs/0080-surrealdb.md), [Runbook](../../03.runbooks/15.labs/0080-surrealdb.md)

- [SurrealDB export](https://surrealdb.com/docs/reference/cli/surrealdb-cli/commands/export)
- [SurrealDB import](https://surrealdb.com/docs/reference/cli/surrealdb-cli/commands/import)
- [SurrealDB upgrades and patching](https://surrealdb.com/docs/manage/self-hosted/upgrades-and-patching)
- [SurrealDB authentication](https://surrealdb.com/docs/learn/security/authentication/summary)
- [SurrealDB licensing](https://surrealdb.com/license)
- [Operations index](../../README.md)
- [Infrastructure README](../../../../labs/open-notebook/README.md)

#### Prerequisites

##### Environment

이 가이드가 전제하는 구현과 환경 사실은 아래 항목에 정리한다.

###### 현재 구현
<!-- core-payload-level:4 -->

| Field | Repository-specific decision |
| --- | --- |
| 소비자와 데이터 근거 | Open Notebook을 위한 OPTIONAL 영속 다중 모델 데이터베이스이며, 업스트림 호환성 제약으로 운영 계약이 SurrealDB v2로 제한되어 있다. |
| 소스 / 업데이터 | [Compose](../../../../labs/open-notebook/docker-compose.yml), [Dockerfile](../../../../labs/open-notebook/surrealdb/Dockerfile), entrypoint가 프로세스를 소유한다. base 이미지는 운영 계약이 SurrealDB v2로 제한되어 있다. |
| 서비스 / profile | 단일 `surrealdb`; 정확히 `surrealdb`, `notebook`. |
| 흐름 / 노출 | Open Notebook은 `lab_open_notebook_net`에서 연결한다. 호스트 포트 매핑은 주석 상태이며 활성 게시가 없다. `expose`는 호스트 게시가 아니다. |
| 영속성 / 환경 | bind 기반 `surrealdb-data:/mydata`; 경로 입력은 Compose, RocksDB 저장 방식은 복사된 entrypoint가 소유한다. |
| Secret / 보안 | `surreal_db_password`; root/namespace/database 인증 범위는 각 작업과 일치해야 한다. |
| Health / 리소스 | `surreal is-ready`는 도달 가능성만 증명한다. 커스텀 서비스는 Compose에 선언된 템플릿을 사용한다. |
| 백업 / 업그레이드 | 새로 호환되는 대상으로의 명시적 namespace/database export/import; 부분 import 대상은 격리 보존하고 재사용하지 않는다; v2 내에서 업스트림 스토리지 형식 순서를 따른다. |
| 라이선스 / edition | SurrealDB 사용은 현재 공식 라이선스 조건을 준수해야 한다. 이 문서는 프로덕션이나 상업적 권리를 확장하지 않는다. |

##### Authority

root 사용자 이름은 `SURREALDB_USERNAME`, 비밀번호는 `surreal_db_password` Docker Secret이며 값은 출력하거나 복사하지 않는다. v3 변경, 기존 대상 삭제, export 사용은 별도 승인이 필요하다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 아래 Expected Results 명령으로 render, 서비스 상태, credential 없는 준비 상태를 확인한다. | render와 서비스 상태, 준비 상태 확인 | `RUN-0080`이 health triage를 소유한다 |
| 2 | `lab_open_notebook_net`의 애플리케이션은 `ws://surrealdb:8000/rpc`로 연결한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 3 | 복구 인벤토리를 위해 모든 export를 엔진 버전, namespace, database, 인증 수준, 스키마/데이터 범위, checksum, 보존 기간, 격리된 복원 결과와 연결한다. | 문서에 기록 없음 | 문서에 기록 없음 |

###### Actions
<!-- core-payload-level:4 -->

정상 사용 절차는 아래 항목에 정리한다.

###### Preflight and normal use
<!-- core-payload-level:4 -->

- 저장소 루트에서 작업한다. root Compose가 포함 여부를 소유한다.
- 값을 출력하거나 복사하지 않고 `surreal_db_password` Docker Secret을 준비한다.
- 의도한 SurrealDB namespace와 database를 기록한다. 이 범위 없는 export/import는
  허용 가능한 복구 아티팩트가 아니다.
- Compose/Dockerfile 선언을 런타임 버전 권한으로 취급한다(SurrealDB v2에 고정됨).
  이 배포는 v2를 유지한다. 선택한 Open Notebook 이미지와의 v3 호환성 근거를
  확보하고 별도로 승인받기 전에는 v3로 변경하지 않는다.

1. 아래 Expected Results로 render, 서비스 상태, credential 없는 준비 상태를 확인한다.
2. `lab_open_notebook_net`의 애플리케이션은 `ws://surrealdb:8000/rpc`로 연결한다.
3. 복구 인벤토리를 위해 모든 export를 엔진 버전, namespace, database, 인증 수준,
   스키마/데이터 범위, checksum, 보존 기간, 격리된 복원 결과와 연결한다.

###### Exceptions
<!-- core-payload-level:4 -->

특수 사례와 한계는 아래 항목에 정리한다.

###### 빌드·상태와 버전 한계
<!-- core-payload-level:4 -->

선택한 Dockerfile은 v2 이미지의 바이너리를 Debian 기반 이미지로 복사한다.
복사된 entrypoint가 secret을 읽고 `rocksdb:/mydata/db.db`로 시작하므로 README의
다른 저장 엔진 이름을 복구 근거로 사용하지 않는다. base 이미지는 Dockerfile에서 v2 계열의 정확한 태그와 digest로 고정되어 있으며, 그 선언이 실행 버전의 권위다. 업그레이드·export/import 전에 그 선언과 저장 형식 근거를 확인하며, v3 전환 금지 정책은 유지한다. 상태·준비 명령은 실제
컨테이너 접근이므로 정적 문서 검증과 구분한다.

##### Expected Results

- `docker compose -f labs/open-notebook/docker-compose.yml --env-file labs/.env --profile lab-open-notebook config --quiet`
- `docker compose -f labs/open-notebook/docker-compose.yml --env-file labs/.env --profile lab-open-notebook ps surrealdb`
- `docker compose -f labs/open-notebook/docker-compose.yml --env-file labs/.env --profile lab-open-notebook exec -T surrealdb /usr/local/bin/surreal is-ready --endpoint http://127.0.0.1:8000`

#### Troubleshooting

##### Symptoms

- 준비 상태는 도달 가능성만 증명한다. 인증, namespace, database, 스키마, 영속성은
  검증하지 않는다.
- 선택한 Open Notebook 이미지의 v3 호환성은 검증되지 않았다. 보편적인
  업스트림 비호환이나 특정 프로토콜·쿼리 실패를 단정하지 않는다. 이 배포의
  v2 유지 정책은 필수이며, 정확한 이미지 조합의 호환성 근거와 별도 승인 없이
  v3로 업그레이드해서는 안 된다.
- root, namespace, database 사용자는 서로 다른 인증 범위를 갖는다. 복원
  credential은 선택한 v2 버전에서 namespace/database와 import 동작에 필요한
  인가를 받아야 한다. 최신 CLI 문서만으로 옵션 지원을 추정하지 않는다.
- import는 오류가 나기 전에 일부만 적용될 수 있다. 실패한 격리 대상은 진단용으로 보존하고 재사용하지 않는다.
  새 빈 대상에서 재시도하며 기존 대상 삭제는 별도로 승인한다.
- 라이브 `/mydata` 디렉터리를 복사하지 않는다. 승인된 export나 별도로 승인된
  정지 상태 스토리지 절차를 사용한다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

[Runbook](../../03.runbooks/15.labs/0080-surrealdb.md)이 health triage와 계획된 격리 export/import
리허설을 소유한다. [Policy](../../02.policies/15.labs/0080-surrealdb.md)가 백업, 인증, 보존,
업그레이드, 제거 통제를 소유한다.

##### Next Action

health triage와 격리 export/import 리허설은 [Runbook](../../03.runbooks/15.labs/0080-surrealdb.md)이, 백업·인증·보존·업그레이드·제거 통제는 [Policy](../../02.policies/15.labs/0080-surrealdb.md)가 소유한다. v3 변경과 기존 대상 삭제는 별도 승인이 필요하다.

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
