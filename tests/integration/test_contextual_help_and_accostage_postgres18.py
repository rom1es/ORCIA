"""Vertical HTTP -> PG18 + Redis integration tests for contextual help and accostage."""

from __future__ import annotations

from pathlib import Path

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._contextual_help_accostage_pg18_helpers import (
    verify_accostage_progression_and_llm_hydration,
    verify_contextual_help_resolution_and_cache,
)
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
async def test_contextual_help_routes_and_accostage_counts_persist_in_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Boot real `create_app()` via lifespan without overrides and verify PG18 help + accostage."""
    pg_url = isolated_worker_pg18_env.async_database_url
    redis_url = isolated_worker_pg18_env.redis_url
    monkeypatch.setenv("DATABASE_URL", pg_url)
    monkeypatch.setenv("REDIS_URL", redis_url)
    monkeypatch.setenv("ORCIA_ENV_FILE", str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"))
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-help-accostage-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-help-accostage-vault-key-0001")
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")

    from orcia_api.main import create_app

    engine = create_async_engine(pg_url)
    try:
        app = create_app()
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            # 1. Day-0 Accostage status before any user exists
            r_day0 = await client.get("/api/v1/bootstrap/accostage-status")
            assert r_day0.status_code == 200, r_day0.text
            day0_json = r_day0.json()
            assert day0_json["completed_count"] == 0
            assert day0_json["total_count"] == 6
            assert day0_json["badge_label"] == "Accostage 0/6"
            assert day0_json["completed_milestone_keys"] == []
            assert day0_json["first_admin_initialized"] is False
            assert day0_json["admin_created"] is False
            assert day0_json["users_count"] == 0
            assert day0_json["org_units_count"] == 0
            assert day0_json["workspaces_count"] == 0

            # 2. Create first admin -> verify PG18 users & accostage-status
            r_first = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin.help@orcia.test",
                    "display_name": "Admin Help",
                    "password": "OrciaAdmin!2026",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert r_first.status_code == 200, r_first.text
            admin_token = r_first.json()["access_token"]
            auth_headers = {"Authorization": f"Bearer {admin_token}"}

            r_post_admin = await client.get("/api/v1/bootstrap/accostage-status")
            assert r_post_admin.status_code == 200, r_post_admin.text
            post_admin_json = r_post_admin.json()
            assert post_admin_json["completed_count"] == 1
            assert post_admin_json["badge_label"] == "Accostage 1/6"
            assert post_admin_json["completed_milestone_keys"] == ["first-admin"]
            assert post_admin_json["first_admin_initialized"] is True
            assert post_admin_json["admin_created"] is True
            assert post_admin_json["users_count"] == 1
            assert post_admin_json["org_units_count"] == 0
            assert post_admin_json["workspaces_count"] == 0

            # 3. Create BU + Team -> verify org_units_count matches PG18
            r_bu = await client.post(
                "/api/v1/org-units",
                headers=auth_headers,
                json={"name": "Direction Produit", "slug": "bu-produit", "kind": "BU"},
            )
            assert r_bu.status_code == 200, r_bu.text
            bu_id = r_bu.json()["id"]

            r_team = await client.post(
                "/api/v1/org-units",
                headers=auth_headers,
                json={
                    "name": "Équipe Socle",
                    "slug": "team-socle",
                    "kind": "TEAM",
                    "parent_id": bu_id,
                },
            )
            assert r_team.status_code == 200, r_team.text
            team_id = r_team.json()["id"]

            # 4. Create Workspace -> verify workspaces_count matches PG18
            r_ws = await client.post(
                "/api/v1/workspaces",
                headers=auth_headers,
                json={
                    "name": "Espace Socle",
                    "slug": "espace-socle",
                    "owner_org_unit_id": team_id,
                    "visibility_mode": "STANDARD",
                },
            )
            assert r_ws.status_code in (200, 201), r_ws.text

            r_final = await client.get("/api/v1/bootstrap/accostage-status")
            assert r_final.status_code == 200, r_final.text
            final_json = r_final.json()

            async with engine.connect() as conn:
                counts_row = (
                    await conn.execute(
                        sa.text(
                            "SELECT "
                            "(SELECT COUNT(*)::int FROM users WHERE is_active = TRUE) "
                            "AS users_count, "
                            "(SELECT COUNT(*)::int FROM org_units "
                            "WHERE unit_type <> 'ENTERPRISE') AS org_units_count, "
                            "(SELECT COUNT(*)::int FROM workspaces "
                            "WHERE COALESCE(settings_jsonb->>'ui_visibility_mode', 'STANDARD') "
                            "<> 'PRIVATE_USER' "
                            "AND COALESCE(settings_jsonb->>'is_personal_workspace', 'false') "
                            "<> 'true' "
                            "AND settings_jsonb->>'personal_owner_user_id' IS NULL) "
                            "AS workspaces_count"
                        )
                    )
                ).first()
            assert counts_row is not None
            assert final_json["users_count"] == int(counts_row[0]) == 1
            assert final_json["org_units_count"] == int(counts_row[1]) == 2
            assert final_json["workspaces_count"] == int(counts_row[2]) == 1
            assert final_json["admin_created"] is True
            assert final_json["completed_count"] == 3
            assert final_json["badge_label"] == "Accostage 3/6"

            await verify_accostage_progression_and_llm_hydration(engine, create_app, auth_headers)
            await verify_contextual_help_resolution_and_cache(client, engine, auth_headers)
    finally:
        await engine.dispose()
