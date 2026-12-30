#!/usr/bin/env sh
# Source this file before running local QA/CI commands from restricted agent shells.

qa_ci_append_path() {
  case ":${PATH:-}:" in
  *:"$1":*) ;;
  *) PATH="${PATH:+$PATH:}$1" ;;
  esac
}

qa_ci_add_dir() {
  if [ -d "$1" ]; then
    qa_ci_append_path "$1"
  fi
}

qa_ci_node_bin="${QA_CI_NODE_BIN:-}"

if [ -z "$qa_ci_node_bin" ]; then
  qa_ci_nvm_root="${NVM_DIR:-$HOME/.nvm}"
  if [ -d "$qa_ci_nvm_root/versions/node" ]; then
    # The version of .nvmrc, which is the hosted one; the names do not sort by version.
    qa_ci_top="$(git rev-parse --show-toplevel 2>/dev/null || :)"
    if [ -r "$qa_ci_top/.nvmrc" ]; then
      read -r qa_ci_node_version <"$qa_ci_top/.nvmrc"
      qa_ci_node_bin="$qa_ci_nvm_root/versions/node/v$qa_ci_node_version/bin"
    fi
  fi
fi

qa_ci_add_dir "$qa_ci_node_bin"
qa_ci_add_dir "$HOME/go/bin"
qa_ci_add_dir "$HOME/.local/bin"

if [ -n "${QA_CI_EXTRA_PATHS:-}" ]; then
  old_ifs="$IFS"
  IFS=:
  for qa_ci_extra_dir in $QA_CI_EXTRA_PATHS; do
    qa_ci_add_dir "$qa_ci_extra_dir"
  done
  IFS="$old_ifs"
fi

export PATH

qa_ci_is_sourced=0
if [ -n "${ZSH_EVAL_CONTEXT:-}" ]; then
  case "$ZSH_EVAL_CONTEXT" in
  *:file) qa_ci_is_sourced=1 ;;
  esac
elif [ -n "${BASH_SOURCE:-}" ] && [ "${BASH_SOURCE:-}" != "$0" ]; then
  qa_ci_is_sourced=1
fi

if [ "$qa_ci_is_sourced" -eq 0 ]; then
  missing=0
  for tool in git bash python3 ruff ty docker jq node npm uv pre-commit zizmor yamllint markdownlint-cli2 oxfmt oxlint shellcheck actionlint hadolint gitleaks cz; do
    if command -v "$tool" >/dev/null 2>&1; then
      printf '%s=%s\n' "$tool" "$(command -v "$tool")"
    else
      printf '%s=MISSING\n' "$tool"
      missing=1
    fi
  done
  # The same versions as the hosted checks, each read from the file that owns it.
  qa_ci_same() { # tool, pinned version, output of its version option
    command -v "$1" >/dev/null 2>&1 || return 0
    case " $(printf '%s' "$3" | tr '\n' ' ') " in
    *[!0-9.]"$2"[!0-9.]*) ;;
    *)
      printf '%s: not the pinned %s\n' "$1" "$2"
      missing=1
      ;;
    esac
  }
  qa_ci_hook() { # version of the hook whose repository path ends with $1
    sed -n "\\|repo: .*/$1\\(\.git\\)\{0,1\}\$|{n;s/.*rev: v//p;}" .pre-commit-config.yaml
  }
  qa_ci_requirement() { sed -n "s/^$1==//p" scripts/requirements*.txt; }
  if cd "$(dirname "$0")/../.." 2>/dev/null && command -v sed >/dev/null 2>&1; then
    qa_ci_same python3 "$(cat .python-version)" "$(python3 --version 2>&1)"
    qa_ci_same node "$(cat .nvmrc)" "$(node --version 2>&1)"
    qa_ci_same uv "$(sed -n "/setup-uv@/,/version:/s/.*version: '\(.*\)'/\1/p" .github/workflows/ci-quality.yml | head -n 1)" "$(uv --version 2>&1)"
    qa_ci_same ruff "$(qa_ci_hook ruff-pre-commit)" "$(ruff --version 2>&1)"
    qa_ci_same ty "$(sed -n 's/.*\[ty==\(.*\)\].*/\1/p' .pre-commit-config.yaml)" "$(ty --version 2>&1)"
    qa_ci_same markdownlint-cli2 "$(qa_ci_hook markdownlint-cli2)" "$(markdownlint-cli2 --version 2>&1)"
    qa_ci_same oxfmt "$(qa_ci_hook mirrors-oxfmt)" "$(oxfmt --version 2>&1)"
    qa_ci_same oxlint "$(qa_ci_hook mirrors-oxlint)" "$(oxlint --version 2>&1)"
    qa_ci_same yamllint "$(qa_ci_hook yamllint)" "$(yamllint --version 2>&1)"
    qa_ci_same actionlint "$(qa_ci_hook actionlint)" "$(actionlint -version 2>&1)"
    qa_ci_same hadolint "$(qa_ci_hook hadolint)" "$(hadolint --version 2>&1)"
    qa_ci_same gitleaks "$(qa_ci_hook gitleaks)" "$(gitleaks version 2>&1)"
    qa_ci_same zizmor "$(qa_ci_requirement zizmor)" "$(zizmor --version 2>&1)"
    qa_ci_same pre-commit "$(qa_ci_requirement pre-commit)" "$(pre-commit --version 2>&1)"
    qa_ci_same cz "$(qa_ci_requirement commitizen)" "$(cz version 2>&1)"
  fi
  exit "$missing"
fi
