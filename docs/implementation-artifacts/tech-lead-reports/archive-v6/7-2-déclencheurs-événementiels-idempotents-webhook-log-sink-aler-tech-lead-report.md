# Story 7.2 — Idempotent Event Triggers (`WEBHOOK`, `LOG_SINK_ALERT`, `CRON`, `OUTBOX_EVENT`, `MANUAL_AUTONOMOUS`), Deduplication & Anti-Loop Protection (*Self-Trigger Guard*)

- **Date**: 2026-11-17
- **Story / Sprint Key**: `7-2-déclencheurs-événementiels-idempotents-webhook-log-sink-aler` (`Epic 7`)
- **Capability(ies)**: `CAP-201` (updated in `docs/product/capabilities.yaml`) — classification: `feature`
- **Author / Context**: Implementation of the complete idempotent autonomous trigger foundation for Process Studio V2 and `trigger-dispatcher` (`FR-24`, `FR-26`, `FR-29`, `AD-12`, `AD-18`, `AD-19`, `AD-23`)
- **Associated Commits**: *Implementation in progress (uncommitted by worker)*

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem solved**: Until now, autonomous *Workflows* under `AutonomyContract` (Story 7.1) could only be launched manually via `POST /api/v1/workspaces/{ws}/workflows/{wf}/runs/autonomous`. What was missing was the event-driven and scheduled infrastructure (`WEBHOOK`, `LOG_SINK_ALERT`, `CRON`, `OUTBOX_EVENT`, `MANUAL_AUTONOMOUS`), triple idempotency (`Redis NX EX 86400` + `UNIQUE (trigger_id, trigger_idempotency_key)` + `DBOS SetWorkflowID`), webhook delivery deduplication, the anti-loop *Self-Trigger Guard*, circuit breaker (`CIRCUIT_OPEN`), the real `trigger-dispatcher` daemon, explicit help update opt-in (`WorkflowPublished` -> `generate-and-attach-help` disabled on Day 0), and the Studio V2 **"Triggers"** interface.
- **Expected behavior**:
  1. A trigger can only be `ACTIVE` or executed if attached to an active `AutonomyContract` (`422 ERR_AUTONOMY_CONTRACT_REQUIRED`).
  2. Constant-time HMAC-SHA256 webhook validation is factored into a single core module (`orcia_core.permissions.webhook_security`) shared between `datasource_webhooks.py` (Story 18.2) and `workflow_triggers.py` (Story 7.2).
  3. Each firing enforces the `AD-18` triple idempotency barrier, anti-loop detection (*Self-Trigger Guard* traced in `domain_events_outbox` + `audit_ledger`), and circuit breaking on exceeding `max_runs_per_hour`, `max_daily_cost_usd`, or `max_consecutive_failures` (default `3` on functional errors, never on transient `TransientConnectorError` retried by `ConnectorInvoker`).
  4. On Day 0 (`auto_help_on_publish DEFAULT FALSE`), publishing a workflow (`WorkflowPublished`) **never** triggers `generate-and-attach-help` without explicit opt-in.
  5. In Process Studio V2, the **"Triggers"** modal (`WorkflowTriggersModal.tsx`) manages these triggers without technical jargon, using Write-Only `<SecretField />` and full persistence across `F5`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `apps/api/src/orcia_api/routers/datasource_webhooks.py` (`_verify_hmac` L73–80, called by `ingest_datasource_webhook` L88–219, process `proc_1312_ingest_datasource_we`, direct impact `1`, risk `LOW`): the local helper `_verify_hmac` is an exact duplicate of Story 7.2's requirement; extracting it to `packages/orcia-core/src/orcia_core/permissions/webhook_security.py` removes duplication without altering the public signature of `/api/v1/webhooks/datasources/{datasource_id}`.
  - `apps/worker/src/orcia_worker/roles.py` (`main` L43–93): the `"trigger-dispatcher"` role is already declared in `CANONICAL_DEPLOYMENT_ROLES` (`packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py`), yet `main(..., --serve)` fell through to the generic `_serve_signal_loop` stub. It is wired to `serve_trigger_dispatcher_daemon(once=bool(args.once))` in `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py`.
  - `apps/worker/src/orcia_worker/outbox_relay.py` (`OutboxEventBus` L39–102, imported by `apps/worker/src/orcia_worker/__init__.py`, risk `LOW`): extended by adding a `triggers_outbox` subscriber listening to `WorkflowPublished` without altering existing subscribers (`audit_finops`, `ontology`, `notifications`, `sse`).
  - `apps/web/src/features/processes/studio/StudioWorkflowHeaderBar.tsx` (`StudioWorkflowHeaderBar` L25–185, called directly by `WorkflowFiveBlocksCanvas` L23–322, impact `1`, risk `LOW`): addition of trigger props and the `data-testid="studio-triggers-btn"` button next to `studio-autonomy-contract-btn`, mounting `<WorkflowTriggersModal />` in `WorkflowFiveBlocksCanvas.tsx`.
