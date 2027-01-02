---
title: "Agent Quality and Security Standards"
version: "4.6.3"
type: "governance/workspace-quality-standard"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-QUA-0002"
---

# Agent Quality and Security Standards

## Purpose and Scope

### Objective

이 저장소에서 에이전트가 주도하는 모든 변경에 적용되는 보편적 품질 및 보안 게이트 기준입니다.

### Authority

이 정책은 [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence) 하에서 변경별 검증, 보안, 신뢰성, 생성 산출물 최신성 및 로컬·원격 품질 라우팅의 정본 소유자입니다.

### Applies To

변경별 검증, 보안 베이스라인, 신뢰성 베이스라인, 생성 산출물 최신성 및 로컬·원격 품질 라우팅 전체에 적용됩니다.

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
| A     | Elite       | 정확한 라우팅, 유효한 명령어, 정책 충돌 없음, SSoT 정합성 확보         |
| B     | Strong      | 대부분 정합하며 경미한 누락만 존재                                     |
| C     | Functional  | 동작하나 명확성 또는 커버리지 공백 존재                                |
| D     | Weak        | 다수의 구식 참조 또는 모호한 지침 존재                                 |
| F     | Failing     | 하드코딩 시크릿, 깨진 거버넌스 링크, 상충하는 지침 존재                |

품질 차원(Quality dimensions):

- 실행 가능성(Actionability): 지침은 구체적이고 검증 가능해야 합니다.
- 간결성(Conciseness): 일반적 미사여구를 배제합니다.
- 정확성(Accuracy): 모든 참조는 현재 저장소 구조와 일치해야 합니다.

### 2. Security Baseline

- 평문 자격 증명(plaintext credentials)은 소스 제어 설정 파일을 포함해 절대 커밋하지 않습니다.
- 시크릿 매니저나 마운트된 시크릿 파일을 우선 사용합니다.
- 시크릿 스캔 허용 목록 계약은 `.agents/config/secret-scan-allowlist.json`(`schema_version: "1.0.0"`, 기본 `entries: []`)이 소유하며, `scripts/validation/check-secret-scan-allowlist.py`가 스키마 위반·만료 항목·필수 사유 누락 시 fail-closed(종료 코드 `2`)로 차단하고 `scripts/validation/verify-fast.sh`가 이를 자동 실행합니다.

제품의 런타임 보안 규칙은 이 워크스페이스 정책이 아니라 제품 소유 문서에 귀속되며, 각 이전 규칙의 의미는 아래 소유자가 유지합니다.

| Former rule | Product owner |
| --- | --- |
| QUALITY-STANDARDS-R8, R15 (네트워크 경계 및 격리) | [REQ-0014-FR-0001](../../01.requirements/0014-standardize-infra-net.md) and [Service Interface Network Policy](../../05.operations/02.policies/02.gateway-and-networking/0111-service-interface-network.md) |
| QUALITY-STANDARDS-R9 (최소 권한 런타임 기본값) | [POL-0006-R43](../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md) |
| QUALITY-STANDARDS-R10 (중앙 인증) | [REQ-0002-FR-0001 and FR-0002](../../01.requirements/0002-auth.md), with the Keycloak choice in [02-Auth Keycloak Operations Policy](../../05.operations/02.policies/03.identity-and-access/0014-keycloak.md) |
| QUALITY-STANDARDS-R11 (최소 권한 RBAC/ABAC) | [POL-0006-R45](../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md) |
| QUALITY-STANDARDS-R13 (Docker secrets 또는 OpenBao 흐름) | [REQ-0003-FR-0001 and FR-0002](../../01.requirements/0003-security.md) and [POL-0006-R2](../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md) |
| QUALITY-STANDARDS-R14 (컨테이너 하드닝) | [POL-0006-R44](../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md), 수동 리뷰 기준 유지 |
| QUALITY-STANDARDS-R16 (인그레스 TLS) | [REQ-0001-FR-0001 and FR-0003](../../01.requirements/0001-gateway.md) |

