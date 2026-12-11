---
title: "n8n 검색·수집 도구 흐름"
version: "0.3.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-11"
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

n8n의 일반 workflow가 SearXNG, Firecrawl, Crawl4AI를 같은 방식으로 쓰도록 만든 재사용 흐름 네 개와 Firecrawl cloud 예산 원장입니다(D-N8N, SPEC-0276 TSK-0046). 세 서비스 모두 다른 소비자와 같은 Traefik HTTPS gate를 통하고 n8n 전용 자격을 씁니다. 검색 순서·전환 조건·시한·n8n 몫은 [검색 provider 정책](../../../../09-platform-ops/service-integration/search-provider-policy.json)의 현재 판(`policy_version`)을 그대로 소비합니다.

###### Audience
<!-- core-payload-level:4 -->

n8n workflow 작성자, 자격 등록·활성화 승인자입니다.

###### Scope
<!-- core-payload-level:4 -->

정의·binding·원장 DDL·검사만 둡니다. 실제 import, credential 연결, `budget.sql` 적용, main·worker 실제 호출은 n8n W3 판본(`binding.json`의 `n8n_version`) 적용 뒤 소유자의 자격 준비와 승인으로 합니다. Hermes·OpenClaw 연결은 D-CLIENT, Wiki dispatch는 D-WIKI가 소유합니다.

###### Structure
<!-- core-payload-level:4 -->

| 파일 | 내용 |
|---|---|
| [`generate.py`](generate.py) | 아래 JSON 다섯 개(검색 흐름 네 개와 agent gateway)를 만듭니다. JSON을 직접 고치지 않습니다 |
| [`searxng-search.json`](searxng-search.json) | 정책 1단계 SearXNG(`GET /search`, Basic 사용자 `n8n`), 가용성 실패면 2a·2b를 Firecrawl 흐름에 맡김 |
| [`firecrawl-collect.json`](firecrawl-collect.json) | binding이 허용한 `search`·`scrape`·`map`·`crawl`(10쪽 이하, `Idempotency-Key` 필수)·자기 job의 `status`·`cancel`, 조건부 cloud(2b) |
| [`crawl4ai-collect.json`](crawl4ai-collect.json) | `POST /crawl`(profile `static`, URL 5개 이하) |
| [`search-and-collect.json`](search-and-collect.json) | 검색 → 서로 다른 host의 공개 URL 최대 3개 → 고른 crawler 하나 |
| [`budget.sql`](budget.sql) | n8n DB의 `search_budget` 원장: 예약·확정·환급·UNKNOWN |
| [`agent-gateway.json`](agent-gateway.json) | 에이전트 gateway(D-AGENT): 에이전트별 webhook `hyhome-agent/<consumer>`(HeaderAuth) → 접수 기록 → 승인된 하위 흐름 두 개만 호출(cloud 없음) → 결과 상태 기록. `op: status`는 호출자 자신의 키만 조회 |
| [`agent-gateway.sql`](agent-gateway.sql) | gateway 접수 원장(`agent_gateway`): 호출자 키별 1회 실행, 같은 키의 다른 요청은 충돌, `UNKNOWN` 유지, 15분 넘게 미정산이면 `UNKNOWN`, 대사는 owner만 |
| [`binding.json`](binding.json) | 흐름 ID, credential 이름, 원장, 등록 상태 |

##### Interfaces

###### Inputs and Outputs
<!-- core-payload-level:4 -->

- 모든 HTTP 노드는 고정 origin을 씁니다. 사용자 입력은 검증된 본문 필드나 UUID job ID로만 들어가고 origin·인증·proxy를 바꾸지 못합니다. 내부 이름(`.arpa`·`.home`·`.lan` 등)·IP 주소·인증 정보가 든 URL은 거부합니다.
- 결과는 정책의 outcome 이름(`SUCCEEDED`, `NO_RESULTS`, `AUTH_REQUIRED`, `FORBIDDEN`, `POLICY_DENIED`, `RATE_LIMITED`, `UNKNOWN_OUTCOME`, `DEADLINE_EXCEEDED`, `FREE_LIMIT_REACHED`, `NOT_READY` 등)과 진단 ID, `error_origin`, `failure_class`, `Retry-After`(초 또는 HTTP-date)를 넘깁니다.
- 다음 provider로는 정책 `to_next_on`(`TRANSIENT_NETWORK`, `UPSTREAM_UNAVAILABLE`, `UPSTREAM_ERROR`)일 때만 넘어갑니다. 401·403, 정책 거부, 429, timeout, UNKNOWN, 대상 사이트 실패는 그 자리에서 끝납니다. 자동 재시도는 없습니다.
- 시한: 검색 전체는 50초(제어 2초 제외)의 절대 시한 하나를 쓰고, 단계마다 정책 예산(SearXNG 12초, Firecrawl 14초, cloud 8초)을 client timeout으로 씁니다. 남은 시간이 다음 단계 예산보다 짧으면 시작하지 않고 `DEADLINE_EXCEEDED`로 끝냅니다. 수집 호출은 gate 시한보다 5초 깁니다(scrape 80초, map 40초, crawl 20초, status·cancel 15초, Crawl4AI 35초).
- cloud 뒤 정책 다음 단계(3a Tavily)는 n8n에 자격·배분이 없어 `next_step`으로 이름만 남기고 부르지 않습니다.

