# Tech Lead Report — Analysis & Implementation: Story 3.2 (Durable Orchestration Engine, Immutable Blackboard Checkpoints, `SUB_WORKFLOW` Isolation, JIT Hydration & Tri-Modal Execution)

- **Story / Ticket ID**: `3-2-moteur-d-orchestration-durable-checkpoints-immuables-du-blac`
- **Parent Epic**: `Epic 3 — Cockpit "Human-Led", Adaptive Assistant Agent, Durable Orchestration Engine & Fractal Sub-Workflows (SUB_WORKFLOW <= 3)`
- **Open Date**: `2026-10-27`
- **Author (Role)**: `Tech Lead / Senior Developer Agent`
- **Status**: `Done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Functional Context & Business Problem
In ORCIA, a *Workflow Run* can last from a few seconds to several days (pauses for human arbitration, resolution of authorizations or Jira tickets, or execution of complex background audits). Furthermore, with the introduction of fractal sub-workflows (`SUB_WORKFLOW` up to a depth of `nesting_depth <= 3`) and the three execution regimes (`INTERACTIVE_COACHING`, `BACKGROUND_FAST_PATH`, `AUTONOMOUS_CONTRACT`), the orchestration engine must guarantee four critical invariants:
1. **Cryptographic immutability of the Blackboard (`AD-2`, `NFR-SEC-3`)**: while a step is in progress (`EXECUTING_AGENT` or `EVALUATING_GATES`), its intermediate outputs and assumptions are written to `step_executions.draft_artifact_jsonb` and `step_executions.step_memlog_jsonb`. Only upon transitioning to `COMMITTED` status is a row inserted into `blackboard_snapshots`, a table protected by a PostgreSQL `BEFORE UPDATE OR DELETE RAISE EXCEPTION` trigger.
2. **Strict Just-In-Time hydration (`JitStepHydrator`, `AD-13`)**: the *Executor Agent* of step $k$ receives only the directive for step $k$ and the upstream artifacts explicitly declared in `input_mapping` (`orcia://runs/{run_id}/steps/{step_key}/artifacts/{artifact_key}`), with **0 instructions from future steps $k+1..N$** and **0 undeclared artifacts**.
3. **Lexical isolation of sub-workflows (`SUB_WORKFLOW`, `FR-30`, `AD-18`)**: each `SUB_WORKFLOW` step instantiates a child `workflow_run` with its own Blackboard fed by `input_mapping`, sharing the `budget_max_usd` ceiling of the `root_run_id`, and writing back to the parent Blackboard only the keys declared in `output_mapping`.
4. **Non-blocking background execution (`BACKGROUND_FAST_PATH` / `UJ-10`, `AD-13`)**: when an ambiguity or Doc vs. Code divergence occurs in the background, the agent logs structured markers (`[ASSUMPTION]`, `[BUG_CODE_SUSPECTED]`, `[DOC_OBSOLETE_SUSPECTED]`) in `step_memlog_jsonb` and continues through to the final consolidated report with SSE notification (`< 500 ms`).

### 1.2 GitNexus Impact Analysis & Existing Code Mapping
- **GitNexus commands executed**:
  - `gitnexus analyze` (index refreshed to `4 911` nodes, `7 617` relationships, `292` execution flows).
  - `gitnexus_impact({target: "WorkflowOrchestrationSetupService", direction: "upstream", repo: "ORCIA"})` $\rightarrow$ `risk: LOW`, `impactedCount: 2` (`orchestration/__init__.py`, `orchestration/seeds.py`).
  - `gitnexus_impact({target: "DeterministicCassetteLLM", direction: "upstream", repo: "ORCIA"})` $\rightarrow$ `risk: UNKNOWN` (verified via text search: used in `tests/unit/test_orcia_core_and_api.py`).
  - `gitnexus_impact({target: "OntologyHierarchyResolver", direction: "upstream", repo: "ORCIA"})` $\rightarrow$ `risk: LOW`, `impactedCount: 2`.
- **Impacted existing symbols and modules**:
  - `packages/orcia-core/src/orcia_core/blackboard/__init__.py` (`LOW`: initial 8-line stub to be enriched with `models.py` and `store.py`).
  - `packages/orcia-core/src/orcia_core/orchestration/run_lock_service.py` (`LOW`: integration with `DurableOrchestrationEngine` and `AppendOnlyBlackboardStore`).
  - `apps/worker/src/orcia_worker/` (`LOW`: addition of `step_runner.py` with idempotent Dramatiq actor `step_runner_actor`).
  - `apps/api/src/orcia_api/routers/blackboard_and_engine.py` (`LOW`: routes for JIT hydration, step execution, and `BACKGROUND_FAST_PATH` audit).

### 1.3 Key Figures & Database Exploration
- **Existing tables involved**: `workflow_definitions`, `workflow_runs`, `run_lock_manifests` (created in revision `0010_story_3_1`).
- **New tables introduced in `0011_story_3_2`**:
  1. `step_executions` (`draft_artifact_jsonb`, `draft_cas_key`, `step_memlog_jsonb`, `hydrated_input_uris_jsonb`, `child_run_id`, `committed_snapshot_id`, `attempt_count <= 10`, `cost_usd`).
  2. `blackboard_snapshots` (`artifact_payload_jsonb`, `artifact_cas_key`, `artifact_sha256`, `memlog_summary_jsonb`, `branch_status`, protected by the PostgreSQL trigger `trg_blackboard_snapshots_append_only`).

