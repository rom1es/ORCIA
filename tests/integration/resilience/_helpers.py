"""Shared PG18 seeding and SQL assertion helpers for `tests/integration/resilience/`."""

from __future__ import annotations

import asyncio
import contextlib
import json
import socket
from collections.abc import AsyncIterator, Generator
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
import uvicorn
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine
from tests.integration._shared_pg18_seeds_fixture import seed_org_workspace_admin

from orcia_core.orchestration._internal.sql_repository import SqlOrchestrationRepository
from orcia_core.orchestration._internal.uow import DbosSqlAlchemyUnitOfWork
from orcia_core.orchestration.models import WorkflowRunStatus
from orcia_core.ports.llm_streaming_port import ContentDelta, LlmStreamRequest, LlmTypedStreamEvent
from orcia_core.testing.cassette_llm import DeterministicCassetteLlmStreamingAdapter
from orcia_kernel.ids import new_uuid7_str

TRACE_ID = "4bf92f3577b34da6a3ce929d0e0e4736"


async def seed_resilience_run(
    async_url: str,
    engine: AsyncEngine,
    *,
    slug_suffix: str,
    status: WorkflowRunStatus = "INITIALIZED",
    trigger_idempotency_key: str | None = None,
) -> tuple[str, str, str]:
    """Seed org, workspace, admin, workflow definition, and workflow run on PG18."""
    seeded = await seed_org_workspace_admin(
        async_url,
        org_slug=f"ent-res-{slug_suffix}",
        workspace_slug=f"ws-res-{slug_suffix}",
        admin_email=f"admin-res-{slug_suffix}@orcia.test",
    )
    wf_def_id, run_id = new_uuid7_str(), new_uuid7_str()
    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                "INSERT INTO workflow_definitions (id, workspace_id, uri, version, sha256) "
                "VALUES (CAST(:id AS uuid), CAST(:ws AS uuid), :uri, '1.0.0', :sha)"
            ),
            {
                "id": wf_def_id,
                "ws": seeded.workspace_id,
                "uri": f"orcia://res/{slug_suffix}",
                "sha": "b" * 64,
            },
        )
    uow = DbosSqlAlchemyUnitOfWork.from_engine(engine)
    await SqlOrchestrationRepository(uow).upsert_workflow_run(
        run_id=run_id,
        run_key=f"run-res-{slug_suffix}-{run_id[-6:]}",
        workspace_id=seeded.workspace_id,
        workflow_def_id=wf_def_id,
        parent_run_id=None,
        parent_step_execution_id=None,
        root_run_id=run_id,
        nesting_depth=0,
        execution_regime="INTERACTIVE_COACHING",
        criticality="STANDARD",
        trigger_id=None,
        trigger_idempotency_key=trigger_idempotency_key,
        status=status,
        initiated_by_user_id=seeded.admin_user_id,
        execution_identity_mode="passthrough",
        budget_max_usd=10.0,
    )
    return seeded.workspace_id, seeded.admin_user_id, run_id


async def scalar_count(engine: AsyncEngine, sql_text: str, **params: object) -> int:
    """Return a single integer `COUNT(*)` query result from PG18."""
    async with engine.connect() as conn:
        return int((await conn.execute(sa.text(sql_text), params)).scalar_one())


async def group_counts(engine: AsyncEngine, sql_text: str, **params: object) -> dict[str, int]:
    """Return a `{key: count}` mapping from a grouped PG18 query."""
    async with engine.connect() as conn:
        rows = (await conn.execute(sa.text(sql_text), params)).all()
        return {str(row[0]): int(row[1]) for row in rows}


async def fetch_outbox_states(engine: AsyncEngine, run_id: str) -> list[tuple[str, int]]:
    """Return `(status, attempts)` rows for `run_id` from `domain_events_outbox`."""
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                sa.text(
                    "SELECT status, attempts FROM domain_events_outbox "
                    "WHERE run_id = CAST(:rid AS uuid)"
                ),
                {"rid": run_id},
            )
        ).all()
        return [(str(r[0]), int(r[1])) for r in rows]


def parse_sse_frames(raw_text: str) -> list[dict[str, Any]]:
    """Parse raw `text/event-stream` response text into structured frame dicts."""
    frames: list[dict[str, Any]] = []
    cur: dict[str, Any] = {}
    for line in raw_text.splitlines():
        if not line.strip():
            if cur:
                frames.append(cur)
                cur = {}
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


