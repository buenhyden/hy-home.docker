"""Task-wide clarification question budget kept in the request brief store."""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from scripts.lib.hooks.request_brief import (
    FILE_FLAGS,
    MAX_BYTES,
    SESSION,
    BriefError,
    _decode,
    _git,
    _load,
    _private_file,
    _request,
    _save,
    _session_location,
)

POLICY = Path(".agents/config/interaction-policy.json")
POLICY_VERSIONS = frozenset({"2.0.0", "3.0.0"})
QUESTION_TOOLS = {"AskUserQuestion"}
CHARGED = {"reserved", "answered", "unknown"}
STATES = CHARGED | {"duplicate", "released"}
LOCK_SECONDS = 2.0
USAGE = "Use status SESSION, task SESSION TASK_ID GENERATION, or hook EVENT."
LEDGER_UNAVAILABLE = (
    "Question refused: the task question ledger could not be read or locked. "
    "Do not ask in plain text instead; retry or report the ledger failure."
)


class QuestionError(ValueError):
    """The question cannot be counted against the task budget."""


def load_policy(root: Path) -> tuple[int | None, str]:
    """Return the per-task question limit (or None when unlimited) and policy digest."""
    try:
        raw = (root / POLICY).read_bytes()
        policy = _decode(raw)
    except (OSError, BriefError) as error:
        raise QuestionError(f"Interaction policy {POLICY} is unreadable.") from error
    clarification = policy.get("clarification")
    if (
        policy.keys() != {"schema_version", "clarification"}
        or policy["schema_version"] not in POLICY_VERSIONS
        or not isinstance(clarification, dict)
        or clarification.keys()
        != {"max_questions_per_task", "budget_scope", "on_exhausted"}
        or clarification["budget_scope"] not in {"task", "request"}
        or clarification["on_exhausted"] != "block_affected_mutations"
    ):
        raise QuestionError(f"Interaction policy {POLICY} is invalid.")
    limit = clarification["max_questions_per_task"]
    if limit is not None and (type(limit) is not int or limit < 0):
        raise QuestionError(f"Interaction policy {POLICY} is invalid.")
    return limit, hashlib.sha256(raw).hexdigest()


def _key(text: str) -> str:
    """A semantic key: case, punctuation and spacing do not make a new question."""
    words = re.sub(r"[^\w\s]", " ", text.casefold()).split()
    return hashlib.sha256(" ".join(words).encode()).hexdigest()


def _workspace(root: Path) -> str:
    """Linked worktrees of one clone share the Git common directory."""
    result = _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    lines = os.fsdecode(result.stdout).splitlines()
    if result.returncode or len(lines) != 1:
        raise QuestionError("Workspace identity is unavailable.")
    return str(Path(lines[0]).resolve())


def _ledger_name(workspace: str, task: dict) -> str:
    identity = f"{workspace}\0{task['task_id']}\0{task['generation']}"
    return hashlib.sha256(identity.encode()).hexdigest() + ".questions"


@contextlib.contextmanager
def _ledger_lock(directory: int, name: str):
    lock = os.open(
        f"{name}.lock", os.O_RDWR | os.O_CREAT | FILE_FLAGS, 0o600, dir_fd=directory
    )
    try:
        _private_file(lock)
        deadline = time.monotonic() + LOCK_SECONDS
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > deadline:
                    raise QuestionError(LEDGER_UNAVAILABLE) from None
                time.sleep(0.01)
        yield
    finally:
        os.close(lock)


def _read(directory: int, name: str) -> dict:
    try:
        ledger = _load(directory, f"{name}.json")
    except FileNotFoundError:
        return {"questions": {}}
    except (OSError, BriefError) as error:
        raise QuestionError(LEDGER_UNAVAILABLE) from error
    questions = ledger.get("questions")
    if not isinstance(questions, dict) or not all(
        isinstance(entry, dict)
        and entry.get("state") in STATES
        and isinstance(entry.get("key"), str)
        for entry in questions.values()
    ):
        raise QuestionError(LEDGER_UNAVAILABLE)
    return ledger


