# 2026-11-08 — Complete Overhaul of the "My Agents, Skills & MCP Servers" Screen (`EXPERIENCE.md` §2.2 & Principle M)

> **File Naming Convention (Mandatory — created BEFORE any code change)**:
> - `docs/implementation-artifacts/tech-lead-reports/2026-11-08-refonte-complete-ecran-agents-skills-et-mcp-tech-lead-report.md`

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-refonte-complete-ecran-agents-skills-et-mcp` (`Cross-Cutting UX/UI Adjustment Direction C + Hexagonal Core`)
- **Capability(ies)**: `CAP-091` (`FR-36` — Complete overhaul of the Agents, Skills, and MCP screen, complementing `CAP-090` and `CAP-082`)
- **Classification**: `feature` + `ux`
- **Author / Context**: Complete overhaul of the `My Agents` screen (`/agents`, `CatalogFeaturePanel` & `@orcia/ui`) following the critical review with Sally (`UX Designer`) and Winston (`System Architect`). Starts from the fundamental business need for agents in ORCIA (`FR-1`, `FR-3`, `FR-10`, `FR-11`, `FR-36`, `AD-6`, `AD-12`, `AD-14`, `AD-15`, `AD-21`, `EXPERIENCE.md` §2.2, `DESIGN.md` Principle C / Principle M).
- **Dedicated branch**: `feat/agents-skills-mcp-screen-overhaul`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Diagnosis of the previous screen (`AgentsAndSkillsManagerView`)**:
  1. **Creation form permanently open at the top of the page** (`isCreateAgentOpen = true`, `isCreateSkillOpen = true`), in direct violation of **Principle C of `DESIGN.md`** (*"entity creation exclusively via a dedicated Modal on clicking `+ New Agent`, never a giant form permanently open on a list screen"*).
  2. **$N \times M$ visual overload on every agent card**: all workspace skills (`Skills`) were rendered as checkboxes (`checkbox`) directly on each card in the list, and a "mini-chat" input field was duplicated on each card even though daily conversational usage happens in **`My Assistant`** (`@agent`) and process execution in **`My Processes`**.
  3. **Lack of governance for resources from Business Packs (`Pack`)**: an artificial button to load Business Pack Agents & Skills cluttered the filter bar (instead of automatically exposing active Workspace Pack agents/skills), and Pack agent cards showed a destructive `Delete` button instead of protecting Pack resources (`ERR_PACK_RESOURCE_IMMUTABLE` — only toggleable on the Workspace or duplicable/customizable).
  4. **Missing pinned Card #1 `Workspace Assistant` and missing 3rd tab `Tool Servers & MCP`**: yet required by `EXPERIENCE.md` §2.2 (`Pinned Card #1 Workspace Assistant`, tabs `Agents (@)` | `Skills (/skills)` | `Tool Servers & MCP` with the 4-step Test Bench and MCP exposure to IDEs).
