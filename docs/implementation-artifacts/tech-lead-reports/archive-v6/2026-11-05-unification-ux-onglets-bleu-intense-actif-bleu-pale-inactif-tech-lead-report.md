# Tech Lead Report — UX/UI Tab Unification (`@orcia/ui` & `apps/web`): Deep Blue on Focus / Selection (`aria-selected="true"`) & Pale Blue When Inactive (`aria-selected="false"`), ADR `AD-22` & `ACTION_ITEM UX-DS-RADIX-01`

- **Identifier** : `2026-11-05-unification-ux-onglets-bleu-intense-actif-bleu-pale-inactif-tech-lead-report`
- **Date** : `2026-11-05`
- **Author** : Tech Lead / Senior Dev (Antigravity), Sally (UX/UI Designer) & Winston (Architect)
- **Scope** : `packages/ui/src/styles/tokens.css`, `packages/ui/src/primitives/*`, `packages/ui/src/components/AgentsAndSkillsManagerView.tsx`, `apps/web/src/routes/settings.tsx`, `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md`, `docs/implementation-artifacts/sprint-status.yaml`, `infra/scripts/sync_site_catalog.py`, `apps/web/src/__tests__/design-system-look-and-feel-isolation.test.tsx`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Stated Need & UX (Sally) + Architecture (Winston) Validation
1. **Unified color hierarchy across all ORCIA tabs** :
   - **Active or focused tab (`aria-selected="true"`, `:focus-visible`)** : Preserve the **deep blue background** (`--color-tab-active-bg: #2563EB`, border `--color-tab-active-border: #1D4ED8`, white text `--color-tab-active-fg: #FFFFFF`, WCAG AA contrast ratio `5.17:1`).
   - **Inactive / unfocused tabs (`aria-selected="false"`)** : Consistently apply a **pale blue background** (`--color-tab-inactive-bg: #DBEAFE`, hover `--color-tab-inactive-hover-bg: #BFDBFE`, border `--color-tab-inactive-border: #93C5FD`, dark blue text `--color-tab-inactive-fg: #1E3A8A`, WCAG AAA contrast ratio `8.95:1`).
2. **Adoption as `action_item` and formalization as ADR (`AD-22`) of the open-source `Radix UI Primitives` + `shadcn/ui` Design System foundation in `@orcia/ui`** :
   - Add action item `UX-DS-RADIX-01` in `docs/implementation-artifacts/sprint-status.yaml`.
   - Record architecture decision **`AD-22`** in `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md`.

### 1.2 GitNexus Impact Analysis (`repo: /home/romain/Documents/Projects/ORCIA`)
- `SettingsHubView` (`apps/web/src/routes/settings.tsx`) : upstream impact `LOW`.
- `WorkspaceFiveTabsAndExternalRebaseView` (`packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx`) : upstream impact `LOW`.
- `AgentsAndSkillsManagerView` (`packages/ui/src/components/AgentsAndSkillsManagerView.tsx`) : upstream impact `LOW`.
- `OrciaTabBar` (`packages/ui/src/primitives/DesignSystemControls.tsx`) : central primitive of the `@orcia/ui` Design System.

---

## 2. Implementation Plan

### 2.1 Database & Alembic Migrations
- No SQL changes required.

### 2.2 Hexagonal Core, Architecture (`AD-22`) & Tooling (`infra/scripts/sync_site_catalog.py`)
- Formalize `AD-22` in `ARCHITECTURE-SPINE.md` and `UX-DS-RADIX-01` in `sprint-status.yaml`.
- Update `.tab-btn` and `.tab-btn[aria-selected="true"]` CSS styles in `infra/scripts/sync_site_catalog.py` with the pale blue background (`#DBEAFE`) and deep blue background (`#2563EB`), then run `pnpm site:sync`.

### 2.3 FastAPI Backend & OpenAPI SDK
- No HTTP endpoint changes required.

