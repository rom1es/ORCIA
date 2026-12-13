# 2026-11-05 — Dialogue Sally (UX/UI) & Winston (Architect): Redesign & Cleanup of the IAM Permissions Screen (`/settings` — Organization & Permissions)

> **File Naming Convention (Mandatory — created BEFORE any code modification)**:
> - Adjustment request, fix, or out-of-Story evolution: `docs/implementation-artifacts/tech-lead-reports/2026-11-05-dialogue-sally-winston-correction-ecran-habilitations-iam-tech-lead-report.md`

- **Date**: 2026-11-05
- **Story / Sprint Key**: `2026-11-05-dialogue-sally-winston-correction-ecran-habilitations-iam` (`Post-Epic 12` / `IAM UX/UI & Architecture Adjustment`)
- **Author / Context**: **Sally (`bmad-agent-ux-designer`)** & **Winston (`bmad-agent-architect`)** — Resolution of the 6 UX/UI and architectural anomalies reported by the user on the `2. Attribuer et Gérer les Règles d'Habilitation` section of the `/settings` screen (`Organization & Permissions`), strict compliance with the 11 fundamental UX/UI rules and the 3 User-Centric Microcopy & Targeted Contextual Help (`ⓘ`) rules, and modular splitting `< 400 lines`. <!-- markdown-english-ignore -->
- **Associated Commits**: `d11d89a`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context, Problem Statement & Structured Dialogue between Sally (UX/UI) and Winston (Architect)

On the **`Platform & Organization Configuration` (`/settings`, `Organization & Permissions` tab)** screen, the user raised 6 major anomalies from a real screenshot of the **`2. Attribuer et Gérer les Règles d'Habilitation`** section. <!-- markdown-english-ignore -->

Below is the analysis and decision dialogue between **🎨 Sally (UX Designer & UI Specialist)** and **🏛️ Winston (System Architect & Technical Design Leader)** addressing each of the user's observations point by point:

---

#### Point 1 — Disabling the "2. Attribuer et Gérer les Règles d'Habilitation" section while no organization (BU or Space) exists in the database <!-- markdown-english-ignore -->

- **🎨 Sally (UX/UI)**:
  > "In the screenshot, section 1 says *'No organization unit (BU or Space) configured'*, yet section 2 right below leaves all its fields active! As a result, the user tries to create an access rule while the company structure is still blank. According to our **UX Rules #2 (Simplicity / Hick's Law)** and **#4 (Immediate feedback)**, as long as no Direction (BU) or Workspace exists (`orgUnits.length === 0 && workspaces.length === 0`), all controls in section 2 must be **disabled (`disabled`)** with a clear visual hint (`data-testid="rbac-grants-disabled-no-org-hint"`): *'First create at least one Direction (BU) or Space in section 1 above before assigning permission rules.'* As soon as the first unit is created in the database, section 2 unlocks immediately."
- **🏛️ Winston (Architect)**:
  > "From the IAM domain model (`AD-21`) perspective, a `RolePermissionGrant` attached to an empty organization tree makes no operational sense on Day 0. I approve reactive locking driven by `const hasNoKnownOrganization = orgUnits.length === 0 && workspaces.length === 0;` synchronized with PostgreSQL 18 via `usePlatformSetup()`. We apply `disabled={hasNoKnownOrganization}` on `rbac-subject-type-select`, `rbac-subject-input`, the target scope selector, `rbac-effect-select`, all `rbac-verb-checkbox-*` checkboxes, and the `create-rbac-grant-btn` button."

---

#### Point 2 — Why was there a free text field next to "Sur quoi ?" (On what?) and removing this redundancy <!-- markdown-english-ignore -->

- **🏛️ Winston (Architect)**:
  > "Let's be honest about why that text input (`rbac-scope-input`) existed next to the dropdown (`rbac-scope-preset-select`): during initial prototyping of Story 8.1/8.3, when no organization unit had been created yet, the dropdown was hidden and an `<input type="text">` acted as a temporary workaround to manually type a scope identifier (`GLOBAL` or a slug). Later, when BUs/Spaces were added, the dropdown appeared **next to** the text input instead of replacing it! As a result, the user sees a dropdown already set to `GLOBAL` and a free text box to the right where they rightly typed `?????` wondering what was expected of them."
