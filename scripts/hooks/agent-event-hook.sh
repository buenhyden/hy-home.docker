#!/usr/bin/env bash
# agent-event-hook.sh - provider-neutral event hook dispatcher.
set -euo pipefail

EVENT="${1:-}"
NATIVE_EVENT="$EVENT"
HOOK_PAYLOAD_MODULE="$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/../lib/hooks/tool_payload.py"
# C02A: read at most one byte past the decoder's 1 MiB limit, so an oversized
# payload is refused by the decoder instead of being buffered without bound.
INPUT="$(head -c 1048577 || true)"
# Without a provider variable the checkout is the one holding this script,
# never the hook process's working directory, which no provider documents.
PROJECT_DIR="${CODEX_PROJECT_DIR:-${CLAUDE_PROJECT_DIR:-$(cd -- "$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/../.." && pwd -P)}}"

cd "$PROJECT_DIR"

# Antigravity sends its own camelCase payload. The adapter maps it to the shared
# envelope here; an invalid or Gemini CLI form yields empty input, which the
# shared PreToolUse parser refuses.
if [[ "${HY_HOME_HOOK_PROVIDER:-}" == "antigravity" ]]; then
  NATIVE_INPUT="$INPUT"
  INPUT="$(python3 -m scripts.lib.hooks.antigravity_hook envelope "$NATIVE_EVENT" <<<"$NATIVE_INPUT" 2>/dev/null || true)"
  if [[ "$NATIVE_EVENT" == "PreInvocation" ]]; then
    EVENT=""
  fi
fi

if [[ -z "$EVENT" ]]; then
  EVENT="$(
    python3 - 3<<<"$INPUT" <<'PY'
import json

try:
    with open(3, encoding="utf-8") as stream:
        data = json.load(stream)
except ValueError:
    data = {}

print(data.get("hook_event_name", "") if isinstance(data, dict) else "")
PY
  )"
fi

