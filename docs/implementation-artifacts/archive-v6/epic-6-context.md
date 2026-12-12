# Epic 6 Context: Executive Governance, Immutable Auditable Provenance, Consolidated FinOps & Human Reversibility

> **Reference Document & Compiled Foundation for Specifications 6.1 to 6.4**
> **Co-authors**: Winston (`bmad-agent-architect` 🏗️, System Architect) & Sally (`bmad-agent-ux-designer` 🎨, UX Designer)
> **Git Branch**: `feat/epic-6-audit-ledger-finops-and-human-reversibility`
> **Status**: Validated for Phase 2 (Story Specification Authoring)

---

## 1. Overview & Business Framing of Epic 6

### 1.1 Context & Enterprise Problem Statement

The introduction of multi-agent architectures, large language model (LLM) orchestration, and external tools (MCP servers, Agent-to-Agent A2A protocols) introduces critical governance challenges across organizations:
1. **Cost opacity & multi-source dispersion**: A process today combines self-hosted internal models (vLLM, Ollama), commercial APIs (LiteLLM, Azure, Anthropic), and remote tool servers (MCP). Remote servers bill under heterogeneous metrics (tokens, direct euros, OCR pages, API search queries, GPU minutes). Organizations need a unified economic equation without ever "adding apples and oranges".
2. **Risk of infinite loops & budget drift**: Agent divergence or repeated Gate validation failures can trigger uncontrolled auto-retries, exhausting budgets in minutes without early warning.
3. **Regulatory compliance & auditable provenance requirements (AI Act, NIS 2, DORA)**: Enterprises must be able to formally and irrevocably prove which human expert, which agent, which exact model, and which exact documentary sources (with their SHA-256 fingerprint and `run-lock.json` contract version) produced and validated each decision or deliverable.
4. **Cognitive drift & human disengagement (*Rubber-Stamping*)**: Confronted with massive volumes of AI-generated artifacts, human reviewers risk mechanically approving deliverables in a few seconds without critical reading, turning the codebase or knowledge base into an ungovernable black box.

### 1.2 Covered Personas & Use Cases

| Persona | Role & Needs in Epic 6 | Primary Use Case |
| :--- | :--- | :--- |
| **Claire (`UJ-8`)** | BU Director / Business Sponsor | Manage the full process cost (*Setup + Run vs TTM*) in **📊 FinOps**, verify AI investment ROI, and monitor global budget ceilings. |
| **Sophie (`UJ-6`)** | SecOps Engineer / Compliance Auditor | Irrevocably audit the complete execution history in the **Provenance Ledger** (`audit_ledger`), trace administrator live tests (`ADMIN_CONNECTION_TEST`), and export a sealed legal evidence dossier (`JSON`/`Markdown`). |
| **Marc (`UJ-5`)** | Tech Lead / Team Lead | Monitor cognitive impact counter-metrics (*Rubber-Stamping*, *Pattern Drift*, *Active Framing*), tune Gate policies (switching to sampling or strengthening anchors), and unblock runs paused by circuit breakers. |
| **Karim (`UJ-9`)** | Platform Administrator / SRE | Configure quotas and telemetry rate scales for remote MCP/A2A connectors, and monitor per-connector circuit-breaker alerts (`CIRCUIT_OPEN`) without impacting internal LLMs. |

### 1.3 Linked Requirements & Architecture Decisions

- **Functional Requirements (PRD v2.0)**:
  - `FR-25`: Traceability and immutable audit log of every action, step, Gate, and administrator test.
  - `FR-26`: Consolidated FinOps accounting, internal and external cost attribution, budget circuit breakers, and anti-loop guards.
  - `FR-27`: Cognitive impact dashboard, rubber-stamping detection, pattern drift tracking, and human reversibility.
- **Architecture Decisions (ARCHITECTURE-SPINE.md)**:
  - `AD-12`: Immutable audit log, unified FinOps telemetry, per-step/per-trigger circuit breaker, and W3C OpenTelemetry TraceContext enrichment.
  - `AD-17`: 5-layer testing strategy ($\ge 90\%$ coverage, zero SQLite mocks, contract and red-team tests).
  - `AD-19`: Modular monolith, acyclic hexagonal isolation (`import-linter`), API/Domain decoupling, and transactional Outbox bus.
  - `AD-20`: Core agnostic of any SDLC vocabulary (`DEBT-ORCH-VOCAB-01`).
  - `AD-21`: Cognitive model abstraction (`InferenceTier`), effort levels (`InferenceEffort`), and 6-verb hierarchical authorization model with `enforce_scope_mutation_guard`.
  - `AD-23`: Unified 12-factor JSON observability on `stdout` and distributed correlation via `trace_id`.
  - `NFR-SEC-3`: Absolute immutability of the audit log via a PostgreSQL 18 trigger rejecting any `UPDATE` or `DELETE`.
  - `NFR-SEC-4`: Zero plaintext secrets in the audit log or Outbox (`DEC-SEC-01`, `CanaryLeakAuditReport`).
