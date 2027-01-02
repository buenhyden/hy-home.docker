---
title: "Task Checklists"
version: "3.0.4"
type: "governance/workspace-quality-standard"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-QUA-0003"
---

# Task Checklists

## Purpose and Scope

### Objective

저장소 상태를 변경하기 전후로 범위, 구현 증거 및 완료 조건을 점검합니다.

### Authority

이 정책은 [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence) 아래에서 편집 전·작업 중·완료 전 Task 체크리스트의 정본 소유자입니다.

### Applies To

승인된 저장소 편집, 진행 중인 구현 및 완료 증거 기록에 적용합니다.

## 품질 속성과 위험 등급

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| TASK-CHECKLISTS-R1 | Before editing repository state | Required: confirm the approved objective, editable paths, protected surfaces and exclusions | none | none |
| TASK-CHECKLISTS-R2 | Before editing repository state | Required: load only the Requirement, Architecture, Spec, Plan, Task, policy and skill sources that currently own the changed subject, not every one for every task | none | none |
| TASK-CHECKLISTS-R3 | Before editing repository state | Required: bind high-risk policy, runtime, CI, template, secret, remote, model and provider changes to explicit approval, validation and recovery | none | none |
| TASK-CHECKLISTS-R4 | Before editing repository state | Required: define acceptance checks | none | none |
| TASK-CHECKLISTS-R5 | Before editing repository state | Required: inspect the shared worktree | none | none |
| TASK-CHECKLISTS-R6 | During work | Required: keep changes traceable to the approved Plan Task | none | none |
| TASK-CHECKLISTS-R7 | During work | Required: keep canonical sources separate from generated provider projections | none | none |
| TASK-CHECKLISTS-R8 | During work | Required: preserve secrets and private state | none | none |
| TASK-CHECKLISTS-R9 | Secrets and private state | Required: record metadata only | none | none |
| TASK-CHECKLISTS-R10 | During work | Required: update affected links | none | none |
| TASK-CHECKLISTS-R11 | During work | Required: eliminate conflicting active guidance | none | none |
| TASK-CHECKLISTS-R12 | During work | Required: record actual evidence in the Task | none | the Task |
| TASK-CHECKLISTS-R13 | During work | Forbidden: recording evidence in a second progress or handoff document | none | none |
| TASK-CHECKLISTS-R14 | Missing authority, destructive ambiguity or unexpected scope | Required: stop | none | none |
| TASK-CHECKLISTS-R15 | Always | Forbidden: restating Git, QA or cleanup policy in a checklist; the item links its owner | none | none |
| TASK-CHECKLISTS-R16 | Always | Forbidden: adding a separate approval ledger or a new mandatory report through a checklist | none | none |

### Before Editing

- [ ] 승인된 목표, 편집 가능 경로, 보호 표면 및 제외 범위를 확인합니다.
- [ ] 변경 대상 주제를 소유하는 Requirement, Architecture, Spec, Plan, Task, 정책 및 스킬만 선별 로딩합니다.
- [ ] 고위험 정책·런타임·CI·템플릿·시크릿·원격·모델·공급자 변경은 명시적 승인, 검증 및 복구 경로에 바인딩합니다.
- [ ] 수용 검사 항목을 정의하고 공유 워크트리 상태를 점검합니다.

### During Work

- [ ] 모든 변경을 승인된 Plan Task에 추적 가능하게 유지합니다.
- [ ] 정본 소스와 생성된 공급자 투영(projection)을 엄격히 분리합니다.
- [ ] 시크릿과 비공개 상태를 보호하고 메타데이터만 기록합니다.
- [ ] 영향받는 링크를 갱신하고 상충하는 현행 안내 문구를 제거합니다.
- [ ] 실제 증거는 별도 진행 문서가 아니라 현재 Task에 기록합니다.
- [ ] 권한 누락, 파괴적 모호성 또는 예기치 않은 범위 이탈 시 즉시 중단합니다.
- [ ] Git·QA·정리 정책을 체크리스트에 중복 복제하지 않고 소유 문서로 링크하며 별도 승인 원장을 추가하지 않습니다.

## 단계별 검증 매트릭스 (Commit · Push · PR · Merge)

### Before Completion

- [ ] 변경 단위와 Git 단계에 대해 [Validation routing](0004-validation-routing.md)이 선택하는 검사를 실행합니다(규칙·예산은 중복 기술하지 않음).
- [ ] 변경된 각 권한 표면에 대한 집중 테스트와 검증기를 실행합니다.
- [ ] 입력이 바뀐 등록 투영 파일은 등록된 렌더러로 재생성하고 바이트 일치(`--check` drift 0)를 확인합니다.
- [ ] `git diff --check`, `git status` 및 Task 소유 diff를 점검합니다.
- [ ] 통과(PASS), 실패(FAIL), 기준선 부채, 생략 검사, 복구 및 리뷰 결과를 구분해 기록합니다.
- [ ] 최종 기준 수용을 기록합니다. Stage 03 패키지는 [삭제 리뷰 준비 완료](../03.process/0006-sdlc.md#sequence) 상태가 된 뒤 대기할 수 있으며, 취소된 기준이 잔여 Spec 수용 증거를 면제하지 않습니다([SDLC](../03.process/0006-sdlc.md#sequence)).
- [ ] 은퇴 문서를 삭제하기 전 [retirement preconditions](../03.process/0003-documentation-protocol.md#retirement-preconditions)를 충족하고 Stage 03 패키지는 [SDLC](../03.process/0006-sdlc.md#sequence) 허용 절차에 따라 삭제합니다.
- [ ] 리뷰가 점검한 워크트리·인덱스·커밋을 구분하고 누락 이력이나 미지원 체크아웃 변환은 성공으로 보고하지 않습니다.
- [ ] 리뷰 소견 해소 후 [Git workflow](../03.process/0004-git-workflow.md#1-commit-standards) 규칙대로 커밋합니다.
- [ ] 작업 종료 시 [harness maintenance](../06.maintenance/0001-harness-maintenance.md#end-of-work-cleanup)에 따라 `.workspace-tmp/`를 포함해 Task 소유 임시 산출물을 완전 삭제합니다.

### Limits

규범 규칙 표의 어떤 항목(Before Editing R1-R5, During Work R6-R14, Checklist scope R15-R16)에도 자동 검사기나 스크립트가 직접 연결되어 있지 않으며, 단계별 검증 매트릭스의 서술은 표 외부에 위치합니다.

## 실패 처리 및 예외 기준

이 정책 자체는 예외를 부여하지 않으며, 별도 승인 작업은 [Approval boundaries](0001-approval-boundaries.md)를 따릅니다.

### Ownership

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 리뷰합니다([approval boundaries](0001-approval-boundaries.md#authorization-source-and-records)).

#### Review Triggers

변경은 Task 증거와 함께 제자리 반영합니다. 관련 문서:

- [Agentic policy](../../../.agents/governance/agentic.md)
- [Approval boundaries](0001-approval-boundaries.md)
- [Git workflow](../03.process/0004-git-workflow.md)
- [Validation routing](0004-validation-routing.md)
- [Postflight checklist](../../../.agents/governance/postflight-checklist.md)
