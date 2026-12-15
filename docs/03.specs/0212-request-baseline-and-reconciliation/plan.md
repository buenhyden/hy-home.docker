---
title: "Request Baseline and Reconciliation Plan"
version: "2.29.1"
type: "sdlc/plan"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0212-PLAN-0001"
parent_ids:
- "SPEC-0212"
created: "2026-10-07"
---

# Request Baseline and Reconciliation Plan

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the plan payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Goal and Boundary

The current 11–30 request preserves completed P00 Tasks. SEC01 delivers first,
SMTP01 owns the source transition second, and CLN01 deletes the old file third.

R10 adds W16–W23 in TSK-0007 from the 2026-10-15 source baseline. Existing
W1–W15 and completed bodies retain their earlier scope and evidence. The direct user request authorizes this bounded local contract and Plan;
that authority is not inferred from historical acceptance and does not approve
a shared edition or remote action.

W9–W15 reconcile the request baseline, owner routes, shared-file leases
and SEC01 → SMTP01 → CLN01 handoffs; W1–W8 retain their historical receipts.
R10 W16–W23 add the current authority, document, lifecycle, retention,
hook/release, memory and OpenBao source corrections in TSK-0007 without
reopening completed Tasks or assigning new downstream acceptance owners.
R13 adds W25 in TSK-0009 for one current-source follow-up. It began separately
from W24's independent infrastructure work and now preserves the published
W24/criterion 19 allocation alongside W25/criterion 20. W26 in TSK-0010
classifies the links behind the standing `historical-links-unrecorded` warning
as a read-only, documentation-only follow-up. W27 in TSK-0011 records a
read-only per-unit Stage 98 disposition dry-run; it removes nothing. W28 in
TSK-0012 applies the owner-approved history-only removal of its candidates.
W29 in TSK-0013 records the follow-up review of the remaining request areas.
W30 in TSK-0014 removes a repeated history scan from the archive check.
W31 in TSK-0015 applies the owner-approved blocked items from TSK-0013.
W32 in TSK-0016 records the owner's choices for the remaining TSK-0013 items.
W33 in TSK-0017 re-reviews the deferred and not-run items from TSK-0016.
W34 in TSK-0018 applies the owner's choices on the items TSK-0017 left open.
W35 in TSK-0019 applies the owner's choices on two gaps from a request re-read.
W36 in TSK-0020 adds a quality characteristic and measure to the NFR template line.
W37 in TSK-0021 scopes the worktree rule to branch worktrees.
W38 in TSK-0022 records a read-only runtime snapshot and a skill bundle audit.
W39 in TSK-0023 records the owner's correction of the exporter drift.
W40 in TSK-0024 corrects stale paths named in agent and provider surfaces.
W41 in TSK-0025 removes a dead CI routing prefix.
W42 in TSK-0026 records the re-run of the full request against the baseline.
W43 in TSK-0027 reads the archive policy against its code.
W44 in TSK-0028 reads the SDLC and CI/QA policy and renames the release workflow.
W45 in TSK-0029 audits the meaning of every request line.
W46 in TSK-0030 judges every pair of the 148 requirements.
W47 in TSK-0031 adds the five missing governance rules.
W48 in TSK-0032 makes governance and provider guidance English.
W49 in TSK-0033 adds a Verification section to every skill.
W50 in TSK-0034 moves the Migration 0003 proof into its own module.
W51 in TSK-0035 writes the rule text behind the partly met lines.
W52 in TSK-0036 records the investigations, decisions and currency fixes.
W53 in TSK-0037 lets the validator accept the approved terminal Task correction.
W54 in TSK-0038 accepts ADR-0050 and archives the Vault ADRs.
W55 in TSK-0039 records the open Spec reconciliation and the OpenTofu promotion.

W24 adds the independent `INFRA-P0` routing snapshot for requirements 11–32.
It freezes common boundaries before `INFRA-P1` data/secret/recovery work or any
variable implementation; it does not reopen r10 criteria 11–18.

W56–W60 implement the direct 2026-11-01 P01 request in TSK-0040. The
existing service, port, Secret and version owners remain canonical. DATA-0096
(retired on 2026-11-14) was a non-normative observation consumed by this Task and P02–P12
handoffs; it does not replace their acceptance contracts.

W61–W65 implement the direct 2026-11-02 P02 request in TSK-0041. The
infrastructure writer integrates all `infra/` changes; tool code, contract
tests, documentation and CI registration have separate writers. P02 retains
shared MNG Valkey as the default and does not reopen the historical secret
catalog Task. Local source and isolated tests are in scope; operating services,
host changes, actual secrets, external repositories and remote CI are not.

W66–W70 implement the approved P03 plan in TSK-0042. P03 retains local-only
model use, narrows model registration, runner and tool-policy source contracts,
and reuses the completed offline Wiki preparation package. Local source and
isolated tests are in scope; HOME services, host security settings, actual
credentials, model downloads, external workspaces and remote CI are not.

W71–W76 implement the approved local P04 plan in TSK-0043. Existing Opsflow
is the only selected business path. The implementation preserves historical
CDC and Iceberg acceptance, defers a new experiment until actual inputs exist,
and does not change operating services, hosts, real credentials or remote state.
The dependencies below route available source inputs; a historical Task's
terminal status is not a hidden prerequisite for this approved local work.

W77–W80 implement the approved local P05 plan in TSK-0044. The existing
selected Opsflow notifier remains the business consumer; C19/C22 history and
P04's TEST_RESIDUAL acceptance remain unchanged. Source, synthetic/owned
isolated tests and a local logical commit are authorized; HOME services,
actual credentials, external delivery/repositories and remote integration are not.

W91–W94 implement the approved local P08 plan in TSK-0047. The Task inventories
the current public image and package source, evaluates only selected Valkey and
n8n candidates, and rechecks the tracked Storybook lock in isolation. It does
not authorize operating services, host changes, actual credentials, external
delivery, remote integration, LAB runtime or an inference from a base/sample
artifact receipt to a different artifact.

W99–W102 implement the approved local P10 plan in TSK-0049. The Task
normalizes current generation-7 documentation contracts, registers existing
local CI/QA routes and aligns governance wording to active repository changes.
It does not rewrite completed history, weaken admission, operate services,
access credentials, transmit externally or run remote CI.

W103–W107 implement the approved local P11 plan in TSK-0050. The Task adds
receipt-bound Hermes source collection and bounded durable replay/restore
guards, while recording the current five trust boundaries. It preserves rather
than re-runs SPEC-0204's historical Gateway/Attester/Export 1.0 receipts;
Windows B, live scheduling, actual credentials, routes and remote CI remain
outside the authorized local source and owned-isolation scope.

