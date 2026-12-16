"""Assemble the flat ``research_report`` package exactly as update-hermes-plugin.sh deploys it.

The Windows tests import the installed layout (one package, relative imports), not the
source tree. The file lists come from the deploy script itself, so the tests cover the
deployed set. Helper processes find the package through ``RR_BUNDLE``.
"""

import atexit
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

WORKLOAD = Path(__file__).resolve().parents[2]


def _listed(source, name):
    return re.search(rf"^{name}=\(([^)]*)\)$", source, re.MULTILINE)[1].split()


def _build():
    source = (WORKLOAD / "deploy" / "update-hermes-plugin.sh").read_text(
        encoding="utf-8"
    )
    root = Path(tempfile.mkdtemp(prefix="rr-bundle-"))
    atexit.register(shutil.rmtree, root, ignore_errors=True)
    package = root / "research_report"
    package.mkdir()
    for name in _listed(source, "FILES"):
        shutil.copyfile(WORKLOAD / "hermes-plugin" / name, package / name)
    for name in _listed(source, "SHARED"):
        shutil.copyfile(WORKLOAD / "publisher" / name, package / name)
    return root


ROOT = _build()
os.environ["RR_BUNDLE"] = str(ROOT)
sys.path.insert(0, str(ROOT))
SCRATCH = Path(os.environ.get("RR_TEST_TMP") or ROOT / "_tmp")
SCRATCH.mkdir(parents=True, exist_ok=True)  # every module may run on its own
