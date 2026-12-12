# 2026-11-05 — Complete Management, Creation, 1-Click Attachment & Execution of Skills (`Skills`) and Agents (`Agents`) in `🤖 My Agents`

> **File Naming Convention (Mandatory — to be created BEFORE any code modification)** :
> - Adjustment request, fix, or out-of-Story enhancement: `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-{short-description}-tech-lead-report.md`
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date** : 2026-11-05
- **Story / Sprint Key** : `2026-11-05-gestion-creation-et-execution-agents-et-competences-skills` (`Post-Epic 12 — Functional & User-Centered UX Enhancement`)
- **Author / Context** : End-to-end implementation (`UI @orcia/ui & apps/web` $\rightarrow$ `SDK @orcia/api-client` $\rightarrow$ `FastAPI Router apps/api` $\rightarrow$ `orcia_core Kernel & PostgreSQL 18 SQL Persistence`) of the creation, 1-click attachment, and direct execution/testing of **Skills (`Skills`)** and **Agents (`Agents`)** in the **`🤖 My Agents`** screen (`/agents` / `/catalog`), structured into 3 clear sub-views free of technical jargon (`🤖 My Agents`, `🛠️ Skills`, `🔌 External Connections`). Covers `FR-11`, `FR-20`, `FR-21`, `FR-28`, `AD-16`, `AD-17`, `AD-19`, `UX-DR1` to `UX-DR16`.
- **Associated Commits** : `pending`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Business & UX Opportunity** : The **`🤖 My Agents`** screen (`/agents` and `/catalog`, rendered by [`CatalogFeaturePanel`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/catalog/index.tsx)) previously exposed only the low-level Federated Catalog explorer (`CatalogExplorerPanel`) and the remote services test bench (`RemoteServiceTestBenchAndMcpExposureView`). A business user, Tech Lead, or administrator lacked a clear, direct interface to:
  1. **Create and manage their own reusable Skills (`Skills`)** (Name, Business Objective, Expected Parameters, Execution Instructions / Method, Expected Output Format), **test them in 1 click** on a concrete case, and see how to invoke them via `/skill-name` in `My Assistant`;
  2. **Create and manage their own Agents (`Agents`)** (Name, Business Role / Mission, Instructions, Desired Thinking Level `simple | medium | complex | auto`), **check/attach in 1 click the Skills (`Skills`)** each Agent is allowed to mobilize, and **execute/test the Agent in 1 click** on a concrete request while viewing its response and the mobilized skills;
  3. **Maintain seamless access to `🔌 External Connections`** (MCP/A2A test bench) in a dedicated 3rd tab.
- **Expected vs. Current Behavior** :
  - **Zero internal implementation jargon** : All FR/EN labels must speak the user's language (*"Skill"*, *"Agent role and mission"*, *"Test now"*, *"Associated skills"*), without ever exposing `catalog_items`, `CAS SHA-256`, `Palier 1b`, `SkillStepExecutor`, `DBOS`, or any NFR metrics in milliseconds.
  - **Zero dummy data at startup (Day 0)** : On first launch, the list of Agents and Skills starts empty (`0` dummy agents, `0` dummy skills) with a welcoming empty state and a clear action button.
  - **End-to-end persistence & `F5` survival** : Every creation, update, skill attachment, or deletion is persisted in PostgreSQL 18 (`catalog_items` with `resource_type IN ('agent', 'skill')`, `item_type IN ('USER_AGENT', 'USER_SKILL')`, and `metadata_jsonb` + clean in-memory fallback when no DB is attached) and synchronized on the frontend (`GET /api/v1/agents-and-skills` + `localStorage` cache `orcia.agents_and_skills.v1`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)** :
  - `gitnexus_query({repo: "/home/romain/Documents/Projects/ORCIA", search_query: "CatalogFeaturePanel agents skills catalog_items step_executors"})` : identifies the `CatalogFeaturePanel -> CatalogExplorerPanel` and `SkillStepExecutor -> evaluate_deterministic_gate` flows.
  - `gitnexus_context({repo: "/home/romain/Documents/Projects/ORCIA", name: "CatalogFeaturePanel"})` : `CatalogFeaturePanel` (`apps/web/src/features/catalog/index.tsx:L10-90`) is called only by `ModuleWorkspaceView` (`apps/web/src/components/ModuleWorkspaceView.tsx`) and invokes `CatalogExplorerPanel` and `RemoteServiceTestBenchAndMcpExposureView`.
  - `gitnexus_impact({repo: "/home/romain/Documents/Projects/ORCIA", target: "CatalogFeaturePanel", direction: "upstream"})` : `impactedCount: 1` (`ModuleWorkspaceView`), `risk: LOW`.
  - `gitnexus_impact({repo: "/home/romain/Documents/Projects/ORCIA", target: "FederatedCatalogService", direction: "upstream"})` : `impactedCount: 4` (`orcia_core/catalog/__init__.py`, `orcia_core/bootstrap/__init__.py`, `orcia_core/bootstrap/engine.py`, `orcia_core/bootstrap/project_and_skill_bootstrap.py`), `risk: LOW`.
