"""PostgreSQL 18 purge helpers for Platform Setup relational sync (`org_units` & `workspaces`)."""

from __future__ import annotations

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection


async def purge_removed_org_units(
    conn: AsyncConnection,
    *,
    root_org_id: UUID,
    active_org_uuids: list[UUID],
) -> None:
    """Re-point foreign keys and delete `BU`/`TEAM` rows removed from the setup snapshot."""
    stale_rows = (
        await conn.execute(
            sa.text(
                """
                SELECT id FROM org_units
                WHERE unit_type IN ('BU', 'TEAM')
                """
            )
        )
    ).fetchall()
    active_set = set(active_org_uuids)
    stale_ids = [UUID(str(r[0])) for r in stale_rows if UUID(str(r[0])) not in active_set]
    if not stale_ids:
        return

    for stale_id in stale_ids:
        await conn.execute(
            sa.text("UPDATE org_units SET parent_id = :root_id WHERE parent_id = :stale_id"),
            {"root_id": root_org_id, "stale_id": stale_id},
        )
        await conn.execute(
            sa.text(
                "UPDATE users SET primary_org_unit_id = :root_id "
                "WHERE primary_org_unit_id = :stale_id"
            ),
            {"root_id": root_org_id, "stale_id": stale_id},
        )
        await conn.execute(
            sa.text(
                "UPDATE workspaces SET owner_org_unit_id = :root_id "
                "WHERE owner_org_unit_id = :stale_id"
            ),
            {"root_id": root_org_id, "stale_id": stale_id},
        )
        await conn.execute(
            sa.text(
                "UPDATE catalog_items SET owner_org_unit_id = :root_id "
                "WHERE owner_org_unit_id = :stale_id"
            ),
            {"root_id": root_org_id, "stale_id": stale_id},
        )
        await conn.execute(
            sa.text("DELETE FROM org_units WHERE id = :stale_id AND unit_type IN ('BU', 'TEAM')"),
            {"stale_id": stale_id},
        )


async def purge_removed_workspaces(
    conn: AsyncConnection,
    *,
    active_ws_uuids: list[UUID],
) -> None:
    """Delete `workspaces` rows removed from the setup snapshot when not locked by snapshots."""
    existing_rows = (
        await conn.execute(
            sa.text(
                """
                SELECT id FROM workspaces
                WHERE COALESCE(settings_jsonb->>'is_personal_workspace', 'false') <> 'true'
                  AND settings_jsonb->>'personal_owner_user_id' IS NULL
                """
            )
        )
    ).fetchall()
    active_set = set(active_ws_uuids)
    stale_ids = [UUID(str(r[0])) for r in existing_rows if UUID(str(r[0])) not in active_set]
    for stale_ws_id in stale_ids:
        has_immutable_snapshot = (
            await conn.execute(
                sa.text(
                    "SELECT count(*) FROM blackboard_snapshots bs "
                    "JOIN workflow_runs wr ON wr.id = bs.run_id "
                    "WHERE wr.workspace_id = :ws_id"
                ),
                {"ws_id": stale_ws_id},
            )
        ).scalar_one()
        if int(has_immutable_snapshot or 0) == 0:
            await conn.execute(
                sa.text("DELETE FROM workspaces WHERE id = :ws_id"),
                {"ws_id": stale_ws_id},
            )
