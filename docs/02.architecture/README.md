---
title: "Architecture"
version: "2.4.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "architecture"
---

# Architecture

## Responsibility

### Purpose

`docs/02.architecture`는 Stage 01 요구사항을 시스템 경계, 이해관계자 관심사,
뷰, 데이터·제어 흐름, 품질 시나리오와 중요한 선택으로 연결한다.
Architecture Description은 아직 승격하지 않은 제품 설계를 설명하고 ADR은 선택, 대안, 근거,
결과와 supersession을 기록한다.

#### Audience

- System Architects
- Developers
- Reviewers

#### Inputs and Outputs

이 stage는 Architecture Description과 ADR을 보유한다. 개수는 유지 기준이
아니므로 각 하위 디렉터리의 README와 실제 파일 목록이 권위이며 이 index는
그 경로로 안내한다. 구현 세부와 검증 계약은 Stage 03, 실행 상태는 현재 변경
패킷, 운영 절차는 Stage 05가 소유한다.

### Excluded Responsibilities

구현 세부와 검증 계약은 Stage 03, 실행 상태는 현재 변경 패킷, 운영 절차는 Stage 05가 소유하며 이 stage는 소유하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [01.descriptions/](01.descriptions/README.md) | stakeholder concerns, boundaries, views, flows, quality scenarios, requirement disposition와 관련 결정 |
| [02.decisions/](02.decisions/README.md) | 하나의 material choice, alternatives, rationale, consequences, confirmation과 supersession |

#### Current Items

```text
docs/02.architecture/
├── 01.descriptions/
├── 02.decisions/
└── README.md
```

#### Current Inventory

- [`01.descriptions/`](01.descriptions/README.md): stakeholder concerns, boundaries,
  views, flows, quality scenarios, requirement disposition와 관련 결정.
- [`02.decisions/`](02.decisions/README.md): 하나의 material choice, alternatives,
  rationale, consequences, confirmation과 supersession.

#### Classification

이 stage의 하위 유형은 둘이다. `01.descriptions/`의 Architecture Description은 구조를, `02.decisions/`의 ADR은 선택과 근거를 기록한다.

이 Stage의 Description과 ADR은 개발 중의 임시 산출물이며 영구 정본이나 역사 보존
기록이 아니다. 현재 사실은 승격된 durable 소유자(`docs/00.workspace/`, Stage 05 운영
문서와 실제 구현)가 소유한다. 무엇을 언제 어디로 옮기는지는
[승격 규칙](../00.workspace/03.process/0003-documentation-protocol.md#promotion-of-a-temporary-architecture-document)이 정한다. 승격이 끝난 member는 남길 내용을 현재 소유자에 요약한
뒤 삭제하고 이 README에서 링크를 지운다. 이 폴더에는 새 문서를 만들지
않는다. 아직 구현하지 않은 설계는 그것을 만드는 Spec Package의 `design.md`에 쓴다
([설계 규칙](../00.workspace/03.process/0003-documentation-protocol.md#design-of-a-spec-package)). 아래 작성 규칙에는 이제 적용할 문서가 없다. `accepted`·`approved` 같은 상태 표기만으로 살아 있는 의무가 완료되지 않는다.

### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`이다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않는다.

## Usage

### Entry Points

- [Product Requirements](../01.requirements/README.md)
- [Architecture Descriptions](01.descriptions/README.md)
- [Architecture Decisions](02.decisions/README.md)
- [Specifications](../03.specs/README.md)
- [Operations](../05.operations/README.md)

#### Policy and Templates

- [에이전트 작업 규칙](AGENTS.md)
- [Documentation Templates](../99.templates/README.md)
- [문서 작성 계약](../00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd): README와 AGENTS.md의 역할 구분
- [README 템플릿](../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

### Checks

#### Authoring Flow

1. 상위 [Product Requirements](../01.requirements/README.md)를 확인한다.
2. 새 설명은
   [`product-architecture-description.template.md`](../99.templates/02.templates/02.architecture/product-architecture-description.template.md)를 사용하고
   `NNNN-<slug>.md` 경로와 `PROD-AD-####` 식별자를 쓴다.
3. 새 결정은 [`product-architecture-decision.template.md`](../99.templates/02.templates/02.architecture/product-architecture-decision.template.md)를 사용하고
   `NNNN-<slug>.md` 경로와 `PROD-ADR-####` 식별자를 쓴다. 기존 문서도 같은 경로 규칙과
   식별자를 쓴다.
4. 구현과 운영 사실은 해당 Spec과 Operations 문서에서 확인하고 확인되지
   않은 아키텍처 사실을 만들지 않는다.

#### Documentation Standards

- Description은 `<4-digit-id>-<slug>.md`, `artifact_id: PROD-AD-<4-digit-id>`,
  `type: sdlc/product-architecture-description`을 일치시킨다.
- ADR은 `<4-digit-id>-<slug>.md`, `artifact_id: PROD-ADR-<4-digit-id>`,
  `type: sdlc/product-architecture-decision`을 일치시킨다.
- 호환·redirect 문서나 병렬 용어 체계를 만들지 않는다.
- 날짜는 경로가 아니라 typed metadata에 둔다.
- View와 diagram은 [공통 Agent 거버넌스 작성 정책](../00.workspace/03.process/0003-documentation-protocol.md#role-specific-authoring)을 적용하고 실제 이해에 필요한 수준만 사용한다.

#### Transition and Exit

Architecture Description은 draft → in-review → approved로, ADR은 proposed에서 accepted 또는 rejected로 전이한다. 승격이 끝났거나 대체·철회된 문서는 현재 소유자에 요약한 뒤 삭제하고 번호를 Registry `reserved_history`에 추가한다.
