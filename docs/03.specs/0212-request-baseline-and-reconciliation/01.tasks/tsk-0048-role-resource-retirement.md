---
title: "Role, Resource and Retirement Input Task"
version: "0.4.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0212-TSK-0048"
parent_ids:
- "SPEC-0212-PLAN-0001"
created: "2026-11-03"
---

# Role, Resource and Retirement Input Task

## Scope

### Objective and Parent

#### Objective

Implement the approved local P09 source and synthetic-checking work. Record
the fifteen requested role comparisons, preserve valid default and optional
composition, bind common-control and resource evidence to canonical public
inputs, reuse accepted storage placement, and reject unsafe retirement inputs.
This is not the historical SPEC-0204 P09 Wiki-preparation Task.

- [Spec](../spec.md)
- [Plan](../plan.md)
- Workspace inventory: DATA-0096, retired 2026-11-14; Git history keeps it
- [Common profile policy](../../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md)
- [Host storage placement policy](../../../05.operations/02.policies/10.platform-and-backup/0102-host-storage-placement.md)

### Inputs and Authority

The direct P09 plan authorizes public-source documentation, implementation,
synthetic fixtures and local checks. It excludes service recreation, host
configuration, storage movement, actual deletion, Secret access, external
repositories and remote integration. Host metadata and a short usage sample
are read-only observations only; they do not establish a new resource limit,
capacity, RPO/RTO, peak load, energy budget, recovery or operational PASS.

The observed clean starting HEAD was
`d2ff343d51809f9472e9e12a4d717956947a8d5b`. The supplied dependencies package
was unavailable, so a complete historical crosscheck is not claimed. Historical
SPEC-0204 P09 remains the Wiki-preparation record. SPEC-0218 common controls
and the SPEC-0246 C1–C6 acceptance, now summarized in the POL-0102
Traceability, remain authoritative at their recorded actor, environment and
criterion scope.

#### Read-only host observation

At `2026-11-03T08:06:58+09:00`, a read-only Docker query reported Docker Root
Dir `/home/hyunyoun/storage/docker-root/docker` and one instantaneous selected
container sample: Prometheus 3.31% CPU, 445.4 MiB/2 GiB and 10 PIDs; Tempo
1.65%, 227.1 MiB/2 GiB and 11 PIDs; Loki 5.57%, 232.3 MiB/2 GiB and 12 PIDs;
Alloy 0.79%, 173.4 MiB/512 MiB and 11 PIDs; Pyroscope 0 B/0 B and 0 PIDs.
No raw log was retained. This is neither a complete host census nor evidence
of declared limit correctness, health, use, peak demand, storage placement,
RPO/RTO, energy cost or a runtime acceptance result.

## Execution Log

### Work Performed

#### Single-writer leases

| Scope | Single writer | Independent review | Boundary |
| --- | --- | --- | --- |
| Current Task, SPEC/Plan, DATA-0096 and P09 policy clarifications | `/root/p09_docs` | independent document reviewer | This Task and explicitly listed public documentation only |
| Compose control and exception provenance | `/root/p09_controls` | independent IaC/security reviewer | `scripts/validation/compose_controls.py` and direct tests |
| Retirement input parser | `/root/p09_retire` | independent code/security reviewer | `scripts/lib/ops/retire_materials.py` and direct tests |
| Resource assessment binding | `/root/p09_resource` | independent code/IaC reviewer | `scripts/lib/ops/root_resource_assessment.py` and direct tests |
| QA and CI registration | named QA/CI writer | independent reviewer | No selector or protection weakening |

The public-document baseline fingerprints were SPEC
`88b17555311e04dbddc210ddeb473ad1a621c56223d1e6d155185dd52ee73d7b`, Plan
`00f2f65d77c36c0c3b7e8b91a1cd3863ceaf78d6169ea45cd4f0e154741266d4`, DATA
README `e7a80b0e7c922b28a76c2d8e4a8a0278e175c8865226a0589741a60d81061517` and
DATA payload `7638992aef2681af307ef36cf5db2276cdcf0d85fce2896d34bf2a65df2f663f`.
They identify source only and do not prove runtime state.

#### Fifteen role dispositions

`DATA-0096` service and connection rows were the public declaration evidence;
the table does not upgrade a declaration, fixture, profile or historical record
into an operating consumer. An `UNKNOWN` owner, usage, cost or recovery row is
not a retirement candidate.