- **Exploration & Key Figures (Database / Containers / Benchmark)** :
  - The `catalog_items` table (created by `0003_story_1_3` and extended by `0023_story_9_5` with `item_type VARCHAR(64)` and `metadata_jsonb JSONB`) natively accepts `resource_type IN ('workflow', 'agent', 'skill', 'template', 'datasource')` and `visibility_scope IN ('DRAFT', 'SHARED_WORKSPACE', 'SHARED_TEAM', 'SHARED_BU', 'PENDING_APPROVAL', 'PUBLISHED_ORG')`.
  - The `09_reset_db_first_boot.py` script already clears `catalog_items` during a `pnpm db:reset`, guaranteeing Day 0 ground truth (`0` agents and `0` skills after reset).
- **Factorization Opportunities & Mitigating Emerging Technical Debt** :
  - Creation of a dedicated domain service `AgentsAndSkillsManagementService` in `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py` (< 320 lines) + PostgreSQL 18 async SQL adapter in `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_agents_and_skills.py` (< 250 lines) reusing `LLMPort` (`DeterministicCassetteLLM` by default) and `SHA-256` fingerprinting from `orcia_core.catalog`.
  - Creation of the `@orcia/ui` component `AgentsAndSkillsManagerView` in `packages/ui/src/components/AgentsAndSkillsManagerView.tsx` (< 340 lines), 100% driven by FR/EN `labels`, zero hardcoded hex colors, compliant with `tokens.css`.
  - Preservation in `apps/web/src/features/catalog/index.tsx` of existing components and `data-testid` attributes (`catalog-explorer-panel`, `remote-service-test-bench`) to guarantee zero regression on existing test suites.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No new Alembic migration is required: the `catalog_items` table from revisions `0003_story_1_3` and `0023_story_9_5` already includes:
  - `id UUID PRIMARY KEY` (`UUIDv7`), `resource_id VARCHAR(128) UNIQUE`, `uri TEXT`, `title VARCHAR(255)`, `description TEXT`, `resource_type VARCHAR(32)` (`'agent' | 'skill'`), `source_format VARCHAR(32)` (`'ORCIA'`), `version VARCHAR(64)`, `sha256 VARCHAR(64)`, `cas_key VARCHAR(128)`, `visibility_scope VARCHAR(32)` (`'SHARED_WORKSPACE'`), `owner_org_unit_id UUID`, `item_type VARCHAR(64)` (`'USER_AGENT' | 'USER_SKILL'`), and `metadata_jsonb JSONB` (storing parameters, instructions, output format, thinking level, and attached `skill_ids`).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py` :
  - Immutable entities `ManagedSkillRecord`, `ManagedAgentRecord`, `SkillExecutionOutcome`, `AgentExecutionOutcome`.
  - `AgentsAndSkillsManagementService` starting empty (`0` skills, `0` agents at Day 0):
    - `list_state()` : returns `(agents, skills)`.
    - `upsert_skill(...)` : creates or updates a Skill (`slug`, `command_handle` `/slug`, `name`, `objective`, `input_parameters`, `instructions`, `expected_output_format`).
    - `delete_skill(skill_id)` : deletes the Skill and automatically removes `skill_id` from all referencing `ManagedAgentRecord.skill_ids`.
    - `execute_skill(skill_id, input_text, parameters)` : deterministically and structurally executes the Skill by applying its instructions, parameters, and expected output format.
    - `upsert_agent(...)` : creates or updates an Agent (`slug`, `handle` `@slug`, `name`, `role_mission`, `instructions`, `thinking_level`, `skill_ids` filtered against existing skills).
    - `set_agent_skills(agent_id, skill_ids)` : attaches/detaches an Agent's Skills in 1 click.
    - `delete_agent(agent_id)` : deletes an Agent.
    - `execute_agent(agent_id, prompt)` : executes each relevant attached Skill then invokes `LLMPort` (`DeterministicCassetteLLM`) with the Agent's role and mobilized skill results, returning the synthetic response and the `invoked_skills` trace.
- `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_agents_and_skills.py` :
  - Asynchronous PostgreSQL 18 adapter (`load_agents_and_skills_from_postgres18`, `persist_skill_to_postgres18`, `delete_skill_from_postgres18`, `persist_agent_to_postgres18`, `delete_agent_from_postgres18`) persisting into `catalog_items` (`item_type IN ('USER_SKILL', 'USER_AGENT')`) with idempotent creation of the root `org_unit` `orcia-root` if needed.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/agents_and_skills.py` :
  - Strict Pydantic v2 schemas: `SkillItemResponse`, `UpsertSkillRequest`, `ExecuteSkillRequest`, `ExecuteSkillResponse`, `AgentItemResponse`, `UpsertAgentRequest`, `UpdateAgentSkillsRequest`, `ExecuteAgentRequest`, `ExecuteAgentResponse`, `AgentsAndSkillsListResponse`, `DeleteResourceResponse`.
