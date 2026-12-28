"""DeterministicCassetteLLM — 0 $ reproducible LLM test double for CI (AD-17 Layer 4)."""

from __future__ import annotations

import asyncio
import hashlib
import math
import operator
import re
import struct
import time
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from functools import lru_cache
from itertools import repeat
from typing import Any

from orcia_core.ports.embedding import EMBEDDING_FIXED_DIMENSION, EmbeddingPort
from orcia_core.ports.llm_port import (
    LlmCompletionResponse,
    LlmGatewayPort,
    LlmPromptRequest,
    assert_model_orthogonality,
    compute_prompt_sha256,
)
from orcia_core.ports.llm_streaming_port import (
    ContentDelta,
    Finish,
    LlmChatTurnOutcome,
    LlmStreamDelta,
    LlmStreamingPort,
    LlmStreamRequest,
    LlmTypedStreamEvent,
    ReasoningDelta,
    ToolCallDelta,
    Usage,
    typed_event_to_delta,
)
from orcia_core.testing._cassette_locales import get_cassette_default_copy
from orcia_core.testing._cassette_tool_cassettes import (
    build_cassette_tool_delta_fragments,
    resolve_cassette_tool_scenario,
)


@dataclass(frozen=True, slots=True)
class CassetteEntry:
    """Pre-recorded deterministic response for a prompt fingerprint or scenario."""

    content: str
    scenario_tag: str = "STANDARD"
    input_tokens: int = 64
    output_tokens: int = 128


class DeterministicCassetteLLM(LlmGatewayPort):
    """Deterministic LLM adapter replaying recorded cassettes with 0 external calls ($0 cost)."""

    is_cassette_adapter: bool = True

    def __init__(self, entries: dict[str, CassetteEntry] | None = None) -> None:
        self._entries: dict[str, CassetteEntry] = dict(entries or {})
        self._call_history: list[LlmPromptRequest] = []

    @property
    def call_history(self) -> tuple[LlmPromptRequest, ...]:
        """Return immutable tuple of all recorded requests."""
        return tuple(self._call_history)

    def register(self, key_or_sha256: str, entry: CassetteEntry) -> None:
        """Register a cassette entry under an exact `sha256:...` or keyword trigger."""
        self._entries[key_or_sha256] = entry

    async def complete(self, request: LlmPromptRequest) -> LlmCompletionResponse:
        """Replay a deterministic response for `request` without network calls (`0 $`)."""
        if request.executor_model_family is not None:
            assert_model_orthogonality(request.executor_model_family, request.model_family)

        self._call_history.append(request)
        prompt_hash = compute_prompt_sha256(request)

        entry = self._entries.get(prompt_hash)
        if entry is None:
            for trigger, candidate in self._entries.items():
                if not trigger.startswith("sha256:") and trigger in request.user_prompt:
                    entry = candidate
                    break

        if entry is None:
            if request.execution_mode == "FAST_PATH":
                entry = CassetteEntry(
                    content=get_cassette_default_copy()["fast_path_assumption"],
                    scenario_tag="FAST_PATH_ASSUMPTION",
                )
            elif "AMBIGU" in request.user_prompt.upper():
                entry = CassetteEntry(
                    content="WAITING_FOR_HUMAN_ARBITRATION",
                    scenario_tag="WAITING_FOR_HUMAN_ARBITRATION",
                )
            else:
                entry = CassetteEntry(
                    content=f"DETERMINISTIC_ACK:{prompt_hash[:19]}",
                    scenario_tag="DEFAULT_CASSETTE",
                )

        return LlmCompletionResponse(
            content=entry.content,
            model_family=request.model_family,
            model_id=request.model_id,
            prompt_sha256=prompt_hash,
            input_tokens=entry.input_tokens,
            output_tokens=entry.output_tokens,
            estimated_cost_usd=0.0,
            scenario_tag=entry.scenario_tag,
        )


