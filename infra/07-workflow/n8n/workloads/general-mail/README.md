---
title: "일반 이메일 발송 계약"
version: "1.2.8"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-27"
---

# 일반 이메일 발송 계약

## Service

### Purpose

연구 보고서가 아닌 일반 이메일(E-EMAIL)의 제출·인가·중복 방지·계정 한도·결과 기록을 PostgreSQL 함수로 강제합니다. 소유자 결정 DEC-17(2026-12-11)에 따라 사전 등록한 생산자·목적·수신처·발신 프로필·템플릿 조합만 자동 발송하고, 그 밖의 요청은 정확한 payload hash에 결속된 건별 승인이 있어야 접수합니다. 연구 보고서 발송(`research-mail`)과 같은 SMTP 계정을 쓰지만 인가 경계와 원장은 분리합니다.

#### Scope

1단계는 SQL 계약과 격리 시험입니다. 2단계 소스(v20)는 템플릿 일치 검사, 시간대와 무관한 payload hash, 비활성 n8n 발송 workflow입니다. 2026-12-12부터 운영 중입니다. 2026-12-22 읽기 전용 조회로 확인한 상태는 아래 Usage의 Selected Start에 적습니다.

#### Structure

- [ledger.sql](ledger.sql): `general_mail` schema의 수신처·발신 프로필·계정 예산·등록 조합·승인·요청 표와 `submit`·`claim`·`prepare`·`begin_send`·`record` 함수, 템플릿 표와 `render` 함수입니다. `research-mail/ledger.sql` 다음에 적용합니다.
- [generate_flow.py](generate_flow.py): 발송 workflow 생성기입니다. JSON은 직접 고치지 않고 이 파일을 고친 뒤 다시 생성합니다.
- [general-mail-send.json](general-mail-send.json): 생성된 발송 workflow(13 node, `active:false`, credential 없음)입니다. 10분마다 `prepare(실행 ID)`로 한 건을 가져와 HTML을 만들고, `begin_send`로 발송 시작을 기록한 뒤 Send Email(글자 본문과 HTML, 단일 수신자, 인증서 검증 유지)로 보내고 `record`에 `sent`·`deferred`·`failed`·`unknown`을 남깁니다. 실행 제한은 300초이며 timeout이나 불명확한 응답은 `unknown`으로 남기고 자동 재발송하거나 Telegram으로 넘기지 않습니다.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `general_mail.submit(...)` | 허용된 생산자(n8n 하위 workflow 등) | 이 원장 | 서버가 정규 payload hash를 계산합니다. 등록 조합은 제목·본문이 등록 템플릿 판본을 허용 변수(`p_vars`)로 렌더한 결과와 같아야 `accepted`이고(제목·본문을 NULL로 주면 서버가 렌더), 아니면 같은 hash의 유효 승인이 있어야 `accepted` | `needs_approval`, `template_mismatch`, `idempotency_conflict`, `invalid_subject`, `invalid_body`, `expired`, `recipient_not_allowed`, `sender_not_allowed` |
| `general_mail.claim(generation)` | 2단계 발송 workflow | SMTP 발송 | 계정별 advisory lock 아래 이동 24시간 예산 안에서 기한이 된 요청 하나(새 요청 먼저, 그다음 시도한 지 가장 오래된 요청)를 `sending`으로 바꾸고 그 실행에만 주소를 돌려준다 | 예산 `max_messages`가 NULL이거나 초과면 아무것도 돌려주지 않는다 |
| `general_mail.prepare(generation)` | 발송 workflow | 같은 실행의 `begin_send` | `claim`과 같지만 아직 발송을 시작하지 않은 것으로 표시한다 | 400초가 지나도 `begin_send`가 없으면 다음 `claim`·`prepare`가 `deferred`(`not_started`)로 돌려놓고 만료 전까지 다시 보낸다. 이 시도는 횟수에 넣지 않는다 |
| `general_mail.begin_send(request_id, generation)` | 발송 workflow | Send Email | 메일 서버에 연결하기 바로 전에 발송 시작을 기록한다 | 다른 실행의 요청이거나 이미 시작했으면 오류로 실행을 멈추고 아무것도 보내지 않는다 |
| `general_mail.mail_alert()`, `mail_alert_told(told)` | 같은 흐름의 알림 실행 | HyOptBot 채팅(`drive-missing`) | 이틀 안에 `failed`·`unknown`·`expired`가 되었거나 1시간 넘게 나가지 않은 메일을 한 메시지로 알린다. 문구는 SQL이 만들므로 task runner가 멈춰도 나간다. 제목만 싣고 본문과 주소는 싣지 않는다 | Telegram이 받지 않으면 Slack `#n8n-notification`으로 보낸다. 둘 다 실패하면 10분 뒤 다시 알린다. 응답만 잃으면 같은 알림이 두 번 올 수 있다. n8n이 멈추면 알리지 못한다 |
| `general_mail.record(...)` | 2단계 발송 workflow | 이 원장 | 그 요청을 `sending`으로 바꾼 실행 세대만 `sent`(SMTP 영수증 hash 필수)·`deferred`·`failed`·`unknown`을 기록한다 | 다른 세대의 늦은 응답은 바꾸지 않는다; `unknown`은 자동 재발송하지 않는다; 발송을 시작한 뒤 600초 넘게 `sending`인 요청은 다음 `claim`이 `unknown`(`execution_timeout`)으로 닫는다 |

