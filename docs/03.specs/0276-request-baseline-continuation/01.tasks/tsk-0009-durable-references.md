---
title: "Reference Contracts Task"
version: "0.5.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0009"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-01"
---

# Reference Contracts Task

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

Own AC-0010 and W9 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-01 the user asked, in this chat, to run `prompts/docker/C06-CONTRACTS.md` of package 3.2.0 (findings D-06 and D-07, design D06 and the bundled `reference-contract.json` 1.0.0) through merge. Work starts on branch `docs/c06-durable-references` from `main` `ad59b82da` under brief c06-refs. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Verified, no change needed: `common-document-contract.json` equals the bundled core 1.1.0 and the Docker payload adapter stays separate; the frontmatter schema accepts only `X.Y.Z` with no trailing newline and version changes require a numeric head; the core sets `release_is_document_lifecycle` false, no lifecycle has a release status and the documentation protocol forbids a Release Record profile, template or generator while keeping the Release Runbook, tags and workflows; no SSH-only acceptance gate exists in the document governance code, Registry or SDLC.
- PR A: the 74 docs05 policies whose `parent_ids` named a docs02 description or decision or SPEC-0204 now name the requirements package that parent served (ADR-0038 maps to REQ-0002, SPEC-0204 is dropped from POL-0100); the Registry lets a policy take only a requirements-package parent, a guide only policy or runbook, and a runbook only guide or policy; a native unit removed the remaining durable Markdown links into docs02 and docs03.

