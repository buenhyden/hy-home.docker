---
title: "Process Standards"
version: 0.1.0
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: specs
artifact_id: "SPEC-0011"
parent_ids:
- "REQ-0015"
- "REQ-0017"
created: "2026-12-31"
---

# Process Standards

## Overview

### Goal

A design that is not built yet lives in `design.md` of the Spec Package that builds it,
and `docs/02.architecture` goes. The structure that exists stays in
`docs/00.workspace/02.architecture`. The owner decided this on 2026-12-31. The change
also gives one answer to each of six gaps that a documentation and SDLC audit of that
day left open.

[REQ-0015](../../01.requirements/0015-agent-governance-standardization.md) FR-0006 asks
for one SDLC flow, and NFR-0013 for current documents without conflicting rules.
[REQ-0017](../../01.requirements/0017-document-retention-and-retirement.md) FR-0004 and
FR-0010 ask that lasting meaning reaches a durable owner before its source goes. No
requirement asks for the design placement or the Design answer, so the first work unit
adds that text before anything relies on it:

| Requirement | Proposed text |
| --- | --- |
| New REQ-0015-FR-0016 | A design that is not implemented yet must live in the Spec Package that implements it, and every Spec must answer whether it needs one. |
| REQ-0015-FR-0006 | The flow is Requirement, Spec with its design when needed, implementation and Operations. The structure that exists is recorded in Stage 00. |
| REQ-0017-FR-0002, FR-0004, FR-0005, FR-0009 to FR-0011 | Each Stage 02 clause names the design of a Spec Package instead. |

#### Design

[The design](design.md) decides the place of a design (DEC-0001), the answer in every
Spec (DEC-0002) and the package member that holds it (DEC-0003).

### Consumers

- @buenhyden, who decides the open points and approves the package.
- Authors and agents who write documents, and the checkers and tests that read the Registry.

## Scope

### In Scope

1. In one change: the requirement text, the design kind (checker, Registry, template,
   Design answer) and every policy, guide, skill and role that states the flow. It
   includes this sentence: no new document enters `docs/02.architecture`.
2. In one change right after: the removal of `docs/02.architecture` and what depends on it.
3. The six audit answers under Behavior Contract.

### Out of Scope

- Language, writing form and template form. A later package takes them and first settles
  two conflicts: DOCUMENTATION-PROTOCOL-R90 forbids applying the current authoring
  language back to template sources, and the `ws-*` profiles are English but register
  Korean headings.
- Any status value or lifecycle table. The Registry owns the values.
- `docs/99.templates/01.contracts/reference-contract.json`. It is shared and adopted
  unchanged (APPROVAL-BOUNDARIES-R23).
- The requirement REQ-0008-FR-0006 and the citations of SPEC-0007 and SPEC-0009, which
  their own change holds.
- Editing terminal Tasks or records of past events, and any host or remote change.

## Behavior Contract

### Inputs and Outputs

Input: the owner's decision, the audit questions below and the tracked tree at `a2db3fa`.

| ID | What was missing | What the rule will say |
| --- | --- | --- |
| F1 | No record row for a bug fix, and no line between behavior and routine content | The fix comes first: a change that restores behavior which a current document or test already states needs a failing test and a change description. Otherwise a Spec is needed for new behavior, or when a requirement, component boundary, interface, significant policy, stored data or trust boundary changes, or a dependency is added or replaced (not a version update), or when this is unclear. This replaces the row "Behavior or significant policy" of the SDLC record table, and the row on structure, authority or a common form names the design of the Spec Package |
| F3 | No rule when no requirement fits | When no requirement asks for a new behavior, the requirement is added first, in the package's first Task. Citing the nearest one is not allowed |
| F4 | A Spec need not say whether a design is needed | Every Spec answers under `#### Design` below Goal, with the link and decision numbers or `None:` and the reason. `spec_packages.py` checks it; the registered subsections do not change |
| F5 | The Stage 02 guides state their own parent rule for a decision record | The guides go. A package decision has no parent of its own; its Spec carries the requirement. A workspace decision record has no `parent_ids`; it links the Architecture Description or the Requirement Package under Related Documents |
| F6 | The Stage 02 READMEs say new numbers start at 1, against the Registry | The guides go. The next number of any counter with a Registry identity space is the `next_number` of that space, and a retired number is not reused |
| F11 | A postmortem action must link its owner Task, but a durable document may not link a Spec Package | The row names the Task identifier as text and the durable target document as the current owner. It links no Spec Package |

