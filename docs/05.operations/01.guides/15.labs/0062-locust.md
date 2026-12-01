---
title: "Locust Usage Guide"
version: "2.0.1"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-01"
layer: "operations"
artifact_id: "GDE-0062"
parent_ids:
- "POL-0062"
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Locust Usage Guide

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the guide payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose

##### Audience

Locust 실습 부하를 승인하고 실행하는 운영자와 target owner가 LAB 선택 방법, 실행 흐름, 종료 결과 해석 기준을 확인할 때 읽는다.

##### Outcome

Locust는 `labs/locust/docker-compose.yml`의 `lab-locust-master`와 `lab-locust-worker`로 구성된 독립 LAB 분산 부하 생성기다.
HOME root Compose와 `testing` profile에는 포함되지 않는다.

대상 독자는 Locust 실습 부하를 승인하고 실행하는 운영자와 target owner다. 이 문서의 목표는
LAB 선택 방법, 실행 흐름, 종료 결과 해석 기준을 확인하는 것이다. 중지와 복구 절차는
[Locust Runbook](../../03.runbooks/15.labs/0062-locust.md)이 맡는다.

###### Traceability
<!-- core-payload-level:4 -->

- [Policy](../../02.policies/15.labs/0062-locust.md) (`POL-0062`)
- [Runbook](../../03.runbooks/15.labs/0062-locust.md) (`RUN-0062`)
- [Tooling Optimization Hardening Policy](../../02.policies/10.platform-and-backup/0063-tooling-optimization-hardening.md)

###### Related Documents
<!-- core-payload-level:4 -->

