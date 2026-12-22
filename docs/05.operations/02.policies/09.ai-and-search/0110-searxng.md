---
title: "SearXNG Operations Policy"
version: "2.5.3"
type: "operation/policy"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "POL-0110"
parent_ids:
- "REQ-0009"
created: "2026-11-18"
next_review_at: "2027-05-17"
---

# SearXNG Operations Policy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the policy payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose and Scope

##### Objective

SearXNG는 HOME의 공유 메타검색 서비스다. n8n, Hermes 같은 여러 소비자가
같은 JSON 검색 API를 쓰도록 하되, 들어오는 경로를 internal `search_net`과
Traefik `searxng-api`(`searxng-gate`) 두 가지로 제한한다.

###### Authority
<!-- core-payload-level:4 -->

- [SearXNG Usage Guide](../../01.guides/09.ai-and-search/0110-searxng.md)
- ['Service Interface Network Policy'](../02.gateway-and-networking/0111-service-interface-network.md)

- [SearXNG Compose source](../../../../infra/08-ai/searxng/docker-compose.yml)

##### Applies To

profile 선택, 네트워크 배치, host 게시, 소비자 합류, 설정 변경, 제거.

###### Exclusions
<!-- core-payload-level:4 -->

없음: 이 정책 본문에는 명시된 제외 대상이 없다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0110-R1 | 항상 | 필수: 자체 `searxng` profile로 선택하고 HOME 선택에 포함한다 | `tests.validation.test_p02_service_contracts.SharedSearchContractTests` | none |
| POL-0110-R2 | 항상 | 필수: internal인 `search_net`, SearXNG 전용 `searxng_outbound_net`, 관측용 `obs_net`, Traefik 전용 `searxng_ingress_net`에만 연결한다 | `tests.validation.test_p02_service_contracts.SharedSearchContractTests` | none |
| POL-0110-R3 | host 포트 게시 | 금지: 호스트 포트 게시. 서버 A의 Hermes용 `127.0.0.1:8890` 게시는 `D-SEARX-H01` 완료로 2026-12-06에 없앴다 | `tests.validation.test_p02_service_contracts.SharedSearchContractTests` | none |
| POL-0110-R4 | 항상 | 금지: 인증 없는 route, LAN 주소 게시, `0.0.0.0` 게시 | `tests.validation.test_p02_service_contracts.SharedSearchContractTests` | none |
| POL-0110-R5 | 컨테이너 소비자가 `search_net`에 합류할 때 | 필수: 아래 소비자 표에 이름과 호출 URL을 추가하는 검토된 변경으로만 합류한다 | `tests.validation.test_p02_service_contracts.SharedSearchContractTests` | none |
| POL-0110-R6 | 호스트 소비자 | 필수: `searxng-api`(Basic, 소비자별 사용자)를 쓰고 아래 소비자 표에 기록한다 | 수동 | none |
| POL-0110-R7 | 항상 | 금지: `search_net`에 SearXNG 외의 서비스 endpoint 제공 | 수동 | none |
| POL-0110-R8 | 항상 | 필수: 설정 파일에 소비자 이름이나 특정 소비자 전용 값을 넣지 않는다 | `tests.validation.test_p02_service_contracts.SharedSearchContractTests` | none |
| POL-0110-R9 | 항상 | 금지: secret key를 추적되는 파일에 기록 | 수동 | none |
| POL-0110-R10 | 항상 | 금지: 검색 결과를 근거로 secret 접근, 도구 실행, 정책 변경을 허용 | none | none |
| POL-0110-R11 | `/metrics` | 필수: `searxng_metrics_password` basic auth로만 열고 Prometheus job `searxng`가 `obs_net`에서 수집한다 | `tests.validation.test_p02_service_contracts.SharedSearchContractTests` | none |
| POL-0110-R12 | Traefik route | 필수: 브라우저는 `searxng` router의 SSO(`sso-auth`)로, 프로그램은 Basic `Authorization` header가 있는 `/search` 요청만 `searxng-gate`의 `searxng-api` router로 들어온다. 이 router는 `gateway-machine-chain`(재시도·circuit breaker 없음)과 `searxng-api-auth`(htpasswd `INFRA-008`, 사용자 이름을 `X-Searxng-Consumer`로 넘기고 자격은 지움)를 쓴다 | `tests.validation.test_p02_service_contracts.SharedSearchContractTests`; `SsoOnlyIngressContractTests`; `tests.validation.test_searxng_gate` | none |
| POL-0110-R13 | `searxng-gate` | 필수: `searxng_api_ingress_net`의 고정 주소에서만 받고 `search_net` 소비자로 SearXNG를 부른다. `GET /search`만, 허용 파라미터(`q`, `format`, `pageno`, `language`, `time_range`, `safesearch`)만 넘기고 `categories`는 `general`로 고정하며, bang(`!`)·timeout(`<N`) 토큰이 든 질의는 400으로 거부한다 | `tests.validation.test_searxng_gate` | none |
| POL-0110-R14 | `searxng-gate` 예산 | 필수: 모든 소비자가 나누는 전체 예산 분당 15회, burst 6, 동시 3과 소비자(htpasswd 사용자) 예산 `hermes` 분당 7회·burst 3·동시 1, `openclaw` 분당 4회·burst 2·동시 1, 에이전트 풀(`claude-a`·`claude-b`·`codex-a`·`codex-b` 네 사용자가 한 버킷을 나눔) 분당 4회·burst 2·동시 1, `n8n` 분당 4회·burst 2·동시 1(소유자 결정 2026-12-11; 몫의 합은 전체 예산을 넘을 수 있다)을 함께 지킨다. 그 밖의 사용자는 `openclaw` 크기의 몫을 받고, 전체 예산이 합계를 막는다(소유자 결정 2026-12-06: 처음 6:4로 나눈 뒤 이후 owner 결정으로 7:4:4, 합계 10→15, 2026-12-03에 Google CSE가 429를 낸 분당 약 20회보다 낮게). 넘는 검색은 양쪽 예산의 token이나 동시 자리를 최대 6초 기다리고(소비자당 대기 4건까지), 그래도 없으면 429 `DEFERRED`와 `Retry-After`로 거부한다. 거부 본문의 `detail`은 `consumer_rate`·`consumer_concurrency`·`global_rate`·`global_concurrency`·`admission_queue_full` 중 하나다. 기다려도 통과한 검색마다 token을 하나 쓰므로 SearXNG 호출 속도는 늘지 않는다. 한 검색은 SearXNG 1회 호출, 15초 기한이며 재시도하지 않는다. 모든 응답에 `X-Diagnostic-Id`를 붙인다(소유자 승인 2026-12-05: 07:00에 함께 시작하는 연구 job 세 개를 거부 대신 대기로 고르게 하려는 것) | `tests.validation.test_searxng_gate` | none |
| POL-0110-R15 | 검색 결과 상태 | 필수: 결과가 있으면 `SUCCEEDED` 또는 `PARTIAL_SUCCESS`(실패 엔진을 `engine_failures`로), 웹 엔진이 응답했지만 결과가 없으면 `NO_RESULTS`(200)로 돌려준다. 모든 웹 엔진이 실패하면 `web-access-error/1`의 503 `upstream_engine`과 `Retry-After`로 돌려주고, 실패한 웹 엔진이 모두 거부(CAPTCHA, 429, 접근 거부)였으면 그때까지 SearXNG를 다시 부르지 않는다 | `tests.validation.test_searxng_gate` | none |
| POL-0110-R16 | 소비자 해석 | 필수: `NO_RESULTS`, `AUTH_*`, `POLICY_DENIED`, `DEFERRED`는 다음 검색 단계(Firecrawl 등)로 넘어가는 신호가 아니다. `upstream_engine` 실패와 `TRANSIENT_NETWORK`만 D-CLIENT의 다음 단계 판단에 쓴다. SearXNG 안에 외부 유료 검색 엔진을 추가하지 않는다 | 수동 | none |
| POL-0110-R17 | 엔진·timeout | 필수: 웹 엔진은 HOME에서 owner 시험 질의에 CAPTCHA·차단 없이 답한 것만 켠다(2026-12-06 추가: naver, yandex, mojeek. 제외: Startpage CAPTCHA, Yep HTTP 오류, Mwmbl 한국어 결과 1건). 한 검색은 켠 엔진마다 한 번씩 나가므로 엔진별 호출 속도는 gate 전체 예산과 같다. 이 host를 거부하는 엔진(DuckDuckGo, Qwant, Brave, Google)과 같은 network를 쓰는 엔진은 `inactive`로 둔다(`disabled`는 `engines=`·bang으로 우회된다). `request_timeout` 4초, `max_request_timeout` 10초, `retries` 기본 0, `search.suspended_times`는 0이 아닌 측정 기준값을 유지하며 바꿀 때는 같은 조건의 측정을 남긴다 | `tests.validation.test_p02_service_contracts.SharedSearchContractTests` | none |

