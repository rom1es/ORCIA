---
story_key: "6-1-registre-de-provenance-auditable-immuable-audit_ledger-appen"
status: "ready-for-dev"
epic: "epic-6"
title: "Story 6.1: Immutable Auditable Provenance Ledger (audit_ledger Append-Only), Hot-Test Traceability (ADMIN_CONNECTION_TEST) & JSON/Markdown Compliance Export"
date: "2026-11-16"
authors:
  - "Winston (bmad-agent-architect 🏗️)"
  - "Sally (bmad-agent-ux-designer 🎨)"
capabilities:
  - "CAP-065"
  - "CAP-200"
---

# Implementation Specification — Story 6.1: Immutable Auditable Provenance Ledger (`audit_ledger` Append-Only), Hot-Test Traceability (`ADMIN_CONNECTION_TEST`) & JSON/Markdown Compliance Export

- **Story Key**: `6-1-registre-de-provenance-auditable-immuable-audit_ledger-appen`
- **Epic**: Epic 6 — Executive Governance, Immutable Auditable Provenance, Consolidated FinOps & Human Reversibility
- **Linked Capabilities**: `CAP-065` (Durable rebasing of `/activity` source onto `audit_ledger`), `CAP-200` (FinOps traceability foundation)
- **Architectural References**: `FR-25`, `AD-12`, `AD-17`, `AD-19`, `AD-21`, `AD-23`, `NFR-SEC-3`, `NFR-SEC-4`, `Principle M.2`, `CAP-ACT-3`

---

## 1. Intent & Boundaries

### 1.1 Problem & Approach
The codebase audit conducted under `CAP-ACT-3` shows that the `audit_ledger` table does not exist in the database and that the `/activity` screen (`CAP-065`) relies on a volatile in-memory structure (`platformSetupStore.auditEvents`), without regulatory immutability guarantees or persistence across restarts.
This story creates the `audit_ledger` table in PostgreSQL 18, protected by an absolute immutability trigger `BEFORE UPDATE OR DELETE RAISE EXCEPTION` (`NFR-SEC-3`), and sets up an idempotent Outbox subscriber (`orcia_core/audit_finops`) consuming orchestration events (`StepCompleted`, `GateEvaluated`, `ArtifactProduced`, `RunTerminated`, `SettingsChanged`, `AdminConnectionTested`).
It handles traceability of administrator hot tests under `actor_type: ADMIN_CONNECTION_TEST` (`run_id: None`), exposes paginated and sealed export API routes (`JSON`/`Markdown`), splits `ActivityLogExplorerView.tsx` to stay under the `< 350`-line threshold while preserving 100% of existing `data-testid` attributes, and rebases the `apps/web/src/routes/activity.tsx` route onto the PostgreSQL API with reload (`F5`) survival.

### 1.2 Boundaries & Constraints
- **Always (`Always`)**:
  - Generate `audit_ledger.id` primary keys as `UUIDv7` via `uuid-utils`.
  - Protect the `audit_ledger` table with the PostgreSQL 18 trigger `prevent_audit_ledger_mutation` formally forbidding any `UPDATE` or `DELETE` (`NFR-SEC-3`).
  - Guarantee strict idempotency on Outbox ingestion via a uniqueness constraint on `source_event_id` (`ON CONFLICT (source_event_id) DO NOTHING`).
  - Protect `audit_ledger` against deletion in `infra/scripts/maintenance/09_reset_db_first_boot.py` (listed in `PROTECTED_TABLES`).
  - Isolate test bench trials under `actor_type = 'ADMIN_CONNECTION_TEST'` with `run_id = NULL` so they never pollute production Workspace budgets.
  - Filter and scrub any secret or canary (`DEC-SEC-01`, `NFR-SEC-4`) before writing to `metadata_jsonb`.
  - Preserve 100% of `data-testid="activity-log-*"` attributes when splitting `ActivityLogExplorerView.tsx`.
