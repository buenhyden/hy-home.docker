---
title: "Exporter and Observability Contracts Task"
version: "0.2.6"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
updated: "2026-11-29"
layer: "specs"
artifact_id: "SPEC-0212-TSK-0046"
parent_ids:
- "SPEC-0212-PLAN-0001"
created: "2026-11-02"
---

# Exporter and Observability Contracts Task

## Scope

### Objective and Parent

#### Objective

Implement the approved local P07 companion-start, independently expected
target and observation freshness contracts. Preserve historical datastore and
quality metrics acceptance, and separate source, owned isolation and operational
execution evidence.

- [Spec](../spec.md)
- [Plan](../plan.md)
- Workspace inventory: DATA-0096, retired 2026-11-14; Git history keeps it
- [Secret structure Task](tsk-0045-secret-structure-openbao.md)
- [Compose profiles policy](../../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md)
- [Alloy recovery Runbook](../../../05.operations/03.runbooks/07.observability/0040-alloy.md)

### Inputs and Authority

The direct P07 plan authorizes local implementation, synthetic and bounded
owned isolated checks, the exact declared Prometheus 3.15.1 digest image pull,
independent reviews and a normal local logical commit. Actual HOME services,
host configuration, operating credentials, external notification recipients,
credential rotation and remote integration are excluded. Existing user changes
must be preserved. Missing dependency-package documents prevent claiming a
complete historical crosscheck.

Initial workspace HEAD is clean at
`169c1b62f9a29738dde587b584418f9e93b78029`. Its branch is an observed input,
not an authorization to operate the services. Source declaration counts are
observations and not fixed acceptance constants.

Governing inputs are REQ-0027, AD-0031, SPEC-0212 and its Plan, POL-0078,
SPEC-0224 datastore observation acceptance and SPEC-0214 quality OTLP
acceptance. Historical P07 resource optimization belongs to SPEC-0218 and is
distinct from this request.

## Execution Log

### Work Performed

#### Single-writer leases

Every writer records public existing-path fingerprints or ABSENT new paths
before editing and pauses only the affected path if a concurrent change
conflicts. Acceptance owner, writer, independent reviewer, data owner and
operational accepter are separate. Agent labels grant no human or operational
authority. Data owner and operational accepter remain UNASSIGNED.

| Scope | Single writer | Independent review | Boundary |
| --- | --- | --- | --- |
| Companion selection, guarded operator CLI and directly related tests | `/root/p07_launcher` | independent code/security reviewer | New `compose-start.py`, selection library and direct tests; coordinate expected output interface before edits |
| Shared Compose, Prometheus generated expectation inputs, alert rules and Grafana panels | `/root/p07_observability` | independent IaC/security reviewer | New `scripts/lib/ops/compose_observation.py`, `tests/lib/ops/test_compose_observation.py`, `tests/validation/fixtures/p07-observation.rules.test.yml`, and `infra/06-observability` Prometheus rules/config/start and Grafana dashboard slices; one writer integrates shared Compose if needed |
| Isolated quality-OTLP fixture and related proof | `/root/p07_qa` | independent QA reviewer | `examples/operations/quality-metrics/acceptance.py`, its Compose file and new `tests/validation/test_p07_quality_metrics.py`; synthetic inputs only |
| SPEC-0212, this Task, DATA-0096 and relevant operating docs | `/root/p07_docs` | independent document reviewer | Current Task and owned documents; preserve completed Task bodies |
| CI and script manifest registration | `/root/p07_ci` | independent CI reviewer | `.github/workflow-contract.yml`, `scripts/manifest.yaml` and new `tests/validation/test_p07_ci_routing.py`; no gate or skip weakening |

Public documentation baseline: SPEC
`9241bdfbe34a2a91588a2fe2e991e9da73d09b6917a9c75244569f460c653c12`, Plan
`c9e457e50f834d6015b96800009786915a69b248be3a32935faa11bfd84113d5`, DATA README
`afc4861050f9e387283ea99c72303c26c050745fb353272c4ffe1babddf20131`, and DATA
payload `c1160fb7d492b019676d43b309d28e4293d86668fa7f2a267949dc918b494678`.
This Task was absent at the baseline. Source writers record their own packets.

The launcher's new `scripts/operations/compose-start.py`,
`scripts/lib/ops/compose_start.py` and `tests/lib/ops/test_compose_start.py`
were absent at the baseline. The quality fixture's public baseline is
`acceptance.py` SHA `c33dc16138ed9732510ab25cd9b7b354f68185b4b979d060dd1f56129b88ffe5`
and Compose SHA `acf096ce617ed9456ede2e86e9faede852f4bd2f5059b8e59a3ac3e97dde43e2`;
its new test was absent. CI workflow contract baseline SHA is
`d9041760171b958aafa6dd9e8d32baec80354a327db8ae05a3986db364146ac7`, script
manifest `cb87cd932ec667f82ae5cf1d1fb4a49312897af4ed2444f7c78a097c61860159`,
and its new routing test was absent. These public hashes are not runtime or
credential evidence.

The document writer also owns the P07 consumer instructions in GDE-0045,
RUN-0045 and `infra/06-observability/prometheus/README.md`; their baseline
SHA-256 values, respectively, are
`e897316e99b088c5edea7ec58b76d349b4b6bf53189cf1fd046e8fd33f8cb951`,
`437475e2c36b41ff384d45f2f19bc4f90f0edc75635797021801ffcf05115ecd` and
`973eab93e575e331371877f2ac910568c52189982829cee473a18e4c885e411f`.
Exact instructions will follow the implemented interface; documenting a
consumer does not authorize execution.

The observability writer's new generator, unit test and rule-test fixture were
absent. The same writer owns the new
`infra/06-observability/prometheus/config/alert_rules/alert_rules.local.selection.yml`
(baseline ABSENT). Baseline SHA for both `prometheus.yml` and `prometheus.dev.yml` is
`0fbe5cf591ffb703f33df6a7682e219cb18985b052fae9a9183a590ae88caead`.
Baseline alert rule hashes, in Prometheus, observability and datastore order,
are `1234879f3992378def9718686309e420102fd78f61c781df67e1dbf9118626d4`,
`ff6b4b55f135b2d3cc5fe4f61ed63dafbd72f3a86044167b0a80cb8df381cf7f`, and
`d85b4a16e682702e7493984e6036727a6f909aa3d4f7afb7c2f192122930857c`.
Baseline Grafana hashes, for Prometheus, Alloy, PostgreSQL and Valkey respectively,
are `e63da9ccb8fb74c9955a567a66887bfcff1e237def9c85bf20e4a73c8ab0d391`,
`8f863ae4b622b7242469cb2a9a052e2779f71e3ce04a5d83f6d9d36c9fc9d109`,
`42e0cb7c9ea7f25dfe3e2755e806ab8b61626b012692c49dff91d5e49095b301`, and
`47c101f29ab78d500a04b987d7d064de4698bb5294091ced841eb36d9d492fdc`.
The observability writer also integrates expected-state gating in existing
gateway, auth and OpenBao alert rules; their respective baseline hashes are
`ff9508bb6c1f59b597a827937981c023d79eda8a94b0a0d058d3c9a90e633b5d`,
`ed1b30e0e9c2df62a77581543aaf262605d9400d005dc07bd5f6487d1d005896`, and
`9dc8fdb670ff84f11afd905f42f4365dfdc234051a1f998f75049197b060bc4d`.
The same writer owns the Prometheus startup script (baseline
`8d9aace1b919285f21df4033c2b83b7068014f5bc3b9b9c36733d53354998997`).
Shared observability Compose baseline is
`555bbb09e3e05f1b9de005c2d7210a9931eceb6552f5855a7d524ac14d6d4aa4`;
no Compose edit is currently planned.

#### Current dispositions

| Item | Criterion | Work Unit | Initial disposition | Current boundary |
| --- | --- | --- | --- | --- |
| P07.01 | 82 | W87 | IMPLEMENT_GAP | Profile parity exists; an actual shared companion selection API is absent |
| P07.02 | 83 | W88 | IMPLEMENT_GAP | Current `up`-only rules cannot detect an absent expected series or prove backend/freshness |
| P07.03 | 84 | W89 | REUSE_ACCEPTED | Authenticated quality OTLP acceptance exists; current pinned delivery/failure checks are distinct |
| P07.04 | 85 | W90 | IMPLEMENT_GAP | General expected target state is absent; retain DEV on/off and defer unowned workload freshness |

