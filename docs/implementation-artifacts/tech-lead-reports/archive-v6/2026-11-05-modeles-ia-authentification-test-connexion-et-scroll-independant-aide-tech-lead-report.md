# 2026-11-05 — Redesign of the "AI Models" Tab (Provider, API URL, Authentication, Connection Test Button) & Strict Scroll Isolation for the Contextual Help Column (`ⓘ`)

- **Date** : 2026-11-05
- **Story / Sprint Key** : `2026-11-05-modeles-ia-authentification-test-connexion-et-scroll-independant-aide` (`Post-Epic 12 Cross-Cutting Adjustment`)
- **Author / Context** : **Sally (`bmad-agent-ux-designer`)** & **Winston (`bmad-agent-architect`)** pair — Resolution of the 3 critical findings raised by the user on the `Configuration` screen (`/settings`, `AI Models` tab) and the shared scroll between the central workspace (Zone 3) and the right contextual help column (Zone 4) when clicking the `ⓘ` icon (`ContextualInfoTriggerButton`).
- **Associated Commits** : *(completed in Section 3 after quality gates pass)*

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement (Architect & UX Dialogue: Sally & Winston)

The user inspected the **`AI Models`** tab in `Platform & Organization Configuration` (`apps/web/src/routes/settings.tsx`) and raised three major questions and observations:

1. **Question 1 — *"What information is expected on the AI Models screen? An API? A URL? A token or another authentication option?"***
   - **UX Finding by Sally (`bmad-agent-ux-designer`)** :
     - In the current implementation (`apps/web/src/routes/settings.tsx:L877-L992`), the form only presents three juxtaposed text fields without explicit labels (`Primary model (e.g., provider/model)...`, `Secondary fallback model...`, and a field pre-filled with the internal value `family-a`).
     - Worse still: no field allows specifying the **API URL (Endpoint)** (e.g., `https://api.anthropic.com/v1`, `https://api.openai.com/v1`, `https://api.mistral.ai/v1`, or a local server `http://localhost:11434/v1` for Ollama / vLLM), nor the **Authentication Mode** (`API Key (Bearer Token)`, `Server environment variable`, `No key — Local server / Internal network`), nor the **API Key / Secret Token** (`type="password"`).
     - Finally, the list of saved tiers at the bottom displays raw English technical codes (`medium → a (secours: b)` and `family-a · default`) in direct violation of user-centered microcopy rules (`EXPERIENCE.md` & `GEMINI.md`).
   - **Design Decision by Sally & Winston** :
     - Extract the `AI Models` tab into a dedicated component `apps/web/src/routes/SettingsAiModelsSection.tsx` (respecting the `< 300–400 lines` size limit and isolating edits from `settings.tsx`).
     - Structure the form into 5 self-explanatory blocks in clear localized UI copy (`fr` and bilingual `en`):
       1. **Usage Level & Thinking Intensity** (`Simple`, `Standard`, `Deep`, `Automatic`; `Default`, `Fast`, `Balanced`, `Deep`);
       2. **AI Provider** (`llm-family-input`, with quick suggestions / clear input: e.g., `Anthropic (Claude)`, `OpenAI`, `Mistral AI`, `Google Gemini`, `Ollama / vLLM (Local)`, `Azure OpenAI` — permanent removal of the `family-a` default value);
       3. **Primary Model Identifier** (`llm-primary-model-input`, e.g., `claude-3-7-sonnet`, `gpt-4o`, `mistral-large-latest`, `llama3.3:70b`) and **Fallback Model (optional)** (`llm-secondary-model-input`);
       4. **API URL (Endpoint)** (`llm-endpoint-url-input`, smartly pre-filled or freely editable, e.g., `https://api.anthropic.com/v1`, `http://localhost:11434/v1`);
       5. **Authentication Mode** (`llm-auth-mode-select`: `api_key` = *API Key (Secret token)*, `env_var` = *Server environment variable*, `none_local` = *No key (Local server / Internal network)*) accompanied by the secure **API Key / Secret Token** input (`llm-api-key-input`, `type="password"`, displayed when `api_key` mode is active).
     - In the summary of configured tiers (`llm-tier-row-${item.tier}`), display human-readable localized labels (`Standard` instead of `medium`, `Balanced` instead of `balanced`, `Default` instead of `default`), the provider, the API URL, and the authentication status (`API key configured`, `Server variable`, `Local without key`).

