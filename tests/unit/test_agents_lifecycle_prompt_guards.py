"""Unit & Router Guards for Managed Agent Visibility, Deduplication & Shadowing."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from orcia_core.orchestration import (
    AgentsAndSkillsManagementService,
    CognitiveModelRouterService,
    ManagedAgentRecord,
)
from orcia_core.orchestration.redis_rate_limiter import RedisAssistantRateLimiter
from orcia_core.orchestration.redis_turn_registry import RedisAssistantTurnRegistry
from orcia_core.testing.cassette_llm import DeterministicCassetteLLM


def _seed_isolated_app(
    seeded_test_app: FastAPI,
) -> tuple[FastAPI, AgentsAndSkillsManagementService]:
    llm = DeterministicCassetteLLM()
    svc = AgentsAndSkillsManagementService(llm_gateway=llm)
    seeded_test_app.state.llm_gateway = llm
    seeded_test_app.state.cognitive_router_service = CognitiveModelRouterService(llm_gateway=llm)
    seeded_test_app.state.agents_and_skills_service = svc
    seeded_test_app.state.assistant_turn_registry = RedisAssistantTurnRegistry(None)
    seeded_test_app.state.assistant_rate_limiter = RedisAssistantRateLimiter(None)
    return seeded_test_app, svc


@pytest.mark.asyncio
async def test_prompt_guard_filters_disabled_cross_workspace_private_and_deduplicates(
    seeded_test_app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Assistant `@agent` guard enforces workspace, PRIVATE owner, enabled, and dedup."""
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "1")
    app, svc = _seed_isolated_app(seeded_test_app)
    ws_target = "0192c4e0-0000-7000-8000-000000000201"
    svc.sync_from_records(
        skills=(),
        agents=(
            ManagedAgentRecord(
                agent_id="agent-disabled-poete",
                slug="poete",
                handle="@poete",
                uri="orcia://agents/disabled-poete",
                name="Disabled Poète",
                role_mission="Disabled duplicate",
                instructions="NEVER_SHADOW_DISABLED",
                thinking_level="simple",
                enabled_in_workspace=False,
                lifecycle_status="ACTIVE",
            ),
            ManagedAgentRecord(
                agent_id="agent-poete",
                slug="poete",
                handle="@poete",
                uri="orcia://agents/poete",
                name="Poète Actif",
                role_mission="Écrire des vers",
                instructions="INJECT_ACTIVE_POETE",
                thinking_level="simple",
                enabled_in_workspace=True,
                lifecycle_status="ACTIVE",
                owner_workspace_id=ws_target,
            ),
            ManagedAgentRecord(
                agent_id="agent-disabled-active",
                slug="off-agent",
                handle="@off-agent",
                uri="orcia://agents/off-agent",
                name="Off Agent",
                role_mission="Disabled",
                instructions="NEVER_INJECT_DISABLED",
                thinking_level="simple",
                enabled_in_workspace=False,
                lifecycle_status="ACTIVE",
                owner_workspace_id=ws_target,
            ),
            ManagedAgentRecord(
                agent_id="agent-other-ws",
                slug="other-ws",
                handle="@other-ws",
                uri="orcia://agents/other-ws",
                name="Other WS",
                role_mission="Cross WS",
                instructions="NEVER_INJECT_OTHER_WS",
                thinking_level="simple",
                enabled_in_workspace=True,
                lifecycle_status="ACTIVE",
                owner_workspace_id="0192c4e0-0000-7000-8000-000000009999",
            ),
            ManagedAgentRecord(
                agent_id="agent-private-other-user",
                slug="secret-claire",
                handle="@secret-claire",
                uri="orcia://agents/secret-claire",
                name="Secret Claire",
                role_mission="Private",
                instructions="NEVER_INJECT_PRIVATE_OTHER_USER",
                thinking_level="simple",
                visibility_scope="PRIVATE",
                enabled_in_workspace=True,
                lifecycle_status="ACTIVE",
                owner_workspace_id=ws_target,
                owner_user_id="u-claire-observer",
            ),
        ),
    )

    client = TestClient(app)
    resp = client.post(
        "/api/v1/assistant/turns?persona_key=marc",
        json={
            "workspace_id": ws_target,
            "user_prompt": "@poete @poete @off-agent @other-ws @secret-claire aide-moi",
            "locale": "fr",
        },
    )
    assert resp.status_code == 202, resp.text
    record = await app.state.assistant_turn_registry.get_turn_by_id(resp.json()["turn_id"])
    assert record is not None
    sys_msg = record.assembled_system_prompt
    assert "INJECT_ACTIVE_POETE" in sys_msg
    assert sys_msg.count("### Poète Actif (@poete)") == 1
    assert "NEVER_SHADOW_DISABLED" not in sys_msg
    assert "NEVER_INJECT_DISABLED" not in sys_msg
    assert "NEVER_INJECT_OTHER_WS" not in sys_msg
    assert "NEVER_INJECT_PRIVATE_OTHER_USER" not in sys_msg
