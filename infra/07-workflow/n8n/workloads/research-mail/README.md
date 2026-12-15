---
title: "연구 메일: Gmail 라벨 수집과 보고서 이메일·Telegram 발송"
version: "1.18.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-11"
---

# 연구 메일: Gmail 라벨 수집과 보고서 이메일·Telegram 발송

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

비활성 n8n 흐름 세 개와 원장 DDL입니다(SPEC-0276 TSK-0046 W59, 2026-12-09 소유자 결정).

- **Gmail 라벨 수집**(2026-12-10 소유자가 별도 업무로 확정, v18 G-GMAIL; 감사 당시의 Hermes 전용 접수와 별개인 Gmail 전용 생산자): 소유자가 직접 붙인 라벨(`hy-ingest-news`, `hy-ingest-devops`, `hy-ingest-business-idea`, `hy-ingest-infrastructure`)의 최근 2일 메일만 15분마다 읽어 Blog-data Gateway에 생산자 `gmail`로 제출합니다. 받은편지함 전체 조회·과거 소급은 없습니다. Gateway의 서명 대기열은 생산자별이라 이 보고서는 서명·Export 없이 검토 대기에서 멈춥니다. 메일만으로 게시 권한이 생기지 않습니다.
- **보고서 이메일 발송**: 필수 Export가 모두 ACK된 보고서(`GET /v1/deliveries`, 스키마 7)를 job별로 소유자가 정한 수신자에게 등록된 SMTP로 보냅니다.

| 결과 | Gmail 수집 처리 | 이메일 발송 처리 |
|---|---|---|
| 정상 | Gateway 200/201 `persisted:true` → `persisted` | SMTP 수락 → `sent` |
| 일시 실패 | Gmail 429·5xx·무응답, Gateway `RESTORE_HOLD` → `released`, 다음 실행이 다시 처리 | 직전 재확인 503·무응답 → `deferred`. 제공자 호출 전 실패(연결·DNS·TLS·인증·4xx)는 대체 SMTP가 켜져 있으면 1회 시도, 아니면 `deferred`, 3회째 `failed` |
| 확정 거절 | Gmail 404·크기 초과·본문 없음·허용 목록 밖 발신자, Gateway 4xx → `rejected` | SMTP 5xx → `failed`. Gateway 404 → `not_eligible`(더 큰 `delivery_seq`로 다시 나오면 다시 처리) |
| 결과 불명 | Gateway 5xx·timeout → `unknown`, 자동 재전송 없음. 같은 멱등키라 수동 재전송은 안전 | timeout·DATA 뒤 연결 끊김 → `unknown`, 자동 재전송 없음 |
| 미설정 | — | 활성 수신자가 없는 job → `not_configured`, 기본 수신자 없음·소급 발송 없음 |

###### Audience
<!-- core-payload-level:4 -->

인프라 담당자, n8n 등록·활성화 승인자, Blog-data Gateway 설정 소유자입니다.

###### Scope
<!-- core-payload-level:4 -->

정의·DDL·시험만 둡니다. 연구 Email과 job별 Telegram의 송신 소유자는 n8n입니다(소유자 확정, 2026-12-09). 전환 2–3단계(Gateway 스키마 7, `delivery_read` 자격 둘)는 2026-12-09 23:32·23:35 KST에 운영에 적용됐습니다(SPEC-0276 TSK-0053 E27, TSK-0046 E53). 운영 import·활성화·원장·수신자 설정(4–10단계)은 n8n W3 업그레이드 뒤 소유자 승인으로 합니다.

###### Structure
<!-- core-payload-level:4 -->