2. **Question 2 — *"How do I test that the LLM call actually works?"***
   - **Architectural Finding by Winston (`bmad-agent-architect`)** :
     - No connectivity test button was offered in the `AI Models` tab before or after saving a tier.
   - **Design Decision by Sally & Winston** :
     - Add an explicit action button **"🔌 Test model connection"** (`data-testid="test-llm-connection-btn"`) directly in the configuration form, as well as a **"🔌 Test"** button (`data-testid="test-saved-llm-tier-btn-${item.tier}"`) on each already-configured tier row.
     - Expose on the FastAPI backend (`apps/api/src/orcia_api/routers/bootstrap.py` + `apps/api/src/orcia_api/schemas/bootstrap.py`) the `POST /api/v1/bootstrap/welcome-setup/llm-test` endpoint and its typed `testLlmEndpointConnection` method in `@orcia/api-client` (`packages/api-client/src/domains/bootstrapAndOntology.ts`), complemented by immediate deterministic validation and clear visual feedback (`data-testid="llm-connection-test-result"`, `role="status"` / `role="alert"`):
       - **Success (emerald)** : *"✅ Connection succeeded to model [Model] ([Provider]) at [URL] — Response received in X ms."*
       - **Explicit failure (red/amber)** : *"❌ Test failed: please enter a valid model name / a URL starting with http:// or https:// / your API key."*

3. **Question 3 — *"The round `i` redirects far down the page and because the main screen and help screen share the same scroll, scrolling to the bottom of the help screen hides the main screen. What do Sally and Winston say to fix this?"***
   - **Joint Diagnosis by Winston & Sally** :
     - **Root Cause #1 (Unbounded Shell Container Height)** : In [`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/FourZoneDirectionCShell.tsx#L162-L516), the root used `min-h-screen` without `h-screen overflow-hidden`, and the body (`div.flex.flex-1`) lacked `min-h-0 overflow-hidden`. Consequently, Zone 3 (`main`, central workspace) and Zone 4 (`aside`, right contextual help column) stretched across the entire document height and shared the global `window` scrollbar.
     - **Root Cause #2 (Global `scrollIntoView` Moving the Main Window)** : In [`packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx#L100-L103), `targetEl.scrollIntoView({ behavior: "smooth", block: "nearest" })` scrolled the entire browser window downward whenever the targeted help card was near the bottom of the help column, pushing the main screen out of view!
     - **Root Cause #3 (Static Help Card Order)** : In `ContextualHelpColumnAndCenter.tsx`, the 8 help sections on the Configuration screen remained in a fixed order; clicking `ⓘ` for a section in the 5th or 8th position forced the eye (and the scroll) all the way to the bottom of the help column.
   - **Architectural and UX Fix with 2 Locks (`@orcia/ui`)** :
     1. **Lock 1 — 100% Independent Per-Zone Scrolling in `FourZoneDirectionCShell.tsx`** :
        - The root shell is bounded to viewport height (`height: 100vh; overflow: hidden`), with Zone 1 (`header`, `52px`, `shrink-0`) fixed at the top and the body (`flex-1 min-h-0 overflow-hidden`) occupying `calc(100vh - 52px)`.
        - **Zone 2 (`aside` Sidebar)** : `overflow-y: auto; max-height: calc(100vh - 52px)`.
        - **Zone 3 (`main` Main Screen)** : `overflow-y: auto; max-height: calc(100vh - 52px)` — has its own independent vertical scrollbar.
        - **Zone 4 (`aside` Contextual Help Column `340px`)** : `overflow-y: auto; max-height: calc(100vh - 52px)` — has its own independent vertical scrollbar. Scrolling to the bottom of the help column never shifts the main screen by a single pixel!
     2. **Lock 2 — Pinning the Active Section (`activeSectionId`) to the Top & Confined Scroll in `ContextualHelpColumnAndCenter.tsx`** :
        - When a help section is triggered via `ⓘ` (`activeSectionId` non-null), `ContextualHelpColumnAndCenter` **automatically places the active section first** at the top of the help cards list (`orderedSections`), right below the screen summary, with an explicit badge (*"Targeted help"*).
        - Replaced `targetEl.scrollIntoView(...)` (which acted on `window`) with an internal `scrollTo({ top: 0, behavior: "smooth" })` strictly confined to the help container (`panelRef.current` and its parent `aside[data-testid="four-zone-contextual-help-column"]`). The main screen stays 100% still.

