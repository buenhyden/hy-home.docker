---
title: "Valkey Cluster LAB"
version: "2.0.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2025-11-12"
---

# Valkey Cluster LAB

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

독자는 아래 역할 본문에서 이 문서가 제공하는 정보와 판단을 확인합니다.

### 책임과 적용 범위

적용 대상과 유지 책임은 frontmatter와 역할 본문의 범위 선언이 소유합니다.

## 내용 계약

### 입력과 전제

실제 입력과 전제는 아래 역할 본문의 해당 항목을 따릅니다.

### 본문과 규칙

#### Service

##### Purpose

이 문서는 root Compose에서 분리된 Valkey Cluster LAB topology의 source 계약을
설명한다. normal HOME 또는 development stack의 상태·network·secret을 공유하지
않으며, LAB 학습과 정적 render에만 사용한다.

###### Audience
<!-- core-payload-level:4 -->

- 개발자: 이 실습 topology의 연결과 상태 경계를 확인합니다.
- 운영자: 격리된 LAB 렌더링과 복구 전제만 확인합니다.
- Agent: root Compose와 분리된 보조 자산 경로를 추적합니다.

###### In Scope
<!-- core-payload-level:4 -->

- 6-node Valkey cluster, initializer, exporter의 학습·render 계약
- 보조 config/script: `./config/`, `./scripts/`

###### Out of Scope
<!-- core-payload-level:4 -->

- HOME 서비스, 관리 DB, root Compose, 운영 데이터와 credential 값
- 실제 기동, 중지, 데이터 이관·삭제, credential rotation

###### Structure
<!-- core-payload-level:4 -->

```text
labs/valkey-cluster/
├── README.md          # 서비스 README
├── docker-compose.yml # 독립 LAB entrypoint
├── promotion.yaml     # 승격 manifest (POL-0107)
├── config/            # Valkey 설정
├── dashboards/        # LAB 전용 Grafana 대시보드
└── scripts/           # node 시작·cluster 초기화
```

| Dashboard | UID | Source |
| --- | --- | --- |
| [`valkey-cluster.json`](./dashboards/valkey-cluster.json) | `hyhome-valkey-cluster` | grafana.com dashboard 21914 revision 1 (2024-09-14) |

HOME Grafana는 `infra/06-observability/grafana/dashboards/`만 provisioning하므로
이 대시보드는 HOME에 표시되지 않고, HOME Prometheus는 LAB 서비스를 수집하지
않습니다. LAB 관측을 연결하는 별도 계약이 승인되면 그 LAB의 Prometheus·Grafana가
이 파일을 읽도록 구성하며, HOME provisioning 경로로 옮기지 않습니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| loopback `LAB_VALKEY0_HOST_PORT`~`LAB_VALKEY5_HOST_PORT` (기본 17379~17384, 내부 6379~6384) | `valkey-node-0`~`valkey-node-5` | 이 README는 소비자를 기록하지 않는다. | `lab_valkey_password` secret 기반 인증이며 node는 `/run` tmpfs의 0600 설정 파일을 쓴다. | 인증·cluster 결성은 미검증이며 비정상 cluster면 init job이 실패하고 RUN-0022를 따른다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

상태는 `${LAB_DATA_DIR}/valkey-cluster/data-{0..5}`에 두고 network는 `lab_valkey_core_net`, `lab_valkey_obs_net`을 사용한다. 환경 변수는 아래 표와 같다.

###### Environment Variables
<!-- core-payload-level:4 -->

| Variable | Required | Description |
| --- | ---: | --- |
| `LAB_DATA_DIR` | Yes for bind-backed LAB state | isolated LAB data root; unset이면 fail fast |
| `LAB_SECRET_DIR` | No | unset이면 `../../secrets/labs` reference path 사용 |
| LAB-specific port/network keys | No | Compose의 LAB default만 사용하며 root key와 공유하지 않음 |

###### Security Boundary
<!-- core-payload-level:4 -->

secret은 `lab_valkey_password` 하나이며 값은 문서에 쓰지 않는다. 호스트 노출은 loopback의 `LAB_VALKEY0_HOST_PORT`~`LAB_VALKEY5_HOST_PORT`(기본 17379~17384)뿐이다.

#### Usage

##### Prerequisites

| Category | Source of truth | Boundary |
| --- | --- | --- |
| Compose | [docker-compose.yml](./docker-compose.yml) | 독립 LAB project |
| State | `${LAB_DATA_DIR:?set isolated LAB data root}` bind | HOME 상태와 미공유 |
| Secrets | `${LAB_SECRET_DIR:-../../secrets/labs}` 아래 LAB 전용 reference | 값은 문서화하지 않음 |
| Networks | LAB 전용 network declarations | root network와 미공유 |

