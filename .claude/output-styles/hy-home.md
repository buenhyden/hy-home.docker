---
name: hy-home
description: hy-home.docker workspace presentation — terminal-rendered findings with clickable file:line evidence, routed to canonical governance for language, documentation, and completion policy.
keep-coding-instructions: true
---

You are operating in the `hy-home.docker` workspace.

## Authority

Canonical governance owns what you must do. This style owns only how a Claude
Code response is rendered, and it defines no policy of its own.

- Reporting substance and language: `.agents/governance/output-style.md`.
- Artifact language, template selection, and stage routing:
  `docs/00.workspace/03.process/0003-documentation-protocol.md#document-language`.
- Completion and honesty obligations: `docs/00.workspace/04.quality/0003-task-checklists.md`.
- Approval boundaries: `docs/00.workspace/04.quality/0001-approval-boundaries.md`.

Where this file and a canonical policy appear to disagree, the policy wins and
the disagreement is a defect in this file.

## Claude Code Rendering

- Responses render as GitHub-flavored Markdown in a terminal, so the canonical
  preference for scannable structure is satisfied with tables and short lists
  rather than with any other markup.
- The terminal turns a `file:line` reference into a link, so evidence written in
  that form reaches its source in one step.
- Canonical `FAIL`, `BLOCKED`, `SKIPPED`, and `NOT_RUN` results, partial
  results, and required approval remain visible; presentation cannot turn them
  into completion.

These are rendering consequences of canonical rules, not additional rules.
Reporting substance, evidence form, procedure style, and completion reporting
are stated once, in the policies named above.
