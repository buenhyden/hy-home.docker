---
title: "Compose Profile Vocabulary Policy"
version: "2.7.0"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-15"
layer: "operations"
artifact_id: "POL-0078"
created: "2026-09-04"
next_review_at: "2027-05-13"
---

# Compose Profile Vocabulary Policy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the policy payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose and Scope

##### Objective

추적된 Compose profile의 이름·분류·목적을 소유한다. `include`는 파일을 병합하고
profile은 서비스를 선택한다. 여러 profile 선택은 합집합이며 보안 격리를 제공하지
않는다. 서비스 수는 구현에서 계산하며 본문에 고정하지 않는다.

###### Authority
<!-- core-payload-level:4 -->

- [Workspace catalog](../../README.md)
- [Independent LAB entrypoints](../../../../labs/postgresql-ha/README.md)
- Convergence specification: SPEC-0180 (retired)
- [Runtime version projection](../../../../infra/tech-stack.versions.json)
- Original enablement decision: SPEC-0156 (retired)
- Sibling resolution: SPEC-0171 (retired)
- `nginx` profile와 `infra/01-gateway/nginx`는 2026-11-10 소유자 결정으로 퇴역했다. 근거와 기록은 SPEC-0212 TSK-0048에 있다.

##### Applies To

- **Systems**: 정상 root가 include하는 `infra/**/{compose,docker-compose}*.{yml,yaml}`와 독립 `labs/*/docker-compose.yml` entrypoint.
- **Optional overlays**: 아래 typed 계약으로 분류한 추적된 root 서비스 확장 소스. 독립 entrypoint나 새 서비스 inventory가 아니다.
- **Environments**: HOME, DEV, OPTIONAL, LAB 및 명시적 migration/maintenance 작업. LAB은 root의 profile 선택 대상이 아니다.

###### Definitions
<!-- core-payload-level:4 -->

각 이름은 정확히 한 행, 한 category와 비어 있지 않은 purpose를 가진다.
`baseline`은 공통 출발점, `domain`은 기능 영역, `capability`는 선택 기능,
`role`은 사용 역할, `topology`는 배치 대안, `lifecycle`은 전환 단계,
`automation`은 부수 효과를 검토해야 하는 작업 선택이다. 서비스 명단은 현재
선언을 설명하며 실제 선택은 Compose에서 재확인한다.

