---
title: "Compose Network Membership Usage Guide"
version: "2.2.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0077"
parent_ids:
- "POL-0077"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Compose Network Membership Usage Guide

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the guide payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose

##### Audience

개발자, 운영자, AI Agent가 Compose 서비스의 Docker network 소속과 고정 주소 사용을 정할 때 읽는다.

##### Outcome

이 가이드는 Compose 서비스의 Docker network 소속과 고정 주소 사용 기준을 설명한다.

대상 독자는 개발자, 운영자, AI Agent다. 목표는 실제 호출 흐름에 맞는 network를 고르고
불필요한 고정 주소를 만들지 않는 것이다.

###### Boundaries
<!-- core-payload-level:4 -->

- 상위 Policy: [POL-0077](../../02.policies/02.gateway-and-networking/0077-ip-address-management.md)
- 같은 주제: [Policy](../../02.policies/02.gateway-and-networking/0077-ip-address-management.md), [Runbook](../../03.runbooks/02.gateway-and-networking/0077-ip-address-management.md)

- [Operations index](../../README.md)
- [hy-home.k8s 통합](../10.platform-and-backup/0096-k8s-integration.md)
- 이 문서는 SPEC-0267 secondary-listener hardening 결과를 담고 있다. 해당 패키지는 retire되었고 본문은 version history에 있다.

#### Prerequisites

##### Environment

구조적 할당은 [POL-0077](../../02.policies/02.gateway-and-networking/0077-ip-address-management.md),
선언은 [루트 Compose](../../../../docker-compose.yml)와 해당 service fragment가
소유한다. 서비스가 여러 network를 공유해도 개별 인증·권한 검증을 대신하지 않는다.

##### Authority

공개 선언은 쓰기·runtime 권한이 없어도 읽을 수 있지만 변경·조회에는 별도 승인이 필요하다. 승인된 접근 범위는 Actions의 흔한 함정과 RUN-0077을 따른다.

#### Procedure

##### Steps

###### Actions
<!-- core-payload-level:4 -->

정상 사용 절차는 아래 항목에 정리한다.

###### Flow and membership
<!-- core-payload-level:4 -->

Traefik이 route하는 backend 중 자체 인증이 있는 것은 `edge_net`, `sso-auth`만으로 보호되는 것은
Traefik만 함께 붙는 `<service>_ingress_net`(아래 현재 network map의 ingress 행)을 쓰고
`traefik.docker.network`로 그 망을 지정한다. `seaweedfs-s3` 메트릭은 `seaweedfs_s3_metrics_net`
(`10.250.41.0/24`)에서 scrape한다. 자체 인증이 없는 보조 listener는 소비자만 붙는 내부 망의 고정 주소 `.2`에만 bind한다(SPEC-0267): `oauth2_proxy_metrics_net`(`10.250.43.0/24`), `keycloak_management_net`(`10.250.44.0/24`), `grafana_pprof_net`(`10.250.45.0/24`), `traefik_metrics_net`(`10.250.46.0/24`), Gateway 지표용 `blog_ingestion_metrics_net`(`10.250.58.0/24`, `blog-ingestion` `.2`, SPEC-0276 TSK-0053), 그리고 기존 `seaweedfs_s3_metrics_net`의 `10.250.41.2`와 `n8n_worker_runner_net`의 `10.250.23.2`. 이 망들은 동적 범위를 `.128/25`로 둔다. 퇴역한 망이 쓰던 `10.250.9.0/24`·`10.250.12.0/24`와 SPEC-0269에서 없앤 `n8n_main_runner_net`의 `10.250.22.0/24`는 재사용하지 않는다. Ollama를 서버 B로 옮기며 없앤 `ollama_ingress_net`의 `10.250.34.0/24`와 `n8n_ollama_net`의 `10.250.47.0/24`, ComfyUI 퇴역으로 없앤 `comfyui_ingress_net`의 `10.250.27.0/24`와 `comfyui_egress_net`의 `10.250.42.0/24`는 해제되어 재사용 가능하다(SPEC-0271). n8n-worker 전용 내부 망 `opsflow_capture_net`(`10.250.48.0/24`), `opsflow_notifier_db_net`(`10.250.49.0/24`)도 명시 subnet을 쓴다(SPEC-0212 TSK-0071). `10.250.0.0/24`는 hy-home.k8s가 k3d로 만드는 외부 망 `k3d-hyhome`에 예약되어 있다(소유: hy-home.k8s `infrastructure/k3d/k3d-cluster.yaml`의 `subnet`, node는 동적 `.2`–`.6`, MetalLB pool `.240`–`.250`, k8s Traefik LB `10.250.0.240`). Compose network가 아니므로 새 Compose `/24`를 할당할 때 `10.250.0.0/24`는 쓸 수 없고, 어떤 Compose 서비스도 이 망에 붙지 않는다([POL-0077](../../02.policies/02.gateway-and-networking/0077-ip-address-management.md), SPEC-0273 TSK-0005).
Prometheus scrape 대상은 `obs_net`,
관리 PostgreSQL/Valkey 소비자는 `mng_data_net`, S3 소비자는 `object_net`처럼
실제 peer가 있는 network만 사용한다. peer가 없으면 project default network를
사용한다. 서비스 membership은 dictionary로 적는다.

