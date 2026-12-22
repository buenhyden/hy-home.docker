---
title: "Documentation Space"
version: "2.0.4"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
---

# docs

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

`docs/`는 shared harness-engineering and agent-first engineering 목적에 맞춰 프로젝트의 요구사항, 아키텍처, 결정 사항, 기술 명세, 실행 증거, 운영 지식을 통합 관리하는 표준 공간입니다. 활성 문서는 허용된 taxonomy 안에서만 관리하며, 검증 스크립트가 이 계약을 강제합니다.

현재 문서 흐름은 `01.requirements -> 02.architecture -> 03.specs -> 05.operations`입니다. Plan과 Task는 별도 stage가 아니라 소유 패키지 안의 `03.specs/{number:4}-{slug}/plan.md`와 `03.specs/{number:4}-{slug}/01.tasks/`에 함께 놓입니다. 보조 문서 공간으로 `90.references`, `98.archive`, `99.templates`를 사용합니다. 공통 Agent 거버넌스는 문서 stage 밖의 [`.agents/`](../.agents/README.md)가 소유합니다.

###### Audience
<!-- core-payload-level:4 -->

이 README의 주요 독자:

- Developers
- Operators
- Documentation Writers

###### In Scope
<!-- core-payload-level:4 -->

- 공식 stage 문서 taxonomy와 작성 원칙
- 문서 유형별 템플릿 매핑
- 문서 추적성, 검증, README 작성 기준
- Agent governance와 사람 대상 문서의 경계

##### Excluded Responsibilities

###### Out of Scope
<!-- core-payload-level:4 -->

- Docker Compose runtime 설정 원문
- secret 값, credential, token, 인증서 원문
- 임시 scratch 문서나 비표준 active stage 폴더
- 개별 서비스의 상세 운영 절차 본문

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| [00.workspace/](00.workspace/README.md) | 사람과 agent가 공유하는 작업공간 정책 |
| [01.requirements/](01.requirements/README.md) | 제품/시스템 요구사항 |
| [02.architecture/](02.architecture/README.md) | 아키텍처 설명과 결정 기록 |
| [03.specs/](03.specs/README.md) | Spec Package: spec, plan, tasks, contracts 동거 |
| [05.operations/](05.operations/README.md) | 운영 가이드, 정책, 런북, 사고 기록 |
| [90.references/](90.references/README.md) | 외부 조사·감사·참고 데이터의 보조 증거 |
| `98.archive/` | 처분 체계 설명만 담음(기록 없음) |
| [99.templates/](99.templates/README.md) | stage 문서 작성을 위한 표준 템플릿 |

###### Current Items
<!-- core-payload-level:4 -->

```text
docs/
├── 00.workspace/               # 사람과 agent가 공유하는 작업공간 정책
├── 01.requirements/            # 제품/시스템 요구사항
├── 02.architecture/            # 아키텍처 설명과 결정 기록
├── 03.specs/                   # Spec Package: spec, plan, tasks, contracts 동거
├── 05.operations/              # 운영 가이드, 정책, 런북, 사고 기록
├── 90.references/              # 외부 조사·감사·참고 데이터의 보조 증거
├── 98.archive/                 # 처분 체계 설명만 담음(기록 없음)
├── 99.templates/               # stage 문서 작성을 위한 표준 템플릿
└── README.md                   # 이 파일
```

각 stage 하위의 실제 구조는 그 stage의 README가 소유합니다.

###### Routing
<!-- core-payload-level:4 -->

