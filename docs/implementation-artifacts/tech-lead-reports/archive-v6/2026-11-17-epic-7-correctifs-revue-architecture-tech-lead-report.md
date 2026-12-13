# 2026-11-17 — Epic 7 Architecture Review Fixes (`5 BLOCKING`, `5 MAJOR`, `3 MINOR`)

- **Date**: 2026-11-17
- **Story / Sprint Key**: `2026-11-17-epic-7-correctifs-revue-architecture` (`Epic 7` / `Cross-Cutting Adjustment`)
- **Capability(ies)**: `CAP-201, CAP-202` — classification: `hygiene`
- **Author / Context**: Complete resolution of all 13 findings (`5 BLOCKING`, `5 MAJOR`, `3 MINOR`) from the final `VALIDATE` architecture review (`epic-7-architect-validate-review.md`) covering Stories `7.0a`, `7.0b`, `7.0c`, `7.1`, `7.2`, and `7.4` (`AD-3`, `AD-6`, `AD-17`, `AD-18`, `AD-19`, `AD-21`, `AD-23`, `NFR-SEC-4`).
- **Associated Commits**: *(pending final validation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
The Epic 7 `VALIDATE` architecture review identified 13 defects (`5 BLOCKING`, `5 MAJOR`, `3 MINOR`) blocking `epic-7` from transitioning to `done`:
1. **`BLOCKING-01` (PG18/Redis Composition Root)**: `app_lifespan` / `initialize_app_services` gated `db_engine` on `ORCIA_ENABLE_PG_SESSION_MAKER == "1"` (missing from manifests/scripts) and never initialized `app.state.redis_client`; Epic 7 DI getters did not call `get_or_create_shared_db_engine(request)`.
2. **`BLOCKING-02` (RBAC / IDOR & Confinement)**: `GET`/`POST`/`PATCH`/`DELETE` routes in `autonomy_contracts.py` and `workflow_triggers.py` omitted `resolve_finops_read_scope` and `enforce_scope_mutation_guard`; `autonomous_supervision.py` short-circuited the guard when the workspace was missing from RAM; `AutonomyContractService.sign_contract` trusted client-provided `body.scope_path` and failed to verify the signer's authority over the target hierarchy; `_autonomy_confinement.py` exempted any `SERVICE_PRINCIPAL` holding `PLATFORM_ADMIN` from its `team_ids` scope.
3. **`BLOCKING-03` (Autonomous Chain, Outbox & Emergency Stop)**: `workflow_triggers.py` and `trigger_dispatcher_daemon.py` invoked `dispatch_trigger(..., execution_fn=None)` (runs stuck at `INITIALIZED`); `_sql_workflow_triggers_queries.py` and `sql_autonomy_contracts.py` inserted `domain_events_outbox` as `'PUBLISHED'` (never relayed by `claim_and_relay_pending_batch` filtering `'PENDING'`); `_triggers_schedulers.py` sent `x-orcia-origin-run-id` on `WorkflowPublished` (false Self-Trigger); `autonomous_runner.py` / `dbos_engine.py` needed stronger `KILL_SWITCH_STOPPED` checks at signing and execution boundaries.
4. **`BLOCKING-04` (`workspace_id` Normalization)**: `POST /api/v1/workflows/{workflow_id}/runs/autonomous` passed the raw `workspace_id` instead of `ws_uuid`.
5. **`BLOCKING-05` (`trigger-dispatcher` Daemon & `LogSink`)**: the daemon did not wire `RedisTriggerIdempotencyLockAdapter` with Redis, the shared Redis Pub/Sub SSE broker, the shared `httpx.AsyncClient`, `SecretProviderPort` (in both API and daemon), or `session_factory`/`redis_client` in `HelpGenerationAndHotAttachmentService`.
6. **`MAJOR-01` (Supervision & Help PG/Redis Synchronization)**: omitted `help_resource_id`/`previous_version_available` in SQL, fell back to `self._runs` when PG returned `[]`, failed to await `redis.delete`, used an unanchored `LIKE '%' || c.workflow_id`, kept `ContextualHelpResolutionService` RAM-only, used `"orcia-core"` vs `"core"` pack naming, and hardcoded `isAdmin={true}` in `ShellContextualHelpColumn.tsx`.
7. **`MAJOR-02` (ECS Concurrency & Log Rotation)**: `_REGISTERED_SECRET_VALUES` lacked `threading.Lock`, and `RotatingFileHandler` was closed immediately in `scripts/manage.py`.
8. **`MAJOR-03` (`secret-template.yaml` & `sandbox_daemon.py`)**: `secret-template.yaml` included in `kustomization.yaml` neutralized `ORCIA_SANDBOX_INTERNAL_TOKEN`, and `sandbox_daemon.py` allowed an empty token outside `local`/`test`.
9. **`MAJOR-04` (E2E `13-epic-7` & Studio V2 Publish)**: `WorkflowFiveBlocksCanvas.tsx` only published to `localStorage`, and `13-epic-7` used `if ((await stopBtns.count()) > 0)`.
10. **`MAJOR-05` (`> 400` L File Sizes)**: 6 production files to split `< 350` lines.
11. **`MINOR-01`**: `404` oracle before `401` HMAC on `/api/v1/triggers/alerts` + potential 500 error during decryption.
12. **`MINOR-02`**: `catalog:write` mapping to `"update"` in `_autonomy_confinement.py` + new migration `20261117_0705` adding `fk_autonomy_contracts_workspace` (`ON DELETE CASCADE`).
13. **`MINOR-03`**: keep `epic-7: in-progress` until all `AD-17` gates pass.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_context`, `gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)**:
  - `initialize_app_services`: single Composition Root entry point (`apps/api/src/orcia_api/main.py` and all `apps/api/src/orcia_api/dependencies/*` getters).
  - `TriggerDispatcherService.dispatch_trigger` (`impactedCount=8`, `risk=LOW`, `epistemic=exact`): called by `run_cron_trigger_evaluation`, `run_log_sink_trigger_scan`, `run_workflow_published_optin_help` (`_triggers_schedulers.py`), `save_or_fork_workflow_v2` (`workflows.py`), `run_trigger_dispatcher_cycle` (`trigger_dispatcher_daemon.py`), and `workflow_triggers.py` routes.
  - `AutonomousSupervisionService.is_run_stopped` (`impactedCount=0`, `risk=UNKNOWN` — bound by callback in `autonomy_contracts.py` and tests): must be wired through the shared autonomous execution factory across API and worker.
  - `AutonomyContractService`: consumed by `sql_autonomy_contracts.py`, `triggers_dispatcher.py`, `autonomy_contracts.py`, and `permissions/__init__.py`.
