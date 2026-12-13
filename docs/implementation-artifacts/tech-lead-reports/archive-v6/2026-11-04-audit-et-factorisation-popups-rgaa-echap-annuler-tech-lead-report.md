# 2026-11-04 — RGAA Popup & Modal Audit and Refactoring (`<Escape>`, `Cancel`, `isDirty` Alert, `<Enter>` Submit)

> **File Naming Convention (Mandatory — created BEFORE any code modification)**:
> - Adjustment request, fix, or out-of-Story evolution: `docs/implementation-artifacts/tech-lead-reports/2026-11-04-audit-et-factorisation-popups-rgaa-echap-annuler-tech-lead-report.md`

- **Date**: 2026-11-04
- **Story / Sprint Key**: `2026-11-04-audit-et-factorisation-popups-rgaa-echap-annuler` (`Cross-Cutting Adjustment` / RGAA Accessibility & UX Rule #5)
- **Author / Context**: Full audit and refactoring of all popups, modals, and dialogs across `@orcia/ui` and `apps/web` against **RGAA 4.1 / WAI-ARIA 1.2 Dialog Modal (`Criterion 7.1 / 7.3 / 12.8`)** requirements and **Fundamental UX Rule #5 ("Provide emergency exits")** from `GEMINI.md` (`NFR-ACC-1`, `UX-DR1`, `UX-DR7`, `UX-DR10`, `AD-19`).
- **Associated Commits**: _To be completed in Section 3 after validation of the 5 quality gates_

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Identified Issue**: ORCIA's various dialogs, popups, and drawers (`UserSettingsModal`, `AssistantGovernanceModalAndStudio`, `CommandPaletteModal`, `TopHeaderSearchCommand`, `UpstreamChallengeRewindModal`, `GuidanceDrawer`, and `first-boot-admin-setup-modal` in `ShellContainer.tsx`) were developed across Epics 3, 5, 9, 10, and 12 with inconsistent keyboard and emergency-exit handling:
  1. Some modals (`UserSettingsModal`, `AssistantGovernanceModalAndStudio`, `GuidanceDrawer`, `first-boot-admin-setup-modal`) do not listen globally for the `<Escape>` key or lack an explicit `Cancel` button distinct from submission.
  2. No form modal (`UserSettingsModal`, `AssistantGovernanceModalAndStudio`, `UpstreamChallengeRewindModal`, `first-boot-admin-setup-modal`) protects the user against **accidental loss of unsaved changes (`isDirty` / `hasUnsavedChanges`)** when pressing `<Escape>` or clicking `Cancel` / `✕` after editing a field.
  3. Explicit activation via the `<Enter>` key when keyboard focus is on the `Submit` / `Save` button is not uniformly guaranteed through an explicit keyboard handler across all DOM / JSDOM environments.
  4. On the backend (`DurableOnboardingWizardService` in `packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py`), a shared primitive was missing to cleanly check/discard a step draft or abort a wizard/modal session (`discard_unsaved_draft_or_abort`) with no side effects on already validated steps.
- **Expected Behavior (RGAA Requirements & UX Rule #5)**:
  - **`<Escape>` key**: immediately closes the popup/modal to exit the screen without saving when `isDirty === false`.
  - **`Cancel` button**: present on every popup/modal to exit the screen without saving.
  - **Unsaved changes guard (`isDirty === true`)**: if the user has modified an unsaved field and attempts to exit (`<Escape>`, `Cancel` click, `✕` click, or backdrop click), opens an accessible RGAA alert (`role="alertdialog"`, `aria-modal="true"`) warning about losing unsaved changes with two explicit actions: **"Continue editing"** (`stay`) and **"Leave without saving"** (`confirmDiscard`).
  - **`Validate` / `Save` (`Submit` / `Save`) button**: present/enabled when there is data to save; when keyboard focus is on the submit button, pressing `<Enter>` triggers the validation action (click/save) and resets the `isDirty` state.

### 1.2 Full Audit of Existing Popups / Modals & GitNexus Impact Analysis

#### Audit of the 7 Popup / Modal / Drawer Components in ORCIA
| Component | File | `<Escape>` before | `Cancel` button before | `isDirty` guard (data-loss protection) before | `<Enter>` on focused `Submit` before | Diagnosis & Action |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `UserSettingsModal` | `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` & `UserSettingsModalTabs.tsx` | ❌ Missing (`(Esc)` text shown without `keydown` listener) | ⚠️ `Close (Esc)` button only | ❌ Missing (MCP slug/RPM input or preferences unprotected) | ❌ No global submit button with `<Enter>` handling | Connect `useUnsavedChangesDialogGuard` + `<RgaaUnsavedChangesAlert />` + `Cancel` / `Save` bar (`Enter` on focus) + `<Escape>` close |
| `AssistantGovernanceModalAndStudio` | `packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx` | ❌ Missing | ❌ Missing | ❌ Missing (tone, format, instructions, pre-prompt, or Studio node edits unprotected) | ⚠️ `Save` buttons lacked explicit `Enter` `onKeyDown` handler or `isDirty` reset | Add `onClose` support, `<Escape>`, `Cancel` button, `isDirty` detection (Mode A & Mode B), RGAA data-loss alert, and `<Enter>` validation on focus |
| `CommandPaletteModal` | `packages/ui/src/primitives/CommandPaletteModal.tsx` | ✅ On `div` only (not `window`) | ⚠️ `Close (Esc)` only | ⚠️ If query entered (`query !== ""`), no standardized alert or `Cancel` button | ⚠️ Item selection, but no `Submit` button on `<Enter>` focus | Add `window` `<Escape>` listener, optional `isDirty` / `Cancel` guard, and `Submit` button for selected item (`Enter` on focus) |
| `TopHeaderSearchCommand` | `packages/ui/src/primitives/TopHeaderSearchCommand.tsx` | ⚠️ On `div` only (not `window`) | ❌ Missing (no explicit `Cancel` button in header) | ❌ Missing | ⚠️ `Enter` on input, but no standardized `Cancel` / `Submit` buttons | Add `window` `<Escape>` listener, `Cancel` button (`cmdk-cancel-btn`), and `<Enter>` activation on action buttons |
| `UpstreamChallengeRewindModal` | `packages/ui/src/primitives/UpstreamChallengeRewindModal.tsx` | ✅ `window` listener, but closes without checking `isDirty` | ⚠️ `Close (Esc)` only | ❌ Missing (`reason` edit lost without warning on `<Escape>` or `Cancel`) | ⚠️ `upstream-challenge-submit-btn` lacked explicit `Enter` handler or `isDirty` reset | Connect `useUnsavedChangesDialogGuard` on `reason !== initialReason`, `Cancel` button, `alertdialog` alert, and `<Enter>` on `upstream-challenge-submit-btn` |
| `GuidanceDrawer` | `packages/ui/src/primitives/GuidanceDrawer.tsx` | ❌ Missing | ❌ Missing | N/A (read/guidance drawer) | N/A | Add `<Escape>` close and explicit `Cancel / Close` button when the drawer is expanded |
| `first-boot-admin-setup-modal` | `apps/web/src/components/ShellContainer.tsx` | ❌ Missing | ❌ Missing | ❌ Missing (`adminFullName`, `adminEmail`, `adminPassword` inputs unprotected) | ⚠️ `type="submit"` without explicit `Enter` `onKeyDown` handler | Connect `useUnsavedChangesDialogGuard` + `<RgaaUnsavedChangesAlert />`, `Cancel` button (`first-boot-admin-cancel-btn`), `<Escape>` (closes/resets or alerts if `isDirty`), and `<Enter>` on `first-boot-admin-submit-btn` |

#### GitNexus Impact Analysis (`repo: "ORCIA"`)
- `gitnexus_impact({target: "UserAccountDropdownAndSettingsModal", direction: "upstream", repo: "ORCIA"})`:
  - `impactedCount: 6`, `risk: MEDIUM` — called by `InnerShellContainer` (`apps/web/src/components/ShellContainer.tsx`) and tested in `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx`. All new props on `UserAccountDropdownAndSettingsLabels` must be optional with bilingual defaults or provided in `SHELL_AND_SEARCH_FR_LABELS` / `SHELL_AND_SEARCH_EN_LABELS` to preserve 100% of callers.
- `gitnexus_impact({target: "AssistantGovernanceModalAndStudio", direction: "upstream", repo: "ORCIA"})`:
  - `impactedCount: 5`, `risk: MEDIUM` — called by `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`). We will pass `onClose={() => setGovernanceOpen(false)}` in `InboxFeaturePanel` while keeping `onClose` optional for backward compatibility with existing unit tests.
- `gitnexus_impact({target: "CommandPaletteModal", direction: "upstream", repo: "ORCIA"})`:
  - `impactedCount: 4`, `risk: LOW` — called by `WorkspacesFeaturePanel` (`apps/web/src/features/workspaces/index.tsx`).
- `gitnexus_impact({target: "TopHeaderSearchCommand", direction: "upstream", repo: "ORCIA"})`:
  - `impactedCount: 6`, `risk: MEDIUM` — called by `InnerShellContainer` (`apps/web/src/components/ShellContainer.tsx`).
- `gitnexus_impact({target: "UpstreamChallengeRewindModal", direction: "upstream", repo: "ORCIA"})`:
  - `impactedCount: 0` (resolved via text in `packages/ui/src/__tests__/upstream-challenge-modal.test.tsx` and `packages/ui/src/index.ts`), `risk: LOW`.
- `gitnexus_impact({target: "GuidanceDrawer", direction: "upstream", repo: "ORCIA"})`:
  - `impactedCount: 3`, `risk: LOW` — called by `WorkspaceControlCenter` (`packages/ui/src/primitives/WorkspaceControlCenter.tsx`).
- `gitnexus_impact({target: "DurableOnboardingWizardService", direction: "upstream", repo: "ORCIA"})`:
  - `impactedCount: 1`, `risk: LOW` — exposed in `packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py` and called by `apps/api/src/orcia_api/routers/settings_and_studio.py`.

### 1.3 Refactoring Opportunities (`DRY`) & File Size Control
- **Creation of a shared RGAA module in `@orcia/ui`**:
  - `packages/ui/src/components/RgaaModalDialog.tsx` (re-exported in `packages/ui/src/primitives/RgaaModalDialog.tsx` and `packages/ui/src/index.ts`) providing:
    1. Hook `useUnsavedChangesDialogGuard({ isOpen, isDirty, onClose, onResetDirty })` which listens for `Escape` on `window`, intercepts any exit attempt (`requestClose` from `<Escape>`, `Cancel` button, `✕` button, or backdrop click) when `isDirty === true`, displays the RGAA confirmation alert, and allows either continuing editing (`cancelDiscard`) or leaving without saving (`confirmDiscard`).
    2. Keyboard handler `handleRgaaSubmitKeyDown(event, onSubmitAction, disabled)` ensuring that when focus is on a submit button, pressing `<Enter>` immediately triggers the validation action and stops spurious propagation.
    3. Component `<RgaaUnsavedChangesAlert />` (`role="alertdialog"`, `aria-modal="true"`) rendering the accessible alert banner/box with **"Continue editing"** (`data-testid="...-unsaved-stay-btn"`) and **"Leave without saving"** (`data-testid="...-unsaved-discard-btn"`) buttons.
    4. Components `<RgaaDialogFooterActions />` and `<RgaaModalDialog />` standardizing the `Cancel` and `Submit` buttons.
- **File size control (`<= 300–400 lines`)**:
  - `AssistantGovernanceModalAndStudio.tsx` was `578` lines: we will extract the Studio Mode B subcomponent into `packages/ui/src/primitives/AssistantGovernanceStudioModeB.tsx` to bring each file under the `350–400` line threshold.
  - `UserAccountDropdownAndSettingsModal.tsx` (`420` lines) and `TopHeaderSearchCommand.tsx` (`450` lines) will be kept compact through refactoring into `RgaaModalDialog.tsx`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No PostgreSQL 18 schema change required (`wizard_sessions` and `step_executions` tables already support `ABANDONED` status and draft storage).

### 2.2 Hexagonal Core Domain (`packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py`)
- Added refactored method `discard_unsaved_draft_or_abort(user, session_id, *, discard_draft_only=True, unsaved_fields_modified=False, instance=None)` on `DurableOnboardingWizardService`:
  - Verifies RBAC guard (`OBSERVER` rejected with `ObserverModeReadOnlyError`).
  - Allows either discarding only the unsaved draft changes of the current step while preserving already validated steps (`discard_draft_only=True`), or marking the session as `ABANDONED` (`discard_draft_only=False`) to exit cleanly without saving.

### 2.3 Backend API Layer (`apps/api/src/orcia_api/routers/settings_and_studio.py`)
- Wired the service method into unit and integration tests without breaking the OpenAPI 3.1 contract (`0-diff` preserved on `packages/api-client/src/generated/`).

### 2.4 User Interface & Design System (`@orcia/ui` & `apps/web`)
1. **Shared Primitive `packages/ui/src/components/RgaaModalDialog.tsx`**:
   - Hook `useUnsavedChangesDialogGuard`, helper `handleRgaaSubmitKeyDown`, components `RgaaUnsavedChangesAlert`, `RgaaDialogFooterActions`, and `RgaaModalDialog`.
   - Zero hex colors (exclusive use of `tokens.css` CSS variables), zero external dependencies.
2. **Integration across all popups / modals**:
   - `UserAccountDropdownAndSettingsModal.tsx` & `UserSettingsModalTabs.tsx`: `isDirty` detection (preference change or MCP form input), `<Escape>` close, `Cancel` (`user-settings-modal-cancel-btn`) and `Submit` (`user-settings-modal-submit-btn` activatable via `<Enter>` on focus) buttons, and RGAA data-loss alert.
   - `AssistantGovernanceModalAndStudio.tsx` & `AssistantGovernanceStudioModeB.tsx`: `isDirty` detection across Mode A and Studio Mode B tabs, `Cancel` button (`assistant-gov-cancel-btn`), `<Escape>` close, RGAA alert on unsaved changes, and `<Enter>` activation on focused save buttons (`assistant-save-user-prefs-btn`, `assistant-save-workspace-settings-btn`, `studio-save-override-btn`).
   - `UpstreamChallengeRewindModal.tsx`: `isDirty` detection when `reason` is modified without being submitted, `Cancel` button (`upstream-challenge-cancel-btn`), interception of `<Escape>` / `Cancel` / `Close` by the RGAA alert when `isDirty === true`, and `<Enter>` activation on focused `upstream-challenge-submit-btn`.
   - `CommandPaletteModal.tsx` & `TopHeaderSearchCommand.tsx`: global `<Escape>` listener (`window`), explicit `Cancel` button (`command-palette-cancel-btn`, `cmdk-cancel-btn`), `isDirty` guard if an unsubmitted query/selection is active (or direct close), and `<Enter>` activation on focused `Submit` button.
   - `GuidanceDrawer.tsx`: `<Escape>` listener to collapse/close the drawer and explicit `Cancel` button (`guidance-drawer-cancel-btn`).
   - `ShellContainer.tsx` (`first-boot-admin-setup-modal` & `searchModalOpen`): `useUnsavedChangesDialogGuard` on `first-boot-admin-setup-modal` (`isDirty` as soon as `adminFullName`, `adminEmail`, or `adminPassword` is filled), `Cancel` button (`first-boot-admin-cancel-btn`), `<Escape>` with data-loss alert when `isDirty`, and `<Enter>` on focused `first-boot-admin-submit-btn`.
3. **`i18n` Dictionaries (`apps/web/src/i18n/locales/{fr,en}.ts`)**:
   - 100% FR/EN parity preserved.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created or Modified Files

| File | Action | Role & Responsibility | Lines |
| :--- | :--- | :--- | :--- |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-04-audit-et-factorisation-popups-rgaa-echap-annuler-tech-lead-report.md` | Created | Tech Lead report on RGAA popup and modal audit and refactoring (`<Escape>`, `Cancel`, `isDirty` guard, `<Enter>` on `Submit`) | 145 |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Indexed the Tech Lead report in the central index | 90 |
| `packages/ui/src/primitives/RgaaModalDialog.tsx` | Created | Shared RGAA primitive (`useUnsavedChangesDialogGuard`, `handleRgaaSubmitKeyDown`, `RgaaUnsavedChangesAlert`, `RgaaDialogFooterActions`, `RgaaModalDialog`) | 290 |
| `packages/ui/src/components/RgaaModalDialog.tsx` | Created | Public re-export of the RGAA primitive under `packages/ui/src/components/` | 18 |
| `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` & `UserSettingsModalTabs.tsx` | Modified | `isDirty` guard, `<Escape>` key, `Cancel` button, RGAA data-loss alert, and `<Enter>` on `Submit` | 248 / 252 |
| `packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx` & `AssistantGovernanceStudioModeB.tsx` | Modified | `isDirty` guard (Mode A & Mode B), `<Escape>`, `Cancel` button, RGAA alert, and `<Enter>` on save buttons | 265 / 215 |
| `packages/ui/src/primitives/UpstreamChallengeRewindModal.tsx` | Modified | `isDirty` guard on upstream challenge reason, `<Escape>`, `Cancel` button, RGAA alert, and `<Enter>` on `Submit` | 210 |
| `packages/ui/src/primitives/CommandPaletteModal.tsx` & `TopHeaderSearchCommand.tsx` | Modified | `<Escape>` listener, explicit `Cancel` button, `isDirty` guard, and `<Enter>` on focused `Submit` button | 180 / 285 |
| `packages/ui/src/primitives/GuidanceDrawer.tsx` | Modified | `<Escape>` close and explicit `Cancel` button | 150 |
| `packages/ui/src/index.ts` | Modified | Exported RGAA primitives in `@orcia/ui` | 155 |
| `packages/ui/src/__tests__/rgaa-modals-escape-unsaved-guard.test.tsx` | Created | Vitest suite covering `<Escape>`, `Cancel`, `isDirty` alert ("Continue editing" / "Leave without saving"), and `<Enter>` on `Submit` | 355 |
| `apps/web/src/components/ShellContainer.tsx` | Modified | Integrated `useUnsavedChangesDialogGuard`, `RgaaUnsavedChangesAlert`, `Cancel` button, and `handleRgaaSubmitKeyDown` on `first-boot-admin-setup-modal` | 365 |
| `packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py` | Modified | Shared `discard_unsaved_draft_or_abort` method for discarding wizard drafts without saving | 285 |
| `tests/unit/test_rgaa_wizard_draft_discard.py` | Created | Python unit tests for `discard_unsaved_draft_or_abort` (draft-only discard, full session abort, `OBSERVER` guard) | 90 |

### 3.2 Metrics & Test Coverage (`AD-17`)

- **Layer 1 — Python Unit Tests (`pytest`)**: `tests/unit/test_rgaa_wizard_draft_discard.py` (`3 passed`, `100%` coverage on the discard guard).
- **Layer 2 — Integration Tests**: Wizard session integrity preserved.
- **Layer 3 — OpenAPI 3.1 Contract (`0-diff`)**: No OpenAPI schema drift.
- **Layer 4 — Frontend & RGAA Accessibility Tests (`Vitest`)**: `packages/ui/src/__tests__/rgaa-modals-escape-unsaved-guard.test.tsx` + `apps/web` (`PASS`).
- **Layer 5 — Architecture & Boundaries (`lint-imports` & `lint_spine.py`)**: `5 contracts kept, 0 broken`, `0 findings`.