session_start() {
  python3 - "$PROJECT_DIR" "$HOOK_PAYLOAD_MODULE" 3<<<"$INPUT" <<'PY'
import json
import pathlib
import subprocess
import sys

project = pathlib.Path(sys.argv[1])
try:
    with open(3, encoding="utf-8") as stream:
        payload = json.load(stream)
except ValueError:
    payload = {}
source = payload.get("source", "") if isinstance(payload, dict) else ""
source = source if isinstance(source, str) else ""
try:
    sys.path.insert(0, str(pathlib.Path(sys.argv[2]).resolve().parents[3]))
    import scripts.lib.hooks.folder_guides as folder_guides

    folder_guides.reset(payload.get("session_id") if isinstance(payload, dict) else None)
except Exception:
    pass

def run(command, fallback="unknown", timeout=3):
    try:
        result = subprocess.run(
            command,
            cwd=project,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except Exception:
        return fallback
    text = result.stdout.strip()
    return text if result.returncode == 0 and text else fallback

branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
changed = run(["git", "status", "--short"], fallback="")
changed_count = len([line for line in changed.splitlines() if line.strip()]) if changed else 0
last_commit = run(["git", "log", "-1", "--format=%h %s"])
infra_dir = project / "infra"
infra_entries = ", ".join(sorted(path.name for path in infra_dir.iterdir())) if infra_dir.is_dir() else "none"

message = f"""hy-home.docker project context

Git status:
- Branch: `{branch}`
- Changed files: `{changed_count}`
- Last commit: `{last_commit}`

Infra layer:
{infra_entries}

Key rules:
- Enter through root `AGENTS.md` or `CLAUDE.md` and the bootstrap policy in `.agents/governance/bootstrap.md`.
- Treat Graphify as advisory when `scripts/knowledge/report-graphify-health.sh` reports contamination.
- Run the relevant focused checks at the planned delivery boundary.
"""

if source != "startup":
    message += (
        "\nRe-read the active Stage 03 Task and the latest trusted request before "
        "continuing work carried over from an earlier context. Reconcile the "
        "repository, worktree, branch, HEAD and relevant digests, applicable request "
        "identity and revision, authorized operation, target, scope and conditions, "
        "any withdrawal or cancellation, and the exclusive writer and partial-result "
        "state. If authority is unavailable, stale or mismatched, stop dependent work "
        "and additional spending. Preserve tracked, staged, and untracked state and "
        "keep unrelated work visible.\n"
    )
    if source in {"compact", "resume"} and isinstance(payload, dict):
        from scripts.lib.hooks.request_brief import invalidate_request

        invalidate_request(project, payload)
        message += (
            "\nReconcile any registered execution brief before the next covered "
            "edit or delegated write. Read the current binding with "
            "`python3 -m scripts.lib.hooks.request_brief status SESSION`.\n"
        )

# One line when a report to the template is due; a failure or a missing script
# leaves the fallback, so it never stops a session.
feedback = project / ".agents/skills/template-feedback/scripts/template-feedback.py"
if due := run([sys.executable, "-IB", str(feedback), "notice"], fallback="", timeout=5):
    message += "\n" + due + "\n"

try:
    if source in folder_guides.RESTART_SOURCES:
        message += "\n" + folder_guides.restart_message(project) + "\n"
except Exception:
    pass

# Both providers add `additionalContext` to the model's context; `systemMessage`
# is only shown to the user.
print(json.dumps({"hookSpecificOutput": {
    "hookEventName": "SessionStart",
    "additionalContext": message.strip(),
}}))
PY
}

pre_tool_use() {
  if python3 - "$PROJECT_DIR" "$HOOK_PAYLOAD_MODULE" 3<<<"$INPUT" <<'PY'
import json
import os
import pathlib
import re
import sys

project = pathlib.Path(sys.argv[1])
raw = open(3, encoding="utf-8").read().removesuffix("\n")

def deny_policy_failure(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))
    raise SystemExit(0)

try:
    sys.path.insert(0, str(pathlib.Path(sys.argv[2]).resolve().parents[3]))
    from scripts.lib.hooks.tool_payload import (
        PayloadError,
        decode_payload,
        edit_targets,
        mcp_targets,
    )
except Exception:
    deny_policy_failure("PreToolUse input is invalid; policy evaluation could not run.")

try:
    data = decode_payload(raw)
    edits = edit_targets(project, data)
    named_paths, named_globs = mcp_targets(project, data)
except PayloadError as error:
    deny_policy_failure(str(error))
except Exception:
    deny_policy_failure("PreToolUse input is invalid; policy evaluation could not run.")

if not isinstance(data, dict):
    deny_policy_failure("PreToolUse input is invalid; policy evaluation could not run.")

tool_name = str(data.get("tool_name") or "")
tool_input = data.get("tool_input", {})
if not isinstance(tool_input, dict):
    tool_input = {}

paths = list(dict.fromkeys(path for path, _ in edits))

# C02: every recognized edit is checked; guard_edits refuses a workspace edit
# whose session id is missing or whose request was never observed.
if paths:
    try:
        from scripts.lib.hooks.request_brief import guard_edits

        reason = guard_edits(project, data, tuple(paths))
    except Exception:
        deny_policy_failure("Request brief check could not run for the observed edit.")
    if reason:
        deny_policy_failure(reason)

system_messages = []
additional_context = []
# P08: the first allowed edit of each bound brief revision is shown to the
# user; both providers surface a top-level systemMessage in their UI.
user_notices = []
if paths and data.get("session_id"):
    try:
        from scripts.lib.hooks.request_brief import first_edit_notice

        notice = first_edit_notice(project, data)
        if notice:
            user_notices.append(notice)
    except Exception:
        pass

graph_tools = {"Bash", "Glob", "Grep", "Read", "LS"}
def first_graph_notice():
    try:
        from scripts.lib.hooks.folder_guides import once, session_key

        return once(session_key(data), "graphify")
    except Exception:
        return True


if (
    (project / "graphify-out" / "graph.json").is_file()
    and (not tool_name or tool_name in graph_tools)
    and first_graph_notice()
):
    additional_context.append(
        "graphify: Knowledge graph exists. For a codebase question, run `graphify query` first and "
        "read graphify-out/GRAPH_REPORT.md only for a broad architecture review; "
        "when report health is advisory for any reason, including ignored volumes, "
        "gitlink/submodule content, generated/minified artifacts, meaningless god nodes, "
        "or unrelated cross-root inferred edges, corroborate against tracked source files, "
        ".agents/governance, and stage docs."
    )

edit_tools = {
    "Write", "Edit", "MultiEdit", "NotebookEdit", "apply_patch", "ApplyPatch", "exec",
}
if not tool_name or tool_name in edit_tools:
    def service_marker_for(short_path: str) -> bool:
        target = (project / short_path).resolve()
        directory = target.parent if target.name == "README.md" else target
        marker_names = {
            "compose.yml",
            "compose.yaml",
            "docker-compose.yml",
            "docker-compose.yaml",
            "Dockerfile",
        }
        try:
            return any((directory / name).exists() for name in marker_names)
        except Exception:
            return False

    for path in paths:
        short_path = path
        project_prefix = str(project) + "/"
        if short_path.startswith(project_prefix):
            short_path = short_path[len(project_prefix):]
        if re.search(r"docker-compose.*\.ya?ml$", short_path):
            system_messages.append(
                "Docker Compose file edit detected.\n\n"
                f"Path: `{short_path}`\n\n"
                "Run the relevant checks once for the PR candidate."
            )
            break
    for path in paths:
        short_path = path
        project_prefix = str(project) + "/"
        if short_path.startswith(project_prefix):
            short_path = short_path[len(project_prefix):]
        short_path = short_path.removeprefix("./")
        if short_path.startswith(".agents/"):
            system_messages.append(
                "Canonical agent governance edit detected.\n\n"
                f"Path: `{short_path}`\n\n"
                "Load shared policy from `.agents/governance/`, role intent from `.agents/roles/`, "
                "and callable procedures from `.agents/skills/`. Preserve canonical sources; "
                "regenerate only registered native provider outputs. "
                "Run the relevant checks once for the PR candidate."
            )
            break
    # C02A: a Stage document edit is covered once, by the
    # enforce-docs-templates and warn-stage-doc-edit rule messages below.
    for path in paths:
        short_path = path
        project_prefix = str(project) + "/"
        if short_path.startswith(project_prefix):
            short_path = short_path[len(project_prefix):]
        short_path = short_path.removeprefix("./")
        if short_path.endswith("README.md"):
            if short_path.startswith("infra/") and service_marker_for(short_path):
                system_messages.append(
                    "Infra service README edit detected.\n\n"
                    f"Path: `{short_path}`\n\n"
                    "Follow the Service Documentation Rubric in `infra/README.md`. "
                    "Include Purpose, Config files, Config values, "
                    "Compose linkage, Networks, Volumes, Ports, Labels, Secret refs, "
                    "Healthcheck, Operations, Validation, and Troubleshooting. Record "
                    "secret names and mount paths only; never read or paste secret values."
                )
            else:
                system_messages.append(
                    "README edit detected.\n\n"
                    f"Path: `{short_path}`\n\n"
                    "Use the template `docs/99.templates/registry.json` maps to this README's profile. "
                    "Decide whether this README is a folder index or service leaf before "
                    "editing, keep the headings that template declares, and calculate links from "
                    "the README target path rather than from `docs/99.templates/`."
                )
            break

# Evaluate the canonical hook rules. Their frontmatter is the machine part and
# their body is the message.
denials = []
try:
    rules_module = project / "scripts" / "hooks" / "hook_rules.py"
    sys.path.insert(0, str(rules_module.parent))
    import hook_rules

    # An MCP tool that carries shell text is judged as a shell tool.
    mcp = tool_name.startswith("mcp__")
    shell = mcp or tool_name in {"", "Bash", "Monitor"}
    command = tool_input.get("command") if shell else ""
    command = command if isinstance(command, str) else ""
    if mcp:
        command = hook_rules.tool_shell_text(tool_input)
    directory = str(data.get("cwd") or project)
    named = tool_input.get("cwd") or tool_input.get("workdir")
    if mcp and command and isinstance(named, str) and named:
        from scripts.lib.hooks.antigravity_hook import NativePayloadError, _command_cwd

        try:
            directory = _command_cwd({"Cwd": named}, directory)
        except NativePayloadError:
            deny_policy_failure("MCP tool cwd is malformed: it must not hold `..`.")
    # A file tool returns content as `cat` does; Antigravity has no read deny.
    targets, globs = list(named_paths), named_globs
    if tool_name in {"Read", "Grep"}:
        targets = [tool_input.get(key) for key in ("file_path", "path")]
        globs = (str(tool_input.get("glob") or ""),)
    if any(map(hook_rules.glob_reads_secret, globs)):
        targets.append("secrets")
    reads = [
        "cat " + re.sub(r"[^\w./-]", "_", target)
        for target in targets
        if isinstance(target, str)
    ]
    # Reads go first, so nothing in the command can turn them into data.
    command = "\n".join([*reads, command])
    warnings, blocks = hook_rules.evaluate(
        hook_rules.load_rules(project), command=command, edits=tuple(edits)
    )
    system_messages.extend(rule.message for rule in warnings)
    denials.extend(blocks)
    if shell:
        push_rule = hook_rules.implicit_main_push(command, pathlib.Path(directory))
        if push_rule:
            denials.append(push_rule)
except Exception:
    deny_policy_failure(
        "Repository hook policy could not be loaded or evaluated; resolve the "
        "policy configuration before retrying."
    )

if denials:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": "\n\n".join(rule.message for rule in denials),
    }}))
    sys.exit(0)

