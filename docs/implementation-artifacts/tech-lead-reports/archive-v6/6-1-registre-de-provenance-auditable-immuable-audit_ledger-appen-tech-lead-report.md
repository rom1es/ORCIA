# Story 6.1 — Immutable Auditable Provenance Ledger (Append-Only `audit_ledger`), Hot Connection Test Traceability (`ADMIN_CONNECTION_TEST`) & JSON/Markdown Compliance Export

> **File naming convention (Mandatory — created BEFORE any application code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/6-1-registre-de-provenance-auditable-immuable-audit_ledger-appen-tech-lead-report.md`

- **Date**: 2026-11-16
- **Story / Sprint Key**: `6-1-registre-de-provenance-auditable-immuable-audit_ledger-appen` (`Epic 6`)
- **Capability(ies)**: `CAP-065` (rebasing the data source of `/activity`), `CAP-200` (append-only ledger and FinOps provenance) — classification: `feature` (see `AGENTS.md` §5 and `capabilities.yaml`)
- **Author / Context**: Winston (`bmad-agent-architect` 🏗️) & Sally (`bmad-agent-ux-designer` 🎨). Creation of the immutable auditable provenance ledger `audit_ledger` in PostgreSQL 18, protected by a trigger forbidding any `UPDATE` or `DELETE` (`NFR-SEC-3`). Asynchronous Outbox ingestion (`orcia_core/audit_finops`), hot connection test traceability (`ADMIN_CONNECTION_TEST`), generation of legal compliance packages (`JSON`/`Markdown`), splitting of `ActivityLogExplorerView.tsx` (< 350 lines, preserving 100% of `data-testid` attributes), and durable wiring of `/activity` with reload survival (`F5`). Covers `FR-25`, `AD-12`, `AD-17`, `AD-19`, `AD-21`, `AD-23`, `NFR-SEC-3`, `NFR-SEC-4`, `Principle M.2`, and `CAP-ACT-3`.
- **Associated Commits**: `pending-implementation`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
The diagnosis conducted on 2026-11-08 (`CAP-ACT-3`) revealed that no Alembic migration creates the `audit_ledger` table, that the `packages/orcia-core/src/orcia_core/audit_finops/` package only contains `errors.py`, and that the `/activity` screen (`CAP-065`) currently reads from `platformSetupStore.auditEvents`, an in-memory structure derived from the docking snapshot (`bootstrap_accostage.py`).
However, regulatory requirements (AI Act, DORA, NIS 2) and internal governance (`Sophie UJ-6`, `Claire UJ-8`) mandate:
1. Absolute mathematical and technical immutability of the audit log: no deletion or update may be permitted, even by a super-administrator or via a SQL client.
2. Asynchronous ingestion via the Outbox bus (`domain_events_outbox`), decoupled from orchestration engine transactions, with guaranteed idempotency (`source_event_id UNIQUE`).
3. Exhaustive provenance traceability for every deliverable: invoked LLM model, prompt tier, SHA-256 digests of the workflow contract and `run_lock.json`, and SeaweedFS CAS references of injected chunks.
4. Isolation of administrator connectivity checks and hot tests under `actor_type: ADMIN_CONNECTION_TEST` (`run_id: None`), preventing any pollution of Workspace production budgets.
5. Ability to export a sealed certified compliance package in JSON or Markdown format attesting to the integrity of the chain of trust.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `OutboxEventBus` (`apps/worker/src/orcia_worker/outbox_relay.py`): upstream impact $d=1$. Must be extended to route events to the `AuditLedgerOutboxSubscriber` consumer.
  - `ActivityLogExplorerView` (`packages/ui/src/primitives/ActivityLogExplorerView.tsx`): 525 lines. Upstream impact on `apps/web/src/routes/activity.tsx`. Regression risk on audit `data-testid` attributes.
  - `mcp_and_test_bench.py` and `ai_models_hub.py`: entry points for the hot test bench. Must publish `AdminConnectionTested` to the Outbox without altering the existing response contract.
  - `enforce_scope_mutation_guard`: not directly impacted for reads on `/audit/ledger`, but required on export or replay actions.
- **Exploration & Observed Volumes**:
  - Day 0 reset (`pnpm db:reset`): `audit_ledger` is already declared in `PROTECTED_TABLES` (line 42 of `09_reset_db_first_boot.py`). It will start with 0 rows and the active trigger.
  - Outbox event types: the CHECK constraint on `domain_events_outbox.event_type` has 14 types. It will be linearly expanded to 19 types to accommodate the new audit and circuit-breaker events.
- **Refactoring & Emerging Technical Debt Mitigation Opportunities**:
  - **Splitting `events.py`**: `packages/orcia-core/src/orcia_core/kernel/events.py` is approaching 630 lines. Extract audit events into `packages/orcia-core/src/orcia_core/kernel/_finops_audit_events.py` (< 350 lines) and re-export in `events.py`.
  - **Splitting `ActivityLogExplorerView.tsx`**: extract `ActivityLogFiltersBar.tsx` (~160 lines) and `ActivityLogProvenanceExportBar.tsx` (~120 lines), reducing the main view to ~250 lines while strictly preserving 100% of existing `data-testid` attributes (`activity-log-table`, `activity-log-filter-*`, etc.).
  - **Anti-secrets sanitization (`DEC-SEC-01`, `NFR-SEC-4`)**: reuse `scrub_sensitive_dict` from `orcia_core.observability.logging` prior to any insertion into `metadata_jsonb`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Linear Alembic Migrations
- Creation of `infra/migrations/versions/20261116_0601_story_6_1_audit_ledger_append_only.py` (`down_revision = "20261115_2359"`):
  - `audit_ledger` table:
    - `id UUID PRIMARY KEY` (UUIDv7 via `uuid-utils`).
    - `source_event_id UUID UNIQUE NOT NULL` (Outbox idempotency).
    - `run_id UUID NULL REFERENCES workflow_runs(id) ON DELETE SET NULL` (nullable for administrator tests).
    - `root_run_id UUID NULL REFERENCES workflow_runs(id) ON DELETE SET NULL`.
    - `step_execution_id UUID NULL REFERENCES step_executions(id) ON DELETE SET NULL`.
    - `actor_type VARCHAR(64) NOT NULL` (`USER`, `SERVICE_PRINCIPAL`, `ADMIN_CONNECTION_TEST`, `AGENT_A2A`, `MCP_CLIENT`).
    - `actor_id VARCHAR(128) NOT NULL`, `actor_display_name VARCHAR(256) NULL`, `actor_email VARCHAR(256) NULL`.
    - `event_type VARCHAR(64) NOT NULL` (`StepCompleted`, `GateEvaluated`, `AdminConnectionTested`, `ArtifactProduced`, `RunTerminated`, `SettingsChanged`).
    - `summary TEXT NOT NULL`.
    - `model_id VARCHAR(128) NULL`, `inference_tier VARCHAR(32) NULL`, `effort VARCHAR(32) NULL`.
    - `input_tokens INTEGER NOT NULL DEFAULT 0`, `output_tokens INTEGER NOT NULL DEFAULT 0`.
    - `cost_usd NUMERIC(12, 6) NOT NULL DEFAULT 0.000000`.
    - `cost_source VARCHAR(32) NOT NULL DEFAULT 'INTERNAL_VERIFIED'`.
    - `native_metric_type VARCHAR(64) NULL`, `native_metric_value NUMERIC(16, 6) NULL`, `native_currency VARCHAR(8) NULL`.
    - `reported_by_remote BOOLEAN NOT NULL DEFAULT FALSE`.
    - `latency_ms INTEGER NOT NULL DEFAULT 0`.
    - `trace_id VARCHAR(64) NOT NULL`.
    - `run_lock_sha256 VARCHAR(64) NULL`, `pre_prompt_sha256 VARCHAR(64) NULL`, `workflow_contract_sha256 VARCHAR(64) NULL`.
    - `cas_references_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb`.
    - `metadata_jsonb JSONB NOT NULL DEFAULT '{}'::jsonb`.
    - `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
  - Indexes:
    - `idx_audit_ledger_run_id` on `run_id` (partial `WHERE run_id IS NOT NULL`).
    - `idx_audit_ledger_root_run_id` on `root_run_id` (partial `WHERE root_run_id IS NOT NULL`).
    - `idx_audit_ledger_actor` on `(actor_type, actor_id)`.
    - `idx_audit_ledger_created_at` on `created_at DESC`.
    - `idx_audit_ledger_trace_id` on `trace_id`.
  - PostgreSQL 18 immutability trigger:
    - Function `fn_prevent_audit_ledger_mutation()` raising the `ERR_AUDIT_LEDGER_IMMUTABLE` exception.
    - Trigger `prevent_audit_ledger_mutation` BEFORE UPDATE OR DELETE ON `audit_ledger`.
  - Expansion of the CHECK constraint on `domain_events_outbox.event_type` to include `'AdminConnectionTested'`, `'BudgetCircuitTripped'`, `'BudgetOverrideApproved'`, `'RemoteUsageAnomalyCapped'`, `'ConnectorCircuitTripped'`.

### 2.2 Hexagonal Domain Core, Orchestration & Workers
- **Pure Hexagonal Contracts (`packages/orcia-core/src/orcia_core/ports/finops_telemetry.py`)**:
  - Definition of `AuditLedgerSinkPort` (pure async protocol) and `FinopsCostLedgerEntry` (immutable DTO).
  - Compliance with `AD-19 Contract 2 & 3`: zero frameworks, zero circular dependencies.
- **`orcia_core/audit_finops/` domain**:
  - `models.py`: domain data structures for auditing and provenance.
  - `outbox_subscriber.py`: consumption of Outbox events with strict scrubbing (`DEC-SEC-01`) and idempotent insertion (`ON CONFLICT (source_event_id) DO NOTHING`).
  - `provenance_exporter.py`: construction of the chronological provenance tree attesting alignment with `run_lock_manifests.manifest_sha256` and contract digests, serialized to JSON and Markdown.
  - `_internal/sql_audit_ledger.py`: asynchronous SQL queries without application ORM (`sa.text`).
- **Dramatiq Worker (`apps/worker/src/orcia_worker/outbox_relay.py`)**:
  - Outbox relay integration to transactionally persist each eligible event into `audit_ledger`.
- **API Emission Points**:
  - Emission of `AdminConnectionTested` in `apps/api/src/orcia_api/routers/mcp_and_test_bench.py` and `ai_models_hub.py` (`actor_type: ADMIN_CONNECTION_TEST`, `run_id: None`).
  - Emission of `SettingsChanged` in `settings_and_studio.py`.

### 2.3 Backend API Layer, Security & Contracts
- **RFC 9457 Schemas (`apps/api/src/orcia_api/schemas/audit_finops.py`)**:
  - `AuditLedgerEntryResponse`, `AuditLedgerPageResponse`, `AuditProvenanceSummaryResponse`, `AuditExportResponse`.
- **FastAPI Router (`apps/api/src/orcia_api/routers/audit_ledger.py`)**:
  - `GET /api/v1/audit/ledger` (pagination, time filters, scope, actor type, and event type).
  - `GET /api/v1/audit/ledger/{run_id}/provenance` (run provenance summary).
  - `GET /api/v1/audit/ledger/{run_id}/export?format=json|md` (certified compliance package).
- **Composition Root (`apps/api/src/orcia_api/dependencies/`)**:
  - Dependency provider `get_audit_ledger_service` in `orchestration_and_settings.py` and injection into the router.
- **OpenAPI Client SDK (`packages/api-client/`)**:
  - Automatic regeneration via `.venv/bin/python scripts/export_openapi.py` (`0-diff`).

### 2.4 User Interface & Experience (`apps/web/` & `@orcia/ui`)
- **Refactoring & Splitting `@orcia/ui`**:
  - `packages/ui/src/primitives/ActivityLogExplorerView.tsx`: trimmed below the 300-line threshold.
  - `ActivityLogFiltersBar.tsx`: isolated component for date, scope, and event-type selectors.
  - `ActivityLogProvenanceExportBar.tsx`: drawer and actions for provenance inspection and JSON/Markdown download.
  - Strict preservation of 100% of existing `data-testid` attributes (`activity-log-table`, etc.).
- **Wiring `/activity` (`apps/web/src/routes/activity.tsx`)**:
  - Replacement of `platformSetupStore.auditEvents` with the asynchronous `@orcia/api-client` call (`GET /api/v1/audit/ledger`).
  - Page reload survival (`F5`) validated by Vitest test (`unmount()` + `render()`).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit Tests `tests/unit/`)**:
  - `test_story_6_1_audit_ledger_core.py`: validation of models, JSON/Markdown formatting, and provenance extraction.
  - `test_story_6_1_outbox_subscriber.py`: validation of idempotency and canary secret scrubbing (`DEC-SEC-01`).
