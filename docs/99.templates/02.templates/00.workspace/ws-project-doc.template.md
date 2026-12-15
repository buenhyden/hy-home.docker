---
title: '{{TITLE}}'
version: 0.1.0
type: governance/workspace-project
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

<!-- 작성 가이드: 워크스페이스 정체성과 책임 경계를 처음 확인하는 유지관리자와 AI Agent를 명시한다. -->

{{PURPOSE_AND_READERS}}

### 책임과 적용 범위

<!-- 작성 규칙: 유지할 대상·적용과 제외 범위·책임자를 밝힌다. 메타데이터 자체가 실행 승인이나 인수 권한을 부여하지 않는다. -->

<!-- 작성 가이드: docs/00.workspace/01.project의 지속 정본 범위만 소유하며, 정책 규칙·품질 게이트·제품 설계는 각 정본으로 넘긴다. -->

{{OWNED_SCOPE_AND_EXCLUSIONS}}

## 내용 계약

### 입력과 전제

<!-- 작성 규칙: 실제로 존재하거나 명시적으로 생성할 입력, 제약, 전제를 구분한다. 확인한 사실과 가정을 혼동하지 않는다. -->

<!-- 작성 가이드: 근거가 되는 저장소 구조, 승인된 요구, 공통 용어집 정의를 사실과 가정으로 나누어 적는다. -->

{{INPUTS_AND_PRECONDITIONS}}

### 본문과 규칙

<!-- 작성 규칙: 해당 kind의 payload와 조건·표·필드 의미를 소유한다. 관련 없는 문서 역할과 Release 책임을 모든 문서에 복제하지 않는다. -->

<!-- Author prompt: Replace every {{UPPER_SNAKE_CASE}} value and remove this comment before publishing. -->
<!-- Author prompt: Write body prose in English; keep headings, paths, identifiers, and commands unchanged. -->
<!-- Author prompt: Explain what the workspace is and who owns which surface; do not restate policy rules owned elsewhere. -->

#### 프로젝트 정체성과 목적

<!-- 작성 가이드: 저장소가 무엇이며 왜 존재하는지, 주요 사용자와 기대 결과를 적는다. -->

{{PROJECT_IDENTITY_AND_PURPOSE}}

#### 지원 범위와 비대상

<!-- 작성 가이드: 지원하는 사용 범위와 명시적으로 지원하지 않는 비대상을 구분해 적는다. -->

{{SUPPORTED_SCOPE_AND_NON_GOALS}}

#### 디렉터리 및 책임 경계

<!-- 작성 가이드: 최상위 디렉터리별 소유 정본과 책임자를 적는다. 다른 정본의 규칙을 복제하지 않는다. -->

{{DIRECTORY_AND_RESPONSIBILITY_BOUNDARIES}}

## 적용과 확인

### 적용 방법

<!-- 작성 규칙: 실제 독자가 문서 또는 연결된 native 출력을 사용하는 방법을 설명한다. 필요 없는 운영·승인 단계를 만들지 않는다. -->

<!-- 작성 가이드: 새 작업자가 이 문서로 저장소 경계와 담당 정본을 찾는 읽기 순서를 적는다. -->

{{APPLICATION_STEPS}}

### 확인 기준

<!-- 작성 규칙: 문서 목적에 필요한 확인만 제시한다. 설계·구현·검증·사용자 인수를 구별하고 모든 문서에 코드 시험을 강요하지 않는다. -->

<!-- 작성 가이드: 실제 디렉터리 목록과 책임 표가 일치하는지 확인하는 명령 또는 검토 기준을 적는다. -->

{{VERIFICATION_CRITERIA}}

## 관계와 출처

### 관련 문서

<!-- 작성 규칙: 정본 owner와 필요한 의존 관계의 목적을 적는다. 모든 문서의 양방향 링크나 과거 별칭을 강제하지 않는다. -->

<!-- 작성 가이드: 연관 WS-PRC, WS-QUA, WS-ENV 등 지속 문서 링크만 둔다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. -->

{{RELATED_DOCUMENTS}}

### 외부 근거

<!-- 작성 규칙: 외부 사실과 현재 설계의 적용·제외 이유를 구분한다. 출처가 실행 권한이나 성공 증거를 대신하지 않는다. -->

<!-- 작성 가이드: Diátaxis Explanation·Reference 구분 등 참조한 외부 자료와 적용 이유를 적는다. -->

{{EXTERNAL_BASIS}}