- **Exploration & Measured Constraints**:
  - Previous migration `head` = `20261117_0701` (`autonomy_contracts`, 22 `domain_events_outbox.event_type` `CHECK` values, `workflow_runs.status` `CHECK`).
  - `0010_story_3_1_workflow_runs_triggers_and_run_lock.py` created `workflow_triggers` with `trigger_type IN ('WEBHOOK', 'LOG_SINK_ALERT', 'CRON', 'MANUAL_AUTONOMOUS')` and `workflow_definitions(id)` FK. Migration `20261117_0702` must preserve 100% of existing values and add `workflow_id` (indexed) to link directly to Studio V2 IDs while preserving FK integrity.
  - `test_core_domain_isolation.py` strictly forbids keywords `jira`, `confluence`, `git_branch`, `wsjf`, `rovo`, `copilot`, `safe`, `prd` in `packages/orcia-core/src/orcia_core/orchestration/`.
  - `test_codebase_architectural_anti_patterns_audit.py` + Ruff `TID251` enforce: zero `httpx.Client`/`requests`/`ThreadPoolExecutor`/`asyncio.run` in API routers, zero silent `except Exception:` without `logger.*`.
- **Refactoring & File Size Opportunities**:
  - **DRY Refactoring `Story 18.2` + `Story 7.2`**: `verify_webhook_hmac_sha256` and `compute_webhook_hmac_sha256` in `packages/orcia-core/src/orcia_core/permissions/webhook_security.py` (`< 120` L), reused in `datasource_webhooks.py` and `workflow_triggers.py`.
  - **Write-Only Secret Refactoring**: reuse of `SecretInputSpec`, `SecretStatusView`, `compute_secret_masked_hint` (`secret_hint.py`) and `compute_secret_fingerprint`, `pack_encrypted_secret`, `unpack_encrypted_secret` (`enterprise_connectors_crypto.py`), as well as `SecretInputPayload` / `SecretStatusResponse` (`schemas/settings_and_studio.py`).
  - **Splitting `< 300–350` lines**: separating the log scanner / CRON parser into `_triggers_log_cron.py`, SQL into `_internal/sql_workflow_triggers.py`, the main dispatcher into `triggers_dispatcher.py`, the worker daemon into `trigger_dispatcher_daemon.py`, and the UI modal into `WorkflowTriggersModal.tsx` + `useWorkflowTriggers.ts` hook.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- `infra/migrations/versions/20261117_0702_story_7_2_triggers_outbox_and_optin_help.py` (`down_revision = "20261117_0701"`):
  - **`workflow_triggers` table**:
    - Dynamic replacement of the `CHECK` constraint on `trigger_type` with `ck_workflow_triggers_type CHECK (trigger_type IN ('WEBHOOK', 'LOG_SINK_ALERT', 'CRON', 'OUTBOX_EVENT', 'MANUAL_AUTONOMOUS'))`.
    - Addition of columns: `workflow_id VARCHAR(160) NOT NULL DEFAULT ''`, `contract_id UUID NULL REFERENCES autonomy_contracts(id) ON DELETE SET NULL`, `auto_help_on_publish BOOLEAN NOT NULL DEFAULT FALSE`, `consecutive_failures INTEGER NOT NULL DEFAULT 0 CHECK (consecutive_failures >= 0)`, `last_fired_at TIMESTAMPTZ NULL`, `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `webhook_secret_encrypted TEXT NULL`, `webhook_secret_fingerprint VARCHAR(80) NULL`, `webhook_secret_masked_hint VARCHAR(64) NULL`, `webhook_secret_updated_at TIMESTAMPTZ NULL`, `webhook_secret_updated_by VARCHAR(160) NULL`, `log_sink_service VARCHAR(128) NULL`, `log_sink_query_text VARCHAR(255) NULL`, `outbox_event_filter VARCHAR(128) NULL`.
    - Index `idx_workflow_triggers_workspace_wf` on `(workspace_id, workflow_id, status)`.
  - **`trigger_webhook_deliveries` table**:
    - `id UUID PRIMARY KEY`, `trigger_id UUID NOT NULL REFERENCES workflow_triggers(id) ON DELETE CASCADE`, `delivery_key VARCHAR(255) NOT NULL`, `received_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `CONSTRAINT uq_trigger_webhook_delivery UNIQUE (trigger_id, delivery_key)`.
  - **`domain_events_outbox` table**:
    - Expansion of `domain_events_outbox_event_type_check` preserving the 22 types from `20261117_0701` and adding `'TriggerFired'`, `'SelfTriggerBlocked'`, `'TriggerCircuitOpened'`, `'WorkflowPublished'`.
  - Full reversibility in `downgrade()`.
