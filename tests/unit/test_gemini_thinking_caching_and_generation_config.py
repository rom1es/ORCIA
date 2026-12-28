"""Unit tests for Gemini thinkingConfig, deep idle timeout, usage breakdown & gen params."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from orcia_api.routers._assistant_turn_producer_tool_loop import run_streaming_tool_loop
from orcia_core.orchestration._llm_gemini_helpers import (
    build_gemini_thinking_config,
    normalize_reasoning_effort,
)
from orcia_core.orchestration.llm_gemini_dialect import build_gemini_native_request_body
from orcia_core.orchestration.llm_provider_parsing import build_provider_request_body
from orcia_core.orchestration.llm_streaming_httpx import HttpxMultiProviderLlmStreamingAdapter
from orcia_core.orchestration.llm_streaming_sse_utils import (
    delta_to_sse_dict,
    resolve_inter_chunk_timeout_s,
)
from orcia_core.orchestration.llm_usage_telemetry import (
    UsageTokenBreakdown,
    extract_usage_breakdown_from_payload,
    extract_usage_tokens_from_payload,
)
from orcia_core.ports.assistant_turn_stream_port import AssistantTurnRecord
from orcia_core.ports.llm_streaming_port import (
    Finish,
    LlmEndpointConfig,
    LlmStreamDelta,
    LlmStreamRequest,
    Usage,
    delta_to_typed_event,
    typed_event_to_delta,
)


def test_thinking_config_maps_effort_for_gemini_25_vs_3_4_and_preserves_none_default() -> None:
    """AC-03: Gemini 2.5 uses `thinkingBudget`; 3+/4+/default use `thinkingLevel`; `None` intact."""
    assert build_gemini_native_request_body([{"role": "user", "content": "hi"}])[
        "generationConfig"
    ] == {"thinkingConfig": {"includeThoughts": True}}
    assert (
        build_gemini_thinking_config(
            model_name="gemini-3.5-pro", include_thoughts=False, reasoning_effort=None
        )
        is None
    )

    for effort, budget, level in (
        ("fast", 1024, "LOW"),
        ("balanced", 8192, "MEDIUM"),
        ("deep", 24576, "HIGH"),
    ):
        cfg_25 = build_gemini_native_request_body(
            [{"role": "user", "content": "hi"}],
            model_name="gemini-2.5-pro",
            reasoning_effort=effort,  # type: ignore[arg-type]
        )["generationConfig"]["thinkingConfig"]
        assert cfg_25 == {"includeThoughts": True, "thinkingBudget": budget}

        cfg_3 = build_gemini_native_request_body(
            [{"role": "user", "content": "hi"}],
            model_name="gemini-3.1-pro",
            reasoning_effort=effort,  # type: ignore[arg-type]
        )["generationConfig"]["thinkingConfig"]
        assert cfg_3 == {"includeThoughts": True, "thinkingLevel": level}

    assert normalize_reasoning_effort(None, speed_mode="SPEED_3_DEEP_AUDIT") == "deep"
    assert normalize_reasoning_effort(None, speed_mode="SPEED_2_AGENT_TOOLS") == "balanced"
    assert normalize_reasoning_effort(None, speed_mode="SPEED_1_FAST") == "fast"
    assert normalize_reasoning_effort("DEEP") == "deep"
    assert normalize_reasoning_effort("unknown", speed_mode=None) is None


def test_deep_idle_timeout_scales_to_120s_and_honors_env_and_explicit_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-04: `reasoning_effort='deep'` scales idle timeout to `120.0s`; explicit wins."""
    monkeypatch.delenv("ORCIA_LLM_STREAM_DEEP_IDLE_TIMEOUT_S", raising=False)
    monkeypatch.delenv("ORCIA_LLM_STREAM_IDLE_TIMEOUT_S", raising=False)
    assert resolve_inter_chunk_timeout_s(reasoning_effort="deep") == 120.0
    assert resolve_inter_chunk_timeout_s(reasoning_effort="balanced") == 30.0
    assert resolve_inter_chunk_timeout_s(reasoning_effort="fast") == 30.0
    assert resolve_inter_chunk_timeout_s(15.0, reasoning_effort="deep") == 15.0

    monkeypatch.setenv("ORCIA_LLM_STREAM_DEEP_IDLE_TIMEOUT_S", "180.5")
    assert resolve_inter_chunk_timeout_s(reasoning_effort="deep") == 180.5
    monkeypatch.setenv("ORCIA_LLM_STREAM_DEEP_IDLE_TIMEOUT_S", "invalid")
    assert resolve_inter_chunk_timeout_s(reasoning_effort="deep") == 120.0


