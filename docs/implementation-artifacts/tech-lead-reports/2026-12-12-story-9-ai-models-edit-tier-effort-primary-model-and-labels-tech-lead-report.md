---
date: 2026-12-12
story: "9"
domain: "AI Models Hub — Edit Primary Model, Tier, Effort & Labels"
summary: "Allow editing primary model_name, inference_tier, and effort in AI Models Hub Edit mode (UI combobox + PATCH schema/router + PG18/in-memory persistence with collision-free fallback_order recomputation and health_status/supports_tools refresh), wire distinct FR/EN tier vs effort labels and helper copy, and sync OpenAPI/@orcia/api-client."
status: done
route: standard
baseline_commit: "b9b53cf00d3aa9956d80a470d379350258e85fc9"  # pragma: allowlist secret
review_loop_iteration: 0
telemetry_exempt: true
---

# Story 9 — Enable Editing Primary Model, Tier, and Effort in AI Models Hub Modal and Clarify Tier vs Effort Labels

- **Date**: 2026-12-12
- **Story / Sprint Key**: `9` (`docs/implementation-artifacts/bmad/backlog/story-ai-models-edit-tier-effort-primary-model-and-labels.md`)
- **Capability(ies)**: `CAP-076`, `CAP-190` (`AC-01`..`AC-07`)
- **Author / Context**: Enable editing `model_name`, `inference_tier`, and `effort` in AI Models Hub Edit mode end-to-end (`apps/web` -> `@orcia/api-client` -> `orcia_api` -> `orcia_core` PG18 + in-memory) with collision-free `fallback_order` recomputation, `health_status` reset & `supports_tools` re-inference on `model_name` changes, global embedding reindex trigger preservation, and distinct FR/EN Tier vs Effort labels + helper copy. | Risk: `medium`
- **Associated Commits**: `HEAD` on `fix/gemini-v1-endpoint-discovery-and-embeddings` (base `b9b53cf0`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `medium` (`AD-19`, `AD-21`, `AD-24`, `R-CORE-10`, `R-CORE-11`, `R-CORE-12`; zero DB schema/Alembic migration or spine changes; updates `AiModelPatchRequest` OpenAPI contract).
- **Traces**: `CAP-076`, `CAP-190`, `AD-19`, `AD-21`, `AD-24`, `R-CORE-10`, `R-CORE-11`, `R-CORE-12`.
- **Problem**:
  1. `apps/web/src/routes/settings.tsx` sets `tierLabel: copy.tabs.models` (`"Modèles IA"` / `"AI Models"`) and hardcoded `effortLabel: "Effort"` instead of `dictionary.aiModelsHub.tierLabel` (`"Niveau de modèle"` / `"Model Tier"`) and `dictionary.aiModelsHub.effortLabel` (`"Niveau d'effort"` / `"Effort level"`), and lacks helper copy explaining routing tier vs reasoning depth.
  2. `EffortSelector` leaves tier and effort selects enabled in Edit mode, but `useAiModelConfigModalState.ts`, `AiModelPatchRequest`, `update_ai_model_mapping`, `update_ai_model_mapping_pg18`, `AiModelsHubService.update_mapping`, and `apply_inmemory_mapping_update` omit `inference_tier` and `effort`.
  3. `AiModelAuthAndEndpointFields.tsx` sets `disabled={mode === "edit"}` on `OrciaModelCombobox` (`ai-model-primary-model-input`), locking out primary model edits and discovery in Edit mode, and the PATCH path does not accept or persist `model_name`, recompute `fallback_order` for `UNIQUE (scope_id, inference_tier, effort, fallback_order)` safety, reset `health_status` to `"UNTESTED"`, or re-infer `supports_tools_detected`.
- **Approach**:
  1. Extend `AiModelPatchRequest` with optional `model_name` (non-empty/non-whitespace validator), `inference_tier`, and `effort`, and forward them from `update_ai_model_mapping` to both `update_ai_model_mapping_pg18` and `hub_svc.update_mapping`.
  2. Implement collision-free `fallback_order` recomputation on `(scope_id, target_tier, target_effort)` bucket changes (including `("auto", "default")` normalization for `usage == "embedding"`), `health_status = "UNTESTED"` reset, and `infer_default_supports_tools` re-inference when `model_name` changes (preserving `supports_tools_override` and active `GLOBAL` embedding reindexing).
  3. Regenerate OpenAPI & `@orcia/api-client` artifacts and Vitest OpenAPI mocks.
  4. Wire `dictionary.aiModelsHub.tierLabel` / `effortLabel` + bilingual `tierEffortHelper` & `primaryModelRequiredError`, remove `disabled={mode === "edit"}` on `ai-model-primary-model-input`, validate `primaryModel.trim()`, and send `model_name`, `inference_tier`, and `effort` in `PATCH`.
- **Explicit Non-Goals**: No Alembic migrations or DB schema changes; no `provider_slug` / `model_family` mutability in Edit mode; no `rotate-key` mode changes; no runtime chat turn `thinking_effort` / `assistant_llm_bridge.py` changes.

### 1.2 Exploration, Test Reuse Inventory & Technical Debt
- **Existing Test Estate & Reuse Inventory**:
  - **Extend (Python `L1a`)**: `tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py` (zero new test files).
  - **Extend (Python `L2`)**: `tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py`.
  - **Extend (TS `L1b`)**: `apps/web/src/__tests__/ai-model-edit-modal-api-key.test.tsx`, `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`, `apps/web/src/__tests__/story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`, verified alongside `i18n-dictionary-parity-and-jargon-audit.test.ts`.
  - **Reuse Topology & Helpers**: `SharedIntegrationTopology` (`isolated_worker_pg18_env`) for `L2`; `create_seeded_test_app()` and `InMemoryReindexManager` for `L1a`.
  - **Standalone container exception**: `None`.

### 1.3 Acceptance Criteria
- `AC-01`: FR/EN `EffortSelector` displays `Niveau de modèle` / `Model Tier` and `Niveau d'effort` / `Effort level` plus bilingual helper copy (`i18n-dictionary-parity-and-jargon-audit.test.ts` passes).
- `AC-02`: `ai-model-primary-model-input`, refresh button, and dropdown toggle are enabled in `mode="edit"` and submit `model_name` in `PATCH`.
- `AC-03`: Tier & effort edits in `mode="edit"` are sent in `PATCH` (or `"auto"` / `"default"` for `usage === "embedding"`) and persisted.
- `AC-04`: Moving a mapping into an occupied `(scope_id, tier, effort)` bucket recomputes `fallback_order` cleanly in both PG18 and in-memory update paths without `UniqueViolationError`.
- `AC-05`: Changing `model_name` resets `health_status` to `"UNTESTED"`, clears stale latency/test timestamp, re-infers `supports_tools_detected` (preserving `supports_tools_override`), and rejects blank/whitespace `model_name` with HTTP 422.
- `AC-06`: Updating `model_name` on an active `GLOBAL` `embedding` mapping preserves `trigger_global_reindexing_job`.
- `AC-07`: `.venv/bin/python scripts/export_openapi.py --check` exits `0` with zero schema drift.

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix
| Input / Condition | Expected Output / Guard | Canonical Layer & Action |
| :--- | :--- | :--- |
| FR/EN modal Tier vs Effort labels + helper (`AC-01`) | `Niveau de modèle`/`Model Tier`, `Niveau d'effort`/`Effort level`, `ai-model-tier-effort-helper` | `L1b` — `Extend` (`story-17-5-*`, `i18n-dictionary-parity-and-jargon-audit.test.ts`) |
| `mode="edit"` primary combobox enabled & submits (`AC-02`) | Input, refresh, toggle enabled; `PATCH` includes `model_name` | `L1b` — `Extend` (`ai-model-edit-modal-api-key.test.tsx`, `story-19-2-*`) |
| `PATCH` with `inference_tier`, `effort`, `model_name` (`AC-03`) | Updated fields sent & persisted (or `"auto"`/`"default"` for embedding) | `L1b` + `L1a` + `L2` — `Extend` |
| Move into occupied `(scope_id, tier, effort)` bucket (`AC-04`) | `fallback_order = MAX + 1` in PG18 & in-memory; 0 collisions | `L1a` + `L2` — `Extend` (`test_story_17_5_*`) |
| Change `model_name` on `"OPERATIONAL"` mapping; blank `"   "` (`AC-05`) | `health_status == "UNTESTED"`, `supports_tools` re-inferred, override preserved; `"   "` -> `422` | `L1a` + `L2` — `Extend` (`test_story_17_5_*`) |
| Edit `model_name` on active `GLOBAL` `embedding` (`AC-06`) | `trigger_global_reindexing_job` executes with new `model_name` | `L1a` + `L2` — `Extend` (`test_story_17_5_*`) |
| OpenAPI export & static gates (`AC-07`) | `export_openapi.py --check`, `lint-imports`, `agent_check.py static` exit `0`, `diff-cover >= 80%` | Tooling (`L3` / Static) |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None (uses existing `workspace_llm_tier_mappings` columns and `UNIQUE (scope_id, inference_tier, effort, fallback_order)` constraint via collision-free `fallback_order` recomputation)._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] Extend `AiModelsHubService.update_mapping` in `packages/orcia-core/src/orcia_core/orchestration/ai_models_governance.py` with optional `model_name`, `inference_tier`, and `effort`.
- [x] Extend `apply_inmemory_mapping_update` in `packages/orcia-core/src/orcia_core/orchestration/_ai_models_governance_helpers.py` with blank guard, embedding `("auto", "default")` normalization, collision-free `fallback_order`, `health_status = "UNTESTED"` reset, and `infer_default_supports_tools` re-inference when `model_name` changes.
- [x] Extend `update_ai_model_mapping_pg18` in `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py` with equivalent PG18 bucket `fallback_order` recomputation (`AND id <> :id`), `health_status` reset, and `supports_tools` re-inference.

