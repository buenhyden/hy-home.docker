---
title: "hy-home.k8s Integration Usage Guide"
version: "2.0.2"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "GDE-0096"
parent_ids:
- "POL-0096"
created: "2026-09-23"
next_review_at: "2027-05-13"
---

# hy-home.k8s Integration Usage Guide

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

hy-home.k8s 클러스터를 이 스택과 연결하는 운영자가 클러스터가 기대하는 계약을 이해하고 일상 점검을 할 때 읽는다.

##### Outcome

hy-home.k8s 저장소는 같은 호스트에서 k3d 클러스터(`hyhome`)를 실행한다.
k3d 제거 이후로는 어떤 Compose 서비스도 이와 Docker 네트워크를 공유하지
않는다. 클러스터는 승인된 호스트 LAN 주소(`HOST_LAN_BIND_IP`, 기본값 `192.168.0.13`)를 통해 이 스택에
도달하며, OpenBao도 같은 방식으로 클러스터 API에 도달한다. 이 가이드는
그 계약을 설명하고 [runbook](../../03.runbooks/10.platform-and-backup/0096-k8s-integration.md)은 계약을 설정하고 클러스터를
재구축할 때마다 반복하는 전체 절차다.

hy-home.k8s 클러스터를 이 스택과 연결하는 운영자를 위한 문서다. 클러스터가 이 쪽에 기대는 계약을 이해하고 일상 점검 방법을 찾는 것이 목표다.

###### Boundaries
<!-- core-payload-level:4 -->

- [Policy](../../02.policies/10.platform-and-backup/0096-k8s-integration.md) (`POL-0096`)
- [Runbook](../../03.runbooks/10.platform-and-backup/0096-k8s-integration.md) (`RUN-0096`)
- [Service Interface Network Policy](../../02.policies/02.gateway-and-networking/0111-service-interface-network.md)

- [Prometheus policy](../../02.policies/07.observability/0045-prometheus.md)
- [Traefik guide](../02.gateway-and-networking/0013-traefik.md)

#### Prerequisites

##### Environment

###### Contract
<!-- core-payload-level:4 -->

| 클러스터 consumer | Endpoint | 인증 | 이 쪽 owner |
| --- | --- | --- | --- |
| External Secrets Operator | `https://openbao.hy.home.arpa` (Traefik `192.168.0.13:443`) | OpenBao Kubernetes 인증, 역할 `eso-read-platform` | [OpenBao](../04.security-and-secrets/0085-openbao.md) |
| 클러스터 부트스트랩(ESO 이전) | 동일 | `k8s-bootstrap` 토큰, 2시간 | OpenBao |
| Alloy 메트릭(remote write), Argo Rollouts 분석 | `https://prometheus.hy.home.arpa/api/v1/write`, `/api/v1/query*` | OpenBao `secret/platform/prometheus-api`의 Basic Auth (출처 `PROMETHEUS_API_USERNAME`, `OBS-013`) | [Prometheus](../07.observability/0045-prometheus.md) |
| Kiali 쿼리 | `https://prometheus.hy.home.arpa` (`/api/v1/`만 통과) | 동일 | Prometheus |
| Kiali Grafana 링크 | `https://grafana.hy.home.arpa` | Viewer 서비스 계정 `k8s-kiali`의 bearer 토큰, OpenBao `secret/platform/grafana-api`에서 발급 | [Grafana](../07.observability/0041-grafana.md) |
| Alloy 로그 | `http://192.168.0.13:3100` (Loki push) | 없음 | Loki |
| Tempo 조회/API (선택한 consumer) | `http://192.168.0.13:3200` (Tempo HTTP query/API, 수집 포트 아님) | 없음 | Tempo |
| Argo CD 캐시 | `192.168.0.13:26379` (`mng-valkey`) | Valkey 비밀번호(`CACHE-007`, OpenBao `platform/argocd`를 통해 전달) | [Management database](../05.databases-and-storage/0028-management-database.md) |
| Istio 트레이스 → Alloy OTLP | `192.168.0.13:4317`(gRPC), `4318`(HTTP) | 없음 | [Alloy](../07.observability/0040-alloy.md) |
| in-cluster Alloy trace·log | `192.168.0.13:4322` (OTLP HTTP) | bearer, OpenBao `secret/platform/k8s-otlp` | [Alloy](../07.observability/0040-alloy.md) |
| OpenBao에서 클러스터로 | `https://192.168.0.13:6550` (k3d API) | `auth/kubernetes/config`의 클러스터 CA | OpenBao |

제공하지 않는 것: HOME의 PostgreSQL HA endpoint(PostgreSQL HA는 LAB 전용 `labs/postgresql-ha/docker-compose.yml`), 호스트 포트나 익명 접근을 통한 Grafana(오너 결정;
Kiali는 대신 Viewer 토큰을 사용). `config.home.alloy`는 `4317`/`4318`에
`otelcol.receiver.otlp`를 두며 이 포트는 `HOST_LAN_BIND_IP`(기본값
`192.168.0.13`)에 게시된다. Traefik에는 `*.k8s.hy.home.arpa` 라우트가
없다. 네이티브 k3s NodePort로 가는 인증 없는 catch-all은 지난 7일간
요청이 없어 2026-09-24에 제거했다.

##### Authority

필요한 자격 증명은 OpenBao `secret/platform/prometheus-api`와 `secret/platform/grafana-api`, ESO 역할 `eso-read-platform`, `.env`의 `PROMETHEUS_API_USERNAME`이며 값은 기록하지 않는다. Expected Results의 점검은 실행 승인이 있는 환경에서만 수행한다.

#### Procedure

