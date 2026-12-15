---
title: "Compose Network Membership Operations Policy"
version: "2.1.0"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "POL-0077"
parent_ids:
- "REQ-0023"
created: "2026-04-01"
next_review_at: "2027-05-13"
---

# Compose Network Membership Operations Policy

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

이 문서는 `hy-home.docker` 시스템의 Docker network 소속과 주소 할당 정책을 정의한다. IP 충돌 방지 및 일관성 유지를 위한 통제 기준을 제공한다.

###### Authority
<!-- core-payload-level:4 -->

- Current owner: 이 정책이 Compose network 분할과 membership·주소 규칙을 소유한다.

##### Applies To

이 정책은 repository가 root Compose에서 소유하는 모든 network의 소속과 주소 할당 방식을 관할한다.

- **Systems**: `hy-home.docker` 기반 모든 서비스.
- **Environments**: 현재 HOME/DEV와 명시적으로 선택한 OPTIONAL/LAB 환경. 미래 production을 검증된 대상으로 간주하지 않는다.

###### Exclusions
<!-- core-payload-level:4 -->

repository가 root Compose에서 소유하지 않는 network는 이 정책의 관할이 아니다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0077-R1 | 서비스 network 연결 | 필수: 실제로 사용하는 peer가 있는 network에만 연결한다 | none | none |
| POL-0077-R2 | peer가 없을 때 | 필수: 프로젝트 기본 network를 쓴다 | none | none |
| POL-0077-R3 | 새 flow 발생 | 허용: 해당 network membership을 추가한다 | none | none |
| POL-0077-R4 | 사용하지 않는 peer | 금지: 그 peer를 위한 network 연결 | none | none |
| POL-0077-R5 | 고정 주소 부여 | 필수: 다른 곳이 그 주소를 신뢰할 때만 부여한다 | none | none |
| POL-0077-R6 | 고정 주소 부여 | 필수: 사유를 Compose 주석에 남긴다 | none | none |
| POL-0077-R7 | 고정 주소 | 필수: 해당 network의 dynamic range 밖에 둔다 | none | none |
| POL-0077-R8 | 대부분의 서비스 | 허용: 주소를 지정하지 않고 dynamic 주소를 받는다 | none | none |
| POL-0077-R9 | 같은 network 안 | 금지: 중복된 고정 주소 | none | none |
| POL-0077-R10 | 고정 주소 적용 전 | 필수: 선언과 승인된 runtime 주소를 대조한다 | RUN-0077의 값 없는 scoped 주소 출력(승인된 runtime에서만) | none |
| POL-0077-R11 | 외부망 주소 | 금지: 브릿징 설정을 수동 수정한다 | none | none |
| POL-0077-R12 | 루트 정의 network | 필수: `10.250.0.0/16` 안의 명시 `/24` subnet을 선언한다. Docker 자동 pool에 맡기지 않는다 | none | none |
| POL-0077-R13 | 모든 Compose network | 금지: hy-home.k8s k3d용으로 예약된 `10.250.0.0/24`를 쓴다 | `NetworkSegmentationContractTests` | none |
| POL-0077-R14 | egress가 필요 없는 network(ingress·소비자 전용 metrics·앱 내부 연결) | 필수: `internal: true`로 둔다 | none | none |
| POL-0077-R15 | 이미 다른 network에 붙은 서비스가 분할 network에 합류 | 필수: 기존 membership을 유지한다 | none | none |
| POL-0077-R16 | network 추가·변경, 고정 주소 변경 | 필수: 같은 변경에서 [GDE-0077](../../01.guides/02.gateway-and-networking/0077-ip-address-management.md)의 현재 network map을 갱신한다 | none | none |

- **필수**:
  - 서비스는 실제로 사용하는 peer가 있는 network에만 연결한다. peer가 없으면
    프로젝트 기본 network를 쓴다.
  - 고정 주소는 다른 곳이 그 주소를 신뢰할 때만 부여하고, 사유를 Compose 주석에
    남긴다(현재: Traefik의 `edge_net` 주소 `10.250.1.2`, RedisInsight의
    `redisinsight_ingress_net` 주소 `10.250.18.3`, Crawl4AI egress gateway와 crawler의
    `crawl4ai_egress_net` 주소 `10.250.200.2`/`10.250.200.3`, 자체 인증이 없는 보조 listener의 소비자 전용 network `.2` 주소: `seaweedfs_s3_metrics_net` `10.250.41.2`, `n8n_worker_runner_net` `10.250.23.2`(n8n broker), `oauth2_proxy_metrics_net` `10.250.43.2`, `keycloak_management_net` `10.250.44.2`, `grafana_pprof_net` `10.250.45.2`, `traefik_metrics_net` `10.250.46.2`, `kafbat_ui_metrics_net` `10.250.51.2`, `mailpit_metrics_net` `10.250.52.2`, `n8n_worker_metrics_net` `10.250.53.2`, `firecrawl_metrics_net` `10.250.57.2`, `blog_ingestion_metrics_net` `10.250.58.2`, SearXNG API gate의 `searxng_api_ingress_net` `10.250.55.2`, Firecrawl egress gateway·API·browser의 `firecrawl_egress_net` `10.250.201.2`/`.3`/`.4`).
  - 고정 주소는 해당 network의 dynamic range 밖에 둔다.
  - 루트가 정의하는 network는 `10.250.0.0/16` 안의 명시 `/24` subnet을 가진다. `10.250.0.0/24`는
    hy-home.k8s k3d용으로 예약되어 어떤 Compose network도 쓰지 않는다.
  - egress가 필요 없는 network(ingress·소비자 전용 metrics·앱 내부 연결)는 `internal: true`로 둔다.
  - 이미 다른 network에 붙은 서비스가 분할 network에 합류해도 기존 membership을 유지한다.
  - network 추가·변경과 고정 주소 변경은 같은 변경에서 GDE-0077의 현재 network map을 갱신한다.
