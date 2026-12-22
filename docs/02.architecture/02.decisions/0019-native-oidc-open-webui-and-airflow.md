---
title: "Native OIDC for Open WebUI and the Airflow UI"
version: "2.0.1"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-ADR-0019"
parent_ids:
- "PROD-AD-0013"
- "PROD-AD-0018"
- "PROD-AD-0019"
created: "2026-11-06"
---

# PROD-ADR-0019: Native OIDC for Open WebUI and the Airflow UI

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-decision payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 개발 맥락과 제약

##### Context

###### Problem and Drivers
<!-- core-payload-level:4 -->

[PROD-ADR-0009](0009-selective-native-oidc-for-native-auth-apps.md) decided that an
application with its own OIDC and authorization does not also get Traefik
ForwardAuth. The implementation applies that to Open WebUI and the Airflow web
UI: `infra/08-ai/open-webui/docker-compose.yml` configures Keycloak OIDC
(`OAUTH_CLIENT_ID: home-openwebui`, PKCE `S256`, signup and account merge off)
and its router uses only `gateway-standard-chain@file`; the Airflow router in
`infra/07-workflow/airflow/docker-compose.yml` also uses only
`gateway-standard-chain@file`. Flower and Ollama keep
`gateway-standard-chain@file,sso-errors@file,sso-auth@file`. The n8n router uses
only `gateway-standard-chain@file` and n8n's own login. Open WebUI keeps
its state in the `open-webui` volume at `/app/backend/data`, and no
`DATABASE_URL` is set.

- ForwardAuth in front of an OIDC application authenticates twice and can
  clash on the `Authorization` header.
- Keycloak stays the single identity provider.
- Services without their own authentication keep ForwardAuth.

###### Sources
<!-- core-payload-level:5 -->

Evidence is the current repository configuration; no runtime state is
claimed.

- [REQ-0013 Open WebUI](../../01.requirements/0013-ai-open-webui.md)
- [PROD-AD-0013 Open WebUI architecture](../01.descriptions/0013-open-webui-architecture.md)
- [PROD-AD-0018 Workflow hardening](../01.descriptions/0018-workflow-optimization-hardening-architecture.md)
- [PROD-AD-0019 AI hardening](../01.descriptions/0019-ai-optimization-hardening-architecture.md)
- [PROD-ADR-0004 Airflow and n8n hybrid workflow](0004-airflow-n8n-hybrid-workflow.md)
- [PROD-ADR-0005 Ollama and Open WebUI local AI](0005-ollama-openwebui-local-ai.md)
- [PROD-ADR-0009 Selective native OIDC](0009-selective-native-oidc-for-native-auth-apps.md)

###### Decision Scope
<!-- core-payload-level:4 -->

This decision covers the router authentication of the Open WebUI, Airflow,
Flower, n8n and Ollama endpoints, and the 07-workflow and 08-ai hardening items
listed below. Services without their own authentication keep ForwardAuth.

#### 검토한 기술 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

- Keep ForwardAuth on Open WebUI and Airflow as well as their OIDC: rejected;
  double sign-in and header conflicts (PROD-ADR-0009).
- Native OIDC only, without ForwardAuth, for every workflow and AI UI:
  rejected; Flower, n8n and Ollama have no Keycloak OIDC of their own here.
- Native OIDC without ForwardAuth for Open WebUI and the Airflow web UI, SSO
  ForwardAuth for the rest: selected.

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep ForwardAuth on Open WebUI and Airflow as well as their OIDC | The ADR records no benefit for this option. | Double sign-in and header conflicts on the `Authorization` header. | Rejected; double sign-in and header conflicts (PROD-ADR-0009). |
| Native OIDC only, without ForwardAuth, for every workflow and AI UI | The ADR records no benefit for this option. | Flower, n8n and Ollama have no Keycloak OIDC of their own here. | Rejected; Flower, n8n and Ollama have no Keycloak OIDC of their own here. |
| Native OIDC without ForwardAuth for Open WebUI and the Airflow web UI, SSO ForwardAuth for the rest | One sign-in for Open WebUI and Airflow with no header conflict, and application RBAC is used as designed. | The gateway no longer blocks unauthenticated requests to these two UIs, so the application's login is the only authentication boundary; the concurrency ceilings can limit short-term throughput. | Selected; it applies PROD-ADR-0009, keeps Keycloak as the single identity provider, and keeps ForwardAuth for services without their own authentication (n8n later left ForwardAuth by the 2026-11-09 amendment). |

- Negative: the gateway no longer blocks unauthenticated requests to these two
  UIs; the application's login is the only authentication boundary.
- Negative: the concurrency ceilings can limit short-term throughput.

#### 선택과 근거

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

1. Open WebUI is the primary AI and RAG interface, with Ollama as its primary
   inference engine. It authenticates users through Keycloak OIDC, and its
   router uses `gateway-standard-chain@file` without `sso-auth`. Signup, account
   merge by email and OAuth role or group management stay off unless a new
   decision enables them.
2. Open WebUI keeps its state in its `open-webui` volume with the application
   default store, on `template-stateful-med`. An external database needs a new
   decision.
