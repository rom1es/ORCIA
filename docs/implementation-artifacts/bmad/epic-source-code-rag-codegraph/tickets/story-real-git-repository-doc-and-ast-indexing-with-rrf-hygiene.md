---
id: 2
type: story
title: "Real Git Repository Doc and AST Indexing with RRF Hygiene"
parent: "epic-source-code-rag-codegraph"
covers: [REQ-05, REQ-06, REQ-07, REQ-08, REQ-09]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-6]
context:
  - apps/worker/src/orcia_worker/codegraph_indexer.py
  - packages/orcia-core/src/orcia_core/rag/_git_ast_indexer.py
  - packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py
  - packages/orcia-core/src/orcia_core/rag/_internal/sql_hybrid_search_helpers.py
  - packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py
after: [1]
refined: true
hitl: false
risk: high
---

# Real Git Repository Doc and AST Indexing with RRF Hygiene

## Description

Repairs `codegraph_indexer_actor` so it boots a real PG18 engine, vault cipher, and optional `EmbeddingPort`, extracts repository documentation (`DOC_PARENT_CHILD`) and code AST (`CODE_AST_GRAPH`) with incremental pruning, fixes `PARENT` re-indexing and RRF CTE pre-filtering, and reports truthful `freshness_status` decoupled from `codegraph_status`.

## Requirements

- **REQ-05 (OKR-2) — Worker PG18 Engine & Cipher Resolution:** WHEN `codegraph_indexer_actor` executes, the worker shall resolve PG18 `AsyncEngine`, `PassthroughVaultCipher`, and optional `EmbeddingPort` and close clients in `finally`.
- **REQ-06 (OKR-2) — Git Documentation & AST Extraction:** WHEN `codegraph_indexer` indexes a Git repo, the worker shall extract Markdown into `DOC_PARENT_CHILD` and code into `AST_SYMBOL` plus `code_graph_edges`.
- **REQ-07 (OKR-2) — Incremental Re-Sync Pruning:** WHEN a Git repository re-syncs, the worker shall delete obsolete `kb_documents`, legacy stub records, and stale `code_graph_edges` for that datasource.
- **REQ-08 (OKR-2) — Reindex Exclusion & Pre-Filtered RRF:** Reindex queries shall skip `PARENT` chunks while `_SQL_HYBRID_RRF_SEARCH` pre-filters non-null vector and matching lexical `search_tsv` CTE candidates.
- **REQ-09 (OKR-2) — Decoupled Freshness & Sidecar Codegraph Status:** IF `gitnexus` sidecar is unreachable, THEN worker finalization shall set `freshness_status='SYNCED'` and `codegraph_status='ERROR'` (`READY` on PG18 AST only when `CODEGRAPH_PROVIDER=pg_ast`).

## Invariants & Boundaries

- Binding invariants: `INV-1` (Architecture DAG & `<= 400 L` files), `INV-2` (Truthful Source Health), `INV-3` (`AD-08` & `AD-24.6` / `AD-24.7` Real Embeddings & Zero-Embedding Resilience), `INV-6` (`AD-17` Quality Gates)
- Architecture guardrails: Zero fake SHA-256 vectors; `SOURCE_CODE` indexing persists `embedding=NULL` when no GLOBAL embedding model is active; `codegraph_enabled=False` purges `${GITNEXUS_STORAGE_ROOT}/${ws}/${ds}` using an ephemeral temp clone for doc/AST indexing without retaining graph directories.
- Must not change: `resolve_confined_graph_dir` / `purge_confined_graph_dir` anti-traversal checks, `index_runner` test injection hook, or `$0` LLM cost on push/sync indexing (`AD-08`).

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-05 | Given `codegraph_indexer_actor` runs with `DATABASE_URL` and optional GLOBAL embedding model, when execution completes or fails, then clients close cleanly | Does not hit `engine is None` purge branch; disposes `AsyncEngine` and `httpx.AsyncClient` in `finally` | `L1a` unit + `L2` PG18 worker test |
| REQ-06 | Given a local bare Git repo with `README.md`, `docs/*.md`, and `.py` files, when indexed with or without active `EmbeddingPort`, then chunks persist | `DOC_PARENT_CHILD` `PARENT`+`CHILD` rows (embedded when active, `NULL` when inactive) plus `AST_SYMBOL` and `code_graph_edges` saved | `L1a` chunker unit + `L2` PG18 integration |
| REQ-07 | Given a previously indexed repo deletes a file and pushes a new commit, when re-synced, then old `kb_documents` and `code_graph_edges` disappear | Legacy `doc-*` stub rows and deleted file documents are removed atomically for `datasource_id` | `L2` PG18 re-sync integration test |
| REQ-08 | Given `PARENT`, `CHILD`, and `AST_SYMBOL` chunks in PG18, when `fetch_unindexed_chunks_batch_pg18` and `search_hybrid_rrf` run, then pre-filters apply | `PARENT` and `AST_SYMBOL` excluded from re-index; `NULL`-embedding non-matching chunks do not outrank matching doc chunks | `L1a`/`L2` SQL repository tests |
| REQ-09 | Given `codegraph_enabled=True`, when `gitnexus` sidecar is down vs `CODEGRAPH_PROVIDER=pg_ast`, then statuses diverge truthfully | `freshness_status='SYNCED'` in both; `codegraph_status='ERROR'` (`CODEGRAPH_SIDECAR_UNAVAILABLE`) when down, `'READY'` only on explicit `pg_ast` | `L1a` + `L2` worker status matrix |

Verify: Running `execute_codegraph_index_job_async` against a bare Git repo populates `kb_documents`, `kb_chunks` (`PARENT`/`CHILD`/`AST_SYMBOL`), and `code_graph_edges` in PG18, sets `freshness_status='SYNCED'`, and truthfully marks `codegraph_status='ERROR'` if `gitnexus-mcp` is unavailable unless `CODEGRAPH_PROVIDER=pg_ast` is set.

## References

- parent — `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/epic-source-code-rag-codegraph.md`, section Requirements
- worker — `apps/worker/src/orcia_worker/codegraph_indexer.py`, `execute_codegraph_index_job_async` & `codegraph_indexer_actor`
- rag-ast — `packages/orcia-core/src/orcia_core/rag/_git_ast_indexer.py`, `index_git_ast_and_code_graph_impl`
- rag-sql — `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py` & `sql_hybrid_search_helpers.py`, `_SQL_HYBRID_RRF_SEARCH`
- rag-reindex — `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py`, `fetch_unindexed_chunks_batch_pg18`
- freshness — `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py`, `update_datasource_freshness_state`

## Notes

- High-risk check: Keep `apps/worker/src/orcia_worker/codegraph_indexer.py` `<= 400 L` by extracting Markdown/AST repo traversal into a dedicated worker helper module (for example `apps/worker/src/orcia_worker/_git_repo_rag_indexer.py`) with bounded file sizes (`<= 256 KB`), file counts, and symlink/binary exclusions.
- Security check: Scrub PATs and SSH key contents from all logs and error messages via `_scrub_secrets` (`AD-23`).
