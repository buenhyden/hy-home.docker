---
title: "Validation Routing"
version: "2.3.13"
type: "governance/workspace-quality-standard"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-QUA-0004"
created: "2026-12-01"
---

# Validation Routing

## Purpose and Scope

### Objective

각 변경 단위를 소비하는 검증 게이트로 라우팅하고, 각 검사의 실행 시점·위치·빈도를 확정합니다.

### Authority

이 정책은 [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence) 하에서 변경 단위별 검증 선택, 커밋·푸시·PR·병합 전후 검사 경계, 무거운 검사 빈도 및 시간 예산, 전체 감사 주기의 정본 소유자입니다.

### Applies To

변경 단위별 검증 선택, Git 이벤트 검사 단계, 로컬·원격·병합 후 검사 경계, 무거운 검사 및 전체 감사 빈도·예산 전체에 적용됩니다.

## 품질 속성과 위험 등급

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| VALIDATION-ROUTING-R1 | Authoring | Allowed: explicit formatting may write eligible authored files | none | none |
| VALIDATION-ROUTING-R2 | Authoring | Allowed: focused RED/GREEN and selected read-only lint to diagnose a change | none | none |
| VALIDATION-ROUTING-R3 | Authoring | Required: observe actual installed Git hooks separately from tracked configuration | none | none |
| VALIDATION-ROUTING-R4 | Always | Forbidden: SKIP, fake CI variables or `--no-verify` | none | none |
| VALIDATION-ROUTING-R5 | Local implementation verification | Required: the workflow contract's typed `public_gate.local_only_gate_ids` owns local preflight, local diff hygiene and pre-commit wrapper regressions | none | none |
| VALIDATION-ROUTING-R6 | Closed hosted-unit set | Required: the gates in `HOSTED_UNIT_GATE_IDS` (`scripts/lib/gate/ci_gate_contract.py`) run in both selected local verification and hosted candidate validation; removing a member needs the same review as changing this rule | none | none |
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
| VALIDATION-ROUTING-R24 | Remote QA | Required: retain actual document content and catalog, diff/style/commit, machine contracts, selected Docker/security, Node package build and tests and actual release configuration checks | none | none |
| VALIDATION-ROUTING-R25 | Mocked release/service/supply-chain negative cases | Required: keep them intact; they run in selected local verification and in the PR candidate | none | none |
| VALIDATION-ROUTING-R26 | Optional native Compose cases | Allowed: remain explicit skips or separately authorized observations | none | none |
| VALIDATION-ROUTING-R27 | Hosted Compose-baseline unit leaf | Forbidden: starting HOME resources or turning a skipped native case into a pass | none | none |
| VALIDATION-ROUTING-R28 | Candidate acceptance | Required: production guards and independent exact-source review still apply | none | none |
| VALIDATION-ROUTING-R29 | Mixed unit/corpus commands | Required: distinct registered gate IDs and closed modes | none | none |
| VALIDATION-ROUTING-R30 | Invocation identity | Required: include argv | none | none |
| VALIDATION-ROUTING-R31 | Always | Forbidden: discarding actual corpus checks with a unit leaf | none | none |
| VALIDATION-ROUTING-R32 | Local implementation PASS | Required: it is separate evidence | none | none |
| VALIDATION-ROUTING-R33 | Local implementation PASS | Forbidden: using it to satisfy or bypass the remote candidate | none | none |
| VALIDATION-ROUTING-R34 | Final source input before result-only Task evidence recording | Allowed: run `check-document-links.py --mode all` for early feedback; the hosted gate owns the result | none | none |
| VALIDATION-ROUTING-R35 | Before submission | Required: record the bound source/base/history and result in the Task | none | Task record |
| VALIDATION-ROUTING-R36 | Remote PR and hosted plans | Required: run the link validation leaf (`leaf.docs-traceability`) once for every change, over the changed documents and the documents that link to a changed path | the gate contract and its plan tests | none |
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
| VALIDATION-ROUTING-R77 | Ordinary documents | Required: retain profile, parent and lifecycle/content checks remotely, plus the operating catalog check, which every change runs because it scans text files across the repository | the gate contract and its plan tests, for the every-change part | none |
| VALIDATION-ROUTING-R78 | Link validation | Required: one gate, `leaf.docs-traceability`, owns every link mode in the local and hosted contexts | the gate contract and its plan tests | none |
| VALIDATION-ROUTING-R79 | Wording changes | Forbidden: selecting Compose, service, hook, tool or implementation regression suites | none | none |
| VALIDATION-ROUTING-R80 | Compose, service, hook, tool or implementation regression suites | Required: follow their actual changed owners | none | none |
| VALIDATION-ROUTING-R81 | Node package checks | Required: follow the Node package, not every script or workflow edit | none | none |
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
| VALIDATION-ROUTING-R92 | Current operational, architecture and infrastructure README bodies | Forbidden: unjustified runtime-pin duplication | `leaf.repo-document-metadata` gate blocks it | none |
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
| VALIDATION-ROUTING-R118 | Hosted contexts running full | Required: exclude local-only units | none | none |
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
| VALIDATION-ROUTING-R145 | A gate whose check reports only listed pending-disposition references (`leaf.docs-traceability`) | Required: exit 3 through `--pending-exit-code 3` and record `PENDING_DISPOSITION` in the evidence, never PASS; the required verdict accepts only PASS and PENDING_DISPOSITION, so any FAIL, ERROR or NOT_RUN still fails, and local runs without the flag keep exit 0 | `ci_gate_evidence.py`, `ci_gate_runner.py`; `test_ci_gate_evidence`, `test_reference_direction` | none |
| VALIDATION-ROUTING-R146 | The `candidate-quality` aggregate | Required: accept only a successful routing job and each selected candidate shard; a missing, failed or cancelled job fails the aggregate | `candidate-quality` job in `.github/workflows/ci-quality.yml` | none |
| VALIDATION-ROUTING-R147 | Recording a check duration | Required: record it as an observation bound to its leaf, run and input; a past timing is investigation input for selection cost, not a current value | none | Task record |
| VALIDATION-ROUTING-R148 | Main-push `main-security` and the PR candidate | Required: observe and report their durations and results separately | none | none |
| VALIDATION-ROUTING-R149 | Compose readiness, sample-service supply-chain and local delivery lanes | Required: run them only as explicitly selected local-isolated observations with an exact service set, explicit timeout, health verdict and teardown of only the resources the lane created | none | Task record |
| VALIDATION-ROUTING-R150 | Compose readiness, sample-service supply-chain and local delivery lanes | Forbidden: running them on every commit or PR, or starting the full stack to produce readiness evidence | none | none |
| VALIDATION-ROUTING-R151 | Observability and other tier hardening | Required: `leaf.infrastructure-hardening` runs `scripts/hardening/check-all-hardening.sh` over every tier in pull request, push and dispatch contexts; its PASS proves static configuration only | none | none |
| VALIDATION-ROUTING-R152 | Every changed path is an `infra/` `docker-compose.yml` or a pin manifest in `public_gate.image_pin_route`, at least one Compose `image:` line changed, and every changed Compose line is an `image:` line | Required: keep the supply-chain, Compose static, hardening, tech-stack drift and `leaf.image-pin-regressions` leaves (which include the n8n ledger and build-input binding check) and omit only the route's optional bundles (Compose-baseline, wiki, execution-environment, repository-integrity); a manifest-only change, an added value not ending in `@sha256:` and 64 lowercase hex (digest removal, `:latest` or another floating tag), a value containing `$`, a removed and added image line not paired in the same hunk with the same indentation and repository, an added or initial file, or an old or new image value read by any other tracked file keeps the broad route, and `--explain` names the reason | `ci_gate_runner.py` `image_pin_change`; `ci_gate_contract.py` refuses a route omitting a required, aggregate or pin leaf; `test_ci_gate_plan`, `test_ci_gate_contract` | none |
| VALIDATION-ROUTING-R153 | Local changed selection | Required: compare branch work with its merge-base with `origin/main`; a new parentless root beside `origin/main` compares its whole HEAD tree, a repository without `origin/main` keeps the working-tree view, and an unverifiable HEAD, ref or merge-base fails closed instead of reading as no change; `--explain` names the comparison base. The metadata check's implicit base reads an unrelated history's whole committed tree from the empty tree and names that base, and a push whose `before` a parentless HEAD cannot resolve is an initial push, the parent count read from the HEAD commit object itself in a complete clone (a shallow boundary or a replace graft is not parentless); otherwise an unresolvable `before` still fails closed | `ci_gate_runner.py` `local_lineage` and `_reset_root_push`; `metadata/lifecycle.py` `resolve_base_selection`; `test_ci_gate_plan`, `metadata/test_lifecycle` | none |