# Name the nearest tracked folder AGENTS.md on every edit and deliver its text
# once per session (a subagent keeps its own record). It runs only after the
# call is allowed, so a denied call never marks a guide delivered; guidance
# only, so a failure never blocks.
try:
    import scripts.lib.hooks.folder_guides as folder_guides

    # Full guide text goes to Codex only, which has no folder import. Claude
    # loads it through each folder's generated CLAUDE.md import and receives
    # the text here only when that shim is missing or does not import it.
    additional_context.extend(folder_guides.pending_messages(
        project,
        folder_guides.tool_targets(data, tuple(paths)),
        folder_guides.session_key(data),
        edits=tuple(paths),
        full=os.environ.get("HY_HOME_HOOK_PROVIDER") == "codex",
    ))
except Exception:
    pass

# C02A: one event's advisory guidance stays within 2 KiB; what does not fit is
# named, never dropped silently. Denials above are never shortened.
ADVISORY_BYTES = 2048 - 256  # 256 bytes stay for the omission line
kept, omitted, used = [], [], 0
for message in system_messages:
    size = len(message.encode()) + 2
    if used + size > ADVISORY_BYTES:
        omitted.append(message.splitlines()[0][:96])
        continue
    kept.append(message)
    used += size
if omitted:
    names = "; ".join(item[:60] for item in omitted)[:200]
    kept.append(f"{len(omitted)} more advisories omitted: {names}")
