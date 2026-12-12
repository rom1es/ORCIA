---
id: 11
type: story
title: "Google Gemini conversational optimization, multi-turn thoughtSignature preservation, and stateless sovereignty"
parent: backlog
covers: [CAP-075, CAP-076, CAP-190, CAP-200, CAP-260]
invariants: [AD-10, AD-17, AD-19, AD-21, DEC-SEC-01, R-CORE-11, R-CORE-12]
context:
  - docs/architecture/ARCHITECTURE-SPINE.md
  - docs/product/capabilities-index.md
  - docs/implementation-artifacts/bmad/deferred-work.md
after: []
refined: true
hitl: false
risk: medium
---

# Google Gemini conversational optimization, multi-turn thoughtSignature preservation, and stateless sovereignty

## User Value & Problem Statement

As an ORCIA user interacting with `Mon Assistant` backed by Google Gemini Native (`gemini-2.5-*`, `gemini-3.*`, `gemini-4-*`) or `/v1beta/interactions`, I want multi-turn tool loops to succeed without HTTP 400 errors, deep reasoning efforts to avoid premature idle timeouts, static prompt prefixes to benefit from implicit context caching with FinOps cache-hit telemetry, and every Interactions request to enforce stateless sovereignty (`"store": False`).

### Diagnosed Audit Gaps (Verified in Codebase)

1. **P0 — `thoughtSignature` dropped across multi-turn Gemini tool loops:**
   - `parse_gemini_native_response()` (`llm_gemini_dialect.py:180-188`) and `process_gemini_candidate_chunk()` (`_llm_tool_dialects_gemini.py:25-48`) + `ToolCallAccumulator.finalize_tool_calls()` (`llm_tool_dialects.py:260-273`) discard `part.get("thoughtSignature")` / `part.get("thought_signature")`.
   - `build_gemini_native_request_body()` (`llm_gemini_dialect.py:99-111`) replays `{"functionCall": ...}` without `"thoughtSignature"`, causing Gemini 3+/4+ thinking models to reject follow-up tool rounds with HTTP 400 or lose reasoning continuity.
2. **P0 — Missing `"store": False` on `/v1beta/interactions`:**
   - `build_gemini_interactions_probe_body()` (`llm_gemini_interactions.py:26-31`) and `build_gemini_interactions_request_body()` (`llm_gemini_interactions.py:34-83`) omit `"store": False`, violating stateless sovereignty (`DEC-SEC-01`).
3. **P1 — `reasoning_effort` unmapped to `thinkingConfig` & static `30s` idle timeout:**
   - `LlmStreamRequest` (`llm_streaming_port.py:36-46`) has no `reasoning_effort` field; `_assistant_turn_producer_tool_loop.py:153-158` never forwards `AssistantTurnRecord.effort`.
   - `build_gemini_native_request_body()` (`llm_gemini_dialect.py:145-146`) only sets `{"thinkingConfig": {"includeThoughts": True}}` without `thinkingLevel` / `thinkingBudget`.
   - `resolve_inter_chunk_timeout_s()` (`llm_streaming_sse_utils.py:27-34`) defaults to `30.0s` regardless of `effort == "deep"` or `SPEED_3_DEEP_AUDIT`.
4. **P1 — Sub-optimal implicit caching prefix & missing cache/thought breakdown telemetry:**
   - `format_conversational_system_instructions()` (`_assistant_conversational_prompt.py:153-162`) interpolates volatile per-turn `{ontology_block}{evidence_block}` ahead of `{custom_block}` and the static `runtime_heading` rules, breaking prefix cache reuse across turns.
   - `extract_usage_tokens_from_payload()` (`llm_usage_telemetry.py:49-56`) collapses `thoughtsTokenCount` into `output_tokens` and ignores `cachedContentTokenCount`; `Usage`, `Finish`, `LlmStreamDelta`, and `LlmChatTurnOutcome` (`llm_streaming_port.py:76-150`) lack optional `cached_input_tokens` and `reasoning_tokens`.