def test_usage_breakdown_parses_cached_and_reasoning_tokens_with_legacy_compat() -> None:
    """AC-06: Extract `cached_input_tokens` & `reasoning_tokens` while keeping tuple compat."""
    gem_payload = {
        "usageMetadata": {
            "promptTokenCount": 500,
            "candidatesTokenCount": 120,
            "thoughtsTokenCount": 80,
            "cachedContentTokenCount": 400,
        }
    }
    assert extract_usage_breakdown_from_payload(gem_payload) == UsageTokenBreakdown(
        input_tokens=500,
        output_tokens=200,
        cached_input_tokens=400,
        reasoning_tokens=80,
    )
    assert extract_usage_tokens_from_payload(gem_payload) == (500, 200)

    oai_payload = {
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "prompt_tokens_details": {"cached_tokens": 64},
            "completion_tokens_details": {"reasoning_tokens": 16},
        }
    }
    assert extract_usage_breakdown_from_payload(oai_payload) == UsageTokenBreakdown(
        input_tokens=100,
        output_tokens=50,
        cached_input_tokens=64,
        reasoning_tokens=16,
    )

    ant_payload = {
        "message": {
            "usage": {"input_tokens": 90, "output_tokens": 30, "cache_read_input_tokens": 70}
        }
    }
    assert extract_usage_breakdown_from_payload(ant_payload) == UsageTokenBreakdown(
        input_tokens=90,
        output_tokens=30,
        cached_input_tokens=70,
        reasoning_tokens=None,
    )

    u_ev = Usage(
        input_tokens=10,
        output_tokens=20,
        usage_source="provider",
        cached_input_tokens=8,
        reasoning_tokens=5,
    )
    u_rt = delta_to_typed_event(typed_event_to_delta(u_ev))
    assert u_rt == u_ev
    assert delta_to_sse_dict(typed_event_to_delta(u_ev))["data"]["cached_input_tokens"] == 8

    f_ev = Finish(
        finish_reason="stop",
        accumulated_text="ok",
        input_tokens=10,
        output_tokens=20,
        usage_source="provider",
        cached_input_tokens=8,
        reasoning_tokens=5,
    )
    assert delta_to_typed_event(typed_event_to_delta(f_ev)) == f_ev
    assert delta_to_sse_dict(typed_event_to_delta(f_ev))["data"]["reasoning_tokens"] == 5


