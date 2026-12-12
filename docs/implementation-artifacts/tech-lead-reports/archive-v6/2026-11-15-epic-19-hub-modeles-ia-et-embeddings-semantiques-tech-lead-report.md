# Tech Lead & Architecture Report — Epic 19: Reliable AI Model Hub, 0-Token Discovery, Real Connection Testing & Semantic Embeddings

- **Date**: 2026-11-15
- **Story / Sprint Key**: `epic-19` (`2026-11-15-epic-19-hub-modeles-ia-et-embeddings-semantiques`)
- **Capability(ies)**: `CAP-052`, `CAP-053`, `CAP-011`, `CAP-070`, `CAP-071`, `CAP-190` (creation) — classification: `doc`
- **Author / Context**: Winston (System Architect — BMAD) / Planning & Architecture for Epic 19 on branch `feat/epic-19-hub-modeles-ia-et-embeddings-semantiques`.
- **Associated Commits**: `cadrage-planification` (managed by the coordinator)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement

A thorough audit of the ORCIA codebase uncovered several technical debt items and structural anomalies affecting the AI Model Hub (`/settings/ai-models`), provider connectivity testing, and the vector search / RAG subsystem:
1. **Hardcoded & obsolete model identifiers (UI & Backend)**:
   - In `apps/web` (`settingsAiModelsPresets.ts`, `AiModelConfigModal.tsx`, `AiModelFormFields.tsx`, `platformSetupStore.tsx`), arbitrary identifiers (`samplePrimaryModel: "gemini-argon"` which does not exist, `claude-3-7-sonnet`, `gpt-4o`) are pre-filled in fields and suggested via pre-configured clickable chips.
   - On the backend, `orcia_core/orchestration/cognitive_router.py:L133-177` (`build_default_tier_mappings`) instantiates hardcoded default models, `orcia_core/bootstrap/workflow_bootstrap_seeds.py:L80-96` (`DEFAULT_LLM_MODEL_ENDPOINT_SEEDS`) injects fictional endpoints on Day 0, and `apps/api` contains references to default models (`model_name="gemini-argon"`).
2. **Simulated connection test with fake latency (GEMINI.md Rule 4 Violation)**:
   - `apps/api/src/orcia_api/routers/_ai_models_helpers.py:L69-104` delegates to `evaluate_welcome_llm_connection_test` (`assistant_llm_gemini_adapter.py:L158-238`), which performs purely offline syntactic validation and returns an artificial hardcoded latency (`18 ms` for localhost, `42 ms` for remote URLs). No real outbound network call is made to the provider to validate the API key and model existence.
3. **Lack of dynamic model discovery**:
   - The administrator must guess or manually copy-paste model names without any assistance or zero-token-cost dynamic querying of the provider's API.
4. **Non-semantic embedding vectors (Artificial SHA-256 hashing)**:
   - The current RAG system (`packages/orcia-core/src/orcia_core/rag/vector_and_ast.py:L19-36`, `compute_deterministic_halfvec_1024`) computes `halfvec(1024)` vectors via pseudo-random SHA-256 slicing. This calculation has zero semantic value.
   - Documents ingested into `kb_chunks.embedding` (migration `0008`) and RAG queries (`ontology_and_rag.py:L221`, `two_speed_search.py:L264`) use this pseudo-vector, distorting cosine similarity search (`<=>`) and RRF.
   - There is no embedding port (`EmbeddingPort`), no provider adapter for real embeddings, and no lifecycle management when switching models (incompatibility between vector spaces).

**Validated guiding principle (Romain, 2026-11-15)**:
Do NOT overhaul existing functional mechanisms (keep `LlmProtocolMode`, existing schemas, `httpx` without any third-party vendor SDK, and the enforced 1024 dimension). Change only what is necessary to make the Hub reliable, sovereign, and backed by genuine semantic models.

---

### 1.2 Exploration, GitNexus Impact Analysis & RAG Risk Mapping (D12)

#### GitNexus Impact Analysis (`direction: "upstream"`, `repo: "ORCIA"`)

