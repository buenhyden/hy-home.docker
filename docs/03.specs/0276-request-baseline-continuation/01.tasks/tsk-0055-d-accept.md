---
title: "D-ACCEPT Final Docker Acceptance Task"
version: "0.2.0"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-10"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0055"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-10"
---

# D-ACCEPT Final Docker Acceptance Task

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

Own AC-0065 and W64 in the [Spec](../spec.md) and [Plan](../plan.md): task prompt package v18 `docker/17_D-ACCEPT`. It joins the current revision, the observed runtime and each owner Task's acceptance into one Docker status. Basic Docker acceptance and the external Wiki branch are separate; nothing pending is shown as complete, and nothing completed is re-run.

##### Inputs and Authority

The owner entered the v18 run prompt and asked to continue in package order on 2026-12-10. This Task reads and observes only; it changes no service. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### T01 Revision, runtime and evidence (2026-12-10 20:45 KST)

- Repository `buenhyden/hy-home.docker` `main` `f444b0798` (after #1597 to #1604 today).
- Runtime: Gateway `hy-home/blog-ingestion:b964d3142e` with schema 7 (TSK-0053 E27, E36); n8n and n8n-worker `2.49.7-local` (W3 to 3.4.4 not applied); Traefik `v3.8.0`; Storybook containers 0 and both former hosts 404 (TSK-0054 E06); no research-mail flow imported in n8n; `searxng-gate` answered `consumer=hermes status=200` twice in the last 6 hours after the 8889 credential handover.
- Checks of v17 failure modes: schema 7 was not migrated again; the seven 12-10 recreates were not asked again (D-TUNE windows are per service); the Windows research failure of 12-10 (TSK-0053 E32) is recorded as a B-side failure (no 8889 listener and credential, report path, model credit), not a Docker network failure; the 12-10 natural runs stay `NOT_SUBMITTED` and are not overwritten by any later success.
- Natural and synthetic evidence stay apart: every submission, signing, Export, Receiver ACK and channel acceptance cited by the owner Tasks for 12-10 is synthetic, isolated or from earlier days; no natural run since the 8889 handover has been observed yet.

###### T02 Wiki branch

The Wiki repository is still `e549e706dc2a` (initial commit): W-DATA, W-INDEX and W-OPS are `NOT_RECEIVED` (TSK-0049 0.5.0). Basic Docker acceptance does not wait for it; D-WIKI stage 2 and the n8n Wiki dispatch are accepted when those contracts and app readiness arrive, without requiring W-ACCEPT first.

###### T03 Acceptance by area

- Search and crawl gates (D-NET, D-SEARX, D-FIRE): accepted (AC-0033, AC-0035, AC-0037, AC-0039, AC-0054); SearXNG gate AC-0034 pending owner; Hermes 8889 credential handed over and observed 200 on 12-10.
- Windows access and databases (D-WLAN, D-WDB): accepted (AC-0041, AC-0043, AC-0044, AC-0055); SSH tunnel paths for dev-pg and mng-pg.
- Agent tools, 16 rows (D-AGENT): helper and ledger accepted at source level (AC-0052); AC-0063 pending; as of v20 (2026-12-11) three rows pass with native Claude Code calls on Linux .13 matched to gate diagnostic IDs (SearXNG and Firecrawl TSK-0048 E18; Crawl4AI E19 after two 504s that TSK-0045 E21 traces to HDD contention); Codex on Linux .13 and the Windows .22 clients are `NOT_RUN` (6 + 3 rows), and the 4 n8n rows wait for W3. Earlier claude-b probes were owner-run curl.
- Windows clients (D-CLIENT): AC-0051 accepted; AC-0062 pending; Windows recovery of research runs is Hermes's (8889 done; cron, ACL, report path and model credit open on B).
- Storage (D-STORAGE): AC-0045 accepted; v4 window and journald/`/tmp` attribution open; no SSD move.
- Upgrades (D-UPGRADE): AC-0046 and AC-0057 accepted; W2/W1b in the 2026-12-11 04:35 window, W3 after 17:19; Neo4j digest blocked until verified.
- Observability (D-OBS): AC-0048 accepted; AC-0058 pending; Gateway metrics live; backup counts to blog-data after the next nightly backup.
- Tuning (D-TUNE): AC-0049 accepted; AC-0059 pending the per-service 24 h comparison.
- Traefik census (D-TRAEFIK): the full 543-item audit has not run under v18; only the Storybook rows changed and were reconciled (interfaces 154 to 150, FL-11 and CL-AGENTS-B removed, `experience_ingress_net` gone; TSK-0054).
- Storybook (D-STORYBOOK-LAB): accepted (AC-0064); HOME runtime 0, LAB stopped; the .22 MCP client entry removal is the owner's.
- Delivery (D-DELIVERY): candidates accepted (AC-0060); SMTP and Telegram operational acceptance waits for W3, the owner-only destination binding, test sends and the first natural run.
- Gmail (G-GMAIL): candidates accepted (AC-0060); readonly OAuth binding, label check, Gmail-only ingest credential and real polling wait for W3 and the Gateway step; not replaced by SMTP results.
- Host ownership (TSK-0053): AC-0061 pending; producer move (H-PRODUCER) and Windows account split are external.

###### T04 Documents and audit gaps

- Pending criteria with their owner Task: AC-0031 (TSK-0030), AC-0032 (TSK-0031), AC-0034 (TSK-0033), AC-0038 (TSK-0036), AC-0058 (TSK-0044), AC-0059 (TSK-0045), AC-0061 (TSK-0053), AC-0062 (TSK-0047), AC-0063 (TSK-0048), AC-0065 (this Task). Each waits for owner acceptance or the operational window named in its Task.
- The two status-less SPEC-0212 Tasks are multi-item Tasks whose frontmatter must not carry a status (TSK-0031 v18 record). In-progress Tasks with accepted criteria (TSK-0041 to TSK-0049, TSK-0052, TSK-0054) are open only for operational rows after W2/W1b/W3, not for source work.
- No completed work was re-implemented; SMTP and Gmail stay separate; no new internal route was exposed; no temporary `_workspace/` path is a required input (TSK-0049 now names SPEC-0274). The 299-path SPEC_LIFECYCLE census was not re-walked file by file; only rows tied to open work are closed by owner and resume condition here.

###### T05 Git and hand-off

Repository changes of the v18 run are merged (#1596 to #1604). Open draft PRs #1492 (W3), #1594 (Pyroscope flush; corrected 2026-12-10, #1494 is the completed W1a), #1495 (W1b) and #1496 (W2) keep their worktrees until they merge or close. Hand-off: blog-data (backup counts, B-CONTRACT), Hermes (Windows recovery remainder), the Wiki owner (W-BOOT onward).

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0055 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0055 | ready | in-progress | #work-performed |

##### Blockers and Decisions

- No new decision is needed. Operational acceptance waits for the windows already approved (2026-12-11 04:35 W2/W1b, after 17:19 W3) and for external owners.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0065 | W64 | observation | HOME, 2026-12-10 20:45 KST, `main` `f444b0798` | docker, curl, n8n CLI, gate log | `docker ps` image list; HTTPS GET of both Storybook hosts; `n8n list:workflow` filtered for research and Gmail; `searxng-gate` log count for `consumer=hermes status=200` | 0 | PASS | as in T01 | true | - |
| E02 | AC-0065 | W64 | review | SPEC-0276 Tasks 0030 to 0054 | grep of criterion rows | criterion state per Task | 0 | PASS | as in T03 and T04 | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0065 | accept | pending | E01,E02 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

- Owner acceptance of AC-0065 as the basic Docker status at `f444b0798`; operational rows (W2/W1b, W3, delivery, Gmail, 16 agent rows, natural run chain) are accepted in their owner Tasks when observed.
- Wiki branch: accepted separately when W-DATA, W-INDEX and W-OPS arrive.

#### Handoff

##### Promotion Receipt

The combined status above at `main` `f444b0798`.

##### Next Owner

@buenhyden for AC-0065 and the operational windows; Hermes, blog-data and the Wiki owner for the external rows.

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
