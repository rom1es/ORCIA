## Epic 19: Reliable AI Models Hub, 0-Token Discovery, Real Connectivity Testing & Semantic Embeddings (AD-24)

Eliminate any illusion of AI model readiness by automatically discovering available models at zero token spend (`$0`), cleaning up the UI modal (contextual dynamic placeholders without misleading hardcoded chips), executing real connectivity tests (chat `max_tokens=1` and strict 1024-dimension validation for embeddings) with real latency measurement and granular RFC 9457 error reporting, completely purging the backend and Day 0 bootstrap of any hardcoded proprietary model name, integrating the embedding role into the Hub with a single GLOBAL model, permanently replacing SHA-256 hashing in production with real vector embeddings via HTTPX `EmbeddingPort` while explicitly blocking all indexing (neither chunks nor BM25) and Assistant without an active model (`ERR_NO_ACTIVE_EMBEDDING_MODEL`), ensuring blocking idempotent reindexing with total blocking of RAG search (HTTP 503 RFC 9457 `ERR_RAG_REINDEX_IN_PROGRESS` with progress, zero degraded lexical fallback), total blocking of My Assistant (banner with % and disabled input) and queuing of new ingestions, and strictly keeping GitNexus Codegraph at 0 tokens outside the embeddings scope (`AD-8`, `AD-10`, `AD-16`, `AD-24`, `CAP-190`, `FR-14`, `FR-18`, `FR-23`, `FR-28`, `FR-31`, `FR-33`).

### Story 19.1: Connect Model UI Modal — Empty Fields, Dynamic Per-Provider Placeholders & Removal of Hardcoded Chips (D1)

As a Platform Administrator / AI Lead (`Karim UJ-9`),
I want the model add/edit modal to start with completely empty text fields, contextual placeholders tailored to the selected provider, and zero hardcoded suggestion chips,
So that the interface never suggests models potentially absent from enterprise infrastructure and enforces explicit configuration or dynamic discovery (`AD-24.1`, `FR-31`, `UX-DR1`, `UX-DR2`).

**Dependencies:** None (standalone frontend, mockable).
**References:** `AD-24.1`, `FR-31`, `UX-DR1`, `UX-DR2`.
**Known impacted files:** `apps/web/src/features/settings/components/AiModelModal.tsx`, `apps/web/src/features/settings/components/AiModelForm.tsx`, `apps/web/src/i18n/locales/{fr,en}.ts`.
**Existing tests to adapt:** `apps/web/src/features/settings/__tests__/AiModelModal.test.tsx`, `tests/unit/test_codebase_architectural_anti_patterns_audit.py`.

**Acceptance Criteria:**

**Given** the `AiModelModal` (`OrciaDialog`) modal opened when clicking `+ Connect a model`
**When** the user observes the initial state of the fields
**Then** the `model_name` and `base_url` fields are strictly empty (`value === ""` with no residual prefill or hidden default), and no hardcoded model chip (`gpt-4o`, `claude-3-5-sonnet`, `mistral-large`, `nomic-embed-text`) is rendered in the DOM (`AD-24.1`).

**Given** successive selection of provider radio tiles (`Ollama / vLLM`, `Mistral`, `OpenAI`, `Anthropic`, `Google Gemini`, `Custom OpenAI-compatible`)
**When** the user switches providers
**Then** the placeholders for `base_url` and `model_name` dynamically adapt (e.g., Ollama: `http://localhost:11434` / `llama3.2:latest`, OpenAI: `https://api.openai.com/v1` / `gpt-4o-mini`, Custom: `https://my-internal-llm.corp/v1`), while labels and microcopy come from the typed `i18n` dictionary (zero hardcoded French text in JSX).

**Given** the 5 validation layers of `AD-17`
**When** test suites run
**Then** Layer 1 (Vitest) tests provider switching, initial emptiness, and absence of hardcoded chips; Layer 3 validates the `0-diff` OpenAPI 3.1 contract; Layer 5 (Playwright) verifies accessible mounting and zero visual regression (`zero-dead-buttons-and-silent-catches-audit.test.tsx`).

