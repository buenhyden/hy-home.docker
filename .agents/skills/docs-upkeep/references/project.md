# Docs Upkeep — hy-home.docker Project Reference

- **Repository**: `buenhyden/hy-home.docker` (`container-infra` spoke)
- **Canonical human-facing documentation**:
  - `docs/00.workspace/` (Korean-first governance, workspace architecture under `02.architecture/{01.descriptions,02.decisions,03.diagrams}`, process, quality, environment, maintenance)
  - `docs/01.requirements/` (requirements packages)
  - `docs/03.specs/` (active Spec packages with co-located `design.md`, `plan.md`, `01.tasks/`)
  - `docs/05.operations/` (294 operational runbooks, policies, guides, incidents — preserve domain accuracy)
  - `docs/90.references/` (non-normative research, audit, data packages)
  - `docs/98.archive/` (frozen audit archive)
  - `docs/99.templates/` (`registry.json`, contracts, templates)
- **Canonical AI surfaces (pure English)**: `.agents/`, `.claude/`, `.codex/`, root `AGENTS.md` and `CLAUDE.md` only.
- **Retired paths (must remain absent)**: top-level `docs/02.architecture/`, `.agent/`, `.gemini/`, `.cursor/`, `.windsurf/`, `.workspace/`, `GEMINI.md`, `AGENTS.override.md`, `CLAUDE.local.md`, `CODEX.md`.
- **Verification commands**:
  - `python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main`
  - `python3 scripts/validation/check-document-links.py --mode all`
  - `python3 scripts/validation/check-document-corpus-lifecycle.py`
