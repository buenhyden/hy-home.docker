---
title: "Firecrawl Usage Guide"
version: "1.2.1"
type: "operation/guide"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-05"
layer: "operations"
artifact_id: "GDE-0113"
parent_ids:
- "POL-0113"
implementation_services:
  infra/08-ai/firecrawl/docker-compose.yml:
  - firecrawl-api
  - firecrawl-egress
  - firecrawl-gate
  - firecrawl-metrics-proxy
  - firecrawl-nuq-postgres
  - firecrawl-playwright
  - firecrawl-rabbitmq
  - firecrawl-redis
created: "2026-12-04"
next_review_at: "2027-06-01"
---

# Firecrawl Usage Guide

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

Firecrawl을 운영하거나 그 machine API를 연결하려는 운영자와 `@buenhyden`.

##### Outcome

Firecrawl은 HOME의 자체 호스팅 웹 수집·검색 서비스다. Crawl4AI와 병행하며, 공개 웹 검색의
2차 단계(SearXNG 다음, Tavily 앞)로 내장 DuckDuckGo를 쓴다(사용자 결정 Q04·Q10). 소비자는
`https://firecrawl.hy.home.arpa`의 `firecrawl-gate`를 거쳐서만 호출한다.

###### Boundaries
<!-- core-payload-level:4 -->
- [Policy](../../02.policies/09.ai-and-search/0113-firecrawl.md) (`POL-0113`)
- [Runbook](../../03.runbooks/09.ai-and-search/0113-firecrawl.md) (`RUN-0113`)
- [Crawl4AI guide](0091-crawl4ai.md), [SearXNG guide](0110-searxng.md)
- [Firecrawl self-host guide](https://docs.firecrawl.dev/contributing/self-host)

#### Prerequisites

##### Environment

###### 현재 구현
<!-- core-payload-level:4 -->
- [Compose](../../../../infra/08-ai/firecrawl/docker-compose.yml)는 `firecrawl` profile로 선택하는
  서비스 여섯 개를 선언한다. 어떤 서비스도 host 포트를 게시하지 않는다.
- 판본: 공식 self-host 가이드가 검증한 tag의 commit을 Dockerfile의 `FIRECRAWL_COMMIT`이 고정한다
  ([Compose](../../../../infra/08-ai/firecrawl/docker-compose.yml), [api.Dockerfile](../../../../infra/08-ai/firecrawl/api.Dockerfile), [playwright.Dockerfile](../../../../infra/08-ai/firecrawl/playwright.Dockerfile), [nuq-postgres.Dockerfile](../../../../infra/08-ai/firecrawl/nuq-postgres.Dockerfile)). 그 tag의 공개 이미지가 없어 API·Playwright·NuQ PostgreSQL을 고정 commit 소스에서
  빌드하고 `patches/`의 보정 패치를 적용한다. 기반 이미지는 digest로 고정한다.
- 보정 패치: 대상 TLS 검증 기본값, 검색 실패의 종류별 오류와 10초 deadline·연결 끊김 취소,
  DuckDuckGo 2페이지·anti-bot 재시도 없음, egress proxy 주소만 사설 주소 검사에서 예외, redirect
  상한 10, 로그에서 검색어·URL 경로·헤더·자격 제거, native crate의 git 의존성 고정.
- 서비스: `firecrawl-api`(API와 harness가 띄우는 worker들), `firecrawl-playwright`(Chromium,
  페이지 동시 1), 전용 `firecrawl-nuq-postgres`(PostgreSQL + pg_cron), 전용 `firecrawl-redis`
  (valkey, `noeviction`·AOF), `firecrawl-rabbitmq`(guest 없음, 관리 UI 없음), `firecrawl-egress`.
- 망: `firecrawl_data_net`, `firecrawl_browser_net`, `firecrawl_egress_net`(10.250.201.0/29)은 모두
  internal이다. 공개 웹으로는 `firecrawl-egress`만 `firecrawl_outbound_net`으로 나가며, DNS도 egress가
  답한다(AAAA 없음). egress는 Crawl4AI egress 코드를 별도 인스턴스로 재사용한다.
- 지표: `firecrawl-api`는 모든 포트를 모든 주소에 열기 때문에 Prometheus와 망을 공유하지 않는다.
  `firecrawl-metrics-proxy`가 `firecrawl_data_net`에서 worker 포트 3006(NuQ worker)·3007(prefetch)·
  3008(reconciler)의 `GET /metrics`만 받아 `firecrawl_metrics_net`(10.250.57.2)에서 Prometheus에 넘기고,
  다른 메서드·경로·포트는 거부한다(SPEC-0276 TSK-0044).
- 저장소는 공유 `mng-db`·`mng-valkey`를 쓰지 않는다. NuQ는 고정 PostgreSQL 주 판본과 pg_cron(15초 lock reaper)이
  필요하고 큰 `ALTER SYSTEM`을 실행하며, Firecrawl의 Redis 키는 공통 접두사가 없어 ADR-0062의 접두사
  ACL로 격리할 수 없기 때문이다.
- RedisInsight는 `firecrawl_inspect_net`으로 `firecrawl-redis`에만 닿고 읽기 전용 사용자 `fcinspector`로
  연결한다.
- `SEARXNG_ENDPOINT`·`FIRE_ENGINE_BETA_URL`·`TEST_SUITE_SELF_HOSTED`·`BULL_AUTH_KEY`·LLM 키는
  설정하지 않는다. 실제 제어점은 `NUQ_WORKER_COUNT=1`과 Playwright `MAX_CONCURRENT_PAGES=1`이다.

##### Authority

서비스 추가·망·게시·소비자 연결은 [정책](../../02.policies/09.ai-and-search/0113-firecrawl.md)이
소유하며 `@buenhyden`이 승인한다.

#### Procedure

##### Steps

###### 내부 확인
<!-- core-payload-level:4 -->
access gate 전에는 `firecrawl-api` 컨테이너 안에서만 호출한다.

```bash
docker exec firecrawl-api curl -fsS http://127.0.0.1:3002/v0/health/liveness
docker exec firecrawl-api curl -s -H 'content-type: application/json' \
  -d '{"url":"https://example.com","formats":["markdown"]}' http://127.0.0.1:3002/v2/scrape
```

검색은 `POST /v2/search`이며 실패하면 빈 결과가 아니라 종류별 코드를 돌려준다.

| 응답 | 뜻 |
| --- | --- |
| 200 `success` | 결과(정상 0건이면 빈 `web`) |
| 502 `SEARCH_UPSTREAM_BLOCKED` | DuckDuckGo 차단·anti-bot·403 |
| 502 `SEARCH_UPSTREAM_RATE_LIMITED` | DuckDuckGo 429, `Retry-After` 포함 가능 |
| 502 `SEARCH_UPSTREAM_UNAVAILABLE`·`SEARCH_NETWORK` | 그 밖의 응답 오류, 연결 실패 |
| 504 `SEARCH_TIMEOUT` | 서버 검색 기한 10초 초과 |

###### 소비자
<!-- core-payload-level:4 -->
Hermes·OpenClaw·n8n은 `https://firecrawl.hy.home.arpa`에 각자의 Bearer(`secrets/tools/firecrawl/consumers/<id>.token`,
90일 만료)로 연결한다(D-CLIENT·D-N8N). 허용 경로는 v2 search·scrape·map·crawl과 자기 crawl의 상태·취소뿐이다.
crawl 접수에는 `Idempotency-Key`를 붙이며, 409나 `UNKNOWN_OUTCOME`은 다시 보내지 말고 상태 조회로 대사한다.
오류는 `web-access-error/1`이고, 검색의 다음 단계로 넘어가는 것은 `upstream_engine` 실패와 `TRANSIENT_NETWORK`뿐이다.
대상이 거절한 scrape는 200 본문이 아니라 `upstream_target` 오류로 온다: 401 `AUTH_REQUIRED`(그 원천은 허가된 계정이나 공식 API로만 다시 시도), 403 `UPSTREAM_BLOCKED`·챌린지 `CHALLENGE_REQUIRED`(수집 중단, 챌린지 화면을 본문으로 색인하지 않는다), 429 `UPSTREAM_RATE_LIMITED`(`Retry-After` 동안 429를 낸 최종 host는 모든 소비자에게 막힌다), 5xx `UPSTREAM_UNAVAILABLE`. 404는 정상 응답으로 넘어온다. 다른 출처(공식 API·공개 자료)로 바꾸면 그 출처를 따로 기록한다.
Wiki 수집기는 승인 도메인 목록이 정해진 뒤 D-WIKI에서 등록한다.

##### Expected Results

- `HYHOME_COMPOSE_PROFILES=firecrawl bash scripts/validation/validate-docker-compose.sh`
- `python3 -m unittest tests.validation.test_firecrawl_stack`
- 기동 뒤 여섯 서비스가 healthy이고 `docker port`가 비어 있다.

#### Troubleshooting

##### Symptoms

- Playwright가 재시작을 반복하면 실행 명령이 `node dist/api.js`인지 본다. `pnpm start`는 런타임에
  pnpm을 내려받으려다 내부망에서 실패한다.
- 빌드가 `kuchikiki` 판본 충돌로 실패하면 `0000-pin-native-git-dependencies.patch`가 적용됐는지 본다.
- 수집이 모두 실패하면 egress 로그의 거부 사유와 `dns`가 `10.250.201.2`인지 확인한다.

###### Runbook Handoff
<!-- core-payload-level:4 -->
빌드·기동·진단은 [runbook](../../03.runbooks/09.ai-and-search/0113-firecrawl.md)을 따른다.

##### Next Action

증상이 계속되면 runbook의 중단 조건에 따라 에스컬레이션하고, 망이나 게시를 넓혀 해결하지 않는다.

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
