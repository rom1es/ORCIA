"""Story 7.2 — Concurrent Vertical Integration Tests (`HTTP -> PG18 + Redis 7.4`, `AD-17`)."""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import AsyncIterator
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest
import pytest_asyncio
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.permissions import compute_webhook_hmac_sha256

REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest_asyncio.fixture
async def app_client(
    isolated_worker_pg18_env: SharedIntegrationTopology, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[tuple[AsyncClient, str]]:
    pg_url = isolated_worker_pg18_env.async_database_url
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "0")
    monkeypatch.setenv(
        "ORCIA_ALERTS_WEBHOOK_SECRET",
        "alert-fallback-sec",  # pragma: allowlist secret
    )

    app = create_app()
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        yield client, pg_url


@pytest.mark.asyncio
async def test_story_7_2_concurrent_webhook_dedup_self_trigger_and_reset_boot(
    app_client: tuple[AsyncClient, str],
) -> None:
    """Verify concurrent webhook burst creates 1 run, Self-Trigger Guard & DB reset."""
    client, pg_url = app_client
    ws_id = "0195f000-0000-7000-8000-000000000301"
    org_id = "0195f000-0000-7000-8000-000000000101"
    sp_id = new_uuid7_str()
    wf_id = "wf-01-qualification-prd"
    webhook_secret = "whsec-pg18-concurrency-secret"  # pragma: allowlist secret

    engine = create_async_engine(pg_url)
    try:
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "INSERT INTO org_units (id, slug, name, unit_type, lead_user_id) "
                    "VALUES (CAST(:oid AS uuid), 'org-7-2', 'Org 7.2', 'ENTERPRISE', "
                    "CAST('0192c4e0-0000-7000-8000-000000000603' AS uuid)) "
                    "ON CONFLICT (id) DO UPDATE SET lead_user_id = EXCLUDED.lead_user_id"
                ),
                {"oid": org_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO workspaces (id, slug, name, owner_org_unit_id, visibility_mode) "
                    "VALUES (CAST(:wid AS uuid), 'ws-7-2', 'WS 7.2', CAST(:oid AS uuid), "
                    "'STANDARD') ON CONFLICT (id) DO NOTHING"
                ),
                {"wid": ws_id, "oid": org_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO iam_accounts (id, principal_id, display_name, email, "
                    "account_kind, auth_source, roles_jsonb, team_ids_jsonb, status) VALUES ("
                    "CAST(:id AS uuid), 'sp-7-2', 'SP 7.2', NULL, 'SERVICE_PRINCIPAL', "
                    "'SERVICE_TOKEN', '[\"TEAM_LEAD\"]'::jsonb, CAST(:teams AS jsonb), 'ACTIVE') "
                    "ON CONFLICT (id) DO NOTHING"
                ),
                {"id": sp_id, "teams": json.dumps([ws_id])},
            )

        r_sign = await client.post(
            f"/api/v1/workspaces/{ws_id}/workflows/{wf_id}/autonomy-contract",
            params={"persona_key": "marc"},
            json={
                "workflow_version": "1.0.0",
                "criticality": "STANDARD",
                "service_principal_id": sp_id,
                "allowed_read_sources": ["catalog:read"],
                "allowed_write_actions": ["catalog:write"],
                "max_cost_per_run_usd": 5.0,
            },
        )
        assert r_sign.status_code == 201

        r_create = await client.post(
            f"/api/v1/workspaces/{ws_id}/workflows/{wf_id}/triggers",
            params={"persona_key": "marc"},
            json={
                "trigger_type": "WEBHOOK",
                "webhook_secret": {
                    "action": "set",
                    "plaintext_value": webhook_secret,
                },
            },
        )
        assert r_create.status_code == 201
        trig_id = r_create.json()["id"]
        assert webhook_secret not in json.dumps(r_create.json())

        # Concurrent burst of 6 identical webhook deliveries
        raw_body = json.dumps({"delivery_key": "burst-key-1", "event_name": "push"}).encode()
        sig = compute_webhook_hmac_sha256(raw_body, webhook_secret)
        responses = await asyncio.gather(
            *[
                client.post(
                    f"/api/v1/webhooks/triggers/{trig_id}",
                    content=raw_body,
                    headers={
                        "Content-Type": "application/json",
                        "X-Orcia-Webhook-Signature": sig,
                        "X-Webhook-Delivery-Id": "burst-key-1",
                    },
                )
                for _ in range(6)
            ]
        )
        assert all(r.status_code == 200 for r in responses)
        dispatched_count = sum(1 for r in responses if r.json()["dispatched"] is True)
        assert dispatched_count == 1

        async with engine.connect() as conn:
            run_cnt = (
                await conn.execute(
                    sa.text(
                        "SELECT COUNT(*) FROM workflow_runs WHERE trigger_id = CAST(:tid AS uuid)"
                    ),
                    {"tid": trig_id},
                )
            ).scalar()
            deliv_cnt = (
                await conn.execute(
                    sa.text(
                        "SELECT COUNT(*) FROM trigger_webhook_deliveries "
                        "WHERE trigger_id = CAST(:tid AS uuid)"
                    ),
                    {"tid": trig_id},
                )
            ).scalar()
            assert int(run_cnt or 0) == 1
            assert int(deliv_cnt or 0) == 1

        # Self-Trigger Guard on webhook with X-Orcia-Origin-Run-Id
        loop_body = json.dumps({"delivery_key": "loop-key-1"}).encode()
        loop_sig = compute_webhook_hmac_sha256(loop_body, webhook_secret)
        r_loop = await client.post(
            f"/api/v1/webhooks/triggers/{trig_id}",
            content=loop_body,
            headers={
                "Content-Type": "application/json",
                "X-Orcia-Webhook-Signature": loop_sig,
                "X-Orcia-Origin-Run-Id": "0195f000-0000-7000-8000-000000009999",
            },
        )
        assert r_loop.status_code == 200
        assert r_loop.json()["outcome"] == "SELF_TRIGGER_BLOCKED"

        async with engine.connect() as conn:
            blocked_evt = (
                await conn.execute(
                    sa.text(
                        "SELECT COUNT(*) FROM domain_events_outbox "
                        "WHERE event_type = 'SelfTriggerBlocked' AND aggregate_id = :tid"
                    ),
                    {"tid": trig_id},
                )
            ).scalar()
            assert int(blocked_evt or 0) == 1

        # Platform alert fallback endpoint (AD-23.5)
        alert_body = json.dumps(
            {
                "trigger_id": trig_id,
                "service": "api",
                "exception_type": "TimeoutError",
                "message": "Upstream timeout",
                "delivery_key": "alert-key-1",
            }
        ).encode()
        alert_sig = compute_webhook_hmac_sha256(alert_body, webhook_secret)
        r_alert = await client.post(
            "/api/v1/triggers/alerts",
            content=alert_body,
            headers={"Content-Type": "application/json", "X-Orcia-Webhook-Signature": alert_sig},
        )
        assert r_alert.status_code == 200
        assert r_alert.json()["dispatched"] is True

        # Verify 09_reset_db_first_boot.py clears trigger_webhook_deliveries -> workflow_triggers
        reset_path = REPO_ROOT / "infra" / "scripts" / "maintenance" / "09_reset_db_first_boot.py"
        spec = spec_from_file_location("reset_db_first_boot", reset_path)
        assert spec and spec.loader
        mod = module_from_spec(spec)
        sys.modules["reset_db_first_boot"] = mod
        spec.loader.exec_module(mod)
        report = await mod.reset_database_to_first_boot(engine, apply_changes=True)
        assert report.committed is True
        async with engine.connect() as conn:
            rem_trigs = (
                await conn.execute(sa.text("SELECT COUNT(*) FROM workflow_triggers"))
            ).scalar()
            rem_delivs = (
                await conn.execute(sa.text("SELECT COUNT(*) FROM trigger_webhook_deliveries"))
            ).scalar()
            assert int(rem_trigs or 0) == 0
            assert int(rem_delivs or 0) == 0
    finally:
        await engine.dispose()
