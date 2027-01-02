---
title: "hy-home.docker 4-Layer Zero-Trust Re-Audit and Phase 2B Intake"
version: "1.0.0"
type: "reference/audit"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: reference
updated: "2027-01-02"
layer: "references"
artifact_id: "AUD-0001-m0002"
parent_ids:
  - "AUD-0001"
created: "2027-01-02"
observed_at: "2027-01-02"
---

# hy-home.docker 4-Layer Zero-Trust Re-Audit and Phase 2B Intake

## Scope

### Subject

Four-layer zero-trust re-verification of `buenhyden/hy-home.docker` (`main` commit
`171f97a22ecb61311e42de6e2e4fd509ac7bab38`, Host: `192.168.0.13`, Linux, SPOKE mode)
following Phase 2A merges (PRs `#1964` through `#1970`) and intake of the confirmed
HUB Phase 2B common standard directive (`PT-HUB-2B-DOCKER-20270102`, `schema_version: 2027.01.3`,
`hub_stack_head: f32ecfe27`).

This member preserves the dated observation snapshot across four layers:

1. **Layer 1 (Forbidden surfaces & legacy residue)**: Exact scan for the 10 forbidden
   agent/instruction/stage paths (`.agent/`, `.gemini/`, `.cursor/`, `.windsurf/`,
   `.workspace/`, top-level `docs/02.architecture/`, `GEMINI.md`, `AGENTS.override.md`,
   `CLAUDE.local.md`, `CODEX.md`) plus `.workspace-tmp/`.
2. **Layer 2 (Model lineup & skill isolation)**: Verification of 2027.01.01 model identifiers
   under `.agents/`, `.claude/`, `.codex/` and self-contained isolation of
   `.agents/skills/template-feedback/scripts/template-feedback.py`.
3. **Layer 3 (Phase 2A completion & preserved repo-specific assets)**: Confirmation of merged
   PRs `#1964`-`#1970` and untouched Docker infrastructure assets (`infra/01..13`, `labs/`,
   `projects/crawl4ai/`, 294 operational docs, 6 Docker skills, 3 infra roles, 2 Docker
   hookify rules, Conftest Rego, `.agent-work/p02-views/` under `POL-0085-R108`, `OpsflowSmtp`).
4. **Layer 4 (Live static verification on `main` `171f97a`)**: Execution of all 8 core
   repository validation gates plus user confirmation of `periodic_request_codification.cadence = weekly`.

### Read Coverage

Directly verified on `main` `171f97a22ecb61311e42de6e2e4fd509ac7bab38` on `2027-01-02`:

- Forbidden-path filesystem scan across workspace root and subdirectories (11/11 CLEAN: 0 hits).
- Legacy model string scan (`claude-(3|4)`, `gpt-(4|5)`, `gemini-(1|2|3)`) across `.agents/`, `.claude/`, `.codex/` (0 hits).
- Static import/path audit of `.agents/skills/template-feedback/scripts/template-feedback.py` (0 root `scripts/` or `tests/` runtime references).
- Live execution of 8 static validation suites on `main` `171f97a`:
  - `bash scripts/validation/verify-fast.sh --changed` (exit 0, `0s, checks=1`)
  - `python3 scripts/validation/check-agent-governance-contract.py` (exit 0, `failures=0`)
  - `python3 scripts/operations/provider_surface_renderer.py --check` (exit 0, `providers=3, drift=0`)
  - `python3 scripts/validation/check-github-workflow-contract.py` (exit 0, `workflows=6, jobs=12, actions=10`)
  - `python3 scripts/validation/check-script-manifest.py` (exit 0)
  - `python3 scripts/validation/check-expiry-windows.py` (exit 0, `0 errors, 0 warnings`)
  - `python3 scripts/validation/check-document-links.py --mode all` (exit 0, `documents=756, links=7090, failures=0, warnings=0`)
  - `python3 scripts/validation/check-document-corpus-lifecycle.py` (exit 0, `violations=0`)
