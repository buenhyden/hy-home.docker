---
title: "CI/CD and Quality Gate Orchestration Architecture"
version: "0.1.4"
type: "governance/workspace-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
artifact_id: "WS-AD-0003"
created: "2026-12-30"
---

# CI/CD and Quality Gate Orchestration Architecture

## 이해관계자와 관심사

Maintainers, reviewers, and AI agents need one deterministic verification graph
that runs the same contract locally and on GitHub-hosted runners without
duplicating checks, drifting between workflow YAML and local runners, or
overstating local runs as hosted acceptance.

- **Maintainer (`@buenhyden`)**: requires strict `main` protection, pinned
  third-party Actions, reproducible toolchains, and a single manual release
  producer.
- **Reviewer**: requires exact input identity (base, head, merge commit,
  selected leaves, and prerequisites) and transparent separation between local
  feedback, hosted `candidate-quality`, and post-merge `main-security`.
- **AI Agent**: requires change-impact selection (`--profile changed --explain`)
  so documentation edits do not trigger heavy infrastructure or Node suites,
  while unknown paths fail closed.

## 제어 평면 및 시스템 경계

Inside the control plane are the typed workflow contract
[`.github/workflow-contract.yml`](../../../../.github/workflow-contract.yml),
six GitHub Actions workflows under `.github/workflows/`, the shared gate
orchestrator and adapters under `scripts/validation/` and `scripts/lib/gate/`,
the isolated style controller `scripts/validation/run-ci-precommit.sh`, and the
local Git hooks (`pre-commit`, `commit-msg`, `pre-push`).

Outside the control plane are GitHub server-side rulesets and branch protection
(recorded as target settings and dated read-backs in
[`.github/rulesets/main-protection.md`](../../../../.github/rulesets/main-protection.md)),
external security integrations (such as CodeQL/Dependabot alerts), self-hosted
Renovate execution, and remote deployment environments (no deployment workflow
is registered).

## 구성 요소와 인터페이스

### Building Blocks

