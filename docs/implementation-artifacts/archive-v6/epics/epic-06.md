## Epic 6: Executive Governance, Immutable Auditable Provenance, Consolidated FinOps (Internal LLMs + Remote MCP/Agent Telemetry) & Human Reversibility

Enable BU Directors, Product Leads, and Auditors (`Claire UJ-8`, `Sophie UJ-6`) to steer in **📊 FinOps** the consolidated economic equation of their processes (*Setup Cost + Verified Internal Run Cost + Declared External MCP/A2A Cost vs. TTM gain*) protected by the **`RemoteUsageSanitizer`** validator (`_meta.usage` / `X-Orcia-Usage`), budget and anti-loop circuit breakers (`PAUSED_BUDGET_EXCEEDED`, `PAUSED_MAX_RETRIES`), and per-connector isolated circuit breakers (`CIRCUIT_OPEN`, `AD-12`), inspect and export the immutable *Auditable Provenance* of each Step, Gate, and hot connection test (`audit_ledger`, `ADMIN_CONNECTION_TEST`), and track the 3 cognitive governance counter-metrics (*Active Framing Ratio $\ge 40\%$*, *Rubber-Stamping Rate $< 5\%$*, *Pattern Drift / Human Reversibility Index $0\%$*) with automatic Gate adjustment recommendations.

> **Reconciliation of 2026-11-08 (`CAP-ACT-3`)**: code finding — no Alembic migration creates `audit_ledger`, `packages/orcia-core/.../audit_finops/` contains only `errors.py`, `/finops` is only a `ModuleWorkspaceView` shell, and the **Activity Log** (`/activity`, `CAP-065`, delivered out-of-epic on 2026-11-05) reads `auditEvents` from the onboarding snapshot (`bootstrap_accostage.py`), **without** an append-only ledger. Stories 6.1 to 6.4 therefore remain **entirely `backlog`**. Rebaselining: (a) Story 6.1 must **replace the source** of `/activity` with `audit_ledger` (the `ActivityLogExplorerView` component and its filters are reused, not recreated); (b) progress statuses are tracked in `capabilities.yaml` (`CAP-065` partial, `CAP-200` planned).

### Story 6.1: Immutable Auditable Provenance Ledger (`audit_ledger` Append-Only), Hot-Test Traceability (`ADMIN_CONNECTION_TEST`) & JSON/Markdown Compliance Export

As a SecOps Engineer or Internal Auditor (`Sophie UJ-6`, `Claire UJ-8`),
I want to immutably record in `audit_ledger` the complete provenance of every Step, Gate, MCP/remote Agent call (with the nature of declared metrics), and test-bench hot test (`ADMIN_CONNECTION_TEST`), and export it as JSON/Markdown,
So that we can prove 100% regulatory compliance regarding which exact resources, internal models or remote services, and human experts produced and approved each deliverable without polluting production runs (`FR-25`, `AD-12`, `AD-19`, `NFR-SEC-3`, `Principle M.2`).

**Acceptance Criteria:**

**Given** the Alembic migration creating the `audit_ledger` table protected by a PostgreSQL trigger `BEFORE UPDATE OR DELETE RAISE EXCEPTION` (`NFR-SEC-3`) and the idempotent Outbox subscriber of `packages/orcia-core/audit_finops` (`AD-19`)
**When** an LLM call, *Skill*/*MCP*/*A2A remote Agent* execution, test-bench hot test (`actor_type: ADMIN_CONNECTION_TEST`, isolated outside production runs), *Jira* mutation, *Gate* passage, human action, or system setting change (`SettingsChanged`, `AD-21`) occurs
**Then** `packages/orcia-core/audit_finops` consumes events from `domain_events_outbox` (`StepCompleted`, `GateEvaluated`, `ArtifactProduced`, `RunTerminated`, `SettingsChanged`) without inbound coupling from `orchestration/engine.py` and writes without duplicates (idempotency by `event_id`) an ISO-8601 UTC timestamped entry containing `run_id` (nullable for `ADMIN_CONNECTION_TEST`), `step_execution_id`, `actor_type`, `actor_id`, `event_type`, `model_id`, `inference_tier`, `effort`, `input_tokens`, `output_tokens`, `cost_usd`, `native_metric_type`, `native_metric_value`, `reported_by_remote`, `latency_ms`, `trace_id`, `run_lock_sha256`, the `SHA-256` hashes of the *AI Pre-Prompt* and *Workflow Contract*, and the CAS (`SeaweedFS`) references of injected prompts/KB chunks (`FR-25`, `AD-12`, `AD-19`, `AD-21`)
**And** any `UPDATE` or `DELETE` attempt on `audit_ledger` raises an immediate PostgreSQL exception.

