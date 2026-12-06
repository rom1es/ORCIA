---
title: 'OPT-06: Pre-template DBOS database, split Redis/S3 fixtures, and scope per-container PG18 lock'
type: refactor
ticket: '1'
created: '2026-12-06'
status: done
baseline_revision: '74d5eb8bf66757c50cc9dd21374adfb29b185092'  # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: auto
lenses_ran:
  - arch-orcia
  - edge-case-hunter
  - verification-gap
review_loop_iteration: 0
context:
  - tests/integration/_shared_topology_fixture.py
  - tests/integration/conftest.py
  - .github/workflows/ci.yml
  - tests/unit/tooling/test_shared_test_infra.py
  - tests/integration/db/test_shared_topology_pg18.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, INV-2, INV-5, OKR-1

**Problem:** Each PG18 integration test currently re-runs 40+ DBOS DDL migrations on a fresh database, boots unused Redis 7.4 and SeaweedFS containers for PG18-only tests, and serializes xdist workers on a single global `/tmp/orcia_pg18_template_clone.lock`, capping CI `python-integration-pg18` at `-n 2` (`15–17m`).

**Approach:** Pre-migrate `orcia_dbos_template` (and DBOS schema in `orcia_template`) once per worker PG18 container using public `DBOS.migrate` and `SQLAlchemyDatasource.migrate`, clone both databases per test under a per-container lock inside `sock_dir`, split optional Redis and SeaweedFS fixtures with lazy on-demand boot in `tests/integration/conftest.py`, and raise CI `python-integration-pg18` to `-n 4 --dist loadfile` after local verification confirms `<= 10m` and zero `ObjectInUseError`.

## Boundaries & Constraints

**Always:**
- `INV-2`: Collect integration coverage via `coverage run --parallel-mode --branch -m pytest ... --no-cov`, never `pytest --cov` with `testcontainers`.
- `INV-5`: Verify real PG18 catalog state (`pg_database.datistemplate`, `dbos.dbos_migrations`, `dbos.dbos_datasource_migrations`, and empty `dbos.workflow_status` in cloned DBs).
- Preserve per-test database isolation (`DROP DATABASE ... WITH (FORCE)` + `CREATE DATABASE ... TEMPLATE` for both `orcia_test_<worker>` and `orcia_dbos_<worker>`) and Redis `FLUSHDB` before/after tests that activate Redis.
- Use only public `dbos` APIs (`DBOS.migrate`, `SQLAlchemyDatasource.migrate`), keep modified files `<= 350` lines (`R-CORE-11`), and regenerate `tests/README.md`.

**Never:**
- Never touch `OPT-07`–`OPT-13` (CI caches/E2E SPA build/`e2e.yml`, Vitest jsdom split, Playwright `@mobile`/skips, `create_app()` unit migration, standalone PG18 container migrations `26_4a`/`test_alembic_migrations_*`, `wait_for_logs`/`alembic.ini` deprecation warnings, `26_7` DDL hardening, Story 4 consolidations, or Tier-1 coverage ratchets).
- Never import private `dbos._*` modules (`AD-2 Rule 3`), weaken assertions, or run `git commit` without explicit user instruction.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | Pre-templated DBOS & app DBs | `open_shared_integration_topology()` boots PG18 once per worker | `orcia_template` (Alembic + DBOS sys + datasource) and `orcia_dbos_template` (DBOS sys) marked `IS_TEMPLATE true`; per-test clone runs `CREATE DATABASE ... TEMPLATE` for both | Fail fast on migration error; dispose engines in `finally` |
| REQ-02 | Per-container lock path scoping | Distinct `sock_dir` or Unix-socket `host=` query param in `admin_sync_url` | `resolve_template_clone_lock_path()` resolves `<sock_dir>/template_clone.lock`; TCP URLs hash `(host, port)` under `tempfile.gettempdir()`; never global `/tmp/orcia_pg18_template_clone.lock` | Explicit `lock_path` override still honored; invalid PG identifiers raise `ValueError` |
| REQ-02 | PG18-only test skips Redis/S3 | Test uses `isolated_worker_pg18_env` without accessing `.redis_url`/`.s3_endpoint_url` or Redis/S3 fixtures | Fresh `SharedIntegrationTopology` starts with `redis_started=False`, `seaweedfs_started=False`; `isolated_worker_pg18_env` sets `REDIS_URL=""`, clears S3 env vars, and PG18-only test does not flip `redis_started`/`seaweedfs_started` | `create_app()` lifespan keeps `redis_client=None` and `pack_cas_storage=None` cleanly |
| REQ-02 | Lazy & split Redis/S3 activation | Test accesses `topo.redis_url`/`topo.s3_endpoint_url` or requests `isolated_worker_redis_env`/`isolated_worker_s3_env` | Container boots at most once per worker session via `ExitStack`, sets env vars via `monkeypatch`, and flushes worker Redis before & after test | Teardown stops only containers actually started on that worker |
| REQ-03 | CI `-n 4 --dist loadfile` | `coverage run --parallel-mode --branch -m pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` | All integration tests pass (`rc=0`), `0` `ObjectInUseError`, wall-time `<= 10m` (`600s`), `coverage combine` succeeds | Do not raise CI `-n 2` to `-n 4` if local `-n 4` fails or exceeds `10m` |
| INV-5 | Clean cloned DBOS catalog | Fresh `isolated_worker_pg18_env` before app boot | `orcia_dbos_template` has `datistemplate=true`; cloned DBs have `dbos.dbos_migrations` populated and `dbos.workflow_status` empty (`0` rows) | Assertion fails if template unmigrated or leaks runtime rows |

