# Story 6.2 — Complete FinOps Accounting (Setup Cost + Run Cost vs TTM) & Budget / Anti-Loop Circuit Breakers

> **File naming convention (Mandatory — created BEFORE any application code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/6-2-comptabilité-finops-complète-coût-de-setup-coût-de-run-vs-tt-tech-lead-report.md`

- **Date**: 2026-11-16
- **Story / Sprint Key**: `6-2-comptabilité-finops-complète-coût-de-setup-coût-de-run-vs-tt` (`Epic 6`)
- **Capability(ies)**: `CAP-200` (Consolidated FinOps accounting & governance circuit breakers) — classification: `feature` (see `AGENTS.md` §5 and `capabilities.yaml`)
- **Author / Context**: Winston (`bmad-agent-architect` 🏗️) & Sally (`bmad-agent-ux-designer` 🎨). Calculation of the complete economic equation (amortized Setup + consolidated token/human Run vs TTM baseline), 4-level hierarchical budget circuit breaker (`GLOBAL -> BU -> TEAM -> WORKSPACE`), anti-loop agent counter (`max_agent_retries`, default: 3) with `PAUSED_BUDGET_EXCEEDED` and `PAUSED_MAX_RETRIES` statuses, explicit override protocol (`POST /runs/{id}/budget-override`), splitting of `cognitive_router.py` (< 350 lines), and `@orcia/ui` FinOps dashboard mounted on `/finops` with KPI hiding when `total == 0`. Covers `FR-26`, `AD-10`, `AD-12`, `AD-17`, `AD-19`, `AD-21`, `SM-1`, `SM-5`, `UX-DR1`, and `UX-DR3`.
- **Associated Commits**: `pending-implementation`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
Managing the profitability of assisted or autonomous processes requires going beyond simply summing LLM API invoices:
1. **Incomplete economic equation**: If the initial engineering cost (workflow Setup) and the value of human time spent in review/arbitration are omitted, the reported ROI is artificially inflated. Corporate goal `SM-1` requires measuring a genuine $\ge 25\%$ reduction in total cost compared to the reference manual baseline.
2. **Risk of uncontrolled financial drift**: During repeated autonomous corrections or cascading escalations (`auto -> complex`), a Run can consume substantial sums within minutes. The organization requires a deterministic circuit breaker that warns preventively ($80\%$ alert threshold) and blocks strictly ($100\%$ hard cap), automatically suspending the step and Run in `PAUSED_BUDGET_EXCEEDED`.
3. **Protection against infinite agent loops**: An agent that repeatedly fails to pass a deterministic or agentic Gate must be halted after `max_agent_retries` (default: 3), transitioning to `PAUSED_MAX_RETRIES` with owner notification.
4. **Audited budget extension protocol**: Resuming a suspended Run requires an explicit human action from a contributor or owner (`POST /api/v1/runs/{run_id}/budget-override`), recorded immutably in `finops_budget_overrides`.
5. **Direction C Ergonomics & Empty State**: The current `/finops` screen is an empty shell backed by a volatile store (`orcia.finops.overview.v1`). It must be replaced by a full tabbed governance dashboard, hiding header counters when `total == 0`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `CognitiveModelRouterService` (`packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py`): 511 lines. High risk of exceeding complexity limits. Must integrate the hierarchical circuit breaker prior to every invocation without introducing a cycle with `audit_finops`.
  - `workflow_runs.status` and `step_executions.status`: core columns impacting the DBOS engine, scheduler, and API. Expansion must strictly preserve existing statuses (`RUNNING`, `COMPLETED`, `FAILED`, `PAUSED_WAITING_FOR_HUMAN`, etc.).
  - `enforce_scope_mutation_guard`: must protect `PUT /api/v1/finops/budgets`, `PUT /api/v1/finops/baselines`, and `POST /api/v1/runs/{id}/budget-override` against any observer access (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`).
- **Exploration & Observed Volumes**:
  - All financial data must be modeled as `NUMERIC(12, 6)` and handled via `decimal.Decimal` in Python to eliminate any floating-point rounding drift.
  - The `workflow_runs` table already has a `budget_max_usd NUMERIC(12, 6)` column that will serve as the default cap for the Run.
