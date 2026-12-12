# Story 25.5 — Decoupling `Mon Assistant` without an Embedding Model, Targeted Blocking of RAG Sources (`POST /datasources` + UI) & Epic 25 Closure

- **Date:** 2026-11-20
- **Story / Sprint Key:** `25-5-decouplage-assistant-sans-modele-semantique-blocage-sources-rag-et-cloture-epic-25` (`Epic 25`)
- **Capability(ies):** `CAP-011`, `CAP-022`, `CAP-074`, `CAP-075`, `CAP-076`, `CAP-180`, `CAP-190` — classification: `feature`
- **Author / Context:** Implementation of `Story 25.5` (`Epic 25` closure) in compliance with the Epic 25 amendment of **`AD-24`** (`ARCHITECTURE-SPINE.md`, 20/11/2026) and requirements `AD-8`, `AD-15`, `AD-16`, `AD-17`, `AD-19`, `FR-1`, `FR-14`, `FR-23`, `FR-33`, `FR-34`.
- **Associated Commits:** *(implementation in progress — uncommitted)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Current Behavior:**
  - Following Epic 19 (`AD-24`), the FastAPI `require_rag_available` dependency is injected on `Mon Assistant` routes (`/api/v1/assistant/chat`, `/api/v1/assistant/chat/stream`, `/api/v1/assistant/three-speed/turn`, `/api/v1/assistant/three-speed/stream`, `/api/v1/assistant/threads/{thread_id}/turns`) and on `GET /api/v1/search`. When no active GLOBAL embedding model exists (or during semantic reindexing), `Mon Assistant` is materially blocked on the backend (`HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` / `HTTP 503 ERR_RAG_REINDEX_IN_PROGRESS`) and on the UI (`assistantInputBlocked = true`, input field and send button disabled).
  - At the same time, adding a documentary source requiring vector RAG via `POST /api/v1/workspaces/{workspace_id}/datasources` (`create_workspace_datasource_on_postgres18`) is not yet blocked upon creation: the SQL insert succeeds and the `422 ERR_NO_ACTIVE_EMBEDDING_MODEL` error only appears later during `/sync`; on the UI (`WorkspaceSourceAttachModal`), RAG documentary natures remain selectable without any warning or redirect to `/settings/ai-models`.
  - Finally, the `/api/v1/assistant/three-speed/turn` and `/stream` bridge does not filter `usage = 'chat'` in `resolve_decrypted_ai_model_for_tier_pg18`, and in real runtime with no active `chat` model configured it silently falls back to deterministic fallback synthesis instead of returning an explicit RFC 9457 error (`422 ERR_TIER_MODEL_NOT_CONFIGURED`).
