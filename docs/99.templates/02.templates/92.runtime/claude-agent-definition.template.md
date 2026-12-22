---
title: Claude native subagent file projected from one canonical role
version: 0.1.0
type: common/template-source
status: draft
owner: '@buenhyden'
document_scope:
  subject: governance/claude-agent output definition
  layer: template
updated: '2026-11-20'
template_id: governance/claude-agent
---

# Claude native subagent file projected from one canonical role

## Native Payload

The single authored native output source is `docs/99.templates/02.templates/92.runtime/claude-agent.template.md`.
Its syntax and supported fields are consumed by the registered producer;
the common definition is never injected into that output.

## Consumption

Read the native payload through `template_payload` and parse it with its
actual YAML, TOML, Markdown or interface consumer.
