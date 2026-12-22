---
title: "Hermes 수집 전송 소스"
version: "1.15.4"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
---

# Hermes 수집 전송 소스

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

###### Overview
<!-- core-payload-level:4 -->

Hermes가 n8n Webhook에 직접 보고서를 제출하고, n8n Worker가 서버 A의 격리된 Blog-data 수집 Gateway에
전달하는 경로의 소스입니다. Hermes와 research-report plugin은 서버 B(native Windows)에서 돌고,
attester는 서버 A에 남습니다. Publisher는 서버 A에 설치된 적이 없고 꺼져 있으며, `ingest`는 Hermes만 허용합니다. Attester가 `publisher/` 모듈을 import하므로 이 폴더는 유지합니다. `hermes-plugin/`와 `publisher/` 파일의 원본은 이 저장소입니다(소유자 결정 2026-12-17). producer 저장소 `buenhyden/hermes-producer-plugin`은 이 저장소의 commit을 pin하고 packaging과 local pin `tools.py`만 소유하며, 서버 B 설치본은 그 저장소의 tag입니다.
파일 기반 로컬 발행기와 영속 대기함은 직접 경로가 운영 검증될 때까지 복구 경로로
보존합니다. Blog-data `dev` 커밋 `a6d0957ad380f179f73bdd2a60ff23792d53f7ae`의
수집 API 계약과 합성 Fixture를 고정했고, Gateway 이미지는 원본 일일 보고서를 그대로 렌더링하는 Export(Blog-data ADR-0097/ADR-0098)가 들어간
Blog-data `dev` `8830163cb0739d24fbce6ae78d1a45091daf4aee`(attestation/2, schema 7, 보고서 Export, blog-data SPEC-0167 대기열 순번·deferral·`RESTORE_HOLD`·`route_producers`, 발송 목록과 `delivery_read` 범위, 고정 IPv4 `metrics.host`, producer `gmail`의 검토 전용 `mail` 종류, 온라인 백업 부산물 정리, 대기 중인 `mail` 후보의 최종 kept/dismissed 결정을 받는 blog-data SPEC-0175 `triage` 범위)에서 로컬 빌드합니다. 이 핀은 2026-12-12부터 운영 Gateway에서 돌고 `gmail`의 `read`·`triage` 자격 증명과 `route_producers` 변경도 소유자 단계로 적용되었으며, 롤백은 Gmail flow를 먼저 멈추고 설정에서 `triage` 자격 증명과 `route_producers.triage`를 뺀 뒤(이전 이미지는 `triage` 범위를 `INVALID_CONFIGURATION`으로 거부함) `593d5118550d3ba24f75aca168d89ebbc7b5e4d7` 이미지로 재생성하는 것입니다. schema 6→7 전환은 첫 기동에서 한 번 일어나며 되돌릴 수 없어, 스키마 6으로 되돌리는 롤백은 전환 전 백업을 새 데이터 디렉터리에 복원하고 `95320feb8f0022c34a7080497dca50e7acc82eb6` 이미지로 띄우는 것입니다. `6a341ffbd1681423ecb56d96f08485fd723f2ed1`에서 이 핀으로 바뀐 것은 설정의 `metrics.host` 검사와 두 의존성 보안 갱신뿐이고 스키마는 7 그대로라, 이 핀의 롤백은 설정에서 `metrics`를 빼고 `6a341ffbd1` 이미지로 재생성하는 것입니다(IPv4 `metrics.host`는 이전 이미지가 거부함).
Blog-data `main`은 이미지·배포 기준으로 쓰지 않습니다. 영속 수신 뒤에는 별도 호스트
서명자가 Attestation을 제출하고, Windows B가 HTTPS로 Export를 가져가 ACK합니다.

| 구분 | 상태 | 확인 범위 |
| --- | --- | --- |
| P11 소스·격리 구현 | 진행 중 | collector-issued receipt, 직접 제출 기록·Attester replay 결손은 그 작업을 맡은 현재 Task가 local/owned-isolation 범위에서 검증한다. |
| 생산자 인증 | LIVE_APPLIED | Gateway `route_producers`가 route마다 생산자를 고정한다. 소스 기준 `ingest`는 Hermes만, Publisher는 꺼짐(운영 반영은 소유자 단계). Publisher 공개키 저장소는 비어 있고 새 서명 경로를 만들지 않는다. |
| 수집 출처 결속 | SOURCE_READY | 새 제출은 실행·항목·URL·원본 해시가 결속된 collector receipt를 요구한다. Hermes 도구와 receipt가 같은 UID이므로 이는 감사 결속일 뿐 생산자 인증·독립 Attestation이 아니다. 플랫폼 Call-ID 연계와 raw 원본 보존/소유/만료는 외부 SDK·data owner 인계다. |
| 계약·흐름 합성 검증 | PASS | 고정 계약·fixture와 합성 응답의 역사적/격리 범위다. 실제 기사 수집 또는 운영 수신을 뜻하지 않는다. |
| Queue·Worker 역사 수용 | REUSE_ACCEPTED | 퇴역한 Spec의 기록된 날짜·버전·소비자 범위에서만 Queue·일정·Worker 수용을 재사용한다. 이번 P11은 Queue/Worker 실행을 수행하지 않았으며 P12 종단 검증에 인계한다. |
| 직접 경로 일회용 E2E | PASS | 호스트 → Traefik 경로(합성 사본) → n8n(추적 워크플로) → 실제 Gateway 이미지 → SQLite. 이 결과는 실제 Hermes Cron 제출이나 Windows 전달을 수용하지 않는다. |
| Attestation·Export·ACK 일회용 E2E | PASS | 합성 서명·`ready` Export·Manifest/파일 해시·합성 ACK의 격리 범위다. |
| 독립 Attester 운영 기록 | REUSE_ACCEPTED | 퇴역한 Spec Task의 날짜·대상·계정 범위에서 host Attester timer 기록을 재사용한다. 현재 재기동이나 키 변경을 뜻하지 않는다. |
| Export 1.0 Windows ACK | REUSE_ACCEPTED | 퇴역한 Spec Task의 두 실제 ACK는 Export 1.0의 역사적 수용이다. |
| Export 2.0 및 실제 Windows 수신 | TEST_RESIDUAL | 운영 Gateway는 2026-12-09부터 schema 7이며 `delivery_read` 범위와 두 발송 채널(이메일·Telegram)의 자격 증명이 적용되어 있다. 전환 전 schema 6 백업과 `95320feb` 이미지가 rollback 지점이다. 새 항목의 Windows B 수신·ACK·예약·복원은 이번에 실행하지 않는다. |
| 서버 A 운영 배치와 실제 수집 | LIVE_APPLIED | Gateway·Attester·Webhook route가 서버 A에서 운영 중이다. 이전 기록은 P17 전환 전에 퇴역한 Spec Task가 남겼다. |

역사적 운영 기록은 P17 전환 전에 퇴역한 Spec Task가 남겼고, 현재 P11 소스·격리 증거와
잔여 인계는 이 README와 그 작업을 맡은 현재 Task가 소유합니다. 다섯 경계(직접 토큰, Publisher
서명, 독립 Attester, Gateway durable receipt, Windows ACK)는 서로 대신할 수 없습니다.
위 표의 미실행 항목은 해당 검증 당시의 범위입니다. 후속 작업에는 2026-11-25의
Export 2.0 ACK와 2026-12-05 Windows B 제출 기록이 있으며, 현재 운영 상태나 이
변경의 배포를 증명하지는 않습니다.

호스트 소유: Hermes(플러그인·프롬프트·cron)와 Blog-data Receiver·Vault는 서버 B에서 돌고,
Gateway·Attester·n8n(Webhook·발송)·Traefik route·Alloy·Prometheus는 서버 A가 운영합니다.
Gateway 설정과 자격 증명, Attester 서명 키 보관은 이 저장소 소유입니다. 아직 남은 인수는
다음과 같습니다.

| 항목 | 현재 상태 | 담당과 재개 조건 |
| --- | --- | --- |
| 서버 B 플러그인 설치 | 2026-12-22 설치(파일 20개 일치)와 첫 자연 제출 201·`persisted:true`(news 06:47 KST) 확인 | 끝남 |
| 연구 메일 발송(이메일·Telegram·원장) | schema 7·`delivery_read` 자격 증명은 적용, n8n 발송 flow는 시험만 되고 비활성 | import·원장·수신처·활성화 단계마다 @buenhyden 승인 |
| 플러그인 원본 | 이 저장소가 원본(2026-12-17 소유자 결정). 설치된 producer tag의 profile-home hotfix 3개(`publisher/home.py`, `source_transport.py`, `report_file.py`)와 `run_layout.py`를 반영했고 2026-12-21 소유자가 수용. producer PR #36(merge `def52b91`)의 tag가 `f71c6a7`을 pin하고, 그 `producer/` 폴더가 승인한 head와 같음을 2026-12-22 확인 | 서버 B 설치는 Hermes 담당 보고(2026-12-22 00:56 KST 파일 20개 일치, 00:59 gateway 재시작 뒤 로드 확인). 첫 정규 제출은 서버 A 지표로 확인(news 06:47 KST). local pin은 `tools.py` 하나 |
| 서버 B 이전 마감(2026-12-16 이관) | 2026-12-22까지 서버 B에서 끝난 것: 비상승(non-elevated) 기동과 로그온 자동 시작, 전용 연구 profile과 cron 프롬프트 경로, `research-tmp-v2` 보고서 루트, plugin 설치, Prometheus의 연구 표본 metric, 비상승 시험 재실행 통과(소유자 결정 2026-12-22: 실행 계정의 비상승 프로세스로 충족, 별도 비관리자 계정 시험은 요구하지 않음), Firecrawl SDK base URL 고정과 인증 전환, research-host profile 전체와 기본 profile 설정·데이터 폴더의 소유자 변경과 보호 DACL(기존 ACL 백업 뒤). 기본 profile 루트도 2026-12-22에 보호 DACL을 적용해(기존 ACL 백업 뒤), 설정 파일을 새로 써도 `CodexSandboxUsers` 읽기를 물려받지 않음. 서버 B에 남은 항목 없음. 서버 A 항목은 2026-12-22에 모두 끝남: webhook 원천 허용 목록에는 B만 남았고, 고정된 `hermes_research.prom`은 없으며, `main`에서 webhook 제출이 수락되고 퇴역한 dashboard route는 404 | 끝남. 2026-12-22 @buenhyden이 이전을 수용. 결과는 `docs/01.requirements/0018-home-development-host.md`(Verification Method)가 추적 |

