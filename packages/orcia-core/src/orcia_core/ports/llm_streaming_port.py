"""Hexagonal `LlmStreamingPort` contract (pure Python Protocol, zero SDK imports)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol, runtime_checkable

from orcia_core.ports._llm_streaming_models import (
    ContentDelta as ContentDelta,
)
from orcia_core.ports._llm_streaming_models import (
    Finish as Finish,
)
from orcia_core.ports._llm_streaming_models import (
    LlmChatTurnOutcome as LlmChatTurnOutcome,
)
from orcia_core.ports._llm_streaming_models import (
    LlmEndpointConfig as LlmEndpointConfig,
)
from orcia_core.ports._llm_streaming_models import (
    LlmStreamDelta as LlmStreamDelta,
)
from orcia_core.ports._llm_streaming_models import (
    LlmStreamEventType as LlmStreamEventType,
)
from orcia_core.ports._llm_streaming_models import (
    LlmStreamRequest as LlmStreamRequest,
)
from orcia_core.ports._llm_streaming_models import (
    LlmTypedStreamEvent as LlmTypedStreamEvent,
)
from orcia_core.ports._llm_streaming_models import (
    ReasoningDelta as ReasoningDelta,
)
from orcia_core.ports._llm_streaming_models import (
    ReasoningEffort as ReasoningEffort,
)
from orcia_core.ports._llm_streaming_models import (
    StreamErrorEvent as StreamErrorEvent,
)
from orcia_core.ports._llm_streaming_models import (
    ToolCallDelta as ToolCallDelta,
)
from orcia_core.ports._llm_streaming_models import (
    Usage as Usage,
)


def delta_to_typed_event(delta: LlmStreamDelta) -> LlmTypedStreamEvent:
    """Convert a legacy `LlmStreamDelta` into its typed `LlmTypedStreamEvent` variant."""
    if delta.event == "thinking_delta":
        return ReasoningDelta(
            delta=delta.delta,
            thinking_text=delta.thinking_text,
            elapsed_ms=delta.elapsed_ms,
            step_code=delta.step_code,
        )
    if delta.event == "token_delta":
        return ContentDelta(delta=delta.delta, accumulated_text=delta.accumulated_text)
    if delta.event == "tool_call_delta":
        return ToolCallDelta(
            index=delta.tool_call_index,
            tool_call_id=delta.tool_call_id,
            name=delta.tool_name,
            arguments_delta=delta.arguments_delta,
        )
    if delta.event == "usage":
        return Usage(
            input_tokens=delta.input_tokens,
            output_tokens=delta.output_tokens,
            usage_source=delta.usage_source,
            cached_input_tokens=delta.cached_input_tokens,
            reasoning_tokens=delta.reasoning_tokens,
        )
    if delta.event == "stream_error":
        return StreamErrorEvent(
            error_message=delta.error_message,
            error_code=delta.error_code or "ERR_INTERNAL_SERVER_ERROR",
            http_status=delta.http_status or 502,
        )
    return Finish(
        finish_reason=delta.finish_reason or ("tool_calls" if delta.tool_calls else "stop"),
        accumulated_text=delta.accumulated_text,
        thinking_text=delta.thinking_text,
        tool_calls=delta.tool_calls,
        latency_ms=delta.latency_ms,
        input_tokens=delta.input_tokens,
        output_tokens=delta.output_tokens,
        usage_source=delta.usage_source,
        cached_input_tokens=delta.cached_input_tokens,
        reasoning_tokens=delta.reasoning_tokens,
    )


def typed_event_to_delta(event: LlmTypedStreamEvent) -> LlmStreamDelta:
    """Convert a typed `LlmTypedStreamEvent` into an `LlmStreamDelta`."""
    if isinstance(event, ReasoningDelta):
        return LlmStreamDelta(
            event="thinking_delta",
            delta=event.delta,
            thinking_text=event.thinking_text,
            elapsed_ms=event.elapsed_ms,
            step_code=event.step_code,
        )
    if isinstance(event, ContentDelta):
        return LlmStreamDelta(
            event="token_delta",
            delta=event.delta,
            accumulated_text=event.accumulated_text,
        )
    if isinstance(event, ToolCallDelta):
        return LlmStreamDelta(
            event="tool_call_delta",
            tool_call_index=event.index,
            tool_call_id=event.tool_call_id,
            tool_name=event.name,
            arguments_delta=event.arguments_delta,
        )
    if isinstance(event, Usage):
        return LlmStreamDelta(
            event="usage",
            input_tokens=event.input_tokens,
            output_tokens=event.output_tokens,
            usage_source=event.usage_source,
            cached_input_tokens=event.cached_input_tokens,
            reasoning_tokens=event.reasoning_tokens,
        )
    if isinstance(event, StreamErrorEvent):
        return LlmStreamDelta(
            event="stream_error",
            error_message=event.error_message,
            error_code=event.error_code,
            http_status=event.http_status,
        )
    return LlmStreamDelta(
        event="turn_completed",
        accumulated_text=event.accumulated_text,
        thinking_text=event.thinking_text,
        latency_ms=event.latency_ms,
        input_tokens=event.input_tokens,
        output_tokens=event.output_tokens,
        usage_source=event.usage_source,
        tool_calls=event.tool_calls,
        finish_reason=event.finish_reason,
        cached_input_tokens=event.cached_input_tokens,
        reasoning_tokens=event.reasoning_tokens,
    )


@runtime_checkable
class LlmStreamingPort(Protocol):
    """Hexagonal port for multi-provider async chat and SSE text/reasoning/tool streaming."""

    async def complete_chat(self, request: LlmStreamRequest) -> LlmChatTurnOutcome | None:
        """Execute a non-streaming chat completion request."""
        ...

    def stream_chat_sse(self, request: LlmStreamRequest) -> AsyncIterator[LlmStreamDelta]:
        """Stream normalized `LlmStreamDelta` events asynchronously."""
        ...


async def iter_typed_stream_events(
    port: LlmStreamingPort,
    request: LlmStreamRequest,
) -> AsyncIterator[LlmTypedStreamEvent]:
    """Iterate typed `LlmTypedStreamEvent` items from any `LlmStreamingPort` implementation."""
    stream_fn = getattr(port, "stream_chat_events", None)
    if callable(stream_fn):
        async for ev in stream_fn(request):
            yield ev
        return
    async for delta in port.stream_chat_sse(request):
        yield delta_to_typed_event(delta)


__all__ = [
    "ContentDelta",
    "Finish",
    "LlmChatTurnOutcome",
    "LlmEndpointConfig",
    "LlmStreamDelta",
    "LlmStreamEventType",
    "LlmStreamRequest",
    "LlmStreamingPort",
    "LlmTypedStreamEvent",
    "ReasoningDelta",
    "ReasoningEffort",
    "StreamErrorEvent",
    "ToolCallDelta",
    "Usage",
    "delta_to_typed_event",
    "iter_typed_stream_events",
    "typed_event_to_delta",
]
