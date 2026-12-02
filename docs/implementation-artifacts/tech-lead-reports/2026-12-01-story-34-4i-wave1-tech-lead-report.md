# Tech Lead Report — Story 34.4i: PG18 Shared Topology & TEST-07 HTTP Refactor (Stories 9–11 + Final MinIO Retirement)

## 1. Needs Analysis

- **Problem:** Eleven integration test suites covering Stories 9.2, 9.5, 10.1–10.4, and 11.1–11.5 still spin up standalone `PostgresContainer`, `RedisContainer`, `DockerContainer("pgvector/pgvector:pg18")`, and the final two `DockerContainer("minio/minio:...")` instances, running redundant `alembic upgrade head` migrations per test and bypassing FastAPI `create_app()` vertical HTTP wiring (`TEST-07`).
- **Scope:** Strictly migrate the 11 listed integration files in `tests/integration/` (`test_story_9_2_*`, `test_story_9_5_*`, `test_story_10_1_*`, `test_story_10_2_*`, `test_story_10_3_*`, `test_story_10_4_*`, `test_story_11_1_*`, `test_story_11_2_*`, `test_story_11_3_*`, `test_story_11_4_*`, `test_story_11_5_*`) to `isolated_worker_pg18_env: SharedIntegrationTopology`, retire `minio/minio` in favor of `SeaweedFsS3HttpBackend`, and add `AsyncClient(ASGITransport(app=create_app()))` HTTP vertical checks verified with SQL `SELECT` queries against PostgreSQL 18.
- **Constraints:**
  - Zero edits to the 5 justified standalone container files (`test_real_containers.py`, `test_story_7_0b_*`, `test_story_3_2f_*`, `test_story_3_2s_*`, `test_story_26_4a_*`).
  - Zero `dependency_overrides` on `create_app()` and zero mocking of PG18, Redis, or SeaweedFS (`[R-CORE-03]`).
  - Keep `<= 7` container declarations across `tests/integration/` (5 justified tests + 2 infra helpers) and `0` `minio/minio` occurrences.

## 2. Implementation Plan

1. **Shared Topology Migration (All 11 Files):**
   - Replace per-test `PostgresContainer`, `RedisContainer`, `DockerContainer`, manual socket dir creation, and initial `alembic upgrade head` with the `isolated_worker_pg18_env: SharedIntegrationTopology` fixture from `tests/integration/conftest.py`.
   - Preserve Story 9.5's `0023_story_9_5` `downgrade 0022_epic_8 -> upgrade head` reversibility verification against the worker-isolated database before cloning restores clean state on the next test.
   - Connect Redis checks to `redis.Redis.from_url(isolated_worker_pg18_env.redis_url)` in `10_4`, `11_2`, `11_3`, and `11_5`.
2. **Final MinIO Retirement (`11_4` & `11_5`):**
   - Remove `DockerContainer("minio/minio:...")`, `_ContainerBucketBackend`, and `prepare_tc_sock_dir` from `test_story_11_4_pack_builder_postgres18_s3.py` and `test_story_11_5_help_hot_attach_postgres18_redis_s3.py`.
   - Wire `SeaweedFsS3HttpBackend(endpoint_url=isolated_worker_pg18_env.s3_endpoint_url)` with `S3CompatibleCasObjectStore(backend, bucket_name=f"{isolated_worker_pg18_env.s3_bucket_prefix}-cas")`.
