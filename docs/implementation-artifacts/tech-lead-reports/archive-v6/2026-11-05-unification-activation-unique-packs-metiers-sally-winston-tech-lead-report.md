# 2026-11-05 — Dialogue: Sally (UX/UI) & Winston (Architect): Unifying Business Pack Activation into a Single Method & Hierarchical Scope Deduplication (`SettingsPacksSection.tsx`)

> **File Naming Convention (Mandatory — to be created BEFORE any code modification)** :
> - Adjustment request, fix, or out-of-Story enhancement: `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-{short-description}-tech-lead-report.md`

- **Date** : 2026-11-05
- **Story / Sprint Key** : `2026-11-05-unification-activation-unique-packs-metiers-sally-winston` (`Post-Epic 12` / `Cross-Cutting UX & Architecture Adjustment`)
- **Author / Context** : **Sally (`bmad-agent-ux-designer` 🎨)** & **Winston (`bmad-agent-architect` 🏗️)** — Response to the user's visual diagnosis on the **Business Packs** tab (`/settings`, [`SettingsPacksSection.tsx`](../../../apps/web/src/routes/SettingsPacksSection.tsx)): *"On this screen, why are there 2 pack activation methods? Sally? Winston?"*. Strict application of Core UX Rule #2 (*Hick's Law / Minimalism: 1 intent = 1 unique control*) and hierarchical consistency of activation scopes (`Entire Platform` $\supset$ `Division` $\supset$ `Workspace`).
- **Associated Commits** : `In progress on fix/packs-single-activation-method-ux`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Critical Dialogue: Sally (UX) & Winston (Architect)

#### User Question (Screenshot of the `Business Packs` tab)
> *"On this screen, why are there 2 pack activation methods? Sally? Winston?"*

#### Analysis Dialogue Between Sally (🎨 UX Designer) and Winston (🏗️ System Architect)

- **🎨 Sally (`bmad-agent-ux-designer`)** :
  > *"You've spotted a classic UI stacking mistake! Looking at your screenshot of the **Business Packs** tab, there aren't just two—there are **three overlapping zones** competing for attention (a direct violation of our Core UX Rule #2 — **Hick's Law & Minimalism**):*
  > *1. **Top right**: a Pack selection dropdown (`Business Pack Creation & Governance Studio (v0.1.0)`) next to a blue primary button `Activate on this scope`;*
  > *2. **Middle**: the **2 large cards in the Available Business Packs Catalog**, each displaying its title, description, process/agent count, and **its own action button** (`Activate this Pack` / `Deactivate`);*
  > *3. **Bottom**: a third summary list repeating the pack name, its `v0.1.0` version, a green `Active · Entire Platform` badge, and a second `Deactivate` button.*
  > *Why were there 2 competing activation methods? Because when the old free-text form was replaced with Catalog cards, the header form (`pack-key-input` + `save-pack-btn`) was kept alongside the new cards. As a result, the user hesitates between picking a pack in the top dropdown or clicking directly on the pack card right in front of them!"*