- `apps/api/src/orcia_api/routers/agents_and_skills.py` (registered in `apps/api/src/orcia_api/main.py` and `dependencies/workspace_and_packs.py`) :
  - `GET /api/v1/agents-and-skills`
  - `POST /api/v1/agents-and-skills/skills`
  - `DELETE /api/v1/agents-and-skills/skills/{skill_id}`
  - `POST /api/v1/agents-and-skills/skills/{skill_id}/execute`
  - `POST /api/v1/agents-and-skills/agents`
  - `PATCH /api/v1/agents-and-skills/agents/{agent_id}/skills`
  - `DELETE /api/v1/agents-and-skills/agents/{agent_id}`
  - `POST /api/v1/agents-and-skills/agents/{agent_id}/execute`
- `packages/api-client/src/domains/agentsAndSkills.ts` & `packages/api-client/src/index.ts` :
  - Typed client `createAgentsAndSkillsDomainClient` exposed in `createOrciaApiClient` and OpenAPI 3.1 regeneration (`scripts/export_openapi.py` with `agents_and_skills` shard).

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
- `packages/ui/src/components/AgentsAndSkillsManagerView.tsx` (exported in `packages/ui/src/index.ts`) :
  - 3-sub-view navigation bar:
    1. `🤖 My Agents` (`agents-subview-tab-agents`) : welcoming Day 0 empty state, Agent creation form (Name, Business Role / Mission, Instructions, Thinking Level, Associated Skills checkboxes), Agent cards with 1-click attach/detach checkboxes and 1-click "Test now" panel displaying the response and mobilized skills.
    2. `🛠️ Skills` (`agents-subview-tab-skills`) : welcoming Day 0 empty state, usage callout (`/skill-name` in `My Assistant` or attachment to Agents and Processes), Skill creation form (Name, Business Objective, Expected Parameters, Execution Instructions / Method, Expected Output Format), Skill cards with 1-click "Test now" button and clean deletion.
    3. `🔌 External Connections` (`agents-subview-tab-connections`) : displays the external services test bench (`children` / `RemoteServiceTestBenchAndMcpExposureView`).
- `apps/web/src/features/catalog/index.tsx` & `apps/web/src/components/ShellContainer.tsx` :
  - Mounting `AgentsAndSkillsManagerView` in `CatalogFeaturePanel` with on-load hydration via `GET /api/v1/agents-and-skills` and `localStorage` persistence (`orcia.agents_and_skills.v1`) for instant `F5` survival.
  - Unlocking the `🤖 My Agents` entry in the sidebar from startup so the user can create Skills and Agents at any time while preserving behavior expected by existing tests.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created or Modified Files