| 하려는 작업 | 이동할 곳 |
| --- | --- |
| 사용자 가치나 요구사항을 정의 | `01.requirements/` |
| 아키텍처를 설명 | `02.architecture/01.descriptions/` |
| 아키텍처 결정을 기록 | `02.architecture/02.decisions/` |
| 기술 명세를 작성 | `03.specs/####-<slug>/spec.md` |
| 실행 가능한 interface 계약을 선언 | `03.specs/####-<slug>/02.contracts/` |
| 구현 작업을 계획 | `03.specs/####-<slug>/plan.md` |
| Task 증거를 기록 | `03.specs/####-<slug>/01.tasks/` |
| 서비스를 운영하거나 설정 | `05.operations/01.guides/` |
| 운영 통제를 정의 | `05.operations/02.policies/` |
| 복구나 반복 절차를 실행 | `05.operations/03.runbooks/` |
| 사고나 사후 분석을 기록 | `05.operations/04.incidents/<year>/inc-####-<slug>/` |
| LLM 대상 저장소 탐색을 제공 | root `llms.txt`와 각 surface README |
| 삭제된 문서의 내용을 확인 | 후속 01·02 문서의 계보 절(Requirement Package의 `Traceability`, workspace Architecture Description의 `Adoption Boundaries`, product Architecture Description의 `지속 운영 문서 승격 계획`, ADR의 `Authority and Effect`) |

###### Migration Map
<!-- core-payload-level:4 -->

이전 stage 경로의 이관 매핑은 따로 보관하지 않습니다. 현재 경로와 작성 계약은
Stage 99 Registry가 소유합니다.

###### Documentation Contract
<!-- core-payload-level:4 -->

[Stage 99](99.templates/README.md)가 모든 문서 profile, 경로, lifecycle,
identifier, 등록된 template을 소유합니다. [공통 Agent 거버넌스](../.agents/README.md)는
작성 행동과 승인 경계를 소유합니다. 이 index는 탐색 전용입니다.

###### Historical Refresh Evidence
<!-- core-payload-level:4 -->

이전 infra/secrets/docs refresh package는 저장소에서 삭제되었습니다. 현재 구조와 운영 안내는
[infra README](../infra/README.md)와 [Operations](05.operations/README.md)가
소유합니다.

###### LLM Wiki Ownership and Historical Evidence
<!-- core-payload-level:4 -->

repo-local LLM Wiki는 2026-09-10에 은퇴했습니다. 그 generator, 세 개의
생성된 index, 이를 유지하던 operations package가 함께 제거되었습니다.
Stage 90 증거는 현재 consumer가 존재하는 동안에만 현재성을 유지하는데 그
index의 모든 consumer가 같은 변경에서 제거되었기 때문입니다.

이제 생성된 경로 index는 존재하지 않습니다. 탐색은 `llms.txt`의 정리된
entry point와 각 surface의 README를 통해 이루어지며 `graphify-out/` 아래의
advisory graph는 advisory로 남고 `.agents/governance/environment-constraints.md`가
그로부터 결론지을 수 있는 것을 소유합니다.

| Evidence | Current State |
| --- | --- |
| Historical implementation | 퇴역한 Spec, P17 전환 전 삭제됨 |
| Retired indexes | Stage 90 data index 세 개, P17 전환 전 삭제됨 |
| Retired operations package | `GDE-0007`, `POL-0007`, `RUN-0007`, 삭제됨 |