### 2.3 Backend API, Security & Contracts
- [x] Add `model_name`, `inference_tier`, and `effort` with non-blank `model_name` validator to `AiModelPatchRequest` in `apps/api/src/orcia_api/schemas/ai_models_hub.py`.
- [x] Forward `model_name`, `inference_tier`, and `effort` in `update_ai_model_mapping` (`apps/api/src/orcia_api/routers/ai_models_hub.py`) while preserving `trigger_global_reindexing_job`.
- [x] Regenerate `packages/api-client/openapi.json`, `packages/api-client/src/generated/schema.ts`, `packages/api-client/src/generated/ai_models_hub.ts`, and Vitest OpenAPI mocks if needed.

### 2.4 User Interface & Experience
- [x] Add `tierEffortHelper` and `primaryModelRequiredError` to `apps/web/src/i18n/locales/ai_models_hub_labels.ts` and `apps/web/src/i18n/locales/ai_models_hub_labels_en.ts`.
- [x] Wire `dictionary.aiModelsHub.tierLabel` and `dictionary.aiModelsHub.effortLabel` in `apps/web/src/routes/settings.tsx`.
- [x] Render `labels.tierEffortHelper` (`ai-model-tier-effort-helper`) alongside `EffortSelector` in `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx`.
- [x] Remove `disabled={mode === "edit"}` from `OrciaModelCombobox` (`ai-model-primary-model-input`) in `apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx`.
- [x] Validate `primaryModel.trim()` and include `model_name`, `inference_tier`, and `effort` in `PATCH` payload in `apps/web/src/features/admin/ai-models/useAiModelConfigModalState.ts`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| AD-17 Layer | Status | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend` | `tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py` | `AC-03`..`AC-06` schema validation, in-memory collision/health/tools, reindex trigger | `<= 1.0 s`/test, socket/DB-hermetic |
| **L1b — TS / Vitest** | `Extend` | `ai-model-edit-modal-api-key.test.tsx`, `story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`, `story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`, `i18n-dictionary-parity-and-jargon-audit.test.ts` | `AC-01`..`AC-03` labels, helper copy, enabled combobox, PATCH payload, FR/EN parity | FR/EN parity, zero jargon |
| **L2 — PG18 / Redis / S3** | `Extend` | `tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py` | `AC-03`..`AC-06` real PG18 `UNIQUE` collision guard, health reset, tools override, embedding reindex | `SharedIntegrationTopology`, `--no-cov` |
| **L3 — Contract & Conformance** | `Verify` | `scripts/export_openapi.py --check`, `scripts/generate_vitest_openapi_mocks.py --check` | `AC-07` zero OpenAPI / `@orcia/api-client` / mock drift | `0`-diff |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No prompt or LLM evaluation behavior changed | `N/A` |
| **Security / Red-Team** | `N/A` | — | Existing `AD-21` SSRF & RBAC guards unchanged | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | Modal lifecycle & PG18 PATCH covered by `L1b` + `L2`; no route/layout change | `N/A` |
| **Perf — Latency** | `N/A` | — | Single indexed `SELECT COALESCE(MAX(...))` on admin PATCH; no hot-path SLO change | `N/A` |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Summary |
| :--- | :--- | :--- |
| `apps/api/src/orcia_api/schemas/ai_models_hub.py` | Modified | Added optional `inference_tier`, `effort`, and `model_name` with non-blank validator to `AiModelPatchRequest` (`263` L) |
| `apps/api/src/orcia_api/routers/ai_models_hub.py` | Modified | Forwarded `model_name`, `inference_tier`, and `effort` in `PATCH /mappings/{mapping_id}` to both PG18 and in-memory update paths while preserving global embedding reindex trigger (`297` L) |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_governance.py` | Modified | Added optional `inference_tier`, `effort`, and `model_name` parameters to `AiModelsHubService.update_mapping` (`300` L) |
| `packages/orcia-core/src/orcia_core/orchestration/_ai_models_governance_helpers.py` | Modified | Extracted `ResolvedAiModelPatchFields` / `resolve_ai_model_patch_fields` and updated `apply_inmemory_mapping_update` with blank guard, embedding `("auto", "default")` normalization, collision-free `fallback_order`, `health_status = "UNTESTED"` reset, and `supports_tools_detected` re-inference (`374` L) |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py` | Modified | Updated `update_ai_model_mapping_pg18` using `resolve_ai_model_patch_fields`, bucket `COALESCE(MAX(fallback_order), 0) + 1` (`AND id <> :id`), health reset, and `supports_tools` update (`324` L) |
| `packages/api-client/openapi.json`, `packages/api-client/src/generated/{schema.ts,ai_models_hub.ts}` | Regenerated | Synced OpenAPI 3.1 & `@orcia/api-client` types via `scripts/export_openapi.py` |
| `apps/web/src/i18n/locales/ai_models_hub_labels.ts`, `apps/web/src/i18n/locales/ai_models_hub_labels_en.ts` | Modified | Added bilingual FR/EN `tierEffortHelper` and `primaryModelRequiredError` (`274` L, `139` L) |
| `apps/web/src/routes/settings.tsx` | Modified | Wired `dictionary.aiModelsHub.tierLabel` and `dictionary.aiModelsHub.effortLabel` into `tierAndEffortLabels` (`212` L) |
| `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` | Modified | Rendered `ai-model-tier-effort-helper` beneath `EffortSelector` when `usage === "chat"` (`316` L) |
| `apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx` | Modified | Removed `disabled={mode === "edit"}` from `OrciaModelCombobox` (`ai-model-primary-model-input`) (`182` L) |
| `apps/web/src/features/admin/ai-models/useAiModelConfigModalState.ts` | Modified | Added non-empty `primaryModel.trim()` guard and sent `model_name`, `inference_tier`, and `effort` in `PATCH` payload (`307` L) |
| `tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py` | Modified | Added schema validation, in-memory collision/health/override/embedding normalization, and seeded-app global embedding reindex trigger tests (`399` L) |
| `tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py` | Modified | Added real PG18 `PATCH` test covering whitespace `422`, occupied-bucket `fallback_order = 2`, health reset + `supports_tools_override` preservation, and global embedding reindex (`699` L) |
| `apps/web/src/__tests__/ai-model-edit-modal-api-key.test.tsx`, `story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`, `story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx` | Modified | Extended Vitest suites for Edit mode primary model combobox/discovery, tier/effort PATCH payload, blank guard, and FR/EN Tier vs Effort labels & helper copy (`227` L, `381` L, `369` L) |
| `docs/implementation-artifacts/tech-lead-reports/2026-12-12-story-9-ai-models-edit-tier-effort-primary-model-and-labels-tech-lead-report.md` | Created | Pre-edit §1–§2 and post-implementation §3 Tech Lead Report |
| `docs/implementation-artifacts/tech-lead-reports/README.md`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html` | Regenerated | Synced TLR index and site catalog (`generate_tlr_index.py`, `pnpm site:sync`) |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Python Unit & Audit Suites (`L1a`)**:
  - `.venv/bin/coverage run --parallel-mode -m pytest --no-cov tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py tests/unit/test_ai_model_delete_guards_and_mutations.py tests/unit/test_story_26_6a_queries_and_broker_concurrency.py tests/unit/test_story_19_5_ai_models_usage_and_uniqueness.py tests/unit/test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py -q`: `PASS` (`24 passed` in `26s`).
  - `.venv/bin/pytest tests/unit/test_story_19_2_ai_models_discover_endpoint.py -q`: `PASS` (`9 passed`).
