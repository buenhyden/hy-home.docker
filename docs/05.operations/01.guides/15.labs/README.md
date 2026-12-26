---
title: "독립 LAB 문서 가이드"
version: "1.3.6"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-26"
layer: "operations"
---

# 독립 LAB 문서 가이드

## Responsibility

### Purpose

독립 LAB 문서의 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0022-valkey-cluster.md](0022-valkey-cluster.md) | 이 가이드는 선택적 six-node Valkey Cluster 실습을 설명한다. 모든 node가 Docker host 하나를 공유하므로 POL-0107은 모든 service를 **LAB**으로 분류한다. 이 cluster는 HOME workflow brok |
| [0025-cassandra.md](0025-cassandra.md) | 독립 `labs/cassandra/docker-compose.yml`은 공식 `labs/cassandra/docker-compose.yml`에 선언된 공식 Cassandra 이미지의 단일 `cassandra-node1` 실습용 정의다. HOME root는 include하지 않으며 확인된 HOME 소비자는 |
| [0026-couchdb.md](0026-couchdb.md) | 이 문서는 CouchDB Compose 구현의 3노드 클러스터 사용 기준을 설명한다. `couchdb-1`, `couchdb-2`, `couchdb-3`, `couchdb-cluster-init`는 정확히 `couchdb` profile과 선언된 ne |
| [0027-mongodb.md](0027-mongodb.md) | 이 문서는 MongoDB Compose 구현의 replica set 사용 기준을 설명한다. 여섯 서비스는 모두 정확히 `mongodb` profile과 선언된 network에서 동작한다. frozen classification은 `LAB`이고 두 da |
| [0031-postgresql-cluster.md](0031-postgresql-cluster.md) | 이 문서는 PostgreSQL cluster Compose 구현의 etcd/Patroni/HAProxy stack을 설명한다. 열한 서비스는 모두 exact `postgres-ha` profile에서 동작한다. frozen classification은 |
| [0033-neo4j.md](0033-neo4j.md) | 독립 LAB `labs/neo4j/docker-compose.yml`의 단일 Community `neo4j`(`lab-neo4j` profile) 구성, loopback 게시, secret, healthcheck를 설명한다(2026-12-26 HOME에서 이전). |
| [0057-open-webui.md](0057-open-webui.md) | 독립 LAB `labs/open-webui/docker-compose.yml`의 채팅·RAG 웹 애플리케이션이다. gateway route 없이 loopback port로 게시하며 Ollama와 Keycloak은 LAB 입력으로만 찾는다. |
| [0062-locust.md](0062-locust.md) | Locust는 `labs/locust/docker-compose.yml`의 `lab-locust-master`와 `lab-locust-worker`로 구성된 독립 LAB 분산 부하 생성기다. HOME root Compose와 `testing` profile에는 포함되지 않는다. |
| [0066-sonarqube.md](0066-sonarqube.md) | SonarQube Community Build는 독립 LAB `labs/sonarqube/docker-compose.yml`(project `hy-home-lab-sonarqube`)의 `sonarqube` service로 운영하는 코드 품질·SAST 도구다. |
| [0069-terrakube.md](0069-terrakube.md) | 독립 LAB `labs/terrakube/docker-compose.yml`의 IaC 협업 플랫폼이다. 자체 PostgreSQL·Valkey·로컬 state를 쓰고 gateway route 없이 loopback port로 게시한다. |
| [0070-mail.md](0070-mail.md) | 이 가이드는 독립 LAB `labs/stalwart/docker-compose.yml`(project `hy-home-lab-stalwart`)의 메일 서버 Stalwart 구성, 네트워크 경계, 일반 사용 방법을 설명한다. |
| [0073-open-notebook.md](0073-open-notebook.md) | 독립 LAB `labs/open-notebook`의 노트북 워크스페이스다. gateway route 없이 LAB bind 주소로 게시하며 전용 SurrealDB를 함께 쓴다. |
| [0080-surrealdb.md](0080-surrealdb.md) | Open Notebook LAB 전용 SurrealDB v2의 구성·연결·백업 전제다. |
| [0089-jupyterlab.md](0089-jupyterlab.md) | 독립 LAB `labs/jupyterlab/docker-compose.yml`의 token 보호 single-user notebook server이며 LAB profile `jupyterlab`으로 선택한다. gateway route가 없고 MLflow endpoint는 선택 입력이다. |
| [0090-dbt.md](0090-dbt.md) | 독립 LAB `labs/dbt/docker-compose.yml`의 command-line 변환 작업이다. HOME dev-pg는 필수 LAB 입력 endpoint로만 지정하며 승인 전에는 렌더링 전용이다. |
| [0092-wiremock.md](0092-wiremock.md) | 독립 LAB `labs/wiremock/docker-compose.yml`의 `lab-wiremock` 기능·부하 모드, 추적 stub, loopback admin 경계를 설명한다(2026-12-26 HOME에서 이전). |
| [0093-pact-broker.md](0093-pact-broker.md) | 독립 LAB `labs/pact-broker/docker-compose.yml`의 자체 PostgreSQL 포함 계약 저장소(`lab-pact-broker`) 게시·검증 흐름과 인증 경계를 설명한다(2026-12-26 HOME에서 이전). |
| [0094-lakehouse.md](0094-lakehouse.md) | 독립 LAB `labs/lakehouse/docker-compose.yml`의 Iceberg 엔진(Spark·Trino·Flink·Great Expectations)과 table bucket 작업이다. HOME SeaweedFS S3·REST catalog는 필수 LAB 입력 endpoint로만 지정한다. |
| [0097-superset.md](0097-superset.md) | 독립 LAB `labs/superset/docker-compose.yml`의 BI 웹 애플리케이션이다. gateway route 없이 loopback port로 게시하며 HOME mng-pg와 Keycloak은 LAB 입력으로만 찾는다. |
| [0101-storybook.md](0101-storybook.md) | 공유 Storybook은 `labs/storybook/nextjs`의 UI story와 문서를 읽기 전용 정적 origin(`storybook`)과 문서 MCP(`storybook-mcp`)로 제공하는 독립 LAB이다(2026-12-10 HOME에서 이전). |
| [0108-kafka-cluster.md](0108-kafka-cluster.md) | 독립 LAB의 세 broker KRaft cluster와 Schema Registry·Connect 사용 전제다. HOME 단일 broker는 유지한다. |
| [0109-opensearch-cluster.md](0109-opensearch-cluster.md) | 독립 LAB의 세 node cluster와 Dashboards 사용 전제다. HOME 단일 node는 2026-12-05 퇴역했다. |

이동 대상은 LAB 관련 운영 문서다. 서비스 소스는 저장소 루트 `labs/`가 소유한다.
문서 이동은 LAB 서비스 기동, 배포, 비밀번호 변경, 데이터 이동·삭제 또는 복구 실행을 뜻하지 않는다.

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 가이드 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
