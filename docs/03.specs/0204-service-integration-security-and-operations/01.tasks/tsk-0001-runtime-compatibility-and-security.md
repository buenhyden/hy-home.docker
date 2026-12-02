---
title: "Runtime Compatibility and Security Task"
version: "1.1.0"
type: "sdlc/task"
status: "cancelled"
owner: "@buenhyden"
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0204-TSK-0001"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-10-03"
cancellation:
  reason: "Superseded on 2026-12-02: its remaining work was carried forward by later accepted owners"
  authorization_ref: "#owner-decision-2026-12-02"
  criteria_disposition:
  - criterion: 1
    withdrawal_ref: "#owner-decision-2026-12-02"
  - criterion: 2
    withdrawal_ref: "#owner-decision-2026-12-02"
  - criterion: 3
    withdrawal_ref: "#owner-decision-2026-12-02"
  - criterion: 4
    withdrawal_ref: "#owner-decision-2026-12-02"
  - criterion: 5
    withdrawal_ref: "#owner-decision-2026-12-02"
  - criterion: 6
    withdrawal_ref: "#owner-decision-2026-12-02"
  - criterion: 7
    withdrawal_ref: "#owner-decision-2026-12-02"
  - criterion: 8
    withdrawal_ref: "#owner-decision-2026-12-02"
---

# Runtime Compatibility and Security Task

## Scope

### Objective and Parent

#### Objective

After owner approval, correct the confirmed n8n compatibility and secret
consumer defects, check Crawl4AI's security pin, and separate OpenBao sealed
status from readiness. Verify Cassandra LAB's already changed official-image
contract without moving data or creating LAB credentials again.

- [Specification](../spec.md)
- [Plan](../plan.md)

### Inputs and Authority

Baseline `d2a5dfc79c33c412a6a9f06b9a8b49db9eb65bf7` on 2026-10-03;
SPEC-0201 W5, SPEC-0204 criteria 1-4/8 and Plan W1/W2/W5. The original approval-draft boundary below is historical for pre-PR359 planning. Later owner approval authorized the recorded source/document reconciliation only; it still does not authorize image pulls, HOME deployment, secret issuance, credential rotation, data restore or service operations.

## Execution Log

### Work Performed

#### Current Lifecycle Reconciliation

The present Stage 99 reconciliation derives `blocked` from the recorded
exact-image, egress, Agent-renewal, and operational-approval blockers. Earlier
transition anchors are not observed and are not backfilled.

#### Owner decision 2026-12-02

Source: user

In this chat the owner cancelled this Task as superseded: criteria 1 to 5 and 8 went to SPEC-0212 TSK-0003, TSK-0006, TSK-0052, TSK-0118 and TSK-0123, POL-0091, SPEC-0273 TSK-0002, POL-0085, RUN-0103 and the project registration check; the W6 and W7 hosted-QA routes were retired. Its share of criteria accepted elsewhere is withdrawn here; accepted criteria and all evidence stay as recorded.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0001 | in-progress | blocked | #current-lifecycle-reconciliation |
| SPEC-0204-TSK-0001 | blocked | cancelled | #owner-decision-2026-12-02 |

#### Authorized W7 Hosted PR QA Removal — 2026-10-06

The repository owner twice explicitly instructed removal of the hosted pull
request QA path and delivery of the locally accepted P01-P04 work to
`origin/main` without treating that hosted path as an acceptance prerequisite.
The prior PR366 required job did not report a test failure: it was `cancelled`
after exceeding its 30-minute hosted execution envelope. Repository owner
`buenhyden` merged PR366 at 2026-10-06T06:39:42Z as
`83e7e41ff958697e0ca2e43015b1355aed9f12db`; the agent did not push or merge
the later five-file 45-minute budget proposal. That superseded proposal and its
index remain preserved in the earlier worktree and are not applied here.

Plan W7 depends on the accepted W6 implementation and is assigned to this
Task. After the final fixture-order authorization, its sole writer owns exactly
these 22 paths:

```text
.github/workflows/ci-quality.yml
.github/workflow-contract.yml
scripts/lib/gate/github_workflow_contract.py
scripts/lib/gate/ci_gate_contract.py
tests/lib/gate/test_github_workflow_contract.py
tests/lib/document_governance/test_spec_packages.py
tests/validation/test_ci_gate_model.py
tests/validation/test_agent_governance_ci_routing.py
tests/validation/test_tech_stack_version_contract.py
scripts/manifest.yaml
docs/00.workspace/04.quality/quality-standards.md
docs/00.workspace/03.process/github-governance.md
.agents/knowledge/verification-surface-map.md
.github/rulesets/main-protection.md
.github/repository-surface.md
README.md
docs/05.operations/01.guides/0004-harness-agent-first-engineering.md
docs/05.operations/03.runbooks/0004-harness-agent-first-engineering.md
docs/05.operations/02.policies/0044-observability-optimization-hardening.md
docs/03.specs/0204-service-integration-security-and-operations/spec.md
docs/03.specs/0204-service-integration-security-and-operations/plan.md
docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0001-runtime-compatibility-and-security.md
```

The approved contract removes the `validation-changed` and `validation-full`
jobs with their pull-request and manual triggers. It preserves the public CLI,
local `changed` and `full` selectors, main security validation, channel-tag and
tag validation, npm policy, failure propagation, and the existing test modules
and gate-leaf coverage. Current guidance and checker expectations describe
local public validation plus the hosted main-security/channel path without a
hosted public-QA requirement. The desired remote required-check set is none;
the dated observed ruleset still requires the stale `validation-changed`
context and remains drift. No remote control-plane mutation is authorized in
W7.

Automatic approval review initially rejected the tracked
`.github/rulesets/main-protection.md` target edit as a persistent protection
weakening and rejected an indirect Spec/Plan formulation of the same remote
target. The writer stopped that edit and did not mutate the target or create a
workaround draft. The repository owner then gave fresh informed approval in
the scoped input request `call_zxm7E0UhP66DmpjylLVVbxJS`: remove
`validation-changed` from the tracked required-status target, document no
hosted PR required QA, retain the local public `changed` selector, preserve
past observations as stale drift, and leave actual GitHub settings unchanged.
That approval authorizes only this tracked ruleset-document reconciliation;
remote protection remains unmodified and unverified by W7.

Automatic approval review later rejected the proposed removal of the now-dead
hosted-public projection, bootstrap, Action, and provider consumers because its
four-file blast radius had not yet been explicitly approved. The writer
stopped without applying those source edits and produced only the review draft
`/tmp/hy-home-p04-proposed-hosted-qa-consumer-retirement.patch`. After an
independent review identified the exact setup-node baseline and routing-test
consumers, the owner gave fresh informed approval in scoped reply
`call_XXC1ucG63DvWN1tfy8Ba5yct` for the exact four-file patch with SHA-256
`57d8bbffaecaaa55f3e616b4418be374f5a8d2e893099b3820f23d52727b904c`
and the resulting 19-file W7 ledger. The writer verified that digest and exact
file list, obtained a successful `git apply --check`, then applied that patch
without changing the local public profile registry, DAG, selectors, leaves,
modules, or CLI.

The owner's exception is bounded to this one PR and the locally accepted
P01-P04 input. It does not create a global administrative bypass or claim that
unobserved hosted checks passed. Root owns the test-first RED/GREEN, static and
document checks, independent review, one local public gate, staging, commit,
push, and direct `origin/main` delivery. This first writer phase changes only
the regression expectation; production and policy files remained unchanged
until Root witnessed the intended RED. Criterion 8 and the Spec, Plan, and Task stay
pending and `blocked` because the existing runtime obligations remain open.

Root ran only
`GithubWorkflowContractTests.test_quality_workflow_has_no_pull_request_trigger_or_changed_job`
against test-first input `81855a247b7a`. It exited 1 with one expected
assertion failure because the old pull-request trigger was still present; no
import or unrelated error occurred, and inputs and entrypoint modes remained
unchanged. The receipt is
`/tmp/hy-home-p04-w7-red-81855a247b7a-20261006T070646Z.json` with its adjacent
log. After that witnessed RED, the writer applied the bounded W7 workflow,
typed-contract, checker, regression, current-governance, and operations-guide
changes. GREEN, static and document checks, independent review, the local
public gate, commit, push, direct delivery, and main readback were pending at
that historical cutoff. The earlier 15-test GREEN applies only to that first
contract; the final extended input still needs its own checks.

Root's metadata-only audit then confirmed that hosted `validation-full` also
exceeded the owner's 10-minute removal threshold in actual completed runs:
run 33915640218 / job 101162071095 took 17m55s and succeeded; run 33901763378 /
job 101117262381 took 18m02s and succeeded; run 33899635117 / job 101110407893
took 19m57s and succeeded; and run 36848287186 / job 110323617649 took 27m21s
and failed. No raw logs were read for this extension. The owner's latest
explicit instruction therefore extended W7 to remove `validation-full` and its
now-unused `workflow_dispatch` trigger as well. The later exact consumer-cleanup
approval expanded the coherent writer ledger from 17 to 19 paths.
The consolidated metadata-only receipt is
`/tmp/hy-home-p04-w7-hosted-job-cost-evidence.json`; it also preserves the
retired changed-job 1814-second observation and recent 22-second security and
12-second channel-tag PASS observations.
Local public `changed` and `full` selectors, every registered gate leaf,
main-push security, and the channel-tag job remain. The earlier 15-test focused
GREEN on input `ec304de0ca60` remains valid historical evidence for the first
W7 contract, but the extended absence contract superseded that input. Root ran
only the extended absence regression on input `24da633cec6f`; it exited 1 with
one expected assertion failure because the old manual trigger was still
present, with inputs and entrypoint modes unchanged. The receipt is
`/tmp/hy-home-p04-w7-extended-red-24da633cec6f-20261006T072557Z.json`
with its adjacent log. No final GREEN or broader acceptance is claimed yet.

Root's preliminary final checks on exact 19-file input `fb89793bb1fa` ran 18
focused regressions successfully, and registered Ruff check/format for five
Python files plus yamllint for both YAML files passed. Actionlint failed only
because the checkout step retained an unused `&checkout` anchor after both
hosted public jobs were removed. The owner authorized one narrow correction:
remove only that anchor without changing the checkout mapping, and replace the
runbook's ownerless hosted-pending statement with the current local-evidence
boundary. Affected focused, actionlint, document, and final public validation
remain pending on the corrected input.

Root froze corrected exact 19-file input `dc3808a0a531` and ran the authorized
final local public `changed` gate once. The first 24 of 35 selected invocations
passed. Invocation 25, `leaf.local-script-manifest`, failed with exactly three
`consumers-unproven` findings: the two requirements manifests and the public
runner still named the removed CI Quality workflow as a consumer. The final 10
invocations did not run after fail-fast. Inputs and entrypoint modes remained
unchanged. The receipt is
`/tmp/hy-home-p04-w7-final-public-changed-dc3808a0a531-20261006T075733Z.json`
with its adjacent log. The permitted public run is exhausted; W7 bounded
acceptance remains pending, with no commit, push, or integration claim.

The failed-input Task-only metadata, lifecycle, table, link, and style receipt
passed at `a2929bdac55f`; its receipt is
`/tmp/hy-home-p04-w7-failed-final-task-receipt-a2929bdac55f-20261006T084054Z.json`
with its adjacent log. The owner then gave fresh exact approval in scoped reply
`call_hZa0lqbBd68AX6p0UzKqXPYG` for the three manifest-consumer corrections and
one new public revalidation. The authorized review patch is
`/tmp/hy-home-p04-proposed-manifest-consumer-reconciliation.patch`, SHA-256
`1a3f14b2e8b5f8cc1076997c3a980d002881a23ecc2987dfb55d162312dc5dbc`.
It expands the W7 ledger to 20 paths, points both requirements manifests at
their existing `scripts/README.md` consumer, and removes only the stale CI
workflow consumer from the public runner while retaining
`.github/repository-surface.md`. The writer reverified the digest, sole path,
and successful `git apply --check`, then applied the exact patch. No schema,
checker, CLI, lifecycle, authority, disposition, test, or other manifest field
changed. Focused manifest validation, YAML/document checks, independent review,
and the one newly authorized public run remain pending.

The pre-public read-only policy review then found four present-tense authority
statements that still implied automatic hosted candidate QA: the GitHub
execution-boundary bullet, the common local/hosted sentence, the remote column
of the change-type matrix, and the Plan's generic red-CI risk row. Within the
same approved W7 document paths, the writer narrowed them to the current
contract: Task-bound local validation and review own candidate evidence;
main-push security/SARIF and separately registered, separately approved remote
work are observations; authenticated protection readback remains conditional;
and the one-time W7 delivery authorization does not replace the general
no-bypass default. No workflow, manifest, Python, test, schema, checker, CLI,
or acceptance state changed in this prose correction. Root's direct review
also replaced the final matrix row's ambiguous `verified-only` wording with
`NOT_RUN` and an explicit statement that approval does not prove execution.
Scoped document checks,
policy re-review, and the final public run remain pending.

The independent policy re-review approved frozen exact 20-file input
`806122eaddc9` with zero findings. Root then spent the one authorized public
retry on that unchanged input. The first 29 of 35 selected invocations passed;
that prefix included metadata 139 tests in 570.709 seconds, library 672 tests
in 648.920 seconds, supply-chain fixtures 239 tests in 79.182 seconds, all
selected Compose checks, Conftest, and manifest consumer validation.
Invocation 30, the GitHub workflow-contract regression, failed in exactly one test,
`test_mixed_yaml_on_spellings_are_rejected_as_ambiguous`, across its
`quoted-matching-first` and `unquoted-matching-first` subtests. Both failures
occurred before the parser assertion because the fixture's `matching_trigger`
still required the retired pull-request and manual trigger text. No checker or
parser failure was observed. Inputs remained unchanged; the receipt is
`/tmp/hy-home-p04-w7-authorized-public-retry-806122eaddc9-20261006T085817Z.json`
with its adjacent log. The final five invocations did not run after fail-fast.
The retry limit is exhausted, so W7 remains pending and
no commit, push, merge, cleanup, or further public run is claimed.

The owner then explicitly authorized the exact one-file fixture patch with
SHA-256
`34ba642a328cd743efd92a6da940fbef257be012a60348780f0f43ee43e174d4`,
focused/static checks, independent review, and exactly one new public gate.
The authorization permits the already bounded commit, push, exact
`origin/main` integration, and approved cleanup only if that gate passes; any
new failure stops delivery. The writer reverified the patch digest, sole path,
current applicability, and successful `git apply --check`, then applied only
the four obsolete pull-request/manual trigger string literals in
`test_github_workflow_contract.py`. The current `on`/push/main fragment, both
ambiguity cases, exception code, sentinel assertions, checker, parser,
workflow, schema, manifest, CLI, and all other payloads remain unchanged.
Focused/static checks, review, and the newly authorized public gate are
pending; no delivery or W7 acceptance is claimed yet.