#### Inputs and Outputs

HTML은 본문의 줄 모양을 따릅니다. `[확인 전]`으로 시작하면 브리핑으로 보고 다음 줄을 제목으로, `■ 이름`을 구역으로, `■ 개요`의 `- 항목: N건 (중요도 …)`을 숫자 칸으로, 그 밖의 `- 이름: 값`을 표로, `번호. [중요도] 제목`과 그 아래 세 칸 들여 쓴 `이름: 값`을 항목 카드로 만듭니다. 카드의 첫 줄이 `핵심 내용`, `가치 제안`, `조건`이면 표가 아니라 문장으로 씁니다. 상태 메일의 `이상 N건`은 띠로, `- [중요도] 글`은 표시가 붙은 목록으로 만듭니다. 배치의 근거는 [메시지 템플릿](../README.md#메시지-템플릿)에 있습니다. 그 밖의 메일은 `[이름]`을 구역으로, `-`로 시작하는 줄을 목록으로 만듭니다.

멱등키는 생산자별로 유일하며, 같은 키와 같은 payload는 원래 요청을, 다른 payload는 충돌을 돌려줍니다. payload hash는 생산자·목적·수신처 참조·발신 프로필·템플릿 ID와 판본·제목·본문·예약·만료 시각과 옵션(현재 비어 있음)을 포함합니다. 예약·만료 시각은 UTC 문자열로 넣어 세션 TimeZone이 달라도 hash가 같습니다(v20 이전 hash와는 다르지만 운영 적용 전이라 호환할 기존 행이 없습니다). 계정 예산은 같은 From 주소의 일반 요청과 연구 Email 발송 중 `sending`·`sent`·`unknown`을 함께 셉니다.

#### Security Boundary

입력은 SMTP host·포트·자격·From 주소·파일 경로를 지정할 수 없습니다. 메일은 승인된 본문 글자와, 발송 흐름이 그 글자에서 만든 HTML을 함께 보냅니다. HTML은 원장에 넣지 않습니다. 모든 글자를 이스케이프하고, 링크는 `https`이면서 사용자 정보(`@`)가 없는 주소만 만들며 버튼을 포함해 연결될 호스트나 주소를 함께 보여 줍니다. 이미지, 스크립트, 외부 글꼴은 쓰지 않습니다. HTML이 100,000바이트를 넘거나 만들지 못하면 글자를 그대로 담은 단순한 HTML로 보냅니다. 실제 주소는 `recipient`·`sender_profile` 표에만 있고 요청 원장·로그·지표에 복제하지 않습니다. 제목의 줄바꿈과 100,000바이트를 넘는 본문은 거부합니다. CC/BCC·첨부는 지원하지 않습니다. 함수는 소유자 권한(`SECURITY DEFINER`, 고정 `search_path`)으로 실행되고 표와 함수의 PUBLIC 권한은 회수합니다. 적용 시 생산자 role에는 `submit`만, 발송 role에는 `prepare`·`begin_send`·`record`·`mail_alert`·`mail_alert_told`만 EXECUTE를 주며, 생산자는 인자가 아니라 `producer_role`에 등록된 세션 role로 확인합니다(다르면 `producer_not_allowed`). 템플릿 행은 소유자만 쓰고, 승인·등록·수신처·예산은 소유자나 승인자 role만 씁니다.

## Usage

### Prerequisites

운영 적용 전에 소유자가 계정 예산(`account_budget.max_messages`), 수신처, 발신 프로필, 등록 조합을 정합니다. 예산 행이 없으면 소유자 기본값(이동 86,400초 50건)을, `max_messages`가 NULL이면 발송 중지를 뜻합니다(v20 E-EMAIL 2단계). `general_mail.admit_research`와 `account_used`는 같은 From 주소의 연구 Email 발송 원장(`research_mail.delivery_ledger`)과 계정 잠금·예산을 공유하도록 설계됐습니다(연구 보고서 발송 흐름은 2026-12-26 퇴역했으나 기존 원장·예산 호환을 위해 함수를 유지합니다). 소유자 결정(2026-12-11): 계정 한도는 연구·일반 메일을 합쳐 이동 24시간 50건이고, 자동 발송은 소유자 본인 주소(연구 메일 수신처)에 대한 `n8n-ops`의 `ops-notice` 템플릿 1판만입니다. 주소는 Git 밖에서 운영 DB에 입력합니다.

### Selected Start

운영 DB에 적용되어 있습니다(2026-12-22 읽기 전용 조회). 원장은 `research_mail` DB에 있고, 발송 workflow `General Mail: Send`가 활성이며, 계정 한도는 이동 24시간 50건이고, 등록 조합은 `n8n-ops`의 `ops-notice` 1판 하나, 실제 발송은 2026-12-12의 `sent` 한 건입니다. 생산자 `n8n-ops`와 발송 workflow는 같은 DB role `research_mail`을 씁니다. 위 Security Boundary의 생산자·발송 role 분리는 적용되어 있지 않습니다.

새 환경에 다시 적용할 때의 순서: 운영 DB에 이 SQL 적용과 role별 권한 부여, `general-mail-send` 비활성 import 뒤 연구 Email과 같은 SMTP credential과 발송 role의 Postgres credential 연결, 수신처·발신 프로필(`main`)·템플릿(`ops-notice` 1판)·등록 조합(`n8n-ops`) 행 입력, 승인된 실제 발송 한 건과 그 영수증 확인, 그 뒤 활성화입니다.

운영 중인 발송 흐름을 `prepare`·`begin_send` 판으로 바꿀 때는 SQL을 먼저 적용하고 발송 role에 새 함수의 EXECUTE를 준 다음 흐름을 교체하고, `Send Telegram`에 HyOptBot 자격을, `Send Slack`에 Slack 자격을 연결합니다. 이전 흐름은 새 SQL에서도 그대로 동작하므로 되돌릴 때는 흐름만 되돌립니다.

## Checks

### Readiness

`tests/validation/test_n8n_general_mail.py`: 계약 문자열 검사와, `HYHOME_INTEGRATION=1`에서 격리 PostgreSQL로 등록·중복·충돌·승인·변조·제목 주입·만료·예산·세대·결과 불명·동시 claim 경합, 템플릿 불일치 거부, 두 TimeZone의 같은 hash, 중단된 발송의 `unknown` 처리, 발송 시작 전에 끊긴 요청의 재시도, 시험 파일이 고정한 n8n 이미지로의 비활성 import를 검증합니다. 생성기 출력과 커밋된 JSON의 일치, 발송 분류 규칙은 통합 없이도 검사합니다.

### Failure Handling

#### Runbook Links

- [n8n 독립 워크로드](../README.md)
- [연구 메일](../research-mail/README.md)

#### Observability and Recovery

요청 상태별 수·최대 대기·계정 예산 사용량의 조회 계약은 D-OBS에 넘깁니다. `unknown`은 사람이 SMTP 쪽 증거로 대사합니다. 메일 서버에 보낸 뒤 결과를 기록하지 못한 메일도 `unknown`이며, 이미 도착했을 수 있어 다시 보내지 않습니다.
