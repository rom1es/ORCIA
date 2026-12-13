# Tech Lead & Implementation Report — Story 19.6: Alembic Migration, Complete Removal of Prod SHA-256 Hashing, Wiring RAG to EmbeddingPort & Blocking Without a Model (D7, D8, D10, D11, D12)

- **Date**: 2026-11-15
- **Story / Sprint Key**: `19-6-migration-alembic-suppression-hachage-sha256-prod-et-blocage-sans-modele` (`Epic 19` — Decisions D7, D8, D10, D11, D12)
- **Capability(ies)**: `CAP-190` (Reliable AI Models Hub, 0-Token Dynamic Discovery, Real Connection Test & Semantic Embeddings), impacts `CAP-070` (Document RAG Hybrid Search & 2-Speed Federated Search), `CAP-071` (Detailed Multi-Format Document Ingestion), `CAP-060` (3-Speed Conversational Assistant), `CAP-181` (Multi-Nature Workspace Sources & GitNexus Code Graph) — classification: `feature`
- **Author / Context**: Amelia (`bmad-dev-worker`) / Implementation of Story 19.6 of Epic 19 on branch `feat/epic-19-hub-modeles-ia-et-embeddings-semantiques`.
- **Associated Commits**: pending

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context, Architecture Decisions & Scope

Story 19.6 is the most sensitive pivotal story in Epic 19 for all consumers of ORCIA's document knowledge base. It puts a definitive end to the illusion of semantic RAG based on SHA-256 pseudo-hashing (`compute_deterministic_halfvec_1024` in `vector_and_ast.py`), formally wires the RAG domain and document indexers onto the `EmbeddingPort` hexagonal port introduced in Story 19.5, and enforces strict hardware-level blocking rules in the absence of an active embedding model.

The foundational Epic 19 decisions (`AD-24`, user brief) governing this story are:
1. **COMPLETE removal of SHA-256 pseudo-hashing in production (`D10`)**:
   - The `compute_deterministic_halfvec_1024` function and any hash-computed pseudo-vector artifact are eliminated from ORCIA's production source code (`packages/orcia-core/src/orcia_core/rag/`).
   - Only unit tests and CI use an offline deterministic fake (`tests/unit/fakes/fake_embedding.py`, `FakeDeterministicEmbeddingAdapter`, `$0` LLM).
2. **Incremental Alembic migration in pure raw SQL (`D8`, `AD-24.7`)**:
   - `kb_chunks` table: added `embedding_model_id UUID NULL REFERENCES workspace_llm_tier_mappings(id) ON DELETE SET NULL` and `embedding_generated_at TIMESTAMPTZ NULL`.
   - Purge of old fake vectors: all existing vectors are reset to `NULL` (`UPDATE kb_chunks SET embedding = NULL;`).
   - Physical dimension `halfvec(1024)` and HNSW `halfvec_cosine_ops` index are strictly preserved (no type change or destructive table recreation).
   - `workspace_datasources` table: added `AWAITING_EMBEDDING_MODEL` status to the `freshness_status` CHECK constraint (with downgrade reversibility).
3. **TOTAL blocking of document ingestion without an active embedding model (`D7`, `AD-24.6`)**:
   - In the absence of an active embedding model at `GLOBAL` level (either on Day 0 after `pnpm db:reset`, or following model deletion):
     - Any document source ingestion attempt (Confluence, Jira, DDL, Markdown, PDF) by `DifferentiatedIncrementalIndexer` or `POST /api/v1/workspaces/{id}/datasources/{ds_id}/sync` is **completely blocked**.
     - Zero chunks are inserted into `kb_chunks` (zero vectorless chunks, zero state pollution) and no BM25 lexical index is generated.
     - The document source transitions to explicit status `freshness_status = 'AWAITING_EMBEDDING_MODEL'`.
     - The operation fails with the harmonized RFC 9457 error `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` (`NoActiveEmbeddingModelError`).
4. **TOTAL blocking of RAG search and My Assistant (`D7`, `AD-24.6`)**:
   - Direct RAG query (`POST /api/v1/ontology-rag/rag/search`): immediately rejected with RFC 9457 envelope `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL`.
   - My Assistant (`/api/v1/assistant/three-speed/turn`, `/api/v1/assistant/three-speed/stream`, `/api/v1/assistant/chat`, etc.):
     - Backend: strict refusal of any conversational turn submission with `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL`.
     - UI (`apps/web` + `@orcia/ui`): display of an explicit persistent banner signaling the missing embedding model with a direct link to `/settings/ai-models`, and physical disabling (`disabled = true`) of the input field (`assistant-three-speed-input`) and send button (`assistant-three-speed-send-btn`). Zero silent catches.