5. **P1 — Unsanitized Gemini tool schemas, dropped `tool_choice`, and missing `functionResponse.id`:**
   - `build_gemini_native_request_body()` (`llm_gemini_dialect.py:147-158`) and `build_gemini_interactions_request_body()` (`llm_gemini_interactions.py:71-82`) pass raw OpenAPI/JSON Schema keywords (`additionalProperties`, `default`, `$schema`, nullable arrays) directly into `functionDeclarations`.
   - `build_provider_request_body()` (`llm_provider_parsing.py:67-74`) does not forward `tool_choice` to Gemini Native (`toolConfig.functionCallingConfig`).
   - `build_gemini_native_request_body()` (`llm_gemini_dialect.py:114-122`) omits `"id"` in `functionResponse` parts.
6. **P1 — Missing generation parameters, hardcoded `8192` context trimming, and unbounded tool-loop messages:**
   - `LlmStreamRequest` lacks optional `temperature`, `top_p`, `max_output_tokens`, and `stop_sequences` (noted in `docs/implementation-artifacts/bmad/deferred-work.md:13-15`).
   - `_assistant_llm_stream_bridge.py:88`, `assistant_turns.py:174`, `assistant_llm_bridge.py:158`, and `_assistant_llm_tools_and_budget.py:170` apply `ep.max_tokens_budget` (default `8192` from DB/schema) as the input trimming budget, over-trimming history on 1M-context Gemini models.
   - `working_msgs` in `run_streaming_tool_loop()` (`_assistant_turn_producer_tool_loop.py:117-235`) appends tool rounds without bounding against context budget.

## Scope & Explicit Non-Goals

### In Scope

1. **P0 — `thoughtSignature` preservation:** Capture `thoughtSignature` / `thought_signature` in `parse_gemini_native_response()`, `process_gemini_candidate_chunk()`, and `ToolCallAccumulator.finalize_tool_calls()` under an opaque `provider_metadata: dict[str, Any]` field (omitted when absent), and replay `"thoughtSignature"` on `model` parts in `build_gemini_native_request_body()` while ensuring OpenAI/Anthropic dialects ignore it (`AD-10`).
2. **P0 — Enforce `"store": False` on `/v1beta/interactions`:** Always emit `"store": False` in `build_gemini_interactions_request_body()` and `build_gemini_interactions_probe_body()`.
3. **P1 — `reasoning_effort` & deep-reasoning timeout:** Add `ReasoningEffort = Literal["fast", "balanced", "deep"]` and `reasoning_effort: ReasoningEffort | None = None` to `LlmStreamRequest`; plumb `AssistantTurnRecord.effort` (falling back from `speed_mode`) in `_assistant_turn_producer_tool_loop.py`, `assistant_llm_bridge.py`, and `_assistant_tool_loop_rounds.py`; map to Gemini `thinkingConfig` (`thinkingLevel` for Gemini 3+/4+, `thinkingBudget` for Gemini 2.5, keeping `includeThoughts: True`); scale `resolve_inter_chunk_timeout_s()` to `120.0s` (configurable via `ORCIA_LLM_STREAM_DEEP_IDLE_TIMEOUT_S`) for `reasoning_effort == "deep"`.
4. **P1 — Implicit Context Caching prefix & token breakdown telemetry:** Reorder `format_conversational_system_instructions()` so static/session-stable blocks (`layers_block`, `custom_block`, `runtime_heading` rules) precede per-turn volatile blocks (`evidence_rule`, `ontology_block`, `evidence_block`). Add `UsageTokenBreakdown` / `extract_usage_breakdown_from_payload()` in `llm_usage_telemetry.py` and optional `cached_input_tokens: int | None = None` / `reasoning_tokens: int | None = None` on `Usage`, `Finish`, `LlmStreamDelta`, and `LlmChatTurnOutcome` while keeping `extract_usage_tokens_from_payload()` and FinOps ledgers backward compatible.
5. **P1 — Tool schema sanitization, `toolConfig`, and `functionResponse.id`:** Add `sanitize_gemini_tool_schema()` (stripping unsupported JSON Schema Draft 2020-12 keywords without corrupting user property names inside `"properties"`), wire `tool_choice` to Gemini `toolConfig.functionCallingConfig` (`AUTO` / `ANY` / `NONE` + `allowedFunctionNames`), and emit `"id"` on Gemini `functionResponse` when non-empty.
6. **P1 — Generation parameters & context budget decoupling:** Add optional `temperature`, `top_p`, `max_output_tokens`, and `stop_sequences` to `LlmStreamRequest` and map them across Gemini `generationConfig`, OpenAI-compatible, and Anthropic; add `resolve_effective_input_context_budget()` (`128_000` default for Gemini when `ep.max_tokens_budget == 8192`) and `bound_tool_loop_messages()` (preserving `system` prefix, atomic tool-call/result groups, and `provider_metadata`) called each round in `run_streaming_tool_loop()`.