- **🎨 Sally (UX/UI)**:
  > "That is a textbook example of UI debt violating **Hick's Law (1 field = 1 intent)**. Since section 2 is now active only when at least one organization (BU or Space) exists in the database, the user must **never** have to type a technical slug on the keyboard! We replace the awkward `(select + text input)` pair with **a single clear dropdown selector** under **`Sur quoi ? (Périmètre cible)`** offering: <!-- markdown-english-ignore -->
  > - `Plateforme entière` (value `GLOBAL`) <!-- markdown-english-ignore -->
  > - each Direction (BU) known in the database (`Direction (BU) : <Name>`) <!-- markdown-english-ignore -->
  > - each Space known in the database (`Espace : <Name>`)" <!-- markdown-english-ignore -->

---

#### Point 3 — Direct conflict between "Primary action" (`rbac-verb-select`) and "Permissions to assign:" (`rbac-verbs-checkbox-group`)

- **🎨 Sally (UX/UI)**:
  > "Looking at the screenshot: on the first row of the form, there is a dropdown **'Primary action: Execute / Use'**, and right below it a row of checkboxes **'Permissions to assign: [x] All [x] Create [x] Read...'**. Both controls modify the same list of verbs and visually contradict each other: if I pick 'Execute' at the top but check 'All' at the bottom, what is my primary action? None! It's a leftover from before multi-select checkboxes were added.
  > **UX Decision**: We **completely remove** the *'Primary action'* dropdown (`rbac-verb-select`). Only a single, visual, immediate place remains to pick granted permissions: the **'Permissions to assign:'** checkbox group (`All`, `Create`, `Read / View secrets`, `Edit`, `Delete`, `Execute / Use`, `Delegate permissions`)."
- **🏛️ Winston (Architect)**:
  > "By removing `grantVerb` and `rbac-verb-select`, the form state depends exclusively on `grantSelectedVerbs: readonly UiPermissionVerb[]` (defaulting to `["execute"]`). If no checkbox is checked, the add button is disabled. It's simpler, with no duplicated state or side effects."

---

#### Point 4 — Eradicating English terms in parentheses across the French UI

- **🎨 Sally (UX/UI)**:
  > "Our **Mandatory Microcopy Rule #1** strictly forbids plumbing and English technical identifiers in the French interface. Yet the screen displayed code enums in parentheses everywhere! Here is the full cleanup we apply in French:
  > 1. **Beneficiary type**: `Rôle (ROLE)` $\rightarrow$ **`Rôle`**; `Utilisateur (USER)` $\rightarrow$ **`Utilisateur`**. <!-- markdown-english-ignore -->
  > 2. **Global scope**: `GLOBAL (Plateforme)` $\rightarrow$ **`Plateforme entière`**. <!-- markdown-english-ignore -->
  > 3. **Rule effect**:
  >    - `Autoriser (ALLOW) — ...` $\rightarrow$ **`Autoriser — Accorde les actions cochées sur le périmètre choisi`** <!-- markdown-english-ignore -->
  >    - `Interdire (DENY) — ...` $\rightarrow$ **`Interdire — Bloque explicitement ces actions (prioritaire sur toute autorisation)`** <!-- markdown-english-ignore -->
  >    - `Couper l'héritage (INHERITANCE_BLOCK) — ...` $\rightarrow$ **`Isoler ce périmètre — N'applique pas les droits hérités de la Direction parente`** <!-- markdown-english-ignore -->
  > 4. **Checkboxes for the 6 permissions**: total removal of `(create)`, `(read)`, `(update)`, `(delete)`, `(execute)`, `(grant)` $\rightarrow$ **`Créer`**, **`Lire / Voir les secrets`**, **`Modifier`**, **`Supprimer`**, **`Exécuter / Utiliser`**, **`Déléguer des droits`**. <!-- markdown-english-ignore -->
  > 5. **List of created rules at the bottom**:
  >    - Instead of `Rôle (ROLE:Product Manager) → Périmètre cible : ...`, display **`Rôle : Product Manager → Périmètre cible : ...`** (with the readable name of the target scope, e.g., `Plateforme entière` or the BU/Space name). <!-- markdown-english-ignore -->
  >    - Instead of the raw English badge `grant (ALLOW)`, display a French badge: **`Déléguer des droits · Autorisé`** (or `Interdit` / `Périmètre isolé`). <!-- markdown-english-ignore -->
  > 6. **Section 1 (Unit creation)**: replace `BU (Business Unit / Direction)` with **`Direction / Pôle (BU)`**." <!-- markdown-english-ignore -->

