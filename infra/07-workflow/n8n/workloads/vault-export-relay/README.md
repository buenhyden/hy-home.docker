---
title: "Vault 보고서 중계"
version: "1.0.5"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-25"
---

# Vault 보고서 중계

## Service

### Purpose

트래커의 `회차 로그`가 가리키는 분석 보고서(Google 문서)를 Markdown으로 받아 Blog-data Gateway의 대기열로 넘깁니다. Windows의 수신 앱이 그 대기열을 읽어 vault에 씁니다.

#### Scope

소스만 있고 아직 켜지 않았습니다. 재실행 덧붙임과 보내기 전 검사를 넣기 전에는 켜지 않습니다. 이 흐름은 vault에 직접 쓰지 않고 vault 폴더도 마운트하지 않습니다.

#### Structure

- [generate_flows.py](generate_flows.py): 흐름의 생성기입니다. JSON은 직접 고치지 않습니다.
- [vault-export-relay.json](vault-export-relay.json): 중계 흐름입니다(비활성).
- [Drive 회차 브리핑의 ledger.sql](../drive-briefing/ledger.sql): 회차마다 보고서와 전달 상태를 담는 원장, 켜기 스위치 `drive_briefing.relay`입니다.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `drive_briefing.due_exports`, `record_export` | Drive 회차 브리핑 흐름 | 중계 흐름 | 회차마다 가장 새 판의 보고서 하나 | 상태는 원장에만 있고 흐름은 기억하지 않음 |
| Google Drive API 문서 정보와 Markdown 내보내기 | 분석 보고서 | 중계 흐름 | 서비스 계정, 범위 `drive.readonly`인 별도 자격 | 문서 하나의 문제는 그 회차만, 나머지는 실행을 끝내고 다음에 다시 |
| `POST http://blog-ingestion:8787/v1/drive-exports` | 중계 흐름 | Blog-data Gateway | 내부망, 생산자 `drive-export`의 `drive_submit` Bearer. 요청은 `Check Text` 노드가 소유. `result`가 `accepted`, `duplicate`, `held`이면 최종 답. `superseded`는 그 보고서의 실패로 기록 | 연결 실패만 바로 3회까지. 503을 포함한 그 밖의 답은 다음 실행에서 다시 보냄 |

#### Inputs and Outputs

- **실행 시각**: 브리핑 흐름의 창과 같고 3분씩 늦습니다(07:08~10:58, 13:08~14:58, 19:08~20:58의 10분마다, 23:08, 23:18). 방금 등록된 보고서를 같은 회차에 보내기 위해서입니다. 한 번에 40회차까지이고, 5분이 지나면 새 보고서를 시작하지 않습니다.
- **보는 순서**: 기다리는 회차를 먼저, 그다음 지난 30일의 실패한 회차와 지난 7일의 모든 회차를 봅니다. 문서의 수정 시각이 바뀐 것만 본문을 받습니다.
- **보내는 기준**: 본문의 SHA-256이 마지막으로 최종 답을 받은 값과 다르면 보냅니다. 예전 내용으로 되돌린 문서도 다시 보냅니다.
- **재실행**: 소유자는 `-r2` 같은 재실행이 첫 보고서에 덧붙는 것으로 정했습니다(2026-12-25). 지금 소스는 아직 회차마다 가장 새 보고서 하나만 보내므로, 이것을 고치기 전에는 흐름을 켜지 않습니다. 메일과 Telegram은 다시 보내지 않습니다.
- **같은 날 같은 시간대의 두 번째 회차**: 수시 회차가 둘이면 뒤 회차의 시간대에 시각을 붙여(`adhoc1630`) 따로 보냅니다. 사업화의 추가 수집에는 언제나 시각을 붙입니다. 브리핑의 회차는 바뀌지 않습니다.
- **아직 기다리는 트래커**: 이메일 개발·IT. `회차 로그` 탭은 있으나 행이 없습니다(2026-12-25 17시 기준).
- **`held`**: Gateway가 비밀값이나 개인정보로 의심해 본문을 버린 것입니다. 다시 보내지 않으며 Gateway 지표에서 봅니다.

#### Security Boundary

- 문서 ID, 주소, 토큰은 저장소에 없습니다. 문서 ID는 운영 DB의 `drive_briefing.round`에 있습니다.
- 서비스 계정에는 보고서 폴더만 "뷰어"로 줍니다. 이 흐름의 Google 자격은 읽기 범위만 요청합니다.
- 오류에는 회차 키와 이유만 싣습니다. 보고서 본문은 n8n에 남지 않고, Gateway의 DB와 그 백업에 남습니다.

## Usage

### Prerequisites

- Blog-data의 tag `ingestion-gateway-a7be17e694`나 그 뒤의 tag로 Gateway 이미지를 바꾼 뒤여야 합니다. 이 tag부터 `-r2`를 첫 보고서와 따로 보관하고, 문서 첫 줄의 `run_id`가 회차 키와 다르면 거절합니다(400 `RUN_ID_MISMATCH`). 이전 tag에서는 `-r2`가 대기 중인 첫 보고서를 지웁니다.
- 이 흐름이 재실행을 따로 보내고, 보내기 전에 회차 키와 폴더를 검사하도록 바뀐 뒤여야 합니다. 그 전에 켜면 `-r2`가 생긴 회차의 첫 보고서가 vault에 가지 않고 오류도 나지 않습니다.
- [Drive 회차 브리핑](../drive-briefing/README.md)의 새 원장과 흐름, [오류 알림](../error-alert/README.md)이 운영 중이어야 합니다.
- 서비스 계정의 Google Cloud 프로젝트에 Drive API가 켜져 있어야 합니다.

