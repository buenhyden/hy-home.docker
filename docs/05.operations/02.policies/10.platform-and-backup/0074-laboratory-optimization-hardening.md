---
title: "Admin and Experiment Tools Hardening Operations Policy"
version: "2.2.0"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "POL-0074"
parent_ids:
- "REQ-0012"
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Admin and Experiment Tools Hardening Operations Policy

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

이 문서는 여러 tier의 관리·실험 기능 최적화/하드닝 운영 정책을 정의한다. 관리 UI 보안 경계, 실험성 서비스 운영 통제, 카탈로그 확장 승인 게이트를 명문화한다.

###### Authority
<!-- core-payload-level:4 -->

- 상위 문서: [LAB Promotion Policy](../../02.policies/15.labs/0107-lab-promotion.md)

- 실행 버전의 원본은 Compose/Dockerfile 선언이며, [파생 버전 목록](../../../../infra/tech-stack.versions.json)은 변경 누락 검증에 사용한다.

##### Applies To

- 각 패키지의 `docker-compose.yml`: `infra/04-data/redisinsight/`, `infra/06-observability/dozzle/`, `labs/open-notebook/`, `infra/08-ai/mlflow/`; JupyterLab LAB은 `labs/jupyterlab/docker-compose.yml`과 `labs/jupyterlab/`(SPEC-0262)
- `.env.example` (`ADMIN_UI_ALLOWED_CIDRS`)
- `scripts/hardening/check-all-hardening.sh 04-data 06-observability 08-ai 12-analytics`

- **Systems**: dozzle, redisinsight, mlflow, JupyterLab LAB, Open Notebook LAB(`open_notebook`, `surrealdb`; 2026-12-05 HOME에서 이전)
- **Environments**: 단일 HOME/DEV 호스트의 관리 환경(별도 stage·production 환경은 없다)

###### Exclusions
<!-- core-payload-level:4 -->

없음: 이 정책 본문에는 명시된 제외 대상이 없다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0074-R1 | 항상 | 필수: 라우터는 해당 서비스 정책의 gateway·IP allowlist·인증 통제를 적용한다 | none | none |
| POL-0074-R2 | 항상 | 필수: Dozzle의 native OIDC와 Open Notebook LAB의 gateway route 없음·앱 비밀번호 경계를 유지한다 | none | none |
| POL-0074-R3 | 항상 | 필수: 모든 compose는 root 선언된 network context에 합류하는 service network block을 유지한다 | none | none |
| POL-0074-R4 | 항상 | 금지: dashboard direct host `ports` 노출 | none | none |
| POL-0074-R5 | 항상 | 필수: dozzle docker socket은 read-only로 유지한다 | none | none |
| POL-0074-R6 | 항상 | 필수: Open Notebook LAB은 gateway route 없이 UI·API를 `LAB_HOST_BIND_IP`에만 게시하고 앱 비밀번호 경계를 유지한다 | none | none |
| POL-0074-R7 | 항상 | 필수: Open Notebook LAB credential은 `secrets/labs/open-notebook/`의 LAB secret 사본 file로만 주입한다 | none | none |
| POL-0074-R8 | 항상 | 필수: Open Notebook LAB UI·API의 LAB bind 주소 게시와 SurrealDB의 호스트 게시 없음을 현재 경계로 기록한다 | none | none |
| POL-0074-R9 | production-like promotion 전 | 필수: direct exposure review를 수행한다 | 수동 | none |
| POL-0074-R10 | 관리·실험 기능 변경 시 | 필수: `bash scripts/hardening/check-all-hardening.sh 04-data 06-observability 08-ai 12-analytics` 및 CI `infrastructure-hardening`을 통과한다 | `bash scripts/hardening/check-all-hardening.sh 04-data 06-observability 08-ai 12-analytics` / CI `infrastructure-hardening` | none |
| POL-0074-R11 | 항상 | 필수: optimization-hardening 문서(PRD~Procedure)와 README 인덱스를 동기화한다 | none | none |
| POL-0074-R12 | 항상 | 허용: 카탈로그 확장 항목을 단계적으로 도입하는 정책/절차/문서 작업 | 수동 | none |
| POL-0074-R13 | 항상 | 금지: 무승인 allowlist 완화 | 수동 | none |
| POL-0074-R14 | 항상 | 금지: 인증 우회 direct 노출 복원 | 수동 | none |
| POL-0074-R15 | 항상 | 금지: 감사 기준 없이 운영 캐시 직접 수정 | 수동 | none |
| POL-0074-R16 | dashboard 카탈로그 항목 도입 시 | 필수: 실험성 dashboard 접근 만료 정책(자동 종료 기준) 문서화, 운영 예외 허용 시간/범위 명시 | none | none |
| POL-0074-R17 | dozzle 카탈로그 항목 도입 시 | 필수: 로그 열람 범위 제한 규칙(프로덕션 로그 차단 포함) 문서화, 로그 접근 감시/감사 방식 정의 | none | none |
| POL-0074-R18 | redisinsight 카탈로그 항목 도입 시 | 필수: 최소권한 접근정책 문서화, 운영 캐시 직접 수정 금지와 감사로그 절차 정의 | none | none |
| POL-0074-R19 | open-notebook 카탈로그 항목 도입 시 | 필수: notebook data retention/expiration 기준 문서화, API/SurrealDB host-bound port 노출 필요성/방화벽/접근 경계 evidence 기록 | none | none |
| POL-0074-R20 | 항상 | 필수: 도구별 관리 경계를 따로 둔다(Dozzle: allowlist+native OIDC, RedisInsight: allowlist+ForwardAuth, MLflow browser: ForwardAuth, Open Notebook LAB: route 없음+앱 비밀번호) | none | none |
| POL-0074-R21 | 항상 | 금지: Dozzle의 read-only socket을 Docker API 읽기 범위 제한으로, MLflow browser ForwardAuth를 직접 SDK 접근 인증으로 취급한다 | none | none |
| POL-0074-R22 | 항상 | 필수: RedisInsight metadata와 대상 엔진 data를 분리하고 대상 data의 백업·복구는 대상 엔진이 소유한다 | none | none |
| POL-0074-R23 | 항상 | 금지: 옛 Laboratory 통합 계층을 복원하거나, host·운영 daemon을 공유하는 LAB을 agent sandbox로 쓰거나, agent 요구만으로 LAB을 만든다 | none | none |