W108 records D12, the first Opsflow installation in HOME, in TSK-0051; its
results and acceptance are in the
[2026-11-10 owner acceptance](01.tasks/tsk-0051-opsflow-home-installation.md#owner-acceptance-2026-11-10).
Earlier unrun/open-item text in that terminal Task is historical; it does not
reopen installation. The decisions for criteria 66 to 71 are in
[TSK-0043 final acceptance](01.tasks/tsk-0043-opsflow-data-path.md#criterion-acceptance).
Terminal bodies stay unchanged; this is the current correction route.

W111 in TSK-0053 assesses the108 master requirements and supplements and
owns scoped current-guidance corrections. SPEC-0270 (retired; version history)
delivered the approved memory capacity, search and backup follow-up. The concurrently issued
TSK-0052 owns the supply-chain successor criteria104/105/W109-W110.

W112 in TSK-0054 diagnoses and fixes the failing Hermes `devops` daily brief;
configuration outside the repository stays an owner decision.

W113 in TSK-0055 adds the authenticated Hermes OTLP ingest path to Alloy and
the Hermes dashboard; Hermes configuration and the token value stay owner actions.

W114 in TSK-0056 runs the v14.2 W01 governance standardization: authoring
owners, approval and adoption records, and generated-copy drift for GOV-01 to
GOV-08 and SUP-12. Template work goes to W03 and runtime wiring to W07 as
handoffs, not as this Task's changes.

W115 in TSK-0057 runs the v14.2 W02 archive and safe-removal assessment.
Removal candidates get readiness and byte-recovery proofs first; deletion
waits for the owner's approval of each batch.

W116 in TSK-0058 runs the v14.2 W03 template, metadata and relation work; W05
owns the validators. Its H2-retention decision Q-03 was superseded on
2026-11-12: the headings migrate to the common section contract.

W117 in TSK-0059 runs the v14.7 W00 intake. It records the read boundary, the
recent pull requests, the OPEN-01 to OPEN-14 reassessment and the per-file
differences from the common target contracts, corrects current guidance that
conflicts with the current requirement, and hands each remaining difference
to one receiving work unit without starting that work.

W118 in TSK-0060 runs the v14.7 W01 governance work: per-ID verdicts, the
local adoption record of each common contract and the policy corrections.

W119 in TSK-0061 splits the acceptance conditions of REQ-0024 to REQ-0027 per
requirement identity and adds conditions for the REQ-0003 quality
requirements, as handed over from TSK-0058.

W120 in TSK-0062 corrects the W00 to W03 deviations a pre-W04 audit found,
before W04 starts.

W121 in TSK-0063 runs v14.7 W04: the H-07 heading-form binding and the SDLC
promotion and state-axis meaning.

W122 in TSK-0064 runs v14.7 W05: the validator handoffs, each enforced with a
failing and a passing test or recorded with its owner. W123 in the same Task
derives reverse lookups and Change Impact (the TSK-0062 GAP). W124 in the same
Task removes the six packages the readiness report lists, with the owner's
approval. W125 closes the W05-primary QA cases the conformance audit found
open. W126 in TSK-0065 runs v14.7 W06: Git hooks, CI shards, release and
delivery. W127 in TSK-0066 runs the 3.0.1 W00-DELTA baseline and verdicts. W128 in
TSK-0067 closes the gaps its audit found. W129 in TSK-0068 runs the 3.0.1
W01-CONTRACT. W130 in TSK-0069 closes the gaps its audit found. W131 in TSK-0070 runs the
3.0.1 W02-DISPOSITION. W132 in TSK-0071 gives the root networks explicit subnets.
W133 in TSK-0072 closes the W03-VERSION prerequisite for W134 in TSK-0073,
which implements the remaining 3.0.1 W03-FORMS differences.
W135 in TSK-0074 uses the verified W03-FORMS functionality to check the
3.0.1 draft authority boundary and close demonstrated lifecycle gaps.
W136 in TSK-0075 uses the accepted W01 contract to reconcile current
document claims against local source and observed evidence.
W137 in TSK-0076 uses the accepted W00 delta to measure and improve
quality feedback and preserve distinct candidate guarantees.
W138 in TSK-0077 uses verified W05 implementation evidence to bind delivery
checks to the actual candidate and remove avoidable setup.
W139 in TSK-0078 uses the accepted W01 contract to bind an execution brief
to observed request inputs, edit scope and the delegation preflight.
W140 in TSK-0079 uses the accepted W01 contract to check native hook
bindings, fix demonstrated event discrepancies, and account for runtime gaps.

W109–W110 record the supply-chain evidence that TSK-0047 handed off for
criteria 86 and 89, in TSK-0052. The 2026-11-10 owner decision opens the Task;
lookups start only after the owner approves the network host scope there.

W81–W86 implement the approved local P06 plan in TSK-0045. Existing OpenBao
consumer acceptances and public catalog authority remain scoped to their own
receipts. Value-free synthetic tests and independently reviewed read-only
private structural comparison are authorized; private modifications, credential
issuance, rotation, deletion, service changes and remote integration are not.

W87–W90 implement the approved local P07 plan in TSK-0046. Existing SPEC-0224
datastore and SPEC-0214 quality-OTLP acceptance is reused at its recorded
scope. Local source, bounded owned isolation and the exact declared Prometheus
image pull are authorized; HOME changes, actual secrets and external alert
delivery are not. Historical P07 resource work belongs to SPEC-0218.

W95–W98 implement the approved local P09 plan in TSK-0048. The Task records
consumer-backed role dispositions, source-bound common-control and resource
evidence, accepted storage placement and protected retirement input handling.
It preserves current default and optional configurations. It does not authorize
service operation, host configuration, storage migration, actual deletion,
Secret access or remote integration.

Parent Spec: [Spec](spec.md)

##### Assumptions

The plan works under the approved SPEC-0212; the direct user request authorizes this bounded local contract and Plan, and it assumes no authority beyond it.

#### Dependencies

##### Prerequisites

The approved Spec, and the related current owners this plan coordinates with (Spec 0270 and the 0204 Plan):

- [Spec](spec.md)
- [Integration plan](../0204-service-integration-security-and-operations/plan.md)

##### Dependency Order

Work units order by the Dependencies column of the Work Breakdown table and by the dependency and integration order recorded in its subsections.

#### Implementation Strategy

##### Work Breakdown

| Work Unit | Criteria | Work | Dependencies | Task | Verification |
| --- | --- | --- | --- | --- | --- |
| W1 | 1 | Historical local/remote and Project-Template baseline read; retained evidence only | None | TSK-0001 | Preserved Task evidence |
| W2 | 2 | Historical fifteen-item ownership; superseded for current routing | W1 | TSK-0001 | Preserved Task evidence |
| W3 | 3, 4 | Historical root/LAB inventory and profile probes; LAB excluded from current execution | W1 | TSK-0001 | Preserved Task evidence |
| W4 | 5 | Historical conflict map and ADR-0047 | W2, W3 | TSK-0001 | Preserved Task evidence |
| W5 | 6 | Historical QA/protection read and validation | W4 | TSK-0001 | Preserved Task evidence |
| W6 | 1, 2 | Historical twenty-item main/template baseline | W5 | TSK-0002 | Preserved Task evidence |
| W7 | 3 | Historical inventory comparison; no fresh LAB run | W6 | TSK-0002 | Preserved Task evidence |
| W8 | 7 | Historical open-Spec disposition | W6 | TSK-0002 | Preserved Task evidence |
| W9 | 1 | Compare local/origin/remote main, dirty state and named baseline; parse root service keys and current inventory only | None | TSK-0003 | Value-free baseline and source-set evidence |
| W10 | 2, 3, 6, 7 | Read open Spec/Plan/Task frontmatter, latest tracked source and PR state; classify residuals and exclusions | W9 | TSK-0003 | Requirement table and owning evidence paths |
| W11 | 2, 4 | Observe contract RED; update SPEC-0212 Spec/Plan and SPEC-0204 Spec/Plan current routing | W10 | TSK-0003 | Contract GREEN; current authority checker |
| W12 | 4, 5 | Record writers/order/rollback, validate final documents, independent review, logical commits and protected PR delivery | W11 | TSK-0003 | Document checks; staged checks; actual hosted observations |
| W13 | 8 | Record current routing and SEC01 → SMTP01 → CLN01 ordering | W12 | TSK-0005 | Value-free contract probe; Stage 99 checks |
| W14 | 10 | Bind current main, supplied COORD input, observed worktree/PR state and active-package inventory; retain PR #457's merged receipt as input only | None | TSK-0006 | Value-free Git/source and lifecycle audit |
| W15 | 9 | Map requirements 11–30, reconcile active routing conflicts, record writer locks/recovery boundaries, run Stage99 selectors and hand off exact current inputs | W14 | TSK-0006 | Cross-package source, Task and document audit |
| W16 | 11 | P01 source/permission/delta baseline, attachment identity and classified finding map | None | TSK-0007 | Read-only Git and canonical-owner audit |
| W17 | 12 | P02 role, language, section and link correction; coupled Stage99 target amendment design | W16 | TSK-0007 | Changed metadata/links and affected contract regressions |
| W18 | 13 | P03 distinguish existing approval, Task state, acceptance, integration and observations | W16 | TSK-0007 | Generation-6 reader and exact lifecycle/acceptance evidence |
| W19 | 14 | P04 consumer/assurance/hold assessment and authorized retention or retirement | W16 | TSK-0007 | Direct consumer trace and applicable archive integrity checks |
| W20 | 15 | P05 hook/CI call graph and reproduced push-stage or duplicate assurance correction | W16 | TSK-0007 | Focused hook/routing tests and isolated installed-stage probe |
| W21 | 16 | P06 branch/release/CHANGELOG/rollback producer audit and concrete source corrections | W16 | TSK-0007 | Current producer/config trace and scoped contracts |
| W22 | 17 | P07 shared-memory/native-off/Restic reuse and justified missing assurance design or implementation | W16 | TSK-0007 | Existing receipts plus synthetic memory/backup regressions |
| W23 | 18 | P08 OpenBao optional-skip and CA-overlay discrepancies, operations promotion and quality limits | W16 | TSK-0007 | Focused OpenBao synthetic tests and changed document checks |
| W24 | 19 | INFRA-P0 inventory scope, owner routes, QA/CI mapping, writer leases, evidence ladder, and P1–P9 handoffs for requirements 11–32 and distinct F01–F29 findings | None | TSK-0008 | Value-free source/static evidence; no native/HOME/recovery claim |
| W25 | 20 | Classify r13 P01-P08 follow-up findings; remove one reproduced link-graph duplicate, bind repository-file provenance to its declared revision, and retain one shared memory store through sanitized CLI common-directory identity | W16 | TSK-0009 | Focused link and memory regressions, changed-path CI selection, and changed document checks |
| W26 | 21 | Classify the links counted by `historical-links-unrecorded` against each record's pre-archive Git origin and record the residual set and its proven cause | W25 | TSK-0010 | Read-only Git object resolution; changed document metadata and link checks |
| W27 | 22 | Per-unit Stage 98 retention-payload dry-run: consumers, capture, hold, isolated restore, and candidate or blocked disposition; no removal | W26 | TSK-0011 | Read-only checker-library reuse and `git archive` restore; changed document metadata and link checks |
| W28 | 23 | Owner-approved history-only removal of the TSK-0011 candidates: capture rows for pre-catalog units, assessment rows, whole-payload removal | W27 | TSK-0012 | Corpus lifecycle, link alignment, and changed document checks after removal |
| W29 | 24 | Review of the remaining request areas: apply verified small corrections; defer or block the rest with owner and reason | W28 | TSK-0013 | Renderer drift, metadata contracts and changed checks, affected unit tests |
| W30 | 25 | Measure and remove the repeated history scan in the archive assessment snapshot check | W29 | TSK-0014 | Archive regressions and timed corpus check |
| W31 | 26 | Remove git-cliff configuration, add template subtopics, and repair the index-membership regression | W30 | TSK-0015 | Metadata contracts, template and gate tests, full unit suite |
| W32 | 27 | Classify repository-path absence tests, list `_workspace` writers, and keep external acceptance not run | W31 | TSK-0016 | Absence-test scan, metadata contracts, workspace contract tests |
| W33 | 28 | Replace past-removal absence checks with current-rule checks and read remote and cross-repository state without writing | W32 | TSK-0017 | Tier and routing tests, manifest negative check, read-only API and repository reads |
| W34 | 29 | Narrow merge methods, diagnose pre-existing unit failures, run static Compose validation, and hand off cross-repository gaps | W33 | TSK-0018 | Merge-method read-back, isolated-venv test run, Compose validation in a clean worktree |
| W35 | 30 | Delete the stale `main-current` tag and add the worktree location rule | W34 | TSK-0019 | Remote tag read-back, governance contract, provider render |
| W36 | 31 | Add a quality characteristic and measure to the requirement template's NFR line | W35 | TSK-0020 | Requirement parser and template tests |
| W37 | 32 | Scope the worktree location rule to branch worktrees | W36 | TSK-0021 | Governance contract, provider render |
| W38 | 33 | Read running container health and audit skill bundles | W37 | TSK-0022 | Read-only `docker ps`/`inspect`, skill inventory |
| W39 | 34 | Record the owner's recreation of `airflow-statsd-exporter` and its health | W38 | TSK-0023 | Read-only `docker inspect` and project health count |
| W40 | 35 | Correct repository paths in agent and provider surfaces that no longer exist | W39 | TSK-0024 | Path existence scan, governance contract |
| W41 | 36 | Remove routing and references to files that do not exist in active surfaces | W40 | TSK-0025 | Path existence scan, workflow-contract and gate tests |
| W42 | 37 | Re-run the request against the baseline, close TSK-0008, and record the unperformed specification audits | W41 | TSK-0026 | Baseline readback, metadata contracts |
| W43 | 38 | Read the archive policy text against its code and checks, and correct mismatches | W42 | TSK-0027 | Archive corpus check, metadata contracts, routing tests |
| W44 | 39 | Read SDLC and CI/QA policy against code and rename the release workflow | W43 | TSK-0028 | Workflow contract, gate and release tests, metadata contracts |
| W45 | 40 | Audit the meaning of each non-blank request line against the repository | W44 | TSK-0029 | Line coverage, metadata contracts, agent governance |
| W46 | 41 | Judge every pair of the 148 requirements for duplication and conflict | W45 | TSK-0030 | Pair coverage, attribute coverage, metadata contracts |
| W47 | 42 | Add the missing rules for lines L047, L171, L175, L292, and L369 | W46 | TSK-0031 | Agent governance, provider projections, routing tests, metadata contracts |
| W48 | 43 | Make governance and provider guidance English and enforce it | W47 | TSK-0032 | Language check, language and registry tests, agent governance, metadata contracts |
| W49 | 44 | Add a required Verification section to every skill | W48 | TSK-0033 | Section coverage, metadata contracts, registry and heading tests |
| W50 | 45 | Move the Migration 0003 cutover proof into its own module | W49 | TSK-0034 | Archive behavior parity, document governance suite, script manifest |
| W51 | 46 | Write the rule text behind the partly met request lines | W50 | TSK-0035 | Agent governance, language check, routing tests, metadata contracts |
| W52 | 47 | Record the investigations, owner decisions and currency fixes | W51 | TSK-0036 | Metadata contracts, links, corpus and archive, workflow contract, tests |
| W53 | 48 | Accept the one approved terminal Task `Resolves` correction | W52 | TSK-0037 | RED and GREEN tests, end-to-end check, spec package tests, lint |
| W54 | 49 | Accept ADR-0050 and archive the Vault ADRs it supersedes | W53 | TSK-0038 | Changed metadata, metadata contracts, links, corpus and archive |
| W55 | 50 | Record the open Spec reconciliation and promote the OpenTofu documents | W54 | TSK-0039 | Package pull requests, metadata contracts, changed metadata, links |
| W56 | 51 | Capture actual workspace roots, source identity and safe before/after fingerprints | None | TSK-0040 | Git/non-Git and boundary regression |
| W57 | 52 | Implement scan/compare/validate and publish independent census denominators | W56 | TSK-0040 | Unit, integration, CLI and isolated render probes |
| W58 | 53 | Reconcile historical acceptance with current evidence and explicit residuals | W56 | TSK-0040 | Current Task/criterion readback and ledger validation |
| W59 | 54 | Bind single writers and exact leaf-owner handoffs to current file fingerprints | W56 | TSK-0040 | Lease conflict and ownership validation |
| W60 | 55 | Recheck official sources and record bounded product applicability | W56 | TSK-0040 | Direct official-source consultation and independent review |
| W61 | 56 | Reconcile selected caller, DNS, listener, service-DNS, host and gateway port contracts | W56 | TSK-0041 | Focused source and isolated Compose/route contracts |
| W62 | 57 | Preserve browser, application and machine authentication boundaries and direct-backend protections | W61 | TSK-0041 | Negative route and controlled OIDC contract tests |
| W63 | 58 | Reconcile DEV/MNG environment and readiness evidence without promoting liveness to function readiness | W61 | TSK-0041 | Environment, readiness and unsupported-variable regressions |
| W64 | 59 | Retain shared MNG Valkey default and align named ACL, dedicated opt-in and safe secret delivery contracts | W61 | TSK-0041 | Synthetic-secret, ACL and persistence-contract regressions |
| W65 | 60 | Publish bounded connection evidence and exact P03–P08 handoffs, including the Grafana exception review | W61, W62, W63, W64 | TSK-0041 | Ledger validation, document contracts and independent review |
| W66 | 61 | Reconcile local-only model actors, endpoint and non-fallback boundaries | W61, W65 | TSK-0042 | Model-route policy and negative-contract tests |
| W67 | 62 | Add bounded Open Notebook model-registration planning and preserve recovery/registration distinctions | W66 | TSK-0042 | Synthetic API, persistence and conflict/rollback tests |
| W68 | 63 | Tighten external runner source isolation without changing common resource owners | W61, W64 | TSK-0042 | Runner configuration and synthetic denial tests |
| W69 | 64 | Bind automation-tool policy to approved destination and bounded requests before credential use | W66 | TSK-0042 | URL/DNS/redirect, budget and authority-negative tests |
| W70 | 65 | Reuse Wiki preparation and publish P03 evidence axes and leaf-owner handoffs | W66, W67, W68, W69 | TSK-0042 | Wiki contract/evaluation, Task, ledger and independent review |
| W71 | 66 | Reuse current DEV/MNG ownership and bind source, initialization and restore responsibilities | W56 | TSK-0043 | Ownership/provisioner regression and current-source evidence |
| W72 | 67 | Repair Airflow URI construction, bounded input quarantine, data_version and metadata-preserving isolated restore | W71 | TSK-0043 | RED/GREEN unit, integration, CLI and actual isolated Worker/restore tests; changed code coverage at least 80% |
| W73 | 68 | Reconcile current CDC/Avro consumers and preserve the platform_dev acceptance scope | W71 | TSK-0043 | Current connector/provisioner/source readback; explicit Opsflow deferral and resume contract |
| W74 | 69 | Reuse Opsflow quality blocking and reconcile optional analytics smoke versus business publication | W72 | TSK-0043 | Invalid-input/no-publication tests and source-to-consumer evidence |
| W75 | 70 | Defer a new experiment until actual dataset, time field, target, baseline and owner exist | W71 | TSK-0043 | Explicit missing-input and no-private-inference record |
| W76 | 71 | Preserve optional Iceberg platform acceptance and document workload deferral and recovery limits | W71 | TSK-0043 | Version-specific maintenance evidence, current consumer and historical receipt mapping |
| W77 | 72 | Reuse historical C19/C22 queue/schedule acceptance and reconcile current source/image scope | None | TSK-0044 | Exact-version source/consumer readback and bounded regression; current private/live state remains separate |
| W78 | 73 | Add approval-bound one-shot no-send dead retry, restored-sending quarantine and in-flight recovery barrier | W77 | TSK-0044 | RED/GREEN SQL/Node/CLI and controlled isolated normal/denial/interruption/recovery cases; preserve history and uncertainty |
| W79 | 74 | Preserve queue-mode default storage and reject binary input in the selected notifier | W77 | TSK-0044 | Exact-source/default readback and notifier binary-rejection regression; no new storage or binary consumer |
| W80 | 75 | Add opt-in authenticated Mailpit STARTTLS fixture and next-execution same-ID credential refresh proof | W78 | TSK-0044 | Controlled TLS/auth success/refusal, same-ID refresh, bounded owned rehearsal, independent review and local gates |
| W81 | 76 | Reconcile catalog, generated views and supported secret delivery contracts without duplicate identities | None | TSK-0045 | Public catalog/generator regressions and value-free source review |
| W82 | 77 | Implement bounded read-only full environment and registry structure comparison | W81 | TSK-0045 | RED/GREEN CLI, value-redaction, unsafe path and interrupted-read tests |
| W83 | 78 | Preserve scoped OpenBao trust, custody and recovery acceptance and classify current residuals | None | TSK-0045 | Source/version and historical actor/criterion evidence |
| W84 | 79 | Reconcile completed/held consumers and hand off n8n credential refresh ownership | W81 | TSK-0045 | Catalog/consumer binding review and synthetic contract regressions |
| W85 | 80 | Harden bounded SMTP public/private readers and preserve canonical alias semantics | None | TSK-0045 | FIFO/growth/rebind, equality/absence and regression tests |
| W86 | 81 | Inventory retirement readers and preserve protected recovery copies without deletion | W83–W85 | TSK-0045 | Read-only source evidence, owner/hold and P09 handoff |
| W87 | 82 | Implement source-bound producer companion selection and guarded operator start planning | None | TSK-0046 | RED/GREEN source closure, safe CLI and start-stub tests |
| W88 | 83 | Add selection-bound expected scrape, backend and freshness signals with dashboards and alert rules | W87 | TSK-0046 | Synthetic configuration, promtool rules and isolated metrics checks |
| W89 | 84 | Reuse authenticated OTLP and test pinned Alloy delivery and outage recovery | None | TSK-0046 | Existing quality regressions and owned isolated Alloy/Prometheus proof |
| W90 | 85 | Bind HOME/profile expected-state and recovery handoffs without changing operating resources | W87, W88, W89 | TSK-0046 | Selection on/off, absent inventory, owner review and scoped evidence |
| W91 | 86 | Hand fresh source review to successor W109/TSK-0052 | None | TSK-0047 | Historical source receipts and explicit successor ownership; fresh lookup remains separate |
| W92 | 87 | Evaluate selected Valkey and n8n compatibility bundles without promoting a candidate to operation | W91 | TSK-0047 | Pin/consumer/source checks and bounded isolated ACL, queue, restore and runner regressions |
| W93 | 88 | Preserve Storybook 10.6.3 and verify its tracked lock in a clean isolated installation | W91 | TSK-0047 | Isolated install, lint/typecheck/build and scoped UI/MCP/OIDC regression evidence |
| W94 | 89 | Hand exact artifact verification to successor W110/TSK-0052 | W91, W92 | TSK-0047 | Historical receipts and explicit successor ownership; no cross-artifact inference |
| W95 | 90 | Record the fifteen current role comparisons with public-source/consumer evidence and explicit unknowns | None | TSK-0048 | DATA-0096 role rows, preserved historical decisions and no deletion inference |
| W96 | 91 | Preserve common controls while binding base/overlay provenance and measurement inputs to canonical sources | W95 | TSK-0048 | RED/GREEN synthetic overlay, exception and canonical-binding checks; runtime remains separate |
| W97 | 92 | Reuse accepted C1–C6 placement and record only measured drift as a future candidate | W95 | TSK-0048 | Read-only current-source comparison and explicit no-migration boundary |
| W98 | 93 | Reject unsafe or incomplete retirement manifests without creating an eligible deletion target | W95 | TSK-0048 | RED/GREEN manifest parser and owned-fixture rejection checks; apply remains blocked |
| W99 | 94 | Normalize current document evidence and acceptance contracts without rewriting completed Task bodies | None | TSK-0049 | Generation-7 document contract and sequential metadata/corpus/link checks; failures remain explicit |
| W100 | 95 | Register existing P03 public validation and correct required P04/P05 selector expectations | W99 | TSK-0049 | Public plan/parity and exact selector tests in registered contexts |
| W101 | 96 | Align hook and governance wording with active repository-change scope while preserving fail-closed admission | W99 | TSK-0049 | Synthetic payload and temporary-Git-fixture regressions |
| W102 | 97 | Preserve result lifecycle and record local QA/CI residuals without upgrading them to remote acceptance | W99–W101 | TSK-0049 | EvidenceStore lifecycle and explicit NOT_RUN remote/operational outcomes |
| W103 | 98 | Bind new report items to persisted collector receipts and scheduled execution identity without granting producer-signature authority | None | TSK-0050 | RED/GREEN collector, receipt binding, source-quality and SSRF/interrupt regressions |
| W104 | 99 | Validate exact Gateway durable receipts and preserve corrupt or uncertain direct-submission records without implicit replay | W103 | TSK-0050 | Direct outbox, receipt-contract, concurrency and response-loss regressions |
| W105 | 100 | Preserve selected Export 2.0 and distinguish synthetic ACK from recorded Export 1.0 Windows ACKs | W104 | TSK-0050 | Isolated Export 2.0 manifest/fixture contract; external Windows acceptance remains NOT_RUN |
| W106 | 101 | Bind Attester retry and SQLite backup/restore to one report's stored evidence and state | W104 | TSK-0050 | Mixed-record, tamper, interruption, concurrent replay and owned backup/restore regressions |
| W107 | 102 | Publish current trust-boundary, route and external-receiver handoffs without mutating watched routes | W103–W106 | TSK-0050 | Documentation/readme/runbook checks, offline gate and explicit operational/remote residuals |
| W108 | 103 | Preserve the six-step Opsflow HOME installation that TSK-0051 records | W72 | TSK-0051 | The six installation step checks and the owner decision recorded in TSK-0051; no repeat installation |
| W109 | 104 | Give every current ledger entry a fresh review and reviewed decision from official sources | None | TSK-0052 | `security_update_gate` exit 0, or each unreviewable entry recorded as a residual |
| W110 | 105 | Bind each selected artifact to its own signature, provenance and SBOM evidence | W109 | TSK-0052 | Per-artifact Cosign or publisher verification receipts; missing material recorded |
| W111 | 106 | Assess108 master requirements and supplements; align current guidance and preserve residual owners | None | TSK-0053 | Task-owned assessment, unchanged terminal bodies, metadata/links/lifecycle and independent review |
| W112 | 107 | Diagnose and restore the scheduled Hermes `devops` daily brief | None | TSK-0054 | One scheduled run submitted and its alerts resolved, or the external cause recorded |
| W113 | 108 | Collect host-run Hermes OTLP traces, logs and gateway metrics through an authenticated Alloy receiver | None | TSK-0055 | Receiver and route tests, dashboard contract, then one live trace, log and metric readback after the approved apply |
| W114 | 109 | Assess and correct the v14.2 W01 governance obligations GOV-01 to GOV-08 and SUP-12 against their canonical owners | None | TSK-0056 | Per-ID owner, approval and adoption trace; reproduced gaps fixed with regression; metadata, links, contract and renderer checks |
| W115 | 110 | Assess ARC-01 to ARC-09 (v14.2) and W02-A, W02-B, R147-08, QA-C04, WP-19, WP-20 and OPEN-ARCHIVE (v14.7), and prove readiness and byte recovery for each removal candidate before any removal | W114 | TSK-0057 | Per-ID trace; per-candidate readiness, commit:path reachability and byte comparison; blocked cases recorded; removals only on owner approval |
| W116 | 111 | Assess DOC-01 to DOC-12 and SUP-11 and change the template, metadata and relation contract only for reproduced gaps | W115 | TSK-0058 | Per-ID trace; each changed key, section or table with producer, consumer and passing and failing tests; current documents migrated, history unchanged |
| W117 | 112 | Assess the v14.7 W00 obligations and the common-contract differences, correct conflicting current guidance and hand off each remaining difference | W116 | TSK-0059 | Read denominator, PR and OPEN-01 to OPEN-14 tables, per-file handoff table with one writer each; metadata, links and lifecycle checks |
| W118 | 113 | Assess the v14.7 W01 governance obligations, record local adoption of each common contract revision and correct conflicting policy | W117 | TSK-0060 | Per-ID verdicts, adoption table with contract revision and approval source, changed policy with metadata, links, governance contract and renderer checks |
| W119 | 114 | Give each requirement identity in REQ-0024 to REQ-0027 and each REQ-0003 quality requirement its own acceptance condition without adding an obligation | W116 | TSK-0061 | Per-ID coverage check, owner approval of the wording, metadata, links and lifecycle checks |
| W120 | 115 | Correct the W00 to W03 results that deviate from their requirements: glossary common rows, the never-retire policy rule, TemplateDefinition contract binding, and R07/R08 relation and link types | W119 | TSK-0062 | Contract comparison per row, RED and GREEN tests per contract change, metadata, links, lifecycle and governance checks, independent review |
| W121 | 116 | Bind the Registry `common` heading values to the profiles' common form and read them in the Spec Package reader (H-07); state the promotion owners, state axes, transition events and acceptance and readiness rules in the SDLC policy; record a verdict per W04 ID | W120 | TSK-0063 | RED and GREEN Registry and reader tests, reader regression suites, per-ID verdicts with handoffs, metadata, links, lifecycle and governance checks, independent review |
| W122 | 117 | Enforce the W05 handoffs a checker can hold: disposition reachability, the TemplateDefinition empty rule, the glossary-contract comparison, the Release role guard, operations currency and link types; record a verdict and owner per handoff | W121 | TSK-0064 | RED and GREEN Registry, TemplateDefinition and metadata tests, historical Registry validation, metadata, links, lifecycle and governance checks, independent review |
| W123 | 118 | Derive reverse lookups and Change Impact from `parent_ids`, `supersedes` and untitled or `normative` links in a report-only `check-document-links.py --impact`; require each `consumer_paths` entry to be a tracked file; state both in the protocol | W122 | TSK-0064 | RED and GREEN link tests, links and lifecycle checks, independent review |
| W124 | 119 | Remove SPEC-0248, 0249, 0250, 0260, 0264 and 0265 under the retirement preconditions: Promotion Receipt per package, lineage in the Stage 01 and 02 owners, consumers updated, numbers reserved, last commit and reachability recorded | W123 | TSK-0064 | Corpus lifecycle, links alignment and commands, metadata check-changed, governance contract, script manifest, unit regression |
| W125 | 120 | Gate crosswalk and typed `guarantee` (QA-C05); PASS reuse bound to lock digests and the Grype database identity (QA-C07); staged-index tests named (QA-C08); full SemVer 2.0.0 with precedence comparison; local timing baseline (QA-08); version-object inventory columns | W124 | TSK-0064 | RED and GREEN gate, evidence, release and Registry tests, workflow-contract and manifest checks, independent review, remote candidates |
| W126 | 121 | Bind the twelve Git action cells; shard hosted CI under one aggregate `candidate-quality` and wire the ten W05 leaves; allow Git automatic merge subjects; test the commit-msg hook, staged filenames and hook installation; refuse release downgrades; state the review path and no-model-API scope; apply the approved SHA pinning and immutable releases; record W06 verdicts | W125 | TSK-0065 | RED and GREEN gate, adapter, release and hook tests, workflow-contract and manifest checks, remote read-back, independent review, remote candidates |
| W127 | 122 | Record the 3.0.1 W00-DELTA baseline, the pull requests since criterion 121, a verdict per docker-profile item and one receiving work unit per remaining difference | W126 | TSK-0066 | Source review with read scope, package structure check, metadata, links and lifecycle checks |
| W128 | 123 | Audit TSK-0066 against the W00-DELTA prompt; record mounts, tools, PR diff review, external sources, verdict axes and latency; correct D-03; hand D-11 and D-12 to their work units | W127 | TSK-0067 | Source and diff review, metadata, links and lifecycle checks |
| W129 | 124 | Verdict per rule; adopt `repository-vocabulary` 3.0.1 with the Korean column; review by risk; draft authority rule; template version fix | W128 | TSK-0068 | RED and GREEN Registry and lifecycle tests, governance contract, renderer parity, metadata and links checks, independent review |
| W130 | 125 | Audit TSK-0068; policy inventory; restrict document and contract versions to X.X.X (Q03); fit and violation cases; latency | W129 | TSK-0069 | RED and GREEN schema tests, active metadata check, independent review |
| W131 | 126 | Classify every open Task; record the owner's per-item withdrawals; fix status lag; confirm closed audit questions stay inactive; list cutover targets without changing them | W130 | TSK-0070 | Source review, lifecycle and metadata checks, read-only remote inventory |
| W132 | 127 | Explicit subnets for `n8n_ollama_net`, `opsflow_capture_net` and `opsflow_notifier_db_net`; contract test; AD-0026; recreate only those networks and their four containers | W131 | TSK-0071 | RED and GREEN contract test, Compose render and policy checks, independent IaC review, runtime read-back |
| W133 | 128 | Split contract identity and version in the Registry and its projection; check document numeric and historical version boundaries | W130 | TSK-0072 | RED and GREEN version and projection tests, version fixtures, historical Registry check, independent review |
| W134 | 129 | Compare the role purposes and close demonstrated document structure gaps | W133 | TSK-0073 | RED and GREEN form tests, corpus checks, independent review |
| W135 | 130 | Preserve draft authoring and verify the authority, lifecycle and relation boundaries; reject explicit prose placeholders in effective documents | W134 | TSK-0074 | Focused authoring and lifecycle tests, relation checks, corpus checks, independent review |
| W136 | 131 | Record the Stage 01, 02, 05 and 90 denominator and actual semantic coverage; correct demonstrated mismatches with their sources and preserve implementation obligations | W129 | TSK-0075 | Claim readback, focused synthetic command checks, affected metadata and links, corpus lifecycle, review of high-risk claims |
| W137 | 132 | Trace delivery and local feedback, preserve unique checks, share immutable inputs, and fail closed on missing or changed required execution | W128 | TSK-0076 | Paired local timing, selection and evidence fixtures, document regressions, independent review |
| W138 | 133 | Verify installed Git routes, select cumulative PR and final merge paths, align style scope, and avoid unnecessary checkout history where possible | W137 | TSK-0077 | Trace2, real Git fixtures, workflow projection and independent review |
| W139 | 134 | Bind a brief to the request, compare exact actions and stop stale dependent work | W129 | TSK-0078 | Provider-shaped hook fixtures, explicit delegation preflight and independent review |
| W140 | 135 | Preserve native event behavior and account for runtime evidence | W129 | TSK-0079 | Hook command regressions, provider parity, native observations and independent review |
| W141 | 136 | Reconcile W00–W07 sources, outcomes and open requirements, and repair reproduced mismatches | W128, W129, W131, W133, W134, W135, W136, W137, W138, W139, W140 | TSK-0080 | Per-prompt findings, RED/GREEN checks, authenticated existing candidate evidence, independent review and candidate gate |
| W142 | 137 | Track the 4.0.0 core and its schema, pin them in the Registry, bind or classify every template role, and check bound roles in `check-contracts` | W134 | TSK-0081 | RED and GREEN conformance tests, contracts and active metadata, independent review |
| W143 | 137 | Move the guide, runbook, operations and governance policy, incident and postmortem forms and their current documents to the core | W142 | TSK-0081 | Conformance, active metadata and links on the moved documents |
| W144 | 137 | Move the research, audit and data reference forms and their current documents to the core | W142 | TSK-0081 | Conformance, active metadata and links on the moved documents |
| W145 | 137 | Move the root, stage and service README, agent instruction and skill forms and their current documents to the core | W142 | TSK-0081 | Conformance, active metadata, provider renderer and links |
| W146 | 137 | Move the requirement, architecture and decision forms and their current documents to the core | W142 | TSK-0081 | Conformance, active metadata, lifecycle and links |
| W147 | 137 | Move the Spec, Plan and Task forms to the core through a new lifecycle generation for new packages; keep terminal Tasks in their recorded form | W142 | TSK-0081 | Lifecycle generation tests, conformance and corpus lifecycle |
| W148 | 138 | Charge each snapshot its verified memory export size, never lower a charge on settlement, and reconcile before the daily export | W141 | TSK-0082 | Capacity and backup RED and GREEN tests, orchestrator contract |
| W149 | 138 | Exclude the shared memory from backups and remove its earlier backups that no lock retains | W148 | TSK-0082 | Orchestrator contract tests and an exact removal inventory |
| W150 | 138 | Add baseline, kind, validity and supersession to memory records with an explicit migration, plus selective export and erase | W148 | TSK-0082 | Store RED and GREEN tests and a synthetic migration copy |
| W151 | 138 | Observe a Claude write, a Codex read and update, and the Claude read of the latest revision | W150 | TSK-0082 | Native cross-provider observation |
| W152 | 139 | Match IDs, source paths, spacing-free Korean and all terms among admissible records, with selection reasons, conflict flags, a data-only marker and one read snapshot | W150 | TSK-0083 | Synthetic recall evaluation RED and GREEN against the earlier search, latency split |
| W153 | 139 | Observe that a withdrawn or erased record leaves both providers' recall | W152 | TSK-0083 | Native Claude and Codex search observation |
| W154 | 140 | Capture redacted visible prompts and event metadata from the hook dispatcher, reconcile Claude transcripts by cursor, prune after 90 days and report completeness | W150 | TSK-0084 | Capture RED and GREEN tests, manifest and routing checks |
| W155 | 140 | Observe native capture from a Claude session and a Codex session | W154 | TSK-0084 | Native capture status for both providers |
| W156 | 141 | Analyse captured sessions with deterministic rules under a lease, per window, into reviewable candidates on a daily user timer | W154 | TSK-0085 | Analysis RED and GREEN tests, manifest and routing checks |
| W157 | 141 | Observe a real scheduled run, a duplicate run and a missed-window catch-up | W156 | TSK-0085 | Timer journal, status record and run table |
| W158 | 142 | Move the eight shared policies to `docs/00.workspace/`, rewrite live references, map the responsibility layers and teach the link, metadata, contract and gate checkers the new home | None | TSK-0086 | Link, metadata, lifecycle, contract and renderer checks; moved-link and baseline RED and GREEN tests |
| W159 | 143 | Survey the server Docker and block every-profile Compose starts with a hookify rule, rules R149 and R150 and a rule test | None | TSK-0087 | Rule RED and GREEN tests, dispatcher probe, native Claude and Codex refusal |
| W160 | 144 | Plan the 19 numbered docs subfolder moves for Q07 and rehearse them in a disposable worktree to list every consumer | None | TSK-0088 | Collision review, rehearsal checker results, unchanged real tree and allocator |
| W161 | 145 | Record, observe and score P30, P50 and P80 task forecasts in a private append-only store | None | TSK-0089 | Forecast RED and GREEN tests, manifest and routing checks, one real forecast and outcome |
| W162 | 146 | Dispatch dependent work units to shell workers in separate worktrees with fenced leases, cancellation and checked integration | W161 | TSK-0090 | Dispatch RED and GREEN tests, manifest and routing checks, real two- and one-worker runs and a real cancel |
| W163 | 147 | Add the medium review class, the reachable-input severity rule and review timing records, and run late fresh-context reviews of PRs 1105, 1108 and 1109 | W162 | TSK-0091 | Contract, renderer, metadata and link checks; two real read-only reviews with timings; fixes with RED and GREEN tests |
| W164 | 148 | Fix the local Restic forget-prune grouping, prune once on approval, and add an on-demand observe command with failure owners | W163 | TSK-0092 | Restic grouping RED and GREEN, real prune with sizes, observe tests and a real observe report |
| W165 | 149 | Add a read-only HOME start check that expands the dependency closure and refuses an empty or whole-project start, and record the LAB sandbox and Kubernetes context boundaries | W164 | TSK-0093 | Select RED and GREEN, a real select run, a closure oracle over every HOME service, the profile control and the boundary observations |
| W166 | 150 | Prove the canonical commands and checks run without the 4.2.0 package or staging content, list staging owners and delete only an owner-approved leftover | W165 | TSK-0094 | Package reference scan, clean-worktree suites, checks and commands, and the approved deletion |
| W167 | 151 | Judge every prerequisite criterion with the owner, list runtime remainders and rehearse the cutover allocation read only | W166 | TSK-0095 | Acceptance ledger, journal reconciliation and cutover rehearsal |
| W168 | 152 | Move every classification folder to `NN.name`, move workspace architecture, vocabulary and approval boundaries into the workspace classes, convert every consumer and test, and move product runtime rules to their product owners | W160 | TSK-0096 | Link, corpus, metadata, catalog, contract, manifest and renderer checks; governance and validation test modules against a clean `main` baseline |
| W169 | 153 | Triage CodeQL, rerun the venv-only test modules, record the owner's acceptances, add the environment and maintenance guides and move the RUN-0021 workspace sections | W168 | TSK-0097 | Alert triage, venv test run, link, metadata, catalog, corpus, manifest and contract checks |
| W170 | 154 | Reconcile the current Docker workspace with remediation 1.1.0 and confirmed Q-01–Q-04; preserve matching completed work, map owners/consumers, and route actual defects, observations and changed decisions | None | TSK-0098 | Finding/path/decision-delta coverage; changed metadata, links, corpus lifecycle, changed-selector explanation, diff check and required PR checks |
| W171 | 155 | Split document regressions by actual consumers, restrict content validation to changed/inbound scope, share immutable parsing/history inputs and preserve fail-closed candidate aggregation | W170 | TSK-0099 | RED/GREEN gate and document tests; same-input timing; workflow/manifest/ownership/document checks; independent review and hosted PR checks |
| W172 | 156 | Observe installed local hooks and timings; repair source-index drift, unborn/empty staged diagnostics and complete fail-closed push records while retaining narrow checks | W171 | TSK-0100 | Same-input offline timing; RED/GREEN existing shell and installed-guard regressions; scoped syntax, document and manifest checks; independent delta review; normal hooks and hosted candidate |
| W173 | 157 | Reconcile policy and architecture ownership, separate common/local vocabulary with complete consumer updates, remove copied bootstrap order and align rule_owner prose | W172 | TSK-0101 | Profile and route RED/GREEN, pinned vocabulary/template/heading regressions, existing rule-owner negatives, changed document and canonical/provider checks, independent review and required hosted candidate |
| W174 | 158 | Adopt common envelope, metadata and payload bindings; migrate actual template/native/semantic consumers and current normative sources while preserving historical evidence | W173 | TSK-0102 | Envelope/metadata/IF/AC/native/relation/version RED/GREEN, representative output consumption, affected regressions, one justified corpus validation, independent protected-surface review and actual current candidate |
| W175 | 159 | Reconcile current SDLC duties and typed workspace-guide authority; align normative relation rules and migrate actual owners/consumers while preserving incomplete obligations | W174 | TSK-0103 | Draft/active/type/scope/script-use RED/GREEN; affected Registry/manifest/document regressions and corpus checks; independent policy/security review; normal hooks and current hosted candidate |
| W176 | 160 | Align impact-based review policy, real native parent/tool boundaries and reporting; reuse valid Codex spawned proof and observe only the missing current Claude route | W175 | TSK-0104 | Focused existing policy/producer checks, bounded real read/refusal/review evidence, protected boundary review and normal current-candidate delivery |
| W177 | 161 | Complete P07 shared resource admission and owned execution lifecycle in existing Compose/LAB/dispatch consumers; reuse verified selected native routes | W176 | TSK-0105 | Focused RED/GREEN race, union, numeric budget, spawn-gap, PID identity, token cleanup tests; bounded real selected environment; manifest/routing/docs and independent boundary review plus normal hosted delivery |
| W178 | 162 | Gate the first recognized edit on a bound brief once a request is observed, show a one-time user notice per bound revision and keep a bindable draft route | W177 | TSK-0106 | Focused RED/GREEN gate, notice, draft and dispatcher tests; one bounded native refusal-then-edit per supported provider; governance and document checks plus normal hosted delivery |
| W179 | 163 | Add D09 source states, conflicted exclusion, typed request values and the revision-bound promotion outbox to the existing memory and analysis stores | W178 | TSK-0107 | Focused RED/GREEN memory, retrieval and promotion tests; a disposable-clone CLI promotion; read-only real store reads; governance and document checks plus normal hosted delivery |
| W180 | 164 | Apply the D10 capture and analysis delta: redact-then-cap, 30/90-day expiry, final response, ingest-sequence cursor, accumulated provenance, backlog and a checkout-bound timer | W179 | TSK-0108 | Focused RED/GREEN capture, analysis and observe tests; a synthetic-store CLI run; the real store migration and timer move observed after merge; governance and document checks plus normal hosted delivery |
| W181 | 165 | Score forecasts per task type and time basis, count the comparable prior sample, link outcomes to their revision and add blocked and open states | W180 | TSK-0109 | Focused RED/GREEN forecast and observe tests; a real pre-start forecast and outcome for TSK-0109; governance and document checks plus normal hosted delivery |
| W182 | 166 | Add Claude and Codex provider units to the existing dispatcher with a brief check, a provider sandbox profile and recorded results, and run two real independent workers | W181 | TSK-0110 | Focused RED/GREEN dispatcher and adapter tests; a real two-worker Claude run with overlap and integration; governance and document checks plus normal hosted delivery |
| W183 | 167 | Link dispatch, provider cost, analysis candidates and their Task and effect in the observe report, expire dispatch run text and folders, and record the real backup results in their owner Task | W182 | TSK-0111 | Focused RED/GREEN observe, analysis and dispatch tests; a read-only observe report on the real stores; governance and document checks plus normal hosted delivery |
| W184 | 168 | Read the HOME job role from the `hy-home.role` label in the selector, the operating start and the common-controls check, and label the job templates and k6 | W183 | TSK-0112 | Focused RED/GREEN selector, start, controls and real-root role tests; a read-only selection on the real model; governance and document checks plus normal hosted delivery |
| W185 | 169 | State the one-off artifact lifecycle, classify the staging surface by consumer and remove only owned finished artifacts | W184 | TSK-0113 | Governance and document checks; the staging tracking test; an exact-path removal by the owner; normal hosted delivery |
| W186 | 170 | Record owner acceptance, the P17 readiness ledger and the remote-ref preparation | W185 | TSK-0114 | Document checks; read-only CI, ref and store observations; normal hosted delivery |
| W187 | 171 | Re-observe workspace identity, the Compose inventory and the Spec Package census at current `main`, reuse accepted inventory work and route each open item to one next owner | W186 | TSK-0115 | Value-free Compose counts, read-only runtime listing, package verifier, inventory tests and document checks; normal hosted delivery |
| W188 | 172 | Reuse accepted OpenBao and secret results, remove the LAB-only renderer grants and Agent templates with re-pinned digests, and record the owner window and the AI-011/INFRA-008 rotation | W187 | TSK-0116 | Secret structure, SMTP and catalog checks; OpenBao and secret test modules; document, manifest, Compose and hardening checks; normal hosted delivery |
| W189 | 173 | Census and probe every route from server A, align the GDE-0079 no-SSO table with the route contract under a regression, and record the B-side checks and open host items | W188 | TSK-0117 | Route census, TLS-verified unauthenticated probes and negatives, RED/GREEN route-table test, route contract tests, document checks; normal hosted delivery |
| W190 | 174 | Add the sandbox API and runner to the HOME selection, update the privileged exception, verify the plan and running boundaries, and record the open D06 items | W189 | TSK-0118 | HOME plan, selector and contract tests, conftest, hardening, catalog and document checks; normal hosted delivery |
| W191 | 175 | Run the approved D06 runtime checks for local Ollama, the Code Runner and the Assistant sandbox, review the Wiki and tool comparison preconditions, and name the owner steps | W190 | TSK-0118 | Worker and Hermes inference, cancel and recovery, runner and inner-container probes with cleanup, Wiki contract tests, document checks; normal hosted delivery |
| W192 | 176 | Build the repository-docs corpus, run BM25, Qdrant dense and hybrid retrieval with a time-ordered split, log to MLflow and delete the collection | W75 | TSK-0119 | Unit tests, script manifest, the evaluation run and its MLflow record |
| W193 | 177 | Record the D03 census, add the oauth2proxy and airflow mng-valkey roles with consumer wiring, switch the n8n default to its named role, record the ComfyUI volume risk, and switch HOME | W192 | TSK-0120 | ACL, URI, wiring and catalog tests; isolated Valkey and Celery run; HOME login, broker and recovery checks; document checks; normal hosted delivery |
| W194 | 178 | Fix the Airflow 3.4.0 DB publication guard for the base image's default trust store, repin the native rehearsal to the running image and read the current try, and run the isolated rehearsal | W193 | TSK-0121 | RED/GREEN adapter test, Opsflow contract and rehearsal suites, isolated native rehearsal on the 3.4.0 image, document checks; normal hosted delivery |
| W195 | 179 | Record the D05 changed inputs, check the rebuilt notifier node on the live worker with a synthetic Mailpit claim, check Hermes delivery health, and route the stale notifier rehearsal pins to D09 | W194 | TSK-0122 | Live node load and send with negatives, Mailpit readback and delete, unit and journal observation, document checks; normal hosted delivery |
| W196 | 180 | Recheck the D06 inputs changed after criteria 174 to 176: a local model call on Ollama 0.40.18, the local-only settings, and the 1.16.0 sandbox network boundary; route the superseded inner images to D11 | W195 | TSK-0123 | Consumer chat call, setting readback, inner-container probes with cleanup, document checks; normal hosted delivery |
| W197 | 181 | Recheck the private structure after the D03 and Terrakube key changes, run the owner-approved metadata sync, name the remaining private-only entries for the owner, and check OpenBao and the Agent | W196 | TSK-0124 | Value-free structure and SMTP checks, sync and sync check, catalog tests in the project venv, OpenBao status, document checks; normal hosted delivery |
| W198 | 182 | Add the registered Lifecycle Events table to the Task template and the Task role design, move the SPEC-0212 Tasks whose criteria are all accepted to `completed` and the executing ones to `in-progress` with their event chains, refresh stale Next Owner text, and retarget the retired n8n Ollama overlay input of the connection model | W197 | TSK-0125 | RED/GREEN template and connection-model tests, document governance suite, metadata check-active and check-changed, corpus lifecycle, link alignment, Spec package load; normal hosted delivery |
| W199 | 183 | Recheck every D11 cleanup candidate at runtime, remove the owner-approved superseded images, inner sandbox images, probe workflow and retired Kafka Connect topics by exact identifier, hand the empty anonymous volume list to the owner and keep data-bearing volumes | W198 | TSK-0126 | Consumer checks, exact-ID removal readback, service health, document checks; normal hosted delivery |
| W200 | 184 | Add the model query and document prompts and `truncate: false` to the docs retrieval eval embedding call, and record the Qdrant and Ollama embedding contract and its consumer in the Qdrant guide, the Qdrant and AI READMEs and the MLflow runbook | W199 | TSK-0127 | RED/GREEN prompt test, live `/api/embed` smoke, document checks; normal hosted delivery |
| W201 | 185 | Run one HOME Airflow to n8n business input, restore the HOME backup population without independent restore evidence into isolated targets, observe the OpenBao audit reopening and the latest backups, and record every remaining step with its condition | W200 | TSK-0128 | Live DAG run readback, R2 scratch restore, mng-pg 5a rehearsal, disposable Valkey and Grafana, offline SeaweedFS volume read, manifest and key-name comparison; normal hosted delivery |
| W202 | 186 | Add the qdrant-api router, qdrant-api-auth middleware and traefik_qdrant_api_htpasswd secret, enable Qdrant JWT RBAC, register INFRA-010, AI-014 and AI-015, and document the owner provisioning in RUN-0034 | W201 | TSK-0129 | RED/GREEN route test, Compose baseline and secret schema tests, Compose validation, ledger rebind; normal hosted delivery; runtime checks after owner provisioning |

###### Current D06 v8 sandbox boundary
<!-- core-payload-level:4 -->

[TSK-0118](01.tasks/tsk-0118-d06-sandbox-home-v8.md) owns criterion174/W190 and criterion175/W191.

###### Current docs retrieval evaluation boundary
<!-- core-payload-level:4 -->

[TSK-0119](01.tasks/tsk-0119-docs-retrieval-eval.md) owns criterion176/W192.

###### Current D03 v8 data store boundary
<!-- core-payload-level:4 -->

[TSK-0120](01.tasks/tsk-0120-d03-data-storage-v8.md) owns criterion177/W193.

###### Current D04 v9 Airflow business boundary
<!-- core-payload-level:4 -->

[TSK-0121](01.tasks/tsk-0121-d04-airflow-analytics-v9.md) owns criterion178/W194.

###### Current D05 v9 notifier and Hermes boundary
<!-- core-payload-level:4 -->

[TSK-0122](01.tasks/tsk-0122-d05-n8n-hermes-v9.md) owns criterion179/W195.

###### Current D06 v9 model and sandbox boundary
<!-- core-payload-level:4 -->

[TSK-0123](01.tasks/tsk-0123-d06-ai-sandbox-v9.md) owns criterion180/W196.

###### Current D07 v9 secret structure boundary
<!-- core-payload-level:4 -->

[TSK-0124](01.tasks/tsk-0124-d07-openbao-secrets-v9.md) owns criterion181/W197.

###### Current D10 v9 document lifecycle boundary
<!-- core-payload-level:4 -->

[TSK-0125](01.tasks/tsk-0125-d10-docs-sdlc-v9.md) owns criterion182/W198.

###### Current D11 v9 cleanup boundary
<!-- core-payload-level:4 -->

[TSK-0126](01.tasks/tsk-0126-d11-cleanup-v9.md) owns criterion183/W199.

###### Current Qdrant and Ollama embedding boundary
<!-- core-payload-level:4 -->

[TSK-0127](01.tasks/tsk-0127-qdrant-ollama-embedding.md) owns criterion184/W200.

###### Current D12 v9 runtime and restore boundary
<!-- core-payload-level:4 -->

[TSK-0128](01.tasks/tsk-0128-d12-e2e-restore-v9.md) owns criterion185/W201.

###### Current blog-data Qdrant route boundary
<!-- core-payload-level:4 -->

[TSK-0129](01.tasks/tsk-0129-qdrant-vault-notes-api.md) owns criterion186/W202.

###### Current D02 v8 route boundary
<!-- core-payload-level:4 -->

[TSK-0117](01.tasks/tsk-0117-d02-network-auth-v8.md) owns criterion173/W189.
Server A observations are recorded; B-side acceptance stays with the owner.

###### Current D07 v8 secret boundary
<!-- core-payload-level:4 -->

[TSK-0116](01.tasks/tsk-0116-d07-openbao-secrets-v8.md) owns criterion172/W188.
The source change takes effect only through the owner window it records.

###### Current D01 v8 inventory boundary
<!-- core-payload-level:4 -->

[TSK-0115](01.tasks/tsk-0115-d01-inventory-v8.md) owns criterion171/W187. It
records observation and routing only; each open item stays with the owner it
names.

###### Current P16 acceptance boundary
<!-- core-payload-level:4 -->

[TSK-0114](01.tasks/tsk-0114-p16-accept.md) owns criterion170/W186. The
cutover is not ready while a required boundary in its ledger is open.

###### Current P15 cleanup boundary
<!-- core-payload-level:4 -->

[TSK-0113](01.tasks/tsk-0113-p15-cleanup.md) owns criterion169/W185. The
staging contract and tool cleanups stay; the lifecycle rule and the current
classification are added, and the 1.2.0 package stays until P17.

###### Current P14 Docker boundary
<!-- core-payload-level:4 -->

[TSK-0112](01.tasks/tsk-0112-p14-docker.md) owns criterion168/W184. The
selector, admission union and whole-stack refusal stay; the HOME job role
moves from the restart policy to an explicit label.

###### Current P13 observability boundary
<!-- core-payload-level:4 -->

[TSK-0111](01.tasks/tsk-0111-p13-observability.md) owns criterion167/W183.
The stores, timers and observe report stay; the report links what they
already hold. Criterion148 stays with TSK-0092 and its backup budget with the
owner.

###### Current P12 parallel provider boundary
<!-- core-payload-level:4 -->

[TSK-0110](01.tasks/tsk-0110-p12-parallel.md) owns criterion166/W182. The
DAG, leases, admission, cgroup scope and sandbox stay; provider units add a
brief check, a provider profile and recorded results. The real run uses the
merged dispatcher from the primary checkout, and Codex runs after its usage
limit lifts.

###### Current P11 forecast boundary
<!-- core-payload-level:4 -->

[TSK-0109](01.tasks/tsk-0109-p11-forecast.md) owns criterion165/W181. The
append-only store, pre-start scoring, censoring and the Wilson and pinball
computations stay; existing rows keep their values and gain empty new
columns. The P12 dispatcher and P13 observe consume the groups; forecast
error never becomes a gate.

###### Current P10 session capture and analysis boundary
<!-- core-payload-level:4 -->

[TSK-0108](01.tasks/tsk-0108-p10-sessions.md) owns criterion164/W180. The
capture hooks, transcript reconcile, lease fencing, deterministic rules and
the P09 outbox stay. Work runs in a linked worktree so the live hooks keep
the merged code; the real stores migrate on their first connection after
the merge, and the timer moves only for this checkout.

###### Current P09 shared memory boundary
<!-- core-payload-level:4 -->

[TSK-0107](01.tasks/tsk-0107-p09-memory.md) owns criterion163/W179. Schema 3,
CAS, search, capacity and the TSK-0082 round trip stay as observed; no store
migration is added. The real stores are only read; deciding a real candidate
and the R2 copy removal of criterion138 stay with their owners.

###### Current P08 native brief boundary
<!-- core-payload-level:4 -->

[TSK-0106](01.tasks/tsk-0106-p08-native-brief.md) owns criterion162/W178.
The brief schema, store and prompt hook stay as accepted in criterion134; this
unit changes only when an observed session may make its first edit and how the
user sees that a brief is bound. Native runs use the existing accounts and
installed CLIs within a small bounded budget.

###### Current P07 environment and admission boundary
<!-- core-payload-level:4 -->

[TSK-0105](01.tasks/tsk-0105-p07-environment.md) owns criterion161/W177.
Initial HEADc98e4e4f is the integrated P06 source/receipt. Reuse current LAB
and Compose selection and P06 enforced supported CLI evidence. The host has
Linux/cgroupv2, Docker29.9.2/Compose5.6.1,12CPU and33575419904bytes memory;
measurements are not approved allocation. Existing configured LAB host limits
and product0107 reserve/external allowances govern execution.

Order shared admission before consumer integration. One implementer owns the
shared host/daemon store and process identity helpers, one owns Compose/LAB
consumers, and one owns dispatch startup/recovery; disjoint mirrored tests
follow those scopes. Root owns the environment owner, binding/Task, manifest
and CI registration and integration evidence. Expand the registered exact file
scope before each mutating handoff. Use one common admission namespace across
linked worktrees and independent clones on the same selected host/daemon;
a per-clone SQLite store alone does not establish that boundary.

Keep pending reservations charged before spawn. A child records a stable
identity and waits for controller release before real execution; uncertain
or live resources cannot disappear merely because a lease clock expired.
Use actual current product inventory and existing closure/footprint producers,
not a narrowed test selection as the whole-product denominator. Keep root
Compose an operating path; a small owned LAB/component case uses dummy data,
explicit limits and project/token cleanup. No production deployment is a
verification shortcut. Finish focused regressions and static consumer checks,
then independent high-risk source review and normal commit/push/PR/merge.
Carry result-only additions and valid native proof; P08/P12 and final P17 do
not run. Actual owner acceptance remains independent of those results.

###### Current P06 independent-review boundary
<!-- core-payload-level:4 -->

The direct P06 request authorizes scoped implementation and normal Git/PR
integration. [TSK-0104](01.tasks/tsk-0104-p06-independent-review.md) owns
criterion160/W176. Completed11 and P00–P05 are maintained, not reimplemented.
Risk classification belongs to workspace quality; procedure and carry belong
to workflows; effective environment prerequisites belong to the existing
workspace environment guide; provider syntax stays in authored adapters.
Roles and review skills/prompts consume those owners and report actual
surface, enforcement, source write and scope-limited judgments. Regenerate
only registered provider projections when their canonical inputs change.

Keep the Codex0.169.0 read-only-parent child read/write-refusal proof in
TSK-0079 at its actual OS-write and pattern-hook-read scope. Its writable-parent
failures remain failed; no current obligation is dismissed by old exemptions.
Current Claude2.1.329 adds installed restrictive controls needing a bounded
actual selected-route observation. Use only native capabilities verified by
installed help/source, existing account and allowed model, at most600 seconds
per representative attempt and at most two actual workers; providers execute
sequentially. Use a supported turn/cost cap only when actually supported,
without presenting an estimate as billing. Plan one first attempt and one
repair-specific retry; no probe repeats on every commit or CI event.

Read-only discovery precedes exact writer scope binding. Separate policy and
native-adapter/environment ownership; no two writers share a file. The final
high-risk review covers actual authority/boundary changes once. A native
observation may supply that review only if it reads the real frozen inputs
and returns a genuine independent disposition. Record-only later additions
carry that result. Source setup and unsupported/missing runtime are distinct;
only a genuine environment-dependent observation may transfer to P07 with an
explicit check and owner. No work-dispatch rewrite, live service operation,
secret read, new subscription or final history/number reset is authorized.

###### Current P05 document and SDLC implementation
<!-- core-payload-level:4 -->

The direct P05 request authorizes scoped implementation, commit, push, PR and
merge. [TSK-0103](01.tasks/tsk-0103-p05-docs-sdlc.md) owns criterion159/W175
and current execution evidence from clean3ea422ae1. P04 PR1134/1135 and
matching completed11/P00–P04 behavior remain reusable at their verified scope.
No current Task acceptance is inferred from those integrations.

Use two narrow profiles, workspace-environment and workspace-maintenance,
sharing an English WorkspaceGuide definition and governance/workspace-guide
type. Bind both to the existing guide kind and workspace scope. Only the
active workspace-maintenance profile is eligible for mutating harness
documentation ownership; onboarding and generic governance/control remain
ineligible. Preserve the existing product Runbook path. The real manifest
validator must check syntax, registered profile, status/type/scope and actual
script use consistently, using the caller's root rather than a live-parent
contract fallback. No new type namespace or immutable CORE change is needed.

The coordinator owns this Spec/Plan/Task and current responsibility/disposition
records. Bounded implementers own disjoint Registry/template/guide/manifest
integration and validator/caller/test integration after exact path assignment.
Normative reciprocity corrections belong at REQ-0026 and their canonical
governance owner; current document lifecycle architecture and SDLC explain
the same boundary. The maintenance guide takes workspace procedures and
operation ownership; RUN-0021 retains product backup/restore and the shared
memory backup exclusion. Existing commands, limits and real operating behavior
are retained. Correct only actually conflicting guidance or consumers.

First witness draft/active admission and preservation failures, then update
typed profiles, real consumers and current guidance together. Check current
affected metadata, links, manifest and repository contracts; reuse P04 tests
whose guarantee and inputs still match. New behavioral branches retain small
persistent regressions. Review the final protected change independently and
use normal hooks plus the actual hosted candidate for delivery. Result-only
Task additions receive minimum document checks, not another full source QA.

Existing product/runtime duties stay with their current packages and owners.
TSK-0097 retains criterion153, its historical required NOT_RUN alert dismissal
and actual acceptance state; this unit supplies its separately deferred guide
promotion/owner transition. Terminal Task bodies are unchanged. P17 owns final
package removal, numbering and history after obligation readiness and receipt
checks; no file-count or permanent historical-preservation gate is added here.

###### Current P04 template implementation
<!-- core-payload-level:4 -->

The direct P04 1.1.0 request authorizes this unit's implementation and normal
commit, push, PR and merge. [TSK-0102](01.tasks/tsk-0102-p04-templates.md)
owns criterion158/W174 and all execution evidence. Baseline562878ae9 includes
P03 source and receipt; matching completed P00–P03 and the eleven earlier
areas remain reused. New uniform outer structure is expanded scope, not a
retroactive failed judgment of the completed role payload work.

The coordinator owns the formal common contract, shared common_document.py
payload/metadata API, Registry/schema/TemplateDefinition integration, common
Markdown definitions, current-source format migration, manifest inventory and
this Spec/Plan/Task. Disjoint workers own: requirement/Spec semantic readers
and their tests; link/relation/NFC and document-version reset readers/tests;
and the native renderer with its existing entrypoint regression owner.
Workers do not edit shared Registry/contract/manifest or each other's files.
Native payload sources remain syntax-specific; canonical SKILL.md and native
projections keep their actual format. The renderer owns generated outputs.

Use a shared payload view to preserve hardened existing readers and source
locations. General current documents gain the prescribed common envelope;
profile-specific content stays under Content Contract/Body and Rules in the
role payload, with conditions retained. Explicit profile/path adapters map
kind and actual subject/layer. Existing stage layer and workload scope are
not common scope; Task implementation status cannot grant normative active.
Old Task bodies and completed evidence remain immutable and have bounded
transition readers through P05/P17. AC display adaptation precedes final
renumbering; no old identity is recycled here.

First establish behavioral RED cases, then common binding/API, independent
reader/producer changes, current-source migration and representative outputs.
Run the affected regressions and one corpus validation justified by global
contract changes, reusing P01 selection. Review the coherent protected-source
diff independently; fixes receive affected-delta review. Revert the coherent
binding/source/consumer unit together for rollback. No service operation,
private provider settings, new dependency or later prompt is authorized by
this implementation sequence.

###### Current P03 ownership implementation
<!-- core-payload-level:4 -->

The direct P03 1.1.0 request authorizes only this ownership unit and its
ordinary commit, push, PR and merge. [TSK-0101](01.tasks/tsk-0101-p03-ownership.md)
owns criterion157/W173 and all execution, review and delivery evidence.
Keep P00/P01/P02 and the eleven completed areas at their evidenced scope.

One coordinator exclusively writes the two glossary owners, retires the old
agent-only glossary after moving its six meanings, updates knowledge/workspace
navigation, Provider Registry canonical_sources, Stage99 profiles and vocabulary
binding, the existing numbered-path consumer and four existing regression
modules. The same unit corrects quality policy's rule_owner wording, removes
the repository map's copied entry order, records ADR-0063's scoped glossary
replacement and updates this Spec/Plan/Task. Inspectors are read-only.

Reuse the registered vocabulary and knowledge forms without new wrappers or
profiles. The shared contract's43 IDs, wording, order, Korean labels and3.0.1
version stay fixed; supplemental concepts have no invented common IDs. Local
bindings link their policy owners, including product POL-0078. Keep architecture
placements, generated provider semantics and draft environment/maintenance
status. P05 owns promotion and RUN-0021 consumer transition; P17 owns final
renumbering and history disposition. Tests prove current profile separation and
no glossary relocation, while existing contract tests retain rejection cases.
Review the complete logical change before normal hooks and hosted checks.
Rollback reverts this unit's coherent owners, bindings and consumers together.
No service operation or private settings change. P04 is the next input only
after the P03 result; it never executes automatically.

###### Current P02 local feedback implementation
<!-- core-payload-level:4 -->

The direct P02 1.1.0 request authorizes only this local-feedback unit and its
normal commit, push, PR and merge. [TSK-0100](01.tasks/tsk-0100-p02-local-feedback.md)
owns criterion 156/W172, actual installed-chain observations and timing,
implementation and delivery evidence. P00/P01 and the previous completed
areas are prerequisites retained by evidence, not prompts to replay.

One coordinator owns `scripts/validation/run-ci-precommit.sh`,
`scripts/hooks/pre-push-guard.sh`, their existing
`tests/validation/test_run_ci_precommit.sh` and
`test_agent_governance_ci_routing.py` consumers, the local workflow guidance,
and this Spec/Plan/Task. Inspectors have no write assignment. Reproduce the
specific input failures before changing production code, keep installed
pre-commit and message hooks intact, and measure prepared-cache runs without
resetting caches or creating network probe refs. Remote timing comes only
from the requested normal delivery. A missing environment remains an error,
not a reason to bypass a guard. Review the logical code delta independently
before ordinary hooks and remote candidate checks. Revert this unit's files
to reverse it; no product runtime or user data changes. P03 is the next
input only after this result is recorded, and never runs automatically.

###### Current P01 routing implementation
<!-- core-payload-level:4 -->

W171's earlier direct P01 request authorized local commit, branch push, pull
request and merge after required checks. That unit reuses P00 and prior
completed work; its scope is P01. [TSK-0099](01.tasks/tsk-0099-p01-ci-routing.md)
owns exact paths, test results, timing, review and delivery evidence.

The CI writer owns the workflow contract, gate contract and their existing
selection/execution tests. The document writer owns the shared document
parse, changed/inbound selection and existing document tests. The coordinator
owns this Spec, Plan and Task. They share one worktree and do not overwrite
each other's paths. Confirm the native brief's exact scope before each writer
acts. First demonstrate missing behavior in focused tests, then implement;
independent code/security review precedes ordinary hooks and remote delivery.

Preserve full candidate-diff and aggregate behavior already covered by tests.
No service start or permission expansion is needed. Existing gates remain the
single delivery route. Reverting W171's source/configuration changes restores
the old selection and parsing behavior without changing runtime or user data.
P02 local timing work and later memory/session/identity changes stay outside
this unit. Durable consumers are the workflow contract and document libraries;
the Task records their promotion and any unobserved boundary.

###### Current P00 remediation sequence
<!-- core-payload-level:4 -->

The direct 2026-11-20 P00 1.1.0 request reuses this package's reconciliation ownership.
The doc-writer owns only `spec.md`, `plan.md` and
`01.tasks/tsk-0098-p00-reconcile.md` in this package. TSK-0097 retains criterion
153 and its independent CodeQL and maintenance-authority remainders; no
terminal Task is reopened. W170 is a documentation unit with focused
checks, review of its decision delta, and explicitly requested commit, push,
PR and merge after required checks. Reverting these three edits reverses
the unit without changing runtime or data. No executable logic is added, so
implementation RED/GREEN and coverage expansion have no subject here.

[TSK-0098](01.tasks/tsk-0098-p00-reconcile.md#ordered-follow-up) owns the
ordered P01–P17 file and validation map, findings and preserved decisions.
Apply `decision_revision: "2026-11-20"` only to results actually compared
against the confirmed decisions. Maintain matching W171 implementation and
evidence instead of replaying P01; continue with the first unperformed base
stage before the later decision-delta stages. Q-01 routes final remote-ref
history and local Git residue to P17; Q-02 routes selected/redacted content,
summaries and finite retention to P09/P10; Q-03 routes supported native
observations to P06–P10/P12/P13. Historical criterion 135 withdrawal and
shell-only acceptance do not exempt those new obligations. Blog Q-04 is
not a Docker implementation task. No later prompt executes during W170.
Its follow-ups promote durable rules to the existing workspace, agent,
product and Stage 99 owners before final P17 retirement. This planning
sequence is not evidence that any follow-up ran. Read-only PR discovery,
document checks and owner acceptance are recorded separately; full suites,
native workers and live services are not P00 checks.

###### Current v30 continuation and delivery
<!-- core-payload-level:4 -->

The direct 2026-10-26 request extends W24's previous 11–31 routing scope to
R32 without a new Task, criterion, inventory authority, or duplicate prompt
package. TSK-0008 records the current source survey, package provenance,
four-axis owner map and exact writer leases. TSK-0006/0009/0010 and other
completed records remain historical evidence. Reuse the existing v30 bundle's
five standalone prompts and its single dependencies folder; preserve missing
historical references as unavailable rather than recreating their contents.

The survey classifies the whole tracked-path set and the relevant current
Task/consumer/source scopes; it does not claim semantic review of every byte.
After the coordinator reconciles the read-only findings, exact safe source
units proceed through their own prerequisites and independent prechange
review. A missing runtime/private/owner decision does not block unrelated
reversible source fixes. TSK-0008 names the current scopes; old writer names
below are historical assignments and confer no present lease.

The Quality cancellation correction belongs to SPEC-0214's current C10/W11
continuation, preserving completed criterion 7. Service selection, network and
optional ACL changes retain SPEC-0204 P02/P03/P05 and SPEC-0218 ownership.
Root Compose and environment edits require the coordinator's explicit release
to the single service writer after review; no current parallel writer owns
those files. The coordinator integrates only reviewed exact inputs.

This execution delivers local logical commits and per-Spec PR drafts only.
Earlier prospective push/PR/remote-merge directions below are superseded for
this request until separate direct authorization. No integration target is
inferred from being on main; an unidentified local target blocks integration
alone. Runtime, credential, deletion, host and external-cluster actions retain
their exact target, approval and recovery gates. Independent review and final
verification precede local delivery; no future result is recorded as PASS.

###### W25 file map and checks
<!-- core-payload-level:4 -->

The link slice owns `scripts/lib/document_governance/links.py`,
`scripts/validation/check-document-links.py`, and
`tests/lib/document_governance/test_links.py`. Its regression proves one
same-input parse reaches the graph once and retains the CLI's existing modes.
The memory slice owns `scripts/lib/ops/memory_sources.py`,
`scripts/operations/agent_memory.py`, and `tests/lib/hooks/test_agent_memory.py`;
it adds a bogus-revision rejection and makes the CLI's own/caller
common-directory identity use the sanitized Git runner, without weakening the
digest, tracked-file, or no-symlink checks. This source-only regression does not
read a memory store.
`tests/validation/test_agent_governance_ci_routing.py` verifies that a memory
helper change selects the focused agent-governance route. The W25 memory writer
also owns the one-line `.github/workflow-contract.yml` changed-path map and its
direct gate-contract tests; it maps the helper and its regressions to the
focused route without changing unrelated workflow selection.
The metadata QA slice owns
`scripts/lib/document_governance/metadata/reference.py` and
`tests/lib/document_governance/metadata/test_reference.py`. It transports the
already-computed immutable legacy-archive binding into changed-record validation;
it does not alter an archive, add a predicate or constant, or redefine the
immutable-binding rule.

W25's doc-writer exception owns only
`.agents/governance/environment-constraints.md` and
`docs/05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md`.
After an actual required-check readback and scoped review, it also owns only
`.github/rulesets/main-protection.md` for that canonical observation. These
exceptions clarify the full-commit/current-byte source-pin contract and the
observed protection state; they do not change a policy schema, runtime
procedure, or historical record.

###### Exact writer map
<!-- core-payload-level:4 -->

The historical P00 doc-writer owned this Spec, this Plan and TSK-0003 for the
first reviewable current-contract unit. The current COORD writer owns only this
Spec, this Plan and TSK-0006. TSK-0001, TSK-0002, TSK-0003 and TSK-0005 are
completed historical bodies and remain immutable. Existing operations bodies,
inventory, Registry, runtime and governance sources are read-only here.
No new Spec number is issued. Independent reviewers do not edit the patch. A delivery-receipt unit after
actual P00 merge may reconcile the frontmatter of TSK-0001/TSK-0002 from their
already accepted historical criteria, preserving both bodies byte-for-byte.
The current Task records their lifecycle edges and actual delivery separately;
this is no fresh execution or downstream native acceptance.

For downstream work, each acceptance owner assigns one implementation writer
before touching a shared path. P01 owns secret classification/prerequisites;
P02 owns metadata/path mappings; P03 owns root gateway, endpoint and port
contracts; P04 owns Airflow source/native integration; P05 owns n8n source/native
integration; P06 owns per-image consumption; P07 owns root-leaf controls and
exact exceptions. SEC01 owns P09 preparation documents, schemas, synthetic
fixtures and future acceptance contracts. It creates no external workspace,
Wiki engine, native application or production consumer. SMTP01 provides only
the canonical secret/consumer/catalog interface and reviews related P09
contracts; it does not duplicate P09 files. P10 owns a named input-to-recovery
consumer. These stage labels allocate no new Spec IDs or unnamed live targets.

Only one writer at a time may own `docker-compose.yml`, public environment
contracts, `.github/workflow-contract.yml`, `scripts/manifest.yaml`, the
Stage 99 Registry, document indexes, shared Alloy/gateway/backup configuration,
and both `infra/common-optimizations.yml` and
`infra/common-optimizations.exceptions.json`. P00 owns none of their implementation.
P07 reuses SPEC-0218 v2; no full common-file rewrite follows from this Plan.

For W24, the coordinator exclusively writes this Spec, this Plan, and
TSK-0008. The bounded matrix at `m0021-local-docker-service-consolidation.md`
is an input projection, not a second inventory authority. Later writers are:
P01/P06/P07 for data, secret, backup and root-control work; SEC01 plus each
affected leaf owner for images, Dockerfiles, OCI evidence and update records;
P03 for connection and port contracts; P04/P05/P10 for the vertical flow;
the QA/CI owner for workflow contracts, gate scripts and tests; and P08/
SPEC-0227 plus the image owner for Stage 05 and requirement-31 documents.
Root Compose, `.env.example`, catalogs/exceptions, Stage 99 Registry, Stage 05
indexes, shared scripts, and CI contracts require a named single-writer lease.
Unknown task-level token, time, and rate limits do not release that lease.

For W14–W15, the coordinator writes only this package's Spec, Plan and
TSK-0006. Existing worktrees are evidence of possible concurrent ownership, not
permission to edit their paths. The lock map is: SEC01 image/digest/build;
P01 OpenBao TLS/custody; P02 catalog; SMTP01 canonical SMTP/alias; CLN01 exact
retirement; P03 common connection/port contracts; P04 SQL/DAG; P05 workflow and
SMTP node; P06 migration; P07 measurements/root leaves; P08 Stage05 moves; P10
acceptance fixtures; SPEC01 active-contract documents. The coordinator may
propose a shared-file change, but the lease holder integrates it after the
preceding source identity and review are fixed.

###### Dependency and P08 integration order
<!-- core-payload-level:4 -->

1. P00 fixes baseline, ownership and exclusions first. Applied work stays
   NO_CHANGE and genuine gaps keep their existing acceptance owner.
2. P01 classification precedes P02 mappings and P06 actual secret consumption.
   P03 endpoint/port contracts precede their P04/P05 consumers; P09 references
   these contracts only for preparation. P07 uses
   observed demand and consumer prerequisites, with no invented optimal limits.
3. P04 and P05 native runs require actual connection/secret/recovery targets.
   Wiki preparation has no external workspace, native/app or production-consumer
   assignment in this package; the Wiki build and its consumer contract belong to
   [SPEC-0274](../0274-wiki-consumption-contract/spec.md). A future canonical SMTP interface may later name a consumer; P10
   consumes only verified interfaces and its named recovery fixture.
4. P08 selects exact current common/domain document destinations through the
   Registry. Finish a feature writer's edits and evidence before moving those
   paths; then one P08 writer moves documents and updates all references,
   indexes and applicable checks. Re-read SHA and hand the new paths back to
   the feature owner before any further edit. Do not edit old/new paths in
   parallel. P08 may move LAB documents to typed `labs/` destinations; LAB code,
   config, secrets and runtime are not moved.
5. Each feature owner completes its Task, independent review and per-Spec PR.
   P00's inventory or merge receipt cannot complete a downstream native run.
6. W24 records its reviewed P0 route before P1 or any variable source change.
   P1 establishes
   non-destructive restore prerequisites before live or irreversible image,
   connection, leaf, workflow, or retirement work; it does not block unrelated
   reversible source, test, CI, or P9 documentation work. Every logical change
   maps changed files to a regression, selector/gate, rollback, and operating
   documentation owner; requirement 31 is completed in the same unit as its
   actual ROOT-image change.

###### R10 ownership and integration
<!-- core-payload-level:4 -->

The coordinator assigns one writer per slice. The documentation writer owns
this Spec, Plan and TSK-0007. Hook/CI implementation, Stage 99 and governance
contracts, and OpenBao source each have a distinct writer; the controller
integrates shared files and releases their lease before another writer edits.
No worktree path alone proves a lease released. Do not rewrite earlier Tasks.

Start with the Stage 99 stale authority prose and empty REQ-0024/AD-0030
scaffolding. Align new common-guidance language at its policy owner. Reproduce
pre-push multiple-ref/deletion behavior in an isolated repository. Independently
fix the OpenBao optional-skip contract and SPEC-0243 CA-overlay source wording.
The controller sequences any table/lifecycle/memory amendment after its exact
consumer impact and compatibility are reviewable; unimplemented targets stay
pending in TSK-0007 rather than being treated as completed by this Plan.

###### Current P01 implementation and ownership
<!-- core-payload-level:4 -->

The qa-engineer writes the inventory CLI/library and its tests; the doc-writer
writes this package amendment, TSK-0040 and DATA-0096; the ci-cd-engineer
writes the script manifest and existing CI selector registration. The doc-writer
holds only the DATA-0096 allocation segment of the shared Registry. Each
shared-file lease records its pre-edit fingerprint locally. Independent reviewers
read without editing. Unassigned data owners and operational accepters remain
unknown; P labels confer no account authority.

The CLI supports scan, compare and validate. Public regular source files receive
SHA-256 fingerprints; private/authentication inputs, binaries, generated files
and Git internals receive explicit exclusion treatment without content reads.
Review receipts bind reviewer, time, fingerprint and scope. Publication validates
before atomic replacement and excludes its own payload from recursive hashing.
No service starts, host edits, credential actions or remote writes occur here.

##### Change and Rollback

Revert only the logical W13 documentation commit through a protected PR to
restore the prior active contract; preserve historical Tasks and issued IDs.
No service, credential, data, volume or host state changes, so no runtime/data
rollback is claimed.

Revert W24 as its isolated documentation unit through the protected PR path;
do not revert an independent owner’s implementation with it.

#### Verification Plan

##### Verification Matrix

###### Current P06 implementation and ownership
<!-- core-payload-level:4 -->

TSK-0045 issues per-path single-writer leases and public fingerprints before
each edit. The structural tool, SMTP readers, QA helpers, documentation and CI
registration have separate writers and independent reviewers. The real private
comparison follows synthetic leak tests and independent security review; it
never prints or records private bytes, values, value hashes, or lengths.
Metadata comparison is read-only, preserves ownership and rejects missing,
ambiguous, unbounded, replaced or linked inputs. SMTP missing historical copy
is an observation, not a deletion receipt or an equality result.

Reuse historical acceptance only at its recorded version, actor and consumer
scope. Keep source, static, synthetic/isolated, prior acceptance, direct HOME,
rotation, independent restore, remote CI and final operator acceptance as
separate evidence. The existing catalog destination state is not independent
approval for a new OpenBao copy. n8n producer and native-credential updates are
handed to their owner; no private mutation or runtime service change is implied.

###### Current P05 implementation and ownership
<!-- core-payload-level:4 -->

The documentation writer issues TSK-0044 and per-path baseline fingerprints
before source edits. The SQL writer alone owns new 007/008 SQL plus its tests;
the Node writer owns OpsflowSmtp and directly required workflow exports/tests;
the QA writer owns the controlled native fixture and the bounded P12 seam
compatibility tests. CI registration and P08 source-preparation receipt correction
have separate writers. No one edits an already issued SQL001–006 or completed
Task body. P04 full Worker/restore acceptance is not a start condition.

Keep manual no-send reprocessing approval-bound and single-use. Preserve
attempts, audit provenance and unknown SMTP state; verify both live and restored
in-flight barriers before replay. Never classify absence of a captured message
as proof that SMTP did not accept it. Reject binary input in the selected
notifier and do not add a binary storage service. Use only the optional owned
Mailpit STARTTLS/auth profile for delivery tests; a controlled native same-ID
credential update must affect the next execution without replacing the ID.

Perform meaningful RED/GREEN normal, refusal, interruption and recovery tests
with at least 80% coverage of new executable code. Preflight exact cached images,
resources, trusted paths and ownership, run one owned cluster at a time and keep
bounded attempts. Record missing environment and failed stages individually.
Independent code/security/SQL/IaC/document reviews precede normal local gates,
graphify freshness, source fingerprint comparison and local logical delivery.
Operating services, real secrets, external mail, remote CI and P12 final
acceptance remain NOT_RUN unless separately authorized and observed.

###### Current P04 implementation and ownership
<!-- core-payload-level:4 -->

The P04 source writer integrates DAG, adapter and SQL changes. One infrastructure
writer integrates the Airflow Compose/Dockerfile slice; QA, documentation and CI
registration have separate writers. TSK-0043 records the pre-edit fingerprint,
single writer and exact paths before modification. Independent reviewers do not
edit the reviewed files. Unknown data and operational acceptance owners remain
unassigned and confer no runtime authority.

Install the small connection URI helper as read-only image content while keeping
all package and image versions unchanged. Preserve the supported Airflow _CMD
interface and the existing shared/default and dedicated broker selections.
Password components are encoded once, literal percent/space is preserved, and
the explicit single-line UTF-8 reader contract permits at most one terminal LF.
The current MNG listener variables remain independent from DEV's internal 5432
and host-published ports. Keep SQL migrations already issued immutable; expose
data_version through a new migration and preserve P05 outbox interfaces.

Extend the existing owned Celery Worker fixture rather than introducing a new
workflow. Its Worker uses the actual helper and restricted S3 credentials;
setup/recovery use a separate identity. Prove normal, rejection, interruption,
retry/backfill, duplicate/conflict and independent-target restore semantics.
Object restore includes Content-Type, metadata, tags, size and body; a newly
issued server ETag/version is not expected to equal the original. Quarantine is
bounded and fails closed before SQL/outbox publication. Oversized/unreadable
inputs are not copied into quarantine or reported as successfully preserved.

Preflight the existing tools, exact cached images, trusted UID/temp paths and
available resources. Use no image downloads, one owned cluster at a time and
the existing execution budgets. Record timeouts by failing phase. Do not weaken
filesystem guards or relabel unrelated n8n receipt drift as a P04 pass. Run the
registered local QA/render/doc/Registry checks and independent code, security,
SQL/IaC and document review before graphify freshness, final inventory/diff
comparison and a normal local logical commit. Operating service changes,
credential rotation, HOME independent restore, remote CI and final P12
acceptance remain NOT_RUN unless separately authorized and observed.

Run a value-free source-set audit, actual frontmatter parse and read-only PR
metadata before authoring. Observe the requirement-coverage/exclusion contract
probe fail on the baseline, then pass after the active-contract edits. Its
input SHA and result are recorded in the Task; no persistent snapshot test or
new service-count constant is added for this documentation change.

On the final source run document metadata/relationship/lifecycle checks,
local document links and `git diff --check`; select through the current changed
profile with `--explain`, without substituting a local aggregate candidate
run for the hosted PR. Run the existing agent-authority checker to establish
whether SPEC-0221 already meets the request. No public full/private env render,
LAB check, container run or secret read is part of P00.

W14–W15 add no live validation. They use tracked source and public Git metadata
only. HOME, migration, rotation, deletion, native workflow execution and empty
target restoration remain NOT_RUN until their owning Task identifies the exact
resource, approved operator/window, backup set and recovery boundary. A P08
document move waits for the feature-owner path freeze and a single move writer;
the confirmed duplicate README headings and stale domain wording are source
findings, not permission to move LAB runtime assets.

W24 records only tracked, value-free source and authenticated public Git
observations. `SOURCE_APPLIED`, `STATIC_PASS`, `ISOLATED_PASS`, `NATIVE_PASS`,
`HOME_PASS`, and `RECOVERY_PASS` are ordered levels of the source-assurance
axis, not Evidence `Result` values; no lower level implies a higher one. A
local changed no-op or `full --explain` selection is not hosted required-check
coverage. A missing live target is recorded as an Evidence `NOT_RUN` row.

After independent review, stage the exact set and let the installed
pre-commit and commit-msg hooks check it on the ordinary commit. Use the
manual staged or message check for unconfirmed hook delivery or diagnosis
only. Read actual branch protection and PR checks. Push this request's
branch, create its PR and attach it; merge only when its current review/check
conditions are satisfied. Record hosted results separately from local results.

For r10, select the smallest checks that establish each changed guarantee.
Content-only edits use changed metadata, relationships, links and diff checks;
Registry/parser/permission/workflow changes add their directly affected
regressions. Use synthetic repositories and DBs for failure probes. Record
actual commands, revisions, result and elapsed observations once. Hosted CI,
real provider effectiveness, HOME backup/restore and remote main protection
remain separate observations. Never create credentials or change managed
settings to make a source check pass.

P01 adds meaningful Git/non-Git, symlink, duplicate declaration, ownership,
secret-boundary, stale-review, permission, cancellation and atomic-output probes.
The new executable code must achieve at least 80% coverage. Manifest/CI selection,
metadata, links and Registry checks accompany the source unit. Current direct
operation, credential rotation, independent restore, hosted CI and final operator
acceptance stay NOT_RUN unless separately observed. Compare the initial and
final public manifests and review only affected rows after a source change.

##### Stage Placement

The Plan places two stage-specific steps: W13 and W24 reverts go through a protected PR, and independent review and final verification precede local delivery. The Task records each run.

#### Risks

##### Risks and Mitigations

Equal baseline, merged draft and historical runtime PASS
must not be promoted to fresh validation. A concurrent shared-writer/path
change invalidates affected inputs and requires a fresh scoped check.

Before a secret
rotation, data migration, retirement, or live upgrade, the owner records the
concrete target, backup identity, restore boundary, compatibility result,
operator/window, stop condition, and rollback. Missing prerequisites block
only that dependent operation.

##### Escalation

The Spec states: "Missing target/tool permission stops only that dependent operation."

#### Promotion Map

##### Durable Meaning

The durable contract is the current request baseline and reconciliation recorded in SPEC-0212 and in the Tasks named in the Work Breakdown.

##### Owner and Receipt

The owner is @buenhyden; the receipts are the Tasks named in the Work Breakdown.

W121 promotes to `docs/00.workspace/03.process/sdlc.md` (promotion owners, state axes,
transition events, acceptance and readiness rules),
`docs/00.workspace/03.process/documentation-protocol.md` (operations currency, version
boundary), `docs/00.workspace/03.process/github-governance.md` (Issue closure),
`docs/99.templates/registry.json` (`common.section_forms`), the Task and Plan
templates, and the glossary. The handoff condition is the merge of its pull
request; TSK-0063's Promotion Receipt records each target.

W122 promotes to `docs/99.templates/registry.json`
(`common.archive_retention`, `common.vocabulary_contract`), the profile
schema, `docs/00.workspace/03.process/documentation-protocol.md` (the enforcement it now
has) and the glossary Provenance. The handoff condition is the merge of its
pull request; TSK-0064's Promotion Receipt records each target.

W123 promotes to `docs/00.workspace/03.process/documentation-protocol.md` (the
Relations derivation and the Change Impact row). The handoff condition is the
merge of its pull request; TSK-0064's Promotion Receipt records the target.

W124 promotes nothing new: each removed package's durable meaning already lives in
the documentation protocol, the Registry `reserved_history`, the provider
adapters, the folder guide library, the workload README and ADR-0060.
TSK-0064's Promotion Receipt names the target, phrase and commit per package;
the handoff condition is the merge of its pull request.

W125 promotes to `.github/workflow-contract.yml` (`guarantee`, `security_db`),
`docs/99.templates/contracts/document-frontmatter.schema.json` and
`docs/99.templates/contracts/document-profile.schema.json` (SemVer patterns,
promoted in `84fa7a812`; commit `1f106e463` later moved that folder to
`docs/99.templates/01.contracts/`, which changes no promoted meaning)
and `docs/00.workspace/03.process/documentation-protocol.md` (Version objects). The
handoff condition is the merge of each pull request; TSK-0064's Promotion
Receipt records each target.

W126 promotes to `docs/00.workspace/03.process/git-workflow.md` (Git action stages,
merge subjects), `docs/00.workspace/03.process/github-governance.md` (review path, SHA
pinning, CI shards, immutable releases), `.agents/governance/agentic.md`
(no-model-API scope), `.github/workflow-contract.yml` and
`.github/workflows/ci-quality.yml` (shards and aggregate) and `.cz.toml`. The
handoff condition is the merge of each pull request; TSK-0065's Promotion
Receipt records each target.

W135 promotes the effective-document and request binding rules to the existing
SDLC, delegation and handoff owners, with the Task template and SessionStart
hook as consumers. The document validator and impact query keep their current
entrypoints. TSK-0074 records the focused checks and authorization boundary.

W136 promotes proven corrections to the affected requirement, architecture,
operations and research owners. TSK-0075 records the evidence and unread scope.
W137 promotes performance and evidence boundary corrections to the existing
document and candidate gate owners. TSK-0076 records the measured limits.
W138 promotes exact candidate selection and checkout rules in the delivery
runner and workflow. TSK-0077 records native, fixture and hosted boundaries.

- [W06 delivery](01.tasks/tsk-0077-w06-delivery-3-0-0.md)
- [W05 quality gates](01.tasks/tsk-0076-w05-gates-3-0-0.md)

- [Master workspace reconciliation](01.tasks/tsk-0053-master-workspace-reconciliation.md)
- [v14.7 W00 intake](01.tasks/tsk-0059-w00-v14-7-intake.md)
- [v14.7 W01 governance](01.tasks/tsk-0060-w01-v14-7-governance.md)
- [v14.7 W04 SDLC and promotion](01.tasks/tsk-0063-w04-sdlc-promotion.md)
- [v14.7 W05 validator alignment](01.tasks/tsk-0064-w05-validator-alignment.md)
- [v14.7 W06 Git, CI and release](01.tasks/tsk-0065-w06-git-ci-release.md)
- [3.0.1 W00 delta](01.tasks/tsk-0066-w00-delta-3-0-1.md)
- [3.0.1 W00 delta gap closure](01.tasks/tsk-0067-w00-delta-gap-closure.md)
- [3.0.1 W01 contract](01.tasks/tsk-0068-w01-contract-3-0-1.md)
- [3.0.1 W01 gap closure](01.tasks/tsk-0069-w01-gap-closure.md)
- [3.0.1 W02 disposition](01.tasks/tsk-0070-w02-disposition-3-0-1.md)
- [Root network subnets](01.tasks/tsk-0071-root-network-subnets.md)
- [Existing supply-chain evidence owner](01.tasks/tsk-0052-supply-chain-evidence.md)
- [Workspace inventory Task](01.tasks/tsk-0040-workspace-inventory.md)
- [Opsflow data path Task](01.tasks/tsk-0043-opsflow-data-path.md)
- [Opsflow notifier recovery Task](01.tasks/tsk-0044-opsflow-notifier-recovery.md)
- [Secret structure and OpenBao contract Task](01.tasks/tsk-0045-secret-structure-openbao.md)
- [Exporter and observability contracts Task](01.tasks/tsk-0046-exporter-observability.md)
- [Image, supply-chain and Storybook compatibility Task](01.tasks/tsk-0047-image-supply-chain-storybook.md)
- [Role, resource and retirement input Task](01.tasks/tsk-0048-role-resource-retirement.md)
- [Documentation, governance, QA and CI contract Task](01.tasks/tsk-0049-document-governance-qa-ci.md)
- [Hermes provenance, trust and export Task](01.tasks/tsk-0050-hermes-provenance-trust-export.md)
- [Opsflow first HOME installation Task](01.tasks/tsk-0051-opsflow-home-installation.md)
- [R10 reconciliation Task](01.tasks/tsk-0007-r10-reconciliation.md)
- [Infrastructure audit execution Task](01.tasks/tsk-0008-infra-audit-execution.md)
- [Historical link classification Task](01.tasks/tsk-0010-historical-link-classification.md)
- [SMTP01 request contract Task](01.tasks/tsk-0005-smtp01-request-contract.md)
- [Current coordination audit Task](01.tasks/tsk-0006-current-coordination-audit.md)
- [Completed P00 Task](01.tasks/tsk-0003-active-contract-and-exclusions.md)
- [Historical baseline Task](01.tasks/tsk-0001-request-baseline-and-inventory.md)
- [Historical twenty-item Task](01.tasks/tsk-0002-twenty-item-reconciliation.md)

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
