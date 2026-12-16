"""Read the recorded generation 7 package form through a Registry that has it.

The current Registry records no Spec Package: `package_generations.first_package`
is 1, so it places every numbered package in generation 8. A test
of the recorded form reads it through the current Registry with the boundary
the recorded packages had (generation 8 from package 0271), and keeps one
assertion that the current Registry places the same path in generation 8.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Mapping

from scripts.lib.document_governance.registry import DocumentRegistry, load_registry

RECORDED_FIRST_PACKAGE = 271


def recorded_common(
    common: Mapping[str, object], first_package: int = RECORDED_FIRST_PACKAGE
) -> dict[str, object]:
    """`common` with packages numbered before `first_package` recorded."""

    placement = common["package_generations"]
    assert isinstance(placement, Mapping)
    return {
        **common,
        "package_generations": {**placement, "first_package": first_package},
    }


def recorded_registry(
    registry: DocumentRegistry | None = None,
    first_package: int = RECORDED_FIRST_PACKAGE,
) -> DocumentRegistry:
    """The current (or given) Registry with recorded packages before 0271."""

    registry = registry or load_registry()
    return dataclasses.replace(
        registry, common=recorded_common(registry.common, first_package)
    )


def recorded_registry_document(raw: Mapping[str, object]) -> dict[str, object]:
    """A Registry document (JSON) whose packages before 0271 are recorded.

    The Spec space is advanced to the boundary, as a valid Registry needs:
    the first generation 8 package is never past the next Spec number.
    """

    document = json.loads(json.dumps(raw))
    document["common"] = recorded_common(document["common"])
    document["identity_spaces"]["spec"].update(
        high_water=RECORDED_FIRST_PACKAGE - 1, next_number=RECORDED_FIRST_PACKAGE
    )
    return document
