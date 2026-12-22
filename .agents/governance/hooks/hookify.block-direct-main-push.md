---
title: "BLOCKED: direct push to main"
version: "2.0.1"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: 'BLOCKED: direct push to main'
  layer: agent
updated: "2026-12-22"
action: "block"
enabled: true
event: "bash"
name: "block-direct-main-push"
pattern: "\\bgit(\\s+-C\\s+\\S+)*\\s+push\\b[^;&|\\n]*?(\\s|:|\\+)(refs/heads/)?main(\\s|$|[;&|])"
---

# BLOCKED: direct push to main

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the rule payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose

##### Objective

Apply the declared `block` action for block-direct-main-push.

##### Authority

`docs/00.workspace/03.process/0005-github-governance.md` — Repository Protection Contract:

> "Agents must treat `main` as a protected branch: no direct pushes, no force pushes, no bypass of required checks."

> "\"No exceptions\" is mandatory agent behavior even when GitHub admin enforcement or repository rulesets do not fully enforce the same boundary."

#### Scope

##### Applies To

The declared `bash` event and `pattern` match an explicit `main` destination
(`main`, `HEAD:main`, `HEAD:refs/heads/main`, `+main`, `-u`, `--force`,
`git -C <dir>`, compound commands). The dispatcher judges what the text cannot
show: `HEAD` and `@`, implicit refspecs, `heads/main`, wildcard refspecs,
`--all`, `--branches`, `--mirror`, `-c` push settings, and the repository a
push runs in (`cd`, `pushd`, `git -C`, `--git-dir`, `GIT_DIR`). A push from a
repository it cannot read is denied.

##### Exclusions

None.

#### Rules

##### Requirements

```bash
# BLOCKED: direct push to main
git push origin main
git push origin HEAD:main

# ALLOWED: push a feature branch and open a PR
git push origin HEAD:refs/heads/feat/42-my-feature
# Create a GitHub PR, then review and merge through the governed flow.
```

**PR completion gate (`github-governance.md` — Completion Gate):**

1. All required status checks pass.
2. All required reviews are approved.
3. No unresolved `blocker` findings remain.
4. CODEOWNERS reviewers are notified when remote protection enforces owner review.
5. No secrets or unpinned actions were introduced.

The declared action applies when the pattern matches.

##### Enforcement

The native Git hook installed by `scripts/hooks/install-pre-push-guard.sh`
passes all raw refs to `scripts/hooks/pre-push-guard.sh`, including mixed-ref
pushes and deletions. It refuses every destination `refs/heads/main` before
any pre-commit ref selection. The installer preserves a recognized pre-commit
shim for recovery and refuses unknown hooks or a selected `core.hooksPath`;
it does not replace another host owner's chain. Hook bypass remains possible,
so only remote protection without bypass enforces the boundary. Installation,
synthetic pushes, provider delivery and editor sync are separate observations.

#### Exceptions

##### Exception Conditions

No exception is declared by this rule.

##### Approval and Review

None.

#### Ownership

##### Responsibilities

`@buenhyden`.

##### Change and Adoption

`.agents/README.md`.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
