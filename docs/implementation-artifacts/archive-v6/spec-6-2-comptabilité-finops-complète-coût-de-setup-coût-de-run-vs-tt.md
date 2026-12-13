---
story_key: "6-2-comptabilité-finops-complète-coût-de-setup-coût-de-run-vs-tt" # <!-- markdown-english-ignore -->
status: "ready-for-dev"
epic: "epic-6"
title: "Story 6.2: Complete FinOps Accounting (Setup Cost + Run Cost vs TTM) & Budgetary / Anti-Loop Circuit Breakers"
date: "2026-11-16"
authors:
  - "Winston (bmad-agent-architect 🏗️)"
  - "Sally (bmad-agent-ux-designer 🎨)"
capabilities:
  - "CAP-200"
---

# Implementation Specification — Story 6.2: Complete FinOps Accounting (Setup Cost + Run Cost vs TTM) & Budgetary / Anti-Loop Circuit Breakers

- **Story Key**: `6-2-comptabilité-finops-complète-coût-de-setup-coût-de-run-vs-tt`
- **Epic**: Epic 6 — Executive Governance, Immutable Auditable Provenance, Consolidated FinOps & Human Reversibility
- **Linked Capability**: `CAP-200` (Consolidated FinOps dashboard & governance circuit breakers)
- **Architectural References**: `FR-26`, `AD-10`, `AD-12`, `AD-17`, `AD-19`, `AD-21`, `SM-1`, `SM-5`, `UX-DR1`, `UX-DR3`

---

## 1. Intent & Boundaries

### 1.1 Problem & Approach
Multi-agent orchestration processes consume heterogeneous resources whose true cost remains opaque unless it accounts for initial engineering time (Setup), token consumption, and human expert time invested during reviews and arbitrations. Without automated guardrails, agent loops or repeated resolution attempts can cause major financial overruns.
This story implements:
1. The complete economic equation in `Decimal` arithmetic (`NUMERIC(12, 6)`) combining Setup amortization, consolidated execution costs (internal tokens + valued human time), and Time-to-Market (TTM) savings relative to a declared baseline (`finops_workflow_baselines`).
2. A 4-level hierarchical budget circuit breaker (`GLOBAL -> BU -> TEAM -> WORKSPACE`) and an agent anti-loop counter (`max_agent_retries`, default: 3) automatically suspending steps into `PAUSED_BUDGET_EXCEEDED` or `PAUSED_MAX_RETRIES` status.
3. An explicit resume protocol (`POST /api/v1/runs/{run_id}/budget-override`) persisting the extension in `finops_budget_overrides` and emitting `BudgetOverrideApproved`.
4. The FinOps governance dashboard in `@orcia/ui` mounted at `/finops` with tabs, cap management modal, and an empty state hiding numeric KPIs when `total == 0`.