---

### Story 19.2: 0-Token Dynamic Model Discovery (`GET /models`), Filterable Combobox & Free-Text Entry (D2)

As a Platform Administrator (`Karim UJ-9`),
I want the Hub to automatically query provider metadata to list actually available models without spending inference tokens (`$0`), and provide a filterable combobox with free-text input,
So that I can immediately select a verified model on my local or remote instance without risking typos (`AD-24.2`, `FR-31`, `NFR-PERF-1`, `NFR-OBS-1`).

**Dependencies:** Independent from the embedding backend (requires discovery endpoint on `apps/api` and combobox component on `apps/web`).
**References:** `AD-24.2`, `FR-31`, `NFR-PERF-1`, `NFR-OBS-1`.
**Known impacted files:** `apps/api/src/orcia_api/routers/ai_models.py`, `apps/api/src/orcia_api/schemas/ai_models.py`, `packages/orcia-core/src/orcia_core/llm/discovery.py`, `apps/web/src/features/settings/components/AiModelDiscoveryCombobox.tsx`.
**Existing tests to adapt:** `tests/unit/test_ai_models_router.py`, `apps/web/src/features/settings/__tests__/AiModelModal.test.tsx`.

**Acceptance Criteria:**

**Given** a URL and/or API key entered for a provider (`Ollama`, `Mistral`, `OpenAI`, `Anthropic`, `vLLM`, or compatible)
**When** the `Discover models` button or trigger is invoked (`GET /api/v1/settings/ai-models/discover?provider={provider}&base_url={url}`)
**Then** the backend API performs a non-blocking asynchronous network call (`httpx.AsyncClient`) to the provider's standard metadata endpoint (`GET /api/tags` for Ollama, `GET /v1/models` for OpenAI/Mistral/vLLM) without sending any inference prompt (`0 LLM tokens consumed`, `$0` cost), with a strict timeout of `3,000 ms` and anti-SSRF validation (`is_safe_llm_endpoint_url`).

**Given** a successful response from the discovery endpoint
**When** the list of models is returned to the frontend
**Then** the `model_name` field becomes a filterable combobox with instant text search, displaying the returned real identifiers (with context badge or tag if available), while preserving the ability to freely enter an unlisted identifier (fallback mode if the `/models` endpoint is restricted).

**Given** a network failure or access denial on the discovery endpoint (e.g., corporate proxy blocking `GET /models` or key lacking metadata read permission)
**When** the discovery request fails
**Then** a non-blocking notification informs the user without blocking the form, and the `model_name` field falls back to standard free-text input without losing already entered data.

---

### Story 19.3: Real Connection Test Chat (`max_tokens=1`) & Embeddings (Dim 1024 Validation), Real Latency & RFC 9457 Errors (D3)

As a Platform Administrator / AI Lead (`Karim UJ-9`),
I want to test the real connectivity of each model with a verified minimal call (chat `max_tokens=1` or embedding on a test string with 1024-dimension verification), measure real round-trip latency, and receive a precise RFC 9457 error diagnostic on failure,
So that no model labeled "Operational" is actually silent, throttled, or misdimensioned (`AD-24.3`, `FR-14`, `FR-18`, `FR-31`, `NFR-OBS-1`, `NFR-TEST-1`).

**Dependencies:** Depends on Story 19.5 for validation of embedding models via `EmbeddingPort`.
**References:** `AD-24.3`, `FR-14`, `FR-18`, `FR-31`, `NFR-OBS-1`.
**Known impacted files:** `apps/api/src/orcia_api/routers/ai_models.py`, `packages/orcia-core/src/orcia_core/llm/connection_test.py`, `packages/orcia-core/src/orcia_core/llm/errors.py`, `apps/web/src/features/settings/components/AiModelConnectionTestButton.tsx`.
**Existing tests to adapt:** `tests/unit/test_ai_model_connection_test.py`, `tests/integration/test_ai_models_api_pg18.py`.