| Profile | Category | Purpose | Selected services | Default? | Additional side effect | Lifecycle |
| --- | --- | --- | --- | --- | --- | --- |
| `admin` | domain | 데이터·로그·노트북 관리 UI | `dozzle`, `redisinsight` | No | normal service startup | current |
| `admin-data` | role | Valkey 데이터 탐색 UI | `redisinsight` | No | normal service startup | current |
| `admin-logs` | role | 컨테이너 로그 UI | `dozzle` | No | normal service startup | current |
| `ai` | domain | HOME 언어 AI와 vector 저장소; Open WebUI는 LAB `lab-open-webui`(ADR-0062 개정) | `qdrant`, `ollama-exporter` | No | normal service startup | current |
| `airflow-flower` | capability | Airflow Celery 모니터링 UI Flower; 2026-11-10 owner 결정(ADR-0062 개정)으로 HOME 선택에서 제외한 opt-in. Airflow 코어와 broker가 먼저 필요 | `airflow-apiserver`, `airflow-init`, `flower` | No | initialization: airflow-init(Flower가 의존); Prometheus job `flower`의 `expected_state`를 `on`으로 바꿔야 경보 대상이 됨 | current |
| `ai-llm` | capability | 언어 모델 추론 지표·검색 저장소 | `qdrant`, `ollama-exporter` | No | normal service startup | current |
| `alerting` | capability | 메트릭 경보 전달 | `prometheus`, `grafana`, `alertmanager` | No | normal service startup | current |
| `analytics-engineering` | capability | dbt 업무 원천 dev-pg 기반; dbt 작업은 LAB `lab-dbt`(SPEC-0262) | `dev-pg`, `dev-platform-provision`, `dev-pg-monitor-provision`, `dev-pg-exporter` | No | monitoring initialization: dev-pg-monitor-provision | current |
| `api-mock` | capability | 개발·기능 테스트용 HTTP stub 서버; bounded journal과 tracked mapping 제공 | `wiremock` | No | normal service startup; host 게시만 loopback 전용이며 project default network peer는 인증 없는 admin API에 접근 가능 | current |
| `auth` | domain | 접근 인증과 SSO | `keycloak`, `oauth2-proxy` | No | normal service startup | current |
| `availability` | capability | HTTP 가용성 점검 | `gatus` | No | normal service startup | current |
| `backup` | automation | Restic 백업·SQLite export·R2 offsite copy 작업; host timer와 명시적 명령만 실행 | `restic`, `restic-offsite`, `backup-sqlite-export` | No | backup repository and export staging writes when run; `restic-offsite`는 R2 원격 저장소에 추가만 함 | current |
| `windows-db-readers` | automation | Windows 운영자의 읽기 전용 DB 로그인과 mng-pg PUBLIC CONNECT 회수를 만드는 명시적 one-shot provision(SPEC-0276 TSK-0040) | `mng-pg-windows-reader-provision`, `dev-pg-windows-reader-provision` | No | 실행할 때만 mng-pg·dev-pg에 역할·권한을 쓰고 mng-pg 5개 DB의 PUBLIC CONNECT·TEMP를 회수함; 대상 DB가 이미 떠 있어야 함 | current |
| `bi` | capability | Superset metadata용 mng-pg 기반; Superset은 LAB `lab-superset`(SPEC-0262) | `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter` | No | initialization: mng-pg-init; monitoring initialization: mng-pg-monitor-provision | current |
| `blog-ingestion` | capability | 서버 A의 Blog-data 수집 Gateway; n8n-worker(수집)와 Traefik(Export·Attestation 정확한 경로)만 각자의 내부 격리망으로 접근 | `blog-ingestion` | No | 검토된 Blog-data `dev` 커밋으로 로컬 빌드한 이미지가 없으면 시작 실패 | current |
| `batch-metrics` | capability | 배치 작업 메트릭 수집 | `prometheus`, `grafana`, `pushgateway` | No | normal service startup | current |
| `cassandra` | topology | 독립 LAB 단일 Cassandra 노드; 내부망 무인증 | `cassandra-node1` | No | normal service startup; 실제 기동은 별도 승인 | current |
| `contract-testing` | capability | Pact Broker 계약 저장·검증 결과와 feature 소유 DB 준비 | `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter`, `pact-broker-db-provision`, `pact-broker` | No | initialization: pact-broker-db-provision (role·database); pact 게시·검증 결과 쓰기; monitoring initialization: mng-pg-monitor-provision | current |
| `core` | baseline | 접근·인증·secret 기반과 관리 DB; HOME 앱 전체는 아님 | `traefik`, `keycloak`, `oauth2-proxy`, `openbao`, `openbao-agent`, `mng-valkey`, `mng-valkey-exporter`, `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter` | No | initialization: mng-pg-init; monitoring initialization: mng-pg-monitor-provision | current |
| `couchdb` | topology | 독립 LAB CouchDB 복제 구성과 초기화 | `couchdb-1`, `couchdb-2`, `couchdb-3`, `couchdb-cluster-init` | No | initialization: couchdb-cluster-init | current |
| `crawl4ai` | capability | 격리 network의 token 보호 웹 crawler, `crawl4ai-egress` 출구 gateway와 `crawl4ai-gate` 기계 API gate; 소비자 POL-0091 | `crawl4ai`, `crawl4ai-egress`, `crawl4ai-gate` | No | normal service startup | current |
| `data-science` | capability | MLflow 추적과 그 provisioner; JupyterLab은 LAB `jupyterlab` profile(SPEC-0262) | `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter`, `seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`, `seaweedfs-buckets`, `mlflow-db-provision`, `mlflow` | No | initialization: mlflow-db-provision, seaweedfs-buckets; monitoring initialization: mng-pg-monitor-provision | current |
| `dependency-update` | automation | Renovate 갱신 제안 작업; 명시적 실행만 허용 | `renovate` | No | remote dependency proposals when configured | current |
| `dev` | baseline | 개발 접근·관측·메일 캡처; HOME 최소 선택과 다름 | `traefik`, `keycloak`, `oauth2-proxy`, `openbao`, `openbao-agent`, `mng-valkey`, `mng-valkey-exporter`, `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter`, `prometheus`, `grafana`, `grafana-db-provision`, `node-exporter`, `cadvisor`, `gatus`, `mailpit` | No | initialization: mng-pg-init, mng-pg-monitor-provision, grafana-db-provision | current |
| `dev-data` | capability | 단일 개발 PG·Valkey와 그 지표 exporter를 명시적으로 선택 | `dev-pg`, `dev-pg-monitor-provision`, `dev-pg-exporter`, `dev-valkey`, `dev-valkey-exporter` | No | 새 개발 저장소 기동; 관리 DB·Valkey와 상태 분리; initialization: dev-pg-monitor-provision | current |
| `firecrawl` | capability | 자체 호스팅 Firecrawl: API·Playwright·전용 NuQ PostgreSQL·valkey·RabbitMQ와 `firecrawl-egress`; host 포트 없음, 소비자는 `firecrawl-gate` 뒤(POL-0113) | `firecrawl-api`, `firecrawl-egress`, `firecrawl-gate`, `firecrawl-metrics-proxy`, `firecrawl-nuq-postgres`, `firecrawl-playwright`, `firecrawl-rabbitmq`, `firecrawl-redis` | No | normal service startup | current |
| `graph` | role | 그래프 데이터 저장 | `neo4j` | No | normal service startup | current |
| `iac` | automation | OpenTofu IaC 작업; apply는 별도 승인; Terrakube는 LAB `lab-terrakube`(ADR-0062 개정 2026-11-26) | `opentofu` | No | operator IaC execution | current |
| `jupyterlab` | topology | 독립 LAB `labs/jupyterlab/docker-compose.yml`의 token 보호 단일 사용자 notebook(SPEC-0262) | `jupyterlab` | No | `${LAB_DATA_DIR}/jupyterlab/work` bind; host port는 `LAB_HOST_BIND_IP`에만; MLflow endpoint는 선택 입력 | current |
| `lab-dbt` | topology | 독립 LAB `labs/dbt/docker-compose.yml`의 dbt 변환 작업(SPEC-0262) | `dbt-db-provision`, `dbt` | No | initialization: dbt-db-provision (role·grant·target schema); `dbt run`/`build`는 target schema 쓰기; `LAB_DBT_DB_HOST` 승인 전 렌더링 전용 | current |
| `lab-kafka` | topology | 독립 LAB Kafka 3-broker KRaft 구성·exporter·초기화와 Schema Registry·Debezium plugin Connect(ADR-0062 개정 2026-11-10) | `lab-kafka-1`, `lab-kafka-2`, `lab-kafka-3`, `lab-kafka-exporter`, `lab-kafka-init`, `lab-schema-registry`, `lab-kafka-connect` | No | initialization: lab-kafka-init; connector·원천 DB·credential은 선언하지 않으며 운영자 승인 대상 | current |
| `lab-lakehouse` | topology | 독립 LAB `labs/lakehouse/docker-compose.yml`의 Iceberg batch·유지보수, SQL 조회, streaming 적재, 데이터 품질 검사(SPEC-0262) | `seaweedfs-table-bucket`, `spark`, `trino`, `flink-jobmanager`, `flink-taskmanager`, `great-expectations` | No | initialization: seaweedfs-table-bucket (table bucket·policy·namespace); 기본 `spark` 명령은 namespace 조회만; S3·catalog endpoint 승인 전 렌더링 전용 | current |
| `lab-locust` | topology | root에서 분리된 Locust master/worker headless 부하 LAB | `lab-locust-master`, `lab-locust-worker` | No | `labs/locust/docker-compose.yml`의 별도 project/network/volume; target 승인 후에만 트래픽 생성 | current |
| `lab-open-notebook` | topology | 독립 LAB `labs/open-notebook/docker-compose.yml`의 노트북 워크스페이스와 전용 SurrealDB; gateway route 없음(2026-12-05 HOME에서 이전, SPEC-0276 TSK-0039) | `open_notebook`, `surrealdb` | No | `${LAB_DATA_DIR}/open-notebook` bind; host port는 `LAB_HOST_BIND_IP`에만; `LAB_OPEN_NOTEBOOK_OLLAMA_BASE_URL` 필수 | current |
| `lab-open-webui` | topology | 독립 LAB `labs/open-webui/docker-compose.yml`의 채팅·RAG 웹; Keycloak native OIDC(ADR-0062 개정 2026-11-10) | `open-webui` | No | `${LAB_DATA_DIR}/open-webui/data` bind; host port는 `LAB_HOST_BIND_IP`에만; `LAB_OPEN_WEBUI_OLLAMA_BASE_URL` 승인 전 렌더링 전용 | current |
| `lab-storybook` | topology | 독립 LAB `labs/storybook/docker-compose.yml`의 정적 Storybook과 읽기 전용 문서 MCP; gateway route 없음(2026-12-10 HOME에서 이전, SPEC-0276 TSK-0054) | `storybook`, `storybook-mcp` | No | host port는 `LAB_HOST_BIND_IP`에만; MCP는 https resource host·issuer·CA 파일을 LAB 입력으로 받음; 기본 정지 | current |
| `lab-superset` | topology | 독립 LAB `labs/superset/docker-compose.yml`의 Superset BI 웹; Keycloak native OIDC(SPEC-0262) | `superset-db-provision`, `superset-init`, `superset` | No | initialization: superset-db-provision (role·database), superset-init (migration·role 동기화·`lakehouse` DB 등록); `LAB_SUPERSET_DB_HOST` 승인 전 렌더링 전용 | current |
| `lab-terrakube` | topology | 독립 LAB `labs/terrakube/docker-compose.yml`의 IaC 협업 플랫폼; 자체 PostgreSQL·Valkey·로컬 state, Keycloak native OIDC(ADR-0062 개정 2026-11-26) | `terrakube-api`, `terrakube-ui`, `terrakube-executor`, `terrakube-pg`, `terrakube-valkey` | No | `${LAB_DATA_DIR}/terrakube/{pg,valkey,state}` bind; host port는 `LAB_HOST_BIND_IP`에만; Docker socket 없음 | current |
| `lakehouse` | capability | SeaweedFS S3·Iceberg REST catalog 저장소; 엔진은 LAB `lab-lakehouse`(SPEC-0262) | `seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`, `seaweedfs-buckets` | No | initialization: seaweedfs-buckets | current |
| `local` | baseline | 로컬 접근·인증·관리 DB와 메일 캡처 | `traefik`, `keycloak`, `oauth2-proxy`, `openbao`, `openbao-agent`, `mng-valkey`, `mng-valkey-exporter`, `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter`, `mailpit` | No | initialization: mng-pg-init; monitoring initialization: mng-pg-monitor-provision | current |
| `logs` | capability | 로그 수집·조회와 object 저장소 | `seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`, `seaweedfs-buckets`, `loki`, `alloy`, `grafana` | No | initialization: seaweedfs-buckets | current |
| `mail-dev` | capability | 개발 SMTP 캡처 | `mailpit` | No | normal service startup | current |
| `mail-server` | topology | 독립 LAB `labs/stalwart/docker-compose.yml`의 자체 완결 메일 서버; relay 없음, SMTP는 LAB network에만, 관리 UI는 `LAB_HOST_BIND_IP` loopback 게시(SPEC-0262) | `stalwart`, `stalwart-config` | No | initialization: stalwart-config (도메인·listener·relay 금지 plan 적용; listener 변경은 재시작 후) | current |
| `messaging` | domain | Kafka broker·관리 UI(Schema Registry·Connect는 LAB `lab-kafka`, ADR-0062 개정 2026-11-10) | `kafka-1`, `kafbat-ui`, `kafka-exporter`, `kafka-init` | No | initialization: kafka-init | current |
| `messaging-admin` | role | Kafka 관리 UI와 직접 종속 서비스 | `kafka-1`, `kafbat-ui`, `kafka-exporter` | No | normal service startup | current |
| `messaging-broker` | role | Kafka 단일 broker·초기화·exporter | `kafka-1`, `kafka-exporter`, `kafka-init` | No | initialization: kafka-init | current |
| `mlops` | capability | MLflow 추적 서버와 feature 소유 DB·bucket 준비 | `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter`, `seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`, `seaweedfs-buckets`, `mlflow-db-provision`, `mlflow` | No | initialization: mlflow-db-provision, seaweedfs-buckets; monitoring initialization: mng-pg-monitor-provision | current |
| `mng` | role | HOME 관리 DB·공유 broker·exporter | `mng-valkey`, `mng-valkey-exporter`, `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter` | No | initialization: mng-pg-init, mng-pg-monitor-provision | current |
| `mongodb` | topology | 독립 LAB MongoDB replica set과 초기화·관리 UI | `mongo-key-generator`, `mongodb-rep1`, `mongodb-rep2`, `mongodb-arbiter`, `mongo-init`, `mongo-express` | No | initialization: mongo-key-generator, mongo-init | current |
| `n8n-sandbox` | capability | n8n Assistant 코드 sandbox: 인증서 생성 job, sandbox API, privileged Docker-in-Docker runner(owner 결정 2026-11-09); 2026-11-25 owner 결정으로 HOME 선택에 포함, certs는 단발 job | `n8n-sandbox-certs`, `n8n-sandbox-api`, `n8n-sandbox-runner-1` | No | initialization: n8n-sandbox-certs (mTLS 자료 생성) | current |
| `obs` | domain | 전체 관측 기능; HOME에 필요한 하위 선택만 권장 | `seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`, `seaweedfs-buckets`, `prometheus`, `loki`, `tempo`, `alloy`, `grafana`, `grafana-db-provision`, `node-exporter`, `cadvisor`, `gatus`, `pyroscope`, `alertmanager`, `pushgateway` | No | initialization: seaweedfs-buckets, grafana-db-provision | current |
| `obs-core` | capability | 메트릭 수집·대시보드 | `prometheus`, `grafana`, `grafana-db-provision` | No | initialization: grafana-db-provision | current |
| `obs-gpu` | capability | NVIDIA GPU 메트릭 exporter; GPU·driver·Container Toolkit 필요 | `dcgm-exporter` | No | normal service startup; 모든 GPU 예약 | current |
| `obs-host` | capability | 호스트·컨테이너 자원 측정 | `node-exporter`, `cadvisor` | No | normal service startup | current |
| `ollama` | capability | 서버 B Ollama의 exporter(engine은 서버 B) | `ollama-exporter` | No | normal service startup | current |
| `opensearch-cluster` | topology | 독립 LAB OpenSearch 다중 노드(HOME 단일 노드는 2026-12-05 퇴역) | `lab-opensearch-dashboards`, `opensearch-node1`, `opensearch-node2`, `opensearch-node3` | No | normal service startup | current |
| `postgres-ha` | topology | 독립 LAB Patroni·etcd PostgreSQL 실험 구성 | `etcd-1`, `etcd-2`, `etcd-3`, `pg-router`, `pg-cluster-init`, `pg-0`, `pg-1`, `pg-2`, `pg-0-exporter`, `pg-1-exporter`, `pg-2-exporter` | No | initialization: pg-cluster-init | current |
| `policy-check` | capability | Conftest Rego 정책 테스트; `infra/` read-only, network 없음 | `conftest` | No | 읽기 전용 검사; 쓰기 없음 | current |
| `profiling` | capability | 연속 프로파일 수집·조회 | `alloy`, `grafana`, `pyroscope` | No | normal service startup | current |
| `quality-results` | capability | 공용 시험 결과 `perf_db`와 명시적 one-shot provision | `dev-pg`, `dev-perf-provision`, `dev-pg-monitor-provision`, `dev-pg-exporter` | No | initialization: dev-perf-provision; HOME 실행·프로젝트 로그인 발급은 별도 승인; monitoring initialization: dev-pg-monitor-provision | current |
| `qdrant` | capability | vector 검색 저장소 | `qdrant` | No | normal service startup | current |
| `registry` | role | 개발 컨테이너 registry | `registry` | No | normal service startup | current |
| `sast` | topology | 독립 LAB `labs/sonarqube/docker-compose.yml`의 소스 정적 분석(SPEC-0262) | `sonarqube` | No | `${LAB_DATA_DIR}/sonarqube` bind; HOME mng-pg는 `LAB_SONARQUBE_DB_HOST` 승인 전 렌더링 전용 | current |
| `searxng` | capability | 공유 HOME 메타검색; 컨테이너는 internal `search_net`, 다른 host 프로그램은 `searxng-gate`(POL-0110), 호스트 포트 없음 | `searxng`, `searxng-gate` | No | normal service startup | current |
| `seaweedfs` | capability | 분산 파일·S3 호환 저장소 | `seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`, `seaweedfs-buckets` | No | initialization: seaweedfs-buckets | current |
| `secrets` | role | OpenBao secret 관리·Agent | `openbao`, `openbao-agent` | No | normal service startup | current |
| `security` | domain | OpenBao 보안 기반 | `openbao`, `openbao-agent` | No | normal service startup | current |
| `storage` | role | HOME 단일 object 저장소와 bucket 초기화 | `seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`, `seaweedfs-buckets` | No | initialization: seaweedfs-buckets | current |
| `storage-seaweedfs` | role | SeaweedFS object/file 저장 역할 | `seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`, `seaweedfs-buckets` | No | initialization: seaweedfs-buckets | current |
| `testing` | automation | k6 이미지 확인용 단발 job; root 기본 명령은 `version` | `k6` | No | 비트래픽 version job; 부하는 승인된 격리 runner에서만 실행 | current |
| `tooling` | capability | 개발 registry; SonarQube는 LAB `sast`(SPEC-0262) | `registry` | No | normal service startup | current |
| `tracing` | capability | 분산 trace 수집·조회와 object 저장소 | `seaweedfs-master`, `seaweedfs-volume`, `seaweedfs-filer`, `seaweedfs-s3`, `seaweedfs-buckets`, `tempo`, `alloy`, `grafana` | No | initialization: seaweedfs-buckets | current |
| `valkey-cluster` | topology | 독립 LAB Valkey sharding 실험 구성 | `valkey-node-0`, `valkey-node-1`, `valkey-node-2`, `valkey-node-3`, `valkey-node-4`, `valkey-node-5`, `valkey-cluster-init`, `valkey-cluster-exporter` | No | initialization: valkey-cluster-init | current |
| `workflow` | domain | HOME Airflow·n8n·worker·runner | `airflow-apiserver`, `airflow-scheduler`, `airflow-dag-processor`, `airflow-worker`, `airflow-triggerer`, `airflow-init`, `airflow-statsd-exporter`, `n8n`, `n8n-worker`, `n8n-task-runner-worker` | No | initialization: airflow-init | current |
| `workflow-airflow` | capability | Airflow 스케줄링·worker·초기화 | `airflow-apiserver`, `airflow-scheduler`, `airflow-dag-processor`, `airflow-worker`, `airflow-triggerer`, `airflow-init`, `airflow-statsd-exporter` | No | initialization: airflow-init | current |
| `workflow-n8n` | capability | n8n 자동화와 worker·task runner; Assistant 웹 검색은 `searxng` profile | `n8n`, `n8n-worker`, `n8n-task-runner-worker` | No | normal service startup | current |

