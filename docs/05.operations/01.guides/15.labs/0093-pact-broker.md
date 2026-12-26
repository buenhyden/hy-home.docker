---
title: "Pact Broker LAB Guide"
version: "2.1.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-26"
layer: "operations"
artifact_id: "GDE-0093"
parent_ids:
- "POL-0093"
implementation_services:
  labs/pact-broker/docker-compose.yml:
  - pact-broker
  - pact-broker-pg
created: "2026-09-23"
next_review_at: "2027-05-13"
---

# Pact Broker LAB Guide

## Purpose

### Audience

계약 테스트의 pact를 게시하고 검증하는 개발자와 운영자가 게시·검증 흐름과 준비 상태를 확인할 때 읽는다.

### Outcome

Pact Broker는 `lab-pact-broker`으로 선택되는 OPTIONAL 계약 저장소다.
소비자 테스트가 pact를 여기에 게시하고, 프로바이더 빌드가 이를 가져와
검증하며, `can-i-deploy`는 기록된 검증 결과로 답한다. 브로커는 실제
프로바이더와 스텁을 비교 검증하지 않는 WireMock을 보완한다.

계약 테스트를 게시하고 검증하는 개발자와 운영자를 위한 문서다. pact 게시·검증 흐름과 준비 상태 확인 방법을 이해하는 것이 목표다.

#### Traceability

- [Policy](../../02.policies/15.labs/0093-pact-broker.md) (`POL-0093`)
- [Runbook](../../03.runbooks/15.labs/0093-pact-broker.md) (`RUN-0093`)
- [Pact Broker LAB Policy](../../02.policies/15.labs/0093-pact-broker.md)

#### Related Documents

- [Pact Broker package README](../../../../labs/pact-broker/README.md) and [derived version projection](../../../../infra/tech-stack.versions.json)
- [WireMock LAB guide](0092-wiremock.md)
- [Pact Broker Docker configuration](https://docs.pact.io/pact_broker/docker_images/pactfoundation)

## Prerequisites

### Environment

- [Pact Broker Compose](../../../../labs/pact-broker/docker-compose.yml)는
  독립 LAB 전용 PostgreSQL(`pact-broker-pg`, `${LAB_DATA_DIR}/pact-broker/pg`)과 `pact-broker`를 정의한다(2026-12-26 HOME에서 이전).
- 브로커는 `PACT_BROKER_DB_USER`가 소유한 `PACT_BROKER_DB_NAME`
  데이터베이스에 pact, 버전, 태그, 검증 결과를 저장한다. 컨테이너는
  디스크에 아무것도 남기지 않으며 읽기 전용 루트 파일시스템으로
  실행된다.
- Basic 인증이 UI와 전체 API를 보호하며, 헬스체크용
  `/diagnostic/status/heartbeat`만 공개되어 있다. 이미지는 자격 증명을
  환경 변수에서만 읽으므로, 서비스 엔트리포인트가 두 비밀번호를 Docker
  secret에서 브로커 프로세스로 내보낸다.
- 호스트 포트 `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_PACT_BROKER_HOST_PORT:-19292}`는 루프백
  전용이지만 broker는 `lab_pact_broker_net` peer에도 열려 있다. 평문 Basic 인증을
  신뢰하지 않는 경로에 노출해서는 안 되며 loopback만이 유일한 listener는 아니다.
  Traefik 라우트나 OIDC 클라이언트는 없다.
- `PACT_DO_NOT_TRACK`은 이미지의 분석 핑을 비활성화한다.

### Authority

자격 증명은 `pact_broker_basic_auth_password` 시크릿(값은 문서에 적지 않음)이며 클라이언트 환경 변수 `PACT_BROKER_PASSWORD`로 전달한다. 서비스 엔트리포인트가 secret을 프로세스 환경변수로 전달하는 방식은 Environment와 Steps에 적혀 있다.

## Procedure

### Steps

#### Publishing and verifying

| Command | Effect |
| --- | --- |
| `python3 scripts/operations/lab.py up pact-broker --purpose "<목적>" --lease 2h` | `mng-pg`·`mng-pg-init` 의존성을 함께 올리고 DB를 프로비저닝한 뒤 브로커 시작 |
| `curl -s http://${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_PACT_BROKER_HOST_PORT:-19292}/diagnostic/status/heartbeat` | 자격 증명 없는 생존 확인 |
| `pact-broker publish <dir> --consumer-app-version <sha> --broker-base-url http://${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_PACT_BROKER_HOST_PORT:-19292} --broker-username ${LAB_PACT_BROKER_BASIC_AUTH_USERNAME:-pact}` | 소비자 버전에 대한 pact를 기록 |
| `pact-broker can-i-deploy --pacticipant <name> --version <sha> …` | 검증 결과를 읽음; 아무것도 쓰지 않음 |

자격 증명은 `pact_broker_basic_auth_password` 시크릿이다. 명령줄이 아니라
클라이언트 환경 변수(`PACT_BROKER_PASSWORD`)로 전달한다.

#### 준비 상태·자원·데이터

`mng-pg`와 `mng-pg-init`은 `lab-pact-broker` profile에도 속하므로 이 profile만으로
의존성이 닫힌다. helper는 `mng-pg` health와 공유 init 완료를 기다린다. broker는
helper 성공을 기다리므로 broker 기동은 그 DB 변경 작업을 유발할 수 있다. helper는
자체 HTTP health가 없는 PostgreSQL 작업이다. broker health는 pact 게시·인가·검증
이력 복구를 증명하지 않는다. 서버와 helper의 자원 한도는 Compose 템플릿이 소유한다.

secret은 Compose에 값으로 적히지 않지만 서비스 엔트리포인트가 프로세스 환경변수로 전달한다.
이를 확인하려고 환경 전체를 출력하지 않는다. 데이터베이스가 권위 있는 영속 상태이며
이미지·인증 변경과 삭제 전에 검증 이력·pact 보존 및 공유 DB 영향을 검토한다.

### Expected Results

- `LAB_DATA_DIR=/tmp/hyhome-pact-static docker compose --env-file labs/.env.example -f labs/pact-broker/docker-compose.yml --profile lab-pact-broker config --quiet`
- `python3 -m unittest tests.validation.test_compose_baseline_gates`

## Troubleshooting

### Symptoms

프로비저닝 helper 실패, broker unhealthy, 401, 자격 증명 교체의 진단과 복구는
[runbook](../../03.runbooks/15.labs/0093-pact-broker.md)이 소유한다.

#### Runbook Handoff

프로비저닝 실패, 비정상 브로커, 인증 오류, 자격 증명 교체는
[runbook](../../03.runbooks/15.labs/0093-pact-broker.md)을 사용한다.

### Next Action

프로비저닝 helper 실패, broker unhealthy, 401, 자격 증명 교체는 [runbook](../../03.runbooks/15.labs/0093-pact-broker.md)을 따른다.
