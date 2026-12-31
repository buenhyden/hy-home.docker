---
title: "Document Retention and Retirement Requirements"
version: "6.1.0"
type: "sdlc/requirement"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "requirements"
artifact_id: "REQ-0017"
created: "2026-09-01"
---

# Document Retention and Retirement Requirements

## Overview

### Problem and Outcome

Retention rules must outlive the change that introduced them. A document remains
current while it owns current meaning; when it leaves, readers must still find
what it held, why it left, and its current owner. Its still-current substance is
summarized into a current owner, the original is deleted, version history is the
record of the removed body, and its number stays retired. Age, corpus size, and
absent incoming links cannot by themselves authorize deletion.

### Stakeholders

- Maintainers need durable retention and review criteria independent of old Tasks.
- Agents need enforceable lifecycle, approval, retirement, and citation boundaries.
- Auditors need discoverable lineage and the original context of decisions.

The owner, @buenhyden, writes, reviews and accepts this package.

## Scope

### In Scope

This package covers how documents are retained, retired and summarized into a current owner, and the registered checks that enforce it, as stated in the Overview.

### Constraints and Exclusions

- Retirement summarizes before it deletes: the lineage of a removed record lives
  in its durable owner (Stage 00, 01 or 05, or agent governance), or, when the
  design of a Spec Package is replaced before promotion, its successor, never in
  a Stage 98 copy.
- Retired numbers are recorded only in the Registry `reserved_history` of their
  identity space, and that list only grows.
- Distinguish worktree, index, and target commit. Missing objects and
  unavailable history are explicit verification limits, never success.
- Restore history into a separately explained current owner; do not silently
  recreate a removed record as current authority. Secret exposure requires
  separately authorized security response, not ordinary retirement.

## Requirements

