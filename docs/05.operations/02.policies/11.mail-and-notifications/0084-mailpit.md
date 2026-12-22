---
title: "Mailpit Policy"
version: "1.3.1"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "POL-0084"
parent_ids:
- "REQ-0011"
created: "2026-09-19"
next_review_at: "2027-05-13"
---

# Mailpit Policy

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

Mailpit은 개발용 이메일을 캡처한다. 일부러 느슨하게 둔 SMTP 설정은 현재 DEV 분류와 loopback/internal 네트워크 경계 안에서만 허용된다.

###### Authority
<!-- core-payload-level:4 -->

- [Mailpit Guide](../../01.guides/11.mail-and-notifications/0084-mailpit.md)

- [Mailpit Compose source](../../../../infra/11-quality/mailpit/docker-compose.yml)
- [Derived Compose image projection](../../../../infra/tech-stack.versions.json)

##### Applies To

`mailpit` 서비스의 활성화, SMTP/UI 접근, 캡처된 메시지 데이터, SQLite 보존, 백업,
업그레이드, 제거를 다룬다.

###### Exclusions
<!-- core-payload-level:4 -->

없음: 이 정책 본문에는 명시된 제외 대상이 없다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0084-R1 | 항상 | 필수: `mail-dev`, `dev`, `local` profile을 사용한다 | none | none |
| POL-0084-R2 | 항상 | 금지: Mailpit을 HOME에 추가하거나 운영 메일함/전송 서비스로 표시 | none | none |
| POL-0084-R3 | 항상 | 필수: loopback host bind와 인증된 gateway 접근을 유지한다 | `scripts/hardening/check-all-hardening.sh 11-quality`(`check_11_quality`)가 Mailpit SSO 체인, loopback SMTP/UI 게시와 readyz healthcheck를 정적으로 확인 | 검사 결과 |
| POL-0084-R4 | 항상 | 금지: `ACCEPT_ANY`와 안전하지 않은 SMTP 인증 상태의 외부 공개 | none | none |
| POL-0084-R5 | 메시지 캡처 시 | 필수: 캡처된 본문·헤더·주소·첨부파일을 민감 정보로 다룬다 | none | none |
| POL-0084-R6 | 테스트 데이터 사용 시 | 필수: 가능하면 합성 데이터를 사용한다 | none | none |
| POL-0084-R7 | 메시지 보존 시 | 필수: 검토된 요구사항이 한도를 바꾸지 않는 한 설정된 최대 5000개 메시지까지만 보존한다 | none | none |
| POL-0084-R8 | 백업 시 | 필수: 실시간 HTTP export를 우선한다 | none | none |
| POL-0084-R9 | 데이터베이스 파일을 복사할 때 | 필수: Mailpit을 중지하고 SQLite 데이터베이스/WAL sidecar를 일관되게 캡처한다 | none | none |
| POL-0084-R10 | 복원 시 | 필수: 격리된 DEV 인스턴스에만 반입한다 | none | none |
| POL-0084-R11 | 복원 시 | 필수: 메시지 본문을 노출하지 않고 개수와 샘플을 검증한다 | none | none |
| POL-0084-R12 | 복원 후 승격이 필요할 때 | 필수: 승격을 승인한다 | 수동 | none |
| POL-0084-R13 | 자원 운영 | 필수: stateful 매체 템플릿을 유지한다 | none | none |
| POL-0084-R14 | 자원 운영 | 필수: 데이터베이스 크기를 모니터링한다 | none | none |
| POL-0084-R15 | 업그레이드 시 | 필수: 먼저 export한다 | none | none |
| POL-0084-R16 | 업그레이드 시 | 필수: 릴리스/저장소 변경사항을 검토한다 | 수동 | none |
| POL-0084-R17 | 업그레이드 시 | 필수: Mailpit만 재생성한다 | none | none |
| POL-0084-R18 | 업그레이드 후 | 필수: readyz, UI 접근, SMTP 캡처, 보존된 개수를 검증한다 | none | none |
| POL-0084-R19 | 제거 시 | 필수: bind 디렉터리를 삭제하기 전에 export하거나 보존된 메시지의 폐기를 명시적으로 승인받는다 | 수동 | none |
| POL-0084-R20 | 항상 | 금지: 테스트용 SMTP의 임의 인증 수락을 실제 인증으로 해석 | none | none |
| POL-0084-R21 | 항상 | 필수: `@buenhyden`이 접근 경계와 테스트 데이터 소유자를 확인한다 | 수동 | none |
| POL-0084-R22 | 항상 | 금지: 신뢰하지 않는 consumer의 연결 허용 | none | none |
| POL-0084-R23 | 항상 | 금지: 운영 메일 서버가 선정된 것으로 취급하거나 `10-communication`에 서비스를 두는 것. 이 tier는 README만 가진다 | none | none |
| POL-0084-R24 | Stalwart를 승격하려 할 때 | 필수: [LAB 승격 정책](../15.labs/0107-lab-promotion.md)을 따르고 TLS, DNS(SPF, DKIM)와 전달성 증거를 먼저 갖춘다. Stalwart는 `labs/stalwart/`의 LAB이며 relay를 거부한다 | none | none |

- **Activation:** `mail-dev`, `dev`, `local`을 사용한다. Mailpit을 HOME에 추가하거나
  운영 메일함/전송 서비스로 표시하지 않는다.
