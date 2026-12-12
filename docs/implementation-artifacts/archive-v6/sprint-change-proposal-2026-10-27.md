# Sprint Change Proposal (Correct Course)

- **Project**: ORCIA (*Orchestration of Processes, Context, and Intelligent Agents*)
- **Date**: 2026-10-27
- **Authors**: Winston (System Architect) & John (Product Manager) — `bmad-correct-course` Workflow
- **Scope**: Integration of the stack review (`stack-review-2026-10-27.md` — `E1..E8`, `P1..P9`), the modularity analysis (`modularity-analysis-2026-10-27.md` — `M1..M11`, Phases `A..F`), the Frontend Deep Recon (`OQ-02`), the user decisions (`OQ-01..03`, `Q1..Q5`), and **Amendment A1 (`C1..C8`)** into the ORCIA execution plan
- **Status**: **VALIDATED & APPLIED (including Amendment A1 of 27/10/2026 and Amendment A2 of 28/10/2026 — Verified in Step 5: COMPLIANT)**

---

## 1. Problem Summary & Trigger (`Checklist §1`)

After delivering **16 out of 31 stories** (Epics 1 and 2 complete: `1.1..1.5`, `2.1..2.4`; start of Epic 3: `3.1` and `3.2` marked `done`), an in-depth review of the actual code against `ARCHITECTURE-SPINE.md` and a modularity analysis assisted by **GitNexus (`repo: "ORCIA"`)** highlighted two families of structural gaps that must be resolved **before** continuing implementation starting from `Story 3.3`:

### 1.1 Gaps Between the Spine and the Code (`E1..E8` — `stack-review-2026-10-27.md`)
1. **`E1` — No real infrastructure adapter wired**: no active import of `sqlalchemy`, `asyncpg`, `litellm`, `docling`, `wasmtime`, or `opentelemetry` in `packages/` and `apps/`.
2. **`E2` — 100% in-memory persistence & import-time singletons**: **39 `InMemory*` stores / dictionaries** in `packages/orcia-core/src/orcia_core/` and **3 singletons instantiated at module load time** in `apps/api/src/orcia_api/routers/auth.py:L25` (`_DEFAULT_AUTH_SERVICE`), `catalog.py:L27` (`_DEFAULT_CATALOG_SERVICE`), and `orchestration.py:L39` (`_DEFAULT_ORCHESTRATION_SERVICE`). Any process restart wipes state.
3. **`E3` — SQL schema disconnected from the domain**: the 11 Alembic migrations (`infra/migrations/versions/0001..0011`, 17 SQL tables) exist, but no SQLAlchemy Asyncio repository layer consumes them.
4. **`E4` — Version and Python packaging drift**: a single root setuptools `pyproject.toml` instead of a multi-package `uv` workspace, loose minimum versions, and no `import-linter` in CI to enforce the hexagonal boundary.
5. **`E5` — Missing frontend dependencies & Next.js App Router mismatch**: `apps/web/package.json` uses Next.js `^15.2.0` in `100% "use client"` mode without `@tanstack/react-query`, `tailwindcss`, `@xyflow/react`, or `openapi-fetch`. The Deep Recon (`OQ-02`) demonstrated the superiority of **`Vite 6 + TanStack Router v1` (pure SPA, weighted score `4.70 / 5` vs `2.65 / 5` for Client-First Next.js)**.
6. **`E6` — Homegrown durable execution engine on Dramatiq**: manually reimplementing multi-week waits, timers/cron, webhook idempotency, sub-workflows (`<= 3`), and Replay from Step $N$ on Dramatiq is fragile. Decision `OQ-01`: adoption of **`DBOS Transact` (`dbos 2.14.0`, MIT)** on PostgreSQL 18 (while keeping Dramatiq for heavy asynchronous indexing offloading).
7. **`E7` — Archived MinIO object storage (`AGPL-3.0`) & BM25 search**: replacement of MinIO with **`SeaweedFS` (`Apache-2.0`)** behind `ObjectStoragePort` (`OQ-03`, `P6`) and confirmation of PostgreSQL 18 `tsvector` + GIN + weighted `ts_rank_cd` + RRF (`k=60`) without any AGPL extension (`P7`).
8. **`E8` — Lack of real OpenTelemetry instrumentation**: `trace_id` values are generated locally via `uuid4` instead of propagating the W3C OpenTelemetry context across FastAPI, SQLAlchemy, and the workers (`P9`).

### 1.2 Coupling Diagnosis & GitNexus Impact Analysis (`M1..M11` — `modularity-analysis-2026-10-27.md`)
The GitNexus analysis (`gitnexus_context` + `gitnexus_impact({direction: "upstream"})` on `repo: "ORCIA"`) executed in Step 1 revealed:
- **🔴 `CRITICAL` risk on `OrciaDomainError`** (`packages/orcia-core/src/orcia_core/domain/exceptions.py`, `377` lines): **59 direct dependent symbols (`d=1`)** across all domains (`auth`, `catalog`, `permissions`, `bootstrap`, `ontology`, `rag`, `orchestration`, `blackboard`) and the FastAPI routers. Every new domain modifies this central file.
- **🟠 `HIGH` risk on `packages/orcia-core/src/orcia_core/domain/exceptions.py`**: **35 direct dependent files**.
- **3 dependency cycles between business domains** in `packages/orcia-core/src/orcia_core/`:
  1. `blackboard` $\leftrightarrow$ `orchestration`: `blackboard/models.py:L15` imports `StepExecutionState` from `orchestration/models.py`, while `orchestration/engine.py:L17-26` imports `BlackboardSnapshotService` and `StepExecutionDraftStore` from `blackboard/`.
  2. `catalog` $\leftrightarrow$ `bootstrap`: `catalog/service.py:L14` imports `SYSTEM_BOOTSTRAP_WORKFLOW_MANIFESTS` from `bootstrap/workflows.py`, while `bootstrap/workflows.py:L21` imports `FederatedCatalogService` from `catalog/service.py`.
  3. `permissions` $\leftrightarrow$ `bootstrap`: `permissions/broker.py:L14` imports `INIT_USER_WORKFLOW_URI` from `bootstrap/workflows.py`, while `bootstrap/workflows.py:L29` imports `PermissionBrokerService` from `permissions/broker.py`.
- **HTTP schema coupling inside the business core**: `packages/orcia-core/src/orcia_core/schemas/` contains **10 files (`2,060` lines)** of HTTP/OpenAPI DTOs imported by `apps/api`, coupling the domain to the REST contract.
- **Orchestration engine centralizing side effects**: `orchestration/engine.py` (`447` lines) will have to, in Epics 4 to 7, notify FinOps accounting, auditing, ontological extraction, SSE notifications, and triggers without becoming a "God Object".

### 1.3 Summary of Locked User Decisions (`OQ-01..03` & `Q1..Q5`)
| Ref. | Topic | Locked User Decision |
|---|---|---|
| **`OQ-01`** | Durable execution engine (`AD-2`, `AD-13`, `AD-18`) | **`DBOS Transact` (`dbos 2.14.0`, MIT)** on PostgreSQL 18 + Dramatiq retained for heavy offloading |
| **`OQ-02`** | Frontend framework (`AD-1`) | **`Vite 6 + TanStack Router v1` (pure SPA)** replacing Next.js App Router |
| **`OQ-03`** | S3 v4 CAS object storage (`AD-5`) | **`SeaweedFS` (`Apache-2.0`)** behind `ObjectStoragePort` replacing MinIO |
| **`Q1`** | `uv` workspace split (`M1`, `AD-19`) | **Option `1A`: 4 `uv` packages** (`packages/orcia-kernel`, `packages/orcia-core`, `apps/api`, `apps/worker`) + `import-linter` |
| **`Q2`** | Event bus & Outbox (`M6`, `AD-19`) | **Option `2A` in a dedicated additional story (`Story 3.2c`)**: transactional PostgreSQL `domain_events_outbox` table |
| **`Q3`** | Extension / plugin model (`M7`, `M8`, `AD-19`) | **Option `3A`: Hybrid** (in-process Python `entry_points` for `UriResolverPlugin`/`LlmGatewayPort` + out-of-process MCP/subprocess for `sandbox-runner` and third-party tools) |
| **`Q4`** | SQL table isolation (`AD-19`) | **Option `4A`: Single PostgreSQL `public` schema** with domain prefixes and `import-linter` forbidding cross-imports of `_internal/` |
| **`Q5`** | Rust building blocks (`P5`, `AD-9`) | **No Rust in the active MVP** (`wasmtime-py` + `gVisor/Podman` retained); **moved to `action_item` (`ARCH-RUST-DEFERRED`) for later** |

---

## 2. Full Impact Analysis (`Checklist §2 & §3`)

### 2.1 Impact on the 16 Already Completed Stories (`1.1..1.5`, `2.1..2.4`, `3.1`, `3.2`)
- **Adopted policy: Do NOT reopen or invalidate the 16 stories marked `done`**.
  - Their pure domain logic, state machines, Pydantic validators, 11 Alembic migrations (`0001..0011`), `@orcia/ui` components, and unit tests ($\ge 90\%$ coverage) constitute a healthy functional foundation.
  - The `InMemory*` stores written during stories `1.1..3.2` are not thrown away: they are moved cleanly into `tests/unit/fakes/` to continue running domain unit tests in milliseconds, while the new intermediate stories (`3.2a..3.2d`) wire modularity (`orcia-kernel`), real SQLAlchemy Asyncio persistence, `DBOS Transact`, the transactional Outbox, and the `Vite 6 + TanStack Router v1` SPA.
- **Clean renumbering after `Story 3.2` (`done`)**:
  - In the previous state of `epics.md` and `sprint-status.yaml`, an intermediate story `3.1a` (`backlog`) had been inserted *between* `3.1` (`done`) and `3.2` (`done`), creating a chronological anomaly (`done → backlog → done → backlog`).
  - We merge and reorder all infrastructure and modularity foundations **immediately after `Story 3.2` (`done`) and before `Story 3.3` (`backlog`)** under the sequence **`3.2a → 3.2b → 3.2c → 3.2d`**, followed by normal resumption at `3.3`.

### 2.2 Impact by Epic (`Epics 1 to 7`)
| Epic | Current Status | Change Impact | Required Action |
|---|---|---|---|
| **Epic 1** (`1.1..1.5`) | `done` | The `auth`, `catalog`, `permissions`, `bootstrap` services have their `catalog ↔ bootstrap` and `permissions ↔ bootstrap` cycles broken in `3.2a` and their SQLAlchemy repositories wired in `3.2b`. | No reopening of Epic 1; handled by `3.2a` and `3.2b`. |
| **Epic 2** (`2.1..2.4`) | `done` | The `rag` service has its `halfvec(1024)` + `tsvector` GIN (`ts_rank_cd` weighted A/B/C/D + RRF `k=60`) hybrid search and bounded CTE traversal (`depth <= 2`) wired in real SQL in `3.2b`. | Documentation clarification in `Story 2.4` + SQL implementation in `3.2b`. |
| **Epic 3** (`3.1..3.5`) | `in-progress` (`3.1`, `3.2` `done`) | Insertion of **4 sequential foundation stories** (`3.2a` Phase A Modularity, `3.2b` Phase B Persistence/DBOS/SeaweedFS/OTel, `3.2c` Phase C Outbox/Events/Plugins, `3.2d` Phase D Vite+TanStack Router SPA) before `3.3`. | Replace `3.1a` + old `3.2a` with `3.2a`, `3.2b`, `3.2c`, `3.2d`; amend `3.3..3.5` with `AD-19` guardrails. |
| **Epic 4** (`4.1..4.4`) | `backlog` | Out-of-process isolation of `sandbox-runner` (MCP/subprocess `Q3: 3A`), bimodal sandbox without Rust (`Q5`: Tier 1 `wasmtime-py < 5 s` in `4.1` and Tier 2 `gVisor/Podman < 60 s` + 5 deployment roles in `4.1a`). | Update `Story 4.1` and `Story 4.1a` (Phase E). |
| **Epic 5** (`5.1..5.3`) | `backlog` | The SSE broker (`5.1`) consumes domain events via the Outbox table (`3.2c`) and the frontend uses `Vite 6 + TanStack Router v1` (`features/notifications/`, `features/control_center/`). | Update technical ACs of `5.1` and `5.2`. |
| **Epic 6** (`6.1..6.3`) | `backlog` | `audit_finops` (`6.1`, `6.2`) subscribes to Outbox events (`StepCompleted`, `GateEvaluated`, `RunTerminated`) in the same transaction or via the idempotent Outbox relay without coupling `orchestration/engine.py`. | Update technical ACs of `6.1` and `6.2`. |
| **Epic 7** (`7.1..7.4`) | `backlog` | Event-driven triggers (`7.2`) execute in the `trigger-dispatcher` role with DBOS `SetWorkflowID` deduplication + SQL `UNIQUE` constraint, and the self-remediation loop (`7.3`) targets Tier 2 (`TIER_2_CONTAINER < 60 s`) of `sandbox-runner`. | Already aligned with `AD-9`, `AD-18`, and `AD-19`. |

### 2.3 Impact on Planning Artifacts (`Checklist §3`)
- **PRD (`prd.md`)**: **No functional conflict**. All 33 FRs, 13 NFRs, and 12 UJs are fully preserved. The modular architecture (`AD-19`), `DBOS Transact`, `SeaweedFS`, and `Vite 6 + TanStack Router v1` directly reinforce `NFR-REL-1` (crash recovery), `NFR-SEC-1` (sandbox isolation and removal of the Node.js/RSC server surface), and `NFR-PERF-1` (`< 1 s` Run switch).
- **Architecture (`ARCHITECTURE-SPINE.md` & `architecture.md`)**: **Already updated and validated with `0 findings`** during Step 1 (`AD-1`, `AD-2`, `AD-5`, `AD-6`, `AD-8`, `AD-9`, `AD-12`, `AD-13`, `AD-18`, and new **`AD-19`**).
- **UX/UI (`DESIGN.md` & `EXPERIENCE.md`)**: **100% preserved**. The `@orcia/ui` library (`packages/ui`) remains strictly isolated from any router (`next/*` as well as `@tanstack/react-router`); Direction C and the 11 foundational UX/UI rules remain unchanged.