</frozen-after-approval>

## Code Map

- `tests/integration/_shared_topology_fixture.py` -- Session PG18 topology, DBOS/app template preparation, per-container `flock`, and lazy Redis/SeaweedFS `ExitStack` controller (`<= 350` L).
- `tests/integration/conftest.py` -- `shared_pg18_topology`, `shared_integration_topology` alias, `shared_redis_service`, `shared_seaweedfs_service`, `isolated_worker_pg18_env` (with `REDIS_URL=""`, cleared S3 env vars, and per-test lazy hooks), plus `isolated_worker_redis_env` and `isolated_worker_s3_env`.
- `tests/README.md` -- Generated fixture index (`scripts/generate_test_fixture_index.py`).
- `tests/unit/tooling/test_shared_test_infra.py` -- Socket-hermetic unit tests (`<= 5` mocks) for lock path scoping, DBOS template SQL, and lazy Redis/S3 controller.
- `tests/integration/db/test_shared_topology_pg18.py` -- Real PG18 catalog verification (`INV-5`), per-container lock existence, and non-activation check (`before_redis`/`before_s3` unchanged + `REDIS_URL == ""` + S3 env unset).
- `.github/workflows/ci.yml` -- Raise `python-integration-pg18` (L160) from `-n 2 --dist loadfile` to `-n 4 --dist loadfile` only after local `-n 4` verification passes `<= 10m`.
- `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` -- Read-only context: `_init_redis_and_sse()` defaults missing `REDIS_URL` to `localhost:6379` when `ORCIA_ENABLE_PG_SESSION_MAKER=1`, requiring `REDIS_URL=""`.
- `apps/api/src/orcia_api/dependencies/_lifespan_infra.py` -- Read-only context: `startup_declarative_packs_and_dbos()` runs DBOS migrations on `orcia_test_<worker>` unless already migrated.

## Tasks & Acceptance

**Execution:**
- [x] `tests/integration/_shared_topology_fixture.py` -- Add `DEFAULT_DBOS_TEMPLATE_DB`, `run_dbos_schema_migrations()` (public `DBOS.migrate` & `SQLAlchemyDatasource.migrate`), `prepare_dbos_template_database()`, `resolve_template_clone_lock_path()`, `_LazyOptionalServices`, and lazy `open_shared_integration_topology(start_redis=False, start_seaweedfs=False)` -- Eliminates repeated DBOS migrations, global lock contention, and unused container boots (`REQ-01`, `REQ-02`).
- [x] `tests/integration/conftest.py` -- Split `shared_pg18_topology`, `shared_redis_service`, `shared_seaweedfs_service`, `isolated_worker_redis_env`, `isolated_worker_s3_env`; update `isolated_worker_pg18_env` to pass per-container `lock_path`, set `REDIS_URL=""`, clear S3 env vars, and bind lazy hooks -- Skips unused Redis/SeaweedFS for PG18-only tests (`REQ-02`).
- [x] `tests/README.md` -- Regenerate via `.venv/bin/python scripts/generate_test_fixture_index.py` -- Keeps `fixture-index` static gate green.
- [x] `tests/unit/tooling/test_shared_test_infra.py` -- Add socket-hermetic unit tests (`<= 5` mocks) covering I/O matrix lock scoping, dual-template SQL + backend termination, and fresh-instance `redis_started is False` / `seaweedfs_started is False` + lazy single-boot behavior -- Proves `REQ-01` & `REQ-02` at L1a.
- [x] `tests/integration/db/test_shared_topology_pg18.py` -- Assert `orcia_dbos_template` `datistemplate=true`, `dbos.dbos_migrations` & `dbos.dbos_datasource_migrations` populated, `dbos.workflow_status` empty, `topo.template_clone_lock_path` inside `pg_sock_dir`, `REDIS_URL == ""` + S3 env unset, and `topo.redis_started == before_redis` / `topo.seaweedfs_started == before_s3` (avoiding xdist session-order flake) -- Proves `INV-5` & `REQ-01`/`REQ-02`.
- [x] `.github/workflows/ci.yml` -- Raise L160 from `-n 2 --dist loadfile` to `-n 4 --dist loadfile` ONLY after local `-n 4` coverage run passes in `<= 10m` with `0` `ObjectInUseError` -- Delivers `REQ-03` (`OKR-1`).

