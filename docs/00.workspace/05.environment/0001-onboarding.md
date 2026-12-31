---
title: "Environment Onboarding"
version: "3.0.10"
type: "governance/workspace-environment-spec"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
artifact_id: "WS-ENV-0001"
created: "2026-11-19"
---

# Environment Onboarding

## Purpose and Scope

What a contributor prepares once to work in this workspace, and the first
checks that show the environment is ready. The setup steps themselves stay with
their owners: the [repository README](../../../README.md) for the Docker host,
`.env` and secret layout, the [scripts README](../../../scripts/README.md) for the
validation toolchain, and the [tests README](../../../tests/README.md) for test
runs. This guide connects them and names the boundaries between environments.

## 지원 OS 및 툴체인 매트릭스

### Prerequisites

Included: a local development checkout on Linux with Git, Docker Engine and
the Docker Compose CLI plugin, Python 3 and Bash. Excluded: the operating host's services,
real secret values, provider accounts and hosted CI, whose results a local run
never stands in for.

This active `ws-environment-spec` guide owns the local setup reading route. It
is not a runtime authority for harness mutations. Document adoption, a local
check and a link to a command do not authorize that command or accept a feature;
[approval boundaries](../04.quality/0001-approval-boundaries.md) remain applicable.

### Supported environment

