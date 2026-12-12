---
title: 'Story 11: Google Gemini conversational optimization, multi-turn thoughtSignature preservation, and stateless sovereignty'
type: feature
ticket: '11'
created: '2026-12-12'
status: built
baseline_revision: 'bb57c097a37fc7c4c5d49e71f5b5d7c02ebe8bbc' # pragma: allowlist secret
route: full
risk: medium
review: standard
invariants: [AD-10, AD-17, AD-19, AD-21, DEC-SEC-01, R-CORE-11, R-CORE-12]
context:
  - docs/architecture/ARCHITECTURE-SPINE.md
  - docs/product/capabilities-index.md
  - docs/implementation-artifacts/bmad/deferred-work.md
  - docs/implementation-artifacts/bmad/backlog/story-11-gemini-chat-optimization-and-sovereignty.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `CAP-075`, `CAP-076`, `CAP-190`, `CAP-200`, `CAP-260`, `AD-10`, `AD-17`, `AD-19`, `AD-21`, `DEC-SEC-01`, `R-CORE-11`, `R-CORE-12`

**Problem:** Multi-turn Gemini tool loops fail or lose reasoning state because `thoughtSignature` is dropped; `/v1beta/interactions` omits `"store": False`; `reasoning_effort` neither configures Gemini `thinkingConfig` nor scales the `30s` idle timeout; volatile per-turn prompt blocks precede static rules breaking implicit context caching; `cachedContentTokenCount` and `thoughtsTokenCount` are collapsed/discarded; raw JSON Schema keywords, `tool_choice`, and `functionResponse.id` are unhandled on Gemini Native; and `8192` default input trimming plus missing generation params (`temperature`, `top_p`, `max_output_tokens`, `stop_sequences`) constrain large-context Gemini turns.

**Approach:**
1. Extend `LlmStreamingPort` (`ReasoningEffort`, `reasoning_effort`, `temperature`, `top_p`, `max_output_tokens`, `stop_sequences`, plus optional `cached_input_tokens` and `reasoning_tokens` on `Usage`/`Finish`/`LlmStreamDelta`/`LlmChatTurnOutcome`) provider-agnostically (`AD-10`).
2. Extract `packages/orcia-core/src/orcia_core/orchestration/_llm_gemini_helpers.py` (`<= 160 L`) to hold `sanitize_gemini_tool_schema()`, `build_gemini_generation_config()`, and `build_gemini_tool_config()`, keeping `llm_gemini_dialect.py <= 280 L` (`R-CORE-11`).
3. Preserve `thoughtSignature` via opaque `provider_metadata` across `parse_gemini_native_response()`, `process_gemini_candidate_chunk()`, `ToolCallAccumulator`, and `build_gemini_native_request_body()`; emit `functionResponse.id`; enforce `"store": False` on `/v1beta/interactions` (`DEC-SEC-01`).
4. Plumb `effort` and `reasoning_effort` from API routers/tool loops, scale deep idle timeout (`120.0s`), reorder `format_conversational_system_instructions()` for implicit prefix caching, parse `UsageTokenBreakdown`, decouple Gemini default `8192` input budget (`128_000`), and add atomic `bound_tool_loop_messages()`.

**Pre-Edit Governance (`R-CORE-11`):** Author §1–§2 Tech Lead Report at `docs/implementation-artifacts/tech-lead-reports/<YYYY-MM-DD>-story-11-gemini-chat-optimization-and-sovereignty-tech-lead-report.md` before modifying any source or test file; complete §3 via `agent_check.py close-story`.

## Boundaries & Constraints

