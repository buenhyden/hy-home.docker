---
title: "BLOCKED: secret content read"
version: "2.1.4"
type: "governance/rule"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: 'BLOCKED: secret content read'
  layer: agent
updated: "2026-12-23"
action: "block"
enabled: true
event: "bash"
name: "block-secret-content-read"
pattern: "(?:(?:^|[\\n;&|(`{]|\\$\\()\\s*(?:(?:[A-Za-z_]\\w*=\\S*|command|exec|time|if|elif|while|until|then|do|else|!|\\{|(?:env|nice|sudo|timeout)(?:\\s+-\\S+(?:\\s+(?!(?:env|nice|sudo|timeout|time|command|exec|if|elif|while|until|then|do|else)\\s)[^-\\s]\\S*)?){0,8}(?:\\s+\\d[\\d.]*[smhd]?)?)\\s+)*(?:\\\\|(?:/[\\w.-]+)+/)?(?:\\.(?=\\s)|(?:cat|tac|head|tail|less|more|bat|grep|egrep|fgrep|rg|sed|awk|cut|sort|uniq|nl|xxd|od|hexdump|strings|base64|diff|cmp|jq|yq|source|paste|rev|fold|vi|vim|view|nano)\\b)(?:'[^'\\n]*'|\\\"[^\\\"\\n]*\\\"|[^;&|\\n'\\\"])*?(?<=[\\s/])(?:secrets(?:/[^\\s;&|'\\\"<>(){}]*)?|[\\w-]*\\.env(?:\\.(?!example\\b)[\\w.-]+)?[*?]*)(?=[\\s;&|)}]|$))|(?:<\\s*(?:[^\\s;&|'\\\"<>()]*/)?(?:secrets(?:/[^\\s;&|'\\\"<>(){}]*)?|[\\w-]*\\.env(?:\\.(?!example\\b)[\\w.-]+)?[*?]*)(?=[\\s;&|)}]|$))"
---

# BLOCKED: secret content read

## Purpose

[Environment constraints](../environment-constraints.md#22-approved-secrets-work-protocol),
ENVIRONMENT-CONSTRAINTS-R34 and R164: an agent never prints or quotes a
secret value, so a shell command does not read the content of a secret
file or an environment file.

Changes land with their Task evidence and the rule test
`tests/lib/hooks/test_secret_read_rule.py`.

## Scope

The declared `bash` event and `pattern` match a command whose reader
(`cat`, `head`, `tail`, `less`, `grep`, `rg`, `sed`, `awk`, `cut`, `sort`,
`xxd`, `od`, `strings`, `base64`, `diff`, `jq`, `source`, `paste`, `vim`
and similar) names a `secrets` directory, a file under one, or a `.env`
file such as `.env`, `prod.env` or `.env.local` other than `.env.example`,
or that redirects such a file into a command with `<`. The reader may
follow a newline or another command separator, an environment assignment,
`env`, `command`, `exec`, `timeout`, `sudo` (with their options), `if`,
`while`, `then`, `do` or `{`, and may be written as a path, `\cat` or `.`;
quoted arguments before the path may contain `;` or `|`.

The dispatcher checks the target of a `Read` or `Grep` tool call the same
way, and a `Grep` glob by whether it can select a protected name. This is a
guard against mistakes, not a complete glob or shell parser. A comment and the message of `git commit`, `git tag` or `gh` are data.

Metadata stays allowed: listing, finding, `stat`, `test` and `wc -c`, a
quoted search term such as `grep -rn '.env' docs`, `.env.example`, and a
program given the path as an option, such as `docker compose --env-file
.env` or `lab.py --env-file labs/.env`. An unquoted search word `secrets`
after a reader is refused; quote it.

## Rules

```bash
# BLOCKED: secret or environment file content
cat secrets/db/mng-pg/password.txt
grep -n KEY .env

# ALLOWED: metadata only
ls -la secrets/db
test -s secrets/db/password.txt
```

The declared action applies when the pattern matches.

## Enforcement

The shared dispatcher evaluates the rule before a provider runs the command,
for every supported provider. It sees the command text only. Outside it: a quoted
path, a path built at run time or held in a variable, an interpreter or
script that reads the file (`python3`, `perl`), `find -exec`, `xargs`,
`git show` of a revision, a recursive read of a parent directory, a hook
bypass, and `docker compose config` without `--services`, which prints
interpolated values. On a provider with its own read deny, that deny still
applies.

## Exceptions

The rule grants no bypass. An approved secret operation (R28 to R33) runs
through a registered script that never prints the value, or the user runs
the command.
