# Tech Lead Report — Story 34.2a: Alembic SQL Assertions, Session `create_app()`/`openapi()`, Slow AST Scanners & `pytest-xdist` Validation

## 1. Needs Analysis

Story 34.2a hardens Alembic migration reversibility verification and eliminates redundant `create_app()` / `.openapi()` construction and duplicate repo-wide AST/file scans across the fast contract and architectural audit test suite:

1. **Alembic reversibility assertion gap (`no_assertion_tests_allowlist = 1 → 0`):** `test_alembic_26_4a_upgrade_downgrade_upgrade_reversibility` previously executed `alembic downgrade` and `alembic upgrade head` without querying PG18 system catalogs to verify DDL state changes, requiring an allowlist exemption in `scripts/lint_tests_ratchet.json`.
2. **Duplicate `create_app()` / `.openapi()` calls:** Four contract and route-audit test files (`test_openapi_contract.py`, `test_openapi_security.py`, `test_story_26_9_duplicate_thread_turn_removal.py`, `test_story_26_10_epic_26_closure_ast_and_routes_audit.py`) each built a fresh FastAPI application and generated the full OpenAPI 3.1 schema repeatedly (~8.5s per call).
3. **Duplicate AST/file walks:** Five repo-wide scanner suites (`test_stage3_coverage_and_impact_recall.py`, `test_i18n_backend_catalog_and_english_dev_audit.py`, `test_lint_tests_ratchet.py`, `test_codebase_architectural_anti_patterns_audit.py`, `test_core_domain_isolation.py`) re-walked directories, re-read files, or re-parsed ASTs already cached in `RepoSourceIndex`, or ran `run_ratchet` against `REPO_ROOT` twice.

## 2. Implementation Plan

1. **PG18 Catalog Assertions (`test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` + `scripts/lint_tests_ratchet.json`):**
   - Add `_inspect_26_4a_schema(pg_url)` querying `information_schema.tables`, `pg_indexes`, and `pg_constraint` (`pg_get_constraintdef`) after `downgrade 20261120_2403` and after `upgrade head`.
   - Remove the test from `no_assertion_tests_allowlist` in `scripts/lint_tests_ratchet.json` (`1 → 0`).
2. **Session-Scoped Read-Only App & OpenAPI Schema (`tests/conftest.py` + 4 contract/audit test files):**
   - Expose session-scoped `shared_readonly_fastapi_app` (lazy-importing `orcia_api.main.create_app` under clean env) and `shared_openapi_schema` in `tests/conftest.py`.
   - Reuse these fixtures across `test_openapi_contract.py`, `test_openapi_security.py`, `test_story_26_9_duplicate_thread_turn_removal.py`, and `test_story_26_10_epic_26_closure_ast_and_routes_audit.py`.
3. **Cached Repo AST & File Walks (5 scanner suites):**
   - Reuse `RepoSourceIndex` (`idx.parse_ast`, `idx.read_text`, `idx.files_under_many`) in `test_i18n_backend_catalog_and_english_dev_audit.py`, `test_codebase_architectural_anti_patterns_audit.py`, `test_core_domain_isolation.py`, and `test_stage3_coverage_and_impact_recall.py`.
   - Scope `test_lint_tests_cli_flags_on_mini_repo` in `test_lint_tests_ratchet.py` so `lint_tests_main` runs `run_ratchet` against the temporary `mini_repo` instead of re-scanning `REPO_ROOT` a second time.

## 3. Summary of Changes

- Modified `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` and `scripts/lint_tests_ratchet.json` (`no_assertion_tests_allowlist`: `1 → 0`).
- Modified `tests/conftest.py`, `tests/contract/test_openapi_contract.py`, `tests/unit/test_openapi_security.py`, `tests/unit/test_story_26_9_duplicate_thread_turn_removal.py`, and `tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py` to share `shared_readonly_fastapi_app` and `shared_openapi_schema`.
- Modified `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`, `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py`, `tests/unit/tooling/test_lint_tests_ratchet.py`, `tests/unit/test_codebase_architectural_anti_patterns_audit.py`, and `tests/unit/core/test_core_domain_isolation.py` to reuse cached ASTs/file lists without weakening any invariant.
- Verified all 9 fast test files (including `pytest-xdist`), PG18 Alembic reversibility integration test, `scripts/lint_tests.py` (`no_assert=0`), and `ruff check`.
