# Tech Lead Report — UX Overhaul of "My Processes", Execution/Studio Separation & Technical Jargon Eradication

- **Date**: 2026-11-08
- **Author**: Antigravity (Tech Lead / Sally UX & Winston Architect)
- **Git Branch**: `feat/processes-ux-cleanup-and-usages`
- **Classification**: `ux`
- **Capability(ies)**: `CAP-140`, `CAP-150`
- **Scope**: `apps/web/src/router.tsx`, `apps/web/src/features/processes/ProcessesHubPage.tsx`, `apps/web/src/features/processes/execution/InteractiveRunDrawer.tsx`, `apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx`, `apps/web/src/features/processes/studio/StudioCopilotSidebar.tsx`, `apps/web/src/features/processes/vsm/ValueStreamMapView.tsx`, `apps/web/src/features/processes/vsm/StepDetailSheet.tsx`

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 UX & Architectural Diagnosis Across the 3 Screens ("Christmas Tree")
1. **Stacking of 2 conflicting screens on `/processes`**:
   - `apps/web/src/router.tsx` simultaneously mounted `<ProcessesHubPage />` AND `<ModuleWorkspaceView moduleKey="gates" />` (`GatesWorkspacePage`) on the `/processes` route.
   - This produced a vertical screen of **11 heterogeneous blocks** mixing: the Value Stream Map (VSM), unit workflows, a legacy manual process creation form, the Business Pack builder workshop, and the contextual help card generator.
2. **Inversion of usage priorities (Studio placed in the foreground instead of operational Execution)**:
   - In "My Processes", clicking **"Run"** redirected to `/processes/studio/$workflowId` (the Studio design workshop) instead of allowing the user to **track, resume, launch, and arbitrate their active runs** directly from their operational "My Processes" workspace.
3. **Raw exposure of technical plumbing in the business UI**:
   - Pervasive backend engine identifiers and infrastructure concepts: `NIVEAU 1 — CHAÎNE DE VALEUR INTERACTIVE (MACRO-VSM)`, `packs/sdlc/workflows/vsm-portal-core-idea-to-prod.yaml`, `Niveau 2 — Workflows Exécutables Unitaires Bornés (DBOS Transact)`, `Checkpoint Humain DBOS.recv`, `DBOS.send`, `Sortie S3 Claim-Check`, `ClaimCheckPointer S3 : s3://...`, `SHA-256: ...`, `WritePreviewCard Requise`, `packages/orcia-connectors`, `markdown_contract_runner · retries=3`, `0 Token LLM • Auto-Heal max 3x`, `WAITING_SUBSTEP_HITL`, `run-wf-01-qualification-prd-01:qualification:iter-1`.

### 1.2 Target Usage Hierarchy in "My Processes" (`/processes`)
1. **Usage 1 (Primary — 80% of the time): Track, resume, arbitrate, and launch my business processes**
   - Immediately see the active run or launch a process directly in place (with immediate opening of the `InteractiveRunDrawer` deliverable tracking & validation workspace directly inside `/processes`, without switching to the Studio).
2. **Usage 2 (Secondary — 15% of the time): Understand the end-to-end Value Stream (VSM)**
   - Browse the 4 phases (*01 Emergence & Scoping*, *02 Prioritization & Commitment*, *03 Delivery*, *04 Release*) and explore the interactive 11-step map (`/processes/vsm/$vsmId`).
3. **Usage 3 (Customization — 5% of the time): Adapt a process in the Studio (`/processes/studio/$workflowId`)**
   - Discreet secondary button (*"Adapt in Studio"*) leading to a streamlined workshop written in clear business language.

### 1.3 GitNexus Impact Analysis & Line-Count Control
- `apps/web/src/router.tsx` (167 lines): removed `<ModuleWorkspaceView moduleKey="gates" />` from `processesRoute` (`/gates` retains its dedicated mount for `GatesWorkspacePage`).
- `apps/web/src/features/processes/ProcessesHubPage.tsx` (~326 lines): redesigned around the 3 usages (1. Active runs & in-place direct launch with integrated `InteractiveRunDrawer`, 2. Catalog of business processes by step, 3. Synthetic Value Stream banner) + `ⓘ` contextual help triggers.
- `apps/web/src/features/processes/execution/InteractiveRunDrawer.tsx` (~540 lines $\rightarrow$ trimmed below 400 lines): transformed into a 100% business-focused **Deliverable Tracking & Validation Workspace** (visual removal of `s3://` URIs, `ClaimCheckPointer`, `DBOS.send`, `WAITING_SUBSTEP_HITL`).
- `apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx` (~769 lines $\rightarrow$ trimmed) & `StudioCopilotSidebar.tsx` (~253 lines): replaced technical `BLOC 1..5` headings with clear business titles and readable labels for tools (Jira, Confluence, Git) and capabilities.

---

## 2. Implementation Plan