- [`gmail-ingestion.json`](gmail-ingestion.json): Gmail 라벨 수집 흐름(25 node, `active:false`). 라벨을 번갈아 섞고(round-robin, 15분 회차마다 첫 라벨을 바꿈) 원장이 이미 본 메일을 먼저 빼며 남은 신규만 회차당 최대 10개, 300초 실행 예산 안에 들어가는 만큼(메일당 40초, 270초 전) claim합니다(v18 G-GMAIL).
  2026-12-11(v20 G-GMAIL Part B): 라벨마다 `gmail_cursor_lease`로 cursor를 빌리고(360초, 실행 제한 300초보다 김), pending ID가 있으면 그것부터 정하고, 없을 때만 저장된 `pageToken`으로 한 페이지(100개)를 받아 `gmail_cursor_save_page`로 저장합니다. 목록 호출은 라벨당 회차 1번(최대 4번)입니다. 원장이 본 ID(처리·거절·만료·결과 불명)는 `Settle Pending`이 `gmail_cursor_done`으로 지우고 `Finish Label`이 `gmail_cursor_finish`로 끝냅니다. 상한·시간·`released`로 남은 ID가 있으면 `DEFERRED_WITH_CURSOR`이고, Gmail이 거절한 token(400)은 `RESET_TOKEN_EXPIRED`로 첫 페이지부터 다시 읽습니다. 조회 fingerprint는 계정 참조(`research-mail-gmail`, 주소 아님)와 정확한 query만 묶고 회차 시각을 넣지 않아 진행 중인 스캔이 이어집니다. `internalDate`가 지금부터 2일보다 오래된 ID는 본문을 읽기 전에 `EXPIRED_OUT_OF_WINDOW`로 거절합니다. 닫는 두 node는 이 회차의 lease가 살아 있을 때만 움직여서, finish 뒤나 lease 만료 뒤의 늦은 닫기는 cursor를 바꾸지 않습니다(`NOT_LEASED`).
  2026-12-12(blog-data SPEC-0174): Gateway에 보내는 요청은 `report_kind`와 항목 `kind`가 `mail`이고, `source_ref`·멱등키·`run_id`는 원장이 claim 때 계산한 identity v2(`SHA-256('gmail-identity:v2:'||계정||':'||메시지 ID)`)로 만듭니다. 라벨은 `job_id`(`gmail-label-<라벨>`)에만 남습니다. identity가 없으면 보내지 않습니다(`GMAIL_IDENTITY_MISSING`). 배포된 Gateway 이미지(blog-data `593d511855`)로 수락과 재전송 중복을 시험합니다.
  2026-12-12(소유자 선택 B): 라벨마다 발신자 정책을 둡니다(`gmail_sender_policy`). `authenticated`는 앞 단계에서 이미 걸러진 발신자(DMARC 정렬 또는 소유자가 직접 보낸 메일)를 모두 받습니다. 소유자가 직접 붙인 라벨을 의도로 보기 때문입니다. `allowlist`나 행이 없는 라벨은 지금처럼 허용 목록 주소만 받습니다. Gmail 필터로 라벨을 자동으로 붙이면 그 조건에 맞는 누구의 메일이든 들어오므로, 라벨은 손으로 붙입니다.
- [`research-email-delivery.json`](research-email-delivery.json): 보고서 이메일 발송 흐름(23 node, `active:false`).
  2026-12-11(v20 E-EMAIL 2단계): `Mark Sending`은 일반 메일과 같은 계정 잠금·예산(`general_mail.admit_research`, 예산 행이 없으면 이동 86,400초 50건)이 허락할 때만 `sending`으로 바꾸고, 아니면 제공자 호출 없이 `deferred`(`account_budget`, 30분 뒤)로 둡니다. 그래서 같은 데이터베이스에 `general-mail/ledger.sql`이 먼저 적용돼 있어야 합니다.
- [`research-telegram-delivery.json`](research-telegram-delivery.json): job별 Telegram 발송 흐름(24 node, `active:false`). 이메일과 같은 원장·자체 커서(`telegram_channel`)·job별 chat(`telegram_destination`)을 쓰고, job마다 그 job의 bot node로만 보냅니다(뉴스·DevOps·사업 아이디어, bot 자격은 import 때 연결). `parse_mode`는 HTML이고 제목·URL의 `&`·`<`·`>`를 escape합니다(n8n은 비워 두면 Markdown을 강제해 `_`·`*`가 든 제목이 거절됩니다). 4,096자 안에서 줄 단위로 자르고, 끝 줄에 `전체 N건 중 M건 표시: K건 생략, E건 제외(제목 없음)`을 정확한 수로 적습니다(이메일은 50건 상한에 같은 형식). ok → `sent`(영수증 `telegram:<message_id>`), 400·401·403·404 → `failed`, 429 → `deferred`이고 Telegram이 알려 준 `retry after N`초를 줄이지 않고 그대로 `next_attempt_at`에 저장(값이 없을 때만 600초, 사유 `telegram_429_estimated`; 시도 실패로 세지 않음), 연결 전 실패 → `deferred`(3회째 `failed`), timeout·5xx·연결 끊김 → `unknown`(자동 재발송 없음). `migrate_to_chat_id`가 와도 허용 chat을 자동으로 바꾸지 않고(400 → `failed`), `allow_paid_broadcast`는 보내지 않습니다. 한 채널의 실패는 다른 채널의 행을 건드리지 않습니다.
- [`ledger.sql`](ledger.sql): mng-pg 전용 데이터베이스의 `research_mail` 스키마. 메시지는 `SHA-256('gmail:'||ID)`, 발신자 허용 목록은 소문자 주소의 SHA-256만 둡니다. 발송 원장의 `sent_at`은 제공자 **수락** 시각이고, `provider_receipt_ref`(`smtp:<messageId의 SHA-256>` 또는 `telegram:<message_id>`), `next_attempt_at`(deferred의 가장 이른 재시도), `delivery_confirmed_at`·`delivery_evidence_ref`(운영자 대사로만 기록하는 실제 도착)가 있습니다(v18 D-DELIVERY, 추가형 이행; 이전 행은 NULL로 둠).
  2026-12-11(G-GMAIL A, DEC-18·DEC-19): 라벨별 페이지 cursor(`gmail_label_cursor`, lease·scan generation·pending page)와 계정+메시지 ID identity(기존 `gmail:` 키는 alias)·정제 본문 hash 열을 추가했습니다. Part B(v20)에서 생성기가 이 함수들을 씁니다. 행 키는 그대로 `SHA-256('gmail:'||ID)`이고, claim이 `account_ref`·`identity_sha256`을, Gateway 제출 결과 기록이 `content_sha256`(제출한 `source_text`의 정확한 UTF-8 SHA-256)을 채웁니다. 같은 identity의 본문만 바뀐 메일은 새 메일이 아닙니다.