- **Validated target behavior (Sally & Winston)**:
  1. **3-tab visible structure**: `Agents (@)` | `Skills (/skills)` | `Tool Servers & MCP` + Search and filter pills (`All`, `Business Packs`, `Team / Workspace`, `Private`) with no spurious manual pack-loading button.
  2. **Pinned Card #1 `Workspace Assistant` (`@assistant`)**: always shown at the top of the `Agents (@)` tab, presenting the Workspace's default orchestrator with its quick actions (`Open My Assistant`, `Assistant Settings`, `Expose via MCP` with 1-click IDE config copy).
  3. **Clean Agent and Skill cards (Hick's Law)**:
     - Display at a glance (< 2s): Name, 1-click copyable `@handle` (or `/command`), origin badge (`Business Pack`, `Team`, `Private`, `Remote MCP/A2A`), status badge (`Active in workspace` / `Disabled in workspace`), thinking tier badge (`Fast`, `Balanced`, `Deep`, `Auto`), 1–2 line business mission, and **read-only attached skill pills** (`/architecture-review`, etc., without intrusive checkboxes).
     - **Clear actions on each card**:
       - Primary action: **`Use in My Assistant`** (pre-fills `@handle ` and opens `My Assistant`).
       - Secondary action: **`Configure & Test`** (opens the agent or skill's **Inspection, Editing & Dry-Run Sandbox Modal**).
       - Origin-based governance:
         - For an agent/skill **from a Business Pack (`PACK`)**: **no `Delete` button**; buttons **`Duplicate & Customize`** (creates an editable copy/override in the Workspace) and **`Disable in workspace` / `Enable in workspace`**.
         - For an agent/skill **created by the user or team (`PRIVATE` / `TEAM`)**: full editing, visibility toggle (`Private` $\leftrightarrow$ `Team`), duplication, and deletion.
  4. **Creation, Editing, and `Dry-Run` Sandbox in a Dedicated Modal**:
     - Clicking **`+ New Agent`** or **`+ New Skill`** opens a **dedicated Modal** (closable via `Escape` or `Cancel`).
     - Clicking **`Configure & Test`** on a card opens the agent's (or skill's) **Modal / Detail Sheet** allowing the user to: (a) view/edit name, role, cognitive tier, visibility, full instructions, and attached skills, (b) configure MCP exposure (`Expose this agent via MCP`), and (c) execute a **Hot Run (`Dry-Run Sandbox`)** with trace of invoked skills and structured Markdown output.
  5. **Active and integrated 3rd tab `Tool Servers & MCP`**:
     - Directly embeds the **4-step Test Bench & Auto-Discovery** (`1. Network/TLS/Anti-SSRF`, `2. Authentication`, `3. tools/list discovery & Read-Only vs Staged Action qualification`, `4. Hot Dry-Run & FinOps telemetry`) as well as the **Governed MCP Exposure to External IDEs** panel (Cursor, VS Code, Claude Code, Antigravity) with 1-click IDE JSON snippet copy.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)**:
  - `AgentsAndSkillsManagementService` (`packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py`, **475 lines** $\rightarrow$ exceeded the `300–400` line threshold!): `impactedCount: 2` (`orchestration/__init__.py`, `sql_agents_and_skills.py`) + `apps/api/src/orcia_api/routers/agents_and_skills.py` (**370 lines**).
  - `AgentsAndSkillsManagerView` (`packages/ui/src/components/AgentsAndSkillsManagerView.tsx`, **332 lines**): `impactedCount: 16` (`CatalogFeaturePanel` in `apps/web/src/features/catalog/index.tsx` at `d=1`, `ModuleWorkspaceView` at `d=2`, TanStack Router routes `/agents` and `/catalog` at `d=3`).
  - `useManagedAgentsAndSkills` (`apps/web/src/features/catalog/useManagedAgentsAndSkills.ts`, **349 lines**).
- **Factorization Opportunities & Technical Debt Reduction (Splitting `< 350` lines)**:
  1. **Backend Core (`packages/orcia-core/src/orcia_core/orchestration/`)**:
     - Split `agents_and_skills_manager.py` (`475` lines) into:
       - `agents_and_skills_models.py` (`319` lines): immutable dataclasses (`ManagedSkillRecord`, `ManagedAgentRecord`, `SkillExecutionOutcome`, `InvokedSkillTraceItem`, `AgentExecutionOutcome`, types `AgentThinkingLevel`, `AgentSkillVisibilityScope`, `AgentKindType`, helpers `normalize_identifier_slug`, `compute_payload_sha256`).
       - `agents_and_skills_manager.py` (`319` lines): `AgentsAndSkillsManagementService` business service enriched with origin governance (`PRIVATE`, `TEAM`, `PACK`), per-workspace activation state (`enabled_in_workspace: bool`), MCP exposure (`mcp_exposed: bool`), deletion guard for `PACK` resources (`ValidationDomainError`), and actions `duplicate_agent()`, `set_agent_enabled()`, and `set_agent_mcp_exposure()`.
  2. **UI Design System (`packages/ui/src/components/`)**:
     - Cleanly split the `My Agents` components so no file exceeds `320` lines:
       - `WorkspaceAssistantPinnedCard.tsx` (`73` lines): Pinned Card #1 `Workspace Assistant (@assistant)`.
       - `AgentStudioCardItem.tsx` (`283` lines): Clean specialized Agent card (read-only skill pills, origin/tier/MCP badges, actions `Use in My Assistant`, `Configure & Test`, `Duplicate & Customize`, `Enable/Disable` or `Delete`).
       - `SkillStudioCardItem.tsx` (`171` lines): Clean Skill (`/skill`) card with actions `Use in My Assistant`, `Configure & Test`, and `Delete` (outside `PACK` only).
       - `AgentDetailAndSandboxModal.tsx` (`262` lines): Unified modal for full editing, 1-click skill attachment, MCP exposure, and **Dry-Run Sandbox** of an Agent.
       - `SkillDetailAndSandboxModal.tsx` (`175` lines): Unified inspection and **Dry-Run Sandbox** modal for a Skill.
       - `AgentsAndSkillsManagerView.tsx` (`317` lines): Orchestrator of the 3 tabs (`My Agents`, `Skills`, `Tool Servers & MCP`), clean KPI counters (hidden when `total == 0`), filter pills, and modals.

---

## 2. Implementation Plan

### 2.1 Data Schema & PostgreSQL 18 Persistence (`sql_agents_and_skills.py`)
- No new table outside the 18 ERD tables (`ARCHITECTURE-SPINE.md`): persistence in `catalog_items` (`item_type IN ('USER_SKILL', 'USER_AGENT')`, `metadata_jsonb`) is enriched in a 100% backward-compatible way with fields `visibility_scope` (`PRIVATE | TEAM | PACK`), `source_pack_key`, `enabled_in_workspace` (`bool`), `mcp_exposed` (`bool`), `agent_kind` (`LOCAL | REMOTE_MCP_A2A`), and `remote_endpoint_url`.