| Comparison | Current public source / named consumer | Disposition | Data owner / current use | Boundary and resume condition |
| --- | --- | --- | --- | --- |
| PostgreSQL cluster / DEV PostgreSQL | `infra/04-data/mng-db`, `infra/04-data/dev-db`; P04 Opsflow path | RETAIN_SEPARATE | actual owner/use UNKNOWN | P04/P02 retain management-versus-DEV contract; name owner and recovery target before a move |
| Valkey cluster / single | MNG Valkey and P02 named-ACL/dedicated-broker contract | RETAIN_SEPARATE | actual topology use UNKNOWN | P02/P06 own listener and credentials; no inferred cluster retirement |
| InfluxDB / business time-series | no corroborated current public consumer in this Task | UNKNOWN | UNKNOWN | require exact source, consumer and retention/recovery contract |
| Prometheus/Grafana variants | `infra/06-observability`; Grafana datasource declarations | RETAIN | runtime use UNKNOWN | P07 owns expected-target and backend evidence; no second monitoring source is created |
| Traefik / Nginx | `infra/01-gateway/traefik`; `infra/01-gateway/nginx` retired 2026-11-10 | RETAIN_TRAEFIK_RETIRE_NGINX | routed UI; Nginx had no named consumer | Traefik is the only gateway; see Nginx gateway retirement below |
| k6 / Locust | `infra/11-quality/k6`; Locust current source/consumer UNKNOWN | RETAIN_K6_DEFER_LOCUST | UNKNOWN | do not create or remove a load tool without a named workload and budget |
| Schema Registry | Kafka source and Kafbat schema-registry declaration | RETAIN_OPTIONAL | historical CDC consumer scope only | P04 keeps current `platform_dev` evidence; Opsflow adoption needs an actual consumer |
| Airflow / n8n | `infra/07-workflow/airflow`, `infra/07-workflow/n8n` | RETAIN_SEPARATE | P04 batch/backfill; P05 event/notification source scope | distinct execution models; current operation remains NOT_RUN |
| Spark / Flink / Trino | `infra/12-analytics/{spark,flink,trino}` | DEFER_OPTIONAL | workload owner UNKNOWN | no always-on analytics service or new workload from declaration alone |
| Supabase / direct app | Supabase is LAB; direct app consumer UNKNOWN | RETAIN_LAB_DEFER_APP | UNKNOWN | LAB runtime and external project work stay excluded |
| Loki / OpenSearch / Dozzle | `infra/06-observability/dozzle`, storage/search source | RETAIN_SEPARATE | Grafana/Loki declaration; others UNKNOWN | logs, search and live UI are not interchangeable; no removal inference |
| Open WebUI / Open Notebook | `infra/08-ai/open-webui`, `infra/08-ai/open-notebook` | RETAIN_SEPARATE | actual model consumer UNKNOWN | P03 owns model registration; neither liveness nor route proves feature use |
| OpenTofu / Terrakube | `infra/09-platform-ops/{opentofu,terrakube}` | RETAIN_SEPARATE | operator use UNKNOWN | client tooling and optional server have distinct recovery/authority boundaries |
| Mailpit / Stalwart | `infra/11-quality/mailpit`, `infra/10-communication/stalwart` | RETAIN_SEPARATE | P05 isolated capture; actual Stalwart sender UNKNOWN | capture is not final delivery; P06 owns credentials and Secret lifecycle |
| NoSQL / graph stores | Neo4j, OpenSearch, SurrealDB/Qdrant declaration surfaces | DEFER_OPTIONAL | consumer/data owner UNKNOWN | no candidate removal until consumer, backup reader and recovery evidence are explicit |

#### Nginx gateway retirement (2026-11-10)

On 2026-11-10 the owner decided to retire `infra/01-gateway/nginx` from the
repository, replacing the 2026-11-03 RETAIN_SEPARATE disposition above.
Owner-reported evidence, not re-collected by this change: Nginx was an
alternative gateway selected only by the `nginx` profile; no Nginx container
exists in HOME; the seven-day Traefik router metrics show every live route on
Traefik; and its ingress role duplicates Traefik entirely. No container was
started, stopped or changed, and no secret or `.env` content was read.

Disposition and consumer cutover, all in one change:

- Removed the `infra/01-gateway/nginx/` leaf, its root `include` entry, the
  `nginx` profile and its row in the POL-0078 vocabulary (Traceability records
  the retirement) and its `seaweedfs` companion profile membership.
- Retired the Nginx Guide, Policy and Runbook (`GDE-0011`, `POL-0011`,
  `RUN-0011`) and their README rows. Their still-current meaning, that Traefik
  is the default and only ingress, already lives in the Traefik documents,
  AD-0001 and POL-0078; ADR-0001 carries a dated amendment.
