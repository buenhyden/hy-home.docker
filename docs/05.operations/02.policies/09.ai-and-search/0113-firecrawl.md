---
title: "Firecrawl Operations Policy"
version: "1.2.0"
type: "operation/policy"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-05"
layer: "operations"
artifact_id: "POL-0113"
parent_ids:
- "REQ-0009"
created: "2026-12-04"
next_review_at: "2027-06-01"
---

# Firecrawl Operations Policy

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

Firecrawl은 임의 공개 URL을 가져오는 SSRF 가능 서비스다. 고정 판본과 검토된 패치로 빌드하고,
전용 저장소와 전용 egress만으로 격리해 운영한다.

###### Authority
<!-- core-payload-level:4 -->
- [Firecrawl Usage Guide](../../01.guides/09.ai-and-search/0113-firecrawl.md)
- ['Service Interface Network Policy'](../02.gateway-and-networking/0111-service-interface-network.md)
- [Firecrawl Compose source](../../../../infra/08-ai/firecrawl/docker-compose.yml)

##### Applies To

이미지 빌드·판본, profile 선택, 망 배치, 저장소, 비밀, 소비자 연결, 제거.

###### Exclusions
<!-- core-payload-level:4 -->
access gate와 Traefik 경로(TSK-0034 2단계), 서버 소유 profile과 차단 분류(3단계)는 이후 개정에서 다룬다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0113-R1 | 항상 | 필수: 자체 `firecrawl` profile로 선택한다 | `tests.validation.test_firecrawl_stack` | none |
| POL-0113-R2 | 이미지 | 필수: API·Playwright·NuQ PostgreSQL은 Dockerfile의 `FIRECRAWL_COMMIT`이 고정한 소스와 `patches/`로 빌드하고 기반 이미지는 digest로 고정한다. floating tag나 `latest` 이미지를 쓰지 않는다 | `tests.validation.test_firecrawl_stack` | none |
| POL-0113-R3 | host 포트 게시 | 금지: 모든 Firecrawl 서비스의 host 포트 게시 | `tests.validation.test_firecrawl_stack` | none |
| POL-0113-R4 | 망 | 필수: API·Playwright·저장소는 internal 망에만 두고, 공개 웹으로는 `firecrawl-egress`만 나간다. API·Playwright의 DNS는 egress(`10.250.201.2`)다 | `tests.validation.test_firecrawl_stack` | none |
| POL-0113-R5 | 저장소 | 필수: 전용 `firecrawl-nuq-postgres`·`firecrawl-redis`·`firecrawl-rabbitmq`를 쓴다. 공유 `mng-db`·`mng-valkey`를 쓰지 않는다 | `tests.validation.test_firecrawl_stack` | none |
| POL-0113-R6 | 검색 | 필수: 내장 DuckDuckGo만 쓴다. `SEARXNG_ENDPOINT`·`FIRE_ENGINE_BETA_URL`·`TEST_SUITE_SELF_HOSTED`는 설정하지 않는다 | `tests.validation.test_firecrawl_stack` | none |
| POL-0113-R7 | 동시성 | 필수: `NUQ_WORKER_COUNT=1`, Playwright `MAX_CONCURRENT_PAGES=1`, `SCRAPE_MAX_ATTEMPTS=2` | `tests.validation.test_firecrawl_stack` | none |
| POL-0113-R8 | 비밀 | 필수: 저장소 비밀번호는 Docker secret 파일에서만 읽어 환경에 넣고 argv·로그·추적 파일에 남기지 않는다 | `tests.validation.test_firecrawl_stack` | none |
| POL-0113-R9 | 로그 | 금지: 검색어·URL 경로와 query·헤더·쿠키·자격을 로그에 남기는 것 | 수동 | none |
| POL-0113-R10 | 빌드 | 필수: HOME에서 빌드할 때는 BuildKit 상태를 SSD에 둔 임시 빌더를 쓰고 I/O 압력을 감시한다(RUN-0113). Docker 데이터 디스크(HDD)에서 직접 빌드하지 않는다 | 수동 | none |
| POL-0113-R11 | 소비자 | 금지: `firecrawl-gate` 없이 Firecrawl API를 소비자에게 여는 것 | `tests.validation.test_firecrawl_stack` | none |
| POL-0113-R12 | gate 인증 | 필수: 소비자마다 만료가 있는 고유 Bearer를 쓰고, gate는 SHA-256 목록·상태·만료·허용 작업으로만 확인한다. 무토큰·오류·폐기·만료는 401, 목록을 읽지 못하면 503이다 | `tests.validation.test_firecrawl_gate` | none |
| POL-0113-R13 | gate 경로 | 필수: `POST /v2/search`·`/v2/scrape`·`/v2/map`·`/v2/crawl`과 자기 job의 `GET`·`DELETE /v2/crawl/{id}`만 허용한다. 그 밖의 경로는 404, 방법은 405, 다른 소비자의 job은 403이다 | `tests.validation.test_firecrawl_gate` | none |
| POL-0113-R14 | gate 본문 | 필수: 허용 필드만 다시 만들고 대상 TLS 검증을 켜며 `proxy`는 basic, 캐시는 끈다. header·cookie·actions·webhook·stealth·`skipTlsVerification: true`·사설 URL·상한 초과는 400이다 | `tests.validation.test_firecrawl_gate` | none |
| POL-0113-R15 | gate 원장 | 필수: crawl 접수는 `Idempotency-Key`와 요청 digest를 전용 `firecrawl_gate` schema에 남긴다. 같은 키·같은 본문은 대사하고, 다른 본문은 409, 응답 유실은 `UNKNOWN_OUTCOME`으로 보존한다. 원장 장애는 503이다 | `tests.validation.test_firecrawl_gate` | none |
| POL-0113-R16 | gate 경로 체인 | 필수: Traefik `firecrawl-api`는 retry 없는 `gateway-machine-chain@file`과 32 KiB 본문 상한만 쓰고 gate 전용 `firecrawl_api_ingress_net`으로 간다 | `tests.validation.test_firecrawl_gate`, `test_compose_baseline_gates` | none |
| POL-0113-R17 | 대상 오류 | 필수: 대상이 거절한 scrape(대상 401·403·429·5xx, 짧은 응답이나 403·429·503의 챌린지 표식)는 API가 200 성공으로 돌려줘도 본문을 넘기지 않고 `upstream_target` 오류로 답한다(401 `AUTH_REQUIRED`, 403 `UPSTREAM_BLOCKED`, 챌린지 `CHALLENGE_REQUIRED`와 `challenge_type`, 5xx `UPSTREAM_UNAVAILABLE`). 대상 429는 `UPSTREAM_RATE_LIMITED`와 60초 `Retry-After`를 주고, 그동안 429를 낸 최종 host(redirect 뒤 `metadata.url`, 하나로 정해질 때만)로 가는 scrape·map·crawl은 모든 소비자에게 API를 부르지 않고 429로 답한다. Firecrawl 오류 코드는 `SCRAPE_TIMEOUT` 504 `TRANSIENT_NETWORK`, 대상 코드 502 `upstream_target`, `unsafe_domain_blocked` 403 `POLICY_DENIED`로 구분한다. 다시 보내지 않는다 | `tests.validation.test_firecrawl_gate` | none |

