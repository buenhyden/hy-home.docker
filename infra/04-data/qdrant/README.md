---
title: "Qdrant"
version: "2.6.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2025-11-12"
---

# Qdrant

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

> 고성능 벡터 유사도 검색 엔진입니다.

#### Service

##### Purpose

###### Overview
<!-- core-payload-level:4 -->

`qdrant` 서비스는 AI/ML 애플리케이션을 위한 벡터 데이터베이스 계층을 제공하며 고차원 임베딩의 빠른 의미 검색을 가능하게 합니다. `04-data` tier 안에 위치하며 Retrieval-Augmented Generation(RAG) 워크플로의 핵심 구성 요소입니다.

###### Audience
<!-- core-payload-level:4 -->

이 README의 주요 독자:

- AI/ML Engineers(벡터 검색 통합)
- Operators(자원 튜닝과 snapshot)
- Documentation Writers

###### Scope
<!-- core-payload-level:4 -->

###### In Scope
<!-- core-payload-level:5 -->

- Qdrant unprivileged 컨테이너 설정(`docker-compose.yml`)
- REST 6333(SSO 뒤에서 라우팅)과 gRPC 6334(네트워크 내부 전용)
- Snapshot 저장 설정(`/qdrant/storage/snapshots`)
- Telemetry와 서비스 헬스 모니터링

###### Out of Scope
<!-- core-payload-level:5 -->

- 벡터 임베딩 생성(upstream 모델이 담당)
- collection 수준의 스키마 설계(시스템 가이드 `docs/05.operations/01.guides/09.ai-and-search/0034-qdrant.md` 참조)
- 운영 통제(운영 정책 `docs/05.operations/02.policies/09.ai-and-search/0034-qdrant.md` 참조)
- 헬스와 복구 triage(복구 런북 `docs/05.operations/03.runbooks/09.ai-and-search/0034-qdrant.md` 참조)

###### Structure
<!-- core-payload-level:4 -->

```text
qdrant/
├── docker-compose.yml    # 서비스 정의
├── provision/
│   ├── collection.py          # project collection·payload index·alias 멱등 생성
│   └── hy-home-llm-wiki.json  # LLM Wiki collection 정의
└── README.md            # 이 파일
```

`provision/collection.py`는 관리 키 파일로 collection, payload index, alias를 만듭니다. 이미 있는 collection의 차원이나 거리가 다르면 다시 만들지 않고 거부하며, alias가 다른 collection을 가리키면 옮기지 않고 거부합니다. 같은 이름의 payload index가 이미 있어도 자료형이 정의와 다르면 아무것도 바꾸지 않고 거부합니다. 세대 전환은 검토를 거친 alias 변경으로 처리하고, 이 스크립트를 다시 실행하는 방식으로 하지 않습니다. 읽기 토큰은 alias에, 수집 토큰은 세대 collection에 발급합니다. Qdrant JWT는 이름 그대로 대조되므로 alias에 준 읽기 권한으로는 실제 collection을 직접 조회할 수 없습니다. `vault-notes`는 blog-data 소유이며 이 정의의 대상이 아닙니다.

모델이나 전처리를 바꿀 때는 새 세대로 재색인합니다. 같은 모델 이름이라도 digest가 다르면 다른 세대로 봅니다. 정의 파일의 `generations`는 세대별로 embedding 모델·digest·차원·prefix·입력 한도와 payload index의 SHA-256 fingerprint를 기록하며, 기록과 다른 값으로 같은 세대를 쓰면 `validate`가 거부합니다. chunker 판본은 점마다 `chunker_version`으로 남고, 바뀌면 Wiki 앱이 새 세대를 요청합니다.