| File | Type | Role & Responsibility |
| :--- | :--- | :--- |
| [`packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py) | **Created** | Domain service `AgentsAndSkillsManagementService` + immutable entities (`ManagedSkillRecord`, `ManagedAgentRecord`, `SkillExecutionOutcome`, `AgentExecutionOutcome`, `InvokedSkillTraceItem`): creation, 1-click attachment (`set_agent_skills`), automatic detachment upon skill deletion, and deterministic 1-click execution (`DeterministicCassetteLLM`). |
| [`packages/orcia-core/src/orcia_core/orchestration/_internal/sql_agents_and_skills.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/_internal/sql_agents_and_skills.py) | **Created** | Asynchronous PostgreSQL 18 adapter (`load_agents_and_skills_from_postgres18`, `persist_skill_to_postgres18`, `persist_agent_to_postgres18`, `delete_skill_from_postgres18`, `delete_agent_from_postgres18`) storing `USER_SKILL` and `USER_AGENT` in `catalog_items`. |
| [`packages/orcia-core/src/orcia_core/orchestration/__init__.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/__init__.py) | **Modified** | Public re-export of `AgentsAndSkillsManagementService`, associated entities, and PostgreSQL 18 SQL persistence functions. |
| [`apps/api/src/orcia_api/schemas/agents_and_skills.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/schemas/agents_and_skills.py) | **Created** | Strict Pydantic v2 HTTP/OpenAPI 3.1 transport schemas (`SkillItemResponse`, `UpsertSkillRequest`, `ExecuteSkillRequest`, `ExecuteSkillResponse`, `AgentItemResponse`, `UpsertAgentRequest`, `UpdateAgentSkillsRequest`, `ExecuteAgentRequest`, `ExecuteAgentResponse`, `AgentsAndSkillsListResponse`, `DeleteSkillOrAgentResponse`). |
| [`apps/api/src/orcia_api/routers/agents_and_skills.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/agents_and_skills.py) | **Created** | FastAPI router `/api/v1/agents-and-skills` exposing the 8 REST endpoints (`GET`, `POST /skills`, `DELETE /skills/{id}`, `POST /skills/{id}/execute`, `POST /agents`, `PATCH /agents/{id}/skills`, `DELETE /agents/{id}`, `POST /agents/{id}/execute`) with `ERR_OBSERVER_MODE_READ_ONLY` (`403`) guard and PostgreSQL 18 synchronization. |
| [`apps/api/src/orcia_api/dependencies/workspace_and_packs.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/dependencies/workspace_and_packs.py) & [`apps/api/src/orcia_api/dependencies/__init__.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/dependencies/__init__.py) | **Modified** | Injection of `get_agents_and_skills_service` into the FastAPI Composition Root (`app.state.agents_and_skills_service`). |
| [`apps/api/src/orcia_api/main.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/main.py) & [`scripts/export_openapi.py`](file:///home/romain/Documents/Projects/ORCIA/scripts/export_openapi.py) | **Modified** | Mounting `agents_and_skills_router` and generating the 9th OpenAPI 3.1 shard `agents_and_skills.ts`. |
| [`packages/api-client/src/domains/agentsAndSkills.ts`](file:///home/romain/Documents/Projects/ORCIA/packages/api-client/src/domains/agentsAndSkills.ts), [`packages/api-client/src/helpers.ts`](file:///home/romain/Documents/Projects/ORCIA/packages/api-client/src/helpers.ts) & [`packages/api-client/src/index.ts`](file:///home/romain/Documents/Projects/ORCIA/packages/api-client/src/index.ts) | **Created / Modified** | Typed SDK client `createAgentsAndSkillsDomainClient` (`listAgentsAndSkills`, `upsertSkill`, `deleteSkill`, `executeSkill`, `upsertAgent`, `updateAgentSkills`, `deleteAgent`, `executeAgent`) and support for `PUT`, `PATCH`, `DELETE` HTTP methods in `requestJson`. |
| [`packages/ui/src/components/AgentsAndSkillsManagerView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/components/AgentsAndSkillsManagerView.tsx) & [`packages/ui/src/index.ts`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/index.ts) | **Created / Modified** | Direction C `@orcia/ui` Design System component with 3 sub-views (`🤖 My Agents`, `🛠️ Skills`, `🔌 External Connections`), zero hardcoded hex colors, 100% driven by `labels`. |
| [`apps/web/src/i18n/locales/governance_and_packs_labels.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/i18n/locales/governance_and_packs_labels.ts) | **Modified** | Bilingual FR/EN `agentsAndSkillsManager` section (100% recursive key parity, zero internal technical jargon). |
| [`apps/web/src/features/catalog/index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/catalog/index.tsx) | **Modified** | Mounting `AgentsAndSkillsManagerView` on `/agents` and `/catalog` with hydration via `@orcia/api-client`, `localStorage` persistence (`orcia.agents_and_skills.v1`) for `F5` survival, and preservation of existing panels (`CatalogExplorerPanel`, `RemoteServiceTestBenchAndMcpExposureView`). |
| [`tests/unit/test_agents_and_skills_router_and_service.py`](file:///home/romain/Documents/Projects/ORCIA/tests/unit/test_agents_and_skills_router_and_service.py), [`packages/ui/src/__tests__/agents-and-skills.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/__tests__/agents-and-skills.test.tsx) & [`apps/web/src/__tests__/i18n-and-shell.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/i18n-and-shell.test.tsx) | **Created / Modified** | Python unit test suites, FastAPI HTTP contracts, PostgreSQL 18 SQL adapter tests, `@orcia/ui` component tests, and frontend `F5` survival integration test (`unmount()` + `render()`). |

### 3.2 Metrics & 5-Layer Test Validation (`AD-17`)

- **Layer 1 — Static Quality, Architecture & Contracts** :
  - `ruff check .` & `ruff format --check .` : **PASS** (`0` errors across `501` files).
  - `mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker` : **PASS** (`0` errors across `207` source files).
  - `lint-imports` (`AD-19`) : **PASS** (`5` hexagonal architecture contracts kept, `0` broken).
  - `scripts/export_openapi.py --check` : **PASS** (`0-diff` on `openapi.json` and the `9` generated shards).
  - `lint_spine.py` : **PASS** (`total_findings: 0`).
  - `pnpm turbo run lint typecheck` : **PASS** (`@orcia/api-client`, `@orcia/ui`, `@orcia/web`, isolation of the 8 `features/<domain>/` modules verified).
- **Layer 2 — PostgreSQL 18 SQL Persistence & Zero Orphan Adapter Guard** :
  - `test_agents_and_skills_postgres18_sql_adapter_queries` : **PASS** (verification of `INSERT INTO catalog_items ... ON CONFLICT (resource_id) DO UPDATE` upsert, `SELECT` query filtered on `USER_SKILL` / `USER_AGENT`, automatic `skill_ids` detachment on skill `DELETE`, and agent deletion).
  - All functions in `sql_agents_and_skills.py` are actively called by `apps/api/src/orcia_api/routers/agents_and_skills.py`.
- **Layer 3 — FastAPI HTTP Contract & RBAC (`RFC 9457 Problem Details`)** :
  - `test_agents_and_skills_fastapi_router_contract` : **PASS** (empty Day 0 initial state `{"agents": [], "skills": []}`, `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection in observer mode, 1-click creation and execution of a Skill and an Agent, modification of attached skills via `PATCH`, automatic detachment upon skill deletion).
- **Layer 4 — `@orcia/ui` Design System Component Tests** :
  - `packages/ui/src/__tests__/agents-and-skills.test.tsx` & `ui-isolation.test.ts` : **PASS** (`14` test files, `44` passing tests).
- **Layer 5 — `@orcia/web` SPA Integration, FR/EN `i18n` Parity & "F5 Survival" Gate** :
  - `apps/web/src/__tests__/i18n-and-shell.test.tsx` : **PASS** (`15/15` passing tests, including creating a Skill, testing it in 1 click, creating an Agent with an attached skill, executing it in 1 click, then `unmount()` + `render()` on `/agents` proving complete state survival across an `F5` refresh).