- [`generate_flows.py`](generate_flows.py): 세 JSON의 유일한 원본. JSON을 직접 고치지 않고 `python3 generate_flows.py`로 다시 만듭니다. 시험이 커밋된 JSON과 생성 결과의 바이트 일치를 확인합니다.
- [`test_n8n_research_mail.py`](../../../../../tests/validation/test_n8n_research_mail.py): 정적 계약·Code node 로직·격리 시험.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Gmail API `users.messages.list`·`get` | 수집 흐름 | Gmail | `gmail.readonly` Google OAuth2 API credential. 첨부는 내려받지 않고 개수만 기록 | 위 표 |
| `POST /v1/ingestions` | 수집 흐름 | Blog-data Gateway | `ingestion-v1`, 생산자 `gmail`, `run_id`=`gmail-`+메시지 해시 32자, 멱등키=`gmail-`+40자 | 위 표 |
| `GET /v1/deliveries`, `GET /v1/deliveries/{id}` | 발송 흐름 | Blog-data Gateway | `delivery_read` 자격. 목록 다음 보고서별로 보내기 직전 다시 조회하고 200만 보냄 | 503은 실행 종료·`deferred`, 404는 `not_eligible` |
| SMTP | 발송 흐름 | 등록된 SMTP, 선택적 대체 SMTP | 보고서 항목의 제목·HTTPS URL만, 모두 escape | 위 표 |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

공개 JSON에는 credential이 없습니다. 실행 데이터 저장은 성공·오류·수동 모두 끕니다. 메일 본문·발신자·수신자·토큰은 실행 기록·로그·원장에 남지 않습니다. 원장에는 해시·상태·사유 코드·Gateway ID만, 수신자와 발신 주소는 소유자가 넣은 원장 표에만 있습니다.

###### Security Boundary
<!-- core-payload-level:4 -->

메일은 비신뢰 데이터입니다. From은 위조할 수 있으므로, 주소가 하나뿐이고 Gmail이 붙인 첫 `Authentication-Results`(`mx.google.com`)가 같은 도메인으로 `dmarc=pass`인 메일, 또는 이 계정이 직접 보낸 메일(`SENT`)만 허용 목록과 대조합니다. 본문은 text/plain을 먼저, 없으면 text/html에서 script·style·head·img(추적 pixel 포함)를 지우고 태그를 벗긴 평문만 씁니다. 파일 이름·`Content-Disposition: attachment`·attachmentId만 있는 파트는 본문이 아니며, 본문이 attachmentId 뒤에만 있으면 내려받지 않고 `HELD_BODY_INSUFFICIENT`로 거절합니다. 끝 서명(RFC 3676 구분 줄 "-- " 아래), URL의 query·fragment, 메일 주소, 전화번호를 지우고, base64url 해독은 메일당 1,400,000자, 정제 본문은 32,768자까지입니다. RAW 형식과 첨부 endpoint는 쓰지 않습니다. URL은 가져오지 않고, 사용자 정보·비표준 포트·IP·내부 도메인이 없는 첫 HTTPS URL만 출처로 둡니다. PostgreSQL 값은 모두 표현식마다 하나씩 묶는 bind 값이고, HTTP 요청은 고정 origin·20초 제한·redirect 없음·자동 재시도 없음입니다. Code node는 builtin·외부 module이 막힌 runner에서 돕니다.

