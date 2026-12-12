# Tech Lead & Implementation Report — Story 19.3: Real Connection Test Chat (`max_tokens=1`) & Embeddings (1024-Dim Validation), Real Latency & RFC 9457 Errors (D3)

- **Date**: 2026-11-15
- **Story / Sprint Key**: `19-3-test-connexion-reel-chat-max-tokens-1-embedding-dim-1024-latence-reelle` (`Epic 19` — Decision D3)
- **Capability(ies)**: `CAP-190` (Reliable AI Models Hub, 0-Token Dynamic Discovery, Real Connection Test & Semantic Embeddings), impacts `CAP-052` (Hybrid LLM Providers & Decoupled Models), `CAP-053` (4-Tier Multi-Model Cognitive Routing & Fallback) — classification: `feature`
- **Author / Context**: Amelia (`bmad-dev-worker`) / Implementation of Story 19.3 of Epic 19 on branch `feat/epic-19-hub-modeles-ia-et-embeddings-semantiques`.
- **Associated Commits**: pending

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement

In the legacy state of the AI Models Hub (`/settings/ai-models`) and Day-0 onboarding (`/welcome-setup`), model connectivity testing relied on an offline simulation:
1. `apps/api/src/orcia_api/routers/_ai_models_helpers.py:L69-104` (`execute_model_connection_test`) delegated validation to `evaluate_welcome_llm_connection_test` (`assistant_llm_gemini_adapter.py:L158-238`).
2. This simulated function issued **no real network call** to the remote provider, only performed a URL syntax check, and returned a purely fake hardcoded latency (`18 ms` for localhost, `42 ms` for remote URLs). This practice formally violated Rule 4 of `GEMINI.md` ("Zero hardcoded fake latency").
3. Worse still, on the frontend (`apps/web/src/routes/settingsAiModelsPresets.ts:L185-211`), `runRemoteLlmConnectionTestEvaluation` silently caught any network failure with `catch` and called `buildLocalLlmConnectionSuccessFeedback` with a fake 18/42 ms latency, completely masking invalid keys or non-existent models.
4. For the `embedding` usage introduced in Story 19.5 (Decision D5), no vector dimension check (fixed 1024 dimension mandated by `AD-8` and `AD-24.5`) was performed during the connection test.

To honor **Decision D3** of Epic 19:
- **Strict pre-checks**: URL format validation, API key presence check (if `auth_mode == "api_key"`), and anti-SSRF guard `is_safe_llm_endpoint_url` (blocking Cloud metadata IPs `169.254.169.254`, `100.100.100.200`, etc.).
- **Real minimal inference test for `chat` usage**:
  - Issuing a real, non-blocking network call via the shared `httpx.AsyncClient` (`app.state.http_client`).
  - `openai_compatible`: `POST /v1/chat/completions` (with `/api/chat` fallback if 404 on local Ollama) with `max_tokens=1`, prompt `"ping"`, messages `[{"role": "user", "content": "ping"}]`.
  - `anthropic_messages`: `POST /v1/messages` with `max_tokens=1`, messages `[{"role": "user", "content": "ping"}]`.
  - `gemini_native`: `POST :generateContent` with `generationConfig: {"maxOutputTokens": 1}`, contents `[{"parts": [{"text": "ping"}]}]`.
- **Real minimal embedding test for `embedding` usage**:
  - 1 call on a short test string (`"orcia connection test"`) via the hexagonal port `EmbeddingPort` and its HTTPX adapters (`HttpxOpenAiCompatibleEmbeddingAdapter` or `HttpxGeminiNativeEmbeddingAdapter`).
  - Strict validation of vector dimension (`len(vector) == 1024`) and float finiteness (`math.isfinite`).
  - If the dimension differs from 1024 (e.g., 768 or 1536), rejected with `HTTP 422 ERR_EMBEDDING_DIMENSION_MISMATCH`.
  - Formal rejection of the `anthropic_messages` protocol (`HTTP 422 ERR_EMBEDDING_PROVIDER_UNSUPPORTED`).
- **Real latency measurement & RFC 9457 Problem Details errors**:
  - Round-trip latency accurately measured via `time.perf_counter()` in integer milliseconds (`latency_ms >= 1`), with no hardcoded values.
  - Persistence of the result in PostgreSQL 18: `health_status = 'OPERATIONAL'` and `last_latency_ms` on success; `health_status = 'ERROR'` and `last_latency_ms` (if an HTTP response was received) on failure.
  - On test failure, the API never hides the error behind a fake 200 OK: it raises an `OrciaDomainError` translated into an **RFC 9457 Problem Details** envelope (`error_code`, `status`, `detail`, `trace_id`), with appropriate HTTP status codes (401, 404, 422, 429, 502, 504).
  - Zero secrets (API key) leaked in error responses or structured logs (`register_sensitive_secret_value`).
