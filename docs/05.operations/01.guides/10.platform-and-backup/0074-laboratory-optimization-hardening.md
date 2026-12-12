---
title: "Admin and Experiment Tools Hardening Usage Guide"
version: "2.2.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0074"
parent_ids:
- "POL-0074"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Admin and Experiment Tools Hardening Usage Guide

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

Platform SRE, DevOps Engineer, Security Reviewer가 관리·실험 도구(dozzle, redisinsight, open-notebook, mlflow, jupyterlab)의 최적화·하드닝 변경을 적용할 때 읽는다.

##### Outcome

이 가이드는 Data·Observability·AI·Analytics tier에 흩어진 관리·실험 기능(dozzle, redisinsight,
open-notebook, mlflow, jupyterlab)의 최적화·하드닝 변경을 재현 가능하게 적용하는 기준이다. jupyterlab은 SPEC-0262 이후, open-notebook은 2026-12-05 이후 독립 LAB이며 root에 포함되지 않는다. `12-analytics` tier에는 현재 root가 include하는 패키지가 없으므로 하드닝 검사 인자에 남아 있어도 대상 service가 없다.
관리 UI 보안 경계, 네트워크 표준화, 최소권한 적용, 기준선 검증 절차를 다룬다.
`system-guide | how-to` 유형이다.

대상 독자는 Platform SRE, DevOps Engineer, Security Reviewer다. 목표는 다음과 같다.

- 관리 UI를 서비스별 gateway·allowlist·인증 경계로 정렬한다. Dozzle은 allowlist+native OIDC, RedisInsight는 allowlist+공유 SSO(`sso-errors`, `sso-auth`), Open Notebook은 2026-12-05 독립 LAB `labs/open-notebook`이 되어(SPEC-0276 TSK-0039) gateway route 없이 UI·API를 `LAB_HOST_BIND_IP`에만 게시하고 앱 비밀번호로 보호한다.
- 제거된 dashboard의 직접 노출을 다시 만들지 않는다. 현재 서비스의 승인된 loopback 경계는 개별 정책을 따른다.
- Dozzle의 socket read-only 마운트를 유지하되 Docker API 권한 통제로 보지 않는다.
- Open Notebook LAB은 gateway route 없이 LAB bind 주소에만 게시하고 LAB secret 사본 file 주입을 유지한다.
- 하드닝 회귀를 script와 CI로 일찍 막는다.

###### Boundaries
<!-- core-payload-level:4 -->

- 상위 문서: [Admin and Experiment Tools Hardening Operations Policy](../../02.policies/10.platform-and-backup/0074-laboratory-optimization-hardening.md) (`POL-0074`)
- 설계 근거: [LAB Promotion Policy](../../02.policies/15.labs/0107-lab-promotion.md)
- 동일 주제 문서: [Policy](../../02.policies/10.platform-and-backup/0074-laboratory-optimization-hardening.md) (`POL-0074`), [Runbook](../../03.runbooks/10.platform-and-backup/0074-laboratory-optimization-hardening.md) (`RUN-0074`)

- 실행 버전의 원본은 Compose/Dockerfile 선언이며, [파생 버전 목록](../../../../infra/tech-stack.versions.json)은 변경 누락 검증에 사용한다.

- [Operations index](../../README.md)
- [Operations policy](../../02.policies/10.platform-and-backup/0074-laboratory-optimization-hardening.md)

#### Prerequisites

##### Environment

###### 사전 조건
<!-- core-payload-level:4 -->

- Docker와 Docker Compose 실행 환경
- Traefik middleware(`gateway-standard-chain`, `sso-errors`, `sso-auth`) 준비

###### 도구별 흐름과 경계
<!-- core-payload-level:4 -->

네 도구의 흐름은 서로 독립이며, 한 도구의 좁은 profile을 고른다고 다른 도구의 대상이나 API 접근이
생기지 않는다. 옛 Laboratory 통합 계층은 다시 만들지 않는다.

