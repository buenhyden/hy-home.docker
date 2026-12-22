---
title: "Edge Routing Stack Operations"
version: "2.1.1"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "GDE-0012"
created: "2026-07-06"
next_review_at: "2027-05-13"
---

# Edge Routing Stack Operations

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

Infrastructure Operator, Backend Developer, Contributor가 `01-gateway` 티어의 Traefik edge router 초기 설정을 검증할 때 읽는다.

##### Outcome

이 문서는 `01-gateway` 티어의 초기 설정 및 검증 가이드이다. 루트 stack은 Traefik 파일을 무조건 include하고 profile이 기동을 가른다. Traefik은 `core`/`dev`/`local`이 선택하며, 컨테이너 실행은 승인된 runtime context에서만 다룬다.

대상은 Infrastructure Operator, Backend Developer, Contributor다. `core`/`dev`/`local`이 선택하는 Traefik edge router를 검증하는 것이 목적이다.

사전 조건은 다음과 같다.

- Docker와 Docker Compose가 설치되어 있어야 한다.
- 유효한 domain name(`DEFAULT_URL` environment variable에 설정)이 있어야 한다.
- 승인된 secret owner가 준비한 기존 credential과 참조가 있어야 한다. 생성·회전은 이 Guide의 검증 절차에 포함하지 않는다.
- `DEFAULT_CERT_DIR`(`.env.example` 기본값 `${DEFAULT_DOCKER_PROJECT_PATH}/secrets/certs`)에 `cert.pem`, `key.pem`, `rootCA.pem`이 있어야 한다.

###### Boundaries
<!-- core-payload-level:4 -->

- Governing authority: [Gateway Traefik Operations Policy](../../02.policies/02.gateway-and-networking/0013-traefik.md) (`POL-0013`)
- Subject peers: none — `0012` 번호를 공유하는 Policy나 Runbook이 없다.

- Runtime pins: Compose/Dockerfile 선언이 authoritative이며, [curated version projection](../../../../infra/tech-stack.versions.json)은 drift 검증을 제공한다.

- [Operations index](../../README.md)
- [Gateway Traefik guide](0013-traefik.md)

#### Prerequisites

##### Environment

root [docker-compose.yml](../../../../docker-compose.yml)은 `infra/01-gateway/traefik/docker-compose.yml`을 include하고 flow-scoped network와 external network contract를 선언한다. Traefik은 `${HOST_LAN_BIND_IP}`의 80/443을 게시하며 OAuth2 Proxy·Keycloak 인증 경로를 ForwardAuth로 참조한다.

###### Edge Routing Model
<!-- core-payload-level:4 -->

Traefik은 이 stack의 유일한 gateway leaf이자 유일한 ingress이며 자체 상태를 보유하지 않는다. 설정과 인증서는 읽기 전용 mount로만 들어온다. 별도 Nginx leaf는 없으며 새 gateway 구현 대상으로 되살리지 않는다.

```text
Client -> Traefik websecure(443, TLS 종료, file middleware) -> service container
```

| 구성 요소 | 현재 선언(`infra/01-gateway/traefik/`) |
| --- | --- |
| `web`(:80) | 모든 요청을 `websecure`로 영구 redirect한다. |
| `websecure`(:443) | `asDefault: true`라 entryPoint를 지정하지 않은 라우터의 기본값이며 TLS를 켠다. 기본 인증서는 `dynamic/tls.yaml`이 `/certs/cert.pem`, `/certs/key.pem`으로 지정한다. |
| `metrics`(`10.250.46.2:8082`) | internal network인 `traefik_metrics_net`에만 bind하며 Prometheus metrics(router·service label 포함)와 `ping`을 제공한다. host에 게시하지 않는다. |
| Docker provider | read-only `/var/run/docker.sock`을 읽는다. `exposedByDefault: false`라 `traefik.enable: 'true'` label이 있는 container만 라우팅하며 기본 backend network는 `edge_net`이다. |
| File provider | `dynamic/`의 read-only mount(`/dynamic`)를 `watch: true`로 읽어 middleware, TLS, file route를 적용한다. |
| Tracing | OTLP gRPC로 `tempo:4317`에 보낸다. |
| ForwardAuth | `sso-auth@file`이 `oauth2-proxy`의 `${OAUTH2_PROXY_PORT}`를 호출하고 `sso-errors@file`은 403만 sign-in 응답으로 바꾼다(미인증은 302 또는 401). 적용 여부는 각 라우터 label이 정한다. |

