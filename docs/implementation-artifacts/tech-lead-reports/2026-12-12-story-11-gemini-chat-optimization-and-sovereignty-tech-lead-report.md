---
date: 2026-12-12
story: "11"
domain: "Orchestration & Gemini Conversational Optimization (feature)"
summary: "Deliver P0 and P1 Google Gemini conversational optimizations: (1) P0 thoughtSignature capture/replay via opaque provider_metadata across streaming and non-streaming Gemini tool loops; (2) P0 store=Fa…"
status: built
route: dispatch
baseline_commit: "bb57c097a37fc7c4c5d49e71f5b5d7c02ebe8bbc" # pragma: allowlist secret
review_loop_iteration: 0
---

# 11 — Google Gemini conversational optimization, multi-turn thoughtSignature preservation, and stateless sovereignty

- **Date**: 2026-12-12
- **Story / Sprint Key**: `11`
- **Capability(ies)**: `CAP-075`, `CAP-076`, `CAP-190`, `CAP-200`, `CAP-260` — **Checklist:** sync `docs/product/capabilities.yaml` and verify `pnpm site:check`
- **Author / Context**: Deliver P0 and P1 Google Gemini conversational optimizations: (1) P0 thoughtSignature capture/replay via opaque provider_metadata across streaming and non-streaming Gemini tool loops; (2) P0 store=False enforcement on /v1beta/interactions request and probe payloads (DEC-SEC-01); (3) P1 provider-agnostic reasoning_effort (fast/balanced/deep) mapped to Gemini thinkingConfig (thinkingLevel for Gemini 3+/4+, thinkingBudget for Gemini 2.5) and scaled deep-reasoning inter_chunk_timeout_s (120s default); (4) P1 Implicit Context Caching prefix ordering in format_conversational_system_instructions() plus cachedContentTokenCount and thoughtsTokenCount telemetry on Usage/Finish/LlmStreamDelta/LlmChatTurnOutcome; (5) P1 Gemini tool schema sanitization, toolConfig.functionCallingConfig (tool_choice) forwarding, and functionResponse.id emission; (6) P1 provider-agnostic generation parameters (temperature, top_p, max_output_tokens, stop_sequences), large-context Gemini default input budget decoupling (128_000), and invariant-safe bounded working_msgs across tool rounds. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** `CAP-075`, `CAP-076`, `CAP-190`, `CAP-200`, `CAP-260`, `AD-10`, `AD-17`, `AD-19`, `AD-21`, `DEC-SEC-01`, `R-CORE-11`, `R-CORE-12`

**Problem:** Multi-turn Gemini tool loops fail or lose reasoning state because `thoughtSignature` is dropped; `/v1beta/interactions` omits `"store": False`; `reasoning_effort` neither configures Gemini `thinkingConfig` nor scales the `30s` idle timeout; volatile per-turn prompt blocks precede static rules breaking implicit context caching; `cachedContentTokenCount` and `thoughtsTokenCount` are collapsed/discarded; raw JSON Schema keywords, `tool_choice`, and `functionResponse.id` are unhandled on Gemini Native; and `8192` default input trimming plus missing generation params (`temperature`, `top_p`, `max_output_tokens`, `stop_sequences`) constrain large-context Gemini turns.

**Approach:**
1. Extend `LlmStreamingPort` (`ReasoningEffort`, `reasoning_effort`, `temperature`, `top_p`, `max_output_tokens`, `stop_sequences`, plus optional `cached_input_tokens` and `reasoning_tokens` on `Usage`/`Finish`/`LlmStreamDelta`/`LlmChatTurnOutcome`) provider-agnostically (`AD-10`).
2. Extract `packages/orcia-core/src/orcia_core/orchestration/_llm_gemini_helpers.py` (`<= 160 L`) to hold `sanitize_gemini_tool_schema()`, `build_gemini_generation_config()`, and `build_gemini_tool_config()`, keeping `llm_gemini_dialect.py <= 280 L` (`R-CORE-11`).
3. Preserve `thoughtSignature` via opaque `provider_metadata` across `parse_gemini_native_response()`, `process_gemini_candidate_chunk()`, `ToolCallAccumulator`, and `build_gemini_native_request_body()`; emit `functionResponse.id`; enforce `"store": False` on `/v1beta/interactions` (`DEC-SEC-01`).
4. Plumb `effort` and `reasoning_effort` from API routers/tool loops, scale deep idle timeout (`120.0s`), reorder `format_conversational_system_instructions()` for implicit prefix caching, parse `UsageTokenBreakdown`, decouple Gemini default `8192` input budget (`128_000`), and add atomic `bound_tool_loop_messages()`.

