"""Story 10.2 (Amended by Story 26.4a `R6`) — PG18 Outbox & Direct 5-Layer Prompt Assembly.

Validates:
- Direct 5-layer prompt assembly (`cache_hit=False`, `ttl_seconds=0`, measured latency) per `R6`.
- Real PostgreSQL 18 Outbox persistence via `AssistantOutboxEmitter` &
  `SqlDomainEventsOutboxRepository` (`SettingsChanged`), plus `TEST-07` HTTP vertical wiring.
"""

from __future__ import annotations

import pytest
import sqlalchemy as sa
import uuid_utils as uuid
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app
from orcia_core.orchestration.assistant_outbox_emitter import AssistantOutboxEmitter
from orcia_core.orchestration.assistant_three_speed_router import (
    AssistantThreeSpeedRouterService,
    build_assistant_prompt_cache_key,
)


@pytest.mark.asyncio
async def test_story_10_2_direct_prompt_assembly_and_real_outbox_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `R6` direct prompt assembly, Outbox `SettingsChanged`, and HTTP wiring on PG18."""
    router_svc = AssistantThreeSpeedRouterService()
    ws_id = "0192c4e0-0000-7000-8000-000000001020"
    user_id = "u-claire-01"
    hat = "PM"
    expected_key = build_assistant_prompt_cache_key(ws_id, user_id, hat)
    assert expected_key == f"assistant:prompt:{ws_id}:{user_id}:{hat}"

    assembled = router_svc.get_or_assemble_cached_prompt(
        workspace_id=ws_id,
        user_id=user_id,
        hat=hat,
    )
    assert assembled.cache_hit is False
    assert assembled.ttl_seconds == 0
    assert len(assembled.layers) == 5

    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=2, max_overflow=2
    )
    try:
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO org_units (id, slug, name, unit_type, parent_id)
                    VALUES (
                        CAST('0192c4e0-0000-7000-8000-000000000001' AS uuid),
                        'orcia-root-10-2',
                        'ORCIA Root 10.2',
                        'ENTERPRISE',
                        NULL
                    )
                    ON CONFLICT (id) DO NOTHING;
                    """
                )
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO workspaces (id, slug, name, owner_org_unit_id, visibility_mode)
                    VALUES (
                        CAST(:ws_id AS uuid),
                        'ws-10-2-outbox',
                        'WS 10.2 Outbox',
                        CAST('0192c4e0-0000-7000-8000-000000000001' AS uuid),
                        'STANDARD'
                    )
                    ON CONFLICT (id) DO NOTHING;
                    """
                ),
                {"ws_id": ws_id},
            )

        emitter = AssistantOutboxEmitter.from_uow_or_engine(engine=engine)
        assert emitter is not None
        event_id = await emitter.emit_settings_changed(
            workspace_id=ws_id,
            setting_key="assistant.mode_a.workspace",
            actor_id=user_id,
            trace_id="0" * 32,
        )
        assert event_id is not None

        async with engine.begin() as conn:
            count = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT COUNT(*) FROM domain_events_outbox
                        WHERE event_id = CAST(:event_id AS uuid)
                          AND event_type = 'SettingsChanged'
                        """
                    ),
                    {"event_id": event_id},
                )
            ).scalar_one()
            assert int(count) == 1

        # TEST-07 HTTP Vertical Wiring via create_app() -> PG18 Outbox SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-10-2-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-10-2-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            r_boot = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin-10-2@orcia.io",
                    "display_name": "Admin 10.2",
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
                    "workspace_instructions": "Consignes workspace 10.2 via HTTP.",
                    "default_checked_sources": [],
                    "recommended_agents": [],
                    "arbitration_policy": "PAUSE_AND_ESCALATE",
                    "mcp_expose_assistant": False,
                },
            )
            assert r_put.status_code == 200, r_put.text

        async with engine.connect() as conn:
            total_outbox = int(
                (
                    await conn.execute(
                        sa.text(
                            """
                            SELECT COUNT(*) FROM domain_events_outbox
                            WHERE workspace_id = CAST(:ws_id AS uuid)
                              AND event_type = 'SettingsChanged'
                            """
                        ),
                        {"ws_id": ws_id},
                    )
                ).scalar_one()
            )
            assert total_outbox >= 2
    finally:
        await engine.dispose()
