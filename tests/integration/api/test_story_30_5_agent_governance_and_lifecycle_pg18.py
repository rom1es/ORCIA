"""Layer 2 Real PG18 + Redis 7.4 Integration Tests for `Story 30.5` (`UX30-11`..`UX30-15`)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx
import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[3]
_SEEDED_WS_ID = "0192c4e0-0000-7000-8000-000000000201"


def _load_reset_script() -> Any:
    script_path = REPO_ROOT / "infra" / "scripts" / "maintenance" / "09_reset_db_first_boot.py"
    spec = importlib.util.spec_from_file_location("reset_db_first_boot_30_5", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


async def _seed_marc_workspace_scope(engine: Any) -> None:
    async with engine.begin() as conn:
        ou_uuid = UUID("0192c4e0-0000-7000-8000-000000000101")
        marc_uuid = UUID("0192c4e0-0000-7000-8000-000000000603")
        ws_uuid = UUID(_SEEDED_WS_ID)
        await conn.execute(
            sa.text(
                "INSERT INTO org_units (id, slug, name, unit_type) "
                "VALUES (:id, 'ou-30-5', 'Product 30.5', 'TEAM') ON CONFLICT (id) DO NOTHING;"
            ),
            {"id": ou_uuid},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO users (id, email, display_name, auth_mode, "
                "human_profile_archetype, platform_role, primary_org_unit_id, is_active) "
                "VALUES (:id, 'marc.lead@orcia.io', 'Marc', 'HYBRID', "
                "'TEAM_LEAD', 'CONTRIBUTOR', :ou_id, TRUE) ON CONFLICT (id) DO NOTHING;"
            ),
            {"id": marc_uuid, "ou_id": ou_uuid},
        )
        await conn.execute(
            sa.text("UPDATE org_units SET lead_user_id = :lead_id WHERE id = :id;"),
            {"lead_id": str(marc_uuid), "id": ou_uuid},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO workspaces (id, slug, name, owner_org_unit_id, visibility_mode) "
                "VALUES (:id, 'ws-30-5', 'Workspace 30.5', :ou_id, 'STANDARD') "
                "ON CONFLICT (id) DO NOTHING;"
            ),
            {"id": ws_uuid, "ou_id": ou_uuid},
        )


@pytest.mark.asyncio
async def test_story_30_5_pg18_agent_governance_cold_sync_and_draft_lifecycle(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify real PG18 cold sync on PATCH governance, DRAFT 422 blocking, and Day-0 reset."""
    pg_url = isolated_worker_pg18_env.async_database_url
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)

    engine = create_async_engine(pg_url)
    try:
        await _seed_marc_workspace_scope(engine)

        agent_id = "agent-pg18-conformite"
        # 1. Boot #1: create DRAFT agent, enforce 422 on DRAFT & 403 on observer, then pass bench
        app1 = create_app()
        async with (
            app1.router.lifespan_context(app1),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app1), base_url="http://testserver"
            ) as c1,
        ):
            created = await c1.post(
                "/api/v1/agents-and-skills/agents?persona_key=marc",
                json={
                    "agent_id": agent_id,
                    "name": "Agent PG18 Conformite",
                    "role_mission": "Audit enterprise architecture",
                    "instructions": "Inspect controls with evidence [S1].",
                    "posture": "EVALUATOR_GATE",
                    "human_partner_role": "SECURITY_QA",
                    "llm_model_tier": "deep",
                    "thinking_level": "medium",
                    "temperature": 0.0,
                    "max_tokens": 8192,
                    "output_contract_format": "gate_risk_json",
                },
            )
            assert created.status_code == 200, created.text
            created_json = created.json()
            assert created_json["lifecycle_status"] == "DRAFT"
            assert created_json["test_bench_status"] == "UNTESTED"
            assert created_json["posture"] == "EVALUATOR_GATE"
            assert created_json["temperature"] == 0.0
            assert created_json["test_bench_validated"] is False

            obs = await c1.patch(
                f"/api/v1/agents-and-skills/agents/{agent_id}/governance?persona_key=claire",
                json={"mcp_exposed": True},
            )
            assert obs.status_code == 403
            assert obs.json()["error_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

            mcp_draft = await c1.patch(
                f"/api/v1/agents-and-skills/agents/{agent_id}/governance?persona_key=marc",
                json={"mcp_exposed": True},
            )
            assert mcp_draft.status_code == 422
            assert mcp_draft.json()["error_code"] == "ERR_DRAFT_AGENT_LIFECYCLE_BLOCKED"

            turn_draft = await c1.post(
                "/api/v1/assistant/turns?persona_key=marc",
                json={"workspace_id": _SEEDED_WS_ID, "user_prompt": "Check @pg18-conformite"},
            )
            assert turn_draft.status_code == 422
            assert turn_draft.json()["error_code"] == "ERR_DRAFT_AGENT_LIFECYCLE_BLOCKED"

            exec_ok = await c1.post(
                f"/api/v1/agents-and-skills/agents/{agent_id}/execute?persona_key=marc",
                json={"prompt": "Validate compliance report"},
            )
            assert exec_ok.status_code == 200, exec_ok.text
            assert exec_ok.json()["lifecycle_status"] == "ACTIVE"
            assert exec_ok.json()["test_bench_status"] == "PASSED"

        # 2. Boot #2 (0 RAM state): direct PATCH .../governance WITHOUT prior GET must succeed
        app2 = create_app()
        async with (
            app2.router.lifespan_context(app2),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app2), base_url="http://testserver"
            ) as c2,
        ):
            mcp_ok = await c2.patch(
                f"/api/v1/agents-and-skills/agents/{agent_id}/governance?persona_key=marc",
                json={"mcp_exposed": True},
            )
            assert mcp_ok.status_code == 200, mcp_ok.text
            assert mcp_ok.json()["mcp_exposed"] is True
            assert mcp_ok.json()["lifecycle_status"] == "ACTIVE"

            turn_ok = await c2.post(
                "/api/v1/assistant/turns?persona_key=marc",
                json={"workspace_id": _SEEDED_WS_ID, "user_prompt": "Check @pg18-conformite"},
            )
            assert turn_ok.status_code == 202, turn_ok.text

        # Direct SQL check in PG18
        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    sa.text(
                        "SELECT metadata_jsonb FROM catalog_items "
                        "WHERE resource_id = :resource_id AND item_type = 'USER_AGENT' "
                        "ORDER BY created_at DESC LIMIT 1"
                    ),
                    {"resource_id": agent_id},
                )
            ).first()
            assert row is not None
            meta = row[0] if isinstance(row[0], dict) else json.loads(str(row[0]))
            assert meta["mcp_exposed"] is True
            assert meta["lifecycle_status"] == "ACTIVE"
            assert meta["test_bench_status"] == "PASSED"
            assert meta.get("posture") == "EVALUATOR_GATE"
            assert meta.get("output_contract_format") == "gate_risk_json"
            assert meta.get("test_bench_validated") is True

        # 3. Boot #3: demote ACTIVE -> DRAFT clears mcp_exposed in PG18
        app3 = create_app()
        async with (
            app3.router.lifespan_context(app3),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app3), base_url="http://testserver"
            ) as c3,
        ):
            demote = await c3.patch(
                f"/api/v1/agents-and-skills/agents/{agent_id}/governance?persona_key=marc",
                json={"lifecycle_status": "DRAFT"},
            )
            assert demote.status_code == 200
            assert demote.json()["lifecycle_status"] == "DRAFT"
            assert demote.json()["mcp_exposed"] is False

        # 4. Day-0 Reset clears custom agent rows cleanly
        reset_mod = _load_reset_script()
        await reset_mod.reset_database_to_first_boot(engine, apply_changes=True)
        async with engine.connect() as conn:
            remaining = (
                await conn.execute(
                    sa.text("SELECT COUNT(*) FROM catalog_items WHERE resource_id = :resource_id"),
                    {"resource_id": agent_id},
                )
            ).scalar_one()
            assert remaining == 0
    finally:
        await engine.dispose()
