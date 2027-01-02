---
title: "Document Relations"
version: "2.1.2"
type: "governance/workspace-process-policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-PRC-0001"
created: "2026-12-01"
---

# Document Relations

## Purpose and Scope

### Objective

문서 종류별 단일 참조 방향(어떤 문서가 어떤 문서를 링크할 수 있는지), 링크 유형 분류, 그리고 링크 또는 frontmatter 키가 기록하는 문서 관계를 명확히 규정합니다.

### Authority

이 정책은 [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence) 아래에서 문서 참조 방향, 링크 유형 및 문서 관계의 정본 소유자입니다. 기타 문서 작성 규칙은 [Documentation protocol](0003-documentation-protocol.md)이 소유합니다.

### Applies To

거버넌스 대상 문서의 링크·관계 기록과 `docs/` 외부 문서의 진입 경로에 적용합니다.

### Exclusions

공급자 소유 런타임 투영(projection) 파일은 예외입니다. 운영자가 생성한 `secrets/` 하위 파일과 등록된 Task 경로의 종료(terminal) Task 본문은 `check-document-links.py`의 코드 펜스 경로 검사 대상에서 제외됩니다.

## 규범 규칙 표 (Rule ID · 조건 · 요구사항 · 강제 수단 · 증거)

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| DOCUMENT-RELATIONS-R1 | Document inside `docs/` | Allowed: link to Stage 99 templates and Stage 05 operations documents for their shape or procedure | none | none |
| DOCUMENT-RELATIONS-R2 | Document inside `docs/` relies on anything else | Required: write it in the document itself rather than replace it with a link | none | none |
| DOCUMENT-RELATIONS-R3 | Document outside `docs/` | Allowed: README navigation and directory-purpose routes | none | none |
| DOCUMENT-RELATIONS-R4 | Document outside `docs/` | Forbidden: linking to individual numbered-stage documents | `leaf.docs-traceability` through the `entrypoint` mode of `check-document-links.py` | none |
| DOCUMENT-RELATIONS-R5 | Document outside `docs/` | Forbidden: depending on individual numbered-stage documents for current agent instructions | manual | none |
| DOCUMENT-RELATIONS-R6 | Document outside `docs/` | Required: state the current rule in its canonical governance or fact owner and route readers through an appropriate README | none | none |
| DOCUMENT-RELATIONS-R7 | Document outside `docs/` | Forbidden: using an artifact ID, plain path or former approval as a substitute for the current rule | none | none |
| DOCUMENT-RELATIONS-R8 | Literal output-path examples, negative test controls or dated historical provenance outside `docs/` | Allowed: remain when they do not direct current behavior | manual | none |
| DOCUMENT-RELATIONS-R9 | Clickable stage-document route inside a code fence outside `docs/` | Forbidden: treating the code fence alone as an exemption | `leaf.docs-traceability` through the `entrypoint` mode of `check-document-links.py` (fenced clickable forms) | none |
| DOCUMENT-RELATIONS-R10 | Stage 99 data or a machine input is read | Allowed: the listed validation data reads (document-governance validators, approved stage authoring, Compose validator and `compose_start.py` with `operations_catalog.py`, `check-all-hardening.sh`), which are not imports of agent instructions | none | none |
| DOCUMENT-RELATIONS-R11 | A machine access exception applies | Forbidden: treating it as a stage-wide link exemption or policy authority | none | none |
| DOCUMENT-RELATIONS-R12 | Adding a new machine input | Required: establish its kind, consumer, necessity and scope at its owning consumer | none | none |
| DOCUMENT-RELATIONS-R13 | Authorized execution | Required: read governing Requirements, Architecture, the approved Spec and current Task as bootstrap requires | none | none |
| DOCUMENT-RELATIONS-R14 | Scoped reads, investigation or docs-internal traceability | Allowed: they are not outside-docs instruction dependencies | none | none |
| DOCUMENT-RELATIONS-R15 | Any link in a governed document | Required: give each link one of four types (`normative`, `evidence`, `historical`, `navigation`) | none | none |
| DOCUMENT-RELATIONS-R16 | Any link in a governed document | Required: point each link forward from the document that writes it | none | none |
| DOCUMENT-RELATIONS-R17 | Any link in a governed document | Forbidden: a link asking its target to write a link back | none | none |
| DOCUMENT-RELATIONS-R18 | Assigning a link type | Required: the author assigns the type and the reviewer confirms it | manual | none |
| DOCUMENT-RELATIONS-R19 | Titled inline link | Required: the title is a link type (`normative`, `evidence`, `historical` or `navigation`), a semantic relation the documentation protocol names, or a relation followed by a type, with no other title used | `check-document-links.py --mode alignment` (title is a known type or relation) | none |
| DOCUMENT-RELATIONS-R20 | Untitled link | Allowed: it is a Normative or Navigation link, so existing links keep their meaning without a title | manual | none |
| DOCUMENT-RELATIONS-R21 | A required link | Required: resolve | `check-document-links.py` (the link resolves) | none |
| DOCUMENT-RELATIONS-R22 | Evidence link whose target may later be deleted | Required: use a revision-addressed form, such as a commit-pinned repository URL or a commit and path in plain text | none | none |
| DOCUMENT-RELATIONS-R23 | Link titled `evidence` | Required: a commit-pinned `https://` URL whose path holds a 40-character commit | `check-document-links.py --mode alignment` | none |
| DOCUMENT-RELATIONS-R24 | Before a document is deleted or moved | Required: the author sorts its inbound consumers by link type and handles each as the type table says; the reviewer confirms the sorting | manual | none |
| DOCUMENT-RELATIONS-R25 | Vault wiki links | Allowed: a separate profile that is not typed this way; the Vault owner converts them outside this repository | none | none |
| DOCUMENT-RELATIONS-R26 | Governed document | Required: use relative Markdown links | none | none |
| DOCUMENT-RELATIONS-R27 | Recording document relations | Forbidden: one of the seven relations standing in for another | none | none |
| DOCUMENT-RELATIONS-R28 | Recording a relation through a link or `parent_ids` | Required: write the relation on the writer the relation table names | `check-document-links.py` for link writers; `check-document-metadata.py` for `parent_ids` and `supersedes`; `check-document-corpus-lifecycle.py` for Task Evidence rows | none |
| DOCUMENT-RELATIONS-R29 | Recording a relation through prose or a section (Spec `Owning Requirements`, ADR `Supersession`, Plan `Durable Meaning` and `Owner and Receipt`) | Required: write the relation on the writer the relation table names | manual | none |
| DOCUMENT-RELATIONS-R30 | Frontmatter `owner` | Required: name an accountable person, not a related document | none | none |
| DOCUMENT-RELATIONS-R31 | Historical or navigation link | Forbidden: treating it as carrying a relation; its link type still governs it | none | none |
| DOCUMENT-RELATIONS-R32 | Recording a relation | Required: record it only on the side the Writer column names | none | none |
| DOCUMENT-RELATIONS-R33 | Always | Forbidden: keeping a manual reverse-state table | none | none |
| DOCUMENT-RELATIONS-R34 | A document is removed or moved | Required: the reviewer decides which consumers the change affects | manual | none |
| DOCUMENT-RELATIONS-R35 | Retained reverse field | Required: keep `superseded_by` as the single reciprocal successor of `supersedes` | none | none |
| DOCUMENT-RELATIONS-R36 | Changing `superseded_by` to an array | Required: a coordinated graph and lineage contract change | none | none |
| DOCUMENT-RELATIONS-R37 | Registry `template_roles[*].consumer_paths` entry | Required: each entry is a tracked file that still reads the role | a `test_registry` test for the tracked file; review for still reading the role | none |
| DOCUMENT-RELATIONS-R38 | Registry `common` section | Required: bind `link_types`, `link_profiles` and `document_relations`, each relation `owner` naming its check or the policy that owns the rule | Profile schema pins relation IDs, directions, link types and link profiles; the Registry validator rejects a missing contract, an undeclared writer key, link type or relation, an unregistered profile H3, a self-derived relation, a nonexistent owner path and an invalid retained reverse field | none |
| DOCUMENT-RELATIONS-R39 | Existing links | Allowed: remain untyped; this rule does not retype them | none | none |
| DOCUMENT-RELATIONS-R40 | Reference contract | Required: adopt [`docs/99.templates/01.contracts/reference-contract.json`](../../99.templates/01.contracts/reference-contract.json) (WORKSPACE-REFERENCE-POLICY 1.0.0) unchanged; [`reference-adoption.json`](../../99.templates/01.contracts/reference-adoption.json) holds only this workspace's phase, local classes and pending-disposition list | `test_reference_direction` pins the contract ID and version | none |
| DOCUMENT-RELATIONS-R41 | Durable document (any tracked Markdown outside `docs/03.specs`, `docs/90.references`, `docs/98.*` and `_workspace`) | Forbidden: a link, image, autolink, HTML `href`/`src`, a URL to this repository's files, a frontmatter path or a frontmatter relation (`parent_ids`, `supersedes`, `superseded_by`) into `docs/03.specs` or retired `docs/02.architecture` (REF-001) or into `_workspace` (REF-003) | `check-document-links.py --mode direction` | none |
| DOCUMENT-RELATIONS-R42 | Stage-root navigation | Allowed: a README links `docs/03.specs` or its `README.md` without an anchor; any other source fails REF-005 | `check-document-links.py --mode direction` | none |
| DOCUMENT-RELATIONS-R43 | Spec, design, Plan or Task | Allowed: relations inside its own package and to durable owners; forbidden: a reference into another package from any source outside it (REF-008). A package that uses the design of another package names its identifier as text | `check-document-links.py --mode direction` | none |
| DOCUMENT-RELATIONS-R44 | Retired Stage 02 (`docs/02.architecture`) | Forbidden: any reference into retired `docs/02.architecture` (REF-010); unimplemented designs follow R43 inside `docs/03.specs` | `check-document-links.py --mode direction` | none |
| DOCUMENT-RELATIONS-R45 | Pre-existing temporary-source reference | Allowed: only an exact row (source path, source content hash, target, anchor, owner, authority, P17) in the adoption binding while `phase` is `precutover`; after adoption the list may only lose rows against the merge base, and `remove_at` is always `P17`; each listed reference is printed and reported as `PENDING_DISPOSITION`, never PASS, and the gate records that status in its evidence (VALIDATION-ROUTING R145); a durable source, a changed source, a new or re-hashed row, an ambiguous artifact ID or `phase: current` fails | `check-document-links.py --mode direction`; `test_reference_direction` | none |
| DOCUMENT-RELATIONS-R46 | Durable profile in the Registry | Required: `allowed_parent_profiles` names durable profiles only (policy: requirements package; guide: policy or runbook; runbook: guide or policy) | `check-document-links.py --mode direction` refuses a temporary parent; `check-document-metadata.py` enforces the allowed profiles | none |
| DOCUMENT-RELATIONS-R47 | Git history named as the content or recovery source of a durable rule (REF-004) | Forbidden | Review; no deterministic check | none |
| DOCUMENT-RELATIONS-R48 | A durable document relies on a revision-addressed reference (commit-pinned URL, commit and path, or past Git state) | Required: state the current content the reader needs in the document itself; the commit and tag history of managed heads and tags was reset to a new lineage on 2026-12-16 (P17), so such a reference is a pointer only and never a recovery source | Review; no deterministic check | none |
| DOCUMENT-RELATIONS-R49 | Registry and schema bindings, document tables and checks that record a relation | Required: consume the same direction as R41-R46; progress links inside a temporary package stay allowed (R43) | `check-document-links.py --mode direction` for links; review for tables | none |
| DOCUMENT-RELATIONS-R50 | A package that owns a design another package uses | Required: it leaves with or after the last package that uses the design | review of the removal; no deterministic check | none |

