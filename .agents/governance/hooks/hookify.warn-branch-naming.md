---
title: "WARNING: branch naming rule violation"
version: "2.0.5"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: 'WARNING: branch naming rule violation'
  layer: agent
updated: "2026-12-23"
action: "warn"
enabled: true
event: "bash"
name: "warn-branch-naming"
pattern: "\\bgit(?:\\s+-\\S+(?:\\s+[^-\\s]\\S*)?)*\\s+(?:checkout|switch|worktree\\s+add)\\b(?:\\\\[\\s\\S]|[^\\\\;&|\\n\\\"']|\\\"(?:\\\\[\\s\\S]|[^\\\"\\\\])*\\\"|'[^']*')*?\\s(?:-[bBcC]{1}(?:\\s+|(?=[\"']?\\w))|(?:--create|--force-create)[\\s=]+)[\\\"']?(?![\\\"'$\\s]|(build|chore|ci|deps|docs|feat|fix|perf|refactor|release|revert|style|test|hotfix|renovate|codex)/)"
---

# WARNING: branch naming rule violation

## Purpose

Owning policy: [Git workflow](../../../docs/00.workspace/03.process/0004-git-workflow.md).

## Scope

The `warn-branch-naming` rule applies on the `bash` event and matches Bash commands that match its `pattern` ("WARNING: branch naming rule violation"). The frontmatter owns the exact matcher.

## Rules

**Branch naming rule violation detected (project rule)**

The branch name does not follow the Branching Strategy in
`docs/00.workspace/03.process/0004-git-workflow.md`.

**Allowed prefixes:**

| prefix | Purpose |
| ------ | ------- |
| `feat/[<issue-id>-]<description>` | new feature |
| `fix/[<issue-id>-]<description>` | bug fix |
| `hotfix/<description>` | urgent production fix |
| `<type>/<description>` | any other type admitted by `.cz.toml` |
| `renovate/**`, `codex/**` | automation-owned branches |

**Correct examples:**

```bash
git checkout -b feat/42-add-nginx-service
git checkout -b fix/17-fix-volume-mount
git checkout -b hotfix/patch-secret-leak
git checkout -b feat/add-nginx-service
git checkout -b deps/update-python-pins
git checkout -b release/publish-v1.0.0
```

Do not work directly on `main`. Start from a feature or fix branch.
