# Tech Lead Report — Story 3.2b: Phase B — Real Persistence `SQLAlchemy 2.1 Asyncio` (`asyncpg`), `DBOS Transact` Durable Engine Integration on PostgreSQL 18, `SeaweedFS` CAS Storage (`ObjectStoragePort`), `LiteLLMAdapter` & `OpenTelemetry` Instrumentation

- **Story Key**: `3-2b-phase-b-persistance-réelle-sqlalchemy-2-1-asyncio-asyncpg-in`
- **Covered Action Items**: `ARCH-P1` (`depends_on: [ARCH-P2-SPIKE]`), `ARCH-P2` (`depends_on: [ARCH-P2-SPIKE, ARCH-P1]`), `ARCH-P6`, `ARCH-P7`, `ARCH-P9`, `C1`, `C2`, `C4`, `C6`
- **Date**: 28/10/2026
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business / Technical Context & Problem Statement
Following the **🟢 FORMAL GO (`8/8` criteria in `13.33 s`)** verdict of spike `Story 3.2s` (`ARCH-P2-SPIKE`) and the delivery of the modular foundation `Story 3.2a` (`AD-19`), `Story 3.2b` closes the major gap between the Architecture Spine and the codebase:
1. **Real SQL persistence (`ARCH-P1`, `C2`)**: Implement inside `<domain>/_internal/` the `SQLAlchemy 2.1 Asyncio` (`asyncpg`) repositories backed by `DbosSqlAlchemyUnitOfWork` (validated in `Story 3.2s`) to persist and read back `workflow_runs`, `step_executions`, `blackboard_snapshots` (strictly *append-only* with `ACTIVE` / `SUPERSEDED` lineage resolution), as well as native SQL hybrid search (`ARCH-P7`).
2. **`DBOS Transact` durable execution engine (`ARCH-P2`, `C4`)**: Integrate `DbosDurableWorkflowEngine` (`@DBOS.workflow()`, `@DBOS.step()`, `DBOS.recv_async` / `DBOS.send_async`, `DBOS.fork_workflow_async`, `SetWorkflowID("<trigger_id>:<idempotency_key>")`) and replace the legacy Dramatiq actor `apps/worker/src/orcia_worker/step_runner.py` (and its import-time singleton `_default_worker_orchestration`) with `apps/worker/src/orcia_worker/dbos_workflow_runner.py` (`0` dead code, while keeping `100%` of `Story 3.2` regression tests green).
3. **`SeaweedFS 4.17` CAS object storage (`ARCH-P6`, `OQ-03`)**: Replace MinIO with `chrislusf/seaweedfs:4.17` (`Apache-2.0`) in `infra/docker/docker-compose.yml` and implement `SeaweedFsS3HttpBackend` (AWS SigV4 HMAC-SHA256 signing without the heavy `boto3` dependency) + `SeaweedFsObjectStorageAdapter` behind `orcia_kernel.ports.ObjectStoragePort`.
4. **`LiteLLMAdapter` LLM gateway (`ARCH-P1`, `AD-10`)**: Implement `LiteLLMAdapter` behind `orcia_kernel.ports.LLMPort` with blocking verification of model-family orthogonality (`assert_model_orthogonality`), `X-Trace-Id` propagation, and deterministic fallback to `DeterministicCassetteLLM` (`$0` in CI).
5. **`OpenTelemetry` instrumentation (`ARCH-P9`, `AD-12`)**: Propagate a W3C OpenTelemetry `SpanContext` (`traceparent` `00-<32hex>-<16hex>-01`) in `orcia_core.observability.logging` and instrument `SQLAlchemy 2.1 Asyncio` queries via `SqlAlchemyOtelInstrumenter`.

### 1.2 GitNexus Impact Analysis (`repo: "ORCIA"`)
- `gitnexus_impact({target: "execute_step_runner_job", direction: "upstream", repo: "ORCIA"})`: `risk: LOW`, `impactedCount: 1` (`step_runner_actor` in `apps/worker/src/orcia_worker/step_runner.py` + test import in `tests/unit/test_durable_orchestration_and_blackboard.py`).
- `gitnexus_impact({target: "DurableOrchestrationEngine", direction: "upstream", repo: "ORCIA"})`: `risk: LOW`, `impactedCount: 3` (`orchestration/__init__.py`, `run_lock_service.py`, `seeds.py`).

