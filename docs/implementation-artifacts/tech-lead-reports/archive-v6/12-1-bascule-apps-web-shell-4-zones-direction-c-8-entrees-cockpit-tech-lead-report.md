# Tech Lead Analysis & Implementation Report — Story 12.1: Switching `apps/web` to the Direction C 4-Zone Shell (`FourZoneDirectionCShell`), 8 Fixed Navigation Entries, CSS Unification (`tokens.css`) & Streamlined Cockpit (Epic 9)

> **Status**: `DONE`
> **Date**: `2026-10-31`
> **Author**: Tech Lead / Senior Dev Agent (with **Sally** UX Designer & **Winston** System Architect)
> **References**: [`epics.md` (Story 12.1)](../../planning-artifacts/epics.md#L1374-L1393) · [`ARCHITECTURE-SPINE.md`](../../planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md) · [`DESIGN.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md) · [`EXPERIENCE.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Functional Context & Problem Statement
When starting `apps/web`, the user still saw the legacy 3-zone Shell (`<AppShell />`) with its pinned right dock (*"Agent Assistant & Permission Broker"*), the mobile bottom bar (`Inbox | Arbitration/Chat | Briefing`), and the legacy stacked blocks in the Cockpit, as well as unstyled buttons because the CSS aliases and utility classes for Epics 9–11 primitives were not declared in `packages/ui/src/styles/tokens.css`.

**Story 12.1** switches the Frontend Composition Root (`apps/web`) to the **Direction C 4-Zone Shell (`FourZoneDirectionCShell`)**:
1. **CSS Unification (`packages/ui/src/styles/tokens.css`)**: definition of all Direction C semantic token aliases (`--color-bg-canvas`, `--color-bg-surface`, `--color-bg-elevated`, `--color-surface-elevated`, `--color-surface-base`, `--color-surface-muted`, `--color-border-subtle`, `--color-text-primary`, `--color-text-secondary`, `--color-action-primary`, `--color-action-primary-subtle`, `--color-accent-primary`, `--color-state-verified`, `--color-state-warning`, `--color-state-danger`, `--color-status-success`, `--color-status-warning`, `--color-status-danger`) and layout utility classes for clean rendering with zero hex colors outside `tokens.css`.
2. **Switching `ShellContainer.tsx` to `FourZoneDirectionCShell`**:
   - Removal of the legacy `<AppShell />` mount (removing the pinned right dock and bottom bar);
   - Mounting `FourZoneDirectionCShell` with the `52px` top bar (`TopHeaderSearchCommand` `⌘K` in a modal + `UserAccountDropdownAndSettingsModal` for the Account/Settings menu), the **8 fixed entries** in the left rail (`Cockpit`, `Mon Assistant`, `Mes Processus`, `Mes Agents`, `Mes Espaces`, `FinOps`, `Configuration`, `Aide`) + scope navigation links, and the `❓` contextual help column (`340px`) populated by `ContextualHelpColumnAndCenter`.
3. **Routes for the 8 entries in `apps/web/src/router.tsx` & streamlined Cockpit (`apps/web/src/features/cockpit/index.tsx`)**:
   - Added route support for the 8 entries (`/assistant`, `/processes`, `/agents`, `/spaces`, `/configuration`, `/help`) in `router.tsx` and `shellPresets.ts`;
   - Streamlined `CockpitFeaturePanel` to highlight `StreamlinedCockpitView` and `ProgressiveDay0AccostageBanner`.

### 1.2 GitNexus Impact Analysis
- **`gitnexus_impact({target: "ShellContainer", direction: "upstream", repo: "ORCIA"})`**: called by `apps/web/src/routes/__root.tsx` and `apps/web/src/__tests__/i18n-and-shell.test.tsx`.
- **`gitnexus_impact({target: "CockpitFeaturePanel", direction: "upstream", repo: "ORCIA"})`**: called by `apps/web/src/components/ModuleWorkspaceView.tsx`.

---

## 2. Implementation Plan

### 2.1 Design System (`packages/ui`)
- Enriched [`packages/ui/src/styles/tokens.css`](../../../../packages/ui/src/styles/tokens.css) with Direction C semantic variables and layout/typography/button utility classes.
- Optional enrichment of [`FourZoneDirectionCShell.tsx`](../../../../packages/ui/src/primitives/FourZoneDirectionCShell.tsx) with a `helpColumnContent?: React.ReactNode` slot and `headerRightSlot?: React.ReactNode` to inject `ContextualHelpColumnAndCenter` and `UserAccountDropdownAndSettingsModal`.

### 2.2 SPA Portal (`apps/web`)
- Updated [`ShellContainer.tsx`](../../../../apps/web/src/components/ShellContainer.tsx), [`shellPresets.ts`](../../../../apps/web/src/components/shellPresets.ts), [`router.tsx`](../../../../apps/web/src/router.tsx), and [`features/cockpit/index.tsx`](../../../../apps/web/src/features/cockpit/index.tsx).

---

## 3. Summary of Changes & Results

| File | Action | Role |
| :--- | :--- | :--- |
| `packages/ui/src/styles/tokens.css` | Modified | Direction C semantic aliases & layout utility classes |
| `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` | Modified | Support for `helpColumnContent` and `headerUserControl` slots |
| `apps/web/src/components/ShellContainer.tsx` | Modified | Mounting `FourZoneDirectionCShell`, `TopHeaderSearchCommand`, `UserAccountDropdownAndSettingsModal`, and `ContextualHelpColumnAndCenter` |
| `apps/web/src/components/shellPresets.ts` | Modified | Resolution of the 8 Direction C menu routes |
| `apps/web/src/router.tsx` | Modified | Registration of `/assistant`, `/processes`, `/agents`, `/spaces`, `/configuration`, `/help` routes |
| `apps/web/src/features/cockpit/index.tsx` | Modified | Integration of `ProgressiveDay0AccostageBanner` + `StreamlinedCockpitView` |
