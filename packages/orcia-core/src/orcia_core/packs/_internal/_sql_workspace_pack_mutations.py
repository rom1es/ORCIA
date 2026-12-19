"""Transactional PG18 workspace pack activation & deactivation (`Story 31.4`, `<= 250 L`)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine
from uuid_utils import uuid7

from orcia_core.packs._internal._sql_pack_ontology_policy_materializer import (
    append_pack_audit_event,
)
from orcia_core.packs._internal._sql_pack_plugin_lookup import extract_plugin_audit_metadata
from orcia_core.packs._internal._sql_workspace_pack_queries import (
    decode_declared_slots,
    load_effective_slot_bindings_conn,
    resolve_bundle_for_workspace_conn,
    resolve_workspace_identity_conn,
)
from orcia_core.packs._internal._sql_workspace_pack_reorder import map_pack_activation_db_error
from orcia_core.packs._internal._sql_workspace_pack_slot_eval import (
    migrate_and_prune_slot_bindings_conn,
    resolve_activation_priority_conn,
)
from orcia_core.packs._internal._sql_workspace_slot_bindings import (
    bind_workspace_pack_slots_conn,
)
from orcia_core.packs.errors import PackActivationInvalidError, PackBundleNotFoundError
from orcia_core.packs.slot_guard import (
    SlotBindingInput,
    build_missing_datasource_slots,
    evaluate_pack_slot_readiness,
)


async def activate_workspace_pack_sql(
    engine: AsyncEngine,
    *,
    workspace_id: str,
    pack_slug: str,
    bundle_id: str | None = None,
    version: str | None = None,
    priority_order: int | None = None,
    slot_bindings: Sequence[SlotBindingInput] = (),
    allow_unbound: bool = True,
    actor_id: str,
    actor_email: str | None = None,
    trace_id: str | None = None,
    instance: str | None = None,
) -> dict[str, Any]:
    """Activate a pack in a workspace (soft by default; `allow_unbound=False` raises 422)."""
    if priority_order is not None and priority_order < 1:
        raise PackActivationInvalidError(
            detail_override="priority_order must be >= 1.",
            instance=instance,
        )
    try:
        async with engine.begin() as conn:
            ws_uuid, ws_ou_id = await resolve_workspace_identity_conn(
                conn, workspace_id, instance=instance
            )
            await conn.execute(
                sa.text("SELECT id FROM workspaces WHERE id = CAST(:ws AS uuid) FOR UPDATE"),
                {"ws": ws_uuid},
            )
            bundle_row = await resolve_bundle_for_workspace_conn(
                conn,
                ws_uuid=ws_uuid,
                ws_org_unit_id=ws_ou_id,
                pack_slug=pack_slug,
                bundle_id=bundle_id,
                version=version,
                instance=instance,
            )
            pslug = str(bundle_row["slug"]).strip().lower()
            bid = str(bundle_row["id"])
            if slot_bindings:
                await bind_workspace_pack_slots_conn(
                    conn,
                    ws_uuid=ws_uuid,
                    bundle_row=bundle_row,
                    bindings=slot_bindings,
                    actor_id=actor_id,
                    actor_email=actor_email,
                    trace_id=trace_id,
                    instance=instance,
                )
            bindings = await load_effective_slot_bindings_conn(conn, ws_uuid)
            declared = decode_declared_slots(bundle_row["declared_slots_jsonb"])
            _, missing = evaluate_pack_slot_readiness(
                declared,
                bindings.get(pslug, {}),
                pack_slug=pslug,
                raise_on_missing=not allow_unbound,
                instance=instance,
            )
            await migrate_and_prune_slot_bindings_conn(
                conn,
                ws_uuid=ws_uuid,
                bid=bid,
                pslug=pslug,
                declared=declared,
                existing_bindings=bindings.get(pslug, {}),
            )
            eff_prio = await resolve_activation_priority_conn(
                conn,
                ws_uuid=ws_uuid,
                pslug=pslug,
                priority_order=priority_order,
                instance=instance,
            )
            row = (
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO workspace_pack_activations (
                            id, workspace_id, pack_bundle_id, pack_slug,
                            priority_order, is_active, activated_by, activated_at
                        )
                        VALUES (
                            CAST(:id AS uuid), CAST(:ws AS uuid), CAST(:bid AS uuid), :pslug,
                            :prio, TRUE, :actor, NOW()
                        )
                        ON CONFLICT (workspace_id, pack_slug) DO UPDATE SET
                            pack_bundle_id = EXCLUDED.pack_bundle_id,
                            priority_order = EXCLUDED.priority_order,
                            is_active = TRUE,
                            activated_by = EXCLUDED.activated_by,
                            activated_at = NOW()
                        RETURNING id::text, activated_at
                        """
                    ),
                    {
                        "id": str(uuid7()),
                        "ws": ws_uuid,
                        "bid": bid,
                        "pslug": pslug,
                        "prio": eff_prio,
                        "actor": actor_id,
                    },
                )
            ).first()
            act_manifest_raw = bundle_row.get("manifest_jsonb")
            if act_manifest_raw is None:
                m_row = (
                    await conn.execute(
                        sa.text(
                            "SELECT manifest_jsonb FROM declarative_pack_bundles "
                            "WHERE id = CAST(:bid AS uuid) LIMIT 1"
                        ),
                        {"bid": bid},
                    )
                ).first()
                act_manifest_raw = m_row[0] if m_row is not None else None
            plugin_meta = extract_plugin_audit_metadata(act_manifest_raw)
            await append_pack_audit_event(
                conn,
                event_type="PACK_ACTIVATED",
                summary=f"Activated pack {pslug}@{bundle_row['version']} in workspace {ws_uuid}",
                scope_path=f"WORKSPACE:{ws_uuid}",
                actor_id=actor_id,
                actor_email=actor_email,
                metadata={
                    "workspace_id": ws_uuid,
                    "pack_bundle_id": bid,
                    "priority": eff_prio,
                    **plugin_meta,
                },
                trace_id=trace_id,
            )
            assert row is not None
            return {
                "activation_id": str(row[0]),
                "workspace_id": ws_uuid,
                "pack_bundle_id": bid,
                "pack_slug": pslug,
                "version": str(bundle_row["version"]),
                "priority_order": eff_prio,
                "is_active": True,
                "activated_at_iso": (
                    row[1].isoformat() if hasattr(row[1], "isoformat") else str(row[1])
                ),
                "readiness_ok": len(missing) == 0,
                "missing_slots": missing,
                "missing_datasource_slots": build_missing_datasource_slots(declared, missing),
            }
    except DBAPIError as exc:
        raise map_pack_activation_db_error(exc, instance=instance) from exc


