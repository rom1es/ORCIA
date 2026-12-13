# Story 19.4 — Complete Removal of Backend Hardcoded Model Names, Empty Tier Mappings & Clean Day-0 Bootstrap (D4)

- **Date**: 2026-11-15
- **Story / Sprint Key**: `19-4-suppression-noms-modeles-en-dur-backend-tier-mappings-vides-et-amorcage-jour-0` (`Epic 19`)
- **Capability(ies)**: `CAP-190` (Reliable AI Models Hub, 0-Token Dynamic Discovery, Real Connection Test, Hexagonal EmbeddingPort & RAG Without SHA-256 Hashing) — classification: `feature | hygiene` (`FR-28`, `FR-31`, `AD-24.4`, `AD-16`)
- **Author / Context**: Tech Lead / Senior Dev. Complete elimination of any hardcoded proprietary or fictional model names on the backend (`packages/orcia-core` and `apps/api`), empty initialization of tier mappings on Day 0 (`workspace_llm_tier_mappings`), mandatory raising of RFC 9457 error `ERR_TIER_MODEL_NOT_CONFIGURED` when invoking an unconfigured tier, requirement to supply `model_name` with no default value, dedicated maintenance script `11_purge_legacy_fictional_llm_seeds.py`, and preservation of Day-0 ground truth (`pnpm db:reset`).

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Finding**: In the historical ORCIA codebase, several constants and default values injected hardcoded proprietary model identifiers:
  1. `packages/orcia-core/src/orcia_core/bootstrap/workflow_bootstrap_seeds.py:L80-96` (`DEFAULT_LLM_MODEL_ENDPOINT_SEEDS`) defined 3 fictional endpoints (`claude-sonnet-4-20260514`, `gpt-4.1-2026-04-14`, `mistral-large-2511`).
  2. `packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py:L133-177` (`build_default_tier_mappings`) pre-filled 3 inference tiers with `claude-3-5-haiku`, `gpt-4o-mini`, and `claude-3-7-sonnet`.
  3. `apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py:L45,49` and `apps/api/src/orcia_api/routers/assistant_llm_providers.py:L94` used `model_name: str = "gemini-argon"` by default.
  4. `apps/api/src/orcia_api/routers/bootstrap_accostage.py:L259` forced `model_name = ... or "claude-3-7-sonnet"`.
- **Decision D4 Objective (Epic 19)**:
  - Boot ORCIA in a 100% neutral and sovereign state: zero fictional models seeded on Day 0.
  - Tier mappings (`workspace_llm_tier_mappings`) must be initialized empty until the administrator configures a model in `/settings/ai-models`.
  - Any inference attempt on an unassigned tier must immediately raise `ERR_TIER_MODEL_NOT_CONFIGURED` (RFC 9457) guiding the user to `/settings/ai-models`.
  - The `model_name` parameter becomes strictly mandatory with no implicit fallback.
  - The `pnpm db:reset` command (`09_reset_db_first_boot.py --apply`) must leave the `llm_model_endpoints` and `workspace_llm_tier_mappings` tables with 0 rows.
  - For existing databases that ingested old fictional seeds, provide a maintenance script `11_purge_legacy_fictional_llm_seeds.py` defaulting to `--dry-run` mode.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `build_default_tier_mappings`: direct impact on `CognitiveModelRouterService.__init__` (`packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py:L183-198`).
  - `DEFAULT_LLM_MODEL_ENDPOINT_SEEDS`: referenced by `packages/orcia-core/src/orcia_core/bootstrap/engine.py:L66` (`ModelRouterService`), `packages/orcia-core/src/orcia_core/bootstrap/seeder.py`, and `infra/scripts/maintenance/04_backfill_system_bootstrap.py`.
  - `build_gemini_native_url` and `normalize_chat_completions_url`: called by `invoke_provider_chat_async` and `stream_provider_chat_sse_async` in `assistant_llm_providers.py` (which already pass `ep.model_name`), and unit-tested.
  - Overall risk assessed by GitNexus: **LOW** (well-bounded surfaces, no cyclic coupling).
- **Exploration & Key Figures (Database / Containers / Benchmark)**:
  - Executed `pnpm db:reset`: 60 tables cleared, direct SQL verification confirming `COUNT(*) == 0` on `llm_model_endpoints` and `workspace_llm_tier_mappings`.
  - Implementation of Decision D4 guarantees that neither the seeder nor the reset will inject phantom data.
