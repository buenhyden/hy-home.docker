---
title: "n8n 검색·수집 도구 흐름"
version: "0.1.2"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-06"
---

# n8n 검색·수집 도구 흐름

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

n8n의 일반 workflow가 SearXNG, Firecrawl, Crawl4AI를 같은 방식으로 쓰도록 만든 재사용 흐름 네 개입니다(D-N8N, SPEC-0276 TSK-0046). 세 서비스 모두 다른 소비자와 같은 Traefik HTTPS gate를 통하고 n8n 전용 자격을 씁니다.

###### Audience
<!-- core-payload-level:4 -->

n8n workflow 작성자, 자격 등록·활성화 승인자입니다.

###### Scope
<!-- core-payload-level:4 -->

정의·binding·검사만 둡니다. 실제 등록과 활성화는 n8n W3 판본 적용(SPEC-0276 TSK-0042) 뒤 소유자의 자격 준비와 승인으로 합니다. Hermes·OpenClaw 연결은 D-CLIENT, Wiki dispatch는 D-WIKI가 소유합니다.

###### Structure
<!-- core-payload-level:4 -->

| 흐름 | 파일 | 호출 |
|---|---|---|
| SearXNG 검색 | [`searxng-search.json`](searxng-search.json) | `GET https://searxng.hy.home.arpa/search`(Basic) |
| 에이전트 gateway(D-AGENT) | [`agent-gateway.json`](agent-gateway.json) | 에이전트별 webhook `hyhome-agent/<consumer>`(HeaderAuth) → 승인된 하위 흐름 두 개만 호출. 중복 요청은 Postgres 원자 claim(`agent_gateway.requests`, [`agent-gateway.sql`](agent-gateway.sql))으로 409 |
| Firecrawl scrape | [`firecrawl-collect.json`](firecrawl-collect.json) | `POST https://firecrawl.hy.home.arpa/v2/scrape`(Bearer), 조건부 cloud fallback |
| Crawl4AI 수집 | [`crawl4ai-collect.json`](crawl4ai-collect.json) | `POST https://crawl4ai.hy.home.arpa/crawl`(Bearer, profile `static`) |
| 검색 후 수집 | [`search-and-collect.json`](search-and-collect.json) | 검색 → 서로 다른 host의 공개 URL 최대 3개 → 고른 crawler 하나 |

[`binding.json`](binding.json)이 흐름 ID, credential 이름, Data Table과 등록 상태를 가집니다.

##### Interfaces

###### Inputs and Outputs
<!-- core-payload-level:4 -->

- 모든 HTTP 노드는 고정 origin을 씁니다. 사용자 입력은 query나 본문 필드로만 들어가고 URL·인증·proxy를 바꾸지 못합니다.
- 응답은 `fullResponse`와 `neverError`로 받아 `Classify Reply`가 하나의 규칙으로 분류합니다: 2xx `ok`, 429 `deferred`, 401·403 `refused`, 0·499·504 `unknown`, 그 밖은 `failed`. 진단 ID(`X-Diagnostic-Id`), `error_origin`, `failure_class`, `Retry-After`를 그대로 넘깁니다.
- 자동 재시도는 끕니다. `unknown`은 같은 실행에서 다시 보내지 않습니다.
- client timeout은 gate 시한보다 깁니다: SearXNG 20초, Firecrawl scrape 80초(gate 75초), Crawl4AI 35초(`static` 30초). redirect는 따라가지 않고 인증서 검사는 켜 둡니다.
- Crawl4AI는 바깥 200만 보지 않고 결과마다 `success`와 `status_code`를 확인합니다.
- 검색이 실패하면 `Search And Collect`는 그 이유로 멈추고 "결과 0건"으로 바꾸지 않습니다.

###### Security Boundary
<!-- core-payload-level:4 -->

소유자 결정(2026-12-06, 같은 날의 "self-hosted만" 결정을 대체): Firecrawl은 self-hosted gate를 항상 먼저 부르고, cloud API(`https://api.firecrawl.dev/v2/scrape`)는 다음을 모두 만족할 때만 씁니다.