| Analyzed Symbol | Type & File | Direct Callers (d=1) | GitNexus Risk | Impact Summary & Change Management |
| :--- | :--- | :---: | :---: | :--- |
| **`compute_deterministic_halfvec_1024`** | `Function`<br>`orcia_core/rag/vector_and_ast.py` | **7 direct** (13 total, 3 processes) | **HIGH** | Called by `chunk_ast_symbol`, `search_hybrid_rrf`, `index_confluence_parent_child`, `index_db_ddl_schema_only`, `index_git_ast_and_code_graph`, `index_jira_reference_issue`, `TwoSpeedFederatedSearchService.execute_search`, and routers `ontology_and_rag.py` / `portal_and_help.py`. **Must be completely removed from production code (D10)** and replaced by `EmbeddingPort` (production) or a deterministic fake under `tests/unit/fakes/` (CI). |
| **`DifferentiatedIncrementalIndexer`** | `Class`<br>`orcia_core/rag/indexer_and_rrf.py` | 4 direct (9 total) | LOW | Used by `rag_seeds.py`, `hybrid_rag_service.py`, `two_speed_search.py`, `docling_indexer.py`. Must receive `EmbeddingPort` to vectorize real chunks and reject ingestion without a configured model (D7). |
| **`HybridRagService` (cosine fallback)** | `Class`<br>`orcia_core/rag/hybrid_rag_service.py` | 2 direct (5 total) | LOW | Handles in-memory RRF and cosine fallback sorting. Must drop the call to `compute_deterministic_halfvec_1024` and consume the injected `EmbeddingPort`. |
| **`TwoSpeedFederatedSearchService`** | `Class`<br>`orcia_core/rag/two_speed_search.py` | 1 direct (1 total) | LOW | Used by `portal_and_help.py` (`GET /api/v1/search`). During blocking reindexing, RAG search is completely blocked with HTTP 503 RFC 9457 `ERR_RAG_REINDEX_IN_PROGRESS` (no Speed 1 lexical degraded mode allowed; intentional unavailability explicitly signaled). When no active model exists, returns `ERR_NO_ACTIVE_EMBEDDING_MODEL`. |
| **`build_default_tier_mappings`** | `Function`<br>`orcia_core/orchestration/cognitive_router.py` | 1 direct | LOW | Called by `CognitiveModelRouterService.__init__`. Must return an empty tuple `()` until a model has been configured by the administrator (D4). |
| **`DEFAULT_LLM_MODEL_ENDPOINT_SEEDS`** | `Const`<br>`orcia_core/bootstrap/workflow_bootstrap_seeds.py` | 0 direct (module property) | UNKNOWN | Must be purged (`()`) to ensure no fictional endpoint is seeded on Day 0 (D4). |
| **`evaluate_welcome_llm_connection_test`** | `Function`<br>`orcia_api/routers/assistant_llm_gemini_adapter.py` | 2 direct (3 total) | LOW | Called by `execute_model_connection_test` and `bootstrap_accostage.py`. Simulated validation with 18/42 ms latency must be completely removed (D3). Replaced by real network requests via `app.state.http_client`. |
| **`execute_model_connection_test`** | `Function`<br>`orcia_api/routers/_ai_models_helpers.py` | 1 direct | LOW | Called by `ai_models_hub.py:test_ai_model_connection`. Must orchestrate the chat test (`max_tokens=1`) or embedding test (1 dim-1024 call) with real network round-trip measurement in milliseconds. |
| **`AI_PROVIDER_PRESETS`** | `Const`<br>`apps/web/src/routes/settingsAiModelsPresets.ts` | UI components | UNKNOWN | Consumed by `AiModelConfigModal.tsx`, `AiModelFormFields.tsx`, `platformSetupStore.tsx`. Chips removed, fields cleared by default, informative placeholders per provider (D1). |

---

#### Exhaustive RAG Consumer Mapping & Risk Matrix (D12)

