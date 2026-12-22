---
title: "Repository Authority Map"
version: "1.1.2"
type: "governance/control"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: Repository Authority Map
  layer: agent
updated: "2026-12-22"
created: "2026-09-06"
observed_at: "2026-10-07"
review_cycle: "on-surface-change"
---

# Repository Authority Map

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the knowledge payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

This map answers one question: for a given repository surface, which document
owns it, who must approve a change to it, and which check proves the change.
It routes; it never states an obligation. Where a rule is needed, the owner
column names the document that holds it.

#### Scope

Tracked repository surfaces and their canonical owners. Document classes and
authoring rules are owned by the [workspace README](../../docs/00.workspace/README.md)
and the [Stage authoring matrix](../../docs/00.workspace/01.project/0002-stage-authoring-matrix.md);
product operations by [Stage 05](../../docs/05.operations/README.md). Excluded: runtime state, service health, credential
contents, user-global provider settings, and anything outside this repository.

#### Rules

##### Surface Ownership

| Surface | Canonical owner | Approval boundary | Proving check |
| --- | --- | --- | --- |
| `.agents/governance/**` | the policy file itself | policy change requires `rules-engineer` review | `check-agent-governance-contract.py`, document metadata |
| `.agents/roles/**` | the role file's frontmatter | role permission change requires approval | agent governance contract, renderer parity |
| `.agents/skills/**` | `SKILL.md` per skill id | explicit invocation only; discovery grants nothing | agent governance contract, renderer parity |
| `.agents/knowledge/**` | this category's index | routing only; an obligation here is a defect | document metadata, agent governance contract |
| `.agents/prompts/**` | this category's index | contract envelope only; no procedure body | document metadata, agent governance contract |
| `.agents/governance/providers/registry.yaml` | the Provider Registry | provider, model, permission and hook facts, plus the `canonical_sources` inventory every canonical file must appear in, work profiles, projections, and `generated_roots`; it owns no agent governance policy | agent governance contract |
| `.claude/**`, `.codex/**` | authored `provider.md` per provider; everything else is generated or native mechanics | canonical contract plus authored/native distinction | `provider_surface_renderer.py --check` |
| `.agents/providers/antigravity/provider.md`, `.agents/hooks.json`, `.agents/rules/**`, `.agents/agents/**` | the authored `provider.md`; the other three are generated | canonical contract plus authored/native distinction | `provider_surface_renderer.py --check` |
| `docs/01.requirements/**` | the Requirement Package | solution-independent needs only | metadata, links, traceability |
| `docs/02.architecture/**` | Description for structure, ADR for one decision | accepted decisions are superseded, or amended in place only when the owner directs it | metadata, links, taxonomy tests |
| `docs/03.specs/**` | the active Spec Package; its Task owns execution evidence | bounded change contract | metadata, corpus lifecycle, spec package tests |
| `docs/05.operations/**` | the Guide, Policy, or Runbook in its role directory, or the Incident packet | operator context, controls, procedure, and incidents | operations catalog check |
| `docs/90.references/**` | Research, Audit, or Data package | non-normative dated evidence | metadata, reference protection tests |
| `docs/98.archive/**` | the disposition scheme, and any record DOCUMENTATION-PROTOCOL-R213 admits (none today) | current documents do not link into Stage 98; retired numbers live in the Registry | README checks only |
| `docs/99.templates/registry.json` | the Stage 99 registry | document shape, path, identity, lifecycle | registry and metadata suites |
| `.github/workflow-contract.yml` | executable composition and public suite membership | workflow contract plus security review | `check-github-workflow-contract.py` |
| `.github/workflows/**` | the workflow files | least privilege, pinned actions, no secrets in `run` | actionlint, workflow contract |
| `scripts/manifest.yaml` | file inventory, kind, lifecycle, consumers, tests | script surface changes | `check-script-manifest.py` |
| `scripts/lib/**` | importable domain logic | focused tests | `tests/lib/**` |
| `scripts/operations/**`, `scripts/validation/**` | executable entrypoints | focused tests plus harness validation | `tests/validation/**` |
| `tests/**` | `tests/lib` for library behavior, `tests/validation` for CLI | production code never reads `tests/` | the suites themselves |
| `.agents/config/**` | [shared memory](../../docs/00.workspace/06.maintenance/0003-shared-memory.md) for the memory and runtime files, [approval boundaries](../../docs/00.workspace/04.quality/0001-approval-boundaries.md) for the question budget | a change follows its owner | `tests/lib/hooks/**`, `tests/validation/**` |
| `scripts/hooks/**` | the shared hook dispatcher and rule evaluator | hook change needs parity review across providers | `tests/lib/hooks/**` |
| `labs/**`, `examples/**`, `projects/**` | each folder's README | outside the HOME Compose include | the checks each README names |
| `.agents/evaluations/README.md` | paired Skill evaluation evidence boundary | current README only; no recurring scorer or runtime authority | quality policy and canonical document inventory |
| `infra/**`, `docker-compose.yml` | the Compose layer | scoped Compose validation and Task approval | `validate-docker-compose.sh`, hardening checks |
| `secrets/**` | path and policy context only | metadata-only evidence; values are never read | template security baseline |
| `graphify-out/**` | untracked local navigation snapshot | advisory when its commit differs from HEAD, and absent until rebuilt | regenerate with the CLI; never hand-edit or track |

