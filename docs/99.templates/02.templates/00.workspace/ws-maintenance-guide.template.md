---
title: '{{TITLE}}'
version: 0.1.0
type: governance/workspace-maintenance-guide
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
<!-- Author prompt: Keep read-only checks and mutating steps distinct, and name the stop condition before every mutating step. -->

## Purpose and Scope

<!-- 작성 가이드: 워크스페이스 자산을 정기 점검하고 복구하는 유지관리자와 AI Agent를 명시한다. 워크스페이스 하네스 자산의 유지보수만 소유하며, 제품 백업·복구는 해당 Runbook으로 넘긴다. 대상 자산, 필요한 권한, 실행 전 확인할 상태를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the title and the first role section already say it. -->

{{PURPOSE_READERS_AND_SCOPE}}

## 대상 자산과 보존 기간(TTL)

<!-- 작성 가이드: 유지보수 대상 자산과 각 자산의 보존 기간, 정리 기준을 적는다. -->

{{ASSETS_AND_RETENTION}}

## 정기 점검 및 분석 절차

<!-- 작성 가이드: 정기 점검 주기, 읽기 전용 분석 명령, 기대 결과를 적는다. -->

{{ROUTINE_CHECKS_AND_ANALYSIS}}

## 장애 복구 및 롤백 절차

<!-- 작성 가이드: 장애 시 복구와 롤백 단계, 각 단계의 확인 신호를 적는다. -->

{{RECOVERY_AND_ROLLBACK}}

## 중단 조건(Stop Conditions)

<!-- 작성 가이드: 즉시 멈추고 다음 책임자에게 넘겨야 하는 조건을 적는다. -->

{{STOP_CONDITIONS}}

## Related Documents

<!-- 작성 가이드: 연관 WS-ENV, WS-QUA 등 지속 문서 링크만 둔다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. Google SRE Runbook 등 참조한 외부 자료와 적용 이유를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the role sections already carry every link. -->

{{RELATED_DOCUMENTS_AND_SOURCES}}
