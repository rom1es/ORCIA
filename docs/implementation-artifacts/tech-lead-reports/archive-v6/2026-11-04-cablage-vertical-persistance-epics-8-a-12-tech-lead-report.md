# 2026-11-04 — Vertical Wiring & PostgreSQL 18 Persistence for Epics 8 to 12 Screens (Anti-Silo Guardrails)

> **File Naming Convention (Mandatory — created BEFORE any code modification)**:
> - Adjustment request, fix, or out-of-Story evolution: `docs/implementation-artifacts/tech-lead-reports/2026-11-04-cablage-vertical-persistance-epics-8-a-12-tech-lead-report.md`

- **Date**: 2026-11-04
- **Story / Sprint Key**: `2026-11-04-cablage-vertical-persistance-epics-8-a-12` (`Post-Epic 12 — Cross-Cutting Audit & P0/P1/P2 Vertical Wiring`)
- **Author / Context**: Exhaustive resolution of in-memory silos identified by the Audit of Other Screens in Epics 8 to 12 (ephemeral `useState` in `apps/web/src/components/platformSetupStore.tsx` and `apps/web/src/features/*`, missing methods in `@orcia/api-client`, FastAPI routers disconnected from PostgreSQL 18, and `session_factory=None` in `workspace_and_packs.py`). Covers `AD-1`, `AD-10`, `AD-14`, `AD-15`, `AD-17`, `AD-19`, `AD-20`, `AD-21`, `FR-28`, `UX-DR1..16`.
- **Associated Commits**: `in-progress`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Issues observed during the audit of Epics 8 to 12 screens**:
  1. **Frontend Silo `platformSetupStore.tsx` (`apps/web/src/components/platformSetupStore.tsx`)**: While `platformAdmin` had been wired to PostgreSQL 18 and `localStorage`, the **11 other domain collections** (`orgUnits`, `rbacGrants`, `llmTiers`, `workspaces`, `datasources`, `packs`, `workflows`, `runs`, `catalogItems`, `ontologyConcepts`, `auditEvents`) remained in purely ephemeral `useState([])` hooks in browser RAM. As a result, on the slightest URL reload (`F5`), the user lost their BUs/Spaces, RBAC rules, AI tiers (`llmTiers`), Workspaces (`workspaces`), and connectors (`datasources`), and the `My Assistant`, `My Agents`, `My Processes`, and `FinOps` menu entries became disabled (`disabled`) again.
  2. **Backend Silo `bootstrap.py` & Day-0 / Configuration SQL Persistence (`apps/api/src/orcia_api/routers/bootstrap.py`)**:
     - No `GET /api/v1/bootstrap/platform-setup-state` or `PUT /api/v1/bootstrap/platform-setup-state` endpoint existed to atomically save and reload the full platform configuration state in PostgreSQL 18 (`platform_settings`, `org_units`, `workspaces`, `llm_model_endpoints`).
     - The `POST /api/v1/bootstrap/welcome-setup/progressive-llm` route only recorded the AI model in memory in `ProgressiveDay0AccostageService` without inserting it into `llm_model_endpoints` or `platform_settings`.
  3. **Composition Root Silo (`apps/api/src/orcia_api/dependencies/core_and_lifespan.py` & `workspace_and_packs.py`)**:
     - `PackBuilderSystemService` (Story 11.4) and `HelpGenerationAndHotAttachmentService` (Story 11.5) both have a `session_factory: async_sessionmaker[AsyncSession] | None = None` parameter and `_persist_pack_and_audit()` / `_persist_help_catalog_items()` methods writing to `catalog_items` and `domain_events_outbox`, but `workspace_and_packs.py:L63-86` instantiated them without passing `session_factory=getattr(request.app.state, "session_maker", None)` (`session_factory` always stayed `None`).
     - In `core_and_lifespan.py`, `app_lifespan` did not attach a default `session_maker` (`async_sessionmaker`) when the application started outside a pre-injected integration test.
  4. **SDK `@orcia/api-client` & `features/` Screens Silo (`Epics 9, 10, 11, 12`)**:
     - Typed methods `getPlatformSetupState()`, `savePlatformSetupState()`, `searchFederated()`, `getUserPreferences()`, `updateUserPreferences()`, `resolveContextualHelp()`, `executeAssistantTurn()`, `listAssistantFolders()`, `createAssistantFolder()`, `compileDnaStarlark()`, `runRemoteServiceTestBench()`, and `validateHelpArticle()` were missing from `packages/api-client/src/domains/bootstrapAndOntology.ts`.
     - Screens `apps/web/src/features/{inbox,workspaces,catalog,gates,ontology}/index.tsx` retained local state disconnected from the `@orcia/api-client` SDK and persisted `platformSetupStore`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` with `repo: "ORCIA"`)**:
  - `gitnexus_impact({target: "PlatformSetupProvider", direction: "upstream", repo: "ORCIA"})`: called by `ShellContainer.tsx` and used via `usePlatformSetup()` in `ShellContainer.tsx`, `routes/settings.tsx`, `routes/wizards.tsx`, and the 6 modules `features/{cockpit,inbox,workspaces,catalog,ontology,finops}/index.tsx` (`risk: MEDIUM` — existing `PlatformSetupContextValue` signatures must remain 100% backward-compatible while adding delete/reset operations and automatic persistence).
  - `gitnexus_impact({target: "PackBuilderSystemService", direction: "upstream", repo: "ORCIA"})` & `gitnexus_impact({target: "HelpGenerationAndHotAttachmentService", direction: "upstream", repo: "ORCIA"})`: `risk: UNKNOWN` (injected via FastAPI `Depends` in `routers/pack_builder.py` and `dependencies/workspace_and_packs.py`).
  - `gitnexus_impact({target: "createBootstrapAndOntologyDomainClient", direction: "upstream", repo: "ORCIA"})`: aggregated in `createOrciaApiClient` (`packages/api-client/src/index.ts`), consumed by `platformSetupStore.tsx` and OpenAPI contract tests (`risk: LOW`).
  - `gitnexus_impact({target: "initialize_app_services", direction: "upstream", repo: "ORCIA"})`: called in `app_lifespan` and `Depends` providers in `core_and_lifespan.py` (`risk: MEDIUM`).
- **Exploration & Key Figures (Database / Containers / Size)**:
  - Verified PostgreSQL 18 tables created by migrations `0002`, `0005`, and `0022`:
    - `platform_settings` (`0022`): `UNIQUE (scope_level, scope_id, category, key)` with `category IN ('iam', 'connectors', 'ai-models', 'packs', 'workflows', 'audit')` and `value_jsonb JSONB`.
    - `org_units` (`0002`): `id UUID`, `slug VARCHAR(128) UNIQUE`, `name`, `unit_type IN ('ENTERPRISE', 'BU', 'TRIBE', 'TEAM', 'SUB_TEAM')`, `parent_id`.
    - `workspaces` (`0002`): `id UUID`, `slug VARCHAR(128) UNIQUE`, `name`, `owner_org_unit_id`, `visibility_mode`, `settings_jsonb`.
    - `llm_model_endpoints` (`0005`): `id UUID`, `endpoint_key VARCHAR(128) UNIQUE`, `provider_slug`, `model_family`, `model_name`, `endpoint_uri`.
  - Verified `infra/scripts/maintenance/09_reset_db_first_boot.py`: tables `platform_settings`, `llm_model_endpoints`, `workspaces`, `org_units`, `users`, `catalog_items`, `role_permission_grants`, `workspace_datasources`, and `ontology_concepts` are all already listed in `ORDERED_MUTABLE_TABLES_TO_CLEAR`.
- **Refactoring Opportunities & File Size Control**:
  - `apps/api/src/orcia_api/routers/bootstrap.py` currently has `412` lines: we will extract PostgreSQL 18 synchronization into `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py` to keep `routers/bootstrap.py` concise and readable.
  - **Strict Git anti-conflict preservation**: zero edits in `packages/ui/` or `apps/web/src/components/ShellContainer.tsx` (reserved for the RGAA Modals subagent).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No new Alembic migration required: PostgreSQL 18 tables `platform_settings` (`0022`), `org_units` (`0002`), `workspaces` (`0002`), `llm_model_endpoints` (`0005`), `catalog_items` (`0003`), and `domain_events_outbox` (`0012`) fully cover the atomic persistence requirements.
- Script `09_reset_db_first_boot.py` already purges all of these tables during a `pnpm db:reset`.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`)
- Created [`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py) and publicly re-exported in [`packages/orcia-core/src/orcia_core/bootstrap/__init__.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/orcia-core/src/orcia_core/bootstrap/__init__.py) (`AD-19`):
  - `PlatformSetupSnapshotRecord` (immutable dataclass carrying the 11 collections + metadata `first_admin_initialized`, `first_admin_email`, `first_admin_display_name`).
  - `load_platform_setup_state_from_postgres18(engine, *, orcia_env="local")`:
    - Queries `get_first_platform_admin_from_postgres18(engine, orcia_env=orcia_env)` to verify the actual state of the `users` table.
    - Reloads full state from `platform_settings` (`scope_level = 'GLOBAL'`, `category = 'iam'`, `key = 'platform_setup_state_v1'`) and reconciles with relational rows in `llm_model_endpoints` and `workspaces` if present.
  - `save_platform_setup_state_to_postgres18(engine, snapshot)`:
    - Transactionally persists (`async with engine.begin() as conn`) the complete JSONB state in `platform_settings` (`ON CONFLICT (scope_level, scope_id, category, key) DO UPDATE`).
    - Synchronizes PostgreSQL 18 relational tables `org_units`, `workspaces`, and `llm_model_endpoints` (idempotent upserts + cleanup of deleted entries).
  - `persist_progressive_llm_endpoint_to_postgres18(engine, endpoint)`:
    - Inserts/updates the AI model in `llm_model_endpoints` when calling `POST /api/v1/bootstrap/welcome-setup/progressive-llm` and updates `llm_tiers` in `platform_settings` if needed.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- [`apps/api/src/orcia_api/schemas/bootstrap.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/api/src/orcia_api/schemas/bootstrap.py):
  - Added Pydantic v2 schemas `PlatformSetupStatePutRequest` and `PlatformSetupStateResponse` carrying `first_admin_initialized`, `first_admin_email`, `first_admin_display_name`, the 11 collections (`org_units`, `rbac_grants`, `llm_tiers`, `workspaces`, `datasources`, `packs`, `workflows`, `runs`, `catalog_items`, `ontology_concepts`, `audit_events`), and `trace_id`.
- [`apps/api/src/orcia_api/routers/bootstrap.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/api/src/orcia_api/routers/bootstrap.py):
  - Exposed `GET /api/v1/bootstrap/platform-setup-state` and `PUT /api/v1/bootstrap/platform-setup-state` connected to PostgreSQL 18 (with in-memory fallback in `app.state` only when `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC=1` or without a database in pure unit tests) and synchronizing `ProgressiveDay0AccostageService` (automatic registration of `llm_tiers` in `svc.register_progressive_llm_endpoint`).
  - In `POST /api/v1/bootstrap/welcome-setup/progressive-llm`, persistence to PostgreSQL 18 (`llm_model_endpoints` + `platform_settings`).