| Requirement ID | Statement | Rationale | Acceptance | Priority |
| --- | --- | --- | --- | --- |
| REQ-0017-FR-0001 | Retention uses lifecycle and ownership. Age and corpus size may trigger review but never determine automatic removal. | Age, corpus size and absent incoming links cannot by themselves authorize deletion. | No document is removed automatically because of its age or the corpus size; those only trigger review. | must |
| REQ-0017-FR-0002 | Retiring a package or standalone document summarizes its still-current substance into its durable owner (Stage 00, 01 or 05, or agent governance), or, when the design of a Spec Package is replaced before promotion, its successor, deletes the original in the same change, or, in a staged promotion, in the last change of that promotion, and, as an authoring rule, adds its number to its identity space's Registry `reserved_history`. Version history is the record of the removed body. | When a document leaves, readers must still find what it held, why it left and its current owner; version history is the record of the removed body. | A retired document's still-current substance appears in its durable owner (Stage 00, 01 or 05, or agent governance), or, when the design of a Spec Package is replaced before promotion, its successor, the original is deleted in the same change, or, in a staged promotion, in the last change of that promotion, and its number is in its identity space's `reserved_history`. | must |
| REQ-0017-FR-0003 | Registered checks reject a Stage 01 gap or a Stage 03 package removal whose number is not reserved, regardless of incoming links; a copy of the removed document anywhere, including Stage 98, never stands in for the reserved number. For every identity space, they reject dropping a number from `reserved_history`. Other standalone removals rely on the retirement authoring rule above. | A retired document's number stays retired, and absent incoming links cannot by themselves authorize deletion. | A Stage 03 removal or Stage 01 gap passes only when its number is reserved in the checked tree's Registry, an archive copy or branch receipt does not substitute, and dropping a number from any `reserved_history` fails against the trusted base. | must |
| REQ-0017-FR-0004 | Still-current obligations, decisions, structure, and procedures move to their canonical governance, Stage 00, 01, or 05 owner, or, when the design of a Spec Package is replaced before promotion, its successor, before their source is retired. | Retention rules must outlive the change that introduced them, and maintainers need durable criteria independent of old Tasks. | Retirement rules can be read from governance without loading a Spec Package. | must |
| REQ-0017-FR-0005 | Every implemented capability has a Stage 01 Requirement owner and a Stage 00, Stage 05 or agent governance owner of its structure and operation; the design of a Spec Package counts until it is promoted. Stage 03 retirement preserves that coverage. | This package records no rationale for this requirement. | Every implemented capability names a Stage 01 Requirement owner and a Stage 00, Stage 05 or agent governance owner, or the design of a Spec Package not yet promoted, and no Stage 03 retirement removes that coverage. | must |
| REQ-0017-FR-0009 | Stage 03 occupancy is judged per package using registered Spec, design, Plan, and Task terminal sets. A package is ready for removal review when its Spec, its design when it has one, and its Plan are approved (or validly cancelled), every Task or Execution Item is terminal, every numbered Spec criterion is accepted or `not-required`, and no required non-PASS observation is unresolved; an older Task format without the typed Criterion Acceptance table counts when it records every criterion as PASS or accepted and leaves no required non-PASS observation unresolved. Readiness is derived and never stored. A ready package with an approved Spec may wait in Stage 03 until its removal is approved, then is deleted with its number reserved. A terminal Task's link into a deleted package whose number is reserved is not a link failure. In an unfinished package, completed and validly cancelled Tasks may remain but a terminal design or Plan may not. A cancelled Spec keeps no member in the active stage. Other stages keep per-document disposition rules. Cancelling a Task requires a trusted approval and a record of its approving authority and date. The Task records the reason, an authorization reference and each criterion disposition. A disposition identifies a successor non-cancelled package Task or references an approved withdrawal. An empty disposition list means there were no assigned criteria. A criterion still numbered in the Spec keeps its completion obligations after withdrawal. A separate `not-required` decision may close it without PASS evidence. Waiting grants neither new work nor removal permission. | Agents need enforceable lifecycle, approval, retirement and citation boundaries. | A waiting package passes occupancy only with terminal members and valid cancellations, and withdrawal alone never satisfies a still-numbered criterion. | must |
| REQ-0017-FR-0010 | Stage 03 packages contract bounded changes and hold their design when one is needed. Steady-state meaning belongs to its Stage 00, 01 or 05 owner, or agent governance, and transfers there before retirement. | This package records no rationale for this requirement. | Before a Stage 03 package retires, its steady-state meaning is present in its Stage 00, 01 or 05 owner, or in agent governance. | must |
| REQ-0017-FR-0011 | Stages 01, 03 and 05 preserve discoverable lineage through purpose-bearing directional references and their required structural relations. Domain requirements need not duplicate this obligation; reciprocal links and a complete document set are not universal requirements. | Auditors need discoverable lineage and the original context of decisions. | Required references resolve with their declared meaning, and changed or removed targets identify affected inbound consumers without requiring a reciprocal link or an unrelated artifact. | must |
| REQ-0017-FR-0013 | Stage 98 holds only a formally deprecated durable document that an audit or security reason requires, admitted by DOCUMENTATION-PROTOCOL-R213, besides the README that describes the disposition scheme. A registered check fails on any other tracked file under `docs/98.archive/`. | The lineage of a removed record lives in its durable owner (Stage 00, 01 or 05, or agent governance), or, when the design of a Spec Package is replaced before promotion, its successor, never in a Stage 98 copy. | Any tracked file under `docs/98.archive/` other than its README and an admitted record fails the corpus lifecycle occupancy check. | must |
| REQ-0017-FR-0014 | Current documents do not link into `docs/98.archive/` and do not name a retired identity in `parent_ids`, `supersedes`, or `superseded_by`. A retired identity may appear in prose where it explains lineage. | This package records no rationale for this requirement. | No current document links into Stage 98 or names a retired identity in a typed reference. | must |
| REQ-0017-FR-0015 | No recovery ledger is introduced: version history is the record of removed bodies. Existing Task Commit Ledgers remain original execution evidence. | Version history is the record of the removed body. | No recovery ledger exists in the tree, and existing Task Commit Ledgers are left unchanged. | must |
| REQ-0017-FR-0016 | A resolved Incident carries its actual nonempty `resolved_at` value. Its bundle and corrective-work owner preserve closure evidence without claiming all corrective work is complete. | This package records no rationale for this requirement. | Every resolved Incident has a nonempty `resolved_at`, and its bundle does not claim all corrective work complete. | must |
| REQ-0017-NFR-0006 | Checks derive judgments from the selected tree and that tree's own Registry. A missing, symlinked, unreadable, or invalid Registry reserves nothing. Fixed corpus counts and custom digest or expected-commit ledgers do not decide retention; measure: the same tree and Registry give the same verdict. | This package records no rationale for this requirement. | The same tree and Registry give the same verdict, a missing, symlinked, unreadable or invalid Registry reserves nothing, and current metadata, lifecycle, link and affected regression checks pass on the explicitly selected snapshot with unavailable checks reported. | must |

| Requirement ID | Attribute | Measure | Unit | Environment | Criterion |
| --- | --- | --- | --- | --- | --- |
| REQ-0017-NFR-0006 | Determinism | The same tree and Registry give the same verdict. | The package records no unit for this measure. | The selected tree and that tree's own Registry, on an explicitly selected snapshot. | The same verdict for the same tree and Registry; a missing, symlinked, unreadable or invalid Registry reserves nothing; unavailable checks are reported. |

### Functional Requirements

