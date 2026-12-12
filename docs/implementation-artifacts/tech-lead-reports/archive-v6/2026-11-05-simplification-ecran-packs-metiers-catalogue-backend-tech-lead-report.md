# 2026-11-05 — Simplifying the "Business Packs" Screen via Backend Catalog Selection (`GET /api/v1/pack-builder/installed-packs` & `<SettingsPacksSection />`)

> **File Naming Convention (Mandatory — created BEFORE any code modification)** :
> - Adjustment request, fix, or out-of-Story enhancement: `docs/implementation-artifacts/tech-lead-reports/2026-11-05-simplification-ecran-packs-metiers-catalogue-backend-tech-lead-report.md`

- **Date** : 2026-11-05
- **Story / Sprint Key** : `2026-11-05-simplification-ecran-packs-metiers-catalogue-backend` (`Post-Epic 12 Cross-Cutting Adjustment — Business Packs UX & Architecture`)
- **Author / Context** : **Sally (`bmad-agent-ux-designer`)** & **Winston (`bmad-agent-architect`)** pair — Removal of the 3 free-text input fields (`Pack ID`, `1.0.0`, `GLOBAL`) in the `Business Packs` tab of `/settings`, exposure of the real catalog of installed Business Packs from the backend (`GET /api/v1/pack-builder/installed-packs` per `AD-20`), guided activation-scope selection (`Entire Platform` or `Division / BU` / `Workspaces`), 1-click activation/deactivation (`registerPack` / `removePack`), and targeted contextual help `ⓘ` (`sectionId="packs-overview"`).
- **Associated Commits** : `71ec5ae`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Architectural/UX Dialogue (Sally & Winston)

The user rightly pointed out the inconsistency of the **`Business Packs`** tab in `/settings` (`apps/web/src/routes/settings.tsx:L1147-L1230`), which presented 3 free-text input fields (`[Pack ID (e.g., orcia-pack-sdlc)...]`, `[1.0.0]`, `[GLOBAL]`) followed by a `[+ Activate Pack]` button:
> *"On this screen, why are there free-text input fields? Aren't the packs known in the ORCIA backend? I'm not sure there's a mechanism to hot-load new packs or new versions? How can we simplify this? Sally and Winston?"*

#### 🏗️ Architectural Diagnosis by Winston (`bmad-agent-architect`)
1. **Business Packs are known and installed on the Backend (`AD-20`)** :
   - In ORCIA's modular architecture (`AD-20`), a Business Pack is a versioned Python package declared in the workspace (`packages/orcia-pack-sdlc` for Software Engineering & Product Lifecycle, `packages/orcia-pack-builder` for the Business Pack Design & Governance Studio) or a Pack generated and persisted via `PackBuilderSystemService` (`catalog_items` `item_type = 'BUSINESS_PACK'`).
   - There is **no** arbitrary dynamic download mechanism that fetches unknown executable code from a typed free-text string or an invented SemVer version.
   - Asking the administrator to manually type `orcia-pack-sdlc`, `1.0.0`, and `GLOBAL` violates the backend single-source-of-truth principle and invites input errors (slug typos, nonexistent versions, hardcoded English `GLOBAL` scope).
2. **Backend Solution & OpenAPI 3.1 Contract** :
   - Expose the `GET /api/v1/pack-builder/installed-packs` endpoint (`InstalledBusinessPackListResponse` / `InstalledBusinessPackItemResponse` in `apps/api/src/orcia_api/schemas/pack_builder.py` and `apps/api/src/orcia_api/routers/pack_builder.py`) which queries `PackBuilderSystemService.list_installed_business_packs()`.
   - This method deterministically consolidates:
     1. The pre-installed **`orcia-pack-sdlc`** business pack (*Software Engineering & Product Lifecycle*, Git/Jira/Confluence/Nexus connectors, specification and cross-review processes);
     2. The pre-installed **`orcia-pack-builder`** system business pack (*Business Pack Creation & Governance Studio*, 4 specialized agents and 5 governed processes);
     3. Any additional Business Pack created via the Pack Studio (`self._created_packs` and `BUSINESS_PACK` entries in PostgreSQL 18).
   - Expose `listInstalledBusinessPacks()` in `@orcia/api-client` (`packages/api-client/src/domains/bootstrapAndOntology.ts`) and regenerate OpenAPI 3.1 schemas (`scripts/export_openapi.py`, `0-diff`).

