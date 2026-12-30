---
title: "Vault 보고서 중계"
version: "1.0.16"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-30"
---

# Vault 보고서 중계

## Service

### Purpose

트래커의 `회차 로그`가 가리키는 분석 보고서(Google 문서)를 Markdown으로 받아 Blog-data Gateway의 대기열로 넘깁니다. Windows의 수신 앱이 그 대기열을 읽어 vault에 씁니다.

#### Scope

보고서 중계는 2026-12-26부터, 개인 보고서 중계는 2026-12-29부터 운영 중입니다. 학습 노트 중계는 소스만 있고 아직 켜지 않았습니다. 세 흐름은 vault에 직접 쓰지 않고 vault 폴더도 마운트하지 않습니다.

#### Structure

- [generate_flows.py](generate_flows.py): 흐름의 생성기입니다. JSON은 직접 고치지 않습니다.
- [vault-export-relay.json](vault-export-relay.json): 중계 흐름입니다(비활성).
- [study-note-relay.json](study-note-relay.json), [notes.sql](notes.sql): 학습 노트 중계 흐름(비활성)과 그 원장 `vault_note`입니다. 아래 [학습 노트](#학습-노트)를 봅니다.
- [Drive 회차 브리핑의 ledger.sql](../drive-briefing/ledger.sql): 회차 키마다 보고서와 전달 상태를 담는 원장 `drive_briefing.report`, 켜기 스위치 `drive_briefing.relay`입니다.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `drive_briefing.due_exports`, `record_export` | Drive 회차 브리핑 흐름 | 중계 흐름 | 회차 키마다 보고서 하나. `-rN`도 따로 하나 | 상태는 원장에만 있고 흐름은 기억하지 않음 |
| Google Drive API 폴더 목록, 문서 정보와 Markdown 내보내기 | 분석 보고서와 그 폴더 | 중계 흐름 | 서비스 계정, 범위 `drive.readonly`인 별도 자격 | 문서 하나의 문제는 그 회차만, 나머지는 실행을 끝내고 다음에 다시 |
| `POST http://blog-ingestion:8787/v1/drive-exports` | 중계 흐름 | Blog-data Gateway | 내부망, 생산자 `drive-export`의 `drive_submit` Bearer. 요청은 `Check Text` 노드가 소유. `result`가 `accepted`, `duplicate`, `held`이면 최종 답. `superseded`는 그 보고서의 실패로 기록 | 연결 실패만 바로 3회까지. 503을 포함한 그 밖의 답은 다음 실행에서 다시 보냄 |
| Prometheus `GET /api/v1/query` | `prometheus:9090` (obs_net) | 중계 흐름 | Gateway 지표의 `written` 건수, 수신기 신호의 백업 값 세 개(최근 14일의 마지막 값)를 한 번에 읽어 원장에 남김. Gateway의 지표 주소는 n8n에서 닿지 않음 | 반영 수를 읽지 못하면 메일에 "반영 확인 못 함"으로 적음. 백업 값이 없으면 앞의 값을 그대로 둠 |
| `drive_briefing.vault_note()` | 원장 | Drive 회차 브리핑의 메일, 텔레그램에는 첫 줄만 | 지난 메일 뒤의 반영·보류·거절 수, 지금의 백업 상태, 검증 실패 | 중계를 켜기 전에는 아무것도 붙이지 않음 |

#### Inputs and Outputs

- **실행 시각**: 브리핑 흐름의 창과 같고 3분씩 늦습니다(07:08~10:58, 13:08~14:58, 19:08~20:58의 10분마다, 23:08, 23:18). 방금 등록된 보고서를 같은 회차에 보내기 위해서입니다. 한 번에 40회차까지이고, 5분이 지나면 새 보고서를 시작하지 않습니다.
- **보는 순서**: 기다리는 회차를 먼저, 그다음 지난 30일의 실패하거나 보류된 회차와 지난 7일의 모든 회차를 봅니다. 7일이 지난 뒤 한 번 더 보고 나서야 그만 봅니다. Gateway나 Google이 답하지 않은 것은 본 것으로 치지 않으며, 30일까지 계속 봅니다. 문서의 수정 시각이 바뀐 것만 본문을 받습니다. 바뀌지 않은 문서는 다시 받아도 같습니다. 2026-12-30에 이미 전달한 보고서 5건을 두 번씩 받아 보니 SHA-256이 서로 같고 전달할 때의 값과도 같았습니다.
- **보내는 기준**: 본문의 SHA-256이 마지막으로 최종 답을 받은 값과 다르면 보냅니다. 예전 내용으로 되돌린 문서도 다시 보냅니다.
- **재실행**: `-r2` 같은 재실행은 첫 보고서에 덧붙는 별도의 보고서이므로 둘 다 보냅니다(2026-12-25 소유자 결정). 메일과 Telegram은 다시 보내지 않습니다.
- **보내기 전 검사**: `회차 로그`의 행은 여섯 열이 있고, 회차 키가 `-am`·`-pm`·`-night`·`-adhoc`(과 `-r2` 이상)으로 끝나고, 시간대가 `am`·`pm`·`night`이고, 수집 구간이 `[2026-12-25 07:00, 2026-12-25 13:00) KST` 모양이고, 보고서 URL이 Google 문서여야 합니다. 문서는 첫 줄의 `run_id`가 회차 키와 같고, 상위 폴더를 확인할 수 있으며 그 가운데 `_archive`가 없어야 합니다. 서비스 계정에 공유된 폴더까지만 볼 수 있으므로 `_archive`는 공유한 폴더 안에 두어야 합니다. 하나라도 어긋나면 보내지 않습니다. 한 문서를 두 회차 키가 가리키면 먼저 적힌 행만 보냅니다.
- **메일의 한 줄**: 중계를 켜면 다음 브리핑 메일 끝에 `vault: 반영 n · 보류 n · 거절 n`과 `검증 실패: <이유> <회차 키>`를 붙입니다. 지난 메일 뒤에 생긴 것만 싣고, 검증 실패는 열 건까지 적고 나머지는 건수로 적습니다. 회차 키 자체를 읽을 수 없는 행은 메일이 아니라 브리핑 실행의 오류로 알립니다. 반영은 수신 앱이 vault에 쓴 수, 거절은 중계나 Gateway가 보내지 못한 수입니다. vault 백업이 남긴 노트가 있으면 `백업 멈춤 n건`을, 다른 이유로 실패했으면 `백업 실패(도구 없음)`, `백업 실패(올리기 실패)`, `백업 실패(오류)`를, 약속에 없는 숫자가 오면 `백업 실패(알 수 없는 값)`을, 마지막 백업이 마지막 확인 때 26시간보다 오래됐으면 `백업 안 돎`을 같은 줄에 붙입니다. 백업은 밤 23시 50분에 돌고 중계의 첫 확인은 7시 8분이라, 그 전에 나가는 7시 5분 브리핑에는 전날 확인한 상태가 실립니다. 백업 신호가 한 번도 오지 않았으면 적지 않습니다. 신호는 하루에 한 번만 오므로, 백업은 돌았는데 신호가 전달되지 않은 날에도 다음 신호까지 `백업 안 돎`으로 나옵니다. 텔레그램에는 이 줄만 붙이고 검증 실패는 붙이지 않습니다.
- **같은 날 같은 시간대의 두 번째 회차**: 수시 회차가 둘이면 뒤 회차의 시간대에 시각을 붙여(`adhoc1630`) 따로 보냅니다. 사업화의 추가 수집에는 언제나 시각을 붙입니다. 브리핑의 회차는 바뀌지 않습니다.
- **한 번에 40건**: 하루 열 회차쯤이면 지난 7일이 70건 정도라, 두 번에 한 번꼴로 모두 봅니다. Drive API 할당량은 사용자 한 명에 분당 325,000단위이고 내보내기 한 번이 200단위라(2026-12-25 확인), 40건에 두 번씩 요청해도 16,000단위를 넘지 않습니다.
- **알려진 한계**: 언제나 시간을 넘기는 보고서 하나가 있으면 이미 보낸 보고서의 정정을 보지 못합니다. 30일 동안 답을 받지 못한 보낸 보고서와, 쓰다가 없어진 `회차 로그` 탭은 알리지 않습니다.
- **대기열**: 당분간 Gateway의 것을 씁니다. Kafka나 더 가벼운 대기열은 나중에 검토합니다(소유자 결정).
- **`held`**: Gateway가 비밀값이나 개인정보로 의심해 본문을 버린 것입니다. Gateway 지표에서 봅니다. 30일 안에 문서를 고치면 다시 보냅니다. 메일함 주소가 든 Gmail 링크도 이 이유로 보류되므로 문서에는 주소를 뺀 링크를 씁니다.

#### 학습 노트

`Vault Export: Study Notes`는 학습 트래커 네 개(`civil`, `english`, `ai`, `cs`)의 `회차 로그`와 `노트 목록`을 직접 읽어 `POST /v1/drive-notes`로 넘깁니다. 문서를 보는 단계부터는 보고서 중계와 같은 노드를 쓰고, 원장과 스위치는 따로라 서로 멈추게 하지 않습니다. 계약은 [SPEC-0009](../../../../../docs/03.specs/README.md)가 소유합니다.

- **실행 시각**: 매시 25분(06:25~23:25)입니다. 한 번에 40건까지입니다.
- **보내는 조건**: 회차 키가 `회차 로그`에 있고, 노트 키가 정한 모양이고(공무원은 과목 `LAW`·`ADM`·`KOR`·`ENG`, 종류가 `review`·`mock`·`exam`이면 `ALL`도), 주소가 Google 문서이고, 문서 첫 줄의 `run_id`가 회차 키와 같고, `_archive` 아래가 아니어야 합니다. `회차 로그`의 건수와 그 회차의 행 수도 같아야 하며, 다르면 그 회차는 한 건도 보내지 않습니다. 회차 키의 날짜가 2026-12-26보다 이르면 보지 않습니다.
- **기다림**: 제목이 `[예정]`으로 시작하면 실패로 치지 않고 다음에 다시 봅니다.
- **제목만 바뀐 문서**는 다시 보내지 않습니다. `held`인 노트만 예외로, 제목을 고치면 풀릴 수 있어 실행마다 다시 보냅니다.
- **다른 이름의 회차 키**(`eng-`, `csce-` 등)는 바꿔 보내지 않습니다. 0건이면 무시하고 1건 이상이면 알립니다.

#### 개인 보고서

`Vault Export: Personal Reports`([personal-report-relay.json](personal-report-relay.json), 비활성)는 아침 브리핑, 일일 회고, 주간 회고의 트래커 세 개에서 `회차 로그`를 읽어 보고서 대기열(`POST /v1/drive-exports`)로 넘깁니다. 원장은 학습 노트와 같은 [notes.sql](notes.sql)이고, 흐름과 스위치, 알림은 서로 나뉩니다.

- **vault에만 넣습니다.** 새 회차의 요약 메일과 Telegram은 나가지 않습니다. 브리핑 원장에 넣지 않는 이유입니다. 실패와 보류는 회차 키와 이유만 알립니다.
- **고르는 회차 키**: `brief-YYYYMMDD-0710-am`, `daily-review-YYYYMMDD-2000-night`, `weekly-review-YYYYMMDD-2100-night`와 그 `-r2` 이상입니다. 다른 행과 옛 키는 실패로 치지 않고 건너뜁니다.
- **건수가 0이고 주소가 빈 행**은 보낼 문서가 없는 정상 회차입니다. 1건 이상인데 주소가 없으면 `bad_url`로 알립니다.
- **실행 시각**은 보고서 중계와 같아, 07:18, 20:08, 23:08 실행부터 각각 가져갑니다.

#### Security Boundary

- 문서 ID, 주소, 토큰은 저장소에 없습니다. 문서 ID는 운영 DB의 `drive_briefing.report`와 `drive_briefing.round`에 있습니다.
- 서비스 계정에는 보고서 폴더만 "뷰어"로 줍니다. 이 흐름의 Google 자격은 읽기 범위만 요청합니다.
- 보고서에 서명하지 않습니다(소유자 결정). 제출은 내부망에서만 할 수 있고, 조회와 확인(ACK) 경로는 Windows 호스트의 주소 하나만 허용합니다.
- 오류에는 회차 키와 이유만 싣습니다. 보고서 본문은 n8n에 남지 않고, Gateway의 DB와 그 백업에 남습니다.

## Usage

### Prerequisites

- Blog-data의 tag `ingestion-gateway-a7be17e694`나 그 뒤의 tag로 Gateway 이미지를 바꾼 뒤여야 합니다. 이 tag부터 `-r2`를 첫 보고서와 따로 보관하고, 문서 첫 줄의 `run_id`가 회차 키와 다르면 거절합니다(400 `RUN_ID_MISMATCH`). 이전 tag에서는 `-r2`가 대기 중인 첫 보고서를 지웁니다.
- 작업별 번들 폴더(보고서와 `_archive`가 함께 있는 폴더)를 서비스 계정에 폴더째 공유해야 합니다. 파일만 공유하면 상위 폴더를 확인할 수 없어 보내지 않습니다.
- `회차 로그`의 옛 행도 위 모양으로 고친 뒤여야 합니다. 고치지 않은 행은 검증 실패로 알립니다.
- [Drive 회차 브리핑](../drive-briefing/README.md)의 새 원장(`drive_briefing.report`)과 흐름, [오류 알림](../error-alert/README.md)이 운영 중이어야 합니다.
- 서비스 계정의 Google Cloud 프로젝트에 Drive API가 켜져 있어야 합니다.

### Selected Start

소스 검증: `python3 -m unittest tests.validation.test_n8n_vault_export_relay tests.validation.test_n8n_study_note_relay`.

소유자 적용 순서(단계마다 승인):

1. 새 tag로 Compose의 이미지 핀을 바꾸는 PR을 병합합니다. RUN-0053의 Gateway 절에 따라 백업하고 새 이미지로 바꿉니다. 메일 수집이 그대로인지 확인합니다.
2. [Gateway 설정](../blog-gateway/README.md)의 `planned_route_producers` 세 권한을 `gateway_route_producers`로 옮기는 PR을 병합하고 운영 설정에 더합니다. 새 이미지가 뜬 뒤에만 합니다. 권한마다 토큰을 따로 만듭니다.
3. 보고서 폴더를 서비스 계정에 "뷰어"로 공유합니다. n8n에 같은 계정으로 Google Service Account 자격을 하나 더 만들고, HTTP Request 노드에서 쓰도록 켠 뒤 범위를 `https://www.googleapis.com/auth/drive.readonly` 하나로 둡니다.
4. JSON을 비활성으로 import합니다. Postgres, 위 Google 자격, `drive_submit` 토큰의 Header Auth 자격을 연결합니다.
5. 2026-12-24의 옛 `-r2` 회차 세 개를 아래 SQL로 표시합니다. 같은 문서를 가리키던 키가 추가 수집 키로 바뀐 것이고, 새 원장은 `회차 로그`에 있는 키만 보내므로 옛 키는 전달되지 않습니다.
6. 흐름을 활성화한 뒤 `drive_briefing.relay`에 `enabled = true` 행을 넣습니다.
7. 다음 실행 뒤 원장의 `export_state`와 Gateway의 대기 건수를 확인합니다.

```sql
UPDATE drive_briefing.round SET reason = 'replaced_by_adhoc', updated_at = now()
 WHERE round_date = '2026-12-24' AND state = 'backfill' AND run_key ~ '-am-r2$'
   AND job_id IN ('drive-business-ideas-briefing', 'drive-jobs-briefing', 'drive-money-briefing');
```

#### 학습 노트 중계 켜기

`노트 목록` 탭과 문서 첫 줄이 준비되고 blog-data가 수신 준비를 알린 뒤에 합니다. 단계마다 승인받습니다. 새 토큰은 필요 없습니다.

1. 학습 트래커와 노트 폴더를 서비스 계정에 "뷰어"로 공유하고, 그 Google Cloud 프로젝트에 Sheets API가 켜져 있는지 확인합니다.
2. `research_mail` DB에서 n8n Postgres 자격의 역할로 [notes.sql](notes.sql)을 한 트랜잭션(`psql -1 -v ON_ERROR_STOP=1`)으로 실행합니다. 다시 실행해도 됩니다.
3. `study-note-relay.json`을 비활성으로 import하고, 보고서 중계와 같은 자격 세 개(Postgres, 읽기 전용 Google, `drive_submit` Header Auth)를 연결한 뒤 활성화합니다.
4. 트래커 하나를 넣고 켭니다. ID는 이 DB에만 둡니다.

   ```sql
   INSERT INTO vault_note.source (job_id, document_id, enabled) VALUES ('<작업>', '<스프레드시트 ID>', true);
   ```

5. 다음 실행 뒤 `vault_note.note`의 상태와 Gateway의 `blog_ingestion_drive_notes`를 확인하고, vault에 노트가 생긴 뒤 나머지를 켭니다.

멈추려면 `vault_note.source`의 `enabled`를 `false`로 바꿉니다. 대기열에 있는 노트는 남습니다.

#### 개인 보고서 중계 켜기

blog-data가 수신 준비를 알린 뒤에 합니다. 단계마다 승인받습니다. 트래커 ID와 보고서 내용은 저장소, 이슈, 로그에 남기지 않습니다.

1. 트래커 세 개와 보고서 폴더를 서비스 계정에 "뷰어"로 공유합니다. 다른 개인 자료가 있는 상위 폴더는 공유하지 않습니다.
2. 원장은 위 학습 노트의 2단계와 같습니다.
3. `personal-report-relay.json`을 비활성으로 import하고 같은 자격 세 개를 연결한 뒤 활성화합니다.
4. `vault_note.source`에 `brief`를 먼저 넣고 켭니다. `daily-review`와 `weekly-review`는 `enabled`를 `false`로 넣습니다.
5. 다음 실행 뒤 `vault_note.note`의 상태와 Gateway의 `blog_ingestion_drive_exports`를 확인하고, vault에 보고서가 생긴 뒤 나머지를 켭니다.

```sql
UPDATE vault_note.source SET enabled = true WHERE job_id = '<작업>';
```

멈출 때는 같은 문장에 `false`를 넣습니다. 고친 뒤에도 실패로 남은 보고서는 아래 문장으로 다시 보냅니다.

```sql
UPDATE vault_note.note SET export_state = 'new', doc_modified = NULL, export_since = now() WHERE run_key = '<회차 키>' AND invalid IS NULL;
```

브리핑 메일의 `vault: 반영 n`은 Gateway 대기열 전체의 수입니다. 이 중계를 켜면 개인 보고서도 함께 셉니다.

## Checks

### Readiness

위 시험은 생성기와 JSON의 일치, 비활성, ID·주소 없음, 문서 변경 판별, 폴더와 `run_id` 검사, 요청 내용, 답의 판별을 합성 자료로 검사합니다. 원장 함수는 Drive 회차 브리핑의 시험이 일회용 PostgreSQL에서 검사합니다. 실제 n8n, Google, Gateway로 실행한 결과는 이 시험이 아니라 RUN-0053의 미검증 항목과 SPEC-0009의 Task에 있습니다.

### Failure Handling

#### Runbook Links

- RUN-0053: `docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`
- [Blog-data Gateway 설정](../blog-gateway/README.md)
- [오류 알림](../error-alert/README.md)

#### Observability and Recovery

실행 데이터를 저장하지 않습니다. 실패한 회차가 있거나 한 시간 넘게 기다리는 회차가 있으면 실행이 `VAULT_RELAY <회차 키 또는 late> <이유>` 오류로 끝납니다. 같은 문제는 하루에 한 번만 실행을 실패시키고, 30일이 지난 회차는 알리지 않습니다. 상태는 `drive_briefing.report`의 `export_state`, `attempts`, `last_error`에서 봅니다.

| 이유 | 뜻 | 조치 |
| --- | --- | --- |
| `superseded` | 트래커가 가리키는 문서보다 새것을 Gateway가 이미 받았음. 트래커의 링크를 더 오래된 문서로 바로잡았을 때 생김. 바로 `failed` | 링크가 맞으면 그 문서를 한 번 수정함. 다음 실행에서 보내고 vault의 문서가 바뀜. 링크가 틀렸으면 트래커를 고침 |
| `bad_columns`, `bad_key`, `bad_slot`, `bad_span`, `bad_url` | `회차 로그`의 열, 회차 키, 시간대, 수집 구간, 보고서 URL이 정한 모양이 아님. 보내지 않음 | 트래커의 그 행을 고치면 다음 브리핑 실행이 다시 읽음 |
| `doc_twice` | 다른 회차 키가 이미 같은 문서를 가리킴. 뒤에 적힌 행은 보내지 않음 | 맞는 문서로 고치거나 그 행의 주소를 비움 |
| `no_run_id`, `wrong_run_id` | 문서 첫 줄에 `run_id: <회차 키>`가 없거나 다름. `-rN`까지 같아야 함 | 문서의 첫 줄을 고침 |
| `archived`, `folder_unknown` | 문서가 `_archive` 아래에 있거나 상위 폴더를 볼 수 없음 | 폴더를 서비스 계정에 공유하거나 문서를 옮김. 실행마다 다시 봄 |
| `no_bundle` | 작업에 정해진 vault 폴더가 없음. 바로 `failed` | `generate_flows.py`의 `BUNDLES`에 작업을 넣고 흐름을 교체하면 다음 실행에서 보냄 |
| `doc_unreadable`, `doc_unusable`, `doc_empty` | 문서를 읽을 수 없거나 문서가 아니거나 비어 있음. 연속 7번째에 `failed`. 그 뒤에도 계속 시도하며 읽히면 풀림 | 폴더 공유와 `회차 로그`의 주소를 확인 |
| `gateway_500` | 그 보고서에서 Gateway가 실패함. 위와 같이 셈 | Gateway 로그를 확인 |
| `too_large`, `refused_<코드>` | 그 보고서만 보낼 수 없음. 바로 `failed` | 문서를 고치면 다시 봄. 문서가 아니라 Gateway 쪽 문제였다면 그것을 고친 뒤 그 회차의 `export_state`를 `new`, `doc_modified`를 NULL로 바꿈. 다른 회차는 계속 처리됨 |
| `drive_<코드>`, `drive_folders_<이유>`, `gateway_<코드>`, `..._no_answer` | Google이나 Gateway가 받지 못함. 한 시간 넘으면 `late`로 알림 | 자격, Gateway 상태와 토큰을 확인 |

학습 노트의 오류는 `VAULT_RELAY <회차 키>/<노트 키> <이유>`나 `VAULT_RELAY <작업> <이유>`입니다. 위 표에 더해 다음 이유가 있습니다. 상태는 `vault_note.note`와 `vault_note.source`에서 봅니다.

| 이유 | 뜻 | 조치 |
| --- | --- | --- |
| `no_tab`, `columns_changed` | 두 탭 가운데 하나가 없거나 열 이름이 바뀜. 그 트래커의 노트는 그대로 둠 | 탭과 첫 줄을 고침 |
| `read_<코드>`, `read_no_answer` | Google이 답하지 않음. 두 번째 실행부터 알림 | 공유, 자격, Sheets API를 확인 |
| `bad_run_key`, `bad_note_key` | 회차 키나 노트 키가 정한 모양이나 이름이 아님 | 트래커의 그 행을 고침 |
| `bad_count` | `회차 로그`의 건수와 `노트 목록`의 행 수가 다름. 그 회차는 한 건도 보내지 않음. 이미 보낸 노트는 그대로 두지만 정정도 멈춤 | 빠진 행을 넣거나 건수를 고치면 다음 실행에서 보냄. 오래된 노트도 한 번 더 봄 |
| `no_round` | `노트 목록`의 회차 키가 `회차 로그`에 없음. 로그를 나중에 쓰므로 두 번째 실행부터 알림 | 회차 로그에 행을 넣거나 키를 고침 |
| `key_twice` | 같은 두 키의 행이 둘이거나, `-rN`이 아닌 다른 회차가 같은 노트 키를 씀. 모두 보내지 않음 | 맞는 행만 남기거나 새 노트 키를 씀 |
| `doc_twice` | 같은 회차의 다른 행이나 앞에 적힌 회차가 같은 문서를 가리킴. 같은 회차의 행은 모두, 다른 회차면 뒤의 행을 보내지 않음 | 맞는 행만 남김 |
| `bad_title` | 제목이 없거나 200자를 넘음 | 문서 제목을 고침 |
| `held` | Gateway가 비밀값이나 개인정보로 의심해 본문을 버림 | 문서나 제목에서 그 글을 고치면 다시 보냄 |

7일이 지난 회차의 문서를 고쳐 다시 보내려면 그 행의 `export_state`를 `new`로 바꿉니다. 같은 문서로 `-rN` 행을 새로 만들면 `doc_twice`가 됩니다.

```sql
UPDATE drive_briefing.report SET export_state = 'new', doc_modified = NULL, export_since = now() WHERE run_key = '<회차 키>';
```

멈추려면 `drive_briefing.relay`의 `enabled`를 `false`로 바꿉니다. 흐름만 비활성으로 바꾸면 브리핑 끝 줄에 마지막으로 확인한 백업 상태가 계속 나옵니다.