### Execution Boundary

- **작성 단계(Authoring)**: 명시적 포매팅은 대상 작성 파일을 수정할 수 있으며, 집중 RED/GREEN과 선택된 읽기 전용 린트로 변경을 진단합니다. 실제 설치된 Git 훅은 추적 설정과 분리해 관측하며 `SKIP`, 가짜 CI 변수, `--no-verify`는 절대 금지합니다.
- **로컬 구현 검증(Local implementation verification)**: 워크플로 계약의 `public_gate.local_only_gate_ids`가 로컬 사전 점검, pre-commit 래퍼 회귀, 로컬 diff 위생(`leaf.local-diff-hygiene`)을 소유합니다. `HOSTED_UNIT_GATE_IDS`(`scripts/lib/gate/ci_gate_contract.py`)의 닫힌 호스티드 유닛 집합은 선택된 로컬 검증과 원격 PR 후보 검증 양쪽에서 실행됩니다. 보완 로컬 전용 계획은 `scripts/validation/run-ci-gate.py --profile changed --local-only --explain`으로, 승격 회귀 포함 계획은 `--profile changed --explain` 후 최종 입력에 1회 실행합니다. 공유 러너와 등록 경로 소유자가 유일한 실행 경로이며 커밋·푸시 후 로컬 `full` 프로필을 반복하지 않습니다.
- **후보 수락(Candidate acceptance)**: 원격 PR QA는 `scripts/validation/run-ci-gate.py --profile changed`를 통해 실행되며 모든 원격 컨텍스트는 로컬 전용 리프를 제외하고 PR 컨텍스트만 닫힌 호스티드 유닛 집합을 포함합니다(푸시·초기 푸시·수동 디스패치는 제외). PR 제어 의존성 설치 전에 고정 시스템 Bash로 불변 GitHub 이벤트·병합 SHA·2부모 병합 토폴로지·시스템 Git·설정된 Python 인터프리터를 캡처하며, 사전 조건 선택과 게이트 실행은 해당 식별자와 일치해야 합니다. 워크플로 계약, Compose 베이스라인, Airflow SQL, n8n 워크플로 등 등록 소유자 변경 시 해당 호스티드 회귀 리프가 선택되며 비영 종료 시 후보가 실패합니다. 로컬 구현 PASS는 별도 근거일 뿐 원격 후보를 대체하거나 우회하지 않습니다.
- **문서 링크(Document links)**: `leaf.docs-traceability`는 모든 PR의 문서 작업에서 `check-document-links.py` 전체 모드를 변경 문서와 변경 경로를 링크하는 인바운드 문서에 대해 실행합니다. 로컬에서는 `check-document-links.py --mode all`로 조기 피드백을 얻고, 결과 전용 Task 추가는 최소 문서 검사와 신규·변경 링크 대상만 검증합니다.
- **로컬 커밋 전(Before local commit)**: 검토된 변경을 스테이징한 뒤 정상 `git commit`에서 관측되는 읽기 전용 `pre-commit`·`commit-msg` 훅이 최종 인덱스·설정·메시지를 검증합니다. 설치와 실행이 확인된 훅을 수동으로 중복 실행하지 않으며, 미확인·진단 필요 시 `scripts/validation/run-ci-precommit.sh --mode local-staged`로 격리 사본에서 검증합니다. 실패 시 명시적으로 수정·검토·재스테이징 후 정상 커밋합니다.
- **서버 최종 방어(Server final defense)**: PR 후보는 선택된 빌드 수락 전에 인증된 병합 입력에 대해 `--mode pr-merge`로 동일 컨트롤러를 격리 사본에서 실행합니다. 변경 파일이 없는 훅은 pre-commit 정의와 분류기를 이용해 환경 설치 전에 제거합니다. 로컬 staged PASS는 서버 결과를 대체할 수 없으며, 동일 후보의 빌드 단계는 스타일 검사를 중복 호출하지 않고 컨트롤러 결과를 소비합니다.
- **검증과 포매팅 분리(Validation)**: 두 스타일 컨트롤러 모드 모두 훅의 check 모드를 사용하고 원본 바이트를 보존합니다. 에이전트의 직접 `pre-commit run` 호출은 금지되며, 제어된 all-files 래퍼는 명시적으로 승인된 유지보수 레인에서만 사용합니다.
- **실행 식별자(Execution identity)**: 단일 실행 내 동일 리프는 입력·인덱스·베이스·이력·설정·툴체인·모드·환경·신뢰·보장·소비자 전체가 일치할 때만 중복 제거합니다. staged·PR merge·main/security 입력은 상호 교환할 수 없으며, 변경된 입력 간 작업 트리 바이트나 수락을 캐싱하지 않습니다.
- **사전 조건과 예산(Prerequisites and budget)**: 필수 실행 전 Task 계획에 선택 도구, 실행 권한, 수치 예산(또는 `UNKNOWN`), 타임아웃, 실패 소유자를 기록합니다. 무관한 도구가 소규모 문서 변경 계획을 차단해서는 안 되며, 프로세스·파이프·자식 정리의 경계를 보존합니다.

