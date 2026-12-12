# Tech Lead & Implementation Report — Story 19.5: Embedding Usage in the AI Models Hub, Hexagonal Port `EmbeddingPort` & HTTPX Adapters (D5, D6)

- **Date**: 2026-11-15
- **Story / Sprint Key**: `19-5-usage-embedding-hub-port-hexagonal-embedding-port-et-adaptateurs-httpx` (`Epic 19` — Decisions D5, D6)
- **Capability(ies)**: `CAP-190` (Reliable AI Models Hub, 0-Token Dynamic Discovery, Real Connection Test & Semantic Embeddings), impacts `CAP-052` (Hybrid LLM Providers & Decoupled Models), `CAP-070` (Document RAG Hybrid Search & 2-Speed Federated Search), `CAP-071` (Detailed Multi-Format Document Ingestion) — classification: `feature`
- **Author / Context**: Amelia (`bmad-dev-worker`) / Implementation of Story 19.5 of Epic 19 on branch `feat/epic-19-hub-modeles-ia-et-embeddings-semantiques`.
- **Associated Commits**: pending

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement

In ORCIA's current state, the AI Models Hub (`/settings/ai-models`) is entirely dedicated to chat/completion inference models (cognitive tiers `simple`, `medium`, `complex`, `auto`). Document knowledge base vectors (`kb_chunks.embedding halfvec(1024)`) and RAG queries are computed artificially via a SHA-256 pseudo-hash (`compute_deterministic_halfvec_1024` in `vector_and_ast.py`), without real vector semantics.

To enable the transition to true semantic embedding models (Decisions D5 and D6 of Epic 19) without overhauling the existing architecture:
1. **`usage: chat | embedding` attribute on the AI model**:
   - Each endpoint registered in `workspace_llm_tier_mappings` must declare its usage (`chat` or `embedding`, default `chat` for existing ones).
   - **Strict uniqueness guarantee**: There must be **only one active embedding model** at `scope_level = 'GLOBAL'` for the ORCIA instance. This constraint must be enforced at the database level by a partial unique index (`idx_llm_tier_mappings_single_active_global_embedding`).
   - Activating a new global embedding model must automatically deactivate the previous one.
   - Since the `anthropic_messages` protocol offers no native embeddings API, it must be formally rejected for `embedding` usage.
2. **Hexagonal Port `EmbeddingPort` (`AD-19`, `AD-24.5`)**:
   - Pure abstract contract (`Protocol`) located in `packages/orcia-core/src/orcia_core/ports/embedding.py` (zero framework imports, zero third-party SDKs, zero dependencies on `fastapi`, `sqlalchemy`, `litellm`, etc.).
   - Signature: `dimension: int` (strictly 1024), `embed(texts: Sequence[str]) -> list[list[float]]`, `embed_texts(texts: Sequence[str]) -> list[list[float]]`, `embed_query(query: str) -> list[float]`.
   - Explicit domain errors: `EmbeddingDimensionMismatchError` (`HTTP 422 ERR_EMBEDDING_DIMENSION_MISMATCH`), `EmbeddingGenerationFailedError` (`HTTP 502 ERR_EMBEDDING_GENERATION_FAILED`), `EmbeddingProviderUnsupportedError` (`HTTP 422 ERR_EMBEDDING_PROVIDER_UNSUPPORTED`).
3. **Pure non-blocking HTTPX adapters**:
   - `openai_compatible`: `POST /v1/embeddings` requests sending `dimensions=1024` (OpenAI `text-embedding-3`, Mistral, vLLM, TEI, Ollama via `/v1/embeddings`). If native Ollama endpoint, target `/api/embed` (the deprecated `/api/embeddings` endpoint being banned).
   - `gemini_native`: `POST :batchEmbedContents` requests with `output_dimensionality=1024`.
   - Strict post-receipt check: each returned vector must contain exactly 1024 finite floating-point numbers (`math.isfinite`), otherwise rejected with `ERR_EMBEDDING_DIMENSION_MISMATCH`.
   - Anti-SSRF guard `is_safe_llm_endpoint_url`, AES-256-GCM decryption via `PassthroughVaultCipher`, zero plaintext keys in structured logs (`register_sensitive_secret_value`).
4. **Wiring at the Composition Root & Injection (`AD-19`)**:
   - Wired via `apps/api/src/orcia_api/dependencies.py` (`get_embedding_port`) and `apps/worker` with zero import-time global singletons.