- **허용**:
  - 새 flow가 생기면 해당 network membership을 추가한다.
  - 대부분의 서비스는 주소를 지정하지 않고 dynamic 주소를 받는다.
- **금지**:
  - 같은 network 안의 중복된 고정 주소. 적용 전에 선언과 승인된 runtime 주소를 대조해야 한다.
  - 사용하지 않는 peer를 위한 network 연결.
  - 외부망 주소와의 브릿징 설정 수동 수정.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

현재 예외는 없다. `k3d-hyhome` 공유 membership 예외는 2026-09-23 종료되었다.
별도 LAN endpoint 연동은 [POL-0096](../10.platform-and-backup/0096-k8s-integration.md)의 기존 경계를 따른다.

###### Approval and Review
<!-- core-payload-level:4 -->

- **Monthly**: [GDE-0077](../../01.guides/02.gateway-and-networking/0077-ip-address-management.md)의 현재 network map과 현재 Compose 파일 사이의 실태를 점검한다.
- **On material change**: 신규 서비스, static IP 변경, profile include 변경, network gateway 변경 시 즉시 재검토한다.

#### Enforcement

##### Mechanisms

- `bash scripts/validation/validate-docker-compose.sh`를 통한 root compose 구조 검증.
- 변경한 tier profile은 `HYHOME_COMPOSE_PROFILES`로 지정해 동일 검증을 반복한다.
- `rg -n "ipv4_address:" infra docker-compose.yml`로 고정 주소 선언을 확인한다.
- `python3 -m unittest tests.validation.test_compose_baseline_gates.NetworkSegmentationContractTests`로
  routed·scrape·trusted proxy·bind address 계약을 확인한다.
- 승인된 runtime에서는 [RUN-0077](../../03.runbooks/02.gateway-and-networking/0077-ip-address-management.md)의 값 없는 scoped 주소 출력만 선언과 비교한다.

현재 Compose validator의 명시적 충돌 검사는 host port이며 static-IP 유일성을
전부 검증하지 않는다. `rg`는 후보 목록일 뿐이다. subnet·dynamic pool·network별
중복은 별도로 검토한다. 이 구현 한계는 중복 금지 통제를 면제하지 않는다.
검사 입력·임시 파일 효과는 [RUN-0086](../../03.runbooks/10.platform-and-backup/0086-dependency-version-management.md#static-configuration-validation)을 따른다.

##### Limits

이 정책은 아래 규칙에 대해 명명된 자동 검사를 연결하지 않거나 수동 검토에 맡긴다.

- network 연결: 명명된 검사 없음 R1~R4 (`POL-0077-` 접두)
- 고정 주소: 명명된 검사 없음 R5~R9, R11 (`POL-0077-` 접두)
- subnet·membership·map: 명명된 검사 없음 R12, R14~R16 (`POL-0077-` 접두). R13은 `NetworkSegmentationContractTests`가 확인한다.
- 현재 Compose validator의 명시적 충돌 검사는 host port이며 static-IP 유일성을 전부 검증하지 않는다. `rg`는 후보 목록일 뿐이며 subnet/dynamic pool/network별 중복은 별도로 검토한다. 이 한계는 중복 금지 통제를 면제하지 않는다.

#### Ownership

##### Owner

책임 소유자는 @buenhyden이며, 주소·membership·노출 예외를 승인한다.

##### Review Triggers

- 같은 주제: [Guide](../../01.guides/02.gateway-and-networking/0077-ip-address-management.md) (`GDE-0077`), [Runbook](../../03.runbooks/02.gateway-and-networking/0077-ip-address-management.md) (`RUN-0077`)

- [Operations index](../../README.md)
- 이 문서는 SPEC-0267 secondary-listener hardening 결과를 담고 있다. 해당 패키지는 retire되었고 본문은 version history에 있다.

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