- **Never (`Never`)**:
  - Never execute an `UPDATE` or `DELETE` query on `audit_ledger`, nor disable the immutability trigger in production migrations.
  - Never import `orcia_core.orchestration`, `orcia_core.bootstrap`, or `orcia_core.gates` in `orcia_core.audit_finops` (`AD-19 Contract 2` violation).
  - Never log or persist plaintext access tokens or API keys in `summary` or `metadata_jsonb`.
  - Never use an SQLite mock or in-memory store to validate Layer 2 integration tests.

### 1.3 I/O & Edge-Case Matrix

| Context / Event | Input / Parameter | Expected Result | Error Code / Behavior |
| :--- | :--- | :--- | :--- |
| Standard Outbox ingestion | `StepCompleted` with `event_id` | Row inserted into `audit_ledger` with SHA-256 hashes and SeaweedFS CAS | SQL equivalent of `201 Created` |
| Duplicate Outbox event | `StepCompleted` with same `source_event_id` | No duplicate inserted, immediate acknowledgment | `ON CONFLICT DO NOTHING` (Idempotency) |
| Administrator test bench trial | `AdminConnectionTested` from `mcp_and_test_bench.py` | Row inserted with `actor_type: 'ADMIN_CONNECTION_TEST'`, `run_id: NULL` | Zero charge to Workspace budget |
| SQL tampering attempt | `UPDATE audit_ledger SET summary = 'hack'` | Immediate transaction failure | `ERR_AUDIT_LEDGER_IMMUTABLE` (PG18 Trigger) |
| SQL deletion attempt | `DELETE FROM audit_ledger WHERE id = '...'` | Immediate transaction failure | `ERR_AUDIT_LEDGER_IMMUTABLE` (PG18 Trigger) |
| Browser reload `F5` | Viewing `/activity` | Data rehydrated from `GET /api/v1/audit/ledger` | Survives reload without loss |
| Unknown compliance export | `GET /api/v1/audit/ledger/unknown-run-id/export` | RFC 9457 `404 Not Found` envelope | `ERR_AUDIT_RUN_NOT_FOUND` |

---

## 2. Acceptance Criteria (Given / When / Then)

### Criterion 1: Absolute Immutability & Relational Schema (`AD-12`, `NFR-SEC-3`)
- **Given** Alembic migration `20261116_0601_story_6_1_audit_ledger_append_only.py` applied on PostgreSQL 18 (following `20261115_2359`),
- **When** a SQL `UPDATE` or `DELETE` query is attempted on the `audit_ledger` table,
- **Then** the PostgreSQL trigger `prevent_audit_ledger_mutation` immediately raises an `ERR_AUDIT_LEDGER_IMMUTABLE` exception, rolling back the transaction without modifying the table.

### Criterion 2: Idempotent Asynchronous Outbox Ingestion (`AD-19`, `NFR-SEC-4`)
- **Given** events placed in `domain_events_outbox` (`StepCompleted`, `GateEvaluated`, `ArtifactProduced`, `RunTerminated`, `SettingsChanged`, `AdminConnectionTested`),
- **When** the `AuditLedgerOutboxSubscriber` processes the event stream,
- **Then** it inserts each entry into `audit_ledger` with a UTC ISO-8601 timestamp, the SHA-256 digests of the workflow contract, system pre-prompt, and `run_lock.json` state, as well as SeaweedFS CAS references,
- **And** on Outbox retry or replay, the `source_event_id` uniqueness constraint absorbs duplicates without error (`ON CONFLICT DO NOTHING`),
- **And** no secret or canary is persisted in plaintext in `metadata_jsonb` (`DEC-SEC-01`).

### Criterion 3: Isolated Traceability of Hot Tests (`ADMIN_CONNECTION_TEST`, Principle M.2)
- **Given** an administrator testing an AI model or MCP connector from the test bench (`/api/v1/settings/connectors/test-and-discover` or `/api/v1/ai-models-hub/test-endpoint`),
- **When** the test succeeds or fails,
- **Then** an `AdminConnectionTested` event is emitted to the Outbox,
- **And** the entry is recorded in `audit_ledger` with `actor_type: 'ADMIN_CONNECTION_TEST'`, `run_id: NULL`, and `actor_id: user.id`, without impacting production budgets.

