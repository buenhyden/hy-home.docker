---
title: "P12-T02 Wiki Resource, Model and Store Consumer Contract Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-01"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0011"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-12-01"
---

# P12-T02 Wiki Resource, Model and Store Consumer Contract Task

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

Own AC-0039 and W39 in the [Spec](../spec.md) and [Plan](../plan.md): prompt `prompts/docker/P12-T02.md` of the git-ignored v6.1 LLM Wiki task package. The prompt completes the namespace, permission, model transport and recovery consumer contract of the selected Wiki resources, within the Docker infrastructure scope only.

##### Inputs and Authority

On 2026-12-01 the user asked to run P12-T02, limited to its scope, through merge, without re-running completed work. Work ran in the primary checkout on branch `fix/wiki-resource-contract-p12-t02` from `main` `043c8206f`; brief `p12-t02-resource-contract` bound the changed files. Package inputs read: the README, the prompt, reference 132 (DOCKER-07) and the counterexample probe of reference 141. Predecessor outputs: P07-A03 and P05-T01 are not produced (PLANNED_CREATE); the P12-T01 map is TSK-0010 of this Spec. The P05-T01 source registry is therefore consumed as an unbound slot, not read as a file. The package single-writer boundary leaves `access-policy.json`, `retrieval-response.schema.json`, `operations-contract.json` and `check-wiki-access.py` with P12-T04 and the wiki-dispatch files with P12-T03; none was changed. No database, role, collection, alias, credential or secret was created, changed or read; the untracked private input was read only by the readiness check, which prints field names. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Changes

- **Source registry (LOCAL-D03, AC-P12-T02-12).** `check-wiki-consumer.py` keeps the four base sources required and accepts another source only when `source_registry.binding` is `CONFIRMED` as `<version>@sha256:<digest>` and `approved` lists the same repository and ref. An unbound registry with approved entries, an unregistered source, a wrong ref and template `lineage` alone are refused. The schema moves to `urn:hyhome:wiki-consumer:contract:v2`: repository and ref become patterns, `lineage` and the source types `general-note` and `data-table` are added. The binding stays `PLANNED_OUTPUT` with owner `wiki-app` until P05-T01 produces the registry.
- **Private-input readiness (AC-P12-T02-12).** The public check no longer reads `blog-data.private.json`; its pass is not evidence of that input. `--private-readiness --listing <file>` checks presence, required fields, identity, commit and revision, the public digest and digest method, truncation, unprocessed entries, observation after the current grant, and the canonical digest and count of the supplied listing. It returns `READY`, `NOT_READY` or `BLOCKED_DEPENDENCY` and prints field names only.
- **Qdrant helper (LOCAL-D05 to D07, AC-P12-T02-13 and -14).**
  - `collection.py` refuses an existing payload index whose `data_type` differs from the spec, before any request that changes state.
  - The spec's `generations` records a SHA-256 fingerprint of the embedding model, digest, dimension, prefixes, truncation and input limit and of the payload indexes for `g0001`; a change without a new generation fails `validate`.
  - `switch` refuses a missing alias with a pointer to creation, refuses target index drift, re-reads the alias as the last step before the move, and returns a receipt with the alias observed afterwards. The CLI holds a single-publisher file lock for provision and switch.
  - The lock file defaults to the provisioning user's home, is opened with `O_NOFOLLOW` and mode 0600, and is refused when another user owns it; the first default under `/tmp` was flagged by the automated security review of the pushed commit (E14, E15).
  - The lock serializes publishers on one host only; a cross-host publisher needs the P05-T03 lease and fencing token (`ponytail:` note in the code).
