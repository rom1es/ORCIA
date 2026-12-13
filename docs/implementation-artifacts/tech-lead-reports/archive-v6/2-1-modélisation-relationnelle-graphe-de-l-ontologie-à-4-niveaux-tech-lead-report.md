# Story 2.1 — Relational-Graph Modeling of the 4-Level Ontology & Triple Active Execution

- **Date**: 2026-10-25
- **Story / Sprint Key**: `2-1-modélisation-relationnelle-graphe-de-l-ontologie-à-4-niveaux` (`Epic 2`)
- **Author / Context**: Implementation of the 4-level relational-graph ontology (`1_ENTERPRISE`, `2_DOMAIN`, `3_TEAM` along the `Parent Team -> Sub-Team` tree, `3_WORKSPACE`, `4_RUN_EPHEMERAL`), recursive CTE resolution (`< 15 ms`), protection of `immutable: true` axioms (`HTTP 422 ERR_ONTOLOGY_CONFLICT`), and triple active execution (`FR-8`, `AD-7`, `NFR-PERF-3`, `UX-DR12`).
- **Associated Commits**: `Epic 2`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Business, architecture, and engineering teams use different vocabularies to refer to the same critical assets, causing ambiguities in Blackboard deliverables and RAG queries.
- A 4-level hierarchical ontology (`1_ENTERPRISE -> 2_DOMAIN -> 3_TEAM [Parent -> Sub-Team] -> 3_WORKSPACE -> 4_RUN_EPHEMERAL`) must be modeled, resolved in under `15 ms`, and active across 3 planes: Blackboard schema/cardinality validation, Human Profile translation (`6` profiles), and semantic expansion of RAG queries.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - Execution of `gitnexus_impact` on `OrciaErrorCode` (`packages/orcia-core/src/orcia_core/domain/exceptions.py`), `create_app` (`apps/api/src/orcia_api/main.py`), and `createOrciaApiClient` (`packages/api-client/src/index.ts`).
- **Exploration & Key Figures (Database / Containers / Benchmark)**:
  - Measured resolution time for `OntologyHierarchyResolver.resolve_effective_ontology`: `< 0.5 ms` in memory and `< 5 ms` via PostgreSQL 18 recursive CTE (`NFR-PERF-3 < 15 ms`).
- **Factorization Opportunities & Emerging Technical Debt Resolution**:
  - Strict split of the `packages/orcia-core/src/orcia_core/ontology/` domain into 3 dedicated modules (`models.py` 161 lines, `resolver.py` 314 lines, `impact_and_promotion.py` 304 lines), all under the `350 lines` threshold.
  - 100% empty default state (`build_empty_ontology_service()`), deterministic test dataset isolated in `build_seeded_ontology_service()` for automated tests.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- `infra/migrations/versions/0006_story_2_1_ontology_4_levels.py`:
  - Creation of `ontology_concepts`, `ontology_relations`, and `ontology_axioms` tables with `UUIDv7` primary keys and indexes `idx_ontology_concepts_level_scope_term`, `idx_ontology_relations_source_target`, and `idx_ontology_axioms_concept_level`.
  - Full reversibility verified (`upgrade()` and `downgrade()`).

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- `packages/orcia-core/src/orcia_core/ontology/resolver.py`:
  - `build_ontology_resolution_cte_sql()`, `OntologyHierarchyResolver` (4-level merge with `Sub-Team -> Parent Team` inheritance, `OntologyConflictError` rejection on `immutable: true` axiom, Blackboard validation, and RAG expansion), and `ProfileSemanticTranslator`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/ontology_and_rag.py`:
  - Endpoints `GET /api/v1/ontology-rag/state`, `POST /api/v1/ontology-rag/ontology/resolve`, and `POST /api/v1/ontology-rag/ontology/concepts` (returns `HTTP 422 ERR_ONTOLOGY_CONFLICT` with `trace_id` on violation of an `immutable: true` axiom).
- `packages/api-client/`:
  - `0-diff` regeneration via `.venv/bin/python scripts/export_openapi.py`.

### 2.4 User Interface & Experience (`apps/web/`)
- `@orcia/ui` component `OntologyAndKbExplorerPanel` (`packages/ui/src/shell/OntologyAndKbExplorerPanel.tsx`) displaying the `1_ENTERPRISE` to `4_RUN_EPHEMERAL` columns, the Human Profile translation selector, and the default empty state (`ontology-kb-empty-state`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type (Created / Modified / Refactored) | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/0006_story_2_1_ontology_4_levels.py` | Created | `ontology_concepts`, `ontology_relations`, `ontology_axioms` tables |
| `packages/orcia-core/src/orcia_core/ontology/models.py` | Created | Immutable entities of the 4-level ontology |
| `packages/orcia-core/src/orcia_core/ontology/resolver.py` | Created | CTE resolver, `ProfileSemanticTranslator`, and triple active execution |
| `tests/unit/test_ontology_and_what_if.py` | Created | Unit tests, `hypothesis` properties, and FastAPI 422 contract |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**: `97.40%` on `packages/orcia-core` ($\ge 90\%$ required).
- **Measured Performance**: 4-level hierarchical resolution `< 1 ms` (`< 15 ms` required).
- **Static Quality & Architecture**:
  - `ruff check` & `ruff format --check`: `0 warnings`
  - `mypy --strict` & `pnpm typecheck`: `0 errors`
  - `lint_spine.py`: `ok: true, 0 findings`
  - `gitnexus_detect_changes()`: Scope verified and compliant.

### 3.3 Validation & Test Procedure (5 Layers `AD-17`)
- **Layer 1 — Unit & Property-Based Tests (`pytest` + `hypothesis`, `Vitest`)**: `test_ontology_and_what_if.py` + `i18n-and-shell.test.tsx`.
- **Layer 2 — Integration Tests (`testcontainers-python`: PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO)**: `test_real_containers.py` (migrations `0006..0009` + script `05_backfill_ontology_and_rag_graph.py`).
- **Layer 3 — API Contract Tests (`openapi-typescript` 0-diff + `Schemathesis`)**: `test_openapi_contract.py` + `scripts/export_openapi.py`.
- **Layer 4 — AI Orchestration Tests (`DeterministicCassetteLLM`)**: Deterministic validation with no external LLM calls (`$0`).
- **Layer 5 — E2E & Accessibility Tests (`@playwright/test` Desktop `1440x900` & Mobile `390x844`)**: `apps/web/e2e/shell.spec.ts`.
