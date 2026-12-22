---
title: "00.workspace"
version: "2.3.3"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2026-11-18"
layer: "workspace"
---

# 00.workspace

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

독자는 아래 역할 본문에서 이 문서가 제공하는 정보와 판단을 확인합니다.

### 책임과 적용 범위

적용 대상과 유지 책임은 frontmatter와 역할 본문의 범위 선언이 소유합니다.

## 내용 계약

### 입력과 전제

실제 입력과 전제는 아래 역할 본문의 해당 항목을 따릅니다.

### 본문과 규칙

#### Responsibility

##### Purpose

###### Purpose and Readers
<!-- core-payload-level:4 -->

Stage 00은 사람과 agent가 함께 따르는 작업공간 공통 업무 정책(W 계층)을 담습니다.
프로젝트 책임 지도, SDLC·문서·Git·승인 절차, 품질과 완료 기준이 여기에 있습니다.
환경 준비와 harness 유지보수 절차는 등록된 workspace Guide가 소유합니다.
agent만의 실행 규칙(진입, 역할 선택, 위임, 컨텍스트, 중단)은
[agent governance](../../.agents/README.md)에 남습니다.

소유자가 2026-11-18에 SDD-WOWNER 결정으로 이 위치를 채택했습니다. 책임 계층의 정의는
[Stage 저작 매트릭스](01.project/0002-stage-authoring-matrix.md#responsibility-layers)가
소유합니다.

###### Audience
<!-- core-payload-level:4 -->

변경을 계획하거나 검토하는 운영자, 리뷰어, AI agent가 공통 규칙을 찾을 때 읽습니다.

##### Excluded Responsibilities

- 비소유: 정책 본문(각 문서가 소유), agent 실행 규칙, hookify 기계 규칙과 native
  바인딩, 문서 경로와 profile 계약(Stage 99)

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| [`01.project/0002-stage-authoring-matrix.md`](01.project/0002-stage-authoring-matrix.md) | 책임 계층과 Stage별 소유자 |
| [`01.project/0001-glossary.md`](01.project/0001-glossary.md) | Docker workspace 로컬 용어와 정책 바인딩 |
| `02.architecture/01.descriptions/` | workspace 구조 설명(WS-AD-0001 agent governance, WS-AD-0002 문서 생명주기) |
| `02.architecture/02.decisions/` | workspace 구조 결정(WS-ADR-0001~0009) |
| [`03.process/0006-sdlc.md`](03.process/0006-sdlc.md) | 요구에서 인수까지의 공통 수명주기 |
| [`03.process/0003-documentation-protocol.md`](03.process/0003-documentation-protocol.md) | 문서 권위, 언어, 링크, 은퇴 |
| [`03.process/0001-document-relations.md`](03.process/0001-document-relations.md) | 문서 종류별 참조 방향과 임시 산출물 참조 금지 |
| [`03.process/0002-document-versioning.md`](03.process/0002-document-versioning.md) | 문서 버전 문법과 판정 |
| [`03.process/0004-git-workflow.md`](03.process/0004-git-workflow.md) | 브랜치, 커밋, 통합 |
| [`03.process/0005-github-governance.md`](03.process/0005-github-governance.md) | 저장소 보호와 GitHub 운영 |
| [`04.quality/0001-approval-boundaries.md`](04.quality/0001-approval-boundaries.md) | 사람·agent 공통 승인 범위, task당 질문 예산과 보호 표면 |
| [`04.quality/0002-quality-standards.md`](04.quality/0002-quality-standards.md) | 품질 기준, 위험별 리뷰, 포맷·린트 소유권 |
| [`04.quality/0003-task-checklists.md`](04.quality/0003-task-checklists.md) | 시작·완료 점검 |
| [`04.quality/0004-validation-routing.md`](04.quality/0004-validation-routing.md) | 변경 단위별 검사 경로와 단계·빈도, 관측 비용과 readiness lane |
| [`05.environment/0001-onboarding.md`](05.environment/0001-onboarding.md) | active `ws-environment-spec` Guide: 개발 환경 준비와 첫 점검, 환경 경계, provider 세션과 host 기능 |
| [`06.maintenance/0003-shared-memory.md`](06.maintenance/0003-shared-memory.md) | 공유 메모리 저장소 운영과 수명 |
| [`06.maintenance/0002-session-observability.md`](06.maintenance/0002-session-observability.md) | 세션 수집·비식별화·보존·분석 |
| [`06.maintenance/0004-task-execution.md`](06.maintenance/0004-task-execution.md) | 작업시간 예측, WBS/DAG, subagent 배치와 취소 절차 |
| [`06.maintenance/0001-harness-maintenance.md`](06.maintenance/0001-harness-maintenance.md) | active `ws-maintenance-guide` Guide: agent 도구 유지보수와 등록된 harness script의 문서 소유자 |

표에는 현재 실존하는 책임 문서만 링크합니다. 새 책임 문서가 생기면 해당 분류의 행으로
안내하고, 규칙과 절차 본문은 이 README에 복제하지 않습니다.

제품 운영 정보는 [Stage 05](../05.operations/README.md)가 소유합니다. 공통 용어와 agent·provider 의미는
[Repository Vocabulary](../../.agents/knowledge/glossary.md)가 소유합니다.

##### Owners

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 검토합니다.

#### Usage

##### Entry Points

[bootstrap](../../.agents/governance/bootstrap.md)이 읽기 순서를 정하고, 각 Stage
문서와 [agent governance](../../.agents/README.md)가 이 정책을 소비합니다. 같은
의미를 다른 계층에 복제하지 않습니다.
두 Guide의 공통 source와 정확한 경로 분류는 [Stage 99 Registry](../99.templates/registry.json)가
소유합니다. 문서 채택은 도구 실행 권한이나 runtime·사용자 인수를 대신하지 않습니다.

##### Checks

정책 변경은 해당 Spec Package Task에 증거를 남기고 문서 metadata, 링크, agent
governance contract 검사를 통과해야 합니다.

## 적용과 확인

### 적용 방법

아래 역할 본문의 절차나 탐색 순서에 따라 사용합니다.

### 확인 기준

해당 문서에 선언된 확인 기준과 한계만 적용하며 실행·검증·인수를 구분합니다.

## 관계와 출처

### 관련 문서

현재 소유자와 의존 문서의 연결은 아래 역할 본문의 링크가 소유합니다.

### 외부 근거

외부 출처와 적용 한계는 아래 역할 본문에 선언된 범위이며 권한을 부여하지 않습니다.
