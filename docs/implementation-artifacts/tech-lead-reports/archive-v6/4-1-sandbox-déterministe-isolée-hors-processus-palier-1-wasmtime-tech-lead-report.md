# Tech Lead Implementation Report — Story 4.1: Out-of-Process Isolated Deterministic Sandbox Tier 1 (`wasmtime-py < 5 s`, Networkless), Pattern Drift Detection & System Workflows `init-existing-project` / `init-skill`

- **Story Key**: `4-1-sandbox-déterministe-isolée-hors-processus-palier-1-wasmtime`
- **Epic**: `Epic 4` — Tri-Modal Gate Pipeline, Chunk-Based Cognitive Validation & Execution Ecosystem (Jira Actions, Sandbox & IDE MCP)
- **Date**: `2026-10-30`
- **Author**: Tech Lead / Senior Dev (`Amelia`, `Winston` & `Sophie`)
- **Status**: `done`
- **Architecture & UX References**: `FR-17`, `FR-28`, `AD-9`, `AD-12`, `AD-16`, `AD-19`, `M8`, `Q3: 3A`, `Q5`, `NFR-SEC-1`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business & Technical Context and Problem Statement
When an Executor Agent or a Skill produces an artifact (code, YAML manifest, architecture specification, SQL query) or when a contributor submits a new *Skill* to the Federated Catalog, two major risks threaten the platform:
1. **Security and stability risk (`NFR-SEC-1`, `AD-9`)**: Running a validation script or a Skill inside the orchestration worker process exposes the worker to memory leaks, blocking infinite loops, network exfiltration, or writes to the host filesystem.
2. **Architectural drift risk (*Pattern Drift*, `FR-17`)**: An agent may introduce a third-party library or an architectural pattern not authorized by the Workspace's `ARCHITECTURE-SPINE.md` contract (e.g., `sqlite3` in integration tests, `minio`, `nextjs`, `celery`).

`Story 4.1` addresses both challenges:
- Implementation of the out-of-process runner **`infra/sandbox/tier1_runner.py`** and the **`SubprocessTier1SandboxAdapter`** adapter behind `orcia_kernel.ports.SandboxPort` (`TIER_1_WASM`, hardware timeout `< 5,000 ms`, `256 MB` RAM cap, zero network access, read-only filesystem outside an ephemeral `64 MB` `/tmp`, with no Rust dependency in the MVP per decision `Q5`).
- Implementation of **`DeterministicGateService`** in `packages/orcia-core/src/orcia_core/gates/`, which validates (1) the artifact template JSON/YAML schema, (2) formal Ontology axioms, and (3) absence of *Pattern Drift* against `ARCHITECTURE-SPINE.md`, then publishes `GateEvaluated` to `domain_events_outbox`.
- Integration into the `orcia.step_executors` registry (`SkillStepExecutor`) with error classification in the `orcia_kernel.errors` taxonomy (`UpstreamTimeoutError` on exceeding `5,000 ms`, `PolicyDeniedError` on network/FS/memory escape attempts).
- Implementation of the system workflows **`orcia://system/bootstrap/init-existing-project`** (*Brownfield* scan generating and signing an `[ADOPTED]` `ARCHITECTURE-SPINE.md`) and **`orcia://system/bootstrap/init-skill`** (mandatory Skill certification inside the Tier 1 Sandbox prior to Catalog publication).

### 1.2 GitNexus Impact Analysis (Pre-Coding)
- **`gitnexus_context({name: "SandboxPort", repo: "ORCIA"})` & `gitnexus_impact({target: "SandboxPort", direction: "upstream", repo: "ORCIA"})`**:
  - Risk `LOW` (`1` direct import in `orcia_kernel/__init__.py`). The `SandboxPort.execute(request: SandboxExecutionRequest) -> SandboxExecutionResult` contract is already frozen in `orcia_kernel.ports`.
- **`gitnexus_context({name: "SkillStepExecutor", repo: "ORCIA"})` & `gitnexus_impact({target: "SkillStepExecutor", direction: "upstream", repo: "ORCIA"})`**:
  - Risk `LOW` (`4` direct callers in `orchestration/`, `9` total dependents). Extending `SkillStepExecutor` to delegate certified Skills / Deterministic Gates to `SandboxPort` preserves 100% of the `execute_step(context: StepExecutorContext) -> StepExecutorResult` signature.
