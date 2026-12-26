---
title: "Neo4j LAB"
version: "2.1.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-26"
created: "2025-11-12"
---

# Neo4j LAB

> root Compose에서 분리된 단일 Community Edition property-graph 데이터베이스 LAB입니다.

## Service

### Purpose

이 문서는 2026-12-26에 HOME root Compose에서 독립 LAB으로 이전된 Neo4j Community
Edition의 source 계약을 설명합니다. normal HOME 또는 development stack의
상태·network·secret·Traefik route를 공유하지 않으며, 격리된 그래프 학습과 정적
render에만 사용합니다.

#### Audience

- 개발자: 독립 LAB 그래프 DB의 loopback 접속과 상태 경계를 확인합니다.
- 운영자: 격리된 LAB 렌더링, lease 기동, 복구 전제와 HOME 잔존 자원 처분 경계를 확인합니다.
- Agent: root Compose와 분리된 LAB 자산 경로를 추적합니다.

#### Scope

##### In Scope

- Neo4j Community Edition 단일 서비스 LAB Compose 정의(`docker-compose.yml`)
- LAB 전용 secret 기반 인증 wrapper(`scripts/neo4j-entrypoint-with-secrets.sh`)
- `LAB_HOST_BIND_IP` loopback HTTP Browser / Bolt 게시 및 JVM 메모리 튜닝

##### Out of Scope

- HOME 서비스, 관리 DB, root Compose, Traefik route 및 운영 데이터/credential 값
- 실제 기동, 중지, 데이터 이관·삭제, credential rotation 및 Enterprise 기능(online backup, clustering)

#### Structure