| Component | Responsibility |
| --- | --- |
| [`.github/workflow-contract.yml`](../../../../.github/workflow-contract.yml) | Single typed source for workflow job identities, six public suites (`agent-governance`, `document-contract`, `document-graph`, `document-lifecycle`, `operations`, `repository-integrity`), leaf `rule_owner` bindings, changed-path rules, image-pin fast route, and pinned Action provenance |
| [`scripts/validation/run-ci-gate.py`](../../../../scripts/validation/run-ci-gate.py) and [`scripts/validation/ci_gate_runner.py`](../../../../scripts/validation/ci_gate_runner.py) | Public CLI (`--profile changed`, `--profile full`, `--explain`, `--local-only`) that enforces hosted-matching local toolchain parity, computes changed paths fail-closed, deduplicates canonical invocation identities, and dispatches read-only leaf batches |
| [`scripts/lib/gate/ci_gate_contract.py`](../../../../scripts/lib/gate/ci_gate_contract.py), [`ci_gate_adapters.py`](../../../../scripts/lib/gate/ci_gate_adapters.py), [`ci_gate_evidence.py`](../../../../scripts/lib/gate/ci_gate_evidence.py) | Contract schema checks (`HOSTED_UNIT_GATE_IDS`, `exclude_prefixes`, `image_pin_route`), admitted leaf execution adapters, and typed evidence store (`PASS`, `FAIL`, `ERROR`, `NOT_RUN`, `PENDING_DISPOSITION`) |
| [`scripts/lib/gate/github_workflow_contract.py`](../../../../scripts/lib/gate/github_workflow_contract.py) and [`scripts/validation/check-github-workflow-contract.py`](../../../../scripts/validation/check-github-workflow-contract.py) | Verifies workflow YAML against `.github/workflow-contract.yml`, rejects unregistered Actions or runtimes outside `node24`/`composite`, and rejects undeclared `merge_group` or PR trigger types |
| [`scripts/validation/run-ci-precommit.sh`](../../../../scripts/validation/run-ci-precommit.sh) | Isolated style controller (`--mode local-staged` and `--mode pr-merge`) that copies the target tree, prunes unmatched hooks, preserves source bytes, and fails on any rewrite or drift |
| [`.github/workflows/ci-quality.yml`](../../../../.github/workflows/ci-quality.yml) | Hosted CI workflow implementing `candidate-routing`, `candidate-core`, `candidate-documents`, required `candidate-quality`, and post-merge `main-security` |
| [`.github/workflows/publish-release.yml`](../../../../.github/workflows/publish-release.yml) and [`scripts/operations/release.py`](../../../../scripts/operations/release.py) | Sole `main`-only manual release producer using `scripts/lib/document_governance/semver.py` to publish immutable SemVer tags and draft assets |
| [`.github/workflows/nightly-security-and-integration.yml`](../../../../.github/workflows/nightly-security-and-integration.yml) and [`scripts/validation/check-expiry-windows.py`](../../../../scripts/validation/check-expiry-windows.py) | Non-gating nightly (03:00 KST) and `workflow_dispatch` lane running security exception expiry and Renovate parity checks, supply-chain regressions, offline `zizmor`, and throwaway `HYHOME_INTEGRATION=1` PostgreSQL `testcontainers` integration tests |
| Non-QA coordination workflows (`pr-labeler.yml`, `greetings.yml`, `stale.yml`) | Triage labels (`size/xs`..`size/xl`, review-surface labels), first-time contributor greetings, and stale thread handling; none owns candidate acceptance |

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Public gate CLI | [`run-ci-gate.py`](../../../../scripts/validation/run-ci-gate.py) | Developers, agents, and `ci-quality.yml` | [Validation Routing](../../04.quality/0004-validation-routing.md#local-qaci-orchestration) and [`.github/workflow-contract.yml`](../../../../.github/workflow-contract.yml) | Refuses mismatched Python interpreter or lock packages (`ci-gate-local-toolchain`) and unresolvable Git base (`local_lineage`) |
| Workflow-to-contract parity | [`.github/workflow-contract.yml`](../../../../.github/workflow-contract.yml) | [`check-github-workflow-contract.py`](../../../../scripts/validation/check-github-workflow-contract.py) | [GitHub Governance](../../03.process/0005-github-governance.md#4-github-actions-security-contract) | Fails on unpinned Actions, unsupported runtimes, missing `rule_owner`, or workflow/contract drift |
| Isolated style controller | [`run-ci-precommit.sh`](../../../../scripts/validation/run-ci-precommit.sh) | Local diagnosis (`--mode local-staged`) and PR `candidate-core` (`--mode pr-merge`) | [Validation Routing](../../04.quality/0004-validation-routing.md#execution-boundary) and [`.pre-commit-config.yaml`](../../../../.pre-commit-config.yaml) | Fails on copy mutation, source/index drift, missing pre-commit module, or signal cancellation |
| Commit and push hooks | `.cz.toml`, `.pre-commit-config.yaml`, [`pre-push-guard.sh`](../../../../scripts/hooks/pre-push-guard.sh) | Local `git commit` and `git push` | [Git Workflow](../../03.process/0004-git-workflow.md#1-commit-standards) | Blocks malformed commit subjects/bodies, secret/lint errors, and any direct update or deletion of `refs/heads/main` |
| Release producer | [`publish-release.yml`](../../../../.github/workflows/publish-release.yml) and [`release.py`](../../../../scripts/operations/release.py) | Maintainer manual `workflow_dispatch` on `main` | [Document Versioning](../../03.process/0002-document-versioning.md#version-objects) and [Release Runbook](../../../05.operations/03.runbooks/10.platform-and-backup/0009-release-management.md) | Refuses invalid SemVer, non-`main` target, or incomplete release assets |

## 실행·수명주기 관점

### Runtime View

1. **Local commit and push**: installed read-only `pre-commit` and `commit-msg`
   hooks check the staged index and message; `pre-push-guard.sh` rejects direct
   `main` updates without repeating candidate QA.
2. **PR candidate routing**: `pull_request` (`opened`, `synchronize`,
   `reopened`) starts `candidate-routing`, which captures the immutable event,
   merge SHA, two-parent merge topology, system Git, and Python interpreter
   before selecting suites and prerequisites.
3. **Sharded execution**: `candidate-core` runs `run-ci-precommit.sh --mode
   pr-merge` and selected code/infra/Node leaves; `candidate-documents`
   starts only when routing selects document leaves. Independent read-only
   leaves execute in bounded concurrent batches with serialized evidence writes.
4. **Aggregate verdict**: `candidate-quality` requires successful routing and
   every selected shard; it accepts a skipped `candidate-documents` shard only
   when routing explicitly selected zero document leaves.
5. **Post-merge, nightly, and release**: a push to `main` runs `main-security`
   (SARIF observation only, no candidate rerun); the scheduled
   `nightly-security-and-integration.yml` workflow checks exception expiry,
   Renovate parity, offline `zizmor`, and opt-in `testcontainers` integration
   tests without gating pull requests; manual `publish-release.yml` runs only
   on explicit owner dispatch. Compose regression suites are split across
   `leaf.compose-baseline-regressions`, `leaf.compose-opsflow-regressions`, and
   `leaf.compose-platform-runner-regressions` for parallel execution.

**Diagram — From a Pull Request to main**

- **Scope**: the hosted jobs of one pull request and what follows its merge. The
  local hooks and the coordination workflows are left out, and so is the direct
  line by which `candidate-quality` also requires `candidate-routing`.
- **Audience**: maintainers and reviewers.
- **Legend**: in the figure. The highlighted job is the only required result.

<!-- DIAGRAM:START id="candidate-gate-flow" type="process" sources=".github/workflows/ci-quality.yml .github/workflows/publish-release.yml scripts/manifest.yaml"
mermaid:
flowchart LR
  pr["Pull request<br/>merge commit"]
  routing["candidate-routing<br/>selects the checks"]
  core["candidate-core<br/>style, code, infra"]
  docs["candidate-documents<br/>document checks"]
  quality["candidate-quality<br/>required result"]
  main["main<br/>protected"]
  security["main-security<br/>observation only"]
  release["publish-release<br/>owner starts it"]
  pr ==> routing
  routing ==>|"plan"| core
  routing -.->|"if selected"| docs
  core ==>|"result"| quality
  docs -.->|"or skipped"| quality
  quality ==>|"merge"| main
  main ==>|"push"| security
  main -.->|"by hand"| release
-->
![Candidate gate flow: routing selects the checks, the candidate-quality judges the results of the core and document jobs, and a merge starts main-security](../03.diagrams/candidate-gate-flow.svg)
<!-- DIAGRAM:END -->

### Deployment View

All hosted jobs execute on GitHub-hosted `ubuntu-latest` runners with
least-privilege job-scoped `GITHUB_TOKEN` permissions and `uv` / `pre-commit` /
`npm` caches keyed by lockfiles and selected prerequisites. Local
runs use the developer checkout and require the hosted-matching Python build
(with memfd sealing) and `scripts/requirements-controller.lock`.

### Failure and Recovery

- Local toolchain mismatch (`ci-gate-local-toolchain`), unresolvable Git base,
  or unknown changed path fails closed without fabricating a pass.
- Superseded PR runs cancel on new pushes via PR-scoped concurrency while
  in-flight `main-security` runs are never cancelled by subsequent merges.
- A missing, failed, cancelled, or contradictory shard result fails
  `candidate-quality`. Recovery fixes the failing source, contract, or pin in a
  new commit and re-observes the new candidate SHA; required checks are never
  bypassed.

## 품질 속성 및 제약

### Constraints

- QA definition files (`.github/workflows/`, `.github/workflow-contract.yml`,
  `scripts/lib/gate/`, `ci_gate_runner.py`, `run-ci-gate.py`, QA dependency
  pins, `.pre-commit-config.yaml`) require explicit owner acceptance tied to a
  trusted base comparison (`WS-PRC-0005` §5.3).
- No workflow uses `pull_request_target`, `workflow_run`, or `merge_group`.
- Direct agent invocation of `pre-commit run` is prohibited; `ci_gate_adapters.py`
  refuses execution outside an admitted runner environment.

### Quality Attributes

- **Determinism**: one typed contract (`workflow-contract.yml`) drives both
  local and hosted selection, and every external Action is pinned to a full
  commit SHA.
- **Efficiency**: changed-path selection, narrow `exclude_prefixes`, the
  `image_pin_route` fast path, prerequisite-gated caches, and bounded parallel
  leaf batches avoid unnecessary work without dropping coverage.
- **Trust separation**: local checks, PR candidate shards, post-merge security
  audits, and remote branch protection read-backs remain separate evidence
  classes.

### Risks

- A candidate running its own modified workflow or gate controller cannot prove
  that QA definitions were unchanged or approved (`WS-PRC-0005` §5.3).
- Tracked ruleset documentation does not prove applied GitHub control-plane
  settings until authenticated read-back occurs.
- Local developer environments whose Python build lacks memfd sealing or whose
  venv drifts from `scripts/requirements-controller.lock` cannot execute the
  aggregate local runner.

### Trade-offs

- Enforcing strict local toolchain parity (`ci-gate-local-toolchain`) blocks
  local aggregate runs on mismatched Python builds, trading local convenience
  for assurance that a local runner verdict reproduces hosted CI behavior.
- Splitting `candidate-core` and `candidate-documents` adds a routing shard and
  aggregate job, trading minor workflow orchestration overhead for faster
  document-only PRs and narrower prerequisite installs.

## Related Documents

### Decisions

- [WS-ADR-0004 README Navigation and Document Language](../02.decisions/0004-readme-navigation-and-document-language.md)
- [WS-ADR-0009 Numbered Classification Folders and Workspace Ownership](../02.decisions/0009-numbered-folders-and-workspace-ownership.md)

### Requirement Mapping

- [REQ-0015 Agent Governance Standardization](../../../01.requirements/0015-agent-governance-standardization.md)
- [REQ-0016 Operational Readiness Closure](../../../01.requirements/0016-operational-readiness-closure.md)
- [REQ-0017 Document Retention and Retirement](../../../01.requirements/0017-document-retention-and-retirement.md)

### Currentness and Lineage

- [GitHub Governance Policy](../../03.process/0005-github-governance.md)
- [Git Workflow Governance](../../03.process/0004-git-workflow.md)
- [Agent Quality and Security Standards](../../04.quality/0002-quality-standards.md)
- [Validation Routing](../../04.quality/0004-validation-routing.md)
- [Approval Boundaries](../../04.quality/0001-approval-boundaries.md)

### Evolution

- New validators enter through `scripts/manifest.yaml` and
  `.github/workflow-contract.yml` with a resolving canonical `rule_owner` and
  consumer-closure tests (`test_ci_gate_contract`, `test_surface_ownership`).
