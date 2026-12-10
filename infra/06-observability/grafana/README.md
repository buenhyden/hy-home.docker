---
title: "Grafana 시각화와 대시보드"
version: "2.8.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-10"
created: "2026-01-12"
---

# Grafana 시각화와 대시보드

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

`infra/06-observability/grafana`에는 `06-observability` 티어의 Grafana 구현이 들어 있습니다. Grafana는 compose 서비스 `grafana`, 컨테이너 `grafana`, 이미지 [declared runtime image](../../tech-stack.versions.json)로 실행되며 런타임 상태를 `grafana-data`에 저장하고 프로비저닝 및 대시보드 트리를 읽기 전용으로 마운트하며 접근 제어에는 Keycloak Generic OAuth 역할 매핑을 사용합니다.

###### Audience
<!-- core-payload-level:4 -->

- 메트릭, 로그, 트레이스, 알림, 프로파일을 탐색하는 Developers
- 데이터소스와 대시보드 프로비저닝을 유지 관리하는 SREs
- SSO, 대시보드, 데이터소스 장애를 처리하는 Operators

###### Scope
<!-- core-payload-level:4 -->

###### In Scope
<!-- core-payload-level:5 -->

- Grafana compose 서비스와 보호된 라우트 `https://grafana.${DEFAULT_URL}`
- `provisioning/datasources/datasource.yml`의 데이터소스 프로비저닝
- `provisioning/dashboards/dashboards.yml`의 대시보드 프로비저닝
- `dashboards/`의 대시보드 JSON 파일
- Keycloak Generic OAuth 역할 매핑과 Docker Secret 파일 참조

###### Out of Scope
<!-- core-payload-level:5 -->

- JSON으로 내보내지 않은 UI 전용 대시보드 변경
- Grafana compose 경계 밖의 Keycloak realm/client 변경
- Prometheus, Loki, Tempo, Pyroscope가 관리하는 백엔드 텔레메트리 저장소
- 운영 근거 없이 이루어지는 런타임 역할 매핑, 시크릿, 라우트, 이미지, 프로비저닝 정책 변경

###### Structure
<!-- core-payload-level:4 -->

```text
grafana/
├── dashboards/       # Provisioned dashboard JSON tree
├── provisioning/
│   ├── alerting/     # empty.yaml only: alert routing is Alertmanager's
│   ├── dashboards/   # Dashboard provider YAML
│   ├── datasources/  # Datasource provisioning YAML
│   └── plugins/      # Empty on purpose: no provisioned plugin apps
└── README.md         # This file
```

###### Service Boundary
<!-- core-payload-level:4 -->

| Field | Evidence |
| --- | --- |
| Purpose | `06-observability` 티어의 메트릭, 로그, 트레이스, 알림, 프로파일 시각화 허브 |
| Compose service | `infra/06-observability/docker-compose.yml`의 `grafana` |
| Compose linkage | `infra/06-observability/docker-compose.yml`에 선언됨 |
| Container | `grafana` |
| Image | [declared runtime image](../../tech-stack.versions.json) |
| Config files | `provisioning/datasources/datasource.yml`, `provisioning/dashboards/dashboards.yml`, 대시보드 JSON 파일 |
| Config values | 데이터소스 UID `Prometheus`, `Loki`, `Tempo`, `alertmanager`; Pyroscope 데이터소스 타입 `grafana-pyroscope-datasource`; 대시보드 프로바이더 `editable: false`; `/admins`, `/editors` 역할 매핑 |
| Volumes | `./grafana/provisioning:/etc/grafana/provisioning:ro`, `./grafana/dashboards:/etc/grafana/dashboards:ro`, `grafana-data:/var/lib/grafana:rw` |
| Secret refs | `grafana_admin_password`, `grafana_client_secret` |
| Networks | `edge_net`, `obs_net` |
| Ports | `traefik.http.services.grafana-svc.loadbalancer.server.port: ${GRAFANA_PORT:-3000}` |
| Labels | `traefik.http.routers.grafana.*`, `traefik.http.routers.grafana-static.*`, `traefik.http.services.grafana-svc.*` |
| Healthcheck | `http://localhost:${GRAFANA_PORT:-3000}/api/health` |
| Operations | Guide (`docs/05.operations/01.guides/07.observability/0041-grafana.md`), Policy (`docs/05.operations/02.policies/07.observability/0041-grafana.md`), Runbook (`docs/05.operations/03.runbooks/07.observability/0041-grafana.md`) |
| Validation | [validate-docker-compose.sh](../../../scripts/validation/validate-docker-compose.sh), [run-ci-gate.py](../../../scripts/validation/run-ci-gate.py) (`python3 scripts/validation/run-ci-gate.py --profile changed`) |
| Troubleshooting | 연결된 런북, compose 설정 렌더링, 서비스 로그, 헬스체크, 마스킹된 OAuth/데이터소스 근거로 시작합니다 |

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `https://grafana.${DEFAULT_URL}`(`${GRAFANA_PORT:-3000}`) | `grafana` | 이 README는 소비자를 기록하지 않는다. | Keycloak Generic OAuth로 `/admins`·`/editors`·`/viewers`를 `Admin`·`Editor`·`Viewer`에 strict 매핑한다. | SSO 실패 시 마스킹된 OAuth/역할 매핑 로그와 그룹 소속을 확인한다. |
| 헬스 `http://localhost:${GRAFANA_PORT:-3000}/api/health` | `grafana` | Compose healthcheck | 이 README는 계약을 따로 기록하지 않는다. | Grafana 런북 RUN-0041의 준비 상태·재시작·롤백 절차를 따른다. |
| 데이터소스 `Prometheus`·`Loki`·`Tempo`·`alertmanager`·`Pyroscope` | `prometheus`, `loki`, `tempo`, `alertmanager`, `pyroscope` | `grafana` | `provisioning/datasources/datasource.yml`의 UID와 URL(`http://prometheus:9090` 등)로 조회한다. | 데이터소스 오류 시 프로비저닝 YAML의 UID와 백엔드 엔드포인트를 확인한다. |
| 대시보드 마운트 `/etc/grafana/dashboards/*` | 이 패키지의 `dashboards/` JSON 트리 | `grafana` 대시보드 프로바이더 | 읽기 전용 마운트이며 프로바이더 `editable: false`로 코드 소유 상태를 유지한다. | 대시보드 로딩 오류 시 프로바이더 경로와 JSON 파일을 검증한다. |