- **Direction C Ergonomic Principles**:
  - `Principle M.2`: Live test bench traced under `ADMIN_CONNECTION_TEST`, isolated from production runs.
  - `Principle M.3`: Multi-metric telemetry for MCP services (`_meta.usage` / `X-Orcia-Usage`), `RemoteUsageSanitizer` validator, and per-connector isolated circuit breaker.
  - `Principle C`: Unified business screen template, hiding empty counters (`total == 0`) and zero internal jargon in the UI.

---

## 2. Technical Reconciliation Note `CAP-ACT-3`

> **Codebase History & State as of 2026-11-08 (confirmed on 2026-11-16)**:
> 1. No Alembic migration has created the `audit_ledger` table.
> 2. The `packages/orcia-core/src/orcia_core/audit_finops/` directory only contains `errors.py` and `__init__.py`.
> 3. The `/finops` screen (`apps/web/src/routes/finops.tsx`) is only a generic `ModuleWorkspaceView` shell using a volatile in-memory local store (`orcia.finops.overview.v1`).
> 4. The **Activity Log** (`/activity`, `CAP-065`), delivered ad-hoc on 2026-11-05, reads its events from `platformSetupStore.auditEvents` fed by the onboarding snapshot (`bootstrap_accostage.py`), without a persistent PostgreSQL ledger.
>
> **Rebasing & Capability Alignment Arbitration**:
> - **Story 6.1** replaces the `/activity` data source with `GET /api/v1/audit/ledger`. The `@orcia/ui` `ActivityLogExplorerView` component and its filters are 100% preserved (zero `data-testid` removed), and enriched with a provenance inspection drawer and sealed export (`JSON`/`Markdown`).
> - `capabilities.yaml` keeps `CAP-065` at `partial` status until Story 6.1 delivery, and `CAP-200` (`status: planned`) covers Stories 6.1 through 6.4.

---

## 3. Breakdown of the 4 Stories of Epic 6

```mermaid
flowchart TD
    subgraph Epic6["Epic 6: Governance, Provenance & FinOps"]
        S61["Story 6.1: Immutable Auditable Provenance Ledger\n(audit_ledger, ADMIN_CONNECTION_TEST, JSON/MD Export)"]
        S62["Story 6.2: Complete FinOps Accounting & Circuit Breakers\n(Setup + Run vs TTM, PAUSED_BUDGET_EXCEEDED, PAUSED_MAX_RETRIES)"]
        S63["Story 6.3: Cognitive Impact & Reversibility Dashboard\n(Active Framing >= 40%, Rubber-Stamping < 5%, Pattern Drift 0%)"]
        S64["Story 6.4: Remote MCP Telemetry & RemoteUsageSanitizer\n(Tokens, Euros, Business Units, Per-Connector Isolated Circuit Breaker)"]

        S61 --> S62
        S61 --> S63
        S62 --> S64
        S63 --> S64
    end
```

### 3.1 Story 6.1 — Immutable Auditable Provenance Ledger (`audit_ledger` Append-Only), Live Test Traceability (`ADMIN_CONNECTION_TEST`) & JSON/Markdown Compliance Export

#### Business Objective
Provide internal auditors and SecOps engineers (`Sophie UJ-6`, `Claire UJ-8`) with the mathematical and regulatory guarantee that no action, resource, or administrator connection test can be altered or deleted, while enabling export of a certified evidence dossier for every execution.

#### Architectural Invariants & Rules
1. **PostgreSQL 18 Absolute Immutability Trigger**:
   The `audit_ledger` table is protected by a `BEFORE UPDATE OR DELETE` trigger raising an immediate exception (`ERR_AUDIT_LEDGER_IMMUTABLE`). No modification or purge is possible, including by the database administrator.
2. **Idempotent Asynchronous Consumption via Outbox**:
   The `audit_finops` domain consumes events from `domain_events_outbox` (`StepCompleted`, `GateEvaluated`, `ArtifactProduced`, `RunTerminated`, `SettingsChanged`, `AdminConnectionTested`). Uniqueness of `source_event_id` guarantees zero-duplicate writes (`ON CONFLICT (source_event_id) DO NOTHING`).
3. **Live Test Traceability (`ADMIN_CONNECTION_TEST`)**:
   When an administrator tests a connector or AI model from the test bench (`Principle M.2`, `Story 19.3`), the event is logged with `actor_type: ADMIN_CONNECTION_TEST`, `run_id: NULL`, and `actor_id: user.id`. It is never charged to a Workspace production budget.
4. **Cryptographic Sealing & Fingerprints**:
   Each step or Gate entry records SHA-256 digests of the workflow contract (`workflow_contract_sha256`), system pre-prompt (`pre_prompt_sha256`), frozen run-lock state (`run_lock_sha256`), as well as CAS (`SeaweedFS`) references of injected excerpts.
5. **Provenance Dossier & Sealed Export**:
   The `GET /api/v1/audit/ledger/{run_id}/export?format=json|md` endpoint assembles the full chronological tree of the Run and attests that no resource absent from `run-lock.json` was invoked.