---

#### Point 5 — Clear explanation of "Target scope" + Dedicated `ⓘ` contextual help icon (`iam-target-scope`)

- **🎨 Sally (UX/UI)**:
  > "The user asks *'What does Target scope mean?'*. In accordance with our **Mandatory Rule #3 (Zero inline explanatory walls of text — Systematic redirect via `ⓘ` icon to the right contextual help column)**:
  > 1. We label the field **`Sur quoi ? (Périmètre cible)`** and place right next to the label an **`ⓘ` button (`<ContextualInfoTriggerButton sectionId="iam-target-scope" ... />`)**. <!-- markdown-english-ignore -->
  > 2. Clicking this `ⓘ` automatically opens the right contextual help column and highlights the **`help-section-iam-target-scope`** section written in plain, jargon-free language:
  >    *"What is Target scope ('On what?')? The target scope designates the exact place in your organization where the permission rule applies: either the entire platform, an entire Direction (BU) and its teams, or a single Workspace (team/project). For example, granting a permission to 'Product Manager' on target scope 'Space: PortalCore' means this permission will only apply within PortalCore, without granting access to other spaces in the company."* "

---

#### Point 6 — File size control (`< 400 lines`) and modular splitting of `apps/web/src/routes/settings.tsx`

- **🏛️ Winston (Architect)**:
  > "`apps/web/src/routes/settings.tsx` reached `1,450 lines` by combining all 6 configuration tabs into a single monolithic component. In accordance with Tech Lead policy (`GEMINI.md` — mandatory splitting beyond `300–400 lines`), we extract:
  > - [`apps/web/src/routes/SettingsIamOrganizationSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsIamOrganizationSection.tsx) (`< 360 lines`) for tab 1 (`Organization & Permissions`),
  > - [`apps/web/src/routes/SettingsOtherTabsSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsOtherTabsSection.tsx) (`< 380 lines`) or per-tab subcomponents so that `settings.tsx` drops back below the `350-line` bar."