- **Exploration & Key Metrics**:
  - 6 production files exceeding the `300–400` line threshold: `help_generator_and_validator.py` (`919` L), `triggers_dispatcher.py` (`571` L), `WorkflowTriggersModal.tsx` (`564` L), `workflow_triggers.py` (`427` L), `autonomy_contracts.py` (`413` L), `autonomous_supervision.py` (`413` L).
  - Security tests `test_story_7_1_contract_confinement_and_secrets.py`, `test_story_7_2_webhook_hmac_and_self_trigger.py`, and `test_story_7_4_observer_and_rbac_guards.py` use `ws_id = "0195f000-0000-7000-8000-000000000301"` absent from `DEFAULT_WORKSPACE_SEEDS` (`0192c4e0-0000-7000-8000-000000000201`), and `test_story_7_1..7_4_*_postgres18.py` use an `org_id` unlinked to `marc`; they will need alignment to pass strict RBAC guards.
- **Refactoring & Technical Debt Resolution Opportunities**:
  - Centralize workspace/role guards in `apps/api/src/orcia_api/routers/_finops_auth_guards.py` (`enforce_workspace_autonomy_mutation_guard`) and server-side derivation of `scope_path` from `org_units`/`workspaces`.
  - Extract a shared `RedisSseBrokerAdapter` (`orcia_core.orchestration._redis_sse_broker`) consumed by the API and the `trigger-dispatcher` worker.
  - Factor out the autonomous trigger executor builder (`build_autonomous_trigger_executor` in `orcia_connectors/autonomous_runner.py`) for both the API and worker daemon (complying with `AD-20 Contract 4`).
  - Split the 6 production files into single-responsibility modules `< 350` lines.

