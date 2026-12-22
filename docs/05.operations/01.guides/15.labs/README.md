---
title: "독립 LAB 문서 가이드"
version: "1.3.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
---

# 독립 LAB 문서 가이드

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

#### Responsibility

##### Purpose

###### Purpose and Readers
<!-- core-payload-level:4 -->

독립 LAB 문서의 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.

###### Inputs and Outputs
<!-- core-payload-level:4 -->

이 폴더는 아래 문서의 가이드 역할만 소유한다. 구현과 운영 결과는 각 소유 문서와 Task에서 확인한다.

##### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| `0022-valkey-cluster.md` | 이 가이드는 선택적 six-node Valkey Cluster 실습을 설명한다. 모든 node가 Docker host 하나를 공유하므로 POL-0107은 모든 service를 **LAB**으로 분류한다. 이 cluster는 HOME workflow brok |
| `0025-cassandra.md` | 독립 `labs/cassandra/docker-compose.yml`은 공식 `labs/cassandra/docker-compose.yml`에 선언된 공식 Cassandra 이미지의 단일 `cassandra-node1` 실습용 정의다. HOME root는 include하지 않으며 확인된 HOME 소비자는 |
| `0026-couchdb.md` | 이 문서는 CouchDB Compose 구현의 3노드 클러스터 사용 기준을 설명한다. `couchdb-1`, `couchdb-2`, `couchdb-3`, `couchdb-cluster-init`는 정확히 `couchdb` profile과 선언된 ne |
| `0027-mongodb.md` | 이 문서는 MongoDB Compose 구현의 replica set 사용 기준을 설명한다. 여섯 서비스는 모두 정확히 `mongodb` profile과 선언된 network에서 동작한다. frozen classification은 `LAB`이고 두 da |
| `0031-postgresql-cluster.md` | 이 문서는 PostgreSQL cluster Compose 구현의 etcd/Patroni/HAProxy stack을 설명한다. 열한 서비스는 모두 exact `postgres-ha` profile에서 동작한다. frozen classification은 |
| `0057-open-webui.md` | 독립 LAB `labs/open-webui/docker-compose.yml`의 채팅·RAG 웹 애플리케이션이다. gateway route 없이 loopback port로 게시하며 Ollama와 Keycloak은 LAB 입력으로만 찾는다. |
| `0062-locust.md` | Locust는 `labs/locust/docker-compose.yml`의 `lab-locust-master`와 `lab-locust-worker`로 구성된 독립 LAB 분산 부하 생성기다. HOME root Compose와 `testing` profile에는 포함되지 않는다. |
| `0066-sonarqube.md` | SonarQube Community Build는 독립 LAB `labs/sonarqube/docker-compose.yml`(project `hy-home-lab-sonarqube`)의 `sonarqube` service로 운영하는 코드 품질·SAST 도구다. |
| `0069-terrakube.md` | 독립 LAB `labs/terrakube/docker-compose.yml`의 IaC 협업 플랫폼이다. 자체 PostgreSQL·Valkey·로컬 state를 쓰고 gateway route 없이 loopback port로 게시한다. |
| `0070-mail.md` | 이 가이드는 독립 LAB `labs/stalwart/docker-compose.yml`(project `hy-home-lab-stalwart`)의 메일 서버 Stalwart 구성, 네트워크 경계, 일반 사용 방법을 설명한다. |
| `0073-open-notebook.md` | 독립 LAB `labs/open-notebook`의 노트북 워크스페이스다. gateway route 없이 LAB bind 주소로 게시하며 전용 SurrealDB를 함께 쓴다. |
| `0080-surrealdb.md` | Open Notebook LAB 전용 SurrealDB v2의 구성·연결·백업 전제다. |
| `0089-jupyterlab.md` | 독립 LAB `labs/jupyterlab/docker-compose.yml`의 token 보호 single-user notebook server이며 LAB profile `jupyterlab`으로 선택한다. gateway route가 없고 MLflow endpoint는 선택 입력이다. |
| `0090-dbt.md` | 독립 LAB `labs/dbt/docker-compose.yml`의 command-line 변환 작업이다. HOME dev-pg는 필수 LAB 입력 endpoint로만 지정하며 승인 전에는 렌더링 전용이다. |
| `0094-lakehouse.md` | 독립 LAB `labs/lakehouse/docker-compose.yml`의 Iceberg 엔진(Spark·Trino·Flink·Great Expectations)과 table bucket 작업이다. HOME SeaweedFS S3·REST catalog는 필수 LAB 입력 endpoint로만 지정한다. |
| `0097-superset.md` | 독립 LAB `labs/superset/docker-compose.yml`의 BI 웹 애플리케이션이다. gateway route 없이 loopback port로 게시하며 HOME mng-pg와 Keycloak은 LAB 입력으로만 찾는다. |
| `0101-storybook.md` | 공유 Storybook은 `labs/storybook/nextjs`의 UI story와 문서를 읽기 전용 정적 origin(`storybook`)과 문서 MCP(`storybook-mcp`)로 제공하는 독립 LAB이다(2026-12-10 HOME에서 이전).  |
| `0108-kafka-cluster.md` | 독립 LAB의 세 broker KRaft cluster와 Schema Registry·Connect 사용 전제다. HOME 단일 broker는 유지한다. |
| `0109-opensearch-cluster.md` | 독립 LAB의 세 node cluster와 Dashboards 사용 전제다. HOME 단일 node는 2026-12-05 퇴역했다. |