1. 정의 파일의 `collection`을 다음 세대(예: `-g0002`)로, `embedding`을 새 값으로 바꾸고 `generations`에 그 세대의 fingerprint를 더합니다.
2. `collection.py --generation-only`로 새 세대와 index만 만듭니다. alias는 이전 세대를 계속 가리킵니다.
3. 수집기가 새 세대를 채우고, 앱이 검색 결과를 이전 세대와 비교해 통과시킵니다. 차원이 다른 vector는 Qdrant가 거부합니다.
4. `collection.py --switch-from <이전> --switch-to <새> --fence <토큰>`으로 alias를 한 번의 요청 안에서 옮깁니다. 전환은 단일 게시자 잠금(`--lock-file`) 안에서 하고, 요청 직전에 alias를 다시 읽습니다. alias가 예상한 세대를 가리키지 않거나, 대상 세대가 없거나, vector 설정이나 index 자료형이 다르거나, 대상이 이전 세대보다 오래되었으면 거부합니다. 전환 뒤 다시 읽은 alias를 receipt의 `observed`로 출력합니다. alias가 없는 독립 복원 대상은 전환이 아니라 `collection.py <spec>`로 alias를 만듭니다. 전환에는 게시자 lease가 준 단조 증가 fencing 토큰(`--fence`)이 필수입니다. 원장(`--fence-ledger`, 기본 `~/.hy-home-qdrant-alias.fence.json`, 0600)은 처음 한 번 `--init-fence`로 현재 alias 세대에 대해 만들며, 원장이 없으면 토큰 0으로 보지 않고 전환을 거부합니다. 같은 잠금 안에서 원장의 가장 큰 토큰 이하이거나 예상 세대가 원장의 게시 세대·보류 세대와 다르면 쓰기 전에 거부합니다. 요청 전에 토큰과 보류 대상을 원장에 먼저 기록하므로, 응답이 유실되어도 그 토큰은 다시 쓸 수 없고 결과는 "sent but not confirmed"로 보고됩니다. 이때는 alias를 읽어 실제 세대를 `--switch-from`으로 두고 새 토큰으로 진행합니다. 관리 키는 이 호스트에만 있으므로 alias를 바꾸는 경로는 이 하나뿐이며, lease 만료와 토큰 발급은 Wiki 앱의 lease 계약(P05-T03)이 맡습니다.
5. 문제가 생기면 `--switch-from <새> --switch-to <이전> --rollback --fence <토큰>`으로 되돌립니다. 이전 세대는 되돌릴 필요가 없다고 확인될 때까지 지우지 않습니다.