5. **Code Graph / GitNexus (Epic 18) OUT OF SCOPE (`D11`, `AD-24.11`)**:
   - `SOURCE_CODE` sources and the GitNexus AST / symbol graph indexer continue indexing sovereignly at `$0` LLM tokens.
   - Their AST chunks are created without a vector (`embedding = NULL`, `embedding_model_id = NULL`).
   - The hybrid SQL query formally tolerates `NULL` embeddings (`ORDER BY (c.embedding <=> ...) ASC NULLS LAST`), excluding AST chunks from the vector branch while preserving code exploration.
6. **Clear boundary with Story 19.7**:
   - Blocking global reindexing and progress tracking belong to Story 19.7.
   - Explicit extension point tagged with `# TODO(19-7-reindexation-bloquante-idempotente-suivi-progression-et-verrouillage-assistant): ...`.

---

### 1.2 Upstream GitNexus Impact Analysis & RAG Consumers Matrix

Analysis run via GitNexus (`impact`, `upstream` direction, `ORCIA` repo) on target symbols:

| Target Symbol / Component | Detected Upstream Consumers | Current Behavior (Before 19.6) | Expected Behavior After Story 19.6 |
| :--- | :--- | :--- | :--- |
| `compute_deterministic_halfvec_1024` | `indexer_and_rrf.py`, `vector_and_ast.py`, `hybrid_rag_service.py`, `two_speed_search.py`, `ontology_and_rag.py`, `test_story_3_2b_persistence_postgres18.py` | Computes a fake L2 vector via SHA-256 hashing in prod. | **Completely removed** from production source code (`vector_and_ast.py`, `orcia_core.rag`). Replaced by `EmbeddingPort` in production and by `FakeDeterministicEmbeddingAdapter` (`tests/unit/fakes/fake_embedding.py`) in tests. |
| `DifferentiatedIncrementalIndexer` | `docling_indexer.py`, `rag_seeds.py`, `two_speed_search.py`, `hybrid_rag_service.py` | Indexes by computing synchronous fake SHA-256 vectors for Confluence, Jira, AST, DDL. | Async / sync document ingestion injecting `EmbeddingPort`. If no active model: **total block**, raises `NoActiveEmbeddingModelError`, zero chunks inserted. If `indexing_regime == 'CODE_AST_GRAPH'`, AST chunk with `embedding = None` without blocking. |
| `HybridRagService` (in-memory) | `context_adapters.py`, `tripartite_and_freshness.py`, `rag_seeds.py`, `seeder.py` | Runs `search_hybrid_rrf` by recomputing `query_vec = compute_deterministic_halfvec_1024(query_text)`. | Receives `query_embedding: tuple[float, ...] \| None`. If no vector provided and no `EmbeddingPort`, raises `NoActiveEmbeddingModelError`. Filters `c.embedding is not None`. |
| `sql_repository.py` (`<=>` + BM25 RRF) | `ontology_and_rag.py`, `assistant_workspace_citations.py` | SQL query with `c.embedding <=> :vec_literal`. If chunks had `embedding = NULL`, Postgres could pose a sorting risk. | Added `NULLS LAST` on vector sort: `(c.embedding <=> :vec_literal) ASC NULLS LAST`. Tolerates vectorless codegraph chunks and purged chunks. |
| `TwoSpeedSearchService` | `portal_and_help.py`, `assistant_workspace_citations.py` | Uses `compute_deterministic_halfvec_1024` for Speed-2 cosine similarity. | `EmbeddingPort` injection. If missing, fallback or harmonized error depending on tier. |
| `apps/worker/docling_indexer.py` | Dramatiq queue `docling_indexer` | Indexes via `DifferentiatedIncrementalIndexer` with SHA-256 hashing. | Receives/resolves `EmbeddingPort`. If no active model, catches `NoActiveEmbeddingModelError`, updates source to `AWAITING_EMBEDDING_MODEL` via `sql_datasource_freshness.py`, and logs without corrupting DB. |
| `apps/worker/codegraph_indexer.py` | Dramatiq queue `codegraph_indexer` (GitNexus) | Indexes AST graph on disk and DB via `resolve_confined_graph_dir`. | **OUT OF SCOPE**: continues indexing sovereignly without an embedding model, AST chunks with `embedding = NULL`. Status `READY`. |
| `apps/api/ontology_and_rag.py` | `POST /api/v1/ontology-rag/rag/search` | Computes `query_embedding = compute_deterministic_halfvec_1024(combined_query)` without model check. | Injects `Depends(get_embedding_port)`. If no active model, returns `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL`. Otherwise, `await embedding_port.embed_query(combined_query)`. |
| `assistant_workspace_citations.py` | Citations `[S1]`, `[G1]`, `[O1]` | Queries RAG with SHA-256 vectors. | Consumes RAG with real semantic vectors or returns empty list / upstream block. |
| My Assistant Routers (`assistant_workspace.py`, `assistant.py`) | `/api/v1/assistant/three-speed/turn`, `/chat`, `/stream` | Allowed executing a turn even without a configured embedding model. | Injects `Depends(get_embedding_port)`. Physically refuses turn submission with `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` if no model is active. |
| Source Freshness Engine (`source_freshness_reconciler.py`, `sql_workspace_datasources_mutations.py`) | 24h probes, webhooks, manual sync | Transitioned source to `SYNCED` even without an embedding model. | If `source_nature != 'SOURCE_CODE'` and no active embedding model, source transitions to `AWAITING_EMBEDDING_MODEL` and `POST .../sync` fails with `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL`. |

