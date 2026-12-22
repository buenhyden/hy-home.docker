---
title: "Dependency Version Management Runbook"
version: "1.0.2"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "RUN-0086"
parent_ids:
- "POL-0086"
created: "2026-09-19"
next_review_at: "2027-05-13"
---

# Dependency Version Management Runbook

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the runbook payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Trigger and Scope

##### Trigger

이 런북은 소스 이미지, 빌드 의존성, updater 정책, 파생 버전 projection을 바꿀 때 따르는 검증과 적용 절차를 안내한다.

소스 이미지·빌드 의존성·updater 정책·파생 버전 projection 또는 단일 파일 config를
변경할 때 사용한다.

##### Targets

- [운영 인덱스](../../README.md)
- [파생 이미지 projection](../../../../infra/tech-stack.versions.json)
- [Renovate 정책](../../../../renovate.json5)

- [Host Storage Placement Policy](../../02.policies/10.platform-and-backup/0102-host-storage-placement.md)
- [Guide](../../01.guides/10.platform-and-backup/0086-dependency-version-management.md), [Policy](../../02.policies/10.platform-and-backup/0086-dependency-version-management.md)
- 적용 통제: [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary)

#### Preflight

##### Authority

저장소 루트의 정확한 diff와 소유 service·profile을 기록한다.
공개 source 검증은 runtime 적용이나 Renovate 작업 실행 승인이 아니다. private
입력·Docker 작업이 필요한 단계는 대상 checkout/context와 별도 승인을 확인한다.

##### Environment

`sync-tech-stack-versions.sh --dry-run`과 `--check`로 공개 source만 읽는 projection 검사를 먼저 수행한다.

읽기 전용 점검은 Steps의 `Source and updater changes` 2단계(`sync-tech-stack-versions.sh --dry-run`과 `--check`)와 `Static configuration validation`에 있다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Source and updater changes: Compose image, build context/Dockerfile/args, 설치 package, entrypoint를 확인하고 update owner와 공식 근거를 선택 버전에 맞춘다 | 문서에 기록 없음 | 소유권 중복 또는 미분류 source/manager면 중단 |
| 2 | Source and updater changes: `sync-tech-stack-versions.sh --dry-run`/`--check`를 실행하고 승인된 변경에 한해 `--write` 후 diff를 검토한다 | 의도한 항목만 추가/변경/삭제되고 check가 성공한다 | parser/미분류 source 오류면 중단 |
| 3 | Source and updater changes: 지원되는 Node 또는 승인된 도구 container에서 `renovate-config-validator --strict`를 실행하고 Dependabot 부재와 `npm` manager 범위를 확인한다 | `tests.validation.test_tech_stack_version_contract`가 이 계약을 검사한다 | 의존성/런타임이 없으면 `BLOCKED`로 기록 |
| 4 | Source and updater changes: build source, 문서 계약, 동기화 테스트의 누락/중복/제거/digest/local/서로 다른 source version 사례를 검증한다 | 문서에 기록 없음 | 예상 밖 결과 또는 coverage 부재면 중단 |
| 5 | Renovate PR 처리: Dependency Dashboard에서 속도 제한 대기 항목 중 필요한 것만 체크한다 | 문서에 기록 없음 | 문서에 기록 없음 |
| 6 | Renovate PR 처리: 보안 영향이 큰 PR부터 한 번에 하나씩 머지하고 남은 PR은 Renovate 실행으로 rebase한다 | 문서에 기록 없음 | 문서에 기록 없음 |
| 7 | Renovate PR 처리: PR을 손으로 닫지 않고 Renovate가 자동으로 닫게 둔다 | 문서에 기록 없음 | 문서에 기록 없음 |
| 8 | Renovate PR 처리: 머지는 적용이 아니므로 HOME 적용(recreate)은 별도 승인으로 진행하고 해당 서비스 Runbook으로 확인한다 | 문서에 기록 없음 | 문서에 기록 없음 |
| 9 | Dependabot 보안 업데이트 중단: Renovate 첫 정상 실행 확인 후 owner가 Dependabot automatic security fixes만 끈다 (alerts는 유지; 2026-12-02 꺼짐 확인) | Dependency Dashboard 생성과 대상 PR 제안이 확인된다 | owner의 별도 승인 없이는 수행하지 않고 첫 실행 전에는 설정을 유지 |
| 10 | Static configuration validation: 승인된 public/sanitized checkout에서 `validate-docker-compose.sh`를 실행한다 | 선택별 성공과 host-port 충돌 없음 | 입력이나 도구 승인이 부족하면 `NOT_RUN`/`BLOCKED`로 남기고 가능한 공개 source 검사를 계속 |
| 11 | Runtime configuration apply: 승인된 service를 `docker compose up -d --no-deps --no-build --pull never --force-recreate <service>`로 재생성한다 | 문서에 기록 없음 | 승인 범위 밖이면 수행하지 않고 중단 |
| 12 | Runtime configuration apply: `check-config-mount-hashes.py --root <checkout>`로 hash를 확인한다 | 기대한 config mount 전부 `MATCH`이고 unreadable0/diff0 | `DIFF`/`UNREADABLE`/행0/exit2는 표의 판단에 따라 중단하거나 확인 후 승인된 재생성 |