### Criterion 4: Provenance Dossier & Sealed JSON/Markdown Export
- **Given** an authorized auditor viewing `/activity` or querying the API for a completed Run,
- **When** calling `GET /api/v1/audit/ledger/{run_id}/export?format=json` or `format=md`,
- **Then** the system returns the complete provenance dossier attesting alignment with `run_lock_manifests.manifest_sha256` and certifying that no resource absent from the lock was executed.

### Criterion 5: `/activity` Rebasing, UI Splitting & `F5` Survival
- **Given** the `/activity` screen (`apps/web/src/routes/activity.tsx`),
- **When** the user navigates to the page or refreshes it (`F5`),
- **Then** events are loaded via `@orcia/api-client` (`GET /api/v1/audit/ledger`),
- **And** the `ActivityLogExplorerView` component retains 100% of its existing `data-testid` attributes after extracting `ActivityLogFiltersBar.tsx` and `ActivityLogProvenanceExportBar.tsx` (< 350 lines per file).

---

## 3. Code Map

```
ORCIA/
├── infra/
│   ├── migrations/versions/
│   │   └── 20261116_0601_story_6_1_audit_ledger_append_only.py  [CREATE - Alembic Migration]
│   └── scripts/maintenance/
│       └── 09_reset_db_first_boot.py                            [VERIFY - audit_ledger in PROTECTED_TABLES]
├── packages/
│   ├── orcia-core/src/orcia_core/
│   │   ├── kernel/
│   │   │   ├── _finops_audit_events.py                          [CREATE - Extracted audit events < 350 lines]
│   │   │   └── events.py                                        [MODIFY - Re-export finops audit events]
│   │   ├── ports/
│   │   │   └── finops_telemetry.py                              [CREATE - Pure hexagonal protocols and DTOs]
│   │   └── audit_finops/
│   │       ├── __init__.py                                      [MODIFY - Public domain facade]
│   │       ├── models.py                                        [CREATE - Audit ledger DTOs & Entities]
│   │       ├── outbox_subscriber.py                             [CREATE - Idempotent Outbox consumer]
│   │       ├── provenance_exporter.py                           [CREATE - Sealed JSON/MD generator]
│   │       └── _internal/
│   │           └── sql_audit_ledger.py                          [CREATE - Pure async SQL queries]
│   └── ui/src/
│       ├── index.ts                                             [MODIFY - Audit brick exports]
│       └── primitives/
│           ├── ActivityLogExplorerView.tsx                      [REFACTOR - Slimmed view < 300 lines]
│           ├── ActivityLogFiltersBar.tsx                        [CREATE - Extracted filter bar]
│           └── ActivityLogProvenanceExportBar.tsx               [CREATE - Export & provenance bar]
├── apps/
│   ├── worker/src/orcia_worker/
│   │   └── outbox_relay.py                                      [MODIFY - audit_ledger ingestion]
│   ├── api/src/orcia_api/
│   │   ├── dependencies/
│   │   │   ├── __init__.py                                      [MODIFY - Export get_audit_ledger_service]
│   │   │   └── orchestration_and_settings.py                    [MODIFY - get_audit_ledger_service provider]
│   │   ├── schemas/
│   │   │   └── audit_finops.py                                  [CREATE - RFC 9457 Pydantic schemas]
│   │   └── routers/
│   │       ├── audit_ledger.py                                  [CREATE - GET /api/v1/audit/ledger router]
│   │       ├── mcp_and_test_bench.py                            [MODIFY - Emit AdminConnectionTested]
│   │       ├── ai_models_hub.py                                 [MODIFY - Emit AdminConnectionTested]
│   │       └── settings_and_studio.py                           [MODIFY - Emit SettingsChanged]
│   └── web/src/
│       └── routes/
│           └── activity.tsx                                     [MODIFY - Wire GET /api/v1/audit/ledger]
└── tests/
    ├── unit/
    │   ├── test_story_6_1_audit_ledger_core.py                  [CREATE - Core & exporter unit tests]
    │   └── test_story_6_1_outbox_subscriber.py                  [CREATE - Scrubbing & idempotency tests]
    └── integration/
        └── test_story_6_1_audit_ledger_postgres18.py            [CREATE - Testcontainers PG18 + SeaweedFS]
```

---

## 4. Ordered Tasks (Dependencies First)

