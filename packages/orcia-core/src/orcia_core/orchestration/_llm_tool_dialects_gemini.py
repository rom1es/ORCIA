"""Gemini SSE `functionCall` chunk extraction helper for `ToolCallAccumulator`."""

from __future__ import annotations

import json
from typing import Any

from orcia_core.ports.llm_streaming_port import ToolCallDelta


def process_gemini_candidate_chunk(
    slots: dict[int, dict[str, Any]],
    chunk: dict[str, Any],
) -> tuple[list[ToolCallDelta], str | None]:
    """Extract Gemini `candidates[0].content.parts[*].functionCall` deltas and finish reason."""
    emitted: list[ToolCallDelta] = []
    finish_reason: str | None = None
    candidates = chunk.get("candidates")
    if not (isinstance(candidates, list) and candidates and isinstance(candidates[0], dict)):
        return emitted, finish_reason
    cand = candidates[0]
    content_obj = cand.get("content")
    parts = content_obj.get("parts") if isinstance(content_obj, dict) else None
    if isinstance(parts, list):
        for part in parts:
            fc = part.get("functionCall") if isinstance(part, dict) else None
            if not isinstance(fc, dict):
                continue
            slot_idx = len(slots)
            tc_id = str(fc.get("id") or f"gemini_call_{slot_idx + 1}")
            tc_name = str(fc.get("name") or "")
            args_obj = fc.get("args") if isinstance(fc.get("args"), dict) else {}
            args_json = json.dumps(args_obj, ensure_ascii=False)
            slot_entry: dict[str, Any] = {
                "index": slot_idx,
                "id": tc_id,
                "name": tc_name,
                "arg_chunks": [args_json],
            }
            raw_sig = part.get("thoughtSignature") or part.get("thought_signature")
            if isinstance(raw_sig, str) and raw_sig.strip():
                slot_entry["provider_metadata"] = {"thought_signature": raw_sig}
            slots[slot_idx] = slot_entry
            finish_reason = "tool_calls"
            emitted.append(
                ToolCallDelta(
                    index=slot_idx,
                    tool_call_id=tc_id,
                    name=tc_name,
                    arguments_delta=args_json,
                )
            )
    if (fr := cand.get("finishReason")) and not slots:
        finish_reason = str(fr).lower()
    return emitted, finish_reason