---

### 3.2 Story 6.2 — Complete FinOps Accounting (Setup Cost + Run Cost vs TTM) & Budget / Anti-Loop Circuit Breakers

#### Business Objective
Enable BU directors and team leads (`Claire UJ-8`, `Marc UJ-5`) to continuously measure the real return on investment of each process (*$\ge 25\%$ full-cost reduction* per objective `SM-1`) while structurally eliminating budget runaway risk via automatic circuit breakers.

#### Architectural Invariants & Rules
1. **Complete 3-Component Economic Equation**:
   $$\text{Total Execution Cost} = \text{Setup Amortization} + \text{Consolidated Run Cost} + \text{Valued Human Time}$$
   - *Setup Amortization*: $\frac{\text{Workflow design time} \times \text{Standard hourly rate}}{\text{Forecasted number of executions}}$.
   - *Consolidated Run Cost*: Verified internal LLM tokens + Reported external MCP costs (in `numeric(12, 6)` USD converted to `€` on display).
   - *Valued Human Time*: Sum of active durations spent on human anchors, Gate reviews, and arbitrations.
   - *TTM Gain*: Time difference between total elapsed run time and the declared manual process baseline (`finops_workflow_baselines.manual_time_minutes`).
2. **4-Level Hierarchical Budget Circuit Breaker (`AD-21`)**:
   Before each costly LLM call and on each step transition, the circuit breaker checks cumulative spend against the Run cap (`workflow_runs.budget_max_usd`) and scope budgets (`GLOBAL -> BU -> TEAM -> WORKSPACE`).
   - If the warning threshold ($80\%$) is crossed: emits a notification Outbox event.
   - If the hard ceiling ($100\%$) is exceeded: immediate suspension of the step to `PAUSED_BUDGET_EXCEEDED` and of the Run to `PAUSED_BUDGET_EXCEEDED`.
3. **Agent Infinite-Loop Protection**:
   The number of correction attempts per step (cognitive router escalations or consecutive Gate rejections) is bounded by `max_agent_retries` (default: `3`). Beyond this, the step and the Run transition to `PAUSED_MAX_RETRIES`.
4. **Resume & Budget Extension Protocol (`Budget Override`)**:
   Resuming a paused Run requires an explicit human action by an authorized manager (`POST /api/v1/runs/{run_id}/budget-override`) specifying the budget extension amount and reason. This persists a row in `finops_budget_overrides`, emits `BudgetOverrideApproved`, and wakes the DBOS workflow without state loss.

---

### 3.3 Story 6.3 — Executive Cognitive Impact Dashboard, Anti-Rubber-Stamping & Human Reversibility Index

#### Business Objective
Prevent AI acceleration from turning engineers and experts into passive "rubber-stampers" or creating hidden technical debt, by monitoring 3 objective human mastery counter-metrics and providing automated recommendations to adjust validation policies.

#### The 3 Human Mastery Indicators (`FR-27`)
1. **Active Expert Framing Ratio (*Human-Led Think*, `SM-C2`)**:
   $$\text{Ratio} = \frac{\text{Time spent on Mandatory Human Anchors} + \text{Arbitrations} + \text{Challenges}}{\text{Total Human Execution Time}}$$
   - *Excellence target*: $\ge 40\%$.
   - *Behavior*: If the ratio drops below $40\%$, an amber alert signals an imbalance toward passive review rather than intent framing.
2. **Quick-Pass Approval / Rubber-Stamping Rate (`SM-C1`)**:
   Percentage of human Gate approvals carrying the `fast_approval_warning: true` flag (approving an artifact $> 1000$ words in under 15 seconds) or without consulting the *Review Briefing*.
   - *Tolerance threshold*: $< 5\%$.
   - *Behavior*: If the rate exceeds $5\%$, a red alert is raised for the Tech Lead and BU leadership.
3. **Architecture Drift / Human Reversibility Index (`SM-C3`)**:
   Rate of structural deviations observed against locked decisions in `ARCHITECTURE-SPINE.md` or Level 1/2 Ontology rules.
   - *Absolute target*: $0\%$ deviation not covered by a signed formal waiver (`workspace_exception_waivers`).

#### Gate Adjustment Recommendation Engine
When a workflow exhibits a Human Gate pass rate $> 98\%$ over a 30-day window with a median review time below the minimum threshold and `0` modifications or comments:
- The system emits an actionable recommendation:
  - *Option A*: Switch the Gate from `mandatory_full` policy to `risk_or_exception_based` or `sampling` (20% random draw) to reduce *Gate Fatigue*.
  - *Option B*: Strengthen upstream *Mandatory Human Anchors* in the workflow if the step is critical.

---

### 3.4 Story 6.4 — Multi-Metric FinOps Telemetry for MCP Services & Remote Agents (`_meta.usage` / `X-Orcia-Usage`), `RemoteUsageSanitizer`, `🌐 External Services & Agents` Tab & Per-Connector Isolated Circuit Breaker (`AD-12`, Principle M.3)

