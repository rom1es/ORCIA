# Tech Lead Report — Story 34.4h: PG18 Shared Topology — API Epics 25–29 (7 Files)

- **Story:** `34.4h` (Wave 1 — Integration Speedup Lot H)
- **Date:** `2026-12-01`
- **Status:** Completed

## 1. Needs Analysis

Seven Layer 2 API integration test modules covering Epics 25–29 previously booted per-module `PostgresContainer("pgvector/pgvector:pg18")`, `RedisContainer("redis:7.4.2-alpine")` / `DockerContainer("redis:7.4.2-alpine")`, and executed `alembic upgrade head` subprocesses inside each module fixture:

1. `tests/integration/api/test_story_25_1_personal_workspace_postgres18.py`
2. `tests/integration/api/test_story_25_3_orchestration_zero_demo_postgres18.py`
3. `tests/integration/api/test_story_25_5_assistant_chat_only_and_rag_guard_postgres18.py`
4. `tests/integration/api/test_story_26_1_assistant_security_postgres18.py`
5. `tests/integration/api/test_story_26_3_redis_multi_worker_turns_postgres18.py`
6. `tests/integration/api/test_story_26_10_multi_worker_sse_stop_recovery_postgres18.py`
7. `tests/integration/api/test_story_29_1_autonomous_runs_and_finops_pg18.py`

Per Epic 34 (`34.4h`), these 7 files must migrate to the session-scoped, worker-isolated `isolated_worker_pg18_env: SharedIntegrationTopology` fixture (`tests/integration/conftest.py`), leaving zero standalone container definitions in the modified files while preserving all real PG18 + Redis + Composition Root assertions.

## 2. Implementation Plan

1. Replace each module-scoped `PostgresContainer` / `RedisContainer` / `DockerContainer` and `alembic upgrade head` subprocess fixture in the 7 target files with `isolated_worker_pg18_env: SharedIntegrationTopology`.
2. Derive `async_database_url` and `redis_url` from `isolated_worker_pg18_env`, keeping each test's specific environment overrides (`ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`, `ORCIA_FORCE_REAL_RUNTIME`, `ORCIA_ENV`, `ORCIA_USE_CASSETTE_LLM`, `ORCIA_LLM_ALLOWED_PRIVATE_HOSTS`, `ORCIA_ASSISTANT_LIVENESS_TTL_S`, signing/vault keys).
3. Remove unused container imports, `REPO_ROOT`, and per-file DB credential constants.
4. Verify zero standalone containers remain in the 7 files, and run `.venv/bin/ruff check`, Story 34.4h's `.venv/bin/pytest ... -q --no-cov --tb=short`, and `.venv/bin/python scripts/lint_tests.py`.

## 3. Summary of Changes

- Migrated all 7 Epics 25–29 API integration test modules to `isolated_worker_pg18_env: SharedIntegrationTopology`, eliminating 7 standalone `PostgresContainer` fixtures, 4 standalone Redis container fixtures (`RedisContainer` / `DockerContainer`), and 7 per-module `alembic upgrade head` subprocess invocations.
- **Verification Results:**
  - `.venv/bin/ruff check` on all 7 modified `.py` files: `All checks passed!` (exit 0).
  - `.venv/bin/pytest tests/integration/api/test_story_25_1_personal_workspace_postgres18.py tests/integration/api/test_story_25_3_orchestration_zero_demo_postgres18.py tests/integration/api/test_story_25_5_assistant_chat_only_and_rag_guard_postgres18.py tests/integration/api/test_story_26_1_assistant_security_postgres18.py tests/integration/api/test_story_26_3_redis_multi_worker_turns_postgres18.py tests/integration/api/test_story_26_10_multi_worker_sse_stop_recovery_postgres18.py tests/integration/api/test_story_29_1_autonomous_runs_and_finops_pg18.py -q --no-cov --tb=short`: `7 passed` (exit 0).
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations` (exit 0).
