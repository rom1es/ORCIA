"""Unit tests for AI Models Discovery client (`Story 19.2`, `AD-24.2`)."""

from __future__ import annotations

import httpx
import pytest

from orcia_core.orchestration.ai_models_discovery import (
    discover_models_from_provider,
)
from orcia_core.orchestration.ai_models_errors import (
    ModelDiscoveryAuthFailedError,
    ModelDiscoveryEndpointNotFoundError,
    ModelDiscoveryNetworkError,
    UnsafeLlmEndpointUrlError,
)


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
async def test_discover_ssrf_guard_blocks_cloud_metadata() -> None:
    async with httpx.AsyncClient() as client:
        with pytest.raises(UnsafeLlmEndpointUrlError) as exc_info:
            await discover_models_from_provider(
                http_client=client,
                endpoint_uri="http://169.254.169.254/latest/meta-data",
                protocol_mode="openai_compatible",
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
        "gemini_500",
        "anthropic_read_timeout",
        "anthropic_connect_error",
        "anthropic_404",
        "anthropic_500",
    ],
)
async def test_discover_provider_error_mapping(
    endpoint_uri: str,
    protocol_mode: str,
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
