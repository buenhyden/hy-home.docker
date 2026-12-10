"""SPEC-0246 W7 write-rate snapshots and the SSD endurance comparison.

A snapshot is three files named ``<label>.time``, ``<label>.diskstats`` and
``<label>.cgroup-wbytes.tsv`` (container name, StartedAt, written bytes). The
written bytes are the sum of every ``io.stat`` line, which is how the
2026-10-19 t0 was taken; dm-0 repeats the SSD's line, so a store's delta is an
upper bound on its real writes. Collection reads only Docker metadata,
``/proc/diskstats``, ``/proc/<pid>/cgroup``, cgroup files and sysfs.

Collector version 3 also writes ``<label>.cgroup-devices.json``: the block
devices with their whole disk and rotational flag (from sysfs), each
container's written bytes per device, and the host cgroups (root,
``user.slice``, ``system.slice`` and its ``*.service`` children). When both
snapshots carry it, writes are counted per whole disk, so a dm or partition
line is never added to its disk, and the host writers outside containers are
reported. A v2 snapshot keeps the v2 accounting.

Stores are every container present in either snapshot, not a fixed list. A
snapshot taken by this version also writes ``<label>.receipt.json``: collector
version, boot ID, per-container ID, image ID and cgroup path, per-device
major:minor and filesystem UUID, and the sha256 of each raw file. When both
snapshots carry one, ``compare`` rejects an edited file and defers a reboot or
a container replaced under the same name.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
from datetime import datetime
from pathlib import Path

COLLECTOR_VERSION = "3"
MIN_WINDOW_SECONDS = 24 * 3600
BUDGET_YEARS = 5.0
SECTOR_BYTES = 512
CGROUP_FS = Path("/sys/fs/cgroup")
BY_UUID = Path("/dev/disk/by-uuid")
RECEIPT = ".receipt.json"
ENDURANCE_BASIS = (
    "SMART percent used over lifetime host bytes written: a cumulative "
    "lifetime average, not a recent trend"
)
SUFFIXES = {"time": ".time", "diskstats": ".diskstats", "wbytes": ".cgroup-wbytes.tsv"}
OPTIONAL = {"devices": ".cgroup-devices.json"}
BLOCK_CLASS = Path("/sys/class/block")
HOST_GROUPS = ("/", "user.slice", "system.slice")
RATED_TBW_BASIS = (
    "rated TBW less host bytes written, at the measured SSD rate: the binding "
    "placement gate (POL-0102-R7) when supplied"
)


def _finite(value: int | float) -> bool:
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _counter(text: str) -> int:
    value = int(text)
    if value < 0 or not _finite(value):
        raise ValueError("counter must be nonnegative and finite")
    return value


def parse_time(text: str) -> datetime:
    value = datetime.fromisoformat(text.strip())
    if value.tzinfo is None:
        raise ValueError("snapshot time needs a UTC offset")
    return value


def parse_wbytes(text: str) -> dict[str, tuple[str, int]]:
    rows: dict[str, tuple[str, int]] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        name, started, written = line.split("\t")
        if name in rows:
            raise ValueError(f"duplicate container row: {name}")
        rows[name] = (started, _counter(written))
    return rows


def parse_diskstats(text: str) -> dict[str, int]:
    """Return bytes written per device (field 10 is sectors written)."""
    return {name: row[2] for name, row in _diskstats_rows(text).items()}


def _diskstats_rows(text: str) -> dict[str, tuple[int, int, int]]:
    rows = {}
    for line in text.splitlines():
        fields = line.split()
        if not fields:
            continue
        if len(fields) < 10 or fields[2] in rows:
            raise ValueError("malformed or duplicate diskstats device")
        rows[fields[2]] = (
            _counter(fields[0]),
            _counter(fields[1]),
            _counter(fields[9]) * SECTOR_BYTES,
        )
    return rows


def iostat_wbytes(text: str) -> int:
    return sum(iostat_by_device(text).values())


def iostat_by_device(text: str) -> dict[str, int]:
    """Written bytes per ``major:minor`` line of a cgroup ``io.stat``."""
    out: dict[str, int] = {}
    for line in text.splitlines():
        fields = line.split()
        for item in fields[1:]:
            if item.startswith("wbytes="):
                out[fields[0]] = out.get(fields[0], 0) + _counter(item.split("=", 1)[1])
    return out


def block_roles(class_dir: Path = BLOCK_CLASS) -> dict[str, dict[str, object]]:
    """Map each block device ``major:minor`` to its whole disk and rotation.

    A partition's disk is the directory it sits in; a dm device's disk is the
    disk of its slaves when they all share one, else the dm device itself.
    """
    entries = {}
    for link in sorted(class_dir.iterdir()):
        real = link.resolve()
        entries[link.name] = (real, (real / "dev").read_text().strip())

    def disk_of(name: str) -> str:
        real, _ = entries[name]
        if (real / "partition").exists():
            return real.parent.name
        slaves = (
            sorted(p.name for p in (real / "slaves").glob("*"))
            if (real / "slaves").is_dir()
            else []
        )
        parents = {disk_of(s) for s in slaves if s in entries}
        return parents.pop() if len(parents) == 1 else name

    roles: dict[str, dict[str, object]] = {}
    for name, (_, devno) in entries.items():
        disk = disk_of(name)
        rota = entries[disk][0] / "queue" / "rotational"
        roles[devno] = {
            "name": name,
            "disk": entries[disk][1],
            "rotational": rota.exists() and rota.read_text().strip() == "1",
        }
    return roles


def per_disk(by_dev: dict[str, int], block: dict) -> tuple[dict[str, int], bool]:
    """Bytes per whole disk, without adding dm or partition lines to their disk.

    A disk line already includes what its dm and partition children wrote, so
    children count only when their disk has no line. A device missing from the
    block map is kept under its own number and makes the result an upper bound.
    """
    disks: dict[str, int] = {}
    children: dict[str, int] = {}
    exact = True
    for devno, written in by_dev.items():
        role = block.get(devno)
        if role is None:
            exact = False
            disks[devno] = disks.get(devno, 0) + written
        elif role["disk"] == devno:
            disks[devno] = disks.get(devno, 0) + written
        else:
            children[role["disk"]] = children.get(role["disk"], 0) + written
    for disk, written in children.items():
        disks.setdefault(disk, written)
    return disks, exact


def read_snapshot(directory: Path, label: str) -> dict[str, str]:
    snapshot = {
        key: (directory / f"{label}{suffix}").read_text()
        for key, suffix in SUFFIXES.items()
    }
    for key, suffix in OPTIONAL.items():
        path = directory / f"{label}{suffix}"
        if path.exists():
            snapshot[key] = path.read_text()
    receipt = directory / f"{label}{RECEIPT}"
    if receipt.exists():
        snapshot["receipt"] = receipt.read_text()
    return snapshot


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def make_receipt(
    texts: dict[str, str],
    *,
    boot_id: str,
    containers: dict[str, dict[str, str]],
    devices: dict[str, dict[str, str | None]],
) -> dict[str, object]:
    return {
        "collector_version": COLLECTOR_VERSION,
        "boot_id": boot_id,
        "sha256": {
            key: _sha256(texts[key]) for key in (*SUFFIXES, *OPTIONAL) if key in texts
        },
        "containers": containers,
        "devices": devices,
    }


def _receipt(snapshot: dict[str, str]) -> dict | None:
    if "receipt" not in snapshot:
        return None
    receipt = json.loads(snapshot["receipt"])
    if not isinstance(receipt, dict) or not isinstance(receipt.get("sha256"), dict):
        raise ValueError("snapshot receipt is malformed")
    for key in (*SUFFIXES, *OPTIONAL):
        if key not in snapshot and key not in receipt["sha256"]:
            continue
        if key not in snapshot or receipt["sha256"].get(key) != _sha256(snapshot[key]):
            raise ValueError(f"snapshot {key} does not match its receipt")
    return receipt


def cgroup_dir(container_id: str, proc_cgroup: str) -> Path:
    """The container's cgroup v2 directory, from ``/proc/<pid>/cgroup``."""
    for line in proc_cgroup.splitlines():
        if line.startswith("0::/"):
            return CGROUP_FS / line[4:].strip()
    return CGROUP_FS / "system.slice" / f"docker-{container_id}.scope"


