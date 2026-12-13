# Tech Lead Implementation Report — Story 16.3: Dual Process Mode (Goal-Driven vs Milestone-Driven), Dispatcher & Packs

- **Story Key / Reference**: `16-3-double-mode-processus-objectif-vs-jalons-dispatcher-et-packs`
- **Date**: `2026-11-11`
- **Author**: `Amelia (Tech Lead / Senior Staff Engineer)`
- **Status**: `done`
- **Capability(ies)**: `CAP-160` — **classification**: `feature`
- **Parent Epic**: `Epic 16 — Reflexive Agent Harness, Surgical Exploration & Dual Process Execution Mode`
- **Architecture & UX References**: `specs/epic-16-reflexive-agent-harness/00-prd-and-stories-invest.md` (`US-16.3`, `CA-16.3.1` to `CA-16.3.6`), `01-ux-ascii-wireframes.md` (§1, §2), `02-backend-architecture-and-schemas.md` (§2, §4), `03-antigravity-tasks-breakdown.md` (`TASK-16.3-BE`, `TASK-16.3-FE`, `TASK-16.3-PACKS`), `ARCHITECTURE-SPINE.md` (`AD-02`, `AD-17`, `AD-19`), `DESIGN.md` (`Direction C`, zero hex outside `tokens.css`, zero technical jargon in UI).

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Business Objective & Functional Scope
**Story 16.3** unifies ORCIA's two orchestration modes into a single experience across **`Mes Processus`** (`/processes`) and the **5-Block Studio** (`/processes/studio/$workflowId`) without exposing any infrastructure jargon (`DBOS`, `asyncio`, `SQL`, `Redis`, `SSE`, `Claim-Check`, `deterministic`, `non-deterministic`, `déterministe`, `non-déterministe`):
1. **`Processus piloté par l'objectif (adaptatif)` (`non_deterministic`)**: the user sets the expected business outcome (`reflexive_objective`) and the specialist agents that can be mobilized (`allowed_delegate_agents`); the reflexive runtime (`NonDeterministicReflexiveRuntime`) explores sources surgically, delegates up to 1 level maximum (`allow_sub_agent_delegation=True`), and then submits the consolidated deliverable to the quality gate pipeline (`GatePipelineExecutor` with up to 3 deterministic self-healing loops + Hunters) prior to the human anchor point.
2. **`Processus piloté par les jalons (étapes garanties)` (`deterministic_dbos`)**: the user sets the ordered sequence of sub-steps (`sub_steps`), human arbitration milestones, and retry loops; when a sub-step is backed by an agent (`step_executor_type == "agent_executor"`), it can internally run its own bounded reflexive loop (`allow_sub_agent_delegation=False`) while persisting only the final `ClaimCheckPointer` and `reflexive_execution_id` in the bounded workflow state (**Encapsulation Principle 7**).
3. **End-to-End PostgreSQL 18 Persistence & `F5` Survival**: `WorkflowDefinitionV2` definitions edited or forked as drafts via `PUT /api/v1/workflows/v2/{workflow_id}` are persisted in the PostgreSQL 18 `workflow_definitions_v2` table via a dedicated SQL adapter (`SqlWorkflowDefinitionsV2Store`) and reloaded by `GET /api/v1/workflows/v2` through `@orcia/api-client`.
4. **Declarative Packs Update (`packs/`)**:
   - `packs/orcia-docs/workflows/wf-generate-orcia-documentation.yaml` explicitly switches to `orchestration_type: non_deterministic` with a clear business `reflexive_objective` and `allowed_delegate_agents: [redacteur-documentation-orcia]`.
   - The 4 workflows `packs/sdlc/workflows/wf-01-qualification-prd.yaml`, `wf-03-etude-architecture.yaml`, `wf-06-decoupe-us.yaml`, and `wf-08-dev-external-gate.yaml` explicitly declare `orchestration_type: deterministic_dbos`.