**Given** an authorized auditor in **📊 FinOps** (`g f`, `apps/web/src/features/finops/`)
**When** they inspect a *Workflow Run* or call `GET /api/v1/audit/ledger/{run_id}/export?format=json|md`
**Then** the system generates the full **Auditable Provenance** dossier attesting that no step consumed any resource absent from `run-lock.json`
**And** `lint-imports` passes with `0` violations and unit (`pytest`) and integration (`testcontainers` PG18 verifying the append-only trigger + SeaweedFS) tests cover $\ge 90\%$ of the module (`AD-17`, `AD-19`).

### Story 6.2: Full FinOps Accounting (Setup Cost + Run Cost vs. TTM) & Budget / Anti-Loop Circuit Breakers

As a BU Director or Team Lead (`Claire UJ-8`, `Marc UJ-5`),
I want to account in real time for the full cost of a process (Setup amortization + LLM token cost + human framing/review time) compared against Time-to-Market savings, and automatically suspend any Run exceeding its budget ceiling or maximum retry count,
So that we measure the $\ge 25\%$ total cost reduction (`SM-1`) while eliminating any risk of financial runaway from an infinite agent loop (`FR-26`, `AD-12`, `AD-19`).

**Acceptance Criteria:**

**Given** a *Workflow*, a *Workflow Run*, and the scope hierarchy (`GLOBAL -> BU -> TEAM -> WORKSPACE`, `AD-21`) configured with `max_cost_usd`, hierarchical quotas, and `max_agent_retries` (default: `3`), as well as a declared baseline for manual cost and TTM
**When** a Step accumulates LLM calls (including `auto` router escalations recorded in `inference_attempts`) or correction loops following a Gate rejection
**Then** the circuit breaker checks Run and scope thresholds before every expensive LLM call and at every transition: if reached, it immediately suspends the step in `PAUSED_BUDGET_EXCEEDED` or `PAUSED_MAX_RETRIES`, emits an SSE alert via `domain_events_outbox` to the Run owner, and requires human arbitration or an explicit extension (`POST /api/v1/runs/{run_id}/budget-override`) to resume (`FR-26`, `AD-12`, `AD-19`, `AD-21`).

**Given** a BU Director (`Claire, UJ-8`) viewing **📊 FinOps** or querying `Mon Assistant`
**When** the FinOps dashboard is displayed
**Then** it breaks down by *Step*, by *Cognitive Tier (`simple | medium | complex | auto`)* and *Effort level (`default | fast | balanced | deep`)*, by *Workflow Run*, by *Workflow*, and by *Team/BU* the **Setup Cost** (workflow design/maintenance time), **Run Cost** (LLM tokens in `numeric(12, 6)` USD + valued human time), and **Time-to-Market (TTM)** delta relative to the baseline (`SM-1`, `SM-5`, `AD-21`)
**And** `lint-imports` passes with `0` violations and unit (`hypothesis` on cost calculations and circuit breakers) and integration (`testcontainers` PG18 + Redis) tests cover $\ge 90\%$ of the FinOps service (`AD-17`, `AD-19`).

### Story 6.3: Executive Cognitive Impact Dashboard, Anti-Rubber-Stamping & Human Reversibility Index

As a BU Director, Tech Lead, or SecOps (`Claire UJ-8`, `Marc UJ-5`, `Sophie UJ-6`),
I want to track by Workflow and by Team/BU the 3 human and technical governance counter-metrics (Active Framing Ratio $\ge 40\%$, Rubber-Stamping Rate $< 5\%$, Pattern Drift / Human Reversibility Index $0\%$) and receive automatic Gate adjustment recommendations,
So that AI acceleration never turns our human experts into passive rubber-stampers or our codebase into an unmaintainable black box (`FR-27`, `AD-19`, `SM-C1`, `SM-C2`, `SM-C3`).

**Acceptance Criteria:**

**Given** data aggregated from `human_anchor_signatures`, `human_arbitration_requests`, `gate_evaluations` (`review_duration_ms`, `fast_approval_warning`), and `audit_ledger`
**When** the user opens the Governance & Reversibility tab of **📊 FinOps** (`g f`, `apps/web/src/features/finops/`)
**Then** the system computes and displays by *Workflow*, *Team*, and *BU* the **3 human mastery indicators (`FR-27`)**:
1. **Active Framing Ratio ("Human-Led Think") vs. Simple Proofreading (`SM-C2`)**: $\frac{\text{Human Anchors Time} + \text{Arbitrations} + \text{Challenges}}{\text{Total Human Time}}$ (amber alert if $< 40\%$).
2. **Blind Approval / Rubber-Stamping Rate (`SM-C1`)**: percentage of Human Gate approvals with `fast_approval_warning: true` or without opening the *Review Briefing* (red alert if $\ge 5\%$).
3. **Pattern Drift & Human Reversibility Index (`SM-C3`)**: rate of architectural deviations detected against `ARCHITECTURE-SPINE.md` (target $0\%$ excluding signed waivers).

