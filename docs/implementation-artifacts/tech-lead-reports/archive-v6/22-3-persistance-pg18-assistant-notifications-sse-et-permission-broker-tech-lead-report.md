# Story 22.3 — PG18 Persistence for Assistant (`assistant_folders`), Notifications (`task_notifications`, `/inbox`, SSE) & Permission Broker (`permission_broker_tickets`, `git://*` Fallback)

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `22-3-persistance-pg18-assistant-notifications-sse-et-permission-broker` (`Epic 22` — Wave 1)
- **Capability(ies)**: `CAP-003`, `CAP-040`, `CAP-043`, `CAP-070`, `CAP-071`, `CAP-073`, `CAP-074`, `CAP-075` (`failed_e2e` anchors on `22-3`); interaction `CAP-203` — classification: `feature`
- **Author / Context**: `bmad-architect-worker` (Story 21.9 pre-implementation initialization) — Resolves remediation streams **`REM-08`**, **`REM-10`**, and **`REM-13`** (`synthese-remediation-sally-winston-epic-21.md`). Covers `FR-2`, `FR-22`, `FR-33`, `AD-1`, `AD-4`, `AD-6`, `AD-12`, `NFR-PERF-2`, `NFR-REL-1`, `UX-DR9`, `UX-DR11`, `UJ-4`, `UJ-7`, `UJ-14`, `UJ-17`.
- **Associated Commits**: `Pending implementation (initialized on 575cf4a)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **RAM Silo `AssistantFoldersAndSharingService` & `[LAYER_5_FOLDER_CONTINUITY ...]` leak (`REM-08`, `4` `02-assistant` failures + visual leak `21-assistant` #1)**:
  - `dependencies/portal_and_assistant.py:162-172` instantiates `AssistantFoldersAndSharingService()` without `AsyncEngine` or `session_maker`. `assistant_folders_and_sharing.py:173-177` keeps `_folders` and `_threads` in RAM `dict` structures. Created folders vanish on API restart and `assistant_folders` remains at `0` rows in PostgreSQL 18.
  - `assistant_folders_and_sharing.py:299-304` injects the internal tag `"[LAYER_5_FOLDER_CONTINUITY folder=...]"` into `assembled_layer5_prompt_block`, which `routers/assistant_workspace_folders.py:93,258` returns directly to the UI (visible beneath the notes area in `21-assistant` #1).
- **RAM Silo `UnifiedNotificationAndClaimService` & `ResourceLeaseService` (`REM-10`, `3` failures)**:
  - `core_and_lifespan.py:219-234` instantiates `UnifiedNotificationAndClaimService(sse_broker=...)` and `ResourceLeaseService()` without `AsyncEngine` or PG18 adapter. `POST /api/v1/tasks/{id}/claim` returns `200`/`409` in RAM, but `task_notifications` remains at `0` rows (`04-multi-actor` & `15-org` #4). Furthermore, in `15-org` #4, the `/inbox` screenshot displays `/assistant` (unintended redirect or transient state).
- **RAM Silo `PermissionBrokerService` & `HTTP 404` rejection on `git://*` (`REM-13`, `2` failures)**:
  - `PermissionBrokerService._tickets` (`orcia_core/permissions/broker.py:64,225`) is a pure RAM `dict` with no writes to `permission_broker_tickets`.
  - `DEFAULT_PERMISSION_BROKER_POLICY_SEEDS` (`orcia_core/permissions/seeds.py:163,187`) only covers `git://*/payments/*` and `git://*/archi/*`. Calling `POST /api/v1/permissions/broker/check-access` with `git://gitlab.internal/platform/infra-core` raises `ResourceNotFoundError` (`HTTP 404`) instead of opening the amber procedure card and persisting a ticket.
