---
title: "HOME OpenSearch Retirement and Open Notebook LAB Task"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-05"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0039"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-05"
---

# HOME OpenSearch Retirement and Open Notebook LAB Task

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

Own AC-0042 and W41 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-05 (KST) the owner decided, in this chat, that OpenSearch and open-notebook go to labs ("OpenSearch, open-notebook는 labs행"), and copied the open-notebook password and encryption key to `secrets/labs/open-notebook/`. The coordinator's directive of the same day sets the scope: retire the root OpenSearch, move open-notebook with SurrealDB to a POL-0107 LAB, keep `labs/opensearch-cluster` with promotion kind `add`, delete no HOME data, and leave the public secret registry to the owner. Work runs on branch `feat/labs-opensearch-open-notebook`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### OpenSearch retirement

- Removed `infra/04-data/opensearch/` and its root include, the Traefik basic-auth middleware and secret, the Prometheus secret, alert rules and commented job, the Grafana dashboards (moved to `labs/opensearch-cluster/dashboards/`), the OIDC consumer-migration entries, secret-file support rows, POL-0078 profile, interface-ledger rows, and security-update ledger rows (kept as history). GDE/POL/RUN-0019 stay as retirement records (status `active`, retired service in the title, no service binding), like the ComfyUI records, because completed Tasks (SPEC-0204 TSK-0009) link them and a terminal Task body cannot change.
- `labs/opensearch-cluster` now holds the Dockerfile, entrypoint and security configuration it had borrowed from the HOME folder, and its promotion record is `kind: add`.

###### Open Notebook LAB

- `infra/08-ai/open-notebook/` moved to `labs/open-notebook/` as project `hy-home-lab-open-notebook` with network `lab_open_notebook_net`, data under `LAB_DATA_DIR`, profile `lab-open-notebook`, `traefik.enable: 'false'`, UI and API on `LAB_HOST_BIND_IP` only, and LAB secrets LAB-042 to LAB-044 under `secrets/labs/open-notebook/`. It has a `kind: add` promotion record and a LAB README.
- The secret catalog retired AI-002 to AI-005, OBS-003 to OBS-006, OBS-008, OBS-009 and INFRA-004 with aliases; GDE/POL/RUN-0073 and 0080 moved to `15.labs`; indexes, architecture, requirements, ADR-0062 (amendment of 2026-12-05) and the LAB tests were updated. The tracked `.gitkeep` moved from `secrets/tools/open-notebook/` to `secrets/labs/open-notebook/`.

###### Data

