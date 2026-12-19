from __future__ import annotations

import dataclasses
import enum
import errno
import json
import os
import pathlib
import re
import stat
import subprocess
import sys
from collections.abc import Mapping

if __package__ in {None, ""}:
    _BOOTSTRAP_ROOT = pathlib.Path(__file__).resolve().parents[3]
    if str(_BOOTSTRAP_ROOT) not in sys.path:
        sys.path.insert(0, str(_BOOTSTRAP_ROOT))

_CONTRACT_PATH = pathlib.PurePosixPath(".github/workflow-contract.yml")
_MAX_CONTRACT_BYTES = 1024 * 1024
_MAX_JSON_DEPTH = 256
_MAX_GATE_NODES = 2048
_MAX_GATE_EDGES = 8192
_GIT_TIMEOUT_SECONDS = 5
MAX_MANIFEST_BYTES = 1_048_576
MAX_MANIFEST_DEPTH = 64
PUBLIC_SUITE_NAMES = (
    "agent-governance",
    "document-contract",
    "document-graph",
    "document-lifecycle",
    "operations",
    "repository-integrity",
)
EXECUTION_CONTEXT_NAMES = (
    "local",
    "pull_request",
    "push",
    "workflow_dispatch",
)
_MAX_EXECUTION_ARGV = 8
_MAX_ARGUMENT_LENGTH = 64
_LONG_OPTION = re.compile(r"^--[a-z][a-z0-9-]*$")
_ARGUMENT_VALUE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")
_REJECTED_OPTIONS = frozenset({"--help"})
_COMPLETE_CAPABILITY_ARGV = {
    "check-agent-governance-contract.py": (
        "--mode",
        "repository",
        "--section",
        "all",
    ),
    "check-document-links.py": ("--mode", "all"),
    "check-document-metadata.py": ("--mode", "check-changed"),
    "check-supply-chain-policy.py": ("--check",),
}
_REQUIRED_PUBLIC_VALIDATOR_BINDINGS = {
    "leaf.conftest-policy": (
        "scripts/validation/check-conftest-policy.sh",
        ("--mode", "corpus"),
    ),
    "leaf.conftest-policy-tests": (
        "scripts/validation/check-conftest-policy.sh",
        ("--mode", "verify"),
    ),
}
_TOP_LEVEL_FIELDS = frozenset(
    {
        "schema_version",
        "workflows",
        "gate_nodes",
        "public_gate",
        "execution_evidence",
        "actions",
    }
)
DOCUMENT_REGRESSION_GATE_IDS = (
    "leaf.document-governance-structure-regressions",
    "leaf.document-governance-links-regressions",
    "leaf.document-governance-lifecycle-regressions",
    "leaf.document-governance-contract-regressions",
    "leaf.document-governance-operations-regressions",
)
_OPTIONAL_CHANGED_ROOT_GATE_IDS = (
    "ci.dependency-vulnerability-audit",
    "ci.frontend-quality",
    "ci.opsflow-smtp-node-package",
    "ci.storybook-coverage",
    "ci.zizmor",
    "leaf.compose-baseline-regressions",
    "leaf.ai-web-gate-regressions",
    "leaf.openbao-contract-regressions",
    "leaf.n8n-workflow-regressions",
    "leaf.image-pin-regressions",
    "leaf.local-document-corpus-lifecycle-tests",
    "leaf.local-document-metadata-tests",
    *DOCUMENT_REGRESSION_GATE_IDS,
    "leaf.operations-catalog",
    "leaf.p03-hermes",
    "leaf.p11-hermes",
    "leaf.release-regressions",
    "leaf.local-script-manifest",
    "leaf.local-shell-syntax",
    "leaf.local-tech-stack-version-drift",
    "leaf.repo-contracts-control-plane-regressions",
    "leaf.repository-integrity-regressions",
    "leaf.execution-environment-regressions",
    "leaf.storybook-contract",
    "leaf.wiki-contract-regressions",
    "local.workflow-harness",
)
_RESERVED_JOB_NAMES = frozenset({"candidate-quality", "main-security"})
HOSTED_UNIT_GATE_IDS = frozenset(
    {
        "leaf.ci-gate-adapter-regressions",
        "leaf.ci-gate-contract-regressions",
        "leaf.ci-gate-runner-regressions",
        "leaf.compose-baseline-regressions",
        "leaf.ai-web-gate-regressions",
        "leaf.openbao-contract-regressions",
        "leaf.n8n-workflow-regressions",
        "leaf.conftest-policy-tests",
        *DOCUMENT_REGRESSION_GATE_IDS,
        "leaf.image-pin-regressions",
        "leaf.local-document-corpus-lifecycle-tests",
        "leaf.local-document-metadata-tests",
        "leaf.local-hook-rule-tests",
        "leaf.release-regressions",
        "leaf.repo-contracts-control-plane-regressions",
        "leaf.repository-integrity-regressions",
        "leaf.execution-environment-regressions",
        "leaf.supply-chain-fixture-policy",
        "leaf.wiki-contract-regressions",
        "leaf.workflow-contract-regressions",
    }
)
_LOCAL_AGGREGATE_CHILDREN = {
    "local.document-corpus-lifecycle": ("leaf.local-document-corpus-lifecycle",),
    "local.workflow-harness": (
        "leaf.ci-gate-contract-regressions",
        "leaf.ci-gate-runner-regressions",
        "leaf.ci-gate-adapter-regressions",
        "leaf.workflow-contract-regressions",
        "leaf.repo-contracts-control-plane-regressions",
        "leaf.ci-precommit-regressions",
        "leaf.workflow-contract",
    ),
    "local.supply-chain": (
        "leaf.supply-chain-fixture-policy",
        "leaf.supply-chain-deterministic-policy",
    ),
    "local.compose-validation": ("leaf.compose-validation",),
    "local.infrastructure-hardening": ("leaf.infrastructure-hardening",),
    "local.template-security-baseline": (
        "leaf.template-security-baseline",
        # Added 2026-09-23. Rego policy tests over infra/ (POL-0095).
        "leaf.conftest-policy",
        "leaf.conftest-policy-tests",
        # Added 2026-08-29. Carries the failing-case suite for both Compose
        # baseline gates into the local profiles.
        "leaf.compose-baseline-regressions",
        # 2026-12-19: AI web gate, OpenBao, and n8n consumer suites split out
        # of the Compose-baseline bundle for narrower routing and parallel runs.
        "leaf.ai-web-gate-regressions",
        "leaf.openbao-contract-regressions",
        "leaf.n8n-workflow-regressions",
        # A08 2026-12-15: the image pin, ledger and tech-stack consumers split
        # out of the Compose-baseline and repository-integrity bundles so a
        # digest-only update can run them without the unrelated bundles.
        "leaf.image-pin-regressions",
        # C07 2026-12-02: the wiki consumer contract tests split out of the
        # Compose-baseline bundle stay reachable from the same route.
        "leaf.wiki-contract-regressions",
        # R01 2026-11-23: the LAB and execution-admission consumers split out
        # of the Compose-baseline bundle stay reachable from the same route.
        "leaf.execution-environment-regressions",
    ),
}
_REQUIRED_ACTIVE_AGGREGATE_CHILDREN = {
    "ci.dependency-vulnerability-audit": ("leaf.dependency-vulnerability-audit",),
    "ci.docs-traceability": ("leaf.docs-traceability",),
    "ci.frontend-quality": (
        "setup.frontend-node-dependencies",
        "leaf.frontend-lint",
        "leaf.frontend-typecheck",
        "leaf.frontend-build",
        "leaf.frontend-quality",
    ),
    "ci.commit-message-contract": ("leaf.commit-message-contract",),
    "ci.storybook-coverage": (
        "setup.frontend-node-dependencies",
        "setup.storybook-playwright",
        "leaf.storybook-coverage",
    ),
    "ci.opsflow-smtp-node-package": (
        "setup.opsflow-smtp-node-dependencies",
        "leaf.opsflow-smtp-npm-production-audit",
        "leaf.opsflow-smtp-node-coverage",
        "leaf.opsflow-smtp-package",
    ),
    "ci.zizmor": ("leaf.zizmor",),
}
_EXACT_ORDER_ACTIVE_AGGREGATES = frozenset({"ci.opsflow-smtp-node-package"})
_SETUP_PREREQUISITES = {
    "setup.storybook-playwright": ("setup.frontend-node-dependencies",),
    "leaf.frontend-lint": ("setup.frontend-node-dependencies",),
    "leaf.frontend-typecheck": ("setup.frontend-node-dependencies",),
    "leaf.frontend-build": ("setup.frontend-node-dependencies",),
    "leaf.frontend-quality": ("setup.frontend-node-dependencies",),
    "leaf.storybook-coverage": (
        "setup.frontend-node-dependencies",
        "setup.storybook-playwright",
    ),
    "leaf.opsflow-smtp-node-coverage": ("setup.opsflow-smtp-node-dependencies",),
    "leaf.opsflow-smtp-npm-production-audit": ("setup.opsflow-smtp-node-dependencies",),
    "leaf.opsflow-smtp-package": (
        "setup.opsflow-smtp-node-dependencies",
        "leaf.opsflow-smtp-node-coverage",
    ),
}
_SECRET_ENV_SHAPE = re.compile(
    r"(?:SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIAL|AUTH|API_KEY|PRIVATE_KEY)",
    re.IGNORECASE,
)
_ENV_KEY = re.compile(r"[A-Z_][A-Z0-9_]*\Z")
_ADMITTED_ENV_KEYS = frozenset(
    # Exactly the keys some gate node declares. The runner reads EVENT_NAME,
    # PR_BASE_SHA, PR_HEAD_SHA, and PUSH_BEFORE_SHA from its controller, so
    # they are not admitted here; a node that needs one is added deliberately.
    {
        "CI",
        "GITHUB_ACTIONS",
        "PR_BASE_SHA",
        "PR_HEAD_SHA",
        "TEMPLATE_GATE_BASE",
    }
)
_IDENTIFIER = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*\Z")


