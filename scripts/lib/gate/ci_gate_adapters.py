#!/usr/bin/env python3
from __future__ import annotations

import concurrent.futures
import errno
import fcntl
import hashlib
import os
import pathlib
import re
import stat
import subprocess
import sys
import threading
import time
import tomllib
from collections.abc import Mapping
from datetime import UTC, datetime
from types import MappingProxyType

if __package__ in {None, ""}:
    _BOOTSTRAP_ROOT = pathlib.Path(__file__).resolve().parents[3]
    if str(_BOOTSTRAP_ROOT) not in sys.path:
        sys.path.insert(0, str(_BOOTSTRAP_ROOT))

from scripts.lib.gate.ci_gate_evidence import (
    EvidenceError,
    EvidenceStore,
    capture_controller_toolchain,
)

SUBCOMMANDS = (
    "verify-metadata-base",
    "check-diff-hygiene",
    "check-shell-syntax",
    "run-unittest",
    "run-npm",
    "run-opsflow-smtp-npm",
    "check-commit-range",
    "install-playwright",
    "run-zizmor-sarif",
)
_NPM_PREFIX = ("--prefix", "labs/storybook/nextjs")
_NPM_SCRIPTS = {"lint", "typecheck", "build", "build-storybook", "coverage"}
_OPSFLOW_SMTP_COMPONENTS = (
    "infra",
    "07-workflow",
    "n8n",
    "workloads",
    "manifest-outbox-notifier",
    "nodes",
    "OpsflowSmtp",
)
_OPSFLOW_SMTP_NPM_OPERATIONS = MappingProxyType(
    {
        "install": ("ci", "--ignore-scripts", "--no-audit", "--no-fund"),
        "coverage": ("run", "test:coverage"),
        "audit-production": ("audit", "--omit=dev"),
        "pack": ("pack", "--dry-run", "--ignore-scripts", "--json"),
    }
)
_OPSFLOW_SMTP_FROZEN_PACKAGE_INPUTS = (
    (".gitignore",),
    ("OpsflowSmtp.node.ts",),
    ("README.md",),
    ("package-lock.json",),
    ("package.json",),
    ("tests", "README.md"),
    ("tests", "adapter.test.cjs"),
    ("tests", "node.test.cjs"),
    ("tests", "protocol.test.cjs"),
    ("tests", "transport.test.cjs"),
    ("transport.ts",),
    ("tsconfig.json",),
)
_OPSFLOW_SMTP_FROZEN_ROOT_INPUTS = (("scripts", "lib", "gate", "ci_gate_adapters.py"),)
# The structural boundary admits only the two authoritative test roots and
# valid nonempty dotted segments. Exact complete argv admission remains owned
# by the runner, so this grammar does not duplicate the library-domain list.
# A `test_` segment is required, so a bare package name is rejected: it is
# shape-valid but runs no tests, and admitting one would let a batch shrink
# silently. Trailing class or method selectors stay admitted; the full-profile
# coverage test compares module strings, so a narrowed selector fails there.
_UNITTEST_MODULE = re.compile(
    r"(?:tests\.validation|tests\.lib)(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
    r"\.test_[A-Za-z0-9_]+(?:\.[A-Za-z_][A-Za-z0-9_]*)*\Z"
)
_FULL_SHA = re.compile(r"[0-9a-f]{40}\Z")
_SECRET_ENV_SHAPE = re.compile(
    r"(?:SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIAL|AUTH|API_KEY|PRIVATE_KEY)",
    re.IGNORECASE,
)
_MAX_CAPTURE_BYTES = 1024 * 1024
_PROC_FD_ROOT = re.compile(r"/proc/self/fd/([0-9]+)\Z")
_CHILD_TERMINATION_SECONDS = 0.25
_CLEANUP_ERROR_CODES = frozenset(
    {
        "ci-gate-adapter-opsflow-cleanup",
        "ci-gate-adapter-sarif-cleanup",
    }
)


class AdapterError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class _AdoptedRootCleanupError(Exception):
    def __init__(self, owned_root_fd: int) -> None:
        super().__init__()
        self.owned_root_fd = owned_root_fd


def run_adapter(
    root: pathlib.Path,
    argv: tuple[str, ...],
    environ: Mapping[str, str],
) -> int:
    adoption_cleanup_fd: int | None = None
    try:
        canonical_root, owned_root_fd = _adopt_root(root)
    except _AdoptedRootCleanupError as error:
        adoption_cleanup_fd = error.owned_root_fd
    if adoption_cleanup_fd is not None:
        try:
            os.close(adoption_cleanup_fd)
        except BaseException:
            pass
        raise AdapterError(
            "ci-gate-adapter-root-cleanup",
            "the repository root capability could not be cleaned up",
        ) from None
    result: int | None = None
    product_error: BaseException | None = None
    try:
        child_environment = dict(environ)
        child_environment["HYHOME_CI_GATE_ROOT"] = canonical_root.as_posix()
        result = _dispatch_adapter(canonical_root, argv, child_environment)
    except BaseException as error:
        if isinstance(error, AdapterError):
            product_error = error
        elif isinstance(error, Exception):
            product_error = AdapterError(
                "ci-gate-adapter-operation",
                "the adapter operation is unavailable",
            )
        else:
            product_error = error
    root_cleanup_failed = False
    try:
        os.close(owned_root_fd)
    except BaseException:
        root_cleanup_failed = True
    if root_cleanup_failed:
        if (
            isinstance(product_error, AdapterError)
            and product_error.code in _CLEANUP_ERROR_CODES
        ):
            raise product_error
        raise AdapterError(
            "ci-gate-adapter-root-cleanup",
            "the repository root capability could not be cleaned up",
        ) from None
    if product_error is not None:
        try:
            raise product_error
        finally:
            product_error = None
    assert result is not None
    return result


