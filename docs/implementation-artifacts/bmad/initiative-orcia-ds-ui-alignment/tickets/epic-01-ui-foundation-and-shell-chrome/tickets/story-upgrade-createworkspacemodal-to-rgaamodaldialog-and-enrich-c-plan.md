---
title: "Upgrade CreateWorkspaceModal to RgaaModalDialog and Enrich Command Palette Speed 1"
type: feature
ticket: '5'
created: '2026-12-20'
status: done
baseline_revision: '838653e12642184223568bd51653e63eff05e2ab'  # pragma: allowlist secret
risk: medium
context:
  - packages/ui/src/components/RgaaModalDialog.tsx
  - packages/ui/src/primitives/TopHeaderSearchCommand.tsx
  - apps/web/src/features/workspaces/CreateWorkspaceModal.tsx
  - apps/web/src/components/buildShellSpeed1Hits.ts
  - apps/web/src/components/ShellFederatedSearchModal.tsx
  - apps/web/src/components/ShellContainerModals.tsx
  - apps/web/src/components/ShellContainer.tsx
  - apps/web/src/i18n/locales/shell_and_search_labels.ts
  - apps/web/src/i18n/locales/shell_and_search_labels_fr.ts
  - apps/web/src/i18n/locales/shell_and_search_labels_en.ts
---

# S1.5 — Upgrade CreateWorkspaceModal to RgaaModalDialog & Enrich Command Palette Speed 1

<frozen-after-approval>

## Intent
Migrate `CreateWorkspaceModal` to `RgaaModalDialog` with unsaved-changes guard (preserving auto-slug, 0-team alert, RFC 9457 errors, empty-name validation, and anti-password-manager attributes), replace the raw `rgba()` backdrop in `RgaaModalDialog` with `var(--color-modal-backdrop)`, align `TopHeaderSearchCommand` with `OrciaDialog` design tokens (`orcia-ds-dialog-content`, `orcia-ds-dialog-overlay`, `orcia-ds-header`, single close/cancel button), and enrich `ShellFederatedSearchModal` Speed 1 quick-jumps with RBAC-gated Platform routes, Agents, Processes, and Process Studio shortcuts filtered client-side above live Speed 2 `searchFederated` results.

## Boundaries
- In scope: `RgaaModalDialog.tsx`, `TopHeaderSearchCommand.tsx`, `CreateWorkspaceModal.tsx`, new `buildShellSpeed1Hits.ts`, `ShellFederatedSearchModal.tsx`, `ShellContainerModals.tsx`, `ShellContainer.tsx`, `shell_and_search_labels{,_fr,_en}.ts`, and S1.5 Vitest suites.
- Out of scope: Modifying backend search/workspace APIs, changing `Tab` scope cycling (`SCREEN`/`WORKSPACE`/`ALL_WORKSPACES`), `⌘↵` preview, Assistant prefill handoff, adding unimplemented routes (`/glossary` is S4.1, `/spaces/$workspaceId/process-studio` is S5.2), or mutating `../ORCIA-DS`.
- Existing E2E `data-testid`s and `assertMaxOneDialogCloseOrCancelButton` contract remain strictly preserved.

## I/O & Contract Changes
| Surface | Input / Prop / Key | Observable Output / Contract |
| --- | --- | --- |
| `RgaaModalDialog` | Optional `isSubmitting?: boolean` | Forwards `isSubmitting` to `RgaaDialogFooterActions`; uses `var(--color-modal-backdrop)` instead of raw `rgba()` and `max-w-[95vw]` |
| `CreateWorkspaceModal` | `open`, `orgUnits`, `onCreateWorkspace`, `onOpenChange` | Renders `RgaaModalDialog` (`testId="create-workspace-modal"`, `testIdPrefix="create-space"`); `isDirty={name.trim().length > 0}` guards `Escape`/Cancel via `create-space-unsaved-changes-alert`; preserves empty-name validation error (`create-space-name-error`), 0-team alert, auto-slug, RFC 9457 error banner, and anti-password-manager attributes |
| `TopHeaderSearchCommand` | Existing props unchanged | Uses `orcia-ds-dialog-overlay` + `orcia-ds-dialog-content` tokens with compact header title and single `cmdk-cancel-btn`; preserves `680px × max 480px` geometry, `modal={false}`, `Tab` scopes, `ArrowUp`/`ArrowDown`, `⌘↵` preview, and `Escape` guard |
| `buildShellSpeed1Hits` / `ShellFederatedSearchModal` | Optional `isPlatformAdmin?: boolean`, `primaryWorkflowKey?: string`, `workflows` | Emits Speed 1 quick-jumps for Workspaces, real Platform routes (`/cockpit`, `/organization`, `/organization?tab=glossary`, `/finops`, `/admin` when `isPlatformAdmin`, `/help`, `/activity`), Space Agents/Processes, Process Studio (`/processes/studio/<workflowKey>` or `/spaces/<id>/processes`), Catalog items (classified `AGENTS_TOOLS` vs `PROCESSES_EXECUTIONS`), and Glossary concepts; filters Speed 1 hits client-side by query (accent/case-insensitive) above live Speed 2 `searchFederated` results |
| `shell_and_search_labels{,_fr,_en}.ts` | `shellSearchQuickJumps` | Bilingual FR/EN titles and subtitles for Platform, Agent, Process, and Studio Speed 1 shortcuts |

