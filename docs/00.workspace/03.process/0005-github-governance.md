---
title: "GitHub Governance Policy"
version: "3.2.5"
type: "governance/workspace-process-policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-PRC-0005"
---

# GitHub Governance Policy

## Purpose and Scope

### Objective

AI Agent 동작을 GitHub 저장소 운영 규칙과 정렬하는 규범 정책 기준선입니다. 다른 정본 거버넌스 소유자의 더 엄격한 규칙이 본 문서보다 우선합니다.

### Authority

이 정책은 [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence) 아래에서 저장소 보호, PR, 호스팅 워크플로 및 별도 승인된 원격 조치의 정본 소유자입니다.

### Applies To

저장소 보호 설정, Pull Request, 호스팅 GitHub Actions 워크플로 및 별도 승인된 원격 작업에 적용합니다.

## 규범 규칙 표 (Rule ID · 조건 · 요구사항 · 강제 수단 · 증거)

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
| GITHUB-GOVERNANCE-R34 | Agent proposes changes | Required: list the protected surfaces touched and the review gates that apply | none | none |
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
| GITHUB-GOVERNANCE-R48 | Bringing a Renovate branch up to date | Forbidden: using GitHub update-branch | none | none |
| GITHUB-GOVERNANCE-R49 | Merging Renovate PRs | Required: merge one dependency PR at a time, most security-relevant first | none | none |
| GITHUB-GOVERNANCE-R50 | Renovate PR | Forbidden: closing it by hand | none | none |
| GITHUB-GOVERNANCE-R51 | Renovate PR to be closed | Required: let Renovate close it | none | none |
| GITHUB-GOVERNANCE-R52 | Merged image change | Required: a separate approval for the HOME recreate | none | none |
| GITHUB-GOVERNANCE-R53 | Dependency updates | Required: follow the update rules and procedure in [POL-0086](../../05.operations/02.policies/10.platform-and-backup/0086-dependency-version-management.md) | none | none |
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

### 1. Repository Protection Contract

- 에이전트는 `main`을 보호 브랜치로 취급합니다(직접 푸시 금지, 강제 푸시 금지, 필수 검사 우회 금지).
- 이 문서는 에이전트 행동 계약이며 실제 적용된 GitHub 설정 증거가 아닙니다. 원격 제어 평면 상태는 해당 저장소에 대해 인증 후 재조회(read-back)하기 전까지 `unverified`로 보고합니다.
- GitHub 관리자 강제 또는 ruleset이 동일 경계를 완전히 강제하지 않더라도 "예외 없음"은 필수 에이전트 행동입니다.
- 원격 보호 강제를 주장하려면 먼저 원격 브랜치 보호·ruleset 상태를 인증 조회해야 하며, `.github/rulesets/main-protection.md`가 목표 설정과 날짜별 인증 조회 결과를 기록합니다. 추적 파일만으로 적용 상태를 증명하지 못합니다.
- 원격 강제가 없거나 미확인인 경우에도 로컬 보호 브랜치 규율을 지키고 원격 상태를 blocked 또는 unverified(미조회 세부 항목은 `unconfirmed`, R130)로 보고합니다.
- `.github/rulesets/main-protection.md`의 필수 상태 검사가 로컬 목표 계약을 정의하며, 원격 검사를 별도 확인하거나 확인 불가 사실을 명시하지 않고 병합 준비 완료를 선언하지 않습니다.
- CODEOWNERS 리뷰는 원격 보호(`require_code_owner_reviews`) 활성화 여부를 실제 조회해 적용합니다. 비활성화 상태에서는 `.github/CODEOWNERS`가 소유권·리뷰 라우팅 기록으로만 기능하며 병합 게이트가 아니므로 실제 적용 상태를 명시 보고합니다.

### 2. Pull Request and Review Contract

Issues는 인테이크·조율·브랜치 링크 용도이며 승인·증거·생명주기 상태의 소유자는 현재 Task입니다. 수동 또는 병합 키워드로 Issue를 닫아도 Task 전이나 수용 기록이 되지 않습니다. 단독 개발자 환경에서 GitHub Project는 사용하지 않으며 추가나 자동화 권한 부여에는 소유자의 명시적 승인이 필요합니다. 원격 Issue·태그·릴리스 변경에는 대상과 동작을 명시한 승인이 필요합니다.