##### Steps

###### hy-home.k8s가 이 쪽에 요구하는 것
<!-- core-payload-level:4 -->

| 항목 | 위치 | 전달 방법 |
| --- | --- | --- |
| Gateway CA | `secrets/certs/rootCA.pem` (mkcert root, public) | 복사 |
| Prometheus API 자격 증명 | OpenBao `secret/platform/prometheus-api` (`username`, `password`), `.env`의 `PROMETHEUS_API_USERNAME`과 `secrets/observability/prometheus/prometheus_api_password.txt`에서 | ESO 동기화; 수동 복사 없음 |
| Kiali Grafana 토큰 | OpenBao `secret/platform/grafana-api` (`token`), runbook이 90일로 발급 | ESO 동기화; 수동 복사 없음 |
| 부트스트랩 토큰 | `$K8S_WORK/k8s-bootstrap.token` (runbook의 owner 전용 임시 디렉터리) | 보호된 채널, 2시간 이내 사용 |
| 이름 해석 | `openbao.hy.home.arpa`, `prometheus.hy.home.arpa`, `grafana.hy.home.arpa` → `192.168.0.13` | 클러스터 DNS 항목 |

클러스터 쪽은 이 밖에도 ESO 서비스 계정을 위한 `system:auth-delegator`
ClusterRoleBinding, 선택한 consumer endpoint에 대한 egress와 remote write된
시리즈의 `cluster` 외부 레이블을 보유한다. 기본 경로는 443, Loki 3100,
Valkey 26379이며 trace 수집은 Alloy 4317(gRPC) 또는 4318(HTTP)을 별도로 선택한다.
Tempo 3200은 조회/API consumer가 있을 때의 경로다. contract의 주소·도메인·port는 선언의 기본값이며 실제
`HOST_LAN_BIND_IP`, `DEFAULT_URL` 및 port 설정을 확인한다. 포트 연결 성공은
인증·수집·조회 성공을 증명하지 않는다.

###### Routine Usage
<!-- core-payload-level:4 -->

ESO는 HCL에 열거된 `argocd`, `postgres-app`, `notifications`, `prometheus-api`,
`grafana-api`, `k8s-otlp` 여섯 항목의 data/metadata를 읽는다. wildcard 권한은 없다. bootstrap은
`argocd` data만 읽으며 ESO 전체 권한을 대신하지 않는다. OIDC operator와
임시 root의 권한 구분은 POL-0096을 따른다. 재구축한 클러스터 CA는 auth config에
다시 기록하고 그 이후의 새 ESO 인증·동기화 증거로 확인한다.

Prometheus API는 `/api/v1/`과 `Authorization: Basic …`이 함께 있을 때 Basic
라우트를 선택한다. 잘못된 Basic은 401, 유효한 Basic은 200이며 header 없는 요청과
UI는 현재 SSO redirect 302 경로다. TLS·DNS 실패 000을 인증 거절로 세지 않는다.

###### Exceptions
<!-- core-payload-level:4 -->

이 가이드는 Troubleshooting 외에 별도의 예외 사례를 기록하지 않는다.

##### Expected Results

아래 점검은 실행 승인이 있는 환경에서만 수행한다. metadata check는 private
registry와 `.env` 값을 읽으며 hardening/Compose 검증은 임시 입력을 만들 수 있다.
정적 문서 검증은 [RUN-0086](../../03.runbooks/10.platform-and-backup/0086-dependency-version-management.md#static-configuration-validation)의 공개/sanitized 경계를 따른다.

- `bash scripts/operations/gen-secrets.sh --sync-metadata-check` (종료 코드 0)
- `bash scripts/hardening/check-all-hardening.sh` (라우트, 정책, 미들웨어 고정)
- `docker network inspect k3d-hyhome --format '{{range .Containers}}{{.Name}} {{end}}'`는 `k3d-hyhome-*` 컨테이너만 나열

#### Troubleshooting

##### Symptoms

- 단일 파일 Docker secret은 컨테이너가 생성될 때의 inode를 유지한다.
  시크릿 파일을 재생성했다면 그 소비자도 재생성해야 한다
  (`INFRA-007`의 경우 Traefik).
- 이름이 해석되지 않으면 호스트에서 실행한 `curl`은 `000`을 반환한다. 호스트
  `/etc/hosts`에는 `hy.home.arpa` 이름이 몇 개뿐이므로 `--resolve`를
  사용한다.
- zsh에서는 여러 `curl` 옵션을 담은 변수가 분할되지 않으므로 옵션을
  풀어서 쓴다.
- 새 Prometheus API 비밀번호는 OpenBao
  `secret/platform/prometheus-api`에도 반영해야 한다. 반영하지 않으면
  클러스터의 remote write가 `401`을 받는다. 현재 generator는 기존 registry 값을
  복원할 수 있으므로 파일 이동 후 재실행은 회전이 아니다. RUN-0096의 교체 절차는
  별도 승인된 새 값 생성·전달 방법을 확보할 때까지 `BLOCKED`이다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

최초 설정, 클러스터 재구축, 자격 증명 교체는
[runbook](../../03.runbooks/10.platform-and-backup/0096-k8s-integration.md)을 따른다.

- [OpenBao runbook](../../03.runbooks/04.security-and-secrets/0085-openbao.md)

##### Next Action

최초 설정, 클러스터 재구축, 자격 증명 교체는 [runbook](../../03.runbooks/10.platform-and-backup/0096-k8s-integration.md)을 따른다. OpenBao 관련 문제는 [OpenBao runbook](../../03.runbooks/04.security-and-secrets/0085-openbao.md)을 참고한다.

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