###### Security Boundary
<!-- core-payload-level:4 -->

cloud API(`https://api.firecrawl.dev/v2/`)는 다음을 모두 만족할 때만 씁니다.

- 호출자가 `allow_cloud: true`를 넘겼습니다(공개 내용이라는 호출자 확인). 기본값은 `false`입니다.
- 작업이 `search`·`scrape`·`map`입니다. crawl job은 self-hosted gate에만 둡니다.
- self-hosted gate 결과가 정책 2a의 `to_next_on`에 들고, 검색이면 cloud 단계 예산만큼 시간이 남았습니다.
- `budget.sql`의 `search_budget.reserve`가 n8n 몫 150 credits(정책 `allocations.firecrawl-cloud.n8n`) 안에서 `RESERVED`를 돌려줬습니다. 계정 상한 900이나 agent host lease 25/25는 n8n 예산이 아닙니다.

예약은 기간 행 잠금(`FOR UPDATE`)으로 직렬화하므로 여러 worker가 마지막 credit을 함께 가져가지 못합니다. 기존 n8n Data Table read→update 예약은 원자적이지 않아 없앴습니다. 결과 정산: 보내지지 않았거나 청구되지 않은 응답(연결 거부, 401·403, 402, 429, 정책 거부)만 환급하고, 402는 그 기간을 소진 처리합니다. `UNKNOWN_OUTCOME`은 `UNKNOWN`으로 남아 자동 환급되지 않으며 계속 사용량에 듭니다. 원장에는 질의·URL이 아니라 본문의 SHA-256만 남습니다.

공개 JSON에는 credential을 넣지 않습니다. 값은 n8n 암호화 저장소에만 있습니다.

#### Usage

##### Prerequisites

- SearXNG: Traefik Basic 사용자 `n8n`. gate가 n8n 몫으로 분당 4회를 따로 둡니다.
- Firecrawl: consumer `n8n`은 이미 활성(만료 2027-03-04)입니다. token 값을 n8n credential에 넣습니다.
- Crawl4AI: gate 소비자 목록(AI-016)에 `n8n`이 이미 활성(작업 `crawl`, profile `static`·`render`)입니다.
- Firecrawl cloud API key(선택, 2b 전용): 소유자의 공용 무료 plan key를 n8n credential `hyhome-firecrawl-cloud`로만 넣습니다.
- 예산 원장: W3 뒤 n8n DB에 `budget.sql`을 적용하고, 실행 권한만 가진 role을 credential `hyhome-n8n-search-budget`으로 둡니다.
- n8n main·worker는 HOME root CA(`NODE_EXTRA_CA_CERTS`)와 gate host 세 개의 `extra_hosts`를 갖습니다(n8n Compose).

##### Selected Start

1. 소유자가 `binding.json`의 `secret_refs`와 같은 이름으로 n8n credential을 만듭니다.
2. n8n DB에 `budget.sql`을 적용하고, credential role에 schema USAGE와 함수 네 개의 EXECUTE만 줍니다.
3. 실제 청구 주기로 기간 행 하나를 넣습니다: `INSERT INTO search_budget.period VALUES ('firecrawl-cloud', '<주기 시작>', '<주기 끝>', 'credits', '<정책 policy_version>', 150, false);` 확인된 무료 잔액이 더 작으면 그 값을 씁니다.
4. 공식 import(`n8n import:workflow`)로 네 파일을 등록합니다. 등록본은 비활성입니다.
5. 편집기에서 각 HTTP·Postgres 노드에 같은 이름의 credential을 연결합니다.
6. 하위 흐름 세 개, 통합 흐름 순서로 활성화합니다.

#### Checks

##### Readiness

```bash
python3 infra/07-workflow/n8n/workloads/search-tools/generate.py
python3 -m unittest tests.validation.test_n8n_search_tools
HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_search_tools.SearchBudgetSql tests.validation.test_n8n_search_tools.IsolatedImport
```

검사는 생성본과 커밋본의 일치, 정책 값(`policy_version`, 몫 150, `to_next_on`, 단계 예산, 50초 시한) 소비, 허용 호출 목록, 예약을 거친 경로로만 cloud에 닿는지, 분류·전환·정산 규칙을 봅니다. 통합 검사는 버리는 PostgreSQL에서 두 세션의 마지막 credit 경쟁, 기간 경계, UNKNOWN 비환급, 거부 뒤 비전환을 확인하고, W3 판본의 n8n 이미지에 네 흐름이 비활성으로 들어가는지만 봅니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [Firecrawl gate 런북](../../../../../docs/05.operations/03.runbooks/09.ai-and-search/0113-firecrawl.md)
- [SearXNG 런북](../../../../../docs/05.operations/03.runbooks/09.ai-and-search/0110-searxng.md)

###### Observability and Recovery
<!-- core-payload-level:4 -->

결과마다 진단 ID를 넘기므로 gate 로그와 `hy_search_gate_requests_total`로 대조합니다. `UNKNOWN` 예약은 소유자가 provider 사용량과 대조해 `search_budget.confirm`으로 확정합니다. 실제 호출·거부·회복 시험은 등록 뒤 TSK-0046의 수용 행렬로 합니다.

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
- n8n Postgres 노드: <https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.postgres/>