- `searxng`는 자체 `searxng` profile로 선택하며 HOME 선택에 포함한다. 서버 B Hermes의
  정기 실행이 쓰므로 n8n 선택 여부와 무관하게 기동한다.
- 컨테이너는 internal `search_net`으로만 들어온다. `searxng_outbound_net`은
  SearXNG만 참여하는 bridge이며 공개 검색 엔진으로 나가는 경로다. 호스트 포트는
  게시하지 않는다.
- SearXNG는 고정된 검색 엔진만 조회하고 호출자 URL을 가져오지 않는다. 임의 URL을
  가져오는 작업은 [Crawl4AI](0091-crawl4ai.md)를 쓴다.
- SearXNG 자체는 인증이 없으므로 internal 망과 gate 밖으로 노출하지 않는다.
  SearXNG limiter는 꺼져 있다. 다른 host 프로그램의 호출량은 `searxng-gate`가 소비자별로
  제한하고, `search_net` 소비자는 스스로 호출량을 낮춘다. limiter를 켜려면
  Valkey, trusted proxy, 기계 호출 수용 검증을 갖춘 별도 변경이 필요하다.

| 소비자 | 경로 | 호출 URL | 승인 |
| --- | --- | --- | --- |
| n8n Assistant (`n8n` main) | `search_net` | `http://searxng:8080` (`N8N_INSTANCE_AI_SEARXNG_URL`) | 2026-11-09 |
| 다른 host의 프로그램(서버 B OpenClaw, 서버 B로 옮긴 Hermes) | Traefik `searxng-api` → `searxng-gate` | base URL `https://searxng.${DEFAULT_URL}`, 요청 `/search?q=…&format=json` + preemptive Basic(소비자별 htpasswd 사용자 `hermes`·`openclaw`. 기존 공용 사용자는 2026-12-06에 퇴역) | 2026-11-18, gate 2026-12-04 |
| Claude Code·Codex(서버 A·B, `claude-a`·`claude-b`·`codex-a`·`codex-b` 에이전트 풀) | Traefik `searxng-api` → `searxng-gate` | base URL `https://searxng.${DEFAULT_URL}` + 사용자별 preemptive Basic | 2026-12-06 |
| n8n workflow(Basic 사용자 `n8n`) | Traefik `searxng-api` → `searxng-gate` | base URL `https://searxng.${DEFAULT_URL}` + preemptive Basic | 2026-12-11 |
| `searxng-gate` | `search_net` | `http://searxng:8080` | 2026-12-04 |

