# Tech Lead Report — Story 34.7: Isolate `@pytest.mark.perf` & Fix Prompt Assembly Hot-Path SQL

**Date:** 2026-12-03
**Story:** `34.7` (Epic 34, Wave 2 — arbitrates `ACTION_ITEM-26.3`)
**Status:** Completed (`§3` verified)

---

## 1. Needs Analysis

### 1.1 Context & Problem Statement
The `26_5` and `26_7` PostgreSQL 18 integration suites currently embed R6 warm prompt assembly latency checks (`5` samples using max `[-1] <= 100ms`) inside unmarked functional tests that run under `--branch` coverage instrumentation, failing at `155.77ms` (`26_5`) and `[97.66..124.03]ms` (`26_7`). Four SQL hot-path defects cause unnecessary per-turn PG18 overhead:
1. Uncached `SELECT to_regclass('public.assistant_folders')` per turn in `sql_assistant_folders.py`.
2. Unfiltered full-table `SELECT` on `org_units`, `workspaces`, and `workspace_memberships` on every request in `_topology_sync.py`.
3. Per-turn full-table `bit_xor(hashtextextended(...))` across `ontology_concepts`, `ontology_relations`, `ontology_axioms`, and `workspace_pack_activations` in `sql_ontology_context.py` / `_assistant_ontology_context.py`.
4. Hot-path `INFO` logging (`assistant_prompt_assembly_benchmarked`) on every turn in `_assistant_context_assembly.py`.

### 1.2 Scope & Guardrails
- **Allowed Code Files (7):**
  1. `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_assistant_folders.py`
  2. `apps/api/src/orcia_api/dependencies/_topology_sync.py`
  3. `packages/orcia-core/src/orcia_core/ontology/_internal/sql_ontology_context.py`
  4. `apps/api/src/orcia_api/routers/_assistant_context_assembly.py`
  5. `apps/api/src/orcia_api/routers/_assistant_ontology_context.py`
  6. `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py`
  7. `tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py`
- **Out of Scope:** `apps/web/`, `sprint-status.yaml`, unrelated packages/tests.

---

## 2. Implementation Plan

1. **Schema Readiness Caching (`sql_assistant_folders.py`):** Add instance `_tables_ready_verified` flag plus module-level `weakref.WeakSet` engine readiness cache in `SqlAssistantFoldersRepository.pg_tables_ready()` so `to_regclass('public.assistant_folders')` executes at most once per engine/lifespan.
2. **Scoped Topology Sync & Fast-Path Skip (`_topology_sync.py`):** Track last synced `(engine, timestamp)` on `auth_svc` to fast-path skip unchanged requests while still marking `request.state._orcia_topology_synced = True`. Replace all unfiltered `SELECT ... FROM org_units/workspaces/workspace_memberships` with scoped `WHERE` queries (strictly workspace-scoped when scope is present, constraint-filtered when unscoped).
3. **Watermark Invalidation & Lightweight Fingerprints (`sql_ontology_context.py`, `_assistant_ontology_context.py`, `_assistant_context_assembly.py`):**
   - Replace `bit_xor(hashtextextended(...))` in `compute_ontology_pack_fingerprint_conn` with lightweight `MAX(created_at)` / `COUNT(*)` watermark aggregates and add a process-safe monotonic ontology watermark epoch bumped on cache clear.
   - Pass `use_watermark_cache=True` from `_assistant_context_assembly.py` -> `fetch_ontology_and_rag_for_turn` -> `resolve_ranked_pg18_ontology_for_turn` so warm turns reuse cached `(global_fp, wpa_fp)` from `OntologyTurnLruCache` without per-turn SQL scans while preserving existing unit test behavior when `use_watermark_cache=False`.
   - Lower `logger.info("assistant_prompt_assembly_benchmarked", ...)` to `logger.debug(...)`.
4. **Perf Test Isolation & SQL Audit (`26_5`, `26_7`):**
   - Split R6 warm prompt assembly benchmarks into dedicated `@pytest.mark.perf` tests with `>= 20` warm samples, nearest-rank `p95 <= 50.0ms`, and SQLAlchemy `before_cursor_execute` assertions verifying zero `to_regclass`, zero `bit_xor`/`hashtextextended`, and zero unfiltered full-table scans on `org_units`/`workspaces`/`workspace_memberships` during warm turns.
   - Keep all functional PG18 assertions unmarked (`-m "not perf"`).

---

## 3. Summary of Changes

