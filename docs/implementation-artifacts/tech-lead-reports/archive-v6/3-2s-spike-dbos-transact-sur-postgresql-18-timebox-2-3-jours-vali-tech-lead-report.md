# Tech Lead Analysis, Go/No-Go Decision & Implementation Report — Story 3.2s: DBOS Transact Spike on PostgreSQL 18 (2–3 Day Timebox, Pause/Resume, Fork, Schedule, Idempotency & SQLAlchemy Unit of Work Validation)

- **Story Key**: `3-2s-spike-dbos-transact-sur-postgresql-18-timebox-2-3-jours-vali` (`ARCH-P2-SPIKE`)
- **Resolved Action Item**: `ARCH-P2-SPIKE` (`P0`, `depends_on: []`, gates `ARCH-P1` and `ARCH-P2`)
- **Epic**: Epic 3 — Durable Orchestration, Append-Only Blackboard, Assistant Agent & Human Governance
- **Date**: 2026-10-27
- **Authors**: Winston (System Architect) & Amelia (Senior Dev / Tech Lead)
- **Spike Verdict (`C1`, `C2`)**: **🟢 FORMAL GO** (`8 / 8` exit criteria validated on PostgreSQL 18 + Redis 7.4 via `testcontainers-python`)
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Rationale for Amendment A1 (`C1`, `C2`)
In accordance with Amendment A1 of the sprint change proposal (`sprint-change-proposal-2026-10-27.md`), adopting `DBOS Transact` (`ARCH-P2`) and writing the `SQLAlchemy 2.1 Asyncio` repositories (`ARCH-P1`) posed two major risks if tackled directly inside `Story 3.2b`:
1. **Dependency inversion (`C2`)**: The durable orchestration engine dictates the lifecycle of SQL transactions (`AsyncSession`). Designing the `SQLAlchemy 2.1 Asyncio` repositories before battle-testing DBOS's transactional mechanism risked having to rewrite all 8 domain repositories.
2. **Empirical validation of the 8 critical primitives (`C1`)**: Pause/resume after an abrupt crash (`SIGKILL`), targeted replay starting from step $N$ (`fork_workflow`), declarative scheduling (cron), transactional deduplication (`SetWorkflowID`), coexistence with the append-only *Blackboard* (protected by a PostgreSQL trigger), coexistence with `Dramatiq 2.1.0`, `SQLAlchemy 2.1 Asyncio` (`asyncpg`) integration, and deterministic execution `< 30 s` under `testcontainers-python`.

### 1.2 GitNexus Impact Analysis (`repo: "ORCIA"`)
- `gitnexus_impact({target: "packages/orcia-core/src/orcia_core/orchestration/engine.py", direction: "upstream", repo: "ORCIA"})`:
  - **Risk**: **`LOW`** (`impactedCount: 3`, dependents: `orchestration/__init__.py`, `run_lock_service.py`, `orchestration/seeds.py`).
- To strictly enforce invariant **`AD-19`** (zero imports of `dbos`, `sqlalchemy`, or `dramatiq` in `orcia_kernel` or in public `orcia_core` models/ports), the Unit of Work prototype and spike harness are encapsulated in `packages/orcia-core/src/orcia_core/orchestration/_internal/uow.py` and `packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_spike.py`.

### 1.3 Major Technical Findings from the Spike (`dbos 3.3.0` on PostgreSQL 18)
The spike uncovered and resolved **4 major technical subtleties** in `DBOS Transact` that would have blocked `Story 3.2b` without this upfront investigation:

1. **Transactional API Evolution (`AsyncSQLAlchemyDatasource` vs. `@DBOS.transaction`)**:
   - In `dbos >= 3.x`, the static class attributes `DBOS.transaction` and `DBOS.sql_session` were replaced by the dedicated class **`dbos.AsyncSQLAlchemyDatasource`** (and `SQLAlchemyDatasource` for synchronous mode).
   - `AsyncSQLAlchemyDatasource` creates `dbos.datasource_outputs` (and `dbos.datasource_migrations`) in the `dbos` schema, exposes `ds.sql_session()` (returning the active `AsyncSession`), and provides `await ds.run_tx_step_async(options, func, *args, **kwargs)`.
   - **Decisive architectural advantage for ORCIA**: when a function executed via `run_tx_step_async` is called **inside a `@DBOS.workflow()`**, DBOS executes `async with session.begin():`, runs `await session.flush()` on business writes (`public.*`), and then inserts the serialized step result into `dbos.datasource_outputs` **within the same ACID PostgreSQL transaction** prior to `COMMIT` (and later records the final output in `dbos.operation_outputs` and cleans up `datasource_outputs` at workflow completion). When called **outside a workflow** (e.g., a direct FastAPI HTTP endpoint), `in_wf == False` and DBOS simply runs `async with session.begin():` with zero workflow overhead!