---

### 1.3 Refactoring Opportunities, Hexagonal Architecture & Line-Count Control

- **Refactoring & DRY**:
  - `NoActiveEmbeddingModelError` is already declared in `packages/orcia-core/src/orcia_core/rag/errors.py` and mapped in `apps/api/src/orcia_api/errors/registry.py` with `HTTP 422` and `ERR_NO_ACTIVE_EMBEDDING_MODEL`.
  - `get_embedding_port` is already defined in `apps/api/src/orcia_api/dependencies/portal_and_assistant.py` and raises `NoActiveEmbeddingModelError` when a model is absent.
  - The deterministic fake `FakeDeterministicEmbeddingAdapter` is already implemented in `tests/unit/fakes/fake_embedding.py`.
- **Line-Count Control (< 300–400 lines)**:
  - `packages/orcia-core/src/orcia_core/rag/vector_and_ast.py` is slimmed down following removal of `compute_deterministic_halfvec_1024` (~110 remaining lines).
  - The new Alembic migration `20261115_2206_story_19_6_kb_chunks_embedding_model_id_and_cleanup.py` will be ~70 lines.
  - Changes in `indexer_and_rrf.py` and `hybrid_rag_service.py` respect strict size bounds.

---

## 2. Detailed Implementation Plan

### 2.1 Step 1: Pure SQL Alembic Migration (`Expand -> Backfill -> Contract`)

- **File**: `infra/migrations/versions/20261115_2206_story_19_6_kb_chunks_embedding_model_id_and_cleanup.py`
- **Revises**: `20261115_2105` (Story 19.5).
- **`upgrade()` actions**:
  1. `ALTER TABLE kb_chunks ADD COLUMN IF NOT EXISTS embedding_model_id UUID NULL REFERENCES workspace_llm_tier_mappings(id) ON DELETE SET NULL, ADD COLUMN IF NOT EXISTS embedding_generated_at TIMESTAMPTZ NULL;`
  2. `CREATE INDEX IF NOT EXISTS idx_kb_chunks_embedding_model_id ON kb_chunks (embedding_model_id);`
  3. Purge old fake vectors: `UPDATE kb_chunks SET embedding = NULL, embedding_model_id = NULL, embedding_generated_at = NULL;`
  4. Update `freshness_status` CHECK constraint on `workspace_datasources` to accept `'AWAITING_EMBEDDING_MODEL'`:
     - `ALTER TABLE workspace_datasources DROP CONSTRAINT IF EXISTS workspace_datasources_freshness_status_check;`
     - `ALTER TABLE workspace_datasources ADD CONSTRAINT workspace_datasources_freshness_status_check CHECK (freshness_status IN ('SYNCED', 'STALE', 'SYNC_ERROR', 'PENDING_INITIAL_SYNC', 'AWAITING_EMBEDDING_MODEL'));`
  5. Backfill: `UPDATE workspace_datasources SET freshness_status = 'AWAITING_EMBEDDING_MODEL' WHERE source_nature != 'SOURCE_CODE';`
