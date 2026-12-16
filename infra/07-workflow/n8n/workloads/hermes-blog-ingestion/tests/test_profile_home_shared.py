"""Profile-home binding in the shared plugin files, runnable on any platform.

The producer repository keeps the installed-layout test (``test_profile_home.py``)
that also covers its own ``tools.py`` and the Hermes core scope. These cases
cover only the files this repository owns: ``publisher/home.py`` and
``hermes-plugin/source_transport.py``.
"""

import importlib.util
import pathlib
import sys
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


home = _load("profile_home_shared_home", "publisher/home.py")
transport = _load("profile_home_shared_transport", "hermes-plugin/source_transport.py")


def _core(value):
    """A stand-in for the core loader that exposes only the override getter."""
    return types.SimpleNamespace(get_hermes_home_override=lambda: value)


class WindowsContextHomeTests(unittest.TestCase):
    def _bound(self, value):
        patches = (
            mock.patch.object(home.sys, "platform", "win32"),
            mock.patch.dict(sys.modules, {"hermes_constants": _core(value)}),
            mock.patch.object(home, "Path", pathlib.PureWindowsPath),
        )
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def test_off_windows_no_binding_is_read(self):
        with mock.patch.object(home.sys, "platform", "linux"):
            with mock.patch.dict(sys.modules, {"hermes_constants": _core("C:\\x")}):
                self.assertIsNone(home.windows_context_home())

    def test_no_override_means_no_binding(self):
        self._bound(None)
        self.assertIsNone(home.windows_context_home())

    def test_an_absolute_drive_path_is_the_binding(self):
        self._bound("C:\\Users\\a\\hermes\\profiles\\research")
        self.assertEqual(
            home.windows_context_home(),
            pathlib.PureWindowsPath("C:\\Users\\a\\hermes\\profiles\\research"),
        )

    def test_a_relative_driveless_or_parent_path_is_refused(self):
        for value in ("hermes\\profile", "\\hermes", "C:\\hermes\\..\\other"):
            with self.subTest(value=value):
                self._bound(value)
                with self.assertRaisesRegex(ValueError, "invalid_profile_home_binding"):
                    home.windows_context_home()

    def test_hermes_home_prefers_the_binding_only_without_arguments(self):
        self._bound("C:\\bound")
        self.assertEqual(home.hermes_home(), pathlib.PureWindowsPath("C:\\bound"))
        explicit = home.hermes_home(
            environ={"HERMES_HOME": "D:\\explicit"}, platform="win32"
        )
        self.assertEqual(explicit, pathlib.PureWindowsPath("D:\\explicit"))


class TransportOwnerHomeTests(unittest.TestCase):
    def test_without_an_owner_the_environment_is_unchanged(self):
        with mock.patch.dict(transport.os.environ, {}, clear=True):
            with mock.patch.object(transport, "hermes_home") as resolver:
                self.assertNotIn("HERMES_HOME", transport._environment())
        resolver.assert_not_called()

    def test_a_binding_sets_the_child_home(self):
        bound = pathlib.Path("/profiles/research")
        with mock.patch.object(transport, "windows_context_home", return_value=bound):
            values = transport._environment(owner_home=bound)
        self.assertEqual(values["HERMES_HOME"], str(bound))

    def test_an_owner_other_than_the_binding_is_refused(self):
        with mock.patch.object(
            transport, "windows_context_home", return_value=pathlib.Path("/profiles/a")
        ):
            with self.assertRaisesRegex(transport.Failure, "profile_home_mismatch"):
                transport._environment(owner_home=pathlib.Path("/profiles/b"))

    def test_an_owner_equal_to_the_resolved_home_is_accepted(self):
        home_dir = pathlib.Path("/profiles/a")
        with mock.patch.dict(transport.os.environ, {}, clear=True):
            with mock.patch.object(
                transport, "windows_context_home", return_value=None
            ):
                with mock.patch.object(transport, "hermes_home", return_value=home_dir):
                    values = transport._environment(owner_home=home_dir)
        self.assertNotIn("HERMES_HOME", values)

    def test_an_owner_other_than_the_resolved_home_is_refused(self):
        with mock.patch.object(transport, "windows_context_home", return_value=None):
            with mock.patch.object(
                transport, "hermes_home", return_value=pathlib.Path("/profiles/a")
            ):
                with self.assertRaisesRegex(transport.Failure, "profile_home_mismatch"):
                    transport._environment(owner_home=pathlib.Path("/profiles/b"))

    def test_a_mismatch_stops_before_any_child_is_spawned(self):
        with mock.patch.object(
            transport, "windows_context_home", return_value=pathlib.Path("/profiles/a")
        ):
            with mock.patch.object(transport.subprocess, "Popen") as spawn:
                with self.assertRaisesRegex(transport.Failure, "profile_home_mismatch"):
                    transport._run(
                        "https://example.com/", owner_home=pathlib.Path("/profiles/b")
                    )
        spawn.assert_not_called()


if __name__ == "__main__":
    unittest.main()
