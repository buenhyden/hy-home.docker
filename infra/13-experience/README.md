---
title: "13 경험 자산"
version: "3.0.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-10"
created: "2026-10-03"
---

# 13 경험 자산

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

이 tier에는 현재 root Compose가 include하는 패키지가 없다. 정적 Storybook,
`packages/ui`, 원격 문서 MCP는 2026-12-10 소유자 결정으로 독립
[Storybook LAB](../../labs/storybook/README.md)으로 옮겼다(SPEC-0276 TSK-0054).
HOME `storybook.${DEFAULT_URL}`·`storybook-mcp.${DEFAULT_URL}` 라우트와
`experience_ingress_net`은 더 이상 없다.

###### Audience
<!-- core-payload-level:4 -->

디자인 시스템 개발자와 인프라 담당자.

###### Scope
<!-- core-payload-level:4 -->

ADR-0062 capability tier 이름과 Storybook LAB 안내만 유지한다. 컴포넌트 코드,
story, 빌드는 LAB 패키지가 소유한다.

###### Structure
<!-- core-payload-level:4 -->

| 대상 | 위치 | 운영 소유자 |
| --- | --- | --- |
| Storybook LAB | [labs/storybook/docker-compose.yml](../../labs/storybook/docker-compose.yml), [LAB README](../../labs/storybook/README.md) | `GDE-0101`, `POL-0101`, `RUN-0101` (`docs/05.operations/*/15.labs/`) |

##### Interfaces

###### Inputs and Outputs
<!-- core-payload-level:4 -->

없음: 이 tier는 입출력을 제공하지 않는다. Storybook LAB은 HOME network와 gateway route 없이 LAB bind 주소에만 게시한다.

###### Security Boundary
<!-- core-payload-level:4 -->

없음: 이 tier에는 실행 서비스가 없다. LAB의 MCP는 https resource host와 Keycloak issuer를 LAB 입력으로 받고 `/admins` bearer token만 허용한다.

#### Usage

##### Prerequisites

없음: 이 tier에는 root Compose가 include하는 패키지가 없어 지원 런타임이 없다.

##### Selected Start

1. Storybook은 `scripts/operations/lab.py`로 `labs/storybook/docker-compose.yml`을
   선택해 기동한다. 기본은 정지 상태다.
2. 승격은 [promotion manifest](../../labs/storybook/promotion.yaml)의 `kind: add`가
   이 tier의 `storybook/` 폴더와 `experience` profile로 되돌린다.

#### Checks

##### Readiness

저장소 루트에서 실행한다.

```bash
bash scripts/hardening/check-all-hardening.sh 13-experience
```

정적 통과는 LAB 실행이나 브라우저·MCP 클라이언트 수용의 증거가 아니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [LAB source](../../labs/README.md)
- [Infrastructure index](../README.md)
- [15-labs runbooks](../../docs/05.operations/03.runbooks/15.labs/README.md): RUN-0101 storybook

###### Observability and Recovery
<!-- core-payload-level:4 -->

없음: 이 tier에는 실행 서비스가 없다. Storybook LAB 운영은 [LAB README](../../labs/storybook/README.md)와 RUN-0101을 따른다.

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