#### Business Objective
Seamlessly and securely integrate consumption from third-party MCP tool servers and remote agents (A2A), normalize distinct billing metrics without confusion in the UI, and protect the system against malicious or corrupted data via the `RemoteUsageSanitizer` filter and an isolated per-connector circuit breaker.

#### The 3 Metric Formats & Valuation
1. **Format A — Remote LLM Tokens**: `input_tokens`, `output_tokens`, `model_name`.
2. **Format B — Direct Monetary Cost**: `cost_amount`, `currency` (`EUR`, `USD`).
3. **Format C — Business Units / Credits**: `unit_count`, `unit_name` (e.g. `pages_ocr`, `recherches_web`, `credits_api`, `secondes_gpu`).
4. **Three Configurable Valuation Modes on the Connector**:
   - `NATIVE_TELEMETRY` (default): Uses metadata declared in `CallToolResult._meta.usage`, the A2A response body, or the `X-Orcia-Usage` header.
   - `FIXED_SCALE` (reference rate scale): Applies the rate scale configured in ORCIA (`fixed cost per call` or `fixed cost per unit`) when no direct cost is returned.
   - `VOLUMETRIC_ONLY`: Tracks only call and unit volumes without monetary attribution.

#### `RemoteUsageSanitizer` Safeguard (Defense in Depth)
Since any third-party MCP server is treated as an untrusted infrastructure component (`AD-19`):
- Immediate rejection of any negative value ($< 0$), `NaN`, or infinity (`Infinity`).
- Per-call safety cap: **`max_reported_cost_per_call_eur`** (configurable, default: `5.00 €`). If the declared value exceeds this threshold, it is automatically capped at $5.00$ € and the `RemoteUsageAnomalyCapped` event is emitted.
- Unified conversion to the `NUMERIC(12, 6)` USD pivot in the database using the reference exchange rate.

#### Per-Connector Isolated Circuit Breaker (`CIRCUIT_OPEN`, `AD-12`)
Each connector has its own caps (e.g., `max 50 € / month` or `500 calls / day`).
- If the connector exceeds its quota or accumulates anomalies: only its status transitions to **`CIRCUIT_OPEN`** in `ConnectorInvoker`.
- **Guaranteed isolation**: Opening an external MCP connector's circuit breaker **never** blocks internal Space LLM models or other connectors.

---

## 4. System Architecture, Hexagonal Contracts & Winston Decisions (🏗️)

### 4.1 Acyclic Boundaries `import-linter` (`AD-19`)

Summary of formal contracts defined in `pyproject.toml`:
- **Contract 1**: `orcia_api | orcia_worker` $\rightarrow$ `orcia_connectors` $\rightarrow$ `orcia_core`.
- **Contract 2 (`orcia_core` internal hierarchy)**:
  ```
  Layer 1 : bootstrap | orchestration | packs
  Layer 2 : blackboard | ontology | rag | gates | audit_finops | workflows
  Layer 3 : catalog
  Layer 4 : permissions
  Layer 5 : domain | ports | config | observability | storage
  Layer 6 : kernel
  ```
- **Contract 3 (Pure core & zero framework)**: Forbidden to import `fastapi`, `sqlalchemy`, `dramatiq`, `dbos`, `redis`, `litellm`, etc. in `orcia_core.kernel`, `domain`, and `ports`.

#### Derived Architectural Constraints:
1. `audit_finops` (Layer 2) **must never import** `orchestration`, `bootstrap`, or `packs` (Layer 1), nor its Layer 2 peers (`gates`, `blackboard`).
2. `permissions` (Layer 4, where `ConnectorInvoker` resides) sits **below** `audit_finops`: it **must never import** `audit_finops`.
3. **Design of `packages/orcia-core/src/orcia_core/ports/finops_telemetry.py`**:
   To allow `permissions` (`ConnectorInvoker`) to invoke the sanitizer and check quotas without importing `audit_finops`, all interfaces and data structures live in `orcia_core.ports` (Layer 5).

### 4.2 Formal Definition of the `finops_telemetry.py` Port

