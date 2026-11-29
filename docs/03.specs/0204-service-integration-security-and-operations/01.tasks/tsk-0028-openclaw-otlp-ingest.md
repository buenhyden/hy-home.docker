---
title: "OpenClaw OTLP Ingest Task"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-29"
layer: "specs"
artifact_id: "SPEC-0204-TSK-0028"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-11-29"
---

# OpenClaw OTLP Ingest Task

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the task payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Objective and Parent

Own criterion 29/W89 in the [Spec](../spec.md) and [Plan](../plan.md): collect
OpenClaw's traces, metrics and logs from server B in HOME's observability
stack and show them in Grafana.

##### Inputs and Authority

On 2026-11-29 the user asked in this chat to configure OpenTelemetry for
OpenClaw and its gateway on `192.168.0.22`, collect metrics and logs in the
Docker observability services, visualise them in Grafana, and list the
OpenClaw settings; asked here, they chose a Traefik HTTPS route and all three
signals. Work ran in the primary checkout from `main` `26d2bb1b8`; brief
`openclaw-otlp` bound the changed files. Live recreates, the token file and
server B settings are the owner's. Direct user authorization is authority;
this record is not.

#### Execution Log

##### Work Performed

###### Changes

| Area | Change |
| --- | --- |
| Protocol | OTLP/HTTP protobuf only. OpenClaw's `diagnostics-otel` accepts only `http/protobuf` (`grpc` is retired); the receiver has no gRPC endpoint and the route admits only `POST /v1/traces`, `/v1/metrics` and `/v1/logs` |
| Alloy | Receiver `openclaw` on `0.0.0.0:4321` with `otelcol.auth.bearer` over secret `openclaw_otlp_token`; traces join the Tempo path, logs go to Loki with `service_name` as a label, metrics keep only `service.name`/`service.instance.id` resource attributes and `service_name="openclaw-gateway"` |
| Ingress | `infra/01-gateway/traefik/dynamic/openclaw-otlp.yml`: host `otlp.<DEFAULT_URL>`, TLS, `ipAllowList` `OPENCLAW_OTLP_SOURCE_IP`/32 (default `192.168.0.22`), rate limit, 4 MiB body cap, to `alloy:4321` over the existing `alloy_ingress_net`. Port 4321 is not published on the host |
| Secret | Root Compose secret `openclaw_otlp_token` (`secrets/observability/alloy/openclaw_otlp_token.txt`), granted to `alloy`; catalog `OBS-018` |
| Docs | RUN-0040 step 5 lists the server B settings; GDE-0040, the Alloy README and the m0021 inventory follow |
| Test | `OpenClawObservabilityContractTest`: token-checked HTTP-only receiver, signal fan-out, `openclaw-gateway` metric filter, unpublished port, source-limited route to `alloy:4321` |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0028 | draft | ready | #inputs-and-authority |
| SPEC-0204-TSK-0028 | ready | in-progress | #work-performed |
| SPEC-0204-TSK-0028 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

Server B findings (2026-11-29), now in RUN-0040 step 5: the OpenClaw Gateway
app runs the gateway as Windows account `M6-C9`, so the operator shell's
variables did not reach it; `${VAR}` header references from `.env` were never
substituted (every export 401); signal-specific endpoints must not be set to
the base URL; the CA has to live in `C:\ProgramData\hy-home` with
`NODE_EXTRA_CA_CERTS` set for `M6-C9` and a re-login; and the HOME token file
must be 0640 for Alloy, whose first restart crash-looped on a 0600 file for
about 20 minutes. The working gateway carries the token literally in its
`openclaw.json`, readable only by `M6-C9`.

