---
title: "Home and Development Host Requirements"
version: "2.1.1"
type: "sdlc/requirement"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "requirements"
artifact_id: "REQ-0018"
created: "2026-09-19"
---

# Home and Development Host Requirements

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the requirement payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Problem and Outcome

Operate real HOME services and development work on a single Linux host.
Remove inconsistencies in implementation, operations documentation,
configuration, and version-update rules so one operator can explain each
service's necessity, access path, status, and recovery method. This
requirement records the full audit/redesign scope the user requested.
Authoring documents and implementation does not imply approval to deploy real
services or change data.

##### Stakeholders

- A HOME user must be able to use the access/authentication foundation and
  AI/workflow features at all times.
- A developer must be able to select the development/experiment features
  they need and know the impact on HOME availability.
- An operator must align configuration without exposing values and verify
  state and recoverability before and after a change.

The owner, @buenhyden, writes, reviews and accepts this package.

#### Scope

##### In Scope

This package covers real HOME services and development work on a single Linux host, including the full audit and redesign scope the user requested, as stated in the Overview.

##### Constraints and Exclusions

Targets a single physical host with real operational data. Multiple
containers or profiles on the same host do not provide physical failure
isolation. Secret rotation, destructive data operations, reboots, and
running-service changes follow a separate approval scope. Frozen historical
documents and the meaning of issued identifiers are preserved.

**Risks.**

Failures and resource contention on shared host, storage, and GPU affect
multiple HOME features. The user's requirement for always-on availability is
not a verification result that all concurrent workloads are possible on the
current hardware, so real resource measurement and recovery rehearsal are
needed.

#### Requirements

| Requirement ID | Statement | Rationale | Acceptance | Priority |
| --- | --- | --- | --- | --- |
| REQ-0018-FR-0001 | Every current service must be classified as HOME, DEV, OPTIONAL, LAB, REMOVE, or MIGRATE, describing its consumers, data, resources, and reason for retention. | One operator must be able to explain each service's necessity, access path, status and recovery method. | The classification of every service, with its consumers, data, resources and retention reason, can be confirmed in code and documentation. | must |
| REQ-0018-FR-0002 | HOME must provide AI/workflow and required dependent features at all times, while development, experimentation, and update work must be explicitly opted in. | A HOME user must be able to use the access/authentication foundation and AI/workflow features at all times, and a developer must know the impact of selected features on HOME availability. | HOME's required features and dependencies can be confirmed in code and documentation, and development, experimentation and update work start only when explicitly selected. | must |
| REQ-0018-FR-0003 | The service selection vocabulary and dependency relationships must match the actual running configuration and describe mutually exclusive combinations and side effects. | A developer must be able to select the development and experiment features they need and know the impact on HOME availability. | Missing entries and conflicts in the profile vocabulary and dependencies against the running configuration are checked automatically, and actual results are recorded. | must |
| REQ-0018-FR-0004 | Each retained service must have documentation for implementation discovery, normal use, operating rules, and failure recovery. | One operator must be able to explain each service's necessity, access path, status and recovery method. | Current documents for each retained service link to the implementation and authoritative basis and provide the required operations and recovery procedures. | must |
| REQ-0018-FR-0005 | Public configuration and secret metadata must correspond to current consumers, and local sync must preserve existing values and unknown user entries. | An operator must align configuration without exposing values. | Missing entries and conflicts in configuration and secret metadata are checked automatically with actual results recorded, and local sync is verified to preserve existing values and unknown user entries. | must |
| REQ-0018-FR-0006 | The implementation declaration owns the exact running version, and each dependency area must have only one owner for update proposals. | The package aims to remove inconsistencies in version-update rules. | Missing entries and conflicts in version ownership are checked automatically with actual results recorded, and each dependency area has one update-proposal owner. | must |
| REQ-0018-FR-0007 | Before deployment, present the concrete target, preconditions, verification, and recovery procedure, and execute only approved changes. | Authoring documents and implementation does not imply approval to deploy real services or change data, and an operator must verify state and recoverability before and after a change. | Deployment executes only after concrete approval of a presented target, preconditions, verification and recovery procedure. | must |
| REQ-0018-FR-0008 | Approved execution verification must separate startup, status, authentication, persistence, resource, backup, and recovery results into actual evidence versus unverified items. | Always-on availability is not a verification result, so real resource measurement and recovery rehearsal are needed. | A reviewable change history, verification results, residual risk and incomplete execution verification are provided, with each of startup, status, authentication, persistence, resource, backup and recovery results marked verified or unverified. | must |
| REQ-0018-FR-0009 | The optional `experience` profile must serve shared Storybook documentation and a read-only docs MCP only to authenticated administrators, both built from one source commit, and must stay outside the default HOME selection. | This package records no rationale for this requirement. | The `experience` profile is outside the default HOME selection, its Storybook documentation and docs MCP reach only authenticated administrators, and both are built from one source commit. | must |
| REQ-0018-NFR-0001 | Passwords, tokens, keys, and local secret values must not appear in output, reports, model context, or version control; measure: scans of tracked files and reports find no secret value. | An operator must align configuration without exposing values. | Scans of tracked files and reports find no secret value, and local sync verifies exposure prevention. | must |
| REQ-0018-NFR-0002 | Distinguish configuration restore from data restore, and do not claim recoverability from an unverified backup; measure: each recoverability claim cites a verified restore. | An operator must verify state and recoverability before and after a change, and recovery rehearsal is needed on the shared host. | Each recoverability claim cites a verified restore, with configuration restore and data restore reported separately. | must |
| REQ-0018-NFR-0003 | Documentation must not duplicate ownership of the implementation's exact patch version, and any needed exception must state its reason and basis; measure: each exact version has one owning declaration. | The package aims to remove inconsistencies between implementation, operations documentation, configuration and version-update rules. | Each exact version has one owning declaration, and any exception states its reason and basis. | must |
| REQ-0018-NFR-0004 | Verification must run against the latest main, and unexecuted, failed, or blocked results must not be recorded as success; measure: every non-PASS result is recorded as such. | This package records no rationale for this requirement. | Every non-PASS result is recorded as such, from a run against the latest main. | must |

