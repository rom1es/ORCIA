# Tech Lead & Implementation Report — Story 19.1: Connect an AI Model UI Modal — Empty Fields, Dynamic Provider Placeholders & Removal of Hardcoded Chips (D1)

- **Date**: 2026-11-15
- **Story / Sprint Key**: `19-1-modale-ui-champs-vides-placeholders-fournisseurs-et-suppression-puces-en-dur` (`Epic 19` — Decision D1)
- **Capability(ies)**: `CAP-190` (Reliable AI Models Hub, 0-Token Dynamic Discovery, Real Connection Test & Semantic Embeddings), impacts `CAP-052` / `CAP-053` — classification: `feature`
- **Author / Context**: Amelia (`bmad-dev-worker`) / Implementation of Story 19.1 of Epic 19 on branch `feat/epic-19-hub-modeles-ia-et-embeddings-semantiques`.
- **Associated Commits**: pending

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement

In the "Connect a new AI model" modal (`AiModelConfigModal.tsx`, `AiModelFormFields.tsx`), as well as in related forms and stores (`settingsAiModelsPresets.ts`, `platformSetupStore.tsx`, `SettingsAiModelsQuickForm.tsx`), several model identifier values are currently hardcoded/pre-filled:
- `primaryModel` is pre-filled with `claude-3-7-sonnet` or `gemini-argon` (fictional identifier), and `fallbackModel` with `claude-3-5-haiku` or `gemini-2.5-flash`.
- Clicking provider tiles (`AI_PROVIDER_PRESETS`) forces `primaryModel` to be overwritten with hardcoded models (`preset.samplePrimaryModel`), ignoring the model actually available on the company's infrastructure.
- Clickable chips (`ai-model-quick-chip-*`) suggest static identifiers (`gpt-4o`, `claude-3-7-sonnet`, `gemini-argon`, `llama3.3:70b`, etc.).
- Hydration fallback in `platformSetupStore.tsx:L364` injects a `claude-3-7-sonnet` fallback.

**Expected behavior (Decision D1 & Story 19.1)**:
1. **Empty Fields**: When opening the modal in creation mode and when selecting a provider, `primaryModel` and `fallbackModel` fields must be strictly empty (`value === ""` with no hidden default value or pre-fill).
2. **Dynamic Provider Placeholders**: The `primaryModel` field displays a contextual placeholder depending on the selected provider:
   - Mistral: `ex. : mistral-large-latest` (FR) / `e.g. mistral-large-latest` (EN).
   - Ollama / vLLM: `ex. : llama3.2` (FR) / `e.g. llama3.2` (EN).
   - Google Gemini, OpenAI, Anthropic, Custom: `Identifiant exact publié par le fournisseur` (FR) / `Exact identifier published by provider` (EN).
   - The `fallbackModel` field receives an explicit placeholder: `Modèle de secours optionnel` (FR) / `Optional fallback model` (EN).