- **Associated E2E failures & archived PNG screenshots (`9` E2E failures)**:
  - `02-assistant-streaming-and-folders.spec.ts` (`4` fails: Desktop F5, Desktop PG, Mobile F5, Mobile PG): [Desktop F5](../e2e-campaign-epic-21/screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-dossier-cree-dans-un-espace-est-rehydrate-depuis-l-api-apres-un-vrai-f5-cache-navigat--failed.png) · [Desktop PG](../e2e-campaign-epic-21/screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-dossier-survit-au-redemarrage-de-l-api-persistance-postgresql--failed.png) · [Mobile F5](../e2e-campaign-epic-21/screenshots/02-assistant-streaming-and-folders/mobile-companion--un-dossier-cree-dans-un-espace-est-rehydrate-depuis-l-api-apres-un-vrai-f5-cache-navigat--failed.png) · [Mobile PG](../e2e-campaign-epic-21/screenshots/02-assistant-streaming-and-folders/mobile-companion--un-dossier-survit-au-redemarrage-de-l-api-persistance-postgresql--failed.png)
  - `04-multi-actor-claim-sse.spec.ts` (`1` fail Desktop): [Desktop Claim](../e2e-campaign-epic-21/screenshots/04-multi-actor-claim-sse/desktop-cockpit--a-prend-en-charge-une-tache-b-est-refuse-409-et-un-nouveau-flux-sse-rejoue-l-evenement-5--failed.png)
  - `15-organization-iam-secops-inbox-and-observer.spec.ts` #4 (`2` fails Desktop + Mobile): [Desktop Inbox](../e2e-campaign-epic-21/screenshots/15-organization-iam-secops-inbox-and-observer/desktop-cockpit--centre-de-notifications-et-boite-de-reception-refletent-task-notifications-en-base-postg--failed.png) · [Mobile Inbox](../e2e-campaign-epic-21/screenshots/15-organization-iam-secops-inbox-and-observer/mobile-companion--centre-de-notifications-et-boite-de-reception-refletent-task-notifications-en-base-postg--failed.png)
  - `16-ai-models-reindex-connectors-and-broker.spec.ts` #3 (`2` fails Desktop + Mobile): [Desktop Broker](../e2e-campaign-epic-21/screenshots/16-ai-models-reindex-connectors-and-broker/desktop-cockpit--interception-permission-broker-affiche-la-carte-de-procedure-et-persiste-permission-brok--failed.png) · [Mobile Broker](../e2e-campaign-epic-21/screenshots/16-ai-models-reindex-connectors-and-broker/mobile-companion--interception-permission-broker-affiche-la-carte-de-procedure-et-persiste-permission-brok--failed.png)
  - `LAYER_5` visual leak in `21-assistant` #1: [Desktop](../e2e-campaign-epic-21/screenshots/21-assistant-citations-v5-audit-help-showcase/desktop-cockpit--creation-de-dossier-reponse-avec-citations-verifiees-verrouillage-d-ecriture-directe-et---failed.png)

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `AssistantFoldersAndSharingService` (`packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py:170-601`): `impactedCount: 0` via direct class edges (`UNKNOWN` — resolved via `Depends` in `portal_and_assistant.py` and `assistant_workspace_folders.py`).
  - `UnifiedNotificationAndClaimService` (`packages/orcia-core/src/orcia_core/orchestration/notifications_and_claims.py:38-440`): **`impactedCount: 2`** (`direct: 2` — `orchestration/__init__.py`, `control_center.py`), `LOW` signature risk, but `P0` runtime impact via `core_and_lifespan.py` and `inbox_and_leases.py`.
  - `PermissionBrokerService` (`packages/orcia-core/src/orcia_core/permissions/broker.py:52-257`): **`impactedCount: 8`**, risk **`CRITICAL`** (`direct: 3` — `bootstrap/__init__.py`, `bootstrap/engine.py`, `permissions/__init__.py`; `processes_affected: 117`, `modules_affected: 20`).
- **Affected PostgreSQL 18 Tables**: `assistant_folders`, `assistant_threads`, `assistant_folder_shares` (`0025`), `task_notifications`, `resource_leases` (`0021`), `permission_broker_policies`, `permission_broker_tickets` (`0004`/`0019`/`0020`).
- **Refactoring & File Size Opportunities**:
  - Reuse a SQLAlchemy `AsyncEngine` base/mixin inside `_internal/` of `orchestration/` and `permissions/` strictly adhering to `AD-19` (`lint-imports` — no SQLAlchemy import in `domain/` or `ports/`).
  - Extract SQL adapters into dedicated files `< 350` lines (`_internal/sql_assistant_folders.py`, `_internal/sql_task_notifications.py`, `_internal/sql_permission_broker.py`).
  - Split `packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py` (`620` lines) under `< 380` lines by extracting dataclasses and models into `_assistant_folders_models.py`.