system_messages = kept

# Task question budget: each structured question item is reserved in the
# task ledger before it is shown. Exhaustion or a ledger failure denies the
# call; it is never a reason to ask in plain text. This runs last, so no later
# check here can deny a call whose questions were already reserved.
question_call = tool_name == "AskUserQuestion"
if question_call:
    try:
        from scripts.lib.hooks.question_ledger import gateway, release

        reason = gateway(project, data)
    except Exception:
        reason = "Question refused: the task question ledger check could not run."
    if reason:
        deny_policy_failure(reason)

try:
    if not system_messages and not additional_context and not user_notices:
        sys.exit(0)

    # Guidance is for the model: `systemMessage` reaches only the user, so it
    # carries just the brief notice.
    output = {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "additionalContext": "\n\n".join(system_messages + additional_context + user_notices),
    }}
    if user_notices:
        output["systemMessage"] = "\n".join(user_notices)
    print(json.dumps(output))
except Exception:
    # The hook fails, so the blocking hook keeps the question from being shown:
    # a confirmed non-emission, the only case that frees a reservation.
    if question_call:
        release(project, data)
    raise
PY
  then
    return 0
  fi
  return 2
}

post_tool_use() {
  # Codex binds its shell tool for failure capture only, which already ran.
  # An escaped quote inside a tool result never matches this key.
  if [[ "${HY_HOME_HOOK_PROVIDER:-claude}" == codex ]] &&
    grep -Eq '"tool_name"[[:space:]]*:[[:space:]]*"Bash"' <<<"$INPUT"; then
    return 0
  fi
  # A structured question's answers mark its ledger items answered or unknown.
  python3 -m scripts.lib.hooks.question_ledger hook PostToolUse \
    <<<"$INPUT" >/dev/null 2>&1 || true
  # A non-zero exit other than 2 never reaches the model in either provider, and
  # exit 2 can replace the tool result in Codex. Report failures as context.
  local report status=0
  report="$(printf '%s' "$INPUT" | CODEX_PROJECT_DIR="$PROJECT_DIR" CLAUDE_PROJECT_DIR="$PROJECT_DIR" bash scripts/hooks/post-tool-validate.sh --check 2>&1)" || status=$?
  if [[ "$status" -eq 0 ]]; then
    # C02A: a check that could not run is not a pass. Name each missing tool
    # once per session; guidance only, so a failure here never blocks.
    [[ "$report" == *"NOT_RUN "* ]] || return 0
    HOOK_REPORT="$report" python3 - "$PROJECT_DIR" 3<<<"$INPUT" <<'PY' || true
import json
import os
import sys

sys.path.insert(0, sys.argv[1])
from scripts.lib.hooks import folder_guides

try:
    with open(3, encoding="utf-8") as stream:
        data = json.load(stream)
except ValueError:
    data = {}
session = folder_guides.session_key(data) if isinstance(data, dict) else None
fresh = [
    line
    for line in os.environ["HOOK_REPORT"].splitlines()
    if line.startswith("NOT_RUN ")
    and folder_guides.once(session, "post-tool:" + line.split()[1])
]
if fresh:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "additionalContext": "Post-edit checks not run:\n" + "\n".join(fresh),
    }}))
PY
    return 0
  fi
  HOOK_REPORT="$report" python3 -c '
import json, os
report = os.environ["HOOK_REPORT"][-8000:]
print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
    "additionalContext": "Post-edit validation failed; fix before committing:\n" + report}}))'
}