---

## 3. Options Evaluation & Recommended Approach (`Checklist §4`)

Three trajectory options were evaluated:
1. **Option 1 — Direct Adjustment via Sequential Intermediate Stories (`3.2a → 3.2b → 3.2c → 3.2d` then `3.3`, + `4.1a`)** *(Recommended)*:
   - Preserves 100% of the validated work on the 16 completed stories (`1.1..3.2`).
   - Splits the technical remediation into **4 independently testable vertical increments** before resuming business features at `Story 3.3`:
     1. **`3.2a` (Phase A — Pure modularity, `0` infra changes)**: `orcia-kernel`, 4-package `uv` workspace, breaking the 3 cycles, moving `schemas/` and `<domain>/errors.py`, removing the 3 import singletons, `import-linter` in CI.
     2. **`3.2b` (Phase B — Persistence & Durable Engine)**: `DBOS Transact` spike + PostgreSQL 18 integration, `SQLAlchemy 2.1 Asyncio` repositories on the 11 Alembic migrations, `SeaweedFS` (`ObjectStoragePort`), `LiteLLMAdapter`, `OpenTelemetry` W3C `trace_id`.
     3. **`3.2c` (Phase C — Transactional Outbox & Plugins, per `Q2` & `Q3`)**: migration `0012_domain_events_outbox`, domain event bus, decoupled subscribers (`audit_finops`, `ontology`, `sse`), and `entry_points` plugins.
     4. **`3.2d` (Phase D — Pure SPA Frontend Vite 6 + TanStack Router v1)**: `apps/web` migration, installation of TanStack Query / Tailwind / XYFlow / openapi-fetch, `features/<domain>/` split, and per-domain OpenAPI client generation.
2. **Option 2 — Rollback of Stories `3.1` and `3.2` and complete rewrite from `1.1`** *(Rejected)*:
   - Would needlessly destroy valid domain models, validators, and unit tests that already have over 90% coverage.
3. **Option 3 — Big-Bang in a single mega-story `3.2a`** *(Rejected)*:
   - Would mix into a single PR the import graph restructuring (`CRITICAL` 59 dependents on `OrciaDomainError`), SQLAlchemy + DBOS, the Outbox, and the Next.js $\rightarrow$ Vite migration, making reviews and regression diagnosis far too risky (and contrary to user decision `Q2` requesting a dedicated story for the Outbox).

**Verdict**: We select **Option 1 (Sequential Direct Adjustment `3.2a → 3.2b → 3.2c → 3.2d → 3.3` + `4.1a` + `action_items` for `M10` and Rust `Q5`)**.

```mermaid
flowchart LR
    S32["Story 3.2 (done)"] --> S32A["Story 3.2a — Phase A\norcia-kernel, 4 uv pkgs,\nbreak 3 cycles, schemas/,\nerrors.py, import-linter"]
    S32A --> S32B["Story 3.2b — Phase B\nDBOS Spike & Engine,\nSQLAlchemy 2.1 Async,\nSeaweedFS, LiteLLM, OTel"]
    S32B --> S32C["Story 3.2c — Phase C\nOutbox domain_events_outbox,\nEvent Bus &\nentry_points Plugins (Q2/Q3)"]
    S32C --> S32D["Story 3.2d — Phase D\nVite 6 + TanStack Router SPA,\nQuery/Tailwind/XYFlow,\nfeatures/<domain>/"]
    S32D --> S33["Story 3.3 — Resume Epic 3\n5-Node DAG Assistant Agent\n& @xyflow/react"]
```

---

## 4. Detailed Change Proposals (`OLD → NEW`) (`Checklist §4`)

### 4.1 Changes in `docs/planning-artifacts/epics.md`

#### Change E-1: Removal of `Story 3.1a` (misplaced between `3.1` `done` and `3.2` `done`) and replacement of the old `Story 3.2a` with the sequence `Story 3.2a`, `Story 3.2b`, `Story 3.2c`, `Story 3.2d` right after `Story 3.2`

- **OLD (`docs/planning-artifacts/epics.md`, L359–L412)**:
  - `Story 3.1a: End-to-End Persistent Hexagonal Skeleton...` (placed before `Story 3.2`)
  - `Story 3.2: Durable Orchestration Engine...` (`done`)
  - `Story 3.2a: Integration of the DBOS Transact Transactional Durable Execution Engine... & Vite 6 SPA Migration...`

- **NEW (`docs/planning-artifacts/epics.md`, immediately after `Story 3.2`)**:

  1. **`### Story 3.2a: Phase A — Modular Monolith Foundation (packages/orcia-kernel), 4-Package uv Workspace, Breaking the 3 Cycles, Decoupling schemas/ & <domain>/errors.py, Single Composition Root & import-linter Guardrail`**
     - **As a** System Architect or Tech Lead (`Winston`, `Marc UJ-5`),
     - **I want to** extract a minimal shared kernel `packages/orcia-kernel` (`0` business dependencies), structure the Python repository as a 4-package `uv` workspace (`orcia-kernel`, `orcia-core`, `api`, `worker`), break the 3 dependency cycles (`blackboard ↔ orchestration`, `catalog ↔ bootstrap`, `permissions ↔ bootstrap`), move `orcia_core/schemas/` (`2,060` lines) to `apps/api/src/orcia_api/schemas/`, split `domain/exceptions.py` (`377` lines, 59 dependents) into `<domain>/errors.py`, remove the 3 import-time singletons `_DEFAULT_*_SERVICE` in favor of a single composition root (`lifespan` + `Depends`), and lock the import graph with `import-linter` in CI,
     - **So that** each business domain in `packages/orcia-core` evolves and is tested in isolation without cycles or HTTP contract leakage (`AD-1`, `AD-17`, `AD-19`, `M1..M5`, `P3`, `P4`, `Q1: 1A`, `Q4: 4A`).
     - **Key Acceptance Criteria**:
       - Creation of `packages/orcia-kernel/src/orcia_kernel/` (`ids.py` UUIDv7, `enums.py`, `errors.py` with `OrciaDomainError`, `events.py`, `ports.py` with `BlackboardPort`, `LLMPort`, `ObjectStoragePort`, `SandboxPort`, `ClockPort`).
       - Configuration of the 4-member `uv` workspace (`packages/orcia-kernel`, `packages/orcia-core`, `apps/api`, `apps/worker`) + `uv.lock` and alignment of minimum version bounds (`P3`).
       - Breaking the 3 cycles: `blackboard` depends only on `orcia_kernel` (`StepExecutionState` in `orcia_kernel.enums`, `BlackboardPort` in `orcia_kernel.ports`); system seed constants are placed in `catalog/seeds.py` and `permissions/seeds.py` and consumed one-way by `bootstrap`.
       - Relocation of all 10 files from `packages/orcia-core/src/orcia_core/schemas/` to `apps/api/src/orcia_api/schemas/<domain>.py` (`0` files in `orcia_core/schemas/`).
       - Splitting of `domain/exceptions.py` into `<domain>/errors.py` inheriting from `orcia_kernel.errors.OrciaDomainError` + centralized RFC 9457 HTTP mapping table in `apps/api/src/orcia_api/errors/registry.py`.
       - Removal of the 3 singletons `_DEFAULT_AUTH_SERVICE`, `_DEFAULT_CATALOG_SERVICE`, `_DEFAULT_ORCHESTRATION_SERVICE` in `apps/api/src/orcia_api/routers/{auth,catalog,orchestration}.py`; exclusive wiring in `apps/api/src/orcia_api/dependencies.py` and `main.py` (`lifespan` $\rightarrow$ `app.state` + `Depends()`).
       - Relocation of `InMemory*` classes to `tests/unit/fakes/` (re-exported solely for unit tests pending `3.2b`).
       - Blocking `import-linter 2.7` (`lint-imports`) contract in CI: `0` violations across layers (`orcia_kernel` $\leftarrow$ `orcia_core` $\leftarrow$ `orcia_api`/`orcia_worker`), peer domain independence, `_internal/` encapsulation (`Q4: 4A`), and absence of `fastapi`/`sqlalchemy`/`dramatiq`/`dbos`/`redis`/`litellm` in models and ports.

  2. **`### Story 3.2b: Phase B — Real SQLAlchemy 2.1 Asyncio (asyncpg) Persistence, DBOS Transact Spike & Durable Engine on PostgreSQL 18, SeaweedFS CAS Storage (ObjectStoragePort), LiteLLMAdapter & OpenTelemetry Instrumentation`**
     - **As a** System Architect or Platform Engineer (`Winston`, `Karim UJ-9`),
     - **I want to** validate via a short spike and then integrate `DBOS Transact` (`dbos 2.14.0`, MIT) on PostgreSQL 18, implement the `SQLAlchemy 2.1 Asyncio` (`asyncpg`) repositories inside each domain's `_internal/` sub-package on Alembic migrations `0001..0011` (including hybrid SQL search `halfvec` + `tsvector` GIN `ts_rank_cd` RRF `P7`), wire `SeaweedFS` (`Apache-2.0`) behind `ObjectStoragePort`, implement `LiteLLMAdapter` behind `LLMPort`, and instrument the chain with `OpenTelemetry`,
     - **So that** every `Workflow Run` and every ORCIA entity is genuinely persisted in PostgreSQL 18 and SeaweedFS, survives any process restart with ACID transactional recovery (`DBOS.recv`, `DBOS.fork_workflow`, `SetWorkflowID`), and propagates a real W3C `trace_id` end-to-end (`AD-2`, `AD-5`, `AD-8`, `AD-10`, `AD-12`, `AD-13`, `AD-18`, `P1`, `P2`, `P6`, `P7`, `P9`, `OQ-01`, `OQ-03`).
     - **Key Acceptance Criteria**:
       - Automated `DBOS Transact` spike validating: (a) `DBOS.recv` pause + full process restart + exact resume on `DBOS.send`, (b) `DBOS.fork_workflow` (Replay from Step $N$ without re-executing `1..N-1`), (c) `@DBOS.scheduled` (cron) and `SetWorkflowID("<trigger_id>:<idempotency_key>")` (native idempotency).
       - Implementation of `SQLAlchemy 2.1 Asyncio` (`asyncpg`) repositories in `<domain>/_internal/repository.py` (single PostgreSQL `public` schema `Q4: 4A`) covering all 11 Alembic migrations (`0001..0011`), including the hybrid SQL query `pgvector halfvec(1024)` + `tsvector` GIN `ts_rank_cd` weighted A/B/C/D fused by RRF (`k=60`) and the tripartite graph CTE bounded to `depth <= 2` (`P7`).
       - Implementation of the S3 v4 `SeaweedFS` adapter behind `orcia_kernel.ports.ObjectStoragePort` (`cas/<sha256>`) and replacement of MinIO by `chrislusf/seaweedfs` in `docker-compose.yml` (`OQ-03`, `P6`).
       - Implementation of `LiteLLMAdapter` (with fallback to `DeterministicCassetteLLM` at `$0` in CI) and `opentelemetry-sdk` + `opentelemetry-instrumentation-fastapi` + `opentelemetry-instrumentation-sqlalchemy` instrumentation injecting the real W3C `trace_id` into `structlog`, `audit_ledger`, and RFC 9457 errors (`P1`, `P9`).
       - Integration tests on real ephemeral `testcontainers-python` containers (PostgreSQL 18 + `pgvector`, Redis 7, SeaweedFS) demonstrating persistence and recovery after API and Worker process shutdown/restart ($\ge 90\%$ coverage).

  3. **`### Story 3.2c: Phase C — Domain Event Bus, Transactional Outbox Table (domain_events_outbox) & entry_points Plugins`** *(New dedicated story per decisions `Q2` and `Q3`)*
     - **As a** System Architect or Tech Lead (`Winston`, `Marc UJ-5`),
     - **I want to** create the transactional Outbox table `domain_events_outbox` (Alembic migration `0012`), publish immutable domain events (`StepCompleted`, `ArtifactProduced`, `GateEvaluated`, `RunTerminated`) in the same SQL transaction as the Run/Step state change, idempotently relay these events to decoupled subscribers (`audit_finops`, `ontology`, `sse`, trigger wakeup), and load internal extensions via Python `entry_points` (`orcia.uri_resolvers`, `orcia.llm_gateways`),
     - **So that** the orchestration engine (`orchestration/engine.py`) stays compact and closed for modification (Open/Closed principle) when Epics 4 to 7 add new side effects or connectors, without ever losing an audit or notification event in case of a crash between SQL commit and downstream processing (`AD-12`, `AD-19`, `M6`, `M7`, `Q2: 2A`, `Q3: 3A`).
     - **Key Acceptance Criteria**:
       - Immutable Alembic migration `0012_domain_events_outbox` creating the `domain_events_outbox` table (`event_id UUIDv7 PK`, `event_type`, `aggregate_type`, `aggregate_id`, `run_id`, `workspace_id`, `payload_jsonb`, `trace_id`, `status PENDING | PUBLISHED | FAILED`, `attempts`, `created_at`, `published_at`) with a partial index on `status = 'PENDING'` and full `upgrade()` / `downgrade()` test.
       - Transactional publishing of typed `orcia_kernel.events` events (`StepCompleted`, `ArtifactProduced`, `GateEvaluated`, `RunTerminated`, `HumanArbitrationRequested`) in the same SQLAlchemy `AsyncSession` as `workflow_runs`, `step_executions`, and `blackboard_snapshots` transitions.
       - Retaining synchronous direct calls solely for blocking execution-flow decisions (locking `permissions`, passing `gates`, and human arbitration), while FinOps/audit accounting (`audit_finops`), asynchronous ontological extraction (`ontology`), real-time streaming (`sse`), and notifications subscribe to the Outbox event bus without being imported by `orchestration/engine.py`.
       - Idempotent Outbox relay in `apps/worker` (`SELECT ... FOR UPDATE SKIP LOCKED` in batches) guaranteeing *at-least-once* delivery with deduplication by `event_id` at each subscriber (`0` duplicates in `audit_ledger`).
       - Dynamic loading via `importlib.metadata.entry_points` of the `orcia.uri_resolvers` (`git://`, `jira://`, `confluence://`, `db://`, `nexus://`) and `orcia.llm_gateways` groups declared in `packages/orcia-core/pyproject.toml` (limiting creation of new ports to the Rule of Three, `M7`, `Q3: 3A`).
       - Unit and integration tests (`testcontainers` PG18 + Redis) verifying that a simulated crash after SQL `COMMIT` but before the Outbox relay delivers 100% of events upon restart with zero duplicates ($\ge 90\%$ coverage).

  4. **`### Story 3.2d: Phase D — Pure SPA Frontend Migration Vite 6 + TanStack Router v1, TanStack Query v5 / Tailwind v4 / @xyflow/react v12 / openapi-fetch Integration & Feature-Based Split features/<domain>/`**
     - **As a** Frontend Architect or UX Designer (`Sally`, `Amelia`),
     - **I want to** migrate `apps/web` from Next.js App Router to a pure `Vite 6 + TanStack Router v1` SPA, install and configure `@tanstack/react-query 5.90`, `tailwindcss 4.3`, `@xyflow/react 12.12`, and `openapi-fetch 0.17`, generate the per-domain split OpenAPI client from `apps/api/src/orcia_api/schemas/`, and organize `apps/web/src/` into thin routes (`src/routes/`) and isolated feature modules (`src/features/<domain>/`),
     - **So that** the frontend eliminates 100% of the Node.js/RSC server attack surface, reduces production memory footprint by 8x (static `nginx:alpine`), removes SSR hydration errors on `@xyflow/react` and SSE buffering, and enables developing Epics 3 to 7 in decoupled frontend modules (`AD-1`, `AD-15`, `AD-19`, `P8`, `M11`, `OQ-02`).
     - **Key Acceptance Criteria**:
       - Replacement of Next.js in `apps/web/package.json` with `vite ^6.4.1`, `@vitejs/plugin-react ^4.5.2`, `@tanstack/react-router ^1.166.2`, `@tanstack/router-plugin ^1.166.2`, `@tanstack/react-query ^5.90.0`, `tailwindcss ^4.3.0`, `@xyflow/react ^12.12.0`, and `openapi-fetch ^0.17.0`.
       - Conversion of the 10 route files (`75` lines in `apps/web/src/app/`) to `apps/web/src/routes/` with `createRootRouteWithContext<{ queryClient: QueryClient }>()` and typed URL parameter validation (`validateSearch`).
       - Restructuring of `apps/web/src/` into `src/features/<domain>/` (`cockpit`, `inbox`, `catalog`, `ontology`, `gates`, `finops`, `admin`, `workspaces`), where each `src/routes/*.tsx` is limited to assembling the corresponding feature, and ESLint configuration (`eslint-plugin-boundaries` / `no-restricted-imports`) forbidding cross-imports between `features/<domain_A>/` and `features/<domain_B>/` (`M11`, `AD-19`).
       - Leak-tightness verification of `@orcia/ui` (`packages/ui`): `0` imports of `next/*`, `@tanstack/react-router`, or `@orcia/api-client`.
       - Automated zero-diff generation (`0-diff` gate) of the `packages/api-client/src/generated/` SDK from `apps/api/src/orcia_api/schemas/`.
       - Full validation `pnpm turbo run lint typecheck test` (`Vitest` + `@testing-library/react`) and `Playwright` E2E suite on the `Vite` bundle with $\ge 90\%$ coverage.

