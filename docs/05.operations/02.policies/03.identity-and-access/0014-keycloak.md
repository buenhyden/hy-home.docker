---
title: "02-Auth Keycloak Operations Policy"
version: "2.1.0"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "POL-0014"
parent_ids:
- "REQ-0002"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# 02-Auth Keycloak Operations Policy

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

이 문서는 `02-auth` Keycloak 운영 정책을 정의한다. DB/관리자 시크릿 처리, readiness 검증, 변경 통제 기준을 명시한다.

###### Authority
<!-- core-payload-level:4 -->

- Current owner: 이 정책이 `02-auth` 운영 규칙을 소유한다. Native OIDC와 ForwardAuth 선택은 [POL-0079](0079-application-auth-integration.md)가 소유한다.

##### Applies To

- `infra/02-auth/keycloak/docker-compose.yml`
- Keycloak secret injection and healthcheck contract
- Realm/client 운영 변경 승인 정책

- **Systems**: Keycloak (Quarkus)
- **Environments**: Local, Dev, Stage, Production-like

###### Exclusions
<!-- core-payload-level:4 -->

OAuth2 Proxy ForwardAuth는 [POL-0015](0015-oauth2-proxy.md)가 다룬다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0014-R1 | 항상 | 필수: `check-all-hardening.sh 02-auth` 실패 0건을 유지한다 | `bash scripts/hardening/check-all-hardening.sh 02-auth` | none |
| POL-0014-R2 | readiness 실패 지속/로그인 실패 급증/realm 설정 오류 시 | 필수: 런북 절차를 수행한다 | none | none |
| POL-0014-R3 | Keycloak 서비스 | 필수: `template-infra-high`를 사용한다 | none | none |
| POL-0014-R4 | DB 비밀 | 필수: `/run/secrets/keycloak_db_password`에서 읽어 환경 변수로 주입한다 | none | none |
| POL-0014-R5 | Admin 비밀 | 필수: `KEYCLOAK_ADMIN_PASSWORD_FILE`이 가리키는 파일(기본 `/run/secrets/keycloak_admin_password`/OpenBao 소비 시 `/run/openbao/auth` 아래 Agent 출력)에서 읽어 환경 변수로 주입한다 | none | none |
| POL-0014-R6 | readiness healthcheck | 필수: `/health/ready` healthcheck를 유지한다 | none | none |
| POL-0014-R7 | 디버그 출력 | 금지: 시크릿 길이/값 등 민감한 디버그 출력 | none | none |
| POL-0014-R8 | 기동 안정화 | 허용: healthcheck 타이밍 조정 | none | none |
| POL-0014-R9 | 운영 승인 하 | 허용: realm/client 설정 변경 | 수동 | none |
| POL-0014-R10 | 시크릿 | 금지: 평문 하드코딩 | none | none |
| POL-0014-R11 | 설정 변경 | 금지: 인증 우회 목적 설정 변경 | none | none |
| POL-0014-R12 | 공통 자원 상한과 mount 적용 | 필수: [POL-0006](../01.common/0006-infrastructure-optimization-governance.md)을 적용한다 | none | none |
| POL-0014-R13 | profile/상호 배제 | 필수: [POL-0078](../01.common/0078-compose-profile-vocabulary.md)을 적용한다 | none | none |
| POL-0014-R14 | image 변경과 검토 | 필수: [POL-0086](../10.platform-and-backup/0086-dependency-version-management.md)을 적용한다 | none | none |
| POL-0014-R15 | 보존할 상태와 private credential | 필수: [POL-0021](../10.platform-and-backup/0021-backup-and-restore.md)의 접근/암호화/retention을 적용한다 | none | none |
| POL-0014-R16 | 제거 전 | 필수: 소비자와 복구 입력을 확인한다 | none | none |
| POL-0014-R17 | volume/인증서/secret 삭제 | 필수: 서비스 중지와 분리된 승인 대상으로 한다 | 수동 | none |
| POL-0014-R18 | 항상 | 필수: `mng-pg`의 Keycloak database를 권위 백업으로 취급한다 | none | none |
| POL-0014-R19 | 복구 범위 주장 | 금지: realm export만으로 사용자/세션/자격 증명/실행 중 변경의 완전한 복구를 주장한다 | none | none |
| POL-0014-R20 | 일관된 export가 필요할 때 | 필수: 공식 offline 절차에 따라 모든 Keycloak node를 중지한다 | none | none |
| POL-0014-R21 | 실행 중 export | 금지: database backup 대체물로 쓴다 | none | none |
| POL-0014-R22 | 백업 접근/관리자 password/database password/client secret | 필수: 각 secret owner가 보관한다 | none | none |
| POL-0014-R23 | 백업 접근/관리자 password/database password/client secret | 금지: 문서나 증거에 값을 복사한다 | none | none |
| POL-0014-R24 | upgrade 전 | 필수: 복구 가능한 database backup을 확인한다 | none | none |
| POL-0014-R25 | upgrade 전 | 필수: 격리 복제본에서 migration과 대표 OIDC 흐름을 검증한다 | none | none |
| POL-0014-R26 | rollback | 필수: 이전 image와 이전 database를 함께 갖춘다 | none | none |
| POL-0014-R27 | Keycloak 템플릿 변경 | 금지: stateful 특성과 현재 resource 기준선을 검토하지 않고 readonly 템플릿으로 강제 전환한다 | none | none |