자원 자체를 되돌리려면 alias를 지운 뒤 세대 collection을 지웁니다. 둘 다 관리 키로만 할 수 있고, 다른 collection은 건드리지 않습니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| REST `${QDRANT_PORT:-6333}` | `qdrant` | HOME 소비자는 `ai_net`에서 도는 문서 검색 평가(`scripts/lib/ops/docs_retrieval_eval.py`)뿐이며 평가 뒤 지우는 임시 collection만 쓴다. n8n workflow는 Qdrant를 쓰지 않는다. | HTTP REST이며 SSO 뒤에서 라우팅되고 `qdrant_api_key` API key가 필요하다. | key가 없으면 health 엔드포인트만 응답하며 `/readyz`와 Compose 헬스체크로 확인하고 RUN-0034를 따른다. |
| REST `qdrant-api` router | `qdrant` | 서버 B(`192.168.0.22`)의 blog-data가 상시 collection `vault-notes`를 쓴다. 색인 CLI `scripts/ops/vault-semantic-search.mjs`는 `vault-notes` 읽기·쓰기 JWT로 point 쓰기·삭제(`wait=true`)·scroll·query를 하는 단일 색인 운영 경로다. Obsidian 플러그인 `vault-related-notes`(0.5.0부터 독립 저장소 [buenhyden/vault-related-notes](https://github.com/buenhyden/vault-related-notes), BRAT로 설치; blog-data #1383 `0e85df3e`, 2026-12-10 00:04:45 KST 병합)는 색인하지 않는 읽기 전용 패널이자 query 소비자로, `vault-notes` 읽기 전용 JWT로 scroll과 벡터 포함 query만 한다. query·index CLI와 그 `query --json` 출력, payload, 제외 규칙(`isExcluded`)은 blog-data가, Qdrant 실행·기계 접근 경로·컬렉션별 읽기·쓰기 자격·가용성은 이 저장소가 소유한다. 저장소 이전만으로 컬렉션을 지우거나 다시 만들거나 자격을 재발급하지 않는다. 두 token은 `exp`가 없고 `qdrant_api_key` 회전 시 무효가 된다. 관리 key `qdrant_api_key`는 서버 B에 주지 않는다. collection은 이름 없는 768차원 `Cosine` 벡터 하나, keyword payload index `path`·`root`, 약 7,200 point이며 payload `text`에 노트 본문 조각이 있다. | `Host(qdrant.<DEFAULT_URL>)`, `Authorization: Basic`, `/collections/vault-notes`와 `/index`, `/points`, `/points/scroll`, `/points/query`, `/points/delete`만 받는다(`/points/query/groups`는 받지 않는다). `blog-export-windows`(서버 B만), `gateway-standard-chain`(출발지·router별 초당 100, burst 200), `qdrant-api-auth`(`traefik_qdrant_api_htpasswd`, Basic 헤더 제거)를 거친 뒤 Qdrant `api-key` 헤더가 필요하다. collection은 blog-data가 Vault에서 다시 만들 수 있어 HOME 백업 대상이 아니다. snapshot을 만들면 노트 본문이 들어가므로 개인 자료로 다룬다. key·Basic 비밀번호·JWT를 바꿀 때는 blog-data에 미리 알린다. | 틀린 Basic은 401, 서버 B가 아닌 출발지는 403, 다른 경로는 SSO router로 가서 302, 읽기 전용 JWT의 쓰기는 403, 초과 요청은 429이다(RUN-0034). client는 `Retry-After`만큼 기다린다. |
| gRPC `${QDRANT_GRPC_PORT:-6334}` | `qdrant` | 이 README는 소비자를 기록하지 않는다. | gRPC이며 네트워크 내부 전용이다. | 이 README는 실패 처리를 기록하지 않는다. |
| Prometheus 스크레이프 | `qdrant` | Prometheus | `qdrant_read_only_api_key`의 read-only key로 스크레이프한다. | 이 README는 실패 처리를 기록하지 않는다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

호스트로 게시하는 포트 선언이 없다. 연결 네트워크는 `ai_net`, `edge_net`, `obs_net`이다. (출처: `infra/04-data/qdrant/docker-compose.yml`의 `qdrant` 서비스)

###### Security Boundary
<!-- core-payload-level:4 -->

Compose가 참조하는 secret은 `qdrant_api_key`, `qdrant_read_only_api_key`이며 값은 저장소에 두지 않는다. 호스트로 게시하는 포트 선언은 없다. (출처: `infra/04-data/qdrant/docker-compose.yml`의 `qdrant` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

| Category   | Technology   | Notes                          |
| ---------- | ------------ | ------------------------------ |
| Engine     | [선언된 runtime 이미지](../../tech-stack.versions.json) | 단일 unprivileged 서비스 |
| REST API   | HTTP         | 포트 6333                      |
| gRPC API   | gRPC         | 포트 6334                      |
| Persistence | Local Bind  | `${DEFAULT_DATA_DIR}/qdrant/data` |

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

1. RAG 통합 패턴을 위해 시스템 가이드 (`docs/05.operations/01.guides/09.ai-and-search/0034-qdrant.md`)를 검토합니다.
2. 배포 시 `ai`나 `qdrant` profile이 활성화되어 있는지 확인합니다.
3. Snapshot은 persistent volume 안에 설정됩니다. owner 승인 백업 작업 전에 경로 매핑을 확인합니다.
4. `/readyz` 엔드포인트로 헬스를 모니터링합니다.

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

Classification은 `HOME`입니다. Qdrant는 `qdrant_api_key`(AI-008)의 API key가
필요하며 이것이 없으면 health 엔드포인트만 응답합니다. Prometheus는
`qdrant_read_only_api_key`(AI-009)의 read-only key로 스크레이프합니다.
Snapshot 복구는 동일 minor 또는 다음 minor의 새로운 target, 별도로 승인된
force가 아닌 한 존재하지 않는 목적지 collection, snapshot 크기의 약 2배에
해당하는 여유 디스크를 사용합니다. 소유 artifact는 `GDE-0034`, `POL-0034`,
`RUN-0034`입니다.

- Qdrant에 영향을 주는 README나 Compose 참조 변경 후에는 `bash scripts/validation/validate-docker-compose.sh`를 실행합니다.
- Qdrant 문서와 운영 링크를 동기화하려면 `python3 scripts/validation/run-ci-gate.py --profile changed`를 실행합니다.

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- Specialized 가이드 (`docs/05.operations/01.guides/README.md`)
- Qdrant 시스템 가이드 (`docs/05.operations/01.guides/09.ai-and-search/0034-qdrant.md`)
- Qdrant 운영 정책 (`docs/05.operations/02.policies/09.ai-and-search/0034-qdrant.md`)
- Qdrant 복구 런북 (`docs/05.operations/03.runbooks/09.ai-and-search/0034-qdrant.md`)
- [문서 인덱스](../../../docs/README.md)

런타임 고정 값은 Compose/Dockerfile 선언이 소유하며 [derived Compose 이미지 투영](../../tech-stack.versions.json)은 drift 검증을 제공합니다.

###### Service Readiness
<!-- core-payload-level:4 -->

| Field | Evidence |
| --- | --- |
| Purpose | `04-data`의 Qdrant 서비스 leaf; services: `qdrant`; [root docker-compose.yml](../../../docker-compose.yml)을 통해 root include 활성화 -> `infra/04-data/qdrant/docker-compose.yml` |
| Config files | `docker-compose.yml`, `provision/collection.py`, `provision/hy-home-llm-wiki.json` |
| Config values | 환경 키는 Compose가 소유함; exact profiles: `ai`, `ai-llm`, `qdrant` |
| Compose linkage | [root docker-compose.yml](../../../docker-compose.yml)을 통해 root include 활성화 -> `infra/04-data/qdrant/docker-compose.yml` |
| Networks | `ai_net`, `edge_net`, `obs_net` |
| Volumes | `qdrant-data:/qdrant/storage:rw`, `qdrant-data` |
| Ports | `${QDRANT_PORT:-6333}`, `${QDRANT_GRPC_PORT:-6334}` |
| Labels | `hy-home.tier`, `traefik.enable`, `traefik.http.routers.qdrant.rule`, `traefik.http.routers.qdrant.entrypoints`, `traefik.http.routers.qdrant.tls`, `traefik.http.routers.qdrant.middlewares`, `traefik.http.services.qdrant.loadbalancer.server.port`, `traefik.http.routers.qdrant-api.*` |
| Secret refs | `qdrant_api_key`, `qdrant_read_only_api_key` |
| Healthcheck | `qdrant`에 Compose healthcheck 선언됨 |
| Operations | Guide (`docs/05.operations/01.guides/09.ai-and-search/0034-qdrant.md`), Policy (`docs/05.operations/02.policies/09.ai-and-search/0034-qdrant.md`), Runbook (`docs/05.operations/03.runbooks/09.ai-and-search/0034-qdrant.md`) |
| Validation | [validate-docker-compose.sh](../../../scripts/validation/validate-docker-compose.sh); [run-ci-gate.py](../../../scripts/validation/run-ci-gate.py) (`python3 scripts/validation/run-ci-gate.py --profile changed`) |
| Troubleshooting | `docker compose config --quiet`부터 시작한 뒤 서비스 로그와 연결된 운영/runbook 증거를 확인함 |

###### Troubleshooting
<!-- core-payload-level:4 -->

- `docker compose config --quiet`로 Qdrant volume, 네트워크, label 참조가 정상 렌더링되는지 먼저 확인합니다.
- collection, snapshot, persistence 설정을 변경하기 전에 Qdrant 로그와 연결된 runbook을 확인합니다.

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