stop_reminder() {
  python3 - "$PROJECT_DIR" <<'PY' || true
import json
import pathlib
import subprocess
import sys

project = pathlib.Path(sys.argv[1])

def run(cmd, fallback="unknown", timeout=3):
    try:
        r = subprocess.run(cmd, cwd=project, capture_output=True, text=True, timeout=timeout, check=False)
        t = r.stdout.strip()
        return t if r.returncode == 0 and t else fallback
    except Exception:
        return fallback

branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
last_commit = run(["git", "log", "-1", "--format=%h %s"])
changed = run(["git", "status", "--short"], fallback="")
changed_count = len([line for line in changed.splitlines() if line.strip()]) if changed else 0

msg = f"""Session ending — governance reminder:

- If this session changed the repository and an active co-located Stage 03 Task exists, update that Task before this session closes with changed files, verification evidence, and any residual risk or open gap.
- When repository-modifying work is complete, create small Conventional Commits by logical unit before the final response unless the user explicitly asked not to commit, the work is incomplete, or required checks/approvals are missing.
- Stage only files or hunks whose current-task ownership is verified, and leave unrelated changes untouched.

Current state:
- Branch: `{branch}`
- Last commit: `{last_commit}`
- Uncommitted changes: `{changed_count}` files"""

print(json.dumps({"systemMessage": msg.strip()}))
PY
}

stop_retry_active() {
  python3 - 3<<<"$INPUT" <<'PY'
import json

try:
    with open(3, encoding="utf-8") as stream:
        payload = json.load(stream)
except ValueError:
    payload = {}
raise SystemExit(0 if isinstance(payload, dict) and payload.get("stop_hook_active") is True else 1)
PY
}

emit_stop_block() {
  local reason="$1"
  python3 3<<<"$reason" <<'PY'
import json
import os

reason = os.fdopen(3, encoding="utf-8").read().removesuffix("\n")
if os.environ.get("HY_HOME_HOOK_PROVIDER") == "codex":
    print(json.dumps({"decision": "block", "reason": reason}))
else:
    print(json.dumps({
        "decision": "block",
        "reason": reason,
        "systemMessage": reason,
    }))
PY
}

logical_commit_stop_gate() {
  if [[ "${AGENT_ALLOW_UNCOMMITTED_STOP:-}" == "1" ]]; then
    return 0
  fi
  # C02A: the stop rule's own `enabled: false` turns the gate off; a load
  # failure prints nothing and keeps it on.
  if [[ "$(python3 -c 'import pathlib, sys
sys.path.insert(0, "scripts/hooks")
import hook_rules
print("on" if hook_rules.stop_rule_enabled(pathlib.Path(".")) else "off")' 2>/dev/null)" == "off" ]]; then
    return 0
  fi

  local output git_status="$1"
  if ! output="$(
    python3 3<<<"$git_status" <<'PY'
from __future__ import annotations

import os

paths: list[str] = []
for line in os.fdopen(3, encoding="utf-8").read().splitlines():
    if not line.strip():
        continue
    if len(line) < 4 or line[2] != " ":
        raise SystemExit(2)
    path = line[3:]
    if " -> " in path:
        path = path.split(" -> ", 1)[1]
    paths.append(path)

display_limit = 6000
notice = "\n[additional changed-path bytes omitted]"
payload = "\n".join(paths[:80]).encode("utf-8")
if len(payload) > display_limit:
    prefix_limit = display_limit - len(notice.encode("utf-8"))
    display = payload[:prefix_limit].decode("utf-8", errors="ignore") + notice
else:
    display = payload.decode("utf-8")
print(display)
PY
  )"; then
    emit_stop_block "Git status could not be parsed, so repository cleanliness and completion cannot be proven. Resolve the malformed status output and continue the task."
    return 1
  fi

  if [[ -z "$output" ]]; then
    return 0
  fi

  local reason
  reason="$(
    python3 3<<<"$output" <<'PY'
import os
paths = os.fdopen(3, encoding="utf-8").read().removesuffix("\n")
reason = (
    "Git-visible changes remain, and Git status does not prove who owns them. "
    "Before the final response, inspect the diff, run the relevant checks, "
    "stage only files or hunks whose current-task ownership is verified, and "
    "create small Conventional Commits by logical unit. Leave unrelated "
    "changes untouched. "
    "If this stop is intentionally an incomplete handoff, state the reason "
    "and stop again; the retry is not blocked."
)
if paths:
    reason = f"{reason}\n\nUncommitted paths:\n{paths}"
print(reason)
PY
  )"
  emit_stop_block "$reason"
  return 1
}

subagent_running() {
  python3 - 3<<<"$INPUT" <<'PY'
import json
import os
import sys

try:
    tasks = json.load(os.fdopen(3, encoding="utf-8")).get("background_tasks")
except (AttributeError, ValueError):
    tasks = None
running = isinstance(tasks, list) and any(
    isinstance(task, dict)
    and task.get("type") == "subagent"
    and task.get("status") == "running"
    for task in tasks
)
sys.exit(0 if running else 1)
PY
}