3. **TEST-07 HTTP Vertical Wiring (`AsyncClient(ASGITransport)` -> `SELECT PG18`):**
   - Boot real `create_app()` inside `app.router.lifespan_context(app)` (`app.dependency_overrides == {}`) and exercise the domain FastAPI endpoints via `httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")` followed by PG18 `SELECT` assertions:
     - `9_2`: `GET /api/v1/bootstrap/accostage-status` and `POST /api/v1/bootstrap/welcome-setup/first-admin` -> `SELECT` on `users`.
     - `9_5`: `POST /api/v1/help/publish` and `GET /api/v1/help/resolve` -> `SELECT` on `catalog_items`.
     - `10_1`: `PUT /api/v1/assistant/governance/mode-a/workspace` and `GET /api/v1/assistant/governance` -> `SELECT` on `workspace_customization_overrides`.
     - `10_2`: `PUT /api/v1/assistant/governance/mode-a/workspace` -> `SELECT` on `domain_events_outbox`.
     - `10_3`: `POST /api/v1/assistant/turns` / `GET /api/v1/audit/ledger` -> `SELECT` on `domain_events_outbox` / `audit_ledger`.
     - `10_4`: `POST /api/v1/assistant/folders`, `POST /api/v1/assistant/folders/{id}/share`, `POST /api/v1/assistant/threads` -> `SELECT` on `assistant_folders` / `assistant_threads`.
     - `11_1`: `POST /api/v1/workspaces/{id}/exception-waivers` and `GET /api/v1/workspaces/{id}/exception-waivers` -> `SELECT` on `workspace_exception_waivers`.
     - `11_2`: `POST /api/v1/workspaces/{id}/dna-mechanisms/compile` and `GET /api/v1/workspaces/{id}/dna-mechanisms` -> `SELECT` on `workspace_dna_mechanisms`.
     - `11_3`: `PUT /api/v1/mcp/exposure` and `GET /api/v1/mcp/exposure` -> `SELECT` on `mcp_exposed_agents`.
     - `11_4`: `POST /api/v1/pack-builder/processes/create-pack` -> `SELECT` on `catalog_items` & `domain_events_outbox`.
     - `11_5`: `POST /api/v1/pack-builder/processes/generate-and-attach-help` & `GET /api/v1/help/resolve` -> `SELECT` on `catalog_items`.

## 3. Summary of Changes

- **Migrated 11 integration test files to `isolated_worker_pg18_env: SharedIntegrationTopology`:**
  - `tests/integration/test_story_9_2_first_user_lock_postgres18.py`
  - `tests/integration/test_story_9_5_help_gin_index_postgres18.py`
  - `tests/integration/test_story_10_1_assistant_overrides_postgres18.py`
  - `tests/integration/test_story_10_2_redis_prompt_cache_and_outbox.py`
  - `tests/integration/test_story_10_3_phantom_citation_audit_postgres18.py`
  - `tests/integration/test_story_10_4_folders_and_turn_lock_postgres18_redis.py`
  - `tests/integration/test_story_11_1_waivers_and_external_rebase_postgres18.py`
  - `tests/integration/test_story_11_2_dna_and_glossary_postgres18_redis.py`
  - `tests/integration/test_story_11_3_mcp_and_test_bench_postgres18_redis.py`
  - `tests/integration/test_story_11_4_pack_builder_postgres18_s3.py`
  - `tests/integration/test_story_11_5_help_hot_attach_postgres18_redis_s3.py`
- **Retired final `minio/minio` containers (`11_4`, `11_5`):** Replaced `DockerContainer("minio/minio:...")` and `_ContainerBucketBackend` with `SeaweedFsS3HttpBackend` targeting `isolated_worker_pg18_env.s3_endpoint_url` and `S3CompatibleCasObjectStore`.
- **Wired `TEST-07` HTTP vertical checks (`create_app()` + `AsyncClient(ASGITransport)` -> PG18 `SELECT`):** Each of the 11 suites now boots `create_app()` with `app.dependency_overrides == {}`, invokes real FastAPI routes via `httpx.AsyncClient`, and asserts persistence in PostgreSQL 18 via SQL `SELECT`.
- **Verification Results:**
  - `.venv/bin/pytest tests/integration/test_story_9_*.py tests/integration/test_story_10_*.py tests/integration/test_story_11_*.py -q --no-cov --tb=short`: `11 passed` (`........... [100%]`).
  - `.venv/bin/ruff check` on all 11 modified files: `All checks passed!`.
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`.
  - `grep -rn 'minio/minio' tests/integration/ | wc -l`: `0`.
  - Standalone container declarations remain strictly confined to the 5 justified test files and 2 shared topology helpers (`7` unique files total).