#### Usage

##### Prerequisites

W3 뒤의 n8n(정확한 이미지와 버전은 [n8n Compose](../../docker-compose.yml) 선언이 소유), `GET /v1/deliveries`를 제공하는 Blog-data Gateway 스키마 7 이미지(검증 핀은 SPEC-0276 TSK-0046), 소유자 자격: Gateway `delivery_read` 자격(이메일용·Telegram용 따로, 2026-12-09 운영 Gateway에 적용, SPEC-0276 TSK-0046 E53), job별 Telegram bot 자격, SMTP(선택: 대체 SMTP), 원장 데이터베이스의 Postgres 자격. Gmail 라벨 수집(`gmail-ingestion`)은 이 발송 전환에 들어가지 않습니다. 운영 Gateway의 `ingest`는 Hermes만 허용하므로(TSK-0053 E04) 수집을 켜려면 Google OAuth2 API(`gmail.readonly`), Gateway `gmail` ingest 자격, `route_producers.ingest`에 `gmail`을 더하는 별도 소유자 결정이 필요합니다. 연구 SMTP 발송에는 Gateway ingest 권한이 필요 없습니다.

Telegram: 보고 흐름은 일정 trigger로만 시작하고 job별 bot의 `sendMessage`만 호출합니다. Telegram Trigger·webhook 등록·`getUpdates`가 없으므로 update를 소비하지 않습니다. update 소비자는 Hermes 대화 봇(대화·승인) 하나입니다. 보고 bot은 대화 봇과 분리하는 것이 기본이며, 같은 bot을 쓰더라도 n8n에서 그 bot에 Trigger를 만들지 않습니다(webhook이 생기면 Hermes의 polling이 끊김).

##### Selected Start

보고서 발송(이메일·Telegram)의 운영 전환은 채널마다 발송 주체가 하나가 되도록 다음 순서를 지키며, 단계마다 소유자 승인과 아래 되돌리기를 둡니다(SPEC-0276 TSK-0053). Gmail 수집은 이 전환에 넣지 않습니다.

| 단계 | 내용 | 확인 | 되돌리기 |
| --- | --- | --- | --- |
| 1 | n8n W3 업그레이드 완료 확인(버전은 n8n Compose 선언이 소유) | main·worker 버전, 기존 workflow 정상 | W3의 롤백 절차 |
| 2 | Gateway 스키마 7 전환(blog-data RUN-0008) | `user_version` 7, `SEQUENCE_INVALID` 없음, 기존 수집·서명·ACK 정상 | 전환 전 백업을 새 데이터 디렉터리에 복원하고 이전 이미지로 기동(되돌릴 수 없는 마이그레이션) |
| 3 | `route_producers`에 `delivery_read: ["hermes"]`, 채널별 `delivery_read` 자격 두 개 | 자격 없음 401, 다른 권한 403, 목록 200 | 이전 설정 백업 복원 후 재생성 |
| 4 | 원장 데이터베이스에 `ledger.sql` 적용, 두 채널 `enabled=false` | 표 생성, 행 없음 | 데이터베이스 삭제(발송 전이므로 영향 없음) |
| 5 | 두 흐름을 비활성으로 import, SMTP·job별 bot·Postgres·`delivery_read` 자격 연결 | import 성공, `active:false` | workflow 삭제 |
| 6 | Mailpit 수신자·시험 bot chat으로 수동 실행 각 1건 | 원장 `sent`, Mailpit 1건, 시험 chat 1건 | 시험 행 삭제, 수신자를 운영 값으로 바꾸기 전 상태 유지 |
| 7 | 소유자가 확인한 작업별 매핑(`job_id` → 수신 메일, `job_id` → bot·chat)을 `email_destination`·`telegram_destination`에 기록. 과거 Hermes 설정은 참고만 하고 동일성에 의존하지 않음 | 소유자 확인 기록과 행이 일치, 매핑 없는 작업은 `not_configured` | 행 비활성 |
| 8 | 채널별 `last_seq`를 그 시점 최대 `delivery_seq`, `activated_at`을 그 시각으로 설정 | 다음 실행에서 과거 보고서 `backfill`만 생기고 발송 0 | 채널 `enabled=false` |
| 9 | 활성화 승인 뒤 Hermes는 `deliver=local`과 대화·승인만 유지하고, 같은 시점에 n8n 두 흐름 활성화. n8n 발송에는 Telegram Trigger가 필요 없음 | 다음 연구 회차 전 완료 | 해당 채널 보류(채널 `enabled=false`, 흐름 비활성), 공급자 호출 차단, 원장의 `sent`·`unknown`과 공급자 결과 대조, n8n 복구 후 재개. Hermes 직접 발송은 다시 켜지 않음 |
| 10 | 채널별 첫 자연 보고서 발송 확인 | 채널별 공급자 수락·실제 도착·원장 `sent` 1건, 중복 0 | 9의 되돌리기(해당 채널만) |
| 11 | Hermes 발송 코드의 단계적 퇴역(Hermes workspace 소유) | 두 주기 이상 n8n 단독 발송 | Hermes 쪽 롤백 |

