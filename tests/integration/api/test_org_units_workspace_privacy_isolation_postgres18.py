"""Layer 2 PG18 integration tests for `WIP-UX-03d` workspace privacy in `/api/v1/org-units`."""

from __future__ import annotations

from typing import Any, cast
from uuid import UUID

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import REPO_ROOT, SharedIntegrationTopology

from orcia_kernel.ids import new_uuid7


async def _create_and_login(
    client: AsyncClient,
    *,
    admin_hdrs: dict[str, str],
    email: str,
    name: str,
    role: str,
    team_ids: list[str],
) -> tuple[str, dict[str, str]]:
    r_acc = await client.post(
        "/api/v1/settings/iam/accounts",
        headers=admin_hdrs,
        json={
            "account_kind": "HUMAN",
            "display_name": name,
            "email": email,
            "principal_id": email,
            "roles": [role],
            "team_ids": team_ids,
            "status": "ACTIVE",
        },
    )
    assert r_acc.status_code in (200, 201), r_acc.text
    pw = r_acc.json()["temporary_password"]
    r_log = await client.post("/api/v1/auth/login/local", json={"email": email, "password": pw})
    assert r_log.status_code == 200, r_log.text
    return r_log.json()["user_id"], {"Authorization": f"Bearer {r_log.json()['access_token']}"}