5. **Hub User Interface (`apps/web` + `@orcia/ui` + `i18n`)**:
   - Usage selector `Chat & Inference` vs `Semantic Embeddings (1024-dim)` in `AiModelConfigModal.tsx` / `AiModelFormFields.tsx`.
   - If `Anthropic` is selected, the `embedding` option is disabled or rejected with an explicit message.
   - `Modèle d'embedding actif (global)` badge in the `AiModelsMasterTable.tsx` master table.
   - Survives page reload (persistence and rehydration GET).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt

- **GitNexus Impact Analysis (`direction: "upstream"`, `repo: "ORCIA"`)**:
  - `workspace_llm_tier_mappings` (SQL table): consumed by `sql_ai_model_queries.py`, `sql_ai_model_mutations.py`, `ai_models_hub.py`, `cognitive_router.py`. Adding the `usage` column and partial unique index alters no existing queries (existing records default to `'chat'`).
  - `AiModelMappingRecord` (`ai_models_records.py`): core domain entity. Adding `usage: Literal["chat", "embedding"] = "chat"` is transparent to the chat cognitive router, which continues operating on `inference_tier`.
  - `AiModelCreateRequest`, `AiModelPatchRequest`, `AiModelMappingItemResponse` (`apps/api/src/orcia_api/schemas/ai_models_hub.py`): propagation of `usage` to frontend and `@orcia/api-client` SDK.
  - `AiModelsHubService` (`ai_models_governance.py`): in-memory handling of `usage` and deactivation of the previous global embedding model when activating a new one.
- **Refactoring Opportunities & Line-Count Control**:
  - Created `packages/orcia-core/src/orcia_core/ports/embedding.py` (< 80 lines).
  - Created `packages/orcia-core/src/orcia_core/rag/adapters/embedding_httpx.py` (< 280 lines) encapsulating both protocols (`openai_compatible` and `gemini_native`) with shared dimension validation.
  - Created `tests/unit/fakes/fake_embedding.py` to provide a deterministic fake compliant with `EmbeddingPort` for CI tests without LLM costs (`$0`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)

- Creation of migration `infra/migrations/versions/20261115_2105_story_19_5_ai_models_usage_and_embedding_unique_idx.py`:
  - `upgrade()`:
    - `ALTER TABLE workspace_llm_tier_mappings ADD COLUMN IF NOT EXISTS usage VARCHAR(32) NOT NULL DEFAULT 'chat' CHECK (usage IN ('chat', 'embedding'));`
    - `CREATE UNIQUE INDEX IF NOT EXISTS idx_llm_tier_mappings_single_active_global_embedding ON workspace_llm_tier_mappings (scope_level, usage) WHERE (usage = 'embedding' AND is_active = TRUE AND scope_level = 'GLOBAL');`
  - `downgrade()`:
    - `DROP INDEX IF EXISTS idx_llm_tier_mappings_single_active_global_embedding;`
    - `ALTER TABLE workspace_llm_tier_mappings DROP COLUMN IF EXISTS usage;`
  - Reversibility test in `tests/unit/test_migration_epic_19_usage.py`.

### 2.2 Hexagonal Domain Core & Workers (`packages/orcia-core/`, `apps/worker/`)

1. **`EmbeddingPort` Port (`packages/orcia-core/src/orcia_core/ports/embedding.py`)**:
   - Pure `Protocol` interface: `dimension`, `embed()`, `embed_texts()`, `embed_query()`.
   - Re-exported in `packages/orcia-core/src/orcia_core/ports/__init__.py`.
2. **RAG Domain Errors (`packages/orcia-core/src/orcia_core/rag/errors.py`)**:
   - `EmbeddingDimensionMismatchError` (`ERR_EMBEDDING_DIMENSION_MISMATCH`, 422).
   - `EmbeddingGenerationFailedError` (`ERR_EMBEDDING_GENERATION_FAILED`, 502).
   - `EmbeddingProviderUnsupportedError` (`ERR_EMBEDDING_PROVIDER_UNSUPPORTED`, 422).
   - Registered in `RAG_ERROR_CATALOG` (FR/EN) and in `apps/api/src/orcia_api/errors/registry.py`.
3. **HTTPX Adapters (`packages/orcia-core/src/orcia_core/rag/adapters/embedding_httpx.py`)**:
   - `HttpxOpenAiCompatibleEmbeddingAdapter` (OpenAI, Mistral, TEI, vLLM, Ollama `/v1/embeddings` or `/api/embed`).
   - `HttpxGeminiNativeEmbeddingAdapter` (Gemini `:batchEmbedContents`).
   - Strict validation of 1024 dimensions and finite floats.
