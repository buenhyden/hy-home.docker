---
title: "Alloy Usage Guide"
version: "2.4.15"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-30"
layer: "operations"
artifact_id: "GDE-0040"
parent_ids:
- "POL-0040"
implementation_services:
  infra/06-observability/docker-compose.yml:
  - alloy
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Alloy Usage Guide

## Purpose

### Audience

개발자, 운영자, SRE, AI Agent. Alloy 서비스 경계, Docker discovery, relabel, OTLP 입력 경계와 로그·trace·profile의 전달 대상을 파악할 때 읽는다.

### Outcome

Grafana Alloy는 HOME 관측 계층의 telemetry collector다. 서비스 `alloy`는 `obs`, `logs`, `tracing`, `profiling` profile로 선택하며 [Compose](../../../../infra/06-observability/docker-compose.yml)가 구현을 소유한다.

Alloy는 세 가지 신호를 전달한다.

- Docker 로그는 Loki로 보낸다.
- OTLP trace는 Tempo로 보낸다.
- pprof profile은 Pyroscope로 보낸다.

Alloy 자체 지표는 Prometheus job `alloy`가 직접 scrape한다. 두 설정 파일 모두 Alloy 안에 자체 remote-write를 두지 않는다. 같은 series가 `integrations/self`로 한 번 더 들어오기 때문이다.

대상 독자는 개발자, 운영자, SRE, AI Agent다. 이 가이드로 다음을 빠르게 파악한다.

- Alloy 서비스 경계, Docker discovery, relabel, OTLP 입력 경계.
- 로그, trace, profile이 어느 backend로 가는지.
- 어떤 설정 파일이 어떤 역할을 하는지.

복구, restart, endpoint 장애 대응, 설정 rollback은 [RUN-0040](../../03.runbooks/07.observability/0040-alloy.md)이 맡는다.

#### Boundaries

- Declared parent: [Alloy Operations Policy](../../02.policies/07.observability/0040-alloy.md) (`POL-0040`)
- Governing authority: [Observability optimization hardening policy](../../02.policies/07.observability/0044-observability-optimization-hardening.md)
- Subject peers: [Policy](../../02.policies/07.observability/0040-alloy.md) (`POL-0040`), [Runbook](../../03.runbooks/07.observability/0040-alloy.md) (`RUN-0040`)

- [Runtime image declarations](../../../../infra/06-observability/docker-compose.yml)

## Prerequisites

### Environment

이 가이드가 전제하는 환경과 개념은 아래와 같다.

#### 설정 파일의 역할

`ALLOY_CONFIG_FILE`이 두 파일 중 하나를 `/etc/alloy/config.alloy`로 mount한다. 값이 없으면 Compose 기본값 `config.alloy`를 쓰고, 공개 `.env.example`은 `config.home.alloy`를 선택한다. 두 파일은 합쳐 읽히지 않으므로 각각 따로 검사한다(`alloy fmt <file>`). 비공개 실행 환경의 선택값은 관찰하지 않았다(미검증).

| 파일 | 역할 |
| --- | --- |
| [`config.alloy`](../../../../infra/06-observability/alloy/config/config.alloy) | 기본 파이프라인이다. Docker 로그를 Loki로, OTLP trace를 Tempo로, pprof를 Pyroscope로 보낸다. 품질 metric 수신기는 없다. |
| [`config.home.alloy`](../../../../infra/06-observability/alloy/config/config.home.alloy) | 기본 파이프라인에 품질 OTLP metric 전용 경로를 더한 HOME 설정이다. 인증 수신기(HTTP 4319, host 비공개, secret `quality_otlp_token`)가 받은 metric을 속성 제한, delta-to-cumulative 변환, label 제한을 거쳐 Prometheus로 remote write한다. 같은 설정이 서버 B Hermes agent용 인증 OTLP HTTP 수신기(4320, host 비공개, Traefik `hermes-otlp` 경유, secret `hermes_otlp_token`)도 갖는다. trace는 기본 Tempo 경로로, log는 Loki로, metric은 label 제한과 `service_name=~"hermes-(agent\|gateway\|research)"` 확인을 거쳐 Prometheus로 간다. |

두 파일이 공유하는 동작은 다음과 같다.

- 로그: Compose project가 `hy-home-infra`인 컨테이너만 유지하고 `service_name`, `container_name`, `compose_project`, `env`, `scope`를 다시 표기해 Loki로 보낸다.
- trace: OTLP gRPC 4317과 HTTP 4318을 받아 Tempo로 전달한다. 이 두 port는 trace만 처리하며 metric은 버려진다.
- profile: `pyroscope.scrape "go_services"`가 11개 대상(`dev-pg-exporter` 포함; `kafka-exporter`는 `/debug/pprof/*`에 pprof 대신 HTML을 돌려주므로 제외)을 5분 간격으로 block/mutex 없이, 별도 `pyroscope.scrape "seaweedfs"`가 지원되지 않는 block/mutex를 제외한 profile을 수집해 Pyroscope로 보낸다. eBPF는 쓰지 않는다.