#### Safety and evidence boundaries

Use the existing source closure and policy companion authority; do not invent
a second manual inventory, automatic unrelated profile activation, reverse
dependency or unconditional disabled-service alert. A complete selection alone
may create an expected-target inventory; a target-only start cannot overwrite
the full selection. Missing expected inventory must be visible. Existing
`PROMETHEUS_DEV_DATA_EXPECTED` is explicit on/off; a conflict must fail rather
than silently selecting a new setting.

The existing Alloy 1.20.1 quality receiver is authenticated on 4319; 4317/4318
remain trace paths and Docker logs remain separate. A metrics fixture cannot
prove trace/log delivery. A quiet batch is not an outage without an active-run
contract. Verified labels, selected target, backend success, scrape freshness
and application behavior are distinct. No operation, reload or notification
delivery follows automatically from source or isolated evidence.

Prior source/synthetic investigation reports 56 focused cases and separately
records 13 quality-source tests. These are initial read-only observations, not
current work acceptance. The exact declared Prometheus image was absent in the
initial local cache; user authorized only that digest's preparation for the
isolated test. Image retrieval is not signature or operating-image acceptance.

On 2026-11-02 the exact user-authorized Prometheus 3.15.1 digest
`sha256:fa3302279710be2f21a8301ec17a8b4f2301fd829bd113839b3b6b02b6f191a2`
was pulled and read back for linux/amd64; the Alloy 1.20.1 digest
`sha256:2aa2099af76c0098d4af7a4d6e48f86cb66dc1a000222ad927a1c67c6542d13f`
was cached. This is image availability evidence only, not signature verification,
an isolated cluster result, or operating acceptance.

#### Reuse and official applicability

SPEC-0224 records HOME acceptance on 2026-10-22 for the named management and
DEV PostgreSQL and Valkey monitoring jobs, with DEV deliberately stopped in
the recorded scenario. SPEC-0214 records a separate 2026-10-08 HOME merge and
authenticated quality relay acceptance, including an unauthenticated 401.
These historical records do not establish current runtime equivalence.

