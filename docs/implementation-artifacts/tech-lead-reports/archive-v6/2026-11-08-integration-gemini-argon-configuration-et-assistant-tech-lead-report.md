# 2026-11-08 — Google Gemini (`Gemini Argon` / `gemini-argon`) Integration in AI Configuration and My Assistant (Native Mode B & OpenAI-Compatible Mode A)

> **File Naming Convention (Mandatory — created BEFORE any code change)**:
> - `docs/implementation-artifacts/tech-lead-reports/2026-11-08-integration-gemini-argon-configuration-et-assistant-tech-lead-report.md`

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-integration-gemini-argon-configuration-et-assistant` (`Cross-Cutting Adjustment` — `Epics 6, 8 & 9`)
- **Author / Context**: End-to-end integration of the Google Gemini reasoning model (`Gemini Argon` / `gemini-argon`) in the `Settings > AI Models` screen and in `My Assistant` (`/api/v1/assistant/three-speed/turn` & `/stream`), with dual-protocol support: **Mode B (Recommended — Native Google Gemini API `:generateContent` / `:streamGenerateContent?alt=sse`, `x-goog-api-key` header and `thinkingConfig: {"includeThoughts": True}`)** and **Mode A (OpenAI-Compatible Bridge `/v1beta/openai/chat/completions` with `Authorization: Bearer`)**, modular split under 380 lines, and strict separation between the thinking stream (`part.thought == True` $\rightarrow$ `thinking_delta`) and the response stream (`part.text` $\rightarrow$ `token_delta`).
- **Associated commits**: `47facaf` (`feat/gemini-argon-provider-config-and-assistant-integration`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Frontend findings (`Settings > AI Models` & `My Assistant`)**:
  1. [`apps/web/src/routes/SettingsAiModelsSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsAiModelsSection.tsx) reached **660 lines**, exceeding the strict `300–400 lines` limit set by `GEMINI.md`.
  2. The `"google"` preset in `SettingsAiModelsSection.tsx` only offered `gemini-2.5-pro` with `https://generativelanguage.googleapis.com/v1beta/openai`, without a quick-select chip for **`gemini-argon`** (`data-testid="ai-model-quick-chip-gemini-argon"`) or a protocol selector allowing choice between **Mode B (Native Google Gemini API `https://generativelanguage.googleapis.com/v1beta`)** and **Mode A (OpenAI-Compatible Bridge `https://generativelanguage.googleapis.com/v1beta/openai`)**.
  3. In `My Assistant` ([`apps/web/src/features/inbox/savedConversationsStore.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/savedConversationsStore.ts)), when several different models are configured across tiers (e.g., `gemma4:12b` on `medium` and `gemini-argon` on `complex`), the title or subtitle of the `assistant-model-and-effort-picker-trigger` selector options must explicitly display the configured model name so that a distinct model like `gemini-argon` is never hidden.
- **Backend findings (`apps/api/src/orcia_api/routers/`)**:
  1. **Mode A anomaly (`/v1beta/openai`)**: `normalize_chat_completions_url("https://generativelanguage.googleapis.com/v1beta/openai", "google")` appended `/v1/chat/completions` at the end because the URL did not end with `/v1`, producing an invalid URL `.../v1beta/openai/v1/chat/completions` instead of `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions`.
  2. **Missing Mode B (Native Google Gemini API `/v1beta`)**: `assistant_llm_providers.py` (already at **389 lines**) did not handle the native Google Gemini protocol (`/v1beta/models/{model}:generateContent` and `:streamGenerateContent?alt=sse`), the `x-goog-api-key` header, the `systemInstruction` + `contents` + `generationConfig.thinkingConfig = {"includeThoughts": True}` request structure, or extracting `parts[]` blocks distinguishing `{"thought": True, "text": "..."}` (thinking channel `thinking_delta`) from `{"text": "..."}` (response channel `token_delta`).
  3. **Connection test (`POST /api/v1/bootstrap/welcome-setup/llm-test`)**: `bootstrap_accostage.py` (385 lines) did not provide a detailed diagnostic distinguishing Mode B (Native Google Gemini API) from Mode A (OpenAI-Compatible), nor specific invocation/validation against `generativelanguage.googleapis.com`.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`)**:
  - `SettingsAiModelsSection` (`apps/web/src/routes/SettingsAiModelsSection.tsx`): `impactedCount = 5`, `risk = LOW`, called directly by `SettingsHubView` (`apps/web/src/routes/settings.tsx`).
  - `test_welcome_setup_llm_connection` (`apps/api/src/orcia_api/routers/bootstrap_accostage.py`): HTTP route `POST /api/v1/bootstrap/welcome-setup/llm-test`, consumed by `createOrciaApiClient.testLlmEndpointConnection` in `SettingsAiModelsSection.tsx`.
  - `assistant_llm_providers.py` & `assistant_llm_bridge.py`: consumed by `assistant_three_speed.py` (`/api/v1/assistant/three-speed/turn` and `/api/v1/assistant/three-speed/stream`).
- **Factorization Opportunities & Line-Count Control (`< 380–390 lines`)**:
  1. **Frontend split**:
     - Create [`apps/web/src/routes/settingsAiModelsPresets.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/settingsAiModelsPresets.ts) (`< 250` lines) containing `AI_PROVIDER_PRESETS` (with `recommendedModels` per provider and `gemini-argon` as default on Google Gemini), the Google Gemini mode constants (`native` `/v1beta` vs `openai` `/v1beta/openai`), and the `runLlmConnectionTestEvaluation` helper.
     - Reduce [`apps/web/src/routes/SettingsAiModelsSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsAiModelsSection.tsx) from `660` lines to **`< 360` lines**.
  2. **Backend split**:
     - Create [`apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py) (`< 240` lines) grouping all Google Gemini Mode B & Mode A adapters (`is_google_gemini_native_provider`, `build_gemini_native_url`, `build_gemini_native_headers`, `build_gemini_native_request_body`, `parse_gemini_native_response`, `extract_gemini_stream_chunk_deltas`, and `evaluate_welcome_llm_connection_test`).
     - Keep [`apps/api/src/orcia_api/routers/assistant_llm_providers.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_providers.py) under **`380` lines** and [`apps/api/src/orcia_api/routers/bootstrap_accostage.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/bootstrap_accostage.py) under **`380` lines**.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No Alembic migration required: LLM tiers (`llm_tiers`) are stored as JSONB in the platform configuration snapshot (`platform_setup_state`) and in the existing `llm_model_endpoints` table.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No changes in `packages/orcia-kernel` or `packages/orcia-core`: hexagonal isolation (`AD-19`) is fully preserved (5 `lint-imports` contracts intact).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- **Creation of [`apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py)**:
  - `is_google_gemini_native_provider(endpoint_uri: str, provider: str = "") -> bool`: detects whether the provider or URL targets Google Gemini in native mode (neither `/openai` nor `/chat/completions`).
  - `build_gemini_native_url(endpoint_uri: str, model_name: str, *, stream: bool) -> str`: constructs `{base}/models/{model_id}:generateContent` (`stream=False`) or `{base}/models/{model_id}:streamGenerateContent?alt=sse` (`stream=True`), stripping any `models/` prefix and adding `/v1beta` if only the `https://generativelanguage.googleapis.com` domain is provided.
  - `build_gemini_native_headers(api_key: str | None) -> dict[str, str]`: sets `Content-Type: application/json` and `x-goog-api-key: <api_key>` without exposing the key in the URL.
  - `build_gemini_native_request_body(messages, *, include_thoughts=True, tools=None)`: converts `system` messages to `systemInstruction.parts`, `user`/`assistant` turns to `contents` (`role: "user" | "model"`), enables `generationConfig.thinkingConfig = {"includeThoughts": True}`, and converts OpenAI tool declarations to `tools: [{"functionDeclarations": [...]}]`.
  - `parse_gemini_native_response(data)`: separately extracts parts with `part.get("thought") is True` into `thinking_text`, standard text parts into `clean_content`, and `functionCall` entries into `tool_calls`.
  - `extract_gemini_stream_chunk_deltas(chunk)`: on each `:streamGenerateContent?alt=sse` SSE event, routes `part.thought == True` to `reasoning_delta` (`thinking_delta`) and `part.text` to `content_delta` (`token_delta`).
  - `evaluate_welcome_llm_connection_test(...)`: validates parameters and clearly diagnoses Mode B (`Native Google Gemini API`) or Mode A (`OpenAI-Compatible`) for `gemini-argon` and other providers while preserving 100% offline compatibility for existing tests.
- **Update of [`apps/api/src/orcia_api/routers/assistant_llm_providers.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_providers.py)**:
  - Fixed `normalize_chat_completions_url` so any URL ending with `/v1beta/openai` or `/openai` becomes `{base}/chat/completions` (without extra `/v1`).
  - Integrated `is_google_gemini_native_provider` and the `assistant_llm_gemini_adapter` helpers into `normalize_chat_completions_url`, `build_provider_headers`, `build_provider_request_body`, `_parse_non_stream_json`, `_extract_stream_chunk_deltas`, `invoke_provider_chat_async`, and `stream_provider_chat_sse_async`.
- **Update of [`apps/api/src/orcia_api/routers/bootstrap_accostage.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/bootstrap_accostage.py)**:
  - Delegated the LLM connection test logic to `evaluate_welcome_llm_connection_test` to enrich Gemini Argon support while reducing file size below 350 lines.

### 2.4 User Interface & Experience (`apps/web/`)
- **Creation of [`apps/web/src/routes/settingsAiModelsPresets.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/settingsAiModelsPresets.ts)** and **Overhaul of [`apps/web/src/routes/SettingsAiModelsSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsAiModelsSection.tsx)**:
  - The `"google"` preset (*Google Gemini*) pre-fills **`gemini-argon`** (`samplePrimaryModel: "gemini-argon"`, `sampleSecondaryModel: "gemini-2.5-flash"`) and the recommended Mode B URL **`https://generativelanguage.googleapis.com/v1beta`**.
  - Added model quick-select chips (`data-testid="ai-model-quick-chip-${model}"`, including `data-testid="ai-model-quick-chip-gemini-argon"`, `data-testid="ai-model-quick-chip-gemini-2.5-pro"`, `data-testid="ai-model-quick-chip-gemini-2.5-flash"`) for all providers.
  - Added the Google Gemini protocol mode selector (`data-testid="google-gemini-protocol-mode-selector"`) when the active provider is Google Gemini:
    - **Mode B (Recommended) — Native Google Gemini API (`/v1beta`)** button (`data-testid="google-gemini-mode-native-btn"`),
    - **Mode A — OpenAI-Compatible Bridge (`/v1beta/openai`)** button (`data-testid="google-gemini-mode-openai-btn"`).
- **Update of [`apps/web/src/features/inbox/savedConversationsStore.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/savedConversationsStore.ts)**:
  - In `buildAssistantModelOptions`, enriched the subtitle with the configured model name (`configuredModelName`) when multiple distinct models are configured (e.g., `gemma4:12b` on `medium` and `gemini-argon` on `complex`), ensuring immediate visibility of `gemini-argon` in the `My Assistant` selector.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed & Modified Files

| File | Action | Lines | Role & Responsibility |
| :--- | :--- | :---: | :--- |
| [`apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py) | **Created** | `238` | Google Gemini (`gemini-argon`) Mode B adapter (Native API `:generateContent` / `:streamGenerateContent?alt=sse`, `x-goog-api-key`, `systemInstruction`, `thinkingConfig: {"includeThoughts": True}`, separation of `part.thought == True` $\rightarrow$ `thinking_delta` vs `part.text` $\rightarrow$ `token_delta`) and `evaluate_welcome_llm_connection_test` diagnostic. |
| [`apps/api/src/orcia_api/routers/assistant_llm_providers.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_providers.py) | **Modified** | `379` | Normalization of `/v1beta/openai` and `/openai` to `{base}/chat/completions` (Mode A without duplicated `/v1`) and full wiring of Google Gemini native Mode B across sync/async calls and SSE streaming. |
| [`apps/api/src/orcia_api/routers/bootstrap_accostage.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/bootstrap_accostage.py) | **Modified** | `321` | Delegation of `POST /api/v1/bootstrap/welcome-setup/llm-test` connection test to `evaluate_welcome_llm_connection_test` (Mode B vs Mode A Google Gemini `gemini-argon`) and size reduction under 350 lines. |
| [`apps/web/src/routes/settingsAiModelsPresets.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/settingsAiModelsPresets.ts) | **Created** | `258` | Presets for the 7 AI providers (`AI_PROVIDER_PRESETS`), Google Gemini default on **`gemini-argon`** (`samplePrimaryModel: "gemini-argon"`, `sampleSecondaryModel: "gemini-2.5-flash"`, Mode B `https://generativelanguage.googleapis.com/v1beta`), recommended models list (`recommendedModels`), and connection test/validation helpers. |
| [`apps/web/src/routes/SettingsAiModelsSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsAiModelsSection.tsx) | **Modified** | `348` | Modular split (`660` $\rightarrow$ `348` lines), quick-select model chips (`data-testid="ai-model-quick-chip-${model}"` including `ai-model-quick-chip-gemini-argon`), and Google Gemini protocol selector (`data-testid="google-gemini-protocol-mode-selector"`, buttons `google-gemini-mode-native-btn` and `google-gemini-mode-openai-btn`). |
| [`apps/web/src/features/inbox/savedConversationsStore.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/savedConversationsStore.ts) | **Modified** | `360` | Explicit display of the configured model in the title and subtitle of `buildAssistantModelOptions` selector options when multiple distinct models are configured (e.g., `gemma4:12b` on `medium` and `gemini-argon` on `complex`). |
| [`tests/unit/test_gemini_argon_provider_adapter.py`](file:///home/romain/Documents/Projects/ORCIA/tests/unit/test_gemini_argon_provider_adapter.py) | **Created** | `339` | Suite of 9 unit and integration tests covering Mode A (`/v1beta/openai/chat/completions`), Mode B (`:generateContent` & `:streamGenerateContent?alt=sse`, `x-goog-api-key`, `thinkingConfig`, `thinking_delta` / `token_delta` separation), `invoke_configured_llm_for_assistant_turn_async`, `stream_configured_llm_for_assistant_turn_sse`, and `POST /api/v1/bootstrap/welcome-setup/llm-test`. |
| [`apps/web/src/__tests__/gemini-argon-settings-and-assistant.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/gemini-argon-settings-and-assistant.test.tsx) | **Created** | `116` | Vitest suite verifying Google Gemini (`gemini-argon`) preset selection, Mode B (`/v1beta`) $\leftrightarrow$ Mode A (`/v1beta/openai`) switching, quick chips (`ai-model-quick-chip-gemini-argon`), connection testing, tier saving, and displaying `gemini-argon` alongside `gemma4:12b` in `buildAssistantModelOptions`. |

### 3.2 Quantitative Results, Metrics & Test Coverage
- **Line-count control (`< 380–390 lines`)**:
  - `assistant_llm_gemini_adapter.py`: **238 lines** (`< 250`)
  - `assistant_llm_providers.py`: **379 lines** (`< 380`)
  - `bootstrap_accostage.py`: **321 lines** (`< 390`)
  - `settingsAiModelsPresets.ts`: **258 lines** (`< 380`)
  - `SettingsAiModelsSection.tsx`: **348 lines** (`< 380`, reduced from `660` lines)
  - `savedConversationsStore.ts`: **360 lines** (`< 380`)
- **Python Quality & Typing (`.venv/bin/`)**:
  - `ruff check .`: `All checks passed!` (`0` errors, `TID251` rule respected)
  - `ruff format --check .`: `556 files already formatted`
  - `mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: `Success: no issues found in 218 source files`
  - `lint-imports`: `Contracts: 5 kept, 0 broken.`
- **Frontend Quality, Typing & Tests (`pnpm turbo run lint typecheck test`)**:
  - `9 successful, 9 total` (`@orcia/ui`, `@orcia/api-client`, `@orcia/web`)
  - `@orcia/web:test`: **5 test files passed (`40/40` Vitest tests passed)**, including `gemini-argon-settings-and-assistant.test.tsx`, `i18n-and-shell.test.tsx` (`26/26`), `zero-dead-buttons-and-silent-catches-audit.test.tsx`, and `design-system-look-and-feel-isolation.test.tsx`.

### 3.3 Validation of the 5 Test Layers (`AD-17`) & the 4 Anti-Regression Invariants
1. **Rule 1 (`TID251` — Zero Synchronous HTTP/DB Client)**: All calls to Google Gemini (`Mode B` and `Mode A`) go exclusively through `httpx.AsyncClient` (`request.app.state.http_client`).
2. **Rule 2 (True SSE Streaming & Markdown Preservation)**: `stream_provider_chat_sse_async` consumes `resp.aiter_lines()` on `:streamGenerateContent?alt=sse` and emits chunks in real time without artificial `.split(" ")` splitting.
3. **Rule 3 (Strict Separation of Thinking `thinking` vs `content` Channels)**: Gemini Argon `parts[]` blocks carrying `"thought": True` are routed exclusively to `thinking_delta` (`AssistantThinkingSubWindow`), whereas standard `"text"` blocks feed `token_delta` (`clean_content`), without ever injecting the raw chain of thought into the final answer.
4. **Rule 4 (SSRF Guardrail & Structured Logging)**: `is_safe_llm_endpoint_url` systematically validates the URL before any network call and every error is logged via `structlog` (`logger.warning`).