#### Canonical Delivery Phase Matrix

| Boundary | Automatic owner | Distinct evidence |
| --- | --- | --- |
| Commit | 관측된 읽기 전용 설치 `pre-commit`·`commit-msg`; 미확인·진단 시 `local-staged` 컨트롤러 | 정확한 인덱스·설정·메시지 및 유효 시크릿 가드 |
| Feature push | 공개 QA 반복 없음 | 신규 커밋이 PR 후보 입력으로 편입 |
| Agent Stop | 진단 전용 | 작업 트리 기준; 이중 통합 실행 금지 |
| Before submission | 선택된 로컬 전용 구현 리프 1회 | 최종 소스·인덱스·베이스·도구 및 실제 로컬 결과 |
| PR to main | 후보 샤드 작업 및 `candidate-quality` 집계(선택 빌드 전 `pr-merge` 린트/포맷 포함, 로컬 전용 리프 제외) | 인증된 base/head/merge, 핀, 사전 조건 및 원격 결과 |
| Main push | 별도 보안/SARIF 관측 | 병합 SHA 및 원격 보안 신뢰; 후보 스위트 미반복 |
| Release preparation PR | 동일 후보 소유자가 changelog/release 검사 선택 | main 대상 CHANGELOG 및 검토된 소스 |
| Approved release dispatch | 유일한 main 전용 SemVer 생산자 | 정확한 커밋, create-only 태그, 완성된 초안 자산, 게시 영수증 |
| Future deployment | 승격 입력에 대한 서버 린트/포맷 근거 이후 배포 전용 검사 | 별도 배포 권위·결과(현재 배포 워크플로 없음) |