**Acceptance Criteria:**
- REQ-01: WHEN `open_shared_integration_topology()` initializes a worker PG18 container, it shall pre-migrate `orcia_dbos_template` and DBOS schema in `orcia_template` once and clone `orcia_dbos_<worker>` per test without re-running DBOS DDL migrations.
- REQ-02: WHEN a PG18-only test requests `isolated_worker_pg18_env` without Redis or SeaweedFS, no Redis/SeaweedFS container shall start during that test, and template clone locks shall scope per PG18 container/socket directory.
- REQ-03: WHEN `.github/workflows/ci.yml` executes `python-integration-pg18` at `-n 4 --dist loadfile`, all non-perf integration tests shall pass with `0` `ObjectInUseError` within `10m` (`600s`).

## Implementation Notes

- Added `isolated_worker_s3_env` to `tests/integration/api/test_dbos_return_loops_and_claim_check.py::test_packs_registry_healthcheck_and_zip_export_endpoints` so `create_app()` lifespan uploads `orcia-pack-sdlc` to SeaweedFS CAS before `/api/v1/packs/export/ws-portal-core` verifies `sdlc/pack.yaml`.

## Plan Change Log

## Review Triage Log

### Pass 1 (`thorough`: `arch-orcia`, `edge-case-hunter`, `verification-gap`)
- **Verdict counts:** `2` high, `4` medium, `3` low, `1` false (13 raw findings across 3 lenses; 3 overlaps grouped by root cause).
- **`[arch-orcia #1]` Silent Redis fallback in L2 tests** — Verdict: `high` | Route: `patch` | Evidence: `test_story_23_5_search_scope_and_cache_postgres18.py:143` (runs first in file), `test_story_23_5_federated_search_postgres18.py:29` (`speed2_cache_hit is True`), and `test_story_23_2_sse_auth_and_streams_pg18.py:13` (`PG18 + Redis` SSE) never access `.redis_url` or request `isolated_worker_redis_env`, degrading to `redis_client=None` / `_unit_test_local_cache`.
- **`[arch-orcia #2]` Premature `ci.yml` `-n 4` edit** — Verdict: `false` | Route: `reject` | Evidence: `.github/workflows/ci.yml:160` was edited only after `coverage run ... pytest tests/integration -n 4 --dist loadfile` passed (`136` passed, `ELAPSED_S=544 <= 600s`, `0` `ObjectInUseError`, `COMBINE_RC=0`); checkboxes & TLR §3 close at final step.
- **`[arch-orcia #3]` TLR index out of sync** — Verdict: `high` | Route: `patch` | Evidence: `scripts/check_implementation_docs.py` failed `rc=1` because `docs/implementation-artifacts/tech-lead-reports/README.md` needs regeneration via `scripts/generate_tlr_index.py`.
- **`[arch-orcia #4]` `_shared_topology_fixture.py` `355` L vs `<= 350` L cap** — Verdict: `low` | Route: `patch` | Evidence: `wc -l` confirmed `355` lines vs plan boundary `<= 350` lines; trim 6+ lines cleanly.
- **`[arch-orcia #5, edge-case-hunter #3]` Fixture ordering & mid-test Redis flush** — Verdict: `medium` | Route: `patch` | Evidence: `tests/integration/conftest.py:123-156` checks only `isolated_worker_*` (ignoring `shared_redis_service` / `shared_seaweedfs_service`) and binds `_on_redis` even when `isolated_worker_redis_env` is active, causing a mid-test `FLUSHDB` if `.redis_url` is read later.
- **`[arch-orcia #6, edge-case-hunter #2]` `resolve_template_clone_lock_path` empty/TCP `?host=` query** — Verdict: `medium` | Route: `patch` | Evidence: `_shared_topology_fixture.py:194-196` treats `("",)` or `"127.0.0.1"` as a `Path` in CWD instead of checking `.startswith("/")`.
- **`[edge-case-hunter #1]` `_warmup_seaweedfs` ordering in `ensure_seaweedfs`** — Verdict: `low` | Route: `patch` | Evidence: `_shared_topology_fixture.py:96-97` assigns `self._s3_endpoint_url` before `_warmup_seaweedfs()` completes.
- **`[edge-case-hunter #4]` `pg_terminate_backend` synchronous timeout** — Verdict: `low` | Route: `patch` | Evidence: `_shared_topology_fixture.py:277` calls `pg_terminate_backend(pid)` without PG18's `5000` ms wait timeout.
- **`[verification-gap #1]` `open_shared_integration_topology()` lazy defaults untested** — Verdict: `medium` | Route: `patch` | Evidence: `test_shared_test_infra.py` constructs `SharedIntegrationTopology` directly without calling `open_shared_integration_topology()`.
- **`[verification-gap #2, arch-orcia #7]` `conftest.py` split Redis/S3 fixtures & `FLUSHDB` untested at L1a** — Verdict: `medium` | Route: `patch` | Evidence: zero L1a tests exercise `isolated_worker_pg18_env`, `isolated_worker_redis_env`, and `isolated_worker_s3_env` env/flush behavior.