Stage 98은 현재 보존 기록을 담지 않으며, 삭제된 문서와 은퇴한 historical evidence는 비권위 기록이므로 현재 소유자 문서의 계보 절에서 확인합니다.

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`입니다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않습니다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [01.requirements/README.md](01.requirements/README.md)
- [02.architecture/README.md](02.architecture/README.md)
- [03.specs/README.md](03.specs/README.md)
- [05.operations/README.md](05.operations/README.md)
- [90.references/README.md](90.references/README.md)
- 98.archive/README.md
- [../README.md](../README.md)
- [../infra/README.md](../infra/README.md)
- [../secrets/README.md](../secrets/README.md)
- [../scripts/README.md](../scripts/README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [Agent governance README](../.agents/README.md)
- [99.templates/README.md](99.templates/README.md)
- [문서 작성 계약](00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd): README와 AGENTS.md의 역할 구분
- [문서 언어 규칙](00.workspace/03.process/0003-documentation-protocol.md#document-language): README 본문 언어
- 양식 원본은 `99.templates/02.templates/93.common/readme-documentation.template.md`이며, 형식은 [Stage 99 Registry 계약](99.templates/README.md)의 `documentation-readme` profile이 소유합니다.

##### Checks

###### Authoring Steps
<!-- core-payload-level:4 -->

1. 새 문서를 만들기 전에 이 README와 대상 stage의 `README.md`를 먼저 읽습니다.
2. 새 active stage 문서는 반드시 위 Current Items에 나열된 canonical 경로 아래에 둡니다.
3. 새 문서는 [99.templates](99.templates/README.md)의 대응 템플릿을 사용하고, README는 그 template catalog의 `02.templates/93.common/readme-documentation.template.md`를 따릅니다.
4. 문서 변경 후 상위 README, 관련 stage 문서, traceability 링크를 함께 갱신합니다.
5. secret 값, token, 인증서 원문은 문서에 쓰지 않습니다.

###### Documentation Standards
<!-- core-payload-level:4 -->

- 가능한 경우 승인된 템플릿에서 시작합니다.
- 기존 SSoT 문서를 중복 생성하지 않습니다.
- 제목과 구조는 사람과 AI Agent 모두가 해석할 수 있도록 명시적으로 작성합니다.
- 상위 문서와 하위 산출물 간 추적성을 유지합니다.
- 문서 언어는 [문서 언어 규칙](00.workspace/03.process/0003-documentation-protocol.md#document-language)이
  정하며, 각 Registry profile의 `language`가 그 결과를 소유합니다.
- Markdown 링크는 상대 경로를 사용하며 절대 경로나 `file://`를 사용하지 않습니다.

###### Cross-link Rules
<!-- core-payload-level:4 -->

- 새 문서와 갱신 문서는 하나의 `## Related Documents` 섹션을 유지합니다.
- 상대 링크는 현재 파일 위치 기준으로 계산합니다.
- 템플릿의 예시 링크는 복사된 target 위치에서 다시 계산한 뒤 실제 문서 경로로 바꿉니다.
- README가 무엇을 목록으로 가질 수 있는지는 [README 탐색 규칙](00.workspace/03.process/0003-documentation-protocol.md#readme-navigation)을 따릅니다.
- Archive/delete 후보는 [Stage 99 계약](99.templates/README.md)과 [공통 Agent 거버넌스 승인 경계](00.workspace/04.quality/0001-approval-boundaries.md)에 따라 분류하고, 필요한 의미를 현재 소유자에 옮긴 근거와 독립 검토를 남깁니다.

###### Template Usage
<!-- core-payload-level:4 -->

역할은 [99.templates](99.templates/README.md)의 Registry(`registry.json`)에서
고르고, 그 source는 같은 곳의 template catalog(`02.templates/README.md`)에서
복사합니다. Spec, Plan, Task, machine contract는 Stage 03에 함께 있습니다.
Requirement 자식 identity는 그 package가 소유합니다. Stage 98은 기록을 담지 않고
처분 체계만 설명합니다.

###### Document Contract Validation
<!-- core-payload-level:4 -->

문서 체계의 후보 aggregate QA는 원격 PR 경로가 소유합니다. 로컬에서는
아래 명령으로 선택 계획을 조회하거나 필요한 link 진단만 수행합니다.
`--explain`은 검사를 실행하지 않으며 PASS 증거가 아닙니다.

```bash
python3 scripts/validation/run-ci-gate.py --profile changed --explain
python3 scripts/validation/check-document-links.py --mode traceability
```

정확한 검사 선택과 실행 단계는 [quality policy](00.workspace/04.quality/0004-validation-routing.md#canonical-delivery-phase-matrix)와
[workflow contract](../.github/workflow-contract.yml)가 소유합니다.
`check-document-links.py --mode alignment`는 현재 문서의 링크와 anchor를 확인합니다.

###### Transition and Exit
<!-- core-payload-level:4 -->

- 문서를 없앨 때는 남아야 할 내용을 01·02 소유 문서의 계보 절에 요약하고,
  원본을 삭제하며, 폐기 번호를 Registry `reserved_history`에 추가합니다. 현재 문서는
  `98.archive/`로 링크하지 않습니다.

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
