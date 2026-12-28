"""Canonical SSRF Policy & URL Safety Security Matrix (`AD-21` Rule 7, `NFR-SEC-1`).

Covers `ssrf_guard`, `remote_test_bench`, `enterprise_connectors`, and `observability.url_guard`.
"""

from __future__ import annotations

import socket
from typing import Any, cast
from urllib.parse import urlsplit

import httpx
import pytest

from orcia_api.routers.assistant_llm_bridge import (
    is_safe_llm_endpoint_url as bridge_is_safe_llm_endpoint_url,
)
from orcia_api.routers.assistant_llm_providers import (
    is_safe_llm_endpoint_url as router_is_safe_llm_endpoint_url,
)
from orcia_core.bootstrap._internal.litellm_adapter import LiteLLMAdapter
from orcia_core.observability import ElasticsearchLogSinkAdapter
from orcia_core.observability._internal.url_guard import (
    is_safe_observability_endpoint_url,
    validate_safe_log_sink_url,
)
from orcia_core.observability.errors import UnsafeLogSinkUrlError
from orcia_core.orchestration.ai_models_crypto import validate_safe_llm_endpoint_url
from orcia_core.orchestration.ai_models_errors import UnsafeLlmEndpointUrlError
from orcia_core.orchestration.remote_test_bench import (
    is_safe_llm_endpoint_url as bench_is_safe_llm_endpoint_url,
)
from orcia_core.orchestration.ssrf_guard import resolve_and_pin_safe_endpoint_url
from orcia_core.orchestration.ssrf_policy import check_endpoint_url_policy
from orcia_core.permissions import ssrf_guard
from orcia_core.permissions.enterprise_connectors import (
    normalize_and_validate_git_uri,
    validate_safe_connector_base_url,
)
from orcia_core.permissions.enterprise_connectors_crypto import NormalizedGitUri
from orcia_core.permissions.errors import UnsafeConnectorEndpointUrlError
from orcia_core.permissions.ssrf_guard import is_safe_llm_endpoint_url
from orcia_core.rag.adapters.embedding_httpx import HttpxOpenAiCompatibleEmbeddingAdapter
from orcia_kernel.ports import SecretProviderPort, SecretRef, WorkspaceEnvelopeKeyRecord

pytestmark = [pytest.mark.security, pytest.mark.story("34.3a")]
_SSO_URL = "https://sso.entreprise.internal/realms/orcia"
_GL_INT = "ssh://git@gitlab.corp.internal:2222/team/app.git"
_GIT_URI_CASES = [
    ("git@github.com:org/repo.git", "ssh://git@github.com/org/repo.git"),
    ("git@GitHub.COM.:/org/repo.git/", "ssh://git@github.com/org/repo.git"),
    ("git@[2001:db8:1:2:3:4:5:6]:org/repo.git", "ssh://git@[2001:db8:1:2:3:4:5:6]/org/repo.git"),
    ("git@[2001:db8::1]:org/repo.git", "ssh://git@[2001:db8::1]/org/repo.git"),
    ("ssh://git@gitlab.corp/r.git", "ssh://git@gitlab.corp/r.git"),
    ("ssh://gitlab.corp/r.git", "ssh://gitlab.corp/r.git"),
    ("ssh://git@[2001:db8::1]:2222/team/app.git", "ssh://git@[2001:db8::1]:2222/team/app.git"),
    ("  https://GitHub.COM./org/repo/  ", "https://github.com/org/repo"),
    ("http://git.corp.local:8080/org/repo/", "http://git.corp.local:8080/org/repo"),
    ("HTTPS://github.com", "https://github.com"),
    (f"{_GL_INT}/", _GL_INT),
]


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "http://169.254.169.254/latest/meta-data/",
        "http://169.254.10.20:8080/v1",
        "http://169.254.0.1/v1/chat",
        "http://[fe80::1]/v1",
        "http://[fe80::1]:8080/v1",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://sub.google.internal/token",
        "http://metadata.azure.com/metadata/instance",
        "http://100.100.100.200/latest/meta-data/",
        "http://0.0.0.0:8000",
        "http://224.0.0.1/stream",
        "https://user:pass@llm.partner.io/v1",  # pragma: allowlist secret
        "ftp://example.com/model",
        "ftp://api.openai.com/v1",
        "file:///etc/passwd",
        "http://example.com/v1",
        "https://api.example.com/v1",
        "http://api.openai.com:5432/v1",
    ],
)
def test_llm_ssrf_guard_blocks_dangerous_endpoints(url: str) -> None:
    assert not is_safe_llm_endpoint_url(url), f"URL should be blocked: {url}"
    assert not router_is_safe_llm_endpoint_url(url)
    assert not bridge_is_safe_llm_endpoint_url(url)
    with pytest.raises(UnsafeLlmEndpointUrlError) as exc_info:
        validate_safe_llm_endpoint_url(url)
    assert exc_info.value.error_code == "ERR_UNSAFE_LLM_ENDPOINT_URL"


