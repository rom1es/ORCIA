"""L1a Unit Tests: Dramatiq Plumbing, Worker Parity, Truthful Sync & Guards (Story 1)."""

from __future__ import annotations

import ast
import asyncio
import importlib
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import dramatiq
import pytest
import yaml  # type: ignore[import-untyped]
from dramatiq.brokers.redis import RedisBroker
from dramatiq.brokers.stub import StubBroker
from fastapi import Request

import orcia_api.routers.workspace_datasources as ds_router
from orcia_api.dependencies._dramatiq_broker import (
    CODEGRAPH_INDEXER_ACTOR_NAME,
    CODEGRAPH_INDEXER_QUEUE_NAME,
    DEFAULT_INDEXING_QUEUES,
    close_api_dramatiq_broker,
    configure_api_dramatiq_broker,
    enqueue_codegraph_indexer_message,
)
from orcia_api.dependencies._lifespan_infra import shutdown_app_resources
from orcia_api.schemas.enterprise_connectors import (
    CreateWorkspaceDatasourceRequest,
    UpdateWorkspaceDatasourceRequest,
)
from orcia_core.bootstrap._internal._sql_workspace_datasources_sync import (
    compute_datasource_sync_lock_key,
)
from orcia_core.gates.tier2_sandbox import CANONICAL_DEPLOYMENT_ROLES
from orcia_core.permissions.workspace_sources_governance import WorkspaceDatasourceRecord

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_api_dramatiq_broker_selection_queues_enqueue_and_close(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-01: Test vs prod broker selection, queue declaration, message shape, and close."""
    previous_broker = dramatiq.get_broker()
    try:
        monkeypatch.setenv("ORCIA_ENV", "test")
        monkeypatch.delenv("ORCIA_API_STUB_BROKER", raising=False)
        monkeypatch.delenv("ORCIA_FORCE_REAL_RUNTIME", raising=False)
        fake_app: Any = SimpleNamespace(state=SimpleNamespace())

        stub = configure_api_dramatiq_broker(fake_app)
        assert isinstance(stub, StubBroker)
        assert fake_app.state.dramatiq_broker is stub
        for q_name in DEFAULT_INDEXING_QUEUES:
            assert q_name in stub.queues

        msg = enqueue_codegraph_indexer_message(
            workspace_id="ws-1",
            datasource_id="ds-1",
            trace_id="trace-1",
            storage_root="/tmp/graphs",
            broker=stub,
        )
        assert msg.queue_name == CODEGRAPH_INDEXER_QUEUE_NAME
        assert msg.actor_name == CODEGRAPH_INDEXER_ACTOR_NAME
        assert msg.args == ("ws-1", "ds-1", "trace-1")
        assert msg.kwargs == {"storage_root": "/tmp/graphs"}
        queued = stub.queues[CODEGRAPH_INDEXER_QUEUE_NAME].get(block=False)
        assert queued is not None

        close_api_dramatiq_broker(fake_app)
        assert fake_app.state.dramatiq_broker is None

        # VG-2: Verify shutdown_app_resources closes and clears app.state.dramatiq_broker
        closed_called = False

        class _TrackingStubBroker(StubBroker):
            def close(self) -> None:
                nonlocal closed_called
                closed_called = True

        fake_app.state.dramatiq_broker = _TrackingStubBroker()
        asyncio.run(shutdown_app_resources(fake_app, None))
        assert closed_called is True
        assert fake_app.state.dramatiq_broker is None

        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:6379/0")
        redis_broker = configure_api_dramatiq_broker(fake_app)
        try:
            assert isinstance(redis_broker, RedisBroker)
            for q_name in DEFAULT_INDEXING_QUEUES:
                assert q_name in redis_broker.queues
        finally:
            close_api_dramatiq_broker(fake_app)
    finally:
        dramatiq.set_broker(previous_broker)


def test_apps_api_has_zero_orcia_worker_imports() -> None:
    """INV-1: No module under `apps/api/src` imports `orcia_worker`."""
    api_src = REPO_ROOT / "apps" / "api" / "src"
    offenders: list[str] = []
    for py_file in api_src.rglob("*.py"):
        src = py_file.read_text(encoding="utf-8")
        if "orcia_worker" not in src:
            continue
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "orcia_worker" or alias.name.startswith("orcia_worker."):
                        offenders.append(f"{py_file}: import {alias.name}")
            elif (
                isinstance(node, ast.ImportFrom)
                and node.module
                and (node.module == "orcia_worker" or node.module.startswith("orcia_worker."))
            ):
                offenders.append(f"{py_file}: from {node.module}")
    assert offenders == []


def test_api_worker_actor_queue_parity_and_k8s_role_contracts() -> None:
    """REQ-02: API constants match `orcia_worker.indexing_worker` and K8s/role manifests."""
    worker_modules = (
        "orcia_worker.indexing_worker",
        "orcia_worker.docling_indexer",
        "orcia_worker.codegraph_indexer",
        "orcia_worker.rag_reindexer",
        "orcia_worker.broker",
    )
    preexisting = {name for name in worker_modules if name in sys.modules}
    previous_broker = dramatiq.get_broker()
    try:
        mod = importlib.import_module("orcia_worker.indexing_worker")
        probe_broker = StubBroker()
        registered = mod.register_indexing_actors(probe_broker)
        assert set(registered) == {"docling_indexer", "codegraph_indexer", "rag_reindexer"}
        assert set(probe_broker.actors.keys()) >= {
            "docling_indexer",
            "codegraph_indexer",
            "rag_reindexer",
        }
        assert CODEGRAPH_INDEXER_ACTOR_NAME in probe_broker.actors
        assert CODEGRAPH_INDEXER_QUEUE_NAME in mod.INDEXING_WORKER_QUEUES
        assert tuple(DEFAULT_INDEXING_QUEUES) == tuple(mod.INDEXING_WORKER_QUEUES)
        for q_name in mod.INDEXING_WORKER_QUEUES:
            assert q_name in probe_broker.queues
    finally:
        dramatiq.set_broker(previous_broker)
        for name in worker_modules:
            if name not in preexisting:
                sys.modules.pop(name, None)

    k8s_path = REPO_ROOT / "infra" / "k8s" / "base" / "deployment-worker-indexing.yaml"
    k8s_doc = yaml.safe_load(k8s_path.read_text(encoding="utf-8"))
    container = k8s_doc["spec"]["template"]["spec"]["containers"][0]
    assert container["args"] == [
        "dramatiq",
        "orcia_worker.indexing_worker",
        "--queues",
        "default",
        "indexing",
    ]
    indexing_role = CANONICAL_DEPLOYMENT_ROLES["worker-indexing"]
    assert indexing_role.entrypoint_command == (
        "dramatiq",
        "orcia_worker.indexing_worker",
        "--queues",
        "default",
        "indexing",
    )
    for isolated_role in ("api", "worker-orchestration", "trigger-dispatcher", "sandbox-runner"):
        assert (
            "orcia_worker.indexing_worker"
            in CANONICAL_DEPLOYMENT_ROLES[isolated_role].forbidden_modules_in_process
        )


def test_compute_datasource_sync_lock_key_64bit_bounds() -> None:
    """REQ-04: Advisory lock key is deterministic, collision-resistant, and signed 64-bit."""
    k1 = compute_datasource_sync_lock_key("0192c4e0-0000-7000-8000-000000000001")
    k1_upper = compute_datasource_sync_lock_key(" 0192C4E0-0000-7000-8000-000000000001 ")
    k2 = compute_datasource_sync_lock_key("0192c4e0-0000-7000-8000-000000000002")
    assert k1 == k1_upper
    assert k1 != k2
    assert -(2**63) <= k1 <= (2**63 - 1)
    assert -(2**63) <= k2 <= (2**63 - 1)


@pytest.mark.asyncio
async def test_purge_confined_graph_dir_idempotent_and_deleted_ds_skips_db_update(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-03: Purge tolerates missing/TOCTOU dirs; `ds_ctx is None` skips DB state update."""
    import orcia_worker.codegraph_indexer as idx_mod

    with tempfile.TemporaryDirectory() as tmp_root:
        assert idx_mod.purge_confined_graph_dir(tmp_root, "ws-1", "ds-missing") is False

        target = idx_mod.resolve_confined_graph_dir(tmp_root, "ws-1", "ds-real")
        target.mkdir(parents=True)
        (target / "graph.json").write_text("{}", encoding="utf-8")
        assert idx_mod.purge_confined_graph_dir(tmp_root, "ws-1", "ds-real") is True
        assert not target.exists()

        target.mkdir(parents=True)
        with monkeypatch.context() as mp:
            mp.setattr(
                shutil,
                "rmtree",
                lambda *_a, **_kw: (_ for _ in ()).throw(FileNotFoundError("vanished")),
            )
            assert idx_mod.purge_confined_graph_dir(tmp_root, "ws-1", "ds-real") is False

    update_mock = AsyncMock()
    monkeypatch.setattr(
        idx_mod, "get_datasource_webhook_context_from_postgres18", AsyncMock(return_value=None)
    )
    monkeypatch.setattr(idx_mod, "update_datasource_freshness_state", update_mock)
    with tempfile.TemporaryDirectory() as tmp_root:
        res = await idx_mod.execute_codegraph_index_job_async(
            workspace_id="ws-1",
            datasource_id="ds-deleted",
            trace_id="0123456789abcdef0123456789abcdef",  # pragma: allowlist secret
            storage_root=tmp_root,
            engine=object(),  # type: ignore[arg-type]
        )
    assert res.status == "DISABLED"
    assert update_mock.await_count == 0


def _fake_request(broker: dramatiq.Broker) -> Request:
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/v1/workspaces/ws-1/datasources",
        "headers": [],
        "app": SimpleNamespace(state=SimpleNamespace(dramatiq_broker=broker)),
    }
    req = Request(scope)
    req.state.trace_id = "trace-unit-1"
    return req