@lru_cache(maxsize=2048)
def _cassette_vector_1024_cached(text: str) -> tuple[float, ...]:
    """Derive a cached deterministic 1024-dim unit-normalized tuple from `text` ($0 cost)."""
    sha256 = hashlib.sha256
    current = sha256(text.encode("utf-8")).digest()
    buf = bytearray(EMBEDDING_FIXED_DIMENSION * 4)
    for offset in range(0, len(buf), 32):
        current = sha256(current).digest()
        buf[offset : offset + 32] = current
    raw = struct.unpack(f"{EMBEDDING_FIXED_DIMENSION}f", buf)
    sq_sum = math.sumprod(raw, raw)
    if math.isfinite(sq_sum):
        values = raw
        norm = math.sqrt(sq_sum) or 1.0
    else:
        values = tuple(val if math.isfinite(val) else 0.0 for val in raw)
        norm = math.sqrt(math.sumprod(values, values)) or 1.0
    return tuple(map(round, map(operator.truediv, values, repeat(norm)), repeat(6)))


def _cassette_vector_1024(text: str) -> list[float]:
    """Derive a deterministic 1024-dim unit-normalized vector from `text` ($0 cost)."""
    return list(_cassette_vector_1024_cached(text))


class DeterministicCassetteEmbedding(EmbeddingPort):
    """Deterministic 1024-dim embedding adapter for CI/E2E cassette mode (`0 $` network calls)."""

    def __init__(self, *, mapping_id: str | None = None) -> None:
        self._mapping_id = (mapping_id or "").strip()

    @property
    def dimension(self) -> int:
        return EMBEDDING_FIXED_DIMENSION

    @property
    def cache_key(self) -> str:
        return f"cassette:{self._mapping_id or 'default'}:{self.dimension}"

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [_cassette_vector_1024(text) for text in texts]

    async def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        return await self.embed(texts)

    async def embed_query(self, query: str) -> list[float]:
        return _cassette_vector_1024(query)

    def embed_query_sync(self, query: str) -> list[float]:
        return _cassette_vector_1024(query)


_SLOW_STREAM_MARKER = "[CASSETTE_SLOW_STREAM]"
_SLOW_STREAM_MS_RE = re.compile(r"\[CASSETTE_SLOW_STREAM_MS:(\d+)\]")
_SLOW_STREAM_CHUNKS = 20


def _resolve_slow_stream_delay_s(request: LlmStreamRequest) -> float | None:
    user_msg = next(
        (
            str(m.get("content") or "")
            for m in reversed(request.messages)
            if m.get("role") == "user"
        ),
        "",
    )
    if _SLOW_STREAM_MARKER not in user_msg:
        return None
    m = _SLOW_STREAM_MS_RE.search(user_msg)
    delay_ms = int(m.group(1)) if m is not None else 350
    return max(10, min(2000, delay_ms)) / 1000.0


