---
title: "GitHub Control Surface"
version: "2.0.4"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2026-02-14"
---

# GitHub Control Surface

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

독자는 아래 역할 본문에서 이 문서가 제공하는 정보와 판단을 확인합니다.

### 책임과 적용 범위

적용 대상과 유지 책임은 frontmatter와 역할 본문의 범위 선언이 소유합니다.

## 내용 계약

### 입력과 전제

실제 입력과 전제는 아래 역할 본문의 해당 항목을 따릅니다.

### 본문과 규칙

#### Purpose

##### Audience

- 워크플로, 룰셋, 소유권 규칙을 변경하는 유지관리자.
- GitHub 쪽 동작을 편집하기 전에 그 근거를 찾아야 하는 에이전트.
- CI 변경 사항이 선언된 계약과 일치하는지 확인하는 리뷰어.

##### Outcome

###### Project Role
<!-- core-payload-level:4 -->

`.github`에는 GitHub이 직접 읽는 추적 대상 정의가 모여 있다. 워크플로, 워크플로가 실행하는
타입 지정 게이트 레지스트리, 코드 소유권, 기여 템플릿, 브랜치 보호 제안이 여기에
속한다. 이 문서는 이 폴더의 진입점으로, 각 정의와 그 정본 거버넌스 소유자, 이를
검증하는 로컬 명령을 안내한다.

이 파일은 일부러 `README.md`가 아니라 `repository-surface.md`로 이름 붙였다.
GitHub은 저장소에 표시할 README를 루트, `.github/`, `docs/` 순서로 찾기 때문에
`.github/README.md`가 있으면 루트 [README](../README.md)와 저장소 랜딩 페이지
자리를 두고 경쟁하게 된다.

###### Boundaries
<!-- core-payload-level:4 -->

이 서피스는 추적 대상 GitHub 정의와 그 근거로 가는 경로를 소유한다. 정책 자체는
소유하지 않는다.

- 소유: 아래 인벤토리, 그리고 각 정의를 정본 소유자와 검증 명령으로 매핑하는 것.
- 비소유: GitHub 거버넌스 정책은
  [github-governance.md](../docs/00.workspace/03.process/0005-github-governance.md)에 있다.
  게이트 구성은 [workflow-contract.yml](./workflow-contract.yml)에 있다.
  서버 측 브랜치 보호는 GitHub 프로젝트 설정에 있으며, 여기서는 제안만 한다.

#### Getting Started

##### Prerequisites

검사 명령은 저장소 루트에서 `python3`로 실행한다.

##### First Use

변경한 입력의 검사 선택을 먼저 확인한다. 후보 aggregate QA는 원격 PR에서 한 번 실행한다.

```bash
python3 scripts/validation/run-ci-gate.py --profile changed --explain
```

- [타입 지정 게이트 CLI](../scripts/validation/run-ci-gate.py)는 프로필이
  선택한 공개 스위트를 실행한다.
- [전용 워크플로 검사기](../scripts/validation/check-github-workflow-contract.py)는
  `workflow-contract.yml`을 추적 대상 워크플로 정의 전체와 대조해 검증한다.
  typed owner가 선언한 이벤트·권한·단계 조건도 검사한다. 공개 gate에 선택되면 별도로 중복 실행하지 않는다.
- [타입 지정 로컬 QA 게이트](../scripts/validation/run-ci-gate.py)에
  `--explain`을 붙이면 선택된 스위트-검증기 매핑을 보여 준다.

###### Usage
<!-- core-payload-level:4 -->

1. 정본 소유자부터 바꾼다. 동작 자체가 바뀔 때는
   [github-governance.md](../docs/00.workspace/03.process/0005-github-governance.md)를
   편집한다 → 정책이 새 규칙을 명시한다.
2. 작업이나 게이트 노드를 추가, 제거, 재배선할 때는
   [workflow-contract.yml](./workflow-contract.yml)에 변경 사항을 선언한다 →
   계약이 새 형태를 명시한다.
3. 선언에 맞춰 워크플로 정의를 편집한다 → 워크플로와 계약이 필드 단위로 일치한다.
4. 변경된 동작의 집중 회귀와 정적 검사를 실행하고, 원격 PR 후보의 선택된 결과를 Task에 기록한다.
5. 새 정의를 아래 인벤토리에 추가한다 → 이 문서에서 이 폴더의 추적 대상 파일
   전체로 갈 수 있다.

브랜치 보호 변경은
[rulesets/main-protection.md](./rulesets/main-protection.md)에서 제안하고
유지관리자가 GitHub 프로젝트 설정에서 적용한다. 이 저장소 자체는 이를 적용할 수
없다.

#### Repository Map

##### Current Paths

###### Directories
<!-- core-payload-level:4 -->

