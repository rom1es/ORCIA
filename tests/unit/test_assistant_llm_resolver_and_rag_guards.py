"""Unit tests for `assistant_llm_resolver.py` and `_rag_availability_guards.py`."""

from __future__ import annotations

from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.unit.fakes.fake_embedding import FakeDeterministicEmbeddingAdapter
from tests.unit.fakes.in_memory_reindex import InMemoryReindexManager

import orcia_core.bootstrap as bstrap
import orcia_core.orchestration._internal.sql_ai_model_mappings as bm
from orcia_api.dependencies._rag_availability_guards import (
    get_embedding_port,
    get_optional_embedding_port,
    require_rag_available,
)
from orcia_api.dependencies.orchestration_and_settings import get_ai_models_hub_service
from orcia_api.routers.assistant_llm_resolver import (
    extract_tier_endpoint_from_dict,
    resolve_configured_llm_endpoint,
    select_endpoint_from_tiers,
)
from orcia_core.permissions.secret_hint import SecretInputSpec
from orcia_core.rag.adapters.embedding_httpx import (
    HttpxGeminiNativeEmbeddingAdapter,
    HttpxOpenAiCompatibleEmbeddingAdapter,
)
from orcia_core.rag.errors import NoActiveEmbeddingModelError, RagReindexInProgressError


class _NoopBeginCtxProvider:
    @asynccontextmanager
    async def begin(self) -> Any:
        yield object()


