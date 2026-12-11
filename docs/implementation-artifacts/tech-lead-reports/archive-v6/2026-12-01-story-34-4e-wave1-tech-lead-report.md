# Story 34.4e — PG18 Shared Topology: API Epics 6–7 & Auth (11 Files)

## 1. Needs Analysis

Story 34.4e migrates 11 API integration test modules covering Auth, Org Units, Composition Root, Epic 6 (Audit Ledger, FinOps, Cognitive Impact, Connector Quotas), and Epic 7 (Autonomy Contracts, Triggers Concurrency, Supervision & Rollback) from standalone per-module `PostgresContainer` / `RedisContainer` + manual `alembic` fixtures to the shared session-scoped `isolated_worker_pg18_env: SharedIntegrationTopology` fixture (`tests/integration/conftest.py`).

Eliminating per-file container boots and repeated `alembic upgrade head` / `downgrade` cycles reduces test startup overhead while preserving strict per-test isolation via template database cloning and Redis `FLUSHDB`.

## 2. Implementation Plan

1. Replace module-scoped `database_url`, `pg_url`, `pg_and_redis_urls`, and `infra_urls` fixtures (plus `testcontainers` imports, unused `DB_NAME`/`DB_USER`/credential constants, and manual `alembic` subprocess runs) in all 11 target files with `isolated_worker_pg18_env: SharedIntegrationTopology` from `tests/integration/conftest.py`.
2. Update dependent fixtures (`app_client`, `app_client_factory`, `real_lifespan_client`) and test functions to consume `isolated_worker_pg18_env.async_database_url` and `isolated_worker_pg18_env.redis_url` (removing manual `DATABASE_URL`/`REDIS_URL`/`ORCIA_ENV_FILE`/`ORCIA_ENABLE_PG_SESSION_MAKER`/`ORCIA_USE_CASSETTE_LLM` env setup where already provided by `isolated_worker_pg18_env`, while keeping test-specific env overrides such as `ORCIA_FORCE_REAL_RUNTIME`, `ORCIA_JWT_SIGNING_SECRET`, `ORCIA_PASSTHROUGH_MASTER_KEY`, `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`, and `ORCIA_ALERTS_WEBHOOK_SECRET`).
3. Verify `redis.Redis.from_url(isolated_worker_pg18_env.redis_url)` in `test_story_6_4_connector_quotas_postgres18.py`.
4. Run the verification pytest command across all 11 files, `ruff check` on all 11 files, and `scripts/lint_tests.py`, then update Section 3 with results.

## 3. Summary of Changes

Migrated all 11 Auth and Epics 6–7 API integration test files to `isolated_worker_pg18_env: SharedIntegrationTopology` (`tests/integration/_shared_topology_fixture.py` / `tests/integration/conftest.py`), removing all per-file `PostgresContainer`, `RedisContainer`, and `alembic` setup fixtures:

- `tests/integration/api/test_auth_pg_rehydration_postgres18.py`
- `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py`
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py`
- `tests/integration/api/test_epic_7_composition_root_postgres18.py`
- `tests/integration/api/test_story_6_1_audit_ledger_postgres18.py`
- `tests/integration/api/test_story_6_2_finops_postgres18.py`
- `tests/integration/api/test_story_6_3_cognitive_impact_postgres18.py`
- `tests/integration/api/test_story_6_4_connector_quotas_postgres18.py`
- `tests/integration/api/test_story_7_1_autonomy_contracts_postgres18.py`
- `tests/integration/api/test_story_7_2_triggers_concurrency_postgres18.py`
- `tests/integration/api/test_story_7_4_supervision_rollback_postgres18.py`

### Verification Results

- `.venv/bin/ruff check` on all 11 modified files: passed (`All checks passed!`).
- `.venv/bin/python scripts/lint_tests.py`: passed (`0 strict violations`).
- Container scan (`grep` for `testcontainers`, `PostgresContainer`, `RedisContainer`, `DockerContainer`) across all 11 files: 0 matches.
- `.venv/bin/pytest` across all 11 files (`-q --no-cov --tb=short`): passed (exit code `0`, 18 passed).