###### Current Items
<!-- core-payload-level:4 -->

| 문서 | 식별자 | 한 줄 역할 |
| --- | --- | --- |
| [Valkey Cluster Usage Guide](0022-valkey-cluster.md) | `GDE-0022` | 이 가이드는 선택적 six-node Valkey Cluster 실습을 설명한다. 모든 node가 Docker host 하나를 공유하므로 POL-0107은 모든 service를 **LAB**으로 분류한다. 이 cluster는 HOME workflow brok |
| [Cassandra Usage Guide](0025-cassandra.md) | `GDE-0025` | 독립 `labs/cassandra/docker-compose.yml`은 공식 `labs/cassandra/docker-compose.yml`에 선언된 공식 Cassandra 이미지의 단일 `cassandra-node1` 실습용 정의다. HOME root는 include하지 않으며 확인된 HOME 소비자는 |
| [CouchDB Usage Guide](0026-couchdb.md) | `GDE-0026` | 이 문서는 CouchDB Compose 구현의 3노드 클러스터 사용 기준을 설명한다. `couchdb-1`, `couchdb-2`, `couchdb-3`, `couchdb-cluster-init`는 정확히 `couchdb` profile과 선언된 ne |
| [MongoDB Usage Guide](0027-mongodb.md) | `GDE-0027` | 이 문서는 MongoDB Compose 구현의 replica set 사용 기준을 설명한다. 여섯 서비스는 모두 정확히 `mongodb` profile과 선언된 network에서 동작한다. frozen classification은 `LAB`이고 두 da |
| [PostgreSQL Cluster Usage Guide](0031-postgresql-cluster.md) | `GDE-0031` | 이 문서는 PostgreSQL cluster Compose 구현의 etcd/Patroni/HAProxy stack을 설명한다. 열한 서비스는 모두 exact `postgres-ha` profile에서 동작한다. frozen classification은 |
| [Open WebUI Usage Guide](0057-open-webui.md) | `GDE-0057` | 독립 LAB `labs/open-webui/docker-compose.yml`의 채팅·RAG 웹 애플리케이션이다. gateway route 없이 loopback port로 게시하며 Ollama와 Keycloak은 LAB 입력으로만 찾는다. |
| [Locust Usage Guide](0062-locust.md) | `GDE-0062` | Locust는 `labs/locust/docker-compose.yml`의 `lab-locust-master`와 `lab-locust-worker`로 구성된 독립 LAB 분산 부하 생성기다. HOME root Compose와 `testing` profile에는 포함되지 않는다. |
| [SonarQube Usage Guide](0066-sonarqube.md) | `GDE-0066` | SonarQube Community Build는 독립 LAB `labs/sonarqube/docker-compose.yml`(project `hy-home-lab-sonarqube`)의 `sonarqube` service로 운영하는 코드 품질·SAST 도구다. |
| [Terrakube Usage Guide](0069-terrakube.md) | `GDE-0069` | 독립 LAB `labs/terrakube/docker-compose.yml`의 IaC 협업 플랫폼이다. 자체 PostgreSQL·Valkey·로컬 state를 쓰고 gateway route 없이 loopback port로 게시한다. |
| [Stalwart Mail Server Guide](0070-mail.md) | `GDE-0070` | 이 가이드는 독립 LAB `labs/stalwart/docker-compose.yml`(project `hy-home-lab-stalwart`)의 메일 서버 Stalwart 구성, 네트워크 경계, 일반 사용 방법을 설명한다. |
| [Open Notebook LAB Usage Guide](0073-open-notebook.md) | `GDE-0073` | 독립 LAB `labs/open-notebook`의 노트북 워크스페이스다. gateway route 없이 LAB bind 주소로 게시하며 전용 SurrealDB를 함께 쓴다. |
| [SurrealDB LAB Guide](0080-surrealdb.md) | `GDE-0080` | Open Notebook LAB 전용 SurrealDB v2의 구성·연결·백업 전제다. |
| [JupyterLab Usage Guide](0089-jupyterlab.md) | `GDE-0089` | 독립 LAB `labs/jupyterlab/docker-compose.yml`의 token 보호 single-user notebook server이며 LAB profile `jupyterlab`으로 선택한다. gateway route가 없고 MLflow endpoint는 선택 입력이다. |
| [dbt Usage Guide](0090-dbt.md) | `GDE-0090` | 독립 LAB `labs/dbt/docker-compose.yml`의 command-line 변환 작업이다. HOME dev-pg는 필수 LAB 입력 endpoint로만 지정하며 승인 전에는 렌더링 전용이다. |
| [Lakehouse Usage Guide](0094-lakehouse.md) | `GDE-0094` | 독립 LAB `labs/lakehouse/docker-compose.yml`의 Iceberg 엔진(Spark·Trino·Flink·Great Expectations)과 table bucket 작업이다. HOME SeaweedFS S3·REST catalog는 필수 LAB 입력 endpoint로만 지정한다. |
| [Superset Usage Guide](0097-superset.md) | `GDE-0097` | 독립 LAB `labs/superset/docker-compose.yml`의 BI 웹 애플리케이션이다. gateway route 없이 loopback port로 게시하며 HOME mng-pg와 Keycloak은 LAB 입력으로만 찾는다. |
| [Storybook LAB Usage Guide](0101-storybook.md) | `GDE-0101` | 공유 Storybook은 `labs/storybook/nextjs`의 UI story와 문서를 읽기 전용 정적 origin(`storybook`)과 문서 MCP(`storybook-mcp`)로 제공하는 독립 LAB이다(2026-12-10 HOME에서 이전).  |
| [Kafka Cluster LAB Usage Guide](0108-kafka-cluster.md) | `GDE-0108` | 독립 LAB의 세 broker KRaft cluster와 Schema Registry·Connect 사용 전제다. HOME 단일 broker는 유지한다. |
| [OpenSearch Cluster LAB Usage Guide](0109-opensearch-cluster.md) | `GDE-0109` | 독립 LAB의 세 node cluster와 Dashboards 사용 전제다. HOME 단일 node는 2026-12-05 퇴역했다. |

