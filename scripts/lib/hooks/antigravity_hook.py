"""Antigravity hook adapter: native payload to the shared envelope and back.

`scripts/hooks/agent-event-hook.sh` calls `envelope` before its shared
handlers run and `native` after them. `SessionStart`, `PreToolUse`,
`PostToolUse` and `Stop` are registered; `PreInvocation` and `PostInvocation`
repeat for every model call and are not. The native fields are
`conversationId`, `cwd`, `hookEventName`, `transcriptPath`, for `PreToolUse`
and `PostToolUse` `toolCall.id`, `toolCall.name` and `toolCall.args`, and for
`PostToolUse` its `error` text. For session capture `modelName` becomes the
event's model, `lastUserInput` is mapped but never stored, and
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

import json
import os
import sys
from pathlib import Path

from scripts.lib.hooks.tool_payload import PayloadError, decode_payload

EVENTS = ("SessionStart", "PreToolUse", "PostToolUse", "Stop")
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
# Documented tools that write no repository file. Any other tool name, an MCP
# call included, is refused: a tool this adapter cannot read is not allowed.
NON_WRITING_TOOLS = frozenset(
    {
        "ask_question",
        "invoke_subagent",
        "list_resources",
        "manage_subagents",
        "read_resource",
        "search_web",
        "send_message",
    }
)
RUN_COMMAND_KEYS = frozenset(
    {"CommandLine", "Cwd", "SafeToAutoRun", "WaitMsBeforeAsync"}
)
# ponytail: argument names of the file tools are not documented; these are the
# legacy names plus plain forms. An unknown key leaves the edit without a
# target, which the shared parser refuses.
PATH_KEYS = ("TargetFile", "AbsolutePath", "FilePath", "Path", "file_path", "path")
TEXT_KEYS = ("CodeContent", "ReplacementContent", "Content", "content")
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
                f"Antigravity run_command argument is not recognised: {sorted(unknown)[0]}"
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


def to_envelope(event: str, raw: str, project: Path | None = None) -> dict[str, object]:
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
    envelope: dict[str, object] = {
        "hook_event_name": event,
        "session_id": _string(data.get("conversationId"), "conversationId"),
        "cwd": cwd,
    }
    if isinstance(data.get("transcriptPath"), str):
        envelope["transcript_path"] = data["transcriptPath"]
    # Capture fields: the observed model, the matched workspace, the native
    # event name. Version, surface and parent are not in the payload.
    envelope["native_event"] = event
    envelope["provider_surface"] = None
    envelope["workspace_root"] = workspace_root(
        data.get("workspacePaths"), cwd, project
    )
    if isinstance(data.get("modelName"), str) and data["modelName"]:
        envelope["model"] = data["modelName"]
    if isinstance(data.get("lastUserInput"), str):
        envelope["last_user_input"] = data["lastUserInput"]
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


def native_output(
    event: str, status: int, output: str, raw: str, project: Path
) -> dict[str, object]:
    if event not in ("SessionStart", "PreToolUse"):
        return {}  # an observation event changes nothing natively
    try:
        envelope: dict[str, object] | None = to_envelope(event, raw, project)
    except NativePayloadError:
        envelope = None
    if event == "PreToolUse":
        return pre_tool_decision(status, output, envelope)
    return session_start_output(status, output) if envelope else {}


def main(argv: list[str]) -> int:
    mode, event = argv[0], argv[1]
    if mode == "envelope":
        try:
            print(json.dumps(to_envelope(event, sys.stdin.read(), Path.cwd())))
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
