---
title: "WireMock HTTP 모의 서비스 LAB"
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

# WireMock HTTP 모의 서비스 LAB

> root Compose에서 분리된 독립 LAB HTTP 스텁 서비스입니다(2026-12-26 HOME에서 이전).

## Service

### Purpose

WireMock은 개발·계약 검사에서 외부 HTTP 의존성을 합성 응답으로 대체하는 독립 LAB 패키지입니다.
기능 모드는 제한된 요청 저널을 사용하고, 부하 모드는 `wiremock.load.yml` override로 요청 저널과
host port를 제거합니다. normal HOME 네트워크나 상태, Traefik 라우트를 공유하지 않습니다.

#### Audience

- 합성 HTTP fixture를 작성하는 개발자
- 기능·부하 검사를 설계하는 품질 담당자
- LAB 노출 경계와 실행 상태를 확인하는 운영자

#### In Scope

- `wiremock` 기능 모드의 최대 1,000개 요청 저널과 실행 전 저널 초기화(`DELETE /__admin/requests`)
- load override(`wiremock.load.yml`)를 적용한 `--no-request-journal` 및 HTTP admin 거부 실행
- 추적된 `mappings/`, `__files/`의 읽기 전용 제공
- 기능 모드의 `LAB_HOST_BIND_IP` loopback 전용 호스트 포트

#### Out of Scope

- HOME 서비스, root Compose, 실제 upstream record-and-playback
- WireMock admin API 인증과 공용 gateway route
- Pact Broker가 소유하는 consumer 계약 판정

#### Structure

```text
labs/wiremock/
├── __files/           # mapping이 참조하는 추적 body file
├── mappings/          # 추적 stub mapping
├── docker-compose.yml # 독립 LAB 기능 모드 entrypoint
├── wiremock.load.yml  # 같은 LAB 서비스를 교체하는 부하 모드 override
├── promotion.yaml     # 승격 manifest (POL-0107)
└── README.md
```

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| 기능 모드 `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_WIREMOCK_HOST_PORT:-18088}` | `wiremock`(기능 모드) | 개발·계약 검사 | 추적 mapping의 합성 응답을 제공하며 요청 저널은 최대 1,000개이고 admin API에는 인증이 없다. | 복구와 장애 대응은 `RUN-0092`(`docs/05.operations/03.runbooks/15.labs/0092-wiremock.md`)를 따른다. |
| 부하 모드 `wiremock:8080` | `wiremock`(load override 적용) | `lab_wiremock_net` peer | host port 없이 `--no-request-journal`로 실행하며 HTTP admin 요청은 403으로 거부한다. | journal API 오류(`HTTP 500` 또는 `403`)를 빈 요청 저널로 해석하지 않는다. |
| `DELETE /__admin/requests` | `wiremock` admin API | 기능 검사 시작 전 초기화 단계 | 요청 저널을 초기화한다. | load 모드의 admin 거부 응답을 빈 요청 저널로 해석하지 않는다. |
| `mappings/`, `__files/` fixture | 추적된 저장소 파일 | `wiremock` | 합성 데이터만 읽기 전용으로 제공하며 변경은 파일 검토 후 컨테이너 재생성으로 반영한다. | 이 README는 실패 처리를 기록하지 않는다. |

#### Inputs and Outputs

기능 모드는 `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_WIREMOCK_HOST_PORT:-18088}`에만 게시한다.
부하 모드는 host port를 reset하고 `lab_wiremock_net` peer만 `wiremock:8080`으로 접근한다.
공식 WireMock 계약상 `--no-request-journal`은 요청 기록과 이후 verification을 비활성화하므로
load 모드의 `GET /__admin/requests` 오류(`HTTP 500` 또는 HTTP admin `403`)를 빈 요청 저널이나
"요청이 없었음"으로 해석하지 않는다.

#### Environment Variables

| Variable | Required | Description |
| --- | ---: | --- |
| `LAB_HOST_BIND_IP` | No | 기본값 `127.0.0.1` |
| `LAB_WIREMOCK_HOST_PORT` | No | 기능 모드 loopback 포트; 기본값 `18088` |

#### Security Boundary

secret 참조는 없으며 `traefik.enable: 'false'`로 HOME Traefik 라우팅을 차단합니다.
기능 모드는 loopback 포트만 게시하고 부하 모드는 host port를 열지 않으며 `--admin-api-require-https`로
HTTP admin을 거부합니다.

## Usage

### Prerequisites

| Category | Source of truth | Boundary |
| --- | --- | --- |
| Compose | [docker-compose.yml](./docker-compose.yml) | 독립 LAB project `hy-home-lab-wiremock`, profile `lab-wiremock` |
| Load Override | [wiremock.load.yml](./wiremock.load.yml) | 기능 모드 Compose와 결합하여 부하 모드 실행 |
| Networks | `lab_wiremock_net` (`hy-home-lab-wiremock`) | root network와 미공유 |

### Selected Start

1. 정적 render 확인: `docker compose --env-file labs/.env.example -f labs/wiremock/docker-compose.yml --profile lab-wiremock config --quiet`
2. 부하 모드 render 확인: `docker compose --env-file labs/.env.example -f labs/wiremock/docker-compose.yml -f labs/wiremock/wiremock.load.yml --profile lab-wiremock config --quiet`
3. 기동은 `python3 scripts/operations/lab.py up wiremock --purpose "<목적>" --lease <30m|4h>`로만 한다. 종료는 `lab.py down wiremock`이며 만료 lease는 `lab.py reap`이 정지한다(정책 `POL-0078`).

#### Available Scripts

| Command | Description |
| --- | --- |
| `docker compose --env-file labs/.env.example -f labs/wiremock/docker-compose.yml --profile lab-wiremock config --quiet` | 기능 모드 LAB 정적 render 검증 |
| `docker compose --env-file labs/.env.example -f labs/wiremock/docker-compose.yml -f labs/wiremock/wiremock.load.yml --profile lab-wiremock config --quiet` | 부하 모드 LAB 정적 render 검증 |

## Checks

### Readiness

Classification은 `LAB`입니다. 영속 상태를 갖지 않으며 추적 이미지와 `mappings/`·`__files/`에서
재생성하는 것이 완전한 복구입니다. 정적 render 통과는 실행·매핑 로드·부하 성능 증거가 아닙니다.

### Failure Handling

#### Related Documents

- WireMock LAB 가이드 (`docs/05.operations/01.guides/15.labs/0092-wiremock.md`, `GDE-0092`)
- WireMock LAB 정책 (`docs/05.operations/02.policies/15.labs/0092-wiremock.md`, `POL-0092`)
- WireMock LAB 런북 (`docs/05.operations/03.runbooks/15.labs/0092-wiremock.md`, `RUN-0092`)
- LAB 승격 정책 (`docs/05.operations/02.policies/15.labs/0107-lab-promotion.md`, `POL-0107`)
- [문서 인덱스](../../docs/README.md)

런타임 고정 값은 Compose 선언이 소유하며 [derived Compose 이미지 투영](../../infra/tech-stack.versions.json)은 drift 검증을 제공합니다.