Gmail 라벨 수신(`gmail-ingestion`)과 알림 메일 송신은 서로 다른 흐름과 자격이며, 발송 목적으로 Gmail이나 Publisher에 Gateway ingest를 추가하지 않습니다.

**복원: hold, drain, fence**

복원(Gateway 또는 원장 데이터베이스)에는 외부 송신 차단(hold), 진행 중 작업 정리(drain), 이전 실행 세대의 재호출 차단(fence), 복원 세대 식별자, 독립 검토가 필요합니다. 채널 표의 `enabled=false`가 hold이고, `generation`이 세대 식별자입니다. 보고서를 claim하는 SQL은 채널이 `enabled`일 때만 행을 만들고, 행에 그 시점의 채널 세대를 기록해 실행에 돌려줍니다. 모든 제공자 호출 직전 단계인 `Mark Sending`은 채널이 `enabled`이고 실행이 받은 세대 = 행의 세대 = 채널의 세대일 때만 `claimed`→`sending`으로 바꿉니다. 대체 SMTP는 두 번째 제공자 호출이므로 `Fallback Intent`가 같은 조건(행이 `sending`, 실행의 세대 = 행의 세대 = 채널의 세대, 채널 `enabled`)을 다시 확인합니다. 어느 단계든 행이 없으면 흐름은 제공자 node에 닿지 않고(`Join Message`·`Join Fallback`이 그 단계가 바꾼 행만 통과시킴) 원장 행을 그대로 둡니다. 다만 `Fallback Intent`가 막은 행이 그 실행 자신의 세대 행이면 `sending`에 남기지 않고 `deferred`(사유 `fallback_held`)로 기록합니다. 기본 SMTP가 서버 수락 전에 확정 실패한 뒤이므로 재개 뒤 다시 claim해도 이중 발송이 아닙니다. 이전 세대의 `claimed` 행은 새 세대의 다음 실행이 목록에서 다시 만나는 즉시 새 세대로 다시 claim합니다. 한 실행은 보고서를 한 건씩(`Loop Over Items`, 배치 1) `Recheck`→`Mark Sending`→제공자 호출→원장 기록 순으로 처리하고, 앞 건의 기록이 끝나야 다음 건이 시작합니다. 그러므로 hold나 새 세대가 걸리면 아직 자기 `Mark Sending`에 닿지 않은 건은 호출되지 않고 `claimed`로 남으며, hold와 세대 증가만 한 경우 다음 실행이 목록에서 다시 만나는 즉시 새 세대로 다시 claim하고(세대를 올리지 않았다면 1시간이 지난 낡은 claim으로 다시 claim), 복원 절차의 4·5단계를 하면 닫혀서 6단계의 수동 목록으로 넘어갑니다(격리 시험: 첫 메일이 나가는 중에 hold를 걸자 첫 건만 한 번 보내졌고 나머지는 호출 0, 재개 뒤 한 번씩 보내졌습니다). 이 차단은 새 호출만 막습니다. 이미 제공자 호출에 들어간 그 한 건은 되돌릴 수 없으므로 아래 2단계로 그 호출과 기록이 끝나기를 기다립니다. 커서는 자기 뒤에 있는 `claimed`·`deferred` 행(다시 목록에 오르지 않는 행)에는 멈추지 않고, 열린 행이 없을 때 원장의 최대 `delivery_seq`까지 건너뛰는 것도 채널의 현재 세대 행으로만 합니다. 복원된 Gateway가 이전 세대 행보다 낮게 번호를 매겨도 이전 세대 행이 커서를 앞으로 보내지 못합니다. 그래서 세대를 올리면 반드시 4단계(커서 재설정)도 해야 합니다. 하지 않으면 이전 세대 행이 이미 가진 보고서가 다시 목록에 올라도 커서를 앞으로 보내지 못합니다. 목록은 한 번에 10건(`limit`)만 가져오므로 한 실행의 재확인(건당 20초 제한)은 최대 10×20=200초로 `executionTimeout` 300초 안에 들어갑니다. 제공자 호출은 각 클라이언트의 시간 제한을 따르므로 실행이 300초를 넘으면 중단되어 그 행이 `sending`에 남습니다.