```python
"""Hexagonal telemetry, audit and finops ports (`AD-12`, `AD-19`, `Story 6.4`).

Pure hexagonal contracts — zero framework dependencies, zero cross-domain cycles.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Protocol, runtime_checkable

ValuationMode = Literal["NATIVE_TELEMETRY", "FIXED_SCALE", "VOLUMETRIC_ONLY"]
CircuitBreakerState = Literal["CLOSED", "CIRCUIT_OPEN", "HALF_OPEN"]
CostSource = Literal["INTERNAL_VERIFIED", "EXTERNAL_REPORTED", "ESTIMATED_SCALE"]


@dataclass(frozen=True, slots=True)
class RemoteUsageRawPayload:
    """Raw telemetry payload extracted from MCP _meta.usage or X-Orcia-Usage header."""

    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_amount: float | None = None
    currency: str | None = None
    unit_count: float | None = None
    unit_name: str | None = None
    model_name: str | None = None
    raw_metadata: dict[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class SanitizedRemoteUsage:
    """Sanitized, currency-normalized and bounded telemetry record."""

    input_tokens: int
    output_tokens: int
    cost_usd: float
    cost_eur: float
    cost_source: CostSource
    native_metric_type: str | None
    native_metric_value: float | None
    native_currency: str | None
    reported_by_remote: bool
    is_anomaly_capped: bool
    original_reported_cost_eur: float | None = None


@dataclass(frozen=True, slots=True)
class FinopsCostLedgerEntry:
    """Immutable accounting entry ready for audit_ledger insertion."""

    run_id: str | None
    step_execution_id: str | None
    actor_type: str
    actor_id: str
    event_type: str
    summary: str
    model_id: str | None
    inference_tier: str | None
    effort: str | None
    input_tokens: int
    output_tokens: int
    cost_usd: float
    cost_source: CostSource
    native_metric_type: str | None
    native_metric_value: float | None
    native_currency: str | None
    reported_by_remote: bool
    latency_ms: int
    trace_id: str
    run_lock_sha256: str | None
    pre_prompt_sha256: str | None
    workflow_contract_sha256: str | None
    cas_references: list[str]
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class CircuitBreakerDecision:
    """Evaluation result of a connector or workflow budget circuit breaker."""

    is_allowed: bool
    circuit_state: CircuitBreakerState
    reason: str
    remaining_budget_usd: float | None = None
    current_burn_usd: float | None = None


@runtime_checkable
class RemoteUsageSanitizerPort(Protocol):
    """Port for sanitizing external MCP and A2A consumption telemetry."""

    def sanitize(
        self,
        raw: RemoteUsageRawPayload,
        *,
        valuation_mode: ValuationMode,
        fixed_cost_per_call_eur: float,
        fixed_cost_per_unit_eur: float,
        max_reported_cost_per_call_eur: float,
    ) -> SanitizedRemoteUsage: ...


@runtime_checkable
class ConnectorQuotaGuardPort(Protocol):
    """Port for checking and updating isolated connector quotas."""

    async def evaluate_call_allowed(
        self,
        connector_id: str,
        scope_type: str,
        scope_id: str | None,
    ) -> CircuitBreakerDecision: ...

    async def record_call_usage(
        self,
        connector_id: str,
        usage: SanitizedRemoteUsage,
    ) -> None: ...


@runtime_checkable
class BudgetCircuitGuardPort(Protocol):
    """Port for evaluating hierarchical workflow run and scope budgets."""

    async def evaluate_budget_allowance(
        self,
        run_id: str,
        estimated_step_cost_usd: float,
    ) -> CircuitBreakerDecision: ...


@runtime_checkable
class AuditLedgerSinkPort(Protocol):
    """Port for recording immutable provenance entries."""

    async def record_entry(self, entry: FinopsCostLedgerEntry) -> str: ...
```

### 4.3 Composition Root Wiring (`apps/api` & `apps/worker`)

In accordance with `AD-19` (Rule 4: Zero import-time singletons, single assembly at startup):
- Concrete implementations live in `packages/orcia-core/src/orcia_core/audit_finops/`:
  - `RemoteUsageSanitizer` implements `RemoteUsageSanitizerPort`.
  - `SqlConnectorQuotaGuardService` implements `ConnectorQuotaGuardPort`.
  - `SqlBudgetCircuitGuardService` implements `BudgetCircuitGuardPort`.
  - `SqlAuditLedgerService` implements `AuditLedgerSinkPort`.
- Instantiation occurs in `apps/api/src/orcia_api/lifespan.py` (`app.state.finops_sanitizer`, `app.state.audit_ledger_service`, etc.) and is injected via FastAPI `Depends()`.
- On the `apps/worker` side, the Outbox subscriber (`apps/worker/src/orcia_worker/outbox_relay.py`) consumes events and invokes `SqlAuditLedgerService` via the transactional `AsyncSession`.

### 4.4 Relational Schema & Detailed Alembic Migrations

#### Linear Chain from `head = 20261115_2359`

1. **Migration 6.1: `20261116_0601_story_6_1_audit_ledger_append_only.py`**
   - Creation of `audit_ledger` with all `UUIDv7` columns, `NUMERIC(12, 6)` types, indexes, and immutable trigger `prevent_audit_ledger_mutation`.
   - Expansion of the `domain_events_outbox_event_type_check` CHECK constraint to the 19 allowed events.
2. **Migration 6.2: `20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py`**
   - Expansion of `workflow_runs.status` with `'PAUSED_MAX_RETRIES'`.
   - Expansion of `step_executions.status` (`ck_step_executions_status`) with `'PAUSED_BUDGET_EXCEEDED'` and `'PAUSED_MAX_RETRIES'`.
   - Creation of `finops_scope_budgets`, `finops_workflow_baselines`, `finops_budget_overrides`.
3. **Migration 6.4: `20261116_0604_story_6_4_remote_connector_quotas_and_telemetry.py`**
   - Creation of `finops_connector_quotas` with ceiling management, valuation modes, and circuit-breaker states.