@pytest.mark.parametrize(
    "url",
    [
        "https://api.anthropic.com/v1",
        "https://api.anthropic.com/v1/messages",
        "https://api.openai.com",
        "https://api.openai.com/v1",
        "https://api.mistral.ai",
        "https://generativelanguage.googleapis.com/v1beta",
        "https://api.github.com",
        "http://localhost:11434/api",
        "http://localhost:11434/v1",
        "http://127.0.0.1:11434/v1",
        "http://[::1]:11434/v1",
        "http://ollama.local:11434/v1",
        "http://ollama.cluster.local:11434",
        "http://vllm.local:8000/v1",
        "http://vllm.ai.internal:8000/v1",
        "http://ollama.internal:11434/v1",
        "http://llm.internal/v1",
        "http://gitnexus-mcp:8095/mcp",
        "http://gitnexus.local:8095/mcp",
        "http://sourcegraph.internal:3080/mcp",
        "https://gitlab.internal/api/v4",
    ],
)
def test_llm_ssrf_guard_allows_legitimate_endpoints(url: str) -> None:
    assert is_safe_llm_endpoint_url(url), f"Legitimate destination should be allowed: {url}"
    assert router_is_safe_llm_endpoint_url(url)
    assert bridge_is_safe_llm_endpoint_url(url)
    assert validate_safe_llm_endpoint_url(url) == url


@pytest.mark.parametrize(
    ("url", "allow_private", "expected"),
    [
        ("http://169.254.169.254/latest/meta-data", False, False),
        ("http://169.254.169.254/latest/meta-data", True, False),
        ("http://[fe80::1]/metadata", False, False),
        ("http://[fe80::1]/metadata", True, False),
        ("http://metadata.google.internal/computeMetadata/v1/", False, False),
        ("http://metadata.google.internal/computeMetadata/v1/", True, False),
        ("https://sub.google.internal/secret", True, False),
        ("http://100.100.100.200/latest/meta-data", True, False),
        ("http://localhost:8000/api", False, False),
        ("http://localhost:8000/api", True, True),
        ("http://10.0.0.15:8080/mcp", False, False),
        ("http://10.0.0.15:8080/mcp", True, True),
        ("http://0.0.0.0:8000", True, False),
        ("http://224.0.0.1/stream", True, False),
        ("https://user:pass@mcp.partner.io/sse", True, False),  # pragma: allowlist secret
        ("ftp://mcp.partner.io/file", True, False),
        ("", False, False),
        ("https://mcp.partner.io/sse", False, True),
    ],
)
def test_remote_bench_ssrf_policy_matrix(url: str, allow_private: bool, expected: bool) -> None:
    assert bench_is_safe_llm_endpoint_url(url, allow_private_network=allow_private) is expected


@pytest.mark.parametrize(
    ("unsafe_url", "allow_smtp"),
    [
        ("", False),
        ("   ", False),
        ("ftp://gitlab.corp.internal/api", False),
        ("smtp://mail.corp.internal", False),
        ("https://[::1/bad", False),
        ("http://-evil.com/api", False),
        ("http://metadata/v1", False),
        ("http://instance-data/v1", False),
        ("http://169.254.169.254/latest/meta-data/", False),
        ("https://169.254.10.42/iam/security-credentials", False),
        ("http://[fe80::1]/metadata", False),
        ("http://metadata.google.internal/computeMetadata/v1/", False),
        ("http://sub.google.internal/token", False),
        ("http://100.100.100.200/latest/meta-data/", False),
        ("http://0.0.0.0:8080/", False),
        ("http://224.0.0.1/stream", False),
        ("http://[::]/v1", False),
        ("smtp://169.254.169.254/relay", True),
        ("https://github.com:5432/", False),
    ],
)
def test_connector_base_url_ssrf_blocks_unsafe_targets(unsafe_url: str, allow_smtp: bool) -> None:
    inst = "/api/v1/settings/connectors"
    with pytest.raises(UnsafeConnectorEndpointUrlError) as exc_info:
        validate_safe_connector_base_url(unsafe_url, instance=inst, allow_smtp_schemes=allow_smtp)
    assert exc_info.value.http_status == 422
    assert exc_info.value.error_code == "ERR_UNSAFE_CONNECTOR_ENDPOINT_URL"
    assert exc_info.value.instance == inst


