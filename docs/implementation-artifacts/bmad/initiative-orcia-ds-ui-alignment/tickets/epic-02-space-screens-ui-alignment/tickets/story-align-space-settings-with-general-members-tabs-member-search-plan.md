---
title: "Align Space Settings with General-Members Tabs Member Search and 3-Column Roster Table"
type: feature
ticket: '5'
created: '2026-12-22'
status: done
baseline_revision: 'dd15cab4e795de88193968c36461aaffd6aa94a9'  # pragma: allowlist secret
risk: medium
context:
  - apps/web/src/routes/__root.tsx
  - apps/web/src/routes/SpaceSecondaryRouteViews.tsx
  - apps/web/src/features/workspaces/WorkspaceMembersAndSettingsTab.tsx
  - apps/web/src/features/workspaces/WorkspaceMembersRosterTable.tsx
  - apps/web/src/features/workspaces/WorkspaceMembersInstructionsCard.tsx
  - apps/web/src/features/workspaces/WorkspaceDnaAndWaiversSection.tsx
  - apps/web/src/i18n/locales/shell_space_mode_labels.ts
  - apps/web/src/i18n/locales/shell_space_mode_labels_fr.ts
  - apps/web/src/i18n/locales/shell_space_mode_labels_en.ts
  - apps/web/src/i18n/locales/feature_workspaces_labels.ts
  - apps/web/src/i18n/locales/feature_workspaces_labels_fr.ts
  - apps/web/src/i18n/locales/feature_workspaces_labels_en.ts
---

# S2.5 — Align Space Settings with General-Members Tabs Member Search and 3-Column Roster Table

<frozen-after-approval>

## Intent
Align `/spaces/$workspaceId/settings` (`SpaceSettingsRouteView` and `WorkspaceMembersAndSettingsTab`) onto `OrciaIntegratedPageHeader` with a semantic space-type badge (`Espace personnel` / `Espace d'équipe`), `Général` / `Membres` underline tabs, a conditional member search toolbar (with live tabular count and clear button), and a 3-column initials roster table (`Membre`, `Adresse e-mail`, `Rôle`), while preserving visibility governance, the personal FinOps exclusion notice, `READ_ONLY_OBSERVER` locks, `hidePacksSection`, debounced custom space instructions (`WorkspaceMembersInstructionsCard`), and embedded 5-tab compatibility (`WorkspaceDnaAndWaiversSection`).

## Boundaries
- **In scope**:
  - Enable `integratedLayout` in `apps/web/src/routes/__root.tsx` for `/spaces/$workspaceId/settings`.
  - Create `apps/web/src/features/workspaces/WorkspaceMembersRosterTable.tsx` exporting pure roster derivation/filtering helpers (`deriveMemberIdentity`, `buildWorkspaceRosterEntries`, `filterWorkspaceRosterEntries`) and the 3-column initials roster table + flush member search toolbar.
  - Upgrade `WorkspaceMembersAndSettingsTab` to accept optional `layoutMode` (`"embedded" | "integrated"`, defaulting to `"embedded"`), `activeTab` (`"general" | "members"`), and `memberSearch`/`onMemberSearchChange`:
    - In `integrated` mode, `general` renders `workspace-personal-finops-notice` (personal) or `workspace-settings-summary-card` (team) plus `WorkspaceMembersInstructionsCard`; `members` renders the conditional search toolbar + 3-column roster table inside `workspace-members-roster-card` (team) or `workspace-personal-finops-notice` (personal, keeping `workspace-members-roster-card` absent on personal spaces).
    - In `embedded` mode (used by `WorkspaceDnaAndWaiversSection`), all sections stay stacked without nested tabs, reusing the 3-column roster table and keeping `WorkspacePacksTabSection` when `!hidePacksSection`.
  - Upgrade `SpaceSettingsRouteView` in `apps/web/src/routes/SpaceSecondaryRouteViews.tsx` to render `OrciaIntegratedPageHeader` with `space-settings-header`, semantic space-type `StatusBadge` (`space-settings-badge`), `Général` / `Membres` `OrciaTabStrip`, alert slot, and `WorkspaceMembersAndSettingsTab layoutMode="integrated" hidePacksSection`.
  - Add FR/EN i18n keys in `shell_space_mode_labels*.ts` and `feature_workspaces_labels*.ts`.
  - Add targeted Vitest coverage in `apps/web/src/__tests__/story-s2-5-space-settings-alignment.test.tsx`.
  - Update existing tests whose assertions locked onto the pre-S2.5 layout (`story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx` clicking `Membres` tab before asserting `workspace-members-roster-card`, and `story-29-6-spaces-org-help-and-secondary-convergence.test.tsx` asserting `orcia-ds-integrated-page-header`).
