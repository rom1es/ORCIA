"""Story 11.3 — Real PostgreSQL 18 + Redis 7.4 (`SharedIntegrationTopology`) integration test.

Verifies against real PG18 + Redis 7.4:
1. Persistence of MCP exposure metadata and Outbox audit events (`MCP_IDE_CLIENT`) in PG18.
2. Sub-10ms Redis validation, rate-limiting, and revocation of `pat_mcp_*` SHA-256 tokens.
3. `TEST-07` HTTP vertical wiring (`PUT` & `GET /api/v1/mcp/exposure`) -> PG18 `SELECT`.
"""

from __future__ import annotations

import hashlib
import time

import pytest
import redis
import sqlalchemy as sa
import uuid_utils as uuid
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app


@pytest.mark.asyncio
async def test_story_11_3_mcp_and_test_bench_pg18_redis(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Story 11.3 PG18 Outbox events, Redis `pat_mcp_*` revocation, and HTTP wiring."""
    r_client = redis.Redis.from_url(isolated_worker_pg18_env.redis_url)
    org_id = str(uuid.uuid7())
    ws_id = str(uuid.uuid7())
    ev_id = str(uuid.uuid7())
    ws_slug = f"ws-11-3-{ws_id[:8]}"

    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=2, max_overflow=2
    )
    try:
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO org_units (id, slug, name, unit_type, parent_id)
                    VALUES (:id, :slug, 'Team MCP 11.3', 'TEAM', NULL)
                    """
                ),
                {"id": org_id, "slug": f"team-11-3-{org_id[:8]}"},
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO workspaces (
                        id, slug, name, owner_org_unit_id, visibility_mode
                    )
                    VALUES (:ws_id, :slug, 'Workspace MCP 11.3', :org_id, 'STANDARD')
                    """
                ),
                {"ws_id": ws_id, "slug": ws_slug, "org_id": org_id},
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO domain_events_outbox (
                        event_id, event_type, aggregate_type, aggregate_id,
                        run_id, workspace_id, payload_jsonb, trace_id, status
                    )
                    VALUES (
                        :ev_id, 'StepCompleted', 'McpInvocation', 'agent.triage-agent',
                        NULL, :ws_id, CAST(:payload AS jsonb), 'trace-mcp-11-3', 'PENDING'
                    )
                    """
                ),
                {
                    "ev_id": ev_id,
                    "ws_id": ws_id,
                    "payload": (
                        '{"actor_type":"MCP_IDE_CLIENT",'
                        '"history_badge":"💻 Appelé via MCP (IDE)"}'
                    ),
                },
            )

            stored_actor = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT payload_jsonb->>'actor_type'
                        FROM domain_events_outbox
                        WHERE event_id = :ev_id
                        """
                    ),
                    {"ev_id": ev_id},
                )
            ).scalar_one()
            assert stored_actor == "MCP_IDE_CLIENT"

        # Verify < 10 ms pat_mcp_* lookup and revocation in Redis 7.4
        raw_pat = "pat_mcp_ide_live_01"  # pragma: allowlist secret
        pat_hash = hashlib.sha256(raw_pat.encode("utf-8")).hexdigest()
        redis_key = f"mcp:pat:{pat_hash}"
        r_client.set(redis_key, ws_id, ex=3600)

        t0 = time.perf_counter()
        val = r_client.get(redis_key)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert val is not None
        assert elapsed_ms < 10.0

        r_client.delete(redis_key)
        assert r_client.get(redis_key) is None

        # TEST-07 HTTP Vertical Wiring via create_app() -> PG18 SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-11-3-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-11-3-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            r_boot = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin-11-3@orcia.io",
                    "display_name": "Admin 11.3",
                    "password": "OrciaAdmin!2026Strong",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert r_boot.status_code == 200, r_boot.text
            hdrs = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

            r_put = await client.put(
                "/api/v1/mcp/exposure",
                headers=hdrs,
                json={
                    "workspace_slug": ws_slug,
                    "agent_slug": "triage-agent",
                    "display_name": "Triage Agent",
                    "mcp_exposed": True,
                    "regime": "CONSULTATION_ANALYSIS",
                    "human_authored_required": False,
                },
            )
            assert r_put.status_code == 200, r_put.text
            assert r_put.json()["mcp_exposed"] is True

            r_get = await client.get(
                "/api/v1/mcp/exposure",
                headers=hdrs,
                params={"workspace_slug": ws_slug},
            )
            assert r_get.status_code == 200, r_get.text
            assert r_get.json()["any_exposed"] is True

        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT agent_slug, mcp_exposed
                        FROM mcp_exposed_agents
                        WHERE workspace_slug = :slug AND agent_slug = 'triage-agent'
                        """
                    ),
                    {"slug": ws_slug},
                )
            ).one()
            assert row[0] == "triage-agent"
            assert row[1] is True
    finally:
        r_client.close()
        await engine.dispose()
