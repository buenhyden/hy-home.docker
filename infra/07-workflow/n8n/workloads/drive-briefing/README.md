---
title: "Drive 회차 브리핑"
version: "1.0.8"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-25"
---

# Drive 회차 브리핑

## Service

### Purpose

예약 작업이 Google 스프레드시트 트래커에 쓰는 수집 회차를 읽어, 새 회차마다 "확인 전" 브리핑을 메일과 Telegram으로 보내고 정시 회차가 없으면 알립니다.

#### Scope

2026-12-24부터 트래커 4개를, 2026-12-25부터 취업과 돈벌이까지 6개를 운영합니다. 이 흐름은 브리핑만 보내며 보고서를 저장하지 않습니다.

#### Structure

- [generate_flows.py](generate_flows.py): 두 흐름의 생성기입니다. JSON은 직접 고치지 않습니다.
- [drive-briefing-rounds.json](drive-briefing-rounds.json): 회차 감시와 브리핑 발송입니다(비활성).
- [drive-briefing-missing.json](drive-briefing-missing.json): 누락 경고입니다(비활성).
- [ledger.sql](ledger.sql): 스키마 `drive_briefing`과 메일 템플릿 등록입니다. 다시 실행해도 됩니다.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| 트래커 6개의 로그 탭, 월별 탭(`YYYY-MM`), 항목 탭 | 수집 예약 작업 | 두 흐름 | 서비스 계정, 읽기 전용. 필요한 탭과 열은 생성기의 `JOBS`, `ITEM_TABS`, `LAYOUT`, `COLUMNS`가 소유 | 읽기 실패나 열 이름 변경은 실행 실패이며, 빈 날로 보지 않음 |
| `general_mail.submit(...)` | `drive_briefing.prepare_round` | 일반 이메일 원장 | 생산자 `n8n-ops`, 키 `drive-briefing:<job>:<날짜>:<시간대>`, 다음 날 23:59:59 KST 만료 | `accepted`·`duplicate` 밖의 답은 실행을 실패시키고 48시간 안에 다시 제출 |
| Telegram `sendMessage` | 두 흐름 | job별 채팅, 누락 경고 채팅 | `research_mail`의 채널 스위치·세대·채팅 표를 읽음 | 확실한 실패만 3회까지, 다음 실행에서 재시도. 불명확한 결과는 다시 보내지 않음. 누락 경고는 아래 Slack으로 넘김 |
| Slack `chat.postMessage` | 누락 경고 흐름 | `#notification` | n8n의 Slack 자격(`chat:write`) | Telegram이 받지 않은 누락 경고만 보냄. 이것도 실패하면 다음 점검에서 다시 알림 |

#### Inputs and Outputs

| 작업 ID | 트래커 | 회차를 찾는 탭 | 누락 감시(KST) |
| --- | --- | --- | --- |
| `drive-world-news-briefing` | 국내·세계 뉴스 | 월별 탭 | 오전 7시 45분, 오후 13시 45분, 야간 19시 45분 |
| `drive-it-news-briefing` | IT 뉴스 | 월별 탭 | 오전 10시, 오후 14시, 야간 20시 |
| `drive-business-ideas-briefing` | 사업화 아이템 | `외부탐색·수집로그` | T1 오전 회차만 8시 15분 |
| `drive-email-dev` | 이메일 개발·IT | 월별 탭 | 오전 10시 |
| `drive-jobs-briefing` | 취업 | `05_시간대별_수집로그` | 오전 8시 45분 |
| `drive-money-briefing` | 돈벌이 | `일일_보고서_추적` | 오전 8시 15분 |