The following official sources were consulted for this task on 2026-11-02;
the supplied dependencies package was not available for a complete historical
comparison. Compose's [profile documentation](https://docs.docker.com/compose/how-tos/profiles/)
distinguishes an explicit target from enabling all profile siblings, while its
[startup-order documentation](https://docs.docker.com/compose/how-tos/startup-order/)
distinguishes running from healthy dependencies. The pinned
[Alloy 1.20 remote-write reference](https://grafana.com/docs/alloy/v1.20/reference/components/prometheus/prometheus.remote_write/)
describes queue and delivery metrics; actual emitted names and labels still
require the pinned-image test. [Prometheus rule testing](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/)
defines synthetic evaluation rather than a live reload. These are design
inputs, not proof of live deployment or current backend function.

In the first isolated pinned-image run, the writer reports the emitted sent
samples counter and component label were observed. The candidate detects a
pending queue with no sent-counter progress over two minutes and separately
detects a missing counter. A highest-sent sample timestamp is not treated as
wall-clock transmission time. Final rule behavior still requires verification.

#### D08 Airflow direct-start companions (2026-11-08)

A direct user request on 2026-11-08 re-ran the exporter scope as D08 on
`main` `2f86dd9e3`. The Airflow hypothesis was reproduced with the start
selector itself: `compose-start.py plan --target` for `airflow-scheduler`,
`airflow-triggerer` and `airflow-dag-processor` returned only the producer and
`airflow-init`, without `airflow-statsd-exporter`, although all three send
StatsD (`AIRFLOW__METRICS__STATSD_HOST`). Only `airflow-apiserver` carried a
companion row in POL-0078; `airflow-worker` reached the exporter through its
apiserver dependency. An earlier name search had matched the exporter in the
plan's `observations` list, not in `targets`; the membership check above is
the record. POL-0078 now gives each of the three producers its own row with
just the exporter, so a direct start adds one service and not the Airflow
stack; the apiserver and worker plans keep their seven targets.
`test_every_airflow_metrics_producer_brings_the_statsd_exporter` failed for
the three producers before the change and passes after; a bare `docker
compose up` outside the selector still does not add companions, as POL-0078
states.

#### D08 HOME alert census and selection rule (2026-11-08)

A read-only census of HOME Prometheus on 2026-11-08 found 38 active targets,
30 up and 8 down. All eight are DNS failures of services HOME does not run:
the Kafka broker, Connect, Schema Registry and exporter, OpenSearch, and the
three dedicated Valkey exporters. Six alerts fired since Prometheus restarted
on 2026-11-07 18:55 UTC: `ObservationSelectionMissing`,
`ObservationSelectionInvalid`, `OpenBaoAgentAuthFailure` and three
`ContainerHighThrottleRate`. Alertmanager delivered them to Slack (50
notifications, 0 failed).

`ObservationSelectionMissing` is correct: Prometheus runs from
`docker-compose.yml` alone, without the selector overlay that carries the
`hyhome_expected_*` rules, so the down targets cannot be told apart from
intended absences. Clearing it needs a selector start of Prometheus, a separate
HOME change. `ObservationSelectionInvalid` was a rule defect: with no
selection, `scalar(hyhome_expected_jobs_total)` is NaN and `0 != NaN` is
true, so one missing selection raised two alerts. The count and coverage terms
now require `hyhome_expected_selection_info`; the promtool case
`no-selection-marker` expects no `ObservationSelectionInvalid` and failed
before the change, and the existing invalid-selection case still fires.

The extra alerts mattered: `OpenBaoAgentAuthFailure` reflects an Agent that
has not authenticated since it started on 2026-11-02 07:20 UTC (`no known
secret ID`, 2,035 failures, the RUN-0103 restart case). Its recovery is the
owner's RUN-0103 `agent-restart` and is recorded with the secret owner, not
here.

#### D08 selector and COMPOSE_FILE (2026-11-08)

Planning a HOME selector start to clear `ObservationSelectionMissing` showed
that `compose_start.execute_plan` always passed `-f docker-compose.yml` (plus
the observation overlay). An explicit `-f` makes `docker compose` ignore the
root `.env` `COMPOSE_FILE`, which since 2026-11-08 pins the n8n Valkey ACL and
Ollama overlays. A selector `up` would have recreated `mng-valkey` without the
named `n8n` user and `n8n-worker` without its Ollama network. With the owner's
choice, the selector now reads `COMPOSE_FILE` from the root `.env` only (a
process `COMPOSE_FILE` stays untrusted, as before), requires
`docker-compose.yml` first, refuses absolute, `..`, duplicate or missing
entries, records the list as `compose_files`, hashes each overlay into the
plan inputs and passes them as `-f` in order before the observation overlay.
Three tests failed before the change and pass after; a changed overlay after
planning refuses execution. A live plan reads the three HOME files. A target
plan selects only the targeted jobs, so the HOME apply uses `--selection HOME`
after a `docker compose --dry-run` of its recreations.

#### D08 Alloy 4319 and quality metrics on HOME (2026-11-08)

**T04 source state.** The running `alloy` (`grafana/alloy:v1.20.1`) mounts
`config.home.alloy`, listens on 4317, 4318 and 4319, sits on
`quality_otlp_net`, and its remote write reports 0 failed samples. No source
gap was found, so the HOME path is reused as is. Without a token and with a
wrong token, a POST to `127.0.0.1:4319/v1/metrics` inside the container
returned `401 Unauthorized`. Before the canary, Prometheus held no `k6_*`
series.

**HOME canary.** With owner approval, `examples/operations/quality-metrics/executor_stage.py --home` ran with the
cached pinned images: k6 `9c2dee7f…`, Traefik `f86a2cab…`, WireMock
`f8c42a38…`, Alloy `2aa2099a…`, Python `79e7a9b9…`.

- **First run, 11:58Z: FAIL.** The executor stopped with `relay did not become
  ready`, exit 2. The guard fixture and run containers were removed. The relay
  was then started separately four times: by hand, under the run's CPU and
  memory limits, through `metrics_relay.start()` on throwaway networks, and
  with `quality_otlp_net` as egress. It was ready each time, in 9 seconds at
  0.25 CPU and 40 MiB. The real token file is owned by the relay's
  UID/GID 1000:1000 with mode 640. The cause of the first failure is UNKNOWN.
  A full test suite ran on the same host at the same time, but the load was 7
  on 12 cores.
- **Second run, 12:06Z: PASS.** A watcher recorded the relay's state and
  logs. The relay was healthy within about 5 seconds.
  - Prometheus received the counts from the k6 summary for instance
    `2cd96f3c-…-a1` and project `hyhome-quality-canary`:

    | Series | Value |
    | --- | --- |
    | `k6_http_reqs_total` | 337 |
    | `k6_checks_total{condition="nonzero"}` | 252 |
    | `k6_dropped_iterations_total` | 99916 |

  - The relay replaced the forged project and instance labels and dropped a
    name that does not start with `k6_`. One attempt produced 410 series.
  - All 30 of 30 queries on the live Grafana dashboard `infrastructure-k6`
    returned data.
  - The relay, runner, guard fixture, probe and scratch files were removed,
    and no `hyhome-k6relay-*` or `quality-relay-*` container remains.

**T05.** The metric sources were counted in Prometheus:

| Source | Series |
| --- | --- |
| Hermes | 14 |
| n8n | 212 |
| Airflow | 526 |
| GPU | 15 |
| Disk (`node_filesystem_avail_bytes`) | 7 |

`node_textfile_scrape_error` is 0. The Hermes labels are only `job_kind`,
`outcome` and `blocked_reason`, and the outcomes `blocked`, `conflict`,
`gateway_error` and `submitted` stay distinct, with no URL or personal ID in
any label. Two items are still open:

- **Hermes E11 alert:** firing and resolution are not yet observed. This waits
  for the D05 E9 run on 2026-11-09 08:00 KST.
- **Locust:** the LAB scope check was not run, and no LAB runtime was started.

#### D08 HOME selector start after #828 (2026-11-08)

**Plan and drift.** On `main` `56dca2a34`, the plan with `--selection HOME
--dev-data-expected off` read all three HOME `COMPOSE_FILE` entries and listed 45
targets. A dry run of the exact command `up` uses showed 25 recreates, among
them `openbao`, `openbao-agent`, `mng-pg`, `qdrant`, the four `seaweedfs`
containers, `registry`, Airflow and Prometheus. For every one of them, the
stored `com.docker.compose.config-hash` differed from the current render, so
merged changes from 11-06 and 11-07, such as shared reservations and network
binds, had never been applied. The owner chose the full HOME start (option A)
over a Prometheus-only `obs-core` start or a deferral.

**Run, 13:04Z to 13:09Z: START_FAILED.**

- **Wrong plan path.** The first `up` returned `BLOCKED`, because `up` only
  reads a plan under `_workspace/repo-support/analysis/p07/plans/`.
- **Second `up`.** It recreated 25 containers and returned `START_FAILED`
  with `recovery_required`. OpenBao came back sealed, and its unhealthy
  health check kept the dependents at `Created`.
- **Prometheus restart loop, exit 64.** The plan declared
  `P07_DECLARED_DEV_EXPECTED=off`, while HOME `.env` sets
  `PROMETHEUS_DEV_DATA_EXPECTED=on`, and `dev-pg` and `dev-valkey` are
  running. Planning with `off` was the operator's error in this session.

**Recovery.**

- `docker compose up -d --no-deps` started Prometheus without the overlay, as
  before the run, plus the mng-pg helpers, `grafana-db-provision`, the seaweedfs
  volume, filer and buckets, and six Airflow services. `airflow-init` exited 0.
- `seaweedfs-buckets` first exited 254 with `InternalError`, because the
  filer was not ready yet. It was rerun, found all four buckets present and
  exited 0.
- Every container is healthy except `openbao`, which stays sealed and waits
  for the owner, and `openbao-agent`, which stays `Created` for RUN-0103
  `agent-restart`.

**OpenBao.** The owner unsealed the server, which was unsealed at 13:24:15Z.
The owner then ran RUN-0103 `agent-restart`, with the same inputs as the
morning recovery recorded in SPEC-0204 TSK-0006. It printed `issue rc=0` and
`agent: healthy`, and the rendered files had the expected modes, exit 0.

- **Agent.** It started at 13:31:56Z and logged `authentication successful`
  and `renewed auth token`, with no error.
- **Scrape targets.** `openbao` and `openbao-agent` are both `up`.
- **Containers.** Every one is healthy. The compose config hash of every
  running container equals the current render: no drift is left.
- **Pending-token alert.** `OpenBaoTooManyPendingTokens` is pending again
  from the two five-minute tokens. The windowed rule from #830 releases it
  once they leave the 15-minute window.

**Selector gap.** POL-0078 keeps `dev-data` out of HOME, so a HOME plan accepts
only `--dev-data-expected off`, and the existing test treats `on` as invalid.
On HOME, though, DEV data is running and `.env` declares `on`, so no current
selector input can start Prometheus with the selection overlay. The owner must
choose one of two fixes:

- extend POL-0078 so that HOME can name `dev-data` when it is declared `on`;
- stop DEV data and declare `off`.

`ObservationSelectionMissing` keeps firing until then.

#### D08 container throttle alerts (2026-11-09)

After the selector start, `ContainerHighThrottleRate` fired for
`airflow-triggerer`, `crawl4ai-egress`, `node-exporter` and `openbao-agent`.
The throttle ratio of the first three was 0.5 to 0.68 for the four days
Prometheus holds, so the alert is not new: the Prometheus restart only reset
its state. `openbao-agent` read 0 while it could not authenticate and 0.32
since. Each container's own healthcheck runs inside its CPU limit, and one
burst against a fractional limit throttles most of the few periods it runs in.
Measured on HOME:

- `airflow-triggerer` (0.5 CPU): `airflow jobs check` used 5.8 CPU-seconds and
  ran 10 seconds of every 15. Throttling withheld 0.23 CPU-second per second,
  a real cost. `airflow-dag-processor` runs the same check every 15 seconds
  under 2 CPUs and lost 0.06.
- `node-exporter` (0.5 CPU): the healthcheck fetched `/metrics`, a full
  collection, next to the scrape; scrapes took up to 2.4 seconds and
  throttling withheld 0.06.
- `crawl4ai-egress` and `openbao-agent`: 0.007 and 0.003 withheld, which is
  alert noise.

The fix keeps every limit. Both Airflow checks run every 60 seconds, which cuts
their cost by three quarters, and the node-exporter healthcheck fetches the
landing page `/`, which proves the listener without running a collector. The
rule also requires 0.1 CPU-second per second withheld, so a short burst no
longer fires it while a container starved under load still does. The HOME
apply of these changes is a separate approved step.

#### D08 HOME selection with DEV data (2026-11-09)

The owner chose the first fix for the selector gap on 2026-11-09: POL-0078
1.15.0 lets a HOME plan add `dev-data` when it declares
`--dev-data-expected on`, the value root `.env` already holds. `create_plan`
adds the profile only in HOME mode with `on`; `off`, profile and target plans
are unchanged. A read-only HOME plan on the current checkout lists 50 targets
with `on`, the 45 HOME targets plus `dev-pg`, `dev-pg-exporter`,
`dev-pg-monitor-provision`, `dev-valkey` and `dev-valkey-exporter`, and 45
with `off`. Starting Prometheus through the selector, which clears
`ObservationSelectionMissing`, is a separate approved HOME step after merge.

#### D08 HOME apply and Hermes run (2026-11-09)

With owner approval, plan `977274558bea` (HOME, DEV data `on`, 50 targets)
ran on `main` `b329bbe9d`. The first `up` returned `START_FAILED`:
`dev-pg-monitor-provision` exited 3 on
`monitor_cross_database_connect_requires_cluster_review`, because `template1`
still granted `CONNECT` to `PUBLIC`, and `dev-pg-exporter` stayed `Created`
until it was started directly. The owner approved
`REVOKE CONNECT ON DATABASE template1 FROM PUBLIC` on `dev-pg`; the second
`up` of the same plan returned `STARTED` and the job exited 0.

The owner also approved recreating six containers outside the HOME selection.
`dozzle`, `redisinsight`, `storybook` and `storybook-mcp` were recreated from
local images. `crawl4ai` moved from 0.9.4 to the repository-pinned 0.9.5 after
a pull of the pinned digest, together with `crawl4ai-egress`. A later dry run
of the plan and of the six containers recreates nothing, and every container
is healthy. OpenBao was not recreated. `hyhome_expected_selection_info` is 1,
`ObservationSelectionMissing` no longer fires, and no
`ContainerHighThrottleRate` fired in the first half hour; a longer window
remains unobserved.

The 08:00 KST Hermes run delivered `business_ideas` and `news`; `devops` was
not delivered. Each job's first submission was refused as `source_quality`,
which the metric counts as `gateway_error`, and the other two succeeded on
retry. The `devops` retry used a path the tool refused
(`report_path_not_allowed`, the `blocked` outcome), and its next submission
timed out after 15 seconds (`delivery_uncertain`, Traefik 499). n8n execution
128 for that request was cancelled by the workflow's 30-second
`executionTimeout`. The worker registered a new JS Task Runner during that
execution and the launcher then reported it unresponsive, so a task runner cold
start is the likely cause, not a proven one; the next execution finished in 3.8
seconds. `HermesResearchBlocked` fires for `devops`, which observes E11 firing;
its resolution waits for the next successful `devops` run.

#### D08 reboot test (2026-11-09)

The owner rebooted the host at 12:49 KST after the backup and the MLflow pilot
finished, then unsealed OpenBao. Four defects showed up during recovery:

- **Prometheus overlay lost.** The selector wrote the plan-bound
  `prometheus.yml` and `selection.yml` under `/tmp/hyhome-p07-<uid>/`. The
  reboot cleared `/tmp`, and Docker bound an empty root-owned directory in each
  file's place, so Prometheus looped on `is a directory` (26 restarts). The plan
  could not be rebuilt at the old path: #842 had removed ComfyUI from HOME,
  which changed the fingerprint from `977274558bea` to `393c7c24bf4b`. The owner
  asked for a folder inside the user's home instead of `/tmp`, and not the
  `_workspace` selections path, which is due for deletion. The selector now
  writes to `~/.local/share/hy-home/p07/<fingerprint>`. Every step from `/` to
  that folder is owned by root or the user and is not group-writable;
  `~/.local/state` (mode 775) would have failed the existing check.
- **`mng-pg` not shut down cleanly.** Its last clean checkpoint was 03:43:52Z.
  Crash recovery spent about 24 minutes syncing the data directory under
  saturated I/O, and dependent services restarted until 13:15 KST. Cause: its
  init (`docker-init`, PID 1) runs as root while the server runs as `postgres`,
  and `cap_drop: ALL` left no `KILL`. On Docker's SIGINT the init logged
  `Unexpected error when forwarding signal: 'Operation not permitted'` and
  died, so the kernel killed postgres without a checkpoint. A throwaway
  container of the same image reproduced it (exit 1, no shutdown record);
  adding `KILL` gave `received fast shutdown request` and exit 0. A live scan
  found the same pattern only in `dev-pg`.
- **OpenBao did not come back.** It sealed at shutdown and exited 255. Its
  `unless-stopped` policy did not restart it at boot, unlike the assumption in
  RUN-0098. It was started by hand. Cause: the audit logrotate rule sent
  `docker kill --signal=HUP` at midnight. Docker marks a killed container
  manually stopped even for a signal that keeps it running, and the daemon
  log shows `stopping restart-manager` for OpenBao at 00:00:03. Every other
  container came back at 12:49. The rule now runs `docker exec <id> kill -HUP
  1`; a live run reloaded the audit backend with no restart-manager stop.
- **All containers ran past the 10-second stop.** None of the 59 containers
  ended within Docker's default 10 s. Many apps logged a clean stop at once
  (valkey saved its RDB by 03:47:19Z), but their processes lingered until
  the SIGKILL at about 03:47:27Z. The Docker data root is on the HDD `sdb`,
  which is the likely bottleneck during the mass stop; this was not
  measured. Databases get `stop_grace_period: 60s` through the DB templates.
- **`agent-restart` blocked by I/O.** The issuer helper failed in `prepare`,
  before any server write. The audit log shows only the two token lookups, and
  the journal ended `rolled_back`. A throwaway container of the same kind took
  52 s, above the helper's 20-second command limit. The Agent stays stopped
  until container starts settle.

#### HOME scrape jobs that never ran (2026-11-09)

After the reboot, 8 of 38 active targets were down. All 8 carried
`expected_state="off"` and none had been up in the three days before; alert
rules filter `off`. Kafka stays as is (being restarted). The owner asked to
comment out the other four: `opensearch` (owner-stopped) and the
`airflow-`, `n8n-` and `oauth2-proxy-valkey-exporter` jobs, whose services
are not in the HOME selection and never had a container. Both
`prometheus.yml` and `prometheus.dev.yml` keep the blocks as comments to
restore when a service starts. The plan fingerprint changes, so Prometheus
is recreated through the selector after merge.

The owner also asked to keep LAB monitoring under `labs/`. A review of all
scrape jobs, rules, dashboards and provisioning found that the SPEC-0263 split
had already moved LAB dashboards; the one LAB-only item left in HOME was the
`PostgresqlReplicationLag` rule (only `labs/postgresql-ha` has replicas, and
HOME does not scrape its exporters). It moved to
`labs/postgresql-ha/config/prometheus-alert-rules.yml`, which HOME Prometheus
does not load; promtool passes for both files.

#### HOME coverage gaps (2026-11-09)

The owner asked to review HOME services that Prometheus or Grafana miss and
fix them. Most HOME targets are scraped and have dashboards. Five were not:

- **pushgateway:** running but unscraped, with zero pushed groups and no
  producer in the repository; TSK-0009 had deferred its job to the first
  producer. It is stopped (it is not in the HOME selection) rather than given
  an always-empty job.
- **openbao-agent:** scraped (`bao_agent_auth_success`/`_failure`) with alerts
  but no panels. The `Security/openbao` dashboard gains an Agent row.
- **n8n-worker:** the `n8n` job already exports
  `n8n_scaling_mode_queue_jobs_*` (`N8N_METRICS_INCLUDE_QUEUE_METRICS=true`),
  which shows the worker load; process metrics come from cAdvisor. No change.
- **open-webui:** no Prometheus endpoint. Gatus shares `edge_net` with it, so
  both Gatus configs probe `/health` (live `{"status":true}` from Gatus).
- **n8n-task-runner-worker:** only on its isolated runner network; giving Gatus
  that network would weaken the isolation, so it stays cAdvisor and Docker
  health only.

#### Post-reboot applies (2026-11-09)

- **Databases (#844).** Both Postgres servers were stopped with `pg_ctl stop -m
  fast` as `postgres` (the old containers still lacked `KILL`), then recreated
  by a target selector plan. Both started from `database system was shut down
  at …` with no crash recovery, and now carry `CAP_KILL`, a 60 s stop grace and
  `unless-stopped`. `airflow-scheduler` had restarted mid-stop and was
  restarted once more; it is healthy.
- **logrotate.** The owner installed the #844 rule; `/etc/logrotate.d/openbao`
  matches the repository (root:root 0644) and `logrotate -d` parses it.
- **Kafka (#845).** The Connect 3.7.0 image was built (593 s) and loads
  `io.debezium.connector.postgresql.PostgresConnector` 3.7.0.Final. A target
  plan recreated `kafka-1`, `schema-registry`, `kafka-connect` and
  `kafka-exporter`, all healthy; `kafbat-ui` followed (68 s start). Idle use:
  broker 4.4% CPU / 723 MiB, Connect 0.6% / 523 MiB.
- **Prometheus.** Plan `63f0095a0d0c` recreated it; all 34 active targets are
  up. `ObservationSelectionInvalid` fired briefly from the previous plan's
  recording series and cleared within two minutes.
- **OpenBao Agent.** The owner reran RUN-0103 `agent-restart` once container
  starts eased; it succeeded.
- **Gatus (#846).** Recreated with the Open WebUI endpoint;
  `gatus_results_endpoint_success{key="ai_open-webui"}` reads 1, and the mounted
  Grafana `Security/openbao.json` holds the Agent panels.

#### Owner acceptance 2026-11-10

On 2026-11-10 the owner (@buenhyden) accepted criteria 82 and 84 after the
target-plan reruns, the independent launcher re-review and the isolated OTLP
fixture run.

#### State currency 2026-11-13

On the owner's decision of 2026-11-13 (SPEC-0212 TSK-0063), this Task's
status follows the work it records: it left `draft` when work started and is
`in-progress`. The rows below record those observed transitions; they do not
change any evidence row or acceptance decision.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0212-TSK-0046 | draft | ready | #state-currency-2026-11-13 |
| SPEC-0212-TSK-0046 | ready | in-progress | #state-currency-2026-11-13 |

### Blockers and Decisions

#### D08 v9 pass (2026-11-27)

On 2026-11-27 the user requested D08 of the v9 prompts
(`_workspace/workspace_task_prompts_20261127_progress_v9/`, prompt
`08_observability_exporter.md`), limited to its scope, with commit, push, PR
and merge. Work ran in the primary checkout on branch
`docs/d08-v9-observability` from `main` `4567af644`.

| Item | Observation | State |
| --- | --- | --- |
| Targets and `expected_state` | 33 active targets: 32 up; `flower` down with `expected_state="off"` (not in the HOME selection, no container) and no missing-target alert for it | Intentional-stop semantics hold live |
| `ObservationSelectionMissing` | Firing: `hyhome_expected_selection_info` is absent. Prometheus started on 2026-11-24 outside the launcher and mounts `prometheus.dev.yml` directly, so the source-bound selection overlay is not applied; the 2026-11-11 census row shows it cleared once by a launcher start | Criteria 83 and 85 stay pending |
| Approved HOME apply | The owner approved a launcher apply of the HOME selection with DEV data `on` (51 targets, plan fingerprint `2b24dde297da8d27`) after pulling the pinned `amazon/aws-cli:2.41.2@sha256:7a77ccb3…` that `seaweedfs-buckets` needs. `compose-start.py up` returned BLOCKED before any container changed | Blocked by the launcher |
| Launcher admission double count | Read-only reproduction: plan load, validation, overlay materialization, render, roles and footprint pass; `admit` refuses with `cpus_budget_exceeded` because the observed running containers (9.0 CPUs, 25.4 GiB) and the full reservation for the same selected services (6.6 CPUs, 18.5 GiB) are added against the 10-CPU limit. `_observed()` returns one aggregate budget, so a running selection can never be re-applied. The owner chose to record this and fix it as separate work. Fixed on 2026-11-27 (below) | Fixed |
| `HyhomeBackupStale` (critical) | Firing correctly: the last successful nightly backup is 37.6 h old. `hyhome-backup.service` failed on 2026-11-27 03:34 KST: `pg_dump` cannot load `timescaledb-2.30.3` in dev-pg (`template1`) after the image moved to TimescaleDB 2.32.1, so the dev-pg schema export and the run fail. The extension update in each affected dev-pg database is a data-store change for its owner | Routed to D03 and D09 |
| Stray container | `agitated_dijkstra` (`prom/prometheus:v3.14.0`), created 2026-11-18 and never started, outside Compose | Routed to D11 |

Launcher admission fix (2026-11-27, owner request "launcher admission 이중
계산 처리하여 수정하고 보완"): the observer in `scripts/operations/lab.py` now
also reports `service_budget`, each running product service's share of the
observed reservation. `Admission.admit` validates it (known running services
only, non-negative, not above the observed total) and, for `compose-start`
only, deducts the shares of the selected running services, which Compose
recreates in place. Other kinds, unselected running services and services
that are not running still count in full. With it the HOME plan predicts
9.6 of 10 CPUs and 26.8 of 27.3 GiB.

HOME selection apply (2026-11-27 18:30 to 18:33 KST, owner confirmed after the
fix merged at `f63c8bf8d`): `compose-start.py up` of the HOME plan with DEV
data `on` (51 targets, fingerprint `2b24dde297da8d27`) returned `STARTED`
with no recovery or cleanup pending. Prometheus now mounts the source-bound
`prometheus.yml` and `selection.yml`; `hyhome_expected_selection_info` is 1
and `hyhome_expected_jobs_total` 33; `ObservationSelectionMissing` cleared.
All 33 targets carry `expected_state`: 30 up and expected on, 2 optional
targets up while off, `flower` down while off and silent. The seven one-shot
jobs exited 0, `airflow-statsd-exporter` and `ollama-exporter` were
recreated, 57 containers run and none is unhealthy. `HyhomeBackupStale` went
back to pending only because Prometheus restarted; it clears after the next
successful backup (SPEC-0212 TSK-0052, D09 v9).

Before the apply, nothing in the HOME runtime was changed by this pass; the launcher wrote its
own overlay directory under `~/.local/share/hy-home/p07/2b24dde2…` and the
plan file under `_workspace/repo-support/analysis/p07/plans/`.

## Verification Evidence

### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Baseline and ownership | 82 | W87 | Git status and public documentation fingerprints | Clean 169c1b62f9a29738dde587b584418f9e93b78029 | PASS | Inputs and Authorization; Single-writer leases | required | - |
| D08 Airflow direct-start companions | 82 | W87 | `compose-start.py plan --target` membership and `test_compose_start` RED then GREEN | POL-0078 companion table; `main` `2f86dd9e3` | PASS | Scheduler, triggerer and dag-processor plans lacked `airflow-statsd-exporter` before; each now adds only the exporter; apiserver and worker plans unchanged at 7 targets | required | - |
| D08 HOME alert census | 83 | W88 | Read-only Prometheus targets, alerts and Alertmanager counters | HOME Prometheus and Alertmanager, 2026-11-08 | FAIL | 8 of 38 targets down (unselected services); 6 alerts firing incl. a doubled selection alert and a 6-day OpenBao Agent auth failure; Slack delivery 50/0 | required | - |
| D08 selection rule guard | 83 | W88 | promtool `rules.test.yml` RED then GREEN with the running Prometheus image | `alert_rules.local.selection.yml` | PASS | `ObservationSelectionInvalid` no longer fires without a selection; the invalid-selection case still fires | required | - |
| D08 selector COMPOSE_FILE binding | 82 | W87 | `test_compose_start` RED then GREEN and a live read-only plan | Root `.env` `COMPOSE_FILE`; `compose_start.py` | PASS | 3 new tests fail before and pass after (24 OK); live plan lists `docker-compose.yml` and both HOME overlays with hashes | required | - |
| Isolated image availability | 84 | W89 | Exact digest pull/readback and cached image inspection | Prometheus 3.15.1 and Alloy 1.20.1, linux/amd64 | PASS | Availability only; see Safety and evidence boundaries. | required | - |
| First isolated OTLP fixture | 84 | W89 | Pinned Alloy and Prometheus fixture exit and cleanup | Synthetic credentials and test-owned resources | PASS | Cleanup passed; source correction remained pending. See First isolated OTLP fixture below. | required | - |
| Corrected isolated OTLP fixture | 84 | W89 | Pinned Alloy and Prometheus fixture rerun and cleanup | Corrected frozen QA source; synthetic credentials and test-owned resources | PASS | Exit 0 and cleanup passed; trace/log transport, live Grafana and prior-state restore remain NOT_RUN. | required | - |
| Dashboard query fixture | 83 | W88 | Native isolated Prometheus query evaluation and OTLP regression | Eight changed panels, 11 PromQL expressions, synthetic data | PASS | Query results were checked for empty vectors, exit 0 and owned cleanup passed. A separate concurrent probe hit its 64 MiB limit (exit 137); it was not this fixture result. | required | - |
| Quality fixture regression | 84 | W89 | Synthetic/static suite and changed-line trace coverage | Final candidate QA source; subprocess internals excluded | PASS | 19 synthetic tests; 81/98 changed executable lines (82.7%) across synthetic and fixture runs. | required | - |
| Companion selection | 82 | W87 | Source and synthetic selection and CLI checks | Assigned source writer packet | NOT_RUN | Await actual receipts | required | - |
| Launcher candidate | 82 | W87 | Public target plan and synthetic launcher suite | Candidate source; synthetic inputs | FAIL | Earlier target plan exit 0 and 14 tests passed, but Compose v5.6.1 synthetic configuration exposed an active omitted dependency. Earlier approval was withdrawn; corrected review is separate below. | required | - |
| Corrected launcher review | 82 | W87 | Active optional dependency closure and independent review | Source digest prefix `2d17dd15`, CLI `3d2bd3e7`, tests `1c128b43` | PASS | 18 independent tests and corrected source review passed; later changes require re-review. | required | - |
| CI routing | 85 | W90 | Synthetic routing and workflow contract; independent review | Current P07 CI source | PASS | Five P07 routing tests and independent review passed; complete CI selector remains blocked by existing P03 parity and was interrupted. Manifest required staged recheck. | required | - |
| Document metadata | 85 | W90 | `check-document-metadata.py --mode check-changed` | Default local base and separate explicit `HEAD` retry | CANCELLED | Both runs interrupted with exit 130 after prolonged execution without a result; cause remains unconfirmed. | required | - |
| Expected targets and alert semantics | 83 | W88 | Generated configuration, promtool and selected-target proofs | Assigned observability writer packet | NOT_RUN | Await actual receipts | required | - |
| Candidate rule behavior | 83 | W88 | Pinned promtool rule tests, no network | Synthetic selected targets and failure/recovery inputs | PASS | 13 scenarios, exit 0 and temporary-input cleanup; includes Alloy off/on, progress, missing and recovery. | required | - |
| Independent observability review | 83 | W88 | Review of current source and independent unit tests | Observability module SHA prefix `25b640e0` | PASS | No further blocking findings; independent 10 tests passed. Reviewer did not rerun promtool; writer's 13-scenario evidence is separate. Source path-to-daemon race remains. | required | - |
| Observability coverage | 83 | W88 | Python trace and synthetic tests | Observability module SHA `25b640e094a6b953a98186ce8df25dd38ad00ec154b5be11f2bb5a96874f4d2f` | PASS | 274/311 executable lines (88.1%); 10 unit tests. | required | - |
| Public inventory refresh | 85 | W90 | `workspace-inventory.py scan --connections` and `validate` | Public inputs and retained prior review records | PASS | At the recorded scan: 41,939/41,939 file entries; whole-body 6/2,319 and partial 78/2,319; render 0/17; operation and restore 0/112. Subsequent changed inputs require refresh. | required | - |
| Authenticated OTLP delivery | 84 | W89 | Pinned isolated Alloy/Prometheus test | Owned synthetic fixture only | NOT_RUN | Await actual receipts | required | - |
| Selection and recovery handoff | 85 | W90 | Expected on/off, absent and recovery evidence | Current source and owner assessment | NOT_RUN | Await actual receipts | required | - |
| HOME OTLP canary | 84 | W89 | `executor_stage.py --home` through relay, HOME Alloy 4319, Prometheus and Grafana | Pinned cached images; project `hyhome-quality-canary` | FAIL | First run 11:58Z: relay not ready, exit 2; cleanup passed; cause UNKNOWN. See D08 Alloy 4319 and quality metrics on HOME. | required | - |
| HOME OTLP canary rerun | 84 | W89 | `executor_stage.py --home` through relay, HOME Alloy 4319, Prometheus and Grafana | Pinned cached images; project `hyhome-quality-canary` | PASS | Second run 12:06Z: summary counts equal in Prometheus (337 requests), forged identity replaced, 30/30 dashboard queries return data, cleanup passed. | required | HOME OTLP canary |
| HOME 4319 denial | 84 | W89 | POST without token and with a wrong token inside `alloy` | Live HOME receiver | PASS | Both `401 Unauthorized`. | required | - |
| HOME selector start | 85 | W90 | `compose-start.py up --plan` of `--selection HOME` after a matching dry run | Plan `c7a311e7…`, `main` `56dca2a34` | FAIL | START_FAILED: sealed OpenBao held dependents; Prometheus exit 64 on DEV `off` against `.env` `on`. See D08 HOME selector start after #828. | required | - |
| HOME selector recovery | 85 | W90 | Plain `up -d --no-deps` of stopped and looping containers, owner unseal and RUN-0103 `agent-restart`; health and config-hash census | Same `main`; containers listed in the section | PASS | All containers healthy, Agent authenticated, no config-hash drift; `ObservationSelectionMissing` stays until the owner decides the DEV gap. | required | - |
| Throttle alert census | 83 | W88 | Read-only Prometheus queries: throttle ratio over 4 days, throttled seconds, CPU, scrape duration; healthcheck timing | HOME Prometheus and containers, 2026-11-09 | PASS | Cause found: in-container healthchecks; see D08 container throttle alerts. | required | - |
| Throttle rule and healthcheck cost | 83 | W88 | promtool `container-throttle-alerts.test.yml` and `test_compose_baseline_gates` RED then GREEN | `alert_rules.local.infra.yml`; Airflow and observability Compose files | PASS | Old rule fired for the bursty case and the interval test failed before; both pass after; 145 tests OK, 31 skipped. | required | - |
| Throttle CI candidate quality | 83 | W88 | GitHub `candidate-quality` on #833 | Run 42530532757 | FAIL | `ci-gate-adapter-tests-skipped`: the promtool test skipped without its image inside an undeclared class. | required | - |
| Throttle CI skip declaration | 83 | W88 | GitHub `candidate-quality` on #833 | `ContainerThrottleAlertNativeTests` declared in `.github/workflow-contract.yml`; count 33 | PASS | Local replay with `docker` hidden: the test skips and the adapter skip validator passes; 193 tests OK. | required | Throttle CI candidate quality |
| HOME DEV-data selection | 85 | W90 | `test_compose_start` RED then GREEN and read-only HOME plans | POL-0078 1.15.0; `compose_start.py` | PASS | HOME with `on` failed `dev_state_conflict` before; 25 tests OK after; live plans 50 targets (`on`) and 45 (`off`). | required | - |
| HOME DEV-data start | 85 | W90 | `compose-start.py up --plan` of HOME with DEV data `on` | Plan `977274558bea`, `main` `b329bbe9d` | FAIL | START_FAILED: monitor provisioning refused while `template1` granted PUBLIC connect. | required | - |
| HOME DEV-data start rerun | 85 | W90 | `compose-start.py up --plan` of HOME with DEV data `on` | Same plan after the owner-approved `template1` revoke | PASS | STARTED; provisioning exit 0; later dry run recreates nothing; selection marker 1. | required | HOME DEV-data start |
| Non-HOME container recreate | 85 | W90 | Compose recreate and dry run of six named containers | Current source; pinned crawl4ai 0.9.5 | PASS | All six healthy; dry run recreates none. | required | - |
| Hermes scheduled run alert | 83 | W88 | Hermes log, n8n log, Traefik log and Prometheus alert readback | 2026-11-09 08:00 KST run | FAIL | `devops` undelivered: n8n execution 128 hit its 30-second timeout; `HermesResearchBlocked` firing; resolution unobserved. | required | - |
| Reboot: Prometheus overlay | 85 | W90 | Container log and mounts after the 2026-11-09 reboot | Plan `977274558bea` overlay under `/tmp` | FAIL | `/tmp` cleared; Docker bound empty root-owned directories; 26 restarts on `is a directory`. | required | - |
| Persistent overlay path | 85 | W90 | `tests.lib.ops.test_compose_observation` and `test_compose_start` | Overlay root `~/.local/share/hy-home/p07` | PASS | 35 tests OK; a group-writable step under home is refused; the real home is untouched. | required | - |
| Postgres stop signal | 85 | W90 | Throwaway `hy-home/mng-pg` containers stopped with and without `KILL`; live capability scan | Image `18.6-pgbackrest` | PASS | Without `KILL`: init EPERM, exit 1. With `KILL`: fast shutdown, exit 0. Only `mng-pg` and `dev-pg` match the pattern. | required | - |
| OpenBao HUP path | 85 | W90 | `test_openbao_audit_rotation` and a live `docker exec … kill -HUP 1` | Rule in `infra/03-security/openbao/config/logrotate/openbao` | PASS | Audit backend reloaded; no restart-manager stop; still unsealed. Host copy in `/etc/logrotate.d` still needs the owner install. | required | - |
| Clean-stop contract | 85 | W90 | `test_databases_stop_cleanly_on_host_shutdown` RED then GREEN; Compose render with `.env.example` | `mng-pg`, `dev-pg`, DB templates | PASS | Render: both have `KILL` and `1m0s`; OpenBao and valkey unchanged. | required | - |
| Never-run scrape jobs | 83 | W88 | Target and `expected_state` readback; 3-day `max_over_time(up)` | 8 down targets after the reboot | PASS | All 8 `off` and never up; 4 jobs commented out, 34 jobs remain in both configs. | required | - |
| HOME coverage gaps | 83 | W88 | Live label and target readback, Gatus probe, `test_gatus_oidc`, Compose suites, operations catalog | Five services named above | PASS | Agent panels added, Open WebUI probed, pushgateway stopped with 0 groups; 171 tests OK. | required | - |
| Reboot: OpenBao Agent restart | 85 | W90 | RUN-0103 `agent-restart` and audit readback | Issuer `4f2e7f9b`, journal `rolled_back` | FAIL | Helper sink container exceeded 20 s under I/O pressure (52 s measured); no server write. | required | - |
| Reboot: OpenBao Agent restart rerun | 85 | W90 | RUN-0103 `agent-restart` and audit readback | Same issuer after I/O eased (container start 11-22 s) | PASS | `issue rc=0`; journal `complete`; Agent healthy and authenticated at 06:32:40Z; health script exit 0; all rendered outputs present with 0640/0600. | required | Reboot: OpenBao Agent restart |
| Companion selection rerun | 82 | W87 | Source and synthetic selection and CLI checks | `compose-start.py plan --target` for `n8n-worker`, `airflow-scheduler` and `grafana` at `main` `11e41fb43`; `tests.lib.ops.test_compose_start` | PASS | All three plans exit 0; `grafana` pulls `loki` and `prometheus` as `optional-dependency`, `airflow-scheduler` adds provision job `airflow-init`; 25/25 tests OK. Plan only, nothing started. Independent re-review of post-`1c128b43` changes is not claimed. | required | Companion selection |
| Launcher candidate rerun | 82 | W87 | Public target plan and synthetic launcher suite | `compose-start.py plan --target` for `n8n-worker`, `airflow-scheduler` and `grafana` at `main` `11e41fb43`; `tests.lib.ops.test_compose_start` | PASS | The active optional dependency the earlier candidate omitted is now in the closure (`optional-dependency:grafana` rows); exit 0 and 25/25 tests OK. | required | Launcher candidate |
| Document metadata rerun | 85 | W90 | `check-document-metadata.py --mode check-changed` | This Task with explicit base `origin/main` (merge base `11e41fb43`) | PASS | `check-changed` selected 1 document, 0 violations, finished in 3 min 32 s on 2026-11-10. | required | Document metadata |
| Launcher re-review 2026-11-10 | 82 | W87 | Active optional dependency closure and independent review | Source digest prefix `f7ca8f45`, CLI `158400ce`, tests `1e395441` at `main` `5f4160d1a` | PASS | Independent re-review APPROVED: required, companion and active-profile optional closure, cycle detection and the overlay, plan-mismatch and partial-Prometheus refusals hold; `execute_plan` starts only plan targets. Minor follow-ups: implicit `network_mode`/`volumes_from`/`links` service references are not refused, two refusal tests accept any `ValueError`, missing-dependency and optional-cycle cases lack tests, one test needs Docker instead of skipping. | required | - |
| Authenticated OTLP delivery rerun | 84 | W89 | Pinned isolated Alloy/Prometheus test | `examples/operations/quality-metrics/acceptance.py` at `main` `5f4160d1a`; cached Alloy v1.20.1 `2aa2099a`, Prometheus v3.15.1 `fa330227`, probe `79e7a9b9` | PASS | Exit 0 on 2026-11-10: 22 PASS lines covering delta and cumulative counters and histograms, the unauthenticated producer rejected with 401, a missing identity dropped, retry and epoch reset; owned containers and network removed with no volume deletion. k6 stage not run; live Grafana datasource and prior-state recovery stay NOT_RUN. | required | Authenticated OTLP delivery |
| D08 HOME alert census 2026-11-11 | 83 | W88 | Read-only Prometheus targets, alerts and Alertmanager counters | HOME, 2026-11-11 14:26 KST | FAIL | 31 of 32 targets up; `flower` is down because it is not in the HOME selection (no container). Firing: `HermesResearchBlocked` (devops, business_ideas), `HermesResearchNoSuccess` (devops, TSK-0054), `ObservationSelectionMissing` (cleared by the HOME selector run after the OpenBao window); `PostgresHighRollbackRate` pending. Alertmanager notifications 30, failed 0. | required | - |
| D08 v9 target census | 83 | W88 | Read-only Prometheus targets and alerts API | HOME, 2026-11-27 17:10 KST | PASS | 32 of 33 up; `flower` down with `expected_state=off`; firing `ObservationSelectionMissing` and `HyhomeBackupStale` | required | - |
| D08 v9 HOME selection apply | 85 | W90 | `compose-start.py up --plan` of HOME with DEV data `on` | Plan `2b24dde297da8d27`, `main` 4567af644, owner approval 2026-11-27 | FAIL | BLOCKED by admission `cpus_budget_exceeded` (double-counted running selection); no container changed | required | - |
| D08 v9 backup failure | 83 | W88 | `systemctl show` and journal of `hyhome-backup.service`; backup timestamp metric | HOME, 2026-11-27 | FAIL | Exit 1 at 03:34 KST; `pg_dump` cannot load `timescaledb-2.30.3`; last success 37.6 h earlier | required | - |
| D08 v9 admission RED | 85 | W90 | `python3 -m unittest tests.lib.ops.test_environment_admission` (four new cases) | Branch `fix/launcher-admission-reconcile` before the change | FAIL | In-place re-apply refused with `cpus_budget_exceeded`; a negative `service_budget` was not refused | required | - |
| D08 v9 admission GREEN | 85 | W90 | `python3 -m unittest tests.lib.ops.test_environment_admission` (four new cases) | Same branch after the change | PASS | All four pass; other kinds and non-running services still refused | required | D08 v9 admission RED |
| D08 v9 admission suites | 85 | W90 | `python3 -m unittest` over the seven modules that import admission or lab; ruff | Same branch | PASS | 380 tests OK, 1 skipped; ruff clean | required | - |
| D08 v9 admission prediction | 85 | W90 | Read-only `_observed()` with the HOME plan footprint, no claim | HOME, plan `2b24dde297da8d27` | PASS | CPUs 9.0 used, 6.0 in place, 6.6 requested: 9.6 of 10; memory 26.8 of 27.3 GiB | required | - |
| D08 v9 HOME selection apply after the fix | 85 | W90 | `compose-start.py up --plan` of HOME with DEV data `on` | Plan `2b24dde297da8d27`, `main` f63c8bf8d, owner confirmation 2026-11-27 | PASS | `STARTED`; seven jobs exit 0; two exporters recreated; 57 running, 0 unhealthy | required | D08 v9 HOME selection apply |
| D08 v9 selection readback | 83 | W88 | Prometheus mounts, `hyhome_expected_selection_info`, `hyhome_expected_jobs_total`, targets and alerts API | HOME after the apply, 2026-11-27 18:34 KST | PASS | Overlay mounted; selection 1, 33 jobs; every target labelled; `flower` off and silent; `ObservationSelectionMissing` cleared | required | - |
| D08 v9 selection rule tests | 83 | W88 | `promtool test rules` of `tests/validation/fixtures/p07-observation/rules.test.yml` against `alert_rules.local.selection.yml` | Live image `prom/prometheus:v3.16.0`, no network | PASS | 13 cases SUCCESS, including expected-target-absent and no-selection-marker | required | - |
| D08 v9 census after apply | 83 | W88 | Read-only Prometheus targets, alerts and Alertmanager counters | HOME, 2026-11-27 19:10 KST | PASS | 33 targets labelled; only `HyhomeBackupStale` firing (true positive, D09) and active in Alertmanager; 0 failed notifications on every integration | required | D08 HOME alert census, D08 HOME alert census 2026-11-11 |
| D08 v9 expected-target proofs | 83 | W88 | Generated configuration, promtool and selected-target proofs | HOME after the apply, 2026-11-27 | PASS | Overlay `selection.yml` generated from plan `2b24dde297da8d27`; promtool 13 cases SUCCESS; selected targets labelled and read back | required | Expected targets and alert semantics |
| D08 v9 HOME selector start | 85 | W90 | `compose-start.py up --plan` of `--selection HOME` after a matching dry run | Plan `2b24dde297da8d27` after the dry run that listed the recreations, 2026-11-27 | PASS | `STARTED`, no recovery pending | required | HOME selector start |
| D08 v9 Hermes alert review | 83 | W88 | Hermes log, n8n log, Traefik log and Prometheus alert readback | Server A and HOME, 24 h to 2026-11-27 19:40 KST | PASS | No Hermes alert firing; research last success about 12.7 h ago on all three series (rule threshold 26 h); 0 overdue cron jobs, scheduler heartbeat 12.6 s; 0 Hermes API errors. The 16 gateway lines are handled agent tool warnings (re-emitted calls, an unconfigured kubectl, refused dangerous heredoc commands, `submit_research_report` refused by its source-quality gate). Traefik by status field: 728 2xx, 56 3xx, 39 4xx, 0 5xx | required | Hermes scheduled run alert |
| D08 v9 backup recovered | 83 | W88 | `systemctl show` and journal of `hyhome-backup.service`; backup timestamp metric | HOME, 2026-11-27 19:51 KST, after the SPEC-0212 TSK-0052 `template1` update | PASS | `hyhome-backup.service` Result=success, deactivated successfully; backup timestamp 0.03 h old; `HyhomeBackupStale` cleared. `seaweedfs-filer` memory alerts went pending at 19:49 KST during the backup write (308 of 512 MiB afterwards) | required | D08 v9 backup failure |
| Reboot: Prometheus overlay 2026-11-29 | 85 | W90 | Container log and mounts after the 2026-11-09 reboot | HOME after the 2026-11-29 10:31 KST reboot; plan `2b24dde297da8d27` overlay under `~/.local/share/hy-home/p07` | PASS | `prometheus.yml` and `selection.yml` bound from the persistent overlay; healthy, 0 restarts, 0 error lines since boot; config reload success; 24 groups, 212 rules | required | Reboot: Prometheus overlay |
| Selection and recovery handoff 2026-11-29 | 85 | W90 | Expected on/off, absent and recovery evidence | HOME after the 2026-11-29 reboot, 11:53 KST, after the owner's unseal and RUN-0103 `agent-restart` | PASS | Expected jobs 33; 32 of 33 targets up, `flower` down with `expected_state=off`. 56 running, 8 stopped init/one-shot jobs exited 0. Recovery: OpenBao sealed at boot, owner unsealed; Agent restart with issuer `3544cccd` (a first run with the stale `4f2e7f9b` refused on the image pin and issued nothing); SearXNG fixed and recreated (SPEC-0204 TSK-0027); `gatus` and `oauth2-proxy` recovered once Keycloak was healthy. Firing: `HermesResearchBlocked`/`HermesResearchNoSuccess` (devops, SPEC-0204 TSK-0026) and `OpenBaoAgentAuthFailure` from the sealed period, cleared by 11:58 KST | required | Selection and recovery handoff |

### Resolution Links

None: nothing was recorded here before this Task moved to the common form.

## Acceptance Decision

### Criterion Decisions

The first isolated fixture run exercised Alloy self metrics, counter and
histogram delivery, labels, authentication rejection, identity and replay,
Prometheus interruption and retry, and a new Alloy epoch. It preceded an
identified stderr-reflection correction, so final source needs a new check.
Actual Grafana, trace and log delivery and durable restore remain NOT_RUN.

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 82 | accepted | Companion selection, Launcher candidate, Corrected launcher review, Companion selection rerun, Launcher candidate rerun, Launcher re-review 2026-11-10 | Accepted by owner @buenhyden on 2026-11-10: current target plans and the 25-test suite pass and the independent re-review approves the current source. Four minor follow-ups stay open as recorded in the re-review row. | SPEC-0212 TSK-0046 |
| 83 | accepted | D08 v9 census after apply, D08 v9 expected-target proofs, D08 v9 selection readback, D08 v9 selection rule tests, D08 v9 Hermes alert review | Accepted by owner @buenhyden on 2026-11-27 in this chat after the HOME selection apply, the live readback, the 13 promtool cases and the Hermes and Traefik log review. | SPEC-0212 TSK-0046 |
| 84 | accepted | Authenticated OTLP delivery, Authenticated OTLP delivery rerun | Accepted by owner @buenhyden on 2026-11-10 on the pinned isolated fixture: authenticated OTLP delivery passes and an unauthenticated producer is rejected. Live Grafana datasource and prior-state recovery stay NOT_RUN. | SPEC-0212 TSK-0046 |
| 85 | accepted | D08 v9 HOME selector start, D08 v9 HOME selection apply after the fix, D08 v9 selection readback, Reboot: Prometheus overlay 2026-11-29, Selection and recovery handoff 2026-11-29 | The owner accepted on 2026-11-27 in this chat; the two reboot rows were recorded after the 2026-11-29 reboot. | SPEC-0212 TSK-0046 |

### Remaining Conditions

Some final local gates remain pending. Actual HOME
operation, alert delivery, operational restore, remote CI and final acceptance
remain NOT_RUN until separately evidenced and authorized.

The observability writer reproduced a workspace-boundary issue: the existing
workspace and `_workspace` directories are group writable. Actual public
`obs-core`/DEV-off plan materialization rejects that path with
`unsafe_output_directory`; a synthetic group-writable directory is also
rejected with permissions unchanged (9 unit tests pass). Independent review
opposed weakening this check because an ancestor can be rebound. The operating
command was not run. Synthetic selection or rule passes do not resolve it.
The candidate now offers a separate protected temporary output under a
root-owned sticky `/tmp`, with UID-owned mode-0700 directories and rejection
of symlinks, preemption or mismatched existing output. An owned host temporary
fixture passed for a synthetic 0775 source root; the sandbox's `/tmp` has a
different owner and was rejected. This does not prove application on the
actual workspace. Temporary cleanup or reboot requires regeneration from a
verified plan before container restart; Compose source group-writer trust and
the path-to-daemon race remain separate limitations.

D08 v9 (2026-11-27): criteria 83 and 85 stay pending until the selection
overlay is applied on HOME and the expected-target, missing and recovery
alerts are read back. The launcher admission double count is fixed and the HOME
selection is applied. The owner accepted criteria 83 and 85 on 2026-11-27;
criterion 83 is recorded after the Hermes and Traefik log review; criterion
85 waits on a reboot observation of the overlay. The earlier "100 Traefik
5xx" figure counted the request-counter field; by the status field there
were none. The dev-pg TimescaleDB
extension update (D03, D09) and the stray `agitated_dijkstra` container
(D11) are routed to their owners.

## Handoff

### Promotion Receipt

None: nothing was recorded here before this Task moved to the common form.

### Next Owner

The launcher admission fix is merged and the HOME selection is applied. The
owner accepted criteria 83 and 85 on 2026-11-27; criterion 83 is recorded;
D08 records criterion 85 once the overlay is observed after the next host
reboot. The dev-pg
TimescaleDB extension update goes to D03 and D09 and is urgent, because the
nightly backup fails until it is done. D11 removes `agitated_dijkstra`.