def _sample_source_record(
    *, freshness_status: str = "PENDING_INITIAL_SYNC", codegraph_status: str = "INDEXING"
) -> WorkspaceDatasourceRecord:
    return WorkspaceDatasourceRecord(
        id="ds-1",
        workspace_id="ws-1",
        alias="Repo",
        scheme="git",
        uri="https://git.local/repo.git",
        source_nature="SOURCE_CODE",
        freshness_status=freshness_status,  # type: ignore[arg-type]
        codegraph_enabled=True,
        codegraph_status=codegraph_status,  # type: ignore[arg-type]
    )


@pytest.mark.asyncio
async def test_router_sync_omits_source_code_stub_and_alias_patch_noop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-03: Router omits `SOURCE_CODE` stubs on sync and skips enqueue on alias PATCH."""
    monkeypatch.setattr(ds_router, "enforce_datasource_mutation_access", lambda *_a, **_kw: None)
    monkeypatch.setattr(
        ds_router, "enforce_personal_workspace_isolation", AsyncMock(return_value=None)
    )
    monkeypatch.setattr(ds_router, "pg_enabled", lambda: True)
    monkeypatch.setattr(ds_router, "get_or_create_shared_db_engine", lambda _req: object())
    src_rec = _sample_source_record()

    stub = StubBroker()
    stub.declare_queue(CODEGRAPH_INDEXER_QUEUE_NAME)

    persist_mock = AsyncMock()
    monkeypatch.setattr(ds_router, "persist_ingested_document_pg", persist_mock)

    async def _sync_ok(_engine: Any, **kwargs: Any) -> WorkspaceDatasourceRecord:
        cb = kwargs.get("on_source_code_committed")
        if cb is not None:
            cb(src_rec)
        return src_rec

    monkeypatch.setattr(ds_router, "trigger_workspace_datasource_sync_on_postgres18", _sync_ok)
    sync_resp = await ds_router.trigger_workspace_datasource_sync(
        _fake_request(stub), workspace_id="ws-1", datasource_id="ds-1"
    )
    assert sync_resp.datasource.codegraph_status == "INDEXING"
    assert persist_mock.await_count == 0
    assert stub.queues[CODEGRAPH_INDEXER_QUEUE_NAME].get(block=False) is not None

    monkeypatch.setattr(
        ds_router, "update_workspace_datasource_on_postgres18", AsyncMock(return_value=src_rec)
    )
    await ds_router.update_workspace_datasource(
        _fake_request(stub),
        workspace_id="ws-1",
        datasource_id="ds-1",
        payload=UpdateWorkspaceDatasourceRequest(alias="Renamed Only"),
    )
    assert stub.queues[CODEGRAPH_INDEXER_QUEUE_NAME].empty()


@pytest.mark.asyncio
async def test_router_post_broker_failure_compensation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-03: Broker outage sets `SYNC_ERROR`/`ERROR` on POST without leaving `INDEXING`."""

    async def _allow_ws(*_a: Any, **_kw: Any) -> None:
        return None

    monkeypatch.setattr(ds_router, "enforce_datasource_mutation_access", lambda *_a, **_kw: None)
    monkeypatch.setattr(ds_router, "enforce_personal_workspace_isolation", _allow_ws)
    monkeypatch.setattr(ds_router, "enforce_codegraph_access", lambda *_a, **_kw: None)
    monkeypatch.setattr(ds_router, "pg_enabled", lambda: True)
    monkeypatch.setattr(ds_router, "get_or_create_shared_db_engine", lambda _req: object())

    src_rec = _sample_source_record()
    err_rec = _sample_source_record(freshness_status="SYNC_ERROR", codegraph_status="ERROR")

    class _FailingBroker(StubBroker):
        def enqueue(self, message: Any, *, delay: int | None = None) -> Any:
            raise ConnectionError("redis down")

    failing = _FailingBroker()
    failing.declare_queue(CODEGRAPH_INDEXER_QUEUE_NAME)

    async def _mark_err(*_a: Any, **_kw: Any) -> WorkspaceDatasourceRecord:
        return err_rec

    async def _create_src(*_a: Any, **_kw: Any) -> WorkspaceDatasourceRecord:
        return src_rec

    monkeypatch.setattr(ds_router, "mark_datasource_dispatch_failed_on_postgres18", _mark_err)
    monkeypatch.setattr(ds_router, "create_workspace_datasource_on_postgres18", _create_src)
    created_err = await ds_router.create_workspace_datasource(
        _fake_request(failing),
        workspace_id="ws-1",
        payload=CreateWorkspaceDatasourceRequest(
            alias="Repo",
            scheme="git",
            uri="https://git.local/repo.git",
            source_nature="SOURCE_CODE",
            codegraph_enabled=True,
        ),
    )
    assert created_err.freshness_status == "SYNC_ERROR"
    assert created_err.codegraph_status == "ERROR"


