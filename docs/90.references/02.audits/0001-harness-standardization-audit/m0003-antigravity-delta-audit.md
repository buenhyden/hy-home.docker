---
title: "hy-home.docker 2027.01.23 Antigravity Delta Audit and Sandbox Hardening"
version: "1.0.0"
type: "reference/audit"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: reference
updated: "2027-01-03"
layer: "references"
artifact_id: "AUD-0001-m0003"
parent_ids:
  - "AUD-0001"
created: "2027-01-03"
observed_at: "2027-01-03"
---

# hy-home.docker 2027.01.23 Antigravity Delta Audit and Sandbox Hardening

## Scope

### Subject

Four-stage Delta Audit of `buenhyden/hy-home.docker` (`main` commit
`822d51729169b4cec849fa1afa89b3e8f75f05e4`, Host: `192.168.0.13`, Linux, SPOKE mode)
after Phase 2B completion (PRs `#1964` through `#1973`) against the `2027.01.23`
Antigravity Master Edition specification and its 22 deep harness requirements (`#1`-`#22`).

This audit preserves the dated observation baseline across all four delta stages:

1. **Stage 1 (New and upgraded requirements since `2027.01.3`)**: 4-layer AI Agent
   Sandbox governance and `sandbox:check` self-test (Filesystem Boundary, Secret-Blind
   environment and network allowlist, on-demand `Sandbox-as-a-Tool` via host `bwrap`,
   `.claude/settings.json` native sandbox block), `.workspace-sessions/` physical runtime
   split (PID/TTL locks, 4-role RBAC, structured 80% compaction, crash recovery),
   memory evidence pinning and stale GC, and deep items `#1`-`#22`.
2. **Stage 2 (Zero-omission completeness verification)**: Full comparison of `main`
   `822d517` against every section (1-6) and all 22 deep items (`#1`-`#22`), confirming
   what is already compliant and enumerating every genuine remaining gap without
   inflation or omission.
3. **Stage 3 (Implementation and native-language verification)**: Verification that
   every audited gap is backed by executable native Python 3.14 / POSIX Shell code,
   hooks, configs, and positive/negative unit tests rather than prose stubs, with zero
   foreign web/app framework bloat.
4. **Stage 4 (Common `Project-Template` HUB standard vs `hy-home.docker` local scope)**:
   Explicit separation of shared HUB standards synchronized via `herdr` CLI (`wT:p1`)
   from `hy-home.docker`-specific `container-infra` assets (`bwrap 0.11.1`, `crawl4ai`/
   `firecrawl`/`n8n` taint isolation, `infra/01..13`, `labs/`, `OpsflowSmtp`, Conftest
   Rego, 294 operational docs, and `.agent-work/p02-views/` under `POL-0085-R108`).

### Read Coverage

Directly verified on `main` `822d51729169b4cec849fa1afa89b3e8f75f05e4` on `2027-01-03`:

- Live baseline execution of 8 repository validation suites on `main` `822d517`:
  - `bash scripts/validation/verify-fast.sh --changed` (exit 0, `1s, checks=2`)
  - `python3 scripts/validation/check-agent-governance-contract.py` (exit 0, `failures=0`)
  - `python3 scripts/operations/provider_surface_renderer.py --check` (exit 0, `providers=3, drift=0`)
  - `python3 scripts/validation/check-github-workflow-contract.py` (exit 0, `workflows=6, jobs=12, actions=10`)
  - `python3 scripts/validation/check-script-manifest.py` (exit 0)
  - `python3 scripts/validation/check-document-links.py --mode all` (exit 0, `documents=761, links=7081, failures=0, warnings=0`)
  - `python3 scripts/validation/check-document-corpus-lifecycle.py` (exit 0, `violations=0`)
  - Host sandbox tool probe: `/usr/bin/bwrap` (`bubblewrap 0.11.1`) installed and active in `scripts/lib/ops/dispatch_process.py`.
- Direct inspection of `.agents/config/*`, `.agents/governance/*`, `.claude/settings.json`,
  `.codex/config.toml`, `.agents/hooks.json`, `.agents/evaluations/golden-dataset.json`,
  `scripts/lib/harness/*`, `scripts/hooks/*`, `scripts/validation/verify-fast.sh`,
  `ruff.toml`, `ty.toml`, `.markdownlint-cli2.yaml`, `.oxlintrc.json`, `.oxfmtrc.json`,
  `.graphifyignore`, and all 8 permanent root folder `README.md` files.
- `herdr` CLI packet delivery to `Project-Template` HUB (`wT:p1`) confirmed (`agent_prompted`),
  and HUB `SPEC-0063` common + Docker-specific directive (`PT-HUB-20270123-DOCKER`,
  Rulings `R1`-`R4`) received and aligned in full.
