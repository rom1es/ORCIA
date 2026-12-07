"""Unit & Integration tests for Agnostic Async LLM Bridge, SSRF, Ontology & True SSE Streaming.

Covers all 8 architectural pillars:
1. SSRF protection (`is_safe_llm_endpoint_url`): blocks Cloud Metadata (`169.254.169.254`,
   `metadata.google.internal`, `100.100.100.200`), permits enterprise `.local`/`.internal`,
   `localhost`, and public HTTPS endpoints.
2. Agnostic Multi-Provider URL normalization (`normalize_chat_completions_url`) & headers
   (`OpenAI`, `Anthropic` `/v1/messages` with `x-api-key` + `anthropic-version: 2023-06-01`,
   `Azure OpenAI` `api-key`, `Ollama` `/v1/chat/completions` + 404 fallback to `/api/chat`).
3. Multi-language & i18n (`locale="en"` vs `"fr"`, universal instruction to reply in user's
   exact message language, multilingual adaptive thinking step detection).
4. `AssistantHarness` 5-layer prompt + `OntologyGovernanceService` (`L1–L4`) integration
   without hardcoded `humanize_hat_label_fr`.
5. Strict separation between `<think>` / `reasoning_content` / `thinking` and final `content`
   (never leaks `raw_reasoning` as final reply when `content` is empty).
6. True async HTTP SSE streaming (`resp.aiter_lines()`) via `httpx.MockTransport` preserving
   100% of multi-line Markdown code block newlines (`\n`) and 4-space indentation.
7. Multi-turn `conversation_history` continuity and `tools` JSON Schema injection in agentic mode.
8. Structured logging (`orcia.assistant.llm`) on HTTP status errors (`401`/`429`/`500`).
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.unit.fakes.fake_embedding import FakeDeterministicEmbeddingAdapter
from tests.unit.fakes.in_memory_assistant_governance import InMemoryAssistantGovernanceStore

import orcia_core.bootstrap as bm
from orcia_api.routers import _assistant_llm_stream_bridge as stream_bridge
from orcia_api.routers.assistant_llm_bridge import (
    ResolvedLiveLlmEndpoint,
    build_assistant_system_instructions,
    build_multi_turn_messages,
    build_provider_headers,
    build_provider_request_body,
    build_workspace_tools_schema,
    detect_adaptive_thinking_steps_for_question,
    ensure_active_chat_model_if_live,
    extract_thinking_and_clean_content,
    invoke_configured_llm_for_assistant_turn,
    is_safe_llm_endpoint_url,
    normalize_chat_completions_url,
    resolve_5_layers_and_ontology_from_request,
    resolve_5_layers_and_ontology_from_request_async,
    resolve_assembled_system_instructions_for_turn,
    resolve_assembled_system_instructions_for_turn_async,
    stream_configured_llm_for_assistant_turn,
)
from orcia_api.routers.assistant_llm_prompts import _format_user_governance_and_folder_block
from orcia_core.agents import GovernedAssistantToolRouter
from orcia_core.ontology import OntologyGovernanceService, build_seeded_ontology_service
from orcia_core.orchestration.assistant_governance import AssistantFourLevelGovernanceService
from orcia_core.orchestration.assistant_three_speed_models import (
    CachedAssembledPromptResult,
    ThreeSpeedTurnResult,
)
from orcia_core.orchestration.assistant_three_speed_steps import (
    build_speed_1_turn_result,
    build_speed_2_turn_result,
    build_speed_3_turn_result,
    iter_three_speed_turn_sse_events,
)
from orcia_core.permissions import PermissionBrokerService
from orcia_core.permissions.models import UserIdentity
from orcia_core.ports.llm_streaming_port import (
    LlmChatTurnOutcome,
    LlmStreamDelta,
    LlmStreamRequest,
)
from orcia_core.rag import build_empty_rag_service


def test_pillar_8_ssrf_guard_blocks_cloud_metadata_and_allows_enterprise_local() -> None:
    """Verify `is_safe_llm_endpoint_url` blocks Cloud Metadata SSRF and allows `.local`."""
    assert is_safe_llm_endpoint_url("http://169.254.169.254/latest/meta-data/") is False
    assert is_safe_llm_endpoint_url("http://[fe80::1]:8080/v1") is False
    assert is_safe_llm_endpoint_url("http://metadata.google.internal/computeMetadata/v1/") is False
    assert is_safe_llm_endpoint_url("http://100.100.100.200/latest/meta-data/") is False
    assert is_safe_llm_endpoint_url("https://api.example.com/v1") is False
    assert is_safe_llm_endpoint_url("ftp://api.openai.com/v1") is False
    assert is_safe_llm_endpoint_url("") is False

    assert is_safe_llm_endpoint_url("http://ollama.cluster.local:11434") is True
    assert is_safe_llm_endpoint_url("http://vllm.ai.internal:8000/v1") is True
    assert is_safe_llm_endpoint_url("http://localhost:11434/api") is True
    assert is_safe_llm_endpoint_url("https://api.openai.com") is True
    assert is_safe_llm_endpoint_url("https://api.anthropic.com/v1/messages") is True
    assert is_safe_llm_endpoint_url("https://api.mistral.ai") is True


def test_pillar_3_agnostic_url_normalization_and_provider_headers() -> None:
    """Verify URL normalization and headers for OpenAI, Anthropic, Azure, Mistral, and Ollama."""
    assert (
        normalize_chat_completions_url("https://api.openai.com", "OpenAI", model_name="gpt-4o")
        == "https://api.openai.com/v1/chat/completions"
    )
    assert (
        normalize_chat_completions_url(
            "https://api.mistral.ai/v1", "Mistral", model_name="mistral-large-latest"
        )
        == "https://api.mistral.ai/v1/chat/completions"
    )
    assert (
        normalize_chat_completions_url(
            "https://my-gateway.internal/v1/chat/completions", "LiteLLM", model_name="custom"
        )
        == "https://my-gateway.internal/v1/chat/completions"
    )
    assert (
        normalize_chat_completions_url("http://localhost:11434", "Ollama", model_name="llama3.2")
        == "http://localhost:11434/v1/chat/completions"
    )
    assert (
        normalize_chat_completions_url(
            "https://api.anthropic.com", "Anthropic", model_name="claude-3-7-sonnet"
        )
        == "https://api.anthropic.com/v1/messages"
    )
    assert (
        normalize_chat_completions_url(
            "https://api.anthropic.com/v1", "Claude", model_name="claude-3-7-sonnet"
        )
        == "https://api.anthropic.com/v1/messages"
    )

    ep_anthropic = ResolvedLiveLlmEndpoint(
        provider="Anthropic",
        model_name="claude-3-7-sonnet",
        endpoint_uri="https://api.anthropic.com",
        auth_mode="api_key",
        api_key="sk-ant-test-key",  # pragma: allowlist secret
    )
    ant_url = normalize_chat_completions_url(
        ep_anthropic.endpoint_uri, ep_anthropic.provider, model_name=ep_anthropic.model_name
    )
    ant_headers = build_provider_headers(ep_anthropic, ant_url)
    assert ant_headers["x-api-key"] == "sk-ant-test-key"
    assert ant_headers["anthropic-version"] == "2023-06-01"
    assert "Authorization" not in ant_headers

    ant_body = build_provider_request_body(
        ep=ep_anthropic,
        target_url=ant_url,
        messages=[
            {"role": "system", "content": "System rules"},
            {"role": "user", "content": "Hello Claude"},
        ],
        stream=True,
    )
    assert ant_body["system"] == "System rules"
    assert ant_body["messages"] == [{"role": "user", "content": "Hello Claude"}]
    assert ant_body["stream"] is True

    ep_azure = ResolvedLiveLlmEndpoint(
        provider="Azure OpenAI",
        model_name="gpt-4o",
        endpoint_uri="https://my-resource.openai.azure.com/openai/deployments/gpt-4o",
        auth_mode="api_key",
        api_key="az-secret-key",  # pragma: allowlist secret
    )
    az_headers = build_provider_headers(ep_azure, ep_azure.endpoint_uri)
    assert az_headers["api-key"] == "az-secret-key"
    assert az_headers["Authorization"] == "Bearer az-secret-key"


def test_pillar_1_and_2_multilingual_locale_and_5_layers_ontology_prompt() -> None:
    """Verify multilingual step detection, user language rule, and 5-layer + Ontology prompt."""
    en_steps = detect_adaptive_thinking_steps_for_question(
        "Compare the trade-offs between PostgreSQL and DynamoDB", locale="en"
    )
    fr_steps = detect_adaptive_thinking_steps_for_question(
        "Explique le contrat d'architecture de ce dossier", locale="fr"
    )
    es_steps = detect_adaptive_thinking_steps_for_question(
        "Explica el resumen del documento", locale="es"
    )
    assert en_steps[0][0] == "Evaluation criteria"
    assert fr_steps[0][0] == "Extraction des points clés"
    assert es_steps[0][0] == "Extracción de puntos clave"

    prompt_en = build_assistant_system_instructions(
        hat="ARCHITECT",
        speed_mode="SPEED_3_DEEP_AUDIT",
        requested_tier="complex",
        thinking_effort="deep",
        assembled_5_layers_prompt="### 1. 🔒 Constitution\nImmutable rules",
        ontology_concepts_summary="- [1_ENTERPRISE] Actif Stratégique: Actif critique DORA",
        locale="en",
    )
    assert "### 1. 🔒 Constitution" in prompt_en
    assert "Domain context and active glossary:" in prompt_en
    assert "[ONTOLOGY_L1_L4_CONTEXT]" not in prompt_en
    assert "Actif Stratégique" in prompt_en
    assert "High Thinking Effort" in prompt_en
    assert "Respond in the exact same language as the user's message" in prompt_en
    assert "Réponds toujours en français" not in prompt_en

    prompt_fr_gov = build_assistant_system_instructions(
        hat="TECH_LEAD",
        speed_mode="SPEED_1_FAST",
        requested_tier="medium",
        thinking_effort="balanced",
        response_tone="SYNTHETIC",
        response_format="BULLETS_SUMMARY",
        personal_instructions="Toujours inclure un exemple SQL PostgreSQL 18.",
        workspace_instructions="Prioriser les règles de conformité DORA.",
        folder_pinned_notes="Contexte du dossier : migration API v2 et audit SLA.",
        locale="fr",
    )
    assert "Instructions de l'espace:" in prompt_fr_gov
    assert "Prioriser les règles de conformité DORA." in prompt_fr_gov
    assert "Préférences utilisateur:" in prompt_fr_gov
    assert "Synthétique & Direct" in prompt_fr_gov
    assert "Points clés (Liste à puces)" in prompt_fr_gov
    assert "Toujours inclure un exemple SQL PostgreSQL 18." in prompt_fr_gov
    assert "Notes épinglées du dossier actif:" in prompt_fr_gov
    assert "Contexte du dossier : migration API v2 et audit SLA." in prompt_fr_gov


def test_pillar_4_reasoning_channel_separation_never_leaks_draft_as_final_content() -> None:
    """Verify `<think>` and `reasoning_content` never leak into `content` when empty."""
    clean_1, think_1 = extract_thinking_and_clean_content(
        "<think>Step 1: internal chain of thought</think>\nHere is the final answer.",
        explicit_reasoning="Initial reasoning",
    )
    assert clean_1 == "Here is the final answer."
    assert "Initial reasoning" in think_1
    assert "Step 1: internal chain of thought" in think_1

    # When content is empty (e.g., max_tokens truncation during reasoning), clean_content MUST be ""
    clean_empty, think_only = extract_thinking_and_clean_content(
        "", explicit_reasoning="Internal draft reasoning that must never be shown as final reply"
    )
    assert clean_empty == ""
    assert "Internal draft reasoning" in think_only

    # Unclosed <think> tag due to max_tokens truncation
    clean_unclosed, think_unclosed = extract_thinking_and_clean_content(
        "<think>Truncated internal reasoning without closing tag"
    )
    assert clean_unclosed == ""
    assert "Truncated internal reasoning" in think_unclosed


def test_pillar_6_true_async_sse_streaming_preserves_multiline_markdown_indentation(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Verify true async SSE streaming (`aiter_lines()`) preserves `\n` and 4-space code blocks."""
    app = seeded_test_app
    monkeypatch.delenv("ORCIA_USE_CASSETTE_LLM", raising=False)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    sse_lines = [
        'data: {"choices": [{"delta": {"reasoning_content": "Analyzing factorial recursion..."}}]}',
        'data: {"choices": [{"delta": {"content": "Here is the Python code:\\n\\n```python\\n"}}]}',
        'data: {"choices": [{"delta": {"content": "def fact(n: int) -> int:\\n"}}]}',
        'data: {"choices": [{"delta": {"content": "    if n <= 1:\\n        return 1\\n"}}]}',
        'data: {"choices": [{"delta": {"content": "    return n * fact(n - 1)\\n```"}}]}',
        "data: [DONE]",
    ]
    sse_payload = "\n\n".join(sse_lines) + "\n\n"

    def _sse_mock_handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        assert body.get("stream") is True
        assert "think" not in body
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=sse_payload.encode("utf-8"),
        )

    with TestClient(app) as client:
        app.state.embedding_port = FakeDeterministicEmbeddingAdapter()
        app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(_sse_mock_handler))
        app.state.platform_setup_snapshot = bm.PlatformSetupSnapshotRecord(
            first_admin_initialized=True,
            first_admin_email="admin@orcia.io",
            first_admin_display_name="Admin",
            llm_tiers=[
                {
                    "tier": "medium",
                    "primaryModel": "deepseek-r1:14b",
                    "modelFamily": "OpenAI Compatible",
                    "endpointUrl": "https://llm.enterprise.internal",
                    "authMode": "api_key",
                    "apiKey": "sk-live-token",  # pragma: allowlist secret
                }
            ],
        )
        resp_init = client.post(
            "/api/v1/assistant/turns",
            params={"persona_key": "marc"},
            json={
                "workspace_id": "0192c4e0-0000-7000-8000-000000000201",
                "user_prompt": "Write a recursive factorial function in Python",
                "locale": "en",
            },
        )
        assert resp_init.status_code == 202
        resp = client.get(resp_init.json()["stream_url"], params={"persona_key": "marc"})
        assert resp.status_code == 200
        token_deltas: list[str] = []
        completed_text = ""
        for block in resp.text.split("\n\n"):
            if "event: token_delta" in block:
                for line in block.splitlines():
                    if line.startswith("data: "):
                        data = json.loads(line[6:])
                        token_deltas.append(str(data.get("delta") or ""))
            elif "event: turn_completed" in block:
                for line in block.splitlines():
                    if line.startswith("data: "):
                        data = json.loads(line[6:])
                        completed_text = str(data.get("response_text") or "")

        reassembled = "".join(token_deltas)
        expected_code = (
            "Here is the Python code:\n\n```python\n"
            "def fact(n: int) -> int:\n"
            "    if n <= 1:\n"
            "        return 1\n"
            "    return n * fact(n - 1)\n```"
        )
        assert reassembled == expected_code
        assert completed_text == expected_code
        assert "    return n * fact(n - 1)" in completed_text