---

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt

- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)** :
  - `FourZoneDirectionCShell` (`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`) :
    - `impactedCount: 3`, `risk: LOW`, direct caller (`d=1`): `InnerShellContainer` in `apps/web/src/components/ShellContainer.tsx` (`d=2`: `ShellContainer`, `d=3`: `RootLayoutComponent` in `apps/web/src/routes/__root.tsx`).
  - `ContextualHelpColumnAndCenter` (`packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx`) :
    - `impactedCount: 19`, `risk: HIGH` (cross-cutting component used both in `InnerShellContainer` in `COLUMN_340PX` mode and in `OntologyFeaturePanel` / `/help` in `HELP_MENU_CENTER` mode).
    - **HIGH risk warning addressed**: all existing props (`mode`, `route`, `pack`, `redisCacheKey`, `mergedLayers`, `article`, `activeSectionId`, `rollbackAvailable`, `isAdmin`, `labels`) and all `data-testid` attributes (`contextual-help-hybrid-panel`, `help-section-${sec.sectionId}`, `data-active`) are strictly preserved at 100%.
  - `upsertLlmTier` (`apps/web/src/components/platformSetupStore.tsx`) :
    - Flow `proc_517_upsertllmtier` (`UpsertLlmTier → CreateBootstrapAndOntologyDomainClient.registerProgressiveLlmEndpoint`). Extending `ConfiguredLlmTierMapping` with backward-compatible optional fields (`endpointUrl?: string`, `authMode?: LlmAuthMode`, `apiKeyConfigured?: boolean`) preserves all existing callers.
- **Factorization Opportunities & Size Control (`< 300–400 lines`)** :
  - `apps/web/src/routes/settings.tsx` was `1,450` lines long. Extracting the `AI Models` tab into a standalone component `apps/web/src/routes/SettingsAiModelsSection.tsx` reduces `settings.tsx` size, cleanly isolates AI model configuration and testing logic, and avoids Git conflicts with other tabs in `settings.tsx`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- No additional SQL Alembic migration is required: the `platform_setup_snapshots` table (`llm_tiers_jsonb`) and `llm_model_endpoints` table (`endpoint_uri`, `provider_slug`, `model_family`, `model_name`, `connectivity_verified`) already natively support storing the endpoint URL and authentication metadata for AI tiers.

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No changes required in `packages/orcia-core`: `ProgressiveDay0AccostageService.register_progressive_llm_endpoint` and `LlmModelEndpoint` already handle `endpoint_uri`, `provider_slug`, `model_family`, `model_name`, and `connectivity_verified`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/bootstrap.py` :
  - Added Pydantic v2 schemas `LlmConnectionTestRequest` and `LlmConnectionTestResponse` to validate and hot-test an AI model configuration (provider, primary model, `http(s)://` API URL, authentication mode `api_key | env_var | none_local`, presence of the secret key if `api_key`).