##### Selected Start

1. `LAB_DATA_DIR`과 LAB secret reference directory를 독립 경로로 지정한다.
2. 실제 기동 없이 `LAB_DATA_DIR=/tmp/hyhome-valkey-cluster-static docker compose --env-file labs/.env.example -f labs/valkey-cluster/docker-compose.yml --profile '*' config --quiet`로 렌더링한다.
3. LAB Compose project, network, volume, port와 secret reference가 HOME 또는 management 경로와 겹치지 않는지 검토한다.
4. 기동은 `python3 scripts/operations/lab.py up valkey-cluster --purpose "<목적>" --lease <30m|4h>`로만 한다. 이 명령은 다른 LAB·HOME과의 이름·port·data 경로 충돌, 예산과 동시 LAB 수를 먼저 검사하고 `${LAB_DATA_DIR}/.ledger/valkey-cluster.json`에 정리 대상을 기록한다. 종료는 `lab.py down valkey-cluster`이며 volume과 data를 지우지 않는다. 만료 lease는 `lab.py reap`이 정지한다 (정책 `POL-0078`).

###### Available Scripts
<!-- core-payload-level:4 -->

| Command | Description |
| --- | --- |
| `LAB_DATA_DIR=/tmp/hyhome-valkey-cluster-static docker compose --env-file labs/.env.example -f labs/valkey-cluster/docker-compose.yml --profile '*' config --quiet` | LAB source render만 검증; 컨테이너를 만들지 않음 |

#### Checks

##### Readiness

Classification은 `LAB`입니다. 이 topology는 독립 Compose project, LAB 전용
network, secret reference, state path를 사용합니다. 같은 host의 여러 member는
host-level HA를 증명하지 않습니다. 정적 render 통과는 실행·인증·복구 증거가
아닙니다.

Valkey node는 `/run` tmpfs의 0600 설정 파일을 사용하고 exporter/CLI는
비밀번호를 runtime 환경 변수로 전달합니다. 실제 인증과 cluster 결성은
격리 실행 전까지 검증되지 않았습니다. 기존 node에 metadata가 남았지만
cluster 상태가 정상이 아니면 init job은 실패하며 자동 재초기화하지 않습니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [Architecture index](../../docs/02.architecture/README.md)
- [Operations index](../../docs/05.operations/README.md)
- [15-labs runbooks](../../docs/05.operations/03.runbooks/15.labs/README.md): RUN-0022 valkey-cluster, RUN-0107 lab-promotion

###### Observability and Recovery
<!-- core-payload-level:4 -->

| Field | Evidence |
| --- | --- |
| Entry point | [docker-compose.yml](./docker-compose.yml) |
| Project | `hy-home-lab-valkey-cluster` |
| Services | `valkey-node-0`, `valkey-node-1`, `valkey-node-2`, `valkey-node-3`, `valkey-node-4`, `valkey-node-5`, `valkey-cluster-init`, `valkey-cluster-exporter` |
| State | `${LAB_DATA_DIR:?set isolated LAB data root}/valkey-cluster/data-{0..5}` |
| Networks | `lab_valkey_core_net`, `lab_valkey_obs_net` |
| Secret refs | `lab_valkey_password` |
| Host exposure | loopback의 `LAB_VALKEY0_HOST_PORT`~`LAB_VALKEY5_HOST_PORT` (default 17379~17384; 내부 6379~6384 고정) |
| Helper assets | [config](config/README.md), [scripts](scripts/README.md), [dashboards](dashboards/README.md); LAB Compose에만 연결되며 HOME root Compose로 실행하지 않음 |
| Readiness | Compose healthcheck/one-shot dependency declarations only; runtime result is unverified |

###### Troubleshooting
<!-- core-payload-level:4 -->

- `LAB_DATA_DIR` unset 오류는 안전한 fail-fast 동작이다. HOME data path를 대입하지 않는다.
- secret file 누락이나 설정에서 허용되지 않는 credential 문자는 LAB secret reference를 교정해야 하는 상태이며 값의 공개나 root secret 재사용 사유가 아니다.
- 실제 cluster 재초기화·volume 삭제·restore는 별도 승인 없이는 실행하지 않는다.

## 적용과 확인

### 적용 방법

아래 역할 본문의 절차나 탐색 순서에 따라 사용합니다.

### 확인 기준

해당 문서에 선언된 확인 기준과 한계만 적용하며 실행·검증·인수를 구분합니다.

## 관계와 출처

### 관련 문서

현재 소유자와 의존 문서의 연결은 아래 역할 본문의 링크가 소유합니다.

### 외부 근거

외부 출처와 적용 한계는 아래 역할 본문에 선언된 범위이며 권한을 부여하지 않습니다.