**Acceptance Criteria:**

**Given** a registered or in-progress chat / reasoning model
**When** the user triggers the connection test (`POST /api/v1/settings/ai-models/mappings/{id}/test` or `POST /test-connection`)
**Then** the backend sends a real minimal inference request (`max_tokens=1`, prompt `"ping"`) via non-blocking `httpx.AsyncClient`, measures exact round-trip time in milliseconds (`latency_ms`), and validates `OPERATIONAL` status only if HTTP status is 200 and a valid token is returned.

**Given** a model with usage `embedding` (cf. Story 19.5)
**When** the user triggers its connection test
**Then** the backend submits a test string (`"orcia connection test"`) to the embeddings API via `EmbeddingPort`, verifies that the returned vector contains exactly **1024 dimensions** of finite float type (`len(vector) == 1024` and all finite numbers), and rejects with `HTTP 422 ERR_EMBEDDING_DIMENSION_MISMATCH` if the dimension differs from 1024 (e.g., 768 or 1536), stating both the observed and required dimensions.

**Given** an error during the connection test (401/403 authentication, 404 model not found, 429 rate limit, timeout, or unreachable URL)
**When** the test fails
**Then** the API returns an enriched **RFC 9457 Problem Details** envelope (`error_code`, `status`, `detail`, `remediation_hint`, `raw_provider_status`, `trace_id`), without masking the error in a fake `200 OK`, and the Hub displays `ERROR` status with the actionable explanation in the UI.

---

### Story 19.4: Complete Removal of Backend Hardcoded Model Names, Empty Tier Mappings & Clean Day 0 Bootstrap (D4)

As a Developer / Platform Engineer (`Karim UJ-9`),
I want the backend, constants, seed scripts, and Day 0 bootstrap to be completely purged of any hardcoded proprietary model names and tier mappings to be initialized empty,
So that ORCIA starts in a neutral, sovereign, governed state without assuming available subscriptions or models in the deployment infrastructure (`AD-24.4`, `FR-28`, `FR-31`, `NFR-ISO-1`).

**Dependencies:** None (standalone backend / seeds).
**References:** `AD-24.4`, `FR-28`, `FR-31`.
**Known impacted files:** `packages/orcia-core/src/orcia_core/llm/constants.py`, `packages/orcia-core/src/orcia_core/llm/service.py`, `packages/orcia-core/src/orcia_core/bootstrap/seeder.py`, `infra/scripts/maintenance/09_reset_db_first_boot.py`, `apps/api/src/orcia_api/routers/ai_models.py`.
**Existing tests to adapt:** `tests/unit/test_ai_models_seeds.py`, `tests/integration/test_reset_db_first_boot.py`, `tests/unit/test_codebase_architectural_anti_patterns_audit.py`.

**Acceptance Criteria:**

**Given** the source code of `packages/orcia-core` and `apps/api`
**When** a global search (grep / static audit) is executed on seed constants
**Then** `DEFAULT_LLM_MODEL_ENDPOINT_SEEDS` and `build_default_tier_mappings` no longer contain any hardcoded proprietary model name (`gpt-4o`, `claude-3-5-sonnet`, `mistral-large`, `nomic-embed-text`), and every hardcoded value is replaced with empty structures or configurable templates (`AD-24.4`).

**Given** a Day 0 database reset via `pnpm db:reset` (`09_reset_db_first_boot.py --apply`)
**When** the initial state of the model and tier tables is verified via SQL `SELECT`
**Then** the `workspace_llm_tier_mappings` table is initialized with `0` mappings or unassigned mappings (`model_id IS NULL`), and the Day 0 state is preserved without phantom model injection.

**Given** a first boot or Day 0 reset via `pnpm db:reset` (`09_reset_db_first_boot.py --apply`)
**When** the administrator logs in and accesses the platform or Cockpit
**Then** the welcome wizard / Day 0 onboarding journey explicitly guides the administrator to mandatory embedding model configuration in `/settings/ai-models`, and My Assistant immediately shows a persistent warning banner with complete disabling of the input field and message sending as long as no embedding model has been configured and validated (`AD-16`, `AD-24.6`).

