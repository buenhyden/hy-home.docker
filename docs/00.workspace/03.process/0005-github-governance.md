---
title: "GitHub Governance Policy"
version: "3.1.2"
type: "governance/workspace-process-policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-PRC-0005"
---

# GitHub Governance Policy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

#### Objective

Normative policy baseline aligning agent behavior with GitHub repository operations.
A stricter rule in another canonical governance owner prevails over this document.

#### Authority

This policy is the canonical owner of repository protection, pull requests, hosted workflows, and remote actions under [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence).

#### Applies To

Repository protection, pull requests, hosted workflows, and separately authorized remote actions.

#### Exclusions

None: this document states no exclusion.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 규범 규칙 표 (Rule ID · 조건 · 요구사항 · 강제 수단 · 증거)

##### Rules

###### Requirements
<!-- core-payload-level:4 -->

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| GITHUB-GOVERNANCE-R1 | Always | Required: treat `main` as a protected branch with no direct pushes, no force pushes and no bypass of required checks, even where GitHub does not fully enforce it | none | none |
| GITHUB-GOVERNANCE-R2 | Always | Forbidden: treating this agent behavior contract as evidence of applied GitHub settings | none | none |
| GITHUB-GOVERNANCE-R3 | Always | Required: report remote control-plane state as `unverified` until it is authenticated and read back for the named repository | none | none |
| GITHUB-GOVERNANCE-R4 | Claiming remote enforcement | Required: authenticate and read back remote branch protection and ruleset state first | none | dated authenticated read-backs in `.github/rulesets/main-protection.md` |
| GITHUB-GOVERNANCE-R5 | Always | Forbidden: treating tracked files as proof of applied control-plane state | none | none |
| GITHUB-GOVERNANCE-R6 | Remote enforcement absent or unknown | Required: follow protected-branch discipline locally and report remote enforcement as blocked or unverified | none | none |
| GITHUB-GOVERNANCE-R7 | Always | Required: treat the required status checks listed in `.github/rulesets/main-protection.md` as the local desired contract | none | none |
| GITHUB-GOVERNANCE-R8 | Declaring a PR ready to merge | Required: verify remote checks separately or explicitly report that remote verification is unavailable | none | none |
| GITHUB-GOVERNANCE-R9 | CODEOWNERS-triggered review | Required: read the enforced protection state rather than assume it | none | none |
| GITHUB-GOVERNANCE-R10 | `require_code_owner_reviews` enabled | Required: obtain an owned path's review before merge | none | none |
| GITHUB-GOVERNANCE-R11 | `require_code_owner_reviews` disabled | Required: treat `.github/CODEOWNERS` as the ownership and review-routing record, not a merge gate | none | none |
| GITHUB-GOVERNANCE-R12 | CODEOWNERS-triggered review | Required: report which of the enabled or disabled states applies | none | none |
| GITHUB-GOVERNANCE-R13 | Always | Forbidden: recording a review that protection did not require and no person gave | none | none |
| GITHUB-GOVERNANCE-R14 | Always | Required: keep approval, evidence and lifecycle state in the current Task; Issues provide intake, coordination and branch links | none | none |
| GITHUB-GOVERNANCE-R15 | Issue closed by hand or by a closing keyword | Forbidden: treating it as a Task transition or an acceptance record | none | none |
| GITHUB-GOVERNANCE-R16 | Adding a GitHub Project or an automation permission for it | Required: owner approval naming it | none | none |
| GITHUB-GOVERNANCE-R17 | A GitHub Project exists | Forbidden: treating its fields as Task execution authority; they stay coordination data | none | none |
| GITHUB-GOVERNANCE-R18 | Issue intake | Required: keep Issue intake and priority plus Spec/Task links | none | none |
| GITHUB-GOVERNANCE-R19 | Issue intake | Forbidden: copying Spec/Task full bodies or bidirectional state synchronization | none | none |
| GITHUB-GOVERNANCE-R20 | Remote Issue, tag or release mutation | Required: approval naming the exact target and action | none | none |
| GITHUB-GOVERNANCE-R21 | Declaring a PR complete | Required: all required status checks pass, all required code reviews are approved and no unresolved `blocker` findings remain | none | none |
| GITHUB-GOVERNANCE-R22 | Collaboration | Allowed: Draft/WIP PRs; section 3 owns their merge readiness | none | none |
| GITHUB-GOVERNANCE-R23 | Review | Forbidden: self-approving or bypassing required reviewers | none | none |
| GITHUB-GOVERNANCE-R24 | Classifying a change's risk | Required: use the Review risk class read with the change-type verification matrix and protected surfaces | none | none |
| GITHUB-GOVERNANCE-R25 | PR candidate | Required: the required `candidate-quality` check runs the static and contract checks | none | none |
| GITHUB-GOVERNANCE-R26 | High-risk final diff | Required: review it in a fresh context separate from the one that wrote it, against the diff review checklist | none | none |
| GITHUB-GOVERNANCE-R123 | Medium-risk diff | Required: one primary review in a fresh context by a read-only reviewer who did not write it, against the diff review checklist | none | none |
| GITHUB-GOVERNANCE-R124 | Workflow job placement | Required: run every job on a GitHub-hosted runner; PR candidate jobs run only for `pull_request` and the security job only for a push to `main`, so neither repeats the other | `workflow-contract` validation of the registered workflows | none |
| GITHUB-GOVERNANCE-R125 | Changing an Action pin (Renovate or by hand) | Required: change the workflow `uses` SHA and its `.github/workflow-contract.yml` `actions` entry (SHA, runtime, manifest URL, retrieval date, consumers, disposition) in the same pull request; until both match the candidate fails, and a failed or cancelled candidate is never merged as success | `github_workflow_contract.py` and `candidate-quality` | none |
| GITHUB-GOVERNANCE-R126 | Automation actor that is configured but not active | Required: record it as not applicable from its observed state, not as a missing implementation | none | none |
| GITHUB-GOVERNANCE-R127 | Bot or automation author | Forbidden: bypassing the required check, review or merge path by author name; an automation change to permissions, workflows, a new major version or new external code is reviewed like any other | none | none |
| GITHUB-GOVERNANCE-R27 | Low-risk diff | Required: close it with the author check the Review risk policy defines | none | none |
| GITHUB-GOVERNANCE-R28 | Criterion acceptance | Required: the owner accepts each criterion explicitly in the Task's Criterion Acceptance | none | Task Criterion Acceptance |
| GITHUB-GOVERNANCE-R29 | Criterion acceptance | Forbidden: treating a merge as acceptance | none | none |
| GITHUB-GOVERNANCE-R30 | Review path | Forbidden: calling a model-inference API | none | none |
| GITHUB-GOVERNANCE-R31 | Recording reviews | Forbidden: recording one person's review as two independent approvals | none | none |
| GITHUB-GOVERNANCE-R32 | Owner acceptance | Forbidden: letting an automated check, App or signature stand in for the owner's acceptance | none | none |
| GITHUB-GOVERNANCE-R33 | Acceptance or ADR decision | Allowed: making it without a signed commit or tag | none | none |
| GITHUB-GOVERNANCE-R34 | Agent proposes changes | Required: list the CODEOWNERS paths touched and the review gates that apply | none | none |
| GITHUB-GOVERNANCE-R35 | Current Task | Allowed: naming a temporary recovery commit while that Task is open; it is never a durable recovery source | none | none |
| GITHUB-GOVERNANCE-R36 | Current Task | Forbidden: turning a branch tip, expected SHA, checksum or commit census into a standing merge Gate | none | none |
| GITHUB-GOVERNANCE-R37 | Always | Forbidden: `.github/rulesets/main-protection.md` issuing a merge or branch rule of its own | none | none |
| GITHUB-GOVERNANCE-R38 | Change delivered to `main` | Required: deliver it through a pull request | none | none |
| GITHUB-GOVERNANCE-R39 | `main` | Forbidden: pushing directly, force-pushing or bypassing a required check, regardless of how few reviews protection requires | none | none |
| GITHUB-GOVERNANCE-R40 | Branch deletion | Required: the approved change and every referenced recovery commit are reachable from the delivered protected branch, the linked worktree is clean and the request or owner asks | none | none |
| GITHUB-GOVERNANCE-R41 | Long-lived branch other than `main` | Required: explicit user authorization | none | none |
| GITHUB-GOVERNANCE-R42 | Before integration | Forbidden: rewriting a current Task's named recovery commit | none | none |
| GITHUB-GOVERNANCE-R43 | Integrating referenced objects | Required: use a merge commit or fast-forward rather than rewriting them | none | none |
| GITHUB-GOVERNANCE-R44 | History cleanup beyond the completed feature branch | Required: explicit authorization; the P17 reset of managed heads and tags to a new lineage on 2026-12-16 was one such case and authorizes no other | none | none |
| GITHUB-GOVERNANCE-R45 | Renovate PR (`renovate/**`) | Required: follow the same pull request protocol | none | none |
| GITHUB-GOVERNANCE-R46 | Always | Required: branch protection requires up-to-date branches and stays strict | none | none |
| GITHUB-GOVERNANCE-R47 | Bringing a Renovate branch up to date | Required: run Renovate (the `rebase` label or a new run) | none | none |
| GITHUB-GOVERNANCE-R48 | Bringing a Renovate branch up to date | Forbidden: using GitHub update-branch | commit-message check fails its merge commit | none |
| GITHUB-GOVERNANCE-R49 | Merging Renovate PRs | Required: merge one dependency PR at a time, most security-relevant first | none | none |
| GITHUB-GOVERNANCE-R50 | Renovate PR | Forbidden: closing it by hand | none | none |
| GITHUB-GOVERNANCE-R51 | Renovate PR to be closed | Required: let Renovate close it | none | none |
| GITHUB-GOVERNANCE-R52 | Merged image change | Required: a separate approval for the HOME recreate | none | none |
| GITHUB-GOVERNANCE-R53 | Dependency updates | Required: follow the update rules and procedure in `0086-dependency-version-management.md` | none | none |
| GITHUB-GOVERNANCE-R54 | Draft or WIP PR | Forbidden: treating it as merge-ready | none | none |
| GITHUB-GOVERNANCE-R55 | Draft or WIP PR | Required: list its remaining work in the PR template | none | none |
| GITHUB-GOVERNANCE-R56 | Another agent's in-progress branch | Forbidden: modifying it without explicit coordination | none | none |
| GITHUB-GOVERNANCE-R57 | Workflows | Required: use least-privilege `GITHUB_TOKEN`, requesting only the permissions the job needs | none | none |
| GITHUB-GOVERNANCE-R58 | Cloud credentials | Required: prefer OIDC-based credentials over long-lived repository secrets | none | none |
| GITHUB-GOVERNANCE-R59 | Proposing or reviewing workflow changes | Required: flag any long-lived cloud secret as a `medium` finding | none | none |
| GITHUB-GOVERNANCE-R60 | Action references | Required: pin to a full commit SHA, not a tag, floating branch or `@latest` | `sha_pinning_required` repository setting | none |
| GITHUB-GOVERNANCE-R61 | Direct external Action | Required: record its manifest URL, retrieval date, runtime, approved consumers and security disposition in `.github/workflow-contract.yml` | `scripts/lib/gate/github_workflow_contract.py` rejects unregistered Actions and runtimes other than `node24` or `composite` | none |
| GITHUB-GOVERNANCE-R62 | Always | Forbidden: secrets in log output (`echo $SECRET`, `run: env`, etc.) | none | none |
| GITHUB-GOVERNANCE-R63 | Secret-in-log pattern found | Required: raise a `blocker` finding | none | none |
| GITHUB-GOVERNANCE-R64 | Untrusted input into `$GITHUB_ENV`, `$GITHUB_OUTPUT` or `run:` interpolation | Required: raise a `blocker` finding | none | none |
| GITHUB-GOVERNANCE-R65 | Reusable workflow called from an external repository | Required: pin and review it before use | none | none |
| GITHUB-GOVERNANCE-R89 | Change to a QA definition | Required: tie the current owner's actual acceptance to that diff and revision | none | none |
| GITHUB-GOVERNANCE-R90 | Change to a QA definition | Required: record in the Task the source and revision of the trusted base definition it was compared with | none | Task record of the trusted base source and revision |
| GITHUB-GOVERNANCE-R91 | Ordinary documentation change | Allowed: no added QA-definition approval step | none | none |
| GITHUB-GOVERNANCE-R92 | Reusing an approval | Required: follow approval boundaries | none | none |
| GITHUB-GOVERNANCE-R93 | Candidate runs its own workflow, controller and configuration | Forbidden: treating its success as showing the QA definition is unchanged or approved | none | none |
| GITHUB-GOVERNANCE-R94 | Current `candidate-quality` | Forbidden: treating it as evidence of a trusted base runner or of an independent approval of a definition change | none | none |
| GITHUB-GOVERNANCE-R95 | Enforcing QA definition trust remotely | Required: a verification definition the candidate cannot modify plus protection settings consuming its result, each separately approved, applied and read back | none | none |
| GITHUB-GOVERNANCE-R96 | Always | Forbidden: treating a local revision of this policy as an observation of remote QA definition enforcement | none | none |
| GITHUB-GOVERNANCE-R97 | Implementing QA definition trust | Forbidden: checking out or running candidate code in a privileged `pull_request_target` runner | none | none |
| GITHUB-GOVERNANCE-R98 | Implementing QA definition trust | Forbidden: creating a new App or credential implicitly | none | none |
| GITHUB-GOVERNANCE-R99 | Agent execution | Forbidden: adopting a GitHub-native instruction hierarchy or treating GitHub as the canonical home of agent instruction policy | none | none |
| GITHUB-GOVERNANCE-R100 | Always | Required: take instruction authority from repo-local assets only: root shims, `.agents/`, folder agent guides and authored adapters | none | none |
| GITHUB-GOVERNANCE-R101 | Native runtime controls and generated projections | Forbidden: owning any instruction authority; they only consume it | none | none |
| GITHUB-GOVERNANCE-R102 | Future GitHub-native instruction file | Required: treat it as out of scope until repository governance explicitly adopts it | none | none |
| GITHUB-GOVERNANCE-R103 | Stage responsibility | Required: take it from the canonical phase matrix | none | none |
| GITHUB-GOVERNANCE-R104 | Job identities, event/permission boundaries, prerequisites, gate DAG, change impact and Action provenance | Required: keep them in `.github/workflow-contract.yml` as the one typed source | generic focused checker compares workflow definitions to `.github/workflow-contract.yml` | none |
| GITHUB-GOVERNANCE-R105 | Workflow definitions | Forbidden: maintaining another copied job/action census | none | none |
| GITHUB-GOVERNANCE-R106 | PR candidate shard jobs | Required: invoke `changed` with read-only permissions and validated merge, base and head context | none | none |
| GITHUB-GOVERNANCE-R107 | PR candidate routing | Required: start the document shard only when the selector gives it leaves | none | none |
| GITHUB-GOVERNANCE-R108 | Required `candidate-quality` aggregate | Required: need routing and every shard; accept a skipped document shard only after successful routing selects no leaves and the shard supplies no execution output; fail on a missing, failed, cancelled or contradictory result | none | none |
| GITHUB-GOVERNANCE-R109 | CI/CD workflow set | Forbidden: registering a feature-push, title-edit or main full-profile rerun | none | none |
| GITHUB-GOVERNANCE-R110 | Main security job | Required: write only its SARIF result | none | none |
| GITHUB-GOVERNANCE-R111 | Release publication | Required: a main-only manual workflow with `contents: write` restricted to its producer, creating a SemVer tag and complete draft assets before publish | none | none |
| GITHUB-GOVERNANCE-R112 | Release publication | Forbidden: a second tag-push or moving-channel producer | none | none |
| GITHUB-GOVERNANCE-R113 | Non-QA coordination jobs (greetings, stale threads, PR labels) | Required: keep their pin, permission and event safety checked | none | none |
| GITHUB-GOVERNANCE-R114 | Non-QA coordination jobs | Forbidden: owning candidate acceptance | none | none |
| GITHUB-GOVERNANCE-R115 | External automatic security integrations | Required: their own actual remote observation | none | none |
| GITHUB-GOVERNANCE-R116 | External automatic security integrations | Forbidden: treating an edit to tracked YAML as disabling them | none | none |
| GITHUB-GOVERNANCE-R117 | Job identity or required context changes | Required: update workflow-contract, workflow YAML and tracked protection target together, then observe remote state separately | none | none |
| GITHUB-GOVERNANCE-R118 | Proposed required context | Forbidden: treating it as effective protection | none | none |
| GITHUB-GOVERNANCE-R119 | Source and remote state differ | Forbidden: introducing an administrative bypass | none | none |
| GITHUB-GOVERNANCE-R120 | Issue forms | Required: collect problem/request, priority and optional contract/execution links | none | none |
| GITHUB-GOVERNANCE-R121 | Spec and Task records | Required: Specs retain AC/contracts and Tasks retain actual commands, results, acceptance and authorization | none | none |
| GITHUB-GOVERNANCE-R122 | Mirroring Task state to Projects | Forbidden: adding an App/PAT just to mirror Task state | none | none |
| GITHUB-GOVERNANCE-R128 | Describing a rollback | Required: state the current procedure and the actual current artifact (delivered revision, image or release asset) in enough detail to act on; forbidden: requiring past Git history as the reference | none | none |
| GITHUB-GOVERNANCE-R129 | Adopting a dependency version | Required: a cooldown from its publication of 7 days for a minor or patch, 14 days or more for a major, 0 days for a security fix and 2 days (1 to 3) for a trusted publisher, each confirmed against the exact advisory and the publication timestamp; the values live in `infra/09-platform-ops/renovate/release-age-policy.json` (POL-0086-R63), and a security label, bot name or requester text shortens no wait | `python3 -m scripts.lib.supply_chain.release_age_gate` | the round Task's advisory and timestamp record and the gate output |
| GITHUB-GOVERNANCE-R130 | Remote branch protection detail not authenticated and read back | Required: report it as `unconfirmed` | none | none |
| GITHUB-GOVERNANCE-R131 | Before a remote history reset (new root) | Required: freeze every writer that can republish an old branch, tag or SHA, through the interface in 4.2, record each frozen writer and its exact resume step, and resume only on the new lineage | none | the reset Task's freeze and resume record |
| GITHUB-GOVERNANCE-R132 | First push and PR on a new root | Required: accept a required context only from a run on the new head SHA; an old check suite, status or runner registration is never inherited; a job that never got a runner (account, billing or policy block) is reported `BLOCKED` with its owner, not `FAIL`, and no check is bypassed | none | the reset Task's run URLs and SHAs |
| GITHUB-GOVERNANCE-R133 | Deleting tags or refs on the remote | Required: confirm the deletion by re-reading the remote ref set (`git ls-remote --refs origin`, without the provider read-only `refs/pull/*` namespace) and comparing it with the expected set; a tag's expected value is its ref object OID (the tag object of an annotated tag, never its peeled commit); forbidden: counting deletion events or notifications as proof | none | the reset Task's before and after ref sets |

