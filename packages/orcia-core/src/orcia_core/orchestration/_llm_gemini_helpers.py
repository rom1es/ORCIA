"""Gemini Native Schema Sanitization, Thinking & Generation Config Helpers (`Story 11`)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from orcia_core.ports.llm_streaming_port import ReasoningEffort

_UNSUPPORTED_SCHEMA_KEYS = frozenset(
    {
        "$schema",
        "$id",
        "$defs",
        "definitions",
        "$comment",
        "additionalProperties",
        "default",
        "examples",
        "title",
        "exclusiveMinimum",
        "exclusiveMaximum",
        "propertyNames",
        "patternProperties",
        "$anchor",
        "$dynamicRef",
    }
)
_THINKING_BUDGETS: dict[ReasoningEffort, int] = {"fast": 1024, "balanced": 8192, "deep": 24576}
_THINKING_LEVELS: dict[ReasoningEffort, str] = {"fast": "LOW", "balanced": "MEDIUM", "deep": "HIGH"}


def _unwrap_union_branch(out: dict[str, Any], key: str) -> None:
    raw_branches = out.get(key)
    if not isinstance(raw_branches, list):
        return
    has_null = any(isinstance(b, dict) and b.get("type") == "null" for b in raw_branches)
    non_null = [
        sanitize_gemini_tool_schema(b)
        for b in raw_branches
        if isinstance(b, dict) and b.get("type") != "null"
    ]
    if has_null and len(non_null) == 1:
        del out[key]
        existing_desc = out.get("description")
        for bk, bv in non_null[0].items():
            out.setdefault(bk, bv)
        if existing_desc:
            out["description"] = existing_desc
        out["nullable"] = True
        return
    out[key] = non_null
    if has_null:
        out["nullable"] = True


def sanitize_gemini_tool_schema(schema: Any) -> dict[str, Any]:
    """Recursively strip unsupported Draft 2020-12 keywords while preserving `properties` keys."""
    if not isinstance(schema, dict):
        return {"type": "object"}
    out: dict[str, Any] = {}
    for key, val in schema.items():
        if key in _UNSUPPORTED_SCHEMA_KEYS:
            continue
        if key == "const":
            out.setdefault("enum", [val])
            continue
        if key == "properties" and isinstance(val, dict):
            out["properties"] = {str(pk): sanitize_gemini_tool_schema(pv) for pk, pv in val.items()}
            continue
        if key == "items" and isinstance(val, dict):
            out["items"] = sanitize_gemini_tool_schema(val)
            continue
        if key == "allOf" and isinstance(val, list):
            out["allOf"] = [sanitize_gemini_tool_schema(b) for b in val if isinstance(b, dict)]
            continue
        out[key] = val

    raw_type = out.get("type")
    if isinstance(raw_type, list):
        non_null_types = [t for t in raw_type if t != "null"]
        if "null" in raw_type:
            out["nullable"] = True
        if len(non_null_types) == 1:
            out["type"] = non_null_types[0]
        elif non_null_types:
            out["type"] = non_null_types
    _unwrap_union_branch(out, "anyOf")
    _unwrap_union_branch(out, "oneOf")
    return out


def normalize_reasoning_effort(
    effort: str | None,
    *,
    speed_mode: str | None = None,
) -> ReasoningEffort | None:
    """Normalize explicit effort or map `speed_mode` to `fast | balanced | deep`."""
    low = (effort or "").strip().lower()
    if low == "fast":
        return "fast"
    if low == "balanced":
        return "balanced"
    if low == "deep":
        return "deep"
    sm = (speed_mode or "").strip().upper()
    if sm == "SPEED_3_DEEP_AUDIT":
        return "deep"
    if sm == "SPEED_2_AGENT_TOOLS":
        return "balanced"
    if sm == "SPEED_1_FAST":
        return "fast"
    return None


def build_gemini_thinking_config(
    *,
    model_name: str,
    include_thoughts: bool,
    reasoning_effort: ReasoningEffort | None,
) -> dict[str, Any] | None:
    """Build Gemini `thinkingConfig` (`2.5` `thinkingBudget` vs `3+/4+` `thinkingLevel`)."""
    if reasoning_effort is None:
        return {"includeThoughts": True} if include_thoughts else None
    cfg: dict[str, Any] = {}
    if include_thoughts:
        cfg["includeThoughts"] = True
    if "2.5" in (model_name or "").lower():
        cfg["thinkingBudget"] = _THINKING_BUDGETS[reasoning_effort]
    else:
        cfg["thinkingLevel"] = _THINKING_LEVELS[reasoning_effort]
    return cfg


def build_gemini_generation_config(
    *,
    model_name: str = "",
    include_thoughts: bool = True,
    reasoning_effort: ReasoningEffort | None = None,
    temperature: float | None = None,
    top_p: float | None = None,
    max_output_tokens: int | None = None,
    stop_sequences: Sequence[str] = (),
) -> dict[str, Any] | None:
    """Build Gemini `generationConfig` combining `thinkingConfig` and sampling controls."""
    cfg: dict[str, Any] = {}
    thinking = build_gemini_thinking_config(
        model_name=model_name,
        include_thoughts=include_thoughts,
        reasoning_effort=reasoning_effort,
    )
    if thinking is not None:
        cfg["thinkingConfig"] = thinking
    if temperature is not None:
        cfg["temperature"] = float(temperature)
    if top_p is not None:
        cfg["topP"] = float(top_p)
    if max_output_tokens is not None and max_output_tokens > 0:
        cfg["maxOutputTokens"] = int(max_output_tokens)
    stops = [s for s in stop_sequences if s]
    if stops:
        cfg["stopSequences"] = stops
    return cfg or None


def build_gemini_tool_config(tool_choice: str | dict[str, Any] | None) -> dict[str, Any] | None:
    """Map provider-agnostic `tool_choice` to Gemini `toolConfig.functionCallingConfig`."""
    if tool_choice is None:
        return None
    if isinstance(tool_choice, str):
        mode_map = {"auto": "AUTO", "required": "ANY", "any": "ANY", "none": "NONE"}
        mapped = mode_map.get(tool_choice.strip().lower())
        return {"functionCallingConfig": {"mode": mapped}} if mapped else None
    fn_obj = tool_choice.get("function")
    name = str(
        tool_choice.get("name") or (fn_obj.get("name") if isinstance(fn_obj, dict) else "") or ""
    ).strip()
    if name:
        return {"functionCallingConfig": {"mode": "ANY", "allowedFunctionNames": [name]}}
    choice_type = str(tool_choice.get("type") or "").strip().lower()
    if choice_type in ("auto", "any", "required", "none"):
        mode = "ANY" if choice_type == "required" else choice_type.upper()
        return {"functionCallingConfig": {"mode": mode}}
    return None


def extract_thought_signature_from_tool_call(tc: dict[str, Any]) -> str | None:
    """Extract non-empty Gemini `thoughtSignature` from `provider_metadata` or direct keys."""
    pm = tc.get("provider_metadata")
    raw_sig = (
        (pm.get("thought_signature") or pm.get("thoughtSignature"))
        if isinstance(pm, dict)
        else None
    ) or (tc.get("thought_signature") or tc.get("thoughtSignature"))
    return raw_sig if isinstance(raw_sig, str) and raw_sig.strip() else None


def build_gemini_function_declarations(tools: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build sanitized Gemini `functionDeclarations` entries from OpenAI-format tools."""
    return [
        {
            "name": str(t.get("function", {}).get("name") or "tool"),
            "description": str(t.get("function", {}).get("description") or ""),
            "parameters": sanitize_gemini_tool_schema(
                t.get("function", {}).get("parameters") or {"type": "object"}
            ),
        }
        for t in tools
        if isinstance(t, dict)
    ]