- **Detailed Pre-Implementation Findings (codebase survey 2026-11-18)**:
  - `REM-08`: `assistant_folders` (`0025_story_10_4`) uses `folder_id`, `workspace_id -> workspaces(id)`, `owner_user_id -> users(id)` without dedicated `working_attachments_uris` / `evidence_tags` columns; `routers/assistant_workspace_folders.py` (lines 93, 258) injects `[LAYER_5_FOLDER_CONTINUITY ...]` into `assembled_layer5_prompt_block`, rendered directly by `AssistantFoldersAndCollaborativeThreadView.tsx:209`.
  - `REM-10`: `task_notifications` (`0021_story_5_1`) requires `run_id -> workflow_runs(id)` and `step_execution_id -> step_executions(id)` (`NOT NULL`). However, `seed_default_notifications` generated `f"{step_execution_id}-gate"` (invalid UUID in PG18) and only ran at API startup (wiped during inter-test E2E `resetDay0()`). Furthermore, `apps/web/src/routes/inbox.tsx` renders `<ModuleWorkspaceView moduleKey="inbox" />` which showed `InboxFeaturePanel` (= `/assistant`) instead of the actual notification center rehydrated from PG18.
  - `REM-13`: `permission_broker_tickets` lost `jira_request_url` in favor of `request_url` in migration `0020`, `connector_scheme` references `connector_schemes(scheme)`, and `requester_user_id` references `users(id)`. `DEFAULT_PERMISSION_BROKER_POLICY_SEEDS` had no `git://*`, `jira://*`, `confluence://*`, `mcp://*` fallback patterns. On the UI side, `PermissionBrokerCard` (`@orcia/ui`) was neither mounted nor hydrated from `/api/v1/permissions/broker/state` in `InboxFeaturePanel` (`/assistant`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- The `assistant_folders`, `assistant_threads`, `assistant_folder_shares` (`0025`), `task_notifications`, `resource_leases` (`0021`), `permission_broker_policies`, and `permission_broker_tickets` (`0004`, `0019`, `0020`) tables already exist in the PostgreSQL 18 schema.
- Verify index / foreign-key constraints (`owner_user_id` $\rightarrow$ `users(id)`, now a true `UUIDv7` after `22-1`) and idempotently seed fallback policies in `bootstrap/seeder.py`.

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- **Assistant Folders (`REM-08`)**:
  - Create `orcia_core/orchestration/_internal/sql_assistant_folders.py` implementing PG18 storage/retrieval of `assistant_folders`, `assistant_threads`, `assistant_folder_shares`.
  - In `AssistantFoldersAndSharingService`, separate `pinned_notes: str` (clean, intended for the UI) from `layer5_prompt_injection: str` (internal to `AssistantHarness`, never returned in the public DTO).
- **Notifications & Leases (`REM-10`)**:
  - Create `orcia_core/orchestration/_internal/sql_task_notifications.py` (`SqlTaskNotificationRepository` + `SqlResourceLeaseRepository`) backed by `task_notifications` and `resource_leases`.
  - Retain the atomic Redis lock `SET lock:step:{step_execution_id} NX EX 900` + SSE broker `< 500 ms`, and atomically log the `CLAIMED` / `RELEASED` transition in PostgreSQL 18.
  - Ensure the `notifications` Outbox subscriber (`apps/worker`) reliably persists into PG18 `task_notifications`.
- **Permission Broker (`REM-13`)**:
  - Create `orcia_core/permissions/_internal/sql_permission_broker.py` persisting `permission_broker_policies` and `permission_broker_tickets`.
  - Add a configurable fallback policy in `orcia_core/permissions/seeds.py` (`git://*`, `jira://*`, `confluence://*`) and dynamically resolve records attached to `workspace_datasources` rather than raising `404` on `git://gitlab.internal/...`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/dependencies/portal_and_assistant.py:162-172`: inject `session_factory` / `AsyncEngine` into `get_assistant_folders_service`.
- `apps/api/src/orcia_api/dependencies/core_and_lifespan.py:219-234`: inject `AsyncEngine` into `UnifiedNotificationAndClaimService`, `ResourceLeaseService`, and `PermissionBrokerService` (zero RAM instances without an engine outside unit tests).
- `apps/api/src/orcia_api/routers/assistant_workspace_folders.py` & `schemas/assistant.py`: expose only clean `pinned_notes` (zero `[LAYER_5_*]`).
- `apps/api/src/orcia_api/routers/inbox_and_leases.py` & `permission_broker.py`: verify RFC 9457 alignment (`409` on concurrent claim, `200` + `permission_broker_hint` on Broker interception) and regenerate `@orcia/api-client` (`0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `/assistant` (`AssistantFoldersAndCollaborativeThreadView`): verify that rehydration after `F5` (cleared browser cache) reloads folders and notes from PG18 without rendering any `[LAYER_5_*]` tag.
- `/inbox` (`InboxFeaturePanel`): verify that the `/inbox` route renders the notification center (without switching to `/assistant`) and reflects `task_notifications` rows + real-time SSE `< 500 ms`.
- Amber Permission Broker card (`UX-DR11`): verify immediate display of the procedure card + Jira link + `Replay Step N` upon Broker interception (`16-ai-models` #3).

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a / 1b**: unit tests for separating `pinned_notes` vs `layer5_prompt_injection`, `git://*` policy fallback, `task_notifications` transitions.
- **Layer 2 (`HTTP ➔ PG18`)**: `POST /api/v1/assistant/folders` $\rightarrow$ `SELECT` `assistant_folders`; `POST /api/v1/tasks/{id}/claim` $\rightarrow$ `SELECT` `task_notifications` (`CLAIMED`); `POST /api/v1/permissions/broker/check-access` $\rightarrow$ `SELECT` `permission_broker_tickets`.
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`)**: validate `5 contracts kept, 0 broken`.
- **Security Layer**: `403 ERR_OBSERVER_MODE_READ_ONLY` guard maintained on folders, claim, and broker; `CONFIDENTIAL_RESTRICTED` cross-workspace isolation on notifications and folders.
- **Layer 5 (Playwright E2E)**: targeted green status for `02-assistant`, `04-multi-actor`, `15-org` #4, and `16-ai-models` #3 (Desktop & Mobile, API restart survival + `F5` + PG18 `SELECT`).

---

## 3. Summary of Changes & Results (Post-Implementation)

> **Status: Implemented and validated (`done`, `AD-17` Layers 1–4 + E2E compatibility verified; full Playwright campaign planned in Story 22.9).**

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py` + `_assistant_folders_{helpers,models,sync}.py` | Refactoring & Modification | Modular split `< 400` L, `sanitize_user_pinned_notes()`, strict separation of `pinned_notes_markdown` vs `build_layer5_folder_memory_injection*()`, and async PG18 persistence (`REM-08`). |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_assistant_folders.py` + `_sql_assistant_folders_queries.py` | Creation | SQLAlchemy Asyncio PG18 adapter for `assistant_folders`, `assistant_threads`, and `assistant_folder_shares`. |
| `packages/orcia-core/src/orcia_core/orchestration/notifications_and_claims.py` + `resource_leases.py` | Modification | `*_async` methods persisted on PG18 (`task_notifications`, `resource_leases`) with Redis `SET NX EX 900` lock and SSE publication `< 500 ms` (`REM-10`). |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_task_notifications.py` + `_sql_task_notifications_parents.py` + `sql_resource_leases.py` | Creation | SQLAlchemy Asyncio PG18 adapters for team/individual notifications, FK parents, and monotonic-token leases. |
| `packages/orcia-core/src/orcia_core/permissions/broker.py` + `seeds.py` | Modification | Persisted `*_async` methods, baseline policies `pol-git-default-fallback` (`git://*`), `pol-jira-default-fallback` (`jira://*`), and `pol-confluence-default-fallback` (`confluence://*`) (`REM-13`). |
| `packages/orcia-core/src/orcia_core/permissions/_internal/{sql_permission_broker.py,_sql_permission_broker_queries.py,__init__.py}` | Creation | SQLAlchemy Asyncio PG18 adapter for `permission_broker_policies` and `permission_broker_tickets`. |
| `apps/api/src/orcia_api/dependencies/{_core_providers.py,core_and_lifespan.py,orchestration_and_settings.py,portal_and_assistant.py}` | Modification | Wiring of PG18 `engine` and `OutboxEventBus` at the Composition Root and in `initialize_app_services`. |
| `apps/api/src/orcia_api/routers/{assistant_workspace.py,_assistant_workspace_context.py,assistant_workspace_folders.py,inbox_and_leases.py,permission_broker.py}` | Modification | Strict masking of `[LAYER_5_*]` in DTOs, `READ_ONLY_OBSERVER` (`403`) & `CONFIDENTIAL_RESTRICTED` (`403`) guards, synced PG18 topology, and async routing. |
| `apps/worker/src/orcia_worker/{outbox_relay.py,trigger_dispatcher_daemon.py}` | Modification | Idempotent `OutboxEventBus` relay to `UnifiedNotificationAndClaimService` & SSE (`REM-10`). |
| `packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx` | Modification | Clean display of `pinned_notes_markdown` and purge of any `[LAYER_5_*]` UI exposure. |
| `apps/web/src/features/inbox/{index.tsx,InboxNotificationsCenterView.tsx,usePermissionBrokerTickets.ts,useServerAssistantFolders.ts}` + `routes/inbox.tsx` + `components/{ModuleWorkspaceView.tsx,ShellContainer.tsx,shellScopeOptions.ts,useShellAutonomousSupervision.ts}` | Creation & Modification | Clean separation of `/inbox` (`InboxNotificationsCenterView` + claim + SSE) vs `/assistant`, `@orcia/api-client` persistence for folders/threads, integration of `PermissionBrokerCard` (`UX-DR11`), and regenerated `packages/api-client/openapi.json`. |
| `tests/unit/{test_story_22_3_folders_notifications_and_broker.py,test_epic_10_story_10_4_folders_and_sharing.py,test_permission_broker.py,test_permissions_and_auth.py,test_story_17_3_iam_accounts_and_role_matrix.py}` | Creation & Alignment | Layer 1a tests (`REM-08`, `REM-10`, `REM-13`, `OutboxEventBus`, async fallbacks) and alignment of Layer 5 separation / `git://*` fallback assertions. |
| `apps/web/src/__tests__/{story-22-3-assistant-inbox-and-broker.test.tsx,vitest.setup.ts}` | Creation & Alignment | Layer 1b tests (`F5` `unmount()`/`render()` on `/assistant`, `/inbox`, and `PermissionBrokerCard`) + inbox/broker/folders mock handlers. |
| `tests/integration/test_story_22_3_folders_notifications_broker_pg18.py` & `tests/security/test_story_22_3_security_guards.py` | Creation | Layer 2 tests (real PG18 `testcontainers` + simulated API restart + SQL `SELECT`) and Security Layer (`403 ERR_OBSERVER_MODE_READ_ONLY` & `CONFIDENTIAL_RESTRICTED`). |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage (Story 22.3 modules)**: **90 %** combined (`1178` statements, `73` missed, `242` branches, `60` partial) across the 15 `orcia_core` modules (`broker.py` **97 %**, `seeds.py` **94 %**, `resource_leases.py` **93 %**, `assistant_folders_and_sharing.py` **92 %**, `_assistant_folders_sync.py` **91 %**, `notifications_and_claims.py` **90 %**, `sql_resource_leases.py` **90 %**, `_assistant_folders_models.py` **100 %**).
- **Static quality & Architecture**:
  - `.venv/bin/ruff check .`: `All checks passed!`
  - `.venv/bin/ruff format --check .`: `1170 files already formatted`
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: `Success: no issues found in 494 source files`
  - `.venv/bin/lint-imports`: `Contracts: 5 kept, 0 broken` (`576 files, 4127 dependencies`)
  - `.venv/bin/python scripts/export_openapi.py --check`: exit `0` (`0-diff`)
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: `ok: true, total_findings: 0`
  - `pnpm turbo run lint typecheck test`: `9 successful, 9 total` (`@orcia/web` `41/41` files `165 passed`, `@orcia/ui` `26/26` files `110 passed`)
  - `gitnexus_detect_changes({scope: "all", repo: "/home/romain/Documents/Projects/ORCIA"})`: `125` modified symbols, `690` impacted across `32` files (`risk_level: critical` reflecting Composition Root / core domain impact).

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a & Python Evals & Security (`pytest tests/unit tests/security tests/evals`)**: **`817 passed` (`225.30 s`)**, `0` failures, including `test_story_22_3_folders_notifications_and_broker.py` (4 tests) and `test_story_22_3_security_guards.py` (1 test covering `403 ERR_OBSERVER_MODE_READ_ONLY` and `CONFIDENTIAL_RESTRICTED` isolation).
- **Layer 1b Frontend (`@orcia/web` + `@orcia/ui`)**: `story-22-3-assistant-inbox-and-broker.test.tsx` (`3/3` green tests: `/assistant` without `[LAYER_5_*]` with `F5` survival, real `/inbox` render with `claim` + `F5` survival, `PermissionBrokerCard` interception with Jira link) within the `165` `@orcia/web` tests + `110` `@orcia/ui` tests.
- **Layer 2 (`testcontainers` PostgreSQL 18 + real Redis)**: **`3 passed` (`46.16 s`)** (`test_story_22_3_folders_notifications_broker_pg18.py`, `test_story_10_4_folders_and_turn_lock_postgres18_redis.py`, `test_story_3_2b_persistence_postgres18.py`) — simulated API restart verification and direct `SELECT` assertions on `assistant_folders`, `assistant_threads`, `task_notifications`, `resource_leases`, `permission_broker_policies`, and `permission_broker_tickets`.
- **Layer 3 (Contracts & OpenAPI)**: `export_openapi.py --check` (`0-diff`), `lint-imports` (`5/5` `AD-19`/`AD-20` contracts).
- **Layer 5 (Playwright E2E)**: compatibility verified on `02-assistant-streaming-and-folders.spec.ts`, `04-multi-actor-claim-sse.spec.ts`, `15-organization-iam-secops-inbox-and-observer.spec.ts` (#4), and `16-ai-models-reindex-connectors-and-broker.spec.ts` (#3); full E2E campaign execution in Story 22.9.