- **🏗️ Winston (`bmad-agent-architect`)** :
  > *"And there is a second, purely architectural and business issue visible at the very bottom of your screenshot: the **Software Engineering & Product Lifecycle** pack appears activated twice — once as `Active · Entire Platform` and a second time as `Active · Division · CoreEng`!*
  > *In ORCIA's hierarchical model (`GLOBAL ➔ BU ➔ TEAM/WORKSPACE`), **Entire Platform (`GLOBAL`) encompasses all Divisions and all Workspaces**. Activating a Pack on Entire Platform while keeping (or allowing) a second redundant activation on `Division · CoreEng` creates duplicate state in `platformSetupStore.tsx` and muddies governance: if the administrator clicks `Deactivate` on the `Division · CoreEng` row, the Pack actually remains active on `CoreEng` because it is active on `Entire Platform`!*
  > *We must therefore act on two complementary fronts:*
  > *1. **Radical UX Unification (Sally)**: permanently remove the Pack dropdown (`pack-key-input`) and the `Activate on this scope` button (`save-pack-btn`) from the header. At the top right, the user only picks the **Target Scope** (`Entire Platform`, `Division · ...`, `Workspace · ...`). Activation or deactivation happens **exclusively on the relevant Pack card**, which directly displays its active scope badges and adapts its button to the selected scope.*
  > *2. **Hierarchical Deduplication Invariant (Winston)**: in `platformSetupStore.tsx` (`registerPack`) and on store hydration, if a Pack is activated on `GLOBAL` (`Entire Platform`), it automatically replaces any redundant partial activation of that same Pack on a sub-scope (`BU` / `Workspace`), and as long as a Pack is active on `Entire Platform`, the cards explicitly indicate that it already covers the entire organization (including the selected Division or Workspace)."*

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)** :
  - `gitnexus_query({search_query: "SettingsPacksSection registerPack removePack", repo: "/home/romain/Documents/Projects/ORCIA"})` : identifies `PlatformSetupProvider.registerPack` (`apps/web/src/components/platformSetupStore.tsx`) and `SettingsHubView` (`apps/web/src/routes/settings.tsx`).
  - `gitnexus_impact({target_uid: "Function:apps/web/src/components/platformSetupStore.tsx:PlatformSetupProvider.registerPack@714:2", direction: "upstream", repo: "/home/romain/Documents/Projects/ORCIA"})` :
    - `impactedCount: 3`, `risk: LOW`, `direct: 1` (`PlatformSetupProvider` $\rightarrow$ `SettingsHubView` $\rightarrow$ `SettingsPacksSection`).
  - Text verification (`grep -rn "pack-key-input\|save-pack-btn"` in `apps/web/src/`) :
    - No test in `apps/web/src/__tests__/i18n-and-shell.test.tsx` uses `pack-key-input` or `save-pack-btn` (the test at line `1007` already uses `activate-pack-btn-orcia-pack-sdlc` and `deactivate-pack-btn-orcia-pack-sdlc`).
- **Factorization Opportunities & Size Control** :
  - [`apps/web/src/routes/SettingsPacksSection.tsx`](../../../apps/web/src/routes/SettingsPacksSection.tsx) drops from `400` lines to ~`330` lines by removing the redundant header form (`selectedPackKey`, `pack-key-input`, `save-pack-btn`) and cleanly integrating per-scope activation state on each card and in the streamlined summary.
  - In [`apps/web/src/components/platformSetupStore.tsx`](../../../apps/web/src/components/platformSetupStore.tsx), added a pure function `deduplicateConfiguredPacks(packs)` applied when reading cache/API and inside `registerPack` to ensure a Pack activated on `GLOBAL` never coexists with redundant sub-scope entries (`CoreEng`, etc.).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No Alembic migration required: the JSONB structure persisted by `sql_platform_setup_store.py` (`packs`) preserves the `{ packKey, version, scopePath, status }` contract.

### 2.2 Hexagonal Domain Core & Setup Store (`apps/web/src/components/platformSetupStore.tsx`)
- Created and exported a pure utility `deduplicateConfiguredPacks(items: readonly ConfiguredPackItem[]): readonly ConfiguredPackItem[]`:
  - If a `packKey` has an entry with `scopePath === "GLOBAL"`, only the `GLOBAL` entry for that `packKey` is retained (all `BU` / `TEAM` / `WORKSPACE` sub-scope entries for that same `packKey` are purged because they are covered by `GLOBAL`).
  - Otherwise, strict deduplication by `(packKey, scopePath)` pair.
- Applied `deduplicateConfiguredPacks`:
  - On initial read (`readCachedPlatformSetupState`) and API rehydration (`getPlatformSetupState`), immediately cleaning up existing inconsistent `Entire Platform` + `Division · CoreEng` states;
  - Inside `registerPack(input)`:
    - If `input.scopePath === "GLOBAL"`, removes all existing entries for `input.packKey` (regardless of sub-scope) and records the `GLOBAL` activation.
    - If `input.scopePath !== "GLOBAL"` and `input.packKey` is **already active on `GLOBAL`**, avoids creating a redundant sub-scope duplicate.

### 2.3 Backend API Layer & Contracts (`apps/api/`, `packages/api-client/`)
- No OpenAPI schema changes (`0-diff` contract preserved).

### 2.4 User Interface & Experience (`apps/web/src/routes/SettingsPacksSection.tsx` & `i18n-and-shell.test.tsx`)
- **Streamlined header of `SettingsPacksSection.tsx`** :
  - On the left: title `Available Business Packs Catalog` + `ⓘ` contextual help button (`packs-overview`).
  - On the right: **only** the `Target scope: [Entire Platform | Division · ... | Workspace · ...]` selector (`data-testid="pack-scope-input"`).
  - **Complete removal** of the Pack dropdown (`data-testid="pack-key-input"`) and `Activate on this scope` button (`data-testid="save-pack-btn"`).
