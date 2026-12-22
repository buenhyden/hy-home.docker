---
title: "Docker Workspace Vocabulary"
version: "2.0.4"
type: "governance/workspace-glossary"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-PRJ-0001"
created: "2026-09-06"
---

# Docker Workspace Vocabulary

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the glossary payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 용어 정의 규칙

##### Overview

This file owns narrower meanings and concrete bindings in this Docker
workspace. Common Term IDs, foundation concepts and agent/provider terms
have one meaning owner in the
[Repository Vocabulary](../../../.agents/knowledge/glossary.md); this file and that one form the Repository Vocabulary pair. Lifecycle, status and runtime acceptance are defined there and not repeated here.
A local binding names its policy owner and never changes the common meaning
or grants permission to operate a service.

#### 로컬 용어 표 (용어 · 정의 · 사용 맥락 · 정본 소유자)

##### Rules

###### Local Terms
<!-- core-payload-level:4 -->

| Term | Definition | Not to Confuse | Policy Owner |
| --- | --- | --- | --- |
| Canonical location | Here a canonical source is an authored file under `docs/00.workspace/` or `.agents/`, or the Stage owner a policy names | A generated projection | [Agent governance index](../../../.agents/README.md) |
| Adoption record | This repository records each adoption, with its revision and effective date, in its own Task; a configured surface alone is tracked configuration, not adoption | Adoption by another repository | [Approval boundaries](../04.quality/0001-approval-boundaries.md) |
| Acceptance record | Acceptance is recorded only in a Task's Criterion Acceptance table; a runtime accepting a value or a risk acceptance is not Acceptance | Runtime acceptance | [SDLC](../03.process/0006-sdlc.md#sequence) |
| Retirement and archive, here | Defined by TERM-RETIREMENT and TERM-ARCHIVE in the Repository Vocabulary; the current owner holds what is kept and Stage 98 holds only its README today | A tracked archive copy | [Documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement) |
| Historical Audit ID | A key such as OPEN-01 to OPEN-14 that names an item of an earlier audit. It is not a current state, file name or issue number | A currently open work item | This vocabulary; current verdicts live in the owning Task |
| Registry file | The Registry is `docs/99.templates/registry.json` | A template | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Document Profile entry | A Registry entry binding a path pattern to a role's required frontmatter, sections, identity, lifecycle and template | Profile, gate sense | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Supersession lineage | Outside Stages 01 to 03, the newer document lists predecessors in `supersedes` and the older names its one successor in `superseded_by`; Stage 01 to 03 successors record the replaced substance in their lineage section instead: `Traceability` in a Requirement Package, `Adoption Boundaries` in a workspace Architecture Description, `지속 운영 문서 승격 계획` in a product Architecture Description, and a `Supersession` heading in an ADR's `Authority and Effect` | A one-way mention | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Resolves row | In a Task Evidence table, a later required PASS row for a shared criterion, on the same Work Unit, with the same Check (Method and Command from lifecycle generation 8), a declared equivalent one, or, when the earlier procedure was removed or replaced, a declared replacement with the same method that cites the changing commit, names the earlier non-PASS row in its `Resolves` column | Any newer PASS, or a newer review of other content | [SDLC](../03.process/0006-sdlc.md#sequence) |
| Spec Package | A directory holding one bounded change's `spec.md`, optional `plan.md`, and numbered Tasks | A long-lived requirement or design | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Identity space | The monotonic allocator for an artifact prefix; an issued number is never reused | A display order | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Reserved history | The Registry list of retired numbers per identity space in the current numbering namespace; it only grows within that namespace and is never a pointer for recovering a removed body | A removal record or a Git recovery source | [Documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement) |
| Numbering baseline | The current files and Registry from which numbers are read; the P17 cutover of 2026-12-16 renumbered documents gaplessly and reset the commit and tag history of managed heads and tags to a new lineage, so no current meaning depends on past Git history | A version event or a recovery point | [Documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement), [Document versioning](../03.process/0002-document-versioning.md) |
| Common provider | Claude, Codex and Antigravity (provider id `antigravity`); Codex stays configured but its native observations are deferred while its subscription is ended (owner decision of 2026-12-13) | A Gemini CLI or Gemini model name | [Stage authoring matrix](0002-stage-authoring-matrix.md), [Provider Registry](../../../.agents/governance/providers/registry.yaml) |
| Question budget | The limit on questions to the user per Task, whose number the interaction policy holds, summed over the parent, its children, resumes and provider changes; an answered question is not asked again | A per-agent or per-session allowance | [Approval boundaries](../04.quality/0001-approval-boundaries.md) |
| Work branch or worktree | Repository-modifying work runs on a work branch, or in its linked worktree under `.worktrees/<branch>`; temporary request files live in the ignored `.workspace/<request-id>/` | `main`, the legacy `_workspace/` or `.workspace-memory/` | [Git workflow](../03.process/0004-git-workflow.md), [Documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement) |
| Unobserved or unsupported, here | A provider or remote capability that was not observed is reported as unverified or `unconfirmed`, and a deferred or not-selected obligation as `DEFERRED` or `NOT_SELECTED` with its owner and date; none of these is a gap closed or a PASS | Completion or non-applicability | [Repository Vocabulary](../../../.agents/knowledge/glossary.md), [GitHub governance](../03.process/0005-github-governance.md) |
| Promotion receipt | The Task section connecting each acceptance criterion to its durable Stage 01, 02 or 05 or governance owner, with the target commit, consumer check, acceptance row and residual owner | Promotion itself | [SDLC](../03.process/0006-sdlc.md#sequence) |
| Tracked configuration | What a configured hook, provider surface or renderer parity proves: the setting is tracked | Adoption or a live event | [Approval boundaries](../04.quality/0001-approval-boundaries.md) |
| Fail closed | An unknown or unsafe input is preserved and reported, never auto-deleted or auto-approved | Silent skip | [Agentic policy](../../../.agents/governance/agentic.md) |
| QA | Applicable verification and review of the changed contract | Acceptance | [Quality standards](../04.quality/0002-quality-standards.md) |
| CI | Hosted validation of a named event and revision | Deployment | [GitHub governance](../03.process/0005-github-governance.md) |
| CD | Authorized artifact promotion and deployment; a changelog check or rehearsal alone is not deployment | Release Operation readiness | [Documentation protocol](../03.process/0003-documentation-protocol.md#release-evidence-boundary) |
| Workflow | GitHub event-triggered automation composed of jobs | A Spec Package workflow | `.github/workflow-contract.yml` |
| Job | One execution unit in a workflow; not necessarily a required status check | Required status check | `.github/workflow-contract.yml` |
| Required status check | A named source-bound context required by remote protection for the relevant revision | Any passing job | `.github/rulesets/main-protection.md` |
| Check | Validation that reports a result without rewriting source | Fix | [Quality standards](../04.quality/0002-quality-standards.md) |
| Fix | An explicitly requested source transformation followed by diff review and verification | Check | [Quality standards](../04.quality/0002-quality-standards.md) |
| Fixture | Deterministic input with a focused behavior or independent serialized consumer | Production data | [Quality standards](../04.quality/0002-quality-standards.md) |
| Local completion | Reviewed local changes and applicable checks and commits with explicit limits | Completion of integration or deployment | [Task checklists](../04.quality/0003-task-checklists.md) |
| Merge readiness | Actual required checks and reviews for the relevant PR revision and verified protection | Acceptance | [GitHub governance](../03.process/0005-github-governance.md) |
| Suite | One of the six named public groupings of gate nodes | A test module | `.github/workflow-contract.yml` |
| Gate node | One addressable entry in the executable graph | A workflow job | `.github/workflow-contract.yml` |
| Leaf | A gate node that executes an entrypoint rather than expanding to children | A suite | `.github/workflow-contract.yml` |
| Profile, gate sense | `changed` or `full`; the two public validation profiles | Document Profile | `.github/workflow-contract.yml` |
| Canonical invocation identity | Resolved path, normalized argv, profile and execution context; unique per plan | A command string | `scripts/validation/ci_gate_runner.py` |
| Changed-path rule | The prefix-to-suite mapping that selects suites for a changed file | A required status check | `.github/workflow-contract.yml` |
| Controlled wrapper | The single approved all-files pre-commit route; direct `pre-commit run` is prohibited | A direct hook run | [Validation routing](../04.quality/0004-validation-routing.md#execution-boundary) |
| Generated-artifact freshness | A generated output must be reproduced by its generator, never hand-edited to pass | Projection | [Quality standards](../04.quality/0002-quality-standards.md) |
| Evidence class | The weakest observation that supports a claim: configured, repository-enforced, local-executed, local-parser, official-source, or an unverified runtime, entitlement or remote state | Evidence itself; one class does not prove another | [Output style](../../../.agents/governance/output-style.md) |
| Structural Ownership | The `rel.structural-ownership` relation: a Plan, Task, data model contract, research or audit member, or postmortem names in `parent_ids` the document that structurally contains it | The frontmatter `owner`, which names a person | [Document relations](../03.process/0001-document-relations.md#link-types-and-document-relations) |
| Constraint | The `rel.constraint` relation: a Requirements package, Architecture description, ADR or Spec names in `parent_ids` the document that constrains it | Structural Ownership | [Document relations](../03.process/0001-document-relations.md#link-types-and-document-relations) |
| Change Impact | The `rel.change-impact` relation from an owner to its consumers, derived from Authority, Constraint and Structural Ownership when a document is removed or moved; no document records it | A hand-kept reverse-state table | [Document relations](../03.process/0001-document-relations.md#link-types-and-document-relations) |
| Traceability heading | The Requirement Package lineage section that holds its basis and supersession records; a workspace Architecture Description holds them in `Decisions and Adoption` / `Adoption Boundaries`, a product Architecture Description in `지속 운영 문서 승격 계획`, and an ADR in `Decision` / `Authority and Effect` | The `rel.traceability` relation, which a Task's evidence rows and links write | [Document relations](../03.process/0001-document-relations.md#link-types-and-document-relations) |
| Promote (older Specs and labs) | In retired Specs, moving a draft operations document to `active` after it matched the source; in a retired Spec, moving a lab workload into the managed stack under its `promotion.yaml` and the lab promotion policy | The common Promotion term, which hands lasting meaning to its owner through a Plan | [SDLC](../03.process/0006-sdlc.md#sequence) |
| HOME context | The operating-host context for this repository's HOME services; its profile combinations and operating boundaries are owned by the guide and policy linked here | A separate experiment or a sandbox result | [System operations guide](../../05.operations/01.guides/01.common/0099-system-operations.md), [POL-0078](../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md) |
| LAB context | The repository's experiment context; entrypoint and isolation guarantees depend on the selected LAB owner | A Compose profile automatically providing isolation | [Environment constraints](../../../.agents/governance/environment-constraints.md) |
| Compose profile, local binding | A selection name registered by POL-0078, distinct from this file's gate-profile sense | A Document Profile, permission profile or security boundary | [POL-0078](../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md) |

#### 공통 용어집과의 경계

##### Scope

Included: this repository's document lifecycle, gate names and operational
context. Excluded: common definitions, service inventories, runtime state,
secrets and provider settings. Product profile names remain owned by
[POL-0078](../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md);
this vocabulary routes to that owner instead of copying its table.

##### Evidence

###### Provenance
<!-- core-payload-level:4 -->

Read from tracked source on 2026-11-20: the previous Repository Vocabulary's
Local Extensions, PROD-AD-0024, POL-0078 and the linked policy owners. The rows
added on 2026-12-13 bind the owner decisions on providers, the question
budget, branches and worktrees, and the P17 numbering baseline. The direct P03 1.1.0
requirement restores common meanings to `.agents/knowledge/glossary.md`,
merges the six agent-only rows there, and retains these local bindings here.
No common Term ID or definition is copied into this local owner. The
Historical Audit ID entry explains old references without reopening them.

###### Refresh Triggers
<!-- core-payload-level:4 -->

- A linked policy changes a local binding or its authoritative location.
- The adopted vocabulary or a public suite/profile name changes.
- A local meaning becomes shared; migrate it rather than defining it twice.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

- [Repository Vocabulary](../../../.agents/knowledge/glossary.md)
- [Workspace index](../README.md)
- [Documentation protocol](../03.process/0003-documentation-protocol.md)
- [SDLC](../03.process/0006-sdlc.md)
- [Quality standards](../04.quality/0002-quality-standards.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