- **Complete removal of simulation & anti-regression guardrail**:
  - Complete eradication of `evaluate_welcome_llm_connection_test` and the frontend function `buildLocalLlmConnectionSuccessFeedback`.
  - Added a rule to the permanent anti-patterns audit (`test_codebase_architectural_anti_patterns_audit.py`) prohibiting any hardcoded latency return (18/42 ms).
- **User Interface & Zero Silent Catches**:
  - The "Save and test connection" button and individual test buttons display the actual measured latency or explicit RFC 9457 error.
  - Zero silent `.catch(() => undefined)`.
- **Zero Dollars in CI (`$0`)**:
  - 100% of unit and integration tests use `httpx.MockTransport` simulating each protocol and error scenario without paid external calls.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt

- **GitNexus Impact Analysis (`direction: "upstream"`, `repo: "ORCIA"`)**:
  - `execute_model_connection_test` (`_ai_models_helpers.py`): 1 direct caller (`ai_models_hub.py:test_ai_model_connection`). Becomes asynchronous to consume `app.state.http_client`.
  - `evaluate_welcome_llm_connection_test` (`assistant_llm_gemini_adapter.py`): 2 direct callers (`_ai_models_helpers.py` and `bootstrap_accostage.py:test_welcome_setup_llm_connection`). Completely removed from `assistant_llm_gemini_adapter.py`; `bootstrap_accostage.py` switches to the real async tester.
  - `workspace_llm_tier_mappings`: persistence of `health_status` (`OPERATIONAL` vs `ERROR`) and `last_latency_ms` via existing `record_ai_model_test_result_pg18`.
- **Refactoring Opportunities & Line-Count Control**:
  - Creation of pure module `packages/orcia-core/src/orcia_core/orchestration/ai_models_connection.py` (< 250 lines) encapsulating minimal execution logic for `chat` (`max_tokens=1`) and `embedding` (1024-dim), latency measurements, and domain error mapping.
  - Refactoring of connection-specific errors into `packages/orcia-core/src/orcia_core/orchestration/ai_models_errors.py`: `ModelConnectionAuthFailedError` (401), `ModelConnectionNotFoundError` (404), `ModelConnectionRateLimitedError` (429), `ModelConnectionTimeoutError` (504), `ModelConnectionNetworkError` (502), `ModelConnectionUpstreamError` (502).
  - Slimming down `apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py` by removing 80 dead lines of fake simulation code.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)

- No SQL schema change required: `health_status`, `last_latency_ms`, `last_tested_at`, and `usage` columns already exist in `workspace_llm_tier_mappings` (created in Story 17.5 and Story 19.5).

### 2.2 Hexagonal Domain Core (`packages/orcia-core/`)

1. **AI Model Domain Errors (`packages/orcia-core/src/orcia_core/orchestration/ai_models_errors.py`)**:
   - Declare and register in `AI_MODELS_ERROR_CATALOG` (FR/EN):
     - `ModelConnectionAuthFailedError` (`ERR_MODEL_CONNECTION_AUTH_FAILED`, HTTP 401).
     - `ModelConnectionNotFoundError` (`ERR_MODEL_CONNECTION_NOT_FOUND`, HTTP 404).
     - `ModelConnectionRateLimitedError` (`ERR_MODEL_CONNECTION_RATE_LIMITED`, HTTP 429).
     - `ModelConnectionTimeoutError` (`ERR_MODEL_CONNECTION_TIMEOUT`, HTTP 504).
     - `ModelConnectionNetworkError` (`ERR_MODEL_CONNECTION_NETWORK_ERROR`, HTTP 502).
     - `ModelConnectionUpstreamError` (`ERR_MODEL_CONNECTION_UPSTREAM_ERROR`, HTTP 502).
   - Re-export in `packages/orcia-core/src/orcia_core/orchestration/__init__.py`.