@pytest.mark.story("25.5")
def test_live_assistant_rejects_422_when_zero_active_chat_model_even_if_embedding_exists(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """In live mode, 0 active chat model (with only an embedding model) returns 422."""
    monkeypatch.delenv("ORCIA_USE_CASSETTE_LLM", raising=False)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    monkeypatch.setenv("ORCIA_ENV_FILE", "/tmp/orcia-unit-none.env")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.delenv("ORCIA_ENABLE_PG_SESSION_MAKER", raising=False)

    app = seeded_test_app
    app.state.reindex_manager = InMemoryReindexManager()
    app.state.embedding_port = FakeDeterministicEmbeddingAdapter()
    with TestClient(app) as client:
        app.state.db_engine = None
        app.state.platform_setup_snapshot = bstrap.PlatformSetupSnapshotRecord(
            first_admin_initialized=True,
            first_admin_email="admin@orcia.io",
            first_admin_display_name="Admin",
            llm_tiers=[
                {
                    "tier": "simple",
                    "usage": "embedding",
                    "primaryModel": "text-embedding-3-small",
                    "modelFamily": "OpenAI",
                    "endpointUrl": "https://api.openai.com/v1",
                    "authMode": "api_key",
                    "apiKey": "sk-emb-only",  # pragma: allowlist secret
                }
            ],
        )

        resp_turn = client.post(
            "/api/v1/assistant/turns",
            params={"persona_key": "marc"},
            json={"workspace_id": "0192c4e0-0000-7000-8000-000000000201", "user_prompt": "Bonjour"},
        )
        assert resp_turn.status_code == 422
        assert resp_turn.json()["error_code"] == "ERR_TIER_MODEL_NOT_CONFIGURED"
        assert resp_turn.headers.get("content-type") == "application/problem+json"


@pytest.mark.story("25.5")
@pytest.mark.asyncio
async def test_rag_guards_and_llm_resolver_branches_without_pg(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Cover FAILED reindex guard, hub embedding adapters, sync overrides, and LLM tier resolver."""
    app = seeded_test_app
    fake_request = SimpleNamespace(app=app)

    # 1. Sync dependency override on get_embedding_port works via get_optional_embedding_port
    app.dependency_overrides[get_embedding_port] = lambda: "sync-emb-port"
    resolved_port: object = await get_optional_embedding_port(
        fake_request  # type: ignore[arg-type]
    )
    assert resolved_port == "sync-emb-port"
    app.dependency_overrides.clear()

    # 2. Failed reindex job raises RagReindexInProgressError on require_rag_available
    class _FakeReindexMgr:
        def __init__(self, status: str = "NONE") -> None:
            self._status = status

        def get_active_job(self) -> Any:
            return None

        def get_latest_job(self) -> Any:
            if self._status == "FAILED":
                return SimpleNamespace(
                    id="job-fail-1", progress_percentage=42, error_message="boom", status="FAILED"
                )
            return None

    app.state.reindex_manager = _FakeReindexMgr(status="FAILED")
    with pytest.raises(RagReindexInProgressError):
        await require_rag_available(fake_request)  # type: ignore[arg-type]

    # 3. Clear FAILED job -> no active embedding mapping raises NoActiveEmbeddingModelError
    app.state.reindex_manager = _FakeReindexMgr(status="NONE")
    app.state.db_engine = None
    app.state.embedding_port = None
    app.state.http_client = None
    app.state.auth_service = None
    with pytest.raises(NoActiveEmbeddingModelError):
        await require_rag_available(fake_request)  # type: ignore[arg-type]

    # 4. Hub embedding mapping (openai_compatible + secret_input & gemini_native)
    hub_svc = get_ai_models_hub_service(fake_request)  # type: ignore[arg-type]
    hub_svc.create_mapping(
        scope_level="GLOBAL",
        scope_id="0195f000-0000-7000-8000-000000000301",
        display_name="Embed OAI",
        inference_tier="medium",
        effort="default",
        provider_slug="openai",
        model_family="OpenAI",
        model_name="text-embedding-3-small",
        endpoint_uri="https://llm.internal:11434/v1",
        protocol_mode="openai_compatible",
        usage="embedding",
        secret_input=SecretInputSpec(action="set", plaintext_value="sk-emb-secret"),
    )
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "0")
    port_oai = await get_embedding_port(fake_request)  # type: ignore[arg-type]
    assert isinstance(port_oai, HttpxOpenAiCompatibleEmbeddingAdapter)

    hub_svc.create_mapping(
        scope_level="GLOBAL",
        scope_id="0195f000-0000-7000-8000-000000000301",
        display_name="Embed Gemini",
        inference_tier="medium",
        effort="default",
        provider_slug="google",
        model_family="Google",
        model_name="text-embedding-004",
        endpoint_uri="https://generativelanguage.googleapis.com",
        protocol_mode="gemini_native",
        usage="embedding",
    )
    port_gem = await get_embedding_port(fake_request)  # type: ignore[arg-type]
    assert isinstance(port_gem, HttpxGeminiNativeEmbeddingAdapter)

    # 5. LLM endpoint resolver unit branches (cassette, snapshot tiers, hub fallback, SSRF block)
    assert extract_tier_endpoint_from_dict({"primaryModel": "", "endpointUrl": "https://x"}) is None
    assert (
        extract_tier_endpoint_from_dict(
            {"primaryModel": "gpt", "endpointUrl": "http://169.254.169.254/latest"}
        )
        is None
    )
    tiers = [
        {"tier": "small", "primaryModel": "m-small", "endpointUrl": "https://llm.internal/v1"},
        {"tier": "large", "primaryModel": "m-large", "endpointUrl": "https://llm.internal/v1"},
    ]
    assert select_endpoint_from_tiers(tiers, "large") is not None
    assert select_endpoint_from_tiers(tiers, "nonexistent") is not None

    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "1")
    assert await resolve_configured_llm_endpoint(fake_request) is None  # type: ignore[arg-type]

    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "0")
    app.state.platform_setup_snapshot = None
    app.state.ai_models_hub_service = hub_svc
    hub_svc.create_mapping(
        scope_level="GLOBAL",
        scope_id="0195f000-0000-7000-8000-000000000301",
        display_name="Chat Live",
        inference_tier="medium",
        effort="default",
        provider_slug="openai",
        model_family="OpenAI",
        model_name="gpt-4o-mini",
        endpoint_uri="https://llm.internal/v1",
        protocol_mode="openai_compatible",
        usage="chat",
    )
    resolved_chat = await resolve_configured_llm_endpoint(fake_request, requested_tier="medium")  # type: ignore[arg-type]
    assert resolved_chat is not None
    assert resolved_chat.model_name == "gpt-4o-mini"

    app.state.platform_setup_snapshot = SimpleNamespace(llm_tiers=tiers)
    resolved_snap = await resolve_configured_llm_endpoint(fake_request, requested_tier="large")  # type: ignore[arg-type]
    assert resolved_snap is not None
    assert resolved_snap.model_name == "m-large"
    await app.state.http_client.aclose() if getattr(app.state, "http_client", None) else None


@pytest.mark.story("25.5")
@pytest.mark.asyncio
async def test_llm_resolver_pg_fallback_and_exception_paths(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Cover PG18 LLM tier resolution mapping lookup, snapshot fallback, and exception handling."""
    app = seeded_test_app
    fake_request = SimpleNamespace(app=app)
    app.state.db_engine = _NoopBeginCtxProvider()
    app.state.platform_setup_snapshot = None
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "0")

    async def _resolve_mapping(_conn: Any, **_kwargs: Any) -> Any:
        return (
            SimpleNamespace(
                provider_slug="openai",
                model_name="gpt-4o",
                endpoint_uri="https://llm.internal/v1",
                auth_mode="api_key",
                inference_tier="medium",
            ),
            "sk-pg-secret",
        )

    monkeypatch.setattr(bm, "resolve_decrypted_ai_model_for_tier_pg18", _resolve_mapping)
    pg_ep = await resolve_configured_llm_endpoint(fake_request, requested_tier="medium")  # type: ignore[arg-type]
    assert pg_ep is not None and pg_ep.api_key == "sk-pg-secret"  # pragma: allowlist secret

    async def _resolve_none(_conn: Any, **_kwargs: Any) -> Any:
        return None

    async def _load_snap(_engine: Any, **_kwargs: Any) -> Any:
        return SimpleNamespace(
            llm_tiers=[
                {"tier": "small", "primaryModel": "m-pg", "endpointUrl": "https://llm.internal/v1"}
            ]
        )

    monkeypatch.setattr(bm, "resolve_decrypted_ai_model_for_tier_pg18", _resolve_none)
    monkeypatch.setattr(bstrap, "load_platform_setup_state_from_postgres18", _load_snap)
    snap_ep = await resolve_configured_llm_endpoint(fake_request, requested_tier="small")  # type: ignore[arg-type]
    assert snap_ep is not None and snap_ep.model_name == "m-pg"

    app.state.platform_setup_snapshot = None

    async def _boom(_conn: Any, **_kwargs: Any) -> Any:
        raise RuntimeError("pg boom")

    monkeypatch.setattr(bm, "resolve_decrypted_ai_model_for_tier_pg18", _boom)
    assert await resolve_configured_llm_endpoint(fake_request, requested_tier="small") is None  # type: ignore[arg-type]
