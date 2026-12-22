---
title: "HOME Membership and Planned LABs"
version: "2.0.3"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-ADR-0022"
parent_ids:
- "PROD-AD-0004"
- "PROD-AD-0009"
- "PROD-AD-0011"
- "PROD-AD-0012"
- "PROD-AD-0015"
- "PROD-AD-0020"
- "PROD-AD-0021"
created: "2026-11-09"
---

# PROD-ADR-0022: HOME Membership and Planned LABs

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

HOME is the set of services the root `docker-compose.yml` includes; they are
the always-on tier members. A LAB is a standalone package under `labs/<name>/`
with its own entrypoint, README and `promotion.yaml`; it is never
root-included, uses LAB-only profiles and the isolated `${LAB_DATA_DIR}` root,
and becomes HOME only through the LAB promotion policy (POL-0107). A retired Spec
moved the analytics engines into LABs.

On 2026-11-09 the owner decided which services leave HOME. Services that are
stopped or never created in the root include still widen the HOME attack
surface, hardening checks, secret catalog and update ledgers without being
used. This record replaces a retired ADR (HOME Tiers versus LABs), keeps every rule
of it that is not changed below, and states the target HOME membership after
the follow-up moves. Until each move lands, the root includes remain the
source of truth for what HOME contains.

Target HOME members by tier, after the follow-up moves:

| Tier | HOME members |
| --- | --- |
| `04-data` | dev-db, mng-db, qdrant, redisinsight, seaweedfs |
| `05-messaging` | kafka-1, kafka-exporter, kafbat-ui (on demand through the messaging profiles) |
| `06-observability` | LGTM stack, Alloy and the other observability services, including pushgateway; dozzle |
| `07-workflow` | airflow, n8n |
| `08-ai` | crawl4ai, mlflow, ollama |
| `09-platform-ops` | opentofu, registry, renovate, restic |
| `10-communication` | none |
| `11-quality` | conftest, k6, mailpit |
| `12-analytics` | none |
| `13-experience` | none (storybook moved to a LAB on 2026-12-10) |

Planned LABs, pending until each move lands under `labs/<name>/`: neo4j,
pact-broker and wiremock.
Until its move merges, each still runs from its root include.

Existing LABs: cassandra, couchdb, dbt, jupyterlab, kafka-cluster (with Schema
Registry and Kafka Connect), lakehouse (Flink,
Spark, Trino, Great Expectations), locust, mongodb, open-notebook (with its
surrealdb), open-webui, opensearch-cluster,
postgresql-ha, sonarqube, stalwart, storybook (moved from HOME on 2026-12-10),
superset, terrakube and valkey-cluster.

Drivers:

- HOME should contain only services that run every day, so its security and
  operations surface stays small.
- Experimental, clustered or heavy services need a place that cannot change
  HOME by accident.
- Tier placement follows capability, not activation style.
- Hardening gates must protect what exists, at the path where it exists.
- Stopped or never-created services in the root include widen the HOME attack
  surface, hardening checks, secret catalog and update ledgers without use.
- LABs give optional stacks an explicit, isolated home; promotion back to HOME
  stays possible through POL-0107.

###### Sources
<!-- core-payload-level:5 -->

Evidence is the owner decisions of 2026-11-09 and 2026-11-10, the root Compose includes, `labs/`, and
`scripts/hardening/check-all-hardening.sh`. No runtime state is claimed.

- [PROD-AD-0004 Data architecture](../01.descriptions/0004-data-architecture.md)
- [PROD-AD-0009 Platform operations and verification](../01.descriptions/0009-tooling-architecture.md)
- [PROD-AD-0011 Administration and experimentation](../01.descriptions/0011-laboratory-architecture.md)
- [PROD-AD-0012 Data analytics](../01.descriptions/0012-data-analytics-architecture.md)
- [PROD-AD-0015 Data hardening](../01.descriptions/0015-data-optimization-hardening-architecture.md)
- [PROD-AD-0020 Platform operations and quality hardening](../01.descriptions/0020-tooling-optimization-hardening-architecture.md)
- [PROD-AD-0021 Admin and experiment tools hardening](../01.descriptions/0021-laboratory-optimization-hardening-architecture.md)
- [REQ-0005 Data analytics](../../01.requirements/0005-data-analytics.md)
- [PROD-ADR-0012 DEV TimescaleDB and load tools](0012-dev-timescale-influx-retirement-and-load-tools.md)
- [POL-0094 Lakehouse](../../05.operations/02.policies/15.labs/0094-lakehouse.md)
- [POL-0107 LAB promotion](../../05.operations/02.policies/15.labs/0107-lab-promotion.md)
- [RUN-0057 Open WebUI LAB and HOME retirement](../../05.operations/03.runbooks/15.labs/0057-open-webui.md)

