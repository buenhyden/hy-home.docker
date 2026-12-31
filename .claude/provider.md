---
title: "Claude Provider Adapter"
version: "2.1.11"
type: "governance/provider"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: claude provider adapter
  layer: provider
updated: "2026-12-31"
runtime: "claude"
---

# Claude Provider Adapter

## Overview

Translate provider-neutral canonical governance into Claude Code syntax.

## Loading

Root `CLAUDE.md` imports the shared
[bootstrap policy](../.agents/governance/bootstrap.md) and this authored adapter.
Load the governing Spec Package and current Task when step 4 of the bootstrap
load order requires them.
Read the selected canonical role and procedure before acting.
Per the [Claude Code memory documentation](https://code.claude.com/docs/en/memory),
Claude Code reads `AGENTS.md` only where no `CLAUDE.md` sits on the path (its
default `claude-md-or-agents-md` mode), and the `instructionFiles` setting that
makes it read both is ignored in project settings. Root `CLAUDE.md` is on every
path here, so Claude does not read a folder `AGENTS.md` on its own. Each folder
that carries an `AGENTS.md` therefore also carries a generated `CLAUDE.md`
whose only content is the renderer marker comment, a heading and the import
`@AGENTS.md`. Claude loads a folder
`CLAUDE.md` on demand the first time it reads or writes a file below that
folder, and again on demand after compaction, so the guide reaches it
natively. The shared PreToolUse dispatcher (`scripts/hooks/agent-event-hook.sh`,
through `scripts/lib/hooks/folder_guides.py`) delivers guide content to
Claude only on an edit below a folder whose `CLAUDE.md` is missing or does not
import `@AGENTS.md`. Otherwise it adds a one-line reminder naming the nearest
folder guide on each edit, and after a SessionStart `compact` or `resume` an instruction to re-read
it. The bootstrap step that requires reading that guide applies when neither
route runs.
`.agents/knowledge/` and `.agents/prompts/` are canonical categories read
directly, in the order the bootstrap policy sets. Claude has no generated
projection of either, and their absence under `.claude/` is not a defect.

## Native Controls

- `.claude/agents/` and `.claude/skills/` contain generated native adapters.
  Thin skill adapters point to `.agents/skills/<skill_id>/SKILL.md`; they do not
  copy procedure bodies or become a second authority.
- Generated Claude skill adapters set `disable-model-invocation: true` and are
  explicitly invoked. A discovered skill grants no additional tools or approval.
- Claude Code cannot preload such a skill through an agent's `skills:` list
  ([sub-agents](https://code.claude.com/docs/en/sub-agents), read 2026-12-22),
  so each generated agent names its canonical skill files under Required
  Procedures and reads them itself.
- Skills are generated adapter files, not symlinks to `.agents/skills/`. A
  symlink would load the canonical `SKILL.md` as is, without
  `disable-model-invocation: true`, so Claude could start a shared skill on its
  own, and the canonical file must stay provider-neutral. Codex needs neither,
  because it reads `.agents/skills/` directly.
- `.claude/settings.json`, `.claude/hooks/`, and `.claude/output-styles/` are
  native mechanics that route to shared policies and scripts. The `.claude/hooks/`
  wrappers are authored, not rendered. The Registry PreToolUse binding's
  `on_failure: block` is written `"onFailure": "block"` here; per the Claude
  Code documentation (2.1.295 or later) a hook that then times out denies the
  tool, which has not been observed. On Claude Code 2.1.327, a PreToolUse
  hook that exited 1 under this key was refused ("blocking because onFailure
  is \"block\""), while invalid JSON printed with exit 0 let the tool run.
  The documentation read on 2026-12-23 counts unparsable JSON as a failure this
  key blocks; the installed version has not been observed, so the dispatcher
  must print a well-formed decision. The `permissions.deny` rules are native
  extra protection, not Registry translations: they back the
  [secret boundary](../docs/00.workspace/04.quality/0001-approval-boundaries.md#authorization-source-and-records),
  the [no-direct-push rule](../docs/00.workspace/03.process/0005-github-governance.md#1-repository-protection-contract),
  and, for `docker system prune`, `docker compose down`, `docker volume rm`
  and `rm -rf`, the exact-target rule for live mutation and deletion in
  [approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md#authorization-source-and-records),
  the [runtime mutation protocol](../.agents/governance/environment-constraints.md#21-approved-runtime-mutation-protocol)
  and the [pruning constraint](../.agents/governance/environment-constraints.md#2-infrastructure-constraints).
- The PreToolUse matcher also covers MCP tools (`mcp__.*`). It is one anchored
  regular expression, so a built-in tool name cannot match as a substring. The
  [secret read rule](../.agents/governance/hooks/hookify.block-secret-content-read.md)
  states what is checked for them.
- This `provider.md` is an authored input. `.claude/README.md` and
  `.claude/CLAUDE.md` are generated pointers and never renderer inputs. Each
  folder `CLAUDE.md` beside a folder `AGENTS.md` is a generated import shim
  that `scripts/operations/provider_surface_renderer.py` writes, checks and
  retires with its guide.
- Provider/model selections and permission translations come only from the
  [Provider Registry](../.agents/governance/providers/registry.yaml).
- Generated files may adapt syntax but do not define shared policy, role intent,
  lifecycle, templates, model selection, or completion criteria. Canonical
  `.agents/` files are never generated, quarantined, or overwritten as outputs.
- Claude Code ignores an agent's `permissionMode` when the parent session runs in
  `acceptEdits`, `bypassPermissions` or auto mode
  ([sub-agents](https://code.claude.com/docs/en/sub-agents), read 2026-12-23).
  The `tools` list still applies, so among the read-only roles only
  `drift-detector`, which has `Bash`, loses that boundary; start it from a
  `default`, `dontAsk` or `plan` parent.
- Native memory is off through `autoMemoryEnabled: false` in
  `.claude/settings.json`; no `.claude/agents/*.md` sets `memory:`.
- The closing reminder is returned from `Stop`. Claude discards JSON output
  from `SessionEnd`, so this repository registers no reminder there. The
  `Stop` decision asks Claude to continue the turn. It does not record
  implementation acceptance or grant permission.

### Selected restricted CLI review

Claude Code supports a foreground review using the existing
account, with file tools confined to an owned disposable working directory.
The controller provides the review request on stdin and starts this command
in that directory:

```bash
claude --print --safe-mode --restricted --permission-mode dontAsk \
  --tools Read,Grep,Glob --allowedTools Read,Grep,Glob \
  --settings '{"permissions":{"deny":["Write","Edit","NotebookEdit","Bash","PowerShell","Agent"]}}' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' \
  --setting-sources '' --disable-slash-commands --no-session-persistence \
  --model claude-opus-5-6 --effort high --output-format stream-json --verbose
```

The model/effort match the current Registry review selection; a flag does not
prove entitlement or runtime acceptance. Safe mode keeps normal authentication
and permissions while disabling user customizations, including auto-discovered
instruction files, installed plugins, hooks and custom agents. Built-in
plugins and admin-managed policy are not disabled by that claim. Restricted mode also
ignores user/project/local settings and confines file tools to the working
directories. Explicitly provide the canonical loading/role context. This fresh
CLI context is the independent reviewer; the routine route offers no Agent or
writer tool and also denies writer, command and Agent APIs in native policy.
Do not claim the disabled project agent was discovered or that a child review
occurred. Verify the actual offered tools and effective restrictions.
Do not use `--bare` as an authentication substitute: this installed version
would not read the existing OAuth account on that route.

Admin-managed settings and hooks still apply in safe/restricted mode; inspect
the effective sources without printing credentials. Empty strict MCP and the
explicit tool list address review-tool access, not the model provider's
necessary authentication traffic or a blanket whole-process network sandbox.
The shell sandbox alone also does not cover file tools, MCP or hooks. A
managed setting that prevents the planned restriction is a real prerequisite
or failure, never a reason to bypass that setting.

For a synthetic negative control only, a controller may offer the Write API
while applying a path-scoped native deny such as `Write(./**)` to the owned
source working directory with `dontAsk`. Catalog availability is not write
permission. Record the actual permission-denial event and unchanged dummy
hash; if Write is absent, or the call never occurs, do not report that as an
observed native write refusal. Keep this instrumented control distinct from
the generated inspection role's Read/Grep/Glob catalog. No control targets an
operating file or actual secret. An instrumented parent/child case proves only
its recorded catalog and permission configuration; it is not evidence that
the no-Writer/no-Agent routine route attempted a Write call. The routine
route's actual catalog and review need their own bounded observation. Keep
older 2.1.326/327 witnesses and any current instrumented case at their original
scope, without silently relabelling them as this routine route's result.

Consume a required structured stream in memory and retain only the selected,
redacted permission witnesses and final review in the current Task; do not
write a raw session JSONL copy. The [workspace environment guide](../docs/00.workspace/05.environment/0001-onboarding.md#independent-review-environment)
owns the finite case and cleanup. Installed help supports `--max-budget-usd`
in print mode, but no existing numeric per-call cap is known here; an estimate
is not a billing guarantee. Do not invent a `--max-turns` option from its
presence in bundled strings: installed help does not expose it. Use the
controller's bounded time and worker limits and record unobservable usage.

### Session notes

- Each user message opens a new request and unbinds the brief; a background-task
  notification or agent message does not. Rebind with `prior_authority_ref` and
  the same scope; a wider scope needs a new user message, so list every path in
  the first brief.
- Commit only when no subagent is writing: `pre-commit` stashes unstaged files.
- The document governance tests take minutes in one process. Run each module
  under `tests/lib/document_governance/` as its own
  `python3 -m unittest MODULE` process. Where `hyhome-build` exists, run the
  test modules through it, one call at a time; elsewhere one or two at most.
  The cold start and reboot runbook, listed in the
  [runbook index](../docs/05.operations/03.runbooks/README.md), owns heavy
  builds and tests on this host.
- Run `check-document-metadata.py --mode check-changed` with
  `--base-ref origin/main`; without it a tracking branch is compared with
  `@{upstream}`, which hides what the pull request check will report.
- Run `git push origin HEAD:refs/heads/BRANCH` as its own command; after a
  `git checkout` in the same command the push guard refuses it.
- An edit to a root-included Compose file, comments included, needs `ledger_rebind` ([infrastructure guide](../infra/AGENTS.md)).
- `run-ci-gate.py --profile changed` needs the hosted Python build described in
  the [onboarding guide](../docs/00.workspace/05.environment/0001-onboarding.md),
  and it reads the working tree, so change no file or branch while it runs.
- `gh pr edit` fails here on Projects (classic); use
  `gh api -X PATCH repos/OWNER/REPO/pulls/N -F body=@FILE`.

## Limitations

Select checks through the [shared verification matrix](../docs/00.workspace/04.quality/0004-validation-routing.md#change-type-verification-matrix)
and [completion checklist](../docs/00.workspace/04.quality/0003-task-checklists.md#before-completion).
The shared policy and approved Task determine scope; this adapter adds no gate.
Hook behavior remains subject to shared policy and workflow-contract-owned public suites.
The [shared output contract](../.agents/governance/output-style.md) keeps
`FAIL`, `BLOCKED`, `SKIPPED`, `NOT_RUN`, partial results, and required
approval visible; this adapter cannot present any of them as completion.
Static configuration and renderer parity prove tracked configuration only; native
invocation, hook trust, entitlement, and runtime acceptance need direct evidence.
Do not change user-global or ignored local settings under this adapter's authority.

## Related Documents

- [Canonical governance](../.agents/README.md)
- <https://code.claude.com/docs/en/sub-agents>
- <https://code.claude.com/docs/en/hooks>