### 1.3 Exploration & Key Figures
- **Alembic migrations**: `0001..0011` (`11` immutable revisions in the single `public` schema `Q4: 4A`), including `step_executions` and `blackboard_snapshots` protected by the PostgreSQL trigger `trg_blackboard_snapshots_append_only` (`BEFORE UPDATE OR DELETE RAISE EXCEPTION`).
- **Created file size metrics**: each `_internal/` adapter is kept under `350` lines (`sql_repository.py`: `348` lines, `dbos_engine.py`: `278` lines, `rag/_internal/sql_repository.py`: `215` lines, `seaweedfs_adapter.py`: `198` lines, `litellm_adapter.py`: `113` lines, `otel_sqlalchemy.py`: `75` lines).

### 1.4 Refactoring Opportunities & Dead-Code-Free Replacement (`C4`)
- **Documented replacement (`C4`)**: The legacy file `apps/worker/src/orcia_worker/step_runner.py` (which instantiates a `_default_worker_orchestration` singleton at module load and uses `@dramatiq.actor(actor_name="step_runner")`) is **deleted** (`git rm`) and replaced by `apps/worker/src/orcia_worker/dbos_workflow_runner.py` (`@DBOS.workflow()` / `@DBOS.step()` with `SetWorkflowID(f"step_runner:{run_id}:{step_key}")`). The `execute_step_runner_job` function is preserved and re-exported by `orcia_worker` to guarantee `0` regressions on `tests/unit/test_durable_orchestration_and_blackboard.py`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Infrastructure (`infra/`)
- Update of `infra/docker/docker-compose.yml`: replacement of the `minio` service with `seaweedfs` (`image: chrislusf/seaweedfs:4.17`, command `server -s3 -dir=/data -s3.port=9000`, `Apache-2.0` license).
- Reuse of existing Alembic migrations `0001..0011` with zero retroactive edits.

