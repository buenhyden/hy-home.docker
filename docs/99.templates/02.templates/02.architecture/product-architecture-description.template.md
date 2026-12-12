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

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

<!-- 작성 규칙: 이 문서로 해결할 정보 필요와 실제 독자를 밝힌다. 본문 정책을 중복 복사하지 않는다. -->

<!-- 작성 가이드: 제품 구현 중 설계를 검토하고 구현하는 개발자와 AI Agent를 명시한다. -->

{{PURPOSE_AND_READERS}}

### 책임과 적용 범위

<!-- 작성 규칙: 유지할 대상·적용과 제외 범위·책임자를 밝힌다. 메타데이터 자체가 실행 승인이나 인수 권한을 부여하지 않는다. -->

<!-- 작성 가이드: 개발 기간의 임시 제품 설계만 소유한다. 구현이 끝나면 핵심 지식을 지속 운영 문서로 승격하고 P17에서 폐기한다. -->

{{OWNED_SCOPE_AND_EXCLUSIONS}}

## 내용 계약

### 입력과 전제

<!-- 작성 규칙: 실제로 존재하거나 명시적으로 생성할 입력, 제약, 전제를 구분한다. 확인한 사실과 가정을 혼동하지 않는다. -->

<!-- 작성 가이드: 근거가 되는 요구(parent_ids), 제약, 기존 운영 문서를 확인한 사실과 가정으로 나누어 적는다. -->

{{INPUTS_AND_PRECONDITIONS}}

### 본문과 규칙

<!-- 작성 규칙: 해당 kind의 payload와 조건·표·필드 의미를 소유한다. 관련 없는 문서 역할과 Release 책임을 모든 문서에 복제하지 않는다. -->

<!-- Author prompt: Replace every {{UPPER_SNAKE_CASE}} value and remove this comment before publishing. -->
<!-- Author prompt: Write body prose in English; keep headings, paths, identifiers, and commands unchanged. -->
<!-- Author prompt: Describe the product structure being built; promotion to a durable owner is planned here, not performed. -->

#### 설계 대상과 제품 경계

<!-- 작성 가이드: 설계 대상 제품, 포함 범위와 외부 시스템 경계를 적는다. -->

{{DESIGN_SUBJECT_AND_PRODUCT_BOUNDARY}}

#### 컴포넌트 및 데이터 흐름

<!-- 작성 가이드: 컴포넌트의 책임과 그 사이의 데이터 흐름, 인터페이스를 적는다. -->

{{COMPONENTS_AND_DATA_FLOWS}}

#### 배포·운영 토폴로지

<!-- 작성 가이드: 배포 단위, 네트워크, 저장소 배치와 운영 시 의존 관계를 적는다. -->

{{DEPLOYMENT_AND_OPERATIONS_TOPOLOGY}}

#### 지속 운영 문서 승격 계획

<!-- 작성 가이드: 구현 완료 후 핵심 지식을 옮길 지속 문서 경로와 승격 시점을 적는다. -->

{{PERSISTENT_OWNER_PROMOTION_PLAN}}

## 적용과 확인

### 적용 방법

<!-- 작성 규칙: 실제 독자가 문서 또는 연결된 native 출력을 사용하는 방법을 설명한다. 필요 없는 운영·승인 단계를 만들지 않는다. -->

<!-- 작성 가이드: 구현자가 이 설계를 Spec과 구현 작업에 반영하는 방법을 적는다. -->

{{APPLICATION_STEPS}}

### 확인 기준

<!-- 작성 규칙: 문서 목적에 필요한 확인만 제시한다. 설계·구현·검증·사용자 인수를 구별하고 모든 문서에 코드 시험을 강요하지 않는다. -->

<!-- 작성 가이드: 설계와 실제 구성(Compose, 설정)이 일치하는지 확인하는 명령 또는 검토 기준을 적는다. -->

{{VERIFICATION_CRITERIA}}

## 관계와 출처

### 관련 문서

<!-- 작성 규칙: 정본 owner와 필요한 의존 관계의 목적을 적는다. 모든 문서의 양방향 링크나 과거 별칭을 강제하지 않는다. -->

<!-- 작성 가이드: 같은 아키텍처 묶음과 지속 정본 링크만 둔다. 지속 문서가 이 문서를 링크하지 않도록 승격 대상을 target_persistent_owner에 적는다. -->

{{RELATED_DOCUMENTS}}

### 외부 근거

<!-- 작성 규칙: 외부 사실과 현재 설계의 적용·제외 이유를 구분한다. 출처가 실행 권한이나 성공 증거를 대신하지 않는다. -->

<!-- 작성 가이드: ISO/IEC/IEEE 42010, arc42 등 참조한 외부 자료와 적용 이유를 적는다. -->

{{EXTERNAL_BASIS}}
