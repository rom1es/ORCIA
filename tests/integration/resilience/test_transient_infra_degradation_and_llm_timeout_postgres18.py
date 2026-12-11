"""L2 transient Redis/PG18 outage & `$0` LLM timeout/late-response fencing tests (`REQ-10`)."""

from __future__ import annotations

import asyncio
import contextlib
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlparse

import pytest
import redis.asyncio as aioredis
import redis.exceptions as redis_exc
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.integration._shared_topology_fixture import PG_CREDS, SharedIntegrationTopology
from tests.integration.resilience._helpers import (
    TRACE_ID,
    SlowCassetteStreamingAdapter,
    ToggleableTcpProxy,
    assert_rfc9457_error,
    bootstrap_assistant_workspace,
    configure_test_app_env,
    parse_sse_frames,
    read_http_body,
    scalar_count,
)

from orcia_api.main import create_app
from orcia_api.routers._assistant_turn_producer import execute_turn_producer_task
from orcia_core.agents._internal.redis_event_stream import ReflexiveEventStreamBroker
from orcia_core.agents._internal.sql_reflexive_sessions import SqlReflexiveSessionStore
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.observability.logging import clear_trace_context
from orcia_core.orchestration.assistant_thread_messages import SqlAssistantThreadMessagesRepository
from orcia_core.orchestration.redis_rate_limiter import RedisAssistantRateLimiter
from orcia_core.orchestration.redis_thread_lock import RedisThreadTurnLock
from orcia_core.orchestration.redis_turn_registry import RedisAssistantTurnRegistry
from orcia_core.ports.assistant_turn_stream_port import AssistantTurnRecord
from orcia_core.ports.llm_streaming_port import LlmEndpointConfig


async def _post_and_stream_turn(
    client: AsyncClient, hdrs: dict[str, str], ws_id: str, thread_id: str, prompt: str
) -> tuple[str, list[dict[str, Any]]]:
    resp = await client.post(
        "/api/v1/assistant/turns",
        headers=hdrs,
        json={"workspace_id": ws_id, "thread_id": thread_id, "user_prompt": prompt},
    )
    assert resp.status_code == 202, resp.text
    turn_id = str(resp.json()["turn_id"])
    stream = await client.get(f"/api/v1/assistant/turns/{turn_id}/stream", headers=hdrs)
    return turn_id, parse_sse_frames(stream.text)


async def _save_and_check_session(
    store: SqlReflexiveSessionStore, exec_id: str, ws_id: str, step: str, expires_utc: str
) -> None:
    await store.save_session_record(
        exec_id,
        workspace_id=ws_id,
        actor_slug="architect",
        orchestration_mode="PROCESS",
        effort_level="balanced",
        status="RUNNING",
        snapshot_payload={"step": step},
        expires_at_utc=expires_utc,
    )
    assert (await store.load_session_record(exec_id) or {}).get("step") == step


def _has_forbidden_stream_payload(rows: list[Any], forbidden: str) -> bool:
    return any(
        forbidden in str((f or {}).get("payload", ""))
        or '"turn_completed"' in str((f or {}).get("payload", ""))
        for _, f in rows
    )


_MSG_SQL = "SELECT COUNT(*) FROM assistant_thread_messages WHERE turn_id = CAST(:tid AS uuid)"


