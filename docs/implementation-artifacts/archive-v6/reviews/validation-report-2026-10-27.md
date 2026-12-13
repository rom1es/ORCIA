# Architecture Validation Report — ORCIA (`ARCHITECTURE-SPINE.md` vs Actual Codebase)

- **Audit date**: `2026-10-27`
- **Author**: Winston (BMAD System Architect — `/bmad-architecture` `validate` & `update` modes)
- **Workspace**: `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/`
- **Audited scope**: `ARCHITECTURE-SPINE.md`, `architecture.md`, `pyproject.toml`, `apps/web/package.json`, `packages/*`, `apps/*`, `infra/migrations/versions/0001..0011` (`85` Python files, `11` Alembic revisions).

---

## 1. Executive Summary & Gate Verdict

> **Validation Verdict (`Reviewer Gate`): 🔴 CRITICAL IMPLEMENTATION GAP (`In-Memory Simulacrum Drift`) & 🟠 STACK DRIFT (`MinIO`, `Sandbox`, `Durable Engine`, `Versions`)**
> While the business domain (`packages/orcia-core`), Pydantic v2 schemas (`OpenAPI 3.1`), UI isolation (`@orcia/ui`), and the `11` Alembic SQL migrations (`0001..0011`) are clean and tested at `96.05%`, **the real infrastructure adapter layer (`SQLAlchemy`, `asyncpg`, `LiteLLM`, `Docling`, `Wasmtime`, `OpenTelemetry`) is absent from `packages/` and `apps/`**. The application currently runs on **37 in-memory stores** instantiated as singletons at module load time, whereas only the `tests/integration/test_real_containers.py` suite and `infra/scripts/maintenance/00..07_*.py` scripts actually talk to PostgreSQL 18, Redis 7, and object storage.

---

## 2. Verified Findings on the Codebase (Ordered by Severity)

