"""Canonical path names for the routed Windows research plugin."""

from pathlib import Path

REPORT_TEMP_NAME = "research-tmp-v2"
EVIDENCE_NAMES = (
    "research-source-evidence",
    "research-report-store",
    "research-report-outbox",
)


def report_temp_root(profile):
    return Path(profile) / "cache" / REPORT_TEMP_NAME