###### Decision Scope
<!-- core-payload-level:4 -->

This decision covers which services belong to HOME (the root Compose includes)
and which are LABs under `labs/<name>/`, by tier, and the planned moves listed
above. Runtime retirement of a moved service is left to separately approved
steps.

#### 검토한 기술 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

- Keep heavy and alternative services as opt-in profiles inside HOME tiers:
  rejected; profiles share the root project, data root and networks, so an
  experiment can change HOME.
- One ADR per tier restating HOME and LAB membership: rejected; the rule is the
  same for every tier and would be repeated nine times.
- Keep a retired ADR as is: rejected; idle members keep their cost in hardening,
  secrets and update ledgers.
- Delete the idle services outright: rejected for the standalone ones; the
  owner wants them available as LABs.
- Move every stopped service, including job-style tools: rejected; opentofu,
  renovate, conftest, k6 and restic are jobs, not idle services, and the
  provisioners are sidecars of HOME services.
- One boundary rule, HOME by root include and LAB by `labs/`, with tier
  capability ownership, promotion by policy and the membership changes
  below: selected.

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep heavy and alternative services as opt-in profiles inside HOME tiers | The ADR records no benefit for this option. | Profiles share the root project, data root and networks, so an experiment can change HOME. | Rejected; profiles share the root project, data root and networks, so an experiment can change HOME. |
| One ADR per tier restating HOME and LAB membership | The ADR records no benefit for this option. | The rule is the same for every tier and would be repeated nine times. | Rejected; the rule is the same for every tier and would be repeated nine times. |
| Keep a retired ADR as is | The ADR records no benefit for this option. | Idle members keep their cost in hardening, secrets and update ledgers. | Rejected; idle members keep their cost in hardening, secrets and update ledgers. |
| Delete the idle services outright | The ADR records no benefit for this option. | The owner would lose the standalone services the owner wants available as LABs. | Rejected for the standalone ones; the owner wants them available as LABs. |
| Move every stopped service, including job-style tools | The ADR records no benefit for this option. | It would move opentofu, renovate, conftest, k6 and restic, which are jobs rather than idle services, and the provisioners, which are sidecars of HOME services. | Rejected; opentofu, renovate, conftest, k6 and restic are jobs, not idle services, and the provisioners are sidecars of HOME services. |
| One boundary rule, HOME by root include and LAB by `labs/`, with tier capability ownership, promotion by policy and the membership changes | HOME's surface is the root include list, experiments cannot reach HOME data or profiles by accident, and HOME carries fewer idle members. | An analytics or clustered workload needs a LAB start or promotion before use, each move touches many surfaces so it is one change per move, and LAB hardening checks in tier functions must follow each move. | Selected; HOME should contain only services that run every day, and LABs give optional stacks an explicit, isolated home with promotion through POL-0107. |

- Negative: an analytics or clustered workload needs a LAB start or a promotion
  before use.
- Negative: each move touches POL-0078 profiles, Traefik routes, the OpenBao
  secret catalog, security-update ledgers, docs, dashboards and scrapes, and
  pinning tests, so it is one change per move.
- Negative: hardening checks for LAB sources still run in tier functions,
  which must follow each move.

#### 선택과 근거

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

1. HOME is exactly the root Compose includes. A tier owns its HOME members by
   capability; tier numbers are a namespace, not start order or an isolation
   guarantee.
2. A LAB lives in `labs/<name>/`, is never root-included, uses LAB-only
   profiles and `${LAB_DATA_DIR}`, and joins HOME only through POL-0107.
