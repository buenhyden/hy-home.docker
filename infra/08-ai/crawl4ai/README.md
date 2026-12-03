---
title: "Crawl4AI 웹 크롤러"
version: "2.1.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-03"
created: "2026-09-21"
---

# Crawl4AI 웹 크롤러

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

> 토큰으로 보호되는 웹 크롤러로, Chromium으로 페이지를 렌더링하고 LLM에 바로 사용 가능한 Markdown을 반환합니다.

#### Service

##### Purpose

Crawl4AI는 요청에 따라 임의의 URL을 가져오므로 서버 측 요청 위조(SSRF)에
악용될 수 있습니다. 그래서 `crawl4ai`는 `internal: true` 네트워크에만 참여하고, 밖으로 나가는 유일한 길은 `crawl4ai-egress` gateway입니다. gateway는 DNS를 중계하면서 AAAA 질의에는 빈 응답을 주고, 전역 라우팅되는 IPv4의 80·443 포트만 허용하며, 확인한 주소로만 연결합니다. 이미지 안의 egress broker가 먼저 대상을 확인하고 고정한 뒤 `CRAWL4AI_UPSTREAM_PROXY`로 gateway에 연결합니다. Open Notebook의 원격 크롤러 설정은 주석 처리되어 있어 사용하지 않습니다. Lifecycle: **OPTIONAL**, `crawl4ai`에서만 선택됩니다. 이전 고정 이미지로 격리 리허설을 실행해 허용 목적지 수집과 private·metadata·redirect·subresource·호출자 proxy 거절, 직접 경로 없음을 확인했습니다(SPEC-0220). HOME 시작과 host 방화벽 적용은 하지 않았습니다.

2026-10-26의 새 패치 후보는 cache freshness 요청의 proxy 경유, Chromium TLS
검사와 untrusted 요청 본문 제한을 수정한 공식 보안 릴리스를 소스로 선택합니다.
기존 격리 성공은 이전 이미지 입력의 역사이며 새 후보의 성공이 아닙니다. 새
후보의 실제 TLS·SSRF·cache·응답 schema 검증과 HOME 실행은 NOT_RUN입니다.
현재 consumer는 Hermes 리서치 수집의 대체 경로이며, `crawl4ai-loopback`이 `127.0.0.1:11235`를 `crawl4ai:11235`로만 전달합니다(POL-0091). 참조 adapter는 URL·cache mode·page timeout만 전달합니다. 사용자 결정 Q07에 따라 다른 호스트·프로그램용 기계 API는 `crawl4ai-gate`가 `https://crawl4ai.hy.home.arpa`의 `POST /crawl`만 받아 소비자별 bearer로 인증하고, upstream 토큰은 gate만 가집니다(SPEC-0273 TSK-0006). Hermes가 이 경로로 옮기고 loopback 소비자가 0이 되면 D-CLIENT가 `crawl4ai-loopback`을 정리합니다.
토큰·internal 망·gateway·읽기 전용 root·tmpfs·사용자·자원 제한은 유지합니다.

###### Audience
<!-- core-payload-level:4 -->

- **Operators**: 크롤러를 활성화하고 소비자를 연결할지 결정합니다.

###### Scope
<!-- core-payload-level:4 -->

- **Included**: digest로 고정한 업스트림 이미지, 토큰 처리, internal 네트워크와 egress gateway, 리소스 제한.
- **Excluded**: LLM provider 키(이전에 추적되던 `.llm.env`는 제거됨), 소비자 연결, 출처 registry와 수집 job. 마지막 두 가지는 [수집 adapter](../../../projects/crawl4ai/README.md)를 쓰는 소비 워크스페이스가 소유합니다.

###### Structure
<!-- core-payload-level:4 -->

