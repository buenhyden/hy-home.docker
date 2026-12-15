---
title: "Operations Documents in Role and Domain Folders"
version: "1.1.0"
type: "sdlc/architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "architecture"
artifact_id: "ADR-0057"
parent_ids:
- "AD-0030"
created: "2026-11-06"
---

# ADR-0057: Operations Documents in Role and Domain Folders

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-decision payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Context

##### Problem and Drivers

Stage 05 is organized by role first, then by domain. Under
`docs/05.operations/`, the role folders `01.guides/`, `02.policies/` and
`03.runbooks/` each hold numbered domain folders (`01.common` to `15.labs`, for
example `05.databases-and-storage`), and each domain folder has its own
`README.md`. A member's path is `<NN.role>/<NN.domain>/####-<slug>.md`.
Incidents keep `04.incidents/`.

- A reader looks first by role: understand, control or execute.
- A role directory with over a hundred members needs a second level to stay
  navigable.
- Issued IDs never change.
- One discovery system, not two.
- One fact has one owning role; the role documents of a subject do not repeat
  each other.

###### Sources
<!-- core-payload-level:4 -->

No runtime state is claimed.

- [AD-0030 Document lifecycle governance](../01.descriptions/0030-document-lifecycle-governance.md)
- [Operations README](../../../05.operations/README.md)
- [ADR-0051 Summarize-and-delete retirement](0051-summarize-and-delete-retirement.md)

##### Decision Scope

This decision covers the paths of Guides, Policies and Runbooks under
`docs/05.operations/`. Incident and postmortem paths are unchanged, and links
from other repositories are outside it.

#### Options

##### Considered Options

- Keep the domain-first catalog: rejected; answering "what may I do" means
  opening every domain.
- Catalog plus a parallel role index: rejected; two discovery systems.
- Flat role directories with one README each: rejected; the role READMEs grow
  long, and domain grouping lives only in prose.
- Role directories with numbered domain folders, one README per domain folder:
  selected.

##### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep the domain-first catalog | The ADR records no benefit for this option. | Answering "what may I do" means opening every domain. | Rejected; answering "what may I do" means opening every domain. |
| Catalog plus a parallel role index | The ADR records no benefit for this option. | Two discovery systems. | Rejected; one discovery system is required, not two. |
| Flat role directories with one README each | The ADR records no benefit for this option. | The role READMEs grow long, and domain grouping lives only in prose. | Rejected; the role READMEs grow long, and domain grouping lives only in prose. |
| Role directories with numbered domain folders, one README per domain folder | A reader finds a document by role, then domain, without a parallel index. | The role documents of one subject sit in three directories related only by the shared number and slug, and each new domain needs a README in every role directory that uses it. | Selected; a reader looks first by role, a role directory with over a hundred members needs a second level, and issued IDs never change. |

- Negative: the role documents of one subject sit in three directories; the
  shared number and slug relate them.
- Negative: each new domain needs a README in every role directory that uses
  it.

#### Decision

##### Chosen Option

1. A Guide, Policy or Runbook lives at `<NN.role>/<NN.domain>/####-<slug>.md`
   under `docs/05.operations/`. Incident and postmortem paths are unchanged.
2. Every role directory and every domain folder has a `README.md` that lists
   its members.
3. The file number is the document's own artifact number; issued IDs stay.
   One subject number is shared by that subject's role documents, and the same
   slug across role directories names the same subject.
4. Within one role directory a slug is unique; a repeated slug takes a domain
   prefix.
5. The domain catalog is a retired root; a current document that names a
   catalog path is an active-reference violation.
6. A Guide owns how to understand and use a subject, a Policy owns its
   obligations, and a Runbook owns its execution and recovery procedure. A
   current domain fact, including one promoted from a temporary design, is
   written once in the role that owns it; the other role documents of the
   subject link to it instead of repeating it.

##### Authority and Effect

Decided by the owner, @buenhyden; status `accepted`. No separate approval
record is linked. Effective from 2026-11-06.

###### Supersession
<!-- core-payload-level:4 -->

This record replaced ADR-0043 (retired, number reserved), which moved Stage 05
out of the domain-first catalog into role-first paths. Its kept choices carry
forward in the decision above: issued IDs stay, the slug names the subject with
a domain prefix for a repeated slug, one subject number is shared by a
subject's role documents, and catalog paths are rejected. Its flat role paths
and its removal of domain READMEs were replaced by domain folders with one
README each. [ADR-0063](0063-numbered-folders-and-workspace-ownership.md)
later numbered the role and domain folders `NN.name`.

#### Consequences

##### Impacts

- Positive: a reader finds a document by role, then domain, without a parallel
  index.

##### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

On 2026-12-13, at the owner's direction, the paths were restated in the
current `<NN.role>/<NN.domain>/` form and decision 6 records which role owns
which kind of content.

Links from other repositories are fixed by those repositories' owners.

###### Compliance
<!-- core-payload-level:4 -->

`scripts/validation/check-operations-catalog.py`, the Registry taxonomy check,
and `check-document-links.py --mode all` enforce the layout.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
