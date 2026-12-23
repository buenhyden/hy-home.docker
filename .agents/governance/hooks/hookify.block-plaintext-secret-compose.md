---
title: "BLOCKED: plaintext secrets"
version: "2.0.6"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: 'BLOCKED: plaintext secrets'
  layer: agent
updated: "2026-12-23"
action: "block"
conditions:
- "field": "file_path"
  operator: "regex_match"
  pattern: "(docker-compose|compose)[^/]*\\.ya?ml$|infra/[^/]*\\.ya?ml$"
- "field": "new_text"
  operator: "regex_match"
  pattern: "(?m)(?<![A-Za-z0-9_])[A-Z0-9_]*(PASSWORD|SECRET_KEY|SECRET_ACCESS_KEY|CLIENT_SECRET|JWT_SECRET|API_KEY|TOKEN|PRIVATE_KEY|WEBHOOK_SECRET|DB_PASS)[ \\t]*[:=][ \\t]*[\\\"']?(?!\\?|!|[-+]?\\$|[-+]\\}|/run/secrets/|[\\\"'\\s])[^\\s\\\"']{6,}"
enabled: true
event: "file"
name: "block-plaintext-secret-compose"
---

# BLOCKED: plaintext secrets

## Purpose

Owning policies:

- [Agent Bootstrap Policy](../bootstrap.md#hard-constraints)
- [Environment constraints](../environment-constraints.md)
- [Quality standards](../../../docs/00.workspace/04.quality/0002-quality-standards.md)

## Scope

The `block-plaintext-secret-compose` rule applies on the `file` event and matches file edits whose path and text meet every structured `conditions` entry ("BLOCKED: plaintext secrets"). The frontmatter owns the exact matcher.

Not matched: `_FILE` suffixes, `${...}` variable references, `/run/secrets/`
paths, and empty values are not flagged.

## Rules

**Plaintext secret detected in Docker Compose file (project rule)**

`.agents/governance/bootstrap.md#hard-constraints`:

> "Never write plaintext credentials or secret values."

`.agents/governance/environment-constraints.md` — Security:

> "Deliver credentials through Docker Secrets or `secrets/` mounts, never as
> plaintext values."

`docs/00.workspace/04.quality/0002-quality-standards.md` — Requirements:

> "Never commit plaintext credentials, including in source-controlled configs."

**Detected pattern examples:**

```yaml
# BLOCKED: plaintext secrets

environment:
  POSTGRES_PASSWORD: mysecretpassword
  MYSQL_PASSWORD: hunter2
  API_KEY: abc123xyz
```

**Safer alternatives:**

```yaml
# Option 1: Docker Secrets reference
secrets:
  db_password:
    file: ./secrets/db_password.txt

services:
  db:
    environment:
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    secrets:
      - db_password

# Option 2: environment variable reference, with value injected from .env or outside Compose
environment:
  POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}

# Option 3: ignored .env file
env_file:
  - .env
```

The declared action applies when the pattern matches.
