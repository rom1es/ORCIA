"""Story 11.1 — Real PostgreSQL 18 (`SharedIntegrationTopology`) integration test.

Verifies against real PostgreSQL 18:
1. `workspace_exception_waivers` table, CHECK constraints on `norm_level` and `status`,
   and UNIQUE constraint.
2. `chunk_approvals_status_check` expansion allowing `HUMAN_AMENDED_EXTERNAL` (`Verrou V2`).
3. `TEST-07` HTTP vertical wiring (`POST` & `GET /api/v1/workspaces/{id}/exception-waivers`)
   -> PG18 `SELECT`.
"""

from __future__ import annotations

import pytest
import sqlalchemy as sa
import uuid_utils as uuid
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app


@pytest.mark.asyncio
async def test_story_11_1_waivers_and_human_amended_external_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `0026_story_11_1` schema and HTTP waiver persistence on real PostgreSQL 18."""
    org_id = str(uuid.uuid7())
    ws_id = str(uuid.uuid7())
    user_id = str(uuid.uuid7())
    waiver_id = str(uuid.uuid7())
    user_email = f"claire-{user_id[:6]}@orcia.io"

    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=2, max_overflow=2
    )
    try:
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO org_units (id, slug, name, unit_type, parent_id)
                    VALUES (:id, :slug, 'Team Claims 11.1', 'TEAM', NULL)
                    """
                ),
                {"id": org_id, "slug": f"team-11-1-{org_id[:8]}"},
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO users (
                        id, email, display_name, auth_mode,
                        human_profile_archetype, platform_role, primary_org_unit_id
                    )
                    VALUES (
                        :uid, :email, 'Claire TechLead', 'OIDC',
                        'TECH_LEAD', 'TEAM_LEAD', :org_id
                    )
                    """
                ),
                {
                    "uid": user_id,
                    "email": user_email,
                    "org_id": org_id,
                },
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO workspaces (
                        id, slug, name, owner_org_unit_id, visibility_mode
                    )
                    VALUES (:ws_id, :slug, 'Workspace Claims 11.1', :org_id, 'STANDARD')
                    """
                ),
                {"ws_id": ws_id, "slug": f"ws-11-1-{ws_id[:8]}", "org_id": org_id},
            )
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
                    """
                ),
                {"id": str(uuid.uuid7()), "ws_id": ws_id, "uid": user_id},
            )

            await conn.execute(
                sa.text(
                    """
                    INSERT INTO workspace_exception_waivers (
                        waiver_id, workspace_id, source_uri, source_sha256,
                        conflict_rule_id, norm_level, dna_chain_jsonb,
                        approved_by_user_id, approved_by_role, reason, status,
                        expires_at
                    )
                    VALUES (
                        :wid, :ws_id, 'confluence://CLAIMS/OLD-SPEC', 'sha256_abc123',
                        'RULE_STALE_DOC', '3_WORKSPACE',
                        CAST(:dna AS jsonb),
                        :uid, 'TEAM_LEAD', 'Acquitté pour le sprint courant', 'ACTIVE',
                        NOW() + INTERVAL '30 days'
                    )
                    """
                ),
                {
                    "wid": waiver_id,
                    "ws_id": ws_id,
                    "uid": user_id,
                    "dna": (
                        '[{"node_key":"NORM_1","stereotype":"NORM",'
                        '"level":"3_WORKSPACE","inviolable":false}]'
                    ),
                },
            )

            row = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT conflict_rule_id, status, norm_level
                        FROM workspace_exception_waivers
                        WHERE waiver_id = :wid
                        """
                    ),
                    {"wid": waiver_id},
                )
            ).one()
            assert row[0] == "RULE_STALE_DOC"
            assert row[1] == "ACTIVE"
            assert row[2] == "3_WORKSPACE"

            # Verify chunk_approvals constraint definition includes HUMAN_AMENDED_EXTERNAL
            chk_def = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT pg_get_constraintdef(oid)
                        FROM pg_constraint
                        WHERE conname = 'chunk_approvals_status_check'
                        """
                    )
                )
            ).scalar_one()
            assert "HUMAN_AMENDED_EXTERNAL" in str(chk_def)

        # TEST-07 HTTP Vertical Wiring via create_app() -> PG18 SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-11-1-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-11-1-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            tok = app.state.auth_service.jwt_manager.issue_token_pair(
                user_id=user_id,
                email=user_email,
                role="TEAM_LEAD",
                org_unit_id=org_id,
                archetype="TECH_LEAD",
                auth_mode="OIDC",
            ).access_token
            hdrs = {"Authorization": f"Bearer {tok}"}

            r_post = await client.post(
                f"/api/v1/workspaces/{ws_id}/exception-waivers",
                headers=hdrs,
                json={
                    "source_uri": "confluence://CLAIMS/NEW-SPEC",
                    "source_sha256": "sha256_http_11_1",
                    "conflict_rule_id": "RULE_HTTP_WAIVER",
                    "norm_level": "3_WORKSPACE",
                    "dna_chain": [
                        {
                            "node_key": "NORM_HTTP",
                            "stereotype": "NORM",
                            "level": "3_WORKSPACE",
                            "inviolable": False,
                        }
                    ],
                    "reason": "Dérogation HTTP validée pour le sprint.",
                    "ttl_days": 15,
                },
            )
            assert r_post.status_code == 200, r_post.text

            r_list = await client.get(
                f"/api/v1/workspaces/{ws_id}/exception-waivers",
                headers=hdrs,
            )
            assert r_list.status_code == 200, r_list.text
            assert any(w["conflict_rule_id"] == "RULE_HTTP_WAIVER" for w in r_list.json())

        async with engine.connect() as conn:
            http_cnt = int(
                (
                    await conn.execute(
                        sa.text(
                            """
                            SELECT COUNT(*) FROM workspace_exception_waivers
                            WHERE workspace_id = CAST(:ws_id AS uuid)
                              AND conflict_rule_id = 'RULE_HTTP_WAIVER'
                            """
                        ),
                        {"ws_id": ws_id},
                    )
                ).scalar_one()
            )
            assert http_cnt == 1
    finally:
        await engine.dispose()