#### Day-0 Reset Script (`infra/scripts/maintenance/09_reset_db_first_boot.py`)
- `audit_ledger` is **already protected** in `PROTECTED_TABLES` (line 42).
- The 4 mutable tables created by Epic 6 are added at the head of the `ORDERED_MUTABLE_TABLES_TO_CLEAR` tuple:
  ```python
  ORDERED_MUTABLE_TABLES_TO_CLEAR: tuple[str, ...] = (
      "finops_budget_overrides",
      "finops_workflow_baselines",
      "finops_scope_budgets",
      "finops_connector_quotas",
      "domain_events_outbox",
      ...,
  )
  ```

---

## 5. User Experience Design & Sally Direction C (🎨)

### 5.1 Reconciliation `/activity` (`CAP-065`) vs `/finops` (`CAP-200`)

```mermaid
sequenceDiagram
    autonumber
    actor Sophie as Sophie (SecOps / Auditor)
    participant UI as apps/web (/activity)
    participant API as apps/api (/api/v1/audit/ledger)
    participant DB as PostgreSQL 18 (audit_ledger)

    Note over UI: Strict preservation of 100% of existing data-testid attributes
    Sophie->>UI: Opens Activity Log (/activity)
    UI->>API: GET /api/v1/audit/ledger?scope_path=...&time_window=7D
    API->>DB: SELECT * FROM audit_ledger ORDER BY created_at DESC
    DB-->>API: Paginated rows
    API-->>UI: 200 OK (Paginated RFC 9457 envelope)
    UI-->>Sophie: Renders ActivityLogExplorerView

    Sophie->>UI: Clicks "Inspect provenance" (Run #123)
    UI->>API: GET /api/v1/audit/ledger/run-123/export?format=json
    API->>DB: SELECT * FROM audit_ledger WHERE run_id = 'run-123'
    DB-->>API: Events, SHA-256, Actors
    API-->>UI: 200 OK (Certified provenance dossier)
    UI-->>Sophie: Displays provenance tree + .json/.md download
```

### 5.2 `📊 FinOps` Screen (`/finops`) — Direction C Standard

#### 3-Level Direction C Grid:
1. **Sober & Contextualized Header**:
   - Title: `📊 FinOps & Economic Governance`
   - Subtitle (1 sentence): *"Steer the economic equation of your processes, track model and remote connector consumption, and master human reversibility."*
   - `ContextualInfoTriggerButton`: `<ContextualInfoTriggerButton sectionId="finops-overview" />` (`ⓘ`).
   - 3-pill scope selector: `📍 This Space` | `👥 This Team / BU` | `🌐 Entire Platform`.
   - Primary button: `+ Configure a ceiling` opening an `OrciaDialog` modal.
2. **Day-0 Empty State (`total == 0` after `pnpm db:reset`)**:
   - Per `Principle C`, `0/0/0/0` counters and charts are **hidden**.
   - Clean single-sentence white card: *"No consumption has been recorded on this scope yet. Costs and metrics will appear upon the first execution of a process or the test bench."*
3. **Four Sober KPI Counters (as soon as `total >= 1`)**:
   - **Card 1 — `CONSOLIDATED COST (€)`**:
     - Large figure: e.g. `142.50 €`
     - Sober two-tone subline: `124.10 € verified internal` · `18.40 € reported (MCP)`
   - **Card 2 — `LLM TOKENS (INTERNAL & REMOTE)`**:
     - Large figure: e.g. `3.42 M`
     - Subline: `3.10 M internal models` · `320 k remote agents`
   - **Card 3 — `EXTERNAL CALLS & UNITS (MCP)`**:
     - Large figure: e.g. `1,840 calls`
     - Subline: `450 OCR pages` · `120 API queries` · `0 mixed units`
   - **Card 4 — `CACHE SAVINGS & CIRCUIT BREAKERS`**:
     - Large figure: e.g. `38.20 € saved`
     - Status badge: `🟢 0 active circuit breakers` (or `🟠 1 suspended connector`)

#### The 4 `OrciaTabBar` Tabs (`@radix-ui/react-tabs`)
- **Tab 1: `Overview & Processes`**:
  - Table breaking down each process: *Workflow Name*, *Executions*, *Amortized Setup Cost*, *Consolidated Run Cost*, *Valued Human Time*, *TTM Delta vs Baseline* (e.g. `-68% lead time`), *Status*.
  - Priority section for **Paused Runs** (`PAUSED_BUDGET_EXCEEDED`, `PAUSED_MAX_RETRIES`) featuring the direct **`Grant budget extension →`** button.
- **Tab 2: `By Model & Effort Level`**:
  - Cross-tabulation of spend by Cognitive Tier (`simple`, `medium`, `complex`, `auto`) and Effort (`fast`, `balanced`, `deep`).
  - Escalation rate in `auto` mode and Redis cache volume saved.