- PR 완료 조건: (a) 모든 필수 상태 검사 PASS, (b) 필수 코드 리뷰 승인, (c) 미해결 `blocker` 소견 0건.
- Draft/WIP PR은 협업용으로 허용되며 병합 준비도는 3절 규칙을 따릅니다.
- 에이전트는 셀프 승인하거나 필수 리뷰어를 우회하지 않습니다.
- 단독 개발자 환경의 리뷰 위험은 다섯 요소로 통제합니다: [Review risk](../04.quality/0002-quality-standards.md#11-review-risk)·[change-type verification matrix](../04.quality/0004-validation-routing.md#change-type-verification-matrix)·[protected surfaces](../04.quality/0001-approval-boundaries.md#protected-surfaces) 분류, 필수 `candidate-quality` 정적·계약 검사, 고위험 최종 diff의 분리된 새 컨텍스트 독립 리뷰([diff review checklist](../../../.agents/prompts/diff-review.md)), 중위험 diff의 읽기 전용 독립 리뷰어 1차 리뷰, 그리고 Task Criterion Acceptance에서의 소유자 명시적 수용(병합 자체는 수용이 아님). 롤백은 과거 Git 이력이 아니라 현재 절차와 현재 아티팩트를 명시합니다(R128). 리뷰 경로는 [agentic policy](../../../.agents/governance/agentic.md#execution-rules)에 따라 모델 추론 API를 직접 호출하지 않으며, 1인의 리뷰를 2건의 독립 승인으로 기록하거나 자동 검사·App·서명으로 소유자 수용을 대체하지 않습니다.
- 변경 제안 시 영향받는 보호 표면과 적용 리뷰 게이트를 명시합니다.
- Git 이력은 지속 복구 원천이 아니며([Document Retention and Retirement](0003-documentation-protocol.md#document-retention-and-retirement)) 현재 Task가 임시 복구 커밋을 기록할 수 있으나(R35) 브랜치 팁·SHA·체크섬을 상시 병합 게이트로 전환하지 않습니다.

### 3. Merge and Branch Discipline

병합과 브랜치 생명주기 규칙의 단일 정본입니다. Git 워크플로 정책과 `.github/rulesets/main-protection.md` 모두 본 절을 따릅니다.

- `main`으로의 모든 변경은 PR을 통해 전달합니다. 보호 규칙의 리뷰 요구 수와 무관하게 직접 푸시·강제 푸시·필수 검사 우회를 금지합니다.
- 브랜치 삭제는 승인된 변경과 참조 복구 커밋이 보호 브랜치에서 도달 가능하고 연결 워크트리가 깨끗하며 현재 요청 또는 소유자가 요청한 경우에만 수행합니다.
- `main` 외 장기 브랜치 생성에는 명시적 사용자 승인이 필요합니다.
- 통합 전 현재 Task의 복구 커밋을 재작성하지 말고 merge commit 또는 fast-forward로 통합합니다. 완료된 기능 브랜치 범위를 넘는 이력 정리에는 명시적 승인이 필요하며 2026-12-16 P17 이력 리셋은 다른 리셋을 승인하지 않습니다.
- Renovate PR(`renovate/**`)도 동일 PR 절차를 따르며 엄격한 최신(up-to-date) 브랜치 보호를 유지합니다. 브랜치 최신화는 GitHub update-branch가 아닌 Renovate 실행(`rebase` 라벨 또는 재실행)으로 수행하고, 보안 우선순위가 높은 순서대로 한 번에 하나씩 병합합니다. 수동으로 닫으면 해당 버전이 무시되므로 Renovate가 닫도록 둡니다. 병합된 이미지 변경은 HOME 재적용을 자동 실행하지 않으며 별도 승인이 필요합니다([POL-0086](../../05.operations/02.policies/10.platform-and-backup/0086-dependency-version-management.md)). 의존성 채택 쿨다운은 배포 시점 기준 minor/patch 7일, major 14일 이상, High/Critical 보안 수정 0일, 신뢰 게시자 2일(1~3일)입니다(R129).
- Draft/WIP PR은 병합 준비 상태가 아니며 잔여 작업을 PR 템플릿에 명시합니다. 다른 에이전트의 진행 중 브랜치는 명시적 조율 없이 수정하지 않습니다.

### 4. GitHub Actions Security Contract

- 모든 워크플로는 최소 권한 `GITHUB_TOKEN`만 요청합니다.
- 장기 저장소 시크릿보다 OIDC 기반 클라우드 자격 증명을 우선하며 워크플로 리뷰 시 장기 시크릿 사용은 `medium` 소견으로 제기합니다.
- 모든 외부 Action은 태그·브랜치·`@latest`가 아닌 40자리 전체 커밋 SHA로 고정합니다(`sha_pinning_required` 활성화).
- `.github/workflow-contract.yml`은 직접 외부 Action의 매니페스트 URL·조회일·런타임·승인 소비자·보안 판정을 기록하며 `scripts/lib/gate/github_workflow_contract.py`가 미등록 Action과 `node24`/`composite` 외 런타임을 거부합니다.
- 로그 출력에 시크릿 노출(`echo $SECRET`, `run: env` 등) 및 `$GITHUB_ENV`/`$GITHUB_OUTPUT`/`run:` 보간에 신뢰할 수 없는 입력 주입은 즉시 `blocker` 소견으로 차단합니다.
- 외부 저장소 재사용 워크플로는 사용 전 SHA 고정과 리뷰를 거칩니다.

### 4.1 Runners and Automation Actors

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

Because self-hosted Renovate uses the owner's token, an actor or author
name cannot tell Renovate from the owner; trust comes from the branch, the
required check and review (R127), never from the name. No workflow uses
`pull_request_target` or `workflow_run`, so a fork PR gets a read-only token
and no secret; Dependabot is absent and is not added.

### 4.2 Writer Freeze and Resume Interface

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

### 5. Execution Boundary and Remote Mutation

로컬·원격 PR·`main` 실행 경계와 변경 유형별 증거 경계는 [Validation routing](../04.quality/0004-validation-routing.md)이 소유하며, 승인된 원격 변경 프로토콜과 추적 워크플로 정의 경계는 [Approval boundaries](../04.quality/0001-approval-boundaries.md#approved-remote-mutation-protocol)가 소유합니다.

### 5.3 QA Definition Trust and Amendment

QA 정의(`.github/workflows/`, `.github/workflow-contract.yml`, `scripts/lib/gate/`, `scripts/validation/ci_gate_runner.py`, `scripts/validation/run-ci-gate.py`, QA 의존성 핀, `.pre-commit-config.yaml`)를 변경할 때는 해당 diff와 리비전에 소유자 실제 수용을 결합하고 비교 기준이 된 신뢰 정의의 출처·리비전을 Task에 기록합니다. 일반 문서 변경에는 이 승인 단계를 추가하지 않으며 승인 재사용은 [approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)를 따릅니다. 후보가 자체 수정한 워크플로·컨트롤러를 통과한 결과만으로 QA 정의 무결성이나 독립 승인을 증명할 수 없으며, 원격 강제 구현 시 특권 `pull_request_target` 체크아웃이나 암묵적 App/자격 증명 생성을 금지합니다.

### 6. Local Instruction Authority

- 본 저장소는 GitHub 네이티브 지침 계층을 채택하지 않습니다.
- 지침 권한은 저장소 로컬 자산에만 존재합니다: 루트 심(`AGENTS.md`, `CLAUDE.md`), 거버넌스 정본(`.agents/`), 폴더 에이전트 가이드([documentation protocol](0003-documentation-protocol.md#readme-and-agentsmd)), 작성된 공급자 어댑터(`.claude/provider.md`, `.codex/provider.md`, `.agents/providers/antigravity/provider.md`).
- 네이티브 런타임 제어 파일과 생성된 투영 파일(`.claude/{settings.json,hooks/,agents/,skills/,output-styles/}`, `.codex/{hooks.json,config.toml,agents/}`, `.agents/{hooks.json,rules/,agents/}`)은 소비자일 뿐 정책 권한을 소유하지 않습니다([bootstrap](../../../.agents/governance/bootstrap.md#authority-and-precedence)).
- GitHub는 저장소 보호·PR 워크플로·Actions 실행 용도로만 사용하며 향후 GitHub 네이티브 지침 파일은 거버넌스의 명시적 채택 전까지 범위 외입니다.

### 8. CI/CD Job Taxonomy

단계별 책임은 [canonical phase matrix](../04.quality/0004-validation-routing.md#canonical-delivery-phase-matrix)가, 전체 CI/CD 및 품질 게이트 제어 평면 아키텍처는 [WS-AD-0003](../02.architecture/01.descriptions/0003-ci-cd-and-quality-gate-orchestration.md)가 설명하며, 정확한 잡 ID·이벤트/권한 경계·게이트 DAG·변경 영향·Action 출처는 `.github/workflow-contract.yml`이 단일 타입 원천으로 소유합니다.

PR 후보는 읽기 전용 권한으로 `changed` 프로필 샤드(`candidate-routing` → `candidate-core` 및 문서 리프 선택 시 `candidate-documents` → 집계 `candidate-quality`)를 실행합니다. `candidate-core`, `candidate-documents`, `main-security`는 `scripts/requirements-controller.lock` 키로 `uv` 의존성을 캐시하며 `pull_request` 이벤트에만 concurrency 취소를 적용해 빠른 `main` 병합 시 진행 중인 `main-security` SARIF 감사가 취소되지 않도록 합니다. 불변 릴리스(immutable releases)와 `main` 전용 수동 릴리스 워크플로(`contents: write` 격리)를 유지하며, `pr-labeler.yml`·`greetings.yml`·`stale.yml` 등 비-QA 잡은 후보 수용 권한이 없습니다. 잡 ID나 필수 컨텍스트 변경 시 workflow-contract, 워크플로 YAML, 추적 보호 목표를 함께 갱신하고 원격 상태를 별도 관찰합니다.

### Issues and Projects

Issue 양식(`.github/ISSUE_TEMPLATE/`)은 요청·우선순위·선택적 링크를 수집하고, Spec은 AC·계약을, Task는 실제 명령·결과·수용·승인을 유지합니다. Task 상태를 Projects에 미러링하기 위해 별도 App/PAT를 추가하지 않습니다([Project automation](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/automating-projects-using-actions)).

### References

- <https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets>
- <https://docs.github.com/en/actions/reference/security/secure-use>
- <https://docs.github.com/en/actions/how-tos/monitor-workflows>
- <https://github.com/zizmorcore/zizmor/releases/tag/v1.28.0>

### Enforcement

#### 7. Completion Gate (GitHub-Specific)

PR 관련 작업 완료 선언 전 다음 5가지를 확인하며, 미충족 항목이 있으면 상태를 `done`이 아닌 `blocked`로 유지합니다.

1. 모든 필수 상태 검사 통과(대기 중이면 사유 명시) 및 원격 브랜치 보호 상태 확인 또는 `unverified` 명시.
2. 필수 리뷰 승인 완료(미완료 시 소유자 명시).
3. 코드 리뷰 및 보안 감사 `blocker` 소견 0건.
4. 원격 보호가 강제하는 경우 CODEOWNERS 리뷰 통지·완료 확인(비활성화 시 사실대로 보고).
5. 시크릿, 장기 자격 증명, 미고정 Action 참조 유입 0건.

#### Limits

6개 규칙(R60, R61, R104, R124, R125, R129)만 자동 검사기가 연결되어 있으며, 나머지 규칙(보호 조회 R1-R8/R130, CODEOWNERS R9-R13, Issues/Tasks R14-R20/R120-R122, PR 리뷰·수용 R21-R34/R123, 병합·브랜치 R35-R44/R54-R56/R128, Renovate R45-R53, 원격 리셋 R131-R133, Actions 보안 R57-R59/R62-R65/R126-R127, QA 정의 신뢰 R89-R98, 로컬 지침 권한 R99-R102, CI/CD 분류 R103/R105-R119; R66-R88은 [Validation routing](../04.quality/0004-validation-routing.md) 및 [Approval boundaries](../04.quality/0001-approval-boundaries.md)로 이관)은 리뷰·인증 조회에 의존합니다.

## 상태 전이 및 승인 절차

### Owner

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 리뷰합니다([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

### Review Triggers

변경은 Task 증거와 함께 제자리 반영합니다. 관련 문서:

- [Provider index](../../../.agents/governance/providers/README.md)
- [Claude adapter](../../../.claude/provider.md)
- [Codex adapter](../../../.codex/provider.md)
- [Antigravity adapter](../../../.agents/providers/antigravity/provider.md)
- [Repository surface](../../../.github/repository-surface.md)
- [Main protection](../../../.github/rulesets/main-protection.md)
- [Platform and backup runbooks](../../05.operations/03.runbooks/10.platform-and-backup/README.md)
- [Git workflow](0004-git-workflow.md)
- [Quality standards](../04.quality/0002-quality-standards.md)
- [Validation routing](../04.quality/0004-validation-routing.md)
- [CI/CD and quality gate architecture](../02.architecture/01.descriptions/0003-ci-cd-and-quality-gate-orchestration.md)
- [AI agent standards](../../../.agents/governance/standards.md)
- [Bootstrap policy](../../../.agents/governance/bootstrap.md)

## 예외 처리 및 만료 규칙

이 정책 자체는 예외를 부여하지 않으며, 별도 승인 작업은 [Approval boundaries](../04.quality/0001-approval-boundaries.md)를 따릅니다.