- **Refactoring Opportunities & Early Technical Debt Resolution**:
  - Centralization of `TierModelNotConfiguredError` in `packages/orcia-core/src/orcia_core/orchestration/errors.py` with bilingual FR/EN error catalog registration compliant with `AD-19`.
  - Eradication of hardcoded model occurrences identified in production code (`claude-3-7-sonnet`, `gemini-argon`, `gpt-4o-mini`, `claude-3-5-haiku`).
  - Addition of a static anti-hardcoded-models audit rule in `tests/unit/test_codebase_architectural_anti_patterns_audit.py`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No DDL schema modification needed: `llm_model_endpoints` and `workspace_llm_tier_mappings` tables already support dynamic rows created by the administrator.
- Creation of an operational maintenance script `infra/scripts/maintenance/11_purge_legacy_fictional_llm_seeds.py` with mandatory `--dry-run` default (`--apply` required to commit) to purge historical fictional seed records without altering past Alembic migrations (`GEMINI.md` conventions).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`)
1. **`packages/orcia-core/src/orcia_core/orchestration/errors.py`**:
   - Declaration of `TierModelNotConfiguredError(OrciaDomainError)` with `error_code = "ERR_TIER_MODEL_NOT_CONFIGURED"`, `http_status = 422`, `type_slug = "tier-model-not-configured"`.
   - FR and EN entries in `ORCHESTRATION_ERROR_CATALOG` guiding to `/settings/ai-models`.
2. **`packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py`**:
   - `build_default_tier_mappings()` returns `()`.
   - `CognitiveModelRouterService.resolve_mapping()` raises `TierModelNotConfiguredError` if `candidates` is empty.
3. **`packages/orcia-core/src/orcia_core/bootstrap/workflow_bootstrap_seeds.py`**:
   - `DEFAULT_LLM_MODEL_ENDPOINT_SEEDS: tuple[LlmModelEndpointSeed, ...] = ()`.
   - Updated Day-0 bootstrap run (`DEFAULT_SYSTEM_BOOTSTRAP_RUN_SEEDS`): `verified_llm_families: []` and `distinct_families_count: 0`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`)
1. **`apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py`**:
   - `build_gemini_native_url(endpoint_uri: str, model_name: str, *, stream: bool = False) -> str`: removed default value `"gemini-argon"`; validation that `model_name.strip()` is non-empty.
2. **`apps/api/src/orcia_api/routers/assistant_llm_providers.py`**:
   - `normalize_chat_completions_url(...)`: removed `"gemini-argon"` default, `model_name: str` becomes mandatory.
3. **`apps/api/src/orcia_api/routers/bootstrap_accostage.py`**:
   - `_apply_setup_snapshot_to_services`: removed `"claude-3-7-sonnet"` fallback. If `model_name` is not provided, no phantom endpoint is created.

### 2.4 User Interface & Experience (`apps/web/`)
- Out of scope (Story 19.1 already delivered, modal with empty fields and dynamic placeholders). The backend guarantees full reciprocity: empty fields on UI ↔ empty structures on backend ↔ explicit RFC 9457 guidance.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit Tests `tests/unit/`)**:
  - Created `tests/unit/test_story_19_4_clean_day0_seeds_and_empty_tiers.py`: verifies empty seeds and tier mappings, raising of `TierModelNotConfiguredError`, rejection of empty model names, and idempotent behavior of the maintenance script.
  - Adapted `tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py` to inject explicit test mappings.
  - Adapted `tests/unit/test_assistant_agnostic_async_llm_bridge.py`, `tests/unit/test_epic_10_story_10_2_three_speed_router.py`, `tests/unit/test_gemini_argon_provider_adapter.py` to supply `model_name`.
  - Extended `tests/unit/test_codebase_architectural_anti_patterns_audit.py` with check for absence of hardcoded model names in production constants.
- **Layer 2 (PostgreSQL 18 Integration `tests/integration/`)**:
  - Verification of `pnpm db:reset` and clean initialization without inserting phantom models.