3. Data owns storage: dev-db (with DEV TimescaleDB for time series, PROD-ADR-0012),
   mng-db, qdrant, redisinsight and the shared seaweedfs. neo4j becomes a LAB.
   The single-node HOME opensearch is retired, not moved, because
   `labs/opensearch-cluster` covers search experiments. Clustered and
   alternative stores (postgresql-ha, valkey-cluster, opensearch-cluster,
   cassandra, couchdb, mongodb) are LABs.
4. Analytics owns processing and has no HOME member. The engine choice stands:
   Flink for streaming, Trino for SQL over Iceberg on SeaweedFS, Spark for table
   maintenance and batch, Great Expectations for data quality, Superset, dbt on
   PostgreSQL and JupyterLab, all as LABs. ksqlDB and StarRocks are not adopted;
   adding an engine for the same role needs a new ADR. Unauthenticated engine
   APIs bind only to loopback (POL-0094).
5. Platform Operations owns OpenTofu (IaC), the OCI registry, Renovate and
   Restic. Terrakube becomes a LAB; it is the largest move and may come last.
   Syncthing stays withdrawn.
6. Quality owns software verification: conftest, k6 (the default load tool)
   and Mailpit. Pact Broker and WireMock become LABs, as do Locust and
   SonarQube.
   Communication owns no HOME member; Stalwart is a LAB
   ([PROD-ADR-0016](0016-mailpit-home-stalwart-lab.md)).
7. Admin UIs are reached only through Traefik, never by direct host ports, and
   keep these boundaries: RedisInsight behind
   `gateway-standard-chain` with `sso-errors`, `sso-auth` and an admin
   `ipAllowList`; Dozzle behind the chain and an admin
   allowlist with its own Keycloak OIDC and a read-only Docker socket.
8. `scripts/hardening/check-all-hardening.sh` per tier and the CI
   `infrastructure-hardening` job guard HOME members. A new service adds its
   checks to its tier. A LAB's checks run against its `labs/` source; moving a
   service between HOME and LAB moves its checks in the same change.
9. These leave HOME and become LABs under `labs/<name>/`: comfyui (08-ai),
   neo4j (04-data), open-notebook with its surrealdb (08-ai), pact-broker and
   wiremock (11-quality), and terrakube (09-platform-ops). Each move is its
   own later change under the LAB promotion policy (POL-0107) and carries its hardening
   checks. Until a move lands, the service stays as the root include has it.
10. HOME opensearch (04-data) is retired. kafka-rest-proxy (05-messaging) is
    removed: it has no consumer and no native authentication. The dedicated
    per-app Valkey and exporter sets for airflow, n8n and oauth2-proxy
    (`dedicated-valkey` profile, never created in HOME) are removed.
11. These stay in HOME: the Kafka stack (kafka-1, kafka-exporter,
    kafbat-ui; on demand through the messaging profiles), qdrant, redisinsight, dev-db, mng-db, seaweedfs, crawl4ai,
    mlflow, ollama, opentofu, registry, renovate, restic,
    conftest, k6, mailpit, and the observability services including
    pushgateway.
12. HOME services keep the `template-stateful-*` and `template-infra-*`
   inheritance. HA, lifecycle and recovery drills, OpenTofu drift detection,
   Terrakube audit, registry signing, load-test standardization, Dozzle scope,
   admin session and RedisInsight audit policies proceed in phases through
   approved policy and runbook changes.
13. open-webui (08-ai) leaves HOME and is the LAB `labs/open-webui/` (amendment
    of 2026-11-10), with native Keycloak OIDC, no gateway route, a LAB-only
    client secret and its hardening checks against the `labs/` source.
14. schema-registry and kafka-connect (05-messaging) leave HOME and run in the LAB
    `labs/kafka-cluster/` (amendment of 2026-11-10). `debezium-db-provision` and its
    Debezium assets are removed; the Kafka broker stays the only broker (PROD-ADR-0014).
15. terrakube (09-platform-ops) leaves HOME and is the LAB `labs/terrakube/`
    (amendment of 2026-11-26), with its own PostgreSQL, Valkey and local
    Terraform state, no Docker socket, no gateway route, a LAB-only OIDC client
    and its hardening checks against the `labs/` source.

###### Authority and Effect
<!-- core-payload-level:4 -->