- **Model transport (R078, AC-P12-T02-03).** `wiki-embedding` keeps `embed` only; the new `wiki-generation` resource carries `generate` with an unselected model (P05-T10). Each model resource has a `transport`: class `local`, the Windows host endpoint, no credential, LAN-only egress, `fail-partial` fallback (the only value the schema allows), no approval. The checker refuses a model resource without a transport and a cloud transport without a credential reference and an approval.
- **H01 recovery.** The recovery of the existing private Wiki repository is now a bootstrap-commit revert or bootstrap delta; deleting and regenerating it is refused in the text.
- **Documents.** The Qdrant README, the consumer README and RUN-0112 step 5 describe the fingerprint, the lock, the receipt and the create-or-switch branch.

###### Wiki Resource Consumer Contract

This table carries the `P12-T02-wiki-resource-consumer-contract` fields; the evidence rows below carry the execution-record fields. `issued_status` is `PLANNED_OUTPUT` for every row: nothing is allocated live (E11).

| Resource | Namespace and endpoint | Minimum permissions and credential | Quota, backup and owner | Disposition |
| --- | --- | --- | --- | --- |
| `wiki-db` | dev-pg, database `hy_home_llm_wiki_db`, schema `llm_wiki`; manifest `infra/04-data/dev-db/pg/provision/hy-home-llm-wiki.json` | owner, migrator, runtime and reader roles without BYPASSRLS (TSK-0002); no `opsflow_dev`, n8n metadata or shared memory reuse | dev-pg backup; owner WIKI-02 | REUSE_ACCEPTED (AC-0006 to AC-0011); creation held by the owner |
| `wiki-vector` | Qdrant, alias `hy-home-llm-wiki` over `hy-home-llm-wiki-g0001`, 768 Cosine | reader `r` on the alias, collector `rw` on the generation, management key only with the Linux provider; no host port, JWT RBAC on (E09) | Rebuilt from DB and Git; owner WIKI-02 | FIX: D05 to D07 (E02 to E05) |
| `wiki-object`, `wiki-cache` | Not applied | - | - | NO_CHANGE: no need shown |
| `wiki-embedding` | `embeddinggemma-2:740m`, digest `f4981a15b998`, Ollama 0.40.19 on the Windows host | `embed`; no credential; local, LAN-only, `fail-partial` | Model files on the Windows host; owner WIKI-02 | EXTEND: transport; model and version present on the host (E10) |
| `wiki-generation` | Model not selected | `generate`; same transport | Owner wiki-app (P05-T10) | NEW: separate inference resource |
| Source registry | `source_registry.binding` | Approved repository and exact ref | Owner wiki-app (P05-T01) | EXTEND: refuses everything beyond the four base sources until bound |

`shared_network_binding`: the Wiki stays on the networks its contract names; no `dev_data_net`, `mail_net` or retired Ollama Docker network is added (`retired_network_exclusions`). `a_to_b_wiki_route` is the authenticated Wiki API (P12-T04); `b_to_a_model_route` is the Linux host 192.168.0.13 to the Windows host 192.168.0.22:11434 without authentication or TLS, as recorded; a firewall readback on the Windows host was not done here. `model_location_decision_ref`: package decision Q6-MODEL-HOST, RESOLVED_BY_USER and USER_CONFIRMED; not re-asked. `phase_specific_predecessor_binding`: no live allocation or selection change was made, so the P05-T10 selection is not needed for this run.

###### Store Separation