- Cross-check against HUB Phase 2B directive `PT-HUB-2B-DOCKER-20270102` (`hub_stack_head: f32ecfe27`, `SPEC-0053`..`0060`).
- Not executed in this read-only re-audit pass: live Docker container mutations, `.env`/`secrets/**` reads, or external staging file copies into Git.

## Findings

### Evidence

| Finding ID | Requirement | Evidence | Classification | Action | Owner | Acceptance |
| --- | --- | --- | --- | --- | --- | --- |
| RV-01 | `2B-R1`: Strictly 3 AI agent dirs (`.agents`, `.claude`, `.codex`) and 2 instruction files (`AGENTS.md`, `CLAUDE.md`); revoke `GEMINI.md` | 11/11 scan on `171f97a` found 0 forbidden dirs/files; however `verify-fast.sh` only checked `.workspace-tmp`/`.workspace` and `PreToolUse` (`tool_payload.py`) did not block creation of the 10 forbidden paths | gap | Harden `scripts/validation/verify-fast.sh` and `scripts/lib/hooks/tool_payload.py` to fail closed (exit `2` / `PayloadError`) on all 10 forbidden paths plus `.workspace-tmp` | SPOKE | Unit tests prove all 10 forbidden paths fail closed while allowed surfaces pass |
| RV-02 | `SPEC-0054`/`0055`/`0057`: 3-folder physical split (`.workspace-tmp/`, `.workspace-memory/`, `.workspace-sessions/`), unlimited per-request clarification, bounded `Stop` self-healing, opt-in format, `anti_tamper`, `otel_trace`, Golden Evals, concurrency (`max_parallel_agents: 4`) & 4-axis budgets | `.agents/config/interaction-policy.json` still caps `max_questions_per_task: 5`; `.gitignore` lacks `.workspace-tmp/` & `.workspace-sessions/`; `_workspace/` (7 tracked READMEs) still required by `ENVIRONMENT-CONSTRAINTS-R1`; `stop-verify-loop`, `anti_tamper`, `otel_trace`, `eval_flywheel`, and Golden Evals not yet installed | gap | Implement Phase 2B PR 2 runtime split, unlimited clarification, bounded Stop loop, anti-tamper, OTel trace, 15-scenario Golden Evals, concurrency/budgets, and retire `_workspace/` after updating `ENVIRONMENT-CONSTRAINTS-R1` | SPOKE | All new runtime & hook unit tests PASS; `ENVIRONMENT-CONSTRAINTS-R1` updated before `_workspace/` removal |
| RV-03 | `2B-R2..R5` (`SPEC-0055`/`0056`/`0058`): `workspace-profile.yaml` (`2027.01.3`, `container-infra`, `cadence: weekly`), `request-codification-review`, High-Autonomy 3-class matrix, 2027.01.01 4-tier routing + 2-strike escalation, `.codex/config.toml` profiles, `AGENTS.md` ~100-line TOC, `docs-upkeep` (`doc-hygiene-auditor`), `.agents/local/` overlay | `providers/registry.yaml` missing `fable-5-2`, `gpt-6.1-terra`, `gemini-4-hydrogen-low`; `.codex/config.toml` has only `[memories]`; root `AGENTS.md` is 7 lines; `workspace-profile.yaml`, `harness-routing.json`, `docs-upkeep`, `request-codification-review`, and `.agents/local/` manifest absent; `template-feedback` already verified self-contained | gap | Implement Phase 2B PR 2 configs, routing manifest, Codex profiles, TOC `AGENTS.md`, `docs-upkeep` + `request-codification-review` skills, `.agents/local/` overlay, and High-Autonomy 3-class governance | SPOKE | `check-agent-governance-contract.py` and `provider_surface_renderer.py --check` PASS with 0 drift |
| RV-04 | `SPEC-0059`/`0060`: D2-A Korean Stage 00 policies + pure English `.agents/**`, 8-field atomic `tasks.md`, R1 High/Critical 0-day bypass confirmation, `.agents/config/secret-scan-allowlist.json` (`1.0.0`, `entries: []`, fail-closed exit `2`) | R1 High/Critical 0-day bypass already active (`PR #1966`); `docs/00.workspace/` policies remain English (`ws-*` `language: en`); `task.template.md` lacks 8-field atomic fields; `.agents/config/secret-scan-allowlist.json` and validator absent | gap | Implement Phase 2B PR 3 D2-A Korean translation for Stage 00 policies, 8-field atomic `tasks.md` template, and governed `secret-scan-allowlist.json` fail-closed validator | SPOKE | Document metadata/link/language checks and secret-allowlist fail-closed tests PASS |
| RV-05 | Mandatory asset preservation & Phase 2A baseline | PRs `#1964`-`#1970` merged cleanly into `main` (`171f97a`); 8/8 live checks PASS; `infra/01..13`, `labs/`, `projects/crawl4ai/`, 294 operational docs, 6 Docker skills, 3 infra roles, 2 Docker hookify rules, Conftest Rego, `.agent-work/p02-views/`, `RUN-0112`, `SPEC-0011`, and `OpsflowSmtp` (38/38 tests, 98.34% line coverage) intact | aligned | Preserve all listed assets untouched across Phase 2B PRs | SPOKE | Post-Phase-2B regression suite confirms 0 regressions across preserved assets |

