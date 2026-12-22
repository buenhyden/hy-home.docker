---
title: "Research Packages"
version: "2.1.2"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "references"
created: "2026-07-02"
---

# Research Packages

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

#### Responsibility

##### Purpose

###### Purpose and Readers
<!-- core-payload-level:4 -->

외부 증거와 출처 기반 분석입니다. Research package는 현재 owner를
대체하지 않고 정보를 제공합니다.

Stage 90 authority boundary와 package lifecycle 규칙은
[References index](../README.md)와 Stage 99 Registry가 정의합니다.

###### Inputs and Outputs
<!-- core-payload-level:4 -->

이 README는 현재 research package 경로와 Registry의 번호 상태를 안내합니다.
research claim, 관찰 날짜, 인용과 provenance는 각각의 package가 소유합니다.

##### Excluded Responsibilities

research claim, 관찰 날짜, 인용과 provenance는 이 README가 아니라 각각의 package가 소유합니다. Research package는 현재 owner를 대체하지 않습니다.

#### Current Contents

##### Paths

현재 research package는 없습니다.

| Path | Purpose |
| --- | --- |

###### Registry State
<!-- core-payload-level:4 -->

Registry의 `research` identity space는 `high_water` 97, `next_number` 98이며
RES-0001부터 RES-0097까지 97개 번호를 모두 `reserved_history`에 둡니다. 이
번호는 다시 발급하지 않고, 다음 package는 RES-0098입니다. P17 root에는 은퇴한
package의 본문도 그 Git 이력도 없습니다.

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`입니다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않습니다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [References index](../README.md)
- [공통 Agent 거버넌스](../../../.agents/README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [Stage 99 Registry](../../99.templates/registry.json)
- [문서 작성 계약](../../00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd): README와 AGENTS.md의 역할 구분
- [README 템플릿](../../99.templates/02.templates/93.common/readme-category.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Create and Review
<!-- core-payload-level:4 -->

package는 `01.research/####-<slug>/` 아래에만 만들고, 대응하는 Stage 99
템플릿을 사용합니다. 관찰 날짜, 인용, provenance, 활성 owner
Traceability를 보존합니다.

새 research identity를 발급하기 전에 활성 package와 audit을 먼저
검색합니다. question, 증거 모델, lifecycle이 이미 다뤄지고 있다면 기존
owner를 확장합니다. 같은 subject를 두 번째 package에 복사하지 않고, 외부
capability와 저장소 강제·runtime 수용을 구분하며, research gap은 승인된
Spec을 거쳐서만 저장소 변경이 됩니다.

###### Transition and Exit
<!-- core-payload-level:4 -->

은퇴한 `RES-` 번호는 Registry `reserved_history`가 보관하며 다시 발급하지 않습니다.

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