### Entry point for documents outside `docs/`

`docs/` 내부 문서는 형식이나 절차 참조를 위해 Stage 99 템플릿과 Stage 05 운영 문서를 링크할 수 있으며, 그 외에 의존하는 현재 내용은 링크로 대체하지 않고 해당 문서 자체에 직접 서술합니다.

`docs/` 외부 문서는 README 탐색 링크와 디렉터리 목적 경로만 허용합니다. 개별 번호가 붙은 Stage 문서를 직접 링크하거나 현재 에이전트 지침으로 의존해서는 안 됩니다. 현재 규칙은 정본 거버넌스 또는 사실 소유자에 기술하고 독자는 적절한 README를 통해 안내합니다. Artifact ID, 일반 경로 문자열, 과거 승인은 현재 규칙을 대체할 수 없습니다.

`leaf.docs-traceability`는 `check-document-links.py`의 `entrypoint` 모드를 통해 추적 중인 Markdown과 `llms.txt`에서 결정론적 링크 위반을 강제합니다. 이 검사기는 상대·절대 경로, 본 저장소의 GitHub blob/raw URL, 퍼센트 인코딩, 대소문자, 구분자 및 앵커(참조 Markdown, HTML, wiki 및 코드 펜스 내 클릭 가능 형태 포함)를 정규화해 검사하며, 본문에서 의미론적 권한 의존성까지 추론하지는 않습니다. 현재 권한 의존성은 별도 리뷰로 확인하며, 현재 동작을 지시하지 않는 리터럴 출력 경로 예시, 부정 테스트 대조군, 날짜가 명시된 과거 출처 표기는 유지할 수 있습니다. 코드 펜스만으로 클릭 가능한 Stage 문서 경로가 면제되지는 않습니다.

