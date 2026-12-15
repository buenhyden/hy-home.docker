---
title: "서비스 연결 포트 계약"
version: "1.5.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-15"
created: "2026-10-11"
---

# 서비스 연결·포트 계약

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

포트 선언을 listener, 내부 DNS, 호스트 publication, Traefik backend로 나눠
검토하는 비밀값 없는 출력 계약입니다. 서비스 등록은 Compose 선언과 Stage 05 Guide의
`implementation_services` binding이 소유하며 `check-operations-catalog`가 검사합니다.

###### Audience
<!-- core-payload-level:4 -->

서비스 소비자, ingress와 네트워크 연결을 검토하는 담당자입니다.

###### Scope
<!-- core-payload-level:4 -->

공개 root include closure 및 명시적으로 선택한 합성 root+override만 다룹니다.
선언됨·실행 중·정상·실사용·복구됨은 별개입니다. `ports`·`expose`를 실제
listener나 인증·회복 증거로 바꾸지 않습니다. 실제 listener 관측은 이 초기
schema에서 모두 unknown이며, 차후 정확한 대상과 별도 관측 계약이 필요합니다.

###### Structure
<!-- core-payload-level:4 -->

- [port-contract.schema.json](port-contract.schema.json): 알 수 없는 필드를 거부하는 1.0.0 출력 형식.
- [port_inventory.py](../../../scripts/lib/ops/port_inventory.py): 순수 선언 projector와 bounded 공개 source 및 합성 렌더 경계.
- [port-inventory.py](../../../scripts/operations/port-inventory.py): 값이 제거된 JSON만 출력하는 CLI.
- [합성 fixture](../../../tests/fixtures/port-contract/README.md): handwritten 허용/거부 예와 DEV/MNG 입력.
- [interface-policy.json](interface-policy.json): 서비스·router·host publication·file router별 네트워크 분류, 소비자, 인증, 서버 A 사용 기능, 직접 접근 예외, 최소 연결과 NET-W02·03·04 handoff를 담는 결정 원장. schema 2부터 `bindings`가 외부 제품이 실제로 호출하는 `service_id.operation`마다 업무 소유자·호출자, Docker/k8s/host/external 배치, 호출 환경별 endpoint profile(`windows-a-lan`, `linux-b-host`, `docker-internal`, `k8s-cluster`), 프로토콜, 인증(방식·비밀 파일 경로·관리자·범위·폐기), 데이터 분류·반출·보존, 실행(기한·호출 상한·멱등성·재시도·UNKNOWN), 운영(health·소유자·revision)을 담습니다. 확인하지 못한 값은 `UNVERIFIED`로 둡니다. 비밀은 경로로만 적고 값은 적지 않습니다. 규칙과 어휘는 `POL-0111` Service Interface Network Policy가 소유하며 [문서 진입점](../../../docs/README.md)에서 찾습니다. 서버 이름은 소유자 정규 명칭을 따른다: 서버 A는 HyHome Windows .22, 서버 B는 HyHomeLinux Linux .13이다(소유자 결정 D11, 2026-12-11 원장 schema 3). 그 전 문서와 Task 이력은 반대 표기(A=Linux .13)이며 원문대로 둔다. `CL-HERMES-B` 같은 client ID, principal, secret 참조, endpoint는 바뀌지 않는다.
- [search-provider-policy.json](search-provider-policy.json): 공개 웹 검색 공급자 순서(SearXNG → 자체 Firecrawl → cloud Firecrawl → Tavily → Exa → Parallel), 단계 전환·중단 조건, 정규 무료량 90% 상한과 Firecrawl cloud 배분, 50초 시간 예산, `Retry-After`·원장 계약(SPEC-0276 TSK-0047). helper(D-AGENT)와 n8n(D-N8N)이 이 한 파일을 소비하며, 계정 실잔액 확인 전 외부 단계는 `NOT_READY`입니다.
- [check-interface-policy.py](../../../scripts/validation/check-interface-policy.py): 원장과 tracked source를 조인하는 검증기.
- [b-acceptance.ps1](b-acceptance.ps1): 서버 A(Windows .22)에서 실행하는 네트워크 수용 시험. routed FQDN·거부 경로·DNS·직접 포트를 실제 자격 없이 확인한다. 파일 이름은 Windows 쪽 사용자가 바꿀 때까지 이전 표기를 유지한다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| 포트 계약 JSON 출력(`port-contract.schema.json`) | CLI `scripts/operations/port-inventory.py` | 서비스 소비자, ingress·네트워크 연결 검토 담당자 | listener·내부 DNS·호스트 publication·Traefik backend를 분리한 값 없는 JSON이며 알 수 없는 필드를 거부한다 | `protocol`·`mode`·`scheme`의 미해결 표현식은 거부하고 DNS 조합 4,096개, endpoint 합 16,384개 한도를 생성 전에 적용한다 |
| interface 정책 원장(`interface-policy.json`) | NET-W01 작성자 | `check-interface-policy.py`, NET-W02·03·04 작업자 | 모든 root 서비스·router·host publication·file router에 행이 정확히 하나 있고 분류·인증·서버 A 기능·예외·handoff가 채워진다 | 미분류·고아·중복 행, 빠진 예외 필드, 알 수 없는 interface를 가리키거나 계약 항목이 빠진 binding, 경로가 아닌 `secret_ref`가 있으면 검증기가 0이 아닌 코드로 끝나고 위반을 stderr에 출력한다 |
| 검색 공급자 정책(`search-provider-policy.json`) | D-CLIENT(TSK-0047) | `scripts/lib/ops/agent_service_call.py`, n8n search-tools, Windows Hermes·OpenClaw | 공급자 순서·전환 조건·무료 상한·배분·시간 예산; `tests/lib/ops/test_agent_service_call.py`의 `SearchProviderPolicy`가 불변식을 검사 | 불변식 위반은 시험 실패; 소비자가 정책보다 넓은 전환 조건을 쓰면 helper 시험이 실패 |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

