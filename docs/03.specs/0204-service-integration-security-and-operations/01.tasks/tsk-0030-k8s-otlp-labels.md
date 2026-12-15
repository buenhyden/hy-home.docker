---
title: "k8s OTLP Label Mapping Task"
version: "0.4.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0204-TSK-0030"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-12-03"
---

# k8s OTLP Label Mapping Task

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

Own criterion 31 and W91 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to act on hy-home.k8s's reply `_workspace/repo-support/analysis/hy-home-docker-reply-20261203.md`. The reply asks for the missing metric labels and for Loki labels matching the current k8s queries before the three signals move to 4322. The owner chose, in this chat, to drop the metric label allow-list and keep only `cluster` forced. Work runs on branch `feat/k8s-otlp-labels` from `main`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Observed on HOME Prometheus, 2026-12-03: the k8s remote_write series (`cluster="k3d-hyhome"`) carry 273 label names over the last day and 99,052 series; the Istio labels the reply lists are not among them yet. A 25-name allow-list would have dropped most of them.
- `prometheus.relabel "k8s_metrics"` keeps only the rule that forces `cluster="hy-k8s"`; labels otherwise pass as on the remote_write path. The bearer token binds the sender and the k8s scrape config bounds cardinality.
- `otelcol.processor.transform "k8s_logs"` copies `k8s.namespace.name`, `k8s.pod.name`, `k8s.container.name` and `k8s.node.name` to `namespace`, `pod`, `container` and `node` and hints them with `service.name`, `cluster`, `app`, `env` and `job` as Loki labels, so `job="kubernetes-events"` and the pod log queries keep working when the sender sets those attributes.
- Revised the same day: hy-home.k8s replaced its reply (`_workspace/hy-home-docker-reply-20261203.md`, 08:13 KST) and keeps metrics on the Prometheus remote_write route (TLS, Basic Auth) because a Prometheus-to-OTLP-to-Prometheus round trip changes `job`/`instance`, staleness and name suffixes. The receiver now has no metrics output and the `k8s_metrics` components are removed; the earlier label pass-through no longer applies. The reply also names the log attributes it will send (`service.name` is the app or container name, `deployment.environment=dev`, `service.name=kubernetes-events` for events), so `app`, `env` and `job="kubernetes-events"` are derived from them.
- The reply's "No data" query (`sum(increase(tempo_distributor_spans_received_total[1h]))`) returned 22,086 on 2026-12-03, so the earlier empty result was a gap at that time, not a missing scrape.

###### Owner decision 2026-12-15

Source: user