### Selected Start

소스 검증: `python3 -m unittest tests.validation.test_n8n_vault_export_relay`.

소유자 적용 순서(단계마다 승인):

1. 새 tag로 Compose의 이미지 핀을 바꾸는 PR을 병합합니다. RUN-0053의 Gateway 절에 따라 백업하고 새 이미지로 바꿉니다. 메일 수집이 그대로인지 확인합니다.
2. [Gateway 설정](../blog-gateway/README.md)의 `planned_route_producers` 세 권한을 `gateway_route_producers`로 옮기는 PR을 병합하고 운영 설정에 더합니다. 새 이미지가 뜬 뒤에만 합니다. 권한마다 토큰을 따로 만듭니다.
3. 보고서 폴더를 서비스 계정에 "뷰어"로 공유합니다. n8n에 같은 계정으로 Google Service Account 자격을 하나 더 만들고, HTTP Request 노드에서 쓰도록 켠 뒤 범위를 `https://www.googleapis.com/auth/drive.readonly` 하나로 둡니다.
4. JSON을 비활성으로 import합니다. Postgres, 위 Google 자격, `drive_submit` 토큰의 Header Auth 자격을 연결합니다.
5. 흐름을 활성화한 뒤 `drive_briefing.relay`에 `enabled = true` 행을 넣습니다.
6. 다음 실행 뒤 원장의 `export_state`와 Gateway의 대기 건수를 확인합니다.

## Checks

### Readiness

위 시험은 생성기와 JSON의 일치, 비활성, ID·주소 없음, 문서 변경 판별, 요청 내용, 답의 판별을 합성 자료로 검사합니다. 원장 함수는 Drive 회차 브리핑의 시험이 일회용 PostgreSQL에서 검사합니다. 실제 n8n, Google, Gateway로는 아직 실행하지 않았습니다.

### Failure Handling

#### Runbook Links

- RUN-0053: `docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`
- [Blog-data Gateway 설정](../blog-gateway/README.md)
- [오류 알림](../error-alert/README.md)

#### Observability and Recovery

실행 데이터를 저장하지 않습니다. 실패한 회차가 있거나 한 시간 넘게 기다리는 회차가 있으면 실행이 `VAULT_RELAY <회차 키 또는 late> <이유>` 오류로 끝납니다. 같은 문제는 하루에 한 번만 실행을 실패시키고, 30일이 지난 회차는 알리지 않습니다. 상태는 `drive_briefing.round`의 `export_state`, `attempts`, `last_error`에서 봅니다.

| 이유 | 뜻 | 조치 |
| --- | --- | --- |
| `superseded` | 트래커가 가리키는 문서보다 새것을 Gateway가 이미 받았음. 트래커의 링크를 더 오래된 문서로 바로잡았을 때 생김. 바로 `failed` | 링크가 맞으면 그 문서를 한 번 수정함. 다음 실행에서 보내고 vault의 문서가 바뀜. 링크가 틀렸으면 트래커를 고침. 같은 회차의 더 높은 `-rN`이 이미 갔으면 수정해도 풀리지 않으므로 그 행의 `export_state`를 `done`으로 바꿈 |
| `no_bundle` | 작업에 정해진 vault 폴더가 없음. 바로 `failed` | `generate_flows.py`의 `BUNDLES`에 작업을 넣고 흐름을 교체하면 다음 실행에서 보냄 |
| `doc_unreadable`, `doc_unusable`, `doc_empty` | 문서를 읽을 수 없거나 문서가 아니거나 비어 있음. 연속 7번째에 `failed`. 그 뒤에도 계속 시도하며 읽히면 풀림 | 폴더 공유와 `회차 로그`의 주소를 확인 |
| `gateway_500` | 그 보고서에서 Gateway가 실패함. 위와 같이 셈 | Gateway 로그를 확인 |
| `too_large`, `refused_<코드>` | 그 보고서만 보낼 수 없음. 바로 `failed` | 문서를 고치면 다시 봄. `refused_400`이면 문서 첫 줄의 `run_id`가 회차 키와 같은지, `-rN`까지 먼저 봄. 문서가 아니라 Gateway 쪽 문제였다면 그것을 고친 뒤 그 회차의 `export_state`를 `new`, `doc_modified`를 NULL로 바꿈. 다른 회차는 계속 처리됨 |
| `drive_<코드>`, `gateway_<코드>`, `..._no_answer` | Google이나 Gateway가 받지 못함. 한 시간 넘으면 `late`로 알림 | 자격, Gateway 상태와 토큰을 확인 |

멈추려면 `drive_briefing.relay`의 `enabled`를 `false`로 바꾸거나 흐름을 비활성으로 바꿉니다.
