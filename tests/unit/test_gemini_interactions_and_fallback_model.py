"""Unit tests for Gemini Interactions API auto-switch, fallback model & discovery sorting."""

from __future__ import annotations

import dataclasses
import json
import os
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from starlette.requests import Request

import orcia_core.orchestration._internal.sql_ai_model_mappings as sql_mappings
from orcia_api.routers import _ai_models_helpers as ai_helpers
from orcia_api.schemas.settings_and_studio import SecretInputPayload
from orcia_core.orchestration.ai_models_connection import test_ai_model_endpoint_connection
from orcia_core.orchestration.ai_models_discovery_dialects import discover_gemini_native
from orcia_core.orchestration.ai_models_errors import ModelConnectionAuthFailedError
from orcia_core.orchestration.ai_models_records import AiModelMappingRecord
from orcia_core.orchestration.llm_endpoint_resolver import (
    extract_tier_endpoint_from_dict,
    resolve_configured_llm_endpoint_from_sources,
    select_endpoint_from_tiers,
)
from orcia_core.orchestration.llm_streaming_httpx import HttpxMultiProviderLlmStreamingAdapter
from orcia_core.permissions.errors import ObserverModeReadOnlyError, ScopeAccessDeniedError
from orcia_core.ports.llm_streaming_port import (
    ContentDelta,
    Finish,
    LlmEndpointConfig,
    LlmStreamRequest,
    ReasoningDelta,
    StreamErrorEvent,
    Usage,
)


