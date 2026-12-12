# Tech Lead Analysis & Implementation Plan Report — Story 10.1

- **Story Key**: `10-1-gouvernance-personnalisation-4-niveaux-mon-assistant-mode-a-m`
- **Title**: 4-Level Governance & Customization of `Mon Assistant` (`🔒 AssistantHarness` Boundaries, Mode A 3-Tab Quick Form & Mode B Visual Studio)
- **Epic**: Epic 10 — All-in-One `Mon Assistant` (EXAMPLE Style)
- **Date**: 2026-10-31
- **Author**: Antigravity (Tech Lead / Senior Dev ORCIA)
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Business Context & Problem Statement
In ORCIA, **`Mon Assistant`** is the output of the 5-node directed system workflow `orcia://system/workflows/assistant-agent` executed inside the immutable Python security boundaries **`🔒 AssistantHarness`** (`AD-15`). **Story 10.1** enables users and team leads to customize `Mon Assistant` according to their permissions across **4 levels** (`USER`, `WORKSPACE`, `TEAM`, `PLATFORM`):
- **Mode A (`Mon Assistant › ⚙ Réglages de l'assistant`)**: quick **3-tab** modal (`👤 Mes préférences (Couche 5 — USER)`, `📦 Réglages de l'Espace (Couche 4 — WORKSPACE)` with toggle `🔌 Exposer l'Assistant de l'Espace en MCP (/api/v1/mcp — outil assistant.ask)` governed by the Funnel Rule `Principle G` + `📋 Copier la config MCP` button, and `👁️ Assemblage complet (Lecture seule)` of the 5 active prompt layers);
- **Mode B (`☍ Personnaliser dans le Studio`)**: `@xyflow/react` visual editor framed by the locked `🔒 AssistantHarness` boundaries (Layer 1 Entry/Exit, returning `HTTP 422 ERR_IMMUTABLE_HARNESS_BOUNDARY` on any deletion or bypass attempt), saving a scoped override (`TEAM` or `WORKSPACE`) in `workspace_customization_overrides` with 1-click `↺ Réinitialiser à la configuration par défaut`.

### 1.2 GitNexus Impact Analysis (`repo: "ORCIA"`)
- `impact({target: "AssistantHarness", direction: "upstream", repo: "ORCIA"})`: **`LOW`** risk (`2` direct dependents: `orchestration/assistant_agent.py` and `orchestration/__init__.py`).
- To respect the file size limit (`<= 350` lines per file) and separation of concerns, we create a dedicated module `packages/orcia-core/src/orcia_core/orchestration/assistant_governance.py` rather than bloating `assistant_harness.py` (`307` lines) or `assistant_agent.py` (`484` lines).

### 1.3 Refactoring Opportunities & Technical Debt
- Reuse of the existing `workspace_customization_overrides` table (migration `0003`) with addition of an idempotent `UpsertSpec` `WORKSPACE_CUSTOMIZATION_OVERRIDES_UPSERT_SPEC` in `packages/orcia-core/src/orcia_core/bootstrap/seeder.py`.
- Addition of RFC 9457 errors `ImmutableHarnessBoundaryError` (`HTTP 422 ERR_IMMUTABLE_HARNESS_BOUNDARY`) and `FunnelRuleViolationError` (`HTTP 403 ERR_FUNNEL_RULE_VIOLATION`) in `packages/orcia-core/src/orcia_core/orchestration/errors.py`.

---

## 2. Implementation Plan

### 2.1 Database & Seeder (`packages/orcia-core/bootstrap/seeder.py`)
- Addition of `WORKSPACE_CUSTOMIZATION_OVERRIDES_UPSERT_SPEC` to idempotently persist `TEAM`, `WORKSPACE`, and `USER` overrides on `target_uri = 'orcia://system/workflows/assistant-agent'` in PostgreSQL 18.