class ToggleableTcpProxy:
    """In-process loopback TCP proxy for worker-isolated Redis/PG18 transient outage testing."""

    def __init__(
        self,
        *,
        target_host: str | None = None,
        target_port: int | None = None,
        unix_path: Path | None = None,
    ) -> None:
        if unix_path is None and (target_host is None or target_port is None):
            raise ValueError("Provide either unix_path or (target_host, target_port).")
        self._target_host = target_host
        self._target_port = target_port
        self._unix_path = unix_path
        self._enabled = True
        self._server: asyncio.AbstractServer | None = None
        self.port: int = 0
        self._active_writers: set[asyncio.StreamWriter] = set()
        self._client_tasks: set[asyncio.Task[None]] = set()

    async def start(self) -> int:
        """Start listening on `127.0.0.1:0` and return the bound ephemeral port."""
        self._server = await asyncio.start_server(self._handle_client, "127.0.0.1", 0)
        self.port = int(self._server.sockets[0].getsockname()[1])
        return self.port

    async def cut(self) -> None:
        """Disable forwarding and sever all active upstream/downstream sockets immediately."""
        self._enabled = False
        for writer in list(self._active_writers):
            with contextlib.suppress(Exception):
                writer.transport.abort() if writer.transport is not None else writer.close()
        await asyncio.sleep(0.02)

    def restore(self) -> None:
        """Re-enable forwarding so subsequent connections reach the real backend."""
        self._enabled = True

    async def aclose(self) -> None:
        """Stop the proxy server and close all remaining active streams."""
        await self.cut()
        if self._server is not None:
            self._server.close()
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._server.wait_closed(), timeout=2.0)
        tasks = [t for t in self._client_tasks if not t.done()]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _handle_client(
        self, client_reader: asyncio.StreamReader, client_writer: asyncio.StreamWriter
    ) -> None:
        task = asyncio.current_task()
        if task is not None:
            self._client_tasks.add(task)
        try:
            if not self._enabled:
                with contextlib.suppress(Exception):
                    client_writer.close()
                return
            upstream_reader: asyncio.StreamReader
            upstream_writer: asyncio.StreamWriter
            try:
                if self._unix_path is not None:
                    upstream_reader, upstream_writer = await asyncio.wait_for(
                        asyncio.open_unix_connection(str(self._unix_path)), timeout=2.0
                    )
                else:
                    assert self._target_host is not None and self._target_port is not None
                    upstream_reader, upstream_writer = await asyncio.wait_for(
                        asyncio.open_connection(self._target_host, self._target_port), timeout=2.0
                    )
            except Exception:
                with contextlib.suppress(Exception):
                    client_writer.close()
                return
            if not self._enabled:
                for w in (client_writer, upstream_writer):
                    with contextlib.suppress(Exception):
                        w.close()
                return
            self._active_writers.update((client_writer, upstream_writer))
            try:
                await asyncio.gather(
                    self._pipe(client_reader, upstream_writer),
                    self._pipe(upstream_reader, client_writer),
                    return_exceptions=True,
                )
            finally:
                for w in (client_writer, upstream_writer):
                    self._active_writers.discard(w)
                    with contextlib.suppress(Exception):
                        w.close()
        finally:
            if task is not None:
                self._client_tasks.discard(task)

    async def _pipe(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            while self._enabled:
                chunk = await reader.read(65536)
                if not chunk or not self._enabled:
                    break
                writer.write(chunk)
                await writer.drain()
        except (OSError, asyncio.CancelledError, RuntimeError):
            pass
        finally:
            with contextlib.suppress(Exception):
                writer.close()


async def bootstrap_assistant_workspace(
    client: AsyncClient, *, slug_suffix: str, llm_port: int | None
) -> tuple[dict[str, str], str, str]:
    """Bootstrap Day-0 admin, BU, workspace, optional loopback AI model, and assistant thread."""
    boot = await client.post(
        "/api/v1/bootstrap/welcome-setup/first-admin",
        json={
            "email": f"admin-{slug_suffix}@orcia.io",
            "display_name": f"Admin {slug_suffix}",
            "password": f"Orcia!{slug_suffix}-Secure01",  # pragma: allowlist secret
            "orcia_env": "local",
        },
    )
    assert boot.status_code == 200, boot.text
    headers = {"Authorization": f"Bearer {boot.json()['access_token']}"}
    bu_res = await client.post(
        "/api/v1/org-units",
        headers=headers,
        json={"name": f"BU {slug_suffix}", "slug": f"bu-{slug_suffix}", "kind": "BU"},
    )
    assert bu_res.status_code in (200, 201), bu_res.text
    ws_res = await client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={
            "name": f"WS {slug_suffix}",
            "slug": f"ws-{slug_suffix}",
            "owner_org_unit_id": bu_res.json()["id"],
        },
    )
    assert ws_res.status_code in (200, 201), ws_res.text
    ws_id = str(ws_res.json()["id"])
    if llm_port is not None:
        model_res = await client.post(
            "/api/v1/settings/ai-models/mappings",
            headers=headers,
            json={
                "scope_level": "WORKSPACE",
                "scope_id": ws_id,
                "display_name": f"Loopback {slug_suffix}",
                "inference_tier": "medium",
                "effort": "balanced",
                "provider_slug": "openai",
                "model_family": "OpenAI",
                "model_name": f"loopback-{slug_suffix}",
                "endpoint_uri": f"http://127.0.0.1:{llm_port}/v1",
                "auth_mode": "none_local",
                "protocol_mode": "openai_compatible",
                "usage": "chat",
            },
        )
        assert model_res.status_code in (200, 201), model_res.text
    thread_res = await client.post(
        "/api/v1/assistant/threads",
        headers=headers,
        json={"workspace_id": ws_id, "title": f"Thread {slug_suffix}"},
    )
    assert thread_res.status_code in (200, 201), thread_res.text
    return headers, ws_id, str(thread_res.json()["thread_id"])


