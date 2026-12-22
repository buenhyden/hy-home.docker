---
title: "BLOCKED: floating reference"
version: "2.1.1"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: 'BLOCKED: floating reference'
  layer: agent
updated: "2026-12-22"
action: "block"
conditions:
- "field": "file_path"
  operator: "regex_match"
  pattern: "\\.github/workflows/.*\\.ya?ml$"
- "field": "new_text"
  operator: "regex_match"
  pattern: "[\"']?\\buses[\"']?\\s*:\\s+[\"']?(?!\\./|docker://)[^\\s\"'@#]+@(?![0-9a-f]{40}(?:[\"'\\s#]|$))"
enabled: true
event: "file"
name: "block-unpinned-gha-action"
---

# BLOCKED: floating reference

## Purpose

### Objective

Apply the declared `block` action for block-unpinned-gha-action.

### Authority

Owning policy: [GitHub governance](../../../docs/00.workspace/03.process/0005-github-governance.md).

## Scope

### Applies To

The `block-unpinned-gha-action` rule applies on the `file` event and matches file edits whose path and text meet every structured `conditions` entry ("BLOCKED: floating reference"). The frontmatter owns the exact matcher.

### Exclusions

None.

## Rules

### Requirements

**Floating GitHub Actions reference blocked (project rule)**

`docs/00.workspace/03.process/0005-github-governance.md` — GitHub Actions Security Contract: the workflow names a remote action by anything other than a full 40-character commit SHA.

**Detected pattern:** `uses: owner/action@<ref>` where `<ref>` is a branch, a tag or a short SHA. A local action (`uses: ./...`) and a `docker://` reference are outside this early check; the supply-chain checks own the full action and image policy.

**Why this is risky:**

- External actions can change without review.
- Floating refs increase supply-chain attack exposure.
- Builds are not reproducible.

**Safe alternative:**

```yaml
# BLOCKED: floating reference

- uses: actions/checkout@main
- uses: actions/checkout@v4.2.2

# ALLOWED: full commit SHA, with the tag as a comment
- uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
```

The declared action applies when the pattern matches.

### Enforcement

Native event delivery is a separate observation from the frontmatter match.

## Exceptions

### Exception Conditions

No exception is declared by this rule.

### Approval and Review

None.

## Ownership

### Responsibilities

`@buenhyden`.

### Change and Adoption

`.agents/README.md`.
