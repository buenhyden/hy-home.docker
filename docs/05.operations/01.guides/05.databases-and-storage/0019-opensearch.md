---
title: "OpenSearch Usage Guide (retired service)"
version: "4.0.0"
type: "operation/guide"
status: "retired"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-05"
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

개발자, 운영자, 보안 검토자, AI 에이전트가 정상 OpenSearch 단일 구성과 별도 LAB 세 노드 구성을 구분하고 index 작업 전에 policy와 runbook 인계 지점을 확인할 때 읽는다.

##### Outcome

정상 `opensearch`는 선택형 단일 노드다. 정상 root는 `infra/04-data/opensearch/docker-compose.yml`의 `opensearch`와 `opensearch-dashboards`만 include한다. 세 노드 학습 구성과 전용 Dashboard는 별도 [LAB Compose](../../../../labs/opensearch-cluster/docker-compose.yml)와 [LAB 설명](../../../../labs/opensearch-cluster/README.md)에만 있고 HOME 서비스가 아니다. 소스 분리는 실행 중인 서비스를 중지하거나 복구하지 않는다.

개발자, 운영자, 보안 검토자, AI 에이전트를 위한 문서다. 목표는 다음과 같다.

- 정상 root의 단일 구성과 별도 LAB project의 세 노드를 구분한다.
- HTTPS, Docker Secrets, Traefik route, Dashboards route를 이해한다.
- index 작업 전에 policy와 runbook 인계 지점을 확인한다.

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
- [Infra README](../../../../infra/04-data/opensearch/README.md)
- [Compose implementation: infra/04-data/opensearch/docker-compose.yml](../../../../infra/04-data/opensearch/docker-compose.yml)
- [LAB Compose implementation](../../../../labs/opensearch-cluster/docker-compose.yml)
- [LAB 설명](../../../../labs/opensearch-cluster/README.md)

#### Prerequisites

##### Environment

이 가이드가 전제하는 구현과 환경 사실은 아래 항목에 정리한다.

###### Current implementation
<!-- core-payload-level:4 -->

| 항목 | 정상 단일 구성 | 별도 LAB |
| --- | --- | --- |
| 선택 | root `opensearch` profile: `opensearch`, `opensearch-dashboards` | standalone `labs/opensearch-cluster/docker-compose.yml`의 `opensearch-cluster` profile: node1-3, `lab-opensearch-dashboards` |
| 네트워크 | `edge_net`, `obs_net`; 기존 Traefik HTTPS API/Dashboard route | `lab_opensearch_core_net`만 사용; gateway 및 host port 없음 |
| 데이터 | 기존 bind-backed `opensearch-data`, `opensearch-dashboards-data` 보존 | `${LAB_DATA_DIR}/opensearch-cluster/` bind 4개; 정상 데이터 미공유 |
| 인증 | 기존 정상 secret, `${DEFAULT_CERT_DIR}`, OIDC 연동 | 별도 LAB secret과 `${LAB_OPENSEARCH_CERT_DIR}`; 기본 내부 인증만 |
| 구현 | [정상 Compose](../../../../infra/04-data/opensearch/docker-compose.yml) | [LAB Compose](../../../../labs/opensearch-cluster/docker-compose.yml)와 [LAB 설명](../../../../labs/opensearch-cluster/README.md) |

정상 custom Dockerfile은 OpenSearch 기본 이미지와 exporter plugin을 함께 설치한다. LAB도 같은 Dockerfile을 재사용한다. 양쪽의 실제 이미지 빌드, 인증서 신뢰, health, Dashboard 연결, snapshot/restore는 정적 render로 검증되지 않았다 (미검증). 별도 실행 증거가 나오기 전에는 runtime 준비 상태를 주장하지 않는다. 선택한 service의 resource template과 각 Compose override를 함께 읽고, 같은 호스트의 세 LAB node를 호스트 HA로 간주하지 않는다.

##### Authority

