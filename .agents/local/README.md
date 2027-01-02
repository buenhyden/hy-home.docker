# hy-home.docker Local Overlay Inventory (`.agents/local/`)

This overlay index catalogs repository-specific `container-infra` assets that
extend the shared `Project-Template` (`2027.01.3`) core and must be preserved
across multi-repo synchronizations. Canonical skill, role, and hook files remain
in their provider-discoverable locations under `.agents/{skills,roles,governance/hooks}/`
so Antigravity, Claude Code, and Codex discover them natively without broken paths.

## Preserved Repository-Specific Docker/Infra Skills (6)

1. `.agents/skills/compose-stack-agent/SKILL.md`
2. `.agents/skills/container-threat-modeling/SKILL.md`
3. `.agents/skills/docker-compose-patterns/SKILL.md`
4. `.agents/skills/infra-cross-validate/SKILL.md`
5. `.agents/skills/infra-validate/SKILL.md`
6. `.agents/skills/stateful-recovery-contract-review/SKILL.md`

## Preserved Repository-Specific Infrastructure Roles (3)

1. `.agents/roles/drift-detector.md`
2. `.agents/roles/iac-reviewer.md`
3. `.agents/roles/infra-implementer.md`

## Preserved Repository-Specific Docker Hookify Rules (2)

1. `.agents/governance/hooks/hookify.block-plaintext-secret-compose.md`
2. `.agents/governance/hooks/hookify.block-whole-stack-compose-start.md`

## Preserved Domain Workloads & Operational Assets

- `infra/01-gateway/` .. `infra/13-experience/` (Docker Compose stacks + `infra/11-quality/conftest/policy/*.rego` + `infra/07-workflow/n8n/workloads/manifest-outbox-notifier/nodes/OpsflowSmtp/`)
- `labs/` (disposable lab sandboxes) and `projects/crawl4ai/`
- `docs/05.operations/` (294 operational runbooks, policies, guides, incidents including `RUN-0112`)
- `docs/03.specs/` (including `SPEC-0011` records)
- `.agent-work/p02-views/` (mandated OpenBao public view output directory under `POL-0085-R108`)
