---
title: "Document Relations"
version: "2.0.4"
type: "governance/workspace-process-policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-PRC-0001"
created: "2026-12-01"
---

# Document Relations

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

#### Objective

Keep one reference direction per document kind: which documents may link to which, how a link is typed and which relation a link or metadata key records.

#### Authority

This policy is the canonical owner of document reference direction, link types and document relations under [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence). [Documentation protocol](0003-documentation-protocol.md) owns the other document authoring rules.

#### Applies To

Links and relation records in governed documents, and the entry route for documents outside `docs/`.

#### Exclusions

A provider-owned runtime projection is exempt. Operator-created files under `secrets/` and the body of a terminal Task at a registered Task path are outside the fenced-path check of `check-document-links.py`.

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
| DOCUMENT-RELATIONS-R40 | Reference contract | Required: adopt `docs/99.templates/01.contracts/reference-contract.json` (WORKSPACE-REFERENCE-POLICY 1.0.0) unchanged; `reference-adoption.json` holds only this workspace's phase, local classes and pending-disposition list | `test_reference_direction` pins the contract ID and version | none |
| DOCUMENT-RELATIONS-R41 | Durable document (any tracked Markdown outside `docs/02.architecture`, `docs/03.specs`, `docs/90.references`, `docs/98.*` and `_workspace`) | Forbidden: a link, image, autolink, HTML `href`/`src`, a URL to this repository's files, a frontmatter path or a frontmatter relation (`parent_ids`, `supersedes`, `superseded_by`) into `docs/02.architecture` or `docs/03.specs` (REF-001) or into `_workspace` (REF-003) | `check-document-links.py --mode direction` | none |
| DOCUMENT-RELATIONS-R42 | Stage-root navigation | Allowed: a README links `docs/02.architecture`, `docs/03.specs` or their `README.md` without an anchor; any other source fails REF-005 | `check-document-links.py --mode direction` | none |
| DOCUMENT-RELATIONS-R43 | Spec, Plan or Task | Allowed: relations inside its own package and to durable owners; forbidden: a reference into another package from any source outside it (REF-008) | `check-document-links.py --mode direction` | none |
| DOCUMENT-RELATIONS-R44 | Temporary architecture | Allowed: relations inside `docs/02.architecture` and to durable owners; forbidden: a reference into it from outside (REF-010) | `check-document-links.py --mode direction` | none |
| DOCUMENT-RELATIONS-R45 | Pre-existing temporary-source reference | Allowed: only an exact row (source path, source content hash, target, anchor, owner, authority, P17) in the adoption binding while `phase` is `precutover`; after adoption the list may only lose rows against the merge base, and `remove_at` is always `P17`; each listed reference is printed and reported as `PENDING_DISPOSITION`, never PASS, and both gates record that status in their evidence (VALIDATION-ROUTING R145); a durable source, a changed source, a new or re-hashed row, an ambiguous artifact ID or `phase: current` fails | `check-document-links.py --mode direction`; `test_reference_direction` | none |
| DOCUMENT-RELATIONS-R46 | Durable profile in the Registry | Required: `allowed_parent_profiles` names durable profiles only (policy: requirements package; guide: policy or runbook; runbook: guide or policy) | `check-document-links.py --mode direction` refuses a temporary parent; `check-document-metadata.py` enforces the allowed profiles | none |
| DOCUMENT-RELATIONS-R47 | Git history named as the content or recovery source of a durable rule (REF-004) | Forbidden | Review; no deterministic check | none |
| DOCUMENT-RELATIONS-R48 | A durable document relies on a revision-addressed reference (commit-pinned URL, commit and path, or past Git state) | Required: state the current content the reader needs in the document itself; the commit and tag history of managed heads and tags was reset to a new lineage on 2026-12-16 (P17), so such a reference is a pointer only and never a recovery source | Review; no deterministic check | none |
| DOCUMENT-RELATIONS-R49 | Registry and schema bindings, document tables and checks that record a relation | Required: consume the same direction as R41-R46; progress links inside a temporary package stay allowed (R43) | `check-document-links.py --mode direction` for links; review for tables | none |

###### Entry point for documents outside `docs/`
<!-- core-payload-level:5 -->

Inside `docs/`, a document may link to Stage 99 templates and Stage 05
operations documents for their shape or procedure; anything else it relies on
is written in the document itself rather than replaced by a link.

Outside `docs/`, README navigation and directory-purpose routes are allowed.
Do not link to individual numbered-stage documents or depend on them for current
agent instructions. State the current rule in its canonical governance or fact
owner and route readers through an appropriate README. An artifact ID, plain
path, or former approval is not a substitute for that current rule.

`leaf.docs-traceability` enforces deterministic link findings through the
`entrypoint` mode of `check-document-links.py`, reading tracked Markdown plus
`llms.txt`. It normalizes relative and absolute paths, this repository's GitHub
blob/raw URLs, percent encoding, case, separators and anchors, including
reference Markdown, HTML, wiki and fenced clickable forms. It does not infer
semantic authority from prose. Review current authority dependence separately:
literal output-path examples, negative test controls and dated historical
provenance may remain when they do not direct current behavior. A code fence
alone does not exempt a clickable stage-document route.