### 1.2 GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
- `gitnexus.context` & `gitnexus.impact({target: "WorkflowDefinitionV2", direction: "upstream"})`:
  - `impactedCount = 11` (`4` direct dependents: `orcia_core/agents/reflexive_schemas.py`, `orcia_core/packs/loader.py`, `orcia_core/workflows/__init__.py`, `orcia_core/workflows/gates/pipeline.py`, `risk = CRITICAL` on the call tree, though `riskSharedAxes = LOW`).
  - Adding the 3 backward-compatible fields with defaults (`orchestration_type = ProcessOrchestrationType.DETERMINISTIC_DBOS`, `reflexive_objective = None`, `allowed_delegate_agents = []`) guarantees `0` regressions on existing packs and tests.
- `gitnexus.impact({target: "run_bounded_workflow_v2", direction: "upstream"})`:
  - `impactedCount = 257`, `risk = CRITICAL`. All new parameters (`reflexive_step_runner: Callable[...] | None = None`) and attributes on `SubStepExecutionRecord` / `BoundedWorkflowRunState` (`reflexive_execution_id`, `orchestration_type`, `trace_events`) will be optional with strictly backward-compatible defaults.
- `gitnexus.impact({target: "NonDeterministicReflexiveRuntime", direction: "upstream"})`:
  - `impactedCount = 1` (`orcia_core/agents/__init__.py`, `risk = LOW`). Ready to be orchestrated by `ProcessExecutionDispatcher` in `orcia_core/agents/process_dispatcher.py`.
- `gitnexus.impact({target: "WorkflowFiveBlocksCanvas", direction: "upstream"})`:
  - `maxImpactedCount = 1` (`router.tsx` on `/processes/studio/$workflowId`, `risk = LOW`), but the file currently spans **`786` lines** (above the `350–400` line cap) and `ProcessesHubPage.tsx` spans **`439` lines** — a preliminary modular split (**Step 0**) is therefore mandatory.

### 1.3 Refactoring Opportunities & Hexagonal Isolation Constraints (`AD-19`)
- **`lint-imports` Layer Hierarchy (`pyproject.toml`)**:
  - `agents` belongs to the upper layer (`bootstrap | orchestration | packs | agents`) above `workflows` (`blackboard | ontology | rag | gates | audit_finops | workflows`) and `ports` (`domain | ports | config | observability | storage`).
  - Consequently:
    1. `ProcessOrchestrationType` is defined in `orcia_core/workflows/schemas_v2.py` and re-exported in `orcia_core/agents/reflexive_schemas.py` (`workflows` $\leftarrow$ `agents`, 100% compliant).
    2. `BoundedWorkflowLauncherPort` (and `UnifiedProcessRunResult`) is defined in `orcia_core/ports/bounded_workflow_port.py` with zero `orcia_connectors` or external SDK imports.
    3. `ProcessExecutionDispatcher` is implemented in `orcia_core/agents/process_dispatcher.py` (layer `agents`, which may legitimately import `NonDeterministicReflexiveRuntime`, `GatePipelineExecutor`, `ClaimCheckStorageService`, and `BoundedWorkflowLauncherPort`).
- **Domain Isolation (`test_core_domain_isolation.py`)**: no domain-pack-specific terms (`jira`, `confluence`, `git_branch`, `wsjf`, `rovo`, `copilot`, `safe`, `prd`) may appear anywhere in `packages/orcia-core` (code, docstrings, or comments).
- **File Size Control (`< 350` lines per created/refactored file)**:
  - Split `WorkflowFiveBlocksCanvas.tsx` (`786` lines) into cohesive subcomponents (`WorkflowOrchestrationModeSelector.tsx`, `WorkflowBlock2ExecutionSection.tsx`, `WorkflowBlocks1345Sections.tsx`, `WorkflowStudioHeaderAndBanners.tsx`, `studioLabelsAndMappers.ts`).
  - Split `ProcessesHubPage.tsx` (`439` lines) by extracting `ProcessCatalogCardGrid.tsx`.
  - Extracted helpers from `bounded_workflow_v2.py` (`577` lines) into `bounded_workflow_models.py` to bring every module under `350` lines.