- **Expected Behavior (`AD-24` amended Epic 25):**
  1. **`Mon Assistant` immediately usable as soon as an active `chat` model is configured:** `Mon Assistant` no longer requires an embedding model or a pause during reindexing. When `embedding_port is None`, `AssistantAgentService` / `AssistantHarness` and the LLM bridge normally execute Identity, Role/Persona, SQL Glossary/Ontology, History, and real SSE streaming on the active `chat` model with `rag_chunks = []` / empty documentary citations (`0` `422 ERR_NO_ACTIVE_EMBEDDING_MODEL` or `503` errors). On the UI, a clean **non-blocking** notice (`data-testid="assistant-rag-inactive-notice"`) informs the user that direct chat and glossary are active while document search requires a semantic model (link to `/settings/ai-models`). If **`0` `chat` models** are active, input is blocked on the UI and the API returns `HTTP 422 ERR_TIER_MODEL_NOT_CONFIGURED` in real runtime.
  2. **Federated search (`GET /api/v1/search`):** PG18 lexical Speed-1 remains active at `0` embedding models; vector Speed-2 is cleanly skipped when `embedding_port is None`.
  3. **`require_rag_available` strictly reserved for pure vector RAG routes:** `/api/v1/ontology-rag/rag/search` and `/api/v1/ontology-rag/rag/index-db-ddl`.
  4. **Targeted blocking of RAG sources right at `POST /datasources` & UI:** when `source_nature != 'SOURCE_CODE'` and no active GLOBAL `embedding` model exists in DB (`workspace_llm_tier_mappings`), `create_workspace_datasource_on_postgres18` rejects creation **before any `INSERT`** with `NoActiveEmbeddingModelError` (`HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL`), while preserving creation and syncing of `SOURCE_CODE` sources (embedding-free GitNexus AST). On the UI (`WorkspaceSourceAttachModal` + `WorkspaceSourcesRagTab`), RAG documentary natures are disabled with an explicit notice (`data-testid="datasource-rag-embedding-required-notice"`) and link to `/settings/ai-models`, `SOURCE_CODE` remains selectable and creatable, and any `422` RFC 9457 error returned by the API is displayed in `[role="alert"]`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`npx gitnexus analyze` + `gitnexus_query` + exhaustive AST/grep audit on `ORCIA`):**
  - GitNexus index refreshed to `42,763` nodes / `261,005` edges / `1,478` flows.
  - **`require_rag_available` (`apps/api/src/orcia_api/dependencies/portal_and_assistant.py`):** `8` FastAPI injection points identified:
    - `2` pure RAG routes to **keep**: `ontology_and_rag.py` (`search_hybrid_rag`, `index_db_ddl_schema`).
    - `5` Assistant routes to **switch to `get_optional_embedding_port`**: `assistant.py` (`assistant_chat_turn`, `assistant_chat_stream`), `assistant_workspace.py` (`execute_three_speed_turn_endpoint`, `stream_three_speed_turn_endpoint`), `assistant_workspace_folders.py` (`send_collaborative_thread_turn_endpoint`).
    - `1` federated search route to **switch to `get_optional_embedding_port`**: `portal_and_help.py` (`execute_two_speed_federated_search`).
  - **`get_embedding_port` (`apps/api/src/orcia_api/dependencies/portal_and_assistant.py`):** used by `require_rag_available`, `dependencies/__init__.py`, and `dependencies/_core_providers.py` (`dependency_overrides` inspection).
  - **`create_workspace_datasource_on_postgres18` (`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py`):** called by `apps/api/src/orcia_api/routers/workspace_datasources.py:180` (`POST /api/v1/workspaces/{workspace_id}/datasources`), re-exported by `sql_workspace_datasources.py` and `orcia_core.bootstrap`.
  - **`useActiveEmbeddingModelStatus` (`apps/web/src/features/inbox/useActiveEmbeddingModelStatus.ts`):** consumed by `useInboxPanelController.ts`, and reusable for `WorkspaceSourcesRagTab.tsx` (DRY factorization).
- **Observed File Sizes & Preventive Splitting (`< 300–350` L):**
  - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py` (`430` L) $\rightarrow$ split into `sql_workspace_datasources_mutations.py` (`< 280` L) + `_sql_workspace_datasources_sync.py` (`< 220` L) re-exported by `sql_workspace_datasources.py`.
  - `apps/api/src/orcia_api/dependencies/portal_and_assistant.py` (`315` L) $\rightarrow$ extracted `_rag_availability_guards.py` (`< 180` L) to keep `portal_and_assistant.py` (`< 210` L) and maintain a clean separation with `get_optional_embedding_port`.
  - `apps/api/src/orcia_api/routers/workspace_datasources.py` (`343` L) $\rightarrow$ slimmed to `< 340` L.
  - `apps/web/src/features/inbox/index.tsx` (`369` L) $\rightarrow$ split by extracting subcomponent `InboxActiveTraceAndTurns.tsx` (or `InboxAssistantHeaderAndPanels.tsx`, `< 150` L) to bring `inbox/index.tsx` under `< 270` L.
- **Refactoring Opportunities (`DRY`):**
  - Extracted shared SQL guard `assert_active_global_embedding_model_for_rag_source` used by `create_workspace_datasource_on_postgres18`, `update_workspace_datasource_on_postgres18` (when switching to a RAG nature), and `trigger_workspace_datasource_sync_on_postgres18` (with `AWAITING_EMBEDDING_MODEL` status only when syncing an already existing source).
  - Reused the `useActiveEmbeddingModelStatus` hook (enriched with `hasActiveChatModel`) between `Mon Assistant` (`useInboxPanelController.ts`) and `Mes Espaces › Sources` (`WorkspaceSourcesRagTab.tsx`).
  - Centralized 100% of new UI labels and error messages in `i18n` dictionaries (`assistant_labels.ts`, `epic18_sources_labels.ts`) and `formatRfc9457ErrorToBanner.ts` (zero hardcoded `isFr ? ... : ...` ternaries in components).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No new Alembic migration required: `workspace_llm_tier_mappings.usage` (`20261115_2105`), `workspace_datasources.source_nature` (`20261114_1801`), `kb_chunks.embedding_model_id` (`20261115_2206`), and `rag_reindexing_jobs` (`20261115_2307`) columns already exist in PostgreSQL 18.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/orchestration/assistant_agent.py`:
  - Add optional parameter `embedding_available: bool | None = None` on `run_conversation_turn` and `stream_conversation_turn_sse`.
  - At node `3_PARALLEL_FAN_OUT`, when `embedding_available is False` (or if `self._vector_store.hybrid_search` raises `NoActiveEmbeddingModelError` / `RagReindexInProgressError`), cleanly skip the `pgvector` / `VectorStorePort` call and return `vector_hits = ()`, and exclude the `"kb"` source from `fetch_context_slices` when `embedding_available is False` to prevent any RAG documentary citation while vector search is inactive.