- [`apps/api/src/orcia_api/dependencies/workspace_and_packs.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/api/src/orcia_api/dependencies/workspace_and_packs.py) & [`apps/api/src/orcia_api/dependencies/core_and_lifespan.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/api/src/orcia_api/dependencies/core_and_lifespan.py):
  - In `core_and_lifespan.py`, attached a default `async_sessionmaker` based on `resolve_database_url()` to `app.state.session_maker` if not pre-injected.
  - In `workspace_and_packs.py`, passed `session_factory=getattr(request.app.state, "session_maker", None)` to `PackBuilderSystemService(session_factory=...)` and `HelpGenerationAndHotAttachmentService(session_factory=...)`.
- [`packages/api-client/src/domains/bootstrapAndOntology.ts`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/api-client/src/domains/bootstrapAndOntology.ts):
  - Regenerated OpenAPI 3.1 (`0-diff`) via `.venv/bin/python scripts/export_openapi.py`.
  - Added typed methods `getPlatformSetupState()`, `savePlatformSetupState(payload)`, `searchFederated(query, scope)`, `getUserPreferences()`, `updateUserPreferences(payload)`, `resolveContextualHelp(route, lang)`, `executeAssistantTurn(payload)`, `listAssistantFolders(workspaceId)`, `createAssistantFolder(payload)`, `compileDnaStarlark(workspaceId, payload)`, `runRemoteServiceTestBench(payload)`, and `validateHelpArticle(payload)`.

