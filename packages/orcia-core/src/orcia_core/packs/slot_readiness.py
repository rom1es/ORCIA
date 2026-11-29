"""Pure domain models & builders for soft pack activation readiness.

Zero framework or database driver imports (`AD-19`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from orcia_core.packs.models import PackSlotSpec


@dataclass(frozen=True)
class MissingDatasourceSlot:
    """Structured metadata describing an unbound required datasource slot."""

    slot_id: str
    connector_scheme: str
    required: bool = True
    label: str = ""


def build_missing_datasource_slots(
    declared_slots: Sequence[PackSlotSpec],
    missing_slots: Sequence[str],
) -> list[MissingDatasourceSlot]:
    """Map missing slot keys onto `declared_slots` metadata with undeclared fallback."""
    by_key = {spec.slot_key: spec for spec in declared_slots}
    result: list[MissingDatasourceSlot] = []
    for slot_key in missing_slots:
        spec = by_key.get(slot_key)
        if spec is None:
            result.append(
                MissingDatasourceSlot(
                    slot_id=slot_key,
                    connector_scheme="",
                    required=True,
                    label=slot_key,
                )
            )
            continue
        result.append(
            MissingDatasourceSlot(
                slot_id=spec.slot_key,
                connector_scheme=spec.scheme or spec.connector_kind or "",
                required=spec.required,
                label=spec.description_fr or spec.description_en or spec.slot_key,
            )
        )
    return result


__all__ = [
    "MissingDatasourceSlot",
    "build_missing_datasource_slots",
]