###### Scope
<!-- core-payload-level:4 -->

기존 구조화 내보내기 작업 `84d3f689378b`와 원래 조사·이메일을 재사용합니다.
수집 대상은 `6eabd835f969`, `25674fbc0bf3`, `8d0925bc571d`의 완료 결과이며,
비공개 인프라 작업 `3c3f81a925e0`는 제외합니다. 다른 저장소의 크롤링을
복제하거나 매니페스트 통지 소비자를 변경하지 않습니다.

별도 검토된 기존 검증기의 정확한 경로와 다이제스트를 호출자가 지정해야 합니다.
누락·변경된 의존성은 거부합니다. 원본·후보·복수 아이디어의 바이트와 해시를
보존하고 같은 실행의 재입력은 중복으로 처리합니다. 내용 충돌은 최초 산출물과
충돌 기록을 남깁니다. 재요약이나 원본 삭제는 수행하지 않습니다.

###### Structure
<!-- core-payload-level:4 -->

- [workflow.json](workflow.json): 인증 수신, 입력 선별, 내부 Gateway 전달과 영속 수신 응답 확인을 담은 비활성 흐름입니다.
- [hermes-webhook.yml](../../../../01-gateway/traefik/dynamic/hermes-webhook.yml): Hermes Webhook 정확한 경로 하나만 SSO 없이 허용하는 Traefik 경로입니다. 2026-11-01 운영 디렉터리에 적용했고, 2026-12-07부터 B의 주소에서 오는 요청만 허용합니다.
- [blog-export.yml](../../../../01-gateway/traefik/dynamic/blog-export.yml): Windows B의 Export 조회·ACK와 후보 조회·triage, 서버 A 호스트의 Attestation 쓰기·조회·deferral만 정확한 경로로 허용하는 Traefik 경로입니다. 2026-11-01 운영 디렉터리에 적용했습니다.
- [publisher/](publisher/README.md): 제한된 파일 읽기, 로컬 대기함과 전송 상태 처리입니다.
- [tests/](tests/README.md): 합성 시험과 소스 경계 검증입니다.
- [install.py](install.py): 커밋 하나를 root 소유 불변 release로 설치합니다. `--role publisher`(기본, `/opt/hermes-publisher`)와 `--role attester`(`/opt/hermes-attester`, 서명·원본 수집 모듈 포함)가 있습니다.
- [pyproject.toml](pyproject.toml), [requirements.lock](requirements.lock): 실행 의존성 선언과 hash 고정본입니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `collect_research_source({item_id, source_url})` | Hermes 플러그인 | Hermes 에이전트 | 허용된 scheduler 실행에서 `receipt_id`, `source_url`, `fetched_at`, `body_sha256`, `collection_call_id`, `normalized_text`를 반환한다. | 실행 식별자가 없으면 네트워크 호출 전에 거부하고 같은 item의 다른 URL은 충돌로 거부한다. |
| `submit_research_report` (도구 계약 v3) | Hermes 플러그인 | Hermes 에이전트 | `payload`, `report_path`, 선택 `source_receipts`만 받고 보고서를 먼저 저장한 뒤 Webhook에 제출한다. | 경로·크기·UTF-8·길이 위반은 `BLOCKED`로 거부하고 전송 실패는 같은 바이트로 최대 3회 재시도한다. |
| n8n Webhook `POST /webhook/hermes-blog-ingestion` | Traefik 정확한 경로와 n8n | Hermes `submit_research_report`와 복구용 Publisher `dispatch` | `X-Hermes-Ingest-Token` headerAuth, 출발지 `HERMES_WEBHOOK_SOURCE_IP`(서버 B `192.168.0.22/32`), 본문 1 MiB, 분당 6회로 제한한다. | 재시도는 제출자만 하며 400·401·403·409·413·422는 다시 보내지 않고 404는 흐름 미게시 상태다. |
| Gateway `http://blog-ingestion:8787/v1/ingestions` | `blog-ingestion` Gateway | `n8n-worker` | `n8n_blog_ingest_net` 평문 HTTP와 `Authorization: Bearer` 수집 전용 Token을 쓰고 200·201 영속 수신을 반환한다. | 영속 수신 증거를 확인하기 전에는 성공을 반환하지 않으며 흐름에는 재시도가 없다. |
| Attestation `POST /v1/ingestions/{id}/attestations`와 `GET /v1/attestation-queue` | `blog-ingestion` Gateway | `hermes-attester` 계정의 `attest-queue` | `blog-data-attestation/2` Ed25519 서명을 `attest`+`read` Token으로 제출한다. | 일시 실패는 6시간까지 재시도하고 409 `REPORT_QUARANTINED`는 건너뛰며 `rejected`가 있으면 종료 코드 1이다. |
| Export 조회·ACK `https://blog-export.<DEFAULT_URL>` | `blog-ingestion` Gateway (`blog_export_net`) | Windows B 수신기 `scripts/ops/receive-hermes-exports.mjs` | Resource Export 2.0을 `export_read`·`export_ack` Bearer 토큰과 출발지 `<BLOG_EXPORT_RECEIVER_IP>/32`로 제공한다. | 수신기는 1.0 Manifest를 `UNSAFE_MANIFEST`로 거부하고 ACK 409는 `conflict`로 기록한다. |
| `~/backups/metrics/hermes_research.prom` | POSIX 호스트의 Hermes 플러그인(지금은 없음. 서버 B는 OTLP로 보냄) | node-exporter textfile collector | 실행마다 원자 교체되는 0644 파일이며 label 값은 고정 enum뿐이다. | 지표 실패는 도구 결과를 바꾸지 않고 디렉터리가 없으면 쓰지 않는다. |
| `~/backups/metrics/hermes_attester.prom` | `hermes-attester.service`의 `ExecStopPost=+` | node-exporter textfile collector | 실행마다 `hermes_attester_last_run_success`(1/0)와 `hermes_attester_last_run_timestamp_seconds`를 원자 교체하는 0644 파일이다. | 경보 `HermesAttesterFailing`(30분 연속 실패), `HermesAttesterNotRunning`(30분 넘게 기록 없음 또는 없음) |
| Gateway `GET /metrics` `blog-ingestion-metrics:9464` | `blog-ingestion` Gateway(API와 분리된 listener) | Prometheus job `blog-ingestion`(`blog_ingestion_metrics_net`만) | producer 라벨만 붙은 `blog_ingestion_unattested_oldest_age_seconds`, `blog_ingestion_unacknowledged_required_export_oldest_age_seconds`, `blog_ingestion_deferred_reports`, `blog_ingestion_exports{state}`, `blog_ingestion_restore_hold`. 소유자가 `deploy/gateway-metrics.json`의 `metrics`(`10.250.58.2:9464`)를 운영 설정에 넣어야 켜지며, IPv4 주소 bind는 blog-data #1392 이후 이미지가 필요하다. | 경보 `BlogIngestionReportUnsigned`(받은 뒤 30분 미서명), `BlogIngestionExportUnacknowledged`(서명 뒤 30분 미ACK), `BlogIngestionMetricsDown`(10분 수집 실패) |
| OTLP/HTTP `POST https://hermes-otlp.hy.home.arpa/v1/metrics` | Hermes 플러그인 | Alloy `hermes` 수신기 → Prometheus | 같은 네 series를 OTLP JSON(gauge, counter는 누적 단조 sum, 단위 없음)으로 `service.name=hermes-research`와 `Authorization: Bearer`(`secrets/hermes-otlp.token`)를 붙여 한 번 보낸다. | 토큰 파일이 없거나 비공개가 아니면 보내지 않으며 실패는 도구 결과를 바꾸지 않고 재시도·로그가 없다. |
| Crawl4AI gate `POST https://crawl4ai.hy.home.arpa/crawl` | `crawl4ai-gate` | `collect_research_source`의 open-web 대체 수집 | 본문은 `{"urls": [url], "profile_id": "static"}`뿐이고 `Authorization: Bearer`(`secrets/crawl4ai-gate.token`)로 `crawl4ai-gate-result/1`을 받는다. | 재시도하지 않으며 gate 오류(`web-access-error/1`)나 `FAILED` 결과는 원래 직접 수집 실패로 보고한다. |

플러그인은 실행별 수집 잠금 대기와 자식 프로세스의 직접·대체 수집에 같은 90초 예산을
적용합니다. 남은 예산이 없으면 수집을 시작하지 않고, 자식이 시간 안에 끝나지 않으면
종료·회수합니다. 잠금을 얻지 못하면 시도 횟수는 늘리지 않고, 기록 후 실패한 시도는
원장에 남깁니다. 결과 크기와 원본 해시도 다시 검증합니다. 잠금 확인 주기와 프로세스
생성·종료 등 운영체제 동작은 절대적인 전체 실행 시간 상한을 보장하지 않습니다.
이 제한은 A Attester의 별도 DNS 조회에는 적용되지 않습니다. A Attester의 DNS는
조회마다 별도 자식으로 최대 5초를 기다립니다. Windows Job의 실제 종료 동작은 별도
네이티브 검증이 필요합니다.

