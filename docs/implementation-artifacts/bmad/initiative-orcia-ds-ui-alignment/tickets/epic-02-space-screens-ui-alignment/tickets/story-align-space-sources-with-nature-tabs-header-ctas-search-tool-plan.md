---
title: "Align Space Sources with Nature Tabs Header CTAs Search Toolbar and Icon Row Actions"
type: feature
ticket: '3'
created: '2026-12-22'
status: done
baseline_revision: '82502aead560ac539bc19dcfb80c8cc4aa14d7a4'  # pragma: allowlist secret
risk: high
context:
  - apps/web/src/routes/__root.tsx
  - apps/web/src/routes/SpaceSecondaryRouteViews.tsx
  - apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourcesHeaderAndToolbar.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourcesColdStartBanner.tsx
  - apps/web/src/i18n/locales/epic18_sources_labels.ts
  - apps/web/src/i18n/locales/epic18_sources_labels_fr.ts
  - apps/web/src/i18n/locales/epic18_sources_labels_en.ts
---

# S2.3 — Align Space Sources with Nature Tabs Header CTAs Search Toolbar and Icon Row Actions

<frozen-after-approval>

## Intent
Align `/spaces/$workspaceId/sources` (`SpaceSourcesRouteView`, `WorkspaceSourcesRagTab`, `WorkspaceSourcesMasterTable`, `WorkspaceSourcesMasterRow`, and `WorkspaceSourcesColdStartBanner`) onto `OrciaIntegratedPageHeader` with header-lifted refresh/attach CTAs, counted underline nature tabs (`OrciaTabStrip`), a flush search toolbar with live result counter and clear button, token-backed cold-start and paused badges (zero raw `rgba()`), and `32x32` icon-only row actions, while keeping `WorkspaceSourceAttachModal`, `PluginRuntimeTierBadges`, `openUserSettingsModalAtTab("PASSTHROUGH_SOURCES")`, embedded 5-tab compatibility (`WorkspaceDnaAndWaiversSection`), and all existing `data-testid` contracts 100% intact.

## Boundaries
- **In scope**:
  - Enable `integratedLayout` in `apps/web/src/routes/__root.tsx` for `/spaces/$workspaceId/sources`.
  - Add optional `layoutMode` (`"embedded" | "integrated"`, default `"embedded"`) plus header/slot props to `WorkspaceSourcesRagTab` so standalone route renders `OrciaIntegratedPageHeader` while embedded 5-tab `WorkspaceDnaAndWaiversSection` stays unchanged in chrome.
  - Extract `WorkspaceSourcesHeaderAndToolbar.tsx` for the `OrciaIntegratedPageHeader` (refresh + attach CTAs, counted underline `OrciaTabStrip` preserving `sources-filter-pill-*` testids and hiding when 0 sources & `ALL` filter) and the flush search toolbar (search input, clear button, tabular count).
  - Update `WorkspaceSourcesMasterTable.tsx` to share `natureFilter` and `searchQuery` filtering (supporting controlled or internal state for embedded mode) and render a dense token-backed table with `scope="col"` headers.
  - Update `WorkspaceSourcesMasterRow.tsx` to convert Sync/Edit/Delete into `32x32` (`w-8 h-8`) icon-only `<OrciaIcon />` buttons wrapped in `<OrciaTooltip>` with descriptive `aria-label`s, and replace raw `rgba()` on `rag-sync-paused-badge-*` with `<StatusBadge tone="amber" />`.
  - Update `WorkspaceSourcesColdStartBanner.tsx` to replace raw `rgba()` literals with semantic `--color-badge-cobalt-bg` / `--color-badge-cobalt-border` tokens.
  - Add FR/EN i18n keys for search placeholder, clear button, filtered counter (singular/plural), nature tab aria label, and icon action tooltip/aria labels in `epic18_sources_labels*.ts` (removing ASCII `+ ` prefix from `attachSourceBtn` in favor of `<OrciaIcon name="plus" />`).
  - Add targeted Vitest coverage in `apps/web/src/__tests__/story-s2-3-space-sources-alignment.test.tsx`.