### 1.4 Technical Debt & Preliminary Refactoring Decisions
- **Step 0 (Integrated Pre-Story Refactoring)**:
  1. Modular split of `WorkflowFiveBlocksCanvas.tsx`, `ProcessesHubPage.tsx`, and `bounded_workflow_v2.py` under `350` lines per file.
  2. Replaced the purely in-memory `request.app.state.workflows_v2_store` with real PostgreSQL 18 persistence (`SqlWorkflowDefinitionsV2Store` on the existing `workflow_definitions_v2` table) backed by a synchronized in-memory cache and the `_enforce_not_observer` RBAC guard (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` RFC 9457).
  3. Realigned the Playwright E2E test `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` to the current v2 Process Hub and 5-Block Studio to cover the `Piloté par l'objectif` / `Piloté par les jalons` toggle and `F5` survival in a real browser.
- No residual out-of-scope technical debt requiring an extra Story `16.3a`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/`)
- The `workflow_definitions_v2` table (`id UUID PRIMARY KEY`, `workflow_id`, `slug`, `version`, `status`, `pack_id`, `execution_mode`, `spec_jsonb JSONB`, `updated_at`, `UNIQUE (workflow_id, version)`) already exists from revision `20261108_0910_declarative_packs_and_workflows_v2.py`.
- The `spec_jsonb` JSONB column natively serializes the enriched `WorkflowDefinitionV2` (`orchestration_type`, `reflexive_objective`, `allowed_delegate_agents`) without requiring a new destructive Alembic revision.
- Explicitly added `"workflow_definitions_v2"` to `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `infra/scripts/maintenance/09_reset_db_first_boot.py` to guarantee Day 0 ground truth (`pnpm db:reset`).

### 2.2 Hexagonal Core, Connectors & Packs (`packages/orcia-core`, `packages/orcia-connectors`, `packs/`)
1. **`packages/orcia-core/src/orcia_core/workflows/schemas_v2.py`**:
   - Defined `ProcessOrchestrationType(StrEnum)` (`NON_DETERMINISTIC = "non_deterministic"`, `DETERMINISTIC_DBOS = "deterministic_dbos"`).
   - Enriched `WorkflowDefinitionV2` with `orchestration_type`, `reflexive_objective: str | None = None`, and `allowed_delegate_agents: list[str] = Field(default_factory=list)`.
   - Re-exported `ProcessOrchestrationType` in `orcia_core/workflows/__init__.py` and `orcia_core/agents/reflexive_schemas.py`.
2. **`packages/orcia-core/src/orcia_core/ports/bounded_workflow_port.py`**:
   - Defined domain DTOs (`SubStepAgentExecutionOutcome`, `BoundedWorkflowLaunchInput`, `UnifiedProcessRunResult`) and the `BoundedWorkflowLauncherPort` `Protocol` with zero `orcia_connectors` dependencies.
3. **`packages/orcia-connectors/src/orcia_connectors/bounded_workflow_models.py` & `bounded_workflow_v2.py`**:
   - Split Pydantic models (`SubStepExecutionRecord` enriched with `reflexive_execution_id: str | None = None`, `BoundedWorkflowRunState` enriched with `orchestration_type`, `reflexive_execution_id`, `trace_events`) into `bounded_workflow_models.py` (re-exported in `bounded_workflow_v2.py`).
   - Implemented **Encapsulation Principle 7** in `run_bounded_workflow_v2` / `BoundedWorkflowLauncherAdapter`: when an active sub-step has `step_executor_type == "agent_executor"` and an internal reflexive runner is provided (`allow_sub_agent_delegation=False`), only the final `ClaimCheckPointer` and `reflexive_execution_id` are persisted in `SubStepExecutionRecord` (without polluting durable state with the internal scratchpad).
4. **`packages/orcia-core/src/orcia_core/agents/process_dispatcher.py`**:
   - Implemented `ProcessExecutionDispatcher`:
     - `NON_DETERMINISTIC`: runs `NonDeterministicReflexiveRuntime` (`allow_sub_agent_delegation=True`, `available_delegate_agents=tuple(workflow.allowed_delegate_agents)`, `effort_level=workflow.effort`), submits the consolidated Markdown deliverable to `GatePipelineExecutor.execute_pipeline` (with deterministic self-healing capped at 3 attempts + Hunters), persists the corrected deliverable in `ClaimCheckStorageService` if needed, and returns `UnifiedProcessRunResult` (`WAITING_FINAL_ANCHOR` / `COMPLETED_APPROVED` / `FAILED_GATES`).
     - `DETERMINISTIC_DBOS`: delegates via `BoundedWorkflowLauncherPort` while injecting an internal reflexive runner for `agent_executor` sub-steps (`allow_sub_agent_delegation=False`).
5. **`packages/orcia-core/src/orcia_core/workflows/_internal/sql_workflows_v2.py`**:
   - Implemented `SqlWorkflowDefinitionsV2Store` (read + idempotent upsert by `(workflow_id, version)` with `UUIDv7` primary key on PostgreSQL 18).
6. **Declarative Packs (`packs/`)**:
   - `packs/orcia-docs/workflows/wf-generate-orcia-documentation.yaml` $\rightarrow$ `orchestration_type: non_deterministic`, explicit business `reflexive_objective`, `allowed_delegate_agents: [redacteur-documentation-orcia]`.
   - `packs/sdlc/workflows/{wf-01-qualification-prd,wf-03-etude-architecture,wf-06-decoupe-us,wf-08-dev-external-gate}.yaml` $\rightarrow$ `orchestration_type: deterministic_dbos`.

### 2.3 FastAPI Backend & OpenAPI Client (`apps/api`, `packages/api-client`)
1. **`apps/api/src/orcia_api/schemas/process_studio_v2.py` & `dependencies/workflows_v2.py` & `routers/workflows.py`**:
   - Extended `SaveWorkflowV2Request` (backward-compatible) with `orchestration_type`, `reflexive_objective`, `allowed_delegate_agents`, `effort`.
   - Protected all mutation routes (`PUT /api/v1/workflows/v2/{workflow_id}`, `POST /api/v1/workflows/v2/{workflow_id}/runs`, `POST /api/v1/runs/{run_id}/hitl-signal`) with `_enforce_not_observer` (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` RFC 9457 `application/problem+json` with `trace_id`).
   - Wired `GET/PUT /api/v1/workflows/v2*` to `SqlWorkflowDefinitionsV2Store` (seeded from declarative packs + persisted SQL overrides) and wired `POST /api/v1/workflows/v2/{workflow_id}/runs` to `ProcessExecutionDispatcher` (connected to `ReflexiveExecutionContext` so the execution trace can also be queried via `/api/v1/executions/{id}/trace`).
2. **TypeScript SDK (`scripts/export_openapi.py` & `packages/api-client`)**:
   - Regenerated `openapi.json` and `packages/api-client/src/generated/` (`0-diff` gate).
   - Created `packages/api-client/src/domains/workflowsV2.ts` and exposed `client.workflowsV2` on `createOrciaApiClient`.

### 2.4 Direction C SPA Interface & Bilingual Dictionary (`apps/web`)
1. **`apps/web/src/i18n/locales/{fr,en}.ts` & `types.ts`**:
   - Added the typed `processOrchestrationModes` section carrying the exact locked bilingual labels (`Processus piloté par l'objectif (adaptatif)` / `Piloté par l'objectif` vs `Processus piloté par les jalons (étapes garanties)` / `Piloté par les jalons`, and EN equivalents `Goal-driven process (adaptive)` / `Goal-driven` vs `Milestone-driven process (guaranteed steps)` / `Milestone-driven`), with `0` technical jargon.
2. **5-Block Studio (`apps/web/src/features/processes/studio/`)**:
   - Split `WorkflowFiveBlocksCanvas.tsx` into `< 350`-line subcomponents.
   - Integrated `WorkflowOrchestrationModeSelector` at the top of the canvas (`data-testid="workflow-orchestration-mode-selector"`, `data-testid="mode-option-goal-driven"`, `data-testid="mode-option-milestone-driven"`) with `<OrciaIcon />` and `tokens.css` CSS variables.
   - Adapted only **Block 2** (`WorkflowBlock2ExecutionSection.tsx`) according to the active mode while preserving drafts for both modes in memory when switching back and forth.
   - Wired saving and rehydration to `@orcia/api-client` (`client.workflowsV2.listWorkflows()`, `client.workflowsV2.saveWorkflow(...)`) with an explicit status banner (zero `.catch(() => undefined)`).
3. **Processes Hub & Execution Drawer (`ProcessesHubPage.tsx`, `ProcessCatalogCardGrid.tsx`, `InteractiveRunDrawer.tsx`)**:
   - Rehydrated the process list from `client.workflowsV2.listWorkflows()`, displayed the short mode badge (`Piloté par l'objectif` / `Piloté par les jalons`) on each card, and supported launching/monitoring both modes in `InteractiveRunDrawer.tsx` via `client.workflowsV2.launchWorkflowRun(...)` and `client.workflowsV2.sendRunHitlSignal(...)`.

---

## 3. Summary of Changes & Results

### 3.1 Summary Table of Created and Modified Files

| File | Action & Size | Role & Responsibility |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/workflows/schemas_v2.py` & `__init__.py` | Modification (`310` l.) | Definition of `ProcessOrchestrationType` (`non_deterministic` vs `deterministic_dbos`), backward-compatible enrichment of `WorkflowDefinitionV2` (`orchestration_type`, `reflexive_objective`, `allowed_delegate_agents`), and preservation in `fork_workflow_as_draft`. |
| `packages/orcia-core/src/orcia_core/ports/bounded_workflow_port.py` & `__init__.py` | Creation (`115` l.) | Pure hexagonal port `BoundedWorkflowLauncherPort` and DTOs (`SubStepAgentExecutionOutcome`, `BoundedWorkflowLaunchOutcome`, `UnifiedProcessRunResult`) with zero `orcia_connectors` imports. |
| `packages/orcia-core/src/orcia_core/agents/process_dispatcher.py` & `_internal/dispatcher_helpers.py` | Creation (`234` l. / `173` l.) | `ProcessExecutionDispatcher` routing goal-driven processes (`NonDeterministicReflexiveRuntime` with `depth <= 1` delegation + `GatePipelineExecutor` `3x` self-healing + `ClaimCheckStorageService`) and milestone-driven processes (`BoundedWorkflowLauncherPort` with encapsulated internal reflexive runner). |
| `packages/orcia-core/src/orcia_core/workflows/_internal/sql_workflows_v2.py` | Creation (`134` l.) | PostgreSQL 18 adapter `SqlWorkflowDefinitionsV2Store` (`UUIDv7`, `INSERT ... ON CONFLICT (workflow_id, version) DO UPDATE` on `workflow_definitions_v2`). |
| `packages/orcia-connectors/src/orcia_connectors/bounded_workflow_models.py`, `bounded_workflow_hitl.py` & `bounded_workflow_v2.py` | Split & Mod. (`260` l. / `325` l. / `252` l.) | Modular split under `350` lines, implementation of `BoundedWorkflowLauncherAdapter` and **Encapsulation Principle 7** (`SubStepExecutionRecord` persists only `ClaimCheckPointer` + `reflexive_execution_id`, `0` scratchpad bloat). |
| `packs/orcia-docs/workflows/wf-generate-orcia-documentation.yaml` & `packs/sdlc/workflows/*.yaml` | Modification | Switched `wf-generate-orcia-documentation.yaml` to `orchestration_type: non_deterministic` (`reflexive_objective` + `allowed_delegate_agents: [redacteur-documentation-orcia]`) and explicitly declared `orchestration_type: deterministic_dbos` on the 4 `packs/sdlc` workflows. |
| `apps/api/src/orcia_api/routers/workflows.py`, `_workflows_helpers.py`, `dependencies/reflexive_execution.py` & `09_reset_db_first_boot.py` | Split & Mod. (`305` l. / `93` l. / `148` l.) | Composition Root `Depends` injection (`get_workflows_v2_sql_store`, `get_process_execution_dispatcher`), `_enforce_not_observer` RBAC guard (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` RFC 9457), PG18 persistence on `GET/PUT /api/v1/workflows/v2*`, and Day 0 reset (`workflow_definitions_v2`). |
| `packages/api-client/src/domains/workflowsV2.ts` & `src/generated/process_studio_v2.d.ts` | Creation (`79` l.) & Regeneration (`0-diff`) | Automatic OpenAPI 3.1 regeneration and typed SDK `workflowsV2` domain (`listWorkflowsV2`, `getWorkflowV2`, `saveWorkflowV2`, `runWorkflowV2WhatIf`, `launchWorkflowV2Run`, `getRunState`, `sendRunHitlSignal`). |
| `apps/web/src/i18n/locales/process_orchestration_modes_labels.ts`, `fr.ts`, `en.ts`, `types.ts` & `index.tsx` | Creation (`120` l.) & Mod. | Locked bilingual dictionary `processOrchestrationModes` (`Piloté par l'objectif` / `Goal-driven` vs `Piloté par les jalons` / `Milestone-driven`, `0` technical jargon) and preservation of parent locale in `I18nProvider`. |
| `apps/web/src/features/processes/` (`ProcessesHubPage.tsx`, `ProcessCatalogCardGrid.tsx`, `studio/WorkflowFiveBlocksCanvas.tsx`, `studio/useStudioWorkflowController.ts`, `studio/WorkflowOrchestrationModeSelector.tsx`, `studio/WorkflowBlock2ExecutionSection.tsx`, `studio/WorkflowBlocks1345Sections.tsx`, `studio/WorkflowPreviewAndWhatIfPanels.tsx`, `studio/WorkflowStudioHeaderBar.tsx`, `studio/studioLabelsAndMappers.ts`, `studio/studioCatalogLabels.ts`) | Creation & Split (`< 350` l. each) | Modular refactor under `350` lines/file: 2-card segmented selector (`WorkflowOrchestrationModeSelector` with `<OrciaIcon />` and `ⓘ` contextual help), adaptive Block 2 preserving inputs when switching back and forth, mode badges on `/processes`, and `@orcia/api-client` persistence surviving `F5`. |
| `tests/unit/core/test_process_orchestration_dispatcher.py`, `tests/unit/connectors/test_bounded_workflow_v2_encapsulation.py`, `tests/integration/api/test_story_16_3_dual_mode_processes_api.py`, `apps/web/src/__tests__/story-16-3-dual-mode-processes-studio.test.tsx` & `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` | Creation & Update | Complete Layer 1a (`Python pytest`), Layer 1b (`Vitest`), Layer 2 (`Testcontainers PG18 + Redis 7.4`), and Layer 5 (`Playwright E2E` bi-server Chromium) test suites. |

### 3.2 Quantitative Results, Metrics & Quality
- **Strictly controlled file sizes (`< 350` lines per created or refactored source file)**:
  - Backend: `process_dispatcher.py` (`234` l.), `dispatcher_helpers.py` (`173` l.), `bounded_workflow_port.py` (`115` l.), `sql_workflows_v2.py` (`134` l.), `bounded_workflow_v2.py` (`252` l.), `bounded_workflow_models.py` (`260` l.), `bounded_workflow_hitl.py` (`325` l.), `routers/workflows.py` (`305` l.), `routers/_workflows_helpers.py` (`93` l.), `dependencies/reflexive_execution.py` (`148` l.).
  - Frontend: `ProcessesHubPage.tsx` (`331` l.), `ProcessCatalogCardGrid.tsx` (`248` l.), `WorkflowFiveBlocksCanvas.tsx` (`174` l.), `useStudioWorkflowController.ts` (`246` l.), `WorkflowOrchestrationModeSelector.tsx` (`179` l.), `WorkflowBlock2ExecutionSection.tsx` (`325` l.), `WorkflowBlocks1345Sections.tsx` (`240` l.), `WorkflowPreviewAndWhatIfPanels.tsx` (`169` l.), `WorkflowStudioHeaderBar.tsx` (`197` l.), `studioLabelsAndMappers.ts` (`323` l.), `studioCatalogLabels.ts` (`110` l.), `workflowsV2.ts` (`79` l.).
- **Epic 16 / Story 16.3 unit coverage**: **`91.58%`** (`>= 90%` required; `bounded_workflow_port.py`: `100%`, `sql_workflows_v2.py`: `98%`, `schemas_v2.py`: `98%`, `reflexive_schemas.py`: `98%`, `bounded_workflow_hitl.py`: `95%`, `process_dispatcher.py`: `93%`).
- **Static analysis, strict typing & modular boundaries**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **`0` errors** (`700` compliant files).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **`0` errors** across `294` source files.
  - `.venv/bin/lint-imports`: **`5 contracts kept, 0 broken`** (`AD-19` & `AD-20`).
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff`**.
  - `lint_spine.py`: **`0` findings** (`ok: true`).

### 3.3 Full-Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a & 1b (Python & TypeScript/Vitest Unit Tests)**:
  - Python: **`36 passed`** (`91.58%` coverage) validating `WorkflowDefinitionV2` defaults and fork, `ProcessExecutionDispatcher` routing (`NON_DETERMINISTIC` with 1-level delegation + `3x` deterministic self-healing + `FAILED_GATES` + `ClaimCheckPointer`, vs `DETERMINISTIC_DBOS`), **Encapsulation Principle 7** (`0` scratchpad bloat in `SubStepExecutionRecord`, `allow_sub_agent_delegation=False` in sub-step), loading of `orcia-docs` and `sdlc` packs, domain isolation (`0` forbidden words in `orcia-core`), and AST anti-patterns audit.
  - TypeScript Monorepo (`pnpm turbo run lint typecheck test`): **`9/9` green tasks** (`136 passed` total: `73` `@orcia/ui`, `8` `@orcia/api-client`, `55` `@orcia/web` including `story-16-3-dual-mode-processes-studio.test.tsx`, `design-system-look-and-feel-isolation.test.tsx`, and `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18 + Redis 7.4`)**:
  - `.venv/bin/pytest tests/integration/api/test_story_16_3_dual_mode_processes_api.py -v`: **`1 passed` (`12.75s`)** on real `pgvector/pgvector:pg18` + `redis:7.4.2-alpine` containers, verifying: dual-mode `GET /api/v1/workflows/v2`, `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` (`application/problem+json` + `trace_id`) rejection for `claire` on `PUT` and `POST .../runs`, draft toggle and `PUT` save in `workflow_definitions_v2` verified by direct SQL `SELECT` (`Guardrail #2`), full execution of a goal-driven process (`wf-generate-orcia-documentation` $\rightarrow$ `reflexive_execution_sessions`) and a milestone-driven process (`wf-03-etude-architecture` with Principle 7 encapsulated sub-steps), `F5` survival on a fresh `create_app()` instance (`Guardrail #3`), and Day 0 reset via `09_reset_db_first_boot.py` (`Guardrail #4`).
- **Layer 5 (Real Bi-Server Playwright E2E)**:
  - `pnpm --filter @orcia/web exec playwright test e2e/09-pack-builder-and-contextual-help.spec.ts e2e/11-screens-smoke-without-server-errors.spec.ts --project=desktop-cockpit`: **`2 passed (30.5s)`** on the real bi-server stack (PostgreSQL 18 + Redis 7.4 + FastAPI + Vite + Chromium), proving jargon-free badge rendering on `/processes`, `Piloté par l'objectif` / `Piloté par les jalons` toggling in `/processes/studio/wf-01-qualification-prd`, real PostgreSQL 18 persistence after `localStorage.removeItem` + `page.reload()`, opening/closing of `ⓘ` contextual help, and `0` HTTP `>= 500` errors.
- **Post-Implementation GitNexus Audit (`Guardrail #1`) & Site Sync**:
  - `npx gitnexus analyze` + `gitnexus.impact({target: "SqlWorkflowDefinitionsV2Store", direction: "upstream"})` & `gitnexus.impact({target: "ProcessExecutionDispatcher", direction: "upstream"})`: active non-test callers confirmed in `apps/api/src/orcia_api/dependencies/reflexive_execution.py` and `apps/api/src/orcia_api/routers/workflows.py` (`0` orphan SQL adapters or services).
  - `pnpm site:sync && pnpm site:check` & `.venv/bin/python scripts/check_implementation_docs.py`: **`0` errors**.
