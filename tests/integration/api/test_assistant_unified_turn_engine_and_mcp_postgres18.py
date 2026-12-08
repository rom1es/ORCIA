"""Unified AssistantTurnEngine & MCP `assistant.ask` PG18 + Redis integration tests."""

from __future__ import annotations

import time
import uuid

import pytest
import redis.asyncio as aioredis
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration.api._assistant_turn_engine_pg18_helpers import (
    bootstrap_assistant_turn_workspace,
    configure_assistant_turn_pg18_env,
    parse_sse,
)
from tests.integration.api._pg18_story_26_5_helpers import pg_and_redis_urls

from orcia_api.main import create_app

__all__ = ["pg_and_redis_urls"]


@pytest.mark.story("26.7")
@pytest.mark.asyncio
async def test_story_26_7_unified_turn_engine_citations_profile_and_mcp_postgres18(
    pg_and_redis_urls: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Speed 1/2/3 convergence, `ASSISTANT` profile, `CitationGuard` & MCP ask."""
    pg_url, redis_url = pg_and_redis_urls
    configure_assistant_turn_pg18_env(monkeypatch, pg_url=pg_url, redis_url=redis_url)

    engine = create_async_engine(pg_url)
    app = create_app()
    try:
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test-26-7") as client,
        ):
            hdrs, ws_id, thread_id = await bootstrap_assistant_turn_workspace(client, engine)

            # 1. Speed 1 turn -> TTFT < 1.2s + citation_map before turn_completed + PG18 persistence
            t0 = time.perf_counter()
            r1 = await client.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "thread_id": thread_id,
                    "user_prompt": "What is the Payment Ledger settlement rule?",
                    "requested_speed": "SPEED_1_FAST",
                    "locale": "en",
                },
            )
            assert r1.status_code == 202, r1.text
            t1_id = r1.json()["turn_id"]
            s1 = await client.get(f"/api/v1/assistant/turns/{t1_id}/stream", headers=hdrs)
            ttft_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            assert s1.status_code == 200
            assert ttft_ms < 1200.0
            ev1 = parse_sse(s1.text)
            n1 = [e["event"] for e in ev1]
            assert "citation_map" in n1 and "turn_completed" in n1
            assert n1.index("citation_map") < n1.index("turn_completed")
            comp1 = next(e["data"] for e in ev1 if e["event"] == "turn_completed")
            assert comp1["low_evidence"] is False
            assert comp1["supports_tools"] is True

            # 2. Linked Speed 2 turn (parent_turn_id) -> creates ASSISTANT reflexive session in PG18
            r2 = await client.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "thread_id": thread_id,
                    "parent_turn_id": t1_id,
                    "user_prompt": "Deepen settlement audit @architect",
                    "requested_speed": "SPEED_2_AGENT_TOOLS",
                    "locale": "en",
                },
            )
            assert r2.status_code == 202, r2.text
            t2_id = r2.json()["turn_id"]
            assert r2.json()["parent_turn_id"] == t1_id
            r_synth = await client.post(
                f"/api/v1/assistant/turns/{t2_id}/synthesize-now", headers=hdrs
            )
            assert r_synth.status_code == 202
            s2 = await client.get(f"/api/v1/assistant/turns/{t2_id}/stream", headers=hdrs)
            assert s2.status_code == 200
            assert "event: turn_completed" in s2.text

            # 3. Lock V5 approve validation on PG18 audit_ledger
            r_app_bad = await client.post(
                f"/api/v1/assistant/turns/{t2_id}/approve",
                headers=hdrs,
                json={"workspace_id": ws_id, "proposal_id": "prop-pg-1", "approved": True},
            )
            assert r_app_bad.status_code == 422
            r_app_ok = await client.post(
                f"/api/v1/assistant/turns/{t2_id}/approve",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "proposal_id": "prop-pg-1",
                    "approved": True,
                    "human_anchor_markdown": "Validated PG18 decision anchor >= 10 chars.",
                },
            )
            assert r_app_ok.status_code == 200

            # 4. MCP assistant.ask read-only Speed 1 under PG18 PAT + Quota + Scope + 7 locks
            mcp_svc = app.state.remote_test_bench_and_mcp_service
            raw_pat = f"pat_mcp_{uuid.uuid4().hex}"
            await mcp_svc._exposure.register_pat_mcp_token_async(
                raw_pat_token=raw_pat, allowed_workspace_slugs={ws_id}
            )
            r_mcp = await client.post(
                f"/api/v1/mcp/spaces/{ws_id}/invoke",
                headers=hdrs,
                json={
                    "raw_pat_token": raw_pat,
                    "agent_slug": "assistant",
                    "tool_name": "assistant.ask",
                    "caller_verbs": ["execute", "read"],
                    "passthrough_identity": "admin267@orcia.io",
                    "prompt_text": "What is the Payment Ledger settlement rule?",
                },
            )
            assert r_mcp.status_code == 200, r_mcp.text
            mcp_body = r_mcp.json()
            assert mcp_body["tool_name"] == "assistant.ask"
            assert mcp_body["system_prompt_exposed"] is None
            assert mcp_body["secret_refs_exposed"] == []
            assert mcp_body["staged_actions"] == []

            # 5. Deleted legacy routes return 404/405
            for legacy in (
                "/api/v1/assistant/three-speed/turn",
                "/api/v1/assistant/chat",
                "/api/v1/assistant/citations/verify-turn",
                "/api/v1/assistant/artifacts/action",
            ):
                assert (
                    await client.post(legacy, headers=hdrs, json={"workspace_id": ws_id})
                ).status_code in (404, 405)

            # 6. Peer RedisThreadTurnLock conflict -> 409 ERR_THREAD_TURN_LOCK_HELD
            rc = aioredis.from_url(redis_url)
            try:
                await rc.set(f"lock:thread:{thread_id}", "peer-user-id:tok-1", nx=True, ex=60)
                conf = await client.post(
                    "/api/v1/assistant/turns",
                    headers=hdrs,
                    json={
                        "workspace_id": ws_id,
                        "thread_id": thread_id,
                        "user_prompt": "Blocked while locked",
                    },
                )
                assert conf.status_code == 409
                assert conf.json()["error_code"] == "ERR_THREAD_TURN_LOCK_HELD"
                await rc.delete(f"lock:thread:{thread_id}")
            finally:
                await rc.aclose()

        # Verify SQL ground truth directly on PostgreSQL 18
        async with engine.connect() as conn:
            prof_row = (
                await conn.execute(
                    sa.text(
                        "SELECT execution_profile, status FROM reflexive_execution_sessions "
                        "WHERE execution_id = :eid"
                    ),
                    {"eid": t2_id},
                )
            ).fetchone()
            assert prof_row is not None
            assert prof_row[0] == "ASSISTANT"
            assert prof_row[1] == "COMPLETED"

            msgs = (
                await conn.execute(
                    sa.text(
                        "SELECT turn_id, parent_turn_id, role FROM assistant_thread_messages "
                        "WHERE thread_id = :tid ORDER BY created_at ASC"
                    ),
                    {"tid": thread_id},
                )
            ).fetchall()
            assert len(msgs) >= 4
            assert any(str(m[0]) == t2_id and str(m[1]) == t1_id for m in msgs)
    finally:
        await engine.dispose()
