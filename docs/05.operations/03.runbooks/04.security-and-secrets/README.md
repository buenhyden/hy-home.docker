---
title: "보안과 비밀값 런북"
version: "1.0.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-20"
layer: "operations"
---

# 보안과 비밀값 런북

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

보안과 비밀값의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

###### Inputs and Outputs
<!-- core-payload-level:4 -->

이 폴더는 아래 문서의 런북 역할만 소유한다. 구현과 운영 결과는 각 소유 문서와 Task에서 확인한다.

##### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| `0085-openbao.md` | OpenBao 상태 점검, 기동·중지, initial bootstrap, 사람 로그인과 root 복구, break-glass, 복구 |
| `0103-openbao-renderer-delivery.md` | renderer SecretID wrapping 전달과 Agent 재시작 |
| `0104-openbao-metrics-credential.md` | Prometheus `sys/metrics` token 발급·검증·회전·폐기 |
| `0105-openbao-maintenance-window.md` | 업그레이드·정책 변경용 W0–W8·Finish, TLS·audit gate, 1인 custody |
| `0106-openbao-consumer-catalog.md` | P06 소비자 이관 운영 경계와 P02 secret catalog 점검 |

###### Current Items
<!-- core-payload-level:4 -->

| 문서 | 식별자 | 한 줄 역할 |
| --- | --- | --- |
| [OpenBao Runbook](0085-openbao.md) | `RUN-0085` | OpenBao 상태 점검, 기동·중지, initial bootstrap, 사람 로그인과 root 복구, break-glass, 복구 |
| [OpenBao Renderer SecretID Delivery](0103-openbao-renderer-delivery.md) | `RUN-0103` | renderer SecretID wrapping 전달과 Agent 재시작 |
| [OpenBao Prometheus Metrics Credential](0104-openbao-metrics-credential.md) | `RUN-0104` | Prometheus `sys/metrics` token 발급·검증·회전·폐기 |
| [OpenBao Maintenance Window](0105-openbao-maintenance-window.md) | `RUN-0105` | 업그레이드·정책 변경용 W0–W8·Finish, TLS·audit gate, 1인 custody |
| [OpenBao Consumer Migration and Secret Catalog](0106-openbao-consumer-catalog.md) | `RUN-0106` | P06 소비자 이관 운영 경계와 P02 secret catalog 점검 |

###### Classification
<!-- core-payload-level:4 -->

이 폴더의 문서는 모두 런북 역할이며 `RUN-NNNN` 식별자를 쓴다. 같은 subject의 다른 역할 문서는 있는 경우 같은 번호와 slug로 다른 역할 폴더에 있다.

##### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [문서 작성 계약](../../../00.workspace/03.process/0003-documentation-protocol.md)
- [README 템플릿](../../../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Create and Review
<!-- core-payload-level:4 -->

1. 식별자와 문서 제목으로 대상을 고른다.
2. 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.
3. 변경 시 원래 식별자와 생성일을 보존하고 이 목록과 현재 링크를 함께 갱신한다.
4. 문서 경로·메타데이터·링크·운영 카탈로그 검사와 소유 Task의 실제 검증 결과를 확인한다.

###### Transition and Exit
<!-- core-payload-level:4 -->

문서는 `operational-policy` 수명주기(draft, in-review, active, deprecated, superseded, retired)를 따른다. superseded 또는 retired에 이른 문서는 [은퇴 전제 조건](../../../00.workspace/03.process/0003-documentation-protocol.md#retirement-preconditions)을 모두 충족할 때에만 남아야 할 내용을 소유 문서에 요약한 뒤 삭제하고, 번호를 Registry `reserved_history`에 추가하며, 이 목록의 행과 링크를 같은 변경에서 제거한다.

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