For F11, `operations_catalog.py` accepts as current owner a tracked document, named by
identifier or by path in backticks, whose status is not terminal. A completed Task is
terminal, so a Task identifier alone fails once the work is done. The durable target
passes before and after. No checker change is needed for this.

Consumers of Stage 02 (`git grep` for the path, the `PROD-` identifiers, the profile
names and "Stage 02"; `secrets/` not read):

| Group | Where | Unit |
| --- | --- | --- |
| Flow statements | SDLC (record table, sequence and lifecycle figure); documentation protocol R5, R133, R157 with its text on corrective actions, R245, R256, R257, R273 to R277; matrix R37; document relations; `docs/README.md` (the order of the stages); the glossary (package members); `.agents/governance/standards.md` (two places); skills `adr-writing` and `requirements-to-design-agent`; Stage 01, 03 and 05 guides; Stage 03 README; one line "no new documents" in the guide and READMEs of `docs/02.architecture` | W1 |
| Design kind | `spec_packages.py`, `lifecycle/occupancy.py` and `operations_catalog.py`, which read the file names of a package, and their tests; `registry.json`; Stage 03 templates. The new design template names the core role `architecture` as `pending-migration`, which only the product template names today | W1 |
| Removal rules | Documentation protocol R243 and R278; document relations reference direction | W2 |
| Checkers | `scripts/lib/document_governance/` (architecture, numbered folders, identity history, reference direction, links, taxonomy, registry, metadata, occupancy), the agent governance contract, the event hook, and their tests | W2 |
| Registry and adoption | Two product profiles and template roles, folder entries; the core role `decision` moves to the workspace decision template as `pending-migration`; `reference-adoption.json` | W2 |
| Folder and forms | The folder with its guides and generated `CLAUDE.md`; two product templates; `ws-*` template prompts | W2 |
| Navigation and surfaces | READMEs under the root, `docs/`, `labs/` and `scripts/`; other `docs/00.workspace/` mentions; `.agents/` README and knowledge; the generated Antigravity rule; workflow contract; issue form | W2 |
| Kept | The shared contract, incident records, terminal Tasks, old Registry fixtures, `PROD-` numbers in reserved lists, `infra/` ledgers and the secret catalog | None |
| Not read | `secrets/SENSITIVE_ENV_VARS.md.example`, one match | Operator checks it |

The open Specs get these Design answers in W1:

| Spec | Answer |
| --- | --- |
| SPEC-0001 | `None:` it runs the existing design; only a pinned image pair and attempt identifier change |
| SPEC-0007 | `None:` built before this rule; its flows and ledger are contracted in the Spec |
| SPEC-0009 | `None:` built before this rule; the same applies |
| SPEC-0010 | `None:` built before this rule; one skill of an existing kind |

### Failure Behavior

- A check refuses `design.md` or a removal: fix the checker and its test in the same
  change. Documents never go around a gate.
- The requirement text is not approved: W1 does not start.
- The checks cannot pass with the shared contract unchanged: W2 stops and the owner of
  the contract decides.
- Promotion finds content without an owner: the source stays and the Task records it.

## Acceptance Criteria

### Criteria

- **AC-0001**: An agent that wrote none of the change finds exactly one answer in current
  documents to each question: does this bug fix need a Spec (F1); what comes first when
  no requirement fits (F3); how does a Spec say whether it needs a design (F4); what is
  the parent of a decision (F5); where does the next number come from (F6); what does a
  postmortem action name as its owner (F11).
- **AC-0002**: The registered checks accept a package with `design.md`. They refuse a
  current Spec without a Design answer, and a running Task or readiness for removal while
  the `design.md` of the package is not approved. A design in another package is left to
  review.
- **AC-0003**: `docs/02.architecture` is gone, and nothing current depends on it except
  the shared contract, records of the past and reserved numbers. The registered checks
  pass.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | One answer for each question | The merged tree | One reader | AC-0001 | Review record |
| CHK-0002 | The checks accept and refuse as intended | Checker tests | Not the quality of a design | AC-0002 | Test result |
| CHK-0003 | Absence and consistency | Tracked tree and document checks | No runtime | AC-0003 | Search and check results |