위 항목 변경 시 검증 선택은 [change-type verification matrix](0004-validation-routing.md#change-type-verification-matrix)를 따르며 은퇴한 규칙 ID는 재사용하지 않습니다.

#### Bounded npm risk acceptance

현재 활성화된 npm 위험 수용(risk acceptance)은 없습니다. `GHSA-vfj7-8cjw-p6xm`에 대한 단일 제한 수용은 2026-10-23 GitHub 권고 철회 후 은퇴되었으며, 유일한 추적 npm lockfile 감사는 `leaf.opsflow-smtp-npm-production-audit`가 수행하고 CI 계약은 모든 `npm_audit_acceptance` 레코드를 거부합니다. 새 수용이 필요하면 권고 ID, 잠금 체인, 소유자 승인, 승인 후 최대 30일 만료 및 부정 픽스처를 포함한 검토된 정책 개정이 필요합니다. 수용은 취약점 수정이나 브랜치 보호 우회가 아니며, 감사 생략·임계값 하향·`continue-on-error`·포괄 예외·개발 감사 누락은 금지됩니다.

후보 수락(candidate acceptance)은 원격 PR 후보 검증과 [risk](#11-review-risk) 기반 리뷰가 소유하며, `main` 푸시 보안 검사는 병합 후 관측으로 유지됩니다.

### 3. Reliability Baseline

- 정기 QA는 현행 문서 형식·템플릿·프런트매터·식별자·관계·링크·수명주기·보존 규칙과 본 워크스페이스의 Docker/Compose 서비스·설정·운영 계약을 포괄합니다.
- 보조 파서, 셀렉터, 스타일 컨트롤러 또는 릴리스 회귀 테스트는 위 현행 계약 중 하나를 증명해야 합니다. 에이전트 응답 점수, 과거 마이그레이션 집계 또는 완료된 Task의 고정 해시는 정기 품질 계약이 아닙니다.
- 완료된 문서의 상태·문구·목록에 묶인 이벤트성 기대치나 은퇴 파일·헬퍼·심볼에만 결합된 단언은 제거합니다. 현행 레지스트리 검증기와 의미 있는 경계 회귀 테스트가 지속적 보장을 소유하며, 구식 기대치를 영구 금지명 목록으로 대체하지 않습니다. 일반적 바이트 보존·복구·호환성 증명은 현행 계약으로 유지합니다.
- 명시적 스킬 평가(Skill evaluation)는 정기 저장소 QA 외부에 짝지어진 task/output/scoring/aggregate 근거를 보존할 수 있으며, 평가 README가 경로를 안내하고 에이전트 정책이 권위와 중단 조건을 소유합니다. 대표 점수는 스킬 전체 커버리지나 런타임 활성화·Task 인수가 아닙니다.
- 동작 변경은 집중 실패 재현과 회귀 근거가 필요합니다. 문구만 바꾸는 변경은 적용 대상 콘텐츠·스타일 검증만 필요하며 신규 구현 테스트나 일괄 커버리지 수치를 강제하지 않습니다.
- **커버리지 전략(diff coverage + Node 패키지 하한)**: Google Testing Blog의 diff-coverage 모범 사례에 따라 변경된 Python 실행 행은 `python3 scripts/validation/check-python-diff-coverage.py --base-ref origin/main`(표준 라이브러리 `trace` + `ast`, 기본 권고 모드 및 `--min-coverage` 선택 강제)로 측정합니다. Node 패키지 `OpsflowSmtp`는 `leaf.opsflow-smtp-node-coverage`로 80% line/branch/function 하한을 유지합니다. 빠른 로컬 검증은 `bash scripts/validation/verify-fast.sh --changed`가 금지 경로·`.workspace-tmp/` 잔여물·시크릿 허용 목록 계약(`check-secret-scan-allowlist.py`)·변경된 Compose dry-run·Conftest Rego·Python 린트/테스트 및 `OpsflowSmtp` 커버리지를 통합 확인합니다.
- 런타임 헬스, 라이브 스모크, 운영자 인수, 백업 및 복구 증거는 승인된 서비스 Task에 속합니다. Compose 렌더나 정적 하드닝만으로는 이를 증명할 수 없습니다. 인시던트의 `resolved` 전환 조건은 R40을 따릅니다.
- 로컬 격리 준비성 증거(Compose readiness, sample-service 공급망, 로컬 배포 리허설)는 정적 검사와 구분되는 실제 실행이며 현재 Task에 마스킹된 요약만 기록합니다. 실행 조건과 방식은 [Validation routing](0004-validation-routing.md#observed-cost-and-readiness-lanes)이 소유합니다.
- QA 최적화는 다음 순서로 수행합니다: 중복 리프 제거 -> 문서 콘텐츠 검사와 검증기 회귀 테스트 분리 -> 단일 실행 내 파싱·Git 읽기 공유 -> 변경 영향 기반 선택 -> [Execution Boundary](0004-validation-routing.md#execution-boundary)의 전체 실행 식별자가 일치하는 좁은 결과만 재사용. 최적화 주장은 반드시 실행 전후 계측 수치로 비교하며 수치 없이 빠르다고 주장하거나 대형 전역 캐시·신규 게이트부터 도입하지 않습니다.
- 비기능 요구사항(NFR)은 ISO/IEC 25010 품질 특성 1개와 ISO/IEC 25023 측정 기준(대상, 단위, 환경, 허용 기준)을 명시합니다. 제외하는 특성은 사유를 적고 프로젝트 전체에 일괄 임계값을 강제하지 않으며 별도 준수 게이트를 신설하지 않습니다.
- 일회성 QA 은퇴는 지속 보장을 현행 소유자로 이전 -> 호출자·등록 제거 -> 전용 헬퍼·픽스처·테스트 삭제 -> 유용한 실제 결과를 기존 Task/이력에 보존하는 순서로 진행합니다.
- Stage 98은 [documentation protocol](../03.process/0003-documentation-protocol.md#document-retention-and-retirement)의 R213이 허용하는 `deprecated` 영구 레코드만 보관하며, 코퍼스 수명주기 점유 검사가 README 외 비허용 추적 파일을 실패 처리합니다.
- `scripts/lib/` 공유 라이브러리와 실행 가능 QA 소유자는 의미 있는 테스트 근거를 유지합니다. 비변이 보조 라이브러리는 입증된 현행 소비자를 통해 유지할 수 있으며, 변이·소비자 누락·안전하지 않은 경로·부정확한 import 선언은 매니페스트 계약이 거부합니다.
- 라이브러리 동작 근거는 추적·수락된 테스트 소유자와 실제 API/픽스처 사용으로 판단합니다. 디렉터리 미러링은 기본 구조일 뿐 이중 근거 의무가 아니며, 소스 토큰 금지·테스트 집계 스캔·은퇴 파일명 단언은 동작 검증을 대체하지 못합니다.
- 연수·파일명·테스트 수·실패 결과만으로 검사를 삭제하지 않습니다. 제거된 검사는 처분과 지속 소유자를 가져야 하며 실패한 필수 검사는 수리되거나 승인 계약에 따라 의도적으로 은퇴될 때까지 실패로 유지됩니다.
- 구현이 정본 규칙과 충돌하면 현재 Task(또는 변경 설명)에 충돌·결정·변경 순서를 기록하고, 생산자·소비자·스키마·현행 지침·테스트를 하나의 논리 변경으로 함께 수정합니다. 테스트 기대치만 고치거나 규칙만 완화해 통과시키지 않으며, 정본 규칙 변경 자체는 [approval boundaries](0001-approval-boundaries.md#authorization-source-and-records)에 따라 소유자 승인이 필요합니다.
- 변경 위험도에 맞는 독립 리뷰와 변경 소유자가 선택하는 최소 검사만 수행하며, 전체 스위트 재실행이나 미변경 입력에 대한 반복 리뷰, 제품 목적과 무관한 QA 추가를 금지합니다.
- 검증기 실패를 검사나 대상 콘텐츠 삭제로 숨기지 않습니다. 검사 자체가 과도하거나 틀렸다면 R65-R69에 따라 정본 규칙과 함께 교정합니다.

### 4. Execution Boundary

어떤 검사가 어떤 경계에서 얼마나 자주 실행되는지와 무거운 검사·전체 감사 예산은 [Validation routing](0004-validation-routing.md)이 소유합니다.

#### Canonical delivery phase matrix

전달 단계 매트릭스와 Git 이벤트 검사 단계는 [Validation routing](0004-validation-routing.md#canonical-delivery-phase-matrix)이 소유합니다.

### 8. Workflow and Language Routing

- [bootstrap](../../../.agents/governance/bootstrap.md#canonical-load-order)의 단일 로드 순서를 따릅니다.
- 반복 가능한 오케스트레이션은 [workflows](../../../.agents/governance/workflows.md)를 따릅니다.
- [document language](../03.process/0003-documentation-protocol.md#document-language)의 문서 언어 우선순위와 [README navigation](../03.process/0003-documentation-protocol.md#readme-navigation) 규칙을 적용합니다.
- 쓰기 권한은 [approval boundaries](0001-approval-boundaries.md)로 해석합니다.

### 9. Completion Routing

완료 확인에는 [before completion](0003-task-checklists.md#before-completion)만 사용합니다. 조건부 하네스·증거·문서·제어 게이트 조항이 적용할 품질 검사를 결정하며, PR 특화 완료 게이트는 [GitHub governance](../03.process/0005-github-governance.md#7-completion-gate-github-specific)가 소유합니다.

### 6. Generated-Artifact Freshness

저장소 콘텐츠로부터 생성되는 산출물은 완료 전 QA의 일부로 재생성해야 합니다. 재생성은 선택적 정리가 아니라 필수 검증 단계입니다.

- **생성 경로 인덱스**: 없음. 저장소 로컬 LLM Wiki와 그 추적 출력 2건은 2026-09-10 생성기와 함께 은퇴되어 문서 추가·삭제·개명 시 별도 인덱스 재생성 단계가 없습니다.
- **지식 그래프(`graphify-out/`)**: 로컬 생성 산출물이며 `.gitignore`로 미추적 유지합니다. CLI가 있으면 API 토큰 비용이 없는 단발 `graphify update .`로 갱신하고 건너뛴 경우 보고합니다. 매 커밋 148 MiB blob 교체를 막기 위해 다시 추적하지 않으며, `pre-commit` 훅은 `exclude: '^graphify-out/'`를 유지합니다.
- **일반 규칙**: 생성 산출물을 검사 통과용으로 수동 편집하지 않고 반드시 생성기를 재실행한 뒤 별도 논리 단위로 커밋합니다.

#### Review and Evidence-Update Reuse

최종 리뷰와 근거 갱신 재사용은 영향 슬라이스 재검증과 보호 표면 전문가 리뷰를 포함해 [Workflows](../../../.agents/governance/workflows.md#review-scope-and-evidence-updates)를 따릅니다. 근거 전용 Task 갱신은 별도의 독립 소스 리뷰 게이트를 만들지 않습니다.

#### Fixture Ownership

현행 수명주기·파서·게이트 계약이 바뀌면 집중 픽스처를 사용하고, 변경된 불변식의 유효/무효 사례를 재사용합니다. 문구 수정만으로 모델 실행이나 두 번째 전체 스캔을 요구하지 않습니다. 권한·소유권·심볼릭 링크·fail-closed 실행에 대한 부정 사례는 반드시 유지하며, 스위트 축소가 동작 커버리지 누락으로 이어져서는 안 됩니다.

### 10. Formatting and Linting Ownership

커밋 시점에는 줄 끝 공백·EOF 검사가 읽기 전용으로 실행되며 Ruff format과 Oxfmt는 `--check`, markdownlint는 `fix: false`로 실행됩니다. 수정이 필요하면 지정 파일에 대해 `scripts/validation/check-text-style.py --write`, `ruff format`, `oxfmt`, `markdownlint-cli2 --fix`를 별도로 실행한 뒤 변경 diff를 검토하고 필요한 파일·헝크만 다시 스테이징하여 정상 커밋합니다. 검사기가 미스테이징 내용을 자동으로 인덱스에 추가해서는 안 되며 별도 포매팅 도구를 추가하지 않습니다.

- `.pre-commit-config.yaml`이 공유 포매터·린터 실행을 소유하고, 등록된 프로젝트 로컬 패키지 스크립트가 해당 패키지 범위를 소유합니다. 설정 파일만으로는 실행 소유권이 성립하지 않으며, 파일 범위당 하나의 포매팅 소유자만 유지합니다.
- Python은 `ruff.toml`에 고정된 Ruff format·`ruff check`와 `ty.toml`에 고정된 `ty`만 사용합니다(`ty: ignore[rule]`만 유효, `type: ignore` 무효). JavaScript/TypeScript는 `.oxfmtrc.json`·`.oxlintrc.json`에 고정된 Oxfmt·Oxlint만 사용하며(ESLint/Prettier 미사용, `.prettierignore` 금지) Oxfmt가 줄 끝·공백·EOF까지 소유합니다.
- 포매팅 설정은 도구 기본값이나 머신 버전에 맡기지 않고 저장소 설정에 고정합니다. 저장소 등록 에이전트 편집 훅은 결함만 보고하고 기본적으로 파일을 덮어쓰지 않으며(명시적 opt-in 포맷만 등록 소유자 합의 하에 허용), 모든 등록 포매터·린터는 `files` 셀렉터로 소유 파일 유형을 엄격히 제한합니다.
- 검증기는 줄바꿈 위치에 의존하지 않아야 하며, 예외 마커는 해당 줄에 명시합니다. 포매터 도입·변경 시에는 깨지는 검사를 먼저 수정한 뒤 별도 커밋 1건으로 코퍼스를 일괄 포맷합니다.

### 11. Review Risk

모든 변경은 위험 등급에 맞는 리뷰를 받습니다(R244-R247). 파일명·행 수·보호 경로 여부 자체가 아니라 실제 영향과 권위 변화로 등급을 분류합니다. 승인·쓰기 권위, 시크릿/공개·격리 경계, 파괴적·마이그레이션 동작, 동시성, CI 결과 무결성, 규범 정책·공유 계약 의미를 바꾸면 고위험(high-risk)으로 분류해 미구현 독립 리뷰어 1인의 읽기 전용 리뷰와 필요한 경계 전문가 리뷰를 받습니다.

그 외 실행 코드·테스트 변경은 중위험(medium-risk)으로 새 컨텍스트의 미작성 리뷰어 1인 기본 리뷰를 받습니다. 일반 문서·README 수정이나 규칙·범위·승인 의미를 바꾸지 않는 사실 기반 Task 근거 기록은 저위험(low-risk)으로 집중 검사와 작성자 점검(비교 대상과 미검사 항목 명시; 독립 리뷰로 호칭 금지)으로 마감할 수 있습니다. 등급이 모호하면 더 높은 등급을 적용합니다.

[protected-surface evidence](0001-approval-boundaries.md#protected-surfaces), 전문가 리뷰 의무, 운영자 승인은 각자의 경계에서 그대로 유지됩니다. 포매팅·정적 린트·커밋 문법·시크릿 스캔·스키마/메타데이터 계약은 설치된 Git 훅과 `candidate-quality`가 담당하므로, 리뷰어는 해당 결과를 재확인하고 명세 정합성·보안/격리 경계·로직/테스트 충분성·유지보수성·롤백 준비성에 집중합니다. `size/xl` PR은 분할하거나 단일 변경 사유를 PR에 명시합니다(레이블 자체는 병합 차단 안 함).

## 단계별 검증 매트릭스 (Commit · Push · PR · Merge)

### 5. Change-Type Verification Matrix

변경 단위별 검사 매트릭스는 [Validation routing](0004-validation-routing.md#change-type-verification-matrix)이 소유하며, 아래 증거 의미는 이 정책에 유지됩니다.

PASS 판정은 기준 인수, 승인, 통합 또는 런타임 활성화가 아닙니다. `ACCEPTED_RISK`는 원래 만료일을 가진 유형화된 보안 예외일 뿐 취약점 수정이나 라이브 서비스 성공이 아닙니다. 합성 픽스처는 임의 에이전트 산문이나 공급자 성능을 증명하지 않으며, 누락된 필수 증거는 그대로 `FAIL`, `BLOCKED`, `NOT_RUN` 또는 `unverified`로 유지합니다. 독립 리뷰는 정확한 diff·계약·실제 결과를 읽으며 현재 Task가 이를 소유합니다.

### Limits

규칙 표에서 위반을 직접 거부·실패시키는 자동 검사가 연결된 항목은 4개(R17, R40, R52, R56)이며 나머지 규칙은 리뷰 또는 수동 근거에 의존합니다. R8-R11, R13-R16은 제품 소유자로 이전되었고 R70-R158, R173-R204, R207-R212는 [Validation routing](0004-validation-routing.md)으로 이전되어 여기서 재사용하지 않습니다. `단계별 검증 매트릭스` 아래 서술된 증거 의미는 규칙 표 외부 항목입니다.

## 실패 처리 및 예외 기준

여기서는 예외를 부여하지 않으며, 별도 승인 작업은 [Approval boundaries](0001-approval-boundaries.md)를 따릅니다.

### Ownership

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 리뷰합니다([approval boundaries](0001-approval-boundaries.md#authorization-source-and-records)).

#### Review Triggers

변경은 Task 근거와 함께 제자리에 반영합니다; 관련 문서:

- [Validation routing](0004-validation-routing.md)
- [GitHub governance](../03.process/0005-github-governance.md)
- [Agentic policy](../../../.agents/governance/agentic.md)
- [Git workflow](../03.process/0004-git-workflow.md)