### 2.2 Hexagonal Business Core (`packages/orcia-core/src/orcia_core/orchestration/`)
- Extraction of `agents_and_skills_models.py` and enrichment of `AgentsAndSkillsManagementService`:
  - Native support for `visibility_scope` (`PRIVATE | TEAM | PACK`), `source_pack_key`, `enabled_in_workspace`, `mcp_exposed`, `agent_kind` (`LOCAL | REMOTE_MCP_A2A`), `remote_endpoint_url`.
  - Hard protection against deleting an agent or skill of `PACK` origin (`delete_agent` / `delete_skill` raises `ValidationDomainError` if `visibility_scope == "PACK"`).
  - Methods `duplicate_agent(agent_id, new_name=..., visibility_scope=...)` (allowing a Pack agent to be cloned as a customizable `TEAM` or `PRIVATE` agent), `set_agent_enabled(agent_id, enabled=...)`, and `set_agent_mcp_exposure(agent_id, mcp_exposed=...)`.

### 2.3 Backend API Layer & OpenAPI Contracts (`apps/api/` & `packages/api-client/`)
- Backward-compatible update of `apps/api/src/orcia_api/schemas/agents_and_skills.py` (`202` lines) and `apps/api/src/orcia_api/routers/agents_and_skills.py` (`328` lines):
  - Added optional fields with defaults (`visibility_scope`, `source_pack_key`, `enabled_in_workspace`, `mcp_exposed`, `agent_kind`, `remote_endpoint_url`) in `AgentItemResponse`, `UpsertAgentRequest`, `SkillItemResponse`, `UpsertSkillRequest`.
  - Added endpoints `POST /api/v1/agents-and-skills/agents/{agent_id}/duplicate` (`DuplicateAgentRequest`) and `PATCH /api/v1/agents-and-skills/agents/{agent_id}/governance` (`ToggleAgentGovernanceRequest`), `0-diff` regeneration of the OpenAPI 3.1 SDK (`scripts/export_openapi.py`), and wiring in `packages/api-client/src/domains/agentsAndSkills.ts`.

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
- Overhaul of `AgentsAndSkillsManagerView` and its subcomponents in `packages/ui`:
  - **Principle C-compliant header**: Title + intent sentence + **3 visible tabs** (`My Agents`, `Skills`, `Tool Servers & MCP`) + contextual primary button (`+ New Agent`, `+ New Skill`, `Test & Discover an MCP Server`).
  - **Clean 3-KPI counter strip** (`agents-kpi-strip`, displayed only when `agents.length + skills.length >= 1`, hidden when empty `total == 0`).
  - **Search bar & Filter pills** (`All`, `Business Packs`, `Team`, `Private`) — visual removal of the manual "Load Packs" button, since active Workspace Pack agents and skills are exposed automatically.
  - **Pinned Card #1 `Workspace Assistant`** (`WorkspaceAssistantPinnedCard.tsx`) at the top of the `Agents (@)` tab.
  - **Streamlined Agent and Skill cards** (`AgentStudioCardItem.tsx`, `SkillStudioCardItem.tsx`) + **dedicated Modals** (`role="dialog"`, `aria-modal="true"`, `Escape` / `Cancel` closing) for creation (`+ New Agent`, `+ New Skill`) and configuration/testing (`Configure & Test` $\rightarrow$ `AgentDetailAndSandboxModal.tsx`, `SkillDetailAndSandboxModal.tsx`).
  - **3rd tab `Tool Servers & MCP` visible and wired** to `RemoteServiceTestBenchAndMcpExposureView` in `CatalogFeaturePanel`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created and Modified Files