### Explicit Non-Goals (Out of Scope for Story 11)

- Full Image & Audio multimodality (`ContentPart`, SeaweedFS upload endpoint, frontend composer/player, Gemini Live WebSocket) — tracked as a separate Epic.
- Explicit Gemini Context Caching (`POST /v1beta/cachedContents` lifecycle manager).
- Migration to the `google-genai` SDK (stay on `httpx` per `AD-19` / `AD-24`).
- Native `responseSchema` structured outputs (can be a follow-up story if needed).
- Database migrations, OpenAPI/frontend contract changes, or `ai_models_hub` schema edits.

## Acceptance Criteria (Given / When / Then)

- **AC-01 (P0 — `thoughtSignature` preservation across multi-turn Gemini tool loops):**
  - **Given** a Gemini Native response or SSE stream chunk containing a `functionCall` part with `"thoughtSignature": "sig_xyz"` (or `"thought_signature": "sig_xyz"`),
  - **When** `parse_gemini_native_response()` or `ToolCallAccumulator` (`process_gemini_candidate_chunk()` + `finalize_tool_calls()`) parses the tool call,
  - **Then** the resulting tool-call dict preserves `provider_metadata: {"thought_signature": "sig_xyz"}` (and omits `provider_metadata` when no signature is present);
  - **When** `build_gemini_native_request_body()` serializes the subsequent assistant tool-call turn,
  - **Then** the emitted `model` part carries `"thoughtSignature": "sig_xyz"` alongside `"functionCall"`, while `format_messages_for_dialect()` for OpenAI/Anthropic never leaks `provider_metadata`.

- **AC-02 (P0 — Stateless sovereignty `"store": False` on `/v1beta/interactions`):**
  - **Given** any call to `build_gemini_interactions_request_body()` or `build_gemini_interactions_probe_body()` (with `model` or `agent`, `stream=True` or `False`),
  - **When** the JSON payload is built,
  - **Then** `"store": False` is always present at the root of the returned dictionary.

- **AC-03 (P1 — `reasoning_effort` mapping to Gemini `thinkingConfig`):**
  - **Given** `LlmStreamRequest.reasoning_effort` populated from `AssistantTurnRecord.effort` (or `speed_mode` fallback) in `_assistant_turn_producer_tool_loop.py`, `assistant_llm_bridge.py`, and `_assistant_tool_loop_rounds.py`,
  - **When** `build_gemini_native_request_body()` builds the payload for `reasoning_effort` in `("fast", "balanced", "deep")`,
  - **Then** Gemini 3+/4+ (and default unknown Gemini models) receive `thinkingConfig.thinkingLevel` (`"LOW"` / `"MEDIUM"` / `"HIGH"`), Gemini `2.5` models receive `thinkingConfig.thinkingBudget` (`1024` / `8192` / `24576`), `includeThoughts: True` is preserved when enabled, and `reasoning_effort=None` keeps the exact existing `{"thinkingConfig": {"includeThoughts": True}}` output.