# Admission grammar. The runner asks this module whether an adapter invocation
# is admitted in an execution context, so the gate no longer repeats every test
# module and command tuple. Test coverage is guaranteed separately, by
# comparing the on-disk test modules with the modules the full profile runs.
_ALL_CONTEXTS = frozenset(
    {"local", "pull_request", "push", "push_initial", "workflow_dispatch"}
)
_CI_CONTEXTS = _ALL_CONTEXTS - {"local"}
ADAPTER_CONTEXTS = MappingProxyType(
    {
        "check-diff-hygiene": _ALL_CONTEXTS,
        "check-shell-syntax": _ALL_CONTEXTS,
        "run-unittest": frozenset({"local"}),
        "verify-metadata-base": frozenset({"pull_request", "push"}),
        "check-commit-range": frozenset({"pull_request"}),
        "install-playwright": _CI_CONTEXTS,
        "run-npm": _CI_CONTEXTS,
        "run-opsflow-smtp-npm": _CI_CONTEXTS,
        "run-zizmor-sarif": _CI_CONTEXTS,
    }
)
_NPM_ARGUMENT_SHAPES = frozenset(
    {("audit", "--audit-level=high"), ("ci",)}
    | {("run", script) for script in _NPM_SCRIPTS}
)


def validate_adapter_argv(argv: tuple[str, ...]) -> None:
    """Raise unless argv is a bounded, well-shaped adapter invocation."""

    if not argv or argv[0] not in SUBCOMMANDS:
        raise AdapterError(
            "ci-gate-adapter-command", "the adapter subcommand is not admitted"
        )
    command, arguments = argv[0], argv[1:]
    if command == "run-unittest":
        _unittest_arguments(arguments)
        return
    if command == "run-npm":
        if arguments[-len(_NPM_PREFIX) :] != _NPM_PREFIX:
            _argument_error()
        if arguments[: -len(_NPM_PREFIX)] not in _NPM_ARGUMENT_SHAPES:
            _argument_error()
        return
    if command == "run-opsflow-smtp-npm":
        if len(arguments) != 1 or arguments[0] not in _OPSFLOW_SMTP_NPM_OPERATIONS:
            _argument_error()
        return
    if arguments:
        _argument_error()


