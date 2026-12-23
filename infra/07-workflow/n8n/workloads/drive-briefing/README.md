---
title: "Drive 회차 브리핑"
version: "1.0.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-24"
---

# Drive 회차 브리핑

## Service

### Purpose

예약 작업이 Google 스프레드시트 트래커에 쓰는 수집 회차를 읽어, 새 회차마다 "확인 전" 브리핑을 메일과 Telegram으로 보내고 정시 회차가 없으면 알립니다.

#### Scope

2026-12-24부터 사업화 트래커만 운영 중입니다. 두 뉴스 트래커는 `회차 로그` 탭이 생길 때까지 꺼 두며, 그동안 운영 n8n의 `Poll World`와 `Poll IT` 노드도 비활성입니다. Blog-data Gateway 제출은 보류 중이라 이 흐름에 없습니다.

#### Structure

- [generate_flows.py](generate_flows.py): 두 흐름의 생성기입니다. JSON은 직접 고치지 않습니다.
- [drive-briefing-rounds.json](drive-briefing-rounds.json): 회차 감시와 브리핑 발송입니다(비활성).
- [drive-briefing-missing.json](drive-briefing-missing.json): 누락 경고입니다(비활성).
- [ledger.sql](ledger.sql): 스키마 `drive_briefing`과 메일 템플릿 등록입니다. 다시 실행해도 됩니다.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| 회차 로그 탭 3개와 월별 탭(`YYYY-MM`) | 수집 예약 작업 | 두 흐름 | 서비스 계정, 읽기 전용. 필요한 열은 생성기의 `LAYOUT`과 `COLUMNS`가 소유 | 읽기 실패나 열 이름 변경은 실행 실패이며, 빈 날로 보지 않음 |
| `general_mail.submit(...)` | `drive_briefing.prepare_round` | 일반 이메일 원장 | 생산자 `n8n-ops`, 키 `drive-briefing:<job>:<날짜>:<시간대>`, 다음 날 23:59:59 KST 만료 | `accepted`·`duplicate` 밖의 답은 실행을 실패시키고 48시간 안에 다시 제출 |
| Telegram `sendMessage` | 두 흐름 | job별 채팅, 누락 경고 채팅 | `research_mail`의 채널 스위치·세대·채팅 표를 읽음 | 확실한 실패만 3회까지, 다음 실행(낮에는 30분마다)에서 재시도. 불명확한 결과는 다시 보내지 않음 |

#### Inputs and Outputs

| 작업 ID | 트래커 | 회차 로그 탭 | 누락 감시(KST) |
| --- | --- | --- | --- |
| `drive-world-news-briefing` | 국내·세계 뉴스 | `회차 로그` | 오전 10시, 오후 14시, 야간 20시 |
| `drive-it-news-briefing` | IT 뉴스 | `회차 로그` | 오전 10시, 오후 14시, 야간 20시 |
| `drive-business-ideas-briefing` | 사업화 아이템 | `외부탐색·수집로그` | T1 오전 회차만 10시 |
| `drive-email-dev` | 이메일 개발·IT | 없음(월별 탭으로 확인) | 오전 10시. 발송하지 않음 |

- **새 회차 찾기**: Trigger의 행은 쓰지 않습니다. 실행할 때마다 로그 탭 전체를 읽고 원장에 없는 회차를 찾습니다. 회차 키는 작업 ID, 날짜, 시간대이고 한 번만 있습니다.
- **기록만 하는 회차**: 처음 읽을 때 이미 있던 회차, `[소급]` 회차, 어제보다 오래된 회차, 0건, SKIP. 0건으로 기록한 회차에 나중에 항목이 있는 행이 생기면 그때 보냅니다.
- **회차가 아닌 행**: 사업화 로그의 `T0` 행(기간 지정·감사)과 맨 아래 합계 행.
- **발송 시각**: 메일은 `General Mail: Send`가 계정 예산 안에서 보냅니다. Telegram은 바로 보냅니다.

#### Security Boundary

- 시트 ID, 주소, 채팅 ID, 토큰은 저장소에 없습니다. 시트 ID는 운영 DB의 `drive_briefing.source`와 Trigger 노드에만 넣습니다. 워크플로 백업은 이 ID를 `SET_AT_IMPORT`로 바꾸고 편집기가 함께 저장한 시트 링크도 뺍니다.
- 서비스 계정에는 시트마다 "뷰어"만 줍니다. n8n의 Google 자격은 쓰기 범위를 함께 요청하므로, 읽기 전용은 이 공유 권한이 보장합니다.
- 시트의 글은 신뢰하지 않습니다. SQL에는 값으로만 넘기고, Telegram HTML은 이스케이프합니다. 링크 칸에는 `https`만 싣지만, 제목과 요약에 든 주소는 글자 그대로 나갑니다.

## Usage

### Prerequisites

- `research-mail`과 `general-mail`의 원장과 `General Mail: Send`가 운영 중이어야 합니다.
- 두 뉴스 트래커에 `회차 로그` 탭이 필요합니다. 머리글은 `수집일`, `시간대`, `수집 구간`, `상태`, `건수`이고, 이 행은 월별 탭의 행을 모두 쓴 뒤 마지막에 씁니다. 탭을 만들기 전에는 그 트래커를 켜지 않습니다.

### Selected Start

소스 검증: `python3 -m unittest tests.validation.test_n8n_drive_briefing`.

소유자 적용 순서(병합 뒤, 단계마다 승인):

1. Google Cloud에서 Sheets API를 켠 서비스 계정을 만들고, 트래커마다 그 계정을 "뷰어"로 공유합니다. n8n에 Google Service Account 자격으로 등록합니다.
2. n8n Postgres 자격이 쓰는 DB 역할로 `ledger.sql`을 실행합니다.
3. `drive_briefing.source`에 작업 ID와 시트 ID를 `enabled = false`로 넣습니다. `research_mail.telegram_destination`에는 세 작업 ID와 누락 경고용 `drive-missing`의 채팅을 넣습니다.
4. 두 JSON을 비활성으로 import합니다. Sheets, Postgres, Telegram 자격을 연결하고 Trigger 3개에서 문서와 회차 로그 탭을 고릅니다. Trigger는 탭 이름을 받지 않으므로, 소스에는 둘 다 `SET_AT_IMPORT`로 비어 있습니다.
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
| `pending` | 월별 탭에 그 회차 행이 아직 없음 | 26시간 뒤 `failed`로 닫힘. `reason`이 `read_failed`나 `columns_changed`면 탭을 읽지 못한 것이고, `no_rows`면 행이 없는 것 |
| `telegram_state = unknown` | 보냈는지 알 수 없음 | 채팅을 확인. 자동으로 다시 보내지 않음 |
| 오류의 `unknown_slot`, `bad_date` | 로그 탭에 모르는 시간대나 없는 날짜가 있음 | 그 행을 고침. 다른 회차는 계속 처리됨 |
| `telegram_state = failed` | 거부됐거나 3회 실패 | 봇과 채팅을 확인 |

멈추려면 두 흐름을 비활성으로 바꿉니다. 원장은 지우지 않습니다. 지우면 지난 회차를 다시 기록해야 합니다.
