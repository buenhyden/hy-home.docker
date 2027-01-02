---
title: "Document Versioning"
version: "2.0.10"
type: "governance/workspace-process-policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-PRC-0002"
created: "2026-12-01"
---

# Document Versioning

## Purpose and Scope

### Objective

문서 및 계약 버전에 대해 생명주기 상태(`status`)와 분리된 단일 버전 문법과 단일 증가 규칙을 유지합니다.

### Authority

이 정책은 [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence) 아래에서 문서·계약 버전 문법, 증가 분류, 계약 버전과 문서 본문 버전의 관계를 소유하는 정본입니다. 기타 문서 작성 규칙은 [Documentation protocol](0003-documentation-protocol.md)이 소유합니다.

### Applies To

거버넌스 대상 문서의 `version`, Stage 99 계약 버전 및 등록된 버전 관리 객체에 적용합니다.

### Exclusions

`status`, `updated`, `reviewed_at`, `next_review_at`만 수정하는 생명주기 전용 편집은 새로운 버전을 요구하지 않습니다.

## 규범 규칙 표 (Rule ID · 조건 · 요구사항 · 강제 수단 · 증거)

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| DOCUMENT-VERSIONING-R1 | New document | Required: start `version` at `0.1.0` | none | none |
| DOCUMENT-VERSIONING-R2 | Changed document compared with the same path at the merge base | Required: `version` has higher numeric precedence than at the merge base | `check-document-metadata.py --mode check-changed` (`version-unchanged`, `version-downgrade`) | none |
| DOCUMENT-VERSIONING-R3 | Choosing a version increment | Required: choose the increment under Version objects below | manual | none |
| DOCUMENT-VERSIONING-R4 | Edit confined to `status`, `updated`, `reviewed_at`, `next_review_at` | Allowed: no new version | none | none |
| DOCUMENT-VERSIONING-R5 | Artifact number, numbering baseline or reset, Task completion or pull request merge | Forbidden: treating it as a version event that sets or resets a `version` | none | none |
| DOCUMENT-VERSIONING-R6 | Versioned object | Required: author each version once; every other place reads it | none | none |
| DOCUMENT-VERSIONING-R7 | Product or release version | Required: keep a full SemVer 2.0.0 value (no `v` prefix, no leading zeros, optional prerelease and build metadata) | none | none |
| DOCUMENT-VERSIONING-R8 | Comparing SemVer precedence | Forbidden: comparing as text or a number | none | none |
| DOCUMENT-VERSIONING-R9 | Document or contract version | Required: exactly `MAJOR.MINOR.PATCH` with no prerelease or build metadata | the Stage 99 schemas reject anything else | none |
| DOCUMENT-VERSIONING-R10 | Parsing or comparing a version | Required: use the one parser and comparator `scripts/lib/document_governance/semver.py` | none | none |
| DOCUMENT-VERSIONING-R11 | `release.py` or the document `version` check | Forbidden: keeping a copy of the parser or comparator | none | none |
| DOCUMENT-VERSIONING-R12 | Changed versioned object | Required: higher precedence than its base (equal `version-unchanged`, lower `version-downgrade`, missing side `version-missing`) | `check-document-metadata.py --mode check-changed` for document content; `scripts/operations/release.py` for releases | none |
| DOCUMENT-VERSIONING-R13 | Release publication, tags, CHANGELOG and backports | Required: follow the [Release Runbook](../../05.operations/03.runbooks/10.platform-and-backup/0009-release-management.md) and its tool `scripts/operations/release.py`; this policy owns no publication procedure and the document lifecycle has no release step | `scripts/operations/release.py` | none |
| DOCUMENT-VERSIONING-R15 | Changed product version row | Required: a valid SemVer value not lower than the merge base | `check-document-metadata.py --mode check-changed` (`version-malformed`, `version-downgrade`) | none |
| DOCUMENT-VERSIONING-R16 | Product version unchanged while the file has other edits | Allowed: leaving the product version unchanged | none | none |
| DOCUMENT-VERSIONING-R17 | Changed value in another version row | Required: stay compatible with its Compatibility surface | manual | none |
| DOCUMENT-VERSIONING-R18 | Choosing an increment | Required: decide it by the change to the Compatibility surface | none | none |
| DOCUMENT-VERSIONING-R19 | Product version | Required: rise only with its own product's change; a documentation change raises no other object's version | none | none |
| DOCUMENT-VERSIONING-R20 | Versioned document or contract change | Required: review against prior valid producers and consumers (keys, sections, table columns, relations, lifecycle states, meaning, diagnostics, output shape) | none | none |
| DOCUMENT-VERSIONING-R21 | Choosing an increment | Required: MAJOR when a prior valid producer or consumer breaks (even when all consumers move together), resetting MINOR and PATCH; MINOR for a compatible addition, resetting PATCH; PATCH for a consumer-preserving correction; the same for `0.x` | none | none |
| DOCUMENT-VERSIONING-R22 | Proposed revision | Required: apply the increment rules before submitting it for approval | none | none |
| DOCUMENT-VERSIONING-R23 | Owner approves a revision | Required: record the approval through the document's lifecycle | none | none |
| DOCUMENT-VERSIONING-R24 | Approval limited to lifecycle metadata | Required: keep the content version | none | none |
| DOCUMENT-VERSIONING-R25 | Versioned change | Required: record the affected consumer and compatibility evidence in the current Task | none | Task record |
| DOCUMENT-VERSIONING-R26 | Accepted contract change | Required: give it its own revision | none | none |
| DOCUMENT-VERSIONING-R27 | New observation or lifecycle-only edit | Required: a new observation follows the document content rule and a lifecycle-only edit the lifecycle exception | none | none |
| DOCUMENT-VERSIONING-R28 | Numeric version grammar | Required: author it in `semver.py`; the standalone Stage 99 schemas mirror it | the Registry regression checks the copies against the Python grammar | none |
| DOCUMENT-VERSIONING-R29 | Contract identifiers, `lifecycle_generation`, artifact numbers, identity-space baselines, input-package labels | Forbidden: treating them as versions; a Task completion, merge or Q-07 renumbering changes no version value | none | none |

