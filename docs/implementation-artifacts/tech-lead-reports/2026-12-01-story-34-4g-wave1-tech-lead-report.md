# Story 34.4g — PG18 Shared Topology: API Epics 19–20 (8 Files)

## 1. Needs Analysis

- **Context:** The 8 API integration test files covering Epics 19–20 (`test_story_19_3_*` through `test_story_20_4_*`) currently each spin up an independent module-scoped `PostgresContainer("pgvector/pgvector:pg18")` and run `alembic` migrations via subprocess in a `database_url` fixture.
- **Goal:** Migrate all 8 files to the canonical session-scoped `isolated_worker_pg18_env: SharedIntegrationTopology` fixture from `tests/integration/conftest.py` (`34.4a`), eliminating standalone `PostgresContainer` instances and redundant per-file `alembic` subprocess runs while preserving all functional, schema, security, and SQL persistence assertions.
- **AD-17 Test Delta:** Extend/update only the 8 existing integration test files in `tests/integration/api/`; all other layers are `N/A`.

## 2. Implementation Plan

1. Replace the `PostgresContainer` + `alembic` `database_url` fixture in each of the 8 files with a function-scoped `database_url` fixture delegating to `isolated_worker_pg18_env.async_database_url` (or passing `isolated_worker_pg18_env` directly).
2. Remove unused standalone container imports (`testcontainers`, `subprocess`, `quote_plus`, unused `os`/`sys`/`REPO_ROOT`/`DB_*` constants).
3. Ensure `create_async_engine` instances are properly disposed (`try ... finally: await engine.dispose()`) across test functions to keep template-cloned worker DB resets clean.
4. Run the targeted Story 34.4g pytest command, `ruff check` on all 8 files, `scripts/lint_tests.py`, and `scripts/check_implementation_docs.py`.

## 3. Summary of Changes

- Migrated all 8 Epics 19–20 API PG18 integration files to `isolated_worker_pg18_env: SharedIntegrationTopology` (`tests/integration/conftest.py`), removing 8 standalone `PostgresContainer` fixtures and per-file `alembic` subprocess runs:
  - `tests/integration/api/test_story_19_3_ai_models_connection_test_postgres18.py`
  - `tests/integration/api/test_story_19_5_ai_models_usage_postgres18.py`
  - `tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py`
  - `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py`
  - `tests/integration/api/test_story_20_1_org_delegation_and_audit_postgres18.py`
  - `tests/integration/api/test_story_20_2_ontology_promotions_postgres18.py`
  - `tests/integration/api/test_story_20_3_user_preferences_and_mcp_postgres18.py`
  - `tests/integration/api/test_story_20_4_profile_summary_postgres18.py`
- Added missing `await engine.dispose()` cleanup (and `await client.aclose()` in `19_3`) across `19_3`, `19_5`, and `19_7` so asyncpg pools close cleanly before template DB resets.
- **Verification:**
  - Story 34.4g targeted pytest suite (8 files): `13 passed` (`exit 0`).
  - `.venv/bin/ruff check` on all 8 modified files: `All checks passed!`.
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`.
  - Standalone container grep across the 8 files: `0` remaining `PostgresContainer` / `testcontainers` / `alembic` usages.