- **Required**:
  - 라우터는 해당 서비스 정책의 gateway·IP allowlist·인증 통제를 적용한다. Dozzle의 native OIDC와 Open Notebook LAB의 gateway route 없음·앱 비밀번호 경계를 유지한다.
  - 모든 compose는 root 선언된 network context에 합류하는 service network block을 유지한다.
  - dashboard direct host `ports` 노출을 금지한다.
  - dozzle docker socket은 read-only로 유지한다.
  - Open Notebook LAB은 gateway route 없이 UI·API를 `LAB_HOST_BIND_IP`에만 게시하고 앱 비밀번호 경계를 유지하며, credential은 LAB secret 사본 file로만 주입한다.
  - Open Notebook LAB UI·API의 LAB bind 주소 게시와 SurrealDB의 호스트 게시 없음은 현재 경계로 기록하되, production-like promotion 전 direct exposure review를 수행해야 한다.
  - 관리·실험 기능 변경은 `check-all-hardening.sh 04-data 06-observability 08-ai 12-analytics` 및 CI `infrastructure-hardening` 통과가 필수다.
  - optimization-hardening 문서(PRD~Procedure)와 README 인덱스를 동기화한다.
- **Allowed**:
  - 카탈로그 확장 항목을 단계적으로 도입하는 정책/절차/문서 작업
- **Disallowed**:
  - 무승인 allowlist 완화
  - 인증 우회 direct 노출 복원
  - 감사 기준 없이 운영 캐시 직접 수정

###### 도구별 관리 경계
<!-- core-payload-level:4 -->

관리 UI마다 경계가 다르며 같은 값을 문서마다 반복하지 않는다. 이 정책은 경계를, Guide는 흐름 설명을,
Runbook은 점검·복구 절차를 소유한다. Dozzle은 allowlist와 native OIDC를 쓰고, read-only Docker socket은
Docker API 읽기 범위를 줄이지 않는다. RedisInsight는 allowlist와 ForwardAuth를 쓰며 `/data`의 연결·설정
metadata만 소유하고 대상 data의 백업·복구는 대상 엔진이 맡는다. MLflow browser route는 ForwardAuth를
쓰지만 선언된 network의 직접 SDK 접근은 같은 인증을 갖지 않는다. Open Notebook과 SurrealDB는 독립
LAB이다. 옛 Laboratory 통합 계층은 복원하지 않고, host·운영 daemon을 공유하는 LAB을 agent sandbox로
쓰지 않으며, agent 요구만으로 LAB을 만들지 않는다.

