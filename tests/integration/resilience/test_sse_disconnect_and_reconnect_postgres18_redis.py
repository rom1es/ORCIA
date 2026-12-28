"""L2 SSE mid-stream drop & cursor/Last-Event-ID reconnect tests on PG18 + Redis (`REQ-10`)."""

from __future__ import annotations

import asyncio
import contextlib
import json
from typing import Any

import pytest
import redis.asyncio as aioredis
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.integration.resilience._helpers import (
    bootstrap_assistant_workspace,
    configure_test_app_env,
    parse_sse_frames,
    read_http_body,
    run_uvicorn_test_server,
    scalar_count,
)

from orcia_api.main import create_app
from orcia_core.observability.logging import clear_trace_context

_TERMINAL_EVENTS = frozenset({"turn_completed", "turn_stopped", "stream_error"})


async def _read_sse_until(
    client: AsyncClient,
    url: str,
    *,
    headers: dict[str, str],
    params: dict[str, str] | None = None,
    stop_token_count: int | None = None,
) -> list[dict[str, Any]]:
    """Consume live TCP SSE frames and abort mid-stream once `stop_token_count` is reached."""
    frames: list[dict[str, Any]] = []
    cur: dict[str, Any] = {}
    token_seen = 0
    async with client.stream("GET", url, headers=headers, params=params) as resp:
        assert resp.status_code == 200
        async for line in resp.aiter_lines():
            if not line.strip():
                if cur:
                    frames.append(cur)
                    ev = cur.get("event")
                    if ev == "token_delta":
                        token_seen += 1
                    cur = {}
                    if stop_token_count is not None and token_seen >= stop_token_count:
                        break
                    if ev in _TERMINAL_EVENTS:
                        break
                continue
            if line.startswith("id:"):
                cur["id"] = line[3:].strip()
            elif line.startswith("event:"):
                cur["event"] = line[6:].strip()
            elif line.startswith("data:"):
                cur["data"] = json.loads(line[5:].strip())
    if cur:
        frames.append(cur)
    return frames