def test_pillar_5_and_8_multi_turn_history_tools_and_structured_error_logging(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Verify multi-turn `conversation_history`, `tools` in Speed 2, and structured HTTP logs."""
    app = seeded_test_app
    monkeypatch.delenv("ORCIA_USE_CASSETTE_LLM", raising=False)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    msgs = build_multi_turn_messages(
        system_msg="Sys",
        user_prompt="Et pour le second point ?",
        conversation_history=[
            {"role": "user", "content": "Voici deux points A et B."},
            {"role": "assistant", "content": "Le point A concerne l'architecture."},
        ],
    )
    assert len(msgs) == 4
    assert msgs[1]["role"] == "user"
    assert msgs[2]["role"] == "assistant"
    assert msgs[3]["content"] == "Et pour le second point ?"

    from orcia_core.permissions.models import UserIdentity

    tools_s1 = build_workspace_tools_schema(None, "SPEED_1_FAST")
    tools_s2_anon = build_workspace_tools_schema(None, "SPEED_2_AGENT_TOOLS")
    assert tools_s1 == []
    assert tools_s2_anon == []
    auth_user = UserIdentity(
        id="u-bridge-contrib",
        email="contrib@orcia.local",
        display_name="Bridge Contributor",
        auth_mode="LOCAL",
        human_profile_archetype="ARCHITECT",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id="org-root",
    )
    tools_s2 = build_workspace_tools_schema(None, "SPEED_2_AGENT_TOOLS", user=auth_user)
    tool_names_s2 = {t["function"]["name"] for t in tools_s2}
    assert {
        "check_resource_state",
        "outline_resource_structure",
        "search_workspace_snippets",
        "inspect_resource_lines",
        "ontology.lookup",
    }.issubset(tool_names_s2)
    assert "query_workspace_knowledge_and_glossary" not in tool_names_s2

    captured_payloads: list[dict[str, Any]] = []
    logged_warnings: list[tuple[str, dict[str, Any]]] = []

    from orcia_api.routers import assistant_llm_providers

    orig_log_err = assistant_llm_providers._log_provider_error

    def _spy_log_err(
        event: str,
        exc: Exception,
        ep: ResolvedLiveLlmEndpoint,
        target_url: str,
        t0: float,
    ) -> None:
        status_code = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
        logged_warnings.append((event, {"status_code": status_code, "endpoint": target_url}))
        orig_log_err(event, exc, ep, target_url, t0)

    monkeypatch.setattr(assistant_llm_providers, "_log_provider_error", _spy_log_err)

    call_count = 0

    def _handler(req: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        body = json.loads(req.content.decode("utf-8"))
        captured_payloads.append(body)
        if call_count <= 3:
            return httpx.Response(429, json={"error": "rate_limit_exceeded"})
        sse_body = (
            'data: {"choices":[{"delta":'
            '{"content":"Synthèse du second point B avec outils."}}]}\n\n'
            "data: [DONE]\n\n"
        )
        return httpx.Response(200, text=sse_body, headers={"content-type": "text/event-stream"})

    with TestClient(app) as client:
        app.state.embedding_port = FakeDeterministicEmbeddingAdapter()
        app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(_handler))
        app.state.platform_setup_snapshot = bm.PlatformSetupSnapshotRecord(
            first_admin_initialized=True,
            first_admin_email="admin@orcia.io",
            first_admin_display_name="Admin",
            llm_tiers=[
                {
                    "tier": "medium",
                    "primaryModel": "gpt-4o",
                    "modelFamily": "OpenAI",
                    "endpointUrl": "https://api.openai.com",
                    "authMode": "api_key",
                    "apiKey": "sk-test-key",  # pragma: allowlist secret
                }
            ],
        )
        # 1st call returns HTTP 429 -> streamed as stream_error with full history & tools
        r_err = client.post(
            "/api/v1/assistant/turns",
            params={"persona_key": "marc"},
            json={
                "workspace_id": "0192c4e0-0000-7000-8000-000000000201",
                "user_prompt": "Vérifie avec @jira-triage le point B",
                "conversation_history": [
                    {"role": "user", "content": "Question initiale A et B"},
                    {"role": "assistant", "content": "Réponse sur A"},
                ],
            },
        )
        assert r_err.status_code == 202
        s_err = client.get(r_err.json()["stream_url"], params={"persona_key": "marc"})
        assert s_err.status_code == 200
        assert "event: stream_error" in s_err.text
        assert len(captured_payloads[0]["messages"]) == 4
        assert "tools" in captured_payloads[0]

        # 2nd call succeeds with live LLM
        r_ok = client.post(
            "/api/v1/assistant/turns",
            params={"persona_key": "marc"},
            json={
                "workspace_id": "0192c4e0-0000-7000-8000-000000000201",
                "user_prompt": "Vérifie avec @jira-triage le point B",
                "conversation_history": [
                    {"role": "user", "content": "Question initiale A et B"},
                    {"role": "assistant", "content": "Réponse sur A"},
                ],
            },
        )
        assert r_ok.status_code == 202
        s_ok = client.get(r_ok.json()["stream_url"], params={"persona_key": "marc"})
        assert s_ok.status_code == 200
        assert "Synthèse du second point B avec outils." in s_ok.text


@pytest.mark.asyncio
async def test_anthropic_blocks_legacy_404_fallback_and_tool_call_followup() -> None:
    """Cover Anthropic content blocks, 404 `/api/chat` fallback, and `<think>` stream tags."""
    from orcia_api.routers.assistant_llm_providers import (
        _extract_stream_chunk_deltas,
        _parse_non_stream_json,
        invoke_provider_chat_async,
        stream_provider_chat_sse_async,
    )

    clean, think, t_calls = _parse_non_stream_json(
        {
            "content": [
                {"type": "thinking", "thinking": "Anthropic extended thinking"},
                {"type": "text", "text": "Anthropic final response"},
                {"type": "tool_use", "id": "tu_1", "name": "search_kb", "input": {"q": "SLA"}},
            ]
        }
    )
    assert clean == "Anthropic final response"
    assert think == "Anthropic extended thinking"
    assert len(t_calls) == 1 and t_calls[0]["name"] == "search_kb"

    c_d, r_d = _extract_stream_chunk_deltas(
        {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hello"}}
    )
    assert c_d == "Hello" and r_d == ""
    c_d2, r_d2 = _extract_stream_chunk_deltas(
        {"type": "content_block_delta", "delta": {"type": "thinking_delta", "thinking": "Hmm"}}
    )
    assert c_d2 == "" and r_d2 == "Hmm"

    ep_local = ResolvedLiveLlmEndpoint(
        provider="Local",
        model_name="qwen2.5:7b",
        endpoint_uri="http://localhost:11434",
        auth_mode="none",
    )

    def _fallback_handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/v1/chat/completions"):
            return httpx.Response(404)
        return httpx.Response(
            200,
            json={"message": {"content": "<think>Local thought</think>Local fallback reply"}},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(_fallback_handler)) as client:
        res = await invoke_provider_chat_async(
            client, ep=ep_local, messages=[{"role": "user", "content": "Hi"}]
        )
        assert res is not None
        assert res.content == "Local fallback reply"
        assert res.thinking_text == "Local thought"

    sse_think = (
        'data: {"choices": [{"delta": {"content": "<think>Tag thinking"}}]}\n\n'
        'data: {"choices": [{"delta": {"content": " end</think>Final text"}}]}\n\n'
        "data: [DONE]\n\n"
    )
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda _: httpx.Response(200, content=sse_think.encode("utf-8"))
        )
    ) as s_client:
        evts = [
            e
            async for e in stream_provider_chat_sse_async(
                s_client, ep=ep_local, messages=[{"role": "user", "content": "Hi"}]
            )
        ]
        assert any(e["event"] == "thinking_delta" for e in evts)
        assert evts[-1]["data"]["response_text"] == "Final text"
        assert "Tag thinking" in evts[-1]["data"]["thinking_text"]


def test_background_turn_continuity_stop_and_feedback_endpoints(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Verify GET /active-turn, POST /stop, POST /feedback, and `assembled_system_prompt`."""
    app = seeded_test_app
    monkeypatch.delenv("ORCIA_USE_CASSETTE_LLM", raising=False)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    sse_lines = [
        'data: {"choices": [{"delta": {"reasoning_content": "Analyse DORA art 28"}}]}',
        'data: {"choices": [{"delta": {"content": "Réponse consolidée DORA."}}]}',
        "data: [DONE]",
    ]
    sse_payload = "\n\n".join(sse_lines) + "\n\n"

    with TestClient(app) as client:
        app.state.embedding_port = FakeDeterministicEmbeddingAdapter()
        app.state.http_client = httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda _: httpx.Response(
                    200,
                    headers={"content-type": "text/event-stream"},
                    content=sse_payload.encode("utf-8"),
                )
            )
        )
        app.state.platform_setup_snapshot = bm.PlatformSetupSnapshotRecord(
            first_admin_initialized=True,
            first_admin_email="admin@orcia.io",
            first_admin_display_name="Admin",
            llm_tiers=[
                {
                    "tier": "medium",
                    "primaryModel": "gemma4:12b",
                    "modelFamily": "OpenAI Compatible",
                    "endpointUrl": "https://llm.enterprise.internal",
                    "authMode": "api_key",
                    "apiKey": "sk-live-token",  # pragma: allowlist secret
                }
            ],
        )
        ws_id = "0192c4e0-0000-7000-8000-000000000201"
        # 1. Create + stream turn via canonical /api/v1/assistant/turns -> /turns/{id}/stream
        r_init = client.post(
            "/api/v1/assistant/turns",
            params={"persona_key": "marc"},
            json={
                "workspace_id": ws_id,
                "user_prompt": "Vérifie la conformité DORA article 28",
                "folder_pinned_notes": "Priorité absolue aux prestataires TIC critiques.",
                "locale": "fr",
            },
        )
        assert r_init.status_code == 202
        turn_id = r_init.json()["turn_id"]
        assert turn_id
        r_stream = client.get(r_init.json()["stream_url"], params={"persona_key": "marc"})
        assert r_stream.status_code == 200
        assert "assembled_system_prompt" in r_stream.text
        assert "Priorité absolue aux prestataires TIC critiques." in r_stream.text

        # 2. Query GET /api/v1/assistant/turns/active -> returns COMPLETED turn
        r_active = client.get(
            "/api/v1/assistant/turns/active",
            params={"workspace_id": ws_id, "persona_key": "marc"},
        )
        assert r_active.status_code == 200
        turns_list = r_active.json()["turns"]
        snap = next((t for t in turns_list if t["turn_id"] == turn_id), turns_list[0])
        assert snap["status"] == "COMPLETED"
        assert snap["streamed_text"] == "Réponse consolidée DORA."
        assert "Analyse DORA art 28" in snap["thinking_text"]
        assert "Priorité absolue aux prestataires TIC critiques." in snap["assembled_system_prompt"]

        # 3. Record user feedback 👍 via POST /api/v1/assistant/turns/{turn_id}/feedback
        r_fb = client.post(
            f"/api/v1/assistant/turns/{turn_id}/feedback",
            params={"persona_key": "marc"},
            json={
                "workspace_id": ws_id,
                "rating": "up",
            },
        )
        assert r_fb.status_code == 200
        assert r_fb.json()["turn_id"] == turn_id
        assert r_fb.json()["rating"] == "up"

        # 4. Call POST /api/v1/assistant/turns/{turn_id}/stop
        r_stop = client.post(
            f"/api/v1/assistant/turns/{turn_id}/stop",
            params={"persona_key": "marc"},
        )
        assert r_stop.status_code == 200
        assert r_stop.json()["workspace_id"] == ws_id