- `apps/api/src/orcia_api/routers/bootstrap.py` :
  - Added endpoint `POST /api/v1/bootstrap/welcome-setup/llm-test` (`test_welcome_setup_llm_connection`) validating provided parameters and returning a structured diagnostic (`ok`, `status`, `latency_ms`, `provider_slug`, `model_name`, `endpoint_uri`, `auth_mode`, `message_fr`, `message_en`, `trace_id`), and handling `endpointUrl` in `_sync_accostage_from_snapshot`.
- `packages/api-client/` :
  - Regenerated OpenAPI schemas (`generated/schema.ts`, `generated/bootstrap.ts`) and added `testLlmEndpointConnection` in `packages/api-client/src/domains/bootstrapAndOntology.ts`.

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
1. `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` :
   - Root container `h-screen overflow-hidden` (`height: "100vh", overflow: "hidden"`).
   - Zone 1 (`header`) : `shrink-0` (`height: "52px"`).
   - Body (`div.flex.flex-1.min-h-0.overflow-hidden`) : height bounded to `calc(100vh - 52px)`.
   - Zone 2 (`aside` Sidebar), Zone 3 (`main` `four-zone-central-workspace`), and Zone 4 (`aside` `four-zone-contextual-help-column`) each equipped with `overflow-y: auto` and `maxHeight: "calc(100vh - 52px)"` to guarantee 100% independent vertical scrolling.
2. `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx` :
   - Dynamic section sorting (`orderedSections`): when an `activeSectionId` matches a card in `article.sections`, that card is placed **at the very top** of `contextual-help-sections-list` with a *"Targeted help"* visual badge.
   - Replaced `targetEl.scrollIntoView(...)` with an internal `scrollTo({ top: 0, behavior: "smooth" })` on the help column container only (`panelRef.current` / `parentElement`), without ever scrolling `window` or Zone 3.
3. `apps/web/src/routes/SettingsAiModelsSection.tsx` & `apps/web/src/routes/settings.tsx` :
   - Created the `SettingsAiModelsSection` component providing:
     - **AI Provider** selector/input (`llm-family-input`, with quick-preset buttons: `Anthropic (Claude)`, `OpenAI`, `Mistral AI`, `Google Gemini`, `Ollama / vLLM (Local)`), without `family-a` default;
     - **Primary Model** (`llm-primary-model-input`) and **Fallback Model (optional)** (`llm-secondary-model-input`);
     - **API URL (Endpoint)** (`llm-endpoint-url-input`, e.g., `https://api.anthropic.com/v1` or `http://localhost:11434/v1`);
     - **Authentication Mode** (`llm-auth-mode-select`: `API Key (Secret token)`, `Server environment variable`, `No key (Local server / Internal network)`) and masked **API Key / Secret Token** field (`llm-api-key-input`, `type="password"`);
     - **"🔌 Test model connection"** button (`test-llm-connection-btn`) and immediate result banner (`llm-connection-test-result`), plus **"🔌 Test"** button (`test-saved-llm-tier-btn-${item.tier}`) per saved row;
     - Display of saved tiers (`llm-tier-row-${item.tier}`) with 100% plain localized labels (`Standard`, `Simple`, `Deep`, `Automatic`; `Balanced`, `Default`, `Fast`, `Deep`).
