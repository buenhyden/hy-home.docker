---
title: "Request Baseline and Reconciliation"
version: "2.29.0"
type: "sdlc/spec"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0212"
parent_ids:
- "REQ-0004"
- "REQ-0005"
- "REQ-0024"
- "REQ-0026"
- "REQ-0027"
- "AD-0004"
- "AD-0030"
- "AD-0031"
created: "2026-10-07"
---

# Request Baseline and Reconciliation

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the spec payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Intent

The earlier 11–30 request replaced P00's routing while preserving issued
IDs, created dates and completed Task bodies. The current coordination audit is
bound to main `262dc2dde6eea27195f7d8909e9453f5ccc97f66`, after PR #457 merged.
SEC01 delivery is prerequisite to the SMTP source transition, which precedes
CLN01 old-file deletion. Historical Tasks grant no current learning-app planning
or execution.

The r10 request dated 2026-10-15 extends this existing reconciliation owner
with P01–P08. Its starting HEAD is
`49f8dd661acf37bf292ee0aa59abfe1af16cde10`; TSK-0007 owns the new audit and
implementation evidence. Criteria 1–10 and their original decisions remain
historical facts. The direct r10 request authorizes this bounded local revision and
implementation; it does not establish WGOV-CORE/3.0.0 adoption or remote
authority. Independent implementation review and criterion acceptance remain
separate.

The direct infrastructure-audit request dated 2026-10-16 adds an independent
11–31 requirement namespace and the ordered `INFRA-P0` through `INFRA-P9`
coordination lane. Its requirement numbers 11–18 are not r10 criteria 11–18.
This package records cross-owner routing and P0 source evidence only; named
owners retain implementation and acceptance for their own leaf contracts.

The r13 request dated 2026-10-16 adds a follow-up current-source revalidation
criterion and Task. It began in a separate worktree while criterion 19/W24 was
issued; published main now preserves that allocation together with criterion
20/W25, without altering either Task's acceptance owner.

A follow-up request on the same date classifies the 2,870 links behind the
standing `historical-links-unrecorded` link warning. Criterion 21/W26 records
that classification in TSK-0010 without changing an archived body, the
retention catalog, or a checker.

A request on 2026-10-29 asks for a per-unit dry-run of the Stage 98 retention
payload before any Git-history-only disposition. Criterion 22/W27 records it in
TSK-0011 without an archived-body edit, a catalog row, a checker change, or a
removal. The owner then
approved removal of its candidates the same day; criterion 23/W28 applies it in
TSK-0012. Criterion 24/W29 records the follow-up review of the remaining
request areas in TSK-0013. Criterion 25/W30 corrects the archive check
runtime cause in TSK-0014. Criterion 26/W31 applies the owner-approved
blocked items and a removal regression fix in TSK-0015. Criterion 27/W32
records the owner's choices for the three items TSK-0013 deferred or left not
run, in TSK-0016. Criterion 28/W33 reviews those deferred and not-run
items again in TSK-0017. Criterion 29/W34 applies the owner's choices on
the items TSK-0017 left open, in TSK-0018. Criterion 30/W35 applies the owner's
choices on two gaps a re-read of the request found, in TSK-0019. Criterion
31/W36 links non-functional requirements to a quality characteristic and
measure in the requirement template, in TSK-0020. Criterion 32/W37 removes a
conflict between the worktree rule and a CI script, in TSK-0021. Criterion 33/W38
records a read-only runtime snapshot and a skill bundle audit, in TSK-0022.
Criterion 34/W39 records the owner's correction of that runtime drift, in
TSK-0023. Criterion 35/W40 corrects a stale path in the agent governance, in
TSK-0024. Criterion 36/W41 removes a dead CI routing prefix, in TSK-0025. Criterion
37/W42 records the re-run of the full request against the current baseline,
in TSK-0026. Criterion 38/W43 reads the archive policy against its code, in
TSK-0027. Criterion 39/W44 reads the SDLC and CI/QA policy against their code
and renames the release workflow, in TSK-0028. Criterion 40/W45 audits the meaning
of every request line against the repository, in TSK-0029. Criterion 41/W46
judges every pair of the request's 148 requirements for duplication and
conflict, in TSK-0030. Criterion 42/W47 adds the five rules that
TSK-0029 found missing, in TSK-0031. Criterion 43/W48 makes governance and
provider guidance English, in TSK-0032. Criterion 44/W49 adds a Verification
section to every skill, in TSK-0033. Criterion 45/W50 moves the Migration
0003 cutover proof into its own module, in TSK-0034. Criterion 46/W51 writes the rule text
behind the partly met request lines, in TSK-0035. Criterion 47/W52 records the
investigations, owner decisions and currency fixes, in TSK-0036. Criterion
48/W53 lets the validator accept the one approved terminal Task correction,
in TSK-0037. Criterion 49/W54 accepts ADR-0050 and archives the Vault ADRs it
supersedes, in TSK-0038. Criterion 50/W55 records the open Spec
reconciliation and the OpenTofu promotion, in TSK-0039.

The direct P01 request of 2026-11-01 adds criteria 51–55 and W56–W60 in
TSK-0040. These own the current workspace census, bounded evidence reuse,
single-writer leases and research applicability. The P01 label here is the
workspace-inventory lane; historical OpenBao P01 remains SPEC-0204.
Completed Task bodies and criteria 1–50 retain their meaning.

The direct P02 request of 2026-11-02 adds criteria 56–60 and W61–W65 in
TSK-0041. It is the current service connection, authentication and Valkey
contract lane, distinct from SPEC-0204's historical P02 secret catalog Task.
It preserves accepted consumer scopes and leaves service operation, host
configuration, credential rotation, external repositories and remote delivery
outside this local source unit.

The direct P04 plan approval of 2026-11-02 adds criteria 66–71 and W71–W76
in TSK-0043. It repairs the existing Opsflow Airflow path without creating a
new business stream, database or always-on analytics service. Historical
SPEC-0204 P04 acceptance remains bound to its original inputs and actors.

The direct P05 plan approval of 2026-11-02 adds criteria 72–75 and W77–W80
in TSK-0044. It preserves the existing n8n queue/schedule acceptance while
repairing the selected Opsflow notifier's bounded retry, recovery and isolated
SMTP credential-refresh contracts. P04's full native residual is not a hidden
prerequisite for this independent local source and isolated-fixture work.

The direct P08 plan approval of 2026-11-03 adds criteria 86–89 and W91–W94
in TSK-0047. It is the current image, package, supply-chain and Storybook
compatibility lane. It is distinct from the completed SPEC-0204 P08
operations-document-layout Task: its historical scope and accepted records are
preserved, while this Task owns only source, selected candidate and isolated
evidence within its explicitly declared boundaries.

The direct P09 plan approval of 2026-11-03 adds criteria 90–93 and W95–W98
in TSK-0048. It is the current role-disposition, common-control, resource
evidence and retirement-input lane, distinct from SPEC-0204's historical P09
Wiki-preparation Task. It preserves SPEC-0218 common-control and SPEC-0246
C1–C6 acceptance at their recorded scopes. Local source and synthetic checks
are authorized; service operation, host changes, storage moves, actual
deletion, Secret access and remote integration are not.

The direct P10 plan approval of 2026-11-03 adds criteria 94–97 and W99–W102
in TSK-0049. It normalizes current generation-7 documentation contracts,
repairs registered local CI/QA routes and aligns governance wording without
reopening completed Task bodies or presenting local checks as operational or
remote acceptance.

The direct P11 plan approval of 2026-11-03 adds criteria 98–102 and W103–W107
in TSK-0050. It hardens the current Hermes source evidence, durable direct
submission and Attester replay boundaries without reopening SPEC-0204's
historical Gateway, Attester timer, Export 1.0 ACK or backup receipts. It
preserves Export 2.0 as the selected contract while leaving a new Windows B
ACK, scheduled delivery and operational restore as separate unrun work.

The owner decision of 2026-11-06 adds criterion 103 and W108 in TSK-0051 for
D12, the first Opsflow installation in HOME. It records the ordered execution
contract and Runbook procedure for review; every step runs later in an
owner-approved window, so no HOME change is authorized by this amendment.

The owner decision of 2026-11-10 adds criteria 104 and 105 and W109–W110 in
TSK-0052. The amendment authorizes the Task only; every
network lookup waits for the owner to approve its host scope in that Task.

The direct implementation request of2026-11-10 adds criterion106/W111 in
TSK-0053 for the master assessment and current-guidance corrections. The
concurrently issued TSK-0052 retains criteria104/105 and its existing
supply-chain scope. SPEC-0270 (retired; version history) delivered memory capacity, search and
backup source.

The owner decision of 2026-11-11 adds criterion 107 and W112 in TSK-0054 for
the failing Hermes `devops` daily brief. It authorizes investigation and a
repository-side fix only; Hermes agent configuration outside the repository
and any paid model change stay owner decisions.

The owner decision of 2026-11-11 adds criterion 108 and W113 in TSK-0055 to
collect host-run Hermes traces, logs and gateway metrics through an
authenticated Alloy OTLP receiver. Hermes configuration under `~/.hermes`
and the token value stay owner actions; runtime changes need their own
approval.

The owner decision of 2026-11-11 adds criterion 109 and W114 in TSK-0056 for
the v14.2 W01 governance standardization. It authorizes local assessment and
repository-side corrections of reproduced gaps only; cross-repository adoption,
protected-branch rules and remote settings stay separate owner decisions.

The owner decision of 2026-11-11 adds criterion 110 and W115 in TSK-0057 for
the v14.2 W02 archive and safe-removal assessment. It authorizes the
assessment, recovery proofs in a scratch location and repository-side fixes of
reproduced gaps. Every package removal still needs its own owner approval, and
the existing archive Tasks keep their own criteria.

The owner decision of 2026-11-11 adds criterion 111 and W116 in TSK-0058 for
the v14.2 W03 document templates, metadata and relations. The owner adopted
the meaning of the package's draft 19-role table, not its headings: it kept
the current Registry H2 headings and added missing concepts only as optional
or conditional sections. That heading choice is superseded by the 2026-11-12
direction below. Validator implementation is handed to W05.

The owner direction of 2026-11-12 adds criterion 112 and W117 in TSK-0059 for
the v14.7 W00 intake, and sets the rule for every conflict the intake finds:
where an existing decision conflicts with the current requirement, the current
requirement wins. That supersedes the H2-retention part of the criterion 111
decision above; W03 migrates the Registry headings to the common H2 and H3
section contract. The intake records evidence and handoffs, and corrects the
current guidance, Registry entries and glossary that conflict with the current
requirement.

The owner's v14.7 W01 prompt of 2026-11-12 adds criterion 113 and W118 in
TSK-0060. It records this repository's local adoption of each common contract
revision and corrects governance policy that conflicts with the current
requirement; Registry and template changes stay with W03.

The owner decision of 2026-11-13 adds criterion 114 and W119 in TSK-0061. It
carries the Requirement acceptance items TSK-0058 held: one acceptance
condition per requirement identity in REQ-0024 to REQ-0027, and acceptance
conditions for the REQ-0003 quality requirements. The owner approved the
drafted wording, which reuses existing condition text or the requirement's own
text and measure and adds no obligation.

The owner decision of 2026-11-13 adds criterion 115 and W120 in TSK-0062 for
the deviations a pre-W04 audit found in the W00 to W03 results: common
glossary rows that narrowed the shared contract wording, the incident and
postmortem never-retire rule that had no policy owner, TemplateDefinition
fields that lost the section contract's conditions, order and prohibited
content, and the missing R07 relation and R08 link types.

The v14.7 W04 run of 2026-11-13 adds criterion 116 and W121 in TSK-0063 for
the TSK-0059 handoff H-07 and the W04 meaning: the Registry `common` heading
names are bound to the common form the profiles declare and read from there,
and the SDLC policy gives promotion its Plan, target-document and Task owners
and keeps the SDLC phases, document Stages and state axes apart.

