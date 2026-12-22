---
name: "workspace-audit-revalidation"
description: "Use when a dated audit needs criterion-level revalidation against current representative repository evidence and explicit uncertainty, when a durable document's single owner and inbound links need reconciling, or when a completed workspace needs checking against its final cutover conditions. Do NOT use it to rewrite the document core from scratch, to retire an unfinished external obligation by deleting its document, or to run the cutover itself."
metadata:
  title: "workspace-audit-revalidation"
  version: "1.4.1"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-22"
  function_id: "workspace-audit-revalidation"
  scope: "agentic"
  owner_agent: "eval-engineer"
---

# workspace-audit-revalidation

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

A canonical audit, criterion definitions, current repository baseline, and representative evidence boundary must be fixed before scoring.

### When Not to Use

Rewriting the shared document core from scratch, closing an unfinished
external obligation by deleting or moving its document, linking Git history
as a current authority, and executing renumbering, history reset or store
generation changes are outside this skill. Those changes go to the approved
Task of their owner; this skill audits, reconciles owners and reports
readiness.

## Procedure

### Steps

1. Reproduce each criterion against current tracked source and generated freshness, treating advisory graphs and provider claims as non-authoritative.
2. Apply the defined scorer and threshold to representative evidence, separating repository adoption from runtime acceptance or entitlement.
3. Record changed statuses, unchanged gaps, confidence, and exact validation evidence without backdating or promoting unobserved claims.
4. For document owner reconciliation, compare each file's purpose, owner and
   still-valid content with its current consumers; keep completed `KEEP`
   files as they are, and report the repair of a conflicting statement or a
   second owner, the move of current knowledge from a temporary development
   artifact into its durable owner, and the inbound link updates that belong
   to the same change. The owner role is read-only, so a `workspace-write`
   contributor named in the Task applies them, keeping the common document
   core, native syntax and version rules intact.
5. For final cutover readiness, confirm every cutover condition against
   current evidence: each external obligation the owner selected is complete
   with real evidence (a branch the owner marked `NOT_SELECTED` is reported as
   such, never as a mock `PASS`), writers are drained, and the candidate
   passed its acceptance. Report each unmet condition with its owner, missing
   input and resume condition; the readiness stays false while any remains.

#### Gates

- Evidence is representative, source-bounded, and reproducible.
- No criterion receives a pass from absent runtime or provider observation.

#### Inputs

- Canonical audit and current repository evidence.
- Criterion IDs, scorers, thresholds, source cutoff, and known forward dependencies.

### Failure Handling

Return `needs_revalidation` when evidence, entitlement, cutoff, or calibration is insufficient; never infer completion from policy text alone.

## Outputs

### Artifacts

- A calibrated revalidation with criterion-level evidence and explicit uncertainty.

### Handoff

Owning role, policies and related documents:

- [Evaluation engineer](../../roles/eval-engineer.md)
- [Provider Registry](../../governance/providers/registry.yaml)
- [Agentic scope](../../governance/agentic.md)

## Verification

### Checks

- Each criterion's status cites current tracked evidence and the scorer result.
- No criterion passes on absent runtime or provider observation.
- Changed statuses, unchanged gaps, and confidence are recorded without backdating.

### Limits

Policy text alone does not prove completion, and no criterion passes on
absent runtime or provider observation.