- [Locust distributed load generation](https://docs.locust.io/en/stable/running-distributed.html)
- [Locust running without the web UI](https://docs.locust.io/en/stable/running-without-web-ui.html)
- [Locust LAB Compose](../../../../labs/locust/docker-compose.yml)
- [Operations index](../../README.md)

#### Prerequisites

##### Environment

Locust는 DEV 전용 distributed load generator LAB다. Coordinating master와 하나 이상의
worker가 필요한 Python-based scenario 실습을 위해 유지된다. 정상 root Compose와
`testing` profile에는 포함되지 않으며, 독립 `labs/locust/docker-compose.yml` entrypoint만 사용한다. Test run은 지정된 target에 external effect를 주므로
target-owner 승인, limit, stop condition이 필요하다.

##### Authority

부하 실행에는 target-owner 승인, limit, stop condition과 Runtime 승인이 필요하다. Credential은 승인된 secret channel에 보관하고 scenario file과 evidence에 남기지 않는다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 대상, 테스트 소유자, 최대 사용자 수, 생성 속도, 지속 시간, 중단 SLI, worker 수를 기록한다 | 문서에 기록 없음 | 문서에 기록 없음 |
| 2 | `LAB_LOCUST_SCENARIO_DIR`와 fresh `LAB_LOCUST_RESULT_DIR`을 준비하고 `docker compose -f labs/locust/docker-compose.yml --env-file labs/.env config --quiet`를 실행한다 | 문서에 기록 없음 | 문서에 기록 없음 |
| 3 | scenario directory의 `locustfile.py`와 fixture를 검토한다 | 정확히 그 effect를 승인받지 않았다면 production data를 수정할 수 없음을 확인한다 | 해당 effect를 승인받지 않았다면 진행하지 않는다 |
| 4 | Runtime 승인 뒤 `python3 scripts/operations/lab.py run locust --purpose "<목적>" --lease <기간> --deadline <상한>`으로 실행한다 | 제어기가 master 종료를 기다리고 상한이나 SIGTERM에서 master를 멈춘 뒤 project를 내린다 | Target abort SLI를 넘으면 제어기에 SIGTERM을 보내 즉시 멈춘다 |
| 5 | 설정 커밋, 시나리오 digest, 정제된 집계 결과, 최종 중지 상태를 보존한다 | 증거가 보존된다 | 문서에 기록 없음 |

###### Implementation and data flow
<!-- core-payload-level:4 -->

- Source: [Locust LAB Compose](../../../../labs/locust/docker-compose.yml)와
  [실행 이미지](../../../../labs/locust/Dockerfile). Dockerfile/build 선언이
  image source를 소유하며, LAB Compose가 master/worker closure를 소유한다.
- LAB selection: repository root에서 `docker compose -f labs/locust/docker-compose.yml --env-file labs/.env ...`.
  root HOME project, network, volume, secret을 공유하지 않는다.
- 접속 흐름: master와 worker는 `lab_locust_net`에서 통신한다. 기본 host UI port는
  게시하지 않고 headless 결과를 `LAB_LOCUST_RESULT_DIR`에 쓴다.
- Dependency: worker는 LAB master의 process healthcheck를 기다린다. Target service는
  Compose dependency에서 빠져 있으며 이미 승인되고 도달 가능해야 한다.
- Health: master와 worker process 확인은 target이 안전하다거나 test result가
  유효하다는 것을 증명하지 않는다.
- Resources: LAB는 `template-job-med`를 상속한다. worker replica 수와 master가 기다리는
  worker 수는 `LAB_LOCUST_EXPECT_WORKERS` 하나에서 정해지며 기본값은 2다. worker가
  `LAB_LOCUST_EXPECT_WORKERS_MAX_WAIT` 안에 다 붙지 않으면 master는 부하 없이 non-zero로 끝난다.

Scenario directory와 result directory에는 target URL, credential, payload, test result가 들어 있을 수
있다. Credential은 승인된 secret channel에 보관하고, scenario file과 evidence에서
제외하며, retention 전에 request/response data를 sanitize한다.

###### Normal use
<!-- core-payload-level:4 -->

1. 대상·테스트 소유자·최대 사용자 수·생성 속도·지속 시간·중단 SLI·worker 수를
   기록한다.
2. `LAB_LOCUST_SCENARIO_DIR`와 fresh `LAB_LOCUST_RESULT_DIR`을 준비하고 `docker compose -f labs/locust/docker-compose.yml --env-file labs/.env config --quiet`를
   실행한다.
3. scenario directory에 있는 `locustfile.py`와 fixture를 검토한다. 정확히 그 effect를
   승인받지 않았다면 production data를 수정할 수 없는지 확인한다.
4. Runtime 승인을 받은 뒤 `python3 scripts/operations/lab.py run locust --purpose "<목적>"
   --lease <기간> --deadline <상한>`으로 실행한다. 제어기는 master가 끝나기를 기다리고,
   상한에 닿거나 SIGTERM을 받으면 master를 grace 기간(기본 30초) 동안 SIGTERM으로 멈춘 뒤
   project를 내린다. Target abort SLI를 넘으면 제어기에 SIGTERM을 보내 즉시 멈춘다.
5. 설정 커밋·시나리오 digest·정제된 집계 결과·최종 중지 상태를 보존한다. Raw request body, cookie, token, personal data는
   evidence가 아니다.

###### 종료 결과 해석
<!-- core-payload-level:4 -->

`lab.py run`은 결과를 ledger의 `outcome`과 자신의 종료 코드로 남긴다. 아래는 SPEC-0214
TSK-0002의 격리 실행에서 관찰한 동작이다.

| outcome | 제어기 코드 | master 종료 코드 | CSV |
| --- | --- | --- | --- |
| `completed` | 0 | 0 | 최종 집계 |
| `failed` | master 코드(예: `--exit-code-on-error` 1) | 같은 값 | 최종 집계 |
| `deadline_exceeded` | 124 | SIGTERM 뒤 0 | 멈춘 시점까지의 집계 |
| `cancelled` | 130 | SIGTERM 뒤 0 | 멈춘 시점까지의 집계 |
| `failed`(master 비정상 종료) | 137 등 | 같은 값 | 마지막 주기 저장본이며 최종 집계가 아님 |
| `start_failed` | `compose up` 코드 | 시작되지 않았거나 일부만 시작 | 없을 수 있음 |

- SIGTERM을 받은 master는 CSV를 쓰고 0으로 끝난다. 상한이나 취소로 멈춘 run은 master
  종료 코드가 아니라 제어기 코드와 `outcome`으로만 구분된다.
- 실행 중 worker 하나가 죽어도 master 종료 코드는 0이다. worker 탈락은 종료 코드로
  드러나지 않으므로 worker 수를 따로 기록한다.
- master가 비정상 종료하면 worker는 project를 내릴 때까지 남는다. 제어기는 결과와 무관하게
  project를 내린다.
- `compose up`이 일부 service만 시작하고 실패하거나 시작 도중 SIGTERM을 받아도, 제어기는
  자기가 시작한 project를 내린다.

Locust 결과는 LAB result directory의 CSV로 남는다. 현재 장기 비교를 소비할 named
consumer가 없어 `perf_db`로 가져오는 adapter는 만들지 않았다. 고정 이미지에 OpenTelemetry
SDK가 없으므로 `--otel`과 OTLP 전달은 지원하지 않는다.

###### 보존과 업그레이드
<!-- core-payload-level:4 -->

실행 순서와 실패·복구 판단은 [런북](../../03.runbooks/15.labs/0062-locust.md)의 `시나리오 보존과 업그레이드` 절차를 따른다. 데이터와 권한 경계는 해당 정책을 유지한다.

###### 재시작과 보존 한계
<!-- core-payload-level:4 -->

LAB 서비스는 job template을 사용하며 정상 root 재시작 정책을 상속하지 않는다. 테스트 종료 때 master와 worker를 명시적으로
중지하고 결과 디렉터리와 worker 종료 상태를 확인해야 한다. 자체 데이터베이스·TLS 인증서 복구는 없고, 호스트의
시나리오·결과와 대상 시스템의 상태는 서로 다른 소유자가 복구한다.

##### Expected Results

- `LAB_LOCUST_SCENARIO_DIR=/tmp/hyhome-locust-scenario LAB_LOCUST_RESULT_DIR=/tmp/hyhome-locust-result docker compose -f labs/locust/docker-compose.yml --env-file labs/.env.example --profile lab-locust config --quiet`
- `LAB_LOCUST_SCENARIO_DIR=/tmp/hyhome-locust-scenario LAB_LOCUST_RESULT_DIR=/tmp/hyhome-locust-result docker compose -f labs/locust/docker-compose.yml --env-file labs/.env.example --profile lab-locust config --services`
- `bash scripts/hardening/check-all-hardening.sh 11-quality`

#### Troubleshooting

##### Symptoms

###### Runbook Handoff
<!-- core-payload-level:4 -->

Load 중지, worker loss 진단, scenario file 복구, 승인된 upgrade canary 수행에는
[runbook](../../03.runbooks/15.labs/0062-locust.md)을 사용한다.

##### Next Action

증상이 계속되면 [RUN-0062](../../03.runbooks/15.labs/0062-locust.md)를 따른다. Load 중지, worker loss 진단, scenario file 복구, 승인된 upgrade canary 수행도 이 runbook을 사용한다.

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