2. **`asyncpg` Driver Pitfall in `PostgresAsyncDatasource._create_engine`**:
   - By default, if no explicit `engine: AsyncEngine` is passed to `AsyncSQLAlchemyDatasource.create(database_url=...)`, the internal helper `dbos._datasource_postgres._make_url` silently rewrites the `drivername` to `"postgresql+psycopg"`.
   - **Locked-in solution in `DbosSqlAlchemyUnitOfWork.create`**: explicitly instantiate `create_async_engine("postgresql+asyncpg://...")` and pass it via `engine=resolved_engine` to `AsyncSQLAlchemyDatasource.create(...)`. The integration test formally asserts `assert runtime.uow.engine.dialect.driver == "asyncpg"`.

3. **Strict Initialization Order `DBOS(config=...)` $\rightarrow$ `AsyncSQLAlchemyDatasource.create(...)` $\rightarrow$ `DBOS.launch()`**:
   - `DBOSRegistry.register_datasource` raises `DBOSException("Datasources must be created before DBOS.launch()")` if `registry.dbos._launched` is `True`. After a `DBOS.destroy(destroy_registry=False)`, the previous `registry.dbos` instance retains `_launched == True` until `DBOS(config=...)` is called. Therefore, `DBOS(config=...)` must always be instantiated **before** `DbosSqlAlchemyUnitOfWork.create(...)`, followed by `DBOS.launch()`.

4. **Declarative Scheduling (`DBOS.apply_schedules` & `ScheduleInput`) and `asyncpg` Prepared Statements**:
   - The legacy `@DBOS.scheduled` decorator is replaced by the atomic declaration `DBOS.apply_schedules([ScheduleInput(schedule_name=..., workflow_fn=..., schedule="*/5 * * * * *", context=...)])`, inspectable via `DBOS.list_schedules(schedule_name_prefix=...)` and deterministically triggerable in tests via `DBOS.trigger_schedule(schedule_name)`.
   - With `asyncpg`, every `await session.execute(sa.text(...))` call uses a PostgreSQL *prepared statement* that accepts only a single SQL command (chaining `DROP TRIGGER ...; CREATE TRIGGER ...;` inside one `sa.text()` is forbidden).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No application Alembic revision (`public.*`) required for the spike; DBOS system tables are automatically created and isolated in the dedicated `dbos` PostgreSQL schema (`dbos_system_schema="dbos"`).

