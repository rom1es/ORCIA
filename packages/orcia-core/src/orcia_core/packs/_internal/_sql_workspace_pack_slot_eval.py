"""Cohesive SQL slot migration, priority resolution & run-readiness helpers for workspace packs."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncConnection

from orcia_core.packs._internal._sql_pack_plugin_lookup import (
    extract_pinned_plugin_assets_from_manifest,
)
from orcia_core.packs._internal._sql_workspace_pack_queries import decode_declared_slots
from orcia_core.packs.errors import PackActivationInvalidError, PackSlotUnboundError
from orcia_core.packs.models import PackSlotSpec
from orcia_core.packs.slot_guard import (
    EffectiveSlotBindingView,
    PinnedPackManifestEntry,
    evaluate_pack_slot_readiness,
    is_binding_compatible_with_slot,
)


async def migrate_and_prune_slot_bindings_conn(
    conn: AsyncConnection,
    *,
    ws_uuid: str,
    bid: str,
    pslug: str,
    declared: Sequence[PackSlotSpec],
    existing_bindings: Mapping[str, EffectiveSlotBindingView],
) -> None:
    """Migrate compatible slot bindings to new bundle and prune obsolete/incompatible ones."""
    declared_by_key = {s.slot_key: s for s in declared}
    await conn.execute(
        sa.text(
            "UPDATE workspace_pack_slot_bindings "
            "SET pack_bundle_id = CAST(:bid AS uuid) "
            "WHERE workspace_id = CAST(:ws AS uuid) AND LOWER(pack_slug) = LOWER(:slug)"
        ),
        {"bid": bid, "ws": ws_uuid, "slug": pslug},
    )
    for bound_key, existing_b in list(existing_bindings.items()):
        target_slot = declared_by_key.get(bound_key)
        if target_slot is None or not is_binding_compatible_with_slot(existing_b, target_slot):
            await conn.execute(
                sa.text(
                    "DELETE FROM workspace_pack_slot_bindings "
                    "WHERE workspace_id = CAST(:ws AS uuid) "
                    "AND LOWER(pack_slug) = LOWER(:slug) AND slot_key = :skey"
                ),
                {"ws": ws_uuid, "slug": pslug, "skey": bound_key},
            )


async def resolve_activation_priority_conn(
    conn: AsyncConnection,
    *,
    ws_uuid: str,
    pslug: str,
    priority_order: int | None,
    instance: str | None,
) -> int:
    """Resolve effective priority order and verify zero conflict among active packs."""
    await conn.execute(sa.text("SET CONSTRAINTS uq_workspace_pack_priority DEFERRED"))
    existing = (
        await conn.execute(
            sa.text(
                "SELECT priority_order, is_active FROM workspace_pack_activations "
                "WHERE workspace_id = CAST(:ws AS uuid) "
                "AND LOWER(pack_slug) = LOWER(:slug) LIMIT 1 FOR UPDATE"
            ),
            {"ws": ws_uuid, "slug": pslug},
        )
    ).first()
    eff_prio = priority_order
    if eff_prio is None:
        if existing is not None and bool(existing[1]) and existing[0] is not None:
            eff_prio = int(existing[0])
        else:
            max_p = (
                await conn.execute(
                    sa.text(
                        "SELECT COALESCE(MAX(priority_order), 0) "
                        "FROM workspace_pack_activations "
                        "WHERE workspace_id = CAST(:ws AS uuid) AND is_active = TRUE"
                    ),
                    {"ws": ws_uuid},
                )
            ).scalar_one()
            eff_prio = int(max_p) + 1
    conflict_slug = (
        await conn.execute(
            sa.text(
                "SELECT pack_slug FROM workspace_pack_activations "
                "WHERE workspace_id = CAST(:ws AS uuid) AND is_active = TRUE "
                "AND priority_order = :prio AND LOWER(pack_slug) <> LOWER(:slug) LIMIT 1"
            ),
            {"ws": ws_uuid, "prio": eff_prio, "slug": pslug},
        )
    ).scalar()
    if conflict_slug is not None:
        raise PackActivationInvalidError(
            detail_override=(
                f"priority_order={eff_prio} already assigned to active pack {conflict_slug!r}."
            ),
            instance=instance,
        )
    return eff_prio


def row_matches_pack_target(
    row: RowMapping | Mapping[str, Any],
    norm_target: str,
    target_bundle: Mapping[str, Any] | None = None,
) -> bool:
    """Return True iff `row` corresponds to the targeted `workflow_pack_id` or `target_bundle`."""
    row_slug = str(row["slug"]).strip().lower()
    row_pid = str(row["pack_id"]).strip().lower()
    row_bid = str(row["pack_bundle_id"]).strip().lower()
    if norm_target and norm_target in (row_slug, row_pid, row_bid):
        return True
    if target_bundle is not None:
        t_slug = str(target_bundle.get("slug") or "").strip().lower()
        t_pid = str(target_bundle.get("pack_id") or "").strip().lower()
        t_bid = str(target_bundle.get("id") or "").strip().lower()
        if (
            (t_slug and row_slug == t_slug)
            or (t_pid and row_pid == t_pid)
            or (t_bid and row_bid == t_bid)
        ):
            return True
    return False


def evaluate_active_packs_for_run(
    rows: Sequence[RowMapping | Mapping[str, Any]],
    bindings_by_pack: Mapping[str, Mapping[str, EffectiveSlotBindingView]],
    *,
    workflow_pack_id: str | None,
    target_bundle: Mapping[str, Any] | None = None,
    instance: str | None = None,
) -> list[PinnedPackManifestEntry]:
    """Evaluate active packs: fail 422 on targeted unbound pack; exclude non-targeted unbound."""
    norm_target = (workflow_pack_id or "").strip().lower()
    ordered_rows = sorted(
        rows,
        key=lambda r: (
            0 if row_matches_pack_target(r, norm_target, target_bundle) else 1,
            int(r["priority_order"] or 9999),
        ),
    )
    pinned: list[PinnedPackManifestEntry] = []
    for r in ordered_rows:
        pslug = str(r["slug"]).strip().lower()
        declared = decode_declared_slots(r["declared_slots_jsonb"])
        resolved_slots, missing_required = evaluate_pack_slot_readiness(
            declared,
            bindings_by_pack.get(pslug, {}),
            pack_slug=pslug,
            raise_on_missing=False,
            instance=instance,
        )
        if missing_required:
            if row_matches_pack_target(r, norm_target, target_bundle):
                raise PackSlotUnboundError(
                    pack_slug=pslug,
                    missing_slots=missing_required,
                    instance=instance,
                )
            continue
        pinned.append(
            PinnedPackManifestEntry(
                pack_bundle_id=str(r["pack_bundle_id"]),
                pack_slug=pslug,
                version=str(r["version"]),
                archive_sha256=str(r["archive_sha256"]).strip(),
                priority_order=int(r["priority_order"]),
                resolved_pack_slots=resolved_slots,
                pinned_plugin_assets=extract_pinned_plugin_assets_from_manifest(
                    r.get("manifest_jsonb")
                ),
            )
        )
    pinned.sort(key=lambda entry: (entry.priority_order, entry.pack_slug))
    return pinned


__all__ = [
    "evaluate_active_packs_for_run",
    "migrate_and_prune_slot_bindings_conn",
    "resolve_activation_priority_conn",
    "row_matches_pack_target",
]