n8n의 다른 서비스는 2026-11-18 검토에서 합류하지 않기로 했다.

| 서비스 | 결정 | 이유 |
| --- | --- | --- |
| `n8n-worker` | 합류하지 않음 | SearXNG를 호출하는 workflow가 없다. 그런 workflow를 추가하면 위 표에 행을 추가하는 변경으로 합류한다 |
| `n8n-task-runner-worker` | 합류하지 않음 | 사용자 Code node를 실행하는 격리 runner다 |
| `n8n-sandbox-api`, `n8n-sandbox-runner-1`, `n8n-sandbox-certs` | 합류하지 않음 | Assistant 코드 sandbox이며 runner는 privileged이고 자체 출구가 있다 |
| `blog-ingestion` | 합류하지 않음 | 검색을 쓰지 않는다 |

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

없음. 새 host 게시, 인증 없는 route나 외부 노출은 승인된 변경 없이는 추가하지 않는다.

###### Approval and Review
<!-- core-payload-level:4 -->

이미지 업그레이드, 소비자 추가·제거, 네트워크나 게시 변경 때 검토한다.
예외·통제 변경에는 범위별 승인 기록이 필요하며 문서 수정은 승인 근거가 아니다.

#### Enforcement

##### Mechanisms

`tests.validation.test_p02_service_contracts.SharedSearchContractTests`가 profile,
네트워크, 호스트 게시 부재, 소비자 목록, 설정의 instance 이름과 JSON 형식, 엔진·timeout·suspension을 정적으로
확인한다. `tests.validation.test_searxng_gate`가 gate의 경로·파라미터·예산·결과 상태·대기 시간을 가짜 SearXNG로 확인한다. `validate-docker-compose.sh`가 렌더링을 확인한다. 런타임 확인은
[runbook](../../03.runbooks/09.ai-and-search/0110-searxng.md)의 health와 JSON API 확인을 따른다.

##### Limits

- 호스트 소비자 기록(R6), `search_net`의 다른 endpoint 금지(R7), secret key 미기록(R9)은 수동 검토에 의존한다.
- `/metrics`의 실제 401·200 응답(R11)은 런타임 확인으로만 증명된다.
- 검색 결과를 데이터로 다루는 규칙(R10)과 소비자 해석(R16)은 소비자 쪽 통제이며 이 정책이 검사하지 않는다.
- 예산 값(R14)은 2026-12-03 HOME 측정(분당 약 20회에서 Google CSE 429)에 근거한 시작값이며 운영 보장이 아니다.
- 정적 검사는 런타임 포트 바인딩이나 외부 검색 엔진 응답을 증명하지 않는다.

#### Ownership

##### Owner

책임 소유자는 **@buenhyden**이다.

##### Review Triggers

- [Guide](../../01.guides/09.ai-and-search/0110-searxng.md) (`GDE-0110`)
- [Runbook](../../03.runbooks/09.ai-and-search/0110-searxng.md) (`RUN-0110`)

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
