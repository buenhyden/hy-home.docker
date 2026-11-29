---
title: "SearXNG Restart Settings Path Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-29"
layer: "specs"
artifact_id: "SPEC-0204-TSK-0027"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-11-29"
---

# SearXNG Restart Settings Path Task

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

Own criterion 28/W88 in the [Spec](../spec.md) and [Plan](../plan.md): SearXNG
must start again after a host reboot.

##### Inputs and Authority

On 2026-11-29 the user asked in this chat to work through the remaining
tasks; after the 10:31 KST reboot SearXNG was crash-looping. Work ran in the
primary checkout from `main` `ad1832e73`; brief `searxng-run-tmpfs` bound the
changed files. Recreating the live container is a runtime change the owner
runs. Direct user authorization is authority; this record is not.

#### Execution Log

##### Work Performed

###### Changes

| Area | Change |
| --- | --- |
| Defect | After the reboot `searxng` restarted 17+ times with `can't create /run/searxng-settings.yml: Permission denied`. The container dates from 2026-11-18 and worked until then. A throwaway container of the same image shows the cause: Docker mounts a bare `/run` tmpfs as 1777 on a container's first start but as root 0755 on every later start, with or without a bind under `/run/secrets`; `/tmp` stays 1777. A reboot is a later start, so user 977 can no longer write there |
| Fix | The entrypoint writes and reads the settings copy at `/tmp/searxng-settings.yml`. `umask 077` keeps it 0600 for user 977 in the sticky `/tmp` tmpfs on a read-only root. An explicit `/run:uid=977` tmpfs would need `!override` to replace the template's bare `/run`, which plain YAML loaders cannot parse, so it was not used |
| Scope | Only `searxng` writes into `/run`; `alloy` and `n8n-sandbox-api` also mount the template's `/run` but were healthy after the reboot |
| Test | `test_prometheus_scrapes_searxng_metrics_with_a_secret` asserts the `/tmp` path and no write into `/run` |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0027 | draft | ready | #inputs-and-authority |
| SPEC-0204-TSK-0027 | ready | in-progress | #work-performed |
| SPEC-0204-TSK-0027 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

None. The owner recreated the container on 2026-11-29 (E07).

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 28 | W88 | method=observation; tool=docker; command=docker create a throwaway container of the pinned image (read-only, cap-drop ALL, user 977, --tmpfs /tmp --tmpfs /run, dummy bind under /run/secrets), then docker start -a twice | HOME after the 2026-11-29 reboot | FAIL | First start: `/run` 1777, write ok. Second start: `/run` 755 root, write denied; `/tmp` 1777 both times | required | - |
| E02 | 28 | W88 | method=automated; tool=Python3; command=python3 -m unittest tests.validation.test_p02_service_contracts -k test_prometheus_scrapes_searxng_metrics_with_a_secret | Test with `main`'s Compose file | FAIL | `/tmp/searxng-settings.yml` not in the entrypoint | required | - |
| E03 | 28 | W88 | method=automated; tool=Python3; command=python3 -m unittest tests.validation.test_p02_service_contracts -k test_prometheus_scrapes_searxng_metrics_with_a_secret | With the fix | PASS | OK | required | E02 |
| E04 | 28 | W88 | method=automated; tool=Python3; command=python3 -m unittest tests.validation.test_p02_service_contracts | With the fix | PASS | 44 tests OK | required | - |
| E05 | 28 | W88 | method=automated; tool=bash, docker compose; command=bash scripts/validation/validate-docker-compose.sh | With the fix | PASS | selections=61 services_total=282 | required | - |
| E06 | 28 | W88 | method=observation; tool=docker; command=docker compose up -d searxng, then docker inspect searxng health and restart count, then docker restart searxng | Merged Compose on HOME | NOT_RUN | Owner recreates the container; a restart then shows the fix holds | required | - |
| E07 | 28 | W88 | method=observation; tool=docker; command=docker compose up -d searxng, then docker inspect searxng health and restart count, then docker restart searxng | HOME after PR #1330; the owner recreated `searxng` at 11:51 KST, then one `docker restart`, 2026-11-29 | PASS | Recreated container uses `/tmp/searxng-settings.yml`, healthy, 0 restarts; after `docker restart` healthy again with no `Permission denied` and loopback `/healthz` 200 | required | E06 |
| E08 | 28 | W88 | method=observation; tool=docker; command=docker create a throwaway container of the pinned image (read-only, cap-drop ALL, user 977, --tmpfs /tmp --tmpfs /run, dummy bind under /run/secrets), then docker start -a twice | Same probe writing the fixed path `/tmp/searxng-settings.yml` with `umask 077`, 2026-11-29 | PASS | Both starts wrote the file, mode 600 owned by user 977 | required | E01 |

##### Resolution Links

E03 resolves E02; E07 resolves E06; E08 resolves E01.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 28 | accepted | E01,E02,E03,E04,E05,E06,E07,E08 | Owner @buenhyden accepted on 2026-11-29 in this chat after the live recreate and restart (PRs #1330, #1331) | @buenhyden |

##### Remaining Conditions

None for criterion 28.

#### Handoff

##### Promotion Receipt

The SearXNG README records why the copy lives in `/tmp`.

##### Next Owner

None; criterion 28 is accepted and this Task is completed.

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
