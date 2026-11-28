"""Unit tests for Gemini Native REST SSE tool-call accumulation and multi-turn serialization."""

from __future__ import annotations

from orcia_core.orchestration.llm_gemini_dialect import (
    build_gemini_native_request_body,
    parse_gemini_native_response,
)
from orcia_core.orchestration.llm_tool_dialects import (
    ToolCallAccumulator,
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
    messages = [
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
        "name": "list_issues",
        "response": {"content": '{"count": 2}'},
    }
    assert body["contents"][2]["parts"][1]["functionResponse"]["name"] == "get_status"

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
