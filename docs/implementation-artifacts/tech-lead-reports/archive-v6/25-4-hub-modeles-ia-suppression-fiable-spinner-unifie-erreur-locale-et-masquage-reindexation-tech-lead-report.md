# Story 25.4 — AI Models Hub: Reliable PG18 Deletion without RAM Fallback, Unified `<OrciaSpinner />`, Local Errors & Reindexing Panel Hiding

- **Date:** 2026-11-20
- **Story / Sprint Key:** `25-4-hub-modeles-ia-suppression-fiable-spinner-unifie-erreur-locale-et-masquage-reindexation` (`Epic 25`)
- **Capability(ies):** `CAP-053`, `CAP-100`, `CAP-190` — classification: `feature` + `hygiene` (`UX/API/SQL`)
- **Author / Context:** Fix for 4 critical defects across `Administration › Modèles IA` (`/settings/ai-models`) and cross-cutting loading UI: (1) removal of the `settingsAiModelsFallback.ts` RAM fallback and the SQL `ILIKE` false positive blocking deletion of the last model in PG18 (`AD-21` §5), with immediate propagation to accostage/shell menu; (2) unification of spinners onto `<OrciaSpinner />` in `@orcia/ui`; (3) per-model localization + `16 s` client timeout for connection test errors beneath each card; (4) hiding the `"Semantic Reindexing & Vector Corpus"` panel when `0` documents/chunks are indexed in PG18 (`AD-24`).
- **Associated Commits:** *(implementation in progress)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Bug 3 (Impossible deletion & resurrection after `F5`):**
  - On the backend, `evaluate_ai_model_delete_impact_pg18` (`packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py`) runs `SELECT id FROM workflow_definitions_v2 WHERE status IN ('published', 'active') AND CAST(spec_jsonb AS TEXT) ILIKE '%{inference_tier}%'`, triggering false positives on static definitions containing common words (`auto`, `simple`, `medium`, `complex`) and raising `409 LastTierModelInUseError` even with zero active runs pinning the model.
  - On the frontend, `useAiModelsSectionController.ts` falls back to `buildFallbackMappingsFromProps(llmTiers)` (`settingsAiModelsFallback.ts`) as soon as `serverMappings` is empty, and calls `upsertLlmTier(...)` on creation, re-injecting models from the `platform_setup_state` / RAM snapshot after deletion and failing to refresh `accostageCounts` (`hasModels`) in `platformSetupStore.tsx`. Moreover, `AiModelDeleteDialog.tsx` ignores `{ ok: false, errorMessage }` without showing the failure reason in `[role="alert"]` and contains hardcoded French labels.
- **Unified spinner (`<OrciaSpinner />`) & `Tester` button:**
  - `ShellAuthFallbackView.tsx` uses an ad-hoc CSS spinner (`animate-spin rounded-full border-2 border-current border-t-transparent`) and `AiModelsMasterTable.tsx` displays static text with ellipses (`"Testing..."` / `"Test en cours..."`) during connection testing.
- **Unlocalized `Tester` error / timeout:**
  - `useAiModelsSectionController.ts` stores the test error in `operationError` (top-of-page global banner) with no client-side `AbortSignal.timeout` safety net for the `15 s` server timeout.
- **Bug 2 (Reindexing panel visible with `0` indexed documents):**
  - `RagReindexStatusResponse` does not return the real PG18 count (`kb_chunks`, `kb_documents`), and `AiModelReindexPanel.tsx` remains visible (`Ready (0%)`) immediately on open or after adding/changing an embedding model even with `0` indexed documents.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis & Reference Search (`repo: /home/romain/Documents/Projects/ORCIA`):**
  - `evaluate_ai_model_delete_impact_pg18` / `delete_or_drain_ai_model_mapping_pg18`: called only by `apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py` and re-exported by `sql_ai_model_mappings.py` (+ `test_story_17_5_*` tests).
  - `AiModelsMasterTable`: mounted by `apps/web/src/routes/SettingsAiModelsSection.tsx` (and tests `story-17-5`, `story-19-5`, `story-24-6`).
  - `AiModelReindexPanel`: mounted by `SettingsAiModelsSection.tsx`.
  - `buildFallbackMappingsFromProps`: imported only by `apps/web/src/routes/useAiModelsSectionController.ts`.
  - Ad-hoc spinners detected in `packages/ui/src/` and `apps/web/src/`: `apps/web/src/components/ShellAuthFallbackView.tsx:32` (`animate-spin ... border-t-transparent`), as well as the text loading indicator in `packages/ui/src/primitives/OrciaModelCombobox.tsx:215`.
