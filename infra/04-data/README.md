---
title: "데이터 계층 (04-data)"
version: "2.1.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2025-11-12"
---

# 04 데이터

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

데이터 저장·접근 기반 패키지를 서비스 이름으로 바로 배치합니다. 처리·변환·품질
검증·BI는 독립 [LAB](../../labs/README.md)이 담당합니다. 루트 Compose는 정상 HOME 패키지만 include합니다.

###### Audience
<!-- core-payload-level:4 -->

공유 데이터와 선택형 데이터베이스의 operator·maintainer를 위한 인덱스입니다.

###### Scope
<!-- core-payload-level:4 -->

HOME 공유 상태와 개발 DB, 오브젝트·벡터 저장소, OPTIONAL 데이터 플랫폼을
다룹니다. 애플리케이션 업무 로직과 분석 처리의 소유권은 포함하지 않습니다.

###### Structure
<!-- core-payload-level:4 -->

| Package | 역할 | 분류 | 선택·소비 경계 |
| --- | --- | --- | --- |
| [mng-db](mng-db/) | 공유 PostgreSQL·Valkey | HOME | 관리 metadata·세션·큐; 패키지의 profile 참조 |
| [dev-db](dev-db/) | 개발 PostgreSQL·Valkey | OPTIONAL | `dev-data`; 프로젝트별 업무 데이터 provision |
| [seaweedfs](seaweedfs/) | 공유 S3(Iceberg REST catalog는 2026-11-28부터 꺼짐) | HOME | `storage`; 관측·AI·Analytics가 함께 사용 |
| [neo4j](neo4j/) | 그래프 저장소 | OPTIONAL | `graph` |
| [redisinsight](redisinsight/) | Redis/Valkey 관리 UI | OPTIONAL | `admin`, `admin-data`; 대상 데이터는 각 엔진 소유 |
| [qdrant](qdrant/) | 벡터 저장소 | HOME | `ai`, `ai-llm`, `qdrant` |

SurrealDB는 Open Notebook과 함께 독립 LAB [`labs/open-notebook`](../../labs/open-notebook/README.md)으로
옮겼습니다(2026-12-05). HOME 단일 OpenSearch는 같은 날 퇴역했고 다중 노드 실험은 LAB
[`labs/opensearch-cluster`](../../labs/opensearch-cluster/README.md)에 있습니다. Data가 플랫폼의 모든 영속 상태를 소유하는 것은 아닙니다.

RedisInsight `/data`는 민감한 연결·설정 메타데이터를 보관합니다. 저장 비밀번호는
`redisinsight_encryption_key` secret(`RI_ENCRYPTION_KEY`)으로 암호화하며, 이 키와 `/data`는 대상 데이터 백업과 별도로 복구합니다. Gateway·
admin CIDR·SSO 경계를 유지하고 내부 네트워크 접근도 별도로 검토합니다.

##### Interfaces

###### Configuration
<!-- core-payload-level:4 -->

[루트 Compose](../../docker-compose.yml)의 include와 각 패키지의 profile·network·secret 선언을 함께 확인합니다.

###### Security Boundary
<!-- core-payload-level:4 -->

없음: 이 디렉터리는 Compose 서비스나 secret 참조를 직접 선언하지 않으며, 하위 `dev-db/`, `mng-db/`, `neo4j/`, `qdrant/`, `redisinsight/`, `seaweedfs/`가 각자 선언한다.

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

PostgreSQL·Valkey·SeaweedFS·Qdrant와 선택형 데이터 엔진의 버전은 각 패키지 Compose 및 Dockerfile이 소유합니다.

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

- 저장소 루트에서 정확한 profile을 선택합니다. `core`나 디렉터리 이름만으로
  데이터 의존성 전체가 기동되지는 않습니다.
- 모든 상태 소유자는 named consumer, 용량·보존 경계, 엔진 지원 백업, 별도 암호화
  목적지와 격리된 복구 절차가 필요합니다. named volume 자체는 백업이 아닙니다.
- SeaweedFS는 소비자별 bucket identity를 사용합니다. 이전 MinIO 데이터는
  2026-09-25에 폐기했습니다(POL-0021).
- runtime 버전은 각 Compose/Dockerfile 선언을 따릅니다. 서비스별 설정·secret
  참조·운영 문서는 정상 패키지 README에서 찾습니다.

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

`python3 scripts/validation/run-ci-gate.py --profile changed`는 변경 경로에 맞는 검증을 선택합니다. 실행 여부와 종료 코드는 해당 Task에 기록합니다.

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- [독립 LAB 인덱스](../../labs/README.md)

- [인프라 인덱스](../README.md)
- [문서 진입점](../../docs/README.md): Stage 05의 서비스 Guide·Policy·Runbook,
  백업 POL-0021 및 저장 공간 RUN-0035를 확인합니다.

###### Observability and Recovery
<!-- core-payload-level:4 -->

없음: 이 디렉터리는 자체 헬스체크나 관측 대상을 선언하지 않으며, 하위 `dev-db/`, `mng-db/`, `neo4j/`, `qdrant/`, `redisinsight/`, `seaweedfs/`가 각자 선언한다.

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
