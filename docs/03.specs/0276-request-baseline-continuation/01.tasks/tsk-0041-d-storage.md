---
title: "D-STORAGE Dataset Placement Task"
version: "0.11.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0041"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-06"
---

# D-STORAGE Dataset Placement Task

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

Own AC-0045 and W44 in the [Spec](../spec.md) and [Plan](../plan.md): D-STORAGE stage 1 (T01 inventory, T02 collector, T03 POL-0102-R7).

##### Inputs and Authority

On 2026-12-06 (KST) the user asked, in this chat, to run `prompts/docker/05_D-STORAGE.md` of the workspace task prompt package v13, limited to that prompt, through commit, push, PR and merge. The work was split into stages and this Task covers stage 1 only. Owner decision Q11 governs the placement rule: a database, WAL or latency-sensitive queue may move to SSD only when measured gates pass and its independent backup stays on another physical device; bulk, archive and backup data stay on HDD; Kafka stays on HDD unless measured otherwise. No data move, mount, sysctl or container change is in scope. Work runs on branch `feat/d-storage-stage1` from `2fd745a2b`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Dataset inventory (D-STORAGE-T01)

`scripts/operations/storage-inventory.py` prints one JSON line per container mount or named volume, with these fields:

- compose project and service, container state and image ID;
- source and destination, and the volume driver with option names only;
- the filesystem's major:minor, UUID and statvfs size and use;
- the physical disks found by following dm/LVM slaves to the parent disk, and SSD or HDD from `queue/rotational`.

`--sizes` adds a walk of each source path. It reads `docker inspect`, `/proc/self/mountinfo`, `/sys` and `/dev/disk/by-uuid` only, and needs no root. Mounts under a `secrets` path are skipped and only counted. Environment variables, label values other than compose project and service, and volume option values are never printed.

On HOME (2026-12-06, from `2fd745a2b` plus this branch) it printed 209 rows and skipped 162 secret mounts:

| Rows | Count |
| --- | --- |
| Named volumes on HDD (sdb) | 111 |
| Named volumes on SSD (dm-0 on sda): `prometheus-data`, `tempo-data` | 2 |
| Bind mounts on SSD (repository configuration under `/home/hyunyoun/data`) | 77 |
| Bind mounts on HDD | 16 |
| Unknown device: `/proc` and `/sys` of node-exporter and cadvisor | 3 |
| Orphan volumes: 20 anonymous and `hy-home-infra_renovate-cache` | 21 |
| Stopped containers: seven one-shot init and provision jobs | 16 rows |

mng-pg, dev-pg, both Valkey instances, Kafka, Qdrant, Loki, Pyroscope, Alloy, the registry and the Firecrawl Redis volume are on HDD, which matches POL-0102. Nothing was deleted; orphan ownership is unconfirmed (POL-0102-R18).

###### Write-rate collector (D-STORAGE-T02)

- `storage_write_rate.py` no longer has a fixed store list. `compare` reports every container in either snapshot.
- `collect` finds each container's cgroup v2 directory from `/proc/<pid>/cgroup`, falling back to `system.slice/docker-<id>.scope`. It also writes `<label>.receipt.json` with:
  - collector version 2 and the boot ID;
  - each container's ID, image ID and cgroup path;
  - each device's major:minor and filesystem UUID;
  - the sha256 of the three raw files.
- When both snapshots carry a receipt, `compare` rejects:
  - an edited or malformed file;
  - a boot ID change, as a reboot;
  - a container replaced under the same name, or with another image.
- A store with zero measured writes now defers instead of counting as eligible. Short windows, counter resets and missing rows stay invalid as before.
- Each valid store row is marked `bytes_bound: upper`, because dm-0 repeats the SSD line. The output names the SMART-based years as a cumulative lifetime average, not a trend.
- Snapshots from before this change (the 2026-10-19 t0) still compare and report `receipts: absent`.

###### POL-0102-R7 (D-STORAGE-T03)

POL-0102 1.1.0 replaces "databases stay on HDD" with the Q11 gate:

- **R7:** a database, WAL or latency-sensitive queue moves to SSD only after all of these pass:
  - measured p95/p99 latency;
  - capacity, including growth, rewrite, migration copy, backup staging and headroom;
  - the added daily writes;
  - SSD wear.

  Its backup must also stay on another physical device (POL-0021).
- **R19:** bulk, archive, backup and Kafka data stay on HDD.
- **R20:** every dataset decision stays `DEFERRED` until two snapshots at least 24 h apart are compared.

The 25 GiB headroom and the 5-year life budget stay, marked for stage 2 re-examination with the SMART reading below.

###### SMART reading (owner-run)

The owner ran `smartctl` 7.4 on 2026-12-06 07:07 KST and pasted the values into this chat:

| Device | Reading |
| --- | --- |
| SSD sda Crucial MX300 275 GB, firmware M0CR040, TRIM | Percent lifetime remaining 74 (26 % used); Total LBAs written 87,460,935,517 x 512 B, about 44.78 TB; power-on 41,036 h (about 4.7 years), so about 26 GB/day on average; average block-erase count 398; reallocated, reported-uncorrectable, CRC, program-fail and erase-fail all 0; 34 °C (max 52) |
| HDD sdb Toshiba DT01ACA300 3 TB 7200 rpm | Reallocated, pending, offline-uncorrectable and CRC all 0; power-on 41,121 h; start-stop 8,324; load-cycle 8,358; 45 °C (max 58) |