- **PG18 Schema Check (`workflow_runs` & `kb_documents`/`kb_chunks`):**
  - `ck_workflow_runs_status` constraint (`20261117_0704_story_7_4_post_hoc_audit_and_kill_switch.py`): active/paused statuses = `INITIALIZED`, `RUNNING`, `WAITING_FOR_HUMAN_ARBITRATION`, `WAITING_FOR_HUMAN_GATE`, `PAUSED_CIRCUIT_BREAKER`, `PAUSED_BUDGET_EXCEEDED`, `PAUSED_MAX_RETRIES`, `PAUSED_AUTONOMOUS_ESCALATION` (plus optional extended statuses `WAITING_FOR_HUMAN_ANCHOR`, `WAITING_FOR_PERMISSION`, `PAUSED`).
  - `kb_chunks` filters `chunk_role != 'AST_SYMBOL'` and `kb_documents` filters `indexing_regime != 'CODE_AST_GRAPH'`.
- **Refactoring Opportunities & Size Control (`> 300–400` lines):**
  - `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py` (`416` L) $\rightarrow$ extract `_sql_ai_model_delete_guards.py` (`< 160` L) to bring `sql_ai_model_mutations.py` under `< 280` L.
  - `apps/web/src/features/admin/ai-models/AiModelsMasterTable.tsx` (`411` L) $\rightarrow$ extract `AiModelMappingRowCard.tsx` (`< 200` L) to bring `AiModelsMasterTable.tsx` under `< 260` L.
  - Created a single `<OrciaSpinner />` primitive in `packages/ui/src/primitives/OrciaSpinner.tsx` (`< 70` L) reused everywhere.
  - Extracted `buildAccostageCountsFromStatus` in `platformSetupHydration.ts` to avoid duplication between initial hydration and `refreshAccostage()`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No Alembic migration required: `workspace_llm_tier_mappings`, `workflow_runs`, `inference_attempts`, `kb_documents`, `kb_chunks`, and `rag_reindexing_jobs` tables already have all required columns and constraints.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_ai_model_delete_guards.py` (created) & `sql_ai_model_mutations.py` (`< 280` L):
  - Extracted `evaluate_ai_model_delete_impact_pg18` and `delete_or_drain_ai_model_mapping_pg18` (re-exported from `sql_ai_model_mutations.py` and `sql_ai_model_mappings.py`).
  - Complete removal of the `CAST(spec_jsonb AS TEXT) ILIKE` false positive on `workflow_definitions_v2`.
  - Strict check on active/paused `workflow_runs` joined with `inference_attempts` (`model_name` or `requested_tier`/`resolved_tier` when `is_last_active_for_tier`). Structured `get_logger(...)` logging on any SQL exception (zero silent `except Exception`).
- `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_jobs.py` & `packages/orcia-core/src/orcia_core/rag/reindex.py`:
  - Added `count_indexed_corpus_pg18(conn)` counting non-AST chunks (`kb_chunks`) and non-AST documents (`kb_documents`) in PG18.

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/ai_models_hub.py`:
  - Added `indexed_chunks_count: int = 0` and `indexed_documents_count: int = 0` to `RagReindexStatusResponse`.
- `apps/api/src/orcia_api/routers/_ai_models_reindex_helpers.py`:
  - Systematically populated `indexed_chunks_count` and `indexed_documents_count` from `count_indexed_corpus_pg18` in `fetch_reindex_status_response`.