@pytest.mark.asyncio
@pytest.mark.story("AD17-04")
async def test_transient_redis_outage_fails_closed_degrades_gracefully_and_recovers(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    isolated_worker_redis_env: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cut TCP proxy to Redis: verify fail-closed lock/500, health 200, and recovery."""
    del isolated_worker_pg18_env
    parsed = urlparse(isolated_worker_redis_env)
    proxy = ToggleableTcpProxy(
        target_host=parsed.hostname or "127.0.0.1", target_port=int(parsed.port or 6379)
    )
    proxy_port = await proxy.start()
    proxy_redis_url = (
        f"redis://127.0.0.1:{proxy_port}{parsed.path or '/0'}"
        "?socket_timeout=2&socket_connect_timeout=2"
    )
    monkeypatch.setenv("REDIS_URL", proxy_redis_url)
    configure_test_app_env(monkeypatch, key_prefix="ad1704-red", use_cassette=True)
    redis_cli = aioredis.from_url(proxy_redis_url, decode_responses=True)
    try:
        app = create_app()
        assert app.dependency_overrides == {}
        client_tr = ASGITransport(app=app, raise_app_exceptions=False)
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=client_tr, base_url="http://red") as client,
        ):
            hdrs, ws_id, thread_id = await bootstrap_assistant_workspace(
                client, slug_suffix="red-out", llm_port=None
            )
            lock = RedisThreadTurnLock(redis_client=redis_cli)
            _, tok = await lock.acquire_async(thread_id=thread_id, user_id="u-base", ttl_seconds=30)
            assert await lock.release_async(thread_id=thread_id, user_id="u-base", token=tok)

            broker = ReflexiveEventStreamBroker(redis_url=proxy_redis_url)
            exec_ok = f"exec-ok-{new_uuid7_str()[-6:]}"
            await broker.publish_event(exec_ok, {"event_id": "e1", "kind": "step", "msg": "ok"})
            assert await redis_cli.llen(f"orcia:reflexive:history:{exec_ok}") == 1
            _, ok_frames = await _post_and_stream_turn(client, hdrs, ws_id, thread_id, "Baseline")
            assert ok_frames[-1]["event"] == "turn_completed"

            # Cut Redis proxy -> fail-closed lock & RFC 9457 500, health/ready 200, broker degraded
            await proxy.cut()
            with pytest.raises(redis_exc.RedisError):
                await lock.acquire_async(thread_id=thread_id, user_id="u-cut", ttl_seconds=30)
            outage_resp = await client.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={"workspace_id": ws_id, "thread_id": thread_id, "user_prompt": "Outage"},
            )
            assert_rfc9457_error(outage_resp, (500, 503))
            assert (await client.get("/api/v1/health")).status_code == 200
            assert (await client.get("/ready")).status_code == 200

            exec_deg = f"exec-deg-{new_uuid7_str()[-6:]}"
            await broker.publish_event(
                exec_deg, {"event_id": "e2", "kind": "loop_completed", "msg": "in-mem"}
            )
            assert [ev["event_id"] async for ev in broker.subscribe_events(exec_deg)] == ["e2"]

            # Restore Redis -> clean recovery
            proxy.restore()
            _, tok2 = await lock.acquire_async(thread_id=thread_id, user_id="u-rec", ttl_seconds=30)
            assert await lock.release_async(thread_id=thread_id, user_id="u-rec", token=tok2)
            _, rec_frames = await _post_and_stream_turn(client, hdrs, ws_id, thread_id, "Recovered")
            assert rec_frames[-1]["event"] == "turn_completed"
            await asyncio.gather(*list(app.state.assistant_turn_tasks), return_exceptions=True)
            assert (await redis_cli.get(f"lock:thread:{thread_id}")) is None
    finally:
        await redis_cli.aclose()
        await proxy.aclose()
        clear_trace_context()


@pytest.mark.asyncio
@pytest.mark.story("AD17-04")
async def test_transient_pg18_outage_emits_rfc9457_or_degrades_and_recovers(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cut TCP proxy to PG18 socket: verify strict raise, fallback, RFC 9457, and recovery."""
    proxy = ToggleableTcpProxy(unix_path=isolated_worker_pg18_env.pg_sock_dir / ".s.PGSQL.5432")
    proxy_port = await proxy.start()
    proxy_pg_url = (
        f"postgresql+asyncpg://{PG_CREDS}@127.0.0.1:{proxy_port}/"
        f"{isolated_worker_pg18_env.app_db_name}?ssl=disable"
    )
    monkeypatch.setenv("DATABASE_URL", proxy_pg_url)
    configure_test_app_env(monkeypatch, key_prefix="ad1704-pg", use_cassette=True)

    pooled_engine = create_async_engine(
        proxy_pg_url,
        pool_size=2,
        max_overflow=0,
        pool_pre_ping=True,
        connect_args={"timeout": 1.5, "ssl": False},
    )
    session_maker = async_sessionmaker(pooled_engine, expire_on_commit=False)
    strict_store = SqlReflexiveSessionStore(session_maker, strict_sql=True)
    degraded_store = SqlReflexiveSessionStore(session_maker, strict_sql=False)
    expires_utc = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    try:
        app = create_app()
        assert app.dependency_overrides == {}
        client_tr = ASGITransport(app=app, raise_app_exceptions=False)
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=client_tr, base_url="http://pg") as client,
        ):
            hdrs, ws_id, _ = await bootstrap_assistant_workspace(
                client, slug_suffix="pg-out", llm_port=None
            )
            exec_base = f"exec-pg-base-{new_uuid7_str()[-6:]}"
            await _save_and_check_session(strict_store, exec_base, ws_id, "baseline", expires_utc)
            sess_sql = "SELECT COUNT(*) FROM reflexive_execution_sessions"
            pre_count = await scalar_count(pooled_engine, sess_sql)

            await proxy.cut()
            with pytest.raises((OSError, SQLAlchemyError, TimeoutError)):
                await _save_and_check_session(
                    strict_store, f"exec-pg-fail-{new_uuid7_str()[-6:]}", ws_id, "fail", expires_utc
                )
            with pytest.raises((OSError, SQLAlchemyError, TimeoutError)):
                await strict_store.load_session_record(exec_base)

            deg_id = f"exec-pg-deg-{new_uuid7_str()[-6:]}"
            await _save_and_check_session(degraded_store, deg_id, ws_id, "degraded", expires_utc)

            m_url = "/api/v1/settings/ai-models/mappings"
            assert_rfc9457_error(await client.get(m_url, headers=hdrs), (500, 503))
            assert (await client.get("/api/v1/health")).status_code == 200
            assert (await client.get("/ready")).status_code == 200

            proxy.restore()
            rec_id = f"exec-pg-rec-{new_uuid7_str()[-6:]}"
            await _save_and_check_session(strict_store, rec_id, ws_id, "recovered", expires_utc)
            assert (await client.get(m_url, headers=hdrs)).status_code == 200
            assert await scalar_count(pooled_engine, sess_sql) == pre_count + 1
    finally:
        await pooled_engine.dispose()
        await proxy.aclose()
        clear_trace_context()


