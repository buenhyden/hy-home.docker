---
title: "Numbered Classification Folders and Workspace Ownership"
version: "2.0.7"
type: "governance/workspace-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
artifact_id: "WS-ADR-0009"
created: "2026-11-19"
---

# WS-ADR-0009: Numbered Classification Folders and Workspace Ownership

## 현재 맥락과 결정 동인

Classification folders under `docs/` had bare names (`descriptions/`,
`guides/`, `tasks/`, `01-common/`) beside numbered Stage folders, and
workspace-wide structure decisions sat with product architecture under
Stage 02. People and agents shared one vocabulary that lived under `.agents/`.

- A reader orders and finds folders the same way at every level.
- Workspace structure and product structure have different owners.
- Shared terms have one owner that people and agents both read.
- Issued identities, versions and history never change because of a move.

### Sources

No runtime state is claimed.

- [WS-AD-0002 Document lifecycle governance](../01.descriptions/0002-document-lifecycle-governance.md)
- [WS-ADR-0008 Operations documents in role and domain folders](0008-operations-role-and-domain-folders.md)
- [Document relations](../../03.process/0001-document-relations.md)
- A retired Spec task (move plan and rehearsal) and a retired Spec task (cutover)

### Decision Scope

Classification folders under `docs/`, the placement of workspace-scope
architecture documents and the shared vocabulary. Native provider paths,
`infra/`, document identities and allocators are outside it.

## 검토한 대안

- Keep bare classification names: rejected; folder order and level stay implicit.
- Number every classification folder `NN.name`, keep identities: selected.
- Number folders and reset identity allocators in the same change: rejected;
  a folder move is not a reason to renumber documents.
- Give workspace ADs and ADRs their own profiles and template: rejected; the
  Registry binds one template source to one role and one profile, so a second
  profile needs a copied form.

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep bare classification names | No moves | Order and level stay implicit | Rejected; folders are not found the same way at every level. |
| Number every classification folder, keep identities | One ordering rule, identities stable | Every consumer and link converts at once; history reads through a route map | Selected; issued identities never change because of a move. |
| Number folders and reset allocators together | One cutover | Every identity and reference changes for no reader benefit | Rejected; a move is not an identity change. |
| Separate workspace AD and ADR profiles | `layer` could name the workspace | A copied template form and a second owner of one form | Rejected; the existing profile owns both routes instead. |

- Negative: historical snapshots and immutable Task rows keep unnumbered
  routes, so readers translate them through one route map.
- Negative: a workspace AD or ADR carries `layer: architecture`, the layer of
  its document role, while its folder states its workspace scope.

## 선택된 결정과 이유

1. Classification folders are numbered `NN.name`: Stage 02 `01.descriptions`
   and `02.decisions`; a Spec Package's `01.tasks` and `02.contracts`; Stage
   05 `01.guides`, `02.policies`, `03.runbooks`, `04.incidents` with domain
   folders `01.common` to `15.labs`; Stage 90 `01.research`, `02.audits`,
   `03.data`; Stage 99 `01.contracts` and `02.templates` with numbered form
   folders. Document, request and incident identities and year partitions
   keep their names.
2. `docs/00.workspace/` holds six classes: `01.project`, `02.architecture`,
   `03.process`, `04.quality`, `05.environment` and `06.maintenance`, each
   created only when it has content.
3. Workspace-scope ADs and ADRs (WS-AD-0001, WS-AD-0002 and the ADRs that refine
   them) live under `docs/00.workspace/02.architecture/` with their issued
   identities; the existing AD and ADR profiles own both routes, and product
   and workspace share one identity namespace.
4. The common Repository Vocabulary, including agent and provider meanings,
   lives at [`.agents/knowledge/glossary.md`](../../../../.agents/knowledge/glossary.md);
   [the workspace glossary](../../01.project/0001-glossary.md) owns only narrower
   local workspace bindings and does not repeat a common term.
5. Approval boundaries are a quality owner at
   `docs/00.workspace/04.quality/0001-approval-boundaries.md`.
6. A current document and new writing use only the numbered route and do not
   depend on the pre-numbering route map in
   `scripts/lib/document_governance/numbered_folders.py`; that map only reads
   records written before the move and leaves with them.
