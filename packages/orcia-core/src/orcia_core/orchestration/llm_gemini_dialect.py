"""Google Gemini Native (`CAP-076`) & Anthropic request/response dialect helpers."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any
from urllib.parse import urlparse

from orcia_core.orchestration._llm_gemini_helpers import (
    build_gemini_function_declarations,
    build_gemini_generation_config,
    build_gemini_tool_config,
    extract_thought_signature_from_tool_call,
)
from orcia_core.orchestration.llm_tool_dialects import parse_json_arguments
from orcia_core.ports.llm_streaming_port import ReasoningEffort

_THINK_TAG_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)
_UNCLOSED_THINK_RE = re.compile(r"<think>(.*)$", re.DOTALL | re.IGNORECASE)


def separate_think_tags(raw_content: str, explicit_reasoning: str = "") -> tuple[str, str]:
    """Separate `<think>...</think>` blocks and explicit reasoning from clean content."""
    thinking_parts = [explicit_reasoning.strip()] if explicit_reasoning.strip() else []
    text = raw_content or ""
    for match in _THINK_TAG_RE.finditer(text):
        if extracted := match.group(1).strip():
            thinking_parts.append(extracted)
    cleaned = _THINK_TAG_RE.sub("", text)
    if (unclosed := _UNCLOSED_THINK_RE.search(cleaned)) is not None:
        if partial := unclosed.group(1).strip():
            thinking_parts.append(partial)
        cleaned = cleaned[: unclosed.start()]
    return cleaned.strip(), "\n\n".join(thinking_parts).strip()


def is_google_gemini_native_provider(endpoint_uri: str, provider: str = "") -> bool:
    """Return True when targeting Google Gemini Native API (`/v1beta`), False for Mode A."""
    u, p = endpoint_uri.strip().lower().rstrip("/"), provider.strip().lower()
    if "/openai" in u or u.endswith("/chat/completions"):
        return False
    return (
        "generativelanguage.googleapis.com" in u
        or ":generatecontent" in u
        or ":streamgeneratecontent" in u
        or "google" in p
        or "gemini" in p
    )


def build_gemini_native_url(endpoint_uri: str, model_name: str, *, stream: bool = False) -> str:
    """Construct Google Gemini Native `:generateContent` or `:streamGenerateContent?alt=sse` URL."""
    base = endpoint_uri.strip().rstrip("/")
    cleaned_name = (model_name or "").strip()
    if not cleaned_name:
        raise ValueError("model_name is mandatory and cannot be empty")
    model_id = cleaned_name.removeprefix("models/").strip()
    if not model_id:
        raise ValueError("model_name is mandatory and cannot be empty")
    action = "streamGenerateContent?alt=sse" if stream else "generateContent"
    if ":generateContent" in base or ":streamGenerateContent" in base:
        prefix = base.split(":generateContent")[0].split(":streamGenerateContent")[0]
        return f"{prefix}:{action}"
    parsed = urlparse(base)
    if not parsed.path or parsed.path == "/":
        base = f"{base}/v1beta"
    if base.endswith(f"/models/{model_id}"):
        return f"{base}:{action}"
    if base.endswith("/models"):
        return f"{base}/{model_id}:{action}"
    return f"{base}/models/{model_id}:{action}"


def build_gemini_native_headers(api_key: str | None) -> dict[str, str]:
    """Build headers for Google Gemini Native API (`x-goog-api-key`)."""
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if api_key and api_key.strip():
        headers["x-goog-api-key"] = api_key.strip()
    return headers


def build_gemini_native_request_body(
    messages: list[dict[str, Any]],
    *,
    include_thoughts: bool = True,
    tools: list[dict[str, Any]] | None = None,
    model_name: str = "",
    reasoning_effort: ReasoningEffort | None = None,
    tool_choice: str | dict[str, Any] | None = None,
    temperature: float | None = None,
    top_p: float | None = None,
    max_output_tokens: int | None = None,
    stop_sequences: Sequence[str] = (),
) -> dict[str, Any]:
    """Build Google Gemini Native `:generateContent` JSON body with `thinkingConfig`."""
    sys_blocks = [
        str(m.get("content") or "").strip()
        for m in messages
        if m.get("role") == "system" and str(m.get("content") or "").strip()
    ]
    contents: list[dict[str, Any]] = []
    tool_names_by_id: dict[str, str] = {}
    for m in messages:
        role = str(m.get("role") or "user").strip().lower()
        if role == "system":
            continue
        raw_tcs = m.get("tool_calls")
        if role == "assistant" and isinstance(raw_tcs, (list, tuple)) and raw_tcs:
            parts: list[dict[str, Any]] = []
            txt = str(m.get("content") or "")
            if txt:
                parts.append({"text": txt})
            for tc in raw_tcs:
                if not isinstance(tc, dict):
                    continue
                raw_fn = tc.get("function")
                fn_obj: dict[str, Any] = raw_fn if isinstance(raw_fn, dict) else {}
                tc_id = str(tc.get("id") or "")
                tc_name = str(tc.get("name") or fn_obj.get("name") or "")
                if tc_id and tc_name:
                    tool_names_by_id[tc_id] = tc_name
                raw_args = tc["arguments"] if "arguments" in tc else fn_obj.get("arguments")
                fc_part: dict[str, Any] = {
                    "functionCall": {"name": tc_name, "args": parse_json_arguments(raw_args)}
                }
                if (sig := extract_thought_signature_from_tool_call(tc)) is not None:
                    fc_part["thoughtSignature"] = sig
                parts.append(fc_part)
            contents.append({"role": "model", "parts": parts})
            continue
        if role == "tool":
            tc_id = str(m.get("tool_call_id") or "")
            fn_name = str(m.get("name") or tool_names_by_id.get(tc_id) or "tool")
            fr_body: dict[str, Any] = {
                "name": fn_name,
                "response": {"content": str(m.get("content") or "")},
            }
            if tc_id:
                fr_body["id"] = tc_id
            fr_part = {"functionResponse": fr_body}
            if (
                contents
                and contents[-1].get("role") == "user"
                and isinstance(contents[-1].get("parts"), list)
                and contents[-1]["parts"]
                and "functionResponse" in contents[-1]["parts"][0]
            ):
                contents[-1]["parts"].append(fr_part)
            else:
                contents.append({"role": "user", "parts": [fr_part]})
            continue
        contents.append(
            {
                "role": "model" if role == "assistant" else "user",
                "parts": [{"text": str(m.get("content") or "")}],
            }
        )
    body: dict[str, Any] = {
        "contents": contents or [{"role": "user", "parts": [{"text": "Hello"}]}]
    }
    if sys_blocks:
        body["systemInstruction"] = {"parts": [{"text": "\n\n".join(sys_blocks)}]}
    gen_cfg = build_gemini_generation_config(
        model_name=model_name,
        include_thoughts=include_thoughts,
        reasoning_effort=reasoning_effort,
        temperature=temperature,
        top_p=top_p,
        max_output_tokens=max_output_tokens,
        stop_sequences=stop_sequences,
    )
    if gen_cfg is not None:
        body["generationConfig"] = gen_cfg
    if tools:
        decls = build_gemini_function_declarations(tools)
        if decls:
            body["tools"] = [{"functionDeclarations": decls}]
            if (tool_cfg := build_gemini_tool_config(tool_choice)) is not None:
                body["toolConfig"] = tool_cfg
    return body


def parse_gemini_native_response(
    data: dict[str, Any],
) -> tuple[str, str, tuple[dict[str, Any], ...]]:
    """Extract `(clean_content, thinking_text, tool_calls)` from Gemini `candidates[0].content`."""
    candidates = data.get("candidates")
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        return "", "", ()
    content_obj = candidates[0].get("content")
    if not isinstance(content_obj, dict) or not isinstance(content_obj.get("parts"), list):
        return "", "", ()
    thinking_parts, content_parts, tool_calls = [], [], []
    for idx, part in enumerate(content_obj["parts"]):
        if not isinstance(part, dict):
            continue
        if part.get("thought") is True and (t_txt := str(part.get("text") or "")):
            thinking_parts.append(t_txt)
        elif "text" in part and (txt := str(part.get("text") or "")):
            content_parts.append(txt)
        if isinstance(part.get("functionCall"), dict):
            fc = part["functionCall"]
            tc_entry: dict[str, Any] = {
                "id": str(fc.get("id") or f"gemini_call_{idx + 1}"),
                "name": str(fc.get("name") or ""),
                "arguments": fc.get("args") if isinstance(fc.get("args"), dict) else {},
            }
            raw_sig = part.get("thoughtSignature") or part.get("thought_signature")
            if isinstance(raw_sig, str) and raw_sig.strip():
                tc_entry["provider_metadata"] = {"thought_signature": raw_sig}
            tool_calls.append(tc_entry)
    explicit_thinking = "\n\n".join(t.strip() for t in thinking_parts if t.strip())
    clean, think = separate_think_tags("".join(content_parts), explicit_thinking)
    return clean, think, tuple(tool_calls)


def extract_gemini_stream_chunk_deltas(chunk: dict[str, Any]) -> tuple[str, str]:
    """Return `(content_delta, reasoning_delta)` from a Gemini SSE `candidates` chunk."""
    candidates = chunk.get("candidates")
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        return "", ""
    content_obj = candidates[0].get("content")
    if not isinstance(content_obj, dict) or not isinstance(content_obj.get("parts"), list):
        return "", ""
    c_deltas: list[str] = []
    r_deltas: list[str] = []
    for part in content_obj["parts"]:
        if isinstance(part, dict) and (txt := str(part.get("text") or "")):
            (r_deltas if part.get("thought") is True else c_deltas).append(txt)
    return "".join(c_deltas), "".join(r_deltas)


def build_anthropic_native_request_body(
    model_name: str,
    messages: list[dict[str, Any]],
    *,
    stream: bool,
    tools: list[dict[str, Any]] | None = None,
    tool_choice: str | dict[str, Any] | None = None,
    temperature: float | None = None,
    top_p: float | None = None,
    max_output_tokens: int | None = None,
    stop_sequences: Sequence[str] = (),
) -> dict[str, Any]:
    """Build Anthropic `/v1/messages` JSON request body."""
    from orcia_core.orchestration.llm_tool_dialects import format_messages_for_dialect

    sys_blocks = [str(m.get("content") or "") for m in messages if m.get("role") == "system"]
    conv_msgs = format_messages_for_dialect(messages, dialect="anthropic_messages")
    max_tok = (
        int(max_output_tokens) if max_output_tokens is not None and max_output_tokens > 0 else 4096
    )
    body: dict[str, Any] = {
        "model": model_name,
        "max_tokens": max_tok,
        "messages": conv_msgs or [{"role": "user", "content": "Hello"}],
        "stream": stream,
    }
    if temperature is not None:
        body["temperature"] = float(temperature)
    if top_p is not None:
        body["top_p"] = float(top_p)
    stops = [s for s in stop_sequences if s]
    if stops:
        body["stop_sequences"] = stops
    if sys_blocks:
        body["system"] = "\n\n".join(sys_blocks)
    if tools:
        body["tools"] = [
            {
                "name": t.get("function", {}).get("name", "tool"),
                "description": t.get("function", {}).get("description", ""),
                "input_schema": t.get("function", {}).get("parameters", {"type": "object"}),
            }
            for t in tools
            if isinstance(t, dict)
        ]
        if tool_choice is not None:
            if isinstance(tool_choice, dict):
                body["tool_choice"] = tool_choice
            elif tool_choice == "required":
                body["tool_choice"] = {"type": "any"}
            elif tool_choice == "auto":
                body["tool_choice"] = {"type": "auto"}
    return body