stop() {
  if stop_retry_active; then
    return 0
  fi

  local git_status
  if ! git_status="$(git status --porcelain=v1 --untracked-files=normal 2>/dev/null)"; then
    emit_stop_block "Git status could not be inspected, so repository cleanliness and completion cannot be proven. Resolve the Git error and continue the task."
    return 0
  fi

  # A running subagent may still be writing: this is a pause, not completion.
  if subagent_running; then
    return 0
  fi

  if logical_commit_stop_gate "$git_status"; then
    stop_reminder
  fi
  return 0
}

user_prompt_submit() {
  python3 - "$PROJECT_DIR" "$HOOK_PAYLOAD_MODULE" 3<<<"$INPUT" <<'PY'
import json
import pathlib
import re
import sys

project = sys.argv[1]
with open(3, encoding="utf-8") as payload_file:
    raw = payload_file.read()

try:
    data = json.loads(raw) if raw.strip() else {}
except Exception:
    data = {}

if not isinstance(data, dict):
    data = {}

sys.path.insert(0, str(pathlib.Path(sys.argv[2]).resolve().parents[3]))
from scripts.lib.hooks.request_brief import is_injected_prompt, observe_request

if is_injected_prompt(data.get("prompt")):
    sys.exit(0)
binding_context = observe_request(pathlib.Path(project), data)
prompt = str(data.get("prompt", "")).lower()

# Routing owns keywords only. The skill id derives the canonical path and the
# skill's own `description` is the routing summary, so a route cannot drift from
# the procedure it points at and a new skill needs one keyword line, not a copy
# of its identity.
ROUTES = {
    "adr-writing": [
        "adr", "architecture decision record", "decision record",
        "alternatives considered", "write a decision",
        "아키텍처 결정", "결정 기록",
    ],
    "change-review-execution": [
        "change review", "diff review", "review this diff", "commit range",
        "specification compliance", "independent verdict",
        "review this pr", "변경 리뷰", "변경 검토", "diff 리뷰", "pr 리뷰", "pr 검토",
    ],
    "ci-cd-patterns": [
        "ci gate", "ci/cd", "github actions", "workflow contract",
        "required check", "pipeline gate", "least-privilege job",
        "ci is failing", "ci 실패", "ci 게이트", "워크플로 수정",
    ],
    "code-review-dimensions": [
        "code review", "review dimensions", "review checklist",
        "maintainability review",
        "코드 리뷰",
    ],
    "compose-stack-agent": [
        "healthcheck", "health check", "restart policy",
        "compose stack", "infra tier",
        "docker-compose", "compose 변경", "compose 수정", "compose 서비스", "compose 파일", "헬스체크",
    ],
    "container-threat-modeling": [
        "threat model", "trust boundary", "attack surface",
        "container security", "exploit path",
    ],
    "deployment-pipeline-design": [
        "deployment pipeline", "release pipeline", "rollout", "canary",
        "blue-green", "artifact promotion", "approval gate",
    ],
    "docker-compose-patterns": [
        "docker compose", "compose pattern", "compose topology",
        "service topology", "compose profile",
    ],
    "docs-upkeep": [
        "docs upkeep", "docs-upkeep", "doc hygiene", "doc-hygiene-auditor",
        "docs survey", "clean up docs", "outdated docs", "문서 정리", "문서 최신화",
    ],
    "e2e-testing": [
        "e2e", "end-to-end", "end to end", "acceptance scenario",
        "smoke test", "user journey",
    ],
    "execution-plan-agent": [
        "execution plan", "spec to plan", "stage 03",
        "03.specs", "plan template", "implementation plan",
        "구현 계획", "실행 계획",
    ],
    "incident-response": [
        "incident", "outage", "postmortem", "post-mortem", "escalation",
        "service degradation",
        "장애", "인시던트", "사후 분석",
    ],
    "infra-cross-validate": [
        "cross validate", "cross-validate", "infra review",
        "infrastructure review", "cross-file review",
    ],
    "infra-validate": [
        "infra validate", "infrastructure validation", "compose validate",
        "static infrastructure check", "runtime observation",
        "compose 검증", "인프라 검증",
    ],
    "knowledge-map-agent": [
        "graphify", "knowledge graph", "traceability gap", "orphaned doc",
        "cross-document", "missing link", "knowledge map",
        "깨진 링크", "문서 지도",
    ],
    "ops-runbook-agent": [
        "runbook", "stage 05", "05.operations", "backup procedure",
        "recovery procedure", "incident runbook", "ops runbook",
        "런북", "복구 절차", "운영 절차",
    ],
    "policy-gate-agent": [
        "policy gate", "validation suite", "public gate",
        "changed profile", "full profile",
        "policy validation",
    ],
    "provider-model-evaluation": [
        "provider registry", "provider evaluation", "model selection",
        "model evaluation", "llm provider", "native schema",
    ],
    "request-codification-review": [
        "request codification", "codification review", "recurring instruction",
        "weekly codification", "stale rule prune", "반복 요청 규칙화",
    ],
    "requirements-to-design-agent": [
        "requirements to design", "architecture decision",
        "stage 01", "01.requirements", "design.md",
        "요구사항을 설계",
    ],
    "security-audit": [
        "security audit", "vulnerability", "vulnerabilities", "secret scan", "hardcoded secret",
        "privilege escalation", "exposed input",
        "보안 점검", "보안 감사", "취약점",
    ],
    "stateful-recovery-contract-review": [
        "review this stateful recovery contract", "review the stateful recovery contract",
        "stateful recovery contract review", "recovery contract review",
        "recovery readiness review", "disaster recovery review",
    ],
    "style-validation": [
        "pre-commit", "precommit", "markdownlint", "yamllint", "shellcheck",
        "lint", "formatting", "style check", "document metadata",
    ],
    "task-breakdown-agent": [
        "task breakdown", "task evidence", "plan to task",
        "effort estimation", "execution task", "task template",
        "작업 분해",
    ],
    "template-feedback": [
        "template feedback", "template-feedback", "report improvements to the template",
        "template improvements", "템플릿 피드백", "템플릿 개선",
    ],
    "test-authoring": [
        "red test", "failing test", "regression test", "write a test",
        "test first", "tdd", "witnessed test",
        "테스트 작성", "테스트 추가", "회귀 테스트",
    ],
    "workspace-audit-revalidation": [
        "revalidate", "revalidation", "stale audit", "audit refresh",
        "workspace audit",
    ],
}


def canonical_summary(skill_id):
    """Read the matched skill's own description.

    Routing summarises nothing itself: an unreadable or description-less skill
    routes with its path alone rather than with a guess that could drift.
    """
    path = pathlib.Path(project) / ".agents/skills" / skill_id / "SKILL.md"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return ""
    seen_opening_fence = False
    for line in text.splitlines():
        if line.strip() == "---":
            if seen_opening_fence:
                break
            seen_opening_fence = True
            continue
        if line.startswith("description:"):
            value = line[len("description:"):].strip()
            if value.startswith('"'):
                try:
                    return json.loads(value)
                except ValueError:
                    return value.strip('"')
            return value
    return ""


# Words that start like a keyword but mean something else.
prompt = re.sub(r"(?<![a-z0-9])(?:adrift|adren|incidental)[a-z]*", " ", prompt)
matched = [
    skill_id
    for skill_id, keywords in ROUTES.items()
    # A keyword starts at a word boundary, so "adr" does not match "quadrant".
    if any(re.search(r"(?<![a-z0-9])" + re.escape(keyword), prompt) for keyword in keywords)
]

if not matched and not binding_context:
    sys.exit(0)

lines = [binding_context] if binding_context else []
if matched:
    lines.append("Canonical agent function routes that may apply to this prompt:")
for skill_id in matched:
    entry = f"  - **{skill_id}** (`.agents/skills/{skill_id}/SKILL.md`)"
    summary = canonical_summary(skill_id)
    lines.append(f"{entry}: {summary}" if summary else entry)

print(json.dumps({
    "hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": "\n".join(lines),
    }
}))
PY
}

