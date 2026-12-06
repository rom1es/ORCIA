---
id: 6
type: story
title: "OPT-11: Migrate 3 standalone PG18 container files, clear deprecation warnings, and harden 26_7 Alembic catalog checks"
parent: epic-test-estate-optimization
covers: [REQ-16, REQ-17, REQ-18]
okrs: [OKR-1, OKR-5]
invariants: [INV-2, INV-5]
context:
  - tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py
  - tests/integration/db/test_alembic_migrations_core_pg18.py
  - tests/integration/db/test_alembic_migrations_governance_pg18.py
  - tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py
  - infra/migrations/alembic.ini
  - tests/integration/_shared_topology_fixture.py
after: [1]
refined: true
hitl: false
risk: medium
---

# OPT-11: Migrate 3 standalone PG18 container files, clear deprecation warnings, and harden 26_7 Alembic catalog checks

## Description

Migrate the `3` remaining non-crash standalone PG18 container files (`7` container boots) onto `SharedIntegrationTopology`, clear remaining `wait_for_logs`, `testcontainers.postgres`, and Alembic deprecation warnings, and harden `test_story_26_7_alembic_upgrade_downgrade_postgres18` with real PostgreSQL catalog assertions.

## Requirements

- **REQ-16 — Standalone PG18 Container Burn-Down:** WHEN `26_4a` and `test_alembic_migrations_{core,governance}_pg18.py` migrate to `SharedIntegrationTopology`, standalone container files shall total at most `4`.
- **REQ-17 — Zero Integration Deprecation Warnings:** WHEN pytest runs `tests/integration/`, container helpers and `infra/migrations/alembic.ini` shall emit zero `wait_for_logs`, `testcontainers.postgres`, or `path_separator` warnings.
- **REQ-18 (OKR-5) — Hardened `26_7` Alembic Catalog Checks:** WHEN `test_story_26_7_alembic_upgrade_downgrade_postgres18` runs downgrade and re-upgrade, the test shall verify `information_schema` and `pg_indexes` state on PG18.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Safe Integration Coverage), `INV-5` (Real PG18 Catalog Verification).
- Must not change: Keep the `4` genuinely justified standalone container files untouched for crash/kill/restart/raw-socket coverage (`test_real_containers.py`, `test_story_7_0b_opensearch_log_sink_container.py`, `test_story_3_2f_real_api_run_and_restart_postgres18.py`, `test_story_3_2s_dbos_postgres18.py`).

## Target Files & CI Changes

- **Target Files (`Step 2 Audit`):**
  - `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` (migrate standalone PG18/Redis container boots to `isolated_worker_pg18_env` / `SharedIntegrationTopology`; remove `testcontainers.postgres.PostgresContainer` at `L19` and `wait_for_logs`).
  - `tests/integration/db/test_alembic_migrations_core_pg18.py` (migrate standalone PG18 container boots to `SharedIntegrationTopology` with an isolated fresh database inside the shared PG18 instance).
  - `tests/integration/db/test_alembic_migrations_governance_pg18.py` (migrate standalone PG18 container boots to `SharedIntegrationTopology` with an isolated fresh database).
  - `tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py` (`L415–448`: add PG18 `information_schema.tables`, `information_schema.columns`, and `pg_indexes` assertions after `downgrade 20261122_266a` and after `upgrade head`).
  - `infra/migrations/alembic.ini` (add `path_separator = os` alongside existing `version_path_separator = os`).
  - Replace remaining `wait_for_logs` (`16` sites across `6` files) with `LogMessageWaitStrategy` / `wait_for_container_ready` helpers:
    - `tests/integration/_shared_topology_fixture.py` (`L198–199`)
    - `tests/integration/_tc_socket_helpers.py`
    - `tests/integration/test_real_containers.py`
    - `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py`
    - `tests/integration/test_story_3_2s_dbos_postgres18.py`
- **CI Workflow Changes:** None.

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | N/A | — | N/A: changes reside strictly in L2 integration tests & Alembic config |
| **L1b — TS / Vitest** | N/A | — | N/A: no frontend/TS file modified |
| **L2 — PG18 / Redis / S3** | Extend | `.venv/bin/pytest tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py tests/integration/db/test_alembic_migrations_core_pg18.py tests/integration/db/test_alembic_migrations_governance_pg18.py tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py tests/integration/test_real_containers.py tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py tests/integration/test_story_3_2s_dbos_postgres18.py --no-cov -q` | Verifies all migrated files, `26_7` catalog assertions, and zero deprecation warnings |
| **L3 — Contract & Conformance** | N/A | — | N/A: no OpenAPI or connector port change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no eval change |
| **Security / Red-Team** | N/A | — | N/A: no security boundary change |
| **L5 — Playwright E2E** | N/A | — | N/A: no E2E spec modified |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-16 | Search `tests/integration/` for `PostgresContainer` / `DockerContainer` outside `_shared_topology_fixture.py` | Only `<= 4` justified standalone container files remain (`0` in `26_4a` or `test_alembic_migrations_*_pg18.py`) | `scripts/agent_search.py` + `pytest` run on all `3` migrated files |
| REQ-17 | Run target integration suites with `-W default` (or `-W error::DeprecationWarning`) | `0` `wait_for_logs`, `testcontainers.postgres`, or Alembic `path_separator` warnings emitted | `pytest ... --no-cov` warning output |
| REQ-18 (OKR-5) | `pytest tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py -k alembic --no-cov -q` | Test verifies exact `20261122_267` schema tables/columns/indexes absent on downgrade and restored on `upgrade head` | `pytest` PG18 run |

Verify: Run all touched PG18 integration files with `--no-cov` and confirm `0` failures, `0` `wait_for_logs`/`alembic` deprecation warnings, `<= 4` standalone container files, and `26_7` catalog assertions passing.

## References

- parent — `docs/implementation-artifacts/bmad/epic-test-estate-optimization/epic-test-estate-optimization.md`, section Requirements
- strategy — `docs/testing-strategy.md`, section 4.2 (`Standalone Container Exception`, `Alembic Reversibility`)
- audit (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step2-optimization-audit.md`, sections 2.2, 2.3 & 3 (`OPT-11`)

## Notes

- Risk `medium`: Depends on `OPT-06` (`after = [1]`) so `SharedIntegrationTopology` provides clean per-container locking and optional Redis/S3 fixtures for pure Alembic migration suites.