```yaml
networks:
  edge_net: {}
  obs_net: {}
```

고정 주소는 다른 곳이 해당 주소를 신뢰하는 경우에만 부여하고 Compose 주석으로
이유를 남긴다. 현재 예는 Traefik trusted-proxy 주소(`edge_net` `10.250.1.2`),
RedisInsight의 `RI_APP_HOST`·healthcheck 주소(`redisinsight_ingress_net` `10.250.18.3`),
Crawl4AI egress gateway·crawler 주소(`crawl4ai_egress_net` `10.250.200.2`/`.3`)와, 자체 인증이 없는 보조 listener가 바인딩하는 소비자 전용 internal network의 `.2` 주소(`seaweedfs_s3_metrics_net` `10.250.41.2`, `n8n_worker_runner_net` `10.250.23.2`(n8n broker), `oauth2_proxy_metrics_net` `10.250.43.2`, `keycloak_management_net` `10.250.44.2`, `grafana_pprof_net` `10.250.45.2`, `traefik_metrics_net` `10.250.46.2`, `kafbat_ui_metrics_net` `10.250.51.2`, `mailpit_metrics_net` `10.250.52.2`, `n8n_worker_metrics_net` `10.250.53.2`, `firecrawl_metrics_net` `10.250.57.2`, `blog_ingestion_metrics_net` `10.250.58.2`), SearXNG API gate 주소(`searxng_api_ingress_net` `10.250.55.2`), Firecrawl egress gateway·API·browser 주소(`firecrawl_egress_net` `10.250.201.2`/`.3`/`.4`)다. 대부분의 서비스는 dynamic 주소를 받는다. 고정 주소는 같은 network의
subnet 안, dynamic pool 밖이어야 하며 다른 service와 겹치지 않아야 한다.

root include는 파일을 읽고 profile·직접 service target은 실행 대상을 정한다.
모든 선언을 검토했다고 모든 서비스를 기동한 것은 아니다. root의 external network,
leaf 소유 isolated network와 root 생성 network를 구분한다. k3d와 Compose는
Docker network를 공유하지 않으며 기존 LAN endpoint 연동은
[0096](../10.platform-and-backup/0096-k8s-integration.md)이 소유한다.

###### 현재 network map
<!-- core-payload-level:4 -->

아래 표는 루트 [docker-compose.yml](../../../../docker-compose.yml)의 network 정의와 root include
leaf Compose의 service membership을 대조한 현재 상태다. 표와 leaf Compose가 다르면 leaf Compose가
맞고 이 표를 고친다. 루트 정의 network는 모두 명시 subnet을 가지며 `10.250.0.0/24`는
hy-home.k8s k3d용으로 예약되어 어떤 Compose network도 쓰지 않는다. `project_net`과
`hyhome-external-net`은 external로만 선언된다.