###### 이메일 소비자 격리 설계와 합성 검증
<!-- core-payload-level:4 -->

이 설계는 기존 수집 workflow와 분리된 비활성 소비자를 위한 제안입니다. Gateway의
영속 수신과 독립 Vault ACK가 같은 `job_id`, `run_id`, `source_sha256`에 결속된
경우만 발송 후보로 삼습니다. 보고서 단위 ACK와 증거 형식은 합성 모델의 가정이며
Blog-data의 버전 있는 읽기 전용 증거 계약과 여러 Export의 ACK 충족 기준은 미확정입니다.
이 계약 없이는 실제 후보를 생성하거나 활성화하지 않습니다.

합의에 앞선 합성 판정은 필수 보고서 Export와 발송 본문에서 사용하는 참고 Export의
ID 집합을 별도로 받습니다. 성공적으로 완료된 조회에서 필수 ACK가 빠지면 `waiting`,
명시적 보류는 `held`, 식별자·해시 또는 중복 증거 충돌은 `conflict`, 필수 목록이나
조회·보류 상태를 확인할 수 없으면 `unobserved`로 구분합니다. 필수 항목이 모두 일치할
때만 합성 `ready`입니다. 보고서 원본 SHA와 각 Export의 파일 SHA는 서로 다른 값입니다.
상태 우선순위, 필수 목록의 발급자, 증거 인증·최신성과 조회의 완전성은 Blog-data와
합의해야 합니다. 이 판정 함수는 버전별 필수 목록을 모의한 합성 예약 경로에만
연결됩니다. 기존 단일 ACK 시험은 별도로 남으며 실제 발송 허용 판정이나 실서비스
API가 아닙니다.

Windows Vault의 연월별 경로는 수신기 내부 경로이며 Export 형식 변경이 아닙니다.
`export_read`와 `export_ack`를 분리하고 현재 사용자 범위 DPAPI를 유지합니다. 예약
실행 계정을 바꿀 때는 새 계정의 복호화 가능성을 Windows에서 별도로 확인해야 합니다.

독립 발송 원장은 동일 발송 키의 원자적 claim과 발송 전 영속 예약을 보장하고,
원문 SHA와 발송 본문 SHA를 따로 보존합니다. 발송 수락 뒤 ACK 실패, 응답 유실,
중단 또는 복원 중 불명확한 결과는 `unknown`으로 격리해 자동 재발송하지 않습니다.
복원 전에 이전 발송자의 종료를 외부에서 확인해야 하며 원장만으로 이를 증명하지
않습니다. 발송 예약 이전의 오래된 백업에는 발송 이력이 없으므로, 복원 시에는
롤백되지 않는 외부 이력과 대조하기 전까지 재개하지 않습니다. 합성 모델은 이
외부 대조나 발송자 차단을 구현하지 않습니다. 수신처는 별도 승인된 고정 route로만 정하고 원문·모델·Gateway 응답에서
가져오지 않습니다. 기존 DEV notifier의 DB·자격·노드를 전용하지 않습니다.

`tests/email_consumer_model.py`와 시험은 임시 SQLite와 가짜 발송 대상만 쓰는 합성
모델입니다. 실제 Gateway/Windows ACK, n8n Worker 권한·peer 거부, Gmail 권한·배달,
운영 복원이나 정확히 한 번의 외부 배달을 증명하지 않습니다. 연구 데이터 소유자,
독립 QA, 저장소·권한·고정 route와 실제 연결은 별도 결정과 검증이 필요합니다.
두 합성 입력의 값 일치도 ACK 발급자의 독립성이나 인증을 증명하지 않습니다.

###### 운영자 파일
<!-- core-payload-level:4 -->

플러그인은 Hermes home(`HERMES_HOME`, Windows 기본 `%LOCALAPPDATA%\hermes`, POSIX 기본
`~/.hermes`) 아래 다음 파일을 읽습니다. 값은 문서·설정·로그에 쓰지 않습니다. 서버 B의
Hermes는 새 토큰 파일 두 개를 준비해야 합니다.

| 파일 | 용도 | 요구 권한 | 없거나 맞지 않을 때 |
| --- | --- | --- | --- |
| `secrets/hermes-otlp.token` | 연구 지표 OTLP export의 Bearer. Alloy `hermes_otlp_token`과 같은 값 | 일반 파일, 링크 하나, 실행 계정 소유. POSIX `0600`(group·other 권한 없음), Windows는 reparse point가 아니고 DACL이 계정·SYSTEM·Administrators에만 허용 | 보내지 않음 |
| `secrets/crawl4ai-gate.token` | Crawl4AI gate 소비자 Bearer. gate `crawl4ai_allowed_consumers`에 `crawl` 작업과 `static` profile로 등록된 hash의 원본 | 위와 같음 | 대체 수집을 하지 않고 직접 수집 실패를 보고 |
| `secrets/research-webhook.secret` | n8n Webhook header 값(기존) | 기존과 같음 | 제출하지 않음 |
| `config/research-webhook-allowed-cidrs` | Webhook 목적지 주소 정책(기존) | 기존과 같음 | 제출하지 않음 |

토큰 파일은 한 줄이며 4 KiB 이하입니다. Windows에서 상속된 다른 계정 읽기 권한
(예: `CodexSandboxUsers`)이 남아 있으면 비공개가 아니므로 쓰지 않습니다. 게이트 주소는
`https://crawl4ai.hy.home.arpa/crawl`로 고정합니다. 기존
`CRAWL4AI_GATE_URL`이 비어 있거나 이 주소와 정확히 같으면 기본 동작을 유지하며,
다른 값은 토큰을 읽기 전에 거부합니다. 변경된 주소를 사용하던 Windows 설정은 배포
전에 확인해야 합니다. 이 주소 제한은 DNS나 CA 설정 변경까지 방어하지 않습니다.
대체 수집은 예전 loopback 호출과 같은
대기(`domcontentloaded`, cache bypass)인 `static` profile을 쓰며 페이지 제한은 gate의 20초입니다.
예전 `127.0.0.1:11235`와 `.env`의 `CRAWL4AI_API_TOKEN`은 더 읽지 않습니다.

보고서 파일은 비공개 `mktemp -d` 디렉터리 안에 있어야 합니다. Windows의 Git Bash `mktemp`는
ACL을 따로 정하지 않아 부모 폴더의 권한을 물려받습니다. 서버 B의 `%TEMP%`와
`cache\scratch`는 `CodexSandboxUsers` 읽기를 상속하므로 그 아래 보고서는 거절됩니다
(`report_path_not_allowed`). 그래서 plugin은 Windows에서 `HERMES_HOME\cache\research-tmp-v2`(`hermes-plugin/run_layout.py`의
`REPORT_TEMP_NAME`)도 보고서 루트로 인정합니다. 이 저장소의 `tools.py`는 producer의 local pin과
다르므로 이 이름은 설치본 기준이고, 이 저장소의 `tools.py`는 아직 `cache\research-tmp`를
씁니다. 두 폴더를 같은 ACL로 만들고, 연구 cron의 `TMPDIR`·`TEMP`는 설치본 기준 폴더를 가리킵니다. 소유자가 한 번 만들고, 연구 cron 실행 프로필의 `TMPDIR`·`TEMP`가
이 폴더를 가리키게 합니다. 기존 폴더의 권한은 바꾸지 않습니다.

```powershell
$r = "$env:LOCALAPPDATA\hermes\cache\research-tmp-v2"
New-Item -ItemType Directory -Path $r | Out-Null   # 이미 있으면 실패: 지우지 말고 ACL을 확인
icacls $r /inheritance:r /grant:r "${env:USERNAME}:(OI)(CI)F" "SYSTEM:(OI)(CI)F" "Administrators:(OI)(CI)F"
icacls $r
```

###### P11 직접 수집·제출 인터페이스
<!-- core-payload-level:4 -->

현재 P11 source API는 `collect_research_source({item_id, source_url})`입니다.
허용된 scheduler 실행의 `job_id`·`execution_id`·`scheduled_instant`가 없으면 네트워크
호출 전에 거부합니다. 성공 응답은 `receipt_id`, 최종 `source_url`, `fetched_at`,
`body_sha256`, `collection_call_id`, `normalized_text`이며 실제 응답 바이트를 먼저
영속화한 결과입니다. 실행 하나에서 같은 item/URL 재호출은 원래 receipt를 반환하고,
다른 URL로 바꾸려면 충돌로 거부합니다. `normalized_text`와 원본 내용은 비신뢰 데이터로
도구·파일·자격·목적지 권한을 추가하지 않습니다.

