---
title: "Git Workflow Governance"
version: "3.0.7"
type: "governance/workspace-process-policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-PRC-0004"
---

# Git Workflow Governance

## Purpose and Scope

### Objective

모든 기여자와 AI Agent가 준수해야 하는 필수 Git 워크플로를 정의합니다.

### Authority

이 정책은 [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence) 아래에서 로컬 Git 작업, 브랜치 통합, 커밋, 리뷰 및 원격 전달 경계의 정본 소유자입니다.

### Applies To

로컬 Git 작성, 브랜치·워크트리 통합, 커밋 규칙, 리뷰 절차 및 원격 전달 경계에 적용합니다.

## 규범 규칙 표 (Rule ID · 조건 · 요구사항 · 강제 수단 · 증거)

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| GIT-WORKFLOW-R1 | Every commit | Required: use Conventional Commits in the form `<type>[(<scope>)][!]: <Description>` | `.cz.toml` grammar read by the `commit-msg` hook and the PR commit-range check | none |
| GIT-WORKFLOW-R2 | Every commit | Required: use explicit scopes where possible | none | none |
| GIT-WORKFLOW-R3 | Every commit | Required: the type is a key in `.cz.toml`'s `change_type_map` | `.cz.toml` grammar read by the `commit-msg` hook and the PR commit-range check | none |
| GIT-WORKFLOW-R4 | Every commit | Required: the description starts with a capital letter and does not end with a period | `.cz.toml` grammar read by the `commit-msg` hook and the PR commit-range check | none |
| GIT-WORKFLOW-R5 | A commit body is present | Required: the body is one block with no blank line inside it | `.cz.toml` grammar read by the `commit-msg` hook and the PR commit-range check | none |
| GIT-WORKFLOW-R6 | A commit body is present | Forbidden: a body line starting with a word followed by a colon and a space | none | none |
| GIT-WORKFLOW-R7 | A body line reads like a trailer | Required: rewrap the sentence | none | none |
| GIT-WORKFLOW-R8 | A body line reads like a trailer | Forbidden: reaching for `--no-verify` | none | none |
| GIT-WORKFLOW-R9 | Trailers are present | Required: trailers come last, after a single blank line | `.cz.toml` grammar read by the `commit-msg` hook and the PR commit-range check | none |
| GIT-WORKFLOW-R10 | Every commit | Required: the header stays within the `.cz.toml` header length | `.cz.toml` grammar read by the `commit-msg` hook and the PR commit-range check | none |
| GIT-WORKFLOW-R11 | Always | Required: treat `.cz.toml` as the sole executable authority for allowed types, message grammar and header length | none | none |
| GIT-WORKFLOW-R12 | commit-msg delivery is unconfirmed or diagnosis is needed | Required: validate the draft with `cz check --message-length-limit 75 --message ...` before starting the commit | none | none |
| GIT-WORKFLOW-R13 | Judging commit-message enforcement | Required: observe whether a `commit-msg` hook is actually installed | none | none |
| GIT-WORKFLOW-R14 | Judging commit-message enforcement | Forbidden: treating the configuration alone as enforcement evidence | none | none |
| GIT-WORKFLOW-R15 | An ordinary commit | Required: prepare the message file, stage the reviewed changes and run `git commit -F /tmp/commit-message.txt` | none | none |
| GIT-WORKFLOW-R16 | An ordinary commit | Forbidden: repeating beforehand the style checks the observed pre-commit and commit-msg hooks run on the same input | none | none |
| GIT-WORKFLOW-R17 | Delivery of the installed checks is unconfirmed or a diagnosis is needed | Allowed: run `scripts/validation/run-ci-precommit.sh --mode local-staged` on an isolated copy of the index with the registered pins | none | none |
| GIT-WORKFLOW-R18 | The local-staged check fails | Required: fix, review the diff, restage and commit normally | none | none |
| GIT-WORKFLOW-R19 | The index changes | Forbidden: reusing an earlier PASS | none | none |
| GIT-WORKFLOW-R20 | Always | Forbidden: the local-staged controller replacing a user-global hook | none | none |
| GIT-WORKFLOW-R21 | Always | Forbidden: claiming automatic enforcement from configuration alone | none | none |
| GIT-WORKFLOW-R22 | Always | Required: keep `main` as the protected baseline | none | none |
| GIT-WORKFLOW-R23 | A short-lived human branch | Required: name it `<type>/<short-description>` with `type` a `.cz.toml` change type | none | none |
| GIT-WORKFLOW-R24 | An existing intake Issue ID applies | Allowed: the Issue ID precedes the branch description | none | none |
| GIT-WORKFLOW-R25 | Naming a branch | Forbidden: creating a duplicate Issue or copying the Spec/Task merely to satisfy a branch name | none | none |
| GIT-WORKFLOW-R26 | An emergency hotfix | Required: name the branch `hotfix/<short-description>` | none | none |
| GIT-WORKFLOW-R27 | An emergency hotfix | Required: preserve the same PR, validation and explicit runtime authorization boundaries | none | none |
| GIT-WORKFLOW-R28 | Tool-generated PR branches | Allowed: `renovate/**` and `codex/**` branches, for tool-generated PR branches only | none | none |
| GIT-WORKFLOW-R29 | Always | Required: Renovate is the sole dependency updater | none | none |
| GIT-WORKFLOW-R30 | An automation branch | Required: merge through the PR protocol and required checks | none | none |
| GIT-WORKFLOW-R31 | A branch's linked worktree | Required: create it under the ignored `.worktrees/<branch>` directory | none | none |
| GIT-WORKFLOW-R32 | The work ends | Required: remove the worktree and its merged branch | none | none |
| GIT-WORKFLOW-R33 | A detached checkout a script creates and removes inside its own scratch directory | Allowed: treat it as outside the branch worktree rules | none | none |
| GIT-WORKFLOW-R34 | Starting a new branch or worktree | Required: start from the latest committed state the work builds on, normally `main` after the previous PR merged | none | none |
| GIT-WORKFLOW-R35 | Making room for a new branch or worktree | Forbidden: stashing, resetting, discarding or force-committing uncommitted user work | none | none |
| GIT-WORKFLOW-R36 | Uncommitted user work is in the way | Required: stop and ask | none | none |
| GIT-WORKFLOW-R37 | Opening or updating a PR | Required: self-review the changes first | none | none |
| GIT-WORKFLOW-R46 | Governance work | Required: ensure linked stage docs remain accurate | none | none |
| GIT-WORKFLOW-R47 | Before declaring a PR done | Required: apply the [Completion Gate](0005-github-governance.md#7-completion-gate-github-specific) | none | none |
| GIT-WORKFLOW-R48 | Work is incomplete | Required: mark the PR Draft/WIP | none | none |
| GIT-WORKFLOW-R49 | The PR is not ready | Forbidden: requesting final review | none | none |
| GIT-WORKFLOW-R50 | Merge readiness and branch lifecycle | Required: follow [GitHub governance section 3](0005-github-governance.md#3-merge-and-branch-discipline) | none | none |
| GIT-WORKFLOW-R51 | A pull request | Required: carry the work of one Spec Package | none | none |
| GIT-WORKFLOW-R52 | A pull request | Allowed: hold several of that Spec's Tasks as separate logical commits | none | none |
| GIT-WORKFLOW-R53 | A pull request | Forbidden: mixing Specs | none | none |
| GIT-WORKFLOW-R54 | Always | Required: keep commits atomic and reviewable | none | none |
| GIT-WORKFLOW-R55 | A cleanup proposal | Required: document it in the PR | none | none |
| GIT-WORKFLOW-R56 | A cleanup proposal | Required: satisfy the recovery-commit and history-rewrite rules of [GitHub governance section 3](0005-github-governance.md#3-merge-and-branch-discipline) | none | none |
| GIT-WORKFLOW-R57 | Requesting review | Required: request it only after self-review and programmatic checks pass | none | none |
| GIT-WORKFLOW-R58 | Requesting review | Required: summarize scope, risk and how to verify | none | none |
| GIT-WORKFLOW-R59 | Review feedback before re-requesting review | Required: resolve or reply to each finding, re-run affected checks and record what changed | none | none |
| GIT-WORKFLOW-R60 | A user-visible or operational defect correction | Required: use `fix` | none | none |
| GIT-WORKFLOW-R61 | A user-visible or operational defect correction | Required: include regression evidence | none | none |
| GIT-WORKFLOW-R62 | A structure change | Required: use `refactor` only for behavior-preserving changes | none | none |
| GIT-WORKFLOW-R63 | A `refactor` change | Required: list checks that demonstrate unchanged behavior | none | none |
| GIT-WORKFLOW-R64 | Applicable IDs exist | Required: reference issue IDs, ADR IDs or plan/task IDs | none | none |
| GIT-WORKFLOW-R65 | A Git or GitHub automatic merge subject | Allowed: it is exempt from the grammar (`allowed_prefixes`, owner decision of 2026-11-14) | `.cz.toml` `allowed_prefixes` read by the `commit-msg` hook and the PR commit-range check | none |
| GIT-WORKFLOW-R66 | A commit message | Forbidden: fixup and squash escapes | none | none |
| GIT-WORKFLOW-R67 | A main-targeted release-preparation PR | Required: maintain `CHANGELOG.md` in Keep a Changelog form | none | none |
| GIT-WORKFLOW-R68 | A development push | Forbidden: generating or publishing a changelog | none | none |
| GIT-WORKFLOW-R69 | A future release tag | Required: `v` plus strict SemVer (`.cz.toml` `tag_format`) | none | none |
| GIT-WORKFLOW-R70 | Always | Forbidden: pushing a tag independently | none | none |
| GIT-WORKFLOW-R71 | Releasing | Required: the release producer is the one defined in [GitHub governance section 8](0005-github-governance.md#8-cicd-job-taxonomy) | none | none |
| GIT-WORKFLOW-R72 | A non-SemVer historical ref | Required: none remains in managed heads and tags, whose commit and tag history the P17 cutover reset to a new lineage after the preceding obligations completed; such a ref is never a current knowledge or recovery source | none | none |
| GIT-WORKFLOW-R73 | Deleting or rewriting an existing non-SemVer historical ref | Required: the owner's approval for that ref | manual | none |
| GIT-WORKFLOW-R74 | A specific release publication | Required: its exact version, commit, approved target and recovery path | none | none |
| GIT-WORKFLOW-R75 | A specific release publication | Required: select `RUN-0009` through the platform and backup runbook index | none | none |
| GIT-WORKFLOW-R76 | Repository-modifying agent work | Required: create logical Conventional Commits after verification and before declaring the task done | none | none |
| GIT-WORKFLOW-R77 | Repository-modifying agent work | Required: split commits by reviewable concern unless inseparable | none | none |
| GIT-WORKFLOW-R78 | Repository-modifying agent work | Required: stage only files or hunks owned by the current task | none | none |
| GIT-WORKFLOW-R79 | Repository-modifying agent work | Required: leave unrelated untracked files and user changes untouched | none | none |
| GIT-WORKFLOW-R80 | The user asks not to commit, the work is exploratory or incomplete, required checks or approvals are missing, or the commit would include secrets or unrelated changes | Forbidden: committing | none | none |
| GIT-WORKFLOW-R81 | A commit is withheld | Required: report the reason and remaining state | none | none |
| GIT-WORKFLOW-R82 | Local staged diagnosis | Required: support an unborn index, report a valid empty index as NOT_APPLICABLE, and reject changed source index/HEAD or cancelled execution instead of reusing its result | `run-ci-precommit.sh --mode local-staged` | none |
| GIT-WORKFLOW-R83 | Native pre-push ref input | Required: inspect every update including an unterminated final record; reject malformed records and any main target update while retaining the empty-update no-op | `pre-push-guard.sh` | none |
| GIT-WORKFLOW-R84 | Repository-modifying work | Required: run it on a work branch, or in that branch's linked worktree under `.worktrees/<branch>`, never on `main` directly | none | none |
| GIT-WORKFLOW-R85 | Parallel workers in one change | Required: each holds a non-overlapping file lease; the parent does not edit a leased file while the lease is held | manual | none |
| GIT-WORKFLOW-R86 | Reusing a check result | Allowed: only for a source-equivalent input (the same staged tree or candidate); otherwise re-run (R19) | none | none |
| GIT-WORKFLOW-R87 | Starting or resuming work | Required: bring the branch up to date with its base, confirm the planned change still applies to the current state, and optimize only a measured bottleneck | none | none |

### 1. Commit Standards

가능한 경우 명시적 scope를 포함한 Conventional Commits 형식을 사용합니다.

- 형식: `<type>[(<scope>)][!]: <Description>` (대괄호는 선택 항목 표기이며 리터럴 문자가 아닙니다).
- 유형(Types): `.cz.toml`의 `change_type_map` 키가 실행 가능한 공식 유형 어휘입니다.
- 설명(Description)은 영문 대문자로 시작하고 마침표로 끝나지 않아야 합니다. 본문(body)이 있으면 빈 줄 없는 단일 블록으로 작성하며, 문법 파서가 trailer로 오인하지 않도록 `word:` 접두사로 시작하는 본문 줄을 피하고 필요 시 문장을 다시 줄바꿈합니다(`--no-verify` 우회 금지). Trailer는 빈 줄 하나 뒤에 마지막으로 배치합니다. 허용 유형·메시지 문법·헤더 길이의 유일한 실행 정본은 `.cz.toml`입니다.
- `commit-msg` 훅 전달이 미확인되었거나 진단이 필요하면 커밋 전 `cz check --message-length-limit 75 --message "feat(auth): Add login guard"`로 초안을 검증합니다. 실제 `commit-msg` 훅 설치 여부를 관찰해야 하며 설정 파일 존재만으로 강제 증거로 삼지 않습니다. 원격 후보 검증도 기여자 커밋 범위를 다시 확인합니다.

일반 커밋 직전에 리뷰된 변경을 스테이징하고 다음을 실행합니다.

```bash
git commit -F /tmp/commit-message.txt
```

위 명령 전에 커밋 메시지 파일을 준비합니다. 일반 커밋 시 실제 관찰된 읽기 전용 pre-commit·commit-msg 훅이 최종 인덱스와 메시지를 검사하므로 동일 입력에 대한 스타일 검사를 사전에 중복 실행하지 않습니다. 설치된 훅의 전달이 미확인되었거나 진단이 필요한 경우 `scripts/validation/run-ci-precommit.sh --mode local-staged`로 등록된 핀을 사용해 인덱스 격리 사본을 점검합니다. 실패 시 수정·diff 검토·재스테이징 후 정상 커밋하며, 인덱스가 바뀌면 이전 PASS를 재사용하지 않습니다. 이 진단 도구는 사용자 전역 훅을 대체하지 않으며 설정만으로 자동 강제를 주장하지 않습니다.

진단 모드는 브랜치 최초 커밋 전의 스테이징 트리(unborn index)도 수용하며 빈 스테이징 범위는 `NOT_APPLICABLE`로 보고합니다. 격리 후보 검사 후 원본 인덱스 트리와 HEAD를 재확인해 드리프트가 있으면 새 실행을 요구하며, 취소 시 시그널 종료와 함께 임시 워크트리를 정리합니다.

### 2. Branching Strategy

- 보호 기준선: `main`
- 단기 사람 작업 브랜치는 `<type>/<short-description>` 형식을 사용하며 `type`은 `.cz.toml` 변경 유형입니다. 기존 인테이크 Issue ID를 설명 앞에 둘 수 있으나, 브랜치명을 맞추려고 중복 Issue를 만들거나 Spec/Task를 복사하지 않습니다.
- 긴급 핫픽스 브랜치는 `hotfix/<short-description>`을 사용하며 동일한 PR·검증·명시적 런타임 승인 경계를 유지합니다.
- 자동화 브랜치 예외: `renovate/**`, `codex/**`는 도구 생성 PR 브랜치에만 허용되며(Renovate가 유일한 의존성 업데이터, [POL-0086](../../05.operations/02.policies/10.platform-and-backup/0086-dependency-version-management.md)), 동일하게 PR 절차와 필수 검사를 거쳐 병합합니다.
- 브랜치별 연결 워크트리는 무시 경로 `.worktrees/<branch>` 아래에 생성하고 작업 종료 시 워크트리와 병합된 브랜치를 삭제합니다. 스크립트가 자체 임시 폴더에서 생성·삭제하는 detached 체크아웃은 브랜치 워크트리 규칙 대상이 아닙니다.
- 저장소를 수정하는 모든 작업은 `main`에 직접 커밋하지 않고 작업 브랜치 또는 `.worktrees/<branch>` 연결 워크트리에서 수행합니다(R84). 병렬 워커는 겹치지 않는 파일 리스(lease)를 보유하며 리스 보유 중 부모는 해당 파일을 편집하지 않습니다(R85). 검사 결과 재사용은 소스 동등 입력에만 허용합니다(R86).
- 새 브랜치나 워크트리는 직전 PR이 병합된 최신 커밋 상태(보통 `main`)에서 시작합니다. 착수·재개 시 기준선과 동기화하고 계획된 변경의 유효성을 확인하며 측정된 병목만 최적화합니다(R87). 공간을 비우려고 커밋되지 않은 사용자 작업을 stash·reset·폐기·강제 커밋하지 말고 중단 후 질문합니다.

### 3. Pull Request Protocol

1. PR을 생성하거나 갱신하기 전에 변경을 셀프 리뷰합니다.
2. 푸시 전·PR·병합 후 실행할 검사와 빈도는 [Validation routing](../04.quality/0004-validation-routing.md)이 소유합니다.
3. 링크 검증과 결과 전용 Task 증거 검사는 [Validation routing](../04.quality/0004-validation-routing.md)이 소유합니다.
4. 거버넌스 작업 시 연결된 Stage 문서의 정확성을 유지합니다.
5. PR 완료 선언 전에 [Completion Gate](0005-github-governance.md#7-completion-gate-github-specific)를 적용합니다.
6. 미완료 작업은 Draft/WIP로 표시하고 준비 전 최종 리뷰를 요청하지 않습니다. 병합 준비도와 브랜치 생명주기는 [GitHub governance section 3](0005-github-governance.md#3-merge-and-branch-discipline)이 소유합니다.
7. 하나의 PR은 하나의 Spec Package 작업만 담습니다. 동일 Spec의 여러 Task를 논리적 커밋으로 분리해 담을 수 있으나 서로 다른 Spec을 혼합하지 않습니다.
8. 커밋은 원자적이고 리뷰 가능하게 유지하며, 정리 제안은 PR에 문서화하고 [GitHub governance section 3](0005-github-governance.md#3-merge-and-branch-discipline)의 복구 커밋·이력 재작성 규칙을 충족합니다.
9. 셀프 리뷰와 자동 검사가 통과한 뒤에만 리뷰를 요청하고 범위·위험·검증 방법을 요약합니다.
10. 리뷰 피드백은 항목별로 해결 또는 회신하고 영향받는 검사를 재실행해 변경 내역을 기록한 뒤 재리뷰를 요청합니다.

### 4. Operational Best Practices

- 사용자 가시 결함이나 운영 장애 수정에는 `fix`를 사용하고 회귀 증거를 포함합니다.
- 동작을 보존하는 구조 변경에만 `refactor`를 사용하고 동작 불변 검증 목록을 기재합니다.
- 해당되는 경우 Issue ID, ADR ID, Plan/Task ID를 참조합니다.
- `.gitmessage`는 `.cz.toml` 문법 작성 보조 파일이며 `commit-msg` 훅과 PR 커밋 범위 검사가 `.cz.toml`을 읽습니다. 2026-11-14 소유자 결정에 따라 Git·GitHub 자동 병합 제목(`allowed_prefixes`)만 예외로 허용하며 fixup/squash 우회는 비활성화 상태를 유지합니다.
- `main` 대상 릴리스 준비 PR만 Keep a Changelog 형식으로 `CHANGELOG.md`를 갱신하며 개발 푸시에서는 체인지로그를 생성·배포하지 않습니다.
- 향후 릴리스 태그는 `v` + 엄격 SemVer(`.cz.toml` `tag_format`)를 사용하며 태그를 단독 푸시하지 않습니다. 릴리스 생성 주체는 [GitHub governance section 8](0005-github-governance.md#8-cicd-job-taxonomy)에 정의되며, P17 컷오버 이전 비-SemVer 참조는 종료되었고([Document Retention and Retirement](0003-documentation-protocol.md#document-retention-and-retirement)) 삭제·재작성에는 소유자 승인이 필요합니다.
- 개별 릴리스 배포에는 정확한 버전·커밋·승인 대상·복구 경로가 필요하며 [platform and backup runbook index](../../05.operations/03.runbooks/10.platform-and-backup/README.md)를 통해 `RUN-0009`를 선택합니다.

### 5. Agent Completion Commit Discipline

- 저장소를 수정하는 에이전트 작업의 완료 기본값은 검증 통과 후 완료 선언 전에 논리적 Conventional Commits를 생성하는 것입니다.
- 불가분한 경우가 아니면 문서 증거, 런타임 훅 동작, 검증기, 생성 그래프 출력 등 리뷰 가능한 관심사별로 커밋을 분리합니다.
- 현재 Task가 소유한 파일 또는 hunk만 스테이징하며 무관한 미추적 파일과 사용자 변경은 그대로 둡니다.
- 사용자가 커밋 중단을 요청했거나, 작업이 탐색적·미완료 상태이거나, 필수 검사·승인이 누락되었거나, 시크릿·무관 변경이 포함될 경우 커밋하지 않고 사유와 잔여 상태를 보고합니다.

### Enforcement

#### 6. Enforcement

검사를 우회하거나 시크릿 안전을 위반한 변경은 병합할 수 없습니다. 브랜치 보호, 필수 검사, CODEOWNERS, Actions 보안 등 GitHub 특화 강제 규칙은 [GitHub governance](0005-github-governance.md)가 소유합니다.

#### 7. Git action stages

커밋·푸시·PR·병합 단계별로 실행·관찰·재사용되는 검사는 [Validation routing](../04.quality/0004-validation-routing.md#git-action-stages)이 소유합니다. 커밋의 `local-staged` 검사는 1절의 스테이징 스냅샷(`git write-tree` 인덱스 트리 격리 사본) 의미를 유지합니다.

#### Limits

커밋 문법 행, 병합 제목 예외, `local-staged` 진단(R82), pre-push 가드(R83)만 검사기가 지정되어 있으며 역사적 참조 삭제는 소유자 승인에 의존하고 나머지 규칙은 별도 자동 검사기가 없습니다.

- 문법 외 커밋 규칙(R2, R6-R8, R11-R14)은 자동 검사기가 없으며 `cz check`는 강제가 아닌 선택 진단 경로입니다.
- 일반 커밋·`local-staged` 진단(R15-R21), 브랜치·워크트리(R22-R36), PR 절차(R37, R46-R59; R38-R45는 [Validation routing](../04.quality/0004-validation-routing.md)으로 이관), 운영 모범 사례(R60-R64, R66-R72, R74-R75), 에이전트 완료 커밋 규율(R76-R81), 작업 브랜치·리스·재사용·갱신 규칙(R84-R87)은 자동 검사기가 없습니다.
- 역사적 참조 삭제·재작성(R73)은 소유자 승인에, 병렬 리스(R85)는 변경 수동 기록에 의존합니다.
- 클라이언트 훅(`commit-msg` 포함)은 `--no-verify`로 우회 가능하므로 원격 검사가 병행됩니다.
- Enforcement/Mechanisms의 서술은 규범 규칙 표 외부에 위치합니다.

## 상태 전이 및 승인 절차

### Owner

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 리뷰합니다([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

### Review Triggers

변경은 Task 증거와 함께 제자리 반영합니다. 관련 문서:

- [Quality standards](../04.quality/0002-quality-standards.md)
- [Validation routing](../04.quality/0004-validation-routing.md)
- [Operations runbook index](../../05.operations/03.runbooks/README.md)
- [GitHub governance](0005-github-governance.md)
- [Bootstrap policy](../../../.agents/governance/bootstrap.md)

## 예외 처리 및 만료 규칙

이 정책 자체는 예외를 부여하지 않으며, 별도 승인 작업은 [Approval boundaries](../04.quality/0001-approval-boundaries.md)를 따릅니다.
