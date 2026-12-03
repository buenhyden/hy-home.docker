---
title: "k8s Grafana Dashboards Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-03"
layer: "specs"
artifact_id: "SPEC-0204-TSK-0031"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-12-03"
---

# k8s Grafana Dashboards Task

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

Own criterion 32 and W92 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to add Grafana dashboards for k8s, downloaded or built, and chose the scope "cluster + Argo CD + Istio". Work runs on branch `feat/k8s-dashboards` from `main`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Pinned upstream sources: dotdc/grafana-dashboards-kubernetes v3.1.0 (Global, Namespaces, Pods), argoproj/argo-cd v3.5.1 `examples/dashboard.json`, istio/istio 1.31.4 Mesh, Workload and Pilot dashboards; all Apache-2.0. The versions match the running Argo CD and Istio.
- Adaptation: `__inputs`, `__requires`, `id` and `version` removed; `hyhome-` uids; descriptions start with the source; the datasource variable defaults to the provisioned `Prometheus`; `cluster` defaults to `k3d-hyhome`. The Argo CD `job="argocd-*-metrics"` filters became `app="argocd-*"` because HOME receives every Argo CD component under the single `kubernetes-pods` job.
- The dotdc Nodes view was dropped: 6 of its 52 queries return data because k8s runs no node-exporter.
- `Kubernetes/k8s-logs` is local: log volume, error lines, top pods and Kubernetes events from Loki `cluster="hy-k8s"`, with namespace, pod and line-search variables.
- Provisioning gains a `Kubernetes` folder provider; the Grafana README lists the dashboards under `prometheus` and `loki` and records each source.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0031 | draft | ready | #inputs-and-authority |
| SPEC-0204-TSK-0031 | ready | in-progress | #work-performed |
| SPEC-0204-TSK-0031 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Panels that stay empty, by cause: node-exporter panels in Global; `kube_*_labels` resource counts (kube-state-metrics does not export label metrics by default); `kubelet_volume_stats_*` (no PVC stats); Istio Workload and most Mesh panels until `istio_requests_total` reaches HOME, which hy-home.k8s is investigating; galley and injection panels in Control Plane (not emitted by this Istio version).
- Grafana reads a new provider only at start, so the folder appears live after a `grafana` restart, which needs owner approval.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 32 | W92 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_compose_baseline_gates.ObservabilityDashboardContractTests | Branch | PASS | 5 tests OK: unique uids, no `__inputs`, sourced descriptions, under half shared queries, README coverage | required | - |
| E02 | 32 | W92 | method=observation; tool=Prometheus API; command=each panel query with variables resolved from live label values | Live HOME, 2026-12-03 | PASS | Queries with data: Global 28/57, Namespaces 37/51, Pods 16/40, Argo CD 40/42 (10/42 before the job mapping), Istio Mesh 3/12, Istio Workload 0/71, Istio Control Plane 12/23; the empty ones have the causes listed under Blockers and Decisions | required | - |
| E03 | 32 | W92 | method=observation; tool=Loki API; command=the four k8s-logs range queries over the last hour | Live HOME, 2026-12-03 | PASS | All return data: 10, 1, 25 and 1 series | required | - |
| E04 | 32 | W92 | method=observation; tool=Grafana; command=after merge and a grafana restart, open the Kubernetes folder | Live HOME | NOT_RUN | Waits for the merge and an approved grafana restart | required | - |
| E05 | 32 | W92 | method=observation; tool=Grafana; command=after merge and a grafana restart, open the Kubernetes folder | Live HOME, `main` `1645df092`, 2026-12-03, after `docker compose -p hy-home-infra --profile obs up -d --no-deps --force-recreate grafana` | PASS | grafana healthy; its log shows dashboard provisioning finished with no error; the owner saw the Kubernetes folder in Grafana | required | E04 |

##### Resolution Links

E05 resolves E04 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 32 | accepted | E01,E02,E03,E04,E05 | Accepted by the owner | @buenhyden |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03 ("accept criteria 32 and 33"). None remain.

#### Handoff

##### Promotion Receipt

The Grafana README.

##### Next Owner

@buenhyden.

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
