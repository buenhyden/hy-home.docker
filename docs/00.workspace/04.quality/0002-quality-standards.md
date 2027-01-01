---
title: "Agent Quality and Security Standards"
version: "4.6.2"
type: "governance/workspace-quality-standard"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-01"
artifact_id: "WS-QUA-0002"
---

# Agent Quality and Security Standards

## Purpose and Scope

### Objective

Universal quality gate for agent-driven changes in this repository.

### Authority

This policy is the canonical owner of change-specific verification, security, reliability, and quality routing under [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence).

### Applies To

Change-specific verification, security, reliability, generated freshness, and local or hosted quality routing.

## 품질 속성과 위험 등급

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| QUALITY-STANDARDS-R1 | Documentation quality grading | Required: grade documentation A-F by the Documentation Quality Rubric | none | none |
| QUALITY-STANDARDS-R2 | Documentation quality grading | Required: hardcoded secrets, broken governance links or contradictory instructions grade F | none | none |
| QUALITY-STANDARDS-R3 | Documentation | Required: instructions are concrete and testable (actionability) | none | none |
| QUALITY-STANDARDS-R4 | Documentation | Forbidden: generic filler (conciseness) | none | none |
| QUALITY-STANDARDS-R5 | Documentation | Required: references match current repository structure (accuracy) | none | none |
| QUALITY-STANDARDS-R6 | Always | Forbidden: committing plaintext credentials | none | none |
| QUALITY-STANDARDS-R7 | Secrets handling | Required: prefer secret managers or mounted secret files | none | none |
| QUALITY-STANDARDS-R12 | Source-controlled configs | Forbidden: plaintext credentials in source-controlled configs | none | none |
| QUALITY-STANDARDS-R17 | npm vulnerability audit | Forbidden: an active npm risk acceptance | CI contract rejects an `npm_audit_acceptance` record | none |
| QUALITY-STANDARDS-R18 | npm vulnerability audit | Required: `leaf.opsflow-smtp-npm-production-audit` runs `npm audit --omit=dev` on the only tracked npm lock, that of the n8n mail node | none | none |
| QUALITY-STANDARDS-R19 | A new npm acceptance | Required: a reviewed policy amendment naming the advisory, locked chain, owner approval and an expiry no more than 30 days after approval, with negative fixtures | none | none |
| QUALITY-STANDARDS-R20 | Always | Forbidden: treating an acceptance as a vulnerability fix or a branch protection bypass | none | none |
| QUALITY-STANDARDS-R21 | Always | Forbidden: a skipped audit, lower threshold, continue-on-error, blanket package exception or omitted development audit | none | none |
| QUALITY-STANDARDS-R22 | Candidate acceptance | Required: remote PR candidate validation and review by risk own candidate acceptance | none | none |
| QUALITY-STANDARDS-R23 | Main-push security | Required: remains a post-merge observation | none | none |
| QUALITY-STANDARDS-R24 | Recurring QA | Required: cover current document forms, templates, frontmatter, identity, relationships, links, lifecycle and preservation plus the Docker/Compose services, configuration and operations contracts | none | none |
| QUALITY-STANDARDS-R25 | Supporting parser, selector, style controller or release regression | Required: prove one of the current recurring contracts | none | none |
| QUALITY-STANDARDS-R26 | Always | Forbidden: treating an agent answer score, a past migration census or a completed Task's fixed hash as a recurring quality contract | none | none |
| QUALITY-STANDARDS-R27 | Event-specific expectations | Required: remove expectations on a completed document's current status, wording or inventory | none | none |
| QUALITY-STANDARDS-R28 | Retired-symbol assertions | Required: remove contract assertions coupled only to a retired file, helper or symbol | none | none |
| QUALITY-STANDARDS-R29 | Continuing guarantees | Required: current Registry validators and meaningful boundary regressions own them | none | none |
| QUALITY-STANDARDS-R30 | Obsolete expectations | Forbidden: replacing them with another permanent forbidden-name list | none | none |
| QUALITY-STANDARDS-R31 | Generic preserved byte, recovery and compatibility proofs | Required: they remain current contracts | none | none |
| QUALITY-STANDARDS-R32 | Explicit Skill evaluation | Allowed: retain paired task/output/scoring/aggregate evidence outside recurring repository QA | none | none |
| QUALITY-STANDARDS-R33 | Skill evaluation evidence | Required: the evaluation README routes the evidence and agentic policy owns authority and stop conditions | none | none |
| QUALITY-STANDARDS-R34 | Always | Forbidden: treating a representative score as whole-Skill coverage, runtime activation or Task acceptance | none | none |
| QUALITY-STANDARDS-R35 | Behavior changes | Required: focused failure reproduction and regression evidence | none | none |
| QUALITY-STANDARDS-R36 | Wording-only changes | Required: applicable content and style validation | none | none |
| QUALITY-STANDARDS-R37 | Wording-only changes | Allowed: no new implementation tests and no universal coverage percentage | none | none |
| QUALITY-STANDARDS-R38 | Runtime health, live smoke, operator acceptance, backup and restore evidence | Required: it belongs to the approved service Task | none | none |
| QUALITY-STANDARDS-R39 | Always | Forbidden: treating Compose render or static hardening as proof of runtime health, live smoke, operator acceptance, backup or restore | none | none |
| QUALITY-STANDARDS-R40 | An incident that is to become `resolved` | Required: a published postmortem in its folder that names a current owner for each corrective action, or gives a `no corrective action:` reason; the analysis starts once the incident is stabilized | `check-operations-catalog.py` | none |
| QUALITY-STANDARDS-R41 | Optimizing QA | Required: remove duplicate leaves, separate content checks from validator regression tests, share parsing and Git reads within one run, select by change impact, then reuse only a provably equivalent narrow result matched on the full execution identity | none | none |
| QUALITY-STANDARDS-R42 | Reusing a QA result | Required: a difference in any part of the execution identity makes it a new observation | none | none |
| QUALITY-STANDARDS-R43 | Claiming a QA improvement | Required: compare a reproducible measure before and after | none | none |
| QUALITY-STANDARDS-R44 | Always | Forbidden: calling a change faster without a number | none | none |
| QUALITY-STANDARDS-R45 | Optimizing QA | Forbidden: starting with a large global cache or a new gate | none | none |
| QUALITY-STANDARDS-R46 | A non-functional requirement | Required: name one ISO/IEC 25010 quality characteristic and an ISO/IEC 25023 measure (what, unit, environment, acceptance value) | none | none |
| QUALITY-STANDARDS-R47 | Requirement template | Required: carry the quality characteristic and measure line | none | none |
| QUALITY-STANDARDS-R48 | A characteristic left out | Required: state why it does not apply | none | none |
| QUALITY-STANDARDS-R49 | Always | Forbidden: forcing a threshold on every project | none | none |
| QUALITY-STANDARDS-R50 | Non-functional requirements | Forbidden: adding a separate compliance gate | none | none |
| QUALITY-STANDARDS-R51 | Retiring one-time QA | Required: transfer a continuing guarantee to its current owner, remove callers and registration, remove exclusive helpers, fixtures and tests, then preserve useful actual results in existing Task/history | none | none |
| QUALITY-STANDARDS-R52 | Stage 98 | Required: hold only a deprecated durable record that DOCUMENTATION-PROTOCOL-R213 admits; any other tracked file except the README fails | corpus lifecycle occupancy check | none |
| QUALITY-STANDARDS-R53 | Stage 98 README | Required: check it like any other README | none | none |
| QUALITY-STANDARDS-R54 | Shared libraries under `scripts/lib/` and executable QA owners | Required: retain meaningful test evidence | none | none |
| QUALITY-STANDARDS-R55 | Nonmutating companion library outside the shared surface | Allowed: retain it through a proven current consumer without a dedicated purpose-excluded QA suite | none | none |
| QUALITY-STANDARDS-R56 | Companion library | Forbidden: mutation, missing consumers, unsafe paths or invalid import claims | manifest contract rejects them | none |
| QUALITY-STANDARDS-R57 | Companion library retention | Forbidden: treating it as runtime acceptance | none | none |
| QUALITY-STANDARDS-R58 | Judging library behavioral evidence | Required: use the tracked, admitted test owner and actual API/fixture use | none | none |
| QUALITY-STANDARDS-R59 | Library test organization | Allowed: directory mirroring is the default organization, not a second mandatory evidence source | none | none |
| QUALITY-STANDARDS-R60 | Cross-module or entrypoint test | Allowed: a registered test may own library behavior without a duplicate library smoke | none | none |
| QUALITY-STANDARDS-R61 | Always | Forbidden: source-token bans, test-of-test census scans or retired filename assertions substituting for current mutation, preservation or parser behavior | none | none |
| QUALITY-STANDARDS-R62 | Deleting a check | Forbidden: using age, filenames, test counts or failing results alone as deletion criteria | none | none |
| QUALITY-STANDARDS-R63 | A removed check | Required: has a disposition and any continuing owner | none | none |
| QUALITY-STANDARDS-R64 | Failed required checks | Required: remain failures until repaired or deliberately retired under the approved contract | none | none |
| QUALITY-STANDARDS-R65 | Implementation contradicts its canonical rule | Required: record the conflict, the decision and the change order in the current Task, or in the change description when no Spec applies | none | Task or change description |
| QUALITY-STANDARDS-R66 | Implementation contradicts its canonical rule | Required: change the producer, reader, schema, current guidance and tests in one logical change | none | none |
| QUALITY-STANDARDS-R67 | Implementation contradicts its canonical rule | Forbidden: making the check pass by editing only its test expectation or by only relaxing the rule | none | none |
| QUALITY-STANDARDS-R68 | Always | Forbidden: adopting an unapproved test constant as policy | none | none |
| QUALITY-STANDARDS-R69 | Changing the canonical rule itself | Required: its owner's approval under approval boundaries | none | none |
| QUALITY-STANDARDS-R159 | Workflow routing | Required: follow the sole load order in [bootstrap](../../../.agents/governance/bootstrap.md#canonical-load-order) | none | none |
| QUALITY-STANDARDS-R160 | Workflow routing | Required: follow repeatable orchestration in [workflows](../../../.agents/governance/workflows.md) | none | none |
| QUALITY-STANDARDS-R161 | Document language and README navigation | Required: apply the priority in [document language](../03.process/0003-documentation-protocol.md#document-language) and the [README navigation](../03.process/0003-documentation-protocol.md#readme-navigation) rule | none | none |
| QUALITY-STANDARDS-R162 | Write permission | Required: resolve it through [approval boundaries](0001-approval-boundaries.md) | none | none |
| QUALITY-STANDARDS-R163 | Completion | Required: use only [before completion](0003-task-checklists.md#before-completion) | none | none |
| QUALITY-STANDARDS-R164 | Completion | Required: its conditional harness, evidence, documentation and controlled-gate clauses determine which quality checks apply | none | none |
| QUALITY-STANDARDS-R165 | PR-specific completion | Required: remains owned by the [Completion Gate](../03.process/0005-github-governance.md#7-completion-gate-github-specific) | none | none |
| QUALITY-STANDARDS-R166 | Generated artifacts | Required: regenerate them as part of QA before completion, as a verification step and not an optional cleanup | none | none |
| QUALITY-STANDARDS-R167 | Knowledge graph | Required: keep `graphify-out/` untracked under `.gitignore` | none | none |
| QUALITY-STANDARDS-R168 | Knowledge graph | Required: refresh with one-shot `graphify update .` when the CLI is available and report when it is skipped | none | none |
| QUALITY-STANDARDS-R169 | Knowledge graph | Forbidden: re-tracking `graphify-out/` | none | none |
| QUALITY-STANDARDS-R170 | `pre-commit` file hooks | Required: carry `exclude: '^graphify-out/'` | none | none |
| QUALITY-STANDARDS-R171 | Generated artifact | Forbidden: hand-editing it to pass a check | none | none |
| QUALITY-STANDARDS-R172 | Generated artifact changed | Required: re-run its generator and commit the generated result as a separate logical unit | none | none |
| QUALITY-STANDARDS-R205 | Final review and evidence-update reuse | Required: follow [review scope and evidence updates](../../../.agents/governance/workflows.md#review-scope-and-evidence-updates), including affected-slice revalidation and mandatory protected-surface expertise | none | none |
| QUALITY-STANDARDS-R206 | Evidence-only Task update | Forbidden: creating another independent source-review gate | none | none |
| QUALITY-STANDARDS-R213 | A current lifecycle, parser or gate contract changes | Allowed: focused fixtures | none | none |
| QUALITY-STANDARDS-R214 | Fixtures for a changed invariant | Required: reuse focused valid/invalid cases | none | none |
| QUALITY-STANDARDS-R215 | Wording-only edits | Forbidden: requiring model execution or a second all-files sweep | none | none |
| QUALITY-STANDARDS-R216 | Always | Required: retain negative cases for authorization, ownership, symlinks and fail-closed execution | none | none |
| QUALITY-STANDARDS-R217 | A smaller suite | Forbidden: missing behavioral coverage | none | none |
| QUALITY-STANDARDS-R218 | Commit time | Required: check end-of-file and trailing whitespace read-only, Ruff format and Oxfmt with `--check` and markdownlint with `fix: false` | none | none |
| QUALITY-STANDARDS-R219 | A fix is needed | Required: run `check-text-style.py --write`, `ruff format`, `oxfmt` or `markdownlint-cli2 --fix` separately on named files, review the fix diff, restage only the needed files or hunks and commit normally | none | none |
| QUALITY-STANDARDS-R220 | Always | Forbidden: a checker adding unstaged content to the index on its own | none | none |
| QUALITY-STANDARDS-R221 | Always | Forbidden: adding a separate formatting tool | none | none |
| QUALITY-STANDARDS-R222 | Shared formatter and linter invocations | Required: `.pre-commit-config.yaml` owns them and registered project-local package scripts own their package scope | none | none |
| QUALITY-STANDARDS-R223 | Always | Forbidden: treating a config file alone as an executing owner | none | none |
| QUALITY-STANDARDS-R224 | Always | Forbidden: treating a syntax/security check as a formatter | none | none |
| QUALITY-STANDARDS-R225 | File scope | Required: keep one formatting owner per file scope | none | none |
| QUALITY-STANDARDS-R226 | File scope | Allowed: a scope with no formatter | none | none |
| QUALITY-STANDARDS-R227 | Check commands | Required: preserve authored source and use supported check options | none | none |
| QUALITY-STANDARDS-R228 | Agent-invoked all-files pre-commit runs | Required: use the controlled isolated final-QA boundary and report any resulting diff | none | none |
| QUALITY-STANDARDS-R229 | Normal automatic Git commit hooks | Forbidden: bypassing them | none | none |
| QUALITY-STANDARDS-R230 | Explicit fixes | Required: review them separately; a second formatting pass must be unchanged | none | none |
| QUALITY-STANDARDS-R231 | Python | Required: Ruff format is the formatter, `ruff check` the linter and ty the type checker, all registered hooks; `ruff.toml` and `ty.toml` pin their settings | none | none |
| QUALITY-STANDARDS-R232 | `ruff.toml` and `ty.toml` | Required: own the format settings and the selected lint and type rules with the measurement behind each selection and each exception | none | none |
| QUALITY-STANDARDS-R233 | Formatting settings | Required: pin them in the repository, not a tool default or machine version | none | none |
| QUALITY-STANDARDS-R234 | Repository-registered agent editor hook | Required: report formatting defects | none | none |
| QUALITY-STANDARDS-R235 | Repository-registered agent editor hook | Forbidden: rewriting files | none | none |
| QUALITY-STANDARDS-R236 | Explicit fix command | Allowed: format a file only in agreement with the registered owner | none | none |
| QUALITY-STANDARDS-R237 | A hook outside the repository that cannot be registered | Required: state the repository boundary in the tool's ignore file | none | none |
| QUALITY-STANDARDS-R238 | A file type that already has an owner | Forbidden: adding a second tool over it | none | none |
| QUALITY-STANDARDS-R239 | Registered formatter or linter | Required: carry a `files` selector naming the scope it owns | none | none |
| QUALITY-STANDARDS-R240 | Always | Forbidden: a tool reading more file types than its owner declares | none | none |
| QUALITY-STANDARDS-R241 | Validators | Forbidden: depending on where a line breaks | none | none |
| QUALITY-STANDARDS-R242 | An exemption from a line-break-sensitive check | Required: put it on the line as a stated marker | none | none |
| QUALITY-STANDARDS-R243 | Adopting or changing a formatter | Required: reformat the corpus once, in its own commit, after every check the reformatting would break is fixed | none | none |
| QUALITY-STANDARDS-R244 | A change alters approval or write authority, a secret/public or isolation boundary, destructive or migration behavior, concurrency, CI result integrity, or normative policy or shared-contract meaning | Required: classify it high-risk by its actual consequence and authority, and give it one independent read-only review by a reviewer who did not implement it, plus any boundary specialist review it needs; protected-path membership alone does not set the class or waive required evidence | none | none |
| QUALITY-STANDARDS-R245 | A change that is not high-risk changes executable code or tests | Required: classify it medium-risk and give it one primary read-only review in a fresh context by a reviewer who did not write it, against the governing criteria and recorded check results | none | none |
| QUALITY-STANDARDS-R246 | Any other change | Allowed: close it as low-risk with its focused checks and an author check that names what was compared and what was not checked; the author check is not called independent review | none | none |
| QUALITY-STANDARDS-R247 | The class is unclear | Required: take the higher class | none | none |
| QUALITY-STANDARDS-R248 | Selecting checks and review | Required: select the independent review the change risk needs and the minimum checks its changed owners select | none | none |
| QUALITY-STANDARDS-R249 | Always | Forbidden: repeating a full check sweep, mirroring boilerplate across documents or repeating a reviewer pass over unchanged input | none | none |
| QUALITY-STANDARDS-R250 | A validator fails | Forbidden: hiding the failure by deleting the check or the content it reports | none | none |
| QUALITY-STANDARDS-R251 | A validator fails because the check is excessive or wrong | Required: correct the check together with its canonical rule under R65-R69 | none | none |
| QUALITY-STANDARDS-R252 | Always | Forbidden: adding QA unrelated to the product's purpose | none | none |
| QUALITY-STANDARDS-R253 | Local-isolated readiness evidence | Required: keep a redacted summary of the actual run, separate from static check results, in the current Task | none | Task record |
| QUALITY-STANDARDS-R254 | A pull request labelled `size/xl` | Required: split it, or state in the pull request why it is one change; the label blocks no merge | none | none |

### 1. Documentation Quality Rubric

| Grade | Description | Requirements                                                           |
| :---- | :---------- | :--------------------------------------------------------------------- |
| A     | Elite       | Accurate routing, valid commands, no policy conflicts, SSoT alignment  |
| B     | Strong      | Mostly aligned with minor omissions                                    |
| C     | Functional  | Works but has clarity or coverage gaps                                 |
| D     | Weak        | Multiple stale references or ambiguous guidance                        |
| F     | Failing     | Hardcoded secrets, broken governance links, contradictory instructions |

Quality dimensions:

- Actionability: instructions are concrete and testable.
- Conciseness: avoid generic filler.
- Accuracy: references match current repository structure.

### 2. Security Baseline

- Never commit plaintext credentials, including in source-controlled configs.
- Prefer secret managers or mounted secret files.

The product's runtime security is owned by the product, not by this workspace
policy. Each former rule keeps its meaning at its product owner:

| Former rule | Product owner |
| --- | --- |
| QUALITY-STANDARDS-R8, R15 (network boundaries and isolation) | [REQ-0014-FR-0001](../../01.requirements/0014-standardize-infra-net.md) and [Service Interface Network Policy](../../05.operations/02.policies/02.gateway-and-networking/0111-service-interface-network.md) |
| QUALITY-STANDARDS-R9 (least-privilege runtime defaults) | [POL-0006-R43](../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md) |
| QUALITY-STANDARDS-R10 (central authentication) | [REQ-0002-FR-0001 and FR-0002](../../01.requirements/0002-auth.md), with the Keycloak choice in [02-Auth Keycloak Operations Policy](../../05.operations/02.policies/03.identity-and-access/0014-keycloak.md) |
| QUALITY-STANDARDS-R11 (least-privilege RBAC/ABAC) | [POL-0006-R45](../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md) |
| QUALITY-STANDARDS-R13 (Docker secrets or OpenBao flow) | [REQ-0003-FR-0001 and FR-0002](../../01.requirements/0003-security.md) and [POL-0006-R2](../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md) |
| QUALITY-STANDARDS-R14 (container hardening) | [POL-0006-R44](../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md), still a manual review expectation |
| QUALITY-STANDARDS-R16 (TLS at ingress) | [REQ-0001-FR-0001 and FR-0003](../../01.requirements/0001-gateway.md) |

A change to any of them selects its checks through the
[change-type verification matrix](0004-validation-routing.md#change-type-verification-matrix); the
retired rule IDs are not reused.

#### Bounded npm risk acceptance

No npm risk acceptance is active. The single bounded acceptance for
GHSA-vfj7-8cjw-p6xm was retired after GitHub withdrew the advisory on
2026-10-23; the audit of the only tracked npm lock is
`leaf.opsflow-smtp-npm-production-audit`, and the CI contract rejects an
`npm_audit_acceptance` record. A new acceptance needs a reviewed policy
amendment that names the advisory, locked chain, owner approval and an expiry
no more than 30 days after approval, with negative fixtures. An acceptance is
never a vulnerability fix or a branch protection bypass. Never use a skipped
audit, lower threshold, continue-on-error, blanket package exception or
omitted development audit.

Remote PR candidate validation and review by [risk](#11-review-risk) own candidate acceptance, while
main-push security remains a post-merge observation.

### 3. Reliability Baseline

- Recurring QA covers current document forms, templates, frontmatter, identity,
  relationships, links, lifecycle and preservation, plus this workspace's
  Docker/Compose services, configuration and operations contracts.
- A supporting parser, selector, style controller or release regression must
  prove one of those current contracts. An agent answer score, a past migration
  census or a completed Task's fixed hash is not a recurring quality contract.
- Remove event-specific expectations for a completed document's current
  status, wording or inventory, and contract assertions coupled only to a
  retired file, helper or symbol. Current Registry validators and meaningful
  boundary regressions own continuing guarantees; do not replace obsolete
  expectations with another permanent forbidden-name list. Generic preserved
  byte, recovery and compatibility proofs remain current contracts.
- Explicit Skill evaluation may retain paired task/output/scoring/aggregate
  evidence outside recurring repository QA. The evaluation README routes that
  evidence; agentic policy owns authority and stop conditions. A representative
  score is not whole-Skill coverage, runtime activation or Task acceptance.
- Behavior changes require focused failure reproduction and regression evidence.
  Wording-only changes require applicable content and style validation, not new
  implementation tests or a universal coverage percentage.
- **Coverage strategy (diff coverage + Node package floor)**: following Google
  Testing Blog diff-coverage best practices (measuring changed executable lines
  rather than blocking on legacy repository totals), changed Python files under
  `scripts/` can be measured locally or in focused checks with
  `python3 scripts/validation/check-python-diff-coverage.py --base-ref origin/main`
  (zero-dependency stdlib `trace` + `ast` diff-coverage report; advisory by
  default with `--min-coverage` opt-in enforcement). For Node packages,
  `OpsflowSmtp` keeps its 80% line/branch/function floor through
  `leaf.opsflow-smtp-node-coverage`. For rapid local pre-push and post-edit
  checks, `bash scripts/validation/verify-fast.sh --changed` validates residual
  temporary directories (`.workspace-tmp`, `.workspace`), touched Docker
  Compose dry-run configs, Conftest Rego policies, changed Python lint/tests,
  and `OpsflowSmtp` coverage.
- Runtime health, live smoke, operator acceptance, backup and restore evidence
  belong to their approved service Task. Compose render or static hardening does
  not prove any of them. R40 states when an incident may become `resolved`.
- Local-isolated readiness evidence (Compose readiness, sample-service supply
  chain and local delivery) is an actual run, distinct from a static check
  result; the current Task keeps a redacted summary of it. When and how those
  lanes run is owned by
  [Validation routing](0004-validation-routing.md#observed-cost-and-readiness-lanes).
- Optimize QA in this order: remove duplicate leaves; separate document
  content checks from validator regression tests; share parsing and Git reads
  within one run; select by change impact; reuse only a provably equivalent
  narrow result, matched on the full execution identity under the
  [Execution Boundary](0004-validation-routing.md#execution-boundary); a difference in any part makes it a new observation. Compare a
  reproducible measure before and after (run time, wait, installs, call count,
  CPU, or cost); never call a change faster
  without a number, and do not start with a large global cache or a new gate.
- A non-functional requirement names one ISO/IEC 25010 quality
  characteristic and a measure in the ISO/IEC 25023 sense: what is measured,
  the unit, the environment, and the acceptance value. The Requirement
  template carries that line. A characteristic left out states why it does
  not apply, and no threshold is forced on every project. This adds no
  separate compliance gate.
- Retire one-time QA in this order: transfer a continuing guarantee to its
  current owner; remove callers and registration; remove exclusive helpers,
  fixtures and tests; preserve useful actual results in existing Task/history.
- Stage 98 holds only the deprecated durable records that the
  [documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement)
  admits (R213), and none today. Its Stage 98-specific check is corpus lifecycle
  occupancy, which fails on any other tracked file except the README; the README is
  checked like any other README. No archive integrity, retention, recovery,
  Tombstone, migration-ledger or archive-link check exists.
- Shared implementation libraries under `scripts/lib/` and executable QA
  owners retain meaningful test evidence. A nonmutating companion library
  outside that shared surface may be retained through a proven current
  consumer without creating a dedicated purpose-excluded QA suite. Mutation,
  missing consumers, unsafe paths and invalid import claims remain rejected
  by the manifest contract; this grants no runtime acceptance.
- A library's behavioral evidence is judged by its tracked, admitted test owner
  and actual API/fixture use. Directory mirroring is the default organization,
  not a second mandatory evidence source. A registered cross-module or
  entrypoint test may own that behavior without a duplicate library smoke.
  Source-token bans, test-of-test census scans and retired filename assertions
  do not substitute for current mutation, preservation or parser behavior.
- Age, filenames, test counts and failing results alone are not deletion
  criteria. A removed check must have a disposition and any continuing owner.
  Failed required checks remain failures until repaired or deliberately retired
  under the approved contract.
- When an implementation contradicts its canonical rule, record the conflict,
  the decision and the change order in the current Task, or in the change
  description when no Spec applies, and change the
  producer, reader, schema, current guidance and tests in one logical change.
  Never make the check pass by editing only its test expectation or by only
  relaxing the rule, and never adopt an unapproved test constant as policy.
  Changing the canonical rule itself needs its owner's approval under
  [approval boundaries](0001-approval-boundaries.md#authorization-source-and-records).
- Select the independent review the change risk needs and the minimum checks
  its changed owners select. Do not repeat a full check sweep, mirror
  boilerplate across documents, or repeat a reviewer pass over unchanged
  input, and do not add QA unrelated to the product's purpose.
- Never hide a validator failure by deleting the check or the content it
  reports. When the check itself is excessive or wrong, correct it together
  with its canonical rule as above.

### 4. Execution Boundary

Which checks run at which boundary, how often, and the heavy-check and full-audit budgets are owned by [Validation routing](0004-validation-routing.md).

#### Canonical delivery phase matrix

The delivery phase matrix and the Git-event check stages are owned by [Validation routing](0004-validation-routing.md#canonical-delivery-phase-matrix).

### 8. Workflow and Language Routing

- Follow the sole load order in [bootstrap](../../../.agents/governance/bootstrap.md#canonical-load-order).
- Follow repeatable orchestration in [workflows](../../../.agents/governance/workflows.md).
- Apply the document language priority in
  [document language](../03.process/0003-documentation-protocol.md#document-language) and the
  README navigation rule in
  [README navigation](../03.process/0003-documentation-protocol.md#readme-navigation).
- Resolve write permission through [approval boundaries](0001-approval-boundaries.md).

### 9. Completion Routing

Use only [before completion](0003-task-checklists.md#before-completion). Its conditional
harness, evidence, documentation, and controlled-gate clauses determine which
quality checks apply. PR-specific completion remains owned by the Completion
Gate in [GitHub governance](../03.process/0005-github-governance.md#7-completion-gate-github-specific).

### 6. Generated-Artifact Freshness

Some artifacts are generated from repository content and must be regenerated as
part of QA before completion. Treat regeneration as a verification step, not an
optional cleanup.

- **Generated path indexes**: none exist. The repo-local LLM Wiki and its two
  tracked outputs were retired on 2026-09-10 with their generator, so adding,
  removing, or renaming a document no longer carries a regeneration step.
- **Knowledge graph**: `graphify-out/` is local generated intelligence and is
  not tracked. `.gitignore` governs the whole directory, so a rebuild produces
  no diff, needs no commit, and cannot conflict with the `pre-commit`
  intermediate stash. Refresh it with one-shot `graphify update .` when the CLI
  is available, which costs no API tokens, and report when it is skipped. Do not
  re-track it: a rebuild replaced a 148 MiB blob on every graph-touching commit,
  and a clone can regenerate it. The `pre-commit` file hooks still carry
  `exclude: '^graphify-out/'` so a formatter never reaches the working copy.
- **General rule**: never hand-edit a generated artifact to pass a check. Re-run
  its generator and commit the generated result as a separate logical unit.

#### Review and Evidence-Update Reuse

Final review and evidence-update reuse follow
[Workflows](../../../.agents/governance/workflows.md#review-scope-and-evidence-updates), including affected
slice revalidation and mandatory protected-surface expertise. An evidence-only
Task update does not create another independent source-review gate.

#### Fixture Ownership

Focused fixtures are appropriate when a current lifecycle, parser or gate
contract changes. Reuse focused valid/invalid cases for the changed invariant; do not
require model execution or a second all-files sweep for wording-only edits.
Retain negative cases for authorization, ownership, symlinks, and fail-closed
execution. A smaller suite must not mean missing behavioral coverage.

### 10. Formatting and Linting Ownership

At commit time, end-of-file and trailing whitespace are checked by
read-only checkers, Ruff format and Oxfmt run with `--check`, and markdownlint with `fix: false`. When a fix is needed, run the
registered `scripts/validation/check-text-style.py --write`,
`ruff format`, `oxfmt`, or `markdownlint-cli2 --fix` separately on named files.
Review the fix diff, restage only the needed files or hunks, and commit
normally. A checker must never add unstaged content to the index on its own,
and no separate formatting tool is added.

- `.pre-commit-config.yaml` owns shared formatter and linter invocations;
  registered project-local package scripts own their actual package scope.
  A config file alone does not establish an executing owner. Formatting rewrites
  bytes; linting reports defects, and a syntax/security check is not a formatter.
  Keep one formatting owner per file scope; a scope can have no formatter.
- Check commands must preserve authored source. Use supported check options;
  Agent-invoked all-files pre-commit runs use the controlled isolated final-QA
  boundary and report any resulting diff. Normal automatic Git commit hooks
  retain their existing authorization and must not be bypassed. Explicit
  fixes are reviewed separately and a second formatting pass must be unchanged.
  Ruff format is the Python formatter and `ruff check` is the Python linter.
  Both are registered hooks and both are pinned in `ruff.toml`, which owns the
  format settings and the selected lint rules with the measurement behind each
  selection and each exception. ty is the Python type checker; `ty.toml` names
  each rule that stays off and why. Only `ty: ignore[rule]` silences a finding;
  a mypy-style `type: ignore` does nothing. No other Python linter, formatter or type
  checker is used.
  Oxfmt is the JavaScript and TypeScript formatter and Oxlint is their linter,
  pinned in `.oxfmtrc.json` and `.oxlintrc.json`. Oxfmt also owns the line
  endings, trailing whitespace and final newline of those files, so the generic
  text checks exclude them. ESLint and Prettier are not used. JavaScript inside
  an n8n workflow JSON or a Python generator has no formatter.
- Formatting settings are pinned in the repository, not left to a tool default
  or to whichever version a machine has. `ruff.toml` pins Python and
  `.oxfmtrc.json` JavaScript and TypeScript.
- A repository-registered agent editor hook reports formatting defects and
  does not rewrite files.
  An explicit fix command may format a file only in agreement with the
  registered owner. Where a hook lives outside the repository and cannot be registered,
  the repository states its own boundary in the tool's ignore file. Oxfmt reads a
  `.prettierignore` too, so none may exist here.
- Do not add a second tool over a file type that already has an owner. Two
  formatters on one file type is a conflict, not redundancy.
- A registered formatter or linter carries a `files` selector that names the
  scope it owns. A tool that reads more file types than its owner declares is
  the same defect as a second owner: `ruff format` also reformats Python
  fenced inside Markdown, and invoked without that selector it rewrote a
  frozen archive body. The selector, not the invoker's memory, is the boundary.
- A validator must not depend on where a line breaks. A check that a formatter
  can break was satisfied by typography rather than by content, and the
  exemption belongs on the line as a stated marker.
- Adopting or changing a formatter reformats the corpus once, in its own
  commit, after every check that the reformatting would break is fixed.

### 11. Review Risk

Every change gets the review its risk class requires (R244-R247). Classify
actual consequence and authority, not the filename, line count or membership
of a protected path. A change is high-risk when it alters approval or write
authority, a secret/public or isolation boundary, destructive or migration
behavior, concurrency, CI result integrity, or normative policy or
shared-contract meaning. A validator, gate, hook, role or Registry change with
one of those effects is high-risk; a correction that changes none is not
high-risk merely because of its location.

A remaining executable-code or test change, such as a non-destructive
operations command, narrow parser or document-relation logic, is medium-risk.
Other nonnormative changes are low-risk: an ordinary document or README
correction, or a fact-checked Task evidence or acceptance record that changes
no rule, criterion, scope or approval meaning.

The [protected-surface evidence](0001-approval-boundaries.md#protected-surfaces), explicit
specialist-review duties and operator authorizations still apply at their
own boundaries. Classification does not waive them or authorize an operation.
An already authorized commit, push, PR or merge does not by itself change the
source risk or require another review of unchanged source. Actual operational
execution remains separate from source review and owner acceptance.

A high-risk change gets one independent review, with any boundary specialist
review it needs. A medium-risk change gets one primary review against the
governing criteria and the recorded check results, with no specialist unless
an actual boundary appears. A low-risk change closes with its focused checks
and an author check. A reviewer does not rerun a check whose input is
unchanged, and an evidence-only commit after review needs no new review. A
review run after merge is recorded as such, and its findings are fixed or
recorded in the owning Task. How an agent selects, dispatches and enforces a
read-only reviewer is the agent procedure in
[workflows](../../../.agents/governance/workflows.md#review-risk).

Formatting, static linting, commit-message grammar, secret scanning and schema
or metadata contracts are owned by installed Git hooks and `candidate-quality`;
reviewers verify those recorded outcomes rather than re-checking style manually,
and focus on specification alignment, security and isolation boundaries, logic
and test adequacy, maintainability and rollback readiness. PR triage labels
(`review/protected-surface`, `review/ci-qa-definition` in `.github/labeler.yml`
and automated `size/xs`..`size/xl` labels computed in `.github/workflows/pr-labeler.yml`
excluding lockfiles and `graphify-out/`) flag high-attention surfaces and
oversized diffs early, while actual consequence and authority remain the
normative risk classifier under R244. A pull request at `size/xl` is split, or
says why it is one change, because a reviewer reads a large diff less closely;
the label itself blocks nothing.

## 단계별 검증 매트릭스 (Commit · Push · PR · Merge)

### 5. Change-Type Verification Matrix

The change-unit to check matrix is owned by [Validation routing](0004-validation-routing.md#change-type-verification-matrix); the evidence meaning below stays here.

A PASS check is not criterion acceptance, authorization, integration or runtime
activation. ACCEPTED_RISK remains a typed security exception with its original
expiry, not a vulnerability fix or live service success. No synthetic fixture
proves arbitrary agent prose or provider performance. Missing required evidence
remains FAIL, BLOCKED, NOT_RUN or unverified as applicable. Independent review
reads the exact diff, contract and actual results; the current Task owns it.

### Limits

Four rules name a check that rejects or fails a violation (R17, R40, R52, R56); every other rule names none.

- Documentation grading and the security baseline (R1-R7, R12) name no check; R8-R11 and R13-R16 moved to their product owners and are not reused.
- npm audit, new acceptances and candidate ownership (R18-R23) name no check; only R17 is tied to the CI contract.
- Reliability scope, Skill evaluation, test evidence, QA optimization and non-functional requirements (R24-R39, R41-R50) name no check; R40 is tied to the operations catalog check.
- QA retirement, Stage 98 README, library evidence, check removal and contradiction handling (R51, R53-R55, R57-R69) name no check; R52 is tied to the corpus lifecycle occupancy check and R56 to the manifest contract, and the policy states that no archive integrity, retention, recovery, Tombstone, migration-ledger or archive-link check exists.
- R70-R158, R173-R204 and R207-R212 moved to [Validation routing](0004-validation-routing.md) as VALIDATION-ROUTING-R1-R127 and are not reused here.
- Workflow, language and completion routing and generated artifacts (R159-R172) name no check.
- Review reuse and fixture ownership (R205-R206, R213-R217) name no check.
- Formatting and linting ownership (R218-R243) names no check.
- Review risk (R244-R247) names no check; the review itself is the evidence.
- Check selection, validator failures, purpose-bound QA and readiness evidence, and the pull request size rule (R248-R254) name no check.
- Rules stated under 단계별 검증 매트릭스/Mechanisms (the evidence meaning after the matrix pointer) are outside the table.

## 실패 처리 및 예외 기준

No exception is granted here; a separately authorized operation follows [Approval boundaries](0001-approval-boundaries.md).

### Ownership

`@buenhyden` approves changes; `rules-engineer` reviews them ([approval boundaries](0001-approval-boundaries.md#authorization-source-and-records)).

#### Review Triggers

Changes land in place with Task evidence; related documents:

- [Validation routing](0004-validation-routing.md)
- [GitHub governance](../03.process/0005-github-governance.md)
- [Agentic policy](../../../.agents/governance/agentic.md)
- [Git workflow](../03.process/0004-git-workflow.md)
