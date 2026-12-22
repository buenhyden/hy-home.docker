---
title: "README Navigation and Document Language"
version: "2.0.1"
type: "governance/workspace-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-ADR-0004"
created: "2026-09-27"
---

# WS-ADR-0004: README Navigation and Document Language

## 현재 맥락과 결정 동인

### Problem and Drivers

On 2026-09-27 the owner asked for README navigation and document language to be
one enforced contract across the workspace. An audit of the 186 tracked READMEs
at `f30b168e2` found the following:

- Folder routers whose only substantive children are folders still enumerate
  documents inside those children. These include `docs/03.specs/README.md`,
  `docs/90.references/01.research/README.md`,
  `docs/99.templates/02.templates/README.md`, `infra/04-data/README.md`, and
  `.agents/README.md`.
- Two validators require that enumeration: the `indexes` Spec membership check
  and the `template_catalog` check.

Language had no machine contract: the documentation protocol recorded some
stage languages only as observations, and `docs/README.md` carried a second
language table that partly disagreed with it. Neither matched the owner's
priority, which the
[document language](../../03.process/0003-documentation-protocol.md#document-language)
rule now owns.

- A README must route readers, not duplicate the membership its children own.
- One owner per fact: the Registry owns type-to-template mapping and each
  profile's language. The tree owns folder membership.
- Rules must be enforced by the existing validators, not left in prose.
- Template sources and generated adapters keep their own contracts.

#### Sources

- Requirements: [REQ-0015](../../../01.requirements/0015-agent-governance-standardization.md),
  [REQ-0017](../../../01.requirements/0017-document-retention-and-retirement.md)
- Architecture: [WS-AD-0002](../01.descriptions/0002-document-lifecycle-governance.md)

### Decision Scope

This decision covers README navigation and document language across the workspace, for every managed README and every Registry profile that governs human prose. Template sources and generated adapters keep their own contracts.

## 검토한 대안

### Considered Options

1. **Prose-only correction.** Edit the READMEs and the policy text. This is
   cheap, but nothing stops a regression, and the validators that require
   enumeration would still fail the corrected READMEs.
2. **Role-contract enforcement (chosen).** Derive folder-only status from the
   tracked tree and enforce a `navigation` link mode. Give every Registry
   profile a declared `language` that the body validator reads. Retire the
   checks that demanded enumeration.
3. **Generated routers.** Render router READMEs from the Registry. This is
   strong, but it replaces authored explanation with generated lists, and the
   request needs purpose and workflow prose.

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| 1. Prose-only correction | Cheap: edit the READMEs and the policy text. | Nothing stops a regression, and the validators that require enumeration would still fail the corrected READMEs. | Not chosen because nothing stops a regression and the enumeration validators would still fail. |
| 2. Role-contract enforcement (chosen) | Routers stop drifting from the members their children own, the language rule is testable, and one validator run proves both rules. | The bootstrap English-only constraint gains a README exception, the corpus needed language migration, and language judgment is a heuristic over prose characters. | Adopted; the ADR states no reason beyond the drivers that rules be enforced by existing validators and that a README route readers rather than duplicate membership. |
| 3. Generated routers | Strong: render router READMEs from the Registry. | Replaces authored explanation with generated lists. | Not chosen because the request needs purpose and workflow prose. |

Prose-only correction is cheap but nothing stops a regression; generated routers are strong but replace authored explanation with generated lists; role-contract enforcement (option 2) was chosen. The reasons are stated in each option above.

## 선택된 결정과 이유

### Chosen Option

Adopt option 2.

**Navigation.** A README routes readers: a folder router links only its direct
child directories or their `README.md`, and a collection README indexes its own
direct members. The current rule bodies and checks are owned by the
[README navigation](../../03.process/0003-documentation-protocol.md#readme-navigation)
rule of the documentation protocol.

**Language.** Every Registry profile that governs human prose declares
`language` as `ko` or `en`, and the body validator judges prose outside
structure tokens. The profile-to-language mapping, structure tokens and
exceptions are owned by the
[document language](../../03.process/0003-documentation-protocol.md#document-language)
rule of the documentation protocol; profiles without prose to judge omit the
field.

**Index ownership.** The Stage 03 index links package directories rather than
`spec.md`, `plan.md`, or Tasks. The Registry `template_roles` map is the only
type-to-template owner, and the `template_catalog` key and its check are
retired.

### Authority and Effect

Decided by the owner, @buenhyden, who asked for the contract on 2026-09-27; status `accepted`. No separate approval record is linked. Effective from 2026-09-27.

## 긍정적·부정적 영향 및 후속 조치

### Impacts

- Positive: routers stop drifting from the members their children own. The
  language rule is testable. One validator run proves both rules.
- Negative: the bootstrap English-only constraint gains a README exception. The
  Stage 01/02 corpus (then Korean) and much of Stage 05 (then English) did not
  match their declared language. A retired Spec migrated them, and the validator
  now enforces declared language across the whole corpus.
- Language judgment is a heuristic over prose characters. Its limits are
  stated in the validator and in the documentation protocol.

### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

On 2026-12-13, at the owner's direction, the record was reduced to its current
reasons and constraints: the language detail points to the documentation
protocol, and the former Stage 98 ledger separation is no longer stated as a
rule.

- Corpus language migration for non-README documents, and full enforcement:
  done by a retired Spec.
- Script and legacy-code cleanup found by the same audit.

#### Compliance

`check-document-links.py --mode all` enforces navigation.
`check-document-metadata.py` enforces declared language. The Registry schema rejects an undeclared `language` value.

## Related Documents

Parent trace (formerly the `parent_ids` frontmatter): [WS-AD-0002 Document Lifecycle Governance Architecture](../01.descriptions/0002-document-lifecycle-governance.md).
