---
title: '{{TITLE}}'
version: 0.1.0
type: governance/workspace-glossary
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

<!-- 작성 가이드: 워크스페이스 문서를 읽거나 쓰는 사람과 AI Agent가 로컬 용어의 뜻을 확인할 때 읽는다. -->

{{PURPOSE_AND_READERS}}

### 책임과 적용 범위

<!-- 작성 규칙: 유지할 대상·적용과 제외 범위·책임자를 밝힌다. 메타데이터 자체가 실행 승인이나 인수 권한을 부여하지 않는다. -->

<!-- 작성 가이드: 이 워크스페이스에만 쓰이는 로컬 용어만 소유한다. .agents/knowledge/glossary.md의 공통 정의는 복제하지 않는다. -->

{{OWNED_SCOPE_AND_EXCLUSIONS}}

## 내용 계약

### 입력과 전제

<!-- 작성 규칙: 실제로 존재하거나 명시적으로 생성할 입력, 제약, 전제를 구분한다. 확인한 사실과 가정을 혼동하지 않는다. -->

<!-- 작성 가이드: 용어를 실제로 사용하는 문서와 공통 용어집의 현재 정의를 확인한 뒤 적는다. -->

{{INPUTS_AND_PRECONDITIONS}}

### 본문과 규칙

<!-- 작성 규칙: 해당 kind의 payload와 조건·표·필드 의미를 소유한다. 관련 없는 문서 역할과 Release 책임을 모든 문서에 복제하지 않는다. -->

<!-- Author prompt: Replace every {{UPPER_SNAKE_CASE}} value and remove this comment before publishing. -->
<!-- Author prompt: Write body prose in English; keep headings, paths, identifiers, and commands unchanged. -->
<!-- Author prompt: Define local terms only; link the shared glossary for every shared term instead of copying its definition. -->

#### 용어 정의 규칙

<!-- 작성 가이드: 용어를 추가·변경·폐기하는 규칙과 한 용어에 한 정의만 두는 원칙을 적는다. -->

{{TERM_DEFINITION_RULES}}

#### 로컬 용어 표 (용어 · 정의 · 사용 맥락 · 정본 소유자)

<!-- 작성 가이드: 로컬 용어마다 한 행을 둔다. 공통 용어집에 있는 용어는 행을 만들지 않고 링크한다. -->

| Term | Definition | Context | Current Owner |
| --- | --- | --- | --- |
| {{TERM}} | {{DEFINITION}} | {{USAGE_CONTEXT}} | {{CANONICAL_OWNER}} |

{{LOCAL_TERM_NOTES}}

#### 공통 용어집과의 경계

<!-- 작성 가이드: 공통 용어집과 이 문서가 나누는 책임과, 충돌 시 공통 정의가 우선함을 적는다. -->

{{SHARED_GLOSSARY_BOUNDARY}}

## 적용과 확인

### 적용 방법

<!-- 작성 규칙: 실제 독자가 문서 또는 연결된 native 출력을 사용하는 방법을 설명한다. 필요 없는 운영·승인 단계를 만들지 않는다. -->

<!-- 작성 가이드: 작성자가 새 용어를 쓰기 전 이 표와 공통 용어집을 차례로 확인하는 방법을 적는다. -->

{{APPLICATION_STEPS}}

### 확인 기준

<!-- 작성 규칙: 문서 목적에 필요한 확인만 제시한다. 설계·구현·검증·사용자 인수를 구별하고 모든 문서에 코드 시험을 강요하지 않는다. -->

<!-- 작성 가이드: 각 용어가 정확히 하나의 정본 소유자를 가지며 공통 정의와 충돌하지 않는지 확인하는 기준을 적는다. -->

{{VERIFICATION_CRITERIA}}

## 관계와 출처

### 관련 문서

<!-- 작성 규칙: 정본 owner와 필요한 의존 관계의 목적을 적는다. 모든 문서의 양방향 링크나 과거 별칭을 강제하지 않는다. -->

<!-- 작성 가이드: 공통 용어집과 용어를 사용하는 지속 문서 링크만 둔다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. -->

{{RELATED_DOCUMENTS}}

### 외부 근거

<!-- 작성 규칙: 외부 사실과 현재 설계의 적용·제외 이유를 구분한다. 출처가 실행 권한이나 성공 증거를 대신하지 않는다. -->

<!-- 작성 가이드: Diátaxis Reference 원칙 등 참조한 외부 자료와 적용 이유를 적는다. -->

{{EXTERNAL_BASIS}}
