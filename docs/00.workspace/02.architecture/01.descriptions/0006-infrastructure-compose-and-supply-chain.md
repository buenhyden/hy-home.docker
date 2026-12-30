---
title: "Workspace Infrastructure, Compose Overlay and Supply-Chain Architecture"
version: "0.1.2"
type: "governance/workspace-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-30"
artifact_id: "WS-AD-0006"
created: "2026-12-30"
---

# Workspace Infrastructure, Compose Overlay and Supply-Chain Architecture

## 이해관계자와 관심사

This workspace manages a 13-tier Docker Compose infrastructure stack (`infra/`),
isolated experiment environments (`labs/`), and supply-chain verification
contracts. Stakeholders need a single durable workspace-level map of how root
composition, profile vocabularies, overlays, hardening baselines, secret-file
contracts, and image/supply-chain controls fit together—distinct from per-tier
product operations (`docs/05.operations/`) and temporary design records
(`docs/02.architecture/`).

- **Operator (`@buenhyden`)**: requires clear separation between HOME operating
  services and LAB experiments, reproducible Compose rendering, no plaintext
  secrets in configs, and explicit target approval before any live start or
  recreate.
- **Security Reviewer**: requires digest-pinned images, offline Cosign/SBOM/
  vulnerability policy verification, per-flow segmented networks, and container
  hardening assertions.
- **Infrastructure Maintainer**: requires deterministic static validation,
  drift detection against `infra/tech-stack.versions.json`, and bounded
  local-isolated readiness rehearsals without starting the full stack.

## 제어 평면 및 시스템 경계

Inside the workspace infrastructure control plane are root
[`docker-compose.yml`](../../../../docker-compose.yml), the 13 tier folders
(`infra/01-gateway` through `infra/13-experience`), shared optimization and
exception declarations (`infra/common-optimizations.yml`,
`infra/common-optimizations.exceptions.json`, `infra/compose-overlays.json`,
`infra/image-tag-policy.exceptions.json`, `infra/secret-file-support.json`),
supply-chain policy and offline trust files (`infra/supply-chain.*.json`,
`infra/supply-chain.network-approvals.md`), the derived version projection
`infra/tech-stack.versions.json`, the independent experiment topologies under
`labs/`, and the static/readiness validation scripts under `scripts/validation/`,
`scripts/hardening/`, `scripts/security/`, and `scripts/operations/`.

Outside the control plane are live HOME containers and persistent volumes,
operator-managed secret values under `secrets/` and `.env`, remote registries,
and external hosts (such as Server B GPU inference). Per-service operating
procedures remain owned by Stage 05 Guides, Policies, and Runbooks.

**Diagram — Workspace Infrastructure, Overlay and Supply-Chain Control Plane**

- **Scope**: Root Compose composition, 13 `infra/` tiers, profile vocabulary,
  declared overlays, LAB isolation boundary, and static/supply-chain/readiness
  verification lanes.
- **Audience**: Operators, infrastructure maintainers, and security reviewers.
- **Legend**: Boxes denote declarative manifests, topologies, or verification
  controllers; arrows denote composition, projection, or validation flows.

```mermaid
flowchart LR
  RootCompose["docker-compose.yml (Root Entry)"]
  Tiers["infra/01-gateway .. 13-experience (13 Tiers)"]
  Shared["common-optimizations.yml & compose-overlays.json"]
  Vocab["POL-0078 Profile Vocabulary"]
  Labs["labs/* (Isolated LAB Topologies)"]
  PinProj["infra/tech-stack.versions.json (Derived Pin Projection)"]
  StaticVal["validate-docker-compose.sh & check-all-hardening.sh"]
  SupplyVal["check-supply-chain-policy.py & verify-sample-service-supply-chain.sh"]
  Readiness["check-compose-core-readiness.sh & rehearse-sample-service-delivery.sh"]

  RootCompose -->|"includes"| Tiers
  Shared -->|"shared defaults & declared overlays"| Tiers
  Vocab -->|"allowed profile selections"| StaticVal
  Tiers -->|"digest pins"| PinProj
  Tiers -->|"compose & hardening checks"| StaticVal
  Tiers -->|"supply-chain policy check"| SupplyVal
  Labs -->|"independent LAB validation"| StaticVal
  Tiers -.->|"explicit local-isolated synthetic lane"| Readiness
```

