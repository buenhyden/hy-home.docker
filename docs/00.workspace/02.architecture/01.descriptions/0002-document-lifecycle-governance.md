---
title: "Document Lifecycle Governance Architecture"
version: "5.1.1"
type: "governance/workspace-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-01"
artifact_id: "WS-AD-0002"
created: "2026-09-01"
---

# Document Lifecycle Governance Architecture

## 이해관계자와 관심사

The Registry defines document shape and retired numbers; current stage owners
retain durable meaning, and Tasks record actual execution; a removed body's
still-current meaning lives in its current owner. Approval, criterion acceptance, and retirement are
separate facts.

Governance owns when documents remain current, leave active stages, are
reassessed, and may be removed from the working tree. This Description explains
which components read which authority and what their checks establish.
Maintainers and agents use the same contracts before claiming completion.

## 제어 평면 및 시스템 경계

Inside the boundary are the Stage 99 Registry, current stage trees, and
registered document validators. Stage 98 holds only its README today (R213). Current
owners hold the kept meaning of removed bodies, and the current Task and the
approval boundaries are the current approval source; Git history is not a
required input. CI chooses trusted comparison snapshots but does not grant
retirement authority. Runtime systems, secret
access, and remote integration remain separately authorized actions.

Maintainers and agents read the Stage 99 Registry, current stage trees and registered validators. CI chooses trusted comparison snapshots; current owners and the current Task, not Git history, supply kept meaning and approval.

## 구성 요소와 인터페이스

### Building Blocks

- `scripts/lib/document_governance/registry.py` loads profiles, lifecycles, and
  identity spaces, including each space's `reserved_history` of retired
  numbers. The Registry is the machine authority for their shape and permitted
  values.
- `scripts/lib/document_governance/spec_packages.py` loads bounded current and
  historical package snapshots, judges Evidence, criterion acceptance and
  removal readiness, reads the one `design.md` a package may hold and the Design
  answer of every current Spec, accepts a Stage 03 removal only when its number is
  reserved in the checked tree's Registry, and supplies the shared cancellation
  judgment and acceptance-criterion parser.
- `scripts/lib/document_governance/requirements.py` accepts a Stage 01 gap only
  when its number is reserved, and `identity_history.py` rejects dropping a
  reserved number against the trusted base.
- `scripts/lib/document_governance/lifecycle/occupancy.py` judges Stage 03
  package occupancy and fails on any tracked Stage 98 file but its README
  and an admitted deprecated durable record.
- `scripts/lib/document_governance/references.py` derives Stage 90 package
  membership.
- `scripts/lib/document_governance/links.py` checks current links, anchors,
  navigation, and fenced commands.
- The Registry separates the numbered `ws-environment-spec` and
  `ws-maintenance-guide` profiles from generic knowledge and product Operations
  documents. Both use the common guide kind and workspace scope, each with its
  own English template.
  `scripts/validation/check-script-manifest.py` admits the registered active
  maintenance profile as a harness documentation owner, preserving canonical
  product Runbook admission and actual script-use checks.
- Registered metadata, document-link, and corpus-lifecycle entrypoints expose
  these judgments through gate profiles. `metadata/heading.py` enforces the
  Registry's section contracts so authored declarations and checks agree.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Stage 99 Registry contract | [Stage 99 Registry](../../../99.templates/registry.json) loaded by `scripts/lib/document_governance/registry.py` | Document validators and `metadata/heading.py` | [Stage 99 Registry](../../../99.templates/registry.json) | A missing, symlinked, unreadable or invalid Registry yields findings. |
