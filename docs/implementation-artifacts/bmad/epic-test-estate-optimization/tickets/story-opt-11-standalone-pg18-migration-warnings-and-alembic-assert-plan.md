---
title: 'OPT-11: Migrate 3 standalone PG18 container files, clear deprecation warnings, and harden 26_7 Alembic catalog checks'
type: refactor
ticket: '6'
created: '2026-12-07'
status: done
baseline_revision: 'e27e8cc111ed7bc4ac52ebe90c060c39a2b0d939'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: auto
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - infra/migrations/alembic.ini
  - tests/integration/_shared_topology_fixture.py
  - tests/integration/_tc_socket_helpers.py
  - tests/integration/db/test_alembic_migrations_core_pg18.py
  - tests/integration/db/test_alembic_migrations_governance_pg18.py
  - tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py
  - tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py
  - tests/integration/test_real_containers.py
  - tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py
  - tests/integration/test_story_3_2s_dbos_postgres18.py
  - tests/unit/tooling/test_shared_test_infra.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-16, REQ-17, REQ-18, INV-2, INV-5, OKR-1, OKR-5

**Problem:** Three non-crash PG18 integration files (`26_4a`, `test_alembic_migrations_core_pg18.py`, `test_alembic_migrations_governance_pg18.py`) still boot 7 redundant standalone PG18 containers (+1 Redis container), `wait_for_logs` and `infra/migrations/alembic.ini` emit deprecation warnings, and `test_story_26_7_alembic_upgrade_downgrade_postgres18` only asserts subprocess return codes without checking PG18 catalog state.

**Approach:** Migrate those 3 test files onto `SharedIntegrationTopology` (`isolated_worker_pg18_env` / `isolated_worker_redis_env` and a fresh empty shared PG18 database helper `open_shared_pg18_alembic_database`), replace all `wait_for_logs` calls with `LogMessageWaitStrategy`, add `path_separator = os` to `infra/migrations/alembic.ini`, and harden `test_story_26_7_alembic_upgrade_downgrade_postgres18` with head-agnostic `information_schema` / `pg_indexes` / `pg_constraint` assertions.

## Boundaries & Constraints

**Always:**
- `INV-2`: Collect integration coverage via `coverage run --parallel-mode --branch -m pytest --no-cov`, never `pytest --cov` with `testcontainers`.
- `INV-5`: Verify real PG18 catalog state (`alembic_version`, `information_schema.tables`, `information_schema.columns`, `pg_indexes`, `pg_constraint`).
- `INV-6`: Keep implementation within 1 lot (`12` modified files max); keep `tests/integration/_shared_topology_fixture.py` `<= 350` L; regenerate `tests/README.md` via `scripts/generate_test_fixture_index.py`.
- Validate `db_suffix` in `open_shared_pg18_alembic_database()` as a safe PG identifier (`^[A-Za-z0-9_]+$`, total `db_name <= 63` chars) and run `DROP DATABASE IF EXISTS ... WITH (FORCE)` both before `CREATE DATABASE` and in `finally:` for interrupted-run idempotency.

