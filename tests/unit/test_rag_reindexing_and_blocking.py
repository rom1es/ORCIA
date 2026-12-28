"""Unit tests for RAG reindexing jobs, 503 blocking, empty-corpus reindex & sql_reindex_jobs."""

from __future__ import annotations

from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.unit.fakes.fake_embedding import FakeDeterministicEmbeddingAdapter
from tests.unit.fakes.in_memory_reindex import (
    InMemoryReindexManager,
    default_in_memory_reindex_manager,
)
from tests.unit.fakes.test_app_helpers import use_cassette_llm

from orcia_api.routers._ai_models_reindex_helpers import _row_to_status_response
from orcia_core.kernel.events import (
    EmbeddingReindexCompleted,
    EmbeddingReindexFailed,
    EmbeddingReindexStarted,
)
from orcia_core.orchestration import AiModelsHubService
from orcia_core.permissions.models import WorkspaceEntity, WorkspaceMembershipEntity
from orcia_core.rag import reindex as rag_reindex
from orcia_core.rag._internal.sql_reindex_jobs import count_indexed_corpus_pg18
from orcia_core.rag.errors import RagReindexInProgressError
from orcia_core.rag.models import RagReindexJobRecord

_RAG_WS = "0195f000-0000-7000-8000-000000000301"


def _mock_row_conn(row: tuple[Any, ...] | None) -> MagicMock:
    conn = MagicMock()
    conn.execute = AsyncMock(return_value=SimpleNamespace(first=lambda: row))
    return conn


def _seed_rag_workspace(app: FastAPI, workspace_id: str) -> None:
    """Register the test workspace and default caller membership in the evaluator."""
    auth_svc = app.state.auth_service
    caller = auth_svc.resolve_user(persona_key="marc")
    org_id = caller.primary_org_unit_id or "0192c4e0-0000-7000-8000-000000000104"
    auth_svc.evaluator.upsert_workspace(
        WorkspaceEntity(
            id=workspace_id,
            slug="ws-rag-reindex-test",
            name="RAG Reindex Test Workspace",
            owner_org_unit_id=org_id,
            visibility_mode="STANDARD",
        )
    )
    auth_svc.evaluator.upsert_membership(
        WorkspaceMembershipEntity(
            id="0195f000-0000-7000-8000-000000000401",
            workspace_id=workspace_id,
            user_id=caller.id,
            role="TEAM_LEAD",
            access_mode="CONTRIBUTOR_ACTION_REQUIRED",
        )
    )


def _set_unit_rag_env(monkeypatch: pytest.MonkeyPatch, *, cassette: bool = False) -> None:
    monkeypatch.setenv("ORCIA_ENV_FILE", "/nonexistent/.env")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    if cassette:
        monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")


@pytest.fixture(autouse=True)
def _reset_reindex_manager() -> None:
    default_in_memory_reindex_manager.clear()


@pytest.mark.story("19.7")
def test_reindex_manager_state_machine_and_cancellation() -> None:
    """Verify in-memory reindexing lifecycle and replacement of superseded jobs."""
    mgr = InMemoryReindexManager()
    assert mgr.get_active_job() is None
    assert mgr.get_latest_job() is None

    job1 = mgr.create_or_replace_job(
        target_model_id="mod-1", target_model_name="text-embedding-3-small", total_chunks=100
    )
    assert job1.status == "PENDING"
    assert job1.progress_percentage == 0
    assert mgr.get_active_job() == job1

    job1_in_prog = mgr.advance_progress(50)
    assert job1_in_prog.status == "IN_PROGRESS"
    assert job1_in_prog.processed_chunks == 50
    assert job1_in_prog.progress_percentage == 50

    job2 = mgr.create_or_replace_job(
        target_model_id="mod-2", target_model_name="mistral-embed", total_chunks=80
    )
    assert job2.status == "PENDING"
    assert job2.target_model_id == "mod-2"
    assert mgr.get_active_job() == job2

    job2_completed = mgr.complete_job()
    assert job2_completed.status == "COMPLETED"
    assert job2_completed.progress_percentage == 100
    assert mgr.get_active_job() is None
    assert mgr.get_latest_job() == job2_completed


