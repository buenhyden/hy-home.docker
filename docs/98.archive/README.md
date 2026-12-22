---
title: "98.archive"
version: "4.1.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "archive"
---

# 98.archive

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

Stage 98은 활성 스테이지를 떠난 문서의 처분 체계를 정의합니다. 감사·보안 근거가
필요한 공식 폐기 지속 문서만 읽기 전용으로 보관하며, 각 문서는 폐기 lifecycle 값과
`archived_at`, `archive_reason`, `superseded_by`를 가집니다. Stage 02·03 임시 산출물과
`.workspace/` 자료는 보관하지 않으며, 각 소유 정책의 조건(Stage 03 package는 제거 승인)을
갖춘 뒤 삭제합니다. 지금은 이 `README.md`만 있습니다.

활성 스테이지에서 문서를 없앨 때는 그 내용을 현재 소유자(agent governance, Stage 01,
02, 05) 문서에 요약하고 원본을 삭제합니다. 남길 내용은 현재 소유자 문서가 가지며
Git 이력은 복구 근거가 아닙니다(2026-12-16 P17에서 관리 이력을 새 계보로 초기화했습니다). 폐기된 번호는 [Stage 99 Registry](../99.templates/registry.json)의
`identity_spaces.*.reserved_history`가 보관해 다시 쓰이지 않게 합니다.

처분 정책은 [문서 보존 및 은퇴 정책](../00.workspace/03.process/0003-documentation-protocol.md)이
소유합니다. 이 README는 탐색과 체계 설명만 맡습니다.

###### Audience
<!-- core-payload-level:4 -->

운영자, 리뷰어, AI agent가 "이 문서는 왜 사라졌는가"를 조회할 때 사용합니다. 답은
요약을 받은 현재 소유자 문서에 있습니다.

###### Inputs and Outputs
<!-- core-payload-level:4 -->

- 소유: Stage 98의 처분 분류와 폴더 체계 설명
- Stage 98 문서는 문서 metadata 검사가 보관 필드(`archived_at`, `archive_reason`,
  `superseded_by`)와 폐기 lifecycle 값을 확인하고, corpus lifecycle의 occupancy 검사가
  임시 산출물의 보관을 거절합니다. 이 README는 다른 README와 같은 문서 검사를 받습니다.

##### Excluded Responsibilities

- 비소유: 처분 정책, 경로와 profile 계약, 폐기 번호 목록

#### Current Contents

##### Paths

###### Current Items
<!-- core-payload-level:4 -->

| Path | Purpose |
| --- | --- |
| `README.md` | 처분 체계 설명 |

처분 분류는 다음과 같습니다. 이 분류는 설명일 뿐이며, 대응하는 Registry profile이나
template은 없습니다. 보관 문서가 없으므로 각 폴더는 지금 존재하지 않습니다.

| 분류 | 뜻 |
| --- | --- |
| `completed/` | 끝나서 반영된 작업 |
| `superseded/` | 새 현재 권위가 대체한 내용 |
| `retired/` | 후속 없이 철회된 규칙이나 범위 |
| `resolved/` | 종료된 Incident와 게시된 Postmortem |
| `tombstones/` | 은퇴한 route의 기록 |
| `migrations/` | 대규모 이동의 기록 |

```text
98.archive/
└── README.md
```

###### Classification
<!-- core-payload-level:4 -->

Stage 98의 보관 문서는 활성 문서가 아니며 현재 규범으로 참조하지 않습니다. 삭제된 문서에서 남길 내용은 현재 소유자 문서가 가집니다.

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`입니다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않습니다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [REQ-0017 문서 보존 및 은퇴](../01.requirements/0017-document-retention-and-retirement.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [문서 보존 및 은퇴 정책](../00.workspace/03.process/0003-documentation-protocol.md)
- [WS-AD-0002 문서 Lifecycle 거버넌스](../00.workspace/02.architecture/01.descriptions/0002-document-lifecycle-governance.md)
- [README 템플릿](../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Create and Review
<!-- core-payload-level:4 -->

1. 문서를 없애는 변경은 먼저 그 내용을 현재 소유자 문서에 요약합니다.
2. 원본 문서는 삭제합니다. 감사·보안 근거가 필요한 공식 폐기 지속 문서만 보관 필드를 채워 이 스테이지로 옮깁니다.
3. 폐기된 artifact 번호는 Registry의 `reserved_history`에 추가합니다.
4. Git 이력을 복구 경로로 쓰지 않습니다. 필요한 내용은 삭제 전에 현재 소유자 문서로 옮깁니다.

###### Transition and Exit
<!-- core-payload-level:4 -->

활성 stage에서 문서를 없앨 때는 내용을 현재 소유자 문서에 요약하고 원본을 삭제하며, 폐기된 번호는 Registry `reserved_history`가 보관합니다.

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