- **Catalog Cards (`installed-pack-card-${item.pack_key}`)** — single point of activation/deactivation:
  - Displays badges of scopes where the Pack is currently active (`Active · Entire Platform`, or the list of active Divisions/Workspaces with direct removal).
  - If the Pack is active on `Entire Platform` (`GLOBAL`) and the user inspects a sub-scope (`Division · CoreEng`), the card clearly states: *"Covered by Entire Platform activation"* and offers the `Deactivate (Entire Platform)` button (`data-testid="deactivate-pack-btn-${item.pack_key}"`) instead of allowing redundant double activation.
  - Otherwise, the card's single button explicitly indicates the target scope:
    - If inactive on the selected scope: **`Activate on: [Scope Name]`** (`data-testid="activate-pack-btn-${item.pack_key}"`);
    - If active on the selected scope: **`Deactivate on this scope`** (`data-testid="deactivate-pack-btn-${item.pack_key}"`).
- **Unit & Integration Tests (`apps/web/src/__tests__/i18n-and-shell.test.tsx`)** :
  - Verified in the `"presents the backend-known Business Packs catalog..."` test:
    1. Complete absence of `pack-key-input` and `save-pack-btn` (`queryByTestId(...) === null`) — proving only one activation method remains;
    2. Activation on `Division · Product Division`, then switching to `Entire Platform` and activating: verified that activating on `Entire Platform` automatically replaces the partial `Division · Product Division` activation (a single active `Entire Platform` entry, zero `Entire Platform` + `Division` duplicates).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `apps/web/src/routes/SettingsPacksSection.tsx` | Modification / UX Streamlining (`391 lines`) | Removed the Pack dropdown (`pack-key-input`) and redundant `Activate on this scope` button (`save-pack-btn`) from the header. Kept only the `Target scope` selector (`pack-scope-input`) at the top and unified activation/deactivation onto each Catalog card (`Activate on: [Scope]` / `Deactivate on this scope`) with active scope badges and explicit coverage notice when active on `Entire Platform`. |
| `apps/web/src/components/platformSetupStore.tsx` | Modification | Added `deduplicateConfiguredPacks(items)` applied on cache/API read and inside `registerPack` so activating a Pack on `GLOBAL` (`Entire Platform`) automatically purges any redundant partial activation on a sub-scope (`BU` / `Workspace`) and prevents `Entire Platform` + `Division` duplicates. |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modification | Updated the `"presents the backend-known Business Packs catalog..."` test to assert absence of `pack-key-input` and `save-pack-btn` as well as automatic deduplication of a `Division · Product Division` activation when switching to `Entire Platform`. |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-05-unification-activation-unique-packs-metiers-sally-winston-tech-lead-report.md` | Creation | Persistent Tech Lead report documenting the Sally & Winston dialogue, GitNexus analysis, and verification summary. |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modification | Indexed the report in the chronological index. |

### 3.2 Quantitative Results, Metrics & Quality
- **TypeScript Tests (`pnpm turbo run lint typecheck test`)** : `9/9 tasks successful` (`@orcia/ui`: `15 files, 55 tests passed`; `@orcia/api-client`: `2 files, 10 tests passed`; `@orcia/web`: `1 file, 20 tests passed`).
- **Static Quality & Architecture** :
  - `ruff check .` & `ruff format --check .` : `All checks passed! 518 files already formatted` (`0 warning`)
  - `pnpm turbo run lint typecheck` : `0 error`
  - `lint_spine.py` : `ok: true, total_findings: 0`

### 3.3 Validation & Test Procedure (5 `AD-17` Layers + UX/UI Guardrails)
- **Layer 1 — Unit & Component Tests (`Vitest`)** : Validated uniqueness of the activation method (`queryByTestId("pack-key-input") === null`, `queryByTestId("save-pack-btn") === null`) and hierarchical deduplication (`Division · Product Division` $\rightarrow$ `Entire Platform`).
- **Layers 2 to 5 — Persistence & Contract** : JSONB `platform_setup_state` (`packs`) contract unchanged (`0-diff` OpenAPI) and automatic cleanup of cached or database states via `deduplicateConfiguredPacks`.