### Task 1: Alembic Migration & PostgreSQL 18 Protection
- Create `infra/migrations/versions/20261116_0601_story_6_1_audit_ledger_append_only.py` with `down_revision = "20261115_2359"`.
- Define the `audit_ledger` table with all columns (UUIDv7, `NUMERIC(12, 6)`), CHECK constraints, partial indexes, and the `prevent_audit_ledger_mutation` function/trigger.
- Update `ck_domain_events_outbox_event_type` to include the 5 new outbox event types (`AdminConnectionTested`, etc.).
- Verify the presence of `audit_ledger` in `PROTECTED_TABLES` of `infra/scripts/maintenance/09_reset_db_first_boot.py`.

### Task 2: Hexagonal Ports, Kernel Splitting & Outbox Events
- Create `packages/orcia-core/src/orcia_core/ports/finops_telemetry.py` (pure `AuditLedgerSinkPort` protocols, `FinopsCostLedgerEntry` DTOs).
- Create `packages/orcia-core/src/orcia_core/kernel/_finops_audit_events.py` (< 350 lines) to isolate audit events and re-export them in `kernel/events.py`.

### Task 3: `orcia_core/audit_finops` Business Domain & Async SQL Queries
- Define models in `packages/orcia-core/src/orcia_core/audit_finops/models.py`.
- Develop `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_audit_ledger.py` with `sa.text` queries for idempotent insertion and paginated selection.
- Develop `outbox_subscriber.py` with an anti-secret allowlist (`DEC-SEC-01`, `scrub_sensitive_dict`) guaranteeing zero canaries in the database.
- Develop `provenance_exporter.py` to generate sealed JSON and Markdown dossiers with `run_lock.json` hash verification.

### Task 4: Worker Integration & API Emission Points
- Wire ingestion in `apps/worker/src/orcia_worker/outbox_relay.py`.
- Emit `AdminConnectionTested` during hot tests in `mcp_and_test_bench.py` and `ai_models_hub.py` (`actor_type: ADMIN_CONNECTION_TEST`, `run_id: None`).
- Emit `SettingsChanged` on settings modifications in `settings_and_studio.py`.

### Task 5: FastAPI Router, RFC 9457 Schemas & OpenAPI SDK
- Define Pydantic schemas in `apps/api/src/orcia_api/schemas/audit_finops.py`.
- Create `apps/api/src/orcia_api/routers/audit_ledger.py` exposing `GET /api/v1/audit/ledger`, `GET /api/v1/audit/ledger/{run_id}/provenance`, and `GET /api/v1/audit/ledger/{run_id}/export`.
- Inject the service in `apps/api/src/orcia_api/dependencies/orchestration_and_settings.py` and mount the router in `main.py`.
- Run `.venv/bin/python scripts/export_openapi.py` and verify `0-diff` on the `@orcia/api-client` SDK.

### Task 6: `@orcia/ui` Splitting, `/activity` Wiring & `F5` Survival
- Extract `ActivityLogFiltersBar.tsx` and `ActivityLogProvenanceExportBar.tsx` from `ActivityLogExplorerView.tsx` while keeping 100% of existing `data-testid` attributes.
- Wire `apps/web/src/routes/activity.tsx` to `@orcia/api-client` (`GET /api/v1/audit/ledger`).
- Integrate the provenance inspection drawer and JSON/Markdown export download.
- Add a Vitest test demonstrating page reload survival (`unmount()` + `render()`).

### Task 7: `AD-17` Test Pyramid & Anti-Regression Checks
- Layer 1a: Python unit tests (`pytest tests/unit/test_story_6_1_*.py`) with $\ge 90\%$ coverage.
- Layer 1b: Vitest component tests (`pnpm --filter @orcia/ui test`, `pnpm --filter web test`).
- Layer 2: `testcontainers` PostgreSQL 18 + SeaweedFS integration tests (`tests/integration/test_story_6_1_audit_ledger_postgres18.py`) verifying real insertion, error triggering on `UPDATE`/`DELETE` attempts, and absence of canary secrets.
- Layer 3: `lint-imports` verification (5 validated contracts, 0 violations) and `lint_spine.py`.