- **Volume Control & Modular Split (`< 300–400` lines)**:
  - `packages/orcia-core/src/orcia_core/bootstrap/engine.py` (`328` lines): the `init-existing-project` and `init-skill` logic was extracted into `packages/orcia-core/src/orcia_core/bootstrap/project_and_skill_bootstrap.py` (`355` lines), invoked by `SystemBootstrapWorkflowService`.
  - The `packages/orcia-core/src/orcia_core/gates/` domain is structured into short submodules (`models.py` `206` lines, `errors.py` `65` lines, `sandbox.py` `159` lines, `deterministic.py` `226` lines) strictly respecting the acyclic hierarchy `AD-19 Contract 2` (`gates` imports neither `orchestration`, nor `bootstrap`, nor `ontology`).

### 1.3 Exploration & Key Figures
- **Tier 1 Isolation Constraints (`AD-9`, `NFR-SEC-1`)**:
  - Hardware timeout: `5,000 ms` (`exit_code = 124` $\rightarrow$ `UpstreamTimeoutError`).
  - RAM cap: `256 MB` (`exit_code = 137` $\rightarrow$ `PolicyDeniedError`).
  - Network access: `0` (`socket` neutralized in the subprocess $\rightarrow$ `exit_code = 126` $\rightarrow$ `PolicyDeniedError`).
  - Disk writes: `0` outside the ephemeral `/tmp` directory capped at `64 MB` (`exit_code = 126` $\rightarrow$ `PolicyDeniedError`).

### 1.4 Factorization Opportunities (`DRY`) & Technical Debt
- Reuse of `GateEvaluated.create(...)` (`orcia_kernel.events`) for Outbox publication.
- Reuse of the `UpstreamTimeoutError`, `PolicyDeniedError`, `FunctionalConnectorError` error taxonomy (`orcia_kernel.errors`) introduced in `Story 3.2f` so that `ConnectorInvoker` only retries transient timeouts and never retries a security policy violation.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- Creation of `infra/migrations/versions/0017_story_4_1_gate_evaluations.py` (`revision = "0017_story_4_1"`, `down_revision = "0016_story_3_5"`) creating the `gate_evaluations` table and its indexes on `(run_id, step_execution_id)` and `(workspace_id, gate_type)`.

### 2.2 Hexagonal Core, Out-of-Process Sandbox & System Workflows (`infra/sandbox/`, `packages/orcia-core/`)
- Creation of `infra/sandbox/tier1_runner.py`: out-of-process isolated Python executable locking down `socket`, writes outside `/tmp` (`64 MB`), memory cap (`256 MB`), and executing deterministic checks (JSON/YAML Schema, ontology axioms, *Pattern Drift* detection against `ARCHITECTURE-SPINE.md`, `wasmtime` WASM or pure skill execution).
- Creation of `packages/orcia-core/src/orcia_core/gates/models.py`, `sandbox.py`, `deterministic.py` and enrichment of `gates/errors.py` and `gates/__init__.py`.
- Creation of `packages/orcia-core/src/orcia_core/bootstrap/project_and_skill_bootstrap.py` and wiring of `execute_init_existing_project` and `execute_init_skill` on `SystemBootstrapWorkflowService`.
- Wiring of `DeterministicGateService` and `SandboxPort` into `SkillStepExecutor` (`packages/orcia-core/src/orcia_core/orchestration/step_executors.py`).

### 2.3 FastAPI Backend Layer & OpenAPI Contracts (`apps/api/`, `packages/api-client/`)
- Creation of `apps/api/src/orcia_api/schemas/gates.py` and `apps/api/src/orcia_api/routers/gates.py`:
  - `POST /api/v1/gates/deterministic/evaluate`
  - `GET /api/v1/gates/evaluations`
  - `POST /api/v1/bootstrap/init-existing-project`
  - `POST /api/v1/bootstrap/init-skill`
- Regeneration of the OpenAPI 3.1 SDK (`0-diff`, shard `packages/api-client/src/generated/gates.ts`).