| Requirement ID | Attribute | Measure | Unit | Environment | Criterion |
| --- | --- | --- | --- | --- | --- |
| REQ-0018-NFR-0001 | Confidentiality | Scans of tracked files and reports find no secret value. | The package records no unit for this measure. | Tracked files and reports. | No secret value found by the scans, and local sync verifies exposure prevention. |
| REQ-0018-NFR-0002 | Recoverability | Each recoverability claim cites a verified restore. | The package records no unit for this measure. | The package records no measurement environment. | Each recoverability claim cites a verified restore, with configuration and data restore reported separately. |
| REQ-0018-NFR-0003 | Maintainability | Each exact version has one owning declaration. | The package records no unit for this measure. | The package records no measurement environment. | Each exact version has one owning declaration, and any exception states its reason and basis. |
| REQ-0018-NFR-0004 | Verifiability | Every non-PASS result is recorded as such. | The package records no unit for this measure. | A run against the latest main. | Every unexecuted, failed or blocked result is recorded as non-PASS, never as success. |

##### Functional Requirements

- **REQ-0018-FR-0001**: Every current service must be classified as HOME,
  DEV, OPTIONAL, LAB, REMOVE, or MIGRATE, describing its consumers, data,
  resources, and reason for retention.
- **REQ-0018-FR-0002**: HOME must provide AI/workflow and required dependent
  features at all times, while development, experimentation, and update work
  must be explicitly opted in.
- **REQ-0018-FR-0003**: The service selection vocabulary and dependency
  relationships must match the actual running configuration and describe
  mutually exclusive combinations and side effects.
- **REQ-0018-FR-0004**: Each retained service must have documentation for
  implementation discovery, normal use, operating rules, and failure
  recovery.
- **REQ-0018-FR-0005**: Public configuration and secret metadata must
  correspond to current consumers, and local sync must preserve existing
  values and unknown user entries.
- **REQ-0018-FR-0006**: The implementation declaration owns the exact
  running version, and each dependency area must have only one owner for
  update proposals.
- **REQ-0018-FR-0007**: Before deployment, present the concrete target,
  preconditions, verification, and recovery procedure, and execute only
  approved changes.
- **REQ-0018-FR-0008**: Approved execution verification must separate
  startup, status, authentication, persistence, resource, backup, and
  recovery results into actual evidence versus unverified items.
- **REQ-0018-FR-0009**: The optional `experience` profile must serve shared
  Storybook documentation and a read-only docs MCP only to authenticated
  administrators, both built from one source commit, and must stay outside
  the default HOME selection.

##### Quality Requirements

- **REQ-0018-NFR-0001 — Confidentiality**: Passwords, tokens, keys, and
  local secret values must not appear in output, reports, model context, or
  version control; measure: scans of tracked files and reports find no secret value.
- **REQ-0018-NFR-0002 — Recoverability**: Distinguish configuration restore
  from data restore, and do not claim recoverability from an unverified
  backup; measure: each recoverability claim cites a verified restore.