Root ran the repaired ambiguity regression on input `89f32b45b332`; it passed,
as did registered Ruff check. Ruff format check failed because the exact
four-literal deletion leaves `matching_trigger` in a parenthesized form that
the registered formatter would collapse. The Task-only minimum check passed.
Before any new public run started, independent review also found one Important
stale planner claim in
`tests/validation/test_tech_stack_version_contract.py`: its method name,
docstring, and comment describe every pull request as actually executing the
plan, while its unchanged assertion constructs only an explicit
`ExecutionContext.PULL_REQUEST` plan. Under the owner's stop-on-new-failure
boundary, Root did not start the public gate and no further repository source
edit is authorized. A review-only two-file proposal may normalize only the
formatter-owned `matching_trigger` form and reword only that planner test's
name/docstring/comment while retaining its API calls and assertion. W7 remains
pending; no delivery or cleanup is claimed.

The owner gave fresh scoped approval in reply
`call_R8Fadrawp2KbYztGyEyP4Fo8` for the exact two-file patch with SHA-256
`86e1b3ba71f45bbfcc0609d9bd58301e8ca6cf9d6b201c7591559ea63667a380`,
expansion of the W7 ledger from 20 to 21 paths, focused/static checks,
independent review, and the still-unused one public gate. A PASS permits the
already approved commit, push, exact `origin/main` integration, and cleanup;
any additional failure stops delivery. The writer reverified the patch digest,
two exact paths, successful `git apply --check`, and isolated Ruff 0.15.12
format proof, then applied the exact patch. Only `matching_trigger` formatting
and the planner test's name/docstring/comment changed; its plan construction,
API calls, assertion, and every other payload remain unchanged. Checks, review,
public validation, and delivery remain pending; no W7 acceptance is claimed.

Root's final21 focused checks on frozen input `3c8cfd803673` passed, including
the repaired ambiguity regression, unchanged tech-stack planner assertion,
registered Ruff check/format, and the Task minimum check. The pre-public
independent policy review approved that exact input with zero findings. Root
then ran the one authorized public gate. The first 12 of 35 selected
invocations passed. Invocation 13, the document-governance library suite, ran
672 tests in 649.668 seconds and failed in one existing security fixture,
`tests/lib/document_governance/test_spec_packages.py` at line 2657, because its
final-file branch expected `SpecPackageError` but no exception was raised. The
remaining 22 invocations did not run after fail-fast. Input bytes and entrypoint
modes remained unchanged. The receipt is
`/tmp/hy-home-p04-w7-final21-authorized-public-3c8cfd803673-20261006T095652Z.json`
with its adjacent log. Independent read-only code review diagnosed a fixture
ordering defect: mocked `stat` captures regular-file metadata before the
second-call symlink mutation and then returns that stale value, so the final
named-path check can observe the pre-mutation result. The reviewer proposed
moving only that observational stat after the mutation; the review-only patch
is `/tmp/hy-home-p04-proposed-finalfile-stat-fixture-order.patch`, SHA-256
`495c4fde7fed0aa122fd6d37d72d59b44f01e007380c0321a9c1db0eb0072757`.
It is not applied, the 22nd source path needs fresh approval, and the cause of
prior passing observations is not established. No production defect, accepted
security fix, or runtime result is evidenced. The stop boundary is active: W7
remains pending, SPEC-0204 remains blocked, and no acceptance, commit, push,
merge, cleanup, or further public run is claimed.

The owner gave fresh scoped approval in reply
`call_2CVGkq3cmFlcrRLLjol2gKxa` for exact patch
`495c4fde7fed0aa122fd6d37d72d59b44f01e007380c0321a9c1db0eb0072757`,
expansion from 21 to 22 source paths, one focused regression, registered Ruff
check/format, Task minimum check, independent review, and one new public gate.
A PASS alone permits the already approved commit, push, exact `origin/main`
head integration with the one-time administrative route if needed, and
cleanup; any additional failure stops delivery. The writer reverified the
patch digest, sole path, successful `git apply --check`, and isolated formatter
proof, then applied exactly the observation-order move in
`test_spec_packages.py`. Production code, security assertions, fixture cases,
checker, schema, CLI, and all other payloads remain unchanged. Prior PASS root
cause remains unknown and this change does not claim a production security fix
or runtime result.

Root checked the frozen 22-file input `7634eded9a5e`, whose Task blob was
`60f1dde18787a9323e20adda4dd890db878e64e6feab5a4a0a665523b48b440a`.
The single focused regression passed in 0.607 seconds; registered Ruff check
and format check, the Task minimum check, and canonical changed-profile
explanation all passed with unchanged inputs and `0755` entrypoint modes. The
receipts are
`/tmp/hy-home-p04-w7-final22-focused-green-7634eded9a5e-20261006T103351Z.json`,
`/tmp/hy-home-p04-w7-final22-ruff-check-7634eded9a5e-20261006T103351Z.json`,
`/tmp/hy-home-p04-w7-final22-ruff-format-7634eded9a5e-20261006T103346Z.json`,
`/tmp/hy-home-p04-w7-final22-resume-task-min-7634eded9a5e-20261006T103347Z.json`,
and `/tmp/hy-home-p04-w7-final22-explain-7634eded9a5e-20261006T103521Z.json`.
Independent pre-public code review approved the exact source and test change
with zero findings. A policy review correctly found that this Task still
described those observed checks as pending; this receipt-only correction
resolved that record defect, and independent receipt-only policy confirmation
approved exact 22-file input `78f1eea0323f` with zero findings. These earlier
results apply to their named Task blobs, not to this later receipt text.

Root then ran the one authorized final public changed-profile gate on frozen
input `78f1eea0323f363dde8a4c5a93f1f60dc96d5d8008084962aa118298705158fb`.
All 35 unique selected invocations passed with exit 0, unchanged inputs, and
unchanged `0755` entrypoint modes. The completed coverage included 139 metadata
tests, 672 document-governance library tests, 239 supply-chain fixture-policy
tests, 39 workflow-contract tests, the selected structural Compose checks, and
the isolated Conftest checks. Registered optional runtime skips remain skips;
this local gate does not create HOME, hosted, deployment, or recovery evidence.
The historical 2,870-link population remains `UNVERIFIED`, not newly validated.
The receipt is
`/tmp/hy-home-p04-w7-final22-authorized-public-78f1eea0323f-20261006T104209Z.json`
with its adjacent log. Exact-source and policy reviews found zero findings, so
the bounded W7 implementation is `PASS` and accepted. Criterion 8 and the
Spec, Plan, and Task remain pending and `blocked` because the separate runtime
obligations remain open. Commit, push, direct `origin/main` integration,
readback, and cleanup remain `NOT_RUN`; their already approved route is the
next action and no future delivery receipt is inferred here. A minimum check
and final receipt-only review of this last Task delta remain outside this
recording cutoff and must not cause another self-result rewrite.

#### Completed migration QA retirement — 2026-10-06

The repository owner approved P04 and reuse of this blocked Task for criterion
8 / Plan W6. The implementation baseline is clean
`main@92e2a702fa52f86e49964235af99602fffb7d94c`; the isolated writer is
`.worktrees/p04-one-time-migration-qa-retirement` on
`codex/p04-one-time-migration-qa-retirement`. Numeric execution and native
allocation budgets were not provided and remain `UNKNOWN`.

The sole QA writer initially owned eight tracked paths for this slice; the
authorized completion repairs extend that ledger to these ten paths:

```text
.github/workflow-contract.yml
scripts/lib/gate/ci_gate_contract.py
tests/validation/test_ci_gate_model.py
tests/lib/gate/test_github_workflow_contract.py
tests/validation/test_workspace_governance_migration.py (delete)
tests/lib/document_governance/metadata/test_reference.py
tests/validation/test_postgres_logical_upgrade_rehearsal.py
docs/03.specs/0204-service-integration-security-and-operations/spec.md
docs/03.specs/0204-service-integration-security-and-operations/plan.md
docs/03.specs/0204-service-integration-security-and-operations/01.tasks/tsk-0001-runtime-compatibility-and-security.md
```

Root ran the test-first selector
`tests.validation.test_ci_gate_model.PublicSuiteModelTests.test_lifecycle_aggregate_routes_only_current_owners`
against the unchanged contract. It exited 1 with one expected assertion
failure: `local.document-corpus-lifecycle` still had the fourth child
`leaf.document-lifecycle-regressions`. There was no import or schema error;
the frozen input stayed unchanged. The receipt is
`/tmp/hy-home-p04-red-current-owner-topology-6040297d93f8-20261006T005359Z.log`
with its adjacent JSON receipt. At that RED observation, GREEN, public gate,
preservation comparison, independent review, and local commit were pending.

The initial Plan row incorrectly depended on runtime-blocked W5. The approved
maintenance is independent safe work, so W6 now depends on the current approved
source baseline and frozen writer ledger rather than W5 completion. This is the
single permitted narrow P04 correction; it changes no gate, test, archive, npm,
or runtime behavior.

Root then ran five focused current-owner and reachability regressions on frozen
input `0a8c4239bc0b`; all five passed in 0.128 seconds with exit 0. The receipt
is `/tmp/hy-home-p04-green-current-owner-routing-0a8c4239bc0b-20261006T005707Z.log`
with its adjacent JSON receipt. Registered Ruff check passed exit 0 for the
three changed Python files, and Ruff format check reported all three already
formatted with exit 0. Their receipts are
`/tmp/hy-home-p04-ruff-check-0a8c4239bc0b-20261006T005823Z.log` and
`/tmp/hy-home-p04-ruff-format-check-0a8c4239bc0b-20261006T005828Z.log`.
At this focused-check stage, public gate, preservation comparison, independent
review, and local commit remained pending; the package status stayed `blocked`.

Root's scoped check of the three changed package documents passed on input
`f12428a7a111`: metadata, body, table shape, parent projection, six unchanged
lifecycle-baseline comparisons, links with zero failures, and style with zero
findings all passed. The receipt is
`/tmp/hy-home-p04-scoped-docs-status-comparison-f12428a7a111-20261006T010309Z.json`.
At that point, this document check did not satisfy the still-pending public gate
or review.

Root froze the eight-file input as `a0afd2f8ec58`. Preservation comparison
passed for 508 protected files and four existing worktrees; the bounded npm
acceptance metadata and helper were unchanged. The receipt is
`/tmp/hy-home-p04-preservation-result.json`. The changed-profile explanation
selected six suites and 35 unique invocations through 13 wrapper entrypoints;
the receipt is `/tmp/hy-home-p04-selected-plan.json`.

The required public changed gate then exited 1 on that unchanged input. Its
document-governance library aggregate ran 670 tests in 650.140 seconds with one
failure:
`tests.lib.document_governance.test_identity_history.IdentityHistoryTests.test_registry_high_water_is_not_below_repository_history`.
The Registry records `identity_spaces.spec.high_water` as 209 while repository
history observes 210. The Registry is outside the approved P04 writer scope,
and the preserved P03 SPEC-0210 commit is the source of that newer identity.
No Registry correction, retry, integration, or gate bypass is authorized here.
Later fail-fast leaves, including Compose and isolated Conftest, are `NOT_RUN`
and are not promoted to PASS. The gate receipt is
`/tmp/hy-home-p04-public-changed-gate-a0afd2f8ec58-20261006T010454Z.log`
with its adjacent JSON receipt. W6 is blocked and not accepted; the whole
criterion 8 and package remain pending and `blocked`.

Final independent read-only review of the diff identified by digest prefix
`47bca1cdc` against frozen input `a0afd2f8ec58` approved content quality with no Critical, Important, or
Minor findings. Completion remains blocked solely by the mandatory public gate
failure; this is not W6 acceptance. The final Task failure receipt then passed
its minimum metadata, lifecycle, table, link, and style check at
`f67f2523f5f3`; its receipt is
`/tmp/hy-home-p04-blocked-task-receipt-f67f2523f5f3-20261006T013107Z.json`.
The gate stopped before 22 selected later leaves, which remain `NOT_RUN`.

The next owner is the preserved `SPEC-0210-TSK-0001` integration lane, which
must first place its approved SPEC-0210 identity baseline on the selected main
input. No such integration is performed here. After that prerequisite is
actually fixed, this Task's W6 may retry only with new authorization and a new
frozen input. No commit, push, merge, runtime action, or archive disposition is
claimed by this blocked receipt.

The removal is limited to the SPEC-0153 execution-specific leaf and module.
Current contract, hook, corpus, archive-integrity, and retired-authority checks
remain registered. Existing Stage 98 units have no assessment row, so their
current disposition remains `unreviewed/retained`; no payload, catalog row,
recovery object, source reference, or frozen body is moved or rewritten.

The approved plan records GHSA-vfj7-8cjw-p6xm with no patched version and the
approved development-only lock chain. Its typed exception and helper remain
unchanged and expire at `2026-10-10T15:00:00Z` (2026-10-11 00:00 KST). No
advisory query or npm audit is rerun in W6, no acceptance is extended, and the
separate expiry/remediation work remains owned by this Task. Runtime blockers,
HOME operations, deployment, secrets, image/volume deletion, and archive
disposition remain outside this maintenance slice.

#### Authorized P01–P04 Completion Resumption — 2026-10-06

The repository owner authorized resolving the remaining P01–P04 integration
blockers, completing those bounded changes, and delivering them through the
normal protected-main path. This instruction supersedes the earlier P04 stop
and retry boundary only for the identity-baseline prerequisite, fresh
validation and review, local commit, push, PR, and protected merge needed to
complete Plan W6. It does not complete or reopen SPEC-0204 runtime work and
does not authorize HOME operations, deployment, secret access, image or volume
deletion, archive disposition, validator weakening, or automatic extension of
the npm risk acceptance. The Spec, Plan, and this Task remain `blocked`, and
criterion 8 overall remains pending because W1 and the package runtime
obligations remain open.

The first P03 protected delivery attempt carried the approved SPEC-0210 change
but its hosted changed-boundary metadata check failed because two current Tasks
used an unregistered `## Evidence Notes` H2. The earlier local `check-active`
observation did not exercise that changed-boundary comparison. The authorized
minimum correction changed only those two headings to `### Evidence Notes`,
preserving their historical auxiliary tables under Work Log and retaining one
later `## Evidence` owner with one continuous eight-column Evidence table.
Completed SPEC-0210 bodies, Registry values, implementation, and tests were
otherwise untouched. The original implementation commit is `4768f1605`; the
heading correction and PR head are
`1808f95718a74c6d5811b57389c1260605ce534f`. Canonical explicit-base changed
metadata selected two documents with zero violations; strict Evidence, links,
and style passed, and independent read-only review approved the correction.
The original hosted failure and cancelled intermediate run remain historical.

PR365's required `validation-changed` run 37403570464, job 112076053221,
passed in 18 minutes 39 seconds. Protected merge
`2615b1b5d7329300f97aa0a5070a3588ec90ab69` completed at
2026-10-06T02:39:54Z, and clean root `main` fast-forwarded to that same SHA.
The selected tree now records SPEC identity high-water 210 and next number 211,
so the prior P04 gate's identity-baseline blocker is resolved by protected P03
integration rather than a P04 Registry edit.

Root created `.worktrees/p04-migration-qa-completion` on
`codex/p04-migration-qa-completion` from that observed main with `umask 022`;
both OIDC entrypoints are regular mode-0755 files and are not group/world
writable. The original blocked P04 snapshot remains preserved in
`/tmp/hy-home-p04-final-blocked.json`, with diff SHA-256
`9b977764f49928061699a2832e4b5f647ce733b3a242704a2704b5988a896374`.
Root applied its exact eight-path patch by three-way merge without conflict.
The resulting Task keeps P03's `### Evidence Notes`, the unique later
`## Evidence`, and every original P04 PASS, FAIL, and NOT_RUN receipt.