- Not executed in this read-only audit pass: live Docker container mutations, `.env` or
  `secrets/**` value reads, or copying external staging files into the Git repository.

## Findings

### Evidence

| Finding ID | Requirement | Evidence | Classification | Action | Owner | Acceptance |
| --- | --- | --- | --- | --- | --- | --- |
| D23-01 | Sec 2.5 & `#12`: 4-layer AI Agent Sandbox, `.claude/settings.json` sandbox block, on-demand `Sandbox-as-a-Tool`, and `sandbox:check` self-test | `.codex/config.toml` has `sandbox_mode = "workspace-write"` and `dispatch_process.py` calls `/usr/bin/bwrap`, but `.claude/settings.json` has no `sandbox` key, `workspace-profile.yaml` lacks `layout_and_runtime_zones.sandbox`, and no standalone `sandbox_runner` or `verify-fast.sh` `sandbox:check` exists | gap | Add `scripts/lib/harness/sandbox_runner.py` (4 layers + `bwrap` runner + positive/negative `sandbox:check`), wire `sandbox:check` into `verify-fast.sh`, add `.claude/settings.json` `sandbox` block, and update `workspace-profile.yaml` to `2027.01.23` | SPOKE + HUB | `sandbox_runner.py check` and unit tests prove root-escape deny, `.env`/`secrets` deny, Secret-Blind env stripping, and provider sandbox config |
| D23-02 | Sec 2.1-2.4 & `#1`, `#13`, `#20`: Physical `.workspace-sessions/` runtime (state, briefs, 4-role RBAC, 80% compaction, PID/TTL locks, crash recovery) and memory evidence-pin stale GC | `.workspace-memory/` stores `memory.sqlite3`/`sessions.sqlite3`/`analysis.sqlite3` via `git-common-dir`; `.workspace-sessions/` runtime helper, PID/TTL crash recovery, and standalone evidence-pin GC helper are absent | gap | Add `scripts/lib/harness/workspace_sessions.py` implementing `git-common-dir` binding, atomic `state.json`, `RB-{seq}.md` brief schema, 4-role RBAC, 80% compaction snapshot, PID/TTL lock + `recover`, and SHA-256 `evidence_paths` stale GC | SPOKE + HUB | Unit tests verify `git-common-dir` resolution, RBAC enforcement, stale PID lock recovery, orphan `.workspace-tmp` cleanup, and stale evidence detection |
| D23-03 | Sec 1.3 & `#5`: Root permanent folder `README.md` AI routing index and automated drift check | All 8 permanent root folders (`docs`, `examples`, `infra`, `labs`, `projects`, `scripts`, `secrets`, `tests`) have `README.md` files, but `AGENTS.md` lacks explicit per-folder README links and `verify-fast.sh` does not check for missing/empty root folder READMEs | gap | Link all 8 root folder `README.md` files from `AGENTS.md` and enforce non-empty root folder `README.md` presence in `verify-fast.sh` | SPOKE | `verify-fast.sh` fails closed if any permanent root folder loses its `README.md` |
| D23-04 | Sec 3.1-3.2 & `#2`, `#3`, `#6`, `#10`, `#14`, `#16`, `#17`, `#20`, `#22`: Deep harness guards (AST/shlex command classifier, MCP/skill pin audit, executable 15-case canary eval runner, structured evaluator contract, merge-queue lock + trailers, Stop `anti_tamper` integration, root untracked folder whitelist, `hook_policy`) | `anti_tamper.py` and `golden-dataset.json` (15 cases) exist, but no executable canary eval runner, no shlex command classifier, no MCP/skill supply-chain audit, no structured `VERDICT`/`VIOLATIONS`/`ACTIONABLE_FIXES` contract, no `merge-queue.lock` helper, no root untracked folder audit, `stop-verify-loop.py` does not call `anti_tamper`, and `harness-routing.json` lacks `hook_policy` | gap | Add `scripts/lib/harness/deep_guards.py`, wire `anti_tamper` into `stop-verify-loop.py`, wire root folder whitelist into `verify-fast.sh`, and add `hook_policy` + `canary_eval_gate` to `harness-routing.json` | SPOKE + HUB | Unit tests cover positive and negative cases for `#2`, `#3`, `#6`, `#10`, `#14`, `#16`, `#17`, `#20`, `#22` |
| D23-05 | `#4`, `#9`, `#11`, `#15`, `#18`, `#19`: Public contract manifest (`public-contracts.json`), `.worktrees` cold-start bootstrap, untrusted crawl/workflow Taint Isolation, linter/watcher exclusions for `.worktrees` & 3 runtime dirs, and 3-way `template-manifest.json` | `.graphifyignore` excludes `.worktrees/`, but `ruff.toml`, `ty.toml`, `.oxlintrc.json`, `.oxfmtrc.json`, and `.graphifyignore` do not exclude all 4 dirs (`.worktrees`, `.workspace-tmp`, `.workspace-memory`, `.workspace-sessions`); `template-manifest.json`, `public-contracts.json`, `worktree-bootstrap.sh`, and Taint Isolation rules are absent | gap | Add `.agents/config/template-manifest.json`, `.agents/config/public-contracts.json`, `scripts/operations/worktree-bootstrap.sh`, Taint Isolation rules in `autonomy-and-codification.md`, and watcher/linter exclusions | SPOKE | `check-agent-governance-contract.py`, `check-script-manifest.py`, and unit tests pass with 0 drift |
| D23-06 | Legacy/Deprecated docs, QA, and tests audit (Sec 4.3 & `#4`) + Phase 2B baseline preservation | Zero documents carry `status: deprecated/archived/legacy` outside `docs/98.archive/`; zero orphaned legacy/deprecated test scripts found; all 8 baseline checks pass on `main` `822d517`; all domain workloads (`infra/01..13`, `labs/`, `projects/crawl4ai/`, 294 ops docs, 6 Docker skills, 3 infra roles, 2 Docker hookify rules, Conftest Rego, `OpsflowSmtp`, `.agent-work/p02-views/`) intact | aligned | Preserve all validated domain assets untouched while hardening harness and sandbox controls | SPOKE | Post-change regression suite confirms 0 regressions across all preserved surfaces |