- **새 회차 찾기**: 회차 뒤의 창(07:05~10:55, 13:05~14:55, 19:05~20:55)에서 10분마다, 그리고 23:05에 한 번 탭 전체를 읽고 원장에 없는 회차를 찾습니다. 회차 키는 작업 ID, 날짜, 시간대이고 한 번만 있습니다. 같은 날의 두 번째 `수시`는 새 회차가 아닙니다.
- **월별 탭의 회차**: 날짜와 시간대가 같고 제목이 있는 행의 묶음입니다. 행 수가 5분 넘게 그대로이고 모든 행에 보고서 링크가 있으면 보냅니다. 링크가 없으면 처음 본 때부터 1시간 뒤 "아직 없음"으로 보냅니다. 보낸 뒤 바뀐 행은 다시 보내지 않습니다.
- **취업과 돈벌이의 회차**: 시간대 대신 `보고서ID`의 날짜와 시각(`RPT-YYYYMMDD-HHMM`)으로 구분하므로, 같은 날 오전에 두 번 실행해도 각각 한 회차입니다. 이미 보낸 회차를 다시 실행한 `-r2`의 새 항목은 보내지 않습니다. 항목은 `연결보고서ID`가 같은 행입니다. 로그 행은 항목을 모두 쓴 뒤에 써야 합니다.
- **메일과 Telegram**: Telegram은 한 통의 요약입니다. 건수와 중요도, 먼저 볼 5건의 한 문장, 나머지 제목(접힘), 분석 보고서 링크를 싣습니다. 메일은 전체 내용이며 개요(수집 구간, 건수, 중요도와 분류별 건수, 회차 메모), 먼저 볼 것, 분류별 상세로 된 보고서이고 항목마다 핵심 내용, 시사점, 출처, 키워드 등을 싣습니다. 싣는 열은 생성기의 `REPORT`가 소유합니다. `COLUMNS`에 없는 열은 선택이라 이름이 바뀌면 그 줄만 빠집니다. 길면 중요도가 낮은 항목부터 줄이고 줄인 건수를 적습니다.
- **보고서**: 브리핑 맨 위에 분석 보고서 링크를 넣습니다. 보고서 본문은 읽지 않습니다. 로그에 주소 없이 제목만 있으면 제목을 싣습니다. 사업화 브리핑에는 없습니다.
- **해가 바뀔 때**: 새 스프레드시트의 ID를 `drive_briefing.source_year`에 연도와 함께 미리 넣으면 그해 회차부터 새 파일을 읽습니다.
- **달이 바뀔 때**: 1일에는 새 달의 탭이 없어도 첫 회차를 기다리는 것으로 봅니다. 점검 시각까지 없으면 회차 누락으로 알립니다. 2일부터는 읽기 실패입니다. 말일 23시 5분 실행과 1일 07시 5분 실행이 지난달 탭을 읽어, 늦게 쓴 말일 회차를 보냅니다. 1일 07시 5분 뒤에 쓴 말일 회차는 보내지 않습니다.
- **기록만 하는 회차**: 처음 읽을 때 이미 있던 회차, 모든 행의 구간이 `[소급]`이나 `[시범]`으로 시작하는 회차, 어제보다 오래된 회차, 로그 탭이 있는 트래커의 0건. 0건이나 소급으로 기록한 회차에 나중에 표시 없는 행이 생기면 그때 보냅니다.
- **0건과 누락**: 0건 회차도 로그 행이 있으면 누락이 아닙니다. 국내·세계 뉴스는 `실행 로그` 탭에 그 시간대에 건너뜀을 뺀 마지막 기록이 0건이거나 건너뜀만 있으면 누락으로 보지 않습니다. 로그 탭이 있는 트래커만 `RUN_MISSING`으로 알리고, 월별 탭을 읽는 트래커는 "기록 없음(0건이거나 아직 쓰기 전일 수 있음)"으로 알립니다.
- **싣지 않는 열**: 취업과 돈벌이의 처우·금액 열은 읽어도 브리핑과 원장에 넣지 않습니다.
- **예비 메일**: 수집 쪽 Apps Script의 예비 메일은 이 원장을 모릅니다. 두 발송을 함께 켜면 같은 회차가 두 번 가므로, 예비 메일은 이 흐름을 끈 뒤에만 손으로 켭니다.
- **창 밖에 쓴 회차**: 다음 창이나 23시 5분에 찾습니다. 사업화는 월별 탭의 행을 다음 회차가 덮어쓰므로, 한 창 사이에 두 회차를 쓰면 앞 회차의 브리핑은 나가지 않습니다. 월별 탭의 회차는 두 번 읽어 행 수가 그대로인지 확인하므로, 23시 5분에 처음 본 것은 다음 날 07시대에 나갑니다.
- **`회차 로그` 탭**: 있으면 회차마다 가장 새 판의 `회차 키`와 `보고서 URL`을 원장에 남깁니다. [Vault 보고서 중계](../vault-export-relay/README.md)가 이것을 씁니다. 탭이 없으면 기다립니다.
- **임시 기준**: 트래커마다 `회차 로그` 탭이 생기면 회차 판정을 그 탭으로 바꿉니다.
- **회차가 아닌 행**: 사업화 로그의 `T0` 행(기간 지정·감사)과 맨 아래 합계 행.
- **발송 시각**: 메일은 `General Mail: Send`가 계정 예산 안에서 보냅니다. Telegram은 바로 보냅니다.

#### Security Boundary

- 시트 ID, 주소, 채팅 ID, 토큰은 저장소에 없습니다. 시트 ID는 운영 DB의 `drive_briefing.source`, `drive_briefing.source_year`에만 넣습니다. 편집기에서 노드에 직접 넣은 ID는 워크플로 백업이 `SET_AT_IMPORT`로 바꿉니다.
- 서비스 계정에는 시트마다 "뷰어"만 줍니다. n8n의 Google 자격은 쓰기 범위를 함께 요청하므로, 읽기 전용은 이 공유 권한이 보장합니다.
- 시트의 글은 신뢰하지 않습니다. SQL에는 값으로만 넘기고, Telegram HTML은 이스케이프합니다. 링크 칸에는 `https`만 싣지만, 제목과 요약에 든 주소는 글자 그대로 나가며, 메일에서는 `https` 주소를 누를 수 있습니다.