`config.home.alloy`의 OTLP trace 수신 주석에 따르면 hy-home.k8s의 Istio가 `192.168.0.13:4317`로 보낸다. k3d OTLP 진입은 [POL-0096](../../02.policies/10.platform-and-backup/0096-k8s-integration.md)이 관장한다.

### Authority

Docker socket 접근은 민감하며, Hermes 수신기는 `Authorization: Bearer` 인증을 쓴다. `ALLOY_CONFIG_FILE`로 선택하는 설정은 RUN-0040에서 승인한 것만 적용한다.

## Procedure

### Steps

#### 정상 사용

- 애플리케이션 instrumentation은 가능한 OTLP endpoint를 쓴다. gRPC는 `alloy:4317`, HTTP는 `alloy:4318`이다. 현재 선언된 내부 송신자는 Keycloak과 Grafana(gRPC `alloy:4317`), n8n main과 `n8n-worker`(OTLP/HTTP `alloy:4318`)다.
- Hermes agent는 서버 B(`192.168.0.22`, native Windows)에서 돈다. Traefik `hermes-otlp`(`https://hermes-otlp.hy.home.arpa`, 출발지 `HERMES_OTLP_SOURCE_IP`)를 거쳐 `config.home.alloy`의 인증 수신기 `hermes`(4320)로 trace·log·metric을 보낸다. Hermes 설정 `monitoring.export.otlp`의 endpoint를 이 주소로 두고 `Authorization: Bearer` 값을 B의 token 파일에서 읽게 한다. 그 값은 서버 A `secrets/observability/alloy/hermes_otlp_token.txt`와 같다. `monitoring.gateway_health_export`도 같은 endpoint를 쓴다. research-report plugin은 `service.name=hermes-research`로 research 지표를 `/v1/metrics`에 보낸다(`RESEARCH_OTLP_METRICS_URL`, token 파일 `secrets/hermes-otlp.token`). Metric은 누적(cumulative) temporality로 export해야 하며, 로그는 `{service_name=~"hermes-(agent|gateway)"}`, trace는 `service.name =~ "hermes-(agent|gateway)"`로 Grafana `Applications/hermes-agent`에서 본다. 서버 A의 Hermes용 loopback `127.0.0.1:4320` 게시는 전환 뒤 없앴다. token 값은 어디에도 쓰지 않는다.
- 서버 B의 blog-data 수신기는 실행이 끝날 때마다 OTLP/HTTP metric 요청을 한 번 보낸다(blog-data SPEC-0169 WU-0002). Traefik `blog-receiver-otlp`(`https://blog-receiver-otlp.${DEFAULT_URL}`, `POST /v1/metrics`만, 출발지는 같은 서버 B이므로 `HERMES_OTLP_SOURCE_IP`)를 거쳐 `config.home.alloy`의 인증 수신기 `blog_receiver`(4323, host 비공개, secret `blog_receiver_signal_token`, Hermes와 별도 token)로 간다. `service.name=blog-data-receiver`이고 gauge `blog_receiver_last_success_timestamp_seconds`(실행이 완료됐을 때만)와 `blog_receiver_last_outcome`(1 완료, 0 충돌·실패와 함께 완료, -1 실행 실패) 두 개와 아래의 백업 gauge 세 개만 통과하며 나머지는 버린다. Export·경로·보고서 내용은 보내지 않는다. 경보 `BlogReceiverRunStale`(1시간 넘게 완료 신호가 없고 5분 더 이어짐: 마지막 완료 후 약 65분과 평가·전달 지연, 소유자 결정 Q001/Q002, 이전 26시간·30분), `BlogReceiverRunFailed`(마지막 결과 -1, 26시간 조회창·5분), `BlogReceiverRunIncomplete`(마지막 결과 0이 1시간 이어짐), `BlogDriveExportNotTaken`(지난 1시간 안에 1이 있었는데 Drive 보고서가 1시간 넘게 기다리고 30분 더 이어짐)이 이 값을 본다. `BlogReceiverRunStale`은 Gateway가 Drive 대기열 지표를 내면 1시간 넘게 기다리는 보고서가 있을 때만 울리고, 지표가 없으면 이전처럼 울린다. 처음부터 시계열이 없으면 시작 유예 없이 5분 뒤 울리므로, 계획된 첫 활성화는 Alertmanager silence로 처리한다. 서버 B(Windows .22) 설정은 blog-data 쪽이 소유하며, 2026-12-10 00:42 KST부터 15분마다 신호가 들어온다. 적용 순서는 [RUN-0040](../../03.runbooks/07.observability/0040-alloy.md)에 있다.
- 같은 신호로 매일 vault 백업 끝에 gauge 세 개가 더 온다. `blog_receiver_backup_stalled_notes`는 그 백업이 남긴 노트 수(누적 아님, 노트 경로 없음)이고, `blog_receiver_backup_last_run_timestamp_seconds`는 실패한 백업도 포함한 마지막 실행 시각이다. `blog_receiver_backup_last_outcome`은 결과이며 0 정상, 1 멈춘 노트 있음, 2 도구 없음, 3 올리기 실패, 4 오류다. 이 숫자는 수신기와의 계약이라 바꾸지 않는다. 이름이 비슷한 `blog_receiver_last_outcome`은 수신 실행의 결과이며 1이 성공이고, `blog_receiver_backup_last_outcome`은 백업의 결과이며 0이 성공이다. 둘을 섞어 읽지 않는다. 하루에 한 번만 오므로 `last_over_time(...[14d])`로 읽는다.
- LLM Wiki의 `wiki-api`와 `wiki-worker`는 `wiki_otlp_net`에서 인증 수신기 `wiki`(`http://alloy:4324`, host 비공개, secret `wiki_otlp_token`)로 trace·log·metric을 보낸다. `service.name=hy-home-llm-wiki`만 통과하고, metric은 [운영 계약](../../../../infra/09-platform-ops/project-registration/wiki-consumer/operations-contract.json)의 이름과 label만 남긴다. `instance` label이 `api`와 `worker`를 나누며 다른 값은 버린다. 계약의 `forbidden_fields`는 span, span event, log의 attribute key에서 대소문자와 앞의 점 구분 이름에 상관없이 지우고, 상태 문구와 `exception.*`도 지운다. span 이름, link, 중첩된 값, metric exemplar, log 본문은 거르지 않는다. span 이름은 Tempo가 지표 label로 만들므로 Wiki는 정해진 이름만 써야 한다. 적용 순서는 [RUN-0112](../../03.runbooks/09.ai-and-search/0112-llm-wiki.md)를 따른다.
- hy-home.k8s의 in-cluster Alloy는 LAN `${HOST_LAN_BIND_IP}:4322`의 인증 수신기 `k8s`(secret `k8s_otlp_token`)로 trace와 log를 보낸다. metric은 기존 Prometheus remote_write(Traefik, Basic Auth)에 남는다(hy-home.k8s 2026-12-03). 모든 신호에 `cluster="hy-k8s"`가 붙고, log는 k8s resource attribute를 `namespace`·`pod`·`container`·`node`·`app`·`env` label로 바꾸며 event stream에는 `job="kubernetes-events"`가 붙는다. k8s 쪽 설정은 hy-home.k8s의 ADR이 소유한다.
- Pipeline debugging은 Alloy UI `https://alloy.${DEFAULT_URL}`에서 한다. **Graph View**에서 component 연결과 error state를, **Component Details**에서 target, receiver, exporter 상태를 본다.
- 설정이나 collector health만으로 전달 성공을 판정하지 않는다. backend에서 실제 수신을 확인한다.