Docker Secret ID는 `opensearch_admin_password`, `opensearch_dashboard_password`, `opensearch_exporter_password`, `opensearch_security_cookie`, `oauth2_proxy_client_secret`이며 API route는 `traefik_opensearch_basicauth_password` basic auth를 거친다. 인증된 cluster 읽기는 Runbook의 private TTY 절차를 따르고 값은 출력하지 않는다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | `준비물과 사용`: 선택한 Compose entrypoint 위치를 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 2 | `준비물과 사용`: Cluster health는 HTTPS와 admin secret으로 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 3 | `준비물과 사용`: 정상 Dashboards만 `opensearch-dashboard.${DEFAULT_URL}` Traefik host rule을 사용한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 4 | `준비물과 사용`: 인덱스는 도메인별 패턴(예: `logs-*-*`)을 따른다. | 문서에 기록 없음 | 문서에 기록 없음 |

###### Actions
<!-- core-payload-level:4 -->

정상 사용 절차는 아래 항목에 정리한다.

###### 준비물과 사용
<!-- core-payload-level:4 -->

- Docker Secrets(ID만): `opensearch`는 `opensearch_admin_password`, `opensearch_dashboard_password`, `opensearch_exporter_password`, `opensearch_security_cookie`; `opensearch-dashboards`는 `opensearch_dashboard_password`, `opensearch_security_cookie`, `oauth2_proxy_client_secret`. API route는 추가로 Traefik `opensearch-auth@file` basic auth(`traefik_opensearch_basicauth_password`)를 거친다.
- 정상 인증서 bind 경로와 별도 LAB 인증서 경로
- `infra/04-data/opensearch/docker-compose.yml`, `labs/opensearch-cluster/docker-compose.yml`

1. 선택한 Compose entrypoint 위치를 확인한다.

   ```bash
   test -f infra/04-data/opensearch/docker-compose.yml
   test -f labs/opensearch-cluster/docker-compose.yml
   ```

2. Cluster health는 HTTPS와 admin secret으로 확인한다. 인증된 cluster 읽기는 [해당 Runbook](../../03.runbooks/05.databases-and-storage/0019-opensearch.md#steps)의 private TTY/client prompt 절차를 따른다. source build/config 한계를 해결·검증하기 전에는 성공을 가정하지 않는다.
3. 정상 Dashboards만 `opensearch-dashboard.${DEFAULT_URL}` Traefik host rule을 사용한다. LAB Dashboard에는 그 route가 없다.
4. 인덱스는 도메인별 패턴을 따른다(예: `logs-*-*`).

###### Exceptions
<!-- core-payload-level:4 -->

특수 사례와 한계는 아래 항목에 정리한다.

###### 주의점
<!-- core-payload-level:4 -->

- 정상 project의 `opensearch`와 별도 LAB project의 `opensearch-node1..3`을 혼용하지 않는다.
- HTTP로 `9200`을 호출하지 않는다.
- admin password를 command line literal이나 문서에 남기지 않는다.

##### Expected Results

- `test -f infra/04-data/opensearch/docker-compose.yml`
- `test -f labs/opensearch-cluster/docker-compose.yml`
- `docker compose --env-file labs/.env.example -f labs/opensearch-cluster/docker-compose.yml --profile opensearch-cluster config --quiet`
- 원격 PR public `changed` 검사 ([quality policy](../../../00.workspace/04.quality/validation-routing.md#canonical-delivery-phase-matrix))

#### Troubleshooting

##### Symptoms

- `opensearch`가 healthy가 되지 않음: healthcheck는 `https://localhost:9200/_cluster/health?wait_for_status=yellow`를 admin secret으로 호출한다. 인증서 bind(`${DEFAULT_CERT_DIR}`)와 secret 파일 존재를 먼저 확인하고 [Runbook](../../03.runbooks/05.databases-and-storage/0019-opensearch.md#steps)으로 넘긴다.
- Dashboards가 시작하지 않음: `opensearch-dashboards`는 `opensearch`의 `service_healthy`를 기다린다. API 상태부터 확인한다.
- API route 401: `opensearch-auth@file` basic auth가 OpenSearch 인증 앞에 있다.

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
