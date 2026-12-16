"""Bound source collection in an owned child process."""

import base64
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import sys
import threading
import time
import types
from datetime import datetime
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if not __package__ and (_HERE / "source_fetch.py").is_file():
    __package__ = "_hermes_source_child"
    package = types.ModuleType(__package__)
    package.__path__ = [str(_HERE)]
    sys.modules[__package__] = package

if __package__:
    from . import source_fetch, webhook_transport
    from .home import hermes_home, windows_context_home
else:
    sys.path.insert(0, str(_HERE.parent))
    from publisher import source_fetch

    spec = importlib.util.spec_from_file_location(
        "_hermes_webhook_transport", _HERE / "webhook_transport.py"
    )
    webhook_transport = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = webhook_transport
    spec.loader.exec_module(webhook_transport)

    def windows_context_home():
        return None

    def hermes_home():
        raise Failure("profile_home_mismatch")


TIMEOUT = 90.0
MAX_INPUT = 8192
MAX_WIRE = 3 * 1024 * 1024
_REASONS = frozenset(
    {
        "url",
        "scheme",
        "zone",
        "dns",
        "address",
        "timeout",
        "content_encoding",
        "size",
        "tls",
        "connect",
        "status",
        "redirects",
    }
)
_ENVIRONMENT = (
    "HERMES_HOME",
    "HERMES_DATA_DIR_SUFFIX",
    "HERMES_INTERNAL_ZONE",
    "CRAWL4AI_GATE_URL",
    "SSL_CERT_FILE",
    "SSL_CERT_DIR",
    "HOME",
    "USERPROFILE",
    "LOCALAPPDATA",
    "APPDATA",
    "HOMEDRIVE",
    "HOMEPATH",
    "SYSTEMROOT",
    "SystemRoot",
)


class Failure(Exception):
    pass


def _environment(*, owner_home=None):
    values = {key: os.environ[key] for key in _ENVIRONMENT if key in os.environ}
    scoped = windows_context_home()
    if scoped is not None:
        if owner_home is not None and Path(owner_home) != scoped:
            raise Failure("profile_home_mismatch")
        values["HERMES_HOME"] = str(scoped)
    elif owner_home is not None and Path(owner_home) != hermes_home():
        raise Failure("profile_home_mismatch")
    if any(len(value) > 4096 for value in values.values()):
        raise Failure("invalid_environment")
    if scoped is not None:
        return values  # The trusted override is already absolute; no ambient expansion.
    if "HERMES_HOME" in values:
        home = values["HERMES_HOME"]
        if os.name == "nt":
            home = home.strip()
            if home:
                home = os.path.expandvars(home)
            else:
                return values
        resolved = os.path.join(os.getcwd(), os.path.expanduser(home))
        if not os.path.isabs(resolved):
            raise Failure("invalid_environment")
        if len(resolved) > 4096:
            raise Failure("invalid_environment")
        values = {**values, "HERMES_HOME": resolved}
    return values


def _command(parent_pid):
    executable = (
        getattr(sys, "_base_executable", sys.executable)
        if os.name == "nt"
        else os.path.realpath(sys.executable)
    )
    return [executable, "-I", str(Path(__file__).resolve()), "--child", str(parent_pid)]


def _run(url, timeout=TIMEOUT, *, owner_home=None):
    # Resolve the trusted child home before Job Object creation or any spawn.
    child_env = (
        _environment(owner_home=owner_home)
        if owner_home is not None
        else _environment()
    )
    deadline = time.monotonic() + timeout
    job = None
    process = None
    handlers = {}
    output = []
    errors = []
    finished = threading.Event()

    def read_output():
        try:
            output.append(process.stdout.read(MAX_WIRE + 1))
        except (OSError, ValueError):
            errors.append("transport_protocol")
        finally:
            finished.set()

    def write_input(data):
        try:
            process.stdin.write(data)
            process.stdin.close()
        except (BrokenPipeError, OSError, ValueError):
            errors.append("transport_protocol")

    try:
        if os.name == "nt":
            try:
                job = webhook_transport._winproc().Job()
            except OSError:
                raise Failure("parent_guard_unavailable") from None
        process = subprocess.Popen(
            _command(os.getpid()),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=child_env,
            cwd=webhook_transport._child_directory(),
            close_fds=True,
            **webhook_transport._spawn_options(),
        )
        if job is not None:
            try:
                job.assign(process)
            except OSError:
                raise Failure("parent_guard_unavailable") from None
        request = {"url": url}
        if job is not None:
            request["job"] = job.name
        encoded = json.dumps(request, separators=(",", ":")).encode() + b"\n"
        if len(encoded) > MAX_INPUT:
            raise Failure("request_too_large")
        handlers = webhook_transport._install_termination_handlers(process, job)
        reader = threading.Thread(target=read_output, daemon=True)
        writer = threading.Thread(target=write_input, args=(encoded,), daemon=True)
        reader.start()
        writer.start()
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not finished.wait(remaining):
            raise Failure("timeout")
        if errors or not output:
            raise Failure("transport_protocol")
        if len(output[0]) > MAX_WIRE:
            raise Failure("response_too_large")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Failure("timeout")
        try:
            process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            raise Failure("timeout") from None
        writer.join(timeout=1)
        if writer.is_alive() or errors or process.returncode != 0:
            raise Failure("transport_protocol")
        process.stdout.close()
        return output[0]
    except BaseException:
        if process is not None:
            webhook_transport._kill_owned_process(process, job)
        raise
    finally:
        webhook_transport._restore_termination_handlers(handlers)
        if job is not None:
            job.close()