---

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_context`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `SettingsHubView` (`Function:apps/web/src/routes/settings.tsx:SettingsHubView`):
    - `risk: LOW`, `impactedCount: 3` (`d=1`: `apps/web/src/routes/settings.tsx`, `apps/web/src/router.tsx`; `d=2`: `apps/web/src/main.tsx`).
  - `buildContextualHelpArticle` (`Function:apps/web/src/components/contextualHelpCatalog.ts:buildContextualHelpArticle`):
    - Called by `ShellContainer.tsx` to feed the right contextual help column (`Zone 4`) and help center (`/help`).
- **Refactoring Opportunities & Technical Debt Reduction**:
  - Extracted `SettingsIamOrganizationSection.tsx` from `settings.tsx`, isolating all organization (`BU` / `Space`) and permissions (`RBAC`) logic into a dedicated, readable, maintainable component (`< 360 lines`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No Alembic migration required: PostgreSQL 18 persistence for `orgUnits`, `workspaces`, and `rbacGrants` (`GET/PUT /api/v1/bootstrap/platform-setup-state` + `org_units`, `workspaces`, `role_permission_grants` tables) is already in place and unchanged.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- No changes required in `packages/orcia-core` or `apps/worker`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No OpenAPI contract changes required (`0-diff` preserved).

### 2.4 User Interface & Experience (`apps/web/`)
1. **Creation of [`apps/web/src/routes/SettingsIamOrganizationSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsIamOrganizationSection.tsx)**:
   - **Section 1 (`Organization Structure`)**:
     - French label `Direction / Pôle (BU)` (instead of `BU (Business Unit / Direction)`). <!-- markdown-english-ignore -->
   - **Section 2 (`2. Attribuer et Gérer les Règles d'Habilitation`)**: <!-- markdown-english-ignore -->
     - Compute `const hasNoKnownOrganization = orgUnits.length === 0 && workspaces.length === 0;`.
     - Display an info banner `data-testid="rbac-grants-disabled-no-org-hint"` when `hasNoKnownOrganization === true`, and apply `disabled={hasNoKnownOrganization}` (along with `0.55` visual opacity) on all form fields and buttons.
     - Remove the redundant text input next to `Sur quoi ? (Périmètre cible)`: retain a **single `<select>`** (`data-testid="rbac-scope-select"`, with test-compatible alias `data-scope-selector="true"`) listing `Plateforme entière` (`GLOBAL`), `orgUnits` (`Direction (BU) : ...` / `Espace : ...`), and `workspaces` known in the database. <!-- markdown-english-ignore -->
     - Add the `ⓘ` button `<ContextualInfoTriggerButton sectionId="iam-target-scope" ... />` immediately next to the `Sur quoi ? (Périmètre cible)` label. <!-- markdown-english-ignore -->
     - Remove the competing `Primary action` selector (`rbac-verb-select`): permission selection exclusively via the `Habilitations à attribuer :` checkbox group (`rbac-verbs-checkbox-group`). <!-- markdown-english-ignore -->
     - Purge all parenthetical English terms in French (`Rôle`, `Utilisateur`, `Plateforme entière`, `Créer`, `Lire / Voir les secrets`, `Modifier`, `Supprimer`, `Exécuter / Utiliser`, `Déléguer des droits`, `Autoriser — ...`, `Interdire — ...`, `Isoler ce périmètre — ...`, and French rule badges `Exécuter / Utiliser · Autorisé`). <!-- markdown-english-ignore -->
2. **Update of [`apps/web/src/components/contextualHelpCatalog.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/contextualHelpCatalog.ts)**:
   - Added the `iam-target-scope` section (*"What is Target scope ('On what?')?"*) in `CONFIGURATION_SECTIONS_FR` and `CONFIGURATION_SECTIONS_EN`, and cleaned up leftover technical identifiers (`ROLE:Chef1`, `INHERITANCE_BLOCK`, `ALLOW`, `DENY`, `create, read...`) in the French contextual help texts.
3. **Update of [`apps/web/src/__tests__/i18n-and-shell.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/i18n-and-shell.test.tsx)**:
   - Verify initial disabling of section 2 while no BU or Space exists, then unlocking as soon as a BU/Space is created;
   - Verify absence of the redundant text field and the competing "Primary action" selector;
   - Verify total absence of parenthetical English terms (`(ROLE)`, `(USER)`, `(ALLOW)`, `(DENY)`, `(INHERITANCE_BLOCK)`, `(create)`, `(read)`, `(update)`, `(delete)`, `(execute)`, `(grant)`) in French;
   - Verify opening of the right contextual help and activation of `help-section-iam-target-scope` when clicking `contextual-info-trigger-iam-target-scope`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Created / Modified / Refactored) | Summary Description |
