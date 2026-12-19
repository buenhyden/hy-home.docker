---
title: "Validation Routing"
version: "2.3.0"
type: "governance/workspace-quality-standard"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-19"
artifact_id: "WS-QUA-0004"
created: "2026-12-01"
---

# Validation Routing

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

#### Objective

Route each change unit to the checks that consume it, and fix when, where and how often each check runs.

#### Authority

This policy is the canonical owner of change-unit to check routing, the checks that run at commit, push, pull request, merge and after, heavy-check frequency and time budgets, and full-audit frequency under [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence).

#### Applies To

Change-unit check selection, Git-event check stages, local, hosted and post-merge check boundaries, heavy-check and full-audit frequency and budgets.

#### Exclusions

None: this document states no exclusion.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 품질 속성과 위험 등급

##### Rules

###### Requirements
<!-- core-payload-level:4 -->

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| VALIDATION-ROUTING-R1 | Authoring | Allowed: explicit formatting may write eligible authored files | none | none |
| VALIDATION-ROUTING-R2 | Authoring | Allowed: focused RED/GREEN and selected read-only lint to diagnose a change | none | none |
| VALIDATION-ROUTING-R3 | Authoring | Required: observe actual installed Git hooks separately from tracked configuration | none | none |
| VALIDATION-ROUTING-R4 | Always | Forbidden: SKIP, fake CI variables or `--no-verify` | none | none |
| VALIDATION-ROUTING-R5 | Local implementation verification | Required: the workflow contract's typed `public_gate.local_only_gate_ids` owns local preflight, local diff hygiene, pre-commit wrapper regressions and full local links | none | none |
| VALIDATION-ROUTING-R6 | Closed hosted-unit set | Required: CI gate-contract, Compose-baseline, hook-rule, Conftest policy-verify, execution-environment and repository-integrity regressions run in both selected local verification and hosted candidate validation | none | none |
| VALIDATION-ROUTING-R7 | Inspecting the complementary local-only plan | Required: use `scripts/validation/run-ci-gate.py --profile changed --local-only --explain` | none | none |
| VALIDATION-ROUTING-R8 | A changed owner selects a promoted regression | Required: run `scripts/validation/run-ci-gate.py --profile changed --explain`, then the same command without `--explain` once on the final implementation input | none | none |
| VALIDATION-ROUTING-R9 | Execution route | Required: the shared runner and registered path owners remain the execution route | none | none |
| VALIDATION-ROUTING-R10 | Always | Forbidden: a parallel wrapper or command inventory | none | none |
| VALIDATION-ROUTING-R11 | Result-only Task additions | Required: minimum document checks | none | none |
| VALIDATION-ROUTING-R12 | After commit or push | Forbidden: repeating the local full profile | none | none |
| VALIDATION-ROUTING-R13 | Candidate acceptance | Required: remote PR QA through `scripts/validation/run-ci-gate.py --profile changed` | none | none |
| VALIDATION-ROUTING-R14 | Candidate acceptance | Required: inspect the selected plan and prerequisites before execution | none | none |
| VALIDATION-ROUTING-R15 | Every hosted context | Required: exclude the typed local-only leaves | none | none |
| VALIDATION-ROUTING-R16 | Closed hosted-unit set in hosted contexts | Required: only the PR context admits it; push, initial-push and manual-dispatch contexts exclude it | none | none |
| VALIDATION-ROUTING-R17 | Before installing PR-controlled dependencies | Required: capture the immutable GitHub event and merge SHA, the raw two-parent merge topology, the absolute system Git executable and the configured Python interpreter | none | none |
| VALIDATION-ROUTING-R18 | The capture step | Required: use the fixed system Bash path | none | none |
| VALIDATION-ROUTING-R19 | Prerequisite selection and gate execution | Required: match the captured identity, ignore replacement refs and reject mutable event, SHA or PATH disagreements before contract loading or changed-path selection | none | none |
| VALIDATION-ROUTING-R20 | Always | Forbidden: treating the capture binding as making candidate source, installed dependencies or interpreter files immutable | none | none |
| VALIDATION-ROUTING-R21 | Candidate acceptance | Required: review and the actual hosted result remain acceptance inputs | none | none |
| VALIDATION-ROUTING-R22 | Changes to the workflow contract, Compose baselines, Airflow SQL, n8n workflows and their registered owners | Required: select the applicable hosted regression leaf | none | none |
| VALIDATION-ROUTING-R23 | A selected hosted regression leaf | Required: a nonzero leaf result fails the candidate | none | none |
| VALIDATION-ROUTING-R24 | Remote QA | Required: retain actual document content and catalog, diff/style/commit, machine contracts, selected Docker/security, frontend build/HTTP/browser integration and actual release configuration checks | none | none |
| VALIDATION-ROUTING-R25 | Mocked release/service/supply-chain negative cases | Required: keep them intact and selected locally; hosted PRs do not execute those unit behaviors | none | none |
| VALIDATION-ROUTING-R26 | Optional native Compose cases | Allowed: remain explicit skips or separately authorized observations | none | none |
| VALIDATION-ROUTING-R27 | Hosted Compose-baseline unit leaf | Forbidden: starting HOME resources or turning a skipped native case into a pass | none | none |
| VALIDATION-ROUTING-R28 | Candidate acceptance | Required: production guards and independent exact-source review still apply | none | none |
| VALIDATION-ROUTING-R29 | Mixed unit/corpus commands | Required: distinct registered gate IDs and closed modes | none | none |
| VALIDATION-ROUTING-R30 | Invocation identity | Required: include argv | none | none |
| VALIDATION-ROUTING-R31 | Always | Forbidden: discarding actual corpus checks with a unit leaf | none | none |
| VALIDATION-ROUTING-R32 | Local implementation PASS | Required: it is separate evidence | none | none |
| VALIDATION-ROUTING-R33 | Local implementation PASS | Forbidden: using it to satisfy or bypass the remote candidate | none | none |
| VALIDATION-ROUTING-R34 | Final source input before result-only Task evidence recording | Required: `check-document-links.py --mode all` owns local-only read-only link validation | none | none |
| VALIDATION-ROUTING-R35 | Before submission | Required: record the bound source/base/history and result in the Task | none | Task record |
| VALIDATION-ROUTING-R36 | Remote PR and hosted plans | Required: exclude the full link validation leaf (`leaf.docs-traceability`); the changed-scope `leaf.docs-reference-direction` is the lightweight hosted link check | none | none |
| VALIDATION-ROUTING-R37 | Result-only Task additions | Required: minimum document checks and scoped validation of any new or changed link destinations | none | none |
| VALIDATION-ROUTING-R38 | Result-only Task additions | Forbidden: repeating the whole link corpus | none | none |
| VALIDATION-ROUTING-R39 | Local focused feedback | Forbidden: treating it as hosted evidence or a trigger for another candidate aggregate | none | none |
| VALIDATION-ROUTING-R40 | After the reviewed change is staged | Required: the read-only pre-commit and commit-msg hooks observed on a normal `git commit` check the final index, configuration and message | none | none |
| VALIDATION-ROUTING-R41 | Hook installation and execution confirmed | Forbidden: running the same hooks by hand first | none | none |
| VALIDATION-ROUTING-R42 | Installed delivery unconfirmed or separate diagnosis needed | Required: `scripts/validation/run-ci-precommit.sh --mode local-staged` checks an isolated copy of the same registered pins and index | none | none |
| VALIDATION-ROUTING-R43 | Change to the isolated copy, or source or index drift | Required: treat it as a failure | none | none |
| VALIDATION-ROUTING-R44 | Always | Forbidden: bypassing the normal hooks | none | none |
| VALIDATION-ROUTING-R45 | On failure | Required: fix explicitly, review the diff, restage and commit normally again | none | none |
| VALIDATION-ROUTING-R46 | The index changes | Forbidden: reusing an earlier result | none | none |
| VALIDATION-ROUTING-R47 | Always | Required: keep the effective secret guard and the user-global hooks | none | none |
| VALIDATION-ROUTING-R48 | PR candidate | Required: run the same controller with `--mode pr-merge` on its authenticated merge input before accepting selected builds | none | none |
| VALIDATION-ROUTING-R49 | Style controller modes | Required: run every hook on an isolated copy; a fixer without a check mode may change only that copy, which fails the run. In both `pr-merge` and `local-staged` modes a hook that pre-commit would skip because no changed or staged file matches it is removed before environment installation, using pre-commit's own hook definitions, classifier and changed/staged file list | none | none |
| VALIDATION-ROUTING-R50 | Always | Forbidden: replacing the server result with a local staged PASS | none | none |
| VALIDATION-ROUTING-R51 | Build steps in the candidate | Required: consume the controller result rather than calling style twice | none | none |
| VALIDATION-ROUTING-R52 | Future deployment | Required: successful server lint/format evidence for its exact promoted revision and configuration before deployment | none | none |
| VALIDATION-ROUTING-R53 | Future deployment with changed inputs | Required: a new server check | none | none |
| VALIDATION-ROUTING-R54 | Both style-controller modes | Required: use a hook's check mode where it has one, run every hook that has input on an isolated copy and preserve source bytes | none | none |
| VALIDATION-ROUTING-R55 | Always | Required: keep formatting and validation as separate purposes | none | none |
| VALIDATION-ROUTING-R56 | Always | Forbidden: direct Agent `pre-commit run` | none | none |
| VALIDATION-ROUTING-R57 | Controlled all-files wrapper | Allowed: use it as an explicitly approved authoring/maintenance lane | none | none |
| VALIDATION-ROUTING-R58 | Controlled all-files wrapper | Forbidden: using it as routine PR QA | none | none |
| VALIDATION-ROUTING-R59 | Identical leaf within one run | Required: deduplicate using input/index/base/history, configuration, toolchain, mode, environment, trust, guarantee and consumer | none | none |
| VALIDATION-ROUTING-R60 | Reusing a result | Required: all identity parts match | none | none |
| VALIDATION-ROUTING-R61 | Always | Forbidden: interchanging staged, PR merge and main/security inputs | none | none |
| VALIDATION-ROUTING-R62 | Within one invocation | Allowed: share parsed immutable Git input | none | none |
| VALIDATION-ROUTING-R63 | Changed inputs or runs | Forbidden: caching working-tree bytes and acceptance | none | none |
| VALIDATION-ROUTING-R64 | Before required execution | Required: Task planning records selected tools, available execution permissions, numeric budget or UNKNOWN, timeout and failure owner | none | Task record |
| VALIDATION-ROUTING-R65 | Missing prerequisites | Required: block that lane | none | none |
| VALIDATION-ROUTING-R66 | A small document-only plan | Forbidden: unrelated tools blocking it | none | none |
| VALIDATION-ROUTING-R67 | Always | Required: preserve bounded process, pipe and descendant cleanup | none | none |
| VALIDATION-ROUTING-R68 | Always | Forbidden: hiding environment failures by skipping cleanup | none | none |
| VALIDATION-ROUTING-R69 | Each Git boundary | Required: use the automatic owner and distinct evidence given in the canonical delivery phase matrix | none | none |
| VALIDATION-ROUTING-R70 | The twelve Git-stage cells | Required: bind each in the Git Action Stages section of this policy as Run, Observe, Reuse or Not applicable | none | none |
| VALIDATION-ROUTING-R71 | Always | Required: keep Git event, SDLC stage and document stage as separate axes | none | none |
| VALIDATION-ROUTING-R72 | A check | Required: name the event and revision it binds to | none | none |
| VALIDATION-ROUTING-R73 | A check that runs after its event | Required: it observes and reports | none | none |
| VALIDATION-ROUTING-R74 | A check that runs after its event | Forbidden: blocking that event or describing it as having blocked that event | none | none |
| VALIDATION-ROUTING-R75 | Workflow triggers without an approved merge queue | Forbidden: declaring a `merge_group` trigger | workflow contract rejects the trigger | none |
| VALIDATION-ROUTING-R76 | Job identities, DAG and path-to-root selection | Required: the machine workflow contract owns them | none | none |
| VALIDATION-ROUTING-R77 | Ordinary documents | Required: retain profile, parent and lifecycle/content checks remotely, plus operating catalog checks for operations documents | none | none |
| VALIDATION-ROUTING-R78 | Link validation | Required: full link validation belongs only to the local lane; deterministic link direction of changed documents runs remotely in `leaf.docs-reference-direction` | none | none |
| VALIDATION-ROUTING-R79 | Wording changes | Forbidden: selecting Compose, service, hook, tool or implementation regression suites | none | none |
| VALIDATION-ROUTING-R80 | Compose, service, hook, tool or implementation regression suites | Required: follow their actual changed owners | none | none |
| VALIDATION-ROUTING-R81 | Frontend checks | Required: follow the frontend project, not every script or workflow edit | none | none |
| VALIDATION-ROUTING-R82 | Unknown paths | Required: fail closed, including rename/delete evidence | none | none |
| VALIDATION-ROUTING-R83 | Inspecting selection | Allowed: `--explain` without executing a leaf | none | none |
| VALIDATION-ROUTING-R84 | Always | Forbidden: a wrapper creating a second orchestration inventory | none | none |
| VALIDATION-ROUTING-R85 | PR workflow | Required: keep it present without path/commit skips | none | none |
| VALIDATION-ROUTING-R86 | A missing required check | Allowed: remain pending | none | none |
| VALIDATION-ROUTING-R87 | Title edits | Forbidden: cancelling revision validation | none | none |
| VALIDATION-ROUTING-R88 | CodeQL and external security integrations | Forbidden: treating source edits as proof that their server-side settings changed | none | none |
| VALIDATION-ROUTING-R89 | Actual protection settings | Required: approved mutation and authenticated read-back | none | none |
| VALIDATION-ROUTING-R90 | Rendering the public suite-to-validator mapping | Required: use `python3 scripts/validation/run-ci-gate.py --profile changed --explain` without execution | none | none |
| VALIDATION-ROUTING-R91 | Public runner | Forbidden: a duplicated child-command inventory | none | none |
| VALIDATION-ROUTING-R92 | Current operational, architecture and infrastructure README bodies | Forbidden: unjustified runtime-pin duplication | `repo-contracts` gate blocks it | none |
| VALIDATION-ROUTING-R93 | Runtime pins | Required: Compose and Dockerfile declarations own exact runtime pins | none | none |
| VALIDATION-ROUTING-R94 | `infra/tech-stack.versions.json` | Forbidden: treating the curated projection as a second authored authority | none | none |
| VALIDATION-ROUTING-R95 | Narrative documents | Required: link the relevant pin sources | none | none |
| VALIDATION-ROUTING-R96 | Compatibility, advisory, workaround, migration or historical literals | Required: state their concrete reason through the Stage 99 exception contract | none | none |
| VALIDATION-ROUTING-R97 | Current implementation claims | Required: remain subject to drift checks | none | none |
| VALIDATION-ROUTING-R98 | Historical and migration boundaries | Forbidden: rewriting them to match a newer pin | none | none |
| VALIDATION-ROUTING-R99 | Document frontmatter versions | Required: are independent of runtime pins | none | none |
| VALIDATION-ROUTING-R100 | Remote PR QA | Required: use the same public entrypoint and suite manifest; execution context determines leaf eligibility | none | none |
| VALIDATION-ROUTING-R101 | Always | Forbidden: treating a local focused or `full` result as proof of a hosted result | none | none |
| VALIDATION-ROUTING-R102 | Always | Forbidden: faking GitHub environment variables to invoke CI-only wrappers locally | none | none |
| VALIDATION-ROUTING-R103 | Missing tools or unexecuted checks | Required: record them explicitly | none | none |
| VALIDATION-ROUTING-R104 | Always | Forbidden: treating absence or a skipped check as a PASS | none | none |
| VALIDATION-ROUTING-R105 | A LOCAL run | Required: record a result only on the same toolchain as the hosted controller (interpreter version and controller lock packages) | runner toolchain check fails with `ci-gate-local-toolchain` without running | none |
| VALIDATION-ROUTING-R106 | Python build | Required: the build matching hosted is the Ubuntu release from `actions/python-versions` | none | none |
| VALIDATION-ROUTING-R107 | Python build | Forbidden: a build without the memfd seal constants, such as a uv standalone build | none | none |
| VALIDATION-ROUTING-R108 | `--explain` | Allowed: skip the toolchain check because it is not a run | none | none |
| VALIDATION-ROUTING-R109 | Local runner | Required: validate `.github/workflow-contract.yml` and the registered workflow definitions through `scripts/validation/check-github-workflow-contract.py` | none | none |
| VALIDATION-ROUTING-R110 | Every public context | Required: the `leaf.local-tech-stack-version-drift` leaf owns version drift detection | none | none |
| VALIDATION-ROUTING-R111 | Public runner | Required: admit only the authenticated `--mode pr-merge` invocation | none | none |
| VALIDATION-ROUTING-R112 | `--mode local-staged` | Required: keep it separate from aggregate QA and use it when installed hook delivery is unconfirmed or diagnosis is needed | none | none |
| VALIDATION-ROUTING-R113 | Always | Forbidden: isolated wrapper regressions substituting for an observed local or hosted execution | none | none |
| VALIDATION-ROUTING-R114 | `full` | Required: run it only as an explicitly scoped comprehensive audit | none | none |
| VALIDATION-ROUTING-R115 | Always | Forbidden: treating `full` as a commit, feature-push, PR, main or release completion ritual | none | none |
| VALIDATION-ROUTING-R116 | Before running `full` | Required: record selected context, tools, budget or UNKNOWN and approval | none | none |
| VALIDATION-ROUTING-R117 | LOCAL full | Required: include the registered local units and content checks | none | none |
| VALIDATION-ROUTING-R118 | Hosted contexts running full | Required: exclude local-only units and links | none | none |
| VALIDATION-ROUTING-R119 | Always | Forbidden: treating a modeled full plan as proof that a workflow executes it | none | none |
| VALIDATION-ROUTING-R120 | Unknown changed inputs | Required: expand fail-closed within their actual context | none | none |
| VALIDATION-ROUTING-R121 | After successful selected verification | Forbidden: an unconditional full run | none | none |
| VALIDATION-ROUTING-R122 | A gate | Required: own one current invariant, not a historical document count, copied command list or Task's observed commit | none | none |
| VALIDATION-ROUTING-R123 | Ownership split | Required: the workflow manifest owns composition, agent governance owns approval and completion policy and Stage 99 owns document structure | none | none |
| VALIDATION-ROUTING-R124 | Provider adapter and PR template | Required: refer to these owners rather than adding another unconditional full run or independent checklist | none | none |
| VALIDATION-ROUTING-R125 | Every leaf in `.github/workflow-contract.yml` | Required: name a resolving canonical policy heading in `rule_owner` under `.agents/governance/` or `docs/00.workspace/01.project/`, `03.process/`, `04.quality/` | workflow contract fails a leaf without a resolving `rule_owner` | `UNOWNED` in `run-ci-gate.py --crosswalk` |
| VALIDATION-ROUTING-R126 | Both public profiles | Required: use one Compose leaf that validates every declared selection independently, including port-collision checks | none | none |
| VALIDATION-ROUTING-R127 | An explicit operator-selected Compose combination | Required: belongs to the standalone Compose validator, not a second required leaf with the same command | none | none |
| VALIDATION-ROUTING-R128 | Local execution | Required: explicit formatting, focused RED/GREEN, message validation and read-only diagnostic checks, selected by the shared execution boundary | none | none |
| VALIDATION-ROUTING-R129 | Remote PR | Required: the public changed entrypoint owns aggregate candidate QA once | none | none |
| VALIDATION-ROUTING-R130 | Feature push | Forbidden: repeating aggregate candidate QA | none | none |
| VALIDATION-ROUTING-R131 | Remote PR required check | Required: keep required selection inside an always-present PR workflow rather than path-skipping the required check | none | none |
| VALIDATION-ROUTING-R132 | Main | Required: treat merged-revision security/SARIF as a distinct observation, not a second candidate run | none | none |
| VALIDATION-ROUTING-R133 | Manual release producer | Required: run it only once the user names its exact version and trusted main revision | none | none |
| VALIDATION-ROUTING-R134 | Local checks, selected public suites and skipped-check rationale | Required: use the shared change-type verification matrix | none | none |
| VALIDATION-ROUTING-R135 | Always | Forbidden: this policy defining a second matrix or additional provider-specific gates | none | none |
| VALIDATION-ROUTING-R136 | PR-related work | Required: record local command results separately from hosted run IDs, head commits, job conclusions, required reviews and observed protection settings | none | none |
| VALIDATION-ROUTING-R137 | Missing tool, unexecuted check or unavailable remote observation | Required: keep it explicitly blocked, skipped with a reason, or unverified | none | none |
| VALIDATION-ROUTING-R138 | Missing tool, unexecuted check or unavailable remote observation | Forbidden: treating it as passing evidence | none | none |
| VALIDATION-ROUTING-R139 | Task completion | Forbidden: citing a CI-only gate alone when a cheap local check is available | none | none |
| VALIDATION-ROUTING-R140 | Task completion | Forbidden: letting a local-only check replace required protected-branch gates | none | none |
| VALIDATION-ROUTING-R141 | Opening or updating a PR | Required: run focused authoring checks and inspect the selected prerequisites | none | none |
| VALIDATION-ROUTING-R142 | The same declared input and trust boundary | Forbidden: repeating the aggregate QA the remote PR candidate owns before push or after merge | none | none |
| VALIDATION-ROUTING-R143 | A narrower path whose real consumers are known, inside a broad changed-path rule | Required: give it its own suite and root rule naming those consumers and list it in the broad rules' `exclude_prefixes`, so a change confined to it selects its consumers instead of the broad suites; an excluded prefix must lie inside the broad rule and be owned exactly by another rule | `ci_gate_contract.py` refuses an excluded prefix without its own rule; `test_ci_gate_contract` | none |
| VALIDATION-ROUTING-R144 | Moving tests out of a broad leaf into a consumer leaf | Required: keep the new leaf a child of every aggregate that reached the old one, so the broad changes that ran them still do, and keep each module reached exactly once by the full profile | `test_surface_ownership`; `test_ci_gate_contract` | none |
| VALIDATION-ROUTING-R145 | A gate whose check reports only listed pending-disposition references (the hosted `leaf.docs-reference-direction` and the local-only `leaf.docs-traceability`) | Required: exit 3 through `--pending-exit-code 3` and record `PENDING_DISPOSITION` in the evidence, never PASS; the required verdict accepts only PASS and PENDING_DISPOSITION, so any FAIL, ERROR or NOT_RUN still fails, and local runs without the flag keep exit 0 | `ci_gate_evidence.py`, `ci_gate_runner.py`; `test_ci_gate_evidence`, `test_reference_direction` | none |
| VALIDATION-ROUTING-R146 | The `candidate-quality` aggregate | Required: accept only a successful routing job and each selected candidate shard; a missing, failed or cancelled job fails the aggregate | `candidate-quality` job in `.github/workflows/ci-quality.yml` | none |
| VALIDATION-ROUTING-R147 | Recording a check duration | Required: record it as an observation bound to its leaf, run and input; a past timing is investigation input for selection cost, not a current value | none | Task record |
| VALIDATION-ROUTING-R148 | Main-push `main-security` and the PR candidate | Required: observe and report their durations and results separately | none | none |
| VALIDATION-ROUTING-R149 | Compose readiness, sample-service supply-chain and local delivery lanes | Required: run them only as explicitly selected local-isolated observations with an exact service set, explicit timeout, health verdict and teardown of only the resources the lane created | none | Task record |
| VALIDATION-ROUTING-R150 | Compose readiness, sample-service supply-chain and local delivery lanes | Forbidden: running them on every commit or PR, or starting the full stack to produce readiness evidence | none | none |
| VALIDATION-ROUTING-R151 | Observability and other tier hardening | Required: `leaf.infrastructure-hardening` runs `scripts/hardening/check-all-hardening.sh` over every tier in pull request, push and dispatch contexts; its PASS proves static configuration only | none | none |
| VALIDATION-ROUTING-R152 | Every changed path is an `infra/` `docker-compose.yml` or a pin manifest in `public_gate.image_pin_route`, at least one Compose `image:` line changed, and every changed Compose line is an `image:` line | Required: keep the supply-chain, Compose static, hardening, tech-stack drift and `leaf.image-pin-regressions` leaves (which include the n8n ledger and build-input binding check) and omit only the route's optional bundles (Compose-baseline, wiki, execution-environment, repository-integrity); a manifest-only change, an added value not ending in `@sha256:` and 64 lowercase hex (digest removal, `:latest` or another floating tag), a value containing `$`, a removed and added image line not paired in the same hunk with the same indentation and repository, an added or initial file, or an old or new image value read by any other tracked file keeps the broad route, and `--explain` names the reason | `ci_gate_runner.py` `image_pin_change`; `ci_gate_contract.py` refuses a route omitting a required, aggregate or pin leaf; `test_ci_gate_plan`, `test_ci_gate_contract` | none |
| VALIDATION-ROUTING-R153 | Local changed selection | Required: compare branch work with its merge-base with `origin/main`; a new parentless root beside `origin/main` compares its whole HEAD tree, a repository without `origin/main` keeps the working-tree view, and an unverifiable HEAD, ref or merge-base fails closed instead of reading as no change; `--explain` names the comparison base. The metadata check's implicit base reads an unrelated history's whole committed tree from the empty tree and names that base, and a push whose `before` a parentless HEAD cannot resolve is an initial push, the parent count read from the HEAD commit object itself in a complete clone (a shallow boundary or a replace graft is not parentless); otherwise an unresolvable `before` still fails closed | `ci_gate_runner.py` `local_lineage` and `_reset_root_push`; `metadata/lifecycle.py` `resolve_base_selection`; `test_ci_gate_plan`, `metadata/test_lifecycle` | none |