3. **Complete Removal of Hardcoded Chips**: No model chip (`ai-model-quick-chip-*`) must be rendered in the DOM.
4. **Preservation of Existing Capabilities**: Default API endpoint URLs, protocol selectors (e.g., Mode B Native vs Mode A OpenAI for Gemini), authentication modes, and tier/effort labels are preserved.
5. **Internationalization (i18n)**: Zero hardcoded user-facing strings in JSX. All placeholders and labels are extracted into `AiModelsHubDictionary` (`apps/web/src/i18n/locales/{ai_models_hub_labels,fr,en}.ts`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt

- **GitNexus Impact Analysis (`direction: "upstream"`, `repo: "ORCIA"`)**:
  - `AI_PROVIDER_PRESETS` (`settingsAiModelsPresets.ts`): consumed by `AiModelFormFields.tsx`, `SettingsAiModelsQuickForm.tsx`. Properties `samplePrimaryModel`, `sampleSecondaryModel`, and `recommendedModels` are removed from preset specifications.
  - `AiModelConfigModal` (`AiModelConfigModal.tsx`): 5 callers (`SettingsAiModelsSection.tsx`, `settings.tsx`, `router.tsx`). Default states change to `""`.
  - `AiModelFormFields` (`AiModelFormFields.tsx`): removal of `recommendedModels` and the quick-chips block (`L218-244`). Integration of dynamic placeholder.
  - `platformSetupStore.tsx`: removal of `"claude-3-7-sonnet"` fallback (line 364), replaced with `""`.
- **Refactoring Opportunities & Line-Count Control**:
  - `AiModelFormFields.tsx` drops from 317 lines to under 260 lines following the removal of chips and static suggestion code.
  - Typed utility function `resolvePrimaryModelPlaceholder(family: string, isFr: boolean, labels: AiModelsHubDictionary): string` centralized in `settingsAiModelsPresets.ts`.
  - Cleanup of hidden chips in `SettingsAiModelsQuickForm.tsx` to eliminate any trace of `gemini-argon` or other obsolete names.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No database / Alembic impact for Story 19.1 (purely frontend UI scope).

### 2.2 Hexagonal Domain Core & Workers
- No backend / worker impact for Story 19.1 (reserved for Stories 19.2 through 19.7).

### 2.3 Backend API Layer, Security & Contracts
- No OpenAPI 3.1 contract change (`0-diff` preserved).

### 2.4 User Interface & Experience (`apps/web/`, `packages/ui/`)
1. **i18n Dictionary (`apps/web/src/i18n/locales/ai_models_hub_labels.ts`)**:
   - Added keys `primaryModelPlaceholderGeneric`, `primaryModelPlaceholderMistral`, `primaryModelPlaceholderOllama`, `fallbackModelPlaceholder` in `AiModelsHubDictionary` (FR and EN).
2. **Preset Specification (`apps/web/src/routes/settingsAiModelsPresets.ts`)**:
   - Cleaned up `ProviderPresetSpec`: removed `samplePrimaryModel`, `sampleSecondaryModel`, `recommendedModels`.
   - Purged `AI_PROVIDER_PRESETS`: zero hardcoded model names.
   - Added `resolvePrimaryModelPlaceholder(modelFamily: string, labels: AiModelsHubDictionary): string`.
   - Removed `resolveRecommendedModelsForProvider`.
3. **Modal and Form Fields (`apps/web/src/features/admin/ai-models/`)**:
   - `AiModelConfigModal.tsx`: `primaryModel` and `fallbackModel` initialized to `""` in creation mode.
   - `AiModelFormFields.tsx`: removed `ai-model-quick-chip-*` chips, added dynamic placeholders, removed model overwriting when clicking a provider preset.
4. **Store Hydration (`apps/web/src/components/platformSetupStore.tsx`)**:
   - Line 364: replaced `"claude-3-7-sonnet"` with `""`.
5. **Compatibility Form (`apps/web/src/routes/SettingsAiModelsQuickForm.tsx` & `SettingsAiModelsSection.tsx`)**:
   - Removed hidden chips and model pre-filling on preset click.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1b (Vitest Frontend)**:
  - `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`: adapt modal test to verify initial emptiness, presence of dynamic placeholder, and absence of quick chips.
  - `apps/web/src/__tests__/gemini-argon-settings-and-assistant.test.tsx` → rename / adapt to `gemini-settings-and-assistant.test.tsx` to test explicit model entry and Mode A / Mode B protocol selector without relying on chips or pre-filling.
  - **New guardrail test (`apps/web/src/__tests__/story-19-1-ai-models-empty-fields-and-placeholders-guard.test.tsx`)**:
    - Verifies that for ALL provider presets in the modal, `primaryModel` and `fallbackModel` remain strictly empty.
    - Verifies the complete absence of any `[data-testid^="ai-model-quick-chip-"]` element in the DOM.
    - Verifies exact placeholder matching (Mistral → `mistral-large-latest`, Ollama → `llama3.2`, Gemini/OpenAI/Anthropic → generic).
    - Fails immediately if any regression reintroduces a default value or a chip.
- **Layer 3**: `pnpm typecheck` and `pnpm turbo run lint` checks.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `apps/web/src/i18n/locales/ai_models_hub_labels.ts` | Modified | Added `primaryModelPlaceholderGeneric`, `primaryModelPlaceholderMistral`, `primaryModelPlaceholderOllama`, `fallbackModelPlaceholder` keys in FR and EN. |
| `apps/web/src/routes/settingsAiModelsPresets.ts` | Modified / Refactored | Purged `samplePrimaryModel`, `sampleSecondaryModel`, `recommendedModels` from `ProviderPresetSpec` and `AI_PROVIDER_PRESETS`. Added `resolvePrimaryModelPlaceholder`. Removed `resolveRecommendedModelsForProvider`. |
| `apps/web/src/features/admin/ai-models/AiModelConfigModal.tsx` | Modified | Initialized `primaryModel` and `fallbackModel` to `""` in creation mode. Removed `recommendedModels` prop. |
| `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` | Modified / Refactored | Removed quick chips (`ai-model-quick-chip-*`), added provider-based dynamic placeholders, removed model overwriting on preset click. 288 lines (< 300 lines). |
| `apps/web/src/routes/SettingsAiModelsQuickForm.tsx` | Modified | Removed hidden chips and model pre-filling on preset click. Dynamic placeholders. |
| `apps/web/src/routes/SettingsAiModelsSection.tsx` | Modified | Cleaned up calls to `resolveRecommendedModelsForProvider`. |
| `apps/web/src/components/platformSetupStore.tsx` | Modified | Removed hardcoded `"claude-3-7-sonnet"` fallback, replaced with `""`. |
| `apps/web/src/__tests__/gemini-settings-and-assistant.test.tsx` | Renamed / Refactored | Former `gemini-argon-settings-and-assistant.test.tsx` adapted to test initial emptiness, placeholders, and explicit model input. |
| `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx` | Modified | Adapted modal test (initial emptiness, absence of chips, manual entry). |
| `apps/web/src/__tests__/story-19-1-ai-models-empty-fields-and-placeholders-guard.test.tsx` | Created | Strict guardrail suite validating absence of pre-filling and chips across all presets (FR and EN). |
| `docs/product/capabilities.yaml` | Modified | Updated `CAP-052` (added guardrail test, reference 19-1). |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Moved `19-1-...` to `review` status. |

### 3.2 Quantitative Results, Metrics & Quality
- **Vitest Unit & Component Tests (`apps/web`)**:
  - `src/__tests__/story-19-1-ai-models-empty-fields-and-placeholders-guard.test.tsx`: **3/3 passed** (100%).
  - `src/__tests__/gemini-settings-and-assistant.test.tsx`: **2/2 passed** (100%).
  - `src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`: **5/5 passed** (100%).
  - `src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`: **7/7 passed** (100%).
- **Static Quality & Architecture**:
  - `pnpm turbo run lint typecheck`: **6/6 passed**, `0 error`.
  - `.venv/bin/ruff check .`: `All checks passed!`.
  - `.venv/bin/ruff format --check .`: `795 files already formatted`.
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: `Success: no issues found in 312 source files`.
  - `.venv/bin/lint-imports`: `5 contracts kept, 0 broken`.
  - `.venv/bin/pytest tests/unit/test_codebase_architectural_anti_patterns_audit.py`: **4 passed**, `0 warning`.
  - `pnpm site:check`: `Manifest in sync` (57/57 live capabilities reference at least one test).

### 3.3 Validation & Testing Procedure Across the Pyramid (`AD-17`)
- **Layer 1b — Frontend TS (`Vitest`)**:
  - Exhaustive validation of initial text field state (`primaryModel === ""`, `fallbackModel === ""`).
  - Validation of provider tile selection behavior: preservation of empty fields, instant placeholder adaptation (`ex. : mistral-large-latest` for Mistral, `ex. : llama3.2` for Ollama/vLLM, `Identifiant exact publié par le fournisseur` for OpenAI/Anthropic/Google).
  - Validation of complete absence of any model chip element (`ai-model-quick-chip-*`).
- **Layer 3 — API Contracts & Strict Typing**:
  - No backend API contract changes (reserved for Stories 19.2 through 19.7).
  - Zero-error strict TypeScript typing (`tsc --noEmit`).
- **Layer 5 — F5 Survival & Visual Non-Regression**:
  - Lifecycle and rehydration tests validated (`story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`).