### 3.1 Files Modified (7 Code/Test Files + 1 TLR)
- `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_assistant_folders.py`: Cached `to_regclass('public.assistant_folders')` per repository instance (`_tables_ready_verified`) and per `AsyncEngine` (`_READY_ASSISTANT_FOLDER_ENGINES` `WeakSet`) with `clear_assistant_folders_readiness_caches()`.
- `apps/api/src/orcia_api/dependencies/_topology_sync.py`: Added cross-request `auth_svc` fast-path skip (`_orcia_topology_sync_meta`, TTL `30s`) while still setting `request.state._orcia_topology_synced = True`, and replaced unfiltered `SELECT`s on `org_units`, `workspaces`, and `workspace_memberships` with scoped `WHERE` queries.
- `packages/orcia-core/src/orcia_core/ontology/_internal/sql_ontology_context.py`: Replaced `bit_xor(hashtextextended(...))` full-table column hashing in `compute_ontology_pack_fingerprint_conn` with lightweight `MAX(created_at)` / `COUNT(*)` watermark aggregates and added `_ONTOLOGY_WATERMARK_EPOCH` (`get_ontology_watermark_epoch` / `bump_ontology_watermark_epoch`, bumped in `clear_ontology_readiness_caches()`).
- `apps/api/src/orcia_api/routers/_assistant_context_assembly.py`: Passed `use_watermark_cache=True` to `fetch_ontology_and_rag_for_turn` and lowered `assistant_prompt_assembly_benchmarked` from `logger.info` to `logger.debug`.
- `apps/api/src/orcia_api/routers/_assistant_ontology_context.py`: Added watermark fast-path caching (`_TURN_CACHE_WATERMARKS`, `WeakKeyDictionary` keyed by `OntologyTurnLruCache` + `(eng_tok, target_ws)` + epoch/TTL) when `use_watermark_cache=True`, skipping per-turn ontology/pack SQL scans on warm turns while preserving direct unit-test semantics when `use_watermark_cache=False`.
- `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py`: Isolated R6 warm prompt assembly into `@pytest.mark.perf` (`test_story_26_5_warm_prompt_assembly_latency_perf_postgres18`) over 20 warm samples asserting `p95 <= 50ms` and zero warm `to_regclass` / ontology hash scans / unfiltered topology scans; kept functional assertions unmarked (`-m "not perf"`).
- `tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py`: Isolated R6 warm prompt assembly into `@pytest.mark.perf` (`test_story_26_7_warm_prompt_assembly_latency_perf_postgres18`) over 20 warm samples asserting `p95 <= 50ms` and zero warm `to_regclass` / ontology hash scans / unfiltered topology scans; kept functional and Alembic tests unmarked (`-m "not perf"`).

### 3.2 Before / After Metrics (`ACTION_ITEM-26.3`)
- **Story 26.5 warm PG18 prompt assembly:** `155.77ms` (5 samples, max `[-1]`) -> **`p50=35.779ms`, `p95=44.126ms`** (20 warm samples, `--no-cov`, `0` `to_regclass` / `0` ontology queries / `0` unfiltered topology scans).
- **Story 26.7 warm PG18 prompt assembly:** `[97.66..124.03]ms` (5 samples, max `[-1]`) -> **`p50=26.13ms`, `p95=33.86ms`** (20 warm samples, `--no-cov`, `0` `to_regclass` / `0` ontology queries / `0` unfiltered topology scans).

### 3.3 Verification
- `.venv/bin/pytest tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py -m perf --no-cov -q --tb=short`: `2 passed` (`p95=44.126ms` / `33.86ms <= 50ms`).
- `.venv/bin/pytest tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py -m "not perf" --no-cov -q --tb=short`: `3 passed`.
- `.venv/bin/pytest tests/unit/test_accostage_and_backfill_optimizations.py tests/unit/test_prompt_assembly_cache_and_perf.py tests/unit/test_story_29_1_scope_resolution.py tests/unit/test_story_29_2_workspace_patch_and_sync.py tests/unit/test_story_26_5_coverage_branches.py --no-cov -q --tb=short`: `24 passed`.
- `.venv/bin/pytest tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py --no-cov -q --tb=short`: `3 passed`.
- `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: `Success: no issues found in 915 source files`.
- `.venv/bin/lint-imports`: `Contracts: 5 kept, 0 broken`.
- `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`.
- `.venv/bin/ruff check` & `.venv/bin/ruff format --check` on touched files: `All checks passed!`, `7 files already formatted`.
