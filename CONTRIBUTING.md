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
- **Size:** at `size/xl` (over 1,000 changed lines), split the pull request or
  state in it why it is one change. The label blocks nothing.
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

Each check runs at one stage. Do not repeat a later stage by hand:

| Stage | What runs | Where |
| --- | --- | --- |
| Develop | The focused test for the changed file, `python3 -m unittest <module>` | You |
| Commit | Format, lint, secret scan and commit message, on staged files | `pre-commit`, `commit-msg` hooks |
| Push | Refusal of a push to `main`; no QA | `pre-push` guard |
| Pull request | Every check the changed paths select | `candidate-quality` (required) |
| `main` | Security upload; the candidate checks are not repeated | `main-security` |
| Release | SemVer tag and assets, after approval | `publish-release` |

`python3 scripts/validation/run-ci-gate.py --profile changed --explain` shows
what a pull request will run. Running the gate itself needs the hosted Python
build; on another version it stops with `ci-gate-local-toolchain`. Record that
as `NOT_RUN` and let the pull request run it. The
[onboarding guide](docs/00.workspace/05.environment/0001-onboarding.md) describes
the build.

Select the minimal validation commands matching your changed scope:

- [Validation Routing](docs/00.workspace/04.quality/0004-validation-routing.md)
- [Repository Surface Map](.github/repository-surface.md)
- [Security Policy](.github/SECURITY.md)
