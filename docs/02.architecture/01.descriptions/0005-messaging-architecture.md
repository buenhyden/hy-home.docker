---
title: "Messaging Architecture Description"
version: "3.1.0"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-30"
artifact_id: "PROD-AD-0005"
parent_ids:
- "REQ-0006"
created: "2026-03-26"
---

# Messaging Architecture Description

## 설계 대상과 제품 경계

- **Owns:** Kafka topics, configuration and KRaft state, metrics export and
  Kafbat administration.
- **Consumes:** `01-gateway` TLS and routing, `02-auth` Keycloak identity,
  and `06-observability` metrics and logs.
- **Does not own:** the Keycloak lifecycle, OAuth2 Proxy sessions, workflow
  orchestration, producer source-of-truth data, or external connector systems.

### Purpose and Readers

`05-messaging` is the optional Kafka event-streaming boundary. The HOME
implementation has one Kafka KRaft broker, Kafbat UI, Kafka Exporter and a
topic-init job. Schema Registry and Kafka Connect (Debezium CDC) moved to the LAB
`labs/kafka-cluster` by the PROD-ADR-0022 amendment of 2026-11-10. Kafka is the sole
broker family. PROD-ADR-0022 removed the HOME broker REST proxy.

### Context

Producers and consumers reach `kafka-1`; browsers reach `kafbat-ui` through Traefik with Keycloak OIDC. The tier consumes `01-gateway` TLS and routing, `02-auth` identity, and `06-observability` metrics and logs.

### Constraints

Kafka stays OPTIONAL; see 지속 운영 문서 승격 계획. All listeners are PLAINTEXT, so sensitive or untrusted traffic is excluded until a TLS/SASL change, and Confluent edition-specific capabilities are not assumed.

## 컴포넌트 및 데이터 흐름

### Building Blocks

The HOME services are in `infra/05-messaging/kafka/docker-compose.yml` on
`kafka_net`:

- `kafka-1`, the single broker, and `kafka-exporter` (with `obs_net`).
- `kafbat-ui`, routed with `gateway-standard-chain@file` only; it configures
  neither a schema registry nor a Connect cluster.
- `kafka-init`, which declares replication factor 1.

The three-broker `lab-kafka-1/2/3` topology is a separate project in
`labs/kafka-cluster/docker-compose.yml`; its init job declares replication
factor 3. `lab-schema-registry` and `lab-kafka-connect` use the LAB brokers on
`lab_kafka_net`. Connect has no configured source connector or source database
credential in the tracked Compose. A connector requires separately approved
inputs and operation.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Kafka broker `kafka-1` on `kafka_net` | `kafka-1` | Producers and consumers | PLAINTEXT listeners (`KAFKA_LISTENER_SECURITY_PROTOCOL_MAP`); [Kafka Compose](../../../infra/05-messaging/kafka/docker-compose.yml) | Replication factor 1 gives no broker redundancy; recovery prefers producer replay or approved replication into a fresh isolated cluster. |
| Kafbat UI management route | `kafbat-ui` | Browsers through Traefik `gateway-standard-chain@file` | Native `auth.type: OAUTH2` with Keycloak `groups` mapped to `/admins` and `/users`; [PROD-ADR-0009 Selective Native OIDC](../02.decisions/0009-selective-native-oidc-for-native-auth-apps.md) | The description records no failure handling for this interface. |
| JMX and Kafka Exporter metrics | `kafka-1` and `kafka-exporter` | `06-observability` | The description links no contract for this interface. | The description records no failure handling for this interface. |
| LAB Schema Registry and Kafka Connect HTTP | `lab-schema-registry` and `lab-kafka-connect` | The description names no consumer for this interface. | [Kafka LAB Compose](../../../labs/kafka-cluster/docker-compose.yml) | LAB recovery accounts for schema subjects and the Connect configuration, offset and status topics in its brokers. |

HOME services use `kafka_net`. Kafbat exposes management through native OIDC
and role mapping. JMX and Kafka Exporter expose metrics without record payloads
or secrets. Schema Registry and Connect expose LAB-internal HTTP interfaces
without a HOME gateway route.

### Runtime Behavior

#### Normal Flow

```text
producer / consumer -> kafka-1
browser -> Traefik standard chain -> kafbat-ui -> Keycloak OIDC
```

Kafbat renders native `auth.type: OAUTH2` from its tracked template, reads the
configured client secret file, trusts the local CA and maps the Keycloak
`groups` claim to `/admins` and `/users` roles. This is the HOME HTTP management
route. LAB Schema Registry and Connect listen inside the LAB network.

