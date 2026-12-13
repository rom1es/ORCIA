# Story 2.2 — Branch-Isolated Real-Time Ontological Extraction (L4), What-If Simulator & Governed Promotion

- **Date**: 2026-10-25
- **Story / Sprint Key**: `2-2-extraction-ontologique-temps-réel-isolée-par-branche-l4-simu` (`Epic 2`)
- **Author / Context**: Real-time extraction of `4_RUN_EPHEMERAL` candidate concepts linked to `introduced_in_snapshot_id` (`ACTIVE` vs `SUPERSEDED` after Replay), *What-If* impact simulator via graph traversal (`ImpactSimulatorService`), and governed promotion `L4 -> L3 -> L2 -> L1` (`FR-9`, `AD-7`, `UX-DR12`).
- **Associated Commits**: `Epic 2`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- When a *Replay* rolls a Workflow Run back to an earlier step, `4_RUN_EPHEMERAL` concepts discovered in the abandoned branch must never pollute new Runs or promotion proposals.
- Before any promotion or modification of a term or axiom, the `TEAM_LEAD` or `ONTOLOGY_STEWARD_L3` must visualize the *What-If* impact on linked concepts, *Artifact Templates*, *Workflows*, and active *Workflow Runs*.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - Impact verification on `packages/orcia-core/src/orcia_core/ontology/` and `apps/api/src/orcia_api/routers/ontology_and_rag.py`.
- **Exploration & Key Figures (Database / Containers / Benchmark)**:
  - Breadth-first search (BFS) over `ontology_relations` + resolution of Templates/Workflows/Runs links in `< 0.3 ms`.
- **Factorization Opportunities & Emerging Technical Debt Resolution**:
  - `ImpactSimulatorService` and `OntologyGovernanceService` grouped in `packages/orcia-core/src/orcia_core/ontology/impact_and_promotion.py` (`304 lines`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- `infra/migrations/versions/0007_story_2_2_l4_extraction_and_promotions.py`:
  - Creation of the `ontology_promotion_proposals` table (`id UUID PRIMARY KEY`, `proposal_key`, `concept_id`, `source_level`, `target_level`, `status`, `impact_report_jsonb`) and `idx_ontology_promotions_status_target` index.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- `packages/orcia-core/src/orcia_core/ontology/impact_and_promotion.py`:
  - `ImpactSimulatorService.simulate_what_if()` (BFS over `ontology_relations` + templates + workflows + active runs).
  - `OntologyGovernanceService.extract_l4_concept()`, `mark_snapshot_branch_superseded()` (isolation of `SUPERSEDED` branches after Replay), and `promote_concept()` (with `ObserverModeReadOnlyError` guard).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/ontology_and_rag.py`:
  - Endpoints `POST /api/v1/ontology-rag/ontology/what-if` and `POST /api/v1/ontology-rag/ontology/promote`.
- `packages/api-client/src/index.ts`:
  - `simulateOntologyWhatIf` and `promoteOntologyProposal` methods.

### 2.4 User Interface & Experience (`apps/web/`)
- *What-If* simulation drawer and banner (`data-testid="what-if-impact-drawer"`) integrated into `OntologyAndKbExplorerPanel` (`@orcia/ui`) using the `var(--color-ontology-cyan)` semantic token.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type (Created / Modified / Refactored) | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/0007_story_2_2_l4_extraction_and_promotions.py` | Created | `ontology_promotion_proposals` table |
| `packages/orcia-core/src/orcia_core/ontology/impact_and_promotion.py` | Created | `ImpactSimulatorService` & `OntologyGovernanceService` |
| `packages/ui/src/shell/OntologyAndKbExplorerPanel.tsx` | Created | 4-column explorer & What-If simulator (`@orcia/ui`) |
| `tests/unit/test_ontology_and_what_if.py` | Created | L4 isolation (`SUPERSEDED`), What-If, and promotion tests |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**: `97.40%` on `packages/orcia-core` ($\ge 90\%$ required).
- **Measured Performance**: *What-If* impact simulation `< 1 ms`.
- **Static Quality & Architecture**:
  - `ruff check` & `ruff format --check`: `0 warnings`
  - `mypy --strict` & `pnpm typecheck`: `0 errors`
  - `lint_spine.py`: `ok: true, 0 findings`
  - `gitnexus_detect_changes()`: Scope verified and compliant.

### 3.3 Validation & Test Procedure (5 Layers `AD-17`)
- **Layer 1 — Unit & Property-Based Tests (`pytest` + `hypothesis`, `Vitest`)**: `test_l4_branch_isolation_replay_superseding_and_what_if_promotion`.
- **Layer 2 — Integration Tests (`testcontainers-python`: PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO)**: `test_real_containers.py` (revision `0007_story_2_2`).
- **Layer 3 — API Contract Tests (`openapi-typescript` 0-diff + `Schemathesis`)**: `test_openapi_contract.py`.
- **Layer 4 — AI Orchestration Tests (`DeterministicCassetteLLM`)**: Deterministic validation with no external calls.
- **Layer 5 — E2E & Accessibility Tests (`@playwright/test` Desktop `1440x900` & Mobile `390x844`)**: `apps/web/e2e/shell.spec.ts`.
