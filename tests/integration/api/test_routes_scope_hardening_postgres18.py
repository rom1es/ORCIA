"""PG18 integration tests for DB-backed run/workspace confinement (`ACTION_ITEM-32.1`)."""

from __future__ import annotations

import json

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from uuid_utils import uuid7

from orcia_api.main import create_app
from orcia_core.permissions.webhook_security import compute_webhook_hmac_sha256


async def _seed_pg18_isolation_topology(db_url: str) -> dict[str, str]:
    ou_a, ou_b = str(uuid7()), str(uuid7())
    ws_a, ws_b = str(uuid7()), str(uuid7())
    u_a, u_b = str(uuid7()), str(uuid7())
    ds_b, conn_b = str(uuid7()), str(uuid7())
    engine = create_async_engine(db_url, poolclass=NullPool)
    try:
        async with engine.begin() as conn:
            for oid, slug in ((ou_a, f"ou-a-{ou_a[:8]}"), (ou_b, f"ou-b-{ou_b[:8]}")):
                await conn.execute(
                    sa.text(
                        "INSERT INTO org_units (id, slug, name, unit_type) "
                        "VALUES (CAST(:id AS uuid), :slug, :name, 'TEAM')"
                    ),
                    {"id": oid, "slug": slug, "name": slug},
                )
            for uid, email, oid, role in (
                (u_a, f"ua.{u_a[:8]}@orcia.test", ou_a, "CONTRIBUTOR"),
                (u_b, f"ub.{u_b[:8]}@orcia.test", ou_b, "CONTRIBUTOR"),
            ):
                await conn.execute(
                    sa.text(
                        "INSERT INTO users (id, email, display_name, auth_mode, "
                        "human_profile_archetype, platform_role, primary_org_unit_id) "
                        "VALUES (CAST(:id AS uuid), :email, :email, 'LOCAL', "
                        "'ARCHITECT', :role, CAST(:oid AS uuid))"
                    ),
                    {"id": uid, "email": email, "oid": oid, "role": role},
                )
            for wid, slug, oid, vis in (
                (ws_a, f"ws-a-{ws_a[:8]}", ou_a, "STANDARD"),
                (ws_b, f"ws-b-{ws_b[:8]}", ou_b, "CONFIDENTIAL_RESTRICTED"),
            ):
                await conn.execute(
                    sa.text(
                        "INSERT INTO workspaces "
                        "(id, slug, name, owner_org_unit_id, visibility_mode) "
                        "VALUES (CAST(:id AS uuid), :slug, :slug, CAST(:oid AS uuid), :vis)"
                    ),
                    {"id": wid, "slug": slug, "oid": oid, "vis": vis},
                )
            for wid, uid in ((ws_a, u_a), (ws_b, u_b)):
                await conn.execute(
                    sa.text(
                        "INSERT INTO workspace_memberships "
                        "(id, workspace_id, user_id, role, access_mode) "
                        "VALUES (CAST(:id AS uuid), CAST(:wid AS uuid), CAST(:uid AS uuid), "
                        "'CONTRIBUTOR', 'CONTRIBUTOR_ACTION_REQUIRED')"
                    ),
                    {"id": str(uuid7()), "wid": wid, "uid": uid},
                )
            await conn.execute(
                sa.text(
                    "INSERT INTO enterprise_connectors "
                    "(id, connector_kind, name, base_url, auth_mode, enabled) "
                    "VALUES (CAST(:id AS uuid), 'GITLAB', 'GitLab B', "
                    "'https://gitlab.internal', 'PERSONAL_ACCESS_TOKEN', true)"
                ),
                {"id": conn_b},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO workspace_datasources "
                    "(id, workspace_id, alias, scheme, uri, role, connector_id, "
                    "source_nature, sync_mode, target_ref, freshness_status) "
                    "VALUES (CAST(:id AS uuid), CAST(:wid AS uuid), 'src-b', 'git', "
                    "'git://git.internal/b.git', 'DOCUMENT', CAST(:cid AS uuid), "
                    "'SOURCE_CODE', 'WEBHOOK_PUSH', 'main', 'PENDING_INITIAL_SYNC')"
                ),
                {"id": ds_b, "wid": ws_b, "cid": conn_b},
            )
    finally:
        await engine.dispose()
    return {
        "ou_a": ou_a,
        "ou_b": ou_b,
        "ws_a": ws_a,
        "ws_b": ws_b,
        "u_a": u_a,
        "u_b": u_b,
        "email_a": f"ua.{u_a[:8]}@orcia.test",
        "email_b": f"ub.{u_b[:8]}@orcia.test",
        "ds_b": ds_b,
    }