2. **Real Connectivity Test Client (`packages/orcia-core/src/orcia_core/orchestration/ai_models_connection.py`)**:
   - Async `test_ai_model_endpoint_connection(...)`:
     - Pre-checks: URL validation and anti-SSRF guard `validate_safe_llm_endpoint_url`.
     - If `usage == "embedding"`:
       - Immediate Anthropic rejection (`EmbeddingProviderUnsupportedError`).
       - Adapter selection (`HttpxGeminiNativeEmbeddingAdapter` or `HttpxOpenAiCompatibleEmbeddingAdapter`).
       - `embed(["orcia connection test"])` call with `time.perf_counter()` latency measurement.
       - Strict 1024-dimension validation (`EmbeddingDimensionMismatchError` if != 1024).
     - If `usage == "chat"`:
       - Construction of minimal payload `max_tokens=1` (or `maxOutputTokens=1`).
       - `POST` dispatch via `http_client` with `time.perf_counter()` latency measurement.
       - HTTP status code handling and conversion to domain errors without secret leakage.
     - Returns an `AiModelConnectionTestSuccess(latency_ms, message_fr, message_en)` object.
3. **Removal of Dead & Fake Code**:
   - Remove `evaluate_welcome_llm_connection_test` from `apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py`.

### 2.3 Backend API Layer, Security & RFC 9457 Registration (`apps/api/`)

1. **RFC 9457 Error Registration (`apps/api/src/orcia_api/errors/registry.py`)**:
   - Register the 6 new LLM connection errors in `DOMAIN_ERROR_CLASSES` and `ERROR_CLASS_REGISTRY`.
2. **Update of `_ai_models_helpers.py` & `ai_models_hub.py`**:
   - `execute_model_connection_test` becomes asynchronous (`async def`) and uses `request.app.state.http_client`.
   - On `OrciaDomainError`, persist `health_status = 'ERROR'` in the database before propagating the exception so that the RFC 9457 middleware produces the `application/problem+json` response with the proper HTTP status code.
   - On success, persist `health_status = 'OPERATIONAL'` and return `AiModelTestResponse`.
3. **Update of `bootstrap_accostage.py`**:
   - Update `test_welcome_setup_llm_connection` to execute a real network call via `test_ai_model_endpoint_connection`, returning the actual measured latency.
4. **Permanent Anti-Patterns Audit (`tests/unit/test_codebase_architectural_anti_patterns_audit.py`)**:
   - Add a static check prohibiting fake latencies (18/42 ms) and test simulation.

### 2.4 SPA Vite + TanStack Router Direction C UI (`apps/web/`)

1. **Purge of Silent Catches & Fake Latencies (`apps/web/src/routes/settingsAiModelsPresets.ts`)**:
   - Remove `buildLocalLlmConnectionSuccessFeedback` (hardcoded 18/42 ms latency).
   - `runRemoteLlmConnectionTestEvaluation`: on API failure, return the real error message extracted from the RFC 9457 envelope (`err.problem.detail`).
2. **Real Feedback in `AiModelConfigModal.tsx` & `SettingsAiModelsSection.tsx`**:
   - The "Save and test connection" button and master table buttons display the real status (`OPERATIONAL` with measured latency, or `ERROR` with explicit error message).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Modified and Created Files Table

| File | Modification Type | Role & Responsibility |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_errors.py` | Modified | Definition and bilingual fr/en catalog of the 6 AI connectivity errors (`ERR_MODEL_CONNECTION_*`) |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_connection.py` | Created | Pure async connectivity tester (chat `max_tokens=1`, 1024-dim embedding, real latency, anti-SSRF) |
| `packages/orcia-core/src/orcia_core/orchestration/__init__.py` | Modified | Clean re-export of errors and `test_ai_model_endpoint_connection` |
| `apps/api/src/orcia_api/errors/registry.py` | Modified | Registration of the 6 errors in `DOMAIN_ERROR_CLASSES` and `ERROR_CLASS_REGISTRY` |
| `apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py` | Modified | Complete removal of `evaluate_welcome_llm_connection_test` and fake 18/42 ms latencies |
| `apps/api/src/orcia_api/routers/_ai_models_helpers.py` | Modified | `execute_model_connection_test` made async and wired to `test_ai_model_endpoint_connection` |
| `apps/api/src/orcia_api/routers/ai_models_hub.py` | Modified | Async `/mappings/{id}/test` route with PG18 `OPERATIONAL`/`ERROR` persistence and RFC 9457 |
| `apps/api/src/orcia_api/routers/bootstrap_accostage.py` | Modified | `/bootstrap/welcome-setup/llm-test` route wired to non-blocking real test |
| `apps/web/src/routes/settingsAiModelsPresets.ts` | Modified | Removal of local simulation (18/42 ms) and propagation of RFC 9457 error message |
| `apps/web/src/routes/SettingsAiModelsSection.tsx` | Modified | Explicit alert banner on test error and real connectivity await |
| `apps/web/src/__tests__/vitest.setup.ts` | Modified | Updated test fetch mock without fake latency |
| `tests/unit/test_story_19_3_ai_model_connection_test.py` | Created | 16 comprehensive unit tests on MockTransport (chat, embedding, errors, normalization) |
| `tests/unit/test_codebase_architectural_anti_patterns_audit.py` | Modified | Guardrail rule prohibiting any hardcoded fake latency (18/42 ms) |
| `tests/unit/test_gemini_argon_provider_adapter.py` | Modified | Day-0 onboarding tests updated with real HTTPX test |
| `tests/integration/api/test_story_19_3_ai_models_connection_test_postgres18.py` | Created | Vertical integration test HTTP ➔ PostgreSQL 18 with SELECT and status verification |
| `apps/web/src/__tests__/story-19-3-ai-models-real-connection-test-and-no-dead-buttons.test.tsx` | Created | Vitest tests for the test button and error banner without silent catch |
| `docs/product/capabilities.yaml` | Modified | Updated `CAP-190` (`status: in_progress`, test surfaces) |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Moved `19-3-test-connexion-reel-chat-max-tokens-1-et-embeddings-latence-et-rfc-9457` to `review` |