- **REQ-0017-FR-0001**: Retention uses lifecycle and ownership. Age and corpus
  size may trigger review but never determine automatic removal.
- **REQ-0017-FR-0002**: Retiring a package or standalone document summarizes its
  still-current substance into its durable owner (Stage 00, 01 or 05, or agent
  governance), or, when the design of a Spec Package is replaced before promotion,
  its successor, deletes the original in the same change, or, in a staged
  promotion, in the last change of that promotion, and, as an authoring rule, adds its
  number to its identity space's Registry `reserved_history`. Version history is
  the record of the removed body.
- **REQ-0017-FR-0003**: Registered checks reject a Stage 01 gap or a Stage 03
  package removal whose number is not reserved, regardless of incoming links;
  a copy of the removed document anywhere, including Stage 98, never stands in
  for the reserved number. For every identity space, they reject dropping a
  number from `reserved_history`. Other standalone removals rely on the
  retirement authoring rule above.
- **REQ-0017-FR-0004**: Still-current obligations, decisions, structure, and
  procedures move to their canonical governance, Stage 00, 01, or 05 owner, or,
  when the design of a Spec Package is replaced before promotion, its successor, before
  their source is retired.
- **REQ-0017-FR-0005**: Every implemented capability has a Stage 01 Requirement
  owner and a Stage 00, Stage 05 or agent governance owner of its structure and
  operation; the design of a Spec Package counts until it is promoted. Stage 03
  retirement preserves that coverage.
- **REQ-0017-FR-0009**: Stage 03 occupancy is judged per package using registered
  Spec, design, Plan, and Task terminal sets. A package is ready for removal
  review when its Spec, its design when it has one, and its Plan are approved
  (or validly cancelled),
  every Task or Execution Item is terminal, every numbered Spec criterion is
  accepted or `not-required`, and no required non-PASS observation is
  unresolved; an older Task format without the typed Criterion Acceptance table
  counts when it records every criterion as PASS or accepted and leaves no
  required non-PASS observation unresolved. Readiness is derived and never
  stored.
  A ready package with an approved Spec may wait in Stage 03 until its removal
  is approved, then is deleted with its number reserved. A terminal Task's link
  into a deleted package whose number is reserved is not a link failure. In
  an unfinished package, completed and validly cancelled Tasks may
  remain but a terminal design or Plan may not. A cancelled Spec keeps no member in the
  active stage. Other stages keep per-document disposition rules.
  Cancelling a Task requires a trusted approval and a record of its approving
  authority and date. The Task records the reason, an authorization reference
  and each criterion disposition. A disposition identifies a successor
  non-cancelled package Task or references an approved withdrawal. An empty
  disposition list means there were no assigned criteria. A criterion still
  numbered in the Spec keeps its completion obligations after withdrawal.
  A separate `not-required` decision may close it without PASS evidence.
  Waiting grants neither new work nor removal permission.
- **REQ-0017-FR-0010**: Stage 03 packages contract bounded changes and hold their
  design when one is needed. Steady-state meaning belongs to its Stage 00, 01 or 05 owner, or agent governance, and
  transfers there before retirement.
- **REQ-0017-FR-0011**: Stages 01, 03 and 05 preserve discoverable lineage through
  purpose-bearing directional references and required structural relations.
  Domain requirements need not duplicate this obligation. Reciprocal links and
  a complete document set are not universal requirements; changed or removed
  targets identify their affected inbound consumers.
- **REQ-0017-FR-0013**: Stage 98 holds only a formally deprecated durable
  document that an audit or security reason requires, admitted by
  DOCUMENTATION-PROTOCOL-R213, besides the README that describes the
  disposition scheme. A registered check fails on any other tracked file under
  `docs/98.archive/`.
- **REQ-0017-FR-0014**: Current documents do not link into `docs/98.archive/` and
  do not name a retired identity in `parent_ids`, `supersedes`, or
  `superseded_by`. A retired identity may appear in prose where it explains
  lineage.
- **REQ-0017-FR-0015**: No recovery ledger is introduced: version history is the
  record of removed bodies. Existing Task Commit Ledgers remain original
  execution evidence.
- **REQ-0017-FR-0016**: A resolved Incident carries its actual nonempty
  `resolved_at` value. Its bundle and corrective-work owner preserve closure
  evidence without claiming all corrective work is complete.

### Quality Requirements

- **REQ-0017-NFR-0006 — Determinism**: Checks derive judgments from the selected tree and that
  tree's own Registry. A missing, symlinked, unreadable, or invalid Registry
  reserves nothing. Fixed corpus counts and custom digest or expected-commit
  ledgers do not decide retention; measure: the same
  tree and Registry give the same verdict.

## Traceability

### Sources