The two endurance views disagree.

- **Wear indicator:** 26 % in 4.7 years leaves about 13 years at the cumulative average rate.
- **Rated TBW (confirmed 2026-12-06):** Crucial's official MX300 product flyer lists 80 TBW for the 275 GB model (about 43 GB/day for 5 years; <https://uk.crucial.com/content/dam/crucial/ssd-products/mx300-full/flyer/crucial-mx300-ssd-full-productflyer-a4-emea-en.pdf>), matching TechPowerUp's SSD database. Some Crucial pages and retailers cite 220 TBW, which is a family or larger-capacity figure, not this capacity's rating. 44.78 TB written of 80 TBW leaves about 35.2 TB; at about 26 GB/day that is about 3.7 years, already below the 5-year budget.

An SSD move must therefore add very little daily write. Both disks are the same age, so a backup on a different physical device is a stage 2 gate. The HDD temperature is a D-OBS handoff item.

###### Apply checklist for 2026-12-07 after 10:08 KST (execution note)

Run from the main checkout after `git fetch && git merge --ff-only origin/main`, one step at a time; each live step needs the owner's approval for that exact target, and a failed check stops the sequence. Record each step in its owning Task.

0. **NuQ backup check (TSK-0044, #1520 `963322e2d`):** after the 2026-12-07 03:31 KST `hyhome-backup.service` run, `systemctl show hyhome-backup.service -p Result -p ExecMainStatus` is `success`/`0`; `docker compose --profile backup run --rm --no-deps restic cmd state ls latest | grep firecrawl-nuq.dump` lists the dump in the newest state snapshot (without `cmd state` the command reads the host repository, which holds no NuQ dump; corrected after the 2026-12-07 run) (the restic job reads its repository and password from its own mounts; print nothing else). Then one isolated restore per RUN-0113 step 9 into a throwaway PostgreSQL with no network, compare the `nuq` and `firecrawl_gate` row counts with the source, and remove the throwaway container and its volume. A failed run or a missing dump stops here and is fixed before step 1.
1. **t1 and comparison (this Task, E08):** `python3 scripts/operations/storage-write-rate.py collect ~/.local/state/hy-home/storage-write-rate/2026-12-06b t1`, then `python3 scripts/operations/storage-write-rate.py compare ~/.local/state/hy-home/storage-write-rate/2026-12-06b --smart-used-percent 26 --smart-host-bytes 44780000000000`. Containers recreated after t0 (alertmanager, both valkey exporters, cadvisor, searxng, searxng-gate, traefik) defer by design. Add p95/p99 await per device from Prometheus `node_disk_*` over the same window.
2. **AC-0045 and placement:** record E08; AC-0045 becomes accepted on PASS (owner already approved). Decide keep/move/defer per dataset under POL-0102-R7/R19/R20 with the 80 TBW / 3.7-year SSD finding; this gates D-TUNE proposals 3–5 and W2.
3. **Gate fixes #1499 (TSK-0036):**
   - `docker compose --profile searxng up -d --no-deps --force-recreate searxng-gate`
   - `docker compose --profile crawl4ai up -d --no-deps --force-recreate crawl4ai-gate`
   - `docker compose --profile firecrawl build firecrawl-gate && docker compose --profile firecrawl up -d --no-deps --no-build firecrawl-gate`
   - Verify: healthy; identities `docker exec searxng-gate sha256sum /app/searxng_gate.py`, `docker exec crawl4ai-gate sha256sum /app/crawl4ai_gate.py`, `docker inspect -f '{{.Image}}' firecrawl-gate`; an unauthenticated request to each gate still answers 401/302 as before. Rollback: recreate from the previous commit's files (scripts) or the previous image ID (Firecrawl).
   - Then send B the deployment notice (below); the Firecrawl retest at 05:00–05:10 UTC depends on it.
4. **Loopback removal #1501 (TSK-0036):** `docker compose --profile searxng up -d --no-deps --force-recreate searxng`; `docker compose --profile obs up -d --no-deps --force-recreate alloy` (also activates the D-OBS gate log metrics); `docker stop crawl4ai-loopback && docker rm crawl4ai-loopback`; `docker network rm crawl4ai_host_net`. Verify: `ss -tln` has no 8890, 4320 or 11235; Hermes OTLP still arrives via `hermes-otlp`; `hy_search_gate_requests_total` appears after the next request. Rollback: recreate from the commit before #1501. This one Alloy recreate also applies the D-OBS gate log pipeline (TSK-0044); do not recreate Alloy a second time.
   - **Webhook source allowlist #1506 (TSK-0047, HERMES-MOVE-H01):** mark ready, merge when green, fast-forward. Traefik's file provider applies it on merge (no recreate). Verify: the Traefik log shows the configuration reload without errors; `infra/01-gateway/traefik/dynamic/hermes-webhook.yml` on main allows the `.22` source only (`192.168.0.13` absent); the next `.22` webhook request is accepted (or, with none due, the route still answers a non-`.22` source with 403). Rollback: merge a revert of #1506.
5. **SearXNG shares #1512 + agent credentials (TSK-0043, TSK-0048):** mark #1512 ready, merge when green, fast-forward, `docker compose --profile searxng up -d --no-deps --force-recreate searxng-gate`; then the owner runs the TSK-0048 credential commands (four htpasswd users, Firecrawl and Crawl4AI consumer entries edited in place) and recreates Traefik. Verify: gate LIMITS hermes 7, openclaw 4, agents pool 4 under 15/6/3. Tell B hermes' share is now 7 before or with the apply. Rollback: `TOTAL`/shares revert commit and gate recreate.
6. **D-TUNE CPU #1504 (TSK-0045):** mark ready, merge when green, fast-forward, `docker compose up -d --no-deps airflow-triggerer node-exporter`. Verify: `docker inspect -f '{{.HostConfig.NanoCpus}}'` = 1e9 for both; throttling falls over the next hour. Rollback: revert to 0.50 and recreate. Not in the same wave as any D-UPGRADE change to these services.
   - **Firecrawl metrics proxy #1522 (TSK-0044):** after t1 only, because Prometheus is a measured SSD store. Merge main into #1522, mark ready, merge when green, fast-forward; `docker compose --profile firecrawl up -d --no-deps firecrawl-metrics-proxy`; `docker compose --profile obs up -d --no-deps --force-recreate prometheus`. Verify: the proxy is healthy; the scrape jobs `firecrawl-nuq-worker`, `firecrawl-nuq-prefetch` and `firecrawl-reconciler` are `up`; `docker inspect -f '{{json .NetworkSettings.Networks}}' firecrawl-api` does not list `firecrawl_metrics_net`; the four Firecrawl rules load without error. Rollback: stop and remove `firecrawl-metrics-proxy`, recreate Prometheus from the commit before #1522.
7. **W0b (TSK-0042):** one service at a time, after the placement decision. Valkey 9.2.1: drain the writers per RUN-0053's drain section (`docker compose stop n8n n8n-worker airflow-scheduler airflow-worker`), owner-run `BGSAVE` and a copy of the AOF set as in the existing Valkey procedure, `docker compose up -d --no-deps mng-valkey` then `dev-valkey`, verify `redis_up=1` and queue consumers, restart the writers. SeaweedFS 4.56 (after 2026-12-07 11:50 KST): filer metadata export and volume backup, then `docker compose up -d --no-deps seaweedfs-master seaweedfs-volume seaweedfs-filer seaweedfs-s3`; verify Loki/Tempo/MLflow writes. Rollback: image rollback only before new writes; after them restore from the backup and reconcile.
8. **Swappiness (this Task, F):** after step 1 shows SSD write volume, owner runs `sudo sysctl vm.swappiness=10` and persists it in `/etc/sysctl.d/`; rollback `sudo sysctl vm.swappiness=60`.

B notice after step 3 (A = Linux in B's lettering): "Gate diagnostic fixes deployed at (UTC), main (merge SHA) (#1499): searxng_gate.py sha256 …, crawl4ai_gate.py sha256 …, firecrawl-gate image ID …. Client hang-ups now log `status=499 class=CLIENT_CLOSED ready_status=(upstream status)`; Crawl4AI 504 lines carry profile, deadline_s and elapsed_ms. The Firecrawl retest window 05:00–05:10 UTC stands: one request, no retries."

###### t1 apply and placement decision (2026-12-07)

Steps 0 to 6 of the checklist ran on 2026-12-07 with the owner's approval of the apply ("t1 진행"); step 7 (W0b) waits for the owner's separate confirmation and step 8 is the owner's sudo run.

- **Step 0:** the NuQ backup and isolated restore passed (E11).
- **Step 1:** t1 was collected at 11:23:13 KST and compared (E08). SSD sda wrote 28.87 GB/day and HDD sdb 109.1 GB/day over 25.3 h.
- **Step 2, placement:** every dataset is **KEEP** on HDD: mng-pg, dev-pg, both Valkey instances, Kafka, Qdrant, Loki and the NuQ PostgreSQL. 80 TBW less 44.78 TB written leaves about 35.2 TB, which at 28.9 GB/day is about 3.3 years, under the 5-year budget. The wear indicator's 12.1 years is a cumulative lifetime average, not the binding gate. POL-0102-R7 requires every gate to pass, so no database, WAL or queue moves to SSD. `prometheus-data` and `tempo-data` stay on SSD for now; moving them to HDD (p99 write await about 109 ms) is a stage-2 review item. The owner's standing instruction to proceed with the recommendation ("권장사항으로 진행") and the earlier AC-0045 approval cover this decision.
- **Consequences:** the W2 placement gate is satisfied; its date gate (2026-12-09 02:49 KST) remains. D-TUNE proposals 3 and 4 proceed with the HDD values `random_page_cost` 4 and `effective_io_concurrency` 16 (TSK-0045).
- **Steps 3 to 6** are recorded in TSK-0036, TSK-0043, TSK-0045 and TSK-0047.

###### v18 V18-F03 journald and `/tmp` attribution (2026-12-10 21:00–22:00 KST)

- **journald:** defaults plus `ForwardToSyslog=yes` with rsyslog inactive, so nothing is written twice; 2.5 GB of journals; about 1,950 lines an hour. That volume cannot carry the 2.47 GB/day measured for journald (E18), which therefore comes from journal file and index writes rather than message text; a direct byte measurement belongs to the v4 window.
- **Largest line source:** 1,200 lines an hour (62 %) were AppArmor `ptrace` denials of `node_exporter` under `docker-default`. An isolated run of the live image proved the `processes` collector alone causes them (20 denials in 6 scrapes; 0 without it) while its counts still came through. Owner decision: drop the collector (draft PR #1606, merged after the W2/W1b window, then node-exporter alone is recreated).
- **`/tmp`:** 9.4 GB on the SSD root, 8.6 GB of it agent scratch (one-off Gateway source copies). Owner decision: `/tmp` as tmpfs, `size=6G`, through `tmp.mount` with a drop-in; the owner enabled it (it mounted on the live system), cleared the hidden old `/tmp` through a bind mount (SSD 112 to 103 GB used) and enabled the unit. Scripts still needed for the 2026-12-11 windows were rebuilt into `~/.local/state/hy-home/scripts/` (outside `/tmp`).

###### v19 D-STORAGE recheck (2026-12-11 03:20 KST)

Read-only (E20). Devices: `sda` Crucial CT275MX300 (SSD, SATA), `sdb` Toshiba DT01ACA300 2.7 TB (HDD); Docker data root `/home/hyunyoun/storage/docker-root/docker`. `/tmp` is the 6 GiB tmpfs from E19 (`tmp.mount` enabled, 76 MB and 1 % of inodes used); it is not reinstalled, emptied or forced to `noswap`. Memory pressure is 0; swap holds 5.3 of 8 GiB (cold pages, `vm.swappiness` 10 from E12), noted for D-TUNE. `/proc/pressure/io` reads some 12 % and full 8.4 % over 300 s, the known HDD contention.

- KEEP stays for the 56 rows of the v3 window (E17); `prometheus-data` and `tempo-data` stay on the SSD (E17 decision). No MOVE is approved, so T06 is `N/A`.
- Next window: the same collector (version 3, `scripts/operations/storage-write-rate.py collect`) takes t0 once the W2/W1b recreates have actually finished, and t1 at least 24 h later. The 2026-12-11 04:35 window was missed (TSK-0042), so the plan is the 2026-12-12 04:35 KST window and t0 is set by the recorded apply, never by the plan; it is labelled a v4 window but no collector version 4 exists. Only the 14 DEFER rows and the services recreated by W2/W1b, the D-TUNE recreates (TSK-0045 E18) and `/tmp` are compared; the 56 KEEP rows are not remeasured.
- SMART for the rated-TBW check (`rated-tbw-bytes` 80000000000000 for the 275 GB MX300) needs sudo and is owner-run with t1. A future t1 is not recorded as observed.

###### v3 t0 after the W2/W1b apply (2026-12-12)

`python3 scripts/operations/storage-write-rate.py collect ~/.local/state/hy-home/storage-write-rate/2026-12-12-v3 t0` at 08:57 KST, after the six W2/W1b services and the Grafana and MLflow updates settled. t1 follows 24 h later; the stage-2 placement review uses this pair.

###### Owner decision 2026-12-15

Source: user

In chat on 2026-12-15 the owner, @buenhyden, directed that the Stage 03 records lagging finished work are closed. Every criterion this Task decides is accepted and every Plan pair it holds has PASS evidence, so it is completed; the open items under Remaining Conditions move to the durable owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0041 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0041 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0041 | in-progress | completed | #owner-decision-2026-12-15 |

##### Blockers and Decisions

- Snapshot t0 and t1 read host counters. The owner approves t0 right after the merge and t1 at least 24 h later.
- Stage 2 (per-dataset gates, the 25 GiB and 5-year re-examination, the rated TBW check) and stage 3 (any approved move) need their own Task and owner approval.
- Handoffs are named only. D-TUNE covers IO pressure and scheduler, D-UPGRADE covers disk replacement given the age, and D-OBS covers HDD temperature and SMART alerts.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0045 | W44 | observation | HOME sda and sdb, 2026-12-06 07:07 KST, run by the owner | smartctl 7.4 | `sudo smartctl -i -A /dev/sda`; `sudo smartctl -i -A /dev/sdb` | 0 | PASS | Values as recorded under SMART reading; no serial number recorded | true | - |
| E02 | AC-0045 | W44 | automated | New inventory tests before the library existed | Python 3.12 unittest | `python3 -m unittest tests.lib.ops.test_storage_inventory` | 1 | FAIL | Witnessed RED: import error, `storage_inventory` did not exist | true | - |
| E03 | AC-0045 | W44 | automated | Branch with the library and command | Python 3.12 unittest | `python3 -m unittest tests.lib.ops.test_storage_inventory` | 0 | PASS | 11 tests: HDD volume via bind device, LVM to the physical SSD, mixed and unknown devices, secrets, environment, label and option values absent, orphan, stopped and unlabelled flags, dm slave chain, longest-prefix mount, octal escapes, size walk, CLI help | true | E02 |
| E04 | AC-0045 | W44 | automated | New collector tests before the change | Python 3.12 unittest | `python3 -m unittest tests.lib.ops.test_storage_write_rate` | 1 | FAIL | Witnessed RED: 7 of 23 errored (discovery, cgroup path, receipts, edited file, reboot, replacement, zero-write DEFER) | true | - |
| E05 | AC-0045 | W44 | automated | Branch with the generalised collector | Python 3.12 unittest | `python3 -m unittest tests.lib.ops.test_storage_write_rate` | 0 | PASS | 23 tests OK, including every earlier window, restart, counter, SMART and t0-compatible accounting case | true | E04 |
| E06 | AC-0045 | W44 | observation | HOME, 2026-12-06 | Python 3.12, docker CLI | `python3 scripts/operations/storage-inventory.py` | 0 | PASS | 209 rows, 162 secret mounts skipped; summary under Dataset inventory | true | - |
| E07 | AC-0045 | W44 | automated | Branch head | Python 3.12, markdownlint-cli2, ruff | `check-script-manifest.py`; `check-github-workflow-contract.py`; `python3 -m unittest tests.lib.test_surface_ownership tests.lib.gate.test_github_workflow_contract`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode all --changed`; markdownlint; ruff | 0 | PASS | Manifest and workflow contract PASS; 106 tests OK across surface ownership, workflow contract and both storage suites; metadata 44 selected, 0 violations; links no failure (2 pending dispositions); markdownlint 0 errors on 6 files; ruff clean | true | - |
| E08 | AC-0045 | W44 | observation | Snapshots t0 (2026-12-06 10:07:16 KST) and t1 (2026-12-07 11:23:13 KST) in `~/.local/state/hy-home/storage-write-rate/2026-12-06b`; Prometheus `node_disk_*` over the same window | Python 3.12, docker CLI, Prometheus 5m rate over a 25 h subquery | `python3 scripts/operations/storage-write-rate.py collect ~/.local/state/hy-home/storage-write-rate/2026-12-06b t1`; `python3 scripts/operations/storage-write-rate.py compare ~/.local/state/hy-home/storage-write-rate/2026-12-06b --smart-used-percent 26 --smart-host-bytes 44780000000000` | 1 | PASS | Window 90,957 s (25.3 h), receipts verified. sda 28.87 GB/day, sdb 109.1 GB/day; wear-indicator `ssd_years_baseline` 12.09. 61 valid stores and 10 DEFER: airflow-triggerer, cadvisor, dev- and mng-valkey-exporter (no writes), firecrawl-gate, k3d-hyhome-server-0, searx-probe-2 (missing), searxng, searxng-gate, traefik. The exit 1 comes from the DEFER rows only. Top writers (GB/day): alloy 14.99, pyroscope 11.60, prometheus 10.03 (SSD), mng-pg 7.97, tempo 2.66 (SSD), firecrawl-api 2.27, loki 2.24. Await avg/p95/p99 (ms): sda write 0.4/0.8/1.4, read 0.3/0.6/0.9; sdb write 49.3/73.1/109.4, read 39.6/69.8/105.2 | true | - |
| E09 | AC-0045 | W44 | observation | HOME 2026-12-06 ~04:10 UTC, read-only | systemctl, findmnt, swapon, sysfs, docker CLI, git grep | `systemctl show docker containerd -p RequiresMountsFor`; `/etc/fstab`; `findmnt -no SOURCE,FSTYPE,OPTIONS,UUID /home/hyunyoun/storage`; `/etc/docker/daemon.json` key names; `docker info`; containerd `root`; `swapon --show`; `vm.swappiness`; `/sys/block/sd[ab]/queue/{scheduler,read_ahead_kb}`; `git grep -c 'create_host_path: false'`; `infra/common-optimizations.yml` logging | 0 | PASS | Both `docker.service` and `containerd.service` have `RequiresMountsFor=/home/hyunyoun/storage`; fstab mounts that path by `UUID=bc415c42-adea-4fad-90f2-e5eb88dce600` (ext4, `defaults,noatime`, pass 2) and the mounted filesystem has that UUID (`/dev/sdb`). Docker `data-root` `/home/hyunyoun/storage/docker-root/docker` and containerd `root` `/home/hyunyoun/storage/containerd` are on the HDD; `daemon.json` keys `builder`, `data-root`, `runtimes`. Swap is the file `/swap.img` on the SSD root, 8 GiB with 3 GiB used, `vm.swappiness=60`. Both disks use `mq-deadline` with `read_ahead_kb=128`. Compose declares `create_host_path: false` 49 times; services log with `json-file` 10 MB x 3 from `common-optimizations.yml`. No host setting was changed | false | - |
| E10 | AC-0045 | W44 | observation | Manufacturer rating lookup approved by the owner, 2026-12-06 | Web | Crucial MX300 product flyer (EMEA PDF) and TechPowerUp SSD database | 0 | PASS | MX300 275 GB: 80 TBW (about 43 GB/day for 5 years); the 220 TBW some pages cite is not this capacity's rating | false | - |
| E11 | AC-0045 | W44 | observation | HOME, after the 2026-12-07 03:31 KST backup run; throwaway `nuqr-pg` from `hyhome/firecrawl-nuq-postgres:2.11.162-local` with `--network none` | systemctl, restic through the backup Compose job, docker CLI, psql | `systemctl show hyhome-backup.service -p Result -p ExecMainStatus`; `docker compose --profile backup run --rm --no-deps restic cmd state ls latest`; RUN-0113 step 9 isolated restore | 0 | PASS | Result `success`, ExecMainStatus 0, exit 2026-12-07 03:36:06 KST. State snapshot `ecce17b9` (2026-12-06 18:32:56 UTC) holds `/src/state/exports/firecrawl-nuq.dump` (19,380 B). Init 13 s, `pg_restore` about 4 s. Row counts match the source: `firecrawl_gate.jobs` 1, `firecrawl_gate.receipts` 1; `nuq.group_crawl`, `queue_crawl_finished`, `queue_scrape` and `queue_scrape_backlog` 0. One non-fatal error, `role "firecrawl_gate" does not exist`, from the gate role's privileges; the data restored, and RUN-0113 now adds `--no-acl`. The container and the dump copy were removed; the owner removed the volume `nuqr-pgdata` | false | - |
| E12 | AC-0045 | W44 | observation | HOME, owner-run with sudo, 2026-12-07 about 20:5x KST (checklist step 8, decision F) | sysctl, `/etc/sysctl.d/` | `sudo sysctl vm.swappiness=10`; the line `vm.swappiness=10` written with `sudo tee` to `/etc/sysctl.d/90-hyhome-swappiness.conf`; `sysctl vm.swappiness` | 0 | PASS | `vm.swappiness = 10` live and persisted in `/etc/sysctl.d/90-hyhome-swappiness.conf`; swap stays on the SSD; rollback `sudo sysctl vm.swappiness=60` and remove that file | false | - |
| E13 | AC-0045 | W44 | automated | Worktree `feat/storage-write-rate-v3` before the v3 code | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.ops.test_storage_write_rate` | 1 | FAIL | Witnessed RED: the 11 new collector v3 tests failed (1 failure, 9 errors; `block_roles`, per-device fields, host attribution and `rated_tbw_bytes` missing) | false | - |
| E14 | AC-0045 | W44 | automated | Worktree `feat/storage-write-rate-v3` with collector v3 | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.ops.test_storage_write_rate` | 0 | PASS | 35 tests OK (ruff format and check clean on the three files): dm line not added to its disk, per-store SSD/HDD split, unclassified device marks an upper bound, host cgroup attribution with derived unattributed and `system.slice other` remainders, host rows invalid after a reboot, rated-TBW years with and without a store, wear indicator binds when no rated TBW, rated TBW needs host bytes, a v2/v3 mix keeps v2 accounting, an edited devices file is rejected, sysfs roles (partition and dm slaves to the disk, rotational), CLI reads v3 files with `--rated-tbw-bytes`; the existing v2 tests are unchanged | false | E13 |
| E15 | AC-0045 | W44 | observation | HOME, 2026-12-08 about 01:45 KST, uptime 207 h (read-only cgroup `io.stat` and sysfs) | cgroup v2 `io.stat`, `/sys/class/block` | Per-device written bytes by cgroup; a v3 `collect` into a throwaway folder, then removed | 0 | PASS | The v2 per-store figures summed `8:0` and `252:0` (dm-0 on sda3), so SSD writers counted twice: prometheus about 2.4 GB on `8:0` in about 21 h and tempo about 2.3 GB in about 49 h, against the 12-07 upper bounds of 10.03 and 2.66 GB/day. Since boot, SSD `8:0` writes were root 405.0 GB, `user.slice` 153.9 GB, `system.slice` 123.8 GB (k3s 16.7, containerd 6.2, journald 3.8, Docker scopes 9.0 with counters reset by recreated containers), about 127 GB not attributed to a child. The v3 collect mapped dm-0 and sda1–3 to `8:0`, sdb rotational, and recorded 70 containers and 24 host cgroups; its receipt covers the devices file | false | - |
| E16 | AC-0045 | W44 | observation | HOME, 2026-12-10 08:2x–10:1x KST, read-only (`/proc/diskstats`, `/proc/pressure/io`, cgroup v2 `io.stat` for `8:16`, `vmstat`) | procfs, cgroup v2, `findmnt` | Busy share of `sdb` over 5 s; per-cgroup `8:16` I/O deltas over 10 s (08:4x) and 30 s (10:1x) | 0 | PASS | Docker's data root `/home/hyunyoun/storage/docker-root` sits on `sdb` (ext4, rotational). At 08:4x `sdb` was 100% busy with I/O wait 29–34%, a `flush-8:16` kworker and two `postgres` processes in D state; the 10 s top writers were `k3d-hyhome-server-0` (531 ops), `kafka-1`, `mng-pg`, `firecrawl-nuq-postgres`, `pyroscope`. At 10:1x 55% busy, I/O pressure `some` avg300 14%; 30 s rates `pyroscope` 22 IOPS (3.7 MB), `k3d-hyhome-server-0` 15 (7.9 MB), `kafka-1` 10, `mng-pg` 8, about 70 IOPS in all. Small synchronous writes at that rate saturate the HDD. Effect: an image build stalled, container removal hung for minutes, and a `compose-start` run hit its time limit (SPEC-0276 TSK-0053 E35, E36). Input for the D-STORAGE choice of medium and for scheduling data-heavy waves (TSK-0042 W2) | false | - |
| E17 | AC-0045 | W44 | automated | v3 t0 2026-12-08 02:11:54 KST and t1 2026-12-10 02:02:45 KST (47.8 h) in `~/.local/state/hy-home/storage-write-rate/2026-12-08-v3`; SMART of sda read by the owner with sudo on 2026-12-10 (26% used, host bytes 44,916,577,409,536) | Python 3.12, owner-run `smartctl -A /dev/sda` | `storage-write-rate.py compare … --smart-used-percent 26 --smart-host-bytes 44916577409536 --rated-tbw-bytes 80000000000000` | 0 | PASS | Receipts verified. sda 28.04 GB/day, sdb 100.72 GB/day. SSD years: rated TBW 3.43 (binding, under the 5-year budget), wear indicator 12.48. SSD writes are mostly host-level (`system.slice` 13.5, `user.slice` 7.7, unattributed 6.9 GB/day; containers 2.1); the largest container SSD writer is tempo at 1.38 GB/day, whose move to HDD would only lift the rated-TBW years to 3.60. HDD writers: pyroscope 11.96, mng-pg 7.75, loki 2.19, seaweedfs-volume 1.77, firecrawl NuQ PostgreSQL 1.67 GB/day. Dispositions: 56 `KEEP_HDD`, 14 `DEFER` because a recreate reset their counters (prometheus, blog-ingestion, the k3d nodes, alloy and the optional UIs) | true | - |
| E18 | AC-0045 | W44 | observation | HOME, 2026-12-10 12:22–12:32 KST, read-only: cgroup v2 `io.stat` for `8:0` (sda) over 10 min, scaled to a day; `/proc/<pid>/io` `write_bytes` for uid 1000 over 60 s (all disks); `docker info`, `journalctl` | procfs, cgroup v2, journalctl | Two `io.stat` snapshots; per-process `write_bytes` deltas; log driver and journal source counts | 0 | PASS | SSD total 29.1 GB/day (E17: 28.0). `user.slice` 12.3 GB/day: mostly AI agent sessions and short-lived build and test processes (sampled `codex` 1.17, `claude` 0.65 GB/day on all disks; most writes come from processes too short-lived to sample; `/tmp` is on the SSD). `system.slice` 11.2 GB/day: containerd 2.72, systemd-journald 2.47, prometheus 2.31, k3s 2.07, tempo 1.57. Container logs use the `json-file` driver, and the journal took about 800 lines per 10 min (2.4 GB on disk), so the journald writes look like sync and file churn rather than log volume. Stage-2 candidates: the journald write churn, the agent and build scratch on `/tmp`, and the Pyroscope flush interval on the HDD (draft #1594) | false | - |
| E19 | AC-0045 | W44 | observation | HOME, 2026-12-10 21:00–22:00 KST | journalctl, systemd-analyze, du, findmnt, docker (isolated node-exporter runs) | `journalctl --disk-usage`; journal line sources for one hour; isolated node-exporter with and without `--collector.processes`; `findmnt /tmp`; `systemctl is-enabled tmp.mount`; `df -h /` | 0 | PASS | as in the V18-F03 section; `/tmp` tmpfs 6 GiB enabled and active; SSD 103 GB used | true | - |
| E20 | AC-0045 | W44 | observation | Linux .13, 2026-12-11 03:20 KST, read-only | lsblk, findmnt, df -i, free, `/proc/pressure`, docker info, systemctl | Devices; `/tmp` mount and inodes; memory, swap and I/O pressure; Docker data root; `tmp.mount` state | 0 | PASS | SSD `sda` CT275MX300, HDD `sdb` DT01ACA300; `/tmp` tmpfs 6 GiB enabled, 76 MB used; memory pressure 0, swap 5.3 of 8 GiB; I/O some 12 % and full 8.4 %. No snapshot taken: the next t0 follows the W2/W1b recreates | true | - |
| E21 | AC-0045 | W44 | observation | Linux .13, 2026-12-11 KST, read-only | findmnt, df, df -i, free, `/proc/pressure/memory`, systemctl | `findmnt /tmp`; `df -h /tmp`; `df -i /tmp`; `free -m`; `systemctl is-enabled tmp.mount`; `systemctl is-active tmp.mount` | 0 | PASS | `/tmp` tmpfs 6 GiB, 3 % used, 2 % of 1,048,576 inodes; enabled and active; memory pressure 0; swap 5.2 of 8 GiB in use, recorded for the next window, not acted on; no data move (all rows KEEP or DEFER) | true | - |
| E22 | AC-0045 | W44 | observation | Linux .13, 2026-12-12 08:57 KST | `storage-write-rate.py` collector v3 | `collect …/2026-12-12-v3 t0` | 0 | PASS | t0 written (diskstats, cgroup devices and write bytes, receipt); t1 due 2026-12-13 about 09:00 KST | true | - |

##### Resolution Links

E03 resolves E02 and E05 resolves E04 with the same suite after the change.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0045 | accept | accepted | E01,E03,E05,E06,E07,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- E08 passed on 2026-12-07 (t1 11:23:13 KST), and the placement decision is KEEP on HDD for every dataset (see t1 apply and placement decision).
- Rated TBW confirmed at 80 TBW (E10); the SSD is already under the 5-year budget at today's write rate, so any added SSD writes weigh heavily in stage 2.
- Host storage facts are recorded (E09). `RequiresMountsFor` only orders the start after the mount; the fstab UUID is what pins the HDD. Swap on the SSD adds wear under memory pressure (3 GiB in use at swappiness 60 on 2026-12-06); swappiness is now 10 (E12).
- 2026-12-06: the owner adopted recommendation (F): host `vm.swappiness` 60 → 10, owner-run with sudo after the t1 comparison confirms the SSD write volume; swap stays on the SSD; rollback value 60.
- Stage 2 and stage 3 owner: @buenhyden. Handoffs D-TUNE, D-UPGRADE and D-OBS are named only.
- 2026-12-06: the owner approved AC-0045 in this chat ("AC-0043, 0044, 0045, 0046, 0047 승인"). The criterion stays pending only because its required E08, the t0/t1 write-rate comparison, cannot run before 2026-12-07 10:08 KST (t0 retaken 2026-12-06 10:07:16 KST); the acceptance is recorded when E08 passes, without a new decision. E08 passed on 2026-12-07, so AC-0045 is accepted.
- The t1 apply checklist is complete: step 7 W0b ran on 2026-12-07 (TSK-0042 E14, E15), step 8 `vm.swappiness` 10 is live and persisted (E12), and the Firecrawl metrics proxy is applied (TSK-0044 E18). W2 still waits for its date gate (2026-12-09 02:49 KST); D-TUNE proposals 3 and 4 use the HDD values (`random_page_cost` 4, `effective_io_concurrency` 16).
- Stage 2 reviews moving `prometheus-data` and `tempo-data` (together 12.7 GB/day of the SSD's 28.9) to HDD, because the rated-TBW budget, not the wear indicator, binds.
- 2026-12-10 (E16): `sdb` is also IOPS-bound, not only the SSD budget-bound. About 70 IOPS of small synchronous writes (top `pyroscope`, `k3d-hyhome-server-0`, `kafka-1`, `mng-pg`) kept it 55-100% busy and stalled builds, container removal and a `compose-start` run. Stage 2 therefore weighs both limits: moving `prometheus-data` and `tempo-data` to HDD would add to the saturated disk, so it needs a measured HDD IOPS headroom first; the first relief is at the source (the Pyroscope and k3d write rates), not a move to the SSD, which the 80 TBW budget rules out.
- 2026-12-10 (E17, owner "권장안대로"): stage 2 keeps `prometheus-data` and `tempo-data` on the SSD for now: moving tempo buys about 0.2 rated-TBW years and would add writes to the IOPS-bound HDD (E16). The SSD budget is set by host-level writes, so stage 2 first attributes `user.slice`, `system.slice` and the unattributed share; the HDD relief starts with Pyroscope (first by bytes and IOPS: retention, ingestion interval, compaction). Prometheus and the k3d nodes need a v4 t0/t1 window without recreates, after the W2, W1b and W3 applies.
- 2026-12-08 (v15 D-STORAGE T02): the write-rate collector is version 3 (E13–E15). Per-store writes are now counted per whole disk, so the stage-2 review of moving `prometheus-data` and `tempo-data` to HDD must use a v3 t0/t1 pair: the 12.7 GB/day in the line above is a v2 upper bound that counted dm-0 twice, and most SSD writes come from outside the containers (`user.slice`, k3s and unattributed kernel writeback). The next comparison takes `--rated-tbw-bytes 80000000000000` with the latest SMART values, and its `binding_basis` is the rated TBW.
- 2026-12-15 (#owner-decision-2026-12-15): Superseded: the E08 pending note (E08 passed on 2026-12-07 and AC-0045 is accepted), the t1 apply checklist (complete) and the W2 date gate (passed on 2026-12-09).
- 2026-12-15 (#owner-decision-2026-12-15): Live: the stage 2 and stage 3 placement reviews (SSD rated-TBW budget, HDD IOPS headroom, `prometheus-data` and `tempo-data` placement on a v3 or later t0/t1 pair) and the write-rate relief at the source; [POL-0102](../../../05.operations/02.policies/10.platform-and-backup/0102-host-storage-placement.md) owns the SSD gate and [RUN-0047](../../../05.operations/03.runbooks/07.observability/0047-pyroscope.md) the Pyroscope settings. The reviews themselves are a post-P17 backlog line, owner @buenhyden.

#### Handoff

##### Promotion Receipt

`storage-inventory.py` and its library, the generalised `storage_write_rate.py` with receipts, POL-0102 1.1.0 (R7, R19, R20 and the stage 2 note), the manifest and workflow contract rows and both test suites.

##### Next Owner

@buenhyden for snapshots t0 and t1, the rated TBW check, stage 2 and AC-0045.

None in this package since 2026-12-15: POL-0102 owns the storage gate and the stage 2 and 3 reviews are a post-P17 backlog line (@buenhyden).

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
