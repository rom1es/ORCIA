"""L2 PG18 Integration Tests: Advisory Lock Serialization & Contention Guards (Story 1)."""

from __future__ import annotations

import asyncio
from uuid import UUID

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.bootstrap import (
    compute_datasource_sync_lock_key,
    trigger_workspace_datasource_sync_on_postgres18,
)
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.permissions.errors import ResourceNotFoundError
from orcia_core.rag.errors import NoActiveEmbeddingModelError


@pytest.mark.asyncio
async def test_advisory_lock_contention_and_clean_unlock_on_error_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """REQ-04: Concurrent sync dispatches once, preserves non-SOURCE_CODE guards, unlocks."""
    database_url = isolated_worker_pg18_env.async_database_url
    ws_id = str(UUID(new_uuid7_str()))
    ds_id = str(UUID(new_uuid7_str()))
    doc_ds_id = str(UUID(new_uuid7_str()))
    lock_key = compute_datasource_sync_lock_key(ds_id)
    doc_lock_key = compute_datasource_sync_lock_key(doc_ds_id)

    engine = create_async_engine(database_url)
    try:
        async with engine.begin() as conn:
            ou_id = (await conn.execute(sa.text("SELECT id FROM org_units LIMIT 1;"))).scalar()
            if ou_id is None:
                ou_id = UUID(new_uuid7_str())
                await conn.execute(
                    sa.text(
                        "INSERT INTO org_units (id, slug, name, unit_type) "
                        "VALUES (:id, :slug, 'Test OU', 'TEAM') ON CONFLICT (id) DO NOTHING;"
                    ),
                    {"id": ou_id, "slug": f"ou-{ws_id[:8]}"},
                )
            await conn.execute(
                sa.text(
                    "INSERT INTO workspaces (id, slug, name, owner_org_unit_id, visibility_mode) "
                    "VALUES (:id, :slug, 'Advisory Lock WS', :ou_id, 'STANDARD') "
                    "ON CONFLICT (id) DO NOTHING;"
                ),
                {"id": UUID(ws_id), "slug": f"ws-{ws_id[:8]}", "ou_id": ou_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO workspace_datasources "
                    "(id, workspace_id, alias, scheme, uri, role, source_nature, "
                    "freshness_status, codegraph_enabled, codegraph_status) "
                    "VALUES (:id, :wid, 'Lock Repo', 'git', 'https://git.local/lock.git', "
                    "'read_only_corpus', 'SOURCE_CODE', 'PENDING_INITIAL_SYNC', TRUE, 'DISABLED')"
                ),
                {"id": UUID(ds_id), "wid": UUID(ws_id)},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO workspace_datasources "
                    "(id, workspace_id, alias, scheme, uri, role, source_nature, freshness_status) "
                    "VALUES (:id, :wid, 'Lock Doc', 'confluence', 'https://conf.local/doc', "
                    "'read_only_corpus', 'DOCUMENT_KB', 'PENDING_INITIAL_SYNC')"
                ),
                {"id": UUID(doc_ds_id), "wid": UUID(ws_id)},
            )

        winner_entered = asyncio.Event()
        release_winner = asyncio.Event()
        dispatches: list[str] = []

        async def _winner_cb(rec: object) -> None:
            dispatches.append("winner")
            winner_entered.set()
            await release_winner.wait()

        async def _contender_cb(rec: object) -> None:
            dispatches.append("contender")

        winner_task = asyncio.create_task(
            trigger_workspace_datasource_sync_on_postgres18(
                engine,
                workspace_id=ws_id,
                datasource_id=ds_id,
                on_source_code_committed=_winner_cb,
            )
        )
        await winner_entered.wait()

        contender_rec = await trigger_workspace_datasource_sync_on_postgres18(
            engine,
            workspace_id=ws_id,
            datasource_id=ds_id,
            on_source_code_committed=_contender_cb,
        )
        assert contender_rec.codegraph_status == "INDEXING"
        assert dispatches == ["winner"]

        release_winner.set()
        winner_rec = await winner_task
        assert winner_rec.codegraph_status == "INDEXING"

        # Non-SOURCE_CODE contention still waits and enforces 422 NoActiveEmbeddingModelError
        async with engine.connect() as locker:
            await locker.execute(sa.text("SELECT pg_advisory_lock(:k)"), {"k": doc_lock_key})
            await locker.commit()

            async def _release_soon() -> None:
                await asyncio.sleep(0.05)
                await locker.execute(sa.text("SELECT pg_advisory_unlock(:k)"), {"k": doc_lock_key})
                await locker.commit()

            rel_task = asyncio.create_task(_release_soon())
            with pytest.raises(NoActiveEmbeddingModelError):
                await trigger_workspace_datasource_sync_on_postgres18(
                    engine, workspace_id=ws_id, datasource_id=doc_ds_id
                )
            await rel_task

        # Inner DB transaction error releases advisory lock cleanly (0 pg_locks remaining)
        with pytest.raises(ResourceNotFoundError):
            await trigger_workspace_datasource_sync_on_postgres18(
                engine, workspace_id=ws_id, datasource_id=str(UUID(new_uuid7_str()))
            )
        async with engine.connect() as conn:
            held_locks = (
                await conn.execute(
                    sa.text(
                        "SELECT COUNT(*) FROM pg_locks "
                        "WHERE locktype = 'advisory' "
                        "AND ((classid::bigint << 32) | (objid::bigint & 4294967295)) = :k"
                    ),
                    {"k": lock_key},
                )
            ).scalar_one()
            total_adv = (
                await conn.execute(
                    sa.text("SELECT COUNT(*) FROM pg_locks WHERE locktype = 'advisory'")
                )
            ).scalar_one()
            assert held_locks == 0
            assert total_adv == 0

        # Sibling datasources sharing URI preserve code_graph_edges on single DELETE (A-3 / E-7)
        from orcia_core.bootstrap import delete_workspace_datasource_on_postgres18

        sib_a, sib_b = str(UUID(new_uuid7_str())), str(UUID(new_uuid7_str()))
        shared_uri = "https://git.local/shared.git"
        async with engine.begin() as conn:
            for sid, salias in ((sib_a, "Sib A"), (sib_b, "Sib B")):
                await conn.execute(
                    sa.text(
                        "INSERT INTO workspace_datasources (id, workspace_id, alias, scheme, uri, "
                        "role, source_nature) VALUES (:id, :wid, :alias, 'git', :uri, "
                        "'read_only_corpus', 'SOURCE_CODE')"
                    ),
                    {"id": UUID(sid), "wid": UUID(ws_id), "alias": salias, "uri": shared_uri},
                )
            await conn.execute(
                sa.text(
                    "INSERT INTO code_graph_edges (id, edge_key, workspace_id, source_repo_uri, "
                    "source_symbol, target_repo_uri, target_symbol, edge_type) "
                    "VALUES (:id, :ek, :wid, :uri, 'X', :uri, 'Y', 'CALLS')"
                ),
                {
                    "id": UUID(new_uuid7_str()),
                    "ek": f"ek-{sib_a}",
                    "wid": UUID(ws_id),
                    "uri": shared_uri,
                },
            )
        await delete_workspace_datasource_on_postgres18(
            engine, workspace_id=ws_id, datasource_id=sib_a
        )
        async with engine.connect() as conn:
            assert (
                await conn.execute(
                    sa.text("SELECT COUNT(*) FROM code_graph_edges WHERE workspace_id = :wid"),
                    {"wid": UUID(ws_id)},
                )
            ).scalar_one() == 1
        await delete_workspace_datasource_on_postgres18(
            engine, workspace_id=ws_id, datasource_id=sib_b
        )
        async with engine.connect() as conn:
            assert (
                await conn.execute(
                    sa.text("SELECT COUNT(*) FROM code_graph_edges WHERE workspace_id = :wid"),
                    {"wid": UUID(ws_id)},
                )
            ).scalar_one() == 0
    finally:
        await engine.dispose()