@pytest.mark.asyncio
async def test_pg18_run_id_and_workspace_scope_isolation(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify real PG18 `run_id -> workspace_id` derivation, 401/403 isolation, and HMAC."""
    ids = await _seed_pg18_isolation_topology(isolated_worker_pg18_env.async_database_url)
    wh_secret = "pg18-32-1-webhook-secret"  # pragma: allowlist secret
    from orcia_core.config import generate_strong_secret

    monkeypatch.setenv("ORCIA_ENV", "e2e")
    monkeypatch.setenv("REDIS_URL", isolated_worker_pg18_env.redis_url)
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", generate_strong_secret(32))
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", generate_strong_secret(32))
    monkeypatch.setenv("ORCIA_DEFAULT_WEBHOOK_SECRET", wh_secret)
    monkeypatch.setenv("ORCIA_JIRA_WEBHOOK_SECRET", wh_secret)

    app = create_app()
    assert app.dependency_overrides == {}

    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        tok_a = app.state.auth_service.jwt_manager.issue_token_pair(
            user_id=ids["u_a"],
            email=ids["email_a"],
            role="CONTRIBUTOR",
            org_unit_id=ids["ou_a"],
            archetype="ARCHITECT",
            auth_mode="LOCAL",
        ).access_token
        tok_b = app.state.auth_service.jwt_manager.issue_token_pair(
            user_id=ids["u_b"],
            email=ids["email_b"],
            role="CONTRIBUTOR",
            org_unit_id=ids["ou_b"],
            archetype="ARCHITECT",
            auth_mode="LOCAL",
        ).access_token
        h_a = {"Authorization": f"Bearer {tok_a}"}
        h_b = {"Authorization": f"Bearer {tok_b}"}

        # Create real persisted workflow run in ws_b via HTTP -> PG18
        r_inst = await client.post(
            "/api/v1/orchestration/runs/instantiate",
            headers=h_b,
            json={
                "workflow_uri": "orcia://workflows/claims-engineering-delivery",
                "workspace_id": ids["ws_b"],
            },
        )
        assert r_inst.status_code == 200, r_inst.text
        run_b = r_inst.json()["run"]["id"]

        # Unauthenticated requests -> 401
        assert (
            await client.get(f"/api/v1/orchestration/runs/{run_b}/blackboard")
        ).status_code == 401
        assert (await client.get("/api/v1/help/resolve")).status_code == 401

        # Cross-tenant IDOR via DB-backed run_id -> workspace_id (u_a on ws_b run) -> 403
        assert (
            await client.get(f"/api/v1/orchestration/runs/{run_b}/blackboard", headers=h_a)
        ).status_code == 403
        assert (
            await client.post(
                "/api/v1/orchestration/runs/steps/hydrate",
                headers=h_a,
                json={"run_id": run_b, "step_key": "frame-architecture-intent"},
            )
        ).status_code == 403
        assert (
            await client.post(
                f"/api/v1/orchestration/runs/{run_b}/steps/delegate-remediation-subworkflow/challenge/preview",
                headers=h_a,
                json={
                    "target_upstream_step_key": "frame-architecture-intent",
                    "challenge_reason": "PG18 cross-tenant challenge attempt.",
                },
            )
        ).status_code == 403
        assert (
            await client.get(f"/api/v1/gates/evaluations?run_id={run_b}", headers=h_a)
        ).status_code == 403

        # Observer header rejection on mutating route -> 403 ERR_OBSERVER_MODE_READ_ONLY
        r_obs = await client.post(
            "/api/v1/orchestration/runs/steps/hydrate",
            headers={**h_b, "X-Orcia-Access-Mode": "READ_ONLY_OBSERVER"},
            json={"run_id": run_b, "step_key": "frame-architecture-intent"},
        )
        assert r_obs.status_code == 403
        assert r_obs.json()["error_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

        # Authorized user_b succeeds on ws_b run_id -> 200
        assert (
            await client.get(f"/api/v1/orchestration/runs/{run_b}/blackboard", headers=h_b)
        ).status_code == 200
        assert (
            await client.post(
                "/api/v1/orchestration/runs/steps/hydrate",
                headers=h_b,
                json={"run_id": run_b, "step_key": "frame-architecture-intent"},
            )
        ).status_code == 200
        assert (await client.get("/api/v1/help/resolve", headers=h_a)).status_code == 200

        # Datasource webhook: zero 404 oracle on unknown UUID -> 401; valid HMAC on ds_b -> 200
        ds_body = json.dumps(
            {"delivery_key": "pg18-k1", "remote_fingerprint_sha256": "b" * 64}
        ).encode()
        assert (
            await client.post(
                f"/api/v1/webhooks/datasources/{uuid7()}",
                content=ds_body,
                headers={
                    "Content-Type": "application/json",
                    "X-Orcia-Webhook-Signature": compute_webhook_hmac_sha256(ds_body, wh_secret),
                },
            )
        ).status_code == 401
        r_ds_ok = await client.post(
            f"/api/v1/webhooks/datasources/{ids['ds_b']}",
            content=ds_body,
            headers={
                "Content-Type": "application/json",
                "X-Orcia-Webhook-Signature": compute_webhook_hmac_sha256(ds_body, wh_secret),
            },
        )
        assert r_ds_ok.status_code == 200, r_ds_ok.text

        # Jira webhook: cross-workspace run_id -> 403; matching ws_b + run_b -> 200
        bad_j = json.dumps(
            {
                "webhook_event": "jira:issue_updated",
                "issue_key": "PAY-1",
                "new_status": "Done",
                "workspace_id": ids["ws_a"],
                "run_id": run_b,
                "step_execution_id": str(uuid7()),
            }
        ).encode()
        assert (
            await client.post(
                "/api/v1/webhooks/jira/issue-updated",
                content=bad_j,
                headers={
                    "Content-Type": "application/json",
                    "X-Orcia-Webhook-Signature": compute_webhook_hmac_sha256(bad_j, wh_secret),
                },
            )
        ).status_code == 403
        ok_j = json.dumps(
            {
                "webhook_event": "jira:issue_updated",
                "issue_key": "PAY-1",
                "new_status": "Done",
                "workspace_id": ids["ws_b"],
                "run_id": run_b,
                "step_execution_id": str(uuid7()),
            }
        ).encode()
        assert (
            await client.post(
                "/api/v1/webhooks/jira/issue-updated",
                content=ok_j,
                headers={
                    "Content-Type": "application/json",
                    "X-Orcia-Webhook-Signature": compute_webhook_hmac_sha256(ok_j, wh_secret),
                },
            )
        ).status_code == 200