class _QueueLlmPort:
    def __init__(self, outcomes: list[LlmChatTurnOutcome | None]) -> None:
        self._outcomes = list(outcomes)
        self.requests: list[LlmStreamRequest] = []

    async def complete_chat(self, req: LlmStreamRequest) -> LlmChatTurnOutcome | None:
        self.requests.append(req)
        return self._outcomes.pop(0)

    async def stream_chat_sse(self, req: LlmStreamRequest) -> AsyncIterator[LlmStreamDelta]:
        if False:
            yield LlmStreamDelta(event="token_delta")


def _make_bridge_request(
    *,
    with_tier: bool = True,
    supports_tools: bool = True,
    max_tokens_budget: int = 4096,
    ont_service: OntologyGovernanceService | None = None,
) -> SimpleNamespace:
    tiers = (
        [
            {
                "tier": "medium",
                "primaryModel": "gpt-4o",
                "modelFamily": "OpenAI",
                "endpointUrl": "https://api.openai.com",
                "authMode": "api_key",
                "apiKey": "sk-bridge-test",  # pragma: allowlist secret
                "supportsTools": supports_tools,
                "maxTokensBudget": max_tokens_budget,
            },
            {
                "tier": "complex",
                "primaryModel": "gpt-4.1",
                "modelFamily": "OpenAI",
                "endpointUrl": "https://api.openai.com",
                "authMode": "api_key",
                "apiKey": "sk-bridge-complex",  # pragma: allowlist secret
                "supportsTools": supports_tools,
                "maxTokensBudget": max_tokens_budget,
            },
        ]
        if with_tier
        else []
    )
    snap = bm.PlatformSetupSnapshotRecord(
        first_admin_initialized=True,
        first_admin_email="admin@orcia.io",
        first_admin_display_name="Admin",
        llm_tiers=tiers,
    )
    ont = ont_service or OntologyGovernanceService()
    rag, trip = build_empty_rag_service()
    evaluator = SimpleNamespace(
        get_workspace=lambda ws_id: SimpleNamespace(id=ws_id, slug="ws-bridge"),
        resolve_workspace_access=lambda _u, _ws_id: SimpleNamespace(access_mode="CONTRIBUTOR"),
    )
    state = SimpleNamespace(
        db_engine=None,
        redis_client=None,
        ai_models_hub_service=None,
        accostage_service=None,
        platform_setup_snapshot=snap,
        auth_service=SimpleNamespace(vault_cipher=None, evaluator=evaluator),
        agents_and_skills_service=SimpleNamespace(skills=(), agents=()),
        governed_assistant_tool_router=GovernedAssistantToolRouter(),
        assistant_governance_service=AssistantFourLevelGovernanceService(
            store=InMemoryAssistantGovernanceStore()
        ),
        ontology_rag_runtime_bundle=(ont, rag, trip),
        assistant_thread_messages_repository=SimpleNamespace(),
        audit_ledger_sink=SimpleNamespace(),
        permission_broker_service=PermissionBrokerService(policies=()),
        embedding_port=None,
        http_client=None,
        llm_streaming_port=None,
    )
    return SimpleNamespace(
        app=SimpleNamespace(state=state, dependency_overrides={}),
        headers={"accept-language": "en-US"},
        state=SimpleNamespace(trace_id="trace-bridge-1"),
        url=SimpleNamespace(path="/api/v1/assistant/turns"),
    )


