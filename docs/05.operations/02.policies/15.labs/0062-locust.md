---
title: "Locust Operations Policy"
version: "2.0.2"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-01"
layer: "operations"
artifact_id: "POL-0062"
parent_ids:
- "REQ-0010"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Locust Operations Policy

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

Locust는 독립 LAB capability다. HOME root나 broad tooling startup에는
절대 포함되지 않는다. 이 정책은 test target을 보호하고 검토되지
않은 load, credential capture, 오해를 부르는 performance evidence를
막는다.

###### Authority
<!-- core-payload-level:4 -->

- [Tooling Optimization Hardening Policy](../../02.policies/10.platform-and-backup/0063-tooling-optimization-hardening.md)
- [Locust LAB Compose](../../../../labs/locust/docker-compose.yml)

##### Applies To

`labs/locust/docker-compose.yml`의 `lab-locust-master`와 `lab-locust-worker` service,
bind-backed scenario/result 디렉터리, target authorization, result handling,
scaling, image upgrade.

###### Exclusions
<!-- core-payload-level:4 -->

없음: 이 정책 본문에는 명시된 제외 대상이 없다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0062-R1 | run 시작 시 | 필수: `labs/locust/docker-compose.yml` entrypoint와 `lab-locust` profile만 선택하고 Locust LAB service를 명시한다 | none | none |
| POL-0062-R2 | run 시작 시 | 필수: target owner, duration, user/spawn limit, worker count, abort SLI, stop owner를 기록한다 | none | none |
| POL-0062-R3 | 각 테스트 시 | 필수: 규모와 무관하게 정확한 대상/부하 한도/시간대를 공통 성능 정책(`POL-0064`)에 따라 승인한다 | 수동 | none |
| POL-0062-R4 | 항상 | 필수: target credential은 승인된 secret channel을 쓴다 | none | none |
| POL-0062-R5 | 항상 | 금지: target credential을 `locustfile.py`, Compose, log, 보관된 raw result에 내장 | none | none |
| POL-0062-R6 | 항상 | 필수: scenario는 `LAB_LOCUST_SCENARIO_DIR`, result는 fresh `LAB_LOCUST_RESULT_DIR` host path에 둔다 | none | none |
| POL-0062-R7 | 항상 | 필수: sanitized 집계는 소유 Task/incident 아래에 보관한다 | none | 소유 Task/incident의 sanitized 집계 |
| POL-0062-R8 | 명시적 evidence 필요가 없을 때 | 금지: payload나 identifier 보관 | none | none |
| POL-0062-R9 | worker scaling 시 | 필수: 명시적이며 승인된 test로 제한한다 | 수동 | none |
| POL-0062-R10 | run 종료 후 | 필수: worker와 master를 중지한다 | none | 최종 stopped state |
| POL-0062-R11 | 항상 | 금지: host 재시작 후 load를 재생하는 restart 동작 추가 | none | none |
| POL-0062-R12 | run 실행 시 | 필수: 실행은 `lab.py run`의 `--deadline` 안에서 끝내며 deadline은 lease 안에 있어야 한다 | none | none |
| POL-0062-R13 | 결과 판정 시 | 필수: 제어기의 `outcome`/종료 코드와 CSV를 함께 쓴다 | none | `outcome`/종료 코드/CSV |
| POL-0062-R14 | 결과 판정 시 | 금지: master 종료 코드 0만으로 완료 판정 | none | none |
| POL-0062-R15 | 결과 보관 시 | 필수: 결과는 LAB result directory의 파일로 남긴다 | none | none |
| POL-0062-R16 | `perf_db` 적재 시 | 필수: 장기 비교를 소비할 named consumer가 생길 때 별도 offline adapter로만 추가한다 | none | none |
| POL-0062-R17 | `perf_db` 적재 시 | 필수: master/worker 중복값, 누적과 구간 통계, percentile의 비가산성, 누락/취소 run을 구분한다 | none | none |
| POL-0062-R18 | backup 시 | 필수: test가 중지된 동안에만 scenario/result 디렉터리를 복사한다 | 수동 | none |
| POL-0062-R19 | tracked scenario 복구 시 | 필수: Git에서 복원한다 | 수동 | none |
| POL-0062-R20 | untracked result 복구 시 | 필수: overwrite 전에 별도 디렉터리에서 rehearse한다 | 수동 | none |
| POL-0062-R21 | upgrade 시 | 필수: Locust/Python dependency의 release note를 검토한다 | 수동 | none |
| POL-0062-R22 | upgrade 시 | 필수: tracked Dockerfile에서 rebuild한다 | 수동 | none |
| POL-0062-R23 | upgrade 시 | 필수: 정상 test envelope을 복원하기 전에 작은 승인된 canary를 실행한다 | 수동 | none |
| POL-0062-R24 | removal 시 | 필수: scenario ownership, 보관된 evidence, 모든 consumer가 해결된 후에만 service를 제거한다 | 수동 | none |
| POL-0062-R25 | removal 시 | 필수: host 디렉터리 삭제를 별도의 destructive action으로 취급한다 | 수동 | none |
| POL-0062-R26 | 항상 | 금지: 승인 없는 부하 재생 | none | none |
| POL-0062-R27 | run 종료 후 | 필수: 운영자는 종료 상태와 result path를 확인한다 | none | none |