@pytest.mark.asyncio
async def test_connection_auto_switches_to_interactions_model_and_agent_variants() -> None:
    calls: list[tuple[str, dict[str, Any]]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        calls.append((str(req.url), body))
        if ":generateContent" in str(req.url):
            return httpx.Response(400, text="This model only supports Interactions API.")
        if str(req.url).endswith("/v1beta/interactions") and "model" in body:
            return httpx.Response(400, text="Please pass the agent field instead of model.")
        if str(req.url).endswith("/v1beta/interactions") and body.get("agent") == "custom-agent":
            return httpx.Response(200, json={"outputs": [{"type": "text", "text": "pong"}]})
        return httpx.Response(500, text="unexpected")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        res = await test_ai_model_endpoint_connection(
            http_client=client,
            endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
            protocol_mode="gemini_native",
            model_name="custom-agent",
            api_key="AIza-test-key",  # pragma: allowlist secret
            provider_slug="google",
        )
    assert res.latency_ms >= 1
    assert len(calls) == 3
    assert ":generateContent" in calls[0][0]
    assert calls[1][0].endswith("/v1beta/interactions") and "model" in calls[1][1]
    assert calls[2][0].endswith("/v1beta/interactions") and calls[2][1]["agent"] == "custom-agent"


@pytest.mark.asyncio
async def test_connection_falls_back_to_secondary_model_but_not_on_401() -> None:
    seen_urls: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen_urls.append(str(req.url))
        if "antigravity-preview-05-2026" in req.content.decode("utf-8"):
            return httpx.Response(404, text="model not found")
        if "gemini-2.5-flash:generateContent" in str(req.url):
            return httpx.Response(200, json={"candidates": []})
        return httpx.Response(401, text="invalid api key")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        ok_res = await test_ai_model_endpoint_connection(
            http_client=client,
            endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
            protocol_mode="gemini_native",
            model_name="antigravity-preview-05-2026",
            fallback_model_name="gemini-2.5-flash",
            api_key="AIza-test-key",  # pragma: allowlist secret
            provider_slug="google",
        )
        assert "gemini-2.5-flash" in ok_res.message_fr
        assert "gemini-2.5-flash" in ok_res.message_en
        assert seen_urls[0].endswith("/v1beta/interactions")
        assert seen_urls[1].endswith("/models/gemini-2.5-flash:generateContent")

        with pytest.raises(ModelConnectionAuthFailedError):
            await test_ai_model_endpoint_connection(
                http_client=client,
                endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
                protocol_mode="gemini_native",
                model_name="bad-key-model",
                fallback_model_name="gemini-2.5-flash",
                api_key="bad-key",  # pragma: allowlist secret
                provider_slug="google",
            )


@pytest.mark.asyncio
async def test_adapter_complete_chat_and_stream_auto_switch_interactions() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        url = str(req.url)
        body = json.loads(req.content.decode("utf-8"))
        if ":generateContent" in url or ":streamGenerateContent" in url:
            return httpx.Response(400, text="This model only supports Interactions API.")
        if url.endswith("/v1beta/interactions") and body.get("stream"):
            evts = [
                {"event_type": "interaction.created", "interaction": {"id": "int_1"}},
                {"event_type": "content.delta", "delta": {"type": "thought", "thought": "Plan"}},
                {"event_type": "content.delta", "delta": {"type": "text", "text": "Bonjour "}},
                {"event_type": "step.delta", "delta": {"type": "text", "text": "ORCIA"}},
                {
                    "event_type": "interaction.complete",
                    "interaction": {
                        "outputs": [{"type": "text", "text": "Bonjour ORCIA"}],
                        "usage": {"total_input_tokens": 11, "total_output_tokens": 7},
                    },
                },
            ]
            sse = "\n".join([*(f"data: {json.dumps(e)}" for e in evts), "data: [DONE]"])
            return httpx.Response(
                200, content=sse.encode("utf-8"), headers={"content-type": "text/event-stream"}
            )
        if url.endswith("/v1beta/interactions"):
            return httpx.Response(
                200,
                json={
                    "outputs": [
                        {"type": "thought", "thought": "Deep check"},
                        {"type": "text", "text": "Final answer"},
                    ],
                    "usage": {"total_input_tokens": 9, "total_output_tokens": 4},
                },
            )
        return httpx.Response(500, text="unexpected")

    ep_auto = LlmEndpointConfig(
        provider="google",
        model_name="gemini-special-experimental",
        endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
        auth_mode="api_key",
        api_key="AIza-test-key",  # pragma: allowlist secret
        protocol_mode="gemini_native",
    )
    req = LlmStreamRequest(endpoint=ep_auto, messages=[{"role": "user", "content": "Hi"}])
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = HttpxMultiProviderLlmStreamingAdapter(http_client=client, max_stream_retries=0)
        sync_out = await adapter.complete_chat(req)
        assert sync_out is not None
        assert sync_out.content == "Final answer"
        assert sync_out.thinking_text == "Deep check"
        assert sync_out.input_tokens == 9 and sync_out.output_tokens == 4

        events = [ev async for ev in adapter.stream_chat_events(req)]
        assert any(isinstance(e, ReasoningDelta) and e.delta == "Plan" for e in events)
        assert [e.delta for e in events if isinstance(e, ContentDelta)] == ["Bonjour ", "ORCIA"]
        usage = next(e for e in events if isinstance(e, Usage))
        assert (usage.input_tokens, usage.output_tokens) == (11, 7)
        finish = next(e for e in events if isinstance(e, Finish))
        assert finish.accumulated_text == "Bonjour ORCIA"


@pytest.mark.asyncio
async def test_adapter_secondary_model_fallback_sync_stream_and_401_guard() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        url = str(req.url)
        body = json.loads(req.content.decode("utf-8"))
        if url.endswith("/v1beta/interactions"):
            return httpx.Response(404, text="retired model")
        if "gemini-2.5-flash:streamGenerateContent" in url:
            sse = (
                'data: {"candidates":[{"content":{"parts":[{"text":"Fallback SSE"}]}}]}\n'
                "data: [DONE]\n"
            )
            return httpx.Response(200, content=sse.encode("utf-8"))
        if "gemini-2.5-flash:generateContent" in url:
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "Fallback sync"}]}}]},
            )
        if body.get("model") == "auth-fail":
            return httpx.Response(401, text="unauthorized")
        return httpx.Response(401, text="unauthorized")

    ep = LlmEndpointConfig(
        provider="google",
        model_name="antigravity-preview-05-2026",
        endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
        auth_mode="api_key",
        api_key="AIza-test-key",  # pragma: allowlist secret
        protocol_mode="gemini_native",
        fallback_model_name="gemini-2.5-flash",
    )
    req = LlmStreamRequest(endpoint=ep, messages=[{"role": "user", "content": "Hello"}])
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = HttpxMultiProviderLlmStreamingAdapter(http_client=client, max_stream_retries=0)
        sync_out = await adapter.complete_chat(req)
        assert sync_out is not None and sync_out.content == "Fallback sync"

        stream_events = [ev async for ev in adapter.stream_chat_events(req)]
        finish = next(e for e in stream_events if isinstance(e, Finish))
        assert finish.accumulated_text == "Fallback SSE"

        auth_req = LlmStreamRequest(
            endpoint=LlmEndpointConfig(
                provider="openai",
                model_name="auth-fail",
                endpoint_uri="https://api.openai.com/v1",
                auth_mode="api_key",
                api_key="bad",  # pragma: allowlist secret
                fallback_model_name="gemini-2.5-flash",
            ),
            messages=[{"role": "user", "content": "Hello"}],
        )
        assert await adapter.complete_chat(auth_req) is None
        err_events = [ev async for ev in adapter.stream_chat_events(auth_req)]
        assert len(err_events) == 1 and isinstance(err_events[0], StreamErrorEvent)
        assert err_events[0].http_status == 401