def _task(root: Path, session: str, directory: int, name: str) -> dict:
    """The session's task binding; the first question binds the request's task."""
    try:
        return _load(directory, f"{name}.task")
    except FileNotFoundError:
        pass
    request = _request(root, _load(directory, f"{name}.json"))
    task = {
        "task_id": request["request_digest"],
        "generation": 1,
        "request_revision": request["request_revision"],
    }
    _save(directory, f"{name}.task", task)
    return task


@contextlib.contextmanager
def _ledger(root: Path, session: object):
    """Yield the locked ledger, its task and a save callback."""
    if not isinstance(session, str) or not SESSION.fullmatch(session):
        raise QuestionError("Question refused: the event has no valid session_id.")
    root = root.resolve()
    workspace = _workspace(root)
    try:
        with _session_location(root, session) as (directory, name):
            try:
                task = _task(root, session, directory, name)
            except FileNotFoundError, BriefError:
                raise QuestionError(
                    "Question refused: no request was observed for this session."
                ) from None
            ledger_name = _ledger_name(workspace, task)
            with _ledger_lock(directory, ledger_name):
                ledger = _read(directory, ledger_name)

                def save() -> None:
                    ledger.update(
                        workspace=workspace,
                        task_id=task["task_id"],
                        generation=task["generation"],
                    )
                    _save(directory, f"{ledger_name}.json", ledger)

                yield ledger, task, save
    except FileNotFoundError:
        raise QuestionError(
            "Question refused: no request was observed for this session."
        ) from None


