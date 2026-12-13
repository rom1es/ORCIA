# Story 9.3 — 2-Speed Federated & Contextual Search `⌘K` (*Zero Layout Shift*, 3 Scopes, 7 Families & Deep-Linking Auto-Focus)

- **Date**: 2026-10-31
- **Story / Sprint Key**: `9-3-recherche-fédérée-contextuelle-cmd-k-à-2-vitesses-zero-layout` (`Epic 9`)
- **Author / Context**: Implementation of the 2-speed federated and contextual search engine (`GET /api/v1/search`, filtered by `PermissionGuard` `AD-21`) and the `@orcia/ui` component `TopHeaderSearchCommand` (`680px × max 480px`) with 3 scope pills (`📍 Cet écran`, `📦 Cet Espace`, `🌐 Tous mes Espaces`), 7 families, Speed 1 lexical search (`< 30 ms`, `0 $`) pinned at the top + Speed 2 semantic search (`halfvec(1024)` + `RRF`, Redis cache `300 s` `search:v2:<ws>:<sha256>`) appended exclusively at the bottom with the `✨ Passage proche` badge (*Zero Layout Shift*), and Deep-Linking Auto-Focus (`Principe A.2`, `AD-8`, `AD-19`, `AD-21`, Component 17).
- **Associated Commits**: `Story 9.3`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- A classic universal `⌘K` search suffers from two major drawbacks in enterprise environments:
  1. If it triggers a vector embedding call on every keystroke, costs and latency skyrocket;
  2. If asynchronous vector results reorder the entire list right as the user presses `Enter ↵`, they cause a visual jump (*Layout Shift*) resulting in clicking the wrong item.
- ORCIA's solution (`Principe A.2`, Component 17 `top-header-search-command`) strictly decouples:
  - **Speed 1 (`As-You-Type`, `< 30 ms`, `0 $`, `debounce 80 ms`)**: lexical search (`PostgreSQL tsvector` + trigrams / `UNION ALL` prefixes) grouped across the **7 families** and **pinned at the top** of each category;
  - **Speed 2 (`450 ms pause`, only if $\ge 3$ words or clicking `✨ Recherche sémantique`)**: hybrid `halfvec(1024)` HNSW + `RRF` (`AD-8`) search cached for `5 min` (`300 s`) in Redis by `(workspace_id, sha256(query_norm))`, whose results (`✨ Passage proche`) are **appended exclusively at the bottom** of each category without ever shifting the keyboard selection index (`↑`/`↓`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_impact` on `repo: "ORCIA"`)**:
  - `HybridRagService` (`packages/orcia-core/src/orcia_core/rag/hybrid_rag_service.py`): `risk: LOW`, `impactedCount: 5`.
- **Refactoring & Line-Count Control Opportunities (`< 300 lines`)**:
  - Created `packages/orcia-core/src/orcia_core/rag/two_speed_search.py` (`< 260 lines`) implementing `TwoSpeedFederatedSearchService` (`PermissionGuard` `AD-21` RBAC filtering, Speed 1 `0 $`, Speed 2 vector + `300 s` Redis cache, Speed 1 vs Speed 2 deduplication, and PostgreSQL 18 `UNION ALL` SQL query).
  - Created the `@orcia/ui` primitive `TopHeaderSearchCommand.tsx` (`< 280 lines`) implementing the `680px × max 480px` modal, the 3 scope pills (`SCREEN`, `WORKSPACE`, `ALL_WORKSPACES`), keyboard active-item preservation when Speed 2 arrives (*Zero Layout Shift*), `Enter ↵` (Deep-Linking + `2 s` Auto-Focus or direct opening of the `❓` Column for `HELP_ACTIONS`), `⌘+Enter` (right-hand side preview), and the footer `💬 Poser la question "..." à Mon Assistant →`.

---

## 2. Implementation Plan

### 2.1 Business Core (`packages/orcia-core/src/orcia_core/rag/two_speed_search.py`)
- Defined the 7 families (`SearchFamilyKey`), the 3 scopes (`SearchScopeMode`), and `TwoSpeedFederatedSearchService`.
- Generated the deterministic Redis cache key `search:v2:{workspace_id}:{sha256(query_norm)}` (TTL `300 s`).

### 2.2 FastAPI Backend Layer & OpenAPI Contracts (`apps/api/`)
- Added `GET /api/v1/search` in `apps/api/src/orcia_api/routers/epic2_ontology_and_rag.py` and the `TwoSpeedSearchHitItem` / `TwoSpeedSearchResponse` schemas in `apps/api/src/orcia_api/schemas/ontology_and_rag.py`.
- Regenerated the OpenAPI 3.1 SDK (`scripts/export_openapi.py` `0-diff`).

### 2.3 Design System (`@orcia/ui`) & Frontend (`apps/web/`)
- Created `packages/ui/src/primitives/TopHeaderSearchCommand.tsx` and added `FR`/`EN` translations in `apps/web/src/i18n/locales/epic9_labels.ts`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/rag/two_speed_search.py` | Created | `TwoSpeedFederatedSearchService` service (3 scopes, 7 families, Speed 1 `0 $`, Speed 2 vector + `300 s` Redis cache, `PermissionGuard` `AD-21` filtering) |
| `apps/api/src/orcia_api/schemas/ontology_and_rag.py` | Modified | `TwoSpeedSearchHitItem` and `TwoSpeedSearchResponse` OpenAPI schemas |
| `apps/api/src/orcia_api/routers/epic2_ontology_and_rag.py` | Modified | `GET /api/v1/search` endpoint |
| `packages/ui/src/primitives/TopHeaderSearchCommand.tsx` | Created | `top-header-search-command` modal (`680px × max 480px`), *Zero Layout Shift*, `Enter ↵` Deep-Linking, `⌘+Enter` preview & handoff to `Mon Assistant` |
| `tests/unit/test_epic_9_story_9_3_two_speed_search.py` | Created | Unit, API, and Redis cache tests for 2-speed search |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**: `>= 90%` on `two_speed_search.py` and `TopHeaderSearchCommand.tsx`.
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/mypy --strict`: `0 errors`
  - `.venv/bin/lint-imports`: `0 broken`
  - `pnpm turbo run lint typecheck test`: `0 errors`

### 3.3 Validation & Testing Procedure (5 `AD-17` Layers)
- **Layer 1 (`pytest` + `Vitest`)**: Verified the 3 scopes (`SCREEN`, `WORKSPACE`, `ALL_WORKSPACES`), the 7 families, the $\ge 3$ word threshold for Speed 2, bottom-append without shifting the keyboard index (*Zero Layout Shift*), `PermissionGuard` (`AD-21`) filtering, `search:v2:<ws>:<sha256>` cache (`TTL 300 s`), and Deep-Linking Auto-Focus (`2000 ms` or opening the `❓` Column).
- **Layer 3 (`OpenAPI 0-diff`)**: `scripts/export_openapi.py --check` (`0 diff`).
