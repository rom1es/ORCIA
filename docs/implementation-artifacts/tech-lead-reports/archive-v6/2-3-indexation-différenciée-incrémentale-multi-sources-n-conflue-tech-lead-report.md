# Story 2.3 — Multi-Source Incremental Differentiated Indexing & Hybrid RAG (`halfvec(1024)` + BM25)

- **Date**: 2026-10-25
- **Story / Sprint Key**: `2-3-indexation-différenciée-incrémentale-multi-sources-n-conflue` (`Epic 2`)
- **Author / Context**: Implementation of the 3 differentiated indexing regimes (`DOC_PARENT_CHILD` for `1..N confluence://` CQL and reference `1..N jira://` JQL with contextual header `[Source Alias: Space/Project > Parent > Title | Ontology Concepts]`, `CODE_AST_GRAPH` for `1..N git://` per AST symbol + `CodeGraphEdge` graph, and `DB_DDL_ONLY` for `db://` rejecting transactional data with `HTTP 422 ERR_DDL_ONLY_TRANSACTIONAL_DATA_FORBIDDEN`), the `HybridRagService` engine (`halfvec(1024)` + BM25 via *Reciprocal Rank Fusion* `< 50 ms`), and the idempotent Dramatiq worker `docling_indexer_actor` (`FR-10`, `AD-8`, `NFR-PERF-4`).
- **Associated Commits**: `Epic 2`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Generic fixed-size chunking degrades relevance on hierarchical Confluence pages, breaks Git function/class syntax, and risks indexing sensitive transactional business rows from `db://` databases.
- Vector search `pgvector halfvec(1024)` (HNSW) and exact lexical search `BM25` (`tsvector` GIN) must be combined via *Reciprocal Rank Fusion* (`RRF`) in under `50 ms`, while enforcing per-source *Passthrough* authorization filtering.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - Execution of `gitnexus_impact` on `apps/worker/src/orcia_worker/__init__.py`, `packages/orcia-core/src/orcia_core/domain/exceptions.py`, and `apps/api/src/orcia_api/main.py`.
- **Exploration & Key Figures (Database / Containers / Benchmark)**:
  - Validation on real `pgvector/pgvector:pg18` container: native support for `halfvec(1024)` with `USING hnsw (embedding halfvec_cosine_ops)` index and generated column `search_tsv TSVECTOR` with `USING gin (search_tsv)` index.
  - Measured execution time of `search_hybrid_rrf`: `< 2 ms` (`NFR-PERF-4 < 50 ms`).
