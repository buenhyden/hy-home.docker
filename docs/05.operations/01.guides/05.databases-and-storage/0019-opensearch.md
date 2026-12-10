---
title: "OpenSearch Usage Guide (retired service)"
version: "4.1.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-06"
layer: "operations"
artifact_id: "GDE-0019"
parent_ids:
- "POL-0019"
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# OpenSearch Usage Guide

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

> **퇴역:** HOME 단일 node OpenSearch와 Dashboards는 2026-12-05 퇴역했다(SPEC-0276 TSK-0039). 이 문서는 퇴역 기록이며 현재 절차가 아니다. 검색 실험은 [OpenSearch cluster LAB](../15.labs/0109-opensearch-cluster.md)을 쓴다. HOME 데이터는 소유자가 정할 때까지 그대로 둔다.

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

개발자, 운영자, 보안 검토자, AI 에이전트가 2026-12-05 퇴역한 HOME 단일 OpenSearch의 기록을 확인할 때 읽는다. 현재 OpenSearch 작업은 [OpenSearch cluster LAB Guide](../15.labs/0109-opensearch-cluster.md)(`GDE-0109`)를 따른다.

##### Outcome

HOME의 선택형 단일 노드 `opensearch`와 `opensearch-dashboards`(`infra/04-data/opensearch/docker-compose.yml`)는 2026-12-05 퇴역했다. Compose 파일, root include, Traefik 경로, secret과 경보는 SPEC-0276 TSK-0039에서 제거됐다. 남은 OpenSearch는 별도 [LAB Compose](../../../../labs/opensearch-cluster/docker-compose.yml)의 세 노드 학습 구성뿐이며 HOME 서비스가 아니다.

개발자, 운영자, 보안 검토자, AI 에이전트를 위한 문서다. 목표는 다음과 같다.

- HOME 단일 구성이 퇴역했고 다시 켜는 절차가 없다는 것을 확인한다.
- 퇴역 전 구성(HTTPS, Docker Secrets, Traefik route)을 기록으로만 참고한다.
- 현재 OpenSearch 작업은 `GDE-0109`, `POL-0109`, `RUN-0109`로 넘긴다.

###### Boundaries
<!-- core-payload-level:4 -->

- Declared parent: [OpenSearch Operations Policy](../../02.policies/05.databases-and-storage/0019-opensearch.md) (`POL-0019`)
- Governing authority: [OpenSearch Operations Policy](../../02.policies/05.databases-and-storage/0019-opensearch.md) (`AD-0012`)
- Subject peers: [Policy](../../02.policies/05.databases-and-storage/0019-opensearch.md) (`POL-0019`), [Runbook](../../03.runbooks/05.databases-and-storage/0019-opensearch.md) (`RUN-0019`)