class GateKind(enum.StrEnum):
    LEAF = "leaf"
    AGGREGATE = "aggregate"
    SETUP = "setup"


@dataclasses.dataclass(frozen=True, order=True, slots=True)
class GateFinding:
    code: str
    path: str
    message: str


class GateContractError(ValueError):
    def __init__(self, code: str, path: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.path = path
        self.message = message


class ManifestContractError(ValueError):
    """Raised when the bounded script-manifest input cannot be trusted."""


def load_manifest_document(path: pathlib.Path) -> object:
    """Read the manifest through one bounded, no-follow YAML boundary."""
    import yaml

    from scripts.lib.document_governance.frontmatter import safe_load_unique

    def snapshot(value: os.stat_result) -> tuple[int, ...]:
        return (
            value.st_dev,
            value.st_ino,
            value.st_mode,
            value.st_size,
            value.st_mtime_ns,
            value.st_ctime_ns,
        )

    def ancestor_snapshot(value: os.stat_result) -> tuple[int, ...]:
        return (value.st_dev, value.st_ino, value.st_mode)

    descriptors: list[int] = []
    try:
        absolute = path.absolute()
        if ".." in absolute.parts:
            raise ValueError("parent traversal is forbidden")
        directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        parent = os.open(os.path.sep, directory_flags)
        descriptors.append(parent)
        ancestors: list[tuple[int, str, int, os.stat_result]] = []
        for name in absolute.parts[1:-1]:
            child = os.open(name, directory_flags, dir_fd=parent)
            descriptors.append(child)
            ancestors.append((parent, name, child, os.fstat(child)))
            parent = child
        before = os.stat(absolute.name, dir_fd=parent, follow_symlinks=False)
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_MANIFEST_BYTES:
            raise ValueError("expected a bounded regular file")
        descriptor = os.open(
            absolute.name,
            os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
            dir_fd=parent,
        )
        descriptors.append(descriptor)
        if snapshot(os.fstat(descriptor)) != snapshot(before):
            raise ValueError("file changed before read")
        raw = bytearray()
        while len(raw) <= MAX_MANIFEST_BYTES:
            chunk = os.read(
                descriptor,
                min(65_536, MAX_MANIFEST_BYTES + 1 - len(raw)),
            )
            if not chunk:
                break
            raw.extend(chunk)
        if len(raw) != before.st_size or len(raw) > MAX_MANIFEST_BYTES:
            raise ValueError("file changed or exceeded its byte limit")
        if snapshot(os.fstat(descriptor)) != snapshot(before) or snapshot(
            os.stat(absolute.name, dir_fd=parent, follow_symlinks=False)
        ) != snapshot(before):
            raise ValueError("file changed during read")
        for ancestor, name, child, expected in ancestors:
            if ancestor_snapshot(os.fstat(child)) != ancestor_snapshot(
                expected
            ) or ancestor_snapshot(
                os.stat(name, dir_fd=ancestor, follow_symlinks=False)
            ) != ancestor_snapshot(expected):
                raise ValueError("ancestor changed during read")
        source = raw.decode("utf-8")
        depth = 0
        for event in yaml.parse(source):
            if isinstance(event, yaml.events.AliasEvent) or getattr(
                event, "anchor", None
            ):
                raise ValueError("YAML aliases and anchors are forbidden")
            if isinstance(
                event,
                (yaml.events.MappingStartEvent, yaml.events.SequenceStartEvent),
            ):
                depth += 1
                if depth > MAX_MANIFEST_DEPTH:
                    raise ValueError("YAML depth limit exceeded")
            elif isinstance(
                event,
                (yaml.events.MappingEndEvent, yaml.events.SequenceEndEvent),
            ):
                depth -= 1
        return safe_load_unique(source)
    except (OSError, UnicodeError, yaml.YAMLError, ValueError, RecursionError) as error:
        raise ManifestContractError(f"manifest input is invalid: {error}") from error
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


def validate_public_execution_argv(
    path: pathlib.PurePosixPath, argv: tuple[str, ...]
) -> None:
    """Admit bounded public-validator arguments and complete modal capability."""

    if len(argv) > _MAX_EXECUTION_ARGV:
        raise GateContractError(
            "ci-gate-validator-arguments",
            path.as_posix(),
            f"execution arguments must not exceed {_MAX_EXECUTION_ARGV} tokens",
        )
    seen: set[str] = set()
    expects_value = False
    for token in argv:
        if not token or len(token) > _MAX_ARGUMENT_LENGTH:
            raise GateContractError(
                "ci-gate-validator-arguments",
                path.as_posix(),
                "execution argument has an unbounded length",
            )
        if token.startswith("--"):
            if not _LONG_OPTION.match(token) or token in _REJECTED_OPTIONS:
                raise GateContractError(
                    "ci-gate-validator-arguments",
                    path.as_posix(),
                    f"{token!r} is not an admitted long option",
                )
            if token in seen:
                raise GateContractError(
                    "ci-gate-validator-arguments",
                    path.as_posix(),
                    f"{token!r} is repeated",
                )
            seen.add(token)
            expects_value = True
            continue
        if token.startswith("-"):
            raise GateContractError(
                "ci-gate-validator-arguments",
                path.as_posix(),
                "short options are not admitted",
            )
        if not expects_value or not _ARGUMENT_VALUE.match(token):
            raise GateContractError(
                "ci-gate-validator-arguments",
                path.as_posix(),
                f"{token!r} is not a safe long-option value",
            )
        expects_value = False

    complete = _COMPLETE_CAPABILITY_ARGV.get(path.name)
    if (
        complete is not None
        and argv != complete
        and not (
            path.name == "check-document-links.py"
            and argv
            in {
                (*complete, "--changed"),
                # C07: the CI route records listed pending references apart.
                (*complete, "--changed", "--pending-exit-code", "3"),
                # C07: the hosted reference-direction leaf runs this one mode.
                ("--mode", "direction", "--changed", "--pending-exit-code", "3"),
            }
        )
    ):
        raise GateContractError(
            "ci-gate-validator-arguments",
            path.as_posix(),
            "execution arguments must preserve the complete validation capability",
        )


@dataclasses.dataclass(frozen=True, slots=True)
class GateNode:
    gate_id: str
    kind: GateKind
    suite_key: str | None
    entrypoint: pathlib.PurePosixPath | None
    argv: tuple[str, ...]
    cwd: pathlib.PurePosixPath | None
    allowed_env_keys: tuple[str, ...]
    timeout_minutes: int | None
    opaque: bool
    children: tuple[str, ...]
    # Leaf-only: the unique security/deploy guarantee, "none" or "" otherwise.
    guarantee: str = ""
    # Leaf-only: "grype" when the result depends on the vulnerability DB, so the
    # runner keys PASS reuse to the seed identity (QA-C07); "" otherwise.
    security_db: str = ""
    # Leaf-only: `<canonical document path>#<heading anchor>` of the rule that
    # owns the check (H-W05-1); validate_gate_registry resolves it.
    rule_owner: str = ""


@dataclasses.dataclass(frozen=True, slots=True)
class GateRegistry:
    nodes: tuple[GateNode, ...]
    public_roots: tuple[str, ...]


@dataclasses.dataclass(frozen=True, slots=True)
class PublicSuiteRoute:
    name: str
    root_gate_ids: tuple[str, ...]


@dataclasses.dataclass(frozen=True, slots=True)
class PublicValidatorRoute:
    suite: str
    gate_id: str
    entrypoint: pathlib.PurePosixPath
    argv: tuple[str, ...]
    contexts: tuple[str, ...]


@dataclasses.dataclass(frozen=True, slots=True)
class ChangedSuiteRule:
    prefixes: tuple[str, ...]
    suites: tuple[str, ...]
    exclude_prefixes: tuple[str, ...] = ()


@dataclasses.dataclass(frozen=True, slots=True)
class ChangedRootRule:
    prefixes: tuple[str, ...]
    root_gate_ids: tuple[str, ...]
    exclude_prefixes: tuple[str, ...] = ()


@dataclasses.dataclass(frozen=True, slots=True)
class ImagePinRoute:
    """A08: field-level route for an image tag/digest or pin-manifest update."""

    compose_prefixes: tuple[str, ...]
    compose_file_name: str
    manifest_paths: tuple[str, ...]
    omitted_gate_ids: tuple[str, ...]


@dataclasses.dataclass(frozen=True, slots=True)
class PublicGateContract:
    profile_names: tuple[str, ...]
    suites: tuple[PublicSuiteRoute, ...]
    validators: tuple[PublicValidatorRoute, ...]
    changed_rules: tuple[ChangedSuiteRule, ...]
    changed_root_rules: tuple[ChangedRootRule, ...]
    changed_fallback_suites: tuple[str, ...]
    local_only_gate_ids: tuple[str, ...]
    hosted_unit_bindings: tuple[tuple[str, pathlib.PurePosixPath, tuple[str, ...]], ...]
    default_job: str
    job_leaf_gate_ids: tuple[tuple[str, tuple[str, ...]], ...]
    image_pin_route: ImagePinRoute

    @property
    def suite_names(self) -> tuple[str, ...]:
        return tuple(route.name for route in self.suites)

    @property
    def job_names(self) -> tuple[str, ...]:
        return (self.default_job, *(name for name, _ in self.job_leaf_gate_ids))

    def job_for(self, gate_id: str) -> str:
        """Return the one hosted job that runs this gate."""

        for name, gate_ids in self.job_leaf_gate_ids:
            if gate_id in gate_ids:
                return name
        return self.default_job


def load_contract_document(root: pathlib.Path) -> dict[str, object]:
    root = pathlib.Path(root)
    try:
        canonical_root = pathlib.Path(root.resolve(strict=False))
    except OSError:
        raise GateContractError(
            "ci-gate-input-unreadable",
            _CONTRACT_PATH.as_posix(),
            "the contract input could not be read",
        ) from None
    if not root.is_absolute() or ".." in root.parts or canonical_root != root:
        raise GateContractError(
            "ci-gate-path-noncanonical",
            _CONTRACT_PATH.as_posix(),
            "the repository root must be an absolute canonical directory",
        )

    directory_flags = os_flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW
    directory_flags |= os.O_DIRECTORY
    file_descriptor = -1
    github_descriptor = -1
    root_descriptor = -1
    open_stage = "root"
    try:
        root_descriptor = os.open(root, directory_flags)
        open_stage = "parent"
        github_descriptor = os.open(
            ".github",
            directory_flags,
            dir_fd=root_descriptor,
        )
        open_stage = "input"
        file_descriptor = os.open(
            "workflow-contract.yml",
            os_flags,
            dir_fd=github_descriptor,
        )
        metadata = os.fstat(file_descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise GateContractError(
                "ci-gate-input-not-regular",
                _CONTRACT_PATH.as_posix(),
                "the contract input must be a regular file",
            )
        if metadata.st_size > _MAX_CONTRACT_BYTES:
            raise GateContractError(
                "ci-gate-input-oversized",
                _CONTRACT_PATH.as_posix(),
                "the contract input exceeds the size limit",
            )
        chunks: list[bytes] = []
        remaining = _MAX_CONTRACT_BYTES + 1
        open_stage = "read"
        while remaining:
            chunk = os.read(file_descriptor, min(65536, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        payload = b"".join(chunks)
        if len(payload) > _MAX_CONTRACT_BYTES:
            raise GateContractError(
                "ci-gate-input-oversized",
                _CONTRACT_PATH.as_posix(),
                "the contract input exceeds the size limit",
            )
    except FileNotFoundError:
        raise GateContractError(
            "ci-gate-input-missing",
            _CONTRACT_PATH.as_posix(),
            "the contract input is missing",
        ) from None
    except OSError as error:
        if error.errno == errno.ELOOP:
            code = "ci-gate-input-symlink"
            message = "the contract input must not be a symbolic link"
        elif error.errno == errno.ENOTDIR or open_stage == "parent":
            code = "ci-gate-parent-invalid"
            message = "the contract parent must be a real directory"
        else:
            code = "ci-gate-input-unreadable"
            message = "the contract input could not be read"
        raise GateContractError(
            code,
            _CONTRACT_PATH.as_posix(),
            message,
        ) from None
    finally:
        for descriptor in (
            file_descriptor,
            github_descriptor,
            root_descriptor,
        ):
            if descriptor >= 0:
                try:
                    os.close(descriptor)
                except OSError:
                    pass

    try:
        source = payload.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise GateContractError(
            "ci-gate-input-non-utf8",
            _CONTRACT_PATH.as_posix(),
            "the contract input must be UTF-8",
        ) from None

    class DuplicateKeyError(ValueError):
        pass

    def strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise DuplicateKeyError
            result[key] = value
        return result

    def reject_constant(_value: str) -> object:
        raise ValueError

    if not _json_depth_within_limit(source):
        raise GateContractError(
            "ci-gate-json-invalid",
            _CONTRACT_PATH.as_posix(),
            "the contract input must be bounded strict JSON",
        )
    try:
        document = json.loads(
            source,
            object_pairs_hook=strict_object,
            parse_constant=reject_constant,
        )
    except DuplicateKeyError:
        raise GateContractError(
            "ci-gate-json-duplicate-key",
            _CONTRACT_PATH.as_posix(),
            "the contract input contains a duplicate JSON key",
        ) from None
    except (json.JSONDecodeError, RecursionError, ValueError):
        raise GateContractError(
            "ci-gate-json-invalid",
            _CONTRACT_PATH.as_posix(),
            "the contract input must be strict JSON",
        ) from None
    if not isinstance(document, dict):
        raise GateContractError(
            "ci-gate-document-type",
            _CONTRACT_PATH.as_posix(),
            "the contract document must be an object",
        )
    schema_version = document.get("schema_version")
    if (
        not isinstance(schema_version, int)
        or isinstance(schema_version, bool)
        or schema_version != 2
    ):
        raise GateContractError(
            "ci-gate-schema-version",
            _CONTRACT_PATH.as_posix(),
            "the contract schema version must be 2",
        )
    return document


def parse_gate_registry(
    document: Mapping[str, object],
    path: str,
) -> GateRegistry:
    _require_fields(
        document,
        _TOP_LEVEL_FIELDS,
        {"schema_version", "gate_nodes"},
        "ci-gate-document-fields",
        path,
    )
    if type(document["schema_version"]) is not int or document["schema_version"] != 2:
        raise GateContractError(
            "ci-gate-schema-version",
            path,
            "the contract schema version must be 2",
        )
    for field in ("workflows", "actions"):
        if field in document and not isinstance(document[field], dict):
            raise GateContractError(
                "ci-gate-document-fields",
                path,
                "registry sections must be JSON objects",
            )
    raw_nodes = _require_records(document["gate_nodes"], "ci-gate-nodes-type", path)
    if len(raw_nodes) > _MAX_GATE_NODES:
        raise GateContractError(
            "ci-gate-node-limit",
            path,
            "the gate registry exceeds the node limit",
        )
    nodes = tuple(
        _parse_node(record, f"{path}#gate_nodes[{index}]")
        for index, record in enumerate(raw_nodes)
    )
    if sum(len(node.children) for node in nodes) > _MAX_GATE_EDGES:
        raise GateContractError(
            "ci-gate-edge-limit",
            path,
            "the gate registry exceeds the edge limit",
        )
    if len({node.gate_id for node in nodes}) != len(nodes):
        raise GateContractError(
            "ci-gate-id-duplicate",
            path,
            "gate identifiers must be unique",
        )
    public = parse_public_gate_contract(document)
    public_roots = public_root_gate_ids(
        public,
        public.suite_names,
    )
    return GateRegistry(nodes, public_roots)


def parse_public_gate_contract(
    document: Mapping[str, object],
) -> PublicGateContract:
    """Parse the closed public profile and changed-path selection contract."""

    raw = document.get("public_gate")
    if not isinstance(raw, Mapping):
        raise GateContractError(
            "ci-gate-public-contract",
            "public_gate",
            "the public gate contract must be an object",
        )
    _require_fields(
        raw,
        frozenset(
            {
                "profiles",
                "suite_roots",
                "validators",
                "changed_path_rules",
                "changed_root_rules",
                "changed_fallback_suites",
                "image_pin_route",
                "local_only_gate_ids",
                "hosted_jobs",
            }
        ),
        frozenset(
            {
                "profiles",
                "suite_roots",
                "validators",
                "changed_path_rules",
                "changed_root_rules",
                "changed_fallback_suites",
                "image_pin_route",
                "local_only_gate_ids",
                "hosted_jobs",
            }
        ),
        "ci-gate-public-contract",
        "public_gate",
    )
    profiles = _strings(
        raw["profiles"],
        "ci-gate-public-profiles",
        "public_gate/profiles",
    )
    if profiles != ("changed", "full"):
        raise GateContractError(
            "ci-gate-public-profiles",
            "public_gate/profiles",
            "public profiles must be exactly changed and full",
        )

    raw_roots = raw["suite_roots"]
    if not isinstance(raw_roots, Mapping) or tuple(raw_roots) != PUBLIC_SUITE_NAMES:
        raise GateContractError(
            "ci-gate-public-suites",
            "public_gate/suite_roots",
            "public suite roots must match the exact canonical suite order",
        )
    node_ids = {
        record.get("gate_id")
        for record in document.get("gate_nodes", ())
        if isinstance(record, Mapping)
    }
    routes: list[PublicSuiteRoute] = []
    assigned_roots: set[str] = set()
    for name in PUBLIC_SUITE_NAMES:
        roots = _strings(
            raw_roots[name],
            "ci-gate-public-suite-roots",
            f"public_gate/suite_roots/{name}",
        )
        if (
            not roots
            or len(roots) != len(set(roots))
            or any(root not in node_ids or root in assigned_roots for root in roots)
        ):
            raise GateContractError(
                "ci-gate-public-suite-roots",
                f"public_gate/suite_roots/{name}",
                "public suite roots must be nonempty, unique, and registered",
            )
        assigned_roots.update(roots)
        routes.append(PublicSuiteRoute(name, roots))

    raw_validators = _require_records(
        raw["validators"],
        "ci-gate-public-validators",
        "public_gate/validators",
    )
    validators: list[PublicValidatorRoute] = []
    seen_gate_ids: set[str] = set()
    seen_invocations: set[tuple[pathlib.PurePosixPath, tuple[str, ...]]] = set()
    for index, record in enumerate(raw_validators):
        validator_path = f"public_gate/validators[{index}]"
        fields = frozenset({"suite", "gate_id", "entrypoint", "argv", "contexts"})
        _require_fields(
            record,
            fields,
            set(fields),
            "ci-gate-public-validators",
            validator_path,
        )
        suite = _string(record["suite"], "ci-gate-public-validators", validator_path)
        gate_id = _string(
            record["gate_id"], "ci-gate-public-validators", validator_path
        )
        entrypoint = _relative_path(
            record["entrypoint"],
            "ci-gate-public-validators",
            validator_path,
        )
        argv = _strings(
            record["argv"],
            "ci-gate-public-validators",
            validator_path,
            unique=False,
        )
        contexts = _strings(
            record["contexts"],
            "ci-gate-public-validators",
            validator_path,
        )
        expected_contexts = tuple(
            name for name in EXECUTION_CONTEXT_NAMES if name in contexts
        )
        if (
            suite not in PUBLIC_SUITE_NAMES
            or not contexts
            or contexts != expected_contexts
            or gate_id in seen_gate_ids
            or (entrypoint, argv) in seen_invocations
        ):
            raise GateContractError(
                "ci-gate-public-validators",
                validator_path,
                "public validators require one gate and one canonical entrypoint/argv invocation",
            )
        validate_public_execution_argv(entrypoint, argv)
        seen_gate_ids.add(gate_id)
        seen_invocations.add((entrypoint, argv))
        validators.append(
            PublicValidatorRoute(suite, gate_id, entrypoint, argv, contexts)
        )

    local_only_gate_ids = _strings(
        raw["local_only_gate_ids"],
        "ci-gate-local-only-gates",
        "public_gate/local_only_gate_ids",
    )
    raw_nodes = tuple(
        record
        for record in document.get("gate_nodes", ())
        if isinstance(record, Mapping)
    )
    node_by_id = {
        record.get("gate_id"): record
        for record in raw_nodes
        if isinstance(record.get("gate_id"), str)
    }
    canonical_local_only_order = tuple(
        record.get("gate_id")
        for record in raw_nodes
        if record.get("gate_id") in local_only_gate_ids
    )
    reachable: set[str] = set()
    pending = list(assigned_roots)
    while pending:
        gate_id = pending.pop()
        if gate_id in reachable:
            continue
        reachable.add(gate_id)
        record = node_by_id.get(gate_id)
        if record is not None:
            children = record.get("children", ())
            if isinstance(children, list):
                pending.extend(child for child in children if isinstance(child, str))
    for validator in validators:
        node = node_by_id.get(validator.gate_id)
        if (
            validator.gate_id not in reachable
            or node is None
            or node.get("kind") != "leaf"
            or node.get("entrypoint") != validator.entrypoint.as_posix()
            or tuple(node.get("argv", ())) != validator.argv
        ):
            raise GateContractError(
                "ci-gate-public-validators",
                "public_gate/validators",
                "public validators must bind one reachable leaf's exact entrypoint and argv",
            )
        required = _REQUIRED_PUBLIC_VALIDATOR_BINDINGS.get(validator.gate_id)
        if required is not None and required != (
            validator.entrypoint.as_posix(),
            validator.argv,
        ):
            raise GateContractError(
                "ci-gate-public-validators",
                validator.gate_id,
                "the Conftest corpus and policy-test owners require their closed modes",
            )
    if (
        not local_only_gate_ids
        or local_only_gate_ids != canonical_local_only_order
        or any(
            gate_id not in reachable
            or node_by_id.get(gate_id, {}).get("kind") != "leaf"
            for gate_id in local_only_gate_ids
        )
    ):
        raise GateContractError(
            "ci-gate-local-only-gates",
            "public_gate/local_only_gate_ids",
            "local-only gates must be reachable leaves in canonical registry order",
        )
    local_only_set = set(local_only_gate_ids)
    registered_unit_gate_ids = {
        record.get("gate_id")
        for record in raw_nodes
        if record.get("kind") == "leaf"
        and record.get("entrypoint") == "scripts/lib/gate/ci_gate_adapters.py"
        and isinstance(record.get("argv"), list)
        and record.get("argv", ())[:1] == ["run-unittest"]
    }
    registered_unit_gate_ids.add("leaf.conftest-policy-tests")
    hosted_unit_bindings = tuple(
        (
            str(record["gate_id"]),
            pathlib.PurePosixPath(str(record["entrypoint"])),
            tuple(str(argument) for argument in record["argv"]),
        )
        for record in raw_nodes
        if record.get("gate_id") in HOSTED_UNIT_GATE_IDS
    )
    local_unit_gate_ids = registered_unit_gate_ids - HOSTED_UNIT_GATE_IDS
    if (
        not HOSTED_UNIT_GATE_IDS.issubset(registered_unit_gate_ids)
        or {binding[0] for binding in hosted_unit_bindings} != HOSTED_UNIT_GATE_IDS
        or HOSTED_UNIT_GATE_IDS.intersection(local_only_set)
        or not local_unit_gate_ids.issubset(local_only_set)
    ):
        raise GateContractError(
            "ci-gate-local-only-gates",
            "public_gate/local_only_gate_ids",
            "only the closed hosted contract regression set may run outside the local-only unit lane",
        )
    for validator in validators:
        contexts_are_local_only = validator.contexts == ("local",)
        gate_is_local_only = validator.gate_id in local_only_set
        if contexts_are_local_only != gate_is_local_only:
            raise GateContractError(
                "ci-gate-local-only-gates",
                "public_gate/validators",
                "local-only validator contexts and typed gate ownership must agree",
            )

    default_job, job_leaf_gate_ids = _parse_hosted_jobs(
        raw["hosted_jobs"], node_by_id, reachable, local_only_set
    )

    raw_rules = _require_records(
        raw["changed_path_rules"],
        "ci-gate-changed-rules",
        "public_gate/changed_path_rules",
    )
    rules: list[ChangedSuiteRule] = []
    seen_prefixes: set[str] = set()
    for index, record in enumerate(raw_rules):
        rule_path = f"public_gate/changed_path_rules[{index}]"
        _require_fields(
            record,
            frozenset({"prefixes", "suites", "exclude_prefixes"}),
            frozenset({"prefixes", "suites"}),
            "ci-gate-changed-rules",
            rule_path,
        )
        prefixes = _strings(
            record["prefixes"],
            "ci-gate-changed-rules",
            f"{rule_path}/prefixes",
        )
        suites = _strings(
            record["suites"],
            "ci-gate-changed-rules",
            f"{rule_path}/suites",
        )
        expected_suite_order = tuple(
            name for name in PUBLIC_SUITE_NAMES if name in suites
        )
        if (
            not prefixes
            or not suites
            or len(prefixes) != len(set(prefixes))
            or seen_prefixes.intersection(prefixes)
            or suites != expected_suite_order
            or any(not _valid_changed_prefix(prefix) for prefix in prefixes)
        ):
            raise GateContractError(
                "ci-gate-changed-rules",
                rule_path,
                "changed-path rules must use unique canonical prefixes and suites",
            )
        excluded = _strings(
            record.get("exclude_prefixes", []),
            "ci-gate-changed-rules",
            f"{rule_path}/exclude_prefixes",
        )
        # C07 (D-05): a narrower path excluded here must be owned by its own
        # explicit rule, so its real consumers replace this broad route.
        if any(
            not _valid_changed_prefix(prefix)
            or not any(
                _matches_changed_prefix(prefix.removesuffix("/"), owner)
                and prefix.removesuffix("/") != owner.removesuffix("/")
                for owner in prefixes
            )
            for prefix in excluded
        ):
            raise GateContractError(
                "ci-gate-changed-rules",
                rule_path,
                "excluded prefixes must lie inside the rule's own prefixes",
            )
        seen_prefixes.update(prefixes)
        rules.append(ChangedSuiteRule(prefixes, suites, excluded))
    for rule in rules:
        if any(
            not any(
                prefix == owner
                for other in rules
                if other is not rule
                for owner in other.prefixes
            )
            for prefix in rule.exclude_prefixes
        ):
            raise GateContractError(
                "ci-gate-changed-rules",
                "public_gate/changed_path_rules",
                "excluded prefixes require their own explicit consumer rule",
            )

    raw_root_rules = _require_records(
        raw["changed_root_rules"],
        "ci-gate-changed-root-rules",
        "public_gate/changed_root_rules",
    )
    root_rules: list[ChangedRootRule] = []
    seen_root_prefixes: set[str] = set()
    covered_optional_roots: set[str] = set()
    for index, record in enumerate(raw_root_rules):
        rule_path = f"public_gate/changed_root_rules[{index}]"
        fields = frozenset({"prefixes", "root_gate_ids"})
        _require_fields(
            record,
            fields | {"exclude_prefixes"},
            fields,
            "ci-gate-changed-root-rules",
            rule_path,
        )
        prefixes = _strings(
            record["prefixes"],
            "ci-gate-changed-root-rules",
            f"{rule_path}/prefixes",
        )
        root_gate_ids = _strings(
            record["root_gate_ids"],
            "ci-gate-changed-root-rules",
            f"{rule_path}/root_gate_ids",
        )
        excluded = _strings(
            record.get("exclude_prefixes", []),
            "ci-gate-changed-root-rules",
            f"{rule_path}/exclude_prefixes",
        )
        expected_root_order = tuple(
            gate_id
            for gate_id in _OPTIONAL_CHANGED_ROOT_GATE_IDS
            if gate_id in root_gate_ids
        )
        if (
            not prefixes
            or not root_gate_ids
            or seen_root_prefixes.intersection(prefixes)
            or root_gate_ids != expected_root_order
            or any(not _valid_changed_prefix(prefix) for prefix in prefixes)
            or any(
                not _valid_changed_prefix(prefix)
                or not any(
                    _matches_changed_prefix(prefix.removesuffix("/"), owner)
                    and prefix.removesuffix("/") != owner.removesuffix("/")
                    for owner in prefixes
                )
                for prefix in excluded
            )
            or any(
                not any(
                    _matches_changed_prefix(prefix.removesuffix("/"), known)
                    for known in seen_prefixes
                )
                for prefix in prefixes
            )
        ):
            raise GateContractError(
                "ci-gate-changed-root-rules",
                rule_path,
                "changed root rules require known prefixes and bounded optional roots",
            )
        seen_root_prefixes.update(prefixes)
        covered_optional_roots.update(root_gate_ids)
        root_rules.append(ChangedRootRule(prefixes, root_gate_ids, excluded))
    for rule in root_rules:
        if any(
            not any(
                prefix == owner
                for other in root_rules
                if other is not rule
                for owner in other.prefixes
            )
            for prefix in rule.exclude_prefixes
        ):
            raise GateContractError(
                "ci-gate-changed-root-rules",
                "public_gate/changed_root_rules",
                "excluded prefixes require their own explicit consumer rule",
            )
    if covered_optional_roots != set(_OPTIONAL_CHANGED_ROOT_GATE_IDS):
        raise GateContractError(
            "ci-gate-changed-root-rules",
            "public_gate/changed_root_rules",
            "every optional changed root requires an explicit path rule",
        )

    fallback = _strings(
        raw["changed_fallback_suites"],
        "ci-gate-changed-fallback",
        "public_gate/changed_fallback_suites",
    )
    expected_fallback_order = tuple(
        name for name in PUBLIC_SUITE_NAMES if name in fallback
    )
    if not fallback or fallback != expected_fallback_order:
        raise GateContractError(
            "ci-gate-changed-fallback",
            "public_gate/changed_fallback_suites",
            "changed fallback suites must be a nonempty canonical subset",
        )
    return PublicGateContract(
        profiles,
        tuple(routes),
        tuple(validators),
        tuple(rules),
        tuple(root_rules),
        fallback,
        local_only_gate_ids,
        hosted_unit_bindings,
        default_job,
        job_leaf_gate_ids,
        _parse_image_pin_route(raw["image_pin_route"], tuple(rules)),
    )


def _parse_image_pin_route(
    raw: object, rules: tuple[ChangedSuiteRule, ...]
) -> ImagePinRoute:
    path = "public_gate/image_pin_route"
    fields = frozenset(
        {"compose_prefixes", "compose_file_name", "manifest_paths", "omitted_gate_ids"}
    )
    if not isinstance(raw, Mapping):
        raise GateContractError("ci-gate-image-pin-route", path, "must be an object")
    _require_fields(raw, fields, set(fields), "ci-gate-image-pin-route", path)
    prefixes = _strings(raw["compose_prefixes"], "ci-gate-image-pin-route", path)
    name = _string(raw["compose_file_name"], "ci-gate-image-pin-route", path)
    manifests = _strings(raw["manifest_paths"], "ci-gate-image-pin-route", path)
    omitted = _strings(raw["omitted_gate_ids"], "ci-gate-image-pin-route", path)
    # Guards: the route's paths must lie inside a rule that selects the
    # operations suite, and it may omit only optional changed leaves (never an
    # aggregate, a required root leaf or the pin leaf itself). Those listed
    # leaves are dropped wherever reached, including as children of the
    # required operations root's template-security aggregate; the runner
    # decides when a change qualifies.
    if (
        not prefixes
        or not manifests
        or not omitted
        or "/" in name
        or len(set(omitted)) != len(omitted)
        or any(
            gate_id not in _OPTIONAL_CHANGED_ROOT_GATE_IDS
            or not gate_id.startswith("leaf.")
            for gate_id in omitted
        )
        or "leaf.image-pin-regressions" in omitted
        or any(
            not _valid_changed_prefix(item)
            or not any(
                "operations" in rule.suites
                and any(_matches_changed_prefix(item, owner) for owner in rule.prefixes)
                for rule in rules
            )
            for item in (*prefixes, *manifests)
        )
    ):
        raise GateContractError(
            "ci-gate-image-pin-route",
            path,
            "the image pin route must narrow operations paths to optional bundles",
        )
    return ImagePinRoute(prefixes, name, manifests, omitted)


def _parse_hosted_jobs(
    raw: object,
    node_by_id: Mapping[object, Mapping[str, object]],
    reachable: set[str],
    local_only: set[str],
) -> tuple[str, tuple[tuple[str, tuple[str, ...]], ...]]:
    """Validate the hosted job layout: each hosted leaf runs in exactly one job.

    Leaves listed under a job run there; every other hosted leaf runs in the
    default job, so no hosted leaf is unassigned.
    """

    def invalid(message: str) -> GateContractError:
        return GateContractError(
            "ci-gate-hosted-jobs", "public_gate/hosted_jobs", message
        )

    if not isinstance(raw, Mapping) or set(raw) != {"default", "leaf_gate_ids"}:
        raise invalid("hosted jobs require exactly a default job and leaf assignments")
    default = _string(raw["default"], "ci-gate-hosted-jobs", "public_gate/hosted_jobs")
    assignments = raw["leaf_gate_ids"]
    if not isinstance(assignments, Mapping):
        raise invalid("hosted job assignments must be an object")
    if {default, *assignments} & _RESERVED_JOB_NAMES:
        raise invalid(
            "hosted job names must not reuse the aggregate or main security job"
        )
    seen: set[str] = set()
    jobs: list[tuple[str, tuple[str, ...]]] = []
    for name, value in assignments.items():
        gate_ids = _strings(
            value, "ci-gate-hosted-jobs", f"public_gate/hosted_jobs/{name}"
        )
        if (
            not isinstance(name, str)
            or name == default
            or not gate_ids
            or len(gate_ids) != len(set(gate_ids))
            or seen.intersection(gate_ids)
            or any(
                gate_id not in reachable
                or gate_id in local_only
                or node_by_id.get(gate_id, {}).get("kind") != "leaf"
                for gate_id in gate_ids
            )
        ):
            raise invalid(
                "each hosted job needs unique reachable hosted leaves that no other job runs"
            )
        seen.update(gate_ids)
        jobs.append((name, gate_ids))
    return default, tuple(jobs)


def select_public_suites(
    contract: PublicGateContract,
    profile: str,
    changed_paths: tuple[str, ...],
) -> tuple[str, ...]:
    """Select public suites without allowing an unknown profile or unsafe path."""

    if profile not in contract.profile_names:
        raise GateContractError(
            "ci-gate-profile-unknown",
            "profile",
            "the selected profile is not registered",
        )
    if profile == "full":
        return contract.suite_names
    _require_mapped_paths(contract, changed_paths)
    if not changed_paths:
        return ()
    selected = set(contract.changed_fallback_suites)
    for rule in contract.changed_rules:
        if any(
            _matches_changed_prefix(path, prefix)
            and not any(
                _matches_changed_prefix(path, excluded)
                for excluded in rule.exclude_prefixes
            )
            for path in changed_paths
            for prefix in rule.prefixes
        ):
            selected.update(rule.suites)
    return tuple(name for name in contract.suite_names if name in selected)


def public_root_gate_ids(
    contract: PublicGateContract,
    selected_suites: tuple[str, ...],
    *,
    changed_paths: tuple[str, ...] | None = None,
    image_pin_only: bool = False,
) -> tuple[str, ...]:
    if len(selected_suites) != len(set(selected_suites)) or any(
        name not in contract.suite_names for name in selected_suites
    ):
        raise GateContractError(
            "ci-gate-public-suites",
            "suites",
            "selected public suites must be unique and registered",
        )
    selected = set(selected_suites)
    roots = tuple(
        gate_id
        for route in contract.suites
        if route.name in selected
        for gate_id in route.root_gate_ids
    )
    if changed_paths is None:
        return roots
    _require_mapped_paths(contract, changed_paths)
    selected_optional_roots = {
        gate_id
        for rule in contract.changed_root_rules
        if any(
            _matches_changed_prefix(path, prefix)
            and not any(
                _matches_changed_prefix(path, excluded)
                for excluded in rule.exclude_prefixes
            )
            for path in changed_paths
            for prefix in rule.prefixes
        )
        for gate_id in rule.root_gate_ids
    }
    omitted = image_pin_omissions(contract, image_pin_only)
    return tuple(
        gate_id
        for gate_id in roots
        if (
            gate_id not in _OPTIONAL_CHANGED_ROOT_GATE_IDS
            or gate_id in selected_optional_roots
        )
        and gate_id not in omitted
    )


def image_pin_omissions(
    contract: PublicGateContract, image_pin_only: bool
) -> frozenset[str]:
    """Gates a verified image-pin-only change leaves out wherever reached."""

    return frozenset(
        contract.image_pin_route.omitted_gate_ids if image_pin_only else ()
    )


def _require_mapped_paths(
    contract: PublicGateContract, changed_paths: tuple[str, ...]
) -> None:
    for path in changed_paths:
        if not _valid_changed_path(path):
            raise GateContractError(
                "ci-gate-changed-path",
                "changed_paths",
                "changed paths must be canonical repository-relative paths",
            )
        if not any(
            _matches_changed_prefix(path, prefix)
            for rule in contract.changed_rules
            for prefix in rule.prefixes
        ):
            raise GateContractError(
                "ci-gate-changed-path-unmapped",
                path,
                "unmapped changed path requires an explicit selector route",
            )


def _valid_changed_prefix(value: str) -> bool:
    if not value or "\\" in value or any(ord(character) < 32 for character in value):
        return False
    candidate = pathlib.PurePosixPath(value.removesuffix("/"))
    return (
        not candidate.is_absolute()
        and candidate.as_posix() == value.removesuffix("/")
        and all(part not in {"", ".", ".."} for part in candidate.parts)
    )


def _valid_changed_path(value: str) -> bool:
    return _valid_changed_prefix(value) and not value.endswith("/")


def _matches_changed_prefix(path: str, prefix: str) -> bool:
    literal = prefix.removesuffix("/")
    return path == literal or path.startswith(f"{literal}/")


def validate_gate_registry(
    root: pathlib.Path,
    registry: GateRegistry,
) -> tuple[GateFinding, ...]:
    findings: list[GateFinding] = []

    def finding(code: str, path: str, message: str) -> None:
        findings.append(GateFinding(code, path, message))

    if len(registry.nodes) > _MAX_GATE_NODES:
        finding(
            "ci-gate-node-limit",
            "gate_nodes",
            "the gate registry exceeds the node limit",
        )
        return tuple(findings)
    edge_count = sum(len(node.children) for node in registry.nodes)
    if edge_count > _MAX_GATE_EDGES:
        finding(
            "ci-gate-edge-limit",
            "gate_nodes",
            "the gate registry exceeds the edge limit",
        )
        return tuple(findings)

    node_by_id = {node.gate_id: node for node in registry.nodes}
    if len(node_by_id) != len(registry.nodes):
        finding(
            "ci-gate-id-duplicate",
            "gate_nodes",
            "gate identifiers must be unique",
        )
        return tuple(findings)
    roots = registry.public_roots
    missing_active_roots = (set(_REQUIRED_ACTIVE_AGGREGATE_CHILDREN) - set(roots)) | (
        set(_REQUIRED_ACTIVE_AGGREGATE_CHILDREN) - set(node_by_id)
    )
    if missing_active_roots:
        finding(
            "ci-gate-active-aggregate-root",
            "public_gate",
            "every active CI aggregate must remain a registered public root",
        )
        return tuple(findings)
    missing_roots = {gate_id for gate_id in roots if gate_id not in node_by_id}
    missing_children = {
        child
        for node in registry.nodes
        for child in node.children
        if child not in node_by_id
    }
    if missing_roots or missing_children:
        finding(
            "ci-gate-child-missing",
            "gate_nodes",
            "a registered root or child does not exist",
        )
        return tuple(findings)

    if _graph_has_cycle(node_by_id):
        finding(
            "ci-gate-cycle",
            "gate_nodes",
            "the gate graph must be acyclic",
        )
        return tuple(findings)

    aggregate_violation = _active_aggregate_child_violation(node_by_id)
    if aggregate_violation is not None:
        aggregate, child = aggregate_violation
        finding(
            "ci-gate-active-aggregate-child",
            f"gate_nodes/{aggregate}",
            f"{aggregate} must retain required child {child}",
        )
        return tuple(findings)

    aggregate_order_violation = _active_aggregate_order_violation(node_by_id)
    if aggregate_order_violation is not None:
        finding(
            "ci-gate-active-aggregate-order",
            f"gate_nodes/{aggregate_order_violation}",
            f"{aggregate_order_violation} must retain its security gate order",
        )
        return tuple(findings)

    setup_violation = _setup_prerequisite_violation(node_by_id, roots)
    if setup_violation is not None:
        root_gate_id, prerequisite, consumer = setup_violation
        finding(
            "ci-gate-setup-prerequisite",
            f"gate_nodes/{root_gate_id}",
            f"{prerequisite} must precede {consumer} on every public route",
        )
        return tuple(findings)

    reachable = set(_expanded_all_ids(node_by_id, roots))
    if reachable != set(node_by_id):
        finding(
            "ci-gate-orphan",
            "gate_nodes",
            "every gate must be reachable from a registered root",
        )
        return tuple(findings)

    seen_suites: set[str] = set()
    duplicate_suites: set[str] = set()
    for node in registry.nodes:
        if node.kind is GateKind.LEAF and node.suite_key is not None:
            if node.suite_key in seen_suites:
                duplicate_suites.add(node.suite_key)
            seen_suites.add(node.suite_key)
    if duplicate_suites:
        finding(
            "ci-gate-suite-duplicate",
            "gate_nodes",
            "semantic suite keys must be unique",
        )
        return tuple(findings)

    for gate_id, expected_children in _LOCAL_AGGREGATE_CHILDREN.items():
        if node_by_id[gate_id].children != expected_children:
            finding(
                "ci-gate-local-aggregate-children",
                f"gate_nodes/{gate_id}",
                "local aggregates must retain their exact ordered children",
            )
            return tuple(findings)

    tracked_files: dict[pathlib.PurePosixPath, bool] = {}
    canonical_directories: dict[pathlib.PurePosixPath, bool] = {}
    for node in registry.nodes:
        if node.kind is GateKind.AGGREGATE:
            continue
        if node.entrypoint is None or node.cwd is None:
            continue
        if node.entrypoint not in tracked_files:
            tracked_files[node.entrypoint] = _tracked_regular_file(
                root,
                node.entrypoint,
            )
        if not tracked_files[node.entrypoint]:
            finding(
                "ci-gate-entrypoint-invalid",
                f"gate_nodes/{node.gate_id}",
                "entrypoints must be tracked canonical first-party files",
            )
        if node.cwd not in canonical_directories:
            canonical_directories[node.cwd] = _canonical_directory(
                root,
                node.cwd,
            )
        if not canonical_directories[node.cwd]:
            finding(
                "ci-gate-cwd-invalid",
                f"gate_nodes/{node.gate_id}",
                "working directories must be canonical repository directories",
            )
    for node in registry.nodes:
        if (
            node.kind is GateKind.LEAF
            and node.guarantee == "security"
            and node.security_db != "grype"
            and _mentions_grype(root, node, tracked_files.get(node.entrypoint, False))
        ):
            finding(
                "ci-gate-security-db",
                f"gate_nodes/{node.gate_id}",
                "a security leaf that uses Grype must declare security_db: grype",
            )
    return tuple(sorted(set(findings)))


def _mentions_grype(
    root: pathlib.Path, node: GateNode, entrypoint_tracked: bool
) -> bool:
    """True when the leaf names the Grype seed, wrapper or tool image (QA-C07).

    One hop only: its own argv and its own entrypoint source, matched against
    `_SECURITY_DB_MARKER`. A leaf that reaches Grype through a further call is
    not detected and must declare `security_db` by review. The entrypoint is
    read only when it is a tracked regular file, never through a link, and
    within `_MAX_ENTRYPOINT_BYTES`.
    """
    if any(_SECURITY_DB_MARKER.search(argument) for argument in node.argv):
        return True
    if node.entrypoint is None or not entrypoint_tracked:
        return False
    descriptor = -1
    try:
        descriptor = os.open(
            root.joinpath(*node.entrypoint.parts),
            os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
        )
        metadata = os.fstat(descriptor)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_size > _MAX_ENTRYPOINT_BYTES
        ):
            return False
        text = os.read(descriptor, _MAX_ENTRYPOINT_BYTES).decode(
            "utf-8", errors="replace"
        )
    except OSError:
        return False
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    return _SECURITY_DB_MARKER.search(text) is not None


def expand_public_gate_ids(
    registry: GateRegistry,
    root_gate_ids: tuple[str, ...],
    omitted_gate_ids: frozenset[str] = frozenset(),
) -> tuple[str, ...]:
    if len(root_gate_ids) != len(set(root_gate_ids)) or any(
        gate_id not in registry.public_roots for gate_id in root_gate_ids
    ):
        raise GateContractError(
            "ci-gate-public-roots",
            "public_gate",
            "selected roots must be unique registered public roots",
        )
    if len(registry.nodes) > _MAX_GATE_NODES:
        raise GateContractError(
            "ci-gate-node-limit",
            "gate_nodes",
            "the gate registry exceeds the node limit",
        )
    if sum(len(node.children) for node in registry.nodes) > _MAX_GATE_EDGES:
        raise GateContractError(
            "ci-gate-edge-limit",
            "gate_nodes",
            "the gate registry exceeds the edge limit",
        )
    node_by_id = {node.gate_id: node for node in registry.nodes}
    if len(node_by_id) != len(registry.nodes):
        raise GateContractError(
            "ci-gate-id-duplicate",
            "gate_nodes",
            "gate identifiers must be unique",
        )
    if any(
        child not in node_by_id for node in registry.nodes for child in node.children
    ):
        raise GateContractError(
            "ci-gate-child-missing",
            "gate_nodes",
            "a registered child does not exist",
        )
    if _graph_has_cycle(node_by_id):
        raise GateContractError(
            "ci-gate-cycle",
            "gate_nodes",
            "the gate graph must be acyclic",
        )
    aggregate_violation = _active_aggregate_child_violation(node_by_id)
    if aggregate_violation is not None:
        aggregate, child = aggregate_violation
        raise GateContractError(
            "ci-gate-active-aggregate-child",
            f"gate_nodes/{aggregate}",
            f"{aggregate} must retain required child {child}",
        )
    aggregate_order_violation = _active_aggregate_order_violation(node_by_id)
    if aggregate_order_violation is not None:
        raise GateContractError(
            "ci-gate-active-aggregate-order",
            f"gate_nodes/{aggregate_order_violation}",
            f"{aggregate_order_violation} must retain its security gate order",
        )
    setup_violation = _setup_prerequisite_violation(node_by_id, root_gate_ids)
    if setup_violation is not None:
        root_gate_id, prerequisite, consumer = setup_violation
        raise GateContractError(
            "ci-gate-setup-prerequisite",
            f"gate_nodes/{root_gate_id}",
            f"{prerequisite} must precede {consumer} on every public route",
        )
    return tuple(
        gate_id
        for gate_id in _expanded_ids(node_by_id, root_gate_ids)
        if gate_id not in omitted_gate_ids
    )


_GUARANTEES = frozenset({"security", "deploy", "none"})
_SECURITY_DBS = ("", "grype")
# Names of the Grype seed, its consumers and the pinned tool image; a bare
# word "grype" in a comment must not force a declaration.
_SECURITY_DB_MARKER = re.compile(
    r"grype_db_seed|seed-grype-db-cache|verify-sample-service-supply-chain"
    r"|anchore/grype"
)
_MAX_ENTRYPOINT_BYTES = 1024 * 1024
_RULE_OWNER = re.compile(
    r"(?:\.agents/governance|docs/00\.workspace/(?:01\.project|03\.process|04\.quality))/[a-z0-9-]+\.md#[a-z0-9-]+"
)


@dataclasses.dataclass(frozen=True, slots=True)
class CrosswalkRow:
    gate_id: str
    suites: tuple[str, ...]
    consumers: tuple[str, ...]
    entrypoint: str
    argv: tuple[str, ...]
    test_modules: tuple[str, ...]
    owner: str
    local_only: bool
    unique_guarantee: str
    duplicate_of: tuple[str, ...]


def build_gate_crosswalk(
    registry: GateRegistry,
    public: PublicGateContract,
    authorities: Mapping[str, str],
) -> tuple[CrosswalkRow, ...]:
    """Derive the caller -> leaf -> consumer table from the typed contract.

    The owner is the leaf's declared `rule_owner`. A leaf without one falls back
    to the manifest authority of its entrypoint in `authorities`; an authority
    that is the contract itself names no rule, so it is UNOWNED.
    """

    node_by_id = {node.gate_id: node for node in registry.nodes}
    suites_of: dict[str, list[str]] = {}
    for route in public.suites:
        for gate_id in _expanded_ids(node_by_id, route.root_gate_ids):
            suites_of.setdefault(gate_id, []).append(route.name)
    parents: dict[str, list[str]] = {}
    for node in registry.nodes:
        for child in node.children:
            parents.setdefault(child, []).append(node.gate_id)
    leaves = [n for n in registry.nodes if n.kind is GateKind.LEAF]
    command = {
        n.gate_id: (n.entrypoint, n.argv, n.cwd, n.allowed_env_keys) for n in leaves
    }
    unique_ids = {n.gate_id for n in leaves if n.guarantee in ("security", "deploy")}
    rows = []
    for node in leaves:
        gate_id = node.gate_id
        unique = "" if node.guarantee == "none" else node.guarantee
        twins = tuple(
            other.gate_id
            for other in leaves
            if other.gate_id != gate_id and command[other.gate_id] == command[gate_id]
        )
        keepers = tuple(t for t in twins if t in unique_ids)
        first = next(
            (m.gate_id for m in leaves if m.gate_id in (gate_id, *twins)), gate_id
        )
        duplicate_of = ()
        if twins and not unique:
            duplicate_of = keepers or ((first,) if first != gate_id else ())
        entrypoint = node.entrypoint.as_posix() if node.entrypoint else ""
        modules = tuple(a for a in node.argv if a.startswith("tests."))
        if entrypoint.startswith("tests/"):
            modules += (entrypoint,)
        authority = node.rule_owner or authorities.get(entrypoint, "")
        rows.append(
            CrosswalkRow(
                gate_id=gate_id,
                suites=tuple(suites_of.get(gate_id, ())),
                consumers=tuple(parents.get(gate_id, ())),
                entrypoint=entrypoint,
                argv=node.argv,
                test_modules=modules,
                owner=authority
                if authority and authority != ".github/workflow-contract.yml"
                else "UNOWNED",
                local_only=gate_id in public.local_only_gate_ids,
                unique_guarantee=unique,
                duplicate_of=duplicate_of,
            )
        )
    return tuple(rows)


def _require_fields(
    record: Mapping[str, object],
    allowed: frozenset[str],
    required: set[str],
    code: str,
    path: str,
) -> None:
    if set(record) - allowed or not required.issubset(record):
        raise GateContractError(code, path, "record fields do not match the schema")


def _require_records(value: object, code: str, path: str) -> list[Mapping[str, object]]:
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise GateContractError(code, path, "the field must be an array of objects")
    return value


def _string(value: object, code: str, path: str) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise GateContractError(code, path, "the field must be a nonempty string")
    return value


def _strings(
    value: object,
    code: str,
    path: str,
    *,
    unique: bool = True,
) -> tuple[str, ...]:
    if (
        not isinstance(value, list)
        or any(not isinstance(item, str) or "\x00" in item for item in value)
        or (unique and len(value) != len(set(value)))
    ):
        raise GateContractError(code, path, "the field must be a unique string array")
    return tuple(value)


def _relative_path(
    value: object, code: str, path: str, *, dot: bool = False
) -> pathlib.PurePosixPath:
    source = _string(value, code, path)
    candidate = pathlib.PurePosixPath(source)
    if (
        candidate.is_absolute()
        or ".." in candidate.parts
        or (source == "." and not dot)
        or candidate.as_posix() != source
    ):
        raise GateContractError(
            code, path, "the field must be a canonical repository path"
        )
    return candidate


def _parse_node(record: Mapping[str, object], path: str) -> GateNode:
    gate_id = _string(record.get("gate_id"), "ci-gate-node-value", path)
    if not _IDENTIFIER.fullmatch(gate_id):
        raise GateContractError(
            "ci-gate-node-value",
            path,
            "the gate identifier is invalid",
        )
    try:
        kind = GateKind(record.get("kind"))
    except (TypeError, ValueError):
        raise GateContractError(
            "ci-gate-kind", path, "the gate kind is invalid"
        ) from None
    common = {"gate_id", "kind", "opaque"}
    if kind is GateKind.AGGREGATE:
        _require_fields(
            record,
            frozenset(common | {"children"}),
            common | {"children"},
            "ci-gate-kind-fields",
            path,
        )
        children = _strings(record["children"], "ci-gate-children", path)
        if not children or record["opaque"] is not False:
            raise GateContractError(
                "ci-gate-kind-fields", path, "aggregate fields are invalid"
            )
        return GateNode(
            gate_id,
            kind,
            None,
            None,
            (),
            None,
            (),
            None,
            False,
            children,
        )
    execution = common | {
        "entrypoint",
        "argv",
        "cwd",
        "allowed_env_keys",
        "timeout_minutes",
    }
    required = execution | (
        {"suite_key", "guarantee", "rule_owner"} if kind is GateKind.LEAF else set()
    )
    optional = {"security_db"} if kind is GateKind.LEAF else set()
    _require_fields(
        record, frozenset(required | optional), required, "ci-gate-kind-fields", path
    )
    opaque = record["opaque"]
    if opaque is not (kind is GateKind.LEAF):
        raise GateContractError(
            "ci-gate-kind-fields", path, "executable gate fields are invalid"
        )
    timeout = record["timeout_minutes"]
    if (
        not isinstance(timeout, int)
        or isinstance(timeout, bool)
        or not 1 <= timeout <= 60
    ):
        raise GateContractError("ci-gate-timeout", path, "the timeout is invalid")
    env_keys = _strings(record["allowed_env_keys"], "ci-gate-env", path)
    if any(
        not _ENV_KEY.fullmatch(key)
        or _SECRET_ENV_SHAPE.search(key)
        or key not in _ADMITTED_ENV_KEYS
        for key in env_keys
    ):
        raise GateContractError(
            "ci-gate-env", path, "an environment key is not admitted"
        )
    suite_key = (
        _string(record["suite_key"], "ci-gate-suite-key", path)
        if kind is GateKind.LEAF
        else None
    )
    guarantee = (
        _string(record["guarantee"], "ci-gate-guarantee", path)
        if kind is GateKind.LEAF
        else ""
    )
    if kind is GateKind.LEAF and guarantee not in _GUARANTEES:
        raise GateContractError(
            "ci-gate-guarantee", path, "a leaf must declare security, deploy or none"
        )
    rule_owner = (
        _string(record["rule_owner"], "ci-gate-rule-owner", path)
        if kind is GateKind.LEAF
        else ""
    )
    if kind is GateKind.LEAF and not _RULE_OWNER.fullmatch(rule_owner):
        raise GateContractError(
            "ci-gate-rule-owner",
            path,
            "rule_owner must be <governance or workspace policy>.md#<anchor>",
        )
    security_db = record.get("security_db", "")
    if security_db not in _SECURITY_DBS:
        raise GateContractError(
            "ci-gate-security-db", path, "security_db must be omitted or grype"
        )
    if suite_key is not None and gate_id != f"leaf.{suite_key}":
        raise GateContractError(
            "ci-gate-suite-id", path, "leaf identity must match its suite key"
        )
    return GateNode(
        gate_id,
        kind,
        suite_key,
        _relative_path(record["entrypoint"], "ci-gate-entrypoint", path),
        _strings(record["argv"], "ci-gate-argv", path, unique=False),
        _relative_path(record["cwd"], "ci-gate-cwd", path, dot=True),
        env_keys,
        timeout,
        opaque,
        (),
        guarantee,
        security_db,
        rule_owner,
    )


def _expanded_all_ids(
    node_by_id: Mapping[str, GateNode], roots: tuple[str, ...]
) -> tuple[str, ...]:
    ordered: list[str] = []
    seen: set[str] = set()
    pending = list(reversed(roots))
    while pending:
        gate_id = pending.pop()
        if gate_id in seen:
            continue
        if gate_id not in node_by_id:
            raise GateContractError(
                "ci-gate-child-missing",
                "gate_nodes",
                "a registered root or child does not exist",
            )
        seen.add(gate_id)
        ordered.append(gate_id)
        pending.extend(reversed(node_by_id[gate_id].children))
    return tuple(ordered)


def _expanded_ids(
    node_by_id: Mapping[str, GateNode], roots: tuple[str, ...]
) -> tuple[str, ...]:
    return tuple(
        gate_id
        for gate_id in _expanded_all_ids(node_by_id, roots)
        if node_by_id[gate_id].kind is not GateKind.AGGREGATE
    )


def _setup_prerequisite_violation(
    node_by_id: Mapping[str, GateNode],
    roots: tuple[str, ...],
) -> tuple[str, str, str] | None:
    for root_gate_id in roots:
        ordered = _expanded_ids(node_by_id, (root_gate_id,))
        positions = {gate_id: index for index, gate_id in enumerate(ordered)}
        for consumer, prerequisites in _SETUP_PREREQUISITES.items():
            consumer_index = positions.get(consumer)
            if consumer_index is None:
                continue
            for prerequisite in prerequisites:
                prerequisite_index = positions.get(prerequisite)
                if prerequisite_index is None or prerequisite_index >= consumer_index:
                    return root_gate_id, prerequisite, consumer
    return None


def _active_aggregate_child_violation(
    node_by_id: Mapping[str, GateNode],
) -> tuple[str, str] | None:
    for aggregate, required_children in _REQUIRED_ACTIVE_AGGREGATE_CHILDREN.items():
        node = node_by_id.get(aggregate)
        if node is None:
            continue
        if node.kind is not GateKind.AGGREGATE:
            return aggregate, required_children[0]
        for child in required_children:
            if child not in node.children:
                return aggregate, child
    return None


def _active_aggregate_order_violation(
    node_by_id: Mapping[str, GateNode],
) -> str | None:
    for aggregate in _EXACT_ORDER_ACTIVE_AGGREGATES:
        node = node_by_id.get(aggregate)
        if node is None or node.kind is not GateKind.AGGREGATE:
            continue
        if node.children != _REQUIRED_ACTIVE_AGGREGATE_CHILDREN[aggregate]:
            return aggregate
    return None


def _graph_has_cycle(node_by_id: Mapping[str, GateNode]) -> bool:
    state: dict[str, int] = {}
    for start in node_by_id:
        if state.get(start, 0) != 0:
            continue
        state[start] = 1
        stack: list[tuple[str, int]] = [(start, 0)]
        while stack:
            gate_id, child_index = stack[-1]
            children = node_by_id[gate_id].children
            if child_index >= len(children):
                state[gate_id] = 2
                stack.pop()
                continue
            child = children[child_index]
            stack[-1] = (gate_id, child_index + 1)
            child_state = state.get(child, 0)
            if child_state == 1:
                return True
            if child_state == 0:
                state[child] = 1
                stack.append((child, 0))
    return False


def _json_depth_within_limit(source: str) -> bool:
    depth = 0
    in_string = False
    escaped = False
    for character in source:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            in_string = True
        elif character in "[{":
            depth += 1
            if depth > _MAX_JSON_DEPTH:
                return False
        elif character in "]}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0 and not in_string


def validate_rule_owners(
    root: pathlib.Path,
    registry: GateRegistry,
) -> tuple[GateFinding, ...]:
    """Every leaf names an existing canonical heading as its rule owner."""

    findings: list[GateFinding] = []
    anchors: dict[str, frozenset[str]] = {}
    for node in registry.nodes:
        if node.kind is not GateKind.LEAF:
            continue
        document, _, anchor = node.rule_owner.partition("#")
        if document not in anchors:
            anchors[document] = _heading_anchors(root, document)
        if anchor not in anchors[document]:
            findings.append(
                GateFinding(
                    "ci-gate-rule-owner",
                    f"gate_nodes/{node.gate_id}",
                    "rule_owner must name an existing canonical document heading",
                )
            )
    return tuple(findings)


# Commit only complete attributes: Unicode whitespace is also legal inside an
# unquoted value, so check the boundary before making the repetition possessive.
_OWNER_HTML_TAG = (
    r"(?:<[A-Za-z][A-Za-z0-9-]*(?:\s+[a-zA-Z_:][a-zA-Z0-9:._-]*"
    r"(?:\s*=\s*(?:[^\"'=<>`\x00-\x20]+|'[^']*'|\"[^\"]*\"))?(?=\s|/?>))*+\s*/?>"
    r"|</[A-Za-z][A-Za-z0-9-]*\s*>)"
)


def _owner_html_end(line: str, *, paragraph: bool) -> str | None:
    """CommonMark HTML block boundaries relevant to literal ATX visibility."""
    line = re.sub(r"^ {0,3}", "", line)
    for opening, closing, flags in (
        (
            r"<(script|pre|style|textarea)(?=\s|>|$)",
            r"</(?:script|pre|style|textarea)>",
            re.I,
        ),
        (r"<\?", r"\?>", 0),
        (r"<!\[CDATA\[", r"\]\]>", 0),
        (r"<![A-Z]", r">", 0),
    ):
        if re.match(opening, line, flags):
            return closing
    tags = (
        "address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|"
        "dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|"
        "frameset|h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|"
        "nav|noframes|ol|optgroup|option|p|param|search|section|summary|table|tbody|"
        "td|tfoot|th|thead|title|tr|track|ul"
    )
    if re.match(rf"</?(?:{tags})(?=\s|/?>|$)", line, re.I):
        return r"^[ \t]*$"
    return (
        r"^[ \t]*$"
        if not paragraph and re.fullmatch(_OWNER_HTML_TAG + r"\s*", line)
        else None
    )


def _owner_comment_line(
    text: str, start: int, stop: int, active: bool, tag_until: int
) -> tuple[str, bool, int]:
    """Mask comments without ever treating their contents as block openers."""
    position = start
    visible = ""
    while position < stop:
        if position < tag_until:
            end = min(stop, tag_until)
            visible += text[position:end]
            position = end
            continue
        if active:
            boundary = text.find("-->", position, stop)
        else:
            boundary = text.find("<", position, stop)
            token = (
                re.compile(_OWNER_HTML_TAG).match(text, boundary)
                if boundary >= 0
                else None
            )
            if token:
                visible += text[position:boundary]
                position, tag_until = boundary, token.end()
                continue
            if boundary >= 0 and not text.startswith("<!--", boundary):
                visible += text[position : boundary + 1]
                position = boundary + 1
                continue
        if boundary < 0:
            return (
                visible + (" " * (stop - position) if active else text[position:stop]),
                active,
                tag_until,
            )
        end = boundary + (3 if active else 4)
        visible += (
            " " * (end - position) if active else text[position:boundary] + " " * 4
        )
        position, active = end, not active
    return visible, active, tag_until


def _owner_visible_lines(lines: list[str], marker: str) -> tuple[list[str], bool]:
    """Track mutually exclusive literal blocks before recognizing headings."""
    visible: list[str] = []
    marked = comment = paragraph = False
    fence: str | None = None
    html_end: str | None = None
    text = "\n".join(lines)
    position = tag_until = 0
    for line in lines:
        start = position
        position += len(line) + 1
        if fence is not None:
            if re.fullmatch(
                rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}[ \t]*", line
            ):
                fence = None
            continue
        if html_end is not None:
            if re.search(html_end, line, re.I):
                html_end = None
            continue
        literal_tag = start < tag_until
        opening = (
            None
            if comment or literal_tag
            else re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        )
        if opening and not (opening[1][0] == "`" and "`" in opening[2]):
            fence, paragraph = opening[1], False
            continue
        ending = (
            None
            if comment or literal_tag
            else _owner_html_end(line, paragraph=paragraph)
        )
        if ending is not None:
            html_end = None if re.search(ending, line, re.I) else ending
            paragraph = False
            continue
        marked |= not comment and line == marker
        masked, comment, tag_until = _owner_comment_line(
            text, start, position - 1, comment, tag_until
        )
        visible.append(masked)
        paragraph = bool(masked.strip()) and not re.match(
            r"^ {0,3}#{1,6}(?:\s|$)", masked
        )
    return visible, marked


def _rule_owner_headings(text: str, core: Mapping) -> tuple[tuple[int, str], ...]:
    """Read real headings without loading optional Markdown or YAML parsers."""

    lines = text.splitlines()
    if lines[:1] == ["---"]:
        end = next(
            (index for index in range(1, len(lines)) if lines[index] == "---"), -1
        )
        if end < 0:
            return ()
        lines = lines[end + 1 :]
    visible, marked = _owner_visible_lines(lines, core["payload_encoding"]["marker"])
    headings = tuple(
        (len(match[1]), match[2])
        for line in visible
        if (match := re.fullmatch(r"(#{1,6})\s+(.+?)\s*", line))
    )
    if marked or any(
        level == 2 and title in core["headings"] for level, title in headings
    ):
        expected = tuple(
            pair
            for parent, children in core["headings"].items()
            for pair in ((2, parent), *((3, child) for child in children))
        )
        if tuple(item for item in headings if item[0] in (2, 3)) != expected:
            return ()
    return headings


def _heading_anchors(root: pathlib.Path, document: str) -> frozenset[str]:
    """GitHub-style heading anchors of one tracked canonical document."""

    from scripts.lib.document_governance.common_document import (
        CommonDocumentError,
        load_contract,
    )

    path = pathlib.PurePosixPath(document)
    if (
        not _RULE_OWNER.fullmatch(f"{document}#x")
        or not _path_without_symlinks(root, path)
        or not root.joinpath(*path.parts).is_file()
    ):
        return frozenset()
    try:
        text = (root / document).read_text(encoding="utf-8")
        headings = _rule_owner_headings(text, load_contract(root=root))
    except (OSError, UnicodeDecodeError, CommonDocumentError):
        return frozenset()
    anchors = set()
    for _, title in headings:
        slug = re.sub(r"[`*_~]", "", title.lower())
        slug = re.sub(r"[^\w\- ]", "", slug)
        anchors.add(re.sub(r" ", "-", slug).strip("-"))
    return frozenset(anchors)


def _tracked_regular_file(root: pathlib.Path, path: pathlib.PurePosixPath) -> bool:
    candidate = root.joinpath(*path.parts)
    try:
        if not _path_without_symlinks(root, path) or not candidate.is_file():
            return False
        environment = {
            "PATH": os.defpath,
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
        }
        result = subprocess.run(
            [
                "git",
                "--literal-pathspecs",
                "ls-files",
                "--error-unmatch",
                "--",
                path.as_posix(),
            ],
            cwd=root,
            capture_output=True,
            check=False,
            env=environment,
            timeout=_GIT_TIMEOUT_SECONDS,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _canonical_directory(root: pathlib.Path, path: pathlib.PurePosixPath) -> bool:
    candidate = root if path.as_posix() == "." else root.joinpath(*path.parts)
    try:
        return (
            not candidate.is_symlink()
            and candidate.is_dir()
            and candidate.resolve() == candidate
        )
    except OSError:
        return False


def _path_without_symlinks(
    root: pathlib.Path,
    path: pathlib.PurePosixPath,
) -> bool:
    candidate = root
    try:
        for part in path.parts:
            if part == ".":
                continue
            candidate = candidate / part
            if candidate.is_symlink():
                return False
        return True
    except OSError:
        return False
