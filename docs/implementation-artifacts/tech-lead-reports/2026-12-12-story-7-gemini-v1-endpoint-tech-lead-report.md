---
date: 2026-12-12
story: "7"
domain: "AI Models Hub — Gemini /v1 Endpoint Support (bugfix)"
summary: "Support Gemini /v1 endpoint across model discovery, 1024-dim embeddings, connection probes, and AI Models Hub Mode B toggle state without /v1/v1beta duplication."
status: done
route: full
baseline_commit: "05666c340b43493e564d83bddea25cd5771c5e49"  # pragma: allowlist secret
review_loop_iteration: 0
telemetry_exempt: true
---

# Story 7 — Support Gemini `/v1` Endpoint in AI Models Hub Discovery, Embeddings, and Connection Probes

- **Date**: 2026-12-12
- **Story / Sprint Key**: `7` (`docs/implementation-artifacts/bmad/backlog/story-gemini-v1-endpoint-discovery-and-embeddings.md`)
- **Capability(ies)**: `CAP-076`, `CAP-190` (`REQ-01`..`REQ-07`)
- **Author / Context**: Fix hardcoded `"/v1beta"` substring checks in `discover_gemini_native()` and `HttpxGeminiNativeEmbeddingAdapter._resolve_url_and_model_path()`, add Gemini native discovery fallback for direct callers without explicit `protocol_mode`, and align `AiModelFormFields.tsx` Mode B `aria-pressed` state with `detectGoogleGeminiProtocolMode(endpointUri)`. | Risk: `medium`
- **Associated Commits**: `HEAD` on `fix/gemini-v1-endpoint-discovery-and-embeddings` (base `05666c34`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `medium` (`AD-19`, `AD-21`, `AD-24`; zero Tier-1 modules in `TIER1_DOMAIN_SPECS`, zero schema/OpenAPI/spine changes)
- **Traces**: `CAP-076`, `CAP-190`, `AD-19`, `AD-21`, `AD-24`, `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`, `REQ-05`, `REQ-06`, `REQ-07`
- **Problem**: Configuring `https://generativelanguage.googleapis.com/v1` in AI Models Hub fails with HTTP 404 in model discovery (`discover_gemini_native`) and embeddings / embedding connection probes (`HttpxGeminiNativeEmbeddingAdapter`) because both inspect `"/v1beta" in base_url` and append `/v1beta/...` onto `/v1`, producing `/v1/v1beta/models` and `/v1/v1beta/models/<model>:batchEmbedContents`. Additionally, `discover_models_from_provider()` only routes to `discover_gemini_native()` on explicit `protocol_mode == "gemini_native"` without `is_gemini_native_provider()` fallback, and `AiModelFormFields.tsx` checks strict equality `endpointUri === GOOGLE_GEMINI_NATIVE_ENDPOINT` (`/v1beta`) for Mode B `aria-pressed`.
- **Approach**: Extract `urlparse`-based `normalize_gemini_native_base_url()` and `build_gemini_native_models_url()` in `ai_models_urls.py` (preserving `/v1`, `/v1beta`, `/v1alpha`, `/models`, and defaulting bare hosts to `/v1beta`), wire them into `ai_models_discovery_dialects.py`, add `is_gemini_native_provider()` fallback in `ai_models_discovery.py`, apply self-contained `urlparse` normalization inside `embedding_httpx.py` (respecting `AD-19` Contract 2 where `orcia_core.rag` sits below `orcia_core.orchestration`), and update `AiModelFormFields.tsx` `aria-pressed` to use `detectGoogleGeminiProtocolMode(endpointUri)`.
- **Explicit Non-Goals**: Do NOT modify `build_gemini_native_request_body()` (`thinkingConfig`) or `build_gemini_interactions_url()` (`/v1beta/interactions`), and keep `/v1beta` default for bare hosts and `/v1beta/openai` OpenAI-compatible routing intact.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
- **Root-Cause Analysis**: `docs/implementation-artifacts/bmad/backlog/analysis-gemini-v1-endpoint-discovery-and-embeddings.md`
- **Existing Test Estate & Reuse Inventory**:
  - **Extend (Python `L1a`)**: `tests/unit/test_story_19_2_ai_models_discovery.py`, `tests/unit/test_story_19_5_embedding_port_and_adapters.py`, `tests/unit/test_story_19_3_ai_model_connection_test.py` (zero new test files).
  - **Extend (TS `L1b`)**: `apps/web/src/__tests__/gemini-protocol-mode-resolution.test.ts`, `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`, `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts`.
  - **Reuse Topology & Helpers**: Pure `httpx.MockTransport` unit harnesses and Vitest/RTL `AiModelConfigModal` tests (`0` live network/LLM calls, `0` standalone containers).
  - **Standalone container exception**: `None`.

### 1.3 Acceptance Criteria
- `AC1 (REQ-01)`: Discovering models on `https://generativelanguage.googleapis.com/v1` with `protocol_mode="gemini_native"` sends `GET /v1/models` with `x-goog-api-key` and parses models without `/v1/v1beta`.
- `AC2 (REQ-02)`: Discovering models on bare Gemini host or `/v1beta` sends `GET /v1beta/models` without duplicating version segments; `/v1/models` and `/v1/models/<id>` resolve to `/v1/models`.
- `AC3 (REQ-03)`: `discover_models_from_provider()` routes native Gemini `/v1` requests without `/openai` to `discover_gemini_native()` while preserving `/v1beta/openai` and `/v1/openai` as `openai_compatible`.
- `AC4 (REQ-04)`: `HttpxGeminiNativeEmbeddingAdapter` on `/v1` posts to `/v1/models/<model>:batchEmbedContents` with `outputDimensionality=1024` and validates 1024-dim vectors, while bare host and `/v1beta` target `/v1beta/models/<model>:batchEmbedContents`.
- `AC5 (REQ-05)`: Chat and embedding connection probes on `/v1` target `/v1/models/<model>:generateContent` and `/v1/models/<model>:batchEmbedContents` without inserting `/v1beta`.
- `AC6 (REQ-06)`: Entering `https://generativelanguage.googleapis.com/v1` or `/v1beta` in `AiModelConfigModal` sets `google-gemini-mode-native-btn` `aria-pressed="true"` and `google-gemini-mode-openai-btn` `aria-pressed="false"` (and vice versa for `/openai`).
- `AC7 (REQ-07)`: Upstream HTTP 404 or SSRF-blocked endpoints during Gemini `/v1` discovery raise canonical RFC 9457 errors (`ModelDiscoveryEndpointNotFoundError` / `404` and `UnsafeLlmEndpointUrlError` / `422`).

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix
| Input / Condition | Expected Output / Guard | Canonical Layer & Action |
| :--- | :--- | :--- |
| `endpoint_uri` in `{bare, /v1beta, /v1, /v1/models, /v1/models/<id>}` (`REQ-01`, `REQ-02`) | `GET /v1beta/models` or `GET /v1/models` with `x-goog-api-key`, zero `/v1/v1beta` | `L1a` — `Extend` (`test_story_19_2_ai_models_discovery.py`) |
| Native `/v1` without explicit `gemini_native` vs `/v1/openai` (`REQ-03`) | Native `/v1` uses `x-goog-api-key`; `/openai` uses `Authorization: Bearer` | `L1a` — `Extend` (`test_story_19_2_ai_models_discovery.py`) |
| `HttpxGeminiNativeEmbeddingAdapter` on bare host, `/v1beta`, `/v1`, `/v1/models` (`REQ-04`) | `POST .../models/<model>:batchEmbedContents` with `outputDimensionality=1024` | `L1a` — `Extend` (`test_story_19_5_embedding_port_and_adapters.py`) |
| Chat & embedding connection tests on bare host, `/v1beta`, `/v1` (`REQ-05`) | `:generateContent` and `:batchEmbedContents` under expected version path | `L1a` — `Extend` (`test_story_19_3_ai_model_connection_test.py`) |
| Gemini `/v1` discovery HTTP 404 or SSRF private IP (`REQ-07`) | `ERR_MODEL_DISCOVERY_NOT_SUPPORTED` (`404`) / `ERR_UNSAFE_LLM_ENDPOINT_URL` (`422`) | `L1a` — `Extend` (`test_story_19_2_ai_models_discovery.py`) |
| Modal URL set to `/v1`, `/v1beta`, `/v1/openai`, `/v1beta/openai` (`REQ-06`) | Mode B `aria-pressed="true"` for native `/v1` & `/v1beta`, `"false"` for `/openai` | `L1b` — `Extend` (`gemini-protocol-mode-resolution.test.ts`, `story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`) |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] Add `normalize_gemini_native_base_url()` and `build_gemini_native_models_url()` in `packages/orcia-core/src/orcia_core/orchestration/ai_models_urls.py` and reuse in `build_gemini_native_chat_url()`.
- [x] Replace hardcoded `"/v1beta" in base_url` in `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py` with `build_gemini_native_models_url(base_url)`.
- [x] Add `is_gemini_native_provider()` dialect fallback in `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery.py`.
- [x] Update `HttpxGeminiNativeEmbeddingAdapter._resolve_url_and_model_path()` in `packages/orcia-core/src/orcia_core/rag/adapters/embedding_httpx.py` using `urlparse` (zero `orcia_core.orchestration` imports per `AD-19` Contract 2).