class DeterministicCassetteLlmStreamingAdapter(LlmStreamingPort):
    """Deterministic `LlmStreamingPort` adapter for CI/E2E cassette mode (`0 $` network calls)."""

    is_cassette_adapter: bool = True

    def __init__(self, *, canned_reply: str | None = None) -> None:
        self._canned_reply = canned_reply

    def _build_reply(self, request: LlmStreamRequest) -> tuple[str, str, int, int]:
        user_msg = next(
            (
                str(m.get("content") or "")
                for m in reversed(request.messages)
                if m.get("role") == "user"
            ),
            "",
        )
        digest = hashlib.sha256(user_msg.encode("utf-8")).hexdigest()
        reply = self._canned_reply or f"DETERMINISTIC_ACK:sha256:{digest[:12]}"
        thinking = "Cassette deterministic reasoning."
        in_tok = max(1, sum(len(str(m.get("content") or "")) for m in request.messages) // 4)
        out_tok = max(1, (len(reply) + len(thinking)) // 4)
        return reply, thinking, in_tok, out_tok

    async def complete_chat(self, request: LlmStreamRequest) -> LlmChatTurnOutcome | None:
        t0 = time.perf_counter()
        if (tool_sc := resolve_cassette_tool_scenario(request)) is not None:
            content, t_calls, finish_reason = tool_sc
            in_tok = max(1, sum(len(str(m.get("content") or "")) for m in request.messages) // 4)
            out_tok = max(8, (len(content) // 4) + len(t_calls) * 16)
            return LlmChatTurnOutcome(
                content=content,
                thinking_text="Cassette deterministic tool reasoning.",
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                tool_calls=t_calls,
                input_tokens=in_tok,
                output_tokens=out_tok,
                usage_source="estimated",
                finish_reason=finish_reason,
            )
        reply, thinking, in_tok, out_tok = self._build_reply(request)
        return LlmChatTurnOutcome(
            content=reply,
            thinking_text=thinking,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            input_tokens=in_tok,
            output_tokens=out_tok,
            usage_source="estimated",
            finish_reason="stop",
        )

    async def stream_chat_events(
        self, request: LlmStreamRequest
    ) -> AsyncIterator[LlmTypedStreamEvent]:
        t0 = time.perf_counter()
        if (tool_sc := resolve_cassette_tool_scenario(request)) is not None:
            content, t_calls, finish_reason = tool_sc
            thinking = "Cassette deterministic tool reasoning."
            in_tok = max(1, sum(len(str(m.get("content") or "")) for m in request.messages) // 4)
            out_tok = max(8, (len(content) // 4) + len(t_calls) * 16)
            yield ReasoningDelta(
                delta=thinking,
                thinking_text=thinking,
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )
            for idx, tc in enumerate(t_calls):
                p1, p2 = build_cassette_tool_delta_fragments(tc)
                yield ToolCallDelta(
                    index=idx,
                    tool_call_id=str(tc["id"]),
                    name=str(tc["name"]),
                    arguments_delta=p1,
                )
                yield ToolCallDelta(
                    index=idx,
                    tool_call_id=str(tc["id"]),
                    name=str(tc["name"]),
                    arguments_delta=p2,
                )
            if content:
                yield ContentDelta(delta=content, accumulated_text=content)
            yield Usage(input_tokens=in_tok, output_tokens=out_tok, usage_source="estimated")
            yield Finish(
                finish_reason=finish_reason,
                accumulated_text=content,
                thinking_text=thinking,
                tool_calls=t_calls,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                input_tokens=in_tok,
                output_tokens=out_tok,
                usage_source="estimated",
            )
            return

        slow_delay_s = _resolve_slow_stream_delay_s(request)
        if slow_delay_s is not None:
            thinking = "Cassette slow-stream deterministic reasoning."
            yield ReasoningDelta(
                delta=thinking,
                thinking_text=thinking,
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )
            slow_acc: list[str] = []
            for idx in range(1, _SLOW_STREAM_CHUNKS + 1):
                chunk = f"SLOW_CHUNK_{idx:02d}: deterministic stream fragment.\n"
                slow_acc.append(chunk)
                yield ContentDelta(delta=chunk, accumulated_text="".join(slow_acc))
                if idx < _SLOW_STREAM_CHUNKS:
                    await asyncio.sleep(slow_delay_s)
            full_reply = "".join(slow_acc)
            in_tok = max(1, sum(len(str(m.get("content") or "")) for m in request.messages) // 4)
            out_tok = max(1, (len(full_reply) + len(thinking)) // 4)
            yield Usage(input_tokens=in_tok, output_tokens=out_tok, usage_source="estimated")
            yield Finish(
                finish_reason="stop",
                accumulated_text=full_reply,
                thinking_text=thinking,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                input_tokens=in_tok,
                output_tokens=out_tok,
                usage_source="estimated",
            )
            return

        reply, thinking, in_tok, out_tok = self._build_reply(request)
        yield ReasoningDelta(
            delta=thinking,
            thinking_text=thinking,
            elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )
        acc: list[str] = []
        for chunk in reply.splitlines(keepends=True) or [reply]:
            acc.append(chunk)
            yield ContentDelta(delta=chunk, accumulated_text="".join(acc))
        yield Usage(input_tokens=in_tok, output_tokens=out_tok, usage_source="estimated")
        yield Finish(
            finish_reason="stop",
            accumulated_text=reply,
            thinking_text=thinking,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            input_tokens=in_tok,
            output_tokens=out_tok,
            usage_source="estimated",
        )

    async def stream_chat_sse(self, request: LlmStreamRequest) -> AsyncIterator[LlmStreamDelta]:
        async for event in self.stream_chat_events(request):
            if isinstance(event, Usage):
                continue
            yield typed_event_to_delta(event)


def build_cassette_gateway_plugin(**kwargs: Any) -> LlmGatewayPort:
    """Entry point target for `cassette` deterministic CI LLM gateway."""
    return DeterministicCassetteLLM(**kwargs)