- `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_queries.py`:
  - Strictly filter `AND usage = 'chat'` in `resolve_decrypted_ai_model_for_tier_pg18` and prioritize the exact tier before falling back to any other active GLOBAL `chat` model (`ORDER BY CASE WHEN inference_tier = :tier THEN 0 ELSE 1 END, fallback_order ASC, created_at ASC LIMIT 1`), guaranteeing an `embedding` model alone is never used for chat and a single active `chat` model on any tier unlocks `Mon Assistant`.
- `packages/orcia-core/src/orcia_core/rag/errors.py` & `packages/orcia-core/src/orcia_core/rag/reindex.py`:
  - Update `ERR_RAG_REINDEX_IN_PROGRESS` messages to state that documentary search and RAG ingestion are temporarily unavailable (without wrongly stating that Mon Assistant is blocked).
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py` & `_sql_workspace_datasources_sync.py` & `sql_workspace_datasources.py`:
  - Split the `430` L file into `sql_workspace_datasources_mutations.py` (`< 280` L) and `_sql_workspace_datasources_sync.py` (`< 220` L).
  - In `create_workspace_datasource_on_postgres18`, whenever `resolved_nature != 'SOURCE_CODE'`, check existence of an active GLOBAL `embedding` model in `workspace_llm_tier_mappings` (`SELECT id FROM workspace_llm_tier_mappings WHERE usage = 'embedding' AND is_active = TRUE AND scope_level = 'GLOBAL' LIMIT 1`, preceded by `to_regclass('workspace_llm_tier_mappings')`); if absent, immediately raise `NoActiveEmbeddingModelError` before any `INSERT`.

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/dependencies/_rag_availability_guards.py`, `portal_and_assistant.py` & `__init__.py`:
  - Extract `get_embedding_port`, `get_optional_embedding_port` (returns `EmbeddingPort | None` catching `NoActiveEmbeddingModelError` and `RagReindexInProgressError`, and respects `dependency_overrides[get_embedding_port]`), and `require_rag_available` into `_rag_availability_guards.py` and re-export them from `portal_and_assistant.py` and `orcia_api.dependencies`.