**Given** an attempt to invoke a tier or workflow while no model is mapped
**When** the LLM engine attempts to resolve the model for a given tier
**Then** it immediately raises `ERR_TIER_MODEL_NOT_CONFIGURED` with an RFC 9457 envelope guiding the user to `/settings/ai-models` to configure the missing model, without silently attempting calls to non-existent endpoints.

---

### Story 19.5: Embedding Usage in the Models Hub, Hexagonal Port `EmbeddingPort` & HTTPX Adapters (D5, D6)

As a Tech Lead / Architect (`Winston`),
I want to declare the `embedding` role in the AI Models Hub, enforce selection of a **single GLOBAL embedding model** for the instance, and route requests via a decoupled hexagonal port `EmbeddingPort` with HTTPX adapters,
So that semantic vector generation relies on a standardized interface with zero vendor SDKs or proprietary coupling (`AD-8`, `AD-24.5`, `AD-24.6`, `FR-23`, `FR-31`).

**Dependencies:** Precedes Story 19.3 (embedding part), Story 19.6, and Story 19.7.
**References:** `AD-8`, `AD-24.5`, `AD-24.6`, `FR-23`, `FR-31`, `AD-19`.
**Known impacted files:** `packages/orcia-kernel/src/orcia_kernel/ports.py` (or `packages/orcia-core/src/orcia_core/rag/ports.py`), `packages/orcia-core/src/orcia_core/rag/adapters/embedding_httpx.py`, `apps/api/src/orcia_api/schemas/ai_models.py`, `packages/orcia-core/src/orcia_core/llm/models.py`.
**Existing tests to adapt:** `tests/unit/test_embedding_port.py`, `tests/unit/test_ai_models_schemas.py`.

**Acceptance Criteria:**

**Given** model management in `/settings/ai-models`
**When** a model is configured or edited
**Then** a usage selector lets the user declare its role: `chat_reasoning`, `embedding`, or `both`; and a strict `is_primary_embedding: true` flag guarantees that exactly **one active embedding model** is designated at the GLOBAL level of the ORCIA instance (`AD-24.5`). If a new model is designated as primary, the old one is automatically switched to inactive for embedding.

**Given** the hexagonal contract `EmbeddingPort`
**When** a call to `embed_texts(texts: list[str]) -> list[list[float]]` or `embed_query(query: str) -> list[float]` is executed
**Then** the call goes through an HTTPX adapter (`HttpxEmbeddingAdapter`) with zero third-party SDKs (`openai`, `anthropic`, `litellm`), natively covering:
- `gemini_native` via `:batchEmbedContents` with the mandatory parameter `output_dimensionality=1024`;
- `openai_compatible` via `/v1/embeddings` passing `dimensions=1024` when supported by the model (OpenAI `text-embedding-3`, TEI, vLLM);
- Ollama preferring its OpenAI-compatible standard endpoint `/v1/embeddings` or native `/api/embed` (the old deprecated `/api/embeddings` endpoint being formally banned);
- and formally excluding the `Anthropic` provider which offers no native embeddings API;
while strictly verifying that the dimension of every returned vector is exactly 1024 (rejected via `ERR_EMBEDDING_DIMENSION_MISMATCH` otherwise) and raising `ERR_EMBEDDING_GENERATION_FAILED` on HTTP network errors (`AD-24.4`, `AD-24.6`).

**Given** the `lint-imports` architectural check
**When** dependency ordering is audited
**Then** `EmbeddingPort` resides in the hexagonal core with zero imports of `fastapi`, `sqlalchemy`, or external SDKs, strictly complying with `AD-19`.

---

### Story 19.6: Alembic Migration, Complete Removal of Production SHA-256 Hashing & Blocking Without a Model (D7, D8, D10, D11)