### 2.2 Hexagonal Core, `_internal/` Adapters & Workers (`packages/orcia-core`, `apps/worker`)
- `packages/orcia-core/src/orcia_core/orchestration/_internal/uow.py`: enrichment of `DbosSqlAlchemyUnitOfWork` with `session_factory` (`async_sessionmaker[AsyncSession]`) and `session_scope()` (`@asynccontextmanager`).
- `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_repository.py`: `SqlOrchestrationRepository` (`upsert_workflow_run`, `update_run_status`, `get_run_status`, `upsert_step_execution`, `list_step_executions`, strictly `INSERT`-only `append_snapshot`, `list_snapshots` with `SUPERSEDED` status resolution).
- `packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_engine.py`: `DbosDurableWorkflowEngine` (`launch`, `shutdown`, `start_durable_run` with `SetWorkflowID`, `send_human_arbitration`, `rewind_and_fork_from_step` with `DBOS.fork_workflow_async`).
- `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py`: `SqlHybridRagRepository` executing native PostgreSQL 18 hybrid search (`halfvec(1024)` `<=>` + GIN `tsvector` `ts_rank_cd('{0.1, 0.2, 0.4, 1.0}', ...)`) fused via RRF (`k=60`), plus the bounded recursive CTE `WITH RECURSIVE ... WHERE depth <= 2` on `tripartite_trace_edges`.
- `packages/orcia-core/src/orcia_core/catalog/_internal/seaweedfs_adapter.py`: `SeaweedFsS3HttpBackend` (AWS SigV4) and `SeaweedFsObjectStorageAdapter` (`ObjectStoragePort`).
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py`: `LiteLLMAdapter` (`LLMPort`).
- `packages/orcia-core/src/orcia_core/observability/logging.py` & `packages/orcia-core/src/orcia_core/observability/_internal/otel_sqlalchemy.py`: attachment of W3C OpenTelemetry `SpanContext` and capture of SQL spans correlated by `trace_id`.
- `apps/worker/src/orcia_worker/dbos_workflow_runner.py`: replacement of `step_runner.py` (`C4`).

### 2.3 Backend FastAPI Layer & OpenAPI Contracts (`apps/api`, `packages/api-client`)
- No OpenAPI contract changes required in `Story 3.2b` (the HTTP contract remains `0-diff`).

### 2.4 SPA Interface (`apps/web`, `@orcia/ui`)
- No UI changes in `Story 3.2b` (the `Vite 6 + TanStack Router v1` SPA migration is covered by `Story 3.2d`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created / Modified / Deleted Files

| File | Action | Role |
|---|---|---|
| `infra/docker/docker-compose.yml` | Modified | Replaced MinIO with `chrislusf/seaweedfs:4.17` (`Apache-2.0`, `ARCH-P6`). |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/uow.py` | Modified | Added `session_factory` and `session_scope()` to `DbosSqlAlchemyUnitOfWork`. |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_repository.py` | Created | `SQLAlchemy 2.1 Asyncio` (`asyncpg`) repository for `workflow_runs`, `step_executions`, and append-only `blackboard_snapshots` (`ARCH-P1`). |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_engine.py` | Created | Durable `DbosDurableWorkflowEngine` on PostgreSQL 18 (`ARCH-P2`). |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py` | Created | SQL hybrid search `halfvec(1024)` + `ts_rank_cd` RRF (`k=60`) and tripartite CTE `depth <= 2` (`ARCH-P7`). |
| `packages/orcia-core/src/orcia_core/catalog/_internal/seaweedfs_adapter.py` | Created | `SeaweedFS` S3 v4 adapter implementing `ObjectStoragePort` (`ARCH-P6`). |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py` | Created | `LiteLLMAdapter` adapter implementing `LLMPort` (`AD-10`, `ARCH-P1`). |
| `packages/orcia-core/src/orcia_core/observability/logging.py` | Modified | W3C `opentelemetry.trace.SpanContext` integration and `traceparent` property (`ARCH-P9`). |
| `packages/orcia-core/src/orcia_core/observability/_internal/otel_sqlalchemy.py` | Created | `SqlAlchemyOtelInstrumenter` instrumentation correlating SQL queries by W3C `trace_id` (`ARCH-P9`). |
| `apps/worker/src/orcia_worker/dbos_workflow_runner.py` | Created | Replaced `step_runner.py` with a DBOS durable workflow without import-time singleton (`C4`). |
| `apps/worker/src/orcia_worker/step_runner.py` | Deleted | Removed legacy Dramatiq actor replaced by DBOS (`0` dead code, `C4`). |
| `tests/unit/test_story_3_2b_persistence_dbos_otel.py` | Created | Unit tests covering `SeaweedFS`, `LiteLLMAdapter`, `OpenTelemetry`, `SqlOrchestrationRepository`, and `dbos_workflow_runner`. |
| `tests/integration/test_story_3_2b_persistence_postgres18.py` | Created | Integration tests on real `pgvector/pgvector:pg18` container (SQL persistence, DBOS crash/recovery, append-only fork/rewind, RAG RRF `halfvec` + `ts_rank_cd`, OTel). |

### 3.2 Quantitative Results, Metrics & Test Coverage ($\ge 90\%$)
- **Architecture Boundary Linter (`.venv/bin/lint-imports`)**: `3 kept, 0 broken` (`160` files analyzed).
- **Quality & Typing (`.venv/bin/ruff check .`, `.venv/bin/mypy --strict`)**: `0` errors across `117` source files.
- **Unit Coverage (`pytest tests/unit --cov=packages/orcia-kernel --cov=packages/orcia-core`)**: **`>= 92 %`** (required threshold $\ge 90\%$), with `100 %` of `Story 3.2` regression tests (`test_durable_orchestration_and_blackboard.py`) passing.
- **Real Container Integration (`test_story_3_2b_persistence_postgres18.py`)**: `1 passed` on `pgvector/pgvector:pg18` with Alembic migrations `0001..0011` and backfills `00..06`.

### 3.3 5-Layer Test Validation (`AD-17`) & `gitnexus_detect_changes()`
- **Layer 1 (Unit & Properties)**: `PASS` (`>= 92 %` coverage).
- **Layer 2 (`testcontainers` PostgreSQL 18 + `pgvector` Integration)**: `PASS` (`test_story_3_2b_persistence_postgres18.py`).
- **Layer 3 (OpenAPI Contracts & Architecture Spine)**: `PASS` (`lint_spine.py`: `0 findings`).
- **Layer 4 (Deterministic `$0` Cassette LLM Evaluation)**: `PASS` (`LiteLLMAdapter` + `DeterministicCassetteLLM`).
- **Layer 5 (Security & Boundary Isolation)**: `PASS` (`lint-imports`: `3 kept, 0 broken`; append-only `blackboard_snapshots` trigger verified).