#### Change E-2: Update of `Story 4.1` and `Story 4.1a` (Phase E — Out-of-process Sandbox & 5 Deployment Roles, without Rust per `Q5`)
- **In `Story 4.1`**: specify that the Tier 1 runner (`wasmtime-py 27.0.0`, `< 5,000 ms`, `256 MB`, `0` network) is invoked via `orcia_kernel.ports.SandboxPort` through out-of-process delegation to the `sandbox-runner` service (isolated MCP/subprocess protocol, `Q3: 3A`, `M8`, `AD-9`, `AD-19`), with no Rust dependency in the MVP (`Q5`).
- **In `Story 4.1a` (Phase E)**: enrich the story to cover both:
  1. **Sandbox Tier 2 (`TIER_2_CONTAINER`)** executed by the out-of-process `sandbox-runner` role (`gVisor runsc` / `Podman rootless --network=none --read-only --pids-limit=64 --memory=1024m`, `< 60,000 ms`) for linters, compilers, and TDD tests (`UJ-12`).
  2. **Separation of the 5 execution roles (`M9`, `AD-19`)** built from the same monorepo container image: `api`, `worker-orchestration` (DBOS), `worker-indexing` (Dramatiq + optional extra `orcia-worker[indexing]` isolating `Docling 2.91` and its heavy system dependencies from the API server and orchestration worker), `trigger-dispatcher`, and `sandbox-runner`.

#### Change E-3: Cross-cutting amendments to the acceptance criteria of Stories `3.3..3.5` and `5.1..7.4`
- Every new story complies with `AD-19` guardrails: HTTP DTOs in `apps/api/src/orcia_api/schemas/<domain>.py`, domain errors in `<domain>/errors.py`, SQLAlchemy models in `<domain>/_internal/`, non-blocking cross-domain side effects via `domain_events_outbox`, UI in `apps/web/src/features/<domain>/` + pure components in `@orcia/ui`, and integration tests on `testcontainers-python` (PG18 + Redis + SeaweedFS) with green `lint-imports`.

---

### 4.2 Changes in `docs/implementation-artifacts/sprint-status.yaml`

#### Change S-1: Realignment of `development_status` under `epic-3` and `epic-4`
- **OLD (`sprint-status.yaml`, L53–L69)**:
```yaml
  epic-3: in-progress
  3-1-workflow-as-code-yaml-json-gabarits-d-artefact-multi-audienc: done
  3-1a-squelette-hexagonal-persistant-de-bout-en-bout-workspace-uv: backlog
  3-2-moteur-d-orchestration-durable-checkpoints-immuables-du-blac: done
  3-2a-intégration-du-moteur-d-exécution-durable-transactionnel-dbo: backlog
  3-3-agent-assistant-dag-5-nœuds-type-n8n-assistantharness-5-couc: backlog
```
- **NEW (`sprint-status.yaml`, L53–L71)**:
```yaml
  epic-3: in-progress
  3-1-workflow-as-code-yaml-json-gabarits-d-artefact-multi-audienc: done
  3-2-moteur-d-orchestration-durable-checkpoints-immuables-du-blac: done
  3-2a-phase-a-socle-du-monolithe-modulaire-orcia-kernel-workspace: ready-for-dev
  3-2b-phase-b-persistance-réelle-sqlalchemy-2-1-asyncio-moteur-db: backlog
  3-2c-phase-c-bus-d-événements-de-domaine-table-outbox-transactio: backlog
  3-2d-phase-d-migration-frontend-spa-pure-vite-6-tanstack-router: backlog
  3-3-agent-assistant-dag-5-nœuds-type-n8n-assistantharness-5-couc: backlog
```

#### Change S-2: Update of `action_items` (`ARCH-P1..P9`, `ARCH-M1..M11` and addition of `ARCH-RUST-DEFERRED` & `ARCH-M10`)
- Attach `ARCH-P3`, `ARCH-P4`, and `ARCH-M1..M5` (`orcia-kernel`, breaking the 3 cycles, `orcia_api/schemas/`, `<domain>/errors.py`, removal of the 3 singletons) to `3-2a-phase-a-socle-du-monolithe-modulaire-orcia-kernel-workspace`.
- Attach `ARCH-P1` (merging the old SQLAlchemy item), `ARCH-P2`, `ARCH-P6`, `ARCH-P7`, `ARCH-P9` to `3-2b-phase-b-persistance-réelle-sqlalchemy-2-1-asyncio-asyncpg-sp`.
- Create `ARCH-M6` (transactional Outbox `domain_events_outbox` + event bus) and `ARCH-M7` (`entry_points` plugins) attached to `3-2c-phase-c-bus-d-événements-de-domaine-table-outbox-transactio`.
- Attach `ARCH-P8` and `ARCH-M11` (Vite 6 + TanStack Router v1 SPA + `features/<domain>/`) to `3-2d-phase-d-migration-frontend-spa-pure-vite-6-tanstack-router`.
- Attach `ARCH-P5`, `ARCH-M8`, and `ARCH-M9` (2-tier out-of-process Sandbox + 5 deployment roles + `Docling` isolation) to `4-1a-sandbox-bimodale-palier-2-conteneur-isolé-gvisor-rootless-60`.
- Add **2 deferred `action_items` (Phase F / Post-MVP)** per `Q5` and `M10`:
  1. **`ARCH-RUST-DEFERRED`** (*priority `P3`, status `open`*): "Post-MVP evaluation of optional Rust building blocks (`orcia-sandbox-runner` CLI binary, `jsonschema-rs`, `cedarpy` PyO3) only if production OpenTelemetry metrics demonstrate a measured CPU/latency bottleneck (`Q5`, `Deferred #7`)."
  2. **`ARCH-M10`** (*priority `P3`, status `open`*): "Optional post-MVP extraction (Phase F) of `packages/orcia-rag` or `packages/orcia-sandbox` into standalone `uv` packages if and only if their release cadence diverges from the rest of `packages/orcia-core`."

---

## 5. Handoff Plan & Validation Gate (`Checklist §5 & §6`)

Upon your validation of this **Sprint Change Proposal (Step 2)**, we will proceed sequentially:
1. **Step 3 (`bmad-create-epics-and-stories`)**: Update `docs/planning-artifacts/epics.md` with stories `3.2a`, `3.2s`, `3.2b`, `3.2c`, `3.2d`, the update of `4.1` / `4.1a`, and the enrichment of acceptance criteria for stories `3.3+`.
2. **Step 4 (`bmad-sprint-planning`)**: Update `docs/implementation-artifacts/sprint-status.yaml` (exact story order, `3.2a` and `3.2s` in `ready-for-dev`, updated `action_items` including `ARCH-P2-SPIKE`, `ARCH-RUST-DEFERRED`, `ARCH-M2-EXTRACT`, and `ARCH-M10`) and automated validation via `.venv/bin/python .agent/skills/bmad-sprint-planning/scripts/sprint_plan.py validate --status-file docs/implementation-artifacts/sprint-status.yaml`.
3. **Step 5 (`bmad-project-context` / `bmad-review`)**: Cross-compliance verification (`C1..C8`, `Q2`, `Q5`, `0` `lint_spine.py` findings, `0` changes on `3.1`/`3.2`, `0` cycles in `depends_on`).

---

## 6. Amendment A1 — 27/10/2026: Ordering Fix, Extraction of the DBOS Spike (`3.2s`), Outbox Independence & Parallelization (`C1..C8`)

Following the post-integration ordering review, this **Amendment A1** fixes **8 structural gaps (`C1` to `C8`)**, documents the GitNexus impact analysis on replacing the homegrown engine from `Story 3.2` (`C4`), and formalizes the new parallel execution graph prior to starting development.

### 6.1 Summary Table of the 8 Fixes (`C1` to `C8`)

