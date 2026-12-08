"""Shared PG18 + Redis setup and SQL/SSE helpers for AssistantTurnEngine integration tests."""

from __future__ import annotations

import json
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine
from tests.integration.api._pg18_story_26_5_helpers import (
    seed_pg18_ontology_rag_and_blackboard,
)


def configure_assistant_turn_pg18_env(
    monkeypatch: pytest.MonkeyPatch,
    *,
    pg_url: str,
    redis_url: str,
) -> None:
    """Configure real PG18, Redis, and cassette LLM env vars for AssistantTurnEngine."""
    monkeypatch.setenv("DATABASE_URL", pg_url)
    monkeypatch.setenv("REDIS_URL", redis_url)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "0")
    monkeypatch.setenv("ORCIA_FORCE_REAL_RUNTIME", "1")
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    monkeypatch.setenv("ORCIA_ENV", "local")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-26-7-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-26-7-vault-key-0001")


def parse_sse(raw_text: str) -> list[dict[str, Any]]:
    """Parse SSE event blocks into `{id, event, data}` dictionaries."""
    events: list[dict[str, Any]] = []
    for block in raw_text.strip().split("\n\n"):
        if not block.strip():
            continue
        eid, ename, edata = "", "", {}
        for line in block.splitlines():
            if line.startswith("id: "):
                eid = line[4:].strip()
            elif line.startswith("event: "):
                ename = line[7:].strip()
            elif line.startswith("data: "):
                edata = json.loads(line[6:])
        if ename:
            events.append({"id": eid, "event": ename, "data": edata})
    return events


def assert_zero_hot_path_sql_defects(sql_statements: list[str]) -> None:
    """Assert zero per-turn `to_regclass`, ontology hash-scans, or unfiltered topology scans."""
    for sql_stmt in sql_statements:
        low = " ".join(sql_stmt.lower().split())
        assert "to_regclass" not in low, f"Unexpected to_regclass on warm turn: {sql_stmt}"
        for tbl in ("ontology_concepts", "ontology_relations", "ontology_axioms"):
            assert tbl not in low, f"Unexpected ontology table query on warm turn: {sql_stmt}"
        if "workspace_pack_activations" in low:
            assert "bit_xor" not in low and "hashtextextended" not in low, (
                f"Unexpected pack hash scan on warm turn: {sql_stmt}"
            )
            assert "where " in low, f"Unexpected unfiltered pack scan on warm turn: {sql_stmt}"
        for tbl in ("org_units", "workspaces", "workspace_memberships"):
            if f"from {tbl}" in low:
                assert "where " in low, f"Unexpected unfiltered SELECT on {tbl}: {sql_stmt}"


async def bootstrap_assistant_turn_workspace(
    client: AsyncClient,
    engine: AsyncEngine,
) -> tuple[dict[str, str], str, str]:
    """Bootstrap admin, org unit, two workspaces, AI model, PG18 seeds, and a thread."""
    boot = await client.post(
        "/api/v1/bootstrap/welcome-setup/first-admin",
        json={
            "email": "admin267@orcia.io",
            "display_name": "Admin 26.7",
            "password": "Admin267!StrongPassword",  # pragma: allowlist secret
            "orcia_env": "local",
        },
    )
    assert boot.status_code == 200, boot.text
    admin_id = boot.json()["user_id"]
    hdrs = {"Authorization": f"Bearer {boot.json()['access_token']}"}
    bu = await client.post(
        "/api/v1/org-units",
        headers=hdrs,
        json={"name": "BU 26.7", "slug": "bu-267", "kind": "BU"},
    )
    assert bu.status_code == 200, bu.text
    ws_id = (
        await client.post(
            "/api/v1/workspaces",
            headers=hdrs,
            json={
                "name": "WS 26.7",
                "slug": "ws-267",
                "owner_org_unit_id": bu.json()["id"],
                "visibility_mode": "STANDARD",
            },
        )
    ).json()["id"]
    r_model = await client.post(
        "/api/v1/settings/ai-models/mappings",
        headers=hdrs,
        json={
            "scope_level": "GLOBAL",
            "display_name": "Chat 26.7",
            "inference_tier": "medium",
            "effort": "balanced",
            "provider_slug": "openai",
            "model_family": "OpenAI",
            "model_name": "gpt-4o-mini",
            "endpoint_uri": "https://api.openai.com/v1",
            "auth_mode": "none_local",
            "protocol_mode": "openai_compatible",
            "usage": "chat",
        },
    )
    assert r_model.status_code in (200, 201), r_model.text
    ws_b_id = (
        await client.post(
            "/api/v1/workspaces",
            headers=hdrs,
            json={
                "name": "WS B 26.7",
                "slug": "ws-b-267",
                "owner_org_unit_id": bu.json()["id"],
                "visibility_mode": "STANDARD",
            },
        )
    ).json()["id"]
    await seed_pg18_ontology_rag_and_blackboard(
        engine, ws_a=ws_id, ws_b=ws_b_id, admin_user_id=admin_id
    )
    thread_id = (
        await client.post(
            "/api/v1/assistant/threads",
            headers=hdrs,
            json={"workspace_id": ws_id, "title": "Thread 26.7"},
        )
    ).json()["thread_id"]
    return hdrs, ws_id, thread_id
