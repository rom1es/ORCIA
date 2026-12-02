# Tech Lead Report — Story 34.4d: PG18 Shared Topology — Root Epics 22–24 (7 Files)

## 1. Needs Analysis

- **Problem:** Seven root integration test modules from Epics 22–24 each boot dedicated `PostgresContainer("pgvector/pgvector:pg18")` (and `RedisContainer("redis:7.4.2-alpine")` in 4 files) and run `alembic upgrade head` per module, adding container cold-start and migration overhead to the Layer 2 integration suite.
- **Goal:** Migrate all 7 files to the session-scoped `isolated_worker_pg18_env: SharedIntegrationTopology` fixture from `tests/integration/conftest.py`, eliminating all standalone container launches while preserving every HTTP/PG18/Redis/Alembic/reset assertion.
- **Scope (`Modified Files`):**
  1. `tests/integration/test_story_22_1_workspaces_permissions_pg18.py`
  2. `tests/integration/test_story_22_2_waivers_and_org_invite_pg18.py`
  3. `tests/integration/test_story_22_3_folders_notifications_broker_pg18.py`
  4. `tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py`
  5. `tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py`
  6. `tests/integration/test_story_24_3_mcp_audit_and_redis_postgres18.py`
  7. `tests/integration/test_story_24_5_accostage_and_inbox_help_postgres18.py`
- **Out of Scope:** The 5 justified standalone container files (`test_real_containers.py`, `test_story_7_0b_opensearch_log_sink_container.py`, `test_story_3_2f_real_api_run_and_restart_postgres18.py`, `test_story_3_2s_dbos_postgres18.py`, `test_story_26_4a_redis_locks_outbox_ddl_postgres18.py`), `conftest.py`, and production code.

## 2. Implementation Plan

- **AD-17 Test Delta:** Extend/migrate the 7 existing Layer 2 integration test files in-place (`N/A` for unit, security, frontend, E2E).
- **Migration Pattern per File:**
  - Replace `PostgresContainer` / `RedisContainer` imports and module-scoped `database_url` / `infra_urls` fixtures with `isolated_worker_pg18_env: SharedIntegrationTopology` (`from tests.integration._shared_topology_fixture import SharedIntegrationTopology`).
  - Use `isolated_worker_pg18_env.async_database_url` (and `isolated_worker_pg18_env.redis_url` where Redis client access is needed).
  - Rely on `isolated_worker_pg18_env` for `DATABASE_URL`, `REDIS_URL`, `ORCIA_ENV_FILE`, `ORCIA_ENABLE_PG_SESSION_MAKER`, and `ORCIA_USE_CASSETTE_LLM`, while keeping per-test `ORCIA_JWT_SIGNING_SECRET`, `ORCIA_PASSTHROUGH_MASTER_KEY`, `ORCIA_ENV`, and `ORCIA_LLM_ALLOWED_PRIVATE_HOSTS` overrides intact.
  - Retain `_run_alembic` in `24_2` and `24_3` solely for the explicit upgrade/downgrade/upgrade roundtrip tests, removing redundant `upgrade head` calls in composition-root tests since the template-cloned worker database is already at `head`.
- **Verification Plan:**
  - Run `.venv/bin/pytest` on all 7 files with `-q --no-cov --tb=short`.
  - Run `.venv/bin/ruff check` on all 7 files.
  - Run `.venv/bin/python scripts/lint_tests.py`.
  - Verify zero remaining `testcontainers` / `*Container` references in the 7 files.

## 3. Summary of Changes

- **Migrated Integration Test Files (7):**
  - `tests/integration/test_story_22_1_workspaces_permissions_pg18.py`: Removed `PostgresContainer` and module-scoped `database_url` fixture; migrated `app_client_factory` and test body to `isolated_worker_pg18_env: SharedIntegrationTopology`.
  - `tests/integration/test_story_22_2_waivers_and_org_invite_pg18.py`: Removed `PostgresContainer` and module-scoped `database_url` fixture; migrated `app_client_factory` and test body to `isolated_worker_pg18_env: SharedIntegrationTopology`.
  - `tests/integration/test_story_22_3_folders_notifications_broker_pg18.py`: Removed `PostgresContainer` and module-scoped `database_url` fixture; migrated `app_client_factory` and test body to `isolated_worker_pg18_env: SharedIntegrationTopology`.
  - `tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py`: Removed `PostgresContainer`, `RedisContainer`, and `infra_urls` fixture; migrated test body to `isolated_worker_pg18_env: SharedIntegrationTopology`.
  - `tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py`: Removed `PostgresContainer`, `RedisContainer`, and `infra_urls` fixture; migrated both Alembic roundtrip and composition-root tests to `isolated_worker_pg18_env: SharedIntegrationTopology` (keeping `_run_alembic` only for the `20261120_2402` upgrade/downgrade/head roundtrip).
  - `tests/integration/test_story_24_3_mcp_audit_and_redis_postgres18.py`: Removed `PostgresContainer`, `RedisContainer`, and `infra_urls` fixture; migrated both Alembic roundtrip and composition-root/Redis tests to `isolated_worker_pg18_env: SharedIntegrationTopology` (`async_database_url` + `redis_url`).
  - `tests/integration/test_story_24_5_accostage_and_inbox_help_postgres18.py`: Removed `PostgresContainer`, `RedisContainer`, and `infra_urls` fixture; migrated test body to `isolated_worker_pg18_env: SharedIntegrationTopology`.
- **Verification Results:**
  - `.venv/bin/pytest tests/integration/test_story_22_1_workspaces_permissions_pg18.py tests/integration/test_story_22_2_waivers_and_org_invite_pg18.py tests/integration/test_story_22_3_folders_notifications_broker_pg18.py tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py tests/integration/test_story_24_3_mcp_audit_and_redis_postgres18.py tests/integration/test_story_24_5_accostage_and_inbox_help_postgres18.py -q --no-cov --tb=short`: `9 passed` (`......... [100%]`, exit 0).
  - `.venv/bin/ruff check` on all 7 modified `.py` files: `All checks passed!`.
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`.
  - Standalone container grep across the 7 files: `0` remaining `testcontainers` / `PostgresContainer` / `RedisContainer` / `DockerContainer` references.
