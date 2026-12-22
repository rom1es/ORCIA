---
title: "Align Space Deliverables with Status Tabs Search 6-Column Table and Preview Dialog"
type: feature
ticket: '4'
created: '2026-12-22'
status: done
baseline_revision: 'c2ec3d105619fb9a0590c9b7b28ab4554963669c'  # pragma: allowlist secret
risk: low
context:
  - apps/web/src/routes/__root.tsx
  - apps/web/src/routes/SpaceSecondaryRouteViews.tsx
  - packages/ui/src/primitives/DeliverablePreviewDialog.tsx
  - packages/ui/src/primitives/WorkspaceFiveTabsDeliverablesAndMembersPanels.tsx
  - packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx
  - packages/ui/src/index.ts
  - apps/web/src/i18n/locales/governance_and_packs_labels_fr.ts
  - apps/web/src/i18n/locales/governance_and_packs_labels_en.ts
---

# S2.4 — Align Space Deliverables with Status Tabs Search 6-Column Table and Preview Dialog

<frozen-after-approval>

## Intent
Align `/spaces/$workspaceId/deliverables` (`SpaceDeliverablesRouteView`, `DeliverablesTabPanel`, and new `DeliverablePreviewDialog`) onto `OrciaIntegratedPageHeader` with 4 counted underline status tabs (`Tous`/`Validés`/`En revue`/`Brouillons`), a flush search toolbar with live tabular count and clear button, a dense 6-column table with `32x32` preview icon action, and an `OrciaDialog` preview dialog, while preserving `sanitizeUiDestinationUri` (`orcia://`), `@v1` tags, `HUMAN_AMENDED_EXTERNAL` sections with locked badges, `deliverablesTabSlot`, embedded 5-tab compatibility, and all existing `workspace-deliverables-*` and `space-deliverables-*` `data-testid` contracts.

## Boundaries
- **In scope**:
  - Enable `integratedLayout` in `apps/web/src/routes/__root.tsx` for `/spaces/$workspaceId/deliverables`.
  - Create `packages/ui/src/primitives/DeliverablePreviewDialog.tsx` exporting `DeliverablePreviewDialog`, status filter types, status categorization/tone helpers, count calculation, and search filtering helpers.
  - Extend `WorkspaceDeliverableItem` and `WorkspaceFiveTabsLabels` with optional metadata and table/filter/preview label fields (100% backwards-compatible).
  - Upgrade `DeliverablesTabPanel` in `packages/ui/src/primitives/WorkspaceFiveTabsDeliverablesAndMembersPanels.tsx` to support `layoutMode` (`"embedded" | "integrated"`), optional controlled/uncontrolled `statusFilter` and `searchQuery`, `hideInlineTabs`, 4-status underline `OrciaTabStrip` (in embedded mode when deliverables exist), flush search toolbar, dense 6-column table (`workspace-deliverables-list`), `32x32` preview icon action with `OrciaTooltip`, zero-match state, and `DeliverablePreviewDialog`, while preserving `workspace-deliverables-destination`, `workspace-deliverables-empty-state`, `deliverablesTabSlot`, and `workspace-external-rebase-section` (`HUMAN_AMENDED_EXTERNAL` + locked badges).
  - Update `SpaceDeliverablesRouteView` in `apps/web/src/routes/SpaceSecondaryRouteViews.tsx` to render `OrciaIntegratedPageHeader` with `space-deliverables-badge`, 4 counted underline status tabs, and `DeliverablesTabPanel layoutMode="integrated" hideInlineTabs`, mapping real `ControlCenterRunItem` metadata (`executionMode`, `currentStepKey`, `blackboardSummary`).
  - Export `DeliverablePreviewDialog` and helpers from `packages/ui/src/index.ts`.
  - Add FR/EN i18n keys in `apps/web/src/i18n/locales/governance_and_packs_labels_{fr,en}.ts`.
  - Add targeted Vitest coverage in `packages/ui/src/__tests__/story-s2-4-deliverables-panel.test.tsx` and `apps/web/src/__tests__/story-s2-4-space-deliverables-alignment.test.tsx`.
- **Out of scope**:
  - Changing `sanitizeUiDestinationUri`, `deliverablesTabSlot`, `SpaceSourcesRouteView`, `SpaceGlossaryRouteView`, `SpaceSettingsRouteView`, or `WorkspaceDnaAndWaiversSection`.
  - Mutating `../ORCIA-DS` or `main`.
  - Adding `lucide-react` imports or raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`.
  - Modifying backend APIs, DB schemas, or OpenAPI contracts.

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `apps/web/src/routes/__root.tsx` | `/spaces/:id/(packs\|agents\|sources)` | Matches `/^\/spaces\/[^/]+\/(?:packs\|agents\|sources\|deliverables)\/?$/` for `integratedLayout`. |
| `DeliverablePreviewDialog` | N/A (new) | Renders `OrciaDialog` displaying title, `StatusBadge`, sanitized CAS URI (`orcia://`), version tag (`@v1`), preview content (or empty fallback), optional author/updated metadata, and close button. Exports pure status/filter helpers. |
| `WorkspaceDeliverableItem` | `{ deliverableId, title, casUri, versionLabel, status }` | Adds optional `summary`, `type`, `sourceProcess`, `author`, `updatedAt`, `previewContent`. |
| `WorkspaceFiveTabsLabels` | Existing required keys | Adds optional deliverables status tab, search toolbar, filtered count, 6 column headers, and preview dialog/action labels. |
| `DeliverablesTabPanel` | Stacked `<ul>` list without filter/search/preview | Adds optional `layoutMode`, `hideInlineTabs`, `statusFilter`/`onStatusFilterChange`, `searchQuery`/`onSearchChange`; renders search toolbar, 6-column `<table>` (`workspace-deliverables-list`), `32x32` icon preview button + `OrciaTooltip`, row click preview opening `DeliverablePreviewDialog`, zero-match state, and preserves `workspace-deliverables-destination`, `workspace-deliverables-empty-state`, `deliverablesTabSlot`, and `workspace-external-rebase-section` (`HUMAN_AMENDED_EXTERNAL` + locked badge). |
| `SpaceDeliverablesRouteView` | Floating `OrciaPageHeader` + `OrciaDataCard` | Full-height integrated layout with `OrciaIntegratedPageHeader` (`space-deliverables-header`, `space-deliverables-badge`), 4 counted underline status tabs (`OrciaTabStrip`), and `DeliverablesTabPanel layoutMode="integrated" hideInlineTabs` with run metadata mapped from `usePlatformSetup().runs`. |

