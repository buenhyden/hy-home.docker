---
title: "Platform Operations and Quality Optimization Hardening Runbook"
version: "2.2.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "RUN-0063"
parent_ids:
- "GDE-0063"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Platform Operations and Quality Optimization Hardening Runbook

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

`09-platform-ops`와 `11-quality` 하드닝 회귀가 의심될 때 문서화된 기준을 복구하는 절차다.
공개 경계 SSO 체인, root가 소유한 network 경계, 독립 Locust LAB worker healthcheck,
k6 volume 계약, 문서·검증 링크를 현재 구현 기준으로 되돌린다.
범위는 선택한 profile에 해당하는 패키지로 한정한다.

service-local compose 단독 검증과 root compose context를 혼동하지 않고 하드닝 기준선을 다시 확인한다.

다음 중 하나일 때 사용한다.

- `09-platform-ops`·`11-quality`의 CI 또는 로컬 하드닝 검사가 실패한다.
- SonarQube LAB에 gateway route가 생긴다.
- 독립 Locust LAB worker의 healthcheck 또는 명령 계약이 바뀐다.
- k6 volume 또는 서비스명 문서가 구현과 달라진다.
- 활성 문서가 profile 선택 leaf를 root 문맥 없이 단독 실행할 수 있다고 설명한다.

##### Targets

- 상위 문서: [Platform Operations and Quality Optimization Hardening Usage Guide](../../01.guides/10.platform-and-backup/0063-tooling-optimization-hardening.md) (`GDE-0063`)
- 설계 근거: [Tooling Optimization Hardening Policy](../../02.policies/10.platform-and-backup/0063-tooling-optimization-hardening.md)
- 동일 주제 문서: [Guide](../../01.guides/10.platform-and-backup/0063-tooling-optimization-hardening.md) (`GDE-0063`), [Policy](../../02.policies/10.platform-and-backup/0063-tooling-optimization-hardening.md) (`POL-0063`)

현재 IaC helper는 OpenTofu다. 기존 Terraform workspace는 [Terraform 이관](../../01.guides/10.platform-and-backup/0082-opentofu.md#terraform-이관)을 따른다. Syncthing runtime은 제거되었으며 현재 하드닝 기동 대상에 포함하지 않는다.

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/10.platform-and-backup/0063-tooling-optimization-hardening.md)
- [Operations policy](../../02.policies/10.platform-and-backup/0063-tooling-optimization-hardening.md)

#### Preflight

##### Authority

runtime 재시작은 이 런북 범위 밖이며 대상 service runbook과 사용자 승인을 따른다. 책임자는 `@buenhyden`이다.

이 런북은 CI·로컬 하드닝 검사를 다루며 runtime 재시작은 범위 밖이므로 대상 service runbook과 사용자 승인을 따른다(Recovery or Forward Repair). 책임자는 `@buenhyden`이다(Escalation).

##### Environment

- [ ] Failure category를 middleware, network, healthcheck, volume, docs, script 중 하나로 분류한다.
- [ ] 최근 변경 커밋과 affected files를 확인한다.
- [ ] root `docker-compose.yml`이 09-platform-ops 및 11-quality Compose 파일을 모두 include하는지 확인하고, 이번 세션에서 선택한 profile을 기록한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Steps: `check-all-hardening.sh 09-platform-ops 11-quality`로 하드닝 기준선을 실행한다 | tooling hardening script 실패 0건 | 실패 시 Stop Conditions에 따라 중단하고 @buenhyden에게 escalation |
| 2 | Steps: `run-ci-gate.py --profile changed --explain`과 `check-document-links.py --mode alignment`를 실행한다 | repo contracts 실패 0건. `--explain`은 실행하지 않는 계획 조회다 | 실패 시 Stop Conditions에 따라 중단하고 @buenhyden에게 escalation |
| 3 | Steps: Middleware, Network, Locust LAB, k6, Documentation drift를 증상별로 복구한다 | 문서에 기록 없음 | 실행 환경/데이터/자격 증명 변경이 필요하면 중단하고 책임자에게 보고한다 |
| 4 | Steps: hardening, template security baseline, traceability, CI gate 계획을 재검증한다 | optimization-hardening guide/policy/runbook links가 각 목적 bucket을 가리킨다 | 한정된 복구 후에도 실패하면 책임자에게 보고한다 |
| 5 | Steps: 도구별 카탈로그 확장 항목을 Policy의 확장 게이트에 따라 Task로 넘긴다 | 문서에 기록 없음 | 실패 시 Stop Conditions에 따라 중단하고 @buenhyden에게 escalation |

절차는 아래 항목에 따른다.

###### Steps
<!-- core-payload-level:4 -->

1. 하드닝 기준선을 실행한다.

   ```bash
   bash scripts/hardening/check-all-hardening.sh 09-platform-ops 11-quality
   ```

2. 문서 계약과 stale literal guard를 실행한다.

   ```bash
   python3 scripts/validation/run-ci-gate.py --profile changed --explain
   python3 scripts/validation/check-document-links.py --mode alignment
   ```

3. 증상별로 복구한다.
   - Network drift: tooling 서비스의 선언된 network 연결과 root Compose network 정의를 복원한다.
   - Locust LAB drift: `labs/locust/docker-compose.yml`의 `lab-locust-worker` command와 worker process healthcheck를 복원한다. root profile에는 다시 추가하지 않는다.
   - k6 drift: `k6` service name과 `k6-data:/scripts:ro` volume 계약을 복원한다.
   - Documentation drift: active docs에서 없는 worker/route/version/service-local standalone claims를 제거한다.

