"""Layer 2 PG18 integration test for Story 33.1 non-enumerable Space guard (`--no-cov`)."""

from __future__ import annotations

import json

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.integration._workspace_pack_slots_fixture import REPO_ROOT
from uuid_utils import uuid7


@pytest.mark.story("33.1")
@pytest.mark.asyncio
async def test_story_33_1_space_pack_guard_non_enumerable_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify non-enumerable 404 (PRIVATE_USER/CONFIDENTIAL/missing) vs 403 (STANDARD) vs 200."""
    pg18_url = isolated_worker_pg18_env.async_database_url
    monkeypatch.setenv("ORCIA_ENV_FILE", str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"))

    org_own, org_other = str(uuid7()), str(uuid7())
    caller_id, owner_id = str(uuid7()), str(uuid7())
    ws_allowed, ws_std, ws_priv, ws_conf = str(uuid7()), str(uuid7()), str(uuid7()), str(uuid7())

    eng = create_async_engine(pg18_url)
    try:
        async with eng.begin() as conn:
            for oid, slug, name in (
                (org_own, "org-331-own", "Own Team"),
                (org_other, "org-331-other", "Other Team"),
            ):
                await conn.execute(
                    sa.text(
                        "INSERT INTO org_units (id, slug, name, unit_type) "
                        "VALUES (CAST(:id AS uuid), :slug, :name, 'ENTERPRISE')"
                    ),
                    {"id": oid, "slug": slug, "name": name},
                )
            for uid, oid, email in (
                (caller_id, org_own, "caller331@orcia.test"),
                (owner_id, org_other, "owner331@orcia.test"),
            ):
                await conn.execute(
                    sa.text(
                        "INSERT INTO users (id, email, display_name, auth_mode, "
                        "human_profile_archetype, platform_role, primary_org_unit_id) "
                        "VALUES (CAST(:id AS uuid), :email, 'User 33.1', 'LOCAL', "
                        "'ARCHITECT', 'CONTRIBUTOR', CAST(:org AS uuid))"
                    ),
                    {"id": uid, "org": oid, "email": email},
                )
            for wid, oid, slug, vis, settings in (
                (ws_allowed, org_own, "ws-331-allowed", "STANDARD", {}),
                (ws_std, org_other, "ws-331-std", "STANDARD", {}),
                (
                    ws_priv,
                    org_other,
                    "ws-331-priv",
                    "STANDARD",
                    {"ui_visibility_mode": "PRIVATE_USER", "personal_owner_user_id": owner_id},
                ),
                (ws_conf, org_other, "ws-331-conf", "CONFIDENTIAL_RESTRICTED", {}),
            ):
                await conn.execute(
                    sa.text(
                        "INSERT INTO workspaces (id, slug, name, owner_org_unit_id, "
                        "visibility_mode, settings_jsonb) VALUES (CAST(:id AS uuid), :slug, "
                        ":slug, CAST(:org AS uuid), :vis, CAST(:settings AS jsonb))"
                    ),
                    {
                        "id": wid,
                        "slug": slug,
                        "org": oid,
                        "vis": vis,
                        "settings": json.dumps(settings),
                    },
                )
            await conn.execute(
                sa.text(
                    "INSERT INTO workspace_memberships "
                    "(id, workspace_id, user_id, role, access_mode) "
                    "VALUES (CAST(:mid AS uuid), CAST(:ws AS uuid), CAST(:uid AS uuid), "
                    "'CONTRIBUTOR', 'CONTRIBUTOR_ACTION_REQUIRED')"
                ),
                {"mid": str(uuid7()), "ws": ws_allowed, "uid": caller_id},
            )
    finally:
        await eng.dispose()

    from orcia_api.main import create_app

    app = create_app()
    assert app.dependency_overrides == {}
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        token_pair = app.state.auth_service.jwt_manager.issue_token_pair(
            user_id=caller_id,
            email="caller331@orcia.test",
            role="CONTRIBUTOR",
            org_unit_id=org_own,
            archetype="ARCHITECT",
            auth_mode="LOCAL",
        )
        client.headers["Authorization"] = f"Bearer {token_pair.access_token}"

        res_ok = await client.get(f"/api/v1/workspaces/{ws_allowed}/packs")
        assert res_ok.status_code == 200, res_ok.text

        res_std = await client.get(f"/api/v1/workspaces/{ws_std}/packs")
        assert res_std.status_code == 403, res_std.text
        assert res_std.json()["error_code"] == "ERR_SCOPE_ACCESS_DENIED"

        for hidden_ws in (ws_priv, ws_conf, str(uuid7())):
            res_hidden = await client.get(f"/api/v1/workspaces/{hidden_ws}/packs")
            assert res_hidden.status_code == 404, res_hidden.text
            assert res_hidden.json()["error_code"] == "ERR_RESOURCE_NOT_FOUND"