- Removed the Nginx hardening check, the `nginx` profile category entry, the
  P02 Nginx tests and their registrations, the `nginx:alpine` floating-image
  exception and the tech-stack projection row.
- Moved the SEC01 `nginx` ROOT row to `historical_lab_entries` with
  `current_scope: removed` and recorded the removal in `source_refreshes`;
  counts and the related-source mapping were adjusted without new vendor,
  signature, scan or acceptance evidence.
- Removed the SeaweedFS `cdn-bucket` creation (`BUCKETS`), its anonymous `Read:cdn-bucket`
  identity and the related tests and docs after confirming by repository grep
  that no service other than Nginx referenced the bucket. Deleting the bucket
  data in HOME is a separate approved step and was not performed. The
  historical SEC01 lookup records for nginx are kept.

#### Historical/source reconciliation

Historical ADR bodies are preserved. ADR-0005 names RabbitMQ, ADR-0006 names
MinIO and ADR-0010 names MailHog, while current public sources use the relevant
Kafka/SeaweedFS/Mailpit paths. That is a documented source-versus-history
distinction, not evidence that packages, images, backups or external consumers
are absent.

SPEC-0246 C1–C6 is `REUSE_ACCEPTED`: the owner acceptance summarized in the
POL-0102 Traceability places
Prometheus and Tempo on SSD while Loki, Alloy, Pyroscope, containerd, Docker
and BuildKit remain on HDD. P09 does not re-run any migration, change C6 to
pending, or interpret an observational read-only mount as a host fault.

#### Official applicability

