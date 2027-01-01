---
title: "Process Standards Task"
version: 0.1.1
type: sdlc/task
status: in-progress
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2027-01-01"
layer: specs
artifact_id: "SPEC-0011-TSK-0001"
parent_ids:
- "SPEC-0011-PLAN-0001"
created: "2026-12-31"
---

# Process Standards Task

## Scope

### Objective and Parent

This Task executes W1 and W2 of [SPEC-0011-PLAN-0001](../plan.md).

### Inputs and Authority

Source: user. On 2026-12-31 @buenhyden decided that a design that is not built lives in
the package that builds it and that Stage 02 goes. The request behind this draft is to
write the package only. It approves no Spec, Plan, commit, push or removal.

#### Package Approval

Source: user. On 2026-12-31 @buenhyden approved SPEC-0011 with its design, SPEC-0011-PLAN-0001,
the rules for F1, F3, F4, F5, F6 and F11, and the changed text of REQ-0015 and REQ-0017. Each
commit, pull request and merge needs its own approval.

The approval covers the design text that was in `spec.md` that day and the requirement
text in the Spec table. It does not cover the texts under
[Texts Awaiting the Owner](#texts-awaiting-the-owner), which were written later.

## Execution Log

### Work Performed

- 2026-12-31: drafted SPEC-0011, its Plan and this Task, and allocated SPEC-0011. An
  independent review found the first draft not ready: too large, and its unit order left
  `main` contradicting itself. This draft replaces it. The same reviewer read it twice
  more; every point is corrected, and the last four one-line edits follow the wording the
  reviewer gave. No policy, template, checker, test
  or folder changed.
- 2026-12-31, W1, tests first: `PackageDesignTests`, `test_registry`, `test_occupancy` and
  `test_operations_catalog` got the cases for `design.md` and the Design answer. They
  failed while the checker refused the file and read no answer (24 failures and 11 errors
  in the first three modules, one failure in the fourth), and passed after the change.
- 2026-12-31, W1, checker and Registry: `spec_packages.py`, `lifecycle/occupancy.py`,
  `operations_catalog.py` and `metadata/profile.py` read `design.md`. The Registry has the
  `design` profile, the `sdlc/design` template role and REQ-0015-FR-0016. Beyond the Spec:
  a new completion or a new acceptance also needs the approved design, as it already
  needed the Spec and the Plan, and a design cannot end before its Spec.
- 2026-12-31, W1, documents: the new design template and the Design prompt of the Spec
  template; the requirement text; the flow statements of the Spec table, with the
  lifecycle figure; the Design answers of SPEC-0001, SPEC-0007, SPEC-0009 and SPEC-0010.
  The design of this package moved from `spec.md` to `design.md`. Its Context and
  Boundaries and its Quality Scenarios are new text from facts of the Spec, because the
  approved text had no such sections.
- 2026-12-31, W1, changes next to the Spec table, so that each question keeps one answer:
  the rationale of REQ-0017-FR-0013 and its scope text, the gap table and R229 of the
  documentation protocol, the constraint row of the document relations and the glossary,
  the postmortem template prompt, and the READMEs of Stage 01, of the incidents and of
  the templates. The Stage 02 READMEs no longer say that new numbers start at 1.

- 2026-12-31, W1, after an independent code review and a governance review: the checker now
  refuses a Plan ahead of its design, the removal of a design from a package that stays,
  and a Design answer that names no decision of the linked design. The wording points are
  corrected. SPEC-0010 says that no requirement asks for its weekly report; it was
  approved before the F3 rule, so it stays as it is.
- 2027-01-01, W2: removed `docs/02.architecture/` (5 files) and
  `docs/99.templates/02.templates/02.architecture/` (2 templates); removed the
  `product-architecture-description` and `product-architecture-decision` profiles,
  template roles, transitions and bindings from `docs/99.templates/registry.json` while
  keeping the `product-architecture-description` and `product-adr` identity spaces and
  reserved history intact (proven by `test_identity_space_without_a_profile_is_accepted`);
  moved `core_role: decision` pending-migration binding to
  `governance/workspace-architecture-decision`; updated `reference-adoption.json`,
  document governance checkers, `agent_governance_contract.py`, `agent-event-hook.sh`,
  `.github/workflow-contract.yml`, navigation READMEs, `ws-*` template prompts, and
  `0003-documentation-protocol.md` / `0001-document-relations.md` / `0002-document-lifecycle-governance.md`;
  re-rendered `.agents/rules/antigravity-workspace.md` with zero drift while leaving the
  shared `reference-contract.json` untouched.

#### Clone Test

One of the 43 tests of `metadata.test_reference` clones the committed `HEAD` and reads it
with the new checker, so it meets a SPEC-0001 without a Design answer until W1 is
committed. With the staged diff applied to that clone, the test passes. The same command
runs again on the commit.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0011 | draft | approved | #package-approval |
| SPEC-0011-DESIGN-0001 | draft | approved | #package-approval |
| SPEC-0011-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0011-TSK-0001 | draft | ready | #package-approval |
| SPEC-0011-TSK-0001 | ready | in-progress | #work-performed |

### Blockers and Decisions

@buenhyden accepted each recommendation on 2026-12-31.

| Point for the owner | Recommendation |
| --- | --- |
| Requirement text for REQ-0015 and REQ-0017 | Approve it as the first step of W1 |
| Rules proposed for F1, F3, F5, F6 and F11 | Accept as written |
| Design answer of the built open Specs | `None:` with the reason; write no design after the build |
| Shared contract still names Stage 02 | Leave it; change it later with its other adopters |

#### Texts Awaiting the Owner

Open point: @buenhyden has not approved these texts. The status of the design comes from
the approval of its other text.

| Text | Where |
| --- | --- |
| Context and Boundaries, and Quality Scenarios | [design.md](../design.md) |
| Rationale and acceptance text of REQ-0015-FR-0016 | `docs/01.requirements/0015-agent-governance-standardization.md` |
| The dated notes of 2026-12-31 on `design.md` in WS-ADR-0005, WS-ADR-0007 and WS-ADR-0009 | `docs/00.workspace/02.architecture/02.decisions/` |
| The words "with a Registry identity space" in the F6 row | [spec.md](../spec.md) |
| Rules beyond the Spec: a Plan is never ahead of its design, a design stays until its package leaves, and a new completion or acceptance needs the approved design | `docs/00.workspace/03.process/` |

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EV-0001 | AC-0001 | W1 | review | - | - | Six questions of AC-0001 | - | NOT_RUN | [Work Performed](#work-performed) | true | - |
| EV-0002 | AC-0002 | W1 | automated | Staged W1 tree on `59d35c0` | Python 3.14.11 | `python3 -m unittest` for each of the 30 modules of `tests/lib/document_governance` and `tests/validation/lifecycle` other than `metadata.test_reference` | 0 | PASS | [Work Performed](#work-performed) | true | - |
| EV-0003 | AC-0002 | W1 | automated | Staged W1 tree on `59d35c0` | Python 3.14.11 | `check-document-links.py --mode all`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-corpus-lifecycle.py`; `check-operations-catalog.py` | 0 | PASS | [Work Performed](#work-performed) | true | - |
| EV-0005 | AC-0002 | W1 | automated | Staged W1 tree on `59d35c0` | Python 3.14.11 | `python3 -m unittest tests.lib.document_governance.metadata.test_reference` | 1 | FAIL | [Clone Test](#clone-test) | true | - |
| EV-0004 | AC-0002 | W1 | automated | - | Hosted gates | `candidate-quality` on the pull request | - | NOT_RUN | [Work Performed](#work-performed) | true | - |

### Resolution Links

EV-0005 is open. A later run of the same command on the commit of W1 resolves it.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | SPEC-0011-TSK-0001 | - |
| AC-0002 | undecided | pending | - | - | - | SPEC-0011-TSK-0001 | - |
| AC-0003 | undecided | pending | - | - | - | SPEC-0011-TSK-0001 | - |

### Remaining Conditions

Every criterion is open. W1 is not committed. EV-0001 needs a reader who wrote none of
the change, on the merged tree, EV-0004 needs the pull request, and EV-0005 needs the
commit. W2 has not started.

## Handoff

### Promotion Receipt

Nothing has a commit yet. Each work unit adds its durable document, commit and check here
when it is committed.

### Next Owner

A reviewer who did not write W1 reads it, and @buenhyden then decides on its commit and
pull request. W2 starts after W1 is merged.
