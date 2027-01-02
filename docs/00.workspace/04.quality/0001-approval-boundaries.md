---
title: "Approval Boundaries"
version: "3.0.7"
type: "governance/workspace-quality-standard"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-QUA-0001"
---

# Approval Boundaries

## Purpose and Scope

### Objective

승인은 명시된 표면, 작업, 증거 경로 및 복구 경계에 결합되며 위임이나 공급자 인계를 통해 확장되지 않습니다.

### Authority

이 정책은 [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence) 아래에서 보호 작업과 보호 표면 승인의 정본 소유자입니다.

### Applies To

행위자(actors), 소유 표면, 보호 작업 및 현재 신뢰할 수 있는 승인 출처에 적용합니다.

## 품질 속성과 위험 등급

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| APPROVAL-BOUNDARIES-R1 | Always | Required: treat an authorization from the current trusted user, operator or native provider channel as valid only for its stated actor, operation, subject, revision or scope, and recovery boundary | none | none |
| APPROVAL-BOUNDARIES-R2 | Authorization record in a Task, schema, CLI argument or hook | Forbidden: treating it as an authenticator or as authorizing itself | none | none |
| APPROVAL-BOUNDARIES-R3 | Missing, mismatched, expired, revoked or Historical approval | Forbidden: granting a current operation from it | none | none |
| APPROVAL-BOUNDARIES-R4 | Hooks and provider fields | Forbidden: lowering a native sandbox or creating authorization through them | none | none |
| APPROVAL-BOUNDARIES-R5 | Protected operation | Required: the controller resolves the latest actual user message or native permission origin, confirms actor, operation, target/path, revision or scope, recovery and withdrawal, then compares the result with the Task's structural record | none | none |
| APPROVAL-BOUNDARIES-R6 | Trusted origin absent or insufficient | Required: mark only the dependent operation `BLOCKED` | none | none |
| APPROVAL-BOUNDARIES-R7 | Trusted origin absent or insufficient | Required: continue independent safe work | none | none |
| APPROVAL-BOUNDARIES-R8 | Unsupported protected operation | Allowed: an operator performs it directly through its trusted channel | none | none |
| APPROVAL-BOUNDARIES-R9 | Approved local authoring | Allowed: edit documentation, redacted examples, synthetic inputs and metadata without executing the depicted commands | none | none |
| APPROVAL-BOUNDARIES-R10 | Reading a secret value | Required: apply its own approval rule | none | none |
| APPROVAL-BOUNDARIES-R11 | Sensitive target, live mutation, remote write outside the request's branch and pull request, credential operation or destructive recovery | Required: wait for its exact target under this policy | none | none |
| APPROVAL-BOUNDARIES-R12 | Secret-specific execution evidence and redaction boundary | Required: take them from [Environment constraints](../../../.agents/governance/environment-constraints.md#22-approved-secrets-work-protocol) | none | none |
| APPROVAL-BOUNDARIES-R13 | Always | Forbidden: printing, recording, summarizing, quoting or committing secret values, credentials, private keys, tokens, raw auth/log payloads or shell history | none | none |
| APPROVAL-BOUNDARIES-R14 | Sanitized operational evidence | Allowed: recording value-free identifiers, paths, counts, status and command outcome | none | none |
| APPROVAL-BOUNDARIES-R15 | Reading or processing a secret value | Required: separate explicit approval for a concrete target, operation, redaction boundary, validation and recovery | manual | none |
| APPROVAL-BOUNDARIES-R16 | Auth files, raw logs or shell history | Forbidden: reading them without the same concrete authorization | none | none |
| APPROVAL-BOUNDARIES-R17 | Auth files, raw logs or shell history | Forbidden: treating their presence in a document, fixture or task as that authorization | none | none |
| APPROVAL-BOUNDARIES-R18 | Current explicit request | Allowed: the work it names through its purpose, target, impact and recovery, including source, tests, documents, governance and enforcer changes, logical commits, the branch push, its pull request and the requested merge after required checks pass | none | none |
| APPROVAL-BOUNDARIES-R19 | Approval already given inside the request scope | Forbidden: asking again for that approval | none | none |
| APPROVAL-BOUNDARIES-R20 | Operation whose exact target the request does not name (runtime restart, rollout or deployment, remote mutation outside the request's branch and pull request, credential issue/rotation/revocation, data or volume deletion, public endpoint, anything billed) | Required: wait for that target, not for a second approval | none | none |
| APPROVAL-BOUNDARIES-R21 | The user names the target | Required: run the operation | none | none |
| APPROVAL-BOUNDARIES-R22 | Meaning shared by the four workspace repositories | Required: treat the owner `@buenhyden` as its one joint decision maker | none | none |
| APPROVAL-BOUNDARIES-R23 | Shared contract | Required: activate it only by the owner's explicit approval naming the contract, its revision and the repositories it applies to | manual | none |
| APPROVAL-BOUNDARIES-R24 | Shared contract adoption | Required: each repository records its own adoption in its own Task | none | adoption record in that repository's Task |
| APPROVAL-BOUNDARIES-R25 | Adoption by another repository | Forbidden: deciding or recording it | none | none |
| APPROVAL-BOUNDARIES-R26 | Shared contract revision | Required: treat it as draft until approval, approved after it, and adopted only once this repository's producers and consumers implement it on `main` and are verified | none | none |
| APPROVAL-BOUNDARIES-R27 | Partial adoption | Required: call it partial | none | none |
| APPROVAL-BOUNDARIES-R28 | Adoption record | Required: name contract id and version, single authoring owner, approver and date, scope, exceptions, effective date, migration, rollback and the revision each consumer reads | none | adoption record |
| APPROVAL-BOUNDARIES-R29 | Role permissions | Required: take them from canonical role frontmatter | none | none |
| APPROVAL-BOUNDARIES-R30 | Provider/model and permission translations | Required: take them from the [Provider registry](../../../.agents/governance/providers/registry.yaml) | none | none |
| APPROVAL-BOUNDARIES-R31 | Lifecycle, retry and stop behavior | Required: take it from [Workflows](../../../.agents/governance/workflows.md) | none | none |
| APPROVAL-BOUNDARIES-R32 | Always | Forbidden: provider facts overriding agent governance policy | none | none |
| APPROVAL-BOUNDARIES-R33 | Untracked or ignored scratch state | Forbidden: treating it as evidence | none | none |
| APPROVAL-BOUNDARIES-R34 | Always | Required: preserve other workers' dirty state | none | none |
| APPROVAL-BOUNDARIES-R35 | Ownership cannot be proven | Required: stop | none | none |
| APPROVAL-BOUNDARIES-R36 | Configured hook or provider surface | Forbidden: treating it as proof of adoption; it proves tracked configuration only | none | none |
| APPROVAL-BOUNDARIES-R37 | Cost, token and time limits | Forbidden: treating them as safety authorization | none | none |
| APPROVAL-BOUNDARIES-R38 | Cost, token and time limit preflight | Required: follow [Agentic policy](../../../.agents/governance/agentic.md), its owner | none | none |
| APPROVAL-BOUNDARIES-R39 | Explicit policy-maintenance request | Allowed: matching reversible policy text edits within the writer's permission profile | none | none |
| APPROVAL-BOUNDARIES-R40 | Explicit policy-maintenance request | Forbidden: treating it as authorizing a protected operation the edited policy describes | none | none |
| APPROVAL-BOUNDARIES-R41 | Scratch deletion | Forbidden: inferring deletion safety from parent ignore probes | none | none |
| APPROVAL-BOUNDARIES-R42 | Scratch ownership | Required: bind it to the controller that created the path | none | none |
| APPROVAL-BOUNDARIES-R43 | Scratch handling | Required: separate inspection from deletion | none | none |
| APPROVAL-BOUNDARIES-R44 | Deleting ignored or untracked scratch | Required: delete only after review of its exact owner, path and disposition | manual | none |
| APPROVAL-BOUNDARIES-R45 | Scratch ownership cannot be proven | Required: stop | none | none |
| APPROVAL-BOUNDARIES-R46 | Reviewer worktrees | Required: isolate them from implementation worktrees | none | none |
| APPROVAL-BOUNDARIES-R47 | Always | Required: preserve every task-owned or user-owned dirty path | none | none |
| APPROVAL-BOUNDARIES-R48 | Digest mismatch | Required: stop | none | none |
| APPROVAL-BOUNDARIES-R49 | Staged paths | Required: reconcile them against the approved ledger | none | none |
| APPROVAL-BOUNDARIES-R50 | Unstaged review-fix round | Forbidden: mutating the index | none | none |
| APPROVAL-BOUNDARIES-R51 | After a concurrency incident | Required: rerun all affected gates before reporting completion | none | none |
| APPROVAL-BOUNDARIES-R52 | Approved documentation | Allowed: `doc-writer` edits it | none | none |
| APPROVAL-BOUNDARIES-R53 | Roles other than `doc-writer` | Forbidden: editing documentation unless their Task explicitly includes a documentation update | none | none |
| APPROVAL-BOUNDARIES-R54 | Role whose canonical `permission_profile` is `read-only` | Required: remain read-only even when routing or reviewing writable work | none | none |
| APPROVAL-BOUNDARIES-R55 | Policy change | Required: `rules-engineer` review | manual | none |
| APPROVAL-BOUNDARIES-R56 | User approves remote GitHub mutation | Required: bind the action to a concrete repository and remote surface before changing state | none | none |
| APPROVAL-BOUNDARIES-R57 | User approves remote GitHub mutation | Required: Task evidence includes approval source, target repository, target setting or object, command class, before- and after-state evidence and rollback or recovery path | none | Task evidence |
| APPROVAL-BOUNDARIES-R58 | Remote GitHub mutation | Forbidden: bypassing required checks, weakening protected-branch rules or exposing GitHub secrets unless the user names that concrete action and target | none | none |
| APPROVAL-BOUNDARIES-R59 | Read-only remote checks | Allowed: recording them as verification evidence | none | none |
| APPROVAL-BOUNDARIES-R60 | Remote state approved but not changed | Required: report it as verified-only, not as a mutation | none | none |
| APPROVAL-BOUNDARIES-R61 | Tracked workflow file | Forbidden: treating it as evidence that a remote schedule, manual dispatch, job or required check ran | none | none |
| APPROVAL-BOUNDARIES-R62 | Approved workflow definition | Allowed: authoring and validating it locally and pushing it with the request's branch and pull request | none | none |
| APPROVAL-BOUNDARIES-R63 | Until the user names the repository and remote surface | Forbidden: dispatching a workflow, enabling it remotely or changing GitHub checks, rulesets, branch protection, environments, deployments or releases | none | none |
| APPROVAL-BOUNDARIES-R64 | Merging a pull request | Required: merge only a PR the current request asks to merge, after its required checks pass | none | none |
| APPROVAL-BOUNDARIES-R65 | Always | Required: the direct user's current request prevails over an older policy text, Task record or earlier selection that it contradicts | none | none |
| APPROVAL-BOUNDARIES-R66 | User questions within one task | Required: ask at most the per-task limit the interaction policy value owner sets, counted per question item across the parent, its children, resumes, provider changes and branch or worktree handoffs of the same request together | Shared pre-tool question gateway on the structured question tool (task question ledger) | Task question ledger |
| APPROVAL-BOUNDARIES-R67 | The question budget is exhausted | Required: hold only the mutation the open question affects and continue independent safe work | none | none |
| APPROVAL-BOUNDARIES-R68 | An item already answered, selected or approved within the request, including its branch handoff | Forbidden: asking it again | none | none |
| APPROVAL-BOUNDARIES-R69 | Passing automated check or independent review | Forbidden: treating it as an approval or authorization | none | none |

### Authorization Source and Records

현재 신뢰할 수 있는 사용자, 운영자 또는 네이티브 공급자 채널의 승인은 명시된 행위자·작업·대상·리비전(범위)·복구 경계에만 유효합니다. Task, 스키마, CLI 인자, 훅에 기록된 승인 텍스트는 구조적 기록일 뿐 인증 수단이 아니며 스스로 권한을 부여할 수 없습니다. 누락·불일치·만료·철회·과거 승인은 현재 작업을 허용하지 않으며, 훅이나 공급자 필드로 네이티브 샌드박스를 낮추거나 승인을 생성할 수 없습니다.

보호 작업을 수행하기 전 컨트롤러는 최신 실제 사용자 메시지 또는 네이티브 권한 출처를 확인해 행위자·작업·대상/경로·리비전·복구·철회 여부를 검증하고 Task 기록과 대조합니다. 신뢰 출처가 없거나 불충분하면 의존 작업만 `BLOCKED`로 표시하고 독립적인 안전 작업은 계속 진행합니다.

**High-Autonomy 3-Class Action Boundary (`.agents/governance/autonomy-and-codification.md`)**

- **Auto-Allow**: 읽기 전용 탐색, 격리 `.worktrees/` 구현, 로컬 검증(`verify-fast.sh`), 논리적 커밋, 기능 브랜치 푸시, PR 생성·리뷰 반영, 그리고 4대 조건(① 로컬 `verify-fast.sh` PASS, ② 독립 평가자 `anti_tamper` PASS, ③ 원격 CI 전체 PASS, ④ 병합 충돌 0건) 충족 시 가드된 자율 병합(Guarded Autonomous Merge).
- **Require Approval Hold**: 프로덕션 Compose 런타임 변경·재기동, 요청 브랜치·PR 외 원격 제어 평면 변경, 자격 증명 발급·교체·폐기, 데이터·볼륨 삭제, 공개 엔드포인트 노출, 유료 자원 생성 및 보호 표면 정책 완화.
- **Hard Deny**: `.env`/`secrets/**` 값 읽기·출력·커밋, `.workspace-tmp/` 외부 파괴적 `rm -rf`, `git push --force` 및 `main` 직접 푸시, DB `DROP`/`TRUNCATE`, 대량/미추적 파일 삭제, 가드레일 자체 약화, 비가역적 프로덕션 변경.

**Core Rules**

- 시크릿 값, 자격 증명, 개인키, 토큰, 원시 인증/로그 페이로드, 셸 이력은 절대 출력·기록·요약·인용·커밋하지 않습니다. 마스킹된 운영 증거에는 값 없는 식별자·경로·건수·상태·명령 결과만 기록하며 세부 경계는 [Environment constraints](../../../.agents/governance/environment-constraints.md#22-approved-secrets-work-protocol)를 따릅니다.
- 시크릿 값 읽기·처리는 구체적 대상·작업·마스킹 경계·검증·복구 경로를 명시한 별도 승인이 필요하며, 문서나 픽스처에 경로가 적혀 있다는 사실만으로 승인이 성립하지 않습니다.
- A current explicit request authorizes the work it names: 현재 명시적 요청은 그 목적·대상·영향·복구 범위 내 작업(소스·테스트·문서·거버넌스·검증기 수정, 논리적 커밋, 브랜치 푸시, PR 생성, 필수 검사 통과 후 요청된 병합)을 승인하며 이미 승인된 범위 내에서 재승인을 묻지 않습니다.
- 요청에 정확한 대상이 명시되지 않은 작업(런타임 재기동·롤아웃·배포, 요청 PR 외 원격 변경, 자격 증명 작업, 데이터·볼륨 삭제, 공개 엔드포인트, 과금 항목)은 waits for that
  target, not for a second approval 원칙에 따라 정확한 대상을 지정받을 때까지 대기합니다.
- 직접 사용자의 최신 요청은 상충하는 과거 정책 문구·Task 기록·이전 선택보다 우선합니다.
- 명확화 질문은 [interaction policy](../../../.agents/config/interaction-policy.json)(요청 단위 무제한, `max_questions_per_task: null`)를 따르며 이미 답변·선택·승인된 항목(브랜치·워크트리 인계 포함)은 다시 묻지 않습니다.
- 자동 검사 통과나 독립 리뷰는 증거일 뿐 승인·권한 부여가 아닙니다.
- 4개 워크스페이스 저장소(`blog-data`, `Project-Template`, `hy-home.docker`, `hy-home.k8s`)의 공유 계약은 공동 소유자 `@buenhyden`의 명시적 승인으로만 활성화되며 각 저장소는 자신의 Task에 채택을 개별 기록합니다.
- 역할 권한은 정본 역할 frontmatter에서, 모델·권한 번역은 [Provider registry](../../../.agents/governance/providers/registry.yaml)에서, 생명주기·재시도·중단 동작은 [workflows.md](../../../.agents/governance/workflows.md)에서 가져오며 공급자 사실이 거버넌스 정책을 덮어쓸 수 없습니다.
- 미추적·무시 스크래치 상태는 증거가 아니며, 소유권을 증명할 수 없으면 즉시 중단합니다. 비용·토큰·시간 한도는 안전 승인이 아니라 실행 가드레일이며 [Agentic policy](../../../.agents/governance/agentic.md)가 소유합니다.

**Shared-worktree Safeguards**

- 상위 ignore 검사 결과만으로 삭제 안전성을 추론하지 않고 생성 컨트롤러에 소유권을 결합해 조회와 삭제를 분리합니다.
- 무시·미추적 스크래치는 정확한 소유자·경로·처분을 리뷰한 뒤에만 삭제하며 소유권 미확인 시 중단합니다.
- 리뷰어 워크트리는 구현 워크트리와 분리하고 Task·사용자 소유 변경 경로를 보존하며 동시성 사고 후 영향받는 모든 게이트를 재실행합니다.

**Documentation Write Permission**

- `doc-writer`가 승인된 문서를 편집하며 기타 역할은 Task에 명시된 문서 갱신 외 읽기 전용을 유지합니다. 정본 `permission_profile`이 `read-only`인 역할은 쓰기 가능 작업을 라우팅·리뷰할 때도 읽기 전용을 유지하며, 정책 변경은 `rules-engineer` 리뷰를 거칩니다.

### Approved Remote Mutation Protocol

원격 GitHub 변경 승인 시에도 상태 변경 전 구체적 저장소와 원격 표면에 바인딩하며, Task 증거에 승인 출처·대상 저장소·설정/객체·명령 유형·변경 전후 증거·롤백 경로를 기록합니다. 추적 워크플로 파일은 로컬 정의일 뿐 원격 실행 증거가 아니며, 사용자가 저장소와 원격 표면을 명시하기 전까지 원격 디스패치·활성화·보호 설정 변경을 수행하지 않습니다.

## 단계별 검증 매트릭스 (Commit · Push · PR · Merge)

### Protected Surfaces

| Surface | Required evidence | Recovery |
| --- | --- | --- |
| Compose 및 `infra/**` | 범위 한정 Compose 검증 및 Task 승인 | 설정 복구(암묵적 런타임 조치 금지) |
| `secrets/**` 및 실제 환경 값 | 경로 기반 마스킹 증거 | 매핑 복구(교체는 별도 승인 필요) |
| `.github/workflows/**` | 워크플로 계약 및 보안 리뷰 | 논리 커밋 되돌리기 |
| `scripts/**` | 집중 테스트 및 하네스 검증 | 논리 커밋 되돌리기 |
| `.claude/**`, `.codex/**` | 정본 계약, 작성/네이티브 구분 및 렌더러 정합성 | 작성/네이티브 제어 복구 및 등록 출력만 재생성 |
| `.agents/**` | 정본 계약, 링크 및 Task 증거 | 승인된 정본 소스 복구(생성물 취급 금지) |
| `docs/99.templates/**` | Registry/스키마 검증 및 Task(또는 변경 설명) 증거 | 논리 커밋 되돌리기 |

### Limits

자동 검사기가 지정된 규칙은 질문 게이트웨이(R66, [agentic policy](../../../.agents/governance/agentic.md#request-brief))뿐이며, 그 외 규칙(승인 출처 R1-R12, 시크릿·요청 범위 R13-R21, 공유 계약 R22-R28, 증거·비용 경계 R29-R40, 워크트리 안전장치 R41-R51, 문서 쓰기 권한 R52-R55, 원격 변경·병합 R56-R64, 요청 우선·증거 비승인 R65/R67-R69)은 명시적 승인 또는 리뷰에 의존합니다. 저장소 도구는 사용자 메시지·네이티브 권한 출처의 계정 신원을 자동 인증하지 못합니다.

## 실패 처리 및 예외 기준

현재 신뢰 사용자 또는 네이티브 공급자 승인은 명시된 작업과 범위만 허용하며 경계 판정은 위 Authorization Source and Records 규칙을 따릅니다.

### Approval and Review

정책 변경은 `rules-engineer` 리뷰를 거치며 공유 계약 활성화는 소유자 `@buenhyden`의 명시적 승인이 필요합니다.

### Ownership

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 리뷰합니다([approval boundaries](0001-approval-boundaries.md#authorization-source-and-records)).

#### Review Triggers

변경은 Task 증거와 함께 제자리 반영합니다. 관련 문서:

- [GitHub governance](../03.process/0005-github-governance.md)
- [Validation routing](0004-validation-routing.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)
- [Agentic policy](../../../.agents/governance/agentic.md)
- [Provider registry](../../../.agents/governance/providers/registry.yaml)