| ID | Severity | Verified Finding in the Repository | Factual Evidence in the Code (`HEAD`) | Affected AD |
| :--- | :--- | :--- | :--- | :--- |
| **G-1** | 🔴 **CRITICAL** | **Complete absence of real infrastructure adapters in `packages/` and `apps/`** | AST/regex scan across the `85` `.py` files in `packages/` and `apps/`: **`0` imports** of `sqlalchemy`, `asyncpg`, `litellm`, `docling`, `wasmtime`, or `opentelemetry`. `packages/orcia-core/src/orcia_core/ports/llm_port.py` defines only the `LLMPort` `Protocol`, implemented solely by `DeterministicCassetteLLM`. | `AD-1`, `AD-2`, `AD-8`, `AD-9`, `AD-10`, `AD-12` |
| **G-2** | 🔴 **CRITICAL** | **100% in-memory storage and singletons created at import time (`Import-Time State`)** | **37 in-memory structures** (`InMemoryCasStore`, Python dicts in `AppendOnlyBlackboardStore`, `FederatedCatalogService`, `OntologyHierarchyResolver`, etc.). FastAPI routers instantiate their services at module load time (e.g., `apps/api/src/orcia_api/routers/orchestration.py:L39` `_DEFAULT_ORCHESTRATION_SERVICE = build_default_orchestration_setup_service()`), losing all state on Uvicorn/Dramatiq worker restart. | `AD-2`, `AD-4`, `AD-5`, `AD-7`, `AD-14` |
| **G-3** | 🔴 **CRITICAL** | **Alembic SQL schema disconnected from the application (`ORM / Repository Gap`)** | The **11 Alembic migrations** (`infra/migrations/versions/0001_story_1_1` through `0011_story_3_2`, covering 17 tables and append-only triggers) run in `test_real_containers.py` and scripts `00..07`, but the `packages/orcia-core/src/orcia_core/db/` directory announced in the Spine (L353) does not exist. | `AD-2`, `AD-7`, `AD-12`, `AD-17` |
| **G-4** | 🔴 **CRITICAL** | **Fragile manual reimplementation of the durable orchestration engine on top of Dramatiq** | Dramatiq (`apps/worker`) is a simple `At-Least-Once` queue without multi-week durable wait primitives (`WAITING_FOR_HUMAN_ARBITRATION`, `WAITING_FOR_PERMISSION`), distributed timers/cron, transactional `fork/replay`, or native `SUB_WORKFLOW <= 3` handling. Everything is coded manually in `orchestration/engine.py`. | `AD-2`, `AD-13`, `AD-18` |
| **G-5** | 🟠 **MAJOR** | **Monolithic Python packaging (`setuptools`) and un-tooled hexagonal rule** | The Spine announces a `uv` workspace, but the root uses a single `pyproject.toml` (`setuptools.build_meta`) bundling `orcia-core`, `orcia_api`, and `orcia_worker`. No tool (`import-linter` or `tach`) blocks accidental imports of `fastapi`/`sqlalchemy`/`litellm` in `domain/` and `ports/` in CI. | `AD-1`, `AD-17` |
| **G-6** | 🟠 **MAJOR** | **MinIO obsolescence and licensing risk (`AGPLv3` + archived community repository)** | In 2025, MinIO removed the admin UI from its community edition and stopped publishing official Docker images; in 2026, the `minio/minio` repository was archived in favor of the commercial AIStor offering, while still exposing the project to `AGPL-3.0` licensing risk. | `AD-5`, `Stack` |
| **G-7** | 🟠 **MAJOR** | **Operational unrealism of the dual Sandbox (`Wasmtime + bubblewrap < 5s`)** | `AD-9` mixes lightweight deterministic validators and linter/unit-test execution (`UJ-12`) under a single `5000ms` / `256MB` cap with `bubblewrap --unshare-net`. However: (1) `user namespaces` (`--unshare-net`) is frequently disabled on enterprise Kubernetes nodes, and (2) `pytest`/`ruff`/`tsc` do not run inside pure Wasmtime and require `30–60s` and `1 GB` of RAM. | `AD-9`, `AD-18` |
| **G-8** | 🟠 **MAJOR** | **Missing OpenTelemetry instrumentation** | No OpenTelemetry SDK (`opentelemetry-api`, `opentelemetry-sdk`, `opentelemetry-instrumentation-fastapi`) is installed: the `trace_id` in `main.py` and `logging.py` is merely a generated ID or read from the `X-Trace-Id` HTTP header, with no W3C TraceContext (`traceparent`) propagation to workers or PostgreSQL. | `AD-12`, `Conventions` |
| **G-9** | 🟡 **MODERATE** | **Version drift (`pyproject.toml`, `package.json`, `.venv`, `node_modules`) vs Spine** | - **Frontend (`apps/web/package.json`)**: `next: ^15.2.0` (installed `15.5.28` vs Spine `16.4.0`), `vitest: ^3.0.0` (installed `3.2.7` vs Spine `5.0.5`), `typescript: ^5.8.2` (installed `5.9.3`).<br>- **Missing frontend libs**: `@tanstack/react-query`, `tailwindcss`, `@xyflow/react`, `openapi-fetch` are absent from `apps/web/package.json`.<br>- **Backend (`pyproject.toml`)**: low bounds (`fastapi>=0.115.0`, `pydantic>=2.9.0`, `dramatiq>=1.17.0`, `sqlalchemy>=2.0.35`, `alembic>=1.14.0`, `pytest>=8.3.0`) misaligned with the Spine and `.venv`. | `AD-1`, `AD-15`, `Stack` |

---

## 3. Technical Assessment of the 9 Recommendations (`P1` to `P9`)

### P1 — Persistent End-to-End Walking Skeleton (`Story 3.1a`)
- **Decision**: Immediately insert a **`Story 3.1a` (Persistent End-to-End Hexagonal Walking Skeleton: SQLAlchemy 2.1 Async Adapters, `Depends`/`lifespan` Injection, LiteLLM Adapter & OpenTelemetry Instrumentation)** before continuing downstream stories.
- **Contents**:
  1. Create `packages/orcia-core/src/orcia_core/db/` (`engine.py`, `session.py`, `repositories/`) mapping Alembic tables `0001..0011` to SQLAlchemy 2.1 `AsyncSession` (`asyncpg`).
  2. Replace all import-time singletons (`_DEFAULT_*_SERVICE`) in `apps/api` with an `AsyncExitStack` lifecycle manager (FastAPI `lifespan`) and `Depends(get_orchestration_service)` injection providers wired to PostgreSQL 18 and Redis 7.
  3. Implement `LiteLLMAdapter(LLMPort)` alongside `DeterministicCassetteLLM(LLMPort)` (selected via the `ORCIA_LLM_PROVIDER=cassette|litellm` setting).
  4. Test in `tests/integration/test_real_containers.py` a **complete persistence and restart-survival scenario**: create a `WorkflowRun` via HTTP $\rightarrow$ stop/recreate the FastAPI application and clear all Python memory $\rightarrow$ resume the `WorkflowRun` from PostgreSQL 18 at the exact step where it stopped.

### P2 — Comparative Evaluation of Durable Execution Engines (`DBOS` vs `Temporal` vs `Hatchet` vs `In-House`)