## 구성 요소와 인터페이스

### Building Blocks

| Component | Responsibility |
| --- | --- |
| [`docker-compose.yml`](../../../../docker-compose.yml) and `infra/01-gateway`..`13-experience` | Declarative service definitions organized into 13 capability tiers (`01-gateway`, `02-auth`, `03-security`, `04-data`, `05-messaging`, `06-observability`, `07-workflow`, `08-ai`, `09-platform-ops`, `10-communication`, `11-quality`, `12-analytics`, `13-experience`) with digest-pinned container images |
| [`infra/common-optimizations.yml`](../../../../infra/common-optimizations.yml), [`infra/compose-overlays.json`](../../../../infra/compose-overlays.json), and `infra/*.exceptions.json` | Shared resource/hardening defaults, registered Compose overlays (bound to base file, purpose, and owner runbook), image-tag exceptions, and `secret-file-support.json` declarations |
| [`infra/tech-stack.versions.json`](../../../../infra/tech-stack.versions.json) and [`scripts/operations/sync-tech-stack-versions.sh`](../../../../scripts/operations/sync-tech-stack-versions.sh) | Machine-readable projection of exact image/runtime pins owned by Compose and Dockerfiles; verified for drift by `leaf.local-tech-stack-version-drift` |
| `infra/supply-chain.*.json`, [`infra/supply-chain.network-approvals.md`](../../../../infra/supply-chain.network-approvals.md), and [`scripts/validation/check-supply-chain-policy.py`](../../../../scripts/validation/check-supply-chain-policy.py) | Offline Cosign trusted root/signing config, pinned supply-chain tool images, vulnerability exceptions, sample-service policy, and deterministic CI supply-chain gate |
| [`scripts/validation/validate-docker-compose.sh`](../../../../scripts/validation/validate-docker-compose.sh) and [`scripts/validation/compose_controls.py`](../../../../scripts/validation/compose_controls.py) | Preflight checks (`.env`, required secret/cert paths, directories, networks without mutating runtime), parallel single-pass profile rendering and port-collision validation, and effective root/LAB service-control checks against `infra/common-optimizations.exceptions.json` for `check-template-security-baseline.sh` |
| [`scripts/hardening/check-all-hardening.sh`](../../../../scripts/hardening/check-all-hardening.sh) | Static security and hardening gate across every tier (`leaf.infrastructure-hardening`) |
| `labs/*` and [`scripts/operations/lab.py`](../../../../scripts/operations/lab.py) | Independent experiment topologies outside the root HOME stack with per-LAB entrypoints, secrets, and promotion contracts (`RUN-0107`) |
| [`scripts/operations/check-compose-core-readiness.sh`](../../../../scripts/operations/check-compose-core-readiness.sh), [`scripts/security/verify-sample-service-supply-chain.sh`](../../../../scripts/security/verify-sample-service-supply-chain.sh), [`scripts/operations/rehearse-sample-service-delivery.sh`](../../../../scripts/operations/rehearse-sample-service-delivery.sh) | Explicitly invoked local-isolated readiness, digest-bound supply-chain, and canary/rollback rehearsal lanes using synthetic inputs and task-owned Compose projects |

**Diagram — Firecrawl API Image Pipeline**

- **Scope**: how a representative multi-stage build moves only its results into
  the runtime image. Package installation inside a stage is left out.
- **Audience**: maintainers of the locally built images.
- **Legend**: in the figure. The Go toolchain, Rust and the compilers stay in
  the build stages.
- **Source**: [api.Dockerfile](../../../../infra/08-ai/firecrawl/api.Dockerfile).

<!-- DIAGRAM:START id="firecrawl-api-image-pipeline" type="architecture" sources="infra/08-ai/firecrawl/api.Dockerfile infra/08-ai/firecrawl/docker-compose.yml"
mermaid:
flowchart LR
  repo["Firecrawl repository<br/>pinned commit"]
  source["source stage<br/>patched tree"]
  gobuild["go-build stage<br/>Go toolchain"]
  build["build stage<br/>Rust, compilers, pnpm"]
  base["base stage<br/>node slim, pnpm"]
  runtime["runtime stage<br/>node slim, USER node"]
  api["firecrawl-api container"]
  repo ==>|"ADD"| source
  source ==>|"COPY go-html-to-md"| gobuild
  source ==>|"COPY apps/api"| build
  base -.->|"FROM"| build
  base -.->|"FROM"| runtime
  gobuild ==>|"COPY shared library"| runtime
  build ==>|"COPY dist, node_modules, native, BUILD_SHA"| runtime
  runtime ==>|"run"| api