- **Layer 1b (TS Component Tests `Vitest`)**:
  - Rendering test for `ActivityLogExplorerView` with real data, verification of `data-testid` attributes, and F5 survival test.
- **Layer 2 (Vertical Integration `HTTP ➔ PostgreSQL 18` `tests/integration/`)**:
  - `test_story_6_1_audit_ledger_postgres18.py` on real containers (`testcontainers-python` PostgreSQL 18 + SeaweedFS):
    - Outbox ingestion and verification via database `SELECT` query.
    - Attempted SQL `UPDATE` then `DELETE` execution on `audit_ledger` and validation of immediate `ERR_AUDIT_LEDGER_IMMUTABLE` exception.
    - Verification that no canary secret leaked into `metadata_jsonb`.
- **Layer 3 (OpenAPI Contracts & `lint-imports`)**:
  - Validation of OpenAPI 3.1 SDK `0-diff`.
  - Validation of `lint-imports` (5 contracts verified, 0 violations, strict isolation of `audit_finops`).
- **Security / Red-Team Layer**:
  - Verification of secret sealing and rejection of ledger tampering attempts.

---

## 3. Summary of Changes & Results (Post-Implementation)

> *Section reserved for implementation by the dev worker (`bmad-dev-worker` ⚡).*

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Concise Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/20261116_0601_story_6_1_audit_ledger_append_only.py` | Creation | Alembic migration for `audit_ledger`, immutability trigger, and expanded CHECK constraint |
| `packages/orcia-core/src/orcia_core/kernel/events.py` | Refactoring | Centralized exhaustive re-export (`__all__`) of split event families (< 60 lines) |
| `packages/orcia-core/src/orcia_core/kernel/_events_base.py` | Creation | Pure `DomainEvent` base definition (< 50 lines) |
| `packages/orcia-core/src/orcia_core/kernel/_orchestration_events.py` | Creation | Orchestration and step event sub-family (< 200 lines) |
| `packages/orcia-core/src/orcia_core/kernel/_governance_events.py` | Creation | Governance, packs, and IAM event sub-family (< 200 lines) |
| `packages/orcia-core/src/orcia_core/kernel/_datasource_rag_events.py` | Creation | Datasource and indexing event sub-family (< 230 lines) |
| `packages/orcia-core/src/orcia_core/kernel/_finops_audit_events.py` | Creation | FinOps telemetry and audit event sub-family (< 220 lines) |
| `packages/orcia-core/src/orcia_core/ports/finops_telemetry.py` | Creation | Pure FinOps and telemetry protocols with zero framework dependency (< 120 lines) |
| `packages/orcia-core/src/orcia_core/audit_finops/models.py` | Creation | `AuditLedgerEntry` domain model with validation and conversion (< 140 lines) |
| `packages/orcia-core/src/orcia_core/audit_finops/errors.py` | Creation | `AuditLedgerImmutableError`, `AuditRunNotFoundError` domain errors (< 50 lines) |
| `packages/orcia-core/src/orcia_core/audit_finops/outbox_subscriber.py` | Creation | Idempotent consumer with strict `DEC-SEC-01` filtering/scrubbing (< 170 lines) |
| `packages/orcia-core/src/orcia_core/audit_finops/provenance_exporter.py` | Creation | Sealed JSON and Markdown provenance exporter (< 220 lines) |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_audit_ledger.py` | Creation | SQL ingestion service and paginated explorer queries (< 210 lines) |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_audit_ledger_mappers.py` | Creation | PostgreSQL row parsing and serialization helpers (< 260 lines) |
| `packages/orcia-core/src/orcia_core/audit_finops/__init__.py` | Creation | Public exports of the `audit_finops` domain (< 30 lines) |
| `packages/ui/src/primitives/ActivityLogFiltersBar.tsx` | Creation | Extracted filters bar component (< 150 lines) |
| `packages/ui/src/primitives/ActivityLogProvenanceExportBar.tsx` | Creation | Provenance export and inspection component with typed i18n labels (< 130 lines) |
| `packages/ui/src/primitives/activityLogHelpers.ts` | Creation | Extracted event types and time/scope filters (< 160 lines) |
| `packages/ui/src/primitives/ActivityLogExplorerView.tsx` | Modification | Refactoring and integration of both bars, 100% `data-testid` preservation (< 335 lines) |
| `packages/ui/src/index.ts` | Modification | Re-export of activity filter components and types |
| `apps/worker/src/orcia_worker/outbox_relay.py` | Modification | Wiring of the Outbox subscriber to `audit_ledger` (`_on_audit_finops`) |
| `apps/api/src/orcia_api/schemas/audit_finops.py` | Creation | RFC 9457 Pydantic schemas for audit and provenance |
| `apps/api/src/orcia_api/schemas/__init__.py` | Modification | Export of `AuditLedgerEntrySchema`, `AuditProvenanceSummaryResponse`, `AuditExportResponse` |
| `apps/api/src/orcia_api/routers/audit_ledger.py` | Creation | FastAPI router `/api/v1/audit/ledger` (list, provenance, json/md export) |
| `apps/api/src/orcia_api/routers/mcp_and_test_bench.py` | Modification | Outbox emission of `AdminConnectionTested` during hot tests |
| `apps/api/src/orcia_api/routers/ai_models_hub.py` | Modification | Outbox emission of `AdminConnectionTested` during hot tests |
| `apps/api/src/orcia_api/routers/settings_and_studio.py` | Modification | Recording of `SettingsChanged` in `audit_ledger` |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` | Modification | Exposure of `get_audit_ledger_service` and `get_provenance_exporter_service` |
| `apps/api/src/orcia_api/dependencies/orchestration_and_settings.py` | Modification | Exposure of `get_audit_ledger_service` and `get_provenance_exporter_service` |
| `apps/api/src/orcia_api/dependencies/__init__.py` | Modification | Re-export of audit services |
| `apps/api/src/orcia_api/main.py` | Modification | Mounting of `audit_ledger_router` |
| `packages/api-client/src/generated/` | Regeneration | Regenerated OpenAPI 3.1 SDK (`0-diff` gate) |
| `apps/web/src/routes/activityApiBridge.ts` | Creation | Typed `@orcia/api-client` bridge for `/activity` |
| `apps/web/src/routes/activityFormatters.ts` | Creation | Timestamp formatting, event mappings, and scope filters (< 160 lines) |
| `apps/web/src/routes/ActivityProvenanceModal.tsx` | Creation | Modal for viewing the certified provenance package (< 80 lines) |
| `apps/web/src/i18n/locales/activity_labels.ts` | Creation | Strict FR and EN dictionaries for `/activity` (< 150 lines) |
| `apps/web/src/routes/activity.tsx` | Modification | Exclusive wiring to `GET /api/v1/audit/ledger` (zero local fallback), provenance modal, JSON/MD export, F5 survival (< 180 lines) |
| `tests/unit/test_story_6_1_audit_ledger_core.py` | Creation | Unit tests for models, reversible migration, and export |
| `tests/unit/test_story_6_1_outbox_subscriber.py` | Creation | Unit tests for `DEC-SEC-01` scrubbing, mapping, and outbox |
| `tests/unit/test_story_6_1_sql_audit_ledger.py` | Creation | Unit tests for `SqlAuditLedgerService` and filters |
| `tests/integration/api/test_story_6_1_audit_ledger_postgres18.py` | Creation | Real integration tests on `pgvector/pgvector:pg18` (immutability trigger, direct SELECT, exports) |
| `tests/security/test_story_6_1_canary_leak_and_scope_guard.py` | Creation | Security test verifying zero canary leaks |
| `apps/web/src/__tests__/story-6-1-activity-provenance-export-and-f5.test.tsx` | Creation | Vitest test for `/activity` screen, provenance inspection, export, and F5 survival |
| `docs/product/capabilities.yaml` | Modification | Update of `CAP-065` (`status: live`, attached tests) |

