# Periodic Request-to-Governance Codification Policy

- **Cadence**: `weekly` (confirmed in `.agents/config/workspace-profile.yaml`).
- **Minimum Recurrence Threshold**: `2` independent requests or repeated review findings before promoting to a durable rule or skill.
- **Zero-Token Code First**: Prefer deterministic code checks (`scripts/validation/verify-fast.sh`, `PreToolUse` hooks, unit tests) over prompt prose whenever enforceable mechanically.
- **Skill Consolidation**: Merge overlapping procedures into an existing skill instead of creating duplicate skills.
- **Stale Rule Pruning**: Review and retire unused rules or ad-hoc heuristics after `30` days (`stale_rule_prune_days: 30`).
- **Regression Gate**: Validate every promotion or prune against `.agents/evaluations/golden-dataset.json` and `scripts/lib/harness/anti_tamper.py`.
