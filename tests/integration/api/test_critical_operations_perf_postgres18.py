"""Per-operation HTTP and orchestration step SLO benchmarks (`@pytest.mark.perf`)."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._perf_benchmark import (
    assert_slo_passed,
    evaluate_slo_against_baseline,
    load_perf_slo_baseline,
    record_perf_report_entry,
    run_async_benchmark,
)
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.integration.api._assistant_turn_engine_pg18_helpers import (
    bootstrap_assistant_turn_workspace,
    configure_assistant_turn_pg18_env,
)
from tests.integration.api._pg18_story_26_5_helpers import pg_and_redis_urls
from tests.integration.resilience._helpers import TRACE_ID, scalar_count, seed_resilience_run

from orcia_api.main import create_app
from orcia_core.observability.logging import bind_trace_context, clear_trace_context
from orcia_core.orchestration import register_default_step_executors
from orcia_core.orchestration._internal.dbos_engine import DbosDurableWorkflowEngine
from orcia_core.testing.cassette_llm import DeterministicCassetteLLM
from orcia_kernel.ids import new_uuid7_str

__all__ = ["pg_and_redis_urls"]


@pytest.mark.story("AD17-07")
@pytest.mark.perf
@pytest.mark.asyncio
async def test_http_assistant_workspace_overview_slo_perf_postgres18(
    pg_and_redis_urls: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Enforce >= 100-sample warm HTTP SLO on `/api/v1/assistant/workspaces/{id}/overview`."""
    pg_url, redis_url = pg_and_redis_urls
    configure_assistant_turn_pg18_env(monkeypatch, pg_url=pg_url, redis_url=redis_url)
    spec = load_perf_slo_baseline().operations["http_assistant_workspace_overview_warm"]

    engine = create_async_engine(pg_url)
    app_seed = create_app()
    assert app_seed.dependency_overrides == {}
    try:
        async with (
            app_seed.router.lifespan_context(app_seed),
            AsyncClient(
                transport=ASGITransport(app=app_seed), base_url="http://test-http-perf-seed"
            ) as client_seed,
        ):
            _, ws_id, _ = await bootstrap_assistant_turn_workspace(client_seed, engine)

        app_w = create_app()
        assert app_w.dependency_overrides == {}
        async with (
            app_w.router.lifespan_context(app_w),
            AsyncClient(
                transport=ASGITransport(app=app_w), base_url="http://test-http-perf-warm"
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

            async def _fetch_overview(_idx: int) -> None:
                resp = await client_w.get(
                    f"/api/v1/assistant/workspaces/{ws_id}/overview",
                    headers=hdrs_w,
                )
                assert resp.status_code == 200, resp.text
                body = resp.json()
                assert body["workspace_id"] == ws_id
                assert len(body["threads"]) >= 1

            stats = await run_async_benchmark(_fetch_overview, spec=spec)
            result = evaluate_slo_against_baseline(stats, spec)
            record_perf_report_entry(result)
            assert_slo_passed(result)
    finally:
        await engine.dispose()


@pytest.mark.story("AD17-07")
@pytest.mark.perf
@pytest.mark.asyncio
async def test_orchestration_step_commit_slo_perf_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Enforce >= 100-sample warm orchestration SLO on DBOS step + snapshot + outbox commit."""
    spec = load_perf_slo_baseline().operations["orchestration_step_commit_warm"]
    system_url = isolated_worker_pg18_env.dbos_system_database_url
    async_url = isolated_worker_pg18_env.async_database_url
    bind_trace_context(TRACE_ID)
    register_default_step_executors(llm_gateway=DeterministicCassetteLLM())

    setup_engine = create_async_engine(async_url, pool_size=4, max_overflow=2)
    dbos_engine: DbosDurableWorkflowEngine | None = None
    try:
        _, _, run_id = await seed_resilience_run(
            async_url,
            setup_engine,
            slug_suffix=f"perf-{new_uuid7_str()[-6:]}",
            trigger_idempotency_key=f"idem-perf-{new_uuid7_str()[-6:]}",
        )
        dbos_engine = DbosDurableWorkflowEngine(
            system_database_url=system_url,
            application_database_url=async_url,
            app_name="orcia-perf-orchestration-step",
        )
        await dbos_engine.launch()

        prev_snap_id: str | None = None

        async def _commit_step(idx: int) -> None:
            nonlocal prev_snap_id
            assert dbos_engine is not None
            snap = await dbos_engine.persist_step_and_commit_snapshot(
                run_id=run_id,
                step_key=f"perf-step-{idx:03d}",
                step_index=idx,
                artifact_payload=None,
                parent_snapshot_id=prev_snap_id,
                step_type="AGENT",
                emit_outbox=True,
                trace_id=TRACE_ID,
            )
            prev_snap_id = snap.id

        stats = await run_async_benchmark(_commit_step, spec=spec)
        total_iterations = spec.warmup_iterations + spec.sample_count
        snap_count = await scalar_count(
            setup_engine,
            "SELECT COUNT(*) FROM blackboard_snapshots WHERE run_id = CAST(:rid AS uuid)",
            rid=run_id,
        )
        outbox_count = await scalar_count(
            setup_engine,
            "SELECT COUNT(*) FROM domain_events_outbox WHERE run_id = CAST(:rid AS uuid)",
            rid=run_id,
        )
        assert snap_count == total_iterations
        assert outbox_count >= total_iterations

        result = evaluate_slo_against_baseline(stats, spec)
        record_perf_report_entry(
            result,
            metadata={
                "blackboard_snapshots": snap_count,
                "domain_events_outbox": outbox_count,
            },
        )
        assert_slo_passed(result)
    finally:
        if dbos_engine is not None:
            await dbos_engine.shutdown()
        await setup_engine.dispose()
        clear_trace_context()
