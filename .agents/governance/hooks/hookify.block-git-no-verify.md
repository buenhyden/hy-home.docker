---
title: "BLOCKED: git commit --no-verify"
version: "2.0.4"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: 'BLOCKED: git commit --no-verify'
  layer: agent
updated: "2026-12-22"
action: "block"
enabled: true
event: "bash"
name: "block-git-no-verify"
pattern: "\\bgit(?:\\s+-\\S+(?:\\s+[^-\\s]\\S*)?)*\\s+commit\\b(?:\\\\[\\s\\S]|[^\\\\;&|\\n\\\"']|\\\"(?:\\\\[\\s\\S]|[^\\\"\\\\])*\\\"|'[^']*')*?(?:\\s|\\\\\\n)(?:--no-verify\\b|-[aeiopqsvz]*n[A-Za-z]*(?=[\\s;&|)\\\"'`]|$))"
---

# Git Commit Check Bypass Rule

## Purpose

### Objective

**`git commit --no-verify` blocked (project rule)**

### Authority

Owning policies:

- [Git workflow](../../../docs/00.workspace/03.process/0004-git-workflow.md)
- [Quality standards execution boundary](../../../docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary)

## Scope

### Applies To

The `block-git-no-verify` rule applies on the `bash` event. `docs/00.workspace/03.process/0004-git-workflow.md` — Enforcement:

> "Changes that bypass checks or violate secret safety must not be merged."

The [execution boundary](../../../docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary) owns the
direct pre-commit prohibition and the sole approved all-files route. This hook
retains the separate block on bypassing configured commit checks.

### Exclusions

None.

## Rules

### Requirements

**Project pre-commit hooks perform:**

- lint and format checks
- plaintext secret detection
- file type and size checks

**Why this rule blocks:**

- Bypassing pre-commit skips quality and security gates.
- Accidental secret commits become more likely.
- CI may block the PR on lint failures.

**Correct approach:**

```bash
# BLOCKED: git commit --no-verify
git commit --no-verify -m "fix: Something"
git commit -n -m "fix: Something"

# If hooks fail, fix the root cause.
# Lint error: edit the affected file directly.
# Format error: apply the formatter, then stage the result.
git add -p
git commit -m "fix(scope): Actual fix"
```

### Enforcement

The declared Bash event and native pattern identify matching commands.

## Exceptions

### Exception Conditions

No exception is declared by this rule.

### Approval and Review

None.

## Ownership

### Responsibilities

`@buenhyden`.

### Change and Adoption

None.