| Store | Current | Disposition |
| --- | --- | --- |
| Docker agent-context memory | 1 GiB ledger, 22 revisions and 11,408 body bytes, excluded from backups by the owner (TSK-0008 E05) | NO_CHANGE; not a Wiki store, not merged with another ledger |
| Project-Template shared SQLite memory | Its own DB, total and tier limits | NOT_VERIFIED here: another repository |
| HOME custody | Existing records unchanged; no new Wiki exposure decided | NO_CHANGE; not re-approved per window |

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T02-01, -08 | PASS | Every resource row says PLANNED_OUTPUT; samples are not issued resources |
| AC-P12-T02-02, -09, -10 | PASS | No shared database, `opsflow_dev`, n8n metadata or memory namespace is assigned; the memory ledgers stay separate |
| AC-P12-T02-03 | PASS | The schema allows only `fail-partial`; a cloud transport without a credential and an approval is refused (E06) |
| AC-P12-T02-04, -07 | PASS | Reader and collector tokens stay scoped; the management key is not given to the API or worker; RLS roles without BYPASSRLS are reused (TSK-0002) |
| AC-P12-T02-05 | PASS | Qdrant has no host port and requires JWT (E09) |
| AC-P12-T02-06 | PASS | The isolated PostgreSQL and Qdrant classes ran after the owner's approval (E16) |
| AC-P12-T02-11 | PASS | No custody record is re-requested |
| AC-P12-T02-12 | PASS | E06, E07; the real private input reports NOT_READY (E08) |
| AC-P12-T02-13 | PASS | E03, E05 |
| AC-P12-T02-14 | PASS | E03 (pure helper with an injected publisher); a cross-host publisher needs P05-T03 fencing |

###### External Sources