**Always:**
- Preserve `AD-10` provider agnosticism (`provider_metadata` stripped by OpenAI/Anthropic formatters), `AD-19` zero external AI SDKs (`lint-imports` = `0`), `AD-21` DNS-pinned SSRF guard, and `DEC-SEC-01` `"store": False`.
- Keep every modified or created file `<= 400 L` (`R-CORE-11`) and use `.venv/bin/*` (`R-CORE-01`) with sequential commands (`R-CORE-12`, zero `&&` chains).
- Keep `extract_usage_tokens_from_payload() -> tuple[int, int] | None` and `build_gemini_native_request_body(msgs)` default `{"thinkingConfig": {"includeThoughts": True}}` backward compatible.

**Never:**
- Never add DB migrations, OpenAPI/frontend edits, explicit `/v1beta/cachedContents` calls, or `google-genai` SDK imports.
- Never strip user property names inside `"properties"` during schema sanitization, or leak `reasoning_effort` blindly to non-reasoning OpenAI/Ollama endpoints.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| AC-01 | `thoughtSignature` roundtrip | Gemini JSON/SSE `functionCall` with/without `thoughtSignature` | `provider_metadata: {"thought_signature": ...}` captured & replayed as `thoughtSignature`; absent if missing; ignored by OpenAI/Anthropic | Missing signature omitted cleanly |
| AC-02 | Interactions sovereignty | `build_gemini_interactions_{request,probe}_body()` | `"store": False` always set at root for `model`/`agent`, `stream=True`/`False` | N/A (invariant) |
| AC-03 | `thinkingConfig` mapping | `reasoning_effort` in `fast`/`balanced`/`deep`/`None` on Gemini `2.5` vs `3+`/`4+` | `2.5` -> `thinkingBudget` (`1024`/`8192`/`24576`); `3+`/`4+`/default -> `thinkingLevel` (`LOW`/`MEDIUM`/`HIGH`); `None` unchanged | Unknown effort normalized safely |
| AC-04 | Deep idle timeout | `reasoning_effort="deep"` or `SPEED_3_DEEP_AUDIT` vs explicit override | `120.0s` default (`ORCIA_LLM_STREAM_DEEP_IDLE_TIMEOUT_S`); `30.0s` otherwise; explicit wins | Invalid env falls back to default |
| AC-05 | Prefix caching order | Changing `ontology_block`/`evidence_block`/`has_evidence` across turns | Static prefix through `language_rule` byte-identical; volatile tail last; 0 raw markers | Empty volatile blocks omitted |
| AC-06 | Usage breakdown | Gemini `usageMetadata` w/ `cachedContentTokenCount` & `thoughtsTokenCount` | `cached_input_tokens` & `reasoning_tokens` on `Usage`/`Finish`/`LlmStreamDelta`/`LlmChatTurnOutcome`; legacy tuple intact | Missing fields stay `None` |
| AC-07 | Schema/toolConfig/id | Tools w/ `$schema`/`$defs`/`additionalProperties`/`default`/`const`/nullable + `tool_choice` + `tool_call_id` | Unsupported keywords stripped (`properties` keys preserved); `toolConfig.functionCallingConfig`; `functionResponse.id` | Empty `tool_call_id` omits `id` |
| AC-08 | Gen params & budget | `temperature`/`top_p`/`max_output_tokens`/`stop_sequences`; Gemini `max_tokens_budget=8192`; multi-round `working_msgs` | Mapped across Gemini/OpenAI/Anthropic; Gemini default unlocked to `128_000`; `bound_tool_loop_messages` keeps atomic tool groups | Explicit `<8192`/`>128_000` honored |

</frozen-after-approval>

## File Line-Count Audit & 400 L Split Strategy