- [Documentation protocol](../00.workspace/03.process/0003-documentation-protocol.md)
- [Stage authoring matrix](../00.workspace/01.project/0002-stage-authoring-matrix.md)
- [Stage 99 registry](../99.templates/registry.json)

### Verification Links

#### Acceptance Conditions

- **REQ-0017-FR-0001**: No document is removed automatically because of its age
  or the corpus size; those only trigger review.
- **REQ-0017-FR-0002**: A retired package or standalone document's still-current
  substance appears in its durable owner (Stage 00, 01 or 05, or agent
  governance), or, when the design of a Spec Package is replaced before promotion,
  its successor, the original is deleted in the same change, or, in a staged
  promotion, in the last change of that promotion, and its number is in its
  identity space's `reserved_history`.
- **REQ-0017-FR-0003**: A Stage 03 removal or Stage 01 gap passes only when its
  number is reserved in the checked tree's Registry; an archive copy or a
  branch receipt does not substitute. Dropping a number from any identity
  space's `reserved_history` fails against the trusted base.
- **REQ-0017-FR-0004**: Retirement rules can be read from governance without
  loading a Spec Package.
- **REQ-0017-FR-0005**: Every implemented capability names a Stage 01
  Requirement owner and a Stage 00, Stage 05 or agent governance owner, or the
  design of a Spec Package not yet promoted, and no Stage 03 retirement removes
  that coverage.
- **REQ-0017-FR-0009**: A waiting package passes occupancy only with terminal
  members and valid cancellations. Withdrawal alone never satisfies a
  still-numbered criterion.
- **REQ-0017-FR-0010**: Before a Stage 03 package retires, its steady-state
  meaning is present in its Stage 00, 01 or 05 owner, or in agent governance.
- **REQ-0017-FR-0011**: Purpose-bearing references between Stages 01, 03 and 05
  and their required structural relations resolve under the registered link
  checks. Changes identify affected inbound consumers without requiring
  reciprocal links or an unrelated artifact.
- **REQ-0017-FR-0013**: Any tracked file under `docs/98.archive/` other than
  its README and an admitted record fails the corpus lifecycle occupancy check.
- **REQ-0017-FR-0014**: No current document links into Stage 98 or names a
  retired identity in a typed reference.
- **REQ-0017-FR-0015**: No recovery ledger exists in the tree, and existing
  Task Commit Ledgers are left unchanged.
- **REQ-0017-FR-0016**: Every resolved Incident has a nonempty `resolved_at`,
  and its bundle does not claim all corrective work complete.
- **REQ-0017-NFR-0006**: The same tree and Registry give the same verdict, and
  a missing, symlinked, unreadable or invalid Registry reserves nothing.
  Current metadata, lifecycle, link and affected regression checks pass on the
  explicitly selected snapshot; unavailable checks are reported.

#### Verification Method

Each condition is judged by running the registered metadata, lifecycle, link and regression checks on the explicitly selected snapshot; unavailable checks are reported, not treated as passing. The Task that runs a check records its results in its evidence rows. The owner named in the frontmatter, @buenhyden, judges each condition from that evidence. The same owner accepts the requirement once every condition is judged met.

#### Downstream Links

- [Document lifecycle architecture](../00.workspace/02.architecture/01.descriptions/0002-document-lifecycle-governance.md)
- [WS-ADR-0007 Summarize-and-delete retirement](../00.workspace/02.architecture/02.decisions/0007-summarize-and-delete-retirement.md)
- [WS-ADR-0003 Package waiting and Task cancellation](../00.workspace/02.architecture/02.decisions/0003-package-disposition-wait-and-task-cancellation.md)
- [WS-ADR-0005 Authority parents and criterion acceptance](../00.workspace/02.architecture/02.decisions/0005-authority-parents-and-criterion-acceptance.md)
- Retired ADRs are superseded historical decisions.
- Retired Specs delivered the second implementation-alignment corrections of paths, links, Registry exceptions and secret names, and the REQ-0018 approval with the promotion of its dependent documents.
- A retired Spec delivered the third implementation-alignment corrections: Stage 02 labels that named deleted Spec paths, the OpenBao audit wording, the PROD-ADR-0009 acceptance and the promotion of matching Stage 05 documents.
- A retired Spec removed the legacy statuses and lineage keys from the Stage 01 to 03 lifecycles and profiles, the archive profiles and templates, and a retired ADR.
- Retired Specs
  delivered the archive-check removal, the Stage 98 deletion, the completed
  package deletion and the proof-source change. A retired Spec retired three
  earlier items, whose numbers stay reserved in the Registry: a Tombstone
  namespace rule, immutable Stage 98 captures, and one capture record per
  unit. Stage 98 no longer holds records.
