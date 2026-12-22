---
title: "Kafka as the Only Messaging Broker"
version: "2.0.2"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-ADR-0014"
parent_ids:
- "PROD-AD-0005"
- "PROD-AD-0016"
created: "2026-11-06"
---

# PROD-ADR-0014: Kafka as the Only Messaging Broker

## 개발 맥락과 제약

### Problem and Drivers

The platform once planned two brokers: Kafka for event streams and RabbitMQ
for task queues, with RabbitMQ kept behind an opt-in `messaging-option`
profile. The current tree has no RabbitMQ runtime. `infra/05-messaging/`
holds only `kafka/`, no Compose file defines a RabbitMQ service, and the root
Compose includes only `infra/05-messaging/kafka/docker-compose.yml`. Kafka
runs in KRaft mode (`KAFKA_PROCESS_ROLES: 'broker,controller'`). A
multi-broker Kafka cluster exists only as the `labs/kafka-cluster` LAB.

- One broker is one image set, one security review and one set of operations
  documents.
- No current consumer needs AMQP routing; workflow queues use Valkey through
  the Airflow and n8n packages.
- Accepted decisions must describe the tree as it is.

#### Sources

Evidence is the current repository configuration and
`scripts/hardening/check-all-hardening.sh` (`check_05_messaging`). No runtime
state is claimed.

- [REQ-0006 Messaging](../../01.requirements/0006-messaging.md)
- [PROD-AD-0005 Messaging architecture](../01.descriptions/0005-messaging-architecture.md)
- [PROD-AD-0016 Messaging hardening](../01.descriptions/0016-messaging-optimization-hardening-architecture.md)
- [PROD-ADR-0009 Selective native OIDC](0009-selective-native-oidc-for-native-auth-apps.md)
- [POL-0107 LAB promotion](../../05.operations/02.policies/15.labs/0107-lab-promotion.md)

### Decision Scope

This decision covers the messaging broker of HOME and the 05-messaging tier.
Redis Pub/Sub and cloud messaging services stay out of scope.

## 검토한 기술 대안

### Considered Options

- Keep the two-broker decision and restore RabbitMQ as an opt-in profile:
  rejected; it reintroduces a runtime no consumer uses.
- RabbitMQ only: rejected; it lacks Kafka's replay and partitioned retention
  for event and log streams.
- Kafka as the only broker, with task-queue needs met by the workflow
  packages' own Valkey: selected.

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep the two-broker decision and restore RabbitMQ as an opt-in profile | The ADR records no benefit for this option. | It reintroduces a runtime no consumer uses. | Rejected; it reintroduces a runtime no consumer uses. |
| RabbitMQ only | The ADR records no benefit for this option. | It lacks Kafka's replay and partitioned retention for event and log streams. | Rejected; it lacks Kafka's replay and partitioned retention for event and log streams. |
| Kafka as the only broker, with task-queue needs met by the workflow packages' own Valkey | One broker to operate and secure, the messaging documents describe one runtime, and the hardening gate already checks the only broker. | A future need for AMQP-style routing or per-message acknowledgement needs a new decision and runtime. | Selected; no current consumer needs AMQP routing, workflow queues use Valkey through the Airflow and n8n packages, and accepted decisions must describe the tree as it is. |

- Trade-off: a future need for AMQP-style routing or per-message
  acknowledgement needs a new decision and runtime.

## 선택과 근거

### Chosen Option

1. Apache Kafka in KRaft mode, without ZooKeeper, is the only messaging broker
   in HOME. It carries event streams that need ordering, retention and replay.
2. RabbitMQ is not part of the platform. Adding a task-queue broker needs a new
   ADR.
3. A multi-broker Kafka topology stays in the `labs/kafka-cluster` LAB until
   the owner promotes it under the LAB promotion policy (POL-0107).
4. The messaging management UI (Kafbat UI) sits behind
   `gateway-standard-chain@file`, with native OIDC as decided in
   [PROD-ADR-0009](0009-selective-native-oidc-for-native-auth-apps.md); its image
   tags are pinned, never floating.
5. `scripts/hardening/check-all-hardening.sh 05-messaging` and the CI `leaf.infrastructure-hardening` gate guard these items. Catalog expansion (DLQ,
   reprocessing, HA) proceeds in phases through policy, guide and runbook
   approval.

### Authority and Effect

Decided by the owner, @buenhyden; status `accepted`. No separate approval
record is linked. Effective from 2026-11-06.

#### Supersession

This record replaces two accepted ADRs, deleted in the same change (WS-ADR-0007);
both are historical and non-authoritative:

- A retired ADR selected Kafka as the primary event backbone and RabbitMQ as the
  lightweight task queue, adopted KRaft mode, and rejected a Kafka-only and a
  RabbitMQ-only stack. Its Kafka and KRaft decisions carry forward here; its
  RabbitMQ selection is withdrawn.
- A retired ADR ordered the 05-messaging hardening (the gateway chain on the
  management router, pinned `kafka-ui` image tags, dev Compose path
  consistency, a messaging hardening check and CI job) and kept RabbitMQ on
  the opt-in `messaging-option` profile, with catalog expansion in phases. Its
  hardening and phased-expansion decisions carry forward; the RabbitMQ item is
  withdrawn.

## 운영 영향 및 이관 대상

### Impacts

- Positive: one broker to operate and secure; the messaging documents describe
  one runtime.
- Positive: the hardening gate already checks the only broker.

### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

Messaging requirement and description text that still names RabbitMQ is
reconciled by its owners.

#### Compliance

`check_05_messaging` in `scripts/hardening/check-all-hardening.sh` checks the
gateway chain and Kafbat native OIDC labels.

On 2026-12-22 noted: Firecrawl (`infra/08-ai/firecrawl`) runs its own private
`firecrawl-rabbitmq` on its internal network. It is an application dependency,
not a platform broker; Kafka stays the only shared messaging broker.
