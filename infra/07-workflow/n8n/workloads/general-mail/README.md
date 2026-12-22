---
title: "일반 이메일 발송 계약"
version: "1.2.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
---

# 일반 이메일 발송 계약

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

#### Service

##### Purpose

연구 보고서가 아닌 일반 이메일(E-EMAIL)의 제출·인가·중복 방지·계정 한도·결과 기록을 PostgreSQL 함수로 강제합니다. 소유자 결정 DEC-17(2026-12-11)에 따라 사전 등록한 생산자·목적·수신처·발신 프로필·템플릿 조합만 자동 발송하고, 그 밖의 요청은 정확한 payload hash에 결속된 건별 승인이 있어야 접수합니다. 연구 보고서 발송(`research-mail`)과 같은 SMTP 계정을 쓰지만 인가 경계와 원장은 분리합니다.

###### Scope
<!-- core-payload-level:4 -->

1단계는 SQL 계약과 격리 시험입니다. 2단계 소스(v20)는 템플릿 일치 검사, 시간대와 무관한 payload hash, 비활성 n8n 발송 workflow입니다. 2026-12-12부터 운영 중입니다. 2026-12-22 읽기 전용 조회로 확인한 상태는 아래 Usage의 Selected Start에 적습니다.

###### Structure
<!-- core-payload-level:4 -->

- [ledger.sql](ledger.sql): `general_mail` schema의 수신처·발신 프로필·계정 예산·등록 조합·승인·요청 표와 `submit`·`claim`·`record` 함수, 템플릿 표와 `render` 함수입니다. `research-mail/ledger.sql` 다음에 적용합니다.
- [generate_flow.py](generate_flow.py): 발송 workflow 생성기입니다. JSON은 직접 고치지 않고 이 파일을 고친 뒤 다시 생성합니다.
- [general-mail-send.json](general-mail-send.json): 생성된 발송 workflow(6 node, `active:false`, credential 없음)입니다. 10분마다 `claim(실행 ID)`로 한 건을 가져와 Send Email(텍스트 본문, 단일 수신자, 인증서 검증 유지)로 보내고 `record`에 `sent`·`deferred`·`failed`·`unknown`을 남깁니다. 실행 제한은 300초이며 timeout이나 불명확한 응답은 `unknown`으로 남기고 자동 재발송하거나 Telegram으로 넘기지 않습니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `general_mail.submit(...)` | 허용된 생산자(n8n 하위 workflow 등) | 이 원장 | 서버가 정규 payload hash를 계산합니다. 등록 조합은 제목·본문이 등록 템플릿 판본을 허용 변수(`p_vars`)로 렌더한 결과와 같아야 `accepted`이고(제목·본문을 NULL로 주면 서버가 렌더), 아니면 같은 hash의 유효 승인이 있어야 `accepted` | `needs_approval`, `template_mismatch`, `idempotency_conflict`, `invalid_subject`, `invalid_body`, `expired`, `recipient_not_allowed`, `sender_not_allowed` |
| `general_mail.claim(generation)` | 2단계 발송 workflow | SMTP 발송 | 계정별 advisory lock 아래 이동 24시간 예산 안에서 가장 오래된 기한 도래 요청 하나를 `sending`으로 바꾸고 그 실행에만 주소를 돌려준다 | 예산 `max_messages`가 NULL이거나 초과면 아무것도 돌려주지 않는다 |
| `general_mail.record(...)` | 2단계 발송 workflow | 이 원장 | 그 요청을 `sending`으로 바꾼 실행 세대만 `sent`(SMTP 영수증 hash 필수)·`deferred`·`failed`·`unknown`을 기록한다 | 다른 세대의 늦은 응답은 바꾸지 않는다; `unknown`은 자동 재발송하지 않는다; 600초 넘게 `sending`인 요청은 다음 `claim`이 `unknown`(`execution_timeout`)으로 닫는다 |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

멱등키는 생산자별로 유일하며, 같은 키와 같은 payload는 원래 요청을, 다른 payload는 충돌을 돌려줍니다. payload hash는 생산자·목적·수신처 참조·발신 프로필·템플릿 ID와 판본·제목·본문·예약·만료 시각과 옵션(현재 비어 있음)을 포함합니다. 예약·만료 시각은 UTC 문자열로 넣어 세션 TimeZone이 달라도 hash가 같습니다(v20 이전 hash와는 다르지만 운영 적용 전이라 호환할 기존 행이 없습니다). 계정 예산은 같은 From 주소의 일반 요청과 연구 Email 발송 중 `sending`·`sent`·`unknown`을 함께 셉니다.