###### 1. Repository Protection Contract
<!-- core-payload-level:5 -->

- Agents must treat `main` as a protected branch: no direct pushes, no force pushes, no bypass of required checks.
- This is an agent behavior contract, not evidence of applied GitHub settings.
  Remote control-plane state remains `unverified` until it is authenticated and
  read back for the named repository.
- "No exceptions" is mandatory agent behavior even when GitHub admin enforcement or repository rulesets do not fully enforce the same boundary.
- Remote branch protection and ruleset state must be authenticated and read
  back before claiming enforcement. `.github/rulesets/main-protection.md`
  records the target settings and dated authenticated read-backs; tracked
  files do not prove applied control-plane state.
- If remote enforcement is absent or unknown, agents must still follow protected-branch discipline locally and report the remote enforcement state as blocked or unverified; a protection detail not read back stays `unconfirmed` (R130).
- Required status checks listed in `.github/rulesets/main-protection.md` define
  the local desired contract. Agents must not declare a PR ready to merge
  without separately verified remote checks, or must explicitly report that
  remote verification is unavailable.
- CODEOWNERS-triggered reviews are mandatory wherever remote protection enforces them. Agents must read the enforced state rather than assume it: when `require_code_owner_reviews` is enabled, an owned path's review must be obtained before merge; when it is disabled, `.github/CODEOWNERS` remains the ownership and review-routing record and no longer gates merges. Report which of the two applies; never record a review that protection did not require and no person gave.

