
# Pull Request

> **Note**: Commit subjects in this PR MUST follow the **Conventional Commits** format (`feat:`, `fix:`, `docs:`, etc.) enforced by local `commit-msg` hooks and PR commit-range CI (`docs/00.workspace/03.process/0004-git-workflow.md`). Using Conventional Commits for the PR title is also recommended for readability, though Merge Commit mode preserves individual commit subjects and does not re-trigger CI on title edits.
> Human `feat/` and `fix/` source branches may include an issue ID segment, for example `feat/123-add-service`.

## Related Specification

- **Spec File:** [Link to the file in `docs/03.specs`]
- **Execution Task:** [Link to the Task that owns checks, results and acceptance]
- **Issue:** Resolves #

Issues own requests and priority; Specs own contracts; Tasks own execution.
Link those owners rather than copying Spec criteria or a Task work log here.
This repository uses no GitHub Project; read Task state from the Task itself.

## Change Type

- [ ] Feature
- [ ] Bug fix
- [ ] Refactor
- [ ] Documentation
- [ ] Operations / Runbook

## Readiness

- [ ] Ready for review
- [ ] Draft/WIP (explain remaining work below)

[If Draft/WIP, list the remaining work and blocking checks.]

## Description

[Describe the changes made in this pull request]

## Breaking Changes

- [ ] No breaking changes
- [ ] Breaking changes included (describe below)

[If breaking, describe migration path and impact]

## Validation Evidence

Link the Task evidence and summarize the checks relevant to this change.

```bash
# Example:
# Focused regression or explicit formatting command and result, when applicable
```

- Fix/Refactor evidence: [For bug fixes, list regression evidence. For refactors, state behavior-preserving checks.]
- Remote candidate: [PR head/base, workflow run, selected checks and conclusion]
- Unexecuted lanes: [Check, reason and next owner; source changes are not runtime proof]

## Harness Impact

- [ ] No harness surface changed
- [ ] `docker-compose.yml` or `infra/**` changed
- [ ] `secrets/**` path, registry, or secret mapping changed
- [ ] `.env.example` changed
- [ ] `scripts/**` validation, hardening, hook, or operation command changed
- [ ] `.github/workflows/**` changed
- [ ] Root shims or `.claude/**`, `.codex/**` changed
- [ ] `.agents/**` changed
- [ ] `docs/05.operations/**` changed
- [ ] `docs/99.templates/**` changed
- [ ] Main release preparation changes `CHANGELOG.md`

For release preparation, provide the proposed bare SemVer version and exact
dated `## [version] - YYYY-MM-DD` entry. Release tags and GitHub Releases are
created only by the separately authorized main release producer after merging;
this PR does not publish a release or move historical refs.

For affected surfaces, select checks from the
[shared change-type verification matrix](../docs/00.workspace/04.quality/0004-validation-routing.md#change-type-verification-matrix).
Record the selected command, execution environment, result, and reason for any
unexecuted check in Validation Evidence. This template adds no gate and does
not require both public profiles for every harness change.

Report hosted evidence separately: head commit, workflow run, job conclusion,
and any required review or branch-protection blocker. Local checks do not prove
hosted acceptance; a skipped or unexecuted check is not passing evidence.

Secret handling:

- [ ] No secret values, tokens, private keys, or certificate contents are included
- [ ] Secret-related changes record only path, ID, registry, and redacted evidence

Current contract evidence (when lifecycle, permission, parser or gate behavior
changes; otherwise record N/A and the reason in Validation Evidence):

- [ ] The implementation owner and independent reviewer differ
- [ ] Focused regression evidence covers the changed current invariant and failure boundary
- [ ] Registered candidate results and required acceptance are linked in the Task
- [ ] Source/provider configuration is not presented as live native-event execution

See [Approval Boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md) for protected surfaces.

## Review Focus & Risk Assessment

- **Risk Class** (per [Review Risk](../docs/00.workspace/04.quality/0002-quality-standards.md#11-review-risk)): [Low (author check) / Medium (primary non-author review) / High (independent + boundary specialist review)]
- **Required Reviewer(s) / Specialist(s):** [e.g. `code-reviewer`, `iac-reviewer`, `security-auditor`, `rules-engineer`, or `@buenhyden`]
- **Review Focus (4 dimensions):** [Highlight design/spec alignment, security/trust boundaries, logic/edge-case test adequacy, and operational impact]
- **Rollback Plan:** [Describe rollback or mitigation]

> **Automation Boundary:** Formatting, lint (`ruff`, `shellcheck`, `yamllint`, `markdownlint-cli2`, `actionlint`, `hadolint`), Conventional Commits range checks, secret scanning (`gitleaks` / GitGuardian), and contract suites are enforced by Git hooks and `candidate-quality`. Reviewers should inspect check outcomes rather than manually re-checking style.

## Validations

- [ ] Code and scope follow the governing Specification / approved plan and `.agents/governance/` boundaries.
- [ ] Focused local checks and exact outcomes are recorded above; aggregate candidate QA (`candidate-quality`) is passing or pending checks are explained.
- [ ] Review matches the declared Risk Class (independent/specialist review recorded when Medium/High; CODEOWNERS routing noted per current protection state).
- [ ] Commits are small, logical, reviewable, and Draft/WIP state is accurate.
- [ ] Documentation or runbooks (`docs/05.operations`, `docs/00.workspace`) were updated when behavior or contracts changed, or marked N/A with reason.
