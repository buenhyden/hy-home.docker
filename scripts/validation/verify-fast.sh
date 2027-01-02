#!/usr/bin/env bash
# verify-fast.sh - fast Docker/Infra-native verification entrypoint (<10s target).
# Checks: zero residual .workspace-tmp / .workspace directories, Docker Compose
# dry-run syntax, Conftest Rego policy presence/verify, fast Ruff + quiet targeted
# Python unittest, and OpsflowSmtp Node 80% coverage when touched.
set -euo pipefail

MODE="changed"
BASE_REF="origin/main"
ROOT=""

usage() {
  cat <<'EOF'
Usage: verify-fast.sh [--changed | --all] [--base-ref <ref>] [--root <dir>]

Fast native verification for hy-home.docker:
  1. Fails closed (exit 2) if temporary .workspace-tmp/, legacy .workspace/, or any
     forbidden agent/stage surface (.agent/, .gemini/, .cursor/, .windsurf/,
     docs/02.architecture/, GEMINI.md, AGENTS.override.md, CLAUDE.local.md, CODEX.md) exists.
  2. Runs `docker compose -f <file> config -q` for touched Compose manifests.
  3. Runs `conftest verify` (or checks policy presence) for touched Rego/Compose/Dockerfile files.
  4. Runs `ruff check --quiet` and targeted quiet `unittest` for touched Python files.
  5. Runs `OpsflowSmtp` `npm run test:coverage` (80% line/branch/function floor) when touched.
EOF
}

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --changed)
      MODE="changed"
      shift
      ;;
    --all)
      MODE="all"
      shift
      ;;
    --base-ref)
      [[ "$#" -ge 2 ]] || { echo "verify-fast: --base-ref requires a value" >&2; exit 2; }
      BASE_REF="$2"
      shift 2
      ;;
    --root)
      [[ "$#" -ge 2 ]] || { echo "verify-fast: --root requires a value" >&2; exit 2; }
      ROOT="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "verify-fast: unknown argument '$1'. Run with --help for valid options." >&2
      exit 2
      ;;
  esac
done

if [[ -z "$ROOT" ]]; then
  ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)"
fi
ROOT="$(cd -- "$ROOT" && pwd -P)"
# Strip inherited Git hook environment variables so child tests and tools
# cannot accidentally mutate an outer repository's GIT_DIR.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES

START_TS="$(date +%s)"
CHECKS_RUN=0

# 1. Zero-residual temporary & forbidden agent/stage surface guard (fail closed exit 2)
for forbidden_dir in \
  ".workspace-tmp" \
  ".workspace" \
  ".agent" \
  ".gemini" \
  ".cursor" \
  ".windsurf" \
  "docs/02.architecture"
do
  if [[ -e "$ROOT/$forbidden_dir" ]]; then
    printf 'verify-fast: forbidden directory found (%s). Strictly 3 agent dirs (.agents, .claude, .codex) and zero residual temp/retired-stage dirs are allowed. Remove it before proceeding: rm -rf %s\n' \
      "$forbidden_dir" "$ROOT/$forbidden_dir" >&2
    exit 2
  fi
done

while IFS= read -r forbidden_file; do
  [[ -n "$forbidden_file" ]] || continue
  rel_forbidden="${forbidden_file#"$ROOT"/}"
  printf 'verify-fast: forbidden instruction file found (%s). Strictly 2 instruction files (AGENTS.md, CLAUDE.md) are allowed. Remove it before proceeding: rm -f %s\n' \
    "$rel_forbidden" "$forbidden_file" >&2
  exit 2
done < <(
  find "$ROOT" \
    \( -path "$ROOT/.git" -o -path "$ROOT/.worktrees" -o -name "node_modules" \) -prune -o \
    -type f \( -name "GEMINI.md" -o -name "AGENTS.override.md" -o -name "CLAUDE.local.md" -o -name "CODEX.md" \) -print
)
CHECKS_RUN=$((CHECKS_RUN + 1))

# Resolve Python and Ruff binaries without inventing foreign runtimes
PYTHON_BIN=""
if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON_BIN="$ROOT/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="$(command -v python3)"
fi

RUFF_BIN=""
if [[ -x "$ROOT/.venv/bin/ruff" ]]; then
  RUFF_BIN="$ROOT/.venv/bin/ruff"
