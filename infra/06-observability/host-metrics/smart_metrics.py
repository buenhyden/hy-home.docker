#!/usr/bin/python3 -I
"""Write the SMART state of the host disks for the node-exporter textfile collector.

hyhome-smart.service runs an installed, root-owned copy once a day, because reading
SMART needs root and this checkout is writable by its user. Serial numbers stay out.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time

TARGET = "/home/hyunyoun/backups/metrics/hyhome_smart.prom"
# ATA attribute: metric, HELP text. A disk without the attribute has no series.
ATTRIBUTES = {
    5: ("hyhome_smart_reallocated_sectors", "Sectors that the disk has replaced"),
    197: ("hyhome_smart_pending_sectors", "Sectors that wait for a decision"),
    198: ("hyhome_smart_uncorrectable_sectors", "Sectors that could not be read"),
    202: ("hyhome_smart_life_used_percent", "Used part of the rated life of an SSD"),
}


def disks():
    out = subprocess.run(
        ["/usr/bin/lsblk", "--json", "--nodeps", "-o", "NAME,TYPE"],
        capture_output=True, text=True, check=True, timeout=30,
    )  # fmt: skip
    return [
        d["name"] for d in json.loads(out.stdout)["blockdevices"] if d["type"] == "disk"
    ]


def read(disk):
    # The exit code is a bit mask that also tells old errors, so only the JSON counts.
    out = subprocess.run(
        ["/usr/sbin/smartctl", "--json=c", "-H", "-A", "-i", f"/dev/{disk}"],
        capture_output=True, text=True, check=False, timeout=60,
    )  # fmt: skip
    return json.loads(out.stdout)


def samples(disk, data):
    """(metric, help, labels, value) of one disk; none when it has no SMART state."""
    passed = data.get("smart_status", {}).get("passed")
    if passed is None:
        return []
    model = re.sub(r"[^\w .+-]", "", str(data.get("model_name", "unknown")))
    labels = f'device="{disk}",model="{model}"'
    found = [
        ("hyhome_smart_healthy", "1 when the disk passes its own check", int(passed))
    ]
    if "current" in data.get("temperature", {}):
        text = "Temperature of the disk"
        found.append(
            ("hyhome_smart_temperature_celsius", text, data["temperature"]["current"])
        )
    for row in data.get("ata_smart_attributes", {}).get("table", []):
        # Other makers use 202 for something else.
        if row["id"] in ATTRIBUTES and (row["id"] != 202 or "Lifetime" in row["name"]):
            found.append((*ATTRIBUTES[row["id"]], row["raw"]["value"]))
    return [(name, text, labels, value) for name, text, value in found]


def render(rows, now):
    lines = []
    for name in sorted({r[0] for r in rows}):
        mine = [r for r in rows if r[0] == name]
        lines += [f"# HELP {name} {mine[0][1]}", f"# TYPE {name} gauge"]
        lines += [f"{name}{{{labels}}} {value}" for _, _, labels, value in mine]
    name = "hyhome_smart_last_run_timestamp_seconds"
    lines += [
        f"# HELP {name} Time of the last run that read a disk",
        f"# TYPE {name} gauge",
    ]
    return "\n".join([*lines, f"{name} {now}", ""])


def main(target=TARGET):
    rows, silent = [], []
    for disk in disks():
        # One disk that hangs or answers nonsense must not hide the others.
        try:
            mine = samples(disk, read(disk))
        except OSError, ValueError, KeyError, subprocess.SubprocessError:
            mine = []
        rows += mine
        if not mine:
            silent.append(disk)
    if silent:
        print("no SMART state from: " + " ".join(silent), file=sys.stderr)
    if not rows:
        return 1
    # A new file and a rename: the collector never sees half a file, and a link that
    # waits under the target name is replaced, not followed.
    handle, path = tempfile.mkstemp(
        dir=os.path.dirname(target), prefix=".hyhome_smart."
    )
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        file.write(render(rows, int(time.time())))
        # By the open file: the folder is the user's, who could swap the name.
        os.fchmod(file.fileno(), 0o644)
    os.replace(path, target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
