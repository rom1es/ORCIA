# Story 8.2 — LLM Cognitive Tier Abstraction (`simple|medium|complex|auto`), Effort & Deterministic Routing (`AD-21`, `PROC-01`)

- **Date**: 2026-10-30
- **Story / Sprint Key**: `8-2-abstraction-llm-tiers-routage-auto` (`Epic 8`)
- **Author / Context**: Complete decoupling between workflows/UI and physical LLM models via cognitive tiers (`simple, medium, complex, auto`) and effort (`default, fast, balanced, deep`), deterministic `auto` escalation idempotently persisted in `inference_attempts` for DBOS replay, hierarchical budget caps, `409` pinning guard, and `PROC-01` proof (`AD-10`, `AD-12`, `AD-21`, `UX-DR17`).
- **Associated Commits**: `Epic 8`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Hardcoding LLM model identifiers in workflow definitions coupled business processes to AI providers.
- Furthermore, automatic escalation `simple -> medium -> complex` upon failure of a deterministic Gate had to be strictly idempotent during a DBOS replay so as never to double-bill or re-execute an already completed sub-attempt.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - Reused `LLMPort` and `assert_model_orthogonality` from `orcia_kernel.ports` (`repo: "ORCIA"`).
- **Exploration & Key Metrics (Database / Containers / Benchmark)**:
  - `workspace_llm_tier_mappings` and `inference_attempts` tables with a uniqueness constraint on `idempotency_key`.
- **Refactoring & Emerging Technical Debt Resolution Opportunities**:
  - Shared `ResourcePinnedByActiveRunsError` exception (`HTTP 409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS`) between LLM mappings (`Story 8.2`) and Business Packs (`Story 8.5`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- `infra/migrations/versions/0022_epic_8_settings_rbac_llm_tiers_and_wizards.py`:
  - `workspace_llm_tier_mappings` and `inference_attempts` tables (`UUIDv7`, `idempotency_key UNIQUE`).

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- `packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py`:
  - `CognitiveModelRouterService` (`resolve_mapping`, `execute_with_tier_routing`, `delete_or_drain_mapping`, `start_proc01_durable_run`, `replay_and_resume_proc01_run`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/settings_and_studio.py`:
  - `GET /api/v1/settings/ai-models/mappings`, `POST /api/v1/settings/ai-models/route`, `DELETE /api/v1/settings/ai-models/mappings/{mapping_id}`.

### 2.4 User Interface & Experience (`apps/web/`)
- `packages/ui/src/primitives/InferenceTierAndEffortSelector.tsx`:
  - `<InferenceTierBadge />` and `<EffortSelector />` components displaying exclusively abstract tiers.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/0022_epic_8_settings_rbac_llm_tiers_and_wizards.py` | Created | `workspace_llm_tier_mappings` & `inference_attempts` tables |
| `packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py` | Created | Abstract cognitive router, idempotent `auto` escalation & `PROC-01` |
| `packages/ui/src/primitives/InferenceTierAndEffortSelector.tsx` | Created | `<InferenceTierBadge />` & `<EffortSelector />` primitives |
| `tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py` | Created | Escalation, DBOS idempotency, orthogonality, and `PROC-01` tests |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**: `91.48%` ($\ge 90\%$ required).
- **Static Quality & Architecture**: `ruff` (`0 warnings`), `mypy --strict` (`0 errors`), `lint-imports` (`5 kept, 0 broken`), `lint_spine.py` (`0 findings`).

### 3.3 Validation & Testing Procedure (5 `AD-17` Layers)
- **Layers 1 to 5**: Full `PROC-01` durable cycle validated with `DeterministicCassetteLLM`, `0` duplicates on replay after restart, and Vitest tests passing.
