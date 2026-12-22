---
title: '{{TITLE}}'
version: 0.1.0
type: sdlc/product-architecture-decision
status: proposed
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
<!-- Author prompt: Record one technology decision for the product under development and name where its operating impact moves. -->

## Purpose and Scope

<!-- 작성 가이드: 이 기술 결정을 구현하고 운영할 개발자와 AI Agent를 명시한다. 개발 기간의 임시 제품 결정만 소유한다. 운영에 남는 결정은 지속 운영 문서로 이관하고 P17에서 폐기한다. 결정의 근거가 되는 요구, 설계(PROD-AD), 제약 사항을 적는다. -->
<!-- Author prompt: Optional. Remove this section when the title and the first role section already say it. -->

{{PURPOSE_READERS_AND_SCOPE}}

## 개발 맥락과 제약

<!-- 작성 가이드: 결정이 필요한 개발 맥락과 기술·일정·운영 제약을 적는다. -->

{{DEVELOPMENT_CONTEXT_AND_CONSTRAINTS}}

## 검토한 기술 대안

<!-- 작성 가이드: 최소 두 개의 기술 대안과 각 대안의 장단점을 적는다. -->

{{CONSIDERED_TECHNOLOGY_OPTIONS}}

## 선택과 근거

<!-- 작성 가이드: 선택한 대안과 그 근거, 결정 권한을 적는다. -->

{{CHOICE_AND_RATIONALE}}

## 운영 영향 및 이관 대상

<!-- 작성 가이드: 운영에 미치는 영향과 결정 내용을 이관할 지속 문서를 적는다. -->

{{OPERATIONAL_IMPACT_AND_HANDOFF}}

## Related Documents

<!-- 작성 가이드: 같은 아키텍처 묶음과 지속 정본 링크만 둔다. 지속 문서가 이 문서를 링크하지 않도록 이관 대상을 target_persistent_owner에 적는다. MADR 등 참조한 외부 자료와 적용 이유를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the role sections already carry every link. -->

{{RELATED_DOCUMENTS_AND_SOURCES}}
