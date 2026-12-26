---
title: "독립 LAB 문서 런북"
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

# 독립 LAB 문서 런북

## Responsibility

### Purpose

독립 LAB 문서의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0022-valkey-cluster.md](0022-valkey-cluster.md) | LAB 전용 Valkey Cluster(`labs/valkey-cluster/docker-compose.yml`)의 정적 점검, 백업 계획, 격리 복원 절차를 다룬다. |
| [0025-cassandra.md](0025-cassandra.md) | 독립 Cassandra 단일 노드 LAB의 정적 점검과 승인 후 read-only triage 순서다. 이번 변경에서 실제 서비스·데이터를 실행하지 않았다. |
| [0026-couchdb.md](0026-couchdb.md) | 범위: LAB 전용 CouchDB 3노드 cluster의 상태, cluster-init 결과, membership, 격리 network의 route 한계를 점검한다. 이 런북은 현재 compose에 맞는 점검 순서와, 별도 승인 후 수행할 fresh |
| [0027-mongodb.md](0027-mongodb.md) | 범위: LAB 전용 MongoDB replica set의 상태, init job 결과, Mongo Express 접속을 파괴적 데이터 작업 없이 점검한다. 이 런북은 현재 compose에 맞는 점검 순서와, 별도 승인 후 수행할 oplog-consis |
| [0031-postgresql-cluster.md](0031-postgresql-cluster.md) | 범위: LAB 전용 PostgreSQL HA cluster의 상태, etcd quorum 증상, HAProxy routing, Patroni leadership, init job 상태, exporter readiness를 파괴적 데이터 작업 없이 점검 |
| [0033-neo4j.md](0033-neo4j.md) | 독립 LAB 단일 Community `neo4j`의 health triage, offline dump 격리 복원 rehearsal 및 HOME 잔존 자원 처분 계약을 다룬다. |
| [0057-open-webui.md](0057-open-webui.md) | Open WebUI LAB의 준비·기동·장애 대응과 HOME 컨테이너·volume 퇴역 단계를 다루는 런북이다. |
| [0062-locust.md](0062-locust.md) | Locust LAB 실행 중 target 상태가 나빠지거나 worker 연결이 끊길 때 부하를 멈추고 진단하는 절차다. 시나리오 파일 복구와 승인된 upgrade canary도 다룬다. |
| [0066-sonarqube.md](0066-sonarqube.md) | SonarQube(`sonarqube` service)의 health·DB 연결 장애, 검색 인덱스 복구, 토큰 사고, DB 복원, 업그레이드 절차다. |
| [0069-terrakube.md](0069-terrakube.md) | Terrakube LAB(API·UI·executor·PostgreSQL·Valkey)의 장애 진단, 백업·격리 복원, 업그레이드 절차다. |
| [0070-mail.md](0070-mail.md) | 이 런북은 Stalwart의 listener, 인증, TLS, DNS, queue 장애 진단과 메일박스·설정 복구, 승인된 최초 기동과 업그레이드 절차를 정의한다. |
| [0073-open-notebook.md](0073-open-notebook.md) | Open Notebook LAB의 진단·재시작과 일관된 복구 세트 절차다. |
| [0080-surrealdb.md](0080-surrealdb.md) | Open Notebook LAB 전용 SurrealDB의 헬스 트리아지와 격리 export/import 리허설이다. |
| [0089-jupyterlab.md](0089-jupyterlab.md) | JupyterLab LAB의 시작 실패, 토큰 노출, 커널 정지, 작업 파일 손실, 이미지 업그레이드를 다루는 복구 런북이다. |
| [0090-dbt.md](0090-dbt.md) | dbt LAB의 프로비저닝 실패, 연결·권한 오류, 잘못된 모델 실행, 크리덴셜 교체를 다루는 런북이다. |
| [0092-wiremock.md](0092-wiremock.md) | 독립 LAB WireMock의 기능·부하 모드 이상, stub 404, 매핑 로드 실패, 메모리 한계 대응을 다룬다. |
| [0093-pact-broker.md](0093-pact-broker.md) | 독립 LAB Pact Broker(`pact-broker-pg` 포함)의 상태 점검, 401, DB 복구, 자격 증명 교체를 다룬다. |
| [0094-lakehouse.md](0094-lakehouse.md) | lakehouse LAB의 Spark·Trino·Flink·Great Expectations 실패, 카탈로그 오류, 접근 거부, 테이블 롤백을 다루는 런북이다. |
| [0097-superset.md](0097-superset.md) | Superset LAB의 최초 설정, 로그인 실패, 웹 서버 비정상, 업그레이드를 다루는 런북이다. |
| [0107-lab-promotion.md](0107-lab-promotion.md) | readiness 검사 실행과 `add`, `replace-same`, `replace-substitute` 승격 절차를 다룬다. |
| [0101-storybook.md](0101-storybook.md) | 공유 Storybook 정적 origin과 문서 MCP의 빌드, 기동, 검증, 복구를 다루는 런북이다. |
| [0108-kafka-cluster.md](0108-kafka-cluster.md) | Kafka LAB의 정적 점검, `lab.py` 기동·정지, broker 진단과 복구 계획이다. |
| [0109-opensearch-cluster.md](0109-opensearch-cluster.md) | OpenSearch LAB의 정적 점검, `lab.py` 기동·정지, cluster 진단과 복구 계획이다. |

이동 대상은 LAB 관련 운영 문서다. 서비스 소스는 저장소 루트 `labs/`가 소유한다.
문서 이동은 LAB 서비스 기동, 배포, 비밀번호 변경, 데이터 이동·삭제 또는 복구 실행을 뜻하지 않는다.

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