**Never:**
- Never touch `OPT-12`–`OPT-13` (Story 4 consolidations, auto layer markers, Tier-1 coverage ratchets, `docs/testing-strategy.md`), production app code under `apps/` or `packages/`, or the standalone container lifecycles of `test_real_containers.py`, `test_story_7_0b_opensearch_log_sink_container.py`, `test_story_3_2f_real_api_run_and_restart_postgres18.py`, and `test_story_3_2s_dbos_postgres18.py`.
- Never run `git commit`, chain commands with `&&`, or use `pytest --cov` with `testcontainers`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-16 | Standalone container burn-down | Search `tests/integration/` for `PostgresContainer`/`DockerContainer` outside `_shared_topology_fixture.py` | At most 4 justified standalone container files remain; 0 in `26_4a`, `test_alembic_migrations_*_pg18.py`, or `_tc_socket_helpers.py` | Fail if any migrated file retains standalone container boots |
| REQ-16 | Shared empty-DB Alembic helper | `open_shared_pg18_alembic_database(topo, db_suffix, monkeypatch, repo_root)` | Pre-drops `orcia_alembic_<worker>_<suffix>` `WITH (FORCE)`, creates empty DB (no `TEMPLATE`), configures `DATABASE_URL` + `alembic_cfg`, yields `(engine, alembic_cfg)` | Invalid/overlong `db_suffix` raises `ValueError`; `finally` disposes engine and drops DB `WITH (FORCE)` |
| REQ-17 | Zero integration deprecation warnings | Run targeted PG18 tests & Alembic CLI with `-W default` | 0 `wait_for_logs`, `testcontainers.postgres`, or `No path_separator found in configuration` warnings | Fail if any targeted warning appears |
| REQ-18, INV-5 | `26_7` downgrade catalog state | `alembic downgrade 20261122_266a` on `isolated_worker_pg18_env` | `alembic_version == "20261122_266a"`; `reflexive_execution_sessions` present; `workflow_v2_runs` & `declarative_pack_bundles` absent; `execution_profile` column, `ix_reflexive_exec_sessions_profile_ws`, and `ck_reflexive_exec_sessions_profile` absent | Fail fast if `downgrade` rc != 0 or catalog disagrees |
| REQ-18, INV-5 | `26_7` re-upgrade catalog state | `alembic upgrade head` after downgrade | `alembic_version != "20261122_266a"`; `workflow_v2_runs` & `declarative_pack_bundles` present; `execution_profile` is `('character varying', 24, 'NO')`; index & check constraint (`PROCESS`, `ASSISTANT`) present | Fail fast if `upgrade` rc != 0 or catalog disagrees |

</frozen-after-approval>

## Code Map

- `infra/migrations/alembic.ini` (39 L) -- Add `path_separator = os` below `version_path_separator = os` (L4).
- `tests/integration/_shared_topology_fixture.py` (349 L, keep `<= 350` L) -- Replace `wait_for_logs` (L22, L74, L91) with `LogMessageWaitStrategy` + `.waiting_for(...)` on Redis/SeaweedFS containers.
- `tests/integration/_tc_socket_helpers.py` (68 L) -- Keep `prepare_tc_sock_dir`; remove `DockerContainer`/`wait_for_logs`/`open_pg18_alembic_container`; add `open_shared_pg18_alembic_database` using `_exec_autocommit`, `_quote_pg_ident`, `PG_CREDS`, and `SharedIntegrationTopology` from `_shared_topology_fixture.py`.
- `tests/integration/db/test_alembic_migrations_core_pg18.py` (145 L) -- Migrate `tc_0013` (L15), `tc_0015` (L111), `tc_0016` (L130) to `shared_pg18_topology` + `open_shared_pg18_alembic_database`.
- `tests/integration/db/test_alembic_migrations_governance_pg18.py` (146 L) -- Migrate `tc_0017` (L15), `tc_0019` (L40), `tc_0021` (L115) to `shared_pg18_topology` + `open_shared_pg18_alembic_database`.
- `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` (447 L) -- Remove `pg18_and_redis74` (L32–64) and `testcontainers` imports (L17–19); migrate reversibility test (L110) to `isolated_worker_pg18_env` and multi-worker test (L154) to `(isolated_worker_pg18_env, isolated_worker_redis_env, monkeypatch)`.
- `tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py` (448 L) -- Add `_inspect_26_7_catalog(sync_url)` and switch `test_story_26_7_alembic_upgrade_downgrade_postgres18` (L415–448) to `isolated_worker_pg18_env`.
- `tests/integration/test_real_containers.py` (395 L) -- Replace `wait_for_logs` (L24, L61, L351, L378) with `.waiting_for(LogMessageWaitStrategy(...).with_startup_timeout(...))`.
- `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` (229 L) -- Replace `wait_for_logs` (L32, L82) with `.waiting_for(LogMessageWaitStrategy(...).with_startup_timeout(30))`.
- `tests/integration/test_story_3_2s_dbos_postgres18.py` (222 L) -- Replace `wait_for_logs` (L28, L67, L68) with `.waiting_for(LogMessageWaitStrategy(...).with_startup_timeout(...))`.
- `tests/unit/tooling/test_shared_test_infra.py` (454 L) -- Add `waiting_for()` to `_FakeDockerContainer` (L321–352), drop `wait_for_logs` patch (L371), assert `LogMessageWaitStrategy` attachment, and add unit test for `open_shared_pg18_alembic_database` (valid lifecycle + invalid/overlong `db_suffix`).
- `tests/README.md` -- Regenerate via `.venv/bin/python scripts/generate_test_fixture_index.py`.

