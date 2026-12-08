---
date: 2026-12-07
story: "6"
domain: "Test Infrastructure & Alembic / PG18 Shared Topology (refactor)"
summary: "Migrate 3 standalone PG18 container test files onto SharedIntegrationTopology, clear wait_for_logs/testcontainers.postgres/alembic deprecation warnings, and harden 26_7 PG18 catalog assertions."
status: done
route: full
baseline_commit: "e27e8cc111ed7bc4ac52ebe90c060c39a2b0d939" # pragma: allowlist secret
review_loop_iteration: 0
---

# 6 (`OPT-11`) — Migrate 3 standalone PG18 container files, clear deprecation warnings, and harden 26_7 Alembic catalog checks

- **Date**: 2026-12-07
- **Story / Sprint Key**: `6` (`OPT-11`, `epic-test-estate-optimization`)
- **Capability(ies)**: N/A (test infrastructure & Alembic configuration only)
- **Author / Context**: Eliminate 7 redundant standalone PG18 container boots (+1 Redis boot), clear `wait_for_logs` / `testcontainers.postgres` / `path_separator` deprecation warnings, and add real PG18 catalog verification to Story `26.7` Alembic reversibility tests. | Risk: `medium`
- **Associated Commits**: Uncommitted working tree (baseline `e27e8cc111ed7bc4ac52ebe90c060c39a2b0d939`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `medium` (touches shared PG18/Redis/SeaweedFS integration helpers and Alembic config without modifying `apps/` or `packages/`)
**Traces:** REQ-16, REQ-17, REQ-18, INV-2, INV-5, OKR-1, OKR-5

**Problem:** Three non-crash PG18 test files (`26_4a`, `test_alembic_migrations_core_pg18.py`, `test_alembic_migrations_governance_pg18.py`) still spin up 7 standalone PG18 containers (+1 Redis container), `wait_for_logs` and `infra/migrations/alembic.ini` emit deprecation warnings, and `test_story_26_7_alembic_upgrade_downgrade_postgres18` checks only process return codes instead of PG18 catalog state.

**Approach:** Migrate the 3 files onto `SharedIntegrationTopology` (`isolated_worker_pg18_env` / `isolated_worker_redis_env` and an empty-DB helper `open_shared_pg18_alembic_database`), replace all `wait_for_logs` calls with `LogMessageWaitStrategy`, configure `path_separator = os` in `infra/migrations/alembic.ini`, and add head-agnostic PG18 catalog assertions to `test_story_26_7_alembic_upgrade_downgrade_postgres18`.

### 1.2 Exploration, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)
- **Targets**: `10` | **Scope Ceiling**: `14/15` (`12` modified files in `1` `INV-6` lot)
- **Migrated Standalone Files (`3` + helper):** `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py`, `tests/integration/db/test_alembic_migrations_core_pg18.py`, `tests/integration/db/test_alembic_migrations_governance_pg18.py`, `tests/integration/_tc_socket_helpers.py`.
- **Preserved Standalone Files (`4 <= 4`):** `tests/integration/test_real_containers.py`, `tests/integration/test_story_7_0b_opensearch_log_sink_container.py`, `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py`, `tests/integration/test_story_3_2s_dbos_postgres18.py`.
- **Warning Call Sites:** `tests/integration/_shared_topology_fixture.py` (L22, L74, L91), `tests/integration/_tc_socket_helpers.py` (L16, L42), `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` (L18–19, L35, L41), `tests/integration/test_real_containers.py` (L24, L61, L351, L378), `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` (L32, L82), `tests/integration/test_story_3_2s_dbos_postgres18.py` (L28, L67–68), `infra/migrations/alembic.ini` (missing `path_separator`).
- **Companion Unit Coverage:** `tests/unit/tooling/test_shared_test_infra.py` (L321–393).

**Always:** `INV-2` (`coverage run --parallel-mode --branch -m pytest --no-cov`), `INV-5` (real PG18 catalog verification), `INV-6` (`<= 12` files/lot), `db_suffix` validation + pre-drop/post-drop `WITH (FORCE)` in `open_shared_pg18_alembic_database()`, and `tests/README.md` regeneration.

**Never:** Do not touch `OPT-12`–`OPT-13`, `apps/`, `packages/`, the container lifecycles of the 4 preserved standalone files, or run `git commit` without explicit user instruction.

### 1.3 Acceptance Criteria
- REQ-16: WHEN `26_4a` and `test_alembic_migrations_{core,governance}_pg18.py` migrate to `SharedIntegrationTopology`, standalone container files in `tests/integration/` shall total at most `4`.
- REQ-17: WHEN pytest runs `tests/integration/`, container helpers and `infra/migrations/alembic.ini` shall emit zero `wait_for_logs`, `testcontainers.postgres`, or `path_separator` warnings.
- REQ-18 (OKR-5): WHEN `test_story_26_7_alembic_upgrade_downgrade_postgres18` runs downgrade and re-upgrade, it shall verify `alembic_version`, `information_schema`, `pg_indexes`, and `pg_constraint` state on PG18.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|---------------|----------------------------|----------------|
| REQ-16 | Standalone container burn-down | Search `tests/integration/` outside `_shared_topology_fixture.py` | `<= 4` justified standalone container files remain; `0` in `26_4a`, `test_alembic_migrations_*_pg18.py`, `_tc_socket_helpers.py` | Fail if retained in migrated files |
| REQ-16 | Shared empty-DB Alembic helper | `open_shared_pg18_alembic_database(topo, db_suffix, monkeypatch, repo_root)` | Pre-drops `orcia_alembic_<worker>_<suffix>` `WITH (FORCE)`, creates empty DB, sets `DATABASE_URL` + `alembic_cfg`, yields `(engine, alembic_cfg)` | Invalid/overlong `db_suffix` raises `ValueError`; `finally` disposes engine & drops DB `WITH (FORCE)` |
| REQ-17 | Zero deprecation warnings | Targeted PG18 tests + Alembic CLI with `-W default` | `0` `wait_for_logs`, `testcontainers.postgres`, or `path_separator` warnings | Fail if any targeted warning appears |
| REQ-18, INV-5 | `26_7` downgrade & upgrade catalog state | `downgrade 20261122_266a` then `upgrade head` | `execution_profile`, `ix_reflexive_exec_sessions_profile_ws`, `ck_reflexive_exec_sessions_profile`, `workflow_v2_runs`, and `declarative_pack_bundles` absent on downgrade and present on `head` | Fail on non-zero exit or catalog mismatch |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Config
- [x] `infra/migrations/alembic.ini` -- Add `path_separator = os` alongside `version_path_separator = os` (and strip unused inline `:orcia_dev_secret` so `detect-secrets-hook` passes cleanly while `env.py:29` resolves `DATABASE_URL`).

### 2.2 Integration Fixtures, Tests & Tooling
- [x] `tests/integration/_shared_topology_fixture.py` -- Replace `wait_for_logs` with `LogMessageWaitStrategy` (`349` L `<= 350` L).
- [x] `tests/integration/_tc_socket_helpers.py` -- Replace `open_pg18_alembic_container` with `open_shared_pg18_alembic_database` (`db_suffix` validation + pre/post `DROP DATABASE IF EXISTS ... WITH (FORCE)`).
- [x] `tests/integration/db/test_alembic_migrations_core_pg18.py` -- Migrate `tc_0013`, `tc_0015`, `tc_0016` to `shared_pg18_topology` + `open_shared_pg18_alembic_database`.
- [x] `tests/integration/db/test_alembic_migrations_governance_pg18.py` -- Migrate `tc_0017`, `tc_0019`, `tc_0021` to `shared_pg18_topology` + `open_shared_pg18_alembic_database`.
- [x] `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` -- Migrate to `isolated_worker_pg18_env` + `isolated_worker_redis_env`; remove standalone `PostgresContainer`/`DockerContainer`/`wait_for_logs`.
- [x] `tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py` -- Switch `26_7` Alembic test to `isolated_worker_pg18_env` and add head-agnostic PG18 catalog assertions (`_inspect_26_7_catalog`).
- [x] `tests/integration/test_real_containers.py` -- Replace `wait_for_logs` with `LogMessageWaitStrategy`.
- [x] `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` -- Replace `wait_for_logs` with `LogMessageWaitStrategy`.
- [x] `tests/integration/test_story_3_2s_dbos_postgres18.py` -- Replace `wait_for_logs` with `LogMessageWaitStrategy`.
- [x] `tests/unit/tooling/test_shared_test_infra.py` -- Update `_FakeDockerContainer` (`waiting_for()`), remove `wait_for_logs` patch, assert `LogMessageWaitStrategy`, and add unit tests for `open_shared_pg18_alembic_database`.
- [x] `tests/README.md` -- Regenerated via `.venv/bin/python scripts/generate_test_fixture_index.py`.

---

## 3. Summary of Changes & Verification (Post-Implementation)

### 3.1 Delivered Changes (`12` Files in `1` Lot)
- **Standalone Container Burn-Down (`REQ-16`):** Migrated `test_story_26_4a_redis_locks_outbox_ddl_postgres18.py`, `test_alembic_migrations_core_pg18.py`, `test_alembic_migrations_governance_pg18.py`, and `_tc_socket_helpers.py` onto `SharedIntegrationTopology` (`isolated_worker_pg18_env` / `isolated_worker_redis_env` and `open_shared_pg18_alembic_database`), eliminating `7` PG18 + `1` Redis standalone container boots. Exactly `4` justified standalone container files remain in `tests/integration/` (`test_real_containers.py`, `test_story_7_0b_opensearch_log_sink_container.py`, `test_story_3_2f_real_api_run_and_restart_postgres18.py`, `test_story_3_2s_dbos_postgres18.py`).
- **Deprecation Warning Cleanup (`REQ-17`):** Replaced all `wait_for_logs` call sites with `LogMessageWaitStrategy(...).with_startup_timeout(...)` across `_shared_topology_fixture.py`, `test_real_containers.py`, `test_story_3_2f_real_api_run_and_restart_postgres18.py`, and `test_story_3_2s_dbos_postgres18.py`; added `path_separator = os` in `infra/migrations/alembic.ini`.
- **Hardened `26_7` PG18 Catalog Checks (`REQ-18`, `INV-5`):** `test_story_26_7_alembic_upgrade_downgrade_postgres18` runs on `isolated_worker_pg18_env` and verifies `alembic_version`, `information_schema.tables`, `information_schema.columns`, `pg_indexes`, `pg_constraint`, and absence of `No path_separator found in configuration` on both `downgrade 20261122_266a` and `upgrade head` (checking `workspace_pack_activations` from `20261126_311` on downgrade because `declarative_pack_bundles` originated in `20261108_0910`).

### 3.2 Verification Evidence & Review Triage
- `.venv/bin/python scripts/agent_search.py "PostgresContainer|DockerContainer|wait_for_logs|testcontainers\.postgres" --path tests/integration/` -> `rc=0`; `0` `PostgresContainer`, `0` `wait_for_logs`, `0` `testcontainers.postgres`, `4` standalone test files outside `_shared_topology_fixture.py`.
- `.venv/bin/pytest tests/unit/tooling/test_shared_test_infra.py --no-cov -W default -q` -> `rc=0` (`16 passed`, `0` targeted deprecation warnings).
- `.venv/bin/pytest tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py tests/integration/db/test_alembic_migrations_core_pg18.py tests/integration/db/test_alembic_migrations_governance_pg18.py tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py tests/integration/test_real_containers.py tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py tests/integration/test_story_3_2s_dbos_postgres18.py --no-cov -W default -q` -> `rc=0` (`14 passed`, `0` `wait_for_logs`/`testcontainers.postgres`/`path_separator` warnings).
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker` -> `rc=0` (`PASS 6/6`).
- **Post-Fixer Verification (`bmad-fixer-worker`):** Hardened `open_shared_pg18_alembic_database()` setup inside `try`/`finally` plus `ORCIA_ENV_FILE` isolation in `tests/integration/_tc_socket_helpers.py` and `tests/unit/tooling/test_shared_test_infra.py`; re-verified `.venv/bin/pytest tests/unit/tooling/test_shared_test_infra.py --no-cov -W default -q` (`16 passed`), `.venv/bin/pytest tests/integration/db/test_alembic_migrations_core_pg18.py tests/integration/db/test_alembic_migrations_governance_pg18.py --no-cov -W default -q` (`6 passed`, `0` warnings), `.venv/bin/python scripts/agent_check.py gate --profile post-fixer` -> `rc=0` (`PASS 6/6`), `pnpm site:sync` + `pnpm site:check` (`313` reports in sync), and `.venv/bin/python scripts/agent_check.py static` -> `rc=0` (`PASS 11/11`).
- **Quick Review (`research` / `flash`):** `0` high, `0` medium, `1` low deferred (`R-CORE-11` >400 L in pre-existing `26_7`, `test_shared_test_infra.py`, `26_4a` -> `deferred-work.md` & `tickets.py note` on `OPT-12`), `1` false rejected (`alembic.ini` fallback URL overridden by `env.py:29` + `detect-secrets-hook`), plus minor hygiene patch applied via stateless fixer.
