---
title: "00.workspace"
version: "2.3.11"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
created: "2026-11-18"
layer: "workspace"
---

# 00.workspace

## Responsibility

### Purpose

Stage 00은 사람과 agent가 함께 따르는 작업공간 공통 업무 정책(W 계층)을 담습니다.
프로젝트 책임 지도, SDLC·문서·Git·승인 절차, 품질과 완료 기준이 여기에 있습니다.
환경 준비와 harness 유지보수 절차는 등록된 workspace Guide가 소유합니다.
agent만의 실행 규칙(진입, 역할 선택, 위임, 컨텍스트, 중단)은
[agent governance](../../.agents/README.md)에 남습니다.

소유자가 2026-11-18에 SDD-WOWNER 결정으로 이 위치를 채택했습니다. 책임 계층의 정의는
[Stage 저작 매트릭스](01.project/0002-stage-authoring-matrix.md#responsibility-layers)가
소유합니다.

#### Audience

변경을 계획하거나 검토하는 운영자, 리뷰어, AI agent가 공통 규칙을 찾을 때 읽습니다.

### Excluded Responsibilities

- 비소유: 정책 본문(각 문서가 소유), agent 실행 규칙, hookify 기계 규칙과 native
  바인딩, 문서 경로와 profile 계약(Stage 99)

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [`01.project/0002-stage-authoring-matrix.md`](01.project/0002-stage-authoring-matrix.md) | 책임 계층과 Stage별 소유자 |
| [`01.project/0001-glossary.md`](01.project/0001-glossary.md) | Docker workspace 로컬 용어와 정책 바인딩 |
| `02.architecture/01.descriptions/` | workspace와 구현된 제품의 현재 구조 설명(WS-AD-0001 agent governance, WS-AD-0002 문서 생명주기, WS-AD-0003 CI/CD·품질 게이트, WS-AD-0004 공유 메모리·세션 관측성, WS-AD-0005 작업 실행·병렬 디스패치·Admission, WS-AD-0006 인프라·Compose·공급망, WS-AD-0007 구현된 Docker 플랫폼) |
| `02.architecture/02.decisions/` | workspace와 구현된 제품 구조의 결정(WS-ADR-0001~0009) |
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
| `02.architecture/03.diagrams/` | 이 폴더의 문서에 싣는 그림. 목록은 아래 Diagrams, 관리 기준은 [문서 규약](03.process/0003-documentation-protocol.md#role-specific-authoring)이 소유 |
| [`06.maintenance/0001-harness-maintenance.md`](06.maintenance/0001-harness-maintenance.md) | active `ws-maintenance-guide` Guide: agent 도구 유지보수와 등록된 harness script의 문서 소유자 |

표에는 현재 실존하는 책임 문서만 링크합니다. 새 책임 문서가 생기면 해당 분류의 행으로
안내하고, 규칙과 절차 본문은 이 README에 복제하지 않습니다.

제품 운영 정보는 [Stage 05](../05.operations/README.md)가 소유합니다. 공통 용어와 agent·provider 의미는
[Repository Vocabulary](../../.agents/knowledge/glossary.md)가 소유합니다.

#### Diagrams

원본은 각 문서 안의 Mermaid이고 SVG는 그것으로 그린 결과입니다. 그림을 더하거나 없애는 변경에서 이
표를 함께 고칩니다.

| id | 보여 주는 것 | 문서 | 절 |
| --- | --- | --- | --- |
| `platform-context` | HOME 플랫폼과 바깥 시스템의 경계 | [WS-AD-0007](02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md) | 제어 평면 및 시스템 경계 |
| `n8n-container-topology` | n8n의 컨테이너, 저장소, network | [WS-AD-0007](02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md) | 구성 요소와 인터페이스 |
| `ingress-login-paths` | Traefik 뒤의 두 로그인 경로 | [WS-AD-0007](02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md) | 실행·수명주기 관점 |
| `candidate-gate-flow` | PR에서 main까지의 검사 순서 | [WS-AD-0003](02.architecture/01.descriptions/0003-ci-cd-and-quality-gate-orchestration.md) | 실행·수명주기 관점 |
| `shared-memory-stores` | 공유 메모리 저장소를 쓰고 읽는 프로그램 | [WS-AD-0004](02.architecture/01.descriptions/0004-shared-memory-and-session-observability.md) | 구성 요소와 인터페이스 |
| `dispatch-and-admission` | 작업 배정과 host 자원 예약 | [WS-AD-0005](02.architecture/01.descriptions/0005-managed-execution-and-parallel-dispatch.md) | 구성 요소와 인터페이스 |
| `compose-control-plane` | 인프라의 선언과 그것을 읽는 검사 | [WS-AD-0006](02.architecture/01.descriptions/0006-infrastructure-compose-and-supply-chain.md) | 구성 요소와 인터페이스 |
| `firecrawl-api-image-pipeline` | Firecrawl API 이미지의 빌드 단계 | [WS-AD-0006](02.architecture/01.descriptions/0006-infrastructure-compose-and-supply-chain.md) | 구성 요소와 인터페이스 |
| `document-lifecycle` | 변경 하나의 문서가 생기고 없어지는 순서 | [SDLC](03.process/0006-sdlc.md) | 상태 전이 및 승인 절차 |

### Owners

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 검토합니다.

## Usage

### Entry Points

[bootstrap](../../.agents/governance/bootstrap.md)이 읽기 순서를 정하고, 각 Stage
문서와 [agent governance](../../.agents/README.md)가 이 정책을 소비합니다. 같은
의미를 다른 계층에 복제하지 않습니다.
두 Guide의 공통 source와 정확한 경로 분류는 [Stage 99 Registry](../99.templates/registry.json)가
소유합니다. 문서 채택은 도구 실행 권한이나 runtime·사용자 인수를 대신하지 않습니다.

### Checks

정책 변경은 해당 Spec Package Task에, Spec이 필요 없는 변경이면 변경 설명에 증거를 남기고 문서 metadata, 링크, agent
governance contract 검사를 통과해야 합니다.
