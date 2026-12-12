# [Story 12.4 — UX Cleanup "Zero Mock Data", First-Boot Admin Account Creation Modal, Graying Out Unconfigured Features, Sidebar Cleanup & NFR Label Purge]

- **Date**: 2026-10-31
- **Story / Sprint Key**: `12-4-epuration-ux-zero-donnee-fictive-modale-admin-jour-0-grisage-et-purge-nfr` (`Epic 12`)
- **Author / Context**: Sally (UX Designer) & Amelia (Senior Dev) — Strict enforcement of the 11 fundamental UX/UI rules (`EXPERIENCE.md`, `DESIGN.md`) following visual review of the SPA portal (`apps/web`).
- **Associated Commits**: `Story 12.4`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
During inspection of the SPA portal (`apps/web`), 7 deviations from the **"Start from an empty interface"** credo and the **6 Fundamental UX Rules** (User-centered, Hick's Law / Minimalism) were identified:
1. **Missing first-boot Admin account creation modal**: The application started directly on the Cockpit with a pre-logged-in mock profile (`Administrateur / Tech Lead · [SECURITY_COMPLIANCE]`, `operateur@orcia.io`) and a mini-form `karim@orcia.io` buried inside the page.
2. **Pre-loaded mock data**: The `Mon Assistant` (`/assistant`), `Mes Espaces` (`/workspaces`), `Mes Agents` (`/agents`), and `Mes Processus` (`/processes`) screens embedded demo constants (`PAY-142 · Exemption 3DS Frictionless TRA`, `SEPA`, `PSD2`, `ADR-019`, `check_tra_threshold.star`, `payments-agent/v1`).
3. **Unconfigured features left enabled**: Navigation entries and actions requiring an AI model or a Workspace were clickable on empty state instead of being grayed out (`disabled`).
4. **Duplicate language selector in `TopHeaderBar`**: A `🌐 Langue (FR)` (`shell-locale-toggle`) button appeared in the top bar even though the language toggle is already built into the user menu on the right.
5. **NFR texts and architectural jargon exposed in the UI**: The `fr.ts`, `en.ts`, and `epic5..11_labels.ts` dictionaries displayed NFR metrics (`< 500ms`, `0 ms`, `< 30 ms`, `< 50 ms`, `< 2 ms`, `< 5 s`, `< 100 ms`, `< 1,2 s`), pixel sizes (`340px`, `420px`, `280px`, `720px × max 600px`), and internal codes (`Couche 5`, `Mode A — 3 onglets`, `AD-*`, `UX-DR*`, `LOCK TABLE users`, `POST /api/v1/auth/logout → /login`).
6. **Cluttered left Sidebar footer**: The bottom of the left sidebar displayed 3 legacy buttons (`sidebarModuleShortcuts`) as well as an out-of-context `Pack Métier actif (orcia-pack-sdlc@1.0.0)` selector.
7. **`Casquette métier` terminology and Administrator title**: The platform administrator is not a "Tech Lead", and the selector in the user menu must use the term **`Rôle`** (`Role` in English) with human-readable labels.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_impact` on `repo: "ORCIA"`)**:
  - `FourZoneDirectionCShell` (`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`): `risk: CRITICAL` (used by `ShellContainer.tsx` and `epic9-shell-and-cockpit.test.tsx`).
  - `UserAccountDropdownAndSettingsModal` (`packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx`): `risk: CRITICAL` (`621` lines $\rightarrow$ exceeds the Tech Lead policy threshold of `300–400` lines).
  - `ShellContainer` (`apps/web/src/components/ShellContainer.tsx`): entry point of the root layout `__root.tsx`.
- **Refactoring & Emerging Technical Debt Resolution Opportunities**:
  - **Splitting `UserAccountDropdownAndSettingsModal.tsx` (`621` lines)**: extracted the 4 modal tab panels into `packages/ui/src/primitives/UserSettingsModalTabs.tsx` to keep each file under `320` lines.
  - **Optional `mechanism` in `DnaStarlarkCompilerAndGlossaryLifecycleView`**: support `mechanism?: UiCompiledStarlarkMechanism | null` to render a clean empty state when `0` Starlark rules are configured.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- N/A (purely Frontend SPA `@orcia/ui` + `apps/web` and UX specification `EXPERIENCE.md` changes).

### 2.2 Hexagonal Core & Workers
- N/A.

### 2.3 Backend API, Security & Contracts Layer
- N/A (`0-diff` OpenAPI preserved).

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
1. **`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`**:
   - Added `disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>` to gray out (`disabled`, `aria-disabled="true"`, reduced opacity, `🔒` icon, and explanatory `title` tooltip) menu entries that are inaccessible due to missing configuration.
   - Hidden the `Pack Métier actif` selector at the bottom of the Sidebar by default (rendered only when `showPackSelector={true}` is explicitly passed).
2. **`packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` & `UserSettingsModalTabs.tsx`**:
   - Modular split (`< 320` lines per file).
   - Replaced `Casquette métier` with **`Rôle`** (`Role` in English) with readable options (`Administrateur de la plateforme`, `Product Manager / Métier`, `Architecte`, `Tech Lead / Développeur`, `Sécurité & Conformité`) and displayed the human-readable label in the Header button.
   - Removed the technical text `POST /api/v1/auth/logout → /login` and NFR mentions (`< 5 s`, `< 10 ms Redis`).
3. **`packages/ui/src/primitives/DnaStarlarkCompilerAndGlossaryLifecycleView.tsx` & `AssistantFoldersAndCollaborativeThreadView.tsx`**:
   - Support for empty state (`mechanism={null}`, `folders={[]}`) with zero mock data.
4. **`apps/web/src/components/platformSetupStore.tsx` & `ShellContainer.tsx`**:
   - Added `platformAdmin` state and the **First-Boot Modal (`first-boot-admin-setup-modal`)** to create the **`Administrateur de la plateforme`** account on first launch.
   - Removed the `shell-locale-toggle` language button from `TopHeaderBar`, removed `sidebarModuleShortcuts`, and removed the Pack selector from the Sidebar.
   - Dynamic computation of `disabledMenuKeys` based on configuration state (`llmTiers`, `workspaces`).
5. **`apps/web/src/features/{inbox,workspaces,catalog,gates,cockpit}/index.tsx` & `apps/web/src/i18n/locales/*.ts`**:
   - Purged 100% of mock data (`PAY-142`, `SEPA`, `PSD2`, `ADR-019`, `check_tra_threshold.star`, `payments-agent/v1`).
   - Purged all NFR texts (`< 500ms`, `0 ms`, `< 30 ms`, `< 50 ms`, `< 2 ms`, `< 5 s`, `< 100 ms`, `< 1,2 s`, `340px`, `420px`, `280px`, `720px`, `Couche 5`, `Mode A`, `AD-*`, `UX-DR*`, `LOCK TABLE users`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created / Modified Files
| File | Type | Technical Description |
| :--- | :--- | :--- |
| `docs/planning-artifacts/epics.md` | Modified | Added **Story 12.4** in Epic 12 (7 acceptance criteria covering the 7 UX review findings). |
| `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` | Modified | Documented UX invariants: first-boot Admin account creation modal, zero mock data, graying out unconfigured features, removal of the Sidebar Pack selector, renaming to `Rôle`, and prohibition of exposing NFR metrics in the UI. |
| `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` | Modified | Support for `disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>` (`disabled`, `aria-disabled="true"`, opacity `0.45`, `🔒` icon, and `title` tooltip) and conditional hiding of the Pack selector (`Boolean(onSelectPack) && availablePacks.length > 0`). |
| `packages/ui/src/primitives/UserSettingsModalTabs.tsx` | Created (`269` l.) | Extracted the 4 tabs of the `Mes paramètres` modal (`Profil & Apparence`, `Préférences de notifications`, `Sécurité & Clés API`, `Préférences Assistant IA`) and the `ROLE_DISPLAY_LABELS_FR` table to comply with the file size limit (`< 400` lines). |
| `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` | Modified (`372` l.) | Modular split (`621` $\rightarrow$ `372` lines), replaced `Casquette métier` with **`Rôle`** (`Role` in English) with readable options (`Administrateur de la plateforme`, `Product Manager / Métier`, `Architecte`, `Tech Lead / Développeur`, `Sécurité & Conformité`), removed `POST /api/v1/auth/logout → /login`, and purged NFR mentions. |
| `packages/ui/src/primitives/DnaStarlarkCompilerAndGlossaryLifecycleView.tsx` | Modified | Made `mechanism?: UiCompiledStarlarkMechanism | null` optional with `dna-starlark-empty-state` empty state when `0` Starlark rules are compiled. |
| `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` | Modified | Replaced mock initial values (`"karim@orcia.io"`, `"Karim Admin"`) with empty fields (`""`). |
| `packages/ui/src/__tests__/epic9-shell-and-cockpit.test.tsx` | Modified | Adapted assertions to the `Rôle` terminology and labels purged of NFR jargon. |
| `apps/web/src/components/platformSetupStore.tsx` | Modified | Added `PlatformAdminAccount`, first-boot `platformAdmin: null` state, and `createPlatformAdmin` action. |
| `apps/web/src/components/ShellContainer.tsx` | Modified | Added first-boot modal (`data-testid="first-boot-admin-setup-modal"`), removed `shell-locale-toggle` button from `TopHeaderBar`, removed `sidebarModuleShortcuts` and bottom Sidebar Pack selector, and added dynamic computation of `disabledMenuKeys`. |
| `apps/web/src/components/shellPresets.ts` | Modified | Purged `DEFAULT_SEARCH_HITS` (`[]`), mock profile `operateur@orcia.io` (`Administrateur de la plateforme`), and `PAY-142` / `UX-DR*` / NFR references in contextual help. |
| `apps/web/src/features/{inbox,workspaces,catalog,gates,ontology}/index.tsx` | Modified | Complete purge of mock constants (`PAY-142`, `SEPA`, `PSD2`, `ADR-019`, `check_tra_threshold.star`, `payments-agent/v1`), graying out of actions until prerequisites are configured, and clean empty states. |
| `apps/web/src/i18n/locales/{fr,en,epic5_labels,epic9_labels,epic10_labels,epic11_labels}.ts` | Modified | Complete purge of NFR metrics (`< 500ms`, `0 ms`, `< 30 ms`, `Pause 450 ms`, `< 50 ms`, `< 2 ms`, `< 5 s`, `< 100 ms`, `< 1,2 s`, `< 10 ms`, `< 1 s`, `< 15 s`), pixel dimensions (`340px`, `420px`, `280px`, `720px`), and internal codes (`Couche 4/5`, `Mode A`, `AD-*`, `UX-DR*`, `LOCK TABLE users`), with 100% recursive `fr`/`en` parity. |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modified | Added tests covering the first-boot Admin modal, dynamic graying out of menu entries, absence of the language button in `TopHeaderBar`, absence of the Pack selector in the Sidebar, `Rôle` selector, and zero mock data / zero NFR non-regression. |

### 3.2 Validation & Quality Metrics
- **Tests & TypeScript Quality (`pnpm turbo run lint typecheck test`)**: **9/9 tasks passed**
  - `@orcia/ui`: `43/43` tests passed (`5` test files).
  - `@orcia/api-client`: `7/7` tests passed.
  - `@orcia/web`: `13/13` tests passed (including 100% recursive `fr`/`en` check and full Day 0 $\rightarrow$ Admin Modal $\rightarrow$ Progressive Unlock journey).
- **Architecture Spine Compliance (`lint_spine.py`)**: `PASSED (0 findings)`.
- **GitNexus Graph Analysis (`npx gitnexus analyze` + `detect_changes`)**: `changed_files: 22`, `changed_count: 116`, `affected_count: 12`, index up to date (`15,016` nodes, `24,851` edges).