###### Execution Boundary
<!-- core-payload-level:5 -->

- **Authoring**: explicit formatting may write eligible authored files. Focused
  RED/GREEN and selected read-only lint help diagnose a change. Observe actual
  installed Git hooks separately; tracked configuration does not change a
  user-global hook. Never use SKIP, fake CI variables or `--no-verify`.
- **Local implementation verification**: the workflow contract's typed
  `public_gate.local_only_gate_ids` owns local preflight, pre-commit wrapper
  regressions, local diff hygiene (`leaf.local-diff-hygiene`, whose
  whitespace/conflict checks are already owned remotely by
  `leaf.changed-style`) and full local links. Full local runs deduplicate
  `leaf.local-candidate-preflight` when `leaf.repo-document-metadata` is already
  selected, while `--local-only` retains it. The closed hosted-unit set covers
  CI gate-contract, Compose-baseline, hook-rule (`leaf.local-hook-rule-tests`),
  Conftest policy-verify (`leaf.conftest-policy-tests`), image pin,
  execution-environment and repository-integrity regressions in both selected
  local verification and hosted candidate validation. Use
  `scripts/validation/run-ci-gate.py --profile changed --local-only --explain`
  to inspect the complementary local-only plan. Use
  `scripts/validation/run-ci-gate.py --profile changed --explain` and then the
  same command without `--explain` once on the final implementation input when
  a changed owner selects a promoted regression. The shared runner
  and registered path owners remain the execution route; no parallel wrapper
  or command inventory is created. Result-only Task additions receive minimum
  document checks. Do not repeat the local full profile after commit or push.
