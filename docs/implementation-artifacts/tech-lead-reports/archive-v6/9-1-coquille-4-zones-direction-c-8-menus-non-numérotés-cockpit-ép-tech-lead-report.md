# Story 9.1 — Direction C 4-Zone Shell (8 Unnumbered Menus, Fixed `Espace` Terminology, Streamlined Cockpit with `0/0/0/0` Extinction & Cockpit vs Review Focus View `Run #ID` Separation)

- **Date**: 2026-10-31
- **Story / Sprint Key**: `9-1-coquille-4-zones-direction-c-8-menus-non-numérotés-cockpit-ép` (`Epic 9`)
- **Author / Context**: Implementation of the 4-Zone Ergonomic Shell (`TopHeaderBar 52px`, `Sidebar 240px/68px` with the 8 fixed unnumbered menus using invariant `Espace` terminology, `Central Zone 1fr`, and `Contextual Help Column ? 340px` auto-collapsed below `< 1440px` whenever `total >= 1`), automatic extinction of `0/0/0/0` KPI counters when `total == 0`, and separation between in-place short `Tie-Break` decisions and switching to the Review Focus View (`Run #ID`) with Redis presence lock acquisition `SET lock:step:<step_execution_id> <user_id> NX EX 900` (`Principes A, C, E, F, G`, `AD-4`, `AD-19`, `UX-DR1`, `UX-DR2`).
- **Associated Commits**: `Story 9.1`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- From the very first second, ORCIA's user experience requires a self-descriptive **strict 4-zone** shell avoiding cognitive overload (Hick's Law):
  1. `TopHeaderBar` (`52px`) with fixed selector **`Espace : [Nom] ⌄`** (`⌘W`), federated search `⌘K`, `? Help` button, `🔔 Notifications` drawer (`420px`), and `👤 Login` button with business role badge.
  2. `Sidebar` (`240px` / `68px` Rail via `[`) displaying the exact **8 unnumbered entries** (`Cockpit`, `Mon Assistant`, `Mes Processus`, `Mes Agents`, `Mes Espaces`, `FinOps`, `Configuration`, `Aide`) and the Business Pack selector in the footer.
  3. `Central Zone` (`1fr`).
  4. `Contextual Help Column ?` (`340px` on the right, auto-collapsed by default below `< 1440px` whenever `total >= 1` decision is pending).
- On the `Cockpit` (`/`), when `total == 0`, displaying `0/0/0/0` counters and empty filter bars creates unnecessary visual noise: they must automatically disappear in favor of a clean banner `✅ Aucune décision en attente`, quick access to `Mon Assistant`, and the 3 orientation cards. When `total >= 1`, short arbitrations (`Tie-Break` with 2–3 options) are resolved in 1 click in place, while heavy reviews (`Ancrage Humain Violet`, `Briefing 4 blocs`, `Validation par Découpage`, `Challenge Amont What-If`) open the **Review Focus View (`Mes Processus › Exécutions & Décisions › Run #ID`)** while automatically acquiring the Redis lock (`SET lock:step:<step_execution_id> <user_id> NX EX 900`, `AD-4`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `repo: "ORCIA"`)**:
  - `AppShell` (`packages/ui/src/shell/AppShell.tsx`): `risk: LOW`, `impactedCount: 3` (`InnerShellContainer` in `apps/web/src/components/ShellContainer.tsx` and `RootLayoutComponent` in `apps/web/src/routes/__root.tsx`).
  - `CockpitFeaturePanel` (`apps/web/src/features/cockpit/index.tsx`): `risk: LOW`, `impactedCount: 11` (`ModuleWorkspaceView` and TanStack Router routes).
