---
title: "Process Standards Design"
version: 0.1.0
type: sdlc/design
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: specs
artifact_id: "SPEC-0011-DESIGN-0001"
parent_ids:
- "SPEC-0011"
created: "2026-12-31"
---

# Process Standards Design

## Context and Boundaries

This design serves REQ-0015-FR-0006, REQ-0015-FR-0016 and the REQ-0017 rules that move
lasting meaning before its source goes. It changes one part of the
[document lifecycle](../../00.workspace/02.architecture/01.descriptions/0002-document-lifecycle-governance.md):
where a design lives before it is built. Until now that was a temporary Stage 02 next to
the Spec Package, with its own identifiers, lifecycle and approval.

Inside the boundary are the documents of a change, the Registry and the checkers that
read a package. Outside are the structure that exists, which stays in Stage 00, the
language and form of documents, every status value, and the shared reference contract,
which stays as it is.

## Structure

| Part | Owns |
| --- | --- |
| `spec.md` | What changes, how it is accepted, and the Design answer |
| `design.md`, only when needed | Structure that is not built yet, and why |
| `plan.md` | Which work unit builds which part, and where each part goes |
| `01.tasks/` | What happened, and where it differed from the design |
| Stage 00 descriptions and decisions | The structure that exists |

A Spec answers under `#### Design` below Goal with a link to `design.md` and the decision
numbers it uses, or with `None:` and the reason. A design is needed when the change
decides any of these: a component boundary or interface owner, a dependency direction
between components, a technology or external dependency at a boundary, a trade-off of
approved quality, or a new instruction surface, document kind or stage.

`design.md` holds Context and Boundaries, Structure, Runtime Behavior, Quality Scenarios,
and Decisions and Adoption. Its identifier is `SPEC-<number>-DESIGN-0001`, its parent is
the Spec, and its decisions are numbered `DEC-0001`. It draws only fenced `mermaid`
blocks. It uses the lifecycle the Registry gives the Plan; no status value changes.
@buenhyden approves it with the Spec and before the Plan, after a review by someone who
did not write it. Start, readiness for removal, retirement and the structural ownership
in document relations name it.

## Runtime Behavior

While work goes on, a change of a boundary, an interface or a `DEC` decision changes the
design first; the design and its Spec are approved again before that work continues. The
Task alone records a smaller difference. Once built, the design is not rewritten.

Before the package completes, the design's lasting content moves to current owners by
the existing
[promotion table](../../00.workspace/03.process/0003-documentation-protocol.md#promotion-of-a-temporary-architecture-document),
reworded for `design.md`, and a reviewer who did not write it compares both. The design
then leaves with the package. When only a part is built, the built part moves to its
owners and the rest moves to the design of a new package.

A package that uses another package's design names its identifier as text. A link is
refused: DOCUMENT-RELATIONS-R43 (REF-008) forbids a reference into another package. The
package that owns the design leaves with or after the last package that uses it. While
that design waits for a new approval, every open Spec that uses it waits too.

## Quality Scenarios

| Quality | Condition | Response | Check |
| --- | --- | --- | --- |
| A skipped design is visible | A current Spec has no Design answer, or its answer and its package disagree | The package reader refuses the package | `test_spec_packages` |
| No work without an approved design | A Task runs, or a package claims readiness, while its `design.md` is not approved | The reader refuses the Task and reports the package as not ready | `test_spec_packages` |
| One flow after each merge | `main` holds the first work unit and not the second | Every flow statement names `design.md`, and the empty Stage 02 says that it takes no new document | Review of the merged tree |

The trade-off: the checks read the form of an answer, not whether its reason is right,
and not the state of a design in another package. Review holds both.

## Decisions and Adoption

| Decision | Choice and reason | Rejected | Look again when | Adoption owner |
| --- | --- | --- | --- | --- |
| DEC-0001 | A design lives in the package that builds it, so one approval and one removal cover both | A temporary Stage 02; structure inside `spec.md` | A design has no building package | Documentation protocol, SDLC |
| DEC-0002 | Every Spec answers Design, so a skipped design is visible | A design for every Spec | The answers stop informing review | Spec template, SDLC |
| DEC-0003 | `design.md` is a package member with the Plan's lifecycle and no Registry counter | A new identity space and status set | A package needs two designs | Registry |

This design adopts no new status, identity space or removal rule.
