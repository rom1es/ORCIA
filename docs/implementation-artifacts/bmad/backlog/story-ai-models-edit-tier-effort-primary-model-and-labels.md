---
id: 9
type: story
title: "Enable editing primary model, tier, and effort in AI Models Hub modal and clarify tier vs effort labels"
parent: backlog
covers: [CAP-076, CAP-190]
invariants: [AD-19, AD-21, AD-24, R-CORE-10]
context:
  - docs/architecture/ARCHITECTURE-SPINE.md
  - docs/product/capabilities-index.md
  - apps/web/src/routes/settings.tsx
  - apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx
  - apps/web/src/features/admin/ai-models/useAiModelConfigModalState.ts
  - apps/api/src/orcia_api/schemas/ai_models_hub.py
  - apps/api/src/orcia_api/routers/ai_models_hub.py
  - packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py
  - packages/orcia-core/src/orcia_core/orchestration/_ai_models_governance_helpers.py
after: []
refined: true
hitl: false
risk: medium
---

# Enable editing primary model, tier, and effort in AI Models Hub modal and clarify tier vs effort labels

## User Value & Problem Statement

As a platform administrator editing an existing AI model configuration in the AI Models Hub modal (`Modifier la configuration du modèle` / `Edit model configuration`), I want:
1. Clear, distinct labels and helper copy explaining the difference between the routing **Model Tier** (`inference_tier`) and the default **Effort level** (`effort`), with edits to both persisted cleanly;
2. The **Primary model identifier** combobox (`ai-model-primary-model-input`) to remain editable and selectable in Edit mode (no `disabled` / `not-allowed` forbidden cursor) so I can switch or correct a model without deleting and recreating the mapping.

### Diagnosed Root Causes

1. **Ambiguous `"Modèles IA"` vs `"Effort"` labels & non-persisted edits:**
   - `apps/web/src/routes/settings.tsx` (`L92-L103`) constructs `tierAndEffortLabels` with `tierLabel: copy.tabs.models` (`"Modèles IA"` FR / `"AI Models"` EN) and hardcoded `effortLabel: "Effort"`, bypassing the dedicated bilingual labels already defined in `apps/web/src/i18n/locales/ai_models_hub_labels.ts` (`L170-L171`: `"Niveau de modèle"` / `"Niveau d'effort"`) and `apps/web/src/i18n/locales/ai_models_hub_labels_en.ts` (`L39-L40`: `"Model Tier"` / `"Effort level"`). Users cannot tell routing tier (`inference_tier`) apart from reasoning depth (`effort`).
   - In Edit mode (`mode === "edit"`), `EffortSelector` leaves both selects enabled, yet `useAiModelConfigModalState.ts` (`L239-L254`) omits `inference_tier` and `effort` from `AiModelPatchRequest`, and the backend PATCH schema, router, PG18 SQL mutation, and in-memory update helpers do not accept or persist them.
2. **Primary model combobox locked (`cursor: not-allowed`) in Edit mode:**
   - `apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx` (`L82`) passes `disabled={mode === "edit"}` to `OrciaModelCombobox` (`testId="ai-model-primary-model-input"`), disabling the input and setting `cursor: not-allowed` on the refresh and chevron buttons (`packages/ui/src/primitives/OrciaModelCombobox.tsx:216-255`).
   - `useAiModelConfigModalState.ts` (`L239-L254`), `AiModelPatchRequest` (`apps/api/src/orcia_api/schemas/ai_models_hub.py:102-118`), `update_ai_model_mapping` (`apps/api/src/orcia_api/routers/ai_models_hub.py:167-228`), `update_ai_model_mapping_pg18` (`packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py:155-235`), and `AiModelsHubService.update_mapping` / `apply_inmemory_mapping_update` (`ai_models_governance.py:175-216`, `_ai_models_governance_helpers.py:142-218`) do not accept or persist `model_name`.

## Scope & Explicit Non-Goals

### In Scope

- **Backend schema & router (`ai_models_hub.py` schema & router):**
  - Add optional `model_name: str | None = Field(default=None, min_length=1, max_length=128)` (rejecting blank/whitespace-only strings with HTTP 422), `inference_tier: InferenceTierLiteral | None = None`, and `effort: InferenceEffortLiteral | None = None` to `AiModelPatchRequest`.
  - Pass `model_name`, `inference_tier`, and `effort` in `PATCH /api/v1/settings/ai-models/mappings/{mapping_id}` to both `update_ai_model_mapping_pg18` and `hub_svc.update_mapping`.