`submit_research_report`(플러그인 0.4.3 이상, 도구 계약 v3)는 `payload`, 확정된 전체
보고서 파일의 절대 경로 `report_path`, 선택 인자 `source_receipts` 세 인자만 받고 다른
인자(v2의 `report_markdown` 포함)는 `invalid_submission_fields`로 거부합니다. 에이전트는
보고서를 이번 실행에서 `mktemp -d`로 만든 디렉터리 안의 `.md` 파일로 씁니다. 플러그인은
임시 디렉터리(플러그인 프로세스의 임시 디렉터리, Hermes가 모든 에이전트 셸의 `TMPDIR`로 쓰는
`HERMES_HOME/cache/scratch`, 프로세스 `TMPDIR`) 바로 아래 `tmp.XXXXXX` 디렉터리(소유자 본인, 0700, 링크 아님) 안의 링크 하나뿐인
일반 파일(소유자 본인, 2 MiB 이하. 0700 디렉터리 안이므로 파일 권한은 보지 않음)만 링크를 따라가지 않고 한 번 읽고
파일은 바꾸지 않습니다. 그 밖의 경로는 `report_path_not_allowed`, 읽을 수 없으면
`report_unreadable`, 크면 `report_too_large`, UTF-8이 아니면 `report_not_utf8`입니다.
기존 보고서 검사 뒤에 800자 미만(`report_too_short`, 항목이 없는 날도 적용)과 항목의
`source_url`이 보고서에 없음(`report_missing_item`)을 저장 전에 BLOCKED로 거부하므로
에이전트는 파일을 고쳐 한 번 더 호출합니다. 항목 `kind`는 job이 정하며 도구가 덮어씁니다. payload는 `schema_version: "1.0"`과 `items`를
가집니다. 도구가 producer/execution·scheduled/created/collected
시각, 보고서 원본·해시, 원본 집합 참조와 멱등 키를 구성합니다. 플러그인 0.4.5부터 도구는
각 항목을 이번 실행에서 그 `item_id`로 수집한 기록과 짝짓고, 모델이 보낸 `source_receipts`는
짝짓기·순서에 쓰지 않습니다(빠지거나 순서가 달라도 결과가 같음). 수집 기록이 없는 항목은
`source_missing`, 항목 `source_url`이 수집한 최종 URL과 다르면 `source_url_mismatch`로
기존 제목/인용/숫자/고유명 검사 실패와 함께 거부됩니다. 플러그인 0.4.11부터는 도구가 거부된 항목만 빼고 나머지를
제출하며 뺀 항목과 이유를 결과의 `dropped_items`에 적습니다. 에이전트는 다시 호출하지 않습니다. 근거가 있는 항목이
하나도 없으면 `source_quality` 오류와 `failed_items`를 돌려주고, 이때만 빈 항목으로 한 번 더 호출합니다. 0.4.6부터 이 재호출의 `report_path`가 앞 결과의 `report.report_path`(이번 실행에 저장된 사본)여도 도구가 그 저장본을 그대로 읽으며, 다른 실행의 저장 경로는 계속 `report_path_not_allowed`입니다. 다른 job이나 실행에서 수집한 항목은 이번 실행의 기록을 찾지
못하므로 `source_missing`으로 거부됩니다. 중복 `item_id`(`source_identity`), 무결성이 깨진 기록,
크기·시간 위반은 계속 전체 거부입니다. 멱등 비교용 `input_sha256`은
항목과 플러그인이 찾은 receipt 식별자(항목 순서)로 계산하므로 같은 항목의 재호출은 같은
값이 됩니다. 제출하는 항목은 모두 검사를 통과한 것입니다. 준비한 요청 바이트는 재시도에도 바꾸지 않습니다.
이는 직접 제출 추적일 뿐 Publisher Ed25519 서명이나 독립 Attester의 권한이 아닙니다.

직접 송신은 Publisher와 같은 요청당 45초·전체 60초·자동 시도 3회로 제한합니다. 이
예산 안에서 DNS `no-send`, 시간 초과·연결 끊김·TLS 같은 전송 실패, 5xx 등 불확실 응답은
같은 바이트와 같은 멱등 키로 다시 보냅니다. Gateway는 같은 키의 재전송에 200
`duplicate: true`와 같은 보고서 ID로 답하므로 보고서가 두 번 생기지 않습니다. 409와
400·404·413·415·422는 다시 보내지 않습니다(플러그인 0.4.4). 401·403(`credential_rejected`)은 자격 증명의
문제일 뿐 보고서 문제가 아니므로 기록을 `uncertain`으로 남기고 그 호출 안에서는 다시 보내지 않으며, 자격 증명이
고쳐진 뒤의 재전송 대상으로 둡니다. 현재 전송이 `delivery_uncertain`이나 `credential_rejected`로 끝나면
이전 기록 재전송도 하지 않고, 남은 예산이 10초 미만이면 재전송 시도를 시작하지 않습니다.
현재 제출의 결과가 정해진 뒤 같은 호출은 같은 job의 이전 outbox 기록 중 `uncertain`(또는
시도가 1회 이상인 `pending`)이고 생성 7일 이내, 시도 5회 미만인 기록을 최대 2건, 별도
30초 예산 안에서 1회씩 다시 보냅니다. 생성 시각은 저장된 요청의 `generated_at`입니다.
잠금이 잡힌 기록은 건너뛰고, 현재 결과는 바뀌지 않으며, 다시 보낸 건이 있을 때만 결과에
`redrive` 개수(`attempted`·`persisted`·`still_uncertain`)를 더합니다. 0.4 이전 형식 기록과
legacy/mixed Attester 기록은 자동 재전송하지 않습니다. 같은 UID가 receipt와 도구를
쓰기 때문에 파일 보호는 그 UID의 침해나 비협조에 대한 위조 불가능성을 보장하지 않습니다.
수집 원본은 항목당 최대 2 MiB, 실행당 최대 100개로 제한하지만 활성화 전에는 data owner가
보존 기간·접근자·폐기 방법을 별도 승인해야 합니다. 이번에는 공개 원본을 수집하지 않았습니다.

###### 보고서 원본 계약 (PROD-ADR-0020)
<!-- core-payload-level:4 -->

`ingestion-v1` 필드는 바뀌지 않고 의미만 정해집니다. `source_text`는 에이전트가
확정한 전체 일일 보고서 Markdown의 UTF-8 바이트에서 CRLF만 LF로 바꾼 바이트이고
`source_sha256`은 그 바이트의 SHA-256입니다(PROD-ADR-0020 1.1.0, 플러그인 0.4.7부터).
단독 CR은 그대로 두며 다른 개행·Unicode 정규화는 하지 않습니다. 이 변환은 새로
확정된 보고서를 처음 저장·제출할 때만 하며, 이미 저장된 사본(재시도 경로)·Outbox·
receipt·Export·ACK는 다시 정규화하거나 해시하지 않습니다. 에이전트의 원본 파일도
바꾸지 않습니다. `source_ref`는
`hermes-source-set:<receipt 집합 정본 JSON의 SHA-256>`으로 유지되며, 그 JSON 바이트는
실행별 비공개 기록 `source-set.json`으로 남아 Source Receipt 검증과 증거를 잇습니다.
0.3.0까지는 이 receipt 집합 JSON이 `source_text`였고, Blog-data ADR-0097은 이를 원본
보고서로 그대로 렌더링합니다. 운영 Gateway는 이미 schema 7이므로 0.4.0 이전 플러그인을
이 Gateway에 다시 붙이지 않습니다. 이 계약 이전에 수집된 기존 16개 보고서는 backfill에서
제외되어 저장된 바이트와 해시를 그대로 유지합니다.

- 저장 먼저: 도구는 보고서를 검증한 뒤 cron 실행을 확인하고, Gateway 경로보다 먼저
  `~/.hermes/data/research-report-store/<job_id>-<execution_id>/`(0700)에 `report.md`
  (정확한 바이트), `email.html`, `telegram.txt`, `manifest.json`(job·execution·scheduled
  시각, 각 출력 다이제스트)을 한 번만 만듭니다(0600, 완성된 임시 파일의 link로
  생성, 덮어쓰기 없음). receipt가 있을 때만 `source-set.json`을 더합니다. 같은 실행의
  재제출은 `report.md` 바이트만 비교해 같으면 저장된 출력을 다시 렌더링하지 않고 돌려주고
  (플러그인 갱신 뒤 렌더러가 바뀌어도 충돌이 아님), 다르면 파일을 바꾸지 않고
  `report_conflict`와 함께 먼저 저장된 보고서의 경로를 돌려줍니다. 잠금을 쥔 채 이 실행 디렉터리에 남은 `.tmp-*`를 먼저
  지워 중단된 생성(링크 2개)을 복구합니다. Hermes cron 출력 보존 기간과 무관하게
  플러그인이 소유합니다.
- 항목이 없는 날: `items`가 빈 목록이면(`source_receipts`와 무관) 보고서를 저장·렌더링하고
  `gateway: "skipped_no_items"`를 결과에 남기며 Gateway에는 보내지 않습니다
  (`ingestion-v1`은 항목 1~100개).
- 파생 출력: 이메일 HTML과 Telegram 텍스트는 저장된 `report.md`에서만 표준 라이브러리
  렌더러로 만듭니다(모든 텍스트 escape, 제목·문단·목록, 링크는 평문 URL). 이메일에는
  `report-sha256` meta가, manifest에는 두 출력의 `derived_from_sha256`이 기록되어
  Gateway·이메일·Telegram이 같은 저장 바이트에서 왔음을 비교할 수 있습니다. Telegram
  분할은 Hermes가 합니다. 도구 결과의 `report`(경로·다이제스트)는 Gateway 응답과 관계없이
  반환되며, 이메일·Telegram·Gateway 결과는 따로 판정합니다. 공유 scratch 파일
  `email_body.html`은 쓰지 않습니다.
- 거부와 `BLOCKED`: 누락·빈 값, 확정 전 자리표시, 잘못된 UTF-8(고립 surrogate),
  탭·개행 외 제어 문자, 양방향 embedding·override·isolate 문자(U+202A~U+202E,
  U+2066~U+2069, `report_bidi_control`; zero-width joiner는 허용), 524288 code point 초과
  또는 보고서만으로 요청 1 MiB 초과는 보고서 단위 오류로, 경로 없이 `state: "BLOCKED"`를
  돌려주고 저장·네트워크 호출 전에 멈춥니다. 저장 뒤 Gateway 쪽 실패(receipt, 항목 검증,
  항목을 더한 요청 크기 등)는 보고서 경로와 함께 돌려줍니다. 렌더러의 링크·제목 처리는
  역추적 없는 선형 시간입니다. 잘라내거나 receipt JSON,
  다이제스트, 모델 조각으로 대신하지 않습니다. Gateway 보고서 ID는 기존 outbox 기록의
  `response.id`로 복구합니다.