def fetch(url, *, timeout=TIMEOUT, owner_home=None):
    source_fetch._canonical(url)
    try:
        if not math.isfinite(timeout) or timeout <= 0:
            raise Failure("timeout")
        owner = {"owner_home": owner_home} if owner_home is not None else {}
        raw = _run(url, timeout=timeout, **owner)
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise Failure("transport_protocol")
        if result.get("ok") is False:
            reason = result.get("reason")
            transient = result.get("transient")
            if reason not in _REASONS or type(transient) is not bool:
                raise Failure("transport_protocol")
            raise source_fetch.FetchFailure(reason, transient)
        if (
            set(result)
            != {
                "ok",
                "final_url",
                "status",
                "sha256",
                "fetched_at",
                "content_type",
                "body",
            }
            or result["ok"] is not True
        ):
            raise Failure("transport_protocol")
        body = base64.b64decode(result["body"], validate=True)
        final_url = result["final_url"]
        stamp = datetime.fromisoformat(result["fetched_at"].replace("Z", "+00:00"))
        if (
            not isinstance(final_url, str)
            or source_fetch._canonical(final_url) != final_url
            or type(result["status"]) is not int
            or not 200 <= result["status"] < 300
            or len(body) > source_fetch.MAX_BYTES
            or hashlib.sha256(body).hexdigest() != result["sha256"]
            or not isinstance(result["content_type"], str)
            or len(result["content_type"]) > 4096
            or stamp.tzinfo is None
        ):
            raise Failure("transport_protocol")
        return source_fetch.FetchResult(
            final_url,
            result["status"],
            result["sha256"],
            result["fetched_at"],
            result["content_type"],
            body,
        )
    except source_fetch.FetchFailure:
        raise
    except Failure as error:
        reason = "timeout" if str(error) == "timeout" else "transport_protocol"
        raise source_fetch.FetchFailure(reason, True) from None
    except (OSError, ValueError, TypeError, KeyError, RecursionError, AttributeError):
        raise source_fetch.FetchFailure("transport_protocol", True) from None


def _child_fetch(collection, url):
    home = os.environ.get("HERMES_HOME", "") if os.name == "nt" else ""
    if home.strip():
        return collection._fetch_with_fallback(
            url,
            crawler=lambda source: collection._crawl4ai_fetch(source, token_home=home),
        )
    return collection._fetch_with_fallback(url)


def _child(parent_pid):
    if os.name != "nt":
        webhook_transport._arm_parent_death(parent_pid)
    raw = sys.stdin.buffer.readline(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT or not raw.endswith(b"\n"):
        return 1
    request = json.loads(raw)
    if not isinstance(request, dict) or not isinstance(request.get("url"), str):
        return 1
    if os.name == "nt" and not webhook_transport._winproc().is_member(
        request.get("job")
    ):
        return 1
    if __package__:
        from . import source_collection
    else:
        from publisher import source_collection
    try:
        result = _child_fetch(source_collection, request["url"])
        reply = {
            "ok": True,
            "final_url": result.final_url,
            "status": result.status,
            "sha256": result.sha256,
            "fetched_at": result.fetched_at,
            "content_type": result.content_type,
            "body": base64.b64encode(result.body).decode("ascii"),
        }
    except source_fetch.FetchFailure as error:
        reason = error.reason if error.reason in _REASONS else "connect"
        reply = {"ok": False, "reason": reason, "transient": bool(error.transient)}
    encoded = json.dumps(reply, separators=(",", ":")).encode()
    if len(encoded) > MAX_WIRE:
        return 1
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--child":
            raise ValueError
        raise SystemExit(_child(int(sys.argv[2])))
    except Exception:
        raise SystemExit(1) from None
