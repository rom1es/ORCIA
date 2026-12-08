"""Unmarked PR PG18 hot-path SQL invariants & query-count bounds for Assistant turns."""

from __future__ import annotations

from typing import Any

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from tests.integration.api._assistant_turn_engine_pg18_helpers import (
    assert_zero_hot_path_sql_defects,
    bootstrap_assistant_turn_workspace,
    configure_assistant_turn_pg18_env,
    parse_sse,
)
from tests.integration.api._pg18_story_26_5_helpers import (
    pg_and_redis_urls,
    real_lifespan_client_factory,
)

from orcia_api.main import create_app

__all__ = ["pg_and_redis_urls", "real_lifespan_client_factory"]

MAX_WARM_SQL_QUERIES_PER_TURN = 45


async def _enable_pg18_embedding_and_complete_reindex(
    client: AsyncClient, engine: AsyncEngine, hdrs: dict[str, str]
) -> None:
    resp = await client.post(
        "/api/v1/settings/ai-models/mappings",
        headers=hdrs,
        json={
            "scope_level": "GLOBAL",
            "display_name": "Emb Hot Path",
            "inference_tier": "medium",
            "effort": "balanced",
            "provider_slug": "openai",
            "model_family": "OpenAI",
            "model_name": "text-embedding-3-small",
            "endpoint_uri": "https://api.openai.com/v1",
            "auth_mode": "none_local",
            "protocol_mode": "openai_compatible",
            "usage": "embedding",
        },
    )
    assert resp.status_code in (200, 201), resp.text
    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                "UPDATE rag_reindexing_jobs "
                "SET status = 'COMPLETED', progress_percentage = 100, completed_at = NOW()"
            )
        )


async def _run_turns_and_record_sql(
    client: AsyncClient,
    *,
    hdrs: dict[str, str],
    warm_sql: list[str],
    payload_fn: Any,
    warmup_count: int = 1,
    warm_count: int = 2,
) -> list[str]:
    def _record_sql(_conn: Any, _cursor: Any, statement: str, *_a: Any, **_kw: Any) -> None:
        warm_sql.append(statement)

    turn_ids: list[str] = []
    total = warmup_count + warm_count
    try:
        for idx in range(total):
            if idx == warmup_count:
                sa.event.listen(sa.engine.Engine, "before_cursor_execute", _record_sql)
            rw = await client.post("/api/v1/assistant/turns", headers=hdrs, json=payload_fn(idx))
            assert rw.status_code == 202, rw.text
            turn_id = rw.json()["turn_id"]
            async with client.stream(
                "GET", f"/api/v1/assistant/turns/{turn_id}/stream", headers=hdrs
            ) as sse_resp:
                assert sse_resp.status_code == 200
                sse_lines = [line async for line in sse_resp.aiter_lines()]
            events = parse_sse("\n".join(sse_lines))
            event_names = [evt["event"] for evt in events]
            assert "turn_completed" in event_names, f"Missing turn_completed: {event_names}"
            assert "stream_error" not in event_names, f"Unexpected stream_error: {events}"
            turn_ids.append(turn_id)
    finally:
        if sa.event.contains(sa.engine.Engine, "before_cursor_execute", _record_sql):
            sa.event.remove(sa.engine.Engine, "before_cursor_execute", _record_sql)
    return turn_ids


@pytest.mark.story("26.5")
@pytest.mark.asyncio
async def test_assistant_context_assembly_hot_path_sql_invariants_postgres18(
    real_lifespan_client_factory: Any,
) -> None:
    """Verify PR deterministic warm-turn SQL invariants & query bounds for context assembly."""
    open_client, pg_url = real_lifespan_client_factory
    engine = create_async_engine(pg_url)
    warm_sql: list[str] = []
    try:
        async with open_client() as client:
            hdrs, ws_id, thread_id = await bootstrap_assistant_turn_workspace(client, engine)
            await _enable_pg18_embedding_and_complete_reindex(client, engine, hdrs)
            await _run_turns_and_record_sql(
                client,
                hdrs=hdrs,
                warm_sql=warm_sql,
                payload_fn=lambda idx: {
                    "workspace_id": ws_id,
                    "thread_id": thread_id,
                    "hat": "ARCHITECT",
                    "user_prompt": f"Confirm settlement threshold rule pass {idx}.",
                    "locale": "en",
                },
            )
            assert len(warm_sql) >= 2, f"Expected warm SQL queries, got {len(warm_sql)}"
            max_queries = 2 * MAX_WARM_SQL_QUERIES_PER_TURN
            assert len(warm_sql) <= max_queries, (
                f"Hot-path SQL count exceeded: {len(warm_sql)} > {max_queries}"
            )
            assert_zero_hot_path_sql_defects(warm_sql)
    finally:
        await engine.dispose()


@pytest.mark.story("26.7")
@pytest.mark.asyncio
async def test_assistant_turn_engine_hot_path_sql_invariants_postgres18(
    pg_and_redis_urls: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify PR deterministic warm-turn SQL invariants & query bounds for Speed 1 turn engine."""
    pg_url, redis_url = pg_and_redis_urls
    configure_assistant_turn_pg18_env(monkeypatch, pg_url=pg_url, redis_url=redis_url)
    warm_sql: list[str] = []
    engine = create_async_engine(pg_url)
    app_seed = create_app()
    try:
        async with (
            app_seed.router.lifespan_context(app_seed),
            AsyncClient(
                transport=ASGITransport(app=app_seed), base_url="http://test-hotpath-seed"
            ) as client_seed,
        ):
            _, ws_id, thread_id = await bootstrap_assistant_turn_workspace(client_seed, engine)

        app_w = create_app()
        async with (
            app_w.router.lifespan_context(app_w),
            AsyncClient(
                transport=ASGITransport(app=app_w), base_url="http://test-hotpath-warm"
            ) as client_w,
        ):
            r_login = await client_w.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin267@orcia.io",
                    "password": "Admin267!StrongPassword",  # pragma: allowlist secret
                },
            )
            assert r_login.status_code == 200, r_login.text
            hdrs_w = {"Authorization": f"Bearer {r_login.json()['access_token']}"}
            turn_ids = await _run_turns_and_record_sql(
                client_w,
                hdrs=hdrs_w,
                warm_sql=warm_sql,
                payload_fn=lambda idx: {
                    "workspace_id": ws_id,
                    "thread_id": thread_id,
                    "user_prompt": f"Warm SQL invariant check {idx}: settlement rule?",
                    "requested_speed": "SPEED_1_FAST",
                    "locale": "en",
                },
            )
            turn_rec = await app_w.state.assistant_turn_registry.get_turn_by_id(turn_ids[-1])
            assert turn_rec is not None
            assert turn_rec.status == "COMPLETED"
            assert len(warm_sql) >= 2, f"Expected warm SQL queries, got {len(warm_sql)}"
            max_queries = 2 * MAX_WARM_SQL_QUERIES_PER_TURN
            assert len(warm_sql) <= max_queries, (
                f"Hot-path SQL count exceeded: {len(warm_sql)} > {max_queries}"
            )
            assert_zero_hot_path_sql_defects(warm_sql)
    finally:
        await engine.dispose()