| Metadata, document-link and corpus-lifecycle gate entrypoints | Registered validators in `scripts/manifest.yaml` | `scripts/validation/run-ci-gate.py` and maintainers and agents | `scripts/manifest.yaml` | Unsafe traversal yields findings; exceeding a resource limit is a diagnostic. |
| Git comparison base | Git (`HEAD` locally, trusted base supplied by CI) | `spec_packages.py` and `identity_history.py` | The description links no contract for this interface. | A missing comparison object or insufficient history is reported as a limit; no current rule needs a removed body. |
| Task approval references | Current Task approval headings | The cancellation reader | [Approval Boundaries](../../04.quality/0001-approval-boundaries.md#authorization-source-and-records) | Unresolved required approval references and unsupported source labels yield findings. |
| Workspace operation documentation owner | Active registered `ws-maintenance-guide` document | Script Manifest authority validation | [Documentation protocol](../../03.process/0003-documentation-protocol.md) and [Registry](../../../99.templates/registry.json) | Draft, wrong profile/type/scope, unreadable paths and missing actual script use yield findings; onboarding and generic knowledge are not operation owners. |

- The Registry is the machine authority for profile shape, lifecycles, identity spaces and each space's `reserved_history`.
- Metadata, document-link and corpus-lifecycle entrypoints expose the judgments through gate profiles registered in `scripts/manifest.yaml` and selected by `scripts/validation/run-ci-gate.py`.
- `metadata/heading.py` enforces the Registry's section contracts.

## 실행·수명주기 관점

### Runtime View

Load Registry contracts before classifying documents. Enumerate the selected
current snapshot and read the comparison base through bounded Git operations.
Normal work compares only against `HEAD` or the trusted base; no check walks
earlier history objects to establish current meaning.
A member missing from a retained package differs from an entire package leaving
Stage 03. An entire package leaves only when its Spec number is reserved; a copy
elsewhere, including under Stage 98, grants nothing.

Draft authoring and review remain available. Runtime documentation ownership
requires the admitted active maintenance profile, its guide type, workspace
scope with a nonempty subject and actual script-use proof. An active guide
does not authorize a command, a service operation or criterion acceptance;
the applicable trusted request still owns that permission. Product backup and
restore stay in RUN-0021, including the shared-memory backup exclusion.

A design that is not built yet is a member of the Spec Package that builds it. It
takes the Plan's lifecycle in the Registry and no identity space. The package
reader refuses a current Spec whose Design answer is missing or does not match
its package, and a running Task or a new completion while the design is not
approved; readiness names an unapproved design. A Plan ahead of its design and
the removal of a design from a package that stays are refused as well. It does not read the design of
another package, whose use a Spec states as text.

Traceability uses declared directional relations and derived inbound impact,
with reference direction and relation writers owned by
[Document Relations](../../03.process/0001-document-relations.md).
It does not require every artifact family or a reciprocal document link.
Current stage readiness keeps unfinished duties and actual acceptance with
their owners, without a stored completion census or a second progress ledger.

Completion and disposition are separate. Write permanent outcomes into current
owners and final evidence into the Task. A package with an approved Spec, design
when it has one, and Plan may wait once it is ready for removal review as WS-ADR-0005 defines it, and
is deleted once its removal is approved. In an
unfinished package, completed and validly cancelled Tasks may remain, but a
terminal design or Plan may not. Cancelled Specs keep no members in active Stage 03.
Stage 01 to 03 documents use no deprecated, superseded, retired, or archived
status; a replaced document is summarized into its owner and deleted. The occupancy branch reads per-profile terminal sets from Registry;
standalone documents retain their existing per-document rule.

Cancellation uses one structural judgment for occupancy and package validation.
The current Task shape requires `reason`, `authorization_ref`, and
`criteria_disposition`. Each disposition names a criterion and either a
`successor` or a `withdrawal_ref`. Reassignment stays in the package and cannot
point to the same Task or another cancelled Task. The criterion keeps its
completion obligations. An empty list records that no acceptance criterion
was assigned. The reader checks that approval references
resolve to unique same-Task headings with supported source labels. The current
trusted approval is resolved through
[Approval Boundaries](../../04.quality/0001-approval-boundaries.md#authorization-source-and-records).

Retirement summarizes the removed record's still-current substance into its
durable owner (Stage 00, Stage 01, Stage 05 or agent governance; the design of a
new Spec Package only for a part that is not built), in its lineage section
where its form has one, and deletes the original in the same change, or, in a
staged promotion, in the last change of that promotion. The Registry
`reserved_history` gains its number and never loses one. Current documents do
not link into Stage 98 or name a retired identity in a typed reference.

Stage 03 Spec Packages, with their designs, are temporary; Stage 02
(`docs/02.architecture/`) is retired and removed. When their work ends, still-current substance is promoted into a durable owner
(`docs/00.workspace/`, Stage 05 operations or the product's own files) and the
package is deleted; a durable owner does not cite it. The P17
cutover, completed on 2026-12-16, applied the gapless renumbering atomically
with references and the actual stage and profile consumers, and reset the
managed Git commit and tag history
([WS-ADR-0007](../02.decisions/0007-summarize-and-delete-retirement.md)).

### Deployment View

Validators are registered in `scripts/manifest.yaml` and selected by
`scripts/validation/run-ci-gate.py`. Local comparison normally uses `HEAD`; CI
supplies its trusted base. Evidence identifies whether validation examined the
worktree, index, target commit, or historical source context. These read-only
checks do not write documents or operate services. Full gate or remote runs
retain their own authorization and execution evidence requirements.

### Failure and Recovery

Unsafe traversal, unresolved required approval references, unsupported source
labels, and a missing, symlinked, unreadable or invalid Registry yield findings.
Exceeding a resource limit is a diagnostic. A missing comparison object or
insufficient history is reported as a limit; current meaning is recovered from
the current owner, not from history.

## 품질 속성 및 제약

### Constraints

Runtime systems, secret access and remote integration remain separately authorized actions. Validators are read-only, fail closed on unsafe traversal or an invalid Registry, and keep Git reads, enumeration and file data within resource limits.

### Quality Attributes

- Fail closed: unsafe traversal, invalid recorded approval references and
  a missing, symlinked, unreadable or invalid Registry yield findings.
- Derived: membership and current judgments come from the Registry and the
  selected tree rather than fixed counts or invented digest ledgers.
- Bounded: Git reads, directory enumeration, and file data have resource limits;
  exceeding one is a diagnostic, never an automatic retention action.
- Immutable evidence: original Task Commit Ledgers remain unchanged, and the
  current owner holds the kept meaning of removed bodies.
- Separable: governance explains the rule without loading a package; this
  Description explains enforcement without relying on a past execution Task.

### Risks

- Metadata `check-changed` compares current and base bodies with
  `changed_boundary=True` to reject newly introduced template instructions and
  tokens. Two template-source calls using `False` in `reference.py` do not
  disable that production path. Existing debt and introduced violations are
  distinct; a changed-only pass does not prove corpus-wide cleanup.
- `TARGET_TEMPLATE_LITERALS` retains the residual `<!-- Target:` marker rule.
  Current templates and metadata reports no longer generate the marker.
  A retired Spec task recorded the historical cleanup evidence; its observed count is
  not a permanent contract.
- Eight domains have both a tier and an optimization-hardening Description.
  REQ-0017-FR-0005 requires clear ownership; the hardening Descriptions link
  their tier Description, but the pairs are not consolidated, and their unique
  content prevents resolving that through simple retirement.
- A removed body is not recoverable from the working tree, and after the P17
  history reset not from this repository's history either. The current owner
  holds what is kept; that is never a reason to keep a copy in Stage 98.
- Deleting a document, and the P17 history reset, do not guarantee erasure of
  GitHub pull request refs, server caches, other clones or forks. Security
  response remains a separate workflow.

### Trade-offs

- Retirement summarizes and deletes instead of keeping copies, so the
  current owner holds what is kept and no recovery from history is required,
  never a reason to keep a copy in Stage 98 (Runtime View, Risks).
- Git reads, enumeration and file data are bounded; exceeding a limit is a
  diagnostic, never an automatic retention action (Quality Attributes).
- Metadata `check-changed` judges only introduced violations, so a
  changed-only pass does not prove corpus-wide cleanup (Risks).
- Eight tier and optimization-hardening Description pairs stay unconsolidated
  because their unique content prevents resolving them through simple
  retirement (Risks).
- Deleting a document and the P17 history reset do not guarantee erasure of
  pull request refs, caches, clones or forks; security response remains a
  separate workflow (Risks).

## Related Documents

Parent trace (formerly the `parent_ids` frontmatter): [REQ-0017 Document Retention and Retirement Requirements](../../../01.requirements/0017-document-retention-and-retirement.md).

### Decisions

- [WS-ADR-0001 Canonical agent governance home](../02.decisions/0001-canonical-agent-governance-home.md)
- [WS-ADR-0003 Package waiting and Task cancellation](../02.decisions/0003-package-disposition-wait-and-task-cancellation.md)
- [WS-ADR-0004 README navigation and document language](../02.decisions/0004-readme-navigation-and-document-language.md)
- [WS-ADR-0005 Authority parents and criterion acceptance](../02.decisions/0005-authority-parents-and-criterion-acceptance.md)
- [WS-ADR-0007 Summarize-and-delete retirement](../02.decisions/0007-summarize-and-delete-retirement.md)
- [WS-ADR-0008 Operations documents in role and domain folders](../02.decisions/0008-operations-role-and-domain-folders.md)
- [WS-ADR-0009 Numbered classification folders and workspace ownership](../02.decisions/0009-numbered-folders-and-workspace-ownership.md)

### Requirement Mapping

- [REQ-0017 Document retention and retirement](../../../01.requirements/0017-document-retention-and-retirement.md)

### Currentness and Lineage

- Five archive-model ADRs were retired before the P17 cutover; the `adr` space reserves no number after it. WS-ADR-0003 (Supersession) summarizes them and WS-ADR-0007 owns the current retirement rule.
- Retired Specs delivered the second implementation-alignment corrections of paths, links, Registry exceptions and secret names, and the REQ-0018 approval with the promotion of its dependent documents.
- A retired Spec delivered the third implementation-alignment corrections: Stage 02 labels that named deleted Spec paths, the OpenBao audit wording, the PROD-ADR-0009 acceptance and the promotion of matching Stage 05 documents.
- A retired Spec removed the legacy statuses and lineage keys from the Stage 01 to 03 lifecycles and profiles, the archive profiles and templates, and a retired ADR.
- Retired Specs delivered the Stage 98 check removal and deletion, the completed-package deletion rule and the generation 6 proof source.
- [Documentation protocol](../../03.process/0003-documentation-protocol.md)
- [Document relations](../../03.process/0001-document-relations.md)

### Evolution

- A new lifecycle rule enters through the Registry and its validator together,
  so the declaration and the check never diverge.