- **Refactoring & Line-Count Control Opportunities (`< 300 lines`)**:
  - Created two dedicated pure primitives in `@orcia/ui` (`packages/ui/src/primitives/`):
    1. `FourZoneDirectionCShell.tsx` (`< 250 lines`) encapsulating the 4 zones, the 8 unnumbered entries, the `Espace : [Nom] ⌄` (`⌘W`) selector, the `🔔 Notifications` drawer (`420px`), the `[` shortcut (`240px` $\leftrightarrow$ `68px`), and the responsive auto-collapse rule for the `? Help` column (`340px`) on `< 1440px` when `total >= 1`.
    2. `StreamlinedCockpitView.tsx` (`< 250 lines`) encapsulating `0/0/0/0` extinction when `total == 0`, 1-click in-place `Tie-Break` resolution, and switching to the `Review Focus View (Run #ID)` with `lock:step:<step_execution_id>` lock acquisition.
  - Extracted `FR`/`EN` bilingual dictionaries for Epic 9 into `apps/web/src/i18n/locales/epic9_labels.ts` with 100% recursive parity verified by automated test.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No new SQL tables required for Story 9.1 (relies on the Redis presence lock `lock:step:<step_execution_id>` defined by `AD-4`).

### 2.2 Business Core & Design System Primitives (`packages/ui/`)
- `packages/ui/src/primitives/FourZoneDirectionCShell.tsx`:
  - Implemented the 4-zone grid (`TopHeaderBar 52px`, `Sidebar 240px/68px` with 8 unnumbered entries + Pack selector, `Central Zone 1fr`, `Contextual Help Column ? 340px`) and `computeDefaultHelpColumnOpen(viewportWidth, pendingDecisionsTotal)`.
- `packages/ui/src/primitives/StreamlinedCockpitView.tsx`:
  - Implemented the streamlined Cockpit (`total == 0` vs `total >= 1`, 1-click in-place `Tie-Break` resolution vs opening `Review Focus View Run #ID` with lock `SET lock:step:<step_execution_id> <user_id> NX EX 900`).

### 2.3 Frontend Layer & i18n (`apps/web/`)
- `apps/web/src/i18n/locales/epic9_labels.ts`, `fr.ts`, `en.ts`, `types.ts`:
  - Typed `FR`/`EN` dictionaries for the 8 unnumbered menus, the 4-zone shell, and the streamlined Cockpit.
- `apps/web/src/features/cockpit/index.tsx`:
  - Integrated `StreamlinedCockpitView` while preserving existing Day 0 initialization checks.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` | Created | 4-zone shell (`52px`, `240px/68px`, `1fr`, `340px`), 8 unnumbered menus, `Espace` selector & `< 1440px` auto-collapse |
| `packages/ui/src/primitives/StreamlinedCockpitView.tsx` | Created | Streamlined Cockpit (`0/0/0/0` extinction, 1-click in-place `Tie-Break` & `Run #ID` Review Focus View switch with `AD-4` Redis lock) |
| `packages/ui/src/index.ts` | Modified | Public export of Story 9.1 primitives and types |
| `apps/web/src/i18n/locales/epic9_labels.ts` | Created | Epic 9 bilingual `FR`/`EN` labels |
| `apps/web/src/features/cockpit/PlatformOnboardingChecklistCard.tsx` | Created | Extracted Day 0 initialization checklist to reduce `features/cockpit/index.tsx` from 473 to 326 lines |
| `apps/web/src/features/cockpit/index.tsx` | Modified | Integrated the `✅ Aucune décision en attente` banner and the Review Focus workbench into the Cockpit |
| `packages/ui/src/__tests__/epic9-shell-and-cockpit.test.tsx` | Created | Vitest unit test suite covering all Story 9.1 acceptance criteria |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**: `>= 90%` across `@orcia/ui` and `@orcia/web`.
- **Static Quality & Architecture**:
  - `pnpm turbo run lint typecheck test`: `0 errors`
  - `.venv/bin/lint-imports`: `0 broken`
  - `lint_spine.py`: `ok: true, 0 findings`

### 3.3 Validation & Testing Procedure (5 `AD-17` Layers)
- **Layer 1 (Vitest)**: Verified the 4 zones, the 8 unnumbered entries, the `[` collapse (`240px` $\leftrightarrow$ `68px`), the auto-collapse of the `?` Column (`340px`) on `< 1440px` when `total >= 1`, the extinction of `0/0/0/0` counters when `total == 0`, the in-place `Tie-Break`, and opening the `Run #ID` Review Focus View with lock acquisition `SET lock:step:<step_execution_id> <user_id> NX EX 900`.
