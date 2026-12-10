# Tech Lead Report — Story 34.4c: PG18 Shared Topology — Root Core, Wiring & Packs (9 Files)

## 1. Needs Analysis

Nine integration test files under `tests/integration/` currently boot standalone `DockerContainer("pgvector/pgvector:pg18")`, `PostgresContainer`, `RedisContainer`, and `DockerContainer("chrislusf/seaweedfs:4.17")` instances per module/test and run `alembic upgrade head` from scratch. Migrating them to the session-scoped `isolated_worker_pg18_env: SharedIntegrationTopology` fixture (`tests/integration/conftest.py`) eliminates redundant container boots and Alembic runs while preserving full PostgreSQL 18, Redis 7.4, and SeaweedFS S3 isolation per `pytest-xdist` worker via `template_db` cloning.

**AD-17 Test Delta Scope:**
- `Extend` / `Modify`: Migrate the 9 assigned integration test files in `tests/integration/` to `isolated_worker_pg18_env: SharedIntegrationTopology`.
- `N/A`: `tests/unit/`, `apps/`, `packages/`, `tests/e2e/`, and the 5 justified standalone container files remain untouched.

## 2. Implementation Plan

Migrate each of the 9 files strictly per the canonical `SharedIntegrationTopology` recipe:
1. `tests/integration/db/test_story_31_1_declarative_packs_v2_postgres18.py`: Replace `pg18_url` (`DockerContainer`) fixture with `isolated_worker_pg18_env: SharedIntegrationTopology`, keeping `_run_alembic` for the explicit `downgrade`/`upgrade` assertion on the isolated cloned DB.
2. `tests/integration/test_story_31_2_pack_import_and_day0_postgres18_s3.py`: Replace `pg18_and_seaweed_urls` (`DockerContainer` PG18 + SeaweedFS) fixture with `isolated_worker_pg18_env: SharedIntegrationTopology`.
3. `tests/integration/test_story_3_2b_persistence_postgres18.py`: Replace standalone PG18 `DockerContainer`, socket helper, and initial `alembic upgrade head` with `isolated_worker_pg18_env: SharedIntegrationTopology` (using `dbos_system_database_url` and `async_database_url`), retaining idempotent backfill scripts `00..06`.
4. `tests/integration/test_story_3_2c_outbox_postgres18.py`: Replace standalone PG18 `DockerContainer` and socket helper with `isolated_worker_pg18_env: SharedIntegrationTopology`, retaining the `downgrade("0011_story_3_2")` / `upgrade("head")` check and backfill scripts `00..06`.
5. `tests/integration/test_composition_root_zero_ram_silo_postgres18.py`: Replace `infra_urls` (`PostgresContainer` + `RedisContainer`) with `isolated_worker_pg18_env: SharedIntegrationTopology`.
6. `tests/integration/test_contextual_help_and_accostage_postgres18.py`: Replace `infra_urls` (`PostgresContainer` + `RedisContainer`) with `isolated_worker_pg18_env: SharedIntegrationTopology`.
7. `tests/integration/test_declarative_packs_and_wizards_postgres18.py`: Replace `infra_urls` (`PostgresContainer` + `RedisContainer`) with `isolated_worker_pg18_env: SharedIntegrationTopology`.
8. `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py`: Replace standalone PG18 `DockerContainer`, socket helper, and `alembic upgrade head` with `isolated_worker_pg18_env: SharedIntegrationTopology`, retaining backfills `00..06` and embedding mapping setup.
9. `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py`: Replace `infra_urls` (`PostgresContainer` + `RedisContainer`) with `isolated_worker_pg18_env: SharedIntegrationTopology`.

## 3. Summary of Changes

- Migrated all 9 assigned integration test files from standalone `PostgresContainer`, `RedisContainer`, and `DockerContainer` (`pgvector/pgvector:pg18`, `chrislusf/seaweedfs:4.17`) fixtures to `isolated_worker_pg18_env: SharedIntegrationTopology`.
- Removed redundant per-file container boot helpers, socket directory setup/teardown, and initial `alembic upgrade head` invocations (preserving explicit Alembic downgrade/upgrade round-trips in `test_story_31_1_declarative_packs_v2_postgres18.py` and `test_story_3_2c_outbox_postgres18.py`, plus idempotent reference backfills `00..06` where required).
- Verified `0` remaining standalone `PostgresContainer` / `RedisContainer` / `DockerContainer` / `testcontainers` references across the 9 modified files.
- **Verification:**
  - `.venv/bin/pytest ... -q --no-cov --tb=short` across all 9 files: `9 passed` (`exit 0`).
  - `.venv/bin/ruff check` on all 9 modified `.py` files: `All checks passed!` (`exit 0`).
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations` (`test_loc=169178`, `ratio=0.59`).