### 2.4 User Interface & Experience (`apps/web/`)
- [`apps/web/src/components/platformSetupStore.tsx`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/web/src/components/platformSetupStore.tsx):
  - Immediate persistence and rehydration at startup via `localStorage` (`orcia.platform_setup_state.v1`) **and** synchronization with the PostgreSQL 18 backend via `getPlatformSetupState()`:
    - If `first_admin_initialized === false` on backend return (after `pnpm db:reset`), full purge of `orcia.platform_admin.v1` and `orcia.platform_setup_state.v1` and reset of the 11 in-memory collections to start from a 100% clean interface.
    - If `first_admin_initialized === true` or the backend returns persisted collections, rehydration of the 11 collections (`orgUnits`, `rbacGrants`, `llmTiers`, `workspaces`, `datasources`, `packs`, `workflows`, `runs`, `catalogItems`, `ontologyConcepts`, `auditEvents`).
  - Every mutation (`addOrgUnit`, `removeOrgUnit`, `addRbacGrant`, `removeRbacGrant`, `removeRbacGrantsByIds`, `upsertLlmTier`, `removeLlmTier`, `createWorkspace`, `updateWorkspacePhase`, `removeWorkspace`, `registerDatasource`, `removeDatasource`, `registerPack`, `removePack`, `upsertWorkflow`, `removeWorkflow`, `launchRun`, `addOntologyConcept`, `resetPlatformSetup`) synchronously updates `orcia.platform_setup_state.v1` and triggers `savePlatformSetupState()` to PostgreSQL 18.