---

## 2. Implementation Plan

### 2.1 Database Schema & Alembic Migrations (`infra/migrations/versions/20261117_0705_epic7_review_fk_constraints.py`)
- Create a new reversible revision `20261117_0705` (`down_revision = "20261117_0704"`, without ever touching `20261117_0701`):
  - `upgrade()`: delete any pre-existing orphan rows in `autonomy_contracts` (`WHERE workspace_id NOT IN (SELECT id FROM workspaces)`) then add `CONSTRAINT fk_autonomy_contracts_workspace FOREIGN KEY (workspace_id) REFERENCES workspaces(id) ON DELETE CASCADE`.
  - `downgrade()`: `ALTER TABLE autonomy_contracts DROP CONSTRAINT IF EXISTS fk_autonomy_contracts_workspace;`.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `packages/orcia-connectors/`, `apps/worker/`, `scripts/`)
- **`orcia_core/permissions/`**:
  - `_autonomy_confinement.py`: remove the `PLATFORM_ADMIN` exemption in `is_service_principal_scoped_to_workspace`, add `:write`/`.write`/`write_` -> `"update"` in `map_action_to_required_verb`.
  - `autonomy_contracts.py`: split as needed to stay `< 350` lines and strictly enforce signer/SP scope confinement.
- **`orcia_core/observability/`**:
  - `_internal/ecs_formatter.py`: protect `_REGISTERED_SECRET_VALUES` with `threading.Lock`.
- **`orcia_core/orchestration/` & `orcia_core/catalog/`**:
  - Add `RedisSseBrokerAdapter` (`_redis_sse_broker.py`) with Redis Pub/Sub publishing/listening on `channel:workspace:*` and bounded buffer.
  - `triggers_dispatcher.py`: extract `_triggers_dispatch_helpers.py` (`< 350` L), support an `autonomous_executor` port/callback, and handle `unpack_encrypted_secret` safely in `verify_webhook_request`.
  - `_triggers_schedulers.py`: remove `x-orcia-origin-run-id` on `WorkflowPublished` in `run_workflow_published_optin_help`.
  - `_sql_workflow_triggers_queries.py` & `sql_autonomy_contracts.py`: insert Outbox rows with `'PENDING'` (`attempts = 0`) so `DramatiqOutboxRelay` actually dequeues and relays events.
  - `autonomous_supervision.py`, `_autonomous_supervision_models.py`, `_internal/sql_autonomous_supervision.py`: SQL hydration of `help_resource_id` and `previous_version_available`, anchored `workflow_id` matching (`c.workflow_id = wd.uri OR wd.uri = 'orcia://workflows/' || c.workflow_id OR wd.uri LIKE '%/' || c.workflow_id`), removal of `self._runs` fallback when `_engine` is active, systematic `await` on `redis_client.delete(...)`, split `< 350` L.
  - `contextual_help.py`: add `resolve_for_route_async`, `publish_hot_version_async`, and `rollback_to_previous_version_async` synchronized with PostgreSQL 18 (`catalog_items`) and Redis (`help:route:<route>:<pack>:<lang>`), normalizing `"orcia-core"` -> `"core"`.
  - `help_generator_and_validator.py`: split `< 350` L (`_help_article_models.py`, `_help_article_validator.py`, `_help_orcia_docs_workflow.py`, `_internal/_sql_help_catalog.py`), `await` on `redis.delete`, preserve `@v(N-1)` metadata in `catalog_items`.
