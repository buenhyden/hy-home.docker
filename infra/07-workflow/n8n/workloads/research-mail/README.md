---
title: "연구 메일: Gmail 라벨 수집"
version: "1.19.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-27"
---

# 연구 메일: Gmail 라벨 수집

## Service

### Purpose

소유자가 직접 라벨을 붙인 Gmail 메일을 수집해 Blog-data Gateway에 제출하는 n8n 흐름(`ResearchMailRecv`)과 원장 DDL입니다. Hermes 연구가 2026-12-24에 끝나 보고서 이메일·Telegram 발송 흐름 두 개(`research-email-delivery.json` / `ResearchMailSend`, `research-telegram-delivery.json` / `ResearchTelgSend`)는 저장소에서 퇴역했습니다. 다만 `ledger.sql`의 `telegram_channel`·`telegram_destination` 표는 `drive-briefing`과 `general-mail` 알림이 공유하고, `email_channel`·`delivery_ledger` 표는 `general_mail.account_used`가 참조하므로 스키마를 유지합니다.

- **Gmail 라벨 수집**(2026-12-10 소유자가 별도 업무로 확정, v18 G-GMAIL): 소유자가 직접 붙인 라벨(`hy-ingest-news`, `hy-ingest-devops`, `hy-ingest-business-idea`, `hy-ingest-infrastructure`)의 최근 2일 메일만 15분마다 읽어 Blog-data Gateway에 생산자 `gmail`로 제출합니다. 받은편지함 전체 조회·과거 소급은 없습니다. Gateway의 서명 대기열은 생산자별이라 이 보고서는 서명·Export 없이 검토 대기에서 멈춥니다. 메일만으로 게시 권한이 생기지 않습니다.

| 결과 | Gmail 수집 처리 |
|---|---|
| 정상 | Gateway 200/201 `persisted:true` → `persisted` |
| 일시 실패 | Gmail 429·5xx·무응답, Gateway `RESTORE_HOLD` → `released`, 다음 실행이 다시 처리 |
| 확정 거절 | Gmail 404·크기 초과·본문 없음·허용 목록 밖 발신자, Gateway 4xx → `rejected` |
| 결과 불명 | Gateway 5xx·timeout → `unknown`, 자동 재전송 없음. 같은 멱등키라 수동 재전송은 안전 |

#### Audience

인프라 담당자, n8n 등록·활성화 승인자, Blog-data Gateway 설정 소유자입니다.

#### Scope

Gmail 라벨 수집 흐름 정의·원장 DDL·시험을 둡니다. 운영 n8n에는 `ResearchMailRecv`가 활성화돼 있으며, 퇴역한 Hermes 보고서 발송 흐름 두 개는 저장소에서 제거됐습니다.

#### Structure

