"""Unit tests for aborted turn partial-text persistence, Lock V5 release & slow cassette mode."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import httpx
import pytest

from orcia_api.routers._assistant_turn_consumer import stream_assistant_turn_events
from orcia_api.routers._assistant_turn_producer import execute_turn_producer_task
from orcia_core.orchestration.redis_rate_limiter import RedisAssistantRateLimiter
from orcia_core.orchestration.redis_thread_lock import RedisThreadTurnLock
from orcia_core.orchestration.redis_turn_registry import RedisAssistantTurnRegistry
from orcia_core.ports.assistant_turn_stream_port import AssistantTurnRecord
from orcia_core.ports.llm_streaming_port import (
    ContentDelta,
    LlmEndpointConfig,
    LlmStreamRequest,
    ReasoningDelta,
)
from orcia_core.testing.cassette_llm import DeterministicCassetteLlmStreamingAdapter

REPO_ROOT = Path(__file__).resolve().parents[2]


class _FakeThreadMessagesRepo:
    def __init__(self) -> None:
        self.appended: list[dict[str, Any]] = []

    async def pg_tables_ready(self) -> bool:
        return True

    async def append_message(self, **kwargs: Any) -> dict[str, Any]:
        self.appended.append(kwargs)
        return kwargs


class _FakeOutboxEmitter:
    def __init__(self) -> None:
        self.stopped: list[dict[str, Any]] = []

    async def emit_turn_stopped(self, **kwargs: Any) -> str:
        self.stopped.append(kwargs)
        return "evt-stop-1"


class _SpyThreadLock(RedisThreadTurnLock):
    def __init__(self) -> None:
        super().__init__(None)
        self.released: list[tuple[str, str, str]] = []

    async def release_async(
        self, *, thread_id: str, user_id: str, token: str | None = None
    ) -> bool:
        self.released.append((thread_id, user_id, token or ""))
        return await super().release_async(thread_id=thread_id, user_id=user_id, token=token)


@pytest.mark.asyncio
async def test_execute_turn_producer_task_persists_partial_text_and_releases_lock_on_cancel() -> (
    None
):
    registry = RedisAssistantTurnRegistry(None)
    limiter = RedisAssistantRateLimiter(None)
    lock = _SpyThreadLock()
    _, token = await lock.acquire_async(thread_id="thr-abort-1", user_id="u-abort", ttl_seconds=60)
    assert token

    repo = _FakeThreadMessagesRepo()
    outbox = _FakeOutboxEmitter()
    rec = AssistantTurnRecord(
        turn_id="turn-abort-1",
        workspace_id="ws-abort-1",
        user_id="u-abort",
        thread_id="thr-abort-1",
        thread_lock_token=token,
        status="RUNNING",
        user_prompt="[CASSETTE_SLOW_STREAM] [CASSETTE_SLOW_STREAM_MS:500] Analyze step by step.",
        assembled_system_prompt="System prompt",
        trace_id="trace-abort-1",
    )
    await registry.register_turn(rec)
    lease = await limiter.acquire_concurrency_slot("u-abort", limit=4) or "lease-1"

    task = asyncio.create_task(
        execute_turn_producer_task(
            registry=registry,
            rate_limiter=limiter,
            initial_record=rec,
            lease_token=lease,
            liveness_ttl_s=30,
            t0=0.0,
            default_thinking="",
            fallback_response_text=None,
            ep=None,
            http_client_getter=lambda: httpx.AsyncClient(),
            messages_builder=lambda: [{"role": "user", "content": rec.user_prompt}],
            tools_builder=lambda: [],
            conversation_history_count=0,
            folder_pinned_notes=None,
            llm_port=DeterministicCassetteLlmStreamingAdapter(),
            user_email="abort@orcia.io",
            user_display_name="Abort User",
            audit_ledger_sink=None,
            locale="en",
            instance="/api/v1/assistant/turns",
            outbox_emitter=outbox,
            thread_messages_repo=repo,
            thread_lock=lock,
        )
    )

    # Wait until at least SLOW_CHUNK_01 has been emitted to Redis stream before cancelling.
    for _ in range(100):
        await asyncio.sleep(0.02)
        evts = await registry.read_events("turn-abort-1", after_cursor="0-0")
        if any("SLOW_CHUNK_01" in str(e.data) for e in evts):
            break
    else:
        task.cancel()
        raise AssertionError("SLOW_CHUNK_01 was never emitted before cancel deadline")

    await registry.request_stop("turn-abort-1", stopped_by_user_id="u-abort")
    task.cancel()
    await task

    stored = await registry.get_turn("ws-abort-1", "u-abort", "turn-abort-1")
    assert stored is not None
    assert stored.status == "STOPPED"
    assert "SLOW_CHUNK_01" in stored.streamed_text
    assert "SLOW_CHUNK_20" not in stored.streamed_text

    roles = {m["role"]: m for m in repo.appended}
    assert "user" in roles
    assert "assistant" in roles
    assert "SLOW_CHUNK_01" in roles["assistant"]["content"]
    assert len(outbox.stopped) == 1
    assert outbox.stopped[0]["turn_id"] == "turn-abort-1"
    assert lock.released == [("thr-abort-1", "u-abort", token)]

    # Verify Lock V5 is genuinely free for an immediate follow-up turn (even for a peer user).
    _, followup_token = await lock.acquire_async(
        thread_id="thr-abort-1", user_id="u-peer", ttl_seconds=60
    )
    assert followup_token

    stream_evts = [e async for e in stream_assistant_turn_events(registry, turn_id="turn-abort-1")]
    assert stream_evts[-1]["event"] == "turn_stopped"


@pytest.mark.asyncio
async def test_cassette_slow_stream_emits_first_chunk_then_cancels_cleanly() -> None:
    adapter = DeterministicCassetteLlmStreamingAdapter()
    req = LlmStreamRequest(
        endpoint=LlmEndpointConfig(
            provider="cassette",
            model_name="cassette-deterministic",
            endpoint_uri="http://localhost",
            auth_mode="none",
        ),
        messages=(
            {
                "role": "user",
                "content": "[CASSETTE_SLOW_STREAM] [CASSETTE_SLOW_STREAM_MS:20] Long reply",
            },
        ),
    )
    gen = adapter.stream_chat_events(req)
    reasoning = await gen.__anext__()
    assert isinstance(reasoning, ReasoningDelta)
    first_chunk = await gen.__anext__()
    assert isinstance(first_chunk, ContentDelta)
    assert "SLOW_CHUNK_01" in first_chunk.accumulated_text
    if isinstance(gen, AsyncGenerator):
        await gen.aclose()


def test_assistant_turn_producer_files_stay_within_300_line_cap() -> None:
    for rel in (
        "apps/api/src/orcia_api/routers/_assistant_turn_producer.py",
        "apps/api/src/orcia_api/routers/_assistant_turn_producer_tool_loop.py",
    ):
        line_count = len((REPO_ROOT / rel).read_text(encoding="utf-8").splitlines())
        assert line_count <= 300, f"{rel} has {line_count} lines (> 300 L cap)"
