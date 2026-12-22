---
title: "Align Space Packs with Status Tabs Search Cards-List Switcher and Catalog Header"
type: feature
ticket: '1'
created: '2026-12-22'
status: done
baseline_revision: 'fca7aec5d7d5674945aa14736d6770ab9caa2a0c'  # pragma: allowlist secret
risk: medium
context:
  - apps/web/src/routes/SpacePacksRouteView.tsx
  - apps/web/src/features/workspaces/WorkspacePacksTabSection.tsx
  - packages/ui/src/primitives/WorkspacePacksPanel.tsx
  - packages/ui/src/primitives/WorkspacePackCard.tsx
  - apps/web/src/features/shared/EmbeddedCatalogExplorerSection.tsx
  - apps/web/src/i18n/locales/fr.ts
  - apps/web/src/i18n/locales/en.ts
---

# S2.1 — Align Space Packs with Status Tabs Search Cards-List Switcher and Catalog Header

<frozen-after-approval>

## Intent
Align `/spaces/$workspaceId/packs` (`SpacePacksRouteView`, `WorkspacePacksTabSection`, `WorkspacePacksPanel`, and `WorkspacePackCard`) onto `OrciaIntegratedPageHeader` with `Tous`/`Actifs`/`Disponibles` underline status tabs, flush search toolbar, tabular `X / Y` active counter, `Cartes`/`Liste` view switcher (`WorkspacePacksTable`), and a styled collapsible federated catalog header, while preserving 100% of `useWorkspacePacksController`, priority reordering, `PackSlotBindingDrawer`, `PluginRuntimeTierBadges`, read-only modes, RFC 9457 `PackSlotUnboundInlineAlert`, 4-layer catalog explorer, and Admin `/admin?tab=packs` card-mode compatibility.

## Boundaries
- **In scope**:
  - Add 4 monochrome wireframe icons (`layoutGrid`, `list`, `power`, `powerOff`) to `iconRegistry.ts` and `iconSvgPaths.ts`.
  - Add optional `layoutMode?: "card" | "integrated"` (default `"card"`), `integratedHeader`, `alertSlot`, `aboveContent`, and `belowContent` props to `WorkspacePacksPanel`, keeping `DeclarativePacksRegistrySection` (`/admin?tab=packs`) unchanged.
  - Create `WorkspacePacksTable.tsx` for the dense `Liste` view with 5 columns (`Pack`, `Contenu`, `Sources attendues`, `Statut`, `Actions`) and compact `32x32` icon-only row actions.
  - Enable `integratedLayout` in `apps/web/src/routes/__root.tsx` strictly for `/spaces/$workspaceId/packs`.
  - Adapt `SpacePacksRouteView` and `WorkspacePacksTabSection` (no floating `OrciaPageHeader`, no redundant `Packs` badge, styled `<section>` collapsible catalog disclosure keeping `EmbeddedCatalogExplorerSection` mounted via `hidden={!catalogOpen}` so `story-33-2b` passes unchanged).
  - Externalize all new FR/EN strings into `packs_ui_labels_{fr,en}.ts`.
