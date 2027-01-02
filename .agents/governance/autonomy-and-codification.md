---
title: "Autonomy, Routing, and Codification Policy"
version: "1.1.0"
type: "governance/policy"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: Autonomy, Routing, and Codification Policy
  layer: agent
updated: "2027-01-03"
---

# Autonomy, Routing, and Codification Policy

## Purpose and Scope

### Objective

Define the high-autonomy 3-class action boundary, 2027.01.01 4-tier model
routing with 2-strike escalation, 3-folder physical runtime layout, bounded
Stop self-healing loop, 4-axis budgets, and weekly request-to-governance
codification rules for `hy-home.docker`.

#### Authority

This policy supplements [bootstrap](bootstrap.md#authority-and-precedence) and
[approval boundaries](../../docs/00.workspace/04.quality/0001-approval-boundaries.md).
It does not grant runtime or secret authority beyond those canonical owners.

### Applies To

All supported providers (`.agents/`, `.claude/`, `.codex/`), root shims
(`AGENTS.md`, `CLAUDE.md`), local verification hooks, and autonomous worktree
delivery flows.

## Rules

### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| AUTONOMY-R1 | Always | Required: keep strictly 3 AI agent config directories (`.agents/`, `.claude/`, `.codex/`) and 2 instruction files (`AGENTS.md`, `CLAUDE.md`); fail closed (exit `2`) on `.agent/`, `.gemini/`, `.cursor/`, `.windsurf/`, `.workspace/`, top-level `docs/02.architecture/`, `GEMINI.md`, `AGENTS.override.md`, `CLAUDE.local.md`, and `CODEX.md` | `scripts/validation/verify-fast.sh`, `scripts/lib/hooks/tool_payload.py` | `tests/validation/test_verify_fast.py`, `tests/lib/hooks/test_tool_payload.py` |
| AUTONOMY-R2 | Routine branch development | Allowed (Auto-Allow): read-only discovery, isolated `.worktrees/` implementation, local checks, `commit`, `push` to feature branch, PR creation, review fixes, and guarded autonomous `merge` only when all four conditions pass: local `verify-fast.sh` PASS, independent evaluator `anti_tamper` PASS, remote CI PASS, and 0 merge conflicts | `scripts/lib/harness/anti_tamper.py`, `scripts/validation/verify-fast.sh` | `tests/lib/harness/test_harness_standards.py` |
| AUTONOMY-R3 | Production Compose mutations, external system state changes, or protected-surface policy relaxations | Required (Require Approval Hold): pause and obtain explicit owner approval with a concrete target | `docs/00.workspace/04.quality/0001-approval-boundaries.md` | Task evidence |
| AUTONOMY-R4 | Secrets/env value reads, destructive `rm -rf` outside `.workspace-tmp/`, `git push --force` or direct `main` push, DB `DROP`/`TRUNCATE`, bulk/untracked deletion, guardrail self-modification, or irreversible production mutations | Forbidden (Hard Deny): unconditionally block | `PreToolUse` hook rules | `tests/lib/hooks/` |
| AUTONOMY-R5 | Runtime workspace directories | Required: physically separate `.workspace-tmp/` (deleted including folder on Stop), `.workspace-memory/` (shared memory 9 targets), and `.workspace-sessions/{id}/briefs/RB-{seq}.md` (6 pillars, unlimited per-request clarification) | `scripts/harness/packs/posix-shell/clean-workspace-tmp.sh`, `scripts/lib/harness/workspace_scratch.py` | `tests/lib/harness/test_harness_standards.py` |
| AUTONOMY-R6 | Model selection and failure loops | Required: follow `.agents/config/harness-routing.json` 2027.01.01 4-tier routing (`Carbon`/`Neon`/`Helium`/`Hydrogen`, `Fable 5.2`/`Opus 5.6`/`Sonnet 5.6`/`Haiku 5.5`, `GPT-6.3 Astra`/`6.2 Sol`/`6.1 Terra`/`6 Luna`), run 0-token deterministic checks first, and escalate one tier after 2 consecutive identical failure hashes | `scripts/lib/harness/harness_profile.py` | `tests/lib/harness/test_harness_standards.py` |
| AUTONOMY-R7 | Stop verification and PostToolUse formatting | Required: bound Stop self-healing to at most 2 retries within 15s with identical-failure-hash halt and `stop_hook_active` guard; keep PostToolUse formatting opt-in (`HY_HOME_POST_TOOL_AUTO_FORMAT=1`) | `scripts/hooks/stop-verify-loop.py`, `scripts/hooks/post-tool-validate.sh` | `tests/lib/harness/test_harness_standards.py` |
| AUTONOMY-R8 | Execution budgets, concurrency, and observability | Required: cap parallel worktree agents at `max_parallel_agents: 4` with disjoint owned paths, enforce 4-axis budgets (`max_steps: 60`, `max_wall_time_sec: 1800`, `max_tokens: 500000`, `max_cost_usd: 10.0`), and emit redacted OTel JSONL spans | `scripts/lib/harness/otel_trace.py` | `tests/lib/harness/test_harness_standards.py` |
| AUTONOMY-R9 | Periodic request codification | Required: run `request-codification-review` on the `weekly` cadence configured in `.agents/config/workspace-profile.yaml` (`min_recurrence_threshold: 2`, `stale_rule_prune_days: 30`, 0-token code first, merge similar skills, regression eval check) | `scripts/lib/harness/eval_flywheel.py` | `tests/lib/harness/test_harness_standards.py` |
| AUTONOMY-R10 | AI Agent execution and verification | Required: enforce the 4-layer AI Agent Sandbox (scoped filesystem boundary, Secret-Blind environment and egress allowlist, on-demand `bwrap` Sandbox-as-a-Tool + native `.claude/settings.json`/`.codex/config.toml` sandbox config, and `sandbox:check` self-test in `verify-fast.sh`) | `scripts/lib/harness/sandbox_runner.py`, `scripts/validation/verify-fast.sh` | `tests/lib/harness/test_harness_standards.py` |
| AUTONOMY-R11 | Untrusted external inputs (`projects/crawl4ai/`, `infra/08-ai/firecrawl/`, `infra/07-workflow/n8n/` webhooks/crawls) | Required: apply Taint Isolation (`#15`) by routing untrusted external payloads through read-only exploration subagents with zero write, exec, push, or harness-mutation authority | `scripts/lib/harness/deep_guards.py` | `tests/lib/harness/test_harness_standards.py` |
| AUTONOMY-R12 | Shared harness synchronization, deep guards, and runtime recovery | Required: maintain `.agents/config/template-manifest.json` (`#19`), `.agents/config/public-contracts.json` (`#4`/`#9`), `.workspace-sessions/` canonical `git-common-dir` binding + PID/TTL lock crash recovery (`#13`/`#20`), `merge-queue.lock` + tracking trailers (`#16`), Stop `anti_tamper` checks (`#17`), and `hook_policy` fail-closed/fail-safe separation (`#22`) | `scripts/lib/harness/workspace_sessions.py`, `scripts/lib/harness/deep_guards.py`, `scripts/hooks/stop-verify-loop.py` | `tests/lib/harness/test_harness_standards.py` |

### Exceptions

No exception is granted here; protected operations follow [Approval boundaries](../../docs/00.workspace/04.quality/0001-approval-boundaries.md).

## Enforcement

### Mechanisms

- `scripts/validation/verify-fast.sh` and `scripts/lib/hooks/tool_payload.py` enforce `AUTONOMY-R1` and `AUTONOMY-R10`.
- `scripts/hooks/stop-verify-loop.py`, `scripts/harness/packs/posix-shell/verify-fast.sh`, `scripts/harness/packs/posix-shell/clean-workspace-tmp.sh`, `scripts/lib/harness/anti_tamper.py`, `scripts/lib/harness/otel_trace.py`, `scripts/lib/harness/eval_flywheel.py`, `scripts/lib/harness/harness_profile.py`, `scripts/lib/harness/workspace_scratch.py`, `scripts/lib/harness/sandbox_runner.py`, `scripts/lib/harness/workspace_sessions.py`, `scripts/lib/harness/deep_guards.py`, and `scripts/operations/worktree-bootstrap.sh` enforce `AUTONOMY-R2` and `AUTONOMY-R5` through `AUTONOMY-R12`, validated against `.agents/evaluations/golden-dataset.json`.

### Limits

- `AUTONOMY-R3` approval holds rely on explicit human authorization records in the governing Task or PR.

## Ownership

### Owner

`@buenhyden` approves changes; `rules-engineer` reviews them ([approval boundaries](../../docs/00.workspace/04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

### Review Triggers

Update when `Project-Template` HUB issues a new `schema_version` or when `.agents/config/workspace-profile.yaml` changes.