###### Classification
<!-- core-payload-level:4 -->

이 폴더의 문서는 모두 가이드 역할이며 `GDE-NNNN` 식별자를 쓴다. 같은 subject의 다른 역할 문서는 있는 경우 같은 번호와 slug로 다른 역할 폴더에 있다.

##### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [상위 가이드 분류](../README.md)
- [운영 문서](../../README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [문서 작성 계약](../../../00.workspace/03.process/0003-documentation-protocol.md)
- [README 템플릿](../../../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Create and Review
<!-- core-payload-level:4 -->

1. 식별자와 문서 제목으로 대상을 고른다.
2. 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.
3. 변경 시 원래 식별자와 생성일을 보존하고 이 목록과 현재 링크를 함께 갱신한다.
4. 문서 경로·메타데이터·링크·운영 카탈로그 검사와 소유 Task의 실제 검증 결과를 확인한다.

이동 대상은 LAB 관련 운영 문서다. 서비스 소스는 저장소 루트 `labs/`가 소유한다.
문서 이동은 LAB 서비스 기동, 배포, 비밀번호 변경, 데이터 이동·삭제 또는 복구 실행을 뜻하지 않는다.

###### Transition and Exit
<!-- core-payload-level:4 -->

문서는 `operational-policy` 수명주기(draft, in-review, active, deprecated, superseded, retired)를 따른다. superseded 또는 retired에 이른 문서는 [은퇴 전제 조건](../../../00.workspace/03.process/0003-documentation-protocol.md#retirement-preconditions)을 모두 충족할 때에만 남아야 할 내용을 소유 문서에 요약한 뒤 삭제하고, 번호를 Registry `reserved_history`에 추가하며, 이 목록의 행과 링크를 같은 변경에서 제거한다.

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
