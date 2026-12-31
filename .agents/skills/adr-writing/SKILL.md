---
name: "adr-writing"
description: "Use when an approved material architecture choice needs one ADR with alternatives, consequences, and traceable decision status. Do NOT use it to map requirements to a whole design (requirements-to-design-agent), to accept a decision, to decide a design that is not built yet (a DEC decision in the design.md of its Spec Package), or to record a routine or reversible choice."
metadata:
  title: "adr-writing"
  version: "1.5.0"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-31"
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

Do not use it to map requirements to a whole design
(requirements-to-design-agent), to accept a decision, or to record a routine or
reversible choice. A choice of a design that is not built yet is a `DEC-####`
decision in the `design.md` of its
[Spec Package](../../../docs/00.workspace/03.process/0003-documentation-protocol.md#design-of-a-spec-package),
not an ADR.

## Procedure

### Steps

1. Frame one decision, its status, scope, and traceable drivers without mixing implementation evidence into the record.
2. Compare credible alternatives against the named quality attributes and document consequences, risks, and reversibility.
3. Link the selected outcome to its governing Architecture Description or Requirement Package with a link under `Related Documents`, not with `parent_ids`, and, when it replaces an ADR, follow the [documentation protocol](../../../docs/00.workspace/03.process/0003-documentation-protocol.md#retirement-preconditions): summarize the old ADR under a `Supersession` heading in `Authority and Effect`, delete it in the change that accepts the new ADR and add its number to `reserved_history` in the Registry. Do not link down to a Spec, design, Plan or Task; those temporary documents cite the ADR.
4. Deliver in two pull requests. A new ADR must reach `main` as `proposed`; the metadata check refuses any other first status (`invalid-initial-status`) and ignores the branch's own commits. The same change raises `high_water` and `next_number` of the ADR's identity space in `docs/99.templates/registry.json`. After the owner decides, a second pull request sets `accepted` and makes the replacement edits of step 3.

#### Gates

- Architecture traceability resolves its upstream links and carries no link to a temporary Spec, design, Plan or Task.
- Decision status matches the Registry lifecycle, and the ADR carries no `supersedes` or `superseded_by` metadata.

#### Inputs

- Approved architecture context and decision drivers.
- Alternatives, quality attributes, constraints, and affected parent artifacts.

### Failure Handling

If the choice, authority, or alternatives are not decision-ready, return a decision-gap report instead of fabricating an accepted ADR.

## Outputs

### Artifacts

- One typed ADR with decision rationale and consequences, in `docs/00.workspace/02.architecture/02.decisions/`, for a workspace governance decision or an implemented decision that the documentation protocol promotes.

### Handoff

Owning role, policies and related documents:

- [Documentation writer](../../roles/doc-writer.md)
- [Documentation protocol](../../../docs/00.workspace/03.process/0003-documentation-protocol.md)
- [Agent governance index](../../README.md)

## Verification

### Checks

- `scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` reports no violation for the new ADR.
- `scripts/validation/check-document-links.py --mode alignment` resolves its upstream links. Stage a new file first; the check reads tracked files only.
- The ADR names at least two alternatives and states its consequences and reversibility.

### Limits

The checks prove form, links and lifecycle, not that the decision is right.