###### Configuration
<!-- core-payload-level:4 -->

###### Datasources
<!-- core-payload-level:5 -->

- **Prometheus**: `uid: Prometheus`, URL `http://prometheus:9090`
- **Loki**: `uid: Loki`, URL `http://loki:3100`
- **Tempo**: `uid: Tempo`, URL `http://tempo:3200`, `tracesToLogsV2`가 `Loki`와 연결됨
- **Alertmanager**: `uid: alertmanager`, URL `http://alertmanager:9093`
- **Pyroscope**: `uid: Pyroscope`, 데이터소스 타입 `grafana-pyroscope-datasource`, URL `http://pyroscope:4040`, `minStep: 60s`(Alloy scrape 간격). 데이터소스는 한 개뿐이며 파일 맨 위 `deleteDatasources`는 UID 없이 만든 옛 항목을 한 번 지우는 마이그레이션이다. Drilldown > Profiles 앱은 Grafana 기본 preinstall로 설치되므로 provisioning이 없다

###### Dashboards and Access
<!-- core-payload-level:5 -->

- 대시보드 프로바이더는 `/etc/grafana/dashboards/*`에서 JSON 파일을 마운트합니다.
- 프로바이더 `editable: false`는 대시보드를 코드 소유 상태로 유지합니다.
- 대시보드 보유 현황과 서비스별 매핑은 아래 Service Coverage와 Dashboard Sources 표가 기준이며, `tests/validation/test_compose_baseline_gates.py`의 대시보드 계약 테스트가 표와 파일을 대조합니다.
- Keycloak 그룹 `/admins`, `/editors`, `/viewers`는 각각 Grafana `Admin`, `Editor`, `Viewer`로 매핑됩니다. OAuth role mapping은 strict이므로 역할이 없는 사용자의 `Viewer` fallback을 보장하지 않습니다. 일반 조직 기본 역할과 OAuth 수용 조건을 구분합니다.
- `grafana_admin_password`와 `grafana_client_secret`은 Docker Secret 파일 참조를 통해 주입됩니다.
- 공개 예외는 `/favicon.ico`와 `/robots.txt`의 `GET`/`HEAD`에만 priority 200으로 적용됩니다. 같은 경로의 다른 메서드는 priority 201의 `noop@internal` 라우터가 종료하며, 두 라우터 모두 기존 `gateway-standard-chain@file`의 `100 req/s`, burst `200` 제한을 사용합니다. 이 예외의 재검토일은 2026-12-02입니다.

###### Service Coverage
<!-- core-payload-level:5 -->

정상 root에 포함되는 모든 infra Compose 서비스가 한 번씩 나옵니다. LAB 서비스는 독립 Compose와 LAB 문서에서 확인합니다. 컨테이너 대시보드와 Logs Drilldown은 전체를 다루고, 메트릭 소스가 있는 서비스는 자기 대시보드를 따로 가집니다. Metrics source가 `none`이면 이 스택이 수집하는 메트릭이 없다는 뜻입니다(SPEC-0193).