### 2.2 Hexagonal Core (`packages/orcia-core/src/orcia_core/orchestration/assistant_governance.py`)
- `AssistantFourLevelGovernanceService`:
  - Management of the 4 customization levels (`PLATFORM`, `TEAM`, `WORKSPACE`, `USER`);
  - Mode A: read/write of `UserLayerPreferences` (`Couche 5 — USER`), `WorkspaceLayerSettings` (`Couche 4 — WORKSPACE`, restricted to `TEAM_LEAD` / `PLATFORM_ADMIN`, with Funnel Rule `Principle G` enforcement on `mcp_expose_assistant` and generation of the `📋 Copier la config MCP` snippet), and transparent assembly of the 5 layers (`1_CONSTITUTION`, `2_PACK_METIER`, `3_EQUIPE`, `4_ESPACE`, `5_UTILISATEUR`);
  - Mode B: Studio editing of the 5-node graph between the `ENTRY_BOUNDARY_HARNESS` and `EXIT_BOUNDARY_HARNESS` boundaries (returning `HTTP 422 ERR_IMMUTABLE_HARNESS_BOUNDARY` if a `🔒 AssistantHarness` boundary or locked core node is deleted, disabled, or bypassed), `▷ Tester` simulation without external writes, saving into `workspace_customization_overrides` (`TEAM` or `WORKSPACE`), and 1-click `↺ Réinitialiser`.

### 2.3 FastAPI Backend & OpenAPI Contracts (`apps/api/src/orcia_api/`)
- New router `apps/api/src/orcia_api/routers/epic10_assistant.py` and schemas in `apps/api/src/orcia_api/schemas/orchestration.py`:
  - `GET /api/v1/assistant/governance` (Mode A 3 tabs + Mode B graph + 5 assembled layers);
  - `PUT /api/v1/assistant/governance/mode-a/user` (Tab 1 `👤 Mes préférences`);
  - `PUT /api/v1/assistant/governance/mode-a/workspace` (Tab 2 `📦 Réglages de l'Espace` + `mcp_expose_assistant`);
  - `POST /api/v1/assistant/governance/mode-b/save` (Save Studio `TEAM` / `WORKSPACE` override with `ERR_IMMUTABLE_HARNESS_BOUNDARY` guard);
  - `POST /api/v1/assistant/governance/mode-b/reset` (`↺ Réinitialiser à la configuration par défaut`).

### 2.4 `@orcia/ui` SPA Interface (`packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx`)
- Unified component supporting the **Mode A (`⚙ Réglages de l'assistant`, 3 tabs)** modal and **Mode B (`☍ Personnaliser dans le Studio`, locked `🔒 AssistantHarness` boundaries, `COUCHES · N` inspector, `▷ Tester`, `Enregistrer`, and `↺ Réinitialiser`)** view, 100% driven by the `i18n` dictionary (`fr`/`en`).

---

## 3. Summary of Changes & Results

| File                                                                       | Action   | Role                                                                                                                                                                             |
| :------------------------------------------------------------------------- | :------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `packages/orcia-core/src/orcia_core/orchestration/errors.py`               | Modified | Added `ERR_IMMUTABLE_HARNESS_BOUNDARY` (`422`), `ERR_FUNNEL_RULE_VIOLATION` (`403`), `ERR_DIRECT_SI_WRITE_REQUIRES_PROCESS_GATE` (`422`), `ERR_THREAD_TURN_LOCK_HELD` (`409`). |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_governance.py` | Created  | `AssistantFourLevelGovernanceService` (Mode A 3 tabs, Mode B Studio, `🔒 AssistantHarness` boundaries, Funnel Rule `Principle G`, 1-click reset).                                |
| `packages/orcia-core/src/orcia_core/bootstrap/seeder.py`                   | Modified | Added `WORKSPACE_CUSTOMIZATION_OVERRIDES_UPSERT_SPEC`.                                                                                                                           |
| `apps/api/src/orcia_api/routers/epic10_assistant.py`                       | Created  | REST endpoints `/api/v1/assistant/governance/*`.                                                                                                                                 |
| `packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx`         | Created  | `@orcia/ui` primitive for Mode A (3 tabs) & Mode B (Visual Studio with `🔒 AssistantHarness` boundaries).                                                                        |
| `tests/unit/test_epic_10_story_10_1_assistant_governance.py`               | Created  | Unit & API tests for Mode A / Mode B / `ERR_IMMUTABLE_HARNESS_BOUNDARY` / `ERR_FUNNEL_RULE_VIOLATION`.                                                                           |
| `tests/integration/test_story_10_1_assistant_overrides_postgres18.py`      | Created  | Real `testcontainers` PostgreSQL 18 integration test on `workspace_customization_overrides`.                                                                                     |
