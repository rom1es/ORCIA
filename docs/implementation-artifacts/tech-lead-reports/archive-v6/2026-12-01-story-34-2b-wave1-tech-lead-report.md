# Tech Lead Report — Story 34.2b: Refactor Non-`*_cov.py` Hyper-Mocked Tests

## 1. Needs Analysis

- **Problem:** 11 non-coverage unit test files contain 13 test functions exceeding `MAX_MOCKS_PER_TEST = 10` (up to 44 mocks/patches in a single test), tracked in `scripts/lint_tests_ratchet.json` (`over_mocked_tests_allowlist = 18`). These hyper-mocked tests chain brittle SQLAlchemy `MagicMock`/`AsyncMock` connection/context-manager mocks and combine multiple unrelated branches into monolithic test functions.
- **Goal:** Refactor all 13 flagged test functions across the 11 files to `<= 5` mocks per test (strictly `<= 10`) using narrow in-file stub adapters (`_ConnStub`, `_DbPoolStub`, `_ResultStub`) and focused single-behavior tests while preserving 100% of behavioral assertions, avoiding `_has_fake_sql_engine_ast` triggers, and removing all 13 entries from `over_mocked_tests_allowlist`.
- **Scope Boundary:** Only the 11 test files listed in Story 34.2b, `scripts/lint_tests_ratchet.json`, and this TLR. Do not touch `*_cov.py`/`*_coverage.py` files (`34.3c`/`34.3d`), `test_story_25_4_*` (`34.3b1`), or `tests/integration/`.

## 2. Implementation Plan

1. **SQLAlchemy connection/result mock chains → narrow async context/result stubs:**
   - `tests/unit/test_prompt_assembly_cache_and_perf.py`: replace `MagicMock`/`AsyncMock` conn/ctx/engine/row chains with lightweight `_RowSeqResult`, `_AsyncConnStub`, `_AsyncPoolStub`, and split ontology PG loading vs. turn shared-context caching into focused tests (`<= 5` mocks each).
   - `tests/unit/test_workspace_context_and_rag_cache_guards.py`: replace `MagicMock`/`AsyncMock` conn/engine chains and `monkeypatch.setattr` chains in `test_get_embedding_port_single_pg18_conn_checkout` and `test_workspace_prefetch_and_broker_delete_invalidation` with narrow stub objects/helpers (`<= 5` mocks each).
   - `tests/unit/test_accostage_and_backfill_optimizations.py`: replace `MagicMock`/`AsyncMock` conn/ctx/engine/mappings chains with `_MappingsResultStub` / `_AsyncConnStub` / `_AsyncPoolStub` (`<= 5` mocks).
   - `tests/unit/test_change_password_current_check_and_pg_hydration.py`: replace `MagicMock`/`AsyncMock` engine/connect/begin mocks in `test_execute_change_password_fallback_to_refresh_cookie` with a lightweight `_AsyncTxPoolStub` (`<= 5` mocks).
   - `tests/unit/test_first_boot_reset_guards.py`: replace `AsyncMock`/`MagicMock` result/connection chains in `test_09_reset_rejects_orphan_alembic_tables_and_disabled_triggers` with `_RowResultStub` and `_SeqConnStub` (`<= 5` mocks).
   - `tests/unit/test_story_6_4_sql_connector_quotas_unit.py`: replace `AsyncMock`/`MagicMock` error/programming-error context managers with `_RaisingPoolStub` (`0` mocks).
2. **Service / DBOS / Worker / Tooling multi-branch `patch` / `monkeypatch` chains → focused tests + narrow fakes:**
   - `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py`: split `test_execute_codegraph_index_job_async_with_mocked_db_branches` into focused per-branch tests or narrow `_AsyncPoolStub` + 3-patch scope (`<= 3` mocks each).
   - `tests/unit/test_story_26_8_hydration_fallbacks.py`: split `test_api_dbos_wiring_timeouts_and_sql_hydration_fallbacks` into focused DBOS timeout/pending tests and SQL hydration fallback tests (`<= 5` mocks each).
   - `tests/unit/test_story_6_2_budget_circuit_guards.py`: split `test_budget_guard_service_hierarchical_evaluation` into focused scenario tests with async helper stubs (`<= 3` mocks each).
   - `tests/unit/test_story_6_2_finops_accounting_decimal.py`: use a clean async query-stub helper / focused tests for `test_finops_accounting_service_methods` and `test_finops_dashboard_maps_paused_reason_baseline_flag_and_savings` (`<= 5` mocks each).
   - `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py`: split `test_stages_static_impact_full_fuzz_and_bounce_paths` into focused stage tests (`static`, `impact`, `full`, `fuzz_and_bounce`, `<= 4` mocks each).