- **REQ-0018-NFR-0003 — Maintainability**: Documentation must not duplicate
  ownership of the implementation's exact patch version, and any needed
  exception must state its reason and basis; measure: each exact version has one owning declaration.
- **REQ-0018-NFR-0004 — Verifiability**: Verification must run against the
  latest main, and unexecuted, failed, or blocked results must not be
  recorded as success; measure: every non-PASS result is recorded as such.

#### Traceability

##### Sources

No upstream policy or ADR is cited; the origin is the user's audit and redesign request stated in the Overview.

##### Verification Links

###### Acceptance Conditions
<!-- core-payload-level:4 -->

- **REQ-0018-FR-0001**: The classification of every service, with its
  consumers, data, resources and retention reason, can be confirmed in code and
  documentation.
- **REQ-0018-FR-0002**: HOME's required features and dependencies can be
  confirmed in code and documentation, and development, experimentation and
  update work start only when explicitly selected.
- **REQ-0018-FR-0003**: Missing entries and conflicts in the profile vocabulary
  and dependencies against the running configuration are checked automatically,
  and actual results are recorded.
- **REQ-0018-FR-0004**: Current documents for each retained service link to the
  implementation and authoritative basis and provide the required operations
  and recovery procedures.
- **REQ-0018-FR-0005**: Missing entries and conflicts in configuration and
  secret metadata are checked automatically with actual results recorded, and
  local sync is verified to preserve existing values and unknown user entries.
- **REQ-0018-FR-0006**: Missing entries and conflicts in version ownership are
  checked automatically with actual results recorded, and each dependency area
  has one update-proposal owner.
- **REQ-0018-FR-0007**: Deployment executes only after concrete approval of a
  presented target, preconditions, verification and recovery procedure.
- **REQ-0018-FR-0008**: A reviewable change history, verification results,
  residual risk and incomplete execution verification are provided, with
  startup, status, authentication, persistence, resource, backup and recovery
  results each marked verified or unverified.
- **REQ-0018-FR-0009**: The `experience` profile is outside the default HOME
  selection, its Storybook documentation and docs MCP reach only authenticated
  administrators, and both are built from one source commit.
- **REQ-0018-NFR-0001**: Scans of tracked files and reports find no secret
  value, and local sync verifies exposure prevention.
- **REQ-0018-NFR-0002**: Each recoverability claim cites a verified restore,
  with configuration restore and data restore reported separately.
- **REQ-0018-NFR-0003**: Each exact version has one owning declaration, and any
  exception states its reason and basis.
- **REQ-0018-NFR-0004**: Every non-PASS result is recorded as such, from a run
  against the latest main.

###### Verification Method
<!-- core-payload-level:4 -->

Run the current-main checks required by REQ-0018-NFR-0004. Identify the
exact revision and target in each applicable Task. Record pre-merge
candidate checks and approved deployment observations against the inputs
they actually examined. Keep those results distinct from the latest-main
record, and state every non-PASS result and unverified condition.
Retired Specs list this requirement as a parent.
@buenhyden judges the conditions and accepts the requirement once they are met.

Open obligation, carried forward on 2026-12-16 and reduced on 2026-12-22: the move of the research agent from the Linux home host to the native Windows development host is not yet accepted. Its routes, telemetry, first submission and loopback removal are done. By 2026-12-22 the Windows host also met a non-elevated start with logon auto-start, the dedicated research profile and its prompt paths, the private report temporary root, the plugin install, a research sample metric, a repeated non-elevated test run that passes, a pinned crawler base URL with the authenticated cutover, and account ownership and protected access control of the research profile and of the default profile's configuration and data folders, with the earlier access control backed up. Owner decision of 2026-12-22: a non-elevated process of the account that runs the agent meets the test-run condition, and no separate non-administrator account run is required. The default profile root also received protected access control on 2026-12-22, after a backup of the earlier access control, so a rewritten configuration file there cannot inherit a sandbox group's read access. Every listed item is met; the migration awaits acceptance. The home-host items were met by 2026-12-22: the webhook source allowlist admits only the Windows host, the frozen metrics file is gone, and with the home host on the main revision the webhook accepted research submissions and the retired dashboard route answers 404. @buenhyden accepts it; the [Hermes ingestion README](../../infra/07-workflow/n8n/workloads/hermes-blog-ingestion/README.md#purpose) lists them.

###### Downstream Links
<!-- core-payload-level:4 -->

- [System Operations Guide](../05.operations/01.guides/01.common/0099-system-operations.md)
- A Spec retired before the P17 cutover approved this Requirement and promoted its dependent documents.
- A retired Spec delivered the shared memory capacity ledger, search and backup source.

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