The v14.7 W05 run of 2026-11-14 adds criterion 117 and W122 in TSK-0064 for
the validator handoffs of TSK-0059, TSK-0060, TSK-0057, TSK-0062 and
TSK-0063: Registry rules that a checker can now enforce, with a failing and a
passing test each, and a recorded owner for every handoff left open. The
review of 2026-11-14 adds criterion 118 and W123 in the same Task for the
TSK-0062 handoffs it left as GAP: a tool that derives reverse lookups and
Change Impact, and a check on the `consumer_paths` enumeration. The owner's
approval of 2026-11-14 for six ready packages adds criterion 119 and W124 in
the same Task. The W05 conformance audit of 2026-11-14 adds criterion 120 and
W125 for the W05-primary QA cases it found open: the check crosswalk
(QA-C05), result reuse (QA-C07, including the security database), the staged
index (QA-C08), SemVer precedence and the QA-08 cost baseline. The v14.7 W06
run of 2026-11-14 adds criterion 121 and W126 in TSK-0065 for the Git hook,
CI, release and delivery contract. The W00-DELTA run of the 3.0.1 package on
2026-11-15 adds criterion 122 and W127 in TSK-0066, and its gap audit the same
day adds criterion 123 and W128 in TSK-0067. The W01-CONTRACT run of the
same day adds criterion 124 and W129 in TSK-0068, and its gap audit adds
criterion 125 and W130 in TSK-0069. The W02-DISPOSITION run of the same day
adds criterion 126 and W131 in TSK-0070. The owner's approval of the same day
adds criterion 127 and W132 in TSK-0071 for the root network subnets.
The 3.0.1 W03-FORMS request adds criterion 128 and W133 in TSK-0072 for
the W03-VERSION prerequisite, then criterion 129 and W134 in TSK-0073 for
the remaining authoring form and reader differences in this workspace.
The direct W04-LIFECYCLE 3.0.1 request adds criterion 130 and W135 in
TSK-0074 for the approved draft boundary and remaining lifecycle checks.
The direct W04-CONTENT 3.0.1 request adds criterion 131 and W136 in
TSK-0075 for staged document claims and their implementation evidence.
The direct W05-GATES 3.0.0 request adds criterion 132 and W137 in
TSK-0076 for unique quality guarantees, closed evidence selection and
measured document feedback.
The direct W06-DELIVERY 3.0.0 request adds criterion 133 and W138 in
TSK-0077 for exact Git delivery inputs and measured stage costs.
The direct W07-BRIEF 3.0.0 request adds criterion 134 and W139 in
TSK-0078 for request-bound understanding and scope checks.
The direct W07-ADAPTER 3.0.0 request adds criterion 135 and W140 in
TSK-0079 for native hook compatibility and evidence boundaries.

##### Owning Requirements

The direct P00-RECONCILE 1.1.0 request on 2026-11-20 reuses criterion 154
and W170 in TSK-0098. It reconciles this Docker workspace against the matching
package and confirmed Q-01–Q-04 decisions, excludes evidenced completed work
and routes only remaining or changed obligations. Historical acceptances stay
historical; they do not exempt newly expanded scope. P00 changes reconciliation
documents and delivers their checked PR only. Q-01's manageable remote-ref
history work belongs to final P17; Q-02's selected/redacted retention belongs
to P09/P10; Q-03's bounded supported native observations belong to P06–P13's
relevant stages. No other workspace, new subscription, unlimited call budget,
permission bypass or unrelated external deletion is inferred. Q-04 has no
Docker publication implementation scope.

This Spec makes concrete the frontmatter parents REQ-0004, REQ-0005,
REQ-0024, REQ-0026 and REQ-0027 together with AD-0004, AD-0030 and AD-0031.
The body also cites REQ-0003 (the ISO/IEC measurement wording and criterion114),
REQ-0025 (criterion114), and ADR-0050, ADR-0003 and ADR-0018 (criterion49/W54).
It cites no REQ-####-FR or REQ-####-NFR identifier.

The direct P05-DOCS-SDLC1.1.0 request adds criterion159/W175 in TSK-0103.
It reconciles current document responsibilities and real consumers, resolves
the draft workspace-guide ownership gap and conflicting universal reciprocity
wording, and preserves unfinished product, observation and acceptance duties.
Existing accepted work and P00–P04 implementation are reused. This approval
does not execute P06 or final P17 numbering, deletion or history work.

The direct P06-INDEPENDENT-REVIEW1.1.0 request adds criterion160/W176 in
TSK-0104. Maintain completed review tiers, carry and valid same-condition
native evidence. Correct category-only risk mandates and report actual
execution boundaries. Select enforced supported native review routes; role
names and writable-parent child settings never establish read-only access.
Confirmed Q03 authorizes finite existing-account observations, not new
subscriptions, permission bypass, live secret probes or unlimited retries.
P07 environment work and later prompts do not execute in this unit.

The direct P07-ENVIRONMENT1.1.0 request adds criterion161/W177 in TSK-0105.
Reuse the selected environments and scoped P06 native proof. Complete shared
admission and owned execution recovery through current runners; keep actual
service inventory, host/daemon resource budgets and source isolation distinct.
Only P07 and its normal delivery execute here; P08/P12 feature probes and P17
cutover remain their owners' work.

The direct P08-NATIVE-BRIEF1.2.0 request adds criterion162/W178 in TSK-0106.
It keeps BriefRecord 3.0.1 and the accepted criterion134 native evidence, and
adds only the first-change order: a session whose request was observed shows
and binds its brief before the first recognized workspace edit.

The direct P09-MEMORY1.2.0 request adds criterion163/W179 in TSK-0107. It
keeps schema 3, CAS, search and the observed TSK-0082 round trip and
stale-write refusal, and adds only the D09 delta: source states, conflicted
exclusion, typed request values and the revision-bound promotion outbox.

The direct P10-SESSIONS1.2.0 request adds criterion164/W180 in TSK-0108. It
keeps the capture hooks, transcript reconcile, lease fencing, deterministic
rules and the P09 outbox, and adds only the D10 delta: an ingest-sequence
cursor, accumulated provenance, redaction before the byte cap, the 30/90-day
split, the visible final response and a checkout-bound scheduler.

The direct P11-FORECAST1.2.0 request adds criterion165/W181 in TSK-0109. It
keeps the append-only forecast store, pre-start scoring, censoring and the
Wilson and pinball computations, and adds only the D11 delta: scoring per
task type and time basis, a store-counted comparable sample, the outcome's
forecast revision, blocked and open states and required assumptions.

The direct P12-PARALLEL1.2.0 request adds criterion166/W182 in TSK-0110. It
keeps the DAG, fenced leases, P07 admission, the cgroup scope and the
read-only-root sandbox, and adds only the D12 delta: Claude and Codex
provider units with a brief check before spawn, a provider sandbox profile,
recorded provider results and a real run of two independent workers.

The direct P13-OBSERVABILITY1.2.0 request adds criterion167/W183 in TSK-0111.
It keeps the capture, analysis, forecast and dispatch stores and the observe
report, adds no telemetry store, and adds only the D13 delta: dispatch
blocked states, time and CLI cost estimates, the analysis candidate chain to a
Task and an observed effect, the D10 lifetime for dispatch run folders, and
the real backup result in its owner Task.

The direct P14-DOCKER1.2.0 request adds criterion168/W184 in TSK-0112. It
keeps the HOME selector, the shared admission union against the product
inventory and the whole-stack refusal, and adds only the D14 delta: the HOME
job role comes from the `hy-home.role` label, never from the restart policy,
in the selector, the operating start and the common-controls check.

The direct P15-CLEANUP1.2.0 request adds criterion169/W185 in TSK-0113. It
keeps the `_workspace` staging contract and every tool's own cleanup, and adds
only the D15 delta: a lifecycle rule for one-off work artifacts, the current
classification of the staging surface and removal of what this program owns.

The direct P16-ACCEPT1.2.0 request adds criterion170/W186 in TSK-0114. It
records the owner's acceptance of the technically complete criteria, the
P17 readiness ledger with its open required boundaries, and the P17
preparation of managed remote refs; it does not mark the cutover ready while
a required boundary is open.

The direct D01 lifecycle v8 request adds criterion171/W187 in TSK-0115. It
re-observes the workspace, Compose and Spec Package inventory at the current
`main`, reuses accepted inventory work instead of rebuilding it, and routes
each open item to one next owner; it changes no source or runtime state.

The direct D07 lifecycle v8 request adds criterion172/W188 in TSK-0116. It
reuses the accepted OpenBao window, restore, catalog and SMTP results, removes
the renderer grants and Agent templates that no HOME consumer uses, and hands
the live window and the AI-011/INFRA-008 rotation to the owner.

The direct D02 lifecycle v8 request adds criterion173/W189 in TSK-0117. It
reuses the accepted Traefik, DNS, TLS and machine-route contracts, records the
A-side route census, closes the GDE-0079 route-table drift with a regression,
and hands the B-side acceptance and the host Hermes listener to the owner.

The direct D06 lifecycle v8 request adds criterion174/W190 in TSK-0118. By the
owner's choice it adds the n8n Assistant sandbox API and runner to the HOME
selection with the certs job, updates the privileged exception, and leaves
the remaining D06 items to their owners.

On 2026-11-26 the owner chose to run the experiment criterion 70 deferred as
a retrieval evaluation on this repository's documents; criterion176/W192 in
TSK-0119 owns it, and criterion 70 keeps its recorded not-required decision.

On 2026-11-26 the owner requested D03 of the lifecycle v8 prompts and chose
named mng-valkey roles for OAuth2 Proxy and Airflow, the named n8n account as
the public default, and a recorded risk for the ComfyUI anonymous `/root`
volume; criterion177/W193 in TSK-0120 owns it.

On 2026-11-27 the user requested D04 of the v9 prompts; criterion178/W194 in
TSK-0121 owns the Airflow 3.4.0 business path. The same day the user requested
D05 of the v9 prompts; criterion179/W195 in TSK-0122 owns it. D06 of the v9
prompts follows; criterion180/W196 in TSK-0123 owns it. D07 of the v9 prompts
follows; criterion181/W197 in TSK-0124 owns it. D10 of the v9 prompts
follows; criterion182/W198 in TSK-0125 owns it. D11 of the v9 prompts
follows; criterion183/W199 in TSK-0126 owns it. The Qdrant and Ollama
embedding contract follows; criterion184/W200 in TSK-0127 owns it. D12 of the
v9 prompts follows; criterion185/W201 in TSK-0128 owns it. The blog-data
Qdrant route follows; criterion186/W202 in TSK-0129 owns it.

#### Scope

##### In Scope

Within this package, LLM Wiki work is preparation only: documentation, schema,
connection contract, synthetic fixtures and future acceptance criteria are
allowed. The Wiki build from this workspace's provider role belongs to
[SPEC-0274](../0274-wiki-consumption-contract/spec.md); the preparation
acceptance here keeps its scope. Wiki Core/API/UI,
search, embeddings, collectors, application databases, production clients,
n8n Wiki reservations, blog-data writes and external workspace creation are
excluded. Requirements 16 and 17 are independent `opsflow_dev` manifest
validation, publication and notification jobs, not a Wiki engine or database.
LAB runtime is excluded; P08 may make actual typed `labs/` document moves with
required READMEs, links, Registry and path checks. Learning applications remain
excluded, including planning.

##### Non-goals

This Spec states no separate exclusion list; the exclusions that apply are stated inside the In Scope text above.

#### Behavior Contract

##### Normal Behavior

**Current P01 inventory contract (2026-11-01).**

This P01 uses the input workspace and current write boundary, not a historical
repository name, SHA or service total. `scan`, `compare` and `validate` expose
safe file/service observations, changed or invalidated review rows and schema
errors. A public record never contains private per-path metadata, authentication
bodies or secret-derived hashes. External symlinks are recorded without traversal;
private, binary, generated, inaccessible and Git-internal inputs state their
exclusion reason. An output excludes its own bytes from recursive fingerprinting.

Each requirement uses exactly one current disposition: `REUSE_ACCEPTED`,
`SOURCE_READY`, `IMPLEMENT_GAP`, `IMPROVEMENT_CANDIDATE`, `TEST_RESIDUAL`,
`BLOCKED`, `OUT_OF_SCOPE` or `NO_CHANGE`. Source, static checks, isolated tests,
historical operator acceptance, this execution's direct operation, credential
rotation, independent restore, hosted CI and final acceptance are independent
observations. Missing runtime/private evidence does not block unrelated local
source work. Historical acceptance is bound to its actual version, actor,
environment, target, consumer, criterion, date and source receipt.

The source census includes accessible files, separate projects and discovered
Compose include/extends/overlay/profile relations. List, explicit body review,
configuration render, runtime and restore have separate denominators and
numerators. Discovery is not a semantic review receipt or a deployment test.
All 13 tiers and eight learning domains have an explicit source/consumer and
adopt/defer/exclude disposition, including subsequently discovered services.
New learning applications, external projects and LAB runtime implementation
remain excluded; Wiki remains preparation only in this package (SPEC-0274 owns
the build).

Only one current writer integrates each changed path or explicit segment. The
requirement acceptance owner, writer, independent reviewer, data owner and
operational accepter remain separate fields. Unknown identities stay unknown.
P02–P12 routes are handoff labels, not user/account authority. DATA-0096, retired on 2026-11-14, was a
non-normative observation consumed by TSK-0040 and exact downstream handoffs;
existing service, port, Secret and version sources remain canonical.

**Current request scope (historical items 11–30).**

Each row has one primary execution owner and one disposition. Supporting
stages do not own the same acceptance criterion. The Task records evidence,
input revision and concrete residual targets; these rows are routing rather
than feature completion claims. A mixed request's primary disposition describes
its remaining work; applied sub-items are separately excluded in the Task.