- 신뢰 경계: 보고서 바이트는 출력의 동일성만 증명하고 내용의 진실성은 증명하지
  않습니다. collector receipt는 같은 UID의 감사 결속이지 생산자 인증·독립
  Attestation이 아니며, Attester는 `source_text`를 읽지 않고 항목을 독립 수집으로
  검증합니다. 다섯 경계는 서로 대신하지 않습니다.
- 지표(소유자 결정 "textfile collector"): `submit_research_report`가 끝날
  때마다 플러그인이 `~/backups/metrics/hermes_research.prom`을 같은 디렉터리의 임시
  파일·fsync·`os.replace`로 원자 교체합니다(0644, 비밀·식별자 없음). node-exporter
  textfile collector가 이 디렉터리를 읽으며(`create_host_path: false`), 디렉터리가 없으면
  쓰지 않고 만들지도 않습니다. 값은 `~/.hermes/data/research-metrics/state.json`(0600)에
  남아 실행 사이에 이어집니다. 지표는 `job_kind`별
  `hermes_research_last_outcome_timestamp_seconds{outcome}`(`submitted`,
  `stored_no_items`, `gateway_error`, `validation_rejected`(출처 검사에서 모든 항목이 거부됨, 플러그인 0.4.11),
  `blocked`, `conflict`, `store_failed`),
  `hermes_research_last_success_timestamp_seconds`(성공 전에는 처음 기록한 시각),
  `hermes_research_last_report_bytes`, `hermes_research_blocked_total{blocked_reason}`이고
  label 값은 고정 enum뿐입니다. 지표 실패는 도구 결과를 바꾸지 않습니다. 경보는
  `HermesResearchNoSuccess`(26시간 성공 없음, 30분)와 `HermesResearchBlocked`(마지막
  성공보다 늦은 `blocked`·`store_failed`)이고 대시보드는 `Applications/hermes-research`입니다.
  Pushgateway는 쓰지 않습니다. Hermes가 다른 계정으로 돌면 그 계정의 `~/backups/metrics`가
  없으므로 textfile은 생기지 않습니다. 서버 B(native Windows)에는 이 디렉터리가 없으므로
  플러그인은 같은 state에서 만든 같은 이름·label의 series를 OTLP/HTTP JSON으로 Alloy
  `hermes-otlp`에도 보냅니다(`service.name=hermes-research`,
  `service.instance.id`=호스트 이름, gauge와 누적 단조 sum, 단위 없음이라 Prometheus 이름에
  접미사가 붙지 않음). 기본 endpoint는 `https://hermes-otlp.hy.home.arpa/v1/metrics`이고
  `RESEARCH_OTLP_METRICS_URL`로 바꿀 수 있으며 HTTPS 또는 loopback HTTP만 씁니다. 잠금 밖에서
  5초 제한으로 한 번만 보내고 실패는 무시합니다. textfile과 OTLP가 한 호스트에서 함께 돌면
  같은 series가 두 경로로 들어오므로 전환 기간에는 서버 A에 OTLP 토큰 파일을 두지 않습니다.
- Rollback: 플러그인과 프롬프트는 직전 0.4.x 판과 그 블록으로만 되돌립니다(아래 플러그인
  rollback 절차). receipt JSON을 `source_text`로 보내던 0.3.0 이하로는 되돌리지 않습니다.
  Gateway schema 되돌리기는 위 Overview의 전환 전 백업 복원 절차를 따르며, 더 높은 schema DB에
  이전 이미지를 붙이지 않습니다. 저장된 보고서 디렉터리는 지우지 않습니다.

아래 두 스크립트는 systemd가 있는 Linux Hermes 호스트용이며 서버 B에서는 쓰지 않습니다.
`deploy/update-cron-prompts.sh`는 각 작업 프롬프트에 `DIRECT RESEARCH SUBMISSION`
표지가 정확히 한 번 있어야 진행하고, 아니면 작업 ID와 개수를 출력하고 아무 작업도
고치지 않습니다. 표지 앞 작업 문구에 공유 scratch 파일 `email_body.html`이 남아 있어도
(호스트 규칙 8) 작업 ID를 출력하고 멈추므로, 그 규칙을 먼저 지워야 0.4.0 블록이
설치됩니다. 이미 현재 블록인 작업은 건드리지 않습니다.
`deploy/update-hermes-plugin.sh`의 거부 메시지는 경로와 8진 mode를 함께 출력합니다.

플러그인 rollback은 서비스 중지 뒤 현재 디렉터리를 보존하고, 빈 0700 대상에
source-only backup의 정확한 파일 집합만 복원합니다(overlay 금지). `doctor` 확인 뒤에도
재시작은 별도 승인을 받아야 하며, 이 작업은 운영 rollback이나 재시작을 실행하지 않았습니다.

###### Companion Evidence v1 계약
<!-- core-payload-level:4 -->

Hermes 생산자가 후보 하나마다 함께 넘기는 직접 수집 기록입니다. 기존 후보
producer v1.0.0의 필드는 바꾸지 않습니다. 합성 예시는
[후보](./tests/fixtures/companion-candidate-v1.json)와
[증거](./tests/fixtures/companion-evidence-v1.json)이며 검증 구현은
[evidence.py](publisher/evidence.py)입니다.

| 필드 | 규칙 |
| --- | --- |
| `schema_version` | `hermes-companion-evidence/1` |
| `producer` | `name`, `version` 두 문자열만 허용 |
| `job_id`, `run_id` | 대기함 키와 후보 내용이 정확히 일치 |
| `candidate_sha256` | 후보 원문 바이트의 SHA-256 |
| `scheduled_at` | 해당 Cron 실행의 예정 시각, 시간대 포함 |
| `items[]` | 후보 `items`와 같은 수·순서, 한 항목에 한 기록 |
| `items[].index` | 후보 항목 순번(0부터) |
| `items[].source_url` | 후보 항목 `source_url`과 동일, 누락 시 보고서 전체 보류 |
| `items[].fetched_url` | 실제 응답을 받은 최종 HTTPS URL |
| `items[].fetched_at` | 응답 바이트를 받은 실제 시각, 시간대 포함, 밀리초까지 |
| `items[].http_status` | 2xx 정수 |
| `items[].body_sha256` | 전송·콘텐츠 인코딩을 해제한 실제 HTTP 응답 본문 바이트의 SHA-256 |
| `items[].cache` | `{hit:false,key_sha256:null}` 또는 `{hit:true,key_sha256:<64 hex>}` |
| `items[].tool_call_id` | 취득을 수행한 도구 호출 식별자, 1~128자 |
| `items[].status` | `complete`만 허용, 부분 실패·실패·취소는 보고서 전체 보류 |

모든 시각은 `scheduled_at` 이후, 후보 `generated_at` 이전이어야 합니다. 캐시
적중은 캐시 생성 시각이 아니라 원래 직접 수집 시각을 기록하므로 실행 예정
시각보다 이를 수 있습니다. 보고서 `collected_at`은 항목 `fetched_at`의 최댓값이며
추정·대체하지 않습니다. 중복 키·알 수 없는 필드·형식 오류는 모두 거부합니다.

이 검증은 구조와 결속만 확인하며 생산자 인증이 아닙니다. 구조 PASS만으로는
어떤 게이트도 열리지 않습니다.

###### 생산자 계약 버전과 이관
<!-- core-payload-level:4 -->

항목 필드 집합이 바뀌면 `schema_version`을 올립니다. Publisher는 고정 검증기의
필드 집합만 받으며 같은 1.0.0이라도 필드가 다른 후보를 호환으로 보지 않습니다.
변경 전 1.0.0 후보는 원본·후보 파일 그대로 보존하고 대기함에 넣지 않습니다.
필요하면 Hermes가 원본에서 새 버전으로 다시 내보내며, 대기함에 없던 실행이므로
기존 기록과 충돌하지 않습니다. Hermes의 저장 전 검증기는 main 검증기
`957d047c…`와 같은 판정을 내야 합니다.

###### 직접 제출 경로와 시간 제한
<!-- core-payload-level:4 -->

Hermes 플러그인 `submit_research_report`(Hermes 소유)와 복구용 Publisher
`dispatch`는 같은 Webhook에 제출합니다. Publisher 복구 경로는 `source_quotes`를 보내지
않으므로 이 경로의 항목은 항상 `SOURCE_UNVERIFIED`로 보류됩니다. 두 구간의 인증은 서로 다르며, A 호스트의
요청 성공을 Worker나 Gateway의 성공으로 대신하지 않습니다.

```text
Hermes(호스트) ─HTTPS─▶ Traefik 정확한 경로 ─▶ n8n ─Queue─▶ n8n-worker
   ─HTTP(n8n_blog_ingest_net)─▶ blog-ingestion ─▶ SQLite(로컬 디스크)
```