pre_compact() {
  python3 - "$PROJECT_DIR" "$HOOK_PAYLOAD_MODULE" 3<<<"$INPUT" <<'PY' || true
import json
import os
import pathlib
import subprocess
import sys

project = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(pathlib.Path(sys.argv[2]).resolve().parents[3]))
from scripts.lib.hooks.request_brief import invalidate_request

try:
    with open(3, encoding="utf-8") as payload_file:
        payload = json.load(payload_file)
except ValueError:
    payload = {}
if isinstance(payload, dict):
    invalidate_request(project, {**payload, "source": "compact"})

def run(cmd, fallback="unknown", timeout=3):
    try:
        r = subprocess.run(cmd, cwd=project, capture_output=True, text=True, timeout=timeout, check=False)
        t = r.stdout.strip()
        return t if r.returncode == 0 and t else fallback
    except Exception:
        return fallback

branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
last_commit = run(["git", "log", "-1", "--format=%h %s"])
changed = run(["git", "status", "--short"], fallback="")
changed_count = len([l for l in changed.splitlines() if l.strip()]) if changed else 0

msg = f"""Context compaction imminent — state snapshot:

- Branch: `{branch}`
- Last commit: `{last_commit}`
- Uncommitted changes: `{changed_count}` files

Before compaction, ensure:
- Current tracked, staged, and untracked state is preserved without hiding unrelated work.
- If this session changed the repository and an active co-located Stage 03 Task exists, update that Task to reflect current progress.
- When that condition applies, record any in-flight plan or decision in the active Task or its governing Spec/Plan."""