##### Entry Order

Read the [canonical bootstrap sequence](../governance/bootstrap.md#canonical-load-order)
for entry and request-scoped loading. This map only locates owners; discovery
here grants no tool, path, approval or broader permission profile.

##### Where Similar Things Differ

- A Requirement states a need; a Spec states a bounded change; a Task states
  what actually happened. Execution evidence belongs only to the Task.
- A skill owns an ordered procedure; a prompt owns an input and output contract;
  a policy owns an obligation. Copying one into another creates a second
  authority.
- Stage 90 preserves dated observations; `.agents/knowledge/` holds living
  routing. A dated measurement is never rewritten to look current.
- The workflow contract owns which checks run; the script manifest owns which
  files exist and who consumes them. Neither repeats the other.

#### Evidence

##### Provenance

Commits named here before the history reset of 2026-12-16 no longer resolve.
Derived by reading tracked sources at repository commit
`9ede309a5b1feba91e6f8b973a729716b14c55ab` on 2026-09-06: the canonical
governance policies, the Provider Registry, the Stage 99 registry, the workflow
contract's `public_gate` section, `scripts/manifest.yaml`, and the stage index
documents. The knowledge graph under `graphify-out/` was not used as evidence
because its build commit differs from HEAD. The `docs/98.archive/README.md` row
was re-read from the documentation protocol's retention section on 2026-11-03,
in the change that removed the Stage 98 records. Obsolete scorer paths are no longer loading routes.

##### Knowledge Validity

The facts here are valid only while their named sources agree with the stated
observation range and no refresh trigger has fired. They cover tracked,
non-secret routing facts only; credential contents, private state, and
user-global configuration remain excluded. A named source change, deletion,
correction, or review expiry invalidates the affected fact until it is re-read.
An obligation or durable decision routes to its canonical owner; this map is
then refreshed or retired rather than copied.

##### Refresh Triggers

- A canonical category is added to or removed from `.agents/`.
- `bootstrap.md` changes the canonical load order this map links.
- A public suite, gate node, or changed-path rule changes in the workflow
  contract.
- A Stage 99 profile path pattern changes.
- A stage directory is added, renamed, or retired.

#### Related Documents

- [Knowledge index](README.md)
- [Bootstrap policy](../governance/bootstrap.md)
- [Approval boundaries](../../docs/00.workspace/04.quality/0001-approval-boundaries.md)
- [Documentation protocol](../../docs/00.workspace/03.process/0003-documentation-protocol.md)
- [Stage authoring matrix](../../docs/00.workspace/01.project/0002-stage-authoring-matrix.md)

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
