---
title: "WARNING: hook parity contract review required"
version: "2.2.3"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: 'WARNING: hook parity contract review required'
  layer: agent
updated: "2026-12-22"
action: "warn"
conditions:
- "field": "file_path"
  operator: "regex_match"
  pattern: "(\\.claude/settings\\.json|\\.codex/hooks\\.json|\\.agents/hooks\\.json|\\.claude/hooks/[^/]+\\.sh|scripts/hooks/agent-event-hook\\.sh|scripts/lib/hooks/antigravity_hook\\.py|\\.agents/governance/providers/registry\\.yaml)$"
enabled: true
event: "file"
name: "warn-hook-parity-edit"
---

# WARNING: hook parity contract review required

## Purpose

Owning contract: `.agents/governance/providers/registry.yaml`.

## Scope

The `warn-hook-parity-edit` rule applies on the `file` event and matches file edits whose path meets its structured `conditions` entry ("WARNING: hook parity contract review required"). The frontmatter owns the exact matcher.

## Rules

**Hook file edit detected; parity contract review required (project rule)**

**When changing hook files, confirm:**

| Contract | Claude | Codex | Antigravity |
| --- | --- | --- | --- |
| Registry owner | `.agents/governance/providers/registry.yaml` `semantic_events.claude` and `hook_contracts.claude` | `.agents/governance/providers/registry.yaml` `semantic_events.codex` and `hook_contracts.codex` | `.agents/governance/providers/registry.yaml` `semantic_events.antigravity` and `hook_contracts.antigravity` |
| Native consumer | `.claude/settings.json` | `.codex/hooks.json` | generated `.agents/hooks.json` |
| Dispatch | `.claude/hooks/*.sh` thin wrappers | `scripts/hooks/agent-event-hook.sh` | `scripts/hooks/agent-event-hook.sh` through `scripts/lib/hooks/antigravity_hook.py` |

**Parity checklist:**

- [ ] Change the Provider Registry contract and matching native consumer in the
      same approved unit.
- [ ] Preserve provider-specific unsupported events instead of claiming false
      parity.
- [ ] Bind each command to its registered executable and semantic event.
- [ ] Keep Claude wrappers thin and route shared behavior through
      `scripts/hooks/agent-event-hook.sh`.

**After completion, verify:**

```bash
python3 scripts/validation/run-ci-gate.py --profile changed --explain
```