| 도구 | 위치·선택 | 흐름 | 상태와 복구 경계 |
| --- | --- | --- | --- |
| Dozzle | `infra/06-observability/dozzle`, `admin`/`admin-logs` | read-only Docker socket으로 log stream을 읽는다. gateway allowlist와 native OIDC | 설정은 `/data`. socket `:ro`는 Docker API 읽기 범위를 줄이지 않는다. 설정은 운영 Docker socket 없이 복원한다 |
| RedisInsight | `infra/04-data/redisinsight`, `admin`/`admin-data` | 운영자가 정한 Redis/Valkey 대상에 연결한다. allowlist와 ForwardAuth | `/data`는 연결·설정 metadata만 담고 `RI_ENCRYPTION_KEY`는 선언되어 있지 않다. 대상 data는 각 대상 엔진이 소유하며 따로 복구한다 |
| Open Notebook + SurrealDB | 독립 LAB `labs/open-notebook`, `lab-open-notebook` | gateway route 없이 LAB bind 주소에만 게시하고 앱 비밀번호로 보호한다. 승인된 model/provider API를 호출한다 | 앱 data, SurrealDB(`/mydata`, host 게시 없음), 맞는 encryption key를 한 복구 지점에서 함께 복구한다. key를 잃으면 provider secret을 읽지 못할 수 있다. provider egress는 별도 인가 경계다 |
| MLflow | `infra/08-ai/mlflow`, `mlops`/`data-science` | browser route는 ForwardAuth. 선언된 네 network의 직접 SDK 접근에는 같은 인증이 없다 | PostgreSQL metadata와 SeaweedFS artifact를 함께 복구한다 |

host나 운영 daemon을 공유하는 LAB은 agent sandbox가 아니며, agent 요구만으로 LAB을 새로 만들지 않는다.

##### Authority

- 변경 대상 Data·Observability·AI·Analytics 패키지의 수정 권한

#### Procedure

##### Steps

###### Actions
<!-- core-payload-level:4 -->

실행 순서와 실패·복구 판단은 [런북](../../03.runbooks/10.platform-and-backup/0074-laboratory-optimization-hardening.md)의 `Steps` 절차를 따른다. 데이터와 권한 경계는 해당 정책을 유지한다.

###### 흔한 실수
<!-- core-payload-level:4 -->

- allowlist CIDR 설정을 빠뜨려 운영자 접근이 막힌다.
- dashboard direct 포트 노출을 되돌려 우회 경로를 만든다.
- dozzle socket 권한을 read-write로 둔다.
- 문서 링크와 README 인덱스 동기화를 빠뜨린다.
- service-local standalone compose render를 root readiness 증거로 오해한다.

##### Expected Results

- `bash scripts/hardening/check-all-hardening.sh 04-data 06-observability 08-ai 12-analytics`
- `HYHOME_COMPOSE_PROFILES=admin bash scripts/validation/validate-docker-compose.sh`; Open Notebook LAB은 `python3 scripts/operations/lab.py check open-notebook`
- `bash scripts/validation/check-template-security-baseline.sh`
- `python3 scripts/validation/check-document-links.py --mode traceability`

#### Troubleshooting

##### Symptoms

위 Expected Results가 실패하거나 서비스 동작이 기대와 다르면 증상과 출력 요약을 기록하고 [Runbook](../../03.runbooks/10.platform-and-backup/0074-laboratory-optimization-hardening.md)의 절차로 진단한다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

반복 실행 절차, 장애 대응, rollback 또는 escalation 기준은 [recovery runbook](../../03.runbooks/10.platform-and-backup/0074-laboratory-optimization-hardening.md)을 따른다.

- [Recovery runbook](../../03.runbooks/10.platform-and-backup/0074-laboratory-optimization-hardening.md)

##### Next Action

증상이 계속되면 [recovery runbook](../../03.runbooks/10.platform-and-backup/0074-laboratory-optimization-hardening.md)(`RUN-0074`)의 진단, rollback, escalation 기준을 따른다.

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
