---
title: "Document Versioning"
version: "2.0.2"
type: "governance/workspace-process-policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-PRC-0002"
created: "2026-12-01"
---

# Document Versioning

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

#### Objective

Keep one version grammar and one increment rule for document and contract versions, separate from lifecycle status.

#### Authority

This policy is the canonical owner of the document and contract version grammar, increment classification and the relation of contract versions to document body versions under [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence). [Documentation protocol](0003-documentation-protocol.md) owns the other document authoring rules.

#### Applies To

The `version` of governed documents, Stage 99 contract versions and the registered versioned objects.

#### Exclusions

Lifecycle-only edits to `status`, `updated`, `reviewed_at` and `next_review_at` need no new version.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 규범 규칙 표 (Rule ID · 조건 · 요구사항 · 강제 수단 · 증거)

##### Rules

###### Requirements
<!-- core-payload-level:4 -->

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

###### Document content version
<!-- core-payload-level:5 -->

A new document starts its `version` at `0.1.0`. Choose the increment under Version objects below. A changed document's `version` has higher numeric precedence than the same path at the merge base: `check-document-metadata.py --mode check-changed` reports `version-unchanged` for equal precedence and `version-downgrade` for lower precedence. A new document, a document without a valid `version` on either side, a path Git does not show at the merge base (a rename is never guessed) and a path whose content is the base content are not compared. An edit confined to the lifecycle keys `status`, `updated`, `reviewed_at` and `next_review_at` is no content change, so it needs no new version. Which increment a change needs is left to review. Lifecycle status is independent of this content version. An artifact number, a numbering baseline or its reset, a Task completion and a pull request merge are not version events; none of them sets or resets a `version`.

###### Version objects
<!-- core-payload-level:5 -->

Each version below has one authored value; every other place reads it. A
SemVer value is a SemVer 2.0.0 string: `MAJOR.MINOR.PATCH`, with no `v`
prefix and no leading zeros, optionally followed by a prerelease (`-rc.1`) and
build metadata (`+build.7`). A numeric prerelease identifier has no leading
zero. Precedence ignores build metadata and puts a prerelease below its
release, and is never compared as text or a number. A document or contract
version (the document content, new document start, common form and
vocabulary contract rows) is a numeric value: exactly `MAJOR.MINOR.PATCH`
with no prerelease or build metadata, as the shared vocabulary and decision
Q03 set; the Stage 99 schemas reject anything else. Product and release
versions keep full SemVer values. One parser and comparator
serves every consumer: `scripts/lib/document_governance/semver.py`
(`compare_semver`, `version_change_code`, `check_version_change`), imported by
`scripts/operations/release.py` and by the document `version` check, neither
of which keeps a copy. The one change rule is that a changed object's version
has higher precedence than its base: equal precedence is `version-unchanged`,
lower is `version-downgrade`, and a missing side is `version-missing`. Release
publication, its tags, CHANGELOG and backport handling belong to the
[Release Runbook](../../05.operations/03.runbooks/10.platform-and-backup/0009-release-management.md) and `release.py`, which reuse this parser rather than a copy; this
policy states no publication procedure. The document check applies it as the Document content row
states. Document MAJOR changes reset MINOR/PATCH to zero; MINOR changes reset PATCH. Structure or meaning that breaks an existing valid consumer is MAJOR; compatible additions are MINOR and compatible corrections are PATCH. Product SemVer keeps its separate rules. A product version row is checked in the same `check-changed` run, by
its `version` field only: a changed value must be a valid SemVer value not
lower than the merge base (`version-malformed`, `version-downgrade`), and an
unchanged value with other edits to the file is allowed, because the product
releases on its own cadence. The other rows have no gate that compares a
changed value; their change is reviewed against the Compatibility surface.

The Canonical source column is the one authored place; the Producer writes it,
and the Compatibility surface is what its consumers depend on, so a change
there decides the increment. A product version rises only with its own
product's change; a documentation change raises no other object's version.

For a versioned document or contract, review the proposed change against the
prior valid producers and consumers. Include required keys, sections, table
columns, relations, lifecycle states, meaning, diagnostics and output shape
when they are part of the contract.

- **MAJOR** when a prior valid producer or consumer breaks. Reset MINOR and
  PATCH to zero. Moving all consumers together still requires a MAJOR increase
  if the old interface breaks.
- **MINOR** for a compatible addition. Reset PATCH to zero.
- **PATCH** for a correction that preserves the consumer contract.