### 2.3 Backend API, Security & Contracts
- _None (OpenAPI 0-diff preserved; `validate_safe_llm_endpoint_url` and `prepare_pinned_http_request` unchanged per `AD-21`)._

### 2.4 User Interface & Experience
- [x] Update `aria-pressed` on `google-gemini-mode-native-btn` and `google-gemini-mode-openai-btn` in `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` to use `detectGoogleGeminiProtocolMode(endpointUri)`.
- [x] Align `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` native Gemini detection with `/v1` Mode B.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| AD-17 Layer | Status | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend` | `tests/unit/test_story_19_2_ai_models_discovery.py`, `tests/unit/test_story_19_5_embedding_port_and_adapters.py`, `tests/unit/test_story_19_3_ai_model_connection_test.py` | `REQ-01`..`REQ-05`, `REQ-07` across bare, `/v1beta`, `/v1`, `/v1/models`, `/openai` | `<= 1.0 s`/test, `HTTPX MockTransport` (`$0`), socket/DB-hermetic |
| **L1b — TS / Vitest** | `Extend` | `apps/web/src/__tests__/gemini-protocol-mode-resolution.test.ts`, `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx` | `REQ-06` protocol resolution & Mode B `aria-pressed` state | `DEBUG_PRINT_LIMIT=1000`, `OpenAPI` mock alignment |
| **L2 — PG18 / Redis / S3** | `N/A` | — | Pure URL/protocol routing in HTTP adapters; no SQL/storage/worker change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No API route, Pydantic schema, or OpenAPI contract change | OpenAPI 0-diff checked |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No prompt/LLM output quality eval change | `N/A` |
| **Security / Red-Team** | `N/A` | — | `validate_safe_llm_endpoint_url` / `prepare_pinned_http_request` intact (`REQ-07` in `L1a`) | `AD-21` preserved |
| **L5 — Playwright E2E** | `N/A` | — | No full-stack route or layout navigation change; modal toggle covered in `L1b` | `N/A` |
| **Perf — Latency** | `N/A` | — | No hot-path SQL or latency SLO change | `N/A` |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Summary |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_urls.py` | Modified | Added `normalize_gemini_native_base_url()` and `build_gemini_native_models_url()`, reused in `build_gemini_native_chat_url()` |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py` | Modified | Replaced hardcoded `"/v1beta" in base_url` in `discover_gemini_native()` with `build_gemini_native_models_url(base_url)` |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery.py` | Modified | Added `is_gemini_native_provider()` fallback in `discover_models_from_provider()` while preserving `anthropic_messages` and `/openai` |
| `packages/orcia-core/src/orcia_core/rag/adapters/embedding_httpx.py` | Modified | Updated `HttpxGeminiNativeEmbeddingAdapter._resolve_url_and_model_path()` via `urlparse` without importing `orcia_core.orchestration` (`AD-19`) |
| `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` | Modified | Updated Mode B / Mode A `aria-pressed` props to use `detectGoogleGeminiProtocolMode(endpointUri)` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Modified | Aligned mock native Gemini detection with `/v1` Mode B |
| `tests/unit/test_story_19_2_ai_models_discovery.py` | Modified | Added `/v1`, `/v1beta`, bare-host, `/v1/models`, fallback, `/openai`, SSRF, and 404 tests |
| `tests/unit/test_story_19_5_embedding_port_and_adapters.py` | Modified | Parametrized `test_httpx_gemini_native_embedding_adapter_success` across bare, `/v1beta`, `/v1`, `/v1/models`, `/v1/models/<id>` |
| `tests/unit/test_story_19_3_ai_model_connection_test.py` | Modified | Parametrized Gemini chat and embedding connection probes across bare, `/v1beta`, `/v1` |
| `apps/web/src/__tests__/gemini-protocol-mode-resolution.test.ts` | Modified | Added `/v1`, bare-host, and `/v1/openai` protocol resolution assertions |
| `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx` | Modified | Added `AiModelConfigModal` Mode B / Mode A `aria-pressed` verification for `/v1`, `/v1beta`, `/v1/openai`, `/v1beta/openai` |
| `docs/implementation-artifacts/tech-lead-reports/2026-12-12-story-7-gemini-v1-endpoint-tech-lead-report.md` | Created | Pre-edit §1–§2 and post-implementation §3 Tech Lead Report |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Regenerated | Synced TLR index via `scripts/generate_tlr_index.py` |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html` | Regenerated | Synced site catalog via `pnpm site:sync` for the new TLR entry |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Executable `diff-cover`**: `100%` (`28/28` lines covered, `0` missing across `ai_models_discovery.py`, `ai_models_discovery_dialects.py`, `ai_models_urls.py`, `embedding_httpx.py` vs `05666c340b43493e564d83bddea25cd5771c5e49`).
- **Gate `post-worker` (`--story-id 7`)**: `PASS` (`6/6` checks: `ruff-check`, `ruff-format`, `mypy --strict`, `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`).
- **Import Linter (`lint-imports`)**: `PASS` (`5 kept, 0 broken`; `1013` files, `7468` dependencies).
- **Frontend Checks (`@orcia/web`)**: `lint` (`check-feature-boundaries.mjs`) `PASS`; `typecheck` (`tsc --noEmit`) `PASS`.
- **Gate `pre-merge` (`--story-id 7 --coverage-xml coverage.xml`)**: `16/17` static/governance/coverage checks pass (`ruff-check`, `ruff-format`, `mypy`, `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`, `site-check`, `lint-imports`, `lint-spine`, `rules-lint`, `governance-lint`, `fixture-index`, `implementation-docs`, `vitest-openapi-mocks`, `coverage-gate`, `diff-cover`); only `openapi-check` fails (`exit 1`) due to a pre-existing shared `.venv` environment version mismatch (`pydantic 2.12.5` in `/home/romain/Documents/Projects/ORCIA/.venv/lib` vs `pydantic 2.14.4` used in commit `f013f909`, producing `WorkflowDefinitionV2-Input`/`-Output` and `StepControlsPipeline-Input` diffs; `shards_diff: []`, zero Story 7 API/schema edits).

### 3.3 Scoped AD-17 Verification & Test Delta
- **L1a — Python Unit (`--no-cov -q`)**:
  - `.venv/bin/pytest tests/unit/test_story_19_2_ai_models_discovery.py tests/unit/test_story_19_5_embedding_port_and_adapters.py tests/unit/test_story_19_3_ai_model_connection_test.py tests/unit/test_gemini_interactions_coverage_edges.py tests/unit/test_gemini_argon_provider_adapter.py --no-cov -q` -> `71 passed` (all tests `<= 0.07s <= 1.0s`, `0` live LLM calls).
- **L1b — TS / Vitest (`DEBUG_PRINT_LIMIT=1000`)**:
  - `pnpm --filter @orcia/web exec vitest run src/__tests__/gemini-protocol-mode-resolution.test.ts src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx src/__tests__/gemini-settings-and-assistant.test.tsx` -> `3` files / `12` tests passed.

### 3.4 Hygiene & Explicit Non-Goals
- **Temporary Coverage Artifacts**: `.coverage*` and `coverage.xml` removed after `diff-cover` verification.
- **Explicit Non-Goals Preserved**: `build_gemini_native_request_body()` (`thinkingConfig`) and `build_gemini_interactions_url()` (`/v1beta/interactions`) were not modified; `/v1beta` default for bare Gemini hosts and `/v1beta/openai` OpenAI-compatible routing remain unchanged.