| # | Observed Gap | Fix Applied in Amendment A1 | Impacted Artifacts |
|---|---|---|---|
| **`C1`** | The DBOS spike (`ARCH-P2`) was bundled inside `3.2b` alongside `P1`, `P6`, `P7`, and `P9`, overloading `3.2b` (SQLAlchemy repositories for 8 domains + spike + DBOS integration + SeaweedFS + BM25 + OpenTelemetry). | Creation of a **dedicated spike story `Story 3.2s`** (*`DBOS Transact` Spike on PostgreSQL 18*) associated with the new `action_item` **`ARCH-P2-SPIKE`**, **timeboxed to 2–3 days**, **dependency-free (`depends_on: []`)**, executed **in immediate parallel with `3.2a`** (`status: ready-for-dev`). Go / No-Go exit criteria: (1) crash pause/resume via `DBOS.recv`, (2) surgical restart via `DBOS.fork_workflow`, (3) `@DBOS.scheduled` cron, (4) `SetWorkflowID` idempotency (`0` duplicates), (5) cohabitation with append-only `blackboard_snapshots` and Dramatiq, (6) integration with the `SQLAlchemy 2.1` Unit of Work (`@DBOS.transaction`), and (7) `testcontainers` testability. Deliverable: Go / No-Go report. `3.2b` retains only DBOS **integration** (if Go verdict). | `epics.md` (`Story 3.2s`, `Story 3.2b`), `sprint-status.yaml` (`3-2s-...`, `ARCH-P2-SPIKE`, `ARCH-P2`) |
| **`C2`** | Reversed dependency direction: `ARCH-P2.depends_on = [ARCH-P1]`. | **Reversed dependency fixed**: `ARCH-P1.depends_on = [ARCH-M5, ARCH-P3, ARCH-P4, ARCH-P2-SPIKE]` and `ARCH-P2.depends_on = [ARCH-P2-SPIKE, ARCH-M5, ARCH-P4]` (`ARCH-P2` no longer depends on `ARCH-P1`). **Technical justification**: in `DBOS Transact`, `@DBOS.transaction`-decorated transactions drive the lifecycle of SQLAlchemy sessions; the SQLAlchemy *Unit of Work* and repositories (`ARCH-P1`) must therefore be implemented *after* `ARCH-P2-SPIKE` validates the DBOS transactional model. | `sprint-status.yaml` (`ARCH-P1`, `ARCH-P2`, `ARCH-P2-SPIKE`), `epics.md` (`Story 3.2b`) |
| **`C3`** | Undue coupling of the Outbox to DBOS: `ARCH-M6.depends_on = [ARCH-P1, ARCH-P2]`. | **Strict decoupling (`Q2 = 2A`)**: `ARCH-M6.depends_on = [ARCH-P1]` **only** (`0` dependency on `ARCH-P2`). Introduction in `orcia_kernel.ports` of the **`OutboxRelayPort`** port allowing the idempotent relay (`SELECT ... FOR UPDATE SKIP LOCKED`) to run either via a **Dramatiq** actor or via a **DBOS** scheduled workflow (`@DBOS.scheduled`). Update of `Story 3.2c` and `AD-12`/`AD-19`. | `sprint-status.yaml` (`ARCH-M6`), `epics.md` (`Story 3.2c`), `ARCHITECTURE-SPINE.md` (`AD-12`, `AD-19`) |
| **`C4`** | Replacement by DBOS of the homegrown orchestration engine delivered in `Story 3.2` (`done`) was unspecified. | Without touching a single line of `Story 3.2` (`done`), addition in **`Story 3.2b`** of the explicit acceptance criterion: *"Story 3.2 tests (`tests/unit/test_durable_orchestration_and_blackboard.py`) are preserved as non-regression tests and remain 100% green; the homegrown orchestration engine code replaced by DBOS (in-memory `DurableOrchestrationEngine` and Dramatiq `step_runner.py` actor) is deleted (`0` dead code); and the `3.2b` Tech Lead report documents this replacement."* | `epics.md` (`Story 3.2b` only; `Story 3.2` untouched) |
| **`C5`** | Confusion on `ARCH-M10`: in `modularity-analysis-2026-10-27.md`, `M10` denotes the **activatable profiles `lite`, `standard`, `full`**, whereas the item described package extraction (`M2`). | Renaming of the package extraction item to **`ARCH-M2-EXTRACT`** (`priority: P3`, post-MVP) and creation of the real **`ARCH-M10`**: *"Deployment profiles `lite`, `standard`, `full` (activatable modules, manifest exposed by `/api/v1/shell`)"* (`priority: P3`, post-MVP, `depends_on: [ARCH-P5, ARCH-P8]`). | `sprint-status.yaml` (`ARCH-M2-EXTRACT`, `ARCH-M10`) |
| **`C6`** | Redundancy between the old duplicate SQLAlchemy item (`ARCH-01`) and `ARCH-P1` (both dedicated to SQLAlchemy 2.1 Asyncio adapters in `<domain>/_internal/`). | **Merged into `ARCH-P1`** (explicitly mentioning the SQLAlchemy 2.1 Asyncio *Unit of Work* in `<domain>/_internal/` on the single `public` schema `Q4: 4A`), **complete removal of the duplicate**, and cleanup of all active references. | `sprint-status.yaml`, `epics.md`, `sprint-change-proposal-2026-10-27.md` |
| **`C7`** | Artificially linear sequencing `3.2a → 3.2b → 3.2c → 3.2d`. | **Frontend parallelization (`3.2d`)**: `Story 3.2d` (`ARCH-P8` / `ARCH-M11`) depends only on `ARCH-P3` and `ARCH-M3` (delivered by **`Story 3.2a`**) and runs **in parallel** with `3.2b` and `3.2c`. `Story 3.3` explicitly declares that it depends on **`Story 3.2c` AND `Story 3.2d`**. | `epics.md` (`Story 3.2d`, `Story 3.3`), `sprint-status.yaml` |
| **`C8`** | Rust/Cedar remnants in the Mermaid diagram of `ARCHITECTURE-SPINE.md` contradicting decision `Q5`: `L57` (`RBAC/Cedar Port`) and `L67` (`T1: Wasmtime/Rust < 5s`). | In Step 2 (`bmad-architecture` *update*): replacement of `L57` with `permissions (RBAC/ABAC Port, seeds.py & Permission Broker)` and of `L67` with `T1: wasmtime-py < 5s`. Verification via `grep -niE "rust|cedar|cargo|pyo3"` that no mention remains outside the `Deferred` section (`L445`) and `ARCH-RUST-DEFERRED`. | `ARCHITECTURE-SPINE.md` (`L57`, `L67`, `AD-2`, `AD-12`, `AD-19`) |

---

### 6.2 GitNexus Impact Analysis on `orchestration/engine.py` (`C4`)

Per the Tech Lead protocol and requirement `C4`, we ran `gitnexus_impact({target, direction: "upstream", repo: "ORCIA"})` on `packages/orcia-core/src/orcia_core/orchestration/engine.py`, `DurableOrchestrationEngine`, and `JitStepHydrator`, supplemented by an exhaustive text search for callers:

- **GitNexus Result (`direction: "upstream"`)**:
  - **Target**: `File:packages/orcia-core/src/orcia_core/orchestration/engine.py` (`439` lines), `Class:DurableOrchestrationEngine`, `Class:JitStepHydrator`.
  - **GitNexus Risk Level**: **`LOW`** (`impactedCount: 3`, `direct: 2`, `0` `HIGH` or `CRITICAL` risk — inbound coupling on `engine.py` is strictly confined).
  - **Upstream dependencies `d=1`**:
    1. `packages/orcia-core/src/orcia_core/orchestration/__init__.py` (re-exports `DurableOrchestrationEngine` and `JitStepHydrator`).
    2. `packages/orcia-core/src/orcia_core/orchestration/run_lock_service.py:L27,L100` (`WorkflowOrchestrationSetupService` instantiates `self.engine = DurableOrchestrationEngine(setup_service=self)`).
  - **Upstream dependency `d=2`**:
    3. `packages/orcia-core/src/orcia_core/orchestration/seeds.py` (builds the default service).
  - **Application callers and tests outside `orcia_core` (confirmed by text search)**:
    4. `apps/api/src/orcia_api/routers/blackboard_and_engine.py:L17,L167` (calls `JitStepHydrator.hydrate_step` and delegates step execution/pause/resume to `svc.engine.*`).
    5. `apps/worker/src/orcia_worker/step_runner.py:L35,L80` (`execute_step_runner_job` and Dramatiq `step_runner_actor` created in `Story 3.2`).
    6. `tests/unit/test_durable_orchestration_and_blackboard.py` (`Story 3.2` unit test suite).

- **Exact scope retained vs replaced in `Story 3.2b` (if `3.2s` Go verdict)**:
  1. **Retained (`0` regressions)**: `JitStepHydrator` (`AD-13` — strict filtering of context injected into Step $k$ guaranteeing `0` leakage of future steps $k+1..N$), domain models (`StepExecutionEntity`, `BlackboardSnapshotEntity`, `StepMemlogEntry`, `BackgroundAuditConsolidatedReport`), and Blackboard immutability semantics (`parent_snapshot_id`, `ACTIVE` vs `SUPERSEDED`).
  2. **Replaced and deleted (`0` dead code)**: the in-memory state orchestration of `DurableOrchestrationEngine` (`_step_executions_by_run`, manual in-RAM pause/resume/fork loops) and the homegrown Dramatiq step runner `apps/worker/src/orcia_worker/step_runner.py` are replaced by the `@DBOS.workflow()` / `@DBOS.step()` durable workflow (`DBOS.recv`, `DBOS.fork_workflow`, `SetWorkflowID`) in `orchestration/_internal/dbos_engine.py`, while keeping 100% of `tests/unit/test_durable_orchestration_and_blackboard.py` tests green.

---

### 6.3 Re-evaluation and Justification of `ARCH-P5.depends_on`

- **Question raised**: Should `ARCH-M6` (Outbox `domain_events_outbox`) be kept in `ARCH-P5.depends_on = [ARCH-P1, ARCH-M6]`?
- **Architectural analysis**:
  - `ARCH-P5` (`Story 4.1` & `Story 4.1a`) implements deterministic out-of-process sandbox execution (`sandbox-runner` Tier 1 `wasmtime-py < 5 s` and Tier 2 `gVisor/Podman < 60 s`) inside *Deterministic Gates* (`packages/orcia-core/gates/`).
  - In accordance with **`AD-12` and `AD-19`**, every Gate evaluation (`Deterministic Gate`, `Agentic Gate`, `Human Gate`) produces an immutable **`GateEvaluated`** domain event that **must** be recorded transactionally in **`domain_events_outbox` (`ARCH-M6`)** in order to trigger without direct coupling:
    1. recording of the verdict and sandbox execution metrics in `audit_ledger` by the `audit_finops` subscriber,
    2. real-time SSE notification (`< 500 ms`) to the Cockpit / Control Center,
    3. evaluation of the self-remediation loop (`Story 7.3`, `UJ-12`).
- **Decision**: We **keep `ARCH-P5.depends_on = [ARCH-P1, ARCH-M6]`**. This choice is consistent with the Epic order (`Story 3.2c` in Epic 3 precedes `Story 4.1` / `4.1a` in Epic 4) and guarantees that `gates` never directly imports `audit_finops` or `sse`.

---

### 6.4 New Target Scheduling (Parallelized DAG Graph) & Effort Estimate

```
3.2a (Modular foundation, 4 uv pkgs, 0 cycles, import-linter) ─┬─> 3.2b (SQLAlchemy 2.1 persistence, DBOS integration, SeaweedFS, BM25, OTel) ─> 3.2c (Outbox domain_events_outbox via OutboxRelayPort & entry_points plugins) ─┐
3.2s (Timeboxed DBOS Transact spike 2-3d, Go/No-Go) ────────────┘                                                                                                                                                                     ├─> 3.3 and following
3.2a ────────────────────────────────────────────────────────────> 3.2d (Vite 6 + TanStack Router v1 SPA frontend + features/<domain>/, in parallel) ──────────────────────────────────────────────────────────────────────────────────┘
```

```mermaid
flowchart LR
    S32["Story 3.2 (done)"] --> S32A["Story 3.2a (ready-for-dev)\nPhase A: orcia-kernel, 4 uv pkgs,\nbreak 3 cycles, schemas/,\nerrors.py, import-linter"]
    S32 --> S32S["Story 3.2s (ready-for-dev)\nDBOS Transact Spike (2-3d)\nPause/Recv, Fork, Schedule,\nSetWorkflowID, SQLAlchemy UoW"]
    S32A --> S32B["Story 3.2b\nPhase B: SQLAlchemy 2.1 Async,\nDBOS Integration (if Go),\nSeaweedFS, BM25, OTel"]
    S32S --> S32B
    S32B --> S32C["Story 3.2c\nPhase C: Outbox domain_events_outbox\n(independent OutboxRelayPort)\n& entry_points Plugins"]
    S32A --> S32D["Story 3.2d (In parallel)\nPhase D: Vite 6 SPA +\nTanStack Router v1,\nfeatures/<domain>/"]
    S32C --> S33["Story 3.3\n5-Node DAG Assistant Agent\n& @xyflow/react"]
    S32D --> S33
```

#### Effort Estimate, Risks & Critical Path Gain
| Batch / Story | Estimated Effort | Parallelism | Main Risk & Mitigation |
|---|---|---|---|
| **`Story 3.2a`** (Phase A — Modular foundation) | `3 d` | In parallel with `3.2s` | `CRITICAL` risk on splitting `domain/exceptions.py` (59 dependents) $\rightarrow$ mitigation: root class `orcia_kernel.errors.OrciaDomainError` + HTTP registry in `apps/api` + `lint-imports` in CI. |
| **`Story 3.2s`** (DBOS Transact Spike) | `2 to 3 d` (timeboxed) | In parallel with `3.2a` (`depends_on: []`) | Incompatibility risk between `@DBOS.transaction` and SQLAlchemy `AsyncSession` or append-only triggers $\rightarrow$ mitigation: isolated validation on `testcontainers` PG18 before writing the 8 repositories of `3.2b`; documented fallback if No-Go. |
| **`Story 3.2b`** (Phase B — Persistence, DBOS, SeaweedFS, BM25, OTel) | `4 d` | After `3.2a` + `3.2s` (in parallel with `3.2d`) | Replacement of in-memory `DurableOrchestrationEngine` $\rightarrow$ mitigation (`C4`): preservation of 100% of `Story 3.2` tests as non-regression suite + `0` dead code. |
| **`Story 3.2c`** (Phase C — Outbox & `entry_points` Plugins) | `2.5 d` | After `3.2b` (in parallel with `3.2d`) | Independence of the Outbox relay (`C3`) $\rightarrow$ mitigation: `OutboxRelayPort` decoupled from the durable engine (supporting Dramatiq or DBOS). |
| **`Story 3.2d`** (Phase D — Vite 6 + TanStack Router v1 SPA) | `3 d` | Immediately after `3.2a` (**in parallel with `3.2b` + `3.2c`**) | **3-day gain on the critical path** through parallelization with `3.2b`/`3.2c` (`C7`). |
| **Total Critical Path before `Story 3.3`** | **`9.5` business days** (vs `14.5 d` purely sequential) | 2 parallel streams (`3.2a ∥ 3.2s`, then `(3.2b → 3.2c) ∥ 3.2d`) | Critical path reduced by **34%** while lowering the technical risk of `3.2b`. |

---

## 7. Amendment A1 Verification (`bmad-review` — Step 5)

Cross-review executed with the *verification-gap* and *structure* lenses (`bmad-review`) on the complete diff of Steps 1 to 4:

| Item | Expected | File and Line (or Command) | Status |
|---|---|---|---|
| **C1** | Separate DBOS spike (`3.2s` / `ARCH-P2-SPIKE`), 2-3 d, no dependencies, in parallel with `3.2a` | `epics.md:L401-413` (`Story 3.2s`, 8 Go/No-Go criteria); `sprint-status.yaml:L56` (`3-2s-...: ready-for-dev`) & `L221-232` (`ARCH-P2-SPIKE`, `depends_on: []`) | **COMPLIANT** |
| **C2** | `ARCH-P1.depends_on` contains `ARCH-P2-SPIKE`; `ARCH-P2` does not depend on `ARCH-P1` | `sprint-status.yaml:L237-241` (`ARCH-P1.depends_on: [ARCH-M5, ARCH-P3, ARCH-P4, ARCH-P2-SPIKE]`); `sprint-status.yaml:L253-256` (`ARCH-P2.depends_on: [ARCH-P2-SPIKE, ARCH-M5, ARCH-P4]`) | **COMPLIANT** |
| **C3** | `ARCH-M6.depends_on = [ARCH-P1]` only; `OutboxRelayPort` independent of engine | `sprint-status.yaml:L307-308` (`ARCH-M6.depends_on: [ARCH-P1]`); `epics.md:L393,L432-443` (Dramatiq or DBOS `OutboxRelayPort`); `ARCHITECTURE-SPINE.md:L282,L431` | **COMPLIANT** |
| **C4** | Replacement of homegrown engine documented in `3.2b`; `3.2` (`done`) untouched | `epics.md:L425` (explicit AC in `Story 3.2b`); `git diff -U0 docs/planning-artifacts/epics.md` $\rightarrow$ first modified line `L393` (`0` lines modified on `3.1` `L345-362` and `3.2` `L364-381`) | **COMPLIANT** |
| **C5** | `ARCH-M2-EXTRACT` + `ARCH-M10` (`lite`/`standard`/`full` profiles) | `sprint-status.yaml:L349-372` (`ARCH-M2-EXTRACT` L349 & `ARCH-M10` L360) | **COMPLIANT** |
| **C6** | SQLAlchemy duplicate deleted and merged into `ARCH-P1`; `0` remaining references in active artifacts | `sprint-status.yaml:L233-248` (consolidated `ARCH-P1`, `"arch_01_present": false`); `0` occurrences in `sprint-status.yaml`, `epics.md`, `ARCHITECTURE-SPINE.md`, and `sprint-change-proposal-2026-10-27.md` | **COMPLIANT** |
| **C7** | `3.2d` in parallel with `3.2b` and `3.2c`; `3.3` depends on `3.2c` and `3.2d` | `epics.md:L451-460` (`Story 3.2d` right after `3.2a`) & `L468-475` (`Story 3.3` after `3.2c` AND `3.2d`); `sprint-status.yaml:L318-323` (`ARCH-P8.depends_on: [ARCH-P3, ARCH-M3]`) | **COMPLIANT** |
| **C8** | `0` Rust/Cedar mentions in the spine outside `Deferred` | `grep -niE "rust\|cedar\|cargo\|pyo3" docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` $\rightarrow$ only `L445` (`Deferred #7`) | **COMPLIANT** |
| **Q2** | Outbox independent of engine | `ARCHITECTURE-SPINE.md:L282,L431`; `epics.md:L432-443`; `sprint-status.yaml:L303-315` | **COMPLIANT** |
| **Q5** | No Rust in MVP, only `ARCH-RUST-DEFERRED` (P3) | `ARCHITECTURE-SPINE.md:L445` (`Deferred #7`); `sprint-status.yaml:L336-348` (`ARCH-RUST-DEFERRED`, `priority: P3`) | **COMPLIANT** |

### Mandatory Automated Check Results
1. **`lint_spine.py`**: `{"ok": true, "spine": "ARCHITECTURE-SPINE.md", "total_findings": 0, "by_severity": {}, "findings": []}`.
2. **`sprint_plan.py validate`**: `{"ok": true, "action": "validate", "status_file": "docs/implementation-artifacts/sprint-status.yaml", "valid": true, "problems": [], "legacy_mapped": []}` (`in_sync: true`, `34` stories, `2` `ready-for-dev` stories: `3.2a` and `3.2s`).
3. **`git diff --stat`**: only `docs/planning-artifacts/sprint-change-proposal-2026-10-27.md`, `docs/planning-artifacts/epics.md`, `docs/implementation-artifacts/sprint-status.yaml`, and `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` are modified (`4 files changed`).
4. **Integrity of `done` stories (`Story 3.1` and `Story 3.2`)**: `0` modified lines (`git diff` starts at `epics.md:L393`).
5. **Acyclic verification of the `depends_on` DAG**: `{"ok": true, "action_items_count": 22, "arch_01_present": false, "missing_story_refs": [], "missing_deps": [], "cycles": []}`.

---

## 8. Amendment A2 — 28/10/2026: Agnostic Core and Business Packs, Single Connector Interface, Real Step Execution, and Error Taxonomy

- **Trigger**: [`architecture-decoupling-audit-2026-10-28.md`](research/architecture-decoupling-audit-2026-10-28.md) (decoupling score **2/5**, leaks `L1..L11`, risks `K1..K9`, plan `P0-1..P2-2`).
- **Authors**: Winston (Architect) & John (PM) — `bmad-correct-course` (*Batch* mode).
- **Verified codebase**: `main` @ `8678266` (`3.2c`), `3.2b` = `fb7d460`.
- **Decisions not reopened**: `Q1 = 1A`, `Q2 = 2A`, `Q3 = 3A`, `Q4 = 4A`, `Q5` (no Rust in MVP), modular monolith `AD-19` (no microservices).
- **Status**: **VALIDATED & APPLIED on 28/10/2026 by Romain (options Q-A2-1 and Q-A2-2 selected — verified in Step 5: COMPLIANT)**.

### 8.1 Problem Summary (`Checklist §1`, §5.1)

- **Category**: *technical limitation discovered during implementation* + *delivered approach non-compliant* (`3.2b` gap).
- **Statement**: ORCIA positions itself as an **agnostic** orchestration platform (Core), yet SDLC vocabulary (code, documentation, Jira, Confluence, Git, BMAD) is hardcoded in the kernel, workflow model, validator, and engine. The list of source types is closed and duplicated in 5 places in the code and 4 SQL constraints. Finally, **no step executes real work**: both engines produce simulated or hardcoded content.
- **Consequence**: a non-IT vertical (Finance, Legal, MRO) is currently impossible without modifying the Core, and adding a connector (`sap://`) costs roughly 15 files and 4 migrations (audit §2.1). Stories `3.3+` (Assistant, Gates, Autonomy) would be built on an engine that executes nothing.

#### 8.1.1 Step 0 — Verification of Audit Findings (Evidence at commit `8678266`)

| # | Audit Finding | Verdict | Evidence (`file:line` / command) |
|---|---|---|---|
| K3-a | `engine.py:L258-L275` produces a simulated deliverable | **CONFIRMED** | `orchestration/engine.py:L258-275`: fake `draft_payload` (`artifact` / `adr` / `report`) and demo text `"Confluence (seuil 500€) vs git://core-engine (350€)"` |
| K3-b | `_internal/dbos_engine.py:L231-L251` writes hardcoded content | **CONFIRMED** | `@DBOS.step()` `_execute_durable_step` (`L231-252`) writes the hardcoded artifact `{"engine": "dbos-transact-pg18"}` (`L244-247`), without calling an executor |
| K3-c | Global `_ACTIVE_ENGINE` + private DBOS API | **CONFIRMED** | `dbos_engine.py:L26` (`_ACTIVE_ENGINE`, `global` at `L81`, `L110`), `L105` `DBOS._recover_pending_workflows()`; also `_internal/dbos_spike.py:L261` |
| K3-d | Neither engine wired in `dependencies.py` | **CONFIRMED, with clarification** | `DbosDurableWorkflowEngine`: 0 references in `apps/` (only importer: `_internal/__init__.py`). `dependencies.py:L28-L76` wires `build_default_orchestration_setup_service()`, hence `WorkflowOrchestrationSetupService.engine = DurableOrchestrationEngine` (**in-memory simulated engine**, `run_lock_service.py:L100`). The worker `apps/worker/.../dbos_workflow_runner.py` wraps this simulated engine inside a `@DBOS.workflow()` (`svc.engine.execute_step`). **The API/worker path therefore runs the simulated engine.** |
| L1 | SDLC vocabulary in the kernel | **CONFIRMED** | `orcia_kernel/enums.py:L57-58` (`BUG_CODE_SUSPECTED`, `DOC_OBSOLETE_SUSPECTED` in `MemlogMarkerType`) |
| L2-L3 | SDLC mode and attributes on the model | **CONFIRMED** | `orchestration/models.py:L22` (`WorkflowEngineeringMode = Literal["standard","brownfield_bootstrap"]`), `L71-73` (`declares_intention`, `writes_code`, `reverse_doc_from_code`) |
| L4 | FR-13 rule in the validator | **CONFIRMED** | `orchestration/yaml_validator.py:L158-185` |
| L5-L6 | SDLC markers fabricated by the engine | **CONFIRMED** | `orchestration/engine.py:L349-388` (`_build_fast_path_markers`, `run_background_fast_path_audit`) |
| L1-L6 (baseline) | Acceptance grep | **33 occurrences across 7 files** | `grep -rnIiE "writes_code\|BUG_CODE\|DOC_OBSOLETE\|brownfield\|confluence\|git://\|jira" packages/orcia-kernel packages/orcia-core/src/orcia_core/orchestration \| wc -l` → `33` (`enums.py`, `models.py`, `yaml_validator.py`, `seeds.py`, `yaml_loader.py`, `engine.py`, `errors.py`) |
| K2 | Closed and duplicated source types | **CONFIRMED** | `catalog/cas_resolver.py:L24` (`ALLOWED_SCHEMES`) + 4 `Literal` definitions: `catalog/models.py:L14`, `permissions/models.py:L23`, `permissions/broker_models.py:L16`, `rag/models.py:L57`; SQL `CHECK` constraints: `0002:L97-98`, `0002:L174`, `0004:L24-25`, `0004:L60-61`; `0004:L72` `jira_request_url NOT NULL` (L10) |
| Imports | `import orcia_core.orchestration` loads `catalog.bmad_adapter` and `permissions.broker` | **CONFIRMED** | `.venv/bin/python -c "import sys, orcia_core.orchestration; …"` → 43 `orcia_core.*` modules loaded, including `orcia_core.catalog.bmad_adapter` and `orcia_core.permissions.broker` (no `dbos` / `sqlalchemy` / `litellm` loaded); `.venv/bin/lint-imports` → 3 KEPT contracts |

#### 8.1.2 GitNexus Impact Analysis (`repo: "ORCIA"`, `direction: "upstream"`, index refreshed on 28/10)

| Symbol | Risk | Direct (`d=1`) / total | Notes |
|---|---|---|---|
| `parse_federated_uri` (`catalog/cas_resolver.py`) | 🔴 **CRITICAL** | 5 / 11 · **7 processes**, 4 modules (`Catalog`, `Orchestration`, `Permissions`, `Routers`) | Affected processes: `import_bmad_skill_pack`, `resolve_effective_workflow`, `instantiate_workflow_run` (API and `run_lock_service`), `import_from_archive_bytes`, `build_default_orchestration_setup_service`, `build_default_federated_catalog_service`. **Mitigation**: `orcia.connectors` registry introduced *behind* the existing signature of `parse_federated_uri` (strict compatibility), conformance kit executed on the 5 current schemes **before** removing `ALLOWED_SCHEMES`. |
| `WorkflowStepSpec` (`orchestration/models.py`) | 🟠 MEDIUM | 8 / 10 | SDLC fields exposed by the API (`routers/orchestration.py:L92-94`) and generated SDK. **Mitigation**: *Expand → Contract* at the Pydantic schema level (add `tags` / `policies`, deprecate the 3 booleans and translate them via the pack, then remove) and regenerate the SDK (0-diff, **after** delivery of `3.2d`). |
| `DurableOrchestrationEngine` | LOW per graph, **underestimated** | 2 / 3 | The graph does not see dynamic `svc.engine.*` calls: `routers/blackboard_and_engine.py` (11 calls) and `dbos_workflow_runner.py` (2), plus 8 test files. Actual risk assessed as **MEDIUM**. |
| `DbosDurableWorkflowEngine` | LOW | 1 / 1 | Unwired (code unreachable in production). |
| `WorkflowOrchestrationSetupService` | LOW | 3 / 3 | Engine injection point to be replaced. |
| `MemlogMarkerType` (`orcia_kernel/enums.py`) | ⚪ **UNKNOWN**, verified by text search | — | 5 files: `orcia_kernel/enums.py`, `orcia_kernel/__init__.py`, `blackboard/models.py`, `blackboard/__init__.py`, `apps/api/.../schemas/blackboard.py` (OpenAPI contract). |

> [!WARNING]
> **`CRITICAL` Risk** on `parse_federated_uri` (P0-2): 7 execution flows pass through this point. Moving to the connector registry must preserve the signature and be covered by non-regression tests for all 7 flows **before** any code removal.

### 8.2 Observed Delivery Gaps

| Gap | Story (`done`, not reopened) | Finding | Follow-up |
|---|---|---|---|
| **EC-1** — "DBOS engine" delivered without real execution | `3.2b` (`fb7d460`) | The commit announces a "DBOS engine", but: (1) the durable step writes hardcoded content (`dbos_engine.py:L244-247`); (2) `DbosDurableWorkflowEngine` is wired neither in the API nor in the worker; (3) AC `C4` of `3.2b` ("in-memory `DurableOrchestrationEngine` deleted, 0 dead code", `epics.md:L425`) **is not satisfied**: `engine.py` (438 lines) remains the engine actually invoked; (4) private API `DBOS._recover_pending_workflows()` and global state `_ACTIVE_ENGINE`. | Fully addressed in **`Story 3.2f`** (P0-3). `3.2b` remains `done` and is not modified. |
| **EC-2** — Insufficient DoD | Process | Engine unit tests pass without any real run traversing the API. | New `action_item` **`PROC-01`**: strengthened *Definition of Done*, requiring a real end-to-end run via the API (instantiation → execution → pause → restart → resume, 0 simulated content) for any story touching the engine. |

### 8.3 Positioning and PRD (`Checklist §3.1`)