- **Candidate acceptance**: the public repository uses remote PR QA through
  `scripts/validation/run-ci-gate.py --profile changed`. Inspect the selected
  plan and prerequisites before execution. Every hosted context excludes the
  typed local-only leaves; only the PR context admits the closed hosted-unit
  set above. Push, initial-push and manual-dispatch contexts exclude it so
  merged-input security observation does not repeat candidate QA.
  Before installing PR-controlled dependencies, the candidate captures the
  immutable GitHub event and merge SHA, the raw two-parent merge topology and
  the absolute system Git executable and the configured Python interpreter;
  the capture step uses the fixed system Bash path. Both prerequisite selection
  and gate execution must match that captured identity, ignore replacement refs and
  reject mutable event, SHA or PATH disagreements before contract loading or
  changed-path selection. This binding prevents later PATH redirection; it does
  not make candidate source, installed dependencies or interpreter files
  immutable, so review and the actual hosted result remain acceptance inputs.
  Changes to the workflow contract, Compose baselines, Airflow SQL, n8n
  workflows and their registered repository owners select the applicable
  hosted regression leaf; a nonzero leaf result fails the candidate. Remote QA retains actual document content and
  catalog, diff/style/commit, machine contracts, selected Docker/security,
  frontend build/HTTP/browser integration and actual release configuration checks.
  Mocked release/service/supply-chain negative cases stay intact and selected
  locally; hosted PRs do not execute those unit behaviors. Optional native
  Compose cases remain explicit skips or separately authorized observations;
  the hosted Compose-baseline unit leaf does not start HOME resources or turn a
  skipped native case into a pass. Production guards
  and independent exact-source review still apply. Mixed unit/corpus commands
  must have distinct registered gate IDs and closed modes; invocation identity
  includes argv, and actual corpus checks cannot be discarded with a unit leaf.
  Local implementation PASS is separate evidence and does not satisfy or bypass the remote candidate.