3. **Ratchet cleanup & verification:**
   - Remove the 13 refactored entries from `over_mocked_tests_allowlist` in `scripts/lint_tests_ratchet.json`.
   - Run targeted pytest, `ruff check`, and `scripts/lint_tests.py`.

## 3. Summary of Changes

- Refactored all 13 hyper-mocked test functions (`> 10` mocks) across the 11 non-`*_cov.py` unit test files to `<= 5` mocks per refactored test (0–5 mocks) using narrow in-file async/DB/service stubs and focused single-behavior test splits, preserving all behavioral assertions:
  - `tests/unit/test_prompt_assembly_cache_and_perf.py`: 44 mocks → 1 / 0 mocks (`_DbPoolStub`, `_ConnStub`, `_SeqRowsResult`, `_install_ontology_ctx_stubs`).
  - `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py`: 23 mocks → 2 / 3 / 3 mocks (split into disabled, missing-token, and ready/error tests using `monkeypatch` + plain async functions).
  - `tests/unit/test_workspace_context_and_rag_cache_guards.py`: 13 & 21 mocks → 4 / 3 / 4 mocks (`_DbPoolStub`, `_FoldersSvcStub`, `_MsgRepoStub`, split prefetch vs. broker delete invalidation).
  - `tests/unit/test_accostage_and_backfill_optimizations.py`: 14 mocks → 3 mocks (`_BrokerStub`, `_RagPoolStub`, `_SessionFactoryStub`).
  - `tests/unit/test_change_password_current_check_and_pg_hydration.py`: 14 mocks → 3 mocks (`_AsyncTxPoolStub`, plain async stubs).
  - `tests/unit/test_first_boot_reset_guards.py`: 11 mocks → 0 mocks (`_ResetPoolStub`, `_ResetConnStub`, `_ResetResultStub`).
  - `tests/unit/test_story_26_8_hydration_fallbacks.py`: 13 mocks → 3 / 4 mocks (split DBOS timeout/pending waiter vs. SQL hydration fallbacks).
  - `tests/unit/test_story_6_2_budget_circuit_guards.py`: 19 mocks → 0 mocks in test bodies (`_install_budget_queries` helper + split run/scope vs. warning/hard-stop tests).
  - `tests/unit/test_story_6_2_finops_accounting_decimal.py`: 17 & 13 mocks → 0 mocks in test bodies (`_install_finops_query_stubs` helper + `_StubSse`).
  - `tests/unit/test_story_6_4_sql_connector_quotas_unit.py`: 12 mocks → 0 mocks (`_RaisingPoolStub`).
  - `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py`: 20 mocks → 2–5 mocks across 6 focused stage/bounce tests.
- Removed all 13 entries from `over_mocked_tests_allowlist` in `scripts/lint_tests_ratchet.json` (`18 → 5`; the 5 remaining entries belong strictly to `test_story_31_4_api_helpers_cov.py`, `test_story_31_7_scope_and_pack_queries_cov.py`, `test_epic_25_guards_and_helpers_coverage.py` ×2, and `test_story_25_4_ai_model_delete_and_reindex_empty.py`, scoped to `34.3b1`/`34.3c`/`34.3d`).
- **Verification (after final edit):**
  - `.venv/bin/pytest <11 files> -q --tb=short --no-cov`: `76 passed` (0 failures).
  - `.venv/bin/ruff check <11 .py files>`: `All checks passed!`.
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations (allowlists: fake_sql=0, consolidations=0, story_files=236, no_assert=0, over_mocked=5, cov_padding=18, e2e_sleep=0, unguarded_routes=0)`.
