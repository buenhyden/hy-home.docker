---
title: "Crawl4AI Usage Guide"
version: "2.3.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-05"
layer: "operations"
artifact_id: "GDE-0091"
parent_ids:
- "POL-0091"
implementation_services:
  infra/08-ai/crawl4ai/docker-compose.yml:
  - crawl4ai
  - crawl4ai-egress
  - crawl4ai-gate
  - crawl4ai-loopback
created: "2026-09-21"
next_review_at: "2027-05-13"
---

# Crawl4AI Usage Guide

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

`crawl4ai`를 consumer에 연결하려는 운영자와 `@buenhyden`.

##### Outcome

Crawl4AI는 `crawl4ai`로만 선택되는 OPTIONAL 크롤러다. 예정된 소비자는
Open Notebook의 remote-crawler 설정이지만 아직 주석 처리되어 있어 지금은
이를 사용하는 서비스가 없다. 선택하지 않으면 실행 자원을 소비하지 않지만 image/source 관리 비용은 남는다. 다음
검토에도 소비자가 없으면 승인된 제거 절차로 넘긴다.

`crawl4ai`를 consumer에 연결하려는 운영자와 `@buenhyden`이 대상이다. 목표는 SSRF 방어와 인증 경계를 이해한 상태에서 승인된 consumer만 연결하는 것이다.

###### Boundaries
<!-- core-payload-level:4 -->

- [Policy](../../02.policies/09.ai-and-search/0091-crawl4ai.md) (`POL-0091`)
- [Runbook](../../03.runbooks/09.ai-and-search/0091-crawl4ai.md) (`RUN-0091`)
- [Crawl4AI Operations Policy](../../02.policies/09.ai-and-search/0091-crawl4ai.md)

