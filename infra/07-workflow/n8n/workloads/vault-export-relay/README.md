---
title: "Vault 보고서 중계"
version: "1.0.0"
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

Google Drive의 내보내기 스크립트가 만든 보고서 Markdown을 Blog-data Gateway의 대기열로 넘깁니다. Windows의 수신 앱이 그 대기열을 읽어 vault에 씁니다.

#### Scope

소스만 있고 아직 켜지 않았습니다. 지금 운영 중인 Gateway 이미지에는 받는 경로가 없습니다. 이 흐름은 vault에 직접 쓰지 않고 vault 폴더도 마운트하지 않습니다.

#### Structure

- [generate_flows.py](generate_flows.py): 두 흐름의 생성기입니다. JSON은 직접 고치지 않습니다.
- [vault-export-relay.json](vault-export-relay.json): 중계 흐름입니다(비활성).
- [vault-export-alert.json](vault-export-alert.json): 중계가 실패할 때 n8n이 부르는 알림 흐름입니다(비활성).
- [ledger.sql](ledger.sql): 목록 파일 ID와 켜기 스위치를 담는 표입니다. 다시 실행해도 됩니다.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `_manifest.csv`와 내보낸 `.md` | Drive의 내보내기 스크립트 | 중계 흐름 | 서비스 계정, 읽기 전용. 열 이름은 생성기의 `COLUMNS`가 소유하며 파일은 `export_file_id`로만 받음 | 읽기 실패나 열 변경은 실행 실패이며, 빈 목록으로 보지 않음 |
| `POST http://blog-ingestion:8787/v1/drive-exports` | 중계 흐름 | Blog-data Gateway | 내부망, 생산자 `drive-export`의 `drive_submit` Bearer. 답의 `result`가 `accepted`, `duplicate`, `superseded`, `held`이면 모두 최종 답. 요청 본문은 JSON 전체가 1 MiB까지 | 연결 실패만 3회까지 시도. 503을 포함해 최종 답이 아닌 것은 다음 실행에서 다시 보냄 |
| Telegram `sendMessage` | 알림 흐름 | 회차 누락 경고와 같은 채팅(`drive-missing`) | `research_mail`의 채널 스위치와 채팅 표를 읽음 | 확실한 실패는 하루 뒤 다시 알림 |

#### Inputs and Outputs

- **실행 시각**: 매시 5분과 35분. 한 번에 40건까지이고, 시작한 지 10분이 지나면 새 파일을 시작하지 않습니다. Gateway가 답하지 않으면 그 실행을 끝내고, 그 파일은 다음 실행에서 맨 뒤로 보냅니다.
- **보내는 행**: `sha256`이 마지막으로 최종 답을 받은 값과 다른 행입니다. 전에 실패한 행은 뒤로 미룹니다. `export_file_id`가 빈 행은 채워질 때까지 기다립니다.
- **회차 키**: 영문자, 숫자, 하이픈으로만 된 128자 이하이면 형식과 시각을 따지지 않고 보냅니다. `-r2`와 옛 형식도 보냅니다. 목록의 `path`와 Drive의 파일 이름은 모두 `<회차 키>.md`로 끝나야 합니다.
- **기억**: n8n의 `staticData`에만 둡니다(파일 경로, sha256, 실패 횟수). 다시 import하거나 지워져도 Gateway가 `duplicate`로 답하므로 중복 저장되지 않습니다.
- **`held`**: Gateway가 비밀값이나 개인정보로 의심해 본문을 버린 것입니다. 다시 보내지 않으며 여기서 알리지 않습니다. Gateway 지표에서 봅니다.

#### Security Boundary

- 파일 ID, 주소, 채팅 ID, 토큰은 저장소에 없습니다. 목록 파일 ID는 운영 DB의 `vault_relay.setting`에만 넣습니다. 이 DB의 덤프에는 들어 있습니다.
- 서비스 계정에는 내보내기 폴더만 "뷰어"로 줍니다. n8n의 Google 자격은 쓰기 범위를 함께 요청하므로, 읽기 전용은 이 공유 권한이 보장합니다.
- 오류와 알림에는 회차 키와 이유만 싣습니다. 보고서 본문은 n8n에 남지 않고, Gateway의 DB와 그 백업에 남습니다.