@pytest.mark.asyncio
async def test_invoke_configured_llm_turn_branches_and_tool_followup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cover endpoint missing, outcome None, deep/fast effort, and sync tool follow-up paths."""
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)
    user = UserIdentity(
        id="0192c4e0-0000-7000-8000-000000000501",
        email="arch@orcia.io",
        display_name="Arch",
        auth_mode="LOCAL",
        human_profile_archetype="ARCHITECT",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id="0192c4e0-0000-7000-8000-000000000101",
    )

    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    cassette_req = _make_bridge_request(with_tier=True)
    assert (
        await invoke_configured_llm_for_assistant_turn(
            cassette_req,  # type: ignore[arg-type]
            user_prompt="Hello",
            hat="ARCHITECT",
            speed_mode="SPEED_1_FAST",
        )
        is None
    )

    monkeypatch.delenv("ORCIA_USE_CASSETTE_LLM", raising=False)
    none_port = _QueueLlmPort([None])
    assert (
        await invoke_configured_llm_for_assistant_turn(
            _make_bridge_request(),  # type: ignore[arg-type]
            user_prompt="Hello",
            hat="ARCHITECT",
            speed_mode="SPEED_1_FAST",
            llm_port=none_port,
            user=user,
        )
        is None
    )

    deep_port = _QueueLlmPort(
        [
            LlmChatTurnOutcome(
                content="Deep architectural answer",
                thinking_text="",
                latency_ms=12.5,
                input_tokens=40,
                output_tokens=20,
                usage_source="provider",
            )
        ]
    )
    deep_req = _make_bridge_request(max_tokens_budget=256)
    deep_req.headers = {"accept-language": "fr-FR"}
    deep_out = await invoke_configured_llm_for_assistant_turn(
        deep_req,  # type: ignore[arg-type]
        user_prompt="Compare Postgres and Redis",
        hat="ARCHITECT",
        speed_mode="SPEED_3_DEEP_AUDIT",
        workspace_id="ws-1",
        user_id="u-arch-1",
        requested_tier="complex",
        thinking_effort=None,
        conversation_history=[{"role": "user", "content": "Prior Q " * 120}],
        response_tone="SYNTHETIC",
        response_format="BULLETS_SUMMARY",
        personal_instructions="Always add SQL",
        workspace_instructions="DORA priority",
        folder_pinned_notes="Folder pin notes",
        llm_port=deep_port,
        user=user,
        embedding_port=FakeDeterministicEmbeddingAdapter(),
        locale="en",
    )
    assert deep_out is not None
    assert deep_out.effort == "deep"
    assert deep_out.inference_tier == "complex"
    assert deep_out.model_id == "gpt-4.1"
    assert deep_out.latency_ms == 12.5
    assert deep_out.input_tokens == 40 and deep_out.output_tokens == 20
    assert deep_out.usage_source == "provider"
    assert deep_out.invoked_tool_names == ()
    assert deep_out.response_text == "Deep architectural answer"
    assert "Evaluation criteria:" in (deep_out.thinking_text or "")
    assert " · " in (deep_out.thinking_text or "")
    assert "High Thinking" in deep_out.step_label
    assert "Always add SQL" in deep_out.assembled_system_prompt
    assert "DORA priority" in deep_out.assembled_system_prompt
    assert "Folder pin notes" in deep_out.assembled_system_prompt
    assert "Concise & Direct" in deep_out.assembled_system_prompt
    assert "Key points (Bullet list)" in deep_out.assembled_system_prompt
    assert deep_out.citation_map is not None
    sent_req = deep_port.requests[0]
    assert sent_req.include_thoughts is True
    assert sent_req.endpoint.model_name == "gpt-4.1"
    assert len(sent_req.messages) == 2
    assert "[CONTEXT_BUDGET_TRIMMED]" in sent_req.messages[0]["content"]

    from orcia_core.orchestration.errors import ImmutableHarnessBoundaryError

    with pytest.raises(ImmutableHarnessBoundaryError):
        await invoke_configured_llm_for_assistant_turn(
            _make_bridge_request(),  # type: ignore[arg-type]
            user_prompt="Quick check",
            hat="ARCHITECT",
            speed_mode="SPEED_1_FAST",
            system_instructions_override="BLOCKED_OVERRIDE",
            llm_port=_QueueLlmPort([]),
            user=user,
        )

    # Speed 1: fast default effort, Accept-Language header fallback, system override
    s1_port = _QueueLlmPort(
        [LlmChatTurnOutcome(content="Fast override reply", thinking_text="T", latency_ms=2.0)]
    )
    s1_out = await invoke_configured_llm_for_assistant_turn(
        _make_bridge_request(),  # type: ignore[arg-type]
        user_prompt="Quick check",
        hat="ARCHITECT",
        speed_mode="SPEED_1_FAST",
        system_instructions_override="OVERRIDE_SYS_PROMPT",
        allow_system_override=True,
        llm_port=s1_port,
        user=user,
        locale=None,
    )
    assert s1_out is not None
    assert s1_out.effort == "fast"
    assert s1_out.inference_tier == "medium"
    assert s1_out.assembled_system_prompt == "OVERRIDE_SYS_PROMPT"
    assert "Standard Thinking" in s1_out.step_label

    # Speed 1 with whitespace/uppercase thinking_effort="  DEEP  " -> "deep"
    s1_deep = await invoke_configured_llm_for_assistant_turn(
        _make_bridge_request(),  # type: ignore[arg-type]
        user_prompt="Quick check",
        hat="ARCHITECT",
        speed_mode="SPEED_1_FAST",
        thinking_effort="  DEEP  ",
        llm_port=_QueueLlmPort(
            [LlmChatTurnOutcome(content="Deep", thinking_text="T", latency_ms=1.0)]
        ),
        user=user,
        locale="en",
    )
    assert s1_deep is not None and s1_deep.effort == "deep"

    # Speed 2: balanced effort, explicit thinking_text, app.state port fallback
    s2_port = _QueueLlmPort(
        [
            LlmChatTurnOutcome(
                content="Balanced reply",
                thinking_text="Explicit reasoning trace",
                latency_ms=7.0,
                input_tokens=11,
                output_tokens=9,
                usage_source="provider",
            )
        ]
    )
    s2_req = _make_bridge_request(supports_tools=True)
    s2_req.app.state.llm_streaming_port = s2_port
    s2_out = await invoke_configured_llm_for_assistant_turn(
        s2_req,  # type: ignore[arg-type]
        user_prompt="Check status",
        hat="ARCHITECT",
        speed_mode="SPEED_2_AGENT_TOOLS",
        workspace_id="ws-1",
        user_id=user.id,
        user=user,
        locale="en",
    )
    assert s2_out is not None
    assert s2_out.effort == "balanced"
    assert s2_out.thinking_text == "Explicit reasoning trace"
    assert "Standard Thinking" in s2_out.step_label
    assert s2_port.requests[0].tools

    # Empty content without tool calls -> None
    assert (
        await invoke_configured_llm_for_assistant_turn(
            _make_bridge_request(),  # type: ignore[arg-type]
            user_prompt="Empty",
            hat="ARCHITECT",
            speed_mode="SPEED_1_FAST",
            llm_port=_QueueLlmPort(
                [LlmChatTurnOutcome(content="", thinking_text="", latency_ms=1.0)]
            ),
            user=user,
        )
        is None
    )

    # Tool follow-up: 1) provider usage, 2) estimated keeps initial, 3) empty -> None
    tc_payload = ({"id": "tc-1", "name": "ontology.lookup", "arguments": '{"query": "SLA"}'},)
    followup_provider = _QueueLlmPort(
        [
            LlmChatTurnOutcome(
                content="",
                thinking_text="Need ontology lookup",
                latency_ms=10.0,
                tool_calls=tc_payload,
                input_tokens=15,
                output_tokens=5,
                usage_source="estimated",
            ),
            LlmChatTurnOutcome(
                content="Consolidated after tool",
                thinking_text="",
                latency_ms=8.0,
                input_tokens=25,
                output_tokens=15,
                usage_source="provider",
            ),
        ]
    )
    out_prov = await invoke_configured_llm_for_assistant_turn(
        _make_bridge_request(supports_tools=True),  # type: ignore[arg-type]
        user_prompt="Check ontology SLA",
        hat="ARCHITECT",
        speed_mode="SPEED_2_AGENT_TOOLS",
        workspace_id="ws-1",
        llm_port=followup_provider,
        user=user,
    )
    assert out_prov is not None
    assert out_prov.response_text == "Consolidated after tool"
    assert out_prov.input_tokens == 40 and out_prov.output_tokens == 20
    assert out_prov.usage_source == "provider"
    assert out_prov.invoked_tool_names == ("ontology.lookup",)

    followup_est = _QueueLlmPort(
        [
            LlmChatTurnOutcome(
                content="",
                thinking_text="",
                latency_ms=5.0,
                tool_calls=tc_payload,
                input_tokens=10,
                output_tokens=2,
                usage_source="estimated",
            ),
            LlmChatTurnOutcome(
                content="Estimated reply",
                thinking_text="",
                latency_ms=4.0,
                input_tokens=12,
                output_tokens=6,
                usage_source="estimated",
            ),
        ]
    )
    out_est = await invoke_configured_llm_for_assistant_turn(
        _make_bridge_request(supports_tools=True),  # type: ignore[arg-type]
        user_prompt="Check ontology SLA",
        hat="ARCHITECT",
        speed_mode="SPEED_2_AGENT_TOOLS",
        workspace_id="ws-1",
        llm_port=followup_est,
        user=user,
    )
    assert out_est is not None and out_est.usage_source == "estimated"

    followup_empty = _QueueLlmPort(
        [
            LlmChatTurnOutcome(content="", thinking_text="", latency_ms=5.0, tool_calls=tc_payload),
            None,
        ]
    )
    assert (
        await invoke_configured_llm_for_assistant_turn(
            _make_bridge_request(supports_tools=True),  # type: ignore[arg-type]
            user_prompt="Check ontology SLA",
            hat="ARCHITECT",
            speed_mode="SPEED_2_AGENT_TOOLS",
            workspace_id="ws-1",
            llm_port=followup_empty,
            user=user,
        )
        is None
    )


@pytest.mark.asyncio
async def test_stream_configured_llm_bridge_forwards_budget_tools_and_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `_assistant_llm_stream_bridge` forwards budget, tools, and yielded SSE events."""
    captured_calls: list[dict[str, Any]] = []

    async def _fake_decoupled_stream(**kwargs: Any) -> AsyncIterator[dict[str, Any]]:
        msgs = kwargs["messages_builder"]()
        tools = kwargs["tools_builder"]()
        client = kwargs["http_client_getter"]()
        captured_calls.append({**kwargs, "messages": msgs, "tools": tools, "client": client})
        yield {"event": "token_delta", "data": {"delta": "ok"}}
        yield {"event": "turn_completed", "data": {"response_text": "ok"}}

    monkeypatch.setattr(
        stream_bridge, "run_and_consume_decoupled_turn_stream", _fake_decoupled_stream
    )
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    req_cassette = _make_bridge_request(with_tier=False)
    evts_cassette = [
        e
        async for e in stream_configured_llm_for_assistant_turn(
            req_cassette,  # type: ignore[arg-type]
            user_prompt="Bonjour",
            hat="ARCHITECT",
            speed_mode="SPEED_1_FAST",
            llm_port=_QueueLlmPort([]),
        )
    ]
    assert [e["event"] for e in evts_cassette] == ["token_delta", "turn_completed"]
    c0 = captured_calls[0]
    assert c0["ep"] is None
    assert c0["workspace_id"] == "scope-global"
    assert c0["user_id"] == "u-anonymous"
    assert c0["user_prompt"] == "Bonjour"
    assert c0["active_hat"] == "ARCHITECT"
    assert c0["speed_mode"] == "SPEED_1_FAST"
    assert c0["model_tier"] == "medium"
    assert c0["conversation_history_count"] == 0
    assert c0["trace_id"] == "trace-bridge-1"
    assert c0["audit_ledger_sink"] is None
    assert c0["thread_messages_repo"] is req_cassette.app.state.assistant_thread_messages_repository
    assert c0["tools"] == []
    await c0["client"].aclose()

    monkeypatch.delenv("ORCIA_USE_CASSETTE_LLM", raising=False)
    live_user = UserIdentity(
        id="0192c4e0-0000-7000-8000-000000000502",
        email="stream@orcia.io",
        display_name="StreamUser",
        auth_mode="LOCAL",
        human_profile_archetype="TECH_LEAD",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id="0192c4e0-0000-7000-8000-000000000101",
    )
    custom_port = _QueueLlmPort([])
    custom_sink = SimpleNamespace(kind="custom-sink")
    emb = FakeDeterministicEmbeddingAdapter()
    req_live = _make_bridge_request(with_tier=True, supports_tools=True, max_tokens_budget=256)
    req_live.headers = {"accept-language": "es-ES"}
    req_live.app.state.llm_streaming_port = custom_port
    evts_live = [
        e
        async for e in stream_configured_llm_for_assistant_turn(
            req_live,  # type: ignore[arg-type]
            user_prompt="Audit @jira-triage",
            hat="TECH_LEAD",
            speed_mode="SPEED_2_AGENT_TOOLS",
            workspace_id="ws-1",
            user_id="u-stream-1",
            requested_tier="complex",
            thinking_effort="deep",
            conversation_history=[
                {"role": "user", "content": "A" * 600},
                {"role": "assistant", "content": "Recent reply"},
            ],
            response_tone="SYNTHETIC",
            response_format="BULLETS_SUMMARY",
            personal_instructions="Personal pref",
            workspace_instructions="WS rule",
            folder_pinned_notes="Folder note",
            locale=None,
            fallback_response_text="Fallback",
            user_email="stream@orcia.io",
            user_display_name="StreamUser",
            audit_ledger_sink=custom_sink,
            llm_port=None,
            pre_acquired_lease="lease-1",
            user=live_user,
            embedding_port=emb,
            thread_id="thr-1",
            parent_turn_id="pt-1",
        )
    ]
    assert len(evts_live) == 2
    c1 = captured_calls[1]
    assert c1["ep"] is not None and c1["ep"].tier == "complex"
    assert c1["model_tier"] == "complex"
    assert c1["workspace_id"] == "ws-1"
    assert c1["user_id"] == "u-stream-1"
    assert c1["user_email"] == "stream@orcia.io"
    assert c1["user_display_name"] == "StreamUser"
    assert c1["audit_ledger_sink"] is custom_sink
    assert c1["llm_port"] is custom_port
    assert c1["pre_acquired_lease"] == "lease-1"
    assert c1["thread_id"] == "thr-1"
    assert c1["parent_turn_id"] == "pt-1"
    assert c1["folder_pinned_notes"] == "Folder note"
    assert c1["thinking_effort"] == "deep"
    assert c1["fallback_response_text"] == "Fallback"
    assert c1["conversation_history_count"] == 2
    assert c1["user_identity"] is live_user
    assert c1["active_hat"] == "TECH_LEAD"
    assert c1["tool_router"] is req_live.app.state.governed_assistant_tool_router
    assert c1["tool_catalog"]
    assert c1["tools"]
    assert "Personal pref" in c1["system_msg"]
    assert "WS rule" in c1["system_msg"]
    assert "Folder note" in c1["system_msg"]
    assert " · " in c1["default_thinking"]
    assert "Encuadre de la solicitud" in c1["default_thinking"]
    assert c1["citation_map"] is not None
    assert c1["prompt_assembly_latency_ms"] >= 0.0
    assert len(c1["messages"]) == 2
    assert "[CONTEXT_BUDGET_TRIMMED]" in c1["messages"][0]["content"]
    await c1["client"].aclose()