**Pre-Edit Governance (`R-CORE-11`):** Author §1–§2 Tech Lead Report at `docs/implementation-artifacts/tech-lead-reports/<YYYY-MM-DD>-story-11-gemini-chat-optimization-and-sovereignty-tech-lead-report.md` before modifying any source or test file; complete §3 via `agent_check.py close-story`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:**
- Preserve `AD-10` provider agnosticism (`provider_metadata` stripped by OpenAI/Anthropic formatters), `AD-19` zero external AI SDKs (`lint-imports` = `0`), `AD-21` DNS-pinned SSRF guard, and `DEC-SEC-01` `"store": False`.
- Keep every modified or created file `<= 400 L` (`R-CORE-11`) and use `.venv/bin/*` (`R-CORE-01`) with sequential commands (`R-CORE-12`, zero `&&` chains).
- Keep `extract_usage_tokens_from_payload() -> tuple[int, int] | None` and `build_gemini_native_request_body(msgs)` default `{"thinkingConfig": {"includeThoughts": True}}` backward compatible.

**Never:**
- Never add DB migrations, OpenAPI/frontend edits, explicit `/v1beta/cachedContents` calls, or `google-genai` SDK imports.
- Never strip user property names inside `"properties"` during schema sanitization, or leak `reasoning_effort` blindly to non-reasoning OpenAI/Ollama endpoints.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Scoped $0 Python L1a unit/regression suites (httpx.MockTransport), ruff check, ruff format --check, mypy --strict, lint-imports, diff-cover >= 80%, and agent_check.py (static, impact, gate, stage-diff, close-story) all exit 0 with all touched files <= 400 L.

### 1.4 I/O, Edge Cases & Design Notes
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
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- _None._

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Target Files / Scope | Rationale / Invariant |
|---|---|---|---|
| L1a | Extend | `test_gemini_native_streaming_tool_loop.py`, `test_gemini_interactions_coverage_edges.py`, `test_gemini_thinking_caching_and_generation_config.py`, `test_story_30_2_assistant_conversational_prompt.py`, `test_story_26_5_real_context_and_budget.py` | Verifies `AC-01`..`AC-08` via `$0` `httpx.MockTransport` |
| L1b | N/A | None | Zero OpenAPI schema or frontend contract changes |
| L2 | N/A | None | Zero PG18, Redis, or SeaweedFS schema/integration changes |
| L3 | N/A | None | Zero DBOS/Dramatiq worker workflow changes |
| L4 | N/A | None | Zero live-LLM cassette or evaluation harness edits |
| Security | Extend | `test_gemini_interactions_coverage_edges.py`, `test_gemini_thinking_caching_and_generation_config.py` | `DEC-SEC-01` `"store": False` & `AD-21` DNS-pinned SSRF guard verified in L1a |
| L5 | N/A | None | Zero UI changes |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.94 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-c…` |
| `lint-tests` | `PASS` | 0 | 9.79 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.64 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catal…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.59 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python -m pytest tests/unit/test_integration_no_man…` |
| `lint-imports` | `PASS` | 0 | 0.61 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python scripts/lint_spine.py --workspace docs/archi…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.96 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.22 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python scripts/generate_test_fixture_index.py --che…` |
| `openapi-check` | `PASS` | 0 | 12.26 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --c…` |
| `coverage-gate` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --x…` |
| `diff-cover` | `PASS` | 0 | 0.55 | `/home/romain/Documents/Projects/ORCIA-gemini-v1/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/D…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `47,727,204` / `20,389,543` |
| Weighted Cost / Pro Share | `7,838,539.20` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `95.3%` / `13.4%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `fee1ff06-f786-4740-b8f7-8e84895be767` |
| Always-On Rule Bytes | `AGENTS.md=3838 B`, `always-on=3849 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 166 | 43,089,728 | 95.6% | 98,734 | 6,411,876.60 | 81.8% |
| `gemini-4-neon-high` | 28 | 4,637,476 | 92.3% | 41,112 | 1,426,662.60 | 18.2% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 31 | 8,649,263 |
| `other_tool` | 11 | 2,759,196 |
| `read_docs` | 2 | 265,598 |
| `read_src` | 38 | 8,243,450 |
| `read_test` | 13 | 2,533,437 |
| `run_test_or_check` | 62 | 16,884,511 |
| `shell_explore` | 21 | 5,575,013 |
| `write_docs` | 2 | 367,394 |
| `write_src` | 10 | 1,477,747 |
| `write_test` | 4 | 971,595 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