- **Refactoring & Emerging Technical Debt Mitigation Opportunities**:
  - **Splitting `cognitive_router.py`**: extraction of `_cognitive_budget_guard.py` (~150 lines), bringing `cognitive_router.py` down to $< 350$ lines.
  - **Reset script `09_reset_db_first_boot.py`**: addition of the 3 new mutable tables (`finops_budget_overrides`, `finops_workflow_baselines`, `finops_scope_budgets`) at the head of the `ORDERED_MUTABLE_TABLES_TO_CLEAR` tuple.

---

## 2. Implementation Plan

### 2.1 Data Schema & Linear Alembic Migrations
- Creation of `infra/migrations/versions/20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py` (`down_revision = "20261116_0601"`):
  - Status constraint expansion:
    - `workflow_runs.status`: addition of `'PAUSED_MAX_RETRIES'`.
    - `step_executions.status` (`ck_step_executions_status`): addition of `'PAUSED_BUDGET_EXCEEDED'` and `'PAUSED_MAX_RETRIES'`.
  - `finops_scope_budgets` table:
    - `id UUID PRIMARY KEY`, `scope_type VARCHAR(32) NOT NULL CHECK (scope_type IN ('GLOBAL', 'BU', 'TEAM', 'WORKSPACE'))`, `scope_id UUID NULL`, `monthly_budget_usd NUMERIC(12, 6) NOT NULL`, `warning_threshold_pct INTEGER NOT NULL DEFAULT 80`, `hard_stop_pct INTEGER NOT NULL DEFAULT 100`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
    - Constraint `UNIQUE (scope_type, scope_id)`.
  - `finops_workflow_baselines` table:
    - `id UUID PRIMARY KEY`, `workflow_definition_id UUID NOT NULL REFERENCES workflow_definitions(id) ON DELETE CASCADE`, `scope_id UUID NULL REFERENCES workspaces(id) ON DELETE CASCADE`, `manual_time_minutes INTEGER NOT NULL`, `manual_cost_usd NUMERIC(12, 6) NOT NULL`, `target_ttm_reduction_pct INTEGER NOT NULL DEFAULT 25`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
  - `finops_budget_overrides` table:
    - `id UUID PRIMARY KEY`, `run_id UUID NOT NULL REFERENCES workflow_runs(id) ON DELETE CASCADE`, `requested_by UUID NOT NULL REFERENCES users(id)`, `approved_by UUID NOT NULL REFERENCES users(id)`, `override_amount_usd NUMERIC(12, 6) NOT NULL`, `reason TEXT NOT NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
  - Update of `infra/scripts/maintenance/09_reset_db_first_boot.py` adding these 3 tables to `ORDERED_MUTABLE_TABLES_TO_CLEAR`.

### 2.2 Hexagonal Domain Core, Orchestration & Workers
- **Kernel/Orchestration Enums & Models**:
  - Update of `packages/orcia-core/src/orcia_core/kernel/enums.py` and `orchestration/models.py` with `PAUSED_BUDGET_EXCEEDED` and `PAUSED_MAX_RETRIES` statuses.
- **Extraction & Implementation of the Budget Guard**:
  - Creation of `packages/orcia-core/src/orcia_core/orchestration/_cognitive_budget_guard.py` (< 300 lines).
  - Verification of hierarchical caps before each LLM call or effort escalation (`fast`, `default`, `balanced`, `deep`).
  - Immediate suspension upon crossing the hard cap and emission of `BudgetCircuitTripped` to `domain_events_outbox`.
  - Automatic agent stop after `max_agent_retries` (default: 3) transitioning to `PAUSED_MAX_RETRIES`.
- **FinOps Accounting Service (`packages/orcia-core/src/orcia_core/audit_finops/`)**:
  - `finops_accounting_service.py`: full monetary calculation in `Decimal` (`NUMERIC(12, 6)`) following the 3-component equation (amortized Setup + consolidated Run + valued Human time) and TTM delta vs declared baseline.
  - `budget_guard_service.py`: implements `BudgetCircuitGuardPort` (defined in `orcia_core/ports/finops_telemetry.py`).
  - `_internal/sql_finops_accounting.py`: asynchronous SQL queries breaking down costs by Step, Tier, Effort, Run, Workflow, and Team/BU.

### 2.3 Backend API Layer, Security & Contracts
- **RFC 9457 Schemas (`apps/api/src/orcia_api/schemas/finops.py`)**:
  - `FinopsOverviewResponse`, `FinopsBreakdownResponse`, `UpdateScopeBudgetRequest`, `SetWorkflowBaselineRequest`, `BudgetOverrideRequest`, `BudgetOverrideResponse`.
- **FastAPI Router (`apps/api/src/orcia_api/routers/finops.py`)**:
  - `GET /api/v1/finops/dashboard` (consolidated view and breakdowns).
  - `PUT /api/v1/finops/budgets` (budget cap configuration, protected by `enforce_scope_mutation_guard`).
  - `PUT /api/v1/finops/baselines` (manual baseline registration, protected by `enforce_scope_mutation_guard`).
  - `POST /api/v1/runs/{run_id}/budget-override` (budget extension authorization and resumption, protected by `enforce_scope_mutation_guard`).
- **Composition Root & Client SDK**:
  - Wiring in `apps/api/src/orcia_api/dependencies/orchestration_and_settings.py`.
  - Regeneration of the TypeScript client via `scripts/export_openapi.py` (`0-diff`).

### 2.4 User Interface & Experience (`apps/web/` & `@orcia/ui`)
- **`@orcia/ui` Components (`packages/ui/src/primitives/finops/`)**:
  - `FinopsGovernanceDashboardView.tsx`: landing shell with `OrciaTabBar`.
  - `FinopsKpiStrip.tsx`: display of the 4 KPI counters (Consolidated cost, LLM tokens, External calls, TTM savings) or strict hiding when `total == 0`.
  - `FinopsProcessAndTiersTab.tsx`: breakdown table by process, Step, cognitive Tier, and effort.
  - `FinopsBudgetPolicyModal.tsx`: accessible dialog (`OrciaDialog`) to configure budget caps and alert thresholds.
- **Mounting in `apps/web/src/features/finops/index.tsx`**:
  - Full replacement of the volatile store with the `@orcia/api-client` call (`GET /api/v1/finops/dashboard`).
  - Integration of `ContextualInfoTriggerButton` contextual help pointing to `finops-overview`.
  - Registration of props in `zero-dead-buttons-and-silent-catches-audit.test.tsx`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit Tests)**:
  - `test_story_6_2_finops_accounting_decimal.py`: deterministic and `hypothesis` tests verifying the absence of rounding errors in `Decimal` calculations.
  - `test_story_6_2_budget_circuit_guards.py`: validation of `PAUSED_BUDGET_EXCEEDED` and `PAUSED_MAX_RETRIES` suspensions.
- **Layer 1b (TS Component Tests `Vitest`)**:
  - Rendering of the FinOps dashboard, opening of the budget modal, and page reload survival (`F5`).
- **Layer 2 (`testcontainers` Integration PostgreSQL 18 + Redis)**:
  - `test_story_6_2_finops_postgres18.py`: simulation of a budget overrun, verification of database suspension, resumption via `POST /budget-override`, and transition to `RUNNING`.
- **Layer 4 (Deterministic Evals `$0`)**:
  - `tests/evals/test_story_6_2_cognitive_escalation_finops.py`: deterministic evaluation with LLM cassette validating cognitive escalation cost attribution.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Concise Description | Lines (`wc -l`) |
| :--- | :--- | :--- | :--- |
| `infra/migrations/versions/20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py` | Creation | Reversible Alembic migration creating `finops_scope_budgets`, `finops_workflow_baselines`, `finops_budget_overrides`, and expanding run statuses | 290 |
| `infra/scripts/maintenance/09_reset_db_first_boot.py` | Modification | Registration of the 3 mutable tables in `ORDERED_MUTABLE_TABLES_TO_CLEAR` | 276 |
| `packages/orcia-core/src/orcia_core/kernel/enums.py` | Modification | Addition of `PAUSED_BUDGET_EXCEEDED` and `PAUSED_MAX_RETRIES` statuses | 162 |
| `packages/orcia-core/src/orcia_core/orchestration/models.py` | Modification | Integration of `PAUSED_MAX_RETRIES` into `WorkflowRunStatus` | 303 |
| `packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py` | Refactoring | Modular split of the cognitive router reduced to 254 lines | 254 |
| `packages/orcia-core/src/orcia_core/orchestration/_cognitive_budget_guard.py` | Creation | Extraction of the hierarchical budget guard and anti-loop circuit breaker | 274 |
| `packages/orcia-core/src/orcia_core/orchestration/_cognitive_router_execution.py` | Creation | Cognitive escalation execution loop and DBOS retry handling | 192 |
| `packages/orcia-core/src/orcia_core/orchestration/_cognitive_router_models.py` | Creation | Dataclasses, types, and `make_paused_outcome` factory | 162 |
| `packages/orcia-core/src/orcia_core/audit_finops/finops_accounting_service.py` | Creation | 3-component economic equation calculation engine in `Decimal` | 327 |
| `packages/orcia-core/src/orcia_core/audit_finops/budget_guard_service.py` | Creation | Hexagonal implementation of `BudgetCircuitGuardPort` | 101 |
| `packages/orcia-core/src/orcia_core/audit_finops/finops_models.py` | Creation | Immutable FinOps domain dataclasses in strict `Decimal` | 142 |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_finops_accounting.py` | Creation | SQL aggregation, budget upsert, and override recording queries | 343 |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_finops_dashboard.py` | Creation | Consolidated dashboard SQL aggregation queries | 240 |
| `packages/ui/src/primitives/finops/FinopsGovernanceDashboardView.tsx` | Creation | FinOps dashboard shell with tabs and contextual help | 337 |
| `packages/ui/src/primitives/finops/FinopsKpiStrip.tsx` | Creation | 4-KPI strip with strict hiding on empty state (`total == 0`) | 184 |
| `packages/ui/src/primitives/finops/FinopsProcessAndTiersTab.tsx` | Creation | Tables broken down by process and cognitive tiers/effort | 198 |
| `packages/ui/src/primitives/finops/FinopsBudgetPolicyModal.tsx` | Creation | Modal for configuring budget caps and alerts | 169 |
| `packages/ui/src/primitives/finops/FinopsBudgetOverrideModal.tsx` | Creation | Budget extension approval modal for Run resumption | 117 |
| `apps/api/src/orcia_api/schemas/finops.py` | Creation | RFC 9457 Pydantic v2 transport schemas for FinOps | 215 |
| `apps/api/src/orcia_api/routers/finops.py` | Creation | FastAPI router `/api/v1/finops/*` with `_enforce_finops_mutation_guard` | 298 |
| `apps/web/src/features/finops/index.tsx` | Refactoring | Real wiring of the dashboard to `@orcia/api-client` with F5 survival | 185 |
| `apps/web/src/i18n/locales/finops_labels.ts` | Creation | Jargon-free i18n dictionary for the FinOps domain | 245 |
| `tests/unit/test_story_6_2_finops_accounting_decimal.py` | Creation | `hypothesis` unit tests on `Decimal` calculations and FinOps services | 320 |
| `tests/unit/test_story_6_2_budget_circuit_guards.py` | Creation | Unit tests for circuit breakers, anti-loops, and SQL reversibility | 294 |
| `tests/integration/api/test_story_6_2_finops_postgres18.py` | Creation | Real `testcontainers` PostgreSQL 18 integration tests | 342 |
| `tests/evals/test_story_6_2_cognitive_escalation_finops.py` | Creation | $0 deterministic evaluation on a cognitive escalation scenario | 138 |
| `apps/web/src/__tests__/story-6-2-finops-dashboard-kpis-and-modals.test.tsx` | Creation | Vitest tests for dashboard, empty KPI hiding, and F5 survival | 229 |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**: **90.40%** achieved on `packages/orcia-core/src/orcia_core/audit_finops` (minimum threshold $\ge 90\%$ met, 34 tests passed).
- **File Size & Modularity**: **100% of files $< 350$ lines** (`wc -l`). `cognitive_router.py` was reduced from 511 to 254 lines via satellite modules `_cognitive_budget_guard.py` (274 L), `_cognitive_router_execution.py` (192 L), `_cognitive_router_models.py` (162 L), `_cognitive_router_proc01.py` (108 L), and `_cognitive_router_registry.py` (107 L).
- **Direction C Design System & Visual Isolation**:
  - `grep -rn "#[0-9a-fA-F]\{3,8\}" packages/ui/src/primitives/finops/`: **0 occurrences** (100% bare CSS tokens `var(--color-...)` with no hardcoded hex colors).
  - Complete removal of English technical parentheses in scope selectors (`"Plateforme entière"`, `"Direction"`, `"Équipe"`, `"Espace"` in FR, `"Entire platform"`, `"Business unit"`, `"Team"`, `"Workspace"` in EN via typed `labels` prop from `finops_labels.ts`).
- **Static Quality & Architecture**:
  - `ruff check .` & `ruff format --check .`: **0 errors, 896 compliant files**
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **0 errors across 384 source files**
  - `lint-imports`: **5 AD-19/AD-20 architectural contracts verified, 0 broken**
  - `lint_spine.py`: **ok: true, 0 findings**
  - `pnpm site:sync && pnpm site:check`: **0 findings**, `/showcase` catalog synchronized
  - Schemathesis Layer 3 Contract Tests: **2 passed in 48.12s** (`test_openapi_client_zero_diff_gate` + `test_schemathesis_openapi_contract_compliance`)
  - Frontend Vitest Tests `@orcia/ui`: **25 suites passed (107 tests)** (including `ui-isolation.test.ts`)
  - Frontend Vitest Tests `apps/web`: **42 tests passed** (including `design-system-look-and-feel-isolation`, `zero-dead-buttons-and-silent-catches-audit`, `i18n-and-shell`, and `story-6-2-finops-dashboard-kpis-and-modals`)
  - `pnpm turbo run lint typecheck`: **6/6 tasks passed successfully**

### 3.3 Validation & Test Procedure Across the Entire Pyramid (`AD-17`)
- **Layer 1a (Python Unit & Hypothesis)**:
  - `test_story_6_2_finops_accounting_decimal.py` (7 tests): strict `Decimal` arithmetic validation (6 USD decimals, 2 EUR decimals), absence of floating-point drift proven by `hypothesis`, 3-component equation (amortized Setup + consolidated Run + valued Human time), precision overflow handling via `ValidationDomainError`.
  - `test_story_6_2_budget_circuit_guards.py` (4 tests): anti-loop circuit breaker `PAUSED_MAX_RETRIES` test (threshold at 3 attempts), hierarchical thresholds (80% Outbox/SSE alert, 100% `PAUSED_BUDGET_EXCEEDED` suspension), and full `upgrade()` / `downgrade()` reversibility of Alembic migration 6.2.
- **Layer 1b (React Vitest Components)**:
  - `story-6-2-finops-dashboard-kpis-and-modals.test.tsx` (5 tests): verification of strict hiding of the 4 KPI counters in empty state (`data-testid="finops-empty-state"`), opening and validation of forms with anti-LastPass attributes, RFC 9457 error alert display, and full survival across URL refresh (`unmount()` $\rightarrow$ `render()`).
  - `zero-dead-buttons-and-silent-catches-audit.test.tsx` (7 tests): validation of zero dead buttons or omitted callbacks.
- **Layer 2 (PostgreSQL 18 `testcontainers` Integration)**:
  - `test_story_6_2_finops_postgres18.py` (3 tests):
    1. `test_finops_dashboard_and_scope_budgets_postgres18`: querying the consolidated dashboard and real persistence of scope budgets (`GLOBAL`, `WORKSPACE`).
    2. `test_finops_run_pause_and_budget_override_postgres18`: effective suspension of a Run in `PAUSED_BUDGET_EXCEEDED`, call to `POST /api/v1/runs/{id}/budget-override`, database recording in `finops_budget_overrides`, reactivation of the Run to `RUNNING` status, and emission of `BudgetOverrideApproved` outbox event.
    3. `test_finops_observer_mode_mutation_forbidden_403`: immediate rejection with `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` for the `READ_ONLY_OBSERVER` profile.
- **Layer 3 (OpenAPI 3.1 API Contracts & Schemathesis)**:
  - Fuzzing of all 230 OpenAPI operations with `Schemathesis` and verification of `0-diff` SDK alignment.
- **Layer 4 (Deterministic Evals `$0`)**:
  - `test_story_6_2_cognitive_escalation_finops.py`: deterministic verification with LLM cassette of `auto` cognitive escalation (`simple -> medium -> complex`) and exact cost/token accounting breakdown.
