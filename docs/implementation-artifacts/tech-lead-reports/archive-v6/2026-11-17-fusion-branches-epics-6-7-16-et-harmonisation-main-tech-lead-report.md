# 2026-11-17 — Merging Epics 6, 7 & 16 Branches and Harmonizing on `main`

- **Date**: 2026-11-17
- **Story / Sprint Key**: `2026-11-17-fusion-branches-epics-6-7-16-et-harmonisation-main` (`Cross-Cutting Adjustment`)
- **Capability(ies)**: `CAP-160`, `CAP-200`, `CAP-201`, `CAP-202` — classification: `hygiene`
- **Author / Context**: Local Git consolidation onto `main` of all unmerged branches (`feat/epic-6-audit-ledger-finops-and-human-reversibility` already integrated at `edf1eb3`, `feat/epic-7-observability-autonomous-contracts-and-supervision` merged at `b7e54d4`, and `feat/epic-16-reflexive-agent-harness` `e06e975` branched from `86103b0`), with Alembic reconciliation (single `head`), modular splitting `< 350` lines, full preservation of `AD-17` / `AD-19` / `AD-23` / `AD-24` invariants, `0-diff` OpenAPI 3.1 re-export, and `pnpm site:sync` synchronization.
- **Associated Commits**: `b7e54d4` (`Merge branch 'feat/epic-7-observability-autonomous-contracts-and-supervision' into main`), merge commit of `feat/epic-16-reflexive-agent-harness` onto `main` (verified beforehand that `feat/epic-6-audit-ledger-finops-and-human-reversibility` `bbc1c5f` was already included in `edf1eb3`).

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Observed state across local branches and `origin`**:
  - `feat/epic-6-audit-ledger-finops-and-human-reversibility` (`bbc1c5f`) is already integrated into `main` (`edf1eb3`, `Already up to date.`).
  - `feat/epic-7-observability-autonomous-contracts-and-supervision` (`dd22380`, 8 commits) branched from `edf1eb3` and merges cleanly onto `main` without conflicts (`b7e54d4`).
  - `feat/epic-16-reflexive-agent-harness` (`e06e975`, 5 commits) diverged from `86103b0` (57 commits behind `edf1eb3`, spanning Epics 17, 18, 19, 6, and 7). Simulation via `git merge-tree --write-tree dd22380 e06e975` revealed **26 conflicting files** (`22` application/test/registry files and `4` auto-generated artifacts), **2 parallel Alembic `heads`** (`20261117_0705` on Epic 7 and `20261111_01` on Epic 16), and **silent semantic couplings** without direct Git conflicts.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **Impact Analysis & Identified Semantic Conflicts (beyond Git markers)**:
  1. **`packages/orcia-connectors/src/orcia_connectors/bounded_workflow_v2.py`**: Epic 16 extracted `bounded_workflow_models.py` (`312` l.) and `bounded_workflow_hitl.py` (`324` l.) to bring `bounded_workflow_v2.py` down to `251` l. (`< 350` l.), whereas `main`/`dd22380` enriched the monolith (`601` l.) with the **Epic 18 CodeGraph** step (`run_codegraph_blast_radius`, `format_codegraph_markdown_section`, `SubStepExecutionRecord.codegraph_impact`, `CODEGRAPH_TOOL_EXECUTED` trace). We must keep the split modular structure `< 350` l. and re-inject CodeGraph support into both sync and async executors.
  2. **`apps/api/src/orcia_api/routers/workflows.py` & `_workflows_helpers.py`**: A naive merge would exceed `358` l. The `if payload.publish:` block (emitting `WorkflowPublished` Outbox event, `trigger_dispatcher.handle_workflow_published`, `help_service`) must be factored into `_workflows_helpers.py`, while preserving `_enforce_not_observer`, `await sql_store.upsert_workflow(saved)`, and `incoming.model_copy(...)` on the `-draft` fork.
  3. **`packages/api-client/src/domains/workflowsV2.ts`** (`CONFLICT add/add`): Epic 7 passes `workspaceId` via `X-Orcia-Workspace-Id` on `saveWorkflowV2` (needed for `WorkflowPublished`), while Epic 16 exposes 7 methods and `personaKey?`. A backward-compatible 3rd parameter `workspaceIdOrOptions?: string | { workspaceId?: string; personaKey?: string }` reconciles all callers without breaking changes.
  4. **`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` & `apps/web/src/features/inbox/index.tsx`**: Epic 16 extracted `AssistantSpeedSelectorTypes.ts`, `AssistantStickyPromptFooter.tsx`, `useInboxPanelController.ts`, and `InboxAuxiliaryPanels.tsx` (`< 350` l.); Epic 19 on `main` added RAG/Embedding gating (`disabled`, `disabledReasonBanner`, `useActiveEmbeddingModelStatus`, `useRagReindexStatus`, `AssistantNoEmbeddingBanner`, `AssistantReindexingBanner`). Both must coexist within the split architecture.
  5. **`apps/web/src/features/processes/ProcessesHubPage.tsx` & `WorkflowFiveBlocksCanvas.tsx`**: Epic 16 extracted `ProcessCatalogCardGrid` + Dual-Mode Studio (`WorkflowStudioHeaderBar`, `WorkflowOrchestrationModeSelector`, `WorkflowBlock2ExecutionSection`, `WorkflowBlocks1345Sections`, `WorkflowPreviewAndWhatIfPanels`, `useStudioWorkflowController`); Epic 7 extracted `AutonomousRunsSupervisionPanel`, `ProcessesValueStreamOverviewCard`, and mounted `AutonomyContractModal` + `WorkflowTriggersModal` (verified by `zero-dead-buttons-and-silent-catches-audit.test.tsx`). The Epic 7 modals/buttons and `resolvedWorkspaceId` must be wired into `WorkflowFiveBlocksCanvas.tsx` / `WorkflowStudioHeaderBar.tsx` / `useStudioWorkflowController.ts`, and the 3 legacy Studio sub-components (`StudioFiveBlocksGrid.tsx`, `StudioWhatIfPanel.tsx`, `StudioWorkflowHeaderBar.tsx`) deleted for zero dead code.
  6. **`apps/web/src/i18n/locales/{fr,en}.ts` & `types.ts`**: Key collision prevention (`upstreamChallengeModal`, `humanGates`, `inboxAndClaims` already provided by `gates_and_inbox_labels.ts` vs Epic 16's `gates_and_modules_labels.ts`).
  7. **Single Alembic `head`**: `20261111_01_reflexive_execution_sessions.py` (`down_revision = "20261108_0910"`) and `20261117_0705_epic7_review_fk_constraints.py` require a dedicated merge migration `20261117_1601_merge_epic7_and_epic16_heads.py` without modifying immutable migrations.

---

## 2. Implementation Plan

### 2.1 Database Schema & Alembic Migrations (`infra/migrations/versions/`)
- Preserve `20261111_01_reflexive_execution_sessions.py` (Epic 16) and the entire `20261117_0701..0705` chain (Epic 7) intact.
- Create `infra/migrations/versions/20261117_1601_merge_epic7_and_epic16_heads.py`:
  - `revision = "20261117_1601"`, `down_revision = ("20261117_0705", "20261111_01")`, with `pass` in `upgrade()` / `downgrade()`.
  - Verify `.venv/bin/alembic -c infra/migrations/alembic.ini heads` (`1` single head) and execute against real PostgreSQL 18 via `testcontainers`.

### 2.2 Hexagonal Business Core, Connectors & Workers (`packages/orcia-core/`, `packages/orcia-connectors/`)
- Reconcile `orcia_core/orchestration/agents_and_skills_models.py` (`doc_tool`/`issue_tracker`/`git` aligned with `HEAD`) and union `orcia_core/ports/__init__.py` (`embedding`, `log_sink` + `bounded_workflow_port`, `reflexive_runtime_ports`, `surgical_explorer_port`).
- Union `orcia_connectors/__init__.py`.
- Modularly merge `bounded_workflow_v2.py` + `bounded_workflow_models.py` + `bounded_workflow_hitl.py` (`< 350` l. each) preserving Epic 16's async/reflexive execution and Epic 18's CodeGraph MCP integration.
- Verify `AD-19` hexagonal boundaries via `.venv/bin/lint-imports`.

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Union `apps/api/src/orcia_api/dependencies/__init__.py`, `errors/registry.py`, and `main.py` (preserving all middlewares, `PROBLEM_RESPONSES`, Epics 6/7/17/18/19 routers + `sources_surgical_router` and `executions_trace_router`).
- Extract `WorkflowPublished` publishing into `_workflows_helpers.py` to keep `workflows.py < 350` l. while preserving `_enforce_not_observer`, SQL `upsert_workflow` persistence, Dual-Mode `-draft` fork preservation, and Epic 7 triggers.
- Merge `packages/api-client/src/domains/workflowsV2.ts` and `index.ts`, then regenerate the OpenAPI 3.1 schema and TS types via `.venv/bin/python scripts/export_openapi.py` (`--check` = `0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `@orcia/ui`: keep the `AssistantSpeedSelectorTypes.ts` + `AssistantStickyPromptFooter.tsx` extraction (`< 350` l.) enriched with `disabled` and `disabledReasonBanner` (Epic 19).
- `apps/web/src/features/inbox/`: keep the `useInboxPanelController.ts` + `InboxAuxiliaryPanels.tsx` + `index.tsx` split (`< 350` l.) with full reintegration of `useActiveEmbeddingModelStatus`, `useRagReindexStatus`, `AssistantNoEmbeddingBanner`, and `AssistantReindexingBanner`.
- `apps/web/src/features/processes/`: combine `ProcessCatalogCardGrid` (Epic 16) + `AutonomousRunsSupervisionPanel` & `ProcessesValueStreamOverviewCard` (Epic 7) in `ProcessesHubPage.tsx`; wire `AutonomyContractModal` & `WorkflowTriggersModal` buttons/modals + `resolvedWorkspaceId` into `WorkflowFiveBlocksCanvas.tsx` + `WorkflowStudioHeaderBar.tsx` + `useStudioWorkflowController.ts`; delete the 3 orphaned files (`StudioFiveBlocksGrid.tsx`, `StudioWhatIfPanel.tsx`, `StudioWorkflowHeaderBar.tsx`).
- Harmonize i18n (`fr.ts`, `en.ts`, `types.ts`, `gates_and_modules_labels.ts`), registries (`epics.md`, `sprint-status.yaml`, `capabilities.yaml`, `tech-lead-reports/README.md`), and `pnpm site:sync` / `pnpm site:check` synchronization.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a & 1b**: Merge `vitest.setup.ts` and `zero-dead-buttons-and-silent-catches-audit.test.tsx`; run full `pytest tests/unit packages/orcia-connectors/tests` (`>= 90%`, incl. `test_codebase_architectural_anti_patterns_audit.py`) and `pnpm turbo run lint typecheck test`.
- **Layer 2 (`HTTP ➔ PostgreSQL 18`)**: Run PostgreSQL 18 `testcontainers` integration tests for Epic 7 (`test_epic_7_composition_root_postgres18.py`) and Epic 16 (`test_story_16_1..3*.py`).
- **Layer 3 (`Contracts & Hygiene`)**: `ruff check`, `ruff format --check`, `mypy --strict`, `lint-imports`, `lint_spine.py`, `export_openapi.py --check`, `pnpm site:check`, `check_implementation_docs.py`.
- **Security Layer & Layer 5**: Run security tests and zero-dead-button / zero-silent-catch audits across the merged tree.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action (Created / Modified / Deleted) | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/20261117_1601_merge_epic7_and_epic16_heads.py` | Created (`19` l.) | Alembic merge revision linking `("20261117_0705", "20261111_01")` to preserve a single SQL `head` without editing immutable migrations. |
| `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_models.py`, `ports/__init__.py`, `ports/bounded_workflow_port.py` | Harmonized | Aligned `doc_tool`/`issue_tracker`/`git` with `HEAD`, sorted union of Epics 6/7/16/19 ports, and propagated `codegraph_impact` on `BoundedWorkflowSubStepDto`. |
| `packages/orcia-connectors/src/orcia_connectors/{__init__.py,bounded_workflow_models.py,bounded_workflow_hitl.py,bounded_workflow_v2.py}` | Refactored & Harmonized (`319`/`338`/`266` l.) | Preserved Epic 16's `< 350` l. modular architecture with full re-injection of Epic 18's `run_codegraph_blast_radius`, `format_codegraph_markdown_section`, and `CODEGRAPH_TOOL_EXECUTED` event. |
| `apps/api/src/orcia_api/{dependencies/__init__.py,errors/registry.py,main.py,routers/_workflows_helpers.py,routers/workflows.py}` | Harmonized (`137`/`307` l.) | Union of dependencies/errors/routers (`sources_surgical_router`, `executions_trace_router`), extracted `publish_workflow_outbox_event` into `_workflows_helpers.py`, preserved `_enforce_not_observer`, `upsert_workflow`, `WorkflowPublished`, and `-draft` fork. |
| `packages/api-client/{openapi.json,src/generated/*,src/domains/workflowsV2.ts,src/index.ts}` | Regenerated & Harmonized (`92`/`110` l.) | `0-diff` OpenAPI 3.1 contract, backward-compatible `string \| { workspaceId?, personaKey? }` support, and `X-Orcia-Workspace-Id` header on `saveWorkflowV2`. |
| `packages/ui/src/primitives/{AssistantSpeedSelectorTypes.ts,AssistantStickyPromptFooter.tsx,AssistantSpeedSelectorAndStreamView.tsx}` | Harmonized (`104`/`260`/`323` l.) | Preserved `< 350` l. modular split with reintegration of `disabled`, `disabledReasonBanner`, and Epic 19 submit/keyboard guards. |
| `apps/web/src/features/inbox/{index.tsx,useInboxPanelController.ts,InboxAuxiliaryPanels.tsx}` | Harmonized (`344`/`299`/`217` l.) + Deleted (`AssistantGovernanceDialog.tsx`) | Reflexive trace & surgical inspector combined with `useActiveEmbeddingModelStatus`, `useRagReindexStatus`, `AssistantNoEmbeddingBanner`, and `AssistantReindexingBanner`. |
| `apps/web/src/features/processes/{ProcessesHubPage.tsx,studio/WorkflowFiveBlocksCanvas.tsx,studio/WorkflowStudioHeaderBar.tsx,studio/useStudioWorkflowController.ts}` | Harmonized (`253`/`287`/`248`/`276` l.) + Deleted 3 orphans (`StudioFiveBlocksGrid.tsx`, `StudioWhatIfPanel.tsx`, `StudioWorkflowHeaderBar.tsx`) | Hub combining `ProcessCatalogCardGrid`, `AutonomousRunsSupervisionPanel`, and `ProcessesValueStreamOverviewCard`; Dual-Mode Studio wired with `resolvedWorkspaceId`, `useWorkflowAutonomyContract`, `useWorkflowTriggers`, `AutonomyContractModal`, and `WorkflowTriggersModal`. |
| `apps/web/src/i18n/{types.ts,locales/fr.ts,locales/en.ts}` | Harmonized (`90`/`331`/`331` l.) + Deleted (`gates_and_modules_labels.ts`) | Complete union of Epics 6/7/16/17/18/19 dictionaries with zero duplicate keys. |
| `apps/web/src/__tests__/{vitest.setup.ts,zero-dead-buttons-and-silent-catches-audit.test.tsx}` | Harmonized | Unified `MockBackendState` / `vitestFetchTransport` (priority routing for `/autonomy-contract` and `/triggers` before `/workflows/v2/{id}`) and `requiredPropsByComponent`. |
| `tests/integration/api/{test_epic_7_composition_root_postgres18.py,test_story_7_1_*,test_story_7_2_*,test_story_7_4_*,test_story_17_3_iam_accounts_and_secops_postgres18.py}` | SQL Fixture Adaptation | Replaced 4 `alembic downgrade -1` calls with explicit target revisions for mergepoint `20261117_1601` and switched to `DROP TABLE iam_accounts CASCADE` in `test_story_17_3` (Epic 7 FK `autonomy_contracts_service_principal_id_fkey`). |
| `docs/{planning-artifacts/epics.md,implementation-artifacts/sprint-status.yaml,implementation-artifacts/tech-lead-reports/README.md,product/capabilities.yaml}`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html` | Documentation & Sync | Consolidated Epics 6/7/16–19, updated `CAP-201` UI surfaces, and regenerated showcase manifest (`pnpm site:sync`). |

### 3.2 Quantitative Results, Metrics & Quality
- **Python Test Coverage (`packages/orcia-core`)**: **`91.58 %`** (`20,869` stmts, `1,202` miss, `4,538` branches, `734` partial) via `.venv/bin/pytest --cov=packages/orcia-core --cov-fail-under=90` — full run: `779 passed, 1 failed, 0 skipped` (`0:19:59`), followed by the `DROP TABLE iam_accounts CASCADE` fix in `tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py` and targeted re-run passing (`2 passed in 23.43s`). Note: the isolated run on `tests/unit` alone reached `587 passed` (`84.20 %`), as `_internal` SQL/Redis adapters are covered against real PostgreSQL 18 / Redis containers in `tests/integration/`.
- **TypeScript / UI / Web Tests (`pnpm turbo run lint typecheck test`)**: **`9/9` tasks succeeded** (`@orcia/api-client`: `2` files / `13` tests; `@orcia/ui`: `26` files / `110` tests; `@orcia/web`: `34` files / `141` tests; total `62` files / `264` tests passed; `0` ESLint or `tsc --noEmit` errors).
- **Static Quality, Architecture & Documentation**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0` errors (`1,062` formatted files).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `0` errors across `486` source files.
  - `.venv/bin/lint-imports`: `5 contracts kept, 0 broken` (`531` files, `3,732` dependencies).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: `ok: true`, `total_findings: 0`.
  - `.venv/bin/alembic -c infra/migrations/alembic.ini heads`: `20261117_1601 (head)` (single head).
  - `.venv/bin/python scripts/export_openapi.py --check`: `0` drift (`0-diff`).
  - `pnpm site:sync && pnpm site:check`: `63/63` live capabilities tested, `158` reports, `26` routes, `126` UI primitives synchronized.
  - `gitnexus analyze` & `detect-changes`: verified post-commit on `main`.

### 3.3 Full Pyramid Validation & Test Procedure (`AD-17`)
- **Layer 1a & 1b (Python Unit & Frontend TS)**: `pytest tests/unit` (`587 passed`, including `test_codebase_architectural_anti_patterns_audit.py` and `test_bounded_workflow_v2_encapsulation.py`), Vitest (`264` tests across `@orcia/api-client`, `@orcia/ui`, `@orcia/web`, including `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **Layer 2 (Vertical Integration `HTTP ➔ PostgreSQL 18` / Redis `testcontainers`)**: `test_epic_7_composition_root_postgres18.py`, `test_story_7_1_autonomy_contracts_postgres18.py`, `test_story_7_2_triggers_concurrency_postgres18.py`, `test_story_7_4_supervision_rollback_postgres18.py`, `test_story_16_1_sources_surgical_api.py`, `test_story_16_2_reflexive_runtime_and_sse_postgres18.py`, `test_story_16_3_dual_mode_processes_api.py` (`9 passed in 107.09s`, proving `alembic upgrade head` up to `20261117_1601`) and `test_story_17_3_iam_accounts_and_secops_postgres18.py` (`2 passed in 23.43s`).
- **Layer 3 (Contracts & Architecture)**: `export_openapi.py --check`, `lint-imports` (`5/5` contracts), `lint_spine.py` (`0` findings), `pnpm site:check`.
- **Security Layer (`tests/security`)**: `95 passed, 1 warning in 19.63s`.
- **Layer 4 & 5**: included in the full `pytest` run (`$0` evals layer) and validated during the respective merges of the Epics 6, 7, and 16 branches; the Vitest suite verifies UI non-regression and `F5` unmount/remount survival across Studio V2, Triggers, Autonomous Supervision, Reflexive Trace, and RAG Locking flows.