| Layer | Service | Metrics source | Dashboards | Note |
| --- | --- | --- | --- | --- |
| 01-gateway | `traefik` | `traefik` | `Gateway/traefik`, `Infrastructure/containers` |  |
| 02-auth | `keycloak` | `keycloak` | `Security/keycloak-troubleshooting`, `Security/keycloak-capacity-planning`, `Infrastructure/containers` |  |
| 02-auth | `oauth2-proxy` | `oauth2-proxy` | `Gateway/oauth2-proxy`, `Infrastructure/containers` |  |
| 03-security | `openbao` | `openbao` | `Security/openbao`, `Infrastructure/containers` |  |
| 03-security | `openbao-agent` | `openbao-agent` | `Security/openbao`, `Infrastructure/containers` | auth success/failure panels in the Agent row of `Security/openbao` |
| 04-data | `mng-pg` | `manage-postgres` | `Infrastructure/postgresql`, `Infrastructure/containers` |  |
| 04-data | `mng-pg-exporter` | `manage-postgres` | `Infrastructure/postgresql`, `Infrastructure/containers` |  |
| 04-data | `mng-pg-init` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 04-data | `mng-pg-monitor-provision` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 04-data | `mng-pg-windows-reader-provision` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 04-data | `mng-valkey` | `mng-valkey-exporter` | `Infrastructure/redis`, `Infrastructure/containers` |  |
| 04-data | `mng-valkey-exporter` | `mng-valkey-exporter` | `Infrastructure/redis`, `Infrastructure/containers` |  |
| 04-data | `neo4j` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | Community edition has no metrics endpoint |
| 04-data | `qdrant` | `qdrant` | `Infrastructure/qdrant-overview`, `Infrastructure/containers` |  |
| 04-data | `seaweedfs-buckets` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 04-data | `seaweedfs-filer` | `seaweedfs-filer` | `Infrastructure/seaweedfs`, `Infrastructure/containers` | scraped over `seaweedfs_metrics_net` |
| 04-data | `seaweedfs-master` | `seaweedfs-master` | `Infrastructure/seaweedfs`, `Infrastructure/containers` | scraped over `seaweedfs_metrics_net` |
| 04-data | `seaweedfs-s3` | `seaweedfs-s3` | `Infrastructure/seaweedfs`, `Infrastructure/containers` |  |
| 04-data | `seaweedfs-volume` | `seaweedfs-volume` | `Infrastructure/seaweedfs`, `Infrastructure/containers` | scraped over `seaweedfs_metrics_net` |
| 13-experience | `storybook` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | 소스 선언만; 지표 scrape 미정의 |
| 13-experience | `storybook-mcp` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | 소스 선언만; 지표 scrape 미정의 |
| 04-data | `dev-pg` | `dev-pg-exporter` | `Infrastructure/postgresql`, `Infrastructure/containers` | statistics-and-settings-only `dev_pg_monitor` role |
| 04-data | `dev-pg-exporter` | `dev-pg-exporter` | `Infrastructure/postgresql`, `Infrastructure/containers` |  |
| 04-data | `dev-pg-monitor-provision` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 04-data | `dev-pg-windows-reader-provision` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 04-data | `dev-perf-provision` | none | `Infrastructure/containers`, `Infrastructure/perf-results`, `Infrastructure/service-logs` | 소스 선언만; reader datasource 활성화·실제 결과 조회 미실행 |
| 04-data | `dev-platform-provision` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | source only; metrics scrape not declared |
| 04-data | `dev-valkey` | `dev-valkey-exporter` | `Infrastructure/redis`, `Infrastructure/containers` | read-only `devmonitor` ACL user |
| 04-data | `dev-valkey-exporter` | `dev-valkey-exporter` | `Infrastructure/redis`, `Infrastructure/containers` |  |
| 05-messaging | `kafbat-ui` | `kafbat-ui` | `Infrastructure/kafbat-ui-jvm`, `Infrastructure/containers`, `Infrastructure/service-logs` | management port 8081 bound to `kafbat_ui_metrics_net` (SPEC-0267); the public route no longer serves actuator |
| 05-messaging | `kafka-1` | `kafka-broker` | `Infrastructure/kafka-cluster`, `Infrastructure/kafka-topics`, `Infrastructure/containers` |  |
| 05-messaging | `kafka-exporter` | `kafka-exporter` | `Infrastructure/kafka-consumer-lag`, `Infrastructure/containers` |  |
| 05-messaging | `kafka-init` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 06-observability | `alertmanager` | `alertmanager` | `Observability/alertmanager-overview`, `Infrastructure/containers` |  |
| 06-observability | `alloy` | `alloy` | `Observability/alloy-controller`, `Observability/alloy-resources`, `Observability/alloy-opentelemetry`, `Observability/alloy-loki`, `Infrastructure/containers`, `Applications/hermes-agent`, `Applications/openclaw-gateway` | `Applications/hermes-agent`는 서버 B의 Hermes agent가 hermes-otel plugin으로 Traefik `hermes-otlp`를 거쳐 Alloy 인증 OTLP 수신기(4320)에 보낸 metric·log·trace를 보여 줍니다. `Applications/openclaw-gateway`는 서버 B OpenClaw gateway가 Traefik `openclaw-otlp`를 거쳐 Alloy 수신기(4321)에 보낸 metric·log·trace를 보여 줍니다. |
| 06-observability | `cadvisor` | `cadvisor` | `Infrastructure/containers` |  |
| 06-observability | `dcgm-exporter` | `dcgm-exporter` | `Infrastructure/dcgm-exporter`, `Infrastructure/containers` |  |
| 06-observability | `gatus` | `gatus` | `Observability/gatus`, `Infrastructure/containers` |  |
| 06-observability | `grafana` | `grafana` | `Observability/grafana`, `Infrastructure/containers` |  |
| 06-observability | `grafana-db-provision` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 06-observability | `loki` | `loki` | `Observability/loki-operational`, `Observability/loki-reads`, `Observability/loki-writes`, `Observability/loki-chunks`, `Infrastructure/containers`, `Kubernetes/k8s-logs`, `Infrastructure/service-logs` | `Kubernetes/k8s-logs` reads k8s logs and events from the Alloy `k8s` receiver (`cluster="hy-k8s"`) |
| 06-observability | `node-exporter` | `node-exporter` | `Infrastructure/node-exporter`, `Infrastructure/containers` | host network namespace, listener on the `obs_net` gateway |
| 06-observability | `prometheus` | `prometheus` | `Observability/prometheus-overview`, `Infrastructure/containers`, `Kubernetes/k8s-global`, `Kubernetes/k8s-namespaces`, `Kubernetes/k8s-pods`, `Kubernetes/argocd`, `Kubernetes/istio-mesh`, `Kubernetes/istio-workload`, `Kubernetes/istio-control-plane` | `Kubernetes/*` read k8s metrics that hy-home.k8s sends by remote_write (`cluster="k3d-hyhome"`) |
| 06-observability | `pushgateway` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | stopped 2026-11-09: no producer pushes to it; add the scrape job with the first producer (GDE-0046) |
| 06-observability | `pyroscope` | `pyroscope` | `Observability/pyroscope`, `Infrastructure/containers` |  |
| 06-observability | `tempo` | `tempo` | `Observability/tempo-operational`, `Observability/tempo-reads`, `Observability/tempo-writes`, `Infrastructure/containers` |  |
| 07-workflow | `airflow-apiserver` | `airflow-monitor` | `Applications/airflow`, `Infrastructure/containers` |  |
| 07-workflow | `airflow-dag-processor` | `airflow-monitor` | `Applications/airflow`, `Infrastructure/containers` |  |
| 07-workflow | `airflow-init` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 07-workflow | `airflow-scheduler` | `airflow-monitor` | `Applications/airflow`, `Applications/airflow-db`, `Infrastructure/containers` |  |
| 07-workflow | `airflow-statsd-exporter` | `airflow-monitor` | `Applications/airflow`, `Infrastructure/containers` |  |
| 07-workflow | `airflow-triggerer` | `airflow-monitor` | `Applications/airflow`, `Infrastructure/containers` |  |
| 07-workflow | `airflow-worker` | `airflow-monitor` | `Applications/airflow`, `Infrastructure/containers` |  |
| 07-workflow | `blog-ingestion` | `blog-ingestion` | `Infrastructure/containers`, `Infrastructure/service-logs` | own `blog-ingestion` profile; Gateway metrics listener bound to `blog_ingestion_metrics_net` (`10.250.58.2:9464`, SPEC-0276 TSK-0053) gives per-producer unsigned and unacknowledged ages for the two-step alerts; no dashboard yet |
| 07-workflow | `flower` | `flower` | `Applications/flower`, `Infrastructure/containers` | opt-in `airflow-flower`; job `expected_state` is `off` until started |
| 07-workflow | `n8n` | `n8n-monitor` | `Applications/n8n-system-health`, `Applications/n8n-workflow-analytics`, `Applications/hermes-research`, `Infrastructure/containers` | `Applications/hermes-research`는 Hermes 플러그인이 node-exporter textfile로 쓰는 지표(SPEC-0265) |
| 07-workflow | `n8n-task-runner-worker` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; its isolated runner network keeps Gatus out |
| 07-workflow | `n8n-worker` | `n8n-worker` | `Applications/n8n-worker`, `Infrastructure/containers`, `Infrastructure/service-logs` | worker server bound to `n8n_worker_metrics_net` (SPEC-0267); queue counts stay on the `n8n-monitor` job |
| 07-workflow | `n8n-sandbox-api` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; the service's own metrics are off |
| 07-workflow | `n8n-sandbox-certs` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | one-shot job; logs only |
| 07-workflow | `n8n-sandbox-runner-1` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; inner sandbox containers are not scraped |
| 08-ai | `crawl4ai` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 08-ai | `crawl4ai-egress` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; egress decisions in its log |
| 08-ai | `crawl4ai-gate` | log-derived `hy_search_gate_requests_total` on job `alloy` | `Infrastructure/containers`, `Infrastructure/service-logs`, `Applications/search-gates` | one line per request with diagnostic ID, consumer and classes; Alloy counts it by bounded labels (SPEC-0276 TSK-0044) |
| 08-ai | `firecrawl-api` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; worker metrics on 3006-3008 are not scraped: the pinned code binds every port on all addresses, so a shared network would expose the unauthenticated API (a GET-/metrics-only proxy is D-OBS stage 2, SPEC-0276 TSK-0044); logs carry no query, URL path or credential |
| 08-ai | `firecrawl-playwright` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; logs carry the target origin, never a path, header or cookie |
| 08-ai | `firecrawl-nuq-postgres` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; no exporter |
| 08-ai | `firecrawl-redis` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; RedisInsight inspects it read-only |
| 08-ai | `firecrawl-rabbitmq` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; management plugin off |
| 08-ai | `firecrawl-egress` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only; one line per refused or allowed destination |
| 08-ai | `firecrawl-metrics-proxy` | `firecrawl-nuq-worker`, `firecrawl-nuq-prefetch`, `firecrawl-reconciler` | `Infrastructure/containers`, `Infrastructure/service-logs` | forwards only GET /metrics on 3006-3008 to firecrawl-api over firecrawl_metrics_net; pool and reconciler rules in `firecrawl_worker_alerts` (SPEC-0276 TSK-0044) |
| 08-ai | `firecrawl-gate` | log-derived `hy_search_gate_requests_total` on job `alloy` | `Infrastructure/containers`, `Infrastructure/service-logs`, `Applications/search-gates` | one line per request with diagnostic ID, consumer, operation and class; Alloy counts it by bounded labels (SPEC-0276 TSK-0044) |
| 08-ai | `ollama-exporter` | `ollama-exporter` | `Applications/ollama`, `Infrastructure/containers` | 서버 B의 Ollama(`192.168.0.22:11434`)를 읽는다(ADR-0064) |
| 09-platform-ops | `backup-sqlite-export` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 11-quality | `conftest` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 11-quality | `k6` | k6 remote write | `Infrastructure/k6`, `Infrastructure/containers` |  |
| 09-platform-ops | `opentofu` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 11-quality | `pact-broker` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 11-quality | `pact-broker-db-provision` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 09-platform-ops | `registry` | `registry` | `Infrastructure/docker-registry`, `Infrastructure/containers` |  |
| 09-platform-ops | `renovate` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 09-platform-ops | `restic` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 09-platform-ops | `restic-offsite` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 11-quality | `wiremock` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 11-quality | `mailpit` | `mailpit` | `Applications/mailpit`, `Infrastructure/containers`, `Infrastructure/service-logs` | metrics listener 9090 bound to `mailpit_metrics_net` (SPEC-0267) |
| 06-observability | `dozzle` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 08-ai | `mlflow` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 08-ai | `mlflow-db-provision` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 04-data | `redisinsight` | none | `Infrastructure/containers`, `Infrastructure/service-logs` | container metrics and logs only |
| 08-ai | `searxng` | Prometheus job `searxng` (`/metrics`, basic auth) | `Infrastructure/containers`, `Applications/searxng` | engine statistics from SearXNG OpenMetrics, container metrics and logs |
| 08-ai | `searxng-gate` | log-derived `hy_search_gate_requests_total` and `hy_search_gate_waited_milliseconds` on job `alloy` | `Infrastructure/containers`, `Infrastructure/service-logs`, `Applications/search-gates` | one line per search with diagnostic ID, consumer, status, limit and wait, never the query; Alloy counts it by bounded labels (SPEC-0276 TSK-0044) |