No HOME data directory or volume of OpenSearch, Open Notebook or SurrealDB was deleted or changed. It stays on disk until the owner decides. No container was started or stopped.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0039 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0039 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0039 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The public secret registry `secrets/SENSITIVE_ENV_VARS.md.example` is owner-edited. Until the owner removes the retired rows and keys and adds LAB-042 to LAB-044, the secret catalog and metadata tests fail (E09), so CI fails on them.
- `lab.py check open-notebook` needs the committed build context and the LAB secret files, which exist only in the main checkout; it runs there after merge.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0042 | W41 | automated | Branch `feat/labs-opensearch-open-notebook` before commit | bash, docker compose | `bash scripts/validation/validate-docker-compose.sh` | 0 | PASS | 59 selections, 287 services; HOME 46 services, none of opensearch, opensearch-dashboards, open_notebook or surrealdb | true | - |
| E02 | AC-0042 | W41 | automated | Branch `feat/labs-opensearch-open-notebook` before commit | Python 3.12 (.venv) | `python scripts/validation/check-interface-policy.py` | 0 | PASS | 89 services, 153 interfaces, 7 file routers, 21 host ports, 0 violations | true | - |
| E03 | AC-0042 | W41 | automated | Branch `feat/labs-opensearch-open-notebook` before commit | Python 3.12 (.venv) | `python scripts/validation/check-operations-catalog.py` | 1 | FAIL | Six service-inventory findings: the research inventory still listed the retired and moved services | true | - |
| E04 | AC-0042 | W41 | automated | Branch `feat/labs-opensearch-open-notebook` before commit | Python 3.12 (.venv) | `python scripts/validation/check-operations-catalog.py` | 0 | PASS | After the inventory rows were removed and the table re-rendered | true | E03 |
| E05 | AC-0042 | W41 | automated | Branch `feat/labs-opensearch-open-notebook` before commit | Python 3.12 (.venv) | `python scripts/validation/check-supply-chain-policy.py --check` | 0 | PASS | 5 external contracts, 13 cases | true | - |
| E06 | AC-0042 | W41 | automated | Branch `feat/labs-opensearch-open-notebook` before commit | Python 3.12 (.venv) unittest | `python -m unittest discover -s tests/lib/supply_chain -t .` | 0 | PASS | 114 tests OK | true | - |
| E07 | AC-0042 | W41 | automated | Branch `feat/labs-opensearch-open-notebook` before commit | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_compose_baseline_gates` | 1 | FAIL | Three failures: retired SSO exemptions for open-notebook, opensearch and opensearch-dashboards, and the opensearch-cluster LAB README lacked its moved dashboards | true | - |
| E08 | AC-0042 | W41 | automated | Branch `feat/labs-opensearch-open-notebook` before commit | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_compose_baseline_gates` | 0 | PASS | 148 tests OK, 29 skipped | true | E07 |
| E09 | AC-0042 | W41 | automated | Branch `feat/labs-opensearch-open-notebook` before commit | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_secret_catalog_contract tests.validation.test_secret_metadata_sync` | 1 | FAIL | The public registry `secrets/SENSITIVE_ENV_VARS.md.example` still lists the retired IDs and keys and lacks LAB-042 to LAB-044; the owner edits it (Remaining Conditions). Other failures report a missing `referencing` module in the local interpreter | true | - |
| E10 | AC-0042 | W41 | automated | Commit `d6a5eaf34` | Python 3.12 (.venv) unittest | `python -m unittest discover -s tests -p "test_lab_*.py" -t .` | 0 | PASS | 158 tests OK, including the open-notebook manifest, layout and isolation | true | - |
| E11 | AC-0042 | W41 | automated | Commit `d6a5eaf34` | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_p02_service_contracts tests.validation.test_infra_tier_layout tests.validation.test_interface_policy tests.validation.test_ci_gate_plan` | 0 | PASS | 146 tests OK | true | - |
| E12 | AC-0042 | W41 | automated | Branch after `d6a5eaf34` with SPEC-0204 TSK-0009 and SPEC-0212 TSK-0042 restored | Python 3.12 (.venv) | `python scripts/validation/check-document-links.py --changed --base-ref origin/main --mode alignment` | 1 | FAIL | Completed Tasks link GDE/POL/RUN-0019 (deleted) and the 0073 Guide and Policy at their former numbered family; a terminal Task body cannot change | true | - |
| E13 | AC-0042 | W41 | automated | Commit `d6a5eaf34` | pre-commit hooks | `git commit` | 0 | PASS | yamllint, markdownlint, shellcheck, ruff format and check, hadolint, secret detection and commitizen passed | true | - |
| E14 | AC-0042 | W41 | automated | New numbered-move case before the resolver change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_links -k test_historical_operations_sources_resolve_unique_numbered_role_target` | 1 | FAIL | Witnessed RED: a completed Task's numbered route to a document moved to another numbered family did not resolve | true | - |
| E15 | AC-0042 | W41 | automated | Resolver accepts the numbered layout | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_links -k test_historical_operations_sources_resolve_unique_numbered_role_target` | 0 | PASS | The case passes; the full `test_links` module ran 164 tests OK | true | E14 |
| E16 | AC-0042 | W41 | automated | GDE/POL/RUN-0019 kept as retirement records without a service binding, resolver fixed | Python 3.12 (.venv) | `python scripts/validation/check-document-links.py --changed --base-ref origin/main --mode alignment` | 0 | PASS | 1057 documents, 0 failures; `check-operations-catalog.py` PASS | true | E12 |
| E17 | AC-0042 | W41 | automated | Branch head with the Task records staged | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 993 selected, 0 violations | true | - |
| E18 | AC-0042 | W41 | automated | PR #1481 head `2ca9f82bd` | GitHub Actions candidate gate | `python3 scripts/validation/run-ci-gate.py` (candidate-core, candidate-documents) | 1 | FAIL | Active stage occupancy refused the `retired` status of GDE/POL/RUN-0019, and the reference-direction listing refused the changed 0025 architecture description that links SPEC-0263 | true | - |
| E19 | AC-0042 | W41 | automated | Branch after the fix: 0019 records `active`, the two 0025 links to SPEC-0263 replaced by the manifest path and their listing row removed | Python 3.12 (.venv) | `python scripts/validation/check-document-corpus-lifecycle.py`; `python scripts/validation/check-document-links.py --changed --base-ref origin/main --mode direction` | 0 | PASS | Occupancy 0 violations; direction 0 failures | true | - |
| E20 | AC-0042 | W41 | automated | PR #1481 head `259fa396d` | GitHub Actions candidate gate | `python3 scripts/validation/run-ci-gate.py` (candidate-core) | 1 | FAIL | `test_script_manifest` still named RUN-0073 at its former path for the notebook-model scripts; the secret catalog, metadata-sync and OpenBao public-binding tests fail on the owner-edited public registry (E09) | true | - |
| E21 | AC-0042 | W41 | automated | Branch with `scripts/manifest.yaml` pointing at `15.labs` | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_script_manifest`; `python scripts/validation/check-script-manifest.py` | 0 | PASS | Manifest tests OK and the manifest is valid | true | - |
| E22 | AC-0042 | W41 | automated | `main` `174bea508` (PR #1481 merged), after E09, with the owner's registry edit | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_secret_catalog_contract tests.validation.test_secret_metadata_sync` | 0 | PASS | 70 tests OK with the venv first on PATH, since `gen-secrets.sh` calls `python3` (without it the sync subprocess tests fail on a missing module on `main` too) | true | E09 |
| E23 | AC-0042 | W41 | automated | PR #1481 final head `733cc2a21`, after E18 | GitHub Actions candidate gate | `python3 scripts/validation/run-ci-gate.py` (candidate-core, candidate-documents) | 0 | PASS | Run 47516391697: candidate-core job 145662868221 and candidate-documents job 145662868285 succeeded | true | E18 |
| E24 | AC-0042 | W41 | automated | PR #1481 final head `733cc2a21`, after E20 | GitHub Actions candidate gate | `python3 scripts/validation/run-ci-gate.py` (candidate-core) | 0 | PASS | Run 47516391697, job 145662868221 succeeded | true | E20 |
| E25 | AC-0042 | W41 | automated | `main` `174bea508` with the three LAB secret files, before the owner set the Ollama endpoint | Python 3.12 (.venv) | `python scripts/operations/lab.py --env-file labs/.env check open-notebook` | 1 | FAIL | Render refused: `LAB_OPEN_NOTEBOOK_OLLAMA_BASE_URL` had no value in `labs/.env` | true | - |
| E26 | AC-0042 | W41 | automated | Same, after the owner set `LAB_OPEN_NOTEBOOK_OLLAMA_BASE_URL` | Python 3.12 (.venv) | `python scripts/operations/lab.py --env-file labs/.env check open-notebook` | 0 | PASS | `problems: []` | true | E25 |
| E27 | AC-0042 | W41 | observation | HOME, 2026-12-05, after the owner's approved deletion | ls, du, find | List the old HOME data and backups of the three services | 0 | PASS | No Docker volume or container of OpenSearch, Open Notebook or SurrealDB; the owner deleted `management/open-notebook/` (60 KiB) and `management/surrealdb/` (928 KiB); HOME OpenSearch never had a data directory; the six archives in `backups/cleanup-20261128/` (two HOME volumes, four OpenSearch LAB volumes) are kept | true | - |