같은 흐름이 겹쳐 실행돼도 보고서·채널당 claim은 하나입니다. Mark Sending과 대체 SMTP 의도(Fallback Intent)는 채널 행과 그 보고서 job의 수신 행을 `FOR SHARE`로 잠근 채 `enabled`·`generation`·수신자(Fallback Intent는 `fallback_enabled`도)를 읽습니다. 그래서 hold, 세대 증가, job 수신 비활성화는 진행 중인 그 문장이 끝날 때까지 기다리거나 먼저 커밋되어 그 문장이 보게 됩니다. 보장 범위는 '커밋된 hold 뒤에는 Mark Sending·Fallback Intent가 발송 의도를 새로 주지 않는다'입니다. hold가 진행 중인 문장 뒤에 커밋되면 이미 의도를 받은 그 한 건의 제공자 호출은 hold 뒤에 시작될 수 있으므로, 2단계(drain)에서 끝나기를 기다립니다(겹친 실행 격리 시험, SPEC-0276 TSK-0046 E54–E57).

아래 SQL은 채널마다 하나씩(`email`, 그리고 `email`을 `telegram`으로 바꾼 `telegram_channel` 문장) 실행합니다. `<RECORDED_GENERATION>`은 복원 전에 기록해 둔 그 채널의 마지막 `generation`이고, `<RECORDED_LAST_SEQ>`는 같은 시점에 기록한 `last_seq`입니다. `<GATEWAY_MAX_SEQ>`는 원장 데이터베이스만 복원했다면 지금 운영 중인 Gateway의 현재 최대 `delivery_seq`, Gateway를 복원했다면 복원된 Gateway의 최대 `delivery_seq`입니다(둘 다 채널의 `delivery_read` 목록에서 읽습니다).

1. **기록 뒤 hold와 세대 증가**. 다른 어떤 작업보다 먼저 채널마다 `last_seq`·`generation`·시각을 읽어 복원 작업 기록에 적습니다(`RECORDED_LAST_SEQ`, `RECORDED_GENERATION`, 기록 시각). 값은 복원 전 운영 원장에서 읽습니다. 복원 뒤 원장은 옛 값으로 돌아가 있으므로 그 값을 기록으로 쓰지 않습니다. 복원 전에 읽지 못했다면 복원된 값을 최소값으로만 쓰고 6단계의 범위를 Gateway 목록 전체로 넓힙니다.

   ```sql
   SELECT channel, last_seq, generation, now() AS recorded_at FROM research_mail.email_channel;
   ```

   `telegram_channel`도 같은 문장으로 읽습니다. 이어서 hold와 세대 증가를 한 문장으로 실행합니다. 원장 데이터베이스를 복원하면 `generation`이 옛 값으로 돌아올 수 있으므로 복원된 값과 기록한 값 중 큰 쪽에 1을 더합니다.

   ```sql
   UPDATE research_mail.email_channel SET enabled = false, generation = GREATEST(generation, <RECORDED_GENERATION>) + 1, updated_at = now() WHERE channel = 'email';
   UPDATE research_mail.telegram_channel SET enabled = false, generation = GREATEST(generation, <RECORDED_GENERATION>) + 1, updated_at = now() WHERE channel = 'telegram';
   ```

   흐름도 비활성화합니다. 실행 중이던 작업이 `Mark Sending`에 닿으면 차단되어 제공자 호출이 0입니다.
2. **drain**. hold 뒤 실행은 진행 중이던 한 건의 호출과 기록이 끝나면 멈춥니다. n8n 실행 중 목록이 비고 `executionTimeout`(300초)이 지날 때까지 기다립니다. 그 사이 `sending`이던 행은 제공자 결과가 도착해 `sent`·`failed`·`deferred`로 바뀔 수 있습니다.
3. **이전 세대의 `sending` 정리(reconcile)**. 실행이 끝난 뒤에도 `sending`인 이전 세대 행은 제공자가 받았는지 알 수 없으므로 `unknown`으로 바꿉니다. 자동 재전송은 없습니다. 이메일:

   ```sql
   UPDATE research_mail.delivery_ledger l
   SET state = 'unknown', reason = 'restore_reconcile', updated_at = now()
   FROM research_mail.email_channel c
   WHERE l.channel = 'email' AND c.channel = 'email' AND l.state = 'sending' AND l.generation < c.generation
   RETURNING l.report_id::text AS report_id, l.state;
   ```

   Telegram은 `email`을 `telegram`으로 바꿔 같은 문장을 실행합니다(`telegram_channel`).
