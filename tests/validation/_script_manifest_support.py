from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPERATIONS_MANIFEST_PATHS = (
    "scripts/lib/document_governance/operations_catalog.py",
    "scripts/validation/check-operations-catalog.py",
)
REQUIRED_FIELDS = frozenset(
    {
        "path",
        "kind",
        "authority",
        "lifecycle",
        "mutation",
        "consumers",
        "disposition",
        "successor",
        "tests",
    }
)
KINDS = frozenset(
    {
        "contract",
        "dependency-manifest",
        "generator",
        "hook",
        "library",
        "operations",
        "runner",
        "validator",
    }
)
LIFECYCLES = frozenset({"active", "transition"})
MUTATIONS = frozenset({"none", "check-write", "runtime"})
DISPOSITIONS = frozenset({"retain", "merge", "delete", "rewrite"})
FORBIDDEN_EVIDENCE_PREFIXES = (
    "graphify-out/",
    "docs/98.archive/",
    "docs/04.execution/",
)
MUTATION_OVERRIDES = {
    "scripts/lib/ops/_openbao_copy_transport.py": "runtime",
    "scripts/lib/ops/openbao_consumer_migration.py": "runtime",
    "scripts/lib/ops/_secret_catalog_io.py": "check-write",
    "scripts/lib/ops/secret_catalog.py": "check-write",
    "scripts/lib/ops/workspace_inventory.py": "check-write",
    "scripts/lib/supply_chain/ledger_rebind.py": "check-write",
    "scripts/lib/supply_chain/local_image_tags.py": "check-write",
    "scripts/lib/ops/_workspace_render.py": "check-write",
    "scripts/lib/ops/smtp_contract.py": "runtime",
    "scripts/lib/ops/memory_capacity.py": "runtime",
    "scripts/lib/ops/store_identity.py": "runtime",
    "scripts/lib/ops/store_state.py": "runtime",
    "scripts/lib/ops/memory_cli.py": "runtime",
    "scripts/hooks/post-tool-validate.sh": "check-write",
    "scripts/validation/check-text-style.py": "check-write",
    "scripts/hooks/install-pre-push-guard.sh": "runtime",
    "scripts/operations/gen-secrets.sh": "runtime",
    "scripts/operations/retire-materials.py": "runtime",
    "scripts/operations/lab.py": "runtime",
    "scripts/operations/agent_memory.py": "runtime",
    "scripts/operations/memory_layout_migrate.py": "runtime",
    "scripts/operations/session_analysis.py": "runtime",
    "scripts/operations/task_forecast.py": "runtime",
    "scripts/operations/work_dispatch.py": "runtime",
    "scripts/operations/provider_surface_renderer.py": "check-write",
    "scripts/operations/secret-catalog.py": "check-write",
    "scripts/operations/workspace-inventory.py": "check-write",
    "scripts/operations/rehearse-sample-service-delivery.sh": "runtime",
    "scripts/lib/document_governance/metadata_validator.py": "check-write",
    "scripts/operations/sync-tech-stack-versions.sh": "check-write",
    "scripts/operations/sync-update-ledger.sh": "check-write",
    "scripts/security/seed-grype-db-cache.sh": "runtime",
    "scripts/security/verify-sample-service-supply-chain.sh": "runtime",
    "scripts/validation/check-document-metadata.py": "check-write",
    "scripts/operations/release.py": "runtime",
    "scripts/validation/run-agent-precommit-all-files.sh": "check-write",
    "scripts/operations/check-compose-core-readiness.sh": "runtime",
    "scripts/operations/prometheus-isolated-restore.py": "runtime",
    "scripts/operations/seaweedfs-isolated-restore.py": "runtime",
    "scripts/operations/mng-pg-immediate-restore-rehearsal.py": "runtime",
    "scripts/validation/validate-docker-compose.sh": "runtime",
    "scripts/lib/ops/compose_observation.py": "runtime",
    "scripts/lib/ops/compose_start.py": "runtime",
    "scripts/lib/ops/dispatch_process.py": "runtime",
    "scripts/lib/ops/docs_retrieval_eval.py": "runtime",
    "scripts/lib/ops/environment_admission.py": "runtime",
    "scripts/operations/compose-start.py": "runtime",
    "scripts/lib/ops/_notebook_models_http.py": "runtime",
    "scripts/lib/ops/notebook_models.py": "runtime",
    "scripts/operations/notebook-models.py": "runtime",
}


def tracked_paths(*pathspecs: str) -> set[str]:
    paths = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", *pathspecs],
        cwd=ROOT,
        text=True,
        check=True,
        capture_output=True,
    ).stdout.splitlines()
    return {path for path in paths if (ROOT / path).is_file()}


MANIFEST_CHECKER = ROOT / "scripts/validation/check-script-manifest.py"
_CHECKER = None


def load_manifest_checker():
    """Load the gate checker once; it owns manifest evidence semantics."""

    global _CHECKER
    if _CHECKER is None:
        spec = importlib.util.spec_from_file_location(
            "check_script_manifest", MANIFEST_CHECKER
        )
        if spec is None or spec.loader is None:
            raise RuntimeError(f"cannot load {MANIFEST_CHECKER}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        _CHECKER = module
    return _CHECKER


def reference_proves_use(reference: str, target: str, *, is_test: bool = False) -> bool:
    """Answer the gate's own evidence question about a declared reference.

    The grammar has a single owner. Only the inventory surfaces these manifest
    tests own are rejected here: they list every tracked path by construction,
    so naming one there is membership rather than use.
    """

    if reference in {"scripts/manifest.yaml", ".github/CODEOWNERS"}:
        return False
    if reference.startswith(FORBIDDEN_EVIDENCE_PREFIXES):
        return False
    text = (ROOT / reference).read_text(encoding="utf-8")
    return load_manifest_checker()._reference_proves_use(
        reference, text, target, is_test=is_test
    )


def is_runtime_authority(path: str) -> bool:
    return load_manifest_checker()._runtime_authority_type(ROOT, path) is not None


__all__ = tuple(name for name in globals() if not name.startswith("__"))