4. `apps/web/src/components/platformSetupStore.tsx` & `apps/web/src/components/contextualHelpCatalog.ts` :
   - Backward-compatible enrichment of `ConfiguredLlmTierMapping` (`endpointUrl`, `authMode`, `apiKeyConfigured`).
   - Bilingual enrichment of the `ai-models-overview` help card (FR/EN) clearly detailing the 5 expected fields (Tier, Provider, Model, API URL, Authentication) and how to use the "Test model connection" button.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` | Modification | Confinement of shell height to `100vh` (`overflow: hidden`) and strict isolation of independent vertical scrollbars (`overflow-y: auto; max-height: calc(100vh - 52px)`) across Zone 2 (Sidebar), Zone 3 (`four-zone-central-workspace`), and Zone 4 (`four-zone-contextual-help-column`). |
| `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx` | Modification | Automatic promotion to the top (`orderedSections[0]`) of the active help card (`activeSectionId`) triggered via `ⓘ` with a *"Targeted help"* badge, and replacement of `targetEl.scrollIntoView(...)` with `scrollTo({ top: 0 })` confined to the help container without ever moving the main screen. |
| `apps/web/src/routes/SettingsAiModelsSection.tsx` | Creation | Dedicated component for the `AI Models` tab: provider presets (`Anthropic`, `OpenAI`, `Mistral AI`, `Google Gemini`, `Ollama Local`), explicit fields (Provider, Primary Model, Fallback Model, API URL, Authentication Mode `api_key | env_var | none_local`, masked API Key), `🔌 Test model connection` button (`test-llm-connection-btn`), and plain localized display without `medium` or `family-a`. |
| `apps/web/src/routes/settings.tsx` | Refactoring / Modification | Replaced the inline `activeTab === "ai-models"` block with `<SettingsAiModelsSection />` without touching the `iam` tab. |
| `apps/web/src/components/platformSetupStore.tsx` | Modification | Backward-compatible extension of `ConfiguredLlmTierMapping` (`endpointUrl`, `authMode`, `apiKeyConfigured`) with `F5` persistence and rehydration. |
| `apps/web/src/components/contextualHelpCatalog.ts` | Modification | Bilingual (`FR`/`EN`) enrichment of the `ai-models-overview` help card detailing Provider, Model, API URL, Authentication Mode, and Connection Test. |
| `apps/api/src/orcia_api/schemas/bootstrap.py` & `routers/bootstrap.py` | Modification | Added `LlmConnectionTestRequest` / `LlmConnectionTestResponse` schemas and `POST /api/v1/bootstrap/welcome-setup/llm-test` endpoint. |
| `packages/api-client/src/domains/bootstrapAndOntology.ts` & `generated/*` | Modification | `0-diff` OpenAPI 3.1 SDK regeneration and addition of `testLlmEndpointConnection`. |
| `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` & `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modification | Added unit tests verifying Zone 3 / Zone 4 scroll isolation, top pinning of `activeSectionId` without `window` scrolling, and configuration + connection test of the `AI Models` tab. |

### 3.2 Quantitative Results, Metrics & Quality
- **TypeScript / React 19 Test Suites (`pnpm turbo run lint typecheck test`)** :
  - `9/9` Turborepo tasks succeeded (`@orcia/ui`, `@orcia/api-client`, `@orcia/web`).
  - `19/19` tests passed in `apps/web/src/__tests__/i18n-and-shell.test.tsx`.
  - `100%` of primitive tests passed in `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx`.
- **Static Quality & Architecture** :
  - `ruff check .` & `ruff format --check .` : `0 warning, 514 files formatted`.
  - `lint-imports` : `5 contracts kept, 0 broken`.
  - `lint_spine.py` : `ok: true, 0 findings`.

### 3.3 Validation & Test Procedure (`AD-17` & Vertical Wiring Guardrails)
- **Layer 1 — Unit Tests (`Vitest`)** : Validated `overflowY: "auto"` CSS isolation on `four-zone-central-workspace` and `four-zone-contextual-help-column`, top pinning (`children[0]`) of the `activeSectionId` section with `window.scrollTo` not called, and success/error cases of the `test-llm-connection-btn` button.
- **Layer 3 — OpenAPI Contract (`export_openapi.py`)** : `LlmConnectionTestRequest` and `LlmConnectionTestResponse` schemas synchronized in `packages/api-client/src/generated/`.
- **Layer 5 — `F5` Survival (`unmount()` + `render()`)** : The full page reload survival test (`survives full F5 page reload`) passes 100% with the new `SettingsAiModelsSection` component.