listener는 관측이 없으므로 unknown입니다. 내부 DNS는 network의 논리 key와
실제 선언 이름을 분리하고 서비스 이름·alias 위치·포트/프로토콜을 보존합니다.
프로젝트 접두사가 필요한 실제 network 이름과 미해결 표현식은 null/unknown으로
표시합니다. alias 표현식 원문 대신 `alias_index`를 보존합니다.

호스트 publication은 IP, target/published 범위, TCP/UDP, mode를 분리합니다.
단축형의 동등 길이 범위는 paired-range, 장형의 가용 published 범위는 pool이며
자동 호스트 포트는 automatic입니다. publication이 없는 경우는 unpublished입니다.
`host_ip_state`는 IP 선언 누락(absent), 변수 미해결(unknown), 선언된 IP(declared)를
구분합니다. 장형 `name`·`app_protocol`은 주소 계약 밖의 추가 설명이므로 출력하지
않습니다. 연결 감사에서 이 설명을 소비하면 별도 소유 계약으로 다룹니다.
Traefik의 HTTP/TCP/UDP backend 선언은 각 이름·network·port·scheme을 보존하고,
`network_state`로 선택 network 누락·미해결·선언을 구분합니다. `h2c`도 선언으로
허용하며 network 미연결과 disabled를 구분합니다. 외부 File-provider endpoint와
암시적 포트 탐지는 이 Docker-label 초기 slice의 수용 범위 밖입니다.

미해결 변수의 unknown 처리는 IP·포트·network 이름·alias 등 지원된 주소 필드에
한정합니다. `protocol`은 `tcp`/`udp`, `mode`는 `host`/`ingress` 또는 누락·null,
Traefik `scheme`은 `http`/`https`/`h2c` 또는 누락·null을 받습니다. 이 세 필드의
미해결 표현식은 보존하지 않고 거부합니다. 현재 root에 해당 선언이 없다는 사실은
임의 Compose 입력의 미해결 변수를 모두 지원한다는 뜻이 아닙니다.

출력에 environment 값, command, 임의 label, secret payload, route rule,
raw Compose render와 stderr를 포함하지 않습니다. 허용된 포트 metadata에도
개인 식별자가 들어갈 수 있으므로 검토한 공개 입력만 사용합니다.