- `apps/api/src/orcia_api/routers/assistant.py`, `assistant_workspace.py`, `assistant_workspace_folders.py`, `portal_and_help.py`:
  - Replace `Depends(require_rag_available)` with `Depends(get_optional_embedding_port)` on the 5 Assistant routes and `GET /api/v1/search`.
  - In `portal_and_help.py` (`GET /api/v1/search`), keep lexical Speed-1 active when `_embedding_port is None` and pass `include_speed2=include_speed2 and (_embedding_port is not None)` to skip vector Speed-2.
  - In `assistant_workspace.py` (`/three-speed/turn` and `/three-speed/stream`), when running in live non-cassette mode (`can_call_live and not use_cassette`), raise `TierModelNotConfiguredError` (`HTTP 422 ERR_TIER_MODEL_NOT_CONFIGURED`) if no active `chat` model is resolved.
  - In `assistant_llm_resolver.py`, exclude any `usage == "embedding"` item from `extract_tier_endpoint_from_dict` and also resolve via `ai_models_hub_service` if `db_engine is None`.
- `apps/api/src/orcia_api/routers/ontology_and_rag.py`:
  - Strictly retain `Depends(require_rag_available)` on `/rag/search` and `/rag/index-db-ddl`.
- `apps/api/src/orcia_api/routers/workspace_datasources.py`:
  - Stay `< 340` L and rely on `create_workspace_datasource_on_postgres18` to return `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` in RFC 9457 before any insertion of a non-`SOURCE_CODE` source without an `embedding` model.

### 2.4 User Interface & Experience (`apps/web/`)
- `apps/web/src/features/inbox/useActiveEmbeddingModelStatus.ts`:
  - Query `listAiModelMappings({ is_active: true })` to expose `{ hasActiveEmbeddingModel, hasActiveChatModel, isLoaded }` (maintaining compatibility with existing tests).
- `apps/web/src/features/inbox/useInboxPanelController.ts`, `InboxDisabledBanner.tsx`, `AssistantNoEmbeddingBanner.tsx`, `AssistantReindexingBanner.tsx`, `index.tsx` + `InboxActiveTraceAndTurns.tsx`:
  - Define `assistantInputBlocked = !hasActiveChatModel` (never block due to missing `embedding` model or during reindexing once an active `chat` model exists).
  - If `!hasActiveChatModel`: display blocking `role="alert"` banner (`data-testid="assistant-no-chat-model-banner"`) with `/settings/ai-models` link.
  - If `hasActiveChatModel` and (`!hasActiveEmbeddingModel` or reindexing in progress / failed): display a clean **non-blocking** informational notice (`role="status"`, `data-testid="assistant-rag-inactive-notice"`) via FR/EN `i18n` dictionaries (zero hardcoded ternaries) with link to `/settings/ai-models`.
  - Split `apps/web/src/features/inbox/index.tsx` (`369` L $\rightarrow$ `< 270` L) by extracting `InboxActiveTraceAndTurns.tsx`.
- `apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx` & `sources/WorkspaceSourceAttachModal.tsx`:
  - Consume `useActiveEmbeddingModelStatus()` in `WorkspaceSourcesRagTab` and pass `hasActiveEmbeddingModel` and `onNavigateToAiModels={() => navigateToRoute("/settings/ai-models")}` to `WorkspaceSourceAttachModal`.
  - In `WorkspaceSourceAttachModal`, if `!hasActiveEmbeddingModel`, disable RAG natures (`DOCUMENT_KB`, `WORK_TRACKER`, `RELATIONAL_SCHEMA`), preselect `SOURCE_CODE` on creation, show explicit notice `data-testid="datasource-rag-embedding-required-notice"` with link to `/settings/ai-models`, and display any `422` RFC 9457 error in `[role="alert"]` without silently closing the modal.
  - In `WorkspaceSourcesRagTab`, use `formatRfc9457ErrorToBanner` and display API errors (`422`, etc.) in a `[role="alert"]` banner.
- `apps/web/src/i18n/locales/assistant_labels.ts`, `epic18_sources_labels.ts`, `apps/web/src/lib/formatRfc9457ErrorToBanner.ts`:
  - Add FR/EN localized entries for `assistantNoChatModel`, `assistantRagNotice`, `assistantReindexing`, `epic18Sources.modal.ragEmbeddingRequired*`, and `ERR_TIER_MODEL_NOT_CONFIGURED` / `ERR_NO_ACTIVE_EMBEDDING_MODEL`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — To be handled by independent QA subagent)