Decided by the owner, @buenhyden; status `accepted`. The owner decided on
2026-11-09 which services leave HOME and accepted this decision on 2026-11-09;
the owner amended it on 2026-11-10 (open-webui, Kafka CDC, Airflow Flower). No
separate approval record is linked. Effective from 2026-11-09.

###### Supersession
<!-- core-payload-level:5 -->

This record replaces a retired ADR and, through it, six earlier ADRs; a retired ADR is
deleted in the same change (WS-ADR-0007). Each one's still-valid decisions carry
forward below.

- A retired ADR (HOME Tiers versus LABs, accepted 2026-11-06) defined HOME as the
  root Compose includes and a LAB as a `labs/<name>/` package promoted only by
  POL-0107, with capability ownership per tier, the analytics engine choice,
  admin-UI boundaries and hardening checks that move with a service. It
  rejected profiles inside HOME tiers (they share the root project, data root
  and networks), and one ADR per tier (the rule would repeat nine times). It
  selected one boundary rule, root include for HOME and `labs/` for LAB. Its
  consequences: a small readable HOME, experiments isolated from HOME data, a
  LAB start or promotion before use, and tier hardening functions that follow
  each move. Its HOME member table listed neo4j, opensearch, comfyui,
  open-notebook, terrakube, pact-broker and wiremock, which this record
  changes. It did not name kafka-rest-proxy or the per-app Valkey trios.

- A retired ADR selected the tooling stack: OpenTofu with Terrakube for IaC,
  SonarQube for code quality, k6 as the default load tool with Locust as an
  optional LAB (after PROD-ADR-0012), an OCI Distribution registry, and the
  withdrawal of Syncthing; admin UIs behind gateway and SSO, not assumed for CLI
  or registry protocols; persistence not counted as backup. It named no
  rejected candidates. SonarQube is now a LAB.
- A retired ADR ordered the tooling hardening: the gateway and SSO chain on the
  SonarQube and Terrakube routers, an explicit `infra_net` boundary, a
  locust-worker healthcheck, k6 volume alignment, and the
  `check-all-hardening.sh 09-platform-ops 11-quality` gate, with OpenTofu drift
  detection, Terrakube audit, registry signing, a SonarQube quality gate and
  k6/Locust standardization in phases. Locust and SonarQube are now LABs, and
  `infra_net` is replaced by segmented networks
  ([PROD-ADR-0017](0017-segmented-per-flow-networks.md)).
- A retired ADR ordered the laboratory hardening: no direct host ports for admin
  dashboards, `gateway-standard-chain + ipAllowList + sso-errors + sso-auth` on
  every laboratory router, a read-only Docker socket for Dozzle, an
  allowlist, large-body and SSO boundary for Open Notebook with Docker Secret
  credentials, the `check-all-hardening.sh 04-data 06-observability 08-ai`
  gate, and phased dashboard expiry, Dozzle scope, admin session and
  RedisInsight audit policies. The laboratory tier no longer exists; Dozzle
  and Open Notebook do not use `sso-auth` (native OIDC and an application
  password instead).
- A retired ADR replaced the retired ADR's specialized engines after the lakehouse
  acceptance of 2026-09-24: OpenSearch for log and search, Flink for SQL stream
  processing between Kafka and Iceberg, Trino for SQL over Iceberg on
  SeaweedFS, no ksqlDB or StarRocks, time series handed to DEV TimescaleDB by
  PROD-ADR-0012. It rejected keeping ksqlDB and StarRocks beside Flink and Trino, and
  Spark alone. The engines now run in the lakehouse LAB (`lab-lakehouse`
  profile, checkpoints under `${LAB_DATA_DIR}`), not in a `lakehouse` HOME
  profile.
- A retired ADR replaced the retired ADR's 04-data hardening: Compose contracts protected
  by `check-all-hardening.sh 04-data` and CI, new services adding their own
  checks, HA, lifecycle and recovery drills through approved procedures, and the
  `template-stateful-*` / `template-infra-*` inheritance model. It rejected an
  all-at-once HA expansion and documentation-only changes. Its items for
  supabase healthchecks, the `valkey-cluster-exporter` secret path and a
  SeaweedFS expose-token check no longer match: supabase was a LAB removed by
  owner decision on 2026-11-06, the Valkey cluster is a LAB with its own
  `lab_valkey_password`, and the gate has no expose-token check.
