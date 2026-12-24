---
title: "Vault Export Relay Task"
version: 0.1.0
type: sdlc/task
status: draft
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-25"
layer: specs
artifact_id: "SPEC-0008-TSK-0001"
parent_ids:
- "SPEC-0008-PLAN-0001"
created: "2026-12-25"
---

# Vault Export Relay Task

## Scope

### Objective and Parent

This Task executes W1 to W3 of [SPEC-0008-PLAN-0001](../plan.md).

### Inputs and Authority

Source: user. On 2026-12-25 @buenhyden handed over the fixed rules of the path: no
Attester, the relay at minute 5 and 35, one new Gateway image, two routes for the
Windows host only, files by ID, repeats accepted, and no alert only because the app is
off. After a report the user agreed to three corrections and ordered the relay and the
read routes on a new branch, up to the point before the commit. No merge, image,
import, token or activation is covered. Later the user added that a 400 is told and
not remembered as sent, that the path is `POST /v1/drive-exports` with the scopes
`drive_submit`, `drive_read` and `drive_ack` and a token for each, and that the file
and the end of its path are named `<run_id>.md`. With the answers of blog-data the user
ordered the commit and the pull request.

## Execution Log

### Work Performed

- W1: the relay, its alert flow, the setting table, the two routes, the planned scopes,
  the tests and the README are written. The behavior they rely on was read in the
  installed n8n 3.5.6: static data is stored after a failed scheduled run too, an error
  item counts as a failed try, and an error workflow runs outside manual mode only.
- W1, review: an independent review found no exposure and no leaked value, one high
  and four medium defects. One report that breaks the Gateway would have held up all
  later ones for good; an outage and a solved failure were remembered too long; a
  hanging read could outlast the run; the wiring of the loop was not tested. All are
  corrected with tests, and the low ones too, except that a refused report is
  submitted again in every run.
- W1, re-review: a second review of the corrected commit found two high defects. An
  alert text held angle brackets, which Telegram refuses with the whole message. A Code
  node that throws loses its static data, which the runner of n8n 3.5.6 confirms, so
  the relay would have failed every run and told the first 20 problems only. The run is
  now failed by a node of its own, the text is escaped, and the test runner drops the
  state of a throwing node as n8n does. Three low ones are corrected too. Only the
  author checked these corrections.

### Blockers and Decisions

- Three rules of the handover were corrected with the user's consent. The alert for
  missing rounds does not depend on waiting reports, because a missing round leaves
  none. All four states are final, not only success. A failure is not told in every run; at
  first once in 30 days for one version, and since the advice of blog-data once a day
  until it is solved.
- The scopes are kept apart as planned, because the present image refuses them.
- The maintainers of blog-data confirmed the contract on 2026-12-25: the field is
  `result`, the report ID is a lower-case UUID, the limit of 1 MiB counts the JSON body,
  and a run ID has at most 128 letters, digits and hyphens. They will add the form of
  the answer to their contract document.
- W2 waits for the image of blog-data, and W3 for W2.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001, AC-0002, AC-0005 | W1 | automated | The flows of this change | Python 3.12.3 unittest, Node.js | `python3 -m unittest tests.validation.test_n8n_vault_export_relay` | 0 | PASS | This Task: 31 tests with synthetic files | true | - |
| E02 | AC-0003 | W1 | automated | The routes of this change | Python 3.12.3 unittest | `python3 -m unittest tests.validation.test_blog_gateway_routes` | 0 | PASS | This Task: 7 tests | true | - |
| E03 | AC-0001, AC-0002, AC-0003 | W2 | observation | Real reports in the running n8n and Gateway | Owner-run | - | - | NOT_RUN | Waits for the image and the import | true | - |
| E04 | AC-0004 | W3 | automated | The receiver alerts | `promtool` | - | - | NOT_RUN | Waits for the image, because its metrics do not exist yet | true | - |

### Resolution Links

E03 and E04 are open. No run in a real n8n engine has happened.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0004 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0005 | undecided | pending | - | - | - | @buenhyden | - |

### Remaining Conditions

The approval of this package, W2, W3, and the owner's acceptance.

## Handoff

### Promotion Receipt

Pending. The interface and the owner steps are already in the workload README, and
the open conditions in RUN-0053.

### Next Owner

@buenhyden, for the approval of the package.