elif command -v ruff >/dev/null 2>&1; then
  RUFF_BIN="$(command -v ruff)"
fi

# 2. Collect target files
CHANGED_FILES=()
if [[ "$MODE" == "changed" ]] && git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if git -C "$ROOT" rev-parse --verify "$BASE_REF" >/dev/null 2>&1; then
    while IFS= read -r path; do
      [[ -n "$path" ]] && CHANGED_FILES+=("$path")
    done < <(git -C "$ROOT" diff --name-only --diff-filter=ACMRT "$BASE_REF"...HEAD 2>/dev/null || true)
  fi
  while IFS= read -r path; do
    [[ -n "$path" ]] && CHANGED_FILES+=("$path")
  done < <(git -C "$ROOT" diff --name-only --diff-filter=ACMRT HEAD 2>/dev/null || true)
  while IFS= read -r path; do
    [[ -n "$path" ]] && CHANGED_FILES+=("$path")
  done < <(git -C "$ROOT" diff --cached --name-only --diff-filter=ACMRT 2>/dev/null || true)
fi

# Deduplicate changed files
UNIQUE_FILES=()
if [[ "${#CHANGED_FILES[@]}" -gt 0 ]]; then
  while IFS= read -r path; do
    [[ -n "$path" ]] && UNIQUE_FILES+=("$path")
  done < <(printf '%s\n' "${CHANGED_FILES[@]}" | sort -u)
fi

# 3. Docker Compose dry-run config check
COMPOSE_FILES=()
REGO_NEEDED=0
PY_FILES=()
PY_TEST_MODULES=()
OPSFLOW_TOUCHED=0

if [[ "$MODE" == "all" ]]; then
  [[ -f "$ROOT/docker-compose.yml" ]] && COMPOSE_FILES+=("docker-compose.yml")
  [[ -d "$ROOT/infra/11-quality/conftest/policy" ]] && REGO_NEEDED=1
  [[ -f "$ROOT/infra/07-workflow/n8n/workloads/manifest-outbox-notifier/nodes/OpsflowSmtp/package.json" ]] && OPSFLOW_TOUCHED=1
