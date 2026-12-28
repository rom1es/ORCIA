"""Unit tests for Gemini Native REST SSE tool-call accumulation and multi-turn serialization."""

from __future__ import annotations

from typing import Any

from orcia_core.orchestration._llm_gemini_helpers import sanitize_gemini_tool_schema
from orcia_core.orchestration.llm_gemini_dialect import (
    build_gemini_native_request_body,
    parse_gemini_native_response,
)
from orcia_core.orchestration.llm_tool_dialects import (
    ToolCallAccumulator,
    format_messages_for_dialect,
    format_tool_result_message,
)


def test_tool_call_accumulator_parses_gemini_sse_function_call_chunks() -> None:
    """Gemini SSE `candidates[0].content.parts[*].functionCall` chunks accumulate cleanly."""
    acc = ToolCallAccumulator()
    deltas_1 = acc.process_chunk(
        {
            "candidates": [
                {
                    "content": {
                        "role": "model",
                        "parts": [
                            {
                                "functionCall": {
                                    "name": "search_workspace_docs",
                                    "args": {"query": "privacy"},
                                }
                            }
                        ],
                    },
                    "finishReason": "STOP",
                }
            ]
        }
    )
    assert len(deltas_1) == 1
    assert deltas_1[0].name == "search_workspace_docs"
    assert acc.finish_reason == "tool_calls"
    finalized = acc.finalize_tool_calls()
    assert len(finalized) == 1
    assert finalized[0]["name"] == "search_workspace_docs"
    assert finalized[0]["arguments"] == {"query": "privacy"}

    acc_text = ToolCallAccumulator()
    assert (
        acc_text.process_chunk(
            {"candidates": [{"content": {"parts": [{"text": "Done"}]}, "finishReason": "STOP"}]}
        )
        == []
    )
    assert acc_text.finish_reason == "stop"


def test_build_gemini_native_request_body_serializes_multi_turn_tool_calls_and_responses() -> None:
    """Assistant `tool_calls` and `role='tool'` map to `functionCall` / `functionResponse` parts."""
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": "Be concise."},
        {"role": "user", "content": "Check repo"},
        {
            "role": "assistant",
            "content": "Let me look up both tools.",
            "tool_calls": [
                "ignored-non-dict",
                {"id": "gemini_call_1", "name": "list_issues", "arguments": {"repo": "orcia"}},
                {
                    "id": "gemini_call_2",
                    "function": {"name": "get_status", "arguments": '{"id": 9}'},
                },
            ],
        },
        format_tool_result_message(
            tool_call_id="gemini_call_1",
            name="list_issues",
            content='{"count": 2}',
        ),
        format_tool_result_message(
            tool_call_id="gemini_call_2",
            name="get_status",
            content='{"ok": true}',
        ),
    ]
    body = build_gemini_native_request_body(
        messages,
        tools=[
            {
                "type": "function",
                "function": {"name": "list_issues", "parameters": {"type": "object"}},
            }
        ],
    )
    assert body["systemInstruction"] == {"parts": [{"text": "Be concise."}]}
    assert body["tools"] == [
        {
            "functionDeclarations": [
                {"name": "list_issues", "description": "", "parameters": {"type": "object"}}
            ]
        }
    ]
    assert len(body["contents"]) == 3
    assert body["contents"][1]["role"] == "model"
    assert body["contents"][1]["parts"][0] == {"text": "Let me look up both tools."}
    assert body["contents"][1]["parts"][1]["functionCall"] == {
        "name": "list_issues",
        "args": {"repo": "orcia"},
    }
    assert body["contents"][2]["role"] == "user"
    assert len(body["contents"][2]["parts"]) == 2
    assert body["contents"][2]["parts"][0]["functionResponse"] == {
        "id": "gemini_call_1",
        "name": "list_issues",
        "response": {"content": '{"count": 2}'},
    }
    assert body["contents"][2]["parts"][1]["functionResponse"]["name"] == "get_status"
    assert body["contents"][2]["parts"][1]["functionResponse"]["id"] == "gemini_call_2"

    no_id_body = build_gemini_native_request_body(
        [
            {"role": "user", "content": "hi"},
            {"role": "tool", "tool_call_id": "", "name": "ping", "content": "pong"},
        ]
    )
    assert "id" not in no_id_body["contents"][1]["parts"][0]["functionResponse"]

    clean, _, parsed_tcs = parse_gemini_native_response(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"text": "Checking..."},
                            {"functionCall": {"name": "list_issues", "args": {"repo": "orcia"}}},
                        ]
                    }
                }
            ]
        }
    )
    assert clean == "Checking..."
    assert len(parsed_tcs) == 1
    assert parsed_tcs[0]["name"] == "list_issues"
    assert "provider_metadata" not in parsed_tcs[0]


