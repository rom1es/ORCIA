# Story 6.4 — Multi-Metric FinOps Telemetry for MCP Services & Remote Agents (_meta.usage / X-Orcia-Usage), RemoteUsageSanitizer, 🌐 External Services & Agents Tab & Per-Connector Isolated Circuit Breaker

> **File naming convention (Mandatory — created BEFORE any application code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/6-4-télémétrie-finops-multi-métriques-mcp-agents-distants-remoteu-tech-lead-report.md`

- **Date**: 2026-11-16
- **Story / Sprint Key**: `6-4-télémétrie-finops-multi-métriques-mcp-agents-distants-remoteu` (`Epic 6`)
- **Capability(ies)**: `CAP-200` (Multi-metric FinOps telemetry, RemoteUsageSanitizer & per-connector isolated circuit breaker) — classification: `feature` (see `AGENTS.md` §5 and `capabilities.yaml`)
- **Author / Context**: Winston (`bmad-agent-architect` 🏗️) & Sally (`bmad-agent-ux-designer` 🎨). Normalization of external metrics (tokens, direct cost, business units) via `RemoteUsageSanitizer` rejecting aberrant values ($< 0$, `NaN`, `Infinity`) and applying safety capping (`max_reported_cost_per_call_eur`, default €5.00) that triggers `RemoteUsageAnomalyCapped`. Creation of `finops_connector_quotas` table (Alembic migration), per-connector isolated circuit breaker (`CIRCUIT_OPEN`) in `ConnectorInvoker` via `ConnectorQuotaGuardPort` without impacting internal LLMs, and `@orcia/ui` tab `FinopsRemoteMcpServicesTab.tsx` distinguishing verified internal cost from declared external cost. Covers `FR-26`, `AD-12`, `AD-17`, `AD-19`, `Principle M.3`, and `NFR-SEC-4`.
- **Associated Commits**: `pending-implementation`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
Integrating external tools via Model Context Protocol (MCP) and remote agent-to-agent (A2A) communication creates specific isolation and billing challenges:
1. **Dispersion of billing models**: MCP servers return disparate metrics: remote LLM tokens (`input_tokens`, `output_tokens`), direct monetary costs in EUR or USD, or business consumption units (`pages_ocr`, `api_queries`, `gpu_minutes`). The UI must never "add apples and oranges".
2. **Untrusted third-party infrastructure & falsification risk**: An external MCP server may return corrupted or malicious values (negative amounts, `NaN` values destabilizing database calculations, or exorbitant costs of hundreds of euros for a single request). The `RemoteUsageSanitizer` filter must strictly sanitize and cap all incoming data.
3. **Collateral blocking risk (*Cascading Failure*)**: If an MCP connector exceeds its monthly quota or accumulates errors, its circuit breaker must open in isolation (**`CIRCUIT_OPEN`**). Under no circumstances must this trip suspend internal Workspace LLM models or other operational connectors.
4. **Controlled reset**: Resetting a connector's circuit breaker requires an explicit human action under RBAC/ABAC access control (`enforce_scope_mutation_guard`), forbidding any mutation in `READ_ONLY_OBSERVER` mode.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `ConnectorInvoker` (`packages/orcia-core/src/orcia_core/permissions/connector_invoker.py`): central invocation point for all connectors (upstream impact = 9 callers). Must be extended to query `ConnectorQuotaGuardPort` without directly importing `audit_finops` (to avoid violating `AD-19 Contract 2`).
  - `CircuitBreakerState`: must be consistently standardized under the `Literal["CLOSED", "CIRCUIT_OPEN", "HALF_OPEN"]` type across SQL, the hexagonal port, `ConnectorInvoker`, and the API.
  - `enforce_scope_mutation_guard`: must secure quota updates (`PUT /connectors/{id}/quota`) and circuit-breaker resets (`POST /connectors/{id}/reset-circuit`).
- **Exploration & Quantitative Data**:
  - The default `max_reported_cost_per_call_eur` cap is set to `5.000000` EUR. Any declared amount above this is automatically capped at this value and the `RemoteUsageAnomalyCapped` event is published.
  - Currency pivot: all costs are converted and stored in the database in USD `NUMERIC(12, 6)` and dynamically converted to EUR for display.
- **Refactoring & Technical Debt Opportunities**:
  - Centralization of all validation and rate-card logic in `RemoteUsageSanitizer` (reusable for MCP, A2A, and OpenAPI).
  - Addition of `finops_connector_quotas` to `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `09_reset_db_first_boot.py`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Linear Alembic Migrations
- Creation of `infra/migrations/versions/20261116_0604_story_6_4_remote_connector_quotas_and_telemetry.py` (`down_revision = "20261116_0602"`):
  - `finops_connector_quotas` table:
    - `id UUID PRIMARY KEY` (UUIDv7 via `uuid-utils`).
    - `connector_id UUID NOT NULL REFERENCES enterprise_connectors(id) ON DELETE CASCADE`.
    - `scope_type VARCHAR(32) NOT NULL DEFAULT 'WORKSPACE'`.
    - `scope_id UUID NULL`.
    - `max_reported_cost_per_call_eur NUMERIC(12, 6) NOT NULL DEFAULT 5.000000`.
    - `monthly_cost_ceiling_eur NUMERIC(12, 6) NOT NULL DEFAULT 50.000000`.
    - `daily_calls_ceiling INTEGER NOT NULL DEFAULT 500`.
    - `valuation_mode VARCHAR(32) NOT NULL DEFAULT 'NATIVE_TELEMETRY' CHECK (valuation_mode IN ('NATIVE_TELEMETRY', 'FIXED_SCALE', 'VOLUMETRIC_ONLY'))`.
    - `fixed_cost_per_call_eur NUMERIC(12, 6) NOT NULL DEFAULT 0.000000`.
    - `fixed_cost_per_unit_eur NUMERIC(12, 6) NOT NULL DEFAULT 0.000000`.
    - `unit_name VARCHAR(64) NULL`.
    - `circuit_state VARCHAR(32) NOT NULL DEFAULT 'CLOSED' CHECK (circuit_state IN ('CLOSED', 'CIRCUIT_OPEN', 'HALF_OPEN'))`.
    - `consecutive_anomalies INTEGER NOT NULL DEFAULT 0`.
    - `last_tripped_at TIMESTAMPTZ NULL`.
    - `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
  - Constraint `UNIQUE (connector_id, scope_type, scope_id)`.
  - Registration of `finops_connector_quotas` in `ORDERED_MUTABLE_TABLES_TO_CLEAR` of `09_reset_db_first_boot.py`.

### 2.2 Hexagonal Domain Core, Orchestration & Workers
- **Hexagonal Port (`packages/orcia-core/src/orcia_core/ports/finops_telemetry.py`)**:
  - `RemoteUsageRawPayload`, `SanitizedRemoteUsage`, `CircuitBreakerDecision`.
  - Protocols `RemoteUsageSanitizerPort` and `ConnectorQuotaGuardPort`.
  - Use of the uniform literal `CircuitBreakerState = Literal["CLOSED", "CIRCUIT_OPEN", "HALF_OPEN"]`.
- **Security Validator (`packages/orcia-core/src/orcia_core/audit_finops/remote_usage_sanitizer.py`)**:
  - Strict validation forbidding negative, `NaN`, and infinite values.
  - Capping at `max_reported_cost_per_call_eur` threshold and flagging `is_anomaly_capped = True`.
  - Support for the 3 valuation modes (`NATIVE_TELEMETRY`, `FIXED_SCALE`, `VOLUMETRIC_ONLY`).
  - Conversion to pivot currency USD `NUMERIC(12, 6)`.
- **Quota Guard & Circuit Breaker (`packages/orcia-core/src/orcia_core/audit_finops/connector_quota_service.py`)**:
  - Implements `ConnectorQuotaGuardPort`.
  - Transitions to `CIRCUIT_OPEN` upon reaching the monthly or daily cap, or after accumulating consecutive anomalies.
  - SQL queries in `_internal/sql_connector_quotas.py`.
- **`ConnectorInvoker` Integration (`packages/orcia-core/src/orcia_core/permissions/connector_invoker.py`)**:
  - Pre-call check to the port to verify whether the connector is allowed (`CLOSED` or `HALF_OPEN` probe).
  - Immediate blocking if `CIRCUIT_OPEN` without impacting other connectors or internal LLM models.

### 2.3 Backend API Layer, Security & Contracts
- **RFC 9457 Schemas (`apps/api/src/orcia_api/schemas/finops.py`)**:
  - `RemoteServiceTelemetryResponse`, `UpdateConnectorQuotaRequest`, `ResetCircuitBreakerResponse`.
- **FastAPI Endpoints (`apps/api/src/orcia_api/routers/finops.py`)**:
  - `GET /api/v1/finops/remote-services`: detailed return of MCP services and remote agents with usage, valuation modes, and circuit-breaker statuses.
  - `PUT /api/v1/finops/connectors/{connector_key}/quota`: quota cap update under `enforce_scope_mutation_guard`.
  - `POST /api/v1/finops/connectors/{connector_key}/reset-circuit`: circuit-breaker reset under `enforce_scope_mutation_guard`.
- **OpenAPI Client SDK (`packages/api-client/`)**:
  - TypeScript SDK regeneration via `scripts/export_openapi.py` (`0-diff`).

### 2.4 User Interface & Experience (`apps/web/` & `@orcia/ui`)
- **`@orcia/ui` Component (`packages/ui/src/primitives/finops/FinopsRemoteMcpServicesTab.tsx`)**:
  - Interactive table of MCP services and remote agents.
  - Clear display of the valuation mode (`🟢 Real-time` vs `🔵 Fixed rate`).
  - Explicit reset action button for services whose circuit breaker is open (`CIRCUIT_OPEN`).
- **KPI Bar Update (`FinopsKpiStrip.tsx`)**:
  - Counter 1 (**Consolidated cost**): visual breakdown `Verified internal cost: X €` vs `Declared external cost (MCP): Y €`.
  - Counter 2 (**LLM tokens**): exclusive sum of real LLM tokens.
  - Counter 3 (**External calls & units**): split display of call volume and business units (`OCR pages`, `queries`, etc.).
- **Mounting in `apps/web/src/features/finops/index.tsx`**:
  - Dedicated `🌐 External Services & Agents` tab.
  - Integration into `zero-dead-buttons-and-silent-catches-audit.test.tsx`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit Tests)**:
  - `test_story_6_4_remote_usage_sanitizer.py`: deterministic and `hypothesis` tests on corrupted payloads (negative values, `NaN`, infinities, overflow $> 5 €$, unknown currencies).
  - `test_story_6_4_connector_quota_isolation.py`: validation of circuit-breaker isolation (a blocked connector does not prevent other connectors or LLMs from running).
- **Layer 1b (TS Component Tests `Vitest`)**:
  - Rendering of the `FinopsRemoteMcpServicesTab` tab and verification of the reset callback.
- **Layer 2 (`testcontainers` Integration PostgreSQL 18 + Redis)**:
  - `test_story_6_4_connector_quotas_postgres18.py`: quota persistence, `CIRCUIT_OPEN` state transition, and SQL verification.
- **Security / Red-Team Layer**:
  - Rejection `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` on quota mutation or reset attempts by an observer profile.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Size | Concise Description |
| :--- | :--- | :--- | :--- |
| `infra/migrations/versions/20261116_0604_story_6_4_remote_connector_quotas_and_telemetry.py` | Creation | 100 L | Linear Alembic migration (`down_revision = "20261116_0602"`) creating `finops_connector_quotas` (`valuation_mode`, `circuit_state`, call/cost/token/unit counters) |
| `infra/scripts/maintenance/09_reset_db_first_boot.py` | Modification | 277 L | Addition of `"finops_connector_quotas"` at the head of `ORDERED_MUTABLE_TABLES_TO_CLEAR` |
| `packages/orcia-core/src/orcia_core/ports/finops_telemetry.py` | Modification | 147 L | Standardization of `CircuitBreakerState`, `RemoteUsageRawPayload`, `SanitizedRemoteUsage`, `RemoteUsageSanitizerPort`, `ConnectorQuotaGuardPort` (with `latency_ms`) |
| `packages/orcia-core/src/orcia_core/permissions/_error_catalog.py` & `errors.py` | Modification | 271 / 289 L | Addition of `ERR_CONNECTOR_CIRCUIT_OPEN` / `ConnectorCircuitOpenError` (`HTTP 503`) |
| `packages/orcia-core/src/orcia_core/permissions/_connector_breaker.py` & `connector_invoker.py` | Refactoring / Modification | 127 / 335 L | Circuit-breaker extraction & `invoke_async` integration with `ConnectorQuotaGuardPort` and `RemoteUsageSanitizerPort` (total isolation from internal LLMs and other connectors) |
| `packages/orcia-core/src/orcia_core/audit_finops/_remote_usage_parser.py` & `remote_usage_sanitizer.py` | Creation | 136 / 216 L | Extraction of `_meta.usage` / `usage` / `X-Orcia-Usage`, strict rejection of `< 0`/`NaN`/`Infinity`, `max_reported_cost_per_call_eur` capping (€5.00), `Decimal` USD pivot conversion |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_connector_quotas_helpers.py`, `sql_connector_circuit.py`, `sql_connector_quotas.py` & `connector_quota_service.py` | Creation | 182 / 202 / 253 / 244 L | PostgreSQL 18 SQL adapters + `SqlConnectorQuotaGuardService` (daily/monthly quotas, isolated `CIRCUIT_OPEN`, reset, Outbox `RemoteUsageAnomalyCapped` & `ConnectorCircuitTripped`, `audit_ledger`) |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_finops_dashboard.py`, `finops_accounting_service.py`, `finops_models.py` & `__init__.py` | Modification | 273 / 326 / 177 / 88 L | Aggregation of `external_units_breakdown` & `active_circuit_breakers_count` from PostgreSQL 18 + `ConnectorQuotaRecord` |
| `apps/api/src/orcia_api/schemas/finops_remote.py` & `schemas/finops.py` | Creation / Modification | 115 / 337 L | OpenAPI schemas for remote services, quota updates, and circuit resets |
| `apps/api/src/orcia_api/routers/finops_remote.py` & `routers/finops.py` | Creation / Modification | 230 / 302 L | Endpoints `GET /api/v1/finops/remote-services`, `PUT /api/v1/finops/connectors/{connector_key}/quota`, `POST /api/v1/finops/connectors/{connector_key}/reset-circuit` (under `enforce_scope_mutation_guard` -> `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`) |
| `apps/api/src/orcia_api/routers/mcp_and_test_bench.py`, `dependencies/*` & `packages/api-client/src/domains/finops.ts` | Modification | 236 / <= 260 (core 436) / 141 L | MCP/A2A wiring to `QuotaGuardDep`/`UsageSanitizerDep`, Composition Root & OpenAPI SDK regeneration `0-diff` |
| `packages/ui/src/primitives/finops/` (`FinopsRemoteMcpServicesTab.tsx`, `FinopsConnectorQuotaModal.tsx`, `FinopsDashboardTypes.ts`, `FinopsKpiStrip.tsx`, `FinopsGovernanceDashboardView.tsx`) & `packages/ui/src/index.ts` | Creation / Modification | 222 / 267 / 163 / 200 / 276 / 649 L | *External services and agents* tab, anti-LastPass quota modal, internal vs external KPI split & LLM tokens vs remote units (zero `#hex`) |
| `apps/web/src/i18n/locales/finops_remote_labels.ts`, `finops_labels.ts`, `contextualHelpCatalog.ts`, `features/finops/finopsMappers.ts`, `features/finops/index.tsx` | Creation / Modification | 119 / 273 / 487 / 117 / 253 L | Jargon-free FR/EN dictionaries, `finops-remote-services` help, `@orcia/api-client` wiring & `F5` survival |
| Tests L1a/L1b/L2/L5 (`tests/unit/fakes/fake_connector_quota_guard.py`, `test_story_6_4_*.py`, `story-6-4-finops-connector-quotas-and-circuit.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `e2e/12-finops-and-audit-provenance.spec.ts`) | Creation / Modification | 102 / 182-292 / 349 / 288 / 70 L | Full coverage across all 5 `AD-17` layers (including `hypothesis` & `testcontainers` PG18 + Redis + Playwright) |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**:
  - **95.15%** across the 6 Story 6.4 modules (`tests/unit/test_story_6_4_*.py`: `22 passed in 6.31s`, threshold >= 90%).
  - **93.54%** across the entire `packages/orcia-core/src/orcia_core/audit_finops` domain (`108 passed in 271.25s`, threshold >= 90%).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0 warning`, `919 files already formatted`.
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 398 source files`.
  - `.venv/bin/lint-imports`: `5 contracts kept, 0 broken` (`AD-19 Contract 1..5`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: `ok: true, total_findings: 0`.
  - `#hex` outside `tokens.css` & banned FR/EN jargon audit: `0` occurrences.
  - `pnpm site:sync && pnpm site:check`: `60/60` live capabilities reference at least one test, `Manifest (144 reports, 26 routes, 118 UI primitives) is in sync`.
  - `npx gitnexus analyze` + `gitnexus_detect_changes()`: `109 changed_symbols`, `678 affected_count`, `30 changed_files`; upstream `gitnexus_impact` on the 5 Story 6.4 SQL functions: `impactedCount >= 1` (zero orphaned SQL adapters).

### 3.3 Validation & Test Procedure Across the Entire Pyramid (`AD-17`)
- **Layer 1a (Python Unit & Property-Based Tests)**: `.venv/bin/pytest tests/unit/test_story_6_4_*.py` (`22 passed`) including `hypothesis` tests on negative/NaN/Infinity/overflow payloads, circuit-breaker isolation from internal LLMs and other connectors, and Alembic `20261116_0604` reversibility.
- **Layer 1b (TS `Vitest` Components & Frontend Audits)**: `pnpm turbo run lint typecheck test` (`9/9 tasks successful`, `@orcia/web`: `29 files / 128 tests passed`, including `story-6-4-finops-connector-quotas-and-circuit.test.tsx` with `F5` `unmount()`/`render()` survival, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `i18n-and-shell.test.tsx`).
- **Layer 2 (`testcontainers` Integration PostgreSQL 18 + Redis 7.4)**: `.venv/bin/pytest tests/integration/api/test_story_6_4_connector_quotas_postgres18.py` and full suite `tests/unit/test_story_6_*.py tests/contract/test_openapi_contract.py tests/security/* tests/integration/api/test_story_6_*.py` (`108 passed`).
- **Layer 3 (OpenAPI `0-diff` Contract & `Schemathesis`)**: `test_openapi_client_zero_diff_gate` and `test_schemathesis_openapi_contract_compliance` passed (`2 passed`).
- **Security / Red-Team Layer**: `test_api_security_baseline.py` (`27 passed`), `test_story_6_1_canary_leak_and_scope_guard.py` (`2 passed`), systematic `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection on `PUT /quota` and `POST /reset-circuit`.
- **Layer 5 (Playwright E2E Desktop & Mobile)**: `pnpm --filter @orcia/web exec playwright test e2e/11-screens-smoke-without-server-errors.spec.ts e2e/12-finops-and-audit-provenance.spec.ts` (`4 passed, 4 project-filtered skipped in 52.4s`) and `09_reset_db_first_boot.py --dry-run` (`cleared_tables=66`).