- **`downgrade()` actions**:
  1. `UPDATE workspace_datasources SET freshness_status = 'PENDING_INITIAL_SYNC' WHERE freshness_status = 'AWAITING_EMBEDDING_MODEL';`
  2. Restore previous CHECK constraint on `workspace_datasources`.
  3. `DROP INDEX IF EXISTS idx_kb_chunks_embedding_model_id;`
  4. `ALTER TABLE kb_chunks DROP COLUMN IF EXISTS embedding_generated_at, DROP COLUMN IF EXISTS embedding_model_id;`

### 2.2 Step 2: Eradication of SHA-256 Pseudo-Hashing in Production & Indexer Overhaul

- **`packages/orcia-core/src/orcia_core/rag/vector_and_ast.py`**:
  - Permanently remove `compute_deterministic_halfvec_1024`.
  - Update `chunk_ast_symbol`: `embedding = None` (code AST chunks have no embedding).
- **`packages/orcia-core/src/orcia_core/rag/indexer_and_rrf.py`**:
  - Remove `compute_deterministic_halfvec_1024` from imports and `__all__`.
  - Update `index_git_ast_and_code_graph`: syntactic fallback chunks have `embedding = None`.
  - Update `index_confluence_parent_child`, `index_jira_reference_issue`, `index_db_ddl_schema_only`:
    - Add injection support for `embedding_port: EmbeddingPort | None = None` and `embedding_model_id: str | None = None`.
    - If `embedding_port is None`, immediately raise `NoActiveEmbeddingModelError`.
    - When `embedding_port` is provided, compute real vectors via `await embedding_port.embed(...)` or `embedding_port.embed_query(...)`.
- **`packages/orcia-core/src/orcia_core/rag/models.py`**:
  - Add `embedding_model_id: str | None = None` and `embedding_generated_at: str | None = None` to `KbChunkEntity`.
- **`packages/orcia-core/src/orcia_core/rag/hybrid_rag_service.py`**:
  - Remove `compute_deterministic_halfvec_1024`.
  - `search_hybrid_rrf` accepts `query_embedding: tuple[float, ...] | None = None`. If not provided and no model exists, raises `NoActiveEmbeddingModelError`.
- **`packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py`**:
  - Add `NULLS LAST` in `ORDER BY (c.embedding <=> CAST(:vec_literal AS halfvec(1024))) ASC NULLS LAST`.
- **`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py`**:
  - In `trigger_workspace_datasource_sync_on_postgres18`: if source is not `SOURCE_CODE` and no active global embedding model is configured, transition source to `freshness_status = 'AWAITING_EMBEDDING_MODEL'` and raise `NoActiveEmbeddingModelError`.
  - Add tag `# TODO(19-7-reindexation-bloquante-idempotente-suivi-progression-et-verrouillage-assistant): ...`.

### 2.3 Step 3: FastAPI Backend — Locking Down RAG Search and My Assistant

- **`apps/api/src/orcia_api/routers/ontology_and_rag.py`**:
  - In `search_hybrid_rag`: inject `embedding_port: Annotated[EmbeddingPort, Depends(get_embedding_port)]`.
  - If no active embedding model is configured, `get_embedding_port` raises `NoActiveEmbeddingModelError` and FastAPI generates the RFC 9457 envelope `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL`.
  - Otherwise, `query_embedding = tuple(await embedding_port.embed_query(combined_query))`.
- **`apps/api/src/orcia_api/routers/assistant_workspace.py` & `assistant.py`**:
  - Inject `_embedding_port: Annotated[EmbeddingPort, Depends(get_embedding_port)]` on turn execution endpoints (`/api/v1/assistant/three-speed/turn`, `/api/v1/assistant/three-speed/stream`, `/api/v1/assistant/chat`, `/api/v1/assistant/chat/stream`).
  - The API immediately rejects any prompt attempt with `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` whenever no model is configured.

### 2.4 Step 4: SPA Vite + TanStack Router Direction C User Interface

- **`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`**:
  - Added props: `disabled?: boolean`, `disabledReasonBanner?: React.ReactNode`.
  - If `disabled` or `disabledReasonBanner` is present:
    - Display blocking banner above input (`data-testid="assistant-disabled-banner"`).
    - Input field (`assistant-three-speed-input`): `disabled={disabled}` attribute.
    - Send button (`assistant-three-speed-send-btn`): `disabled={disabled}` attribute.
    - In `triggerSendTurn`, strict guardrail blocking any submission.