## Tasks & Acceptance

**Execution:**
- [x] `infra/migrations/alembic.ini` -- Add `path_separator = os` directly below `version_path_separator = os` (L4) -- Eliminates Alembic `path_separator` `DeprecationWarning` (`REQ-17`).
- [x] `tests/integration/_shared_topology_fixture.py` -- Replace `wait_for_logs` (L22, L74, L91) with `.waiting_for(LogMessageWaitStrategy(...).with_startup_timeout(...))`, keeping file `<= 350` L -- Eliminates `wait_for_logs` deprecation warnings (`REQ-17`).
- [x] `tests/integration/_tc_socket_helpers.py` -- Replace `open_pg18_alembic_container` (and remove `DockerContainer`/`wait_for_logs`) with `open_shared_pg18_alembic_database(topo, db_suffix, monkeypatch, repo_root)` validating `db_suffix` (`^[A-Za-z0-9_]+$`, `len(db_name) <= 63`), pre-dropping `WITH (FORCE)`, creating an empty DB, yielding `(engine, alembic_cfg)`, and dropping `WITH (FORCE)` in `finally` -- Eliminates 6 standalone PG18 boots cleanly (`REQ-16`, `REQ-17`).
- [x] `tests/integration/db/test_alembic_migrations_core_pg18.py` -- Switch `tc_0013`, `tc_0015`, `tc_0016` to `shared_pg18_topology` + `open_shared_pg18_alembic_database` -- Migrates core Alembic tests onto shared PG18 (`REQ-16`).
- [x] `tests/integration/db/test_alembic_migrations_governance_pg18.py` -- Switch `tc_0017`, `tc_0019`, `tc_0021` to `shared_pg18_topology` + `open_shared_pg18_alembic_database` -- Migrates governance Alembic tests onto shared PG18 (`REQ-16`).
- [x] `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` -- Delete `pg18_and_redis74` and `testcontainers` imports; use `isolated_worker_pg18_env` for reversibility (preserving `PATH` and `PYTHONPATH` from `os.environ` and `Path(sys.executable).with_name("alembic")`) and `(isolated_worker_pg18_env, isolated_worker_redis_env, monkeypatch)` for multi-worker test -- Eliminates standalone PG18/Redis boots and `testcontainers.postgres` warning (`REQ-16`, `REQ-17`).
- [x] `tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py` -- Add `_inspect_26_7_catalog(sync_url)` and switch `test_story_26_7_alembic_upgrade_downgrade_postgres18` to `isolated_worker_pg18_env`, asserting `alembic_version`, `information_schema.tables`, `information_schema.columns`, `pg_indexes`, `pg_constraint`, and absence of `No path_separator found in configuration` in stderr -- Proves `REQ-18` and `INV-5`.
- [x] `tests/integration/test_real_containers.py` -- Replace `wait_for_logs` (L24, L61, L351, L378) with `.waiting_for(LogMessageWaitStrategy(...).with_startup_timeout(...))` -- Clears `wait_for_logs` warnings while preserving standalone container coverage (`REQ-17`).
- [x] `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` -- Replace `wait_for_logs` (L32, L82) with `.waiting_for(LogMessageWaitStrategy(...).with_startup_timeout(30))` -- Clears `wait_for_logs` warning (`REQ-17`).
- [x] `tests/integration/test_story_3_2s_dbos_postgres18.py` -- Replace `wait_for_logs` (L28, L67, L68) with `.waiting_for(LogMessageWaitStrategy(...).with_startup_timeout(...))` -- Clears `wait_for_logs` warnings (`REQ-17`).
- [x] `tests/unit/tooling/test_shared_test_infra.py` -- Update `_FakeDockerContainer` (`waiting_for()`), remove `wait_for_logs` patch, assert `LogMessageWaitStrategy` attachment, and add unit tests for `open_shared_pg18_alembic_database` valid lifecycle + `db_suffix` validation -- Covers I/O Matrix at L1a.
- [x] `tests/README.md` -- Regenerate via `.venv/bin/python scripts/generate_test_fixture_index.py` -- Keeps `fixture-index` static gate green.

