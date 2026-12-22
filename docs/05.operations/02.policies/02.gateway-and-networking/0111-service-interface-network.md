---
title: 'Service Interface Network Policy'
version: "0.8.1"
type: operation/policy
status: draft
owner: '@buenhyden'
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: operations
artifact_id: POL-0111
parent_ids:
- REQ-0014
created: '2026-11-29'
next_review_at: '2027-05-27'
---

# Service Interface Network Policy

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

#### Purpose and Scope

##### Objective

이 정책은 root Compose의 모든 서비스와 Traefik 경로를 interface 단위로 분류하고, 서버 B가 쓸 수 있는 기능, 직접 접근 예외, 최소 연결, 후속 담당을 한곳에서 정한다. 분류 결정의 기계 정본은 [interface 정책 원장](../../../../infra/09-platform-ops/service-integration/interface-policy.json)이고, 이 문서는 그 규칙과 어휘를 소유한다. 서버 이름은 소유자 정규 명칭을 따른다: 서버 A는 HyHomeLinux Linux .13, 서버 B는 HyHome Windows .22이다(소유자 결정 2026-12-22, 원장 schema 4). 2026-12-11의 결정 D11(A=Windows .22)을 대체하며, D11을 따른 Task 이력은 원문대로 둔다. `CL-HERMES-B` 같은 client ID, principal, secret 참조, endpoint는 바뀌지 않는다.

- 함께 지키는 규칙: 흐름별 network와 SSO 전용 backend ingress는 [POL-0077](0077-ip-address-management.md)의 membership·주소, [POL-0013](0013-traefik.md)의 Traefik 운영.
- 기준 관찰: 2026-11-29, `main` `e369b945f`. 실행 기록은 퇴역한 Spec Task가 소유했다. 2026-12-05 `main` `dcdd1ef6e`에서 다시 대조했다.

##### Applies To

