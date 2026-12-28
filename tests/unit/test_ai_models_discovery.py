"""Unit tests for AI Models Discovery client (`Story 19.2`, `AD-24.2`)."""

from __future__ import annotations

import time

import httpx
import pytest

from orcia_core.orchestration import ai_models_discovery_dialects
from orcia_core.orchestration.ai_models_discovery import (
    discover_models_from_provider,
)
from orcia_core.orchestration.ai_models_discovery_dialects import discover_gemini_native
from orcia_core.orchestration.ai_models_errors import (
    ModelDiscoveryAuthFailedError,
    ModelDiscoveryEndpointNotFoundError,
    ModelDiscoveryNetworkError,
    UnsafeLlmEndpointUrlError,
)
from orcia_core.orchestration.ai_models_pinned_http import prepare_pinned_http_request
from orcia_core.orchestration.ai_models_records import LlmProtocolMode


@pytest.mark.asyncio
async def test_discover_openai_compatible_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/models"
        assert request.headers.get("Authorization") == "Bearer sk-test-openai"
        return httpx.Response(
            200,
            json={
                "data": [
                    {"id": "gpt-4o", "object": "model", "owned_by": "openai"},
                    {"id": "text-embedding-3-small", "object": "model", "owned_by": "openai"},
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_models_from_provider(
            http_client=client,
            endpoint_uri="https://api.openai.com/v1",
            protocol_mode="openai_compatible",
            provider_slug="openai",
            api_key="sk-test-openai",  # pragma: allowlist secret
        )

    assert len(models) == 2
    assert models[0].id == "gpt-4o"
    assert models[0].usage_hint == "unknown"
    assert models[0].owned_by == "openai"
    assert models[1].id == "text-embedding-3-small"
    assert models[1].usage_hint == "unknown"


@pytest.mark.asyncio
async def test_discover_ollama_v1_models_format() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/models"
        return httpx.Response(
            200,
            json={
                "models": [
                    {"name": "llama3.2:latest"},
                    {"name": "nomic-embed-text:latest"},
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_models_from_provider(
            http_client=client,
            endpoint_uri="http://localhost:11434/v1",
            protocol_mode="openai_compatible",
            provider_slug="ollama",
        )

    assert len(models) == 2
    assert [m.id for m in models] == ["llama3.2:latest", "nomic-embed-text:latest"]
    assert all(m.usage_hint == "unknown" for m in models)


@pytest.mark.asyncio
async def test_discover_ollama_fallback_to_api_tags() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/models":
            return httpx.Response(404, text="Not Found")
        if request.url.path == "/api/tags":
            return httpx.Response(
                200,
                json={
                    "models": [
                        {"name": "qwen2.5-coder:7b"},
                        {"name": "bge-m3:latest"},
                    ]
                },
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_models_from_provider(
            http_client=client,
            endpoint_uri="http://localhost:11434",
            protocol_mode="openai_compatible",
            provider_slug="ollama",
        )

    assert len(models) == 2
    assert [m.id for m in models] == ["bge-m3:latest", "qwen2.5-coder:7b"]


@pytest.mark.asyncio
async def test_discover_anthropic_messages_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/models"
        assert request.headers.get("x-api-key") == "sk-ant-test"
        assert request.headers.get("anthropic-version") == "2023-06-01"
        return httpx.Response(
            200,
            json={
                "data": [
                    {
                        "id": "claude-3-5-sonnet-20241022",
                        "display_name": "Claude 3.5 Sonnet",
                        "type": "model",
                    },
                    {
                        "id": "claude-3-5-haiku-20241022",
                        "display_name": "Claude 3.5 Haiku",
                        "type": "model",
                    },
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_models_from_provider(
            http_client=client,
            endpoint_uri="https://api.anthropic.com/v1",
            protocol_mode="anthropic_messages",
            provider_slug="anthropic",
            api_key="sk-ant-test",  # pragma: allowlist secret
        )

    assert len(models) == 2
    assert models[0].id == "claude-3-5-haiku-20241022"
    assert models[0].usage_hint == "chat"
    assert models[1].id == "claude-3-5-sonnet-20241022"
    assert models[1].usage_hint == "chat"


@pytest.mark.asyncio
async def test_discover_gemini_native_success_with_pagination_and_usage_hints() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1beta/models"
        assert request.url.params.get("pageSize") == "1000"
        assert request.headers.get("x-goog-api-key") == "gemini-api-key-test"
        page_token = request.url.params.get("pageToken")
        if not page_token:
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "name": "models/gemini-1.5-pro",
                            "displayName": "Gemini 1.5 Pro",
                            "description": "Mid-size multimodal model",
                            "supportedGenerationMethods": ["generateContent", "countTokens"],
                        },
                        {
                            "name": "models/text-embedding-004",
                            "displayName": "Text Embedding 004",
                            "description": "Embedding model",
                            "supportedGenerationMethods": ["embedContent", "batchEmbedContents"],
                        },
                    ],
                    "nextPageToken": "token-page-2",
                },
            )
        elif page_token == "token-page-2":
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "name": "models/gemini-1.5-flash",
                            "displayName": "Gemini 1.5 Flash",
                            "supportedGenerationMethods": ["generateContent"],
                        },
                        {
                            "name": "models/custom-hybrid",
                            "displayName": "Custom Hybrid",
                            "supportedGenerationMethods": ["generateContent", "embedContent"],
                        },
                    ]
                },
            )
        return httpx.Response(400)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_models_from_provider(
            http_client=client,
            endpoint_uri="https://generativelanguage.googleapis.com",
            protocol_mode="gemini_native",
            provider_slug="google",
            api_key="gemini-api-key-test",  # pragma: allowlist secret
        )

    assert len(models) == 4
    by_id = {m.id: m for m in models}
    assert by_id["gemini-1.5-pro"].usage_hint == "chat"
    assert by_id["gemini-1.5-flash"].usage_hint == "chat"
    assert by_id["text-embedding-004"].usage_hint == "embedding"
    assert by_id["custom-hybrid"].usage_hint == "unknown"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("endpoint_uri", "expected_path"),
    [
        ("https://generativelanguage.googleapis.com", "/v1beta/models"),
        ("https://generativelanguage.googleapis.com/", "/v1beta/models"),
        ("https://generativelanguage.googleapis.com/v1beta", "/v1beta/models"),
        ("https://generativelanguage.googleapis.com/v1", "/v1/models"),
        ("https://generativelanguage.googleapis.com/v1/models", "/v1/models"),
        ("https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash", "/v1/models"),
    ],
)
async def test_discover_gemini_native_endpoint_url_variants(
    endpoint_uri: str, expected_path: str
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == expected_path
        assert "/v1/v1beta" not in str(request.url)
        assert request.headers.get("x-goog-api-key") == "gemini-api-key-test"
        return httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": "models/gemini-2.5-flash",
                        "displayName": "Gemini 2.5 Flash",
                        "supportedGenerationMethods": ["generateContent"],
                    }
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_models_from_provider(
            http_client=client,
            endpoint_uri=endpoint_uri,
            protocol_mode="gemini_native",
            provider_slug="google",
            api_key="gemini-api-key-test",  # pragma: allowlist secret
        )

    assert [m.id for m in models] == ["gemini-2.5-flash"]
    assert models[0].usage_hint == "chat"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("endpoint_uri", "expected_path", "expect_gemini_native"),
    [
        ("https://generativelanguage.googleapis.com/v1", "/v1/models", True),
        (
            "https://generativelanguage.googleapis.com/v1beta/openai",
            "/v1beta/openai/v1/models",
            False,
        ),
        ("https://generativelanguage.googleapis.com/v1/openai", "/v1/openai/v1/models", False),
    ],
)
async def test_discover_gemini_native_fallback_and_openai_preservation(
    endpoint_uri: str, expected_path: str, expect_gemini_native: bool
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == expected_path
        if expect_gemini_native:
            assert request.headers.get("x-goog-api-key") == "test-key"
            assert request.headers.get("Authorization") is None
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "name": "models/gemini-2.5-pro",
                            "supportedGenerationMethods": ["generateContent"],
                        }
                    ]
                },
            )
        assert request.headers.get("Authorization") == "Bearer test-key"
        assert request.headers.get("x-goog-api-key") is None
        return httpx.Response(200, json={"data": [{"id": "gemini-2.5-pro"}]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_models_from_provider(
            http_client=client,
            endpoint_uri=endpoint_uri,
            protocol_mode="openai_compatible",
            provider_slug=None,
            api_key="test-key",  # pragma: allowlist secret
        )

    assert [m.id for m in models] == ["gemini-2.5-pro"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("endpoint_uri", "protocol_mode"),
    [
        ("http://169.254.169.254/latest/meta-data", "openai_compatible"),
        ("http://169.254.169.254/v1", "gemini_native"),
    ],
)
async def test_discover_ssrf_guard_blocks_cloud_metadata(
    endpoint_uri: str, protocol_mode: LlmProtocolMode
) -> None:
    async with httpx.AsyncClient() as client:
        with pytest.raises(UnsafeLlmEndpointUrlError) as exc_info:
            await discover_models_from_provider(
                http_client=client,
                endpoint_uri=endpoint_uri,
                protocol_mode=protocol_mode,
            )
        assert exc_info.value.http_status == 422
        assert exc_info.value.error_code == "ERR_UNSAFE_LLM_ENDPOINT_URL"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    (
        "endpoint_uri",
        "protocol_mode",
        "provider_slug",
        "api_key",
        "status_code",
        "error_to_raise",
        "expected_exc",
        "expected_status",
        "expected_code",
    ),
    [
        (
            "https://api.openai.com/v1",
            "openai_compatible",
            None,
            "bad-key",  # pragma: allowlist secret
            401,
            None,
            ModelDiscoveryAuthFailedError,
            401,
            "ERR_MODEL_DISCOVERY_AUTH_FAILED",
        ),
        (
            "https://api.anthropic.com/v1",
            "anthropic_messages",
            None,
            "restricted-key",  # pragma: allowlist secret
            403,
            None,
            ModelDiscoveryAuthFailedError,
            401,
            "ERR_MODEL_DISCOVERY_AUTH_FAILED",
        ),
        (
            "https://api.mistral.ai/v1",
            "openai_compatible",
            None,
            "key",  # pragma: allowlist secret
            None,
            httpx.ConnectTimeout("Connection timed out"),
            ModelDiscoveryNetworkError,
            502,
            "ERR_MODEL_DISCOVERY_NETWORK_ERROR",
        ),
        (
            "https://api.mistral.ai",
            "openai_compatible",
            None,
            None,
            None,
            httpx.ConnectError("Connect error"),
            ModelDiscoveryNetworkError,
            502,
            "ERR_MODEL_DISCOVERY_NETWORK_ERROR",
        ),
        (
            "https://custom-proxy.internal/v1",
            "openai_compatible",
            "custom",
            None,
            404,
            None,
            ModelDiscoveryEndpointNotFoundError,
            404,
            "ERR_MODEL_DISCOVERY_NOT_SUPPORTED",
        ),
        (
            "https://api.mistral.ai",
            "openai_compatible",
            None,
            None,
            500,
            None,
            ModelDiscoveryNetworkError,
            502,
            "ERR_MODEL_DISCOVERY_NETWORK_ERROR",
        ),
        (
            "http://localhost:11434/v1",
            "openai_compatible",
            "local-ollama",
            None,
            404,
            None,
            ModelDiscoveryEndpointNotFoundError,
            404,
            "ERR_MODEL_DISCOVERY_NOT_SUPPORTED",
        ),
        (
            "https://generativelanguage.googleapis.com",
            "gemini_native",
            None,
            None,
            None,
            httpx.ReadTimeout("Gemini timeout"),
            ModelDiscoveryNetworkError,
            502,
            "ERR_MODEL_DISCOVERY_NETWORK_ERROR",
        ),
        (
            "https://generativelanguage.googleapis.com",
            "gemini_native",
            None,
            None,
            None,
            httpx.ConnectError("Gemini connect failed"),
            ModelDiscoveryNetworkError,
            502,
            "ERR_MODEL_DISCOVERY_NETWORK_ERROR",
        ),
        (
            "https://generativelanguage.googleapis.com",
            "gemini_native",
            None,
            None,
            404,
            None,
            ModelDiscoveryEndpointNotFoundError,
            404,
            "ERR_MODEL_DISCOVERY_NOT_SUPPORTED",
        ),
        (
            "https://generativelanguage.googleapis.com/v1",
            "gemini_native",
            None,
            None,
            404,
            None,
            ModelDiscoveryEndpointNotFoundError,
            404,
            "ERR_MODEL_DISCOVERY_NOT_SUPPORTED",
        ),
        (
            "https://generativelanguage.googleapis.com",
            "gemini_native",
            None,
            None,
            500,
            None,
            ModelDiscoveryNetworkError,
            502,
            "ERR_MODEL_DISCOVERY_NETWORK_ERROR",
        ),
        (
            "https://api.anthropic.com",
            "anthropic_messages",
            None,
            None,
            None,
            httpx.ReadTimeout("Anthropic timeout"),
            ModelDiscoveryNetworkError,
            502,
            "ERR_MODEL_DISCOVERY_NETWORK_ERROR",
        ),
        (
            "https://api.anthropic.com",
            "anthropic_messages",
            None,
            None,
            None,
            httpx.ConnectError("Anthropic connect failed"),
            ModelDiscoveryNetworkError,
            502,
            "ERR_MODEL_DISCOVERY_NETWORK_ERROR",
        ),
        (
            "https://api.anthropic.com",
            "anthropic_messages",
            None,
            None,
            404,
            None,
            ModelDiscoveryEndpointNotFoundError,
            404,
            "ERR_MODEL_DISCOVERY_NOT_SUPPORTED",
        ),
        (
            "https://api.anthropic.com",
            "anthropic_messages",
            None,
            None,
            500,
            None,
            ModelDiscoveryNetworkError,
            502,
            "ERR_MODEL_DISCOVERY_NETWORK_ERROR",
        ),
    ],
    ids=[
        "openai_401",
        "anthropic_403",
        "openai_connect_timeout",
        "openai_connect_error",
        "openai_404",
        "openai_500",
        "ollama_fallback_404",
        "gemini_read_timeout",
        "gemini_connect_error",
        "gemini_404",
        "gemini_v1_404",
        "gemini_500",
        "anthropic_read_timeout",
        "anthropic_connect_error",
        "anthropic_404",
        "anthropic_500",
    ],
)
async def test_discover_provider_error_mapping(
    endpoint_uri: str,
    protocol_mode: LlmProtocolMode,
    provider_slug: str | None,
    api_key: str | None,
    status_code: int | None,
    error_to_raise: Exception | None,
    expected_exc: type[Exception],
    expected_status: int,
    expected_code: str,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if error_to_raise is not None:
            raise error_to_raise
        assert status_code is not None
        return httpx.Response(status_code, json={"error": "Provider error"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(expected_exc) as exc_info:
            await discover_models_from_provider(
                http_client=client,
                endpoint_uri=endpoint_uri,
                protocol_mode=protocol_mode,
                provider_slug=provider_slug,
                api_key=api_key,
            )
        assert exc_info.value.http_status == expected_status  # type: ignore[attr-defined]
        assert exc_info.value.error_code == expected_code  # type: ignore[attr-defined]


@pytest.mark.asyncio
async def test_discover_gemini_native_hoists_pinned_http_request_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pin_calls = 0
    original_prepare = prepare_pinned_http_request

    async def spy_prepare(*args: object, **kwargs: object) -> object:
        nonlocal pin_calls
        pin_calls += 1
        return await original_prepare(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(ai_models_discovery_dialects, "prepare_pinned_http_request", spy_prepare)
    seen_pages: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params.get("pageSize") == "1000"
        token = request.url.params.get("pageToken")
        seen_pages.append(token)
        if token is None:
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "name": "models/gemini-2.5-pro",
                            "supportedGenerationMethods": ["generateContent"],
                        }
                    ],
                    "nextPageToken": "page-2",
                },
            )
        return httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": "models/gemini-4-neon",
                        "supportedGenerationMethods": ["generateContent"],
                    }
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_gemini_native(
            http_client=client,
            base_url="https://generativelanguage.googleapis.com/v1",
            api_key="AIza-test",  # pragma: allowlist secret
            timeout_seconds=5.0,
            instance="/test",
        )

    assert pin_calls == 1
    assert seen_pages == [None, "page-2"]
    assert [m.id for m in models] == ["gemini-2.5-pro", "gemini-4-neon"]