##### Resolution Links

E04 resolves E03 with the same check after the inventory fix. E08 resolves E07 with the same suite after the exemption and README fixes. E15 resolves E14 with the same test after the resolver change. E16 resolves E12 with the same check after the retired records and the resolver change. E22 resolves E09 after the owner's registry edit, E23 resolves E18 and E24 resolves E20 on the merged head, and E26 resolves E25 after the owner set the LAB Ollama endpoint.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0042 | accept | accepted | E01,E02,E04,E05,E06,E08,E10,E11,E13,E15,E16,E17,E22,E23,E24,E26,E27 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Done 2026-12-05: the owner edited `secrets/SENSITIVE_ENV_VARS.md.example` by hand (POL-0107-R25) and copied all three secrets to `secrets/labs/open-notebook/`; the catalog purposes of LAB-042 and LAB-044 follow the registry wording (E22); `lab.py check open-notebook` passes (E26); the old HOME data is deleted and the backups kept (E27).
- Owner decision 2026-12-05: WireMock stays in the root. The k6 quality runner (`infra/11-quality/k6/`) requires it as its only target (`--wiremock-container`, `http://wiremock:8080`, peer isolation labels), so it is used with a running tool; moving it to a LAB, which shares no HOME network (POL-0107-R4), would break that runner.
- 2026-12-05: the owner accepted AC-0042 in this chat ("AC-0041(D-WLAN)과 AC-0042(labs 이동) 수용"); the open items above move with their named owners.

#### Handoff

##### Promotion Receipt

`labs/open-notebook/`, the self-contained `labs/opensearch-cluster/`, the catalog LAB-042 to LAB-044 rows and aliases, the ledger and document updates listed above.

##### Next Owner

None: the Task is completed. The LAB lifecycle continues under POL-0107 (`labs/open-notebook/promotion.yaml`, `labs/opensearch-cluster/promotion.yaml`).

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