절차는 아래 항목에 따른다.

###### Source and updater changes
<!-- core-payload-level:4 -->

1. Compose image와 선택된 build context/Dockerfile/args/target, 설치 package,
   복사된 requirements·설정, entrypoint/command를 확인한다. image label만으로
   실제 빌드 버전을 추정하지 않는다. [Policy](../../02.policies/10.platform-and-backup/0086-dependency-version-management.md)의
   update owner를 확인하고 공식 문서·migration·호환성 근거를 선택한 버전에 맞춘다.
2. 공개 source만 읽는 projection 검사를 수행한다.

   ```bash
   bash scripts/operations/sync-tech-stack-versions.sh --dry-run
   bash scripts/operations/sync-tech-stack-versions.sh --check
   ```

   `--check`의 drift는 의도한 source 변경과 비교한다. parser/미분류 source 오류는
   중단 사유다. 옵션 없는 실행도 check이며 쓰지 않는다. 승인된 source 변경의
   projection을 갱신할 때만 다음을 실행하고 diff를 검토한다.

   ```bash
   bash scripts/operations/sync-tech-stack-versions.sh --write
   git diff -- infra/tech-stack.versions.json
   bash scripts/operations/sync-tech-stack-versions.sh --check
   ```

   기대 결과는 의도한 항목만 추가·변경·삭제되고 check가 성공하는 것이다.

   Renovate는 같은 post-upgrade 단계에서 SEC01 update ledger도 맞춘다
   (`bash scripts/operations/sync-update-ledger.sh --write`, [절차와 한계](../../../../infra/09-platform-ops/security-updates/README.md)).
   전체 `name:tag@sha256` 참조로 같은 저장소의 이미지가 바뀐 기존 행만 검증되지
   않은(`UNKNOWN`/`NOT_RUN`) 상태로 받아들이고, 그 외 변경은 종료 코드 2로 거부하며
   CI가 불일치를 잡는다. 사람이 고친 Compose 변경에는 자동으로 실행되지 않는다.
   이 ledger 갱신이 정상 경로이며 ledger를 손으로 고치지 않는다. 규칙은
   [POL-0086](../../02.policies/10.platform-and-backup/0086-dependency-version-management.md#renovate-운영-규칙)이 소유한다.
3. 지원되는 Node 또는 승인된 도구 container에서 공식 strict validator를 실행한다.
   도구를 실행하려고 임의로 설치하거나 네트워크 updater를 시작하지 않는다.

   ```bash
   renovate-config-validator --strict --no-global renovate.json5
   renovate-config-validator --strict infra/09-platform-ops/renovate/config/config.js
   ```

   repository/global 모드를 구분한다. 의존성·런타임이 없으면 `BLOCKED`로 기록한다.
   Renovate가 유일한 updater이므로 `.github/dependabot.yml`이 다시 생기지 않았고
   `npm` manager가 Storybook과 OpsflowSmtp `package.json`만 가리키는지도 확인한다.
   `tests.validation.test_tech_stack_version_contract`가 이 계약을 검사한다.
4. 관련 build source와 문서 계약, 기존 동기화 테스트의 누락·중복·제거·digest·
   local/custom·서로 다른 source version 사례를 검증한다. 현재 gate가 요구하는
   범위만 실행하며 Compose image projection PASS로 build pin을 대체하지 않는다.

###### Renovate PR 처리
<!-- core-payload-level:4 -->

1. Dependency Dashboard에서 속도 제한 대기 항목은 필요한 것만 체크한다.
2. 보안 영향이 큰 PR부터 한 번에 하나씩 머지한다. 머지 뒤 남은 PR은 Renovate를 실행해 rebase한다.
3. PR을 손으로 닫지 않는다. 닫으면 그 버전이 무시되므로 Renovate가 자동으로 닫게 둔다.
4. 머지는 적용이 아니다. HOME 적용(recreate)은 별도 승인으로 진행하고 local 빌드 이미지는 CI가 검증하지 않으므로
   해당 서비스 Runbook으로 확인한다(n8n font-noto 사고, #895).

###### Dependabot 보안 업데이트 중단 (owner 단계)
<!-- core-payload-level:4 -->

Renovate의 첫 정상 실행(Dependency Dashboard 생성, 대상 PR 제안)을 확인한 뒤, owner가
GitHub 저장소 설정에서 Dependabot automatic security fixes만 끈다. Dependabot alerts는
Renovate `vulnerabilityAlerts`의 입력이므로 켜 둔다. 이 문서는 해당 원격 설정을 바꾸지
않으며, 실행은 owner의 별도 승인과 기록으로만 한다. 이 단계는 끝났고 2026-12-02 읽기 확인에서
설정이 꺼져 있었다.

###### Static configuration validation
<!-- core-payload-level:4 -->

이 절은 network·profile·하네스 점검에도 적용된다. 실제 private `.env`와 secret을
읽지 않는 승인된 public/sanitized checkout에서 도구·선택 범위를 먼저 확인한다.
일반 validator는 `.env`가 없으면 공개 예제로 만들고, 누락된 secret 경로에 dummy
파일을 만든다. 종료 시 자신이 만든 파일을 지우지만 생성한 directory는 남을 수
있다. 기존 `.env`가 있으면 Compose가 이를 읽는다. 원문 private 모델을 출력하지
않으며 dummy 파일을 실제 서비스 입력으로 사용하지 않는다.

```bash
bash scripts/validation/validate-docker-compose.sh
```

기본 모드는 모든 선언 profile과 POL-0078의 HOME을 각각 검사한다.
`HYHOME_COMPOSE_PROFILES`를 지정하면 해당 합집합 하나만 검사한다. 기대 결과는
선택별 성공과 host-port 충돌 없음이다. 합산 서비스 수는 unique census가 아니다.
두 baseline script는 별도로 `core`가 기본이므로 각 결과의 선택 범위를 기록한다.
구문·선택 성공은 실제 credential·network 도달성·health·복구 증거가 아니다.

`--preflight`는 dummy 파일을 만들지 않지만 실제 `.env`를 source하고 로컬 파일·
mount와 network를 조회한다. 문서 전용 검증으로 실행하지 않는다. 입력이나 도구
승인이 부족하면 `NOT_RUN`/`BLOCKED`로 남기고 가능한 공개 source 검사를 계속한다.

###### Runtime configuration apply
<!-- core-payload-level:4 -->

이 단계는 정확한 기존 service·Docker context·운영 checkout·변경 영향·백업과
rollback이 승인된 경우에만 수행한다. 새 service의 기동, image pull/build, 초기화
job 재실행은 별도 효과다. 해당 서비스 Runbook에서 종속성·중단·migration 조건을
먼저 확인하며, generic full-stack `up`/restart를 사용하지 않는다.

단일 파일 bind mount가 새 inode로 교체되면 `restart`만으로 반영되지 않는다.
승인된 service를 재생성하고 바로 hash를 확인한다. 다음 placeholder는 확인한
service/checkout으로 대체하며, 사전 확보한 image로 config만 반영하는 예다.

```bash
docker compose up -d --no-deps --no-build --pull never --force-recreate <service>
python3 scripts/operations/check-config-mount-hashes.py --root <checkout>
```

`--no-deps`는 종속성이 이미 준비된 대상에만 사용한다. mount를 directory로
바꾸거나 `docker cp`로 점검을 대체하지 않는다. script는 실행 중인 project
container에서 해당 checkout 아래 regular-file bind를 비교하고 `secrets/`는
제외한다. 출력은 경로와 상태이며 파일 내용은 출력하지 않는다.

| 관찰 | 판단과 다음 단계 |
| --- | --- |
| 기대한 config mount 전부 `MATCH` | byte 반영 증거다. 별도로 서비스 health·인증된 기능을 확인한다. |
| `DIFF`, exit1 | byte 불일치다. checkout·source·대상을 먼저 대조하고 승인된 재생성 후 다시 확인한다. 원인을 무조건 recreate 누락으로 단정하지 않는다. |
| `UNREADABLE` | host/container 읽기 실패다. `cat` 부재도 가능하다. coverage 미완료로 중단한다. |
| 행0 또는 기대 mount 누락 | 잘못된 checkout·멈춘 container·검사 대상 밖 mount 여부를 확인한다. 성공 증거가 아니다. |
| query 오류, exit2 | Docker context·권한·응답을 확인하고 추가 적용을 중단한다. |

script는 `DIFF`가 없으면 `UNREADABLE`이나 행0에도 exit0을 반환한다. 따라서
exit0만으로 완료하지 않으며 기대 coverage와 unreadable0/diff0을 모두 확인한다.
`--helper-image <local image with cat>`은 `--network none`, 대상 PID namespace와
`SYS_PTRACE`를 쓰는 일시적 `--rm` container를 실행한다. 별도 승인된 apply 범위에
있을 때만 사용하며 read-only 조회로 분류하지 않는다. helper 승인이나 읽기 경로가
없으면 검증 미완료를 보존한다. 이는 script 수정이나 runtime 검증 성공 선언이 아니다.

##### Stop Conditions

소유권 중복, 미분류 source/manager, registry만의 pin 변경, credential 오류, 지원되지 않는 migration, backup/coverage 부재 또는 예상 밖 결과는 중단한다. parser/미분류 source 오류와 `UNREADABLE` 결과도 중단 사유다. gate를 우회하거나 force push하지 않는다.

소유권 중복, 미분류 source/manager, registry만의 pin 변경, credential 오류, 지원되지 않는 migration, backup/coverage 부재 또는 예상 밖 결과는 Escalation에 기록한 중단 조건이다. parser/미분류 source 오류와 `UNREADABLE` 결과는 Steps의 해당 단계에서 중단 사유로 명시한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

`--check`는 의도한 항목만 추가·변경·삭제되고 성공해야 하며, 선택별 성공과 host-port 충돌 없음을 확인한다. 구문·선택 성공은 credential·network 도달성·health·복구 증거가 아니다.

###### Evidence
<!-- core-payload-level:4 -->

명령·종료 코드·source commit·updater/validator 버전·선택과 coverage, 예상 결과와
실패/중단을 현재 Task에 기록한다. private 값·원문 환경·raw log를 남기지 않는다.
local 검사와 remote bot/hosted 실행, 실제 적용·복구를 구분하고 미실행은 명시한다.

##### Unverified Conditions

이 runbook이 아직 관찰된 적 없는 항목은 다음과 같다.

- Renovate 설정 검증과 `sync-tech-stack-versions.sh` 실행: 이 문서에는 실행 결과가 기록되어 있지 않으며 도구가 없으면 `BLOCKED`로 기록하도록 한다. 명령 종료 코드와 `--check` 성공이 검증 근거가 된다.
- `--write` 및 HOME 적용(recreate): 승인이 필요한 변경이며 이 문서에는 실행 결과가 기록되어 있지 않다. 승인 기록, diff, 서비스 Runbook 확인이 검증 근거가 된다.
- Dependabot automatic security fixes 중단: owner의 별도 승인이 필요한 원격 설정이며 이 문서는 변경하지 않는다. Renovate 첫 정상 실행 확인과 owner 기록이 검증 근거가 된다.
- `validate-docker-compose.sh`와 `--preflight`: 입력이나 도구 승인이 부족하면 `NOT_RUN`/`BLOCKED`로 남기며 이 문서에는 실행 결과가 기록되어 있지 않다. 선택별 성공과 host-port 충돌 없음이 검증 근거가 된다.
- 런타임 config 반영: 문서는 구문/선택 성공이 credential, network 도달성, health, 복구 증거가 아니라고 밝힌다. 기대 mount 전부 `MATCH`와 서비스 health 확인이 검증 근거가 된다.
- data restore: 서비스 소유의 별도 승인된 복구 절차에서만 수행하며 이 문서에는 기록이 없다.

#### Escalation

##### Next Owner

소유권 중복, 미분류 source/manager, registry만의 pin 변경, credential 오류,
지원되지 않는 migration, backup/coverage 부재 또는 예상 밖 결과는 중단하고
@buenhyden에게 전달한다. gate를 우회하거나 force push하지 않는다.

##### Recovery or Forward Repair

source와 derived registry를 함께 이전 승인 상태로 되돌리고 검사한다. runtime
config rollback은 기존 승인된 구성의 재반영·hash·기능 확인까지 필요하다.
Git rollback은 database 파일이나 migration을 downgrade하지 않는다. 마지막
호환 image와 보호된 backup을 유지하며 data restore는 서비스 소유의 격리된
복구 절차와 별도 승인으로만 수행한다.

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