###### 2. Pull Request and Review Contract
<!-- core-payload-level:5 -->

Issues provide intake, coordination, and branch links. The current Task owns
approval, evidence, and lifecycle state; closing an Issue, by hand or through
a merged pull request's closing keyword, never transitions a Task or records
acceptance. This repository uses no GitHub Project: with one developer,
Issues cover intake and priority and Tasks cover execution, so a Project
would only repeat Task state. Adding one, or an automation permission for it, needs the owner's approval
naming it, and its fields stay coordination data, never Task execution authority.
Keep Issue intake and priority plus Spec/Task links, without copying their
full bodies or bidirectional state synchronization. A remote Issue, tag, or release mutation requires approval naming the exact
target and action.

- A PR is complete only when: (a) all required status checks pass, (b) all required code reviews are approved, (c) no unresolved `blocker` findings remain.
- Draft/WIP PRs are allowed for collaboration; section 3 owns what that means for merge readiness.
- Agents must not self-approve or bypass required reviewers.
- This repository has one developer and no second reviewer. That risk is
  handled by five parts together. The change's risk class is the one
  [Review risk](../04.quality/0002-quality-standards.md#11-review-risk) defines, read with the
  [change-type verification matrix](../04.quality/0004-validation-routing.md#change-type-verification-matrix)
  and the [protected surfaces](../04.quality/0001-approval-boundaries.md#enforcement).
  The required `candidate-quality` check runs the static and contract checks.
  A high-risk final diff is reviewed in a fresh context separate from the one
  that wrote it, against the [diff review checklist](../../../.agents/prompts/diff-review.md);
  a medium-risk diff gets one primary review by a read-only reviewer in a
  fresh context who did not write it; a low-risk diff closes with the author
  check that policy defines. The owner then accepts
  each criterion explicitly in the Task's Criterion Acceptance, which a merge
  is not. A rollback states the current procedure and the actual current
artifact it returns to (R128); it does not require past Git history. The review
  path calls no model-inference API, under the
  [agentic policy](../../../.agents/governance/agentic.md#execution-rules). One person's review is never
  recorded as two independent approvals, and an automated check, App, or
  signature does not stand in for the owner's acceptance. No acceptance or
  ADR decision requires a signed commit or tag; GitHub's signed-commit
  protection is a separate server setting.
- When agents propose changes, they must list which CODEOWNERS paths are touched and which review gates apply.
- Git history is not a durable recovery source: the commit and tag history of
  managed heads and tags was reset to a new lineage on 2026-12-16 (P17), while
  GitHub pull request refs, server caches and other clones are not guaranteed
  to be erased. A current Task may name a temporary recovery commit while it
  is open (R35), but must not turn a branch tip, expected SHA, checksum, or
  commit census into a standing merge Gate.

###### 3. Merge and Branch Discipline
<!-- core-payload-level:5 -->

This section is the single owner of merge and branch-lifecycle rules. Both the
Git workflow policy and `.github/rulesets/main-protection.md` defer here; the
ruleset file records the target settings and dated read-backs and issues no
rule of its own.

- Deliver every change to `main` through a pull request. Agents do not push to
  `main` directly, do not force-push it, and do not bypass a required check,
  regardless of how few reviews protection currently requires.
- Delete a branch only when all of the following hold: its approved change and
  every referenced recovery commit are reachable from the delivered protected
  branch, its linked worktree is clean, and the current request or the owner
  asks for the deletion.
- Long-lived branches other than `main` require explicit user authorization.
- Do not rewrite a current Task's named recovery commit before integration. Use
  a merge commit or fast-forward rather than rewriting referenced objects.
  History cleanup beyond the completed feature branch requires explicit
  authorization; the P17 history reset of 2026-12-16 was one such case and
  authorizes no other.
- Renovate pull requests (`renovate/**`) follow the same protocol. The branch
  protection requires up-to-date branches and stays strict. Bring a Renovate
  branch up to date by running Renovate (the `rebase` label or a new run), not
  with GitHub update-branch, whose merge commit fails the commit-message check.
  Merge one dependency PR at a time, most security-relevant first. Never close a
  Renovate PR by hand, because closing ignores that version; let Renovate close
  it. A merged image change does not apply itself: the HOME recreate needs its
  own approval, and CI does not build local images. The update rules and
  procedure are owned by
  `docs/05.operations/02.policies/10.platform-and-backup/0086-dependency-version-management.md`.
  Whatever route adopts a version, its cooldown from publication is 7 days for
  a minor or patch, 14 days or more for a major, 0 days for a security fix and
  2 days (1 to 3) for a trusted publisher, confirmed against the exact advisory
  and the publication timestamp (R129).
- Draft or WIP pull requests are never merge-ready. They must list their
  remaining work in the PR template.
- Agents must never modify another agent's in-progress branch without explicit coordination.

###### 4. GitHub Actions Security Contract
<!-- core-payload-level:5 -->

- Workflows must use least-privilege `GITHUB_TOKEN` — request only the permissions the job actually needs.
- Prefer OIDC-based cloud credentials over long-lived secrets stored as repository secrets. When proposing or reviewing workflow changes, flag any use of long-lived cloud secrets as a `medium` finding.
- Pin actions to a full commit SHA, not a tag, floating branch or `@latest`.
  The repository setting `sha_pinning_required` enforces this on GitHub's side
  since 2026-11-14.
- `.github/workflow-contract.yml` records the locally verified manifest URL,
  retrieval date, runtime, approved consumers, and security disposition for
  every direct external Action. The focused checker
  (`scripts/lib/gate/github_workflow_contract.py`) rejects unregistered Actions
  and any runtime other than `node24` or `composite`.
- Secrets must never appear in log output (`echo $SECRET`, `run: env`, etc.). Raise a `blocker` finding for any such pattern.
- Untrusted input into `$GITHUB_ENV`, `$GITHUB_OUTPUT`, or `run:` interpolation is a security injection risk — raise a `blocker` finding.
- Reusable workflows called from external repositories must be pinned and reviewed before use.

###### 4.1 Runners and Automation Actors
<!-- core-payload-level:5 -->

Observed read-only on 2026-12-02 from the workflows, the repository settings
and the pull request history; a later change needs a fresh read-back.

| Actor | State | Events | Base and head | Credentials and permissions | Required check and merge |
| --- | --- | --- | --- | --- | --- |
| GitHub-hosted runners (`ubuntu-latest`) | Active; the only runner type | `pull_request` candidate jobs; `push` to `main` for `main-security` (about 25 s) | PR head against `main`; merged `main` | Job-scoped `GITHUB_TOKEN` with least privilege; `main-security` adds `security-events: write` | `candidate-quality` from app 15368 aggregates the candidate jobs and fails on any failed or cancelled selected job |
| Renovate, self-hosted (`infra/09-platform-ops/renovate`) | Active; Monday 00-05 KST; Dependency Dashboard issue #171 | Scheduled job pushing `renovate/**` branches and opening PRs | `renovate/**` against `main` | The owner's token from the `renovate_token` Docker secret, so its PRs show the owner as author | Same `candidate-quality` and PR merge path; R45-R53 apply |
| Renovate app (`app/renovate`) | Not applicable: no activity since 2026-01-11 | - | - | - | - |
| Dependabot | Not applicable: version updates removed 2026-11-09 (POL-0086), automatic security fixes off; alerts stay on as Renovate input | - | - | - | - |
| `github-actions[bot]` | Active for labels, greetings, stale marking and manual release publication | `pull_request` (labeler, greetings), `issues`, `schedule` (stale), `workflow_dispatch` (release); no `pull_request_target` | - | Per-job least privilege; only release publication has `contents: write` | Opens no pull requests |
| Owner | Active | Pull requests and the approved release dispatch | Feature branches against `main` | Personal account | Same required check; zero required approvals because the single collaborator cannot approve their own PR |

Re-read on 2026-12-15: the open dependency PRs were #1683 and #1684
(`renovate/**`) and #1685 (owner's security branch), all authored as the
owner. Because self-hosted Renovate uses the owner's token, an actor or author
name cannot tell Renovate from the owner; trust comes from the branch, the
required check and review (R127), never from the name. No workflow uses
`pull_request_target` or `workflow_run`, so a fork PR gets a read-only token
and no secret; Dependabot is absent and is not added.

###### 4.2 Writer Freeze and Resume Interface
<!-- core-payload-level:5 -->

These are the writers a remote reset must stop (R131). The freeze and its
one-time exception run only in the approved reset step; this table is the
interface, not an approval.

| Writer | Writes | Freeze | Resume on the new lineage |
| --- | --- | --- | --- |
| Renovate, self-hosted | `renovate/**` branches, PRs, Dashboard issue | `systemctl disable --now hyhome-renovate.timer`; no on-demand `docker compose ... run renovate` | Clear the `renovate-cache` volume (its clone and branch state belong to the old lineage) with its own approval, then re-enable the timer and confirm the first run opens branches from the new `main` |
| `publish-release.yml` | SemVer tag and release assets | Dispatch nothing; `gh workflow disable publish-release.yml` if a dispatch must be impossible | `gh workflow enable publish-release.yml`; the first release is cut from the new `main` SHA |
| `pr-labeler.yml`, `greetings.yml`, `stale.yml` | Labels and comments only | None needed: they write no ref | - |
| Owner and agent clones, worktrees | Any branch or tag on push | Stop pushes; list each clone | Re-clone or re-bind each owned clone to the new root before its next push (P17) |
| Pull request merges (UI, API, auto-merge) | A merge commit or a squashed or rebased commit on `main` | Merge no pull request by any route; turn off auto-merge on every open pull request and record each | Re-enable auto-merge only on a pull request rebased onto the new root; merge nothing based on the old lineage |

The installed `scripts/hooks/pre-push-guard.sh` and the agent rule
`block-direct-main-push` refuse every push to `refs/heads/main`, the reset's
expected-OID lease push included; an agent cannot run that push. The owner
runs it in the approved reset step, and neither guard is changed or bypassed
for it.

###### 5. Execution Boundary and Remote Mutation
<!-- core-payload-level:5 -->

The local, remote PR and main execution boundary and the evidence boundary by change type are owned by [Validation routing](../04.quality/0004-validation-routing.md); the approved remote mutation protocol and tracked workflow definition boundary are owned by [Approval boundaries](../04.quality/0001-approval-boundaries.md#approved-remote-mutation-protocol).

###### 5.3 QA Definition Trust and Amendment
<!-- core-payload-level:5 -->

A change to a QA definition ties the current owner's actual acceptance to
that diff and revision, and records in the Task the source and revision of
the trusted base definition it was compared with. The QA definitions are
`.github/workflows/`, `.github/workflow-contract.yml`, `scripts/lib/gate/`,
`scripts/validation/ci_gate_runner.py`, `scripts/validation/run-ci-gate.py`,
the QA dependency pins, and `.pre-commit-config.yaml`. An ordinary documentation change does not
add this approval step, and approval reuse follows
[approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records).

A success from a candidate running its own workflow, controller, and
configuration never shows that the QA definition is unchanged or approved.
The current `candidate-quality` is evidence of the candidate's run, not of
a trusted base runner or of an independent approval of a definition change.
Enforcing this boundary remotely needs a verification definition the
candidate cannot modify, plus protection settings that consume its result,
each separately approved, applied, and read back. A local revision of this
policy is not an observation of such remote enforcement. Implementing it
never checks out or runs candidate code in a privileged
`pull_request_target` runner, and never creates a new App or credential
implicitly.

###### 6. Local Instruction Authority
<!-- core-payload-level:5 -->

- This repository does not adopt a GitHub-native instruction hierarchy for agent execution.
- Instruction authority lives in repo-local assets only:
  - root shims: `AGENTS.md`, `CLAUDE.md`
  - governance SSoT: `.agents/`
  - folder agent guides: the `AGENTS.md` files the Registry
    `folder-agent-guide` profile lists, ranked below canonical governance and
    routing only, per the [documentation protocol](0003-documentation-protocol.md#readme-and-agentsmd)
  - authored adapters: `.claude/provider.md`, `.codex/provider.md`,
    `.agents/providers/antigravity/provider.md`
- Native runtime controls and generated projections consume that authority and
  own none of it, per [bootstrap](../../../.agents/governance/bootstrap.md#authority-and-precedence):
  `.claude/settings.json`, `.claude/hooks/`, `.claude/agents/`,
  `.claude/skills/`, `.claude/output-styles/`, `.codex/hooks.json`,
  `.codex/config.toml`, `.codex/agents/`, `.agents/hooks.json`,
  `.agents/rules/`, `.agents/agents/`.
- GitHub is used here for repository protection, PR workflow, and Actions execution; it is not the canonical home of agent instruction policy.
- Any future GitHub-native instruction file must be treated as out-of-scope until the repository governance explicitly adopts it.

###### 8. CI/CD Job Taxonomy
<!-- core-payload-level:5 -->

The [canonical phase matrix](../04.quality/0004-validation-routing.md#canonical-delivery-phase-matrix)
owns stage responsibility. `.github/workflow-contract.yml` owns exact job
identities, event/permission boundaries, selected prerequisites, gate DAG,
change impact and immutable Action provenance. The generic focused checker
compares workflow definitions to that one typed source instead of maintaining
another copied job/action census.

The PR candidate invokes `changed` in shard jobs with read-only permissions
and validated merge, base and head context. Routing prepares and digests one
validated selection plan; `candidate-core` consumes that prepared plan
(`needs: [candidate-routing]`), while `candidate-documents` starts only when
routing selects document leaves (covering document governance regressions,
`leaf.repo-metadata-base`, `leaf.repo-document-metadata`,
`leaf.local-document-corpus-lifecycle`, `leaf.operations-catalog` and
`leaf.docs-reference-direction`) and omits unused Node, Docker and Compose
prerequisite steps. `candidate-core`, `candidate-documents` and `main-security`
cache `uv` controller dependencies keyed by `scripts/requirements-controller.lock`;
`candidate-core` additionally caches `pre-commit` environments and, when the
Node prerequisite is selected, `npm` dependencies and Playwright browsers. The required `candidate-quality` aggregate
needs routing and every shard, and it reflects only the leaves routing selects
as needed. It accepts a skipped document shard only after successful routing
explicitly selects no leaves and the shard supplies no execution output. A
missing, failed, cancelled or contradictory result fails the aggregate.
Workflow concurrency cancels superseded runs only for `pull_request` events so
rapid merges to `main` do not cancel in-flight `main-security` SARIF audits. No feature-push, title-edit or main full-profile rerun
is registered: with merge commits only and strict up-to-date protection, the
merged tree is the tree the candidate checked, and pull request titles never
become commit subjects. The separate main security job writes only its SARIF result. Release
publication is a main-only manual workflow, with `contents: write` restricted to
its producer. It creates a SemVer tag and complete draft assets before publish;
there is no second tag-push or moving-channel producer. Immutable releases are
enabled on the repository since 2026-11-14, so a published release's tag and
assets cannot change afterward.

Greetings, stale-thread handling and PR labels are non-QA coordination jobs;
`pr-labeler.yml` declares PR-scoped concurrency (`cancel-in-progress: true`) so
rapid pushes do not duplicate triage runs, and computes `size/xs`..`size/xl`
labels (excluding lockfiles and `graphify-out/`) alongside path labels from
`.github/labeler.yml`. `greetings.yml` restricts both greeting jobs to
`FIRST_TIME_CONTRIBUTOR` authors so maintainer pull requests and issues do not
run redundant greeting jobs. Root `CONTRIBUTING.md` routes contributors and the
GitHub UI to these canonical workspace policies without duplicating rules.
Their pin, permission and event safety remain checked; they do not own candidate
acceptance. External automatic security integrations require their own actual
remote observation and are not disabled by editing tracked YAML.

When job identity or required context changes, update workflow-contract,
workflow YAML and tracked protection target together, then observe the remote
state separately. A proposed required context is not effective protection.
Never introduce an administrative bypass when source and remote state differ.

###### Issues and Projects
<!-- core-payload-level:5 -->

Issue forms (`.github/ISSUE_TEMPLATE/`) collect problem/request, priority and
optional contract/execution links. Specs retain AC/contracts; Tasks retain
actual commands, results, acceptance and authorization. The Project rule is in
§2. GitHub's repository token cannot access Projects; do not add an App/PAT
just to mirror Task state. See
[Project automation](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/automating-projects-using-actions).

###### References
<!-- core-payload-level:5 -->

- <https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets>
- <https://docs.github.com/en/actions/reference/security/secure-use>
- <https://docs.github.com/en/actions/how-tos/monitor-workflows>
- <https://github.com/zizmorcore/zizmor/releases/tag/v1.28.0>

##### Enforcement

###### Mechanisms
<!-- core-payload-level:4 -->

###### 7. Completion Gate (GitHub-Specific)
<!-- core-payload-level:5 -->

Before an agent declares any PR-related task complete, it must confirm:

1. All required status checks are green (or note which are pending and why), and remote branch protection state is verified or explicitly reported as unverified.
2. All required reviews are approved (or note which are outstanding and who owns them).
3. No `blocker` findings remain from code review or security audit.
4. CODEOWNERS-triggered reviewers have been notified if paths are owned and remote protection enforces owner review; when it does not, state that instead of claiming a review.
5. No secrets, long-lived credentials, or unpinned action references were introduced.

If any gate is unmet, the task status is "blocked" not "done."

###### Limits
<!-- core-payload-level:4 -->

Seven rules name a check the policy ties to them (R48, R60, R61, R104, R124, R125, R129); every other rule names none:

- Protection and remote read-back: R1-R8, R130.
- CODEOWNERS review: R9-R13, R34.
- Issues, Tasks and Projects: R14-R20, R120-R122.
- PR completion, review and acceptance: R21-R33, R123.
- Recovery, merge and branch discipline: R35-R44, R54-R56, R128.
- Renovate and dependency updates: R45-R47, R49-R53; the cooldown (R129) names the release-age gate, which proves the wait only.
- Remote reset writers, new-root checks and ref deletion: R131-R133; the actual freeze, run and ref read-back are recorded in the reset Task.
- Actions security: R57-R59, R62-R65; runners and automation actors R124, R126, R127.
- Execution boundary, remote mutation, tracked workflow definitions and evidence by change type (R66-R88): moved to [Validation routing](../04.quality/0004-validation-routing.md) and [Approval boundaries](../04.quality/0001-approval-boundaries.md) and not reused here.
- QA definition trust: R89-R98.
- Local instruction authority: R99-R102.
- CI/CD job taxonomy: R103, R105-R119.
- Enforcement gap: tracked files do not prove applied control-plane state; remote protection stays `unverified` until authenticated read-back, and a proposed required context is not effective protection.
- Enforcement gap: remote enforcement of QA definition trust needs a separately approved, applied and read-back verification definition and protection settings; a local revision of this policy observes none of it.
- Rules stated under Enforcement (the GitHub-specific Completion Gate) are outside this table.

#### 상태 전이 및 승인 절차

##### Ownership

###### Owner
<!-- core-payload-level:4 -->

`@buenhyden` approves changes; `rules-engineer` reviews them ([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

###### Review Triggers
<!-- core-payload-level:4 -->

Changes land in place with Task evidence; related documents:

- [Provider index](../../../.agents/governance/providers/README.md)
- [Claude adapter](../../../.claude/provider.md)
- [Codex adapter](../../../.codex/provider.md)
- [Repository surface](../../../.github/repository-surface.md)
- [Main protection](../../../.github/rulesets/main-protection.md)
- [Platform and backup runbooks](../../05.operations/03.runbooks/10.platform-and-backup/README.md)
- [Git workflow](0004-git-workflow.md)
- [Quality standards](../04.quality/0002-quality-standards.md)
- [Validation routing](../04.quality/0004-validation-routing.md)
- [AI agent standards](../../../.agents/governance/standards.md)
- [Bootstrap policy](../../../.agents/governance/bootstrap.md)

#### 예외 처리 및 만료 규칙

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

No exception is granted here; a separately authorized operation follows [Approval boundaries](../04.quality/0001-approval-boundaries.md).

###### Approval and Review
<!-- core-payload-level:4 -->

None: no exception exists to approve.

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
