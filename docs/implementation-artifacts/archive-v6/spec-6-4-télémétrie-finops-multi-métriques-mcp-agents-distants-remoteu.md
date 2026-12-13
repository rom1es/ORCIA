---
story_key: "6-4-télémétrie-finops-multi-métriques-mcp-agents-distants-remoteu" # <!-- markdown-english-ignore -->
status: "ready-for-dev"
epic: "epic-6"
title: "Story 6.4: Multi-Metric FinOps Telemetry for MCP Services & Remote Agents (_meta.usage / X-Orcia-Usage), RemoteUsageSanitizer, 🌐 External Services & Agents Tab & Isolated Per-Connector Circuit Breaker"
date: "2026-11-16"
authors:
  - "Winston (bmad-agent-architect 🏗️)"
  - "Sally (bmad-agent-ux-designer 🎨)"
capabilities:
  - "CAP-200"
---

# Implementation Specification — Story 6.4: Multi-Metric FinOps Telemetry for MCP Services & Remote Agents (`_meta.usage` / `X-Orcia-Usage`), `RemoteUsageSanitizer`, `🌐 External Services & Agents` Tab & Isolated Per-Connector Circuit Breaker (`AD-12`, Principle M.3)

- **Story Key**: `6-4-télémétrie-finops-multi-métriques-mcp-agents-distants-remoteu`
- **Epic**: Epic 6 — Executive Governance, Immutable Auditable Provenance, Consolidated FinOps & Human Reversibility
- **Linked Capability**: `CAP-200` (Multi-provider FinOps consolidation & third-party connector protection)
- **Architectural References**: `FR-26`, `AD-12`, `AD-17`, `AD-19`, `Principle M.3`, `NFR-SEC-4`

---

## 1. Intent & Boundaries

### 1.1 Problem & Approach
Opening up to MCP servers and remote agents (A2A) introduces a diversity of unharmonized billing models (third-party LLM tokens, direct monetary cost in EUR/USD, business units such as OCR pages, credits, or GPU seconds). Telemetry data coming from external services cannot be trusted by default (risk of errors, negative values, astronomical reported amounts, or looping failures). Moreover, exhausting one MCP connector's quota must never block the Workspace's internal LLMs.
This story implements:
1. The **`RemoteUsageSanitizer`** security validator (`packages/orcia-core/src/orcia_core/audit_finops/remote_usage_sanitizer.py`):
   - Handles the 3 metric formats: Remote Tokens, Direct Cost, Business Units.
   - Immediately rejects aberrant values ($< 0$, `NaN`, `Infinity`).
   - Enforces the per-call safety cap **`max_reported_cost_per_call_eur`** (configurable, default: `5.00 €`), capping any overrun and emitting the `RemoteUsageAnomalyCapped` event.
   - Converts amounts to pivot currency USD `NUMERIC(12, 6)` in the database and flags entries `reported_by_remote = True`, `cost_source = 'EXTERNAL_REPORTED'`.
2. The `finops_connector_quotas` table (Alembic migration `20261116_0604_story_6_4_remote_connector_quotas_and_telemetry.py`) managing caps, the 3 valuation modes (`NATIVE_TELEMETRY`, `FIXED_SCALE`, `VOLUMETRIC_ONLY`), and the unified circuit-breaker state (`Literal["CLOSED", "CIRCUIT_OPEN", "HALF_OPEN"]`).
3. Strict circuit-breaker isolation in `ConnectorInvoker` via `ConnectorQuotaGuardPort`: if a connector exceeds its cap or accumulates anomalies, only its own state switches to **`CIRCUIT_OPEN`**; internal LLM models and other connectors remain operational.
4. The `@orcia/ui` `FinopsRemoteMcpServicesTab.tsx` tab in `/finops` with an update to the KPI strip (`FinopsKpiStrip.tsx`) visually distinguishing `Verified Internal Cost` from `Reported External Cost (MCP)` and separating true tokens from business units and calls.