- **AC-04 (P1 — Scaled idle timeout for deep reasoning):**
  - **Given** a streaming request with `reasoning_effort == "deep"` (such as `effort == "deep"` or `SPEED_3_DEEP_AUDIT`) and no explicit `request.inter_chunk_timeout_s` or adapter override,
  - **When** `BaseHttpxLlmAdapter.stream_chat_events()` resolves the idle timeout via `resolve_inter_chunk_timeout_s()`,
  - **Then** it uses `120.0s` (or `ORCIA_LLM_STREAM_DEEP_IDLE_TIMEOUT_S`), whereas `fast`/`balanced`/`None` retain the `30.0s` default and explicit overrides always take precedence.

- **AC-05 (P1 — Implicit Context Caching prefix ordering):**
  - **Given** two turns in the same workspace/hat/profile whose `ontology_concepts_summary`, `federated_evidence_summary`, or `has_evidence` change between turns while static layers (`layers_block`, `custom_block`, `runtime_heading` static rules) stay constant,
  - **When** `format_conversational_system_instructions()` assembles the system prompt,
  - **Then** the static/session-stable prefix up through `{bundle.language_rule}` is byte-identical across turns and all volatile per-turn blocks (`evidence_rule`, `ontology_block`, `evidence_block`) appear strictly at the tail with zero raw bracket markers and full FR/EN parity.

- **AC-06 (P1 — `cachedContentTokenCount` & `thoughtsTokenCount` telemetry):**
  - **Given** a Gemini `usageMetadata` payload containing `promptTokenCount`, `candidatesTokenCount`, `thoughtsTokenCount`, and `cachedContentTokenCount`,
  - **When** `extract_usage_breakdown_from_payload()` and `BaseHttpxLlmAdapter` process the payload,
  - **Then** `Usage`, `Finish`, `LlmStreamDelta`, and `LlmChatTurnOutcome` carry `cached_input_tokens` and `reasoning_tokens` (and round-trip cleanly across `delta_to_typed_event`/`typed_event_to_delta`/`delta_to_sse_dict`), while `extract_usage_tokens_from_payload()` and FinOps `input_tokens`/`output_tokens` remain backward compatible.

- **AC-07 (P1 — Tool schema sanitization, `toolConfig`, and `functionResponse.id`):**
  - **Given** OpenAI-format tool definitions containing JSON Schema keywords (`$schema`, `$defs`, `additionalProperties`, `default`, `title`, `const`, nullable `type: ["string", "null"]` or `anyOf` with `null`), a `tool_choice` (`"auto"`, `"required"`, `"none"`, or named tool dict), and a `role="tool"` message with `tool_call_id="gemini_call_1"`,
  - **When** `build_gemini_native_request_body()` (and `build_gemini_interactions_request_body()` for schema sanitization) constructs the Gemini payload,
  - **Then** unsupported JSON Schema keywords are stripped/normalized without altering user property names under `"properties"`, `toolConfig.functionCallingConfig` maps `AUTO`/`ANY`/`NONE` + `allowedFunctionNames`, and `functionResponse` includes `"id": "gemini_call_1"` (omitting `"id"` when `tool_call_id` is empty).

- **AC-08 (P1 — Generation parameters & context budget decoupling):**
  - **Given** optional `temperature`, `top_p`, `max_output_tokens`, `stop_sequences` on `LlmStreamRequest`, a Gemini endpoint with default `max_tokens_budget == 8192`, and multi-round `working_msgs` in `run_streaming_tool_loop()`,
  - **When** provider bodies are built and history/tool rounds are bounded,
  - **Then** generation parameters map cleanly to Gemini `generationConfig`, OpenAI (`max_tokens`/`stop`), and Anthropic (`max_tokens`/`stop_sequences`), `resolve_effective_input_context_budget()` unlocks `128_000` (env-configurable) for default-budget Gemini endpoints while honoring explicit overrides, and `bound_tool_loop_messages()` bounds `working_msgs` without splitting `assistant(tool_calls)` from their `tool` responses or dropping `provider_metadata`.

## Invariants & Boundaries