- **Out of scope**:
  - Modifying `WorkspaceSourceAttachModal.tsx` or any of its subcomponents (`BaseFields`, `CodegraphFields`, `GitAccessSection`, `SyncFields`, `WebhookGuidance`, `gitSourceOnboardingHelpers`, `sourceHealthHelpers`, `WorkspaceSourcesRenewReferentForm`).
  - Modifying `PluginRuntimeTierBadges`, `WorkspaceDnaAndWaiversSection`, `../ORCIA-DS`, or `main`.
  - Raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/` or `lucide-react` imports.
  - Touching other Space screens (`S2.4`–`S2.7`).

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `apps/web/src/routes/__root.tsx` | `/spaces/:id/(packs\|agents)` | Matches `/^\/spaces\/[^/]+\/(?:packs\|agents\|sources)\/?$/` for `integratedLayout`. |
| `SpaceSourcesRouteView` | Floating `OrciaPageHeader` + redundant `StatusBadge` + `OrciaDataCard` | Full-height integrated layout delegating header (`space-sources-header`, `orcia-ds-integrated-page-header`), search toolbar, `PluginRuntimeTierBadges`, missing-pack-slots banner, and table to `WorkspaceSourcesRagTab layoutMode="integrated"` (minimal `OrciaIntegratedPageHeader` when workspace is unresolved). |
| `WorkspaceSourcesRagTab` | Embedded-only table container | Adds optional `layoutMode`, `headerTitle`, `headerSubtitle`, `headerTestId`, `headerAlertSlot`, `contentTopSlot`; lifts `natureFilter` & `searchQuery` state when integrated; preserves all API calls, `onFeedback`, `onSourcesChanged`, `openUserSettingsModalAtTab("PASSTHROUGH_SOURCES")`, `WorkspaceSourcesRenewReferentForm`, and `WorkspaceSourceAttachModal`. |
| `WorkspaceSourcesHeaderAndToolbar` | N/A (new) | Renders `OrciaIntegratedPageHeader` with `workspace-sources-reconcile-btn`, `open-attach-source-modal-btn`, counted underline `OrciaTabStrip` (shown when `datasources.length > 0 \|\| natureFilter !== "ALL"`, preserving `sources-filter-pill-*` testids), and flush search toolbar (`sources-search-input`, `sources-search-clear-btn`, `sources-filtered-count`). |
| `WorkspaceSourcesMasterTable` | Internal `natureFilter`, inline pills/CTAs | Supports optional controlled `natureFilter`/`searchQuery` and `hideInlineControls` for integrated mode; keeps inline pills/search/CTAs for embedded mode; dense `rounded-xl` table with `scope="col"` headers. |
| `WorkspaceSourcesMasterRow` | Text action buttons + `rgba()` paused badge | `32x32` icon-only `OrciaIcon` buttons (`regenerate`, `pen`, `trash`) with `OrciaTooltip` + `aria-label` (preserving `sync-/edit-/delete-datasource-btn-*` testids); `StatusBadge tone="amber"` inside `rag-sync-paused-badge-*`; `gitnexus-toggle-*` & `renew-referent-btn-*` preserved. |
| `WorkspaceSourcesColdStartBanner` | Inline `rgba(59, 130, 246, ...)` | Semantic token classes (`--color-badge-cobalt-bg`, `--color-badge-cobalt-border`, `--color-primary-cobalt`). |

</frozen-after-approval>

## Code Map
- `apps/web/src/routes/__root.tsx`: add `sources` to `INTEGRATED_LAYOUT_ROUTE_RE`.
- `apps/web/src/routes/SpaceSecondaryRouteViews.tsx`: streamline `SpaceSourcesRouteView` to integrated layout delegating header + toolbar to `WorkspaceSourcesRagTab`.
- `apps/web/src/features/workspaces/sources/WorkspaceSourcesHeaderAndToolbar.tsx` (new): integrated header (`OrciaIntegratedPageHeader` + counted `OrciaTabStrip`) and flush/embedded search toolbar.
- `apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx`: add optional `layoutMode` and header/slot props, hoist filter/search/reconcile state in integrated mode, preserve full modal and API behavior.
- `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx`: accept controlled filter/search + `hideInlineControls`, render dense token-backed table with `scope="col"` headers.
- `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx`: `32x32` icon-only row actions with `OrciaTooltip` and `aria-label`, replace raw `rgba()` paused badge with `StatusBadge`.
- `apps/web/src/features/workspaces/sources/WorkspaceSourcesColdStartBanner.tsx`: replace raw `rgba()` with semantic cobalt CSS tokens.
- `apps/web/src/i18n/locales/epic18_sources_labels.ts`: add toolbar/search/count/tab/action tooltip label types.
- `apps/web/src/i18n/locales/epic18_sources_labels_fr.ts`: FR strings.
- `apps/web/src/i18n/locales/epic18_sources_labels_en.ts`: EN strings.
- `apps/web/src/__tests__/story-s2-3-space-sources-alignment.test.tsx` (new): L1a Vitest suite covering `E02-REQ-05` and `E02-REQ-06`.

## Tasks & Acceptance
1. Write failing TDD Vitest tests in `apps/web/src/__tests__/story-s2-3-space-sources-alignment.test.tsx` for `E02-REQ-05` and `E02-REQ-06`.
2. Update `epic18_sources_labels.ts`, `epic18_sources_labels_fr.ts`, and `epic18_sources_labels_en.ts`.
3. Create `WorkspaceSourcesHeaderAndToolbar.tsx` and update `WorkspaceSourcesColdStartBanner.tsx`, `WorkspaceSourcesMasterRow.tsx`, `WorkspaceSourcesMasterTable.tsx`, `WorkspaceSourcesRagTab.tsx`, `SpaceSecondaryRouteViews.tsx`, and `__root.tsx`.
4. Run targeted Vitest suites, `agent_check.py static`, `stage-diff` + quick flash review lens, `tickets.py mark ... done`, `agent_check.py close-story`, and commit cleanly.

## Verification
Targeted Vitest suites passed (`apps/web/src/__tests__/story-s2-3-space-sources-alignment.test.tsx`, `story-18-1-workspace-sources-route-modal-and-f5.test.tsx`, `story-28-3-scoped-sources-deliverables-and-members-tabs.test.tsx`, `story-28-2-canonical-five-tabs-and-tab1-sobriety.test.tsx`, `story-29-2-subtab-single-alert-and-i18n.test.tsx`, `story-33-2a-space-core-views-and-waivers.test.tsx`, `story-33-2a-soft-packs-and-unbound-alert.test.tsx`, `story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx`, `story-guided-git-sources-onboarding-and-unified-health.test.tsx`, `shell-org-and-workspaces-studio.test.tsx`, `workspaces-single-tabs-anti-stacking-audit.test.tsx` — 11/11 files, 37/37 tests); `agent_check.py static` passed (14 gates in 32.86s); quick flash review lens returned `LGTM` (non-blocking polish applied: removed unused `tdStyle` prop on `WorkspaceSourcesMasterRow` and added locale-aware zero-count pluralization in `WorkspaceSourcesSearchToolbar`); `story-s2-3-space-sources-alignment.test.tsx` re-verified 4/4 after polish and `codegraph_status: "PAUSED_REFERENT_RENEWAL_REQUIRED"` typing fix.

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `apps/web/src/__tests__/story-s2-3-space-sources-alignment.test.tsx` | Verifies `E02-REQ-05/06`: `OrciaIntegratedPageHeader`, header-lifted refresh/attach CTAs, counted underline nature tabs (and hiding at 0 sources), search filtering + clear + count, zero raw `rgba()` in `WorkspaceSourcesColdStartBanner` & paused badge, `32x32` icon-only row actions with tooltips/aria-labels, `openUserSettingsModalAtTab("PASSTHROUGH_SOURCES")`, `PluginRuntimeTierBadges`, full `WorkspaceSourceAttachModal` (embedding guard, Git URI check, SSH deploy key, `Probe Git`, webhook HMAC guidance), lead-gated GitNexus switch, and referent renewal. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; lead-gated GitNexus switch, observer read-only mode, and URI/embedding guards verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); all existing `data-testid`s preserved. |