- A retired ADR split storage from processing: Data kept the stores,
  Analytics took Flink, Spark, Trino, Great Expectations, Superset and dbt,
  SeaweedFS stayed shared, dbt stayed on PostgreSQL, and tier numbering is a
  namespace, not start order or isolation. It rejected keeping eight Data
  categories and flattening all seventeen packages. Its Data list included
  supabase, the PostgreSQL and Valkey clusters, Cassandra, CouchDB and MongoDB;
  the others are LABs now (supabase was removed on 2026-11-06), and Analytics
  has no HOME member.
- [PROD-ADR-0011](0011-capability-tiers-and-quality-boundary.md) stays accepted and is not replaced: a
  completed Task links to it, and a completed Task body cannot change (owner
  decision, 2026-11-06). Its capability tiers still hold. Where it placed
  Locust and SonarQube in Quality, Stalwart in Communication and JupyterLab in
  Analytics, this record governs: those four are LABs now.

#### 운영 영향 및 이관 대상

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

- Positive: HOME's surface is the root include list, readable in one file.
- Positive: experiments cannot reach HOME data or profiles by accident.
- Positive: fewer idle members in HOME hardening, the secret catalog and the
  update ledgers.
- Reversibility: a LAB returns to HOME through POL-0107.

###### Follow-up
<!-- core-payload-level:4 -->

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

On 2026-12-22, within the owner's request to correct stale documents, the
planned and existing LAB lists were updated (comfyui was retired instead of
moved, PROD-ADR-0023) and the Open Notebook clause that the 2026-12-05
amendment already removed was deleted from decision 7. The owner, @buenhyden,
also decided that a LAB uses LAB-only profiles whose names need no `lab-`
prefix, because nine LABs already use other names.

One change per move (comfyui, neo4j, open-notebook with surrealdb,
pact-broker, wiremock, terrakube), plus the opensearch retirement and the
kafka-rest-proxy and `dedicated-valkey` removals; each updates POL-0078
profiles, Traefik routes, the OpenBao secret catalog, security-update ledgers,
docs, dashboards and scrapes, and pinning tests. Requirement and description text that still places a LAB in a HOME tier is reconciled by its owners.
The open-webui move (decision 13) landed with its amendment on 2026-11-10;
stopping and removing the HOME container, handling its volume, and the
Keycloak client and DNS cleanup are separate approved runtime steps owned by
RUN-0057. The terrakube move (decision 15) landed with its amendment on
2026-11-26; dropping the HOME role, database and bucket and any Keycloak or DNS
entry are separate approved runtime steps owned by RUN-0069.

###### Amendment of 2026-11-10: open-webui
<!-- core-payload-level:5 -->

The owner amended this record on 2026-11-10 to move open-webui out of the HOME
`08-ai` tier into the standalone LAB `labs/open-webui/`. The evidence, with no
user content or secret recorded:

- Use: one user, one chat, last activity 2026-10-26, no files and no knowledge
  entries.
- Dependents: none. Only operations documents and the OpenBao Agent template
  referred to it.
- Duplicated roles: local-LLM chat is served by Hermes (Telegram and its SSO
  dashboard) and by the n8n Assistant and Agents on the same Ollama; web search
  by the n8n Assistant through SearXNG (open-webui web search was off); RAG by
  Qdrant with n8n, with open-notebook as a planned LAB (the open-webui vector
  store was unused); speech-to-text by Hermes local faster-whisper `base`.
  `ENABLE_OPENAI_API` was false and nothing consumed an OpenAI-compatible API
  from it.
- Cost: a 16.5 GB image, about 840 MiB RSS, an OIDC client secret, a Traefik
  router and recurring Renovate updates. Its bundled PyTorch cu128 build has no
  sm_61 kernels, so it cannot use the HOME GTX 1060; the GPU stays with Ollama.

This is the same rationale as the other planned LABs: an unused service widens
the attack surface, hardening checks, secret catalog and update ledgers. The
move landed in the same change as this amendment; the running HOME container
and its volume are left for separately approved retirement steps.

###### Amendment of 2026-11-10: Kafka CDC (kafka-connect and schema-registry)
<!-- core-payload-level:5 -->