**"Agnostic Core and Business Packs" Principle**: the ORCIA Core (kernel, orchestration, blackboard, catalog, permissions, audit_finops, identity, bootstrap) contains **no domain vocabulary**. SDLC becomes **the first pack** (`packages/orcia-pack-sdlc`), installed by default in the MVP but uninstallable. FR-13 remains **in force for SDLC**, but is carried by the pack (`orcia.workflow_policies` plugin) rather than the Core validator. The MVP goal (full SDLC cycle, UJ-1 to UJ-12) is **unchanged**.

Proposed additions to `prd.md` §10 (old → new):

| Requirement | Old | New (proposed) |
|---|---|---|
| **NFR-EXT-1** (new, §10.4 "Extensibility & Isolation") | — | "A new source or action connector is added **without modifying any Core file**, in **< 150 lines** (excluding tests) and in **< ½ day**, via the `orcia.connectors` registry, and passes the `ConnectorPort` conformance kit." |
| **NFR-ISO-1** (new, §10.4) | — | "The Core runs **without the SDLC pack**: a non-IT workflow (Finance, 'Invoice Reconciliation') with a fake ERP connector runs in CI with `orcia-pack-sdlc` uninstalled (`core-without-sdlc` job)." |
| **NFR-SEC-4** (§10.1) | Absent from PRD. **Note**: `epics.md:L62` already defines `NFR-SEC-4` ("Protection of Federated Passthrough Tokens", AES-256-GCM, `AD-6`). | **Proposal**: **extend** existing `NFR-SEC-4` without changing its identifier, and record it in the PRD: "**Protection of Secrets and Federated Tokens**: (a) Passthrough tokens encrypted with AES-256-GCM (unchanged); (b) **no secret** may appear in tables (`dbos.*`, `audit_ledger`, `domain_events_outbox`, `step_executions`) or logs, verified by the **canary secret test**; (c) secrets only circulate as a non-serializable `SecretRef` resolved by `SecretProviderPort`." (see open question Q-A2-1) |
| **FR-13** | Rule enforced "by the engine" | Text unchanged. Traceability note added: "Carried by the `orcia-pack-sdlc` pack (`orcia.workflow_policies` plugin, `AD-20`). Active whenever the pack is installed, on any workflow tagged `sdlc.*`." The terms `mode: brownfield_bootstrap` and `writes_code` become pack `tags` and `policies`. |

### 8.4 Impact on Epics and Stories (`Checklist §2`)

- **Epic 3**: remains achievable, with the addition of two intermediate stories `3.2e` and `3.2f` (§8.5). P2-2 (`core-without-sdlc`) becomes an acceptance criterion of Epic 3.
- **No epic made obsolete, no new epic.** The `done` stories (`3.1`, `3.2`, `3.2a`, `3.2s`, `3.2b`, `3.2c`) and `3.2d` (in progress) are **not** modified.
- **Adjusted future stories** (dependency + acceptance criterion, applied in Step 3):

| Story | New Dependency | Acceptance Criterion Adjustment |
|---|---|---|
| `3.3` Assistant | `3.2c`, `3.2d` **and `3.2f`** | Workflows composed by the Assistant execute via real `orcia.step_executors` executors. Injected context flows through `ContextSourcePort` (`DEC-CTX-01`). No SDLC vocabulary in the Core Assistant: SDLC templates are provided by the pack. |
| `4.1` / `4.1a` Sandbox | `3.2f` | Deterministic Gates are a `SKILL` executor from the registry. Sandbox errors are classified per the `AD-12` taxonomy (timeout `UpstreamTimeoutError`, violation `PolicyDeniedError`). |
| `4.2` Agentic Gates / PII | `3.2f` | LLM calls go through `ConnectorInvoker` (retries, `Retry-After`, budget). The canary secret test and structlog masking are delivered with `DEC-SEC-01`. |
| `4.4` Jira / MCP Actions | `3.2e` | Jira is a **`ConnectorPort` adapter in the SDLC pack** (`invoke(…, idempotency_key)`). Access requests go through `AccessRequestChannelPort` (`DEC-ACC-01`). The MCP server remains out-of-process (`Q3 = 3A`). |
| `5.1` Claim / Locks | `3.2f` | `ResourceLeasePort` resource leases (PostgreSQL lease + fencing token) complement the Redis presence lock (`DEC-CONC-01`). |
| `7.1` to `7.4` Autonomy | `3.2f` | Autonomous actions go through `ConnectorInvoker` (per-connector circuit breaker, idempotency). `7.3`: the FR-13 rule (remediation intent) is enforced by the SDLC pack policy. No autonomous action uses a plaintext secret (`NFR-SEC-4`). |

### 8.5 Recommended Approach (`Checklist §4`) and `3.2e` / `3.2f` Split

- **Option 1, direct adjustment (new stories in Epic 3)**: **selected**. High effort (13 to 16 days), medium risk, MVP preserved.
- **Option 2, rollback of `3.2b`**: **not viable**. Reopening a `done` story is forbidden, and `3.2b`'s SQLAlchemy persistence, SeaweedFS, and OpenTelemetry remain valid.
- **Option 3, MVP scope reduction**: **unnecessary**. Functional scope is unchanged; only where SDLC code lives changes.

**Justified split**: at 13 to 16 days, the work exceeds a 10-business-day sprint. It is split along the natural boundary between "*structure*" and "*execution*":

| Story | Content | Effort | Depends on |
|---|---|---|---|
| **`3.2e`** — Core and SDLC pack separation, single connector interface | **P0-1** (3–4 d) + **P0-2** (4–5 d) + **`DEC-SEED-01`** in Step 0 (0.5 d) | **7.5 to 9.5 d** | `3.2c` (done); parallelizable with `3.2d` |
| **`3.2f`** — Real step execution, error taxonomy, and vertical proof | **P0-3** (4–5 d) + **P0-4** (2 d) + **P2-2** (1–2 d) + **EC-1** gap follow-up | **7 to 9 d** | `3.2e` |

Reasons for this split:
1. P0-3 (executors) requires an engine already stripped of SDLC vocabulary (P0-1).
2. P0-4 (`ConnectorInvoker`) requires `ConnectorPort` (P0-2).
3. The `core-without-sdlc` proof requires real execution (P0-3).
4. Each story delivers independently verifiable value: `3.2e` allows adding `sap://` without touching the Core; `3.2f` enables a real end-to-end run.

#### 8.5.1 Story 3.2e — Scope and Acceptance Criteria

| Block | Content |
|---|---|
| **Step 0 (`DEC-SEED-01`)** | Demo data from `rag/__init__.py:L49-95` and `orchestration/seeds.py:L29-158` moved to `bootstrap/seeder.py` (idempotent upserts) or to `tests/fixtures/`. |
| **P0-1 SDLC Pack** | Creation of `packages/orcia-pack-sdlc` (5th package of the `uv` workspace). `writes_code`, `declares_intention`, `reverse_doc_from_code`, and `mode` become generic `tags` / `policies` on `WorkflowStepSpec` (*Expand → Contract* on the Pydantic schema and API). FR-13 becomes an `orcia.workflow_policies` plugin. `MemlogMarkerType` becomes a namespaced string (`sdlc.bug_code_suspected`…), validated by a marker registry. `bmad_adapter`, code and Jira RAG regimes, doc-vs-code audit, and the tripartite graph move into the pack. Demo strings are removed from the engine. |
| **P0-2 `ConnectorPort`** | `orcia_kernel.ports.ConnectorPort` (`capabilities()`, `fetch(uri)`, `invoke(action, payload, idempotency_key)`, `health()`, `map_error(exc)`). `orcia.connectors` registry (entry points, `Q3 = 3A`) **wired** into `FederatedUriResolver` / `parse_federated_uri` (signature unchanged). **Single source of truth** for source types (removal of `ALLOWED_SCHEMES` and the 4 `Literal` definitions). Migrations **`0013` (Expand)**: `connector_schemes` table, *seed* of the 5 current schemes, `NOT VALID` then `VALIDATE` foreign keys; **`0014` (Contract)**: removal of the 4 `CHECK` constraints (`0002:L97-98`, `L174`; `0004:L24-25`, `L60-61`) with tested `downgrade()`. No existing revision is modified. Conformance kit `tests/conformance/connector_port/`. |

Acceptance criteria (testable):
- **AC-E1**: new `import-linter` contract "`orcia_kernel` and `orcia_core` never import `orcia_pack_sdlc`" → `lint-imports` 4 contracts KEPT.
- **AC-E2**: `grep -rnIiE "writes_code|BUG_CODE|DOC_OBSOLETE|brownfield|confluence|git://|jira" packages/orcia-kernel packages/orcia-core/src/orcia_core/orchestration` → **0 lines** (current baseline: 33).
- **AC-E3**: fake `sap://` connector (`tests/fixtures/plugins/orcia_connector_sap_fake/`) added **without modifying any Core file** (`git diff --stat packages/orcia-kernel packages/orcia-core` empty), **< 150 lines** (`wc -l`), passing the conformance kit.
- **AC-E4**: the 7 GitNexus flows passing through `parse_federated_uri` remain green (non-regression).
- **AC-E5**: migrations `0013` / `0014` tested in `upgrade` / `downgrade` on `testcontainers` PG18 **with existing data** (pre-existing rows in `workspace_datasources`, `user_passthrough_credentials`, `permission_broker_policies`, and `permission_broker_tickets` preserved).
- **AC-E6**: the API maintains compatibility during *Expand* (deprecated fields accepted and translated into `tags`); SDK regenerated with 0-diff after `3.2d` delivery.
- **AC-E7**: coverage ≥ 90% and all 5 test layers (`AD-17`).

#### 8.5.2 Story 3.2f — Scope and Acceptance Criteria

| Block | Content |
|---|---|
| **P0-3 Real Execution** | `orcia.step_executors` registry (`AGENT`, `SKILL`, `SUB_WORKFLOW`, `HUMAN_TASK`, `HTTP_ACTION`). The `@DBOS.step()` step calls the resolved executor. Removal of the simulated engine (in-memory `DurableOrchestrationEngine`, fake `draft_payload`); its tests (`tests/unit/test_durable_orchestration_and_blackboard.py`) are carried over as non-regression tests on the real engine. Removal of `_ACTIVE_ENGINE` (explicit injection by the Composition Root) and of the `DBOS._recover_pending_workflows()` call (public `DBOS.launch()` API only). Wiring in `apps/api/.../dependencies.py` (`lifespan`) and `apps/worker`. **Addresses gap EC-1.** |
| **P0-4 Errors and Retries** | In `orcia_kernel.errors`: `TransientInfraError(retry_after_s)`, `RateLimitedError`, `UpstreamTimeoutError`, `FunctionalConnectorError`, `PolicyDeniedError`, `PermanentInfraError`. `ConnectorInvoker` executed as a DBOS durable step: retries only on transient errors (exponential backoff with jitter), honors `Retry-After`, per-connector circuit breaker, forwards `idempotency_key`, retry cap charged against `AD-12` budget. |
| **P2-2 Vertical Proof** | Finance "Invoice Reconciliation" workflow with a fake ERP connector, executed in CI **without the SDLC pack** (`core-without-sdlc` job). |

Acceptance criteria (testable):
- **AC-F1**: **real** end-to-end run via the API (`POST /runs` → execution → `HUMAN_TASK` pause → process stop → restart → resume), with zero simulated content (`grep -rn "simulated\|draft_payload = {" orchestration/` → 0); compliant with `PROC-01`.
- **AC-F2**: `grep -rn "_recover_pending_workflows\|_ACTIVE_ENGINE" packages apps` → 0 lines.
- **AC-F3**: 429 error with `Retry-After: 2` → retries after at least 2 s, then succeeds; functional error (business 4xx) → **0 retries** and transition to `WAITING_FOR_HUMAN_ARBITRATION`; circuit breaker **opens after N consecutive failures** (N configurable), then half-open.
- **AC-F4**: idempotency, i.e., a DBOS retry of an `invoke` creates **zero duplicate** external effects, `audit_ledger` rows, or `domain_events_outbox` rows.
- **AC-F5**: CI job **`core-without-sdlc`** green (`uv pip uninstall orcia-pack-sdlc` then run the Finance workflow).
- **AC-F6**: coverage ≥ 90% and all 5 test layers (`AD-17`); Tech Lead report `3-2f-…` documenting EC-1 closure.

### 8.6 P1, P2, and Process Action Items (Attached to Existing Stories)

| ID | Title | Attachment (`story_ref`) | `depends_on` | `ad_ref` | Priority |
|---|---|---|---|---|---|
| **`DEC-SEC-01`** | Non-serializable `SecretRef`, `SecretProviderPort` (**linked to `SEC-03`**, which provides the Vault / Infisical adapter), structlog masking (`observability/logging.py:L153-157`), allowlist for outbox and audit, **canary secret test** (`dbos.*`, `audit_ledger`, `domain_events_outbox`, `step_executions`, logs), removal of default `api_key="sk-orcia-local"` (`bootstrap/_internal/litellm_adapter.py:L31`) | `4.2` | `3.2e`, `3.2f` | `AD-6`, `AD-12` | P1 |
| **`DEC-ACC-01`** | `AccessRequestChannelPort` (Jira becomes an SDLC pack adapter); `jira_request_url` replaced by generic `request_url` (*Expand → Contract*: new column + SQL backfill, then removal in a later revision) | `4.4` | `3.2e` | `AD-6`, `AD-20` | P1 |
| **`DEC-CONC-01`** | `ResourceLeasePort` (PostgreSQL lease + fencing token), DBOS queues per resource class, canonical acquisition order, expiration timeouts, parent-child cyclic wait detection | `5.1` | `3.2f` | `AD-4` | P1 |
| **`DEC-CTX-01`** | `ContextSourcePort` (JSON, CAS, document), `VectorStorePort`, indexing regimes as `orcia.indexers` plugins | `3.3` | `3.2e` | `AD-8`, `AD-20` | P1 |
| **`DEC-SEED-01`** | Demo data moved out of `rag/__init__.py` and `orchestration/seeds.py` to `bootstrap` or fixtures | `3.2e` (Step 0) | — | `AD-20` | P2 |
| **`PROC-01`** | Strengthened *Definition of Done*: real end-to-end run via the API required for any story touching the engine | Process (`3.2f` is the first application) | — | `AD-17` | P1 |

