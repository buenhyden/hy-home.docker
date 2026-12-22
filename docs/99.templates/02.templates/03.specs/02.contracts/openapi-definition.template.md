---
title: OpenAPI 3.1 contract (openapi.yaml) in a Spec Package
version: 0.1.0
type: common/template-source
status: draft
owner: '@buenhyden'
document_scope:
  subject: sdlc/openapi output definition
  layer: template
updated: '2026-11-20'
template_id: sdlc/openapi
---

# OpenAPI 3.1 contract (openapi.yaml) in a Spec Package

## Native Payload

The single authored native output source is `docs/99.templates/02.templates/03.specs/02.contracts/openapi.template.yaml`.
Its syntax and supported fields are consumed by the registered producer;
the common definition is never injected into that output.

## Consumption

Read the native payload through `template_payload` and parse it with its
actual YAML, TOML, Markdown or interface consumer.