In chat on 2026-12-15 the owner, @buenhyden, accepted the pending criteria of the Stage 03 records ("모두 수용"). Every required non-PASS row here is resolved by a later PASS on the same Work Unit and Check (#resolution-links), so criterion 31 is accepted and this Task is completed.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0030 | draft | ready | #inputs-and-authority |
| SPEC-0204-TSK-0030 | ready | in-progress | #work-performed |
| SPEC-0204-TSK-0030 | in-progress | completed | #owner-decision-2026-12-15 |

##### Blockers and Decisions

- Live apply recreates only `alloy` after merge; the k8s side switches its senders afterwards and then reads the signals back.
- HOME prerequisites for the switch are done on 2026-12-03: the receiver is live (E05), the host LAN guard covers 4322 (E08) and `secret/platform/k8s-otlp` holds the token for ESO (E09). The private work directory's generate-root files are removed by the owner; the pre-change snapshot moves under RUN-0096 Phase 8.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 31 | W91 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_quality_observability | Branch with the new assertions, before the change | FAIL | Witnessed RED: the allow-list and the old log label hint | required | - |
| E02 | 31 | W91 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_quality_observability | Branch after the change | PASS | 25 tests OK | required | E01 |
| E03 | 31 | W91 | method=automated; tool=docker, Alloy v1.22.0 in the running container; command=alloy validate --stability.level=experimental /etc/alloy/config.alloy | Branch | PASS | No error; without the flag the existing experimental quality processor is refused, as on `main` | required | - |
| E05 | 31 | W91 | method=observation; tool=docker compose, curl; command=docker compose -p hy-home-infra --profile obs up -d --no-deps --force-recreate alloy; POST without a token to 192.168.0.13:4322 and 127.0.0.1:4320 | Live HOME, `main` `d0afc8a30`, 2026-12-03 | PASS | alloy healthy with the merged config and no error in its log; both receivers answer 401 without a token | required | - |
| E06 | 31 | W91 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_quality_observability | Branch with the revised assertions, before the change | FAIL | Witnessed RED: the receiver still had a metrics output and no derived app, env or job | required | - |
| E07 | 31 | W91 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_quality_observability | Branch after the change | PASS | 25 tests OK; `alloy validate --stability.level=experimental` on the file also passes | required | E06 |
| E08 | 31 | W91 | method=observation; tool=iptables (owner, root), curl, wget; command=sudo install lan-port-guard.sh to /usr/local/sbin; lan-port-guard.sh apply and verify; POST without a token to 192.168.0.13:4322 from the host and from k3d-hyhome-server-0 | Live HOME, `main` `bffc71019`, 2026-12-03 | PASS | Owner-run verify: chain HYHOME-LAN-GUARD active on enp4s0 for ports 3100 3200 4317 4318 4322 26379; the installed copy equals `main`; the service stays active; the host and the k3d node still reach 4322 and get 401. The LAN-host refusal from server B is E10 | required | - |
| E09 | 31 | W91 | method=observation; tool=OpenBao CLI in the RUN-0096 5.2 client (owner, OIDC home-admin and a temporary root from two shares); command=raft snapshot; generate-root with the OTP and encoded token kept in the private work directory and decoded there; policy write eso-read-platform and hy-home-operator; token revoke -self; kv put secret/platform/k8s-otlp token=@file | Live HOME, `main` `bffc71019`, 2026-12-03 | PASS | Owner-run: root lookup showed root; both policies uploaded and each holds the platform/k8s-otlp paths (2 and 2); after revoke a second revoke and the lookup of the same token were refused with 403 and generate-root shows Started false; the KV entry is at version 1. No value was printed or recorded | required | - |
| E10 | 31 | W91 | method=observation; tool=PowerShell Test-NetConnection on server B (owner); command=Test-NetConnection 192.168.0.13 -Port 4322 | Server B 192.168.0.22, 2026-12-03, after E08 | PASS | Ping succeeds and the TCP connect to 4322 fails (TcpTestSucceeded False), so the LAN guard drops LAN hosts while the host and the k3d node still reach it (E08) | required | - |
| E11 | 31 | W91 | method=observation; tool=Loki API, Prometheus API; command=label values of cluster; series for {cluster="hy-k8s"} and {cluster="hy-k8s",job="kubernetes-events"}; sum by (receiver)(increase(otelcol_receiver_accepted_log_records_total[1h])) | Live HOME after the k8s log switch, 2026-12-03 | PASS | Logs switched: the `k8s` receiver accepted 29,962 records in an hour; 49 `cluster="hy-k8s"` streams carry `namespace`, `pod`, `container`, `node`, `app`, `env` and `job`, and the event stream is `job="kubernetes-events"` | required | - |
| E12 | 31 | W91 | method=observation; tool=Prometheus API, Tempo API; command=sum by (receiver,transport)(increase(otelcol_receiver_accepted_spans_total[1h])); Tempo search {resource.service.name="adminer.apps"} | Live HOME, 2026-12-03 | NOT_RUN | Traces not switched yet: the `k8s` receiver accepted 0 spans in an hour while the anonymous `default` gRPC receiver accepted 14,133; `adminer.apps` traces still arrive through 4317. Waits for hy-home.k8s to move its trace sender | required | - |
| E13 | 31 | W91 | method=observation; tool=Prometheus API, Tempo API; command=otelcol_receiver_accepted_spans_total for the k8s and default receivers over 5m, 30m and 2h; Tempo trace resource of a recent adminer.apps trace | Live HOME after hy-home.k8s reported its trace switch (k8s PR #450), 2026-12-03 | NOT_RUN | The `k8s` receiver's counter stays at 44 spans (the 44 hy-home.k8s reported, sent once) with no increase over 5m, 30m or 2h, while the anonymous `default` gRPC receiver took 11,679 spans in 30 minutes and new envoy `adminer.apps` traces keep arriving; the Istio envoy traces still reach HOME through 4317. Waits for hy-home.k8s to move the mesh tracing provider | required | - |
| E14 | 31 | W91 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_quality_observability | Branch with the trace-cluster assertion, before the change | FAIL | Witnessed RED: k8s traces joined the Tempo path without `cluster="hy-k8s"` | required | - |
| E15 | 31 | W91 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_quality_observability | Branch after the `k8s_traces` transform | PASS | 25 tests OK; `alloy validate --stability.level=experimental` passes | required | E14 |
| E16 | 31 | W91 | method=observation; tool=Alloy HTTP API through the prometheus container; command=POST /-/reload; GET /api/v0/web/components | Live HOME, `main` after #1434, 2026-12-03 | PASS | The running Alloy had not loaded the merged `k8s_traces` transform; after the reload it lists `otelcol.processor.transform.k8s_traces` as healthy with no error in the log | required | - |
| E17 | 31 | W91 | method=observation; tool=Prometheus API; command=count and rate of istio_requests_total{cluster="k3d-hyhome"}; each Istio dashboard query with live label values | Live HOME after hy-home.k8s PR #456 restored the Istio `prometheus` metrics provider, 2026-12-03 | PASS | 7 `istio_requests_total` series with `reporter`, `destination_workload` and the other standard labels arrive over remote_write; Istio series are 620 of the cluster's 101,195. Istio Mesh now returns data for 12/12 queries and Istio Workload for 33/71 (TCP and source-side panels stay empty with only adminer and traefik in the mesh). This is the remote_write path, separate from the 4322 trace switch | required | - |
| E04 | 31 | W91 | method=observation; tool=Prometheus API; command=after merge and the k8s switch: read cluster="hy-k8s" series and the k8s Loki labels | Live HOME | NOT_RUN | Waits for the merge and the k8s switch | required | - |
| E18 | 31 | W91 | method=observation; tool=Prometheus API, Tempo API; command=sum by (receiver,transport)(increase(otelcol_receiver_accepted_spans_total[1h])); Tempo search {resource.service.name="adminer.apps"} | Live HOME, hour to 2026-12-03 03:50 UTC | PASS | The `k8s` receiver accepted spans (58 in that hour) with none refused or failed; `adminer.apps` traces carry `cluster="hy-k8s"`. The 42,918 spans on the `default` gRPC receiver belong to HOME services, so E12 was wrong to read that total as k8s traffic | required | E12 |
| E19 | 31 | W91 | method=observation; tool=Prometheus API, Tempo API; command=otelcol_receiver_accepted_spans_total for the k8s and default receivers over 5m, 30m and 2h; Tempo trace resource of a recent adminer.apps trace | Live HOME, 2026-12-03, windows to 03:46 UTC | PASS | The `k8s` receiver accepted 9, 31 and 71 spans over 5m, 30m and 2h. E13's conclusion was wrong: it was read at 01:15 UTC, minutes after the series first appeared at 44, and `increase()` does not count a series' first value; no envoy trace was sent from 01:30 to 02:30 UTC. Tempo holds 22 envoy traces with 44 spans from 01:00 to 01:30 UTC and 55 traces with 71 spans after 02:42 UTC, the same totals as the receiver's counter before and after its reset by the Alloy reload at 02:42 UTC. Services without `cluster` since then are all HOME services | required | E13 |
| E20 | 31 | W91 | method=observation; tool=Prometheus API; command=after merge and the k8s switch: read cluster="hy-k8s" series and the k8s Loki labels | Live HOME, 2026-12-03 05:10 UTC | PASS | 24 `cluster="hy-k8s"` Loki streams in the last hour with `namespace`, `pod`, `container`, `node`, `app`, `env` and `job`, one of them `job="kubernetes-events"`; all 55 envoy traces since 02:22 UTC carry `cluster="hy-k8s"` and none lacks it | required | E04 |

##### Resolution Links

E02 resolves E01, E07 resolves E06, E15 resolves E14, E18 resolves E12, E19 resolves E13 and E20 resolves E04 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 31 | accepted | E01,E02,E03,E04,E05,E06,E07,E08,E09,E10,E11,E12,E13,E14,E15,E16,E17,E18,E19,E20 | Traces and logs read back on the `k8s` receiver; the owner, @buenhyden, accepted on 2026-12-15 in chat (#owner-decision-2026-12-15) | @buenhyden |

##### Remaining Conditions

None since 2026-12-15: the owner accepted criterion 31.

#### Handoff

##### Promotion Receipt

The Alloy README and guide.

##### Next Owner

None since 2026-12-15: criterion 31 is accepted and this Task is completed. The Alloy receiver stays with its README and guide.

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