- **Backend PG18 & in-memory persistence (`sql_ai_model_mutations.py`, `ai_models_governance.py`, `_ai_models_governance_helpers.py`):**
  - Persist updated `model_name` (stripped), `inference_tier`, and `effort` when provided.
  - **PG18 `UNIQUE (scope_id, inference_tier, effort, fallback_order)` safety** (`infra/migrations/versions/0022_epic_8_settings_rbac_llm_tiers_and_wizards.py:85`): whenever the effective `(inference_tier, effort)` changes (including normalizing `inference_tier = "auto"`, `effort = "default"` when `usage` switches to `"embedding"`), recompute `fallback_order = COALESCE(MAX(fallback_order), 0) + 1` for the target `(scope_id, target_tier, target_effort)` bucket (`AND id <> :id`) before `UPDATE` so no `UniqueViolationError` can occur. Apply equivalent collision-free `fallback_order` update in `apply_inmemory_mapping_update`.
  - When `model_name` changes (after `.strip()`), re-infer `supports_tools_detected` via `infer_default_supports_tools(...)` if `supports_tools` is not explicitly provided (preserving `supports_tools_override`, or `False` for `embedding`), and reset `health_status = 'UNTESTED'` so stale connectivity badges from the previous model ID are cleared.
  - Preserve the existing active global embedding reindex trigger (`ai_models_hub.py:226-227`) when an active `GLOBAL` `embedding` mapping's `model_name` changes.
- **OpenAPI & `@orcia/api-client` sync:**
  - Regenerate `packages/api-client/openapi.json`, `packages/api-client/src/generated/schema.ts`, and `packages/api-client/src/generated/ai_models_hub.ts` via `.venv/bin/python scripts/export_openapi.py` and verify `export_openapi.py --check`.
- **Frontend modal & i18n:**
  - Wire `apps/web/src/routes/settings.tsx` (`L92-L103`) to use `dictionary.aiModelsHub.tierLabel` (`"Niveau de modèle"` FR / `"Model Tier"` EN) and `dictionary.aiModelsHub.effortLabel` (`"Niveau d'effort"` FR / `"Effort level"` EN) instead of `copy.tabs.models` and hardcoded `"Effort"`.
  - Add concise bilingual FR/EN helper descriptions / tooltips in `ai_models_hub_labels.ts` and `ai_models_hub_labels_en.ts` (rendered in `AiModelFormFields.tsx` beside/under `EffortSelector`) clearly explaining: **Tier** selects which routing/complexity slot the model serves; **Effort** sets its default reasoning depth.
  - Remove `disabled={mode === "edit"}` from `OrciaModelCombobox` (`testId="ai-model-primary-model-input"`) in `AiModelAuthAndEndpointFields.tsx` (`L82`) so primary model editing, discovery refresh, and dropdown selection work in Edit mode.
  - Update `useAiModelConfigModalState.ts` (`L239-L254`) to validate non-empty `primaryModel.trim()` and send `model_name`, `inference_tier` (`usage === "embedding" ? "auto" : selectedTier`), and `effort` (`usage === "embedding" ? "default" : selectedEffort`) in `AiModelPatchRequest`.
- **Canonical tests:**
  - Extend existing Python unit (`tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py`), PG18 integration (`tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py`), and Vitest suites (`ai-model-edit-modal-api-key.test.tsx`, `story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`, `story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`, `i18n-dictionary-parity-and-jargon-audit.test.ts`).

### Explicit Non-Goals

- Do **not** alter the DB schema or add Alembic migrations (existing `workspace_llm_tier_mappings` columns and constraints already support this via `fallback_order` recomputation).
- Do **not** change `provider_slug` / `model_family` immutability in Edit mode, `rotate-key` mode behavior, or Gemini discovery pagination (Story 7 / Story 8).
- Do **not** alter runtime chat turn `thinking_effort` / speed-mode override semantics in `assistant_llm_bridge.py`.

## Acceptance Criteria (Given / When / Then)

- **AC-01 (Clear bilingual Tier vs Effort labels & helper copy):**
  - **Given** the AI Models Hub modal in FR or EN (`settings.tsx`, `AiModelFormFields.tsx`),
  - **When** the `EffortSelector` renders for `usage === "chat"`,
  - **Then** the tier select displays `Niveau de modèle` (FR) / `Model Tier` (EN) (never `"Modèles IA"` / `"AI Models"`), the effort select displays `Niveau d'effort` (FR) / `Effort level` (EN), and bilingual helper copy clarifies that **Tier** selects the routing slot while **Effort** sets default reasoning depth (`i18n-dictionary-parity-and-jargon-audit.test.ts` passes).
- **AC-02 (Primary model combobox editable in Edit mode):**
  - **Given** `AiModelConfigModal` opened with `mode === "edit"`,
  - **When** the administrator inspects or interacts with `ai-model-primary-model-input`,
  - **Then** the input, refresh button, and dropdown toggle are enabled (no `disabled` attribute or `not-allowed` cursor), typing or picking a discovered model updates `primaryModel`, and submitting sends `model_name` in `PATCH`.
- **AC-03 (Tier & Effort persisted on Edit):**
  - **Given** an existing `chat` mapping opened in `mode === "edit"`,
  - **When** the administrator changes `inference_tier` and/or `effort` and submits,
  - **Then** `useAiModelConfigModalState` sends `inference_tier` and `effort` in `PATCH` (or `"auto"` / `"default"` when `usage === "embedding"`), and the updated values persist in PG18 and after reload.