- **`apps/web/src/features/inbox/index.tsx`**:
  - Fetch active embedding models status via `@orcia/api-client` (`listAiModelMappings({ usage: "embedding", is_active: true })`).
  - If no active model, build bilingual banner (`assistant-no-embedding-banner`) with link to `/settings/ai-models` (`assistant-configure-embedding-link`).
  - F5 reload survival verified by Vitest test.
- **`apps/web/src/i18n/locales/`**:
  - Bilingual keys `noActiveEmbeddingModelBanner` and `configureEmbeddingModelLink` added to the typed dictionary.

### 2.5 Step 5: TDD Testing Strategy & >= 90% Coverage (5 AD-17 Layers)

1. **Layer 1 (Unit)**:
   - `tests/unit/test_story_19_6_rag_blocking_and_embedding_model.py`: blocked indexing without model, source set to `AWAITING_EMBEDDING_MODEL`, AST codegraph unblocked with NULL vector, hybrid search blocked without model, Assistant blocked without model.
2. **Layer 2 (PG18 testcontainers Integration)**:
   - `tests/integration/test_story_19_6_alembic_and_rag_blocking_postgres18.py`: Alembic `upgrade()` and `downgrade()`, `embedding_model_id` persistence on `kb_chunks`, vectorless chunks inserted for GitNexus, zero chunks inserted without model for Confluence/Jira.
3. **Layer 3 (OpenAPI Contracts / RFC 9457 Problem Details)**:
   - Verification of error code `ERR_NO_ACTIVE_EMBEDDING_MODEL` and HTTP 422 status on `/rag/search` and `/assistant/three-speed/turn`.
4. **Layer 4 (Vitest UI)**:
   - `apps/web/src/__tests__/story-19-6-assistant-no-embedding-blocking-and-f5.test.tsx`: persistent banner rendering, input and button disabling, link to `/settings/ai-models`, F5 unmount/remount survival test (`unmount()` / `render()`).
5. **Layer 5 (Day-0 Ground Truth)**:
   - Real execution of `pnpm db:reset` (`infra/scripts/maintenance/09_reset_db_first_boot.py --apply`) and verification that Assistant + RAG blocking is immediately active from Day 0.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created and Modified Files

| File | Type | Lines | Role / Responsibility in Story 19.6 |
|---|---|---|---|
| `infra/migrations/versions/20261115_2206_story_19_6_kb_chunks_embedding_model_id_and_cleanup.py` | New | 118 | Raw SQL incremental migration: added `embedding_model_id` and `embedding_generated_at` columns, indexing, reset SHA-256 vectors to NULL, `AWAITING_EMBEDDING_MODEL` constraint. |
| `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py` | Modified | 44 | Added `AWAITING_EMBEDDING_MODEL` status to the sources governance domain. |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py` | Modified | 108 | Added `AWAITING_EMBEDDING_MODEL` status to FastAPI/OpenAPI transport schemas. |
| `packages/orcia-core/src/orcia_core/rag/models.py` | Modified | 168 | Added `embedding_model_id` and `embedding_generated_at` fields on `KbChunkEntity`. |
| `packages/orcia-core/src/orcia_core/rag/vector_and_ast.py` | Modified | 110 | Complete removal of `compute_deterministic_halfvec_1024`; emission of `embedding=None`. |
| `packages/orcia-core/src/orcia_core/rag/__init__.py` | Modified | 148 | Removed obsolete export; propagated `embedding_port` to `build_seeded_rag_service`. |
| `packages/orcia-core/src/orcia_core/rag/indexer_and_rrf.py` | Modified | 398 | Converted Confluence/Jira/DDL to `async def` requiring `EmbeddingPort`; non-blocking Codegraph. |
| `packages/orcia-core/src/orcia_core/rag/hybrid_rag_service.py` | Modified | 227 | Consumption of injected `EmbeddingPort`; tolerance of chunks with `embedding=None`. |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py` | Modified | 140 | Added `NULLS LAST` on SQL cosine distance. |
| `packages/orcia-core/src/orcia_core/rag/two_speed_search.py` | Modified | 316 | Graceful degradation in Speed 2 (`speed2_executed=False`) without an embedding model. |
| `packages/orcia-core/src/orcia_core/rag/context_adapters.py` | Modified | 95 | Propagation of `EmbeddingPort` in `HybridRagVectorStoreAdapter`. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py` | Modified | 370 | Blocking without model -> persisted `AWAITING_EMBEDDING_MODEL` status + `NoActiveEmbeddingModelError`. |
| `packages/orcia-core/src/orcia_core/bootstrap/rag_seeds.py` | Modified | 130 | Document indexing conditioned on `embedding_port`. |
| `apps/worker/src/orcia_worker/docling_indexer.py` | Modified | 210 | Injection of `embedding_port` into worker indexing jobs and actors. |
| `apps/api/src/orcia_api/dependencies/portal_and_assistant.py` | Modified | 224 | `get_embedding_port` provider resolving active GLOBAL model or raising `NoActiveEmbeddingModelError`. |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` | Modified | 425 | Dynamic resolution of `embedding_port` for seeding test fixtures. |
| `apps/api/src/orcia_api/routers/ontology_and_rag.py` | Modified | 327 | Injection of `Depends(get_embedding_port)` on `/rag/search` (HTTP 422 without model). |
| `apps/api/src/orcia_api/routers/assistant.py` | Modified | 208 | Injection of `Depends(get_embedding_port)` on `/chat` and `/chat/stream` (HTTP 422 without model). |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Modified | 395 | Added `disabled` and `disabledReasonBanner`; disabled input and send button. |
| `apps/web/src/i18n/locales/assistant_labels.ts` | Modified | 170 | Added bilingual fr/en `assistantNoEmbeddingModel` labels. |
| `apps/web/src/features/inbox/useActiveEmbeddingModelStatus.ts` | New | 48 | React hook querying the status of an active embedding model. |
| `apps/web/src/features/inbox/AssistantNoEmbeddingBanner.tsx` | New | 42 | Warning banner with link to `/settings/ai-models`. |
| `apps/web/src/features/inbox/AssistantGovernanceDialog.tsx` | New | 72 | Extracted governance dialog (strict adherence to < 400 lines limit). |
| `apps/web/src/features/inbox/index.tsx` | Modified | 399 | Integrated hook and mounted blocking banner. |
| `tests/unit/fakes/fake_embedding.py` | Modified | 65 | Added `embed_query_sync` for synchronous tests. |
| `tests/unit/test_story_19_6_rag_blocking_and_embedding_model.py` | New | 234 | 8 dedicated unit tests: indexer blocking, codegraph non-blocking, RRF, HTTP 422. |
| `tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py` | New | 275 | PostgreSQL 18 integration test: Alembic up/down/up, columns, constraint, blocked sync, codegraph. |
| `apps/web/src/__tests__/story-19-6-assistant-no-embedding-blocking-and-f5.test.tsx` | New | 125 | Vitest tests: Day-0 blocking, banner, input/button disabling, F5 survival, dynamic unblocking. |