- **Document links**: `check-document-links.py --mode all` owns local-only
  read-only link validation on the final source input before result-only Task
  evidence recording. Record the bound source/base/history and result before
  submission; remote PR and hosted plans exclude this leaf. The changed-scope
  `leaf.docs-reference-direction` is the lightweight hosted check that keeps
  deterministic link direction required remotely. Result-only Task
  additions use minimum document checks and scoped validation of any new or
  changed link destinations, without repeating the whole link corpus.
  Local focused feedback does not become hosted evidence or trigger another
  candidate aggregate.
- **Before local commit**: after the reviewed change is staged, the
  read-only pre-commit and commit-msg hooks observed on a normal `git commit`
  check the final index, configuration, and message. Do not run the same
  hooks by hand first once their installation and execution are confirmed.
  When delivery of the installed checks is unconfirmed, or a separate
  diagnosis is needed, `scripts/validation/run-ci-precommit.sh --mode
  local-staged` checks an isolated copy of the same registered pins and
  index, pruning hooks whose filters match no staged file before environment
  installation and resolving the registered `pre-commit` interpreter when
  installed in a dedicated tool environment. A change to that copy, or source
  or index drift, is also a failure
  and never a reason to bypass the normal hooks. On failure, fix explicitly,
  review the diff, restage, and commit normally again. When the index changes,
  an earlier result is not reused. Keep the effective secret guard and the
  user-global hooks.
