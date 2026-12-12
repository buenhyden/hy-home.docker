---
title: "Performance Testing Usage Guide"
version: "2.1.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0064"
parent_ids:
- "POL-0064"
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Performance Testing Usage Guide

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

성능 시험을 계획하고 판정하는 운영자와 시나리오 소유자가 도구 선택, 실행 전 입력, 결과 해석을 확인할 때 읽는다.

##### Outcome

성능 시험은 `k6`(기본 부하 발생기), WireMock(외부 HTTP 의존성 모의 서버), Locust(독립 LAB 선택 도구)로
수행한다. 이 가이드는 세 도구의 역할과 시험 입력, 결과 판정 기준을 정리한다.

대상 독자는 성능 시험을 계획하고 판정하는 운영자와 시나리오 소유자다. 목표는 도구를 고르고,
실행 전 입력을 갖추고, 결과를 올바르게 해석하는 것이다. 중단·복구 절차는
[성능 시험 런북](../../03.runbooks/12.testing-and-quality/0064-performance-testing.md)이 맡는다.

###### Traceability
<!-- core-payload-level:4 -->

- [POL-0064](../../02.policies/12.testing-and-quality/0064-performance-testing.md)
- [RUN-0064](../../03.runbooks/12.testing-and-quality/0064-performance-testing.md)
- SPEC-0203
- [LAB Promotion Policy](../../02.policies/15.labs/0107-lab-promotion.md)

###### Related Documents
<!-- core-payload-level:4 -->

- [k6 Guide](0061-k6.md)
- [Locust Guide](../15.labs/0062-locust.md)
- [WireMock Guide](0092-wiremock.md)
- [Operations index](../../README.md)

#### Prerequisites

##### Environment

실제 경로는
승인된 앱 시험에서 `k6 → 개발 API → 실제 worker → WireMock`이다. WireMock만 호출한
수치는 애플리케이션 성능으로 분류하지 않는다. k6는 JavaScript 시나리오와
일회성 CI 실행에 맞고, Locust는 Python 사용자 행동 모델과 분산 worker
실습에 맞는다. 두 도구의 HTTP 지원과 운영 형태가 다르므로 시나리오
소유자가 필요한 프로토콜을 선택한다. 실제 이미지와 유지 상태는 각
Dockerfile/Compose 및 공식 프로젝트 자료에서 재확인한다.