- **Out of scope**:
  - Modifying `useWorkspacePacksController`, `PackSlotBindingDrawer`, `PackSlotUnboundInlineAlert`, `EmbeddedCatalogExplorerSection`, `DeclarativePacksRegistrySection`, `../ORCIA-DS`, or `main`.
  - Raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/` or `lucide-react` imports.
  - Modifying Space screens for `S2.2`–`S2.7`.

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `WorkspacePacksPanel` `layoutMode="card"` | `"card"` | Unchanged `OrciaDataCard` rendering (`workspace-packs-panel`, `"Workspace Active Packs"`) used by `/admin?tab=packs` (`e2e/31`). |
| `WorkspacePacksPanel` `layoutMode="integrated"` | opt-in | Full-height layout with `OrciaIntegratedPageHeader` + `OrciaTabStrip variant="underline"` (`all`/`active`/`available` with counts), flush search toolbar (`workspace-packs-search-input`, clear button), tabular `X / Y` active counter, `Cartes`/`Liste` switcher (`workspace-packs-view-cards`, `workspace-packs-view-list`), `WorkspacePackCard` 3-col grid or `WorkspacePacksTable` dense table. |
| `SpacePacksRouteView` + `__root.tsx` | floating `OrciaPageHeader` + `p-6` | Opts `/spaces/$workspaceId/packs` into `integratedLayout={true}`; renders `space-packs-header` (`OrciaIntegratedPageHeader`), `space-packs-plugin-tier-badges`, and styled `space-packs-catalog-explorer-disclosure` (`aria-expanded` button + `hidden` body preserving DOM mount). |
| `WorkspacePacksPanelLabels` | existing fields | Adds required bilingual labels for status tabs, search/clear, view switcher, table headers, and catalog expand/collapse toggle (`packs_ui_labels_{fr,en}.ts`). |
| `ORCIA_ICONS` / `ORCIA_ICON_SVG_PATHS` | existing keys | Adds `layoutGrid`, `list`, `power`, `powerOff` wireframe icons. |

</frozen-after-approval>

## Code Map
- `packages/ui/src/components/icons/iconRegistry.ts`: add `layoutGrid`, `list`, `power`, `powerOff`.
- `packages/ui/src/components/icons/iconSvgPaths.ts`: SVG paths for `layoutGrid`, `list`, `power`, `powerOff`.
- `packages/ui/src/primitives/PackUiTypes.ts`: extend `WorkspacePacksPanelLabels` with integrated tabs/search/view/table/disclosure labels.
- `packages/ui/src/primitives/WorkspacePacksTable.tsx` (new): dense 5-column table view with `32x32` icon-only actions.
- `packages/ui/src/primitives/WorkspacePacksPanel.tsx`: add opt-in `integrated` mode with `OrciaIntegratedPageHeader`, `OrciaTabStrip`, search toolbar, and `Cartes`/`Liste` switcher.
- `packages/ui/src/primitives/WorkspacePackCard.tsx`: calm card alignment preserving all `data-testid`s and controls.
- `apps/web/src/routes/__root.tsx`: enable `integratedLayout` on `/spaces/$workspaceId/packs`.
- `apps/web/src/routes/SpacePacksRouteView.tsx`: full-height wrapper delegating integrated header copy to `WorkspacePacksTabSection`.
- `apps/web/src/features/workspaces/WorkspacePacksTabSection.tsx`: wire `integrated` mode, `alertSlot`, `PluginRuntimeTierBadges`, and styled collapsible federated catalog header.
- `apps/web/src/i18n/locales/packs_ui_labels_fr.ts`: FR labels.
- `apps/web/src/i18n/locales/packs_ui_labels_en.ts`: EN labels.
- `packages/ui/src/__tests__/story-s2-1-workspace-packs-alignment.test.tsx` (new): L1a primitive tests.
- `apps/web/src/__tests__/story-s2-1-space-packs-route.test.tsx` (new): L1a route tests.

## Tasks & Acceptance
1. Write failing TDD Vitest tests for `E02-REQ-01` and `E02-REQ-02` in `@orcia/ui` and `@orcia/web`.
2. Add monochrome icons (`layoutGrid`, `list`, `power`, `powerOff`), extend `WorkspacePacksPanelLabels` + FR/EN locales, create `WorkspacePacksTable.tsx`, update `WorkspacePacksPanel.tsx` and `WorkspacePackCard.tsx`.
3. Wire `integratedLayout` in `__root.tsx`, refactor `SpacePacksRouteView.tsx` and `WorkspacePacksTabSection.tsx` with styled collapsible catalog disclosure.
4. Run targeted Vitest suites, `agent_check.py static`, quick flash diff review on `stage-diff`, `tickets.py mark ... done`, `agent_check.py close-story`, and commit cleanly.

## Verification
Targeted Vitest suites passed (`packages/ui/src/__tests__/story-s2-1-workspace-packs-alignment.test.tsx`, `story-31-6-pack-ui-primitives.test.tsx`, `icon-registry-centralization.test.tsx` — 14/14; `apps/web/src/__tests__/story-s2-1-space-packs-route.test.tsx`, `story-33-2a-soft-packs-and-unbound-alert.test.tsx`, `story-33-2b-org-glossary-and-consolidations.test.tsx`, `story-31-6-pack-registry-and-slots.test.tsx`, `story-22-2-portals-tailwind-and-routes.test.tsx`, `page-header-structure-and-visual-grammar-audit.test.tsx` — 42/42); `agent_check.py static` passed (16 gates); quick flash review lens returned `LGTM` (plus RGAA `aria-label` polish on `WorkspacePacksTable` count cells).

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `packages/ui/src/__tests__/story-s2-1-workspace-packs-alignment.test.tsx`, `apps/web/src/__tests__/story-s2-1-space-packs-route.test.tsx` | Verifies `E02-REQ-01/02`: status tabs (`Tous`/`Actifs`/`Disponibles`), search + clear, `Cartes`/`Liste` toggle, tabular `X / Y` counter, priority reordering, `PackSlotBindingDrawer`, `PluginRuntimeTierBadges`, observer/contributor read-only modes, and collapsible 4-layer catalog header. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; read-only observer/contributor gating explicitly tested in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); existing `data-testid`s and Admin `card` mode preserved. |