- **Server final defense**: the PR candidate runs the same controller with
  `--mode pr-merge` on its authenticated merge input before accepting selected
  builds. As in local mode, every hook runs on an isolated copy and a fixer
  without a check mode may change only that copy, which fails the run. A hook
  that pre-commit would skip because no changed file matches it is removed
  first, with pre-commit's own hook definitions, classifier and changed-file
  list, so its environment is never installed; a missing or different
  pre-commit module fails the run. Local
  staged PASS cannot replace that server result. Build steps in
  the same candidate consume its result rather than calling style twice; in
  `labs/storybook/nextjs`, `build-storybook` runs `build:ui:if-stale` so a fresh
  `@hy-home/storybook-ui` build produced by `npm ci` (`prepare`) is not compiled
  a second time unless UI sources or manifests changed.
  A future deployment must require successful server lint/format evidence for
  its exact promoted revision and configuration before deployment; changed
  inputs require a new server check. The repository currently has no deployment
  workflow, so this rule supplies no deployment execution or acceptance.
- **Validation**: both style-controller modes use a hook's check mode where it
  has one, run every hook that has input on an isolated copy, and preserve source bytes.
  Formatting and validation have separate purposes.
  Direct Agent `pre-commit run` is prohibited; the controlled all-files wrapper
  is an explicitly approved authoring/maintenance lane, never routine PR QA.
