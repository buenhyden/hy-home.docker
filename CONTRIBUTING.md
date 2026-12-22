
# Contributing to hy-home.docker

This file is a routing entrypoint for contributors and GitHub's PR/Issue UI.
Canonical rules live in the linked workspace governance documents; do not
duplicate or override policy here.

## Branching, Commits, and Pull Requests

- **Branch model:** GitHub Flow — branch from `main`, open a Pull Request, and
  integrate via **Merge Commit** after `candidate-quality` passes. Direct
  pushes to `main` are blocked locally and remotely.
- **Commit format:** Conventional Commits (subject ≤ 75 characters), enforced
  by `.git/hooks/commit-msg` and `leaf.commit-message-contract`.
- **Canonical Git & GitHub policies:**
  - [Git Workflow Governance](docs/00.workspace/03.process/0004-git-workflow.md)
  - [GitHub Repository Governance](docs/00.workspace/03.process/0005-github-governance.md)
  - [Main Branch Protection](.github/rulesets/main-protection.md)

## Code Review and Risk Triage

- **Automated vs. manual boundary:** Formatting, linting, secret scanning, and
  contract suites are enforced by Git hooks and `candidate-quality`. Human and
  independent specialist reviews focus on specification alignment, security and
  trust boundaries, logic/test adequacy, and operational/rollback impact.
- **Triage signals:** Pull requests automatically receive `area/*`,
  `size/xs..xl` (excluding lockfiles and `graphify-out/`), and advisory risk
  labels (`review/protected-surface`, `review/ci-qa-definition`).
- **Canonical review & ownership surfaces:**
  - [Quality Standards & Review Risk](docs/00.workspace/04.quality/0002-quality-standards.md)
  - [Approval Boundaries](docs/00.workspace/04.quality/0001-approval-boundaries.md)
  - [CODEOWNERS](.github/CODEOWNERS)
  - [Pull Request Template](.github/PULL_REQUEST_TEMPLATE.md)

## Local Setup and Verification

Install the read-only Git hooks and push guard before committing:

```bash
pre-commit install --hook-type pre-commit --hook-type commit-msg
bash scripts/hooks/install-pre-push-guard.sh
```

Select the minimal validation commands matching your changed scope:

- [Validation Routing](docs/00.workspace/04.quality/0004-validation-routing.md)
- [Repository Surface Map](.github/repository-surface.md)
- [Security Policy](.github/SECURITY.md)