- 진입: `n8n` 라우터에는 gateway SSO가 없고 이 경로 접두사를 제외합니다. [운영 경로](../../../../01-gateway/traefik/dynamic/hermes-webhook.yml)는
  `Host` + 정확한 `Path(/webhook/hermes-blog-ingestion)` + `POST`만 일치시키고,
  출발지 `HERMES_WEBHOOK_SOURCE_IP`(서버 B `192.168.0.22/32`; Hermes는 native Windows로
  이전)만 허용하고(A의 과도기 허용은 HERMES-MOVE-H01에서 제거), 본문 1 MiB, 분당 6회로 제한합니다. Traefik은 LAN
  클라이언트의 자기 주소를 봅니다. Hermes, OpenClaw, blog-data가 모두 `192.168.0.22`에서
  보내고 `edge_net` 컨테이너는 n8n 컨테이너에 직접 닿을 수 있으므로 실제 인증
  경계는 출발지 제한이 아니라 n8n `headerAuth`입니다. 같은
  경로의 다른 메서드와 후행 슬래시 변형은 `n8n` 라우터에 일치하지 않고, 다른 LAN 출발지는
  403입니다. 다른 Webhook 경로와 n8n 화면은 `n8n` 라우터를 탑니다. 이 경로는
  `/webhook/*` 전체를 열지 않습니다. 운영 `dynamic/` 반영은 승인 단위입니다.
- 인증 분리: Hermes→n8n은 Webhook `headerAuth`(헤더 `X-Hermes-Ingest-Token`),
  n8n→Gateway는 `Authorization: Bearer`의 수집 전용 Token입니다. 둘은 별도 n8n
  자격 증명이며 Gateway 설정에는 SHA-256 다이제스트만 둡니다. Windows 조회·ACK는
  `export_read`·`export_ack`, 서명자는 `attest`, 운영자 Review는 `review` 범위로 각각 따로 발급합니다.
- Gateway: `blog-ingestion` 프로필, 이미지 `hy-home/blog-ingestion:<Blog-data 커밋>`,
  pull 금지, 읽기 전용 루트, UID 10001, 권한 제거, 공개 포트 없음입니다.
  `n8n_blog_ingest_net`(내부·격리 게이트웨이, `10.250.20.0/24`)에는 `n8n-worker`와
  Gateway만 있어 호스트와 다른 컨테이너가 닿지 못합니다. 같은 망의 평문 HTTP는 이
  격리를 전제로 합니다. capture 설정이 없어 A에서는 Vault 쓰기가 꺼져 있습니다.
- 신뢰: 직접 경로에서 생산자를 증명하는 것은 Webhook Token뿐입니다. Publisher의
  Ed25519 Companion 검증을 대신하지 않으므로 직접 제출분은 Gateway의 `received`와
  Review 대기까지만 갑니다. Publisher도 같은 Webhook·Gateway 자격 증명을 쓰므로
  Gateway는 서명 검증을 거친 Publisher 제출과 직접 제출을 구별하지 못합니다. 따라서
  직접 경로가 켜지면 Publisher의 Ed25519 보장은 Gateway에서 효력이 없고, Webhook
  Token이 LLM 에이전트인 Hermes 프로세스 안에서 읽히며, Token 회전이 두 경로를 함께
  멈춥니다. 서명 결속을 직접 경로에 싣는 계약, 또는 Publisher 전용 경로·자격 증명은
  Blog-data·Hermes와 버전을 맞춰 먼저 정해야 하며 아직 없습니다.
- 시간 제한: Gateway 요청 20초 < 흐름 `executionTimeout` 30초(Worker가 실행을
  시작한 뒤부터) < 제출자 시도 45초(Queue 대기 포함)입니다. Traefik v3 기본
  `readTimeout` 60초는 요청 본문 읽기만 제한하고 상류 응답 대기 제한은 없습니다.
- 재시도: 제출자(플러그인 또는 Publisher)만 소유합니다. 네트워크 오류·시간 초과와
  429·500(Gateway 미도달 시 n8n 응답)·502·503·504는 같은 바이트와 멱등 키로 제한
  재시도합니다. 저장 뒤 재전송은 200 중복이 되므로 안전합니다. 400·401·403·409·413·
  422는 다시 보내지 않습니다. 404는 흐름이 게시되지 않은 상태이며 Publisher는 이를
  영구 거부로 처리하므로, 흐름 게시를 해제하기 전에 Publisher 실행기를 먼저 멈춥니다. 흐름에는 재시도와 예약 실행을 두지 않습니다. `uncertain`, 영구
  거부, 재시도 소진은 성공이 아니며 `dispatch` 종료 코드 1입니다.

###### Attestation과 Resource Export
<!-- core-payload-level:4 -->

Gateway는 `POST /v1/ingestions/{id}/attestations`의 Ed25519 서명이 저장된 보고서와
맞을 때만 후보마다 Export를 만듭니다. 서명 대상은 `blog-data-attestation/2`, NUL,
`{producer, job_id, run_id, fire_id, source_sha256, content_sha256, verified_items,
evidence_sha256}` 정규 JSON이며 `content_sha256`은 멱등 키를 뺀 요청 전체의 정규 JSON SHA-256입니다. 이 서명은 Hermes
Companion 서명과 다른 계약·다른 키입니다.

서명자는 `python3 -I -m publisher.cli attest-queue`이며 Hermes·n8n·Publisher와 다른
전용 계정 `hermes-attester`로 실행합니다. Gateway의 `GET /v1/attestation-queue`에서
미서명 보고서를 읽고 `GET /v1/ingestions/{id}/request`의 정규 요청 바이트를 받아
항목마다 원본을 확인한 뒤, 확인된 항목만 `attestation/2`로 서명해 보냅니다.
서명 대상은 요청 `content_sha256`과 확인된 항목, 증거 해시입니다. 개인키는 그 계정
또는 root 소유 PEM으로 기타 권한이 없어야 하며 그룹 읽기는 서명 계정의 기본 그룹일
때만 허용됩니다. 키는 n8n, Webhook 처리기, Publisher 계정, 저장소에 두지 않습니다.
`192.168.0.13/32` 허용은 서버 A의 모든 호스트 프로세스를 통과시키므로 실제 경계는
`attest`+`read` Token입니다. 조회 경로 `blog-attestation-read`는 위 두 GET만 연결합니다.

```bash
python3 -I -m publisher.cli attest-queue \
  --gateway "https://blog-export.<DEFAULT_URL>" \
  --auth-header-file <private attest header> --signing-key <private PEM> --key-id <key_id> \
  --state-dir <state> --evidence-dir <evidence>
```

출력은 `attested`·`held_items`·`skipped`·`retry`·`rejected` 개수 한 줄이며
`rejected`가 있으면 종료 코드 1입니다. 보고서·항목 본문과 URL, 자격 증명은 출력하지 않습니다.

###### 항목 단위 Attester
<!-- core-payload-level:5 -->

- 원본 가져오기는 SSRF 방어를 거칩니다. https만, 사용자 정보와 홈 영역 이름 금지,
  해석된 주소가 모두 전역 라우팅 가능해야 하며 검증한 IP로만 연결합니다. 크기 2 MiB,
  리다이렉트 5회와 HTTP 입출력 20초를 적용하고 끌 수 있는 스위치는 없습니다.
  Linux Attester의 DNS 자식은 조회당 5초로 제한하고 실패를 일시적인 `dns`로
  처리합니다. DNS는 HTTP 기한의 잔여 시간과 결속하지 않으므로 마지막 조회가
  기한을 최대 5초 넘길 수 있고 프로세스 생성·종료·회수는 OS 조건에 좌우됩니다.
  한 조회의 주소가 128개 또는 응답이 16 KiB를 넘으면 전체 조회를 거부합니다.
  IPv4·IPv6 멀티캐스트도 직접 주소, DNS 응답과 리다이렉트에서 거부합니다.
- 검사는 필수 필드, `source_quotes` 1~3개(정규화 후 20자 이상)가 페이지 본문에 있는지,
  제목·본문의 숫자와 고유명이 원본에 있는지입니다. 하나라도 실패한 항목은 `held`
  (`SOURCE_UNVERIFIED`)이며 승인되지 않은 작업은 항목 전부가 보류됩니다.
- 일시 실패(통신·5xx 등)는 최초 시도 후 6시간까지 다음 실행에서 재시도하고 그 뒤
  미확인으로 확정합니다. 서명한 본문은 전송 전에 저장하므로 응답을 잃어도 같은
  바이트를 다시 보내며 Gateway는 200 중복으로 응답합니다. 격리된 보고서는 상태가
  409이고 본문의 JSON 객체가 `{"error":"REPORT_QUARANTINED"}`와 같은 경우에만 건너뜁니다. 이는 고정
  응답 스키마 기준이며 실제 운영 Gateway의 해당 응답은 별도 확인이 필요합니다.
- 대기열은 실행마다 처음부터 최대 10페이지를 읽습니다. 앞쪽의 로컬 종결 항목이
  계속 남으면 뒤의 보고서가 밀릴 수 있고, 격리 해제된 항목의 로컬 `skipped` 상태도
  자동으로 해제되지 않습니다. 안정적인 순번·종결 처리·재시도·격리 해제와 복원
  계약은 Blog-data와 정해야 합니다. 현재 페이지 커서를 장기 저장하지 않습니다.
- 증거(항목별 결과·코드·응답 SHA-256·확인 시각)는 보고서마다 `--evidence-dir`에,
  진행 상태는 `--state-dir`에 0600 파일로 둡니다.
- 실행 단위는 `deploy/hermes-attester.service`(oneshot)와 `.timer`입니다. 비밀은
  `/etc/hermes-attester/`에 두며 런타임 Python은 HTMLParser 보완이 반영된 최신 패치
  판본이어야 합니다(RUN-0053 기록).
- 운영 반영은 저장소 스크립트로 합니다. `sudo bash deploy/install-attester.sh`는 병합된
  `origin/main`의 Attester release를 설치하고 `.env`의 `DEFAULT_URL`로
  `/etc/hermes-attester/environment`를 만든 뒤 한 번 수동 실행해 통과할 때만 timer를 켭니다
  (실패하면 timer를 멈춥니다).
