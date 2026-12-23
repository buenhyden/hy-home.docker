# Pull Request

<!-- Commit subjects follow Conventional Commits; the commit hook and CI check them. Formatting, lint and secret scanning are checked automatically, so do not list them here. -->

## Summary

[What changes and why. Link the Spec or Task that records it, or the issue: Resolves #]

[Name any breaking change with its migration path, and any remaining work if this is a draft.]

## Risk and Review

- **Risk class** ([how to choose](https://github.com/buenhyden/hy-home.docker/blob/main/docs/00.workspace/04.quality/0002-quality-standards.md#11-review-risk)): [low: author check / medium: one non-author review / high: independent review, plus the specialist its boundary needs]
- **Reviewer and result:** [who reviewed which commit, and the findings; or "author check" with what was compared and what was not checked]
- **Protected surface and approval:** [the [protected paths](https://github.com/buenhyden/hy-home.docker/blob/main/docs/00.workspace/04.quality/0001-approval-boundaries.md#protected-surfaces) changed and who approved it; or none]
- **Look closely at:** [the design, security or logic question a reviewer should answer]
- **Size:** [over 1,000 changed lines (`size/xl`): why this is one pull request]

## Validation

- **PASS, local:** [command or check, and what it showed]
- **PASS, hosted:** [head commit, workflow run and conclusion; or pending]
- **NOT_RUN / FAIL:** [check, reason and who runs it next; or none]

Select checks with the [change-type matrix](https://github.com/buenhyden/hy-home.docker/blob/main/docs/00.workspace/04.quality/0004-validation-routing.md#change-type-verification-matrix).
A local result does not prove a hosted one, and a skipped check is not a pass.

## Rollback

[How to undo this change, and any state a revert does not restore]

## Confirm

- [ ] No secret value, token, private key or certificate content is included; secret changes record only paths and IDs.
- [ ] Documents that describe the changed behavior are updated, or none do.

<!-- Release preparation only: give the bare SemVer version and the dated `## [version] - YYYY-MM-DD` entry. Merging publishes nothing; the separate release workflow does. -->
