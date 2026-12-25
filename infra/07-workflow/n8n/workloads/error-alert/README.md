---
title: "n8n 오류 알림"
version: "1.0.3"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-25"
---

# n8n 오류 알림

## Service

### Purpose

n8n 흐름이 실패하면 운영 Telegram 채팅으로 알립니다. 흐름마다 설정의 `errorWorkflow`가 이 흐름을 가리키면 n8n이 불러 줍니다.

#### Scope

2026-12-25부터 운영 중입니다. 지금 소스에서 이 흐름을 가리키는 것은 [Drive 회차 브리핑](../drive-briefing/README.md) 두 흐름과 [Vault 보고서 중계](../vault-export-relay/README.md)입니다. 나머지 흐름은 다음 변경에서 연결합니다.

#### Structure

- [generate_flow.py](generate_flow.py): 흐름의 생성기입니다. JSON은 직접 고치지 않습니다.
- [error-alert.json](error-alert.json): 알림 흐름입니다(비활성).

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| n8n Error Trigger | 실패한 흐름 | 이 흐름 | 게시된 흐름이 편집기 밖에서 실패할 때만 | 이 흐름이 꺼져 있으면 알림이 없음 |
| Telegram `sendMessage` | 이 흐름 | 회차 누락 경고와 같은 채팅(`drive-missing`) | `research_mail`의 채널 스위치와 채팅 표를 읽음 | 실패하거나 결과를 모르면 Slack으로 보냄 |
| Slack `chat.postMessage` | 이 흐름 | `#n8n-notification` | n8n의 Slack 자격(`chat:write`) | 이것도 실패하면 다음 오류 때 다시 알림 |

#### Inputs and Outputs

- 흐름 이름과 오류 문구를 보냅니다. 문구는 `DRIVE_BRIEFING …`처럼 우리 흐름이 만든 형식만 싣고, 그 밖에는 "실행 실패"라고만 적습니다. 다른 오류 문구에는 비공개 내용이 들어 있을 수 있기 때문입니다.
- 같은 흐름의 같은 문구는 한 시간에 한 번만 보냅니다.

#### Security Boundary

채팅 ID와 토큰은 저장소에 없습니다. 실행 데이터를 저장하지 않으며, 이미 보낸 문구와 시각만 n8n의 `staticData`에 둡니다.

## Usage

### Prerequisites

`research-mail`의 원장과 `drive-missing` 채팅이 운영 중이어야 합니다.

### Selected Start

소스 검증: `python3 -m unittest tests.validation.test_n8n_vault_export_relay`.

이 흐름을 가리키는 흐름보다 먼저 import하고 Postgres, Telegram, Slack 자격을 연결해 활성화합니다.

## Checks

### Readiness

위 시험은 생성기와 JSON의 일치, 비활성, 문구 제한, 한 시간에 한 번을 합성 자료로 검사합니다.

### Failure Handling

#### Runbook Links

- RUN-0053: `docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`

#### Observability and Recovery

알림이 너무 잦으면 원인 흐름을 고치거나 이 흐름을 비활성으로 바꿉니다.