| Consuming Feature | Surface & Entry Points | Current Behavior | Epic 19 Impact & Risk | Mitigation Strategy & Guardrail |
| :--- | :--- | :--- | :---: | :--- |
| **My Assistant (`/assistant`)** | `POST /api/v1/assistant/three-speed/turn`<br>SSE `/turn-stream`<br>`assistant_workspace.py`<br>`assistant_llm_bridge.py` | Performs document search and cites `[S1]`, `[G1]`, `[O1]` sources. Fictional query vectorization. | **CRITICAL**<br>Hallucination or crash if embeddings are missing or reindexing. | **D7 & D9**: My Assistant is **completely blocked** until an embedding model is configured (explicit banner + link to `/settings/ai-models` + input area and send button disabled, on Day 0 and after deletion). My Assistant is **completely blocked** during reindexing, displaying progress `%` with input disabled. Harmonized RFC 9457 errors `ERR_NO_ACTIVE_EMBEDDING_MODEL` and `HTTP 503 ERR_RAG_REINDEX_IN_PROGRESS`. |
| **Direct RAG Search** | `POST /api/v1/ontology-rag/rag/search`<br>`ontology_and_rag.py:L204-261` | Vectorizes the query via `compute_deterministic_halfvec_1024` and queries `kb_chunks`. | **HIGH**<br>Inconsistent queries if vector spaces are mixed. | Immediate rejection with harmonized error `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` if no active embedding model is configured; immediate rejection with `HTTP 503 ERR_RAG_REINDEX_IN_PROGRESS` (with `%` progress) throughout reindexing, with no lexical degraded fallback (intentional unavailability, explicitly reported). Real vectorization via `EmbeddingPort` in normal operation. |
| **Federated Search `⌘K` (2-Speed)** | `GET /api/v1/search`<br>`TwoSpeedFederatedSearchService`<br>`portal_and_help.py` | Lexical V1 (`tsvector`) + semantic V2 (halfvec 1024 SHA-256 + cosine). | **MEDIUM**<br>Risk of vector inconsistency or orphan calls. | During reindexing, all RAG semantic search is blocked with HTTP 503 `ERR_RAG_REINDEX_IN_PROGRESS` with `%` and no V1 lexical degraded mode (intentional unavailability). When no active embedding model exists, the endpoint formally returns `ERR_NO_ACTIVE_EMBEDDING_MODEL`. |
| **Document Ingestion & Chunks** | `DifferentiatedIncrementalIndexer`<br>`worker-indexing` (`docling_indexer.py`)<br>`POST /api/v1/ontology-rag/rag/index-db-ddl` | Generates Confluence, Jira, Markdown, PDF, and DDL chunks with SHA-256 hash. | **CRITICAL**<br>Index corruption if ingested without a model. | **D7 & D9**: Complete blocking of document ingestion when no active embedding model exists: neither vector chunks nor BM25 lexical index entries are inserted into PostgreSQL, and the source transitions to `AWAITING_EMBEDDING_MODEL` (`ERR_NO_ACTIVE_EMBEDDING_MODEL`). During reindexing (D9), new syncs and ingestions are automatically suspended and queued (`rag_reindexing_pending_ingestions`). |
| **Workspace Sources & Freshness Engine (Epic 18)** | `/workspaces/$wsId/sources`<br>`workspace_datasources.py`<br>`source_freshness_reconciler.py` | Triggers `DatasourceSyncRequested` syncs via the Outbox. | **HIGH**<br>Worker error loops if model is missing. | The reconciler verifies the presence of an active embedding model before emitting sync events for `DOCUMENT_KB` / `WORK_TRACKER` sources. |
| **Code Graph / GitNexus (Epic 18)** | `SOURCE_CODE`<br>`codegraph_indexer.py`<br>`codegraph-mcp` | Deterministic AST indexing and GitNexus graph without embeddings. | **CONTROLLED (OUT OF SCOPE, D11)** | Code Graph is NOT blocked. Its chunks have `embedding = NULL`, are excluded from the vector branch (`WHERE embedding IS NOT NULL`), and continue working for AST/CPG exploration. |
| **Day 0 Wizard & Bootstrap** | `/bootstrap`<br>`bootstrap_accostage.py`<br>`durable_wizards.py` | Tests RAG reciprocity with simulation and fictional seeds. | **HIGH**<br>Boot failure if checks expect seeds. | Replace fictional seeds with real input of one chat model + one embedding model (D4), verified by real testing (D3), with validation after `pnpm db:reset`. |
| **Existing E2E & Unit Test Suites** | `test_hybrid_rag_and_tripartite.py`<br>`02-assistant-streaming-and-folders.spec.ts` | Assume operational RAG using SHA-256 hashing without a model. | **HIGH**<br>CI test breakage when removing the SHA-256 function. | Inject a `FakeDeterministicEmbeddingAdapter` under `tests/unit/fakes/` (recorded deterministic vectors, `$0` LLM), strictly complying with AD-17. |