@pytest.mark.asyncio
async def test_org_units_hides_private_and_confidential_workspaces_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `GET`/`PATCH` `/api/v1/org-units` cross-user privacy and `409` delete guard."""
    monkeypatch.setenv("ORCIA_ENV_FILE", str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"))
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)

    from orcia_api.main import create_app

    app = create_app()
    assert app.dependency_overrides == {}
    eng = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            r_setup = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin.03d@orcia.test",
                    "display_name": "Admin 03d",
                    "password": "OrciaAdmin03d!2026",  # pragma: allowlist secret
                },
            )
            assert r_setup.status_code in (200, 201), r_setup.text
            admin_hdrs = {"Authorization": f"Bearer {r_setup.json()['access_token']}"}

            r_bu = await client.post(
                "/api/v1/org-units",
                headers=admin_hdrs,
                json={"name": "Division Alpha", "slug": "bu-alpha", "kind": "BU"},
            )
            assert r_bu.status_code == 200, r_bu.text
            bu_id = r_bu.json()["id"]

            r_ta = await client.post(
                "/api/v1/org-units",
                headers=admin_hdrs,
                json={
                    "name": "Team Alpha",
                    "slug": "team-alpha",
                    "kind": "TEAM",
                    "parent_id": bu_id,
                },
            )
            r_tb = await client.post(
                "/api/v1/org-units",
                headers=admin_hdrs,
                json={"name": "Team Beta", "slug": "team-beta", "kind": "TEAM", "parent_id": bu_id},
            )
            r_tc = await client.post(
                "/api/v1/org-units",
                headers=admin_hdrs,
                json={
                    "name": "Team Private Only",
                    "slug": "team-priv-only",
                    "kind": "TEAM",
                    "parent_id": bu_id,
                },
            )
            assert r_ta.status_code == 200 and r_tb.status_code == 200 and r_tc.status_code == 200
            team_a_id, team_b_id, team_c_id = (
                r_ta.json()["id"],
                r_tb.json()["id"],
                r_tc.json()["id"],
            )

            user_a_id, user_a_hdrs = await _create_and_login(
                client,
                admin_hdrs=admin_hdrs,
                email="alice.03d@orcia.test",
                name="Alice",
                role="TEAM_LEAD",
                team_ids=[team_a_id],
            )
            user_b_id, user_b_hdrs = await _create_and_login(
                client,
                admin_hdrs=admin_hdrs,
                email="bob.03d@orcia.test",
                name="Bob",
                role="TEAM_LEAD",
                team_ids=[team_b_id],
            )

            r_std = await client.post(
                "/api/v1/workspaces",
                headers=user_a_hdrs,
                json={
                    "name": "Alpha Shared",
                    "slug": "alpha-shared",
                    "visibility_mode": "STANDARD",
                    "owner_org_unit_id": team_a_id,
                },
            )
            r_conf = await client.post(
                "/api/v1/workspaces",
                headers=user_a_hdrs,
                json={
                    "name": "Alpha Secret Project",
                    "slug": "alpha-secret",
                    "visibility_mode": "CONFIDENTIAL_RESTRICTED",
                    "owner_org_unit_id": team_a_id,
                },
            )
            assert r_std.status_code == 201 and r_conf.status_code == 201

            priv_ws_id = new_uuid7()
            priv_c_ws_id = new_uuid7()
            pset_json = (
                f'{{"ui_visibility_mode":"PRIVATE_USER","is_personal_workspace":true,'
                f'"personal_owner_user_id":"{user_a_id}"}}'
            )
            async with eng.begin() as conn:
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO workspaces
                            (id, slug, name, owner_org_unit_id, visibility_mode, settings_jsonb)
                        VALUES
                            (:pid, 'priv-alice-alpha', 'Alice Personal Alpha',
                             :ta, 'CONFIDENTIAL_RESTRICTED', CAST(:pset AS jsonb)),
                            (:pcid, 'priv-alice-c', 'Alice Personal C',
                             :tc, 'CONFIDENTIAL_RESTRICTED', CAST(:pset AS jsonb))
                        """
                    ),
                    {
                        "pid": priv_ws_id,
                        "pcid": priv_c_ws_id,
                        "ta": UUID(team_a_id),
                        "tc": UUID(team_c_id),
                        "pset": pset_json,
                    },
                )
                # Insert stale membership for Bob on Alice's PRIVATE_USER (proves AD-16 isolation)
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO workspace_memberships
                            (id, workspace_id, user_id, role, access_mode)
                        VALUES (:mid, :wid, :uid, 'CONTRIBUTOR', 'READ_ONLY_OBSERVER')
                        """
                    ),
                    {"mid": new_uuid7(), "wid": priv_ws_id, "uid": UUID(user_b_id)},
                )

            def _team_alpha(resp_json: dict[str, Any]) -> dict[str, Any]:
                org_units = cast(list[dict[str, Any]], resp_json["org_units"])
                return next(u for u in org_units if u["id"] == team_a_id)

            for params in ({}, {"q": "team-alpha"}):
                r_list_a = await client.get("/api/v1/org-units", headers=user_a_hdrs, params=params)
                assert r_list_a.status_code == 200
                ua_team = _team_alpha(r_list_a.json())
                assert ua_team["attached_workspaces_count"] == 3
                assert {w["slug"] for w in ua_team["attached_workspaces"]} == {
                    "alpha-shared",
                    "alpha-secret",
                    "priv-alice-alpha",
                }

                for hdrs in (user_b_hdrs, admin_hdrs):
                    r_list_other = await client.get(
                        "/api/v1/org-units", headers=hdrs, params=params
                    )
                    assert r_list_other.status_code == 200
                    other_team = _team_alpha(r_list_other.json())
                    assert other_team["attached_workspaces_count"] == 1
                    assert [w["slug"] for w in other_team["attached_workspaces"]] == [
                        "alpha-shared"
                    ]
                    assert "alpha-secret" not in r_list_other.text
                    assert "priv-alice-alpha" not in r_list_other.text

            # PATCH response must also hide non-member private/confidential workspaces
            r_patch = await client.patch(
                f"/api/v1/org-units/{team_a_id}",
                headers=admin_hdrs,
                json={"name": "Team Alpha Renamed"},
            )
            assert r_patch.status_code == 200
            assert r_patch.json()["attached_workspaces_count"] == 1
            assert [w["slug"] for w in r_patch.json()["attached_workspaces"]] == ["alpha-shared"]

            # DELETE guard must still reject deleting Team C owning only a hidden PRIVATE_USER
            r_del = await client.delete(f"/api/v1/org-units/{team_c_id}", headers=admin_hdrs)
            assert r_del.status_code == 409
            assert r_del.json()["error_code"] == "ERR_ORG_UNIT_NOT_EMPTY"

            # Unfiltered load_all_nodes_and_workspaces (caller_user_id=None) & delete reassign
            from orcia_core.bootstrap._internal.sql_org_units_queries import (
                load_all_nodes_and_workspaces,
            )

            async with eng.connect() as conn:
                nodes, ws_cnts, _ = await load_all_nodes_and_workspaces(conn)
                assert team_c_id in nodes
                assert ws_cnts[team_c_id] == 1
    finally:
        await eng.dispose()
