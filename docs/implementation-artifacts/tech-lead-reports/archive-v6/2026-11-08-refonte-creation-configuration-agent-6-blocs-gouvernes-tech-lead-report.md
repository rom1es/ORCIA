# 2026-11-08 — Overhaul of LLM Agent Creation, Configuration, and Governance into 6 Blocks (`My Agents`)

> **File Naming Convention (Mandatory — created BEFORE any code change)**:
> - `docs/implementation-artifacts/tech-lead-reports/2026-11-08-refonte-creation-configuration-agent-6-blocs-gouvernes-tech-lead-report.md`

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-refonte-creation-configuration-agent-6-blocs-gouvernes` (`Cross-Cutting UX/UI Adjustment Direction C + Hexagonal Core + Playwright E2E`)
- **Capability(ies)**: `CAP-091` & `CAP-090` (`FR-24`, `FR-36` — Management, creation, 6-block configuration, and execution governance of LLM Agents and Skills) — classification: `feature` + `ux`
- **Author / Context**: Complete overhaul of the **ORCIA LLM Agent** creation and configuration Studio (`/agents`, `@orcia/ui`, `@orcia/api-client`, `orcia_api`, `orcia_core`) to evolve from a simple 4-field form (with a broken semi-transparent background) into a **6-Block Governance Studio** reflecting the exact nature of an ORCIA Agent (*bounded execution capacity, cognitively compartmentalized, and subordinate to humans*) and its **6 invocation prerequisites in `My Assistant`**.
- **Dedicated branch**: `feat/agents-6-blocks-governance-studio`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Diagnosis of the requirement and the agent creation screenshot**:
  1. **Visual and ergonomic defects in the screenshot**:
     - The modal backdrop and surface used unresolved CSS variables (`--orcia-surface-primary` was undefined in `tokens.css`, which defines `--color-surface` and `--color-surface-elevated`), making the dialog background **transparent** and letting the empty-state text behind it show through (*Text Bleed*).
     - The top header of `ModuleWorkspaceView` (*"Directory of agents, skills, and connected services"*) duplicated the header of `AgentsAndSkillsManagerView` (*"My Agents & Skills"*).
  2. **Functional gap between the previous form (4 fields) and the definition of an ORCIA LLM Agent (6 blocks + 6 prerequisites)**:
     - In ORCIA, an LLM Agent is neither a shared prompt nor an autonomous robot: it is a **specialized business role (*Persona*)** bounded and governed by humans.
     - Its creation and configuration must structure inputs around the **6 core blocks**:
       - **Block A — Identity & Business Role (*Persona*)**: Name, `@handle` identifier, visibility, **Posture** (`PRODUCER` producer/co-builder vs `EVALUATOR_GATE` evaluator/challenger *Blind/Edge/Compliance Hunter*), and **Human Partner Role** who arbitrates its proposals (*PO/PM*, *Architect*, *Tech Lead*, *CISO/QA*).
       - **Block B — Cognitive Engine (LLM Model, Effort & Budget)**: Model selection (`team_default`, `fast`, `deep`, `discovery`), cognitive effort level (`default`, `simple`, `medium`, `complex`), **Temperature** (`0.0` enforced/recommended for an audit/Gate agent), and **Token consumption ceiling (`max_tokens`)**.
       - **Block C — System Instructions & Interaction Modes**: System prompt entered directly or referenced via a versioned Markdown file (`prompt_ref`), supported **Invocation Modes** (`generer`, `corrections`, `section`), and **Dialogue Mechanism** (`questionnaire_prealable`, `pause_par_bloc`, `direct`).
       - **Block D — Knowledge Perimeter (*Internal Resources / RAG & Ontology*)**: Cognitive compartmentalization via selection of **Authorized document sources** and binding to the **Business Glossary & Knowledge Graph Views** (`apis_adr`, `prd_regles_metier`, `securite_conformite`, `code_composants`).
       - **Block E — Toolbox (*MCP Toolbox*) & Skills**: Selection of reusable *Skills* and assignment of **MCP Tools and Connectors** (*SearchTool*, *Jira*, *Confluence*, *Git*) with granular action rights (`READ_ONLY` vs `WRITE_PREVIEW` write subject to preview).
       - **Block F — Guardrails & Output Contract**: Security/compliance rules (*Mandatory verifiable citations*, *No fabricated facts*, *Read-only on code*, *PII/DCP filtering*, *Anti-Prompt Injection: read text is data*) and **Output Document & Template** (`markdown_structure`, `confluence_draft`, `jira_draft`, `gate_risk_json`) + **Checklist of the 6 conversational employability conditions** (including Test Bench validation).

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)**:
  - `AgentsAndSkillsManagerView` (`packages/ui/src/components/AgentsAndSkillsManagerView.tsx`): `impactedCount: 16`, `risk: LOW`, called directly (`d=1`) by `CatalogFeaturePanel` (`apps/web/src/features/catalog/index.tsx`).
  - `AgentsAndSkillsManagementService` (`packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py`): `impactedCount: 1`, `risk: LOW`.
  - `persist_agent_to_postgres18` (`packages/orcia-core/src/orcia_core/orchestration/_internal/sql_agents_and_skills.py`): `impactedCount: 1`, `risk: LOW`, called by `apps/api/src/orcia_api/routers/agents_and_skills.py`.
- **Factorization Opportunities & Line-Count Control (`< 350–450` lines per file)**:
  1. **Systemic fix of CSS surface tokens (`packages/ui/src/styles/tokens.css`)**:
     - Define semantic aliases `--orcia-surface-primary`, `--orcia-surface-secondary`, `--orcia-border-subtle`, `--orcia-text-primary`, `--orcia-text-secondary`, `--orcia-action-primary`, `--orcia-text-on-action` mapped to Direction C tokens (`--color-surface`, `--color-surface-elevated`, `--color-border`, `--color-foreground`, `--color-muted-foreground`, `--color-primary`, `--color-primary-foreground`) in Light and Dark modes. This permanently eliminates transparent backgrounds (*Text Bleed*) across all modals and cards.
  2. **Modular split of the 6 UI blocks in `packages/ui/src/components/`**:
     - `AgentGovernanceTypesAndDefaults.ts` (`204` lines): Strict types for the 6 blocks, posture presets (`PRODUCER` vs `EVALUATOR_GATE`), deterministic calculation of the **6 conversational activation conditions (`computeAgentReadinessChecklist`)**.
     - `AgentSixBlocksFormSections.tsx` (`438` lines): Modular rendering of Blocks A, B, C and the **Governance Passport (6/6 conditions)** gauge.
     - `AgentSixBlocksKnowledgeToolsGuardrailsSections.tsx` (`335` lines): Modular rendering of Blocks D, E, and F.
     - `AgentAndSkillCreateForms.tsx` (`390` lines): 6-block Agent creation modal + `AgentsAndSkillsHeaderAndToolbar` toolbar.
     - `AgentDetailAndSandboxModal.tsx` (`405` lines): Full 6-block editing modal + **integrated Test Bench (`Dry-Run`)** certifying the agent (`test_bench_validated: true`).
     - `AgentStudioCardItem.tsx` (`338` lines): Agent card displaying the ORCIA Business Passport (Posture, Human Partner, Model/Temperature, Sources/Ontology, Write-Preview MCP Tools, Output Template, Test Bench Status).

---

## 2. Implementation Plan

### 2.1 Data Schema & PostgreSQL 18 Persistence (`sql_agents_and_skills.py`)
- 100% backward-compatible enrichment of `catalog_items.metadata_jsonb` (`item_type = 'USER_AGENT'`) with the 6-block attributes:
  - **Block A**: `posture` (`PRODUCER | EVALUATOR_GATE`), `human_partner_role` (`PO_PM | ARCHITECT | TECH_LEAD | SECURITY_QA | ALL`).
  - **Block B**: `llm_model_tier` (`team_default | fast | deep | discovery`), `temperature` (`float`, e.g., `0.0` to `1.0`), `max_tokens` (`int`, e.g., `4096`).
  - **Block C**: `prompt_ref` (`str | None`), `invocation_modes` (`tuple[str, ...]`), `dialogue_mechanism` (`questionnaire_prealable | pause_par_bloc | direct`).
  - **Block D**: `allowed_rag_sources` (`tuple[str, ...]`), `ontology_views` (`tuple[str, ...]`).
  - **Block E**: `mcp_tool_permissions` (`dict[str, str]`, e.g., `{"jira": "WRITE_PREVIEW", "git": "READ_ONLY"}`).
  - **Block F & Activation**: `guardrails` (`tuple[str, ...]`), `output_contract_format` (`markdown_structure | confluence_draft | jira_draft | gate_risk_json`), `write_preview_required` (`bool`), `test_bench_validated` (`bool`).

### 2.2 Hexagonal Business Core (`packages/orcia-core/src/orcia_core/orchestration/`)
- Updated `ManagedAgentRecord` and `build_managed_agent_record` in `agents_and_skills_models.py` and `AgentsAndSkillsManagementService` in `agents_and_skills_manager.py`:
  - Support for all 6-block attributes with sane, deterministic defaults.
  - During `execute_agent` (Test Bench / Dry-Run), automatic setting of `test_bench_validated = True` on the agent and inclusion in the summary of the posture, human partner, output contract, RAG/Ontology sources, and `Write-Preview` guardrail.

### 2.3 Backend API Layer & OpenAPI Contracts (`apps/api/` & `packages/api-client/`)
- Backward-compatible enrichment of `AgentItemResponse`, `UpsertAgentRequest`, and `ToggleAgentGovernanceRequest` in `apps/api/src/orcia_api/schemas/agents_and_skills.py` and `apps/api/src/orcia_api/routers/agents_and_skills.py`.
- `0-diff` regeneration of the OpenAPI 3.1 schema (`scripts/export_openapi.py`).

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
- Fixed CSS variables in `packages/ui/src/styles/tokens.css` to guarantee 100% solid opacity and optimal contrast across all modals and cards.
- Removed the redundant double header in `ModuleWorkspaceView.tsx` when `currentModule === "catalog"` (`/agents`).
- Overhauled `AgentCreateFormDrawer` and `AgentDetailAndSandboxModal` around the **6 governed blocks (A to F)** and the **Gauge of 6 usage conditions in My Assistant**.
- Enriched `AgentStudioCardItem` and `PACK_AGENTS_BY_PACK_KEY` (`packAgentsCatalog.ts`) so Pack agents (`@architecte-solution`, `@analyste-metier`, `@reviseur-qualite`) natively expose their exemplary 6-block configuration.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5)
- **Layer 1a (Pytest)**: `tests/unit/test_agents_and_skills_router_and_service.py` enriched to test creation, JSONB persistence, duplication, and Test Bench validation of the 6 blocks.
- **Layer 1b (Vitest)**: `packages/ui/src/__tests__/agents-and-skills.test.tsx` enriched to test navigation across the 6 blocks, posture presets (`EVALUATOR_GATE` $\rightarrow$ temperature `0.0`), MCP tools (`WRITE_PREVIEW`), guardrails, and the 6/6 checklist.
- **Layer 2 (PostgreSQL 18 Integration)**: `tests/integration/test_http_vertical_day0_and_agents_postgres18.py`.
- **Layer 3 (`0-diff` OpenAPI Contracts & `lint-imports`)**: Full verification.
- **Layer 5 (Playwright E2E `apps/web/e2e/08-agents-skills-persistence.spec.ts`)**: Full E2E journey testing opening the 6-block studio, configuring blocks (Identity/Posture, Cognitive Engine, Instructions/Modes, RAG/Ontology Perimeter, Write-Preview MCP Toolbox, Guardrails & Output Contract), PostgreSQL 18 persistence after clearing local storage and performing a real `F5` reload, and Test Bench validation.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created & Modified Files

| File | Action | Lines | Responsibility |
| :--- | :--- | :---: | :--- |
| `packages/ui/src/styles/tokens.css` | Modified | `~310` | CSS aliases `--orcia-surface-primary`, `--orcia-surface-secondary`, `--orcia-border-subtle`, `--orcia-text-primary`, `--orcia-text-secondary` and utility classes `.bg-[var(--orcia-surface-primary)]`, `.w-[960px]`, `.max-h-[680px]` eliminating all modal transparency (*Text Bleed*). |
| `packages/ui/src/components/AgentGovernanceTypesAndDefaults.ts` | Created | `204` | Strict types for the 6 ORCIA blocks (`UiAgentPosture`, `UiAgentHumanPartnerRole`, `UiAgentLlmModelTier`, `UiAgentDialogueMechanism`, `UiAgentOutputContractFormat`), defaults, and `computeAgentReadinessChecklist` (6 invocation conditions in `My Assistant`). |
| `packages/ui/src/components/AgentSixBlocksFormSections.tsx` | Created | `438` | 6-block navigation bar (Block A Identity $\rightarrow$ Block F Guardrails), interactive checklist of the 6 conversational employability conditions, and rendering of Blocks A, B, and C (with automatic switch `temperature = 0.0` on `EVALUATOR_GATE` posture). |
| `packages/ui/src/components/AgentSixBlocksKnowledgeToolsGuardrailsSections.tsx` | Created | `335` | Modular rendering of Blocks D (RAG & Ontology Compartmentalization), E (`/skills` & MCP Tools `NONE \| READ_ONLY \| WRITE_PREVIEW`), and F (Guardrails & Output Contract). |
| `packages/ui/src/components/AgentAndSkillCreateForms.tsx` | Modified | `390` | 6-block Agent creation modal (`w-[960px] max-h-[680px]`, 100% opaque surface `--color-surface-card`) + `AgentsAndSkillsHeaderAndToolbar` toolbar with Pack Agents loading button. |
| `packages/ui/src/components/AgentDetailAndSandboxModal.tsx` | Modified | `405` | 6-block inspection/editing modal + **integrated Test Bench (`Dry-Run`)** validating the agent (`test_bench_validated = true`). |
| `packages/ui/src/components/AgentStudioCardItem.tsx` | Modified | `338` | Agent card displaying the **6-Block Governance Passport** (Producer vs Gate Evaluator Posture, Human Partner, Model/Temperature/Token Ceiling, RAG Sources & Ontology Views, Write-Preview MCP Tools, Output Template, Test Bench Status). |
| `packages/ui/src/components/AgentsAndSkillsManagerView.tsx` | Modified | `494` | Orchestration of the 3 tabs, full propagation of 6-block attributes on agent creation and update. |
| `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_models.py` | Modified | `445` | Enrichment of `ManagedAgentRecord` and `build_managed_agent_record` with the 14 attributes of the 6 governed blocks. |
| `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py` | Modified | `312` | Full 6-block support in `create_agent`, `duplicate_agent`, `update_agent_governance`, and automatic certification `test_bench_validated = True` during `execute_agent`. |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_agents_and_skills.py` | Modified | `434` | PostgreSQL 18 persistence and rehydration of the 6 blocks in `catalog_items.metadata_jsonb`. |
| `apps/api/src/orcia_api/schemas/agents_and_skills.py` | Modified | `204` | Pydantic v2 schemas `AgentItemResponse`, `UpsertAgentRequest`, and `ToggleAgentGovernanceRequest` exposing the 6 blocks. |
| `apps/api/src/orcia_api/routers/agents_and_skills.py` | Modified | `346` | Wiring of `GET/POST/PATCH /api/v1/agents-and-skills/agents` routes and persistence of `test_bench_validated=True` on `POST /agents/{id}/execute`. |
| `scripts/export_openapi.py` & `packages/api-client/` | Modified | `256` | `0-diff` regeneration of the OpenAPI 3.1 schema and TypeScript types (`@orcia/api-client`). |
| `apps/web/src/components/ModuleWorkspaceView.tsx` | Modified | `92` | Removal of the redundant double header on `/agents` (`currentModule === "catalog"`). |
| `apps/web/src/features/catalog/packAgentsCatalog.ts` & `useManagedAgentsAndSkills.ts` | Modified | `~290` / `~580` | Enrichment of Pack agents (`@architecte-solution`, `@analyste-metier`, `@reviseur-qualite`) and API/cache synchronization for the 6 blocks. |
| `apps/web/e2e/08-agents-skills-persistence.spec.ts` | Modified | `194` | Complete Playwright End-to-End test validating the 6-Block Studio, modal opacity, switching to `EVALUATOR_GATE` posture (`temperature = 0`), PostgreSQL 18 persistence after real `F5` reload, and Test Bench validation. |

