"""Where Hermes keeps its data, the same answer ``hermes_constants.get_hermes_home`` gives.

The original plugin used ``Path.home() / ".hermes"``.  On Windows the real home is
``%LOCALAPPDATA%\\hermes``, so the secret, the address policy, the outbox and the report store
would have been looked up (and created) under a directory nothing else uses: the credential
check would fail closed and records would land in an unmonitored place.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def windows_context_home():
    """Consume the real loader's trusted override, not the launcher's env value.

    A standalone ``-I`` transport child doesn't import Hermes core. It receives
    an explicitly scoped HERMES_HOME from its parent instead.
    """
    if sys.platform != "win32":
        return None
    override = getattr(
        sys.modules.get("hermes_constants"), "get_hermes_home_override", None
    )
    raw = override() if callable(override) else None
    if raw is None:
        return None
    path = Path(raw)
    if not path.is_absolute() or len(path.drive) != 2 or ".." in path.parts:
        raise ValueError("invalid_profile_home_binding")
    return path


def hermes_home(environ=None, platform=None, user_home=Path.home) -> Path:
    if environ is None and platform is None:
        scoped = windows_context_home()
        if scoped is not None:
            return scoped
    environ = os.environ if environ is None else environ
    platform = sys.platform if platform is None else platform
    explicit = (environ.get("HERMES_HOME") or "").strip()
    if explicit:
        return Path(os.path.expanduser(os.path.expandvars(explicit)))
    suffix = environ.get("HERMES_DATA_DIR_SUFFIX", "")
    if platform == "win32":
        local = (environ.get("LOCALAPPDATA") or "").strip()
        base = Path(local) if local else user_home() / "AppData" / "Local"
        return base / ("hermes" + suffix)
    return user_home() / (".hermes" + suffix)