- Update of `infra/scripts/maintenance/09_reset_db_first_boot.py`: ordered insertion `"trigger_webhook_deliveries"` $\rightarrow$ `"workflow_triggers"` $\rightarrow$ `"autonomy_contracts"` in `ORDERED_MUTABLE_TABLES_TO_CLEAR`.

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/kernel/errors.py`: addition of `TransientConnectorError(TransientInfraError)` (`ERR_TRANSIENT_CONNECTOR_ERROR`).
- `packages/orcia-core/src/orcia_core/kernel/_governance_events.py` & `events.py`: addition of `TriggerFired`, `SelfTriggerBlocked`, `TriggerCircuitOpened`, `WorkflowPublished` events.
- `packages/orcia-core/src/orcia_core/permissions/webhook_security.py`: factored `verify_webhook_hmac_sha256` & `compute_webhook_hmac_sha256`.
- `packages/orcia-core/src/orcia_core/permissions/errors.py` & `_error_catalog.py`: errors `ERR_AUTONOMY_CONTRACT_REQUIRED` (`422`), `ERR_TRIGGER_CIRCUIT_OPEN` (`503`), `ERR_TRIGGER_NOT_FOUND` (`404`), `ERR_WEBHOOK_SIGNATURE_INVALID` (`401` existing), `ERR_TRIGGER_VALIDATION_FAILED` (`422`), `ERR_TRIGGER_DUPLICATE_KEY` (`409`).
- `packages/orcia-core/src/orcia_core/audit_finops/outbox_subscriber.py`: handling of `TriggerFired`, `SelfTriggerBlocked`, `TriggerCircuitOpened`, `WorkflowPublished`.
- `packages/orcia-core/src/orcia_core/orchestration/triggers_dispatcher.py`, `_triggers_log_cron.py`, `_internal/sql_workflow_triggers.py`:
  - `TriggerDispatcherService` with triple idempotency (`Redis SET lock:trigger:{trigger_id}:{idempotency_key} 1 NX EX 86400`, SQL `UNIQUE (trigger_id, trigger_idempotency_key)`, DBOS `SetWorkflowID(f"{trigger_id}:{idempotency_key}")`),
  - `evaluate_self_trigger_guard` (`x-orcia-origin-run-id`, `actor_account_id` / contract `service_principal_id`, `origin_service_principal`),
  - Circuit breaker on `max_runs_per_hour`, `max_daily_cost_usd`, and `max_consecutive_failures` (default `3`; `TransientConnectorError` retried via `ConnectorInvoker`, functional errors incrementing `consecutive_failures` without retry), emitting `TriggerCircuitOpened` + `< 500 ms` SSE broadcast on `channel:workspace:{ws_id}`,
  - `LogSinkAnomalyScanner` querying `LogSinkQueryPort` (`compute_error_fingerprint_sha256` + `cooldown_window_seconds` window),
  - Deterministic `CRON` evaluator,
  - `OptInWorkflowHelpSubscriber` triggering `HelpGenerationAndHotAttachmentService.generate_and_attach_help` on `WorkflowPublished` **only** if `auto_help_on_publish == True` + active contract.
- `apps/worker/src/orcia_worker/outbox_relay.py`, `trigger_dispatcher_daemon.py`, `roles.py`: `triggers_outbox` subscription on `OutboxEventBus` and activation of `--role trigger-dispatcher --serve [--once]`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/workflow_triggers.py` + registration in `scripts/export_openapi.py` (`SCHEMA_DOMAIN_MODULES`).
- `apps/api/src/orcia_api/routers/datasource_webhooks.py`: replacement of `_verify_hmac` with `verify_webhook_hmac_sha256`.
- `apps/api/src/orcia_api/routers/workflows.py`: emission of `WorkflowPublished` on `PUT /api/v1/workflows/v2/{workflow_id}` (`publish=True`), without launching help on Day 0 when opt-in is `FALSE`.
- `apps/api/src/orcia_api/routers/workflow_triggers.py`: CRUD `/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/triggers`, `/fire`, `/reset-circuit`, `/api/v1/webhooks/triggers/{trigger_id}` (HMAC + `trigger_webhook_deliveries` + Self-Trigger Guard), `/api/v1/triggers/alerts` (`AD-23.5` platform alert fallback protected by signature/secret).
- Wiring in `apps/api/src/orcia_api/main.py` and `apps/api/src/orcia_api/dependencies/` + `0-diff` OpenAPI 3.1 regeneration (`packages/api-client/` + `domains/workflowTriggers.ts`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/primitives/WorkflowTriggersModal.tsx` (`< 340` L) on `OrciaDialog`, Write-Only `<SecretField />`, checkbox *"Automatically update the help article on each publish"* **unchecked by default**, circuit-breaker status with *"Reactivate"*, *"Trigger now"*, `<ContextualInfoTriggerButton />`, `<OrciaIcon />`, `0` `#hex`, `0` banned jargon.
- `apps/web/src/i18n/locales/workflow_triggers_labels.ts` (`fr` / `en`), `useWorkflowTriggers.ts` hook, wiring in `StudioWorkflowHeaderBar.tsx` and `WorkflowFiveBlocksCanvas.tsx` with `F5` survival.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`tests/unit/test_story_7_2_triggers_and_self_trigger_guard.py`)**: factored HMAC, `Self-Trigger Guard`, circuit breaker after 3 functional failures (vs `TransientConnectorError` retry), `LogSinkAnomalyScanner` + cooldown, `CRON`, opt-in `OUTBOX_EVENT` (`FALSE` vs `TRUE`), `test_core_domain_isolation.py`.
- **Layer 1b (`apps/web/src/__tests__/story-7-2-studio-triggers-modal-and-f5.test.tsx`)**: trigger creation/editing, help opt-in unchecked by default, Write-Only webhook secret, `F5` survival (`unmount()` $\rightarrow$ `render()`), `zero-dead-buttons-and-silent-catches-audit.test.tsx` & `design-system-look-and-feel-isolation.test.tsx` audits.
- **Layer 2 (`tests/integration/api/test_story_7_2_triggers_concurrency_postgres18.py`)**: Alembic migration `20261117_0702` (`upgrade`/`downgrade`/`upgrade`), `asyncio.gather` concurrent burst on PostgreSQL 18 + Redis 7.4 proving `1` single `workflow_run`, `trigger_webhook_deliveries` deduplication, `Self-Trigger Guard` sealed in `audit_ledger`, and `09_reset_db_first_boot.py` test.
- **Layer 3 (Contracts & Architecture)**: `export_openapi.py --check` (`0-diff`), `lint-imports` (`5 contracts kept, 0 broken`), `mypy --strict`, `ruff check`.
- **Security Layer (`tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py`)**: `401` HMAC rejection, `403 ERR_OBSERVER_MODE_READ_ONLY` rejection, `0` plaintext webhook secrets in API responses, logs, and `audit_ledger`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Table of Created & Modified Files
| Layer | File | Action | Exact Role |
| :--- | :--- | :--- | :--- |
| **Alembic / DB** | `infra/migrations/versions/20261117_0702_story_7_2_triggers_outbox_and_optin_help.py` | Created | Expansion of `workflow_triggers` (`OUTBOX_EVENT`, `auto_help_on_publish DEFAULT FALSE`, Write-Only secrets, circuit breaker), `trigger_webhook_deliveries` table, and `domain_events_outbox` expansion (`TriggerFired`, `SelfTriggerBlocked`, `TriggerCircuitOpened`, `WorkflowPublished`) |
| **DB Maintenance** | `infra/scripts/maintenance/09_reset_db_first_boot.py` | Modified | Day 0 `TRUNCATE`/`DELETE` order: `trigger_webhook_deliveries` $\rightarrow$ `workflow_triggers` $\rightarrow$ `autonomy_contracts` |
| **Kernel** | `packages/orcia-core/src/orcia_core/kernel/errors.py`, `_governance_events.py`, `events.py` | Modified | `TransientConnectorError` + 4 domain events (`TriggerFired`, `SelfTriggerBlocked` with `run_id=None`, `TriggerCircuitOpened`, `WorkflowPublished`) |
| **Permissions (DRY)** | `packages/orcia-core/src/orcia_core/permissions/webhook_security.py`, `errors.py`, `_error_catalog.py`, `__init__.py` | Created / Modified | Factored `verify_webhook_hmac_sha256` & `compute_webhook_hmac_sha256` (Story 18.2 + 7.2) and trigger domain errors (`401`/`404`/`409`/`422`/`503`) |
| **Outbox Audit** | `packages/orcia-core/src/orcia_core/audit_finops/outbox_subscriber.py` | Modified | `audit_ledger` translation of the 4 trigger events (`TriggerFired`, `SelfTriggerBlocked`, `TriggerCircuitOpened`, `WorkflowPublished`) |
| **Orchestration** | `packages/orcia-core/src/orcia_core/orchestration/triggers_dispatcher.py`, `_triggers_crud_helpers.py`, `_triggers_log_cron.py`, `_triggers_runtime_ports.py`, `_triggers_schedulers.py`, `_internal/_sql_workflow_triggers_queries.py`, `_internal/sql_workflow_triggers.py`, `models.py`, `__init__.py` | Created / Modified | `TriggerDispatcherService`, triple idempotency (`Redis NX EX 86400` + `UNIQUE` PG18 + `DBOS SetWorkflowID`), `evaluate_self_trigger_guard`, `LogSinkAnomalyScanner`, `CRON` parser, `WorkflowPublished` opt-in (`auto_help_on_publish`), PG18 adapter & error taxonomy |
| **Workers** | `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py`, `outbox_relay.py`, `roles.py` | Created / Modified | Daemon `--role trigger-dispatcher --serve [--once]` and `triggers_outbox` subscriber on `OutboxEventBus` |
| **FastAPI API** | `apps/api/src/orcia_api/routers/workflow_triggers.py`, `schemas/workflow_triggers.py`, `routers/datasource_webhooks.py`, `routers/workflows.py`, `dependencies/orchestration_and_settings.py`, `dependencies/__init__.py`, `main.py`, `scripts/export_openapi.py` | Created / Modified | CRUD/fire/reset-circuit routes, HMAC webhook + `trigger_webhook_deliveries`, `/api/v1/triggers/alerts` fallback (`AD-23.5`), reuse of `verify_webhook_hmac_sha256` in `datasource_webhooks.py`, emission of `WorkflowPublished` on publish |
| **OpenAPI SDK** | `packages/api-client/openapi.json`, `src/generated/schema.ts`, `src/generated/workflow_triggers.ts`, `src/domains/workflowTriggers.ts`, `src/index.ts` | Created / Modified | `0-diff` OpenAPI 3.1 schema and typed `workflowTriggers` client |
| **UI Design System** | `packages/ui/src/primitives/WorkflowTriggersModal.tsx`, `packages/ui/src/index.ts` | Created / Modified | Direction C RGAA `OrciaDialog` modal, Write-Only `<SecretField />`, help opt-in unchecked by default, `0` `#hex` |
| **Web SPA & i18n** | `apps/web/src/features/processes/studio/useWorkflowTriggers.ts`, `StudioWorkflowHeaderBar.tsx`, `WorkflowFiveBlocksCanvas.tsx`, `apps/web/src/i18n/locales/workflow_triggers_labels.ts`, `types.ts`, `fr.ts`, `en.ts`, `apps/web/src/__tests__/vitest.setup.ts`, `zero-dead-buttons-and-silent-catches-audit.test.tsx` | Created / Modified | `studio-triggers-btn` button, REST persistence & `F5` survival, FR/EN dictionaries free of banned jargon, zero dead buttons guard |
| **Tests (5 Layers)** | `tests/unit/test_story_7_2_triggers_and_self_trigger_guard.py`, `tests/unit/test_story_7_2_triggers_coverage.py`, `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py`, `tests/integration/api/test_story_7_2_triggers_concurrency_postgres18.py`, `apps/web/src/__tests__/story-7-2-studio-triggers-modal-and-f5.test.tsx` | Created | Unit tests, Red-Team HMAC/`403`/secrets security tests, PG18 + Redis `testcontainers` concurrency + Alembic up/down/up + `09_reset_db_first_boot.py`, Vitest + `F5` survival |
| **Governance** | `docs/implementation-artifacts/sprint-status.yaml`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/tech-lead-reports/README.md`, manifest & static site (`pnpm site:sync`) | Modified | `7-2-...: done`, `CAP-201` enriched with `7.2` surfaces/tests, report indexed & manifest synchronized |

### 3.2 Metrics & Coverage (`>= 90%`)
- **Combined Coverage (`orcia_core.orchestration` + `orcia_core.permissions`)**: **90.28%** (`9084` statements, `2076` branches — `--cov-fail-under=90` threshold met).
  - `orcia_core/orchestration/_triggers_crud_helpers.py`: **100%**
  - `orcia_core/orchestration/_triggers_log_cron.py`: **99%**
  - `orcia_core/orchestration/_triggers_runtime_ports.py`: **99%**
  - `orcia_core/orchestration/_internal/_sql_workflow_triggers_queries.py`: **98%**
  - `orcia_core/orchestration/_internal/sql_workflow_triggers.py`: **98%**
  - `orcia_core/orchestration/triggers_dispatcher.py`: **95%**
  - `orcia_core/permissions/webhook_security.py`: **93%**
  - `orcia_core/orchestration/_triggers_schedulers.py`: **88%**

### 3.3 5-Layer Validation (`AD-17`) & Guardrails
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .` $\rightarrow$ **0 errors** (`983 files already formatted`).
  - `.venv/bin/lint-imports` $\rightarrow$ **`Contracts: 5 kept, 0 broken`** (`AD-19`, `AD-20`).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker` $\rightarrow$ **`Success: no issues found in 435 source files`**.
  - `.venv/bin/python scripts/export_openapi.py --check` $\rightarrow$ **`0-diff`** (`OpenAPI 3.1`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` $\rightarrow$ **`ok: true, 0 findings`**.
