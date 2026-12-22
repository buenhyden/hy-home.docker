---
name: "container-threat-modeling"
description: "Use when a container workload needs a read-only threat model of assets, trust boundaries, exploit paths, and owned mitigations. Do NOT use it to audit existing findings or secrets (security-audit), to change configuration, or to run an exploit."
metadata:
  title: "container-threat-modeling"
  version: "1.3.3"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-22"
  function_id: "container-threat-modeling"
  scope: "security"
  owner_agent: "security-auditor"
---

# container-threat-modeling

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

Workload boundaries, assets, actors, data flows, and deployment assumptions must be identified without reading secret payloads.

### When Not to Use

The skill description states: "Do NOT use it to audit existing findings or secrets (security-audit), to change configuration, or to run an exploit."

## Procedure

### Steps

1. Map assets and data flows across host, container, network, storage, secret, and control-plane boundaries.
2. Enumerate plausible spoofing, tampering, disclosure, denial, and privilege-escalation paths tied to tracked configuration.
3. Rank mitigations by exploitability and impact, assign an owner, and identify residual risk requiring approval.

#### Gates

- Every material asset and trust boundary is covered.
- Each accepted mitigation has a canonical implementation or policy owner.

#### Inputs

- Trust boundaries and workload definition.
- Compose/network/volume/secret metadata and exposed interfaces.

### Failure Handling

Record unknown boundaries and stop any claim of completeness when configuration or authority evidence is missing.

## Outputs

### Artifacts

- A container threat model with scoped threats, mitigations, owners, and residual risks.

### Handoff

Owning role, policies and related documents:

- [Security auditor](../../roles/security-auditor.md)
- [Security audit](../security-audit/SKILL.md)
- [Security scope](../../../docs/00.workspace/04.quality/0002-quality-standards.md)

## Verification

### Checks

- Every asset and trust boundary in scope has at least one threat row or an explicit none-found row.
- Every accepted mitigation names its canonical implementation or policy owner.
- Residual risk that needs approval is listed with its owner.

### Limits

The model claims no completeness where configuration or authority evidence
is missing; an unknown boundary is recorded as unknown.
