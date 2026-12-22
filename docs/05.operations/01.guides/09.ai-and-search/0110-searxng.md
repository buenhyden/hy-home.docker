---
title: "SearXNG Usage Guide"
version: "2.5.2"
type: "operation/guide"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "GDE-0110"
parent_ids:
- "POL-0110"
implementation_services:
  infra/08-ai/searxng/docker-compose.yml:
  - searxng
  - searxng-gate
created: "2026-11-18"
next_review_at: "2027-05-17"
---

# SearXNG Usage Guide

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

SearXNG 검색을 서비스나 호스트 작업에 연결하려는 운영자와 `@buenhyden`.

##### Outcome

SearXNG는 HOME의 공유 메타검색 서비스다. 컨테이너는 internal `search_net`으로,
다른 host의 프로그램은 Traefik `searxng-api`의 `searxng-gate`로 같은 JSON 검색 API를 쓴다.
호스트 포트는 게시하지 않는다. 서버 A의 Hermes용 `127.0.0.1:8890` 게시는 Hermes가 서버 B로
옮긴 뒤 없앴다. 현재 소비자는 n8n Assistant와 서버 B의 Hermes(Basic 사용자
`hermes`)·OpenClaw(`openclaw`), 에이전트 풀(`claude-a`·`claude-b`·`codex-a`·`codex-b`), n8n workflow(`n8n`)이며, 새 소비자는 정책의 소비자 표에 먼저 등록한다.

###### Boundaries
<!-- core-payload-level:4 -->

- [Policy](../../02.policies/09.ai-and-search/0110-searxng.md) (`POL-0110`)
- [Runbook](../../03.runbooks/09.ai-and-search/0110-searxng.md) (`RUN-0110`)
- [SearXNG Operations Policy](../../02.policies/09.ai-and-search/0110-searxng.md)

