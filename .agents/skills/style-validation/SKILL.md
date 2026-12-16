---
name: "style-validation"
description: "Use when changed authored files need scoped deterministic formatting, lint, syntax, and metadata checks while preserving generated ownership. Reach for it when someone says the files they just changed need a style or lint pass, asks which checks apply to a change, asks whether an all-files run is allowed, or wants to be sure a formatter has not rewritten a generated file. Do NOT use it to judge whether the code is correct, to review a design, or to decide whether a change should ship; those are review questions, not style ones."
metadata:
  title: "style-validation"
  version: "1.5.3"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-01"
  function_id: "style-validation"
  scope: "qa"
  owner_agent: "qa-engineer"
---

# style-validation

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

Changed authored files and their language/document style contracts must be identified; generated files remain owned by their generators.

### When Not to Use

The skill description states: "Do NOT use it to judge whether the code is correct, to review a design, or to decide whether a change should ship; those are review questions, not style ones."

## Procedure

### Steps

1. Run [`scripts/classify-changed-files.sh`](./scripts/classify-changed-files.sh)
   from any directory and read its buckets. Each path uses Bash `printf %q`
   escaping so control characters cannot create report lines; treat it as data,
   never as a command to evaluate. No arguments select staged files;
   `--base <ref>` selects `ref...HEAD`; `--help` and `-h` are standalone forms.
   The helper discovers its own repository and reads markers relative to that
   root. Invalid arguments, failed Git discovery and unreadable marker input
   return nonzero without a successful bucket report. Known unsafe paths and
   symlink components are rejected before marker reads; this does not claim
   race-proof reads while another writer replaces paths. Classification
   is mechanical, so it is fixed in that script rather than re-derived by
   whoever is looking; the `generated` bucket is the one that matters most,
   because a formatter that rewrites a generated file produces a diff its owner
   never made.
2. Run the smallest deterministic checks, apply approved formatter changes, and inspect all hook-managed fallout.
3. Record commands, results, skipped/CI-only checks, and any remaining style finding without masking semantic defects.

Use the observed installed hooks for an ordinary local commit. When
installed delivery is unconfirmed or diagnosis is needed, use
`scripts/validation/run-ci-precommit.sh --mode local-staged` on the reviewed
index. The controller derives check-only modes from staged shared configuration;
it does not install or replace Git hooks. Fix and restage defects explicitly,
then check the changed candidate again. The server PR route uses
`--mode pr-merge` on its separately authenticated input; local PASS is not its
acceptance. Quality policy owns build/deployment promotion boundaries.

The separately approved all-files authoring route is
`scripts/validation/run-agent-precommit-all-files.sh`. It is not a free
substitute. The [execution boundary](../../../docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary)
owns the conditions it carries, and those conditions decide whether an all-files
pass is available at all. Read them before reaching for it; the normal answer to
a scoped change is the scoped check, not the whole tree.

#### Gates

- Formatting is deterministic and generated ownership is preserved.
- Linting is scoped to relevant authored files and does not rely on blanket suppression.

#### Inputs

- Changed authored files and style contract.
- Existing formatters, linters, syntax checks, metadata validators, and exclusion rules.
- The [execution boundary](../../../docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary),
  which owns which of these may be run locally and on what scope.
- [`scripts/classify-changed-files.sh`](./scripts/classify-changed-files.sh),
  which this skill owns beside this file rather than at the repository root,
  for the bucket split the procedure above reads.

### Failure Handling

Stop on unexpected paths, formatter oscillation, or conflicting style authorities. Do not invoke `pre-commit run` directly, and do not delete content to satisfy lint.

## Outputs

### Artifacts

- Style-validation evidence and approved deterministic formatting changes.

### Handoff

Owning role, policies and related documents:

- [QA engineer](../../roles/qa-engineer.md)
- [Task checklists](../../../docs/00.workspace/04.quality/0003-task-checklists.md)
- [Quality standards](../../../docs/00.workspace/04.quality/0002-quality-standards.md)

## Verification

### Checks

- `.agents/skills/style-validation/scripts/classify-changed-files.sh` was run, and no file in its `generated` bucket was rewritten by a formatter.
- Record the installed hook outcome or the staged fallback outcome for
  the reviewed index.
- Skipped and CI-only checks are listed, and no lint finding was silenced by deleting content or by a blanket suppression.

### Limits

The local run does not prove skipped or CI-only checks; the skill lists them.