### 1.2 Boundaries & Constraints
- **Always (`Always`)**:
  - Use the unified nomenclature `Literal["CLOSED", "CIRCUIT_OPEN", "HALF_OPEN"]` for `CircuitBreakerState` in SQL (`CHECK circuit_state IN ('CLOSED', 'CIRCUIT_OPEN', 'HALF_OPEN')`), in the `finops_telemetry.py` port, in `ConnectorInvoker`, and in API schemas.
  - Reject without exception any negative value ($< 0$), `NaN`, or `Infinity` by raising `ValidationDomainError`.
  - Cap any reported amount exceeding `max_reported_cost_per_call_eur` and emit the `RemoteUsageAnomalyCapped` event to `domain_events_outbox`.
  - Guarantee absolute circuit-breaker isolation: tripping an external connector's circuit breaker must **never** block internal orchestration or configured LLM models.
  - Strictly separate LLM tokens from business units in header KPIs (zero summing of incompatible physical quantities).
  - Protect quota mutations and circuit-breaker resets (`POST /connectors/{id}/reset-circuit`) with `enforce_scope_mutation_guard` (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`).
  - Add `finops_connector_quotas` to `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `09_reset_db_first_boot.py`.
- **Never (`Never`)**:
  - Never blindly trust metadata reported by a remote server without passing through `RemoteUsageSanitizer`.
  - Never directly add LLM tokens and business units (e.g., OCR pages or API requests) in the same numeric counter.
  - Never introduce a circular dependency between `permissions` and `audit_finops` (inject via `ConnectorQuotaGuardPort`).

### 1.3 I/O & Edge-Case Matrix

| Call / Metric Type | Reported Input | Sanitizer Output | Quota & Circuit Breaker Impact |
| :--- | :--- | :--- | :--- |
| Standard MCP Tokens | `input: 1200`, `output: 300` | Extracted as-is, valued at rate card | Audit entry with `tokens` |
| Valid direct cost | `cost: 0.15`, `currency: 'EUR'` | Converted to pivot USD, verified $< 5.00\text{ €}$ | Accumulated in monthly consumption |
| Astronomical amount | `cost: 250.00`, `currency: 'EUR'` | Capped at `5.00 €`, `RemoteUsageAnomalyCapped` emitted | Anomaly counter incremented, circuit breaker monitored |
| Negative / fraudulent value | `cost: -10.00` or `cost: NaN` | Immediate rejection, validation exception | Call failed, anomaly traced |
| Missing metrics | `_meta.usage: None` | Connector fixed rate card applied | Flat-rate valuation per call |
| Monthly cap overrun | Monthly total $> 50.00\text{ €}$ | Call blocked | Connector transitions to `CIRCUIT_OPEN` |
| Other connector or internal LLM | Concurrent invocations | Calls allowed | Zero collateral blocking (Isolation) |
| Authorized manual reset | `POST /connectors/{id}/reset-circuit` | Transitions to `HALF_OPEN` / `CLOSED` | Connector re-armed |

---

## 2. Acceptance Criteria (Given / When / Then)

### Criterion 1: Alembic Migration & `finops_connector_quotas` Table
- **Given** Alembic migration `20261116_0604_story_6_4_remote_connector_quotas_and_telemetry.py` (down_revision = `"20261116_0602"`),
- **When** the migration is applied,
- **Then** the `finops_connector_quotas` table is created with CHECK constraint `circuit_state IN ('CLOSED', 'CIRCUIT_OPEN', 'HALF_OPEN')`, default cap `max_reported_cost_per_call_eur = 5.000000`, and the 3 valuation modes,
- **And** the table is added at the top of `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `09_reset_db_first_boot.py`.

### Criterion 2: Robust Validation & Capping `RemoteUsageSanitizer`
- **Given** a call to an MCP server or remote agent returning a `_meta.usage` payload or `X-Orcia-Usage` header,
- **When** `RemoteUsageSanitizer.sanitize(...)` inspects the reported metrics,
- **Then** it formally rejects any negative value ($< 0$), `NaN`, or `Infinity`,
- **And** if the reported cost exceeds `max_reported_cost_per_call_eur` (€5.00), it caps the amount at the maximum ceiling, sets `is_anomaly_capped = True`, and publishes the `RemoteUsageAnomalyCapped` event to `domain_events_outbox`,
- **And** it normalizes the amount to pivot USD `NUMERIC(12, 6)` and sets `cost_source = 'EXTERNAL_REPORTED'`.

### Criterion 3: Per-Connector Circuit Breaker Isolation (`CIRCUIT_OPEN`)
- **Given** an MCP connector whose consumption reaches its monthly or daily cap,
- **When** `ConnectorInvoker` queries the injected service implementing `ConnectorQuotaGuardPort`,
- **Then** that connector's circuit-breaker status switches to **`CIRCUIT_OPEN`** and external calls are suspended,
- **And** invocations to other connectors and all internal LLM models continue executing with zero disruption.

### Criterion 4: Circuit Breaker Reset & RBAC/ABAC Security
- **Given** a remote connector whose circuit breaker is open (`CIRCUIT_OPEN`),
- **When** an owner authorizes reactivation via `POST /api/v1/finops/connectors/{connector_key}/reset-circuit`,
- **Then** the status transitions to `HALF_OPEN` or `CLOSED`,
- **And** any attempt by a user in `READ_ONLY_OBSERVER` mode is rejected with `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`.

### Criterion 5: Decoupled Visualization in the `@orcia/ui` Interface
- **Given** the `/finops` screen (`apps/web/src/features/finops/`),
- **When** the user views the KPIs and the `🌐 External Services & Agents` tab,
- **Then** the consolidated cost counter visually distinguishes **`Verified Internal Cost`** and **`Reported External Cost (MCP)`**,
- **And** real LLM tokens are summed separately from business units and calls,
- **And** the table lists each service with its type, native consumptions, valuation mode, and circuit-breaker state with a reset button.

---

## 3. Code Map

```
ORCIA/
├── infra/
│   ├── migrations/versions/
│   │   └── 20261116_0604_story_6_4_remote_connector_quotas_and_telemetry.py [CREATE - Alembic Migration]
│   └── scripts/maintenance/
│       └── 09_reset_db_first_boot.py                                        [MODIFY - Add finops_connector_quotas]
├── packages/
│   ├── orcia-core/src/orcia_core/
│   │   ├── ports/
│   │   │   └── finops_telemetry.py                                          [MODIFY - CIRCUIT_OPEN & DTO integration]
│   │   ├── permissions/
│   │   │   └── connector_invoker.py                                         [MODIFY - Use CIRCUIT_OPEN & Port]
│   │   └── audit_finops/
│   │       ├── remote_usage_sanitizer.py                                    [CREATE - Validator & anti-anomaly filter]
│   │       ├── connector_quota_service.py                                   [CREATE - ConnectorQuotaGuardPort implementation]
│   │       └── _internal/
│   │           └── sql_connector_quotas.py                                  [CREATE - Quota management SQL queries]
│   └── ui/src/
│       ├── index.ts                                                         [MODIFY - MCP telemetry brick exports]
│       └── primitives/finops/
│           ├── FinopsRemoteMcpServicesTab.tsx                               [CREATE - External Services & Agents tab]
│           └── FinopsKpiStrip.tsx                                           [MODIFY - Verified vs reported distinction]
├── apps/
│   ├── api/src/orcia_api/
│   │   ├── dependencies/
│   │   │   └── orchestration_and_settings.py                                [MODIFY - Inject ConnectorQuotaGuardPort]
│   │   ├── schemas/
│   │   │   └── finops.py                                                    [MODIFY - Remote services schemas]
│   │   └── routers/
│   │       └── finops.py                                                    [MODIFY - /api/v1/finops/remote-services endpoints]
│   └── web/src/
│       └── features/finops/
│           └── index.tsx                                                    [MODIFY - Wire remote services tab]
└── tests/
    ├── unit/
    │   ├── test_story_6_4_remote_usage_sanitizer.py                         [CREATE - Hypothesis on NaN/negative/overflow values]
    │   └── test_story_6_4_connector_quota_isolation.py                      [CREATE - Circuit-breaker isolation verification]
    └── integration/
        └── test_story_6_4_connector_quotas_postgres18.py                    [CREATE - Testcontainers PG18 + Redis]
```

---

## 4. Ordered Tasks (Dependencies First)

### Task 1: Alembic Migration & `finops_connector_quotas` Table
- Create `infra/migrations/versions/20261116_0604_story_6_4_remote_connector_quotas_and_telemetry.py` with `down_revision = "20261116_0602"`.
- Define the `finops_connector_quotas` table with CHECK constraint `circuit_state IN ('CLOSED', 'CIRCUIT_OPEN', 'HALF_OPEN')`.
- Update `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `infra/scripts/maintenance/09_reset_db_first_boot.py`.

### Task 2: Alignment of `finops_telemetry.py` Port & `ConnectorInvoker`
- Verify that `CircuitBreakerState = Literal["CLOSED", "CIRCUIT_OPEN", "HALF_OPEN"]` is consistent across `orcia_core/ports/finops_telemetry.py` and `packages/orcia-core/src/orcia_core/permissions/connector_invoker.py`.
- Integrate the `ConnectorQuotaGuardPort` call into the `ConnectorInvoker` lifecycle.

### Task 3: `RemoteUsageSanitizer` Engine & Quota Service
- Develop `packages/orcia-core/src/orcia_core/audit_finops/remote_usage_sanitizer.py`.
- Implement parsing of the 3 formats (`tokens`, `cost`, `units`), rejection of aberrant values, and capping at `max_reported_cost_per_call_eur` with `RemoteUsageAnomalyCapped` emission.
- Develop `packages/orcia-core/src/orcia_core/audit_finops/connector_quota_service.py` and `_internal/sql_connector_quotas.py`.

### Task 4: FastAPI Router, RFC 9457 Schemas & OpenAPI SDK
- Extend `apps/api/src/orcia_api/schemas/finops.py` with external services DTOs.
- Add to `apps/api/src/orcia_api/routers/finops.py`:
  - `GET /api/v1/finops/remote-services`
  - `PUT /api/v1/finops/connectors/{connector_key}/quota` (under `enforce_scope_mutation_guard`)
  - `POST /api/v1/finops/connectors/{connector_key}/reset-circuit` (under `enforce_scope_mutation_guard`).
- Regenerate the OpenAPI client SDK via `scripts/export_openapi.py` (`0-diff`).

### Task 5: `@orcia/ui` Components & Remote Services Tab Wiring
- Develop `packages/ui/src/primitives/finops/FinopsRemoteMcpServicesTab.tsx`.
- Update `FinopsKpiStrip.tsx` to display `Verified Internal Cost` and `Reported External Cost (MCP)` subtotals.
- Mount the tab in `apps/web/src/features/finops/index.tsx` and register required props in `zero-dead-buttons-and-silent-catches-audit.test.tsx`.

### Task 6: `AD-17` Test Pyramid & Red-Team
- Layer 1a: Python unit tests with `hypothesis` stress-testing `RemoteUsageSanitizer` on negative values, `NaN`, infinities, corrupted strings, and exotic currencies.
- Layer 1b: Vitest component tests verifying the services table and reset action.
- Layer 2: `testcontainers` PostgreSQL 18 + Redis integration test simulating isolated opening of a remote connector's circuit breaker and non-regression of internal LLMs.
- Security / Red-Team Layer: Verification of `HTTP 403` rejection for any reset attempted by `READ_ONLY_OBSERVER`.