As a Tech Lead / Backend Developer (`Amelia`),
I want to run the Alembic schema migration, permanently remove any fallback to SHA-256 pseudo-hashing in production runtime, and immediately block any source indexing if no embedding model is configured,
So that ORCIA RAG never stores dummy vectors again and guarantees genuine end-to-end vector semantics (`AD-8`, `AD-24.7`, `AD-24.8`, `AD-24.10`, `AD-24.11`, `FR-23`).

**Dependencies:** Depends on Story 19.5 (`EmbeddingPort` required). Precedes Story 19.7.
**References:** `AD-8`, `AD-24.7`, `AD-24.8`, `AD-24.10`, `AD-24.11`, `FR-23`.
**Known impacted files:** `infra/migrations/versions/0019_add_embedding_model_metadata.py`, `packages/orcia-core/src/orcia_core/rag/service.py`, `packages/orcia-core/src/orcia_core/rag/indexer.py`, `packages/orcia-core/src/orcia_core/rag/vector.py` (or moving `compute_deterministic_halfvec_1024` to `tests/unit/fakes/`).
**Existing tests to adapt:** `tests/unit/test_rag_service.py`, `tests/unit/test_differentiated_indexer.py`, `tests/integration/test_rag_pipeline_pg18.py`.

**Acceptance Criteria:**

**Given** Alembic migration `0019` (or next sequential number)
**When** the migration is applied via `.venv/bin/alembic upgrade head`
**Then** it adds embedding traceability metadata columns on `kb_chunks` (`embedding_model_id UUID REFERENCES workspace_llm_tier_mappings(id)`, `embedding_generated_at TIMESTAMP`) with `upgrade()` and `downgrade()` clauses tested under PostgreSQL 18 `testcontainers` (`AD-24.7`).

**Given** the production runtime of `packages/orcia-core/rag`
**When** the differential indexer processes documents or chunks
**Then** the pseudo-hash function `compute_deterministic_halfvec_1024` is completely eliminated from production application code and moved exclusively under `tests/unit/fakes/fake_embeddings.py` for offline unit tests (`AD-24.8`).

**Given** a document source whose indexing is triggered while no embedding model is configured or validated (`is_primary_embedding = true` absent, whether on Day 0 after `pnpm db:reset` or following deletion of a model)
**When** `DifferentiatedIncrementalIndexer` or `POST /api/v1/workspaces/{ws_id}/datasources/{id}/sync` runs
**Then** ingestion is completely blocked with emission of the harmonized error `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` (no chunk is inserted into `kb_chunks`, no BM25 lexical index is generated: zero chunks without vectors, zero state corruption), and the source transitions to `AWAITING_EMBEDDING_MODEL` status (`AD-24.6`).

**Given** the absence of an active embedding model (`is_primary_embedding = true` absent, on Day 0 after `pnpm db:reset` or after deleting/disabling a model)
**When** a user accesses My Assistant in the Cockpit or submits a direct RAG search query
**Then** RAG search immediately returns the RFC 9457 envelope with the harmonized error code `ERR_NO_ACTIVE_EMBEDDING_MODEL`, and My Assistant is completely blocked: a persistent banner indicates that the embedding model is missing with a direct action link to `/settings/ai-models`, and the text input field as well as the send button are materially disabled (`disabled = true`, no prompt submission possible) (`AD-24.6`).

**Given** code exploration and analysis via Codegraph / GitNexus
**When** a `SOURCE_CODE` source is synced with `codegraph_enabled = true`
**Then** GitNexus sovereignly generates its deterministic AST symbol graph at `0 LLM tokens`, strictly independent of the RAG textual embeddings pipeline (`AD-24.11`).

---

### Story 19.7: Idempotent Blocking Reindexing, Progress Tracking & Assistant/Search Locking (D9, D12)

As a Platform Administrator / AI Lead (`Karim UJ-9`),
I want to trigger a blocking, idempotent global reindexing upon registering or changing the embedding model, track its progress, and completely lock vector search and the assistant without degraded mode,
So that no inconsistent cosine similarity calculation is ever executed between vector spaces of different models (`AD-24.7`, `FR-23`, `FR-31`, `FR-33`).

