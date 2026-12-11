---
title: "D-WLAN v15 Windows Access Recheck Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-08"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0051"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-07"
---

# D-WLAN v15 Windows Access Recheck Task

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

Own AC-0055 and W54 in the [Spec](../spec.md) and [Plan](../plan.md): the v15 `docker/03_D-WLAN` recheck of Windows .22 access to Linux .13 against `main`. [TSK-0038](tsk-0038-d-wlan-windows-access.md) is completed and keeps its record; this Task adds only what changed since 2026-12-05 and what stays open.

##### Inputs and Authority

On 2026-12-07 (about 23:50 KST) the owner entered the v15 package prompt `prompts/docker/03_D-WLAN.md` in this chat. The work is read-only on HOME: a ledger diff, the census, a probe of each host name through 192.168.0.13:443 and a listener read. No route, publication, guard rule or credential was changed. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### T01 Intake

- TSK-0038 completed with AC-0041 accepted on 2026-12-05; the owner's `b-acceptance.ps1` run on `main` `e0091c5d7` reported 70 PASS and 0 FAIL (TSK-0038 E10).
- Interface ledger diff from `dcdd1ef6e` (the AC-0041 census) to `main`:

| Section | Added | Removed | Changed |
| --- | --- | --- | --- |
| interfaces | `firecrawl-metrics-proxy/internal`, `dev-pg-windows-reader-provision/internal`, `mng-pg-windows-reader-provision/internal` | Alloy `127.0.0.1:4320`; `crawl4ai-loopback` internal and `127.0.0.1:11235`; `open_notebook` internal, `127.0.0.1:5055` and router; `opensearch-dashboards` internal and router; `opensearch` internal and router; SearXNG `127.0.0.1:8890`; `surrealdb` internal (12) | 15 rows |
| clients | `CL-CLAUDE-A`, `CL-CLAUDE-B`, `CL-CODEX-A`, `CL-CODEX-B` | - | `CL-HERMES-A`, `CL-HERMES-B` |
| flows | - | `FL-08` | `FL-07` |
| handoffs | `D-WLAN-H01`, `D-WLAN-H02` | - | `D-NET-H01`, `D-SEARX-H01`, `HERMES-MOVE-H01` |

- The three additions are internal only. No LAN route or host publication was added, so no new Windows path is needed.

###### T02 Paths

Nothing to implement: every Windows use stays on the existing routes and publications. Two records were stale and are corrected here:

- POL-0111 "Applies To" now states the current census: 91 services, 36 label routers, 7 file routers, 18 host publications, 152 interfaces, and names the changes since 2026-12-05.
- `b-acceptance.ps1` keeps the same 404 cases but separates the optional profiles (`neo4j`, `pushgateway`, `flower`) from the names retired from HOME or moved to a LAB (`opensearch`, `opensearch-dashboard`, `open-notebook`, TSK-0039).

###### T03 Linux-side verification

- Host names (E02): 30 live router names, taken from the running containers' Traefik labels and the dynamic files, plus the 6 optional or retired names, each probed with `curl --cacert <HOME CA> --resolve <name>:443:192.168.0.13 https://<name>/` on `main` `383ab57ae`. TLS verification failed for none. Codes: 200 for `airflow`, `n8n` and `status`; 302 for 16 names; 307 for `dozzle` and `openbao`; 401 for `dashboard`; 403 for `s3`; 404 for 13 names: the API-only roots (`auth`, `blog-export`, `crawl4ai`, `firecrawl`, `hermes-otlp`, `otlp`, `storybook-mcp`) and the 6 optional or retired names. This is the same shape as TSK-0038 E07.
- Listeners (E03, `ss -tlnH`, non-loopback): Traefik on 192.168.0.13:80 and :443; DNS on :53; the LAN-guarded publications 26379, 3100, 3200, 4317, 4318 and 4322; the k3d load balancer on 192.168.0.13:6550 and 192.168.0.14:80 and :443; host k3s `*:6443` and `*:10250` (ledger `outside_owner`, `hy-home.k8s`); SSH on :22. None of 4320, 8890 or 11235 listens.
- The `HYHOME-LAN-GUARD` chain could not be listed (sudo needs a password); that part is NOT_RUN.
- A Windows-side run of `b-acceptance.ps1` on this `main` was not done here.

###### T04 Handoffs

