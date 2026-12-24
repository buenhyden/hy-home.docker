#!/usr/bin/env bash
# Build the Blog-data Gateway image from one exact commit, with the Dockerfile's
# own build-context allowlist, so that a file the Dockerfile COPYs is never
# missing. Needs gh access to the private Blog-data repository.
# Usage: build-image.sh <40-character blog-data commit>
set -euo pipefail

commit=${1:-}
if [[ ! $commit =~ ^[a-f0-9]{40}$ ]]; then
  printf 'usage: build-image.sh <40-character blog-data commit>\n' >&2
  exit 2
fi
dir=$(mktemp -d)
# Git keeps its objects read-only, so a plain rm would ask in a terminal.
trap 'chmod -R u+w "$dir" && rm -r "$dir"' EXIT
# The empty helper drops the configured ones, so none of them stores the token.
blog() { git -C "$dir" -c credential.helper= -c "credential.helper=!gh auth git-credential" "$@"; }

git init -q "$dir"
git -C "$dir" remote add origin "https://github.com/buenhyden/blog-data.git"
blog fetch -q --depth 1 --filter=blob:none origin "$commit"
git -C "$dir" sparse-checkout set --no-cone /.github/docker/
blog checkout -q FETCH_HEAD
[ "$(git -C "$dir" rev-parse HEAD)" = "$commit" ]
# "!path/**" and "!file" re-include lines become sparse patterns.
mapfile -t paths < <(sed -n 's#^!\(.*\)$#/\1#p' "$dir/.github/docker/ingestion.Dockerfile.dockerignore" | sed 's#/\*\*$#/#')
[ "${#paths[@]}" -gt 0 ]
git -C "$dir" sparse-checkout set --no-cone "${paths[@]}"
blog checkout -q FETCH_HEAD
docker build -q -f "$dir/.github/docker/ingestion.Dockerfile" -t "hy-home/blog-ingestion:$commit" "$dir"
