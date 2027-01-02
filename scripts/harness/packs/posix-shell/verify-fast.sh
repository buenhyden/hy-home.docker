#!/bin/sh
# posix-shell pack `verify-fast`: fast checks of changed files (harness adapter contract).
#
# Checks the shell syntax (`sh -n`) of files changed since --base (default
# HEAD) and of untracked files within a 15-second budget. A `.workspace-tmp/`
# left in the root is residue and exits 2 before any check. Prints one JSON
# line; exits 0 pass, 1 fail, 2 residue. POSIX sh only; JSON is not parsed by
# this pack.
# SOURCE_TREES:
set -u

BUDGET_SEC=15
MAX_SIZE=1000000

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

arg_error() {
  printf '{"error": "%s"}\n' "$(json_escape "$1")" >&2
  exit 1
}

root=$(pwd)
base=HEAD
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      [ "$#" -ge 2 ] || arg_error "missing value for --root"
      case "$2" in -*) arg_error "missing value for --root" ;; esac
      root=$2
      shift 2
      ;;
    --base)
      [ "$#" -ge 2 ] || arg_error "missing value for --base"
      case "$2" in -*) arg_error "missing value for --base" ;; esac
      base=$2
      shift 2
      ;;
    *) arg_error "unknown argument: $1" ;;
  esac
done

root=$(cd "$root" 2>/dev/null && pwd -P) || {
  printf '{"pack": "posix-shell", "status": "fail", "checked": 0, "failures": [{"path": ".", "check": "error: root is unreadable"}]}\n'
  exit 1
}

if [ -e "$root/.workspace-tmp" ] || [ -L "$root/.workspace-tmp" ]; then
  printf '{"pack": "posix-shell", "status": "residue", "checked": 0, "failures": []}\n'
  exit 2
fi

start_s=$(date +%s)
has_timeout=0
if command -v timeout >/dev/null 2>&1; then
  has_timeout=1
fi

run_timed() {
  elapsed=$(($(date +%s) - start_s))
  left=$((BUDGET_SEC - elapsed))
  [ "$left" -gt 0 ] || return 124
  if [ "$has_timeout" -eq 1 ]; then
    timeout "$left" "$@"
  else
    "$@"
  fi
}

unset_git_env() {
  for var in $(env | awk -F= '/^GIT_[A-Za-z0-9_]*=/{print $1}'); do
    unset "$var"
  done
}

collect_git() {
  (
    unset_git_env
    run_timed git -c core.quotepath=false -C "$root" "$@"
  )
}

git_error() {
  printf '{"pack": "posix-shell", "status": "fail", "checked": 0, "failures": [{"path": ".", "check": "%s"}]}\n' "$(json_escape "$1")"
  exit 1
}

tmp_file=$(mktemp) || git_error "error: cannot allocate temp file"
trap 'rm -f -- "$tmp_file"' EXIT HUP INT TERM

collect_git diff --name-only --diff-filter=ACMR -z "$base" -- >"$tmp_file"
rc=$?
if [ "$rc" -eq 124 ]; then
  git_error "budget"
fi
if [ "$rc" -ne 0 ]; then
  git_error "error: git diff failed"
fi
raw_diff=$(LC_ALL=C tr '\n\0' '\037\n' <"$tmp_file") || git_error "error: git diff decode failed"

collect_git ls-files --others --exclude-standard -z >"$tmp_file"
rc=$?
if [ "$rc" -eq 124 ]; then
  git_error "budget"
fi
if [ "$rc" -ne 0 ]; then
  git_error "error: git ls-files failed"
fi
raw_untracked=$(LC_ALL=C tr '\n\0' '\037\n' <"$tmp_file") || git_error "error: git ls-files decode failed"

case "${raw_diff}${raw_untracked}" in
  *"$(printf '\037')"*)
    git_error "error: newline in changed path is unsupported"
    ;;
esac

list=$(printf '%s\n%s\n' "$raw_diff" "$raw_untracked" | LC_ALL=C sort -u)

no_link_ancestors() {
  rel=$1
  cur=$root
  old_ifs=$IFS
  case $- in *f*) had_f=1 ;; *) had_f=0 ;; esac
  set -f
  IFS='/'
  for seg in $rel; do
    [ -n "$seg" ] || continue
    case "$seg" in ..)
      IFS=$old_ifs
      [ "$had_f" -eq 1 ] || set +f
      return 1
      ;;
    esac
    cur="$cur/$seg"
    if [ -L "$cur" ]; then
      IFS=$old_ifs
      [ "$had_f" -eq 1 ] || set +f
      return 1
    fi
  done
  IFS=$old_ifs
  [ "$had_f" -eq 1 ] || set +f
  return 0
}

checked=0
failures=""
while IFS= read -r relative; do
  [ -n "$relative" ] || continue
  elapsed=$(($(date +%s) - start_s))
  if [ "$elapsed" -ge "$BUDGET_SEC" ]; then
    item=$(printf '{"path": "%s", "check": "budget"}' "$(json_escape "$relative")")
    failures="${failures:+$failures, }$item"
    break
  fi
  base_name=$(basename -- "$relative")
  case "$base_name" in
    .sh | .bash) continue ;;
    *.sh | *.bash) ;;
    *) continue ;;
  esac
  no_link_ancestors "$relative" || continue
  file="$root/$relative"
  [ -f "$file" ] && [ ! -L "$file" ] || continue
  size=$(wc -c < "$file" 2>/dev/null | tr -d ' ') || continue
  [ "$size" -le "$MAX_SIZE" ] || continue
  checked=$((checked + 1))
  run_timed sh -n "$file" 2>/dev/null
  rc=$?
  if [ "$rc" -eq 124 ]; then
    item=$(printf '{"path": "%s", "check": "budget"}' "$(json_escape "$relative")")
    failures="${failures:+$failures, }$item"
    break
  elif [ "$rc" -ne 0 ]; then
    item=$(printf '{"path": "%s", "check": "shell-syntax"}' "$(json_escape "$relative")")
    failures="${failures:+$failures, }$item"
  fi
done <<EOF
$list
EOF

if [ -n "$failures" ]; then
  printf '{"pack": "posix-shell", "status": "fail", "checked": %s, "failures": [%s]}\n' "$checked" "$failures"
  exit 1
fi
printf '{"pack": "posix-shell", "status": "pass", "checked": %s, "failures": []}\n' "$checked"
exit 0
