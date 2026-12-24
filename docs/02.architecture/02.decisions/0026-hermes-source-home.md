---
title: "Hermes Source Home"
version: "1.1.1"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-24"
artifact_id: "PROD-ADR-0026"
parent_ids:
- "PROD-AD-0024"
created: "2026-12-23"
---

# PROD-ADR-0026: Hermes Source Home

## 개발 맥락과 제약

The Hermes collection code is a Python program with two installed parts: the
`research-report` plugin on server B (Windows) and the Attester on server A
(Linux). Its source sits in a workload folder of this repository, although this
repository describes the containers of server A.

Since 2026-12-17 the source is here, and `buenhyden/hermes-producer-plugin` pins one
commit of it and owns only the packaging and its own `tools.py`. A comparison on
2026-12-23 showed what that split costs:

- Of 114 files, 15 are identical in both repositories, 11 differ and 88 exist only
  here. The prompt there is one change behind, and the Windows tests there are
  ahead of the ones here.
- The plugin bundle can be built only by fetching eight modules from this
  repository.
- A change to a shared module needs a commit here, a new pin there and a tag there
  before it reaches server B.

Drivers:

- One authoritative copy of each file, with no pin to keep in step.
- The plugin and the Attester share five modules that decide how a source is
  fetched and how evidence is stored. They must not drift apart.
- The Attester signs reports, so its source and its release must be traceable to
  one tag.
- What this host runs or routes stays with the host: the n8n workflow, the
  Gateway settings, the Traefik routes, the systemd units and the alert rules.
- The report contract and the signature do not change.

### Sources

- Parent: [PROD-AD-0024 Home and Development Host Architecture](../01.descriptions/0024-home-development-host.md)
- [PROD-ADR-0020 Hermes report source contract](0020-hermes-report-source-contract.md)
- [Gateway settings](../../../infra/07-workflow/n8n/workloads/blog-gateway/README.md)
- `source-lock.json`, `REUSE.toml` and ADR-0030 of
  `buenhyden/hermes-producer-plugin`, read 2026-12-23

### Decision Scope

Which repository holds the source of the plugin, the modules it shares, the
Attester and the unused Publisher. The change contract, the file list and the
order of the move belong to the change package that carries it out. The Gateway,
its image and the contracts belong to Blog-data and are not decided here.

## 검토한 기술 대안

1. Keep the source here and the pin there.
2. Move only the plugin, and let this repository pin the shared modules back.
3. Move the plugin, the shared modules and the Attester to the plugin repository.
4. Create a new repository for the Attester.

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| 1. Keep the source here | No migration. | The differences above return with each change, and the bundle cannot be built from its own repository. | Rejected: the split caused the drift that was found. |
| 2. Move only the plugin | Server A keeps its source beside its units. | The five shared modules keep a pinned second copy, only in the other direction. | Rejected: it turns the problem around. |
| 3. Move all of it | One copy, one test suite on both platforms, one tag for both parts. | The signing program moves to a repository that so far holds only the plugin; its gates must cover Linux; the installer here must fetch a pinned release. | Chosen |
| 4. A new repository | A separate access boundary for the signing program. | The shared modules need a third place or two copies, for one maintainer. | Rejected: more to keep in step and no reader who needs the boundary. |

## 선택과 근거

**Option 3: `buenhyden/hermes-producer-plugin` becomes the only source** of the
plugin, the shared modules, the Attester and the Publisher.

- The Attester is a second component there, with its own archive in the same tag.
- The Publisher moves unchanged, because the Attester starts through its entry
  point. It is split off and removed later, in that repository.
- This repository records one pin: the tag, its commit and the archive hash. The
  Attester installer refuses an archive that does not match it.
- The signing key, the tokens and the accounts stay on server A. No repository
  holds them.
- The Attester, the Publisher and the research prompt are licensed under MIT, as the
  plugin files and the eight shared modules already are. The plugin repository
  marks each file. The candidate validator and the contract fixtures that move with
  them get the same license.

Reopen this decision when the plugin and the Attester no longer share a module,
when another person needs access to only one of them, or when the plugin
repository can no longer test on Linux and Windows.

### Authority and Effect

Decided by the owner, @buenhyden, on 2026-12-23; status `accepted`. The owner
chose the plugin repository as the source and the same repository for the
Attester, then ordered this record accepted. The record approves no copy,
release, install or deletion.

The source changes hands in one moment for all files: the merge of the change
that brings them into the plugin repository. Until then this repository is the
source, except for the files that `source-lock.json` of the plugin repository marks
as owned there. After it the copy that remains here is frozen for rollback: a fix is applied in both
places and recorded, until the files are removed here. The owner set this moment
on 2026-12-23; the record first named the removal here instead, which would have
left two sources between the two steps.

The owner ended the research submissions and the signing on 2026-12-24. The plugin
repository stays the only place of the code, and the files here are removed together
with the route, the alerts and the installer that used them.

#### Supersession

It replaces the owner decision of 2026-12-17 that this repository is the source of
`hermes-plugin/` and `publisher/`. That decision has no record of its own; the
workload README states it and is changed right after the handover.

## 운영 영향 및 이관 대상

Accepting this record changes nothing that runs. Later, the Attester install takes
its program from the pinned release and its systemd units from this repository.
Server B keeps its procedure, which already installs a tag of the plugin repository.

The runbook of n8n owns the Attester install and its rollback. The workload
README owns the pin and the list of what stays here.

### Follow-up

- The plugin repository accepts the change under its own rules. Its ADR-0030, which
  rejects a local copy of the shared modules, is replaced there first.
- The plugin repository adds the MIT marks when the files arrive, and replaces its
  statement that the prompt is not MIT-licensed. This repository has no license
  file; the decision covers the files that move and nothing else here.
