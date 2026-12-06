---
date: 2026-12-06
story: "1"
domain: "Test Infrastructure & CI / PG18 Shared Topology (refactor)"
summary: "Pre-template DBOS databases, split optional Redis/SeaweedFS fixtures with lazy boot, scope template clone locks per PG18 socket directory, and unlock CI -n 4 --dist loadfile."
status: done
route: full
baseline_commit: "74d5eb8bf66757c50cc9dd21374adfb29b185092" # pragma: allowlist secret
review_loop_iteration: 0
---

# 1 (`OPT-06`) — Pre-template DBOS database, split Redis/S3 fixtures, and scope per-container PG18 lock

- **Date**: 2026-12-06
- **Story / Sprint Key**: `1` (`OPT-06`, `epic-test-estate-optimization`)
- **Capability(ies)**: N/A (test estate & CI infrastructure only)
- **Author / Context**: Eliminate repeated DBOS DDL migrations, unused Redis/SeaweedFS container boots for PG18-only tests, and global `flock` contention across workers so CI `python-integration-pg18` scales safely from `-n 2` to `-n 4 --dist loadfile`. | Risk: `high`
- **Associated Commits**: Uncommitted working tree (baseline `74d5eb8bf66757c50cc9dd21374adfb29b185092`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `high` (`SharedIntegrationTopology` across `84` integration test files + CI `-n 4` scaling)
**Traces:** REQ-01, REQ-02, REQ-03, INV-2, INV-5, OKR-1

**Problem:** Each PG18 integration test currently re-runs 40+ DBOS DDL migrations on a fresh database, boots unused Redis 7.4 and SeaweedFS containers for PG18-only tests (`56/84` files), and serializes all workers on a single global `/tmp/orcia_pg18_template_clone.lock`, capping CI `python-integration-pg18` at `-n 2` (`15–17m`).

**Approach:** Pre-migrate `orcia_dbos_template` and the DBOS schema inside `orcia_template` once per PG18 worker session via public `DBOS.migrate` / `SQLAlchemyDatasource.migrate`, clone both databases per test under a per-container `sock_dir / "template_clone.lock"`, split optional Redis/SeaweedFS fixtures with lazy on-demand boot in `tests/integration/conftest.py`, and upgrade `.github/workflows/ci.yml` `python-integration-pg18` to `-n 4 --dist loadfile` after local `-n 4` verification confirms `<= 10m` and zero `ObjectInUseError`.

### 1.2 Exploration, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)
- **Targets**: `4` | **Query tokens**: `conftest, fixture, infra, shared, topology`
- **Scope Ceiling**: `6/15` files (`<= 12` `INV-6` lot cap)

#### 1. Target Symbols & Line Ranges
- `tests/integration/_shared_topology_fixture.py` (`231` L): `SharedIntegrationTopology` (`L39-53`), `resolve_worker_identity` (`L56-61`), `_acquire_file_lock` (`L65-72`), `prepare_pg18_template_database` (`L98-129`), `clone_worker_database_from_template` (`L132-161`), `open_shared_integration_topology` (`L165-231`).
- `tests/integration/conftest.py` (`66` L): `_flush_worker_redis` (`L19-24`), `shared_integration_topology` (`L28-31`), `isolated_worker_pg18_env` (`L35-66`).
- `tests/unit/tooling/test_shared_test_infra.py` (`150` L): `test_integration_worker_isolation_and_flock_template_clone` (`L110-150`).
- `tests/integration/db/test_shared_topology_pg18.py` (`64` L): `test_shared_topology_template_clone_typed_seeds_and_create_app` (`L21-64`).
- `.github/workflows/ci.yml` (`L130-169`): `python-integration-pg18` job (`-n 2 --dist loadfile` at `L160`).
- Read-only context verified: `apps/api/src/orcia_api/dependencies/_lifespan_infra.py` (`L153-181`, DBOS migrations run on `DATABASE_URL` app DB) and `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` (`L92-105`, `REDIS_URL=""` required to skip `localhost:6379` when `ORCIA_ENABLE_PG_SESSION_MAKER=1`).

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Unit (`tests/unit/`):** `tests/unit/tooling/test_shared_test_infra.py` [canonical], `tests/unit/tooling/test_agent_rules_and_fixture_index.py` [canonical]
- **PG18 Integration (`tests/integration/`):** `tests/integration/db/test_shared_topology_pg18.py` [canonical], `tests/integration/api/test_story_26_8_continue_in_process_dbos_postgres18.py`, `tests/integration/test_story_3_2b_persistence_postgres18.py`, `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py`, `tests/integration/test_story_31_2_pack_import_and_day0_postgres18_s3.py` (+80 shared-topology files).

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
- None matched (test infrastructure & CI job configuration only).

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
- `tests/integration/conftest.py`: `shared_integration_topology`, `isolated_worker_pg18_env`
- `tests/integration/_shared_topology_fixture.py`: `SharedIntegrationTopology`, `clone_worker_database_from_template()`, `open_shared_integration_topology()`, `prepare_pg18_template_database()`

**Always:** Enforce `INV-2` (`coverage run --parallel-mode --branch -m pytest --no-cov`), `INV-5` (real PG18 catalog assertions), per-test DB/Redis isolation, public `dbos` migration APIs (`DBOS.migrate`, `SQLAlchemyDatasource.migrate`), and `tests/README.md` regeneration.

**Never:** Never modify `OPT-07`–`OPT-13` targets, import `dbos._*`, run `pytest --cov` with `testcontainers`, or run `git commit` without explicit user instruction.

### 1.3 Acceptance Criteria
- REQ-01: WHEN `open_shared_integration_topology()` initializes a worker PG18 container, it shall pre-migrate `orcia_dbos_template` and DBOS schema in `orcia_template` once and clone `orcia_dbos_<worker>` per test without re-running DBOS DDL migrations.
- REQ-02: WHEN tests request PG18 without Redis or SeaweedFS, `tests/integration/conftest.py` shall skip booting unused containers for that test and scope clone locks per PG18 container/socket directory.
- REQ-03 (OKR-1): WHEN `.github/workflows/ci.yml` executes `python-integration-pg18`, the job shall run `tests/integration` at `-n 4 --dist loadfile` within `10` minutes and with zero `ObjectInUseError`.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|---------------|----------------------------|----------------|
| REQ-01 | Pre-templated DBOS & app DBs | `open_shared_integration_topology()` boots PG18 once per worker | `orcia_template` and `orcia_dbos_template` marked `IS_TEMPLATE true`; per-test clone runs `CREATE DATABASE ... TEMPLATE` for both | Fail fast on migration error; dispose engines |
| REQ-02 | Per-container lock path scoping | Distinct `sock_dir` or Unix-socket `host=` param | `resolve_template_clone_lock_path()` returns `<sock_dir>/template_clone.lock` (TCP hashes `(host, port)`); never `/tmp/orcia_pg18_template_clone.lock` | Explicit `lock_path` honored; invalid id raises `ValueError` |
| REQ-02 | PG18-only test skips Redis/S3 | `isolated_worker_pg18_env` without Redis/S3 access | Fresh instance starts `redis_started=False`, `seaweedfs_started=False`; `REDIS_URL=""` + S3 unset; PG18-only test does not flip started flags | `create_app()` keeps `redis_client=None` and `pack_cas_storage=None` |
| REQ-02 | Lazy & split Redis/S3 activation | Access `topo.redis_url`/`topo.s3_endpoint_url` or request `isolated_worker_redis_env`/`isolated_worker_s3_env` | Container boots once per worker via `ExitStack`, sets env via `monkeypatch`, flushes Redis before & after test | Teardown closes only started containers |
| REQ-03 | CI `-n 4 --dist loadfile` | `coverage run --parallel-mode --branch -m pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` | All integration cases pass (`rc=0`), `0` `ObjectInUseError`, `<= 600s`, clean `coverage combine` | Keep `-n 2` if local `-n 4` fails or `> 600s` |
| INV-5 | Clean cloned DBOS catalog | Fresh `isolated_worker_pg18_env` | `pg_database.datistemplate=true` for `orcia_dbos_template`; cloned DBs have `dbos.dbos_migrations` populated and `dbos.workflow_status` = `0` rows | Assert failure on missing template or leaked rows |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._ (DBOS internal system tables only, pre-migrated inside ephemeral PG18 testcontainers via `DBOS.migrate` and `SQLAlchemyDatasource.migrate`.)

### 2.2 Integration Fixtures, Tooling & CI
- [x] `tests/integration/_shared_topology_fixture.py` -- Pre-migrate `orcia_dbos_template` & `orcia_template` DBOS schema, add `resolve_template_clone_lock_path()`, clone both DBs under per-container lock, and add lazy Redis/SeaweedFS `ExitStack` controller (`start_redis=False, start_seaweedfs=False` default).
- [x] `tests/integration/conftest.py` -- Split `shared_pg18_topology`, `shared_redis_service`, `shared_seaweedfs_service`, `isolated_worker_redis_env`, `isolated_worker_s3_env`, and update `isolated_worker_pg18_env` (`REDIS_URL=""`, cleared S3 env, per-container lock, lazy hooks).
- [x] `tests/README.md` -- Regenerate fixture index via `.venv/bin/python scripts/generate_test_fixture_index.py`.
- [x] `tests/unit/tooling/test_shared_test_infra.py` -- Add socket-hermetic unit coverage (`<= 5` mocks) for lock scoping, dual-template cloning SQL, and lazy Redis/SeaweedFS startup.
- [x] `tests/integration/db/test_shared_topology_pg18.py` -- Verify PG18 catalog (`INV-5`), per-container lock inside `pg_sock_dir`, `REDIS_URL=""` + S3 env unset, and `before_redis`/`before_s3` non-activation.
- [x] `.github/workflows/ci.yml` -- Raise `python-integration-pg18` from `-n 2` to `-n 4 --dist loadfile` after local `-n 4` verification passes in `<= 10m`.
- [x] Implicit infra consumers updated during execution/review: `tests/integration/api/test_dbos_return_loops_and_claim_check.py` (`isolated_worker_s3_env`), `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py`, `tests/integration/api/test_story_23_5_federated_search_postgres18.py`, and `tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py` (`isolated_worker_redis_env`).

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Targets | Justification / Invariant |
|-------|--------|---------|---------------------------|
| L1a Unit (Python) | Extend | `tests/unit/tooling/test_shared_test_infra.py` | `REQ-01`, `REQ-02`: lock path scoping, DBOS template clone SQL, lazy container controller. |
| L1b Frontend Unit (Vitest) | N/A | None | No TypeScript/UI changes. |
| L2 Integration (PG18 + Redis + S3) | Extend | `tests/integration/db/test_shared_topology_pg18.py`, full `tests/integration -n 4 --dist loadfile --no-cov -m "not perf"` | `INV-2`, `INV-5`, `REQ-03`: real PG18 catalog checks + full parallel coverage run `<= 10m`. |
| L3 Contract / OpenAPI | N/A | None | No API schema or connector contract changes. |
| L4 Evals / Fuzz / Perf | N/A | None | No LLM prompts or eval datasets modified. |
| Security | N/A | None | No auth/RBAC/SSRF boundary changes. |
| L5 Playwright E2E | N/A | None | Playwright uses `infra/scripts/e2e/e2e_stack.py`, not `_shared_topology_fixture.py`. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Purpose |
| :--- | :--- | :--- |
| `.github/workflows/ci.yml` | Modified | Raise `python-integration-pg18` from `-n 2 --dist loadfile` to `-n 4 --dist loadfile` after `<= 10m` verification (`REQ-03`, `OKR-1`) |
| `tests/integration/_shared_topology_fixture.py` | Modified | Pre-migrate `orcia_dbos_template` & `orcia_template` DBOS schema via public `DBOS.migrate` / `SQLAlchemyDatasource.migrate`, clone via `STRATEGY = FILE_COPY` + ephemeral PG18 flags, scope `resolve_template_clone_lock_path()`, and lazy-boot Redis (`?socket_timeout=30`) & SeaweedFS (`_warmup_seaweedfs`) (`349` L) |
| `tests/integration/conftest.py` | Modified | Split `shared_pg18_topology`, `shared_redis_service`, `shared_seaweedfs_service`, `isolated_worker_redis_env`, `isolated_worker_s3_env`; clear unused Redis/S3 env in `isolated_worker_pg18_env` (`167` L) |
| `tests/integration/db/test_shared_topology_pg18.py` | Modified | Assert `orcia_dbos_template` `datistemplate=true`, `dbos.dbos_migrations`/`dbos_datasource_migrations`, `0` runtime rows, per-container lock path, and order-safe non-activation (`INV-5`) |
| `tests/integration/api/test_dbos_return_loops_and_claim_check.py` | Modified | Add explicit `isolated_worker_s3_env` to `test_packs_registry_healthcheck_and_zip_export_endpoints` |
| `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py` | Modified | Add explicit `isolated_worker_redis_env` to `test_story_23_5_federated_search_multi_user_isolation_postgres18` |
| `tests/integration/api/test_story_23_5_federated_search_postgres18.py` | Modified | Add explicit `isolated_worker_redis_env` to `test_story_23_5_federated_search_reads_real_pg18_without_invented_data` |
| `tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py` | Modified | Add explicit `isolated_worker_redis_env` to `test_story_23_2_sse_streams_auth_scope_and_cassette_on_real_composition_root_pg18` |
| `tests/unit/tooling/test_shared_test_infra.py` | Modified | Add L1a tests for lock scoping, dual-template DDL, `open_shared_integration_topology()` lazy defaults, and `conftest.py` Redis/S3 isolation (`400` L) |
| `tests/README.md` | Regenerated | Updated shared fixture index (`scripts/generate_test_fixture_index.py`) |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Regenerated | Updated TLR index (`scripts/generate_tlr_index.py`) |
| `docs/implementation-artifacts/bmad/epic-test-estate-optimization/tickets/story-opt-06-pg18-dbos-template-and-container-lock-plan.md` | Created | BMAD execution plan (`status: done`, ticked tasks, triage log) |
| `docs/implementation-artifacts/tech-lead-reports/2026-12-06-story-opt-06-pg18-dbos-template-and-container-lock-tech-lead-report.md` | Created | Sole committed story TLR (§1–§3) |

### 3.2 Quantitative Metrics & Verification Results
- **Full PG18 Integration (`-n 4 --dist loadfile` + branch coverage, `INV-2`, `REQ-03`):**
  - Command: `.venv/bin/coverage run --parallel-mode --branch -m pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` + `.venv/bin/coverage combine`
  - Result: **`136 passed` (`RC=0`), `0` failures, `0` `ObjectInUseError`, wall-time `525s` (`8m 45s <= 600s`), `Combined 5 files` (`COMBINE_RC=0`)**
  - Per-test PG18 setup latency dropped from `2.67s` to `0.18s–0.22s` via ephemeral PG18 flags + `STRATEGY = FILE_COPY` + pre-migrated DBOS templates.
- **L1a Unit (`tests/unit/tooling/test_shared_test_infra.py`):** **`12 passed`** (`RC=0`, `<= 4` mocks per test).
- **Static & Docs Gates:** `.venv/bin/python scripts/agent_check.py static` (`11/11` gates PASS), `.venv/bin/python scripts/check_implementation_docs.py` (`306` TLRs in sync), `.venv/bin/python scripts/generate_test_fixture_index.py --check` PASS.
- **Thorough Review (`arch-orcia` [`pro`], `edge-case-hunter` [`flash`], `verification-gap` [`flash`]):** All verified findings (`2` high, `4` medium, `3` low; `1` false rejected) patched and re-verified on the final tree (`review_loop_iteration: 0`).
- **Ticket State:** `OPT-06` (story `1` of `epic-test-estate-optimization`) marked `done` via `tickets.py`; working tree left uncommitted per user instruction.