#### 🎨 UX Diagnosis & Simplification by Sally (`bmad-agent-ux-designer`)
1. **Radical elimination of manual typing (Hick's Law & Zero Jargon)** :
   - **Removal of the 3 free-text fields** (`Pack ID`, `1.0.0`, `GLOBAL`). The administrator never has to guess a technical identifier, SemVer number, or internal keyword `GLOBAL` again.
   - Direct presentation of the **Installed Business Packs Catalog** as clear cards readable in under 2 seconds:
     - **Explicit localized business title** (e.g., *"Software Engineering & Product Lifecycle"*, *"Business Pack Creation Studio"*), read-only **installed version badge** (`v1.0.0`), business domain, and summary of pack contents (`X processes · Y specialized agents`).
     - **Activation Scope dropdown** offering *"Entire Platform"* (internal `GLOBAL` value never shown in raw form) as well as the `Divisions (BU)` and `Workspaces` actually created in the organization (`orgUnits` & `workspaces`).
     - **1-click action** : *"Activate this Pack"* button (or *"Deactivate"* when already active on the chosen scope, via the new `removePack(packKey, scopePath)` action added to `platformSetupStore.tsx`).
     - **Guided quick selector** at the top of the section (retaining the `data-testid` attributes `pack-key-input`, `pack-scope-input`, `save-pack-btn` for 100% frictionless backward compatibility with existing tests) also allowing 1-click activation of any installed pack on the selected scope.
     - **Contextual help icon `ⓘ` (`<ContextualInfoTriggerButton sectionId="packs-overview" />`)** that automatically opens the right contextual help column to the enriched `packs-overview` section.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)** :
  - `gitnexus_impact({target: "SettingsHubView", direction: "upstream"})` : `impactedCount: 3`, `risk: LOW` (`apps/web/src/routes/settings.tsx`, `apps/web/src/router.tsx`, `apps/web/src/main.tsx`).
  - `gitnexus_impact({target: "get_system_pack_builder_manifest_endpoint", direction: "upstream"})` : `impactedCount: 0` (terminal HTTP endpoint in `apps/api/src/orcia_api/routers/pack_builder.py`).
  - `gitnexus_impact({target: "PackBuilderSystemService", direction: "upstream"})` : injected via `get_pack_builder_system_service` in `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` and called by `apps/api/src/orcia_api/routers/pack_builder.py`.
- **File Size Control & Git Conflict Avoidance** :
  - `apps/web/src/routes/settings.tsx` currently stands at `1,450` lines and has parallel work ongoing on the `iam` and `ai-models` tabs.
  - Per Tech Lead policy (`GEMINI.md`), the `packs` tab is extracted into a dedicated component **`apps/web/src/routes/SettingsPacksSection.tsx`** (`< 280` lines), reducing `settings.tsx` size and isolating changes strictly to the `{activeTab === "packs" && (...)}` block.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No new Alembic migration required: dynamically created Business Packs are already persisted in `catalog_items` (`item_type = 'BUSINESS_PACK'`, migrations `0003`/`0023`), and per-scope activation state is persisted in PostgreSQL 18 via `platform_settings` (`GET/PUT /api/v1/bootstrap/platform-setup-state`).

### 2.2 Hexagonal Domain Core (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/orchestration/pack_builder_processes.py` :
  - Added immutable dataclass `InstalledBusinessPackDescriptor` (`pack_key`, `pack_slug`, `version`, `title_fr`, `title_en`, `domain_name`, `description_fr`, `description_en`, `workflows_count`, `agents_count`, `is_system_pack`).
  - Added `PackBuilderSystemService.list_installed_business_packs()` returning backend-known installed packs (`orcia-pack-sdlc`, `orcia-pack-builder`) as well as any pack created via `create_business_pack` (in memory or persisted in `catalog_items` `BUSINESS_PACK`).

### 2.3 Backend API Layer & SDK Client (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/pack_builder.py` :
  - Added `InstalledBusinessPackItemResponse` and `InstalledBusinessPackListResponse`.
- `apps/api/src/orcia_api/routers/pack_builder.py` :
  - Added `GET /api/v1/pack-builder/installed-packs` endpoint (`list_installed_business_packs_endpoint`).
- `packages/api-client/src/domains/bootstrapAndOntology.ts` & `scripts/export_openapi.py` :
  - Added `listInstalledBusinessPacks()` in `createBootstrapAndOntologyDomainClient`.
  - Deterministic regeneration of `packages/api-client/openapi.json` and `packages/api-client/src/generated/*.ts` (`0-diff`).

### 2.4 User Interface & Experience (`apps/web/`)
- `apps/web/src/components/platformSetupStore.tsx` :
  - Added and exposed `removePack(packKey: string, scopePath?: string)` with `PackDeactivated` audit event recording and PostgreSQL 18 synchronization (`persistSnapshot`).
- `apps/web/src/routes/SettingsPacksSection.tsx` (New file `< 280` lines) :
  - Loads the installed Packs catalog from `client.listInstalledBusinessPacks()` with deterministic fallback to the embedded backend packs catalog (`orcia-pack-sdlc`, `orcia-pack-builder`) + already known workflows/packs.
  - Displays header with `ⓘ` contextual help button (`<ContextualInfoTriggerButton sectionId="packs-overview" onOpenHelpSection={openHelpSection} />`).
  - Replaces free-text fields with:
    1. A natural-language **Activation Scope** selector (*"Entire Platform"*, created `Divisions (BU)` and `Workspaces`);
    2. **Installed Business Pack Cards** showing the business title, read-only installed version badge (`v1.0.0`), business description, included process and agent counts, and a 1-click **"Activate this Pack"** / **"Deactivate"** button;
    3. Clear list of currently activated Packs with readable scope and quick-deactivate button.
