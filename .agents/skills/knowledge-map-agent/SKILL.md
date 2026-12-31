---
name: "knowledge-map-agent"
description: "Use when tracked documentation navigation needs canonical ownership, safe source coverage, and corroboration of advisory graph output against tracked source, or when session-analysis memory candidates need review and promotion in this workspace's own store. Do NOT use it for an external product application, another workspace's database, or regenerating an index no tracked generator owns."
metadata:
  title: "knowledge-map-agent"
  version: "2.3.2"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-31"
  function_id: "knowledge-map-agent"
  scope: "docs"
  owner_agent: "doc-writer"
---

# knowledge-map-agent

## Trigger

### When to Use

Explicit invocation only, under the
[agent execution rules](../../governance/agentic.md#execution-rules).

The tracked source boundary, canonical routing rules, and excluded
confidential/generated surfaces must be known.

### When Not to Use

No tracked generator writes a knowledge map, so a request to "regenerate the
index" has no subject. Navigation is curated by hand, and `.agents/knowledge/`
owns the routing from a repository surface to its canonical owner. Independent
external product applications have their own consumer contracts and are not
knowledge-map requests; a product database is never reassigned as a workspace
memory store. Reading another workspace's store, extending a candidate's expiry
by leaving it pending, and promoting an old Spec into a permanent source are
refused, not reviewed.

## Procedure

### Steps

1. Inventory safe tracked paths and map each artifact to its canonical owner and lifecycle role.
2. Update curated navigation without copying policy or stale document bodies into the map.
3. Corroborate any advisory graph claim against tracked source before recording
   it, and say which claims were corroborated and which were dropped.
4. For a shared-memory review, confirm the store first: run
   `python3 scripts/operations/agent_memory.py capacity status`, which opens
   an existing store read-only and refuses a store of another purpose or
   workspace, and read `state` in the main checkout's
   `.workspace-memory/identity.json`. `session_analysis.py status` reports only
   the last analysis run. Stop without writing on a refusal, a hot journal, or a
   generation state other than `active`, per
   [shared memory maintenance](../../../docs/00.workspace/06.maintenance/0003-shared-memory.md#providers-handoff-and-store-purpose).
5. List candidates with `session_analysis.py candidates`, check each against
   its expiry, sensitive content, repeated meaning and the current canonical
   owner, then record `decide CANDIDATE_ID accepted|rejected --owner OWNER`;
   leave an undecidable candidate pending until it expires. `accepted` also
   writes the promotion through the memory CLI outbox at once; rerun
   `session_analysis.py promote` when it exits 1 with a pending intent, and read `refused` and `stale` in
   its result, because a refused promotion can still exit 0.
   Report the current canonical source each one
   points to.

#### Gates

- The map introduces no parallel authority or confidential payload exposure.
- An advisory graph claim is either corroborated against tracked source or left out.

#### Inputs

- Tracked source boundary and canonical stage routing.
- Existing curated indexes and ownership metadata.
- Advisory graph output under `graphify-out/`, which is a hint rather than an
  authority and is only usable after corroboration against tracked source.

### Failure Handling

Exclude unsafe or unverifiable paths, record the omission, and stop if provenance or source ownership cannot be established.
A store refusal (`STORE_PURPOSE_MISMATCH`, `STORE_WORKSPACE_MISMATCH`,
`STORE_RECOVERY_REQUIRED`, `WRITE_FENCED`) or a missing review owner blocks
the memory decision only; report it and do not retry after expiry.

## Outputs

### Artifacts

- A curated knowledge map that points to canonical sources and records which
  claims were corroborated against tracked source.

### Handoff

Owning role, policies and related documents:

- [Documentation writer](../../roles/doc-writer.md)
- [Documentation scope](../../../docs/00.workspace/03.process/0003-documentation-protocol.md)
- [Environment constraints](../../governance/environment-constraints.md)

## Verification

### Checks

- Every map entry points to a tracked canonical source that exists.
- `scripts/validation/check-document-links.py --mode alignment` passes for the changed map; stage a new file first, because it reads tracked files only.
- Each advisory graph claim is marked corroborated against tracked source, or it is left out.

### Limits

An advisory graph claim proves nothing until it is corroborated against
tracked source; an uncorroborated claim is left out.