| Requirement | Request | Primary | Disposition | Acceptance owner and supporting stages |
| --- | --- | --- | --- | --- |
| 11 | Service duplication and gaps | P07 | consumer-dependent | SPEC-0218 owns consumer-backed root leaf/control review; P00 reuses the supplied SERVICE_MATRIX and m0021 for SPEC-0212 source-set reconciliation, with no duplicate inventory |
| 12 | Service integration | P03 | consumer-dependent | SPEC-0204 owns integration; P04/P05 own independent `opsflow_dev` jobs; Wiki preparation has no external workspace, native/app assignment or production consumer |
| 13 | Files, configuration and environment | P02 | confirmed-gap | SPEC-0204 owns secret/layout parity; P03 endpoint contracts and P06 actual consumption use the same owner |
| 14 | Additional configuration | P03 | consumer-dependent | SPEC-0204 owns named-consumer integration; P01 secret prerequisites and P07 resource prerequisites support it |
| 15 | User function from input through recovery | P10 | consumer-dependent | SPEC-0204 owns infrastructure recovery boundaries; a future canonical SMTP interface may supply a named consumer, but no Wiki native/app assignment exists here |
| 16 | Airflow DEV/S3/DAG implementation | P04 | confirmed-gap | SPEC-0204 owns an independent `opsflow_dev` manifest validation, publication and notification job; it is not Wiki implementation |
| 17 | n8n use and implementation | P05 | confirmed-gap | SPEC-0204 owns an independent `opsflow_dev` manifest validation, publication and notification job; it is not Wiki implementation |
| 18 | Resources and permissions | P07 | confirmed-gap | SPEC-0218 owns common controls; incremental root leaf work requires observed demand and no guessed limits or LAB edits |
| 19 | Both common controls files | P07 | applied-excluded | SPEC-0218 owns existing v2 and any proven root-leaf/exception increment; preserve both common files |
| 20 | Template format | P08 | applied-excluded | P08 reuses SPEC-0227 criterion 1/W1/TSK-0001's accepted Stage05 template/schema/reader source; only changed-document/path checks remain |
| 21 | Incomplete Specs | SPEC01 | confirmed-gap | Current SPEC-0212 criterion 10 and TSK-0006 own lifecycle/source/evidence/merge/operation reconciliation; each existing Spec owns closure of its residuals |
| 22 | OpenBao migration and maintenance | P01 | consumer-dependent | SPEC-0204 owns per-consumer secret acceptance; P02 mapping and P06 consumption distinguish eligible, conditional, independent custody, unnecessary, candidate and excluded |
| 23 | Port distinctions | P03 | confirmed-gap | SPEC-0204 owns PORT_CONTRACT and port_inventory.py reconciliation; actual endpoint selection precedes runtime use |
| 24 | Active contract refresh | SPEC01 | confirmed-gap | Current SPEC-0212 criterion 9 and TSK-0006 own routing; SPEC-0204 owns its amended integration contract; other changed Specs amend their own acceptance |
| 25 | Separate common, domain and LAB documents | P08 | confirmed-gap | P08 moves LAB documents to typed `labs/` destinations with required READMEs and updated links/checks; LAB runtime remains excluded |
| 26 | Exclude learning applications | COORD | out-of-scope | Current SPEC-0212 criterion 9 and TSK-0006 own the global exclusion; every stage excludes planning, new files and resources for those applications |

Items 27–30 are execution constraints, not new numbered acceptance rows: use
the latest stable provider release, including compatible major/minor migrations
with recovery planning; delete legacy material only after source, runtime, jobs,
backup/restore and external consumers are confirmed absent. Disabled profiles
or absent traffic are not proof of no consumer.

That historical formulation predates the current infrastructure-audit route.
Criterion 9 records the historical numbered routes without changing the
accepted meaning of criteria 1–8. The direct current request supersedes its
restriction that an actual ROOT-image update needs a CVE, support end, or
required compatibility issue: every ROOT image is evaluated against its
official latest stable release. A compatibility, migration, consumer, or
recovery barrier may defer the update only when the owner records the exact
barrier, mitigation, review date, exit condition, and rollback boundary.
Latest-stable lookup does not itself prove a deployed, native, HOME, or
recovery result.

**Current infrastructure-audit routing (requirements 11–32).**

`INFRA-P0` fixes common source boundaries before any variable source change;
`INFRA-P1` then protects data, secrets, backups, and recovery prerequisites.
The remaining phases are sequenced by the Plan. The source-evidence ladder is
`SOURCE_APPLIED`, `STATIC_PASS`, `ISOLATED_PASS`, `NATIVE_PASS`, `HOME_PASS`,
`RECOVERY_PASS`, `BLOCKED`, `OUT_OF_SCOPE`, `SUPERSEDED`, and `NOT_RUN`.
Lower-stage PASS never satisfies a higher-stage result. The ladder is a
source-assurance axis that classifies how far a source change has been shown
to hold; it is not the Evidence `Result` domain. An Evidence row still records
its Registry `Result`, and a ladder level never stands in for a Result,
acceptance or completion.

| Requirement | Current primary owner | Current route and boundary |
| --- | --- | --- |
| 11 | SPEC-0218 / P07 | Consumer-backed root-leaf acceptance; SPEC-0212/P0 supplies the bounded inventory and route. |
| 12 | SPEC-0204 / P03 | Existing integration route; P0 maps the caller, contract, and verification leaf. |
| 13 | SPEC-0204 / P02 | Compose, secret, config, and consumer ownership reconciliation. |
| 14 | SPEC-0204 / P03 | Endpoint, ACL, S3, OIDC, resource, health, and upgrade prerequisites. |
| 15 | SPEC-0204 / P10 | Named input-to-recovery vertical acceptance; no P0 runtime claim. |
| 16 | SPEC-0204 / P04 | Existing Airflow DEV database/S3/DAG owner. |
| 17 | SPEC-0204 / P05 | Existing n8n outbox/SMTP owner. |
| 18 | SPEC-0218 / P07 | Measurement-backed resources, permissions, common controls, and exceptions. |
| 19 | SPEC-0218 / P07 | Existing v2 common-control owner; P0 only maps consumers and validation. |
| 20 | SPEC-0227 | Stage 05 template authority; SPEC-0204/P08 supports allowed document moves and LAB runtime remains excluded. |
| 21 | SPEC-0212 / P0 | Current lifecycle and acceptance inventory; each package retains residual closure. |
| 22 | SPEC-0204 / P01 | OpenBao classification; P02/P06 support mapping and consumer migration with rotation/recovery prerequisites. |
| 23 | SPEC-0204 / P03 | Listener, DNS, host, backend, and route-port contract owner. |
| 24 | SPEC-0212 / P0 | One-owner active-contract, consumer, and validation-route reconciliation. |
| 25 | SPEC-0204 / P08 | Operations-document layout and links; SPEC-0227 remains the template authority. |
| 26 | SPEC-0212 / P0 | Learning applications remain excluded from plans, code, data, and resources. |
| 27 | SEC01 | Official latest-stable, OCI identity, security, compatibility, migration, rollback, and evidence route; image owners implement approved changes. |
| 28 | SPEC-0204 / P09 criterion 13 / TSK-0008 | Offline Wiki preparation only; no Wiki service, database, API, UI, client, collector, or external workspace. |
| 29 | SMTP01 | Canonical SMTP source and real-consumer verification; retirement remains separate. |
| 30 | CLN01 | Retirement only after consumer, backup, external dependency, authorization, and recovery evidence. |
| 31 | SPEC-0204 / SEC01 (TSK-0009) image owner | Every actual ROOT-image change carries matching configuration, tests, templates, Guide, Policy, Runbook, and README updates in its logical unit; P08 checks documentation structure. Owner rerouted from P09 on 2026-10-21. |
| 32 | SPEC-0246 / TSK-0001 | Reuse accepted storage moves and measurements; criterion 6 owner acceptance, retained HDD-copy disposition, and dependent W6 policy promotion remain separate. |

The direct v30 request of 2026-10-26 extends existing criterion 19/W24 in
TSK-0008 to requirement 32 and the F01–F29 audit namespace. Completed
TSK-0006 criteria 9–10 and all other completed Task bodies remain unchanged.
The existing packaged requirements/crosswalk are source inputs; this Task
records current execution and hands each residual to its existing owner.
Prompt coverage, source implementation, actual verification and acceptance
remain four independent observations. A classified source survey may admit
an exact reversible source/test unit after its required review; missing
Native/HOME, private facts or operational authority block only dependent work.

For this v30 execution, delivery is local logical commits and per-Spec review
drafts. Remote push, PR mutation, merge, release and deployment require separate
direct authorization. Earlier remote-delivery instructions below retain their
historical scope and grant no current remote action. The two external app
planning instructions are reused outside tracked implementation; neither they
nor Template readiness authorizes application or sibling-repository changes.

**Current coordination audit.**

The current audit is a source-routing and handoff record, not a replacement for
the named owners' source, native, HOME, migration, rotation, recovery or
delivery evidence. Its classifications are prose results: `SOURCE_APPLIED`
means the reviewed source is already present; `CONFIRMED_GAP` names a concrete
source/document discrepancy; `RUNTIME_UNVERIFIED` retains a required target or
recovery boundary; `COMPLETE_FOR_SCOPE` closes only the stated coordination
scope; and `OUT_OF_SCOPE` records an excluded lane. They do not alter document
metadata or acceptance domains.

The coordinator owns this package's routing, source identity and handoff only.
SEC01 owns image/digest/build evidence; P01 owns OpenBao TLS, custody and
maintenance boundaries; P02 owns the value-free catalog; SMTP01 owns the
canonical SMTP source and alias; CLN01 owns the exact deletion assessment; P03
owns endpoint/port contracts; P04 owns SQL/DAG; P05 owns workflow/SMTP node;
P06 owns value migration; P07 owns root-leaf measurement; P08 owns Stage05
document moves; P10 owns the vertical acceptance; and SPEC01 owns active
contract reconciliation. `docker-compose.yml`, the Stage 99 Registry, shared
indexes and shared Tasks require an explicit single-writer lease before change.
Existing worktrees show activity but do not prove a writer is active; unknown
activity remains a handoff fact rather than an inferred lock release.

**Evidence and authority.**

1. Re-read `origin/main`, remote `main`, worktree state and differences from
   the baseline at the start of each unit. An equal main does not make an old
   success or failure a newly executed test. Do not reset, stash or clean user work.
2. Compare only the actual root include/service set to the bounded
   `current-service-inventory`. Historical tables and service counts are not
   current source authority. No new service-count constant is introduced.
3. Classify residuals as `confirmed-gap`, `consumer-dependent`,
   `runtime-unverified`, `applied-excluded` or `out-of-scope`, with evidence
   path, input revision and real execution target. `NO_CHANGE` is the action
   for applied-excluded work; a merged draft alone proves no runtime acceptance.
4. Current user scope takes precedence over old local source-only, CI and
   prompt contracts. Revise conflicting policy, Registry, hooks, validators
   and tests together when a real conflict exists. SPEC-0221's existing
   authority implementation is reused, not reimplemented.
5. Source authoring and delivery are authorized within this request. Actual
   credentials, host actions, migration and recovery require the named target,
   effects and recovery boundary at their owning stage. Missing target/tool
   permission stops only that dependent operation. Do not invent permissions,
   secret values or recovery material.
6. Keep `SOURCE`, `UNIT`, `STATIC`, `ISOLATED`, `HOME`, `MIGRATION`,
   `RECOVERY` and `DELIVERY` separate. Secret path migration, source creation,
   reference wiring, actual consumption, rotation, recovery and merge are
   distinct states. Local PASS never means native service or remote CI PASS.