| Path | Purpose |
| :--- | :--- |
| `workflows/` | GitHub Actions가 실행하는 워크플로 정의 |
| `workflow-contract.yml` | 작업, 게이트 노드, 공개 스위트의 타입 지정 레지스트리 |
| `rulesets/` | 프로젝트 설정에서 수동으로 적용하는 브랜치 보호 제안 |
| `ISSUE_TEMPLATE/` | 이슈 양식 |
| `PULL_REQUEST_TEMPLATE.md` | 풀 리퀘스트 본문 템플릿 |
| `CODEOWNERS` | 경로별 리뷰 라우팅 |
| `labeler.yml` | 풀 리퀘스트 라벨 라우팅 |
| `SECURITY.md` | 취약점 보고 경로 |

###### Canonical Entry Points
<!-- core-payload-level:4 -->

- [CI 품질 워크플로](./workflows/ci-quality.yml): PR 변경 영향 검사(`candidate-routing` 단일 플랜 공유, `uv`/`npm`·`pre-commit`·`playwright` 세분화 캐시, PR 전용 동시성 취소)와 중단 없는 별도 `main` 보안 관측(`main-security`)
- [타입 지정 워크플로 및 게이트 레지스트리](./workflow-contract.yml): 단일 공개 entrypoint의 변경 영향 검사와 명시적인 전체 감사 구성. 일반 문서 변경은 본문 검증을 유지하고 문서 검사기 회귀 테스트만 생략하며, `leaf.local-hook-rule-tests`·`leaf.conftest-policy-tests`는 호스티드 검증으로 승격되고 `leaf.local-diff-hygiene` 등 로컬 전용 리프만 호스티드 실행에서 제외한다. 검사기·게이트·레지스트리 변경과 미등록 경로는 필요한 회귀 테스트를 포함한다.
- [기여자 환영 워크플로](./workflows/greetings.yml): 최초 기여자(`FIRST_TIME_CONTRIBUTOR`) PR/이슈에만 실행
- [풀 리퀘스트 라벨러 워크플로](./workflows/pr-labeler.yml): PR 단위 동시성 취소(`cancel-in-progress: true`) 적용, 경로·위험 트리아지 라벨 및 `size/xs`..`size/xl` PR 크기 라벨 자동 부착
- [기여 진입 가이드](../CONTRIBUTING.md): 정책 복제 없이 GitHub PR/Issue UI와 기여자를 정본 워크스페이스 정책으로 라우팅
- [스테일 스레드 워크플로](./workflows/stale.yml)
- [단일 SemVer 릴리스 생산자](./workflows/publish-release.yml)
- [코드 소유권](./CODEOWNERS): 전 핵심 표면 소유권·리뷰 라우팅 기록(1인 소유자 체제에서는 병합 게이트가 아닌 라우팅 기록이며 복수 기여자 전환 시 강제 승격)
- [풀 리퀘스트 템플릿](./PULL_REQUEST_TEMPLATE.md): Merge Commit 기준 커밋 범위 검증 안내, 위험 등급(`Low`/`Medium`/`High`)별 리뷰 초점 및 자동 검증 위임 경계 명시
- [라벨 라우팅](./labeler.yml): 인프라 전 계층(`area/infra/experience` 포함), `area/tests`, `area/labs`, 문서·스크립트·거버넌스·GitHub 영역 라벨링 및 리뷰 트리아지 라벨(`review/protected-surface`, `review/ci-qa-definition`)

##### Owners

유지 책임은 Help에 적힌 대로 frontmatter `owner`인 `@buenhyden`에게 있다.

#### Support

##### Help

오류 보고는 [bug_report.yml](ISSUE_TEMPLATE/bug_report.yml), 기능 요청은 [feature_request.yml](ISSUE_TEMPLATE/feature_request.yml) 이슈 양식으로, 취약점 보고는 [SECURITY.md](SECURITY.md)의 경로로 한다. 이 문서의 유지 책임은 frontmatter의 `owner`인 `@buenhyden`에게 있다.

##### Related Documentation

- [정본 GitHub 거버넌스](../docs/00.workspace/03.process/0005-github-governance.md)
- [로컬 main-protection 제안](./rulesets/main-protection.md)
- [에이전트 거버넌스 개요](../.agents/README.md)
- [현재 정본 에이전트 거버넌스 작업 체크리스트](../docs/00.workspace/04.quality/0003-task-checklists.md)
- Canonical home의 과거 결정: WS-ADR-0001 (현재 권한은 위 에이전트 거버넌스가 소유)
- [저장소 README](../README.md)
- [문서 인덱스](../docs/README.md)

## 적용과 확인

### 적용 방법

아래 역할 본문의 절차나 탐색 순서에 따라 사용합니다.

### 확인 기준

해당 문서에 선언된 확인 기준과 한계만 적용하며 실행·검증·인수를 구분합니다.

## 관계와 출처

### 관련 문서

현재 소유자와 의존 문서의 연결은 아래 역할 본문의 링크가 소유합니다.

### 외부 근거

외부 출처와 적용 한계는 아래 역할 본문에 선언된 범위이며 권한을 부여하지 않습니다.