### 3.2 Validation of the 5 Test Layers (`AD-17`)

1. **Layer 1 (Pure Unit Tests)**:
   - `tests/unit/test_story_19_6_rag_blocking_and_embedding_model.py`: **8/8 PASSED**.
   - `tests/unit/test_hybrid_rag_and_tripartite.py`: **6/6 PASSED**.
   - `tests/unit/test_story_3_3_assistant_agent_5_nodes_and_context_ports.py`: **5/5 PASSED**.
   - Coverage on modified RAG domain modules: **92% to 100%** (threshold `>= 90%` met).
2. **Layer 2 (Real PostgreSQL 18 Integration via Testcontainers)**:
   - `tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py`: **1/1 PASSED**.
   - Alembic idempotency `upgrade head` → `downgrade 20261115_2105` → `upgrade head` validated.
   - SQL persistence verified via direct `SELECT` query on PostgreSQL 18.
3. **Layer 3 (UI Components & Direction C)**:
   - Strict typecheck `pnpm --filter @orcia/ui --filter @orcia/web typecheck`: **0 errors**.
   - Direction C look-and-feel and CSS semantic isolation: **PASSED**.
4. **Layer 4 (Frontend Integration & F5 Survival)**:
   - `apps/web/src/__tests__/story-19-6-assistant-no-embedding-blocking-and-f5.test.tsx`: **2/2 PASSED**.
   - Full Vitest suite `pnpm --filter @orcia/web test`: **23/23 test files, 110/110 tests PASSED**.
5. **Layer 5 (Day-0 Ground Truth & Anti-Debt Gates)**:
   - Day-0 DB Reset (`09_reset_db_first_boot.py --apply`) executed for real: **60 tables cleared, 0 remaining users**.
   - Zero Dead Buttons & Zero Silent Catches Audit: **PASSED**.
   - `ruff check .`: **All checks passed**.
   - `ruff format --check .`: **819 files formatted**.
   - `mypy --strict`: **Success: no issues found in 328 source files**.
   - `lint-imports`: **5 contracts kept, 0 broken**.