def _items(data: dict) -> list[str]:
    tool_input = data.get("tool_input")
    questions = tool_input.get("questions") if isinstance(tool_input, dict) else None
    if not isinstance(questions, list) or not questions:
        raise QuestionError("Question refused: the call names no questions.")
    texts = []
    for item in questions:
        text = item.get("question") if isinstance(item, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise QuestionError("Question refused: a question item has no text.")
        texts.append(text)
    return texts


def _call(data: dict) -> str:
    call = data.get("tool_use_id")
    if not isinstance(call, str) or not SESSION.fullmatch(call):
        raise QuestionError("Question refused: the call has no tool_use_id.")
    return call


def gateway(root: Path, data: dict) -> str | None:
    """Reserve every item of one question call, or return the deny reason."""
    try:
        texts, call = _items(data), _call(data)
        limit, digest = load_policy(root)
        with _ledger(root, data.get("session_id")) as (ledger, _, save):
            entries = ledger["questions"]
            answered = {e["key"] for e in entries.values() if e["state"] == "answered"}
            pending = {e["key"] for e in entries.values() if e["state"] in CHARGED}
            charged = sum(e["state"] in CHARGED for e in entries.values())
            new: dict[str, dict] = {}
            for index, text in enumerate(texts):
                question_id, key = f"{call}:{index}", _key(text)
                if entries.get(question_id, {}).get("state") not in {None, "released"}:
                    continue  # the same question_id retried: already counted
                if key in answered:
                    return (
                        "Question refused: it was already answered in this task. "
                        "Reuse the recorded answer instead of asking again."
                    )
                state = "duplicate" if key in pending else "reserved"
                pending.add(key)
                new[question_id] = {"key": key, "state": state}
            charged += sum(entry["state"] == "reserved" for entry in new.values())
            if limit is not None and charged > limit:
                return (
                    f"Question budget exhausted: this task allows {limit} questions "
                    f"({POLICY}). Do not ask in plain text. Record the open item "
                    "under the brief's unresolved_questions so only its affected "
                    "actions are held, and continue independent work."
                )
            now = datetime.now(UTC).isoformat(timespec="seconds")
            for entry in new.values():
                entry.update(session=data["session_id"], at=now)
            if new:
                entries.update(new)
                ledger.update(limit=limit, policy_digest=digest)
                save()
    except QuestionError as error:
        return str(error)
    except OSError, ValueError, RuntimeError, BriefError:
        return LEDGER_UNAVAILABLE
    return None


def _transition(root: Path, data: dict, change) -> None:
    call = _call(data)
    with _ledger(root, data.get("session_id")) as (ledger, _, save):
        entries = ledger["questions"]
        mine = {q: e for q, e in entries.items() if q.startswith(f"{call}:")}
        if mine:
            change(entries, mine)
            save()


def observe(root: Path, data: dict) -> None:
    """Record the observed outcome of an emitted question call."""
    if data.get("tool_name") not in QUESTION_TOOLS:
        return
    event = data.get("hook_event_name")
    response = data.get("tool_response")
    answers = response.get("answers") if isinstance(response, dict) else None
    keys = (
        {_key(text) for text in answers if isinstance(text, str)}
        if event == "PostToolUse" and isinstance(answers, dict)
        else set()
    )

    def change(entries: dict, mine: dict) -> None:
        for entry in mine.values():
            if entry["key"] in keys:
                for other in entries.values():
                    if other["key"] == entry["key"] and other["state"] in CHARGED:
                        other["state"] = "answered"
            elif entry["state"] == "reserved":
                entry["state"] = "unknown"  # shown or failed, answer not observed

    if event in {"PostToolUse", "PostToolUseFailure"}:
        _transition(root, data, change)


def release(root: Path, data: dict) -> None:
    """Free reservations of a call confirmed never to have been emitted."""

    def change(_: dict, mine: dict) -> None:
        for entry in mine.values():
            if entry["state"] == "reserved":
                entry["state"] = "released"

    _transition(root, data, change)


def status(root: Path, session: str) -> dict:
    limit, _ = load_policy(root)
    with _ledger(root, session) as (ledger, task, _):
        states = Counter(e["state"] for e in ledger["questions"].values())
    return {
        "task_id": task["task_id"],
        "generation": task["generation"],
        "limit": limit,
        "charged": sum(states[state] for state in CHARGED),
        "states": dict(states),
    }


def bind_task(root: Path, session: str, task_id: str, generation: int) -> None:
    """Join an existing task ledger, or start a new task on a new request."""
    if (
        not isinstance(task_id, str)
        or not SESSION.fullmatch(task_id)
        or type(generation) is not int
        or generation < 1
    ):
        raise QuestionError("Task binding needs a task id and a generation >= 1.")
    root = root.resolve()
    workspace = _workspace(root)
    target = {"task_id": task_id, "generation": generation}
    with _session_location(root, session) as (directory, name):
        request = _request(root, _load(directory, f"{name}.json"))
        try:
            current = _load(directory, f"{name}.task")
        except FileNotFoundError:
            current = None
        try:
            os.stat(
                f"{_ledger_name(workspace, target)}.json",
                dir_fd=directory,
                follow_symlinks=False,
            )
            exists = True
        except FileNotFoundError:
            exists = False
        if (
            not exists
            and current is not None
            and current.get("request_revision") == request["request_revision"]
        ):
            raise QuestionError(
                "A new task needs a new user request; join the existing task "
                "or continue the current one."
            )
        _save(
            directory,
            f"{name}.task",
            {**target, "request_revision": request["request_revision"]},
        )


def main(argv: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    root = Path.cwd()
    try:
        if len(arguments) == 2 and arguments[0] == "hook":
            data = json.loads(sys.stdin.buffer.read(MAX_BYTES + 1))
            if isinstance(data, dict):
                observe(root, {**data, "hook_event_name": arguments[1]})
            return 0
        if len(arguments) == 2 and arguments[0] == "status":
            print(json.dumps(status(root, arguments[1]), sort_keys=True))
            return 0
        if (
            len(arguments) == 4
            and arguments[0] == "task"
            and re.fullmatch(r"[1-9][0-9]*", arguments[3])
        ):
            bind_task(root, arguments[1], arguments[2], int(arguments[3]))
            print("Task question ledger bound.")
            return 0
    except (QuestionError, BriefError) as error:
        print(str(error), file=sys.stderr)
        return 1
    except OSError, ValueError, RuntimeError:
        print(LEDGER_UNAVAILABLE, file=sys.stderr)
        return 1
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