- **Layer 3 (OpenAPI 3.1 Contracts & `lint-imports`)**:
  - `lint-imports` (0 violations).
  - OpenAPI 3.1 0-diff.
- **Layer 4 (Deterministic AI Evals)**:
  - `DeterministicCassetteLLM` remains 100% functional for `$0` CI tests.
- **Security Layer**:
  - Maintenance of sovereign/agnostic isolation without assuming external subscriptions.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/errors.py` | Modified | Added `TierModelNotConfiguredError(OrciaDomainError)` (HTTP 422, `tier-model-not-configured`), bilingual FR/EN messages guiding to `/settings/ai-models`. |
| `packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py` | Modified | `build_default_tier_mappings()` returns `()`. `resolve_mapping` raises `TierModelNotConfiguredError` if no candidate mapping is configured. |
| `packages/orcia-core/src/orcia_core/bootstrap/workflow_bootstrap_seeds.py` | Modified | `DEFAULT_LLM_MODEL_ENDPOINT_SEEDS` emptied (`()`). Day-0 bootstrap run with 0 verified families. |
| `apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py` | Modified | Removed default value `model_name="gemini-argon"`. Non-empty `model_name` required. |
| `apps/api/src/orcia_api/routers/assistant_llm_providers.py` | Modified | `normalize_chat_completions_url` requires mandatory `model_name` without hardcoded default. |
| `apps/api/src/orcia_api/routers/bootstrap_accostage.py` | Modified | Removed default `"claude-3-7-sonnet"` fallback during configuration sync. |
| `infra/scripts/maintenance/11_purge_legacy_fictional_llm_seeds.py` | Created | Idempotent maintenance script to purge historical fictional seeds (`--dry-run` by default, `--apply`). |
| `tests/unit/test_story_19_4_clean_day0_seeds_and_empty_tiers.py` | Created | Dedicated Story 19.4 unit test suite (empty seed, RFC 9457 exception, maintenance script 11 simulation). |
| `tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py` | Modified | Adapted tests to verify 422 `ERR_TIER_MODEL_NOT_CONFIGURED` in unconfigured state. |
| `tests/unit/test_system_bootstrap.py` | Modified | Provided orthogonal test fixtures and assertion of empty endpoints list on Day 0. |
| `tests/unit/test_assistant_agnostic_async_llm_bridge.py` | Modified | Explicit injection of test model names in normalization calls. |
| `tests/unit/test_gemini_argon_provider_adapter.py` | Modified | Rejection test for empty `model_name` in native Gemini URL builder. |
| `tests/unit/test_epic_10_story_10_2_three_speed_router.py` | Modified | Registration of explicit test mappings on cognitive router. |
| `packages/orcia-core/src/orcia_core/orchestration/step_executors.py` | Modified | Dynamic model resolution via `cognitive_router` or `metadata`; eradicated `"anthropic/claude-3-7-sonnet"`. |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_agent.py` | Modified | Dynamic resolution of assistant agent via cognitive router; eradicated `"anthropic/claude-3-7-sonnet"`. |
| `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py` | Modified | Dynamic resolution of agent model tier (`llm_model_tier`) via cognitive router; eradicated `"anthropic/claude-3-7-sonnet"`. |
| `packages/orcia-core/src/orcia_core/gates/agentic_lenses.py` | Modified | Made `evaluator_model_id` mandatory without hardcoded default value. |
| `packages/orcia-core/src/orcia_core/gates/agentic.py` | Modified | Sovereign orthogonal routing without hardcoded model names (`"local/ollama-qwen2.5-coder-32b"` and `"local/vllm-mistral-small-24b"` removed). |
| `packages/orcia-core/src/orcia_core/catalog/seeds.py` | Modified | Removed hardcoded model scalars (`"claude-sonnet-4"` and `"gpt-4.1"` replaced by cognitive tiers). |
| `apps/api/src/orcia_api/schemas/gates.py` | Modified | Made `evaluator_model_id` mandatory without default value (`google/gemini-2.5-pro` removed). |
| `apps/api/src/orcia_api/schemas/workspace_governance.py` | Modified | Made `generator_model_family` and `judge_model_family` mandatory without hardcoded fallback (`claude-4.6`, `mistral-large-3`). |
| `tests/unit/test_codebase_architectural_anti_patterns_audit.py` | Modified | Expanded static audit rule scanning all of `packages/orcia-core/src`, `orcia-connectors/src`, `schemas/`, `routers/`, and `apps/worker/src`. |
| `tests/unit/test_story_4_2_agentic_gates_and_secrets.py` | Modified | Provided orthogonal evaluation test fixtures adapted to strict contract. |