### Document content version

신규 문서의 `version`은 `0.1.0`으로 시작하며, 증가 단위는 아래 Version objects 규칙을 따릅니다. 변경된 문서의 `version`은 병합 기준(merge base)의 동일 경로 문서보다 숫자 우선순위가 높아야 합니다. `check-document-metadata.py --mode check-changed`는 우선순위가 같으면 `version-unchanged`, 낮으면 `version-downgrade`를 보고합니다. 신규 문서, 양쪽 중 어느 한쪽에 유효한 `version`이 없는 문서, 병합 기준에 존재하지 않는 경로(이름 변경은 추측하지 않음), 그리고 내용이 기준과 동일한 경로는 비교 대상에서 제외됩니다. `status`, `updated`, `reviewed_at`, `next_review_at`에만 국한된 편집은 내용 변경이 아니므로 새 버전이 필요하지 않습니다. 적절한 증가 수준(MAJOR/MINOR/PATCH)의 판단은 리뷰에서 확인하며, 생명주기 상태는 본문 버전과 독립적입니다. Artifact 번호, 번호 기준선 또는 리셋, Task 완료, PR 병합은 버전 이벤트가 아니며 `version`을 설정하거나 초기화하지 않습니다.

### Version objects

아래 표의 각 버전은 단일 원천에서 작성하며 다른 모든 소비자는 이를 읽기만 합니다. SemVer 문자열은 `v` 접두사와 선행 0이 없는 SemVer 2.0.0 형식(`MAJOR.MINOR.PATCH`, 선택적 prerelease `-rc.1` 및 build metadata `+build.7`)을 따릅니다. 우선순위 비교 시 build metadata는 무시하고 prerelease는 정식 릴리스보다 낮게 평가하며, 단순 문자열이나 실수 비교는 금지합니다. 문서 및 계약 버전은 prerelease와 build metadata가 없는 순수 숫자 형식 `MAJOR.MINOR.PATCH`만 허용하며 Stage 99 스키마가 그 외 형식을 거부합니다. 제품·릴리스 버전은 전체 SemVer를 유지합니다. 모든 소비자는 단일 파서·비교기 `scripts/lib/document_governance/semver.py`(`compare_semver`, `version_change_code`, `check_version_change`)를 공유하며 `scripts/operations/release.py`나 문서 버전 검사기가 별도 사본을 두지 않습니다. 변경된 객체는 기준보다 높은 우선순위를 가져야 합니다(동일 `version-unchanged`, 하락 `version-downgrade`, 누락 `version-missing`). 릴리스 배포·태그·CHANGELOG·백포트 절차는 [Release Runbook](../../05.operations/03.runbooks/10.platform-and-backup/0009-release-management.md)과 `release.py`가 소유합니다. 제품 버전 행은 `check-changed`에서 `version` 필드만 검사하며, 변경 시 유효하고 기준보다 낮지 않은 SemVer여야 하고 다른 편집이 있어도 제품 버전 자체를 올리지 않을 수 있습니다.