- **D-WLAN-H01 (D-WDB):** DB-A01 (dev-pg) and DB-A02 (mng-pg) pass on Windows through the owner's SSH tunnel, and AC-0043 and AC-0044 were accepted on 2026-12-06 ([TSK-0040](tsk-0040-d-wdb-windows-db.md)). The production LAN database route stays unpublished by the owner's decision until a Windows program and its login are named.
- **D-WLAN-H02:** done (TSK-0038 E10).
- **HERMES-MOVE-H01:** closed on 2026-12-07: the old loopbacks are removed, and the Hermes webhook admits only B (a request from .13 gets 403) ([TSK-0036](tsk-0036-hermes-windows-move.md)).

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0051 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0051 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0051 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- **Decision:** no new route, publication or guard rule; only the two stale records are corrected.
- **Owner decision (2026-12-08):** "Accept AC-0055." The owner also listed the LAN guard chain (E05) and ran `b-acceptance.ps1` on Windows .22 (E06).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0055 | W54 | observation | interface ledger at `dcdd1ef6e` and `main` `383ab57ae` | git, Python json | diff the ledger sections by row ID | 0 | PASS | interfaces +3 −12 ~15, clients +4 ~2, flows −1 ~1, handoffs +2 ~3; the additions are internal only (T01) | true | - |
| E02 | AC-0055 | W54 | observation | HOME, `main` `383ab57ae`, 2026-12-07 about 14:5xZ | curl with the HOME CA and `--resolve` to 192.168.0.13:443 | probe the 30 live and 6 optional or retired host names | 0 | PASS | TLS verify failures 0; 200×3, 302×16, 307×2, 401×1, 403×1, 404×13 (API-only roots and optional or retired names), as in TSK-0038 E07 | true | - |
| E03 | AC-0055 | W54 | observation | HOME, 2026-12-07 | `ss -tlnH`; `docker ps` | list non-loopback TCP listeners | 0 | PASS | only Traefik, DNS, the six LAN-guarded publications, k3d, host k3s and SSH listen; 4320, 8890 and 11235 are gone | true | - |
| E04 | AC-0055 | W54 | automated | branch on `main` `383ab57ae` | Python 3.12 (.venv) | `python scripts/validation/check-interface-policy.py`; `python -m unittest tests.validation.test_interface_policy` | 0 | PASS | services=91 interfaces=152 file-router=7 host-port=18 router=36 violations=0; interface policy tests OK after the b-acceptance change | true | - |
| E05 | AC-0055 | W54 | observation | `HYHOME-LAN-GUARD` chain on A, 2026-12-08, run by the owner | iptables | `sudo iptables -S HYHOME-LAN-GUARD` | 0 | PASS | `-N HYHOME-LAN-GUARD`, six rules `-p tcp -m conntrack --ctstate NEW --ctorigdst 192.168.0.13 --ctorigdstport <port> -j DROP` for 3100, 3200, 4317, 4318, 4322 and 26379, then `-j RETURN`. These are exactly the six LAN-bound guarded publications seen in E03, so the deny the ledger records for them is present. The first attempt (`sudo -n`, 2026-12-07) was not run because sudo needs a password | true | - |
| E06 | AC-0055 | W54 | observation | Windows .22, 2026-12-08, `main` `1af033597` (after #1541), run by the owner | PowerShell | `.\b-acceptance.ps1` | 0 | PASS | 70 PASS, 0 FAIL, the same 70-case shape as TSK-0038 E10: every SSO and router case, `hermes/dashboard-retired`, the six inactive names (neo4j, pushgateway, flower, opensearch, opensearch-dashboard, open-notebook), machine APIs with a wrong credential (searxng-gate, prometheus-api, qdrant-api, crawl4ai-gate, firecrawl-gate), the unrouted `crawl4ai/monitor`, `crawl4ai/token` and `firecrawl/v1` paths, the B-only file routes (blog-export read and ack, openclaw-otlp, hermes-otlp, hermes-blog-ingestion-webhook, blog-attestation, blog-attestation-read, forged-xff), `dns/aaaa`, `dns/no-recursion` and the ports 80, 443, 3100, 3200, 4317, 4318, 4322, 26379, 5432, 25432, 25433, 6379, 6333, 8082, 8200, 9090 and 9200; every DNS answer was 192.168.0.13 | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0055 | accept | accepted | E01,E02,E03,E04,E05,E06 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-08: the owner accepted AC-0055 in this chat ("Accept AC-0055."). AC-0041 stays as accepted in TSK-0038 on 2026-12-05.
- None remain for D-WLAN: the LAN guard (E05) and the Windows run (E06) are observed, and the handoffs are closed (D-WLAN-H01 through D-WDB, H02, HERMES-MOVE-H01).
- D-WDB keeps its own production LAN database route decision.

#### Handoff

##### Promotion Receipt

The ledger diff, census, host-name probe and listener read on `main` `383ab57ae`, the POL-0111 count line and the b-acceptance comment.

##### Next Owner

The Task is completed with AC-0055 accepted. D-WDB keeps the production database route decision.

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