| File | Kind | Lines | Description of Changes |
| :--- | :--- | :---: | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_models.py` | **Created** | `319` | Extraction of types (`AgentThinkingLevel`, `AgentSkillVisibilityScope`, `AgentKindType`), immutable dataclasses (`ManagedSkillRecord`, `ManagedAgentRecord`, `SkillExecutionOutcome`, `InvokedSkillTraceItem`, `AgentExecutionOutcome`), and deterministic constructors. |
| `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py` | **Modified** | `319` | Split under `320` lines, hard protection of `PACK` resources against deletion (`ValidationDomainError`), and addition of `duplicate_agent()`, `set_agent_enabled()`, and `set_agent_mcp_exposure()`. |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_agents_and_skills.py` | **Modified** | `315` | PostgreSQL 18 serialization and hydration of `visibility_scope`, `source_pack_key`, `enabled_in_workspace`, `mcp_exposed`, `agent_kind`, and `remote_endpoint_url` in `catalog_items.metadata_jsonb`. |
| `apps/api/src/orcia_api/schemas/agents_and_skills.py` | **Modified** | `202` | Backward-compatible enrichment of Pydantic v2 schemas (`SkillItemResponse`, `AgentItemResponse`, `UpsertSkillRequest`, `UpsertAgentRequest`) and addition of `DuplicateAgentRequest` and `ToggleAgentGovernanceRequest`. |
| `apps/api/src/orcia_api/routers/agents_and_skills.py` | **Modified** | `328` | Added routes `POST /api/v1/agents-and-skills/agents/{agent_id}/duplicate` and `PATCH /api/v1/agents-and-skills/agents/{agent_id}/governance` with PostgreSQL 18 persistence. |
| `packages/api-client/src/domains/agentsAndSkills.ts` & `src/generated/*` | **Modified** | `120` | `0-diff` regeneration of the OpenAPI 3.1 contract (`DuplicateAgentRequest`, `ToggleAgentGovernanceRequest`) and addition of `duplicateAgent()` and `updateAgentGovernance()` in the typed `@orcia/api-client` SDK. |
| `packages/ui/src/components/WorkspaceAssistantPinnedCard.tsx` | **Created** | `73` | Pinned Card #1 `Workspace Assistant (@assistant)` with `Expose via MCP` toggle, `Assistant Settings` button, and `Open My Assistant` CTA. |
| `packages/ui/src/components/AgentDetailAndSandboxModal.tsx` | **Created** | `262` | Accessible modal (`role="dialog"`, `Escape`) for Agent inspection/editing, 1-click skill attachment, MCP exposure, and Hot-Run (`Dry-Run`) Sandbox. |
| `packages/ui/src/components/SkillDetailAndSandboxModal.tsx` | **Created** | `175` | Accessible modal (`role="dialog"`, `Escape`) for Skill (`/skill`) inspection and Hot-Run (`Dry-Run`) Sandbox. |
| `packages/ui/src/components/AgentAndSkillCreateForms.tsx` & `SkillCreateFormDrawer.tsx` | **Modified** | `245` / `250` | Direction C header with **3 visible tabs** (`My Agents`, `Skills`, `Tool Servers & MCP`), clean 3-KPI counter strip, and creation modals closed by default (`isCreateAgentOpen = false`, `isCreateSkillOpen = false`). |
| `packages/ui/src/components/AgentStudioCardItem.tsx` & `SkillStudioCardItem.tsx` | **Modified** | `283` / `171` | Clean cards (read-only skill pills, origin badges `Business Pack` / `Team` / `Private`, no `Delete` on `PACK`, buttons `Duplicate & Customize`, `Disable in workspace`, and `Configure & Test`). |
| `packages/ui/src/components/AgentsAndSkillsManagerView.tsx` | **Modified** | `317` | Orchestration of the 3 tabs, the pinned `WorkspaceAssistantPinnedCard`, creation/detail modals, and the `connectionsContent` panel. |
| `apps/web/src/features/catalog/useManagedAgentsAndSkills.ts` & `index.tsx` | **Modified** | `317` / `318` | Automatic loading of active Pack agents/skills, SDK wiring of `duplicateAgent` / `updateAgentGovernance`, and integration of the 4-step MCP Test Bench in the 3rd tab `Tool Servers & MCP`. |
| `tests/unit/test_agents_and_skills_router_and_service.py` & `packages/ui/src/__tests__/agents-and-skills.test.tsx` | **Modified** | `235` / `310` | Unit and integration tests covering `PACK` resource immutability (`422`), 1-click duplication, governance (`enabled_in_workspace`, `mcp_exposed`), accessible modals (`Escape`), pinned `@assistant` card, and the 3 visible tabs. |

### 3.2 Metrics, Validation of the 5 Layers (`AD-17`) & Guardrails
- **Python Quality & Typing**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **0 errors**.
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: **0 errors (`220` files checked)**.
  - `.venv/bin/lint-imports`: **5 contracts kept, 0 contracts broken**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **0 findings**.
- **Backend Tests & Capability Registry (`CAP-091`)**:
  - `test_agents_and_skills_router_and_service.py`, `test_codebase_architectural_anti_patterns_audit.py`, `test_capabilities_registry.py`: **100% PASS**.
  - `pnpm site:sync` & `pnpm site:check`: **OK (`CAP-091` verified)**.
- **Frontend Quality, Typing & Tests (`pnpm turbo run lint typecheck test`)**:
  - `@orcia/ui` (`29` test files, `agents-and-skills.test.tsx` `9/9`), `@orcia/api-client`, `@orcia/web` (`13` test files, `40/40` in `i18n-and-shell.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx` `4/4`): **9/9 Turborepo tasks PASS (`0` errors)**.