## Usage

### Prerequisites

- Blog-data의 결정이 수락되고 새 Gateway 이미지가 운영 중이어야 합니다.
- 서비스 계정의 Google Cloud 프로젝트에 Drive API가 켜져 있어야 합니다.

### Selected Start

소스 검증: `python3 -m unittest tests.validation.test_n8n_vault_export_relay`.

소유자 적용 순서(단계마다 승인):

1. 결정이 수락된 Blog-data tag로 Compose의 이미지 핀을 바꾸는 PR을 병합합니다. RUN-0053의 Gateway 절에 따라 백업하고 새 이미지로 바꿉니다. 메일 수집이 그대로인지 확인합니다.
2. [Gateway 설정](../blog-gateway/README.md)의 `planned_route_producers` 세 권한을 `gateway_route_producers`로 옮기는 PR을 병합하고 운영 설정에 더합니다. 새 이미지가 뜬 뒤에만 합니다. 권한마다 토큰을 따로 만듭니다.
3. 내보내기 폴더를 서비스 계정에 "뷰어"로 공유합니다.
4. n8n Postgres 자격이 쓰는 DB 역할로 `ledger.sql`을 실행하고, 목록 파일 ID를 `enabled = false`로 넣습니다.
5. 두 JSON을 비활성으로 import합니다. Google 서비스 계정, Postgres, Telegram과 `drive_submit` 토큰의 Header Auth 자격을 연결합니다.
6. 알림 흐름, 중계 흐름의 순서로 활성화한 뒤 `enabled = true`로 바꿉니다. 편집기에서 직접 실행하면 기억을 저장하지 않고 알림도 부르지 않습니다.
7. 다음 실행 뒤 Gateway의 대기 건수를 확인합니다.

## Checks

### Readiness

위 시험은 생성기와 JSON의 일치, 비활성, ID·주소 없음, 행 선택, sha256 재확인, 네 가지 답, 실패 집계와 한 번만 알리기를 합성 자료로 검사합니다. 실제 n8n, Google, Gateway로는 아직 실행하지 않았습니다.

### Failure Handling

#### Runbook Links

- RUN-0053: `docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`
- [Blog-data Gateway 설정](../blog-gateway/README.md)

#### Observability and Recovery

실행 데이터를 저장하지 않습니다. 알릴 문제가 있으면 실행이 `VAULT_RELAY <회차>:<이유>:<sha256 앞 8자>` 오류로 끝나고, 같은 문제는 하루에 한 번만 실행을 실패시킵니다. 알림은 같은 행과 판이 30일에 한 번, 중계 전체의 문제가 하루에 한 번입니다. 회차 키를 쓸 수 없는 행은 목록의 줄 번호(`line-<번호>`)로 표시합니다.

| 이유 | 뜻 | 조치 |
| --- | --- | --- |
| `manifest_unreadable`, `manifest_changed`, `manifest_empty` | 목록을 읽지 못했거나 열이 바뀌었거나 비었음. 2회 연속이면 알림 | 공유 권한과 내보내기 스크립트를 확인 |
| `gateway_<코드>`, `gateway_no_answer` | Gateway가 받지 못함. 401과 403은 바로, 나머지는 2회 연속이면 중계 전체로, 한 보고서만 3회면 그 회차로 알림 | Gateway 상태, 토큰과 이미지를 확인 |
| `hash_mismatch`, `file_unreadable`, `file_empty` | 파일이 목록과 다르거나 읽히지 않음. 3회 연속이면 알림 | 내보내기 스크립트의 다음 실행 뒤에도 같으면 그 파일을 확인 |
| `bad_row`, `name_mismatch`, `too_large`, `refused_<코드>` | 그 행만 보낼 수 없음. Gateway의 400도 여기에 들며 보낸 것으로 기억하지 않음. 바로 알림 | 원본이나 목록을 고침. 다른 행은 계속 처리됨 |

멈추려면 `vault_relay.setting`의 `enabled`를 `false`로 바꾸거나 중계 흐름을 비활성으로 바꿉니다.