- **Out of scope**:
  - Modifying `WorkspaceMembersInstructionsCard.tsx` API/behavior or `WorkspaceDnaAndWaiversSection.tsx`.
  - Changing backend APIs, DB schemas, OpenAPI contracts, or `@orcia/ui` primitives.
  - Adding `lucide-react` imports or raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`.
  - Mutating `../ORCIA-DS` or `main`.

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `apps/web/src/routes/__root.tsx` | `/spaces/:id/(packs\|agents\|sources\|deliverables)` | Matches `/^\/spaces\/[^/]+\/(?:packs\|agents\|sources\|deliverables\|settings)\/?$/` for `integratedLayout`. |
| `WorkspaceMembersRosterTable` | N/A (new) | Pure helpers derive display name, initials, email, and role (`LEAD`/`MEMBER`) from real `ConfiguredOrgUnit` IDs; renders 3-column table (`Membre`, `Adresse e-mail`, `Rôle`), `StatusBadge`, initials avatar, preserved `workspace-member-lead-${id}` / `workspace-member-item-${id}` testids, and zero-match/empty hints. |
| `WorkspaceMembersAndSettingsTab` | Stacked pill chips + visibility + instructions + optional packs | Adds optional `layoutMode` (`"embedded" \| "integrated"`), `activeTab` (`"general" \| "members"`), `memberSearch`/`onMemberSearchChange`; preserves `hidePacksSection`, `READ_ONLY_OBSERVER` locks, `workspace-personal-finops-notice`, `visibilityMode` rules, and `WorkspaceMembersInstructionsCard`. |
| `SpaceSettingsRouteView` | Floating `OrciaPageHeader` + stacked cards | Full-height integrated layout with `OrciaIntegratedPageHeader` (`space-settings-header`), semantic `space-settings-badge` (`Espace personnel` / `Espace d'équipe`), `Général` / `Membres` underline `OrciaTabStrip`, conditional member search toolbar, and `WorkspaceMembersAndSettingsTab layoutMode="integrated" hidePacksSection`. |

</frozen-after-approval>

## Code Map
- `apps/web/src/routes/__root.tsx`: add `settings` to `INTEGRATED_LAYOUT_ROUTE_RE`.
- `apps/web/src/features/workspaces/WorkspaceMembersRosterTable.tsx` (new): roster identity derivation, filtering helpers, flush member search toolbar, and 3-column initials roster table.
- `apps/web/src/features/workspaces/WorkspaceMembersAndSettingsTab.tsx`: integrate `layoutMode`, `activeTab`, `memberSearch`, and `WorkspaceMembersRosterTable` while keeping embedded mode and all governance invariants intact.
- `apps/web/src/routes/SpaceSecondaryRouteViews.tsx`: upgrade `SpaceSettingsRouteView` to `OrciaIntegratedPageHeader` with space-type badge and `Général` / `Membres` underline tabs.
- `apps/web/src/i18n/locales/shell_space_mode_labels{,_fr,_en}.ts`: add space-type badge and Settings tab labels.
- `apps/web/src/i18n/locales/feature_workspaces_labels{,_fr,_en}.ts`: add member search, count, role, and 3-column table header labels.
- `apps/web/src/__tests__/story-s2-5-space-settings-alignment.test.tsx` (new): L1a Vitest coverage for `E02-REQ-08a/b`, FR/EN i18n, search/clear/count, personal FinOps notice, visibility governance, `READ_ONLY_OBSERVER` lock, debounced instructions save, and embedded 5-tab compatibility.
- `apps/web/src/__tests__/story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx`: switch to `Membres` tab before asserting `workspace-members-roster-card`.
- `apps/web/src/__tests__/story-29-6-spaces-org-help-and-secondary-convergence.test.tsx`: assert `orcia-ds-integrated-page-header` class on `space-settings-header`.

