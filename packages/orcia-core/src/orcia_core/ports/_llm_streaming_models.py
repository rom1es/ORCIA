"""Pure Python Dataclass & Type Models for `LlmStreamingPort` (zero SDK imports)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

LlmStreamEventType = Literal[
    "thinking_delta",
    "token_delta",
    "tool_call_delta",
    "usage",
    "turn_completed",
    "stream_error",
]
ReasoningEffort = Literal["fast", "balanced", "deep"]


@dataclass(frozen=True, slots=True)
class LlmEndpointConfig:
    """Resolved provider endpoint configuration for a streaming or chat turn."""

    provider: str
    model_name: str
    endpoint_uri: str
    auth_mode: str
    tier: str = "medium"
    api_key: str | None = None
    protocol_mode: str = ""
    max_tokens_budget: int = 8192
    supports_tools: bool = False
    fallback_model_name: str | None = None


@dataclass(frozen=True, slots=True)
class LlmStreamRequest:
    """Provider-agnostic chat/streaming request passed to `LlmStreamingPort`."""

    endpoint: LlmEndpointConfig
    messages: Sequence[dict[str, Any]]
    tools: Sequence[dict[str, Any]] = ()
    tool_choice: str | dict[str, Any] | None = None
    stream: bool = True
    include_thoughts: bool = True
    inter_chunk_timeout_s: float | None = None
    reasoning_effort: ReasoningEffort | None = None
    temperature: float | None = None
    top_p: float | None = None
    max_output_tokens: int | None = None
    stop_sequences: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ContentDelta:
    """Typed incremental content token delta."""

    delta: str
    accumulated_text: str = ""


@dataclass(frozen=True, slots=True)
class ReasoningDelta:
    """Typed incremental reasoning/thinking delta."""

    delta: str
    thinking_text: str = ""
    elapsed_ms: float = 0.0
    step_code: str = "NODE_5_SINGLE_STREAM_LLM"


@dataclass(frozen=True, slots=True)
class ToolCallDelta:
    """Typed incremental native tool call delta fragment."""

    index: int = 0
    tool_call_id: str = ""
    name: str = ""
    arguments_delta: str = ""


@dataclass(frozen=True, slots=True)
class Usage:
    """Typed token usage event emitted by provider or estimator."""

    input_tokens: int = 0
    output_tokens: int = 0
    usage_source: str = "estimated"
    cached_input_tokens: int | None = None
    reasoning_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class Finish:
    """Typed terminal completion event carrying reassembled tool calls and finish reason."""

    finish_reason: str = "stop"
    accumulated_text: str = ""
    thinking_text: str = ""
    tool_calls: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    usage_source: str = "estimated"
    cached_input_tokens: int | None = None
    reasoning_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class StreamErrorEvent:
    """Typed terminal stream error event."""

    error_message: str
    error_code: str = "ERR_INTERNAL_SERVER_ERROR"
    http_status: int = 502


LlmTypedStreamEvent = (
    ContentDelta | ReasoningDelta | ToolCallDelta | Usage | Finish | StreamErrorEvent
)


@dataclass(frozen=True, slots=True)
class LlmStreamDelta:
    """Normalized SSE delta emitted by `LlmStreamingPort.stream_chat_sse`."""

    event: LlmStreamEventType
    delta: str = ""
    accumulated_text: str = ""
    thinking_text: str = ""
    elapsed_ms: float = 0.0
    latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    usage_source: str = "estimated"
    error_message: str = ""
    error_code: str = ""
    http_status: int = 0
    step_code: str = "NODE_5_SINGLE_STREAM_LLM"
    tool_call_index: int = 0
    tool_call_id: str = ""
    tool_name: str = ""
    arguments_delta: str = ""
    tool_calls: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    finish_reason: str = ""
    cached_input_tokens: int | None = None
    reasoning_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class LlmChatTurnOutcome:
    """Normalized non-streaming chat completion outcome."""

    content: str
    thinking_text: str
    latency_ms: float
    tool_calls: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    input_tokens: int = 0
    output_tokens: int = 0
    usage_source: str = "estimated"
    finish_reason: str = "stop"
    cached_input_tokens: int | None = None
    reasoning_tokens: int | None = None
