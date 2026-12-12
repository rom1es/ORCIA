---
title: "Technical Root-Cause Analysis: Gemini /v1 Endpoint Discovery & Embeddings 404"
story_id: 7
story_file: docs/implementation-artifacts/bmad/backlog/story-gemini-v1-endpoint-discovery-and-embeddings.md
date: 2026-12-12
covers: [CAP-076, CAP-190]
invariants: [AD-19, AD-21, AD-24]
---

# Technical Root-Cause Analysis: Gemini `/v1` Endpoint Discovery & Embeddings 404

## 1. Exact Constructed URL & Request Trace for Discovery

When an administrator enters `endpoint_uri = "https://generativelanguage.googleapis.com/v1"` in the AI Models Hub modal:

1. **Frontend Protocol Resolution** (`apps/web/src/features/admin/ai-models/useAiModelConfigModalState.ts:126-150` → `apps/web/src/routes/settingsAiModelsPresets.ts:67-102,220-226`):
   - `isGoogleGeminiFamily(modelFamily, "https://generativelanguage.googleapis.com/v1")` returns `true` via `u.includes("generativelanguage.googleapis.com")` (`settingsAiModelsPresets.ts:76`).
   - `detectGoogleGeminiProtocolMode(...)` checks `includes("/openai")` (`settingsAiModelsPresets.ts:83`) and returns `"native"`.
   - `resolveEffectiveLlmProtocolMode(...)` returns **`"gemini_native"`** (`settingsAiModelsPresets.ts:98-102`).
   - `discoverProviderModelsViaApi(...)` calls `POST /api/v1/settings/ai-models/discover` with `endpoint_uri="https://generativelanguage.googleapis.com/v1"` and `protocol_mode="gemini_native"` (`settingsAiModelsPresets.ts:220-226`).

2. **API Router & Discovery Dispatcher** (`apps/api/src/orcia_api/routers/ai_models_hub.py:231-263` → `apps/api/src/orcia_api/routers/_ai_models_helpers.py:236-254` → `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery.py:21-42`):
   - `cleaned_uri` is normalized to `"https://generativelanguage.googleapis.com/v1"`.
   - `if protocol_mode == "gemini_native":` dispatches to `discover_gemini_native(...)` (`ai_models_discovery.py:35-42`).

3. **URL & Header Construction in `discover_gemini_native()`** (`packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py:30-54`):
   - Line 39 executes:
     ```python
     models_url = f"{base_url}/models" if "/v1beta" in base_url else f"{base_url}/v1beta/models"
     ```
   - Because `"/v1beta" in "https://generativelanguage.googleapis.com/v1"` evaluates to `False`, the `else` branch triggers.
   - **Detected dialect:** `gemini_native`
   - **Final constructed URL:** `GET https://generativelanguage.googleapis.com/v1/v1beta/models`
   - **Headers sent:** `Accept: application/json`, `x-goog-api-key: <api_key>` (plus `Host: generativelanguage.googleapis.com` via `prepare_pinned_http_request`) (`ai_models_discovery_dialects.py:40-54`).
   - **Observed failure:** Google responds `HTTP 404`, raising `ModelDiscoveryEndpointNotFoundError` (`ERR_MODEL_DISCOVERY_NOT_SUPPORTED`) at `ai_models_discovery_dialects.py:76-77`, which renders `"Le point de terminaison ne supporte pas l'API standard de découverte des modèles ou a renvoyé une erreur 404."` (`packages/orcia-core/src/orcia_core/orchestration/_ai_models_error_catalog.py:49-54`).

---

## 2. Root Cause of the 404

- **Primary Root Cause:** `discover_gemini_native()` (`packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py:39`) checks only `if "/v1beta" in base_url` instead of inspecting `urlparse(base_url).path` for an existing version or `/models` path segment. Passing `/v1` appends `/v1beta/models` onto `/v1`, yielding `/v1/v1beta/models`.
- **Secondary Direct-API Gap:** `discover_models_from_provider()` (`packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery.py:35-58`) dispatches strictly on `protocol_mode == "gemini_native"` without calling `is_gemini_native_provider(cleaned_uri, provider_slug)` (unlike `normalize_chat_completions_url` and `_test_chat_connection`). Direct callers omitting `protocol_mode` default to `"openai_compatible"`, hitting `/v1/models` with `Authorization: Bearer <key>` instead of `x-goog-api-key`.

---

## 3. Full `/v1` Compatibility Matrix