독립 LAB의 `lab-locust-master`와 `lab-locust-worker`는 이 root 관측 범위에 포함하지 않으며, 위 표는 `hy-home-infra`만 유지한다.

###### perf_db 읽기 계약
<!-- core-payload-level:5 -->

`provisioning/contracts/perf-db.datasource.yml.example`은
자동 데이터소스 로드 디렉터리 밖의 소비 계약이며 현재 활성화하지 않습니다.
프로젝트가 승인된 뒤 `perf_db`의 해당 프로젝트 reader group만 상속하는 전용
LOGIN, `default_transaction_read_only=on`, `statement_timeout=30s`, 제한된
연결 수와 secret 읽기 전용 mount·허용 네트워크를 함께 승인합니다. owner,
writer, verdict 권한을 이 LOGIN에 주지 않습니다. DB 권한과 RLS가 조회 경계이며
대시보드 project 필터나 Grafana 편집 권한은 보안 경계를 대체하지 않습니다.
현재 SQL view와 reader grant를 재사용하며 새 공용 reader 계정을 생성하지 않습니다.

`Infrastructure/perf-results`는 `perf-db-` UID를 갖는 승인된 PostgreSQL
데이터소스를 사용자가 선택하도록 하며 기본 datasource와 project 값은 비어 있습니다.
project/run/attempt는 SQL literal escaping을 사용하고 결과는 500행으로 제한합니다.
근거 미완료와 실제 판정을 분리하고, NULL object reference를 업로드 성공으로 표시하지
않습니다. 기준 run/attempt를 명시적으로 선택하여 같은 이름·유형·단위의 summary
값을 나란히 조회합니다. 동일 시나리오·예산·인터페이스인지 확인한 뒤 비교하며
백분위 평균이나 자동 판정 변경은 수행하지 않습니다. 원본 참조는 텍스트만 표시하여
미검증 URL을 클릭하거나 객체 저장소 접근 권한을 부여하지 않습니다.