- **Execution identity**: deduplicate an identical leaf within one run using
  input/index/base/history, configuration, toolchain, mode, environment, trust,
  guarantee and consumer. Reuse a result only when all of these match. Different
  staged, PR merge and main/security inputs are not interchangeable. Parsed
  immutable Git input may be shared within one invocation; working-tree bytes
  and acceptance are not cached across changed inputs or runs.
- **Prerequisites and budget**: Task planning records selected tools, available
  execution permissions, numeric budget or UNKNOWN, timeout and failure owner
  before required execution. Missing prerequisites block that lane; unrelated
  tools must not block a small document-only plan. Preserve bounded process,
  pipe and descendant cleanup; do not hide environment failures by skipping it.

###### Canonical Delivery Phase Matrix
<!-- core-payload-level:6 -->

| Boundary | Automatic owner | Distinct evidence |
| --- | --- | --- |
| Commit | Observed read-only installed pre-commit and commit-msg; the local-staged controller for unconfirmed delivery or diagnosis | Exact index/config and message; effective secret guard |
| Feature push | No repeated public QA | New commits become PR candidate input |
| Agent Stop | Diagnostics only | Working tree; no second aggregate run |
| Before submission | Selected local-only implementation and link leaves once | Final source/index, base/history, tools and actual local result |
| PR to main | One candidate job including pr-merge lint/format before selected builds; excludes local-only leaves | Authenticated base/head/merge, pins, prerequisites and hosted result |
| Main push | Separate security/SARIF observation | Merged SHA and hosted security trust; no candidate suite repeat |
| Release preparation PR | Same candidate owner selects changelog/release checks | Main-targeted CHANGELOG and reviewed source |
| Approved release dispatch | Sole main-only SemVer producer | Exact commit, create-only tag, complete draft assets, publication receipt |
| Future deployment | Server lint/format evidence for exact promoted inputs, then deployment-specific checks | Distinct deployment authority/result; no deployment workflow currently |

