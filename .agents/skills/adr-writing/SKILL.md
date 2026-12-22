---
name: "adr-writing"
description: "Use when an approved material architecture choice needs one ADR with alternatives, consequences, and traceable decision status. Do NOT use it to map requirements to a whole design (requirements-to-design-agent), to accept a decision, or to record a routine or reversible choice."
metadata:
  title: "adr-writing"
  version: "1.4.2"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-22"
  function_id: "adr-writing"
  scope: "architecture"
  owner_agent: "doc-writer"
---

# adr-writing

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

Use only when a material architecture choice has approved context, explicit drivers, and at least two viable alternatives, the chosen one included.

### When Not to Use

The skill description states: "Do NOT use it to map requirements to a whole design (requirements-to-design-agent), to accept a decision, or to record a routine or reversible choice."

## Procedure

### Steps

1. Frame one decision, its status, scope, and traceable drivers without mixing implementation evidence into the record.
2. Compare credible alternatives against the named quality attributes and document consequences, risks, and reversibility.
3. Link the selected outcome to its governing Requirement Package and, when it replaces an ADR, follow the [documentation protocol](../../../docs/00.workspace/03.process/0003-documentation-protocol.md#retirement-preconditions): summarize the old ADR under a `Supersession` heading in Decision `Authority and Effect`, delete it in the same change and reserve its number in the Registry. Do not link down to a Spec, Plan or Task; those temporary documents cite the ADR.

#### Gates

- Architecture traceability resolves its upstream links and carries no link to a temporary Spec, Plan or Task.
- Decision status matches the Registry lifecycle, and the ADR carries no `supersedes` or `superseded_by` metadata.

#### Inputs

- Approved architecture context and decision drivers.
- Alternatives, quality attributes, constraints, and affected parent artifacts.

### Failure Handling

If the choice, authority, or alternatives are not decision-ready, return a decision-gap report instead of fabricating an accepted ADR.

## Outputs

### Artifacts

- One typed ADR in `docs/02.architecture/02.decisions/` with decision rationale and consequences.

### Handoff

Owning role, policies and related documents:

- [Documentation writer](../../roles/doc-writer.md)
- [Documentation protocol](../../../docs/00.workspace/03.process/0003-documentation-protocol.md)
- [Agent governance index](../../README.md)

## Verification

### Checks

- `scripts/validation/check-document-metadata.py --mode check-changed` reports no violation for the new ADR.
- `scripts/validation/check-document-links.py --mode alignment` resolves its upstream links.
- The ADR names at least two alternatives and states its consequences and reversibility.

### Limits

This skill records no limit on what its checks prove.