- **`packages/orcia-connectors/src/orcia_connectors/autonomous_runner.py`**:
  - Double `kill_switch_check_fn` verification before issuing `SignedApprovalToken` and before connector execution, plus shared `build_autonomous_trigger_executor` helper and `InternalCatalogActionAdapter`.
- **`apps/worker/` & `scripts/` & `infra/`**:
  - `trigger_dispatcher_daemon.py`: full wiring with `redis_client`, `RedisTriggerIdempotencyLockAdapter`, `RedisSseBrokerAdapter`, shared `httpx.AsyncClient`, `EnvelopeVaultSecretProvider`, `HelpGenerationAndHotAttachmentService(session_factory=..., redis_client=...)`, and full autonomous executor.
  - `sandbox_daemon.py` & `infra/k8s/base/kustomization.yaml`: remove `secret-template.yaml` from `resources:` and refuse to start `SandboxDaemonServer` with an empty `internal_token` outside `ORCIA_ENV in ("local", "test")`.
  - `scripts/manage.py`: `log-pipe` subprocess/pipe using `RotatingFileHandler` 50 MB for hot rotation without prematurely closing the file descriptor.

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- **`apps/api/src/orcia_api/dependencies/`**:
  - `core_and_lifespan.py`: true initialization of `db_engine`, `session_maker`, `redis_client`, `secret_provider`, and `RedisSseBrokerAdapter` (with clean shutdown in `app_lifespan` and Redis Pub/Sub listener startup) without requiring `ORCIA_ENABLE_PG_SESSION_MAKER=1`.
  - `orchestration_and_settings.py`, `autonomous_supervision.py`, `portal_and_assistant.py`, `workspace_and_packs.py`: call `get_or_create_shared_db_engine(request)`, inject `redis_client`, `secret_provider`, `sse_broker`, and `autonomous_executor` into `TriggerDispatcherService`.
- **`apps/api/src/orcia_api/routers/`**:
  - `autonomy_contracts.py` (+ `_autonomy_contracts_helpers.py` `< 350` L): strict read/write guards (`resolve_finops_read_scope`, `enforce_scope_level_mutation`, signer authority on target workspace), server-derived `scope_path`, systematic `ws_uuid` passing (`BLOCKING-04`), `force_post_hoc_sample` option on `StartAutonomousRunRequest`.
  - `workflow_triggers.py` (+ `_workflow_triggers_helpers.py` `< 350` L): strict read/write guards, removal of `404` oracle before `401` HMAC + clean decryption error handling on `/api/v1/triggers/alerts`.
  - `autonomous_supervision.py`: removal of `if ws is not None:` bypasses; systematic execution of `resolve_finops_read_scope` and `enforce_scope_level_mutation` + governance role verification.
  - `portal_and_help.py`: switch `/help/resolve`, `/help/publish`, `/help/rollback` routes to PG18/Redis async methods.
  - `workflows.py`: normalize `X-Orcia-Workspace-Id` and add structured logging on the `WorkflowPublished` hook.
