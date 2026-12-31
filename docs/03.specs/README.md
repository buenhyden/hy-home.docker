---
title: "명세 패키지"
version: "2.7.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "specs"
---

# 명세 패키지

## Responsibility

### Purpose

`docs/03.specs`는 범위가 정해진 변경의 명세와 실행 package를 관리합니다.
package마다 Spec이 관찰 가능한 동작과 acceptance를, 필요할 때만 두는 `design.md`가
아직 만들지 않은 구조와 그 이유를, Plan이 구현 순서와 위험을, Task가 실제 실행·검증·검토 증거를 소유합니다. 오래 유지할 구조와
운영 의미는 Stage 00·01·05나 governance의 현재 문서로 승격합니다.

이 README는 현재 package로 가는 길만 안내합니다. package 안의 Spec, Plan,
Task와 그 상태는 각 package가 소유하므로 여기에 옮겨 적지 않습니다.

#### Audience

현재 Spec Package와 Task를 찾는 작성자·검토자·운영자를 대상으로 합니다.

#### Inputs and Outputs

- 포함: 진행 중인 변경, 검증이 끝나 삭제 승인을 기다리는 package의
  Spec·Plan·Task와 Spec이 직접 소유하는 실행 가능한 contract.

### Excluded Responsibilities

- 제외: 운영 절차, 감사·조사 데이터, 이미 삭제된 package의 본문, 이전 경로의
  복제본과 redirect. 운영·참조 자료는 각 Stage의 현재 owner가 소유합니다.
  Registry의 `spec` identity space는 `high_water` 11, `next_number` 12이고
  `reserved_history`에 2, 3, 4, 5, 6, 8이 있습니다. 여섯 package는 완료되어 삭제됐고(2·3: 2026-12-21, 4·5·6: 2026-12-26, 8: 2026-12-30) 번호는 다시 쓰지 않습니다.

## Current Contents

### Paths

현재 Stage 03에는 package 디렉터리가 다섯 개 있습니다.

| Path | Purpose |
| --- | --- |
| [0001-openbao-recovery-gate](./0001-openbao-recovery-gate/) | OpenBao 복구 gate의 Spec·Plan·Task |
| [0007-drive-briefing-rounds](./0007-drive-briefing-rounds/) | Drive 회차 브리핑의 Spec·Plan·Task |
| [0009-study-note-relay](./0009-study-note-relay/) | 학습 노트 중계의 Spec·Plan·Task |
| [0010-template-feedback](./0010-template-feedback/) | 템플릿 개선 보고의 Spec·Plan·Task |
| [0011-process-standards](./0011-process-standards/) | 설계 위치와 SDLC 점검 답의 Spec·설계·Plan·Task |

#### Current Items

package 하나가 직접 하위 디렉터리 하나입니다. 디렉터리 이름은
`<4자리 번호>-<slug>`이며 package 안의 파일 경로와 역할은
[Stage 99 Registry](../99.templates/registry.json)가 소유합니다.
`tests.md`와 단수형 `task.md`는 package 역할이 아닙니다.

#### 현재 package

첫 package `0001`은 Registry `package_generations.first_package`가 1이므로
lifecycle generation 8의 Spec·Plan·Task 양식으로 씁니다. package를 만들면 아래 표에
행을 추가합니다.

| ID | Package | 목적 |
| --- | --- | --- |
| SPEC-0001 | [OpenBao 복구 gate](./0001-openbao-recovery-gate/) | HOME cold boot, 실제 snapshot 복원과 경과 시간, 장소 A 값만으로 한 R2 복원, 자연 audit 회전과 용량 추세, cold boot 뒤 첫 backup의 snapshot 성공을 검증 |
| SPEC-0007 | [Drive 회차 브리핑](./0007-drive-briefing-rounds/) | Google 스프레드시트 트래커의 새 수집 회차를 메일과 Telegram으로 알리고, 빠진 정시 회차를 경고 |
| SPEC-0009 | [학습 노트 중계](./0009-study-note-relay/) | 학습 트래커 네 개의 노트 목록이 가리키는 문서를 Blog-data Gateway의 학습 노트 대기열로 넘김 |
| SPEC-0010 | [템플릿 개선 보고](./0010-template-feedback/) | 소유자가 켠 동안 매주 템플릿과 공유하는 구조의 개선을 찾아, 승인받은 글만 템플릿 저장소의 issue로 등록 |
| SPEC-0011 | [설계 위치와 SDLC 점검 답](./0011-process-standards/) | 설계를 Spec Package로 옮기고 `docs/02.architecture`를 없애며, 점검에서 남은 여섯 항목에 답을 정함 |

