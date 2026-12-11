"""Warm prompt assembly PG18 statistical latency & hot-path SQL SLO (`@pytest.mark.perf`)."""

from __future__ import annotations

from typing import Any

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._perf_benchmark import (
    assert_slo_passed,
    evaluate_slo_against_baseline,
    load_perf_slo_baseline,
    record_perf_report_entry,
    run_async_benchmark,
)
from tests.integration.api._assistant_turn_engine_pg18_helpers import (
    assert_zero_hot_path_sql_defects,
    bootstrap_assistant_turn_workspace,
    configure_assistant_turn_pg18_env,
)
from tests.integration.api._pg18_story_26_5_helpers import pg_and_redis_urls

from orcia_api.main import create_app

__all__ = ["pg_and_redis_urls"]


@pytest.mark.story("AD17-07")
@pytest.mark.perf
@pytest.mark.asyncio
async def test_warm_prompt_assembly_latency_perf_postgres18(
    pg_and_redis_urls: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Measure warm PG18 prompt assembly (>= 100 samples) with 0 hot-path SQL defects."""
    pg_url, redis_url = pg_and_redis_urls
    configure_assistant_turn_pg18_env(monkeypatch, pg_url=pg_url, redis_url=redis_url)
    # Default sliding-window limit is 60 req/60s; raise for >= 105 consecutive warm turns.
    monkeypatch.setenv("ORCIA_ASSISTANT_RATE_LIMIT_MAX", "500")

    spec = load_perf_slo_baseline().operations["sql_prompt_assembly_warm"]
    warm_sql: list[str] = []

    def _record_sql(_conn: Any, _cursor: Any, statement: str, *_args: Any, **_kwargs: Any) -> None:
        warm_sql.append(statement)

    def _start_sql_capture() -> None:
        sa.event.listen(sa.engine.Engine, "before_cursor_execute", _record_sql)

    def _stop_sql_capture() -> None:
        if sa.event.contains(sa.engine.Engine, "before_cursor_execute", _record_sql):
            sa.event.remove(sa.engine.Engine, "before_cursor_execute", _record_sql)

    engine = create_async_engine(pg_url)
    app_seed = create_app()
    try:
        async with (
            app_seed.router.lifespan_context(app_seed),
            AsyncClient(
                transport=ASGITransport(app=app_seed), base_url="http://test-perf-seed"
            ) as client_seed,
        ):
            hdrs_seed, ws_id, thread_id = await bootstrap_assistant_turn_workspace(
                client_seed, engine
            )
            r_emb = await client_seed.post(
                "/api/v1/settings/ai-models/mappings",
                headers=hdrs_seed,
                json={
                    "scope_level": "GLOBAL",
                    "display_name": "Emb Perf",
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
            assert r_emb.status_code in (200, 201), r_emb.text
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        "UPDATE rag_reindexing_jobs "
                        "SET status = 'COMPLETED', progress_percentage = 100, completed_at = NOW()"
                    )
                )

        app_w = create_app()
        async with (
            app_w.router.lifespan_context(app_w),
            AsyncClient(
                transport=ASGITransport(app=app_w), base_url="http://test-perf-warm"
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

            async def _run_turn(idx: int) -> float:
                rw = await client_w.post(
                    "/api/v1/assistant/turns",
                    headers=hdrs_w,
                    json={
                        "workspace_id": ws_id,
                        "thread_id": thread_id,
                        "hat": "ARCHITECT",
                        "user_prompt": f"Warm R6 check {idx}: settlement rule?",
                        "requested_speed": "SPEED_1_FAST",
                        "locale": "en",
                    },
                )
                assert rw.status_code == 202, rw.text
                tw_id = rw.json()["turn_id"]
                async with client_w.stream(
                    "GET", f"/api/v1/assistant/turns/{tw_id}/stream", headers=hdrs_w
                ) as sw:
                    assert sw.status_code == 200
                    async for _ in sw.aiter_lines():
                        pass
                turn_rec = await app_w.state.assistant_turn_registry.get_turn_by_id(tw_id)
                assert turn_rec is not None
                return float(turn_rec.prompt_assembly_latency_ms)

            stats = await run_async_benchmark(
                _run_turn,
                spec=spec,
                on_measured_phase_start=_start_sql_capture,
                on_measured_phase_end=_stop_sql_capture,
            )
            assert warm_sql, "Expected SQL statements recorded on measured warm turns"
            assert_zero_hot_path_sql_defects(warm_sql)
            result = evaluate_slo_against_baseline(stats, spec)
            record_perf_report_entry(
                result,
                metadata={"measured_sql_statements": len(warm_sql)},
            )
            assert_slo_passed(result)
    finally:
        _stop_sql_capture()
        await engine.dispose()
