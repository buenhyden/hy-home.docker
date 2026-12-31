---
title: '{{TITLE}}'
version: 0.1.0
type: governance/workspace-architecture-description
status: draft
owner: '{{OWNER}}'
document_scope:
  subject: '{{DOCUMENT_SUBJECT}}'
  layer: workspace
updated: '{{UPDATED}}'
artifact_id: '{{ARTIFACT_ID}}'
created: '{{CREATED}}'
---

# {{TITLE}}

<!-- Author prompt: Replace every {{UPPER_SNAKE_CASE}} value and remove this comment before publishing. -->
<!-- Author prompt: Write body prose in English; keep headings, paths, identifiers, and commands unchanged. -->
<!-- Author prompt: Describe the current structure of the workspace or the product only; link WS-ADR records for the reasons, and record a decision without one as a row under `### Decisions`. -->

## 이해관계자와 관심사

<!-- 작성 가이드: 이해관계자와 각자의 관심사를 짝지어 적는다. -->

{{STAKEHOLDERS_AND_CONCERNS}}

## 제어 평면 및 시스템 경계

<!-- 작성 가이드: 제어 평면이 포함하는 범위, 외부 행위자와 경계를 넘는 흐름을 적는다. -->

{{CONTROL_PLANE_AND_SYSTEM_BOUNDARY}}

## 구성 요소와 인터페이스

<!-- 작성 가이드: 구성 요소의 책임, 소유자, 서로 주고받는 입력·출력 계약을 적는다. `### Building Blocks`와 `### Interfaces`로 나눈다. -->

{{COMPONENTS_AND_INTERFACES}}

## 실행·수명주기 관점

<!-- 작성 가이드: 구성 요소가 실행되고 갱신·폐기되는 흐름과 실패 시 처리 경계를 적는다. 정상 흐름은 `### Runtime View`와 `### Deployment View`, 실패는 `### Failure and Recovery`로 나눈다. -->

{{RUNTIME_AND_LIFECYCLE_VIEW}}

## 품질 속성 및 제약

<!-- 작성 가이드: 구조가 지키는 품질 속성, 수용한 트레이드오프와 제약을 적는다. `### Constraints`, `### Quality Attributes`, `### Risks`, `### Trade-offs`로 나눈다. -->

{{QUALITY_ATTRIBUTES_AND_CONSTRAINTS}}

## Related Documents

<!-- 작성 가이드: 연관 WS-ADR, WS-PRC 등 지속 문서 링크를 두고, WS-ADR이 없는 결정은 `### Decisions`에 고른 것·이유·거절한 선택·다시 볼 조건을 한 줄로 적는다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. ISO/IEC/IEEE 42010, arc42 등 참조한 외부 자료와 적용 이유를 적는다. `### Decisions`, `### Requirement Mapping`, `### Currentness and Lineage`, `### Evolution`으로 나눈다. -->
<!-- Author prompt: Optional. Remove this section when the role sections already carry every link. -->

{{RELATED_DOCUMENTS_AND_SOURCES}}