###### Catalog Expansion Approval Gates
<!-- core-payload-level:4 -->

- **dashboard 승인 조건**:
  - 실험성 dashboard 접근 만료 정책(자동 종료 기준) 문서화
  - 운영 예외 허용 시간/범위 명시
- **dozzle 승인 조건**:
  - 로그 열람 범위 제한 규칙(프로덕션 로그 차단 포함) 문서화
  - 로그 접근 감시/감사 방식 정의
- **redisinsight 승인 조건**:
  - 최소권한 접근정책 문서화
  - 운영 캐시 직접 수정 금지 + 감사로그 절차 정의
- **open-notebook 승인 조건**:
  - notebook data retention/expiration 기준 문서화
  - API/SurrealDB host-bound port 노출 필요성, 방화벽, 접근 경계 evidence 기록

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

- 장애 대응 시 일시 완화는 승인 기록과 종료 조건이 필수다.
- 예외 종료 후 동일 릴리스 내 기준선 복구 및 재검증을 수행한다.

###### Approval and Review
<!-- core-payload-level:4 -->

- 월 1회 정기 검토
- allowlist/권한/노출 정책 변경 시 수시 검토

#### Enforcement

##### Mechanisms

- `HYHOME_COMPOSE_PROFILES=admin bash scripts/validation/validate-docker-compose.sh`와 `python3 scripts/operations/lab.py check open-notebook`
- `bash scripts/hardening/check-all-hardening.sh 04-data 06-observability 08-ai 12-analytics`
- `bash scripts/validation/check-template-security-baseline.sh`
- `python3 scripts/validation/check-document-links.py --mode traceability`

##### Limits

정책은 compose 검증, hardening 검사, template baseline, traceability 검사를 나열하지만 아래 규칙은 규칙과 직접 연결된 검사가 없거나 수동에 의존한다.

- 라우팅·노출: 수동 검토/승인에 의존: `POL-0074-R9` / 지정된 검사 없음: `POL-0074-R1`, `POL-0074-R2`, `POL-0074-R3`, `POL-0074-R4`, `POL-0074-R5`, `POL-0074-R6`, `POL-0074-R7`, `POL-0074-R8`
- 문서 동기화: 지정된 검사 없음: `POL-0074-R11`
- 허용/금지: 수동 검토/승인에 의존: `POL-0074-R12`, `POL-0074-R13`, `POL-0074-R14`, `POL-0074-R15`
- 확장 승인 조건: 지정된 검사 없음: `POL-0074-R16`, `POL-0074-R17`, `POL-0074-R18`, `POL-0074-R19`
- 도구별 경계: 지정된 검사 없음: `POL-0074-R20`, `POL-0074-R21`, `POL-0074-R22`, `POL-0074-R23`
- Catalog Expansion Approval Gates(만료 정책, 로그 열람 범위, 최소권한, retention 기준)는 문서화 조건이며 점검하는 검사가 지정되어 있지 않다.
- Open Notebook LAB UI·API/SurrealDB 노출은 현재 경계로 기록되며 production-like promotion 전 direct exposure review가 필요하다.
- 월 1회 정기 검토는 자동 점검이 없다.

#### Ownership

##### Owner

책임 소유자는 frontmatter `owner`인 **@buenhyden**이다.

##### Review Triggers

- 동일 주제 문서: [Guide](../../01.guides/10.platform-and-backup/0074-laboratory-optimization-hardening.md) (`GDE-0074`), [Runbook](../../03.runbooks/10.platform-and-backup/0074-laboratory-optimization-hardening.md) (`RUN-0074`)

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/10.platform-and-backup/0074-laboratory-optimization-hardening.md)
- [Recovery runbook](../../03.runbooks/10.platform-and-backup/0074-laboratory-optimization-hardening.md)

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