@pytest.mark.parametrize(
    ("valid_url", "allow_smtp", "expected"),
    [
        ("https://gitlab.corp.internal/", False, "https://gitlab.corp.internal"),
        ("http://git.corp.local/", False, "http://git.corp.local"),
        ("  HTTPS://GitHub.COM/  ", False, "HTTPS://GitHub.COM"),
        ("https://jira.corp.local:8443", False, "https://jira.corp.local:8443"),
        ("https://confluence.entreprise.fr/wiki/", False, "https://confluence.entreprise.fr/wiki"),
        (_SSO_URL, False, _SSO_URL),
        ("smtp://mail.corp.internal/", True, "smtp://mail.corp.internal"),
        ("smtps://mail.corp.local:465/", True, "smtps://mail.corp.local:465"),
    ],
)
def test_connector_base_url_ssrf_accepts_internal_domains(
    valid_url: str, allow_smtp: bool, expected: str
) -> None:
    assert validate_safe_connector_base_url(valid_url, allow_smtp_schemes=allow_smtp) == expected


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "   ",
        "ftp://opensearch.local:9200",
        "http://user:pass@opensearch.local:9200",  # pragma: allowlist secret
        "http://169.254.169.254/latest/meta-data/",
        "http://[fe80::1]:9200/",
        "http://[fe80::1]:9200/_cluster/health",
        "http://metadata.google.internal/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://sub.google.internal/",
        "http://100.100.100.200/",
        "http://100.100.100.200/latest/meta-data/",
        "http://0.0.0.0:9200/",
        "http://224.0.0.1:9200/",
    ],
)
def test_log_sink_ssrf_blocks_unsafe_urls(bad_url: str) -> None:
    assert is_safe_observability_endpoint_url(bad_url) is False
    with pytest.raises(UnsafeLogSinkUrlError):
        validate_safe_log_sink_url(bad_url)
    with pytest.raises(UnsafeLogSinkUrlError):
        ElasticsearchLogSinkAdapter(bad_url)


@pytest.mark.parametrize(
    ("good_url", "expected"),
    [
        ("http://localhost:9200", "http://localhost:9200"),
        ("http://opensearch.orcia.local:9200/", "http://opensearch.orcia.local:9200"),
        ("https://logs.corp.internal:9200", "https://logs.corp.internal:9200"),
    ],
)
def test_log_sink_ssrf_allows_local_and_internal_urls(good_url: str, expected: str) -> None:
    assert is_safe_observability_endpoint_url(good_url) is True
    assert validate_safe_log_sink_url(good_url) == expected


