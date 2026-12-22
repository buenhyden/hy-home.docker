---
title: "Architecture Descriptions"
version: "2.2.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "architecture"
---

# Architecture Descriptions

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

`docs/02.architecture/01.descriptions`는 시스템 또는 관심사별 현재 아키텍처를
설명한다. 각 문서는 이해관계자와 경계, 구성 요소, runtime과 배포 view,
품질 속성·위험·발전 방향, 관련 Requirement·ADR·Spec·Operations 문서를
기록한다.

###### Audience
<!-- core-payload-level:4 -->

- System Architects
- Developers
- Operators

###### Inputs and Outputs
<!-- core-payload-level:4 -->

이 디렉터리는 개발 중인 Description을 보유한다. Description은 구현
계획이나 운영 절차를 소유하지 않고 실제로 연결된 Requirement Package, ADR, Spec과
Operations 문서의 역할을 대체하지 않는다. 개수는 유지 기준이 아니므로 아래
Current Inventory와 실제 파일 목록이 권위이다.

##### Excluded Responsibilities

Description은 구현 계획이나 운영 절차를 소유하지 않고, 실제로 연결된 Requirement Package, ADR, Spec과 Operations 문서의 역할을 대체하지 않는다.

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| [0001-gateway-architecture.md](0001-gateway-architecture.md) | Gateway Tier Architecture Description |
| [0002-auth-architecture.md](0002-auth-architecture.md) | 02-Auth Architecture Description |
| [0003-security-architecture.md](0003-security-architecture.md) | Security Tier Architecture Description |
| [0004-data-architecture.md](0004-data-architecture.md) | Data Tier (04-data) Architecture Description |
| [0005-messaging-architecture.md](0005-messaging-architecture.md) | Messaging Architecture Description |
| [0006-observability-architecture.md](0006-observability-architecture.md) | Observability Architecture Description |
| [0007-workflow-architecture.md](0007-workflow-architecture.md) | Workflow Tier (07-workflow) Architecture Description |
| [0008-ai-architecture.md](0008-ai-architecture.md) | AI Infrastructure Architecture Description |
| [0009-tooling-architecture.md](0009-tooling-architecture.md) | Platform Operations and Software Verification Architecture Description |
| [0010-communication-architecture.md](0010-communication-architecture.md) | Communication Tier Architecture Description |
| [0011-laboratory-architecture.md](0011-laboratory-architecture.md) | Administration and Experimentation Architecture Description |
| [0012-data-analytics-architecture.md](0012-data-analytics-architecture.md) | Analytics Tier Architecture Description |
| [0013-open-webui-architecture.md](0013-open-webui-architecture.md) | Open WebUI Architecture Description |
| [0014-security-optimization-hardening-architecture.md](0014-security-optimization-hardening-architecture.md) | Security Optimization and Hardening Architecture |
| [0015-data-optimization-hardening-architecture.md](0015-data-optimization-hardening-architecture.md) | Data Optimization and Hardening Architecture |
| [0016-messaging-optimization-hardening-architecture.md](0016-messaging-optimization-hardening-architecture.md) | 05-Messaging Optimization Hardening Architecture Description |
| [0017-observability-optimization-hardening-architecture.md](0017-observability-optimization-hardening-architecture.md) | 06-Observability Optimization Hardening Architecture Description |
| [0018-workflow-optimization-hardening-architecture.md](0018-workflow-optimization-hardening-architecture.md) | 07-Workflow Optimization Hardening Architecture Description |
| [0019-ai-optimization-hardening-architecture.md](0019-ai-optimization-hardening-architecture.md) | 08-AI Optimization Hardening Architecture Description |
| [0020-tooling-optimization-hardening-architecture.md](0020-tooling-optimization-hardening-architecture.md) | Platform Operations and Quality Optimization Hardening Architecture Description |
| [0021-laboratory-optimization-hardening-architecture.md](0021-laboratory-optimization-hardening-architecture.md) | Admin and Experiment Tools Hardening Architecture Description |
| [0022-standardize-infra-net.md](0022-standardize-infra-net.md) | Compose Network Segmentation Architecture Description |
| [0023-operational-readiness-closure.md](0023-operational-readiness-closure.md) | Operational Readiness Closure Architecture |
| [0024-home-development-host.md](0024-home-development-host.md) | Home and Development Host Architecture |
| [0025-experience-architecture.md](0025-experience-architecture.md) | Experience Tier Architecture Description |