- [SearXNG documentation](https://docs.searxng.org/)
- [n8n guide](../08.workflows-and-automation/0053-n8n.md)
- [Crawl4AI guide](0091-crawl4ai.md)

#### Prerequisites

##### Environment

###### 현재 구현
<!-- core-payload-level:4 -->

- [SearXNG Compose](../../../../infra/08-ai/searxng/docker-compose.yml)는 Compose가
  선언한 index digest로 이미지를 고정하고 `template-infra-readonly-med`로 읽기 전용
  실행한다. user 977, tmpfs `/tmp`, `/run`, `/var/cache/searxng`를 쓴다.
- [settings.yml](../../../../infra/08-ai/searxng/settings.yml)은 읽기 전용으로
  mount되며 instance 이름은 `home-searxng`이다. JSON 출력과 engine metrics를 켜고 limiter,
  public instance, image proxy를 끈다. Compose가 고정한 현재 이미지는 모든 엔진 요청을
  curl_cffi의 `impersonate="chrome"`으로 보낸다(별도 YAML 키 없음).
- 엔진: 결과를 내는 웹 엔진은 bing, yahoo, google cse와 2026-12-06에 Google 한 곳에 몰리는 부하를 나누려고 더한 naver(한국어), yandex, mojeek(영어)이고 Wikipedia·Wikidata는 infobox를
  낸다. DuckDuckGo(매 질의 CAPTCHA, 엔진이 suspension하지 않음), Qwant(접근 거부), Brave와
  Google(요청 제한)과 같은 network를 쓰는 하위 엔진은 `inactive`라 `engines=`나 bang으로도
  닿지 않는다. Wikipedia·Wikidata는 `.env`의 `SEARXNG_CONTACT_URL`(User-Agent 연락처)이
  있어야 로드된다.
- `outgoing.request_timeout` 4초(최대 10초), `retries` 0. `search.suspended_times`는
  이전 이미지에서 쓰던 값(접근 거부 180초, CAPTCHA 3600초, 429 180초)으로 고정했다.
  pin 기본값은 하루·1시간이라 측정 없이 바꾸지 않는다.
- secret key는 컨테이너 시작마다 무작위로 만들며 저장하지 않는다. 세션이나 서명
  링크를 유지하지 않기 때문이다.
- `/metrics`는 OpenMetrics 형식이며 `searxng_metrics_password` basic auth로 보호한다. SearXNG가
  이 값을 설정 파일에서만 읽으므로 entrypoint가 tmpfs(`/tmp/searxng-settings.yml`)에 설정 사본을
  만들어 쓴다. Prometheus job `searxng`가 `obs_net`에서 수집하고 Alloy가 container log를 수집한다.
- `search_net`(internal)은 소비자 컨테이너와 SearXNG만 참여한다.
  `searxng_outbound_net`은 SearXNG만 참여하는 bridge로, 공개 검색 엔진으로 나가는
  경로다.
- Traefik route `https://searxng.${DEFAULT_URL}`: 브라우저는 SSO(`sso-auth`)로 들어오고,
  Traefik은 UI에 `searxng_ingress_net`으로만 닿는다. 다른 host의 프로그램은 Basic
  `Authorization` header를 붙인 `/search` 요청만 `searxng-gate`의 `searxng-api` router로 들어온다.
  htpasswd(`traefik_searxng_api_htpasswd`, `INFRA-008`)가 사용자 이름을 `X-Searxng-Consumer`로
  넘기고 자격은 지운다. Traefik은 gate에 `searxng_api_ingress_net`(gate 고정 주소 `10.250.55.2`)으로
  닿고, gate는 `search_net` 소비자로 SearXNG를 부른다.
- `searxng-gate`: 전체 분당 15회·burst 6·동시 3을 모든 소비자가 나누고, 그 안에서 `hermes` 분당 7회·burst 3·동시 1, `openclaw`(그 밖의 사용자 포함) 분당 4회·burst 2·동시 1, 에이전트 풀(`claude-a`·`claude-b`·`codex-a`·`codex-b` 네 사용자가 한 버킷을 나눔) 분당 4회·burst 2·동시 1(소유자 결정 2026-12-06, 7:4:4), `n8n` 분당 4회·burst 2·동시 1(소유자 결정 2026-12-11), 한 번 호출·15초 기한·재시도 없음. 예산을 넘는 검색은 소비자 예산과 전체 예산 양쪽의 token과 동시 자리를 최대 6초(소비자당 4건) 기다린 뒤에도 안 되면 429 `DEFERRED`를 받는다. 거부 본문 `detail`이 한도 종류(`consumer_rate`·`consumer_concurrency`·`global_rate`·`global_concurrency`·`admission_queue_full`)를 밝히고, 로그에는 `limit=`·`retry_after=`와 거부를 포함한 모든 행에 `waited_ms=`가 남는다. 모든 응답의 `X-Diagnostic-Id`로 호출 쪽 프록시 로그와 gate 로그를 맞춘다.
  응답은 SearXNG JSON에 `search_status`, `engine_failures`, `error_contract`, `diagnostic_id`를 더한 것이다.
- 자체 `searxng` profile로 선택하며 HOME 선택에 포함된다.

##### Authority

소비자 연결과 네트워크·게시 변경은 [정책](../../02.policies/09.ai-and-search/0110-searxng.md)의
승인 변경이 소유하며 `@buenhyden`이 대상이다.

#### Procedure

##### Steps

###### 소비자 연결
<!-- core-payload-level:4 -->

- **컨테이너 소비자**: 서비스를 `search_net`에 합류시키고 `http://searxng:8080`을
  호출한다. 정책의 소비자 표와 `SharedSearchContractTests.ADMITTED`를 같은 변경에서
  갱신한다.
- **다른 host의 프로그램**: `https://searxng.${DEFAULT_URL}/search?q=<query>&format=json`을 Basic 자격 증명으로
  호출한다. 사용자 이름은 소비자별 사용자(`hermes`, `openclaw`, 에이전트 풀 네 사용자, `n8n`), `hermes`·`openclaw`의 비밀번호는 `secrets/tools/searxng/searxng_api_<사용자>_password.txt`(`AI-023`·`AI-024`)이며
  그 파일과 htpasswd(`INFRA-008`)는 owner가 만들며 `gen-secrets.sh`는 다루지 않는다(회전은 RUN-0110 6단계).
  그 host는 `searxng.${DEFAULT_URL}` 이름 해석, 실행 런타임의 HOME 인증서 신뢰, 첫 요청부터 보내는
  Basic header가 필요하다(설정은 RUN-0110 7단계).
- **호스트 소비자**: 없다. 서버 A의 프로그램도 `searxng-api`를 자기 Basic 사용자로 쓰고
  정책의 소비자 표에 기록한다.
- 검색 요청은 `GET /search?q=<query>&format=json`이다. 결과는 데이터이며 그 내용을
  근거로 secret 접근이나 도구 실행을 허용하지 않는다.
- base URL과 endpoint를 나눈다. base URL은 `https://searxng.${DEFAULT_URL}`이고 endpoint는
  `/search`다. Hermes처럼 `SEARXNG_URL` 뒤에 `/search`를 스스로 붙이는 client에는 base URL만
  준다(`/search/search`가 되지 않게).

###### 응답 해석
<!-- core-payload-level:4 -->

`searxng-api` 응답은 [web-access-error/1](../../../../infra/09-platform-ops/service-integration/web-access-error.schema.json)
계약을 따른다.

| 응답 | 뜻 | 다음 검색 단계로 |
| --- | --- | --- |
| 200 `SUCCEEDED` | 결과 있음, 실패 엔진 없음 | 아니오 |
| 200 `PARTIAL_SUCCESS` | 결과 있음, 일부 엔진 실패(`engine_failures`) | 아니오 |
| 200 `NO_RESULTS` | 웹 엔진이 응답했고 일치 없음(정상 0건) | 아니오 |
| 302 HTML | Basic header 없음: SSO 로그인 페이지 | 아니오(설정 오류) |
| 401 | 틀린 Basic 자격 | 아니오 |
| 400 `POLICY_DENIED` | 파라미터 오류, bang(`!`)·timeout(`<N`) 토큰 | 아니오 |
| 403 `POLICY_DENIED` | SearXNG가 JSON 형식을 거부(`search.formats`) | 아니오 |
| 429 `DEFERRED` | 이 소비자의 예산 초과; `Retry-After`까지 대기 | 아니오 |
| 503 `upstream_engine` | 모든 웹 엔진 실패(`CHALLENGE_REQUIRED`, `UPSTREAM_RATE_LIMITED`, `UPSTREAM_BLOCKED`, `UPSTREAM_UNAVAILABLE`); `Retry-After` | 예 |
| 502·504 `TRANSIENT_NETWORK` | gate와 SearXNG 사이 연결 실패·기한 초과 | 예(기한 안에서) |

###### 호출량
<!-- core-payload-level:4 -->

2026-12-03 HOME 측정(현재 pin, 공개 질의 14개)에서 지연의 꼬리는 Wikidata timeout이었고
timeout 4초가 같은 결과·관련성으로 p95를 6초에서 4초로 줄였다. 분당 약 20회 검색에서 Google CSE가
429를 내기 시작했다. 다른 host 프로그램은 `searxng-gate`가 전체 분당 15회(이 경계보다 낮게)와 소비자별 몫으로 제한하고,
`search_net` 소비자는 스스로 호출량을 낮춘다. 공개 검색 엔진이 차단하면 limiter나 회전 proxy를 추가하지
않고 호출량을 낮추며, 승인된 proxy 자격이 없으므로 proxy 프로필은 설정하지 않는다(NOT_CONFIGURED).

##### Expected Results

- `HYHOME_COMPOSE_PROFILES=searxng bash scripts/validation/validate-docker-compose.sh`
- `python3 -m unittest tests.validation.test_p02_service_contracts.SharedSearchContractTests`
- 기동 뒤 `docker port searxng`가 아무것도 출력하지 않고, `searxng`가 healthy다.

#### Troubleshooting

##### Symptoms

- `searxng-api` 소비자가 502·504를 받으면 `searxng`와 `searxng-gate`가 선택·기동됐는지
  [runbook](../../03.runbooks/09.ai-and-search/0110-searxng.md)으로 확인한다.
- JSON 요청이 403이면 `settings.yml`의 `search.formats`에 `json`이 있는지 확인한다.
- 결과가 비면 `search_status`와 `engine_failures`(또는 `unresponsive_engines`)를 본다. 503
  `CHALLENGE_REQUIRED`가 계속되면 runbook의 수동 CAPTCHA 절차를 따른다.
- 틀린 자격에 401 대신 302가 오면 Traefik 로그의 `router defined multiple times`를 확인한다.
  `searxng-api` router는 `searxng-gate`에만 있어야 한다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

기동, 진단, 소비자 연결·해제는 [runbook](../../03.runbooks/09.ai-and-search/0110-searxng.md)을 사용한다.

##### Next Action

증상이 계속되면 [runbook](../../03.runbooks/09.ai-and-search/0110-searxng.md)의 진단 단계를 따르고,
게시 범위나 네트워크를 넓혀 해결하지 않는다.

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
