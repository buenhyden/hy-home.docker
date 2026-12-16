"""Keep the version in a locally built image tag equal to its Dockerfile base.

A locally built service such as ``hy/loki:3.7.8-seaweedfs`` names the upstream
version it wraps, but Renovate only bumps the Dockerfile ``FROM`` line, so the
tag kept naming a past release. For every SEC01 ledger row with a build source
whose Compose tag starts with a version, the Dockerfile ``FROM`` image with the
same name as the tag's repository sets the expected version; without one, an
``ARG <NAME>_VERSION=`` default does (a source build such as Gatus). An
unversioned tag gains the version as a prefix. A build file chosen as
``${VAR:-default}`` is read through its default. Rows with neither source, or a
build file chosen by a variable without a default, are not covered.

A composite tag ``<version>-<component><version>...[-r<n>]`` (the dev-pg
``18.7-ts2.32.1-pgbackrest2.60.1-r1`` and mng-pg ``18.7-pgbackrest2.60.1``)
keeps its leading version and ``-r`` rebuild counter and takes each component
version from the one place its Dockerfile names it (COMPONENT_SOURCES). An
unknown component, or a component the Dockerfile names with two versions, is
not covered. A row without a build that runs a sibling's built image (a
provision job) follows that sibling (expected_for).

--check exits 1 on a stale tag; --write rewrites the Compose ``image:`` lines.
Standard library only, so the Renovate post-upgrade step can run it as is.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LEDGER = "infra/09-platform-ops/security-updates/update-ledger.json"
TAG_VERSION = re.compile(r"^v?(\d+(?:\.\d+)+)")
ARG = re.compile(r"^ARG\s+(\w+)=(\S+)", re.M)
# A build file chosen as ``${VAR:-default}`` is the default unless overridden.
DEFAULTED = re.compile(r"\$\{\w+:?-([^}$]+)\}")
DOTTED = r"\d+(?:\.\d+)+"
COMPOSITE = re.compile(rf"({DOTTED})((?:-[a-z]+{DOTTED})+)(-r\d+)?")
COMPONENT = re.compile(rf"-([a-z]+)({DOTTED})")
# Where each composite tag component's version is written in its Dockerfile.
COMPONENT_SOURCES = {
    "ts": re.compile(rf"timescale/timescaledb(?:-ha)?:v?({DOTTED})"),
    "pgbackrest": re.compile(rf"pgbackrest/archive/refs/tags/release/({DOTTED})"),
}


def _name(ref):
    return ref.split("@", 1)[0].rsplit(":", 1)[0].rsplit("/", 1)[-1]


def expected_image(root, row):
    """Return the Compose image the row should declare, or None if not covered."""
    image, build = row.get("current_declared"), row.get("build_source")
    if not isinstance(image, str) or ":" not in image or not build:
        return None
    build = build if isinstance(build, dict) else {"context": build}
    dockerfile = DEFAULTED.sub(r"\1", build.get("dockerfile", "Dockerfile"))
    if "$" in dockerfile or "$" in build.get("context", ""):
        return None
    repo, tag = image.rsplit(":", 1)
    path = Path(root, row["compose_file"]).parent / build["context"] / dockerfile
    if not path.is_file():
        return None
    text = path.read_text()
    composite = COMPOSITE.fullmatch(tag)
    if composite:
        parts = _components(composite[2], text)
        return parts and f"{repo}:{composite[1]}{parts}{composite[3] or ''}"
    args = dict(ARG.findall(text))
    version = _base_version(text, args, _name(image))
    if version is None:
        return None
    current = TAG_VERSION.match(tag)
    rest = tag[current.end() :] if current else f"-{tag}"
    return f"{repo}:{version}{rest}"


def _components(tail, text):
    """Return the component suffix with Dockerfile versions, or None."""
    parts = []
    for name, _ in COMPONENT.findall(tail):
        source = COMPONENT_SOURCES.get(name)
        found = set(source.findall(text)) if source else set()
        if len(found) != 1:
            return None
        parts.append(f"-{name}{found.pop()}")
    return "".join(parts)


def expected_for(root, row, rows):
    """expected_image, or a built sibling's for a row that runs the same image."""
    own = expected_image(root, row)
    if own or row.get("build_source"):
        return own
    for other in rows:
        if (
            other.get("build_source")
            and other["compose_file"] == row["compose_file"]
            and other["current_declared"] == row["current_declared"]
        ):
            return expected_image(root, other)
    return None


def _base_version(text, args, name):
    for line in text.splitlines():
        words = line.split()
        if not words or words[0].upper() != "FROM":
            continue
        options = [word for word in words[1:] if not word.startswith("--")]
        if not options:
            continue
        ref = options[0]
        ref = re.sub(r"\$\{?(\w+)\}?", lambda m: args.get(m[1], m[0]), ref)
        base = ref.split("@", 1)[0]
        if ":" in base and _name(base) == name:
            version = TAG_VERSION.match(base.rsplit(":", 1)[1])
            if version:
                return version[1]
    declared = TAG_VERSION.fullmatch(
        args.get(re.sub(r"\W", "_", name).upper() + "_VERSION", "")
    )
    return declared[1] if declared else None


def _image_line(old):
    return re.compile(rf"(?m)^(\s*image:\s*){re.escape(old)}\s*$")


def stale(root, ledger):
    """Return {compose_file: {old image: new image}} for every stale tag.

    Only a tag still present in its Compose file counts; a ledger row that
    lags an already renamed tag is ledger_rebind's drift, not a stale tag.
    """
    result = {}
    for row in ledger["entries"]:
        old, new = row["current_declared"], expected_image(root, row)
        text = (root / row["compose_file"]).read_text()
        if new and new != old and _image_line(old).search(text):
            result.setdefault(row["compose_file"], {})[old] = new
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    root = args.repo_root.resolve()
    changes = stale(root, json.loads((root / LEDGER).read_text()))
    for compose, images in sorted(changes.items()):
        for old, new in sorted(images.items()):
            print(f"{compose}: {old} -> {new}")
        if args.write:
            path = root / compose
            text = path.read_text()
            for old, new in images.items():
                text = _image_line(old).sub(lambda m, new=new: m[1] + new, text)
            path.write_text(text)
    if changes and args.check:
        print("stale local image tags; run with --write", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