### 8.7 Target Scheduling and Timeline (`Checklist §2.5`, §5.4)

```
3.2c (done) ─> 3.2e (Core / SDLC pack, ConnectorPort) ─> 3.2f (real execution, errors, core-without-sdlc) ─┬─> 3.3 ─> 3.4 ─> 3.5 ─> Epic 4 …
3.2d (in progress, in parallel, unimpacted) ───────────────────────────────────────────────────────────────┘
```

```mermaid
flowchart LR
    S32C["3.2c (done)"] --> S32E["3.2e: SDLC pack + ConnectorPort\n(7.5–9.5 d)"]
    S32E --> S32F["3.2f: real execution + errors\n+ core-without-sdlc (7–9 d)"]
    S32D["3.2d (in progress, parallel)"] --> S33["3.3 Assistant"]
    S32F --> S33
    S32F --> E4["Epic 4 (4.1, 4.2)"]
    S32E --> S44["4.4 (Jira = adapter)"]
    S32F --> S51["5.1 (leases)"]
    S32F --> E7["Epic 7"]
```

- **Schedule impact**: the critical path before `3.3` extends by **14.5 to 18.5 business days**, i.e., roughly 1.5 to 2 sprints. `3.2d` remains in parallel.
- **Risks and mitigations**:
  1. **`CHECK` migration on existing data**: *Expand* with `NOT VALID` then `VALIDATE` foreign key (no long lock), pre-seeding of the 5 schemes, test with real data (AC-E5), `downgrade` restoring `CHECK` constraints.
  2. **Migration of simulated engine tests**: upfront inventory of assertions in `test_durable_orchestration_and_blackboard.py` and the 8 test files calling `engine.*`; only assertions on fake content are replaced, using deterministic test executors (`DeterministicCassetteLLM`).
  3. **`parse_federated_uri` CRITICAL**: signature unchanged and non-regression across all 7 flows (AC-E4).
  4. **Conflict with `3.2d`**: the OpenAPI SDK is regenerated only after `3.2d` delivery; `3.2e` touches neither `apps/web` nor `packages/api-client` before that date.

### 8.8 Impact on Other Artifacts (`Checklist §3.2–3.4`)

- **Architecture (Step 2)**:
  - **AD-20** "Agnostic Core and Business Packs";
  - amendments AD-5 (`connector_schemes`), AD-12 (taxonomy, `ConnectorInvoker`), AD-13 and AD-2 (real executors, no global state or private DBOS API), AD-6 (`SecretRef`, `SecretProviderPort`, generic access channel), AD-4 (leases and fencing), AD-19 (contract on the SDLC pack);
  - capabilities table, with FR-13 attached to `orcia-pack-sdlc`;
  - `architecture.md` ERD: `connector_schemes` table.
- **UX**: no impact on `DESIGN.md` or `EXPERIENCE.md` (N/A).
- **CI**: new `core-without-sdlc` job, 4th `import-linter` contract, connector conformance kit.

### 8.9 Handoff (`Checklist §5.5`)

- **Scope**: **Major** (PRD, architecture, epics).
- **PM and Architect (Winston, John)**: Steps 2 to 4 after validation of this amendment.
- **Dev (Amelia, `bmad-build`)**: `3.2e`, as soon as capacity allows (in parallel with `3.2d`), then `3.2f`.
- **Success criterion**: §9 verification (Step 5) COMPLIANT.

### 8.10 Open Questions to Decide Upon Validation

- **Q-A2-1 (`NFR-SEC-4` identifier)**: the ID `NFR-SEC-4` already exists in `epics.md` (Passthrough tokens). **Recommended**: extend this requirement (same ID) with the clause "no secret in tables and logs, canary secret test". Alternative: create `NFR-SEC-5`.
- **Q-A2-2 (split)**: **recommended** `3.2e` + `3.2f` (§8.5). Alternative: a single 13-to-16-day story `3.2e`.

### 8.11 `bmad-correct-course` Checklist Status

| Section | Status |
|---|---|
| §1 Trigger and evidence | [x] Done (§8.1, §8.1.1) |
| §2 Impact on epics | [x] Done (§8.4, §8.7; Stories `3.2e` and `3.2f` created) |
| §3.1 PRD · §3.2 Architecture · §3.3 UX · §3.4 Other | [x] · [x] · [N/A] · [x] (§8.3, §8.8) |
| §4 Options | [x] Option 1 selected (§8.5; `3.2e` + `3.2f` split) |
| §5 Proposal components | [x] (§8.1 to §8.9) |
| §6.3 User validation | [x] Validated on 28/10/2026 by Romain (options `Q-A2-1` and `Q-A2-2` selected) |
| §6.4 `sprint-status.yaml` | [x] Applied (Stories `3.2e` and `3.2f` in backlog; action items `DEC-P0-*`, `DEC-*`, `PROC-01` created) |

---

## 9. Amendment A2 Verification (`bmad-review` — Step 5)

Final verification of Amendment A2 is conducted per the `bmad-review` protocol through the **`verification-gaps`** and **`structure`** lenses, applied across all artifacts modified during Steps 1 to 4: `ARCHITECTURE-SPINE.md`, `.memlog.md`, `architecture.md`, `prd.md`, `epics.md`, `sprint-status.yaml`, and this proposal.

### 9.1 Exhaustive Traceability Matrix (28/10/2026 Audit $\rightarrow$ Plan & Specifications)

No blank cells. Every audit finding (`architecture-decoupling-audit-2026-10-28.md`), every remediation plan action, every checklist item, and the observed delivery gaps are backed by a reasoned decision and a verifiable contractual attachment.

| Audit Item | Description | Decision | Associated AD | Story / action_item | Verifiable Acceptance Criterion | Evidence `file:line` |
|---|---|---|---|---|---|---|
| **L1** | `MemlogMarkerType` contains `BUG_CODE_SUSPECTED` and `DOC_OBSOLETE_SUSPECTED` (SDLC vocabulary in kernel) | **Accepted** (Agnostic Core) | `AD-13`, `AD-20` | `Story 3.2e` (P0-1) | `AC-E2`: namespaced markers validated by registry (`sdlc.*` in SDLC pack) | `packages/orcia-kernel/src/orcia_kernel/enums.py:L57-58` |
| **L2** | `WorkflowEngineeringMode = Literal["standard", "brownfield_bootstrap"]` in Core model | **Accepted** (Agnostic Core) | `AD-20` | `Story 3.2e` (P0-1) | `AC-E2`: engineering mode moved to workflow tag in SDLC pack | `packages/orcia-core/src/orcia_core/orchestration/models.py:L22` |
| **L3** | `WorkflowStepSpec` carries `declares_intention`, `writes_code`, `reverse_doc_from_code` | **Accepted** (Agnostic Core) | `AD-20` | `Story 3.2e` (P0-1) | `AC-E2`: attributes replaced by generic namespaced `tags` / `policies` | `packages/orcia-core/src/orcia_core/orchestration/models.py:L71-73` |
| **L4** | Hardcoded `FR-13` rule ("intention $\rightarrow$ code") and `brownfield_bootstrap` restriction in Core validator | **Accepted** (Agnostic Core) | `AD-20` | `Story 3.2e` (P0-1) | `AC-E2`: rule moved to `orcia.workflow_policies` plugin of SDLC pack | `packages/orcia-core/src/orcia_core/orchestration/yaml_validator.py:L158-185` |
| **L5** | Execution with simulated deliverable (`draft_payload`) and demo text in engine | **Accepted** (Real execution) | `AD-2`, `AD-20` | `Story 3.2f` (P0-3) | `AC-F1`, `AC-F2`: fake `draft_payload` removed, real `orcia.step_executors` executors | `packages/orcia-core/src/orcia_core/orchestration/engine.py:L258-275` |
| **L6** | SDLC markers fabricated by the engine (`_build_fast_path_markers`) | **Accepted** (Real execution) | `AD-13`, `AD-20` | `Story 3.2f` (P0-3) | `AC-F2`: simulated engine deleted, doc audit moved to SDLC pack | `packages/orcia-core/src/orcia_core/orchestration/engine.py:L349-388` |
| **L7** | Demo workflows `claims-engineering-delivery` in `orchestration/seeds.py` | **Accepted** (Step 0) | `AD-20` | `Story 3.2e` (`DEC-SEED-01`) | `AC-E0`: moved to `bootstrap/seeder.py` or `tests/fixtures/` | `packages/orcia-core/src/orcia_core/orchestration/seeds.py:L29-158` |
| **L8** | Demo data (`ws-claims-alpha`, `ds-jira-claims`) in `rag/__init__.py` | **Accepted** (Step 0) | `AD-20` | `Story 3.2e` (`DEC-SEED-01`) | `AC-E0`: `__init__.py` cleaned of all demo data | `packages/orcia-core/src/orcia_core/rag/__init__.py:L49-95` |
| **L9** | Closed indexing modes (`CODE_AST_GRAPH`…) and schemas coupled to code/Jira | **Accepted** (Core Extension) | `AD-8`, `AD-20` | `Story 3.3` (`DEC-CTX-01`) / `Story 3.2e` | `AC-E1`: code/Jira regimes in SDLC pack, `ContextSourcePort` and `VectorStorePort` | `packages/orcia-core/src/orcia_core/rag/models.py:L11-15, L57, L155` |
| **L10** | Access request channel coupled to Jira (`jira_request_url NOT NULL`) | **Accepted** (Generalization) | `AD-6`, `AD-20` | `Story 4.4` (`DEC-ACC-01`) | `DEC-ACC-01`: `AccessRequestChannelPort` and generic `request_url` column | `packages/orcia-core/src/orcia_core/permissions/broker.py:L202-209`, migration `0004:L72` |
| **L11** | BMAD format (`SKILL.md`) hardcoded in Core catalog | **Accepted** (SDLC Pack) | `AD-20` | `Story 3.2e` (P0-1) | `AC-E1`: BMAD adapter moved into `packages/orcia-pack-sdlc` | `packages/orcia-core/src/orcia_core/catalog/models.py:L16`, `catalog/bmad_adapter.py` |
| **K1** | Risk of SDLC vocabulary in kernel, model, validator, engine (L1-L6) | **Accepted** | `AD-20` | `Story 3.2e` (`DEC-P0-CORE`) | `AC-E1`, `AC-E2`: vocabulary grep = 0, `lint-imports` 4 contracts KEPT | Audit diagnostic §2.1 |
| **K2** | Risk of closed schemes duplicated in 5 places and 4 SQL `CHECK` constraints | **Accepted** | `AD-5`, `AD-20` | `Story 3.2e` (P0-2) | `AC-E3`, `AC-E4`, `AC-E5`: `connector_schemes` table, migrations `0013`/`0014`, `ConnectorPort` | Audit diagnostic §2.1 |
| **K3** | Risk of no real execution, two engines, hardcoded step, private API | **Accepted** | `AD-2`, `AD-13`, `AD-20` | `Story 3.2f` (`DEC-P0-EXEC`, `PROC-01`) | `AC-F1`, `AC-F2`: `DbosDurableWorkflowEngine` wired, real executors, pause/resume | Audit diagnostic §2.2 |
| **K4** | Risk of missing common error taxonomy and retries | **Accepted** | `AD-12` | `Story 3.2f` (P0-4) | `AC-F3`, `AC-F4`: `ConnectorInvoker`, 429 retry with `Retry-After`, circuit breaker | Audit diagnostic §2.2 |
| **K5** | Risk of secret leakage, uncontrolled persistence, no `SecretRef` | **Accepted** | `AD-6`, `AD-12` | `Story 4.2` (`DEC-SEC-01` + `SEC-03`) | `DEC-SEC-01`: canary secret test, structlog masking, `SecretRef`, default key removed | Audit diagnostic §2.3 |
| **K6** | Risk of BMAD, Jira, and code RAG embedded in Core | **Accepted** | `AD-20` | `Story 3.2e` (P0-1) / `Story 4.4` | `AC-E1`: extraction to `packages/orcia-pack-sdlc` | Audit diagnostic §2.1 |
| **K7** | Risk of missing leases and fencing on shared resources | **Accepted** | `AD-4` | `Story 5.1` (`DEC-CONC-01`) | `DEC-CONC-01`: `resource_leases` table, `ResourceLeasePort`, fencing token | Audit diagnostic §2.3 |
| **K8** | Risk of missing `ContextSourcePort` and `VectorStorePort` | **Accepted** | `AD-8`, `AD-20` | `Story 3.3` (`DEC-CTX-01`) | `DEC-CTX-01`: abstraction of context sources and vector storage | Audit diagnostic §2.3 |
| **K9** | Risk of demo data in domain source code | **Accepted** | `AD-20` | `Story 3.2e` (`DEC-SEED-01`) | `AC-E0`: moved out to fixtures or `bootstrap/seeder.py` | Audit diagnostic §2.1 |
| **P0-1** | Extraction of the SDLC pack into `packages/orcia-pack-sdlc` | **Accepted** | `AD-19`, `AD-20` | `Story 3.2e` | `AC-E1`, `AC-E2`: 5th `uv` package, 4 `import-linter` contracts, vocabulary grep = 0 | Audit §4.1 |
| **P0-2** | Single `ConnectorPort` interface, `orcia.connectors` registry, `connector_schemes` table | **Accepted** | `AD-5`, `AD-20` | `Story 3.2e` | `AC-E3`, `AC-E4`, `AC-E5`: fake `sap://` connector in < 150 lines without touching Core | Audit §4.2 |
| **P0-3** | Real execution via `orcia.step_executors` and removal of simulated engine | **Accepted** | `AD-2`, `AD-13`, `AD-20` | `Story 3.2f` | `AC-F1`, `AC-F2`: deletion of `DurableOrchestrationEngine`, real DBOS wiring | Audit §4.3 |
| **P0-4** | Error taxonomy and `ConnectorInvoker` (retries, circuit breaker) | **Accepted** | `AD-12` | `Story 3.2f` | `AC-F3`, `AC-F4`: 429 retry honored, 0 retries on business error, no Outbox/Audit duplicates | Audit §4.4 |
| **P1-1** | Robust secret management (`SecretRef`, `SecretProviderPort`, canary secret) | **Accepted** | `AD-6`, `AD-12` | `Story 4.2` (`DEC-SEC-01`, linked to `SEC-03`) | Extended `NFR-SEC-4`: canary secret test (canary absent from tables and logs) | Audit §4.5 |
| **P1-2** | Generic access request flow (`AccessRequestChannelPort`) | **Accepted** | `AD-6`, `AD-20` | `Story 4.4` (`DEC-ACC-01`) | `DEC-ACC-01`: generic `request_url` column (Expand $\rightarrow$ Contract) | Audit §4.6 |
| **P1-3** | Resource leases and fencing (`ResourceLeasePort`) | **Accepted** | `AD-4` | `Story 5.1` (`DEC-CONC-01`) | `DEC-CONC-01`: `resource_leases` table and cyclic wait detection | Audit §4.7 |
| **P1-4** | Generic context and indexing (`ContextSourcePort`, `VectorStorePort`) | **Accepted** | `AD-8`, `AD-20` | `Story 3.3` (`DEC-CTX-01`) | `DEC-CTX-01`: `orcia.indexers` extension point | Audit §4.8 |
| **P2-1** | Removal of demo data | **Accepted** | `AD-20` | `Story 3.2e` (`DEC-SEED-01`, Step 0) | `AC-E0`: 0 demo data in Core domains | Audit §4.9 |
| **P2-2** | Proof on Finance vertical without SDLC pack (`core-without-sdlc`) | **Accepted** | `AD-20`, `NFR-ISO-1` | `Story 3.2f` (`AC-F5`) + Epic 3 Criterion | `AC-F5`: `core-without-sdlc` CI job green | Audit §4.10 |
| **§3.1** | PRD: `NFR-EXT-1`, `NFR-ISO-1`, `NFR-SEC-4` extension, `FR-13` traceability note | **Accepted** | `AD-20`, `AD-6` | `prd.md` §10.1, §10.4; `epics.md` | Requirements formally recorded with quantified criteria (< 150 lines, < ½ d) | `prd.md:L608-612` |
| **§3.2** | Architecture: `AD-20`, amendments AD-2/4/5/6/8/12/13/14/19, SQL tables | **Accepted** | `AD-20` | `ARCHITECTURE-SPINE.md`, `architecture.md` | `lint_spine.py`: 0 findings; 2 tables with UUIDv7 PKs documented | Spine + architecture.md |
| **§3.3** | UX: impact on user interfaces and journeys | **Accepted (N/A)** | N/A | `DESIGN.md`, `EXPERIENCE.md` unchanged | No UI component impacted; Direction C and 11 UX/UI rules preserved | N/A |
| **§3.4** | Other artifacts: CI, tooling, and linter constraints | **Accepted** | `AD-17`, `AD-19` | CI & validation | `core-without-sdlc` job, 4th `import-linter` contract, connector conformance | Proposal §8.8 |
| **EC-1** | Story 3.2b delivery gap (hardcoded DBOS engine, unwired, AC C4 unmet) | **Accepted** (Addressed without reopening) | `AD-2` | `Story 3.2f` | `AC-F1`, `AC-F2`: deletion of `DurableOrchestrationEngine` and real wiring | Commit `fb7d460` |
| **EC-2** | Process gap (insufficient DoD, unit tests without real API run) | **Accepted** (Strengthened DoD) | `AD-17` | `Story 3.2f` (`PROC-01`) | `AC-F1`: mandatory real end-to-end run via API before review | Proposal §8.2 |