###### Security Boundary
<!-- core-payload-level:4 -->

출력은 비밀값이 없는 JSON이며 dotenv·환경 치환·Docker를 실행하지 않는다. 이미지 pull, 서비스 기동, secret 발급을 수행하지 않고 listener, TLS, 인증, ACL 성공은 증명하지 않는다.

#### Usage

##### Prerequisites

기존 Python·PyYAML·jsonschema와 Docker Compose `config`를 재사용합니다.
이미지 pull, 서비스 기동, secret 발급 또는 저장소 이동을 수행하지 않습니다.

##### Selected Start

```sh
python3 scripts/operations/port-inventory.py
python3 scripts/operations/port-inventory.py \
  --synthetic-root tests/fixtures/port-contract/root.yml \
  --override tests/fixtures/port-contract/dev-override.yml \
  --synthetic-env tests/fixtures/port-contract/env.json
```

기본 source mode는 기존 `expected_from_root` closure와 bounded no-follow reader를
사용하며 dotenv·환경 치환·Docker를 실행하지 않습니다. 합성 mode는 fixture
폴더의 명명된 입력만 허용합니다. 파일의 SHA를 기록하고 private 임시 디렉터리의
명시적 public env만 사용합니다. ambient HOME/COMPOSE/DOCKER 환경, include,
mount, env_file, build, 외부 network를 거부하며 config 실행 시간을 제한합니다.
raw 렌더는 반환하거나 저장하지 않습니다. override의 실제 Compose merge 의미를
보존하며, 예제는 DEV publication 추가입니다. 실제 호스트 포트 변경 절차는 아닙니다.

공통 manifest·workflow 등록과 상위 README 탐색은 총괄이 `c3fce85d2`에
통합했습니다. 실제 기준 SHA와 검증 범위는 owning Task가 기록합니다.
운영 문서 정합, P01/P02의 최종 secret/ACL/reload, SEC01의 이미지
보안 수용, P04/P05의 실제 worker, CLN01의 폐기 판단을 대신하지 않습니다.

#### Checks

##### Readiness

```sh
python3 -m unittest tests.lib.ops.test_port_inventory tests.validation.test_port_contract
```

interface 정책 원장은 다음으로 검사합니다. `--report`는 결합 정책표를 출력합니다.

```sh
python3 scripts/validation/check-interface-policy.py
python3 -m unittest tests.validation.test_interface_policy
```

스키마 통과는 endpoint 도달·listener·TLS·OIDC·machine auth·ACL·HOME·복구의
성공을 증명하지 않습니다. 실제 시험 결과와 SHA는 owning Task가 소유합니다.
입력 수용은 순수 `validate_contract(document, schema)`로 JSON Schema 구조 검사와
서비스·증거 경로 중복, 범위 순서, IP·상태·할당 정합을 함께 검사합니다. 구조 검사만으로
서비스 이름 유일성을 증명하지 않습니다. schema 참조는 문서 내부만 허용하며 외부
조회는 수행하지 않습니다. DNS 조합은 생성 전에 4,096개로 제한하며 config stdout와
stderr는 수집 중 각각 1 MiB로 제한하고 stderr는 폐기합니다. 문서 전체의 DNS·host·backend
endpoint 합도 생성 전에 16,384개로 제한합니다. 이 한도는 서비스 수 상수가 아닙니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [문서 진입점](../../../docs/README.md): owning Task `SPEC-0204-TSK-0011`의 문서 소유 경계를
  참조합니다.
- [Docker 포트 선언](https://docs.docker.com/reference/compose-file/services/#ports)
- [Traefik Docker backend](https://doc.traefik.io/traefik/reference/dynamic-configuration/docker/)

###### Observability and Recovery
<!-- core-payload-level:4 -->

없음: 선언을 읽는 정적 CLI라 관측·복구 대상 런타임이 없다. 실제 시험 결과와 SHA는 owning Task `SPEC-0204-TSK-0011`이 소유하며 변경은 Git에서 되돌린다.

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
