"""Read-only inventory of Docker datasets and the physical disk under each.

One row per container mount or named volume: compose project and service,
container state, mount source and destination, volume driver and option
names, the mounted filesystem (major:minor, UUID, statvfs size and use), the
physical disks under it (dm/LVM slaves followed to their parent disk) and
whether each is SSD or HDD (``queue/rotational``). Mounts whose source or
destination is under a ``secrets`` directory are skipped and only counted;
environment variables, label values other than compose project/service and
volume option values are never emitted. Nothing here needs root or writes.
"""

from __future__ import annotations

import os
import re
from pathlib import Path, PurePosixPath

COLLECTOR_VERSION = "1"
PROJECT = "com.docker.compose.project"
SERVICE = "com.docker.compose.service"
_OCTAL = re.compile(r"\\([0-7]{3})")


def _unescape(text: str) -> str:
    return _OCTAL.sub(lambda m: chr(int(m.group(1), 8)), text)


def is_secret_path(path: str) -> bool:
    return "secrets" in PurePosixPath(path or "/").parts


def parse_mountinfo(text: str) -> list[dict[str, str]]:
    mounts = []
    for line in text.splitlines():
        if " - " not in line:
            continue
        left, right = line.split(" - ", 1)
        fields, tail = left.split(), right.split()
        mounts.append(
            {
                "major_minor": fields[2],
                "mount_point": _unescape(fields[4]),
                "fs_type": tail[0],
                "fs_source": _unescape(tail[1]),
            }
        )
    return mounts


def mount_for(path: str, mounts: list[dict[str, str]]) -> dict[str, str] | None:
    """Longest mount point that contains ``path`` (string match, no stat)."""
    best = None
    for mount in mounts:
        point = mount["mount_point"]
        if (path == point or path.startswith(point.rstrip("/") + "/")) and (
            best is None or len(point) >= len(best["mount_point"])
        ):
            best = mount
    return best


def _disk_facts(disk: Path) -> dict[str, str | None]:
    def read(rel: str) -> str | None:
        try:
            return (disk / rel).read_text().strip()
        except OSError:
            return None

    rotational = read("queue/rotational")
    return {
        "name": disk.name,
        "model": read("device/model"),
        "media": {"0": "SSD", "1": "HDD"}.get(rotational or "", "unknown"),
    }


def _disks(node: Path) -> list[dict[str, str | None]]:
    slaves = sorted((node / "slaves").glob("*")) if (node / "slaves").is_dir() else []
    if slaves:
        found: list[dict[str, str | None]] = []
        for slave in slaves:
            for disk in _disks(slave.resolve()):
                if disk not in found:
                    found.append(disk)
        return found
    if (node / "partition").exists():
        node = node.parent
    return [_disk_facts(node)]


def resolve_device(
    major_minor: str, sys_root: Path = Path("/sys")
) -> tuple[str | None, list[dict[str, str | None]]]:
    link = sys_root / "dev/block" / major_minor
    if not link.exists():
        return None, []
    node = link.resolve()
    return node.name, _disks(node)


def read_devices(
    mounts: list[dict[str, str]],
    sys_root: Path = Path("/sys"),
    by_uuid: Path = Path("/dev/disk/by-uuid"),
) -> dict[str, dict[str, object]]:
    """Facts per block-backed major:minor seen in ``mounts`` (host read)."""
    uuids = {}
    if by_uuid.is_dir():
        uuids = {entry.resolve().name: entry.name for entry in by_uuid.iterdir()}
    devices: dict[str, dict[str, object]] = {}
    for mount in mounts:
        key = mount["major_minor"]
        if key in devices or key.startswith("0:"):
            continue
        name, disks = resolve_device(key, sys_root)
        if name is None:
            continue
        try:
            stat = os.statvfs(mount["mount_point"])
            size = stat.f_blocks * stat.f_frsize
            used = (stat.f_blocks - stat.f_bfree) * stat.f_frsize
        except OSError:
            size = used = None
        devices[key] = {
            "device": name,
            "disks": disks,
            "uuid": uuids.get(name),
            "size": size,
            "used": used,
        }
    return devices