버전 관리 문서나 계약을 변경할 때는 기존 유효 생산자·소비자(필수 키, 섹션, 표 열, 관계, 생명주기 상태, 의미, 진단, 출력 형태)와의 호환성을 검토합니다.

- **MAJOR**: 기존 유효 생산자 또는 소비자가 깨지는 변경(모든 소비자가 함께 이동하더라도 기존 인터페이스가 깨지면 MAJOR 적용). MINOR와 PATCH를 0으로 초기화합니다.
- **MINOR**: 하위 호환성을 유지하는 기능·항목 추가. PATCH를 0으로 초기화합니다.
- **PATCH**: 소비자 계약을 유지하는 수정·정정.

동일한 규칙을 `0.x` 버전에도 적용합니다. 승인 제출 전에 변경안에 증가 규칙을 반영하고, 소유자 승인은 문서 생명주기를 통해 기록합니다. 생명주기 메타데이터 승인만 수행할 때는 콘텐츠 버전을 유지합니다. 영향받는 소비자와 호환성 증거는 현재 Task에 기록합니다. 숫자 버전 문법은 `semver.py`가 정본이며 독립 Stage 99 스키마가 이를 미러링하고, Registry 회귀 테스트가 스키마 사본과 Python 문법의 일치(말미 개행 거부 포함)를 검증합니다.

| Object ID | Version field | Current value | Rule | Canonical source | Producer | Consumers | Compatibility surface | Deploy unit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `document-content` | frontmatter `version` | per document | Numeric value; the rule above, checked by `check-document-metadata.py --mode check-changed` | The document's own frontmatter | The document's writer | `01.contracts/document-frontmatter.schema.json`, metadata validator | The keys, sections, tables, states and link directions its profile's consumers read | The document |
| `new-document-start` | Registry `common.template_initial_version` | `0.1.0` | Numeric value | [`docs/99.templates/registry.json`](../../99.templates/registry.json) | Stage 99 owner | Profile schema, template checks | The first version a new document carries | The Registry |
| `common-form-contract` | Registry `common.common_form_contract.contract_version` | `1.0.0` | Numeric version; `contract_id` holds `COMMON-DOC-FORM-1` separately | [`docs/99.templates/registry.json`](../../99.templates/registry.json) | Stage 99 owner, adopting the shared contract | `template_definition.py` | The common H1, H2 and H3 form and the empty-section rule | The shared contract, adopted per workspace |
| `role-design-contract` | Registry `common.role_design_contract.contract_version` | `4.1.0` | Numeric version; `contract_id` holds `workspace-document-role-design`, and `source_sha256` and `schema_sha256` pin the tracked core and its schema | [`docs/99.templates/01.contracts/document-role-design.json`](../../99.templates/01.contracts/document-role-design.json) | Stage 99 owner, adopting the shared core on the owner's decision of 2026-11-17 | `template_definition.py`, `check-document-metadata.py --mode check-contracts` | The H2, H3, requiredness and table columns of each template role that declares `core_role` | The shared core, adopted per workspace |
| `document-core-contract` | Registry `common.document_core.contract_version` | `1.1.1` | Numeric version; the shared core is adopted byte for byte and `source_sha256` pins it | [`docs/99.templates/01.contracts/common-document-contract.json`](../../99.templates/01.contracts/common-document-contract.json) | The four workspaces' shared contract, adopted by the Stage 99 owner | `common_document.py`, `metadata/reference.py`, `template_definition.py` | Common H2/H3 names, order, section rules and payload kinds | The Registry |
| `reference-contract` | `reference-contract.json` `version` | `1.0.0` | Numeric version; the shared contract is adopted unchanged | [`docs/99.templates/01.contracts/reference-contract.json`](../../99.templates/01.contracts/reference-contract.json) | The four workspaces' shared contract, adopted by the Stage 99 owner | `reference_direction.py` | Reference classes, rules REF-001 to REF-010 and the transition contract | The shared contract, adopted per workspace |
| `reference-adoption` | `reference-adoption.json` `contract_version` and `phase` | `1.0.0`, `current` | Binds one contract version; `phase` is `current`, so no pending-disposition row is allowed | [`docs/99.templates/01.contracts/reference-adoption.json`](../../99.templates/01.contracts/reference-adoption.json) | Stage 99 owner | `reference_direction.py` | Local classes and the exact pending-disposition list | This workspace |
| `payload-encoding-adapter` | Registry `common.document_core.payload_adapter.adapter_version` | `2.0.1` | Numeric version; the adapter lists the core versions it encodes; 2.0.0 writes role sections at H2/H3 and keeps the marker only for reading the recorded 1.x form | [`docs/99.templates/01.contracts/document-payload-encoding.json`](../../99.templates/01.contracts/document-payload-encoding.json) | Stage 99 owner | `common_document.py`, `metadata/reference.py`, `ci_gate_contract.py` | The current Markdown form, and the marker, heading shift and deep-heading annotation of the recorded form | The Registry |
| `legacy-form-contract` | Registry `common.contract_version` | `1.0.0` | Numeric version; `common.contract_id` holds the existing legacy identity | [`docs/99.templates/registry.json`](../../99.templates/registry.json) | Stage 99 owner | `template_definition.py` | The legacy form for roles without common subsections | The Registry |
| `template-definition-projection` | Stage 99 projection schema | `3.0.0` | Major change for the split output fields | [`docs/99.templates/01.contracts/template-definition.schema.json`](../../99.templates/01.contracts/template-definition.schema.json) | Stage 99 owner | `template_definition.py`, body validator | The projected role definition, including the identity and version fields | Stage 99 template definitions |
| `vocabulary-contract` | Registry `common.vocabulary_contract.version` | `3.0.1` | Numeric value; the first adoption, from package label `v14.5`, is 1.0.0, by the owner's decision recorded in a retired Spec task; the owner approved adopting the shared 3.0.1 on 2026-11-15, and `source_label` names the adopted source | [`docs/99.templates/registry.json`](../../99.templates/registry.json) | Glossary owner | Glossary `Contract Version` column, `vocabulary_contract_findings` | The common Term IDs, names, order and meanings | The shared contract, adopted per workspace |
| `registry-serialization` | Registry `schema_version` | `3` | Integer format epoch; the profile schema pins the current epoch and Git revisions use their committed schema | [`docs/99.templates/registry.json`](../../99.templates/registry.json) | Stage 99 owner | Profile schema, `registry.py` | The JSON structure the profile schema and `registry.py` read | The Registry |
| `product-release` | release version, tagged as `v` plus the version, and CHANGELOG | per release | SemVer; the `v` belongs to the tag, not the value; publication rules are owned by the Release Runbook and checked by `scripts/operations/release.py` | `CHANGELOG.md` dated heading, then the tag | The release workflow, through `release.py` | Release Runbook and the release workflow | The repository's published release | One tagged release |
| `product-opsflow-smtp` | `version` in `package.json` | `0.1.0` | SemVer value, checked by `check-document-metadata.py --mode check-changed`; `package-lock.json` mirrors it | `infra/07-workflow/n8n/workloads/manifest-outbox-notifier/nodes/OpsflowSmtp/package.json` | The node package's maintainer | npm, `package-lock.json` | The n8n node's parameters, credentials and outputs | The n8n community node package |

