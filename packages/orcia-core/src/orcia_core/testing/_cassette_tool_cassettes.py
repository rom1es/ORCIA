"""Deterministic Tool-Calling Cassette Fixtures for OpenAI-Compatible & Anthropic Dialects."""

from __future__ import annotations

import json
import re
from typing import Any

from orcia_core.ports.llm_streaming_port import LlmStreamRequest

_FORCED_TOOL_NAME_RE = re.compile(r"\[CASSETTE_TOOL_NAME:([A-Za-z0-9_.-]+)\]")
_CASSETTE_MARKERS_RE = re.compile(
    r"\[(?:CASSETTE_TOOL_LOOP|CASSETTE_MULTI_STEP_LOOP|CASSETTE_CITE_EVIDENCE|CASSETTE_TOOL_NAME:[A-Za-z0-9_.-]+)\]"
)


def _extract_first_tool_name(request: LlmStreamRequest) -> str:
    for tool in request.tools:
        if isinstance(tool, dict):
            fn = tool.get("function")
            if isinstance(fn, dict) and fn.get("name"):
                return str(fn["name"])
            if tool.get("name"):
                return str(tool["name"])
    return "query_workspace_knowledge_and_glossary"


def _extract_codegraph_repo_alias(request: LlmStreamRequest, tool_name: str) -> str | None:
    for tool in request.tools:
        if not isinstance(tool, dict):
            continue
        fn = tool.get("function")
        target = fn if isinstance(fn, dict) else tool
        if str(target.get("name") or "") != tool_name:
            continue
        params = target.get("parameters") or target.get("input_schema")
        if not isinstance(params, dict):
            continue
        props = params.get("properties")
        if not isinstance(props, dict):
            continue
        repo_prop = props.get("repo_alias")
        if isinstance(repo_prop, dict):
            enum_vals = repo_prop.get("enum")
            if isinstance(enum_vals, list) and enum_vals and isinstance(enum_vals[0], str):
                return enum_vals[0]
    return None


def _is_anthropic_endpoint(request: LlmStreamRequest) -> bool:
    ep = request.endpoint
    return ep.protocol_mode == "anthropic_messages" or "anthropic" in ep.provider.lower()


def resolve_cassette_tool_scenario(
    request: LlmStreamRequest,
) -> tuple[str, tuple[dict[str, Any], ...], str] | None:
    """Resolve `(content, tool_calls, finish_reason)` for deterministic tool-calling cassettes.

    Returns `None` when request should follow standard text cassette playback.
    """
    all_text = "\n".join(str(m.get("content") or "") for m in request.messages)
    has_tool_result = any(str(m.get("role") or "") == "tool" for m in request.messages)
    always_loop = "[CASSETTE_MULTI_STEP_LOOP]" in all_text
    tool_loop_trigger = "[CASSETTE_TOOL_LOOP]" in all_text or always_loop

    if not tool_loop_trigger:
        return None

    is_ant = _is_anthropic_endpoint(request)
    if not request.tools or (has_tool_result and not always_loop):
        tool_summaries = [
            str(m.get("content") or "")
            for m in request.messages
            if str(m.get("role") or "") == "tool"
        ]
        joined = " | ".join(tool_summaries) if tool_summaries else "no-tool-evidence"
        dialect_tag = "anthropic" if is_ant else "openai_compatible"
        finish_reason = "end_turn" if is_ant else "stop"
        cite_suffix = (
            " — evidence [S1] [G1] verified." if "[CASSETTE_CITE_EVIDENCE]" in all_text else ""
        )
        return (
            f"DETERMINISTIC_TOOL_SYNTHESIS ({dialect_tag}): {joined}{cite_suffix}",
            (),
            finish_reason,
        )

    forced = _FORCED_TOOL_NAME_RE.search(all_text)
    tool_name = forced.group(1) if forced else _extract_first_tool_name(request)
    last_user = next(
        (
            str(m.get("content") or "")
            for m in reversed(request.messages)
            if str(m.get("role") or "") == "user"
        ),
        "query",
    )
    tc_id = "toolu_ant_cassette_1" if is_ant else "call_oai_cassette_1"
    finish_reason = "tool_use" if is_ant else "tool_calls"
    query_text = _CASSETTE_MARKERS_RE.sub("", last_user).strip() or "context"
    args: dict[str, Any] = {"query": query_text}
    if tool_name == "codegraph_locate_symbol":
        repo_alias = _extract_codegraph_repo_alias(request, tool_name)
        if repo_alias is not None:
            args = {"repo_alias": repo_alias, "query": query_text}
    elif tool_name in (
        "check_resource_state",
        "outline_resource_structure",
        "inspect_resource_lines",
    ):
        args = {"resource_uri": "docs/testing-strategy.md"}
        if tool_name == "inspect_resource_lines":
            args.update({"start_line": 1, "end_line": 20})
    tc = {
        "id": tc_id,
        "name": tool_name,
        "arguments": args,
    }
    return "", (tc,), finish_reason


def build_cassette_tool_delta_fragments(tc: dict[str, Any]) -> tuple[str, str]:
    """Split serialized JSON arguments into two deterministic streaming fragments."""
    raw = json.dumps(tc.get("arguments") or {}, ensure_ascii=False)
    mid = max(1, len(raw) // 2)
    return raw[:mid], raw[mid:]


__all__ = ["build_cassette_tool_delta_fragments", "resolve_cassette_tool_scenario"]
