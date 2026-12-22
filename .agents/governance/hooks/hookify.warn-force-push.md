---
title: "Prefer --force-with-lease over --force."
version: "2.0.3"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Prefer --force-with-lease over --force.
  layer: agent
updated: "2026-12-22"
action: "warn"
enabled: true
event: "bash"
name: "warn-force-push"
pattern: "\\bgit(?:\\s+-\\S+(?:\\s+[^-\\s]\\S*)?)*\\s+push\\b(?:\\\\[\\s\\S]|[^\\\\;&|\\n\\\"']|\\\"(?:\\\\[\\s\\S]|[^\\\"\\\\])*\\\"|'[^']*')*?\\s(?:--force(?:-with-lease|-if-includes)?\\b|-[A-Za-z]*f[A-Za-z]*(?=[\\s;&|)\\\"'`]|$)|[\\\"']?\\+\\S)"
---

# Prefer --force-with-lease over --force

## Purpose

### Objective

Apply the declared `warn` action for warn-force-push.

### Authority

Owning policy: [GitHub governance](../../../docs/00.workspace/03.process/0005-github-governance.md).

## Scope

### Applies To

The `warn-force-push` rule applies on the `bash` event and matches Bash commands that match its `pattern` ("Prefer --force-with-lease over --force."). The frontmatter owns the exact matcher.

### Exclusions

None.

## Rules

### Requirements

**Force push detected (project rule)**

`docs/00.workspace/03.process/0005-github-governance.md` — Repository Protection Contract:

> "no direct pushes, no force pushes, no bypass of required checks"

**When a force push may be justified:**

- Rewriting history after a rebase on your own feature branch.
- Using `--force-with-lease` to protect against overwriting remote changes.

**Never allowed:**

- Force pushing to `main`.
- Force pushing another agent's or developer's in-progress branch.
- Force pushing commits that have already been merged.

**Confirmation checklist:**

- [ ] This is your own branch, not `main`.
- [ ] The command uses `--force-with-lease`, not plain `--force`.
- [ ] No teammate or agent is working on the same branch.

```bash
# Prefer --force-with-lease over --force.

git push --force-with-lease origin feat/42-my-feature
```

### Enforcement

Native event delivery is a separate observation from the frontmatter match.

## Exceptions

### Exception Conditions

Own feature branch after rebase, with `--force-with-lease` (see Requirements).

### Approval and Review

None.

## Ownership

### Responsibilities

`@buenhyden`.

### Change and Adoption

`.agents/README.md`.
