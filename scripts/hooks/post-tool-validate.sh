#!/usr/bin/env bash
# post-tool-validate.sh — provider-neutral post-edit repository validation.
set -euo pipefail

check_only=1
while [[ "$#" -gt 0 ]]; do
  case "$1" in
  --check)
    check_only=1
    ;;
  --write)
    check_only=0
    ;;
  -h | --help)
    cat <<'EOF'
Usage: post-tool-validate.sh [--check | --write]

Consumes a hook JSON payload on stdin and validates changed files. The default
is non-mutating validation: diff, syntax, lint, and repo checks only, and it
reports a changed text file that --write would normalize.

Options:
  --check   Non-mutating validation (the default).
  --write   Normalize trailing whitespace and final newlines in the changed
            files. An explicit fix command; the runtime hook passes --check.
EOF
    exit 0
    ;;
  *)
    printf 'ERROR: unknown option: %s\n' "$1" >&2
    exit 2
    ;;
  esac
  shift
done

case "${HY_HOME_POST_TOOL_AUTO_FORMAT:-0}" in
1 | true | TRUE | yes | YES)
  check_only=0
  ;;
esac

case "${POST_TOOL_VALIDATE_CHECK_ONLY:-0}" in
1 | true | TRUE | yes | YES)
  check_only=1
  ;;
esac

PROJECT_DIR="${CODEX_PROJECT_DIR:-${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}}"
cd "$PROJECT_DIR"

TEXT_STYLE_CHECKER="$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/../validation/check-text-style.py"
HOOK_PAYLOAD_MODULE="$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/../lib/hooks/tool_payload.py"
CHANGED_PATH_TEXT="$(
  python3 -c '
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(sys.argv[2]).resolve().parents[3]))
from scripts.lib.hooks.tool_payload import decode_payload, edit_targets
try:
    edits = edit_targets(pathlib.Path(sys.argv[1]), decode_payload(sys.stdin.read()))
except Exception as error:
    raise SystemExit(f"ERROR: edit payload validation failed: {error}") from error
print("\n".join(dict.fromkeys(path for path, _ in edits)))
' "$PROJECT_DIR" "$HOOK_PAYLOAD_MODULE"
)"
if [[ -z "$CHANGED_PATH_TEXT" ]]; then
  exit 0
fi
mapfile -t CHANGED_PATHS <<<"$CHANGED_PATH_TEXT"

EXISTING_CHANGED_FILES=()
SHELL_STYLE_FILES=()
YAML_STYLE_FILES=()
JSON_SYNTAX_FILES=()
PYTHON_STYLE_FILES=()
MARKDOWN_STYLE_FILES=()
SCRIPT_STYLE_FILES=()
TEXT_STYLE_FILES=()
DOCKERFILES=()
WORKFLOW_FILES=()
TOML_FILES=()