- **AC-04 (`UNIQUE (scope_id, inference_tier, effort, fallback_order)` collision safety):**
  - **Given** two mappings in the same `scope_id`, where bucket `(tier_B, effort_B)` already has a mapping with `fallback_order = 1`,
  - **When** the first mapping is edited via `PATCH` to `(tier_B, effort_B)`,
  - **Then** `fallback_order` is recomputed cleanly to `2` in both `update_ai_model_mapping_pg18` and `apply_inmemory_mapping_update` with zero `UniqueViolationError` / HTTP 500.
- **AC-05 (Health reset, `supports_tools` re-inference & blank guard on `model_name` change):**
  - **Given** a mapping whose `health_status` is `"OK"` and `model_name` changes via `PATCH`,
  - **When** `supports_tools` is not explicitly passed,
  - **Then** `health_status` resets to `"UNTESTED"`, `supports_tools_detected` is re-inferred from the new `model_name` (respecting `supports_tools_override`), and blank/whitespace-only `model_name` is rejected with HTTP 422.
- **AC-06 (Global embedding reindex trigger preserved):**
  - **Given** an active `GLOBAL` `embedding` mapping whose `model_name` is updated via `PATCH`,
  - **When** the update succeeds,
  - **Then** `trigger_global_reindexing_job` is still triggered as before.
- **AC-07 (OpenAPI & `@orcia/api-client` sync):**
  - **Given** the updated `AiModelPatchRequest` Pydantic schema,
  - **When** `.venv/bin/python scripts/export_openapi.py --check` runs,
  - **Then** it exits `0` with zero schema drift.

## Invariants & Boundaries

- Binding invariants: `AD-19` (hexagonal DAG, zero SDKs in domain/ports), `AD-21` (SSRF guard on endpoint updates), `AD-24` (0-token discovery, real probes, global embedding uniqueness & reindex), `R-CORE-10` (100% FR/EN typed i18n parity, zero jargon), `R-CORE-11` (`<= 300-400 L` file ceiling, §1–§2 TLR pre-edit).

## Verification Matrix

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| AC-01 | Render Settings -> AI Models modal in FR & EN | Labels show `Niveau de modèle` / `Model Tier` + `Niveau d'effort` / `Effort level` + helper copy; i18n & jargon tests pass | Frontend `L1b` (`story-17-5-*`, `i18n-dictionary-parity-and-jargon-audit.test.ts`) |
| AC-02 | `AiModelConfigModal` in `mode="edit"` | `ai-model-primary-model-input` + refresh/toggle enabled; `PATCH` includes `model_name` | Frontend `L1b` (`ai-model-edit-modal-api-key.test.tsx`, `story-19-2-*`) |
| AC-03 | `PATCH` with `inference_tier`, `effort`, `model_name` | `useAiModelConfigModalState` emits updated fields; backend returns & persists them | Frontend `L1b` + Python `L1a` (`test_story_17_5_ai_models_hub_secrets_and_lifecycle.py`) |
| AC-04 | Move mapping into occupied `(scope_id, tier, effort)` bucket | `fallback_order` increments cleanly; zero PG18 unique violation | Python `L1a` + PG18 `L2` (`test_story_17_5_ai_models_hub_postgres18.py`) |
| AC-05 | Change `model_name` on `"OK"` mapping; send `"   "` | `health_status == "UNTESTED"`, `supports_tools` re-inferred; whitespace rejected `422` | Python `L1a` + PG18 `L2` (`test_story_17_5_*`) |
| AC-06 | Update `model_name` on active `GLOBAL` `embedding` | Reindex trigger executes on updated active global embedding | Python `L1a` / `L2` (`test_story_17_5_*` / `test_story_19_5_*`) |
| AC-07 | Run `export_openapi.py --check` & `agent_check.py static` | Exit `0`, zero OpenAPI/lint/type/DAG drift, `diff-cover >= 80%` | Tooling (`export_openapi.py --check`, `agent_check.py`) |

## References

- spine — `docs/architecture/ARCHITECTURE-SPINE.md` (`AD-19`, `AD-21`, `AD-24`)
- capabilities — `docs/product/capabilities-index.md` (`CAP-076`, `CAP-190`)
- frontend — `apps/web/src/routes/settings.tsx`, `apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx`, `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx`, `apps/web/src/features/admin/ai-models/useAiModelConfigModalState.ts`, `apps/web/src/i18n/locales/ai_models_hub_labels.ts`, `apps/web/src/i18n/locales/ai_models_hub_labels_en.ts`
- backend — `apps/api/src/orcia_api/schemas/ai_models_hub.py`, `apps/api/src/orcia_api/routers/ai_models_hub.py`, `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py`, `packages/orcia-core/src/orcia_core/orchestration/ai_models_governance.py`, `packages/orcia-core/src/orcia_core/orchestration/_ai_models_governance_helpers.py`