### 3.2 Quantitative Results, Metrics & Quality
- **Observed Test Coverage**:
  - `packages/orcia-core/src/orcia_core/audit_finops`: **93.93%** (33 tests passed across unit and security suites, well above the 90% minimum threshold).
- **File Size & Architectural Splitting**:
  - All files in scope are strictly **< 350 lines** (max 334 lines in `ActivityLogExplorerView.tsx`, 257 lines in `sql_audit_ledger_mappers.py`, 174 lines in `activity.tsx`, 59 lines in `events.py`).
- **Real PostgreSQL 18 Integration Tests Validation**:
  - `tests/integration/api/test_story_6_1_audit_ledger_postgres18.py`: **3 passed** in 18.41s (PostgreSQL trigger `ERR_AUDIT_LEDGER_IMMUTABLE` verified on UPDATE and DELETE, persistence and absence of secret leaks, certified JSON/MD export).
- **Frontend Vitest & Turborepo Suite Validation**:
  - `pnpm turbo run lint typecheck test`: **9/9 tasks successful** (3 cached, 37.1s).
  - `@orcia/web`: **26/26 test files passed, 118/118 tests passed**.
  - `@orcia/ui`: **25/25 test files passed, 107/107 tests passed**.
  - `@orcia/api-client`: **2/2 test files passed, 13/13 tests passed**.
  - `apps/web/src/__tests__/story-6-1-activity-provenance-export-and-f5.test.tsx`: **1 passed** (provenance inspection, download, F5 unmount/render survival).
  - `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`: **7 passed** (0 dead buttons, 0 silent catches).
  - `apps/web/src/__tests__/i18n-and-shell.test.tsx`: **26 passed** (zero jargon, 0 regressions, strict FR/EN parity).
  - `apps/web/src/__tests__/design-system-look-and-feel-isolation.test.tsx`: **4 passed** (0 missing CSS variables, strict token separation).
