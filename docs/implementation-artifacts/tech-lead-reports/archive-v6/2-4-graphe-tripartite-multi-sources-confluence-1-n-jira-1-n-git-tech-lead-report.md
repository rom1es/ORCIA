# Story 2.4 — Multi-Source Tripartite Graph (`Confluence 1..N <-> Jira 1..N <-> Git 1..N`) & `[STALE_WARNING]` Alerts (`data-freshness`)

- **Date**: 2026-10-25
- **Story / Sprint Key**: `2-4-graphe-tripartite-multi-sources-confluence-1-n-jira-1-n-git` (`Epic 2`)
- **Author / Context**: Construction of the Multi-Source Traceability Tripartite Graph (`Confluence 1..N <-> Jira 1..N <-> Git 1..N <-> Ontology`) via regex extraction of Jira keys (`[A-Z][A-Z0-9]+-[0-9]+`), `data-freshness` component raising `[STALE_WARNING]` alerts (`TTL_EXPIRED` or `NEWER_JIRA_CONTRADICTION`), and `[DOC_OBSOLETE_SUSPECTED]` qualification during a Doc vs. Code cross-audit (`FR-11`, `AD-8`, `UX-DR12`, `UJ-10`).
- **Associated Commits**: `Epic 2`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- In a *Brownfield* project, a Confluence specification can diverge from Git code following an evolution delivered through a subsequent Jira ticket in `Done` status without the Confluence page having been updated.
- Without a tripartite graph linking `Confluence <-> Jira <-> Git`, an audit agent would mistakenly qualify the discrepancy as a code bug instead of obsolete documentation (`[DOC_OBSOLETE_SUSPECTED]`).

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - Execution of `gitnexus_impact` on `packages/ui/src/index.ts`, `apps/web/src/components/ModuleWorkspaceView.tsx`, and `apps/web/src/components/workspaceFixtures.ts`.
- **Exploration & Key Figures (Database / Containers / Benchmark)**:
  - Deterministic `\b([A-Z][A-Z0-9]+-[0-9]+)\b` regex extraction preserving order of appearance without duplicates.
- **Factorization Opportunities & Emerging Technical Debt Resolution**:
  - Separation of `HybridRagService` (`hybrid_rag_service.py`, `191 lines`) and `TripartiteGraphAndFreshnessService` (`tripartite_and_freshness.py`, `299 lines`), and extraction of UI fixtures into `apps/web/src/components/ontologyFixtures.ts` (`103 lines`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- `infra/migrations/versions/0009_story_2_4_tripartite_graph_and_stale_alerts.py`:
  - Creation of `tripartite_trace_edges` (`DOCUMENTS`, `SPECIFIES`, `FIXES`, `BLOCKS`, `IMPLEMENTS_ISSUE`, `AFFECTS_CONCEPT` relations) and `kb_stale_alerts` (`TTL_EXPIRED`, `NEWER_JIRA_CONTRADICTION`, `CODE_DRIFT_DETECTED` reasons with `diagnostic_marker = '[STALE_WARNING]'` and `impacted_run_ids_jsonb`) tables.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- `packages/orcia-core/src/orcia_core/rag/tripartite_and_freshness.py`:
  - `extract_jira_issue_keys()`, `TripartiteGraphAndFreshnessService.register_cross_source_traceability()` (emitting the 6 relation types `DOCUMENTS`, `SPECIFIES`, `FIXES`, `BLOCKS`, `IMPLEMENTS_ISSUE`, `AFFECTS_CONCEPT`), `evaluate_data_freshness()` (marks the document `is_stale=True` and emits `KbStaleAlertEntity` with `impacted_run_ids`), and `audit_doc_vs_code_divergence()` (`[DOC_OBSOLETE_SUSPECTED]` vs `[BUG_CODE_SUSPECTED]` vs `[ALIGNED]`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/ontology_and_rag.py` & `ontology_rag_helpers.py`:
  - Endpoint `POST /api/v1/ontology-rag/tripartite/audit-doc-vs-code` and inclusion of tripartite edges and `[STALE_WARNING]` alerts in `GET /api/v1/ontology-rag/state`.

### 2.4 User Interface & Experience (`apps/web/`)
- `tripartite-graph-section` and `stale-alerts-section` sections in `OntologyAndKbExplorerPanel` (`@orcia/ui`) using the `var(--color-stale-crimson)` and `var(--color-stale-bg)` semantic tokens and providing the `stale-alert-replay-btn-*` replay action button.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type (Created / Modified / Refactored) | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/0009_story_2_4_tripartite_graph_and_stale_alerts.py` | Created | `tripartite_trace_edges` & `kb_stale_alerts` tables |
| `packages/orcia-core/src/orcia_core/rag/tripartite_and_freshness.py` | Created | `TripartiteGraphAndFreshnessService` (6 relation types & `data-freshness`) |
| `apps/api/src/orcia_api/routers/ontology_rag_helpers.py` | Created | Pydantic v2 schema converters for the ontology and tripartite graph |
| `apps/web/src/components/ontologyFixtures.ts` | Created | Isolated ontology and tripartite graph test datasets for `?fixture=test` |
| `infra/scripts/maintenance/05_backfill_ontology_and_rag_graph.py` | Created | Idempotent backfill script `--dry-run` / `--apply` for Epic 2 |
| `tests/unit/test_hybrid_rag_and_tripartite.py` | Created | Tripartite graph, `[STALE_WARNING]`, and `[DOC_OBSOLETE_SUSPECTED]` tests |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**: `97.40%` on `packages/orcia-core` ($\ge 90\%$ required).
- **Measured Performance**: Tripartite Doc vs. Code qualification `< 0.2 ms`.
- **Static Quality & Architecture**:
  - `ruff check` & `ruff format --check`: `0 warnings`
  - `mypy --strict` & `pnpm typecheck`: `0 errors`
  - `lint_spine.py`: `ok: true, 0 findings`
  - `gitnexus_detect_changes()`: Scope verified and compliant.

### 3.3 Validation & Test Procedure (5 Layers `AD-17`)
- **Layer 1 — Unit & Property-Based Tests (`pytest` + `hypothesis`, `Vitest`)**: `test_tripartite_graph_jira_extraction_stale_warning_and_doc_obsolete_audit` + `i18n-and-shell.test.tsx`.
- **Layer 2 — Integration Tests (`testcontainers-python`: PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO)**: `test_real_containers.py` (revision `0009_story_2_4` + `05_backfill_ontology_and_rag_graph.py`).
- **Layer 3 — API Contract Tests (`openapi-typescript` 0-diff + `Schemathesis`)**: `test_openapi_contract.py`.
- **Layer 4 — AI Orchestration Tests (`DeterministicCassetteLLM`)**: Deterministic validation with no external calls.
- **Layer 5 — E2E & Accessibility Tests (`@playwright/test` Desktop `1440x900` & Mobile `390x844`)**: `apps/web/e2e/shell.spec.ts`.