### 2.4 Design System (`@orcia/ui`), `i18n` (`fr`/`en`) & SPA Interface (`apps/web/`)
- Regeneration of the typed `packages/api-client` SDK exposing the `gates` routes and validation of Vitest tests across the 3 TypeScript packages (`@orcia/ui`, `@orcia/api-client`, `@orcia/web`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created / Modified Files

| File | Action | Role & Responsibility | Lines |
| :--- | :--- | :--- | :---: |
| `infra/migrations/versions/0017_story_4_1_gate_evaluations.py` | Created | Alembic revision `0017_story_4_1` (`gate_evaluations` + indexes). | `89` |
| `infra/sandbox/tier1_runner.py` | Created | Out-of-process Tier 1 Sandbox runner (`python -I`, zero network `126`, read-only FS outside `/tmp` `64 MB`, `256 MB` memory `137`, schema + axioms + *Pattern Drift* validator). | `257` |
| `packages/orcia-core/src/orcia_core/gates/models.py` | Created | Immutable entities `DeterministicGateInput`, `GateEvaluationEntity`, `PatternDriftFinding`, `WorkspaceSpineBaseline`. | `206` |
| `packages/orcia-core/src/orcia_core/gates/errors.py` | Modified | `DeterministicGateFailedError`, `PatternDriftDetectedError` errors + localized `fr`/`en` catalog. | `65` |
| `packages/orcia-core/src/orcia_core/gates/sandbox.py` | Created | `SubprocessTier1SandboxAdapter` (`SandboxPort`, `5,000 ms` timeout `124`) & `classify_sandbox_failure`. | `159` |
| `packages/orcia-core/src/orcia_core/gates/deterministic.py` | Created | `DeterministicGateService` (schema validation, axioms, *Pattern Drift* + Outbox `GateEvaluated` publication). | `226` |
| `packages/orcia-core/src/orcia_core/bootstrap/project_and_skill_bootstrap.py` | Created | Governed workflows `init-existing-project` (`[ADOPTED] ARCHITECTURE-SPINE.md`) and `init-skill` (Tier 1 Sandbox certification). | `355` |
| `packages/orcia-core/src/orcia_core/bootstrap/engine.py` | Modified | Delegation for `execute_init_existing_project` and `execute_init_skill`. | `328` |
| `packages/orcia-core/src/orcia_core/orchestration/step_executors.py` | Modified | Delegation of `SKILL` steps (`TIER_1_WASM` / `orcia://gates/deterministic/*`) to `DeterministicGateService`. | `488` |
| `apps/api/src/orcia_api/schemas/gates.py` | Created | HTTP/OpenAPI 3.1 schemas for Gate evaluation and `init-existing-project` / `init-skill` workflows. | `189` |
| `apps/api/src/orcia_api/routers/gates.py` | Created | FastAPI router (`/api/v1/gates/*`, `/api/v1/bootstrap/init-existing-project`, `/api/v1/bootstrap/init-skill`). | `253` |
| `tests/unit/test_story_4_1_sandbox_tier1_and_pattern_drift.py` | Created | Test suite covering migration `0017` on real PostgreSQL 18, Tier 1 Sandbox, *Pattern Drift* detection, error taxonomy, and API routes. | `391` |

### 3.2 Quantitative Metrics & Test Coverage
- **Global unit test coverage (`packages/orcia-kernel` + `packages/orcia-core`)**: **`91.97%`** ($\ge 90\%$ required).
- **Coverage for `gates/models.py` & `gates/errors.py`**: **`100%`** (`gates/sandbox.py`: **`97%`**).
- **`import-linter` contracts (`AD-19` & `AD-20`)**: **`4 kept, 0 broken`** (`193` files, `934` dependencies).
- **`lint_spine.py` validation**: **`0 findings`**.

### 3.3 Validation of the 5 Test Layers (`AD-17`)
1. **Layer 1 (Unit & Tier 1 Sandbox Isolation)**: `4 passed` in `test_story_4_1_sandbox_tier1_and_pattern_drift.py` (`socket` neutralization $\rightarrow$ `126`, write outside `/tmp` $\rightarrow$ `126`, `64 MB` quota exceeded $\rightarrow$ `126`, `256 MB` RAM cap $\rightarrow$ `137`, `5,000 ms` timeout $\rightarrow$ `124` $\rightarrow$ `UpstreamTimeoutError`).
2. **Layer 2 (Real PostgreSQL 18 Integration via `testcontainers`)**: `test_story_4_1_migration_0017_real_postgres_container` validates `upgrade("0017_story_4_1")` $\rightarrow$ `downgrade("0016_story_3_5")` $\rightarrow$ `upgrade("0017_story_4_1")` on `pgvector/pgvector:pg18`.
3. **Layer 3 (OpenAPI 3.1 Contracts `0-diff` & TypeScript)**: `scripts/export_openapi.py` + `pnpm turbo run lint typecheck test` (`9/9` Turborepo tasks green).
4. **Layer 4 (System Workflows & `SKILL` Executor)**: `init-skill` certification and `ARCHITECTURE-SPINE.md` adoption via `init-existing-project` verified end-to-end.
5. **Layer 5 (Static Quality & Modular Boundaries)**: `ruff check` (`0` errors), `mypy --strict` (`0` errors across `142` files), `lint-imports` (`4/4` contracts KEPT).
