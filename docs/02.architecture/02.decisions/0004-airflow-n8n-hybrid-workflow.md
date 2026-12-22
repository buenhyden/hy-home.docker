---
title: "Airflow & n8n Hybrid Workflow Strategy"
version: "3.0.2"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-ADR-0004"
parent_ids:
- "PROD-AD-0007"
created: "2026-03-26"
---

# PROD-ADR-0004: Airflow & n8n Hybrid Workflow Strategy

## 개발 맥락과 제약

### Problem and Drivers

This document is the architecture decision record for the background and hybrid operating strategy behind adopting both Apache Airflow and n8n as workflow engines.

The project faces two different workflow needs.

1. **Complex data engineering**: ETL work that needs strict scheduling, retries, failure handling, and deep integration with the Python ecosystem.
2. **Fast API integration**: the need to quickly connect various external services (Slack, Google Sheets, etc.) with simple business logic, without writing code.

Solving both with a single solution does not work well: Airflow is too heavy for simple integrations, and n8n has limits managing complex data pipelines.

#### Sources

The confirming evidence for this decision is limited to the Architecture Description, Spec, and Operations documents linked below, and the current repository configuration. It makes no claim about runtime state without separate execution evidence.

- **PRD**: [008-workflow.md](../../01.requirements/0008-workflow.md)
- **Architecture Description**: [0007-workflow-architecture.md](../01.descriptions/0007-workflow-architecture.md)

### Decision Scope

Explicit non-goals:

- Does not standardize direct mutual calls between the two engines (done only through an API when needed).
- Does not use n8n for large-volume data processing.

## 검토한 기술 대안

### Considered Options

#### Alternative 1: Airflow Only

- Good: simple with single-engine operation, strong control.
- Bad: even simple API integrations need a lot of code, and fast UI-based edits are not possible.

#### Alternative 2: n8n Only

- Good: very fast development speed, intuitive visualization.
- Bad: complex dependency management and applying custom Python logic are difficult, and visibility into large-scale batch jobs is low.

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Alternative 1: Airflow Only | Simple with single-engine operation and strong control. | Even simple API integrations need a lot of code, and fast UI-based edits are not possible. | Not chosen because simple API integrations need a lot of code and fast UI-based edits are not possible. |
| Alternative 2: n8n Only | Very fast development speed and intuitive visualization. | Complex dependency management and custom Python logic are difficult, and visibility into large-scale batch jobs is low. | Not chosen because complex dependency management and custom Python logic are difficult and batch visibility is low. |
| Apache Airflow as Core Orchestrator with n8n as Integration Automator | Uses the optimal tool for each purpose, lowers the barrier for non-developers or AI agents (n8n) and secures data governance and traceability (Airflow). | Operational overhead from managing two kinds of engines and increased memory and CPU consumption. | A single solution does not work well: Airflow is too heavy for simple integrations, and n8n has limits managing complex data pipelines. |

Airflow only was not chosen because simple API integrations need a lot of code and fast UI-based edits are not possible. n8n only was not chosen because complex dependency management and custom Python logic are difficult and visibility into large-scale batch jobs is low.

## 선택과 근거

### Chosen Option

- Adopt **Apache Airflow** as the "Core Orchestrator", handling complex data pipelines and system batch jobs.
- Adopt **n8n** as the "Integration Automator", handling external service federation and lightweight event-driven automation.
- The root-included dev compose uses the shared `mng-valkey` and the management PostgreSQL, while service-local compose declares dedicated Airflow/n8n Valkey services, separating the operational boundary.

  At the time this sentence was written, two compose files drew that
  boundary. Afterward, retired Specs changed the compose model to
  "the root unconditionally includes all files and a profile selects", so
  `infra/07-workflow/airflow/` and `infra/07-workflow/n8n/` each have only one
  compose file. The boundary itself remains, and only the mechanism for
  drawing it changed. The `dedicated-valkey` profile starts `airflow-valkey`
  and `n8n-valkey`; if not selected, the `${AIRFLOW_VALKEY_HOST:-mng-valkey}`
  and `${N8N_VALKEY_HOST:-mng-valkey}` defaults resolve to the shared
  `mng-valkey`. The decision remains valid and only its realized form
  changed, so the sentence above is preserved as a record of its time.
  Recorded by a retired Spec.

### Authority and Effect

Decided by the owner, @buenhyden; status `accepted`. No separate approval record is linked. Effective from 2026-03-26.

## 운영 영향 및 이관 대상

### Impacts

- **Positive**:
  - Improves development and operational productivity by using the optimal tool for each purpose.
  - Lowers the barrier for non-developers (or AI agents) to participate in automation (n8n).
  - Secures strong data governance and traceability (Airflow).
- **Trade-offs**:
  - Operational overhead from managing two kinds of engines.
  - Increased resource (memory, CPU) consumption.

### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

On 2026-12-22, within the owner's request to correct stale documents, noted:
PROD-ADR-0022 decision 10 removed the `dedicated-valkey` profile; Airflow and
n8n use the shared `mng-valkey`.

No follow-up work is recorded in this decision.