버전이 아닌 항목: `common.contract_id` 등 계약 식별자, `lifecycle_generation` 카운터, Artifact 번호 및 identity-space 기준선, `v14.7` 같은 입력 패키지 레이블. Task 완료, 병합, Q-07 재번호 부여는 위 버전 값을 변경하지 않습니다.

### Enforcement

- `python scripts/validation/check-document-metadata.py --mode check-changed`
- 릴리스 버전 검증: `python scripts/operations/release.py`

#### Limits

Enforcement 열에 지정된 검사기가 해당 규칙을 검증하며, 나머지 규칙은 자동 검사기가 없거나 정책에 명시된 리뷰·수동 기록에 의존합니다.

- 작성 규칙 미지정 항목: R1, R4, R5.
- 버전 규칙 미지정 항목: R6, R7, R8, R10, R11, R16, R18, R19, R20, R21, R22, R23, R24, R25, R26, R27, R29.
- 리뷰 또는 수동 기록 의존 항목: R3, R17.
- 적절한 버전 증가 수준 판정은 리뷰에 맡기며, 제품 버전 외의 표 행은 자동 값 비교 게이트가 없습니다.
- Enforcement/Mechanisms와 예외 섹션의 서술은 규범 규칙 표 외부에 위치합니다.

## 상태 전이 및 승인 절차

### Owner

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 리뷰합니다([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

### Review Triggers

변경은 Task 증거와 함께 제자리 반영합니다. 관련 문서:

- [Documentation protocol](0003-documentation-protocol.md)
- [SDLC](0006-sdlc.md)
- [Stage authoring matrix](../01.project/0002-stage-authoring-matrix.md)
- [Stage 99 registry](../../99.templates/registry.json)

## 예외 처리 및 만료 규칙

이 정책 자체는 예외를 부여하지 않으며, 별도 승인 작업은 [Approval boundaries](../04.quality/0001-approval-boundaries.md)를 따릅니다.
