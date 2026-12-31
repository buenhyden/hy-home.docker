---
title: '{{TITLE}}'
version: 0.1.0
type: sdlc/design
status: draft
owner: '{{OWNER}}'
document_scope:
  subject: '{{DOCUMENT_SUBJECT}}'
  layer: workspace
updated: '{{UPDATED}}'
layer: specs
artifact_id: '{{ARTIFACT_ID}}'
parent_ids:
- '{{PARENT_ID}}'
created: '{{CREATED}}'
---

# {{TITLE}}

<!-- Author prompt: Replace every {{UPPER_SNAKE_CASE}} value and remove this comment before publishing. -->
<!-- Author prompt: Write body prose in English; keep headings, paths, identifiers, and commands unchanged. -->
<!-- Author prompt: Write this file only when the Spec needs a design. Describe structure that is not built yet; link the Stage 00 or Stage 05 document that describes the structure that exists. -->
<!-- Author prompt: Draw only fenced `mermaid` blocks. Do not add an image file or a `DIAGRAM` marker. -->

## Context and Boundaries

<!-- Author prompt: Name the Requirement IDs and the Spec this design serves, the current structure it starts from, what is inside and outside the boundary, and the constraints it must keep. -->

{{CONTEXT_BOUNDARY_AND_CONSTRAINTS}}

## Structure

<!-- Author prompt: Name each part, what it owns, its interfaces with their owner, the direction of its dependencies, and the data it holds. -->

{{PARTS_INTERFACES_AND_DEPENDENCIES}}

## Runtime Behavior

<!-- Author prompt: Describe the normal flow, then failure, recovery, permissions and operation. -->

{{NORMAL_FLOW_FAILURE_AND_RECOVERY}}

## Quality Scenarios

<!-- Author prompt: Give each quality the design must hold as a condition, the expected response and how it is checked, and state the trade-offs. -->

{{QUALITY_SCENARIOS_AND_TRADE_OFFS}}

## Decisions and Adoption

<!-- Author prompt: Number decisions DEC-0001 upwards in this file, in a table or one H3 each. For each, give the choice and its reason, what was rejected, when to look again, and the current owner that keeps it after the work is built. State what this design does not adopt. -->

{{DECISIONS_WITH_REASONS_REJECTED_CHOICES_AND_OWNERS}}