기계 입력 접근은 최소 범위로 제한됩니다. 문서 거버넌스 검증기는 프로필·생명주기 검증을 위해 Stage 99 Registry와 스키마를 읽고, 승인된 Stage 문서 작성은 선택된 등록 템플릿을 읽습니다. Compose 검증기와 `scripts/lib/ops/compose_start.py`는 선택 검증을 위해 정책 0078의 프로필 어휘 기계 섹션을 읽으며(`check-operations-catalog.py` 및 `scripts/operations/lab.py`를 경유하는 `scripts/lib/document_governance/operations_catalog.py` 포함), `scripts/hardening/check-all-hardening.sh`는 OpenBao 정책 추적 링크 검증을 위해 보안 Requirement 입력을 읽습니다. 이러한 읽기는 에이전트 지침 임포트가 아닌 검증 데이터 읽기이며, 종류·소비자·필요성·범위를 명시하되 Stage 전체 링크 면제나 정책 권한을 부여하지 않습니다. 신규 기계 입력을 추가할 때도 소유 소비자에서 동일한 네 가지 사실을 확정해야 합니다.

승인된 실행 중 bootstrap 절차에 따라 지배 Requirements, Architecture, 승인된 Spec 및 현재 Task를 읽는 것은 필수이며, 이러한 범위 한정 읽기·조사·`docs/` 내부 추적성은 `docs/` 외부 지침 의존성에 해당하지 않습니다. `docs/` 내부 링크는 기존 규칙을 유지하며, 은퇴한 식별자 처리는 [Document Retention and Retirement](0003-documentation-protocol.md#document-retention-and-retirement)이 소유합니다.

### Link types and document relations

거버넌스 문서의 모든 링크는 네 가지 유형(`normative`, `evidence`, `historical`, `navigation`) 중 하나를 가지며 작성 문서에서 대상 문서로 단방향(forward)으로만 가리킵니다. 링크가 대상 문서에 역링크 작성을 요구해서는 안 됩니다. 작성자가 유형을 지정하고 리뷰어가 확인합니다. 인라인 링크의 title에 유형을 표기할 수 있으며(예: `[Run](https://github.com/<owner>/<repo>/blob/<commit>/<path> "evidence")`), title이 없는 기존 링크는 Normative 또는 Navigation 링크로 해석되어 의미를 유지합니다. title에는 링크 유형(`normative`, `evidence`, `historical`, `navigation`), [documentation protocol](0003-documentation-protocol.md#role-specific-authoring)에 정의된 의미 관계, 또는 관계 뒤에 유형을 붙인 형태 외에는 사용할 수 없습니다.

| Type | Required | Authority | Pinned version | When the target is removed or moved |
| --- | --- | --- | --- | --- |
| Normative | Yes | 대상 문서가 링크된 의미를 규범적으로 지배함 | 현재 대상 | 동일 변경에서 소비자 링크를 갱신함 |
| Evidence | Yes | 없음: 주장을 뒷받침하는 증거 | 리비전 또는 콘텐츠 해시 | 고정(pinned) 참조를 유지함 |
| Historical | No | 없음: 계보(lineage) 설명 | 리비전 | 링크를 일반 텍스트로 전환함 |
| Navigation | Yes | 없음: 독자 경로 안내 | 현재 대상 | 동일 변경에서 소비자 링크를 갱신함 |

필수 링크는 반드시 해석(resolve)되어야 합니다. 추후 삭제될 수 있는 대상을 가리키는 증거 링크는 삭제된 파일에 대한 상대 링크가 깨지지 않도록 커밋 고정(commit-pinned) 저장소 URL이나 일반 텍스트 커밋·경로 형태를 사용합니다. 이러한 리비전은 복구 원천이 아닌 포인터([Document Retention and Retirement](0003-documentation-protocol.md#document-retention-and-retirement))이므로, 지속(durable) 문서는 독자를 과거 Git 상태로 보내지 않고 필요한 현재 내용을 문서 자체에 명시합니다(R47, R48). `evidence` title을 가진 링크는 경로에 40자리 커밋 SHA를 포함한 `https://` URL이어야 합니다. 문서를 삭제하거나 이동하기 전에 작성자는 인바운드 소비자를 링크 유형별로 분류해 표의 마지막 열 규칙에 따라 처리하고 리뷰어가 이를 확인합니다. Vault wiki 링크는 별도 프로필로 관리되며 본 저장소에는 변환기가 없으므로 Vault 소유자가 외부에서 변환합니다. 거버넌스 문서는 상대 Markdown 링크를 사용합니다.

문서 간에는 공유 계약의 의미별로 일곱 가지 관계가 정의되며, 한 관계가 다른 관계를 대신할 수 없습니다. 각 관계는 고유 ID, 단일 방향, 그리고 기록 주체(Writer)를 가집니다. Writer는 frontmatter 키·링크 유형(`profile:ref` 형식) 또는 등록된 H3(`profile:H2/H3`)입니다.

| Relation | ID | Direction | Writer | Check that validates the writer |
| --- | --- | --- | --- | --- |
| Authority | `rel.authority` | 소비자 → 소유자 | Normative 링크 | `check-document-links.py`: 링크 해석 검증 |
| Structural Ownership | `rel.structural-ownership` | 하위 → 상위 | design, Plan, Task, data model contract, research/audit 멤버, postmortem의 `parent_ids` | `check-document-metadata.py`: `parent_ids` 유효성 검증 |
| Constraint | `rel.constraint` | 변경 → 제약 | Requirements 패키지, product Architecture description, product ADR, Spec의 `parent_ids`(workspace ADR은 없음, [R282](0003-documentation-protocol.md#design-of-a-spec-package)); Spec `Owning Requirements` 또는 lifecycle generation 8의 `Goal` 본문 | `parent_ids`는 `check-document-metadata.py`, 본문은 리뷰 검증 |
| Traceability | `rel.traceability` | 기록 → 원천 | Task `Results` 행과 Task 증거 링크; research, audit, data, guide, runbook, operations policy, incident, generated 문서의 `parent_ids` | 증거 행은 `check-document-corpus-lifecycle.py`, 링크는 `check-document-links.py`, `parent_ids`는 `check-document-metadata.py` |
| Promotion | `rel.promotion` | Plan → 대상 소유자 | Plan `Durable Meaning` 및 `Owner and Receipt` 또는 lifecycle generation 8의 `Durable Owners` 및 `Consumer Updates` | 없음: 리뷰어가 [SDLC](0006-sdlc.md#sequence) 승격 규칙 적용 |
| Supersession | `rel.supersession` | 후속 → 선행 | Frontmatter `supersedes`; product ADR `선택과 근거` 섹션(`Authority and Effect` 내 `Supersession` 제목 유지) | 키는 `check-document-metadata.py`, 섹션은 리뷰 검증 |
| Change Impact | `rel.change-impact` | 소유자 → 소비자 | 없음: Authority, Constraint, Structural Ownership에서 파생 | `check-document-links.py --impact`가 보고하며 리뷰어가 변경 대상 소비자 결정 |

frontmatter `owner`는 관련 문서가 아니라 책임자(개인/역할)를 기록하며, historical·navigation 링크는 관계를 운반하지 않으나 위 링크 유형 규칙의 적용을 받습니다. Stage 01 문서는 근거와 대체 기록을 자체 계보 섹션(`Traceability`, workspace Architecture Description의 `Related Documents` / `Currentness and Lineage`, product Architecture Description의 `지속 운영 문서 승격 계획`, ADR의 `Authority and Effect`)에 기록합니다. `Traceability` 제목은 섹션 이름일 뿐 `rel.traceability` 관계 자체를 뜻하지 않습니다.

`design.md`의 부모는 해당 패키지의 Spec 하나뿐입니다. 다른 패키지의 설계를 참조하는 Spec은 링크가 패키지 은퇴 시 깨지지 않도록 `SPEC-####-DESIGN-0001` 식별자를 일반 텍스트로 기재하며(R43), 설계를 소유한 패키지는 이를 참조하는 마지막 패키지와 함께 또는 그 이후에 은퇴합니다(R50). 이러한 참조 순서는 자동 검사기가 아닌 삭제 리뷰로 확인합니다.

관계는 Writer 열에 명시된 쪽에만 기록하며 수동 역방향 상태 표는 유지하지 않습니다. 문서 삭제·이동 시 역방향 조회와 변경 영향도(Change Impact)는 `check-document-links.py --impact <path>`로 파생합니다. 이 명령은 `parent_ids`·`supersedes` 참조 문서와 무제목/`normative` 링크 문서 및 그 전이 폐포(transitive closure)를 보고하며, 대상이 현행 문서가 아니면 exit 2, 입력을 읽지 못하면 exit 1을 반환합니다. 유일하게 유지되는 역방향 필드는 [Authoring Rules](0003-documentation-protocol.md#authoring-rules) 9항의 `superseded_by`(`supersedes`의 단일 대응 후속자)이며, 이를 배열로 변경하려면 그래프·계보 계약 전체를 조율해야 합니다. Registry `template_roles[*].consumer_paths`는 문서 관계가 아니라 TemplateDefinition 소비자 목록이며, `test_registry`가 추적 파일 여부를 확인하고 실제 사용 여부는 리뷰로 검증합니다.

Registry `common` 섹션은 `link_types`, `link_profiles`, `document_relations`를 바인딩하고 각 관계의 `owner`는 검증기 또는 규칙 소유 정책을 가리킵니다. 스키마는 관계 ID·방향·링크 유형·링크 프로필을 고정하고, Registry 검증기는 누락된 계약, 미선언 Writer·링크 유형·관계·H3, 자기 파생 관계, 존재하지 않는 owner 경로, 잘못된 역방향 필드를 거부합니다. 호스팅 CI는 `leaf.docs-traceability`에서 모든 링크 모드를 실행합니다. 기존 무제목 링크는 이 규칙으로 소급 재분류하지 않습니다.

### Enforcement

- `python scripts/validation/check-document-links.py --mode all` (링크, 진입점, 코드 펜스 명령 경로, 탐색, 언어)
- `python scripts/validation/check-document-metadata.py --mode check-active`
- `python scripts/validation/check-document-links.py --mode direction` (채택 계약 기준 참조 방향 검증; `leaf.docs-traceability`가 `--mode all` 안에서 함께 실행)

#### Limits

Enforcement 열에 지정된 검사기가 해당 규칙을 검증하며, 나머지 규칙은 자동 검사기가 없거나 정책에 명시된 리뷰·수동 기록에 의존합니다.

- 진입점 규칙 중 자동 검사기 미지정 항목: R1, R2, R3, R6, R7, R10, R11, R12, R13, R14.
- 링크·관계 규칙 중 자동 검사기 미지정 항목: R15, R16, R17, R22, R25, R26, R27, R30, R31, R32, R33, R35, R36, R39.
- 리뷰 또는 수동 기록 의존 항목: R5, R8, R18, R20, R24, R29, R34.
- `docs/` 외부 텍스트의 Stage 문서 권한 의존성 추론과 무제목 링크의 Normative/Navigation 판정은 리뷰 영역으로 남습니다.
- `check-document-links.py --impact`는 역조회·영향도를 보고할 뿐 실패를 발생시키지 않으며 실제 변경 소비자는 리뷰어가 결정합니다.
- 참조 방향(R41-R46 및 링크 대상 R49)은 `--mode direction`이 검사하고, REF-004(R47), 현재 내용 직접 기재(R48), 공유 설계 은퇴 순서(R50), 타 패키지 설계 텍스트 참조(R43)는 리뷰에 의존합니다.
- Enforcement/Mechanisms와 예외 섹션의 서술은 규범 규칙 표 외부에 위치합니다.

## 상태 전이 및 승인 절차

### Owner

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 리뷰합니다([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

### Review Triggers

변경은 Task 증거와 함께 제자리(in-place) 반영합니다. 관련 문서:

- [Documentation protocol](0003-documentation-protocol.md)
- [SDLC](0006-sdlc.md)
- [Stage authoring matrix](../01.project/0002-stage-authoring-matrix.md)
- [Stage 99 registry](../../99.templates/registry.json)

## 예외 처리 및 만료 규칙

이 정책 자체는 예외를 부여하지 않으며, 별도 승인 작업은 [Approval boundaries](../04.quality/0001-approval-boundaries.md)를 따릅니다.