## Design Notes

1. **Dual DBOS Pre-Migration:** `startup_declarative_packs_and_dbos()` targets `DATABASE_URL` (`orcia_test_<worker>`), while DBOS-dedicated tests (`test_story_3_2b_persistence_postgres18.py`) target `DBOS_SYSTEM_DATABASE_URL` (`orcia_dbos_<worker>`). Pre-migrating both `orcia_template` (via `DBOS.migrate` + `SQLAlchemyDatasource.migrate`) and `orcia_dbos_template` (via `DBOS.migrate`) eliminates 40+ migrations across both code paths.
2. **Order-Safe Lazy Integration Assertion:** Because `shared_pg18_topology` is session-scoped per xdist worker, `test_shared_topology_pg18.py` captures `before_redis`/`before_s3` and asserts neither flips during the PG18-only test, while unit tests verify the strict `False` initial state on a fresh instance.

## Verification

### AD-17 Test Delta
- **L1a Python Unit:** Extend `tests/unit/tooling/test_shared_test_infra.py`.
- **L1b TS / Vitest:** N/A (Python integration fixture & CI concurrency change only).
- **L2 PG18 / Redis / S3:** Extend `tests/integration/db/test_shared_topology_pg18.py`; verify full `tests/integration -n 4 --dist loadfile --no-cov -m "not perf"` via `coverage run --parallel-mode --branch`.
- **L3 Contract / L4 Evals / Security / L5 E2E:** N/A (no OpenAPI, LLM prompt, auth/RBAC, or Playwright paths modified).

**Commands:**
- `.venv/bin/python scripts/agent_check.py static` -- expected: `rc=0` (including `fixture-index`).
- `.venv/bin/pytest tests/unit/tooling/test_shared_test_infra.py --no-cov -q` -- expected: all unit cases pass.
- `.venv/bin/pytest tests/integration/db/test_shared_topology_pg18.py tests/integration/api/test_story_26_8_continue_in_process_dbos_postgres18.py tests/integration/test_story_3_2b_persistence_postgres18.py tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py tests/integration/test_story_31_2_pack_import_and_day0_postgres18_s3.py --no-cov -q` -- expected: all targeted PG18/DBOS/Redis/S3 tests pass.
- `.venv/bin/coverage run --parallel-mode --branch -m pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` (with `cov_hook` `PYTHONPATH` + `COVERAGE_PROCESS_START=pyproject.toml` + `COVERAGE_FILE=.coverage.integration`) followed by `coverage combine` -- expected: `rc=0`, `0` `ObjectInUseError`, wall-time `<= 600s`.
