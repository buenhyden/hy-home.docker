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

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

<!-- 작성 규칙: 이 문서로 해결할 정보 필요와 실제 독자를 밝힌다. 본문 정책을 중복 복사하지 않는다. -->

<!-- 작성 가이드: 워크스페이스 자산을 정기 점검하고 복구하는 유지관리자와 AI Agent를 명시한다. -->

{{PURPOSE_AND_READERS}}

### 책임과 적용 범위

<!-- 작성 규칙: 유지할 대상·적용과 제외 범위·책임자를 밝힌다. 메타데이터 자체가 실행 승인이나 인수 권한을 부여하지 않는다. -->

<!-- 작성 가이드: 워크스페이스 하네스 자산의 유지보수만 소유하며, 제품 백업·복구는 해당 Runbook으로 넘긴다. -->

{{OWNED_SCOPE_AND_EXCLUSIONS}}

## 내용 계약

### 입력과 전제

<!-- 작성 규칙: 실제로 존재하거나 명시적으로 생성할 입력, 제약, 전제를 구분한다. 확인한 사실과 가정을 혼동하지 않는다. -->

<!-- 작성 가이드: 대상 자산, 필요한 권한, 실행 전 확인할 상태를 적는다. -->

{{INPUTS_AND_PRECONDITIONS}}

### 본문과 규칙

<!-- 작성 규칙: 해당 kind의 payload와 조건·표·필드 의미를 소유한다. 관련 없는 문서 역할과 Release 책임을 모든 문서에 복제하지 않는다. -->

<!-- Author prompt: Replace every {{UPPER_SNAKE_CASE}} value and remove this comment before publishing. -->
<!-- Author prompt: Write body prose in English; keep headings, paths, identifiers, and commands unchanged. -->
<!-- Author prompt: Keep read-only checks and mutating steps distinct, and name the stop condition before every mutating step. -->

#### 대상 자산과 보존 기간(TTL)

<!-- 작성 가이드: 유지보수 대상 자산과 각 자산의 보존 기간, 정리 기준을 적는다. -->

{{ASSETS_AND_RETENTION}}

#### 정기 점검 및 분석 절차

<!-- 작성 가이드: 정기 점검 주기, 읽기 전용 분석 명령, 기대 결과를 적는다. -->

{{ROUTINE_CHECKS_AND_ANALYSIS}}

#### 장애 복구 및 롤백 절차

<!-- 작성 가이드: 장애 시 복구와 롤백 단계, 각 단계의 확인 신호를 적는다. -->

{{RECOVERY_AND_ROLLBACK}}

#### 중단 조건(Stop Conditions)

<!-- 작성 가이드: 즉시 멈추고 다음 책임자에게 넘겨야 하는 조건을 적는다. -->

{{STOP_CONDITIONS}}

## 적용과 확인

### 적용 방법

<!-- 작성 규칙: 실제 독자가 문서 또는 연결된 native 출력을 사용하는 방법을 설명한다. 필요 없는 운영·승인 단계를 만들지 않는다. -->

<!-- 작성 가이드: 점검과 복구 절차를 실제로 수행하는 순서와 중단 시점을 적는다. -->

{{APPLICATION_STEPS}}

### 확인 기준

<!-- 작성 규칙: 문서 목적에 필요한 확인만 제시한다. 설계·구현·검증·사용자 인수를 구별하고 모든 문서에 코드 시험을 강요하지 않는다. -->

<!-- 작성 가이드: 절차 완료를 판별하는 명령, 기대 신호, 수동 검토 기준을 적는다. -->

{{VERIFICATION_CRITERIA}}

## 관계와 출처

### 관련 문서

<!-- 작성 규칙: 정본 owner와 필요한 의존 관계의 목적을 적는다. 모든 문서의 양방향 링크나 과거 별칭을 강제하지 않는다. -->

<!-- 작성 가이드: 연관 WS-ENV, WS-QUA 등 지속 문서 링크만 둔다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. -->

{{RELATED_DOCUMENTS}}

### 외부 근거

<!-- 작성 규칙: 외부 사실과 현재 설계의 적용·제외 이유를 구분한다. 출처가 실행 권한이나 성공 증거를 대신하지 않는다. -->

<!-- 작성 가이드: Google SRE Runbook 등 참조한 외부 자료와 적용 이유를 적는다. -->

{{EXTERNAL_BASIS}}