- **Tab 3: `🌐 External Services & Agents`**:
  - Exhaustive table of MCP servers and A2A agents:
    - Columns: *Service / Agent*, *Type*, *Call Volume*, *Native Metric Consumed*, *Valuation Mode*, *Consolidated Cost (€)*, *Circuit-Breaker Status* (`🟢 Operational` / `🔴 Suspended`), *Action (`↻ Reset`)*.
- **Tab 4: `Human Mastery & Quality`**:
  - Visualization of the **3 governance counter-metrics**:
    - Gauge 1: *Active Framing Ratio* (Green gauge if $\ge 40\%$, amber if $< 40\%$).
    - Gauge 2: *Quick-Pass Approval / Rubber-Stamping Rate* (Green if $< 5\%$, red if $\ge 5\%$).
    - Gauge 3: *Architecture Drift Index* (Green if $0\%$, amber if unacknowledged deviation).
  - **Gate Adjustment Recommendations** box offering 1-click switching of a Gate to sampling or adding a mandatory anchor.

### 5.3 Strict Anti-Jargon FR/EN Glossary

| Internal Code / Concept | French Business Label (`fr.ts`) | English Business Label (`en.ts`) | Usage Rule |
| :--- | :--- | :--- | :--- |
| `Rubber-Stamping` | `Validations expéditives` | Quick-pass approvals | Strict ban on the English term in the FR UI. |
| `Pattern Drift` | `Écarts d'architecture` | Architecture deviations | Never show raw terms in reports or badges. |
| `Human-Led Think` | `Cadrage actif d'expert` | Active expert framing | Clear label for business decision-makers. |
| `CIRCUIT_OPEN` | `Connecteur suspendu` | Connector suspended | Understandable amber/red badge. |
| `PAUSED_BUDGET_EXCEEDED` | `En pause · Plafond atteint` | Paused · Budget exceeded | Explicit status on the execution. |
| `PAUSED_MAX_RETRIES` | `En pause · Tentatives max atteintes` | Paused · Max retries reached | Immediate diagnosis of the halt. |
| `ADMIN_CONNECTION_TEST` | `Test de connexion administrateur` | Administrator connection test | Actor badge in the audit log. |
| `_meta.usage` | `Télémétrie déclarée par le service` | Service-reported telemetry | Avoids JSON-RPC protocol jargon. |
| `audit_ledger` | `Registre de provenance` | Provenance ledger | Authoritative, regulatory-grade title. |
| `INTERNAL_VERIFIED` | `Coût interne vérifié` | Verified internal cost | Absolute accounting clarity. |
| `EXTERNAL_REPORTED` | `Coût externe déclaré` | Reported external cost | Absolute accounting clarity. |
| `FIXED_SCALE` | `Barème de référence` | Reference rate scale | Transparent valuation rule. |

---

## 6. API Interface Contracts & Schemas

### 6.1 OpenAPI / Pydantic Specification (`apps/api/src/orcia_api/schemas/`)

#### 1. `audit.py` Schemas
- `AuditLedgerEntryResponse`:
  `id: UUID`, `timestamp: datetime`, `actor_type: str`, `actor_name: str`, `actor_email: str | None`, `event_type: str`, `event_type_label: str`, `summary: str`, `scope_path: str`, `cost_usd: float`, `cost_source: str`, `model_id: str | None`, `latency_ms: int`, `trace_id: str`, `has_cas_artifacts: bool`.
- `AuditProvenanceExportResponse`:
  `run_id: UUID`, `workflow_title: str`, `exported_at: datetime`, `run_lock_sha256: str`, `pre_prompt_sha256: str`, `workflow_contract_sha256: str`, `compliance_status: "VERIFIED_COMPLIANT" | "DEVIATION_DETECTED"`, `steps: list[AuditStepProvenanceItem]`, `actors_involved: list[str]`, `markdown_attestation: str`.

#### 2. `finops.py` Schemas
- `FinopsOverviewResponse`:
  `total_cost_usd: float`, `total_cost_eur: float`, `verified_internal_cost_eur: float`, `reported_external_cost_eur: float`, `total_llm_tokens: int`, `internal_tokens: int`, `remote_tokens: int`, `total_external_calls: int`, `external_units_breakdown: dict[str, float]`, `cache_savings_eur: float`, `active_circuit_breakers_count: int`, `paused_runs_count: int`.
- `FinopsProcessItemResponse`:
  `workflow_id: UUID`, `workflow_title: str`, `runs_count: int`, `amortized_setup_cost_eur: float`, `run_cost_eur: float`, `human_time_cost_eur: float`, `baseline_manual_cost_eur: float`, `ttm_reduction_pct: float`, `active_budget_override: bool`.
- `FinopsConnectorTelemetryItemResponse`:
  `connector_id: UUID`, `connector_name: str`, `connector_type: str`, `total_calls: int`, `native_metric_consumed: str`, `valuation_mode: str`, `consolidated_cost_eur: float`, `quota_limit_eur: float`, `quota_used_pct: float`, `circuit_state: str`.