7. Registry profiles and the [documentation protocol](../../00.workspace/03.process/documentation-protocol.md#document-language) govern authoring language.
   Preserve issued IDs, created dates and historical completed Task bodies.
   Reuse an existing owner; allocate a new Spec only through the actual Registry
   when new acceptance ownership is necessary, never reserve future numbers.
8. Run applicable regressions before implementation, commit each logical
   unit, create one PR per owning Spec and merge only after actual required
   checks and independent review. Shared writers and P08 moves are serialized
   as specified in the Plan; permission already supplied is not requested again.
9. Preserve OpenBao TLS, wrapped reauthentication, functional readiness, audit
   and snapshot work delivered by PRs #409/#410; residual HOME and migration/
   recovery verification remains separate work.

**R10 reconciliation boundaries.**

P01–P08 are purposes within this package, not eight new Specs. Preserve
existing feature owners, issued IDs, historical failures and acceptance.
Reversible source, documentation, governance and scoped checker changes are
authorized by the direct request. Remote push, PR, merge, publication,
deployment, credentials, managed/global settings and actual data removal
retain their action-specific authorization boundary. Unknown execution and
approval evidence remain unknown; a local source PASS does not replace them.

P02 also reconciles the language owner for new common agent explanations
with the request's Korean default; it does not bulk-translate old instructions
or frozen records. Existing memory source, physical store and backup remain
in place; no repeat native-memory migration or private-body audit is implied.
P04 retires an asset only after its current consumers, retained assurance,
hold, authorization and recovery requirements have been established.

##### Failure and Edge Cases

Reconciliation fails when a request item has competing acceptance owners,
a source or historical receipt is presented as fresh runtime acceptance, or
shared paths change without the assigned writer. Learning-app work, actual
Wiki implementation, unproven consumer retirement and unnamed operational
targets remain outside the routed execution boundaries.

The infrastructure-audit coordination also fails if a ROOT-image result is
called current without an official release/source date and compatibility
assessment, a lower evidence stage is promoted, a shared path changes without
its lease, or a destructive/secret/live action proceeds without its named
target, backup, recovery boundary, and action-specific authorization.

#### Acceptance Criteria

##### Criteria

1. The current Task records local/remote baseline and worktree evidence,
   root/inventory set equality or exact differences, and private/LAB exclusions.
2. Requirements 11–26 have exactly one primary owner and disposition, with
   evidence-backed NO_CHANGE actions and concrete residual targets.
3. Every draft, in-progress or blocked Spec found from frontmatter has a
   source/evidence/merge/operation disposition. Stale-record reconciliation
   and code work are distinguished without rewriting completed Tasks. (Historical wording: current Spec states are draft, in-review, approved and cancelled; in-progress and blocked are Task states.)
4. SPEC-0204 and this package use the current request, CI and ownership
   contracts; genuine enforcer conflicts are fixed together or recorded absent.
5. The Plan names shared writers, execution dependencies, verification and
   rollback; the Task records commands, input SHA, outcomes, review and delivery,
   with unavailable downstream operations explicitly NOT_RUN.
6. The original baseline, inventory/profile and QA/protection observations
   remain identifiable in TSK-0001 as dated evidence. They are not re-executed
   by this contract; old criterion numbering is retained for evidence integrity.
7. The earlier twenty-item and open-Spec disposition remains identifiable in
   TSK-0002. Its older request/prompt routes are superseded by this contract;
   preserved learning-app mentions grant no current planning authority.
8. The active routing records Wiki preparation, independent `opsflow_dev` jobs,
   P08 LAB document moves, latest-stable planning, consumer-confirmed deletion,
   and the SEC01 → SMTP source transition → CLN01 sequence.
9. A current Task maps requirements 11–30 to one existing owner, criterion,
   Plan unit, Task, state/evidence location, source target, verification leaf,
   unresolved lane and prose classification. It also records writer/lock
   ownership, open-worktree uncertainty, unsafe-resource and recovery
   boundaries, and the sequencing before shared files, migrations, rotations,
   deletions or document moves. The audit uses the current main identity and
   never treats source or historical evidence as a runtime result.
10. A current Task inventories every tracked package with a draft or in-review
    Spec or Plan, a ready, in-progress or blocked Task or Execution Item, and
    every approved parent with a nonterminal Task or item. It treats Spec/Plan
    state as approval and Task/item state as execution, records the actual
    source/static checks it ran, and hands the exact next input to the owner
    without creating a duplicate acceptance record.

11. P01 binds the actual branch, HEAD, index/worktree, historical delta,
    request identity and available authority to a classified finding map;
    recorded shared approval and local adoption are separate claims.
12. P02 corrects current role/language/template/link conflicts at their
    canonical owner and affected consumers; coupled contract changes preserve
    historical records and distinguish proposed shared meaning from approval.
13. P03 reconciles Task execution, criterion acceptance and parent authority
    against actual evidence, including SPEC-0241 and SPEC-0236/0237, without
    converting a merge, static PASS or old approval into a new acceptance.
14. P04 assesses completed/superseded units and temporary QA by direct
    consumers and required assurances, promotes durable meaning and performs
    only justified, authorized retention or retirement with source preserved.
15. P05 maps Git/native hooks and hosted jobs to actual inputs and leaf
    producers, fixes reproduced push-stage or duplicate-call defects, and
    distinguishes declared, installed, synthetic and real-push observations.
16. P06 identifies the actual branch/change/release/CHANGELOG producers and
    authorization boundary; source corrections preserve main protection,
    immutable history and separate release, deployment and recovery results.
17. P07 reuses SPEC-0236/0237 memory and backup records, assesses native-off,
    shared-store identity, freshness, conflict, capacity and secret boundaries,
    and implements justified gaps with synthetic data; private bodies and
    actual provider acceptance remain outside unobserved claims.
18. P08 corrects demonstrated OpenBao/operations source discrepancies while
    retaining service-specific security and recovery checks; purpose quality
    measures and durable owner promotion trace actual evidence and limits.
19. TSK-0008 records an `INFRA-P0` source snapshot for requirements 11–32:
    root/inventory scope, one current owner route per requirement, changed-file
    to test/gate/rollback mapping, shared-writer leases, evidence ladder, and
    the distinct F01–F29 audit routes, and explicit pending native, HOME,
    recovery, and delivery boundaries. It does
    not alter historical r10 criteria 11–18 or claim downstream execution.
20. TSK-0009 classifies current P01-P08 follow-up findings, removes a
    demonstrated same-input link-graph duplicate, and corrects memory-source
    revision trust and CLI shared-store identity only with scoped regression and
    CI-consumer checks. It keeps
    historical criteria 11-18 unchanged, records unavailable checks as
    NOT_RUN, and leaves runtime, remote, and named leaf-owner acceptance
    outside this criterion.
21. TSK-0010 classifies every link counted by the `historical-links-unrecorded`
    warning against its pre-archive Git origin, separates links proven to
    resolve historically from the residual set, and names the cause it can
    prove. It changes no archived body, retention-catalog row, or checker, and
    it does not convert the warning into a failure or a pass.
22. TSK-0011 groups every tracked retention-class payload file into its
    catalog unit and records, per unit, current Markdown and machine
    consumers, capture state, hold, and an isolated Git restore result for the
    units that could be approved. It names which units are removal candidates
    and which are blocked and why. It removes nothing, adds no catalog row or
    authorization, and grants no removal approval.
23. TSK-0012 moves the TSK-0011 candidate units that have no current
    consumer to `git-history-only` under the owner's unit, action and date
    scoped approval: it adds capture rows for
    pre-catalog candidates, one assessment row per unit, and removes each whole
    payload in the same change. Blocked units stay retained, and the archive
    integrity and link checks pass after removal.
24. TSK-0013 records the 2026-10-29 review of the remaining request areas:
    each finding is applied with its own checks, or deferred or blocked with
    a named owner and reason. It changes no completed Task and claims no
    remote, runtime, or four-repository adoption.
25. TSK-0014 corrects the stated cause of the slower archive check and removes
    the measured repeat, without changing any archive finding.
26. TSK-0015 applies the owner's approval of the two items TSK-0013 blocked:
    it removes the unused git-cliff configuration and adds `###` subtopics to
    the templates whose sections hold several distinct contents. It also
    repairs the index-membership regression that the TSK-0012 removal caused
    on `main`.
27. TSK-0016 classifies every test that asserts a literal repository path is
    absent as guarding a current rule or only recording a past removal, and
    deletes none. It lists the scripts that write under `_workspace` without
    changing their paths, and keeps four-repository, remote, runtime, and
    native-loader acceptance `NOT_RUN` with the owner.
28. TSK-0017 re-reviews the TSK-0016 deferred and not-run items: each
    past-removal absence check is kept, or replaced by a current-rule check
    that fails on the same leftover. Remote protection and the other three
    repositories are read without writing; four-repository adoption is not
    claimed without a shared revision, and runtime acceptance stays `NOT_RUN`.
29. TSK-0018 applies the owner's choices on the items TSK-0017 left open: it
    narrows the repository merge methods to merge commits with a read-back,
    names the cause of the pre-existing unit failures without changing any
    secret surface, records a static Compose validation that starts nothing,
    and hands the cross-repository gaps to their owners without writing to
    another repository.
30. TSK-0019 applies the owner's choices on the gaps a re-read of the
    request found: the stale non-SemVer `main-current` tag is deleted under
    ref-scoped approval with its commit kept in history, and the worktree
    location rule names `.worktrees/<branch>`.
31. TSK-0020 gives the requirement template's non-functional line a quality
    characteristic and a measure, following REQ-0003's existing ISO/IEC
    25010/25023/25030 use, without a separate compliance section or registry
    and without rewriting existing requirements.
32. TSK-0021 scopes the worktree location rule to branch worktrees, so the
    detached checkout `run-ci-precommit.sh` creates and removes in its own
    scratch directory does not contradict it.
33. TSK-0022 records a read-only snapshot of running containers without
    starting, stopping, or recreating any, names declared-versus-running
    drift for its owner, and audits each canonical skill for needed
    references or scripts without creating any.
34. TSK-0023 records that the owner recreated `airflow-statsd-exporter`, that
    it now runs its declared healthcheck and reports healthy, and that every
    running `hy-home-infra` container is healthy; the agent read state only.
35. TSK-0024 checks every repository path that `.agents/`, `.claude/`, and
    `.codex/` name and corrects each one that no longer exists.
36. TSK-0025 checks script, infra, workflow, and test paths named by active
    files outside Stage 03 and Stage 98, removes the dead CI routing prefix,
    and keeps dated research, ledgers, fixtures, and intentional absence
    lists unchanged.
37. TSK-0026 re-runs the full request against the current baseline without
    redoing kept work, closes TSK-0008 on its owner-accepted criterion, and
    records the request-line meaning audit and the pairwise CR conflict check
    as not performed.
38. TSK-0027 reads the Stage 98 policy text in the archive index and the
    documentation protocol against the code and checks that enforce it, and
    corrects each statement that no longer matches.
39. TSK-0028 reads the SDLC policy and the CI/QA policy against the Registry,
    the Spec Package reader, the workflows, and the hooks, and renames the
    sole release workflow to a name that matches what it does.
40. TSK-0029 records a meaning judgement against this repository for each
    of the 355 non-blank request lines, keeps raw wording preservation
    unverified, and corrects the stale statement it confirms.
41. TSK-0030 judges all 10,878 pairs of the 148 requirements, lists every
    pair that is not a different responsibility with its reason, and blocks
    execution only on a real contradiction.
42. TSK-0031 adds the missing rules for request lines L047, L171, L175,
    L292, and L369, each in its canonical owner.
43. TSK-0032 makes non-README governance and provider documents English,
    enforces it through their Registry profiles, and keeps every README
    Korean.
44. TSK-0033 gives every canonical skill a Verification section with
    observable success conditions and makes the section required.
45. TSK-0034 moves the Migration 0003 cutover proof out of the general
    archive module without changing what any check proves.
46. TSK-0035 writes the missing rule text behind the partly met request
    lines in their canonical owners and records the lines later Tasks closed.
47. TSK-0036 records the read-only investigations, the owner decisions and
    the Stage 01, 02 and 05 fixes they led to.
48. TSK-0037 lets the validator accept the one owner-approved `Resolves`
    correction of a completed Task and nothing else.
49. TSK-0038 accepts ADR-0050 and moves ADR-0003 and ADR-0018 to the
    superseded archive.
50. TSK-0039 records an owner decision for every open Spec Package and
    promotes the OpenTofu operations documents.

51. P01.01 binds the input workspace boundary, discovered Git and non-Git
    roots, HEAD and dirty paths to safe file fingerprints without following
    external symlinks or overwriting user changes.
52. P01.02 publishes current file, service, connection, tier and learning
    coverage with separate list, body-review, render, runtime and restore
    denominators; unreviewed, private and excluded inputs stay explicit.
53. P01.03 records the eight request dispositions independently from source,
    tests, historical operator acceptance and current operational evidence;
    accepted n8n, storage and Storybook scopes and recorded OpenBao/Hermes
    operational cuts are preserved.
54. P01.04 assigns a single writer to each actual changed path or segment,
    separately identifying acceptance owner, reviewer, data owner and operator,
    and hands service changes to their leaf owners.
55. P01.05 records directly consulted official sources, version/platform
    applicability, adoption or deferral and normal/rejection/recovery questions
    without treating release existence as installation or runtime acceptance.
56. P02.01 records and reconciles the caller network, DNS, listener, service
    DNS, host-published and gateway backend ports for selected public source
    contracts without widening networks or publishing a new host port.
57. P02.02 preserves the distinct browser, application and machine identity
    boundaries, records issuer, audience, redirect and expiry rejection scope,
    and constrains direct backend access without presenting static routes as
    a fresh login or authorization result.
58. P02.03 records DEV/MNG environment and readiness contracts independently
    from process liveness, initialization, dependencies and product function;
    unsupported variables, empty paths and unobserved product registration
    remain explicit residuals.
59. P02.04 retains shared MNG Valkey as the default topology, reuses named
    n8n ACL and dedicated-broker opt-in contracts, and records safe secret
    delivery and persistence/recovery boundaries without issuing or rotating
    credentials.
60. P02.05 publishes selected connection evidence and hands P03–P08 exact
    residuals by fingerprint, writer, test and recovery boundary. The approved
    Grafana public exception is limited to GET/HEAD for `/favicon.ico` and
    `/robots.txt`; any other method is rejected before the normal route and
    its policy review is due on 2026-12-02.
61. P03.01 keeps local-only model use as the default, distinguishes local,
    Ollama-mediated cloud and direct-cloud paths, and records every selected
    model, actor, credential boundary, network and budget without downloading a
    model, issuing a credential or treating a route as a successful inference.
62. P03.02 records the supported Open Notebook registration and recovery
    contract for `gemma4:e2b` chat and `embeddinggemma-2:740m` 768-dimensional
    embedding use. It preserves existing WebUI identity, RAG and persistence,
    rejects conflicting stored registrations, and keeps liveness distinct from
    stored-model and functional readiness.
63. P03.03 retains the existing external n8n runners while binding their
    image/version, token boundary, temporary writable paths, network reach and
    resource limits to a minimum-privilege source contract. It does not alter
    shared resource originals, issue secrets or call an isolated source proof a
    HOME execution.
64. P03.04 constrains approved automation tools by destination, method,
    credential, request/response size and retry budget before credential use;
    it rejects model or retrieved content as an authority to widen those
    controls and records the unresolved real-installation policy separately.
65. P03.05 reuses the completed offline Wiki preparation package, adds only
    current source-to-contract and synthetic-evaluation evidence, and leaves
    Wiki runtime, database, client, collector, external workspace and LAB
    runtime uncreated.

66. P04.01 preserves management metadata and DEV business ownership, records
    the existing initialization and restore boundaries, and changes only
    demonstrated cross-consumption without creating databases in bulk.
67. P04.02 repairs the existing Airflow connection commands with one-time
    credential-component encoding, bounded private-file reads, current MNG
    listener variables and the fixed DEV listener contract. Invalid bounded
    manifests are quarantined before publication; the existing raw digest is
    exposed as data_version without changing run_id or P05 outbox semantics.
    Independent isolated restore covers roles, schema, objects and metadata,
    followed by same-input replay without duplicate publication.
68. P04.03 preserves the existing platform_dev CDC/Avro path and its scoped
    historical acceptance. Opsflow CDC adoption requires a named consumer,
    DEV owner, publication, slot, topic, offset and recovery contract; no
    consumerless standing stream or silent database repointing is introduced.
69. P04.04 reuses the existing Opsflow quality gate and keeps raw, quarantine
    and published results distinct. Optional dbt, GX and processing-engine
    smoke checks are not promoted to business publication or data access.
70. P04.05 defers a new reproducibility/time-series experiment until its actual
    dataset/version, time field, target, baseline and data owner are supplied.
    The public inventory does not imply the absence of private experiments.
71. P04.06 preserves the accepted optional Iceberg platform while deferring
    adoption for this workload. Catalog, object metadata and checkpoints have
    one documented recovery boundary; snapshot rollback is not independent
    restore, and no expiry or orphan deletion is authorized.

72. P05.01 preserves the historical C19/C22 n8n queue and schedule acceptance
    at its original 2.43.6 version, actor and environment scope. Current source,
    cached-image parity and actual private workflows remain separate evidence;
    an old accepted record is neither rebuilt nor promoted to a new live PASS.
73. P05.02 adds one manual no-send dead-notification reprocess per explicit
    owner approval, preserves attempt/audit history and rejects bulk or implicit
    retry. Restored sending becomes unknown, and in-flight execution must reach
    a verified recovery barrier before an independent target resumes. Actual
    SMTP acceptance uncertainty never becomes proved no-send from capture absence.
74. P05.03 introduces no binary storage. The selected manifest notifier rejects
    input.binary, while exact source/image behavior of n8n queue-mode default
    database storage is recorded independently from private-workflow adoption.
75. P05.04 adds an explicit optional authenticated isolated Mailpit STARTTLS
    profile and verifies selected notifier behavior, including refreshed material
    under the same credential ID on the next execution. P06 retains actual
    producer/secret authority; real delivery, operating credentials and HOME
    rotation or restore are not authorized by local fixture evidence.
76. P06.01 retains the public secret catalog as the sole metadata authority,
    validates its generated views and supported delivery contracts, and rejects
    duplicate or unapproved identities without disclosing secret values.
77. P06.02 compares complete public and private environment and registry
    structure with value fields excluded, using protected read-only inputs and
    rejecting unsafe or ambiguous content without exposing private material.
78. P06.03 preserves scoped OpenBao trust, custody, snapshot and recovery
    acceptance, and records current source, actors, versions and residuals
    separately from unexecuted operation.
79. P06.04 retains completed consumer transitions and records untransitioned
    or held consumers and the n8n native credential handoff; a rendered value
    is not proof of consumer use or authorization for a new copy.
80. P06.05 retains the SMTP canonical identity and alias, hardens bounded
    public/private source reads, and records a missing historical copy without
    claiming equality, deletion or actual consumer cutover.
81. P06.06 records the reader, backup, custody and recovery evidence for secret
    retirement candidates. Unknown or unauthorized targets remain held, and
    no deletion or consumer-zero conclusion follows from absence of runtime.
82. P07.01 closes explicit producer selections over required dependencies and
    existing companions, without implying profile siblings start automatically
    or issuing an operational start.
83. P07.02 distinguishes independently expected scrape targets, exporter and
    backend status, missing and stale observations, and their dashboard and
    alert evidence without promoting scrape success to functional readiness.
84. P07.03 preserves the authenticated quality OTLP metrics path and separate
    trace and log paths while verifying pinned Alloy delivery signals with an
    owned isolated Prometheus and bounded failure/recovery tests.
85. P07.04 records selection-aware expected targets, intentional stops and
    missing inventory separately, preserving existing DEV on/off semantics and
    deferring unowned workflow-specific freshness contracts.
86. P08.01 inventories current declared images, build bases and package locks,
    binds them to official candidate and advisory applicability, and records
    missing lookup or artifact evidence without treating it as a current
    support, signature or runtime result.
87. P08.02 evaluates the selected Valkey 9.1.3 and n8n 2.45.7 compatibility
    bundles with their actual consumers, pins and recovery boundaries. It does
    not generalize a cluster-only Valkey advisory to non-cluster instances or
    activate a candidate lacking its required source and isolated proof.
88. P08.03 preserves Storybook 10.6.3 and its accepted UI scope while checking
    the tracked lock in a clean isolated installation. Local installation,
    remote-device and current-runtime observations remain distinct.
89. P08.04 binds each selected artifact to its own publisher, identity or key,
    digest and available provenance/SBOM/license evidence. A base-image or
    sample-service receipt never proves a custom or unrelated image; unavailable
    material remains an explicit residual.
90. P09.01 records all fifteen requested role comparisons against current public
    declarations and named consumers, retaining distinct functions and marking
    unobserved use, ownership and cost as unknown rather than inferring removal.
91. P09.02 preserves the existing common-control source and exception registry
    while making base/overlay provenance and canonical measurement binding
    explicit. A short host observation is not capacity, resource-limit, RPO or
    RTO acceptance.
92. P09.03 reuses the accepted SPEC-0246 C1–C6 storage placement. Read-only
    current-source comparison may identify drift, but does not re-run a move,
    change a host setting or reopen C6 merely because the observation environment
    has a read-only mount.
93. P09.04 hardens only the retirement manifest's public input handling. No
    candidate is eligible from disabled state, missing traffic or a missing path;
    Secret and protected recovery material remain under their existing owners.
94. P10.01 normalizes only current generation-7 evidence and acceptance records,
    preserving completed bodies and recording metadata/corpus validator failures
    as residuals rather than rewriting completed Task bodies or declaring completion.
95. P10.02 registers existing P03 public validation and P04/P05 required
    selectors in every declared local context without admission weakening or
    converting local plan evidence into remote CI acceptance.
96. P10.03 aligns hook and governance wording to active repository-changing work
    while retaining fail-closed approval, Secret protection and required checks.
97. P10.04 preserves the registered result lifecycle for pass, fail, cancellation
    and not-run states, keeping local, operational and remote acceptance separate.
98. P11.01 requires every new direct Hermes report to reference a collector-issued,
    execution-bound source receipt. The scheduled instant, response bytes digest,
    final URL and collector call identifier are evidence only; they neither add a
    Publisher signature nor replace the independent Attester decision.
99. P11.02 verifies direct Gateway receipts with the exact response contract and
    persists uncertain/corrupt local submission state fail-closed. A local request
    binding and Gateway durable receipt remain distinct from server-side source
    binding and final Windows delivery.
100. P11.03 preserves the selected Export 2.0 schema and separates its synthetic
     ACK fixture from the two historical Export 1.0 Windows ACKs. A new item,
     real Windows B receive/ACK and scheduled delivery require their own evidence.
101. P11.04 permits only bounded source and owned isolated replay/backup tests for
     the Attester and direct outbox. Corrupt, mixed, incomplete or unverifiable
     records remain held; restore never authorizes automatic resend of uncertain
     delivery.
102. P11.05 records the five independent Hermes trust boundaries and the exact
     external Windows handoff. Live routes, credentials, service restart, remote
     CI and external repository changes remain outside this local Task.
103. D12 installs the Opsflow manifest workload in HOME in six ordered steps
     (backup, migrations with the 008 check, bucket and canaries, code install, paused synthetic
     run, unpause), each with its own recorded check, in an owner-approved
     window. Rollback removes installed files, keeps backups and drops nothing
     that existed before.
104. TSK-0052 gives each current ledger entry a fresh review and a reviewed
     decision from official release and advisory sources, so the
     latest-version gate passes, or records the entries it cannot review as
     explicit residuals without inventing a lookup.
105. TSK-0052 binds each selected image artifact to its own publisher
     signature, provenance and SBOM evidence where the publisher provides it.
     A receipt for one artifact never proves another, and missing material
     stays an explicit residual.

106. The master follow-up assesses the108 current-workspace requirements and
     twelve supplement clauses, preserves accepted and terminal scopes,
     corrects current guidance and routes remaining source/native/operational
     obligations to their existing owners. An assessment table does not prove
     full semantic atomization or operational acceptance.
107. TSK-0054 restores the scheduled Hermes `devops` daily brief so one
     scheduled run submits a final report through the Gateway and the
     `HermesResearchNoSuccess` and `HermesResearchBlocked` alerts for it
     resolve, or records the external cause as an explicit residual.
108. TSK-0055 collects host-run Hermes OTLP traces, logs and gateway metrics
     through a loopback-only, bearer-authenticated Alloy receiver into Tempo,
     Loki and Prometheus, shows them in the Hermes Grafana dashboard, and
     sends only Hermes-redacted log content.
109. TSK-0056 assesses the v14.2 W01 obligations GOV-01 to GOV-08 and SUP-12
     against their canonical owners, corrects only reproduced gaps, and
     records local adoption separately from cross-repository adoption. An
     assessment row is not acceptance of a common contract.
110. TSK-0057 assesses the v14.2 W02 obligations ARC-01 to ARC-09, and the
     v14.7 W02 obligations W02-A, W02-B, R147-08, QA-C04, OPEN-ARCHIVE and
     the legacy WP-19 and WP-20, against the current retention and retirement owners, proves byte recovery for
     each removal candidate before any removal, and blocks a removal whose
     acceptance, promotion, hold, authority or recovery is unmet.
111. TSK-0058 assesses the v14.2 W03 obligations DOC-01 to DOC-12 and SUP-11
     against the Registry, templates, generators, parsers and validators.
     Each changed key, section or table has a producer, a consumer and a
     passing and a failing test; only current documents migrate, and
     historical and completed evidence keeps its form.
112. TSK-0059 assesses the v14.7 W00 obligations against this workspace: the
     read boundary and denominator, the pull requests merged after the v14.2
     intake, the historical audit IDs OPEN-01 to OPEN-14, and the differences
     between the current Registry, policies, glossary, validators and hooks and
     the common target contracts. Each difference has one named writer and
     receiving work unit; a conflict with the current requirement is corrected
     with a passing and a failing test where a contract changes, and an unrun
     or unverified item stays visible with its owner.
113. TSK-0060 assesses the v14.7 W01 obligations GOV-01 to GOV-08, SUP-12,
     R45-03, R45-08, R147-03, 09 and 19, W01-A, W01-B, QA-C01 and the
     legacy WP-06 and WP-07 against their canonical owners,
     records each common contract's revision, approval and local adoption
     state, and corrects conflicting governance policy with passing checks.
     Local adoption is never reported as adoption by another repository.
114. TSK-0061 gives every functional and quality requirement in REQ-0024 to
     REQ-0027 its own acceptance condition, and the REQ-0003 quality
     requirements theirs, using only existing condition text or the
     requirement's own text and measure. Each Requirement keeps its
     verification method, and the metadata, link and lifecycle checks pass.
115. TSK-0062 corrects the W00 to W03 results that deviate from their
     requirements: each common glossary row matches the shared vocabulary
     contract with local meaning only under Local Extensions; the incident
     and postmortem never-retire rule has its policy owner; each derived
     TemplateDefinition keeps the section contract's requiredness, condition,
     order and prohibited content; and the R07 relation and R08 link types
     are defined in the policy and bound in the Registry, each change with a
     passing and a failing test where a contract changes.
116. TSK-0063 binds each Registry `common` heading value to its place in the
     common form through `common.section_forms`, which the Registry check
     compares with the profile's registered sections and the Spec Package
     reader reads instead of a code table; the SDLC policy states the Plan,
     target-document and Task owners of promotion, the separate record of
     each state axis, the actor and evidence of each transition event, and
     the acceptance, withdrawal and readiness rules the v14.7 W04 IDs
     require; and TSK-0063 records a verdict and owner for each W04 ID. A
     wrong or missing binding fails, older
     Registries without the binding still validate, and the existing reader
     tests still pass.
117. TSK-0064 makes the checkers enforce the W05 rules they can: a
     disposition entry lists only statuses its profile's lifecycle reaches and
     none for an Incident or Postmortem lifecycle; each derived
     TemplateDefinition H2 carries the contract's single empty rule and each
     H3 none; the glossary's common rows match the adopted vocabulary contract
     pinned in the Registry; a profile or template role with a `release` or
     `releases` name token is rejected, other names staying a review; a link
     title is one of the four link types and an `evidence` link is
     commit-pinned; and a
     passed `next_review_at` marks an operations document stale. Each rule has
     a test that fails without it, historical Registries still validate, and
     TSK-0064 records a verdict and owner for each W05 handoff.
118. TSK-0064 derives reverse lookups and Change Impact from the forward
     records: `check-document-links.py --impact <path>` reports the documents
     whose `parent_ids` or `supersedes` name the target, the documents with an
     untitled or `normative` link to it, and the transitive closure over the
     first and third, failing on nothing it finds, exiting 2 for a path
     that is not a current document and 1 on unreadable input; each Registry
     `template_roles[*].consumer_paths` entry is a tracked file, as the
     TemplateDefinition contract's enumeration of consumers found; a test
     fails without each part, and the protocol no longer says no tool derives
     them.

119. TSK-0064 removes the six ready packages SPEC-0248, SPEC-0249, SPEC-0250,
     SPEC-0260, SPEC-0264 and SPEC-0265 under the retirement preconditions,
     with the owner's approval of 2026-11-14. It records each package's
     criterion state, a Promotion Receipt per package, the last commit and
     path of each removed file with its reachability from `main`, and the
     reservation of the six numbers in the Registry Spec `reserved_history`;
     every inbound consumer is updated in the same change, and the restore
     and byte comparison after merge is recorded or stays `NOT_RUN`.
120. TSK-0064 closes the W05-primary QA cases: `run-ci-gate.py --crosswalk`
     derives a caller, leaf, entrypoint, test, owner and consumer row for every
     gate leaf from `.github/workflow-contract.yml`, where each leaf declares a
     typed `guarantee` so a security or deploy leaf is never reported as a
     duplicate; a recorded PASS is refused when the source, base, a toolchain
     lock digest or, for a leaf declaring `security_db: grype`, the Grype
     database identity changes, and an `INVALID` identity is refused outright;
     document versions accept full SemVer 2.0.0 and `release.py` compares them
     by precedence, refusing an equal-precedence release, tag or CHANGELOG
     entry; the staged-index tests are named; and a per-module local timing
     baseline is recorded. Each behavior change has a test that fails without
     it, and each limit names its owner.
121. TSK-0065 runs v14.7 W06 for this workspace: the twelve Git action cells
     are bound to real triggers in the Git workflow policy; hosted CI runs the
     ten leaves W05 handed off, in shard jobs under one aggregate
     `candidate-quality` job that fails unless every shard succeeded; Git's
     automatic merge subjects pass the one commit grammar, the installed
     `commit-msg` hook and unusual staged filenames are tested, and an
     uninstalled hook is reported as such; release publication always refuses
     a version lower than a published one, since backports are disallowed;
     the single-person review path names its risk owners, diff checklist and
     explicit acceptance, and its no-model-API rule covers self-hosted and
     proxied models; the owner-approved SHA pinning and immutable releases are
     applied with read-back; and each W06 requirement, carry-forward key and
     OPEN-13/OPEN-14 has a verdict and owner. Each behavior change has a test
     that fails without it.
122. TSK-0066 runs the 3.0.1 W00-DELTA for this workspace: the baseline,
     the pull requests merged since criterion 121 was accepted, and a
     KEEP_VERIFIED, CHANGE, REPLACE, REMOVE or UNVERIFIED verdict per
     docker-profile item are recorded with their evidence and read scope, and
     each remaining difference names one receiving work unit. No requirement
     is lowered to match the implementation.
123. TSK-0067 audits TSK-0066 against every W00-DELTA step and acceptance
     test: mounts, installed tools, the diff review of each pull request,
     the named external sources, the four verdict axes and the latency
     comparison are recorded; a verdict that over-blocks the confirmed draft
     rule is corrected; and an accepted requirement left unmet by a retired
     package is handed to a receiving work unit instead of being dropped.
124. TSK-0068 runs the 3.0.1 W01-CONTRACT for this workspace: each rule it
     compares has a verdict, owner, consumers and enforcement state; the
     glossary follows the owner-approved `repository-vocabulary` 3.0.1 with
     the Korean column and the check rejects a row that does not fill it;
     review effort follows risk (Q08); a draft never authorizes work on its
     own (Q-DRAFT); and every changed rule's consumers change with it. Each
     behavior change has a test that fails without it.
125. TSK-0069 audits TSK-0068 against every W01-CONTRACT step and
     acceptance test: every governance policy has its purpose, owner, code
     consumers and enforcement recorded; document and contract versions are
     three integers only, as Q03 and the shared vocabulary require, with
     product versions unchanged; and fit and violation cases are recorded.
126. TSK-0070 runs the 3.0.1 W02-DISPOSITION for this workspace: every
     open Task has a class, a remaining item and an owner; only the owner's
     per-item withdrawals change a criterion; no unfinished work is deleted
     or marked completed; closed audit questions stay inactive; and the final
     cutover targets are listed without being changed.
127. TSK-0071 gives every network the root `docker-compose.yml` defines an
     explicit subnet, which a contract test enforces, records them in
     AD-0026, and applies them by recreating only the three affected
     networks and their four containers, with each subnet read back.
128. TSK-0072 makes the Registry and TemplateDefinition expose separate
     contract identity and numeric version. Current document values use
     the numeric profile, historical comparisons preserve their documented
     precedence, and product releases retain full SemVer.
129. After the W03-VERSION functionality is proven, TSK-0073 checks the
     3.0.1 role purposes against the current forms and implements demonstrated
     gaps. Authored forms and template projections distinguish real sections
     and tables from Markdown examples. Focused checks cover conditional
     content, relations, native formats and the retired Release document role.
130. TSK-0074 verifies the settled draft boundary and closes demonstrated
     lifecycle gaps. Draft authoring and scoped checks remain available.
     Execution and acceptance use their applicable authority and evidence.
     Effective authored documents reject unresolved author markers, and
     structural checks do not issue approval.
131. TSK-0075 inventories the current Stage 01, 02, 05 and 90 documents,
     records actual read and evidence coverage per file, corrects demonstrated
     claim mismatches in the owning documents, and retains any unmet
     requirement with its implementation owner. Isolated command checks
     support only the exercised behavior. Unread claims and unobserved
     live operations stay explicit.
132. TSK-0076 identifies the actual event, candidate, check and result
     consumers. A small authored document change avoids unrelated validator
     regressions. Shared immutable inputs reduce measured corpus cost while
     keeping the document and security findings. Missing, stale or invalid
     required execution evidence cannot close a hosted check.
133. TSK-0077 binds installed Git checks and hosted selection to their
     actual staged, ref and merge candidate inputs. A changed path in the
     authenticated merge result stays selectable even if the PR head names
     another path. Retain the required aggregate, tool isolation controls
     and distinct main security evidence, with hosted observations scoped
     to the inputs actually exercised.
134. TSK-0078 binds the execution brief to the current request, workspace,
     baseline and exact actions. Material changes invalidate dependent work.
     Clear authorized work needs no repeated confirmation. Brief records
     and draft references confer no execution authority. Provider limits
     remain visible alongside observed consumption.
135. TSK-0079 preserves the provider's lifecycle decisions on long event
     payloads. Each registered event uses its supported interface. Both
     providers need native delivery, allow and deny observations, including
     unsupported output handling and reviewer permission boundaries.
     The Task tracks the real briefing and dispatch entry points and the
     separate capture and shared memory integration.
136. TSK-0080 compares the eleven W00–W07 prompts in the current workspace
     against the merged implementation, Task decisions and actual evidence.
     Correct reproduced mismatches in their current owners, distinguish
     observation from acceptance, and assign unresolved requirements to
     their receiving Task and the evidence still needed.
137. TSK-0081 adopts the shared document role design core
     `workspace-document-role-design` 4.0.0 on the owner's decision of
     2026-11-17. The Registry pins the tracked core by path and SHA-256.
     Every template role either conforms to one core role in H2, H3,
     requiredness and table columns, or declares why not. Roles move with
     their Registry profile, template, readers and current documents;
     terminal Tasks keep their recorded form.
138. TSK-0082 brings the shared agent memory to the 4.2.0 W08-MEMORY design
     on the owner's decisions of 2026-11-18. Each snapshot is charged the
     memory export size it holds, so retention fits the 1 GiB allocation.
     By the owner's later decision the shared memory is excluded from
     backups, its backup and restore code is removed, and its earlier
     backups are removed where locks allow. Records
     carry their baseline, kind, validity and supersession, and
     selective export and erase exist. Native cross-provider use is
     evidenced separately from fixtures.
139. TSK-0083 brings shared memory recall to the 4.2.0 W08-RETRIEVAL design.
     Search matches IDs, source paths, Korean text with or without spacing
     and non-adjacent terms only among admissible records, explains each
     hit, flags unresolved conflicts, marks bodies as data and abstains with
     an empty result. A synthetic evaluation measures recall, precision,
     stale hits, disclosures, abstention, latency and size against the
     earlier implementation on the same cases, and an index is added only on
     a measured gain. Recall after withdrawal or erase is evidenced for both
     providers separately from fixtures.
140. TSK-0084 brings session capture to the 4.2.0 W08-CAPTURE design on the
     owner's decisions of 2026-11-18: visible prompts with secrets redacted
     and event metadata, kept 90 days in a private directory outside Git and
     backups. Hooks only enqueue durably and never change their result; a
     detached cursor reconciliation recovers missed prompts without
     duplicates and reports each session as complete, partial or
     unavailable. Captured records never become memory, policy or approval.
     Native capture is evidenced for both providers separately from fixtures.
141. TSK-0085 brings scheduled session analysis to the 4.2.0 W08-ANALYSIS
     design on the owner's decisions of 2026-11-18: deterministic local
     rules, a daily 03:00 Asia/Seoul user timer with catch-up, one lease
     with fencing, one analysis per window, and candidates linked to their
     source events that change nothing until a separate approved Task. A
     real scheduled run, a duplicate run and a missed window are observed.
142. TSK-0086 applies the 4.2.0 SDLC-STRUCTURE design on the owner's
     2026-11-18 SDD-WOWNER decision: the policies people and agents share
     live in `docs/00.workspace/`, agent execution policy stays in
     `.agents/governance/`, and each common rule has one owner among the
     W/P/R/C/A/I/T layers, with approval meaning in one place. Every live
     reference, Registry path, CI route and generated surface follows the
     move; terminal Task bodies stay unchanged and their old links still
     resolve. Hookify rules and native bindings do not move.
143. TSK-0087 applies the 4.2.0 W09-ENV design on the owner's 2026-11-18
     decisions: work targets this server's own Docker daemon, and the
     repository needs no separate sandbox. Services start only by named
     profile or service with their dependency closure; an every-profile
     `up`, `start` or `create` is refused by both providers' hooks before
     it runs, while rendering every profile stays allowed. The host survey
     and the hook refusal are evidenced separately from configuration.
144. TSK-0088 prepares the owner's 2026-11-18 SDD-PATHS decision to adopt
     every proposed numbered docs subfolder: a bounded plan of each
     directory move with its digest and consumers, and a rehearsal in a
     disposable copy that names every reader, schema, route and link the
     final cutover must convert. No real path, identity or allocator
     changes before Q07-CUTOVER.
145. TSK-0089 applies the 4.2.0 W10-FORECAST design on the owner's
     2026-11-18 decisions: P30, P50 and P80 completion minutes are fixed
     before a task starts in a private local store, elapsed time by default.
     A changed estimate is a new revision, edits and deletions are refused,
     an outcome needs a pre-start forecast and is recorded once, and scoring
     reports coverage, pinball loss and sample size per quantile with
     cancelled tasks censored apart. A small sample is never reported as a
     calibrated guarantee, and at least one real task is forecast and
     observed.
146. TSK-0090 applies the 4.2.0 W10-PARALLEL design with shell workers, as
     the owner chose on 2026-11-18: a dispatcher runs dependent work units
     in separate worktrees, each holding fenced leases on its owned paths
     and shared resources. A late result after a lease was taken over, a
     change outside ownership and a failed upstream are refused or blocked,
     a cancel leaves no worker or worktree, and the integrator reruns the
     checks on the combined patches. Two independent units and one
     shared-resource unit run for real, and the gain is measured against
     one worker with setup and integration included.
147. TSK-0091 applies the 4.2.0 W10-REVIEW design with the owner's
     2026-11-19 decisions: review has three risk classes, a medium-risk
     code change gets one fresh-context primary review, a defect reachable
     from accepted input keeps its severity when only a specific input
     triggers it, and each review records its dispatch and return times and
     rounds. Fresh-context reviews of PRs 1105, 1108 and 1109 run after
     merge, and their findings are fixed or recorded.
148. TSK-0092 applies the 4.2.0 W10-OBSERVE design with the owner's
     2026-11-19 decisions: the scheduled-job results the daily runs leave
     are observed, the local Restic forget-prune groups snapshots by host
     and tags so its retention can remove anything, the owner-approved
     prune runs once with its before and after sizes recorded, and an
     on-demand observe command joins capture, analysis, forecast, dispatch
     and scheduled unit results by time window and names an owner for each
     failure, without copying log text or secrets.
149. TSK-0093 applies the 4.2.0 W10-INFRA design with the owner's
     2026-11-19 decisions: a read-only check expands a named HOME start
     to its `depends_on` closure, joins the services already running and
     refuses an empty start or one that leaves every HOME service running;
     LAB and service runs on the operating Docker daemon are never reported
     as sandbox results; and the Kubernetes context boundary is observed.
     The live LAB run stays runtime-only by the owner's choice.
150. TSK-0094 applies the 4.2.0 W09-CLEANUP design with the owner's
     2026-11-19 decision: the canonical commands and checks run in a clean
     worktree without the 4.2.0 package or staging content, the staging
     content is listed with its owner and kept while in use, and only the
     owner-approved one-off folder is deleted; the package itself goes in
     Q07-CUTOVER.
151. TSK-0095 applies the 4.2.0 W11-ACCEPT design: every prerequisite's
     criterion carries the owner's decision, runtime remainders are listed
     with their evidence kind, next check and the claim they limit, and the
     cutover is shown ready by a read-only allocation rehearsal.
152. TSK-0096 applies the owner's 2026-11-19 choice to run the numbered
     docs folder cutover now, ahead of Q07 and without resetting identities:
     every classification folder under `docs/` is numbered `NN.name`, the
     workspace takes its six classes with the workspace ADs and ADRs, the
     shared vocabulary and approval boundaries, every parser, schema, route
     and link reads the new paths, immutable history resolves through one
     route map, and product runtime rules move from the workspace quality
     policy to their product owners with unchanged meaning. It lifts
     criterion 144's wait for Q07 for the folder moves only; identity
     renumbering and allocator resets still wait for Q07.
153. TSK-0097 completes the 2026-11-19 follow-up the owner asked for: the
     open CodeQL alerts are triaged with evidence, the test modules that
     failed only outside the hash-locked venv pass inside it, ADR-0063 and
     criteria 144 and 152 carry the owner's acceptance, and the workspace
     gains `05.environment/onboarding.md` and
     `06.maintenance/harness-maintenance.md`, which takes over the workspace
     tool sections of RUN-0021 with unchanged commands and limits while
     RUN-0021 keeps product backup and restore.

154. TSK-0098 fixes the observed root, Git common directory, branch, HEAD
     and dirty state; reconciles every Docker finding with current source,
     consumers, existing verification and current PR state; and assigns each
     remaining change or observation to its owner and next stage. Completed
     matching implementation is excluded from rebuilding. Existing obligations
     and user decisions are preserved or explicitly routed to their successor;
     prompt receipt, merge, implementation, runtime verification and owner
     acceptance remain separate. Apply confirmed Q-01–Q-04 without reasking
     their basic choices, record the actually reviewed decision_revision,
     and ask only about a concrete additional conflict. Reuse matching P01
     implementation and evidence; do not replay it because the package changed.
     The matching package stays available through P17, without a second
     completion ledger or a per-task SHA approval gate.

155. TSK-0099 implements P01-CI-ROUTING 1.0.0 for this Docker workspace:
     changed documents and changed validators select their actual content,
     inbound and regression consumers, while shared schema/helper changes
     expand to their real consumers. A valid empty diff selects no checks;
     unknown paths, unreadable bases and selected missing, failed, erroneous
     or cancelled results never pass. Preserve complete event-specific diffs,
     candidate trust, staged-byte boundaries, the candidate-quality name and
     separate security lane. Share immutable parse/index/Git inputs within
     an invocation without caching stale working content or verdicts. Compare
     equivalent selected inputs before and after, reporting sample size,
     cold/warm, queue/setup/plan/check/aggregate boundaries. Existing completed
     work is reused; only P01 is delivered through reviewed local commits and
     its checked pull request, without executing P02 or later prompts.

156. TSK-0100 applies P02-LOCAL-FEEDBACK 1.1.0 to the current Docker
     workspace. Observe the installed hook chain and bounded same-input
     local timings before attributing latency; distinguish first process,
     prepared-cache warm runs, installation and normal push transport.
     Preserve narrow staged checks, message validation, inherited hooks and
     the main remote-ref guard. The diagnostic local-staged controller reads
     an isolated index/config snapshot, supports an unborn repository and
     reports valid empty input as not applicable; corrupt input and source
     index drift never reuse PASS. Every push record, including a final
     record without a newline, is inspected; malformed input fails closed.
     Keep mixed staged/unstaged bytes and settings untouched, propagate
     checker errors and clean owned temporary resources. Use existing
     regression consumers, no full QA at push, no automatic installation,
     cache deletion, global hook replacement or remote timing probes.
     Record normal authorized delivery separately from fixture evidence and
     leave owner acceptance explicit. No later prompt executes in this unit.

157. TSK-0101 applies P03-OWNERSHIP 1.1.0 to this Docker workspace.
     Classify all six workspace document classes and canonical agent/provider
     surfaces by subject, readers, authority and actual enforcement. Preserve
     correct workspace/product architecture separation and completed work.
     Common Repository Vocabulary belongs at `.agents/knowledge/glossary.md`;
     `docs/00.workspace/01.project/glossary.md` owns narrower local meanings.
     Preserve the adopted 43 Term IDs, meanings and contract 3.0.1, migrate
     valid agent terms once, and retire the former separate owner without
     redirects. Update actual registry, navigation, template and path consumers
     together; neither current glossary path is an obsolete relocation.
     Correct rule_owner prose to its existing canonical policy classes and
     route bootstrap order to its sole owner. Explicitly record the scoped
     replacement of ADR-0063's glossary placement, preserving its history and
     other decisions. Draft environment/maintenance promotion stays with P05;
     final numbering stays with P17. Verify applicable failure boundaries,
     review independently and deliver the checked P03 PR without running P04.
     Distinguish source, verification, delivery and pending owner acceptance.

158. TSK-0102 applies P04-TEMPLATES 1.1.0 and the supplied
     WORKSPACE-DOCUMENT-CORE1.0.0 to this Docker workspace. Connect the
     independent formal contract, all actual profile/kind/metadata mappings,
     common H2/H3 definition envelope and role payload to real readers and
     producers. Preserve the existing20 TemplateDefinition fields, core role
     content, table meanings and conditional payload. Native assets keep their
     syntax and required fields; common definitions never leak into native
     outputs or make canonical agent sources generated projections. Preserve
     existing strict numeric version parsing and add lower-component reset
     checks for document MAJOR/MINOR increases. Represent interface references
     through functional/quality requirements and map AC display IDs to stable
     semantic numbers without renumbering historical evidence. Keep lifecycle,
     implementation, verification and actual acceptance independent. Add the
     seven semantic relation kinds without inventing old link intent or
     imposing reciprocal links, full SHA pins or commit-time HTTP. Apply the
     envelope to current normative sources with explicit adapters; preserve
     past Task bodies and dated evidence for P05/P17 disposition. Verify real
     representative generation/consumption, required negatives, one justified
     related corpus check and independent review. Deliver checked source and
     results normally; do not execute P05 or final numbering/history work.

159. TSK-0103 applies P05-DOCS-SDLC1.1.0 to this Docker workspace. Classify
     current workspace, requirement, architecture, Spec, operation, reference,
     archive and template files with their real consumers and disposition.
     Keep draft authoring and review distinct from implementation permission:
     only the applicable direct authorization permits work, and a draft
     document never becomes an operation owner through its existence or a
     successful check. Add narrow workspace-environment and workspace-maintenance
     profiles on the existing common guide kind, preserving CORE1.0.0 and the
     current locked-venv and harness procedures. Admit only an active registered
     maintenance guide with the correct type, workspace scope and actual script
     use as a workspace runtime documentation owner; retain product Runbook
     admission and all existing path, provenance and script-use guards. Convert
     actual manifest, validator, template, navigation and reporting consumers
     together, then remove RUN-0021's superseded workspace ownership while
     preserving its product backup/restore and shared-memory backup exclusion.
     Correct universal reciprocal-link and document-set mandates at their
     current owners and clarify historical applicability without discarding
     accepted product decisions. Preserve incomplete obligations, failed evidence
     and owner acceptance with their existing Tasks, including criterion153;
     record scoped supersession and continuing owners rather than silently
     completing or deleting old work. Keep source, local/hosted verification,
     runtime observations and owner acceptance separate. Reuse completed Release
     role removal, directional relations and current readiness guards; add no
     per-task SHA, full-corpus, file-count or parallel-ledger completion gate.
     Prove relevant admission/refusal boundaries and current corpus consistency,
     review the protected logical change independently and deliver it normally.
     P06 and P17 do not execute in this unit.

160. TSK-0104 applies P06-INDEPENDENT-REVIEW1.1.0 in this Docker workspace.
     Classify review risk by actual consequence and authority, preserving
     protected-surface evidence and required specialist review without making
     every protected-path typo, evidence update or routine delivery high-risk.
     Keep one fresh nonimplementer review for the logical change and review
     only later semantic deltas; do not add dual-provider review to every task.
     Connect canonical roles, prompts, native routes and their real consumers
     to actual surface, enforcement and source-write observations. Use current
     result/severity meanings rather than inventing another schema or ledger.
     A writable-parent child or a role's read-only label cannot count as an
     enforced reviewer. Reuse valid Codex0.169.0 read-only-parent spawned
     reviewer evidence at its recorded scope; retain writable-parent failures
     and do not use historical not-required135 as a current exemption. Verify
     the missing current supported Claude route with a fresh actual reviewer,
     normal synthetic read and enforced denial on an owned dummy target;
     distinguish unavailable tools, tool-policy refusal and OS syscall denial.
     Restrict unneeded command, external-tool and hook exposure using installed
     supported controls while preserving existing account/model transport.
     No production credentials, sockets or operating service is a probe target.
     Use D07's finite first attempt and one corrected retry, current account
     and existing limits; unknown billing stays unknown. If environment is
     genuinely missing, implement the supported route and enforcement here,
     then bind only the remaining actual observation to P07 immediately after
     setup; known failed enforcement is not an observation deferral. Preserve
     old duties135/153 and source/native/owner acceptance as distinct records.
     Deliver necessary scoped tests, native evidence and independent boundary
     review normally; no whole-corpus count, per-task SHA approval or new
     parallel review runner is an automatic completion requirement. Do not
     execute P07, later native features or final P17 cutover.

161. TSK-0105 applies P07-ENVIRONMENT1.1.0 to the current Docker workspace.
     Preserve completed11 and P00–P06 where their actual conditions match.
     Identify actual tools, accounts, settings and the workspace/common-dir
     binding; reuse selected supported native routes without repeating valid
     provider observations. Integrate direct Compose/LAB and dispatcher starts
     with one atomic host/daemon admission boundary, actual product inventory,
     pending/live service union and conservative CPU, memory, disk and runtime
     reservations. Existing profile/dependency/companion selection and product
     limits remain their owners. Reject split requests that collectively start
     every product service. Record intent and identity before real work; close
     the spawn-before-record gap and distinguish PID reuse, unknown resources
     and live resources from stale leases. Cancellation, timeout and cleanup
     target only owned token-matching processes/containers/resources; expiration
     alone never releases live or uncertain reservations. Use existing runners,
     bounded isolated test data and explicit ownership, not a parallel runner,
     real secrets or production data. Prove changed failures with RED/GREEN
     concurrency, overlap, limit, interrupted-start and cleanup tests plus the
     required small actual selected-environment observation. A worktree or LAB
     on the operating daemon is not an OS sandbox. Record supported isolation
     mechanisms and remaining limits precisely, preserve failed surfaces and
     keep human acceptance separate. Maintain formal environment owner and
     actual consumers; deliver normal checks and independent boundary review.
     Keep the matching package through P17 and do not execute later prompts.

162. TSK-0106 applies P08-NATIVE-BRIEF1.2.0 to the current Docker workspace.
     Reuse the P07-selected Claude and Codex CLI routes and the accepted brief
     evidence. Read-only discovery stays ungated. Once a request is observed,
     refuse the first recognized workspace edit until a brief bound to the
     current request, workspace and revision exists; refuse changed requests,
     stale receipts and other workspaces. Show the user a notice for the first
     allowed edit of each bound revision without storing brief prose. Keep a
     bindable route for permission-restricted sessions. Observe one bounded
     native refusal-then-edit per supported provider; a pre-execution account
     refusal is recorded as blocked, never as a pass.

163. TSK-0107 applies P09-MEMORY1.2.0 to the current Docker workspace. Keep
     schema 3, CAS, search and the observed cross-provider round trip. Report
     each reviewed record's source state as current, changed, unavailable or
     content_expired; hold a record with a stored conflict against its
     current revision out of default reads; refuse a boolean revision and a
     non-finite number. Record an accepted analysis decision with its whole
     promotion request in one transaction, write it once as an unreviewed
     memory candidate through the memory CLI with a stable key, never copy
     captured text, skip a changed review and never revive an erased record.

164. TSK-0108 applies P10-SESSIONS1.2.0 to the current Docker workspace.
     Redact each selected prompt and visible final response whole before a
     16 KiB UTF-8 cut and again after it; keep no digest of unredacted text;
     clear text 30 days and delete metadata 90 days after the event. Read
     analysis input by a never-reused ingest sequence committed with the
     candidates, so a same-second or late event counts once; accumulate
     source events; report the unread backlog; expire candidates at 90/30
     days; name and bind the timer to the primary checkout and its store.

165. TSK-0109 applies P11-FORECAST1.2.0 to the current Docker workspace.
     Define P30/P50/P80 as completion probabilities, not progress; require
     assumptions and a reference class; store the count of comparable tasks
     completed before each revision and label fewer than 20 an uncalibrated
     prior; store the revision an outcome is scored against; censor
     blocked work with failed and cancelled; count open forecasts; group
     scores by task type and time basis and never label a mixed selection
     calibrated; keep forecast error out of every gate.

166. TSK-0110 applies P12-PARALLEL1.2.0 to the current Docker workspace.
     Let a plan unit name a Claude or Codex provider with a model, prompt and
     USD cap; check the bound brief for every owned path right before spawn;
     run the installed CLI's non-interactive argv in the existing sandbox
     with only the network, its binary, its credential file and a private
     HOME added; record the session, cost and error; and run two real
     independent workers whose execution overlaps and whose results
     integrate.

167. TSK-0111 applies P13-OBSERVABILITY1.2.0 to the current Docker
     workspace. Let the observe report count a unit refused before it started
     as blocked, show dispatch run and start-wait seconds and each provider's
     CLI cost estimate apart from billed cost, count the analysis unit's runs
     under its earlier name, and show the candidate chain from source events
     to an observed effect with unobserved effects apart; link an accepted
     candidate to its Task and check and record its effect with a sample;
     expire dispatch worker text at 30 days and run folders at 90; and record
     the real daily backup results in TSK-0092 without closing criterion148.

168. TSK-0112 applies P14-DOCKER1.2.0 to the current Docker workspace.
     Declare each HOME job with the `hy-home.role: job` label on the job
     templates and k6; make the HOME selector, the operating Compose start
     and the common-controls check read that label instead of
     `restart: "no"`; list the selected jobs in the selection report; keep
     every awaited `service_completed_successfully` dependency a job and
     every job `restart: "no"`; and start no service.

169. TSK-0113 applies P15-CLEANUP1.2.0 to the current Docker workspace.
     State the lifecycle of one-off work artifacts in ENVIRONMENT-CONSTRAINTS
     and the harness maintenance guide; classify every item under
     `_workspace/` by its current consumer; remove only what this program
     owns and nothing reads; keep the 1.2.0 input package until P17; and
     confirm no tracked file depends on the package.

170. TSK-0114 applies P16-ACCEPT1.2.0 to the current Docker workspace.
     Separate design, code, regression, real environment and owner
     acceptance for criteria 154 to 169 and the earlier open criteria 138,
     148 and 153; record the owner's acceptance only where the owner gave
     it; list every open required boundary that keeps the cutover not ready;
     and prepare P17's managed remote refs and worktrees.

171. TSK-0115 applies D01 lifecycle v8 to the current Docker workspace.
     Freeze the local and remote `main` identity; recount the root Compose
     definitions, services, jobs and running set without printing values;
     census every Spec, Plan and Task status; reuse accepted inventory and
     trace work; and route each open item, with its precondition, to one
     next owner and prompt.

172. TSK-0116 applies D07 lifecycle v8 to the current Docker workspace.
     Reuse the accepted 2026-11-25 OpenBao window and restore; check the env
     structure, SMTP single source and secret catalog without values; remove
     from source the renderer read grants and Agent templates whose consumers
     are LAB-only, with their digest pins and tests; and record the owner
     window order and the AI-011/INFRA-008 rotation procedure.

173. TSK-0117 applies D02 lifecycle v8 to the current Docker workspace.
     Census every Traefik HTTP router and Host and probe each from server A
     through 192.168.0.13 with the public CA and no credentials; record
     listeners and negative cases; make GDE-0079 name every router outside
     the SSO chain with a regression that fails on drift; and record the
     B-side checks and open host items with their owner.

174. TSK-0118 applies D06 lifecycle v8 to the current Docker workspace.
     Add `n8n-sandbox` to the HOME selection so the sandbox API and runner
     are HOME services and the certs job stays one-shot; update the runner's
     privileged exception; verify the selector plan and the running
     boundaries; and record the D06 items left open.

175. TSK-0118 runs the D06 runtime checks the owner approved: local Ollama
     use from the n8n worker and the server A Hermes process (D06-T01), the
     n8n Code Runner boundary (D06-T03), the Assistant sandbox boundary from
     inner containers with cleanup (D06-T04), and a review of the Wiki
     preparation and tool comparison preconditions (D06-T05/T06), naming
     every step left to the owner.

176. TSK-0119 runs the reproducibility experiment criterion 70 deferred, on
     data the owner holds: this repository's `docs/` documents at one commit.
     Each title queries for its own document, the title line and shared
     template lines are removed from the index, and documents are split by
     the commit that first added them (earlier share tunes, later share
     reports). BM25, dense retrieval through Qdrant with the local embedding
     model, and their reciprocal rank fusion are compared and logged to
     MLflow; the throwaway collection is deleted and the result is read as a
     structural proxy, not human relevance.

177. TSK-0120 records the D03 data-store census (DEV/MNG separation, Valkey
     consumers, S3 and Qdrant endpoints, storage placement, store set) and
     gives OAuth2 Proxy and Airflow their own mng-valkey roles limited to their
     key prefix, DB 0 and the commands their clients send, with the shared
     default user kept only for administration and rollback. Isolated tests
     show normal use, redelivery and refusals; the HOME switch shows SSO
     login, logout and session TTL for OAuth2 Proxy and broker send, consume
     and recovery for Airflow.

178. TSK-0121 shows the Opsflow manifest workload works on Airflow 3.4.0: the
     DB publication guard accepts the base image's default trust store and
     still refuses any other libpq or TLS override, and the isolated native
     rehearsal on the running image passes publication, Celery retry, replay
     without a second publication, empty restore and the storage permission
     matrix. A HOME run with a new synthetic input confirms it live.

179. TSK-0122 shows the Opsflow notifier node, rebuilt with nodemailer
     10.6.0, loads and sends one synthetic claim to Mailpit on the live n8n
     2.46.6 worker, refuses a credential for another host and cancels a lease
     too short to finish, and that the Hermes gateway, attester timer and
     dashboard run with the accepted plugin; the isolated notifier rehearsal
     on the current image follows the D09 candidate build.

180. TSK-0123 shows that after the Ollama 0.40.18 and sandbox 1.16.0 updates
     a container consumer still gets a local model answer, HOME Ollama keeps
     its no-cloud setting and the Hermes local profile its loopback-only
     target, and the 1.16.0 sandbox image reaches only the internet on the
     egress network and nothing on the no-egress network, with no probe
     container left.

181. TSK-0124 returns the private environment and registry structure to
     MATCH after the D03 and Terrakube key changes, using only the registered
     value-preserving scripts and owner steps, keeps the SMTP single source,
     and shows OpenBao 2.7.3 unsealed with a healthy Agent.
182. TSK-0125 lets a Task made from the current Task template record its
     lifecycle and reach `completed`, with the template, role design and
     Registry agreeing, gives the SPEC-0212 Tasks whose criteria are accepted
     or still executing the status their evidence supports, and removes the
     retired overlay input from the connection model.
183. TSK-0126 removes only the cleanup targets the owner approved by exact
     identifier, after checking each one's consumers and backing up the one
     row that carried data, keeps the data-bearing volumes, and hands every
     remaining target to its owner.
184. TSK-0127 makes the HOME client that embeds with Ollama and writes to
     Qdrant follow the Qdrant Ollama embedding contract: `/api/embed`, the
     model's query and document prompts, `truncate: false`, and a collection
     sized for the model with Cosine distance, and documents that contract
     and its only consumer.
185. TSK-0128 records, for D12 of the v9 prompts, one HOME Airflow to n8n
     business run attempt, the isolated restores of the HOME backup
     population that had no independent restore evidence, the current
     OpenBao audit reopening and backup observations, and every step that
     stays NOT_RUN or blocked with its exact condition and owner.
186. TSK-0129 gives blog-data on server B a Basic-auth, source-limited Qdrant
     route that reaches only the `vault-notes` collection, its index and point
     paths, turns on Qdrant JWT RBAC for a collection read token, wires the
     generated htpasswd secret and catalog rows, and documents the owner
     provisioning and checks; Ollama reuses the existing server-B account.

##### Evidence Requirements

- Each criterion is evidenced by rows in the Task under `tasks/` that owns it; a row records the observation, the check run and its actual result, and unknown execution or approval evidence stays unknown.
- Local source, document and registry checks are run by the Task owner; a local source PASS never substitutes for remote, runtime or approval evidence.
- The frontmatter owner (`@buenhyden`) judges each criterion and records the decision in the Task's Criterion Acceptance table; that decision remains separate from independent implementation review.

#### References

##### Normative and Evidence

- [Master workspace reconciliation](01.tasks/tsk-0053-master-workspace-reconciliation.md)
- [v14.7 W00 intake](01.tasks/tsk-0059-w00-v14-7-intake.md)
- [v14.7 W01 governance](01.tasks/tsk-0060-w01-v14-7-governance.md)
- [Existing supply-chain evidence owner](01.tasks/tsk-0052-supply-chain-evidence.md)

- [Workspace inventory Task](01.tasks/tsk-0040-workspace-inventory.md)
- [Service connection contracts Task](01.tasks/tsk-0041-service-connection-contracts.md)
- [Models, runners and Wiki preparation Task](01.tasks/tsk-0042-models-runners-wiki.md)
- [Opsflow data path Task](01.tasks/tsk-0043-opsflow-data-path.md)
- [Opsflow notifier recovery Task](01.tasks/tsk-0044-opsflow-notifier-recovery.md)
- [Secret structure and OpenBao contract Task](01.tasks/tsk-0045-secret-structure-openbao.md)
- [Exporter and observability contracts Task](01.tasks/tsk-0046-exporter-observability.md)
- [Image, supply-chain and Storybook compatibility Task](01.tasks/tsk-0047-image-supply-chain-storybook.md)
- [Role, resource and retirement Task](01.tasks/tsk-0048-role-resource-retirement.md)
- [Documentation, governance, QA and CI Task](01.tasks/tsk-0049-document-governance-qa-ci.md)
- [Hermes provenance, trust and export Task](01.tasks/tsk-0050-hermes-provenance-trust-export.md)
- [Opsflow first HOME installation Task](01.tasks/tsk-0051-opsflow-home-installation.md)

- [Plan](plan.md)
- [R10 reconciliation Task](01.tasks/tsk-0007-r10-reconciliation.md)
- [Infrastructure audit execution Task](01.tasks/tsk-0008-infra-audit-execution.md)
- [Historical link classification Task](01.tasks/tsk-0010-historical-link-classification.md)
- [SMTP01 request contract Task](01.tasks/tsk-0005-smtp01-request-contract.md)
- [Current coordination audit Task](01.tasks/tsk-0006-current-coordination-audit.md)
- [Completed P00 Task](01.tasks/tsk-0003-active-contract-and-exclusions.md)

- [Integration owner](../0204-service-integration-security-and-operations/spec.md)
- [Request precedence owner](../../../.agents/governance/bootstrap.md#authority-and-precedence)
- [Home host requirement](../../01.requirements/0027-home-development-host.md)
- [Home host architecture](../../02.architecture/01.descriptions/0031-home-development-host.md)

##### Historical and Navigation

The following completed Tasks are historical records and non-authoritative history.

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