| Subsystem | Behavior for `https://generativelanguage.googleapis.com/v1` | Status & Exact References |
| --- | --- | --- |
| **Non-streaming & Streaming Chat** (`:generateContent`, `:streamGenerateContent?alt=sse`) | `normalize_chat_completions_url()` → `build_gemini_native_chat_url()` (`ai_models_urls.py:102-111`) and `build_gemini_native_url()` (`llm_gemini_dialect.py:57-64`) use `urlparse(base)` and only append `/v1beta` when `not parsed.path or parsed.path == "/"`. Produces `.../v1/models/<model>:generateContent` and `...:streamGenerateContent?alt=sse` with `x-goog-api-key`. **Payload caveat:** `build_gemini_native_request_body()` (`llm_gemini_dialect.py:145-146`) sets `generationConfig.thinkingConfig.includeThoughts = True` when `include_thoughts=True` (`llm_streaming_port.py:44`), which strict `/v1` models without beta thinking support may reject with `HTTP 400`. | **URL OK**; Payload caveat on `thinkingConfig` |
| **Interactions API Fallback** (`/interactions`) | `build_gemini_interactions_url()` (`ai_models_urls.py:55-79`) preserves `/v1` (`ai_models_urls.py:66,76-79`), outputting `https://generativelanguage.googleapis.com/v1/interactions`. Because Google currently hosts Interactions under `/v1beta/interactions`, `/v1` calls to `antigravity-*` / `deep-research-*` risk `404`. | **API risk** (`/v1beta`-only upstream feature) |
| **Embeddings** (`:batchEmbedContents`) | `HttpxGeminiNativeEmbeddingAdapter._resolve_url_and_model_path()` (`packages/orcia-core/src/orcia_core/rag/adapters/embedding_httpx.py:201-213`) repeats the exact hardcoded check: `if "/v1beta" in self._raw_endpoint:` (`L209-212`). With `/v1`, it posts to `https://generativelanguage.googleapis.com/v1/v1beta/models/<model>:batchEmbedContents`. | **BROKEN (404)** |
| **Connection Test Probes** (`ai_models_connection.py`) | Chat probe (`build_chat_connection_probe`, `ai_models_connection_helpers.py:55-100`, plus bootstrap test in `apps/api/src/orcia_api/routers/_bootstrap_llm_routes.py:226-245`) uses `normalize_chat_completions_url()` → `.../v1/models/<model>:generateContent` (`maxOutputTokens: 1`, no `thinkingConfig`). Embedding probe (`_test_embedding_connection`, `ai_models_connection.py:189-218`) calls `HttpxGeminiNativeEmbeddingAdapter` → `/v1/v1beta/...`. | **Chat OK**; **Embedding BROKEN (404)** |
| **Frontend UI Toggle State** | `resolveEffectiveLlmProtocolMode()` resolves `/v1` to `"gemini_native"` (`settingsAiModelsPresets.ts:93-113`), but `AiModelFormFields.tsx:160` checks `aria-pressed={endpointUri === GOOGLE_GEMINI_NATIVE_ENDPOINT}` (strict equality against `/v1beta`), leaving Mode B unpressed when `/v1` is entered. | **Protocol OK**; UI `aria-pressed` mismatch |

---

## 4. Target Implementation Scope & Handoff Notes

### Production Files to Update
1. `packages/orcia-core/src/orcia_core/orchestration/ai_models_urls.py` — Extract shared `urlparse`-based Gemini native base-path normalization (`normalize_gemini_native_base_url` / `build_gemini_native_models_url`) appending `/v1beta` only when path is empty or `"/"`, and preserving `/v1`, `/v1beta`, `/v1alpha`, and trailing `/models`.
2. `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py` — Replace line 39 hardcoded `"/v1beta" in base_url` in `discover_gemini_native()` with the shared helper.
3. `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery.py` — Route `discover_models_from_provider()` to `discover_gemini_native()` when `protocol_mode == "gemini_native"` or `is_gemini_native_provider(cleaned_uri, provider_slug=provider_slug)` (preserving explicit `"/openai"` → `openai_compatible`).
4. `packages/orcia-core/src/orcia_core/rag/adapters/embedding_httpx.py` — Update `HttpxGeminiNativeEmbeddingAdapter._resolve_url_and_model_path()` (`L201-213`) to use `urlparse` / shared helper instead of `"/v1beta" in self._raw_endpoint`.
5. `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` — Update `aria-pressed` on `google-gemini-mode-native-btn` / `google-gemini-mode-openai-btn` (`L160,L169`) using `detectGoogleGeminiProtocolMode(endpointUri)`.

### Test Files to Update
- `tests/unit/test_story_19_2_ai_models_discovery.py` — Parametrize Gemini native discovery across bare host, `/v1beta`, `/v1`, and `/v1/models` (asserting `/v1/models` + `x-goog-api-key`), plus fallback without explicit `protocol_mode`.
- `tests/unit/test_story_19_5_embedding_port_and_adapters.py` — Verify `HttpxGeminiNativeEmbeddingAdapter` URL paths across bare host, `/v1beta`, and `/v1` (`.../v1/models/<model>:batchEmbedContents`).
- `tests/unit/test_story_19_3_ai_model_connection_test.py` — Add `/v1` chat & embedding probe path assertions.
- `apps/web/src/__tests__/gemini-protocol-mode-resolution.test.ts` (and/or `gemini-settings-and-assistant.test.tsx`) — Verify `/v1` and `/v1/openai` resolution and Mode B `aria-pressed` state.

### Workflow & Governance Checklist for Implementation Conversation
- Per **`R-CORE-11`**, create the §1–§2 Tech Lead Report at `docs/implementation-artifacts/tech-lead-reports/<YYYY-MM-DD>-story-7-gemini-v1-endpoint-tech-lead-report.md` before editing source code, and complete §3 + `README.md` index on closure.
- Run `.venv/bin/python scripts/agent_check.py static`, scoped `pytest` + Vitest suites, `lint-imports`, and `diff-cover` (`>= 80%`) per **`R-CORE-12`** and **`AD-17`**.