@pytest.mark.asyncio
async def test_discover_gemini_native_caps_pages_at_five() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert request.url.params.get("pageSize") == "1000"
        return httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": f"models/gemini-4-model-{calls}",
                        "supportedGenerationMethods": ["generateContent"],
                    }
                ],
                "nextPageToken": f"tok-{calls}",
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

    assert calls == 5
    assert [m.id for m in models] == [f"gemini-4-model-{i}" for i in range(1, 6)]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("token_sequence", "expected_calls"),
    [
        (["tok-a", "tok-a"], 2),
        (["tok-a", "tok-b", "tok-a"], 3),
    ],
)
async def test_discover_gemini_native_breaks_on_next_page_token_cycle(
    token_sequence: list[str],
    expected_calls: int,
) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        assert request.url.params.get("pageSize") == "1000"
        idx = calls
        calls += 1
        return httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": f"models/gemini-cycle-{idx}",
                        "supportedGenerationMethods": ["generateContent"],
                    }
                ],
                "nextPageToken": token_sequence[idx],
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

    assert calls == expected_calls
    assert len(models) == expected_calls


@pytest.mark.asyncio
async def test_discover_gemini_native_shared_monotonic_deadline_and_partial_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = [100.0]
    calls_deadline = 0

    def handler_deadline(_req: httpx.Request) -> httpx.Response:
        nonlocal calls_deadline
        calls_deadline += 1
        clock[0] = 106.0
        return httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": "models/gemini-3.8-flash",
                        "supportedGenerationMethods": ["generateContent"],
                    }
                ],
                "nextPageToken": "page-2",
            },
        )

    with monkeypatch.context() as mp:
        mp.setattr(time, "monotonic", lambda: clock[0])
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler_deadline)) as client:
            partial = await discover_gemini_native(
                http_client=client,
                base_url="https://generativelanguage.googleapis.com/v1beta",
                api_key="AIza-test",  # pragma: allowlist secret
                timeout_seconds=5.0,
                instance="/test",
            )

    assert calls_deadline == 1
    assert [m.id for m in partial] == ["gemini-3.8-flash"]

    def handler_page2_timeout(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("pageToken") == "page-2":
            raise httpx.ReadTimeout("page 2 timeout")
        return httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": "models/gemini-4-carbon",
                        "supportedGenerationMethods": ["generateContent"],
                    }
                ],
                "nextPageToken": "page-2",
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler_page2_timeout)) as client:
        partial_timeout = await discover_gemini_native(
            http_client=client,
            base_url="https://generativelanguage.googleapis.com/v1beta",
            api_key="AIza-test",  # pragma: allowlist secret
            timeout_seconds=5.0,
            instance="/test",
        )
    assert [m.id for m in partial_timeout] == ["gemini-4-carbon"]

    def handler_page1_timeout(_req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("page 1 timeout")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler_page1_timeout)) as client:
        with pytest.raises(ModelDiscoveryNetworkError):
            await discover_gemini_native(
                http_client=client,
                base_url="https://generativelanguage.googleapis.com/v1beta",
                api_key="AIza-test",  # pragma: allowlist secret
                timeout_seconds=5.0,
                instance="/test",
            )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler_deadline)) as client:
        with pytest.raises(ModelDiscoveryNetworkError):
            await discover_gemini_native(
                http_client=client,
                base_url="https://generativelanguage.googleapis.com/v1beta",
                api_key="AIza-test",  # pragma: allowlist secret
                timeout_seconds=0.0,
                instance="/test",
            )