- PR B (branch `feat/c06-reference-check`): `docs/99.templates/01.contracts/reference-contract.json` is the shared WORKSPACE-REFERENCE-POLICY 1.0.0 byte for byte, and `reference-adoption.json` binds it locally with `phase: precutover`, the local classes (README navigation routers, the Stage 03 index, non-durable and excluded sources, the architecture bundle, and the rules no check can decide: REF-004 review, REF-006 and REF-007 without a case here) and an exact pending-disposition list of 83 references from temporary or non-durable sources. `scripts/lib/document_governance/reference_direction.py` classifies each link, autolink, HTML target and frontmatter relation first and then applies REF-001, REF-003, REF-005, REF-008 and REF-010; `check-document-links.py --mode direction` (part of `--mode all`, so the hosted `--changed` route runs it) reports listed references as PENDING_DISPOSITION and never as PASS. A durable source, a changed source hash, a new reference or `phase: current` fails.
- Each Registry lifecycle now maps every status to one common phase (`draft`, `review`, `current`, `closed`) under `phases`; the profile schema declares it and the Registry validator refuses a missing or partial map, checking only Registries whose own schema declares it, so historical migration sources still validate. SDLC states the mapping and that Release stays a product operation.
- Review fixes (E09): the pending list may only lose rows against the merge base (`HY_REFERENCE_BASE_REF`, default `origin/main`) and every row ends at P17 with non-empty fields; the list generator was removed from the repository; the check reads the CommonMark links too, images, HTML `src`, URLs to this repository's files and frontmatter paths; a package directory counts as its package; the Stage 03 exemption is narrowed to `docs/03.specs/README.md` routing to package roots without an anchor; an ambiguous artifact ID fails; each pending reference is printed. Not changed: the CI gate maps exit 0 to PASS, so its evidence cannot carry PENDING_DISPOSITION until the gate status model gains it (C07); non-Markdown sources, Vault embeds and retired documents stay outside the check, as the adoption binding records.
- Also fixed: runbook 0009's two links to the Stage 03 index (a runbook is not a navigation router) and three pre-existing outside-docs entry-point findings in `infra/08-ai` READMEs, which now route through the domain README; the same README no longer says Ollama is declared in HOME Compose. `document-relations.md` gains R40 to R47, and `document-versioning.md` and the Stage 99 README list the two contract files.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0009 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0009 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0009 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Plain-text SPEC, AD and ADR identifiers are not links and are outside the contract's parsers (CommonMark, HTML, MDX, wikilink, frontmatter path); they stay until P17 unless a link carries them.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0010 | W9 | automated | Parent_ids and Registry traceability change | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 954 selected, 0 violations after the version raises | true | - |
| E02 | AC-0010 | W9 | automated | Durable Markdown documents after unit RL settled and integrated | Python 3.12 scan of inline, reference, HTML and autolink targets resolved from each source | `python scan of durable links into docs/02.architecture, docs/03.specs and _workspace` | 0 | PASS | 0 references outside the exact anchor-free stage-root navigation, down from 36; SPEC-0276's link into SPEC-0212 was also turned into plain text; link alignment and commands PASS | true | - |
| E03 | AC-0010 | W9 | automated | New test module on a disposable `origin/main` worktree | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_reference_direction` | 1 | FAIL | Witnessed RED: the module did not exist and `--mode direction` was an invalid choice | true | - |
| E04 | AC-0010 | W9 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_reference_direction` | 0 | PASS | 10 tests OK | true | E03 |
| E05 | AC-0010 | W9 | automated | Phase test before the Registry change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_registry.DocumentRegistryTests.test_every_lifecycle_status_maps_to_one_common_phase` | 1 | FAIL | Witnessed RED: KeyError `phases` | true | - |
| E06 | AC-0010 | W9 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_registry.DocumentRegistryTests.test_every_lifecycle_status_maps_to_one_common_phase` | 0 | PASS | Every lifecycle maps each status; a missing phase fails `lifecycle-phase-invalid`, an unknown one fails the schema | true | E05 |
| E07 | AC-0010 | W9 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-links.py --mode all` | 0 | PASS | No failure in any mode; 85 listed references reported as PENDING_DISPOSITION, not PASS | true | - |
| E08 | AC-0010 | W9 | automated | Candidate | Python 3.12 (.venv) unittest and repository checks | `python -m unittest tests.lib.document_governance.test_reference_direction tests.lib.document_governance.test_registry tests.lib.document_governance.test_links tests.lib.gate.test_github_workflow_contract tests.lib.test_surface_ownership` | 0 | PASS | 421 tests OK; metadata check-changed, corpus lifecycle, governance contract, renderer `--check` and script manifest PASS | true | - |
| E09 | AC-0010 | W9 | review | PR #1401 commit `7f094a2fe` | Read-only code-reviewer in a separate context | `review of the reference-direction gate and lifecycle phases` | 0 | FAIL | One high finding (the pending list had no baseline, so a new or re-hashed row could pass) and six medium (shortcut references, images and `src`, package-directory targets, a widened Stage 03 exemption, pending recorded as gate PASS, repository URLs and frontmatter paths); phases matched D06 | true | - |
| E10 | AC-0010 | W9 | automated | Candidate after the review fixes | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_reference_direction` | 0 | PASS | 14 tests OK, including baseline shrink-only, P17-only rows, duplicate rows, package directories, images, `src`, repository URLs, frontmatter paths, ambiguous IDs and the `pending` severity | true | - |
| E11 | AC-0010 | W9 | automated | PR #1401 head `05a0c5aaa` | Hosted CI candidate-core | `python -m unittest tests.validation.test_script_manifest` | 1 | FAIL | `test_production_scripts_do_not_reference_tests_tree`: the direction module excluded `tests/fixtures/` sources by name | true | - |
| E12 | AC-0010 | W9 | automated | Candidate without the exclusion; the fixture READMEs hold no temporary reference and are checked as durable | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_script_manifest` | 0 | PASS | 60 tests OK; the direction suite and `--mode direction` also pass | true | E11 |
| E13 | AC-0010 | W9 | review | Current files on `main` 1ae4ba548, 2026-12-02 | Read-only code-reviewer in a separate context | `review of the reference-direction gate and lifecycle phases` | 0 | FAIL | The seven E09 findings are fixed (images partly); two new medium: an adopted pending list that is empty at the base took new rows (N1), and a reference-style image from a durable source passed (N2) | true | - |
| E14 | AC-0010 | W9 | automated | N1 and N2 tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_reference_direction` | 1 | FAIL | Witnessed RED: 2 failures (an empty base list took a row; `![r][shot]` was not found) | true | - |
| E15 | AC-0010 | W9 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_reference_direction` | 0 | PASS | 16 tests OK; the repository direction check still reports no failure | true | E14 |
| E16 | AC-0010 | W9 | review | Working tree with the N1 and N2 fixes, 2026-12-02 | Read-only code-reviewer in a separate context | `review of the reference-direction gate and lifecycle phases` | 0 | PASS | N1 and N2 fixed with file:line evidence; no new high or medium; the remaining items are low parser limits shared with the link parser | true | E09, E13 |

##### Resolution Links

E04 resolves E03. E06 resolves E05. E12 resolves E11. E15 resolves E14 with the same check, and E16 resolves E09 and E13 with the same review.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0010 | accept | accepted | E01,E02,E04,E06,E07,E08,E10,E12,E15,E16 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. PR A and PR B merged with their checks, then owner acceptance.

#### Handoff

##### Promotion Receipt

Pending.

##### Next Owner

@buenhyden. The next input for this workspace is C07-QUALITY; it is not executed automatically.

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