The owner amended this record on 2026-11-10 to move the Debezium change-data-capture
path, `kafka-connect` and `schema-registry`, out of the HOME `05-messaging` tier into
the existing LAB `labs/kafka-cluster/` (`lab-kafka-connect`, `lab-schema-registry`).
The Kafka broker stays the only broker ([PROD-ADR-0014](0014-kafka-only-messaging-broker.md));
kafka-1, kafka-init, kafka-exporter and kafbat-ui stay in HOME. The evidence, with no
user content or secret recorded, read on 2026-11-10 (also recorded by a Spec Task retired before the P17
cutover):

- Use: Connect has 0 connectors, Schema Registry 0 subjects, Kafka has zero consumer
  groups, and the topics `application-logs` and `infra-events` hold 0 messages.
- Source: the CDC source database `platform_dev` does not exist in HOME, so the
  tracked connector could not run.
- Cost: about 650 MiB RSS, two Traefik routers, two ingress networks, a Debezium
  replication secret (PG-025), a built Connect image and a provisioning job
  (`debezium-db-provision`) in the HOME update ledgers and hardening checks.

The move landed in the same change as this amendment. `labs/kafka-cluster` gains
Schema Registry and Connect on its internal `lab_kafka_net` against the three LAB brokers;
no connector, source database or credential is declared there, so a connector is an
operator step. `debezium-db-provision`, its provisioning SQL, the connector sample and
the Connect secret renderer were removed (Git history keeps them), kafbat-ui no longer
configures a schema registry or a Connect cluster, and the profiles `cdc`,
`messaging-schema` and `messaging-connect` are retired from POL-0078. The running HOME
containers, images, the `kafka-connect-data` volume and the Debezium secret file are left
for separately approved retirement steps.

###### Amendment of 2026-11-10: Airflow Flower becomes opt-in
<!-- core-payload-level:5 -->

The owner also decided on 2026-11-10 that Airflow `flower` (Celery monitoring UI) no longer
starts with HOME. It stays in `infra/07-workflow/airflow/` but moves from the `workflow` and
`workflow-airflow` profiles to the opt-in profile `airflow-flower` (POL-0078, capability). The
evidence, with no content recorded: 0 requests in 7 days, while the Airflow UI, the worker
healthcheck and the statsd metrics already cover task and worker state. Its Grafana dashboard
stays; the Prometheus job `flower` carries `expected_state: "off"` so
`PrometheusInfraTargetsMissing` stays silent until Flower is started and the label is set to
`on`. The HOME `07-workflow` members (airflow, n8n) do not change. The running `flower`
container is left for a separately approved retirement step.

###### Amendment of 2026-11-26: terrakube
<!-- core-payload-level:5 -->

The owner amended this record on 2026-11-26 to land the terrakube move of
decision 9. The evidence: no Terrakube container had run
in HOME, its HOME database held no data (the size of an unused one), and its
mng-valkey login had no ACL user. The owner chose a self-contained LAB with its
own PostgreSQL, Valkey and local Terraform state, no Docker socket on the
executor, loopback ports with a LAB-only Keycloak client and no gateway route,
and the retirement of the HOME role, database, `tfstate` bucket, S3 identity
and secrets from source. Decision 7 no longer lists Terrakube behind the
gateway chain, because the LAB has no route.

###### Amendment of 2026-12-05: opensearch retirement and open-notebook
<!-- core-payload-level:5 -->

The owner landed decisions 9 and 10 for these two members on 2026-12-05.
The single-node HOME opensearch and its Dashboards left
the root include list with their secrets, gateway middleware and observability
references; `labs/opensearch-cluster` now carries the build and configuration
files it had borrowed, and its promotion record changed from `replace-same` to
`add`. open-notebook with its surrealdb moved to the self-contained
`labs/open-notebook` LAB with its own network, data root and LAB secret copies,
loopback-by-default ports and no gateway route. Decision 7 no longer lists
Open Notebook behind the gateway chain. HOME data from both services stays on
disk until the owner decides its disposal.

###### Compliance
<!-- core-payload-level:5 -->

The root include list, `labs/<name>/promotion.yaml`, POL-0107 and
`check-all-hardening.sh` enforce the boundary; `tests/validation/test_infra_tier_layout.py`
fails on a renamed or retired tier.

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