###### Current Items
<!-- core-payload-level:4 -->

```text
docs/02.architecture/01.descriptions/
├── 0001-gateway-architecture.md
├── 0002-auth-architecture.md
├── ...
├── 0023-operational-readiness-closure.md
├── 0024-home-development-host.md
├── 0025-experience-architecture.md
└── README.md
```

###### Current Inventory
<!-- core-payload-level:4 -->

`PROD-AD-0001`부터 `PROD-AD-0013`은 기본 tier와 서비스, `PROD-AD-0014`부터 `PROD-AD-0021`는
각 tier의 hardening, `PROD-AD-0022` 이후는 network와 cross-cutting 아키텍처이다.

| ID | 제목 | 상태 |
| --- | --- | --- |
| [`PROD-AD-0001`](0001-gateway-architecture.md) | Gateway Tier Architecture Description | `approved` |
| [`PROD-AD-0002`](0002-auth-architecture.md) | 02-Auth Architecture Description | `approved` |
| [`PROD-AD-0003`](0003-security-architecture.md) | Security Tier Architecture Description | `approved` |
| [`PROD-AD-0004`](0004-data-architecture.md) | Data Tier (04-data) Architecture Description | `approved` |
| [`PROD-AD-0005`](0005-messaging-architecture.md) | Messaging Architecture Description | `approved` |
| [`PROD-AD-0006`](0006-observability-architecture.md) | Observability Architecture Description | `approved` |
| [`PROD-AD-0007`](0007-workflow-architecture.md) | Workflow Tier (07-workflow) Architecture Description | `approved` |
| [`PROD-AD-0008`](0008-ai-architecture.md) | AI Infrastructure Architecture Description | `approved` |
| [`PROD-AD-0009`](0009-tooling-architecture.md) | Platform Operations and Software Verification Architecture Description | `approved` |
| [`PROD-AD-0010`](0010-communication-architecture.md) | Communication Tier Architecture Description | `approved` |
| [`PROD-AD-0011`](0011-laboratory-architecture.md) | Administration and Experimentation Architecture Description | `approved` |
| [`PROD-AD-0012`](0012-data-analytics-architecture.md) | Analytics Tier Architecture Description | `approved` |
| [`PROD-AD-0013`](0013-open-webui-architecture.md) | Open WebUI Architecture Description | `approved` |
| [`PROD-AD-0014`](0014-security-optimization-hardening-architecture.md) | Security Optimization and Hardening Architecture | `approved` |
| [`PROD-AD-0015`](0015-data-optimization-hardening-architecture.md) | Data Optimization and Hardening Architecture | `approved` |
| [`PROD-AD-0016`](0016-messaging-optimization-hardening-architecture.md) | 05-Messaging Optimization Hardening Architecture Description | `approved` |
| [`PROD-AD-0017`](0017-observability-optimization-hardening-architecture.md) | 06-Observability Optimization Hardening Architecture Description | `approved` |
| [`PROD-AD-0018`](0018-workflow-optimization-hardening-architecture.md) | 07-Workflow Optimization Hardening Architecture Description | `approved` |
| [`PROD-AD-0019`](0019-ai-optimization-hardening-architecture.md) | 08-AI Optimization Hardening Architecture Description | `approved` |
| [`PROD-AD-0020`](0020-tooling-optimization-hardening-architecture.md) | Platform Operations and Quality Optimization Hardening Architecture Description | `approved` |
| [`PROD-AD-0021`](0021-laboratory-optimization-hardening-architecture.md) | Admin and Experiment Tools Hardening Architecture Description | `approved` |
| [`PROD-AD-0022`](0022-standardize-infra-net.md) | Compose Network Segmentation Architecture Description | `approved` |
| [`PROD-AD-0023`](0023-operational-readiness-closure.md) | Operational Readiness Closure Architecture | `approved` |
| [`PROD-AD-0024`](0024-home-development-host.md) | Home and Development Host Architecture | `approved` |
| [`PROD-AD-0025`](0025-experience-architecture.md) | Experience Tier Architecture Description | `approved` |

