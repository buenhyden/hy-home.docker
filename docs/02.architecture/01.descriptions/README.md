---
title: "Architecture Descriptions"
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

# Architecture Descriptions

## Responsibility

### Purpose

`docs/02.architecture/01.descriptions`는 시스템 또는 관심사별 제품 설계를
승격하기 전까지 설명한다. 각 문서는 이해관계자와 경계, 구성 요소, runtime과 배포 view,
품질 속성·위험·발전 방향, 관련 Requirement·ADR·Spec·Operations 문서를
기록한다.

#### Audience

- System Architects
- Developers
- Operators

#### Inputs and Outputs

이 디렉터리는 개발 중인 Description을 보유한다. Description은 구현
계획이나 운영 절차를 소유하지 않고 실제로 연결된 Requirement Package, ADR, Spec과
Operations 문서의 역할을 대체하지 않는다. 개수는 유지 기준이 아니므로 아래
Current Inventory와 실제 파일 목록이 권위이다.

### Excluded Responsibilities

Description은 구현 계획이나 운영 절차를 소유하지 않고, 실제로 연결된 Requirement Package, ADR, Spec과 Operations 문서의 역할을 대체하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| `NNNN-<slug>.md` | 아직 구현하지 않은 설계 설명(`PROD-AD-####`). 지금은 문서가 없다 |

#### Current Items

```text
docs/02.architecture/01.descriptions/
└── README.md
```

#### Current Inventory

`PROD-AD-####` 번호 가운데 이 Stage에 남은 Description은 없다. 승격하거나 통합해 삭제한 번호는 Registry `reserved_history`에 보존된다.

이 Stage의 Description과 ADR은 개발 중의 임시 산출물이며 영구 정본이나 역사 보존
기록이 아니다. 현재 사실은 승격된 durable 소유자(`docs/00.workspace/`, Stage 05 운영
문서와 실제 구현)가 소유한다. 승격이 끝난 member는 남길 내용을 현재 소유자에 요약한
뒤 삭제하고 이 README에서 링크를 지운다. 이 폴더에는 새 문서를 만들지
않는다. 아직 구현하지 않은 설계는 그것을 만드는 Spec Package의 `design.md`에 쓴다
([설계 규칙](../../00.workspace/03.process/0003-documentation-protocol.md#design-of-a-spec-package)). 아래 작성 규칙에는 이제 적용할 문서가 없다. `accepted`·`approved` 같은 상태 표기만으로 살아 있는 의무가 완료되지 않는다.

#### C4 and arc42 Placement

C4와 arc42의 비례적 적용 원칙과 diagram 품질 기준은
[공통 Agent 거버넌스 작성 정책](../../00.workspace/03.process/0003-documentation-protocol.md#role-specific-authoring)이
소유한다. 경계는 `설계 대상과 제품 경계`, 구성 요소·인터페이스·실행 흐름은
`컴포넌트 및 데이터 흐름`, 배치는 `배포·운영 토폴로지`, 품질·위험·trade-off는
`Quality Attributes`에 배치한다.
빈 framework section이나 병렬 문서를 만들지 않으며 선택·대안·근거는 ADR이
소유한다.

### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`이다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않는다.

## Usage

### Entry Points

- [Architecture](../README.md)
- [Product Requirements](../../01.requirements/README.md)
- [Architecture Decisions](../02.decisions/README.md)
- [Specifications](../../03.specs/README.md)
- [Operations](../../05.operations/README.md)

#### Policy and Templates

- [에이전트 작업 규칙](../AGENTS.md)
- [Product Architecture Description Template](../../99.templates/02.templates/02.architecture/product-architecture-description.template.md)
- [문서 작성 계약](../../00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd): README와 AGENTS.md의 역할 구분
- [README 템플릿](../../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

### Checks

#### Authoring Flow

1. 상위 [Requirement Package](../../01.requirements/README.md)를 확인한다.
2. 같은 system, tier 또는 concern을 설명하는 문서가 있는지 확인한다.
3. 새 문서는
   [`product-architecture-description.template.md`](../../99.templates/02.templates/02.architecture/product-architecture-description.template.md)를 사용하고
   `PROD-AD-####` 식별자를 쓴다.
4. 아직 구현하지 않은 설계임을 밝히고, 현재 구현을 말할 때는 확인한 사실만
   적는다.
5. material choice는 [ADR](../02.decisions/README.md)에 기록한다.

#### Documentation Standards

- `<4-digit-id>-<slug>.md`, `artifact_id: PROD-AD-<4-digit-id>`,
  `type: sdlc/product-architecture-description`을 일치시킨다.
- `parent_ids`는 실제 상위 Requirement Package의 `REQ-####` ID만 포함한다.
- 관련 결정과 구현 명세가 존재하면 typed link로 연결한다.
- Description은 selection rationale나 실행 절차를 복제하지 않는다.

#### Transition and Exit

Architecture Description은 draft → in-review → approved로 전이하며 approved에서 in-review로 돌아갈 수 있다. [승격](../../00.workspace/03.process/0003-documentation-protocol.md#promotion-of-a-temporary-architecture-document)이 끝났거나 철회된 설계 문서는 내용을 현재 소유자에 요약하고 삭제하며 번호를 Registry `reserved_history`에 추가한다.
