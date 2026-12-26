---
title: "Pact Broker LAB"
version: "2.1.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-26"
created: "2026-09-23"
---

# Pact Broker LAB

> root Compose에서 분리된 자체 완결형 계약 저장소(Pact Broker + 전용 PostgreSQL) LAB입니다(2026-12-26 HOME에서 이전).

## Service

### Purpose

Pact Broker LAB은 consumer 계약(pact)과 provider 검증 결과를 저장하고 `can-i-deploy` 질의를 처리하는
독립 LAB 패키지입니다. HOME `mng-pg`나 `mng_data_net`에 연결하지 않고 전용 `pact-broker-pg` 컨테이너와
독립 `lab_pact_broker_net`을 사용합니다.

#### Audience

- 계약 테스트의 pact를 게시·검증하는 개발자
- 독립 LAB 기동·정지·복구 경계를 확인하는 운영자

#### In Scope

- `pact-broker-pg`: LAB 전용 PostgreSQL 18 인스턴스(`${LAB_DATA_DIR}/pact-broker/pg`)
- `pact-broker`: 읽기 전용 루트 파일시스템, Basic 인증(`PACT_BROKER_ALLOW_PUBLIC_READ=false`), 공개 heartbeat
- `LAB_HOST_BIND_IP` loopback 전용 게시(`19292`)

#### Out of Scope

- HOME `mng-pg`, `mng_data_net`, Traefik route 및 운영 데이터/credential 값
- 실제 기동, 중지, 데이터 삭제 및 credential rotation

#### Structure

```text
labs/pact-broker/
├── docker-compose.yml # 독립 LAB entrypoint (pact-broker-pg + pact-broker)
├── promotion.yaml     # 승격 manifest (POL-0107)
└── README.md
```

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_PACT_BROKER_HOST_PORT:-19292}` (HTTP UI/API -> `9292`) | `pact-broker` | 호스트 loopback의 계약 테스트 CLI·개발자 | Basic 인증 보호(`PACT_BROKER_ALLOW_PUBLIC_READ=false`), `/diagnostic/status/heartbeat`만 공개, HOME Traefik label 없음 | 복구와 장애 대응은 `RUN-0093`(`docs/05.operations/03.runbooks/15.labs/0093-pact-broker.md`)을 따른다. |
| `pact-broker-pg:5432` | `pact-broker-pg` | `lab_pact_broker_net`의 `pact-broker` | LAB 내부 전용 DB이며 host port 게시 없음 | `pg_isready` healthcheck 및 `RUN-0093` 절차를 따른다. |

#### Inputs and Outputs

상태는 `pact-broker-pg-data`를 `${LAB_DATA_DIR}/pact-broker/pg` 아래에 bind하고,
네트워크는 독립 `lab_pact_broker_net`(`hy-home-lab-pact-broker`)만 사용합니다.

#### Environment Variables

| Variable | Required | Description |
| --- | ---: | --- |
| `LAB_DATA_DIR` | Yes | isolated LAB data root; unset이면 fail fast |
| `LAB_SECRET_DIR` | No | unset이면 `../../secrets/labs` reference path 사용 |
| `LAB_HOST_BIND_IP` | No | 기본값 `127.0.0.1` |
| `LAB_PACT_BROKER_HOST_PORT` | No | loopback 포트(기본 `19292`) |
| `LAB_PACT_BROKER_BASIC_AUTH_USERNAME` | No | Basic auth 사용자명(기본 `pact`) |

#### Security Boundary

secret은 `${LAB_SECRET_DIR:-../../secrets/labs}/pact-broker/{db_password.txt,basic_auth_password.txt}`(`LAB-046`, `LAB-047`)만 참조하며 값은 저장소에 두지 않습니다. `traefik.enable: 'false'`로 HOME Traefik 라우팅을 차단합니다.

## Usage

### Prerequisites

| Category | Source of truth | Boundary |
| --- | --- | --- |
| Compose | [docker-compose.yml](./docker-compose.yml) | 독립 LAB project `hy-home-lab-pact-broker`, profile `lab-pact-broker` |
| State | `${LAB_DATA_DIR:?set isolated LAB data root}/pact-broker/pg` | HOME `mng-pg`와 미공유 |
| Secrets | `${LAB_SECRET_DIR:-../../secrets/labs}/pact-broker/` | `LAB-046`, `LAB-047` |
| Networks | `lab_pact_broker_net` (`hy-home-lab-pact-broker`) | root network와 미공유 |

### Selected Start

1. `LAB_DATA_DIR`과 LAB secret 파일(`${LAB_SECRET_DIR}/pact-broker/{db_password.txt,basic_auth_password.txt}`)을 준비한다.
2. 정적 render 확인: `LAB_DATA_DIR=/tmp/hyhome-pact-static docker compose --env-file labs/.env.example -f labs/pact-broker/docker-compose.yml --profile lab-pact-broker config --quiet`
3. 기동은 `python3 scripts/operations/lab.py up pact-broker --purpose "<목적>" --lease <30m|4h>`로만 한다. 종료는 `lab.py down pact-broker`이며 volume과 data를 지우지 않는다(정책 `POL-0078`).

#### Available Scripts

| Command | Description |
| --- | --- |
| `LAB_DATA_DIR=/tmp/hyhome-pact-static docker compose --env-file labs/.env.example -f labs/pact-broker/docker-compose.yml --profile lab-pact-broker config --quiet` | LAB source render만 검증; 컨테이너를 만들지 않음 |

## Checks

### Readiness

Classification은 `LAB`입니다. 전용 `pact-broker-pg`를 포함하므로 HOME `mng-pg`에 영향을 주지 않고
독립 실행됩니다. 정적 render 통과는 실행·인증·DB 복구 증거가 아닙니다.

### Failure Handling

#### Related Documents

- Pact Broker LAB 가이드 (`docs/05.operations/01.guides/15.labs/0093-pact-broker.md`, `GDE-0093`)
- Pact Broker LAB 정책 (`docs/05.operations/02.policies/15.labs/0093-pact-broker.md`, `POL-0093`)
- Pact Broker LAB 런북 (`docs/05.operations/03.runbooks/15.labs/0093-pact-broker.md`, `RUN-0093`)
- LAB 승격 정책 (`docs/05.operations/02.policies/15.labs/0107-lab-promotion.md`, `POL-0107`)
- [문서 인덱스](../../docs/README.md)

런타임 고정 값은 Compose 선언이 소유하며 [derived Compose 이미지 투영](../../infra/tech-stack.versions.json)은 drift 검증을 제공합니다.
