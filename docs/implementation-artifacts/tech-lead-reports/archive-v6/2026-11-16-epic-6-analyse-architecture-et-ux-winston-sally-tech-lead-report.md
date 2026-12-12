# 2026-11-16 — Pre-Implementation Architecture & UX Analysis for Epic 6 (Winston 🏗️ & Sally 🎨)

- **Date**: 2026-11-16
- **Story / Sprint Key**: `2026-11-16-epic-6-analyse-architecture-et-ux-winston-sally` (Epic 6 / Phase 1 Cross-Cutting Pre-Analysis)
- **Capability(ies)**: `CAP-065` (immutable ledger source update), `CAP-200` (full foundation specification) — classification: `doc` (see `AGENTS.md` §5 and `capabilities.yaml`)
- **Author / Context**: Winston (`bmad-agent-architect` 🏗️, System Architect) & Sally (`bmad-agent-ux-designer` 🎨, UX Designer). Joint deep-dive system architecture and UX design analysis for Epic 6 (*Executive Governance, Immutable Auditable Provenance, Consolidated FinOps & Human Reversibility*), prior to drafting any Story specification (`spec-6-*.md`). Covers `FR-25`, `FR-26`, `FR-27`, `AD-12`, `AD-17`, `AD-19`, `AD-20`, `AD-21`, `AD-23`, `NFR-SEC-3`, `NFR-SEC-4`, `UX-DR1` through `UX-DR16`, and Direction C Principles (`Principe M`, `CAP-ACT-3`).
- **Associated Commits**: Branched on `feat/epic-6-audit-ledger-finops-and-human-reversibility` (base `HEAD` = `20261115_2359`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement

Epic 6 is the cornerstone of enterprise governance within ORCIA. It enables BU Directors, Product Leads, SecOps Engineers, and Internal Auditors (`Claire UJ-8`, `Sophie UJ-6`, `Karim UJ-9`, `Marc UJ-5`) to:
1. Steer the consolidated economic equation of their engineering and business processes (*Setup Cost + Verified Internal Run Cost + External Reported MCP/A2A Cost vs TTM gain*) in the **📊 FinOps** screen;
2. Protect the organization against budget overruns or infinite agent loops via deterministic hierarchical circuit breakers (`PAUSED_BUDGET_EXCEEDED`, `PAUSED_MAX_RETRIES`) and per-remote-connector isolated circuit breakers (`CIRCUIT_OPEN`, `AD-12`, `Principe M.3`);
3. Guarantee external telemetry integrity via an untrusted-infrastructure validator (**`RemoteUsageSanitizer`**) capping declared amounts (`max_reported_cost_per_call_eur`) and rejecting negative, `NaN`, or infinite values;
4. Inspect and export immutable **Auditable Provenance** for every step, Gate, and live connectivity test (`audit_ledger` append-only, `actor_type: ADMIN_CONNECTION_TEST`, `AD-12`, `AD-19`, `NFR-SEC-3`);
5. Track the 3 cognitive governance counter-metrics (*Active Framing Ratio $\ge 40\%$*, *Quick-Pass Approval / Rubber-Stamping Rate $< 5\%$*, *Pattern Drift / Human Reversibility Index $0\%$*) with actionable Gate adjustment recommendations.

#### Current State & Technical Reconciliation (`CAP-ACT-3`)
The codebase audit conducted on 2026-11-08 and updated on 2026-11-16 reveals an asymmetric landing state:
- **No immutable ledger**: No Alembic migration currently creates `audit_ledger`. The `packages/orcia-core/src/orcia_core/audit_finops/` subdomain only contains `__init__.py` and `errors.py`.
- **Empty shell on `/finops`**: The `apps/web/src/routes/finops.tsx` route currently mounts a generic `ModuleWorkspaceView` with ephemeral demo cards (`orcia.finops.overview.v1`), without SQL persistence or vertical API wiring.
- **Debt on the Activity Log (`/activity`, `CAP-065`)**: Delivered ad-hoc on 2026-11-05, the `ActivityLogExplorerView` component reads events from `platformSetupStore.auditEvents` (sourced from the `bootstrap_accostage.py` bootstrap snapshot) rather than an append-only PostgreSQL ledger.
- **Enacted `CAP-ACT-3` reconciliation**:
  - Story 6.1 will cleanly replace the data source of `/activity` with `GET /api/v1/audit/ledger`, reusing 100% of the `@orcia/ui` `ActivityLogExplorerView` component while adding per-`run_id` provenance inspection and JSON/Markdown export.
  - The `/finops` route (`CAP-200`) will be built in full following the Direction C standard (`FinopsGovernanceDashboardView`).

---

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt

#### GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
Seven critical foundation symbols were deeply scanned via GitNexus (`impact({direction: "upstream"})`, `context`, and `query`):

| Target Symbol | Type & Location | Impacted Count | Risk | Direct Callers ($d=1$) & Impacted Processes |
| :--- | :--- | :--- | :--- | :--- |
| **`OutboxEventBus`** | `Class` (`apps/worker/src/orcia_worker/outbox_relay.py`) | **1** | LOW | `apps/worker/src/orcia_worker/__init__.py`. Receives the 5 new outbox event types (`AdminConnectionTested`, `BudgetCircuitTripped`, `BudgetOverrideApproved`, `RemoteUsageAnomalyCapped`, `ConnectorCircuitTripped`). |
| **`ConnectorInvoker`** | `Class` (`packages/orcia-core/src/orcia_core/permissions/connector_invoker.py`) | **9** | LOW | `litellm_adapter.py`, `orchestration/connector_invoker.py`, `step_executors.py`, `dbos_engine.py`, `assistant_agent.py`, `engine.py`. Must integrate `RemoteUsageSanitizerPort` and `ConnectorQuotaGuardPort` without violating `import-linter`. |
| **`ActivityLogExplorerView`** | `Function` (`packages/ui/src/primitives/ActivityLogExplorerView.tsx`) | **3** | LOW | `apps/web/src/routes/activity.tsx:ActivityLogRouteView` $\rightarrow$ `router.tsx`. Absolute preservation of 100% of existing `data-testid` attributes during line-count splitting. |
| **`CognitiveModelRouterService`** | `Class` (`packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py`) | **2** | LOW | `orchestration/__init__.py`, `studio_and_packs.py`. Invokes the hierarchical budget guard before every escalation or LLM attempt. |
| **`AdaptiveHumanGateService`** | `Class` (`packages/orcia-core/src/orcia_core/gates/human.py`) | **11** | LOW | `gates/__init__.py`, `gates/deterministic.py`, `step_executors.py`, `engine.py`, `dbos_engine.py`. Supplies review metrics (`review_duration_ms`, `fast_approval_warning`) consumed by Story 6.3. |
| **`ControlCenterOverviewService`** | `Class` (`packages/orcia-core/src/orcia_core/orchestration/control_center.py`) | **1** | LOW | `orchestration/__init__.py`. Aggregates budget alerts and circuit breakers on the Cockpit. |
| **`enforce_scope_mutation_guard`** | `Method` (`packages/orcia-core/src/orcia_core/permissions/evaluator.py`) | **29** (+ 8 bounds) | **CRITICAL** | `resolve_human_arbitration`, `assistant_save_and_launch_workflow`, API routers. **Must strictly guard 100% of FinOps mutation routes** (budget update, override approval, connector suspension/reset). |

#### Exploration & Observed Volumes
- **Day 0 Database**: Following `pnpm db:reset`, the `audit_ledger` table (listed in `PROTECTED_TABLES` in `09_reset_db_first_boot.py`) will start strictly empty (`0` rows) with its PostgreSQL `BEFORE UPDATE OR DELETE RAISE EXCEPTION` trigger.
- **Number of Outbox event types**: The current `CHECK` constraint on `domain_events_outbox.event_type` counts 14 event types (updated in migration `20261115_2307`). The linear expansion in Story 6.1 will raise this total to **19 event types** without breaking history.
- **Monetary precision**: Compliant with `AD-12`, all monetary columns use `NUMERIC(12, 6)` with a USD pivot in the database and dynamic display conversion to the organization currency (`EUR €` by default).

#### Line-Count Splitting Plan & Technical Debt Remediation
To comply with the strict **`< 300–350` lines per file** threshold and anticipate necessary refactorings before implementation:
1. **`packages/orcia-core/src/orcia_core/kernel/events.py` (626 lines)**:
   - *Diagnosis*: Already contains 14 events with verbose serializers. Adding the 5 FinOps/Audit events would bloat the file past $> 750$ lines.
   - *Action*: Extract audit and telemetry events into `packages/orcia-core/src/orcia_core/kernel/_finops_audit_events.py` and re-export them in `events.py`.
2. **`packages/ui/src/primitives/ActivityLogExplorerView.tsx` (525 lines)**:
   - *Diagnosis*: Combines the filter bar, audit table, pagination, and status badges.
   - *Action*: Extract `ActivityLogFiltersBar.tsx` (~160 lines) and `ActivityLogProvenanceExportBar.tsx` (~120 lines), reducing the main view to ~250 lines while preserving 100% of existing `data-testid` attributes.
3. **`packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py` (511 lines)**:
   - *Diagnosis*: Combines LiteLLM model resolution, effort escalation, and budget checking logic.
   - *Action*: Extract `_cognitive_budget_guard.py` (~150 lines) to isolate ceiling checks prior to LLM invocation.
4. **Hygiene Discipline `DEBT-ORCH-VOCAB-01` / `TEST-HYG-01`**:
   - Formally verify the total absence of SDLC vocabulary (`jira`, `confluence`, `git://`) and simulated test functions (`simulated_*`) inside `orcia_core/orchestration` and `orcia_core/kernel`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Linear Alembic Migrations

The migration chain attaches strictly onto the current `head` `20261115_2359` (`infra/migrations/versions/20261115_2359_merge_iam_multi_lead_and_epic_19_heads.py`):

```mermaid
flowchart TD
    HEAD["Existing Head: 20261115_2359 (Merge IAM & Epic 19)"]
    M61["20261116_0601_story_6_1_audit_ledger_append_only.py"]
    M62["20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py"]
    M64["20261116_0604_story_6_4_remote_connector_quotas_and_telemetry.py"]

    HEAD --> M61 --> M62 --> M64
```

#### 1. Story 6.1 Migration: `20261116_0601_story_6_1_audit_ledger_append_only.py`
- **Revises**: `"20261115_2359"`
- **`audit_ledger` Table (Append-Only)**:
  - `id UUID PRIMARY KEY` (generated via `uuid-utils` UUIDv7).
  - `source_event_id UUID UNIQUE NOT NULL` (absolute Outbox idempotency).
  - `run_id UUID NULL REFERENCES workflow_runs(id) ON DELETE SET NULL` (nullable to isolate `ADMIN_CONNECTION_TEST`, `SettingsChanged`, or `EmbeddingReindexStarted`).
  - `root_run_id UUID NULL REFERENCES workflow_runs(id) ON DELETE SET NULL`.
  - `step_execution_id UUID NULL REFERENCES step_executions(id) ON DELETE SET NULL`.
  - `actor_type VARCHAR(64) NOT NULL` (`USER`, `SERVICE_PRINCIPAL`, `ADMIN_CONNECTION_TEST`, `AGENT_A2A`, `MCP_CLIENT`).
  - `actor_id VARCHAR(128) NOT NULL`, `actor_display_name VARCHAR(256) NULL`, `actor_email VARCHAR(256) NULL`.
  - `event_type VARCHAR(64) NOT NULL` (`StepCompleted`, `GateEvaluated`, `AdminConnectionTested`, `ArtifactProduced`, `RunTerminated`, `SettingsChanged`).
  - `summary TEXT NOT NULL`.
  - `model_id VARCHAR(128) NULL`, `inference_tier VARCHAR(32) NULL`, `effort VARCHAR(32) NULL`.
  - `input_tokens INTEGER NOT NULL DEFAULT 0`, `output_tokens INTEGER NOT NULL DEFAULT 0`.
  - `cost_usd NUMERIC(12, 6) NOT NULL DEFAULT 0.000000`.
  - `cost_source VARCHAR(32) NOT NULL DEFAULT 'INTERNAL_VERIFIED'` (`INTERNAL_VERIFIED`, `EXTERNAL_REPORTED`, `ESTIMATED_SCALE`).
  - `native_metric_type VARCHAR(64) NULL` (`tokens`, `eur`, `usd`, `pages_ocr`, `api_calls`, `gpu_seconds`).
  - `native_metric_value NUMERIC(16, 6) NULL`, `native_currency VARCHAR(8) NULL`.
  - `reported_by_remote BOOLEAN NOT NULL DEFAULT FALSE`.
  - `latency_ms INTEGER NOT NULL DEFAULT 0`.
  - `trace_id VARCHAR(64) NOT NULL`.
  - `run_lock_sha256 VARCHAR(64) NULL`, `pre_prompt_sha256 VARCHAR(64) NULL`, `workflow_contract_sha256 VARCHAR(64) NULL`.
  - `cas_references_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb`.
  - `metadata_jsonb JSONB NOT NULL DEFAULT '{}'::jsonb`.
  - `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
- **B-Tree & Partial Indexes**:
  - `idx_audit_ledger_run_id ON audit_ledger(run_id) WHERE run_id IS NOT NULL;`
  - `idx_audit_ledger_root_run_id ON audit_ledger(root_run_id) WHERE root_run_id IS NOT NULL;`
  - `idx_audit_ledger_actor ON audit_ledger(actor_type, actor_id);`
  - `idx_audit_ledger_created_at ON audit_ledger(created_at DESC);`
  - `idx_audit_ledger_trace_id ON audit_ledger(trace_id);`
- **Absolute Immutability Trigger (PostgreSQL 18)**:
  ```sql
  CREATE OR REPLACE FUNCTION fn_prevent_audit_ledger_mutation()
  RETURNS trigger AS $$
  BEGIN
      RAISE EXCEPTION 'ERR_AUDIT_LEDGER_IMMUTABLE: Updates and deletes are prohibited on audit_ledger.';
  END;
  $$ LANGUAGE plpgsql;

  CREATE TRIGGER prevent_audit_ledger_mutation
  BEFORE UPDATE OR DELETE ON audit_ledger
  FOR EACH ROW EXECUTE FUNCTION fn_prevent_audit_ledger_mutation();
  ```
- **Expansion of `domain_events_outbox_event_type_check`**:
  Keeps the 14 existing types and adds `'AdminConnectionTested'`, `'BudgetCircuitTripped'`, `'BudgetOverrideApproved'`, `'RemoteUsageAnomalyCapped'`, `'ConnectorCircuitTripped'` (19 types total).

#### 2. Story 6.2 Migration: `20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py`
- **Revises**: `"20261116_0601"`
- **Expansion of Run and Step statuses**:
  - `workflow_runs.status`: adds `'PAUSED_MAX_RETRIES'` (note: the existing column on `workflow_runs` is `budget_max_usd`).
  - `step_executions.status` (`ck_step_executions_status`): adds `'PAUSED_BUDGET_EXCEEDED'` and `'PAUSED_MAX_RETRIES'`.
- **`finops_scope_budgets` Table**:
  - `id UUID PRIMARY KEY`, `scope_type VARCHAR(32) NOT NULL CHECK (scope_type IN ('GLOBAL', 'BU', 'TEAM', 'WORKSPACE'))`, `scope_id UUID NULL`, `monthly_budget_usd NUMERIC(12, 6) NOT NULL`, `warning_threshold_pct INTEGER NOT NULL DEFAULT 80`, `hard_stop_pct INTEGER NOT NULL DEFAULT 100`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
  - `UNIQUE (scope_type, scope_id)` constraint.
- **`finops_workflow_baselines` Table**:
  - `id UUID PRIMARY KEY`, `workflow_definition_id UUID NOT NULL REFERENCES workflow_definitions(id) ON DELETE CASCADE`, `scope_id UUID NULL REFERENCES workspaces(id) ON DELETE CASCADE`, `manual_time_minutes INTEGER NOT NULL`, `manual_cost_usd NUMERIC(12, 6) NOT NULL`, `target_ttm_reduction_pct INTEGER NOT NULL DEFAULT 25`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
- **`finops_budget_overrides` Table**:
  - `id UUID PRIMARY KEY`, `run_id UUID NOT NULL REFERENCES workflow_runs(id) ON DELETE CASCADE`, `requested_by UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE`, `approved_by UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE`, `override_amount_usd NUMERIC(12, 6) NOT NULL`, `reason TEXT NOT NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.

#### 3. Story 6.4 Migration: `20261116_0604_story_6_4_remote_connector_quotas_and_telemetry.py`
- **Revises**: `"20261116_0602"`
- **`finops_connector_quotas` Table**:
  - `id UUID PRIMARY KEY`, `connector_id UUID NOT NULL REFERENCES enterprise_connectors(id) ON DELETE CASCADE`, `scope_type VARCHAR(32) NOT NULL DEFAULT 'WORKSPACE'`, `scope_id UUID NULL`, `max_reported_cost_per_call_eur NUMERIC(12, 6) NOT NULL DEFAULT 5.000000`, `monthly_cost_ceiling_eur NUMERIC(12, 6) NOT NULL DEFAULT 50.000000`, `daily_calls_ceiling INTEGER NOT NULL DEFAULT 500`, `valuation_mode VARCHAR(32) NOT NULL DEFAULT 'NATIVE_TELEMETRY' CHECK (valuation_mode IN ('NATIVE_TELEMETRY', 'FIXED_SCALE', 'VOLUMETRIC_ONLY'))`, `fixed_cost_per_call_eur NUMERIC(12, 6) NOT NULL DEFAULT 0.000000`, `fixed_cost_per_unit_eur NUMERIC(12, 6) NOT NULL DEFAULT 0.000000`, `unit_name VARCHAR(64) NULL`, `circuit_state VARCHAR(32) NOT NULL DEFAULT 'CLOSED' CHECK (circuit_state IN ('CLOSED', 'OPEN', 'HALF_OPEN'))`, `consecutive_anomalies INTEGER NOT NULL DEFAULT 0`, `last_tripped_at TIMESTAMPTZ NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.

#### 4. Maintenance & Day 0 Reset (`09_reset_db_first_boot.py`)
- `audit_ledger` is **already registered** in `PROTECTED_TABLES` (line 42).
- Update `ORDERED_MUTABLE_TABLES_TO_CLEAR` by prepending **at the very top** (before `workflow_runs`, `workspaces`, `org_units`):
  - `"finops_budget_overrides"`,
  - `"finops_workflow_baselines"`,
  - `"finops_scope_budgets"`,
  - `"finops_connector_quotas"`.

---

### 2.2 Hexagonal Business Core, Orchestration & Workers

#### Strict `import-linter` Boundaries (`AD-19 Contract 2 & 3`)
- `audit_finops` resides in the `blackboard | ontology | rag | gates | audit_finops | workflows` layer.
- **Absolute rule**: `audit_finops` must **never** import `orchestration`, `bootstrap`, `packs`, or peer domains (`gates`, `blackboard`).
- `permissions` (`ConnectorInvoker`) resides in a lower layer than `audit_finops` and can **never** import `audit_finops`.
- **Winston's Architecture Solution (🏗️)**: Create `packages/orcia-core/src/orcia_core/ports/finops_telemetry.py` inside the `ports` foundation module (level 5, purely hexagonal, 0 framework dependencies):
  - Immutable DTOs: `RemoteUsageRawPayload`, `SanitizedRemoteUsage`, `FinopsCostLedgerEntry`, `QuotaCheckResult`, `CircuitBreakerDecision`.
  - Pure protocols: `RemoteUsageSanitizerPort`, `ConnectorQuotaGuardPort`, `BudgetCircuitGuardPort`, `AuditLedgerSinkPort`.

```mermaid
flowchart TD
    subgraph Ports["orcia_core.ports (Pure Hexagonal Lower Layer)"]
        Protocols["RemoteUsageSanitizerPort\nConnectorQuotaGuardPort\nBudgetCircuitGuardPort\nAuditLedgerSinkPort"]
        DTOs["RemoteUsageRawPayload\nSanitizedRemoteUsage\nFinopsCostLedgerEntry"]
    end

    subgraph Permissions["orcia_core.permissions"]
        Invoker["ConnectorInvoker (uses ConnectorQuotaGuardPort)"]
    end

    subgraph Orchestration["orcia_core.orchestration"]
        Engine["DBOS Engine & Cognitive Router (uses BudgetCircuitGuardPort)"]
    end

    subgraph AuditFinops["orcia_core.audit_finops"]
        SanitizerImpl["RemoteUsageSanitizer"]
        LedgerSinkImpl["AuditLedgerOutboxSubscriber"]
        CircuitGuardImpl["FinopsBudgetGuardService"]
    end

    subgraph CompositionRoot["Composition Root (apps/api lifespan & apps/worker)"]
        Wire["Injects concrete dependencies into ports"]
    end

    Invoker --> Protocols
    Engine --> Protocols
    AuditFinops --> Protocols
    Wire -. injects .-> Invoker
    Wire -. injects .-> Engine
```

#### High-Performance Direct SQL Aggregation
All FinOps reporting, TTM calculation, and reversibility audit queries execute in asynchronous raw SQL (`sa.text(...)`) inside `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_*.py`:
- `sql_audit_ledger.py`: idempotent insertion from the Outbox (`ON CONFLICT (source_event_id) DO NOTHING`), multi-criteria paginated search, JSON/Markdown provenance export.
- `sql_finops_dashboard.py`: aggregation by Step, Cognitive Tier, effort level, Run, Workflow, and Team/BU (verified internal vs reported costs, real tokens vs MCP units).
- `sql_governance_reversibility.py`: computation of the 3 ratios (`Active Framing`, `Rubber-Stamping`, `Pattern Drift`) over rolling windows (`7d`, `30d`, `90d`).

---

### 2.3 Backend API, Security & Contracts Layer

#### FastAPI Endpoints (`apps/api/src/orcia_api/routers/`)
- `routers/audit_ledger.py`:
  - `GET /api/v1/audit/ledger`: Paginated audit ledger (replaces the old source for `/activity`).
  - `GET /api/v1/audit/ledger/{run_id}/export?format=json|md`: Compliance and provenance export attesting alignment with `run-lock.json`.
- `routers/finops_governance.py`:
  - `GET /api/v1/finops/overview`: 4 consolidated KPIs + explicit empty state when empty.
  - `GET /api/v1/finops/breakdown/processes`: Breakdown by process, setup/run vs baseline TTM.
  - `GET /api/v1/finops/breakdown/models`: Breakdown by Cognitive Tier and effort level.
  - `GET /api/v1/finops/breakdown/connectors`: Detailed table of MCP services / remote agents.
  - `GET /api/v1/finops/governance/cognitive-impact`: The 3 counter-metrics and Gate adjustment recommendations.
  - `POST /api/v1/finops/budgets`: Ceiling configuration/adjustment (guarded by `enforce_scope_mutation_guard`).
  - `POST /api/v1/runs/{run_id}/budget-override`: Budget extension approval (guarded by `enforce_scope_mutation_guard`).
  - `POST /api/v1/finops/connectors/{connector_id}/reset-circuit`: Resetting an MCP circuit breaker (guarded by `enforce_scope_mutation_guard`).

#### Security, Allowlist & Anti-Leak (`DEC-SEC-01`, `NFR-SEC-4`)
- **Strict allowlist**: Systematic metadata sanitization before insertion into `audit_ledger` and `domain_events_outbox`. No sensitive keys (`api_key`, `secret`, `password`, `token`, `bearer`) are written in plaintext.
- **Canary Secret Test**: Verification in the security suite (`test_canary_secret_absence`) that no canary injected into a request leaks into `audit_ledger`.
- **RBAC/ABAC Protection**: Systematic `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection on all mutations for observer-role users.

---

### 2.4 Direction C User Interface & Experience (Sally 🎨)

#### 1. Reconciliation `/activity` (`CAP-065`) vs `/finops` (`CAP-200`)
- **On `/activity`**: The `ActivityLogExplorerView` component is preserved 100% (zero `data-testid` removed). It now connects to the new typed client SDK `apiClient.audit.getAuditLedger()`. An expandable panel allows inspecting the full provenance tree of an execution and downloading its attestation (`JSON` / `Markdown`).
- **On `/finops`**: Replaces `ModuleWorkspaceView` with the full `FinopsGovernanceDashboardView` dashboard.

#### 2. Architecture of `📊 FinOps` (`/finops`)
Compliant with `DESIGN.md:L101`, `EXPERIENCE.md`, and `Principe M.3`:
- **Sober & Contextualized Header**:
  - Title `📊 FinOps & Economic Governance` + 1 clear intent sentence.
  - Contextual help trigger `<ContextualInfoTriggerButton sectionId="finops-overview" />` (`ⓘ`).
  - Scope bar in 3 clickable pills: `📍 This Workspace` | `👥 This Team / BU` | `🌐 Entire Platform` (filtered according to permissions).
  - Primary action button: `+ Configure ceiling` opening a dedicated `OrciaDialog` modal.
- **Day 0 Empty State (`total == 0` after `pnpm db:reset`)**:
  - **Anti-clutter empty rule**: The 4 KPI counters and tables are hidden.
  - Displays a sober one-sentence educational message stating that no consumption has yet been recorded in the scope.
- **4 Sober KPI Counters (displayed whenever `total >= 1`)**:
  1. **`CONSOLIDATED COST (€)`**: Unified global amount in euros with distinct subtitle: *"X € verified internal · Y € reported external (MCP)"*.
  2. **`LLM TOKENS (INTERNAL & REMOTE)`**: Exclusive sum of genuine LLM tokens.
  3. **`EXTERNAL CALLS & UNITS (MCP)`**: Count of calls and business units (`OCR pages`, `API calls`, `credits`) without artificial mixing with tokens.
  4. **`SAVINGS & CIRCUIT BREAKERS`**: Cache savings and status badge (`🟢 Operational` or `🟠 N paused`).
- **4 `OrciaTabBar` Tabs (`@radix-ui/react-tabs`)**:
  1. `Overview & Processes`: Setup + Run summary vs TTM gain, paused runs with unblock/extension button.
  2. `By Model & Effort Level`: Breakdown by Cognitive Tier (`simple`, `medium`, `complex`) and Effort (`fast`, `balanced`, `deep`).
  3. `External Services & Agents`: Detailed table of MCP servers and A2A agents with circuit breaker status (`CLOSED` / `OPEN`), consumed metrics, valuation mode (`🟢 Native telemetry` vs `🔵 Fixed rate scale`), and quota gauges.
  4. `Human Mastery & Quality`: The 3 cognitive governance counter-metrics with visual alerts and automatic Gate tuning recommendations.
- **Design System & RGAA Compliance**:
  - Pure CSS tokens from `tokens.css` (zero hardcoded hex colors).
  - Violet `#6D28D9` exclusively reserved for human anchors.
  - RGAA-compliant modals (`role="dialog"`, `Escape` close, focus trap).
  - All inputs equipped with anti-LastPass attributes (`data-lpignore="true"`, `autoComplete="off"`).
  - Zero dead buttons and zero `.catch(() => undefined)`.

#### 3. Strict Anti-Jargon FR/EN Glossary

| Internal Concept / Code (Forbidden in UI) | French Business Label (`fr.ts`) | English Business Label (`en.ts`) | UI Location / Context |
| :--- | :--- | :--- | :--- |
| `Rubber-Stamping` | Validations expéditives | Quick-pass approvals | Human Mastery & alerts tab | <!-- markdown-english-ignore -->
| `Pattern Drift` | Écarts d'architecture | Architecture deviations | Human Mastery tab & quality KPI | <!-- markdown-english-ignore -->
| `Human-Led Think` | Cadrage actif d'expert | Active expert framing | Human framing ratio KPI | <!-- markdown-english-ignore -->
| `CIRCUIT_OPEN` | Connecteur suspendu | Connector suspended | Connector circuit-breaker status badge | <!-- markdown-english-ignore -->
| `PAUSED_BUDGET_EXCEEDED` | En pause · Plafond atteint | Paused · Budget exceeded | Execution status badge | <!-- markdown-english-ignore -->
| `PAUSED_MAX_RETRIES` | En pause · Tentatives max atteintes | Paused · Max retries reached | Execution status badge | <!-- markdown-english-ignore -->
| `ADMIN_CONNECTION_TEST` | Test de connexion administrateur | Administrator connection test | Audit actor badge | <!-- markdown-english-ignore -->
| `_meta.usage` / `X-Orcia-Usage` | Télémétrie déclarée par le service | Service-reported telemetry | Connector valuation badge | <!-- markdown-english-ignore -->
| `audit_ledger` | Registre de provenance | Provenance ledger | Activity log title and filters | <!-- markdown-english-ignore -->
| `INTERNAL_VERIFIED` | Coût interne vérifié | Verified internal cost | Consolidated Cost KPI sub-line | <!-- markdown-english-ignore -->
| `EXTERNAL_REPORTED` | Coût externe déclaré | Reported external cost | Consolidated Cost KPI sub-line | <!-- markdown-english-ignore -->
| `FIXED_SCALE` | Barème de référence | Reference rate scale | Connector valuation badge | <!-- markdown-english-ignore -->

---

### 2.5 Test Pyramid Impact Analysis (`AD-17`)

- **Layer 1a (Python Unit Tests `tests/unit/`)**:
  - `tests/unit/test_story_6_1_audit_ledger_sink_and_immutability.py`: Outbox consumption, idempotency by `source_event_id`, JSON/Markdown provenance report generation.
  - `tests/unit/test_story_6_2_finops_budget_guards_and_pauses.py`: cost calculations (`hypothesis` on threshold overruns, retries).
  - `tests/unit/test_story_6_3_cognitive_governance_and_drift.py`: computation of the 3 ratios and Gate recommendation engines.
  - `tests/unit/test_story_6_4_remote_usage_sanitizer_and_quotas.py`: `RemoteUsageSanitizer` validation with `hypothesis` (negative values, `NaN`, overflow, currency conversion, circuit tripping).
- **Layer 1b (TS Unit Tests `apps/web/src/__tests__/`)**:
  - `story-6-1-activity-provenance-export-and-f5.test.tsx`: navigation, filters, JSON/Markdown export, F5 survival.
  - `story-6-2-finops-dashboard-kpis-and-modals.test.tsx`: display of the 4 KPIs, hiding when empty, budget configuration modal.
  - `story-6-4-finops-connector-quotas-and-circuit.test.tsx`: connectors tab display, circuit-breaker reset, `zero-dead-buttons-and-silent-catches-audit.test.tsx` compliance.
- **Layer 2 (Vertical Integration `HTTP ➔ PostgreSQL 18` `tests/integration/`)**:
  - `tests/integration/api/test_story_6_1_audit_ledger_postgres18.py`: triggering of the immutable PostgreSQL trigger (`UPDATE`/`DELETE` attempt raising the exception).
  - `tests/integration/api/test_story_6_2_finops_budgets_and_overrides_postgres18.py`: run suspension and `POST /budget-override` validation.
  - `tests/integration/api/test_story_6_4_connector_telemetry_postgres18.py`: quota persistence and open circuit transition.
- **Layer 3 (OpenAPI 3.1 Contracts & Architecture)**:
  - `openapi-typescript`: `0-diff` check on audit and FinOps schemas.
  - `lint-imports`: strict validation of the 5 contracts with zero workarounds.
  - `lint_spine.py`: alignment check against `ARCHITECTURE-SPINE.md`.
- **Layer 4 (AI Evals `tests/evals/`)**:
  - Verification of zero regressions on deterministic arbitration and cognitive escalation cassettes.
- **Security / Red-Team Layer (`tests/security/`)**:
  - `test_finops_scope_guard_read_only_rejection`: `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection.
  - `test_canary_secret_absence`: verification that no tokens leak into `audit_ledger`.
- **Layer 5 (Playwright E2E `apps/web/e2e/`)**:
  - `apps/web/e2e/12-finops-and-audit-provenance.spec.ts`: end-to-end scenario for audit export, FinOps consultation, and Day 0 reset (`pnpm db:reset`).

---

## 3. Summary of Changes & Results (Phase 1 — Winston & Sally Pre-Analysis)

### 3.1 Produced Files (Structuring Documentation)

| File | Type | Summary Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-16-epic-6-analyse-architecture-et-ux-winston-sally-tech-lead-report.md` | Created | Official Tech Lead system architecture and UX framing report for Epic 6. |
| `docs/implementation-artifacts/epic-6-context.md` | Created | Comprehensive compiled foundation context document for subsequent drafting of specifications `6.1` through `6.4`. |

### 3.2 Static Results & Documentation Compliance
- **Application code**: Zero lines of application code were modified during this Phase 1 (strict compliance with the isolation directive).
- **Compliance with architecture decisions**: Full compliance with `AD-12`, `AD-17`, `AD-19`, `AD-20`, `AD-21`, `AD-23`, `CAP-ACT-3`, and Direction C Principles.
- **Preparation for Phase 2**: The architectural and UX foundation is fully locked to enable the orderly, per-story drafting of the 4 technical Story specifications (`spec-6-1-audit-ledger.md` through `spec-6-4-remote-telemetry.md`).