- `apps/web/src/routes/settings.tsx` :
  - Exclusive replacement of `{activeTab === "packs" && (...)}` with `<SettingsPacksSection ... />`.
- `apps/web/src/components/contextualHelpCatalog.ts` :
  - Enriched the `packs-overview` section (FR/EN) to clarify that Business Packs come pre-installed in the platform (or designed in *My Processes*) and activate in 1 click across the entire platform or a specific Workspace without manual version entry.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/pack_builder_processes.py` | Modification | Added `PackBuilderSystemService.list_created_packs()` exposing Business Packs created via Process 1 (`create-business-pack`). |
| `apps/api/src/orcia_api/schemas/pack_builder.py` | Modification | Added Pydantic v2 schemas `InstalledBusinessPackItemResponse` and `InstalledBusinessPackListResponse`. |
| `apps/api/src/orcia_api/routers/pack_builder.py` | Modification | Exposed `GET /api/v1/pack-builder/installed-packs` returning the real catalog of installed and backend-known Business Packs (`orcia-pack-sdlc`, `orcia-pack-builder`, and created packs). |
| `packages/api-client/src/domains/bootstrapAndOntology.ts` | Modification | Added `listInstalledBusinessPacks()` and `InstalledBusinessPackItemResponse` / `InstalledBusinessPackListResponse` types + OpenAPI 3.1 regeneration (`openapi.json`, `schema.ts`, `0-diff`). |
| `apps/web/src/components/platformSetupStore.tsx` | Modification | Added `removePack(packKey, scopePath)` with `PackDeactivated` audit event, updated deduplication by `(packKey, scopePath)`, and PostgreSQL 18 persistence (`persistSnapshot`). |
| `apps/web/src/routes/SettingsPacksSection.tsx` | Creation (`280` lines) | Dedicated component for the `Business Packs` tab of `/settings`: removed free-text fields (`SemVer`, `GLOBAL`), displayed installed Pack cards, scope selector (`Entire Platform`, `Division`, `Workspace`), 1-click activation/deactivation, and `ⓘ` button (`sectionId="packs-overview"`). |
| `apps/web/src/routes/settings.tsx` | Refactoring | Exclusive replacement of `{activeTab === "packs" && (...)}` with `<SettingsPacksSection ... />` (without touching `iam` or `ai-models` tabs). |
| `apps/web/src/components/contextualHelpCatalog.ts` | Modification | Bilingual (`fr`/`en`) enrichment of the `packs-overview` section explaining 1-click activation/deactivation of platform-provided Packs. |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` & `tests/unit/test_epic_11_story_11_4_pack_builder_processes.py` | Modification | Unit and integration tests covering `GET /api/v1/pack-builder/installed-packs` and the complete UX journey of `SettingsPacksSection`. |

### 3.2 Quantitative Results, Metrics & Quality
- **Coverage & Tests** :
  - `pnpm turbo run lint typecheck test` : `9/9` tasks succeeded (`19/19` `@orcia/web` Vitest suites passed).
  - `pytest tests/unit/test_epic_11_story_11_4_pack_builder_processes.py` : `4/4` tests passed.
  - `pytest tests/contract/test_openapi_contract.py -k test_openapi_client_zero_diff_gate` : `1/1` (`0-diff` OpenAPI 3.1).
- **Static Quality & Architecture** :
  - `ruff check .` & `ruff format --check .` : `All checks passed! (514 files already formatted)`
  - `mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker` : `Success: no issues found in 209 source files`
  - `lint-imports` : `5 contracts kept, 0 broken`
  - `lint_spine.py` : `ok: true, total_findings: 0`

### 3.3 Validation & Test Procedure (5 `AD-17` Layers + 4 Vertical Wiring Guardrails)
- **Layer 1 — Unit Tests (`pytest` & `Vitest`)** : Validated `list_installed_business_packs_endpoint`, absence of free-text SemVer field (`pack-version-input` absent), rendering of installed Pack cards (`orcia-pack-sdlc`, `orcia-pack-builder`), 1-click activation/deactivation, and opening of `ⓘ` contextual help (`packs-overview`).
- **Layer 2 — Vertical Wiring `UI ➔ SDK ➔ API ➔ Core/SQL`** : `SettingsPacksSection` calls `client.listInstalledBusinessPacks()` (`GET /api/v1/pack-builder/installed-packs`) and persists activations/deactivations via `registerPack` / `removePack` (`PUT /api/v1/bootstrap/platform-setup-state`).
- **Layer 3 — OpenAPI 3.1 Contract (`0-diff`)** : Verified by `scripts/export_openapi.py --check` and `test_openapi_client_zero_diff_gate`.
- **Layer 5 — `F5` Survival & `i18n` Parity (`fr`/`en`)** : `100%` parity between `fr.ts` / `en.ts` keys, zero hardcoded hex colors, zero internal jargon in visible labels.
