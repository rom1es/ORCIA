# Story 19.2 — 0-Token Dynamic Model Discovery (`GET /models`), Filterable Combobox & Freeform Input (D2)

- **Date**: 2026-11-15
- **Story / Sprint Key**: `19-2-decouverte-dynamique-modeles-0-token-combobox-filtrable-et-saisie-libre` (Epic 19)
- **Capability(ies)**: `CAP-190` (Reliable AI Models Hub, 0-Token Dynamic Discovery, Real Connection Test & Semantic Embeddings) — classification: `feature`
- **Author / Context**: Tech Lead / Senior Dev (`bmad-dev-worker`). Implementation of validated ORCIA decision **D2**: allow administrators to automatically discover models published by local AI providers (Ollama, vLLM) and remote providers (OpenAI, Mistral, Anthropic, Google Gemini) via their standard metadata endpoints, at a cost of **0 inference tokens** (`$0`), with zero secret leakage, anti-SSRF protection, and provide an RGAA-accessible combobox in the UI filterable by text input and usage type (`chat` vs `embedding`), while permanently guaranteeing freeform input without blocking if the discovery endpoint is unavailable.
- **Associated Commits**: to be completed in Section 3.

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Lack of auto-completion and typo risk**: Previously, administrators had to manually enter the exact model identifier (`gpt-4o-mini`, `mistral-large-latest`, `claude-3-5-sonnet-20241022`, `gemini-1.5-pro`, `llama3.2:latest`, etc.). A simple typo caused runtime inference failures.
2. **Need for 0-token discovery (`$0`)**: No completion or generation call may be issued to list available models. All major providers expose lightweight HTTP metadata endpoints (`/v1/models` for OpenAI, Mistral, Anthropic, vLLM; `/api/tags` for Ollama; `/v1beta/models` for Google Gemini).
3. **Security & Zero Secret Leakage**: The discovery call must accept either a transient secret entered in the modal (never logged, never persisted by this call) or an existing `mapping_id` whose key is decrypted in memory via the `AES-256-GCM` vault (`SecretRef`). The response must never return the secret key or confidential information.
4. **SSRF Protection and RBAC**: The endpoint URL must be validated by `is_safe_llm_endpoint_url` (strict rejection of link-local or Cloud metadata addresses `169.254.0.0/16`, `100.100.100.200`, `metadata.google.internal`). Users in `READ_ONLY_OBSERVER` mode must be rejected with `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`.
5. **User Experience & Direction C**:
   - The "Model Identifier" field (primary and fallback) gains an accessible, responsive, and smooth filterable combobox (@orcia/ui).
   - Freeform input always preserved: if a model does not appear in the list (or if the provider blocks listing), the user directly types whatever they wish.
   - Smart filtering by usage type: when the provider supplies capability metadata (notably Google Gemini `supportedGenerationMethods` distinguishing `generateContent` vs `embedContent`), models incompatible with the active form usage (`chat` or `embedding`) are filtered out. For other providers without strict typing, `usage_hint: "unknown"` is returned and models remain visible to avoid false negatives.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`)**:
  - `apps/api/src/orcia_api/routers/ai_models_hub.py`: direct callers in `main.py`; low risk. The router approaches 356 lines; network querying and protocol mapping logic will be extracted into a dedicated module `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery.py` and its associated helper to avoid bloating the router.
  - `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` & `AiModelConfigModal.tsx`: modal components called by `SettingsAiModelsSection.tsx`; low risk.
- **Refactoring Opportunities & Line-Count Control**:
  - Creation of the accessible generic `@orcia/ui` component `OrciaModelCombobox` (`packages/ui/src/primitives/OrciaModelCombobox.tsx`) reusing the `comboboxSearchUtils.ts` search normalization utilities already proven in `OrciaSearchableSelect` and `OrciaKnownUserCombobox`.
  - Zero HTTP request duplication: extraction of the discovery client into `ai_models_discovery.py` accepting the shared `httpx.AsyncClient` (`app.state.http_client`).
- **RFC 9457 Errors & Localization**:
  - Declaration of typed errors in `packages/orcia-core/src/orcia_core/orchestration/ai_models_errors.py`:
    - `ModelDiscoveryAuthFailedError` (401, `ERR_MODEL_DISCOVERY_AUTH_FAILED`)
    - `ModelDiscoveryEndpointNotFoundError` (404, `ERR_MODEL_DISCOVERY_NOT_SUPPORTED`)
    - `ModelDiscoveryNetworkError` (502, `ERR_MODEL_DISCOVERY_NETWORK_ERROR`)
  - Bilingual fr/en registration in `AI_MODELS_ERROR_CATALOG` and in `apps/api/src/orcia_api/errors/registry.py`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No PostgreSQL schema change required for this story: discovery is a stateless on-the-fly metadata query operation.

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery.py`:
  - Pure asynchronous function `discover_models_from_provider(...)`:
    - Validates URL against SSRF via `validate_safe_llm_endpoint_url`.
    - Strict short 5.0-second timeout.
    - Protocol support:
      - `openai_compatible`: attempts `GET {base}/v1/models` with `Authorization: Bearer <key>`; if 404 and slug is ollama, attempts `GET {base}/api/tags`;
      - `anthropic_messages`: `GET {base}/v1/models` with `x-api-key` and `anthropic-version: 2023-06-01` headers;
      - `gemini_native`: `GET {base}/v1beta/models` with `x-goog-api-key` header, `pageToken` pagination handling (250-model safety limit), `usage_hint` typing (`chat` if `generateContent`, `embedding` if `embedContent`).
    - Unified translation of HTTP errors into ORCIA domain errors (`ModelDiscoveryAuthFailedError`, `ModelDiscoveryEndpointNotFoundError`, `ModelDiscoveryNetworkError`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/ai_models_hub.py`:
  - Definition of `AiModelDiscoverRequest`, `DiscoveredModelItem`, `AiModelDiscoveryResponse`.
- `apps/api/src/orcia_api/routers/ai_models_hub.py`:
  - Endpoints `POST /api/v1/settings/ai-models/discover` and `GET /api/v1/settings/ai-models/discover`.
  - Key resolution (either direct `api_key`, or encrypted key resolution if `mapping_id` is passed).
  - `assert_ai_models_write_allowed` check to reject `READ_ONLY_OBSERVER`.
  - Usage of `request.app.state.http_client`.
- `packages/api-client/`:
  - Added `discoverAiModels` method in `createAiModelsHubDomainClient`.
  - Regenerated `scripts/export_openapi.py` (0-diff gate).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/primitives/OrciaModelCombobox.tsx`:
  - RGAA-accessible Direction C component (`role="combobox"`, `role="listbox"`, `role="option"`, Up/Down Arrow, Enter, Escape keyboard shortcuts, outside click).
  - Display of discovered models with usage badges (`Chat`, `Embedding`), optional description, loading indicator (`spinner` / skeleton), manual refresh button.
  - Native freeform input preserved: the value can be edited character by character without restriction.
- `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` & `AiModelConfigModal.tsx`:
  - Replaced raw text input for `primaryModel` and `fallbackModel` with `OrciaModelCombobox`.
  - Automatic discovery trigger (500 ms debounced) as soon as the URL or key changes, or when opened in edit mode.
  - Explicit error display on failure (without any silent `.catch(() => undefined)`).
  - Full translation in `apps/web/src/i18n/locales/ai_models_hub_labels.ts` (fr & en).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit Tests)**:
  - Comprehensive tests of `ai_models_discovery.py` with `httpx.MockTransport` simulating:
    - OpenAI `/v1/models` and Ollama `/api/tags` success
    - Anthropic `/v1/models` success
    - Gemini `/v1beta/models` success with `pageToken` pagination and `chat` vs `embedding` classification
    - 401 / 403 errors (`ModelDiscoveryAuthFailedError`)
    - 404 error (`ModelDiscoveryEndpointNotFoundError`)
    - Timeout / Connection error (`ModelDiscoveryNetworkError`)
    - SSRF rejection (`UnsafeLlmEndpointUrlError`)