This resumption receipt does not accept W6. At resumption, fresh focused checks,
scoped document checks, preservation proof, the public changed gate, independent
review, commit, required hosted checks, protected merge, and main readback were
pending on their new actual inputs. Numeric execution and native allocation
budgets remain `UNKNOWN`.

Root then ran the five focused current-owner and reachability regressions on
completion input `4bd071f86362`; all five passed in 0.130 seconds with exit 0,
and the input remained unchanged. The receipts are
`/tmp/hy-home-p04-completion-green-current-owner-routing-4bd071f86362-20261006T024144Z.log`
and its adjacent JSON. The seven non-Task payloads exactly match the preserved
P04 snapshot. The three changed Python files, available Ruff configuration,
and pinned Ruff 0.15.12 binary also match the earlier lint/format input, so the
existing Ruff PASS results apply without repeating the same leaf. The identity
proof is `/tmp/hy-home-p04-completion-patch-and-ruff-identity.json`. Scoped
documents, preservation, public gate, review, and delivery remain pending, and
W6 remains unaccepted.

Root froze the nine-path input as `aa54dda9b14b`; canonical explanation selected
35 unique local invocations, recorded in
`/tmp/hy-home-p04-completion-retry-selected-plan.json`. The one permitted fresh
public changed-gate retry then exited 1 without changing that input. Its first
14 invocations passed, including 139 metadata tests in 569.273 seconds, 672
document-governance library tests in 658.345 seconds, and the operations
catalog. Invocation 15, `leaf.supply-chain-fixture-policy`, ran 239 tests in
78.119 seconds and had one failure:
`tests.validation.test_postgres_logical_upgrade_rehearsal.PostgresLogicalUpgradeRehearsalTests.test_timeout_still_cleans`.
The assertion expected reason `timeout`, but the fixture reported status
`failed`, failure class `readiness`, and reason `source-state-query-failed`;
cleanup status was `passed`. The remaining 20 selected invocations, including
supply-chain policy, Compose/config, isolated Conftest, workflow, and gate
regressions, are `NOT_RUN` for this fail-fast input. The receipt is
`/tmp/hy-home-p04-completion-retry-public-changed-gate-aa54dda9b14b-20261006T031128Z.log`
with its adjacent JSON receipt.

At that observation, the failed leaf was outside the nine P04-owned paths and
the authorized public retry was consumed. No further correction, retry,
acceptance, or commit was then authorized. W6 remained unaccepted, criterion 8
pending, and the Spec, Plan, and Task `blocked`. The blocked Task receipt passed
its minimum check at `142ce3e8e6fa`; the preserved receipt is
`/tmp/hy-home-p04-completion-final-blocked-task-receipt-142ce3e8e6fa-20261006T034354Z.json`.

The repository owner then explicitly approved one fixture-line correction,
one revalidation, and protected integration if it passes. This authorization
adds only
`tests/validation/test_postgres_logical_upgrade_rehearsal.py` as the tenth
writer path. The reviewed patch SHA-256 is
`a44967ca919c592ea2f320b421af01dbed2563c8cb0a7c674cfc3fecd0b0fda2`,
and its verified source SHA-256 was
`cfdb175aa1c90c01ddbe0670b60aaa49ed4825be9e4ff3ac1a1c65e63acc8026`.
It adds only `service_has_terminal_state() { return 1; }` to the timeout fixture,
so the source-side readiness probe cannot preempt the intended timeout branch.
Production rehearsal code, timeouts, assertions, gate semantics, npm policy,
Registry, and completed SPEC-0210 remain unchanged.

The original identity gate failure, the mixed-snapshot metadata gate failure,
and the PostgreSQL fixture gate failure remain historical. The single focused
test, Ruff, scoped document checks, and the newly authorized one public
revalidation are pending on the ten-path input. This authorization does not by
itself accept W6; criterion 8 and all three package scalars remain pending or
`blocked`.

Root ran the exact timeout selector on corrected input `1dbf42ddd2c1`; its one
test passed in 2.918 seconds with exit 0, and the input remained unchanged. The
receipt is
`/tmp/hy-home-p04-completion-timeout-focused-green-1dbf42ddd2c1-20261006T040451Z.json`.
Registered Ruff check and format check passed unchanged for the tenth Python
path; their receipts are
`/tmp/hy-home-p04-completion-timeout-ruff-check-1dbf42ddd2c1-20261006T040453Z.json`
and
`/tmp/hy-home-p04-completion-timeout-ruff-format-1dbf42ddd2c1-20261006T040445Z.json`.
The three changed package documents passed scoped metadata and body checks, six
lifecycle/projection comparisons, links with zero failures, and style with zero
findings. Its receipt is
`/tmp/hy-home-p04-completion-timeout-scoped-docs-1dbf42ddd2c1-20261006T040454Z.json`.
Preservation comparison passed for 511 protected files and five older worktrees
with zero mismatches; production PostgreSQL code, npm policy and helper, and
Registry remain unchanged. Its receipt is
`/tmp/hy-home-p04-completion-timeout-preservation.json`. At that point, the
newly authorized public revalidation, final review, and W6 acceptance remained
pending.

Root froze final input
`8862a1fe1a9ad2123b130dbe33fe5f1309a54094e2e454272f2bbf97c16da9fb`,
diff SHA-256
`1af06c52ba9400624d81c458ce08fd6e5f36f1bb091da9a7ea11f50c02d19c98`,
and index `3e5f2a9821d899e1df671bd5b001755b5b684c27`. The one authorized public
changed-gate revalidation exited 0 with files and both mode-0755 OIDC
entrypoints unchanged. All 35 local invocations passed. This included 139
metadata tests in 570.641 seconds, 672 document-governance library tests in
666.293 seconds, 239 supply-chain fixture tests in 78.352 seconds, 68 Compose
selections covering 322 services, the config-only PostgreSQL check with
cleanup, isolated Conftest groups of 16, 270, and 69 tests, and the later
176-test aggregate. The receipt is
`/tmp/hy-home-p04-completion-timeout-repair-public-changed-gate-8862a1fe1a9a-20261006T040638Z.log`
with its adjacent JSON receipt.

The isolated Compose, config-only, and Conftest results are local QA evidence,
not HOME runtime, recovery, or deployment acceptance. Hosted P04 PR checks and
protected merge remain `NOT_RUN`. Independent read-only review directly
compared the exact diff and receipt and found no Critical, Important, or Minor
findings; it approved final implementation quality for the W6 slice. The W6
implementation slice is therefore accepted, while criterion 8 overall remains
pending, all package scalars remain `blocked`, and protected integration still
requires its actual commit, hosted checks, merge, and main readback. No own
commit SHA is recorded here.

The first resumed public changed gate ran on unchanged input `fa816d68fc14`
and exited 1. Its metadata aggregate ran 139 tests and produced one error in
`tests.lib.document_governance.metadata.test_reference.RepositoryContractIntegrationTests.test_repository_contracts_reject_fragmented_in_progress_task_evidence`.
The regression fixture cloned committed HEAD, which has no W6, and then copied
only the two live SPEC-0182 and SPEC-0204 owner Tasks from this later worktree.
That produced an incoherent snapshot containing W6 Task evidence without the
matching W6 Plan and Spec contract. The current three-document package checks
pass, so this error does not demonstrate a production validator defect. The
receipt is
`/tmp/hy-home-p04-completion-public-changed-gate-fa816d68fc14-20261006T024536Z.log`
with its adjacent JSON receipt.
The gate stopped before 23 selected later leaves, which remain `NOT_RUN` for
that input.

The owner's P01–P04 blocker-resolution authorization extends the writer ledger
only to `tests/lib/document_governance/metadata/test_reference.py`. The narrow
repair removes the completed P03 pre-merge loop that copied those two live
owner Tasks. It preserves the coherent committed foreign packages, synthetic
SPEC-0210 materialization, Registry and reader overlay, negative assertions,
helpers, and control flow. Completed SPEC-0210 documents, Registry, production
validators, lifecycle, and public gate semantics remain frozen. This is the
single narrow repair for the resumed input; after its focused GREEN, Ruff, and
scoped document checks, at most one fresh public-gate retry is permitted.

Root ran the previously failing selector on repaired input `3863437ac1c1`; its
one test passed in 171.378 seconds with exit 0, and the input remained
unchanged. The receipt is
`/tmp/hy-home-p04-completion-repair-focused-green-3863437ac1c1-20261006T030605Z.json`
with its adjacent log. Registered Ruff check and format check passed for the
newly changed `test_reference.py`; their receipts are
`/tmp/hy-home-p04-completion-repair-ruff-check-3863437ac1c1-20261006T030606Z.log`
and
`/tmp/hy-home-p04-completion-repair-ruff-format-3863437ac1c1-20261006T030606Z.log`.
The three changed package documents also passed scoped metadata and body checks,
six same-status and direct-lifecycle comparisons, links with zero failures, and
style with zero findings. That receipt is
`/tmp/hy-home-p04-completion-repair-scoped-docs-3863437ac1c1-20261006T030606Z.json`.
Preservation comparison also passed for 511 protected files and five older
worktrees with zero mismatches; the npm policy and helper and the Registry are
unchanged. Its receipt is
`/tmp/hy-home-p04-completion-repair-preservation.json`.
The earlier five focused tests and three-Python Ruff result remain valid through
their recorded exact-input proof. The one permitted fresh public retry, final
review, and protected delivery remain pending; W6 remains unaccepted.

#### Protected source and archive integration writer ledger — approved reintegration

Protected PR358 delivered the active Spec/Plan and in-progress Tasks at
`79b42b604b99bcc6712887d29e36f8244ec0f9eb` (run37177848208 PASS). This is the captured protected base
for the approved reintegration ledger; verify the actual base and closure source ancestry before source edits.
Prior source/integration/disposition approvals persist; archive records grant no authority. Task1 exclusively writes shared surfaces; Tasks2–4 consume the contract.

Approved source writers: 125 exact paths = 123 closure-only paths + two shared paths (`.github/workflow-contract.yml`,
`tests/validation/test_secret_metadata_sync.py`). The shared table repeats the same Task1 ownership, not another writer.
Actual rename-aware comparison decides add/delete/modify; private contents are excluded.

```text
.env.example
.github/workflow-contract.yml
.gitignore
docs/02.architecture/02.decisions/0042-openbao-unseal-method.md
docs/02.architecture/01.descriptions/0004-data-architecture.md
docs/02.architecture/01.descriptions/0031-home-development-host.md
docs/05.operations/01.guides/0010-sensitive-env-vars-comparison.md
docs/05.operations/01.guides/0021-backup-and-restore.md
docs/05.operations/01.guides/0045-prometheus.md
docs/05.operations/01.guides/0053-n8n.md
docs/05.operations/01.guides/0064-performance-testing.md
docs/05.operations/01.guides/0085-openbao.md
docs/05.operations/01.guides/0091-crawl4ai.md
docs/05.operations/01.guides/0096-k8s-integration.md
docs/05.operations/01.guides/0099-system-operations.md
docs/05.operations/02.policies/0021-backup-and-restore.md
docs/05.operations/02.policies/0053-n8n.md
docs/05.operations/02.policies/0085-openbao.md
docs/05.operations/03.runbooks/0014-keycloak.md
docs/05.operations/03.runbooks/0021-backup-and-restore.md
docs/05.operations/03.runbooks/0034-qdrant.md
docs/05.operations/03.runbooks/0050-airflow.md
docs/05.operations/03.runbooks/0053-n8n.md
docs/05.operations/03.runbooks/0057-open-webui.md
docs/05.operations/03.runbooks/0085-openbao.md
docs/05.operations/03.runbooks/0089-jupyterlab.md
docs/05.operations/03.runbooks/0090-dbt.md
docs/05.operations/03.runbooks/0091-crawl4ai.md
docs/05.operations/03.runbooks/0096-k8s-integration.md
docs/05.operations/03.runbooks/0097-superset.md
docs/05.operations/03.runbooks/0098-cold-start-and-reboot.md
examples/operations/locust-telemetry/README.md
examples/operations/locust-telemetry/acceptance.py
examples/operations/locust-telemetry/compose.override.yml
examples/operations/locust-telemetry/locustfile.py
examples/operations/quality-metrics/README.md
examples/operations/quality-metrics/acceptance.py
examples/operations/quality-metrics/docker-compose.yml
examples/operations/quality-path-guard/README.md
examples/operations/quality-path-guard/acceptance.py
examples/operations/quality-path-guard/docker-compose.yml
infra/03-security/openbao/docker-compose.yml
infra/04-data/dev-db/README.md
infra/04-data/dev-db/pg/README.md
infra/06-observability/grafana/dashboards/Infrastructure/perf-results.json
infra/06-observability/grafana/provisioning/contracts/perf-db.datasource.yml.example
infra/07-workflow/n8n/Dockerfile
infra/07-workflow/n8n/README.md
infra/07-workflow/n8n/dev.Dockerfile
infra/07-workflow/n8n/docker-compose.yml
infra/07-workflow/n8n/docker-entrypoint.dev.sh
infra/07-workflow/n8n/docker-entrypoint.sh
infra/08-ai/crawl4ai/README.md
infra/08-ai/crawl4ai/docker-compose.yml
infra/08-ai/mlflow/README.md
infra/09-platform-ops/project-registration/README.md
infra/09-platform-ops/project-registration/schema.json
infra/09-platform-ops/renovate/systemd/hyhome-renovate.service
infra/09-platform-ops/restic/backup.sh
infra/09-platform-ops/restic/bin/hyhome-backup.sh
infra/09-platform-ops/restic/docker-compose.yml
infra/11-quality/k6/README.md
infra/11-quality/k6/container_executor.py
infra/11-quality/k6/http_guard.py
infra/11-quality/k6/object_store.py
infra/11-quality/k6/quality_run.py
infra/11-quality/k6/result_import.py
infra/11-quality/k6/result_inspection.py
infra/12-analytics/dbt/README.md
infra/12-analytics/jupyterlab/README.md
labs/locust/README.md
labs/locust/docker-compose.yml
renovate.json5
scripts/manifest.yaml
scripts/operations/gen-secrets.sh
scripts/validation/check-project-registration.py
scripts/validation/validate-docker-compose.sh
secrets/README.md
secrets/SENSITIVE_ENV_VARS.md.example
secrets/auth/airflow/.gitkeep
secrets/auth/dozzle/.gitkeep
secrets/auth/gatus/.gitkeep
secrets/auth/grafana/.gitkeep
secrets/auth/kafbat/.gitkeep
secrets/auth/keycloak/.gitkeep
secrets/auth/oauth2-proxy/.gitkeep
secrets/auth/open-webui/.gitkeep
secrets/auth/superset/.gitkeep
secrets/auth/traefik/.gitkeep
secrets/automation/airflow/.gitkeep
secrets/automation/n8n/.gitkeep
secrets/backup/mng-pg/.gitkeep
secrets/backup/openbao/.gitkeep
secrets/backup/restic/.gitkeep
secrets/communication/slack/.gitkeep
secrets/communication/smtp/.gitkeep
secrets/communication/stalwart/.gitkeep
secrets/communication/supabase/.gitkeep
secrets/data/opensearch/.gitkeep
secrets/data/qdrant/.gitkeep
secrets/data/supabase/.gitkeep
secrets/db/legacy-app/.gitkeep
secrets/db/mng-pg/.gitkeep
secrets/db/mng-valkey/.gitkeep
secrets/db/n8n-valkey/.gitkeep
secrets/db/surrealdb/.gitkeep
secrets/observability/grafana/.gitkeep
secrets/observability/prometheus/.gitkeep
secrets/security/openbao/.gitkeep
secrets/storage/seaweedfs/.gitkeep
secrets/tools/crawl4ai/.gitkeep
secrets/tools/jupyterlab/.gitkeep
secrets/tools/open-notebook/.gitkeep
secrets/tools/pact-broker/.gitkeep
secrets/tools/renovate/.gitkeep
secrets/tools/superset/.gitkeep
secrets/tools/terrakube/.gitkeep
tests/validation/test_k6_results.py
tests/validation/test_locust_telemetry.py
tests/validation/test_project_registration.py
tests/validation/test_quality_object_store.py
tests/validation/test_quality_observability.py
tests/validation/test_quality_raw_points.py
tests/validation/test_secret_metadata_sync.py
tests/validation/test_service_runtime_compatibility.py
```