4. **AI Models Hub Domain (`packages/orcia-core/src/orcia_core/orchestration/`)**:
   - Added `usage: Literal["chat", "embedding"]` on `AiModelMappingRecord`.
   - Updated `sql_ai_model_queries.py` and `sql_ai_model_mutations.py` to persist `usage` and deactivate the old global embedding model if a new one is activated.
   - Rejection of Anthropic for `usage = 'embedding'`.
   - Updated `AiModelsHubService`.
5. **Deterministic Fake (`tests/unit/fakes/fake_embedding.py`)**:
   - Implements `EmbeddingPort` for CI tests (`$0`), generating deterministic finite 1024-dim vectors.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)

1. **DTOs & Transport Schemas (`apps/api/src/orcia_api/schemas/ai_models_hub.py`)**:
   - Added `usage: Literal["chat", "embedding"] = "chat"` field in `AiModelCreateRequest`, `AiModelPatchRequest` (optional), and `AiModelMappingItemResponse`.
2. **AI Models Hub Router (`apps/api/src/orcia_api/routers/ai_models_hub.py`)**:
   - Handling of `usage` when creating and updating mappings.
   - Optional filter `usage: Literal["chat", "embedding"] | None` on `GET /mappings`.
   - Registered errors in `apps/api/src/orcia_api/errors/registry.py`.
3. **Composition Root (`apps/api/src/orcia_api/dependencies/core_and_lifespan.py`)**:
   - Function `get_embedding_port(request: Request) -> EmbeddingPort`.
4. **OpenAPI `@orcia/api-client` SDK Regeneration**:
   - Exported OpenAPI 3.1 schema and regenerated TypeScript (`pnpm --filter @orcia/api-client generate`).

### 2.4 User Interface & Experience (`apps/web/`, `packages/ui/`)

1. **i18n (`apps/web/src/i18n/locales/ai_models_hub_labels.ts`)**:
   - Added usage labels: `usageLabel`, `usageChat`, `usageEmbedding`, `activeEmbeddingBadge`, `anthropicNoEmbeddingWarning`.
2. **Configuration Modal (`AiModelConfigModal.tsx` & `AiModelFormFields.tsx`)**:
   - Added usage selector: Chat & Inference vs Semantic Embedding.
   - If `Anthropic` is selected and `Embedding` is chosen, displays a warning or locks the button.
   - Adapted tier labels (tier hidden or grayed out when `usage === "embedding"`).
3. **Models Master Table (`AiModelsMasterTable.tsx`)**:
   - Usage badge (`Chat` vs `Embedding 1024-dim`).
   - Indicator badge on the active model: `Modèle d'embedding actif (global)`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Modified / Created Files Table