###### Exclusions
<!-- core-payload-level:4 -->

독립 LAB entrypoint는 root의 profile 선택 대상이 아니다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0078-R1 | `Default?` 선택 의미 확인 시 | 필수: [시스템 Guide](../../01.guides/01.common/0099-system-operations.md#selection-and-readiness)의 선택 의미를 따른다 | none | none |
| POL-0078-R2 | 추가 부수 효과 열 | 금지: 실행 승인을 대신하는 것으로 사용한다 | none | none |
| POL-0078-R3 | `MIGRATE` lifecycle | 필수: 승인된 전환 작업에만 사용한다 | none | none |
| POL-0078-R4 | 정상 root와 각 LAB의 모든 서비스 | 필수: 명시적 profile을 가진다 | `python3 scripts/validation/check-operations-catalog.py` | none |
| POL-0078-R5 | 새 profile 이름 | 필수: 같은 변경에서 표에 추가한다 | none | none |
| POL-0078-R6 | 마지막 소비자 은퇴 | 필수: 표에서 이름을 제거한다 | none | none |
| POL-0078-R7 | profile 표 | 금지: 이름 중복/누락/유령 행 | `python3 scripts/validation/check-operations-catalog.py` | none |
| POL-0078-R8 | 필수 `depends_on` | 필수: 선택 안에서 폐포가 닫힌다 | `python3 scripts/validation/check-operations-catalog.py` | none |
| POL-0078-R9 | 서비스 profile 소속 | 허용: 한 서비스가 여러 profile에 속한다 | none | none |
| POL-0078-R10 | 선택형 대안 종속성 | 허용: `required: false`를 쓴다 | none | none |
| POL-0078-R11 | `required: false` 사용 시 | 필수: 앱의 실제 endpoint 설정과 일치한다 | none | none |
| POL-0078-R12 | HOME 기동 명령 | 금지: 검증되지 않은 broad profile을 사용한다 | none | none |
| POL-0078-R13 | 상시 기동 | 금지: 부수 효과가 있는 update/IaC/load-test 작업을 상시 기동한다 | `python3 scripts/validation/check-operations-catalog.py` | none |
| POL-0078-R14 | LAB 파일 | 금지: root에서 include한다 | `python3 scripts/validation/check-operations-catalog.py` | none |
| POL-0078-R15 | LAB profile | 금지: HOME 이름 선택에 넣는다 | none | none |
| POL-0078-R16 | 선택형 overlay | 필수: `x-hyhome-overlay: {version: 1, base: <repository-relative-path>}`로 역할을 명시한다 | none | none |
| POL-0078-R17 | overlay 파일 | 금지: 파일 이름이나 `override` 접미사만으로 일반 Compose 검사를 면제한다 | none | none |
| POL-0078-R18 | overlay marker | 필수: `version`은 정수 1이고 `base`는 비어 있지 않은 저장소 상대 경로다 | none | none |
| POL-0078-R19 | overlay `base` | 금지: 절대 경로/경로 탈출/symlink | none | none |
| POL-0078-R20 | overlay `base` | 필수: 추적된 일반 파일이며 정상 root의 include 집합에 속하고 다른 overlay가 아닌 유효한 Compose 서비스 원본이다 | none | none |
| POL-0078-R21 | overlay 파일 자신 | 금지: 정상 root include에 들어간다 | none | none |
| POL-0078-R22 | overlay `services` | 필수: 비어 있지 않은 mapping이며 모든 서비스 이름이 해당 base의 서비스 집합 안에 있다 | none | none |
| POL-0078-R23 | overlay 서비스 | 금지: 새 서비스 이름이나 서비스별 `profiles` 재정의 | none | none |
| POL-0078-R24 | `base: docker-compose.yml` | 필수: 정상 root가 include하는 추적된 일반 서비스 membership만 대상으로 하는 network-only service override다 | none | none |
| POL-0078-R25 | `base: docker-compose.yml` | 필수: 각 `services.<name>`은 정확히 비어 있지 않은 `networks` key 하나만 가진다 | none | none |
| POL-0078-R26 | `base: docker-compose.yml` | 필수: attachment는 `network-name: {}` 형식만 쓴다 | none | none |
| POL-0078-R27 | `base: docker-compose.yml` | 필수: 변경된 각 서비스는 새 internal network 하나 이상에 연결한다 | none | none |
| POL-0078-R28 | `base: docker-compose.yml` | 허용: 기존 root network 참조를 함께 둔다(예: worker의 `dev_data_net`) | none | none |
| POL-0078-R29 | `base: docker-compose.yml` | 금지: image/build/privileged/command/entrypoint/volumes/ports/secrets/depends_on/network_mode 및 다른 runtime field | none | none |
| POL-0078-R30 | `base: docker-compose.yml` | 금지: Compose의 `!reset`/`!override` replacement/reset tag | none | none |
| POL-0078-R31 | root-base overlay의 top-level network | 허용: 기존 root network 정의에 없는 비어 있지 않은 새 이름의 network를 `internal: true`만으로 선언한다 | none | none |
| POL-0078-R32 | root-base overlay의 새 network | 필수: 위 서비스에서 모두 참조한다 | none | none |
| POL-0078-R33 | root-base overlay의 새 network | 금지: `external`/`name`/`driver`/`driver_opts`/`ipam`/다른 network 속성 및 기존 root network 정의의 수정 | none | none |
| POL-0078-R34 | root-base overlay의 network 예외 | 금지: profile/root `include`/service inventory 권한을 만드는 근거로 사용한다 | none | none |
| POL-0078-R35 | 위의 좁은 경우 외 overlay | 금지: top-level network/volume/secret/config 선언/`include`/독립 project 선언을 추가한다 | none | none |
| POL-0078-R36 | 위의 좁은 경우 외 overlay | 허용: 서비스 변경과 YAML 재사용용 `x-` extension만 둔다 | none | none |
| POL-0078-R37 | `x-` extension | 금지: 별도 profile 또는 서비스 분류 권한을 만든다 | none | none |
| POL-0078-R38 | overlay 적용 시 | 필수: 검토한 root와 overlay를 순서대로 명시한 `-f` 조합에서 기존 서비스 profile을 상속한다 | none | none |
| POL-0078-R39 | overlay 기동 | 금지: overlay만으로 기동한다 | none | none |
| POL-0078-R40 | 상속 대상 서비스 | 금지: Guide와 inventory 행을 중복 생성한다 | none | none |
| POL-0078-R41 | overlay 적용 시 | 필수: 실제 조합의 선택/렌더링 검증을 별도로 수행한다 | none | none |
| POL-0078-R42 | marker의 형식/버전/base/서비스 경계 오류 | 필수: fail-closed로 보고한다 | none | none |
| POL-0078-R43 | 유효하지 않은 marker | 금지: 선택형 면제로 처리하거나 단순히 무시한다 | none | none |
| POL-0078-R44 | 현재 HOME 선택 | 필수: HOME 행과 소유자가 승인한 exact profile을 따른다 | none | none |
| POL-0078-R45 | 과거에 관측된 profile 조합 | 금지: 현재 activation 권한으로 사용한다 | none | none |
| POL-0078-R46 | HOME selector 계획 | 필수: `--dev-data-expected on`일 때만 `dev-data`를 더한다 | none | none |
| POL-0078-R47 | `--dev-data-expected` 값 | 필수: root `.env`의 `PROMETHEUS_DEV_DATA_EXPECTED`와 같다 | Prometheus 시작 스크립트(경로 미명시)가 다르면 거부 | none |
| POL-0078-R48 | `--dev-data-expected off` | 필수: HOME 행 그대로 둔다 | none | none |
| POL-0078-R49 | `--dev-data-expected off` | 금지: DEV 저장소를 선택한다 | none | none |
| POL-0078-R50 | HOME 후보 선택 | 필수: 관리 DB/공유 broker/영속 저장소/관측 종속성을 함께 유지한다 | none | none |
| POL-0078-R51 | 승인된 HOME profile 외 | 금지: 새 HOME profile을 추가한다 | none | none |
| POL-0078-R52 | HOME 기동 준비 | 필수: OpenBao bootstrap/unseal/Agent 인증/DB 초기화/실제 자원 측정/backup·restore를 별도 준비 조건으로 충족한다 | none | none |
| POL-0078-R53 | overlay 적용 규칙 | 금지: 다른 문서에서 규칙을 다시 쓴다(이 절을 링크한다) | none | none |
| POL-0078-R54 | overlay 적용 | 금지: root `.env`의 `COMPOSE_FILE`로 overlay를 적용한다 | `scripts/lib/ops/compose_start.py`가 `compose_file_overlay_forbidden`으로 거부 | none |
| POL-0078-R55 | HOME `COMPOSE_FILE` | 필수: `docker-compose.yml` 하나이거나 미설정이다 | `scripts/lib/ops/compose_start.py`가 `compose_file_overlay_forbidden`으로 거부 | none |
| POL-0078-R56 | HOME에서 항상 실행돼야 하는 변경 | 필수: overlay가 아니라 base Compose 파일에 둔다 | none | none |
| POL-0078-R57 | 유지보수/롤백 등 일시적 overlay | 필수: 해당 Runbook 절차 안에서 명시적 `-f docker-compose.yml -f <overlay>`로만 적용한다 | none | none |
| POL-0078-R58 | 일시적 overlay 절차 종료 | 필수: base만으로 서비스를 다시 만든다 | none | none |
| POL-0078-R59 | overlay 적용 근거 | 금지: 실행 프로세스의 `COMPOSE_FILE` 환경 변수를 근거로 삼는다 | none | none |
| POL-0078-R60 | `.env`의 `COMPOSE_FILE`이 `docker-compose.yml` 외의 값 | 필수: 선택기가 `compose_file_overlay_forbidden`으로 fail-closed 거부한다 | `scripts/lib/ops/compose_start.py` | `compose_file_overlay_forbidden` |
| POL-0078-R61 | `.env`의 `COMPOSE_FILE`이 `docker-compose.yml` 외의 값 | 금지: 선택기가 값을 출력한다 | `scripts/lib/ops/compose_start.py` | none |
| POL-0078-R62 | `x-hyhome-overlay` marker를 가진 추적 파일 | 필수: 표와 `infra/compose-overlays.json`에 한 변경으로 함께 등록한다 | `tests/validation/test_compose_overlay_register.py` | none |
| POL-0078-R63 | overlay 필수 입력 | 필수: 이름만 쓴다 | none | none |
| POL-0078-R64 | overlay 필수 입력 | 금지: 값을 문서/로그/`.env.example`에 쓴다 | none | none |
| POL-0078-R65 | overlay 필수 입력 | 필수: overlay를 적용하기 전에 입력을 준비한다 | none | none |
| POL-0078-R66 | Producer의 모든 profile | 필수: 기존 Exporter와 필요한 monitor provision job을 함께 선택한다 | none | none |
| POL-0078-R67 | 선택 범위가 늘어난 `core`/`local`/기능 profile | 필수: monitor Secret과 provisioning 권한을 먼저 준비한다 | none | none |
| POL-0078-R68 | Producer 실제 기동 | 필수: 해당 Runbook의 승인/readiness/백업 조건을 확인한 뒤에만 `up -d <목록>`으로 수행한다 | 수동 | none |
| POL-0078-R69 | Producer와 Exporter 사이 | 금지: Producer에서 Exporter로 역방향 `depends_on`을 추가한다 | none | none |
| POL-0078-R70 | `depends_on`으로 암묵 기동하는 Producer | 필수: 아래 companion 목록을 target 합집합에 포함한다 | none | none |
| POL-0078-R71 | 관측 선택을 HOME 전체와 맞출 때 | 필수: `--target`이 아니라 `--selection HOME`으로 계획한다 | none | none |
| POL-0078-R72 | 공유 `mng-valkey` 사용 앱(Airflow/n8n/OAuth2 Proxy) | 금지: 앱별 전용 Valkey와 Exporter를 둔다 | none | none |
| POL-0078-R73 | n8n 내장 metrics와 Kafka JMX Agent | 금지: 별도 Exporter를 중복 생성한다 | none | none |
| POL-0078-R74 | `up=1` 확인 후 | 필수: `redis_up`/`pg_up`/업무 실행/Grafana query와 선택 profile의 예상 상태를 별도로 확인한다 | none | none |
| POL-0078-R75 | lab-kafka | 필수: `labs/kafka-cluster/docker-compose.yml`의 별도 project/cluster ID/data directory를 쓴다 | none | none |
| POL-0078-R76 | lab-locust | 필수: `labs/locust/docker-compose.yml`의 별도 project/network/scenario·result volume을 쓴다 | none | none |
| POL-0078-R77 | lab-locust | 금지: root `testing` profile에 포함한다 | none | none |
| POL-0078-R78 | opensearch-cluster LAB | 필수: 별도 network/state/credential을 쓴다 | none | none |
| POL-0078-R79 | dependency-update | 금지: tooling/HOME의 암묵적 기동 대상에 넣는다 | none | none |
| POL-0078-R80 | testing의 부하/샘플 데이터 생성 | 필수: 대상과 실행량을 별도 승인한다 | 수동 | none |
| POL-0078-R81 | iac | 필수: OpenTofu 명령/대상/credential/apply 승인을 확인한다 | 수동 | none |
| POL-0078-R82 | tooling | 필수: root는 registry만 선택한다 | none | none |
| POL-0078-R83 | tooling의 SonarQube | 필수: LAB `sast` profile로 `labs/sonarqube/docker-compose.yml`에서만 선택한다 | none | none |
| POL-0078-R84 | tooling | 금지: update/IaC/load 작업을 포함한다 | none | none |
| POL-0078-R85 | mlops/data-science/analytics-engineering/contract-testing/bi 기능 SQL·credential | 필수: 각 feature job이 소유한다 | none | none |
| POL-0078-R86 | crawl4ai | 필수: internal network만 사용하고 외부로는 `crawl4ai-egress`만 통과한다 | none | none |
| POL-0078-R87 | crawl4ai 소비자 | 필수: 승인된 변경으로 `crawl4ai_net`에 합류한다 | 수동 | none |
| POL-0078-R88 | n8n-sandbox runner | 필수: runner만 `privileged`를 쓴다(예외: `infra/common-optimizations.exceptions.json`/Conftest/p02 시험) | none | none |
| POL-0078-R89 | n8n-sandbox | 금지: host port/Traefik route/host Docker socket | none | none |
| POL-0078-R90 | n8n-sandbox runner | 금지: n8n 망에 합류한다 | none | none |
| POL-0078-R91 | n8n-sandbox runner | 필수: API와 `n8n_sandbox_runner_net`, 인터넷과 `n8n_sandbox_outbound_net`만 사용한다 | none | none |
| POL-0078-R92 | n8n-sandbox 기동 | 필수: secret 파일 3개가 있어야 한다 | none | none |
| POL-0078-R93 | contract-testing UI/API | 필수: host port를 `127.0.0.1`에만 게시한다 | none | none |
| POL-0078-R94 | contract-testing UI/API | 금지: route를 추가한다(heartbeat만 공개) | none | none |
| POL-0078-R95 | lakehouse 엔진 | 필수: `labs/lakehouse/docker-compose.yml` LAB에만 두고 HOME S3·catalog는 `LAB_LAKEHOUSE_*` 입력으로만 찾는다 | none | none |
| POL-0078-R96 | lakehouse 테이블 쓰기/`rewrite_data_files`/`expire_snapshots` | 필수: `run --rm spark`로 대상 table을 명시한다 | none | none |
| POL-0078-R97 | lakehouse `trino`/`flink-*` | 필수: host port를 `127.0.0.1`에만 게시한다 | none | none |
| POL-0078-R98 | lakehouse `trino`/`flink-*` | 금지: route를 추가한다 | none | none |
| POL-0078-R99 | lakehouse Flink | 필수: REST JAR 업로드를 끈다(`web.submit.enable=false`) | none | none |
| POL-0078-R100 | lakehouse Flink | 금지: HOME `kafka_net`에 합류한다 | none | none |
| POL-0078-R101 | lakehouse Flink의 Kafka 사용 | 필수: 승인된 도달 가능 endpoint를 갖는다 | 수동 | none |
| POL-0078-R102 | bi Superset LAB | 필수: gateway route 없이 `LAB_HOST_BIND_IP`의 `LAB_SUPERSET_HOST_PORT`에만 게시한다 | none | none |
| POL-0078-R103 | bi 가입 사용자 | 필수: `Gamma`(데이터 접근 없음) 권한을 갖는다 | none | none |
| POL-0078-R104 | api-mock | 필수: host port를 `127.0.0.1`에만 게시한다 | none | none |
| POL-0078-R105 | api-mock | 금지: route를 추가한다 | none | none |
| POL-0078-R106 | api-mock 컨테이너 소비자 | 필수: project default network에서 `wiremock:8080`을 사용한다 | none | none |
| POL-0078-R107 | lab-storybook | 필수: 자체 LAB network에만 연결하고 host port는 `LAB_HOST_BIND_IP`에만 게시한다 | none | none |
| POL-0078-R108 | lab-storybook | 금지: root에 include하거나 gateway route를 선언한다 | none | none |
| POL-0078-R109 | lab-storybook MCP | 필수: https resource host와 Keycloak issuer를 LAB 입력으로 받아 `/admins` bearer token만 허용한다 | none | none |
| POL-0078-R110 | api-mock load mode | 필수: root Compose와 `infra/11-quality/wiremock/wiremock.load.yml`을 같은 model로 결합해 같은 `api-mock` profile의 `wiremock` 설정을 대체한다 | none | none |
| POL-0078-R111 | LAB 선택 | 필수: root의 `--profile '*'`나 서비스 이름 지정으로 선택되지 않는다 | `tests/validation/test_lab_isolation.py` | none |
| POL-0078-R112 | LAB 기동/종료 | 필수: `python3 scripts/operations/lab.py`만 사용한다 | none | none |
| POL-0078-R113 | LAB `up` | 필수: 목적과 `LAB_MAX_LEASE_MINUTES` 이하의 lease를 요구한다 | `python3 scripts/operations/lab.py` | none |
| POL-0078-R114 | LAB `up` | 필수: rendered root/함께 선택한 LAB/실행 중 container와의 container/network/host port/쓰기 data 경로 충돌을 거부한다 | `python3 scripts/operations/lab.py` | none |
| POL-0078-R115 | LAB data root가 HOME data 경로와 겹칠 때 | 필수: 거부한다 | `python3 scripts/operations/lab.py` | none |
| POL-0078-R116 | LAB `up` 예산 검사 | 필수: 실행 중 container와 선택 LAB의 선언 reservation 합계에 [POL-0107](../15.labs/0107-lab-promotion.md#external-workload-allowance)의 외부 workload allowance를 한 번 더한 값을 `LAB_HOST_BUDGET_CPUS`/`LAB_HOST_BUDGET_MEMORY_MIB`와 비교한다 | `python3 scripts/operations/lab.py` | none |
| POL-0078-R117 | 동시 LAB 수 | 필수: `LAB_MAX_CONCURRENT`(기본 1)로 제한한다 | `python3 scripts/operations/lab.py` | none |
| POL-0078-R118 | 예산 값이 비어 있거나 숫자가 아닐 때 | 필수: 예산 값이 비어 있거나 숫자가 아니면 거부한다 | `python3 scripts/operations/lab.py` | none |
| POL-0078-R119 | render가 없는 실행 중 Compose project 또는 reservation/limit이 없는 서비스 | 필수: render가 없는 실행 중 Compose project, reservation 또는 limit이 없는 서비스는 합할 수 없으므로 거부 사유로 보고한다 | `python3 scripts/operations/lab.py` | 거부 사유 보고 |
| POL-0078-R120 | HOME 선언 한도가 host를 초과할 때 | 필수: 운영자가 overcommit을 명시한 예산을 정한다 | 수동 | none |
| POL-0078-R121 | GPU 워크로드 동시 사용(ComfyUI와 HOME Ollama는 퇴역; 재도입 시) | 필수: DCGM의 VRAM 여유를 확인한 뒤 결정한다 | 수동 | none |
| POL-0078-R122 | 절감량 발표 | 금지: 실측 없이 발표한다 | none | none |
| POL-0078-R123 | LAB `down` | 필수: 그 LAB project만 `-v` 없이 정지한다 | none | none |
| POL-0078-R124 | LAB data/volume 삭제 | 필수: ledger(`${LAB_DATA_DIR}/.ledger/<lab>.json`)에 기록된 경로만 대상으로 한다 | none | none |
| POL-0078-R125 | LAB data/volume 삭제 | 필수: 별도 승인 후 수행한다 | 수동 | none |
| POL-0078-R126 | LAB 정리 | 금지: `docker volume prune`/`system prune`을 사용한다 | none | none |
| POL-0078-R127 | 만료 lease | 필수: `lab.py reap`이 정지한다 | none | none |
| POL-0078-R128 | AI/workflow HOME 상주 | 필수: 상주 결정을 유지한다 | none | none |
| POL-0078-R129 | LAB/lakehouse·analytics 대량 작업/GPU 이미지 생성 | 필수: 위 예산 검사와 별도 승인으로 켠다 | 수동 | none |
| POL-0078-R130 | LAB 안의 exporter | 금지: HOME Prometheus가 수집한다 | `tests/validation/test_lab_isolation.py` | none |
| POL-0078-R131 | Optional service disposition 표 | 금지: 삭제 권한이나 현재 운영 성공의 정본으로 사용한다 | none | none |
| POL-0078-R132 | 소비자/소유자/보존 또는 복구 근거가 없는 행 | 필수: `UNKNOWN`으로 남긴다 | none | none |
| POL-0078-R133 | 역사 ADR 본문 | 필수: 보존한다 | none | none |
| POL-0078-R134 | 현재 선언과 목표를 읽을 때 | 필수: 2026-10-08 관찰과 구분한다 | none | none |
| POL-0078-R135 | 서비스 퇴역 | 필수: 소비자 부재를 다시 확인한 별도 변경에서 source/문서/secret을 함께 제거한다 | 수동 | none |
| POL-0078-R136 | Optional service disposition 표 | 금지: 이 표로 서비스를 삭제한다 | none | none |
| POL-0078-R137 | 독립 LAB 이동이 예정된 root 서비스(Neo4j `graph`, Pact Broker `contract-testing`, WireMock `api-mock`) | 필수: `labs/<name>/`로 옮기는 각자의 변경이 들어오기 전까지 현재 root 소속과 profile로 다룬다. 문서·거버넌스 정리 변경으로 이동을 수행하거나 완료로 기록하지 않는다 | none | none |
| POL-0078-R138 | quality 책임 구분 | 필수: `infra/11-quality`(k6, WireMock, Pact Broker, Conftest, Mailpit)는 소프트웨어 검증을, 데이터 품질 검사는 LAB `lab-lakehouse`를 담당하게 하고 두 책임을 한 profile로 합치지 않는다 | none | none |
| POL-0078-R139 | Restic `backup` | 필수: `infra/09-platform-ops/restic`의 backup orchestration으로 유지하고, 추적된 host unit source 변경 뒤 설치된 unit 갱신은 별도 승인된 운영 handoff로 한다 | 수동 | none |

`Default? = No`는 직접 service target, CLI profile, `COMPOSE_PROFILES` 활성화가
없는 기동에서는 자동 선택되지 않는다는 뜻이다. 직접 지정한 service는 profile을
켜지 않아도 실행될 수 있다. 선택 의미는 [시스템 Guide](../../01.guides/01.common/0099-system-operations.md#selection-and-readiness)를 따른다.
일반 서비스 기동도 데이터 쓰기를 유발할 수 있다. 추가 부수 효과 열은 초기화·작업·
host mount를 별도로 표시하며 실행 승인을 대신하지 않는다.
`Lifecycle = current`는 추적된 현행 selector라는 뜻이며 HOME 기본 기동·필수성·운영 준비 완료를 뜻하지 않는다. `MIGRATE`는 승인된 전환 작업에만 사용한다.

- **Required**: 정상 root와 각 LAB의 모든 서비스는 명시적 profile을 가져야 한다. 새 이름은 같은 변경에서
  표에 추가하고 마지막 소비자가 은퇴하면 표에서 제거한다. 이름 중복·누락·유령 행을
  허용하지 않는다. 필수 `depends_on` 폐포가 선택 안에서 닫혀야 한다.
- **Allowed**: 한 서비스가 여러 profile에 속할 수 있다. 선택형 대안 종속성은
  `required: false`를 쓸 수 있지만 앱의 실제 endpoint 설정과 일치해야 한다.
- **Disallowed**: 검증되지 않은 broad profile을 HOME 기동 명령으로 사용하거나,
  부수 효과가 있는 update/IaC/load-test 작업을 상시 기동하는 것. LAB 파일을
  root에서 include하거나 LAB profile을 HOME 이름 선택에 넣는 것.

###### Typed optional root overlays
<!-- core-payload-level:4 -->

선택형 overlay는 `x-hyhome-overlay: {version: 1, base: <repository-relative-path>}`로
역할을 명시한다. 이는 작성된 소스의 분류이며 이미지·권한·실행 준비 수용이 아니다.
파일 이름이나 `override` 접미사만으로 일반 Compose 검사를 면제하지 않는다.

- `version`은 정수1이며 `base`는 비어 있지 않은 저장소 상대 경로다. 절대 경로,
  경로 탈출과 symlink를 허용하지 않는다. base는 추적된 일반 파일이며 정상 root의
  include 집합에 속하고, 다른 overlay가 아닌 유효한 Compose 서비스 원본이어야 한다.
- overlay 자신은 정상 root include에 들어가지 않는다. `services`는 비어 있지 않은
  mapping이며 모든 서비스 이름이 해당 base의 서비스 집합 안에 있어야 한다.
  새 서비스 이름이나 서비스별 `profiles` 재정의는 거부한다.
- `base: docker-compose.yml`인 예외는 정상 root가 include하는 추적된 일반 서비스
  membership만 대상으로 한다. 이 root-base form은 network-only service override다.
  각 `services.<name>` mapping은 정확히 비어 있지 않은 `networks` key 하나만 가지며,
  attachment는 `network-name: {}` 형식만 허용한다. 변경된 각 서비스는 새 internal
  network 하나 이상에 연결해야 하고, 기존 root network 참조는 worker의 `dev_data_net`
  처럼 함께 둘 수 있다. image, build, privileged, command, entrypoint, volumes, ports,
  secrets, depends_on, network_mode 및 다른 runtime field는 금지한다. Compose의
  `!reset` 및 `!override` replacement/reset tag도 이 root-base form에서는 금지한다.
- 이 경우에만 overlay는 기존 root network 정의에 없는 비어 있지 않은 새 이름의
  top-level network를 `internal: true`만으로 선언할 수 있다. 모든 새 network는 위
  서비스에서 참조해야 한다. `external`, `name`, `driver`, `driver_opts`, `ipam` 또는
  다른 network 속성 및 기존 root network 정의의 수정은 허용하지 않는다. 이 예외는
  profile, root `include`, service inventory 권한을 만들지 않는다. leaf-base overlay는
  기존 runtime 및 Compose tag semantics를 그대로 따른다.
- 위의 좁은 경우 외에는 top-level network·volume·secret·config 선언, `include` 및
  독립 project 선언을 추가하지 않는다. 서비스 변경과 YAML 재사용용 `x-` extension만
  허용하며, extension이 별도 profile 또는 서비스 분류 권한을 만들지 않는다.
- 검토한 root와 overlay를 순서대로 명시한 `-f` 조합에서 기존 서비스 profile을
  상속한다. overlay만으로 기동하지 않으며, 상속 대상 서비스의 Guide와 inventory
  행을 중복 생성하지 않는다. 실제 조합의 선택·렌더링 검증은 별도로 수행한다.
- marker의 형식·버전·base·서비스 경계가 잘못되면 fail-closed로 보고한다.
  유효하지 않은 marker를 선택형 면제로 처리하거나 단순히 무시하지 않는다.

이 계약은 일반 root/LAB 서비스의 명시적 profile 의무를 유지한다. Overlay 분류
성공만으로 공급자 이미지, 설치 dependency, DB/S3 grant, private 파일 전달이나
DEV/HOME 실행·복구가 검증된 것은 아니다.

###### HOME activation
<!-- core-payload-level:4 -->

| Named selection | Profiles | Forbidden categories |
| --- | --- | --- |
| HOME | `core`, `mng`, `ai`, `workflow`, `n8n-sandbox`, `searxng`, `obs-core`, `obs-host`, `availability`, `logs`, `alerting`, `storage`, `tracing`, `profiling`, `obs-gpu`, `registry` | `automation`, `lifecycle`, `topology` |

`dev-data`는 `dev`·`local`에 포함되지 않는다. 현재 선택은 위 HOME 행과 소유자가 승인한
exact profile을 따르며, 과거에 관측된 profile 조합은 현재 activation 권한이 아니다.

HOME selector 계획은 `--dev-data-expected on`일 때만 위 profile에 `dev-data`를
더한다. 이 값은 root `.env`의 `PROMETHEUS_DEV_DATA_EXPECTED`와 같아야 하며, 다르면
Prometheus 시작 스크립트가 거부한다. `off`이면 HOME 행 그대로이고 DEV 저장소는
선택하지 않는다. 2026-11-09 소유자가 DEV 데이터를 상시 운영하는 HOME에서
selector 기동이 가능하도록 이 선택을 승인했다.

HOME은 위 profile의 이름 있는 선택이며 새 Compose profile이 아니다. 이 선택은 HOME
후보 선택이다. 사용자가 AI와 workflow 상시 필요를 확인했으므로 관리 DB·공유
broker·영속 저장소·관측 종속성을 함께 유지한다. `core`만으로 HOME 앱이 충족되지는
않는다. SPEC-0182 W6(2026-09-25)에서 소유자가 HOME 설정이 이미 전송·수집하는
`tracing`(Tempo), `profiling`(Pyroscope), `obs-gpu`(DCGM exporter)와 기본 사용할
`registry`를 HOME에 추가했다. 그 밖의 새 HOME profile은 추가하지 않는다. OpenBao bootstrap/unseal/Agent 인증,
DB 초기화, 실제 자원 측정 및 backup/restore는 별도 준비 조건이다. config 성공은
무인 재기동이나 live readiness를 증명하지 않는다.

###### HOME Compose overlay 등록부와 적용 규칙
<!-- core-payload-level:4 -->

이 절이 overlay 적용 규칙의 유일한 소유자다. 다른 문서는 이 절을 링크하고 규칙을
다시 쓰지 않는다. 절차는
[RUN-0098](../../03.runbooks/01.common/0098-cold-start-and-reboot.md#overlay-적용-점검-절차)이 소유한다.

- 어떤 overlay도 root `.env`의 `COMPOSE_FILE`로 적용하지 않는다. HOME의 `COMPOSE_FILE`은
  `docker-compose.yml` 하나이거나 미설정이다. 소유자는 평문 `docker compose`를 쓰므로
  HOME에서 항상 실행돼야 하는 변경은 overlay가 아니라 base Compose 파일에 둔다.
- 유지보수·롤백처럼 일시적인 overlay는 파일로 남기고, 해당 Runbook 절차 안에서
  명시적 `-f docker-compose.yml -f <overlay>`로만 적용한다. 절차가 끝나면 base만으로
  서비스를 다시 만든다. 실행 프로세스의 `COMPOSE_FILE` 환경 변수는 적용 근거가 아니다.
- 선택기(`scripts/lib/ops/compose_start.py`)는 `.env`의 `COMPOSE_FILE`이
  `docker-compose.yml` 외의 값이면 값을 출력하지 않고 `compose_file_overlay_forbidden`으로
  fail-closed 거부한다.
- 등록부의 기계 판독 원본은 `infra/compose-overlays.json`이다. `x-hyhome-overlay`
  marker를 가진 추적 파일은 모두 이 표와 JSON에 한 변경으로 함께 등록한다.
  `tests/validation/test_compose_overlay_register.py`가 marker 파일·JSON·이 표의 불일치를
  실패로 보고한다.
- 필수 입력은 이름만 쓰며 값은 문서·로그·`.env.example`에 쓰지 않는다. 입력은 overlay를
  적용하기 전에 준비한다.
- HOME 상시 변경이던 n8n Valkey ACL(`mng-valkey`), Opsflow manifest-pipeline의 Airflow 코드 mount·Worker 망과
  `OPSFLOW_SECRET_DIR` mount, Opsflow manifest-outbox notifier의 n8n Worker(`opsflow_notifier_db_net`,
  `opsflow_capture_net`)·dev-pg(`opsflow_notifier_db_net`)·Mailpit(`opsflow_capture_net`) 망과 내부
  `opsflow_notifier_db_net`·`opsflow_capture_net` 선언은 base 파일로 합쳤고 overlay 파일은 없다.
  n8n Worker는 `dev_data_net`에 붙지 않는다.
- 선택형 서비스 확장의 형식은 위 [Typed optional root overlays](#typed-optional-root-overlays)가 정한다.

| Overlay | Base | 목적 | 필수 입력(이름만) | 적용 방식 | 소유 문서 |
| --- | --- | --- | --- | --- | --- |
| `infra/01-gateway/traefik/compose.window-ca.override.yml` | `infra/01-gateway/traefik/docker-compose.yml` | Traefik owner-window CA mount | 없음 | 명시적 `-f`, owner window 한정 | [RUN-0105](../../03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md) |

###### Companion, exclusion and side effects
<!-- core-payload-level:4 -->

Producer의 모든 profile은 기존 Exporter와 필요한 monitor provision job을 함께
선택한다. 선택 범위가 늘어난 `core`·`local`·기능 profile도 monitor Secret과
provisioning 권한을 먼저 준비한다. 아래 직접 Target 목록은 같은 profile의 다른
서비스가 자동 시작된다고 가정하지 않는다. 실제 기동은 해당 Runbook의 승인·
readiness·백업 조건을 확인한 뒤에만 `up -d <목록>`으로 수행한다. Producer에서
Exporter로 역방향 `depends_on`을 추가하지 않는다. 이 조건은 `depends_on`으로
암묵적으로 기동하는 Producer에도 적용한다. 예를 들어 `mng-pg-init`이나
`kafbat-ui`만 Target한 의존성 closure에는 Exporter가 빠지므로 해당 Producer의
아래 companion 목록을 target 합집합에 포함한다. 이 계약은 임의 Docker CLI 명령을
가로채는 장치가 아니며 bare Producer 기동 자체를 Compose 오류라고 주장하지 않는다.
관측 선택을 HOME 전체와 맞추려면 `--target`이 아니라 `--selection HOME`으로 계획한다.

| Producer | Explicit targets |
| --- | --- |
| `mng-pg` | `mng-pg mng-pg-monitor-provision mng-pg-exporter` |
| `mng-valkey` | `mng-valkey mng-valkey-exporter` |
| `dev-pg` | `dev-pg dev-pg-monitor-provision dev-pg-exporter` |
| `dev-valkey` | `dev-valkey dev-valkey-exporter` |
| `kafka-1` | `kafka-1 kafka-exporter` |
| `airflow-apiserver` | `airflow-apiserver airflow-scheduler airflow-dag-processor airflow-triggerer airflow-worker airflow-statsd-exporter` |
| `airflow-scheduler` | `airflow-scheduler airflow-statsd-exporter` |
| `airflow-triggerer` | `airflow-triggerer airflow-statsd-exporter` |
| `airflow-dag-processor` | `airflow-dag-processor airflow-statsd-exporter` |

Airflow, n8n, OAuth2 Proxy는 공유 `mng-valkey`를 쓰며 앱별 전용 Valkey와 Exporter는
없다(ADR-0062 결정 10). n8n 내장 metrics와 Kafka JMX Agent는 별도 Exporter를 중복
생성할 이유가 아니다. `up=1`은 scrape 성공만 뜻하고 `redis_up`/`pg_up`·업무 실행·
Grafana query와 선택 profile의 예상 상태는 별도로 확인한다.

| Selection | Constraint |
| --- | --- |
| lab-kafka | `labs/kafka-cluster/docker-compose.yml`의 별도 project·cluster ID·data directory가 필요하다. 3 broker, replication factor 3, `min.insync.replicas=2`로 같은 host의 broker 하나 손실을 견디지만 host HA가 아니다. HOME `kafka-1`은 replication factor 1의 단일 broker이며 장애 내성이 없다 |
| lab-locust | `labs/locust/docker-compose.yml`의 별도 project·network·scenario/result volume을 사용하며 root `testing` profile에 포함되지 않음 |
| dependency-update | Renovate 전용 작업; tooling/HOME의 암묵적 기동 대상이 아님 |
| testing | root는 k6 버전만 확인; 격리 runner의 부하·샘플 데이터 생성은 대상과 실행량을 별도 승인 |
| iac | OpenTofu 명령·대상·credential·apply 승인 확인 |
| tooling | root는 registry만 선택; SonarQube는 LAB `sast` profile로 `labs/sonarqube/docker-compose.yml`에서만 선택; update/IaC/load 작업 제외 |
| mlops / data-science / analytics-engineering / contract-testing / bi | 도구 metadata는 `mng-pg`·`mng-pg-init`을 사용한다. dbt 업무 원천은 `dev-pg`·`dev-platform-provision`을 요구한다. dbt·Superset LAB은 HOME network에 합류하지 않으므로 같은 profile 이름의 root 선택은 그 DB를 LAB에 도달 가능하게 만들지 않는다. 기능 SQL·credential은 각 feature job 소유이며 기본 `mng-pg-init`은 그 secret을 읽지 않는다 |
| obs-gpu | GPU·driver·Container Toolkit 없는 host에서는 기동 실패; 선택해도 수집 성공을 증명하지 않음 |
| crawl4ai | internal network만 사용하고 외부로는 `crawl4ai-egress`만 통과; 소비자는 승인된 변경으로 `crawl4ai_net`에 합류 |
| n8n-sandbox | runner만 `privileged`(예외: `infra/common-optimizations.exceptions.json`, Conftest, p02 시험); host port·Traefik route·host Docker socket 없음; runner는 n8n 망에 합류하지 않고 API와 `n8n_sandbox_runner_net`, 인터넷과 `n8n_sandbox_outbound_net`만 사용; secret 파일 3개가 있어야 기동 |
| contract-testing | UI·API는 plain HTTP basic auth이므로 host port는 `127.0.0.1`에만 게시하고 route를 추가하지 않음; heartbeat만 공개 |
| lakehouse | 엔진은 `labs/lakehouse/docker-compose.yml` LAB에만 있고 HOME S3·catalog는 `LAB_LAKEHOUSE_*` 입력으로만 찾는다. `spark`는 one-shot 작업이며 `up`은 namespace 조회만 수행; 테이블 쓰기·`rewrite_data_files`·`expire_snapshots`는 `run --rm spark`로 대상 table을 명시. `trino`는 인증 없는 HTTP API이므로 host port는 `127.0.0.1`에만 게시하고 route를 추가하지 않음. `flink-*`도 같으며 REST JAR 업로드는 끔(`web.submit.enable=false`); Flink는 HOME `kafka_net`에 합류하지 않으며 Kafka에는 승인된 도달 가능 endpoint가 필요. `great-expectations`는 one-shot이며 기본 명령은 suite 목록만 출력 |
| bi | Superset LAB은 gateway route 없이 `LAB_HOST_BIND_IP`의 `LAB_SUPERSET_HOST_PORT`에만 게시; native OIDC redirect의 LAB origin 등록은 미결정; 가입 사용자는 `Gamma`(데이터 접근 없음) |
| api-mock | 인증 없는 admin API가 있으므로 host port는 `127.0.0.1`에만 게시하고 route를 추가하지 않음; 컨테이너 소비자는 project default network에서 `wiremock:8080` 사용 |
| lab-storybook | 독립 LAB의 자체 network만 사용하고 host port는 `LAB_HOST_BIND_IP`에만 게시; gateway route와 HOME network 없음. 원격 문서 MCP는 https resource host·Keycloak issuer·CA 파일을 LAB 입력으로 받고 자기 URL을 audience로 가진 `/admins` bearer token만 받음. 원격 클라이언트용 HTTPS 앞단은 운영자가 따로 둠. 2026-12-10 HOME에서 이전(SPEC-0276 TSK-0054) |
| api-mock load mode | root Compose와 `infra/11-quality/wiremock/wiremock.load.yml`을 같은 model로 결합해 같은 `api-mock` profile의 `wiremock` 설정을 대체; host port와 request journal이 없으며 mock performance만 판정 |

###### LAB lifecycle and budget
<!-- core-payload-level:4 -->

- profile은 서비스 선택일 뿐 보안 경계가 아니다. 정상 root에서 서비스 이름을 직접
  지정하면 profile과 무관하게 그 서비스가 선택된다. LAB은 root에 없으므로 root의
  `--profile '*'`나 서비스 이름 지정으로 선택되지 않으며 `tests/validation/test_lab_isolation.py`가
  이를 검사한다. 같은 host의 LAB은 network와 data를 분리할 뿐 host 장애 내성은 없다.
- LAB 기동·종료는 `python3 scripts/operations/lab.py`만 사용한다. `up`은 목적과
  `LAB_MAX_LEASE_MINUTES` 이하의 lease를 요구하고, 실행 전 rendered root, 함께 선택한
  LAB, 실행 중 container와의 container·network·host port·쓰기 data 경로 충돌을 거부한다.
  LAB data root가 HOME data 경로와 겹쳐도 거부한다.
- 예산은 실행 중 container와 선택 LAB의 선언 reservation(`deploy.resources.reservations`) 합계에
  [POL-0107](../15.labs/0107-lab-promotion.md#external-workload-allowance)의 외부 workload
  allowance를 한 번 더한 값을 `LAB_HOST_BUDGET_CPUS`·`LAB_HOST_BUDGET_MEMORY_MIB`와 비교하고, 동시
  LAB 수를 `LAB_MAX_CONCURRENT`(기본 1)로 제한한다. 값이 비어 있거나 숫자가 아니면 거부한다.
  render가 없는 실행 중 Compose project, reservation 또는 limit이 없는 서비스는 합할 수 없어
  거부 사유로 보고한다. reservation은 측정 전에는 limit과 같으며 실측이 아니다. 2026-10-08 HOME은
  선언 한도만으로 host(12 CPU, 31 GiB)를 초과했으므로 운영자는 overcommit을 명시한 예산을
  정한다. GPU는 선언 한도에 없으므로 GPU 워크로드 동시 사용(ComfyUI와 HOME Ollama는 퇴역했고 재도입 시에만 해당)은
  DCGM의 VRAM 여유를 확인한 뒤 결정한다. 실측 없이 절감량을 발표하지 않는다.
- `down`은 그 LAB project만 `-v` 없이 정지한다. LAB data와 volume 삭제는 ledger
  (`${LAB_DATA_DIR}/.ledger/<lab>.json`)에 기록된 경로만 대상으로 별도 승인 후 수행하며
  `docker volume prune`·`system prune`은 사용하지 않는다. 만료 lease는 `lab.py reap`이
  정지한다.
- AI·workflow HOME 상주 결정은 유지한다. LAB, lakehouse·analytics 대량 작업, GPU 이미지
  생성은 위 예산 검사와 별도 승인으로 켠다.

###### Optional service disposition
<!-- core-payload-level:4 -->

###### Current-source reconciliation (P09, 2026-11-03)
<!-- core-payload-level:5 -->

이 표는 현재 공개 Compose와 당시 host 관찰을 함께 읽는 운영 안내이며, 삭제 권한이나
현재 운영 성공의 정본이 아니다. P09는 15개 역할 비교에서 현재 source와 named consumer를
확인할 수 있는 행만 채택 근거로 사용하고, 소비자·소유자·보존 또는 복구 근거가 없는 행은
`UNKNOWN`으로 남긴다. 역사 ADR 본문은 보존한다. 특히 ADR-0005의 RabbitMQ, ADR-0006의
MinIO 및 ADR-0010의 MailHog 표기는 당시 결정 문맥이며, 현행 source의 Kafka/SeaweedFS/Mailpit
선택을 대체하거나 현재 설치·전이 의존성 부재를 증명하지 않는다.

2026-10-08 host 관찰은 `docker ps`의 `hy-home-infra` 서비스 목록이며 이후 상태를
보장하지 않는다. "미실행"은 그 시점 관찰이다. 비용은 `.env.example`로 렌더링한 root의
선언 상한(CPU 합계 / 메모리 MiB 합계)이며 측정값이 아니다. 보존 데이터는 그 그룹의
named volume 또는 bind 경로이고, 퇴역 시 함께 다룰 상태다.

[POL-0107](../15.labs/0107-lab-promotion.md)이 소유하는 HOME·LAB 구분에 따른
독립 LAB 이동은 서비스마다 따로 한다. ComfyUI는 ADR-0064로 HOME에서 퇴역했다. Terrakube는 2026-11-26에
LAB `lab-terrakube`로, Open Notebook과 SurrealDB는 2026-12-05에 LAB `lab-open-notebook`으로 이전했고
단일 OpenSearch는 같은 날 퇴역했다(SPEC-0276 TSK-0039). Storybook과 문서 MCP는 2026-12-10에 LAB `lab-storybook`으로 이전했다(SPEC-0276 TSK-0054). Neo4j, Pact Broker, WireMock은 이동 전까지 각 루트 profile에 남는다.
현재 선언과 목표를 읽을 때 2026-10-08 관찰과 구분한다.

| Service group | Role | Consumer | 비용(CPU / MiB) | 보존 데이터 | Decision | 퇴역 조건 | Host 2026-10-08 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Traefik | 기본 ingress·TLS·ForwardAuth | 모든 routed UI | 1 / 512 | 없음(설정은 Git) | HOME 유지 | 대체하지 않음 | 실행 |
| Loki | HOME 로그 저장·Grafana 조회 | Alloy, Grafana | 2 / 2048 | `loki-data` | HOME 유지 | 로그 수집을 다른 backend로 옮길 때 | 실행 |
| Dozzle | 실시간 container 로그 UI | 운영자 | 1 / 512 | `dozzle-data` | OPTIONAL `admin`; 상주는 소유자 선택 | Grafana Loki 조회로 충분해질 때 | 실행 |
| OpenSearch (single) | 전문 검색·분석 실험 | 이름 있는 소비자 없음 | 3 / 2560 | `opensearch-data`, `opensearch-dashboards-data` | 2026-12-05 HOME 퇴역(SPEC-0276 TSK-0039); 다중 노드 검색 실험은 독립 LAB `opensearch-cluster`에 유지 | 완료. HOME 데이터는 소유자가 정할 때까지 지우지 않음 | 미실행 |
| Airflow | 예약 batch·backfill DAG | DAG; Flower는 opt-in `airflow-flower` | 10 / 9472 | `airflow-dags`·`-config`·`-plugins`·`-logs` | HOME 유지 | 예약 DAG가 없어질 때 | 실행 |
| n8n | 외부 이벤트·webhook·알림 | workflow | 5 / 4608 | `n8n-data`, task runner volume | HOME 유지 | 이벤트 workflow가 없어질 때 | 실행 |
| Mailpit | 개발 SMTP 캡처 | 앱 메일 시험 | 1 / 512 | `mailpit-data` | DEV on-demand | 메일 시험이 없을 때 | 미실행 |
| Stalwart | 실제 메일 서버 | 이름 있는 소비자 없음 | 1.5 / 768 | `stalwart-data`(SPEC-0262 이후 `${LAB_DATA_DIR}/stalwart/data`) | 2026-11-04 LAB `labs/stalwart/docker-compose.yml`로 이전 | 메일 수신 계획이 없으면 퇴역 검토 | 미실행 |
| Kafka `kafka-1`, kafbat UI | 단일 broker 메시징 | kafbat | 개정 전 7 / 5632에서 Schema Registry·Connect 제외 | `kafka-1-data` | OPTIONAL `messaging`; Schema Registry·Connect는 LAB `labs/kafka-cluster`(ADR-0062 개정 2026-11-10) | 메시징 소비자가 없어질 때 | 실행 |
| Spark, Flink, Trino, Great Expectations | lakehouse batch·stream·query·검증 | lakehouse 작업 | 8 / 7936 | `flink-checkpoints`(SPEC-0262 이후 `${LAB_DATA_DIR}/lakehouse/flink/checkpoints`); 데이터는 object store | 2026-11-04 LAB `labs/lakehouse/docker-compose.yml`로 이전; one-shot·예산 검사 | 기능·학습 시나리오가 없을 때 선택하지 않음 | 미실행 |
| Superset | BI | 운영자 | 2.5 / 1792 | MNG PostgreSQL DB | 2026-11-04 LAB `labs/superset/docker-compose.yml`로 이전 | 대시보드 소비자가 없을 때 | 미실행 |
| Open WebUI | 채팅·RAG UI | 사용자 1명, 마지막 활동 2026-10-26 | 2 / 2048 | `open-webui`(이전 후 `${LAB_DATA_DIR}/open-webui/data`) | 2026-11-10 LAB `labs/open-webui/docker-compose.yml`로 이전; HOME 컨테이너·volume 퇴역은 별도 승인 | 채팅 실험 수요가 없을 때 | 실행 |
| Neo4j | graph | 이름 있는 소비자 없음 | 1 / 512 | `neo4j-data` | 현재 루트의 선택형 `graph`; 독립 LAB 이동 예정 | 별도 이동 작업에서 상태와 소비자를 확인 | 미실행 |
| RedisInsight | Valkey UI | 운영자 | 1 / 512 | `redisinsight-data`(연결 정의) | OPTIONAL `admin` | Valkey 조회 수요가 없을 때 | 실행 |
| Terrakube | IaC server | 운영자 | 5 / 3584 | LAB `terrakube-pg`와 `${LAB_DATA_DIR}/terrakube/state`(이전 전 HOME DB는 빈 상태) | 2026-11-26 LAB `labs/terrakube/docker-compose.yml`로 이전; HOME role·DB·bucket 런타임 정리는 별도 승인 단계 | IaC 협업 실험 수요가 없을 때 | 미실행 |
| JupyterLab, MLflow | data science·실험 추적 | MLflow는 JupyterLab | 3.5 / 3328 | MNG PostgreSQL DB, object store artifact | MLflow OPTIONAL; JupyterLab은 2026-11-04 LAB `labs/jupyterlab/docker-compose.yml`로 이전 | 실험 추적 수요가 없을 때 | 미실행 |
| Open Notebook, SurrealDB | notebook | 이름 있는 소비자 없음 | 1.5 / 768 | `open-notebook-data`, `surrealdb-data` | 2026-12-05 LAB `labs/open-notebook`으로 이전(SPEC-0276 TSK-0039) | 완료. HOME 데이터는 소유자가 정할 때까지 지우지 않음 | 미실행 |
| Crawl4AI | crawling API | 없음 | 2 / 4096 | 없음 | OPTIONAL; 소비자가 생기지 않으면 퇴역 검토 | 다음 검토까지 소비자가 없을 때 | 미실행 |
| Pact Broker, SonarQube | contract·SAST | 이름 있는 소비자 없음 | 3.5 / 2816 | `sonarqube-*` volume, MNG PostgreSQL DB | Pact Broker는 현재 루트의 선택형 `contract-testing`으로 독립 LAB 이동 예정; SonarQube는 2026-11-04 LAB `labs/sonarqube/docker-compose.yml`로 이전 | Pact Broker 이동 작업에서 상태와 소비자를 확인; SAST 소비자가 없으면 SonarQube LAB 미선택 | 미실행 |
| n8n-sandbox(`n8n-sandbox-api`, `n8n-sandbox-certs`, `n8n-sandbox-runner-1`) | n8n Assistant code sandbox; runner는 privileged Docker-in-Docker | n8n main만 `n8n_sandbox_net`으로 접근; host port·route 없음 | UNKNOWN | 없음(stateless) | HOME: 2026-11-25 소유자 결정으로 `n8n-sandbox`를 HOME 선택에 포함([HOME activation](#home-activation)). m0021: privileged runner는 소유자가 Docker-in-Docker 결정(2026-11-09)을 유지하는 동안만 두고 2027-05-09까지 검토(SPEC-0212 TSK-0041) | sandbox를 없앨 때 API·certificate job과 함께 제거 | UNKNOWN |
| Firecrawl(8개 서비스: `firecrawl-api`, `firecrawl-gate`, `firecrawl-egress`, `firecrawl-metrics-proxy`, `firecrawl-playwright`, `firecrawl-rabbitmq`, `firecrawl-redis`, `firecrawl-nuq-postgres`) | Q04/Q10 2단계 검색과 웹 수집 | `firecrawl-gate`를 거친 consumer별 접근(Q07) | UNKNOWN | 전용 NuQ PostgreSQL과 전용 Redis(`mng-db`·`mng-valkey`가 아님) | keep, OPTIONAL `firecrawl`; 공용 web egress는 `firecrawl-egress`뿐이고 consumer 앞에는 gate가 있다(SPEC-0276 TSK-0034) | UNKNOWN | UNKNOWN |
| Pushgateway | batch metric 전달 | 이름 있는 현재 workload 미확인 | UNKNOWN | UNKNOWN | on-demand OPTIONAL `batch-metrics`/`obs` 유지 | 소비자와 격리 복구 근거 없이 승격·제거하지 않음 | UNKNOWN |
| dev-data(`dev-pg`, `dev-valkey`; provisioner `dev-pg-monitor-provision`, `dev-pg-windows-reader-provision`, `dev-platform-provision`, `dev-perf-provision`; exporter `dev-pg-exporter`, `dev-valkey-exporter`) | 개발용 TimescaleDB·Valkey engine, one-shot provisioning, 최소 권한 metric exporter | 외부 project traffic 미확인 | UNKNOWN | UNKNOWN | DEV opt-in(`dev-data`와 관련 profile). m0021은 source 계약을 더한 변경 범위에서 HOME 활성화·credential 발급·data 이전이 없었다고 적는다. 현재 HOME 활성화는 [HOME activation](#home-activation)의 `--dev-data-expected on` 규칙을 따른다. project별 provisioning은 이후 승인된 manifest가 필요하고 project writer/reader/verdict LOGIN과 live traffic은 별도 승인이 필요하다 | UNKNOWN | UNKNOWN |
| backup job(`restic`, `restic-offsite`, `backup-sqlite-export`) | host timer backup, Cloudflare R2 offsite copy(ADR-0041), Grafana·Gatus SQLite export | `hyhome-backup.timer` | UNKNOWN | Restic repository | on-demand `backup` profile; host timer와 명시적 명령만 실행하며 HOME에 넣지 않음 | UNKNOWN | UNKNOWN |
| DEV 도구 job(`k6`, `opentofu`, `renovate`; `conftest`) | 부하 시험 script, 운영자 실행 IaC, dependency 유지보수; Conftest는 container baseline 검사 | 실행할 때의 운영자 | UNKNOWN | UNKNOWN | k6·OpenTofu·Renovate는 on-demand DEV이며 HOME에 넣지 않음. Conftest는 on-demand OPTIONAL `policy-check`(소유자 요청 2026-09-23) | 저장소/CI 소비자와 선언된 data가 없거나 처리되었음을 증명할 때 | UNKNOWN |
| blog-ingestion | Blog-data ingestion Gateway | `n8n-worker`, Traefik exact-path export·attestation route | UNKNOWN | UNKNOWN | opt-in OPTIONAL `blog-ingestion`; image build·시작·credential·route는 각각 별도 승인(RUN-0053) | UNKNOWN | UNKNOWN |
| crawl4ai-gate | Crawl4AI 앞의 consumer별 bearer gate | Traefik `crawl4ai-api` route(`POST /crawl`만) | UNKNOWN | UNKNOWN | keep: crawler로 들어가는 유일한 Traefik 진입점(Q07, SPEC-0276 TSK-0032) | UNKNOWN | UNKNOWN |
| WireMock | HTTP stub | 이름 있는 소비자 없음 | UNKNOWN | UNKNOWN | m0021: on-demand OPTIONAL `api-mock`(SPEC-0180 S10); admin API는 loopback 전용이고 승격에는 이름 있는 consumer가 필요. 이 정책: 독립 LAB 이동 예정(R137) | UNKNOWN | UNKNOWN |
| 독립 `labs/*/docker-compose.yml` | HA·replica·backend·부하 실습 | 실습 목적별 | LAB별 렌더 | `LAB_DATA_DIR` 아래 LAB별 경로 | LAB; `lab.py`로만 실행 | 실습 목적이 없어지면 해당 LAB 퇴역 | `hy-home-lab-*` project 없음 |

LAB 안의 exporter(`pg-*-exporter`, `valkey-cluster-exporter`, `lab-kafka-exporter`)는 LAB
내부 network에만 있으며 HOME Prometheus가 수집하지 않는다(`test_lab_isolation`). 실습 중
`docker exec`로 직접 조회하는 용도다. 소비자도 실행 가능한 image도 없던 MongoDB LAB
exporter는 퇴역했다(SPEC-0215).

n8n-sandbox부터 WireMock까지의 행은 2026-12-15 소유자 결정에 따라 퇴역하는 research member m0021(local Docker service consolidation)의 current-service inventory Disposition 칸을 요약하고 이 정책에 이미 있는 profile 사실을 더한 것이며 새 결정이 아니다. 비용과 2026-10-08 host 관찰은 그 문서에 없어 `UNKNOWN`이다.

이 표는 서비스를 삭제하지 않는다. 퇴역은 소비자 부재를 다시 확인한 별도 변경에서
source·문서·secret을 함께 제거한다.

Neo4j, Pact Broker, WireMock의 LAB 이동은 예정 의무이며 현재 상태가 아니다. 각 이동은 `labs/<name>/`에
들어오는 자기 변경으로만 끝나고, 그 전까지는 root include와 위 profile이 정본이다. 이동 뒤에도 HOME에
남은 데이터의 보존·삭제는 소유자 결정 전까지 지우지 않는다. quality 책임은 나눈다:
`infra/11-quality`는 소프트웨어 검증(k6, WireMock, Pact Broker, Conftest, Mailpit)을, 데이터 품질 검사는
LAB `lab-lakehouse`를 맡는다. Restic은 `infra/09-platform-ops/restic`의 backup orchestration이며, 추적된
host unit source를 바꿔도 설치된 unit 갱신은 별도 승인된 운영 handoff다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

정상 root profile은 같은 daemon, network, disk, GPU를 공유할 수 있다. 여러
노드는 물리
고가용성을 증명하지 않는다. 알려진 조합 제약을 숨기기 위해 검증을 우회하지
않으며 승인된 예외는 이유·범위·복구·종료 조건을 current Task에 기록한다.

###### Approval and Review
<!-- core-payload-level:4 -->

- **Cadence**: profile 또는 서비스 선언을 변경할 때.
- **Trigger**: 서비스 추가·은퇴, topology·host port·작업 부수 효과 변경.

#### Enforcement

##### Mechanisms

```bash
bash scripts/validation/validate-docker-compose.sh
python3 scripts/validation/check-operations-catalog.py
```

첫 명령은 정상 root의 profile 렌더링과 port 중복을 검사한다. 각 LAB은
`python3 scripts/operations/lab.py check <topology>`로 별도 검증한다. controller는
비공개 `labs/.env`를 기본 입력으로 사용한다. `labs/.env.example`은 빈 required 값을
포함할 수 있는 문서 예시이므로 실행 가능한 render 입력으로 취급하지 않는다. 자동화가
public synthetic env를 쓰면 `--env-file <prepared-public-env>`와 HOME에 겹치지 않는
임시 `LAB_DATA_DIR` 및 필요한 공개 입력·read-only fixture를 함께 준비하고 종료 후
정리한다.
실행 전 LAB 전용 변수와 secret 참조는 `labs/.env.example`, LAB별 README 및
`secrets/labs/` 계약을 확인한다. 두 번째는 정상
root에 포함된 infra Compose와 독립 LAB Compose의 profile 이름·서비스 표 일치,
category/purpose, 중복 행, root include 배제, 명시적 서비스 profile, HOME 안전
category와 필수 dependency 폐포를 검사한다.
숫자 Services 열을 추가한다면 실제 선언 수와 일치해야 한다. 은퇴한 snapshot은
검증 입력이 아니다. 첫 명령의 기본 모드는 HOME 조합도 함께 렌더링하여 profile
사이에만 나타나는 host port 충돌을 같은 검사로 확인한다.

검사에 앞서 [RUN-0086](../../03.runbooks/10.platform-and-backup/0086-dependency-version-management.md#static-configuration-validation)의
임시 입력 생성·private 읽기 경계를 확인한다. `HYHOME_COMPOSE_PROFILES` override는
기본 every-profile/HOME 검사를 지정 합집합 하나로 바꾸므로 실제 범위를 기록한다.
선택 closure 성공은 optional dependency의 앱 endpoint나 provisioning 완료를
보장하지 않는다. 예를 들어 Grafana DB provisioning 선택과 실제 앱 사용 준비는
[Grafana Guide](../../01.guides/07.observability/0041-grafana.md)에서 확인한다.

##### Limits

이 정책은 아래 규칙에 대해 명명된 자동 검사를 연결하지 않거나 수동 검토에 맡긴다.

- profile 선택: 명명된 검사 없음 R1~R3, R5, R6, R9~R12, R15 (`POL-0078-` 접두)
- overlay 형식: 명명된 검사 없음 R16~R23 (`POL-0078-` 접두)
- root-base overlay: 명명된 검사 없음 R24~R37 (`POL-0078-` 접두)
- overlay 적용: 명명된 검사 없음 R38~R43 (`POL-0078-` 접두)
- HOME activation: 명명된 검사 없음 R44~R46, R48~R52 (`POL-0078-` 접두)
- overlay 등록부: 명명된 검사 없음 R53, R56~R59, R63~R65 (`POL-0078-` 접두)
- Producer companion: 명명된 검사 없음 R66, R67, R69~R74; 수동 검토 R68 (`POL-0078-` 접두)
- 선택 제약: 명명된 검사 없음 R75~R79, R82~R86, R88~R100, R102~R110; 수동 검토 R80, R81, R87, R101 (`POL-0078-` 접두)
- LAB 수명/예산: 명명된 검사 없음 R112, R122~R124, R126~R128; 수동 검토 R120, R121, R125, R129 (`POL-0078-` 접두)
- 서비스 disposition: 명명된 검사 없음 R131~R134, R136; 수동 검토 R135 (`POL-0078-` 접두)
- 예정 이동·책임 구분: 명명된 검사 없음 R137, R138; 수동 검토 R139 (`POL-0078-` 접두)
- 선택 closure 성공은 optional dependency의 앱 endpoint나 provisioning 완료를 보장하지 않고 config 성공은 무인 재기동이나 live readiness를 증명하지 않는다.
- Overlay 분류 성공만으로 공급자 이미지/설치 dependency/DB/S3 grant/private 파일 전달/DEV·HOME 실행·복구가 검증되지는 않는다.
- 2026-10-08 host 관찰과 비용은 그 시점 값이며 현재 상태를 보장하지 않는다.

#### Ownership

##### Owner

- **Owner**: @buenhyden. Infra/DevOps 역할은 책임 설명이다.

##### Review Triggers

- [Infrastructure optimization governance](0006-infrastructure-optimization-governance.md)
- [Developer environment](../../01.guides/10.platform-and-backup/0002-developer-environment.md)

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
