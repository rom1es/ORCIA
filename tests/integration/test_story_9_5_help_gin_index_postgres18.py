"""Story 9.5 — Real PostgreSQL 18 (`SharedIntegrationTopology`) test for `idx_catalog_help_routes`.

Validates:
- Alembic migration `0023_story_9_5` (`downgrade` -> `upgrade`) on real PG 18.
- Partial GIN index `idx_catalog_help_routes` on `(metadata_jsonb->'bound_routes')`.
- Idempotent upsert via `HELP_ARTICLES_CATALOG_UPSERT_SPEC` (`bootstrap/seeder.py`).
- `TEST-07` HTTP vertical wiring (`POST /api/v1/help/publish` + `GET /api/v1/help/resolve`)
  -> PG18 `SELECT`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app
from orcia_core.bootstrap.seeder import (
    HELP_ARTICLES_CATALOG_UPSERT_SPEC,
    ORG_UNITS_UPSERT_SPEC,
    build_postgres_upsert_sql,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
async def test_story_9_5_alembic_0023_gin_index_and_help_article_upsert_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify migration 0023 downgrade/upgrade, GIN index query, and HTTP help resolve on PG18."""
    alembic_cfg = Config()
    alembic_cfg.set_main_option("script_location", str(REPO_ROOT / "infra" / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", isolated_worker_pg18_env.sync_database_url)

    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=4, max_overflow=4
    )
    try:
        async with engine.begin() as conn:

            def _run_downgrade_and_upgrade(sync_conn: sa.Connection) -> None:
                alembic_cfg.attributes["connection"] = sync_conn
                command.downgrade(alembic_cfg, "0022_epic_8")
                command.upgrade(alembic_cfg, "head")

            await conn.run_sync(_run_downgrade_and_upgrade)

        async with engine.begin() as conn:
            org_sql = build_postgres_upsert_sql(ORG_UNITS_UPSERT_SPEC)
            await conn.execute(
                sa.text(org_sql),
                {
                    "id": "0192c4e0-0000-7000-8000-000000000001",
                    "slug": "orcia-root-org",
                    "name": "ORCIA Root Org",
                    "unit_type": "ENTERPRISE",
                    "parent_id": None,
                },
            )

            help_sql = build_postgres_upsert_sql(HELP_ARTICLES_CATALOG_UPSERT_SPEC)
            await conn.execute(
                sa.text(help_sql),
                {
                    "id": "0192c4e0-0000-7000-8000-000000000950",
                    "resource_id": "help-pack-sdlc-spaces-sources-fr",
                    "uri": "orcia://packs/orcia-pack-sdlc/help/spaces-sources/fr",
                    "title": "Sources SDLC de l'Espace",
                    "description": "Fiche d'aide contextuelle",
                    "resource_type": "template",
                    "source_format": "ORCIA",
                    "version": "1.1.0",
                    "sha256": "a" * 64,
                    "cas_key": f"cas/{'a' * 64}",
                    "visibility_scope": "PUBLISHED_ORG",
                    "owner_org_unit_id": "0192c4e0-0000-7000-8000-000000000001",
                    "owner_workspace_id": None,
                    "item_type": "HELP_ARTICLE",
                    "metadata_jsonb": json.dumps(
                        {
                            "bound_routes": ["/mes-espaces/$id/sources", "/spaces"],
                            "pack_name": "orcia-pack-sdlc",
                            "lang": "fr",
                            "layer": "PACK",
                        }
                    ),
                },
            )

            # Query using the partial GIN index expression
            res = await conn.execute(
                sa.text(
                    """
                    SELECT resource_id, item_type
                    FROM catalog_items
                    WHERE item_type = 'HELP_ARTICLE'
                      AND (metadata_jsonb->'bound_routes') @>
                          '["/mes-espaces/$id/sources"]'::jsonb
                    """
                )
            )
            row = res.fetchone()
            assert row is not None
            assert row[0] == "help-pack-sdlc-spaces-sources-fr"
            assert row[1] == "HELP_ARTICLE"

            # Verify index `idx_catalog_help_routes` exists in pg_indexes
            idx_res = await conn.execute(
                sa.text(
                    """
                    SELECT indexname
                    FROM pg_indexes
                    WHERE tablename = 'catalog_items'
                      AND indexname = 'idx_catalog_help_routes'
                    """
                )
            )
            assert idx_res.scalar_one() == "idx_catalog_help_routes"

        # TEST-07 HTTP Vertical Wiring via create_app() -> PG18 SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-9-5-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-9-5-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            r_boot = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "help-admin@orcia.io",
                    "display_name": "Help Admin",
                    "password": "OrciaAdmin!2026Strong",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert r_boot.status_code == 200, r_boot.text
            hdrs = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

            r_pub = await client.post(
                "/api/v1/help/publish",
                headers=hdrs,
                json={
                    "resource_id": "help-pack-sdlc-spaces-sources-fr",
                    "new_version": "1.2.0",
                    "new_title": "Sources SDLC v1.2",
                    "new_summary_what_for": "Guide de synchronisation des sources.",
                    "new_markdown_body": "# Sources SDLC\n\nSynchronisez vos dépôts.",
                    "layer": "PACK",
                },
            )
            assert r_pub.status_code == 200, r_pub.text
            assert r_pub.json()["version"] == "1.2.0"

            r_res = await client.get(
                "/api/v1/help/resolve",
                headers=hdrs,
                params={
                    "route": "/mes-espaces/$id/sources",
                    "pack": "orcia-pack-sdlc",
                    "lang": "fr",
                },
            )
            assert r_res.status_code == 200, r_res.text
            assert (
                r_res.json()["active_article"]["resource_id"]
                == "help-pack-sdlc-spaces-sources-fr"
            )

        async with engine.connect() as conn:
            ver_cnt = int(
                (
                    await conn.execute(
                        sa.text(
                            "SELECT COUNT(*) FROM catalog_items "
                            "WHERE resource_id = 'help-pack-sdlc-spaces-sources-fr' "
                            "AND version = '1.2.0'"
                        )
                    )
                ).scalar_one()
            )
            assert ver_cnt >= 1
    finally:
        await engine.dispose()