- **`AD-10`**: `LlmStreamingPort` (`LlmStreamRequest`, `Usage`, `Finish`, `LlmStreamDelta`, `LlmChatTurnOutcome`) stays 100% provider-agnostic; opaque `provider_metadata` and optional telemetry/generation fields map cleanly without leaking Google types into ports or domain logic.
- **`AD-19`**: Zero external AI SDK imports (`google-genai`, `openai`, `anthropic`, `litellm`) in `orcia_core` (`lint-imports` = `0`).
- **`AD-21`**: Preserve DNS-pinned SSRF protection (`prepare_pinned_http_request`) on every HTTPX request.
- **`DEC-SEC-01`**: Enforce `"store": False` on `/v1beta/interactions` request & probe payloads; zero secret/PII leakage.
- **`R-CORE-11`**: Create §1–§2 Tech Lead Report before any code edit; keep every touched/created module `<= 400 L` (extract `_llm_gemini_helpers.py` so `llm_gemini_dialect.py` stays well below 400 L).
- **`AD-17` & `R-CORE-12`**: `$0` CI (`httpx.MockTransport`), `diff-cover >= 80%`, sequential verification commands (zero `&&` chains).

## Verification Matrix

| ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| AC-01 | Gemini native JSON/SSE `functionCall` with/without `thoughtSignature` | `provider_metadata` captured & replayed as `thoughtSignature`; absent in OpenAI/Anthropic | `L1a` (`test_gemini_native_streaming_tool_loop.py`) |
| AC-02 | Interactions request & probe builders (`model`/`agent`, `stream` T/F) | `"store": False` present in every payload | `L1a` (`test_gemini_interactions_coverage_edges.py`) |
| AC-03 | `reasoning_effort` (`fast`/`balanced`/`deep`/`None`) on Gemini 2.5 vs 3+/4+ | `thinkingBudget` vs `thinkingLevel` + `includeThoughts`; `None` unchanged | `L1a` (`test_gemini_thinking_caching_and_generation_config.py`) |
| AC-04 | `reasoning_effort="deep"` / `SPEED_3_DEEP_AUDIT` vs explicit override | `120.0s` default for `deep`; `30.0s` for `fast`/`balanced`; explicit wins | `L1a` (`test_gemini_thinking_caching_and_generation_config.py`) |
| AC-05 | Changing `ontology_block`/`evidence_block` across turns | Static prefix byte-identical; volatile tail after `language_rule`; 0 raw tokens | `L1a` (`test_story_30_2_assistant_conversational_prompt.py`) |
| AC-06 | `usageMetadata` with `cachedContentTokenCount` & `thoughtsTokenCount` | Breakdown populated on `Usage`/`Finish`/`LlmStreamDelta`/`LlmChatTurnOutcome`; legacy tuple intact | `L1a` (`test_gemini_thinking_caching_and_generation_config.py`) |
| AC-07 | Complex JSON Schema tools + `tool_choice` + `tool_call_id` | Sanitized `functionDeclarations`, `toolConfig.functionCallingConfig`, `functionResponse.id` | `L1a` (`test_gemini_native_streaming_tool_loop.py`, `test_gemini_interactions_coverage_edges.py`) |
| AC-08 | Gen params + Gemini default `8192` budget + multi-round `working_msgs` | Gen params mapped across 3 dialects; `128_000` Gemini budget; atomic tool-round trimming | `L1a` (`test_gemini_thinking_caching_and_generation_config.py`, `test_story_26_5_real_context_and_budget.py`) |

## References

- spine — `docs/architecture/ARCHITECTURE-SPINE.md` (`AD-10`, `AD-17`, `AD-19`, `AD-21`, `DEC-SEC-01`)
- capabilities — `docs/product/capabilities-index.md` (`CAP-075`, `CAP-076`, `CAP-190`, `CAP-200`, `CAP-260`)
- deferred — `docs/implementation-artifacts/bmad/deferred-work.md`
- plan — `docs/implementation-artifacts/bmad/backlog/story-11-gemini-chat-optimization-and-sovereignty-plan.md`