- **Activation:** `labs/locust/docker-compose.yml` entrypoint와 `lab-locust` profile만 선택하고 Locust LAB service를
  명시한다. 모든 run은 target owner, duration, user/spawn limit, worker
  count, abort SLI, stop owner를 기록한다. 규모와 무관하게 각 테스트의 정확한
  대상·부하 한도·시간대를 [공통 성능 정책](../12.testing-and-quality/0064-performance-testing.md)에 따라 승인한다.
- **Authorization:** target credential은 승인된 secret channel을
  사용하며 `locustfile.py`, Compose, log, 보관된 raw result에 내장할 수
  없다.
- **Data:** scenario는 `LAB_LOCUST_SCENARIO_DIR`, result는 fresh `LAB_LOCUST_RESULT_DIR` host path에 남는다.
  sanitized된 집계는 소유 Task/incident 아래에 보관한다; 명시적인
  evidence 필요가 없으면 payload나 identifier를 보관하지 않는다.
- **Resources:** worker scaling은 명시적이며 승인된 test로 제한된다.
  run 후 worker와 master를 중지한다; host 재시작 후 load를 재생하는
  restart 동작을 절대 추가하지 않는다.
- **Bounds:** 실행은 `lab.py run`의 `--deadline` 안에서 끝나며, deadline은 lease 안에
  있어야 한다. 결과 판정에는 제어기의 `outcome`·종료 코드와 CSV를 함께 쓴다. master 종료
  코드 0만으로 완료로 보지 않는다. 상한·취소로 멈춘 run도 master는 0으로 끝난다.
- **Results:** 결과는 LAB result directory의 파일로 남는다. `perf_db` 적재는 장기 비교를
  소비할 named consumer가 생길 때 별도 offline adapter로만 추가한다. 그때도 master/worker
  중복값, 누적과 구간 통계, percentile의 비가산성, 누락·취소 run을 구분한다.
- **Backup:** test가 중지된 동안에만 scenario/result 디렉터리를 복사한다.
  Repository-tracked scenario는 Git에서 복원한다; untracked result
  recovery는 overwrite 전에 별도 디렉터리에서 rehearse해야 한다.
- **Upgrade:** Locust/Python dependency의 release note를 검토하고,
  tracked Dockerfile에서 rebuild하며, 정상 test envelope을 복원하기 전에
  작은 승인된 canary를 실행한다.
- **Removal:** scenario ownership, 보관된 evidence, 모든 consumer가
  해결된 후에만 service를 제거한다. host 디렉터리 삭제는 별도의
  destructive action이다.

###### 현재 구현 제한
<!-- core-payload-level:4 -->

현재 master와 worker는 독립 LAB entrypoint에 있으며 정상 root service가 아니다. 승인 없는
부하 재생 금지 기준은 유지한다. 운영자는 종료 상태와 result path를 확인해야 한다. 책임자는 `@buenhyden`이다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

모든 편차는 target, blast radius, expiry, stop condition, recovery
owner를 명시해야 한다. exception은 target authorization이나 secret
handling을 면제할 수 없다.

###### Approval and Review
<!-- core-payload-level:4 -->

프로필·Dockerfile 의존성·시나리오 저장소·대상 네트워크·확장 동작이 바뀔 때 검토한다.

#### Enforcement

##### Mechanisms

Static Compose와 hardening check는 configuration만 증명한다. Runtime
evidence는 worker registration, target SLI, sanitized result, 최종
stopped state를 포함해야 한다.

##### Limits

정책은 요구사항별 이름 붙은 검사를 지정하지 않으며(정적 Compose와 hardening check는 configuration만 증명), 아래 규칙은 승인/검토에 의존하거나 강제 수단이 없다.

- run 시작: 수동 검토 `POL-0062-R3`; 강제 수단 없음 `POL-0062-R1`~`R2`
- credential: 강제 수단 없음 `POL-0062-R4`~`R5`
- 데이터/결과: 강제 수단 없음 `POL-0062-R6`~`R8`
- 리소스/중지: 수동 검토 `POL-0062-R9`; 강제 수단 없음 `POL-0062-R10`~`R11`
- 실행 판정: 강제 수단 없음 `POL-0062-R12`~`R14`
- 결과 보관: 강제 수단 없음 `POL-0062-R15`~`R17`
- backup/upgrade/removal: 수동 검토 `POL-0062-R18`~`R25`
- 현재 구현 제한: 강제 수단 없음 `POL-0062-R26`~`R27`
- runtime evidence(worker registration, target SLI, sanitized result, 최종 stopped state)는 실행 시 기록에 의존한다.
- master 종료 코드 0은 상한/취소로 멈춘 run에도 나오므로 완료 증거가 아니다.

#### Ownership

##### Owner

이 정책의 소유자는 frontmatter의 `owner`인 `@buenhyden`이다.

##### Review Triggers

- [Guide](../../01.guides/15.labs/0062-locust.md) (`GDE-0062`)
- [Runbook](../../03.runbooks/15.labs/0062-locust.md) (`RUN-0062`)
- [Derived Compose image projection](../../../../infra/tech-stack.versions.json)
- [Locust documentation](https://docs.locust.io/en/stable/)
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
