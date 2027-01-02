---
name: "request-codification-review"
description: "Use on the weekly cadence or when requested to audit recurring user instructions and session patterns, promoting verified patterns (min_recurrence_threshold >= 2) into deterministic zero-token code checks, merged skills, or canonical governance while pruning rules unused past 30 days. Do NOT use it to modify secrets, weaken security guardrails, or bypass approval boundaries."
metadata:
  title: "request-codification-review"
  version: "1.0.0"
  type: "governance/skill"
  status: "draft"
  owner: "@buenhyden"
  updated: "2027-01-02"
  function_id: "request-codification-review"
  scope: "governance"
  owner_agent: "rules-engineer"
---

# request-codification-review

## Trigger

### When to Use

Explicit invocation on the configured `weekly` cadence
(`.agents/config/workspace-profile.yaml` `periodic_request_codification`) or
when the owner requests codifying recurring workflow corrections into durable
repository guardrails. Read [cadence-policy.md](./references/cadence-policy.md)
before promoting or pruning any rule.

### When Not to Use

Do not use this skill to bypass approval boundaries, alter secret-handling
rules, or add speculative rules from a single one-off instruction.

## Procedure

### Steps

1. Read `.agents/config/workspace-profile.yaml` and
   [cadence-policy.md](./references/cadence-policy.md) to confirm
   `cadence: weekly`, `min_recurrence_threshold: 2`, and
   `stale_rule_prune_days: 30`.
2. Inspect `.workspace-sessions/` briefs (`RB-*.md`) and reviewed session
   analysis candidates to identify instructions repeated at least twice.
3. Apply the zero-token-code-first hierarchy:
   - Deterministic script/hook/validator check first (`verify-fast.sh`, `tool_payload.py`, `anti_tamper.py`).
   - Merge into an existing similar skill or governance policy before creating a new skill.
   - Prune or flag stale rules unused for more than `30` days.
4. Run regression checks against `.agents/evaluations/golden-dataset.json` and
   `bash scripts/validation/verify-fast.sh --changed` before proposing the PR.

#### Gates

- Only patterns observed at least `min_recurrence_threshold` (`2`) times are promoted.
- Every promoted or pruned rule passes deterministic regression checks with zero drift.

#### Inputs

- `.agents/config/workspace-profile.yaml`
- [cadence-policy.md](./references/cadence-policy.md)
- `.agents/evaluations/golden-dataset.json`

### Failure Handling

Stop if a candidate conflicts with a canonical governance owner or weakens a
hard-deny guardrail. Report the conflict to `@buenhyden`.

## Outputs

### Artifacts

- Weekly codification review summary listing promoted code checks, merged skill updates, and pruned stale rules.

### Handoff

- [Rules engineer](../../roles/rules-engineer.md)
- [Autonomy and codification policy](../../governance/autonomy-and-codification.md)

## Verification

### Checks

- `python3 scripts/validation/check-agent-governance-contract.py`
- `bash scripts/validation/verify-fast.sh --changed`

### Limits

This skill verifies static repository contracts and deterministic eval fixtures;
human owner sign-off remains required for protected-surface policy changes.