def collect(directory: Path, label: str, devices: tuple[str, ...]) -> None:
    paths = {key: directory / f"{label}{suffix}" for key, suffix in SUFFIXES.items()}
    if any(path.exists() for path in paths.values()) or any(
        (directory / f"{label}{x}").exists() for x in (RECEIPT, *OPTIONAL.values())
    ):
        raise FileExistsError(f"snapshot {label} already exists in {directory}")
    now = datetime.now().astimezone().replace(microsecond=0)
    disks = [
        line
        for line in Path("/proc/diskstats").read_text().splitlines()
        if len(line.split()) > 2 and line.split()[2] in devices
    ]
    uuids = (
        {entry.resolve().name: entry.name for entry in BY_UUID.iterdir()}
        if BY_UUID.is_dir()
        else {}
    )
    devices_seen = {
        fields[2]: {
            "major_minor": f"{fields[0]}:{fields[1]}",
            "uuid": uuids.get(fields[2]),
        }
        for fields in (line.split() for line in disks)
    }
    ids = subprocess.run(
        ["docker", "ps", "-q"], check=True, capture_output=True, text=True
    ).stdout.split()
    rows = []
    per_container: dict[str, dict[str, int]] = {}
    containers: dict[str, dict[str, str]] = {}
    if ids:
        inspected = subprocess.run(
            [
                "docker",
                "inspect",
                "-f",
                "{{.Name}}\t{{.State.StartedAt}}\t{{.Id}}\t{{.State.Pid}}\t{{.Image}}",
                *ids,
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        for line in inspected.splitlines():
            name, started, container_id, pid, image = line.split("\t")
            try:
                proc = Path(f"/proc/{pid}/cgroup").read_text() if pid != "0" else ""
            except OSError:
                proc = ""
            group = cgroup_dir(container_id, proc)
            name = name.lstrip("/")
            by_dev = iostat_by_device((group / "io.stat").read_text())
            per_container[name] = by_dev
            rows.append(f"{name}\t{started}\t{sum(by_dev.values())}")
            containers[name] = {
                "id": container_id,
                "image_id": image,
                "cgroup": str(group),
            }
    host_groups = [
        *HOST_GROUPS,
        *sorted(
            f"system.slice/{p.name}"
            for p in (CGROUP_FS / "system.slice").glob("*.service")
        ),
    ]
    host = {}
    for group_name in host_groups:
        stat = (CGROUP_FS if group_name == "/" else CGROUP_FS / group_name) / "io.stat"
        if stat.exists():
            host[group_name] = iostat_by_device(stat.read_text())
    texts = {
        "time": now.isoformat() + "\n",
        "diskstats": "\n".join(disks) + "\n",
        "wbytes": "\n".join(rows) + "\n",
        "devices": json.dumps(
            {"block": block_roles(), "containers": per_container, "host": host},
            indent=1,
            sort_keys=True,
        )
        + "\n",
    }
    receipt = make_receipt(
        texts,
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        containers=containers,
        devices=devices_seen,
    )
    directory.mkdir(parents=True, exist_ok=True)
    for key, text in texts.items():
        (paths.get(key) or directory / f"{label}{OPTIONAL[key]}").write_text(text)
    (directory / f"{label}{RECEIPT}").write_text(
        json.dumps(receipt, indent=1, sort_keys=True) + "\n"
    )


def _years(used_percent: float, host_bytes: int, bytes_per_day: float) -> float:
    try:
        years = (100.0 - used_percent) / (
            used_percent / host_bytes * bytes_per_day * 365.25
        )
    except (OverflowError, ZeroDivisionError) as error:
        raise ValueError("endurance calculation is outside the finite range") from error
    if not _finite(years):
        raise ValueError("endurance calculation is outside the finite range")
    return years


def _tbw_years(left: int, bytes_per_day: float) -> float | None:
    if bytes_per_day <= 0:
        return None
    years = left / bytes_per_day / 365.25
    if not _finite(years):
        raise ValueError("endurance calculation is outside the finite range")
    return years


def _devices(snapshot: dict[str, str]) -> dict | None:
    if "devices" not in snapshot:
        return None
    doc = json.loads(snapshot["devices"])
    if not isinstance(doc, dict) or not all(
        isinstance(doc.get(k), dict) for k in ("block", "containers", "host")
    ):
        raise ValueError("devices file is malformed")
    return doc


def _disk_delta(
    before: dict[str, int], after: dict[str, int], block: dict
) -> tuple[dict[str, int], bool] | None:
    d0, exact0 = per_disk(before, block)
    d1, exact1 = per_disk(after, block)
    delta = {disk: d1.get(disk, 0) - d0.get(disk, 0) for disk in d0.keys() | d1.keys()}
    if any(v < 0 for v in delta.values()):
        return None
    return delta, exact0 and exact1


def _daily_bytes(delta: int, days: float) -> float:
    try:
        rate = delta / days
    except OverflowError as error:
        raise ValueError("write rate is outside the finite range") from error
    if not _finite(rate):
        raise ValueError("write rate is outside the finite range")
    return rate


def compare(
    t0: dict[str, str],
    t1: dict[str, str],
    *,
    ssd_device: str,
    smart_used_percent: float | None = None,
    smart_host_bytes: int | None = None,
    rated_tbw_bytes: int | None = None,
) -> dict[str, object]:
    """Compare two snapshots read by ``read_snapshot``."""
    if rated_tbw_bytes is not None and (
        type(rated_tbw_bytes) is not int or rated_tbw_bytes <= 0
    ):
        raise ValueError("rated TBW bytes must be a positive integer")
    if rated_tbw_bytes is not None and smart_host_bytes is None:
        raise ValueError("rated TBW needs the SMART host bytes written")
    if smart_used_percent is not None and (
        isinstance(smart_used_percent, bool)
        or not isinstance(smart_used_percent, (int, float))
        or not _finite(smart_used_percent)
        or not 0 <= smart_used_percent <= 100
    ):
        raise ValueError("SMART used percentage must be finite and between 0 and 100")
    if smart_host_bytes is not None and (
        type(smart_host_bytes) is not int
        or smart_host_bytes <= 0
        or not _finite(smart_host_bytes)
    ):
        raise ValueError("SMART host bytes must be a positive finite integer")
    start, end = parse_time(t0["time"]), parse_time(t1["time"])
    window = (end - start).total_seconds()
    if window <= 0:
        raise ValueError("t1 is not after t0")
    days = window / 86400
    short = window < MIN_WINDOW_SECONDS
    smart = bool(smart_used_percent and smart_host_bytes)
    receipt0, receipt1 = _receipt(t0), _receipt(t1)
    receipts = bool(receipt0 and receipt1)
    rebooted = receipts and receipt0["boot_id"] != receipt1["boot_id"]
    disk0, disk1 = _diskstats_rows(t0["diskstats"]), _diskstats_rows(t1["diskstats"])

    disks: dict[str, dict[str, object]] = {}
    for device in sorted(disk0.keys() & disk1.keys()):
        delta = disk1[device][2] - disk0[device][2]
        if rebooted:
            disks[device] = {"status": "invalid", "reason": "boot ID changed (reboot)"}
        elif disk0[device][:2] != disk1[device][:2]:
            disks[device] = {"status": "invalid", "reason": "device numbers changed"}
        elif delta < 0:
            disks[device] = {
                "status": "invalid",
                "reason": "counter decreased (reboot)",
            }
        else:
            disks[device] = {
                "status": "valid",
                "bytes": delta,
                "bytes_per_day": _daily_bytes(delta, days),
            }
    ssd = disks.get(ssd_device, {"status": "invalid", "reason": "SSD device missing"})
    ssd_rate = ssd["bytes_per_day"] if ssd["status"] == "valid" and not short else None
    baseline = (
        _years(smart_used_percent, smart_host_bytes, ssd_rate)
        if smart and ssd_rate
        else None
    )

    tbw_left = (
        rated_tbw_bytes - smart_host_bytes if rated_tbw_bytes is not None else None
    )
    if tbw_left is not None and tbw_left < 0:
        raise ValueError("host bytes written exceed the rated TBW")
    rated_years = (
        _tbw_years(tbw_left, ssd_rate) if tbw_left is not None and ssd_rate else None
    )
    dev0, dev1 = _devices(t0), _devices(t1)
    v3 = bool(dev0 and dev1)
    block = (
        {**(dev0 or {}).get("block", {}), **(dev1 or {}).get("block", {})} if v3 else {}
    )
    ssd_disk = next(
        (k for k, v in block.items() if v["name"] == ssd_device and v["disk"] == k),
        None,
    )
    hdd_disks = {k for k, v in block.items() if v["disk"] == k and v["rotational"]}

    rows0, rows1 = parse_wbytes(t0["wbytes"]), parse_wbytes(t1["wbytes"])
    stores: dict[str, dict[str, object]] = {}
    for store in sorted(rows0.keys() | rows1.keys()):
        ids = [
            ((r.get("containers") or {}).get(store) or {}).get(k)
            for r in (receipt0, receipt1)
            if receipts
            for k in ("id", "image_id")
        ]
        if short:
            reason = "window shorter than 24 h"
        elif store not in rows0 or store not in rows1:
            reason = "missing from a snapshot"
        elif rows0[store][0] != rows1[store][0]:
            reason = "container restarted (counter reset)"
        elif receipts and ids[:2] != ids[2:]:
            reason = "container replaced"
        elif rows1[store][1] < rows0[store][1]:
            reason = "counter decreased"
        elif not ssd_rate:
            reason = "SSD rate unavailable"
        elif not smart:
            reason = "SMART counters not supplied"
        elif rows1[store][1] == rows0[store][1]:
            reason = "no writes measured"
        else:
            reason = None
        if reason:
            stores[store] = {
                "status": "invalid",
                "reason": reason,
                "disposition": "DEFER",
            }
            continue
        delta = rows1[store][1] - rows0[store][1]
        rate = _daily_bytes(delta, days)
        row: dict[str, object] = {
            "status": "valid",
            "bytes": delta,
            "bytes_per_day": rate,
            "bytes_bound": "upper",
        }
        onto_ssd = rate
        split = (
            _disk_delta(
                dev0["containers"].get(store, {}),
                dev1["containers"].get(store, {}),
                block,
            )
            if v3 and store in dev0["containers"] and store in dev1["containers"]
            else None
        )
        if split is not None:
            per, exact = split
            ssd_b = per.get(ssd_disk, 0) if ssd_disk else 0
            hdd_b = sum(v for k, v in per.items() if k in hdd_disks)
            row.update(
                ssd_bytes=ssd_b,
                ssd_bytes_per_day=_daily_bytes(ssd_b, days),
                hdd_bytes=hdd_b,
                hdd_bytes_per_day=_daily_bytes(hdd_b, days),
                bytes_bound="exact" if exact else "upper",
            )
            # Moving a store onto the SSD adds only what it writes elsewhere.
            onto_ssd = row["hdd_bytes_per_day"]
        years = _years(smart_used_percent, smart_host_bytes, ssd_rate + onto_ssd)
        row["ssd_years_with_store"] = years
        gate = years
        if tbw_left is not None:
            gate = _tbw_years(tbw_left, ssd_rate + onto_ssd)
            row["ssd_years_rated_tbw_with_store"] = gate
            if "ssd_bytes_per_day" in row:
                row["ssd_years_rated_tbw_without_store"] = _tbw_years(
                    tbw_left, ssd_rate - row["ssd_bytes_per_day"]
                )
        row["disposition"] = "ELIGIBLE" if gate and gate >= BUDGET_YEARS else "KEEP_HDD"
        stores[store] = row
    host: dict[str, object] | None = None
    if v3:
        if rebooted:
            host = {"status": "invalid", "reason": "boot ID changed (reboot)"}
        elif short or not ssd_disk:
            host = {
                "status": "invalid",
                "reason": "window shorter than 24 h"
                if short
                else "SSD not in the block map",
            }
        else:
            host = {}
            for group in sorted(dev0["host"].keys() & dev1["host"].keys()):
                split = _disk_delta(dev0["host"][group], dev1["host"][group], block)
                host[group] = (
                    _daily_bytes(split[0].get(ssd_disk, 0), days) if split else None
                )
            container_total = 0
            for store in rows0.keys() & rows1.keys():
                if (
                    rows0[store][0] == rows1[store][0]
                    and store in dev0["containers"]
                    and store in dev1["containers"]
                ):
                    split = _disk_delta(
                        dev0["containers"][store], dev1["containers"][store], block
                    )
                    if split:
                        container_total += split[0].get(ssd_disk, 0)
            host["containers"] = _daily_bytes(container_total, days)
            root, user, system = (host.get(g) for g in HOST_GROUPS)
            if None not in (root, user, system):
                host["unattributed"] = {
                    "bytes_per_day": root - user - system,
                    "derived": True,
                }
                services = sum(
                    v
                    for k, v in host.items()
                    if k.startswith("system.slice/") and isinstance(v, (int, float))
                )
                host["system.slice other"] = {
                    "bytes_per_day": system - services - host["containers"],
                    "derived": True,
                }
    return {
        "binding_basis": "rated_tbw" if tbw_left is not None else "wear_indicator",
        "ssd_years_wear_indicator": baseline,
        "ssd_years_rated_tbw": rated_years,
        "rated_tbw_basis": RATED_TBW_BASIS,
        "host_ssd_bytes_per_day": host,
        "t0": start.isoformat(),
        "t1": end.isoformat(),
        "window_seconds": window,
        "disks": disks,
        "ssd_device": ssd_device,
        "ssd_years_baseline": baseline,
        "budget_years": BUDGET_YEARS,
        "endurance_basis": ENDURANCE_BASIS,
        "receipts": "verified" if receipts else "absent",
        "stores": stores,
        "accounting": (
            "per whole disk from io.stat device lines (dm and partition lines are "
            "not added to their disk); a store is an upper bound only when a line's "
            "device is not in the block map"
            if v3
            else "cgroup io.stat sum of all device lines; dm-0 repeats the SSD line, "
            "so store bytes are an upper bound"
        ),
    }
