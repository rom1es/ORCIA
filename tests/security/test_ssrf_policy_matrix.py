"""Canonical SSRF Policy & URL Safety Security Matrix (`AD-21` Rule 7, `NFR-SEC-1`).

Consolidates SSRF test matrices across:
- `orcia_core.permissions.ssrf_guard` (`is_safe_llm_endpoint_url`, `validate_safe_llm_endpoint_url`)
- `orcia_core.orchestration.remote_test_bench` (`is_safe_llm_endpoint_url` with
  `allow_private_network`)
- `orcia_core.permissions.enterprise_connectors` (`validate_safe_connector_base_url`)
- `orcia_core.observability._internal.url_guard` (`is_safe_observability_endpoint_url`,
  `validate_safe_log_sink_url`)
"""

from __future__ import annotations

import pytest

from orcia_api.routers.assistant_llm_providers import (
    is_safe_llm_endpoint_url as router_is_safe_llm_endpoint_url,
)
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
from orcia_core.permissions.enterprise_connectors import validate_safe_connector_base_url
from orcia_core.permissions.errors import UnsafeConnectorEndpointUrlError
from orcia_core.permissions.ssrf_guard import is_safe_llm_endpoint_url

pytestmark = [pytest.mark.security, pytest.mark.story("34.3a")]


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "http://169.254.169.254/latest/meta-data/",
        "http://169.254.10.20:8080/v1",
        "http://169.254.0.1/v1/chat",
        "http://[fe80::1]/v1",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://sub.google.internal/token",
        "http://metadata.azure.com/metadata/instance",
        "http://100.100.100.200/latest/meta-data/",
        "http://0.0.0.0:8000",
        "http://224.0.0.1/stream",
        "https://user:pass@llm.partner.io/v1",  # pragma: allowlist secret
        "ftp://example.com/model",
        "file:///etc/passwd",
        "http://example.com/v1",
        "http://api.openai.com:5432/v1",
    ],
)
def test_llm_ssrf_guard_blocks_dangerous_endpoints(url: str) -> None:
    assert not is_safe_llm_endpoint_url(url), f"URL should be blocked: {url}"
    assert not router_is_safe_llm_endpoint_url(url)
    with pytest.raises(UnsafeLlmEndpointUrlError) as exc_info:
        validate_safe_llm_endpoint_url(url)
    assert exc_info.value.error_code == "ERR_UNSAFE_LLM_ENDPOINT_URL"


@pytest.mark.parametrize(
    "url",
    [
        "https://api.anthropic.com/v1",
        "https://api.openai.com/v1",
        "https://generativelanguage.googleapis.com/v1beta",
        "https://api.github.com",
        "http://localhost:11434/v1",
        "http://127.0.0.1:11434/v1",
        "http://[::1]:11434/v1",
        "http://ollama.local:11434/v1",
        "http://vllm.local:8000/v1",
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
def test_remote_bench_ssrf_policy_matrix(
    url: str,
    allow_private: bool,
    expected: bool,
) -> None:
    assert bench_is_safe_llm_endpoint_url(url, allow_private_network=allow_private) is expected


@pytest.mark.parametrize(
    "unsafe_url",
    [
        "",
        "   ",
        "ftp://gitlab.corp.internal/api",
        "http://169.254.169.254/latest/meta-data/",
        "https://169.254.10.42/iam/security-credentials",
        "http://[fe80::1]/metadata",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://sub.google.internal/token",
        "http://100.100.100.200/latest/meta-data/",
        "http://0.0.0.0:8080/",
    ],
)
def test_connector_base_url_ssrf_blocks_unsafe_targets(unsafe_url: str) -> None:
    with pytest.raises(UnsafeConnectorEndpointUrlError) as exc_info:
        validate_safe_connector_base_url(unsafe_url, instance="/api/v1/settings/connectors")
    assert exc_info.value.http_status == 422
    assert exc_info.value.error_code == "ERR_UNSAFE_CONNECTOR_ENDPOINT_URL"


@pytest.mark.parametrize(
    ("valid_url", "expected"),
    [
        ("https://gitlab.corp.internal/", "https://gitlab.corp.internal"),
        ("https://jira.corp.local:8443", "https://jira.corp.local:8443"),
        ("https://confluence.entreprise.fr/wiki/", "https://confluence.entreprise.fr/wiki"),
        (
            "https://sso.entreprise.internal/realms/orcia",
            "https://sso.entreprise.internal/realms/orcia",
        ),
    ],
)
def test_connector_base_url_ssrf_accepts_internal_domains(valid_url: str, expected: str) -> None:
    assert validate_safe_connector_base_url(valid_url) == expected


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