| Network | Subnet | 현재 member | 허용 flow |
| --- | --- | --- | --- |
| `edge_net` | `10.250.1.0/24`(dynamic `.128/25`) | Traefik(고정 `.2`, alias `keycloak.`/`auth.${DEFAULT_URL}`), OAuth2 Proxy, Keycloak, 자체 인증이 있는 routed backend(Airflow, Dozzle, Gatus, Grafana, Kafbat UI, n8n, Neo4j, OpenBao, Qdrant, `seaweedfs-s3`) | gateway → backend, backend → Traefik alias로 OIDC discovery |
| `mng_data_net` | `10.250.2.0/24` | `mng-pg`, `mng-valkey`, 그 exporter·provision job과 client | client → 관리 PostgreSQL/Valkey |
| `object_net` | `10.250.3.0/24` | `seaweedfs-s3`, `seaweedfs-buckets`, Loki, Tempo, MLflow, `airflow-worker` | S3 client → object store |
| `seaweed_internal` | `10.250.4.0/24`, internal | SeaweedFS master·volume·filer·S3 | storage 내부 |
| `obs_net` | `10.250.5.0/24` | Prometheus, Alloy, Loki, Tempo, Pyroscope, Grafana, Alertmanager, Pushgateway, exporter와 scrape 대상, k6 | scrape, push, datasource 조회 |
| `kafka_net` | `10.250.6.0/24` | `kafka-1`, `kafka-init`, `kafka-exporter`, `kafbat-ui` | broker client |
| `secrets_net` | `10.250.7.0/24` | OpenBao, `openbao-agent` | agent → secret store |
| `ai_net` | `10.250.8.0/24` | Qdrant, MLflow | AI client → vector·tracking backend |
| `airflow_net`, `n8n_net` | `10.250.10.0/24`, `10.250.11.0/24` | 각 앱의 service | 앱 내부 |
| `mail_net` | `10.250.14.0/24` | Mailpit | SMTP capture |
| `dev_data_net` | `10.250.15.0/24` | `dev-pg`, `dev-valkey`, 그 exporter·provision job, RedisInsight, `airflow-worker` | 개발 client → dev PostgreSQL/Valkey |
| `quality_otlp_net` | `10.250.17.0/24`, internal | Alloy와 실행마다 붙는 k6 metrics relay | relay → 인증된 Alloy OTLP 수신기 |
| `n8n_blog_ingest_net` | `10.250.20.0/24`, internal | `n8n-worker`, `blog-ingestion` | worker → Blog-data ingestion Gateway |
| `blog_export_net` | `10.250.21.0/24`, internal | Traefik, `blog-ingestion` | 정확한 경로의 Traefik route → Gateway |
| `n8n_worker_runner_net` | `10.250.23.0/24`, internal | `n8n-worker`(broker 고정 `.2`), `n8n-task-runner-worker` | broker ↔ 외부 Code runner |
| `opsflow_capture_net` | `10.250.48.0/24`, internal | `n8n-worker`, Mailpit | notifier SMTP → Mailpit |
| `opsflow_notifier_db_net` | `10.250.49.0/24`, internal | `n8n-worker`, `dev-pg` | notifier → 자기 개발 DB |
| `*_ingress_net` | internal; `redisinsight` `.18`, `alertmanager` `.24`, `alloy` `.25`, `cadvisor` `.26`, `flower` `.28`, `loki` `.31`, `mailpit` `.32`, `mlflow` `.33`, `prometheus` `.35`, `pushgateway` `.36`, `pyroscope` `.37`, `tempo` `.39`, `searxng` `.50`, `crawl4ai` `.54`, `searxng_api` `.55`, `firecrawl_api` `.56`(모두 `10.250.<n>.0/24`) | Traefik과 backend 하나(RedisInsight 고정 `.3`, `crawl4ai-gate`, `searxng-gate` 고정 `.2`, `firecrawl-gate` 포함) | gateway → 그 backend만 |
| 소비자 전용 metrics·관리 network | internal; `seaweedfs_metrics` `.19`, `seaweedfs_s3_metrics` `.41`, `oauth2_proxy_metrics` `.43`, `keycloak_management` `.44`, `grafana_pprof` `.45`, `traefik_metrics` `.46`, `kafbat_ui_metrics` `.51`, `mailpit_metrics` `.52`, `n8n_worker_metrics` `.53`, `firecrawl_metrics` `.57`, `blog_ingestion_metrics` `.58` | 대상 listener(고정 `.2`)와 소비자(Prometheus; `keycloak_management_net`은 Gatus, `grafana_pprof_net`·`seaweedfs_s3_metrics_net`은 Alloy 포함) | 해당 metrics·health·pprof port만 |
| `search_net`(leaf) | internal | `searxng`, `searxng-gate`, n8n | 소비자 → SearXNG 검색만 |
| `searxng_outbound_net`(leaf) | 자동 | `searxng` | SearXNG → 공개 검색 엔진 |
| `crawl4ai_net`(leaf) | internal | Crawl4AI, `crawl4ai-gate` | gate → Crawl4AI API |
| `crawl4ai_egress_net`(leaf) | `10.250.200.0/29`, internal | `crawl4ai-egress`(고정 `.2`), Crawl4AI(고정 `.3`) | crawler → egress gateway |
| `crawl4ai_outbound_net`(leaf) | 자동 | `crawl4ai-egress` | gateway → 공개 주소 |
| `firecrawl_data_net`, `firecrawl_browser_net`, `firecrawl_inspect_net`(leaf) | internal | Firecrawl 구성요소; inspect는 `firecrawl-redis`와 RedisInsight | Firecrawl 내부와 RedisInsight 조회 |
| `firecrawl_egress_net`(leaf) | `10.250.201.0/29`, internal | `firecrawl-egress`(`.2`), `firecrawl-api`(`.3`), `firecrawl-playwright`(`.4`) | Firecrawl → egress gateway |
| `firecrawl_outbound_net`(leaf) | 자동 | `firecrawl-egress` | gateway → 공개 주소 |
| `n8n_sandbox_net`(leaf) | `10.250.210.0/24`, internal | n8n, `n8n-sandbox-api` | n8n → sandbox API만 |
| `n8n_sandbox_runner_net`(leaf) | `10.250.211.0/24`, internal | `n8n-sandbox-api`, `n8n-sandbox-runner-1` | API ↔ runner; runner는 n8n과 network를 공유하지 않는다 |
| `n8n_sandbox_outbound_net`(leaf) | `10.250.212.0/24` | `n8n-sandbox-runner-1` | runner와 sandbox → internet |
| `restic_offsite_net`(leaf) | 자동 | `restic-offsite` | backup → offsite 저장소 |

