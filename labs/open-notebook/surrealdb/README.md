---
title: "SurrealDB Implementation"
version: "2.0.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-05"
---

# SurrealDB Implementation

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

> Open Notebook용 커스텀 SurrealDB 빌드 컨텍스트 및 저장소 엔진입니다.

#### Service

##### Purpose

이 디렉터리에는 SurrealDB의 커스텀 컨테이너 빌드 컨텍스트와 런타임 엔트리포인트가 있습니다. SurrealDB는 Open Notebook의 전용 영속화 데이터베이스 역할을 합니다.

이 저장소의 승인된 호환성 경계는 SurrealDB v2입니다. Dockerfile은 기존 공개
`v2` 태그가 가리킨 것과 동일한 artifact를 정확한 patch tag와 index digest로
고정합니다. 이는 소스 재현성을 위한 변경이며 실제 실행 중인 binary·데이터
형식을 확인하거나 보안 문제를 해결한 근거가 아닙니다. v3 호환성을 검증하기
전에는 버전 경계를 변경하지 않습니다.

선택한 v2 artifact에 남은 Critical 권고의 실제 authenticated tenant·권한 노출은
`UNKNOWN`입니다. 현재 pin을 보안 remediation이나 `PASS`로 표시하지 않습니다.
기존 데이터에서 새 형식으로 이동하면 이전 형식으로 되돌릴 수 없을 수 있으므로,
향후 운영 이전은 전체 사전 백업과 복원 계약을 따릅니다. 단일 DB export만으로
충분한 복구를 증명하지 않습니다. 이번 변경은 빌드·실행·이전·복원을 하지 않습니다.

###### Audience
<!-- core-payload-level:4 -->

- **Operators**: 데이터베이스 영속화, 버전, 자격 증명 관리.
- **Developers**: 데이터베이스 스키마 확장 또는 쿼리 연결 디버깅.

###### In Scope
<!-- core-payload-level:4 -->

- Dockerfile의 정확한 upstream artifact를 고정하는 다단계 이미지 빌드 컨텍스트(`Dockerfile`).
- Docker Secret에서 `surreal_db_password`를 읽는 시크릿 인식 컨테이너 엔트리포인트(`docker-entrypoint.sh`).
- Open Notebook 저장소 호환성을 위한 버전 경계 강제.

###### Out of Scope
<!-- core-payload-level:4 -->

- 독립형 SurrealDB 클러스터링이나 고가용성.
- 애플리케이션 수준의 Open Notebook 스키마와 사용자 데이터.

###### Structure
<!-- core-payload-level:4 -->

```text
surrealdb/
├── Dockerfile            # Multi-stage build with exact upstream artifact
├── docker-entrypoint.sh  # Secret-aware entrypoint script
└── README.md             # This file
```

- [Dockerfile](Dockerfile)
- [docker-entrypoint.sh](docker-entrypoint.sh)
- [docker-compose.yml](../docker-compose.yml)

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| SurrealDB `0.0.0.0:8000` (호스트 포트 없음) | `surrealdb` | `open_notebook` | 사용자 `${LAB_OPEN_NOTEBOOK_SURREALDB_USERNAME}`(기본 `surrealdb_admin`)와 `/run/secrets/surreal_db_password`로 인증하는 RPC 연결이며 v2 호환 경계를 유지한다. | 헬스체크 `surreal is-ready`, v3 업그레이드와 secret 마운트 확인, RUN-0080을 따른다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

SurrealDB는 컨테이너 내부 `0.0.0.0:8000`에서 listen하고 `rocksdb:/mydata/db.db`에 저장하며 호스트 포트는 게시하지 않습니다.

###### Version Compatibility
<!-- core-payload-level:4 -->

현재 승인된 v2 호환성 경계를 유지합니다. 선택된 Open Notebook 이미지와의
v3 호환성 및 데이터 이전을 검증하고 별도 변경 승인을 받기 전에는 v3 이상으로
업그레이드하지 않습니다.

###### Security Boundary
<!-- core-payload-level:4 -->

`surreal_db_password` Docker Secret 하나를 `/run/secrets/surreal_db_password`에서 읽습니다. 세부는 아래와 같습니다.

###### Authentication & Entrypoint
<!-- core-payload-level:4 -->

엔트리포인트 스크립트는 `/run/secrets/surreal_db_password`에서 인증 자격 증명을 직접 읽어 다음 설정으로 SurrealDB를 시작합니다.

- 내부 리슨 엔드포인트: `0.0.0.0:8000`
- 사용자: `${LAB_OPEN_NOTEBOOK_SURREALDB_USERNAME}`(기본 `surrealdb_admin`)
- 저장소 엔진: `rocksdb:/mydata/db.db`

#### Usage

##### Prerequisites

런타임 이미지 고정 값은 [Dockerfile](Dockerfile)과 [Compose](../docker-compose.yml)에 선언되어 있습니다. [버전 레지스트리](../../../infra/tech-stack.versions.json)는 파생된 Compose 이미지 프로젝션입니다.

| Component | Source | Target Version | Notes |
| --- | --- | --- | --- |
| `surrealdb` | [Dockerfile](Dockerfile) | SurrealDB v2 | Open Notebook 호환을 위해 Dockerfile의 정확한 v2 artifact 사용 |

##### Selected Start

1. 이미지 변경을 제안하기 전에 [Dockerfile](Dockerfile)과 [docker-entrypoint.sh](docker-entrypoint.sh)를 검토합니다.
2. 빌드가 별도로 승인되면 저장소 루트에서 `docker compose -f labs/open-notebook/docker-compose.yml --env-file labs/.env --profile lab-open-notebook build surrealdb`를 실행합니다.
3. 업스트림 Open Notebook의 지원이 검증되기 전까지는 기준 이미지를 `v3`으로 올리지 않습니다.
4. 자격 증명은 스크립트나 환경 파일에 절대 하드코딩하지 않습니다.

#### Checks

##### Readiness

- 소스 감사는 Dockerfile과 엔트리포인트를 확인합니다. 빌드 승인이 있으면 저장소 루트에서 `docker compose -f labs/open-notebook/docker-compose.yml --env-file labs/.env --profile lab-open-notebook build surrealdb`를 실행합니다.
- 승인된 실행 컨테이너의 헬스체크: `/usr/local/bin/surreal is-ready --endpoint http://127.0.0.1:8000`. 이 응답만으로 인증·애플리케이션 쿼리·복구 성공을 증명하지는 않습니다.
- `open_notebook` 컨테이너가 RPC 연결을 성공적으로 수립하는지 확인해 Open Notebook과의 데이터베이스 호환성을 검증합니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [05-databases-and-storage runbooks](../../../docs/05.operations/03.runbooks/15.labs/README.md): RUN-0080 SurrealDB
- [Open Notebook README](../README.md)
- [Documentation index](../../../docs/README.md)
- [Infrastructure index](../../../infra/README.md)

런타임 고정 값은 Compose/Dockerfile 선언이 소유하고 [파생된 Compose 이미지 프로젝션](../../../infra/tech-stack.versions.json)으로 드리프트를 검증합니다.

###### Observability and Recovery
<!-- core-payload-level:4 -->

- **SurrealDB v3 Incompatibility**: 이미지 재빌드 후 `open_notebook`이 연결하거나 쿼리를 실행하지 못하면 기준 이미지가 SurrealDB v3으로 업그레이드되지 않았는지 확인합니다.
- **Secret File Missing**: `surreal_db_password`가 Compose에 선언되어 있고 `/run/secrets/surreal_db_password`에 마운트되어 있는지 확인합니다.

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