def test_thought_signature_preserved_across_gemini_loops_and_stripped_in_other_dialects() -> None:
    """AC-01: Capture `thoughtSignature`, replay on Gemini, strip on OpenAI/Anthropic."""
    acc = ToolCallAccumulator()
    acc.process_chunk(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "functionCall": {"id": "c1", "name": "search", "args": {"q": "a"}},
                                "thoughtSignature": "sig_sse_1",
                            },
                            {
                                "functionCall": {"id": "c2", "name": "fetch", "args": {"id": 2}},
                                "thought_signature": "sig_sse_2",
                            },
                        ]
                    }
                }
            ]
        }
    )
    finalized = acc.finalize_tool_calls()
    assert finalized[0]["provider_metadata"] == {"thought_signature": "sig_sse_1"}
    assert finalized[1]["provider_metadata"] == {"thought_signature": "sig_sse_2"}

    _, _, non_stream_tcs = parse_gemini_native_response(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "functionCall": {"name": "search", "args": {"q": "b"}},
                                "thoughtSignature": "sig_json_1",
                            }
                        ]
                    }
                }
            ]
        }
    )
    assert non_stream_tcs[0]["provider_metadata"] == {"thought_signature": "sig_json_1"}

    msgs: list[dict[str, Any]] = [
        {"role": "user", "content": "Find info"},
        {"role": "assistant", "content": "", "tool_calls": list(finalized)},
        format_tool_result_message(tool_call_id="c1", name="search", content="ok"),
    ]
    gem_body = build_gemini_native_request_body(msgs)
    model_parts = gem_body["contents"][1]["parts"]
    assert model_parts[0]["thoughtSignature"] == "sig_sse_1"
    assert model_parts[1]["thoughtSignature"] == "sig_sse_2"

    for dialect in ("openai_compatible", "anthropic_messages"):
        formatted = format_messages_for_dialect(msgs, dialect=dialect)
        assert "thoughtSignature" not in str(formatted)
        assert "thought_signature" not in str(formatted)
        assert "provider_metadata" not in str(formatted)


def test_gemini_tool_schema_sanitization_and_tool_config_mapping() -> None:
    """AC-07: Strip Draft 2020-12 keys, preserve user `properties` names, and map `toolConfig`."""
    raw_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$defs": {"Inner": {"type": "string"}},
        "title": "RootTitle",
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "default": {"type": ["string", "null"], "default": "fallback", "title": "DefaultProp"},
            "title": {
                "anyOf": [{"type": "string"}, {"type": "null"}],
                "description": "User title field",
            },
            "mode": {"const": "strict"},
            "items_list": {
                "type": "array",
                "items": {"type": "integer", "exclusiveMinimum": 0},
            },
        },
        "required": ["default"],
    }
    sanitized = sanitize_gemini_tool_schema(raw_schema)
    assert "$schema" not in sanitized
    assert "$defs" not in sanitized
    assert "title" not in sanitized
    assert "additionalProperties" not in sanitized
    assert "default" in sanitized["properties"]
    assert "title" in sanitized["properties"]
    assert sanitized["properties"]["default"] == {"type": "string", "nullable": True}
    assert sanitized["properties"]["title"] == {
        "type": "string",
        "description": "User title field",
        "nullable": True,
    }
    assert sanitized["properties"]["mode"] == {"enum": ["strict"]}
    assert sanitized["properties"]["items_list"]["items"] == {"type": "integer"}

    tools = [{"type": "function", "function": {"name": "do_work", "parameters": raw_schema}}]
    for choice, expected in (
        ("auto", {"functionCallingConfig": {"mode": "AUTO"}}),
        ("required", {"functionCallingConfig": {"mode": "ANY"}}),
        ("none", {"functionCallingConfig": {"mode": "NONE"}}),
        (
            {"type": "function", "function": {"name": "do_work"}},
            {"functionCallingConfig": {"mode": "ANY", "allowedFunctionNames": ["do_work"]}},
        ),
    ):
        body = build_gemini_native_request_body(
            [{"role": "user", "content": "hi"}], tools=tools, tool_choice=choice
        )
        assert body["toolConfig"] == expected
        decl_params = body["tools"][0]["functionDeclarations"][0]["parameters"]
        assert "$schema" not in decl_params
        assert "default" in decl_params["properties"]