container peer가 없는 서비스는 project default network를 쓴다. `restic`, `backup-sqlite-export`,
Conftest, `n8n-sandbox-certs`는 `network_mode: none`, `node-exporter`는 `network_mode: host`다.
LAB 서비스는 독립 project의 자체 network를 쓰며 이 HOME network에 붙지 않는다. 다중 network
서버는 `0.0.0.0`에 listen하고, 자체 인증이 없는 listener만 소비자 전용 network의 고정 `.2`에
bind한다. 정적 검증은 `scripts/validation/validate-docker-compose.sh`와
`NetworkSegmentationContractTests`가 맡고, runtime `docker network inspect` 대조는 승인된
환경에서만 한다.

###### Exceptions
<!-- core-payload-level:4 -->

특수 사례와 한계는 아래 항목에 정리한다.

###### 흔한 함정
<!-- core-payload-level:4 -->

- 다중 network 서버가 자기 DNS 이름의 한 주소에만 bind하면 다른 network의
  client가 닿지 못할 수 있다. 해당 listener는 승인된 container 내부
  `0.0.0.0` bind와 명시적 membership을 사용하며 host 공개 범위는 별도 통제한다.
  예외로, 자체 인증이 없는 listener(metrics, pprof, 관리 포트, broker)는
  소비자 전용 internal network의 고정 `.2` 주소에만 bind하며 `0.0.0.0`을 쓰지 않는다.
- DNS 실패는 공통 network 누락 외에도 미선택·중단 service나 alias 차이가 원인일
  수 있다. 실제 target과 선언부터 확인하고 network를 무작정 추가하지 않는다.
- 다른 network에서 같은 주소를 쓰는 것과 같은 network 안의 중복을 구분한다.
  단순 검색은 중복 검증이 아니며 YAML 들여쓰기와 subnet도 함께 확인한다.
- 필요한 Compose 기능은 [개발환경 Guide](../10.platform-and-backup/0002-developer-environment.md)를 따른다.
  쓰기·runtime 권한이 없어도 공개 선언을 읽을 수 있지만 변경·조회 승인은 별도다.

##### Expected Results

root/leaf network 선언, peer와 endpoint, static 주소 이유, host 노출과 profile을
함께 대조한다. [RUN-0077](../../03.runbooks/02.gateway-and-networking/0077-ip-address-management.md)의 승인된
공개 구성 검증은 live 연결이나 static-IP 무충돌의 완전한 증거가 아니다.
선택·준비 상태의 차이는 [시스템 Guide](../01.common/0099-system-operations.md)를 따른다.

#### Troubleshooting

##### Symptoms

위 "흔한 함정"의 DNS·bind·중복 주소 증상부터 확인하고, 변경이나 충돌 진단은
[RUN-0077](../../03.runbooks/02.gateway-and-networking/0077-ip-address-management.md)로 넘긴다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

membership·주소 변경, 충돌 진단과 scoped rollback은
[RUN-0077](../../03.runbooks/02.gateway-and-networking/0077-ip-address-management.md)이 소유한다.

##### Next Action

membership·주소 변경, 충돌 진단, scoped rollback은 [RUN-0077](../../03.runbooks/02.gateway-and-networking/0077-ip-address-management.md)로 넘긴다.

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