이 Stage의 Description과 ADR은 개발 중의 임시 산출물이며 영구 정본이나 역사 보존
기록이 아니다. 현재 사실은 승격된 durable 소유자(`docs/00.workspace/`, Stage 05 운영
문서와 실제 구현)가 소유한다. 승격이 끝난 member는 남길 내용을 현재 소유자에 요약한
뒤 삭제하고 이 README에서 링크를 지운다. 새 작업은 최종 새 번호 체계의 1번부터
시작한다. `accepted`·`approved` 같은 상태 표기만으로 살아 있는 의무가 완료되지 않는다.

###### C4 and arc42 Placement
<!-- core-payload-level:4 -->

C4와 arc42의 비례적 적용 원칙과 diagram 품질 기준은
[공통 Agent 거버넌스 작성 정책](../../00.workspace/03.process/0003-documentation-protocol.md#role-specific-authoring)이
소유한다. 템플릿의 `Context and Boundaries`, `Structure`의 `Building Blocks`와
`Interfaces`, `Runtime Behavior`의 `Normal Flow`와 `Failure and Recovery`,
`Quality Scenarios`의 `Scenarios`와 `Trade-offs`에 해당 내용을 배치한다.
빈 framework section이나 병렬 문서를 만들지 않으며 선택·대안·근거는 ADR이
소유한다.

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`이다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않는다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [Architecture](../README.md)
- [Product Requirements](../../01.requirements/README.md)
- [Architecture Decisions](../02.decisions/README.md)
- [Specifications](../../03.specs/README.md)
- [Operations](../../05.operations/README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [에이전트 작업 규칙](../AGENTS.md)
- [Product Architecture Description Template](../../99.templates/02.templates/02.architecture/product-architecture-description.template.md)
- [문서 작성 계약](../../00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd): README와 AGENTS.md의 역할 구분
- [README 템플릿](../../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Authoring Flow
<!-- core-payload-level:4 -->

1. 상위 [Requirement Package](../../01.requirements/README.md)를 확인한다.
2. 같은 system, tier 또는 concern을 설명하는 문서가 있는지 확인한다.
3. 새 문서는
   [`product-architecture-description.template.md`](../../99.templates/02.templates/02.architecture/product-architecture-description.template.md)를 사용하고
   `PROD-AD-####` 식별자를 쓴다.
4. 현재 구현과 저장소 사실만 설명하고 확인되지 않은 runtime 구조를 만들지
   않는다.
5. material choice는 [ADR](../02.decisions/README.md)에 기록한다.

###### Documentation Standards
<!-- core-payload-level:4 -->

- `<4-digit-id>-<slug>.md`, `artifact_id: PROD-AD-<4-digit-id>`,
  `type: sdlc/architecture-description`을 일치시킨다.
- `parent_ids`는 실제 상위 Requirement Package의 `REQ-####` ID만 포함한다.
- 관련 결정과 구현 명세가 존재하면 typed link로 연결한다.
- Description은 selection rationale나 실행 절차를 복제하지 않는다.

###### Transition and Exit
<!-- core-payload-level:4 -->

Architecture Description은 draft → in-review → approved로 전이하며 approved에서 in-review로 돌아갈 수 있다. 승격이 끝났거나 더 이상 현재 구조를 설명하지 않는 문서는 내용을 현재 소유자에 요약하고 삭제하며 번호를 Registry `reserved_history`에 추가한다.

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
