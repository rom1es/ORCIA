# Technical Specification — Story 3.2s: DBOS Transact Spike on PostgreSQL 18 (2–3 Day Timebox, Validation of Pause/Resume, Fork, Schedule, Idempotency & SQLAlchemy Unit of Work)

- **Story Key**: `3-2s-spike-dbos-transact-sur-postgresql-18-timebox-2-3-jours-vali`
- **Action Item**: `ARCH-P2-SPIKE` (`P0`, `depends_on: []`, gates `ARCH-P1` and `ARCH-P2`)
- **Epic**: Epic 3 — Durable Orchestration, Append-Only Blackboard, Assistant Agent & Human Governance
- **Architecture Decisions**: `AD-2`, `AD-13`, `AD-17`, `AD-18`, `AD-19`, `OQ-01`, `C1`, `C2`
- **Status**: `in-progress`

---

## 1. Spike Objective (`C1`, `C2`)

Formally validate, through a reproducible automated test suite on PostgreSQL 18 (`pgvector/pgvector:pg18`) and Redis 7.4 via `testcontainers-python`, the **8 Go/No-Go exit criteria** for `DBOS Transact` and establish the exact **`SQLAlchemy 2.1 Asyncio` (`asyncpg`) Unit of Work** pattern prior to writing domain repositories (`ARCH-P1`) and integrating the full engine (`ARCH-P2`) in `Story 3.2b`.

---

## 2. The 8 Go/No-Go Exit Criteria

| # | Criterion | Evaluated DBOS Mechanism | Go/No-Go Acceptance Threshold |
|---|---|---|---|
| **1** | **Durable pause & crash recovery (`SIGKILL`)** | `DBOS.recv_async` / `DBOS.send_async` + `DBOS._recover_pending_workflows()` | A workflow awaiting human arbitration (`WAITING_FOR_HUMAN_ARBITRATION`) survives abrupt termination + DBOS instance restart and resumes at the exact paused step upon receiving the `DBOS.send_async` signal. |
| **2** | **Targeted restart (*Rewind / Replay*) from step $N$** | `DBOS.fork_workflow_async(workflow_id, start_step=N)` | A 3-step workflow restarted with `start_step=2` does **not** re-execute step 1 (`compteur_step_1 == 1`) and re-executes only steps $\ge 2$ under a new `workflow_id`. |
| **3** | **Declarative periodic scheduling (Cron)** | `DBOS.apply_schedules([ScheduleInput(...)])` & `DBOS.trigger_schedule(...)` | Declarative registration of a cron schedule in `dbos.workflow_schedules`, inspection via `DBOS.list_schedules()`, and actual triggering of the target workflow. |
| **4** | **Strict transactional deduplication (`0` duplicates)** | `with SetWorkflowID("<trigger_id>:<idempotency_key>"):` | $K$ concurrent or repeated calls with the same `SetWorkflowID` key execute the side effect **only once** (`side_effect_count == 1`) and return the same result. |
| **5** | **Coexistence with the append-only Blackboard** | SQL transaction on `public.blackboard_snapshots` + trigger `BEFORE UPDATE OR DELETE RAISE EXCEPTION` | Inserting immutable snapshots inside a DBOS transaction succeeds; any `UPDATE` or `DELETE` attempt raises `ERR_BLACKBOARD_APPEND_ONLY_VIOLATION` and atomically rolls back the transaction; *fork* inserts a new branch without mutating history. |
| **6** | **Coexistence with `Dramatiq 2.1.0`** | Calling a `@dramatiq.actor` from a `@DBOS.step()` step | No `asyncio` event loop or connection pool conflict between the DBOS executor and the Dramatiq broker (Redis / Stub). |
| **7** | **`SQLAlchemy 2.1 Asyncio` (`asyncpg`) Unit of Work integration** | `dbos.AsyncSQLAlchemyDatasource` (`run_tx_step_async` / `@ds.transaction` + `ds.sql_session`) | The same repository/UoW method works seamlessly **inside** a `@DBOS.workflow()` (checkpoint `dbos.transaction_completion` committed in the same PostgreSQL transaction as `public.*` domain tables) and **outside** a workflow (direct FastAPI HTTP request), with full atomic rollback on exception. |
| **8** | **Deterministic testability under `pytest` + `testcontainers-python`** | Initialization / cleanup of the `dbos` schema on an ephemeral PG18 container | Total execution time of the 8-criterion integration suite $< 30\text{ s}$, 100% deterministic with no thread leaks on shutdown (`DBOS.destroy()`). |

---

## 3. Target Prototype Architecture (`packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_spike.py`)

- **Architectural Isolation (`AD-19`)**: All code depending on the `dbos` SDK, `sqlalchemy`, and `dramatiq` is strictly encapsulated in `packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_spike.py`. No `dbos` or `sqlalchemy` import leaks into `orcia_kernel` or into public models/ports of `orcia_core`.
- **Unit of Work Pattern Selected for `ARCH-P1` (`DbosSqlAlchemyUnitOfWork`)**:
  - Uses `AsyncSQLAlchemyDatasource.create(database_url=async_database_url, schema=dbos_schema, run_migrations=True)` on `postgresql+asyncpg://`.
  - Exposes `session: AsyncSession` (delegated to `datasource.sql_session`) and `run_transaction(func, *args, name=None, isolation_level="READ COMMITTED", **kwargs)` (delegated to `datasource.run_tx_step_async`).