- 플러그인과 Cron 프롬프트는 서버 B의 Hermes 작업공간이 반영합니다. 플러그인은 producer
  저장소의 tag로 설치하고, 프롬프트는 `jobs.json`을 백업한 뒤 Cron 세 개의 직접 제출 문단만
  `deploy/research-submission-prompt.txt`로 바꿉니다. 문단 앞의 보고서·메일 지시, 주기, 전달 대상은 그대로입니다.
  `deploy/update-hermes-plugin.sh`와 `deploy/update-cron-prompts.sh`는 Linux Hermes 호스트에서만
  돌며, 앞 스크립트의 파일 목록은 플러그인 묶음 시험의 기준으로도 쓰입니다.
- 플러그인은 n8n과 같은 필드 집합만 받고, 항목마다 기사 제목·40자 이상 요약을 요구하며
  보고서 제목·`Report submitted` 같은 자리표시 문구와 원문 URL 없는 인용을 Hermes 안에서 거부합니다.
  출처 검증 규칙(`publisher/source_check.py`)은 바꾸지 않습니다.

Windows B와 서버 A 호스트는 `blog-export.hy.home.arpa`의 정확한 경로만 씁니다.
Gateway는 `n8n_blog_ingest_net`(n8n-worker)과 `blog_export_net`(Traefik)에만 연결되고
포트를 공개하지 않습니다. 서버 B 인계 계약은 다음과 같습니다.

| 항목 | 값 |
| --- | --- |
| HTTPS 기준 주소 | `https://blog-export.<DEFAULT_URL>`(서버 A `<HOST_LAN_BIND_IP>:443`, `*.<DEFAULT_URL>` SAN). 이 사이트는 `blog-export.hy.home.arpa`, `192.168.0.13` |
| CA 공개 인증서 | 서버 A의 mkcert 루트 `rootCA.pem` 공개 인증서. 수신기 설정의 CA 파일로 고정하며 지문은 적용 단계에서 운영자가 기록 |
| 출발지 | Export 조회·ACK는 `<BLOG_EXPORT_RECEIVER_IP>/32`, Attestation은 `<HOST_LAN_BIND_IP>/32`(값은 `.env`, Traefik 환경으로 전달). 이 사이트는 `192.168.0.22`, `192.168.0.13` |
| 인증 | `export_read`, `export_ack` 각각 별도 Bearer 토큰(Gateway에는 SHA-256만 저장) |
| API·수신기 | Blog-data Resource Export 2.0(파일은 `application/json` record)과 Node.js 수신기 `scripts/ops/receive-hermes-exports.mjs`, 둘 다 `dev` `bcefdc0c0bc4fced9c47d0624d6ca815ddbcaf48`. 수신기는 1.0 Manifest를 `UNSAFE_MANIFEST`로 거부 |
| 렌더링 | Markdown 렌더링·템플릿·Vault 규칙은 서버 B 수신기가 자기 checkout으로 처리합니다. `template_version`은 A와 B 사이에서 맞추지 않으며, 템플릿·양식 변경은 서버 A 이미지 교체 사유가 아닙니다 |

###### Blog-data Gateway 계약 비교
<!-- core-payload-level:4 -->

고정본은 Blog-data `dev` `a6d0957`의 1.0.0, 비교 대상은 2026-10-31 `dev`
`1a4cd60`의 1.1.0입니다.

| 파일·범위 | 비교 결과 | Publisher 영향 |
| --- | --- | --- |
| `ingestion-v1.schema.json` | 바이트 동일 | 없음 |
| `synthetic-report.json` | 바이트 동일 | 없음 |
| `POST /v1/ingestions` 요청·200·201·오류 응답 | 정의 동일 | 없음, 고정 개정 유지 |
| `receipt`, `error`, `summary`, `capture` 정의 | 동일 | 없음 |
| `candidates` 정의 | 항목에 `matching`, `review_count`, `latest_review` 추가 | 후속 조회 도구만 해당 |
| `review`, `reviewReceipt`, `reviews`, `/v1/candidates/{id}/reviews` | 추가 | 후속 조회 도구만 해당 |

수신 경로는 호환되므로 고정 개정·Fixture와 기존 대기함의 계약·본문·목적지를
바꾸지 않습니다. 후속 조회 도구가 새 응답을 쓰게 될 때 별도 승인으로 조회용
계약 참조를 추가합니다. 현재 조회 API에는 전문 검색 매개변수가 없고
`date`, `kind`, `status`, `review_status`, `limit`, `after` 필터만 있습니다.

###### Configuration
<!-- core-payload-level:4 -->

Gateway는 [n8n Compose](../../docker-compose.yml)의 `blog-ingestion` 서비스입니다.
기존 프로필 선택에는 포함되지 않으며 `--profile blog-ingestion`과 로컬에 빌드된
고정 이미지가 있어야 시작합니다. `n8n-worker`는 기본 구성에서
`n8n_blog_ingest_net`에 붙으므로 다음 Worker 재생성 때 빈 내부망 하나가 추가됩니다.
호스트 경로 `${DEFAULT_WORKFLOW_DIR}/blog-ingestion/data`와 `config.json`은 미리
만들어야 하며 없으면 시작이 실패합니다. Hermes 홈, Vault, Blog-data 체크아웃,
Docker 소켓은 어느 컨테이너에도 연결하지 않습니다.

###### 생산자 인증
<!-- core-payload-level:4 -->

생산자 신뢰 경계는 분리 서명 하나로 정합니다.

1. 원천 Receipt는 취득 시점에, 최종 Companion은 후보 확정 뒤에 만듭니다. 각
   기록은 임시 파일에 쓰고 fsync한 뒤 rename으로 게시하며, 게시가 끝나기 전의
   응답 바이트나 Receipt는 요약·내보내기·서명에 쓰지 않습니다. 이 순서는 영속화
   전 소비를 막을 뿐 디스크 장애에 대한 보장은 아닙니다.
2. Hermes LLM 도구·내보내기와 다른 제한 생산자 계정이 Ed25519 개인키를 보관합니다.
   이 계정은 자신의 Receipt와 확정 후보를 읽어 Companion v1을 만들고 서명합니다.
3. 서명 파일은 Companion과 같은 이름에 `.sig`를 붙이며, 생산자는 서명 파일을 먼저
   쓰고 Companion을 나중에 게시합니다. 내용은
   `{schema_version:"hermes-companion-signature/1", key_id, algorithm:"ed25519",
   signature}`이고 서명 대상은 `hermes-companion-evidence/1` 뒤에 NUL 한 바이트와
   Companion 원문 바이트를 이은 값입니다.
4. Publisher는 공개키만 담은 추적 파일 [producer-keys.json](publisher/producer-keys.json)을
   읽습니다. 항목은 `key_id`, `algorithm`, `public_key`(원시 32바이트 base64),
   허용 `jobs`, `not_before`, `not_after`, 선택 `revoked_at`입니다. 폐기는 소급하여
   이미 대기함에 있는 기록도 다시 막습니다. 같은 `key_id`가 둘이면 거부합니다.
5. [trust.py](publisher/trust.py)의 판정 하나를 `dispatch`, 전송 처리기,
   요청 결속, 재전송 경계가 함께 쓰며 HTTP 전송기는 그 결과 표지를 확인합니다.
   서명·키·구조 중 하나라도 실패하면 모든 경계가 `blocked`입니다.

같은 계정의 서명 없는 JSON, `trusted=true` 같은 표지, 강제 실행 옵션은 없습니다.
추적 키 저장소는 비어 있으므로 실제 키를 검토해 추가하기 전까지 운영 기본값은
`blocked`입니다. 키 추가·회전·폐기 절차는 RUN-0053을 따릅니다.

서명 계약의 정본은 [trust.py](publisher/trust.py)의 `DOMAIN`, envelope 필드,
저장소 검증입니다. Hermes 생산자에게 전달하는 조건은 다음과 같습니다.

- `key_id`는 `[a-z0-9][a-z0-9._-]{0,63}`, `jobs`는 정확한 작업 ID 목록,
  `not_before`·`not_after`·`revoked_at`은 시간대가 있는 ISO 8601이며
  `not_before < not_after`입니다. 같은 공개키를 두 `key_id`로 등록할 수 없습니다.
- 공개키 지문은 원시 32바이트 공개키의 SHA-256 16진수입니다. 등록 PR에는 이
  지문과, 개인키가 생산자 계정 밖으로 나간 적 없다는 보호 생성·보관 증거를
  함께 둡니다. 운영자가 생산자 계정에서 따로 받은 지문과 일치해야 등록합니다.
- 개인키는 Publisher, 이 저장소, 시험 기록으로 가져오지 않습니다. 시험의 합성키는
  추적 저장소에 넣지 않습니다.

###### 보호 설치
<!-- core-payload-level:4 -->

운영 전제는 코드가 확인합니다. `python3 -I`로 격리 실행해야 하며, 인터프리터,
venv 설정, 존재하는 모든 import 경로, 적재된 모듈 원본 파일(서명 검증과 인증
자식 프로세스가 쓰는 `ssl`·`http.client` 포함),
Publisher 모듈 전체와 키 저장소의 모든 상위 경로가 root 소유이고 group·other
쓰기 권한이 없으며 실행 계정이 쓸 수 없어야 합니다. 실행 계정이 아닌 다른 일반
계정(예: Hermes 생산자) 소유도 거부합니다. root로 실행하면 항상 막힙니다.
이 검사는 봉인된 설치 위의 탐지선입니다. 바이트코드 캐시, `.pth`, 검사 전에 실행된
코드는 root 소유 release가 보호합니다.

