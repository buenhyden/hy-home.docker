---
title: "Required Link Check"
version: 0.1.0
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-23"
layer: specs
artifact_id: "SPEC-0004"
parent_ids:
- "REQ-0015"
created: "2026-12-23"
---

# Required Link Check

## Overview

### Goal

A pull request that breaks a document link must not reach `main`. Until now the
full link check ran only in the local lane, and the local gate refuses to run
on a host whose Python differs from the hosted one, so a change could be merged
with no gate having read its links. This Spec makes concrete:

- REQ-0015-FR-0008: a gate checks the current contract of the documents.
- REQ-0015-NFR-0012: one gate owns each predicate. The link direction check was
  a second gate over a part of the same command.

### Consumers

- @buenhyden, who accepts the criteria.
- Every author of a pull request, through the required `candidate-quality`
  check.
- The [workflow contract](../../../.github/workflow-contract.yml), its runner
  and the policies that describe the hosted checks.

## Scope

### In Scope

1. `leaf.docs-traceability` runs in the `candidate-documents` job of every pull
   request, in changed scope: the changed documents and every document that
   links to a changed path.
2. `leaf.docs-reference-direction` is removed, because `--mode all` contains
   its mode.
3. The policies that said links are checked only locally.

### Out of Scope

- The rules the link check applies, and external HTTP links.
- Branch protection. The required context stays `candidate-quality`.
- The job time limits, which must cover the limits of the leaves they run.

## Behavior Contract

### Inputs and Outputs

The gate reads the merge candidate against its authenticated base and runs
`check-document-links.py --mode all --changed --pending-exit-code 3`. Every
changed path selects it, whether or not the path is a document. It exits 0 when
every link resolves, 3 when only listed pending references remain, and 1
otherwise. Exactly one gate runs it in one job.

### Failure Behavior

An exit code of 1 fails `candidate-documents`, and with it the required
`candidate-quality`. Exit 3 is recorded as `PENDING_DISPOSITION`, never as
PASS, and is accepted. A base that cannot be read fails the gate. Recovery is
to correct the link; no bypass is added.

## Acceptance Criteria

### Criteria

- **AC-0001**: A pull request that adds a link to a missing target, deletes or
  moves a linked document or script, or renames a linked heading fails the
  required check.
- **AC-0002**: Every changed path selects the link gate exactly once, in the
  local and the pull request contexts, and no other gate runs a part of it.
- **AC-0003**: The policies, guides and gate contract name the same place for
  the link check.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | The command finds each kind of broken link | Staged breakage in a separate checkout | Local run, not hosted | The gate command changes | Exit code and finding |
| CHK-0002 | Selection, job and contexts of the gate | Gate contract and plan tests | Models the plan; runs no hosted job | The gate contract changes | Test result |
| CHK-0003 | The hosted job runs the gate and the aggregate depends on it | The pull request of this change | One observed run | Before acceptance | Workflow run |

CHK-0001 and CHK-0002 run before the pull request, and CHK-0003 on it.