### Conflicts and Gaps

1. **Prior `RULING-07` (`GEMINI.md`) officially superseded by `2B-R1`**: `hy-home.docker` never created `GEMINI.md` and `check-agent-governance-contract.py` already rejects `.gemini/` and `GEMINI.md`. Hardening `verify-fast.sh` and `PreToolUse` (`tool_payload.py`) closes the remaining runtime enforcement gap across all 10 forbidden paths.
2. **Tracked `_workspace/` READMEs (`ENVIRONMENT-CONSTRAINTS-R1`)**: Must remain tracked until `ENVIRONMENT-CONSTRAINTS-R1` is updated in Phase 2B PR 2 to establish the `.workspace-tmp/`, `.workspace-memory/`, `.workspace-sessions/` 3-directory layout.
3. **Root `AGENTS.md` vs `BOOTSTRAP-R17`/`R43`**: Expanding root `AGENTS.md` into a concise (~80-100 line) workspace TOC must respect `check-agent-governance-contract.py` rules so no canonical policy text is duplicated into the shim.

## Actions

### Owners

- `@buenhyden`: Final authority for PR review, merge confirmation, and protected-surface governance updates.
- `hy-home.docker` SPOKE workflow (`infra-implementer`, `hook-developer`, `qa-engineer`, `doc-writer`, `code-reviewer`): Execute Phase 2B PRs 1-3 in isolated `.worktrees/` branches, verify all gates, clean all temporary directories, and dispatch `completion-report` (`phase: 2B`) to `Project-Template` HUB (`wT:p1`).

### Acceptance Conditions

- PR 1 merges `AUD-0001-m0002` plus fail-closed exit `2` / `PayloadError` guards for all 10 forbidden paths in `verify-fast.sh` and `tool_payload.py` with 10/10 hosted CI PASS.
- PR 2 merges the `2027.01.3` profile (`cadence: weekly`), 3-folder runtime split, unlimited per-request clarification, 2027.01.01 4-tier routing, Codex profiles, TOC `AGENTS.md`, `docs-upkeep` & `request-codification-review` skills, `.agents/local/` overlay, bounded `Stop` self-healing loop, opt-in format, `anti_tamper`, `otel_trace`, 15-scenario Golden Evals, concurrency & 4-axis budgets, and `_workspace/` retirement with 0 drift and 10/10 CI PASS.
- PR 3 merges D2-A Korean Stage 00 policies (keeping `.agents/**` pure English), 8-field atomic `tasks.md`, and `.agents/config/secret-scan-allowlist.json` (`1.0.0`, `entries: []`, fail-closed exit `2`) with 10/10 CI PASS.
- Zero `.workspace-tmp/` or `.workspace/` residue remains on `main`, and `Project-Template` HUB (`wT:p1`) receives the Phase 2B `completion-report` packet via `herdr`.