- **PostgreSQL 18 Integration (`L2`)**:
  - `.venv/bin/coverage run --parallel-mode -m pytest --no-cov tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py -q`: `PASS` (`4 passed` in `35s`).
- **Executable `diff-cover`**: `89%` (`69/77` lines covered vs `b9b53cf00d3aa9956d80a470d379350258e85fc9`: `sql_ai_model_mutations.py` `100%`, `ai_models_governance.py` `100%`, `_ai_models_governance_helpers.py` `97.7%`, `schemas/ai_models_hub.py` `92.3%`, `routers/ai_models_hub.py` compacted `/discover` lines additionally verified passing in `test_story_19_2_ai_models_discover_endpoint.py`).
- **OpenAPI & Architecture Gates**:
  - `.venv/bin/python scripts/export_openapi.py --check`: `PASS` (`exit 0`).
  - `.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check`: `PASS` (`0-diff`, `302` OpenAPI operations).
  - `.venv/bin/lint-imports`: `PASS` (`5 kept, 0 broken`; `1013` files, `7471` dependencies).
  - `.venv/bin/python scripts/agent_check.py static`: `PASS` (`17 gates` in `79.83s`).
  - `.venv/bin/python scripts/agent_check.py impact`: All Story 9 impacted suites pass; the sole failure is pre-existing `test_story_26_10_epic_26_closure_ast_and_routes_audit::test_epic_26_harness_files_under_300_lines_and_single_prompt_builder` flagging untouched Story 8 `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py (356 L)`.
- **Frontend Tests, Typecheck & Boundary Lint (`L1b`)**:
  - `pnpm --filter @orcia/web exec vitest run` (7 files: `ai-model-edit-modal-api-key.test.tsx`, `story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`, `story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`, `i18n-dictionary-parity-and-jargon-audit.test.ts`, `story-19-1-ai-models-empty-fields-and-placeholders-guard.test.tsx`, `story-19-5-ai-models-usage-and-active-embedding.test.tsx`, `wave0-lot2-ai-models-supports-tools-toggle.test.tsx`): `PASS` (`7 files, 27 passed`).
  - `pnpm --filter @orcia/web typecheck`: `PASS` (`tsc --noEmit` exit `0`).
  - `pnpm --filter @orcia/web lint`: `PASS` (`check-feature-boundaries.mjs` exit `0`).
- **Site Catalog Sync**: `pnpm site:sync` & `pnpm site:check`: `PASS` (`334 reports, 25 routes, 142 UI primitives`).
- **Acceptance Criteria Status**: `AC-01`..`AC-07` all verified passing.