@pytest.mark.asyncio
async def test_discover_gemini_native_allows_up_to_1000_models_and_deduplicates() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params.get("pageSize") == "1000"
        token = request.url.params.get("pageToken")
        if token is None:
            page1 = [
                {
                    "name": f"models/gemini-m-{i:04d}",
                    "supportedGenerationMethods": ["generateContent"],
                }
                for i in range(600)
            ]
            return httpx.Response(200, json={"models": page1, "nextPageToken": "page-2"})
        page2 = [
            {
                "name": "models/gemini-m-0001",  # duplicate across pages
                "supportedGenerationMethods": ["generateContent"],
            },
            *[
                {
                    "name": f"models/gemini-m-{i:04d}",
                    "supportedGenerationMethods": ["generateContent"],
                }
                for i in range(600, 1200)
            ],
        ]
        return httpx.Response(200, json={"models": page2})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        models = await discover_gemini_native(
            http_client=client,
            base_url="https://generativelanguage.googleapis.com/v1beta",
            api_key="AIza-test",  # pragma: allowlist secret
            timeout_seconds=5.0,
            instance="/test",
        )

    ids = [m.id for m in models]
    assert len(ids) == 1000
    assert len(set(ids)) == 1000
    assert ids[0] == "gemini-m-0000"
    assert ids[-1] == "gemini-m-0999"