- [`gmail-ingestion.json`](gmail-ingestion.json): Gmail 라벨 수집 흐름(25 node, `active:false`). 라벨을 번갈아 섞고(round-robin, 15분 회차마다 첫 라벨을 바꿈) 원장이 이미 본 메일을 먼저 빼며 남은 신규만 회차당 최대 10개, 300초 실행 예산 안에 들어가는 만큼(메일당 40초, 270초 전) claim합니다(v18 G-GMAIL).
  2026-12-11(v20 G-GMAIL Part B): 라벨마다 `gmail_cursor_lease`로 cursor를 빌리고(360초, 실행 제한 300초보다 김), pending ID가 있으면 그것부터 정하고, 없을 때만 저장된 `pageToken`으로 한 페이지(100개)를 받아 `gmail_cursor_save_page`로 저장합니다. 목록 호출은 라벨당 회차 1번(최대 4번)입니다. 원장이 본 ID(처리·거절·만료·결과 불명)는 `Settle Pending`이 `gmail_cursor_done`으로 지우고 `Finish Label`이 `gmail_cursor_finish`로 끝냅니다. 상한·시간·`released`로 남은 ID가 있으면 `DEFERRED_WITH_CURSOR`이고, Gmail이 거절한 token(400)은 `RESET_TOKEN_EXPIRED`로 첫 페이지부터 다시 읽습니다. 조회 fingerprint는 계정 참조(`research-mail-gmail`, 주소 아님)와 정확한 query만 묶고 회차 시각을 넣지 않아 진행 중인 스캔이 이어집니다. `internalDate`가 지금부터 2일보다 오래된 ID는 본문을 읽기 전에 `EXPIRED_OUT_OF_WINDOW`로 거절합니다. 닫는 두 node는 이 회차의 lease가 살아 있을 때만 움직여서, finish 뒤나 lease 만료 뒤의 늦은 닫기는 cursor를 바꾸지 않습니다(`NOT_LEASED`).
  2026-12-12(blog-data SPEC-0174): Gateway에 보내는 요청은 `report_kind`와 항목 `kind`가 `mail`이고, `source_ref`·멱등키·`run_id`는 원장이 claim 때 계산한 identity v2(`SHA-256('gmail-identity:v2:'||계정||':'||메시지 ID)`)로 만듭니다. 라벨은 `job_id`(`gmail-label-<라벨>`)에만 남습니다. identity가 없으면 보내지 않습니다(`GMAIL_IDENTITY_MISSING`). 배포된 Gateway 이미지(n8n Compose가 고정한 커밋)로 수락과 재전송 중복을 시험합니다.
  2026-12-12(소유자 선택 B): 라벨마다 발신자 정책을 둡니다(`gmail_sender_policy`). `authenticated`는 앞 단계에서 이미 걸러진 발신자(DMARC 정렬 또는 소유자가 직접 보낸 메일)를 모두 받습니다. 소유자가 직접 붙인 라벨을 의도로 보기 때문입니다. `allowlist`나 행이 없는 라벨은 지금처럼 허용 목록 주소만 받습니다. Gmail 필터로 라벨을 자동으로 붙이면 그 조건에 맞는 누구의 메일이든 들어오므로, 라벨은 손으로 붙입니다.
- [`ledger.sql`](ledger.sql): `mng-pg` 전용 데이터베이스(`research_mail`)의 `research_mail` 스키마. 메시지는 `SHA-256('gmail:'||ID)`, 발신자 허용 목록은 소문자 주소의 SHA-256만 둡니다. 라벨별 페이지 cursor(`gmail_label_cursor`, lease·scan generation·pending page), 계정+메시지 ID identity(`gmail_identity`)·정제 본문 hash 열(`content_sha256`)을 포함합니다. 공유 Telegram 설정 표(`telegram_channel`, `telegram_destination`)는 `drive-briefing`과 `general-mail` 알림이 계속 사용하며, 기존 발송 원장 표(`delivery_ledger`, `email_channel`, `email_destination`)는 이력과 `general_mail.account_used` 호환을 위해 보존합니다.
- [`generate_flows.py`](generate_flows.py): `gmail-ingestion.json`의 유일한 원본. JSON을 직접 고치지 않고 `python3 generate_flows.py`로 다시 만듭니다. 시험이 커밋된 JSON과 생성 결과의 바이트 일치를 확인합니다.
- [`test_n8n_research_mail.py`](../../../../../tests/validation/test_n8n_research_mail.py): 정적 계약·Code node 로직·격리 시험.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Gmail API `users.messages.list`·`get` | 수집 흐름 | Gmail | `gmail.readonly` Google OAuth2 API credential. 첨부는 내려받지 않고 개수만 기록 | 위 표 |
| `POST /v1/ingestions` | 수집 흐름 | Blog-data Gateway | `ingestion-v1`, 생산자 `gmail`, `run_id`=`gmail-`+identity 해시 32자, 멱등키=`gmail-`+40자 | 위 표 |

#### Inputs and Outputs

