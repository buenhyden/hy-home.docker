# AGENTS.md

## Bootstrap

1. Explicitly read `.agents/governance/bootstrap.md`.
2. Explicitly read your runtime adapter: `.codex/provider.md` for Codex, `.agents/providers/antigravity/provider.md` for Antigravity; Markdown links are not automatic imports.
3. Load the governing Spec Package and its current Task when step 4 of the bootstrap load order requires them.

## Workspace Map (`hy-home.docker` — `container-infra`)

- **Canonical Human Policies**: `docs/00.workspace/` (project, nested `02.architecture/{01.descriptions,02.decisions,03.diagrams}`, process, quality, environment, maintenance)
- **Requirements & Specs**: `docs/01.requirements/`, `docs/03.specs/<pkg>/` (`spec.md`, `design.md`, `plan.md`, `01.tasks/`)
- **Operations & Evidence**: `docs/05.operations/` (runbooks, policies, guides, incidents), `docs/90.references/` (research, audits, data), `docs/98.archive/` (frozen archive), `docs/99.templates/` (`registry.json` & templates)
- **AI Agent Core**: `.agents/` (governance, config, roles, skills, knowledge, prompts, evaluations, `local/README.md`), `.claude/`, `.codex/`
- **Infrastructure & Workloads**: `docker-compose.yml`, `infra/01-gateway/`..`13-experience/` (including `infra/11-quality/conftest/policy/*.rego` and `OpsflowSmtp`), `labs/`, `projects/crawl4ai/`
- **Scripts & Tests**: `scripts/` (`validation/`, `hooks/`, `harness/packs/posix-shell/`, `operations/`, `lib/`), `tests/` (`lib/`, `validation/`)

## Key Commands

- **Fast local verifier (<10s)**: `bash scripts/validation/verify-fast.sh --changed`
- **Temp cleanup (full delete incl. dir)**: `sh scripts/harness/packs/posix-shell/clean-workspace-tmp.sh`
- **CI gate planner & runner**: `python3 scripts/validation/run-ci-gate.py --profile changed --explain`
- **Compose dry-run**: `bash scripts/validation/validate-docker-compose.sh`
- **Governance & provider parity**:
  - `python3 scripts/validation/check-agent-governance-contract.py`
  - `python3 scripts/operations/provider_surface_renderer.py --check`
  - `python3 scripts/validation/check-script-manifest.py`
- **Document gates**:
  - `python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main`
  - `python3 scripts/validation/check-document-links.py --mode all`
  - `python3 scripts/validation/check-document-corpus-lifecycle.py`

## Non-Overridable Invariants (Pointers to Canonical Owners)

- **Strictly 3 Agent Dirs & 2 Instruction Files**: Only `.agents/`, `.claude/`, `.codex/` and `AGENTS.md`, `CLAUDE.md` exist. `.agent/`, `.gemini/`, `.cursor/`, `.windsurf/`, `.workspace/`, top-level `docs/02.architecture/`, `GEMINI.md`, `AGENTS.override.md`, `CLAUDE.local.md`, and `CODEX.md` fail closed (exit `2`). Owner: `.agents/governance/autonomy-and-codification.md`.
- **3-Folder Runtime Layout**: `.workspace-tmp/` (deleted including folder on Stop), `.workspace-memory/` (shared memory CLI only), `.workspace-sessions/` (session briefs & runtime state), `.worktrees/` (isolated branch worktrees, `max_parallel_agents: 4`). Owner: `.agents/governance/environment-constraints.md`.
- **Profile, Routing & Budgets**: `.agents/config/workspace-profile.yaml` (`2027.01.3`, `weekly` codification), `.agents/config/harness-routing.json` (2027.01.01 4-tier + 2-strike escalation), `.agents/config/workspace-runtime-profile.json` (4-axis budgets).
- **Secrets & Production Boundaries**: Never read `.env` or `secrets/**` values, never start all Compose profiles (`--profile '*'`), never push directly to `main` or force-push. Owner: `docs/00.workspace/04.quality/0001-approval-boundaries.md`.
- **Folder Guides**: Before editing below `docs/01.requirements/`, `docs/03.specs/`, `docs/05.operations/`, `docs/90.references/`, `docs/99.templates/`, `infra/`, `scripts/`, or `tests/`, read that folder's `AGENTS.md`.