| ID | Source | Checked | Applied |
| --- | --- | --- | --- |
| R61-QDRANT-INDEX | Package reference 65, Qdrant payload index | Not re-read | Index identity is name plus schema; the helper compares `data_type` |
| RS-QDRANT | Package reference 65, Qdrant security | Not re-read | JWT RBAC already on; reader and collector scopes kept |
| RS-OLLAMA-EMBED | Package reference 65, Ollama embed | Not re-read | `truncate:false` kept; transport fails closed |
| RS-PG-RLS | Package reference 65, PostgreSQL RLS | Not re-read | Roles without BYPASSRLS reused from TSK-0002 |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0011 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0011 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0011 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- TSK-0008 handed LOCAL-D06 to P12-T04, but this prompt owns AC-P12-T02-14 and DOCKER-07 names P12-T02; the switch fix is here, and P12-T04 keeps LOCAL-D01.
- The package probe's mock reports every index as `float`, so its D06 row is refused by type drift before the race; the race itself is proven by E03 with correctly typed indexes.
- The real private input reports `NOT_READY`: unprocessed entries are recorded and no listing was supplied to recompute the digest (E08). The blog-data provider supplies the listing and resolves the unprocessed entries; that source is not SOURCE_READY.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0039 | W39 | automated | `main` `043c8206f` | Package `141-docker-audit-probes.py` pointed at this checkout, scratchpad output | Pure-function probes LOCAL-D01 to LOCAL-D07 | 0 | PASS | D03, D05, D06 and D07 reproduce unchanged before the fix | true | - |
| E02 | AC-0039 | W39 | automated | Branch with the new helper tests, before the helper change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_shared_resources` | 1 | FAIL | RED: 6 failures and 6 errors in `ProvisionHelperTests` | true | - |
| E03 | AC-0039 | W39 | automated | Branch after the helper change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_shared_resources` | 0 | PASS | 14 tests OK, 3 opt-in skipped (NOT_RUN): type drift, fingerprint, injected publisher, receipt, target drift, missing alias, lock | true | E02 |
| E04 | AC-0039 | W39 | automated | Branch with the new contract tests, before the checker change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract` | 1 | FAIL | RED: 1 failure and 3 errors | true | - |
| E05 | AC-0039 | W39 | automated | Branch after the fix | Adapted copy of the package probe (exceptions caught), scratchpad output | Pure-function probes LOCAL-D01 to LOCAL-D07 | 0 | PASS | D03: not in the source registry; D05: type drift, no mutating request; D07: no alias, create it; D01, D02 and D04 unchanged for their owners; output SHA-256 `2d45b2ccdbe04c25fc88216edad8e0eb6846e2f372b81358f5dcbc283cc19230` | true | - |
| E06 | AC-0039 | W39 | automated | Branch after the checker change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract` | 0 | PASS | 13 tests OK: public check ignores the private input, readiness cases, registry, transport | true | E04 |
| E07 | AC-0039 | W39 | automated | Branch | Python 3 (.venv) unittest; checkers; `ledger_rebind` dry run | The Wiki suites plus `test_interface_policy`; consumer, access, dispatch, interface, operations-catalog and script-manifest checkers | 0 | PASS | 101 tests OK, 6 opt-in skipped (NOT_RUN); every checker violations=0; no hash-only ledger drift | true | - |
| E08 | AC-0039 | W39 | observation | The untracked private input on this host | `check-wiki-consumer.py --private-readiness` | `python scripts/validation/check-wiki-consumer.py --private-readiness` | 1 | FAIL | `NOT_READY`: unprocessed entries; listing not supplied, digest not recomputed. No path or value printed | false | - |
| E09 | AC-0039 | W39 | automated | Rendered Compose | docker compose config | `docker compose config --format json qdrant` | 0 | PASS | No published port; `QDRANT__SERVICE__JWT_RBAC` set | true | - |
| E10 | AC-0039 | W39 | observation | Windows host Ollama from the Linux host | curl, 8 s timeout | `GET /api/tags` and `GET /api/version` | 0 | PASS | `embeddinggemma-2:740m` digest `f4981a15b998`; version 0.40.19. Presence only; no embed, load or failure run | false | - |
| E11 | AC-0039 | W39 | observation | Wiki database, roles, collection and alias | - | Live allocation | - | NOT_RUN | Creation is held by the owner; not part of this run | false | - |
| E12 | AC-0039 | W39 | automated | Branch | Python 3 unittest, `HYHOME_INTEGRATION=1` | Isolated PostgreSQL and Qdrant classes of `test_wiki_shared_resources` | - | NOT_RUN | Needs throwaway containers; not run without approval | false | - |
| E14 | AC-0039 | W39 | automated | Branch with the symlink and mode assertions, before the lock change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_shared_resources` | 1 | FAIL | RED: the `/tmp` lock followed a planted symlink and was not mode 0600 | true | - |
| E15 | AC-0039 | W39 | automated | Branch after the lock change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_shared_resources` | 0 | PASS | 14 tests OK, 3 opt-in skipped; a planted symlink raises and its target is not created | true | E14 |
| E16 | AC-0039 | W39 | automated | Branch `docs/spec-0274-owner-acceptance` from `main` `fa9c0e23d`, 2026-12-01 | Python 3 (.venv) unittest, `HYHOME_INTEGRATION=1`, owner-approved throwaway containers from the local dev-pg and Qdrant images | Isolated PostgreSQL and Qdrant classes of `test_wiki_shared_resources` | 0 | PASS | Provision rerun, isolation and RLS; Qdrant idempotence, access separation, generation switch, rollback and stale refusal all OK; no labelled container or new volume left | false | E12 |
| E13 | AC-0039 | W39 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |

##### Resolution Links

E03 resolves E02. E06 resolves E04. E15 resolves E14. E16 resolves E12.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0039 in chat on 2026-12-01.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0039 | accept | accepted | E01,E03,E05,E06,E07,E09,E13,E15,E16 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner accepted AC-0039 on 2026-12-01. The isolated container runs passed after the owner's approval (E16); live allocation (E11) waits for the owner; the private source stays NOT_READY until the blog-data provider supplies a complete listing.

#### Handoff

##### Promotion Receipt

The consumer contract and schema, the checker, the Qdrant helper and spec, the two READMEs and RUN-0112 hold the changes.

##### Next Owner

- P05-T01: produce the source registry; Docker binds its version and digest.
- P05-T03: lease and fencing token for a cross-host publisher; P05-T10: the inference model selection.
- The blog-data provider (P10): complete listing and the unprocessed entries for private readiness.
- P12-T04: LOCAL-D01 and the access files; P12-T03: LOCAL-D02.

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