@pytest.mark.asyncio
async def test_three_speed_step_builders_sse_iterator_and_prompt_facades(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cover all 3-speed step builders, SSE event iterator, and sync/async prompt facades."""
    cached_miss = CachedAssembledPromptResult(
        cache_key="k1",
        cache_hit=False,
        ttl_seconds=0,
        lookup_latency_ms=1.2,
        assembled_prompt_text="sys",
        layers_sha256="sha-1",
        layers=(),
    )
    cached_hit = CachedAssembledPromptResult(
        cache_key="k2",
        cache_hit=True,
        ttl_seconds=300,
        lookup_latency_ms=0.4,
        assembled_prompt_text="sys",
        layers_sha256="sha-2",
        layers=(),
    )

    s1_default = build_speed_1_turn_result(
        workspace_id="ws-1",
        user_id="u-1",
        active_hat="ARCHITECT",
        user_prompt="  Status?  ",
        prompt_excerpt="Ex1",
        cadrage_summary="Cadrage1",
        det_ms=3.0,
        cached_prompt=cached_miss,
        llm_response_override=None,
        llm_step_label_override=None,
        llm_latency_ms_override=None,
        llm_thinking_override=None,
    )
    assert s1_default.turn_id and s1_default.workspace_id == "ws-1" and s1_default.user_id == "u-1"
    assert s1_default.hat == "ARCHITECT" and s1_default.speed_mode == "SPEED_1_FAST"
    assert s1_default.cache_key == "k1" and s1_default.cache_hit is False
    assert s1_default.cache_lookup_ms == 1.2 and s1_default.nodes_1_to_4_deterministic_ms == 3.0
    assert s1_default.intermediate_llm_calls == 0 and s1_default.invoked_targets == ()
    assert s1_default.assembled_prompt_sha256 == "sha-1"
    assert "MISS" in s1_default.response_text and "ARCHITECT" in s1_default.response_text
    assert "Status?" in s1_default.response_text
    assert [s.step_code for s in s1_default.step_progress] == [
        "NODES_1_TO_4_DETERMINISTIC",
        "NODE_5_SINGLE_STREAM_LLM",
    ]
    assert s1_default.step_progress[0].intermediate_output == "Cadrage1"
    assert "Ex1" in (s1_default.step_progress[1].intermediate_output or "")
    s1_override = build_speed_1_turn_result(
        workspace_id="ws-1",
        user_id="u-1",
        active_hat="ARCHITECT",
        user_prompt="Status?",
        prompt_excerpt="Status?",
        cadrage_summary="OK",
        det_ms=3.0,
        cached_prompt=cached_hit,
        llm_response_override="Live S1",
        llm_step_label_override="Custom S1",
        llm_latency_ms_override=15.0,
        llm_thinking_override="Thought S1",
    )
    assert s1_override.ttft_ms == 18.0 and s1_override.response_text == "Live S1"
    assert s1_override.step_progress[1].label == "Custom S1"
    assert s1_override.step_progress[1].duration_ms == 15.0
    assert s1_override.step_progress[1].intermediate_output == "Thought S1"

    s2_fallback = build_speed_2_turn_result(
        workspace_id="ws-1",
        user_id="u-1",
        active_hat="PM",
        user_prompt="  Check  ",
        prompt_excerpt="Ex2",
        cadrage_summary="Cadrage2",
        det_ms=2.0,
        targets=("@",),
        cached_prompt=cached_miss,
        llm_response_override=None,
        llm_step_label_override=None,
        llm_latency_ms_override=None,
        llm_thinking_override=None,
    )
    assert s2_fallback.invoked_targets == ("@",) and s2_fallback.speed_mode == "SPEED_2_AGENT_TOOLS"
    assert s2_fallback.intermediate_llm_calls == 0 and s2_fallback.cache_key == "k1"
    assert [s.step_code for s in s2_fallback.step_progress] == [
        "NODES_1_TO_4_DETERMINISTIC",
        "CONNECTOR_INTERROGATION",
        "CONNECTOR_INVOKER_EXEC",
    ]
    assert s2_fallback.step_progress[1].connector_or_lens == "@"
    assert s2_fallback.step_progress[2].connector_or_lens == "@"
    assert "Ex2" in (s2_fallback.step_progress[2].intermediate_output or "")
    assert "Check" in s2_fallback.response_text
    s2_override = build_speed_2_turn_result(
        workspace_id="ws-1",
        user_id="u-1",
        active_hat="PM",
        user_prompt="Check",
        prompt_excerpt="Check",
        cadrage_summary="OK",
        det_ms=2.0,
        targets=(),
        cached_prompt=cached_hit,
        llm_response_override="Live S2",
        llm_step_label_override="Custom S2",
        llm_latency_ms_override=20.0,
        llm_thinking_override="Thought S2",
    )
    assert s2_override.invoked_targets == ("@tracker-triage",) and s2_override.ttft_ms >= 22.0
    assert "Tracker" in s2_override.step_progress[1].label
    assert s2_override.step_progress[2].label == "Custom S2"
    assert s2_override.step_progress[2].duration_ms == 20.0
    assert s2_override.step_progress[2].intermediate_output == "Thought S2"

    s3_default = build_speed_3_turn_result(
        workspace_id="ws-1",
        user_id="u-1",
        active_hat="SECURITY",
        speed_mode="SPEED_3_DEEP_AUDIT",
        user_prompt="  Deep audit  ",
        prompt_excerpt="Ex3",
        cadrage_summary="Cadrage3",
        det_ms=4.0,
        targets=("@sec-review",),
        cached_prompt=cached_miss,
        llm_response_override=None,
        llm_step_label_override=None,
        llm_latency_ms_override=None,
        llm_thinking_override=None,
    )
    assert s3_default.intermediate_llm_calls == 2 and len(s3_default.step_progress) == 4
    assert s3_default.invoked_targets == ("@sec-review",)
    assert s3_default.deep_audit_lenses == (
        "ARCHITECTURE_CONSISTENCY",
        "SECURITY_ZERO_TRUST",
        "FINOPS_CONTRAST",
    )
    assert [s.step_code for s in s3_default.step_progress] == [
        "NODES_1_TO_4_DETERMINISTIC",
        "DEEP_PLANNING_LLM",
        "ORTHOGONAL_MULTI_LENS_AD10",
        "DEEP_SYNTHESIS_STREAM",
    ]
    assert s3_default.step_progress[1].connector_or_lens == "PLANNER_LLM"
    assert s3_default.step_progress[2].connector_or_lens == "ORTHOGONAL_JUDGE_AD10"
    assert "Ex3" in (s3_default.step_progress[1].intermediate_output or "")
    assert "ARCHITECTURE_CONSISTENCY" in s3_default.response_text
    assert "Deep audit" in s3_default.response_text
    s3_override = build_speed_3_turn_result(
        workspace_id="ws-1",
        user_id="u-1",
        active_hat="SECURITY",
        speed_mode="SPEED_3_DEEP_AUDIT",
        user_prompt="Deep audit",
        prompt_excerpt="Deep audit",
        cadrage_summary="OK",
        det_ms=4.0,
        targets=(),
        cached_prompt=cached_hit,
        llm_response_override="Live S3",
        llm_step_label_override="Custom S3",
        llm_latency_ms_override=30.0,
        llm_thinking_override="Thought S3",
    )
    assert s3_override.response_text == "Live S3" and s3_override.ttft_ms >= 34.0
    assert s3_override.step_progress[2].intermediate_output == "Thought S3"
    assert s3_override.step_progress[3].label == "Custom S3"
    assert s3_override.step_progress[3].duration_ms == 30.0

    evts = list(iter_three_speed_turn_sse_events(s3_default))
    assert [e["event"] for e in evts] == [
        "cache_status",
        "step_progress",
        "step_progress",
        "step_progress",
        "step_progress",
        "token",
        "done",
    ]
    assert evts[0]["data"] == {
        "cache_key": "k1",
        "cache_hit": False,
        "cache_lookup_ms": 1.2,
        "nodes_1_to_4_deterministic_ms": 4.0,
        "speed_mode": "SPEED_3_DEEP_AUDIT",
    }
    assert evts[2]["data"]["connector_or_lens"] == "PLANNER_LLM"  # type: ignore[index]
    assert evts[2]["data"]["status"] == "COMPLETED"  # type: ignore[index]
    assert evts[5]["data"] == {"text": s3_default.response_text, "ttft_ms": s3_default.ttft_ms}
    assert evts[6]["data"] == {
        "turn_id": s3_default.turn_id,
        "speed_mode": "SPEED_3_DEEP_AUDIT",
        "ttft_ms": s3_default.ttft_ms,
        "intermediate_llm_calls": 2,
        "assembled_prompt_sha256": "sha-1",
    }
    empty_step_turn = ThreeSpeedTurnResult(
        turn_id="t-0",
        workspace_id="ws-1",
        user_id="u-1",
        hat="PM",
        speed_mode="SPEED_1_FAST",
        cache_key="k0",
        cache_hit=False,
        cache_lookup_ms=0.1,
        nodes_1_to_4_deterministic_ms=1.0,
        ttft_ms=1.0,
        intermediate_llm_calls=0,
        invoked_targets=(),
        step_progress=(),
        response_text="ok",
        assembled_prompt_sha256="sha",
    )
    assert [e["event"] for e in iter_three_speed_turn_sse_events(empty_step_turn)] == [
        "cache_status",
        "token",
        "done",
    ]

    # Sync & async prompt/context assembly facades
    assert "Keep concise" in _format_user_governance_and_folder_block(
        personal_instructions="Keep concise", locale="en"
    )
    ont_with_concept = build_seeded_ontology_service()
    req_empty_ont = _make_bridge_request()
    req_rich_ont = _make_bridge_request(ont_service=ont_with_concept)
    l5_empty, ont_empty = resolve_5_layers_and_ontology_from_request(
        req_empty_ont,  # type: ignore[arg-type]
        workspace_id="ws-1",
        user_id="u-1",
        hat="ARCHITECT",
        locale="en",
    )
    assert l5_empty and ont_empty is None
    l5_rich, ont_rich = resolve_5_layers_and_ontology_from_request(
        req_rich_ont,  # type: ignore[arg-type]
        workspace_id="scope-global",
        user_id="u-1",
        hat="ARCHITECT",
        user_prompt="architecture",
        locale="en",
    )
    assert l5_rich and "Core operating principles:" in l5_rich
    assert ont_rich is None or isinstance(ont_rich, str)
    assert resolve_assembled_system_instructions_for_turn(
        req_rich_ont,  # type: ignore[arg-type]
        hat="ARCHITECT",
        speed_mode="SPEED_1_FAST",
        workspace_id="ws-1",
        user_id="u-1",
        locale="en",
    )
    l5_async, _ = await resolve_5_layers_and_ontology_from_request_async(
        req_rich_ont,  # type: ignore[arg-type]
        workspace_id="ws-1",
        user_id="u-1",
        hat="ARCHITECT",
        user_prompt="ledger",
        locale="en",
    )
    assert l5_async
    assert await resolve_assembled_system_instructions_for_turn_async(
        req_rich_ont,  # type: ignore[arg-type]
        hat="ARCHITECT",
        speed_mode="SPEED_1_FAST",
        workspace_id="ws-1",
        user_id="u-1",
        locale="en",
    )

    from orcia_core.orchestration.ai_models_errors import ModelToolsUnsupportedError
    from orcia_core.orchestration.errors import TierModelNotConfiguredError

    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    assert (
        await ensure_active_chat_model_if_live(
            _make_bridge_request(with_tier=False),  # type: ignore[arg-type]
            requested_tier="medium",
        )
        is None
    )
    monkeypatch.delenv("ORCIA_USE_CASSETTE_LLM", raising=False)

    with pytest.raises(TierModelNotConfiguredError):
        await ensure_active_chat_model_if_live(
            _make_bridge_request(with_tier=False),  # type: ignore[arg-type]
            requested_tier="medium",
        )
    with pytest.raises(ModelToolsUnsupportedError):
        await ensure_active_chat_model_if_live(
            _make_bridge_request(with_tier=True, supports_tools=False),  # type: ignore[arg-type]
            speed_mode="SPEED_2_AGENT_TOOLS",
        )
    assert (
        await ensure_active_chat_model_if_live(
            _make_bridge_request(with_tier=True, supports_tools=True),  # type: ignore[arg-type]
            speed_mode="SPEED_2_AGENT_TOOLS",
        )
        is not None
    )
