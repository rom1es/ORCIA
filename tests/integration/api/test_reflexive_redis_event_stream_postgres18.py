"""Layer 2 PG18 + Redis 7.4 tests for `ReflexiveEventStreamBroker` (`redis_event_stream.py`)."""

from __future__ import annotations

import asyncio
import json
import socket
from collections.abc import Awaitable, Callable
from typing import cast

import pytest
import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.agents import ReflexiveEventStreamBroker, SqlReflexiveSessionStore
from orcia_kernel.ids import new_uuid7_str


def _reserve_closed_local_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.mark.asyncio
async def test_reflexive_redis_event_stream_publish_reload_and_pg18_snapshot_sync(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    isolated_worker_redis_env: str,
) -> None:
    """Verify Redis 7.4 list/TTL/PubSub fan-out, restart reload, and PG18 snapshot sync."""
    exec_id = f"exec-redis-{new_uuid7_str()}"
    hist_key = f"orcia:reflexive:history:{exec_id}"
    chan_key = f"orcia:reflexive:trace:{exec_id}"
    redis_url = isolated_worker_redis_env

    rd_probe = aioredis.from_url(redis_url, decode_responses=True)
    pubsub = rd_probe.pubsub()
    await pubsub.subscribe(chan_key)
    # Drain initial subscribe confirmation frame
    await asyncio.wait_for(pubsub.get_message(timeout=2.0), timeout=3.0)

    writer = ReflexiveEventStreamBroker(redis_url=redis_url)
    events = [
        {"event_id": "ev-1", "kind": "group_header", "group_title": "Analyse Redis"},
        {"event_id": "ev-2", "kind": "answer_token_delta", "delta_text": "Ligne 1\nLigne 2"},
        {"event_id": "ev-3", "kind": "write_preview_requested", "write_preview_id": "prev-1"},
        {"event_id": "ev-4", "kind": "loop_completed"},
    ]
    for ev in events:
        await writer.publish_event(exec_id, ev)

    # Assert real Redis 7.4 history list, TTL, and Pub/Sub messages
    stored_raw = await rd_probe.lrange(hist_key, 0, -1)
    assert len(stored_raw) == 4
    ttl_s = await rd_probe.ttl(hist_key)
    assert 0 < ttl_s <= 86_400

    published_kinds: list[str] = []
    for _ in range(4):
        msg = await asyncio.wait_for(
            pubsub.get_message(ignore_subscribe_messages=True, timeout=2.0),
            timeout=3.0,
        )
        assert msg is not None
        published_kinds.append(json.loads(msg["data"])["kind"])
    assert published_kinds == [
        "group_header",
        "answer_token_delta",
        "write_preview_requested",
        "loop_completed",
    ]
    await pubsub.unsubscribe(chan_key)
    await cast(Callable[[], Awaitable[None]], pubsub.aclose)()

    # Fresh broker (simulating API restart) reloads buffered events from Redis 7.4
    restarted_broker = ReflexiveEventStreamBroker(redis_url=redis_url)
    reloaded = [ev async for ev in restarted_broker.subscribe_events(exec_id)]
    assert [ev["event_id"] for ev in reloaded] == ["ev-1", "ev-2", "ev-3", "ev-4"]
    assert reloaded[1]["delta_text"] == "Ligne 1\nLigne 2"

    # Persist session snapshot in PG18 and verify snapshot hydration when Redis cache is evicted
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        session_maker = async_sessionmaker(engine, expire_on_commit=False)
        store = SqlReflexiveSessionStore(session_maker=session_maker, strict_sql=True)
        await store.save_session_record(
            exec_id,
            workspace_id=None,
            actor_slug="assistant-agent",
            orchestration_mode="reflexive",
            effort_level="standard",
            status="COMPLETED",
            snapshot_payload={"execution_id": exec_id, "trace_events": events},
            expires_at_utc="2099-01-01T00:00:00+00:00",
        )
        await rd_probe.delete(hist_key)
        pg_record = await store.load_session_record(exec_id)
        assert pg_record is not None

        pg_rehydrated_broker = ReflexiveEventStreamBroker(redis_url=redis_url)
        pg_rehydrated_broker.sync_history_from_snapshot(exec_id, pg_record["trace_events"])
        rehydrated = [ev async for ev in pg_rehydrated_broker.subscribe_events(exec_id)]
        assert [ev["kind"] for ev in rehydrated] == [
            "group_header",
            "answer_token_delta",
            "write_preview_requested",
            "loop_completed",
        ]
    finally:
        await engine.dispose()
        await rd_probe.aclose()


@pytest.mark.asyncio
async def test_reflexive_redis_event_stream_degraded_redis_fallback() -> None:
    """Verify unreachable Redis degrades gracefully without breaking publish or history load."""
    closed_port = _reserve_closed_local_port()
    broker = ReflexiveEventStreamBroker(redis_url=f"redis://127.0.0.1:{closed_port}/0")
    exec_id = f"exec-degraded-{new_uuid7_str()}"

    await broker.publish_event(exec_id, {"event_id": "d-1", "kind": "loop_completed"})
    # In-memory buffer remains intact even when Redis publish degrades
    streamed = [ev async for ev in broker.subscribe_events(exec_id)]
    assert streamed == [{"event_id": "d-1", "kind": "loop_completed"}]

    # Unbuffered execution triggers `_load_redis_history` degraded fallback returning `[]`
    assert await broker._load_redis_history(f"missing-{new_uuid7_str()}") == []