---

### 1.3 Refactoring Opportunities & Line-Count Control

1. **Extraction of `EmbeddingPort` in `packages/orcia-core/src/orcia_core/ports/embedding.py`**:
   - Pure `Protocol` interface: `async def embed_texts(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]`, `async def embed_query(self, text: str) -> tuple[float, ...]`, `property dimension -> int (1024)`.
   - Zero third-party vendor SDKs: exclusive use of shared `httpx.AsyncClient` (`app.state.http_client`).
2. **Unified Protocol Adapters (`orcia_core/rag/adapters/`)**:
   - `OpenAiCompatibleEmbeddingAdapter`: handles OpenAI, Mistral, Ollama, vLLM, and Text Embeddings Inference (TEI) on `/v1/embeddings` with standard payload `{"input": [...], "model": "..."}` and optional `"dimensions": 1024` parameter when supported. For Ollama, prefers `/v1/embeddings` or `/api/embed` (the legacy deprecated `/api/embeddings` is strictly banned).
   - `GeminiNativeEmbeddingAdapter`: handles Google Gemini on `:batchEmbedContents` with payload `{"requests": [{"model": "...", "content": {"parts": [{"text": "..."}]}, "outputDimensionality": 1024}]}`.
   - Anthropic provider excluded: since it offers no native embeddings API, Anthropic is formally excluded from embedding usage.
3. **File Line-Count Control**:
   - `AiModelFormFields.tsx` (317 lines): removing chips and presets will bring it below 250 lines.
   - `assistant_llm_gemini_adapter.py`: removing the offline simulation (`evaluate_welcome_llm_connection_test`) lightens the file.
   - Creation of focused modules under 300 lines: `embedding_ports.py`, `embedding_adapters.py`, `ai_models_discovery.py`, `rag_reindexing_job.py`.

---

## 2. Implementation Plan & Architecture

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)

- **Alembic Migration**: `infra/migrations/versions/20261115_2100_epic_19_embedding_model_id_and_reindex_state.py` (or timestamped sequential numbering).
  - **Expand $\rightarrow$ SQL Backfill $\rightarrow$ Contract** pattern:
    1. Add `embedding_model_id` column (`UUID`, nullable, foreign key to `workspace_llm_tier_mappings.id` ON DELETE SET NULL) on `kb_chunks`.
    2. Add `usage` column (`VARCHAR(32)`, default `'chat'`, values `'chat'` or `'embedding'`) on `workspace_llm_tier_mappings`.
    3. Add `rag_reindexing_jobs` table (`id UUIDv7 PK`, `target_model_id UUID FK`, `status VARCHAR(32)` `IN_PROGRESS | COMPLETED | FAILED`, `total_chunks INT`, `processed_chunks INT`, `started_at TIMESTAMPTZ`, `completed_at TIMESTAMPTZ`, `error_message TEXT`).
    4. **Raw SQL Backfill**: set `kb_chunks.embedding` to `NULL` for all existing rows (which came from non-semantic SHA-256 hashing) to enforce the "awaiting semantic reindexing" status. Code graph chunks (Epic 18) keep their embedding-less status.
  - Systematic `upgrade()` and `downgrade()` reversibility unit test in `tests/unit/test_migration_epic_19.py`.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)

1. **Embedding Port (`packages/orcia-core/src/orcia_core/ports/embedding.py`)**:
   - Definition of the `EmbeddingPort(Protocol)` contract.
   - Immutable data models: `EmbeddingResult`, `EmbeddingModelMetadata`.
2. **Pure HTTPX Adapters (`packages/orcia-core/src/orcia_core/rag/adapters/`)**:
   - `HttpOpenAiEmbeddingAdapter` (`/v1/embeddings`, Bearer token, header or `dimensions: 1024` parameter when supported; also handles Ollama via `/v1/embeddings` or `/api/embed`).
   - `HttpGeminiEmbeddingAdapter` (`:batchEmbedContents`, API key as parameter or header, `outputDimensionality: 1024`).
   - Anthropic provider excluded from embedding usage.
   - Immediate rejection of any response whose vector dimension differs from 1024 (`ERR_EMBEDDING_DIMENSION_MISMATCH`).
