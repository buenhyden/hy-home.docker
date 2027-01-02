#!/bin/sh
# posix-shell pack `clean-workspace-tmp`: remove <root>/.workspace-tmp (harness adapter contract).
#
# Refuses a linked or mounted root or descendant, any unreadable subdirectory,
# and a root that resolves away from the repository. Prints
# {path, removed, existed}; exits 0, or 1 with {error} on stderr. POSIX sh only.
# SOURCE_TREES:
set -u

json_escape() {
  awk '
    BEGIN {
      for (i = 0; i < 32; i++) {
        ch = sprintf("%c", i)
        if (i == 8) esc[ch] = "\\b"
        else if (i == 9) esc[ch] = "\\t"
        else if (i == 10) esc[ch] = "\\n"
        else if (i == 12) esc[ch] = "\\f"
        else if (i == 13) esc[ch] = "\\r"
        else esc[ch] = sprintf("\\u%04x", i)
      }
      esc["\\"] = "\\\\"
      esc["\""] = "\\\""
      out = ""
      first = 1
    }
    {
      if (!first) out = out "\\n"
      first = 0
      n = length($0)
      for (i = 1; i <= n; i++) {
        c = substr($0, i, 1)
        out = out (c in esc ? esc[c] : c)
      }
    }
    END { printf "%s", out }
  ' <<EOF
$1
EOF
}

refuse() {
  printf '{"error": "%s"}\n' "$(json_escape "$1")" >&2
  exit 1
}

root=$(pwd)
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      [ "$#" -ge 2 ] || refuse "missing value for --root"
      case "$2" in -*) refuse "missing value for --root" ;; esac
      root=$2
      shift 2
      ;;
    *) refuse "unknown argument: $1" ;;
  esac
done

root=$(cd "$root" 2>/dev/null && pwd -P) || refuse "root is unreadable"
target="$root/.workspace-tmp"
escaped_target=$(json_escape "$target")

if [ -L "$target" ]; then
  refuse "refusing linked workspace-tmp root"
fi
if [ ! -e "$target" ]; then
  printf '{"path": "%s", "removed": false, "existed": false}\n' "$escaped_target"
  exit 0
fi
[ -d "$target" ] || refuse "refusing non-directory workspace-tmp path"
[ "$(cd "$target" 2>/dev/null && pwd -P)" = "$target" ] || refuse "workspace-tmp resolves away from root"

fs_device() {
  df -P "$1" 2>/dev/null | awk 'NR==2 {print $1}'
}

is_mount_dir() {
  dir=$1
  expected_dev=$2
  cur_dev=$(fs_device "$dir")
  [ -n "$cur_dev" ] || return 0
  [ "$cur_dev" = "$expected_dev" ] || return 0
  if command -v mountpoint >/dev/null 2>&1; then
    mountpoint -q "$dir" && return 0
  fi
  return 1
}

root_dev=$(fs_device "$root")
[ -n "$root_dev" ] || refuse "cannot verify filesystem device of root"
if is_mount_dir "$target" "$root_dev"; then
  refuse "refusing mounted workspace-tmp root"
fi

scan_err=$(find "$target" -print 2>&1 >/dev/null) || refuse "cannot inspect workspace-tmp"
[ -z "$scan_err" ] || refuse "cannot inspect workspace-tmp"

links=$(find "$target" -type l -print) || refuse "cannot inspect workspace-tmp"
[ -z "$links" ] || refuse "refusing link inside workspace-tmp"

dirs=$(find "$target" -type d -print) || refuse "cannot inspect workspace-tmp"
while IFS= read -r dir; do
  [ -n "$dir" ] || continue
  [ "$dir" = "$target" ] && continue
  if is_mount_dir "$dir" "$root_dev"; then
    refuse "refusing mount inside workspace-tmp"
  fi
done <<EOF
$dirs
EOF

rm -rf -- "$target" || refuse "removal failed"
printf '{"path": "%s", "removed": true, "existed": true}\n' "$escaped_target"
exit 0
