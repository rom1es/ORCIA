# Technical Specification — Story 3.2b: Phase B — Real `SQLAlchemy 2.1 Asyncio` (`asyncpg`) Persistence, `DBOS Transact` Durable Engine Integration on PostgreSQL 18, `SeaweedFS` CAS Storage (`ObjectStoragePort`), `LiteLLMAdapter` & `OpenTelemetry` Instrumentation

- **Story Key**: `3-2b-phase-b-persistance-réelle-sqlalchemy-2-1-asyncio-asyncpg-in`
- **Resolved Action Items**: `ARCH-P1`, `ARCH-P2`, `ARCH-P6`, `ARCH-P7`, `ARCH-P9` (`C1`, `C2`, `C4`, `C6`)
- **Epic**: Epic 3 — Durable Orchestration, Append-Only Blackboard, Assistant Agent & Human Governance
- **Architecture Decisions**: `AD-2`, `AD-5`, `AD-8`, `AD-10`, `AD-12`, `AD-13`, `AD-17`, `AD-18`, `AD-19`, `OQ-01`, `OQ-03`
- **Status**: `in-progress`

---

## 1. Objective & Scope

Following the **🟢 FORMAL GO (`8/8` criteria)** verdict of the `Story 3.2s` spike (`ARCH-P2-SPIKE`) and the completion of the `Story 3.2a` modular foundation (`AD-19`), `Story 3.2b` wires ORCIA's real infrastructure adapters:
1. **`ARCH-P1` (`SQLAlchemy 2.1 Asyncio` + `asyncpg` & `LiteLLMAdapter`)**: Asynchronous SQL repositories encapsulated in `<domain>/_internal/sql_repository.py` on the single PostgreSQL 18 `public` schema (Alembic migrations `0001..0011`), driven by `DbosSqlAlchemyUnitOfWork`, and `LiteLLMAdapter` implementing `orcia_kernel.ports.LLMPort` alongside `DeterministicCassetteLLM`.
2. **`ARCH-P2` & `C4` (`DBOS Transact` on PostgreSQL 18 & Dead Code Removal)**: Integration of `DbosDurableWorkflowEngine` (`orchestration/_internal/dbos_engine.py`) and replacement of `apps/worker/src/orcia_worker/step_runner.py` with `apps/worker/src/orcia_worker/dbos_workflow_runner.py` while keeping `tests/unit/test_durable_orchestration_and_blackboard.py` 100% green.
3. **`ARCH-P6` (`SeaweedFS 4.17` Apache-2.0)**: Replacement of MinIO with `chrislusf/seaweedfs:4.17` in `infra/docker/docker-compose.yml` and implementation of `SeaweedFsCasObjectStore` (`catalog/_internal/seaweedfs_adapter.py`) behind `ObjectStoragePort` (`cas/<sha256>`).
4. **`ARCH-P7` (Hybrid SQL Search `halfvec(1024)` + `tsvector` GIN `ts_rank_cd` RRF & Tripartite CTE `depth <= 2`)**: Real SQL execution in `rag/_internal/sql_repository.py`.
5. **`ARCH-P9` (`OpenTelemetry` W3C `trace_id`)**: Propagation of OpenTelemetry `SpanContext` (`traceparent` W3C `00-<trace_id>-<span_id>-01`) across `observability/logging.py`, FastAPI, SQLAlchemy (`observability/_internal/otel_sqlalchemy.py`), and RFC 9457 envelopes.