#### Failure and Recovery

Replication factor 1 on one broker gives no broker redundancy (see Risks below). Recovery coordinates topic records and configs, consumer offsets and KRaft metadata, preferably by producer replay or approved replication into a fresh isolated cluster.

## 배포·운영 토폴로지

`messaging` selects the full HOME messaging stack, combined with
`infra/common-optimizations.yml` and verified statically by the registered
`infrastructure-hardening` gate in `.github/workflow-contract.yml`.
`messaging-broker` and `messaging-admin` select narrower sets; the HOME broker
stores state under `${DEFAULT_MESSAGE_BROKER_DIR}` and publishes its PLAINTEXT
EXTERNAL listener and JMX exporter on loopback only. The standalone LAB uses
`lab-kafka` with state under `${LAB_DATA_DIR}`.
The HOME broker volume is a separate bind-backed named volume.
Recovery must coordinate topic records and configs, consumer offsets and KRaft
metadata (plus Schema Registry subjects and Connect state when the LAB uses
them). The preferred path is producer replay
or approved replication into a fresh isolated cluster; raw log-directory copy
and live cluster-ID reuse are outside the architecture.

## 지속 운영 문서 승격 계획

- [Kafka guide](../../05.operations/01.guides/06.messaging-and-cdc/0036-kafka.md)
- [Messaging optimization hardening guide](../../05.operations/01.guides/06.messaging-and-cdc/0037-messaging-optimization-hardening.md)
- [Messaging optimization hardening policy](../../05.operations/02.policies/06.messaging-and-cdc/0037-messaging-optimization-hardening.md)
- [Messaging optimization hardening runbook](../../05.operations/03.runbooks/06.messaging-and-cdc/0037-messaging-optimization-hardening.md)
- [Kafka Compose](../../../infra/05-messaging/kafka/docker-compose.yml)
- [Kafka LAB Compose](../../../labs/kafka-cluster/docker-compose.yml)
- [Derived Compose image projection](../../../infra/tech-stack.versions.json)
- Consolidated and retired the former 05-Messaging Optimization Hardening Architecture Description (`PROD-AD-0016`) into this description on 2026-12-30.

Kafka stays OPTIONAL until a durable producer and consumer are named, with
workload, retention, capacity and recovery targets. Image, protocol, topology
or security changes need compatibility, license, isolated restore and rollback
evidence.

## Quality Attributes

- **Reliability:** health checks and explicit broker volumes. LAB recovery
  accounts for schema subjects and the Connect configuration, offset and
  status topics in its brokers.
- **Security:** Kafbat uses native OIDC and RBAC. Schema Registry and Connect
  stay inside the LAB network.
- **Operability:** run static rendering for the selected HOME or LAB profile.
  Confirm actual authentication, connector execution and scrape separately.
- **Observability:** JMX and Kafka Exporter metrics without record payloads or
  secrets.

### Risks

All broker, controller and host listeners are PLAINTEXT
(`KAFKA_LISTENER_SECURITY_PROTOCOL_MAP`), so sensitive or untrusted traffic is
excluded until a TLS/SASL change. Replication factor 1 on one broker gives no
broker redundancy, and the LAB's three brokers on one host give no host
availability. Confluent edition-specific capabilities are not assumed.

### Trade-offs

- All broker, controller and host listeners are PLAINTEXT, so sensitive or
  untrusted traffic is excluded until a TLS/SASL change (Risks, Constraints).
- HOME runs one broker with replication factor 1, which gives no broker
  redundancy; the LAB's three brokers on one host give no host availability
  (Risks).
- Confluent edition-specific capabilities are not assumed (Risks).
- Raw log-directory copy and live cluster-ID reuse are outside the
  architecture; recovery prefers producer replay or approved replication into
  a fresh isolated cluster (배포·운영 토폴로지).

## Related Documents

### Decisions

- [PROD-ADR-0009 Selective Native OIDC](../02.decisions/0009-selective-native-oidc-for-native-auth-apps.md)
- [PROD-ADR-0014 Kafka as the only messaging broker](../02.decisions/0014-kafka-only-messaging-broker.md)
- [PROD-ADR-0022 HOME Membership and Planned LABs](../02.decisions/0022-home-lab-membership.md)

### Requirement Mapping

- [REQ-0006 Messaging](../../01.requirements/0006-messaging.md)