7. A classification folder number is not a document identity, and no
   document is removed because it sits in a classification folder. The split of
   workspace Descriptions and decisions under `02.architecture` stays.
8. Every document in the numbered subfolders of `docs/00.workspace/`, these
   Descriptions and decisions included, is named `NNNN-kebab-case.md`. Renames
   and gapless renumbering happen only at P17, applied atomically with their
   references and the actual stage and profile consumers; until then current
   names stay valid and no number changes.

### Authority and Effect

Decided by the owner, @buenhyden, who accepted it in this chat on 2026-11-19
after PR #1124 merged; status `accepted`, effective from 2026-11-19. Executed
by retired Spec tasks.

#### Supersession

The P03-OWNERSHIP 1.1.0 requirement of 2026-11-20 replaced the original
placement of 선택된 결정과 이유 item 4, which split the vocabulary between the workspace
glossary and a separate agent glossary; that agent glossary is retired without
a redirect, and item 4 states the current placement.

WS-ADR-0008's role-and-domain layout carries forward; only its folder names
`<role>/<NN-domain>/` become `<NN.role>/<NN.domain>/`.

## 긍정적·부정적 영향 및 후속 조치

- Positive: every folder level sorts and reads the same way.
- Positive: workspace structure, shared vocabulary and approval boundaries
  each have one canonical owner; the current vocabulary placement follows the scoped amendment above.

### Follow-up

A retired Spec task moved the workspace sections of RUN-0021 to
[`docs/00.workspace/06.maintenance/0001-harness-maintenance.md`](../../06.maintenance/0001-harness-maintenance.md) and added
`05.environment/onboarding.md`; RUN-0021 stays the registered runtime
authority of those scripts until the maintenance guide is active. The harness
subject 0004 stays in Stage 05.

On 2026-12-13, at the owner's direction, item 4 was restated as the current
glossary ownership, item 6 stopped current writing from depending on the route
map, and item 8 recorded the `NNNN-kebab-case.md` naming rule and its P17
renumbering; no file was renamed before the P17 cutover.

#### Compliance

`check-document-links.py --mode all`, `check-document-corpus-lifecycle.py`,
`check-document-metadata.py`, `check-operations-catalog.py` and
`tests/lib/document_governance/test_numbered_folders.py`.

On 2026-12-22 noted: workspace Descriptions and decisions now have their own
`ws-architecture-description` and `ws-architecture-decision` profiles with
`document_scope.layer: workspace` (no `layer: architecture`) and `WS-AD-` and
`WS-ADR-` identity spaces, replacing the shared profile, `layer: architecture`
trade-off note and shared namespace of item 3. The P17 gapless renumbering of
item 8 completed on 2026-12-16. The maintenance guides
([WS-MNT-0001](../../06.maintenance/0001-harness-maintenance.md) through
[WS-MNT-0004](../../06.maintenance/0004-task-execution.md)) are active and own
the harness scripts; onboarding is
[`05.environment/0001-onboarding.md`](../../05.environment/0001-onboarding.md).
On 2026-12-30 noted: workspace control-plane and implemented Docker platform
Architecture Descriptions
([WS-AD-0003](../01.descriptions/0003-ci-cd-and-quality-gate-orchestration.md)
through
[WS-AD-0007](../01.descriptions/0007-implemented-docker-platform-architecture.md))
were added and approved under `docs/00.workspace/02.architecture/01.descriptions/`.
On 2026-12-31 noted: `docs/00.workspace/02.architecture/` also holds implemented
product structure and its decisions, in documents of their own, as the
[promotion rules](../../03.process/0003-documentation-protocol.md#promotion-of-a-temporary-architecture-document)
say; `docs/02.architecture/` keeps design that is not implemented yet.
Later on 2026-12-31 noted: a design that is not implemented yet lives in the
`design.md` of its Spec Package ([documentation protocol](../../03.process/0003-documentation-protocol.md#design-of-a-spec-package)),
and `docs/02.architecture/` takes no new document.

## Related Documents

Parent trace (formerly the `parent_ids` frontmatter): [WS-AD-0002 Document Lifecycle Governance Architecture](../01.descriptions/0002-document-lifecycle-governance.md).
