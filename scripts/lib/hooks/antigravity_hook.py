"""Antigravity hook adapter: native payload to the shared envelope and back.

`scripts/hooks/agent-event-hook.sh` calls `envelope` before its shared
handlers run and `native` after them. `SessionStart`, `PreInvocation`,
`PreToolUse`, `PostToolUse` and `Stop` are registered; `PostInvocation` is
not. `PreInvocation` repeats for every model call, so only the first call of
a new user turn becomes a request. The native fields are
`conversationId`, `cwd`, `hookEventName`, `transcriptPath`, for `PreToolUse`
and `PostToolUse` `toolCall.id`, `toolCall.name` and `toolCall.args`, and for
`PostToolUse` its `error` text. For session capture `modelName` becomes the
event's model, `lastUserInput` starts a request but its text is never stored, and
`workspacePaths` names this workspace only when one entry resolves to the
canonical Git root of `cwd` and that root is the checkout the hook runs for;
the first entry is never taken by default. The surface, parent conversation
and any tool result stay null (unobserved). A Gemini CLI payload (`hook_event_name`, `tool_name`,
`BeforeTool`) is a different product's form and is refused.

`PreToolUse` answers `deny` when any guard denies, cannot run or cannot read
the payload; one denial is never replaced by a later allow. `allow` defers to
the next hook and the native permission policy. The adapter never answers
`auto_approve` and never sets `permissionOverrides`. `PostToolUse` and `Stop`
only observe: they answer `{}` on success and on any error, never `deny` and
never `continue`, and a `Stop` is one response, not the end of a task.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

from scripts.lib.hooks.tool_payload import PayloadError, decode_payload

EVENTS = ("SessionStart", "PreInvocation", "PreToolUse", "PostToolUse", "Stop")
TOOL_EVENTS = frozenset({"PreToolUse", "PostToolUse"})
# Documented native tool names; the legacy names may still be sent.
WRITE_TOOLS = {
    "write_file": "Write",
    "write_to_file": "Write",
    "edit_file": "Edit",
    "replace_file_content": "Edit",
}
READ_TOOLS = frozenset({"read_file", "view_file"})
MULTI_EDIT_TOOLS = frozenset({"multi_replace_file_content"})
# Tools that write no repository file: the documented ones plus `update_focus`
# and `update_steps`, which the CLI also sends. Any other tool name, an MCP
# call included, is refused: a tool this adapter cannot read is not allowed.
NON_WRITING_TOOLS = frozenset(
    {
        "ask_question",
        "invoke_subagent",
        "list_resources",
        "manage_subagents",
        "manage_task",
        "read_resource",
        "search_web",
        "send_message",
        "update_focus",
        "update_steps",
    }
)
RUN_COMMAND_KEYS = frozenset(
    {
        "BypassSandbox",
        "CommandLine",
        "Cwd",
        "IsDaemon",
        "NotificationTimeoutSeconds",
        "SafeToAutoRun",
        "WaitMsBeforeAsync",
        "toolSummary",
    }
)
# The documented path and text names (`Path`, `Content`, `Replacement`) plus the
# legacy names and plain forms. An unknown key leaves the edit without a
# target, which the shared parser refuses.
PATH_KEYS = ("TargetFile", "AbsolutePath", "FilePath", "Path", "file_path", "path")
TEXT_KEYS = ("CodeContent", "ReplacementContent", "Replacement", "Content", "content")
MAX_REASON_CHARS = 4000
FAILED = "Repository policy evaluation could not run; the call is refused."


class NativePayloadError(ValueError):
    """The payload is not a valid Antigravity hook input."""


def _string(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise NativePayloadError(f"Antigravity payload field {field} is missing")
    return value


def _single(args: dict, keys: tuple[str, ...], field: str) -> str | None:
    values = [args[key] for key in keys if key in args]
    if any(not isinstance(value, str) for value in values):
        raise NativePayloadError(f"Antigravity tool {field} must be a string")
    if len(set(values)) > 1:
        # The check must see the path the tool writes, not a decoy.
        raise NativePayloadError(f"Antigravity tool names more than one {field}")
    return values[0] if values else None


def _command_cwd(args: dict, cwd: str) -> str:
    """The directory the command runs in, which the push and path guards see."""
    if "Cwd" not in args:
        return cwd
    value = args["Cwd"]
    if (
        not isinstance(value, str)
        or not value
        or "\0" in value
        or ".." in Path(value).parts
    ):
        # `link/..` names a different directory to the OS than to a lexical
        # normalisation, so a parent step is refused rather than guessed.
        raise NativePayloadError("Antigravity run_command Cwd is malformed")
    return os.path.realpath(os.path.join(cwd, value))


def _tool(name: str, args: dict) -> tuple[str, dict]:
    if name == "run_command":
        unknown = set(args) - RUN_COMMAND_KEYS
        if unknown:
            # An unread argument could change where or how the command runs.
            raise NativePayloadError(
                "Antigravity run_command argument is not recognised: "
                f"{sorted(unknown)[0]}"
            )
        if args.get("BypassSandbox", False) is not False:
            raise NativePayloadError(
                "Antigravity run_command BypassSandbox must be false"
            )
        if "toolSummary" in args and not isinstance(args["toolSummary"], str):
            raise NativePayloadError(
                "Antigravity run_command toolSummary must be a string"
            )
        if "IsDaemon" in args and not isinstance(args["IsDaemon"], bool):
            raise NativePayloadError(
                "Antigravity run_command IsDaemon must be a boolean"
            )
        if "NotificationTimeoutSeconds" in args and (
            isinstance(args["NotificationTimeoutSeconds"], bool)
            or not isinstance(args["NotificationTimeoutSeconds"], int)
        ):
            raise NativePayloadError(
                "Antigravity run_command NotificationTimeoutSeconds must be an integer"
            )
        return "Bash", {"command": _string(args.get("CommandLine"), "CommandLine")}
    if name in MULTI_EDIT_TOOLS:
        path = _single(args, PATH_KEYS, "path")
        chunks = args.get("ReplacementChunks")
        if not path or not isinstance(chunks, list) or not chunks:
            raise NativePayloadError(f"Antigravity {name} input is not recognised")
        edits = []
        for chunk in chunks:
            text = chunk.get("ReplacementContent") if isinstance(chunk, dict) else None
            if not isinstance(text, str):
                raise NativePayloadError(f"Antigravity {name} chunk is malformed")
            edits.append({"new_string": text})
        return "Edit", {"file_path": path, "edits": edits}
    if name == "edit_file" and "Edits" in args:
        path = _single(args, PATH_KEYS, "path")
        chunks = args.get("Edits")
        if not path or not isinstance(chunks, list) or not chunks:
            raise NativePayloadError(f"Antigravity {name} input is not recognised")
        edits = []
        for chunk in chunks:
            text = chunk.get("Replacement") if isinstance(chunk, dict) else None
            if not isinstance(text, str):
                raise NativePayloadError(f"Antigravity {name} chunk is malformed")
            edits.append({"new_string": text})
        return "Edit", {"file_path": path, "edits": edits}
    if name in WRITE_TOOLS:
        path = _single(args, PATH_KEYS, "path")
        text = _single(args, TEXT_KEYS, "content") or ""
        return WRITE_TOOLS[name], ({"file_path": path, "content": text} if path else {})
    if name in READ_TOOLS:
        path = _single(args, PATH_KEYS, "path")
        return "Read", ({"file_path": path} if path else {})
    if name in NON_WRITING_TOOLS:
        return name, args
    raise NativePayloadError(f"Antigravity tool {name} is not recognised")


def git_root(path: str) -> Path | None:
    """The canonical root of the Git checkout holding `path`, or None."""
    current = Path(os.path.realpath(path))
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def workspace_root(paths: object, cwd: str, project: Path | None = None) -> str | None:
    """The `workspacePaths` entry that is the canonical Git root of `cwd`,
    when that root is also the `project` checkout this hook runs for."""
    root = git_root(cwd)
    if root is None or not isinstance(paths, list):
        return None
    if project is not None and git_root(str(project)) != root:
        return None  # another checkout's session is not this workspace's
    for entry in paths:
        if isinstance(entry, str) and entry and Path(os.path.realpath(entry)) == root:
            return str(root)
    return None


def _turn_state_file(project: Path | None, session_id: str) -> Path:
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    root = str(project.resolve()) if project is not None else ""
    digest = hashlib.sha256(f"{root}\0{session_id}".encode()).hexdigest()
    return base / "hy-home" / "antigravity-turns" / f"{digest}.json"


def _is_new_user_turn(
    project: Path | None,
    session_id: str,
    prompt: str,
    *,
    record: bool,
) -> bool:
    """True when the prompt differs from the last one, for the brief guard only.

    A continuation wakeup and the same text sent again look alike here, so both
    keep the bound brief. The digest is never a stored event identity: session
    capture uses the transcript position.
    """
    prompt_digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    state_file = _turn_state_file(project, session_id)
    previous = None
    try:
        previous = json.loads(state_file.read_text(encoding="utf-8")).get("digest")
    except (OSError, ValueError, AttributeError):
        previous = None
    if previous == prompt_digest:
        return False
    if record:
        try:
            state_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            state_file.write_text(
                json.dumps({"digest": prompt_digest}), encoding="utf-8"
            )
            os.chmod(state_file, 0o600)
        except OSError:
            pass
    return True


def to_envelope(
    event: str,
    raw: str,
    project: Path | None = None,
    *,
    record_turn: bool = False,
) -> dict[str, object]:
    """Validate a native payload and map it to the shared dispatcher envelope."""
    if event not in EVENTS:
        raise NativePayloadError(f"Antigravity event {event} is not registered")
    try:
        data = decode_payload(raw)
    except PayloadError as error:
        raise NativePayloadError(str(error)) from error
    if data.get("hookEventName") != event:
        raise NativePayloadError(
            "Antigravity payload hookEventName does not match the registered event"
        )
    cwd = _string(data.get("cwd"), "cwd")
    if not Path(cwd).is_absolute():
        raise NativePayloadError("Antigravity payload cwd must be absolute")
    session_id = _string(data.get("conversationId"), "conversationId")
    envelope: dict[str, object] = {
        "hook_event_name": event,
        "session_id": session_id,
        "cwd": cwd,
    }
    if isinstance(data.get("transcriptPath"), str):
        envelope["transcript_path"] = data["transcriptPath"]
    # Capture fields: the observed model, the matched workspace, the native
    # event name. The payload names no version or surface; `rootConversationId`
    # names the top-level conversation, not the parent, and is not mapped.
    envelope["native_event"] = event
    envelope["provider_surface"] = None
    envelope["workspace_root"] = workspace_root(
        data.get("workspacePaths"), cwd, project
    )
    if isinstance(data.get("modelName"), str) and data["modelName"]:
        envelope["model"] = data["modelName"]
    last_input = data.get("lastUserInput")
    if event == "PreInvocation":
        invocation_num = data.get("invocationNum")
        if (
            not isinstance(invocation_num, bool)
            and invocation_num == 0
            and isinstance(last_input, str)
            and last_input.strip()
            and _is_new_user_turn(project, session_id, last_input, record=record_turn)
        ):
            envelope["hook_event_name"] = "UserPromptSubmit"
            envelope["prompt"] = last_input
        return envelope
    if event in TOOL_EVENTS:
        call = data.get("toolCall")
        if not isinstance(call, dict) or not isinstance(call.get("args"), dict):
            raise NativePayloadError("Antigravity payload toolCall is missing")
        envelope["tool_use_id"] = _string(call.get("id"), "toolCall.id")
        name = _string(call.get("name"), "toolCall.name")
        if event == "PostToolUse":
            # Observation only: the tool already ran, so an unknown name is
            # recorded as sent, and only the documented `error` text is kept.
            try:
                envelope["tool_name"] = _tool(name, call["args"])[0]
            except NativePayloadError:
                envelope["tool_name"] = name
            if isinstance(data.get("error"), str) and data["error"]:
                envelope["error"] = data["error"]
            return envelope
        envelope["tool_name"], envelope["tool_input"] = _tool(name, call["args"])
        if name == "run_command":
            envelope["cwd"] = _command_cwd(call["args"], cwd)
    return envelope


def pre_tool_decision(
    status: int, output: str, envelope: dict[str, object] | None
) -> dict[str, str]:
    """Merge every guard result; any denial or failure wins over allow."""
    reasons: list[str] = []
    if envelope is None or status != 0:
        reasons.append(FAILED)
    else:
        try:
            result = json.loads(output) if output.strip() else {}
        except ValueError:
            result = None
        spec = result.get("hookSpecificOutput") if isinstance(result, dict) else None
        if not isinstance(result, dict) or (
            spec is not None and not isinstance(spec, dict)
        ):
            reasons.append(FAILED)
        elif spec and spec.get("permissionDecision") not in (None, "allow"):
            reasons.append(
                str(
                    spec.get("permissionDecisionReason")
                    or "Denied by repository policy."
                )
            )
    if reasons:
        reason = "\n\n".join(dict.fromkeys(reasons))
        return {"decision": "deny", "reason": reason[:MAX_REASON_CHARS]}
    return {"decision": "allow"}


def session_start_output(status: int, output: str) -> dict[str, object]:
    """Pass the shared intake context on as one injected system message."""
    try:
        result = json.loads(output) if status == 0 and output.strip() else {}
        context = result["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError, TypeError):
        return {}
    if not isinstance(context, str) or not context:
        return {}
    return {"injectSteps": [{"systemMessage": {"systemMessage": context}}]}


def pre_invocation_output(status: int, output: str) -> dict[str, object]:
    """Translate UserPromptSubmit output into Antigravity's PreInvocation schema."""
    if status != 0 or not output.strip():
        return {}
    try:
        result = json.loads(output)
    except ValueError:
        return {}
    if not isinstance(result, dict):
        return {}
    if result.get("decision") == "block":
        reason = result.get("reason")
        message = reason if isinstance(reason, str) and reason else "Request blocked."
        return {
            "terminationBehavior": "terminate",
            "injectSteps": [{"errorMessage": {"userMessage": message}}],
        }
    return session_start_output(status, output)


def native_output(
    event: str, status: int, output: str, raw: str, project: Path
) -> dict[str, object]:
    if event not in ("SessionStart", "PreInvocation", "PreToolUse"):
        return {}  # an observation event changes nothing natively
    try:
        envelope: dict[str, object] | None = to_envelope(event, raw, project)
    except NativePayloadError:
        envelope = None
    if event == "PreToolUse":
        return pre_tool_decision(status, output, envelope)
    if event == "PreInvocation":
        return pre_invocation_output(status, output) if envelope else {}
    return session_start_output(status, output) if envelope else {}


def main(argv: list[str]) -> int:
    mode, event = argv[0], argv[1]
    if mode == "envelope":
        try:
            print(
                json.dumps(
                    to_envelope(event, sys.stdin.read(), Path.cwd(), record_turn=True)
                )
            )
        except NativePayloadError:
            pass  # empty input: the shared PreToolUse parser refuses it
        return 0
    output = sys.stdin.read()
    with open(3, encoding="utf-8") as stream:
        raw = stream.read().removesuffix("\n")
    print(json.dumps(native_output(event, int(argv[2]), output, raw, Path.cwd())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
