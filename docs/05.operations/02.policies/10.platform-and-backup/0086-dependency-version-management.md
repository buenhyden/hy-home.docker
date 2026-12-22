---
title: "Dependency Version Management Policy"
version: "1.5.5"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "POL-0086"
parent_ids:
- "REQ-0018"
created: "2026-09-19"
next_review_at: "2027-05-13"
---

# Dependency Version Management Policy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the policy payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose and Scope

##### Objective

인프라 버전 변경은 하나의 HOME/DEV 호스트에서 검토 가능하고 재현 가능해야 한다. 버전
업데이트가 배포나 데이터 마이그레이션을 승인하지는 않는다.

###### Authority
<!-- core-payload-level:4 -->

- [Host Storage Placement Policy](../../02.policies/10.platform-and-backup/0102-host-storage-placement.md)

- [Runtime version projection](../../../../infra/tech-stack.versions.json)
- [Repository Renovate policy](../../../../renovate.json5)

##### Applies To

Compose, Dockerfile 및 인라인 빌드 소스, derived registry, Renovate, 현재
구현/운영 문서의 런타임 버전 참조.

###### Exclusions
<!-- core-payload-level:4 -->

없음: 이 정책 본문에는 명시된 제외 대상이 없다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0086-R1 | Compose 이미지와 일반 Dockerfile 변경 시 | 필수: Renovate의 활성화된 Docker manager가 갱신하고 소스 pin 변경을 검토한다 | 수동 | none |
| POL-0086-R2 | OpenTofu 인라인 Dockerfile 변경 시 | 필수: Renovate custom manager가 좁게 선언된 소스 패턴으로만 갱신한다 | none | none |
| POL-0086-R3 | GitHub Actions `uses` 참조 변경 시 | 필수: Renovate patch/minor 그룹으로 갱신하고 SHA를 올리는 PR은 같은 PR에서 `.github/workflow-contract.yml`의 승인된 action 기록도 갱신한다 | none | none |
| POL-0086-R4 | CI toolchain `uses-with` 입력 변경 시 | 필수: 수동으로 하나의 PR에서 uv lock과 함께 변경하고 workflow-contract 테스트와 gate 증거로 검토한다 | workflow-contract 테스트 | gate 증거 |
| POL-0086-R5 | Storybook LAB npm 변경 시 | 필수: Renovate 밖의 수동 갱신으로 처리하고 TypeScript 7 미만을 유지한다(`labs/**`는 Renovate 제외, 2026-12-10 LAB 이전) | none | none |
| POL-0086-R6 | Storybook LAB npm major 업데이트 | 필수: R59와 같은 소유자 승인을 받는다 | none | none |
| POL-0086-R7 | Storybook LAB npm 업데이트 | 금지: 자동 병합이나 자동 적용 | none | none |
| POL-0086-R8 | OpsflowSmtp npm 변경 시 | 필수: Renovate `npm`이 n8n 노드 `package.json` 하나만 갱신하고 `n8n-workflow`는 갱신에서 제외한 채 n8n과 함께 수동 변경한다 | none | none |
| POL-0086-R9 | OpenTofu provider/module 의존성 변경 시 | 필수: operator가 검토하는 workspace owner가 관리한다 | 수동 | none |
| POL-0086-R10 | tooling 패키지에 provider/module manifest가 처음 생길 때 | 필수: 범위가 제한된 manager를 활성화한다 | none | none |
| POL-0086-R11 | 이미지 내부 `infra/**/requirements.txt` 변경 시 | 필수: Renovate `pip_requirements`가 설정된 좁은 경로만 갱신한다 | none | none |
| POL-0086-R12 | `pip_requirements` major 업데이트 | 필수: Dashboard 승인을 받는다 | none | none |
| POL-0086-R13 | `pip_requirements` 업데이트 | 금지: automerge | none | none |
| POL-0086-R14 | pre-commit hook revision 변경 시 | 필수: maintainer 검토로 갱신한다 | 수동 | none |
| POL-0086-R15 | Derived Compose 이미지 registry 변경 시 | 필수: synchronization script가 추적되는 모든 인프라 Compose 저장소를 정확히 한 번씩, 명시적인 local/custom 분류와 파일별 정확한 소스 그룹으로 갱신한다 | synchronization `--check` | none |
| POL-0086-R16 | 설명형 문서 변경 시 | 필수: human/agent 검토와 기존 metadata validator로 검토하고 정당화된 정확 리터럴 예외만 둔다 | 수동 | none |
| POL-0086-R17 | datasource가 릴리스 timestamp를 제공하는 정기 patch/minor 업데이트 | 필수: 설정된 7일 soak window를 따른다 | none | none |
| POL-0086-R18 | timestamp 없는 registry의 업데이트 | 필수: Monday 일정과 필수 수동 검토를 유지한다 | none | none |
| POL-0086-R19 | timestamp 없는 registry의 업데이트 | 금지: 7일 age 주장 | none | none |
| POL-0086-R20 | 보안 경고 | 필수: 일반 대기를 우회하되 명시적 검토를 받는다 | none | none |
| POL-0086-R21 | 보안 경고가 긴급할 때 | 금지: 마이그레이션이나 롤백 증거 생략 | none | none |
| POL-0086-R22 | 항상 | 금지: infra automerge 활성화 | none | none |
| POL-0086-R23 | 항상 | 금지: self-host `allowedCommands` 확대 | none | none |
| POL-0086-R24 | 항상 | 필수: 설정 구문이 저장소/전역 모드를 분리한 공식 strict validator를 통과한다 | 공식 strict validator(저장소/전역 모드) | none |
| POL-0086-R25 | 항상 | 필수: Renovate를 유일한 의존성 버전 updater로 유지한다 | 수동 | none |
| POL-0086-R26 | 항상 | 금지: Dependabot version updates와 `.github/dependabot.yml` 유지 | none | none |
| POL-0086-R27 | 항상 | 필수: Renovate `npm` manager를 OpsflowSmtp 대상의 `managerFilePatterns`로만 제한하고 `labs/**`(Storybook LAB 포함)는 `ignorePaths`로 계속 제외한다 | `tests.validation.test_tech_stack_version_contract` | none |
| POL-0086-R28 | 항상 | 금지: 새 updater나 manager 범위가 같은 파일을 겹쳐 소유하게 만들기 | 수동 | none |
| POL-0086-R29 | 항상 | 금지: GitHub Actions에 updater 역할 부여 | none | none |
| POL-0086-R30 | 항상 | 필수: GitHub 취약점 경고(Dependabot alerts)를 Renovate의 `vulnerabilityAlerts` 입력으로 켜 둔다 | none | none |
| POL-0086-R31 | Renovate의 첫 정상 실행을 확인한 뒤 | 필수: owner가 저장소의 Dependabot 보안 업데이트(automatic security fixes)를 별도 단계로 끈다 | none | none |
| POL-0086-R32 | 항상 | 금지: 다른 문서에서 Renovate 업데이트 규칙을 복제(링크만 한다) | none | none |
| POL-0086-R33 | 컨테이너 manager(`docker-compose`, `dockerfile`, `custom.regex`) | 필수: `pinDigests`로 모든 이미지를 `tag@sha256:<digest>`로 고정한다 | SEC01 ledger(tag-only 대상 거부) | none |
| POL-0086-R34 | digest 추가(`pinDigest`)와 갱신(`digest`) | 필수: 각각 한 PR로 묶는다 | none | none |
| POL-0086-R35 | 항상 | 금지: digest를 임의로 만들거나 다른 registry의 것으로 대체 | none | none |
| POL-0086-R36 | 상태 비저장 tier(01, 02, 03, 07, 08, 09, 11, 13)의 non-major 이미지 업데이트 | 필수: 한 PR로 묶는다 | none | none |
| POL-0086-R37 | 데이터(04)·메시징(05) tier 이미지, `apache/airflow`, `quay.io/keycloak/keycloak`, `n8nio/**` 업데이트 | 필수: 이미지당 PR 하나를 유지한다. 단 `n8nio/n8n-sandbox-service-*` 세 이미지는 한 PR로 묶는다 | none | none |
| POL-0086-R38 | 관측성 tier 업데이트 | 필수: patch/minor 그룹으로 처리한다 | none | none |
| POL-0086-R39 | 항상 | 금지: `nvidia/cuda` 13 이상 갱신(12.x 유지) | none | `renovate.json5` 설명 |
| POL-0086-R40 | 항상 | 금지: `surrealdb/surrealdb` 3.x 이상 갱신(v2.x 유지) | none | `renovate.json5` 설명 |
| POL-0086-R41 | Storybook LAB(`labs/storybook/nextjs`) | 금지: TypeScript 7 이상 갱신(typescript-eslint가 거부) | none | none |
| POL-0086-R42 | 항상 | 금지: Renovate가 n8n core/runners 이미지와 `n8n-workflow`를 갱신 | none | none |
| POL-0086-R43 | n8n core/runners 이미지와 `n8n-workflow` 변경 시 | 필수: 하나의 수동 호환성 묶음으로 바꾼다 | none | none |
| POL-0086-R44 | 항상 | 필수: `minimumReleaseAge` 7일(major는 14일 packageRule), `prConcurrentLimit` 5, `prHourlyLimit` 2를 유지하고, 대기 일수는 `infra/09-platform-ops/renovate/release-age-policy.json`과 같아야 한다 | `tests.lib.supply_chain.test_release_age_gate`(Renovate parity) | none |
| POL-0086-R45 | major 업데이트 | 필수: Dashboard 승인 후에만 제안한다 | none | none |
| POL-0086-R46 | 항상 | 금지: 인프라 이미지·npm·pip automerge | none | none |
| POL-0086-R47 | Dashboard에서 속도 제한으로 대기 중인 항목 | 필수: 필요한 것만 하나씩 체크한다 | none | none |
| POL-0086-R48 | 항상 | 금지: Dashboard에서 "create all" 사용 | none | none |
| POL-0086-R49 | 항상 | 필수: 일정 창을 월요일 00–05시(KST)로 유지한다 | none | none |
| POL-0086-R50 | 항상 | 필수: 커밋 제목의 대소문자를 보존한다(`commitMessageLowerCase: never`) | none | none |
| POL-0086-R51 | PR마다 | 필수: `postUpgradeTasks`로 `sync-tech-stack-versions.sh --write`와 `sync-update-ledger.sh --write`를 실행해 SEC01 ledger를 다시 묶는다 | none | none |
| POL-0086-R52 | ledger 재결합 시 | 필수: 같은 저장소의 전체 `name:tag@sha256` 참조가 바뀐 기존 행만 받아들이고 tag-only 대상, 새 서비스, 제거는 종료 코드 2로 거부한다 | `sync-update-ledger.sh`(종료 코드 2 거부) | none |
| POL-0086-R53 | 항상 | 금지: 받아들인 ledger 행을 서명·scan·호환성 증거로 취급(행은 `BLOCKED`/`UNKNOWN`/`NOT_RUN` 상태) | none | none |
| POL-0086-R54 | 항상 | 금지: ledger와 파생 registry를 손으로 고치는 것을 정상 경로로 사용 | none | none |
| POL-0086-R55 | 거부 사유 해소 후 | 필수: 같은 도구로 다시 쓴다 | none | none |
| POL-0086-R56 | 이미지 변경 머지 후 | 금지: 머지된 이미지 변경을 HOME에 자동 적용 | 수동 | none |
| POL-0086-R57 | 머지된 이미지 변경을 HOME에 적용할 때 | 필수: 적용(recreate)에 별도 승인을 받는다 | 수동 | none |
| POL-0086-R58 | 항상 | 금지: 머지를 적용·검증 증거로 삼기 | 수동 | none |
| POL-0086-R59 | 수동·에이전트 업데이트 라운드 | 필수: R63의 release age와 R45의 major Dashboard 승인을 Renovate 밖의 갱신에도 똑같이 적용한다 | `python3 -m scripts.lib.supply_chain.release_age_gate` | 라운드 Task의 출시일·경과일 기록과 게이트 출력 |
| POL-0086-R60 | 로컬 빌드 이미지 태그가 버전을 담을 때 | 필수: 태그 버전은 Dockerfile에서 같은 이름의 `FROM` 기준 이미지 버전(없으면 소스 빌드의 `ARG <이름>_VERSION`)과 같아야 하며, 지난 버전을 가리키는 태그를 두지 않는다. Renovate post-upgrade의 `sync-tech-stack-versions.sh --write`가 태그를 바꾸고 ledger는 이를 미검증 행으로 받는다 | `sync-tech-stack-versions.sh --check`(`local_image_tags`) | none |
| POL-0086-R61 | 긴급 또는 심각한 보안 수정판이 7일 전에 필요할 때 | 필수: 예외 한 건은 서비스·대상 버전·image digest를 정확히 하나로 정하고, HTTPS 공식 advisory, 승인자와 승인 시각, `not_before`·만료 시각, 1회 소비 상태를 기록한다. 예외는 대기만 줄이며 호환성·backup/restore·적용 승인을 면제하지 않는다 | `python3 -m scripts.lib.supply_chain.release_age_gate` | 라운드 Task의 예외 기록과 게이트 출력 |
| POL-0086-R62 | 예외를 쓸 때 | 금지: 대상·digest가 다르거나, 승인이 없거나, 이미 소비됐거나, 만료됐거나, 기간이 잘못된 예외로 7일 대기를 통과시키는 것 | `python3 -m scripts.lib.supply_chain.release_age_gate`(거부 종료 코드 2) | 게이트 출력 |
| POL-0086-R63 | 버전 채택 | 필수: upstream 실제 release timestamp부터 patch·minor·digest 7일, major 14일 이상, R61 예외에 묶인 검증된 보안 수정 0일, trusted 항목 1~3일(기본 2일)을 기다린다. 값은 `infra/09-platform-ops/renovate/release-age-policy.json` 한 곳이 소유하고 Renovate와 수동 게이트가 같은 값을 쓴다 | `python3 -m scripts.lib.supply_chain.release_age_gate`와 Renovate parity 테스트 | 게이트 출력 |
| POL-0086-R64 | release 시각 | 금지: PR 생성·최초 발견·rebase·merge 시각이나 미래·누락·시간대 없는 timestamp로 age를 주장하는 것. 게이트는 `timestamp_status: unverified`로 거부한다 | `python3 -m scripts.lib.supply_chain.release_age_gate`(거부 종료 코드 2) | 게이트 출력 |
| POL-0086-R65 | 같은 tag/version의 OCI digest 또는 Action commit SHA가 바뀔 때 | 필수: `update_type: digest`로 분류하고 새 artifact의 게시 시각을 쓴다. 이전 artifact의 시각을 다시 쓰면 거부한다 | `python3 -m scripts.lib.supply_chain.release_age_gate`(`reused_release_timestamp`) | 게이트 출력 |
| POL-0086-R66 | trusted 예외 | 필수: 정확한 ecosystem·package·source, patch/minor 범위, 1~3일, 소유자, 근거, 만료 시각을 가진 항목만 인정하고(후보의 `source`가 다르거나 없으면 일반 대기) 같은 항목의 Renovate packageRule을 둔다. 만료된 항목은 그 packageRule과 함께 제거하며 parity 테스트가 남은 항목을 거부한다. 보안 label·bot 이름·요청자 문구만으로는 어떤 대기도 줄지 않는다 | `python3 -m scripts.lib.supply_chain.release_age_gate`와 Renovate parity 테스트 | 정책 파일 항목 |
| POL-0086-R67 | 대기 면제(보안 0일, trusted) | 금지: automerge를 켜거나 QA·검토·적용 승인을 면제하는 것 | Renovate parity 테스트(automerge) | none |
| POL-0086-R68 | Compose readiness 예제(`examples/operations/compose-core-readiness/`)의 이미지 digest 변경 시 | 필수: Renovate 밖(`ignorePaths`)에서 수동으로 갱신하고, 한 PR에서 `compose.core-runtime.override.yml`, `scripts/lib/ops/compose-core-readiness.sh`, `tests/lib/ops/_support.py`를 함께 바꾼다. R59의 대기 기준을 똑같이 적용한다 | `tests.validation.test_compose_core_readiness`(Compose 파일과 `_support.py`의 값 일치) | none |