## Tasks & Acceptance
1. Write failing TDD Vitest tests in `apps/web/src/__tests__/story-s2-5-space-settings-alignment.test.tsx`.
2. Add FR/EN i18n labels in `shell_space_mode_labels{,_fr,_en}.ts` and `feature_workspaces_labels{,_fr,_en}.ts`.
3. Create `apps/web/src/features/workspaces/WorkspaceMembersRosterTable.tsx` and update `WorkspaceMembersAndSettingsTab.tsx`, `SpaceSecondaryRouteViews.tsx`, and `apps/web/src/routes/__root.tsx`.
4. Update `story-24-2` and `story-29-6` assertions for the integrated Settings layout.
5. Run targeted Vitest suites, `agent_check.py static`, `stage-diff` + quick flash review lens, `tickets.py mark ... done`, `agent_check.py close-story`, and commit cleanly.

## Verification
Targeted Vitest suites passed (`apps/web/src/__tests__/story-s2-5-space-settings-alignment.test.tsx`, `story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx`, `story-28-1-single-workspace-header-and-zero-uuid.test.tsx`, `story-28-3-scoped-sources-deliverables-and-members-tabs.test.tsx`, `story-29-6-spaces-org-help-and-secondary-convergence.test.tsx`, `story-33-2a-space-core-views-and-waivers.test.tsx` — 6/6 files, 21/21 tests; earlier full sweep also passed `story-29-2-subtab-single-alert-and-i18n.test.tsx`, `story-29-2-workspace-patch-rollback-and-banner.test.tsx`, and `page-header-structure-and-visual-grammar-audit.test.tsx` — 50/50 existing tests green). All modified files are `<= 400` lines (`SpaceSecondaryRouteViews.tsx`: 384, `WorkspaceMembersAndSettingsTab.tsx`: 269, `WorkspaceMembersRosterTable.tsx`: 284, `story-s2-5-space-settings-alignment.test.tsx`: 376). Quick flash review lens caught empty `alertSlot` wrapper rendered unconditionally on `SpaceSettingsRouteView` (fixed to `alertSlot={feedback ? <SpaceRouteAlertSlot feedback={feedback} /> : undefined}`) plus non-blocking suggestions (also resetting `activeTab` to `"general"` on workspace change and adding unit assertions for non-email/empty IDs, lead deduplication, and empty team state). `agent_check.py static` passed (14/14 gates in 35.58s).

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `apps/web/src/__tests__/story-s2-5-space-settings-alignment.test.tsx`, `story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx`, `story-28-3-scoped-sources-deliverables-and-members-tabs.test.tsx`, `story-29-6-spaces-org-help-and-secondary-convergence.test.tsx` | Verifies `E02-REQ-08a/b`, `INV-2`, `INV-3`, `INV-4`: `OrciaIntegratedPageHeader`, semantic space-type badge, `Général`/`Membres` tabs, conditional member search/clear/count, 3-column initials roster table, personal FinOps notice, `visibilityMode` rules, `READ_ONLY_OBSERVER` locks, debounced `WorkspaceMembersInstructionsCard` saves, FR/EN i18n, and embedded 5-tab compatibility. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; `READ_ONLY_OBSERVER` and personal-space isolation verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); existing `space-settings-*` and `workspace-*` `data-testid`s preserved. |
