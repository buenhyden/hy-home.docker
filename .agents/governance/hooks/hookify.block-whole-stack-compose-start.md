---
title: "BLOCKED: whole-stack Compose start"
version: "2.1.3"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: 'BLOCKED: whole-stack Compose start'
  layer: agent
updated: "2026-12-23"
action: "block"
enabled: true
event: "bash"
name: "block-whole-stack-compose-start"
pattern: "(?:\\bdocker(?:-|(?:\\s+-\\S+(?:\\s+[^-\\s]\\S*)?){0,8}\\s+)compose\\b[^;&|\\n]*?--profile(?:\\s+|=)(?:'\\*'|\"\\*\"|\\\\\\*|\\*)(?=[\\s;&|'\"]|$)[^;&|\\n]*\\b(?:up|start|create)\\b|\\bdocker(?:-|(?:\\s+-\\S+(?:\\s+[^-\\s]\\S*)?){0,8}\\s+)compose\\b[^;&|\\n]*\\b(?:up|start|create)\\b[^;&|\\n]*--profile(?:\\s+|=)(?:'\\*'|\"\\*\"|\\\\\\*|\\*)(?=[\\s;&|'\"]|$)|COMPOSE_PROFILES=['\"]?(?:[\\w-]+,)*\\*(?:,[\\w-]+)*['\"]?(?=[\\s;&|]).*?\\bdocker(?:-|(?:\\s+-\\S+(?:\\s+[^-\\s]\\S*)?){0,8}\\s+)compose\\b[^;&|\\n]*\\b(?:up|start|create)\\b|\\bexport\\s+COMPOSE_PROFILES=['\"]?(?:[\\w-]+,)*\\*(?:,[\\w-]+)*['\"]?(?=[\\s;&|])[\\s\\S]{0,2000}?\\bdocker(?:-|(?:\\s+-\\S+(?:\\s+[^-\\s]\\S*)?){0,8}\\s+)compose\\b[^;&|\\n]*\\b(?:up|start|create)\\b)"
---

# BLOCKED: whole-stack Compose start

## Purpose

[Environment constraints](../environment-constraints.md#2-infrastructure-constraints),
ENVIRONMENT-CONSTRAINTS-R149 and R150: services on this server start only
by name or by a named profile, never every profile at once.

Changes land with their Task evidence and the rule test
`tests/lib/hooks/test_compose_start_rule.py`.

## Scope

The declared `bash` event and `pattern` match `docker compose` or
`docker-compose` with `up`, `start` or `create` when the command selects
every profile: `--profile '*'` in any quoting, `--profile=*`, or
`COMPOSE_PROFILES` holding `*`, including an earlier `export` in the same
command. Every service in the root project sits behind a profile, so these
are the forms that start the whole stack.

Rendering and inspection with every profile (`config`, `ps`) stay allowed,
as do starts by named profile or named service.

## Rules

```bash
# BLOCKED: every profile at once
docker compose --profile '*' up -d
COMPOSE_PROFILES='*' docker compose up -d

# ALLOWED: render everything, start a named set
docker compose --profile '*' config --quiet
docker compose --profile core up -d keycloak
```

The declared action applies when the pattern matches.

## Enforcement

The shared dispatcher evaluates the rule before a provider runs the command.
A command assembled at run time, a profile list read from an environment
file, or a hook bypass is outside what the text shows; the operator rule in
environment constraints still applies.
