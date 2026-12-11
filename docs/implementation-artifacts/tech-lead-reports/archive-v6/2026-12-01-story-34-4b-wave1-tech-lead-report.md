# Tech Lead Report — Story 34.4b (PG18 Shared Topology — Overlap Consolidations & `ACTION_ITEM-23.5`)

**Date:** 2026-12-01
**Story:** `34.4b` (Wave 1 — Integration Speedup Lot B)
**Dependencies:** `34.4a`

## 1. Needs Analysis

- **Problem:** Seven PG18 integration test files in Story 34.4b still spin up per-file `PostgresContainer` / `RedisContainer` / `DockerContainer` instances and execute redundant `alembic upgrade head` migrations (~18–35 s boot overhead per file). Additionally, `tests/integration/api/test_story_23_5_federated_search_postgres18.py` is 724 lines (`ACTION_ITEM-23.5`), and four overlap pairs duplicate scenario setups across federated search / Cmd+K locale, Day-0 bootstrap / local auth, agent creation / governance lifecycle, and Day-0 reset / Jira-MCP-VSM persistence.
- **Goal:**
  1. Migrate all surviving files to the canonical `isolated_worker_pg18_env: SharedIntegrationTopology` fixture (`tests/integration/conftest.py`).
  2. Split `test_story_23_5_federated_search_postgres18.py` (`<= 400` L) into `test_story_23_5_federated_search_postgres18.py` and `test_story_23_5_search_scope_and_cache_postgres18.py` (`<= 400` L), merging unique Cmd+K locale/Redis assertions from `test_story_24_6_cmdk_locale_postgres18.py` and retiring `24_6`.
  3. Merge unique agent posture/contract/test-bench PG18 assertions from `test_http_vertical_day0_and_agents_postgres18.py` into `test_story_30_5_agent_governance_and_lifecycle_pg18.py`.
  4. Merge unique local auth, temporary password, and logout PG18 assertions from `test_local_auth_logout_and_temp_password_postgres18.py` into `test_http_vertical_day0_and_agents_postgres18.py` and retire `test_local_auth_logout_and_temp_password_postgres18.py`.
  5. Migrate `test_e2e_reset_day0_postgres18_and_redis.py` and `test_story_24_1_jira_mcp_vsm_postgres18.py` to `isolated_worker_pg18_env` while preserving 100% of unique reset, Alembic roundtrip, and Jira/MCP/VSM assertions.
- **Guardrails:** Zero standalone containers remaining in Story 34.4b files, zero assertions lost, `scripts/lint_tests.py` passes (`0` strict violations), and all 5 justified standalone container files remain untouched.

## 2. Implementation Plan

1. **Federated Search & Cmd+K Locale (`23_5` split + `24_6` retire):**
   - Refactor `tests/integration/api/test_story_23_5_federated_search_postgres18.py` to use `isolated_worker_pg18_env` and keep `test_story_23_5_federated_search_reads_real_pg18_without_invented_data` (`<= 400` L).
   - Create `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py` (`<= 400` L) using `isolated_worker_pg18_env` containing `test_story_23_5_federated_search_multi_user_isolation_postgres18` and `test_cmdk_search_filters_help_articles_by_locale_and_isolates_redis_cache` (merged from `24_6`).
   - Delete `tests/integration/test_story_24_6_cmdk_locale_postgres18.py`.
2. **Agent Governance & Day-0 / Local Auth (`http_vertical_day0` + `30_5` + `local_auth`):**
   - Migrate `tests/integration/api/test_story_30_5_agent_governance_and_lifecycle_pg18.py` to `isolated_worker_pg18_env` and merge `EVALUATOR_GATE` / `output_contract_format` / `test_bench_validated` assertions from `http_vertical_day0`.
   - Migrate `tests/integration/test_http_vertical_day0_and_agents_postgres18.py` to `isolated_worker_pg18_env`, remove the duplicate agent creation test, merge first-admin cookie/token/`must_change_password`/`auth_mode` assertions and `test_human_iam_account_creation_temp_password_and_login_lifecycle_postgres18` from `test_local_auth_logout_and_temp_password_postgres18.py`, and delete `test_local_auth_logout_and_temp_password_postgres18.py`.
3. **Day-0 Reset & Story 24.1 (`e2e_reset` + `24_1`):**
   - Migrate `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py` to `isolated_worker_pg18_env` (scoping `is_isolated_e2e_database_url` via `monkeypatch` to the isolated worker DB URL).
   - Migrate `tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py` to `isolated_worker_pg18_env` (running the `20261120_2401` downgrade/upgrade roundtrip against the per-test cloned worker DB and keeping `09_reset_db_first_boot` assertions on `jira_staged_actions`, `mcp_governed_proposals`, `vsm_definitions_v2`).
4. **Lint Ratchet & Verification:**
   - Update `scripts/lint_tests_ratchet.json` (`legacy_story_test_files` and `mutmut_verified_consolidations`) if required by `scripts/lint_tests.py`.
   - Run the Story 34.4b pytest verification command, `ruff check`, `scripts/lint_tests.py`, and `scripts/check_implementation_docs.py`.

## 3. Summary of Changes

- **Migrated all 6 surviving PG18 integration files to `isolated_worker_pg18_env: SharedIntegrationTopology`** (0 standalone `PostgresContainer`/`RedisContainer`/`DockerContainer` remaining):
  - `tests/integration/api/test_story_23_5_federated_search_postgres18.py` (724 L -> 324 L; retains `test_story_23_5_federated_search_reads_real_pg18_without_invented_data`).
  - `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py` (new, 399 L; contains `test_story_23_5_federated_search_multi_user_isolation_postgres18` + `test_cmdk_search_filters_help_articles_by_locale_and_isolates_redis_cache` merged from `24_6`).
  - `tests/integration/test_http_vertical_day0_and_agents_postgres18.py` (537 L -> 614 L; merged first-admin password-change flag, auth mode, session cookie assertions and `test_human_iam_account_creation_temp_password_and_login_lifecycle_postgres18` from `test_local_auth_logout_and_temp_password_postgres18.py`; retired duplicate agent-creation test moved to `30_5`; ordered Day-0 workspace bootstrap before `pack-builder` to avoid root `org_units` PK collision on clean cloned DBs).
  - `tests/integration/api/test_story_30_5_agent_governance_and_lifecycle_pg18.py` (278 L -> 215 L; merged `EVALUATOR_GATE`, `human_partner_role`, `llm_model_tier`, `temperature`, `max_tokens`, `output_contract_format`, and `test_bench_validated` PG18 assertions).
  - `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py` (509 L -> 459 L; migrated to `isolated_worker_pg18_env` with `is_isolated_e2e_database_url` scoped to `pg_url` via `monkeypatch`).
  - `tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py` (414 L -> 385 L; migrated both Alembic `20261120_2401` roundtrip and Jira/MCP/VSM/reset cold PG18 tests to `isolated_worker_pg18_env`).
- **Retired 2 redundant overlap files:**
  - Deleted `tests/integration/test_story_24_6_cmdk_locale_postgres18.py`.
  - Deleted `tests/integration/api/test_local_auth_logout_and_temp_password_postgres18.py`.
- **Shared ratchet update:** Updated `scripts/lint_tests_ratchet.json` (`legacy_story_test_files` + `mutmut_verified_consolidations`).
- **Verification:**
  - `.venv/bin/pytest ... -q --no-cov --tb=short`: `12 passed` (100% pass across all 6 files).
  - `.venv/bin/ruff check` on all 6 `.py` files: `All checks passed!`.
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`.
