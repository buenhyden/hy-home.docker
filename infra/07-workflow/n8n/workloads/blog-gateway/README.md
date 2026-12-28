---
title: "Blog-data 수집 Gateway 운영 설정"
version: "1.0.6"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-28"
---

# Blog-data 수집 Gateway 운영 설정

## Service

### Purpose

비공개 저장소 Blog-data의 코드로 만든 수집 Gateway(`blog-ingestion`)를 이 호스트에서 운영할 때 쓰는 설정과 이미지 빌드 스크립트입니다. Gateway는 소유자가 라벨을 붙인 메일을 받아 보관하고, 운영자가 Windows에서 후보를 고릅니다.

Hermes 연구 보고서의 제출, 서명, 이메일·Telegram 발송은 2026-12-24에 끝났습니다. 그 경로의 코드와 이력은 [`buenhyden/hermes-producer-plugin`](https://github.com/buenhyden/hermes-producer-plugin)과 이 저장소의 Git 이력에 있습니다.

#### Audience

Gateway를 배치하고 이미지를 바꾸는 운영자와 그 변경을 검토하는 사람입니다.

#### Scope

Gateway의 코드, API, DB schema는 Blog-data가 소유합니다. 컨테이너 선언은 [n8n Compose](../../docker-compose.yml), 메일을 제출하는 흐름은 [연구 메일](../research-mail/README.md)이 소유합니다.

#### Structure

- [`build-image.sh`](build-image.sh): Blog-data의 정확한 커밋 하나로 `hy-home/blog-ingestion:<커밋>` 이미지를 만듭니다.
- [`deploy/route-producers.json`](deploy/route-producers.json): 운영 설정 `route_producers`의 목표 값과 경로별 생산자입니다. 2026-12-26에 `drive-export` 세 권한(`drive_submit`, `drive_read`, `drive_ack`)을 `gateway_route_producers`로 승격했습니다(`ingestion-gateway-a7be17e694` 이상에서 사용; 2026-12-25 18:19 전의 이미지는 이 권한을 모름).
- [`deploy/gateway-metrics.json`](deploy/gateway-metrics.json): 운영 설정에 합치는 지표 수신 주소입니다.
- [`test_blog_gateway_routes.py`](../../../../../tests/validation/test_blog_gateway_routes.py): 외부 경로와 생산자 지도의 시험입니다.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `POST /v1/ingestions` | `blog-ingestion` Gateway | n8n worker의 Gmail 라벨 수집 흐름 | 내부망 `n8n_blog_ingest_net`의 평문 HTTP와 생산자 `gmail`의 `ingest` Bearer | 200·201과 `persisted:true`만 성공이다. 나머지는 연구 메일 README의 표를 따른다 |
| `https://blog-export.<DEFAULT_URL>` 후보 조회·분류 | `blog-ingestion` Gateway | Windows의 운영자 | 출발지 `<BLOG_EXPORT_RECEIVER_IP>/32`, 생산자 `gmail`의 `read`·`triage` Bearer | 다른 경로는 404, 다른 출발지는 403 |
| 같은 호스트의 Export 조회·ACK | `blog-ingestion` Gateway | Windows의 Blog-data 수신기 | 생산자 `hermes`의 `export_read`·`export_ack` Bearer. 이미 만든 Export만 남아 있다 | 새 Export는 생기지 않는다 |
| `POST /v1/drive-exports` | Gateway | n8n worker의 [Vault 보고서 중계](../vault-export-relay/README.md) | 내부망, 생산자 `drive-export`의 `drive_submit` Bearer. 외부 경로 없음 | 권한과 토큰을 더하기 전에는 401이나 403 |
| `https://blog-export.<DEFAULT_URL>/v1/drive-exports`(보고서)와 `/v1/drive-notes`(학습 노트) 조회·ACK | Gateway | Windows의 수신 앱 | 출발지 `<BLOG_EXPORT_RECEIVER_IP>/32`, 생산자 `drive-export`의 `drive_read`·`drive_ack` Bearer | 권한과 토큰을 더하기 전에는 401이나 403 |
| `GET /metrics` `blog-ingestion-metrics:9464` | API와 분리된 listener | Prometheus job `blog-ingestion` | 내부망 `blog_ingestion_metrics_net`만. 생산자 이름만 표지로 쓴다 | 경보 `BlogIngestionExportUnacknowledged`, `BlogIngestionMetricsDown`, `BlogIngestionMetricsMissing` |

#### Inputs and Outputs

수신 기록은 `${DEFAULT_WORKFLOW_DIR}/blog-ingestion/data`의 SQLite, 설정은 같은 폴더의 `config.json`입니다. 설정에는 토큰의 SHA-256만 넣습니다. 두 경로는 미리 만들어야 하며 일일 백업에 들어갑니다.

#### Security Boundary

이 폴더에는 토큰, 다이제스트, 키가 없습니다. Gateway는 `route_producers`의 빈 목록을 거부하므로, 생산자가 없는 권한(`attest`, `delivery_read`)은 목록에서 뺍니다. 빠진 권한은 생산자 제한이 없으므로 그 권한을 가진 자격 증명도 설정에 두지 않습니다.

## Usage

### Prerequisites

`gh`로 비공개 Blog-data 저장소를 읽을 수 있어야 이미지를 만들 수 있습니다. 현재 이미지 핀은 n8n Compose가 소유하며 Blog-data의 tag `ingestion-gateway-c67ef7102c`입니다. 이 이미지는 이 호스트에서 만들고 받아 오지 않으므로(`pull_policy: never`), 핀을 바꾼 `main`을 운영 폴더에 받기 전에 이미지를 먼저 만듭니다.

### Selected Start

1. 이미지 교체는 Gateway의 API, DB schema, 허용 작업이 바뀔 때만 합니다. 절차는 RUN-0053의 Gateway 절이 소유합니다.
2. 설정을 바꿀 때는 `config.json`을 먼저 백업하고, 이 폴더의 두 JSON과 자격 증명이 맞는지 확인한 뒤 Gateway를 재시작합니다.

## Checks

### Readiness

```bash
python3 -m unittest tests.validation.test_blog_gateway_routes
```

운영 확인은 인증 없는 `/v1/summary`의 401과 Prometheus job `blog-ingestion`의 `up`입니다.

### Failure Handling

#### Runbook Links

- RUN-0053: `docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`

#### Observability and Recovery

백업과 복원은 RUN-0053과 RUN-0021을 따릅니다. 더 높은 schema의 DB에 이전 이미지를 붙이지 않습니다.