@pytest.mark.story("19.7")
def test_reindex_manager_failure_state() -> None:
    """Verify failure state recording on in-memory manager."""
    mgr = InMemoryReindexManager()
    mgr.create_or_replace_job(
        target_model_id="mod-fail", target_model_name="failing-model", total_chunks=20
    )
    failed_job = mgr.fail_job("Connection refused by embedding provider")
    assert failed_job.status == "FAILED"
    assert failed_job.error_message == "Connection refused by embedding provider"
    assert mgr.get_active_job() is None
    assert mgr.get_latest_job() == failed_job


@pytest.mark.story("19.7")
def test_domain_events_outbox_constructors() -> None:
    """Verify outbox events creation with required fields."""
    ev_start = EmbeddingReindexStarted.create(
        job_id="job-100",
        target_model_id="mod-alpha",
        target_model_name="text-embedding-3-small",
        total_chunks=150,
    )
    assert ev_start.event_type == "EmbeddingReindexStarted"
    assert ev_start.payload["total_chunks"] == 150

    ev_done = EmbeddingReindexCompleted.create(
        job_id="job-100", target_model_id="mod-alpha", total_chunks=150, processed_chunks=150
    )
    assert ev_done.event_type == "EmbeddingReindexCompleted"
    assert ev_done.payload["processed_chunks"] == 150

    ev_fail = EmbeddingReindexFailed.create(
        job_id="job-100",
        target_model_id="mod-alpha",
        error_message="HTTP 500 from provider",
        processed_chunks=50,
    )
    assert ev_fail.event_type == "EmbeddingReindexFailed"
    assert ev_fail.payload["error_message"] == "HTTP 500 from provider"


@pytest.mark.story("19.7")
def test_fastapi_reindex_status_and_trigger_endpoints(seeded_test_app: FastAPI) -> None:
    """Verify GET /reindex-status and POST /reindex-embeddings on FastAPI router."""
    app = seeded_test_app
    app.state.reindex_manager = default_in_memory_reindex_manager
    client = TestClient(app)

    res_idle = client.get("/api/v1/settings/ai-models/reindex-status")
    assert res_idle.status_code == 200
    body_idle = res_idle.json()
    assert body_idle["status"] == "IDLE"
    assert body_idle["indexed_chunks_count"] == 0
    assert body_idle["indexed_documents_count"] == 0

    hdrs = {"X-Orcia-Persona": "karim"}
    res_trigger_no_model = client.post(
        "/api/v1/settings/ai-models/reindex-embeddings", headers=hdrs
    )
    assert res_trigger_no_model.status_code == 422
    assert res_trigger_no_model.json()["error_code"] == "ERR_NO_ACTIVE_EMBEDDING_MODEL"

    hub_svc: AiModelsHubService = app.state.ai_models_hub_service
    rec = hub_svc.create_mapping(
        scope_level="GLOBAL",
        scope_id="global",
        display_name="OpenAI Embeddings",
        inference_tier="simple",
        effort="balanced",
        provider_slug="openai",
        model_family="OpenAI",
        model_name="text-embedding-3-small",
        endpoint_uri="https://api.openai.com/v1",
        auth_mode="none_local",
        usage="embedding",
        actor_id="admin-test",
    )
    assert rec.is_active is True

    res_trigger = client.post("/api/v1/settings/ai-models/reindex-embeddings", headers=hdrs)
    assert res_trigger.status_code == 200
    trigger_data = res_trigger.json()
    assert trigger_data["status"] == "COMPLETED"
    assert trigger_data["target_model_id"] == rec.id

    res_status = client.get("/api/v1/settings/ai-models/reindex-status")
    assert res_status.status_code == 200
    assert res_status.json()["status"] == "COMPLETED"


