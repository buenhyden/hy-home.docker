---
title: "Template Feedback Task"
version: 0.1.1
type: sdlc/task
status: in-progress
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-31"
layer: specs
artifact_id: "SPEC-0010-TSK-0001"
parent_ids:
- "SPEC-0010-PLAN-0001"
created: "2026-12-31"
---

# Template Feedback Task

## Scope

### Objective and Parent

This Task executes W1 and W2 of [SPEC-0010-PLAN-0001](../plan.md).

### Inputs and Authority

Source: user. On 2026-12-31 @buenhyden asked for a skill that finds once a week what this
repository improved in structure it shares with a template and registers it there, with a
switch that only the owner uses, kept in its own skill folder, after the architecture move.
This request does not approve the Spec or the Plan, switch the reports on or approve any
issue text.

#### Package Approval

Source: user. On 2026-12-31 @buenhyden approved SPEC-0010 and SPEC-0010-PLAN-0001, the
commit, the pull request, the merge once every hosted check passes, and switching the
reports on on server A. Each issue text needs its own approval.

## Execution Log

### Work Performed

- W1: the skill, its 21 tests, the role and registry entries, the generated adapters, the
  session-start line, the CI leaf, the ignore rule, the allow lists and this package are
  written and tested, and were merged in #1958 (`a86240b`) after every hosted gate passed.
- An independent review of 2026-12-31 asked for changes twice. All are made; the last five,
  all small, were not reviewed a third time.
- W2, 2026-12-31: the reports were switched on in the main checkout of server A with
  `on --unnamed`. The first list was empty, because it starts at the day of the switch, so
  the candidates came from the work of the same day. Four of eight still held in the
  newest template and were not reported there. `record` noted the day.

#### First Report Approval

Source: user. On 2026-12-31 @buenhyden read the four finished texts and approved them for
the template's repository: two issues and two comments were registered that day. Closing an
issue or deleting a comment undoes it.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0010 | draft | approved | #package-approval |
| SPEC-0010-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0010-TSK-0001 | draft | ready | #package-approval |
| SPEC-0010-TSK-0001 | ready | in-progress | #work-performed |

### Blockers and Decisions

- AGENTIC-R83 asks for an approved Spec Package before a skill exists. The owner approved the
  Spec and the Plan before the commit; until then W1 was a draft.
- No requirement asks for the weekly report itself. SPEC-0010 rests on the owner's request
  and on REQ-0015 FR-0004 for the skill.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001, AC-0002 | W1 | automated | Candidate on `8f89b79` before its commit | Python 3.14.11 unittest | `python3 -B .agents/skills/template-feedback/scripts/test_template_feedback.py` | 0 | PASS | This Task: 21 tests | true | - |
| E02 | AC-0001, AC-0002 | W1 | automated | Candidate on `8f89b79` before its commit | Python 3.14.11 unittest | `python3 -m unittest tests.validation.test_agent_governance_ci_routing -k test_session_start_names_a_due_template_report_once -k SkillExamplesDirectoryTests` | 0 | PASS | This Task: 4 tests | true | - |
| E03 | AC-0002 | W1 | automated | Candidate on `8f89b79` before its commit | Python 3.14.11 | `python3 scripts/validation/check-agent-governance-contract.py --mode repository --section all` | 0 | PASS | This Task: 0 failures | true | - |
| E04 | AC-0001, AC-0002 | W1 | review | The candidate of 2026-12-31 before the changes | Independent review | - | - | FAIL | This Task: changes requested | true | - |
| E05 | AC-0001, AC-0002 | W1 | automated | The pull request | Hosted gates | - | - | NOT_RUN | No pull request yet | true | - |
| E06 | AC-0003 | W2 | observation | The first report | Owner-approved run | - | - | NOT_RUN | Waits for the merge and the switch | true | - |
| E07 | AC-0001, AC-0002 | W1 | automated | #1958 at `2fe8cea` | Hosted gates | - | - | PASS | #1958, merged as `a86240b` | true | E05 |
| E08 | AC-0003 | W2 | observation | The first report | Owner-approved run | - | - | PASS | This Task, First Report Approval | true | E06 |

### Resolution Links

E07 resolves E05 and E08 resolves E06. E04 stays open until a new review passes.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |

### Remaining Conditions

E04 stays FAIL until a review passes. The owner's acceptance of each criterion.

## Handoff

### Promotion Receipt

Pending. The procedure and the project facts are already in the skill folder, and the
harness maintenance guide names the skill.

### Next Owner

@buenhyden, for the acceptance of the criteria.
