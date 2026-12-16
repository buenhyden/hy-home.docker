---
title: "References"
version: "2.0.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-20"
layer: "references"
---

# References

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

`docs/90.references/`는 세 가지 package 범주로 보조 증거를 저장합니다. 활성
lifecycle stage가 사실을 평가하도록 돕지만 공통 Agent 거버넌스
정책, Stage 01 요구사항, Stage 02 아키텍처, Stage 03 명세, Stage 05 운영을
대체하지 않습니다.

###### Inputs and Outputs
<!-- core-payload-level:4 -->

- `01.research/`: 외부 증거와 출처 기반 분석(`RES-####`).
- `02.audits/`: 특정 시점의 gap과 conformance 평가(`AUD-####`).
- `03.data/`: 저장소 인벤토리와 구조화된 참고 데이터(`DATA-####`).

##### Excluded Responsibilities

Stage 90은 공통 Agent 거버넌스 정책과 Stage 01 요구사항, Stage 02 아키텍처, Stage 03 명세, Stage 05 운영을 대체하지 않습니다. 실행 가능한 OpenAPI, GraphQL, Proto 계약은 해당 Stage 03 Spec Package에 남습니다.

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| [01.research/](01.research/README.md) | 외부 증거와 출처 기반 분석(`RES-####`) |
| [02.audits/](02.audits/README.md) | 특정 시점의 gap과 conformance 평가(`AUD-####`) |
| [03.data/](03.data/README.md) | 저장소 인벤토리와 구조화된 참고 데이터(`DATA-####`) |

###### Current Items
<!-- core-payload-level:4 -->

```text
docs/90.references/
├── README.md
├── 01.research/####-<slug>/
├── 02.audits/####-<slug>/
└── 03.data/####-<slug>/
```

Package 경로는 번호만 사용하며 접두사와 날짜를 포함하지 않습니다. 안정 ID는
frontmatter에 남습니다. 관찰 날짜는 `observed_at`에 남고, 생성된 Data
package는 `generated_by` provenance를 유지합니다.

###### Current Categories
<!-- core-payload-level:4 -->

- [Research packages](01.research/README.md)
- [Audit packages](02.audits/README.md)
- [Data packages](03.data/README.md)

###### Authority Boundary
<!-- core-payload-level:4 -->

Stage 90은 비규범적입니다. 증거가 현재 owner와 충돌하면 현재 공통
거버넌스와 Stage 01/02/03/05 문서를 따르고 reference package를 갱신하거나
supersede합니다. 실행 가능한 OpenAPI, GraphQL, Proto 계약은 해당 Stage 03
Spec Package에 남습니다.

[공통 Agent 거버넌스 작성 정책](../00.workspace/03.process/0003-documentation-protocol.md#role-specific-authoring)이
출처, 한계, 소비자, 신선도 기대치를 소유합니다. Diátaxis의 technical
reference는 독자의 필요를 설명할 뿐이며 이것만으로 문서가 Stage 90 증거가
되지는 않습니다. 생성된 데이터는 등록된 generator가 새로고침하며 손으로
고쳐 현재 버전이나 runtime 권위로 만들지 않습니다.

폐기된 redirect, 호환 사본, `learning/`, `llm-wiki/`는 현재 범주가
아닙니다. 학습 자료는 의미에 따라 Stage 05 Guide 또는 Research package로
분류됩니다.

###### Lifecycle and Naming
<!-- core-payload-level:4 -->

- Stage 99의 `research`, `audit`, `data` profile과 그 템플릿을 사용합니다.
- 발급된 ID를 재사용하지 않습니다.
- lifecycle 이력에는 `status`, `supersedes`, `superseded_by`를 사용합니다.
- 날짜는 package 이름이 아니라 frontmatter에 저장합니다.
- 인용, 외부 관찰 날짜, 한계를 보존합니다.

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`입니다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않습니다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

이 stage는 [audits](02.audits/README.md), [data](03.data/README.md), [research](01.research/README.md) 세 범주 README로 이어지며, Stage 90 package는 현재 consumer가 존재하는 동안만 현재성을 유지합니다.

###### Policy and Templates
<!-- core-payload-level:4 -->

- [에이전트 작업 규칙](AGENTS.md)
- [Documentation protocol](../00.workspace/03.process/0003-documentation-protocol.md)
- [Stage authoring matrix](../00.workspace/01.project/0002-stage-authoring-matrix.md)
- [Stage 99 registry](../99.templates/registry.json)
- [Research template](../99.templates/02.templates/90.references/research-pack.template.md)
- [Audit template](../99.templates/02.templates/90.references/audit-pack.template.md)
- [Data template](../99.templates/02.templates/90.references/data-pack.template.md)
- [README 템플릿](../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Create and Review
<!-- core-payload-level:4 -->

1. 파일 형식이 아니라 목적으로 증거 범주를 선택합니다.
2. 매핑된 Stage 99 템플릿을 복사하고 다음 등록 안정 ID를 발급합니다.
3. Traceability에 활성 owner를 연결하고 규범적 지시는 그곳에 둡니다.
4. metadata, 링크, reference-package, generator 신선도 검증을 실행합니다.

###### Transition and Exit
<!-- core-payload-level:4 -->

research·audit·data package는 `publication` 수명주기(draft, in-review, published, superseded, retired)를 따르며, 은퇴한 package는 남아야 할 의미를 현재 owner에 옮긴 뒤 삭제하고 번호를 Registry `reserved_history`에 추가합니다.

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