@pytest.mark.asyncio
@pytest.mark.story("AD17-04")
async def test_llm_timeout_and_late_response_fencing_recovers_pg18_redis(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    isolated_worker_redis_env: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify HTTP SSE idle timeout + cassette deadline fence late tokens and recover cleanly."""
    configure_test_app_env(monkeypatch, key_prefix="ad1704-llm", use_cassette=False)
    monkeypatch.setenv("ORCIA_LLM_STREAM_IDLE_TIMEOUT_S", "0.25")
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    redis_probe = aioredis.from_url(isolated_worker_redis_env, decode_responses=True)
    late_release_gate, late_write_done = asyncio.Event(), asyncio.Event()

    async def _llm_http(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            body = await read_http_body(reader)
            writer.write(
                b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n"
                b"Cache-Control: no-cache\r\nConnection: close\r\n\r\n"
            )
            if "RECOVERY_OK" in body:
                writer.write(
                    b'data: {"choices":[{"delta":{"content":"Clean-Recovery"}}],'
                    b'"usage":{"prompt_tokens":8,"completion_tokens":4}}\n\ndata: [DONE]\n\n'
                )
                await writer.drain()
                return
            writer.write(b'data: {"choices":[{"delta":{"content":"Partial "}}]}\n\n')
            await writer.drain()
            await asyncio.wait_for(late_release_gate.wait(), timeout=5.0)
            writer.write(b'data: {"choices":[{"delta":{"content":"LATE_POISON_TOKEN"}}]}\n\n')
            writer.write(b"data: [DONE]\n\n")
            with contextlib.suppress(Exception):
                await writer.drain()
        except Exception:
            pass
        finally:
            late_write_done.set()
            writer.close()

    server = await asyncio.start_server(_llm_http, "127.0.0.1", 0)
    port = int(server.sockets[0].getsockname()[1])
    try:
        app = create_app()
        assert app.dependency_overrides == {}
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://llm-to") as client,
        ):
            hdrs, ws_id, thread_id = await bootstrap_assistant_workspace(
                client, slug_suffix="llm-to", llm_port=port
            )
            to_turn_id, frames_a = await _post_and_stream_turn(
                client, hdrs, ws_id, thread_id, "STALL_TIMEOUT"
            )
            assert frames_a[-1]["event"] == "stream_error"
            assert frames_a[-1]["data"]["error_code"] == "ERR_UPSTREAM_TIMEOUT"
            assert frames_a[-1]["data"]["status"] == 504

            late_release_gate.set()
            await asyncio.wait_for(late_write_done.wait(), timeout=2.0)
            await asyncio.gather(*list(app.state.assistant_turn_tasks), return_exceptions=True)

            assert '"status": "ERROR"' in str(
                await redis_probe.get(f"orcia:assistant:turn:{to_turn_id}")
            )
            rows = await redis_probe.xrange(f"orcia:assistant:turn:stream:{to_turn_id}") or []
            assert not _has_forbidden_stream_payload(rows, "LATE_POISON_TOKEN")
            assert (await redis_probe.get(f"lock:thread:{thread_id}")) is None
            assert await scalar_count(engine, _MSG_SQL, tid=to_turn_id) == 0

            # Part B: $0 SlowCassetteStreamingAdapter cross-worker stop + late continuation fencing
            reg = RedisAssistantTurnRegistry(redis_client=redis_probe)
            lim = RedisAssistantRateLimiter(redis_client=redis_probe)
            tlock = RedisThreadTurnLock(redis_client=redis_probe)
            cas_started, cas_release_gate = asyncio.Event(), asyncio.Event()
            cas_turn_id = new_uuid7_str()
            _, cas_lock_tok = await tlock.acquire_async(
                thread_id=thread_id, user_id="u-cas", ttl_seconds=30
            )
            cas_rec = AssistantTurnRecord(
                turn_id=cas_turn_id,
                workspace_id=ws_id,
                user_id="u-cas",
                status="RUNNING",
                user_prompt="Cassette stop fencing",
                assembled_system_prompt="sys",
                trace_id=TRACE_ID,
                thread_id=thread_id,
                thread_lock_token=cas_lock_tok,
            )
            await reg.register_turn(cas_rec, ttl_seconds=300)
            lease_tok = await lim.acquire_concurrency_slot("u-cas", limit=5, ttl_seconds=60)
            assert lease_tok is not None
            cas_ep = LlmEndpointConfig(
                provider="cassette",
                model_name="slow-cas",
                endpoint_uri="http://localhost",
                auth_mode="none",
            )
            producer_task: asyncio.Task[None] | None = None
            try:
                adapter = SlowCassetteStreamingAdapter(
                    started_event=cas_started, release_gate=cas_release_gate
                )
                producer_task = asyncio.create_task(
                    execute_turn_producer_task(
                        registry=reg,
                        rate_limiter=lim,
                        initial_record=cas_rec,
                        lease_token=lease_tok,
                        liveness_ttl_s=5,
                        t0=0.0,
                        default_thinking="",
                        fallback_response_text=None,
                        ep=cas_ep,
                        http_client_getter=lambda: app.state.http_client,
                        messages_builder=lambda: [{"role": "user", "content": "slow"}],
                        tools_builder=lambda: [],
                        conversation_history_count=0,
                        folder_pinned_notes=None,
                        llm_port=adapter,
                        user_email=None,
                        user_display_name=None,
                        audit_ledger_sink=None,
                        locale="en",
                        instance="/api/v1/assistant/turns",
                        thread_lock=tlock,
                        thread_messages_repo=SqlAssistantThreadMessagesRepository(engine=engine),
                    )
                )
                await asyncio.wait_for(cas_started.wait(), timeout=2.0)
                await reg.request_stop(cas_turn_id, stopped_by_user_id="u-cas")
                await producer_task
                cas_release_gate.set()
                await asyncio.sleep(0.02)
                final_cas = await reg.get_turn_by_id(cas_turn_id)
                assert final_cas is not None and final_cas.status == "STOPPED"
                cas_skey = f"orcia:assistant:turn:stream:{cas_turn_id}"
                cas_rows = await redis_probe.xrange(cas_skey) or []
                cas_tail = str((cas_rows[-1][1] or {}).get("payload", "")) if cas_rows else ""
                assert '"event": "turn_stopped"' in cas_tail
                assert not _has_forbidden_stream_payload(cas_rows, "DETERMINISTIC_ACK")
                assert (await redis_probe.get(f"lock:thread:{thread_id}")) is None
                asst_sql = f"{_MSG_SQL} AND role = 'assistant'"
                assert await scalar_count(engine, asst_sql, tid=cas_turn_id) == 0
            finally:
                cas_release_gate.set()
                if producer_task is not None:
                    if not producer_task.done():
                        producer_task.cancel()
                    await asyncio.gather(producer_task, return_exceptions=True)

            # Part C: Clean subsequent turn on same thread recovers and persists to PG18
            ok_turn_id, ok_frames = await _post_and_stream_turn(
                client, hdrs, ws_id, thread_id, "RECOVERY_OK"
            )
            assert ok_frames[-1]["event"] == "turn_completed"
            assert ok_frames[-1]["data"]["response_text"] == "Clean-Recovery"
            await asyncio.gather(*list(app.state.assistant_turn_tasks), return_exceptions=True)
            assert await scalar_count(engine, asst_sql, tid=ok_turn_id) == 1
    finally:
        late_release_gate.set()
        server.close()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(server.wait_closed(), timeout=2.0)
        await redis_probe.aclose()
        await engine.dispose()
        clear_trace_context()