package가 removal review 준비 상태인지는 [SDLC](../00.workspace/03.process/0006-sdlc.md#sequence)
규칙대로 읽을 때 계산하며 표나 frontmatter에 적지 않습니다. 새 lifecycle
상태도, 처분 승인도 아닙니다.

#### 역할 계약

| 역할 | 책임 |
| --- | --- |
| Spec | 범위가 정해진 관찰 가능한 동작, 범위, 실패 모드, acceptance 계약 |
| Design | 필요할 때만 두는 `design.md`: 아직 만들지 않은 구조, 품질 시나리오와 `DEC` 결정 |
| Plan | 승인된 실행 순서, 위험, rollback, 완료 기준 |
| Task | 실제 작업 기록, 명령 결과, 검토, commit, 이연 증거 |
| Contract | Spec이 소유하는 등록된 실행 가능 인터페이스 |

### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`입니다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않습니다.

## Usage

### Entry Points

- [Requirements](../01.requirements/README.md)
- [작업 공간 구조와 결정](../00.workspace/README.md)
- [Operations](../05.operations/README.md)

#### Policy and Templates

- [에이전트 작업 규칙](AGENTS.md)
- [Stage authoring matrix](../00.workspace/01.project/0002-stage-authoring-matrix.md)
- [Document Registry](../99.templates/registry.json)
- [문서 작성 계약](../00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd): README와 AGENTS.md의 역할 구분
- [README 템플릿](../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

### Checks

#### Authoring Flow

1. 관련 Requirement와 Stage 00의 Architecture Description, ADR을 먼저 읽습니다.
2. 등록된 Spec template으로 `spec.md`를 만들거나 고치고, Goal 아래 `#### Design`에 답합니다.
   설계가 [필요하면](../00.workspace/03.process/0003-documentation-protocol.md#design-of-a-spec-package)
   Design template으로 `design.md`를 추가합니다.
3. 승인된 변경에만 Plan과 번호가 붙은 Task를 추가합니다.
4. 실제 작업은 현재 Task에만 기록합니다.
5. acceptance 대응과 승격 기록은 현재 Task에 남기고 Stage 00·01·05나 governance의 오래
   유지할 갱신을 연결하거나 갱신이 필요 없는 이유를 적습니다.
6. metadata, lifecycle, 링크, 구현 정합성, 등록된 gate profile을 검증합니다.
7. 승격과 acceptance 검증으로 package가 removal review 준비 상태가 되고 삭제가
   승인되면, 현재 문서가 여전히 기대는 의미를 Stage 00·01·05나 governance owner에 요약한 뒤 package를
   삭제하고 Spec 번호를
   `reserved_history`에 추가합니다. clarify, analyze, 구현, 검증 순서는
   [SDLC](../00.workspace/03.process/0006-sdlc.md)를 따릅니다.

#### Package 수명주기

- 현재 Requirement와 Stage 00의 구조가 변경 범위를 이미 다루면 그대로
  재사용합니다.
- Spec·Plan·Task의 정확한 상태와 전이는 Registry가 소유합니다.
- 완료 전에 acceptance와 실제 검증 결과를 연결하고 오래 유지할 의미를 현재
  Stage 00·01·05나 governance owner로 승격합니다. 승격 계획은 Plan의 `Promotion Map`,
  승격 영수증은 현재 Task `Handoff`의 `Promotion Receipt`에 기록합니다.
- Spec·설계·Plan 상태는 승인 권한만 기록합니다. 실행 상태는 Task가, 수용 판정은
  Task의 `Criterion Acceptance` 표가 소유합니다.
- removal review 준비가 되고 삭제가 승인된 package는 삭제합니다. 준비 상태는
  모든 criterion이 accepted 또는 `not-required`이고 Promotion Map이 지정한 각
  대상 문서가 Promotion Receipt에 있거나 갱신 불필요 사유가 있는 상태입니다.
  완료 package를 지우라는 사용자 지시가 그 묶음의 승인이며, 삭제하는 Task가
  승인과 package별 criterion 상태를 기록합니다. Spec 번호는 Registry
  `reserved_history`에 추가하고, 현재 문서의 링크는 일반 텍스트로 바꿉니다.
  하나라도 terminal이 아닌 Task가 있으면 package와 그 완료된 Task는 남깁니다.
  Stage 98로 옮기지 않습니다.
- terminal Task 본문은 package가 남아 있는 동안 고치지 않습니다. 그 본문이
  나중에 삭제된 package를 가리키는 링크는 고치지 않으며, 링크 검사는 번호가
  예약된 package를 향한 그런 링크만 허용합니다.
- 철회와 완료의 처분 기록은
  [문서 보존 정책](../00.workspace/03.process/0003-documentation-protocol.md#document-retention-and-retirement)을
  따릅니다.