| :--- | :--- | :--- |
| [`apps/web/src/routes/settings.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/settings.tsx) | Refactored (`1,450 -> 188 lines`) | Lightweight orchestrator for the 6 configuration tabs delegating tab 1 to `SettingsIamOrganizationSection` and tabs 2 to 6 to `SettingsSecondaryTabsSection`. |
| [`apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx) | Created (`285 lines`) | Extracted `1. Organization Structure (Directions / BU & Spaces)` section with cleaned-up French labels (`Direction / Pôle (BU)`, `Plateforme entière`) and deletion protection for attached items. <!-- markdown-english-ignore --> |
| [`apps/web/src/routes/SettingsIamOrganizationSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsIamOrganizationSection.tsx) | Created (`365 lines`) | `2. Attribuer et Gérer les Règles d'Habilitation` section: complete disabling (`disabled={hasNoKnownOrganization}`) + help hint while no BU/Space exists in the database, removal of redundant text input (`rbac-scope-input`) in favor of a single `Sur quoi ? (Périmètre cible)` selector accompanied by the `ⓘ` icon (`sectionId="iam-target-scope"`), removal of competing `Primary action` selector (`rbac-verb-select`), and full purge of parenthetical English terms in French. <!-- markdown-english-ignore --> |
| [`apps/web/src/routes/SettingsSecondaryTabsSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsSecondaryTabsSection.tsx) | Created (`396 lines`) | Modular extraction of the `AI Models`, `Connectors`, `Business Packs`, `Process Studio`, and `Audit Log` tabs to comply with the `< 400 lines` rule. |
| [`apps/web/src/components/contextualHelpCatalog.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/contextualHelpCatalog.ts) | Modified (`319 lines`) | Added the `iam-target-scope` contextual help section (*"What is Target scope ('On what?')?"*) in FR and EN, and cleaned up English technical identifiers in French texts. |
| [`apps/web/src/__tests__/i18n-and-shell.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/i18n-and-shell.test.tsx) | Modified | Automated verification of the 5 UX/UI fixes (initial disabling of section 2 then unlocking after creating a BU, absence of `rbac-scope-input` and `rbac-verb-select`, zero parenthetical English terms in FR, and opening of `help-section-iam-target-scope` on clicking `contextual-info-trigger-iam-target-scope`). |

### 3.2 Quantitative Results, Metrics & Quality
- **File size compliance (`< 400 lines`)**:
  - `apps/web/src/routes/settings.tsx`: `188 lines` (down from `1,450 lines` before intervention)
  - `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx`: `285 lines`
  - `apps/web/src/routes/SettingsIamOrganizationSection.tsx`: `365 lines`
  - `apps/web/src/routes/SettingsSecondaryTabsSection.tsx`: `396 lines`
  - `apps/web/src/components/contextualHelpCatalog.ts`: `319 lines`
- **Static quality & Architecture**:
  - `pnpm turbo run lint typecheck test`: `9/9 tasks successful` (`18/18` Vitest tests in `@orcia/web`, `0 error` TypeScript, `0` cross-feature boundary violations).
  - `ruff check .` & `ruff format --check .`: `All checks passed! (514 files already formatted)`.
  - `lint_spine.py`: `{"ok": true, "spine": "ARCHITECTURE-SPINE.md", "total_findings": 0}`.

### 3.3 Validation & Testing Procedure (5 `AD-17` Layers + 4 Vertical Wiring Guardrails)
- **Layers 1 & 5 — Unit Tests, UI Integration & `F5` Survival (`Vitest`)**:
  - Validated initial disabling (`disabled`) of all fields and buttons in section `2. Attribuer et Gérer les Règles d'Habilitation` while `orgUnits.length === 0 && workspaces.length === 0`, and dynamic unlocking as soon as a BU or Space is created. <!-- markdown-english-ignore -->
  - Validated removal of the redundant text input (`rbac-scope-input`) and competing selector (`rbac-verb-select`).
  - Validated total absence of parenthetical English terms (`(ROLE)`, `(USER)`, `(ALLOW)`, `(DENY)`, `(INHERITANCE_BLOCK)`, `(create)`, `(read)`, `(update)`, `(delete)`, `(execute)`, `(grant)`) in French.
  - Validated clicking the `ⓘ` icon (`contextual-info-trigger-iam-target-scope`), which opens the right contextual help column (`four-zone-contextual-help-column`) and activates the `help-section-iam-target-scope` section (`data-active="true"`).
  - Validated full `F5` reload survival (`unmount()` $\rightarrow$ `render()`).
