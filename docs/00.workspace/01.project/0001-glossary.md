---
title: "Docker Workspace Vocabulary"
version: "2.0.11"
type: "governance/workspace-glossary"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-PRJ-0001"
created: "2026-09-06"
---

# Docker Workspace Vocabulary

## 용어 정의 규칙

This file owns narrower meanings and concrete bindings in this Docker
workspace. Common Term IDs, foundation concepts and agent/provider terms
have one meaning owner in the
[Repository Vocabulary](../../../.agents/knowledge/glossary.md); this file and that one form the Repository Vocabulary pair. Lifecycle, status and runtime acceptance are defined there and not repeated here.
A local binding names its policy owner and never changes the common meaning
or grants permission to operate a service.

## 로컬 용어 표 (용어 · 정의 · 사용 맥락 · 정본 소유자)

| Term | Definition | Context | Current Owner |
| --- | --- | --- | --- |
| Canonical location | Here a canonical source is an authored file under `docs/00.workspace/` or `.agents/`, or the Stage owner a policy names | Distinct from: A generated projection | [Agent governance index](../../../.agents/README.md) |
| Adoption record | This repository records each adoption, with its revision and effective date, in its own Task; a configured surface alone is tracked configuration, not adoption | Distinct from: Adoption by another repository | [Approval boundaries](../04.quality/0001-approval-boundaries.md) |
| Acceptance record | Acceptance is recorded only in a Task's Criterion Acceptance table; a runtime accepting a value or a risk acceptance is not Acceptance | Distinct from: Runtime acceptance | [SDLC](../03.process/0006-sdlc.md#sequence) |
| Retirement and archive, here | Defined by TERM-RETIREMENT and TERM-ARCHIVE in the Repository Vocabulary; the current owner holds what is kept and Stage 98 holds only its README today | Distinct from: A tracked archive copy | [Documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement) |
| Historical Audit ID | A key such as OPEN-01 to OPEN-14 that names an item of an earlier audit. It is not a current state, file name or issue number | Distinct from: A currently open work item | This vocabulary; current verdicts live in the owning Task |
| Registry file | The Registry is [`docs/99.templates/registry.json`](../../99.templates/registry.json) | Distinct from: A template | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Document Profile entry | A Registry entry binding a path pattern to a role's required frontmatter, sections, identity, lifecycle and template | Distinct from: Profile, gate sense | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Supersession lineage | Outside Stages 01 to 03, the newer document lists predecessors in `supersedes` and the older names its one successor in `superseded_by`; Stage 01 to 03 successors record the replaced substance in their lineage section instead: `Traceability` in a Requirement Package, `Related Documents` / `Currentness and Lineage` in a workspace Architecture Description, `지속 운영 문서 승격 계획` in a product Architecture Description, and a `Supersession` heading in an ADR's `Authority and Effect` | Distinct from: A one-way mention | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Resolves row | In a Task Evidence table, a later required PASS row for a shared criterion, on the same Work Unit, with the same Check (Method and Command from lifecycle generation 8), a declared equivalent one, or, when the earlier procedure was removed or replaced, a declared replacement with the same method that cites the changing commit, names the earlier non-PASS row in its `Resolves` column | Distinct from: Any newer PASS, or a newer review of other content | [SDLC](../03.process/0006-sdlc.md#sequence) |
| Spec Package | A directory holding one bounded change's `spec.md`, its `design.md` when one is needed, optional `plan.md`, and numbered Tasks | Distinct from: A long-lived requirement or the structure that exists | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Identity space | The monotonic allocator for an artifact prefix; an issued number is never reused | Distinct from: A display order | [Documentation protocol](../03.process/0003-documentation-protocol.md) |
| Reserved history | The Registry list of retired numbers per identity space in the current numbering namespace; it only grows within that namespace and is never a pointer for recovering a removed body | Distinct from: A removal record or a Git recovery source | [Documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement) |
| Numbering baseline | The current files and Registry from which numbers are read; after the 2026-12-16 P17 cutover, no current meaning depends on past Git history | Distinct from: A version event or a recovery point | [Documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement), [Document versioning](../03.process/0002-document-versioning.md) |
| Common provider | Claude, Codex and Antigravity (provider id `antigravity`); Codex stays configured but its native observations are deferred while its subscription is ended (owner decision of 2026-12-13) | Distinct from: A Gemini CLI or Gemini model name | [Stage authoring matrix](0002-stage-authoring-matrix.md), [Provider Registry](../../../.agents/governance/providers/registry.yaml) |
| Question budget | The limit on questions to the user per Task, whose number the interaction policy holds, summed over the parent, its children, resumes and provider changes; an answered question is not asked again | Distinct from: A per-agent or per-session allowance | [Approval boundaries](../04.quality/0001-approval-boundaries.md) |
| Work branch or worktree | Repository-modifying work runs on a work branch, or in its linked worktree under `.worktrees/<branch>`; ephemeral files live in `.workspace-tmp/` (deleted incl. folder on Stop) and session briefs live in `.workspace-sessions/` | Distinct from: `main`, `.workspace-memory/`, or retired `_workspace/` | [Git workflow](../03.process/0004-git-workflow.md), [Documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement) |
| Unobserved or unsupported, here | A provider or remote capability that was not observed is reported as unverified or `unconfirmed`, and a deferred or not-selected obligation as `DEFERRED` or `NOT_SELECTED` with its owner and date; none of these is a gap closed or a PASS | Distinct from: Completion or non-applicability | [Repository Vocabulary](../../../.agents/knowledge/glossary.md), [GitHub governance](../03.process/0005-github-governance.md) |
| Promotion receipt | The Task section connecting each acceptance criterion to its durable Stage 00, 01 or 05, or governance owner, with the target commit, consumer check, acceptance row and residual owner | Distinct from: Promotion itself | [SDLC](../03.process/0006-sdlc.md#sequence) |
| Tracked configuration | What a configured hook, provider surface or renderer parity proves: the setting is tracked | Distinct from: Adoption or a live event | [Approval boundaries](../04.quality/0001-approval-boundaries.md) |
| Fail closed | An unknown or unsafe input is preserved and reported, never auto-deleted or auto-approved | Distinct from: Silent skip | [Agentic policy](../../../.agents/governance/agentic.md) |
| QA | Applicable verification and review of the changed contract | Distinct from: Acceptance | [Quality standards](../04.quality/0002-quality-standards.md) |
| CI | Hosted validation of a named event and revision | Distinct from: Deployment | [GitHub governance](../03.process/0005-github-governance.md) |
| CD | Authorized artifact promotion and deployment; a changelog check or rehearsal alone is not deployment | Distinct from: Release Operation readiness | [Documentation protocol](../03.process/0003-documentation-protocol.md#release-evidence-boundary) |
| Workflow | GitHub event-triggered automation composed of jobs | Distinct from: A Spec Package workflow | [Workflow contract](../../../.github/workflow-contract.yml) |
| Job | One execution unit in a workflow; not necessarily a required status check | Distinct from: Required status check | [Workflow contract](../../../.github/workflow-contract.yml) |
| Required status check | A named source-bound context required by remote protection for the relevant revision | Distinct from: Any passing job | [Main protection](../../../.github/rulesets/main-protection.md) |
| Check | Validation that reports a result without rewriting source | Distinct from: Fix | [Quality standards](../04.quality/0002-quality-standards.md) |
| Fix | An explicitly requested source transformation followed by diff review and verification | Distinct from: Check | [Quality standards](../04.quality/0002-quality-standards.md) |
| Fixture | Deterministic input with a focused behavior or independent serialized consumer | Distinct from: Production data | [Quality standards](../04.quality/0002-quality-standards.md) |
| Local completion | Reviewed local changes and applicable checks and commits with explicit limits | Distinct from: Completion of integration or deployment | [Task checklists](../04.quality/0003-task-checklists.md) |
| Merge readiness | Actual required checks and reviews for the relevant PR revision and verified protection | Distinct from: Acceptance | [GitHub governance](../03.process/0005-github-governance.md) |
| Suite | One of the six named public groupings of gate nodes | Distinct from: A test module | [Workflow contract](../../../.github/workflow-contract.yml) |
| Gate node | One addressable entry in the executable graph | Distinct from: A workflow job | [Workflow contract](../../../.github/workflow-contract.yml) |
| Leaf | A gate node that executes an entrypoint rather than expanding to children | Distinct from: A suite | [Workflow contract](../../../.github/workflow-contract.yml) |
| Profile, gate sense | `changed` or `full`; the two public validation profiles | Distinct from: Document Profile | [Workflow contract](../../../.github/workflow-contract.yml) |
| Canonical invocation identity | Resolved path, normalized argv, profile and execution context; unique per plan | Distinct from: A command string | [`ci_gate_runner.py`](../../../scripts/validation/ci_gate_runner.py) |
| Changed-path rule | The prefix-to-suite mapping that selects suites for a changed file | Distinct from: A required status check | [Workflow contract](../../../.github/workflow-contract.yml) |
| Controlled wrapper | The single approved all-files pre-commit route; direct `pre-commit run` is prohibited | Distinct from: A direct hook run | [Validation routing](../04.quality/0004-validation-routing.md#execution-boundary) |
| Generated-artifact freshness | A generated output must be reproduced by its generator, never hand-edited to pass | Distinct from: Projection | [Quality standards](../04.quality/0002-quality-standards.md) |
| Evidence class | The weakest observation that supports a claim: configured, repository-enforced, local-executed, local-parser, official-source, or an unverified runtime, entitlement or remote state | Distinct from: Evidence itself; one class does not prove another | [Output style](../../../.agents/governance/output-style.md) |
| Structural Ownership | The `rel.structural-ownership` relation: a design, Plan, Task, data model contract, research or audit member, or postmortem names in `parent_ids` the document that structurally contains it | Distinct from: The frontmatter `owner`, which names a person | [Document relations](../03.process/0001-document-relations.md#link-types-and-document-relations) |
| Constraint | The `rel.constraint` relation: a Requirements package, product Architecture description, product ADR or Spec names in `parent_ids` the document that constrains it | Distinct from: Structural Ownership | [Document relations](../03.process/0001-document-relations.md#link-types-and-document-relations) |
| Change Impact | The `rel.change-impact` relation from an owner to its consumers, derived from Authority, Constraint and Structural Ownership when a document is removed or moved; no document records it | Distinct from: A hand-kept reverse-state table | [Document relations](../03.process/0001-document-relations.md#link-types-and-document-relations) |
| Traceability heading | The Requirement Package lineage section that holds its basis and supersession records; a workspace Architecture Description holds them in `Related Documents` / `Currentness and Lineage`, a product Architecture Description in `지속 운영 문서 승격 계획`, and an ADR in `Authority and Effect` | Distinct from: The `rel.traceability` relation, which a Task's evidence rows and links write | [Document relations](../03.process/0001-document-relations.md#link-types-and-document-relations) |
| Promote (older Specs and labs) | In retired Specs, moving a draft operations document to `active` after it matched the source; in a retired Spec, moving a lab workload into the managed stack under its `promotion.yaml` and the lab promotion policy | Distinct from: The common Promotion term, which hands lasting meaning to its owner through a Plan | [SDLC](../03.process/0006-sdlc.md#sequence) |
| HOME context | The operating-host context for this repository's HOME services; its profile combinations and operating boundaries are owned by the guide and policy linked here | Distinct from: A separate experiment or a sandbox result | [System operations guide](../../05.operations/01.guides/01.common/0099-system-operations.md), [POL-0078](../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md) |
| LAB context | The repository's experiment context; entrypoint and isolation guarantees depend on the selected LAB owner | Distinct from: A Compose profile automatically providing isolation | [Environment constraints](../../../.agents/governance/environment-constraints.md) |
| Compose profile, local binding | A selection name registered by POL-0078, distinct from this file's gate-profile sense | Distinct from: A Document Profile, permission profile or security boundary | [POL-0078](../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md) |

## 공통 용어집과의 경계

### Scope

Included: this repository's document lifecycle, gate names and operational
context. Excluded: common definitions, service inventories, runtime state,
secrets and provider settings. Product profile names remain owned by
[POL-0078](../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md);
this vocabulary routes to that owner instead of copying its table.

### Evidence

#### Provenance

Read from tracked source on 2026-11-20: the previous Repository Vocabulary's
Local Extensions, PROD-AD-0024, POL-0078 and the linked policy owners. The rows
added on 2026-12-13 bind the owner decisions on providers, the question
budget, branches and worktrees, and the P17 numbering baseline. The direct P03 1.1.0
requirement restores common meanings to `.agents/knowledge/glossary.md`,
merges the six agent-only rows there, and retains these local bindings here.
No common Term ID or definition is copied into this local owner. The
Historical Audit ID entry explains old references without reopening them.

#### Refresh Triggers

- A linked policy changes a local binding or its authoritative location.
- The adopted vocabulary or a public suite/profile name changes.
- A local meaning becomes shared; migrate it rather than defining it twice.

## Related Documents

- [Repository Vocabulary](../../../.agents/knowledge/glossary.md)
- [Workspace index](../README.md)
- [Documentation protocol](../03.process/0003-documentation-protocol.md)
- [SDLC](../03.process/0006-sdlc.md)
- [Quality standards](../04.quality/0002-quality-standards.md)
