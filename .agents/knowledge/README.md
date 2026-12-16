---
title: "Agent Knowledge"
version: "1.0.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Agent Knowledge
  layer: agent
updated: "2026-11-20"
created: "2026-09-06"
---

# Agent Knowledge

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

`.agents/knowledge/`는 독자를 canonical owner로 route하는 검증된 living
knowledge를 보관합니다. agent가 매 session마다 추론하는 대신 등록된 파일을
읽는 것만으로 surface ownership, 저장소 vocabulary, verification coverage를
해결하도록 존재합니다.

Knowledge는 authority가 아닙니다. member는 무엇이 사실이고 누가 그 규칙을
소유하는지를 기술하며 규칙 자체는 그 owner에게 남습니다.

###### Inputs and Outputs
<!-- core-payload-level:4 -->

- 포함: surface-to-authority routing, 저장소 vocabulary, verification
  coverage map, 그리고 검증되어 재사용되는 domain knowledge.

obligation을 명시하는 member는 결함입니다. 그 내용을 `governance/`로
route하고 link를 남깁니다.

##### Excluded Responsibilities

- 제외: `governance/`에 속하는 obligation과 prohibition, `skills/`에 속하는
  순서화된 절차, Stage 02와 Stage 03에 속하는 상세 설계와 specification,
  Stage 05에 속하는 operator 절차, Stage 90에 속하는 일자 지정 단발성 관찰,
  현재 Spec Package Task에 속하는 실행 상태.

#### Current Contents

##### Paths

###### Current Items
<!-- core-payload-level:4 -->

| Path | Purpose |
| --- | --- |
| [glossary.md](glossary.md) | 공통 Repository Vocabulary와 agent·provider 용어; Docker 로컬 의미는 [로컬 용어집](../../docs/00.workspace/01.project/0001-glossary.md)으로 연결 |
| [repository-map.md](repository-map.md) | 표면에서 canonical owner로의 경로 |
| [verification-surface-map.md](verification-surface-map.md) | 검증 진입점과 suite 경로 |

```text
.agents/knowledge/
├── README.md
├── glossary.md
├── repository-map.md
└── verification-surface-map.md
```

모든 member는 owner, scope, source, `observed_at`, validity, sensitivity,
`review_cycle`, invalidation을 선언하여 staleness가 가정이 아니라 탐지
가능하도록 하며 파생 근거가 된 tracked source를 이름 붙이는 `Provenance`
섹션을 갖습니다. source 변경·삭제·정정 또는 review expiry가 발생하면 다시
읽기 전까지 해당 fact는 invalid입니다.

###### Classification
<!-- core-payload-level:4 -->

member는 세 종류입니다. `glossary.md`는 공통 용어와 agent·provider 의미(Docker 로컬 의미는 `docs/00.workspace/01.project/0001-glossary.md`), `repository-map.md`는 표면에서 canonical owner로의 routing, `verification-surface-map.md`는 검증 진입점이며, 모두 authority가 아니라 owner로 route하는 지식입니다.

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`입니다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않습니다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [Prompt index](../prompts/README.md)
- Canonical knowledge and prompt surfaces decision (`docs/00.workspace/02.architecture/02.decisions/0002-canonical-knowledge-and-prompt-surfaces.md`)
- [Documentation index](../../docs/README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [Agent governance index](../README.md)
- [Documentation protocol](../../docs/00.workspace/03.process/0003-documentation-protocol.md)
- README 템플릿 `docs/99.templates/02.templates/91.agent-governance/knowledge-index.template.md`: 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다.

##### Checks

###### Create and Review
<!-- core-payload-level:4 -->

1. 기존 member가 이미 해당 내용을 소유하는지 확인합니다. 두 번째 owner를
   추가하는 대신 기존 member를 확장합니다.
2. `docs/99.templates/02.templates/91.agent-governance/knowledge.template.md`를 복사하고
   등록된 섹션을 유지합니다. 공통 용어는 이 폴더의 `glossary.md`가 별도
   `governance-vocabulary` 양식으로 정의합니다. Docker 로컬 의미는
   `docs/00.workspace/01.project/0001-glossary.md`가 소유합니다. 새 knowledge member 경로는
   Registry `governance-knowledge` profile의 `additional_paths`에 등록해야
   분류됩니다.
3. 모든 claim을 tracked source에서 도출하고 그 source를 관찰 commit과
   날짜와 함께 `Provenance` 아래에 이름 붙입니다.
4. member를 stale하게 만드는 조건을 `Refresh Triggers` 아래에 기술합니다.
5. Provider Registry의 `canonical_sources`에 파일을 등록한 뒤 document
   metadata와 agent governance contract 점검을 실행합니다.

###### Curation Lifecycle
<!-- core-payload-level:4 -->

| Stage | Condition | Owner |
| --- | --- | --- |
| Create | agent가 같은 routing이나 vocabulary를 반복해서 재구성함 | 승인된 Task 내 `doc-writer` |
| Verify | 모든 claim이 이름 붙은 commit의 tracked source로 추적됨 | 검토 전 작성자 |
| Deduplicate | 기존 governance, skill, stage document, member 중 어느 것도 이를 소유하지 않음 | `rules-engineer` 검토 |
| Promote | 여기서 발견된 obligation은 `governance/`로, durable decision은 ADR로 이동 | 소유 stage |
| Retrieve | bootstrap order 또는 role의 관련 문서에서 진입함 | 모든 role |
| Re-review | refresh trigger가 발동하거나 선언된 review cycle이 경과함 | `doc-writer` |
| Expire | route된 owner가 더 이상 존재하지 않거나 claim이 더 이상 유효하지 않음 | `doc-writer` |
| Archive | member가 `living` lifecycle을 통해 대체되거나 폐기됨 | [documentation protocol](../../docs/00.workspace/03.process/0003-documentation-protocol.md) |
| Delete | age나 count로는 결코 삭제되지 않으며, 등록된 retirement route를 통해서만 삭제됨 | [documentation protocol](../../docs/00.workspace/03.process/0003-documentation-protocol.md) |

age와 file count는 retention 기준이 아닙니다. member는 routing이 올바른 동안
유지되며 여전히 유효한 의미가 canonical owner로 이동했을 때 폐기됩니다.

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
