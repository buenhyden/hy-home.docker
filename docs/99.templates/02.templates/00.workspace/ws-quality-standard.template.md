---
title: '{{TITLE}}'
version: 0.1.0
type: governance/workspace-quality-standard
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
<!-- Author prompt: Tie every quality attribute to a measurable check; never report an unobserved check as a pass. -->

## Purpose and Scope

<!-- 작성 가이드: 변경을 검증하고 게이트를 운영하는 작업자와 검증기 유지관리자를 명시한다. docs/00.workspace/04.quality의 품질 기준과 게이트만 소유하며, 프로세스 규칙은 WS-PRC로 넘긴다. 품질 기준이 기대는 정책, 위험 등급 근거, 사용 가능한 검사 도구를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the title and the first role section already say it. -->

{{PURPOSE_READERS_AND_SCOPE}}

## 품질 속성과 위험 등급

<!-- 작성 가이드: 검증 대상 품질 속성과 위험 등급, 등급별 측정 기준을 적는다. -->

{{QUALITY_ATTRIBUTES_AND_RISK_LEVELS}}

## 단계별 검증 매트릭스 (Commit · Push · PR · Merge)

<!-- 작성 가이드: Commit, Push, PR, Merge 단계마다 실행할 검사와 차단 여부를 적는다. -->

{{STAGE_VERIFICATION_MATRIX}}

## 실패 처리 및 예외 기준

<!-- 작성 가이드: 검사 실패 시 처리 절차와 예외를 허용하는 조건·승인자를 적는다. -->

{{FAILURE_HANDLING_AND_EXCEPTIONS}}

## Related Documents

<!-- 작성 가이드: 연관 WS-PRC, WS-ENV 등 지속 문서 링크만 둔다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. ISO/IEC 25010 등 참조한 외부 자료와 적용 이유를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the role sections already carry every link. -->

{{RELATED_DOCUMENTS_AND_SOURCES}}