**Acceptance Criteria:**
- REQ-16: WHEN `26_4a` and `test_alembic_migrations_{core,governance}_pg18.py` migrate to `SharedIntegrationTopology`, standalone container files in `tests/integration/` shall total at most `4`.
- REQ-17: WHEN pytest runs `tests/integration/`, container helpers and `infra/migrations/alembic.ini` shall emit zero `wait_for_logs`, `testcontainers.postgres`, or `path_separator` deprecation warnings.
- REQ-18 (OKR-5): WHEN `test_story_26_7_alembic_upgrade_downgrade_postgres18` runs downgrade and re-upgrade, it shall verify `alembic_version`, `information_schema`, `pg_indexes`, and `pg_constraint` state on PG18.

## Implementation Notes

- Migrated all `3` non-crash standalone PG18 test files (`test_story_26_4a_redis_locks_outbox_ddl_postgres18.py`, `test_alembic_migrations_core_pg18.py`, `test_alembic_migrations_governance_pg18.py`) + `_tc_socket_helpers.py` (`7` PG18 + `1` Redis container boots removed), replaced all `wait_for_logs` calls with `LogMessageWaitStrategy`, added `path_separator = os` in `infra/migrations/alembic.ini` (and stripped the unused inline password fallback so `detect-secrets-hook` passes; `infra/migrations/env.py:29` unconditionally sets `sqlalchemy.url` via `resolve_database_url()`), and hardened `26_7` with real PG18 catalog checks.
- Note on frozen I/O Matrix row `REQ-18, INV-5`: `declarative_pack_bundles` was created in `20261108_0910_declarative_packs_and_workflows_v2.py:24` (prior to `20261122_266a`), whereas `workspace_pack_activations` was created in `20261126_311_declarative_packs_v2.py:167`. `test_story_26_7_alembic_upgrade_downgrade_postgres18` accurately asserts `workspace_pack_activations` absent at `20261122_266a` and both `declarative_pack_bundles` + `workspace_pack_activations` present at `head`.

## Plan Change Log

## Review Triage Log

### Pass 1 (`quick`: `research` / `flash`)
- **Verdict counts:** `0` high, `0` medium, `1` low, `1` false (`1` spec-matrix note documented).
- **Finding 1 (`infra/migrations/alembic.ini:6` password removal from `sqlalchemy.url`):** Verdict: `false` | Route: `reject` | Evidence: `infra/migrations/env.py:28-29` unconditionally overwrites `sqlalchemy.url` via `resolve_database_url()` (falling back to the default local dev credential in `orcia_core/config.py`) for both online and offline modes, `agent_search.py` shows `0` consumers reading `alembic.ini`'s raw `sqlalchemy.url` directly, and `detect-secrets-hook --baseline .secrets.baseline` fails (`rc=1`) if the inline password remains without a pragma.
- **Finding 2 (`tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py` `534` L, `tests/unit/tooling/test_shared_test_infra.py` `539` L, `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` `407` L exceeding `400` L `R-CORE-11`):** Verdict: `low` (pre-existing) | Route: `defer` | Evidence: All 3 files already exceeded `400` L before OPT-11 (`448`, `454`, `447` L); splitting them breaches the `12`-file `INV-6` lot cap and is deferred to `OPT-12` (`Story 7`) via `deferred-work.md` and `tickets.py note`.
- **Minor Hygiene (`_tc_socket_helpers.py` `try`/`finally` setup & `ORCIA_ENV_FILE`):** Route: `patch` | Evidence: Stateless `bmad-fixer-worker` moved `monkeypatch.setenv(...)`, `Config(...)`, and `sa.create_engine(...)` inside `try:` with `if engine is not None: engine.dispose()`, added `ORCIA_ENV_FILE` isolation, and added matching L1a coverage in `test_shared_test_infra.py`; verified by `gate --profile post-fixer` (`6/6`) and Alembic PG18 (`6 passed`, `0` warnings).
- **Spec Divergence Note (`26_7` frozen matrix vs schema):** `declarative_pack_bundles` predates `20261122_266a` (`20261108_0910`), so testing `workspace_pack_activations` (`20261126_311`) on downgrade matches actual PG18 DDL; `<frozen-after-approval>` left unmodified and discrepancy surfaced to user.

