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

A summary of what runs when; the
[Git action stages](docs/00.workspace/04.quality/0004-validation-routing.md#git-action-stages)
own the rules:

| Stage | What runs |
| --- | --- |
| Develop | You run the focused test for the changed file, `python3 -m unittest <module>` |
| Commit | Hooks check format, lint, secrets and the commit message |
| Push | A hook refuses `main`; no QA |
| Before the pull request | You run the changed-scope gate once on the final source |
| Pull request | `candidate-quality` (required) runs the hosted checks the changed paths select |
| `main` | Security observation; the candidate checks are not repeated |
| Release run | An approved manual run creates the SemVer tag and assets |

`python3 scripts/validation/run-ci-gate.py --profile changed --explain` lists
the local selection. A pull request leaves out the local-only checks and adds
hosted ones, such as style, commit messages, frontend and dependency audit.
Running the gate needs the hosted Python build and locked packages; otherwise it
stops with `ci-gate-local-toolchain`. Record that as `NOT_RUN`, and run directly
whichever of these the changed files need. The first is for changes to the
pre-commit wrapper, and no pull request runs it. The other two give early
feedback on the link and operations catalog checks, which every pull request
runs:

```bash
bash tests/validation/test_run_ci_precommit.sh
python3 scripts/validation/check-document-links.py --mode all
python3 scripts/validation/check-operations-catalog.py
```

The [onboarding guide](docs/00.workspace/05.environment/0001-onboarding.md)
describes the build.

Select the minimal validation commands matching your changed scope:

- [Validation Routing](docs/00.workspace/04.quality/0004-validation-routing.md)
- [Repository Surface Map](.github/repository-surface.md)
- [Security Policy](.github/SECURITY.md)