else
  for rel in "${UNIQUE_FILES[@]}"; do
    [[ -f "$ROOT/$rel" ]] || continue
    case "$rel" in
      docker-compose.yml|infra/*/docker-compose.yml|examples/*/docker-compose.yml)
        COMPOSE_FILES+=("$rel")
        REGO_NEEDED=1
        ;;
      infra/11-quality/conftest/*|*Dockerfile*)
        REGO_NEEDED=1
        ;;
      infra/07-workflow/n8n/workloads/manifest-outbox-notifier/nodes/OpsflowSmtp/*)
        OPSFLOW_TOUCHED=1
        ;;
      *.py)
        PY_FILES+=("$rel")
        if [[ "$rel" == tests/* && "$(basename "$rel")" == test_*.py ]]; then
          mod="${rel%.py}"
          PY_TEST_MODULES+=("${mod//\//.}")
        elif [[ "$rel" == scripts/lib/* ]]; then
          base="$(basename "$rel")"
          dir="$(dirname "$rel")"
          mirror="tests/${dir#scripts/}/test_${base}"
          if [[ -f "$ROOT/$mirror" ]]; then
            mod="${mirror%.py}"
            PY_TEST_MODULES+=("${mod//\//.}")
          fi
        fi
        ;;
    esac
  done
fi

if [[ "${#COMPOSE_FILES[@]}" -gt 0 ]]; then
  if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
    env_args=()
    if [[ ! -f "$ROOT/.env" ]]; then
      env_args=(--env-file /dev/null)
    fi
    for cfile in "${COMPOSE_FILES[@]}"; do
      (cd "$ROOT" && docker compose "${env_args[@]}" -f "$cfile" config -q >/dev/null)
      CHECKS_RUN=$((CHECKS_RUN + 1))
    done
  fi
fi

# 4. Conftest Rego policy check
if [[ "$REGO_NEEDED" -eq 1 && -d "$ROOT/infra/11-quality/conftest/policy" ]]; then
  if command -v conftest >/dev/null 2>&1; then
    (cd "$ROOT" && conftest verify -p infra/11-quality/conftest/policy >/dev/null)
  else
    for rego in compose.rego dockerfile.rego; do
      if [[ ! -s "$ROOT/infra/11-quality/conftest/policy/$rego" ]]; then
        printf 'verify-fast: missing or empty Rego policy %s\n' "$rego" >&2
        exit 1
      fi
    done
  fi
  CHECKS_RUN=$((CHECKS_RUN + 1))
fi

# 5. Fast Python lint + targeted quiet unittest
if [[ "${#PY_FILES[@]}" -gt 0 && -n "$RUFF_BIN" ]]; then
  (cd "$ROOT" && "$RUFF_BIN" check --quiet "${PY_FILES[@]}")
  CHECKS_RUN=$((CHECKS_RUN + 1))
fi

if [[ "${#PY_TEST_MODULES[@]}" -gt 0 && -n "$PYTHON_BIN" ]]; then
  DEDUP_MODS=()
  while IFS= read -r mod; do
    [[ -n "$mod" ]] && DEDUP_MODS+=("$mod")
  done < <(printf '%s\n' "${PY_TEST_MODULES[@]}" | sort -u)
  (
    cd "$ROOT"
    unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
    "$PYTHON_BIN" -m unittest -b "${DEDUP_MODS[@]}" >/dev/null
  )
  CHECKS_RUN=$((CHECKS_RUN + 1))
fi

# 6. Governed secret-scan allowlist fail-closed check (exit 2 on invalid/expired)
if [[ -e "$ROOT/.agents/config/secret-scan-allowlist.json" && -n "$PYTHON_BIN" && -f "$ROOT/scripts/validation/check-secret-scan-allowlist.py" ]]; then
  (cd "$ROOT" && PYTHONPATH="$ROOT" "$PYTHON_BIN" "$ROOT/scripts/validation/check-secret-scan-allowlist.py" --root "$ROOT" >/dev/null)
  CHECKS_RUN=$((CHECKS_RUN + 1))
fi

# 6b. Root permanent folder README.md drift check (#5), root folder whitelist (#20), and instruction budgets (#8)
if [[ -n "$PYTHON_BIN" && -f "$ROOT/scripts/lib/harness/deep_guards.py" ]]; then
  for subcmd in root-readmes root-folders instruction-budgets; do
    if ! out="$(cd "$ROOT" && PYTHONPATH="$ROOT" "$PYTHON_BIN" -m scripts.lib.harness.deep_guards "$subcmd" --root "$ROOT" 2>&1)"; then
      printf 'verify-fast: deep_guards %s failed: %s\n' "$subcmd" "$out" >&2
      exit 2
    fi
  done
  CHECKS_RUN=$((CHECKS_RUN + 3))
fi

# 6c. 4-layer AI Agent Sandbox self-check (Sec 2.5)
if [[ -n "$PYTHON_BIN" && -f "$ROOT/scripts/lib/harness/sandbox_runner.py" && -f "$ROOT/.claude/settings.json" && -f "$ROOT/.codex/config.toml" ]]; then
  if ! out="$(cd "$ROOT" && PYTHONPATH="$ROOT" "$PYTHON_BIN" -m scripts.lib.harness.sandbox_runner check --root "$ROOT" 2>&1)"; then
    printf 'verify-fast: sandbox:check failed: %s\n' "$out" >&2
    exit 2
  fi
  CHECKS_RUN=$((CHECKS_RUN + 1))
fi

# 7. OpsflowSmtp Node 80% coverage floor
OPSFLOW_DIR="$ROOT/infra/07-workflow/n8n/workloads/manifest-outbox-notifier/nodes/OpsflowSmtp"
if [[ "$OPSFLOW_TOUCHED" -eq 1 && -d "$OPSFLOW_DIR/node_modules" ]] && command -v npm >/dev/null 2>&1; then
  (cd "$OPSFLOW_DIR" && npm run --silent test:coverage >/dev/null)
  CHECKS_RUN=$((CHECKS_RUN + 1))
fi

ELAPSED=$(( $(date +%s) - START_TS ))
printf 'PASS: verify-fast (%ss, mode=%s, checks=%d)\n' "$ELAPSED" "$MODE" "$CHECKS_RUN"