The 2026-11-03 P09 research reread the official Docker documentation for
[Compose profiles](https://docs.docker.com/compose/how-tos/profiles/),
[resource constraints](https://docs.docker.com/engine/containers/resource_constraints/)
and [bind mounts](https://docs.docker.com/engine/storage/bind-mounts/), plus
[Restic restore](https://restic.readthedocs.io/en/stable/050_restore.html) and
[Debezium PostgreSQL](https://debezium.io/documentation/reference/stable/connectors/postgresql.html).
They support source-level selection, bounded-resource and recovery planning;
they do not prove this host's live use or authorize mutation. The dependencies
package was unavailable and is recorded as such.

#### Retirement safety boundary

No new deletion target is confirmed. The retirement parser must reject malformed
or unsafe public manifests and preserve the existing external-owner directory,
no-follow and single-link contracts. Security review found that a hostile writer
can still race unlink after validation, so actual apply requires writer stop and
a separately approved exact target. Owner/evidence strings are not
authorization. If apply succeeds but stdout receipt output fails, retry treats
the target as `absent-unverified` and blocks automatic retry until an operator
checks the target; this is not a deletion success receipt. Secret copies,
SMTP-specific retirement and protected recovery material remain P06/existing
executor handoffs.

#### 2026-11-10 Kafka CDC LAB move (ADR-0062 amendment)

The owner decided on 2026-11-10 to move `kafka-connect` and `schema-registry` (the Debezium
CDC path) out of HOME into `labs/kafka-cluster` (`lab-kafka-connect`, `lab-schema-registry`).
The Kafka broker stays the only broker (ADR-0052); `kafka-1`, `kafka-init`, `kafka-exporter` and
`kafbat-ui` stay.

Sanitized read-only evidence, no content or secret recorded:

- Kafka CDC: Connect has 0 connectors, Schema Registry 0 subjects, Kafka has zero consumer
  groups, the topics `application-logs` and `infra-events` hold 0 messages, and the CDC
  source database `platform_dev` does not exist in HOME (also T03 in TSK-0043). Cost is about
  650 MiB RSS plus two Traefik routers, a Debezium replication secret and a provisioning job.

Done in source: the two services, `debezium-db-provision`, its provisioning SQL, the connector
sample, the Connect secret renderer and the two JMX rule files left HOME (Git history keeps
them); the Dockerfile and the Connect and Schema Registry dashboards moved to the LAB;
kafbat-ui no longer configures a schema registry or Connect and depends on `kafka-1` only; the
Prometheus jobs, the two ingress networks, the root `debezium_postgres_password` secret, the
`cdc`, `messaging-schema` and `messaging-connect` profiles and the HOME `CdcStreamRehearsalTests`
were removed. PG-025 then lost its last consumer; on 2026-11-10 the owner retired it because nothing uses it and the LAB declares no credential, so its catalog row, its test exception and its public registry row were removed and the owner deleted `debezium_password.txt`.
The SEC01 ledger archived the three rows (`source_refreshes`, `historical_lab_entries`),
`ledger_rebind` re-bound the hashes, the tech-stack projection and the `m0021` inventory were
regenerated, and POL-0078, GDE/POL/RUN-0036 and GDE/POL/RUN-0108 were updated.

Nothing was started, stopped or recreated. The running HOME `kafka-connect` and
`schema-registry` containers and the `kafka-connect-data` volume remain until the owner approves
their retirement.

The owner removed the PG-025 row from `secrets/SENSITIVE_ENV_VARS.md.example` in the same change, since `secrets/` is denied to agents, and prunes the private registry row after merge with `gen-secrets.sh --sync-metadata-prune`.

#### 2026-11-10 Flower opt-in profile (ADR-0062 amendment)

The owner decided on 2026-11-10 that Airflow `flower` leaves the HOME `workflow` and
`workflow-airflow` profiles for the dedicated opt-in profile `airflow-flower`. Sanitized
read-only evidence: 0 requests in 7 days, and the Airflow UI, the worker healthcheck and the
statsd metrics already cover task and worker state.

Done in source: the Compose profile moved, and `airflow-apiserver` and `airflow-init`, which Flower depends on, also joined
`airflow-flower` so the profile renders alone; POL-0078 registers `airflow-flower` (capability) and
drops `flower` from the two Airflow profile rows; both Prometheus files label the `flower` job
`expected_state: "off"`, so `PrometheusInfraTargetsMissing` (which filters `expected_state!="off"`)
does not fire while Flower is not selected, and a comment on the rule says to flip the label to
`on` when the profile starts; the dashboard `Applications/flower` is kept. The SEC01 ledger rows
were re-bound with `ledger_rebind` and the `flower` row's `profiles_declared` was set by hand
(recorded in that refresh's `revision_scope`); the `m0021` inventory was regenerated; the
workflow and Grafana READMEs were updated.

Nothing was started, stopped or recreated, so Prometheus still scrapes the old label set and the
`flower` container still runs until the owner recreates `prometheus` and removes `flower`.

#### Owner decisions 2026-11-10

On 2026-11-10 the owner (@buenhyden) set the service operation, storage move,
credential, deletion and remote CI boundary row to not required, because
criterion 92 reuses SPEC-0246 C1-C6 at its recorded scope and authorizes none
of those operations, and accepted criterion 92.

#### State currency 2026-11-13

On the owner's decision of 2026-11-13 (SPEC-0212 TSK-0063), this Task's
status follows the work it records: it left `draft` when work started and is
`in-progress`. The rows below record those observed transitions; they do not
change any evidence row or acceptance decision.

#### Owner decision 2026-11-30

Source: user

In this chat the owner marked this Task's pending criteria superseded: its 2026-11-15 source packet was carried forward by the later accepted Tasks named in each criterion row, so those criteria are not-required here. The Task stays in progress because its accepted criteria keep residual rows that no later row resolves; accepted criteria and all evidence stay as recorded.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0212-TSK-0048 | draft | ready | #state-currency-2026-11-13 |
| SPEC-0212-TSK-0048 | ready | in-progress | #state-currency-2026-11-13 |
| SPEC-0212-TSK-0048 | in-progress | completed | #criterion-decisions |

### Blockers and Decisions

None: nothing was recorded here before this Task moved to the common form.

## Verification Evidence

### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Current public role mapping | 90 | W95 | Declaration and consumer mapping | Public source rows | PASS | Declaration/consumer source evidence was read; actual use and owner remain explicit `UNKNOWN` where unobserved. | required | - |
| Current runtime role use | 90 | W95 | Service/consumer operation | Operating environment | NOT_RUN | Not authorized or observed; declaration evidence is not runtime use, owner or cost evidence. | required | - |
| Resource assessment binding | 91 | W96 | QA-owned dependency bridge | Canonical registry/service/Compose/HEAD bindings | PASS | Independent 35/35 rerun in 23.509 s; changed execution trace 81/82 (98.8%). Caller projections are rejected. Effective runtime controls and receipt remain unverified, so runtime/mutation acceptance is blocked. | required | - |
| Common-control overlay helper | 91 | W96 | Direct, security and public-copy overlay checks | Root plus documented overlays and LAB CLI | PASS | Direct 30/30, security 18/18, public-copy 18 scopes/1,062 instances/0 findings; trace 335/364 added lines. Recorded source fingerprints and earlier packets remain historical; no runtime limit or host change is claimed. | required | - |
| C1–C6 historical placement | 92 | W97 | Historical acceptance readback | POL-0102 Traceability | NOT_APPLICABLE | Recorded criterion acceptance only; no current migration or restore was run. | optional | - |
| Retirement parser | 93 | W98 | Focused parser rejection and security checks | Owned synthetic fixtures | PASS | Final 135 focused tests; trace 86/88 (97.7%); independent security review 66 checks. This proves rejected/synthetic input behavior only, not apply/deletion. | required | - |
| P09 routing and contract checks | 90 | W95 | Local routing and workflow contract checks | Current public P09 sources | PASS | Final 28/28, exit 0, skip 0, 1.243 s; workflow contract passed. Temporary alternate-index manifest result remains historical and is not a final staged-manifest result. | required | - |
| Broad CI plan | 91 | W96 | Public-plan execution | Existing CI plan | FAIL | 7 failures/323 errors from existing `leaf.p03-hermes` public-execution parity residual; separate P03/CI ownership remains. | required | - |
| Workflow expected-list residual | 93 | W98 | Expected-selector list comparison | Existing workflow test expectation | FAIL | Six P04/P05 registration expectation differences; distinct from P03 execution parity. | required | - |
| P09 DATA review refresh | 90 | W95 | Local inventory scan then validate | 98 retained public review receipts | PASS | 42,018/42,018 files listed; whole review 6/2,322; partial 78/2,322; render 0/17; runtime/restore 0/112. Metadata/listing only. | required | - |
| Nginx gateway retirement | 90 | W95 | Static retirement checks | Owner decision 2026-11-10; changed files | PASS | Compose validation (63 selections), 01-gateway hardening, operations catalog, script manifest, document links/metadata/lifecycle, SEC01 and affected test modules passed locally. The Nginx absence and Traefik route evidence is owner-reported, not re-collected; no container was started, stopped or changed. | required | - |
| Service operation, storage move, credential use, external deletion, remote CI | 92 | W97 | Authorized-operation boundary | Current authorization | NOT_RUN | Not authorized in this Task. | optional | - |
| C1–C6 acceptance readback | 92 | W97 | Historical acceptance readback | POL-0102 Traceability at `59d1fe69f` | PASS | POL-0102 records owner acceptance of all six SPEC-0246 criteria C1–C6 with dates; no migration, restore or runtime check was run. | required | - |
| HOME resource census 2026-11-11 | 90 | W95 | Read-only `docker inspect` limits and `docker stats` | HOME, 2026-11-11 14:26 KST, 57 running containers | PASS | All 57 containers carry CPU, memory and PID limits; none is unhealthy or starting; none uses more than 80% of its memory limit (highest CPU `kafka-1` 21.8%). Host 31 GiB, 21 GiB available. This is resource readback, not runtime role use. | optional | - |

### Resolution Links

None: nothing was recorded here before this Task moved to the common form.

## Acceptance Decision

### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 90 | not-required | Current public role mapping, P09 DATA review refresh | Superseded by D01 TSK-0115 and D09 TSK-0052; owner decision 2026-11-30 | SPEC-0212 TSK-0048 |
| 91 | not-required | Resource assessment binding, Common-control overlay helper | Superseded by SPEC-0218 TSK-0002, which keeps the resource work open; owner decision 2026-11-30 | SPEC-0212 TSK-0048 |
| 92 | accepted | C1–C6 historical placement, C1–C6 acceptance readback | Existing SPEC-0246 acceptance, summarized in POL-0102, is reused at its recorded scope; measured drift plus an approved recovery plan is required to reopen. The operation boundary row is out of scope by the criterion wording, and the owner set it to not required and accepted 92 on 2026-11-10. | @buenhyden |
| 93 | not-required | Retirement parser | Superseded by D11 TSK-0126 (criterion 183); owner decision 2026-11-30 | SPEC-0212 TSK-0048 |

### Remaining Conditions

On 2026-11-30 the owner marked the pending criteria superseded (Owner decision 2026-11-30). The Task stays in progress only for the residual rows behind its accepted criteria; no further work is planned under it.

Run documentation, DATA, focused QA and CI-selector checks after source freeze;
record any timeout or unavailable tool as `NOT_RUN`. Run `graphify update .`
after final source changes. Independent code, security, IaC and document review
do not edit another writer's leased path. Current operation, independent restore,
actual deletion, credential rotation, remote CI and final operational acceptance
remain independent results.

## Handoff

### Promotion Receipt

None: nothing was recorded here before this Task moved to the common form.

### Next Owner

None: nothing was recorded here before this Task moved to the common form.
