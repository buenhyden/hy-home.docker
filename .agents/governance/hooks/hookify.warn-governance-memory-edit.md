---
title: "WARNING: canonical governance root authority edit"
version: "2.1.2"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: 'WARNING: canonical governance root authority edit'
  layer: agent
updated: "2026-12-22"
action: "warn"
conditions:
- "field": "file_path"
  operator: "regex_match"
  pattern: "(^|/)(\\.agents/README\\.md|docs/00\\.workspace/03\\.process/0006-sdlc\\.md)$"
enabled: true
event: "file"
name: "warn-governance-memory-edit"
---

# WARNING: canonical governance root authority edit

## Purpose

Watched authorities: `.agents/README.md` (governance inventory) and `docs/00.workspace/03.process/0006-sdlc.md`.

## Scope

The `warn-governance-memory-edit` rule applies on the `file` event and matches file edits whose path meets its structured `conditions` entry ("WARNING: canonical governance root authority edit"). The frontmatter owns the exact matcher.

## Rules

**Canonical governance root authority edit detected**

Confirm that the change preserves the registered canonical governance inventory, routes
document shapes to Stage 99, records evidence in the co-located Task, and
regenerates provider projections when their inputs change.