def _unittest_arguments(
    arguments: tuple[str, ...],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if len(arguments) < 2 or arguments[-1] != "-v":
        _argument_error()
    values = arguments[:-1]
    delimiter = "--optional-runtime-skips"
    if values.count(delimiter) > 1:
        _argument_error()
    boundary = values.index(delimiter) if delimiter in values else len(values)
    modules, scopes = values[:boundary], values[boundary + 1 :]
    if not modules or len(modules) != len(set(modules)):
        _argument_error()
    if any(_UNITTEST_MODULE.fullmatch(module) is None for module in modules):
        _argument_error()
    if delimiter in values and (not scopes or len(scopes) != len(set(scopes))):
        _argument_error()
    for scope in scopes:
        module, _, class_name = scope.rpartition(".")
        # An opt-in scope is one exact class in a selected full module, never a
        # package, narrowed method selector, or prefix shared by other classes.
        if (
            module not in modules
            or not module.rsplit(".", 1)[-1].startswith("test_")
            or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", class_name) is None
        ):
            _argument_error()
    return modules, scopes


def _validate_unittest_skips(output: bytes, scopes: tuple[str, ...]) -> None:
    receipts: list[tuple[bytes, bytes]] = []
    malformed = False
    lines = output.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        same_line = re.fullmatch(rb"\w+ \(([A-Za-z0-9_.]+)\) \.\.\. (.+)", line)
        if same_line is not None:
            receipts.append((same_line.group(1), same_line.group(2)))
            index += 1
            continue
        header = re.fullmatch(rb"\w+ \(([A-Za-z0-9_.]+)\)", line)
        if header is not None:
            continuation = (
                re.fullmatch(rb".+ \.\.\. (.+)", lines[index + 1])
                if index + 1 < len(lines)
                else None
            )
            if continuation is None:
                malformed = True
                index += 1
                continue
            receipts.append((header.group(1), continuation.group(1)))
            index += 2
            continue
        if re.fullmatch(rb".+ \.\.\. (.+)", line) is not None:
            malformed = True
        index += 1
    skipped = [
        test_id for test_id, status in receipts if status.startswith(b"skipped ")
    ]
    counts = re.findall(rb"(?m)^OK \(.*skipped=([0-9]+).*\)$", output)
    count = int(counts[0]) if len(counts) == 1 else 0
    allowed = {scope.encode("ascii") for scope in scopes}
    observed = {test_id.rsplit(b".", 1)[0] for test_id, _ in receipts}
    if (
        malformed
        or len(counts) > 1
        or count != len(skipped)
        or len(set(skipped)) != len(skipped)
        or any(test_id.rsplit(b".", 1)[0] not in allowed for test_id in skipped)
        or not allowed.issubset(observed)
    ):
        raise AdapterError(
            "ci-gate-adapter-tests-skipped",
            "unittest skips must match the declared optional runtime classes",
        )


def _validate_unittest_summary(output: bytes) -> None:
    summaries = re.findall(rb"(?m)^Ran ([0-9]+) tests? in [0-9.]+s$", output)
    if len(summaries) != 1 or int(summaries[0]) == 0:
        raise AdapterError(
            "ci-gate-adapter-test-count",
            "the required unittest gate must execute at least one test",
        )


def _emit_unittest_payload(stdout: bytes, stderr: bytes) -> None:
    sys.stdout.write(stdout.decode("utf-8", errors="replace"))
    sys.stdout.flush()
    sys.stderr.write(stderr.decode("utf-8", errors="replace"))
    sys.stderr.flush()


_MAX_UNITTEST_WORKERS = 4


def _run_unittest_selectors(
    root: pathlib.Path,
    modules: tuple[str, ...],
    optional_scopes: tuple[str, ...],
    environ: Mapping[str, str],
) -> int:
    markers = tuple(
        f"ci-gate-adapter: starting unittest selector {module}\n" for module in modules
    )
    if len(markers[0].encode("ascii")) > _MAX_CAPTURE_BYTES:
        raise AdapterError(
            "ci-gate-adapter-output",
            "the adapter output is invalid",
        )
    captured = {"stdout": 0, "stderr": 0}
    returncode = 0

    def _begin_marker(marker: str) -> None:
        captured["stdout"] += len(marker.encode("ascii"))
        if captured["stdout"] > _MAX_CAPTURE_BYTES:
            raise AdapterError(
                "ci-gate-adapter-output",
                "the adapter output is invalid",
            )
        sys.stdout.write(marker)
        sys.stdout.flush()

    def _finish_result(module: str, result: subprocess.CompletedProcess[bytes]) -> None:
        nonlocal returncode
        stdout = result.stdout or b""
        stderr = result.stderr or b""
        captured["stdout"] += len(stdout)
        captured["stderr"] += len(stderr)
        if any(size > _MAX_CAPTURE_BYTES for size in captured.values()):
            raise AdapterError(
                "ci-gate-adapter-output",
                "the adapter output is invalid",
            )
        _emit_unittest_payload(stdout, stderr)
        if result.returncode != 0:
            if returncode == 0:
                returncode = _returncode(result)
            return
        _validate_unittest_summary(stderr)
        module_scopes = tuple(
            scope for scope in optional_scopes if scope.rpartition(".")[0] == module
        )
        _validate_unittest_skips(stderr, module_scopes)

    worker_count = min(
        _MAX_UNITTEST_WORKERS,
        len(modules),
        max(2, (os.cpu_count() or 2) // 2),
    )
    if worker_count > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as pool:
            futures = [
                pool.submit(
                    _run_child,
                    ("python3", "-m", "unittest", module, "-v"),
                    root=root,
                    environ=environ,
                    capture_output=True,
                )
                for module in modules
            ]
            for module, marker, future in zip(modules, markers, futures, strict=True):
                _begin_marker(marker)
                _finish_result(module, future.result())
    else:
        for module, marker in zip(modules, markers, strict=True):
            _begin_marker(marker)
            result = _run_child(
                ("python3", "-m", "unittest", module, "-v"),
                root=root,
                environ=environ,
                capture_output=True,
            )
            _finish_result(module, result)
    return returncode


def admits_adapter_invocation(argv: tuple[str, ...], context: str) -> bool:
    """Return whether this adapter invocation is admitted in `context`."""

    try:
        validate_adapter_argv(argv)
    except AdapterError:
        return False
    return context in ADAPTER_CONTEXTS.get(argv[0], frozenset())


def _dispatch_adapter(
    canonical_root: pathlib.Path,
    argv: tuple[str, ...],
    environ: Mapping[str, str],
) -> int:
    _validate_environment(environ)
    if not argv or argv[0] not in SUBCOMMANDS:
        raise AdapterError(
            "ci-gate-adapter-command",
            "the adapter subcommand is not admitted",
        )
    command, arguments = argv[0], argv[1:]
    if command == "verify-metadata-base":
        _no_arguments(arguments)
        return _verify_metadata_base(canonical_root, environ)
    if command == "check-diff-hygiene":
        _no_arguments(arguments)
        base_present = bool(environ.get("PR_BASE_SHA"))
        head_present = bool(environ.get("PR_HEAD_SHA"))
        if base_present or head_present:
            _, head, common = _authenticated_pull_request_range(canonical_root, environ)
            diff_range = f"{common}..{head}"
        else:
            diff_range = None
        return _returncode(
            _run_child(
                (
                    ("git", "diff", "--check", diff_range)
                    if diff_range is not None
                    else ("git", "diff", "--check")
                ),
                root=canonical_root,
                environ=_git_environment(environ),
            )
        )
    if command == "check-shell-syntax":
        _no_arguments(arguments)
        return _check_shell_syntax(canonical_root, environ)
    if command == "run-unittest":
        modules, optional_scopes = _unittest_arguments(arguments)
        return _run_unittest_selectors(
            canonical_root, modules, optional_scopes, environ
        )
    if command == "run-npm":
        npm_arguments = _npm_arguments(arguments)
        return _returncode(
            _run_child(
                ("npm", *npm_arguments),
                root=canonical_root,
                environ=environ,
            )
        )
    if command == "run-opsflow-smtp-npm":
        if len(arguments) != 1 or arguments[0] not in _OPSFLOW_SMTP_NPM_OPERATIONS:
            _argument_error()
        return _run_opsflow_smtp_npm(canonical_root, arguments[0], environ)
    if command == "check-commit-range":
        _no_arguments(arguments)
        return _check_commit_range(canonical_root, environ)
    if command == "install-playwright":
        _no_arguments(arguments)
        return _returncode(
            _run_child(
                (
                    "npx",
                    "--prefix",
                    "labs/storybook/nextjs",
                    "playwright",
                    "install",
                    "chromium",
                    # Hosted runner images ship Chromium's system libraries,
                    # so no apt step depends on Ubuntu mirror availability.
                ),
                root=canonical_root,
                environ=environ,
            )
        )
    if command == "run-zizmor-sarif":
        _no_arguments(arguments)
        return _run_zizmor_sarif(canonical_root, environ)
    raise AssertionError("closed adapter dispatch is incomplete")


def main(argv: list[str] | None = None) -> int:
    arguments = tuple(sys.argv[1:] if argv is None else argv)
    root_value = os.environ.get("HYHOME_CI_GATE_ROOT")
    root = (
        pathlib.Path(root_value)
        if root_value
        else pathlib.Path(__file__).resolve().parents[3]
    )
    try:
        return run_adapter(root, arguments, os.environ)
    except AdapterError as error:
        print(f"FAIL [{error.code}]: {error.message}", file=sys.stderr)
        return 2


def _run_child(
    argv: tuple[str, ...],
    *,
    root: pathlib.Path,
    environ: Mapping[str, str],
    capture_output: bool = False,
    stdout: int | None = None,
) -> subprocess.CompletedProcess[bytes]:
    pass_fds = _root_pass_fds(root)
    if not capture_output and stdout is None:
        try:
            return subprocess.run(
                list(argv),
                cwd=root,
                env=dict(environ),
                shell=False,
                check=False,
                pass_fds=pass_fds,
            )
        except OSError:
            raise AdapterError(
                "ci-gate-adapter-child-exec",
                "the child process is unavailable",
            ) from None
    keyword_arguments: dict[str, object] = {
        "cwd": root,
        "env": dict(environ),
        "shell": False,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "pass_fds": pass_fds,
    }
    try:
        process = subprocess.Popen(  # type: ignore[arg-type]
            list(argv),
            **keyword_arguments,
        )
    except OSError:
        raise AdapterError(
            "ci-gate-adapter-child-exec",
            "the child process is unavailable",
        ) from None
    streams = {
        "stdout": process.stdout,
        "stderr": process.stderr,
    }
    captured = {"stdout": bytearray(), "stderr": bytearray()}
    overflow = threading.Event()
    read_error = threading.Event()

    def drain(name: str) -> None:
        stream = streams[name]
        if stream is None:
            return
        try:
            while True:
                chunk = os.read(stream.fileno(), 65536)
                if not chunk:
                    return
                if len(captured[name]) + len(chunk) > _MAX_CAPTURE_BYTES:
                    overflow.set()
                    return
                captured[name].extend(chunk)
        except OSError:
            read_error.set()

    readers = tuple(
        threading.Thread(
            target=drain,
            args=(name,),
            daemon=True,
        )
        for name in streams
    )
    try:
        for reader in readers:
            reader.start()
        while process.poll() is None:
            if overflow.is_set() or read_error.is_set():
                _terminate_child(process)
                break
            time.sleep(0.01)
        for reader in readers:
            reader.join(timeout=_CHILD_TERMINATION_SECONDS)
        if any(reader.is_alive() for reader in readers):
            _terminate_child(process)
            raise AdapterError(
                "ci-gate-adapter-output",
                "the adapter output is invalid",
            )
        if overflow.is_set():
            raise AdapterError(
                "ci-gate-adapter-output",
                "the adapter output is invalid",
            )
        if read_error.is_set():
            raise AdapterError(
                "ci-gate-adapter-child-exec",
                "the child process is unavailable",
            )
        returncode = process.wait()
        stdout_payload = bytes(captured["stdout"])
        stderr_payload = bytes(captured["stderr"])
        if stdout is not None:
            try:
                _write_all(stdout, stdout_payload)
            except OSError:
                raise AdapterError(
                    "ci-gate-adapter-output",
                    "the adapter output is unavailable",
                ) from None
        return subprocess.CompletedProcess(
            argv,
            returncode,
            stdout_payload,
            stderr_payload,
        )
    except OSError:
        _terminate_child(process)
        raise AdapterError(
            "ci-gate-adapter-child-exec",
            "the child process is unavailable",
        ) from None
    finally:
        for stream in streams.values():
            if stream is not None:
                stream.close()


def _terminate_child(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    try:
        process.terminate()
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=_CHILD_TERMINATION_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def _adopt_root(root: pathlib.Path) -> tuple[pathlib.Path, int]:
    candidate = pathlib.Path(root)
    match = _PROC_FD_ROOT.fullmatch(candidate.as_posix())
    if match is not None:
        inherited_fd = int(match.group(1))
        try:
            metadata = os.fstat(inherited_fd)
        except (OSError, ValueError):
            raise AdapterError(
                "ci-gate-adapter-root",
                "the repository root descriptor is unavailable",
            ) from None
        if not stat.S_ISDIR(metadata.st_mode):
            raise AdapterError(
                "ci-gate-adapter-root",
                "the repository root descriptor is invalid",
            )
        try:
            owned_fd = fcntl.fcntl(
                inherited_fd,
                fcntl.F_DUPFD_CLOEXEC,
                3,
            )
        except OSError:
            raise AdapterError(
                "ci-gate-adapter-root",
                "the repository root descriptor is unavailable",
            ) from None
        inherited_cleanup_failed = False
        try:
            os.close(inherited_fd)
        except BaseException:
            inherited_cleanup_failed = True
        if inherited_cleanup_failed:
            raise _AdoptedRootCleanupError(owned_fd) from None
        return pathlib.Path(f"/proc/self/fd/{owned_fd}"), owned_fd
    try:
        resolved = candidate.resolve(strict=True)
    except OSError:
        raise AdapterError(
            "ci-gate-adapter-root",
            "the repository root is unavailable",
        ) from None
    if (
        not candidate.is_absolute()
        or resolved != candidate
        or candidate.is_symlink()
        or not candidate.is_dir()
    ):
        raise AdapterError(
            "ci-gate-adapter-root",
            "the repository root must be canonical",
        )
    owned_fd = _open_root(candidate)
    return pathlib.Path(f"/proc/self/fd/{owned_fd}"), owned_fd


def _root_pass_fds(root: pathlib.Path) -> tuple[int, ...]:
    match = _PROC_FD_ROOT.fullmatch(pathlib.Path(root).as_posix())
    if match is None:
        return ()
    descriptor = int(match.group(1))
    try:
        metadata = os.fstat(descriptor)
    except OSError:
        raise AdapterError(
            "ci-gate-adapter-root",
            "the repository root descriptor is unavailable",
        ) from None
    if not stat.S_ISDIR(metadata.st_mode):
        raise AdapterError(
            "ci-gate-adapter-root",
            "the repository root descriptor is invalid",
        )
    return (descriptor,)


def _owned_root_descriptor(root: pathlib.Path) -> int:
    descriptors = _root_pass_fds(root)
    if len(descriptors) != 1:
        raise AdapterError(
            "ci-gate-adapter-root",
            "the repository root descriptor is unavailable",
        )
    return descriptors[0]


def _validate_environment(environ: Mapping[str, str]) -> None:
    if not environ.get("PATH"):
        raise AdapterError(
            "ci-gate-adapter-environment",
            "the adapter environment is not admitted",
        )
    if any(_SECRET_ENV_SHAPE.search(key) for key in environ):
        raise AdapterError(
            "ci-gate-adapter-environment",
            "the adapter environment is not admitted",
        )


def _git_environment(environ: Mapping[str, str]) -> dict[str, str]:
    result = {
        key: value for key, value in environ.items() if not key.startswith("GIT_")
    }
    result["GIT_CONFIG_NOSYSTEM"] = "1"
    result["GIT_CONFIG_GLOBAL"] = "/dev/null"
    return result


def _no_arguments(arguments: tuple[str, ...]) -> None:
    if arguments:
        _argument_error()


def _argument_error() -> None:
    raise AdapterError(
        "ci-gate-adapter-arguments",
        "the adapter arguments do not match the closed grammar",
    )


def _returncode(result: subprocess.CompletedProcess[bytes]) -> int:
    return int(result.returncode)


def _verify_metadata_base(
    root: pathlib.Path,
    environ: Mapping[str, str],
) -> int:
    base = environ.get("TEMPLATE_GATE_BASE", "")
    if _FULL_SHA.fullmatch(base) is None:
        raise AdapterError(
            "ci-gate-adapter-metadata-base",
            "the metadata comparison base is invalid",
        )
    git_environment = _git_environment(environ)
    first = _run_child(
        ("git", "cat-file", "-e", f"{base}^{{commit}}"),
        root=root,
        environ=git_environment,
    )
    if first.returncode != 0:
        return int(first.returncode)
    return _returncode(
        _run_child(
            ("git", "merge-base", "HEAD", base),
            root=root,
            environ=git_environment,
        )
    )


def _check_shell_syntax(
    root: pathlib.Path,
    environ: Mapping[str, str],
) -> int:
    result = _run_child(
        (
            "git",
            "ls-files",
            "-z",
            "--",
            "scripts/**/*.sh",
            ".claude/hooks/*.sh",
        ),
        root=root,
        environ=_git_environment(environ),
        capture_output=True,
    )
    if result.returncode != 0:
        return int(result.returncode)
    payload = result.stdout or b""
    if len(payload) > _MAX_CAPTURE_BYTES:
        raise AdapterError(
            "ci-gate-adapter-output",
            "the tracked shell path list is invalid",
        )
    try:
        paths = tuple(
            item.decode("utf-8", errors="strict")
            for item in payload.rstrip(b"\0").split(b"\0")
            if item
        )
    except UnicodeDecodeError:
        raise AdapterError(
            "ci-gate-adapter-output",
            "the tracked shell path list is invalid",
        ) from None
    if any(
        pathlib.PurePosixPath(path).is_absolute()
        or ".." in pathlib.PurePosixPath(path).parts
        or not (
            (path.startswith("scripts/") and path.endswith(".sh"))
            or (path.startswith(".claude/hooks/") and path.endswith(".sh"))
        )
        for path in paths
    ):
        raise AdapterError(
            "ci-gate-adapter-output",
            "the tracked shell path list is invalid",
        )
    for path in paths:
        result = _returncode(
            _run_child(
                ("bash", "-n", path),
                root=root,
                environ=environ,
            )
        )
        if result != 0:
            return result
    return 0


def _npm_arguments(arguments: tuple[str, ...]) -> tuple[str, ...]:
    admitted = {
        ("audit", "--audit-level=high", *_NPM_PREFIX),
        ("ci", *_NPM_PREFIX),
        *{("run", script, *_NPM_PREFIX) for script in _NPM_SCRIPTS},
    }
    if arguments not in admitted:
        _argument_error()
    return arguments


def _run_opsflow_smtp_npm(
    root: pathlib.Path,
    operation: str,
    environ: Mapping[str, str],
) -> int:
    npm_arguments = _OPSFLOW_SMTP_NPM_OPERATIONS.get(operation)
    if npm_arguments is None:
        _argument_error()
    descriptors: list[int] = []
    current_fd = _owned_root_descriptor(root)
    try:
        for component in _OPSFLOW_SMTP_COMPONENTS:
            current_fd = os.open(
                component,
                os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_DIRECTORY,
                dir_fd=current_fd,
            )
            descriptors.append(current_fd)
    except OSError:
        if _close_opsflow_descriptors(descriptors):
            raise AdapterError(
                "ci-gate-adapter-opsflow-cleanup",
                "the Opsflow SMTP package capability could not be cleaned up",
            ) from None
        raise AdapterError(
            "ci-gate-adapter-opsflow-cwd",
            "the fixed Opsflow SMTP package directory is unavailable",
        ) from None

    product_error: BaseException | None = None
    result: int | None = None
    package_root = pathlib.Path(f"/proc/self/fd/{descriptors[-1]}")
    frozen_inputs: tuple[tuple[str, bytes], ...] | None = None
    try:
        if operation == "coverage":
            frozen_inputs = _snapshot_opsflow_inputs(
                _owned_root_descriptor(root), descriptors[-1]
            )
        child_environment = dict(environ)
        child_environment.pop("HYHOME_CI_GATE_ROOT", None)
        result = _returncode(
            _run_child(
                ("npm", *npm_arguments),
                root=package_root,
                environ=child_environment,
            )
        )
        if operation == "coverage" and frozen_inputs != _snapshot_opsflow_inputs(
            _owned_root_descriptor(root), descriptors[-1]
        ):
            raise AdapterError(
                "ci-gate-adapter-opsflow-mutation",
                "the coverage operation changed a frozen source input",
            )
    except BaseException as error:
        product_error = error

    if _close_opsflow_descriptors(descriptors):
        raise AdapterError(
            "ci-gate-adapter-opsflow-cleanup",
            "the Opsflow SMTP package capability could not be cleaned up",
        ) from None
    if product_error is not None:
        try:
            raise product_error
        finally:
            product_error = None
    assert result is not None
    return result


def _close_opsflow_descriptors(descriptors: list[int]) -> bool:
    failed = False
    for descriptor in reversed(descriptors):
        try:
            os.close(descriptor)
        except BaseException:
            failed = True
    return failed


def _snapshot_opsflow_inputs(
    root_fd: int,
    package_fd: int,
) -> tuple[tuple[str, bytes], ...]:
    inputs = tuple(
        (
            f"package/{'/'.join(relative)}",
            _hash_opsflow_input(package_fd, relative),
        )
        for relative in _OPSFLOW_SMTP_FROZEN_PACKAGE_INPUTS
    ) + tuple(
        (
            f"repository/{'/'.join(relative)}",
            _hash_opsflow_input(root_fd, relative),
        )
        for relative in _OPSFLOW_SMTP_FROZEN_ROOT_INPUTS
    )
    return inputs


def _hash_opsflow_input(root_fd: int, components: tuple[str, ...]) -> bytes:
    descriptors: list[int] = []
    current_fd = root_fd
    try:
        for component in components[:-1]:
            current_fd = os.open(
                component,
                os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_DIRECTORY,
                dir_fd=current_fd,
            )
            descriptors.append(current_fd)
        input_fd = os.open(
            components[-1],
            os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW,
            dir_fd=current_fd,
        )
        descriptors.append(input_fd)
        if not stat.S_ISREG(os.fstat(input_fd).st_mode):
            raise OSError(errno.EINVAL, "input is not regular")
        digest = hashlib.sha256(_read_bounded(input_fd)).digest()
    except OSError:
        if _close_opsflow_descriptors(descriptors):
            raise AdapterError(
                "ci-gate-adapter-opsflow-cleanup",
                "the Opsflow SMTP input capability could not be cleaned up",
            ) from None
        raise AdapterError(
            "ci-gate-adapter-opsflow-input",
            "a frozen Opsflow SMTP source input is unavailable",
        ) from None
    if _close_opsflow_descriptors(descriptors):
        raise AdapterError(
            "ci-gate-adapter-opsflow-cleanup",
            "the Opsflow SMTP input capability could not be cleaned up",
        ) from None
    return digest


def _load_commit_contract(
    root: pathlib.Path,
) -> tuple[re.Pattern[str], int, frozenset[str], tuple[str, ...]]:
    root_fd = _owned_root_descriptor(root)
    descriptor = -1
    result: tuple[re.Pattern[str], int, frozenset[str], tuple[str, ...]] | None = None
    failed = False
    try:
        try:
            descriptor = os.open(
                ".cz.toml",
                os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=root_fd,
            )
            metadata = os.fstat(descriptor)
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_size > _MAX_CAPTURE_BYTES
            ):
                raise ValueError
            document = tomllib.loads(_read_bounded(descriptor).decode("utf-8"))
            commitizen = document["tool"]["commitizen"]
            customize = commitizen["customize"]
            message_length_limit = commitizen["message_length_limit"]
            change_type_map = customize["change_type_map"]
            allowed_prefixes = commitizen["allowed_prefixes"]
            if not isinstance(allowed_prefixes, list) or any(
                not isinstance(prefix, str) or not prefix for prefix in allowed_prefixes
            ):
                raise ValueError
            if (
                commitizen["name"] != "cz_customize"
                or type(message_length_limit) is not int
                or message_length_limit < 1
                or not isinstance(change_type_map, dict)
                or not change_type_map
            ):
                raise ValueError
            change_types = frozenset(change_type_map)
            if any(
                re.fullmatch(r"[a-z][a-z0-9-]*", change_type) is None
                or not isinstance(label, str)
                for change_type, label in change_type_map.items()
            ):
                raise ValueError
            questions = customize["questions"]
            type_question = next(
                question
                for question in questions
                if question.get("name") == "change_type"
            )
            if {choice["value"] for choice in type_question["choices"]} != change_types:
                raise ValueError
            result = (
                re.compile(customize["schema_pattern"]),
                message_length_limit,
                change_types,
                tuple(allowed_prefixes),
            )
        except (
            AttributeError,
            KeyError,
            OSError,
            StopIteration,
            TypeError,
            UnicodeError,
            ValueError,
            re.error,
        ):
            failed = True
    finally:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                failed = True
    if failed or result is None:
        raise AdapterError(
            "ci-gate-adapter-git-flow",
            "the pull request identity does not match policy",
        ) from None
    return result


def _check_commit_range(root: pathlib.Path, environ: Mapping[str, str]) -> int:
    _, message_length_limit, _, merge_prefixes = _load_commit_contract(root)
    base, head, _ = _authenticated_pull_request_range(root, environ)
    # commitizen exempts any message that starts with an allowed prefix before
    # the schema and length checks; only a real merge (2+ parents) may use it.
    listing = _run_child(
        ("git", "log", "--no-merges", "--format=%B%x00", f"{base}..{head}"),
        root=root,
        environ=environ,
        capture_output=True,
    )
    if listing.returncode != 0:
        raise AdapterError(
            "ci-gate-adapter-pull-request-range",
            "the pull request history could not be verified",
        )
    # commitizen tests %s (Git joins the first paragraph's lines) plus %b after
    # strip(); %B lstripped and whitespace-collapsed are supersets of that view.
    if any(
        text.startswith(merge_prefixes)
        for message in listing.stdout.decode("utf-8", errors="replace").split("\0")
        for text in (message.lstrip(), re.sub(r"\s+", " ", message).strip())
    ):
        sys.stderr.write(
            "FAIL: a single-parent commit uses a merge-message prefix; "
            "the prefix is reserved for real merge commits\n"
        )
        return 1
    result = _run_child(
        (
            "cz",
            "check",
            "--rev-range",
            f"{base}..{head}",
            "--message-length-limit",
            str(message_length_limit),
        ),
        root=root,
        environ=environ,
    )
    return _returncode(result)


def _authenticated_pull_request_range(
    root: pathlib.Path, environ: Mapping[str, str]
) -> tuple[str, str, str]:
    base = environ.get("PR_BASE_SHA", "")
    head = environ.get("PR_HEAD_SHA", "")
    if (
        any(
            re.fullmatch(r"[0-9a-f]{40}", revision) is None or revision == "0" * 40
            for revision in (base, head)
        )
        or base == head
    ):
        raise AdapterError(
            "ci-gate-adapter-pull-request-range",
            "the authenticated pull request revisions are unavailable",
        )
    git_environment = _git_environment(environ)
    parents = _captured_git_line(
        ("git", "rev-list", "--parents", "--max-count=1", "HEAD"),
        root,
        git_environment,
    ).split()
    if (
        len(parents) != 3
        or any(_FULL_SHA.fullmatch(revision) is None for revision in parents)
        or parents[1:] != [base, head]
    ):
        raise AdapterError(
            "ci-gate-adapter-pull-request-range",
            "the checkout is not the authenticated pull request merge",
        )
    common = _captured_git_line(
        ("git", "merge-base", base, head), root, git_environment
    )
    count = _captured_git_line(
        ("git", "rev-list", "--count", f"{base}..{head}"),
        root,
        git_environment,
    )
    if (
        _FULL_SHA.fullmatch(common) is None
        or not count.isascii()
        or not count.isdigit()
    ):
        raise AdapterError(
            "ci-gate-adapter-pull-request-range",
            "the pull request history is unavailable",
        )
    if int(count) < 1:
        raise AdapterError(
            "ci-gate-adapter-pull-request-range",
            "the pull request commit range is empty",
        )
    return base, head, common


def _captured_git_line(
    argv: tuple[str, ...], root: pathlib.Path, environ: Mapping[str, str]
) -> str:
    result = _run_child(
        argv,
        root=root,
        environ=environ,
        capture_output=True,
    )
    if result.returncode != 0:
        raise AdapterError(
            "ci-gate-adapter-pull-request-range",
            "the pull request history could not be verified",
        )
    try:
        value = result.stdout.decode("ascii", errors="strict").strip()
    except UnicodeDecodeError:
        value = ""
    if not value or "\n" in value or "\r" in value:
        raise AdapterError(
            "ci-gate-adapter-pull-request-range",
            "the pull request history could not be verified",
        )
    return value


def _run_zizmor_sarif(
    root: pathlib.Path,
    environ: Mapping[str, str],
) -> int:
    root_fd = _owned_root_descriptor(root)
    output_fd = -1
    created = False
    evidence_store: EvidenceStore | None = None
    evidence_started = datetime.now(UTC)
    evidence_started_monotonic = time.monotonic()
    result_code: int | None = None
    product_error: BaseException | None = None
    evidence_open = False
    try:
        evidence_store = _create_main_security_evidence(root, root_fd, environ)
        if evidence_store is not None:
            evidence_store.initialize_result(
                runtime_observation={
                    "node": {
                        "status": "NOT_SELECTED",
                        "version": None,
                        "sha256": None,
                    }
                }
            )
            evidence_store.mark_started(
                "leaf.zizmor",
                started_at_utc=_evidence_timestamp(evidence_started),
            )
            evidence_open = True
        try:
            output_fd = os.open(
                "results.sarif",
                os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW,
                0o600,
                dir_fd=root_fd,
            )
            created = True
        except OSError:
            raise AdapterError(
                "ci-gate-adapter-sarif-output",
                "the SARIF output is unavailable",
            ) from None
        result = _run_child(
            (
                "zizmor",
                "--format",
                "sarif",
                ".",
            ),
            root=root,
            environ=environ,
            stdout=output_fd,
        )
        result_code = int(result.returncode)
        if evidence_store is not None:
            ended = datetime.now(UTC)
            artifact = _sarif_artifact(output_fd) if result_code == 0 else None
            evidence_open = False
            evidence_store.mark_terminal(
                "leaf.zizmor",
                status="PASS" if result_code == 0 else "FAIL",
                exit_code=result_code,
                ended_at_utc=_evidence_timestamp(ended),
                duration_ms=max(
                    0,
                    round((time.monotonic() - evidence_started_monotonic) * 1000),
                ),
                reason=None if result_code == 0 else "NONZERO_EXIT",
                artifact=artifact,
            )
            evidence_store.finalize(blocked_reason="blocked_by_prior")
    except EvidenceError as error:
        if result_code in {None, 0}:
            product_error = AdapterError(
                "ci-gate-adapter-evidence",
                f"the execution evidence is unavailable: {error}",
            )
    except BaseException as error:
        product_error = (
            AdapterError(
                "ci-gate-adapter-sarif-output",
                "the SARIF output is unavailable",
            )
            if isinstance(error, OSError)
            else error
        )
        if evidence_store is not None and evidence_open:
            try:
                evidence_store.mark_terminal(
                    "leaf.zizmor",
                    status="ERROR",
                    exit_code=1,
                    ended_at_utc=_evidence_timestamp(datetime.now(UTC)),
                    duration_ms=max(
                        0,
                        round((time.monotonic() - evidence_started_monotonic) * 1000),
                    ),
                    reason=(
                        "CANCELLED"
                        if isinstance(error, (KeyboardInterrupt, SystemExit))
                        else "CONTROLLER_ERROR"
                    ),
                )
                evidence_store.finalize(blocked_reason="blocked_by_prior")
            except EvidenceError:
                pass

    evidence_close_failed = False
    if evidence_store is not None:
        try:
            evidence_store.close()
        except OSError:
            evidence_close_failed = True
    if evidence_close_failed and product_error is None and result_code in {None, 0}:
        product_error = AdapterError(
            "ci-gate-adapter-evidence",
            "the execution evidence could not be closed",
        )

    output_cleanup_failed = False
    if output_fd >= 0:
        try:
            os.close(output_fd)
        except OSError:
            output_cleanup_failed = True

    unlink_cleanup_failed = False
    if created and (
        product_error is not None or result_code != 0 or output_cleanup_failed
    ):
        try:
            os.unlink("results.sarif", dir_fd=root_fd)
        except OSError:
            unlink_cleanup_failed = True

    if output_cleanup_failed or unlink_cleanup_failed:
        raise AdapterError(
            "ci-gate-adapter-sarif-cleanup",
            "the SARIF output could not be cleaned up",
        ) from None
    if product_error is not None:
        try:
            raise product_error
        finally:
            product_error = None
    assert result_code is not None
    return result_code


def _evidence_timestamp(value: datetime) -> str:
    return (
        value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")
    )


def _create_main_security_evidence(
    root: pathlib.Path,
    root_fd: int,
    environ: Mapping[str, str],
) -> EvidenceStore | None:
    directory = environ.get("CI_GATE_EVIDENCE_DIR", "")
    if not directory:
        return None
    source_path = "scripts/lib/gate/ci_gate_adapters.py"
    source_fd = -1
    try:
        source_fd = os.open(
            source_path,
            os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW,
            dir_fd=root_fd,
        )
        metadata = os.fstat(source_fd)
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            raise EvidenceError("main security source must be a regular file")
        source_bytes = _read_bounded(source_fd)
        source_sha256 = hashlib.sha256(source_bytes).hexdigest()
    except OSError as error:
        raise EvidenceError("main security source is unavailable") from error
    finally:
        if source_fd >= 0:
            os.close(source_fd)
    git_object = _tracked_source_object(root, source_path, environ)
    actual_object = hashlib.sha1(  # Git object identity, not a security digest.
        f"blob {len(source_bytes)}\0".encode("ascii") + source_bytes,
        usedforsecurity=False,
    ).hexdigest()
    if actual_object != git_object:
        raise EvidenceError("main security source differs from its tracked object")
    input_sha = environ.get("GITHUB_SHA", "")
    identity = {
        "event_name": environ.get("GITHUB_EVENT_NAME", ""),
        "profile": "main-security",
        "execution_context": "push",
        "input_sha": input_sha,
        "base_sha": "NOT_AVAILABLE",
        "head_sha": input_sha,
        "run_id": environ.get("GITHUB_RUN_ID", ""),
        "run_attempt": environ.get("GITHUB_RUN_ATTEMPT", ""),
        "job": environ.get("GITHUB_JOB", ""),
    }
    rows = (
        {
            "gate_id": "leaf.zizmor",
            "argv": [source_path, "run-zizmor-sarif"],
            "selection_reason": "workflow:main-security",
            "environment_keys": ["CI", "GITHUB_ACTIONS"],
            "source": {
                "path": source_path,
                "sha256": source_sha256,
                "git_object": git_object,
                "size_bytes": metadata.st_size,
            },
            "tool_image_digest": "NOT_AVAILABLE",
        },
    )
    return EvidenceStore.create(
        pathlib.Path(directory),
        identity=identity,
        rows=rows,
        retention_days=14,
        toolchain=capture_controller_toolchain(root, environ, node_selected=False),
    )


def _tracked_source_object(
    root: pathlib.Path,
    source_path: str,
    environ: Mapping[str, str],
) -> str:
    git_path = pathlib.Path(environ.get("TRUSTED_GIT_PATH", ""))
    try:
        metadata = git_path.stat()
    except OSError as error:
        raise EvidenceError("trusted Git is unavailable") from error
    if (
        not git_path.is_absolute()
        or not stat.S_ISREG(metadata.st_mode)
        or metadata.st_uid != 0
        or metadata.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
        or not os.access(git_path, os.X_OK)
    ):
        raise EvidenceError("trusted Git is unavailable")
    try:
        result = subprocess.run(
            (
                str(git_path),
                "--literal-pathspecs",
                "ls-files",
                "--stage",
                "-z",
                "--error-unmatch",
                "--",
                source_path,
            ),
            cwd=root,
            env={
                "PATH": os.defpath,
                "LANG": "C",
                "LC_ALL": "C",
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_NO_REPLACE_OBJECTS": "1",
            },
            pass_fds=_root_pass_fds(root),
            capture_output=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise EvidenceError("main security source provenance is unavailable") from error
    match = re.fullmatch(
        rb"100(?:644|755) ([0-9a-f]{40}) 0\t"
        + re.escape(source_path.encode())
        + rb"\x00?",
        result.stdout,
    )
    if result.returncode != 0 or match is None:
        raise EvidenceError("main security source provenance is unavailable")
    return match.group(1).decode("ascii")


def _sarif_artifact(descriptor: int) -> dict[str, object]:
    os.fsync(descriptor)
    metadata = os.fstat(descriptor)
    os.lseek(descriptor, 0, os.SEEK_SET)
    payload = _read_bounded(descriptor)
    if len(payload) != metadata.st_size:
        raise EvidenceError("SARIF output changed while it was hashed")
    return {
        "status": "CAPTURED",
        "path": "results.sarif",
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _open_root(root: pathlib.Path) -> int:
    try:
        return os.open(
            root,
            os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_DIRECTORY,
        )
    except OSError:
        raise AdapterError(
            "ci-gate-adapter-root",
            "the repository root could not be opened",
        ) from None


def _read_bounded(descriptor: int) -> bytes:
    os.lseek(descriptor, 0, os.SEEK_SET)
    result = bytearray()
    while True:
        chunk = os.read(descriptor, 65536)
        if not chunk:
            return bytes(result)
        result.extend(chunk)
        if len(result) > _MAX_CAPTURE_BYTES:
            raise OSError(errno.EFBIG, "input too large")


def _write_all(descriptor: int, payload: bytes) -> None:
    view = memoryview(payload)
    while view:
        written = os.write(descriptor, view)
        if written <= 0:
            raise OSError(errno.EIO, "short write")
        view = view[written:]


if __name__ == "__main__":
    sys.path.insert(0, pathlib.Path(__file__).resolve().parents[3].as_posix())
    raise SystemExit(main())