- **Static Quality & Architecture**:
  - `ruff check .` & `ruff format --check .`: **All checks passed, 879 files already formatted**.
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **Success: no issues found in 372 source files**.
  - `lint-imports`: **5 contracts kept, 0 broken**.
  - `test_openapi_contract.py`: **2 passed** (`0-diff` gate satisfied).
  - `pnpm site:sync && pnpm site:check`: **59/59 live capabilities verified, 0 findings**.

### 3.3 Validation & Test Procedure Across the Entire Pyramid (`AD-17`)
- **Layer 1a & 1b**: Audit models, deduplication and idempotency, `DEC-SEC-01` sensitive scrubbing, F5 survival proven by unmount/render.
- **Layer 2**: Automatic rejection of `UPDATE` and `DELETE` on containerized PostgreSQL 18 via the `prevent_audit_ledger_mutation()` trigger.
- **Layer 3**: OpenAPI 3.1 interface contract validated with zero divergence via `test_openapi_contract.py`.
- **Security / Red-Team Layer**: Total absence of canary token or secret key leaks in the audit ledger (`test_story_6_1_canary_leak_and_scope_guard.py` & `test_api_security_baseline.py`).
- **Layer 5**: Direction C `/activity` screen rehydrated, provenance export bar, download of sealed JSON/Markdown packages.
