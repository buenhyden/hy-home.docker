---
title: "독립 LAB 문서 정책"
version: "1.3.5"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-26"
layer: "operations"
---

# 독립 LAB 문서 정책

## Responsibility

### Purpose

독립 LAB 문서의 적용 범위의 필수 통제, 승인, 예외와 검토 기준을 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0022-valkey-cluster.md](0022-valkey-cluster.md) | 이 정책은 현재 source 구성을 데이터 보호, 보안, 자원, 수명주기 통제와 독립적으로 검증 가능한 운영 통제에 묶는다. 대상은 `labs/valkey-cluster/docker-compose.yml`의 LAB 전용 Valkey Cluster이다. |
| [0025-cassandra.md](0025-cassandra.md) | 독립 Cassandra LAB의 단일 노드·데이터 보존·인증 경계를 정의한다. HOME 소비자와 공유하지 않는다. |
| [0026-couchdb.md](0026-couchdb.md) | `labs/couchdb/docker-compose.yml`의 CouchDB 3노드 LAB cluster의 loopback 접근, Docker Secret credential, 백업·복구와 제거 기준을 정의한다. |
| [0027-mongodb.md](0027-mongodb.md) | `labs/mongodb/docker-compose.yml`의 MongoDB replica set LAB의 `mongodb` profile, Docker Secret credential, 백업·복구와 제거 기준을 정의한다. |
| [0031-postgresql-cluster.md](0031-postgresql-cluster.md) | `labs/postgresql-ha/docker-compose.yml`의 PostgreSQL HA LAB(etcd·Patroni·HAProxy)의 `postgres-ha` profile, 접근 경계, 백업·복구 기준을 정의한다. |
| [0033-neo4j.md](0033-neo4j.md) | 독립 LAB `labs/neo4j/docker-compose.yml`의 단일 Community Neo4j `lab-neo4j` profile, loopback 접근 경계, LAB secret(`LAB-045`), 오프라인 백업·복구 기준을 정의한다. |
| [0057-open-webui.md](0057-open-webui.md) | Open WebUI LAB의 native OIDC, LAB 경계, data·secret 취급과 HOME 잔여 상태 퇴역 승인을 통제한다. |
| [0062-locust.md](0062-locust.md) | Locust는 독립 LAB capability이며, 이 정책은 test target 보호와 검토되지 않은 load·credential 수집·오해를 부르는 성능 증거를 막는다. |
| [0066-sonarqube.md](0066-sonarqube.md) | 이 정책은 독립 LAB `labs/sonarqube/docker-compose.yml`의 SonarQube Community Build 배포를 다룬다. |
| [0069-terrakube.md](0069-terrakube.md) | Terrakube LAB의 기동, native OIDC, provider 권한, LAB 전용 데이터, 복구, 업그레이드, 제거를 통제한다. |
| [0070-mail.md](0070-mail.md) | Stalwart는 독립 LAB `labs/stalwart/docker-compose.yml`의 메일 서비스다. |
| [0073-open-notebook.md](0073-open-notebook.md) | Open Notebook LAB의 비밀번호·암호화 키 보관, LAB 경계와 모델 provider 범위를 통제한다. |
| [0080-surrealdb.md](0080-surrealdb.md) | Open Notebook LAB 전용 SurrealDB의 호스트 게시 없음과 LAB network 경계를 통제한다. |
| [0089-jupyterlab.md](0089-jupyterlab.md) | JupyterLab LAB은 임의의 코드를 실행한다. mandatory token, loopback 게시, 단일 사용자와 work directory 보존을 통제한다. |
| [0090-dbt.md](0090-dbt.md) | dbt LAB의 권한은 source 읽기와 target schema 소유로 제한하며 HOME dev-pg endpoint는 별도 승인으로만 연다. |
| [0092-wiremock.md](0092-wiremock.md) | 독립 LAB `labs/wiremock/docker-compose.yml`의 기능·부하 모드 선택, loopback 노출, 합성 stub, request journal 통제를 정의한다. |
| [0093-pact-broker.md](0093-pact-broker.md) | 독립 LAB `labs/pact-broker/docker-compose.yml`의 전용 PostgreSQL, Basic 인증, loopback 노출, LAB 자격 증명(`LAB-046`·`LAB-047`) 경계를 정의한다. |
| [0094-lakehouse.md](0094-lakehouse.md) | lakehouse LAB 엔진의 identity 범위, 파괴적 유지보수, 테스트 데이터 분리와 HOME catalog endpoint 승인을 통제한다. |
| [0097-superset.md](0097-superset.md) | Superset LAB의 native OIDC 로그인, role 부여, 자격 증명 처리와 HOME mng-pg endpoint 승인을 통제한다. |
| [0107-lab-promotion.md](0107-lab-promotion.md) | LAB 구조, 승격 manifest, secret, 목적지 규칙, readiness 규칙과 host reserve를 정한다. |
| [0101-storybook.md](0101-storybook.md) | 공유 Storybook은 검토된 UI 구성요소의 정적 문서 origin이고, `storybook-mcp`는 같은 빌드의 manifest를 다른 워크스페이스의 Codex·Claude Code에 제공하는 원격 문서 MCP다. 소비자는 hy-home.doc |
| [0108-kafka-cluster.md](0108-kafka-cluster.md) | Kafka LAB의 cluster ID 분리, internal network, 데이터 경로와 승격 경계를 통제한다. |
| [0109-opensearch-cluster.md](0109-opensearch-cluster.md) | OpenSearch LAB의 LAB secret·인증서, internal network, 데이터 경로와 승격 경계를 통제한다. |

이동 대상은 LAB 관련 운영 문서다. 서비스 소스는 저장소 루트 `labs/`가 소유한다.
문서 이동은 LAB 서비스 기동, 배포, 비밀번호 변경, 데이터 이동·삭제 또는 복구 실행을 뜻하지 않는다.

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 정책 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