- 대상: root include closure의 모든 서비스·router·host publication. 현재 수는 `check-interface-policy.py` 출력이 정본이다(2026-12-11: 서비스 89개, Docker label router 34개, file provider router 9개, host publication 18개, interface 150행; 2026-12-07에는 91·36·7·18·152였다). 2026-12-05 OpenSearch 퇴역과 Open Notebook·SurrealDB의 LAB 이동을 반영했고, 2026-12-07 기준으로 내부 전용 `firecrawl-metrics-proxy`(#1522·#1531), `dev-pg-windows-reader-provision`, `mng-pg-windows-reader-provision`(D-WDB)이 늘고 `crawl4ai-loopback` 서비스와 `127.0.0.1:11235`, Alloy `127.0.0.1:4320`, SearXNG `127.0.0.1:8890` 게시가 빠졌다(HERMES-MOVE-H01 종료). 서버 A(Linux, `enp4s0` `192.168.0.13/24`·`192.168.0.14/24`)와 서버 B(Windows `192.168.0.22`)의 LAN 사용이다.
- 제외: 독립 LAB, `extends` 전용 템플릿, 예제와 합성 fixture는 원장 `scopes`에서 `excluded-docs-only`로만 기록한다. 인터넷 공개, WAN 인바운드, 포트 포워딩, 공용 DNS는 이 정책의 범위가 아니다.
- `hy-home.k8s`가 소유한 A의 `*:6443`, `*:10250`, UDP `8472`와 호스트 SSH는 원장 `outside_owner`에 소유자와 함께 적는다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0111-R1 | 서비스·router·host publication·file router가 있을 때 | Required: 원장에 정확히 한 interface 행을 두고 현재·목표 분류를 기록한다 | `check-interface-policy.py` | 절차는 RUN-0111이 소유하고 실행 증거는 그 적용을 맡은 현재 Task가 기록한다 |
| POL-0111-R2 | 분류를 정할 때 | Required: 아래 여섯 분류 중 하나를 쓴다 | `check-interface-policy.py` | none |
| POL-0111-R3 | Traefik router일 때 | Required: 인증 방식과 서버 B가 쓸 수 있는 기능을 구체적으로 적는다 | `check-interface-policy.py` | none |
| POL-0111-R4 | 서버 B 접근을 정할 때 | Forbidden: A 전용 attestation 같은 경로별 source·method·path·scope를 B에게 넓히는 것. Hermes webhook은 B의 source와 HeaderAuth로만 받는다. Linux .13의 임시 허용은 HERMES-MOVE-H01로 2026-12-07에 제거됐다(#1506) | manual | 절차는 RUN-0111이 소유하고 실행 증거는 그 적용을 맡은 현재 Task가 기록한다 |
| POL-0111-R5 | host publication일 때 | Required: `restricted-direct`로 두고 이유·범위·수명·대체 경로를 적는다 | `check-interface-policy.py` | none |
| POL-0111-R6 | 실제 소비자와 프로토콜 근거가 없을 때 | Forbidden: 새 router나 host publication을 추가하는 것 | manual | none |
| POL-0111-R7 | SSO에만 의존하는 backend일 때 | Required: Traefik만 함께 붙는 전용 internal ingress network(`<service>_ingress_net`)를 쓰고 `traefik.docker.network`로 그 network를 지정하며, 공통 `edge_net`으로 합치지 않는다 | manual | none |
| POL-0111-R8 | 통신 흐름을 기록할 때 | Required: source→destination→protocol→purpose와 관련 interface ID를 원장 `flows`에 둔다 | `check-interface-policy.py` | none |
| POL-0111-R9 | 결손이 다른 업무에 속할 때 | Required: 원장이 허용한 담당(NET-W02·NET-W03·NET-W04·D-CLIENT·D-N8N·D-OBS·D-WDB) 중 하나의 단일 handoff ID로 넘기고, 끝난 handoff를 `b_access`에서 "until"로 기다리지 않는다 | `check-interface-policy.py` | 절차는 RUN-0111이 소유하고 실행 증거는 그 적용을 맡은 현재 Task가 기록한다 |
| POL-0111-R10 | 판정할 때 | Forbidden: `external: true`를 인터넷 공개로, `expose`를 방화벽으로 해석하는 것 | manual | none |
| POL-0111-R11 | 서버 B가 이름을 풀 때 | Required: 서버 A의 LAN DNS는 `hy.home.arpa`에 A 주소만 답하고 재귀·AAAA·다른 이름 응답을 하지 않는다 | `test_lan_access` | 절차는 RUN-0111이 소유하고 실행 증거는 그 적용을 맡은 현재 Task가 기록한다 |
| POL-0111-R12 | LAN `restricted-direct` 포트일 때 | Required: LAN 인터페이스로 들어오는 새 연결을 `HYHOME-LAN-GUARD`로 막고 서버 A 안의 소비자는 그대로 둔다 | `test_lan_access` | 절차는 RUN-0111이 소유하고 실행 증거는 그 적용을 맡은 현재 Task가 기록한다 |
| POL-0111-R13 | 클라이언트가 보낸 `X-Forwarded-*`가 있을 때 | Forbidden: 그 값을 source allowlist나 사용자 판단에 쓰는 것; allowlist는 TCP peer(depth 0)를 쓴다 | manual | 절차는 RUN-0111이 소유하고 실행 증거는 그 적용을 맡은 현재 Task가 기록한다 |
| POL-0111-R14 | Docker 밖 프로그램을 연결할 때 | Required: 등록된 `<서비스>.hy.home.arpa`나 원장에 적힌 loopback·LAN 주소를 쓰고 컨테이너 이름·동적 IP·다른 호스트의 localhost를 쓰지 않는다 | manual | 절차는 RUN-0111이 소유하고 실행 증거는 그 적용을 맡은 현재 Task가 기록한다 |
| POL-0111-R15 | 클라이언트 TLS를 맞출 때 | Forbidden: `NODE_TLS_REJECT_UNAUTHORIZED=0`, `verify=False`, `curl -k`처럼 검증을 끄는 것; 공개 root CA만 배포하고 개인키는 옮기지 않는다 | manual | 절차는 RUN-0111이 소유하고 실행 증거는 그 적용을 맡은 현재 Task가 기록한다 |
| POL-0111-R16 | 소비자를 기록할 때 | Required: 원장 `clients`에 프로그램·실행 환경·사용 interface·상태(VERIFIED, UNSUPPORTED, IMPLEMENTED_UNVERIFIED, NOT_RUN, BLOCKED)·증거를 둔다 | `check-interface-policy.py` | 절차는 RUN-0111이 소유하고 실행 증거는 그 적용을 맡은 현재 Task가 기록한다 |
| POL-0111-R17 | SSO 전용 backend가 자기 outbound 호출에 `edge_net`이 필요할 때 | Required: listener를 ingress network 주소에만 bind할 수 있을 때만 `edge_net`을 유지하고, 그 밖의 outbound는 그 흐름의 peer만 붙는 별도 network로 낸다 | manual | none |
| POL-0111-R18 | 자체 login·native OIDC·API credential이 있는 routed backend일 때 | Required: `edge_net`에 둔다 | manual | none |
| POL-0111-R19 | 접근 경계를 판정할 때 | Forbidden: Compose profile이나 read-only Docker socket mount를 보안 경계로 간주하는 것; 경계는 peer별 network membership과 router 인증이다 | manual | none |

###### 분류 어휘
<!-- core-payload-level:4 -->

| 분류 | 뜻 |
| --- | --- |
| `internal-only` | Compose network 안의 peer만 쓴다. host publication과 router가 없다 |
| `lan-traefik-http` | `websecure` HTTPS router로 LAN에서 쓴다. 인증은 router 행에 적는다 |
| `lan-traefik-tcp-udp` | Traefik TCP·UDP router로 LAN에서 쓴다. 현재 해당 행은 없다 |
| `restricted-direct` | host 포트로 직접 받는다. 예외 이유·범위·수명·대체 경로가 필수다 |
| `inactive-optional` | router가 있지만 서비스가 관찰 시점 HOME에서 돌지 않는 선택 프로필이다. 목표 분류를 함께 적는다 |
| `excluded-docs-only` | LAB·템플릿·예제처럼 HOME interface가 아니며 문서로만 추적한다 |

###### 서버 B 접근
<!-- core-payload-level:4 -->

서버 B의 "사용 가능"은 각 router 행의 `b_access`에 적은 기능만을 뜻한다. SSO 경로는 브라우저 로그인 뒤 UI를, 자체 인증 경로는 그 서비스의 로그인이나 자격 증명으로 쓰는 기능을 쓴다. blog-export 조회·ACK, OpenClaw OTLP, qdrant vault-notes API는 B 전용 source allowlist를 유지하고, attestation은 A 전용으로 남고, Hermes webhook과 `hermes-otlp`는 B의 Hermes만 쓴다. `ADMIN_UI_ALLOWED_CIDRS`를 쓰는 dozzle·redisinsight는 실제 값이 B를 포함하는지는 NET-W02-H01의 확인 항목이며, 완료 상태에 그 결과는 적혀 있지 않으므로 값이 바뀌면 다시 확인한다.

###### 최소 연결과 egress
<!-- core-payload-level:4 -->

필요한 흐름은 원장 `flows`의 FL-01부터 FL-12(FL-09 없음)와 B의 Hermes 흐름 FL-23이다. 외부로 나가는 흐름은 서버 B Ollama(FL-07)와 선언된 egress network(FL-10)뿐이다. 관찰 시점에 내부 network와 non-internal data network(`obs_net`, `mng_data_net`, `object_net` 등)에 함께 가입한 서비스가 25개다. Docker 문서상 non-internal network로 외부 통신이 가능하므로, data network를 `internal`로 바꾸지 않기로 NET-W02-H04가 2026-11-30에 정했다.

##### Exceptions

| 예외 | 담당 | 위험 | 종료 조건 |
| --- | --- | --- | --- |
| Loki 3100, Tempo 3200, Alloy 4317·4318·4322, mng-valkey 26379의 A LAN 주소 publication | @buenhyden | `HYHOME-LAN-GUARD`가 LAN으로 들어오는 새 연결을 막아 A 자신과 k3d만 닿는다. B 거부는 여섯 포트 모두에서 관찰했다(NET-W02-H02, NET-W04-H02; 4322는 D-WLAN-H02) | `hy-home.k8s`가 host 주소 방식(그쪽 ADR-0046)을 그만둘 때 |
| loopback host publication 10개(2026-12-11: dev-pg, mng-pg, kafka-1 2개, mailpit 2개, pact-broker, pyroscope, registry, wiremock; searxng 게시는 HERMES-MOVE-H01로 제거) | @buenhyden | 같은 호스트 프로세스만 닿는다 | 해당 호스트 소비자가 없어질 때. dev-pg·mng-pg의 Windows .22 접속(사용자 결정 Q13-DB-SCOPE)은 수용된 SSH 터널로 이 loopback 게시에 붙는다(D-WLAN-H01 종료). SSH를 쓸 수 없는 이름 있는 프로그램이 확인될 때만 LAN TLS 경로를 따로 설계한다 |

#### Enforcement

##### Mechanisms

- `python3 scripts/validation/check-interface-policy.py`: 원장과 tracked source를 조인해 미분류·고아·중복·분류 어휘·router 인증과 B 기능·직접 접근 예외·flow와 handoff 참조를 검사한다. `--report`는 결합 정책표를 출력한다. dotenv, 변수 치환, Docker를 쓰지 않는다.
- `python3 -m unittest tests.validation.test_interface_policy`: 위 규칙의 거부 사례와 저장소 원장의 정합을 검사한다.
- `python3 -m unittest tests.validation.test_lan_access`: R11의 DNS 설정과 R12의 guard 규칙이 원장의 LAN 포트와 맞는지 검사한다. 서버 적용은 RUN-0111이 하고 그 결과는 퇴역한 Spec Task가 기록했다.

##### Limits

- R4, R6, R7, R10, R17~R19는 검토에 의존한다.
- 실제 listener, 방화벽, DNS, CA, 인증 성공과 B의 실제 사용은 정적 검사가 증명하지 않는다. NET-W04-H01(2026-11-30 완료) 뒤에도 router 행에 남은 `NOT_RUN`은 그 행의 담당 확인이 해소한다.
- 각 내부 행은 서비스 단위다. 포트별 listener 분리는 [포트 계약](../../../../infra/09-platform-ops/service-integration/README.md)의 listener 관측이 생길 때 나눈다.

#### Ownership

##### Owner

책임 소유자는 @buenhyden이다. 원장 행과 이 정책의 변경은 NET-W01이 쓰고, 서버·Traefik·DNS·방화벽 변경은 NET-W02, 호스트 클라이언트는 NET-W03, 통합 수용은 NET-W04가 원장 handoff ID로 받는다.

##### Review Triggers

- 서비스·router·host publication·file router를 추가하거나 지울 때 같은 변경에서 원장을 갱신한다.
- `hy-home.k8s`의 외부 서비스 방식이나 서버 B 소비자가 바뀔 때.
- 관련 문서: [Operations index](../../README.md), [포트 계약](../../../../infra/09-platform-ops/service-integration/README.md), [POL-0077](0077-ip-address-management.md), [POL-0013](0013-traefik.md).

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