</frozen-after-approval>

## Code Map
- `packages/ui/src/components/RgaaModalDialog.tsx`: replace raw `rgba()` backdrop with `var(--color-modal-backdrop)`, forward optional `isSubmitting`, add `max-w-[95vw]`.
- `packages/ui/src/primitives/TopHeaderSearchCommand.tsx`: apply `OrciaDialog` overlay/content/header token styling, reset `selectedIndex` on query change without affecting Speed 2 append stability, keep single `cmdk-cancel-btn`.
- `apps/web/src/features/workspaces/CreateWorkspaceModal.tsx`: wrap form in `RgaaModalDialog` with `testIdPrefix="create-space"`, `isDirty={name.trim().length > 0}`, `submitDisabled={isSubmitting || teamUnits.length === 0}`.
- `apps/web/src/components/buildShellSpeed1Hits.ts`: pure helper building and client-side filtering Speed 1 shortcuts with real ORCIA routes and `isPlatformAdmin` gating.
- `apps/web/src/components/ShellFederatedSearchModal.tsx`: use `buildShellSpeed1Hits`, track current `query` for live Speed 1 filtering, preserve Speed 2 `searchFederated` and `resolveLocalizedClientError`.
- `apps/web/src/components/ShellContainerModals.tsx` & `ShellContainer.tsx`: forward `isPlatformAdmin={auth.roles.includes("PLATFORM_ADMIN")}` and `primaryWorkflowKey={setup.workflows[0]?.workflowKey}`.
- `apps/web/src/i18n/locales/shell_and_search_labels{,_fr,_en}.ts`: add `shellSearchQuickJumps` FR/EN copy.

## Tasks & Acceptance
1. Write TDD Vitest suites `packages/ui/src/__tests__/story-s1-5-dialog-search-alignment.test.tsx` and `apps/web/src/__tests__/story-s1-5-create-workspace-and-speed1-search.test.tsx` covering `E01-REQ-10` and `E01-REQ-11`.
2. Update `RgaaModalDialog.tsx` and `TopHeaderSearchCommand.tsx` in `@orcia/ui`.
3. Add bilingual `shellSearchQuickJumps` copy in `shell_and_search_labels{,_fr,_en}.ts`.
4. Migrate `CreateWorkspaceModal.tsx` to `RgaaModalDialog`, add `buildShellSpeed1Hits.ts`, and wire `ShellFederatedSearchModal.tsx`, `ShellContainerModals.tsx`, and `ShellContainer.tsx`.
5. Run targeted Vitest suites, `agent_check.py static`, flash diff review on `stage-diff`, mark ticket `done`, and run `agent_check.py close-story`.

## Verification

### AD-17 Test Delta
| Layer | Status | Targets | Rationale |
| --- | --- | --- | --- |
| L1a | N/A | None | No Python kernel/domain/backend code modified in this UI-only story. |
| L1b | Extend | `packages/ui/src/__tests__/story-s1-5-dialog-search-alignment.test.tsx`, `apps/web/src/__tests__/story-s1-5-create-workspace-and-speed1-search.test.tsx` | Verifies `E01-REQ-10` (`RgaaModalDialog` token backdrop, `isSubmitting`, dirty `Escape`/Cancel unsaved guard, stay/discard, auto-slug, 0-team alert, empty-name error, RFC 9457 banner, anti-password-manager attrs) and `E01-REQ-11` (`OrciaDialog` styling, single close/cancel button, Speed 1 Platform/Agent/Process/Studio shortcuts, `isPlatformAdmin` RBAC, coexistence with Speed 2 `searchFederated`, `Tab` scopes, `⌘↵` preview). |
| L2 | N/A | None | No HTTP route, DB schema, or SQLAlchemy repository changes; existing `/api/v1/search` and workspace creation endpoints are reused unchanged. |
| L3 | N/A | None | No DBOS workflow, Dramatiq actor, or Redis stream changes. |
| L4 | N/A | None | No LLM prompt, tool, or deterministic cassette changes. |
| Security | N/A | None | No auth/OIDC/secret handling changes; `Administration` (`/admin`) Speed 1 shortcut is gated by real `auth.roles.includes("PLATFORM_ADMIN")` RBAC and anti-password-manager attributes stay intact. |
| L5 | N/A | None | Playwright E2E specs (`00, 10, 11, 23, 29, 30`) are executed at Epic 1 closure (`INV-7`, `E01-REQ-12`); all existing `data-testid`s and single-cancel-button invariant are preserved. |