**Dependencies:** Depends on Story 19.5 and Story 19.6.
**References:** `AD-24.7`, `FR-23`, `FR-31`, `FR-33`, `NFR-REL-1`, `NFR-OBS-1`.
**Known impacted files:** `packages/orcia-core/src/orcia_core/rag/service.py`, `packages/orcia-core/src/orcia_core/rag/reindex.py`, `apps/api/src/orcia_api/routers/rag.py`, `apps/web/src/features/settings/components/AiModelReindexProgressModal.tsx`, `apps/web/src/features/cockpit/components/ChatAssistantInput.tsx`.
**Existing tests to adapt:** `tests/unit/test_rag_reindexing.py`, `tests/integration/test_rag_reindexing_pg18.py`.

**Acceptance Criteria:**

**Given** a change or initial configuration of the primary embedding model (`POST /api/v1/settings/ai-models/reindex-embeddings`)
**When** reindexing is initiated
**Then** it acquires an exclusive indexing lock (`ResourceLeasePort` / Redis `lock:rag:reindex`), updates the global status `reindexing_status = IN_PROGRESS`, and recomputes 1024-dim vectors of all existing `kb_chunks` in idempotent batches (`batch_size = 50`), continuously updating `progress_percentage`, `processed_chunks`, and `total_chunks` (`AD-24.7`).

**Given** a global reindexing in progress (`reindexing_status == IN_PROGRESS`)
**When** a user performs a RAG search (`TwoSpeedFederatedSearchService`, `⌘K` search, or API endpoint) or calls My Assistant (`AssistantHarness`)
**Then** no degraded lexical mode or Speed 1 fallback is tolerated:
- any RAG search is immediately rejected with **`HTTP 503 Service Unavailable`** in RFC 9457 Problem Details format carrying code **`ERR_RAG_REINDEX_IN_PROGRESS`** and including completion percentage (`progress_percentage`);
- My Assistant is **completely blocked**: the UI displays a blocking unavailability banner with real-time progress (`Semantic reindexing in progress: {progress}%`), and the text input box as well as the send button are materially disabled (`disabled = true`, no prompt submission possible until recomputation finishes) (`AD-24.7`).

**Given** new document ingestion attempts during reindexing (`reindexing_status == IN_PROGRESS`)
**When** a datasource sync or Confluence/Jira/Git webhook arrives
**Then** document ingestions are not processed immediately but automatically suspended and placed into a persistent queue (`rag_reindexing_pending_ingestions`), guaranteeing that no concurrent vector computation runs on the old model and that ingestion resumes as soon as reindexing completes (`AD-24.7`).

**Given** successful completion of reindexing
**When** the last batch is persisted
**Then** the lock is released, `reindexing_status` transitions to `COMPLETED`, an `EmbeddingReindexCompleted` outbox event is emitted, and RRF hybrid search (`halfvec(1024)` HNSW + `tsvector` GIN) immediately becomes available again with 100% homogeneous vectors generated by the new active model.

**Given** zero document chunks and zero document sources to reindex (total = 0, e.g., Day 0 after `pnpm db:reset`)
**When** an embedding model is activated or changed
**Then** the job transitions directly to `COMPLETED` (traced with `EmbeddingReindexStarted` and `EmbeddingReindexCompleted`, idempotent) WITHOUT a visible blocking phase: no 503 `ERR_RAG_REINDEX_IN_PROGRESS` response, no "Reindexing 0%" banner, Assistant immediately unlocked.

**Given** the 5 `AD-17` validation layers across all of Epic 19
**When** all test suites and governance gates are executed
**Then** unit coverage $\ge 90\%$ on `orcia_core/llm` and `orcia_core/rag`, real integration tests on PostgreSQL 18 + `pgvector` with `testcontainers`, `0-diff` OpenAPI 3.1 contracts, deterministic CI cassettes, and Playwright tests pass with zero warnings or workarounds.

---
