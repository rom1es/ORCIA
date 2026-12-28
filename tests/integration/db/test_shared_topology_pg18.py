"""Layer 2 integration test verifying shared PG18/Redis/S3 topology & typed seeds."""

from __future__ import annotations

import os

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import (
    PG_CREDS,
    SharedIntegrationTopology,
    activate_pack_with_slots,
    seed_org_workspace_admin,
)

from orcia_api.main import create_app

pytestmark = pytest.mark.story("32.3")


@pytest.mark.asyncio
async def test_shared_topology_template_clone_typed_seeds_and_create_app(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify xdist-isolated PG18 template clone, typed seeds, and real `create_app()`."""
    topo = isolated_worker_pg18_env
    seeded = await seed_org_workspace_admin(
        topo.async_database_url,
        org_slug="ent-shared-32-3",
        workspace_slug="ws-shared-32-3",
        admin_email="shared323@orcia.test",
    )
    activated = await activate_pack_with_slots(
        topo.async_database_url,
        workspace_id=seeded.workspace_id,
        pack_slug="shared-pack-32-3",
        slot_keys=("git_repo",),
    )
    assert len(activated.slot_binding_ids) == 1

    eng = create_async_engine(topo.async_database_url)
    try:
        async with eng.connect() as conn:
            ws_count = await conn.execute(
                sa.text("SELECT COUNT(*) FROM workspaces WHERE id = CAST(:ws AS uuid)"),
                {"ws": seeded.workspace_id},
            )
            assert int(ws_count.scalar_one()) == 1
            act_count = await conn.execute(
                sa.text(
                    "SELECT COUNT(*) FROM workspace_pack_activations WHERE id = CAST(:id AS uuid)"
                ),
                {"id": activated.activation_id},
            )
            assert int(act_count.scalar_one()) == 1
    finally:
        await eng.dispose()

    app = create_app()
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client,
    ):
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200


@pytest.mark.story("OPT-06")
@pytest.mark.asyncio
async def test_dbos_template_catalog_per_container_lock_and_lazy_services_skip(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify pre-migrated DBOS templates, per-container lock, and PG18-only lazy skip."""
    topo = isolated_worker_pg18_env
    before_redis = topo.redis_started
    before_s3 = topo.seaweedfs_started

    assert topo.template_clone_lock_path.parent == topo.pg_sock_dir
    assert topo.template_clone_lock_path.exists()
    assert os.environ.get("REDIS_URL") == ""
    for var in (
        "S3_ENDPOINT_URL",
        "SEAWEEDFS_ENDPOINT_URL",
        "ORCIA_SEAWEEDFS_ENDPOINT_URL",
        "SEAWEEDFS_S3_ENDPOINT",
        "S3_BUCKET_NAME",
        "ORCIA_S3_BUCKET",
    ):
        assert var not in os.environ

    admin_async_url = f"postgresql+asyncpg://{PG_CREDS}@/postgres?host={topo.pg_sock_dir}"
    dbos_async_url = topo.dbos_system_database_url.replace(
        "postgresql://", "postgresql+asyncpg://", 1
    )
    admin_eng = create_async_engine(admin_async_url)
    app_eng = create_async_engine(topo.async_database_url)
    dbos_eng = create_async_engine(dbos_async_url)
    try:
        async with admin_eng.connect() as conn:
            tpl_rows = (
                await conn.execute(
                    sa.text(
                        "SELECT datname, datistemplate FROM pg_database WHERE datname IN (:t1, :t2)"
                    ),
                    {"t1": topo.template_db, "t2": topo.dbos_template_db},
                )
            ).all()
            tpl_map = {str(r[0]): bool(r[1]) for r in tpl_rows}
            assert tpl_map.get(topo.template_db) is True
            assert tpl_map.get(topo.dbos_template_db) is True

        async with app_eng.connect() as conn:
            app_migs = int(
                (
                    await conn.execute(sa.text("SELECT COUNT(*) FROM dbos.dbos_migrations"))
                ).scalar_one()
            )
            ds_migs = int(
                (
                    await conn.execute(
                        sa.text("SELECT COUNT(*) FROM dbos.dbos_datasource_migrations")
                    )
                ).scalar_one()
            )
            app_wf_rows = int(
                (
                    await conn.execute(sa.text("SELECT COUNT(*) FROM dbos.workflow_status"))
                ).scalar_one()
            )
            assert app_migs > 0
            assert ds_migs > 0
            assert app_wf_rows == 0

        async with dbos_eng.connect() as conn:
            dbos_migs = int(
                (
                    await conn.execute(sa.text("SELECT COUNT(*) FROM dbos.dbos_migrations"))
                ).scalar_one()
            )
            dbos_wf_rows = int(
                (
                    await conn.execute(sa.text("SELECT COUNT(*) FROM dbos.workflow_status"))
                ).scalar_one()
            )
            assert dbos_migs > 0
            assert dbos_wf_rows == 0
    finally:
        await admin_eng.dispose()
        await app_eng.dispose()
        await dbos_eng.dispose()

    app = create_app()
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client,
    ):
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200
        assert getattr(app.state, "redis_client", None) is None
        assert getattr(app.state, "pack_cas_storage", None) is None

    assert topo.redis_started is before_redis
    assert topo.seaweedfs_started is before_s3
