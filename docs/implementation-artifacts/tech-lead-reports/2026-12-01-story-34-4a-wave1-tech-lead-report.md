# Tech Lead Report — Story 34.4a: PG18 Shared Topology (High-Leverage Fixture Helpers)

**Story:** `34.4a` (`epic-34.md`)
**Date:** 2026-12-01
**Wave:** Wave 1 — Integration Speedup Lot A

## 1. Needs Analysis

Seven shared integration helper modules in `tests/integration/` and `tests/integration/api/` currently spin up standalone `PostgresContainer`, `RedisContainer`, or `DockerContainer("chrislusf/seaweedfs:4.17")` instances per test module and execute manual `alembic upgrade head` runs. This causes redundant container boots across 12+ downstream PG18 integration test suites.

Rewiring these 7 helper modules to delegate to the session-scoped, xdist-isolated `isolated_worker_pg18_env: SharedIntegrationTopology` fixture (`tests/integration/conftest.py`) eliminates standalone container boots while preserving existing helper return signatures and downstream test behavior.

## 2. Implementation Plan

1. **Rewire fixture helpers to `isolated_worker_pg18_env: SharedIntegrationTopology`:**
   - `tests/integration/_story_31_4_pack_fixture.py`: delegate `pg18_url` to `isolated_worker_pg18_env.async_database_url`; keep `run_alembic_head` and seed/zip helpers intact.
   - `tests/integration/_story_31_5_fixture.py`: delegate `pg18_and_seaweed_urls_315` to `(isolated_worker_pg18_env.async_database_url, isolated_worker_pg18_env.s3_endpoint_url)`; keep `seed_story_31_5_entities`.
   - `tests/integration/api/_pg18_story_26_4b_helpers.py`: delegate `pg18_db_url` to `isolated_worker_pg18_env.async_database_url`; keep `configure_pg18_test_env` and `bootstrap_admin_and_workspace`.
   - `tests/integration/api/_pg18_story_26_5_helpers.py`: delegate `pg_and_redis_urls` to `(isolated_worker_pg18_env.async_database_url, isolated_worker_pg18_env.redis_url)`; keep `real_lifespan_client_factory` and `seed_pg18_ontology_rag_and_blackboard`.
   - `tests/integration/api/_story_17_3_fixtures.py`: delegate `database_url` to `isolated_worker_pg18_env.async_database_url`; keep `app_client_factory`, `reset_iam_test_db`, `seed_day0_admin_user`, and `count_grants_by_id`.
   - `tests/integration/api/_story_29_2_pg18_boot.py` (+ optional fixture arg in `tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py`): add optional `isolated_worker_pg18_env: SharedIntegrationTopology | None = None` to `boot_real_app_pg18` (falling back to `os.environ["DATABASE_URL"]` if already configured, with zero container fallback) and pass `isolated_worker_pg18_env` from the Story 29.2 test.
   - `tests/integration/api/_story_30_3_fixtures.py`: delegate `pg18_and_redis74_urls` to `(isolated_worker_pg18_env.async_database_url, isolated_worker_pg18_env.redis_url)`; retain `prepare_sock_dir` (imported by `test_story_16_3_dual_mode_processes_api.py`) and all topology/seed helpers.
2. **AD-17 Test Delta:** N/A for new test creation — existing downstream PG18 suites (`test_story_17_3*`, `test_story_26_4b*`, `test_story_29_2*`, `test_story_30_3*`, `test_story_31_4*`) exercise all modified fixtures end-to-end against real PG18/Redis/SeaweedFS.
3. **Verification:** Run Story 34.4a's targeted pytest command (`--no-cov --tb=short`), `.venv/bin/ruff check` on all modified `.py` files, and `.venv/bin/python scripts/lint_tests.py`.

## 3. Summary of Changes

- Rewired all 7 high-leverage fixture helper modules to delegate to `isolated_worker_pg18_env: SharedIntegrationTopology` (`tests/integration/conftest.py`) and removed all standalone `PostgresContainer` / `RedisContainer` / `DockerContainer` boots from them:
  - `tests/integration/_story_31_4_pack_fixture.py` (`pg18_url`)
  - `tests/integration/_story_31_5_fixture.py` (`pg18_and_seaweed_urls_315`)
  - `tests/integration/api/_pg18_story_26_4b_helpers.py` (`pg18_db_url`)
  - `tests/integration/api/_pg18_story_26_5_helpers.py` (`pg_and_redis_urls`)
  - `tests/integration/api/_story_17_3_fixtures.py` (`database_url`)
  - `tests/integration/api/_story_29_2_pg18_boot.py` (`boot_real_app_pg18` accepting optional `isolated_worker_pg18_env: SharedIntegrationTopology | None = None`, plus passing `isolated_worker_pg18_env` in `tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py`)
  - `tests/integration/api/_story_30_3_fixtures.py` (`pg18_and_redis74_urls`, preserving `prepare_sock_dir` for `test_story_16_3_dual_mode_processes_api.py`)
- Verification:
  - `.venv/bin/pytest tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py tests/integration/api/test_story_26_4b_pg18_migration.py tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py tests/integration/api/test_story_30_3_pending_runs_and_live_guard_postgres18.py tests/integration/test_story_31_4_hardening_guards_postgres18.py -q --no-cov --tb=short` → `6 passed` (`...... [100%]`, exit code `0`).
  - `.venv/bin/ruff check` on all 8 modified `.py` files → `All checks passed!` (exit code `0`).
  - `.venv/bin/python scripts/lint_tests.py` → `PASS [lint-tests]: 0 strict violations` (`test_loc=169138`, down from `169341`).
  - Verified `0` remaining `testcontainers` / `DockerContainer` / `PostgresContainer` / `RedisContainer` references in all modified files.