@pytest.mark.asyncio
async def test_httpx_adapter_roundtrip_emits_breakdown_timeout_and_generation_params(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-04/06/08: Adapter forwards gen params, scales deep timeout, and preserves AD-21 guard."""
    import orcia_core.orchestration.llm_streaming_base_httpx as base_mod

    observed_timeouts: list[float] = []
    orig_resolve = resolve_inter_chunk_timeout_s

    def _spy_timeout(
        explicit: float | None = None, *, reasoning_effort: str | None = None
    ) -> float:
        val = orig_resolve(explicit, reasoning_effort=reasoning_effort)
        observed_timeouts.append(val)
        return val

    monkeypatch.setattr(base_mod, "resolve_inter_chunk_timeout_s", _spy_timeout)

    seen_bodies: list[dict[str, Any]] = []

    def _handler(req: httpx.Request) -> httpx.Response:
        seen_bodies.append(json.loads(req.content.decode("utf-8")))
        if ":streamGenerateContent" in str(req.url):
            sse = (
                'data: {"candidates":[{"content":{"parts":[{"text":"Cached reply"}]}}],'
                '"usageMetadata":{"promptTokenCount":120,"candidatesTokenCount":15,'
                '"thoughtsTokenCount":25,"cachedContentTokenCount":96}}\n\n'
                "data: [DONE]\n\n"
            )
            return httpx.Response(200, content=sse.encode("utf-8"))
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": "Sync reply"}]}}],
                "usageMetadata": {
                    "promptTokenCount": 120,
                    "candidatesTokenCount": 15,
                    "thoughtsTokenCount": 25,
                    "cachedContentTokenCount": 96,
                },
            },
        )

    ep = LlmEndpointConfig(
        provider="google",
        model_name="gemini-3-pro",
        endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
        auth_mode="api_key",
        api_key="AIza-test-key",  # pragma: allowlist secret
        protocol_mode="gemini_native",
    )
    req = LlmStreamRequest(
        endpoint=ep,
        messages=[{"role": "user", "content": "Analyze"}],
        reasoning_effort="deep",
        temperature=0.2,
        top_p=0.9,
        max_output_tokens=2048,
        stop_sequences=("END",),
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as client:
        adapter = HttpxMultiProviderLlmStreamingAdapter(http_client=client, max_stream_retries=0)
        outcome = await adapter.complete_chat(req)
        assert outcome is not None
        assert outcome.cached_input_tokens == 96
        assert outcome.reasoning_tokens == 25
        assert (outcome.input_tokens, outcome.output_tokens) == (120, 40)

        events = [ev async for ev in adapter.stream_chat_events(req)]
        usage_ev = next(e for e in events if isinstance(e, Usage))
        finish_ev = next(e for e in events if isinstance(e, Finish))
        assert usage_ev.cached_input_tokens == 96 and usage_ev.reasoning_tokens == 25
        assert finish_ev.cached_input_tokens == 96 and finish_ev.reasoning_tokens == 25

    assert observed_timeouts == [120.0]
    assert seen_bodies[0]["generationConfig"] == {
        "thinkingConfig": {"includeThoughts": True, "thinkingLevel": "HIGH"},
        "temperature": 0.2,
        "topP": 0.9,
        "maxOutputTokens": 2048,
        "stopSequences": ["END"],
    }


def test_generation_params_mapped_across_openai_and_anthropic_without_effort_leak() -> None:
    """AC-08: Map `temperature`, `top_p`, `max_output_tokens`, `stop_sequences` across dialects."""
    ep_oai = LlmEndpointConfig(
        provider="openai",
        model_name="gpt-4o",
        endpoint_uri="https://api.openai.com/v1",
        auth_mode="api_key",
    )
    oai_body = build_provider_request_body(
        ep=ep_oai,
        target_url="https://api.openai.com/v1/chat/completions",
        messages=[{"role": "user", "content": "hi"}],
        stream=False,
        reasoning_effort="deep",
        temperature=0.1,
        top_p=0.8,
        max_output_tokens=512,
        stop_sequences=("STOP",),
    )
    assert oai_body["temperature"] == 0.1
    assert oai_body["top_p"] == 0.8
    assert oai_body["max_tokens"] == 512
    assert oai_body["stop"] == ["STOP"]
    assert "reasoning_effort" not in oai_body

    ep_ant = LlmEndpointConfig(
        provider="anthropic",
        model_name="claude-3-7-sonnet",
        endpoint_uri="https://api.anthropic.com/v1",
        auth_mode="api_key",
    )
    ant_body = build_provider_request_body(
        ep=ep_ant,
        target_url="https://api.anthropic.com/v1/messages",
        messages=[{"role": "user", "content": "hi"}],
        stream=False,
        temperature=0.3,
        top_p=0.95,
        max_output_tokens=1024,
        stop_sequences=("HALT",),
    )
    assert ant_body["temperature"] == 0.3
    assert ant_body["top_p"] == 0.95
    assert ant_body["max_tokens"] == 1024
    assert ant_body["stop_sequences"] == ["HALT"]


@pytest.mark.asyncio
async def test_run_streaming_tool_loop_plumbs_reasoning_effort_and_bounds_messages() -> None:
    """AC-03/08: `run_streaming_tool_loop()` forwards normalized `reasoning_effort`."""
    captured_requests: list[LlmStreamRequest] = []

    class _StubPort:
        async def complete_chat(self, request: LlmStreamRequest) -> None:
            return None

        async def stream_chat_sse(self, request: LlmStreamRequest) -> AsyncIterator[LlmStreamDelta]:
            captured_requests.append(request)
            yield LlmStreamDelta(
                event="turn_completed",
                accumulated_text="Done",
                input_tokens=10,
                output_tokens=5,
                usage_source="provider",
            )

    class _StubRegistry:
        async def is_synthesize_now_requested(self, turn_id: str) -> bool:
            return False

        async def append_event(self, turn_id: str, *, event: str, data: dict[str, Any]) -> None:
            return None

    ep = LlmEndpointConfig(
        provider="google",
        model_name="gemini-3-pro",
        endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
        auth_mode="api_key",
        protocol_mode="gemini_native",
    )
    rec = AssistantTurnRecord(
        turn_id="turn-1",
        workspace_id="ws-1",
        user_id="u-1",
        status="RUNNING",
        user_prompt="Analyze",
        assembled_system_prompt="Sys",
        speed_mode="SPEED_3_DEEP_AUDIT",
        effort="deep",
    )
    out = await run_streaming_tool_loop(
        active_port=_StubPort(),
        stream_ep=ep,
        initial_messages=[{"role": "system", "content": "Sys"}, {"role": "user", "content": "Go"}],
        tools=(),
        tool_catalog=(),
        tool_router=None,
        registry=_StubRegistry(),  # type: ignore[arg-type]
        record=rec,
        user_email=None,
        user_display_name=None,
        locale="en",
        t0=0.0,
    )
    assert out["streamed_text"] == "Done"
    assert len(captured_requests) == 1
    assert captured_requests[0].reasoning_effort == "deep"
    assert isinstance(SimpleNamespace(req=captured_requests[0]).req, LlmStreamRequest)


def test_gemini_helper_fallback_and_schema_edge_branches() -> None:
    """Cover OpenAI 404 fallback gen params, `_opt_int` invalid values & schema edge branches."""
    from orcia_core.orchestration._llm_gemini_helpers import (
        build_gemini_tool_config,
        sanitize_gemini_tool_schema,
    )
    from orcia_core.orchestration._llm_streaming_http_helpers import build_openai_fallback_body

    ep = LlmEndpointConfig("openai", "gpt-4o", "https://api.openai.com/v1", "api_key")
    fb = build_openai_fallback_body(
        LlmStreamRequest(
            endpoint=ep,
            messages=[{"role": "user", "content": "hi"}],
            temperature=0.4,
            top_p=0.9,
            max_output_tokens=256,
            stop_sequences=("END",),
        ),
        stream=False,
    )
    assert fb["temperature"] == 0.4 and fb["top_p"] == 0.9
    assert fb["max_tokens"] == 256 and fb["stop"] == ["END"]
    bad_bd = extract_usage_breakdown_from_payload(
        {"usageMetadata": {"promptTokenCount": 5, "cachedContentTokenCount": "bad"}}
    )
    assert bad_bd is not None and bad_bd.cached_input_tokens is None
    assert sanitize_gemini_tool_schema("not-a-dict") == {"type": "object"}
    edge = sanitize_gemini_tool_schema(
        {
            "type": ["string", "integer"],
            "allOf": [{"type": "string", "default": "x"}],
            "oneOf": [{"type": "string"}, {"type": "integer"}, {"type": "null"}],
        }
    )
    assert edge["nullable"] is True and edge["type"] == ["string", "integer"]
    assert edge["allOf"] == [{"type": "string"}] and len(edge["oneOf"]) == 2
    assert build_gemini_tool_config({"type": "auto"}) == {"functionCallingConfig": {"mode": "AUTO"}}
    assert build_gemini_tool_config({"type": "unknown"}) is None