- **필수**:
  - `check-all-hardening.sh 02-auth` 실패 0건을 유지해야 한다.
  - readiness 실패 지속, 로그인 실패 급증, realm 설정 오류 시 런북 절차를 수행해야 한다.
  - Keycloak은 `template-infra-high`를 사용한다. Keycloak은 상태를 `mng-pg`에 두는 stateful 서비스이고
    현재 resource 기준선이 이 템플릿에 맞춰져 있으므로 readonly 템플릿으로 강제 전환하지 않는다.
  - DB 비밀은 `/run/secrets/keycloak_db_password`에서, Admin 비밀은 `KEYCLOAK_ADMIN_PASSWORD_FILE`이 가리키는 파일(기본 `/run/secrets/keycloak_admin_password`, OpenBao 소비 시 `/run/openbao/auth` 아래 Agent 출력)에서 읽어 환경 변수로 주입한다.
  - readiness healthcheck(`/health/ready`)를 유지한다.
  - 시크릿 길이/값 등 민감한 디버그 출력은 금지한다.
- **허용**:
  - 기동 안정화를 위한 healthcheck 타이밍 조정
  - 운영 승인 하의 realm/client 설정 변경
- **금지**:
  - 시크릿 평문 하드코딩
  - 인증 우회 목적 설정 변경

###### Shared controls and accountability
<!-- core-payload-level:4 -->

공통 자원 상한과
mount 적용은 [POL-0006](../01.common/0006-infrastructure-optimization-governance.md), profile·
상호 배제는 [POL-0078](../01.common/0078-compose-profile-vocabulary.md), image 변경과 검토는
[POL-0086](../10.platform-and-backup/0086-dependency-version-management.md)을 적용한다. 보존할 상태와 private credential은 [POL-0021](../10.platform-and-backup/0021-backup-and-restore.md)의
접근·암호화·retention을 적용한다. 제거 전에 소비자와 복구 입력을 확인하고,
volume·인증서·secret 삭제는 서비스 중지와 분리된 승인 대상으로 한다.

###### Backup and Upgrade Controls
<!-- core-payload-level:4 -->

- `mng-pg`의 Keycloak database를 권위 백업으로 취급한다. realm export만으로
  사용자, 세션, 자격 증명, 실행 중 변경의 완전한 복구를 주장하지 않는다.
- 일관된 export가 필요하면 공식 offline 절차에 따라 모든 Keycloak node를
  중지한다. 실행 중 export를 database backup 대체물로 쓰지 않는다.
- 백업 접근, 관리자 password, database password, client secret은 각 secret
  owner가 보관하며 문서나 증거에 값을 복사하지 않는다.
- upgrade 전에 복구 가능한 database backup을 확인하고 격리 복제본에서 migration과
  대표 OIDC 흐름을 검증한다. rollback에는 이전 image와 이전 database가 함께 필요하다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

- 긴급 장애 대응 시 임시 설정 변경은 가능하나, 동일 작업 윈도우 내 원복 계획과 변경 기록을 남겨야 한다.

###### Approval and Review
<!-- core-payload-level:4 -->

- 월 1회 정기 점검
- Keycloak 버전/realm 정책 변경 시 수시 점검

- OOM·반복 재시작·인증 실패 증가 또는 이미지·노출·mount 변경 시 정기 주기를 기다리지 않고 검토한다.

#### Enforcement

##### Mechanisms

- `bash scripts/hardening/check-all-hardening.sh 02-auth`
- `HYHOME_COMPOSE_PROFILES=auth bash scripts/validation/validate-docker-compose.sh`
- `HYHOME_COMPOSE_PROFILES=core bash scripts/validation/validate-docker-compose.sh`

##### Limits

이 정책은 아래 규칙에 대해 명명된 자동 검사를 연결하지 않거나 수동 검토에 맡긴다.

- hardening/대응: 명명된 검사 없음 R2 (`POL-0014-` 접두)
- 서비스 구성: 명명된 검사 없음 R3~R7 (`POL-0014-` 접두)
- 허용/금지: 명명된 검사 없음 R8, R10, R11; 수동 검토 R9 (`POL-0014-` 접두)
- 공통 통제: 명명된 검사 없음 R12~R16; 수동 검토 R17 (`POL-0014-` 접두)
- 백업/업그레이드: 명명된 검사 없음 R18~R26 (`POL-0014-` 접두)
- 템플릿: 명명된 검사 없음 R27 (`POL-0014-` 접두)
- 명명된 검사는 hardening 점검과 `auth`/`core` profile 정적 렌더링뿐이다.

#### Ownership

##### Owner

운영 책임자는 @buenhyden이다. 변경·재시작·credential 작업의 대상과 영향, 승인,
종료 조건을 기록하며 예외는 위험·만료·원복 책임까지 명시한다.

##### Review Triggers

- Subject peers: [Guide](../../01.guides/03.identity-and-access/0014-keycloak.md) (`GDE-0014`), [Runbook](../../03.runbooks/03.identity-and-access/0014-keycloak.md) (`RUN-0014`)

- [Official upstream operational documentation](https://www.keycloak.org/server/containers)

- 런타임 버전은 Compose/Dockerfile 선언이 소유하며, [파생 Compose 이미지 목록](../../../../infra/tech-stack.versions.json)은 drift 검증에 사용한다.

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