Machine access is narrowly scoped: document-governance validators consume the
Stage 99 registry and schemas to validate profiles and lifecycle; approved
stage authoring reads the selected registered template to create that document;
the Compose validator and `scripts/lib/ops/compose_start.py` read the
profile-vocabulary machine section of policy 0078 to validate selections (including `scripts/lib/document_governance/operations_catalog.py`, reached through `check-operations-catalog.py` and `scripts/operations/lab.py`); `scripts/hardening/check-all-hardening.sh` reads the exact
security Requirement input to assert its trace link to the OpenBao policy. These are
validation data reads, not imports of agent instructions.
These exceptions identify kind, consumer, necessity and
scope; they grant no stage-wide link exemption or policy authority. Any new
machine input must establish the same four facts at its owning consumer.

Reading governing Requirements, Architecture, the approved Spec and current
Task during authorized execution remains required by bootstrap. Such scoped
reads, investigation, and docs-internal traceability are not outside-docs
instruction dependencies. Links inside `docs/` keep their existing rules;
[Document Retention and Retirement](0003-documentation-protocol.md#document-retention-and-retirement) governs
retired identities.

###### Link types and document relations
<!-- core-payload-level:5 -->

Every link in a governed document has one of four types, and every link points
forward from the document that writes it. A link never asks its target to
write a link back. The author assigns the type and the reviewer confirms it.
An inline link's title carries the type, such as
`[Run](https://github.com/<owner>/<repo>/blob/<commit>/<path> "evidence")`; an
untitled link is a Normative or Navigation link, so existing links keep their
meaning without a title. The title is a link type (`normative`, `evidence`,
`historical` or `navigation`), a semantic relation the
[documentation protocol](0003-documentation-protocol.md#role-specific-authoring)
names, or a relation followed by a type, and no other title is used.

| Type | Required | Authority | Pinned version | When the target is removed or moved |
| --- | --- | --- | --- | --- |
| Normative | Yes | The target governs the linked meaning | Current target | Update the consumer in the same change |
| Evidence | Yes | None: it supports a claim | A revision or content hash | Keep the pinned reference |
| Historical | No | None: it explains lineage | A revision | Turn the link into plain text |
| Navigation | Yes | None: it routes a reader | Current target | Update the consumer in the same change |

A required link must resolve. An evidence link whose target may later be
deleted uses a revision-addressed form, such as a commit-pinned repository URL
or a commit and path in plain text, because a relative link to a deleted file
cannot stay resolved. Such a revision is a pointer, not a recovery source:
the commit and tag history of managed heads and tags was reset to a new lineage
on 2026-12-16 (P17), while GitHub pull request refs, server caches and other clones are not
guaranteed to be erased. A durable document therefore states the current
content it relies on instead of sending the reader to past Git state (R47,
R48). A link titled `evidence` is a commit-pinned `https://`
URL, whose path holds a 40-character commit. Before a document is deleted or moved, the author sorts
its inbound consumers by link type and handles each as the last column says,
and the reviewer confirms that sorting. Vault wiki links are a separate
profile and are not typed this way. The Vault owner converts them outside this
repository, which has no wiki converter. A governed document uses relative
Markdown links.

Seven relations connect documents, one per meaning of the shared contract;
none stands in for another. Each one has a relation ID, one direction and its
writers. A writer is a frontmatter key or link type, scoped to one profile as
`profile:ref` where the same key means different things in different
profiles, or a registered H3 named `profile:H2/H3`. The last column names the
check for each kind of writer, not for the relation as a whole.

| Relation | ID | Direction | Writer | Check that validates the writer |
| --- | --- | --- | --- | --- |
| Authority | `rel.authority` | Consumer to owner | Normative links | `check-document-links.py`: the link resolves |
| Structural Ownership | `rel.structural-ownership` | Child to parent | `parent_ids` of a Plan, Task, data model contract, research or audit member, and postmortem | `check-document-metadata.py`: `parent_ids` are valid |
| Constraint | `rel.constraint` | Change to constraint | `parent_ids` of a Requirements package, Architecture description, ADR and Spec; Spec `Owning Requirements`, or `Goal` from lifecycle generation 8, as prose | `check-document-metadata.py` for `parent_ids`; the prose is checked by review |
| Traceability | `rel.traceability` | Record to source | Task `Results` rows and a Task's evidence links; `parent_ids` of research, audit, data, guide, runbook, operations policy, incident and generated documents | `check-document-corpus-lifecycle.py` for Evidence rows; `check-document-links.py` for links; `check-document-metadata.py` for `parent_ids` |
| Promotion | `rel.promotion` | Plan to target owner | Plan `Durable Meaning` and `Owner and Receipt`, or `Durable Owners` and `Consumer Updates` from lifecycle generation 8 | None: the reviewer applies the [SDLC](0006-sdlc.md#sequence) promotion rule |
| Supersession | `rel.supersession` | Successor to predecessor | Frontmatter `supersedes`; the product ADR `선택과 근거` section, whose `Decision` / `Authority and Effect` keeps a `Supersession` heading | `check-document-metadata.py` for the key; the section is checked by review |
| Change Impact | `rel.change-impact` | Owner to consumer | None: derived from Authority, Constraint and Structural Ownership | `check-document-links.py --impact` reports it; the reviewer decides which consumers change |

The frontmatter `owner` names an accountable person, not a related document,
and historical and navigation links carry no relation; their link types above
still govern them. A Stage 01 or Stage 02 document holds its basis and
supersession records in its lineage section: `Traceability` in a Requirement
Package, `Decisions and Adoption` / `Adoption Boundaries` in a workspace
Architecture Description, `지속 운영 문서 승격 계획` in a product Architecture
Description and `Decision` / `Authority and Effect` in an ADR. A
`Traceability` heading is a section name, not the `rel.traceability` relation.

Only the side the Writer column names records a relation, and no document
keeps a manual reverse-state table. Reverse lookups, such as the children of a
parent or the consumers of an owner, and Change Impact are derived from those records when a document is removed or
moved: `check-document-links.py --impact <path>` reports the documents whose
`parent_ids` or `supersedes` name it, the documents with an untitled or
`normative` link to it (a folder link reaching its README), and the
transitive closure over the first and third; it fails on nothing it finds,
exits 2 when the path is not a current document and 1 on unreadable input. An untitled link may be navigation, so the
reviewer still decides which consumers the change affects. The one retained reverse
field is `superseded_by`, the single reciprocal successor of `supersedes`, as
[Authoring Rules](0003-documentation-protocol.md#authoring-rules) item 9 keeps it. Making it an array
requires a coordinated graph and lineage contract change. A Registry
`template_roles[*].consumer_paths` list is not a document relation: it is the
TemplateDefinition enumeration of the consumers found for that role, a
`test_registry` test requires each entry to be a tracked file, and whether
each still reads the role is checked by review.

The Registry `common` section binds these definitions as `link_types`,
`link_profiles` and `document_relations`, and each relation's `owner` names
the check in the last column, or the policy that owns the rule where there is
none. The schema
pins every relation ID and direction and every link-type and link-profile
value; writers, owners and retained reverse fields are checked by the
validator below, not pinned. The Registry validator also rejects a
missing contract, a writer that names an undeclared frontmatter key, link type
or relation, a profile or key a scoped writer does not have, or an unregistered
profile H3, a relation derived from itself,
an owner path that does not exist, and a retained reverse field that is not a frontmatter key. The
checkers enforce that links resolve, that metadata keys and `parent_ids` are
valid, that this Registry binding is valid, and, in
`check-document-links.py --mode alignment`, that a link title is a
known type or relation and that a link titled `evidence` is commit-pinned. Whether an
untitled link is Normative or Navigation, and whether an author chose the
right type, stay a review. Full link validation is local-only by rule;
hosted CI runs only `leaf.docs-reference-direction`. Existing links are not retyped by this rule.

##### Enforcement

###### Mechanisms
<!-- core-payload-level:4 -->

- `python scripts/validation/check-document-links.py --mode all` (links, entry
  points, fenced command paths, navigation, language)
- `python scripts/validation/check-document-metadata.py --mode check-active`
- `python scripts/validation/check-document-links.py --mode direction` (reference direction under the adopted contract; hosted CI runs it as `leaf.docs-reference-direction` in the documents job, and the local-only `leaf.docs-traceability` runs it within `--mode all`; the other link modes stay local-only)

###### Limits
<!-- core-payload-level:4 -->

Named checks cover the rules whose Enforcement names one; the other rules name no check, and the manual rules rest on the review or manual record the policy names for them.

- Entry points: no named check (R1, R2, R3, R6, R7, R10, R11, R12, R13, R14).
- Links: no named check (R15, R16, R17, R22, R25, R26, R27, R30, R31, R32, R33, R35, R36, R39).
- Rest on review or a manual record, as the policy states: R5, R8, R18, R20, R24, R29, R34.
- Authority dependence of outside-docs text on stage documents is not inferred by `check-document-links.py` and is reviewed separately.
- Whether an untitled link is Normative or Navigation and whether an author chose the right type stay a review; full link validation is local-only by rule, and hosted CI runs only `leaf.docs-reference-direction`.
- `check-document-links.py --impact` reports reverse lookups and Change Impact but fails on nothing it finds; the reviewer decides which consumers change.
- Reference direction (R41-R46, and R49 for links) is checked by `--mode direction`; REF-004 (R47) and the current-content rule (R48) rest on review; REF-006 has no case because templates use typed placeholders; REF-007 has no public content here.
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
