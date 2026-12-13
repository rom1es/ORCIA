---
title: 'Real Git Repository Doc and AST Indexing with RRF Hygiene'
type: feature
ticket: '2'
created: '2026-12-13'
status: done
plan_conv_id: '05389a56-e507-4053-aeee-afaafc7dcb39'
baseline_revision: 'fc499a0526fea1d75d985b7ff5efb14dddf3eaf5' # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: escalated
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 1
context:
  - apps/worker/src/orcia_worker/codegraph_indexer.py
  - packages/orcia-core/src/orcia_core/rag/_git_ast_indexer.py
  - packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py
  - packages/orcia-core/src/orcia_core/rag/_internal/sql_hybrid_search_helpers.py
  - packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py
  - packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_jobs.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py
  - .agent_check/tmp/scout_pack-story-real-git-repository-doc-and-ast-indexing-with-rrf-hygiene.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-05, REQ-06, REQ-07, REQ-08, REQ-09` | `INV-1, INV-2, INV-3, INV-6` | `OKR-2`

**Problem:** `codegraph_indexer_actor` executes with `engine=None` (purging graph dirs and writing `0` KB rows), `PARENT` chunks enter the RAG re-index queue, `_SQL_HYBRID_RRF_SEARCH` ranks `NULL`-embedding non-matching chunks into top-`k`, and worker finalization marks `codegraph_status='READY'` even when `gitnexus-mcp` is down.

**Approach:** Resolve PG18 `AsyncEngine`, `PassthroughVaultCipher`, and optional active GLOBAL `EmbeddingPort` in `codegraph_indexer_actor`; add bounded Markdown (`DOC_PARENT_CHILD`) + Python AST (`CODE_AST_GRAPH`) indexing with single-transaction PG18 stale pruning; exclude `PARENT` from reindex queries and pre-filter RRF vector/lexical CTEs; and decouple `freshness_status='SYNCED'` from truthful sidecar vs opt-in `pg_ast` `codegraph_status`.

## Boundaries & Constraints

**Always:**
- `INV-1`: Preserve `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` DAG (`lint-imports` = 0, no deps outside `ARCHITECTURE-SPINE.md`), files `<= 400 L`.
- `INV-2`: Decouple `freshness_status='SYNCED'` from `codegraph_status`; scrub PATs/SSH keys via `_scrub_secrets` in all logs and errors.
- `INV-3`: Zero fake SHA-256 vectors (`AD-24.7`); embed `DOC_PARENT_CHILD` `CHILD` chunks via active GLOBAL `EmbeddingPort` when configured, else persist `embedding=NULL` (`AD-24.6`); `$0` LLM cost on sync (`AD-08`).
- `INV-6`: Pass `L1a` unit, `L2` PG18 `SharedIntegrationTopology`, `diff-cover >= 80%`, `lint-imports` = 0, `thorough` review (T-D3 `risk: high`).
- When `codegraph_enabled=False`, purge `${GITNEXUS_STORAGE_ROOT}/${ws}/${ds}` and use an ephemeral `TemporaryDirectory()` clone for `SOURCE_CODE` doc/AST indexing without retaining graph dirs.

**Never:**
- Alter `resolve_confined_graph_dir`/`purge_confined_graph_dir` anti-traversal checks, `index_runner` test injection hook, or `git_transport.py` anti-SSRF guards.
- Reach into Story `3` (URI auth / `_rag_search`), Story `4` (`GitNexusMcpHttpProvider` / `PgAstFallbackCodegraphProvider` / `codegraph_*` tools), or Story `5` (`POLLING_24H` sweep).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-05 | Actor resource lifecycle | `codegraph_indexer_actor` w/ `DATABASE_URL` & optional GLOBAL embedding model | Resolves `AsyncEngine`, `PassthroughVaultCipher` (`ORCIA_PASSTHROUGH_MASTER_KEY`), optional `EmbeddingPort`; never hits `engine is None` purge branch | Disposes `AsyncEngine` and closes owned `httpx.AsyncClient` in `finally` on success or exception |
| REQ-06 | Git doc + AST extraction | Bare repo with `README.md`, `docs/*.md`, `.py`, symlinks, binary, `>256 KB` file | Persists `DOC_PARENT_CHILD` (`1 PARENT` `embedding=NULL` + `N CHILD`, embedded if active else `NULL`) + `AST_SYMBOL` + `code_graph_edges` | Skips symlinks, binaries, `.git`/venv/`node_modules`, and `>256 KB` files; `codegraph_enabled=False` purges disk dir and indexes via ephemeral temp clone |
| REQ-07 | Re-sync pruning | Repo deletes a doc/code file, edits a `.py` symbol, and has legacy `doc-*` stub | Single PG18 transaction removes obsolete `kb_documents` (cascading `kb_chunks`), stale chunks on modified docs, and stale `code_graph_edges` | Multi-workspace `<=128`-char keys prevent `UNIQUE` truncation collisions; verbatim `source_repo_uri` preserves Story 1 `DELETE` parity |
| REQ-08 | Reindex & RRF hygiene | PG18 with `PARENT`, `CHILD`, and 50+ `NULL`-embedding non-matching `AST_SYMBOL` chunks | Reindex skips `PARENT` & `AST_SYMBOL` (count + batch); pre-filtered RRF CTEs return matching doc chunks without `NULL`-vector crowding | Model isolation preserved (`active_model_id`); empty `query_text` with vector still returns vector hits |
| REQ-09 | Decoupled sidecar status | `codegraph_enabled=True`: sidecar down vs healthy vs `CODEGRAPH_PROVIDER=pg_ast` | `freshness_status='SYNCED'` in all 3; `codegraph_status='ERROR'` (`CODEGRAPH_SIDECAR_UNAVAILABLE`) when down, `'READY'` only when healthy or `pg_ast` | Sidecar failure logs scrubbed warning and finalizes without raising/retry-looping |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-real-git-repository-doc-and-ast-indexing-with-rrf-hygiene.md`.

- `apps/worker/src/orcia_worker/_git_repo_rag_indexer.py` *(new, `<=300` L)* -- confined repo walker (`<=256 KB`, file caps, symlink/binary/dir skips), Markdown `DOC_PARENT_CHILD` chunker, `.py` AST invocation, batched `EmbeddingPort` embedding, lightweight sidecar reachability probe (`ORCIA_CODEGRAPH_INTERNAL_TOKEN` / fallback `CODEGRAPH_INTERNAL_TOKEN`).
- `apps/worker/src/orcia_worker/codegraph_indexer.py` (`<=400` L) -- actor `AsyncEngine`/`PassthroughVaultCipher`/optional `EmbeddingPort` resolution + `finally` cleanup, `codegraph_enabled=False` purge + ephemeral temp clone, doc+AST sync call, decoupled `freshness_status`/`codegraph_status` finalization (`status_reason`, `freshness_status` fields on `CodegraphIndexExecutionResult`).
- `packages/orcia-core/src/orcia_core/rag/_internal/sql_git_rag_prune.py` *(new, `<=180` L)* -- `sync_git_repository_bundles_pg18` single-transaction upsert + stale chunk/doc/stub/`code_graph_edges` pruning.
- `packages/orcia-core/src/orcia_core/rag/_git_ast_indexer.py` (`<=160` L) -- deterministic `<=128`-char collision-free keys (`datasource_id` hash disambiguation while preserving `edge-{alias}-{file_path}-` prefix), normalized `source_uri` (strip `/` and `.git`) with verbatim `source_repo_uri` on edges.
- `packages/orcia-core/src/orcia_core/rag/_internal/{sql_reindex_chunks.py,sql_reindex_jobs.py}` -- change `chunk_role != 'AST_SYMBOL'` to `chunk_role NOT IN ('AST_SYMBOL', 'PARENT')` in `fetch_unindexed_chunks_batch_pg18`, `count_indexed_corpus_pg18`, and `create_or_replace_reindex_job_pg18`.
- `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py` -- pre-filtered `vector_candidates` (`c.embedding IS NOT NULL`) + `lexical_candidates` (`c.search_tsv @@ websearch_to_tsquery('simple', :query_text)`) CTEs with `FULL OUTER JOIN` RRF in `_SQL_HYBRID_RRF_SEARCH`.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` (`<=400` L) -- add `clear_codegraph_head_sha: bool = False` in `update_datasource_freshness_state` so clearing `codegraph_head_sha` sets `NULL`.

## Tasks & Acceptance

**Execution:**
- [x] `packages/orcia-core/src/orcia_core/rag/_git_ast_indexer.py` + `packages/orcia-core/src/orcia_core/rag/_internal/sql_git_rag_prune.py` -- bounded collision-free keys, URI normalization, and atomic PG18 upsert/prune -- `REQ-06`, `REQ-07`, `INV-1`.
- [x] `packages/orcia-core/src/orcia_core/rag/_internal/{sql_reindex_chunks.py,sql_reindex_jobs.py,sql_repository.py}` -- exclude `PARENT` from reindex queries/counts and pre-filter RRF vector/lexical CTEs -- `REQ-08`.
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` -- support explicit `codegraph_head_sha = NULL` clearing -- `REQ-06`, `REQ-09`.
- [x] `apps/worker/src/orcia_worker/{_git_repo_rag_indexer.py,_git_repo_runtime.py,codegraph_indexer.py}` -- worker PG18/cipher/optional `EmbeddingPort` bootstrap + `finally` cleanup, bounded repo Markdown/AST indexing, ephemeral `codegraph_enabled=False` clone, decoupled sidecar vs `pg_ast` status -- `REQ-05`, `REQ-06`, `REQ-07`, `REQ-09`, `INV-2`, `INV-3`.
- [x] `tests/unit/test_git_repo_rag_indexer_and_rrf_hygiene.py` + `tests/integration/api/test_git_repo_indexing_pruning_and_rrf_postgres18.py` + legacy alignments (`test_git_transport_and_codegraph_indexer.py`, `test_story_18_2_*`, `test_story_19_7_reindexing_and_blocking_postgres18.py`) -- implement `AD-17` matrix -- `INV-6`, `OKR-2`.

**Acceptance Criteria:**
- OKR-2: Executing `execute_codegraph_index_job_async` / `codegraph_indexer_actor` against a real bare Git repo populates `kb_documents`, `kb_chunks` (`PARENT`/`CHILD`/`AST_SYMBOL`), and `code_graph_edges` in PG18, prunes deleted files and legacy stubs on re-sync, excludes `PARENT` from reindex, prevents `NULL`-vector RRF crowding, sets `freshness_status='SYNCED'`, and truthfully marks `codegraph_status='ERROR'` (`CODEGRAPH_SIDECAR_UNAVAILABLE`) when `gitnexus-mcp` is unavailable unless `CODEGRAPH_PROVIDER=pg_ast` is set.

## Implementation Notes

- Split worker runtime/sidecar helpers (`resolve_worker_vault_cipher`, `resolve_optional_embedding_port_async`, `validate_and_normalize_repo_uri`, `checkout_and_index_git_repo_async`, `probe_codegraph_sidecar_async`, `resolve_codegraph_final_status`, `finalize_codegraph_success_async`, `record_auth_renewal_result_async`) into `apps/worker/src/orcia_worker/_git_repo_runtime.py` (`354 L`) alongside `apps/worker/src/orcia_worker/_git_repo_rag_indexer.py` (`346 L`) so `apps/worker/src/orcia_worker/codegraph_indexer.py` (`394 L`) and all other production modules stay strictly `<= 400 L`.

## Plan Change Log

- Added `apps/worker/src/orcia_worker/_git_repo_runtime.py` to satisfy the `<= 400 L` file ceiling while preserving all unit monkeypatch hooks on `orcia_worker.codegraph_indexer`.

## Review Triage Log

- **arch-orcia (pro):** 1 Medium (`ds_tag` truncation on long-path `edge_key` breaking `other_sharing` pruning), 3 Low (`ON CONFLICT` missing `WHERE workspace_id = EXCLUDED.workspace_id` tenant guard, `resolve_worker_vault_cipher` outside `try/finally`, embedding `decrypted_key` not added to `secrets`). All 4 fixed via `bounded_rag_key(..., tail_tag=ds_tag)`, `WHERE <table>.workspace_id = EXCLUDED.workspace_id`, moving cipher resolution inside `try:`, and appending `decrypted_key` to `secrets`.
- **edge-case-hunter (flash):** 5 findings — `ds_tag` truncation on `edge_key`, `other_sharing` missing `COALESCE(NULLIF(BTRIM(ds.uri), ''), ec.base_url)` join on `enterprise_connectors`, sidecar `result=None` / `result.isError=True`, and empty-string `embedding_model_id` in `search_hybrid_rrf`. All fixed.
- **verification-gap (flash):** 2 test gaps + `ds_tag` truncation note — added PG18 commit `v3` `codegraph_enabled=False` persistence assertions and `test_shared_repo_uri_prunes_only_target_datasource_edges_postgres18` covering multi-datasource deep-path pruning.
- **Post-fixer gate:** `PASS [gate:post-fixer]: 6/6 checks`.

## Design Notes

- **Direct `engine=None` compatibility:** Keep `execute_codegraph_index_job_async(..., engine=None)` pure-purge behavior intact for unit callers (`test_execute_codegraph_index_job_pure_purge_without_db`); resolve `AsyncEngine` + `PassthroughVaultCipher` + optional `EmbeddingPort` in `codegraph_indexer_actor` (and via optional `database_url` parameter), disposing both `httpx.AsyncClient` and `AsyncEngine` in `finally`.
- **Embedding resilience (`AD-24.6`):** Resolve active GLOBAL embedding model via `get_active_global_embedding_model_pg18`; when absent (or when `engine` is a non-`AsyncEngine` unit stub), skip client creation and persist `CHILD` chunks with `embedding=NULL`. On transient `embed_texts` error during `SOURCE_CODE` doc indexing, log scrubbed warning and fall back to `embedding=NULL`.
- **Key uniqueness & Story 1 parity:** Include a deterministic 8-hex `sha256(datasource_id)` tag and bounded hash suffix (`<=128` chars) in `doc_key`/`chunk_key`/`edge_key` while keeping `edge-{alias}-{file_path}-` prefix for `HybridRagService`. Store normalized `repo_uri` (strip `/` and `.git`) in `kb_documents.source_uri` and verbatim `repo_uri` in `code_graph_edges.{source,target}_repo_uri` to match Story 1 `DELETE` cleanup.
- **Sidecar probe decoupling:** Keep `GitNexusMcpHttpProvider` untouched (Story 4). Use a minimal 3s JSON-RPC `healthcheck` probe in `_git_repo_rag_indexer.py` with injectable `sidecar_probe` hook; when `index_runner` is injected and `sidecar_probe is None`, treat sidecar as healthy to preserve existing `index_runner` unit hooks without sockets.
- **Bare Git repo L2 test without weakening SSRF:** Seed `datasource_uri="https://github.com/org/orcia-demo.git"` and inject a thin `git_runner` rewriting only that URL to the local bare repo path with real `git` subprocess execution (`GIT_ALLOW_PROTOCOL=file`).

## Verification

### AD-17 Test Delta

| Layer | Status | Target Files | Scope & Assertions |
| :--- | :--- | :--- | :--- |
| `L1a` Unit | `Create` | `tests/unit/test_git_repo_rag_indexer_and_rrf_hygiene.py`; align `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py`, `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py` | Actor engine/cipher/embedding resolution & `finally` cleanup (success + error); Markdown `DOC_PARENT_CHILD` chunking (with & without `EmbeddingPort`); `.py` AST, symlink/binary/`>256 KB` exclusions; `<=128`-char key disambiguation; `codegraph_enabled=False` purge + ephemeral temp clone; decoupled status matrix (`gitnexus` down -> `ERROR`/`CODEGRAPH_SIDECAR_UNAVAILABLE`, healthy -> `READY`, `pg_ast` -> `READY`). |
| `L1b` Contract | `N/A` | `—` | No HTTP route, OpenAPI schema, or SSE payload changes. |
| `L2` Integration (`SharedIntegrationTopology` PG18) | `Create` | `tests/integration/api/test_git_repo_indexing_pruning_and_rrf_postgres18.py`; align `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py`, `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` | Real bare Git repo (`README.md`, `docs/*.md`, `.py`) indexed with & without `FakeDeterministicEmbeddingAdapter`; commit v2 file deletion + legacy `doc-*` stub + stale `code_graph_edges` atomic pruning; `codegraph_enabled=False` purge + PG18 persistence; `fetch_unindexed_chunks_batch_pg18` & `create_or_replace_reindex_job_pg18` skipping `PARENT` & `AST_SYMBOL`; `search_hybrid_rrf` pre-filter preventing 50+ `NULL`-vector `AST_SYMBOL` chunks from outranking matching docs; `gitnexus` down vs `pg_ast` status matrix. |
| `L3` Component / UI | `N/A` | `—` | Backend worker & RAG SQL only; zero frontend edits. |
| `L4` Eval / LLM | `N/A` | `—` | Zero LLM prompts or turn-engine orchestration edits (`$0` LLM indexing). |
| `Security` | `N/A` | `—` | Existing anti-SSRF, path-confinement, tenant isolation, and secret-scrubbing guards preserved (`tests/security/` unchanged). |
| `L5` E2E | `N/A` | `—` | Covered at worker + real Git + PG18 boundary in `L2`; Playwright E2E out of Story 2 scope. |

**Commands:**
- `.venv/bin/pytest tests/unit/test_git_repo_rag_indexer_and_rrf_hygiene.py tests/unit/connectors/test_git_transport_and_codegraph_indexer.py tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py tests/unit/test_hybrid_rag_and_tripartite.py tests/unit/test_rag_zero_embedding_and_assistant_decoupling.py tests/unit/test_rag_reindexing_and_blocking.py tests/unit/test_accostage_and_backfill_optimizations.py --no-cov -q` -- expected: all pass.
- `.venv/bin/pytest tests/integration/api/test_git_repo_indexing_pruning_and_rrf_postgres18.py tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py tests/integration/test_story_3_2b_persistence_postgres18.py --no-cov -q` -- expected: all pass.
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id story-real-git-repository-doc-and-ast-indexing-with-rrf-hygiene` -- expected: PASS (`lint-imports`=0, `diff-cover >= 80%`).
