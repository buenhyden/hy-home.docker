---
title: "Capability Tiers and Quality Boundary"
version: "2.0.2"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-ADR-0011"
parent_ids:
- "PROD-AD-0009"
created: "2026-10-01"
---

# PROD-ADR-0011: Capability Tiers and Quality Boundary

## 개발 맥락과 제약

### Problem and Drivers

Tooling mixed platform operations with software verification, Communication mixed
real mail with test capture, and Laboratory grouped unrelated administration and
research capabilities by activation style. The user approved option C of a Spec retired before the P17 cutover
and its additional implementation Plan on2026-10-01. Initial registration uses
proposed status without inventing a prior lifecycle transition.

Use capability ownership, retain cohesive packages and helper jobs, preserve
runtime configuration and persistent data, and keep existing Operations IDs.
Directory placement must not imply activation order or security isolation.

#### Sources

- [PROD-AD-0009](../01.descriptions/0009-tooling-architecture.md)
- [PROD-AD-0011](../01.descriptions/0011-laboratory-architecture.md)

### Decision Scope

This decision covers the physical ownership of Tooling, Communication and Laboratory packages across capability tiers. It affects requirements and architecture descriptions, Guides, Policies and Runbooks; a package move grants no new runtime, profile, authentication exception or deployment permission.

## 검토한 기술 대안

### Considered Options

- A: retain the current directories and clarify navigation only.
- B: move six packages/eight labels into existing capability tiers.
- C: establish a Quality capability and relocate twelve packages/sixteen labels.

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| A: retain the current directories and clarify navigation only | The ADR records no benefit for this option. | Leaves the mixed capability ownership in place. | The ADR records no reason for not choosing this option. |
| B: move six packages/eight labels into existing capability tiers | The ADR records no benefit for this option. | The ADR records no cost or risk for this option. | The ADR records no reason for not choosing this option. |
| C: establish a Quality capability and relocate twelve packages/sixteen labels | Adds a Quality capability for software verification and retains cohesive packages while keeping existing Operations IDs. | Future container recreation must account for relocated source mounts (Follow-up). | The user approved option C of a Spec retired before the P17 cutover on 2026-10-01; the record gives no comparative reason for choosing option C. |

Option A leaves the mixed capability ownership in place and only clarifies navigation. Option B moves six packages/eight labels into existing capability tiers. Option C adds a Quality capability for software verification and relocates twelve packages/sixteen labels, retaining cohesive packages while keeping existing Operations IDs. The record gives no comparative reason for choosing option C.

## 선택과 근거

### Chosen Option

Adopt C. `11-quality` owns k6, Locust, WireMock, Pact Broker, SonarQube, Conftest
and Mailpit. `09-platform-ops` retains OpenTofu, Registry, Renovate and
Restic. `10-communication` retains Stalwart and its configuration helper.
Move Dozzle to Observability, RedisInsight to Data, Open Notebook with nested
SurrealDB and MLflow with its provisioner to AI, and JupyterLab to Analytics.
Remove the retired Laboratory directory after transferring its useful navigation.

Great Expectations remains Analytics data quality; Quality owns software
verification. Restic remains cross-platform backup orchestration. Shared profile
names, host paths and every service, network and volume identity remain intact.
Only approved source paths, tier labels and Conftest's exact entrypoint script
path change. This record did not change the storage/processing decision of the earlier capability ADR, retired before the P17 cutover.

The user subsequently approved the Platform Operations naming amendment.
The retained five platform lifecycle packages use `09-platform-ops` and nine
`platform-ops` labels; existing Compose profiles, including tooling, remain intact.
The tracked Restic unit source path follows the move; installed-unit refresh
is a separately controlled operational handoff.

### Authority and Effect

Decided by the owner, @buenhyden; status `accepted`. Problem and Drivers records that the user approved option C and its implementation Plan, both of a Spec retired before the P17 cutover, on 2026-10-01. The acceptance date is not recorded; the option C approval is dated 2026-10-01.

## 운영 영향 및 이관 대상

### Impacts

Requirements and architecture descriptions retain their issued logical obligations
across the new physical owners. Existing Guide, Policy and Runbook identities
stay stable; active links, hardening dispatch and derived inventories follow the
move. Dozzle keeps a leaf Compose file. A package move grants no new runtime,
profile, authentication exception or deployment permission.

### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

Future container recreation must account for relocated source mounts. Runtime,
image builds, deployment and data recovery need separately scoped authorization;
static source acceptance does not prove their success.

#### Compliance

Require exact before/after public-model comparison, source-content preservation,
retained hardening controls and negative regressions, current document contracts,
and independent read-only review. Record actual outcomes in the existing Tasks.