- **Layer 1b (Vitest UI Components)**:
  - Unit tests for `OrciaModelCombobox`: freeform input, keyboard selection, usage filtering, loading indicator, and error message display.
  - Regression tests for `AiModelConfigModal`: vertical wiring verification and zero dead buttons.
- **Layer 2 (FastAPI Integration)**:
  - Test of `POST /api/v1/settings/ai-models/discover` endpoint via `httpx.AsyncClient` testing key derivation from existing `mapping_id` and `READ_ONLY_OBSERVER` rejection.
- **Layer 3 (OpenAPI Contracts)**:
  - Zero-drift validation via `scripts/export_openapi.py --check`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Modified and Created Files Table

| File | Type | Description |
|---|---|---|
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_errors.py` | Modified | Added RFC 9457 errors `ModelDiscoveryAuthFailedError` (401), `ModelDiscoveryEndpointNotFoundError` (404), `ModelDiscoveryNetworkError` (502) and associated fr/en translations |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery.py` | Created | Hexagonal multi-provider dynamic model discovery module (0 tokens consumed, Gemini pagination, `usage_hint` filtering, Ollama `/api/tags` fallback) |
| `packages/orcia-core/src/orcia_core/orchestration/__init__.py` | Modified | Public export of types and `discover_models_from_provider` function |
| `apps/api/src/orcia_api/errors/registry.py` | Modified | Registered the 3 new discovery exceptions in `DOMAIN_ERROR_CLASSES` |
| `apps/api/src/orcia_api/schemas/ai_models_hub.py` | Modified | Transport schemas `DiscoveredModelItem`, `AiModelDiscoverRequest`, `AiModelDiscoveryResponse` |
| `apps/api/src/orcia_api/routers/_ai_models_helpers.py` | Modified | Execution functions `execute_models_discovery` and `resolve_mapping_decrypted_key` with anti-secret-leakage guard |
| `apps/api/src/orcia_api/routers/ai_models_hub.py` | Modified | `POST /api/v1/settings/ai-models/discover` and `GET /api/v1/settings/ai-models/discover` endpoints with RBAC guards and `READ_ONLY_OBSERVER` rejection |
| `packages/api-client/openapi.json` | Modified | Regenerated OpenAPI 3.1 specification (0-diff gate) |
| `packages/api-client/src/generated/types.ts` | Modified | Regenerated SDK TypeScript types (`DiscoveredModelItem`, etc.) |
| `packages/api-client/src/domains/aiModelsHub.ts` | Modified | Typed client method `discoverAiModels` |
| `packages/ui/src/primitives/OrciaModelCombobox.tsx` | Created | RGAA-accessible Direction C Combobox primitive (listbox, option, keyboard, usage filtering, freeform input, manual refresh, error banner) |
| `packages/ui/src/index.ts` | Modified | Export of `OrciaModelCombobox` and its props |
| `apps/web/src/i18n/locales/ai_models_hub_labels.ts` | Modified | fr/en i18n keys for discovery and combobox |
| `apps/web/src/routes/settingsAiModelsPresets.ts` | Modified | Helper function `discoverProviderModelsViaApi` |
| `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` | Modified | Integration of `OrciaModelCombobox` on `primaryModel` and `fallbackModel` |
| `apps/web/src/features/admin/ai-models/AiModelConfigModal.tsx` | Modified | Reactive discovery wiring (500ms debounce, modal open, refresh button, non-blocking error display) |
| `tests/unit/test_story_19_2_ai_models_discovery.py` | Created | 12 comprehensive discovery unit tests with `httpx.MockTransport` (94% coverage) |
| `tests/unit/test_story_19_2_ai_models_discover_endpoint.py` | Created | 9 FastAPI unit tests for the discover endpoint (RBAC, masked key, SSRF, protocols) |
| `packages/ui/src/__tests__/model-combobox.test.tsx` | Created | 5 Vitest tests for the combobox (@orcia/ui) |
| `apps/web/src/__tests__/story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx` | Created | 4 web integration Vitest tests (freeform input, discovery, usage filtering, error handling) |
| `tests/unit/test_codebase_architectural_anti_patterns_audit.py` | Modified | Adjusted hardcoded model detection regex to exclude the `ollama` runtime name (`(?<!o)llama`) |
| `docs/product/capabilities.yaml` | Modified | Updated `CAP-081` and `CAP-190` with Story 19.2 surfaces and tests |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Story 19.2 status moved to `review` |