#### 구현 경계

- **흐름·의존성**: 읽기 전용 Docker socket과 container log를 Loki로, OTLP 입력을 Tempo로 보낸다. `depends_on`의 Prometheus, Loki, Tempo는 `required: false`이므로 일부 구성만 선택해도 시작된다. Docker와 선언된 network는 여전히 전제 조건이다.
- **네트워크**: `alloy_ingress_net`, `obs_net`, `quality_otlp_net`, `wiki_otlp_net`, `seaweedfs_s3_metrics_net`, `grafana_pprof_net`에 붙는다. OTLP 4317/4318과 k8s 수신기 4322는 `${HOST_LAN_BIND_IP:-192.168.0.13}`에 publish하고, Hermes 수신기 4320은 게시하지 않고 Traefik `hermes-otlp`만 닿는다. Alloy UI는 Traefik 경로(`gateway-standard-chain@file,sso-errors@file,sso-auth@file`)로 노출한다.
- **node-exporter 접근**: 퇴역한 Spec 이후 node-exporter는 host network namespace에서 `obs_net` gateway에 bind한다. Alloy는 `extra_hosts`로 `node-exporter:10.250.5.1`을 선언해 pprof 대상 이름을 그대로 유지한다.
- **상태·보안**: 컨테이너 루트FS(`read_only: true` + `/tmp`·`/run` `tmpfs`), config, host log mount는 모두 읽기 전용이다. Docker socket 접근은 민감하다. `alloy-data:/var/lib/alloy`와 `--storage.path=/var/lib/alloy/data`, UID/GID `473:473`을 유지한다. 전송 중 telemetry는 복구 자산이 아니다. 파일 inode가 바뀌었거나 port, mount, Compose 설정이 바뀌면 restart만으로 적용을 보장하지 않으며 승인된 recreate와 state 보존 검토가 필요하다.

