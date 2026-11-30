---
title: "NET-W02 Gateway, DNS and Firewall Task"
version: "0.4.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0273-TSK-0002"
parent_ids:
- "SPEC-0273-PLAN-0001"
created: "2026-11-29"
---

# NET-W02 Gateway, DNS and Firewall Task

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

Own AC-0006 to AC-0009 and W6 to W9 in the [Spec](../spec.md) and [Plan](../plan.md): prompt NET-W02 of the v10 task package, work units NET-W02-T01 to NET-W02-T04, and handoffs NET-W02-H01 to H05 from TSK-0001.

##### Inputs and Authority

On 2026-11-29 the user asked to run `prompts/active/NET-W02_traefik_dns_tls_firewall.md`, limited to its scope, through merge. Asked in this chat, the user chose a LAN DNS on server A, a prepared firewall script that the owner runs, and analysis only for the egress networks. Work ran in the primary checkout on branch `feat/net-w02-lan-dns-port-guard` from `main` `53ec09765`; brief `net-w02-lan-dns-port-guard` bound the changed files. The agent has no root on server A and no access to server B; a `sudo -n` probe was refused by the session's permission classifier and was not retried. No `.env`, secret or private key was read. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Change |
| --- | --- |
| Gateway and TLS (T01, T02) | Traefik 3.8.0; the gateway certificate is mkcert-issued for `hy.home.arpa`, `*.hy.home.arpa` and `192.168.0.13`, valid to 2028-12-17, and verifies with hostname checking for grafana, n8n, qdrant, otlp, blog-export and hermes from server A. The mkcert root CA is valid to 2036-09-16; its SHA-256 fingerprint goes to NET-W03-H03. OpenBao keeps its backend `serverName` and root CA |
| DNS (T02) | Server A resolves through `/etc/hosts` (14 lines, including a stale `kafka-connect` name) and a loopback dnsmasq on `127.0.0.1:5353` that answers every `hy.home.arpa` name. Server B uses per-name hosts lines today. New `infra/01-gateway/lan-access/dnsmasq-hy-home-lan.conf` and unit answer only that zone on `192.168.0.13:53`; RUN-0111 installs them |
| Routes and headers (T03) | No `forwardedHeaders.trustedIPs`, so client `X-Forwarded-*` is not trusted; source allowlists use `depth: 0`. `ADMIN_UI_ALLOWED_CIDRS` resolves to its default, which includes `192.168.0.0/16`, so server B may open dozzle, open-notebook and redisinsight. Retry reviewed against the v3.8 docs: no change (H03 closed). No route was added or removed |
| Firewall (T04) | Docker firewall backend iptables. New `infra/01-gateway/lan-access/lan-port-guard.sh` (plan, apply, verify, rollback; a host-install artifact beside its unit) and `hyhome-lan-port-guard.service`; the chain drops new connections entering on `enp4s0` whose original destination is `192.168.0.13` port 3100, 3200, 4317, 4318 or 26379. k3s pod traffic enters on `cni0` and Docker bridges are not matched |
| Egress (T04) | Members per non-internal network recorded; obs_net, ai_net and n8n_net keep egress for server B Ollama and external calls; mng_data_net, kafka_net, object_net, dev_data_net, secrets_net, mail_net and airflow_net are candidates for `internal: true` after a per-member check (H04, owner decision) |
| Documents | POL-0111 R11 to R13; RUN-0111 written in draft; ledger handoff status and NET-W03-H03; RES-0002-m0005 retry and dnsmasq rows; SPEC-0273 AC-0006 to AC-0009 |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0273-TSK-0002 | draft | ready | #inputs-and-authority |
| SPEC-0273-TSK-0002 | ready | in-progress | #work-performed |
| SPEC-0273-TSK-0002 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- BLOCKED until the owner runs RUN-0111: the root steps on server A (W9).
- NET-W03-H03: server B NRPT rule and CA trust.
- H04 closed NO_CHANGE by the owner in chat on 2026-11-30 after a per-member check (E14): every member of kafka_net, secrets_net and object_net keeps egress through obs_net or edge_net, so making them internal removes no egress. In mng_data_net, dev_data_net, mail_net and airflow_net the change would remove the only egress of mng-valkey, mng-pg, dev-pg, dev-valkey, mailpit and the Airflow services. Docker does not publish ports for a container attached only to internal networks (moby#36174), which would break 192.168.0.13:26379 (the hy-home.k8s Argo CD cache) and the loopback 25432, 25433, 1025 and 8025, and airflow-worker would lose all egress.
- Not changed: `/etc/hosts` on server A, outside this repository; the stale `kafka-connect` line is reported to the owner.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0006 | W6 | observation | Server A, 2026-11-29 | openssl | `openssl s_client -connect 192.168.0.13:443 -servername <name>.hy.home.arpa -verify_hostname <name>.hy.home.arpa` for six names; `openssl x509` of the public `rootCA.pem` | 0 | PASS | Verify return code 0 for each name; SAN and expiry as recorded | true | - |
| E02 | AC-0006 | W6 | observation | Running containers, 2026-11-29 | docker inspect | Resolved `ipallowlist.sourcerange` labels of dozzle and redisinsight; `traefik.yml` entryPoints | 0 | PASS | Default CIDRs include 192.168.0.0/16; no trusted forwarded headers | true | - |
| E03 | AC-0006 | W6 | observation | Traefik access log 2026-11-26 to 2026-11-29 | docker logs | Count of client IP, router and status class | 0 | PASS | B on blog-export-read, openclaw-otlp, searxng-api, storybook-mcp, hermes-dashboard; A on blog-attestation-read; A to openclaw-otlp 403; B openclaw-otlp 980 x 200 and 101 x 401 | true | - |
| E04 | AC-0006 | W6 | observation | Traefik Retry docs, v3.8 | web | Retry middleware reference | - | PASS | Non-idempotent methods not retried by default | true | - |
| E05 | AC-0007 | W7 | automated | Branch | dnsmasq 2.91 | `dnsmasq --test --conf-file=infra/01-gateway/lan-access/dnsmasq-hy-home-lan.conf` | 0 | PASS | syntax check OK | true | - |
| E06 | AC-0007 | W7 | automated | Branch config bound to 127.0.0.1:15353 for a probe, stopped and removed after the run | dnsmasq, Python socket | A and AAAA for grafana and n8n, A for example.com and home.arpa | 0 | PASS | A 192.168.0.13; AAAA rcode 0 with no answer; other names rcode 5 | true | - |
| E07 | AC-0008 | W8 | automated | Branch | bash, shellcheck, Python 3 | `infra/01-gateway/lan-access/lan-port-guard.sh plan`; `shellcheck`; `python3 -m unittest tests.validation.test_lan_access` | 0 | PASS | Five DROP rules and one DOCKER-USER jump; 5 tests OK | true | - |
| E08 | AC-0007 | W7 | automated | Branch | Python 3 | `check-interface-policy.py`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-operations-catalog.py` | 0 | PASS | No violation | true | - |
| E11 | AC-0008 | W8 | automated | Branch | Python 3 | `check-script-manifest.py`; `python3 -m unittest tests.lib.test_surface_ownership` | 0 | PASS | No violation | true | - |
| E09 | AC-0009 | W9 | observation | Server A, owner-run 2026-11-30 about 01:05 KST, output pasted in chat | sudo, dnsmasq, ufw, iptables, systemctl | RUN-0111 steps 1 to 7 | 0 | PASS | `dnsmasq --test` OK; `dnsmasq-hy-home-lan` enabled and listening on 192.168.0.13:53 UDP and TCP; UFW allow 53 from 192.168.0.0/24 added; step 4 A rcode 0 with 1 answer, AAAA rcode 0 with none, example.com rcode 5; `lan-port-guard.sh apply` and verify printed the chain; `DOCKER-USER` now holds only the jump `-i enp4s0 -j HYHOME-LAN-GUARD`; unit enabled for multi-user and docker targets. The pre-apply `DOCKER-USER` listing was not captured; the unit was enabled without `--now`; the owner started it later and `systemctl is-active hyhome-lan-port-guard` read active at about 01:40 KST | true | - |
| E10 | AC-0009 | W9 | observation | Server B (pwsh, blog-data account), 2026-11-30 01:09 to 01:12 KST, output pasted in chat | PowerShell | `Resolve-DnsName grafana.hy.home.arpa -Server 192.168.0.13`; `Test-NetConnection 192.168.0.13` for 3100, 3200, 4317, 4318, 26379 and 443 | 0 | PASS | A record answered by the LAN DNS; the five guarded ports False, 443 True | true | - |
| E12 | AC-0009 | W9 | observation | Server A, 2026-11-30 | kubectl | hy-home.k8s consumers of the guarded ports after apply | - | NOT_RUN | No kube context for the agent account; the owner checks through hy-home.k8s | true | - |
| E14 | AC-0009 | W9 | observation | Running containers, 2026-11-30 about 07:10 KST | docker inspect | Members of each non-internal network, their other non-internal networks and host publications | 0 | PASS | As recorded under Blockers and Decisions; H04 closed NO_CHANGE | true | - |
| E13 | AC-0009 | W9 | observation | Server A about 07:05 KST 2026-11-30, guard active since 01:24 KST; hy-home.k8s `main` cbde9cd1 | systemctl, ps, docker, Loki API, nc | hy-home.k8s consumers of the guarded ports after apply | 0 | PASS | No hy-home.k8s consumer runs today: no k3d node container exists, and the native k3s runs only its default addons (coredns, metrics-server, local-path-provisioner, traefik), without Argo CD, Alloy or Kiali; Loki holds no k8s stream in 24 h. The consumer path hy-home.k8s declares (k3d node containers on a Docker bridge to 192.168.0.13) was tested from a container on a Docker bridge: 3100, 3200, 4317, 4318 and 26379 all open with the guard active. The guard matches only `-i enp4s0`; the five ports are published on 192.168.0.13 only, so 192.168.0.14 does not bypass it. A live k8s consumer is checked again when the cluster is brought up | true | E12 |

##### Resolution Links

E13 resolves E12.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0273 and its Plan and accepted AC-0001 to AC-0016 in chat on 2026-11-30 after PR #1347 merged (`79d3359ab`).

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0006 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0007 | accept | accepted | E05,E06,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0008 | accept | accepted | E07,E11 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0009 | accept | accepted | E09,E10,E12,E13,E14 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None. Server A steps and the deny from server B passed (E09, E10); the hy-home.k8s path passed (E13); server B's NRPT and CA trust passed (TSK-0003 E07); H04 closed NO_CHANGE (E14).

#### Handoff

##### Promotion Receipt

POL-0111 R11 to R13, RUN-0111, `infra/01-gateway/lan-access/` and `infra/01-gateway/lan-access/lan-port-guard.sh` hold the result.

##### Next Owner

None; AC-0006 to AC-0009 are accepted and this Task is completed. When the hy-home.k8s cluster is brought up, its owner confirms its Loki, Tempo, OTLP and Valkey consumers again.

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