| File | Type | Description |
|---|---|---|
| `infra/migrations/versions/20261115_2105_story_19_5_ai_models_usage_and_embedding_unique_idx.py` | Created | Reversible raw SQL Alembic migration: added `usage` column and partial unique index guaranteeing a single active embedding model at GLOBAL scope. |
| `packages/orcia-core/src/orcia_core/ports/embedding.py` | Created | Pure hexagonal port `EmbeddingPort` (`embed`, `embed_texts`, `embed_query`, `dimension = 1024`, zero SDK/framework imports). |
| `packages/orcia-core/src/orcia_core/ports/__init__.py` | Modified | Export of `EmbeddingPort` and `EMBEDDING_FIXED_DIMENSION` constant. |
| `packages/orcia-core/src/orcia_core/rag/errors.py` | Modified | RFC 9457 domain errors: `EmbeddingDimensionMismatchError`, `EmbeddingGenerationFailedError`, `EmbeddingProviderUnsupportedError`, `NoActiveEmbeddingModelError` and bilingual fr/en catalog. |
| `packages/orcia-core/src/orcia_core/rag/adapters/embedding_httpx.py` | Created | Async HTTPX adapters `HttpxOpenAiCompatibleEmbeddingAdapter` and `HttpxGeminiNativeEmbeddingAdapter` with strict validation of 1024 finite floats and secret masking. |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_records.py` | Modified | `LlmModelUsage` type and `usage` field in `AiModelMappingRecord`. |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_queries.py` | Modified | Support for `usage` column in read queries and `get_active_global_embedding_model_pg18` function. |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py` | Modified | Support for `usage`, auto-deactivation of previous global active embedding model, and `fallback_order` calculation. |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_governance.py` | Modified | `get_active_embedding_mapping()` method and `usage` filtering in `AiModelsHubService`. |
| `apps/api/src/orcia_api/schemas/ai_models_hub.py` | Modified | Pydantic v2 transport schemas with `usage: LlmModelUsage` field. |
| `apps/api/src/orcia_api/routers/_ai_models_helpers.py` | Modified | ORM/record -> transport schema conversion with `usage`. |
| `apps/api/src/orcia_api/routers/ai_models_hub.py` | Modified | `usage` filter parameter and propagation in POST/PATCH mutations. |
| `apps/api/src/orcia_api/errors/registry.py` | Modified | Registration of the 4 new RAG/embedding domain exceptions in `DOMAIN_ERROR_CLASSES`. |
| `apps/api/src/orcia_api/dependencies/portal_and_assistant.py` | Modified | Composition root `Depends` provider `get_embedding_port`. |
| `packages/api-client/openapi.json` | Modified | Synchronized OpenAPI 3.1 schema. |
| `packages/api-client/src/generated/schema.ts` | Modified | TypeScript types synchronized with `usage?: "chat" \| "embedding"`. |
| `packages/api-client/src/domains/aiModelsHub.ts` | Modified | `listAiModelMappings` method accepting optional `usage` parameter. |
| `apps/web/src/i18n/locales/ai_models_hub_labels.ts` | Modified | fr/en localization keys for `usageChat`, `usageEmbedding`, `activeEmbeddingBadge`, etc. |
| `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` | Modified | Chat / Embedding usage button selector with Anthropic disabling and effort hiding. |
| `apps/web/src/features/admin/ai-models/AiModelConfigModal.tsx` | Modified | `usage` state management and anti-Anthropic validation. |
| `apps/web/src/features/admin/ai-models/AiModelsMasterTable.tsx` | Modified | `Embedding (1024-dim)` badge, `★ Modèle d'embedding actif (global)` badge, and isolation of chat cognitive tier coverage bar. |
| `tests/unit/fakes/fake_embedding.py` | Created | Deterministic in-memory adapter `FakeDeterministicEmbeddingAdapter` producing 1024 dimensions. |
| `tests/unit/test_story_19_5_embedding_port_and_adapters.py` | Created | 8 unit tests with `httpx.MockTransport` (`$0`). |
| `tests/unit/test_migration_story_19_5_usage.py` | Created | Alembic migration upgrade/downgrade reversibility test. |
| `tests/unit/test_story_19_5_ai_models_usage_and_uniqueness.py` | Created | Domain governance and in-memory uniqueness tests. |
| `tests/integration/api/test_story_19_5_ai_models_usage_postgres18.py` | Created | Vertical integration test on real PostgreSQL 18 container via Testcontainers. |
| `apps/web/src/__tests__/story-19-5-ai-models-usage-and-active-embedding.test.tsx` | Created | 3 Vitest tests for UI interaction, Anthropic disabling, badge rendering, and reload. |

### 3.2 Verification Results and Test Coverage
- **Python Linting & Formatting**:
  - `.venv/bin/ruff check .`: `All checks passed!`
  - `.venv/bin/ruff format --check .`: `807 files already formatted`
- **Python Strict Typing**:
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: `Success: no issues found in 314 source files`
- **Hexagonal Architectural Boundaries (AD-19)**:
  - `.venv/bin/lint-imports`: `Contracts: 5 kept, 0 broken`
- **Python Tests & Coverage**:
  - `.venv/bin/pytest tests/unit/test_story_19_5* tests/unit/test_migration_story_19_5* tests/integration/api/test_story_19_5* --cov=orcia_core.ports.embedding --cov=orcia_core.rag.adapters.embedding_httpx --cov-fail-under=90`:
    - `11 passed in 30.68s`
    - Coverage on `ports/embedding.py`: `100%`
    - Coverage on `rag/adapters/embedding_httpx.py`: `96.21%` (threshold `>= 90%` met)
- **TypeScript & Web**:
  - `pnpm turbo run lint typecheck test --filter=@orcia/api-client --filter=@orcia/ui --filter=@orcia/web`:
    - `9 successful, 9 total` (102 tests passing in `apps/web`, 23 suites in `@orcia/ui`, 13 tests in `@orcia/api-client`)
    - Compliance with Direction C invariants (zero hex colors outside `tokens.css`, zero dead buttons).