The same rules apply to `0.x` versions. Apply them to the proposed
content before submitting that revision for approval. Record the owner's
approval of that revision through the document's lifecycle. An
approval limited to lifecycle metadata keeps the content version.

Record the affected consumer and the compatibility evidence in the current
Task. An accepted contract change receives its own revision. A new
observation follows the document content rule, and a lifecycle-only edit
follows the lifecycle exception.

The numeric grammar is authored in `semver.py`. The standalone Stage 99
schemas mirror it for schema consumers. The Registry regression checks
the copies against the Python grammar, including rejection of a final newline.

| Object ID | Version field | Current value | Rule | Canonical source | Producer | Consumers | Compatibility surface | Deploy unit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `document-content` | frontmatter `version` | per document | Numeric value; the rule above, checked by `check-document-metadata.py --mode check-changed` | The document's own frontmatter | The document's writer | `contracts/document-frontmatter.schema.json`, metadata validator | The keys, sections, tables, states and link directions its profile's consumers read | The document |
| `new-document-start` | Registry `common.template_initial_version` | `0.1.0` | Numeric value | `docs/99.templates/registry.json` | Stage 99 owner | Profile schema, template checks | The first version a new document carries | The Registry |
| `common-form-contract` | Registry `common.common_form_contract.contract_version` | `1.0.0` | Numeric version; `contract_id` holds `COMMON-DOC-FORM-1` separately | `docs/99.templates/registry.json` | Stage 99 owner, adopting the shared contract | `template_definition.py` | The common H1, H2 and H3 form and the empty-section rule | The shared contract, adopted per workspace |
| `role-design-contract` | Registry `common.role_design_contract.contract_version` | `4.1.0` | Numeric version; `contract_id` holds `workspace-document-role-design`, and `source_sha256` and `schema_sha256` pin the tracked core and its schema | `docs/99.templates/01.contracts/document-role-design.json` | Stage 99 owner, adopting the shared core on the owner's decision of 2026-11-17 | `template_definition.py`, `check-document-metadata.py --mode check-contracts` | The H2, H3, requiredness and table columns of each template role that declares `core_role` | The shared core, adopted per workspace |
| `document-core-contract` | Registry `common.document_core.contract_version` | `1.1.1` | Numeric version; the shared core is adopted byte for byte and `source_sha256` pins it | `docs/99.templates/01.contracts/common-document-contract.json` | The four workspaces' shared contract, adopted by the Stage 99 owner | `common_document.py`, `metadata/reference.py`, `template_definition.py` | Common H2/H3 names, order, section rules and payload kinds | The Registry |
| `reference-contract` | `reference-contract.json` `version` | `1.0.0` | Numeric version; the shared contract is adopted unchanged | `docs/99.templates/01.contracts/reference-contract.json` | The four workspaces' shared contract, adopted by the Stage 99 owner | `reference_direction.py` | Reference classes, rules REF-001 to REF-010 and the transition contract | The shared contract, adopted per workspace |
| `reference-adoption` | `reference-adoption.json` `contract_version` and `phase` | `1.0.0`, `current` | Binds one contract version; `phase` is `current`, so no pending-disposition row is allowed | `docs/99.templates/01.contracts/reference-adoption.json` | Stage 99 owner | `reference_direction.py` | Local classes and the exact pending-disposition list | This workspace |
| `payload-encoding-adapter` | Registry `common.document_core.payload_adapter.adapter_version` | `1.0.1` | Numeric version; the adapter lists the core versions it encodes, and its marker literal stays fixed | `docs/99.templates/01.contracts/document-payload-encoding.json` | Stage 99 owner | `common_document.py`, `metadata/reference.py`, `ci_gate_contract.py` | This workspace's Markdown marker, heading shift and deep-heading annotation | The Registry |
| `legacy-form-contract` | Registry `common.contract_version` | `1.0.0` | Numeric version; `common.contract_id` holds the existing legacy identity | `docs/99.templates/registry.json` | Stage 99 owner | `template_definition.py` | The legacy form for roles without common subsections | The Registry |
| `template-definition-projection` | Stage 99 projection schema | `3.0.0` | Major change for the split output fields | `docs/99.templates/01.contracts/template-definition.schema.json` | Stage 99 owner | `template_definition.py`, body validator | The projected role definition, including the identity and version fields | Stage 99 template definitions |
| `vocabulary-contract` | Registry `common.vocabulary_contract.version` | `3.0.1` | Numeric value; the first adoption, from package label `v14.5`, is 1.0.0, by the owner's decision recorded in a retired Spec task; the owner approved adopting the shared 3.0.1 on 2026-11-15, and `source_label` names the adopted source | `docs/99.templates/registry.json` | Glossary owner | Glossary `Contract Version` column, `vocabulary_contract_findings` | The common Term IDs, names, order and meanings | The shared contract, adopted per workspace |
| `registry-serialization` | Registry `schema_version` | `3` | Integer format epoch; the profile schema pins the current epoch and Git revisions use their committed schema | `docs/99.templates/registry.json` | Stage 99 owner | Profile schema, `registry.py` | The JSON structure the profile schema and `registry.py` read | The Registry |
| `product-release` | release version, tagged as `v` plus the version, and CHANGELOG | per release | SemVer; the `v` belongs to the tag, not the value; publication rules are owned by the Release Runbook and checked by `scripts/operations/release.py` | `CHANGELOG.md` dated heading, then the tag | The release workflow, through `release.py` | Release Runbook and the release workflow | The repository's published release | One tagged release |
| `product-opsflow-smtp` | `version` in `package.json` | `0.1.0` | SemVer value, checked by `check-document-metadata.py --mode check-changed`; `package-lock.json` mirrors it | `infra/07-workflow/n8n/workloads/manifest-outbox-notifier/nodes/OpsflowSmtp/package.json` | The node package's maintainer | npm, `package-lock.json` | The n8n node's parameters, credentials and outputs | The n8n community node package |
| `product-hermes-publisher` | `version` in `pyproject.toml` | `1.0.0` | SemVer value, checked by `check-document-metadata.py --mode check-changed` | `infra/07-workflow/n8n/workloads/hermes-blog-ingestion/pyproject.toml` | The workload's maintainer | The Python build backend; installation reads only `requirements.lock` | The publisher's command line and the payloads it reads and writes | The hermes-blog-ingestion workload |
| `product-storybook-nextjs` | `version` in `package.json` | `0.1.0` | SemVer value, checked by `check-document-metadata.py --mode check-changed` | `labs/storybook/nextjs/package.json` | The Storybook app's maintainer | npm, `package-lock.json` | The Storybook app's build outputs and exported design artifacts | The Storybook Next.js app |
| `product-storybook-ui` | `version` in `package.json` | `0.2.0` | SemVer value, checked by `check-document-metadata.py --mode check-changed` | `labs/storybook/nextjs/packages/ui/package.json` | The UI package's maintainer | The Storybook app's workspace dependency | The exported components, props and design tokens | The `@hy-home/storybook-ui` workspace package |

