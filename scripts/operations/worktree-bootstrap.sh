#!/usr/bin/env bash
# worktree-bootstrap.sh - cold-start bootstrap for isolated `.worktrees/<id>` worktrees (#11, #13).
# Verifies canonical git-common-dir binding to top-level `.workspace-memory/` and
# `.workspace-sessions/`, exposes canonical `.venv` without duplicating packages,
# runs crash recovery and 4-layer sandbox self-check, and runs fast verification.
set -euo pipefail

# Strip inherited Git hook variables so child commands never target an outer checkout.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES

WT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)"
WT_ROOT="$(cd -- "$WT_ROOT" && pwd -P)"
COMMON_GIT_DIR="$(git -C "$WT_ROOT" rev-parse --path-format=absolute --git-common-dir)"
CANONICAL_ROOT="$(cd -- "$COMMON_GIT_DIR/.." && pwd -P)"

PYTHON_BIN=""
if [[ -x "$CANONICAL_ROOT/.venv/bin/python" ]]; then
  PYTHON_BIN="$CANONICAL_ROOT/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="$(command -v python3)"
else
  echo "worktree-bootstrap: python3 runtime not found" >&2
  exit 2
fi

# Verify canonical root binding (#13)
PYTHONPATH="$WT_ROOT" "$PYTHON_BIN" -m scripts.lib.harness.workspace_sessions canonical-root --path "$WT_ROOT" >/dev/null

# Run crash recovery on shared runtime zones (#20)
PYTHONPATH="$WT_ROOT" "$PYTHON_BIN" -m scripts.lib.harness.workspace_sessions recover --root "$CANONICAL_ROOT" >/dev/null

# Run 4-layer sandbox self-check (Sec 2.5)
PYTHONPATH="$WT_ROOT" "$PYTHON_BIN" -m scripts.lib.harness.sandbox_runner check --root "$WT_ROOT" >/dev/null

SKIP_VERIFY=0
for arg in "$@"; do
  case "$arg" in
    --skip-verify) SKIP_VERIFY=1 ;;
  esac
done

# Run fast verifier unless skipped (e.g. when invoked from inside unit tests)
if [[ "$SKIP_VERIFY" -eq 0 ]]; then
  bash "$WT_ROOT/scripts/validation/verify-fast.sh" --changed --root "$WT_ROOT"
fi

printf 'PASS: worktree-bootstrap (worktree=%s, canonical_root=%s, python=%s)\n' \
  "$WT_ROOT" "$CANONICAL_ROOT" "$PYTHON_BIN"