###### Security Boundary
<!-- core-payload-level:4 -->

입력은 SMTP host·포트·자격·From 주소·파일 경로를 지정할 수 없습니다. 실제 주소는 `recipient`·`sender_profile` 표에만 있고 요청 원장·로그·지표에 복제하지 않습니다. 제목의 줄바꿈과 100,000바이트를 넘는 본문은 거부합니다. CC/BCC·첨부는 지원하지 않습니다. 함수는 소유자 권한(`SECURITY DEFINER`, 고정 `search_path`)으로 실행되고 표와 함수의 PUBLIC 권한은 회수합니다. 적용 시 생산자 role에는 `submit`만, 발송 role에는 `claim`·`record`만 EXECUTE를 주며, 생산자는 인자가 아니라 `producer_role`에 등록된 세션 role로 확인합니다(다르면 `producer_not_allowed`). 템플릿 행은 소유자만 쓰고, 승인·등록·수신처·예산은 소유자나 승인자 role만 씁니다.

#### Usage

##### Prerequisites

운영 적용 전에 소유자가 계정 예산(`account_budget.max_messages`), 수신처, 발신 프로필, 등록 조합을 정합니다. 예산 행이 없으면 소유자 기본값(이동 86,400초 50건)을, `max_messages`가 NULL이면 발송 중지를 뜻합니다(v20 E-EMAIL 2단계). 연구 Email의 `Mark Sending`도 `general_mail.admit_research`로 같은 계정 잠금과 예산을 거치므로, 두 경로가 마지막 한 자리를 함께 가져가지 못합니다. 적용 시 연구 Email 발송 role에는 schema USAGE와 `admit_research` EXECUTE만 줍니다. 소유자 결정(2026-12-11): 계정 한도는 연구·일반 메일을 합쳐 이동 24시간 50건이고, 자동 발송은 소유자 본인 주소(연구 메일 수신처)에 대한 `n8n-ops`의 `ops-notice` 템플릿 1판만입니다. 주소는 Git 밖에서 운영 DB에 입력합니다.

##### Selected Start

운영 DB에 적용되어 있습니다(2026-12-22 읽기 전용 조회). 원장은 `research_mail` DB에 있고, 발송 workflow `General Mail: Send`가 활성이며, 계정 한도는 이동 24시간 50건이고, 등록 조합은 `n8n-ops`의 `ops-notice` 1판 하나, 실제 발송은 2026-12-12의 `sent` 한 건입니다. 생산자 `n8n-ops`와 발송 workflow는 같은 DB role `research_mail`을 씁니다. 위 Security Boundary의 생산자·발송 role 분리는 적용되어 있지 않습니다.

새 환경에 다시 적용할 때의 순서: 운영 DB에 이 SQL 적용과 role별 권한 부여, `general-mail-send` 비활성 import 뒤 연구 Email과 같은 SMTP credential과 발송 role의 Postgres credential 연결, 수신처·발신 프로필(`main`)·템플릿(`ops-notice` 1판)·등록 조합(`n8n-ops`) 행 입력, 승인된 실제 발송 한 건과 그 영수증 확인, 그 뒤 활성화입니다.

#### Checks

##### Readiness

`tests/validation/test_n8n_general_mail.py`: 계약 문자열 검사와, `HYHOME_INTEGRATION=1`에서 격리 PostgreSQL로 등록·중복·충돌·승인·변조·제목 주입·만료·예산·세대·결과 불명·동시 claim 경합, 템플릿 불일치 거부, 두 TimeZone의 같은 hash, 중단된 발송의 `unknown` 처리, 시험 파일이 고정한 n8n 이미지로의 비활성 import를 검증합니다. 생성기 출력과 커밋된 JSON의 일치, 발송 분류 규칙은 통합 없이도 검사합니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [n8n 독립 워크로드](../README.md)
- [연구 메일](../research-mail/README.md)

###### Observability and Recovery
<!-- core-payload-level:4 -->

요청 상태별 수·최대 대기·계정 예산 사용량의 조회 계약은 D-OBS에 넘깁니다. `unknown`은 사람이 SMTP 쪽 증거로 대사합니다.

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