---

### 3.2 Verification Results and Test Coverage

1. **Python Unit and Integration Tests (`pytest`)**:
   - `tests/unit/test_story_19_2_ai_models_discovery.py`: 12 passed
   - `tests/unit/test_story_19_2_ai_models_discover_endpoint.py`: 9 passed
   - Story 19.2 Total: 21 tests passed successfully
   - Coverage on `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery.py`: **94%** (required threshold >= 90%)
   - `tests/unit/test_codebase_architectural_anti_patterns_audit.py`: 5 passed (0 hardcoded model name violations)
2. **Strict Typing and Linters**:
   - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: `Success: no issues found in 315 source files`
   - `.venv/bin/ruff check .`: `All checks passed!`
   - `.venv/bin/ruff format --check .`: `811 files already formatted`
   - `.venv/bin/lint-imports`: 5 AD-19/AD-20 contracts checked, 0 broken
3. **OpenAPI 3.1 Contract (`0-diff gate`)**:
   - `.venv/bin/python scripts/export_openapi.py --check`: 0 diff, exit code 0
4. **Vitest Frontend Tests (`pnpm turbo run test`)**:
   - `@orcia/ui`: 24 test files, 102 passed (including 5 `model-combobox.test.tsx` tests and 3 `ui-isolation.test.ts` tests)
   - `@orcia/api-client`: 2 test files, 14 passed
   - `@orcia/web`: 21 test files, 106 passed (including 4 `story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx` tests and 7 `zero-dead-buttons-and-silent-catches-audit.test.tsx` tests)
   - `pnpm turbo run lint typecheck`: 6 tasks succeeded, 0 TypeScript errors
5. **Capabilities Registry and Showcase**:
   - `pnpm site:sync` and `pnpm site:check` passed: 57/57 live capabilities reference at least one test, 0 untested, manifest synchronized.

---

### 3.3 Attention Points for Subsequent Stories

- **Story 19.3 (Real Connection Test)**:
  - Discovery (19.2) lists models without emitting inference (0 tokens consumed, `$0`). Story 19.3 will introduce the active model call test (`max_tokens=1` for chat, 1024-dim embedding for embedding) with latency measurement and `last_test_latency_ms` update.
- **Story 19.6 (Alembic Migration & Prod SHA-256 Hash Removal)**:
  - Ensure that models discovered and configured by the user are persisted without injecting hardcoded default values on the database side.