- `packages/api-client/`:
  - OpenAPI `0-diff` regeneration via `.venv/bin/python scripts/export_openapi.py`.
  - Optional `signal?: AbortSignal` support in `createRequestJson` (`helpers.ts`) and `testAiModelMapping(mappingId, { signal })` (`domains/aiModelsHub.ts`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/primitives/OrciaSpinner.tsx` (`< 70` L) & `packages/ui/src/index.ts`:
  - Animated circular SVG primitive (`animate-spin`), sizes `xs | sm | md | lg`, strict `currentColor`, `data-testid="orcia-spinner"`.
  - Replaced ad-hoc spinners/indicators in `ShellAuthFallbackView.tsx` and `OrciaModelCombobox.tsx`.
- Deleted `apps/web/src/routes/settingsAiModelsFallback.ts` and removed `buildFallbackMappingsFromProps` / `llmTiers` / `upsertLlmTier` in `SettingsAiModelsSection.tsx` and `useAiModelsSectionController.ts`.
- Added `refreshAccostage()` in `platformSetupStore.tsx` / `platformSetupContextTypes.ts` (resetting `llmTiers` if `models_count === 0` in PG18) and called `await refreshAccostage()` after delete, create, edit, or active/inactive toggle in `useAiModelsSectionController.ts`.
- `AiModelDeleteDialog.tsx`: handled `{ ok: false, errorMessage }` returns and exceptions without closing the modal with `[role="alert"]` banner, and full internationalization via `ai_models_hub_labels.ts` (`Fournisseur` / `Provider`, `Modèle` / `Model`, `Palier` / `Tier`, loading with `<OrciaSpinner />`).
- Split `AiModelsMasterTable.tsx` (`< 260` L) + `AiModelMappingRowCard.tsx` (`< 200` L):
  - `Tester` button showing `<OrciaSpinner size="sm" />` + label without `...` during `isTesting`.
  - Errors/timeouts (`AbortSignal.timeout(16_000)` in `aiModelsApiBridge.ts`) stored per ID in `testErrorsByModelId` and rendered locally under the model card (`<div role="alert" data-testid={`ai-model-test-error-${mapping.id}`}>`).
- `AiModelReindexPanel.tsx`:
  - Returns `null` when `indexed_chunks_count === 0 && total_chunks === 0` and no active (`PENDING`/`IN_PROGRESS`) or failed (`FAILED`) job exists (including after adding/changing an embedding model on an empty corpus).
  - When `>= 1` document/chunk exists in `IDLE` state, displays the real count of indexed excerpts (never `"Ready (0%)"`) and disables `Relaunch reindexing` if no active `embedding` model is configured.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Handled by independent QA)
- **Layer 1a (`tests/unit/`):** `test_story_17_5_ai_models_hub_secrets_and_lifecycle.py`, `test_story_19_7_rag_reindexing_and_blocking.py`, new cases on `_sql_ai_model_delete_guards.py` and `count_indexed_corpus_pg18`.
- **Layer 1b (`apps/web/src/__tests__/`, `packages/ui/src/__tests__/`):** `story-17-5-*`, `story-19-3-*`, `story-19-5-*`, `story-19-7-*`, `gemini-settings-and-assistant.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `<OrciaSpinner />` tests.
- **Layer 2 (`tests/integration/api/`):** `test_story_17_5_ai_models_hub_postgres18.py`, `test_story_19_7_reindexing_and_blocking_postgres18.py` (deleting last model with published `workflow_definitions_v2` and no active run vs `409` block with active run + `kb_chunks`/`kb_documents` count).
- **Layer 3 (Contracts & Static Gates):** `export_openapi.py --check` (`0-diff`), `ruff`, `mypy --strict`, `lint-imports`, `pnpm turbo run lint typecheck`.
- **Layer 5 (Playwright E2E):** `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_ai_model_delete_guards.py` | Created (`165` L) | Extracted PG18 deletion guards (`evaluate_ai_model_delete_impact_pg18`, `delete_or_drain_ai_model_mapping_pg18`), removed `ILIKE` false positive on `workflow_definitions_v2`, strict `409` blocking on active/paused `workflow_runs` joined with `inference_attempts`, and structured `get_logger` logging. |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py` | Modified (`275` L) | Re-exported deletion guards and auto-incremented `fallback_order` across all usages (`chat` & `embedding`) to allow multiple models on the same tier without `500` errors. |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_jobs.py` / `sql_reindex.py` / `reindex.py` | Modified | Added `count_indexed_corpus_pg18(conn)` counting chunks (`chunk_role != 'AST_SYMBOL'`) and documents (`indexing_regime != 'CODE_AST_GRAPH'`) in PG18. |
| `apps/api/src/orcia_api/schemas/ai_models_hub.py` & `routers/_ai_models_reindex_helpers.py` | Modified | Exposed `indexed_chunks_count` and `indexed_documents_count` in `RagReindexStatusResponse` (`GET /api/v1/settings/ai-models/reindex-status`). |
| `packages/api-client/openapi.json` & `src/{generated/schema.ts,helpers.ts,domains/aiModelsHub.ts}` | Modified | `0-diff` OpenAPI regeneration, `signal?: AbortSignal` support in `createRequestJson` and `testAiModelMapping`. |
| `packages/ui/src/components/icons/OrciaSpinnerSvg.tsx` & `packages/ui/src/primitives/OrciaSpinner.tsx` & `packages/ui/src/index.ts` | Created / Modified | Unified `<OrciaSpinner size="xs\|sm\|md\|lg" />` primitive (`data-testid="orcia-spinner"`, `currentColor`) compliant with Audit Gate 1 (`0` orphan SVGs outside `components/icons/`). |
| `packages/ui/src/primitives/{OrciaModelCombobox,PlatformAuthSettingsCard,RemoteServiceTestBenchAndMcpExposureView}.tsx` & `components/SourceLineInspectorDrawer.tsx` | Modified | Replaced `100%` of ad-hoc CSS indicators / `⏳` / loading hourglasses with `<OrciaSpinner />` (`0` `animate-spin` outside `OrciaSpinner.tsx`). |
| `apps/web/src/routes/settingsAiModelsFallback.ts` | Deleted | Definitive elimination of the RAM fallback (`buildFallbackMappingsFromProps`) in the AI Models Hub. |
| `apps/web/src/components/{ShellAuthFallbackView,platformSetupContextTypes,platformSetupHydration,platformSetupStore}.tsx` & `routes/{settings,SettingsAiModelsSection,useAiModelsSectionController}.ts` | Modified | Added `refreshAccostage()` resetting `hasModels` / `llmTiers` if `models_count === 0`, removed dead props `llmTiers`/`upsertLlmTier`, `16 s` client timeout, and per-model `testErrorsByModelId` storage. |
| `apps/web/src/features/admin/ai-models/{AiModelMappingRowCard.tsx,AiModelsMasterTable.tsx,AiModelDeleteDialog.tsx,AiModelConfigModal.tsx,AiModelReindexPanel.tsx,aiModelsApiBridge.ts}` & `auth/SettingsAuthenticationSection.tsx` & `i18n/locales/ai_models_hub_labels.ts` | Created / Modified | Split `AiModelMappingRowCard.tsx` (`184` L), `<OrciaSpinner />` without `...` on `Tester`, localized errors/`16 s` timeout (`ai-model-test-error-${id}`), `[role="alert"]` (`ai-model-delete-error`) + full i18n in `AiModelDeleteDialog`, strict hiding of `AiModelReindexPanel` at `0` documents/chunks (`null`, zero `"Ready (0%)"`). |
| `tests/unit/test_story_25_4_ai_model_delete_and_reindex_empty.py`, `tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py`, `tests/unit/test_e2e_sql_coverage_audit.py` | Created / Modified | Unit & real PG18 (`create_app()` without overrides) coverage for deletion guards, `fallback_order`, `count_indexed_corpus_pg18`, and empty `0/0` reindex status. |
| `apps/web/src/__tests__/story-25-4-spinner-localized-timeout-and-delete.test.tsx`, `setup/{aiModelsAndToolsMockHandlers,authAndBootstrapMockHandlers,mockBackendState}.ts`, `story-17-5-*`, `story-19-3-*`, `gemini-settings-and-assistant.test.tsx`, `i18n-and-shell.test.tsx` | Created / Modified | Real `<RouterProvider>` validation (`OrciaSpinner` without `...`, localized error/`16 s` timeout, deletion + `F5` survival without resurrection, EN i18n delete modal + `[role="alert"]`, `AiModelReindexPanel` hiding). |
| `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts` | Modified | Real PG18 browser verification: `ai-model-reindex-panel` hidden at `0` docs, `<OrciaSpinner />` on `Tester`, HTTP `500` error localized under tested model, deletion of all models (`COUNT(*) == 0` in PG18), and survival across `page.reload()` + `reloadColdFromPg`. |

### 3.2 Metrics, Figures & Quality
- **Story 25.4 Targeted Python Coverage (`pytest --cov`):** **`98.06%`** (`46 passed`, `--cov-fail-under=90` threshold met):
  - `_sql_ai_model_delete_guards.py`: `100%` (`50/50` stmts, `14/14` branches)
  - `sql_ai_model_mutations.py`: `97%` (`62/62` stmts, `8/10` branches)
  - `sql_reindex.py`: `100%` (`5/5` stmts)
  - `sql_reindex_jobs.py`: `96%` (`56/58` stmts, `11/12` branches)
  - `reindex.py`: `100%` (`39/39` stmts, `8/8` branches)
- **Static Quality & Architecture:**
  - `ruff check .` & `ruff format --check .`: `0` errors (`1,337` files formatted).
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `0` errors (`579` source files).
  - `lint-imports`: `5 contracts kept, 0 broken` (`622` files, `4,497` dependencies).
  - `scripts/export_openapi.py --check`: `0-diff`.
  - `lint_spine.py`: `ok: true, 0 findings`.
  - `gitnexus_detect_changes({ repo: "/home/romain/Documents/Projects/ORCIA", scope: "all" })`: `changed_count: 7`, `changed_files: 43`, `affected_count: 1483`, `risk_level: "critical"` (expected scope `PlatformSetupContextValue`, `useAiModelsSectionController`, `AiModelsMasterTableProps`, `AiModelDeleteDialogProps`, `ai_models_hub_labels`).
  - Audit `grep -rn "animate-spin" packages/ui/src apps/web/src` (excluding tests): `1` single occurrence in `packages/ui/src/primitives/OrciaSpinner.tsx`.

### 3.3 Test Pyramid Validation (`AD-17` — 5 Layers + Security)
- **Layer 1a (Python Unit, Security & Evals):** `tests/unit tests/security tests/evals` green (`1,051 passed`), including `test_story_25_4_ai_model_delete_and_reindex_empty.py` (`7/7`).
- **Layer 1b (`pnpm turbo run lint typecheck test`):** **`9/9` tasks succeeded** — `@orcia/ui` (`34` files, `136/136` tests), `@orcia/api-client` (`3` files, `13/13` tests), `@orcia/web` (`65` files, `254/254` tests including `3/3` on `story-25-4-spinner-localized-timeout-and-delete.test.tsx` under real `<RouterProvider>`).
- **Layer 2 (`HTTP ➔ PostgreSQL 18` `testcontainers` Vertical Integration):** `test_story_17_5_ai_models_hub_postgres18.py` (`2/2`, including `test_ai_models_hub_delete_without_false_positive_and_empty_reindex_status_pg18` on real `create_app()` without overrides) and `test_story_19_7_reindexing_and_blocking_postgres18.py` (`6/6`) green.
- **Layer 3 (Contracts & Showcase Sync):** `export_openapi.py --check` (`0-diff`), `sync_site_catalog.py --check` & `check_implementation_docs.py` (`0` errors).
- **Layer 5 (Playwright E2E `--project=desktop-cockpit`, `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-story-25-4`):** **`10 passed (2.4m)`** across `16-ai-models-reindex-connectors-and-broker.spec.ts` (`4/4`), `01-day0-boot-and-f5-persistence.spec.ts` (`2/2`), and `shell.spec.ts` (`4/4`).
