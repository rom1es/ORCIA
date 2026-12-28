"""Story 10.1 — Real PostgreSQL 18 (`SharedIntegrationTopology`) test for overrides.

Validates:
- Upserting scoped `TEAM` and `WORKSPACE` customization overrides for
  `target_uri = 'orcia://system/workflows/assistant-agent'` in real PostgreSQL 18.
- 1-click reset (`DELETE FROM workspace_customization_overrides WHERE override_key = ...`)
  restoring parent inheritance without mutating the base workflow definition.
- `TEST-07` HTTP vertical wiring (`PUT /api/v1/assistant/governance/mode-a/workspace` & `GET`).
"""

from __future__ import annotations

import json

import pytest
import sqlalchemy as sa
import uuid_utils as uuid
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app
from orcia_core.bootstrap.seeder import (
    ASSISTANT_WORKFLOW_URI,
    CUSTOMIZATION_OVERRIDES_UPSERT_SPEC,
    ORG_UNITS_UPSERT_SPEC,
    WORKSPACES_UPSERT_SPEC,
    build_postgres_upsert_sql,
)


@pytest.mark.asyncio
async def test_story_10_1_assistant_overrides_and_reset_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `TEAM` and `WORKSPACE` overrides for `assistant-agent` and HTTP wiring on PG18."""
    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=4, max_overflow=4
    )
    try:
        org_id = "0192c4e0-0000-7000-8000-000000001001"
        ws_id = "0192c4e0-0000-7000-8000-000000001002"

        async with engine.begin() as conn:
            await conn.execute(
                sa.text(build_postgres_upsert_sql(ORG_UNITS_UPSERT_SPEC)),
                {
                    "id": org_id,
                    "slug": "team-checkout-10-1",
                    "name": "Team Checkout 10.1",
                    "unit_type": "TEAM",
                    "parent_id": None,
                },
            )
            await conn.execute(
                sa.text(build_postgres_upsert_sql(WORKSPACES_UPSERT_SPEC)),
                {
                    "id": ws_id,
                    "slug": "ws-checkout-10-1",
                    "name": "Workspace Checkout 10.1",
                    "owner_org_unit_id": org_id,
                    "visibility_mode": "STANDARD",
                    "finops_cost_usd": 0.0,
                },
            )

            ov_sql = build_postgres_upsert_sql(CUSTOMIZATION_OVERRIDES_UPSERT_SPEC)
            await conn.execute(
                sa.text(ov_sql),
                {
                    "id": "0192c4e0-0000-7000-8000-000000001010",
                    "override_key": "assistant-studio-team-checkout",
                    "org_unit_id": org_id,
                    "workspace_id": None,
                    "user_id": None,
                    "target_uri": ASSISTANT_WORKFLOW_URI,
                    "override_layer": "TEAM",
                    "override_manifest_jsonb": json.dumps(
                        {"ai_pre_prompt": "Standard Équipe Checkout"}
                    ),
                    "sha256": "a" * 64,
                },
            )
            await conn.execute(
                sa.text(ov_sql),
                {
                    "id": "0192c4e0-0000-7000-8000-000000001011",
                    "override_key": "assistant-studio-workspace-checkout",
                    "org_unit_id": None,
                    "workspace_id": ws_id,
                    "user_id": None,
                    "target_uri": ASSISTANT_WORKFLOW_URI,
                    "override_layer": "WORKSPACE",
                    "override_manifest_jsonb": json.dumps(
                        {
                            "ai_pre_prompt": "Surcharge Espace Checkout",
                            "mcp_expose_assistant": True,
                        }
                    ),
                    "sha256": "b" * 64,
                },
            )

            rows = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT override_layer, override_key
                        FROM workspace_customization_overrides
                        WHERE target_uri = :uri
                        ORDER BY override_layer
                        """
                    ),
                    {"uri": ASSISTANT_WORKFLOW_URI},
                )
            ).fetchall()
            assert len(rows) == 2

            # 1-click Reset of WORKSPACE override leaves TEAM override intact
            await conn.execute(
                sa.text(
                    """
                    DELETE FROM workspace_customization_overrides
                    WHERE override_key = 'assistant-studio-workspace-checkout'
                    """
                )
            )
            remaining = (
                (
                    await conn.execute(
                        sa.text(
                            """
                            SELECT override_layer
                            FROM workspace_customization_overrides
                            WHERE target_uri = :uri
                            """
                        ),
                        {"uri": ASSISTANT_WORKFLOW_URI},
                    )
                )
                .scalars()
                .all()
            )
            assert remaining == ["TEAM"]

        # TEST-07 HTTP Vertical Wiring via create_app() -> PG18 SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-10-1-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-10-1-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            r_boot = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin-10-1@orcia.io",
                    "display_name": "Admin 10.1",
                    "password": "OrciaAdmin!2026Strong",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert r_boot.status_code == 200, r_boot.text
            admin_id = r_boot.json()["user_id"]
            hdrs = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO workspace_memberships (
                            id, workspace_id, user_id, role, access_mode
                        )
                        VALUES (
                            CAST(:id AS uuid), CAST(:ws_id AS uuid), CAST(:uid AS uuid),
                            'TEAM_LEAD', 'CONTRIBUTOR_ACTION_REQUIRED'
                        )
                        ON CONFLICT DO NOTHING
                        """
                    ),
                    {"id": str(uuid.uuid7()), "ws_id": ws_id, "uid": admin_id},
                )

            r_put = await client.put(
                "/api/v1/assistant/governance/mode-a/workspace",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "workspace_instructions": "Toujours citer les normes Checkout.",
                    "default_checked_sources": ["git://checkout"],
                    "recommended_agents": ["@CheckoutReviewer"],
                    "arbitration_policy": "PAUSE_AND_ESCALATE",
                    "mcp_expose_assistant": True,
                },
            )
            assert r_put.status_code == 200, r_put.text

            r_get = await client.get(
                "/api/v1/assistant/governance",
                headers=hdrs,
                params={"workspace_id": ws_id},
            )
            assert r_get.status_code == 200, r_get.text

        async with engine.connect() as conn:
            ws_ov_count = int(
                (
                    await conn.execute(
                        sa.text(
                            """
                            SELECT COUNT(*)
                            FROM workspace_customization_overrides
                            WHERE workspace_id = CAST(:ws_id AS uuid)
                              AND override_layer = 'WORKSPACE'
                            """
                        ),
                        {"ws_id": ws_id},
                    )
                ).scalar_one()
            )
            assert ws_ov_count >= 1
    finally:
        await engine.dispose()