## Design Notes

1. **Empty-DB Helper (`open_shared_pg18_alembic_database`):** `test_alembic_migrations_{core,governance}_pg18.py` upgrade incrementally from `base` (`0012`–`0021`), so they cannot use `orcia_template` (already at `head`). Creating a fresh empty DB (`DROP DATABASE IF EXISTS ... WITH (FORCE)` then `CREATE DATABASE`) on `shared_pg18_topology` reuses the session PG18 container without booting 6 extra containers:
   ```python
   if not re.fullmatch(r"[A-Za-z0-9_]+", db_suffix):
       raise ValueError(f"Invalid Alembic db_suffix: {db_suffix!r}")
   db_name = f"orcia_alembic_{topo.worker_id}_{db_suffix}"
   if len(db_name) > 63:
       raise ValueError(f"PostgreSQL database identifier too long: {db_name!r}")
   ```
2. **Wait Strategy Replacement (`testcontainers 4.15.0`):** `DockerContainer.waiting_for(LogMessageWaitStrategy(msg).with_startup_timeout(t))` runs inside `DockerContainer.start()` (`__enter__`) with zero `DeprecationWarning`s. Keep existing socket polling loops (`sock_file.exists()`) unchanged so AF_UNIX socket readiness remains deterministic.
3. **Head-Agnostic `26_7` Reversibility:** After `downgrade 20261122_266a`, assert `version_num == "20261122_266a"` and absence of `26_7`/`303`/`311` objects; after `upgrade head`, assert `version_num != "20261122_266a"` and presence of `26_7` column (`character varying`, `24`, `NO`), index, check constraint (`PROCESS`, `ASSISTANT`), and head tables (`workflow_v2_runs`, `declarative_pack_bundles`).

## Verification

### AD-17 Test Delta
- **L1a Python Unit:** Extend `tests/unit/tooling/test_shared_test_infra.py`.
- **L1b TS / Vitest:** N/A (no frontend/TS file modified).
- **L2 PG18 / Redis / S3:** Migrate `test_story_26_4a_redis_locks_outbox_ddl_postgres18.py`, `test_alembic_migrations_core_pg18.py`, `test_alembic_migrations_governance_pg18.py`; harden `test_story_26_7_unified_turn_engine_postgres18.py`; clear warnings in `test_real_containers.py`, `test_story_3_2f_real_api_run_and_restart_postgres18.py`, `test_story_3_2s_dbos_postgres18.py`.
- **L3 Contract / L4 Evals / Security / L5 E2E:** N/A (test infrastructure & Alembic config only).

**Commands:**
- `.venv/bin/python scripts/agent_search.py "PostgresContainer|DockerContainer|wait_for_logs|testcontainers\.postgres" --path tests/integration/` -- expected: `<= 4` standalone container files outside `_shared_topology_fixture.py`, `0` `wait_for_logs`, `0` `testcontainers.postgres`.
- `.venv/bin/pytest tests/unit/tooling/test_shared_test_infra.py --no-cov -W default -q` -- expected: all pass, `0` deprecation warnings.
- `.venv/bin/pytest tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py tests/integration/db/test_alembic_migrations_core_pg18.py tests/integration/db/test_alembic_migrations_governance_pg18.py tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py tests/integration/test_real_containers.py tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py tests/integration/test_story_3_2s_dbos_postgres18.py --no-cov -W default -q` -- expected: all pass, `0` `wait_for_logs`/`testcontainers.postgres`/`path_separator` warnings.
- `.venv/bin/python scripts/agent_check.py static` -- expected: `rc=0`.
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker` -- expected: `PASS`.
- `pnpm site:sync` then `pnpm site:check` -- expected: `rc=0`.