def tree_bytes(path: str) -> tuple[int | None, bool]:
    """Allocated bytes under ``path``; ``partial`` when anything was unreadable."""
    try:
        total = os.lstat(path).st_blocks * 512
    except OSError:
        return None, True
    partial = False

    def failed(_: OSError) -> None:
        nonlocal partial
        partial = True

    for root, dirs, files in os.walk(path, onerror=failed):
        for name in dirs + files:
            try:
                total += os.lstat(os.path.join(root, name)).st_blocks * 512
            except OSError:
                partial = True
    return total, partial


def _option_names(options: dict | None) -> dict[str, str] | None:
    if not options:
        return None
    named = {key: value for key, value in options.items() if key in ("type", "device")}
    if "o" in options:
        named["o"] = ",".join(item.split("=", 1)[0] for item in options["o"].split(","))
    return named


def _volume_source(volume: dict) -> str:
    options = volume.get("Options") or {}
    if "bind" in (options.get("o") or "").split(",") and options.get("device"):
        return options["device"]
    return volume.get("Mountpoint") or ""


def skipped_secret_mounts(containers: list[dict]) -> int:
    return sum(
        is_secret_path(m.get("Source", "")) or is_secret_path(m.get("Destination", ""))
        for c in containers
        for m in c.get("Mounts") or []
    )


def _place(
    row: dict, source: str, mounts: list[dict[str, str]], devices: dict, tmpfs: bool
) -> dict:
    row.update(
        source=source or None,
        mount_point=None,
        fs_type=None,
        major_minor=None,
        device=None,
        disks=[],
        fs_uuid=None,
        fs_size_bytes=None,
        fs_used_bytes=None,
    )
    if tmpfs:
        row["media"] = "memory"
        return row
    mount = mount_for(source, mounts) if source.startswith("/") else None
    facts = devices.get(mount["major_minor"]) if mount else None
    if mount:
        row.update(
            mount_point=mount["mount_point"],
            fs_type=mount["fs_type"],
            major_minor=mount["major_minor"],
        )
    if not facts:
        row["media"] = "unknown"
        row["flags"].append("unknown_device")
        return row
    media = {disk["media"] for disk in facts["disks"]}
    row.update(
        device=facts["device"],
        disks=facts["disks"],
        fs_uuid=facts["uuid"],
        fs_size_bytes=facts["size"],
        fs_used_bytes=facts["used"],
        media=media.pop() if len(media) == 1 else ("mixed" if media else "unknown"),
    )
    return row


def inventory(
    containers: list[dict],
    volumes: list[dict],
    mountinfo: str,
    devices: dict[str, dict[str, object]],
) -> list[dict[str, object]]:
    mounts = parse_mountinfo(mountinfo)
    by_name = {volume["Name"]: volume for volume in volumes}
    attached: set[str] = set()
    rows: list[dict[str, object]] = []
    for container in containers:
        labels = (container.get("Config") or {}).get("Labels") or {}
        for mount in container.get("Mounts") or []:
            source, destination = mount.get("Source", ""), mount.get("Destination", "")
            if is_secret_path(source) or is_secret_path(destination):
                continue
            kind = mount.get("Type")
            volume = by_name.get(mount.get("Name", "")) if kind == "volume" else None
            row = {
                "kind": kind,
                "project": labels.get(PROJECT),
                "service": labels.get(SERVICE),
                "container": container.get("Name", "").lstrip("/"),
                "state": (container.get("State") or {}).get("Status"),
                "image_id": container.get("Image"),
                "volume": mount.get("Name") if kind == "volume" else None,
                "destination": destination,
                "driver": volume.get("Driver") if volume else None,
                "options": _option_names(volume.get("Options")) if volume else None,
                "flags": [] if PROJECT in labels else ["no_compose_labels"],
            }
            if volume:
                attached.add(volume["Name"])
                source = _volume_source(volume)
            rows.append(_place(row, source, mounts, devices, kind == "tmpfs"))
    for volume in volumes:
        if volume["Name"] in attached:
            continue
        row = {
            "kind": "volume",
            "project": (volume.get("Labels") or {}).get(PROJECT),
            "service": None,
            "container": None,
            "state": None,
            "image_id": None,
            "volume": volume["Name"],
            "destination": None,
            "driver": volume.get("Driver"),
            "options": _option_names(volume.get("Options")),
            "flags": ["orphan"],
        }
        rows.append(_place(row, _volume_source(volume), mounts, devices, False))
    return rows