### 2.2 Hexagonal Core & Unit of Work Pattern (`packages/orcia-core/src/orcia_core/orchestration/_internal/`)
The [`uow.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/_internal/uow.py) module defines the session contract that all `SQLAlchemy 2.1 Asyncio` repositories will use in `Story 3.2b` (`ARCH-P1`):

```python
# 1. Startup initialization (Composition Root lifespan):
DBOS(config=dbos_config)
uow = await DbosSqlAlchemyUnitOfWork.create(
    async_database_url="postgresql+asyncpg://...",
    schema="dbos",
    run_migrations=True,
)
DBOS.launch()

# 2. Atomic write execution (identical from FastAPI or inside a @DBOS.workflow()):
await uow.run_transaction(
    repo.save_run_and_outbox_event,
    run_entity,
    outbox_event,
    name="save_run_and_outbox_event",
    isolation_level="READ COMMITTED",
)
```

### 2.3 FastAPI Backend & OpenAPI Contracts
- No impact on the OpenAPI 3.1 contract (`0-diff`).

### 2.4 SPA Interface
- No UI impact.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Validation Table of the 8 Go/No-Go Criteria (`tests/integration/test_story_3_2s_dbos_postgres18.py`)

| # | Exit Criterion | Validated Mechanism | Observed Result on PG 18 + Redis 7.4 | Verdict |
|---|---|---|---|---|
| **1** | **Durable pause & post-crash resume (`SIGKILL`)** | `DBOS.recv_async` $\rightarrow$ `DBOS.destroy()` + `DBOS.launch()` + `_recover_pending_workflows()` $\rightarrow$ `DBOS.send_async` | `PENDING` status verified while waiting without blocking threads; exact resume after crash and receipt of `OPTION_B_APPROVED`. | ✅ **GO** |
| **2** | **Targeted replay (*Rewind / Replay*) from step $N$** | `DBOS.fork_workflow_async(orig_id, start_step=2)` | `fork_step_1` executed **only once** (`0` upstream re-executions); `fork_step_2` and `fork_step_3` executed **twice** under a new `workflow_id`. | ✅ **GO** |
| **3** | **Periodic declarative scheduling (Cron)** | `DBOS.apply_schedules([ScheduleInput(...)])` + `DBOS.list_schedules` + `DBOS.trigger_schedule` | Schedule registered in `dbos.workflow_schedules` and executed with `(scheduled_at, context)` passed through. | ✅ **GO** |
| **4** | **Strict transactional deduplication (`SetWorkflowID`)** | `with SetWorkflowID("<trigger_id>:<idempotency_key>"):` (`concurrency=6`) | 6 concurrent calls return the same output with `exec_count == 1` (`0` duplicates). | ✅ **GO** |
| **5** | **Coexistence with the append-only Blackboard** | Insert via `uow.run_transaction` + attempted `UPDATE` blocked by PostgreSQL trigger | `UPDATE` raises `ERR_BLACKBOARD_APPEND_ONLY_VIOLATION` and rolls back the transaction; *fork* inserts a new row (`total_snapshots == 2`). | ✅ **GO** |
| **6** | **Coexistence with `Dramatiq 2.1.0`** | Calling a `@dramatiq.actor` from a `@DBOS.step()` + Redis 7.4 `RedisBroker` connection | Execution with zero `asyncio` event-loop or connection-pool conflicts. | ✅ **GO** |
| **7** | **`SQLAlchemy 2.1 Asyncio` (`asyncpg`) Unit of Work integration** | `DbosSqlAlchemyUnitOfWork` (`uow.engine.dialect.driver == "asyncpg"`) in workflow and standalone HTTP modes | Atomic commit of domain tables + `dbos.datasource_outputs`/`dbos.operation_outputs` in workflow mode, and direct commit in standalone HTTP mode. | ✅ **GO** |
| **8** | **Deterministic testability `< 30 s` (`testcontainers`)** | PG18 + Redis 7.4 startup, DBOS migrations, execution of all 8 criteria, and `runtime.stop()` | Executed deterministically in **`13.33 s`** (well below the `30 s` threshold). | ✅ **GO** |

### 3.2 Created / Modified Files

| File | Role | Lines |
|---|---|---|
| [`uow.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/_internal/uow.py) | `DbosSqlAlchemyUnitOfWork` (`AsyncSQLAlchemyDatasource` + `asyncpg` driver preservation) for `ARCH-P1` (`100 %` unit coverage) | 91 |
| [`dbos_spike.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_spike.py) | DBOS workflows and `DbosSpikeRuntime` verification harness for all 8 Go/No-Go criteria | 400 |
| [`test_story_3_2s_dbos_postgres18.py`](file:///home/romain/Documents/Projects/ORCIA/tests/integration/test_story_3_2s_dbos_postgres18.py) | Real `testcontainers-python` integration test (PostgreSQL 18 + `pgvector` and Redis 7.4) validating all 8 criteria | 222 |
| [`test_story_3_2s_dbos_spike.py`](file:///home/romain/Documents/Projects/ORCIA/tests/unit/test_story_3_2s_dbos_spike.py) | Unit tests for `DbosSqlAlchemyUnitOfWork`, steps/workflows, and configuration | 228 |
| [`spec-3-2s-spike-dbos-transact-sur-postgresql-18-timebox-2-3-jours-vali.md`](file:///home/romain/Documents/Projects/ORCIA/docs/implementation-artifacts/spec-3-2s-spike-dbos-transact-sur-postgresql-18-timebox-2-3-jours-vali.md) | Technical specification for the `Story 3.2s` spike | 64 |

### 3.3 Quality Gate Validation & `gitnexus_detect_changes()`
- **Unit coverage (`pytest`)**: **`93.50 %`** overall (`uow.py`: **`100 %`**).
- **Real integration test (`testcontainers` PG18 + Redis 7.4)**: **`1 passed in 13.33s`**.
- **`import-linter` contracts (`AD-19`)**: **`3 kept, 0 broken`** (`148 files, 610 dependencies`).
- **`mypy --strict` & `ruff` typing**: **`0` errors**.
- **`gitnexus_detect_changes({scope: "all", repo: "ORCIA"})`**: `risk_level: "low"`.