```text
.
├── docker-compose.yml  # crawl4ai, crawl4ai-egress and their three networks
├── egress_gateway.py   # DNS relay and forward proxy run by crawl4ai-egress
├── crawl4ai_gate.py    # consumer-authenticated POST /crawl gate behind Traefik
├── loopback_forwarder.py # 127.0.0.1:11235 forwarder for host consumers
└── README.md
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| 크롤링 API `crawl4ai:11235` (`crawl4ai_net`) | `crawl4ai` | `crawl4ai_net`에 승인 추가된 소비자(현재 Hermes 리서치 수집 대체 경로) | `crawl4ai_api_token` Bearer 토큰을 요구하며 페이지를 렌더링해 Markdown을 반환한다 | 복구는 RUN-0091을 따른다 |
| Loopback 전달 `127.0.0.1:11235` | `crawl4ai-loopback` | Hermes 리서치 수집 | `127.0.0.1:11235`를 `crawl4ai:11235`로만 전달하며 참조 adapter는 URL·cache mode·page timeout만 보낸다 | Compose 헬스체크가 포트 11235 TCP 연결을 확인한다 |
| 기계 API `https://crawl4ai.hy.home.arpa/crawl` (`crawl4ai-api`) | `crawl4ai-gate` | Hermes·OpenClaw·n8n worker(소비자별 bearer, D-CLIENT·D-N8N이 연결) | `POST /crawl`만, 본문은 `urls`(공개 http(s) 1~5개)와 서버 소유 `profile_id`; 결과는 URL별 `outcome`과 `web-access-error/1` 오류; Traefik retry 없음 | 무토큰·폐기 401, 다른 경로·방법·필드 404/405/400, 소비자 목록 누락 503(닫힌 실패), 응답 유실 504 `UNKNOWN_OUTCOME` |
| Health `GET /health` | `crawl4ai` | Compose healthcheck | 설계상 인증 없이 API 응답 여부만 증명한다 | 브라우저 렌더링은 증명하지 않으며 복구는 RUN-0091을 따른다 |
| Egress gateway `10.250.200.2:3128` 및 DNS 중계 | `crawl4ai-egress` | `crawl4ai`(`dns`와 `CRAWL4AI_UPSTREAM_PROXY`) | 전역 IPv4의 80·443만 허용하고 AAAA에는 빈 응답을 주며 확인한 주소로만 연결한다 | IPv6는 모두 거절하며 Compose 헬스체크가 `10.250.200.2:3128` TCP 연결을 확인한다 |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

| Field | Value |
| --- | --- |
| Profile | `crawl4ai`만 해당; `ai`, `notebook`, HOME에서는 선택되지 않음 |
| Network / port | `crawl4ai`는 `crawl4ai_net`(소비자용)과 `crawl4ai_egress_net`(`10.250.200.0/29`)에만 참여하며 둘 다 internal; 내부 `11235`를 `expose`로 노출; 크롤러 자체의 호스트 포트·Traefik 라우트 없음. `crawl4ai-gate`는 `crawl4ai_net`과 internal `crawl4ai_ingress_net`(`10.250.54.0/24`, Traefik 전용)에 참여하고 `8080`만 expose. `crawl4ai-egress`(`10.250.200.2`)만 일반 bridge `crawl4ai_outbound_net`에 참여 |
| Egress | 크롤러의 `dns`와 `CRAWL4AI_UPSTREAM_PROXY`가 gateway를 가리킴; gateway는 전역 IPv4의 80·443만 허용하고 IPv6는 모두 거절하며 host와 주소만 기록 |
| Authentication | 시크릿 `crawl4ai_api_token`(AI-006)이 `CRAWL4AI_API_TOKEN`으로 내보내짐; protected data/admin API의 Bearer/JWT 인증과 health·root·monitor·token·UI/static 예외를 구분함; 정확한 버전별 범위와 `/token` 제한은 GDE/POL-0091 참조 |
| Hardening | `template-infra-high`, `cap_drop: ALL`, `no-new-privileges`, tmpfs 작업 경로를 사용하는 읽기 전용 루트, `mem_limit: 4g`, 측정 기반 reservation 0.10 CPU·128 MiB(POL-0107), `pids_limit: 512`, 전용 `shm_size`. gateway는 `template-infra-readonly-low`, `65534:65534`, capability 대신 `net.ipv4.ip_unprivileged_port_start=53` |
| Persistence | 없음; 출력과 캐시는 tmpfs |
| Health | `GET /health` (설계상 인증 없음); API 응답 여부만 증명하며 브라우저 렌더링을 증명하지는 않음 |