##### Shared resolution — 18 exact paths

| Path | Resolution contract |
| --- | --- |
| `.github/workflow-contract.yml` | Keep the approved bounded audit leaf and exact acceptance fields; retain its four registered quality modules once; add service_runtime_compatibility, quality_object_store, quality_raw_points, locust_telemetry to compose suite and project_registration to repository-integrity suite. |
| `docker-compose.yml` | Combine closure secret reference paths with current Storybook root include and dedicated experience_ingress_net; preserve all newer main additions. |
| `docs/03.specs/0204-service-integration-security-and-operations/plan.md` | Keep actual protected active lifecycle; integrate closure work-unit outcomes and current acceptance limits. |
| `docs/03.specs/0204-service-integration-security-and-operations/spec.md` | Keep actual protected active lifecycle and approvals; reconcile existing closure acceptance and source outcomes without weakening runtime criteria. |
| `docs/03.specs/0204-service-integration-security-and-operations/tasks/tsk-0001-runtime-compatibility-and-security.md` | Retain actual protected in-progress lifecycle, new audit approvals and independent evidence; add typed handoff receipts and criterion/Plan mapping. Do not substitute closure blocked status or claim runtime completion. |
| `docs/03.specs/0204-service-integration-security-and-operations/tasks/tsk-0002-external-project-integration.md` | Keep actual protected in-progress lifecycle and unchanged approval provenance; integrate closure execution evidence. Task1 owns shared writes; this Task consumes the integration contract. |
| `docs/03.specs/0204-service-integration-security-and-operations/tasks/tsk-0003-backup-and-cross-tier-operations.md` | Keep actual protected in-progress lifecycle and unchanged approval provenance; integrate closure execution evidence. Task1 owns shared writes; this Task consumes the integration contract. |
| `docs/03.specs/0204-service-integration-security-and-operations/tasks/tsk-0004-secret-layout-and-environment-parity.md` | Keep actual protected in-progress lifecycle and unchanged approval provenance; integrate closure execution evidence. Task1 owns shared writes; this Task consumes the integration contract. |
| `docs/03.specs/README.md` | Keep SPEC-0206 navigation; remove 0201/0202/0203/0205 current rows only with atomic raw packet handoff and retained records. |
| `docs/90.references/research/0002-agentic-engineering-research-pack/m0021-local-docker-service-consolidation.md` | Preserve historical rationale and Storybook membership; regenerate only current-service-inventory projection from combined tracked sources. |
| `docs/99.templates/registry.json` | Keep current ID allocation: operations high_water 101 and next_number 102 or a later actual protected allocation; never revert to closure 99/100. |
| `infra/06-observability/grafana/README.md` | Keep current Storybook coverage and newer resources; add closure perf-results contract and source-only datasource evidence. |
| `infra/tech-stack.versions.json` | Generate from resolved Compose source; retain Storybook and reflect n8n/Crawl4AI declaration changes. Do not select either old JSON wholesale. |
| `projects/storybook/nextjs/package-lock.json` | Preserve current UI/MCP graph; no restoration of the pre-0206 lockfile. Verify approved audit chain remains exact. |
| `projects/storybook/nextjs/package.json` | Keep current prepare/build:ui, UI workspace, MCP package, scripts and dependency graph. Closure pins already match the current package train. |
| `tests/lib/gate/test_github_workflow_contract.py` | Keep current four registrations and complete Storybook fixture inputs; align expected compose selectors with the combined suite without duplicates. |
| `tests/validation/test_compose_baseline_gates.py` | Keep current Compose schema loader, dedicated Storybook ingress tests and pinned Ruff formatting; add closure dev-pg Restic failure/recovery assertions. |
| `tests/validation/test_secret_metadata_sync.py` | Keep candidate _ComposeLoader and schema-tag/unsafe-tag rejection tests; add closure compose_default normalization, public-root metadata checks, regular-empty markers and service/instance-path ownership assertions. |

##### Full packet preservation and consumer cutover

Keep all14 completed closure members from `451b1ec7e4c5509e088a17c9c0f33e3dab93ddd7` with original raw bytes,
modes/member sets and catalog Source. Preserve each current full packet from the actual protected base into its exact
superseded mirror; do not rewrite statuses, frozen bodies or old audit evidence to manufacture completion.

| Current full packet | Exact superseded mirror | Existing completed closure packet |
| --- | --- | --- |
| `docs/03.specs/0201-home-infrastructure-diagnosis-and-work-design/` | `docs/98.archive/superseded/03.specs/0201-home-infrastructure-diagnosis-and-work-design/` | `docs/98.archive/completed/03.specs/0201-home-infrastructure-diagnosis-and-work-design/` |
| `docs/03.specs/0202-development-data-and-lab-isolation/` | `docs/98.archive/superseded/03.specs/0202-development-data-and-lab-isolation/` | `docs/98.archive/completed/03.specs/0202-development-data-and-lab-isolation/` |
| `docs/03.specs/0203-quality-results-and-isolated-load-testing/` | `docs/98.archive/superseded/03.specs/0203-quality-results-and-isolated-load-testing/` | `docs/98.archive/completed/03.specs/0203-quality-results-and-isolated-load-testing/` |
| `docs/03.specs/0205-storybook-dependency-refresh/` | `docs/98.archive/superseded/03.specs/0205-storybook-dependency-refresh/` | `docs/98.archive/completed/03.specs/0205-storybook-dependency-refresh/` |

Additional exact writers are `docs/98.archive/retention-catalog.md` (preserve existing rows; add actual raw-capture
rows), `docs/03.specs/README.md` (retain 0206/unfinished routes) and `docs/05.operations/01.guides/0064-performance-testing.md` (cut the0203 link over to completed historical evidence). Task1 is the future typed carrier, one receipt per
source packet, only after real-base capture.

`docs/03.specs/0206-shared-storybook-and-docs-mcp/spec.md` owns the two Traceability consumer cutovers from
current0201/0205 paths to their completed archives. Preserve its active status/criteria/history; if Overview describes
the old braces hold as current, identify the then-observed baseline and route current security behavior to the canonical
quality policy. Increment from its actual future protected version; preserve newer concurrent edits. This extra consumer
writer is outside closure157, not a new functional feature.

Coverage: 123 closure-only +18 shared +14 completed archive members +two separate paths =157 rename-aware closure paths.
The two separate paths are `docs/98.archive/retention-catalog.md` and `docs/03.specs/0203-quality-results-and-isolated-load-testing/01.tasks/tsk-0001-quality-source-integration.md`; the latter deletion is paired with full raw-packet handoff.
Superseded mirrors and new consumer cutovers are additional handoff work. Verify exact coverage on actual main; new
writers require an exact ledger amendment before editing. Legacy marker rename sources are preserve/verify-only, never
private deletion permission. Keep existing audit acceptance policy/adapter/tests and current Storybook/UI/MCP
declarations; OpenBao2.7 adoption is excluded, only its approved readiness correction is in scope.

`docs/05.operations/02.policies/0100-development-database.md` is an additional exact consumer writer: metadata parent and inline parent description move to current SPEC-0204; historical SPEC-0202 evidence and all controls remain unchanged. Prior Prompt02 GDE/POL/RUN-0100 handoff and independent policy review cover this correction.

##### Integration, checks and rollback

Normal three-way merge must make closure source commits ce001be7,686b7177, 9f89d0a2 ancestors; no squash, ours strategy,
wholesale tree replacement or frozen-body edits. Preserve all unrelated worker state. Map every criterion and Plan unit
to actual source/checks/current durable owners before disposition; old completed0205 proves dependency refresh, not the
new bounded audit policy.

Use current path-aware selection and exact selector equality; run relevant gate/audit/workflow, secret/schema, Compose,
runtime-compatibility, project-registration and quality/object/raw/Locust regressions. Render root/LAB with public
synthetic inputs; never profile-star up. Regenerate versions and only current-service inventory through their registered
generators. Check changed metadata/corpus/raw-archive bytes,modes,members,reachability/links against actual protected
base, then independent review and hosted required CI. Before remote merge, abandon only this owned clean checkout; after
merge use a scoped revert preserving history, strict audit recovery and runtime state.

This ledger entry records scope only; it performs no source integration or preservation. HOME start, restart, deployment/unseal, real
backup/restore/migration/deletion, secret rotation/private-file operations, image execution and host/network changes
remain separately approved; no historical receipt proves a new deployment.

| Service and source evidence | Proposed exact writer path and variable/consumer | Regression and rollback | Approval boundary |
| --- | --- | --- | --- |
| n8n main/worker use one older build pin while both runners use a newer image; official n8n documentation requires matching versions. Proposed target is the 2026-10-02 stable `2.41.6`, subject to a fresh release/digest/compatibility check | `infra/07-workflow/n8n/docker-compose.yml`, `Dockerfile`, `dev.Dockerfile`, `renovate.json5`; `N8N_VERSION`, four image declarations; main, worker and two runners | Same-version/render assertion, queue/manual/scheduled/webhook/Code smoke on synthetic metadata; revert version declarations before HOME rollout. A live DB upgrade needs metadata plus encryption-key backup and its own operation approval | Source Task approval; HOME start/restart separately |
| n8n instance has singular timeout key; runner image `_FILE` support is not documented | `infra/07-workflow/n8n/docker-compose.yml`, `docker-entrypoint.sh`, `docker-entrypoint.dev.sh`; `N8N_RUNNERS_TASK_TIMEOUT`, broker token reference `n8n_runner_auth_token`, selected `N8N_VALKEY_SECRET` file; n8n and both runners. A new runner wrapper is excluded until an exact Task amendment | Empty/mismatched file rejection, supported variable render, no secret in argv/log/layer or JS/Python Code-task environment, bounded worker restart; revert scoped wrapper/Compose | Secret **reference** edits in approved source scope; no token reading/rotation |
| Crawl4AI is pinned before the official `0.9.4` security fixes, is opt-in and has no confirmed consumer | `infra/08-ai/crawl4ai/docker-compose.yml`, `renovate.json5` only if matching update rule, existing `docs/05.operations/{guides,policies,runbooks}/0091-crawl4ai.md`; URL/redirect/robots/link preview input | Official advisory and image digest/architecture review, synthetic DNS/redirect/private-destination denial, preserve separate bridge and verify real egress enforcement separately; revert image pin if behavior differs | No new consumer network, HOME activation or crawler payload collection |
| OpenBao health accepts sealed status as healthy | `infra/03-security/openbao/docker-compose.yml`, existing `docs/05.operations/{guides,policies,runbooks}/0085-openbao.md`; `bao status` result | Synthetic sealed/unsealed/Agent-template-current probes and dependency render; revert health semantics if dependency contract fails | No unseal, credential rotation or HOME restart |
| Cassandra official image move already lives in LAB | `labs/cassandra/docker-compose.yml`, `labs/cassandra/README.md`, existing GDE/POL/RUN-0025 read-only unless a confirmed defect appears; `/var/lib/cassandra` | LAB render, data/auth/UID limits recorded; no duplicate migration or fabricated auth | No old Bitnami data move, LAB up or secret issue |

Version projection `infra/tech-stack.versions.json` is generated from source;
run `bash scripts/operations/sync-tech-stack-versions.sh --check` and the
registered write route only when a declaration changes. Update Korean
`infra/07-workflow/n8n/README.md` and current Stage 05 n8n documents if their
consumer instructions change. Proposed focused regression owner is a single
new `tests/validation/test_service_runtime_compatibility.py` unless an existing
contract test already covers each changed invariant.