@pytest.mark.story("19.7")
def test_fastapi_rag_blocked_503_while_assistant_and_search_stay_unlocked_during_reindex(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Verify pure RAG returns 503 during reindexing while Assistant & GET /search stay 200."""
    _set_unit_rag_env(monkeypatch, cassette=True)
    app = seeded_test_app
    use_cassette_llm(app)
    _seed_rag_workspace(app, _RAG_WS)
    app.state.reindex_manager = default_in_memory_reindex_manager
    app.state.embedding_port = FakeDeterministicEmbeddingAdapter()
    client = TestClient(app)

    default_in_memory_reindex_manager.create_or_replace_job(
        target_model_id="mod-1", target_model_name="text-embedding-3-small", total_chunks=100
    )
    default_in_memory_reindex_manager.advance_progress(42)

    rag_payload = {"workspace_id": _RAG_WS, "query_text": "Orchestration?", "top_k": 5}
    res_search = client.post("/api/v1/ontology-rag/rag/search", json=rag_payload)
    assert res_search.status_code == 503
    problem_search = res_search.json()
    assert problem_search["error_code"] == "ERR_RAG_REINDEX_IN_PROGRESS"
    assert problem_search["progress_percentage"] == 42
    assert "42%" in problem_search["detail"]

    res_assistant = client.post(
        "/api/v1/assistant/turns",
        params={"persona_key": "marc"},
        json={"workspace_id": "0192c4e0-0000-7000-8000-000000000201", "user_prompt": "Bonjour"},
    )
    assert res_assistant.status_code == 202

    res_fed_search = client.get("/api/v1/search", params={"q": "orch", "workspace_id": _RAG_WS})
    assert res_fed_search.status_code == 200
    assert res_fed_search.json()["speed2_executed"] is False

    default_in_memory_reindex_manager.complete_job()
    res_search_unlocked = client.post("/api/v1/ontology-rag/rag/search", json=rag_payload)
    assert res_search_unlocked.status_code == 200


@pytest.mark.story("19.7")
def test_empty_corpus_reindex_immediately_completed_without_blocking(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """When corpus has 0 document chunks (Day-0 reset), reindexing passes directly to COMPLETED."""
    _set_unit_rag_env(monkeypatch)
    app = seeded_test_app
    _seed_rag_workspace(app, _RAG_WS)
    app.state.reindex_manager = default_in_memory_reindex_manager
    app.state.embedding_port = FakeDeterministicEmbeddingAdapter()
    client = TestClient(app)

    default_in_memory_reindex_manager.reset()
    job = default_in_memory_reindex_manager.create_or_replace_job(
        target_model_id=_RAG_WS, target_model_name="text-embedding-3-small", total_chunks=0
    )
    assert job.status == "COMPLETED"
    assert job.progress_percentage == 100
    assert default_in_memory_reindex_manager.get_active_job() is None

    res_status = client.get("/api/v1/settings/ai-models/reindex-status")
    assert res_status.status_code == 200
    status_body = res_status.json()
    assert status_body["status"] == "COMPLETED"
    assert status_body["progress_percentage"] == 100
    assert status_body["indexed_chunks_count"] == 0
    assert status_body["indexed_documents_count"] == 0

    rag_payload = {"workspace_id": _RAG_WS, "query_text": "Architecture?", "top_k": 5}
    res_search = client.post("/api/v1/ontology-rag/rag/search", json=rag_payload)
    assert res_search.status_code == 200


@pytest.mark.story("25.4")
@pytest.mark.asyncio
async def test_count_indexed_corpus_pg18_and_status_response_counts() -> None:
    """count_indexed_corpus_pg18 and _row_to_status_response expose chunk and doc counts."""
    assert await count_indexed_corpus_pg18(_mock_row_conn(None)) == (0, 0)
    assert await count_indexed_corpus_pg18(_mock_row_conn((0, 0))) == (0, 0)
    assert await count_indexed_corpus_pg18(_mock_row_conn((42, 7))) == (42, 7)

    idle_resp = _row_to_status_response(None, indexed_chunks_count=0, indexed_documents_count=0)
    assert idle_resp.status == "IDLE"
    assert idle_resp.indexed_chunks_count == 0
    assert idle_resp.indexed_documents_count == 0

    job = RagReindexJobRecord(
        id="0195f000-0000-7000-8000-000000000999",
        target_model_id="0195f000-0000-7000-8000-000000000888",
        target_model_name="text-embedding-3-small",
        status="COMPLETED",
        total_chunks=42,
        processed_chunks=42,
        progress_percentage=100,
    )
    job_resp = _row_to_status_response(job, indexed_chunks_count=42, indexed_documents_count=7)
    assert job_resp.status == "COMPLETED"
    assert job_resp.indexed_chunks_count == 42
    assert job_resp.indexed_documents_count == 7


@pytest.mark.story("25.4")
@pytest.mark.asyncio
async def test_rag_reindex_failed_check_and_exception_recovery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify check_rag_operational_on_conn and execute_rag_reindex_job failure recovery."""
    failed_job = RagReindexJobRecord(
        id="job-fail-1",
        target_model_id="mod-1",
        target_model_name="text-embedding-3-small",
        status="FAILED",
        total_chunks=10,
        processed_chunks=3,
        progress_percentage=30,
        error_message="Provider timeout",
    )

    monkeypatch.setattr(rag_reindex, "get_active_reindex_job_pg18", AsyncMock(return_value=None))
    monkeypatch.setattr(
        rag_reindex, "get_latest_reindex_job_pg18", AsyncMock(return_value=failed_job)
    )
    with pytest.raises(RagReindexInProgressError) as exc:
        await rag_reindex.check_rag_operational_on_conn(object())  # type: ignore[arg-type]
    assert "Provider timeout" in str(exc.value)

    @asynccontextmanager
    async def _begin() -> Any:
        yield object()

    engine = SimpleNamespace(begin=_begin)
    monkeypatch.setattr(
        rag_reindex,
        "get_reindex_job_by_id_pg18",
        AsyncMock(side_effect=RuntimeError("db connection lost")),
    )
    monkeypatch.setattr(rag_reindex, "fail_reindex_job_pg18", AsyncMock(return_value=failed_job))
    res = await rag_reindex.execute_rag_reindex_job(
        engine=engine,  # type: ignore[arg-type]
        job_id="job-fail-1",
        target_model_id="mod-1",
        embedding_port=FakeDeterministicEmbeddingAdapter(),
    )
    assert res.status == "FAILED"


@pytest.mark.asyncio
async def test_execute_rag_reindex_job_splits_tx_around_embed_and_stops_on_cancel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify embed() runs with zero open DB TX and post-embed cancellation skips updates."""
    tx_events: list[str] = []
    in_tx = False
    update_called = False
    job_calls = 0

    @asynccontextmanager
    async def _begin() -> Any:
        nonlocal in_tx
        in_tx = True
        tx_events.append("begin")
        try:
            yield object()
            tx_events.append("commit")
        finally:
            in_tx = False

    pending_job = RagReindexJobRecord(
        id="job-split-1",
        target_model_id="mod-1",
        target_model_name="text-embedding-3-small",
        status="IN_PROGRESS",
        total_chunks=2,
        processed_chunks=0,
        progress_percentage=0,
    )
    cancelled_job = RagReindexJobRecord(
        id="job-split-1",
        target_model_id="mod-1",
        target_model_name="text-embedding-3-small",
        status="CANCELLED",
        total_chunks=2,
        processed_chunks=0,
        progress_percentage=0,
    )

    async def _get_job(_conn: Any, _job_id: str) -> RagReindexJobRecord:
        nonlocal job_calls
        job_calls += 1
        return pending_job if job_calls == 1 else cancelled_job

    async def _fetch_batch(_conn: Any, **_kw: Any) -> list[dict[str, str]]:
        return [{"id": "c-1", "contextual_header": "H", "content_text": "Body"}]

    async def _update_batch(_conn: Any, **_kw: Any) -> int:
        nonlocal update_called
        update_called = True
        return 1

    class _SpyEmbedding:
        async def embed(self, texts: list[str]) -> list[list[float]]:
            assert in_tx is False
            assert tx_events == ["begin", "commit"]
            tx_events.append("embed")
            return [[0.1] * 4 for _ in texts]

    monkeypatch.setattr(rag_reindex, "get_reindex_job_by_id_pg18", _get_job)
    monkeypatch.setattr(rag_reindex, "fetch_unindexed_chunks_batch_pg18", _fetch_batch)
    monkeypatch.setattr(rag_reindex, "update_chunks_embedding_batch_pg18", _update_batch)

    res = await rag_reindex.execute_rag_reindex_job(
        engine=SimpleNamespace(begin=_begin),  # type: ignore[arg-type]
        job_id="job-split-1",
        target_model_id="mod-1",
        embedding_port=_SpyEmbedding(),  # type: ignore[arg-type]
    )
    assert res.status == "CANCELLED"
    assert update_called is False
    assert tx_events == ["begin", "commit", "embed", "begin", "commit"]