```text
labs/neo4j/
├── scripts/
│   └── neo4j-entrypoint-with-secrets.sh   # LAB secret-aware entrypoint
├── docker-compose.yml                     # 독립 LAB entrypoint
├── promotion.yaml                         # 승격 manifest (POL-0107)
└── README.md                              # 이 파일
```

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_NEO4J_HTTP_HOST_PORT:-18102}` (HTTP Browser -> `7474`) | `neo4j` | 호스트 loopback의 Neo4j Browser 사용자 | loopback 전용 HTTP 게시이며 HOME Traefik label은 없다. 인증은 `lab_neo4j_password` secret 기반이다. | Compose healthcheck 선언뿐이며 실행 결과는 미검증이고 `RUN-0033`(`docs/05.operations/03.runbooks/15.labs/0033-neo4j.md`)을 따른다. |
| `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_NEO4J_BOLT_HOST_PORT:-18103}` (Bolt -> `7687`) | `neo4j` | 호스트 loopback 또는 `lab_neo4j_net`의 Cypher 클라이언트 | loopback 전용 Bolt 게시이며 인증은 `lab_neo4j_password` secret 기반이다. | Compose healthcheck 선언뿐이며 실행 결과는 미검증이고 `RUN-0033`(`docs/05.operations/03.runbooks/15.labs/0033-neo4j.md`)을 따른다. |

#### Inputs and Outputs

상태는 `neo4j-data`를 `${LAB_DATA_DIR}/neo4j/data` 아래에 bind하고, 네트워크는
독립 `lab_neo4j_net`(`hy-home-lab-neo4j`)만 사용합니다. HOME `edge_net`이나
`${DEFAULT_DATA_DIR}`에 연결되지 않습니다.

#### Environment Variables

| Variable | Required | Description |
| --- | ---: | --- |
| `LAB_DATA_DIR` | Yes | isolated LAB data root; unset이면 fail fast |
| `LAB_SECRET_DIR` | No | unset이면 `../../secrets/labs` reference path 사용 |
| `LAB_HOST_BIND_IP` | No | 기본값 `127.0.0.1` |
| `LAB_NEO4J_HTTP_HOST_PORT` | No | Browser HTTP loopback port(기본 `18102`) |
| `LAB_NEO4J_BOLT_HOST_PORT` | No | Bolt loopback port(기본 `18103`) |

#### Security Boundary

secret은 `${LAB_SECRET_DIR:-../../secrets/labs}/neo4j/neo4j_password.txt`를 참조해
컨테이너 내부 `/run/secrets/neo4j_password`로 마운트하며 값은 저장소에 두지 않습니다.
`traefik.enable: 'false'`로 HOME Traefik 라우팅을 차단하고 `LAB_HOST_BIND_IP` loopback
포트만 게시합니다.

## Usage

### Prerequisites

| Category | Source of truth | Boundary |
| --- | --- | --- |
| Compose | [docker-compose.yml](./docker-compose.yml) | 독립 LAB project `hy-home-lab-neo4j`, profile `lab-neo4j` |
| State | `${LAB_DATA_DIR:?set isolated LAB data root}/neo4j/data` | HOME 상태와 미공유 |
| Secrets | `${LAB_SECRET_DIR:-../../secrets/labs}/neo4j/neo4j_password.txt` | 값은 문서화하지 않음 |
| Networks | `lab_neo4j_net` (`hy-home-lab-neo4j`) | root network와 미공유 |

### Selected Start

1. `LAB_DATA_DIR`과 LAB secret 파일(`${LAB_SECRET_DIR}/neo4j/neo4j_password.txt`)을 독립 경로로 준비한다.
2. 실제 기동 없이 `LAB_DATA_DIR=/tmp/hyhome-neo4j-static docker compose --env-file labs/.env.example -f labs/neo4j/docker-compose.yml --profile '*' config --quiet`로 렌더링한다.
3. 기동은 `python3 scripts/operations/lab.py up neo4j --purpose "<목적>" --lease <30m|4h>`로만 한다. 이 명령은 다른 LAB·HOME과의 이름·port·data 경로 충돌, 예산과 동시 LAB 수를 먼저 검사하고 `${LAB_DATA_DIR}/.ledger/neo4j.json`에 정리 대상을 기록한다. 종료는 `lab.py down neo4j`이며 volume과 data를 지우지 않는다. 첫 기동은 database를 만들므로 `healthy`까지 수 분 걸릴 수 있어 healthcheck `start_period`를 120초로 둔다(2026-12-26 HDD 부하 중 첫 기동 실패, 재시도 약 2분 40초 뒤 `healthy`). 만료 lease는 `lab.py reap`이 정지한다(정책 `POL-0078`).

#### Available Scripts

| Command | Description |
| --- | --- |
| `LAB_DATA_DIR=/tmp/hyhome-neo4j-static docker compose --env-file labs/.env.example -f labs/neo4j/docker-compose.yml --profile '*' config --quiet` | LAB source render만 검증; 컨테이너를 만들지 않음 |

## Checks

### Readiness

Classification은 `LAB`입니다. 이 패키지는 독립 Compose project(`hy-home-lab-neo4j`),
LAB 전용 network, secret reference, state path를 사용합니다. 정적 render 통과는
실행·인증·복구 증거가 아닙니다.

Community 복구는 오프라인 `neo4j-admin database dump/load`를 새로운 호환 target에
사용합니다. Enterprise online-backup이나 cluster 명령은 이 배포 범위 밖입니다.
이전 전 HOME에 남아 있을 수 있는 컨테이너·데이터·secret의 조회 및 처분은 별도
owner 승인이 필요하며 `RUN-0033`(`docs/05.operations/03.runbooks/15.labs/0033-neo4j.md`)이
절차를 소유합니다.

### Failure Handling

#### Related Documents

- Neo4j LAB 가이드 (`docs/05.operations/01.guides/15.labs/0033-neo4j.md`, `GDE-0033`)
- Neo4j LAB 정책 (`docs/05.operations/02.policies/15.labs/0033-neo4j.md`, `POL-0033`)
- Neo4j LAB 런북 (`docs/05.operations/03.runbooks/15.labs/0033-neo4j.md`, `RUN-0033`)
- LAB 승격 정책 (`docs/05.operations/02.policies/15.labs/0107-lab-promotion.md`, `POL-0107`)
- [문서 인덱스](../../docs/README.md)

런타임 고정 값은 Compose 선언이 소유하며 [derived Compose 이미지 투영](../../infra/tech-stack.versions.json)은 drift 검증을 제공합니다.
