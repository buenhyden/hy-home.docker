---
title: '{{TITLE}}'
version: 0.1.0
type: sdlc/product-architecture-description
status: draft
owner: '{{OWNER}}'
document_scope:
  subject: '{{DOCUMENT_SUBJECT}}'
  layer: product
updated: '{{UPDATED}}'
artifact_id: '{{ARTIFACT_ID}}'
parent_ids:
- '{{PARENT_ID}}'
target_persistent_owner: '{{TARGET_PERSISTENT_OWNER}}'
created: '{{CREATED}}'
---

# {{TITLE}}

<!-- Author prompt: Replace every {{UPPER_SNAKE_CASE}} value and remove this comment before publishing. -->
<!-- Author prompt: Write body prose in English; keep headings, paths, identifiers, and commands unchanged. -->
<!-- Author prompt: Describe the product structure being built; promotion to a durable owner is planned here, not performed. -->

## Purpose and Scope

<!-- 작성 가이드: 제품 구현 중 설계를 검토하고 구현하는 개발자와 AI Agent를 명시한다. 개발 기간의 임시 제품 설계만 소유한다. 구현이 끝나면 핵심 지식을 지속 운영 문서로 승격하고 P17에서 폐기한다. 근거가 되는 요구(parent_ids), 제약, 기존 운영 문서를 확인한 사실과 가정으로 나누어 적는다. -->
<!-- Author prompt: Optional. Remove this section when the title and the first role section already say it. -->

{{PURPOSE_READERS_AND_SCOPE}}

## 설계 대상과 제품 경계

<!-- 작성 가이드: 설계 대상 제품, 포함 범위와 외부 시스템 경계를 적는다. -->

{{DESIGN_SUBJECT_AND_PRODUCT_BOUNDARY}}

## 컴포넌트 및 데이터 흐름

<!-- 작성 가이드: 컴포넌트의 책임과 그 사이의 데이터 흐름, 인터페이스를 적는다. -->

{{COMPONENTS_AND_DATA_FLOWS}}

## 배포·운영 토폴로지

<!-- 작성 가이드: 배포 단위, 네트워크, 저장소 배치와 운영 시 의존 관계를 적는다. -->

{{DEPLOYMENT_AND_OPERATIONS_TOPOLOGY}}

## 지속 운영 문서 승격 계획

<!-- 작성 가이드: 구현 완료 후 핵심 지식을 옮길 지속 문서 경로와 승격 시점을 적는다. -->

{{PERSISTENT_OWNER_PROMOTION_PLAN}}

## Quality Attributes

<!-- 작성 가이드: 품질 속성, 위험과 trade-off를 적는다. 설계와 실제 구성(Compose, 설정)이 일치하는지 확인하는 명령 또는 검토 기준을 적는다. -->
<!-- Author prompt: Optional. Remove this section when there is nothing to record. -->

{{QUALITY_ATTRIBUTES_RISKS_AND_TRADE_OFFS}}

## Related Documents

<!-- 작성 가이드: 같은 아키텍처 묶음과 지속 정본 링크만 둔다. 지속 문서가 이 문서를 링크하지 않도록 승격 대상을 target_persistent_owner에 적는다. ISO/IEC/IEEE 42010, arc42 등 참조한 외부 자료와 적용 이유를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the role sections already carry every link. -->

{{RELATED_DOCUMENTS_AND_SOURCES}}