- **Access:** loopback host bind와 인증된 gateway 접근을 유지한다. UI route
  `mailpit-ui`는 `gateway-standard-chain@file,sso-errors@file,sso-auth@file`을
  쓰며, Mailpit Compose에는 SMTP relay·forwarding 설정이 없어 캡처한 메일을
  외부로 전달하지 않는다. `ACCEPT_ANY`와
  안전하지 않은 SMTP 인증 때문에 외부 공개를 금지한다.
- **Data:** 캡처된 본문, 헤더, 주소, 첨부파일은 민감 정보다. 가능하면 합성 데이터를
  사용하고, 검토된 요구사항이 그 한도를 바꾸지 않는 한 설정된 최대 5000개 메시지까지만
  보존한다.
- **Backup:** 실시간 HTTP export를 우선한다. 데이터베이스 파일을 복사하려면 Mailpit을 중지하고
  SQLite 데이터베이스/WAL sidecar를 일관되게 캡처해야 한다.
- **Restore:** 격리된 DEV 인스턴스에만 반입하고, 메시지 본문을 노출하지 않고 개수와
  샘플을 검증한 뒤 필요하면 승격을 승인한다.
- **Resources:** stateful 매체 템플릿을 유지하고 데이터베이스 크기를 모니터링한다.
  pruning/vacuum 작업은 CPU와 디스크를 소모할 수 있다.
- **Upgrade:** 먼저 export하고, 릴리스/저장소 변경사항을 검토하고, Mailpit만 재생성한
  뒤 readyz, UI 접근, SMTP 캡처, 보존된 개수를 검증한다.
- **Production mail:** 운영 메일 서버는 선정되지 않았다. 개발 메일은 호스트 밖으로 나가지 않으며,
  Stalwart 승격은 LAB 승격 정책의 TLS·DNS(SPF, DKIM)·전달성 증거를 요구한다.
- **Removal:** bind 디렉터리를 삭제하기 전에 export하거나 보존된 메시지의 폐기를 명시적으로
  승인받는다. 컨테이너를 중지/제거해도 데이터는 제거되지 않는다.

###### 접근 경계의 의미
<!-- core-payload-level:4 -->

gateway 경로만 SSO를 거친다. 직접 loopback UI와 연결된 네트워크의 peer listener에는
동등한 네이티브 UI 인증이 선언되지 않았다. 테스트용 SMTP의 임의 인증 수락을
실제 인증으로 해석하지 않는다. 책임자 `@buenhyden`은 이 경계와 테스트 데이터
소유자를 확인해야 하며 신뢰하지 않는 consumer의 연결을 허용해서는 안 된다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

외부 노출, SMTP relay/forwarding, 실제 메일, 완화된 보존 요구는 별도의 보안 및 데이터
승인이 필요하다. 일상적인 예외로는 승인할 수 없다.

###### Approval and Review
<!-- core-payload-level:4 -->

포트, 인증, 보존, 데이터베이스 경로, 프로필, 이미지가 변경될 때 검토한다.

#### Enforcement

##### Mechanisms

정적 검사는 메일 캡처나 restore를 증명하지 않는다. 런타임 증거에는 메시지 내용을 남기지 않고
합성 식별자/개수와 최종 상태만 기록해야 한다.

##### Limits

다음 규칙은 정책이 이름 있는 자동 검사를 연결하지 않았다.

- 이름 있는 검사 없음(활성화): `POL-0084-R1`, `POL-0084-R2`
- 이름 있는 검사 없음(접근): `POL-0084-R4`
- 정적 검사만(접근): `POL-0084-R3`은 `check_11_quality`가 Mailpit SSO 체인, loopback SMTP/UI 게시와 readyz를 파일 수준에서 확인할 뿐 실제 접근 거부나 로그인 성공을 증명하지 않는다.
- 이름 있는 검사 없음(데이터): `POL-0084-R5`, `POL-0084-R6`, `POL-0084-R7`
- 이름 있는 검사 없음(백업): `POL-0084-R8`, `POL-0084-R9`
- 이름 있는 검사 없음(복원): `POL-0084-R10`, `POL-0084-R11`
- 이름 있는 검사 없음(자원): `POL-0084-R13`, `POL-0084-R14`
- 이름 있는 검사 없음(업그레이드): `POL-0084-R15`, `POL-0084-R17`, `POL-0084-R18`
- 이름 있는 검사 없음(접근 경계): `POL-0084-R20`, `POL-0084-R22`
- 수동 검토·승인에 의존(복원): `POL-0084-R12`
- 수동 검토·승인에 의존(업그레이드): `POL-0084-R16`
- 수동 검토·승인에 의존(제거): `POL-0084-R19`
- 수동 검토·승인에 의존(접근 경계): `POL-0084-R21`
- 정책이 스스로 밝힌 한계: 정적 검사는 메일 캡처나 restore를 증명하지 않으며 런타임 증거는 메시지 내용 없이 합성 식별자/개수와 최종 상태만 남긴다.
- gateway 경로만 SSO를 거치며 직접 loopback UI와 연결된 네트워크의 peer listener에는 동등한 네이티브 UI 인증이 선언되지 않았다.

#### Ownership

##### Owner

책임 소유자는 frontmatter `owner`인 **@buenhyden**이다.

##### Review Triggers

- [Guide](../../01.guides/11.mail-and-notifications/0084-mailpit.md) (`GDE-0084`)
- [Runbook](../../03.runbooks/11.mail-and-notifications/0084-mailpit.md) (`RUN-0084`)

- [Mailpit storage](https://mailpit.axllent.org/docs/configuration/email-storage/)
- [Mailpit runtime options](https://mailpit.axllent.org/docs/configuration/runtime-options/)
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
