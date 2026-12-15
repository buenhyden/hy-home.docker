---
title: "A02A SSOT Contract Task for Package 6.1.0"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0059"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-13"
---

# A02A SSOT Contract Task for Package 6.1.0

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the task payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Objective and Parent

Own AC-0069 and W68 in the [Spec](../spec.md) and [Plan](../plan.md): step 3 of 16 (`docker/A02A-SSOT-CONTRACT`) of the governance precutover package 6.1.0. It adopts the patched common document core, adds the governance ownership registry that binds each seeded rule to one normative owner and its real consumers, and retires Git-history quotations from durable documents.

##### Inputs and Authority

The package's A02A prompt, its SSOT blueprints (core 1.1.1 and its diff, the ownership 1.0.1 schema, the Docker seed and the path patch notes) and the workspace actions SSOT-D01 to D03; the owner decisions recorded in TSK-0057 and TSK-0058. No renumbering or history reset runs in this step.

#### Execution Log

##### Work Performed

###### Common document core 1.1.1

The local contract changed only `version`, `authority` and `profile_payload_owner`; every other surface (headings, payload profiles, metadata, enums, patterns, relations) is byte-for-byte the same meaning, and its sorted compact UTF-8 digest equals the package value `06557d66f41bcd69ba4523c2dabfe21b897848689259a3a65602546db6b0fc48`. The registry `document_core` binding moved to 1.1.1 with the new source hash, and the payload encoding adapter (now 1.0.1) declares core 1.1.1. The marker `WORKSPACE-DOCUMENT-CORE/1.0.0` stays: the adapter defines it as its stable encoding token, not the core version, so no document changes.

###### Governance ownership 1.0.1

New schema (copied from the blueprint) and instance under `docs/99.templates/01.contracts/`, a validator in `scripts/lib/document_governance/governance_ownership.py` called from the existing repository contract check in `metadata/reference.py` (so it runs wherever `check-document-metadata.py` runs; no new job), and 12 tests. No policy text or value is copied into the registry.

- DOC-CORE (active): normative owner documentation protocol; consumers: `common_document.py`, `metadata/reference.py`, `check-document-metadata.py`; value owner: common document contract.
- DOC-REFERENCE (active): normative owner document relations; consumers: `links.py`, `check-document-links.py`.
- DOC-LIFECYCLE (active): normative owner SDLC; consumers: `spec_packages.py`, `check-document-corpus-lifecycle.py`.
- GIT-FLOW (active): normative owner Git workflow; consumers: commit-msg hook in `.pre-commit-config.yaml`, `ci_gate_adapters.py`; value owner: `.cz.toml`.
- QUALITY-SCOPE (active): normative owner quality standards; consumers: `.github/workflow-contract.yml`, `ci_gate_contract.py`.
- AGENT-ENTRY (active): normative owner agentic governance; consumers: `request_brief.py`, `agent-event-hook.sh`.
- GOV-VOCABULARY (active): normative owner agent glossary; consumers: `registry.py`, `metadata/heading.py`; value owner: registry `/common/vocabulary_contract`.
- WORKSPACE-VOCABULARY (planned): normative owner workspace glossary; consumers: none: no production code reads it.

The validator rejects, in every path field, empty, absolute, drive, UNC, URI, parent-traversal, control-character and trailing-newline forms; checks containment by resolved path components (a symlink leaving the root fails, a missing path resolves its nearest parent); requires active paths to exist, anchors and JSON Pointers to resolve, and one active owner per rule. Windows junction behaviour was not observed on this host.

###### Git-history quotations retired

Five operations documents carried `source: Git history` quotations or tables. Each was replaced by its still-current fact or removed: a CI follow-up that no longer matches the current trigger set, an exception list owned by the exceptions file, two dated host observations the procedure already re-checks, a 2026-09-30 rehearsal table (now a one-line summary), the shared Valkey outage rehearsal and the JupyterLab restore rehearsal (kept as dated observations without the marker). DOCUMENTATION-PROTOCOL-R116 and R121 now apply only inside Stage 90 packages until P17, the protocol states the retirement procedure, and a regression test fails when the marker appears in tracked Markdown outside Stage 90 and the protocol (RED without the operations changes, GREEN with them).

###### Preserved and deferred

- Record-only selection (prompt action 5) already holds: `test_document_only_plan_keeps_content_and_common_checks_only` and the plan-only test in `tests/validation/test_ci_gate_plan.py` show that a Stage 03 record change selects document and common checks only, and code changes still select their consumers.
- SSOT-D01 and D02 were applied in A02 (owners linked, cancellation moved to the SDLC, 0027 and shared memory split by role).
- The generic envelope sentences that SSOT-D03 asks to make specific are rendered into 581 documents from `common_document.py`; that rewrite is carried into A02B, which defines the per-template envelope and required sections, so it is done once.
- STAGE-AUTHORING-MATRIX-R38 used a bare `Release` condition cell that the operations catalog reads as a release document role; the cell now names a product release procedure. The catalog check is not selected for a `docs/00.workspace`-only change, which is how the finding reached `main`.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0059 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0059 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0059 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- QUALITY-SCOPE is bound to the gates whose rule owner is the quality standards; gate selection itself is owned by validation routing and is not in the seed.
- No question was asked in this step (budget 4 of 5 used).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0069 | W68 | automated | Local contract and package blueprint 1.1.1 | Python 3.12 | Key-by-key comparison and sorted compact UTF-8 sha256 | 0 | PASS | Only three keys differ; digest `06557d66…6fc48` equals the package value | true | - |
| E02 | AC-0069 | W68 | automated | Core, adapter and registry pins | unittest | `unittest tests.lib.document_governance.test_template_definition`; `unittest tests.lib.document_governance.test_registry`; `check-document-metadata.py --mode check-changed` | 0 | PASS | 62 and 178 tests OK; 1015 documents, 0 violations | true | - |
| E03 | AC-0069 | W68 | automated | Ownership schema, instance and validator | unittest, jsonschema | `unittest tests.lib.document_governance.test_governance_ownership`; `python -m scripts.lib.document_governance.governance_ownership`; `unittest tests.lib.test_surface_ownership`; `check-script-manifest.py` | 0 | PASS | RED ModuleNotFoundError before the module; 12 tests GREEN; instance clean; surface and manifest PASS | true | - |
| E04 | AC-0069 | W68 | automated | Five operations documents and the protocol | unittest, markdownlint-cli2, check-operations-catalog | `unittest tests.lib.document_governance.test_references -k historical_markers`; `markdownlint-cli2`; `check-operations-catalog.py` | 0 | PASS | Marker test RED without the document changes, GREEN with them; 0 lint errors; catalog PASS | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0069 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Owner acceptance: given on 2026-12-15 ("b5 수용").
- Other workspaces record the same core semantic hash in their own A02A; this workspace does not assume their result.
- WORKSPACE-VOCABULARY stays planned until a production reader exists; envelope wording moves to A02B.

#### Handoff

##### Promotion Receipt

Core 1.1.1 and ownership 1.0.1 are the current contracts of this workspace and are checked with the existing document metadata run.

##### Next Owner

A02B (owner-added architecture and archive template contract), then A03-NATIVE.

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