**Given** a *Workflow* exhibiting a *Human Gate* approval rate $> 98\%$ with median review time below the minimum threshold and `0` edits/comments over a given period
**When** the governance analyzer evaluates the *Workflow*
**Then** it generates an alert and an actionable recommendation proposing either to switch the *Gate* to `risk_or_exception_based` / `sampling` policy or to strengthen *Mandatory Human-Led Anchors* (`FR-27`)
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`), evaluation (`orcia-evals`), and E2E (`Playwright`) tests cover $\ge 90\%$ of the dashboard and alert rules (`AD-17`, `AD-19`).

### Story 6.4: Multi-Metric FinOps Telemetry for MCP Services & Remote Agents (`_meta.usage` / `X-Orcia-Usage`), `RemoteUsageSanitizer`, `🌐 By MCP Service & Remote Agent` Tab & Per-Connector Isolated Circuit Breaker (`AD-12`, Principle M.3)

As a BU Director, Platform Administrator, or Team Lead (`Claire UJ-8`, `Karim UJ-9`, `Marc UJ-5`),
I want to collect and normalize consumption metrics returned by MCP servers and remote agents (`Remote LLM Tokens`, `Monetary Cost €/$`, `Business Units/Credits` + fallback conversion schedule), guard them against corrupted data via `RemoteUsageSanitizer`, clearly break down verified internal cost and declared external cost in `📊 FinOps`, and isolate each connector's circuit breaker,
So that we track real consolidated cost without ever adding apples and oranges or letting a buggy third-party MCP server exhaust the global budget or block internal LLMs (`FR-26`, `AD-12`, `AD-19`, `Principle M.3`).

**Acceptance Criteria:**

**Given** a call executed via `ConnectorInvoker` to an MCP server or remote A2A agent returning a `CallToolResult._meta.usage` block or `X-Orcia-Usage` header (or returning no metrics)
**When** **`RemoteUsageSanitizer`** (`packages/orcia-core/audit_finops`) inspects the received telemetry before publishing to `domain_events_outbox` (`StepCompleted`)
**Then**:
1. It extracts the 3 metric formats (remote `input_tokens`/`output_tokens`, `cost`/`currency`, or `units`/`unit_name` such as `ocr_pages`, `api_searches`, `gpu_minutes`) or applies the **default conversion schedule** configured on the connector (`fixed cost per call` or `cost per unit × € exchange rate`);
2. It rejects any negative (`< 0`), `NaN`, or `Infinity` value, enforces the per-call safety cap **`max_reported_cost_per_call`** (default `€5.00`) by capping values above it and emitting `REMOTE_USAGE_ANOMALY_CAPPED`, and converts `native_currency` to the `numeric(12, 6)` USD pivot in the database (`AD-12`) for unified `€` display;
3. If a remote service exceeds its dedicated monthly or daily sub-ceiling (e.g., `max €50 / month` or `500 calls / day`), only that connector's circuit breaker transitions to **`CIRCUIT_OPEN`** in `ConnectorInvoker` (`AD-12`), without blocking the Space's internal LLM models.

**Given** the **`📊 FinOps`** screen (`apps/web/src/features/finops/`)
**When** the user views the **4 header KPI counters** and the **`🌐 By MCP Service & Remote Agent`** tab
**Then**:
1. Counter 1 (**`CONSOLIDATED COST (€)`**) displays the total in `€`, visually distinguishing **`Verified internal cost: X €`** and **`Declared external cost (MCP): Y €`**;
2. Counter 2 (**`LLM TOKENS (INTERNAL & REMOTE)`**) sums only true LLM tokens, while Counter 3 (**`EXTERNAL CALLS & UNITS (MCP)`**) displays separately the call count and business units (`OCR pages`, `API queries`, `credits`);
3. The **`🌐 By MCP Service & Remote Agent`** tab displays the detailed table (*Service / Agent*, *Type*, *Calls*, *Consumed native metric*, *Valuation mode `🟢 Real-time (_meta.usage)` vs. `🔵 Fixed schedule`*, *Consolidated cost (€)*, and *Quota / Ceiling*)
**And** `lint-imports` passes with `0` violations and unit (`pytest` + `hypothesis` on `RemoteUsageSanitizer` with negative/`NaN`/overflow values, `Vitest`) and integration (`testcontainers` PG18 + Redis) tests cover $\ge 90\%$ of the module (`AD-17`, `AD-19`).