### 3.2 Quantitative Metrics & Test Coverage

- **Unit Test Coverage on `ai_models_connection.py`**: **93.69%** (above mandatory minimum threshold of >= 90%).
- **Dedicated Unit Tests Count**: 16 unit tests (`test_story_19_3_ai_model_connection_test.py`), 5 provider adapter tests (`test_gemini_argon_provider_adapter.py`), 6 anti-pattern tests (`test_codebase_architectural_anti_patterns_audit.py`).
- **Real PostgreSQL 18 Integration Tests**: 1 full vertical test (`test_story_19_3_ai_models_connection_test_postgres18.py`), executed on `pgvector/pgvector:pg18` container with SQL `SELECT` queries validating persisted state.
- **Vitest Frontend Tests**: 2 component unit/integration tests (`story-19-3-ai-models-real-connection-test-and-no-dead-buttons.test.tsx`) + 7 dead-button audit guardrail tests (`zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **CI Cost**: **`$0`** (100% MockTransport and hermetic cassettes, zero paid external LLM calls).

### 3.3 Validation Across All Five Test Layers (`AD-17`)

1. **Layer 1 (Pure Unit Tests)**:
   - `.venv/bin/pytest tests/unit/test_story_19_3_ai_model_connection_test.py --cov=orcia_core.orchestration.ai_models_connection --cov-fail-under=90`: **16 passed in 6.29s (93.69% coverage)**.
   - `.venv/bin/pytest tests/unit/test_codebase_architectural_anti_patterns_audit.py`: **6 passed in 8.97s**.
   - `.venv/bin/pytest tests/unit/test_gemini_argon_provider_adapter.py`: **5 passed in 6.58s**.
2. **Layer 2 (Real PostgreSQL 18 Integration via Testcontainers)**:
   - `.venv/bin/pytest tests/integration/api/test_story_19_3_ai_models_connection_test_postgres18.py`: **1 passed in 16.36s**.
3. **Layer 3 (Typing & Architecture)**:
   - `.venv/bin/mypy --strict packages/orcia-core/src/orcia_core packages/orcia-connectors/src/orcia_connectors apps/api/src/orcia_api apps/worker/src/orcia_worker`: **Success: no issues found in 328 source files**.
   - `.venv/bin/lint-imports`: **5 kept, 0 broken**.
   - `.venv/bin/ruff check .`: **All checks passed!**
   - `.venv/bin/ruff format --check .`: **815 files already formatted**.
   - `pnpm --filter=@orcia/web typecheck`: **0 errors (tsc --noEmit)**.
   - `pnpm --filter=@orcia/web lint`: **0 errors (boundary check passed)**.
4. **Layer 4 (Vitest UI & Zero Dead Buttons Tests)**:
   - `pnpm --filter=@orcia/web test src/__tests__/story-19-3-ai-models-real-connection-test-and-no-dead-buttons.test.tsx`: **2 passed in 339ms**.
   - `pnpm --filter=@orcia/web test src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`: **7 passed in 2.55s**.
5. **Layer 5 (Compliance & Capabilities Registry)**:
   - `docs/product/capabilities.yaml` updated with `CAP-190` (`status: in_progress`).
   - `docs/implementation-artifacts/sprint-status.yaml` updated with `story-19-3` set to `review`.