async def deactivate_workspace_pack_sql(
    engine: AsyncEngine,
    *,
    workspace_id: str,
    pack_slug: str,
    actor_id: str,
    actor_email: str | None = None,
    trace_id: str | None = None,
    instance: str | None = None,
) -> dict[str, Any]:
    """Deactivate a pack (`is_active=FALSE, priority_order=NULL` XOR constraint)."""
    try:
        async with engine.begin() as conn:
            ws_uuid, _ = await resolve_workspace_identity_conn(
                conn, workspace_id, instance=instance
            )
            await conn.execute(
                sa.text("SELECT id FROM workspaces WHERE id = CAST(:ws AS uuid) FOR UPDATE"),
                {"ws": ws_uuid},
            )
            pslug = pack_slug.strip().lower()
            row = (
                await conn.execute(
                    sa.text(
                        "UPDATE workspace_pack_activations "
                        "SET is_active = FALSE, priority_order = NULL "
                        "WHERE workspace_id = CAST(:ws AS uuid) "
                        "AND LOWER(pack_slug) = LOWER(:slug) "
                        "RETURNING id::text, pack_bundle_id::text"
                    ),
                    {"ws": ws_uuid, "slug": pslug},
                )
            ).first()
            if row is None:
                raise PackBundleNotFoundError(
                    detail_override=(
                        f"Pack activation for {pslug!r} not found in workspace {ws_uuid!r}."
                    ),
                    instance=instance,
                )
            deact_manifest_row = (
                await conn.execute(
                    sa.text(
                        "SELECT manifest_jsonb FROM declarative_pack_bundles "
                        "WHERE id = CAST(:bid AS uuid) LIMIT 1"
                    ),
                    {"bid": str(row[1])},
                )
            ).first()
            deact_plugin_meta = (
                extract_plugin_audit_metadata(deact_manifest_row[0])
                if deact_manifest_row is not None
                else {}
            )
            await append_pack_audit_event(
                conn,
                event_type="PACK_DEACTIVATED",
                summary=f"Deactivated pack {pslug} in workspace {ws_uuid}",
                scope_path=f"WORKSPACE:{ws_uuid}",
                actor_id=actor_id,
                actor_email=actor_email,
                metadata={
                    "workspace_id": ws_uuid,
                    "pack_bundle_id": str(row[1]),
                    "pack_slug": pslug,
                    **deact_plugin_meta,
                },
                trace_id=trace_id,
            )
            return {
                "workspace_id": ws_uuid,
                "pack_bundle_id": str(row[1]),
                "pack_slug": pslug,
                "is_active": False,
            }
    except DBAPIError as exc:
        raise map_pack_activation_db_error(exc, instance=instance) from exc


__all__ = [
    "activate_workspace_pack_sql",
    "deactivate_workspace_pack_sql",
]