def configure_test_app_env(
    monkeypatch: pytest.MonkeyPatch, *, key_prefix: str, use_cassette: bool
) -> None:
    """Configure deterministic local env vars for multi-worker or loopback resilience apps."""
    for key, val in (
        ("ORCIA_ENV", "local"),
        ("ORCIA_USE_CASSETTE_LLM", "true" if use_cassette else "false"),
        ("ORCIA_LLM_ALLOWED_PRIVATE_HOSTS", "127.0.0.1"),
        ("ORCIA_JWT_SIGNING_SECRET", f"orcia-{key_prefix}-jwt-val-000001"),
        ("ORCIA_PASSTHROUGH_MASTER_KEY", f"orcia-{key_prefix}-vault-val-000001"),
        ("ORCIA_ASSISTANT_LIVENESS_TTL_S", "5"),
    ):
        monkeypatch.setenv(key, val)


class SlowCassetteStreamingAdapter(DeterministicCassetteLlmStreamingAdapter):
    """`$0` DeterministicCassette subclass pausing mid-stream for cross-worker stop fencing."""

    def __init__(self, *, started_event: asyncio.Event, release_gate: asyncio.Event) -> None:
        super().__init__()
        self._started_event = started_event
        self._release_gate = release_gate

    async def stream_chat_events(
        self, request: LlmStreamRequest
    ) -> AsyncIterator[LlmTypedStreamEvent]:
        yield ContentDelta(delta="Cassette-start ", accumulated_text="Cassette-start ")
        self._started_event.set()
        await asyncio.wait_for(self._release_gate.wait(), timeout=5.0)
        async for ev in super().stream_chat_events(request):
            yield ev


async def read_http_body(reader: asyncio.StreamReader) -> str:
    """Read an HTTP/1.1 request header block and body from a loopback `StreamReader`."""
    hdrs = await reader.readuntil(b"\r\n\r\n")
    clen = next(
        (
            int(ln.split(":", 1)[1].strip())
            for ln in hdrs.decode("latin-1").splitlines()
            if ln.lower().startswith("content-length:")
        ),
        0,
    )
    return (await reader.readexactly(clen) if clen else b"").decode("utf-8", "replace")


def assert_rfc9457_error(resp: Any, expected_statuses: tuple[int, ...]) -> None:
    """Assert HTTP response uses RFC 9457 `application/problem+json` without traceback leaks."""
    assert resp.status_code in expected_statuses, resp.text
    assert resp.headers.get("content-type", "").startswith("application/problem+json")
    body = resp.json()
    assert body["status"] == resp.status_code
    assert body["error_code"] and body["trace_id"]
    assert "Traceback" not in resp.text


class _NoSignalUvicornServer(uvicorn.Server):
    @contextlib.contextmanager
    def capture_signals(self) -> Generator[None, None, None]:
        yield


@contextlib.asynccontextmanager
async def run_uvicorn_test_server(app: FastAPI) -> AsyncIterator[str]:
    """Serve an already-started FastAPI `app` on an ephemeral `127.0.0.1` TCP port for live SSE."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    sock.listen(128)
    sock.setblocking(False)
    port = int(sock.getsockname()[1])
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", lifespan="off")
    server = _NoSignalUvicornServer(config)
    serve_task = asyncio.create_task(server.serve(sockets=[sock]))
    try:
        while not server.started:
            if serve_task.done():
                serve_task.result()
            await asyncio.sleep(0.01)
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(serve_task, timeout=3.0)
        if not serve_task.done():
            serve_task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await serve_task
        with contextlib.suppress(OSError):
            sock.close()