4. **커서와 활성 시각 재설정(복원마다 필수, 원장 복원이면 특히)**. 채널마다 `last_seq`를 `<GATEWAY_MAX_SEQ>`로, `activated_at`을 지금으로 정합니다. 복원 전에 확인(ACK)된 모든 보고서는 `backfill`이 되어 다시 보내지 않습니다. 원장 복원이면 이 문장을 실행하기 전에 복원된 `last_seq`를 읽어 `RESTORED_LAST_SEQ`로 기록합니다(6단계에서 씁니다). 원장 복원에서 사라진 행(복원 지점 뒤에 `sent`·`sending`·`unknown`이던 보고서)도 이 문장으로 막힙니다. 막지 않으면 사라진 행은 새 보고서처럼 다시 claim되어 중복 발송됩니다.

   ```sql
   UPDATE research_mail.email_channel SET last_seq = <GATEWAY_MAX_SEQ>, activated_at = now(), updated_at = now() WHERE channel = 'email';
   UPDATE research_mail.telegram_channel SET last_seq = <GATEWAY_MAX_SEQ>, activated_at = now(), updated_at = now() WHERE channel = 'telegram';
   ```

5. **이전 세대의 열린 행 모두 닫기**. 4단계 뒤에는 이전 세대의 `claimed`·`deferred` 행이 모두 `activated_at` 이전에 확인된 보고서라 `backfill`로 판정되어 다시 claim되지 않습니다. 열린 채로 남기면 `last_seq`보다 큰 번호의 행이 `Advance Cursor`의 최솟값을 붙잡아 복원된 Gateway의 번호가 원장보다 낮을 때 목록 조회가 멈출 수 있으므로 `last_seq`와 상관없이 전부 `not_eligible`(사유 `restore_closed`)로 닫습니다(보낸 적 없는 행이고 결과가 아니므로 `failed`·`backfill`로 바꾸지 않습니다). 아직 목록에 오르는 보고서가 필요하면 6단계에서 수동으로 보냅니다.

   ```sql
   UPDATE research_mail.delivery_ledger l
   SET state = 'not_eligible', reason = 'restore_closed', updated_at = now()
   FROM research_mail.email_channel c
   WHERE l.channel = 'email' AND c.channel = 'email' AND l.state IN ('claimed', 'deferred') AND l.generation < c.generation
   RETURNING l.report_id::text AS report_id, l.state;
   ```

   Telegram은 같은 방식으로 `telegram`·`telegram_channel`로 실행합니다.
6. **제공자 대조와 수동 재전송**. 수동으로 보낼 후보는 두 곳에서 모읍니다. 원장 쪽은 5단계에서 닫힌 행입니다.

   ```sql
   SELECT l.report_id::text AS report_id, l.delivery_seq, l.job_id FROM research_mail.delivery_ledger l WHERE l.channel = 'email' AND l.state = 'not_eligible' AND l.reason = 'restore_closed' ORDER BY l.delivery_seq;
   ```

   Gateway 쪽은 `delivery_seq`가 `(RECORDED_LAST_SEQ, GATEWAY_MAX_SEQ]`인 보고서 가운데 `sent`·`unknown` 원장 행이 없는 것입니다. Gateway 목록은 채널의 `delivery_read` 자격으로 `GET /v1/deliveries?after=<RECORDED_LAST_SEQ>`를 읽고, 원장에 이미 결과가 있는 보고서는 다음 문장으로 뺍니다.

   ```sql
   SELECT l.report_id::text AS report_id, l.delivery_seq FROM research_mail.delivery_ledger l WHERE l.channel = 'email' AND l.state IN ('sent', 'unknown') ORDER BY l.delivery_seq;
   ```

   Telegram은 `telegram`으로 바꿔 같은 방식으로 모읍니다. 원장 `sent`·`unknown` 행과 이 후보를 제공자 기록(SMTP 서버 수신 기록, Telegram 채팅)과 대조해, 실제로 보내지 못한 보고서는 소유자가 정하고 필요하면 수동으로 다시 보냅니다. 원장 복원이면 `RESTORED_LAST_SEQ`보다 크고 `RECORDED_LAST_SEQ` 이하인 보고서는 복원 전에 처리됐지만 행이 사라진 것이므로 제공자 기록으로만 확인합니다(`RECORDED_LAST_SEQ`보다 큰 보고서는 이 시스템이 처리한 적이 없는 후보입니다). `unknown`은 결과를 정한 뒤에만 보냅니다. 자동 재전송은 없습니다.