4. 재검증한다.

   ```bash
   bash scripts/hardening/check-all-hardening.sh 09-platform-ops 11-quality
   bash scripts/validation/check-template-security-baseline.sh
   python3 scripts/validation/check-document-links.py --mode traceability
   python3 scripts/validation/run-ci-gate.py --profile changed --explain
   ```

5. 도구별 카탈로그 확장 항목(opentofu/registry/k6/renovate, LAB의 sonarqube/locust)은
   [Policy](../../02.policies/10.platform-and-backup/0063-tooling-optimization-hardening.md)의 확장 게이트에 따라 Task로 넘긴다.

###### 명시 job의 실행·복구·정리
<!-- core-payload-level:4 -->

OpenTofu, Renovate, Restic, k6, Conftest는 이름 붙은 작업에서만 실행하는 job이다. 이 런북은 job을
실행하지 않으며, 실제 실행·실패 복구·정리는 각 job의 소유 runbook이 맡는다:
OpenTofu [RUN-0082](0082-opentofu.md), Renovate [RUN-0083](0083-renovate.md), Restic과 offsite
[RUN-0021](0021-backup-and-restore.md), k6 [RUN-0061](../12.testing-and-quality/0061-k6.md), Conftest
[RUN-0095](../12.testing-and-quality/0095-conftest.md). 하드닝 회귀를 고칠 때 job을 무인 기동 대상이나
매 commit 검증으로 옮기지 않는다. 일회성 감사 fixture의 결과는 실제 운영 job의 실행 증거로 기록하지
않는다.

##### Stop Conditions

실행 환경·데이터·자격 증명 변경이 필요하면 중단한다. 한정된 복구 후에도 검사가 실패하거나 비밀 노출, 루트 Compose 문맥 복구 실패, 실행 환경 변경 필요성이 있으면 책임자에게 보고한다.

실행 환경·데이터·자격 증명 변경이 필요하면 Recovery or Forward Repair에서 중단하고 Escalation을 따른다. 한정된 복구 후에도 검사가 실패하거나 비밀 노출, 루트 Compose 문맥 복구 실패, 실행 환경 변경 필요성이 있으면 책임자에게 보고한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

`--explain`은 실행하지 않는 계획 조회다. 후보 aggregate QA는
[quality policy](../../../00.workspace/04.quality/0004-validation-routing.md#canonical-delivery-phase-matrix)의
원격 PR 경로가 소유하며 조회 결과를 검증 PASS로 기록하지 않는다.

- tooling hardening script 실패 0건.
- repo contracts 실패 0건.
- optimization-hardening guide/policy/runbook links가 guide, policy, runbook 각각의 목적 bucket을 가리킨다.
- profile로 선택되는 tooling leaf runtime 검증은 root network/secret/dependency context 필요성이 문서화되어 있다.

###### Evidence
<!-- core-payload-level:4 -->

- 명령 결과, 시각, 실패 검사명, 변경 diff와 최종 검증 상태를 기록한다.
- Compose 렌더링을 근거로 남길 때 선택한 프로필을 기록한다.

###### 증거 출처
<!-- core-payload-level:4 -->

- **Logs**: CI·로컬 검증 결과와 별도 런타임 승인이 있을 때의 제한된 서비스 로그.
- **Metrics**: 문서 하드닝에는 런타임 지표가 적용되지 않는다. 리허설 지표는 별도 근거다.
- **Evidence to Capture**: 실패한 검사, 변경 파일, 변경 전후 하드닝 결과와 문서 링크 결과.

##### Unverified Conditions

이 런북이 아직 관찰하지 못한 항목은 다음과 같다. 문서는 `--explain`이 계획 조회이며 조회 결과를 검증 PASS로 기록하지 않는다고 밝힌다.

- 후보 aggregate QA: 원격 PR 경로의 실행 결과가 필요하며 이 문서에는 기록되어 있지 않다.
- 증상별 복구(3단계) 이후 재검증: hardening, template security baseline, traceability 명령의 실행 결과(종료 코드와 시각)가 필요하다.
- tooling leaf runtime 검증: 문서에는 root network/secret/dependency context가 필요하다는 점만 기록되어 있고, 별도 런타임 승인 아래의 서비스 로그와 실행 결과가 필요하다.

#### Escalation

##### Next Owner

책임자는 `@buenhyden`이다. 아래 중단 조건과 영향받은 서비스·대상 소유자를 함께 기록하고, 추가 변경 없이 보고한다.

한정된 복구 후에도 검사가 실패하거나 비밀 노출, 루트 Compose 문맥 복구 실패, 실행 환경 변경 필요성이 있으면 책임자에게 보고한다.

##### Recovery or Forward Repair

위의 한정된 복구 단계만 사용한다. 실행 환경·데이터·자격 증명 변경이 필요하면 중단하고 Escalation을 따른다.

1. 문서-only 회귀는 직전 diff 단위로 되돌리거나 current-truth 문서로 정정한다.
2. compose/script 회귀는 affected file만 최소 복구하고 hardening check를 재실행한다.
3. runtime 재시작은 이 런북 범위를 벗어나며 대상 service runbook과 사용자 승인을 따른다.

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