| Evaluation Criterion | In-House Engine + Dramatiq (Current) | **DBOS Transact (`dbos` Python)** ⭐ **Recommended** | Temporal (`temporalio` Python SDK) | Hatchet (`hatchet-sdk`) |
| :--- | :--- | :--- | :--- | :--- |
| **1. Coverage of `AD-2`, `AD-13`, `AD-18`** | ❌ Partial: no durable `sleep`, no multi-week `recv`, no native cron, no transactional `SUB_WORKFLOW`. | ✅ **Complete**: `@DBOS.workflow()`, `@DBOS.step()`, `DBOS.recv(topic, timeout)` (multi-week pauses), `@DBOS.scheduled(cron)`, `SetWorkflowID` (idempotency), native sub-workflow calls. | ✅ **Complete**: Workflows, Activities, Signals (`wait_condition`), Schedules, Child Workflows. | ✅ **Good**: DAGs, Events, Cron, Child Workflows, Concurrency limits. |
| **2. Append-Only Blackboard Compatibility (`AD-2`)** | ⚠️ Manual (not transactional with the Redis queue). | ✅ **Native & Transactional**: DBOS stores its checkpoints in the `dbos` schema of the **same PostgreSQL 18**; each `@DBOS.step` writes to `step_executions` and atomically inserts into `blackboard_snapshots`. | ⚠️ Dual source of truth (Temporal's internal Event History vs `blackboard_snapshots` table). | ⚠️ Dual source of truth (Hatchet Engine internal database vs `blackboard_snapshots`). |
| **3. Restart / Replay from Step $N$ (`FR-16`)** | ⚠️ Hand-coded. | ✅ **Native via `DBOS.fork_workflow(wf_id, start_step=N)`**: creates a new forked run reusing outputs from steps $1 \dots N-1$ without re-executing them, 100% aligned with `ACTIVE`/`SUPERSEDED`. | ✅ `ResetWorkflowExecution` (complex to correlate with Blackboard UUIDv7s). | ⚠️ Step-level replay supported, but less granular on the branch tree. |
| **4. Pinned Versions (`run-lock.json`, `AD-5`)** | ✅ Handled in `orcia-core`. | ✅ Pinning `run_lock_sha256` as an input to `@DBOS.workflow` + native DBOS application versioning. | ✅ Versioning via `patched` / Worker Build IDs (verbose). | ✅ Supported via input metadata. |
| **5. Operational & Infra Cost** | Low (Redis), but high code debt. | ✅ **Minimal (0 extra daemons)**: *in-process* Python library using only the existing PostgreSQL 18. | 🔴 **High**: Temporal Server cluster + UI + dedicated Cassandra/Postgres schema. | 🟠 **Medium**: Hatchet Engine server (Go) deployment + RabbitMQ/Postgres. |
| **6. License** | LGPLv3 (Dramatiq) | ✅ **MIT** (`dbos-transact-py`) | ✅ **MIT** (SDK & Server) | ✅ **MIT** (Core) |
| **7. Testability (`testcontainers`, `AD-17`)** | ✅ Redis + PG18 | ✅ **Immediate (`0` added containers)**: runs on the existing `pgvector/pgvector:pg18` container in `< 1s`. | 🔴 Heavy in CI (requires `TemporalEnvironment.start_time_skipping()` or Temporal Server container). | 🟠 Requires the Hatchet Engine container. |

- **Decision recorded in `AD-2`, `AD-13`, and `AD-18`**: Select **DBOS Transact (`dbos` on PostgreSQL 18)** as the transactional durable execution engine for workflows, long human pauses (`DBOS.recv`), *Replay* (`DBOS.fork_workflow`), idempotent triggers (`SetWorkflowID`), and `SUB_WORKFLOW`, while retaining `DBOS.Queue` / dedicated workers for CPU-heavy tasks (`Docling`). Submitted as **Open Question `OQ-A1`** (with a recommendation to run `/bmad-deep-recon` in `technical` + `select` mode if a comparative load benchmark between DBOS and Temporal is desired).

### P3 & P4 — Version Realignment, Multi-Package `uv` Workspace & Hexagonal Guardrail (`import-linter`)
- **Decision recorded in `AD-1` and `Stack`**:
  1. Structure the Python repository as a **`uv` workspace** (root `pyproject.toml` with `[tool.uv.workspace] members = ["packages/orcia-core", "apps/api", "apps/worker"]` and a version-controlled `uv.lock` file).
  2. Add **`import-linter`** (`lint-imports`) in CI with two blocking contracts:
     - `Contract 1 (Pure Domain & Ports)`: `orcia_core.domain` and `orcia_core.ports` are strictly forbidden from importing `fastapi`, `sqlalchemy`, `asyncpg`, `dbos`, `dramatiq`, `redis`, `litellm`, `docling`, `boto3`.
     - `Contract 2 (Layered Architecture)`: `orcia_core` is forbidden from importing `orcia_api` or `orcia_worker`.
  3. Realign the `Stack` table in `ARCHITECTURE-SPINE.md` and `pyproject.toml` / `package.json` with the verified project versions.

### P5 — Two-Tier Budget Sandbox (`AD-9`)
- **Decision recorded in `AD-9`**: Replace the monolithic sandbox (`< 5s`, `bubblewrap`) with a **2-Tier Bimodal Sandbox** compatible with Kubernetes without `CAP_SYS_ADMIN` / `userns` privileges:
  - **Tier 1 — Deterministic Validators & Static Rules (`Wasmtime`, budget `< 5s`, `256 MB` RAM, `0` network, `0` host FS)**: JSON Schema validation, Workflow-as-Code YAML, mandatory Markdown sections, ontology axioms.
  - **Tier 2 — Linters, Compilers & `UJ-12` Auto-Remediation Tests (`Isolated Rootless Container gVisor runsc / Podman --network=none`, budget `< 60s`, `1024 MB` RAM, `/tmp` `256 MB`)**: hermetic execution of `pytest`, `ruff`, `mypy`, `tsc` on a read-only snapshot mounted from CAS, without requiring `user namespaces` on the Kubernetes host node.

### P6 — CAS Object Storage: Migration Away from MinIO to S3 `ObjectStoragePort` + SeaweedFS (`AD-5`)
- **Decision recorded in `AD-5` and `Stack`**: Given the 2026 archiving of the `minio/minio` community repository, the 2025 removal of its admin console, and its `AGPL-3.0` license, CAS (`cas/<sha256>`) is abstracted behind `ObjectStoragePort` (standard S3 v4 protocol via `boto3` / `aiobotocore`) and uses **SeaweedFS (`Apache-2.0`, `-s3` mode)** for local development (`docker-compose.yml`) and integration tests (`testcontainers`), and any managed S3 service (AWS S3, Scaleway Object Storage, Ceph RGW) in production.

### P7 — Lexical BM25 Search: Explicit Choice of PostgreSQL 18 `tsvector` + `GIN` + `RRF` (`AD-8`)
- **Decision recorded in `AD-8` and `Deferred`**: Explicit and deliberate choice of **native PostgreSQL 18 (`setweight` A/B/C/D weighted `tsvector` + `GIN` index + `ts_rank_cd`) fused via RRF (`k=60`) with `pgvector` `halfvec(1024)` HNSW**. This choice avoids the `AGPL-3.0` license and physical read-replica restrictions of **ParadeDB `pg_search`**, as well as maintaining a custom PostgreSQL image. Acknowledged limitation: `ts_rank_cd` does not compute global corpus IDF; this limitation is offset by high weighting (`A`) on exact identifiers (Jira keys, AST symbols, `orcia://` URIs) and RRF fusion with `halfvec(1024)`. Adopting `ParadeDB pg_search` is recorded in `Deferred` with an explicit trigger threshold (`> 5,000,000` chunks and measured degradation of lexical Recall@10).

### P8 — Role of Next.js (`AD-1`) & Frontend Libraries
- **Decision recorded in `AD-1`**: Next.js (`apps/web`) is strictly confined to a **reactive client UI role (UI/SPA on App Router, with no business BFF, no mutating Server Actions, and no direct DB access)**. All business reads/mutations flow through `@orcia/api-client` (`openapi-fetch`) and the FastAPI (`apps/api`) `/api/v1/events/stream` SSE stream. Actual installation of `@tanstack/react-query`, `@xyflow/react`, `tailwindcss` v4, and `openapi-fetch` in `apps/web/package.json` is scheduled for **`Story 3.2a` / `Story 3.3`**.

### P9 — End-to-End OpenTelemetry Observability (`AD-12` & `Story 3.1a`)
- **Decision recorded in `AD-12` and `Stack`**: Mandatory integration of **OpenTelemetry Python (`opentelemetry-api`, `opentelemetry-sdk`, `opentelemetry-instrumentation-fastapi`, `opentelemetry-instrumentation-sqlalchemy`)** starting in `Story 3.1a`, propagating W3C `traceparent` context (`trace_id`, `span_id`) from FastAPI to DBOS/Workers, Structlog, and `RFC 9457` error envelopes.