- **자원·정상 사용**: Compose의 CPU/memory limit은 여유 용량을 뜻하지 않는다. 저장소 root에서 `docker compose --profile obs config --quiet`로 렌더링하고 Alloy config를 검증한 뒤, downstream 쓰기와 retry/WAL 신호를 확인한다.
- **수명 주기**: config와 component별로 검증된 state를 보존한다. 전송을 drain하거나 문서화된 전송 중 손실을 허용하고, 고정된 version을 하나씩 update한다. component 호환성을 검증한 뒤 log/trace/metric을 확인한다.
- **공식 문서·license**: 공식 [Alloy 동작 방식](https://grafana.com/docs/alloy/latest/introduction/how-alloy-works/)과 [remote_write/WAL](https://grafana.com/docs/alloy/latest/reference/components/prometheus/prometheus.remote_write/) 문서를 따른다. Grafana Alloy에는 Apache-2.0 license가 적용된다.

### Expected Results

확인 항목과 기대 결과는 아래와 같다.

#### Common Checks

- `docker compose --profile obs ps alloy`
- `docker logs --tail=100 alloy`
- Compose 경계: `rg -n 'service: template-infra-med|image: grafana/alloy:|container_name: alloy|ALLOY_OTLP_GRPC|ALLOY_OTLP_HTTP|/-/healthy|gateway-standard-chain@file,sso-errors@file,sso-auth@file' infra/06-observability/docker-compose.yml`
- Pipeline 경계: `rg -n 'discovery.docker|hy-home-infra|loki.source.docker|loki.write|pyroscope.scrape|otelcol.receiver.otlp|otelcol.processor.batch|otelcol.exporter.otlp|pyroscope.write' infra/06-observability/alloy/config/config.alloy infra/06-observability/alloy/config/config.home.alloy`
- 품질 metric 수신기: `rg -n 'quality_otlp_token|otelcol.auth.bearer|0.0.0.0:4319|labelkeep' infra/06-observability/alloy/config/config.home.alloy`
- Hermes 수신기: `rg -n 'hermes_otlp_token|otelcol.receiver.otlp "hermes"|0.0.0.0:4320' infra/06-observability/alloy/config/config.home.alloy infra/06-observability/docker-compose.yml`
- blog-data 수신기 신호: `rg -n 'blog_receiver_signal_token|otelcol.receiver.otlp "blog_receiver"|0.0.0.0:4323' infra/06-observability/alloy/config/config.home.alloy infra/06-observability/docker-compose.yml`
- LLM Wiki 수신기: `rg -n 'wiki_otlp_token|otelcol.receiver.otlp "wiki"|0.0.0.0:4324' infra/06-observability/alloy/config/config.home.alloy infra/06-observability/docker-compose.yml`

## Troubleshooting

### Symptoms

주의할 점은 다음과 같다.

- `service_name` 또는 `scope` relabel regex가 틀리면 log, profile 조회가 갈라진다.
- Docker discovery는 Compose project `hy-home-infra`만 유지한다. 이 밖의 컨테이너는 network 이름과 관계없이 의도적으로 제외한다.
- backend가 unhealthy이면 pipeline이 정상이어도 telemetry가 보이지 않을 수 있다.
- `pyroscope.write` endpoint가 있다고 profile이 자동 수집되지는 않는다. 선언된 pprof 대상(11개 + SeaweedFS 1개)만 수집한다.
- `ALLOY_CONFIG_FILE` 공개 기본값으로 비공개 runtime 선택을 단정하지 않는다. 지원하는 두 파일을 검토하고 RUN-0040에서 승인한 선택 설정만 적용한다.

#### Runbook Handoff

반복 실행 절차, 장애 대응, rollback, escalation은 [RUN-0040](../../03.runbooks/07.observability/0040-alloy.md)를 따른다.

- [Operations index](../../README.md)
- [Operations policy](../../02.policies/07.observability/0040-alloy.md)
- [Recovery runbook](../../03.runbooks/07.observability/0040-alloy.md)

### Next Action

복구, restart, endpoint 장애 대응, 설정 rollback은 [RUN-0040](../../03.runbooks/07.observability/0040-alloy.md)을 따른다.