## Usage

### Prerequisites

- `research-mail`과 `general-mail`의 원장과 `General Mail: Send`가 운영 중이어야 합니다.
- 트래커의 월별 탭 이름과 열 이름을 바꾸지 않습니다. 사업화는 월별 탭의 행을 모두 쓴 뒤 로그 행을 씁니다. 나머지는 보고서를 먼저 만들고 링크를 포함한 행을 한꺼번에 씁니다.

### Selected Start

소스 검증: `python3 -m unittest tests.validation.test_n8n_drive_briefing`.

소유자 적용 순서(병합 뒤, 단계마다 승인):

1. Google Cloud에서 Sheets API를 켠 서비스 계정을 만들고, 트래커마다 그 계정을 "뷰어"로 공유합니다. n8n에 Google Service Account 자격으로 등록합니다.
2. n8n Postgres 자격이 쓰는 DB 역할로 `ledger.sql`을 실행합니다.
3. `drive_briefing.source`에 작업 ID와 시트 ID를 `enabled = false`로 넣습니다. `research_mail.telegram_destination`에는 작업 ID마다 채팅을 하나씩, 누락 경고용 `drive-missing`의 채팅도 넣습니다. 취업과 돈벌이는 각각 별도의 채팅을 씁니다.
4. 두 JSON을 비활성으로 import합니다. Sheets, Postgres 자격과 `Send Telegram (…)` 노드마다 봇 자격을 연결합니다. 봇은 그 작업의 채팅에 들어 있어야 합니다. 누락 경고 흐름의 `Send Slack (Missing)`에는 Slack 자격을 연결합니다.
5. 준비된 트래커만 `enabled = true`로 바꾸고 회차 흐름을 편집기에서 한 번 실행합니다. 이미 있던 회차는 모두 `backfill`이 되고 아무것도 발송되지 않아야 합니다.
6. 두 흐름을 활성화하고 다음 회차의 메일과 Telegram이 한 통씩 오는지 확인합니다.

## Checks

### Readiness

위 시험은 생성기와 JSON의 일치, 비활성, ID·주소 없음, 읽기 전용 작업, 회차 판별, 문구 길이와 이스케이프, 누락 판별을 검사합니다. `HYHOME_INTEGRATION=1`이면 네트워크 없는 일회용 PostgreSQL에서 원장의 중복 방지, 보류, 중단된 발송, 누락 경고 한 번을 확인합니다.

### Failure Handling

#### Runbook Links

- [n8n 독립 워크로드](../README.md)
- [일반 이메일](../general-mail/README.md)
- [연구 메일](../research-mail/README.md)

#### Observability and Recovery

실행 데이터를 저장하지 않습니다. 문제가 있으면 실행이 `DRIVE_BRIEFING <작업>:<이유> rounds:<건수>` 오류로 끝나고(누락 경고는 `DRIVE_BRIEFING missing alert <상태>`), 상태는 `drive_briefing.round`에서 봅니다.

| 상태 | 뜻 | 조치 |
| --- | --- | --- |
| `pending` | 항목 탭에 그 회차 행이 아직 없거나, 쓰는 중이거나, 보고서 링크를 기다림 | 26시간 뒤 `failed`로 닫힘. `reason`이 `read_failed`나 `columns_changed`면 탭을 읽지 못한 것이고, `no_rows`면 행이 없는 것 |
| `telegram_state = unknown` | 보냈는지 알 수 없음 | 채팅을 확인. 자동으로 다시 보내지 않음 |
| 오류의 `bad_run_key`, `bad_report_url` | `회차 로그`에 형식이 다른 키나 Google 문서가 아닌 주소가 있음 | 그 행을 고침. 키는 `<이름>-<YYYYMMDD>-<HHMM>-<시간대>[-rN]`이고 이름은 영문자와 숫자 60자까지, 시간대는 소문자, N은 99까지임. 브리핑은 먼저 발송됨 |
| 오류의 `unknown_slot`, `bad_date` | 회차를 찾는 탭에 모르는 시간대, 날짜와 맞지 않는 `보고서ID`, 없는 날짜가 있음 | 그 행을 고침. 다른 회차는 계속 처리됨 |
| `telegram_state = failed` | 거부됐거나 3회 실패 | 봇과 채팅을 확인 |

멈추려면 두 흐름을 비활성으로 바꿉니다. 원장은 지우지 않습니다. 지우면 지난 회차를 다시 기록해야 합니다.