Traefik은 `edge_net`에 고정 주소 `10.250.1.2`로 붙는다(OAuth2 Proxy와 Airflow가 이 주소를 proxy로 신뢰한다). 그 밖에 `obs_net`, `blog_export_net`, 서비스별 전용 `*_ingress_net`(모두 `internal: true`), `traefik_metrics_net`에 붙는다. 전용 ingress network를 쓰는 backend는 `traefik.docker.network` label로 그 network를 명시한다. 새 서비스는 Docker label만으로 라우팅된다. dashboard는 `dashboard.${DEFAULT_URL}`에서 `dashboard-auth@file,gateway-standard-chain@file` 뒤에 있다.

Traefik 장애는 라우팅되는 모든 UI에 영향을 준다. 전체 payload logging과 service mesh 제어는 이 stack의 범위가 아니며, access log는 query string을 기록하지 않는다.

##### Authority

승인된 secret owner가 준비한 기존 credential과 참조가 필요하며 생성·회전은 이 Guide에 포함하지 않는다. `DEFAULT_CERT_DIR`의 `cert.pem`, `key.pem`, `rootCA.pem`이 있어야 하고, runtime 증거는 승인 후에만 확인한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | `Configure Traefik`: `infra/01-gateway/traefik/config/traefik.yml`을 검토한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 2 | `Configure Traefik`: `infra/01-gateway/traefik/dynamic/`의 dynamic configuration(`middleware.yml`, `tls.yaml`, `blog-export.yml`, `blog-receiver-otlp.yml`, `hermes-otlp.yml`, `hermes-webhook.yml`, `openclaw-otlp.yml`)이 존재하는지 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 3 | `Configure Traefik`: `tls.yaml`이 container 경로 `/certs/cert.pem`, `/certs/key.pem`을 기본 인증서로, `/openbao-ca/ca.pem`을 `openbao-tls` serversTransport CA로 가리키는지 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |

###### Actions
<!-- core-payload-level:4 -->

정상 사용 절차는 아래 항목에 정리한다.

###### Configure Traefik
<!-- core-payload-level:4 -->

1. `infra/01-gateway/traefik/config/traefik.yml`을 검토한다.
2. `infra/01-gateway/traefik/dynamic/`의 dynamic configuration(`middleware.yml`, `tls.yaml`, `blog-export.yml`, `blog-receiver-otlp.yml`, `hermes-otlp.yml`, `hermes-webhook.yml`, `openclaw-otlp.yml`)이 존재하는지 확인한다.
3. `tls.yaml`이 container 경로 `/certs/cert.pem`, `/certs/key.pem`을 기본 인증서로, `/openbao-ca/ca.pem`을 `openbao-tls` serversTransport CA로 가리키는지 확인한다.

###### Exceptions
<!-- core-payload-level:4 -->

이 가이드는 별도 예외 절을 두지 않으며, 한계와 경계는 Environment와 Actions의 해당 본문과 Troubleshooting에 함께 적혀 있다.

##### Expected Results

network를 임의로 만들지 않고 root validator와 하드닝 검사로 static 증거를 얻는다.

```bash
HYHOME_COMPOSE_PROFILES=core bash scripts/validation/validate-docker-compose.sh
bash scripts/hardening/check-all-hardening.sh 01-gateway
```

- 승인 후 runtime 증거는 실행 중인 root stack에서 Traefik dashboard와 `docker compose exec traefik traefik healthcheck --ping`을 확인한다.

runtime start/stop/reload action은 이 가이드의 범위가 아니다. Traefik chain의 limiter·401/403 차이는 [Traefik Guide](0013-traefik.md)에
명시되어 있다. 정적 검증만으로 이 한계가 해소되거나 인증·복구가 성공한 것은 아니다.
시스템 영향과 profile 공통 의미는 [System Guide](../01.common/0099-system-operations.md)를 따른다.

#### Troubleshooting

##### Symptoms

- **Cert Name Mismatch**: `DEFAULT_CERT_DIR`에 `cert.pem`, `key.pem`, `rootCA.pem` 파일명이 정확히 있는지 확인한다. bind는 `create_host_path: false`라 파일이 없으면 기동이 실패한다.
- **Port Conflicts**: 호스트에서 port 80과 443을 사용할 수 있어야 한다.
- **Network Isolation**: backend service가 발견되려면 Traefik Docker provider network인 `edge_net`에 있거나, 전용 `*_ingress_net`과 `traefik.docker.network` label을 써야 한다.
- **Service-local Compose**: 독립적인 `infra/01-gateway/*/docker-compose.yml` 렌더링은 root network/secret/dependency context가 없으므로 gateway readiness 증거가 아니다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

runtime recovery는 [Traefik runbook](../../03.runbooks/02.gateway-and-networking/0013-traefik.md)이 처리한다.

##### Next Action

runtime recovery는 [Traefik runbook](../../03.runbooks/02.gateway-and-networking/0013-traefik.md)으로 넘긴다.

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