위 전달 단계 매트릭스는 `QA-STAGES-1` 1.0.0 정책 의미를 구현하며, 12개 Git 단계 셀은 [Git Action Stages](#git-action-stages)에 `Run`, `Observe`, `Reuse`, `Not applicable`로 바인딩됩니다. Git 이벤트, SDLC 단계, 문서 스테이지는 독립된 축이며 이벤트 이후 실행되는 검사(예: `main-security`)는 관측·보고만 수행하고 해당 이벤트를 차단했다고 서술하지 않습니다. 승인된 머지 큐가 없으므로 어떤 워크플로도 `merge_group` 트리거를 선언하지 않습니다.

정확한 작업 ID, DAG 및 경로-루트 선택은 기계 워크플로 계약(`.github/workflow-contract.yml`)이 소유합니다. 모든 변경은 `leaf.docs-traceability`와 `leaf.operations-catalog`를 실행하며, 문구 변경은 Compose·서비스·훅·구현 회귀 스위트를 선택하지 않고 미지 경로는 fail-closed로 처리합니다. PR 워크플로는 경로·커밋 스킵 없이 항상 존재해야 하며([GitHub workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)), CodeQL·외부 보안 설정 변경은 소스 수정이 아니라 승인된 변경과 인증된 read-back으로 증명합니다.

### Git Action Stages

각 Git 동작은 실제 트리거가 존재하는 지점에서만 전·중·후로 검증하며, 사후 검사는 기록만 수행합니다. 클라이언트 훅은 `--no-verify`로 우회 가능하므로 서버 행만 최종 강제입니다.

| Cell | Trigger and input | Action |
| --- | --- | --- |
| Commit before | 인덱스 트리 대상 `run-ci-precommit.sh --mode local-staged` | 설치 전달 미확인 또는 진단 필요 시에만 실행 |
| Commit during | 인덱스 대상 설치 `pre-commit` 훅 및 메시지 파일 대상 `commit-msg` 훅 | Run: 커밋 차단 |
| Commit after | `post-commit` 훅 없음 | Not applicable: 차단 수단 없음 |
| Push before | 푸시 대상 ref에 대한 네이티브 `pre-push` 가드 | Run: `refs/heads/main` 갱신만 거부(QA는 PR 후보 소유) |
| Push during | `main`에 대한 GitHub 브랜치 보호 | Observe: 서버 수락 또는 거부 |
| Push after | `post-push` 훅 없음; `main` `push` 이벤트에서 `main-security` 실행 | Observe: 병합 입력 보안 감사 |
| PR before | 훅 없음; 에이전트가 최종 소스에 `python3 scripts/validation/run-ci-gate.py --profile changed` 실행 후 `.github/PULL_REQUEST_TEMPLATE.md` 작성 | Observe: 로컬 권고 경로(PR 생성은 별도 원격 쓰기) |
| PR during | `pull_request` `opened`/`synchronize`/`reopened`; 후보 샤드 작업과 `candidate-quality` 집계 | Run: 병합 후보 필수 검사 |
| PR after | 샤드별 게이트 근거 아티팩트 | Observe: 각 실행에 바인딩된 아티팩트 |
| Merge before | 브랜치 보호: strict up-to-date, 필수 `candidate-quality`, resolved conversations | Run (server): 병합 차단 |
| Merge during | 병합 커밋 전용(머지 큐 없음) | Not applicable: 큐 없음, strict 규칙으로 이미 검증됨 |
| Merge after | `main` `push` 이벤트 | Reuse: 병합 트리가 검증 후보와 동일; `main-security` 실행 |

`pull_request` 트리거 유형은 후보가 실제로 읽는 입력(base, head, merge 커밋)에 따라 `opened`, `synchronize`, `reopened`만 유지하며 제목·본문·초안 상태를 읽지 않으므로 `edited`·`ready_for_review`는 추가하지 않습니다. SDLC 단계와 문서 스테이지는 이 셀들과 분리된 축이며 현재 Task가 바인딩 근거를 기록합니다.

### Local QA/CI Orchestration

`python3 scripts/validation/run-ci-gate.py --profile changed --explain`은 실행 없이 선택된 공개 스위트-검증기 매핑을 출력합니다. 공개 러너는 `--profile changed`, `--profile full`, `--explain`을 제공하며 중복 하위 명령 인벤토리를 두지 않습니다. `leaf.repo-document-metadata`는 현행 운영·아키텍처·인프라 README 본문의 근거 없는 런타임 핀 중복을 차단하며, 정확한 런타임 핀은 Compose와 Dockerfile이 소유하고 `infra/tech-stack.versions.json`은 큐레이션된 투영물입니다.

원격 PR QA도 동일 공개 진입점과 스위트 매니페스트를 사용하며 실행 컨텍스트가 리프 적격성을 결정합니다. 로컬 집중 또는 `full` 결과는 원격 결과의 증거가 아니며, GitHub 환경 변수를 위조해 CI 전용 래퍼를 로컬에서 호출해서는 안 됩니다. 누락된 도구와 미실행 검사는 명시적으로 기록하며 PASS로 취급하지 않습니다.

로컬 실행은 원격 컨트롤러와 동일한 툴체인(`.github/workflows/ci-quality.yml`의 `python-version` 핀 및 `scripts/requirements-controller.lock` 활성 패키지, Ubuntu `actions/python-versions` 빌드; memfd seal 상수가 없는 uv standalone 빌드 거부)에서만 결과를 기록하며 불일치 시 실행 전 `ci-gate-local-toolchain`으로 실패합니다(`--explain`은 건너뜀).

로컬 러너는 `scripts/validation/check-github-workflow-contract.py`로 `.github/workflow-contract.yml`과 등록 워크플로 정의를 검증합니다. 다중 모듈 `run-unittest` 호출과 독립 읽기 전용 리프 배치(`candidate-documents`·`candidate-core`의 분할 소비자 리프 `leaf.ai-web-gate-regressions`, `leaf.openbao-contract-regressions`, `leaf.n8n-workflow-regressions` 등)는 결정론적 출력 순서와 직렬 `EvidenceStore` 갱신을 유지하면서 제한된 병렬도로 실행됩니다. 유형화 사전 조건(`node`, `docker`, `compose`, `precommit`)이 소비자가 선택된 경우에만 원격 설정·캐시를 활성화하며, `leaf.compose-validation`은 단일 Python 패스 안에서 선언된 Compose 프로필을 병렬 검증하고 `leaf.local-tech-stack-version-drift`가 버전 드리프트를 검출합니다.

#### Explicit Full Audit

`full`은 명시적으로 범위가 지정된 종합 감사 전용이며 커밋·기능 푸시·PR·main·릴리스 완료 의식이 아닙니다. 실행 전에 컨텍스트·도구·예산(또는 `UNKNOWN`)·승인을 기록합니다. 로컬 `full`은 등록된 로컬 유닛과 콘텐츠 검사를 포함하고 원격 컨텍스트는 로컬 전용 유닛을 제외합니다. 성공적인 선택 검증 뒤에 무조건 `full`을 이어 실행하지 않습니다.

#### Observed Cost and Readiness Lanes

`candidate-quality` 집계는 성공한 라우팅 작업과 선택된 모든 후보 샤드만 수락합니다. 검사 소요 시간은 특정 리프·실행·입력에 바인딩된 관측치이며 과거 Task 기록은 조사 참고치일 뿐 현재 값이 아닙니다. `main-security`와 PR 후보는 별도 실행으로 분리 계측·보고합니다.

Compose 준비성 레인(`scripts/operations/check-compose-core-readiness.sh`), 샘플 서비스 공급망 레인(`scripts/security/verify-sample-service-supply-chain.sh`), 로컬 배포 리허설(`scripts/operations/rehearse-sample-service-delivery.sh`)은 명시적으로 선택되었을 때만 자체 프로젝트 식별자를 가진 합성 입력으로 로컬 격리 런타임 증거를 생성합니다. 원격 컨텍스트에서는 실행하지 않으며 전체 스택을 기동하지 않습니다. 정적 검사는 런타임 증명이 아니며([quality standards](0002-quality-standards.md#3-reliability-baseline)), 현재 Task에는 실제 실행의 마스킹된 요약만 기록합니다.

##### Why the readiness lanes are local-isolated

Compose 렌더링과 정적 검증만으로는 실제 준비성, 아티팩트 신뢰, 승격·롤백을 증명할 수 없으며 리허설이 다른 워크로드나 원격 상태를 침범해서는 안 됩니다. 소유자 `@buenhyden`이 2026-07-19부터 이 결정을 적용했습니다.

| Choice | Result | Reason |
| --- | --- | --- |
| 자체 프로젝트 식별자 기반 합성 입력 로컬 격리 리허설 | Adopted | 명확한 영향 반경과 재현성 확보(프로덕션 토폴로지·전체 프로필·라이브 데이터 복구·원격 릴리스 제어는 미증명) |
| 정적 검증만 수행 | Rejected | 안전하고 빠르지만 런타임·복구·변조·롤백 동작을 증명하지 못함 |
| 원격 우선 검증 | Rejected | 실제 레지스트리와 제어 평면은 승인 범위를 넘는 자격 증명 및 외부 상태 변경이 필요함 |

실제 레지스트리나 제어 평면 동작 증명이 필요하고 관련 자격 증명·외부 상태 변경이 승인될 때 이 결정을 재검토합니다. 계층별 하드닝은 `leaf.infrastructure-hardening`이 `scripts/hardening/check-all-hardening.sh`로 검증하며 정적 설정만 증명합니다.

#### Gate Ownership

모든 게이트는 이력 문서 수나 복사 명령 목록이 아니라 단일 현행 불변식만 소유합니다. 워크플로 매니페스트가 구성을, 에이전트 거버넌스가 승인·완료 정책을, Stage 99가 문서 구조를 소유합니다. `.github/workflow-contract.yml`의 모든 리프는 `.agents/governance/` 또는 `docs/00.workspace/{01.project,03.process,04.quality}/` 아래 실제 해석되는 정본 정책 제목을 `rule_owner`로 명시해야 하며, 누락·미해석 시 계약 실패 및 `run-ci-gate.py --crosswalk`에서 `UNOWNED`로 표시됩니다. 두 공개 프로필 모두 포트 충돌 검사를 포함한 단일 Compose 리프를 사용하며, 운영자 선택 조합은 독립 Compose 검증기에 둡니다.

### Local, Remote and Main Boundary

- **로컬(Local)**: 명시적 포매팅, 집중 RED/GREEN, 메시지 검증, 읽기 전용 진단 검사([execution boundary](#execution-boundary) 소유, 직접 pre-commit/all-files 우회 금지).
- **원격 PR(Remote PR)**: 공개 `changed` 진입점이 통합 후보 QA를 1회 소유하며 기능 푸시는 이를 반복하지 않습니다.
- **Main**: 병합 리비전 보안/SARIF는 별도 관측이며, 수동 릴리스 생산자는 사용자가 정확한 버전과 신뢰 main 리비전을 지정할 때만 실행합니다.

### Evidence Boundary by Change Type

로컬 검사, 선택된 공개 스위트 및 생략 사유는 [change-type verification matrix](#change-type-verification-matrix)를 따르며 별도의 두 번째 매트릭스나 공급자별 추가 게이트를 정의하지 않습니다. PR 관련 작업에서는 로컬 명령 결과와 원격 실행 ID·헤드 커밋·작업 결론·필수 리뷰·관측된 보호 설정을 분리 기록하며, 누락 도구·미실행 검사·미관측 원격 상태는 통과 근거로 취급하지 않습니다. 저렴한 로컬 검사가 있을 때 CI 전용 게이트만 인용해 완료하지 않으며, 로컬 전용 검사가 보호 브랜치 필수 게이트를 대체하지 못합니다.

## 단계별 검증 매트릭스 (Commit · Push · PR · Merge)

### Change-Type Verification Matrix

가장 작고 의미 있는 선택 검사만 사용합니다. 이는 모든 공급자에 공통 적용되는 유일한 매트릭스이며 Task 근거가 각 입력·결과·인수·미실행 레인을 명시합니다.

| Change | Focused authoring feedback | Remote candidate or distinct observation |
| --- | --- | --- |
| 일반 문서·템플릿 | 범위 제한 링크·메타데이터 및 읽기 전용 스타일 피드백 | 프로필·관계·수명주기, 운영 카탈로그 및 링크 검증(구현 회귀 미재실행) |
| 검증기·파서·레지스트리 구현 | RED/GREEN, 관련 스타일 및 선택된 로컬 전용 구현 회귀 | 실제 콘텐츠 검사 및 선택된 문서 거버넌스 회귀 |
| 게이트·워크플로·스타일 컨트롤러 | 선택된 로컬 전용 선택·신뢰·실패·정리 회귀 | 실제 워크플로·계약 검증기 및 정확한 원격 작업·이벤트 근거 |
| Docker/Compose/서비스 설정 | 관련 문법·렌더·하드닝 피드백 | 선택된 설정 검사(라이브 HOME·스모크·복구는 명시된 정확 대상에 한함) |
| 커밋·체인지로그·릴리스 구현 | Commitizen 및 SemVer/changelog/draft-asset 회귀 | PR 후보 검사(릴리스 게시는 승인된 정확 버전에 한함) |
| 이력 QA 은퇴 | 호출자·등록 정리 및 지속 소유자 증명 | 적용 대상 현행 문서·러너 검사 |
| 원격 설정 또는 고위험 런타임 | 구체적 승인 대상, 사전 상태 및 복구 계획 | 실제 read-back 또는 런타임 영수증(소스 근거만으로는 불충분) |

### Limits

규칙 표에서 위반을 직접 거부·실패시키는 자동 검사가 연결된 항목은 13개(R36, R75, R77, R78, R92, R105, R125, R143, R144, R145, R146, R152, R153)이며 나머지 규칙은 리뷰 또는 수동 근거에 의존합니다. `단계별 검증 매트릭스`의 변경 유형별 검증 매트릭스 표는 규칙 표 외부 항목입니다.

## 실패 처리 및 예외 기준

여기서는 예외를 부여하지 않으며, 별도 승인 작업은 [Approval boundaries](0001-approval-boundaries.md)를 따릅니다.

### Ownership

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 리뷰합니다([approval boundaries](0001-approval-boundaries.md#authorization-source-and-records)).

#### Review Triggers

변경은 Task 근거와 함께 제자리에 반영합니다; 관련 문서:

- [Quality standards](0002-quality-standards.md)
- [Git workflow](../03.process/0004-git-workflow.md)
- [GitHub governance](../03.process/0005-github-governance.md)
- [Task checklists](0003-task-checklists.md)
- [CI/CD and quality gate architecture](../02.architecture/01.descriptions/0003-ci-cd-and-quality-gate-orchestration.md)
- [Infrastructure, Compose and supply-chain architecture](../02.architecture/01.descriptions/0006-infrastructure-compose-and-supply-chain.md)
- [Bootstrap policy](../../../.agents/governance/bootstrap.md)