### 2.1 Alembic Migrations & SQL Schema
- No SQL migration required (purely frontend UX/UI overhaul on existing `CAP-140` and `CAP-150` surfaces).

### 2.2 Hexagonal Core & Workers
- No backend changes required; all v2 API contracts (`/api/v1/packs`, `/api/v1/workflows/vsm`, `/api/v1/workflows/bounded`) remain intact.

### 2.3 FastAPI Backend & OpenAPI SDK
- No OpenAPI contract changes.

### 2.4 Vite + TanStack Router SPA Interface (Direction C)
1. **`apps/web/src/router.tsx`**:
   - On `/processes`, render only `<ProcessesHubPage />` (removing the stacked `<ModuleWorkspaceView moduleKey="gates" />`).
2. **`apps/web/src/features/processes/ProcessesHubPage.tsx`**:
   - **Section 1 (Priority 1): "Active runs & quick launch"** — allows resuming the active run in 1 click or launching any process directly inside "My Processes" via `InteractiveRunDrawer` without leaving the page.
   - **Section 2: "Available business processes"** — clear business-language cards with readable agent labels (*Product Owner Agent*, *Architect Agent*, *Business Analyst Agent*, *Development & Review Gate*, *Technical Writer Agent*), primary button **"Run this process"** (direct in-place execution), and discreet secondary button **"Adapt in Studio"**.
   - **Section 3: "Value stream — From idea to production (4 phases · 11 steps)"** — synthetic view of the 4 phases and access to the full interactive map.
3. **`apps/web/src/features/processes/execution/InteractiveRunDrawer.tsx`**:
   - Replaced raw badges (`WAITING_SUBSTEP_HITL`, `ClaimCheckPointer S3`, `DBOS.send`, `Anchor Card Souveraine — 4 Actions d'Arbitrage sur Diff S3`) with clear business labels (*"Awaiting validation"*, *"Deliverable produced"*, *"Validate this step"*, *"Final decision on the deliverable"*) while preserving the `data-testid` attributes required by integration and end-to-end tests.
4. **`apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx` & `StudioCopilotSidebar.tsx`**:
   - Replaced technical jargon (`BLOC 1..5`, `DBOS.recv`, `Sortie S3 Claim-Check`, `markdown_contract_runner`, `mcp:atlassian-jira (write_preview)`) with business vocabulary aimed at Product Owners and Architects.

---

## 3. Summary of Changes & Results

### 3.1 Modified Files
| File | Action | Description |
| :--- | :--- | :--- |
| `apps/web/src/router.tsx` | Modified | Removed the stacked `<ModuleWorkspaceView moduleKey="gates" />` under `<ProcessesHubPage />` on the `/processes` route. |
| `apps/web/src/features/processes/ProcessesHubPage.tsx` | Modified | Reorganized hierarchy around the 3 real usages: **1. My active runs & pending validations** (direct in-place opening of `InteractiveRunDrawer`), **2. Available business processes by step** (100% business language, primary button *"Run this process"*, secondary button *"Adapt in Studio"*), **3. Value stream overview (4 phases · 11 steps)**. |
| `apps/web/src/features/processes/execution/InteractiveRunDrawer.tsx` | Modified | Transformed into a business workspace for deliverable tracking and validation: per-sub-step visual stepper, visual removal of `s3://` URIs, `ClaimCheckPointer`, `DBOS.send`, `WAITING_SUBSTEP_HITL`, and decision actions in plain language. |
| `apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx` | Modified | Replaced technical jargon (`BLOC 1..5`, `DBOS`, `S3 Claim-Check`, `markdown_contract_runner`, `0 Token LLM • Auto-Heal max 3x`) with business-oriented headings for Product Owners and Architects. |
| `apps/web/src/features/processes/studio/StudioCopilotSidebar.tsx` | Modified | Replaced raw technical identifiers (`mcp:atlassian-jira (write_preview)`, `pack://sdlc/skills/...`) with explicit business labels (*Jira — Issue creation (subject to validation)*, *PRD authoring & WSJF prioritization*, etc.). |
| `apps/web/src/__tests__/epics-14-15-process-studio-v2-and-declarative-packs.test.tsx` | Modified | Added assertions verifying the absence of the old stacked panels on `/processes`, the absence of `DBOS Transact` jargon, and the direct opening of a run inside `/processes` without redirecting to the Studio. |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modified | Updated navigation checks for `/processes` (streamlined `ProcessesHubPage` view) and `/gates` (`GatesWorkspacePage`). |

### 3.2 Test Results & Quality Gates
- **Vitest (`epics-14-15`, `i18n-and-shell`, `zero-dead-buttons-and-silent-catches-audit`, `design-system-look-and-feel-isolation`)**: `4 test files passed, 40 tests passed`.
- **`pnpm lint` & `pnpm typecheck`**: `0 errors`.
- **`pnpm site:sync` & `pnpm site:check`**: `OK`.