- **Layer 1a (Python Unit `tests/unit/`):**
  - `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py`: update the route list requiring `require_rag_available` (`/rag/search`, `/rag/index-db-ddl`) vs `get_optional_embedding_port` (5 Assistant routes + `/search`).
  - `tests/unit/test_story_19_6_rag_blocking_and_embedding_model.py` & `tests/unit/test_story_19_7_rag_reindexing_and_blocking.py`: verify `Mon Assistant` and `GET /search` (Speed-1) remain active at `0` embeddings and during reindexing, while `POST /datasources` (non-`SOURCE_CODE`) and `/rag/search` / `/rag/index-db-ddl` return `422` / `503`.
  - New `Story 25.5` unit test (assistant `0` embedding + `1` chat, `0` chat -> `422`, RAG `POST /datasources` blocked vs `SOURCE_CODE` allowed).
- **Layer 1b (TS Unit / Components `Vitest`):**
  - `apps/web/src/__tests__/story-19-6-assistant-no-embedding-blocking-and-f5.test.tsx` & `story-19-7-reindexing-banner-hub-and-f5.test.tsx`: adapt assertions to the new decoupling (`1` chat + `0` embedding $\rightarrow$ active input + `assistant-rag-inactive-notice`; `0` chat $\rightarrow$ blocked input), and test `WorkspaceSourcesRagTab` / `WorkspaceSourceAttachModal`.
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18`):**
  - `tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py`, `test_story_19_7_reindexing_and_blocking_postgres18.py`, `test_story_18_1_workspace_sources_postgres18.py`, `test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py`, `test_story_22_1_workspaces_permissions_pg18.py`, `test_story_24_2_triggers_dna_waivers_postgres18.py`: verify PG18 cases without embedding model (`POST /datasources` RAG rejected `422` before `INSERT` vs `SOURCE_CODE` persisted in PG18).
- **Layer 3 (OpenAPI 3.1 Contracts, `lint-imports`):** `scripts/export_openapi.py --check`, `lint-imports`.
- **Layer 5 (Playwright E2E):** `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts`, `16-ai-models-reindex-connectors-and-broker.spec.ts`, `17-workspace-sources-codegraph-dna-and-ontology.spec.ts`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Created / Modified / Refactored) | Summary Description |
| :--- | :--- | :--- |
| `apps/api/src/orcia_api/dependencies/_rag_availability_guards.py` | Created (Refactoring) | Extracted RAG guards (`get_embedding_port`, `get_optional_embedding_port`, `require_rag_available`); Assistant decoupling (`AD-24` amended Epic 25). |
| `apps/api/src/orcia_api/dependencies/portal_and_assistant.py` | Modified | Re-exported `get_optional_embedding_port` and `require_rag_available`. |
| `apps/api/src/orcia_api/routers/assistant.py`, `assistant_workspace.py`, `portal_and_help.py` | Modified | Injected `get_optional_embedding_port` on the 5 Assistant routes and `GET /api/v1/search` (lexical Speed-1 unlocked without embedding). |
| `apps/api/src/orcia_api/routers/assistant_llm_resolver.py` | Modified | Strict `usage="chat"` filtering when resolving the chat model. |
| `apps/api/src/orcia_api/routers/workspace_datasources.py` | Modified | `422 ERR_NO_ACTIVE_EMBEDDING_MODEL` blocking for any nature `!= SOURCE_CODE` without an active GLOBAL `embedding` model. |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_agent.py` | Modified | Excluded documentary RAG when `embedding_available=False` (`rag_active=False`, empty citations, normal chat response). |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py` & `_sql_workspace_datasources_sync.py` | Refactored / Modified | `< 300` L split and SQL guard `assert_active_global_embedding_model_for_rag_source` before `INSERT`/`UPDATE` outside `SOURCE_CODE`. |
| `apps/web/src/features/shared/useActiveEmbeddingModelStatus.ts` | Created (DRY Factorization) | Shared hook exposing `hasActiveEmbeddingModel` and `hasActiveChatModel` from `/api/v1/settings/ai-models/mappings?is_active=true`. |
| `apps/web/src/features/inbox/index.tsx`, `InboxActiveTraceAndTurns.tsx`, `useInboxPanelController.ts`, `InboxDisabledBanner.tsx`, `AssistantNoEmbeddingBanner.tsx` | Refactored / Modified | Split `inbox/index.tsx` (`261` L), `assistantInputBlocked = !hasActiveChatModel`, non-blocking notice `assistant-rag-inactive-notice`, and blocking banner `assistant-no-chat-model-banner`. |
| `apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx`, `sources/WorkspaceSourceAttachModal.tsx`, `index.tsx`, `WorkspaceStudioCardsAndDetailView.tsx` | Modified | UX blocking of RAG natures without an `embedding` model, `SOURCE_CODE` preselection, RFC 9457 alert `[role="alert"]`, and explicit honoring of `initialWorkspaceId` on `/workspaces/$wsId/sources`. |
| `apps/web/src/components/useShellContainerState.ts`, `ShellContainer.tsx` | QA Fix | `!isAuthHydrating && !isInitialLoading` guard preventing premature switching of `activeScopeId` before complete RBAC role hydration. |
| `apps/web/src/i18n/locales/assistant_labels.ts`, `epic18_sources_labels.ts`, `lib/formatRfc9457ErrorToBanner.ts` | Modified | FR/EN `i18n` dictionaries and RFC 9457 labels (`ERR_TIER_MODEL_NOT_CONFIGURED`, `ERR_NO_ACTIVE_EMBEDDING_MODEL`). |
| `tests/unit/test_story_25_5_assistant_without_embedding_and_datasource_guard.py`, `test_assistant_and_rag_routes_require_rag_guard_audit.py`, `test_story_25_4_ai_model_delete_and_reindex_empty.py`, `test_epic_9_story_9_2_accostage_and_first_user.py`, `test_story_19_2_*`, `test_story_19_5_*`, `test_story_19_6_*`, `test_story_19_7_*`, `test_epic_25_guards_and_helpers_coverage.py`, `test_zero_fictional_data_and_mocks_in_prod.py`, `tests/security/test_story_25_4_ai_models_rbac_isolation.py`, `test_story_25_1_personal_workspace_isolation.py` | Created / Modified | AST/FastAPI `AD-24` audits, `42P01` vs `RuntimeError` proof, `PLATFORM_ADMIN` AI Models RBAC (`403` `CONTRIBUTOR` even with `?actor_role=PLATFORM_ADMIN`), `PRIVATE_USER` isolation even among `PLATFORM_ADMIN`s, `>= 90%` coverage, and hermetic Redis/PG isolation. |
| `tests/integration/api/test_story_25_5_assistant_chat_only_and_rag_guard_postgres18.py`, `test_story_17_5_*`, `test_story_19_3_*`, `test_story_19_5_*`, `test_story_19_6_*`, `test_story_19_7_*`, `test_story_25_1_*`, `test_story_17_4_*` | Created / Modified | Real `create_app()` vertical integration on PostgreSQL 18 + Redis 7.4 `testcontainers`: `409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS` on `workflow_runs × inference_attempts`, `PATCH /datasources` `SOURCE_CODE -> DOCUMENT_KB` (`422 ERR_NO_ACTIVE_EMBEDDING_MODEL`), verified `SELECT`s. |
| `apps/web/src/__tests__/story-25-5-assistant-unlocked-and-rag-source-blocked.test.tsx`, `story-25-4-spinner-localized-timeout-and-delete.test.tsx`, `story-19-6-*`, `story-19-7-*`, `story-23-2-*`, `vitestConnectorsMockHandlers.ts`, `setup/transportAndOpenApiValidator.ts` | Created / Modified | Component tests under real `<RouterProvider>`: real `DOMException("The operation timed out.", "TimeoutError")` rejection, `scope_level === "GLOBAL" && !draining` filter in `useActiveEmbeddingModelStatus`, and `POST /datasources` `422` contract. |
| `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts`, `10-command-palette-search.spec.ts`, `16-ai-models-reindex-connectors-and-broker.spec.ts`, `17-workspace-sources-codegraph-dna-and-ontology.spec.ts`, `21-*`, `support/embeddingModel.ts` | Modified | Epic 25 Playwright E2E campaign after `pnpm db:reset`. |

### 3.2 Metrics, Figures & Quality (Post-`VALIDATE` Review)
- **Targeted Python coverage across the 9 modified modules** (`coverage.py` with `--fail-under=90`): **96%** overall (`_rag_availability_guards.py`: **94%**, `_ai_models_helpers.py`: **99%**, `_finops_auth_guards.py`: **96%**, `_finops_scope_guards.py`: **97%**, `_sql_workspace_datasources_sync.py`: **99%**, `sql_workspace_datasources_mutations.py`: **97%**, `_sql_ai_model_delete_guards.py`: **98%**, `sql_ai_model_mutations.py`: **97%**, `assistant_agent.py`: **93%**).
- **Full Python Suite (`unit` + `security` + `evals`):** **`1066 passed`**, `0 failed`.
- **PG18 `testcontainers` Integration (Post-Epic 25 Review):** **`14 passed`**, `0 failed` (`test_story_17_5_*`, `19_3_*`, `19_5_*`, `19_6_*`, `19_7_*`, `25_1_*`, `25_5_*`).
- **Turbo / Frontend TypeScript:** **`9/9` tasks succeeded** (`@orcia/api-client`: **`20/20`**, `@orcia/ui`: **`136/136`**, `@orcia/web`: **`66/66` test files, `260/260` Vitest tests passed**).
- **Static Quality & Architecture:**
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **0 errors** (`1343` files formatted)
  - `.venv/bin/mypy --strict`: **0 errors** (`581` source files)
  - `.venv/bin/lint-imports`: **`5 contracts kept, 0 broken`**
  - `scripts/export_openapi.py --check`: **`0-diff`**
  - `lint_spine.py`: **`ok: true, total_findings: 0`**

### 3.3 Full-Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guards)
- **Layers 1a & 1b (Python Unit & Vitest):** AST audits verifying strict `require_rag_available` on `/ontology-rag/rag/search` and `/rag/index-db-ddl` vs `get_optional_embedding_port` on the 5 Assistant routes and `/search`, `usage="chat"` filtering, `422 ERR_NO_ACTIVE_EMBEDDING_MODEL` rejection before `INSERT`/`UPDATE` for RAG sources vs `SOURCE_CODE` allowance, strict `42P01` (`UndefinedTableError`) tolerance vs `RuntimeError` propagation, real `DOMException(..., "TimeoutError")` test, `GLOBAL && !draining` filter, and full validation under real `<RouterProvider>`.
- **Layer 2 (Real `create_app()` PG18 Vertical Integration):** `14 passed` on `pgvector:pg18` + `redis:7.4.2-alpine` containers confirming `200` on chat-only Assistant and Speed-1 `/search`, `422` + `SELECT COUNT(*) == 0` on `DOCUMENT_KB`, `PATCH /datasources` `SOURCE_CODE -> DOCUMENT_KB` rejection (`422`), `201` + persisted row on `SOURCE_CODE`, and `409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS` on real `workflow_runs × inference_attempts`.
- **Layer 3 (Contracts & Frontend):** OpenAPI 3.1 `0-diff`, `5/5` `lint-imports` contracts, `9/9` `pnpm turbo run lint typecheck test`.
- **Layer 4 & Security:** included in the `1066 passed` (`$0` `DeterministicCassetteLLM`, SSRF, `403 ERR_OBSERVER_MODE_READ_ONLY`, `PLATFORM_ADMIN` AI Models RBAC rejecting `CONTRIBUTOR` with `403` even with `?actor_role=PLATFORM_ADMIN`, `PRIVATE_USER` isolation on `/datasources` and `/finops/dashboard` even among `PLATFORM_ADMIN`s).
- **Layer 5 (Playwright `--project=desktop-cockpit` after `pnpm db:reset` to `/tmp/orcia-e2e-post-review`):** **`20 passed, 0 failed (5.4m)`** across the 6 critical post-review specs (`shell`, `01`, `02`, `15`, `16`, `17`) with direct PostgreSQL 18 checks and `F5` reload survival.