- [OpenSearch snapshot and restore](https://docs.opensearch.org/latest/tuning-your-cluster/availability-and-recovery/snapshots/snapshot-restore/)
- [OpenSearch upgrade guidance](https://docs.opensearch.org/latest/install-and-configure/upgrade-opensearch/index/)
- [OpenSearch source and Apache-2.0 licence](https://github.com/opensearch-project/OpenSearch)
- Runtime pins: Compose/Dockerfile 선언이 authoritative하며, [derived Compose image projection](../../../../infra/tech-stack.versions.json)이 drift 검증을 제공한다.
- [Operations guides index](../../README.md)
- [Operations policy](../../02.policies/05.databases-and-storage/0019-opensearch.md)
- [Recovery runbook](../../03.runbooks/05.databases-and-storage/0019-opensearch.md)
- [LAB README](../../../../labs/opensearch-cluster/README.md)
- [LAB Compose: labs/opensearch-cluster/docker-compose.yml](../../../../labs/opensearch-cluster/docker-compose.yml)
- [LAB Compose implementation](../../../../labs/opensearch-cluster/docker-compose.yml)
- [LAB 설명](../../../../labs/opensearch-cluster/README.md)

#### Prerequisites

##### Environment

이 가이드가 전제하는 구현과 환경 사실은 아래 항목에 정리한다.

###### Current implementation
<!-- core-payload-level:4 -->

| 항목 | 퇴역한 HOME 단일 구성(기록) | 별도 LAB(현재, `0109`가 소유) |
| --- | --- | --- |
| 선택 | 퇴역 전 root `opensearch` profile: `opensearch`, `opensearch-dashboards`(제거됨) | standalone `labs/opensearch-cluster/docker-compose.yml`의 `opensearch-cluster` profile: node1-3, `lab-opensearch-dashboards` |
| 네트워크 | 퇴역 전 `edge_net`, `obs_net`과 Traefik HTTPS API/Dashboard route(제거됨) | `lab_opensearch_core_net`만 사용; gateway 및 host port 없음 |
| 데이터 | 퇴역 전 bind-backed `opensearch-data`, `opensearch-dashboards-data`. 삭제 여부는 소유자 결정(TSK-0039) | `${LAB_DATA_DIR}/opensearch-cluster/` bind 4개; HOME 데이터 미공유 |
| 인증 | 퇴역 전 HOME secret, `${DEFAULT_CERT_DIR}`, OIDC 연동. secret catalog 행은 퇴역 처리됨 | 별도 LAB secret과 `${LAB_OPENSEARCH_CERT_DIR}`; 기본 내부 인증만 |
| 구현 | HOME 서비스는 2026-12-05 퇴역(SPEC-0276 TSK-0039) | [LAB Compose](../../../../labs/opensearch-cluster/docker-compose.yml)와 [LAB 설명](../../../../labs/opensearch-cluster/README.md) |

퇴역 전 HOME custom Dockerfile은 OpenSearch 기본 이미지와 exporter plugin을 함께 설치했다. 지금은 LAB의 [Dockerfile](../../../../labs/opensearch-cluster/Dockerfile)만 남아 있다. 양쪽의 실제 이미지 빌드, 인증서 신뢰, health, Dashboard 연결, snapshot/restore는 정적 render로 검증되지 않았다 (미검증). 별도 실행 증거가 나오기 전에는 runtime 준비 상태를 주장하지 않는다. 선택한 service의 resource template과 각 Compose override를 함께 읽고, 같은 호스트의 세 LAB node를 호스트 HA로 간주하지 않는다.

##### Authority

퇴역 전 HOME은 Docker Secret `opensearch_admin_password`, `opensearch_dashboard_password`, `opensearch_exporter_password`, `opensearch_security_cookie`, `oauth2_proxy_client_secret`와 API route basic auth `traefik_opensearch_basicauth_password`를 썼다. 이 secret과 route는 TSK-0039에서 퇴역했다. LAB secret은 `POL-0109`를 따른다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | `준비물과 사용`: 선택한 Compose entrypoint 위치를 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 2 | `준비물과 사용`: Cluster health는 HTTPS와 admin secret으로 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 3 | `준비물과 사용`: HOME Dashboards route `opensearch-dashboard.${DEFAULT_URL}`는 퇴역했다. LAB Dashboard에는 gateway route가 없다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 4 | `준비물과 사용`: 인덱스는 도메인별 패턴(예: `logs-*-*`)을 따른다. | 문서에 기록 없음 | 문서에 기록 없음 |

###### Actions
<!-- core-payload-level:4 -->

퇴역 뒤 남은 확인 절차는 아래 항목에 정리한다. HOME 서비스를 다시 켜는 절차는 없다.

###### 준비물과 사용
<!-- core-payload-level:4 -->

- 퇴역 전 Docker Secrets(ID만, 기록): `opensearch`는 `opensearch_admin_password`, `opensearch_dashboard_password`, `opensearch_exporter_password`, `opensearch_security_cookie`; `opensearch-dashboards`는 `opensearch_dashboard_password`, `opensearch_security_cookie`, `oauth2_proxy_client_secret`. API route는 추가로 Traefik `opensearch-auth@file` basic auth(`traefik_opensearch_basicauth_password`)를 거친다.
- 별도 LAB 인증서 경로(`POL-0109`)
- `labs/opensearch-cluster/docker-compose.yml`(HOME `infra/04-data/opensearch/`는 제거됨)

1. 선택한 Compose entrypoint 위치를 확인한다.

   ```bash
   test -f labs/opensearch-cluster/docker-compose.yml
   test -f labs/opensearch-cluster/docker-compose.yml
   ```

2. Cluster health는 HTTPS와 admin secret으로 확인한다. 인증된 cluster 읽기는 [해당 Runbook](../../03.runbooks/05.databases-and-storage/0019-opensearch.md#steps)의 private TTY/client prompt 절차를 따른다. source build/config 한계를 해결·검증하기 전에는 성공을 가정하지 않는다.
3. HOME Dashboards route `opensearch-dashboard.${DEFAULT_URL}`는 퇴역했다. LAB Dashboard에는 gateway route가 없다.
4. 인덱스는 도메인별 패턴을 따른다(예: `logs-*-*`).

###### Exceptions
<!-- core-payload-level:4 -->

특수 사례와 한계는 아래 항목에 정리한다.

###### 주의점
<!-- core-payload-level:4 -->

- 퇴역한 HOME `opensearch`를 다시 선언하거나 LAB `opensearch-node1..3`을 HOME 서비스로 다루지 않는다.
- HTTP로 `9200`을 호출하지 않는다.
- admin password를 command line literal이나 문서에 남기지 않는다.

##### Expected Results

- `test -f labs/opensearch-cluster/docker-compose.yml`
- `test -f labs/opensearch-cluster/docker-compose.yml`
- `docker compose --env-file labs/.env.example -f labs/opensearch-cluster/docker-compose.yml --profile opensearch-cluster config --quiet`
- 원격 PR public `changed` 검사 ([quality policy](../../../00.workspace/04.quality/validation-routing.md#canonical-delivery-phase-matrix))

#### Troubleshooting

##### Symptoms

- (퇴역 전 기록) `opensearch`가 healthy가 되지 않음: healthcheck는 `https://localhost:9200/_cluster/health?wait_for_status=yellow`를 admin secret으로 호출한다. 인증서 bind(`${DEFAULT_CERT_DIR}`)와 secret 파일 존재를 먼저 확인하고 [Runbook](../../03.runbooks/05.databases-and-storage/0019-opensearch.md#steps)으로 넘긴다.
- (퇴역 전 기록) Dashboards가 시작하지 않음: `opensearch-dashboards`는 `opensearch`의 `service_healthy`를 기다린다. API 상태부터 확인한다.
- (퇴역 전 기록) API route 401: `opensearch-auth@file` basic auth가 OpenSearch 인증 앞에 있다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

반복 실행 절차, 장애 대응, rollback 또는 escalation 기준은 [recovery runbook](../../03.runbooks/05.databases-and-storage/0019-opensearch.md)을 따른다.

##### Next Action

반복 실행 절차, 장애 대응, rollback, escalation은 [recovery runbook](../../03.runbooks/05.databases-and-storage/0019-opensearch.md)을 따른다.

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
