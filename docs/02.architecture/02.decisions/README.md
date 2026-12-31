---
title: "Architecture Decision Records"
version: "2.3.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "architecture"
---

# Architecture Decision Records

## Responsibility

### Purpose

`docs/02.architecture/02.decisions`는 중요한 아키텍처 선택의 맥락과 동인,
고려한 대안, 선택, 근거, 결과, 확인 방법과 supersession을 기록한다.
ADR은 구현 명세나 운영 절차가 아니다.

#### Audience

- System Architects
- Developers
- Reviewers

#### Inputs and Outputs

이 디렉터리는 개발 중인 ADR을 보유한다. 각 ADR은 하나의 material
choice를 소유한다.
개수는 유지 기준이 아니므로 아래 Current Inventory와 실제 파일 목록이
권위이다.

### Excluded Responsibilities

ADR은 구현 명세나 운영 절차가 아니므로 이 디렉터리는 그것을 소유하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| `NNNN-<slug>.md` | 아직 구현하지 않은 설계 결정(`PROD-ADR-####`). 지금은 문서가 없다 |

#### Current Items

```text
docs/02.architecture/02.decisions/
└── README.md
```

#### Current Inventory

- 이 Stage에 남은 `PROD-ADR-####` 결정은 없다. 구현한 결정은
  [승격 규칙](../../00.workspace/03.process/0003-documentation-protocol.md#promotion-of-a-temporary-architecture-document)에 따라
  현재 소유자로 옮긴 뒤 삭제했다. HOME과 LAB의 배치는 `POL-0107-R74`가 정한다.
- 퇴역한 번호는 Registry의 `product-adr` identity space `reserved_history`가 가지며 다시 쓰지
  않는다. 대체된 결정에서 남길 내용은 대체 ADR의 `Supersession`이나 그 내용을 받은 소유자가 가진다.

#### Classification

이 디렉터리의 문서는 모두 ADR 유형이며 `PROD-ADR-NNNN` 식별자를 쓴다. 새 번호 체계에서 삭제되는 번호는 Registry `reserved_history`가 보관하며, 삭제된 본문은 현재 지식이나 복구 경로로 쓰지 않는다.

이 Stage의 Description과 ADR은 개발 중의 임시 산출물이며 영구 정본이나 역사 보존
기록이 아니다. 현재 사실은 승격된 durable 소유자(`docs/00.workspace/`, Stage 05 운영
문서와 실제 구현)가 소유한다. 승격이 끝난 member는 남길 내용을 현재 소유자에 요약한
뒤 삭제하고 이 README에서 링크를 지운다. 이 폴더에는 새 문서를 만들지
않는다. 아직 구현하지 않은 설계는 그것을 만드는 Spec Package의 `design.md`에 쓴다
([설계 규칙](../../00.workspace/03.process/0003-documentation-protocol.md#design-of-a-spec-package)). 아래 작성 규칙에는 이제 적용할 문서가 없다. `accepted`·`approved` 같은 상태 표기만으로 살아 있는 의무가 완료되지 않는다.

### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`이다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않는다.

## Usage

### Entry Points

- [Architecture](../README.md)
- [Architecture Descriptions](../01.descriptions/README.md)
- [Product Requirements](../../01.requirements/README.md)
- [Specifications](../../03.specs/README.md)
- [Operations](../../05.operations/README.md)

#### Policy and Templates

- [에이전트 작업 규칙](../AGENTS.md)
- [Product ADR Template](../../99.templates/02.templates/02.architecture/product-architecture-decision.template.md)
- [문서 작성 계약](../../00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd): README와 AGENTS.md의 역할 구분
- [README 템플릿](../../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

### Checks

#### Authoring Flow

1. 상위 [Architecture Description](../01.descriptions/README.md)을 확인한다.
2. 기존 ADR이 같은 선택을 이미 소유하는지 확인한다.
3. 새 ADR은 [`product-architecture-decision.template.md`](../../99.templates/02.templates/02.architecture/product-architecture-decision.template.md)를 사용하고 `PROD-ADR-####` 식별자를 쓴다.
4. 선택, alternatives, rationale와 consequences를 보존한다.
5. 이전 결정을 대체하면 새 ADR의 `Authority and Effect` 아래
   `Supersession` 제목에 대체한 내용을 요약하고, 이전
   ADR은 삭제한 뒤 번호를 Registry `reserved_history`에 둔다. `supersedes`,
   `superseded_by` metadata와 `deprecated`·`superseded` 상태는 쓰지 않는다.

#### Documentation Standards

- `<4-digit-id>-<slug>.md`, `artifact_id: PROD-ADR-<4-digit-id>`,
  `type: sdlc/product-architecture-decision`을 일치시킨다.
- 구현 계약과 검증 기준은 관련 Spec, 운영 절차는 Stage 05에 둔다.
- 결정 확인 근거가 없는 runtime 상태는 주장하지 않는다.

#### Transition and Exit

ADR는 `architecture-decision` 수명주기를 따라 proposed에서 accepted 또는 rejected로 전이하며 둘 다 종료 상태이다. 승격이 끝났거나 다른 ADR이 대체한 ADR은 남아야 할 내용을 현재 소유자나 대체 ADR에 두고 삭제하며 번호를 Registry `reserved_history`에 추가한다.