- **Python Tests (`unit`, `contract`, `conformance`, `security`, `integration`)**:
  - `.venv/bin/pytest tests/unit tests/contract tests/conformance tests/security --cov=orcia_core.orchestration --cov=orcia_core.permissions --cov-fail-under=90`: `659 passed` (`Total coverage: 90.28%`), with `1` Hypothesis `HealthCheck.too_slow` flake on `tests/unit/test_permission_broker.py` under load immediately re-run and verified (`4 passed` in `test_permission_broker.py`).
  - `.venv/bin/pytest tests/contract/test_openapi_contract.py` (`Schemathesis`) $\rightarrow$ **`2 passed`**.
  - `.venv/bin/pytest tests/integration/api/test_story_7_2_triggers_concurrency_postgres18.py` (`testcontainers` `pgvector/pgvector:pg18` + `redis:7.4.2-alpine`, Alembic `upgrade`/`downgrade`/`upgrade`, concurrent burst of `6` requests $\rightarrow$ `1` single `workflow_run`, Outbox Self-Trigger Guard, alert fallback, and `09_reset_db_first_boot.py`) $\rightarrow$ **`1 passed`**.
- **TypeScript / UI Tests (`Turborepo`)**:
  - `pnpm turbo run lint typecheck test --filter=@orcia/web --filter=@orcia/ui --filter=@orcia/api-client` $\rightarrow$ **`9 successful, 9 total`** (`@orcia/web: 31 files / 130 tests passed`, `@orcia/ui: 25 files / 106 tests passed`, `@orcia/api-client: 2 files / 13 tests passed`).
- **Capabilities Governance, Docs & GitNexus**:
  - `pnpm site:sync && pnpm site:check` $\rightarrow$ **`61/61 live capabilities reference at least one test`** (`62` capabilities, `150` Tech Lead reports).
  - `.venv/bin/python scripts/check_implementation_docs.py` & `npx gitnexus@latest analyze --index-only && npx gitnexus@latest detect-changes --scope all --repo .` executed at final verification.