### 1.2 Boundaries & Constraints
- **Always (`Always`)**:
  - Perform all monetary calculations and aggregations in `Decimal` (Python) and `NUMERIC(12, 6)` (SQL) to eliminate any floating-point rounding error.
  - Protect 100% of budget and override mutations via `enforce_scope_mutation_guard` (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` in observer mode).
  - Immediately suspend the Run and step as soon as the hard cap ($100\%$) or `max_agent_retries` threshold is crossed, and notify the owner via `BudgetCircuitTripped` Outbox event and SSE (`SseBroadcastPort`).
  - Add the newly created mutable tables (`finops_scope_budgets`, `finops_workflow_baselines`, `finops_budget_overrides`) to `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `09_reset_db_first_boot.py`.
  - Isolate budget enforcement from `cognitive_router.py` by extracting `_cognitive_budget_guard.py` (< 300 lines).
  - Comply with Direction C Design Tokens (zero hex values outside `tokens.css`, `OrciaTabBar`, `OrciaDialog`).
- **Never (`Never`)**:
  - Never perform financial calculations with IEEE-754 `float` types in the database or in domain calculation services.
  - Never allow resuming a suspended Run without formal approval from an owner (`override_amount_usd > 0` and reason provided).
  - Never import `orcia_core.audit_finops` directly from `orcia_core.orchestration` or `orcia_core.permissions` without going through the hexagonal ports in `finops_telemetry.py`.
  - Never display irrelevant numeric KPIs to the user when `total == 0` (render the explicit empty state per Direction C standard).

### 1.3 I/O & Edge-Case Matrix

| Context / Trigger | Input | Expected Result | Return Code / Effect |
| :--- | :--- | :--- | :--- |
| Execution under cap | Spend $< 80\%$ of budget | Normal workflow continuation | Step running |
| Alert threshold reached | Spend $\ge 80\%$ and $< 100\%$ | Preventive Outbox alert emitted | Notification emitted, Run not suspended |
| Budget overrun | Spend $\ge 100\%$ of budget | Immediate suspension of Run and Step | Status `PAUSED_BUDGET_EXCEEDED`, SSE notification |
| Infinite agent loop | Repeated failures $> max\_retries$ (3) | Immediate suspension of Step and Run | Status `PAUSED_MAX_RETRIES`, SSE notification |
| Valid override request | `POST /budget-override` (+$50, reason) | Extension granted, status resumed to `RUNNING` | `200 OK`, `BudgetOverrideApproved` emitted |
| Observer override request | Attempt by `READ_ONLY_OBSERVER` | Formal rejection with RFC 9457 envelope | `403 Forbidden` (`ERR_OBSERVER_MODE_READ_ONLY`) |
| No executions | Viewing `/finops` on empty state | Header KPIs hidden, empty state panel | `total == 0` empty state displayed |

---

## 2. Acceptance Criteria (Given / When / Then)

### Criterion 1: Status Expansion & Alembic Relational Schema
- **Given** Alembic migration `20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py` (down_revision = `"20261116_0601"`),
- **When** the migration is applied,
- **Then** `workflow_runs.status` accepts the value `'PAUSED_MAX_RETRIES'`,
- **And** constraint `ck_step_executions_status` accepts `'PAUSED_BUDGET_EXCEEDED'` and `'PAUSED_MAX_RETRIES'`,
- **And** tables `finops_scope_budgets`, `finops_workflow_baselines`, and `finops_budget_overrides` are created with `UUIDv7` primary keys and `NUMERIC(12, 6)` amounts.

### Criterion 2: Hierarchical Budget Circuit Breaker & Preventive Alert
- **Given** a Workspace or Workflow Run with a configured budget cap,
- **When** an AI model call or step cost crosses the warning threshold ($80\%$),
- **Then** a warning `BudgetCircuitTripped` event is emitted to the Outbox and broadcast over SSE,
- **When** the cost crosses the hard cap ($100\%$),
- **Then** the circuit breaker blocks the LLM call, sets the step to `PAUSED_BUDGET_EXCEEDED`, transitions the Run to `PAUSED_BUDGET_EXCEEDED`, and broadcasts a red alert requiring human unblock.

### Criterion 3: Agent Anti-Loop Detection (`max_agent_retries`)
- **Given** a Step subjected to successive agent re-evaluations or Gate rejections,
- **When** the attempt count reaches the `max_agent_retries` ceiling (default: 3),
- **Then** the system immediately halts the autonomous correction loop,
- **And** the step and Run transition to `PAUSED_MAX_RETRIES` with notification to the owner.

### Criterion 4: Resume Protocol & Budget Extension (`Budget Override`)
- **Given** a Run suspended in `PAUSED_BUDGET_EXCEEDED`,
- **When** an authorized owner calls `POST /api/v1/runs/{run_id}/budget-override` with an `override_amount_usd` and a textual justification,
- **Then** an immutable entry is recorded in `finops_budget_overrides`,
- **And** the Run ceiling is extended by the specified amount, the Run transitions back to `RUNNING`, and the DBOS workflow deterministically resumes execution.

### Criterion 5: FinOps Dashboard & Direction C Compliance
- **Given** the `/finops` screen (`apps/web/src/features/finops/`),
- **When** executions exist,
- **Then** it displays the breakdown by Step, Cognitive Tier, effort level, Run, Workflow, and Team/BU (amortized Setup costs, Run costs in `numeric(12, 6)` USD converted to `€`, valued human time, and TTM delta),
- **When** no execution exists (`total == 0`),
- **Then** KPI counters are hidden in favor of an explicit onboarding empty state compliant with Direction C,
- **And** all budget configuration buttons open `FinopsBudgetPolicyModal` and are registered in `zero-dead-buttons-and-silent-catches-audit.test.tsx`.

---

## 3. Code Map

```
ORCIA/
├── infra/
│   ├── migrations/versions/
│   │   └── 20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py [CREATE - Alembic Migration]
│   └── scripts/maintenance/
│       └── 09_reset_db_first_boot.py                                      [MODIFY - Add 3 mutable tables]
├── packages/
│   ├── orcia-core/src/orcia_core/
│   │   ├── kernel/
│   │   │   └── enums.py                                                   [MODIFY - PAUSED_* statuses]
│   │   ├── orchestration/
│   │   │   ├── models.py                                                  [MODIFY - Align run statuses]
│   │   │   ├── cognitive_router.py                                        [REFACTOR - Slimmed < 350 lines]
│   │   │   └── _cognitive_budget_guard.py                                 [CREATE - Extracted budget guard]
│   │   └── audit_finops/
│   │       ├── finops_accounting_service.py                               [CREATE - Decimal FinOps equation service]
│   │       ├── budget_guard_service.py                                    [CREATE - BudgetCircuitGuardPort implementation]
│   │       └── _internal/
│   │           └── sql_finops_accounting.py                               [CREATE - FinOps SQL calculation queries]
│   └── ui/src/
│       ├── index.ts                                                       [MODIFY - FinOps component exports]
│       └── primitives/finops/
│           ├── FinopsGovernanceDashboardView.tsx                          [CREATE - Main tabbed view]
│           ├── FinopsKpiStrip.tsx                                         [CREATE - 4 KPI strip or empty state]
│           ├── FinopsProcessAndTiersTab.tsx                               [CREATE - Process/tiers breakdown table]
│           └── FinopsBudgetPolicyModal.tsx                                [CREATE - Budget editing modal]
├── apps/
│   ├── api/src/orcia_api/
│   │   ├── dependencies/
│   │   │   └── orchestration_and_settings.py                              [MODIFY - get_finops_service provider]
│   │   ├── schemas/
│   │   │   └── finops.py                                                  [CREATE - RFC 9457 Pydantic schemas]
│   │   └── routers/
│   │       └── finops.py                                                  [CREATE - /api/v1/finops/* router]
│   └── web/src/
│       ├── features/finops/
│       │   └── index.tsx                                                  [REFACTOR - Full dashboard mount]
│       └── i18n/locales/
│           ├── fr.ts                                                      [MODIFY - Jargon-free FinOps translations]
│           └── en.ts                                                      [MODIFY - English translations]
└── tests/
    ├── unit/
    │   ├── test_story_6_2_finops_accounting_decimal.py                    [CREATE - Hypothesis on calculations and rounding]
    │   └── test_story_6_2_budget_circuit_guards.py                        [CREATE - Suspension and retry tests]
    ├── integration/
    │   └── test_story_6_2_finops_postgres18.py                            [CREATE - Testcontainers PG18 + Redis]
    └── evals/
        └── test_story_6_2_cognitive_escalation_finops.py                  [CREATE - $0 deterministic scenario]
```

---

## 4. Ordered Tasks (Dependencies First)

### Task 1: Alembic Migration & Status Expansion
- Create `infra/migrations/versions/20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py` with `down_revision = "20261116_0601"`.
- Update CHECK constraints on `workflow_runs.status` and `step_executions.status` to include `'PAUSED_MAX_RETRIES'` and `'PAUSED_BUDGET_EXCEEDED'`.
- Create tables `finops_scope_budgets`, `finops_workflow_baselines`, and `finops_budget_overrides`.
- Update `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `infra/scripts/maintenance/09_reset_db_first_boot.py`.

### Task 2: Kernel Enums & Splitting of `cognitive_router.py`
- Update `packages/orcia-core/src/orcia_core/kernel/enums.py` and `orchestration/models.py` with pause statuses.
- Extract `packages/orcia-core/src/orcia_core/orchestration/_cognitive_budget_guard.py` (< 300 lines) from `cognitive_router.py`.
- Implement evaluation of the warning threshold (80%) and hard cap (100%), as well as `max_agent_retries` bounding.

### Task 3: FinOps Accounting Engine & Async SQL Queries
- Develop `packages/orcia-core/src/orcia_core/audit_finops/finops_accounting_service.py` performing all monetary calculations in `Decimal` (`NUMERIC(12, 6)`).
- Implement the 3-component valuation (amortized Setup + consolidated Run + Human time) and TTM delta vs baseline.
- Write SQL queries in `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_finops_accounting.py`.
- Develop `budget_guard_service.py` implementing `BudgetCircuitGuardPort`.

### Task 4: FastAPI Router `/api/v1/finops/*` & OpenAPI SDK
- Define schemas in `apps/api/src/orcia_api/schemas/finops.py`.
- Create `apps/api/src/orcia_api/routers/finops.py` exposing:
  - `GET /api/v1/finops/dashboard`
  - `PUT /api/v1/finops/budgets`
  - `PUT /api/v1/finops/baselines`
  - `POST /api/v1/runs/{run_id}/budget-override` (with `enforce_scope_mutation_guard`).
- Regenerate the OpenAPI SDK via `.venv/bin/python scripts/export_openapi.py` (`0-diff`).

### Task 5: `@orcia/ui` Components & Refactor of `apps/web/src/features/finops/`
- Create components in `packages/ui/src/primitives/finops/` (`FinopsGovernanceDashboardView`, `FinopsKpiStrip`, `FinopsProcessAndTiersTab`, `FinopsBudgetPolicyModal`).
- Mount the complete view in `apps/web/src/features/finops/index.tsx`.
- Implement the strict empty state when `total == 0` (hiding the 4 KPIs).
- Populate required props in `zero-dead-buttons-and-silent-catches-audit.test.tsx` and add the `ContextualInfoTriggerButton` contextual help button pointing to `finops-overview`.

### Task 6: `AD-17` Test Pyramid & Deterministic Evaluations
- Layer 1a: Python unit tests with `hypothesis` verifying `Decimal` precision over 10,000 iterations with zero rounding drift.
- Layer 1b: Vitest component tests verifying mounting without `isJsdom` and page reload survival (`F5`).
- Layer 2: `testcontainers` PostgreSQL 18 + Redis integration tests simulating budget overrun, workflow suspension, and API-triggered resume.
- Layer 4: $0 deterministic evaluation in `tests/evals/test_story_6_2_cognitive_escalation_finops.py`.