| Surface | Update owner | Authority and review |
| --- | --- | --- |
| Compose 이미지와 일반 Dockerfile | Renovate | 활성화된 Docker manager; 소스 pin 변경 검토됨 |
| OpenTofu 인라인 Dockerfile | Renovate custom manager | 좁게 선언된 소스 패턴, 임의의 regex 범위 없음 |
| GitHub Actions `uses` 참조 | Renovate | patch/minor 그룹; SHA를 올리는 PR은 같은 PR에서 `.github/workflow-contract.yml`의 승인된 action 기록도 갱신(선례 #898) |
| CI toolchain `uses-with` 입력(`python-version`, setup-uv `version`/체크섬, `node-version`) | 수동 | Renovate 비활성; workflow-contract 테스트, gate 증거, uv lock과 함께 고정되므로 하나의 수동 PR로 변경 |
| Storybook LAB npm | 수동(Renovate 제외) | `labs/storybook/nextjs`(workspace 포함); 2026-12-10 LAB 이전 뒤 자동 업데이트 없음, TypeScript 7 미만(typescript-eslint가 TypeScript 7을 거부), major는 소유자 승인 |
| OpsflowSmtp npm | Renovate `npm` | n8n 노드 `package.json` 하나만; `n8n-workflow`는 n8n 이미지가 번들한 버전과 같아야 하므로 갱신 제외하고 n8n과 함께 수동 변경 |
| OpenTofu provider/module 의존성 | operator가 검토하는 workspace owner | tooling 패키지에 현재 추적되는 provider/module manifest가 없음; 그런 manifest가 처음 생길 때 범위가 제한된 manager를 활성화 |
| 이미지 내부 `infra/**/requirements.txt` | Renovate `pip_requirements` | 설정된 좁은 경로만; major Dashboard 승인, automerge 금지 |
| pre-commit hook revision | maintainer 검토 | pre-commit manager가 꺼져 있어 자동 범위 밖; `requirements.txt` pin은 위 `pip_requirements`가 소관 |
| Derived Compose 이미지 registry | synchronization script | 추적되는 모든 인프라 Compose 저장소를 정확히 한 번씩, 명시적인 local/custom 분류와 파일별 정확한 소스 그룹으로 |
| Compose readiness 예제 이미지 digest | 수동(Renovate 제외) | tag 없는 digest pin이라 Renovate가 `latest`를 따라가고, 같은 값이 실행 스크립트와 테스트에도 있어 세 파일을 한 PR로 변경(R68) |
| 설명형 문서 | human/agent 검토와 기존 metadata validator | authority 링크; 정당화된 정확 리터럴 예외만 |

datasource가 릴리스 timestamp를 제공할 때, 정기적인 patch/minor 업데이트는 설정된
7일 soak window를 따른다. `timestamp-optional`이 있어 timestamp가 없는 registry에서도 무한정
기다리지 않는다. Docker Hub는 익명 조회를 10쪽(태그 1,000개)까지만 허용하고 그 뒤는 403으로
거부하며, Renovate는 그때 timestamp가 없는 조회로 바꿔 7일 대기를 건너뛴다(2026-12-22 확인).
그래서 `infra/09-platform-ops/renovate/config/config.js`의 `dockerMaxPages: 10`으로 조회를
허용 범위 안에 둔다. 최근 갱신된 1,000개 밖의 태그는 후보에 나타나지 않는다. ghcr.io, quay.io,
nvcr.io처럼 timestamp가 없는 registry의 업데이트는 여전히 대기 없이 PR이 열린다. 그런 업데이트는 Monday 일정과 필수 수동 검토를 유지하며 7일 age를
주장하지 않는다. Major 업데이트는 별도로 다룬다. 보안 경고는
일반 대기를 우회하고 명시적 검토를 받는다. 긴급하더라도 마이그레이션이나 롤백 증거를
건너뛰지 않는다. 이 fast path는 설정된 manager가 실제로 수신하는 취약점 경고에
적용되며, 컨테이너 이미지 CVE 스캐닝이나 설치된 이미지의 취약점 범위를 확립하지 않는다.
infra automerge를 활성화하거나 self-host allowedCommands를 넓히지 않는다. 설정 구문은
저장소/전역 모드를 분리한 공식 strict validator를 통과해야 한다.

Renovate가 유일한 의존성 버전 updater다(#850). Dependabot version updates는 폐지했고
`.github/dependabot.yml`은 존재하지 않는다. Renovate `npm` manager는 위 OpsflowSmtp 대상의
`managerFilePatterns`로만 제한하며 `labs/**`는 계속 `ignorePaths`로 제외한다. 새
updater나 manager 범위가 같은 파일을 겹쳐 소유하게 만들지 않는다. GitHub Actions는
검증만 하며 updater 역할이 없다. GitHub 취약점 경고(Dependabot alerts)는 Renovate의
`vulnerabilityAlerts` 입력이므로 켜 둔다. 반면 저장소의 Dependabot 보안 업데이트
(automatic security fixes)는 R31에 따라 owner가 껐다(2026-12-02 읽기 확인).
이 문서는 그 원격 설정을 바꾸지 않으며 승인도 주지 않는다.

###### Renovate 운영 규칙
<!-- core-payload-level:4 -->

이 절이 Renovate의 업데이트 규칙을 소유한다. 값은 `renovate.json5`가 소유하며 이 절은
의도와 한계만 적는다. 다른 문서는 이 절을 링크하고 규칙을 복제하지 않는다.

- **digest pin**: 컨테이너 manager(`docker-compose`, `dockerfile`, `custom.regex`)는
  `pinDigests`를 켜서 모든 이미지를 `tag@sha256:<digest>`로 고정한다. SEC01 ledger는 tag만 있는
  대상을 거부하므로 tag-only pin은 CI로 갱신할 수 없다. digest 추가(`pinDigest`)는 한 PR,
  digest 갱신(`digest`)은 한 PR로 묶는다. digest를 임의로 만들거나 다른 registry의 것으로
  대체하지 않는다.
- **그룹**: 상태 비저장 tier(01, 02, 03, 07, 08, 09, 11, 13)의 non-major 이미지 업데이트는
  한 PR이다. 모든 이미지 업데이트가 공유 SEC01 ledger를 다시 쓰므로 PR을 나누면 머지마다 충돌한다.
  데이터(04)·메시징(05) tier 이미지, `apache/airflow`(constraints bundle),
  `quay.io/keycloak/keycloak`(시작 시 DB schema migration), `n8nio/**`는 이미지당 PR 하나를 유지한다
  (`n8nio/n8n-sandbox-service-*` 세 이미지는 한 PR).
  관측성 tier는 patch/minor 그룹이다. Storybook LAB npm은 Renovate 대상이 아니다.
- **보류**: `nvidia/cuda`는 12.x(GTX 1060 Pascal은 CUDA 13 미지원), `surrealdb/surrealdb`는
  v2.x(open-notebook이 v2만 지원하고 3.x는 2.x 데이터를 export 마이그레이션 없이 읽지 못함),
  Storybook LAB의 TypeScript는 7 미만이다(수동 갱신). 해제 조건은 typescript-eslint가 TypeScript 7을 받아들일 때다.
  n8n core/runners 이미지와 `n8n-workflow`는 Renovate가 건드리지 않고 하나의 수동 호환성 묶음으로 바꾼다.
- **속도 제한**: `minimumReleaseAge` 7일, major는 `matchUpdateTypes: ["major"]` packageRule로 14일,
  `prConcurrentLimit` 5, `prHourlyLimit` 2. 대기 일수의 정본은 `release-age-policy.json`(R63)이며
  `tests.lib.supply_chain.test_release_age_gate`가 `renovate.json5`와의 차이를 거부한다.
  보안 경고(`vulnerabilityAlerts`)는 Renovate 기본 동작으로 `minimumReleaseAge`를 건너뛰고, 그 경우
  `minimumReleaseAgeBuffer`(기본 30분)도 적용되지 않으므로 별도 설정을 두지 않는다. 일정·hourly 상한도
  보안 경고에는 적용되지 않는다. npm lock 생성 때의 `--before` 동기화가 보안 PR에도 남는지는 공식 문서가
  밝히지 않으므로 제한으로 남기고, 채택 판정은 수동 게이트의 0일 경로가 소유한다. `timestamp-optional`은
  유지한다: timestamp 없는 업데이트는 PR이 열릴 수 있지만 수동 게이트가 `unverified`로 채택을 거부한다.
  major 업데이트는 Dashboard 승인 후에만 제안하고 인프라 이미지·npm·pip는 automerge하지 않는다.
  Dashboard에서 속도 제한으로 대기 중인 항목은 필요한 것만 하나씩 체크하고 "create all"을 쓰지 않는다.
- **일정과 커밋**: 일정 창은 월요일 00–05시(KST)다. 커밋 제목의 대소문자는 보존한다
  (`commitMessageLowerCase: never`).
- **ledger 재결합**: PR마다 `postUpgradeTasks`가 `sync-tech-stack-versions.sh --write`와
  `sync-update-ledger.sh --write`를 실행해 SEC01 ledger를 다시 묶는다. 받아들인 행은
  검증되지 않은 상태(`BLOCKED`/`UNKNOWN`/`NOT_RUN`)이며 서명·scan·호환성 증거가 아니다. 같은
  저장소의 전체 `name:tag@sha256` 참조가 바뀐 기존 행만 받아들이고 그 외(tag-only 대상, 새
  서비스, 제거)는 종료 코드 2로 거부한다. ledger와 파생 registry를 손으로 고치는 것은
  정상 경로가 아니며, 거부 사유를 해소한 뒤 같은 도구로 다시 쓴다.
  절차는 [security-updates README](../../../../infra/09-platform-ops/security-updates/README.md)에 있다.
- **적용 분리**: 머지된 이미지 변경은 HOME에 적용되지 않는다. 적용(recreate)은 별도 승인이
  필요하고 CI는 local 빌드 이미지를 빌드하지 않는다. 머지가 적용·검증의 증거가 아니다.

PR 처리 규칙(rebase 방법, 한 번에 하나씩 머지, 수동 close 금지)은 영문 거버넌스인
`github-governance.md` 3절이 소유하고, 실행 순서는 [Runbook](../../03.runbooks/10.platform-and-backup/0086-dependency-version-management.md)이 소유한다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

수동·에이전트 라운드의 출시 경과(R59, R63~R66)와 보안 예외(R61, R62)는 `python3 -m scripts.lib.supply_chain.release_age_gate`가 검사한다. 후보는 `ecosystem`, `package`, `service`, `target`, `digest`(sha256 또는 40자리 commit SHA), `update_type`(`patch`/`minor`/`major`/`digest`), `published_at`, `source`(upstream 저장소 URL), 바뀌는 기존 artifact `previous`(`target`, `digest`, `published_at`)를 가진다. 기존 artifact가 없는 첫 채택만 `previous` 없이 `"first_adoption": true`를 쓴다. `previous`가 없거나 형식이 틀리면 거부하고(`missing_previous`, `invalid_previous`), 그 게시 시각을 확인할 수 없으면 `no_previous_release_timestamp`(`unverified`)로 거부한다. 분류된 대기 일수가 `published_at`부터 지나면 PASS, 아니면 WAIT(종료 코드 1)이고, `update_type`이 없거나 timestamp가 없거나 미래이면 거부한다(R19, R64). 보안 수정의 backport처럼 update type으로 분류할 수 없는 보안 대상은 R61 예외가 정확한 대상·digest로 묶는다. 예외는 정확한 대상·digest·승인·기간·미소비일 때만 PASS이며 출력의 `still_required`가 남은 호환성·backup/restore·적용 승인을 이름으로 남긴다. 이 게이트는 advisory 사실·취약점 적용성·배포를 증명하지 않는다.

변경 가능한 이미지 예외는 owner, reason, risk, review cadence, exit condition과 함께
`infra/image-tag-policy.exceptions.json`에 둔다. 서술식 예외로는 source-image
검증을 면제할 수 없다. 예외를 제거하기 전에 이미지 호환성을 검토한다. 태그 변경이
GPU나 데이터 형식 호환성의 증거가 되지는 않는다.

###### Approval and Review
<!-- core-payload-level:4 -->

매월, 그리고 manager 범위, 소스 parser, 이미지 예외, major 업데이트가 변경될 때
검토한다.

#### Enforcement

##### Mechanisms

기존 synchronization `--check`가 registry drift gate다. 추가, 제거, 중복 저장소와
소스/분류 drift를 거부한다. write 모드는 derived 항목을 원자적으로 재조정한다. Compose,
수정된 빌드 소스, 문서 계약, 공식 Renovate 설정은 독립적으로 검증한다. registry 출력을
런타임 health나 backup/restore의 증거로 받아들이지 않는다.

변경 가능한 이미지 예외는 `tests/validation/test_compose_baseline_gates.py`의
`ImageTagPolicyTests`가 검사한다. ROOT Compose image와 ROOT Dockerfile의 `FROM` 가운데 digest,
점이 있는 버전, 세 자리 이상 release 번호, commit ID 태그가 없는 참조는 예외 항목이 있어야 한다.
`v2`처럼 major만 있는 태그는 채널로 본다. 어디에도 쓰이지 않는 항목이나 owner·reason·risk·review
cadence·exit condition이 빠진 항목은 실패한다. local build 서비스의 Compose `image` 이름은 제외하고
그 Dockerfile의 `FROM`을 본다.

##### Limits

다음 규칙은 정책이 규칙과 직접 연결된 기계적 강제를 보이지 않거나 사람 검토에 의존한다.

- update owner 표: 수동 검토/승인에 의존: `POL-0086-R1`, `POL-0086-R9`, `POL-0086-R14`, `POL-0086-R16` / 지정된 검사 없음: `POL-0086-R2`, `POL-0086-R3`, `POL-0086-R5`, `POL-0086-R6`, `POL-0086-R7`, `POL-0086-R8`, `POL-0086-R10`, `POL-0086-R11`, `POL-0086-R12`, `POL-0086-R13`
- soak·보안 경고: 지정된 검사 없음: `POL-0086-R17`, `POL-0086-R18`, `POL-0086-R19`, `POL-0086-R20`, `POL-0086-R21`, `POL-0086-R22`, `POL-0086-R23`
- 단일 updater: 수동 검토/승인에 의존: `POL-0086-R25`, `POL-0086-R28` / 지정된 검사 없음: `POL-0086-R26`, `POL-0086-R27`, `POL-0086-R29`, `POL-0086-R30`, `POL-0086-R31`
- 규칙 소유: 지정된 검사 없음: `POL-0086-R32`
- digest pin: 지정된 검사 없음: `POL-0086-R34`, `POL-0086-R35`
- PR 그룹: 지정된 검사 없음: `POL-0086-R36`, `POL-0086-R37`, `POL-0086-R38`
- 보류: 지정된 검사 없음: `POL-0086-R42`, `POL-0086-R43`
- 속도 제한: 지정된 검사 없음: `POL-0086-R47`, `POL-0086-R48`
- ledger: 지정된 검사 없음: `POL-0086-R51`, `POL-0086-R53`, `POL-0086-R54`, `POL-0086-R55`
- readiness 예제: `ignorePaths` 항목이 남아 있는지와 실행 스크립트의 값이 같은지는 지정된 검사 없음: `POL-0086-R68`
- 적용 분리: 수동 검토/승인에 의존: `POL-0086-R56`, `POL-0086-R57`, `POL-0086-R58`
- synchronization `--check`는 registry·예외 drift만 거부하며 런타임 health나 backup/restore의 증거가 아니다.
- fast path는 컨테이너 이미지 CVE 스캐닝이나 설치된 이미지의 취약점 범위를 확립하지 않는다.
- POL-0086-R39, POL-0086-R40, POL-0086-R41, POL-0086-R45, POL-0086-R46, POL-0086-R49, POL-0086-R50: 정책이 이 규칙에 묶은 검사를 명시하지 않는다.

#### Ownership

##### Owner

책임 소유자는 frontmatter `owner`인 **@buenhyden**이다.

##### Review Triggers

- [Guide](../../01.guides/10.platform-and-backup/0086-dependency-version-management.md), [Runbook](../../03.runbooks/10.platform-and-backup/0086-dependency-version-management.md)

- [Operations index](../../README.md)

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