@pytest.mark.asyncio
@pytest.mark.story("AD17-04")
async def test_sse_mid_stream_client_drop_and_after_cursor_reconnect_monotonic_pg18_redis(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    isolated_worker_redis_env: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Abort live TCP SSE mid-turn, reconnect via `?after=cursor` on peer worker, assert parity."""
    configure_test_app_env(monkeypatch, key_prefix="ad1704-drop", use_cassette=False)
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    redis_probe = aioredis.from_url(isolated_worker_redis_env, decode_responses=True)
    gate_continue = asyncio.Event()

    async def _llm_http(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            _ = await read_http_body(reader)
            writer.write(
                b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n"
                b"Cache-Control: no-cache\r\nConnection: close\r\n\r\n"
            )
            writer.write(b'data: {"choices":[{"delta":{"content":"Chunk-1 "}}]}\n\n')
            writer.write(b'data: {"choices":[{"delta":{"content":"Chunk-2 "}}]}\n\n')
            await writer.drain()
            await asyncio.wait_for(gate_continue.wait(), timeout=6.0)
            writer.write(b'data: {"choices":[{"delta":{"content":"Chunk-3 "}}]}\n\n')
            writer.write(
                b'data: {"choices":[{"delta":{"content":"Chunk-4"}}],'
                b'"usage":{"prompt_tokens":18,"completion_tokens":12}}\n\n'
                b"data: [DONE]\n\n"
            )
            await writer.drain()
        except Exception:
            pass
        finally:
            writer.close()

    server = await asyncio.start_server(_llm_http, "127.0.0.1", 0)
    port = int(server.sockets[0].getsockname()[1])
    try:
        app1, app2 = create_app(), create_app()
        assert app1.dependency_overrides == {} and app2.dependency_overrides == {}
        async with (
            app1.router.lifespan_context(app1),
            app2.router.lifespan_context(app2),
            run_uvicorn_test_server(app1) as url1,
            run_uvicorn_test_server(app2) as url2,
            AsyncClient(base_url=url1, timeout=15.0) as c1,
            AsyncClient(base_url=url2, timeout=15.0) as c2,
        ):
            hdrs, ws_id, thread_id = await bootstrap_assistant_workspace(
                c1, slug_suffix="sse-drop", llm_port=port
            )
            start_resp = await c1.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={"workspace_id": ws_id, "thread_id": thread_id, "user_prompt": "SSE drop"},
            )
            assert start_resp.status_code == 202, start_resp.text
            turn_id = str(start_resp.json()["turn_id"])

            first_half = await _read_sse_until(
                c1, f"/api/v1/assistant/turns/{turn_id}/stream", headers=hdrs, stop_token_count=2
            )
            assert sum(1 for f in first_half if f["event"] == "token_delta") == 2
            assert not any(f["event"] in _TERMINAL_EVENTS for f in first_half)
            drop_cursor = str(first_half[-1]["id"])
            drop_seq = int(first_half[-1]["data"]["seq"])

            gate_continue.set()
            reconnected = await _read_sse_until(
                c2,
                f"/api/v1/assistant/turns/{turn_id}/stream",
                headers=hdrs,
                params={"after": drop_cursor},
            )
            assert reconnected, "Expected trailing frames after reconnect cursor"
            reconn_seqs = [int(f["data"]["seq"]) for f in reconnected]
            assert all(seq > drop_seq for seq in reconn_seqs)
            assert reconn_seqs == sorted(set(reconn_seqs))
            assert not ({str(f["id"]) for f in first_half} & {str(f["id"]) for f in reconnected})
            assert sum(1 for f in reconnected if f["event"] in _TERMINAL_EVENTS) == 1
            assert reconnected[-1]["event"] == "turn_completed"

            cold_frames = parse_sse_frames(
                (await c2.get(f"/api/v1/assistant/turns/{turn_id}/stream", headers=hdrs)).text
            )
            stitched = first_half + reconnected
            stitched_seqs = [int(f["data"]["seq"]) for f in stitched]
            assert stitched_seqs == sorted(set(stitched_seqs))
            assert [f["id"] for f in stitched] == [f["id"] for f in cold_frames]
            assert stitched_seqs == [int(f["data"]["seq"]) for f in cold_frames]
            combined_text = "".join(
                str(f["data"].get("delta_text") or "")
                for f in stitched
                if f["event"] == "token_delta"
            )
            assert combined_text == "Chunk-1 Chunk-2 Chunk-3 Chunk-4"

            terminal_cursor = str(reconnected[-1]["id"])
            tail = parse_sse_frames(
                (
                    await c2.get(
                        f"/api/v1/assistant/turns/{turn_id}/stream",
                        headers=hdrs,
                        params={"after": terminal_cursor},
                    )
                ).text
            )
            assert tail == []

            for task in list(app1.state.assistant_turn_tasks):
                await asyncio.gather(task, return_exceptions=True)
            assert (await redis_probe.get(f"lock:thread:{thread_id}")) is None
            assert (
                await scalar_count(
                    engine,
                    "SELECT COUNT(*) FROM assistant_thread_messages "
                    "WHERE turn_id = CAST(:tid AS uuid) AND role = 'assistant'",
                    tid=turn_id,
                )
                == 1
            )
    finally:
        gate_continue.set()
        server.close()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(server.wait_closed(), timeout=2.0)
        await redis_probe.aclose()
        await engine.dispose()
        clear_trace_context()


@pytest.mark.asyncio
@pytest.mark.story("AD17-04")
async def test_sse_last_event_id_multi_drop_reconnect_to_terminal_error_and_recovery_pg18_redis(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    isolated_worker_redis_env: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify multi-drop `Last-Event-ID` reconnects across Seg-A, Seg-B, timeout, and recovery."""
    configure_test_app_env(monkeypatch, key_prefix="ad1704-leid", use_cassette=False)
    monkeypatch.setenv("ORCIA_LLM_STREAM_IDLE_TIMEOUT_S", "1.5")
    redis_probe = aioredis.from_url(isolated_worker_redis_env, decode_responses=True)
    gate_seg_b = asyncio.Event()
    gate_stall = asyncio.Event()

    async def _llm_http(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            body = await read_http_body(reader)
            writer.write(
                b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n"
                b"Cache-Control: no-cache\r\nConnection: close\r\n\r\n"
            )
            if "HEALTHY_RECOVERY" in body:
                writer.write(
                    b'data: {"choices":[{"delta":{"content":"Recovered-OK"}}],'
                    b'"usage":{"prompt_tokens":10,"completion_tokens":4}}\n\n'
                    b"data: [DONE]\n\n"
                )
                await writer.drain()
                return
            writer.write(b'data: {"choices":[{"delta":{"content":"Seg-A "}}]}\n\n')
            await writer.drain()
            await asyncio.wait_for(gate_seg_b.wait(), timeout=5.0)
            writer.write(b'data: {"choices":[{"delta":{"content":"Seg-B "}}]}\n\n')
            await writer.drain()
            await asyncio.wait_for(gate_stall.wait(), timeout=4.0)
        except Exception:
            pass
        finally:
            writer.close()

    server = await asyncio.start_server(_llm_http, "127.0.0.1", 0)
    port = int(server.sockets[0].getsockname()[1])
    try:
        app1, app2 = create_app(), create_app()
        assert app1.dependency_overrides == {} and app2.dependency_overrides == {}
        async with (
            app1.router.lifespan_context(app1),
            app2.router.lifespan_context(app2),
            run_uvicorn_test_server(app1) as url1,
            run_uvicorn_test_server(app2) as url2,
            AsyncClient(base_url=url1, timeout=15.0) as c1,
            AsyncClient(base_url=url2, timeout=15.0) as c2,
        ):
            hdrs, ws_id, thread_id = await bootstrap_assistant_workspace(
                c1, slug_suffix="sse-leid", llm_port=port
            )
            start_resp = await c1.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "thread_id": thread_id,
                    "user_prompt": "MULTI_DROP_TIMEOUT",
                },
            )
            assert start_resp.status_code == 202
            turn_id = str(start_resp.json()["turn_id"])

            seg1 = await _read_sse_until(
                c1, f"/api/v1/assistant/turns/{turn_id}/stream", headers=hdrs, stop_token_count=1
            )
            assert any(
                f["event"] == "token_delta" and f["data"]["delta_text"] == "Seg-A " for f in seg1
            )
            cursor1 = str(seg1[-1]["id"])
            gate_seg_b.set()

            seg2 = await _read_sse_until(
                c2,
                f"/api/v1/assistant/turns/{turn_id}/stream",
                headers={**hdrs, "Last-Event-ID": cursor1},
                stop_token_count=1,
            )
            assert [f["data"]["delta_text"] for f in seg2 if f["event"] == "token_delta"] == [
                "Seg-B "
            ]
            cursor2 = str(seg2[-1]["id"])

            seg3 = await _read_sse_until(
                c1,
                f"/api/v1/assistant/turns/{turn_id}/stream",
                headers={**hdrs, "Last-Event-ID": cursor2},
            )

            stitched = seg1 + seg2 + seg3
            seqs = [int(f["data"]["seq"]) for f in stitched]
            assert seqs == sorted(set(seqs))
            assert len({str(f["id"]) for f in stitched}) == len(stitched)
            cold_frames = parse_sse_frames(
                (await c2.get(f"/api/v1/assistant/turns/{turn_id}/stream", headers=hdrs)).text
            )
            assert [f["id"] for f in stitched] == [f["id"] for f in cold_frames]
            assert sum(1 for f in stitched if f["event"] in _TERMINAL_EVENTS) == 1
            err_frame = stitched[-1]
            assert err_frame["event"] == "stream_error"
            assert err_frame["data"]["error_code"] == "ERR_UPSTREAM_TIMEOUT"
            assert err_frame["data"]["status"] == 504
            assert err_frame["data"]["trace_id"]

            for task in list(app1.state.assistant_turn_tasks):
                await asyncio.gather(task, return_exceptions=True)
            assert (await redis_probe.get(f"lock:thread:{thread_id}")) is None

            rec_resp = await c2.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "thread_id": thread_id,
                    "user_prompt": "HEALTHY_RECOVERY",
                },
            )
            assert rec_resp.status_code == 202
            rec_turn_id = str(rec_resp.json()["turn_id"])
            rec_frames = parse_sse_frames(
                (await c1.get(f"/api/v1/assistant/turns/{rec_turn_id}/stream", headers=hdrs)).text
            )
            assert rec_frames[-1]["event"] == "turn_completed"
            assert rec_frames[-1]["data"]["response_text"] == "Recovered-OK"
            for task in list(app2.state.assistant_turn_tasks):
                await asyncio.gather(task, return_exceptions=True)
            assert (await redis_probe.get(f"lock:thread:{thread_id}")) is None
    finally:
        gate_seg_b.set()
        gate_stall.set()
        server.close()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(server.wait_closed(), timeout=2.0)
        await redis_probe.aclose()
        clear_trace_context()