- 판본과 이미지는 [Compose](../../../../infra/08-ai/firecrawl/docker-compose.yml), [api.Dockerfile](../../../../infra/08-ai/firecrawl/api.Dockerfile), [playwright.Dockerfile](../../../../infra/08-ai/firecrawl/playwright.Dockerfile), [nuq-postgres.Dockerfile](../../../../infra/08-ai/firecrawl/nuq-postgres.Dockerfile)가 소유한다.
- 공유 저장소를 쓰지 않는 이유: NuQ는 고정 PostgreSQL 주 판본과 pg_cron, 큰 `ALTER SYSTEM`이 필요하고, Firecrawl의
  Redis 키에는 공통 접두사가 없어 공유 valkey의 접두사 ACL로 격리할 수 없다.
- 소비자는 Hermes·OpenClaw·n8n(사용자 결정, 2026-12-04)이며 각자의 `firecrawl-gate` Bearer로 연결한다(D-CLIENT·D-N8N 인계).

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->
없음: 이 정책은 예외를 두지 않는다.

###### Approval and Review
<!-- core-payload-level:4 -->
없음: 승인할 예외가 없다.

#### Enforcement

##### Mechanisms

`tests.validation.test_firecrawl_stack`이 profile·이미지 고정·게시 없음·망·DNS·전용 저장소·검색 설정·
동시성·비밀 전달을 정적으로 확인한다. 런타임 확인은 [runbook](../../03.runbooks/09.ai-and-search/0113-firecrawl.md)을 따른다.

##### Limits

- 로그 가림(R9)과 빌드 장소(R10)는 패치 검토와 runbook 절차에 의존한다.
- 정적 검사는 실제 egress 거부나 수집 성공을 증명하지 않는다.

#### Ownership

##### Owner

책임 소유자는 **@buenhyden**이다.

##### Review Triggers

- [Guide](../../01.guides/09.ai-and-search/0113-firecrawl.md) (`GDE-0113`)
- [Runbook](../../03.runbooks/09.ai-and-search/0113-firecrawl.md) (`RUN-0113`)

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
