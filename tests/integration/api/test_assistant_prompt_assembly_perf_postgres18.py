"""Warm prompt assembly PG18 latency & hot-path SQL defect guard (`@pytest.mark.perf`)."""

from __future__ import annotations

import math
from typing import Any

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration.api._assistant_turn_engine_pg18_helpers import (
    assert_zero_hot_path_sql_defects,
    bootstrap_assistant_turn_workspace,
    configure_assistant_turn_pg18_env,
)
from tests.integration.api._pg18_story_26_5_helpers import pg_and_redis_urls

from orcia_api.main import create_app

__all__ = ["pg_and_redis_urls"]


@pytest.mark.story("26.7")
@pytest.mark.perf
@pytest.mark.asyncio
async def test_story_26_7_warm_prompt_assembly_latency_perf_postgres18(
    pg_and_redis_urls: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Measure R6 warm PG18 prompt assembly p95 <= 50ms over 20 samples with 0 hot-path scans."""
    pg_url, redis_url = pg_and_redis_urls
    configure_assistant_turn_pg18_env(monkeypatch, pg_url=pg_url, redis_url=redis_url)

    warm_sql: list[str] = []

    def _record_sql(_conn: Any, _cursor: Any, statement: str, *_args: Any, **_kwargs: Any) -> None:
        warm_sql.append(statement)

    engine = create_async_engine(pg_url)
    app_seed = create_app()
    try:
        async with (
            app_seed.router.lifespan_context(app_seed),
            AsyncClient(
                transport=ASGITransport(app=app_seed), base_url="http://test-26-7-seed"
            ) as client_seed,
        ):
            _, ws_id, thread_id = await bootstrap_assistant_turn_workspace(client_seed, engine)

        app_w = create_app()
        async with (
            app_w.router.lifespan_context(app_w),
            AsyncClient(
                transport=ASGITransport(app=app_w), base_url="http://test-26-7-w"
            ) as client_w,
        ):
            r_login_w = await client_w.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin267@orcia.io",
                    "password": "Admin267!StrongPassword",  # pragma: allowlist secret
                },
            )
            assert r_login_w.status_code == 200, r_login_w.text
            hdrs_w = {"Authorization": f"Bearer {r_login_w.json()['access_token']}"}

            warm_latencies: list[float] = []
            # 1 warmup turn on fresh `app_w` pool, then 20 warm measurements
            for idx in range(21):
                if idx == 1:
                    sa.event.listen(sa.engine.Engine, "before_cursor_execute", _record_sql)
                rw = await client_w.post(
                    "/api/v1/assistant/turns",
                    headers=hdrs_w,
                    json={
                        "workspace_id": ws_id,
                        "thread_id": thread_id,
                        "user_prompt": f"Warm R6 check {idx}: settlement rule?",
                        "requested_speed": "SPEED_1_FAST",
                        "locale": "en",
                    },
                )
                assert rw.status_code == 202, rw.text
                tw_id = rw.json()["turn_id"]
                sw = await client_w.get(f"/api/v1/assistant/turns/{tw_id}/stream", headers=hdrs_w)
                assert sw.status_code == 200
                turn_rec = await app_w.state.assistant_turn_registry.get_turn_by_id(tw_id)
                assert turn_rec is not None
                if idx > 0:
                    warm_latencies.append(float(turn_rec.prompt_assembly_latency_ms))
            sa.event.remove(sa.engine.Engine, "before_cursor_execute", _record_sql)

            assert len(warm_latencies) == 20
            sorted_lat = sorted(warm_latencies)
            p50_ms = sorted_lat[len(sorted_lat) // 2]
            p95_idx = math.ceil(0.95 * len(sorted_lat)) - 1
            p95_ms = sorted_lat[p95_idx]
            print(
                f"[R6_PG18_WARM_ASSEMBLY] p50_ms={p50_ms:.2f} p95_ms={p95_ms:.2f} "
                f"samples={sorted_lat}"
            )
            assert_zero_hot_path_sql_defects(warm_sql)
            assert p95_ms <= 50.0, f"R6 warm prompt assembly exceeded 50ms: {sorted_lat}"
    finally:
        if sa.event.contains(sa.engine.Engine, "before_cursor_execute", _record_sql):
            sa.event.remove(sa.engine.Engine, "before_cursor_execute", _record_sql)
        await engine.dispose()