@pytest.mark.story("26.1")
@pytest.mark.asyncio
async def test_ssrf_policy_credentials_ports_private_names_and_empty_dns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cover embedded credentials, invalid port, production private suffix, and empty DNS."""
    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.delenv("ORCIA_LLM_ALLOWED_PRIVATE_HOSTS", raising=False)

    for bad_url in (
        "http://user:pass@public.example.org/v1",  # pragma: allowlist secret
        "https://:443/v1",
        "https://public.example.org:99999/v1",
        "http://ollama.local:11434/v1",
    ):
        with pytest.raises(UnsafeLlmEndpointUrlError):
            validate_safe_llm_endpoint_url(bad_url)

    monkeypatch.delenv("ORCIA_ENV", raising=False)
    for blocked in (
        "http://localhost:11434/v1",
        "http://[::ffff:127.0.0.1]:11434/v1",
        "http://[::ffff:169.254.169.254]/latest/meta-data/",
    ):
        with pytest.raises(UnsafeLlmEndpointUrlError):
            validate_safe_llm_endpoint_url(blocked)

    monkeypatch.setenv("ORCIA_ENV", "local")
    with pytest.raises(UnsafeLlmEndpointUrlError):
        check_endpoint_url_policy("http://localhost:11434/v1", allow_private_network=False)

    monkeypatch.setattr(socket, "getaddrinfo", lambda *_a, **_kw: [])
    with pytest.raises(UnsafeLlmEndpointUrlError):
        await resolve_and_pin_safe_endpoint_url("https://empty.public.org/v1")

    pinned = await resolve_and_pin_safe_endpoint_url(
        "https://empty.public.org/v1", allow_unresolvable_in_mock=True
    )
    assert pinned.pinned_ip == "empty.public.org"


@pytest.mark.story("26.1")
@pytest.mark.asyncio
async def test_embedding_and_litellm_adapters_use_dns_pinning_and_redact_bearer_logs(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """[P1-3] Embedding and LiteLLM adapters invoke DNS pinning and never log Bearer token."""
    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.delenv("ORCIA_LLM_ALLOWED_PRIVATE_HOSTS", raising=False)

    monkeypatch.setattr(
        cast(Any, ssrf_guard).socket,
        "getaddrinfo",
        lambda *_a, **_kw: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 443))],
    )

    class _NoNetTransport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, _request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"data": [{"embedding": [0.0] * 1024}]})

    async with httpx.AsyncClient(transport=_NoNetTransport()) as client:
        emb = HttpxOpenAiCompatibleEmbeddingAdapter(
            http_client=client,
            endpoint_uri="https://rebind.public.org/v1",
            model_name="text-embedding-3-large",
        )
        with pytest.raises(UnsafeLlmEndpointUrlError):
            await emb.embed(["hello"])

        class _StaticSecretProvider(SecretProviderPort):
            def resolve_secret(self, _ref: SecretRef) -> str:
                return "sk-do-not-log-bearer-999"  # pragma: allowlist secret

            def store_secret(self, *_: object, **__: object) -> SecretRef:
                raise NotImplementedError

            def rotate_workspace_dek(self, *_: object, **__: object) -> WorkspaceEnvelopeKeyRecord:
                raise NotImplementedError

        llm = LiteLLMAdapter(
            base_url="https://rebind.public.org/v1",
            secret_provider=_StaticSecretProvider(),
            api_key_ref=SecretRef(uri="secret://vault/llm/key"),
            http_client=client,
        )
        with pytest.raises(UnsafeLlmEndpointUrlError):
            await llm._post_chat_completions({"model": "gpt-4o", "messages": []})

    captured = capsys.readouterr()
    assert "sk-do-not-log-bearer-999" not in captured.out + captured.err


@pytest.mark.parametrize(("raw_uri", "exp_uri"), _GIT_URI_CASES)
def test_git_uri_normalization_accepts_valid_remotes(raw_uri: str, exp_uri: str) -> None:
    p = urlsplit(exp_uri)
    res = normalize_and_validate_git_uri(raw_uri)
    assert res == NormalizedGitUri(exp_uri, p.scheme, p.hostname or "", p.port, p.path)
    assert res.normalized_uri == exp_uri


@pytest.mark.parametrize(
    "blocked_git_uri",
    [
        "",
        "   ",
        "http://169.254.169.254/a",
        "git@169.254.169.254:o/r.git",
        "http://[::ffff:169.254.169.254]/a",
        "git@[::ffff:169.254.169.254]:o/r.git",
        "http://[::ffff:0.0.0.0]/a",
        "http://2852039166/a",
        "http://0xa9fea9fe/a",
        "https://github.com:5432/org/repo.git",
        "https://github.com:6379/org/repo.git",
        "ssh://git@metadata.google.internal/org/repo.git",
        "ssh://git@METADATA.GOOGLE.INTERNAL./org/repo.git",
        "ssh://git@[fe80::1]/org/repo.git",
        "ssh://git@224.0.0.1/org/repo.git",
        "http://[::]/org/repo.git",
        "file:///etc/passwd",
        "ext::sh",
        "EXT:evil",
        "git@github.com::org/repo.git",
        "ftp://github.com/org/repo.git",
        "git://github.com/org/repo.git",
        "-u./evil",
        "--upload-pack=evil",
        "git@-evil:org/repo.git",
        "git@github.com:-evil/repo.git",
        "git@github.com:/",
        "git@github.com:org/../repo.git",
        "https://github.com/org/my repo.git",
        "https://github.com/org/\x07repo.git",
        "https://github.com:99999/org/repo.git",
        "https://github.com/org/repo.git;p=1",
        "https://github.com/org/repo.git#frag",
        "https://user@github.com/org/repo.git",
        "https://user:secret@github.com/org/repo.git",  # pragma: allowlist secret
        "https://github.com/org/repo.git?token=leak",  # pragma: allowlist secret
        "ssh://-evil@github.com/org/repo.git",
        "ssh://bad$user@github.com/org/repo.git",
        "ssh://git@github.com/../etc/passwd",
    ],
)
def test_git_uri_ssrf_and_flag_injection_blocks_unsafe_targets(blocked_git_uri: str) -> None:
    inst = "/api/v1/settings/connectors/test/probe"
    with pytest.raises(UnsafeConnectorEndpointUrlError) as exc_info:
        normalize_and_validate_git_uri(blocked_git_uri, instance=inst)
    assert exc_info.value.http_status == 422
    assert exc_info.value.error_code == "ERR_UNSAFE_CONNECTOR_ENDPOINT_URL"
    assert exc_info.value.instance == inst