이 소스 계약과 합성 정적 검사는 실제 datasource 생성, A/B LOGIN 조회, 대시보드
브라우저·Alloy→Prometheus 전달 검사를 대신하지 않습니다. 해당 실행은 `NOT_RUN`입니다.
공식 [Grafana PostgreSQL 권한·provisioning 안내](https://grafana.com/docs/grafana/latest/datasources/postgres/configure/)와
[PostgreSQL security-invoker view 안내](https://www.postgresql.org/docs/current/sql-createview.html)를
2026-10-03 확인했습니다.

###### Dashboard Sources
<!-- core-payload-level:5 -->

프로비저닝된 대시보드마다 출처와 revision을 기록합니다. 방출되는 메트릭과 맞는 벤더·mixin·grafana.com 대시보드가 있으면 그것을 쓰고, 없을 때만 로컬 대시보드를 둡니다.

| Dashboard | UID | Source |
| --- | --- | --- |
| `Kubernetes/k8s-global` | `hyhome-k8s-global` | dotdc/grafana-dashboards-kubernetes (release tag in the dashboard description) `k8s-views-global.json` (Apache-2.0); node-exporter panels stay empty because k8s runs no node-exporter |
| `Kubernetes/k8s-namespaces` | `hyhome-k8s-namespaces` | dotdc/grafana-dashboards-kubernetes (release tag in the dashboard description) `k8s-views-namespaces.json` (Apache-2.0) |
| `Kubernetes/k8s-pods` | `hyhome-k8s-pods` | dotdc/grafana-dashboards-kubernetes (release tag in the dashboard description) `k8s-views-pods.json` (Apache-2.0) |
| `Kubernetes/argocd` | `hyhome-argocd` | argoproj/argo-cd (release tag matching the running Argo CD, in the dashboard description) `examples/dashboard.json` (Apache-2.0); `job="argocd-*-metrics"` filters mapped to the `app` label of the `kubernetes-pods` job |
| `Kubernetes/istio-mesh` | `hyhome-istio-mesh` | istio/istio (release tag matching the running Istio, in the dashboard description) `istio-mesh-dashboard.gen.json` (Apache-2.0) |
| `Kubernetes/istio-workload` | `hyhome-istio-workload` | istio/istio (release tag matching the running Istio, in the dashboard description) `istio-workload-dashboard.json` (Apache-2.0); request panels need the Istio standard metrics, which reach HOME over remote_write since hy-home.k8s restored the `prometheus` metrics provider (2026-12-03) |
| `Kubernetes/istio-control-plane` | `hyhome-istio-control-plane` | istio/istio (release tag matching the running Istio, in the dashboard description) `pilot-dashboard.gen.json` (Apache-2.0) |
| `Kubernetes/k8s-logs` | `hyhome-k8s-logs` | Local dashboard: no external dashboard matches the `cluster="hy-k8s"` Loki labels the Alloy `k8s` receiver sets |
| `Applications/searxng` | `hyhome-searxng` | Local dashboard: no external dashboard matches the SearXNG OpenMetrics engine statistics |
| `Applications/search-gates` | `hyhome-search-gates` | Local dashboard: the Alloy-derived `hy_search_gate_*` series have no external dashboard (SPEC-0276 TSK-0044) |
| `Infrastructure/service-logs` | `hyhome-service-logs` | Local dashboard: Docker logs of the `hy-home-infra` services from Loki, for services without metrics |
| `Applications/mailpit` | `hyhome-mailpit` | Local dashboard: no external dashboard matches the Mailpit Prometheus metrics |
| `Applications/n8n-worker` | `hyhome-n8n-worker` | Local dashboard: no external dashboard covers the n8n queue-mode worker server |
| `Infrastructure/kafbat-ui-jvm` | `hyhome-kafbat-ui-jvm` | grafana.com dashboard 4701 revision 10 (2024-11-22), JVM (Micrometer); `application` set by the scrape job |
| `Applications/airflow` | `hyhome-airflow` | monitoring-mixins apache-airflow/apache-airflow-overview.json (2026-03-26) |
| `Applications/airflow-db` | `hyhome-airflow-db` | Local dashboard: no external dashboard matches airflow metadata database (read-only) |
| `Applications/flower` | `hyhome-flower` | Local dashboard: no external dashboard matches flower |
| `Applications/hermes-research` | `hyhome-hermes-research` | Local dashboard: no external dashboard matches the Hermes plugin textfile metrics (`hermes_research.prom`) |
| `Applications/hermes-agent` | `hyhome-hermes-agent` | Local dashboard: no external dashboard matches the hermes-otel metric names and the Alloy Hermes receiver labels |
| `Applications/openclaw-gateway` | `hyhome-openclaw-gateway` | Local dashboard: no external dashboard matches the OpenClaw diagnostics-otel metric names and the Alloy OpenClaw receiver labels |
| `Applications/n8n-system-health` | `applications-n8n-system-health` | grafana.com dashboard 24474 revision 1 (2025-11-26) |
| `Applications/n8n-workflow-analytics` | `applications-n8n-workflow-analytics` | grafana.com dashboard 24475; datasource set to the read-only n8n-db |
| `Applications/ollama` | `applications-ollama` | local: no external dashboard matches lucabecker42/ollama-exporter |
| `Gateway/oauth2-proxy` | `hyhome-oauth2-proxy` | Local dashboard: no external dashboard matches oauth2-proxy |
| `Gateway/traefik` | `gateway-traefik` | traefik/traefik contrib/grafana/traefik.json at the pinned Traefik release tag (= grafana.com 17346 revision 9) |
| `Infrastructure/containers` | `hyhome-containers` | grafana.com dashboard 19792 revision 6 (2024-11-24) |
| `Infrastructure/dcgm-exporter` | `Oxed_c6Wz` | NVIDIA/dcgm-exporter grafana/dcgm-exporter-dashboard.json (2023-08-11) |
| `Infrastructure/docker-registry` | `infrastructure-docker-registry` | grafana.com dashboard 9621 revision 2 (2019-01-11); Kubernetes variables replaced by job registry |
| `Infrastructure/perf-results` | `hyhome-perf-results` | Local dashboard: `perf_db.quality.run_results` security-invoker view와 프로젝트 RLS; datasource·실제 조회 미승인 |
| `Infrastructure/k6` | `infrastructure-k6` | grafana.com dashboard 19665 revision 3 (2024-04-30)을 SPEC-0214에서 k6 OTLP 출력 형태로 재지정: `project_id`와 run attempt `instance`(`<run_id>-a<attempt>`, `All=.*`) 필터, `k6_` 접두사, millisecond histogram의 `histogram_quantile($quantile, sum by (le) …)`, `condition="nonzero"` 기반 실패율. URL·check 이름은 무한 label이라 버리므로 URL별·check별 panel 대신 method/status별 분위수와 집계 check 비율만 둡니다. 격리 harness가 실제 k6 출력에서 30개 중 28개 query의 데이터를 확인(나머지 2개는 check·dropped iteration이 없는 시나리오) |
| `Infrastructure/kafka-cluster` | `hyhome-kafka-cluster` | confluentinc/jmx-monitoring-stacks@f376263fc6d7 jmxexporter-prometheus-grafana/assets/grafana/provisioning/dashboards/kafka-cluster-kraft.json |
| `Infrastructure/kafka-consumer-lag` | `hyhome-kafka-consumer-lag` | grafana.com dashboard 7589 revision 5 (2018-08-21) |
| `Infrastructure/kafka-topics` | `hyhome-kafka-topics` | confluentinc/jmx-monitoring-stacks@f376263fc6d7 jmxexporter-prometheus-grafana/assets/grafana/provisioning/dashboards/kafka-topics-kraft.json |
| `Infrastructure/node-exporter` | `rYdddlPWk` | grafana.com dashboard 1860 revision 45 (2026-04-11) |
| `Infrastructure/postgresql` | `hyhome-postgres` | grafana.com dashboard 9628 revision 8 (2024-12-06) |
| `Infrastructure/qdrant-overview` | `hyhome-qdrant` | grafana.com dashboard 24603 revision 1 (2025-12-25) |
| `Infrastructure/redis` | `hyhome-redis` | oliver006/redis_exporter contrib/grafana_prometheus_redis_dashboard.json (= grafana.com 763 revision 6) |
| `Infrastructure/seaweedfs` | `hyhome-seaweedfs` | seaweedfs/seaweedfs other/metrics/grafana_seaweedfs.json (2026-09-01) |
| `Observability/alertmanager-overview` | `hyhome-alertmanager` | monitoring-mixins alertmanager/alertmanager-overview.json (2026-06-20) |
| `Observability/alloy-controller` | `hyhome-alloy-controller` | grafana/alloy@5f45ab2e5a0a operations/alloy-mixin/rendered/dashboards/alloy-controller.json |
| `Observability/alloy-loki` | `hyhome-alloy-loki` | grafana/alloy@5f45ab2e5a0a operations/alloy-mixin/rendered/dashboards/alloy-loki.json |
| `Observability/alloy-opentelemetry` | `hyhome-alloy-opentelemetry` | grafana/alloy@5f45ab2e5a0a operations/alloy-mixin/rendered/dashboards/alloy-opentelemetry.json |
| `Observability/alloy-resources` | `hyhome-alloy-resources` | grafana/alloy@5f45ab2e5a0a operations/alloy-mixin/rendered/dashboards/alloy-resources.json |
| `Observability/gatus` | `hyhome-gatus` | TwiN/gatus .examples/docker-compose-grafana-prometheus gatus.json (2025-10-25) |
| `Observability/grafana` | `hyhome-grafana` | grafana/grafana grafana-mixin/dashboards/grafana-overview.json (2025-08-25) |
| `Observability/loki-chunks` | `hyhome-loki-chunks` | grafana/loki production/loki-mixin-compiled loki-chunks.json; job selectors set to the single-binary job |
| `Observability/loki-operational` | `hyhome-loki-operational` | grafana/loki production/loki-mixin-compiled loki-operational.json; job selectors set to the single-binary job |
| `Observability/loki-reads` | `hyhome-loki-reads` | grafana/loki production/loki-mixin-compiled loki-reads.json; job selectors set to the single-binary job |
| `Observability/loki-writes` | `hyhome-loki-writes` | grafana/loki production/loki-mixin-compiled loki-writes.json; job selectors set to the single-binary job |
| `Observability/prometheus-overview` | `hyhome-prometheus` | monitoring-mixins prometheus/prometheus.json (2026-08-27) |
| `Observability/pyroscope` | `hyhome-pyroscope` | Local dashboard: 서비스별 CPU·메모리·goroutine 시계열, `Service` 변수를 따르는 flamegraph, Pyroscope 서버 지표 |
| `Observability/tempo-operational` | `hyhome-tempo-operational` | grafana/tempo operations/tempo-mixin-compiled tempo-operational.json; job selectors set to the single-binary job |
| `Observability/tempo-reads` | `hyhome-tempo-reads` | grafana/tempo operations/tempo-mixin-compiled tempo-reads.json; job selectors set to the single-binary job |
| `Observability/tempo-writes` | `hyhome-tempo-writes` | grafana/tempo operations/tempo-mixin-compiled tempo-writes.json; job selectors set to the single-binary job |
| `Security/keycloak-capacity-planning` | `hyhome-keycloak-capacity` | keycloak/keycloak-grafana-dashboard dashboards/keycloak-capacity-planning-dashboard.json @f819507c13 |
| `Security/keycloak-troubleshooting` | `hyhome-keycloak-troubleshooting` | keycloak/keycloak-grafana-dashboard dashboards/keycloak-troubleshooting-dashboard.json @f819507c13 |
| `Security/openbao` | `openbao` | grafana.com dashboard 23725 revision 1 (2025-07-15); job set to openbao |

###### Security Boundary
<!-- core-payload-level:4 -->

Compose가 참조하는 secret은 `grafana_admin_password`, `grafana_client_secret`, `grafana_metrics_password`, `grafana_reader_password`, `mng_postgres_password`이며 값은 저장소에 두지 않는다. 호스트로 게시하는 포트 선언은 없다. (출처: `infra/06-observability/docker-compose.yml`의 `grafana`, `grafana-db-provision` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

Grafana 이미지와 데이터 소스 선언은 [Compose](../docker-compose.yml)와 이 패키지의 provisioning 설정이 소유합니다.

선택된 패치 이미지의 tag·index·amd64 manifest와 config descriptor는 SEC01 증거에
연결합니다. 이번 소스 준비는 OAuth strict role·CA 검증·anonymous 비활성화와
datasource/dashboard mount를 유지합니다. 새 이미지의 DB·plugin·OAuth·datasource
기능, backup·복원과 HOME 적용은 아직 검증하지 않았으며, 기존 이미지의 관측을
새 후보의 성공으로 사용하지 않습니다. 실제 적용은 소유 Runbook의 대상·backup·
재생성·복구 계약을 따릅니다.

##### Selected Start

###### Available Scripts
<!-- core-payload-level:4 -->

| Command | Description |
| :--- | :--- |
| `docker compose --profile obs up -d grafana` | 저장소 루트에서 Grafana 시작 |
| `docker compose --profile obs restart grafana` | 이미 연결된 provisioning·dashboard 파일 내용의 승인된 재적용; Compose 환경·시크릿 참조·이미지 변경에는 RUN-0041의 재생성 절차 사용 |
| `docker compose --profile obs logs -f grafana` | 저장소 루트에서 Grafana 로그 확인 |

###### Usage
<!-- core-payload-level:4 -->

1. 사용법과 프로비저닝 맥락은 Grafana 가이드(`docs/05.operations/01.guides/07.observability/0041-grafana.md`)를 따릅니다.
2. 준비 상태, SSO, 데이터소스, 대시보드 프로비저닝, 재시작, 롤백 절차는 Grafana 런북(`docs/05.operations/03.runbooks/07.observability/0041-grafana.md`)을 따릅니다.
3. 관리자 비밀번호, OAuth 클라이언트 시크릿, 토큰, 렌더링된 시크릿 값은 문서, 로그, 태스크 근거, 커밋 메시지에 남기지 않습니다.
4. 계획/태스크 근거와 롤백 기록 없이는 역할 매핑, 데이터소스 UID, 대시보드 프로바이더 잠금, 시크릿 참조, 이미지 버전, 라우트 미들웨어를 변경하지 않습니다.

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

- Compose 또는 설정 참조를 변경한 후에는 `bash scripts/validation/validate-docker-compose.sh`를 실행합니다.
- 인프라 문서를 준비 완료로 표시하기 전에 `bash scripts/hardening/check-all-hardening.sh`를 실행합니다.
- `docker compose --profile obs ps grafana`와 `docker exec grafana wget -q --spider http://localhost:3000/api/health`로 준비 상태를 확인합니다.
- `rg -n 'uid: Prometheus|uid: Loki|uid: Tempo|uid: alertmanager|type: grafana-pyroscope-datasource' infra/06-observability/grafana/provisioning/datasources/datasource.yml`로 데이터소스 프로비저닝을 확인합니다.
- `rg -n 'folder:|editable: false|path: /etc/grafana/dashboards' infra/06-observability/grafana/provisioning/dashboards/dashboards.yml`로 대시보드 프로비저닝을 확인합니다.
- `find infra/06-observability/grafana/dashboards -type f -name '*.json' | wc -l`로 대시보드 보유 현황을 확인합니다.

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- [infra/README.md](../../README.md)
- Operations index (`docs/05.operations/README.md`)
- Grafana guide (`docs/05.operations/01.guides/07.observability/0041-grafana.md`)
- Grafana policy (`docs/05.operations/02.policies/07.observability/0041-grafana.md`)
- Grafana runbook (`docs/05.operations/03.runbooks/07.observability/0041-grafana.md`)
- [Documentation index](../../../docs/README.md)

런타임 고정 값은 Compose/Dockerfile 선언이 소유하며 [파생된 Compose 이미지 프로젝션](../../tech-stack.versions.json)은 드리프트 검증을 제공합니다.

###### Troubleshooting
<!-- core-payload-level:4 -->

- 네트워크, 볼륨, 시크릿, 환경, 레이블 참조가 올바르게 렌더링되는지 `docker compose --profile obs config --quiet`로 먼저 확인합니다.
- 설정이나 시크릿 참조를 변경하기 전에 컨테이너 로그와 연결된 런북을 확인합니다.
- SSO 실패 시 마스킹된 OAuth/역할 매핑 로그를 확인하고 `/admins` 또는 `/editors` 그룹 소속을 별도로 확인합니다.
- 데이터소스 오류 시 프로비저닝 YAML에서 데이터소스 UID와 백엔드 엔드포인트를 확인합니다.
- 대시보드 로딩 오류 시 대시보드 프로바이더 경로와 대시보드 JSON 파일을 검증합니다.

###### Convergence contract
<!-- core-payload-level:5 -->

- Classification: **HOME**. Exact profiles: `obs`, `obs-core`, `dev`, `logs`, `tracing`, `profiling`, `alerting`, `batch-metrics`.
- Source authority: `infra/06-observability/docker-compose.yml`과 이 패키지의 추적 설정/빌드 입력. 이미지 선언이 권위이며 `infra/tech-stack.versions.json`은 파생 값입니다.
- Root preflight: `docker compose --profile obs config --quiet`. Root targeted start: `docker compose --profile obs up -d grafana`.
- 안정적인 진입점은 [docs/README.md](../../../docs/README.md)입니다. 정확한 Stage 05 경로: `docs/05.operations/01.guides/07.observability/0041-grafana.md`; ID: `GDE-0041`, `POL-0041`, `RUN-0041`.
- 해당 런북의 계획된 격리 복구 절차를 따릅니다. 날짜가 명시된 근거가 없는 한 아직 실행되지 않은 것으로 간주하며 이 README에서 운영 중인 상태를 변경하지 않습니다.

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