### 2.4 `@orcia/ui` Design System & `apps/web` SPA UI
1. `packages/ui/src/styles/tokens.css` :
   - Declare in `:root` and `[data-theme="dark"]` the tokens `--color-tab-active-bg`, `--color-tab-active-fg`, `--color-tab-active-border`, `--color-tab-inactive-bg`, `--color-tab-inactive-hover-bg`, `--color-tab-inactive-fg`, `--color-tab-inactive-border`.
   - Update `.orcia-ds-tab` and `[role="tab"]` (inactive in pale blue `#DBEAFE`, active/focused in deep blue `#2563EB`).
2. Unify ORCIA's 10 tab bars onto `.orcia-ds-tab`:
   - `OrciaTabBar` (`DesignSystemControls.tsx` / `OrciaProductShowcaseSiteView.tsx`)
   - `apps/web/src/routes/settings.tsx`
   - `packages/ui/src/components/AgentsAndSkillsManagerView.tsx`
   - `packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx`
   - `packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx`
   - `packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx`
   - `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx`
   - `packages/ui/src/primitives/TopHeaderSearchCommand.tsx`
   - `packages/ui/src/primitives/WorkflowTopGovernanceBar.tsx`
   - `packages/ui/src/primitives/WorkspaceControlCenter.tsx`
3. Add regression assertions in `apps/web/src/__tests__/design-system-look-and-feel-isolation.test.tsx`.

---

## 3. Summary of Changes & Results

### 3.1 Modified Files
| File | Type of Modification |
| :--- | :--- |
| `packages/ui/src/styles/tokens.css` | Added `--color-tab-active-*` (`#2563EB`) and `--color-tab-inactive-*` (`#DBEAFE` / `#1E3A8A`) tokens in light and dark modes, and applied them to `.orcia-ds-tab` + `[role="tab"]` (`[aria-selected="true"]` & `:focus-visible`). |
| `apps/web/src/routes/settings.tsx` | Unified `Configuration` tabs onto `.orcia-ds-tabs` / `.orcia-ds-tab`. |
| `packages/ui/src/components/AgentsAndSkillsManagerView.tsx` | Unified `My Agents` tabs (`Agents`, `Skills`, `Connections`) onto `.orcia-ds-tab`. |
| `packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx` | Unified the 5 `My Workspaces` sub-tabs onto `.orcia-ds-tab`. |
| `packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx` | Unified the 3 `My Assistant` tabs onto `.orcia-ds-tab`. |
| `packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx` | Unified the 3 `My Assistant` governance tabs onto `.orcia-ds-tab`. |
| `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` | Unified the 4 `My Account Settings` tabs onto `.orcia-ds-tab`. |
| `packages/ui/src/primitives/TopHeaderSearchCommand.tsx` | Unified the `⌘K` scope tabs onto `.orcia-ds-tab`. |
| `packages/ui/src/primitives/WorkflowTopGovernanceBar.tsx` & `WorkspaceControlCenter.tsx` | Unified tabs onto `.orcia-ds-tab`. |
| `infra/scripts/sync_site_catalog.py` & `docs/site-catalog/index.html` | Applied pale blue / deep blue styling to tabs of the standalone HTML site and regenerated (`pnpm site:sync`). |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` | Created ADR **`AD-22`** (*Open-Source Design System Foundation `@orcia/ui` Radix UI + `shadcn/ui`, Tripartite Separation, RGAA 4.1 & Tab Color Hierarchy*). |
| `docs/implementation-artifacts/sprint-status.yaml` | Added action item **`UX-DS-RADIX-01`** (`status: open`, `ad_ref: "AD-1, AD-22"`). |
| `apps/web/src/__tests__/design-system-look-and-feel-isolation.test.tsx` | Automated assertions on `--color-tab-active-bg` and `--color-tab-inactive-bg` tokens. |

### 3.2 Verification Gate Results
- `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` : **OK (`0 findings`)**.
- `.venv/bin/python infra/scripts/sync_site_catalog.py --check` : **OK** (`73 reports, 20 routes, 66 UI primitives, 22 ADs`).
- `pnpm turbo run lint typecheck test` : **9/9 tasks succeeded** (`28/28` tests in `@orcia/web`, `15/15` test files in `@orcia/ui`, `8/8` in `@orcia/api-client`).
- `.venv/bin/pytest tests/unit/test_site_catalog_sync.py -q` : **3 passed**.