###### Security Boundary
<!-- core-payload-level:4 -->

`crawl4ai`는 internal 네트워크에만 참여해 호스트 포트·Traefik 라우트가 없고, 외부로 나가는 길은 전역 IPv4의 80·443만 허용하는 `crawl4ai-egress` gateway 하나뿐입니다. API는 Docker Secret `crawl4ai_api_token`의 Bearer 토큰을 요구하며 값은 저장소에 두지 않습니다. 이 서비스에는 `crawl4ai-loopback`이 `127.0.0.1:11235`만 전달합니다.

#### Usage

##### Prerequisites

| Component | Source | Purpose |
| --- | --- | --- |
| `crawl4ai` | [Compose](docker-compose.yml)에 선언된 업스트림 이미지 | 헤드리스 Chromium을 사용한 크롤링 API |
| `crawl4ai-egress` | [Compose](docker-compose.yml)에 선언된 Python alpine 이미지와 [egress_gateway.py](egress_gateway.py) | 크롤러의 유일한 외부 경로: DNS 중계와 forward proxy |

런타임 고정 값은 Compose 선언이 소유하고
[파생된 Compose 이미지 프로젝션](../../tech-stack.versions.json)으로 드리프트를 검증합니다.

2026-10-04 확인한 [선정 버전의 공식 LICENSE](https://github.com/unclecode/crawl4ai/blob/133e1d92e37885dfccc03ea2e3687d06c98b7ceb/LICENSE)는
Apache 2.0 본문과 별도의 공개 사용·배포 출처 표시 조건을 포함합니다. 무료 자체 호스팅과
라이선스 의무를 구분하고 외부 공개 시 해당 조건을 검토합니다.

##### Selected Start

1. 등록된 시크릿 워크플로우를 통해 `secrets/tools/crawl4ai/crawl4ai_api_token.txt`를 생성합니다.
2. 승인된 대상으로만 시작합니다: `docker compose --profile crawl4ai up -d crawl4ai` (gateway가 healthy가 된 뒤 크롤러가 시작됩니다).
3. 소비자는 Crawl4AI 정책(`docs/05.operations/02.policies/09.ai-and-search/0091-crawl4ai.md`)의 승인 변경으로만 `crawl4ai_net`에 추가합니다. 크롤러를 다른 저장소 네트워크에 추가하지 않습니다.

#### Checks

##### Readiness

- `HYHOME_COMPOSE_PROFILES=crawl4ai bash scripts/validation/validate-docker-compose.sh`
- `bash scripts/validation/check-template-security-baseline.sh`
- `python3 -m unittest tests.validation.test_crawl4ai_egress` (격리 리허설은 `HYHOME_CRAWL4AI_REHEARSAL=1`)

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- **Guide**: Crawl4AI usage guide (`docs/05.operations/01.guides/09.ai-and-search/0091-crawl4ai.md`)
- **Policy**: Crawl4AI operations policy (`docs/05.operations/02.policies/09.ai-and-search/0091-crawl4ai.md`)
- **Runbook**: Crawl4AI recovery runbook (`docs/05.operations/03.runbooks/09.ai-and-search/0091-crawl4ai.md`)
- [Documentation index](../../../docs/README.md)

###### Observability and Recovery
<!-- core-payload-level:4 -->

Compose 헬스체크가 `crawl4ai`(`GET /health`), loopback 전달 서비스(포트 11235 TCP 연결)와 `crawl4ai-egress`(`10.250.200.2:3128` TCP 연결)에 선언되어 있습니다. `/health`는 API 응답만 증명하고 브라우저 렌더링은 증명하지 않으며, 복구는 `docs/05.operations/03.runbooks/09.ai-and-search/0091-crawl4ai.md`(RUN-0091)를 따릅니다.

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
