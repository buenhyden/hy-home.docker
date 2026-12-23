---
title: '{{TITLE}}'
version: 0.1.0
type: governance/workspace-process-policy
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
<!-- Author prompt: State each normative rule once in the rule table; a rule without an enforcement or evidence says so explicitly. -->

## Purpose and Scope

<!-- 작성 가이드: 이 프로세스를 따르는 작업자와 규칙을 강제하는 검증기 유지관리자를 명시한다. docs/00.workspace/03.process의 프로세스 규칙만 소유하며, 품질 게이트와 환경 명세는 각 정본으로 넘긴다. 규칙이 기대는 상위 정책, 승인 경계, 필요한 도구를 적는다. `### Objective`, `### Authority`, `### Applies To`로 나눈다. -->
<!-- Author prompt: Optional. Remove this section when the title and the first role section already say it. -->

{{PURPOSE_READERS_AND_SCOPE}}

## 규범 규칙 표 (Rule ID · 조건 · 요구사항 · 강제 수단 · 증거)

<!-- 작성 가이드: 규칙마다 한 행을 둔다. 강제 수단이나 증거가 없으면 none으로 적는다. 규칙을 강제하는 검사와 한계는 `### Enforcement`에 적는다. -->

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| {{RULE_ID}} | {{CONDITION}} | {{REQUIREMENT}} | {{ENFORCEMENT}} | {{EVIDENCE}} |

{{RULE_TABLE_NOTES}}

## 상태 전이 및 승인 절차

<!-- 작성 가이드: 작업이나 문서가 거치는 상태와 각 전이에 필요한 승인 주체를 적는다. `### Owner`와 `### Review Triggers`로 나눈다. -->

{{STATE_TRANSITIONS_AND_APPROVALS}}

## 예외 처리 및 만료 규칙

<!-- 작성 가이드: 허용하는 예외, 예외 승인자, 예외의 만료 또는 재검토 조건을 적는다. -->

{{EXCEPTIONS_AND_EXPIRY}}

## Related Documents

<!-- 작성 가이드: 상위 정본과 하위 소비자 지속 문서 링크만 둔다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. Diátaxis How-to 등 참조한 외부 자료와 적용 이유를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the role sections already carry every link. -->

{{RELATED_DOCUMENTS_AND_SOURCES}}