3. The Airflow web UI authenticates through the Keycloak Auth Manager (PROD-ADR-0009)
   and its router uses `gateway-standard-chain@file` without `sso-auth`.
   Flower keeps `gateway-standard-chain`, `sso-errors` and `sso-auth`. n8n
   uses `gateway-standard-chain` and its own login only: its OIDC is a paid
   feature, and ForwardAuth in front of its login authenticates twice.
4. Ollama keeps `gateway-standard-chain`, `sso-errors` and `sso-auth`, the
   `OLLAMA_NUM_PARALLEL`, `OLLAMA_MAX_LOADED_MODELS` and `OLLAMA_MAX_QUEUE`
   ceilings, a health-gated dependency and a healthy `ollama-exporter`.
5. Airflow and n8n keep Valkey health-based dependencies, with shared
   `mng-valkey` by default and the `dedicated-valkey` profile for a dedicated
   one; n8n keeps worker and task-runner healthchecks and its custom non-root
   image with a secret guard.
6. `check-all-hardening.sh 07-workflow` and `08-ai` with the CI
   `infrastructure-hardening` job guard these items. The DAG quality gate,
   worker autoscale, n8n Git backup and credential integration, model
   promotion, model access separation and conversation log retention proceed
   in phases.

###### Authority and Effect
<!-- core-payload-level:4 -->

Decided by the owner, @buenhyden; status `accepted`. No separate approval
record is linked. Effective from 2026-11-06. On 2026-11-09 the owner directed
an in-place amendment: n8n leaves ForwardAuth and keeps only its own login.

###### Supersession
<!-- core-payload-level:5 -->

This record replaces three accepted ADRs, deleted in the same change
(WS-ADR-0007); all three are historical and non-authoritative.

- A retired ADR chose Open WebUI as the primary AI and RAG interface over LibreChat
  (more complex local RAG) and the Ollama CLI (no RAG, no multi-user history),
  with Ollama as the primary inference engine, SQLite for state, and the
  Traefik SSO middleware for authentication. The interface, Ollama and the
  rejected alternatives carry forward; SSO middleware is replaced by native
  OIDC. The SQLite item carries forward as the application's default store in
  its volume, because no external database is configured.
- A retired ADR ordered the workflow hardening: the gateway and SSO chain on the
  Airflow and n8n management paths, Valkey health-based dependencies with the
  shared `mng-valkey` boundary (now split by the `dedicated-valkey` profile in
  each single Compose file after retired Specs), n8n
  worker and task-runner healthchecks, the n8n custom image as the non-root
  default with a secret guard, and the `check-all-hardening.sh 07-workflow`
  gate, with the Airflow DAG quality gate, worker autoscale criteria and n8n Git
  backup and credential integration in phases. Everything carries forward
  except SSO on the Airflow web UI.
- A retired ADR ordered the AI hardening: the gateway and SSO chain on the Ollama
  and Open WebUI routers, `OLLAMA_NUM_PARALLEL`, `OLLAMA_MAX_LOADED_MODELS` and
  `OLLAMA_MAX_QUEUE` ceilings, Open WebUI on `template-stateful-med`, a
  health-gated `ollama` dependency and an `ollama-exporter` healthcheck, and
  the `check-all-hardening.sh 08-ai` gate, with model promotion, model access
  separation and conversation log retention in phases. Everything carries
  forward except SSO on the Open WebUI router.

Each rejected "everything at once" and "documentation only" alternative in
Retired ADRs stays rejected.

Amended 2026-12-01: two placements this record describes changed after it was
accepted. Open WebUI left HOME on 2026-11-10 for the standalone LAB
`labs/open-webui/` (PROD-ADR-0022): it has no Traefik route (`traefik.enable:
'false'`), keeps native Keycloak OIDC (`home-openwebui`) and its data in the
LAB volume, so the native-OIDC decision still applies while the HOME router
and `open-webui` volume above are history. Ollama left HOME on 2026-11-29 for
native Ollama on 192.168.0.22 (PROD-ADR-0023): the `ollama` service, its gateway
route and SSO chain and the `OLLAMA_*` ceilings in HOME Compose no longer
exist, and only `ollama-exporter` remains, reading that host. The Airflow,
Flower and n8n router decisions are unchanged.

On 2026-12-22, within the owner's request to correct stale documents, noted:
PROD-ADR-0022 decision 10 removed the `dedicated-valkey` profile; Airflow and
n8n use the shared `mng-valkey`.

#### 운영 영향 및 이관 대상

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

- Positive: one sign-in for Open WebUI and Airflow, and no header conflict.
- Positive: application RBAC (Airflow Keycloak Authorization Services, Open
  WebUI roles) is used as designed.

###### Follow-up
<!-- core-payload-level:4 -->

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

On 2026-11-09 the owner directed an in-place amendment: n8n leaves ForwardAuth
and keeps only its own login. The Context and Decision item 3 state this.

Confirm in PROD-AD-0013 that the Open WebUI store is the application default in its
volume.

###### Compliance
<!-- core-payload-level:5 -->

`scripts/hardening/check-all-hardening.sh` checks the router middleware labels
for 07-workflow and 08-ai. OIDC client secrets are injected as Docker Secrets
(PROD-ADR-0009 guardrails).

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