-->
![Firecrawl API image pipeline: the source, go-build and build stages hand their results to the slim runtime stage](../../assets/diagrams/firecrawl-api-image-pipeline.svg)
<!-- DIAGRAM:END -->

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Profile vocabulary machine contract | [POL-0078](../../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md) | `validate-docker-compose.sh`, `compose_start.py`, `operations_catalog.py`, `lab.py` | [Document Relations](../../03.process/0001-document-relations.md#entry-point-for-documents-outside-docs) and [POL-0078](../../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md) | Unknown or contradictory profile selections fail validation closed |
| Overlay registration | [`infra/compose-overlays.json`](../../../../infra/compose-overlays.json) | Compose validators and maintenance window procedures | [POL-0006](../../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md) | Unregistered overlays or missing owner documentation fail contract checks |
| Runtime pin projection | Compose files and Dockerfiles via `sync-tech-stack-versions.sh` | `infra/tech-stack.versions.json` and metadata/drift checks | [Validation Routing](../../04.quality/0004-validation-routing.md#local-qaci-orchestration) | Drift between declared image pins and `tech-stack.versions.json` fails `leaf.local-tech-stack-version-drift` |
| Supply-chain policy gate | `infra/supply-chain.*.json` | [`check-supply-chain-policy.py`](../../../../scripts/validation/check-supply-chain-policy.py) and `verify-sample-service-supply-chain.sh` | [REQ-0016](../../../01.requirements/0016-operational-readiness-closure.md) | Digest mismatch, tampering, floating tags, or expired exceptions yield failure exit |
| Operations catalog mapping | `docs/05.operations/` (`01.guides`, `02.policies`, `03.runbooks`, `04.incidents`) | [`check-operations-catalog.py`](../../../../scripts/validation/check-operations-catalog.py) and operators | [WS-ADR-0008](../02.decisions/0008-operations-role-and-domain-folders.md) | Retired catalog paths or broken role/domain pairs fail `leaf.operations-catalog` |

## 실행·수명주기 관점

### Runtime View

1. **Authoring & static validation**: changes under `infra/` or
   `docker-compose.yml` run `validate-docker-compose.sh` (all declared profile
   selections in parallel with port-collision detection),
   `check-all-hardening.sh`, `check-supply-chain-policy.py`, and
   `leaf.local-tech-stack-version-drift`. Pure digest-pinned image updates take
   the narrow `image_pin_route` in `ci_gate_runner.py` while keeping all four
   safety checks active.
2. **Local-isolated readiness lanes**: when explicitly selected, readiness,
   sample-service supply-chain, and canary/rollback rehearsal scripts start a
   bounded synthetic service set under a unique task-owned project identity,
   verify health or digest integrity, record a redacted summary in the active
   Task, and tear down only task-owned resources.
3. **HOME operation and LAB experiments**: live starts or recreates run only
   for an owner-named target through admission-gated `compose-start.py` or
   `lab.py` and the owning Stage 05 Runbook.

### Deployment View

- **HOME context**: root `docker-compose.yml` composing selected `infra/` tiers
  against host `.env`, `secrets/`, and segmented per-flow Docker networks;
  operating boundaries are owned by [System Operations Guide](../../../05.operations/01.guides/01.common/0099-system-operations.md)
  and [POL-0078](../../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md).
- **LAB context**: isolated directories under `labs/` with independent Compose
  files, synthetic or LAB-scoped credentials, and explicit promotion criteria
  ([RUN-0107](../../../05.operations/03.runbooks/15.labs/0107-lab-promotion.md)).

### Failure and Recovery

- Static Compose, hardening, or supply-chain check failures block candidate
  merge without touching live services; remediation reverts or fixes the
  tracked manifest.
- Local-isolated lane failures preserve diagnostics in ignored temporary
  storage and tear down only resources matching the task-owned project label;
  cleanup failures return a nonzero exit rather than succeeding.
- Live HOME runtime failures follow the owning Stage 05 Runbook (such as
  [RUN-0099](../../../05.operations/03.runbooks/01.common/0099-system-operations.md),
  [RUN-0021](../../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md),
  or [RUN-0085](../../../05.operations/03.runbooks/04.security-and-secrets/0085-openbao.md))
  and `compose-start.py recover` ([WS-AD-0005](0005-managed-execution-and-parallel-dispatch.md)).

## 품질 속성 및 제약

### Constraints

- Never commit plaintext credentials or copy operating secret values into
  checkouts, fixtures, LABs, or Task evidence.
- Never start the full root stack to gather readiness evidence; never treat
  Compose render or static hardening as proof of live health, backup, or
  restore (`WS-QUA-0002` R39).
- Per-tier product architecture descriptions under `docs/02.architecture/` are
  temporary development artifacts; durable operating facts live in Stage 05 and
  tracked `infra/` declarations (`WS-ADR-0007`, `WS-PRJ-0002` R37).

### Quality Attributes

- **Reproducibility**: exact image digest pins (`@sha256:...`), offline
  supply-chain roots, and deterministic local fixtures yield identical offline
  CI verdicts.
- **Isolation**: segmented per-flow networks, separate LAB topologies, and
  task-owned synthetic rehearsal projects prevent cross-environment impact.
- **Auditability**: every exception (common optimizations, image tags,
  vulnerabilities, overlays) is tracked in a dedicated machine-checked file
  under `infra/`.

### Risks

- Static hardening and Compose render pass even when host prerequisites,
  external networks, secrets, or live container health are degraded.
- Updating a Compose image pin through Renovate or manual PRs does not recreate
  the running HOME container; runtime drift persists until an owner-approved
  recreate executes.
- Local-isolated readiness lanes are not run in hosted CI and require explicit
  local execution on an authorized host.

### Trade-offs

- Separating workspace-level infrastructure architecture (`WS-AD-0006`) from
  per-service Stage 05 operations documents keeps the workspace map concise and
  durable, while requiring readers who need service-specific commands or SLAs
  to follow links into `docs/05.operations/`.
- Restricting `image_pin_route` to pure digest-pinned `image:` hunk pairs
  preserves safety while speeding up routine Renovate image PRs, at the cost of
  falling back to broad suites whenever surrounding Compose lines change.

## Related Documents

### Decisions

- [WS-ADR-0007 Summarize-and-Delete Retirement](../02.decisions/0007-summarize-and-delete-retirement.md)
- [WS-ADR-0008 Operations Documents in Role and Domain Folders](../02.decisions/0008-operations-role-and-domain-folders.md)
- [WS-ADR-0009 Numbered Classification Folders and Workspace Ownership](../02.decisions/0009-numbered-folders-and-workspace-ownership.md)

### Requirement Mapping

- [REQ-0014 Compose Network Segmentation](../../../01.requirements/0014-standardize-infra-net.md)
- [REQ-0016 Operational Readiness Closure](../../../01.requirements/0016-operational-readiness-closure.md)
- [REQ-0018 Home and Development Host Requirements](../../../01.requirements/0018-home-development-host.md)

### Currentness and Lineage

- [WS-AD-0003 CI/CD and Quality Gate Orchestration](0003-ci-cd-and-quality-gate-orchestration.md)
- [WS-AD-0005 Managed Task Execution, Dispatch and Host Admission](0005-managed-execution-and-parallel-dispatch.md)
- [WS-AD-0007 Implemented Docker Platform Architecture](0007-implemented-docker-platform-architecture.md)
- [Environment Onboarding](../../05.environment/0001-onboarding.md)
- [Validation Routing](../../04.quality/0004-validation-routing.md)
- [Infrastructure README](../../../../infra/README.md)
- [System Operations Guide](../../../05.operations/01.guides/01.common/0099-system-operations.md)
- [POL-0006 Infrastructure Optimization Governance](../../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md)
- [POL-0078 Compose Profile Vocabulary](../../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md)
- [POL-0086 Dependency Version Management](../../../05.operations/02.policies/10.platform-and-backup/0086-dependency-version-management.md)
- [Service Interface Network Policy](../../../05.operations/02.policies/02.gateway-and-networking/0111-service-interface-network.md)

### Evolution

- New infrastructure tiers, overlays, or supply-chain exception surfaces enter
  with explicit `infra/` registry declarations, Stage 05 operating owners, and
  deterministic static contract coverage.