공개 JSON에는 credential이 없습니다. 실행 데이터 저장은 성공·오류·수동 모두 끕니다. 메일 본문·발신자·토큰은 실행 기록·로그·원장에 남지 않습니다. 원장에는 해시·상태·사유 코드·Gateway ID만, 발신자 허용 목록은 해시 형태로만 둡니다.

#### Security Boundary

메일은 비신뢰 데이터입니다. From은 위조할 수 있으므로, 주소가 하나뿐이고 Gmail이 붙인 첫 `Authentication-Results`(`mx.google.com`)가 같은 도메인으로 `dmarc=pass`인 메일, 또는 이 계정이 직접 보낸 메일(`SENT`)만 허용 목록(또는 라벨별 `authenticated` 정책)과 대조합니다. 본문은 `text/plain`을 먼저, 없으면 `text/html`에서 `script`·`style`·`head`·`img`(추적 pixel 포함)를 지우고 태그를 벗긴 평문만 씁니다. 파일 이름·`Content-Disposition: attachment`·`attachmentId`만 있는 파트는 본문이 아니며, 본문이 `attachmentId` 뒤에만 있으면 내려받지 않고 `HELD_BODY_INSUFFICIENT`로 거절합니다. 끝 서명(RFC 3676 구분 줄 `"-- "` 아래), URL의 query·fragment, 메일 주소, 전화번호를 지우고, base64url 해독은 메일당 1,400,000자, 정제 본문은 32,768자까지입니다. RAW 형식과 첨부 endpoint는 쓰지 않습니다. URL은 가져오지 않고, 사용자 정보·비표준 포트·IP·내부 도메인이 없는 첫 HTTPS URL만 출처로 둡니다. PostgreSQL 값은 모두 표현식마다 하나씩 묶는 bind 값이고, HTTP 요청은 고정 origin·20초 제한·redirect 없음·자동 재시도 없음입니다. Code node는 builtin·외부 module이 막힌 runner에서 돕니다.

## Usage

### Prerequisites

n8n(정확한 이미지와 버전은 [n8n Compose](../../docker-compose.yml) 선언이 소유), `route_producers.ingest`에 `gmail`이 포함된 Blog-data Gateway, 소유자 자격: Google OAuth2 API(`gmail.readonly`), Gateway `gmail` `ingest` bearer credential, `research_mail` 데이터베이스의 Postgres credential이 필요합니다.

### Selected Start

1. `mng-pg`의 `research_mail` 데이터베이스에 `ledger.sql`이 적용돼 있는지 확인합니다.
2. `gmail-ingestion.json`을 비활성(`active:false`)으로 import하고 Google OAuth2(`gmail.readonly`), Gateway `gmail` ingest, Postgres 자격을 연결합니다.
3. 라벨별 발신자 정책(`research_mail.gmail_sender_policy`)과 허용 목록(`research_mail.gmail_sender_allow`)을 확인한 뒤 소유자 승인으로 흐름을 publish합니다.

## Checks

### Readiness

```bash
python3 -m unittest tests.validation.test_n8n_research_mail tests.validation.test_n8n_gmail_cursor
HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_research_mail tests.validation.test_n8n_gmail_cursor
```

검사 통과는 정의가 맞다는 뜻입니다. 실제 Gmail OAuth·메일 수신·운영 활성화를 뜻하지 않습니다.

### Failure Handling

#### Runbook Links

n8n 운영 절차와 워크플로 갱신은 RUN-0053이 소유합니다.

#### Observability and Recovery

운영 중에는 `research_mail.gmail_ingest`의 `unknown`·`rejected` 행과 `research_mail.gmail_label_cursor`의 진행 상태를 확인합니다. `unknown` 행은 자동 재전송하지 않으며, 같은 멱등키를 사용하므로 Gateway 상태를 확인한 뒤 수동 재처리할 수 있습니다.

```sql
SELECT state, reason, count(*), max(updated_at) AS latest
FROM research_mail.gmail_ingest
GROUP BY state, reason
ORDER BY state, reason;
```
