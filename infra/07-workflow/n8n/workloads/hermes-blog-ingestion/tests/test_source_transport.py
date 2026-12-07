"""Synthetic tests for supervised collection."""

import base64
import hashlib
import importlib.util
import json
import ntpath
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location(
    "source_transport_test", ROOT / "hermes-plugin" / "source_transport.py"
)
transport = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transport)


class SourceTransportTests(unittest.TestCase):
    def test_child_environment_expands_windows_home_before_filtering(self):
        configured = {
            "HERMES_HOME": r"%HERMES_ROOT%\hermes",
            "HERMES_ROOT": r"C:\Synthetic",
        }
        with (
            mock.patch.dict(transport.os.environ, configured, clear=True),
            mock.patch.object(transport.os, "name", "nt"),
            mock.patch.object(transport.os.path, "expandvars", ntpath.expandvars),
            mock.patch.object(transport.os.path, "expanduser", ntpath.expanduser),
            mock.patch.object(transport.os.path, "abspath", ntpath.abspath),
        ):
            child_env = transport._environment()
        self.assertEqual(child_env["HERMES_HOME"], r"C:\Synthetic\hermes")
        self.assertNotIn("HERMES_ROOT", child_env)

    def test_child_environment_resolves_relative_home_before_chdir(self):
        with mock.patch.dict(
            transport.os.environ, {"HERMES_HOME": "relative-home"}, clear=True
        ):
            expected = str(Path("relative-home").absolute())
            child_env = transport._environment()
        self.assertEqual(child_env["HERMES_HOME"], expected)

    @unittest.skipIf(sys.platform == "win32", "POSIX token-home semantics")
    def test_posix_explicit_home_keeps_literal_variables_and_whitespace(self):
        for home in ("", "  ", "$HERMES_ROOT/hermes"):
            configured = {"HERMES_HOME": home, "HERMES_ROOT": "/synthetic"}
            with (
                self.subTest(home=home),
                mock.patch.dict(transport.os.environ, configured, clear=True),
            ):
                child_env = transport._environment()
                self.assertEqual(
                    child_env["HERMES_HOME"], str(Path(home).expanduser().absolute())
                )
                self.assertNotIn("HERMES_ROOT", child_env)

    def test_windows_home_expansion_cannot_exceed_environment_limit(self):
        configured = {"HERMES_HOME": r"%HERMES_ROOT%\hermes", "HERMES_ROOT": "x" * 4097}
        with (
            mock.patch.dict(transport.os.environ, configured, clear=True),
            mock.patch.object(transport.os, "name", "nt"),
            mock.patch.object(transport.os.path, "expandvars", ntpath.expandvars),
            mock.patch.object(transport.os.path, "expanduser", ntpath.expanduser),
            mock.patch.object(transport.os.path, "abspath", ntpath.abspath),
            self.assertRaisesRegex(transport.Failure, "invalid_environment"),
        ):
            transport._environment()

    def test_child_environment_preserves_windows_hermes_home_suffix(self):
        from publisher.home import hermes_home

        configured = {"LOCALAPPDATA": "/synthetic", "HERMES_DATA_DIR_SUFFIX": "-dev"}
        with mock.patch.dict(transport.os.environ, configured, clear=True):
            child_env = transport._environment()
        self.assertEqual(
            hermes_home(child_env, platform="win32"),
            hermes_home(configured, platform="win32"),
        )

    def test_expired_budget_does_not_start_child(self):
        with (
            mock.patch.object(transport, "_run") as run,
            self.assertRaises(transport.source_fetch.FetchFailure) as raised,
        ):
            transport.fetch("https://example.com/", timeout=0)
        self.assertEqual(raised.exception.reason, "timeout")
        run.assert_not_called()

    def test_nonfinite_budget_does_not_start_child(self):
        for timeout in (float("nan"), float("inf"), float("-inf")):
            with (
                self.subTest(timeout=timeout),
                mock.patch.object(transport, "_run") as run,
                self.assertRaises(transport.source_fetch.FetchFailure),
            ):
                transport.fetch("https://example.com/", timeout=timeout)
            run.assert_not_called()

    def test_remaining_budget_reaches_child(self):
        with (
            mock.patch.object(
                transport, "_run", side_effect=transport.Failure("timeout")
            ) as run,
            self.assertRaises(transport.source_fetch.FetchFailure),
        ):
            transport.fetch("https://example.com/", timeout=0.5)
        run.assert_called_once_with("https://example.com/", timeout=0.5)

    def test_timeout_reaps_child(self):
        cmd = [sys.executable, "-I", "-c", "import time; time.sleep(10)"]
        with mock.patch.object(transport, "_command", return_value=cmd):
            with self.assertRaisesRegex(transport.Failure, "timeout"):
                transport._run("https://example.com/", timeout=0.1)

    def test_oversized_child_stdout_is_bounded(self):
        cmd = [
            sys.executable,
            "-I",
            "-c",
            "import sys; sys.stdout.buffer.write(b'x'*100000)",
        ]
        with (
            mock.patch.object(transport, "_command", return_value=cmd),
            mock.patch.object(transport, "MAX_WIRE", 4096),
        ):
            with self.assertRaisesRegex(transport.Failure, "response_too_large"):
                transport._run("https://example.com/", timeout=2)

    def test_invalid_child_response_is_sanitized(self):
        with mock.patch.object(
            transport, "_run", return_value=json.dumps({"secret": "ignored"}).encode()
        ):
            with self.assertRaisesRegex(
                transport.source_fetch.FetchFailure, "transport_protocol"
            ):
                transport.fetch("https://example.com/")

    def test_validated_success_and_failure(self):
        body = b"synthetic"
        reply = {
            "ok": True,
            "final_url": "https://example.com/",
            "status": 200,
            "sha256": hashlib.sha256(body).hexdigest(),
            "fetched_at": "2026-12-07T00:00:00Z",
            "content_type": "text/plain",
            "body": base64.b64encode(body).decode(),
        }
        with mock.patch.object(
            transport, "_run", return_value=json.dumps(reply).encode()
        ):
            self.assertEqual(transport.fetch("https://example.com/").body, body)
        reply["sha256"] = "a" * 64
        with mock.patch.object(
            transport, "_run", return_value=json.dumps(reply).encode()
        ):
            with self.assertRaisesRegex(
                transport.source_fetch.FetchFailure, "transport_protocol"
            ):
                transport.fetch("https://example.com/")
        failure = {"ok": False, "reason": "dns", "transient": True}
        with mock.patch.object(
            transport, "_run", return_value=json.dumps(failure).encode()
        ):
            with self.assertRaises(transport.source_fetch.FetchFailure) as raised:
                transport.fetch("https://example.com/")
        self.assertEqual(
            (raised.exception.reason, raised.exception.transient), ("dns", True)
        )

    def test_child_environment_omits_unrelated_credentials(self):
        with mock.patch.dict(
            transport.os.environ, {"SYNTHETIC_SECRET": "do-not-inherit"}
        ):
            self.assertNotIn("SYNTHETIC_SECRET", transport._environment())

    def test_oversized_trust_settings_are_refused_not_dropped(self):
        for key in (
            "HERMES_INTERNAL_ZONE",
            "HERMES_DATA_DIR_SUFFIX",
            "SSL_CERT_FILE",
            "SSL_CERT_DIR",
        ):
            with (
                self.subTest(key=key),
                mock.patch.dict(transport.os.environ, {key: "x" * 4097}),
            ):
                with self.assertRaisesRegex(transport.Failure, "invalid_environment"):
                    transport._environment()

    def test_timeout_returns_timeout_failure(self):
        with mock.patch.object(
            transport, "_run", side_effect=transport.Failure("timeout")
        ):
            with self.assertRaises(transport.source_fetch.FetchFailure) as raised:
                transport.fetch("https://example.com/")
        self.assertEqual(
            (raised.exception.reason, raised.exception.transient), ("timeout", True)
        )

    @unittest.skipIf(
        sys.platform == "win32", "native Windows Job requires its own fixture"
    )
    def test_real_child_bootstrap_preserves_scheme_failure(self):
        response = json.loads(transport._run("http://example.com/", timeout=3))
        self.assertEqual(
            response, {"ok": False, "reason": "scheme", "transient": False}
        )
        response = json.loads(transport._run("https://127.0.0.1/", timeout=3))
        self.assertEqual(
            response, {"ok": False, "reason": "address", "transient": False}
        )

    def test_synthetic_child_success_wire_roundtrip(self):
        body = b"synthetic"
        reply = {
            "ok": True,
            "final_url": "https://example.com/",
            "status": 200,
            "sha256": hashlib.sha256(body).hexdigest(),
            "fetched_at": "2026-12-07T00:00:00Z",
            "content_type": "text/plain",
            "body": base64.b64encode(body).decode(),
        }
        script = (
            "import sys; sys.stdin.buffer.readline(); sys.stdout.buffer.write("
            + repr(json.dumps(reply).encode())
            + ")"
        )
        cmd = [sys.executable, "-I", "-c", script]
        with mock.patch.object(transport, "_command", return_value=cmd):
            self.assertEqual(transport.fetch("https://example.com/").body, body)