- 호출자가 `allow_cloud: true`를 넘겼습니다(공개 내용이라는 호출자 확인). 기본값은 `false`입니다.
- self-hosted 쪽을 쓸 수 없습니다: 요청이 나가지 않은 연결 오류(`ECONNREFUSED`, `ENOTFOUND`, `EHOSTUNREACH`, `EAI_AGAIN`), 또는 대상 사이트·인증·정책 탓이 아닌 500·502·503.
- 인증·정책 거부, 대상 사이트 실패, `UNKNOWN_OUTCOME`·499·504·timeout 뒤에는 쓰지 않습니다.
- 무료 credit 안에서만 씁니다. Data Table `firecrawl_cloud_usage`의 `credits` 행에 호출마다 미리 1을 더하고, `CLOUD_CREDIT_LIMIT`(기본 400)에 닿거나 cloud가 402를 돌려주면 멈춥니다. cloud key는 소유자의 무료 plan key 하나를 모든 클라이언트가 함께 씁니다(소유자 결정 K, 2026-12-06). 그래서 이 한도는 무료 한도 전체가 아니라 n8n 몫에서 여유를 뺀 값으로 소유자가 맞춥니다.

공개 JSON에는 credential을 넣지 않습니다. 값은 n8n 암호화 저장소에만 있습니다.

#### Usage

##### Prerequisites

- SearXNG: Traefik Basic 사용자 `n8n`(RUN-0110 6단계와 같은 방법). gate에 몫을 따로 두지 않으면 기본 몫(분당 6회)을 씁니다.
- Firecrawl: consumer `n8n`은 이미 활성(만료 2027-03-04)입니다. token 값을 n8n credential에 넣습니다.
- Crawl4AI: gate 소비자 목록(AI-016)에 `n8n`이 이미 활성(작업 `crawl`, profile `static`·`render`)입니다. token 값을 n8n credential에 넣습니다.
- Firecrawl cloud API key(선택, fallback 전용): 소유자의 공용 무료 plan key를 n8n credential `hyhome-firecrawl-cloud`로만 넣습니다.
- n8n main·worker는 HOME root CA(`NODE_EXTRA_CA_CERTS`)와 gate host 세 개의 `extra_hosts`를 갖습니다(n8n Compose).

##### Selected Start

1. 소유자가 `binding.json`의 `secret_refs`와 같은 이름으로 n8n credential을 만듭니다.
2. Data Table `firecrawl_cloud_usage`를 만들고 `{key: "credits", used: 0, exhausted: false}` 한 행을 넣습니다.
3. 공식 import(`n8n import:workflow`)로 네 파일을 등록합니다. 등록본은 비활성입니다.
4. 편집기에서 각 HTTP 노드에 같은 이름의 credential을 연결합니다.
5. 하위 흐름 세 개, 통합 흐름 순서로 활성화합니다.

#### Checks

##### Readiness

```bash
python3 -m unittest tests.validation.test_n8n_search_tools
HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_search_tools.IsolatedImport
```

검사는 승인된 host 네 개만 허용하고, cloud 노드에는 `Use Cloud`의 참 분기에서 credit 예약을 거친 경로로만 닿는지 확인합니다. 격리 import는 W3 판본 이미지에서 네 흐름이 비활성으로 들어가는지만 봅니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [Firecrawl gate 런북](../../../../../docs/05.operations/03.runbooks/09.ai-and-search/0113-firecrawl.md)
- [SearXNG 런북](../../../../../docs/05.operations/03.runbooks/09.ai-and-search/0110-searxng.md)

###### Observability and Recovery
<!-- core-payload-level:4 -->

결과마다 진단 ID를 넘기므로 gate 로그와 `hy_search_gate_requests_total`로 대조합니다. 실제 호출·거부·회복 시험은 등록 뒤 TSK-0046의 수용 행렬로 합니다.

## 적용과 확인

### 적용 방법

위 Selected Start를 따릅니다.

### 확인 기준

위 Readiness와 TSK-0046의 수용 행렬을 따릅니다.

## 관계와 출처

### 관련 문서

- [n8n workloads](../README.md)

### 외부 근거

- n8n HTTP Request 노드: <https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/>
- Firecrawl scrape API: <https://docs.firecrawl.dev/api-reference/endpoint/scrape>