- **Factorization Opportunities & Emerging Technical Debt Resolution**:
  - Split of the `packages/orcia-core/src/orcia_core/rag/` module into 5 modular files (< 350 lines): `models.py` (`158 lines`), `vector_and_ast.py` (`144 lines`), `indexer_and_rrf.py` (`345 lines`), `hybrid_rag_service.py` (`191 lines`), and `tripartite_and_freshness.py` (`299 lines`).
  - Split of the FastAPI router into `apps/api/src/orcia_api/routers/ontology_and_rag.py` (`244 lines`) and `ontology_rag_helpers.py` (`174 lines`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- `infra/migrations/versions/0008_story_2_3_hybrid_rag_halfvec_bm25_and_code_graph.py`:
  - Creation of `kb_documents`, `kb_chunks` (with HNSW-indexed `embedding halfvec(1024)` and GIN-indexed `search_tsv TSVECTOR`), and `code_graph_edges` tables.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- `packages/orcia-core/src/orcia_core/rag/indexer_and_rrf.py` & `vector_and_ast.py`:
  - `DifferentiatedIncrementalIndexer`: Regime 1a (`index_confluence_parent_child` CQL `orcia-kb`), Regime 1b (`index_jira_reference_issue` JQL reference types), Regime 2 (`index_git_ast_and_code_graph` AST functions/classes/methods + `SyntaxError` fallback + `CodeGraphEdgeEntity`), Regime 3 (`index_db_ddl_schema_only` stripping SQL comments and raising `DdlOnlyTransactionalDataError` on `INSERT/UPDATE/DELETE/COPY/SELECT`).
- `apps/worker/src/orcia_worker/docling_indexer.py`:
  - Idempotent Dramatiq actor `docling_indexer_actor` supporting all 3 regimes (`DOC_PARENT_CHILD`, `CODE_AST_GRAPH`, `DB_DDL_ONLY`) and skipping re-indexing when the `content_sha256` digest is unchanged (`already_indexed=True`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/ontology_and_rag.py`:
  - Endpoints `POST /api/v1/ontology-rag/rag/search` (with ontological expansion and *Passthrough* filtering `allowed_datasource_aliases`) and `POST /api/v1/ontology-rag/rag/index-db-ddl` (`ObserverModeReadOnlyError` `HTTP 403` guard + `HTTP 422 ERR_DDL_ONLY_TRANSACTIONAL_DATA_FORBIDDEN`).

### 2.4 User Interface & Experience (`apps/web/`)
- Hybrid RAG search input (`data-testid="hybrid-rag-search-input"`) integrated into `OntologyAndKbExplorerPanel` (`@orcia/ui`) dynamically filtering displayed relations and concepts.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type (Created / Modified / Refactored) | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/0008_story_2_3_hybrid_rag_halfvec_bm25_and_code_graph.py` | Created | `kb_documents`, `kb_chunks` (`halfvec(1024)` HNSW + GIN `tsvector`), `code_graph_edges` tables |
| `packages/orcia-core/src/orcia_core/rag/vector_and_ast.py` | Created | Deterministic `halfvec(1024)` vectors, `AD-8` contextual header, and AST chunker |
| `packages/orcia-core/src/orcia_core/rag/indexer_and_rrf.py` | Created | 3-regime differentiated indexer (`DOC_PARENT_CHILD`, `CODE_AST_GRAPH`, `DB_DDL_ONLY`) |
| `packages/orcia-core/src/orcia_core/rag/hybrid_rag_service.py` | Created | `HybridRagService` (`search_hybrid_rrf`, obsolete AST edge purging) |
| `apps/worker/src/orcia_worker/docling_indexer.py` | Created | Idempotent Dramatiq actor `docling_indexer_actor` |
| `tests/unit/test_hybrid_rag_and_tripartite.py` | Created | Tests for the 3 regimes, `< 50 ms` RRF, Passthrough filtering, and idempotency |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**: `97.40%` on `packages/orcia-core` ($\ge 90\%$ required).
- **Measured Performance**: RRF search (`halfvec(1024)` + BM25) `< 2 ms` (`< 50 ms` required).
- **Static Quality & Architecture**:
  - `ruff check` & `ruff format --check`: `0 warnings`
  - `mypy --strict` & `pnpm typecheck`: `0 errors`
  - `lint_spine.py`: `ok: true, 0 findings`
  - `gitnexus_detect_changes()`: Scope verified and compliant.

### 3.3 Validation & Test Procedure (5 Layers `AD-17`)
- **Layer 1 — Unit & Property-Based Tests (`pytest` + `hypothesis`, `Vitest`)**: `test_3_regime_differentiated_indexing_and_ddl_transactional_guard`, `test_hybrid_rrf_search_parent_injection_passthrough_and_latency`, `test_idempotent_docling_indexer_actor_skips_unchanged_sha256`.
- **Layer 2 — Integration Tests (`testcontainers-python`: PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO)**: `test_real_containers.py` (`CAST(:embedding AS halfvec(1024))` insertion and real HNSW/GIN indexes).
- **Layer 3 — API Contract Tests (`openapi-typescript` 0-diff + `Schemathesis`)**: `test_openapi_contract.py`.
- **Layer 4 — AI Orchestration Tests (`DeterministicCassetteLLM`)**: Deterministic validation with no external calls.
- **Layer 5 — E2E & Accessibility Tests (`@playwright/test` Desktop `1440x900` & Mobile `390x844`)**: `apps/web/e2e/shell.spec.ts`.