| Target File | Current L | Est. L | Strategy (`<= 400 L`) |
|---|---:|---:|---|
| `packages/orcia-core/src/orcia_core/ports/llm_streaming_port.py` | 289 | ~320 | Extend dataclasses & event converters in place |
| `packages/orcia-core/src/orcia_core/orchestration/_llm_tool_dialects_gemini.py` | 51 | ~72 | Capture `thoughtSignature` in place |
| `packages/orcia-core/src/orcia_core/orchestration/llm_tool_dialects.py` | 281 | ~292 | Preserve `provider_metadata` in `finalize_tool_calls()` |
| `packages/orcia-core/src/orcia_core/orchestration/_llm_gemini_helpers.py` *(new)* | 0 | ~150 | **Split** schema sanitizer, `generationConfig`, `toolConfig` |
| `packages/orcia-core/src/orcia_core/orchestration/llm_gemini_dialect.py` | 248 | ~275 | Delegate to `_llm_gemini_helpers.py`; replay `thoughtSignature` & `id` |
| `packages/orcia-core/src/orcia_core/orchestration/llm_gemini_interactions.py` | 196 | ~210 | Add `"store": False` & call `sanitize_gemini_tool_schema` |
| `packages/orcia-core/src/orcia_core/orchestration/llm_provider_parsing.py` | 208 | ~255 | Forward `model_name`, `reasoning_effort`, `tool_choice`, gen params |
| `packages/orcia-core/src/orcia_core/orchestration/_llm_streaming_http_helpers.py` | 210 | ~245 | Pass new request fields & `UsageTokenBreakdown` |
| `packages/orcia-core/src/orcia_core/orchestration/llm_streaming_base_httpx.py` | 262 | ~285 | Pass `reasoning_effort` to timeout & track cached/reasoning tokens |
| `packages/orcia-core/src/orcia_core/orchestration/llm_streaming_sse_utils.py` | 201 | ~225 | Scale `resolve_inter_chunk_timeout_s` & propagate SSE usage fields |
| `packages/orcia-core/src/orcia_core/orchestration/llm_usage_telemetry.py` | 158 | ~215 | Add `UsageTokenBreakdown` & `extract_usage_breakdown_from_payload` |
| `packages/orcia-core/src/orcia_core/orchestration/_assistant_conversational_prompt.py` | 162 | ~170 | Reorder prefix vs volatile tail |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_context_budget.py` | 101 | ~180 | Add `resolve_effective_input_context_budget` & `bound_tool_loop_messages` |
| `apps/api/src/orcia_api/routers/_assistant_turn_producer_tool_loop.py` | 291 | ~320 | Plumb `reasoning_effort` & call `bound_tool_loop_messages` |
| `apps/api/src/orcia_api/routers/_assistant_tool_loop_rounds.py` | 216 | ~225 | Plumb `reasoning_effort` on sync followup |
| `apps/api/src/orcia_api/routers/_assistant_llm_stream_bridge.py` | 139 | ~147 | Use `resolve_effective_input_context_budget` |
| `apps/api/src/orcia_api/routers/assistant_turns.py` | 297 | ~305 | Use `resolve_effective_input_context_budget` |
| `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` | 256 | ~270 | Plumb `reasoning_effort` & `resolve_effective_input_context_budget` |

## Code Map & Sequential Implementation Steps

### Step 0 — Pre-Edit Governance (`R-CORE-11`)
- Create `docs/implementation-artifacts/tech-lead-reports/<YYYY-MM-DD>-story-11-gemini-chat-optimization-and-sovereignty-tech-lead-report.md` (§1–§2 only) before editing code.

### Step 1 — Provider-Agnostic Port Extensions (`AD-10`)
- **`packages/orcia-core/src/orcia_core/ports/llm_streaming_port.py`** (`L19-L289`):
  - Add `ReasoningEffort = Literal["fast", "balanced", "deep"]` and export in `__all__`.
  - Extend `LlmStreamRequest` (`L36-L46`) with optional defaults: `reasoning_effort: ReasoningEffort | None = None`, `temperature: float | None = None`, `top_p: float | None = None`, `max_output_tokens: int | None = None`, `stop_sequences: tuple[str, ...] = ()`.
  - Add `cached_input_tokens: int | None = None` and `reasoning_tokens: int | None = None` to `Usage` (`L77-L83`), `Finish` (`L86-L97`), `LlmStreamDelta` (`L114-L136`), and `LlmChatTurnOutcome` (`L139-L150`).
  - Forward both fields in `delta_to_typed_event()` (`L152-L191`) and `typed_event_to_delta()` (`L194-L242`).

### Step 2 — P0 `thoughtSignature` Capture/Replay & P0 `"store": False`
- **`packages/orcia-core/src/orcia_core/orchestration/_llm_tool_dialects_gemini.py`** (`L25-L48`):
  - Capture `sig = part.get("thoughtSignature") or part.get("thought_signature")`; when non-empty string, store `"provider_metadata": {"thought_signature": sig}` on `slots[slot_idx]`.
- **`packages/orcia-core/src/orcia_core/orchestration/llm_tool_dialects.py`** (`L260-L273`):
  - In `ToolCallAccumulator.finalize_tool_calls()`, attach `"provider_metadata": dict(pm)` only when `slot.get("provider_metadata")` is non-empty (leaving OpenAI/Anthropic formatters untouched so `provider_metadata` never leaks).
- **`packages/orcia-core/src/orcia_core/orchestration/llm_gemini_dialect.py`** (`L94-L133`, `L180-L188`):
  - In `parse_gemini_native_response()`, capture `part.get("thoughtSignature") or part.get("thought_signature")` into `provider_metadata: {"thought_signature": sig}` when present.
  - In `build_gemini_native_request_body()`, build each `model` part as `{"functionCall": ...}`; if `tc.get("provider_metadata")` contains a non-empty `thought_signature` (or direct `tc.get("thought_signature")`), include `"thoughtSignature": sig` on that part dict.
  - For `role == "tool"`, emit `"id": tc_id` inside `functionResponse` when `tc_id` is non-empty (omit `"id"` when empty). Update `tests/unit/test_gemini_native_streaming_tool_loop.py:110-114` to assert `"id": "gemini_call_1"`.
- **`packages/orcia-core/src/orcia_core/orchestration/llm_gemini_interactions.py`** (`L26-L83`):
  - Always set `"store": False` in both `build_gemini_interactions_probe_body()` and `build_gemini_interactions_request_body()`.

### Step 3 — Gemini Helpers Split, `thinkingConfig`, `toolConfig`, Schema Sanitization & Gen Params
- **New `packages/orcia-core/src/orcia_core/orchestration/_llm_gemini_helpers.py`**:
  - `sanitize_gemini_tool_schema(schema: Any) -> dict[str, Any]`: recursively strip unsupported JSON Schema Draft 2020-12 keys (`$schema`, `$id`, `$defs`, `definitions`, `$comment`, `additionalProperties`, `default`, `examples`, `title`, `exclusiveMinimum`, `exclusiveMaximum`, `propertyNames`, `patternProperties`, `$anchor`, `$dynamicRef`), convert `const` -> `enum: [const]`, unwrap nullable `type: [T, "null"]` or `anyOf`/`oneOf` with `null` into `nullable: True`, and recurse into `properties` children **without** ever stripping user property names like `"default"` or `"title"` inside `"properties"`.
  - `normalize_reasoning_effort(effort: str | None, *, speed_mode: str | None = None) -> ReasoningEffort | None`: normalize `"fast" | "balanced" | "deep"` (and fallback from `speed_mode` when `effort` is empty).
  - `build_gemini_thinking_config(*, model_name: str, include_thoughts: bool, reasoning_effort: ReasoningEffort | None) -> dict[str, Any] | None`: when `reasoning_effort is None`, preserve `{"includeThoughts": True}` if `include_thoughts` else `None` (keeps `test_gemini_argon_provider_adapter.py:149` green); when `reasoning_effort` is set, map Gemini `2.5` (`"2.5"` in `model_name.lower()`) to `thinkingBudget` (`1024`/`8192`/`24576`) and Gemini 3+/4+/default to `thinkingLevel` (`"LOW"`/`"MEDIUM"`/`"HIGH"`), keeping `includeThoughts: True` when enabled.
  - `build_gemini_generation_config(...) -> dict[str, Any] | None`: merge `thinkingConfig` with optional `temperature`, `topP`, `maxOutputTokens`, `stopSequences`.
  - `build_gemini_tool_config(tool_choice: str | dict[str, Any] | None) -> dict[str, Any] | None`: map `"auto"` -> `{"mode": "AUTO"}`, `"required"`/`"any"` -> `{"mode": "ANY"}`, `"none"` -> `{"mode": "NONE"}`, dict `{"name": ...}` or `{"function": {"name": ...}}` -> `{"mode": "ANY", "allowedFunctionNames": [name]}` inside `{"functionCallingConfig": ...}`.
- **`packages/orcia-core/src/orcia_core/orchestration/llm_gemini_dialect.py`** (`L75-L160`) & **`llm_gemini_interactions.py`** (`L71-L82`):
  - Accept optional `model_name: str = ""`, `reasoning_effort`, `tool_choice`, `temperature`, `top_p`, `max_output_tokens`, `stop_sequences` in `build_gemini_native_request_body()`.
  - Apply `sanitize_gemini_tool_schema()` to `functionDeclarations` in both `llm_gemini_dialect.py` and `llm_gemini_interactions.py`; attach `toolConfig` when `tools` and `tool_choice` are present.
- **`packages/orcia-core/src/orcia_core/orchestration/llm_provider_parsing.py`** (`L56-L92`):
  - Forward `reasoning_effort`, `temperature`, `top_p`, `max_output_tokens`, `stop_sequences`, `tool_choice`, and `ep.model_name` into `build_gemini_native_request_body()`, Anthropic (`temperature`, `top_p`, `max_tokens`, `stop_sequences`), and OpenAI-compatible (`temperature`, `top_p`, `max_tokens`, `stop`). Note: update `docs/implementation-artifacts/bmad/deferred-work.md:13-15` at closure only if appropriate or mark resolved in TLR.

### Step 4 — Scaled Deep Timeout & Telemetry Breakdown
- **`packages/orcia-core/src/orcia_core/orchestration/llm_streaming_sse_utils.py`** (`L27-L35`, `L109-L138`):
  - Update `resolve_inter_chunk_timeout_s(explicit: float | None = None, *, reasoning_effort: str | None = None) -> float`: explicit `> 0` wins; else if `reasoning_effort == "deep"`, read `ORCIA_LLM_STREAM_DEEP_IDLE_TIMEOUT_S` (default `120.0`, min `0.02`); else existing `ORCIA_LLM_STREAM_IDLE_TIMEOUT_S` (default `30.0`).
  - Include `cached_input_tokens` and `reasoning_tokens` in `delta_to_sse_dict()` for `"usage"` and `"turn_completed"` events only when `is not None`.
- **`packages/orcia-core/src/orcia_core/orchestration/llm_usage_telemetry.py`** (`L16-L62`):
  - Add frozen dataclass `UsageTokenBreakdown(input_tokens, output_tokens, cached_input_tokens: int | None = None, reasoning_tokens: int | None = None)` and `extract_usage_breakdown_from_payload(payload) -> UsageTokenBreakdown | None` parsing Gemini `usageMetadata.{promptTokenCount, candidatesTokenCount, thoughtsTokenCount, cachedContentTokenCount}`, OpenAI `prompt_tokens_details.cached_tokens` / `completion_tokens_details.reasoning_tokens`, and Anthropic `cache_read_input_tokens`.
  - Keep `extract_usage_tokens_from_payload(payload)` returning `(bd.input_tokens, bd.output_tokens)` so all existing callers and FinOps tests remain 100% unchanged.
- **`packages/orcia-core/src/orcia_core/orchestration/_llm_streaming_http_helpers.py`** & **`llm_streaming_base_httpx.py`**:
  - Forward `reasoning_effort`, `temperature`, `top_p`, `max_output_tokens`, `stop_sequences` in `build_effective_request_parts()`; pass `reasoning_effort=request.reasoning_effort` to `resolve_inter_chunk_timeout_s()` (`L118-L120`); track and emit `cached_input_tokens` / `reasoning_tokens` via `extract_usage_breakdown_from_payload()` in streaming and non-streaming outcomes.

### Step 5 — Implicit Context Caching Prompt Order & Context Budget Decoupling
- **`packages/orcia-core/src/orcia_core/orchestration/_assistant_conversational_prompt.py`** (`L153-L162`):
  - Place static/session-stable blocks first: `{layers_block}{custom_block}\n\n{cloc.runtime_heading}:\n{active_hat_tpl}\n- {tier_guidance}\n- {effort_guidance}\n{bundle.markdown_rule}\n{bundle.language_rule}`, followed at the tail by volatile per-turn blocks: `\n{evidence_rule}{ontology_block}{evidence_block}`.
- **`packages/orcia-core/src/orcia_core/orchestration/assistant_context_budget.py`** (`L12-L101`):
  - Add `resolve_effective_input_context_budget(endpoint: LlmEndpointConfig | None) -> int`: if `endpoint is not None` and Gemini Native (`is_google_gemini_native_provider(endpoint.endpoint_uri, endpoint.provider)` or `endpoint.protocol_mode == "gemini_native"`) and `endpoint.max_tokens_budget == 8192`, return `int(os.environ.get("ORCIA_GEMINI_INPUT_CONTEXT_BUDGET", "128000"))` (clamped `>= 8192`); otherwise return `endpoint.max_tokens_budget` (or `8192` if `None`).
  - Add `bound_tool_loop_messages(messages: Sequence[dict[str, Any]], *, max_tokens_budget: int, reserve_output_tokens: int | None = None) -> list[dict[str, Any]]`: preserve leading `system` messages + initial `user` anchor + newest atomic conversation groups (never splitting an `assistant(tool_calls)` message from its consecutive `role == "tool"` messages) within `max_tokens_budget`.
- **Router & Producer Plumbing (`apps/api/src/orcia_api/routers/`)**:
  - `_assistant_llm_stream_bridge.py` (`L88`), `assistant_turns.py` (`L174`), `assistant_llm_bridge.py` (`L158`): replace `ep.max_tokens_budget if ep is not None else 8192` with `resolve_effective_input_context_budget(ep)`.
  - `_assistant_turn_producer_tool_loop.py` (`L115-L158`): compute `effort_eff = normalize_reasoning_effort(record.effort, speed_mode=record.speed_mode)`, bound `working_msgs` via `bound_tool_loop_messages(working_msgs, max_tokens_budget=resolve_effective_input_context_budget(stream_ep))` before building `LlmStreamRequest`, and pass `reasoning_effort=effort_eff`.
  - `assistant_llm_bridge.py` (`L170-L177`) & `_assistant_tool_loop_rounds.py` (`L203-L205`): pass normalized `reasoning_effort` into `LlmStreamRequest`.

### Step 6 — `$0` Unit & Regression Tests (`httpx.MockTransport`)
- **`tests/unit/test_gemini_native_streaming_tool_loop.py`** (`132 L` -> `<= 350 L`):
  - `AC-01`: non-streaming & SSE streaming `thoughtSignature` / `thought_signature` capture into `provider_metadata`, multi-turn `build_gemini_native_request_body()` replay, absence when missing, and zero leak into OpenAI/Anthropic dialects.
  - `AC-07`: JSON Schema sanitization (`$schema`, `$defs`, `additionalProperties`, `default`, `const`, nullable `type`/`anyOf`, preserving user `"default"`/`"title"` keys under `"properties"`), `toolConfig.functionCallingConfig` (`auto`/`required`/`none`/named dict), and `functionResponse.id` (update `L110-114`).
- **`tests/unit/test_gemini_interactions_coverage_edges.py`** (`244 L` -> `<= 300 L`):
  - `AC-02`: assert `"store": False` on `build_gemini_interactions_request_body()` and `build_gemini_interactions_probe_body()` (`model`/`agent`, `stream` T/F) + `httpx.MockTransport` interactions fallback test.
  - `AC-07`: assert sanitized tool parameters inside `function_declarations`.
- **New `tests/unit/test_gemini_thinking_caching_and_generation_config.py`** (`<= 350 L`, subdomain-split per `R-CORE-11`):
  - `AC-03`: `reasoning_effort` (`fast`/`balanced`/`deep`/`None`) mapping to `thinkingLevel` vs `thinkingBudget` (Gemini 2.5 vs 3+/4+), plus router/tool-loop plumbing (`_assistant_turn_producer_tool_loop.py`).
  - `AC-04`: `resolve_inter_chunk_timeout_s()` `120.0s` deep default vs `30.0s` standard vs explicit override + `HttpxMultiProviderLlmStreamingAdapter` `httpx.MockTransport` verification (including `AD-21` SSRF preservation).
  - `AC-06`: `extract_usage_breakdown_from_payload()` & `httpx.MockTransport` SSE + non-stream roundtrips verifying `cached_input_tokens` and `reasoning_tokens` on `Usage`, `Finish`, `LlmStreamDelta`, and `LlmChatTurnOutcome` while keeping `(input_tokens, output_tokens)` tuple compatibility.
  - `AC-08`: generation parameters (`temperature`, `top_p`, `max_output_tokens`, `stop_sequences`) across Gemini Native, OpenAI-compatible, and Anthropic (`AD-10`).
- **`tests/unit/test_story_30_2_assistant_conversational_prompt.py`** (`205 L` -> `<= 250 L`):
  - `AC-05`: assert static prefix up through `language_rule` is byte-identical across turns with changing `ontology_concepts_summary` / `federated_evidence_summary` / `has_evidence` in both `fr` and `en`.
- **`tests/unit/test_story_26_5_real_context_and_budget.py`** (`258 L` -> `<= 340 L`):
  - `AC-08`: assert `resolve_effective_input_context_budget()` returns `128_000` for default Gemini endpoints, honors explicit overrides (`4096`, `262144`), preserves `8192` for non-Gemini endpoints, and `bound_tool_loop_messages()` never splits `assistant(tool_calls)` from `tool` responses or drops `provider_metadata`.

## Verification

### AD-17 Test Delta

| Layer | Action | Target Files / Scope | Rationale / Invariant |
|---|---|---|---|
| L1a | Extend | `test_gemini_native_streaming_tool_loop.py`, `test_gemini_interactions_coverage_edges.py`, `test_gemini_thinking_caching_and_generation_config.py`, `test_story_30_2_assistant_conversational_prompt.py`, `test_story_26_5_real_context_and_budget.py` | Verifies `AC-01`..`AC-08` via `$0` `httpx.MockTransport` |
| L1b | N/A | None | Zero OpenAPI schema or frontend contract changes |
| L2 | N/A | None | Zero PG18, Redis, or SeaweedFS schema/integration changes |
| L3 | N/A | None | Zero DBOS/Dramatiq worker workflow changes |
| L4 | N/A | None | Zero live-LLM cassette or evaluation harness edits |
| Security | Extend | `test_gemini_interactions_coverage_edges.py`, `test_gemini_thinking_caching_and_generation_config.py` | `DEC-SEC-01` `"store": False` & `AD-21` DNS-pinned SSRF guard verified in L1a |
| L5 | N/A | None | Zero UI changes |

### Step 7 — Sequential Step 4 Verification & Story Closure (`R-CORE-12`, zero `&&` chains)

1. `.venv/bin/pytest tests/unit/test_gemini_native_streaming_tool_loop.py tests/unit/test_gemini_interactions_coverage_edges.py tests/unit/test_gemini_thinking_caching_and_generation_config.py tests/unit/test_gemini_argon_provider_adapter.py tests/unit/test_gemini_interactions_and_fallback_model.py tests/unit/test_story_20_4_profile_streaks_and_assistant_usage.py tests/unit/test_story_26_3_turn_reliability_and_async_loop.py tests/unit/test_story_26_5_real_context_and_budget.py tests/unit/test_story_26_6a_tool_dialects_and_budgets.py tests/unit/test_story_30_2_assistant_conversational_prompt.py --no-cov -q`
2. `.venv/bin/ruff check packages/orcia-core/src/orcia_core apps/api/src/orcia_api tests/unit`
3. `.venv/bin/ruff format --check packages/orcia-core/src/orcia_core apps/api/src/orcia_api tests/unit`
4. `.venv/bin/mypy --strict packages/orcia-core/src/orcia_core/ports/llm_streaming_port.py packages/orcia-core/src/orcia_core/orchestration/_llm_gemini_helpers.py packages/orcia-core/src/orcia_core/orchestration/llm_gemini_dialect.py packages/orcia-core/src/orcia_core/orchestration/llm_gemini_interactions.py packages/orcia-core/src/orcia_core/orchestration/llm_provider_parsing.py packages/orcia-core/src/orcia_core/orchestration/llm_streaming_base_httpx.py packages/orcia-core/src/orcia_core/orchestration/_llm_streaming_http_helpers.py packages/orcia-core/src/orcia_core/orchestration/llm_streaming_sse_utils.py packages/orcia-core/src/orcia_core/orchestration/llm_tool_dialects.py packages/orcia-core/src/orcia_core/orchestration/_llm_tool_dialects_gemini.py packages/orcia-core/src/orcia_core/orchestration/llm_usage_telemetry.py packages/orcia-core/src/orcia_core/orchestration/_assistant_conversational_prompt.py packages/orcia-core/src/orcia_core/orchestration/assistant_context_budget.py apps/api/src/orcia_api/routers/_assistant_turn_producer_tool_loop.py apps/api/src/orcia_api/routers/_assistant_tool_loop_rounds.py apps/api/src/orcia_api/routers/_assistant_llm_stream_bridge.py apps/api/src/orcia_api/routers/assistant_turns.py apps/api/src/orcia_api/routers/assistant_llm_bridge.py`
5. `.venv/bin/lint-imports`
6. `.venv/bin/coverage run --parallel-mode -m pytest tests/unit/test_gemini_native_streaming_tool_loop.py tests/unit/test_gemini_interactions_coverage_edges.py tests/unit/test_gemini_thinking_caching_and_generation_config.py tests/unit/test_story_30_2_assistant_conversational_prompt.py tests/unit/test_story_26_5_real_context_and_budget.py --no-cov -q`
7. `.venv/bin/coverage combine`
8. `.venv/bin/coverage xml`
9. `.venv/bin/diff-cover coverage.xml --compare-branch=main --fail-under=80`
10. `.venv/bin/python scripts/agent_check.py static`
11. `.venv/bin/python scripts/agent_check.py impact`
12. `.venv/bin/python scripts/agent_check.py gate`
13. `.venv/bin/python scripts/agent_check.py stage-diff --base-rev bb57c097a37fc7c4c5d49e71f5b5d7c02ebe8bbc`
14. `.venv/bin/python scripts/agent_check.py close-story --story docs/implementation-artifacts/bmad/backlog/story-11-gemini-chat-optimization-and-sovereignty.md --plan docs/implementation-artifacts/bmad/backlog/story-11-gemini-chat-optimization-and-sovereignty-plan.md --base-rev bb57c097a37fc7c4c5d49e71f5b5d7c02ebe8bbc`