@pytest.mark.asyncio
async def test_router_delete_tolerates_broker_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-03: DELETE purge-enqueue failure logs warning and succeeds."""

    async def _allow_ws(*_a: Any, **_kw: Any) -> None:
        return None

    async def _delete_src(_engine: Any, **kwargs: Any) -> None:
        kwargs["deleted_source_code"].append(True)

    monkeypatch.setattr(ds_router, "enforce_datasource_mutation_access", lambda *_a, **_kw: None)
    monkeypatch.setattr(ds_router, "enforce_personal_workspace_isolation", _allow_ws)
    monkeypatch.setattr(ds_router, "pg_enabled", lambda: True)
    monkeypatch.setattr(ds_router, "get_or_create_shared_db_engine", lambda _req: object())
    monkeypatch.setattr(ds_router, "delete_workspace_datasource_on_postgres18", _delete_src)

    class _FailingBroker(StubBroker):
        def enqueue(self, message: Any, *, delay: int | None = None) -> Any:
            raise ConnectionError("redis down")

    failing = _FailingBroker()
    failing.declare_queue(CODEGRAPH_INDEXER_QUEUE_NAME)

    del_resp = await ds_router.delete_workspace_datasource(
        _fake_request(failing), workspace_id="ws-1", datasource_id="ds-1"
    )
    assert del_resp.deleted is True