### 3.2 Validation of the 5 Test Layers (`AD-17`) & CI Guardrails

1. **Layer 1a — Python Unit Tests & Coverage ($\ge 90\%$)**:
   - `.venv/bin/pytest tests/unit/test_agents_and_skills_router_and_service.py tests/unit/test_codebase_architectural_anti_patterns_audit.py tests/unit/test_capabilities_registry.py --cov=orcia_core.orchestration.agents_and_skills_models --cov=orcia_core.orchestration.agents_and_skills_manager --cov-fail-under=90`: **`18 passed`**, coverage **`98.45 %`** (`agents_and_skills_models.py`: `100 %`, `agents_and_skills_manager.py`: `97 %`).
2. **Layer 1b — Frontend Component & Integration Tests (`Vitest`)**:
   - `pnpm turbo run lint typecheck test`: **`9/9` green tasks** (`@orcia/api-client`, `@orcia/ui` `17/17` files / `73/73` tests passed including `agents-and-skills.test.tsx`, `@orcia/web` `9/9` files / `53/53` tests passed).
3. **Layer 2 — Vertical Integration HTTP $\rightarrow$ FastAPI $\rightarrow$ PostgreSQL 18 (`testcontainers`)**:
   - `.venv/bin/pytest tests/integration/test_http_vertical_day0_and_agents_postgres18.py -k test_agent_creation_http_persists_in_catalog_items`: **`1 passed`** (verifies via `SELECT metadata_jsonb FROM catalog_items` that `posture="EVALUATOR_GATE"`, `output_contract_format="gate_risk_json"`, and `test_bench_validated=True` are persisted in PostgreSQL 18).
4. **Layer 3 — Architecture Contracts & Static Quality**:
   - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **`0` errors**.
   - `.venv/bin/mypy --strict packages/orcia-core/src apps/api/src apps/worker/src`: **`Success: no issues found in 243 source files`**.
   - `.venv/bin/lint-imports`: **`5 kept, 0 broken`**.
5. **Layer 5 — Playwright End-to-End Journey (`apps/web/e2e/08-agents-skills-persistence.spec.ts`)**:
   - `pnpm --filter @orcia/web exec playwright test e2e/08-agents-skills-persistence.spec.ts`: **`1 passed (7.3s)`** on ephemeral PostgreSQL 18 + Redis 7.4 containers.