설치물은 사용자 작업 사본이나 편집 가능 설치가 아닙니다. 운영자가 검토된 커밋을
`git archive --format=tar <commit> -- infra/07-workflow/n8n/workloads/hermes-blog-ingestion`
으로 만들고 root가 `python3 -I install.py --archive <tar>`로 설치합니다(Attester는 `--role attester`). clone,
tar, 설치기는 root 전용이어야 하며 설치기는 root 전용이 아닌 tar와 prefix 상위
경로를 거부합니다. 설치기는 pax 머리글의 커밋 ID로
`/opt/hermes-publisher/releases/<commit>`을 만들고, 명시된 Publisher 모듈 목록과
키 저장소·`requirements.lock`만 꺼내며(생산자 쪽 모듈은 설치하지 않음), lock을
`--require-hashes --only-binary :all:`로 새 venv에 설치하고 pip를 제거합니다. 같은
커밋을 다시 설치하지 않으며 되돌리기는 실행기를 이전 release로 바꾸는 것입니다.
실행 계정 검증은 `<release>/venv/bin/python -I -m publisher.cli verify-install`이
`{"keys": N, "runtime": "protected"}`를 내는지로 확인합니다.

Gateway 수신 인증 파일도 그 전용 계정만 읽을 수 있어야 하며, Hermes
계정이 읽을 수 있으면 Webhook을 직접 호출해 생산자 인증을 우회할 수 있습니다.
Companion 디렉터리는 생산자 계정만 쓸 수 있어야 합니다.
먼저 고정된 증거·서명이 이기므로 다른 계정이 먼저 쓰면 그 실행은 영구히 막힙니다.
키 만료는 사용 시점에 확인하므로 미전송 기록은 `not_after` 전에 비워야 합니다.
이 변경 전에 서명 없이 저장된 증거는 서명을 덧붙이거나 덮어쓸 수 없어 계속
막히며, 복구는 새 실행으로 다시 만드는 것입니다.

#### Usage

##### Prerequisites

Attester는 Python 패키지(`pyproject.toml`, `requirements.lock`)와 `install.py`, `deploy/`로 서버 A의 제한된 프로세스에 설치한다. 플러그인은 서버 B의 Hermes 작업공간이 producer tag로 설치한다. Compose나 Dockerfile은 없다.

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

로컬 준비·상태 명령은 발행기 설명, 재현 가능한 시험 명령은 시험 설명을 봅니다.
배포 단위는 제한된 호스트 프로세스이며 설치물은 Interfaces의 "보호 설치"를 따릅니다.
Publisher의 운영 계정·설치·예약 실행은 없습니다(Attester는 서버 A에서 운영 중). `dispatch` 명령은 있으나 추적 키 저장소가 비어 있어
세 작업은 실제 인증 입력이나 네트워크 요청 없이 `blocked`를 반환합니다.

흐름은 `headerAuth` 수신 후 입력을 선별하고 Gateway에 전달한 응답을 확인합니다.
입력 선별은 전체 스키마 검증이 아니며 최종 판단은 Gateway가 담당합니다. 응답의
200·201 상태와 JSON 영속 수신 증거를 확인하기 전에는 성공을 반환하지 않습니다.
Webhook 경로는 `hermes-blog-ingestion`, 대상은 내부 격리망의
`http://blog-ingestion:8787/v1/ingestions`로 고정했습니다. 이전 경로
`hermes-blog-ingestion-contract-hold`와 `gateway.invalid`는 실수로 쓰이지 않게 막는
예약값이었고, 지금은 비활성 상태와 연결되지 않은 인증 참조가 같은 역할을 합니다.
운영 n8n에 가져오기·게시하는 일은 승인된 절차로만 수행합니다.

격리 시험에서는 고정된 `webhookId`를 가진 합성 흐름을 게시해 Webhook을 등록한 뒤,
추적된 흐름의 정확한 경로를 native helper로 확인하고, Worker와 외부 JavaScript
Runner를 거쳐 가짜 Gateway의 `201`·합성 영속 수신을 확인했습니다. 이는 추적된
흐름의 운영 요청이나 운영 Gateway 요청이 아닙니다. 이 격리 시험은 운영 수용을 뜻하지
않으며, 운영 상태는 위 상태 표를 따릅니다.

정확한 대상과 승인 조건이 확정되면 운영자가 암호화된 기본 인증 저장소와
승인된 비밀 관리 경로로 인증을 연결합니다. 저장소와 공개 흐름에는 비밀값이나
실제 인증 식별자를 넣지 않습니다. 실행 데이터 저장 제한은 관리자 접근이나
실행 중 메모리까지 격리한다는 의미가 아닙니다.

#### Checks

##### Readiness

###### Verification
<!-- core-payload-level:4 -->

합성 전송기는 실제 연결 없이 중단·재시도·응답 유실과 대조 상태를 확인합니다.
전송 중 중단은 미확정으로 복구하고, 일치하는 영속 저장 증거 없이 배달 완료로
바꾸지 않습니다. 인증·인증서·시간 초과의 합성 분류는 실제 통신 시험과 구분합니다.

`dispatch` 출력은 결과별 개수와 거부 이유 코드별 개수를 담습니다. 이를 기존
관측 체계에 연결하는 일은 설계만 있습니다. 가장 오래된 미서명·미ACK 대기 시간은 Gateway 자체 지표로 수집합니다(위 인터페이스 표). 보고서 식별자·제목·본문·비밀값을
지표 표지로 사용하지 않습니다. 알림 기준은 운영 주기 확인과 승인 후 정합니다.
조회 전용 후속 도구는 안정적인 HTTP 전송 후 별도 설계로 진행합니다.

서명되지 않았거나 승인 키가 아닌 증거는 검증 자료일 뿐 전송 권한이 아닙니다.
승인 키로 서명된 Companion이 모든 항목의 실제 수집 시각을 결속하기 전에는
발행기 전송이나 재전송을 시작할 수 없습니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

이 서비스의 런북은 다음과 같다.

- RUN-0053: `docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`

###### Related Documents
<!-- core-payload-level:4 -->

- [워크로드 목록](../README.md)
- [작업 탐색](../../../../../docs/03.specs/README.md): 진행 중인 작업은 현재 Task가 기록합니다.
- [운영 절차 탐색](../../../../../docs/05.operations/03.runbooks/08.workflows-and-automation/README.md): `RUN-0053`의 소스 검증·복구 범위를 확인합니다.

###### 상태 대응과 관측
<!-- core-payload-level:4 -->

새 상태 체계를 만들지 않고 기존 정본에 대응합니다. A의 Gateway 수신은 Windows
저장 완료로 승격하지 않습니다.

| 요청 상태 | 기존 정본 | 확인 위치 |
| --- | --- | --- |
| `produced` | Hermes Cron 실행 결과 | 서버 B Hermes profile home의 `cron/output`(Hermes 소유) |
| `queued` | Publisher `awaiting_contract`·`pending` | `publisher.cli status` |
| `ingested` | Gateway 영수증 `persisted:true`, `status:"received"`(201·200) | n8n 응답, Gateway `/v1/ingestions/{id}` |
| `export_prepared` | Attestation 뒤 Gateway Export `ready` | `GET /v1/exports?state=ready`(`export_read`) |
| `delivered_acknowledged` | Gateway Export `acknowledged`(ACK 201·200) | `GET /v1/exports/{id}`의 `ack_id`·`updated_at` |
| `retryable` | Publisher `pending`(다음 시도 예약)·`uncertain` | `publisher.cli status` |
| `quarantined` | Publisher `blocked`(신뢰 실패), 서명자 `rejected`·건너뜀, Gateway 격리 판정, Export `held`(`hold_reason`) | `status`, `attest-queue` 출력, Gateway Review, `GET /v1/exports?state=held` |
| `conflict` | Publisher `conflict`, Gateway 409 `IDEMPOTENCY_CONFLICT`, Export `conflict`(ACK 409) | `status`, n8n 응답, `GET /v1/exports?state=conflict` |

관측은 기존 체계를 씁니다. n8n 지표(`n8n-monitor`)의 흐름별 실행 성공·실패,
Traefik 라우터 지표(`addRoutersLabels`)의 `hermes-blog-ingestion-webhook` 상태 코드
(401·403·413·429·5xx), 컨테이너·디스크 지표, Gateway `/v1/summary`(`read` 범위)의
일자별 보고서 수와 종류·상태·중복별 후보 수, Publisher `status`의 대기 수입니다.
작업별 최종 수신 시각은 summary에 없어 Gateway 조회 API 확장이 필요합니다. Export
상태는 `export_read` 목록 조회로 셉니다. `state`별 `ready`·`held`·`conflict` 수와
가장 오래된 `ready`의 `created_at`이 미수신 시간이고, `acknowledged` 항목의
`updated_at`이 마지막 ACK 시각입니다. 서명 실패는 `attest-queue` 종료 코드와 Traefik
`blog-attestation` 422, 반복 429·5xx는 `blog-export-*` 라우터 지표로 봅니다.
Gateway 지표는 별도 listener(`blog-ingestion-metrics:9464`)를 Prometheus job
`blog-ingestion`이 수집합니다. 경보 기준은 운영 주기 확인 후 승인으로 정합니다.

## 적용과 확인

### 적용 방법

아래 역할 본문의 절차나 탐색 순서에 따라 사용합니다.

### 확인 기준

해당 문서에 선언된 확인 기준과 한계만 적용하며 실행·검증·인수를 구분합니다.

## 관계와 출처

### 관련 문서

현재 소유자와 의존 문서의 연결은 아래 역할 본문의 링크가 소유합니다.

### 외부 근거

외부 출처와 적용 한계는 아래 역할 본문에 선언된 범위이며 권한을 부여하지 않습니다.