3. **Permanent removal of SHA-256 hashing**:
   - Removal of `compute_deterministic_halfvec_1024` in `vector_and_ast.py`.
   - Update of `DifferentiatedIncrementalIndexer` and `HybridRagService` to consume `EmbeddingPort`.
4. **Blocking Reindexing Dramatiq Job (`apps/worker/src/orcia_worker/actors/rag_reindexer.py`)**:
   - `reindex_workspace_rag_corpus(target_model_id: str)` actor: idempotent, batched in groups of 50 chunks, persisting progress in `rag_reindexing_jobs`.
   - Failure recovery mechanism with backoff.

### 2.3 Backend API, Security & Contracts Layer (`apps/api/`, `packages/api-client/`)

1. **0-Token Dynamic Model Discovery (`GET /api/v1/settings/ai-models/discover`)**:
   - Parameters: `endpoint_uri`, `provider_slug`, `api_key` (or secret reference), `auth_mode`.
   - Calls `GET /v1/models` (OpenAI, Mistral, vLLM, TEI), `GET /api/tags` (Ollama), or `GET /v1beta/models` (Gemini with `supportedGenerationMethods` filter).
   - Returns a list of model identifiers classified by type (chat vs embedding) without ever returning an API key.
   - Strict `is_safe_llm_endpoint_url` anti-SSRF guard.
2. **Real Connection Test (`POST /api/v1/settings/ai-models/mappings/{id}/test` and `POST /api/v1/settings/ai-models/test-direct`)**:
   - `chat` mode: sends an ultra-short completion (`max_tokens=1`, prompt `"ping"`). Validates key authenticity and model existence.
   - `embedding` mode: sends an embedding request on a short text (`"test"`), verifies `len(embedding) == 1024`.
   - Measures real network round-trip latency (`time.perf_counter()`).
   - Declarative translation of provider HTTP 401/403/404/429 errors into localized RFC 9457 envelopes.
3. **RAG State Guards**:
   - `verify_rag_readiness` middleware or dependency: raises `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` if no embedding model is configured (including on Day 0 after `pnpm db:reset`); raises `HTTP 503 ERR_RAG_REINDEX_IN_PROGRESS` with `%` progress if a recalculation is running (with no lexical degraded mode).
4. **Removal of hardcoded values**:
   - `build_default_tier_mappings` emptied by default.
   - `DEFAULT_LLM_MODEL_ENDPOINT_SEEDS` emptied by default.
   - `model_name` required without any magic default value.

### 2.4 User Interface & Experience (`apps/web/`, `packages/ui/`)

1. **Configuration Modal (`AiModelConfigModal.tsx` & `AiModelFormFields.tsx`)**:
   - `primaryModel` and `fallbackModel` fields initialized to empty string `""`.
   - Contextual placeholders by provider:
     - Mistral: `e.g.: mistral-large-latest` / `e.g.: mistral-embed`
     - Ollama / vLLM: `e.g.: llama3.2` / `e.g.: bge-m3`
     - OpenAI / Gemini / Anthropic: `Exact identifier published by the provider`
   - Quick chips removed.
   - Refresh button / 0-token dynamic discovery combobox: filterable dropdown of models returned by the provider API, always allowing free-form manual entry.
   - Usage type selector: `Usage: Chat & Reasoning` or `Usage: Semantic Embeddings (RAG)`.
2. **Master Models Table (`AiModelsMasterTable.tsx`)**:
   - "Usage" column (`Chat` vs `Embedding 1024-dim`).
   - Warning badge when no embedding model is active on the platform.
3. **My Assistant (`InboxFeaturePanel.tsx` / `AssistantSpeedSelectorAndStreamView.tsx`)**:
   - If no active embedding model is configured: My Assistant is **completely blocked** (persistent banner with direct link to `/settings/ai-models` + physical disabling of the input area and prompt send button). The Day 0 onboarding flow also guides the administrator toward this configuration.
   - If reindexing is in progress: My Assistant is **completely blocked** (banner with progress bar and dynamic percentage + physical disabling of prompt input and sending until recalculation completes).

---

### 2.5 Breakdown of the 7 User Stories of Epic 19 & Dependency Matrix