| Need | Source of truth |
| --- | --- |
| Git, Docker Engine, the Docker Compose CLI plugin, a local `.env` from `.env.example`, required files under `secrets/` | [Repository README prerequisites](../../../README.md#prerequisites) |
| Python and Node.js versions | `.python-version` (uv) and `.nvmrc` (nvm). A test compares both with `.github/workflows/ci-quality.yml` |
| Python validation dependencies | `scripts/requirements.txt`, installed from the hash lock `scripts/requirements-controller.lock` |
| Opt-in integration tests | `tests/requirements-integration.txt` and a Docker daemon |

### Python environment

Install the hash lock into its own venv and put that venv's `bin` first on
`PATH` before running scripts or tests. Distribution Python packages can be
older: with `jsonschema` 4.10 there is no `referencing`, and the secret
catalog, SMTP generator, root resource, wiki preparation and metadata sync tests
fail on import or on a nested `python3` call, because some scripts call the
`python3` on `PATH`.

```bash
python3 -m venv .venv
.venv/bin/pip install --require-hashes -r scripts/requirements-controller.lock
export PATH="$PWD/.venv/bin:$PATH"
```

`.venv/` is ignored by Git. Never install into the system interpreter to make a
check pass.

`run-ci-gate.py` needs more than this venv. It refuses an interpreter whose
version differs from `python-version` in `.github/workflows/ci-quality.yml`, and
the `uv` standalone build, which lacks memfd sealing. Take the build the hosted
runner uses: the `linux-<Ubuntu version>-x64` archive of that Python version in
the [actions/python-versions releases](https://github.com/actions/python-versions/releases).
Compare its SHA-256 with the digest the release lists, and unpack it outside the
repository. Its binary looks for `libpython` under
`/opt/hostedtoolcache/Python/<version>/x64/lib`, so set the runpath of the
unpacked binary and library to their own `lib` folder with `patchelf
--set-rpath`. Then create a venv from it, install the same hash lock and put its
`bin` first on `PATH`. The `changed` profile runs nothing and exits 0 when the
branch has no change against `origin/main`; that is not a pass.

### First checks

Install the Git hooks and the push guard first; they are not part of a clone
([local setup](../../../CONTRIBUTING.md#local-setup-and-verification)).

Run these from the repository root after the setup above. None of them changes
a running service.

```bash
bash scripts/validation/validate-docker-compose.sh --preflight
python3 scripts/validation/run-ci-gate.py --profile changed --explain
PYTHONPATH=. python3 -m unittest tests.lib.test_surface_ownership
```

The preflight checks `.env`, required secret and certificate files, key
directories and external networks without creating them. The gate explain
lists what a change would run without running it. A local result is local
evidence only; the pull request's hosted checks own candidate acceptance.

## AI Agent 샌드박스 및 권한 경계

### Environment boundaries

- A worktree, the HOME operating checkout and a LAB topology are different
  environments; a result in one is not evidence for another.
- The local agent tooling is maintained through [harness maintenance](../06.maintenance/0001-harness-maintenance.md):
  [shared memory](../06.maintenance/0003-shared-memory.md),
  [session observability](../06.maintenance/0002-session-observability.md) and
  [task execution](../06.maintenance/0004-task-execution.md).
- Secret values are never copied into a checkout, a log or evidence; only
  paths and IDs are recorded.
- A branch or worktree separates source state only; it is not a sandbox and
  supplies no filesystem, network or Docker isolation.
- Runtime readiness is proven only by an actual run. The local-isolated
  readiness lanes start an exact service set on synthetic input and tear down
  only what they created
  ([validation routing](../04.quality/0004-validation-routing.md#observed-cost-and-readiness-lanes));
  never start the full stack to obtain readiness evidence. A runtime that was
  not observed is reported as not observed, never as ready.

### Independent review environment

Use the [review risk standard](../04.quality/0002-quality-standards.md#11-review-risk)
and [review procedure](../../../.agents/governance/workflows.md#review-risk)
for selection and result reuse. The native syntax is in the authored
[Codex adapter](../../../.codex/provider.md),
[Claude adapter](../../../.claude/provider.md) and
[Antigravity adapter](../../../.agents/providers/antigravity/provider.md); a generated role name is not
an effective execution boundary.

Prepare only the selected tracked source, actual diff, governing requirements
and relevant checks in an owned disposable source snapshot. Keep dummy
permission targets and writable result scratch separate. Exclude real secret
files, credentials, personal transcripts, Docker sockets and production
endpoints. Snapshot/worktree separation alone supplies no filesystem or
network enforcement. Existing account authentication and model transport are
separate from permissions for review tools to contact arbitrary services.

Check the installed version, effective parent controls, offered tools, MCP
connections and hook sources before the missing observation. Use synthetic
normal-read, refused source-write and outside-read targets; never probe a real
sensitive file. An absent Write tool, an attempted call refused by native
permission rules, and an OS read-only error are different witnesses. Record
which was observed, the unchanged target and the actual fresh-context review.
A fallback route does not repair an earlier failed Desktop route. A fresh
direct CLI context can itself perform independent review; the routine route
need not offer a spawning tool. Keep an instrumented writer-catalog denial
control separate from a routine catalog that offers neither Write nor Agent,
and do not transfer an attempted-call witness between those configurations.

Use the current accounts, selected models and existing limits. A bounded
representative case has at most 600s and two actual workers, with providers
observed sequentially. Apply a supported stricter turn/cost limit when it is
verified; a time limit is not a billing guarantee, and unavailable billing or
usage is recorded as null with its reason. Reuse valid same-condition proof;
a failed attempt is followed only by a correction-specific check within the
recorded budget. Do not launch model probes on every CI or Git event.

If an effective environment is missing, record the implemented route, the
missing prerequisite and the exact remaining observation for environment
setup. A known allowed source write remains a failure, not merely an
unobserved result. Retain the bounded verdict and permission events in the
current Task, then remove owned snapshots, dummy targets and temporary
outputs. Preserve persistent tests and other active work; do not retain raw
review-session streams or create another approval ledger.

## 러너(Runner) 및 시크릿 경계

### Managed execution and shared resource admission

The registered Compose/LAB and dispatcher entrypoints share the private
host admission implemented by `scripts/lib/ops/environment_admission.py`.
The [task execution guide](../06.maintenance/0004-task-execution.md#managed-execution-recovery)
owns its operation and recovery. Product profile/companion rules and LAB
resource policy remain in their existing product owners; setup neither
changes the operating configuration nor grants a start permission.

Resolve workspace identity from the real Git common directory and primary
checkout, preserving intentional linked-worktree sharing. Host admission is
separate: a stable private user-owned state location under
`~/.hy-home-execution/` binds to the actual machine. Daemon identity
scopes container/service observations; CPU, memory and disk reservations share
the host namespace across independent clones using these entrypoints. A caller's
plan directory, `--state-dir` or checkout name cannot choose another production
admission store. This user/host boundary is not a system-wide Docker access ACL
and does not claim control of unmanaged actors or another user's allocation.

Before work, record an owned token and pending reservation atomically with
service selection and existing live/external usage. The whole-product service
denominator is the actual current root inventory, never the selected slice.
Use dependency closure for service starts; shared networks, volumes and ports
are footprint/collision constraints, not reasons to start every member.
Pending service sets contribute to the union, and independent reservations
sum conservatively unless shared-instance accounting is actually established.

Use the operator's configured CPU/memory ceilings, existing host reserve and
external workload allowance. Disk admission uses the declared per-run estimate
and observed filesystem capacity with the product policy's ten-percent reserve;
missing data refuses a start. A reservation is not a disk quota. Native scratch
and container storage need their declared bounds and post-run observation;
free-space checks alone do not prove per-process filesystem isolation. Root operating
startup has no per-service lifetime disk estimate, so its bounded intent
conservatively reserves all admissible disk and may serialize starts. Only a
verified complete live snapshot permits the accounting handoff; it supplies no
serving-lifetime disk quota.

For supported plain shell workers, a token-named systemd user control group
supplies CPU/memory/runtime limits and group cancellation, while an allowlisted
Bubblewrap filesystem/network boundary excludes operating home data, Docker
sockets and arbitrary network access. A gated child must record its stable
PID/start-time/boot identity before controller release; a vanished controller
cannot release it into real work. Missing required control support refuses the
bounded execution rather than falling back to an unrestricted child. The
representative profile is at most two actual workers, 1 CPU / 512 MiB memory and
256 MiB scratch reservation each, at most 600s and any stricter plan timeout.
This shell profile is not a provider model call or an authentication transport
profile.

The installed Linux tools and the read-only Codex and Claude review routes are
reusable
at their recorded scopes. Native review tool removal, native permission denial,
OS write denial, a process cgroup and a Docker LAB on the operating daemon prove
different boundaries. A LAB/worktree does not become a whole-process sandbox
by its name; current accounts do not authorize copying operating secrets into
one. Root Compose remains an operating/recreation path. Its successful start
hands accounting to a verified complete live snapshot; uncertain partial state
retains its reservation and requires recovery rather than automatic teardown.

Interrupted, expired and failed records remain charged while their resources
are live or absence is unknown. Cleanup requires matching token and stable
process/container ownership; neither bare PID/PGID, project prefix nor a ledger
mtime authorizes deletion. Keep source, runtime readiness, observed permission
results and actual human acceptance separate. Environment adoption never
converts a prior failed Desktop/writable-parent surface into a successful one.

## 미지원·미관측 경계

### Provider sessions and host capability

Each provider runs under its owner's current subscription session; the
repository stores no provider credential, and an authenticated session is not
a permission for review tools. Detect what the actual host and installed
provider offer before relying on it, and record only what was observed.

| Provider | Current state |
| --- | --- |
| Claude | Authored [Claude adapter](../../../.claude/provider.md); its read-only review route is observed at its recorded scope |
| Codex | Authored [Codex adapter](../../../.codex/provider.md) and configuration stay in place; new native observations are deferred while its subscription is ended (since 2026-12-13) |
| Antigravity | Authored [Antigravity adapter](../../../.agents/providers/antigravity/provider.md); provider id `antigravity`, installed here as `agy` (1.6.1 on 2026-12-22) with user state under `~/.gemini/antigravity`; it is neither Gemini CLI nor a Gemini model. Hook execution, session capture and role discovery were observed (see the [capability matrix](../../../.agents/governance/provider-capability-matrix.md)); every other behaviour stays not observed until a bounded observation records it |

Reuse the Codex and Claude boundaries already observed at their recorded
scopes instead of rebuilding them; observe only the environment a provider
adds. Host capability is detected on the machine itself: the bounded shell
worker requires `/usr/bin/systemd-run --user` control groups and
`/usr/bin/bwrap`, and refuses to run when either is missing
([task execution](../06.maintenance/0004-task-execution.md)).

### Verification

#### Provenance

Written on 2026-11-19 by a retired Spec task from the repository, scripts and
tests READMEs on `main`. On that day nine test modules failed under
the system `python3` for lack of `referencing` and passed with the hash-locked
venv first on `PATH`.

The original observations above remain dated to their actual inputs. The
current guide, not a Task, owns this procedure. This guide executes no maintenance
command and does not complete any outstanding runtime or owner acceptance.

#### Refresh Triggers

- A prerequisite, lock file or first-check command changes in its owner README.
- A new environment class is added.

## Related Documents

- [Harness maintenance](../06.maintenance/0001-harness-maintenance.md)
- [Shared memory maintenance](../06.maintenance/0003-shared-memory.md)
- [Task execution maintenance](../06.maintenance/0004-task-execution.md)
- [Managed execution and parallel dispatch architecture](../02.architecture/01.descriptions/0005-managed-execution-and-parallel-dispatch.md)
- [Infrastructure, Compose and supply-chain architecture](../02.architecture/01.descriptions/0006-infrastructure-compose-and-supply-chain.md)
- [Implemented Docker platform architecture](../02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md)
- [Repository README](../../../README.md)
- [Scripts README](../../../scripts/README.md)
- [Tests README](../../../tests/README.md)