`secrets/SENSITIVE_ENV_VARS.md.example` needs the `OBS-018` row; the secret
path guard keeps agents out of `secrets/`, so the owner adds it (E05). The
Grafana dashboard waits for live data so its queries use the metric names
Prometheus actually stores.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 29 | W89 | method=automated; tool=Python3; command=python3 -m unittest tests.validation.test_quality_observability | Branch | PASS | 22 tests OK, including the two OpenClaw cases | required | - |
| E02 | 29 | W89 | method=automated; tool=docker, Alloy v1.22.0; command=alloy fmt infra/06-observability/alloy/config/config.home.alloy | Branch | PASS | Syntax OK | required | - |
| E03 | 29 | W89 | method=automated; tool=bash, docker compose; command=bash scripts/validation/validate-docker-compose.sh | Branch | PASS | selections=61 services_total=282 | required | - |
| E04 | 29 | W89 | method=automated; tool=Python3; command=python3 scripts/validation/check-operations-catalog.py | Branch after the m0021 re-render | PASS | operations-catalog: PASS | required | - |
| E05 | 29 | W89 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_secret_metadata_sync.PublicSecretSchemaTests | Branch before the owner's `OBS-018` row | FAIL | `openclaw_otlp_token.txt` is declared but has no `SENSITIVE_ENV_VARS.md.example` row | required | - |
| E06 | 29 | W89 | method=observation; tool=Prometheus, Loki, Tempo APIs, Traefik; command=after the owner's token, Alloy and Traefik recreate and server B config: query service_name=openclaw-gateway in each backend and probe the route without a token and from another source | HOME and server B after the owner's steps | NOT_RUN | Owner steps pending | required | - |
| E07 | 29 | W89 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_secret_metadata_sync.PublicSecretSchemaTests | Branch after the owner added the `OBS-018` row, 2026-11-29 | PASS | 20 tests OK | required | E05 |
| E08 | 29 | W89 | method=automated; tool=Python3; command=python3 -m unittest tests.validation.test_compose_baseline_gates | PR #1333 `candidate-core` | FAIL | `RouteAuthContractTests`: router `openclaw-otlp` is neither behind SSO nor named in `ROUTES_WITHOUT_SSO` | required | - |
| E09 | 29 | W89 | method=automated; tool=Python3; command=python3 -m unittest tests.validation.test_compose_baseline_gates | Branch after registering `openclaw-otlp` as collector bearer plus IP allowlist and adding its GDE-0079 row | PASS | 147 tests OK, 29 skipped | required | E08 |
| E10 | 29 | W89 | method=observation; tool=Prometheus, Loki, Tempo APIs, Traefik; command=after the owner's token, Alloy and Traefik recreate and server B config: query service_name=openclaw-gateway in each backend and probe the route without a token and from another source | HOME and server B after the owner's steps, 2026-11-29 15:34 KST | PASS | Route `200` for `/v1/traces`, `/v1/metrics` and `/v1/logs` from `192.168.0.22`; Prometheus 106 metric names under `service_name="openclaw-gateway"` (tokens, model calls, runs, messages, RPC, memory); Loki stream present; Tempo `openclaw.gateway.rpc.*` traces. Earlier refusals: direct receiver without token 401, HOME source 403, `GET` 404 | required | E06 |
| E11 | 29 | W89 | method=observation; tool=Prometheus, Loki, Tempo APIs; command=run every dashboard query against live HOME backends | `Applications/openclaw-gateway.json`, 2026-11-29 | PASS | All 18 PromQL targets returned series; the Loki query returned lines and the TraceQL query returned 5 traces | required | - |
| E12 | 29 | W89 | method=automated; tool=Python3; command=python3 -m unittest tests.validation.test_quality_observability | Branch with the dashboard | PASS | 23 tests OK, including `test_dashboard_reads_only_the_openclaw_gateway_signals` | required | - |

##### Resolution Links

E07 resolves E05; E09 resolves E08; E10 resolves E06.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 29 | accepted | E01,E02,E03,E04,E05,E06,E07,E08,E09,E10,E11,E12 | Owner @buenhyden accepted on 2026-11-29 in this chat after the live readback and the dashboard merged (PRs #1333, #1334) | @buenhyden |

##### Remaining Conditions

None for criterion 29. Moving the literal header token on server B into OpenClaw's secret store is optional owner follow-up.

#### Handoff

##### Promotion Receipt

RUN-0040 step 5 and GDE-0040 record the path and the server B settings.

##### Next Owner

None; criterion 29 is accepted and this Task is completed.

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
