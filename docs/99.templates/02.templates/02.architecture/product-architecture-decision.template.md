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

## 개발 맥락과 제약

<!-- 작성 가이드: 결정이 필요한 개발 맥락과 기술·일정·운영 제약을 적는다. 근거 문서는 `### Sources`, 적용 범위와 제외는 `### Decision Scope`로 나눈다. -->

{{DEVELOPMENT_CONTEXT_AND_CONSTRAINTS}}

## 검토한 기술 대안

<!-- 작성 가이드: 최소 두 개의 기술 대안과 각 대안의 장단점을 적는다. 대안 비교는 `### Trade-offs`로 나눈다. -->

{{CONSIDERED_TECHNOLOGY_OPTIONS}}

## 선택과 근거

<!-- 작성 가이드: 선택한 대안과 그 근거, 결정 권한을 적는다. 결정자, 상태, 효력과 대체 관계는 `### Authority and Effect`에 적는다. -->

{{CHOICE_AND_RATIONALE}}

## 운영 영향 및 이관 대상

<!-- 작성 가이드: 운영에 미치는 영향과 결정 내용을 이관할 지속 문서를 적는다. 남은 작업은 `### Follow-up`으로 나눈다. -->

{{OPERATIONAL_IMPACT_AND_HANDOFF}}