- `FinopsCognitiveGovernanceResponse`:
  `active_framing_ratio: float`, `active_framing_alert: bool`, `rubber_stamping_rate: float`, `rubber_stamping_alert: bool`, `pattern_drift_index: float`, `pattern_drift_alert: bool`, `recommendations: list[GateAdjustmentRecommendation]`.
- `FinopsBudgetOverrideRequest`:
  `override_amount_usd: float`, `reason: str`.

---

## 7. `AD-17` 5-Layer Test Matrix

| `AD-17` Layer | Check Type | Dedicated Test Files | Tested Invariants & Success Criteria |
| :--- | :--- | :--- | :--- |
| **Layer 1a** | Python Unit (`pytest` + `hypothesis`) | `tests/unit/test_story_6_1_audit_ledger_sink_and_immutability.py`<br>`tests/unit/test_story_6_2_finops_budget_guards_and_pauses.py`<br>`tests/unit/test_story_6_3_cognitive_governance_and_drift.py`<br>`tests/unit/test_story_6_4_remote_usage_sanitizer_and_quotas.py` | - Outbox idempotency by `source_event_id`.<br>- Full cost formulas and TTM calculation.<br>- `hypothesis` properties on `RemoteUsageSanitizer` (negatives, `NaN`, overflow, currency conversion).<br>- `PAUSED_BUDGET_EXCEEDED` and `PAUSED_MAX_RETRIES` suspension.<br>- Coverage $\ge 90\%$. |
| **Layer 1b** | TypeScript Unit (`Vitest`) | `apps/web/src/__tests__/story-6-1-activity-provenance-export-and-f5.test.tsx`<br>`apps/web/src/__tests__/story-6-2-finops-dashboard-kpis-and-modals.test.tsx`<br>`apps/web/src/__tests__/story-6-4-finops-connector-quotas-and-circuit.test.tsx` | - Hiding of the 4 KPIs when empty (`total == 0`).<br>- F5 reload survival (`unmount()` + `render()`).<br>- Strict `zero-dead-buttons-and-silent-catches-audit.test.tsx` check.<br>- Zero hardcoded hex colors outside `tokens.css`. |
| **Layer 2** | Vertical Integration (`testcontainers` PG18) | `tests/integration/api/test_story_6_1_audit_ledger_postgres18.py`<br>`tests/integration/api/test_story_6_2_finops_budgets_and_overrides_postgres18.py`<br>`tests/integration/api/test_story_6_4_connector_telemetry_postgres18.py` | - Attempted `UPDATE` or `DELETE` on `audit_ledger` raising `ERR_AUDIT_LEDGER_IMMUTABLE`.<br>- Real `AsyncClient` $\rightarrow$ DB `SELECT` wiring on PostgreSQL 18.<br>- Resumption of paused workflow after `/budget-override` call. |
| **Layer 3** | OpenAPI & Architecture Contracts | `openapi-typescript` 0-diff<br>`lint-imports` (`pyproject.toml`)<br>`lint_spine.py` | - Zero divergence on OpenAPI 3.1 schema.<br>- 5 `import-linter` contracts validated (`0` violations).<br>- Strict compliance with all 19 ADs in `ARCHITECTURE-SPINE.md`. |
| **Layer 4** | Deterministic AI Evals | `tests/evals/test_story_6_2_cognitive_escalation_finops.py` | - $0 validation of cost attribution scenarios during automatic cognitive escalations. |
| **Security** | Red-Team & Leak | `tests/security/test_story_6_1_canary_leak_and_scope_guard.py` | - `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection by `enforce_scope_mutation_guard`.<br>- Zero canary secret leakage (`test_canary_secret_absence`). |
| **Layer 5** | Dual-Server Playwright E2E | `apps/web/e2e/12-finops-and-audit-provenance.spec.ts` | - End-to-end journey: step launch $\rightarrow$ audit recording $\rightarrow$ FinOps inspection $\rightarrow$ pause $\rightarrow$ budget extension $\rightarrow$ Markdown export. |

---

## 8. Conclusion & Next Steps (Phase 2 Launch)

This pre-analysis document, jointly authored by **Winston 🏗️** and **Sally 🎨**, locks all system constraints, interface contracts, relational schemas, and Direction C ergonomics requirements for Epic 6.

**Phase 2 (Story Specification Authoring)** has generated the 4 official specifications ready for development:
- `spec-6-1-registre-de-provenance-auditable-immuable-audit_ledger-appen.md`: Immutable ledger, `ADMIN_CONNECTION_TEST` live tests, provenance export, and `/activity` overhaul.
- `spec-6-2-comptabilité-finops-complète-coût-de-setup-coût-de-run-vs-tt.md`: FinOps accounting, Setup/Run amortization vs TTM, run suspension, and budget override.
- `spec-6-3-tableau-de-bord-exécutif-d-impact-cognitif-anti-rubber-stamp.md`: The 3 counter-metrics, alerts, and Gate recommendation engine.
- `spec-6-4-télémétrie-finops-multi-métriques-mcp-agents-distants-remoteu.md`: `RemoteUsageSanitizer` validator, multi-metric telemetry, and per-connector isolated circuit breaker.