@pytest.mark.asyncio
async def test_discover_gemini_native_sorts_gemini_chat_first_and_create_interaction() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.params.get("pageSize") == "1000"
        return httpx.Response(
            200,
            json={
                "models": [
                    {"name": "models/aqa", "supportedGenerationMethods": ["generateAnswer"]},
                    {
                        "name": "models/antigravity-preview-05-2026",
                        "supportedGenerationMethods": ["createInteraction"],
                    },
                    {
                        "name": "models/text-embedding-004",
                        "supportedGenerationMethods": ["embedContent"],
                    },
                    {
                        "name": "models/gemini-2.5-pro",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-2.5-flash",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_gemini_native(
            http_client=client,
            base_url="https://generativelanguage.googleapis.com/v1beta",
            api_key="AIza-test",  # pragma: allowlist secret
            timeout_seconds=5.0,
            instance="/test",
        )
    assert [m.id for m in models] == [
        "gemini-2.5-flash",
        "gemini-2.5-pro",
        "antigravity-preview-05-2026",
        "text-embedding-004",
        "aqa",
    ]
    assert models[2].usage_hint == "chat"

    ep = extract_tier_endpoint_from_dict(
        {
            "primaryModel": "antigravity-preview-05-2026",
            "secondaryModel": "gemini-2.5-flash",
            "endpointUrl": "https://generativelanguage.googleapis.com/v1beta",
            "modelFamily": "Google Gemini",
        }
    )
    assert ep is not None and ep.fallback_model_name == "gemini-2.5-flash"


@pytest.mark.asyncio
async def test_discover_gemini_native_classifies_gemini_3_and_4_and_embedding_2() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.params.get("pageSize") == "1000"
        return httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": "models/gemini-4-neon",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-3.5-flash",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-embedding-2",
                        "supportedGenerationMethods": ["embedContent"],
                    },
                    {
                        "name": "models/gemini-4-argon",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemma-4-27b-it",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-4-carbon",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-3.8-flash",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-4-hydrogen",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_gemini_native(
            http_client=client,
            base_url="https://generativelanguage.googleapis.com/v1beta",
            api_key="AIza-test",  # pragma: allowlist secret
            timeout_seconds=5.0,
            instance="/test",
        )

    assert [m.id for m in models] == [
        "gemini-3.5-flash",
        "gemini-3.8-flash",
        "gemini-4-argon",
        "gemini-4-carbon",
        "gemini-4-hydrogen",
        "gemini-4-neon",
        "gemma-4-27b-it",
        "gemini-embedding-2",
    ]
    assert all(m.usage_hint == "chat" for m in models[:-1])
    assert models[-1].usage_hint == "embedding"


class _NoopBeginCtx:
    async def __aenter__(self) -> object:
        return object()

    async def __aexit__(self, *_args: Any) -> None:
        return None


class _NoopBeginProvider:
    def begin(self) -> _NoopBeginCtx:
        return _NoopBeginCtx()


def _make_ai_mapping(**overrides: Any) -> AiModelMappingRecord:
    base = AiModelMappingRecord(
        id="map-1",
        scope_level="GLOBAL",
        scope_id="00000000-0000-7000-8000-000000000000",
        display_name="Gemini Interactions",
        inference_tier="medium",
        effort="balanced",
        provider_slug="google",
        model_family="Google Gemini",
        model_name="antigravity-preview-05-2026",
        fallback_model_name="gemini-2.5-flash",
        endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
        auth_mode="api_key",
        protocol_mode="gemini_native",
        usage="chat",
        supports_tools=True,
    )
    return dataclasses.replace(base, **overrides)


def _make_ai_request(
    headers: list[tuple[bytes, bytes]] | None = None, *, app_state: Any | None = None
) -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/settings/ai-models/test",
            "headers": headers or [],
            "app": SimpleNamespace(state=app_state or SimpleNamespace()),
        }
    )


def test_extract_and_select_tier_endpoints() -> None:
    assert (
        extract_tier_endpoint_from_dict(
            {"usage": "embedding", "primaryModel": "e", "endpointUrl": "https://api.openai.com/v1"}
        )
        is None
    )
    assert (
        extract_tier_endpoint_from_dict(
            {"primaryModel": "", "endpointUrl": "https://api.openai.com/v1"}
        )
        is None
    )
    ep = extract_tier_endpoint_from_dict(
        {
            "primaryModel": "m1",
            "fallback_model_name": "m2",
            "endpoint_uri": "https://api.openai.com/v1",
            "maxTokensBudget": "invalid",
            "supports_tools": True,
        }
    )
    assert (
        ep is not None
        and ep.fallback_model_name == "m2"
        and ep.max_tokens_budget == 8192
        and ep.supports_tools is True
    )
    assert select_endpoint_from_tiers([], "medium") is None
    assert (
        select_endpoint_from_tiers(
            [{"primaryModel": "m1", "endpointUrl": "https://api.openai.com/v1", "tier": "simple"}],
            "complex",
        )
        is not None
    )


@pytest.mark.asyncio
async def test_resolve_configured_llm_endpoint_sources_and_ai_helpers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert await resolve_configured_llm_endpoint_from_sources(
        engine=None,
        vault_cipher=None,
        snapshot=None,
        hub_svc=None,
        resolved_scope_id="s1",
        use_cassette=True,
    ) == (None, None)

    rec = _make_ai_mapping()

    async def _ok_pg18(*_a: Any, **_k: Any) -> tuple[AiModelMappingRecord, str]:
        return rec, "resolved-token"

    monkeypatch.setattr(sql_mappings, "resolve_decrypted_ai_model_for_tier_pg18", _ok_pg18)
    ep_pg, _ = await resolve_configured_llm_endpoint_from_sources(
        engine=_NoopBeginProvider(),  # type: ignore[arg-type]
        vault_cipher=object(),
        snapshot=None,
        hub_svc=None,
        resolved_scope_id="s1",
    )
    assert ep_pg is not None and ep_pg.api_key == "resolved-token"  # pragma: allowlist secret

    async def _ssrf_pg18(*_a: Any, **_k: Any) -> tuple[AiModelMappingRecord, str]:
        return _make_ai_mapping(endpoint_uri="http://169.254.169.254/v1"), "resolved-token"

    async def _err_pg18(*_a: Any, **_k: Any) -> None:
        raise RuntimeError("db err")

    for fn in (_ssrf_pg18, _err_pg18):
        monkeypatch.setattr(sql_mappings, "resolve_decrypted_ai_model_for_tier_pg18", fn)
        assert await resolve_configured_llm_endpoint_from_sources(
            engine=_NoopBeginProvider(),  # type: ignore[arg-type]
            vault_cipher=object(),
            snapshot=None,
            hub_svc=None,
            resolved_scope_id="s1",
        ) == (None, None)

    snap_obj = SimpleNamespace(
        llm_tiers=[
            {
                "primaryModel": "snap-m",
                "secondaryModel": "snap-fb",
                "endpointUrl": "https://api.openai.com/v1",
            }
        ]
    )

    async def _snap_loader(_eng: Any, _env: str) -> Any:
        return snap_obj

    ep_snap, ret_snap = await resolve_configured_llm_endpoint_from_sources(
        engine=_NoopBeginProvider(),  # type: ignore[arg-type]
        vault_cipher=None,
        snapshot=None,
        hub_svc=None,
        resolved_scope_id="s1",
        snapshot_loader=_snap_loader,
    )
    assert ep_snap is not None and ep_snap.fallback_model_name == "snap-fb" and ret_snap is snap_obj

    ep_hub, _ = await resolve_configured_llm_endpoint_from_sources(
        engine=None,
        vault_cipher=None,
        snapshot=None,
        hub_svc=SimpleNamespace(list_mappings=lambda **_k: [rec]),
        resolved_scope_id="s1",
    )
    assert ep_hub is not None and ep_hub.fallback_model_name == "gemini-2.5-flash"

    assert ai_helpers.to_secret_input_spec(None) is None
    spec = ai_helpers.to_secret_input_spec(SecretInputPayload(action="set", plaintext_value="abc"))
    assert spec is not None and spec.action == "set"

    for role, err in (
        ("OBSERVER", ObserverModeReadOnlyError),
        ("MEMBER", ScopeAccessDeniedError),
    ):
        monkeypatch.setattr(
            ai_helpers,
            "resolve_request_user",
            lambda _r, persona_key=None, _role=role: SimpleNamespace(platform_role=_role, roles=[]),
        )
        with pytest.raises(err):
            ai_helpers.require_ai_models_platform_admin(_make_ai_request())

    monkeypatch.setenv("ORCIA_TEST_ENV_API_KEY", "env-secret-123")
    rec_env = _make_ai_mapping(
        auth_mode="env_var", env_var_name="ORCIA_TEST_ENV_API_KEY", supports_tools_override=False
    )

    def _mock_handler(req: httpx.Request) -> httpx.Response:
        return (
            httpx.Response(404, text="retired")
            if "antigravity" in req.content.decode("utf-8")
            else httpx.Response(200, json={"candidates": []})
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(_mock_handler)) as client:
        req_fr = _make_ai_request(
            [(b"accept-language", b"fr-FR")], app_state=SimpleNamespace(http_client=client)
        )
        status, resp_fr = await ai_helpers.execute_model_connection_test(rec_env, None, req_fr)
        assert (
            status == "OPERATIONAL"
            and "gemini-2.5-flash" in resp_fr.message
            and resp_fr.supports_tools is False
        )
        req_en = _make_ai_request(
            [(b"accept-language", b"en-US")], app_state=SimpleNamespace(http_client=client)
        )
        _, resp_en = await ai_helpers.execute_model_connection_test(rec_env, None, req_en)
        assert "fallback model (gemini-2.5-flash)" in resp_en.message

    rec_enc = _make_ai_mapping(encrypted_api_key="iv1:cipher1")
    fake_auth = SimpleNamespace(vault_cipher=SimpleNamespace(decrypt=lambda *_a, **_k: "plain-k"))
    fake_hub = SimpleNamespace(
        get_mapping=lambda *_a, **_k: rec_env, resolve_decrypted_api_key=lambda *_a, **_k: None
    )
    pg_req = _make_ai_request(app_state=SimpleNamespace(db_engine=_NoopBeginProvider()))

    async def _ret(val: Any) -> Any:
        return val

    for rec_item, expected_key in ((rec_enc, "plain-k"), (rec_env, "env-secret-123")):
        monkeypatch.setattr(
            ai_helpers, "get_ai_model_mapping_pg18", lambda *_a, _r=rec_item, **_k: _ret(_r)
        )
        got_rec, got_key = await ai_helpers.resolve_mapping_decrypted_key(
            pg_req,
            "map-1",
            fake_auth,  # type: ignore[arg-type]
            fake_hub,  # type: ignore[arg-type]
        )
        assert got_rec.id == "map-1" and got_key == expected_key

    _, got_env_hub = await ai_helpers.resolve_mapping_decrypted_key(
        _make_ai_request(),
        "map-1",
        fake_auth,  # type: ignore[arg-type]
        fake_hub,  # type: ignore[arg-type]
    )
    assert got_env_hub == "env-secret-123"
    os.environ.pop("ORCIA_TEST_ENV_API_KEY", None)

    def _disc_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": [{"id": "gpt-4o", "owned_by": "openai"}]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(_disc_handler)) as disc_client:
        disc = await ai_helpers.execute_models_discovery(
            _make_ai_request(app_state=SimpleNamespace(http_client=disc_client)),
            endpoint_uri="https://api.openai.com/v1",
            protocol_mode="openai_compatible",
            provider_slug="openai",
            api_key=None,
        )
        assert disc.total_count == 1 and disc.models[0].id == "gpt-4o"