- [Crawl4AI self-hosting](https://docs.crawl4ai.com/core/self-hosting/)
- [Open Notebook guide](../15.labs/0073-open-notebook.md)

#### Prerequisites

##### Environment

###### 현재 구현
<!-- core-payload-level:4 -->

- [Crawl4AI Compose](../../../../infra/08-ai/crawl4ai/docker-compose.yml)는
  2026-10-03 확인한 [공식 보안 릴리스](https://github.com/unclecode/crawl4ai/releases)에 맞춰 이미지를 고정하고 `template-infra-high`를 4 GiB 메모리와 512
  PID 제한으로 확장하며 tmpfs 작업 경로와 함께 읽기 전용으로 실행한다. 릴리스의 URL·redirect·robots·link preview 수정은 HOME egress 차단이나 실제 요청 검증의 증거가 아니다.
- 서버는 `crawl4ai_api_token`이 필요하다. 토큰이 있으면 업스트림은
  protected data/admin API에 Bearer/JWT 인증을 적용한다. Health, root,
  monitor, token route 및 UI/static shell에는 버전별 예외가 있다. `/token`은
  별도 key/email 검증을 수행하므로 공개 토큰 발급으로 해석하지 않는다. 이 예외 때문에
  크롤러 Host를 그대로 route하지 않는다.
- `crawl4ai`는 internal인 `crawl4ai_net`(소비자용)과 `crawl4ai_egress_net`에만 참여한다. 크롤러 자체의 호스트 포트와 Traefik 라우트는 없다. Q07 기계 API는 `crawl4ai-gate`가 맡는다: Traefik router `crawl4ai-api`는 `https://crawl4ai.hy.home.arpa`의 `POST /crawl`만 internal `crawl4ai_ingress_net`으로 gate에 보내고, gate는 소비자별 bearer의 SHA-256 목록(`crawl4ai_allowed_consumers`)으로 인증하며 `urls`와 서버 소유 `profile_id`(`static`, `render`)만 받는다. 응답은 URL별 `outcome`과 [`web-access-error/1`](../../../../infra/09-platform-ops/service-integration/web-access-error.schema.json) 오류를 담는다. Traefik retry가 없는 `gateway-machine-chain`을 쓰며 응답 유실은 `UNKNOWN_OUTCOME`이다. 밖으로 나가는 경로는 [egress gateway](../../../../infra/08-ai/crawl4ai/egress_gateway.py)를 실행하는 `crawl4ai-egress` 하나다.
- 이미지는 Compose가 선언한 index digest로 고정한다. 2026-10-09 기준 공개 advisory 중 현재 고정 버전을 포함하는 것은 없고, proxy 설정 우회인 GHSA-6qhc-x826-342c도 그 이전 릴리스에만 해당한다(SPEC-0220).
- 이전에 추적되던 빈 `.llm.env`와 사용하지 않던 로컬 빌드 블록은
  제거했다. 프로바이더 키는 절대 커밋해서는 안 된다.

##### Authority

`crawl4ai`를 consumer에 연결하는 변경은 [정책](../../02.policies/09.ai-and-search/0091-crawl4ai.md)의 승인 변경이 소유하며 `@buenhyden`이 대상이다. 상세는 Steps의 소비자 승인과 출처 권리에 있다.

#### Procedure

##### Steps

###### SSRF boundary
<!-- core-payload-level:4 -->

다른 프로그램은 자기 bearer로 `crawl4ai-api`(`https://crawl4ai.hy.home.arpa/crawl`)를 호출한다. 기존 Hermes 작업은 D-CLIENT가 전환할 때까지 `crawl4ai-loopback`(`127.0.0.1:11235`)을 쓰고(서버 B로 옮긴 Hermes는 loopback에 닿지 않으므로 `crawl4ai-api`를 쓴다, SPEC-0276 TSK-0036), 컨테이너 작업은 검토된 `crawl4ai_net` 합류 또는 gate로 호출한다. 새 크롤링 작업은 POL-0091의 `dedicated-crawl` 행을 먼저 추가한다. internal 네트워크 컨테이너는 host 포트를 게시할 수 없어 전달기가 그 역할만 맡는다.

크롤러는 호출자 URL을 가져오므로 SSRF 방어가 두 겹이다. 이미지 안의 broker는 전역이 아닌 주소를 거절하고, Chromium을 고정 proxy로 보내며, 호출자의 proxy·`extra_args`·script를 막고, redirect와 robots·link preview 요청을 다시 확인한다. 그다음 컨테이너 밖의 `crawl4ai-egress`가 같은 규칙을 다시 적용한다. 크롤러에는 기본 라우트가 없으므로 broker를 우회한 연결은 갈 곳이 없다. gateway는 DNS 중계에서 AAAA에 빈 응답을 주고, proxy에서 이름을 직접 해석해 확인한 주소로만 연결하므로 DNS 응답이 바뀌어도 목적지가 바뀌지 않는다.

남는 위험은 세 가지다. 같은 `crawl4ai_net`의 consumer는 네트워크 계층에서 크롤러에 노출된다. DNS 질의는 relay를 거쳐 밖으로 나간다. 공인 주소가 router NAT로 LAN에 되돌아오는 host는 주소만으로 알 수 없다. 그래서 consumer는 자기 서비스를 인증하고, 등록된 출처만 수집한다.

###### 소비자 승인과 출처 권리
<!-- core-payload-level:4 -->

consumer 연결은 [정책](../../02.policies/09.ai-and-search/0091-crawl4ai.md)의 승인 변경이 소유한다. 출처 registry, 제한된 job, 원본 출처 보존, 파생 결과 삭제는 소비 워크스페이스가 [수집 adapter](../../../../projects/crawl4ai/README.md)로 구현한다. 후보 프로젝트 세 가지(공공 API 문서 변경 감시, 허용 공지·법령 근거 노트, 라이선스 검증 학습자료)의 비교는 SPEC-0220 계획(삭제됨, Git history)에 기록되었으며, 아직 연결된 것은 없다.

###### 새 보안 후보와 요청 본문 호환성
<!-- core-payload-level:4 -->

2026-10-26 source 후보의 공식 보안 변경은 cache freshness HTTP 요청도 pinning
proxy를 사용하고 Chromium의 기본 certificate-ignore flag를 제거한다. Docker
server의 untrusted 본문은 `CosineStrategy.model_name`, caller regex, JavaScript
`wait_for`를 거부하며 delay 상한을 적용한다. 이 필드의 HTTP 400을 없애려고
인증·TLS·egress 검증을 완화하지 않는다.

현재 ROOT consumer는 연결되지 않았다. 참조 adapter의 `POST /crawl`은
`urls`와 typed `CrawlerRunConfig`의 `cache_mode`·`page_timeout`만 전송하므로
위의 새 거부 필드와 정적 충돌이 없다. 이는 새 이미지의 실제 API 호환 성공이
아니다. 기존 격리 영수증은 이전 이미지에만 적용하며 새 후보의 인증·허용 수집·
cache·TLS·거절·응답 schema와 자원 경계는 별도 격리 실행 전까지 NOT_RUN이다.

##### Expected Results

- `HYHOME_COMPOSE_PROFILES=crawl4ai bash scripts/validation/validate-docker-compose.sh`
- `bash scripts/validation/check-template-security-baseline.sh`
- `python3 -m unittest tests.validation.test_crawl4ai_egress tests.validation.test_crawl4ai_adapter`

#### Troubleshooting

##### Symptoms

- 크롤러가 기동하지 않거나 모든 크롤링이 실패하면 [runbook](../../03.runbooks/09.ai-and-search/0091-crawl4ai.md)의 진단 단계(종료 코드 `64`, `crawl4ai-egress` health, `egress refused` 로그)를 따른다.
- 새 이미지가 요청을 HTTP 400으로 거부하면 위 요청 본문 호환성 절을 확인하고, 인증·TLS·egress 검증을 완화하지 않는다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

토큰, 시작, 소비자 연결 작업은 [runbook](../../03.runbooks/09.ai-and-search/0091-crawl4ai.md)을 사용한다.

##### Next Action

크롤러 기동 실패나 크롤링 실패가 계속되면 [runbook](../../03.runbooks/09.ai-and-search/0091-crawl4ai.md)의 진단 단계(종료 코드 `64`, `crawl4ai-egress` health, `egress refused` 로그)를 따른다. HTTP 400은 요청 본문 호환성 절을 확인하고 인증·TLS·egress 검증은 완화하지 않는다.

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