</frozen-after-approval>

## Code Map
- `apps/web/src/routes/__root.tsx`: add `deliverables` to `INTEGRATED_LAYOUT_ROUTE_RE`.
- `packages/ui/src/primitives/DeliverablePreviewDialog.tsx` (new): `OrciaDialog` preview component + pure status categorization, tone, count, and filter helpers.
- `packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx`: add optional deliverable metadata fields and optional `WorkspaceFiveTabsLabels` entries.
- `packages/ui/src/primitives/WorkspaceFiveTabsDeliverablesAndMembersPanels.tsx`: upgrade `DeliverablesTabPanel` with status tabs (embedded mode), flush search toolbar, 6-column table, `32x32` preview action, zero-match state, and `DeliverablePreviewDialog`.
- `packages/ui/src/index.ts`: export `DeliverablePreviewDialog` and pure helper exports.
- `apps/web/src/routes/SpaceSecondaryRouteViews.tsx`: upgrade `SpaceDeliverablesRouteView` to `OrciaIntegratedPageHeader` with 4 status tabs and integrated `DeliverablesTabPanel`.
- `apps/web/src/i18n/locales/governance_and_packs_labels_fr.ts`: FR labels for status tabs, search toolbar, 6-column headers, and preview dialog.
- `apps/web/src/i18n/locales/governance_and_packs_labels_en.ts`: EN labels for status tabs, search toolbar, 6-column headers, and preview dialog.
- `packages/ui/src/__tests__/story-s2-4-deliverables-panel.test.tsx` (new): L1a Vitest tests for `DeliverablesTabPanel` & `DeliverablePreviewDialog` (`E02-REQ-07a/b/c`).
- `apps/web/src/__tests__/story-s2-4-space-deliverables-alignment.test.tsx` (new): L1a Vitest tests for `SpaceDeliverablesRouteView` integration, i18n (FR/EN), status filtering, search, preview modal, and preserved `data-testid`s.

## Tasks & Acceptance
1. Write failing TDD Vitest tests in `packages/ui/src/__tests__/story-s2-4-deliverables-panel.test.tsx` and `apps/web/src/__tests__/story-s2-4-space-deliverables-alignment.test.tsx`.
2. Add `packages/ui/src/primitives/DeliverablePreviewDialog.tsx`, extend types in `WorkspaceFiveTabsAndExternalRebaseView.tsx`, upgrade `DeliverablesTabPanel`, and export from `packages/ui/src/index.ts`.
3. Update `apps/web/src/i18n/locales/governance_and_packs_labels_{fr,en}.ts`, `apps/web/src/routes/__root.tsx`, and `SpaceDeliverablesRouteView` in `apps/web/src/routes/SpaceSecondaryRouteViews.tsx`.
4. Run targeted Vitest suites, `agent_check.py static`, `stage-diff` + quick flash review lens, `tickets.py mark ... done`, `agent_check.py close-story`, and commit cleanly.

## Verification
Targeted Vitest suites passed (`packages/ui/src/__tests__/story-s2-4-deliverables-panel.test.tsx`, `story-24-2-five-tabs-and-triggers-modal.test.tsx` — 2/2 files, 8/8 tests; `apps/web/src/__tests__/story-s2-4-space-deliverables-alignment.test.tsx`, `story-28-3-scoped-sources-deliverables-and-members-tabs.test.tsx`, `story-28-1-single-workspace-header-and-zero-uuid.test.tsx`, `story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx`, `story-33-2a-space-core-views-and-waivers.test.tsx`, `workspaces-single-tabs-anti-stacking-audit.test.tsx` — 6/6 files, 16/16 tests). `pnpm site:sync` updated manifest and HTML catalog (`uiPrimitivesCount: 155`). Quick flash review lens returned `LGTM` with 2 minor non-blocking findings, both fixed (`selectedDeliverable` reset on `workspaceSlug` change and removal of hardcoded English fallbacks in `DeliverablePreviewDialog.tsx`). `agent_check.py static` and `close-story` verified post-polish.

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `packages/ui/src/__tests__/story-s2-4-deliverables-panel.test.tsx`, `apps/web/src/__tests__/story-s2-4-space-deliverables-alignment.test.tsx` | Verifies `E02-REQ-07a/b/c`, `INV-2`, `INV-3`, `INV-4`: `OrciaIntegratedPageHeader`, 4 status tabs with counts, search filtering/clear/tabular count, 6-column table, `OrciaDialog` preview with sanitized CAS URI (`orcia://`), `@v1`, status badge, `HUMAN_AMENDED_EXTERNAL` locked badges, `deliverablesTabSlot`, FR/EN i18n, and preserved `data-testid`s. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; `sanitizeUiDestinationUri` protection preserved and verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); all existing `workspace-deliverables-*` and `space-deliverables-*` `data-testid`s preserved. |