The canonical delivery phase matrix above implements the policy meanings of
`QA-STAGES-1` 1.0.0. The twelve Git-stage cells (four actions, each before,
during and after) are bound in
[Git Action Stages](#git-action-stages), each as Run,
Observe, Reuse or Not applicable. A Git
event (commit, push, pull request or merge, each before, during or after), the
SDLC stage and the document stage are separate axes; a check
names the event and revision it binds to. A check that runs after its event,
such as the main-push observation, observes and reports. It does not block that
event and is never described as having blocked it. No workflow declares a
`merge_group` trigger. The remote merge queue was read back as unused on
2026-11-14 (`.github/rulesets/main-protection.md`); the workflow contract
rejects the trigger, and it is added only together with an approved merge queue.

The machine workflow contract owns exact job identities, DAG and path-to-root
selection. Ordinary documents retain profile, parent and lifecycle/content
checks remotely, plus operating catalog checks for operations documents. Full
link validation belongs only to the local lane; changed-document link direction
runs remotely in `leaf.docs-reference-direction`. Wording changes do not select Compose,
service, hook, tool or implementation regression suites; these follow their
actual changed owners. Frontend checks follow the frontend project, not every script or workflow
edit. Unknown paths fail closed, including rename/delete evidence. `--explain`
inspects selection without executing a leaf. No wrapper creates a second
orchestration inventory.

Keep the PR workflow present without path/commit skips; a missing required check
can remain pending. Title edits do not cancel revision validation. See
[GitHub workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).
CodeQL and external security integrations are distinct remote observations;
source edits do not prove that their server-side settings changed. Actual
protection settings require approved mutation and authenticated read-back.

###### Git Action Stages
<!-- core-payload-level:5 -->

Each Git action is checked before, during or after it only where a real
trigger exists. A check after the fact records; it never claims to have
blocked. Client hooks can be bypassed with `--no-verify`, so only the server
rows are enforcement.

| Cell | Trigger and input | Action |
| --- | --- | --- |
| Commit before | `run-ci-precommit.sh --mode local-staged` on the index tree | Run only if installed delivery is unconfirmed or diagnosis is needed |
| Commit during | Installed `pre-commit` hook on the index; `commit-msg` hook on the message file | Run: blocks the commit |
| Commit after | No `post-commit` hook | Not applicable: nothing could block |
| Push before | Installed native `pre-push` guard on the pushed refs | Run: refuses any `refs/heads/main` update and nothing else; it runs no QA, because the pull request candidate owns it |
| Push during | GitHub branch protection on `main` | Observe: the server accepts or refuses |
| Push after | Git has no `post-push` hook; the `push` event on `main` runs `main-security` | Observe: security audit of the merged input |
| PR before | No hook. The agent runs `python3 scripts/validation/run-ci-gate.py --profile changed` (inspect with `--explain`) on the final source, including the local candidate preflight when selected, then fills every section of `.github/PULL_REQUEST_TEMPLATE.md` | Observe: a local, advisory route; opening a PR is a separate remote write, and no gate reads the PR body |
| PR during | `pull_request` `opened`, `synchronize` or `reopened`; candidate shard jobs and the `candidate-quality` aggregate | Run: required check on the merge candidate |
| PR after | Gate evidence artifacts per shard | Observe: each artifact is bound to its run |
| Merge before | Branch protection: strict up to date, required `candidate-quality`, resolved conversations | Run (server): blocks the merge |
| Merge during | Merge commit only; no merge queue | Not applicable: no queue, and the strict rule already tested this tree |
| Merge after | `push` on `main` | Reuse: the merged tree equals the checked candidate; `main-security` runs |

The `pull_request` types stay `opened`, `synchronize` and `reopened`, decided
from the inputs the candidate actually reads. Those are the base, head and merge
commits, never the PR title, body or draft state: no job condition filters on
`draft`, and no gate consumes `github.event.pull_request.title` or `.body`.
`edited` therefore changes no gate input and `ready_for_review` changes no
checked tree, and neither type is added. A later check that reads the PR body
must add `edited` in the same change, and a check that skips draft PRs must add
`ready_for_review`; the workflow contract rejects any trigger type it does not
list.

SDLC phases and document Stages are separate axes from these cells, and the
current Task records each binding's evidence.

###### Local QA/CI Orchestration
<!-- core-payload-level:5 -->

Use `python3 scripts/validation/run-ci-gate.py --profile changed --explain` to render the
selected public suite-to-validator mapping without execution. The public runner
exposes `--profile changed`, `--profile full`, and `--explain` routes and contains
no duplicated child-command inventory. These routes do not
upload SARIF, verify remote branch protection, install CI-only dependencies, or
declare protected-branch readiness. The `repo-contracts` gate also blocks
unjustified runtime-pin duplication in current operational, architecture and
infrastructure README bodies. Compose and Dockerfile declarations own exact
runtime pins; `infra/tech-stack.versions.json` is a curated machine-readable projection,
not a second authored authority. Narrative documents link the relevant sources.
Necessary compatibility, advisory, workaround, migration or historical literals
must state their concrete reason through the Stage 99 exception contract. Current
implementation claims remain subject to drift checks; historical and migration
boundaries are not rewritten to match a newer pin. Document frontmatter versions
are independent. The registered metadata validator owns executable enforcement.

Remote PR QA uses the same public entrypoint and suite manifest; execution
context determines leaf eligibility. A local focused or `full` result is never
proof of a hosted result. Do not fake GitHub environment variables to
invoke CI-only wrappers locally. Record missing tools and unexecuted checks
explicitly; neither absence nor a skipped check is a PASS.

A local run records a result only on the same toolchain as the hosted
controller. Before a LOCAL run, the runner checks that the interpreter
version equals the `python-version` pin in `.github/workflows/ci-quality.yml`
and that the active packages in `scripts/requirements-controller.lock` are
installed at the same versions; otherwise it fails with
`ci-gate-local-toolchain` without running. The build that matches hosted is
the Ubuntu release from `actions/python-versions`, and a build without the
memfd seal constants, such as a uv standalone build, is refused. `--explain`
is not a run, so it skips this check.

The local runner validates `.github/workflow-contract.yml` and the registered
workflow definitions through
`scripts/validation/check-github-workflow-contract.py`. Multi-module
`run-unittest` adapter invocations execute selectors with bounded worker
parallelism while preserving deterministic marker streaming, output ordering and
first-failure return codes; contiguous batches of independent read-only leaves
(across both `candidate-documents` and `candidate-core`, including the split
domain consumer leaves `leaf.ai-web-gate-regressions`,
`leaf.openbao-contract-regressions` and `leaf.n8n-workflow-regressions`, plus
`leaf.local-hook-rule-tests`, `leaf.changed-style`,
`leaf.commit-message-contract` and `leaf.zizmor`) execute concurrently while
recording worker-start timestamps and durations (excluding pool queue wait) and
keeping setup/barrier ordering, signal cancellation and `EvidenceStore` updates
serialized. Typed prerequisites (`node`, `docker`, `compose`, `playwright`,
`precommit`) gate hosted setup and cache steps so Playwright and pre-commit
caches run only when their consumers are selected. `leaf.compose-validation`
renders and checks declared Compose profiles in parallel within a single Python
pass with deterministic output ordering. The required
`leaf.local-tech-stack-version-drift` owns version drift detection in every
public context. The public runner admits only the authenticated `--mode pr-merge` invocation.
The explicit `--mode local-staged` route is separate from aggregate QA. Use
it to check the staged input when installed hook delivery is unconfirmed or
diagnosis is needed. Isolated wrapper regressions do not substitute for an
observed local or hosted execution.

###### Explicit Full Audit
<!-- core-payload-level:6 -->

`full` is an explicitly scoped comprehensive audit, not a commit, feature-push,
PR, main or release completion ritual. Record its selected context, tools,
budget or UNKNOWN and approval before executing it. LOCAL full includes the
registered local units and content checks; hosted contexts exclude local-only
units and links. A modeled full plan does not prove a workflow executes it.
Unknown changed inputs still expand fail-closed within their actual context.
Do not follow successful selected verification with an unconditional full run.

###### Observed Cost and Readiness Lanes
<!-- core-payload-level:6 -->

The `candidate-quality` aggregate accepts only a successful routing job and
each selected candidate shard; a missing, failed or cancelled job fails it.
A check duration is an observation bound to its leaf, run and input. A timing
recorded in an earlier Task is investigation input for selection cost, not the
current value; observe the current per-leaf time again before relying on it.
The main-push `main-security` observation and the PR candidate are separate
runs and are timed and reported separately.

The Compose readiness lane (`scripts/operations/check-compose-core-readiness.sh`),
the sample-service supply-chain lane
(`scripts/security/verify-sample-service-supply-chain.sh`) and the local
delivery rehearsal (`scripts/operations/rehearse-sample-service-delivery.sh`)
produce local-isolated runtime evidence. Each runs only when explicitly
selected, on synthetic input with its own project identity: the readiness lane
renders and starts an exact service set with an explicit startup timeout,
judges health, and tears down only what it created. No hosted context runs
these lanes, and they never start the full stack; a changed lane selects its
deterministic regression tests instead. Their static checks are not runtime
proof ([quality standards](0002-quality-standards.md#3-reliability-baseline)), and
the current Task keeps only a redacted summary of an actual run.

Tier hardening, including the observability security chain and health-gated
dependencies, is checked by `scripts/hardening/check-all-hardening.sh` through
`leaf.infrastructure-hardening` in pull request, push and dispatch contexts.
Its PASS proves static configuration only.

###### Gate Ownership
<!-- core-payload-level:6 -->

A gate owns one current invariant, not a historical document count, a copied
command list, or a Task's observed commit. The workflow manifest owns composition;
agent governance owns approval and completion policy; Stage 99 owns document structure.
A provider adapter and a PR template refer to these owners rather than adding
another unconditional full run or independent checklist. Every leaf in
`.github/workflow-contract.yml` names its governing rule in `rule_owner`, a
`<canonical-policy-path>#<heading anchor>` under `.agents/governance/` or
`docs/00.workspace/01.project/`, `03.process/`, `04.quality/` that must
resolve. These are the existing checker's allowed owner classes; a leaf
without one, or one naming a missing document or heading, fails the workflow
contract and shows as `UNOWNED` in `run-ci-gate.py --crosswalk`.

Both public profiles use one Compose leaf. With no inherited profile override,
it validates every declared selection independently, including port-collision
checks. An explicit operator-selected combination belongs to the standalone
Compose validator, not a second required leaf with the same command.

###### Local, Remote and Main Boundary
<!-- core-payload-level:5 -->

- **Local**: explicit formatting, focused RED/GREEN, message validation and
  read-only diagnostic checks. The shared
  [execution boundary](#execution-boundary) owns their
  selection and prohibits direct Agent pre-commit/all-files bypass.
- **Remote PR**: the public changed entrypoint owns aggregate candidate QA once.
  Feature push does not repeat it; required selection is inside an always-present
  PR workflow rather than path-skipping its required check.
- **Main**: merged-revision security/SARIF is a distinct observation, not a
  second candidate run. The sole manual release producer runs only once the user
  names its exact version and trusted main revision.

###### Evidence Boundary by Change Type
<!-- core-payload-level:5 -->

Use the [change-type verification matrix](#change-type-verification-matrix)
for local checks, selected public suites, and skipped-check rationale. This
policy does not define a second matrix or additional provider-specific gates.

For PR-related work, record local command results separately from hosted run
IDs, head commits, job conclusions, required reviews, and observed protection
settings. Missing tools, unexecuted checks, and unavailable remote observations
must remain explicitly blocked, skipped with a reason, or unverified; they are
not passing evidence.

No task is complete by citing a CI-only gate alone when a cheap local check is
available, and no local-only check replaces required protected-branch gates.

#### 단계별 검증 매트릭스 (Commit · Push · PR · Merge)

##### Enforcement

###### Mechanisms
<!-- core-payload-level:4 -->

###### Change-Type Verification Matrix
<!-- core-payload-level:5 -->

Use the smallest meaningful selected checks. This is the sole matrix for all
providers; Task evidence names each input, result, acceptance and unexecuted lane.

| Change | Focused authoring feedback | Remote candidate or distinct observation |
| --- | --- | --- |
| Ordinary documents/templates | Local-only registered links; scoped metadata and read-only style feedback | Profile, relationships and lifecycle; operations catalog when applicable; no link or implementation regression rerun |
| Validator/parser/Registry implementation | RED/GREEN, relevant style and selected local-only implementation regressions | Actual content checks; no local implementation suite repeat |
| Gate/workflow/style controller | Selected local-only selection, trust, failure and cleanup regressions | Actual workflow/contract validators; exact hosted job/event evidence |
| Docker/Compose/service configuration | Relevant syntax/render/hardening feedback | Selected configuration checks; live HOME/smoke/restore only for a named exact target |
| Commit/changelog/release implementation | Commitizen and SemVer/changelog/draft-asset regression | PR candidate checks; release publication only for its approved exact version |
| Historical QA retirement | Caller/registration closure and continuing-owner proof | Applicable current document/runner checks |
| Remote setting or high-risk runtime | Concrete approved target, before-state and recovery | Actual read-back or runtime receipt; source-only evidence is insufficient |

###### Limits
<!-- core-payload-level:4 -->

Ten rules name a check that rejects or fails a violation (R75, R92, R105, R125, R143, R144, R145, R146, R152, R153); every other rule names none.

- Authoring, local verification, candidate acceptance, document links and commit hooks (R1-R47) name no check; tracked configuration does not change a user-global hook, and the capture binding prevents later PATH redirection but does not make candidate source, installed dependencies or interpreter files immutable.
- Server final defense, execution identity, prerequisites and delivery routing (R48-R89) name no check except the workflow contract rejecting a `merge_group` trigger; the repository has no deployment workflow.
- Local QA orchestration (R90-R113) names no check except the `repo-contracts` gate (runtime-pin duplication) and the runner toolchain check; the public runner routes do not upload SARIF, verify remote branch protection, install CI-only dependencies or declare protected-branch readiness.
- Full audit (R114-R121) names no check.
- Gate ownership (R122-R127) names no check except the workflow contract's `rule_owner` resolution.
- Execution boundary, evidence boundary and pull request check rules moved from GitHub governance and Git workflow (R128-R142) name no check.
- Consumer-closure routing (R143-R144) is checked by the gate contract and surface-ownership tests; whether a listed consumer set is complete stays a review.
- Aggregate verdict, observed cost and readiness lanes (R146-R151) name no check except the `candidate-quality` job for R146.
- The image-pin route and local lineage (R152-R153) are checked by the runner, the gate contract and their plan tests; whether a value's consumer appears only as a literal is a review, so a consumer that derives the value elsewhere needs its own route.
- Rules stated under Enforcement (the change-type verification matrix) are outside this table.

#### 실패 처리 및 예외 기준

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

No exception is granted here; a separately authorized operation follows [Approval boundaries](0001-approval-boundaries.md).

###### Approval and Review
<!-- core-payload-level:4 -->

None: no exception exists to approve.

##### Ownership

###### Owner
<!-- core-payload-level:4 -->

`@buenhyden` approves changes; `rules-engineer` reviews them ([approval boundaries](0001-approval-boundaries.md#authorization-source-and-records)).

###### Review Triggers
<!-- core-payload-level:4 -->

Changes land in place with Task evidence; related documents:

- [Quality standards](0002-quality-standards.md)
- [Git workflow](../03.process/0004-git-workflow.md)
- [GitHub governance](../03.process/0005-github-governance.md)
- [Task checklists](0003-task-checklists.md)
- [Bootstrap policy](../../../.agents/governance/bootstrap.md)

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