7. **독립 검토 뒤 재개**. 재개 전에 위 대조 결과(채널별 `sent`·`unknown` 수, 복원 세대 값, `last_seq`·`activated_at`, 제공자 기록)를 복원 작업자가 아닌 검토자가 확인합니다. 이 저장소의 시험은 정의·격리 복원 시험이며 이 검토를 대신하지 않습니다. 끝나면 채널마다 `UPDATE research_mail.<채널>_channel SET enabled = true WHERE channel = '<채널>';`로 재개하고 흐름을 활성화합니다.

원장 데이터베이스를 백업에서 복원했다면 행이 사라졌을 수 있으므로(복원 지점 이후의 `sent`·`sending`·`unknown` 행이 없습니다) 복원된 `enabled=true`·세대 값을 믿지 않고 1단계로 두 채널을 hold한 채 두고, 4단계를 끝내고 6단계의 제공자 대조를 마치기 전에는 재개하지 않습니다.

#### Checks

##### Readiness

```bash
python3 -m unittest tests.validation.test_n8n_research_mail
HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_research_mail
```

검사 통과는 정의가 맞다는 뜻입니다. 실제 Gmail OAuth·메일 수신·SMTP 도달·운영 활성화를 뜻하지 않습니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

없음: 등록 전 정의이므로 runbook이 없습니다. n8n 자체는 RUN-0053이 소유합니다.

###### Observability and Recovery
<!-- core-payload-level:4 -->

등록 전에는 관측 대상이 없습니다. 등록 뒤에는 원장의 `unknown`·`failed`·`not_configured` 행과 `next_attempt_at`이 먼 `deferred` 행이 운영자 확인 대상입니다. 실행은 300초 제한 안에서 180초가 지나면 새 발송을 시작하지 않고 남은 건을 다음 실행으로 미룹니다(`time_budget`). n8n 3.4.4의 Nodemailer 10.1.4는 자체 제한(연결 120초·인사 30초·소켓 600초)을 쓰므로 실행 제한에 걸린 발송은 미발송으로 보지 않고 아래처럼 `unknown`으로 대사합니다. 세대를 올리지 않아도 `executionTimeout`(300초)보다 오래 `sending`인 행은 실행이 중단된 것이므로 주기적으로 찾아 제공자 기록과 대조한 뒤 `unknown`으로 바꿉니다. 자동 재전송은 없습니다.

```sql
SELECT l.channel, l.report_id::text AS report_id, l.delivery_seq, l.intent_at FROM research_mail.delivery_ledger l WHERE l.state = 'sending' AND l.intent_at < now() - interval '300 seconds' ORDER BY l.intent_at;
```

```sql
UPDATE research_mail.delivery_ledger l SET state = 'unknown', reason = 'execution_timeout', updated_at = now() WHERE l.state = 'sending' AND l.intent_at < now() - interval '300 seconds' RETURNING l.channel, l.report_id::text AS report_id, l.state;
```

다음 재시도가 미래인 `deferred` 행은 커서를 잡지 않으므로, 대기 행 10개가 Gateway 첫 페이지를 채워 새 보고서를 가리지 않습니다. 커서 뒤로 지나간 그런 행은 기한이 되면 원장에서 직접 회차당 최대 5건 다시 가져와 Gateway 재확인을 거칩니다. `Record Send`는 그 행을 `sending`으로 바꾼 실행의 generation일 때만 기록하므로, 복원 뒤 이전 세대 실행의 늦은 응답이 새 실행의 행을 덮어쓰지 않습니다.

실제 도착은 자동으로 기록하지 않습니다. 운영자가 수신을 확인한 경우에만 그 근거 참조(본문·주소 없이)와 함께 적습니다.

```sql
UPDATE research_mail.delivery_ledger SET delivery_confirmed_at = now(), delivery_evidence_ref = '<evidence-ref>', updated_at = now() WHERE channel = '<email|telegram>' AND report_id = '<report_id>' AND state = 'sent' RETURNING channel, report_id::text, provider_receipt_ref;
```

## 적용과 확인

### 적용 방법

역할 본문이 제시한 절차나 읽기 순서를 따릅니다.

### 확인 기준

이 문서가 명시한 확인 기준과 한계만 적용하며 실행·검증·수용은 서로 구분합니다.

## 관계와 출처

### 관련 문서

역할 본문은 현재 소유자와 의존 문서 참조를 유지합니다.

### 외부 근거

외부 근거와 그 한계는 역할 본문의 기술을 따르며, 인용은 권한을 부여하지 않습니다.