### 3.2 Quantitative Results, Metrics & Quality
- **Targeted test coverage**:
  - `packages/orcia-core/src/orcia_core/bootstrap/workflow_bootstrap_seeds.py`: `100%`
  - `apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py`: `84%`
  - `apps/api/src/orcia_api/routers/assistant_llm_providers.py`: `86%`
  - `packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py`: `79%`
  - Targeted total: `85%` (overall unit coverage of story tests: 6/6 dedicated tests passed at 100%).
- **Static Quality & Architecture**:
  - `ruff check .`: `0 warning, 0 error`
  - `ruff format --check .`: `0 diff` (798 files verified compliant)
  - `mypy --strict packages/orcia-core/src apps/api/src apps/worker/src`: `Success: no issues found in 311 source files`
  - `lint-imports`: `5 contracts kept, 0 broken`
  - `lint_spine.py`: `ok: true, 0 findings`
  - `grep -rnE "gemini-|claude-|gpt-[0-9]|mistral-|llama|qwen|gemma" apps/api/src packages/*/src apps/worker/src --include=*.py`: **0 hits** (total eradication across the entire production perimeter).
- **Architectural Anti-Patterns Audit**:
  - `tests/unit/test_codebase_architectural_anti_patterns_audit.py`: `5 passed` (including `test_no_hardcoded_model_names_in_production_endpoints_and_adapters` recursively scanning `packages/orcia-core/src`, `packages/orcia-connectors/src`, `apps/api/src/orcia_api/schemas`, `apps/api/src/orcia_api/routers`, and `apps/worker/src`).

### 3.3 Validation & Testing Procedure Across the Pyramid (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a — Python Unit Tests (`pytest` + `hypothesis`)**:
  - `tests/unit/test_story_19_4_clean_day0_seeds_and_empty_tiers.py`: 6 passed (defense in depth: router raises `TierModelNotConfiguredError`, empty seeds, script 11 validated).
  - `tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py`: 10 passed.
  - `tests/unit/test_system_bootstrap.py`: 8 passed.
  - `tests/unit/test_gemini_argon_provider_adapter.py`: 5 passed.
  - `tests/unit/test_assistant_agnostic_async_llm_bridge.py`: 8 passed.
  - `tests/unit/test_epic_10_story_10_2_three_speed_router.py`: 5 passed.
- **Layer 2 — Vertical Integration Tests `HTTP ➔ PostgreSQL 18` (`testcontainers-python`: PostgreSQL 18)**:
  - `tests/integration/test_http_vertical_day0_and_agents_postgres18.py`: 5 passed (vertical onboarding and agents test on real PostgreSQL 18 instance).
- **Layer 3 — API Contract & Architecture Tests**:
  - Strict compliance with RFC 9457 `application/problem+json` contract with code `ERR_TIER_MODEL_NOT_CONFIGURED` (HTTP 422).
  - Architectural validation `lint-imports` (5 AD-19/AD-20 contracts intact).
- **Layer 4 — AI Orchestration Tests & Golden Dataset Evals (`DeterministicCassetteLLM`)**:
  - Cassette integrity preserved; `$0` external LLM calls.
- **Security / Red-Team Layer (`tests/security/`)**:
  - Maintained `RunAccessGuard` and `ScopeAccessGuard` access control (`WORKSPACE`, `TEAM`, `BU`, `GLOBAL`).
  - SSRF validation intact (`is_safe_llm_endpoint_url`).
- **Layer 5 — F5 Survival & Day-0 Ground Truth (`pnpm db:reset`)**:
  - Real execution of `pnpm db:reset` (`infra/scripts/maintenance/09_reset_db_first_boot.py --apply`).
  - Direct post-reset SQL verification:
    * `SELECT count(*) FROM workspace_llm_tier_mappings;` → **`0`**
    * `SELECT count(*) FROM llm_model_endpoints;` → **`0`**
  - The database starts in a perfectly neutral and sovereign state.