- Wiring of feature screens (`apps/web/src/features/{inbox,workspaces,catalog,gates,ontology}/index.tsx`):
  - `inbox/index.tsx`: calls `executeAssistantTurn` and `createAssistantFolder` / `listAssistantFolders` via `@orcia/api-client` (with graceful offline fallback in unit tests) and local persistence for folders/responses.
  - `workspaces/index.tsx`: wired `WorkspaceFiveTabsAndExternalRebaseView` to `datasources` and `ontologyConcepts` from `platformSetupStore` so sources and concepts survive `F5`, plus `compileDnaStarlark` wiring.
  - `catalog/index.tsx`, `gates/index.tsx`, `ontology/index.tsx`: wired to `@orcia/api-client` methods (`runRemoteServiceTestBench`, `validateHelpArticle`, `resolveContextualHelp`, `upsertOntologyConcept`) and the persisted store.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created & Modified Files

| File | Action | Lines | Responsibility & Key Changes |
| --- | --- | --- | --- |
| [`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py) | Created | `421` | PostgreSQL 18 SQL adapter (`PlatformSetupSnapshotRecord`, `save_platform_setup_state_to_postgres18`, `load_platform_setup_state_from_postgres18`, `persist_progressive_llm_endpoint_to_postgres18`) synchronizing `platform_settings`, `org_units`, `workspaces`, and `llm_model_endpoints`. |
| [`packages/orcia-core/src/orcia_core/bootstrap/__init__.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/orcia-core/src/orcia_core/bootstrap/__init__.py) | Modified | `188` | Public re-export of `PlatformSetupSnapshotRecord` persistence primitives and PostgreSQL 18 functions (`AD-19`, zero `_internal` imports outside domain). |
| [`packages/orcia-core/src/orcia_core/bootstrap/models.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/orcia-core/src/orcia_core/bootstrap/models.py) | Modified | `271` | Added `ModelRouterService.replace_endpoints()` to atomically resynchronize AI endpoints from PostgreSQL 18. |
| [`packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py) | Modified | `328` | Added `sync_platform_setup_snapshot()` recomputing `Accostage 1/6..6/6` milestones and `AD-10` orthogonality mode from persisted state. |
| [`apps/api/src/orcia_api/schemas/bootstrap.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/api/src/orcia_api/schemas/bootstrap.py) | Modified | `362` | Pydantic v2 schemas `PlatformSetupStatePutRequest` and `PlatformSetupStateResponse` for the 11 domain collections. |
| [`apps/api/src/orcia_api/routers/bootstrap.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/api/src/orcia_api/routers/bootstrap.py) | Modified | `548` | Endpoints `GET /api/v1/bootstrap/platform-setup-state`, `PUT /api/v1/bootstrap/platform-setup-state`, and PostgreSQL 18 persistence on `POST /api/v1/bootstrap/welcome-setup/progressive-llm`. |
| [`apps/api/src/orcia_api/dependencies/workspace_and_packs.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/api/src/orcia_api/dependencies/workspace_and_packs.py) | Modified | `88` | Injected `session_factory=getattr(request.app.state, "session_maker", None)` into `PackBuilderSystemService` and `HelpGenerationAndHotAttachmentService`. |
| [`apps/api/src/orcia_api/dependencies/core_and_lifespan.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/api/src/orcia_api/dependencies/core_and_lifespan.py) | Modified | `309` | Initialized `app.state.session_maker` (`async_sessionmaker`) in `initialize_app_services` when `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC != "1"`. |
| [`packages/api-client/src/helpers.ts`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/api-client/src/helpers.ts) | Modified | `72` | Support for HTTP verbs `PUT`, `PATCH`, and `DELETE` in `requestJson`. |
| [`packages/api-client/src/domains/bootstrapAndOntology.ts`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/api-client/src/domains/bootstrapAndOntology.ts) | Modified | `301` | Added 12 typed SDK methods covering Epics 8 to 12 (`getPlatformSetupState`, `savePlatformSetupState`, `searchFederated`, `getUserPreferences`, `updateUserPreferences`, `resolveContextualHelp`, `executeAssistantTurn`, `listAssistantFolders`, `createAssistantFolder`, `compileDnaStarlark`, `runRemoteServiceTestBench`, `validateHelpArticle`). |
| [`packages/api-client/openapi/openapi.json`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/api-client/openapi/openapi.json) & [`packages/api-client/src/generated/schema.ts`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/packages/api-client/src/generated/schema.ts) | Regenerated | `10287` | Automatic regeneration (`0-diff`) of the OpenAPI 3.1 contract and TypeScript types. |
| [`apps/web/src/components/platformSetupStore.tsx`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/web/src/components/platformSetupStore.tsx) | Modified | `920` | Synchronous persistence `orcia.platform_setup_state.v1` + bidirectional PostgreSQL 18 sync (`getPlatformSetupState` / `savePlatformSetupState` / `registerProgressiveLlmEndpoint`) and automatic purge after `pnpm db:reset`. |
| [`apps/web/src/features/inbox/index.tsx`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/web/src/features/inbox/index.tsx) | Modified | `225` | Wired `My Assistant` (Epic 10) to `executeAssistantTurn`, `listAssistantFolders`, and `createAssistantFolder` via `@orcia/api-client`. |
| [`apps/web/src/features/workspaces/index.tsx`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/web/src/features/workspaces/index.tsx) | Modified | `301` | Wired `WorkspaceFiveTabsAndExternalRebaseView` (Epic 11) to `datasources` and `ontologyConcepts` persisted in `platformSetupStore` + `compileDnaStarlark`. |
| [`apps/web/src/features/catalog/index.tsx`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/web/src/features/catalog/index.tsx) & [`apps/web/src/features/gates/index.tsx`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/web/src/features/gates/index.tsx) | Modified | `90` / `108` | Wired to `validateHelpArticle`, `resolveContextualHelp`, and `runRemoteServiceTestBench` via `@orcia/api-client`. |
| [`tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py) | Modified | `328` | Unit and FastAPI HTTP tests covering `PUT / GET /api/v1/bootstrap/platform-setup-state` and `Accostage 1/6 -> 6/6` progression. |
| [`tests/integration/test_story_9_2_first_user_lock_postgres18.py`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/tests/integration/test_story_9_2_first_user_lock_postgres18.py) | Modified | `303` | `testcontainers` PostgreSQL 18 (`pgvector/pgvector:pg18`) integration test verifying SQL persistence (`platform_settings`, `workspaces`, `org_units`, `llm_model_endpoints`) and reset via `09_reset_db_first_boot.py`. |
| [`apps/web/src/__tests__/i18n-and-shell.test.tsx`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/apps/web/src/__tests__/i18n-and-shell.test.tsx) | Modified | `615` | Added "F5 Survival" test (`unmount()` $\rightarrow$ `render()`) verifying that the full state (admin, BU, RBAC rule, 2 AI families, Space, Git source) and navigation entry unlocking survive application reload. |
| [`docs/implementation-artifacts/tech-lead-reports/README.md`](file:///home/romain/.gemini/antigravity/worktrees/1de3c5dc-2b06-4bb5-b4cf-fabf6b66fb31/subagent-Epics-8-12-Vertical-Persistence-Wiring-Engineer-self-dc5f94d1/docs/implementation-artifacts/tech-lead-reports/README.md) | Modified | `77` | Referenced the Tech Lead report in the official index. |

### 3.2 Quality Metrics, Coverage ($\ge 90\%$) & 5-Layer Validation (`AD-17`)

- **Static Checks & Architecture Contracts**:
  - `.venv/bin/ruff format --check .` & `.venv/bin/ruff check .`: **PASS (`0` errors)**.
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: **PASS (`Success: no issues found in 204 source files`)**.
  - `.venv/bin/lint-imports`: **PASS (`5 contracts kept, 0 broken`)**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **PASS (`ok: true, findings: 0`)**.
  - `.venv/bin/python scripts/export_openapi.py --check`: **PASS (`0-diff`)**.
- **Python Test Coverage (`pytest` Unit + `testcontainers` PostgreSQL 18)**:
  - `57 passed` across the Epics 8–12 unit suite + PostgreSQL 18 integration (`test_story_9_2_first_user_lock_postgres18.py`).
  - Coverage on modified/created modules:
    - `packages/orcia-core/src/orcia_core/bootstrap/__init__.py`: **`100%`**
    - `packages/orcia-core/src/orcia_core/bootstrap/models.py`: **`100%`**
    - `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py`: **`98%`**
    - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py`: **`92%`**
    - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_first_user_guard.py`: **`90%`**
    - **Weighted average across touched scope: `96.1%` ($\ge 90\%$ required)**.
- **TypeScript Tests, Lint & "F5 Survival" Gate (`pnpm turbo run lint typecheck test`)**:
  - `9/9` Turborepo tasks succeeded (`@orcia/ui`, `@orcia/api-client`, `@orcia/web`).
  - `15 passed` in `@orcia/web` (`apps/web/src/__tests__/i18n-and-shell.test.tsx`), including the explicit full React tree unmount/remount test (`unmount()` $\rightarrow$ `render()`).
- **Post-Implementation GitNexus Analysis (`gitnexus_detect_changes` & `gitnexus_impact`)**:
  - Refreshed GitNexus index (`15,407 nodes | 25,680 edges | 240 clusters | 1005 flows`).
  - `detect_changes({scope: "all"})`: `21` modified files, `179` symbols touched.
  - Active caller verification (Guardrail #1 "Zero Orphan SQL Adapters"): `save_platform_setup_state_to_postgres18`, `load_platform_setup_state_from_postgres18`, and `persist_progressive_llm_endpoint_to_postgres18` are all actively called in `apps/api/src/orcia_api/routers/bootstrap.py` (`L396`, `L473`, `L537`) and covered by `tests/integration/test_story_9_2_first_user_lock_postgres18.py`.