| 도구 | 언어·부하 모델 | 프로토콜·CI/현재 배치 | 라이선스·결정 |
| --- | --- | --- | --- |
| [k6](https://github.com/grafana/k6) | JavaScript, 가상 사용자·도착률 | HTTP 중심 시나리오; root `testing` job은 `version`만 실행하고 실제 부하는 `quality_run.py` 격리 executor가 만든다; 종료 코드/threshold를 판정에 연결 | AGPL-3.0, 기본 발생기 |
| [Locust](https://github.com/locustio/locust) | Python, 사용자 행동·분산 worker | 주로 HTTP client, 별도 LAB의 headless 집계·CSV | MIT, 선택 실습 도구 |
| [WireMock](https://github.com/wiremock/wiremock) | Java HTTP stub | HTTP 응답·오류·지연 모의; 부하를 만들지 않음 | Apache-2.0, 의존성 모의 |

실제 태그·호환성·유지 상태는 실행 시점 공식 저장소에서 다시 확인한다.
[Timescale용 xk6 출력 확장](https://github.com/grafana-cold-storage/xk6-output-timescaledb)은
2026-06-05 보관되어 기본 의존성에 넣지 않는다.

외부 프로젝트는 Project-Template에서 파생한 작업공간에서 업무 시나리오,
fixture, API 계약, 완료 확인 및 임계값을 소유한다. 이 저장소는 공용 runner,
실행 manifest, 결과 판정·적재 도구, `perf_db` 권한과 대시보드를 소유한다.
외부 앱 전체 경로는 루트 Compose에 include하지 않는다.

k6와 WireMock은 소프트웨어 검증을 맡는 `11-quality`에 있으며, 플랫폼 운영 도구(`09-platform-ops`)와
구분된다. k6는 root `testing` profile의 job이고 Locust는 독립 LAB(`labs/locust`)이다. 이 도구의 소비자는
승인된 외부 프로젝트의 시나리오 소유자다. 제품 부하 시험은 이름 붙은 승인 실행으로만 하며 매 commit
검증이나 agent QA를 위해 기동하지 않는다. 실행 중 지표는 run별 relay를 거쳐 HOME Alloy와 Prometheus로
가고, 최종 결과는 실행 뒤 DEV TimescaleDB의 `perf_db`에 적재한다.

##### Authority

실제 실행은 `RUN-0064`의 대상·자원·정리 사전 점검과 별도 승인을 따른다. 부하 발생기에는 관리 PostgreSQL·관리 secret을 전달하지 않고 승인된 참조만 쓴다.

#### Procedure

##### Steps

###### 실행 전 입력
<!-- core-payload-level:4 -->

- 대상 소유자와 `@buenhyden`이 정확한 origin/port, 허용 네트워크,
  users/rate/duration, CPU·메모리·디스크, 중단 SLI를 승인한다. 공개 API,
  관리자 endpoint, 실제 사용자 계정은 대상에서 제외한다.
- `project_id`, `run_id`, `attempt`, scenario/fixture revision과 hash,
  image, mock mode, 임계값, 읽기 전용 scenario 경로와 새 결과 경로를 기록한다.
  URL redirect가 승인된 origin 밖으로 나가지 않게 한다.
- 관리 PostgreSQL·관리 secret을 부하 발생기에 전달하지 않는다. 키는
  승인된 참조만 사용하며 원본에 query/token/cookie/PII를 기록하지 않는다.

###### 결과와 판정
<!-- core-payload-level:4 -->

k6의 check만으로 실패 종료를 보장하지 않으므로 threshold와 종료 코드를
함께 읽는다. HTTP 202는 접수만 뜻한다. 비동기 완료 상태·최종 조회·권한·
저장을 시나리오에서 별도로 확인한다. 예상한 429/503과 실제 실패, 대상
포화와 발생기 포화, dropped iteration과 수집기 drop도 분리한다.

실행별 manifest·원본·summary·exit metadata·checksum이 완결된 뒤
`perf_db`로 적재한다. 동일 checksum 재적재는 멱등 처리하고 같은
`run_id`/`attempt`의 다른 파일은 충돌로 처리한다. 실행 상태, 시험 판정,
증거 완전성, 적재 상태는 서로 다른 필드다. p95/p99 값을 평균해 전체
백분위수를 만들지 않는다. 원본과 보고서는 제한된 객체 범위에 보관하고
DB에는 정규화 결과와 객체 참조를 둔다. 실제 bucket, secret, 보존 기간은
프로젝트별 승인 계약이 정한다.

###### 구현 계약과 연결 경계
<!-- core-payload-level:4 -->

[k6 runner 계약](../../../../infra/11-quality/k6/README.md)은 승인된 exact-path
경계와 native 원본의 크기·파일 신원·단위·태그 검사를 소유한다. v2 실행은
request-level 원본이 없거나 잘리면 증거를 incomplete로 처리하며 적재를 거절한다.
객체 upload/restore는 프로젝트별로 승인된 endpoint·bucket/prefix·quota 계약과
SHA256 대조가 필요하다. 실제 SeaweedFS 호환성·writer 발급은 별도 인수 대상이다.

[Locust LAB](../../../../labs/locust/README.md)은 client별 request-event/timeout 계약을
소유한다. 합성 HttpUser.requests 실행은 counter·ms histogram·master CSV를
대조하며 SDK exporter 전달을 대신 증명하지 않는다. 실행 도구는 신뢰 가능한
Docker 경로와 빈 임시 HOME/config를 사용하고 결과 파일과 정리 범위를 제한한다.

[Grafana 결과 조회 계약](../../../../infra/06-observability/grafana/README.md)은
별도 승인 reader의 project/run/attempt 조회와 opt-in datasource를 소유한다.
Alloy의 합성 delta/cumulative·중복·drop/retry·restart 검증은 HOME 반영이나
재시작을 넘는 메트릭 영속성 증거가 아니다. 실제 reader·bucket·부하 대상이
선정되기 전에는 소스 계약만 소비하며 자동 연결·배포하지 않는다.

##### Expected Results

- 원격 PR public `changed` 검사 ([quality policy](../../../00.workspace/04.quality/validation-routing.md#canonical-delivery-phase-matrix))는 변경 경로의
  소스·문서 회귀를 검사한다. 통과해도 실행 대상의 준비 상태는 증명하지 않는다.
- root `--profile '*'` 렌더에 Locust가 없고, 독립 `labs/locust/docker-compose.yml`의
  master/worker closure가 별도 프로젝트·네트워크·볼륨을 사용하는지 본다.
- 실제 실행은 `RUN-0064`의 대상·자원·정리 사전 점검과 별도 승인을 따른다.

#### Troubleshooting

##### Symptoms

- WireMock 기능 모드의 journal·reset과 부하 모드의 journal 비활성화를
  구분한다. 무저널 모드에서 `GET /__admin/requests`의 HTTP 500은 빈 저널의
  증거가 아니며, 호출 횟수 판정에 사용하지 않는다. admin API는 인증이
  없으므로 호스트 공개와 내부 peer 접근을 제한한다.
- 부하 중단과 대상 회복 판단은 [RUN-0064](../../03.runbooks/12.testing-and-quality/0064-performance-testing.md)를 따른다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

[RUN-0064](../../03.runbooks/12.testing-and-quality/0064-performance-testing.md)는 부하 중단과 대상
회복 판단을 소유한다. SPEC-0203(삭제됨, 버전 이력)이 기록한 소스·합성 검증은 HOME 실행이나
실제 프로젝트의 성능 수치가 아니다. k6, Locust, WireMock의 세부 절차는
각 서비스 런북을 따른다.

##### Next Action

부하 중단과 대상 회복 판단은 [RUN-0064](../../03.runbooks/12.testing-and-quality/0064-performance-testing.md)를 따르고, k6, Locust, WireMock의 세부 절차는 각 서비스 런북을 따른다.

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
