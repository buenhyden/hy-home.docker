---
title: "OpenBao as Secrets Manager"
version: "3.0.1"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-ADR-0013"
parent_ids:
- "PROD-AD-0003"
created: "2026-10-29"
---

# PROD-ADR-0013: OpenBao as Secrets Manager

## 개발 맥락과 제약

### Problem and Drivers

A retired ADR chose HashiCorp Vault as the secrets manager and was deprecated on
2026-10-15. A second retired ADR (accepted) described the Vault and `vault-agent`
hardening strategy. Vault and `vault-agent` were removed in a retired Spec, and
[PROD-AD-0003](../01.descriptions/0003-security-architecture.md) already names OpenBao
plus `openbao-agent` as the canonical HOME implementation. No accepted record
states that decision, so two decisions that describe a removed product remain
the nearest ADRs.

- One current decision record must own the secrets manager choice.
- The record must match the tracked implementation in
  [`infra/03-security/openbao`](../../../infra/03-security/openbao/docker-compose.yml).
- Unseal method, backup custody and operations keep their own owners.

#### Sources

- [PROD-AD-0003](../01.descriptions/0003-security-architecture.md)
- [PROD-ADR-0010](0010-openbao-unseal-method.md)
- [OpenBao policy](../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md)

### Decision Scope

This decision covers the choice of the platform secrets manager and its HOME implementation in `infra/03-security/openbao`. Unseal method, backup custody and operations keep their own owners, and multi-node Raft HA is not part of it.

## 검토한 기술 대안

### Considered Options

- Keep retired ADRs as the owners: rejected; they describe a removed
  product and leave the current choice undecided in the ADR set.
- Amend a retired ADR in place: rejected; its Vault decision and 2026-03-26
  acceptance are historical evidence.

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep retired ADRs as the owners | The ADR records no benefit for this option. | They describe a removed product and leave the current choice undecided in the ADR set. | Rejected; they describe a removed product and leave the current choice undecided in the ADR set. |
| Amend a retired ADR in place | The ADR records no benefit for this option. | An in-place amendment would overwrite the retired ADR's Vault decision and 2026-03-26 acceptance, which are historical evidence. | Rejected; the retired ADR's Vault decision and 2026-03-26 acceptance are historical evidence. |
| OpenBao as the platform secrets manager with `openbao-agent` as the HOME implementation of consumer secret rendering (chosen) | One current decision record owns the secrets manager choice and matches the tracked implementation in `infra/03-security/openbao`. | The ADR records no cost or risk for this option; multi-node Raft HA is not part of it and any change of seal method or HA topology needs its own ADR. | Chosen; Vault and `vault-agent` were removed in a retired Spec and PROD-AD-0003 already names OpenBao plus `openbao-agent`, but no accepted record stated that decision. |

Each alternative is rejected for the reason stated in its entry above: Retired ADRs describe a removed product, and the retired ADR's Vault decision and 2026-03-26 acceptance are historical evidence that an in-place amendment would overwrite.

## 선택과 근거

### Chosen Option

OpenBao is the platform secrets manager. `openbao-agent` is the HOME
implementation of consumer secret rendering.

1. OpenBao runs as a single-node integrated Raft service in
   `infra/03-security/openbao`, with its own audit file volume and a Traefik UI
   route. Multi-node Raft HA is not part of this decision.
2. `openbao-agent` authenticates with AppRole and renders approved templates to
   the declared output volume for consumer services.
3. Humans sign in through native Keycloak OIDC; the root token is break-glass.
4. The unseal method is owned by [PROD-ADR-0010](0010-openbao-unseal-method.md).
   Operational controls, bootstrap, recovery and backup custody stay in the
   OpenBao guide, policy and runbook.

### Authority and Effect

Decided by the owner, @buenhyden, who accepted it on 2026-10-29; status `accepted`. Effective from 2026-10-29.

#### Supersession

This record supersedes two Vault-era ADRs. Both were later deleted and retired before the P17 cutover. The Vault-era auto-unseal and remote-audit deferral recorded in a retired ADR was never decided and is not carried here; PROD-ADR-0010 owns the seal question.

- **Superseded decisions**: A retired ADR adopted HashiCorp Vault as the central secrets manager, and a retired ADR ordered its hardening and HA expansion (agent template, healthcheck, CI gate; auto-unseal deferred). This decision replaces both.

## 운영 영향 및 이관 대상

### Impacts

This record changes no runtime behavior and claims no data migration, recovery or deployment result.

### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

None. Any change of seal method or HA topology needs its own ADR.

#### Compliance

The documentation gates check the supersession links and metadata. Runtime
state needs separate execution evidence.