### 1.4 Refactoring Opportunities & Identified Technical Debt
- **Identified refactoring**:
  - Direct reuse of `compute_bytes_sha256` and `FederatedUriResolver` (`orcia_core.catalog.cas_resolver`) to store draft and committed artifacts in the CAS (`cas/<sha256>`).
  - Reuse of `DeterministicCassetteLLM` (`orcia_core.testing.cassette_llm`) and `LLMPort` (`orcia_core.ports.llm_port`) for agnostic AI step execution with `$0` external calls in CI.
- **Modular split (`< 350` lines per file)**:
  - Clean separation between `packages/orcia-core/src/orcia_core/blackboard/models.py`, `blackboard/store.py`, and `packages/orcia-core/src/orcia_core/orchestration/engine.py`.

---

## 2. Implementation Plan (Target Architecture)

### 2.1 Database Changes & Migrations (`infra/migrations/` & `infra/scripts/`)
- **Alembic migration**: `infra/migrations/versions/0011_story_3_2_step_executions_and_blackboard_snapshots.py` (revises `0010_story_3_1`):
  - Creation of `step_executions` and `blackboard_snapshots`.
  - Creation of PL/pgSQL function `prevent_blackboard_snapshot_mutation()` and trigger `trg_blackboard_snapshots_append_only BEFORE UPDATE OR DELETE ON blackboard_snapshots`.
- **Maintenance script**: `infra/scripts/maintenance/07_backfill_step_executions_and_blackboard_snapshots.py` (`--dry-run` by default, idempotent `--apply`).

### 2.2 Domain Core & Application Services (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/blackboard/models.py` & `store.py`:
  - `StepMemlogEntry`, `StepExecutionEntity`, `BlackboardSnapshotEntity`, `HydratedStepContext`, `AppendOnlyBlackboardStore`.
- `packages/orcia-core/src/orcia_core/orchestration/engine.py`:
  - `JitStepHydrator` (`AD-13`) and `DurableOrchestrationEngine` (`AD-2`, `AD-12`, `AD-18`).
- `apps/worker/src/orcia_worker/step_runner.py`:
  - `execute_step_runner_job` and `@dramatiq.actor(actor_name="step_runner", max_retries=3) def step_runner_actor(...)`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/blackboard_and_engine.py`:
  - `POST /api/v1/orchestration/runs/steps/hydrate`: inspection of the JIT context of a step $k$.
  - `POST /api/v1/orchestration/runs/steps/execute`: durable execution of a step (with `SUB_WORKFLOW` and `BACKGROUND_FAST_PATH` support).
  - `GET /api/v1/orchestration/runs/{run_id}/blackboard`: inspection of active `step_executions` and `blackboard_snapshots` for a Run.
- Regeneration of the OpenAPI 3.1 SDK in `packages/api-client`.

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
- Enrichment of `WorkflowStudioSection.tsx` and the `fr.ts` / `en.ts` dictionaries to display immutable Blackboard checkpoints, JIT hydration, and `BACKGROUND_FAST_PATH` markers (`[ASSUMPTION]`, `[BUG_CODE_SUSPECTED]`, `[DOC_OBSOLETE_SUSPECTED]`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created or Modified Files
| File | Action | Role |
| --- | --- | --- |
| `infra/migrations/versions/0011_story_3_2_step_executions_and_blackboard_snapshots.py` | Created | `step_executions`, `blackboard_snapshots` tables and PG18 trigger `trg_blackboard_snapshots_append_only`. |
| `packages/orcia-core/src/orcia_core/blackboard/models.py` & `store.py` | Created | Blackboard entities and `AppendOnlyBlackboardStore` (draft/snapshot separation, `run_id` isolation). |
| `packages/orcia-core/src/orcia_core/orchestration/engine.py` | Created | `JitStepHydrator` (`0` future-step leakage) and `DurableOrchestrationEngine` (`SUB_WORKFLOW <= 3`, `BACKGROUND_FAST_PATH`). |
| `apps/worker/src/orcia_worker/step_runner.py` | Created | Idempotent Dramatiq actor `step_runner_actor` & `execute_step_runner_job`. |
| `packages/orcia-core/src/orcia_core/schemas/blackboard.py` & `apps/api/src/orcia_api/routers/blackboard_and_engine.py` | Created | Pydantic v2 schemas and REST endpoints `/api/v1/orchestration/runs/{run_id}/blackboard`, `/steps/hydrate`, `/steps/execute`, `/fast-path-audit`. |
| `infra/scripts/maintenance/07_backfill_step_executions_and_blackboard_snapshots.py` | Created | Idempotent maintenance script (`--dry-run` / `--apply`). |
| `tests/unit/test_durable_orchestration_and_blackboard.py` & `tests/integration/test_real_containers.py` | Created / Modified | Unit tests and PG18 `testcontainers` integration test verifying rejection of `UPDATE`/`DELETE` on `blackboard_snapshots`. |

### 3.2 Quality Metrics & 5-Layer Validation (`AD-17`)
- **Ruff & Mypy (`--strict`)**: `0` errors.
- **OpenAPI 3.1 Contract (`export_openapi.py --check`)**: `0` diff.
- **Python Tests (`pytest`)**: `53 passed` in `19.0s`, overall `packages/orcia-core` coverage at **`96.05 %`** ($\ge 90\%$).
- **TypeScript Tests (`pnpm turbo run lint typecheck test`)**: `9/9 tasks successful`.
- **Architecture Spine Lint (`lint_spine.py`)**: `ok: true`, `0 findings`.