for rel in "${CHANGED_PATHS[@]}"; do
  if [[ -f "$rel" && "$rel" != graphify-out/* ]]; then
    EXISTING_CHANGED_FILES+=("$rel")
    case "$rel" in
    *.md | *.sh | *.yml | *.yaml | *.json)
      TEXT_STYLE_FILES+=("$rel")
      ;;
    esac
  fi

  if [[ "$rel" =~ \.sh$ && -f "$rel" ]]; then
    SHELL_STYLE_FILES+=("$rel")
  fi
  if [[ "$rel" =~ \.ya?ml$ && -f "$rel" ]]; then
    YAML_STYLE_FILES+=("$rel")
  fi
  if [[ "$rel" =~ (^|/)(Dockerfile|Dockerfile\.[^/]+)$ && "$rel" != *.dockerignore && -f "$rel" ]]; then
    DOCKERFILES+=("$rel")
  fi
  if [[ "$rel" =~ ^\.github/workflows/.*\.ya?ml$ && -f "$rel" ]]; then
    WORKFLOW_FILES+=("$rel")
  fi
  if [[ "$rel" =~ \.toml$ && -f "$rel" ]]; then
    TOML_FILES+=("$rel")
  fi
  if [[ "$rel" =~ \.json$ && -f "$rel" ]]; then
    JSON_SYNTAX_FILES+=("$rel")
  fi
  if [[ "$rel" =~ \.pyi?$ && -f "$rel" && "$rel" != graphify-out/* ]]; then
    PYTHON_STYLE_FILES+=("$rel")
  fi
  if [[ "$rel" =~ \.([cm]?[jt]s|[jt]sx)$ && -f "$rel" && "$rel" != graphify-out/* ]]; then
    SCRIPT_STYLE_FILES+=("$rel")
  fi
  if [[ "$rel" =~ \.md$ && -f "$rel" && "$rel" != graphify-out/* && "$rel" != .claude/output-styles/* ]]; then
    MARKDOWN_STYLE_FILES+=("$rel")
  fi
done

if [[ "${#TEXT_STYLE_FILES[@]}" -gt 0 ]]; then
  text_style=(--check all)
  [[ "$check_only" -eq 1 ]] || text_style=(--write)
  python3 "$TEXT_STYLE_CHECKER" "${text_style[@]}" -- "${TEXT_STYLE_FILES[@]}"
fi

# `.pre-commit-config.yaml` registers no shfmt hook, so shell files have no
# registered formatting owner and this hook runs none. See
# `docs/00.workspace/04.quality/0002-quality-standards.md` section 10.
if [[ "${#SHELL_STYLE_FILES[@]}" -gt 0 ]]; then
  if command -v shellcheck >/dev/null 2>&1; then
    # Severity is owned solely by the `shellcheck` hook arguments in
    # `.pre-commit-config.yaml`; `.shellcheckrc` cannot set it. Matching that
    # owner keeps this hook from rejecting what the registered gate accepts.
    shellcheck --severity=warning "${SHELL_STYLE_FILES[@]}"
  else
    printf '%s\n' 'NOT_RUN shellcheck (tool not installed; the commit and CI gates still run it)' >&2
  fi
fi
if [[ "${#YAML_STYLE_FILES[@]}" -gt 0 ]]; then
  if command -v yamllint >/dev/null 2>&1; then
    yamllint -c .yamllint "${YAML_STYLE_FILES[@]}"
  else
    printf '%s\n' 'NOT_RUN yamllint (tool not installed; the commit and CI gates still run it)' >&2
  fi
fi
if [[ "${#PYTHON_STYLE_FILES[@]}" -gt 0 ]]; then
  if command -v ruff >/dev/null 2>&1; then
    ruff check "${PYTHON_STYLE_FILES[@]}"
    ruff format --check "${PYTHON_STYLE_FILES[@]}"
  else
    printf '%s\n' 'NOT_RUN ruff (tool not installed; the commit and CI gates still run it)' >&2
  fi
  if command -v ty >/dev/null 2>&1; then
    ty check --output-format concise "${PYTHON_STYLE_FILES[@]}"
  else
    printf '%s\n' 'NOT_RUN ty (tool not installed; the commit and CI gates still run it)' >&2
  fi
fi
if [[ "${#SCRIPT_STYLE_FILES[@]}" -gt 0 ]]; then
  if command -v oxfmt >/dev/null 2>&1 && command -v oxlint >/dev/null 2>&1; then
    if [[ "$check_only" -eq 0 ]]; then
      oxfmt "${SCRIPT_STYLE_FILES[@]}"
    fi
    oxfmt --check "${SCRIPT_STYLE_FILES[@]}"
    oxlint --deny-warnings "${SCRIPT_STYLE_FILES[@]}"
  else
    printf '%s\n' 'NOT_RUN oxfmt and oxlint (tools not installed; the commit and CI gates still run them)' >&2
  fi
fi
if [[ "${#MARKDOWN_STYLE_FILES[@]}" -gt 0 && -f .markdownlint-cli2.yaml ]]; then
  if command -v markdownlint-cli2 >/dev/null 2>&1; then
    markdownlint-cli2 --config .markdownlint-cli2.yaml "${MARKDOWN_STYLE_FILES[@]}"
  else
    printf '%s\n' 'NOT_RUN markdownlint-cli2 (tool not installed; the commit and CI gates still run it)' >&2
  fi
fi
if [[ "${#DOCKERFILES[@]}" -gt 0 ]]; then
  if command -v hadolint >/dev/null 2>&1; then
    hadolint "${DOCKERFILES[@]}"
  else
    printf '%s\n' 'NOT_RUN hadolint (tool not installed; the commit and CI gates still run it)' >&2
  fi
fi
if [[ "${#WORKFLOW_FILES[@]}" -gt 0 ]]; then
  if command -v actionlint >/dev/null 2>&1; then
    actionlint "${WORKFLOW_FILES[@]}"
  else
    printf '%s\n' 'NOT_RUN actionlint (tool not installed; the commit and CI gates still run it)' >&2
  fi
fi
if [[ "${#EXISTING_CHANGED_FILES[@]}" -gt 0 && -f .gitleaks.toml ]]; then
  # The output names the file and the rule; --redact keeps the value out of it.
  if command -v gitleaks >/dev/null 2>&1; then
    for file in "${EXISTING_CHANGED_FILES[@]}"; do
      gitleaks dir --no-banner --log-level=error --redact --verbose --config=.gitleaks.toml "$file"
    done
  else
    printf '%s\n' 'NOT_RUN gitleaks (tool not installed; the commit and CI gates still run it)' >&2
  fi
fi
# Repository checks that answer within two seconds. The slower ones (document
# links and metadata, catalog, manifest) and the governance contract stay with the commit and CI gates.
changed_match() {
  printf '%s\n' "${CHANGED_PATHS[@]}" | grep -qE "$1"
}
if changed_match '^\.github/(workflows/|workflow-contract\.yml$)' &&
  [[ -f scripts/validation/check-github-workflow-contract.py ]]; then
  python3 scripts/validation/check-github-workflow-contract.py
fi
if changed_match '^\.(agents|claude|codex)/|(^|/)AGENTS\.md$' &&
  [[ -f scripts/operations/provider_surface_renderer.py ]]; then
  python3 scripts/operations/provider_surface_renderer.py --check
fi
if changed_match '^infra/.*(docker-compose[^/]*\.ya?ml|Dockerfile[^/]*|\.Dockerfile)$' &&
  [[ -f scripts/operations/sync-tech-stack-versions.sh ]]; then
  bash scripts/operations/sync-tech-stack-versions.sh --check
fi
if [[ "${#EXISTING_CHANGED_FILES[@]}" -gt 0 ]]; then
  git diff --check -- "${EXISTING_CHANGED_FILES[@]}"
fi
if [[ "${#TOML_FILES[@]}" -gt 0 ]]; then
  python3 -c 'import sys, tomllib
for name in sys.argv[1:]:
    with open(name, "rb") as source:
        tomllib.load(source)' "${TOML_FILES[@]}"
fi
if [[ "${#JSON_SYNTAX_FILES[@]}" -gt 0 ]]; then
  for file in "${JSON_SYNTAX_FILES[@]}"; do
    python3 -m json.tool "$file" >/dev/null
  done
fi