---

### 9.2 Automated Check Execution Evidence (Actual Outputs)

All 8 automated checks were run in the project environment (`/home/romain/Documents/Projects/ORCIA`) and confirm the strict validity of the modifications.

#### Check 1 — Architecture Spine Lint (`lint_spine.py`)
```json
{
  "ok": true,
  "spine": "ARCHITECTURE-SPINE.md",
  "total_findings": 0,
  "by_severity": {},
  "findings": []
}
```
*Verdict: 0 architecture convention violations, full compliance.*

#### Check 2 — Sprint Tracking File Validation (`sprint_plan.py validate`)
```json
{"ok": true, "action": "validate", "status_file": "docs/implementation-artifacts/sprint-status.yaml", "valid": true, "problems": [], "legacy_mapped": []}
```
*Verdict: `valid: true`, 0 structural or formatting issues.*

#### Check 3 — Epics $\leftrightarrow$ Sprint Status Synchronization (`sprint_plan.py generate --dry-run`)
```json
{"ok": true, "action": "generate", "status_file": "docs/implementation-artifacts/sprint-status.yaml", "dry_run": true, "fresh": false, "epics": 7, "stories": 36, "counts": {"done": 20, "in-progress": 1, "backlog": 24, "optional": 5}, "generated": "10-25-2026 09:10", "last_updated": "2026-10-28", "warnings": ["unparsed Epic/Story-like heading at docs/planning-artifacts/epics.md:17: # ORCIA - Epic Breakdown", "unparsed Epic/Story-like heading at docs/planning-artifacts/epics.md:138: ## Epic List"], "new_entries": [], "preserved": 50, "changed": 0, "upgraded_from_disk": [], "dropped_orphans": [], "legacy_mapped": [], "illegal": [], "in_sync": true, "explicit_set": []}
```
*Verdict: `in_sync: true`, `new_entries: []`, `dropped_orphans: []`. Keys derived from headings match exactly.*

#### Check 4 — Amendment A2 Global Integrity Check (`scratch/verify_a2.py`)
```
=== 1. Action Items A2 Presence ===
  DEC-P0-CORE: PRESENT (priority=P0, story_ref=3-2e-séparation-core-et-pack-sdlc-orcia-pack-sdlc-interface-de-co)
  DEC-P0-EXEC: PRESENT (priority=P0, story_ref=3-2f-exécution-réelle-des-étapes-orcia-step_executors-taxonomie-d)
  DEC-SEC-01: PRESENT (priority=P1, story_ref=4-2-gates-agentiques-avec-orthogonalité-des-modèles-pseudonymisa)
  DEC-ACC-01: PRESENT (priority=P1, story_ref=4-4-actions-transitions-de-workflows-jira-multi-projets-staged-a)
  DEC-CONC-01: PRESENT (priority=P1, story_ref=5-1-centre-de-notifications-unifié-individuel-équipe-prise-en-ch)
  DEC-CTX-01: PRESENT (priority=P1, story_ref=3-3-agent-assistant-dag-5-nœuds-type-n8n-assistantharness-5-couc)
  DEC-SEED-01: PRESENT (priority=P2, story_ref=3-2e-séparation-core-et-pack-sdlc-orcia-pack-sdlc-interface-de-co)
  PROC-01: PRESENT (priority=P1, story_ref=3-2f-exécution-réelle-des-étapes-orcia-step_executors-taxonomie-d)

=== 2. Stories 3.2e & 3.2f Presence ===
  3.2e in epics: True | in sprint-status: ['3-2e-séparation-core-et-pack-sdlc-orcia-pack-sdlc-interface-de-co']
  3.2f in epics: True | in sprint-status: ['3-2f-exécution-réelle-des-étapes-orcia-step_executors-taxonomie-d']

=== 3. Dependency Graph & Cycles Check ===
  Missing deps targets: {}
  Cycle check passed: True

=== 4. Story Ref Validity in sprint-status ===
  Invalid story_ref: {}

=== 5. AD-20 and Architecture Presence ===
  AD-20 in ARCHITECTURE-SPINE.md: True
  AD-20 in architecture.md: True
  connector_schemes in spine: True | in arch: True
  orcia-pack-sdlc in spine: True

=== 6. PRD and NFRs ===
  NFR-EXT-1 in prd: True | in epics: True
  NFR-ISO-1 in prd: True | in epics: True
  NFR-SEC-4 in prd: True | in epics: True

=== 7. Acceptance Criteria Check ===
  3.2e AC-E1: FOUND
  3.2e AC-E2: FOUND
  3.2e AC-E3: FOUND
  3.2e AC-E4: FOUND
  3.2e AC-E5: FOUND
  3.2e AC-E6: FOUND
  3.2e AC-E7: FOUND
  3.2f AC-F1: FOUND
  3.2f AC-F2: FOUND
  3.2f AC-F3: FOUND
  3.2f AC-F4: FOUND
  3.2f AC-F5: FOUND
  3.2f AC-F6: FOUND
```
*Verdict: 100% presence confirmed, 0 dependency cycles, 0 missing `action_item` target, all acceptance criteria AC-E1..E7 and AC-F1..F6 present.*

#### Check 5 — Presence of AD-20 and Architecture Amendments
```
ARCHITECTURE-SPINE.md:468:### AD-20: Core Agnostique & Packs Métier Découplés (Avenant A2 du 28/10/2026)
architecture.md:214:### 3.10 Découplage Plateforme vs Métier & Packs Découplés (AD-20, Avenant A2 du 28/10/2026)
```
*Verdict: AD-20 and the new `connector_schemes` and `resource_leases` tables are formally referenced in both architecture documents.*

#### Check 6 — Consistency of Non-Functional Requirements (`prd.md` & `epics.md`)
```
prd.md:576:- **NFR-SEC-4 (Protection des secrets et jetons fédérés — AD-6, AD-12)** : ...
prd.md:608:- **NFR-EXT-1 (Ajout d'un connecteur sans modifier le Core)** : ...
prd.md:609:- **NFR-ISO-1 (Core exécutable sans le pack SDLC)** : ...
epics.md:63:- **NFR-SEC-4 (Protection des Secrets et Jetons Fédérés — AD-6, AD-12 ; étendue par l'Avenant A2 du 28/10/2026)** : ...
epics.md:71:- **NFR-EXT-1 (Ajout d'un Connecteur sans Modifier le Core — AD-5, AD-20 ; Avenant A2)** : ...
epics.md:72:- **NFR-ISO-1 (Core Exécutable sans le Pack SDLC — AD-19, AD-20 ; Avenant A2)** : ...
```
*Verdict: strict textual alignment and bilateral traceability.*

#### Check 7 — Invariance of Completed Stories and `Story 3.2d`
```bash
git diff docs/planning-artifacts/epics.md | grep "^@@"
# Chunks strictly limited to frontmatter, NFR lists, Epic 3 header,
# insertion of stories 3.2e/3.2f, and Given/When/Then of future stories 3.3, 4.1, 4.2, 4.4, 5.1, 7.1, 7.2, 7.3.
```
*Verdict: 0 lines modified in delivered stories (`1.1..1.5`, `2.1..2.4`, `3.1`, `3.2`, `3.2a`, `3.2s`, `3.2b`, `3.2c`) and in `Story 3.2d`.*

#### Check 8 — Volume of Files Modified by Amendment A2
```
 docs/implementation-artifacts/sprint-status.yaml   | 108 ++++++++++-
 .../architecture-ORCIA-2026-10-24/.memlog.md       |   6 +-
 .../ARCHITECTURE-SPINE.md                          |  44 +++--
 .../architecture-ORCIA-2026-10-24/architecture.md  |  12 ++
 docs/planning-artifacts/epics.md                   |  72 ++++++-
 .../prds/prd-ORCIA-2026-10-24/prd.md               |   6 +
 .../sprint-change-proposal-2026-10-27.md           | 206 ++++++++++++++++++++-
 7 files changed, 438 insertions(+), 16 deletions(-)
```
*Verdict: strictly limited to the 7 planned documentation and governance files.*

---

### 9.3 Review Lenses Summary (`bmad-review`)

1. **`verification-gaps` Lens**:
   - *`parse_federated_uri` critical risk*: secured by the conformance kit on the 5 existing schemes and preserving the public signature.
   - *Engine non-regression*: removing `DurableOrchestrationEngine` is conditioned on carrying over all existing tests onto the real engine with deterministic cassettes.
   - *`3.2b` EC-1 gap*: the plan ensures `3.2b` is not left unresolved; `Story 3.2f` takes over real execution and removal of the in-memory engine.
   - *Canary secret test (`NFR-SEC-4`)*: explicit requirement introduced in `Story 4.2` (`DEC-SEC-01`), ensuring secrets do not leak into `dbos.*` or the outbox.
   - *End-to-end validation (`PROC-01`)*: strengthened DoD forbidding marking an engine story `done` without a real API run crossing a pause and resume.

2. **`structure` Lens (Architecture & Modular Split)**:
   - *Dependency inversion*: the Core depends on no pack (`orcia-kernel` and `orcia-core` never import `orcia-pack-sdlc`, guaranteed by `import-linter` contract).
   - *Connector generalization*: a single `connector_schemes` table and a single `ConnectorPort` interface eliminate 5 redundant `Literal` definitions and 4 rigid SQL constraints.
   - *Balanced split*: clean separation between structure (`3.2e`: 7.5 to 9.5 d) and real execution (`3.2f`: 7 to 9 d), avoiding an unmanageable macro-story.
   - *Cycle freedom*: formally verified across the graph of all 28 `action_items`.

---

### 9.4 Final Verdict of Amendment A2

> [!IMPORTANT]
> **VERDICT: COMPLIANT**
> Amendment A2 is fully validated, documented, traced, and reflected across all project artifacts (PRD, Architecture Spine, Detailed Architecture, Epics & Stories, Sprint Tracking).
> Stories `3.2e` and `3.2f` are ready to be picked up by the development team (`bmad-build`).
