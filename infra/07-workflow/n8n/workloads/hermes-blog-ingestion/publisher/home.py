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


def hermes_home(environ=None, platform=None, user_home=Path.home) -> Path:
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