# PreCompact accepts no hookSpecificOutput in either provider. Codex shows
# `systemMessage` to the user. Claude discards that field and uses plain stdout
# as instructions for the compaction summary, so it gets the state to keep.
# SessionStart with source `compact` reminds the model after compaction.
if os.environ.get("HY_HOME_HOOK_PROVIDER", "claude") == "codex":
    print(json.dumps({"systemMessage": msg.strip()}))
else:
    print(
        "Keep this state snapshot in the summary: "
        f"branch `{branch}`, last commit `{last_commit}`, "
        f"{changed_count} uncommitted files. If this session changed the "
        "repository and an active co-located Stage 03 Task exists, also keep "
        "that Task's path and any in-flight plan or decision not yet in it."
    )
PY
}

# Session capture: a short durable enqueue that never changes this hook's output
# or result. Its bounds live in the module (1 s busy wait, non-blocking lock,
# detached reconcile); a failure is recorded beside the store, not raised here.
case "$EVENT:${HY_HOME_HOOK_PROVIDER:-claude}" in
SessionStart:antigravity | UserPromptSubmit:antigravity | PreToolUse:antigravity | PostToolUse:antigravity | Stop:antigravity)
  # The adapter's envelope: registered events only, never its raw payload.
  python3 -m scripts.lib.hooks.session_capture hook "$EVENT" \
    <<<"$INPUT" >/dev/null 2>&1 || true
  ;;
*:antigravity) ;;
SessionStart:* | UserPromptSubmit:* | Stop:* | PreCompact:* | PostToolUseFailure:* | PostToolUse:codex)
  # Claude reports a failed tool through PostToolUseFailure; Codex sends a
  # shell failure through PostToolUse, which the module keeps only on failure.
  python3 -m scripts.lib.hooks.session_capture hook "$EVENT" \
    <<<"$INPUT" >/dev/null 2>&1 || true
  ;;
esac

# C02A: input cut at the limit is not parseable. PreToolUse and PostToolUse
# are refused by the decoder; a request this large is refused here so it never
# runs under the previous request's brief, and the Stop gate is reported as
# not run instead of blocking every retry it can no longer recognise.
if [[ "$(printf '%s' "$INPUT" | LC_ALL=C wc -c)" -gt 1048576 ]]; then
  case "$EVENT" in
  UserPromptSubmit)
    printf '%s\n' '{"decision": "block", "reason": "The request input exceeds 1 MiB, so it was not recorded and no brief can be bound to it. Send a shorter request."}'
    exit 0
    ;;
  Stop)
    printf '%s\n' '{"systemMessage": "Stop input exceeds 1 MiB; the logical-commit check is NOT_RUN for this stop. Inspect git status before finishing."}'
    exit 0
    ;;
  esac
fi

dispatch() {
  case "$EVENT" in
  SessionStart)
    session_start
    ;;
  PreToolUse)
    pre_tool_use
    ;;
  PostToolUse)
    post_tool_use
    ;;
  PostToolUseFailure)
    # A failed question call keeps its reservation, now unknown: no refund.
    python3 -m scripts.lib.hooks.question_ledger hook PostToolUseFailure \
      <<<"$INPUT" >/dev/null 2>&1 || true
    ;;
  Stop)
    stop
    ;;
  PreCompact)
    pre_compact
    ;;
  UserPromptSubmit)
    user_prompt_submit
    ;;
  *)
    return 0
    ;;
  esac
}

if [[ "${HY_HOME_HOOK_PROVIDER:-}" == "antigravity" ]]; then
  # SessionStart, PreInvocation (new user turns mapped to UserPromptSubmit),
  # and PreToolUse run the shared handlers; their result becomes native output
  # and any failure in PreToolUse is a native deny. PostToolUse and Stop only
  # observe (captured above): they answer `{}` even on an error, never a deny
  # and never `continue`.
  case "$NATIVE_EVENT" in
  SessionStart | PreToolUse)
    status=0
    output="$(dispatch)" || status=$?
    if ! python3 -m scripts.lib.hooks.antigravity_hook native "$NATIVE_EVENT" "$status" \
      3<<<"$NATIVE_INPUT" <<<"$output"; then
      if [[ "$NATIVE_EVENT" == PreToolUse ]]; then
        printf '%s\n' '{"decision": "deny", "reason": "Repository policy evaluation could not run; the call is refused."}'
      else
        printf '{}\n'
      fi
    fi
    ;;
  PreInvocation)
    if [[ "$EVENT" == "UserPromptSubmit" ]]; then
      status=0
      output="$(dispatch)" || status=$?
      if ! python3 -m scripts.lib.hooks.antigravity_hook native PreInvocation "$status" \
        3<<<"$NATIVE_INPUT" <<<"$output"; then
        printf '{}\n'
      fi
    else
      printf '{}\n'
    fi
    ;;
  *)
    printf '{}\n'
    ;;
  esac
  exit 0
fi

dispatch