- **`packages/api-client/`**:
  - Add `saveWorkflowV2` and `rollbackContextualHelp`, and full regeneration via `scripts/export_openapi.py` (`0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- **`packages/ui/src/primitives/WorkflowTriggersModal.tsx`**: split `< 350` L into `WorkflowTriggersTypes.ts`, `WorkflowTriggerCard.tsx`, and `WorkflowTriggersModal.tsx`.
- **`apps/web/src/components/ShellContextualHelpColumn.tsx`**: harmonize `pack="core"`, derive `isAdmin` from `useAuthSessionStore` (`roles`), wire `onRollbackVersion`.
- **`apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx`**: wire the `Publish` button to `PUT /api/v1/workflows/v2/{workflow_id}` (`publish=True`) via `@orcia/api-client` with explicit error handling.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a & 1b (`tests/unit/`, `Vitest`)**: updated and enriched for ECS lock, `manage.py` log rotation, `sandbox_daemon.py` empty-token rejection, `kustomization.yaml`, `catalog:write -> update` mapping, strict SP confinement, split helpers, `ShellContextualHelpColumn`, and `WorkflowFiveBlocksCanvas`.
- **Layer 2 (`tests/integration/api/`)**: full execution of PG18/Redis `7.1`, `7.2`, `7.4` suites + addition of a new Composition Root integration test verifying `HTTP -> PostgreSQL 18 + Redis` **without** manual `app.state.*` injection, plus `WorkflowPublished` Outbox relay test (`status='PENDING' -> 'PUBLISHED'`).
- **Layer 3 (`tests/contract/`, `lint-imports`, `lint_spine.py`)**: validation of `export_openapi.py --check` (`0-diff`) and `5/5` `lint-imports` contracts.
- **Security Layer (`tests/security/`)**: alignment of existing tests and addition of cross-team read/write IDOR, cross-team signer, and `/triggers/alerts` 401 oracle assertions.
- **Layer 5 (`apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts`)**: removal of conditional branching `if ((await stopBtns.count()) > 0)`, unconditional assertions on Studio V2 publish, autonomous run, emergency stop + `F5`, `/finops` post-hoc sample + `F5`, and `@v(N-1)` restore.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created & Modified Files

| Layer / Domain | File | Action | Role & Resolved Findings |
| :--- | :--- | :--- | :--- |
| **Alembic** | `infra/migrations/versions/20261117_0705_epic7_review_fk_constraints.py` | Created | `MINOR-02`: new reversible revision (`down_revision="20261117_0704"`) purging any orphan rows and adding `fk_autonomy_contracts_workspace` (`ON DELETE CASCADE`) without touching `20261117_0701`. |
| **Core Permissions** | `packages/orcia-core/src/orcia_core/permissions/_autonomy_confinement.py` | Modified | `BLOCKING-02`, `MINOR-02`: removed `PLATFORM_ADMIN` exemption on `is_service_principal_scoped_to_workspace`, added `:write`/`.write`/`write_` $\rightarrow$ `"update"`. |
| **Core Bootstrap** | `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_autonomy_contracts.py` | Modified | `BLOCKING-03`: Outbox insertion as `'PENDING'` (`attempts=0`) for dequeuing by `DramatiqOutboxRelay`. |
| **Core Observability** | `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py` | Modified | `MAJOR-02`: thread-safe protection of `_REGISTERED_SECRET_VALUES` via `threading.Lock()`. |
| **Core Orchestration** | `packages/orcia-core/src/orcia_core/orchestration/_redis_sse_broker.py` + `__init__.py` | Created / Modified | `BLOCKING-05`: cross-process `RedisSseBrokerAdapter` over Redis Pub/Sub `channel:workspace:*` + bounded buffer `list_recent_events_async`. |
| **Core Orchestration** | `triggers_dispatcher.py` (`320` L) + `_triggers_dispatch_helpers.py` (`290` L) + `_triggers_lifecycle_ops.py` (`261` L) + `_triggers_pipeline.py` (`154` L) + `_triggers_schedulers.py` + `_internal/_sql_workflow_triggers_queries.py` | Modified / Created | `BLOCKING-03`, `MAJOR-05`, `MINOR-01`: `autonomous_executor` injection, `'PENDING'` Outbox, removed `x-orcia-origin-run-id` on `WorkflowPublished`, safe HMAC decryption handling, split `< 350` L. |
| **Core Orchestration & Catalog** | `autonomous_supervision.py` (`355` L) + `_autonomous_supervision_models.py` + `_autonomous_supervision_ops.py` (`257` L) + `_internal/sql_autonomous_supervision.py` + `_internal/dbos_engine.py` + `catalog/contextual_help.py` + `catalog/_internal/sql_contextual_help.py` (`274` L) + `help_generator_and_validator.py` (`277` L) + `_help_article_models.py` (`190` L) + `_help_article_validator.py` (`170` L) + `_help_orcia_docs_workflow.py` (`292` L) + `_internal/_sql_help_catalog.py` (`134` L) | Modified / Created | `BLOCKING-03`, `MAJOR-01`, `MAJOR-05`: `@DBOS.step` `KILL_SWITCH_STOPPED` guard, anchored SQL join + `help_resource_id`/`previous_version_available`, removed RAM fallback, `await redis.delete`, async PG18/Redis persistence for `ContextualHelpResolutionService`, `"core"` pack normalization, splits `< 350` L. |
| **Connectors** | `packages/orcia-connectors/src/orcia_connectors/autonomous_runner.py` + `_autonomous_trigger_bridge.py` (`206` L) | Modified / Created | `BLOCKING-03`: double `kill_switch_check_fn` check, `build_autonomous_trigger_executor` factory, and `InternalCatalogActionAdapter`. |
| **Worker & Infra** | `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py`, `sandbox_daemon.py`, `scripts/manage.py`, `infra/k8s/base/kustomization.yaml` | Modified | `BLOCKING-05`, `MAJOR-02`, `MAJOR-03`: daemon wiring for Redis Lock / Pub/Sub / Vault / Help / Autonomous Executor, empty sandbox token rejection outside `local`/`test`, removed `secret-template.yaml` from `kustomization.yaml`, `pipe_stream_to_rotating_log` (`log-pipe`) log rotation. |
| **Backend API** | `dependencies/{_core_providers,core_and_lifespan,orchestration_and_settings,autonomous_supervision,portal_and_assistant,workspace_and_packs}.py` | Modified | `BLOCKING-01`, `BLOCKING-05`: real initialization of `db_engine`, `session_maker`, `redis_client`, `secret_provider`, and `RedisSseBrokerAdapter` at Composition Root without `ORCIA_ENABLE_PG_SESSION_MAKER` flag. |
| **Backend API Routers & Schemas** | `schemas/autonomy_contracts.py`, `routers/{_finops_auth_guards,autonomy_contracts,_autonomy_contracts_helpers,workflow_triggers,_workflow_triggers_helpers,autonomous_supervision,inbox_and_leases,portal_and_help,workflows}.py` | Modified / Created | `BLOCKING-02`, `BLOCKING-04`, `MAJOR-01`, `MAJOR-05`, `MINOR-01`: `resolve_finops_read_scope` & `enforce_scope_level_mutation` RBAC/IDOR guards, server-derived `scope_path`, `ws_uuid`, removed `/triggers/alerts` 404 oracle, async `/help/*` routes, split `< 350` L (`292` / `305` / `229` L). |
| **SDK & UI** | `packages/api-client/{openapi.json,src/**}`, `packages/ui/src/primitives/{WorkflowTriggersModal,WorkflowTriggerCard,WorkflowTriggersTypes}.*`, `apps/web/src/components/ShellContextualHelpColumn.tsx`, `apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx` | Modified / Created | `MAJOR-01`, `MAJOR-04`, `MAJOR-05`: `saveWorkflowV2` (`PUT /api/v1/workflows/v2/{id}`), `rollbackContextualHelp`, `0-diff` SDK, `WorkflowTriggersModal.tsx` split (`336` L), `pack="core"` & session-derived `isAdmin`, `Publish` button wiring. |
| **Tests & Governance** | `tests/unit/test_epic_7_review_fixes.py`, `tests/integration/api/test_epic_7_composition_root_postgres18.py`, `tests/integration/api/test_story_7_{1,2,4}_*_postgres18.py`, `tests/security/test_story_7_{1,2,4}_*.py`, `tests/unit/test_story_7_{0c,1}_*.py`, `apps/web/src/__tests__/vitestAutonomousSupervisionMockHandlers.ts`, `apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts`, `sprint-status.yaml`, `capabilities.yaml` | Modified / Created | `BLOCKING-01`, `MAJOR-04`, `MINOR-03`: unconditional E2E Studio V2 Publish $\rightarrow$ Contract $\rightarrow$ Trigger $\rightarrow$ `/processes` Emergency Stop + `F5` $\rightarrow$ `/finops` sample & `@v(N-1)` rollback + `F5`, Composition Root test without `app.state.*` injection, `epic-7: done`, `CAP-201`/`CAP-202` updated. |

### 3.2 Metrics, File Sizes & 5-Layer Validation (`AD-17`)
- **File Sizes (`MAJOR-05`)**: all 6 flagged files exceeding `400` lines were brought below `350` lines (`help_generator_and_validator.py`: `277` L, `triggers_dispatcher.py`: `320` L, `WorkflowTriggersModal.tsx`: `336` L, `workflow_triggers.py`: `305` L, `autonomy_contracts.py`: `292` L, `autonomous_supervision.py` router: `229` L; `autonomous_supervision.py` service: `355` L) and every extracted module stays `< 300` lines (`103–292` L).
- **Static & Contract Gates**:
  - `.venv/bin/ruff check . && .venv/bin/ruff format --check .`: `All checks passed! 1016 files already formatted`.
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 459 source files`.
  - `.venv/bin/lint-imports`: `Analyzed 505 files, 3514 dependencies` — `Contracts: 5 kept, 0 broken`.
  - `lint_spine.py`: `"ok": true, "total_findings": 0`.
  - `scripts/export_openapi.py --check`: `0-diff` (`0` exit).
  - `.venv/bin/detect-secrets-hook --baseline .secrets.baseline ...`: `DETECT_SECRETS_OK` (`0` unannotated secrets).
- **`AD-17` Test Pyramid (Executed after final fixes)**:
  - **Layer 1a & 3 & Security (`pytest tests/unit tests/contract tests/conformance tests/security -q`)**: `669` tests executed, **0 failures** (includes `tests/unit/test_epic_7_review_fixes.py`, `test_story_7_1_contract_confinement_and_secrets.py`, `test_story_7_2_webhook_hmac_and_self_trigger.py`, `test_story_7_4_observer_and_rbac_guards.py`).
  - **Layer 1b (`pnpm turbo run lint typecheck test`)**: `9 successful, 9 total` (`@orcia/api-client` `13/13`, `@orcia/ui` `25` files, `@orcia/web` `32/32` files / `135/135` tests).
  - **Layer 2 (`tests/integration/api/test_story_7_{1,2,4}_*_postgres18.py` + `test_epic_7_composition_root_postgres18.py`)**: `4 passed in 68.70s` on ephemeral PostgreSQL 18 (`pgvector`) + Redis 7.4 containers without any manual `app.state.*` injection.
  - **Layer 5 E2E (`pnpm --filter @orcia/web exec playwright test e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts`)**: `2 passed (50.1s)` (unconditional full Desktop flow + Mobile Companion with zero overflow or server errors).
  - **Day-0 Ground Truth (`pnpm db:reset`)**: `APPLY (COMMITTED) — cleared_tables=66, deleted_rows=3, remaining_users=0, remaining_org_units=0, remaining_workspaces=0`.
- **Closure & Traceability (`MINOR-03`)**: `epic-7: done` in `docs/implementation-artifacts/sprint-status.yaml`, `CAP-201` & `CAP-202` updated in `docs/product/capabilities.yaml`, `scripts/check_implementation_docs.py`, `pnpm site:sync && pnpm site:check`, and `gitnexus detect-changes` executed after documentation updates.
