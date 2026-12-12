---
title: 'Story 2.3: Multi-Source Differentiated Incremental Indexing (N Confluence, N Jira, N Git, DB DDL) & Hybrid RAG (halfvec(1024) + BM25)'
type: 'feature'
created: '2026-10-25'
status: 'done'
route: 'dispatch'
baseline_commit: 'd0230a1e8f92e15a7822e4f0e12d4a50b18c0e11' # pragma: allowlist secret
review_loop_iteration: 1
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/docs/implementation-artifacts/epic-2-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Generic fixed-size chunking degrades relevance on hierarchical Confluence pages, breaks the syntax of Git functions/classes, and risks indexing sensitive transactional business rows from `db://` databases.

**Approach:** Create Alembic revision `0008_story_2_3_hybrid_rag_halfvec_bm25_and_code_graph.py` (`kb_documents`, `kb_chunks` with `halfvec(1024)` HNSW + `tsvector` GIN, `code_graph_edges`), implement in `packages/orcia-core/rag/{vector_and_ast.py,indexer_and_rrf.py,hybrid_rag_service.py}` the 3 indexing regimes (`DOC_PARENT_CHILD`, `CODE_AST_GRAPH` supporting classes/methods with graceful fallback on `SyntaxError`, and `DB_DDL_ONLY` rejecting any DML/SELECT statement outside SQL comments with `HTTP 422 ERR_DDL_ONLY_TRANSACTIONAL_DATA_FORBIDDEN`), the `HybridRagService` engine (`halfvec(1024)` + BM25 via *Reciprocal Rank Fusion* `< 50 ms`, parent injection, and *Passthrough* filtering), and the idempotent Dramatiq actor `docling_indexer_actor`.

## Boundaries & Constraints

**Always:**
- Prefix each chunk with the contextual header `[Alias Source : Espace/Projet > Parent > Titre | Concepts Ontologie]` (`AD-8`).
- Purge old `CodeGraphEdge` edges of a Git file during re-indexing with a new `content_sha256`.
- Enforce `ObserverModeReadOnlyError` (`HTTP 403`) on `POST /api/v1/ontology-rag/rag/index-db-ddl`.

**Never:**
- Never index transactional rows (`INSERT`, `UPDATE`, `DELETE`, `COPY`, `TRUNCATE`, `MERGE INTO`, `SELECT ... FROM`) in `DB_DDL_ONLY` mode.

</frozen-after-approval>

## Code Map

- `infra/migrations/versions/0008_story_2_3_hybrid_rag_halfvec_bm25_and_code_graph.py` — `kb_documents`, `kb_chunks`, and `code_graph_edges` tables.
- `packages/orcia-core/src/orcia_core/rag/vector_and_ast.py` — `compute_deterministic_halfvec_1024`, `build_contextual_header`, `chunk_ast_symbol`.
- `packages/orcia-core/src/orcia_core/rag/indexer_and_rrf.py` — `DifferentiatedIncrementalIndexer` (3 regimes).
- `packages/orcia-core/src/orcia_core/rag/hybrid_rag_service.py` — `HybridRagService` (`search_hybrid_rrf`, `upsert_document_and_chunks`).
- `apps/worker/src/orcia_worker/docling_indexer.py` — Idempotent Dramatiq actor `docling_indexer_actor`.
- `tests/unit/test_hybrid_rag_and_tripartite.py` — Tests for the 3 regimes, RRF `< 50 ms`, Passthrough filtering, and idempotent worker.