To minimize conflicts and allow incremental, regression-free development:
- **Story 19.1**: Independent, purely frontend (empty fields, placeholders, removal of hardcoded chips).
- **Story 19.2**: 0-token discovery on the API and combobox on the UI (depends on 19.1).
- **Story 19.5**: Definition of the `usage` attribute, `EmbeddingPort`, and HTTPX adapters (required for the embedding test and migration).
- **Story 19.3**: Real connectivity test for chat (`max_tokens=1`) and embedding (dim 1024) (depends on 19.5 for the embedding branch).
- **Story 19.4**: Removal of backend hardcoded model names + empty tier mappings + Day 0 (independent or after 19.3).
- **Story 19.6**: Alembic migration, complete removal of SHA-256 hashing in prod, no-model blocks D7/D10/D11 (depends on 19.5).
- **Story 19.7**: Full blocking reindexing, persisted progress, and Assistant/search locks (depends on 19.6).

```mermaid
flowchart TD
    US19_1["Story 19.1: UI Modal (Empty Fields & Placeholders)"]
    US19_2["Story 19.2: 0-Token Discovery & Combobox"]
    US19_5["Story 19.5: Hub Embedding Usage, EmbeddingPort & HTTPX Adapters"]
    US19_3["Story 19.3: Real Chat & Embedding (Dim 1024) Connection Test"]
    US19_4["Story 19.4: Removal of Backend Hardcoded Names & Clean Day 0"]
    US19_6["Story 19.6: Alembic Migration, Hash Removal & No-Model Blocking"]
    US19_7["Story 19.7: Idempotent Blocking Reindexing & Assistant Locks"]

    US19_1 --> US19_2
    US19_2 --> US19_3
    US19_5 --> US19_3
    US19_5 --> US19_6
    US19_4 --> US19_6
    US19_6 --> US19_7
```

---

## 3. Summary of Changes & Results (Post-Planning)

### 3.1 Files Modified & Created for Epic 19 Scoping

| File | Type | Summary Description |
| :--- | :---: | :--- |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-15-epic-19-hub-modeles-ia-et-embeddings-semantiques-tech-lead-report.md` | Created | Long-lived Tech Lead architecture and impact analysis report (this document). |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` | Modified | Added architecture decision **AD-24** (Reliable Hub, 0-token discovery, real test, `EmbeddingPort`, hash removal, reindexing); amended **AD-8** (real embeddings) and **AD-16** (real Day 0 invariants). |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md` | Modified | Updated § 3.4.2 (RAG & embeddings) and § 3.6 / § 2 (model gateway and Hub) formally referencing AD-24. |
| `docs/planning-artifacts/epics.md` | Modified | Added `## Epic 19` section detailing the 7 User Stories (19.1 to 19.7) with 5-layer AD-17 acceptance criteria and updated the FR Coverage Map. |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Declared `epic-19: backlog` and keys `19-1` through `19-7` with status `backlog`. |
| `docs/product/capabilities.yaml` | Modified | Added capability **`CAP-190`** (`status: planned`, `origin: epic`, `origin_ref: epic-19`). |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Registered the report entry in the official index. |
| `apps/web/src/generated/orciaSiteManifest.ts` | Synced | Synchronized manifest reflecting AD-24 and the new Tech Lead report. |
| `docs/site-catalog/index.html` & `dist/orcia-site/index.html` | Synced | Synchronized standalone static site. |

---

### 3.2 Planning Guardrail Results

- **Architecture decision check (`lint_spine.py`)**:
  - AD-24 inserted with full compliance for mandatory fields `binds`, `prevents`, `rule`.
  - Strict monotonicity of identifiers (`AD-1` to `AD-24`).
  - Zero placeholders (`TODO`, `TBD`, `FIXME`, `{token}`).
  - Automated result: `{"total_findings": 0, "findings": []}`.
- **Capabilities registry check (`capabilities_registry.py` / `site:check`)**:
  - `CAP-190` declared with complete required fields (`id`, `title`, `origin: epic`, `origin_ref`, `status: planned`).
  - 100% route and router coverage maintained (`0` errors).
- **Git branch compliance check**:
  - Active branch verified: `feat/epic-19-hub-modeles-ia-et-embeddings-semantiques` (no switch to main).
  - Zero unrequested commits performed by the architect subagent.