Not versions: `common.contract_id` and other contract identifiers, the
`lifecycle_generation` counter, artifact numbers and identity-space
baselines, and input-package labels such as `v14.7`. A Task completion, a
merge or a Q-07 renumbering changes none of the values above.

##### Enforcement

###### Mechanisms
<!-- core-payload-level:4 -->

- `python scripts/validation/check-document-metadata.py --mode check-changed`
- `python scripts/operations/release.py` for release versions

###### Limits
<!-- core-payload-level:4 -->

Named checks cover the rules whose Enforcement names one; the other rules name no check, and the manual rules rest on the review or manual record the policy names for them.

- Authoring: no named check (R1, R4, R5).
- Versions: no named check (R6, R7, R8, R10, R11, R16, R18, R19, R20, R21, R22, R23, R24, R25, R26, R27, R29).
- Rest on review or a manual record, as the policy states: R3, R17.
- Which version increment a change needs is left to review, and version rows other than the product version have no gate that compares a changed value.
- Rules stated under Enforcement and Mechanisms, and the Exceptions section, are outside the table.

#### 상태 전이 및 승인 절차

##### Ownership

###### Owner
<!-- core-payload-level:4 -->

`@buenhyden` approves changes; `rules-engineer` reviews them ([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

###### Review Triggers
<!-- core-payload-level:4 -->

Changes land in place with Task evidence; related documents:

- [Documentation protocol](0003-documentation-protocol.md)
- [SDLC](0006-sdlc.md)
- [Stage authoring matrix](../01.project/0002-stage-authoring-matrix.md)
- Stage 99 registry (`docs/99.templates/registry.json`)

#### 예외 처리 및 만료 규칙

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

No exception is granted here; a separately authorized operation follows [Approval boundaries](../04.quality/0001-approval-boundaries.md).

###### Approval and Review
<!-- core-payload-level:4 -->

None: no exception exists to approve.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