### Conflicts and Gaps

1. **Stage 90 Audit Path Rule vs Generic Date-Prefixed Path**: The repository's Stage 99
   `audit-member` profile (`docs/90.references/02.audits/README.md`) forbids date-prefixed
   top-level audit files under `docs/90.references/02.audits/` and requires package members
   under `0001-harness-standardization-audit/m####-<slug>.md` with `observed_at`. Recording
   this audit as `AUD-0001-m0003` (`m0003-antigravity-delta-audit.md`) satisfies both the
   Delta Audit requirement and the repository's strict metadata/lifecycle gates.
2. **`.claude/skills/` Projection Form (`#14`)**: `provider_surface_renderer.py` owns
   deterministic file copies under `.claude/skills/` checked by `provider_surface_renderer.py --check`.
   `deep_guards.audit_mcp_and_skills` validates exact parity between `.agents/skills/` and
   `.claude/skills/` without breaking renderer ownership.
3. **`.markdownlint-cli2.yaml` Ignore Policy**: `.markdownlint-cli2.yaml` explicitly forbids
   listing non-existent paths in `ignores`; therefore watcher exclusions for ephemeral runtime
   dirs are added to `ruff.toml`, `ty.toml`, `.oxlintrc.json`, `.oxfmtrc.json`, and
   `.graphifyignore` while preserving `.markdownlint-cli2.yaml`'s existing-path invariant.
4. **`.agent-work/` Preservation (`POL-0085-R108`)**: `.agent-work/p02-views/` is an
   explicitly mandated OpenBao public view directory and remains whitelisted in `#20` root
   untracked folder audits.

## Actions

### Owners

- **`Project-Template` HUB (`wT:p1`)**: Receives `hy-home.docker` Phase 1 Delta Audit packet via
  `herdr` CLI, consolidates `SPEC-0063` common `2027.01.23` standard across all 10 workspaces,
  and dispatches back any final cross-repo updates to `wV:p1`.
- **`hy-home.docker` SPOKE (`wV:p1`, `@buenhyden`)**: Implements `D23-01` through `D23-05` in
  isolated worktree `.worktrees/delta-20270123-harness`, verifies all unit and repository gates,
  runs independent anti-tamper and code review, removes any `.workspace-tmp/` residue, and
  reports completion to `Project-Template` HUB via `herdr` CLI.

### Acceptance Conditions

- `AUD-0001-m0003` and updated `AUD-0001/README.md` pass `check-document-metadata.py`,
  `check-document-links.py --mode all`, and `check-document-corpus-lifecycle.py`.
- All new modules (`sandbox_runner.py`, `workspace_sessions.py`, `deep_guards.py`,
  `worktree-bootstrap.sh`) are registered in `scripts/manifest.yaml`, covered by RED-to-GREEN
  unit tests in `tests/lib/harness/test_harness_standards.py`, and pass `ruff` and `ty`.
- `verify-fast.sh --changed` (including `sandbox:check`, root `README.md` drift check, and
  root folder whitelist check), `check-agent-governance-contract.py`,
  `provider_surface_renderer.py --check`, `check-script-manifest.py`, and
  `check-github-workflow-contract.py` all PASS with 0 failures and 0 drift.
- Independent diff evaluation (`deep_guards.evaluate_diff` + `anti_tamper`) returns `PASS`
  with zero `.workspace-tmp/` residue.