Official source evidence checked on 2026-10-03:
[n8n task runners](https://docs.n8n.io/deploy/host-n8n/configure-n8n/set-up-task-runners/),
[n8n queue mode](https://docs.n8n.io/deploy/host-n8n/configure-n8n/scaling/enable-queue-mode/),
[n8n runner environment](https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables/task-runners/),
[n8n releases](https://github.com/n8n-io/n8n/releases), and
[Crawl4AI security advisories](https://github.com/unclecode/crawl4ai/security),
and [OpenBao status exit codes](https://openbao.org/docs/commands/status/).
Recheck exact stable image, digest and compatibility at implementation time;
none of these links is a tested HOME deployment.

#### Storybook blocker and alternative assessment — 2026-10-04

The user requested investigation and alternatives if no immediate fix exists,
then prioritized main integration and eligible package preservation. This is
read-only research recorded by this Task's protected-delivery owner; npm
implementation remains owned by SPEC-0205 and shared UI/MCP by SPEC-0206.
No package, lint configuration, audit threshold, workflow or archive body is
changed. The earlier braces hold is not withdrawn by a request to integrate.

At protected main `7f939ae802afc1d23f96b8eca4100abfcc2bf629`, the tracked
lockfile contains the dev-only path `eslint-config-next@16.3.8 →
@next/eslint-plugin-next@16.3.8 → fast-glob@3.3.1 → micromatch@4.0.8 →
braces@3.0.3`. Only micromatch directly declares braces in this lockfile.
The ESLint configuration imports both Next core-web-vitals and TypeScript
presets. Removing Storybook alone leaves that Next lint dependency in place.
This is a source-graph finding, not a claim that static assets expose braces.

Read-only official registry JSON queries exited 0 on 2026-10-04: stable
`storybook` is 10.6.1, `eslint-config-next` and `@next/eslint-plugin-next` are
16.3.8, and braces is 3.0.3. The latest Next plugin still declares fast-glob
3.3.1. The [official advisory](https://github.com/advisories/GHSA-vfj7-8cjw-p6xm)
reports affected braces through 3.0.3 with no patched release. Therefore a
supported stable upgrade that removes this path was not found. A handwritten
fork, package alias, lint-rule removal or production-only audit would require
new validation and would not satisfy the existing complete high/critical
check. None is applied or reported as an immediate solution.

| Candidate | Official functional basis and current registry tag | Replacement limits and security finding | Disposition |
| --- | --- | --- | --- |
| Keep Storybook | Existing 10.6.1 source, package exports, isolated static/browser receipts, revision manifests and local documentation MCP | Keep failed audit visible; wait for a patched braces release or upstream Next lint dependency replacement proven with the current rules | Preferred current architecture; merge remains blocked |
| Ladle | [React/Vite workshop](https://ladle.dev/docs/), [static build CLI](https://ladle.dev/docs/cli/) and [meta.json](https://ladle.dev/docs/meta/); @ladle/react latest 5.1.1, MIT, React peer >=18, Vite ^6.0.5 | Declares globby ^14.0.2; compatible globby14.1.0 declares fast-glob ^3.3.3, which declares micromatch ^4.0.8 and hence braces ^3.0.3. meta.json is not the current components/docs manifest contract. React19/Vite8, Next mocks, stories/addons, coverage and MCP need a separate consumer trial | First functional alternative to evaluate after product/contract approval; not a demonstrated audit fix |
| React Styleguidist | [React component documentation/playground](https://react-styleguidist.js.org/); latest13.1.4, MIT, React peer >=18 | Different Markdown/webpack contract; declares react-dev-utils ^12.0.0, whose compatible12.0.1 declares globby ^11.0.4; globby11.1.0 declares fast-glob ^3.2.9. Current story/MCP/test contracts require migration | Secondary documentation alternative; no security-clean graph claimed |
| Histoire | [Official Vite playground](https://histoire.dev/) lists Vue/Svelte; npm latest is1.0.0-beta.1, MIT | No official current React replacement was established; that beta directly declares micromatch ^4.0.8 and is not a stable candidate | Reject for this React workspace |

Candidate dependency paths are declared-range evidence from official registry
metadata, not installed lockfiles or complete security audits. No replacement
was installed, built, benchmarked or connected to HOME. Free self-hosting and
MIT upstream licenses do not grant a distribution license to the existing
private UNLICENSED UI package. Existing Traefik origin/auth/network contracts
would be preserved by an approved alternative; no second gateway is proposed.

Main integration must pass the required protected check before disposition.
PR353 run37162825263 and PR354 run37163965061 have failed required
validation-changed checks while the independent braces hold remains unresolved.
Sanitized `gh run view --log-failed` readbacks report the braces advisory and
five high findings; PR354 metadata selected6/violations0 and corpus/archive
recovery violations0. PR355 run37164906030 also failed, with metadata
selected1/violations0 and corpus/archive recovery violations0 before the same
five-high audit result. These observed failures are not converted into PASS.
PR352 is already merged; PR351 was closed without merge. Closed PR351's
recovery commit `451b1ec7e4c5509e088a17c9c0f33e3dab93ddd7` preserves14
completed members for SPEC-0201/0202/0203/0205. Their frozen bodies are not
rewritten or presented as completed current-main packages. Once the security
hold clears, deliver the remaining registered protected lifecycle edges,
reconcile the divergent current SPEC-0205 through the existing immutable
handoff contract, integrate source, then prioritize those four whole-package
archives. SPEC-0182 recovery/offline custody, SPEC-0193 live resource/alert
acceptance, SPEC-0204 exact-image synthetic acceptance and SPEC-0206 HOME
TLS/OIDC remain separate uncompleted conditions; never archive individual
completed Tasks from their unfinished packages.

The inspected source inputs were only tracked JSON/ESLint/gate declarations
and public vendor metadata. Output is this assessment and a prioritized
handoff; no runtime, secret or data operation occurred. Rollback is a scoped
documentation revert preserving source recovery commits. Focused metadata `check-document-metadata.py --mode check-changed --base-ref
origin/main --changed-path` on this Task exited0, selected1/violations0/legacy0/
overrides0. Markdownlint-cli2 0.22.1 and `git diff --check` exited0. A Python
comparison proved only the dated research receipt and patch version changed,
exit0; the existing body, lifecycle and acceptance entries are preserved.
Independent review requested precise CI-failure evidence wording, corrected
above; final independent policy/document review returned PASS. Candidate install,
consumer/build/audit, HOME changes and data migration are NOT_RUN.

#### OpenDesign assessment — 2026-10-04

The user's named candidate is assessed as [nexu-io/open-design](https://github.com/nexu-io/open-design),
not the separate opendesign.cc design-system catalog or similarly named forks.
Authenticated public-source readback exited0 at main revision
`53231d40b778d88eba23f35547bf99485d3ae9fc`; latest release is
`open-design-v0.24.1` while that source manifest declares 0.23.1. These are
separate artifacts, not a verified runtime pin. Upstream Apache-2.0 permits
self-hosting; BYOK/provider or cloud usage is not thereby free, and imported
brand assets keep their own rights.

Official source describes design/prototype generation, design-system files,
export and Codex/Claude adapters. It is a Claude Design workflow candidate,
not a demonstrated replacement for existing Storybook component interaction,
accessibility/coverage, package consumer and revision-manifest acceptance.
The inspected [live-artifacts MCP source](https://github.com/nexu-io/open-design/blob/53231d40b778d88eba23f35547bf99485d3ae9fc/apps/daemon/src/mcp-live-artifacts-server.ts)
exposes create/update/refresh as well as list and connector tools; this is not
the currently approved shared read-only documentation toolset. A supported
read-only subset with audience/reader authorization is not established here.

[Deployment documentation](https://github.com/nexu-io/open-design/blob/53231d40b778d88eba23f35547bf99485d3ae9fc/deploy/README.md)
explicitly distinguishes its single-tenant bearer token from per-user access
control. [Adapter documentation](https://github.com/nexu-io/open-design/blob/53231d40b778d88eba23f35547bf99485d3ae9fc/docs/agent-adapters.md)
uses non-interactive permission modes, including Claude bypassPermissions;
therefore a preview sandbox is not proof that the agent cannot write or run
code. [Privacy documentation](https://github.com/nexu-io/open-design/blob/53231d40b778d88eba23f35547bf99485d3ae9fc/PRIVACY.md)
describes product analytics enabled by default and separately configured
safety/reliability telemetry not disabled by the general toggle. Local-first
must not be reported as offline or zero outbound data.

Recommendation: keep Storybook's approved package/testing/docs contract;
evaluate OpenDesign only as a separate design-workflow companion using
approved UI tokens and synthetic screens in an isolated external workspace.
Before any trial, review exact release/dependency audit, model destinations,
telemetry configuration, file-write/command authority and the client config
changes. No installer, agent credential import, global MCP registration,
Docker service, model request, repo upload or HOME activation was performed.
Replacing the design tool does not remove the current Next ESLint/braces
path. Main integration and whole-package archival still require the earlier
protected prerequisites and terminal completion evidence; they are not
unblocked by this candidate research. This Task's focused metadata check
exited0, selected1/violations0/legacy0/overrides0; Markdownlint-cli2 0.22.1,
`git diff --check` and exact prior-body preservation comparison exited0.
Independent read-only source/policy review returned PASS. The preceding PR354
head `ed2600286e12d16349345f080244c6966321f273` run37165579521 failed:
metadata selected6/violations0 and corpus violations0, followed by five high
braces findings in sanitized diagnostics. This does not prove the new head's
hosted result. Actual candidate execution remains NOT_RUN.

#### Lint substitution and temporary exception proposal — 2026-10-04

The user asked whether removing eslint-config-next in favor of
eslint-plugin-storybook or governing a temporary exception is possible.
This receipt is a reviewed proposal, not approval to alter rules or risk
acceptance. Existing patch-before-merge approval remains binding.

Storybook 10.6.1's [official flat recommended configuration](https://github.com/storybookjs/storybook/blob/v10.6.1/code/lib/eslint-plugin/src/configs/flat/recommended.ts)
limits its rules to stories and .storybook/main; it is already registered in
the current eslint.config.mjs. It supplies neither the current TypeScript
parser/rules nor Next/React/Hooks/accessibility coverage. Actual Next pages
remain in src/pages. The [Next configuration contract](https://nextjs.org/docs/app/api-reference/config/eslint)
separately owns those presets. Current lockfile inspection found only
@next/eslint-plugin-next directly depending on fast-glob. Removing that chain
is a plausible graph change, but retaining the Next plugin directly retains
braces; adding Storybook's already-present plugin alone is not equivalent.
A source redesign would need explicit rule coverage mapping, negative TS,
React/Hooks/a11y/Next fixtures, existing builds/browser coverage and a clean
resolved audit. No lint rule is disabled as this investigation's result.

A narrowly approved temporary risk acceptance is technically possible while
keeping the required validation-changed gate, but current npm audit admission
has no exception consumer. The documentation literal exception contract and
infra hardening exceptions do not authorize dependency-security exclusions.
Do not use continue-on-error, SKIP, omit-dev as the only audit, audit-level
critical, return0 for any audit failure or a blanket package allowlist.

Proposed bounded contract, pending owner approval:

- Accept only GHSA-vfj7-8cjw-p6xm/CVE-2026-93687 for dev-only braces3.0.3
  through the exact Next ESLint chain in this workspace. All five derived
  npm findings must terminate only in that advisory; names alone never grant
  an exception. Preserve the raw audit exit/result as FAIL and report accepted
  risk separately, not zero vulnerabilities or a repaired package.
- Owner @buenhyden; expires at 2026-10-11 00:00:00 KST (2026-10-10T15:00:00Z),
  with no automatic extension. Review earlier if a supported patch appears.
- Fail closed on malformed/missing audit data, tool/network/advisory lookup
  failure, changed path/version, any other high/critical, production finding,
  expiry, or a published patch until removal/update is verified. Run complete
  and production audits; production-only success is insufficient.
- Exit condition: remove acceptance when a supported patched dependency or
  equivalent lint redesign passes full audit and existing source checks.
  The accepted risk is development/CI denial of service from nested patterns,
  not a claim that dev dependencies are harmless.
- Source owner would be amended SPEC-0205 Spec/Plan/Task1. Proposed exact writer
  paths are those three package documents, docs/00.workspace/04.quality/quality-standards.md,
  .github/workflow-contract.yml, scripts/lib/gate/ci_gate_contract.py,
  scripts/lib/gate/ci_gate_adapters.py, tests/lib/gate/test_ci_gate_contract.py
  and tests/lib/gate/test_ci_gate_adapters.py. Reuse the current contract and
  adapter; add no independent workflow, generic exception framework or main
  protection change. Register the bounded metadata in the current machine
  contract. A failing test needing another file requires a scoped amendment.
- Before implementation, owner must approve replacing the prior patch-only
  hold with this precise risk contract, amended documents and policy/source
  scope; independent rules/security review and negative fixtures are required.
  Revert the approved policy/adapter receipt to restore strict failure, never
  bypass protection to land either the acceptance or subsequent archives.

Recommendation: preserve Next lint coverage. If protected delivery is now
more urgent than the previous patch wait, seek the above explicit, expiring
risk approval; otherwise keep the hold. No acceptance or dependency removal
is applied here. OpenDesign remains a separate design companion candidate,
not a solution to this lint dependency. Candidate execution and policy/audit
implementation are NOT_RUN. Focused validation: metadata check-changed
selected=1, violations=0 (exit 0); Markdownlint CLI2 0.22.1 (exit 0);
`git diff --check` (exit 0); preceding receipt preservation check (exit 0).
Independent proposal/security/lifecycle review: PASS. Staged classifier:
markdown=1, generated=0; no source or gate change.

#### Protected review edge — 2026-10-04

Protected `origin/main` now contains PR352 at
`7f939ae802afc1d23f96b8eca4100abfcc2bf629`, registering all six draft
members. The preceding gate and hold receipts remain dated evidence; their
unmerged PR352 descriptions are historical. The owner closed PR351 without
merging its source. The latest owner request keeps braces on hold and asks
for the remaining Spec/Plan/Task work to proceed.

Existing Prompt 04 design/package/Plan/Task source approvals are carried
forward for this source-only lifecycle edge: Spec draft→review, Plan
draft→approved, Tasks1–4 draft→ready. Only these six package documents
change. No implementation completion, hosted gate waiver, source merge,
image pull, HOME action, secret operation or deployment is approved or
reported by this edge. Runtime checks remain NOT_RUN. A later source
integration must separately reconcile the closed PR351's preserved work;
this receipt does not reopen it or discard its recovery objects.

Local `check-document-metadata.py --mode check-changed --base-ref origin/main`
selected6/violations0/legacy0/overrides0 against the protected baseline above.
Cached installed markdownlint-cli2 0.22.1 and `git diff --check` returned exit0;
all six original bodies are preserved apart from this dated Task1 receipt.
The first formatter attempt used its cache source entrypoint and exited1 for
missing `globby`; the installed package entrypoint resolves that environment
issue without modifying tools or rules. Independent read-only review returned
PASS; hosted checks remain pending for this edge. Domain tests and container
execution are N/A for this edge.

The separate backlog PR353 head `7cfd890dbcd4b262a39ada1b45b5efc51ca332da`
ran hosted CI `37162825263`: metadata selected8/violations0, operations catalog
PASS and formatting hooks PASS, but the gate exited1 with five high findings
under `GHSA-vfj7-8cjw-p6xm`. The owner's braces hold remains; this document
edge adds no security exception and does not merge that PR.

#### Required gate result and existing security hold — 2026-10-04

PR352 head `0ef17a4a58d0d53f7249f3b0eef7939457e5cb72`, hosted
run `37158568358`, finished failure/exit1. Metadata selected2/violations0/
legacy0/overrides0; the approved fixture and both pinned formatters passed.
The later npm audit reported five high findings in the dependency graph,
including `GHSA-vfj7-8cjw-p6xm`. This is an independent security block,
not a recurrence of the missing fixture or document registration finding.

Authenticated GitHub advisory readback on 2026-10-04 confirms braces
`<= 3.0.3`, severity high, first_patched_version null; official source:
[GitHub Advisory Database](https://github.com/advisories/GHSA-vfj7-8cjw-p6xm).
The owner previously chose to wait for a patch rather than grant a security
exception. That decision remains binding. No security exception, dependency
substitution, threshold reduction, manual workflow rerun or protected merge
is authorized by this receipt. No further hosted execution is dispatched.

The registration candidate's metadata has zero findings, but PR352 is not
merged. The original closure PR351 has not received the three protected
prerequisites and is not claimed repaired or merge-ready. The reviewed next
six-document edge remains uncommitted in its owned review worktree. Existing
source and recovery objects remain on their named branches; do not delete
those branches or dirty pending worktrees. Local main and origin/main were
last observed equal at `0460795abf6da9203e38f30291a8f20118c6ab88`.
Resume normal protected delivery only after the approved security hold clears.
HOME/isolated execution/data migration remain NOT_RUN for this repair.

#### Pinned Python formatter scope amendment — 2026-10-04

PR352 head `a959826519c77402133bb197c7335747faa3e9bf`, required
run `37156755186`, finished failure/exit1. Metadata selected2/violations0/
legacy0/overrides0 and the markdownlint hook passed. The next ruff-format
hook modified one file and stopped the job; later leaves remain unverified.
Local Ruff 0.16.10 had accepted the approved fixture, but the CI hook pins
0.15.12. The pinned formatter accepts the approved fixture unchanged. Its
read-only check of 152 tracked Python files identifies only the existing
`tests/validation/test_compose_baseline_gates.py` from protected main PR350.

The four-hunk proposal changes only line wrapping, has identical Python AST,
and is idempotent under pinned Ruff 0.15.12. Independent read-only review
returned PASS on neutrality and required exact-path scope approval. The owner
explicitly approved those four formatting hunks and this Task1 record on
2026-10-04. The amended writer ledger adds only that one test file. Applying
pinned formatting modifies those same four hunks; no assertion, validation
condition, threshold, workflow or runtime behavior changes. Revert this
format-only commit for recovery, preserving all prior objects. Required
hosted CI must still pass before protected registration and later edges.

#### Hosted fixture validation and document formatting — 2026-10-04

PR352 head `042b9db6d6e86025fc94af8105a18c63440ba071`, required
run `37154950211`, job `111296335212`, finished failure/exit1. Hosted
metadata selected2/violations0/legacy0/overrides0; corpus and archive recovery
violations0. The existing Storybook fixture test passed, retaining all five
negative mutations. The later pinned markdownlint-cli2 hook modified files
and stopped the required job; no later leaf is claimed PASS.

The exact approved Task1 document contained two redundant blank lines.
Direct invocation of cached, pinned markdownlint-cli2 0.22.1 on this one
approved document removed only those two blank lines and returned exit0.
This formatter reconciliation changes no source, fixture assertions,
threshold, workflow, lifecycle edge or frozen archive. Recheck formatting
idempotence, metadata and exact diff before the normal hosted retry. The
fixture implementation itself needs no second correction. Runtime holds
remain unchanged. Raw CI output was not copied into this record; an automatic
approval rejection of raw log printing was honored with bounded diagnostic
extraction of checker results and hook identity.

#### Additional fixture scope proposal — 2026-10-04

PR352 head `b240f6150` hosted run `37154044478` returned failure, but
metadata selected2/violations0/overrides0 and links/corpus/recovery passed.
The five failures are the existing Storybook shell regression's baseline
fixture: main0460795's checker also reads `.storybook/main.ts` and the private
UI `package.json`, while the test copied only package.json/vitest.config.ts.
No initial-state finding remains in this registration candidate.

Proposed additional writer is only
`tests/lib/gate/test_github_workflow_contract.py`'s existing Storybook fixture
copy loop: add those two tracked configuration files and create their parent
directories before copying. Preserve all five mutation assertions, thresholds,
checker code, workflow routing and required protection. Exact proposed patch
is staged outside the repository as `/tmp/hyhome-storybook-fixture-proposed.patch`;
the tracked test was unchanged during scope review.
Existing targeted unittest reproduced RED exit1/five failed subcases. Loading
the proposed test source from scratch with the original repository ROOT
returned GREEN exit0/one test covering all five subcases. An initial scratch
loader exited1 because its temporary file depth could not resolve ROOT;
keeping the real repository `__file__` fixes the loader without altering the
proposed test or its assertions. The exact targeted regression and normal
hosted checks must run after approved application. Independent read-only
patch review returned PASS: only fixture completeness changes, all original
negative assertions and checker semantics remain intact. The user approved the exact fixture minimum and Task1 record on 2026-10-04.
`git apply` of the reviewed patch exited0. The same targeted existing unittest
then passed exit0/one test with all five original mutation cases; Ruff check,
Ruff format --check and git diff --check each exited0. No checker or threshold
changed. The scope now includes that single fixture loop in
`tests/lib/gate/test_github_workflow_contract.py` in addition to this Task record.

The package's exact-file approval rule was satisfied by that explicit owner
response. Push the scoped fixture and record to PR352, observe the normal
hosted gate, then resume the reviewed document sequence only after green.
Rollback is a scoped revert of the fixture addition, which returns the known
missing-input failure; it is not a gate bypass or an operational rollback.

The user requested resolution of PR351's six initial-status findings after
explicitly authorizing push, PR merge and cleanup. Original implementation
and completed evidence remain on `codex/spec-0201-0205-closure` at
`451b1ec7e4c5509e088a17c9c0f33e3dab93ddd7`; no final body or frozen
archive is rewound by this document registration.

Initial preparation used `d2a5dfc79c33c412a6a9f06b9a8b49db9eb65bf7`
and six original draft bodies (five from `0f67cb297`, Task4 from `d666b6f42`).
Local metadata selected7/violations0/overrides0, links failures0 with one
pre-existing historical warning, and corpus/recovery violations0, each exit0;
independent review approved. The first counter relationship check failed
before correcting high_water and next_number together. Draft commit
`86f65973a6a762952e004994fb5e860d2b7dca8c` remains recoverable.

Authenticated PR readback then exposed concurrent protected main
`0460795abf6da9203e38f30291a8f20118c6ab88` from PR350, which already
registers Spec, Plan and Tasks1-3 as draft. No obsolete registration was
merged. The registration branch merges this latest main and preserves its
Storybook changes, navigation and SPEC high-water206/next207 exactly.
PR352 now adds only the missing original Task4 draft and this Task1 receipt.
Independent review approved the narrowed two-document diff; README and Registry
match the new main exactly. A check before finishing the main merge exited2:
allocation predecessor 0460795 did not yet precede branch HEAD. The normal
merge commit establishes that ancestry; validation must rerun afterward.
After normal main merge `21bf46fdd`, changed metadata against origin/main
0460795 selected2/violations0/overrides0, exit0. Refreshed links mode all
returned failures0/one pre-existing historical warning, exit0; corpus and
archive recovery returned violations0, exit0. `git diff --cached --check`
passed and independent review approved the exact two-document diff.
Registration document scope covers these two package documents; the approved
fixture-loop extension is recorded above. Final independent review approved
this exact three-file PR diff with zero standards/spec findings; normal hosted
checks still decide merge readiness. No runtime,
private values, validator, lifecycle registry rule or transition override changes.

Use three preliminary docs-only protected merges: finish Task4 draft
registration; Spec draft→review, Plan draft→approved and all Tasks draft→ready;
then Spec review→approved, Plan approved→active and Tasks ready→in-progress.
Merge that main into the closure branch without rewriting recovery objects.
PR351 then supplies the fourth edge and final reviewed bodies: Spec active,
Task1 blocked, Tasks2-4 completed, Plan stays active. Every merge requires
normal green protection. PR351's independent security hold remains unchanged;
this registration does not approve HOME, image pulls or service execution.
Rollback is a scoped PR revert with original sources preserved, never archive
rewriting or cancellation of already-completed work.

| Check | Result | Limit |
| --- | --- | --- |
| Historical tracked-source and official-doc comparison | READ_ONLY | n8n version/timeout mismatch and Crawl4AI later advisory confirmed at draft time; no image execution |
| Draft package: `check-document-metadata.py --mode check-changed --base-ref main` | PASS (exit 0, selected 6, violations 0) | Documents only; no service validation |
| Draft package: `check-document-links.py --mode all` | PASS (exit 0, failures 0) | One pre-existing archive provenance warning |
| Draft package: `check-document-corpus-lifecycle.py --base-ref main`; registry JSON parse; `git diff --cached --check` | PASS (each exit 0) | Draft lifecycle and syntax only |
| Current source static/synthetic checks | SOURCE_STATIC PASS; synthetic shell guard PASS / exact-image BLOCKED | n8n/source guards, OpenBao sealed readiness and LAB static checks exist; crawler egress deny, Agent renewal freshness and Cassandra auth remain blocked as stated below |
| HOME n8n DB upgrade, crawler request, OpenBao unseal or service restart | NOT_RUN | Separate exact operational approval required |

#### Supersession note 2026-11-10

On 2026-11-10 the exact-image targets at lines 1508-1509 and 1529 (n8n/runners
2.41.6, Crawl4AI 0.9.4, OpenBao 2.6.2) are superseded by the current pins:
n8n and runners 2.46.6 (`infra/07-workflow/n8n/docker-compose.yml:127,259`),
Crawl4AI 0.9.5 (`infra/08-ai/crawl4ai/docker-compose.yml:37`) and
`hy-home/openbao` 2.7.1 (`infra/03-security/openbao/docker-compose.yml:42`).
The blocker stays as recorded; earlier entries are unchanged.

### Blockers and Decisions

None: nothing was recorded here before this Task moved to the common form.

- On 2026-11-19 the owner directed that Stage 03 passages conflicting with the current implementation be deleted. Remaining Conditions no longer say the old review worktree and branches remain; only the main checkout exists. The Plan also lost the SEC01 2.7.1 OpenBao version, the 2.42.6 n8n and 1.31.4 Mailpit source selection and the retired worker branches, worktrees and SMTP duplicate target; HOME declares OpenBao 2.7.2, n8n 2.46.6 and Mailpit 1.33.0.

## Verification Evidence

### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Current Task status: in-progress | 1 | W1 | Source evidence | Task receipt | PASS | This Task, Evidence | - |
| Current Task status: blocked | 1 | W5 | Runtime handoff evidence | Task receipt | NOT_RUN | This Task, Evidence | - |
| Current Task status: blocked (2) | 2 | W2 | n8n source evidence | [RUN-0053](../../../05.operations/runbooks/08-workflows-and-automation/0053-n8n.md) | PASS | This Task, Evidence | - |
| Current Task status: blocked (3) | 2 | W5 | n8n runtime evidence | [RUN-0053](../../../05.operations/runbooks/08-workflows-and-automation/0053-n8n.md) | NOT_RUN | This Task, Evidence | - |
| Current Task status: blocked (4) | 3 | W2 | Crawl4AI evidence | [RUN-0091](../../../05.operations/runbooks/09-ai-and-search/0091-crawl4ai.md) | NOT_RUN | This Task, Evidence | - |
| Current Task status: blocked (5) | 3 | W5 | Crawl4AI runtime evidence | [RUN-0091](../../../05.operations/runbooks/09-ai-and-search/0091-crawl4ai.md) | NOT_RUN | This Task, Evidence | - |
| Current Task status: blocked (6) | 4 | W2 | OpenBao evidence | [RUN-0085](../../../05.operations/runbooks/04-security-and-secrets/0085-openbao.md) | NOT_RUN | This Task, Evidence | - |
| Current Task status: blocked (7) | 4 | W5 | External connection evidence | [POL-0079](../../../05.operations/policies/03-identity-and-access/0079-application-auth-integration.md) | NOT_RUN | This Task, Evidence | - |
| Current Task status: in-progress (2) | 8 | W1 | Prerequisite reconciliation | Plan W1; Task 0002 receipt | NOT_RUN | This Task, Evidence | - |
| Migration-only QA topology RED | 8 | W6 | Current lifecycle owner regression | `main@92e2a702f`; frozen test input `6040297d93f8` | FAIL | `/tmp/hy-home-p04-red-current-owner-topology-6040297d93f8-20261006T005359Z.log` | - |
| Current lifecycle owner GREEN | 8 | W6 | Five focused owner and reachability regressions | Frozen input `0a8c4239bc0b` | PASS | `/tmp/hy-home-p04-green-current-owner-routing-0a8c4239bc0b-20261006T005707Z.log` | Migration-only QA topology RED |
| Changed Python lint | 8 | W6 | Registered Ruff check | Three changed Python files at `0a8c4239bc0b` | PASS | `/tmp/hy-home-p04-ruff-check-0a8c4239bc0b-20261006T005823Z.log` | - |
| Changed Python format | 8 | W6 | Registered Ruff format check | Three changed Python files at `0a8c4239bc0b` | PASS | `/tmp/hy-home-p04-ruff-format-check-0a8c4239bc0b-20261006T005828Z.log` | - |
| Scoped package documents | 8 | W6 | Metadata, tables, projection, lifecycle baseline, links, and style | Three changed SPEC-0204 documents at `f12428a7a111` | PASS | `/tmp/hy-home-p04-scoped-docs-status-comparison-f12428a7a111-20261006T010309Z.json` | - |
| Preservation boundary | 8 | W6 | Protected files, worktrees, and npm acceptance preservation | Frozen input `a0afd2f8ec58`; 508 protected files and four worktrees | PASS | `/tmp/hy-home-p04-preservation-result.json` | - |
| Changed-profile selection | 8 | W6 | Public gate explanation | Frozen input `a0afd2f8ec58`; six suites, 35 unique invocations, 13 wrapper entrypoints | PASS | `/tmp/hy-home-p04-selected-plan.json` | - |
| Required public changed gate | 8 | W6 | `run-ci-gate.py --profile changed` | Frozen input `a0afd2f8ec58` | FAIL | `/tmp/hy-home-p04-public-changed-gate-a0afd2f8ec58-20261006T010454Z.log` | - |
| Fail-fast remainder | 8 | W6 | 22 selected leaves after document-governance library failure | Frozen input `a0afd2f8ec58` | NOT_RUN | Same public gate receipt | - |
| Independent content review | 8 | W6 | Exact diff and contract review | Diff digest prefix `47bca1cdc`; frozen input `a0afd2f8ec58` | PASS | Final read-only review receipt | Required public changed gate |
| Blocked Task receipt | 8 | W6 | Minimum metadata, lifecycle, table, link, and style check | Task failure receipt `f67f2523f5f3` | PASS | `/tmp/hy-home-p04-blocked-task-receipt-f67f2523f5f3-20261006T013107Z.json` | - |
| P03 identity prerequisite | 8 | W6 | Protected SPEC-0210 integration and main readback | PR365; merge/main `2615b1b5d7329300f97aa0a5070a3588ec90ab69`; identity 210/211 | PASS | Run 37403570464; job 112076053221; this Task, Work Log | - |
| P04 completion rebase | 8 | W6 | Frozen eight-path patch application and overlap preservation | New main `2615b1b5d7329300f97aa0a5070a3588ec90ab69`; original diff `9b977764f499...` | PASS | `/tmp/hy-home-p04-final-blocked.json`; this Task, Work Log | - |
| Resumed focused validation | 8 | W6 | Five current-owner and reachability regressions | Completion input `4bd071f86362` | PASS | `/tmp/hy-home-p04-completion-green-current-owner-routing-4bd071f86362-20261006T024144Z.log` | - |
| Resumed Ruff identity | 8 | W6 | Changed Python, Ruff configuration, and pinned Ruff 0.15.12 input identity | Seven non-Task payloads on new completion base | PASS | `/tmp/hy-home-p04-completion-patch-and-ruff-identity.json` | - |
| Resumed public changed gate | 8 | W6 | `run-ci-gate.py --profile changed` | Completion input `fa816d68fc14` | FAIL | `/tmp/hy-home-p04-completion-public-changed-gate-fa816d68fc14-20261006T024536Z.log` | - |
| Resumed fail-fast remainder | 8 | W6 | 23 selected leaves after metadata aggregate error | Completion input `fa816d68fc14` | NOT_RUN | Same public gate receipt | - |
| Metadata fixture coherence repair | 8 | W6 | Remove live owner-Task copy loop; retain synthetic SPEC-0210 contract | Repaired input `3863437ac1c1` | PASS | `/tmp/hy-home-p04-completion-repair-focused-green-3863437ac1c1-20261006T030605Z.json` | Resumed public changed gate |
| Repair Python lint | 8 | W6 | Registered Ruff check | Changed `test_reference.py` at `3863437ac1c1` | PASS | `/tmp/hy-home-p04-completion-repair-ruff-check-3863437ac1c1-20261006T030606Z.log` | - |
| Repair Python format | 8 | W6 | Registered Ruff format check | Changed `test_reference.py` at `3863437ac1c1` | PASS | `/tmp/hy-home-p04-completion-repair-ruff-format-3863437ac1c1-20261006T030606Z.log` | - |
| Repaired scoped documents | 8 | W6 | Metadata, body, lifecycle, links, and style | Three changed package documents at `3863437ac1c1` | PASS | `/tmp/hy-home-p04-completion-repair-scoped-docs-3863437ac1c1-20261006T030606Z.json` | - |
| Repaired preservation boundary | 8 | W6 | Protected files, old worktrees, npm acceptance, and Registry preservation | 511 protected files and five older worktrees | PASS | `/tmp/hy-home-p04-completion-repair-preservation.json` | - |
| Final public retry completed prefix | 8 | W6 | First 14 of 35 selected invocations | Frozen input `aa54dda9b14b`; metadata 139, library 672, operations catalog PASS | PASS | `/tmp/hy-home-p04-completion-retry-public-changed-gate-aa54dda9b14b-20261006T031128Z.log` | - |
| Final public retry | 8 | W6 | `leaf.supply-chain-fixture-policy` | Frozen input `aa54dda9b14b`; 239 tests | FAIL | Same public gate receipt | - |
| Final retry fail-fast remainder | 8 | W6 | 20 selected invocations after supply-chain fixture failure | Frozen input `aa54dda9b14b` | NOT_RUN | Same public gate receipt | - |
| Final blocked Task receipt | 8 | W6 | Minimum metadata, lifecycle, table, link, and style check | Blocked input `142ce3e8e6fa` | PASS | `/tmp/hy-home-p04-completion-final-blocked-task-receipt-142ce3e8e6fa-20261006T034354Z.json` | Final public retry |
| PostgreSQL timeout fixture correction | 8 | W6 | Add one source terminal-state stub to the timeout fixture | Corrected input `1dbf42ddd2c1` | PASS | `/tmp/hy-home-p04-completion-timeout-focused-green-1dbf42ddd2c1-20261006T040451Z.json` | - |
| Timeout fixture lint | 8 | W6 | Registered Ruff check | Tenth Python path at `1dbf42ddd2c1` | PASS | `/tmp/hy-home-p04-completion-timeout-ruff-check-1dbf42ddd2c1-20261006T040453Z.json` | - |
| Timeout fixture format | 8 | W6 | Registered Ruff format check | Tenth Python path at `1dbf42ddd2c1` | PASS | `/tmp/hy-home-p04-completion-timeout-ruff-format-1dbf42ddd2c1-20261006T040445Z.json` | - |
| Timeout scoped documents | 8 | W6 | Metadata, body, lifecycle/projection, links, and style | Three changed package documents at `1dbf42ddd2c1` | PASS | `/tmp/hy-home-p04-completion-timeout-scoped-docs-1dbf42ddd2c1-20261006T040454Z.json` | - |
| Timeout preservation boundary | 8 | W6 | Protected files, old worktrees, production PG, npm, and Registry preservation | 511 protected files and five older worktrees | PASS | `/tmp/hy-home-p04-completion-timeout-preservation.json` | - |
| Authorized final revalidation | 8 | W6 | Focused checks and all 35 public changed-gate invocations | Final input `8862a1fe1a9a`; diff `1af06c52ba94...` | PASS | `/tmp/hy-home-p04-completion-timeout-repair-public-changed-gate-8862a1fe1a9a-20261006T040638Z.log` | - |
| Resumed independent review | 8 | W6 | Exact diff and public receipt review | Final input `8862a1fe1a9a` | PASS | Independent read-only reviewer verdict; this Task, Work Log | - |
| W6 bounded implementation acceptance | 8 | W6 | Current-owner migration QA retirement and regression compatibility | Final input `8862a1fe1a9a` | PASS | Accepted W6 evidence rows; this Task, Work Log | - |
| W6 protected integration | 8 | W6 | Commit, required hosted checks, protected merge, and main readback | New completion worktree input | NOT_RUN | Pending protected-delivery receipts | - |
| W7 owner authorization | 8 | W7 | Remove hosted PR QA for this locally accepted P01-P04 delivery | `main@83e7e41ff958697e0ca2e43015b1355aed9f12db`; exact 17-file writer ledger | PASS | This Task, Authorized W7 Hosted PR QA Removal | - |
| W7 ruleset target authorization | 8 | W7 | Reconcile tracked desired required-status set after automatic approval rejection | Scoped owner reply `call_zxm7E0UhP66DmpjylLVVbxJS`; actual remote settings unchanged | PASS | This Task, Authorized W7 Hosted PR QA Removal | - |
| W7 hosted PR QA removal RED | 8 | W7 | YAML and typed-manifest absence regression | Test-first input `81855a247b7a` on `main@83e7e41ff958697e0ca2e43015b1355aed9f12db` | FAIL | `/tmp/hy-home-p04-w7-red-81855a247b7a-20261006T070646Z.json` and adjacent log | - |
| W7 initial focused GREEN | 8 | W7 | Fifteen hosted-PR-removal workflow regressions | Frozen 17-file input `ec304de0ca60` | PASS | `/tmp/hy-home-p04-w7-focused-green-ec304de0ca60-20261006T071711Z.json` and adjacent log | W7 hosted PR QA removal RED |
| W7 hosted full runtime threshold | 8 | W7 | Completed job durations exceed owner 10-minute removal threshold | Runs 33915640218, 33901763378, 33899635117, 36848287186; metadata only | PASS | `/tmp/hy-home-p04-w7-hosted-job-cost-evidence.json`; this Task, Work Log | - |
| W7 hosted-public consumer retirement authorization | 8 | W7 | Remove dead hosted projection/bootstrap/provider consumers while preserving local public contracts | Scoped owner reply `call_XXC1ucG63DvWN1tfy8Ba5yct`; exact four-file patch `57d8bbff...`; 19-file ledger | PASS | This Task, Authorized W7 Hosted PR QA Removal | - |
| W7 extended hosted validation removal RED | 8 | W7 | YAML and typed-manifest absence of PR/manual triggers and changed/full jobs | Extended test-first input `24da633cec6f` | FAIL | `/tmp/hy-home-p04-w7-extended-red-24da633cec6f-20261006T072557Z.json` and adjacent log | - |
| W7 preliminary focused regressions | 8 | W7 | Eighteen modified workflow, checker, local-profile, and routing regressions | Exact 19-file input `fb89793bb1fa` | PASS | `/tmp/hy-home-p04-w7-final-focused-green-fb89793bb1fa-20261006T075207Z.json` and adjacent log | W7 extended hosted validation removal RED |
| W7 preliminary Python static checks | 8 | W7 | Registered Ruff check and format check for five changed Python files | Exact 19-file input `fb89793bb1fa` | PASS | `/tmp/hy-home-p04-w7-final-ruff-check-fb89793bb1fa-20261006T075225Z.json`; `/tmp/hy-home-p04-w7-final-ruff-format-fb89793bb1fa-20261006T075227Z.json` | - |
| W7 preliminary YAML style | 8 | W7 | Registered yamllint for workflow and typed contract | Exact 19-file input `fb89793bb1fa` | PASS | `/tmp/hy-home-p04-w7-final-yamllint-fb89793bb1fa-20261006T075224Z.json` and adjacent log | - |
| W7 preliminary workflow syntax | 8 | W7 | Registered actionlint | Exact 19-file input `fb89793bb1fa`; unused checkout anchor | FAIL | `/tmp/hy-home-p04-w7-final-actionlint-fb89793bb1fa-20261006T075226Z.json` and adjacent log | - |
| W7 final public completed prefix | 8 | W7 | First 24 of 35 selected changed-profile invocations | Corrected exact 19-file input `dc3808a0a531` | PASS | `/tmp/hy-home-p04-w7-final-public-changed-dc3808a0a531-20261006T075733Z.json` and adjacent log | W7 preliminary workflow syntax |
| W7 final public manifest ownership | 8 | W7 | `leaf.local-script-manifest` consumer proof | Corrected exact 19-file input `dc3808a0a531`; three stale workflow consumers | FAIL | Same final public gate receipt | - |
| W7 final public fail-fast remainder | 8 | W7 | Ten selected invocations after manifest failure | Corrected exact 19-file input `dc3808a0a531` | NOT_RUN | Same final public gate receipt | - |
| W7 failed-input Task receipt | 8 | W7 | Task metadata, lifecycle, tables, links, and style | Failed-gate Task input `a2929bdac55f` | PASS | `/tmp/hy-home-p04-w7-failed-final-task-receipt-a2929bdac55f-20261006T084054Z.json` and adjacent log | W7 final public manifest ownership |
| W7 manifest-consumer repair authorization | 8 | W7 | Reconcile exactly three stale consumer links and permit one public revalidation | Scoped owner reply `call_hZa0lqbBd68AX6p0UzKqXPYG`; one-file patch `1a3f14b2...`; 20-file ledger | PASS | This Task, Authorized W7 Hosted PR QA Removal | - |
| W7 pre-public authority review | 8 | W7 | Current GitHub, QA, verification-matrix, and delivery-risk authority prose | Authorized 20-file input before final public retry | FAIL | Independent read-only policy review; this Task, Work Log | - |
| W7 authority prose correction | 8 | W7 | Align current candidate and remote-observation ownership without changing executable contracts | Corrected authorized 20-file input | NOT_RUN | Pending scoped document checks and policy re-review | - |
| W7 final policy re-review | 8 | W7 | Exact current-authority prose and pending Task state | Frozen exact 20-file input `806122eaddc9` | PASS | Independent read-only policy reviewer verdict; this Task, Work Log | W7 pre-public authority review |
| W7 authorized public retry completed prefix | 8 | W7 | First 29 of 35 selected changed-profile invocations | Frozen exact 20-file input `806122eaddc9` | PASS | `/tmp/hy-home-p04-w7-authorized-public-retry-806122eaddc9-20261006T085817Z.json` and adjacent log | - |
| W7 authorized public retry manifest ownership | 8 | W7 | `leaf.local-script-manifest` consumer proof | Frozen exact 20-file input `806122eaddc9` | PASS | `/tmp/hy-home-p04-w7-authorized-public-retry-806122eaddc9-20261006T085817Z.json` and adjacent log | - |
| W7 authorized public retry workflow regression | 8 | W7 | GitHub workflow-contract regression suite | Frozen exact 20-file input `806122eaddc9`; one test/two stale fixture subtests | FAIL | Same authorized public retry receipt | - |
| W7 authorized public retry fail-fast remainder | 8 | W7 | Five selected invocations after workflow regression failure | Frozen exact 20-file input `806122eaddc9` | NOT_RUN | Same authorized public retry receipt | - |
| W7 YAML trigger fixture repair authorization | 8 | W7 | Remove only the retired PR/manual literals and permit one new public gate | Explicit owner approval; exact one-file patch `34ba642a...` | PASS | This Task, Authorized W7 Hosted PR QA Removal | W7 authorized public retry workflow regression |
| W7 YAML trigger fixture repair | 8 | W7 | Preserve current push trigger and both ambiguity rejection cases | Authorized exact 20-file input after four-literal removal | NOT_RUN | Pending focused/static checks and review | - |
| W7 trigger fixture focused regression | 8 | W7 | Both YAML trigger ambiguity cases | Exact 20-file input `89f32b45b332` | PASS | `/tmp/hy-home-p04-w7-trigger-fixture-focused-green-89f32b45b332-20261006T094334Z.json` and adjacent log | - |
| W7 trigger fixture Ruff check | 8 | W7 | Registered Python lint | Exact 20-file input `89f32b45b332` | PASS | `/tmp/hy-home-p04-w7-trigger-fixture-ruff-check-89f32b45b332-20261006T094337Z.json` and adjacent log | - |
| W7 trigger fixture Ruff format | 8 | W7 | Registered Python format check | Exact 20-file input `89f32b45b332`; formatter would collapse `matching_trigger` | FAIL | `/tmp/hy-home-p04-w7-trigger-fixture-ruff-format-89f32b45b332-20261006T094336Z.json` and adjacent log | - |
| W7 trigger fixture Task receipt | 8 | W7 | Task metadata, lifecycle, tables, links, and style | Exact 20-file input `89f32b45b332` | PASS | `/tmp/hy-home-p04-w7-trigger-fixture-resume-task-min-89f32b45b332-20261006T094336Z.json` and adjacent log | W7 trigger fixture Ruff format |
| W7 planner-claim review | 8 | W7 | Tech-stack drift leaf planner-context claim | Existing 20-file input plus unowned test observation | FAIL | Independent read-only reviewer finding; this Task, Work Log | - |
| W7 final test-normalization authorization | 8 | W7 | Apply formatter-owned trigger form and conditional planner wording; permit one unused public gate | Scoped owner reply `call_R8Fadrawp2KbYztGyEyP4Fo8`; exact patch `86e1b3ba...`; 21-file ledger | PASS | This Task, Authorized W7 Hosted PR QA Removal | W7 planner-claim review |
| W7 final test normalization | 8 | W7 | Preserve ambiguity behavior and tech-stack planner assertion | Authorized exact 21-file input | NOT_RUN | Pending focused/static checks and review | - |
| W7 final21 focused and static checks | 8 | W7 | Trigger ambiguity, planner assertion, Ruff check/format, and Task minimum | Frozen exact 21-file input `3c8cfd803673` | PASS | `/tmp/hy-home-p04-w7-final21-focused-green-3c8cfd803673-20261006T095225Z.json`; adjacent Ruff and Task receipts | - |
| W7 final21 pre-public review | 8 | W7 | Exact diff, policy boundary, and pending Task state | Frozen exact 21-file input `3c8cfd803673` | PASS | Independent read-only policy reviewer verdict; this Task, Work Log | - |
| W7 final21 public completed prefix | 8 | W7 | First 12 of 35 selected changed-profile invocations | Frozen exact 21-file input `3c8cfd803673` | PASS | `/tmp/hy-home-p04-w7-final21-authorized-public-3c8cfd803673-20261006T095652Z.json` and adjacent log | - |
| W7 final21 document library regression | 8 | W7 | 672 document-governance library tests | Frozen exact 21-file input `3c8cfd803673`; one existing symlink fixture failed | FAIL | Same final21 public receipt | - |
| W7 final21 fixture diagnosis | 8 | W7 | Read-only ordering analysis of the final-file symlink fixture | Patch `495c4fde...` proposed but not applied; production unchanged | PASS | Independent read-only code reviewer verdict; this Task, Work Log | W7 final21 document library regression |
| W7 final21 fail-fast remainder | 8 | W7 | Twenty-two selected invocations after library failure | Frozen exact 21-file input `3c8cfd803673` | NOT_RUN | Same final21 public receipt | - |
| W7 fixture-order repair authorization | 8 | W7 | Move only observational stat after symlink mutation and permit one new public gate | Scoped owner reply `call_2CVGkq3cmFlcrRLLjol2gKxa`; exact patch `495c4fde...`; 22-file ledger | PASS | This Task, Authorized W7 Hosted PR QA Removal | - |
| W7 fixture-order repair | 8 | W7 | Preserve every case and assertion while observing post-mutation metadata | Frozen exact 22-file input `7634eded9a5e`; prior Task blob `60f1dde...` | PASS | `/tmp/hy-home-p04-w7-final22-focused-green-7634eded9a5e-20261006T103351Z.json` and adjacent log | - |
| W7 fixture-order static checks | 8 | W7 | Registered Ruff check and format check | Frozen exact 22-file input `7634eded9a5e`; prior Task blob `60f1dde...` | PASS | `/tmp/hy-home-p04-w7-final22-ruff-check-7634eded9a5e-20261006T103351Z.json`; `/tmp/hy-home-p04-w7-final22-ruff-format-7634eded9a5e-20261006T103346Z.json` | - |
| W7 fixture-order prior Task minimum | 8 | W7 | Task metadata, lifecycle, table, link, and style checks | Prior Task blob `60f1dde...` in frozen exact 22-file input `7634eded9a5e` | PASS | `/tmp/hy-home-p04-w7-final22-resume-task-min-7634eded9a5e-20261006T103347Z.json` | - |
| W7 fixture-order canonical explanation | 8 | W7 | Final changed-profile prerequisite and selection explanation | Frozen exact 22-file input `7634eded9a5e`; prior Task blob `60f1dde...` | PASS | `/tmp/hy-home-p04-w7-final22-explain-7634eded9a5e-20261006T103521Z.json` | - |
| W7 fixture-order pre-public code review | 8 | W7 | Exact source and test change | Frozen exact 22-file input `7634eded9a5e`; prior Task blob `60f1dde...` | PASS | Independent read-only code review, zero findings; this Task, Work Log | - |
| W7 fixture-order record reconciliation | 8 | W7 | Replace stale pending-check wording with observed receipts | Frozen exact 22-file input `78f1eea0323f` | PASS | Independent receipt-only policy confirmation, zero findings; this Task, Work Log | - |
| W7 final22 public changed gate | 8 | W7 | All 35 unique selected invocations, including metadata 139, library 672, supply-chain fixture policy 239, workflow contract 39, structural Compose, and isolated Conftest | Frozen exact 22-file input `78f1eea0323f` | PASS | `/tmp/hy-home-p04-w7-final22-authorized-public-78f1eea0323f-20261006T104209Z.json` and adjacent log | - |
| W7 optional and external observations | 8 | W7 | Optional runtime skips, HOME, hosted, deployment, recovery, and historical links | Frozen exact 22-file input `78f1eea0323f` | NOT_RUN | Registered skips retained; 2,870 historical links remain `UNVERIFIED`; no external runtime receipt | - |
| W7 bounded implementation | 8 | W7 | Workflow, typed contract, checker, projections, guidance, validation, and review | Frozen exact 22-file input `78f1eea0323f` | PASS | Focused/static receipts, independent zero-finding reviews, and final22 public changed-gate receipt | - |
| W7 final Task receipt | 8 | W7 | Minimum checks and final receipt-only review after bounded acceptance recording | This last Task delta | NOT_RUN | External follow-up after this recording cutoff; no self-result rewrite | - |
| W7 direct delivery | 8 | W7 | Commit, push, direct `origin/main` integration, and main readback | Authorized locally accepted input | NOT_RUN | Pending delivery receipts | - |

### Resolution Links

None: nothing was recorded here before this Task moved to the common form.

## Acceptance Decision

### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision |
| --- | --- | --- | --- |
| 1 | pending | - | - |
| 2 | pending | - | - |
| 3 | pending | - | - |
| 4 | pending | - | - |
| 5 | pending | - | - |
| 8 | pending | - | - |

### Remaining Conditions

| Acceptance criterion | Acceptance | Evidence |
| --- | --- | --- |
| 1 | pending | The runtime evidence remains unavailable. |
| 2 | pending | Exact-image and Code-task runtime evidence remains unavailable. |
| 3 | pending | Crawl4AI egress-deny runtime evidence remains unavailable. |
| 4 | pending | Agent-renewal freshness and route acceptance remain unavailable. |
| 8 | pending | W1 source checks and review remain pending; Task 0002 retains its historical W5 receipt. The three gate failures remain historical; their bounded corrections, all 35 final local invocations, and independent review pass. W6 and bounded W7 local implementation are accepted, while direct delivery and the broader runtime criterion remain pending. |

Independent source/security review returned PASS for the approved source and document reconciliation recorded below. Runtime and HOME conditions remain pending unless explicitly marked by later exact operational evidence.

#### Commit Ledger

Prompt 04 source reconciliation merged through PR359 at `467bd644b071f9dfa02ca1af2d622502c3445d28`; completion receipts merged through PR360 at `ebeb83521c768fedc620380b0c2e92db10a6fcdc`. Earlier “No Prompt 04 commit” wording is historical for the draft phase. This receipt authorizes no HOME operation, restore, image pull, authentication change or private read.

#### Rulings

Do not shrink main runners without path evidence. Do not use a generic `_FILE`
assumption for `n8nio/runners`; verify its entrypoint first. If the pinned
runner lacks a safe supported file-consumption path, stop and amend this Task
with the exact wrapper/Dockerfile path before writing one. Existing LAB
Cassandra work is a verification item, not a repeat implementation.

#### Approved combined protected delivery

The owner authorized commit, push and protected main integration for the
listed SPEC backlog. Read-only policy review found no per-Task PR requirement.
PR #354 carries independently approved changes through ordinary merge commits:
its review-edge head 05a06902af7bd6a3a2f467f2bccdd6600525f2b6,
PR #353 head 14d890700085a38e6c62d0bd2f4cbd008bc18daa, and corrected
PR #355 head 61f0a5c2354a84db77c10a8c809f6070f4f1ac24. All original source
and recovery objects remain ancestors; no rebase, squash or history rewrite.
The observed protected base is bf4b84edffcd8a8ec4a7da27c4b02dbdee9017bd.

The bounded diff contains seventeen files: six SPEC-0204 documents, eight
SPEC-0182/0193 and current-inventory documents, two existing Airflow/Prometheus
configurations, and one SPEC-0206 delivery Task. Each original Task owns its
criteria and evidence. SPEC-0204 advances only Spec draft to review, Plan to
approved and Tasks to ready; subsequent approved/active edges remain separate.
This delivery adds no Prompt 04 runtime execution or new source implementation.

Before-state checks on the constituent heads passed: changed metadata selected
six, eight and one documents respectively, with zero violations/overrides.
PR #353 operations catalog, five ObservabilityDashboardContractTests and public
workflow-airflow Compose render each exited 0; traceability exited 0 and
alignment retained only the existing archive legacy warning. Independent review
passed all constituent diffs after the single SPEC-0206 historical-wording
correction. These receipts do not substitute for aggregate-head checks or CI.

The next command classes are focused aggregate validation, independent review,
feature-branch push, comprehensive PR summary and normal protected merge after
required checks pass. Read-back protection requires strict validation-changed,
zero approving reviews and no enforced CODEOWNER review. No direct main push,
bypass, new risk acceptance or HOME action is authorized by this combination.
After merge, verify the constituent heads are protected-main ancestors before
reporting their delivery; do not infer a separate PR close or branch deletion.
Recovery is a reviewed follow-up correction or scoped revert preserving original
history. Main synchronization is fast-forward only; other workers' state stays
untouched. Aggregate required CI and protected delivery remain pending.

Aggregate local verification on bc7016a9e7259d5f5cd609a9ab2273a275566481
plus this Task receipt: check-document-metadata.py --mode check-changed
--base-ref origin/main selected 15 documents, zero violations/overrides,
exit 0. check-operations-catalog.py passed (exit 0). The five existing
ObservabilityDashboardContractTests passed (exit 0). docker compose --env-file
.env.example --profile workflow-airflow config --quiet passed (exit 0), without
service execution. MarkdownCLI 0.22.1 and git diff --check origin/main passed
(exit 0). git merge-base --is-ancestor for each of the three constituent heads
against HEAD exited 0. Independent exact aggregate review returned PASS,
conditional on recording these completed checks; this paragraph closes that
condition. Final receipt metadata/Markdown checks and required hosted CI still
remain separate from these prior results. No new runtime evidence is claimed.

Task source approval, image/digest acceptance, synthetic container preflight,
HOME version upgrade, management DB/encryption-key backup, real credential
handling and all service operations remain separate.

Protected delivery continuation, 2026-10-04. PR356 merged as
bf4b84edffcd8a8ec4a7da27c4b02dbdee9017bd after required run37174055840
passed. Its merged main-security and channel-tag run37175100677 passed.
PR354 aggregate head5821e257324815acfd2cf08b1bf4c277f5e7546d passed required
run37176029838 and merged as7209cde8b0a2bb18e9d2b7779fca29bb4528844b;
main-security/channel run37176771913 passed. PR353 and PR355 were automatically
reported MERGED and their original heads were verified as main ancestors.
Four independently reviewed clean owned temporary worktrees were removed.
By 2026-11-19 no worktree other than the main checkout remains.

PR357 delivered only Spec review to approved as
0e792cdff4e13b17af0e514b5519c56c501f04d8, after required run37176990885
and CodeQL passed on dab35a5a2886fddf845e6f7e5b54b27fe950cbdb. The user’s
existing design, written Spec, Plan and execution approvals continue to govern.
This next edge advances Spec/Plan approved to active and ready Tasks to
in-progress without source, runtime or private-state implementation. Source
closure and eligible packet preservation require a fresh exact writer ledger,
actual protected base, focused validation and separate required hosted delivery.
These observed receipts replace previous pending delivery descriptions only;
no historical failure is converted to PASS and no HOME proof is inferred.

#### Source reintegration and historical acceptance transfer — 2026-10-04

Normal merge `2de9cd69ad6e2b04d11202ba8f98a0a09f7f9ccb` retains closure
`451b1ec7e4c5509e088a17c9c0f33e3dab93ddd7` source commits and frozen records. Task1 source receipt at `a51014aab597cd95bf5db19f00348e1d487ce642`
records n8n2.41.6 matching server/runners, timeout and selected-secret guards;
Crawl4AI0.9.4 security pin; OpenBao2.6.2 sealed readiness; Cassandra LAB render.
Historical 58 static/shell tests and public Compose renders exited0; this is
not a new container or HOME acceptance. Fresh combined source checks follow.
Criteria1/8 map W1/W5 to current source/projections/review; criterion2 maps W2
to n8n sources and GDE/POL/RUN0053; criterion3 maps W2 to Crawl4AI0091/Cassandra
LAB; criterion4 maps W2 to OpenBao0085. Exact-image Code-secret denial, crawler
host/LAN/metadata egress, Agent renewal/freshness and Cassandra auth/data remain
NOT_RUN. Closure's BLOCKED_IMAGE_NOT_AVAILABLE finding is historical; no pull,
image-cache or runtime preflight was repeated here. Existing private-file
move/parity receipts in Task4 remain historical; no new private inspection.

The newer SPEC0205 bounded audit, prepare hook and compatibility registrations
were actually delivered by PR356; canonical policy/contract/adapter owners keep
the exact GHSA path, expiry and fail-closed checks. Frozen completed0205 proves
dependency refresh only. The four current packets are preserved raw through
typed receipts; superseded records are historical input, not runtime authority.

Historical protected QA remains: workflow/secret/gate153 PASS; runtime/project/quality/version118 PASS; DB/Valkey/Influx/LAB35 PASS; baseline94 PASS (21 optional Docker skips); SurfaceOwnership11 PASS; exact backup failure harness1 PASS after check=False. All commands used `python3 -m unittest` with named registered modules; exit0.
Ruff0.15.12 changed21 lint/format (AST-equal formatting/import cleanup), loop binding fixture11 PASS, shell/root render and workflow/version/catalog exited0. Inventory boundary-wrapper failure was corrected; capture POSIX-mode preflight rejected harmless umask, then Git mode/blob/member check was corrected and reviewed. Authored Markdown52, corpus/archive341 and changed metadata77 passed:0 violations, exit0.
Latest fresh source check: 24 tests across four unittest modules/classes passed for RuntimeCompatibility, ObservabilityDashboard, BackupContract and RouteAuth; n8n/Crawl4AI root public render, LAB Cassandra render and version92 check each exited0; no Docker exec/run occurred. Links0 failures/1 legacy warning; prior7 routing/pin findings corrected. PR359 delivery `467bd644b071f9dfa02ca1af2d622502c3445d28` required CI run37180461557 PASS; parity `exit0, files_changed=0, values=preserved, secret_files=untouched`. PR360 completion receipts merged as `ebeb83521c768fedc620380b0c2e92db10a6fcdc`.
Final current preflight reconciliation, 2026-10-04: default local Unix socket inspection found only cached `openbao/openbao:2.6.2` image ID `11fd73a2102cda9c55d5d881a8c3210303146a7ec1e8ac76f526e175c6d24641`; exact declared `hyhome/n8n:2.41.6-local`, `n8nio/runners:2.41.6`, `unclecode/crawl4ai:0.9.4` and `cassandra:5.0.9` were missing from cache. No image pull, container run, HOME start, restore, authentication change, private read or secret issue was performed.
Remaining genuine source/runtime gaps are crawler private/link-local/metadata egress-deny runtime enforcement, OpenBao Agent renewal and rendered secret freshness, and Cassandra authentication absent by explicit LAB contract, not merely unobserved.

#### Approved current source reconciliation — 2026-10-04

The owner approved the four-package plan, commit/push/protected merge and eligible branch cleanup. Exact writers are this Task, this package Plan, and existing `tests/validation/test_service_runtime_compatibility.py`; the latter tests Crawl4AI missing/empty/15-character rejection, 16-character acceptance and output/argv non-disclosure using the actual Compose command with synthetic files and a stub launcher. No production command, image or secret reference changes. A minimum-length-guard mutation must be rejected; existing n8n/OpenBao/LAB guards are reused. Baseline runtime module 6 PASS/exit0; minimum-length-guard mutation RED rejected 2 invalid inputs/exit1; current module 7 PASS/exit0 and combined runtime/observability/backup/route suite 25 PASS/exit0. Pinned Ruff0.15.12 lint/format and diff checks exit0. Independent test/security and source/lifecycle reviews PASS. Changed metadata14/corpus/archive recovery/links (one legacy provenance warning)/Markdown14/diff gates exited0; final receipt/parent checks are repeated before commit. Container/HOME/restore/migration remain NOT_RUN.
SPEC-0206 source/static completion and archival are separately approved; its HOME TLS/OIDC/session and remote-MCP follow-ups remain with POL/RUN-0101. This replaces the earlier current package-blocker interpretation, not historical failures or execution receipts. Rollback is a scoped source/doc revert, never frozen-archive rewriting.

Protected completion PR361 merged as `275d708ab797e0c86a30508351666482ebc04907`: required CI run37186133788, CodeQL and GitGuardian PASS; main-security/channel run37187599350 PASS. Approved archive writers are the exact seven source deletions/raw copies for completed0193 (3 members) and completed0206 (4), `docs/03.specs/README.md`, `docs/98.archive/retention-catalog.md` and this receipt. Independent pre-unlink review verified source Git blobs/modes/member sets and unchanged existing catalog rows; catalog records that protected source SHA. Current consumers were promoted by PR361 to Stage05; frozen bodies remain unchanged. Empty source directories caused an initial lifecycle/metadata failure and were removed with exact rmdir; final gates follow in the archive PR. Links PASS/exit0 with the existing 2870 legacy-source warning; no operational authority, HOME action, image pull, secret change, restore or migration is granted by capture.
Final archive pre-commit acceptance: metadata3 violations0, corpus violations0/preserved348, links failures0/one existing warning, authored Markdown3 and diff checks all exit0; independent final cutover/raw-object review PASS. Required archive PR CI remains a separate delivery gate.

## Handoff

### Promotion Receipt

None: nothing was recorded here before this Task moved to the common form.

### Next Owner

None: nothing was recorded here before this Task moved to the common form.
